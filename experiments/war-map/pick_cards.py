"""전장 일지 삽화 — 그날 칸마다 바탕 카드 후보 고르기 (운영용, 12-04).

    python experiments/war-map/pick_cards.py --mkt kr [--date 2026-11-20] [--n 3] [--json]
    python experiments/war-map/pick_cards.py --mkt kr --use "1:X01:비:땅거미,2:X04:그대로:그대로"   # 글쓴이가 고른 것 기록
    python experiments/war-map/pick_cards.py --sim 250 --doc-cards                              # 돌려쓰기 모의(호출 없음)

순서(기획 2-7절 상자 · 대본 설계 3-5절, 12-18): 장면 번호(pick_scene) → 묶음 → 칸마다 후보 3 ~ 4장 →
**코드가 칸마다 맨 앞 후보 · 첫 허용 조합을 고름**(choose(), 12-17 사용자 확정 6번 — 전엔 글쓴이가 골랐다) →
코드 검사 → 고른 것을 --use 로 기록 → edit_prompt() 로 고치기 지시. 대본 짝짓기는 pick_script.py 가 이어 받는다.
  · 후보 = bases.json 의 valid 바탕만. 바탕이 모자라면 이웃 묶음에서 빌림(BORROW).
  · 고르는 순서 = 오래 안 쓴 카드 → 바로 앞 편과 장소 · 카메라가 다른 것 → 그날 계절 · 안쪽 → 이웃 계절.
  · 상승 쪽 묶음(축제 · 기쁨)은 둘째 칸 = 여가(없으면 전투 카드). 한 편 안에서 카드 · 장소 겹침 없음.
  · 날씨 9 · 밤낮 6. 안쪽 카드 · indoor(창밖만 보이는 실내) = 날씨 · 밤낮 고치기 없음(`그대로`). 여름 바탕엔 눈 없음 · 밤이 정해진 카드는
    밤 계열만 · 하락 쪽(치열 · 절정)은 맑음 + 한낮 막음 · 그 카드 지난번 조합 · 바로 앞 편 조합 막음.
사용 기록 = cells/card_usage.json(덧붙이기만). AI 호출 없음.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
BASES = os.path.join(HERE, "cells", "bases.json")
USAGE = os.path.join(HERE, "cells", "card_usage.json")
DOC = os.path.join(os.path.dirname(os.path.dirname(HERE)), "..", "alphascope-docs", "doc", "기획",
                   "뉴팩트-실험실", "가상-전장-지도로-보기.md")

SCENE_GROUP = {"U3": "축제", "H1": "축제", "S2": "축제", "U1": "기쁨", "U2": "기쁨", "S1": "기쁨",
               "D1": "치열", "D2": "치열", "S3": "치열", "D3": "절정", "S4": "절정",
               "R1": "역전", "R3": "역전", "R2": "되밀림", "R4": "되밀림", "M1": "대치"}
GROUP_HERO = {"축제": "up", "기쁨": "up", "역전": "up", "치열": "down", "절정": "down", "되밀림": "down", "대치": "mid"}
BORROW = {"되밀림": ["치열"], "역전": ["기쁨"], "절정": ["치열"], "축제": ["기쁨"], "기쁨": ["축제"], "치열": [], "대치": []}
UP = {"축제", "기쁨"}           # 둘째 칸 = 여가
DOWN = {"치열", "절정"}         # 맑음 + 한낮 막음
PREFIX = {"F": "축제", "J": "기쁨", "C": "치열", "X": "절정", "V": "역전", "B": "되밀림", "M": "대치"}

WEATHERS = ["맑음", "흐림", "비", "폭우", "안개", "눈", "센 바람", "먼지", "연기"]
TIMES = ["새벽", "한낮", "노을", "땅거미", "달밤", "별밤"]
NIGHT = ["땅거미", "달밤", "별밤"]
KEEP = "그대로"
NEAR = {"가을": ["겨울", "여름"], "겨울": ["가을", "봄"], "봄": ["여름", "겨울"], "여름": ["봄", "가을"]}

# 고치기 지시(영어) — scene_test.py 8차 꼴. 안쪽 카드 · `그대로` 는 지시 없음.
W_EN = {"맑음": "a clear bright sky", "흐림": "an overcast grey sky", "비": "steady rain streaks and wet ground",
        "폭우": "heavy pouring rain across the whole scene", "안개": "thick soft fog in the background",
        "눈": "gently falling snow and a light layer of snow on the ground", "센 바람": "a strong wind bending grass and blowing leaves",
        "먼지": "drifting dust in the air", "연기": "drifting grey smoke in the sky"}
T_EN = {"새벽": "early dawn light with a pale pink horizon", "한낮": "bright midday light",
        "노을": "sunset, the sky glowing orange and purple with the sun low", "땅거미": "late evening twilight with a deep blue dusk sky",
        "달밤": "night under a bright full moon", "별밤": "a dark blue night sky full of stars"}


def season_of(date):
    m = int(date[5:7])
    return "봄" if m in (3, 4, 5) else "여름" if m in (6, 7, 8) else "가을" if m in (9, 10, 11) else "겨울"


RECENT_EDITIONS = 2   # 같은 묶음 최근 몇 편의 카드를 후보에서 빼나
PLACE_STOP = {"앞", "옆", "위", "안", "밖", "뒤", "속", "아래"}


def place_tokens(b):
    """장소 낱말(`무너진 다리 앞 진흙` → 무너진 · 다리 · 진흙) — 다른 카드라도 같은 진흙 · 참호면 같은 그림처럼 보임."""
    return {w for w in re.split(r"[\s·,]+", b.get("place") or "") if len(w) >= 2 and w not in PLACE_STOP}


def card_id(b):
    return b.get("id") or os.path.splitext(os.path.basename(b["file"]))[0]


def load_bases():
    out = []
    for b in json.load(open(BASES, encoding="utf-8"))["bases"]:
        if not b.get("valid", True):
            continue
        b = dict(b)
        b.setdefault("group", SCENE_GROUP.get(b.get("scene"), "대치"))
        b.setdefault("kind", "전투")
        b.setdefault("place_words", [b.get("place", "")])
        out.append(b)
    return out


def doc_cards():
    """시험용 — 비공개 기획 2-6-4절 표 120장을 모두 뽑아 둔 것으로 친다(모의 전용, 운영 X)."""
    txt = open(DOC, encoding="utf-8").read()
    sec = txt[txt.index("### 2-6-4."):txt.index("## 2-7.")]
    out = []
    for line in sec.splitlines():
        m = re.match(r"\| ([FJCXVBM]\d\d) \| (.+?) \| (.+?) \| (.+?) \| (.+?) \| (.+?) \|$", line)
        if not m:
            continue
        cid, place, act, cam, face, season = m.groups()
        g = PREFIX[cid[0]]
        # 축제 · 기쁨 = 표마다 앞 절반이 전투 승리, 뒤 절반이 여가(F01 ~ 06 · F13 ~ 16 · J01 ~ 08 · J17 ~ 22 가 전투)
        n = int(cid[1:])
        lei = (cid[0] == "F" and (7 <= n <= 12 or n >= 17)) or (cid[0] == "J" and (9 <= n <= 16 or n >= 23))
        out.append({"id": cid, "file": f"(시험){cid}", "group": g, "kind": "여가" if lei else "전투", "place": place,
                    "action": act, "camera": cam, "face": face, "season": season, "place_words": [place],
                    "night_only": "불꽃" in place, "hero": GROUP_HERO[g],
                    "indoor": any(w in place for w in ("치킨집", "카페", "잔칫상", "작전 천막"))})
    return out


def load_usage(path=USAGE):
    if not os.path.exists(path):
        return []
    return json.load(open(path, encoding="utf-8")).get("log", [])


def last_use(log):
    """카드 → 마지막 기록(순번 i 포함)."""
    out = {}
    for i, r in enumerate(log):
        out[r["card"]] = dict(r, i=i)
    return out


def prev_edition(log, mkt, date):
    """바로 앞 편 = 이 날 · 이 시장보다 앞선 마지막 (date, mkt) 묶음의 기록."""
    keys = [(r["date"], r["mkt"]) for r in log if (r["date"], r["mkt"]) != (date, mkt) and r["date"] <= date]
    if not keys:
        return []
    k = keys[-1]
    return [r for r in log if (r["date"], r["mkt"]) == k]


def options(b, last, prev):
    """그 카드에 고를 수 있는 날씨 · 밤낮과 막힌 조합."""
    if b.get("season") == "안쪽" or b.get("indoor"):   # 실내(창밖만 보이는 카드 포함) = 날씨 · 밤낮 고치기 없음
        return {"weathers": [KEEP], "times": [KEEP], "blocked": []}
    w = [x for x in WEATHERS if x in b["weathers"]] if b.get("weathers") else [x for x in WEATHERS if not (x == "눈" and b.get("season") == "여름")]   # 장소가 날씨를 정하는 바탕은 그 목록만
    t = NIGHT if b.get("night_only") else TIMES
    blocked = []
    if b["group"] in DOWN:
        blocked.append(["맑음", "한낮"])
    if last:
        blocked.append([last["weather"], last["time"]])
    for r in prev:
        if [r["weather"], r["time"]] not in blocked and r["weather"] != KEEP:
            blocked.append([r["weather"], r["time"]])
    return {"weathers": w, "times": list(t), "blocked": blocked}


def candidates(scene, date, mkt, bases, log, n=2, per=4):
    group = SCENE_GROUP[scene]
    season = season_of(date)
    last = last_use(log)
    prev = prev_edition(log, mkt, date)
    prev_cards = {r["card"] for r in prev}
    by = {b2["id"] if "id" in b2 else card_id(b2): b2 for b2 in bases}
    prev_places = {w for c in prev_cards if c in by for w in by[c]["place_words"]}
    prev_cams = {by[c].get("camera") for c in prev_cards if c in by}

    # 같은 묶음의 최근 두 편에 나온 카드 · 그 장소 낱말(12-16: 역전 8장인데 12-14 V04 · V05 진흙 → 12-16 V01 진흙 · V04 —
    # 순서는 안 쓴 카드가 앞이었지만 글쓴이가 후보 넷 가운데 쓴 카드를 다시 골랐다)
    gkeys = []
    for r in log:
        k = (r["date"], r["mkt"])
        if k != (date, mkt) and r["date"] <= date and by.get(r["card"], {}).get("group") == group and k not in gkeys:
            gkeys.append(k)
    recent = {r["card"] for r in log if (r["date"], r["mkt"]) in gkeys[-RECENT_EDITIONS:]}
    recent_words = {w for c in recent if c in by for w in place_tokens(by[c])}

    def rank(b):
        s = b.get("season")
        sr = 0 if s in ("안쪽", season) else 1 if s in NEAR.get(season, []) else 2
        clash = bool(set(b["place_words"]) & prev_places) + (b.get("camera") in prev_cams)
        same = card_id(b) in recent or bool(place_tokens(b) & recent_words)
        return (b["group"] != group, same, last.get(card_id(b), {}).get("i", -1), clash, sr, card_id(b))  # 제 묶음 먼저, 빌린 카드는 뒤

    def places(cards):  # 장소가 서로 다른 카드가 몇 장까지 나오나(욕심껏 셈)
        seen, k = set(), 0
        for b in cards:
            if not set(b["place_words"]) & seen:
                seen |= set(b["place_words"])
                k += 1
        return k

    pool = [b for b in bases if b["group"] == group]
    fresh = [b for b in pool if card_id(b) not in recent and not (place_tokens(b) & recent_words)]
    if len(fresh) >= n * 2:   # 최근 두 편 카드 · 같은 장소 낱말 카드는 후보에서 뺌(남는 카드가 칸마다 둘 이상일 때만 — 모자라면 순서만 뒤로)
        pool = fresh
    borrowed = []
    for g in BORROW[group]:
        if places(pool) >= n:
            break
        extra = [b for b in bases if b["group"] == g]
        if extra:
            borrowed.append(g)
            pool += extra
    short = n - min(n, places(pool))   # 그래도 모자라면 그림 수를 줄인다(한 편 안 같은 장소 금지가 먼저)
    n -= short
    slots, used_ids, used_places = [], set(), set()
    for i in range(1, n + 1):
        want = "여가" if (i == 2 and group in UP) else "전투" if (i == 1 or group not in UP) else None
        base = [b for b in pool if card_id(b) not in used_ids and not (set(b["place_words"]) & used_places)]
        sel = [b for b in base if want is None or b["kind"] == want] or base  # 여가가 없으면 전투 카드
        if not sel:  # 묶음이 너무 작으면 칸끼리 같은 카드를 공유(코드 검사가 한 편 안 겹침을 막음)
            sel = pool
        sel = sorted(sel, key=rank)
        pick = sel[:per]   # 12-18: 실내 카드를 후보에 먼저 끼워 넣던 규칙을 뺌(글쓴이가 고르지 않고 코드가 맨 앞 후보를 쓰므로)
        slots.append({"slot": i, "kind": want or "아무것", "cards": [dict(
            id=card_id(b), file=b["file"], hero=b.get("hero"), support=b.get("support"), place=b.get("place"),
            action=b.get("action") or b.get("pose"), face=b.get("face"), camera=b.get("camera"), season=b.get("season"),
            place_words=b["place_words"], **options(b, last.get(card_id(b)), prev)) for b in pick]})
        # 다음 칸은 이 칸 후보와 겹치지 않게(묶음이 넉넉할 때만 — 모자라면 위에서 pool 로 되돌림)
        if len(pool) - len(used_ids) - len(pick) >= (n - i):
            used_ids |= {card_id(b) for b in pick}
            used_places |= {w for b in pick for w in b["place_words"]}
    return {"scene": scene, "group": group, "borrowed": borrowed, "short": short, "season": season, "slots": slots}


def choose(cands):
    """칸마다 맨 앞 후보 · 첫 허용 조합(설계 3-5절 2단계, 12-17 사용자 확정 6번). AI 가 고르지 않는다.

    한 편 안에서 카드 · 장소 말이 겹치지 않게 다음 후보로 내려간다. 고를 것이 없으면 `그대로`(바탕 그대로).
    """
    picks, taken = [], set()
    for s in cands["slots"]:
        for card in s["cards"]:
            if card["id"] in {p["card"] for p in picks} or set(card["place_words"]) & taken:
                continue
            taken |= set(card["place_words"])
            used = {(p["weather"], p["time"]) for p in picks}
            combo = next(([w, t] for w in card["weathers"] for t in card["times"]
                          if [w, t] not in card["blocked"] and (w, t) not in used), [KEEP, KEEP])
            picks.append({"slot": s["slot"], "card": card["id"], "weather": combo[0], "time": combo[1]})
            break
    return picks


def check_picks(cands, picks):
    """글쓴이가 고른 것 검사: 후보 안 · 한 편 안 카드 · 장소 겹침 없음 · 날씨 · 밤낮 허용 · 막힌 조합 아님."""
    errs, seen, places = [], set(), set()
    for p in picks:
        slot = next((s for s in cands["slots"] if s["slot"] == p["slot"]), None)
        c = next((c for c in (slot or {}).get("cards", []) if c["id"] == p["card"]), None)
        if not c:
            errs.append(f"칸{p['slot']} {p['card']} 후보 밖")
            continue
        if p["card"] in seen or set(c["place_words"]) & places:
            errs.append(f"칸{p['slot']} {p['card']} 한 편 안 겹침")
        seen.add(p["card"])
        places |= set(c["place_words"])
        if p["weather"] not in c["weathers"] or p["time"] not in c["times"]:
            errs.append(f"칸{p['slot']} {p['weather']} · {p['time']} 허용 밖")
        if [p["weather"], p["time"]] in c["blocked"]:
            errs.append(f"칸{p['slot']} {p['weather']} + {p['time']} 막힌 조합")
    return errs


def record(picks, date, mkt, path=USAGE):
    log = load_usage(path)
    keep = [r for r in log if (r["date"], r["mkt"]) != (date, mkt)]  # 같은 편 다시 고르면 그 편 줄만 바꿈
    keep += [dict(date=date, mkt=mkt, slot=p["slot"], card=p["card"], weather=p["weather"], time=p["time"]) for p in picks]
    json.dump({"_about": "전장 일지 삽화 카드 사용 기록(pick_cards.py --use). 날짜 · 시장 · 칸 · 카드 · 날씨 · 밤낮.", "log": keep},
              open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)


def edit_prompt(card, weather, time):
    """고치기 지시(영어) — 바꿀 것이 없으면 None(바탕 그대로)."""
    parts = [W_EN[weather]] if weather in W_EN else []
    if time in T_EN:
        parts.append(T_EN[time])
    if not parts:
        return None
    from scene_test import LOOK, V6_STYLE
    head = "Keep image 0 exactly as it is and change only the light and weather: " + " and ".join(parts) + "."
    keep = " Everything else stays the same: the characters' look, pose, position and size, the place, the camera angle and the composition."
    hero, sup = card.get("hero"), card.get("support")
    if hero in LOOK:
        keep += f" Image 1 shows exactly how {LOOK[hero]} looks; keep the character matching image 1."
    if sup in LOOK:
        keep += f" Image 2 shows exactly how {LOOK[sup]} looks; keep that character matching image 2 and do not mix the two characters' colors or outfits."
    return head + keep + " " + V6_STYLE


def parse_use(s):
    out = []
    for part in s.split(","):
        slot, card, w, t = part.split(":")
        out.append({"slot": int(slot), "card": card.strip(), "weather": w.strip(), "time": t.strip()})
    return out


def simulate(days, bases, n=2):
    """두 시장 × 마지막 N 거래일 — 칸마다 첫 후보 · 첫 허용 조합을 고른다고 치고 돌려쓰기를 잰다."""
    import pick_scene as P
    frames = {m: P.load(m) for m in ("us", "kr")}
    log, picks_all = [], []
    dates = sorted(set(str(d)[:10] for d in frames["kr"].index[-days:]) | set(str(d)[:10] for d in frames["us"].index[-days:]))
    for d in dates:
        for m in ("us", "kr"):  # 미국 편이 아침, 한국 편이 오후
            df = frames[m]
            idx = [x for x in df.index if str(x)[:10] == d]
            if not idx:
                continue
            scene = P.pick(df.loc[idx[0]])
            c = candidates(scene, d, m, bases, log, n=n)
            picks = choose(c)
            errs = check_picks(c, picks)
            log += [dict(date=d, mkt=m, **p) for p in picks]
            picks_all.append((d, m, scene, c["group"], c["borrowed"], picks, errs))
    # 같은 카드가 돌아오는 간격(편 수)
    gaps, seen = [], {}
    for k, (_, _, _, _, _, picks, _) in enumerate(picks_all):
        for p in picks:
            if p["card"] in seen:
                gaps.append(k - seen[p["card"]])
            seen[p["card"]] = k
    errs = [x for x in picks_all if x[6]]
    from collections import Counter
    use = Counter(p["card"] for x in picks_all for p in x[5])
    grp = Counter(x[3] for x in picks_all)
    print(f"모의 {len(dates)}일 · 편 {len(picks_all)} · 그림 {sum(len(x[5]) for x in picks_all)}장 · 쓴 카드 {len(use)} / {len(bases)}")
    print("묶음별 편 수:", dict(grp))
    if gaps:
        gaps.sort()
        print(f"같은 카드가 돌아오는 간격(편) — 가장 짧음 {gaps[0]} · 가운데 {gaps[len(gaps) // 2]} · 하위 10% {gaps[len(gaps) // 10]}")
    print("가장 많이 쓴 카드:", use.most_common(6))
    print("빌린 편:", sum(1 for x in picks_all if x[4]), "· 그림 줄인 편:", sum(1 for x in picks_all if len(x[5]) < n),
          "· 검사 걸린 편:", len(errs))
    for x in errs[:5]:
        print("  ", x[0], x[1], x[2], x[6])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mkt", choices=["kr", "us"])
    ap.add_argument("--date", default="")
    ap.add_argument("--n", type=int, default=2, help="그림 수(기본 2, 정보 많은 날 3)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--use", default="", help='고른 것 기록 "칸:카드:날씨:밤낮,..."')
    ap.add_argument("--sim", type=int, default=0, help="마지막 N 거래일 모의")
    ap.add_argument("--doc-cards", action="store_true", help="시험용: 기획 2-6-4절 120장을 모두 있는 것으로")
    a = ap.parse_args()
    bases = doc_cards() if a.doc_cards else load_bases()
    if a.sim:
        simulate(a.sim, bases, a.n)
        return
    if not a.mkt:
        sys.exit("--mkt 가 필요합니다")
    import pick_scene as P
    df = P.load(a.mkt)
    import pandas as pd
    date = pd.Timestamp(a.date) if a.date else df.index[-1]
    d = str(date)[:10]
    if date not in df.index:
        sys.exit(f"{d} 자료 없음 (마지막 {str(df.index[-1])[:10]})")
    scene = P.pick(df.loc[date])
    log = load_usage()
    c = candidates(scene, d, a.mkt, bases, log, n=a.n)
    if a.use:
        picks = parse_use(a.use)
        errs = check_picks(c, picks)
        if errs:
            sys.exit("검사 걸림: " + " / ".join(errs))
        record(picks, d, a.mkt)
        print(f"기록함 {d} {a.mkt}: " + ", ".join(p["card"] for p in picks))
        return
    if a.json:
        print(json.dumps(dict(c, date=d, market=a.mkt), ensure_ascii=False, indent=1))
        return
    print(f"{d} {a.mkt} → {scene} · 묶음 {c['group']}" + (f" (빌림 {c['borrowed']})" if c["borrowed"] else "") + (f" · 장소 모자라 그림 {c['short']}장 뺌" if c["short"] else "") + f" · 계절 {c['season']}")
    for s in c["slots"]:
        print(f"  칸{s['slot']} ({s['kind']})")
        for card in s["cards"]:
            print(f"    {card['id']:16s} {card['place']} · {card['action']} · {card['season']} · 날씨 {len(card['weathers'])} · 막힘 {card['blocked']}")


if __name__ == "__main__":
    main()
