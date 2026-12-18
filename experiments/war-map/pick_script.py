"""전장 일지 대본 짝짓기 — 그날 카드에 대본 갈래 · 날씨 짝 · 칸 틀을 붙여 **코드 조립판**을 만든다.

    python experiments/war-map/pick_script.py --mkt kr [--date 2026-11-20] [--n 2]
    python experiments/war-map/pick_script.py --mkt kr --no-cause --no-next     # 재료에 원인 · 관전 포인트가 없는 날
    python experiments/war-map/pick_script.py --mkt kr --json                   # 조립판 JSON

설계 = 비공개 `전장-일지-대본-설계.md` 3절. 이 파일이 맡는 것은 3-5절 1 ~ 6단계다.
  1 장면 번호 → 묶음 → 칸마다 후보 카드(pick_cards.candidates)
  2 칸마다 맨 앞 후보를 그 칸 카드로(pick_cards.choose — AI 가 고르지 않는다)
  3 카드의 갈래 가운데 국면 · 칸이 맞는 것, 그 카드에서 지난번에 쓴 갈래가 아닌 것(cells/scripts.json)
  4 갈래의 날씨 · 밤낮 짝 가운데 막히지 않은 첫 짝 — 한 편 안에서 같은 짝을 두 번 쓰지 않는다
  5 그림 고치기(날씨 · 밤낮 = `가` 등급은 늘, `나` 등급은 시험 뒤) · 짝이 없으면 바탕 그대로 + 예비 문장
  6 칸 틀(cells/frames.json) — 재료에 원인 · 소식 · 관전 포인트가 있는지와 앞 편에 쓴 틀을 보고 고름
7단계(AI 한 번 · 빈칸 채우기)와 운영 연결은 뒤 단계에서 한다. 여기까지는 AI 호출이 없다.

조립판의 중괄호 = AI 가 채울 빈칸(`{원인}` · `{종목들}` · `{소식}` · `{다음}`)이고,
장면 문장 · 조연 문장 · 고지 문장 · 세기 말은 글자 그대로 나간다.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pick_cards as PK   # noqa: E402

SCRIPTS = os.path.join(HERE, "cells", "scripts.json")
FRAMES = os.path.join(HERE, "cells", "frames.json")
BLANKS = ("원인", "종목들", "종목", "소식", "다음")
DIR_OF = {"up": "up", "down": "down", "mid": "mid"}


def load_scripts(path=SCRIPTS):
    return json.load(open(path, encoding="utf-8"))["cards"]


def load_frames(path=FRAMES):
    return json.load(open(path, encoding="utf-8"))


# ── 코드 문장(세기 말 · 고지) ────────────────────────────

def end_word(strength):
    """`패배 (하락)` → `패배다.` · `대승 (급등)` → `대승이다.`"""
    w = re.sub(r"\s*\(.*\)", "", strength or "").strip()
    if not w:
        return None
    last = w[-1]
    jong = (ord(last) - 0xAC00) % 28 if "가" <= last <= "힣" else 0
    return w + ("이다." if jong else "다.")


def end_line(values):
    """맺음 한 문장 — 이어지는 날은 연속 말(`사흘째 패배다.`), 그 밖에는 세기 말(`패배다.` · `크게 진 하루다.`).

    12-18 Claude 확정(사용자 위임) — 설계 1-1 표의 `연속 말`이 글에 나오는 자리가 없었다. 급등 · 급락 날은
    세기 말이 더 많이 말하므로(`대승` · `크게 진 하루`) 그대로 두고, 보통 승리 · 패배 날만 연속 말로 바꾼다.
    """
    streak = values.get("streak") or ""
    base = re.sub(r"\s*\(.*\)", "", values.get("strength") or "").strip()
    if base in ("승리", "패배") and ("째" in streak or "만의" in streak):
        return end_word(streak)
    return end_word(values.get("strength"))


HILL_END = {"넘어섬": "넘어섰다", "올라섬": "올라섰다", "밀려남": "밀려났다", "내려옴": "내려왔다"}


def hill_line(hill):
    """`5,100 고지 아래로 밀려남` → `5,100 고지 아래로 밀려났다.`"""
    if not hill:
        return None
    for k, v in HILL_END.items():
        if hill.endswith(k):
            return hill[: -len(k)] + v + "."
    return hill + "."


# ── 3단계 갈래 · 4단계 날씨 짝 ──────────────────────────

def role_of(slot, group, kind):
    """칸 역할 — 첫 칸 = 전투, 상승 쪽 둘째 칸 = 여가(여가 카드일 때), 그 밖 = 소식(설계 3-3)."""
    if slot == 1:
        return "전투"
    if group in PK.UP and kind == "여가":
        return "여가"
    return "소식"


def pick_branch(card, scene, role, last_branch=None):
    """국면 · 칸이 맞는 갈래. 맞는 것이 둘 이상이면 그 카드에서 지난번에 쓴 갈래를 뒤로 민다."""
    bs = card["branches"]
    fit = [b for b in bs if b["kind"] == role and (not b["scenes"] or scene in b["scenes"])]
    if not fit:   # 국면이 안 맞으면 칸만 맞춰서(묶음이 작아 다른 역할의 카드가 들어온 날)
        fit = [b for b in bs if b["kind"] == role] or [b for b in bs if not b["scenes"]] or bs
    fit = sorted(fit, key=lambda b: b["id"] == last_branch)
    return fit[0]


def pick_pair(branch, card, used):
    """갈래가 들고 있는 짝 가운데 그 카드에 막히지 않고 이 편에서 아직 안 쓴 첫 짝 → (짝, 몇 번째 문장)."""
    for i, p in enumerate(branch["pairs"]):
        w, t = p
        if w not in card["weathers"] or t not in card["times"]:
            continue
        if [w, t] in card["blocked"] or (w, t) in used:
            continue
        return (w, t), i
    return None, None


# ── 6단계 칸 틀 ────────────────────────────────────────

def frame_parts(frames, f, turn=None):
    """틀의 조각 목록 — `@이름` 조각은 고정 문장 묶음(pools)에서 한 문장으로 바꾼다.

    turn = 묶음 이름 → 그 묶음을 지금까지 쓴 횟수. 그 횟수만큼 돌려 쓰고 하나 올린다(같은 고정 문장이
    편마다 되풀이되지 않게). turn 이 없으면 묶음의 첫 문장(빈칸이 무엇인지만 볼 때)."""
    out = []
    for p in f["parts"]:
        if p.startswith("@"):
            pool = frames["pools"][p[1:]]
            k = 0 if turn is None else turn.get(p[1:], 0)
            if turn is not None:
                turn[p[1:]] = k + 1
            p = pool[k % len(pool)]
        out.append(p)
    return out


def pool_turns(frames, usage):
    """지난 편들이 고정 문장 묶음을 몇 번씩 썼는지 — 사용 기록의 틀 번호로 센다."""
    by_id = {f["id"]: f for f in frames["frames"]}
    turn = {}
    for r in usage:
        for p in by_id.get(r.get("frame"), {}).get("parts", []):
            if p.startswith("@"):
                turn[p[1:]] = turn.get(p[1:], 0) + 1
    return turn


def pick_frame(frames, role, direction, scene, have, mkt, history=(), used=()):
    """쓸 수 있는 틀 가운데 ① 재료에 있는 빈칸을 더 많이 쓰는 것 ② 오래 안 쓴 것 ③ 국면 전용 먼저.

    history = 그 칸 역할로 지난 편들에서 쓴 틀 번호(오래된 것부터). used = 이 편에서 이미 쓴 틀.
    문장 리듬이 같아지지 않게 돌려 쓴다(설계 3-1) — 한 편 안에서 같은 틀을 두 번 쓰지 않는다.
    """
    fit = [f for f in frames["frames"]
           if f["role"] == role and direction in f["dir"]
           and (not f.get("scenes") or scene in f["scenes"])
           and (not f.get("mkt") or f["mkt"] == mkt)
           and all(have.get(k) for k in f["needs"])]
    if not fit:
        fit = [f for f in frames["frames"] if f["role"] == role and direction in f["dir"] and not f["needs"]]
    fit = [f for f in fit if f["id"] not in used] or fit

    def used(f):   # 재료에 있는데 이 틀이 안 쓰는 빈칸이 있으면 뒤로(원인이 있는 날에 원인 없는 틀을 쓰지 않음)
        return sum(1 for b in BLANKS if have.get(b) and ("{" + b + "}") in " ".join(frame_parts(frames, f)))

    def ago(f):    # 오래 안 쓴 틀 먼저(한 번도 안 쓴 것 = -1)
        return len(history) - 1 - history[::-1].index(f["id"]) if f["id"] in history else -1

    return sorted(fit, key=lambda f: (-used(f), ago(f), not f.get("scenes")))[0] if fit else None


def move_word(frames, direction, k, avoid=""):
    """방향별 움직임 말을 편마다 돌려 쓴다. 틀 문장이 이미 쓴 말은 빼고 고른다
    (`{원인}이 전선을 밀어 올렸고 {종목들}이 밀어 올렸다` 처럼 한 문장에 같은 말이 두 번 오지 않게)."""
    ws = frames["moves"][direction]
    pool = [w for w in ws if w[:-1] not in avoid] or ws
    return pool[k % len(pool)]


# ── 조립 ───────────────────────────────────────────────

def fill(texts, parts):
    """틀의 조각(frame_parts 가 돌려준 것)에 값을 끼운다. 값이 없는 조각(조연 · 고지)은 통째로 뺀다."""
    out = []
    for p in texts:
        key = p.strip("{}") if p.startswith("{") and p.endswith("}") else None
        if key in parts:
            if parts[key]:
                out.append(parts[key])
            continue
        out.append(p.replace("{움직임}", parts["움직임"]))   # 빈칸({원인} · {종목들} …)은 그대로 둔다
    return out


def match(scene, date, mkt, n=2, bases=None, usage=None, values=None, have=None,
          scripts=None, frames=None, use_edit_b=False):
    """그날 조립판. values = diary_daily.code_values 꼴(strength · hill · streak), have = 재료에 있는 빈칸."""
    bases = bases if bases is not None else PK.load_bases()
    usage = usage if usage is not None else []
    scripts = scripts or load_scripts()
    frames = frames or load_frames()
    values = values or {}
    have = {k: True for k in BLANKS} if have is None else have

    cands = PK.candidates(scene, date, mkt, bases, usage, n=n)
    picks = PK.choose(cands)
    group = cands["group"]
    direction = PK.GROUP_HERO[group]
    by_card = {c["id"]: c for s in cands["slots"] for c in s["cards"]}
    kind_of = {PK.card_id(b): b.get("kind") for b in bases}
    last_branch = {r["card"]: r.get("branch") for r in usage if r.get("branch")}
    hist = {}   # 칸 역할 → 지난 편들에서 쓴 틀 번호(오래된 것부터)
    for r in usage:
        f = r.get("frame")
        if f:
            hist.setdefault(f.split("-")[0], []).append(f)
    editions = len({(r["date"], r["mkt"]) for r in usage})
    turn = pool_turns(frames, usage)

    streak = values.get("streak") or ""
    cont = "째" in streak                      # 같은 방향 이틀째부터 = 이어짐 한마디(설계 3-4 ④)
    used_pairs, used_frames, cuts, head = set(), set(), [], None
    for p in picks:
        card = by_card[p["card"]]
        sc = scripts.get(p["card"])
        role = role_of(p["slot"], group, kind_of.get(p["card"]))
        if not sc:                              # 대본이 없는 바탕(표 밖 판) — 그 칸은 대본 없이 둔다
            cuts.append({"slot": p["slot"], "card": p["card"], "script": None, "role": role})
            continue
        br = pick_branch(sc, scene, role, last_branch.get(p["card"]))
        pair, idx = pick_pair(br, card, used_pairs) if br["pairs"] else (None, None)
        if pair:
            used_pairs.add(pair)
            line, weather, time = br["scene"][idx], pair[0], pair[1]
        elif not br["pairs"]:                   # 실내 카드 = 날씨 · 밤낮 없음
            line, weather, time = br["scene"][0], PK.KEEP, PK.KEEP
        else:                                   # 고를 짝이 없는 날 = 바탕 그대로 + 예비 문장
            line, weather, time = br["spare"], PK.KEEP, PK.KEEP

        edit = PK.edit_prompt(card, weather, time)
        extra = br.get("edit")
        if extra and (extra["grade"] == "가" or (use_edit_b and not extra["after_test"])) and extra.get("en"):
            edit = (edit + " " + extra["en"]) if edit else extra["en"]

        have_cut = dict(have)
        if p["slot"] > 1:                       # 사실 문장(원인 · 종목)은 첫 칸 몫
            have_cut["원인"] = have_cut["종목들"] = False
        fr = pick_frame(frames, role, direction, scene, have_cut, mkt, hist.get(role, ()), used_frames)
        if fr:
            used_frames.add(fr["id"])
        texts = frame_parts(frames, fr, turn) if fr else []
        parts = {"장면": line, "조연": br.get("support"),
                 "움직임": move_word(frames, direction, editions, " ".join(texts))}
        if p["slot"] == 1:
            parts["고지"] = hill_line(values.get("hill"))
            parts["세기"] = end_line(values)
        lines = fill(texts, parts) if fr else [line]
        cuts.append({"slot": p["slot"], "role": role, "card": p["card"], "file": card.get("file"),
                     "branch": br["id"], "frame": fr["id"] if fr else None, "weather": weather, "time": time,
                     "edit": edit, "spare_used": line == br["spare"] and bool(br["pairs"]),
                     "title_part": br["title_part"], "lines": lines,
                     "scene_text": line, "support": br.get("support"),   # 잇는 문장 자리 · 검사(script_write.enrich)
                     "code_lines": [x for x in (parts.get("고지"), parts.get("세기")) if x],
                     "blanks": sorted({b for l in lines for b in BLANKS if "{" + b + "}" in l})})
        if head is None:
            head = br
    says = (head.get("says_cont") if cont and head.get("says_cont") else head["says"]) if head else []
    said = [r.get("say") for r in usage if r.get("say")]   # 지난 편에 쓴 한마디는 뒤로(같은 카드가 돌아와도 같은 말을 되풀이하지 않음)
    say = sorted(says, key=lambda x: said[::-1].index(x["text"]) * -1 if x["text"] in said else -len(said) - 1)[0] if says else None
    return {"date": date, "market": mkt, "scene": scene, "group": group, "hero": PK.GROUP_HERO[group],
            "borrowed": cands["borrowed"], "short": cands["short"],
            "title": "{소재} " + (head["title_part"] if head else ""),
            "say": say, "says": says, "cont": cont, "cuts": cuts}


def usage_rows(out):
    """카드 사용 기록 줄 — pick_cards.record() 꼴에 갈래 · 칸 틀을 더한 것(다음 편의 3 · 6단계가 읽는다)."""
    rows = [dict(date=out["date"], mkt=out["market"], slot=c["slot"], card=c["card"],
                 weather=c["weather"], time=c["time"], branch=c.get("branch"), frame=c.get("frame"))
            for c in out["cuts"]]
    if rows and out.get("say"):
        rows[0]["say"] = out["say"]["text"]
    return rows


def simulate(days, n=2, show=0):
    """마지막 N 거래일 × 두 시장을 이어 돌려 본다(AI 호출 없음) — 대본 · 틀이 모든 국면에 붙는지."""
    import collections
    import pick_scene as PS
    import diary_daily as DD
    bases, scripts, frames = PK.load_bases(), load_scripts(), load_frames()
    fr = {m: PS.load(m) for m in ("us", "kr")}
    usage, outs = [], []
    dates = sorted({str(d)[:10] for m in fr for d in fr[m].index[-days:]})
    for d in dates:
        for m in ("us", "kr"):
            idx = [x for x in fr[m].index if str(x)[:10] == d]
            if not idx:
                continue
            values = DD.code_values(fr[m], idx[0], m, levels=[])
            out = match(values["scene"], d, m, n=n, bases=bases, usage=usage, values=values,
                        scripts=scripts, frames=frames)
            usage += usage_rows(out)
            outs.append((values, out))
    cuts = [c for _, o in outs for c in o["cuts"]]
    no_script = [c for c in cuts if not c.get("branch")]
    no_frame = [c for c in cuts if c.get("branch") and not c.get("frame")]
    spare = [c for c in cuts if c.get("spare_used")]
    keep = [c for c in cuts if c.get("weather") == PK.KEEP and not c.get("spare_used")]
    blanks = collections.Counter(b for c in cuts for b in c.get("blanks", []))
    print(f"모의 {len(dates)}일 · 편 {len(outs)} · 칸 {len(cuts)} · 쓴 대본 {len({c.get('branch') for c in cuts}) - (1 if no_script else 0)} / 396")
    print("묶음별 편:", dict(collections.Counter(o['group'] for _, o in outs).most_common()))
    print("칸 역할:", dict(collections.Counter(c.get('role') for c in cuts)))
    print("쓴 칸 틀:", dict(collections.Counter(c.get('frame') for c in cuts).most_common()))
    print(f"대본 없는 칸 {len(no_script)} · 틀 없는 칸 {len(no_frame)} · 예비 문장 {len(spare)} · 실내(바탕 그대로) {len(keep)}")
    print("빈칸 쓰임:", dict(blanks))
    moves = "|".join(w for ws in frames["moves"].values() for w in ws)
    fixed = collections.Counter(re.sub(r"(%s)\.$" % moves, "{움직임}.", l) for c in cuts for l in c.get("lines", [])
                                if "{" in l or l in sum(frames["pools"].values(), []))
    print("틀 문장 쓰임:", dict(fixed.most_common()))
    say = [o["say"] for _, o in outs if o["say"]]
    print(f"한마디 있는 편 {len(say)} / {len(outs)} · 이어짐 {sum(1 for _, o in outs if o['cont'])}")
    for values, o in outs[:show]:
        print(f"\n── {o['date']} {o['market']} {o['scene']} {o['group']} · {values['strength']}")
        for c in o["cuts"]:
            print(f"  칸{c['slot']} {c.get('branch')} · {c.get('frame')} · {c.get('weather')} · {c.get('time')}")
            for l in c.get("lines", []):
                print("    " + l)
    return no_script or no_frame


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", type=int, default=0, help="마지막 N 거래일 이어 돌리기")
    ap.add_argument("--show", type=int, default=0, help="모의에서 편 몇 개를 글자로 보이기")
    ap.add_argument("--mkt", choices=["kr", "us"])
    ap.add_argument("--date", default="")
    ap.add_argument("--n", type=int, default=2)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-cause", action="store_true", help="재료에 원인이 없는 날")
    ap.add_argument("--no-news", action="store_true", help="둘째 변수(소식)가 없는 날")
    ap.add_argument("--no-next", action="store_true", help="관전 포인트가 없는 날")
    ap.add_argument("--usage", default="", help="카드 사용 기록 JSON(없으면 빈 기록)")
    a = ap.parse_args()
    if a.sim:
        simulate(a.sim, a.n, a.show)
        return
    if not a.mkt:
        sys.exit("--mkt 가 필요합니다")

    import pick_scene as PS
    import pandas as pd
    df = PS.load(a.mkt)
    ts = pd.Timestamp(a.date) if a.date else df.index[-1]
    if ts not in df.index:
        sys.exit(f"{str(ts)[:10]} 자료 없음 (마지막 {str(df.index[-1])[:10]})")
    import diary_daily as DD
    values = DD.code_values(df, ts, a.mkt, levels=[])   # 고지 선은 재료에서 온다 — 홀로 돌릴 때는 없음
    usage = json.load(open(a.usage, encoding="utf-8")) if a.usage else []
    if isinstance(usage, dict):
        usage = usage.get("log") or usage.get("usage") or []
    have = {"원인": not a.no_cause, "종목들": True, "종목": True, "소식": not a.no_news, "다음": not a.no_next}
    out = match(values["scene"], str(ts)[:10], a.mkt, n=a.n, usage=usage, values=values, have=have)
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return
    print(f"{out['date']} {a.mkt} → {out['scene']} · 묶음 {out['group']} · 주인공 {PS.NAME[out['hero']]}"
          + (f" · 빌림 {out['borrowed']}" if out["borrowed"] else ""))
    print(f"코드 값: {values['strength']} · {values['streak']}" + (f" · {values['hill']}" if values.get("hill") else ""))
    print(f"제목 틀: {out['title']}")
    for c in out["cuts"]:
        if not c.get("branch"):
            print(f"\n  칸{c['slot']} {c['card']} — 대본 없음"); continue
        print(f"\n  칸{c['slot']} ({c['role']}) {c['card']} · {c['branch']} · {c['frame']} · {c['weather']} · {c['time']}"
              + (" · 예비 문장" if c["spare_used"] else ""))
        for l in c["lines"]:
            print("    " + l)
        if c["blanks"]:
            print("    빈칸:", " · ".join(c["blanks"]))
    if out["say"]:
        print(f"\n  한마디({'이어짐' if out['cont'] else '첫날'}): {out['say']['name']} `{out['say']['text']}`")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
