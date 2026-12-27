"""재료 장부 읽기 — 대상(종목) · 날짜로 우리 기록에서 재료 줄을 꺼낸다. 읽기만 · AI 0 · 새 수집 0.

    python experiments/cause_ledger.py NVDA 2026-12-16 2026-12-24     # 종목
    python experiments/cause_ledger.py SMH 2026-12-16 2026-12-24      # 업종(분류표의 업종 · 세부 업종 코드)
    python experiments/cause_ledger.py us 2026-12-16 2026-12-24       # 미국 시장

읽는 기록(상태 저장소 브랜치, state_git 으로 체크아웃 없이):
  판정   cause-records  records/cause/us            — 가격 원인 판정 기록부 줄(판정 · 원인 · 재료 방향 · 떨어진 후보)
  공시   quick-records  records/disclosures/us      — 접수 줄 + 원문 읽기(disclosure_docs) · 자유 문장(free_text) · 사슬(chains)을 접수 번호로 이음
  증권사 nvda-state     radar/records/broker        — 등급 · 목표가 변경
  발언   radar-state    people-radar records/issues — 인물 발언(종목이 붙은 것)
  뉴스   kr-facts       kr/raw/headlines            — 수집기 기사 제목(모든 회차) 가운데 그 종목에 방향이 붙은 것 · 같은 일은 한 줄
  방송   media-state    media-daily records/issues  — 방송 주제 가운데 그 종목이 붙은 것 · 같은 주제는 한 줄
줄 꼴 = {kind, sym, at(UTC), day(그 재료를 받는 거래일), text, dir(▲ · ▼ · None), how, id, …}.
day = 뉴욕 정규장 마감(16:00) 뒤 · 휴장일에 나온 것은 다음 거래일.
방향 · 재료 지도 줄은 대응표(material_map)가 붙인다 — 여기서 새로 정하지 않는다. 독자 문장은 만들지 않는다(text = 기록의 제목 그대로 · 뉴스는 수집기가 붙인 일 이름 · 방송은 우리 분류의 주제 이름).
뉴스 · 방송은 고르지 않고 전부 낸다 — 보도한 곳 수(outlets · channels)는 사실로만 붙이고 그것으로 빼지 않는다.
"""
import datetime as dt
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import market_calendar as mc  # noqa: E402
import material_map as mm  # noqa: E402
import state_git  # noqa: E402

ET = ZoneInfo("America/New_York")
CAUSE = "state/cause-records:records/cause/us/{ym}.jsonl"
QUICK = "state/quick-records:records/{name}/us/{ym}.jsonl"
BROKER = "state/nvda-state:experiments/nvda-report/output/state/radar/records/broker/{ym}.jsonl"
PEOPLE = "state/radar-state:experiments/people-radar/output/state/records/issues/{y}.jsonl"
MEDIA = "state/media-state:experiments/media-daily/output/state/records/issues/{y}.jsonl"
HEADLINES = ("state/kr-facts", "kr/raw/headlines")
DIR = {"positive": "▲", "negative": "▼", "neutral": None, "up": "▲", "down": "▼", "bullish": "▲", "bearish": "▼"}
_HL = {}   # {저장소: 기사 제목 목록} — 회차 파일이 백 개가 넘어 한 실행에 한 번만 읽는다


def months(d0, d1):
    """d0 ~ d1 에 걸친 `2026-12` 꼴 달 목록 — 접수는 앞날 저녁일 수 있어 d0 앞 7일부터."""
    a = dt.date.fromisoformat(d0) - dt.timedelta(days=7)
    b, out = dt.date.fromisoformat(d1), []
    while (a.year, a.month) <= (b.year, b.month):
        out.append(f"{a.year}-{a.month:02d}")
        a = dt.date(a.year + (a.month == 12), a.month % 12 + 1, 1)
    return out


def trade_day(at, market="us"):
    """나온 때(UTC ISO 또는 날짜만) → 그 재료를 받는 거래일. 정규장 마감 뒤 · 휴장일이면 다음 거래일. 날짜만이면 그날(휴장이면 다음 거래일)."""
    if not at:
        return None
    if len(at) <= 10:
        return mc.on_or_after(market, at[:10])
    t = dt.datetime.fromisoformat(at.replace("Z", "+00:00")).astimezone(ET)
    d = t.date().isoformat()
    ses = mc.session(market, d)
    if ses is None:
        return mc.on_or_after(market, d)
    return d if t < ses.close.astimezone(ET) else mc.add_sessions(market, d, 1)


def _utc(at):
    """나온 때를 UTC 로 맞춘 글 — 기록마다 시간대 표기가 달라(UTC `Z` · 한국 `+09:00` · 날짜만) 그대로는 차례를 못 견준다."""
    if not at or len(at) <= 10:
        return at or ""
    t = dt.datetime.fromisoformat(at.replace("Z", "+00:00"))
    return (t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def _rows(tpl, d0, d1, root=None, **kw):
    out = []
    for ym in months(d0, d1):
        out += state_git.jsonl(tpl.format(ym=ym, **kw), root)
    return out


def verdicts(sym, d0, d1, root=None):
    """판정 기록부의 그 대상 판정 줄 — 뒤에 덧붙은 줄(late)도 같이."""
    out = []
    for r in _rows(CAUSE, d0, d1, root):
        if r.get("type") != "verdict" or r.get("sym") != sym or not (d0 <= r["day"] <= d1):
            continue
        out.append({"kind": "판정", "sym": sym, "at": None, "day": r["day"], "text": f"{r.get('verdict')}" + (f" · {r['cause']}" if r.get("cause") else ""),
                    "dir": (r.get("mat") or {}).get("dir"), "how": (r.get("mat") or {}).get("how"), "id": f"cause/{r['day']}/{sym}",
                    "verdict": r.get("verdict"), "cause": r.get("cause"), "move": r.get("move"), "agree": r.get("agree"),
                    "dropped": r.get("dropped") or [], "side": r.get("side") or [], "late": r.get("late")})
    return out


def disclosures(sym, d0, d1, root=None):
    """공시 줄 — 접수 번호로 원문 읽기 · 자유 문장 · 사슬을 붙인다. 방향은 원문(항목) → 자유 문장 → 대응표(서식 · 우리 방향) 차례로 있는 것."""
    docs = {r["id"]: r for r in _rows(QUICK, d0, d1, root, name="disclosure_docs")}
    free = {r["id"]: r for r in _rows(QUICK, d0, d1, root, name="free_text")}
    chain = {}
    for r in _rows(QUICK, d0, d1, root, name="chains"):
        chain.setdefault(r["id"], []).append(r)
    out = []
    for r in _rows(QUICK, d0, d1, root, name="disclosures"):
        if r.get("sym") != sym:
            continue
        day = trade_day(r.get("at") or r["date"])
        if not (d0 <= day <= d1):
            continue
        lab = mm.disclosure_label(r)
        dirs = [{"item": it, "dir": dr, "how": how} for it, dr, how in lab["dirs"]]
        for it, v in ((docs.get(r["id"]) or {}).get("items") or {}).items():
            dirs = [x for x in dirs if x["item"] != it] + [{"item": it, "dir": v.get("dir"), "how": v.get("how") or v.get("kind"), "by": "원문", "doc": v}]
        f = free.get(r["id"])
        if f and f.get("line") not in (None, "other"):
            dirs.append({"item": "자유 문장", "dir": f.get("dir"), "how": f.get("why"), "by": f.get("by"), "line": f.get("line")})
        got = [x["dir"] for x in dirs if x["dir"]]
        out.append({"kind": "공시", "sym": sym, "at": r.get("at"), "day": day, "text": r["title"], "dir": got[0] if len(set(got)) == 1 else ("갈림" if got else None),
                    "how": " / ".join(str(x["how"]) for x in dirs if x.get("how")), "id": r["id"], "form": r.get("form"), "lines": list(lab["lines"] or ()),
                    "dirs": dirs, "chain": [{k: c.get(k) for k in ("chain", "cid", "stage", "link", "prev", "key")} for c in chain.get(r["id"], [])]})
    return out


def brokers(sym, d0, d1, root=None):
    """증권사 등급 · 목표가 변경 줄 — 방향은 목표가 · 등급이 올랐나 내렸나(기록의 낱말 그대로)."""
    out = []
    for r in _rows(BROKER, d0, d1, root):
        if r.get("sym") != sym:
            continue
        day = trade_day(r.get("at") or r["date"])
        if not (d0 <= day <= d1):
            continue
        pa, act = r.get("pt_action") or "", r.get("action") or ""
        dr = "▲" if pa == "Raises" or act == "up" else "▼" if pa == "Lowers" or act == "down" else None
        out.append({"kind": "증권사", "sym": sym, "at": r.get("at"), "day": day, "dir": dr, "how": f"{act} · {pa}".strip(" ·"), "id": r["id"],
                    "text": f"{r.get('firm')} · {r.get('from') or ''} → {r.get('to') or ''} · 목표가 {r.get('pt_prior')} → {r.get('pt')}",
                    "firm": r.get("firm"), "pt": r.get("pt"), "pt_prior": r.get("pt_prior"), "to": r.get("to"), "from": r.get("from")})
    return out


def people(sym, d0, d1, root=None):
    """인물 발언 기록 가운데 그 대상의 줄 — 종목 = 종목 칸에 있음 · 업종 = 업종 칸에 그 업종 · 시장(미국) = 종목도 업종도 붙지 않은 줄.
    나온 때 = 기사가 나온 시각(published), 없으면 기록 날짜. n_sym = 그 글에 붙은 종목 수."""
    tg = target(sym)
    hit = {"종목": lambda r: sym in (r.get("symbols") or []),
           "업종": lambda r: any(x in (r.get("sectors") or []) for x in PEOPLE_SECTOR.get(sym, ())),
           "시장": lambda r: tg["key"] == "us" and not r.get("symbols") and not [x for x in r.get("sectors") or [] if x != "Broad Market"]}[tg["kind"]]
    out = []
    for y in sorted({d0[:4], d1[:4]}):
        for r in state_git.jsonl(PEOPLE.format(y=y), root):
            if not r.get("date") or not hit(r):
                continue
            at = r.get("published") or r["date"]
            day = trade_day(at)
            if d0 <= day <= d1:
                out.append({"kind": "발언", "sym": sym, "at": at, "day": day, "text": f"{r.get('speaker_ko')} · {r.get('title')}", "dir": DIR.get(r.get("direction")),
                            "how": r.get("subtopic") or r.get("topic"), "id": f"people/{r['date']}/{r.get('id')}", "speaker": r.get("speaker_ko"), "n_sym": len(r.get("symbols") or []), "url": r.get("url"), "headline_ko": r.get("headline_ko")})
    return out


# 대상 열쇠 표 — 기록마다 대상을 적는 꼴이 다르다(기사 제목 = 자유 글 `who` · 방송 = 범위 + 종목 + 주제 이름 · 발언 = 범위 + 업종 이름 + 종목).
MARKET_WHO = {"us": ("미국 증시", "뉴욕증시", "뉴욕 증시", "미국 경제", "미국 시장", "월가", "나스닥", "S&P500", "S&P 500", "다우", "미국 국채")}   # 이 이름이면 그 시장
WIDE_WHO = ("시장", "증시", "금융시장", "무역", "경제", "글로벌 증시", "세계 경제", "투자자")   # 어느 나라인지 이름만으로는 모르는 넓은 대상 — 제목에 그 나라 말이 있을 때만
MARKET_HINT = {"us": re.compile(r"美|미국|트럼프|연준|Fed|FOMC|뉴욕|월가|미·중|미중|백악관|나스닥|S&P")}
PEOPLE_SECTOR = {"SMH": ("Semiconductor",)}   # 인물 발언 기록의 업종 이름(영어) → 우리 업종


def target(key, names=None):
    """대상 열쇠 → 읽는 표 {kind: 시장 · 업종 · 종목, key, names, words}. `us` = 미국 시장 · 분류표(taxonomy)의 업종 · 세부 업종 코드 = 업종 · 그 밖 = 종목.
    names = 기록이 그 종목을 부르는 이름들(없으면 이름표의 한글 이름) · words = 업종을 가리키는 낱말(분류표 이름 + 방송 업종 낱말표에서 같은 이름으로 가는 낱말)."""
    import taxonomy
    if key in MARKET_WHO:
        return {"kind": "시장", "key": key, "names": MARKET_WHO[key], "words": ()}
    sub = {**{k: v for k, v in taxonomy.SECTORS.items()}, **{k: v[0] for k, v in taxonomy.RECORD_SUBS.items()}}
    if key in sub:
        import media_feed
        name = sub[key]
        return {"kind": "업종", "key": key, "names": (name,), "words": tuple(dict.fromkeys([name] + [w for w, g in media_feed.SECTOR_WORDS if g == name]))}
    if names is None:
        import design_kit
        names = [n for n in [design_kit.names_label(key)] if n]
    return {"kind": "종목", "key": key, "names": tuple(names), "words": ()}


def _stock_names():
    """이름표의 모든 종목 이름 — 업종 낱말이 든 회사 이름(한미반도체)을 업종 대상으로 읽지 않으려고."""
    import design_kit
    return {design_kit.names_label(k) for k in design_kit.names_keys()} - {None}


def who_hits(tg, who, title="", stocks=()):
    """기사 제목의 대상 글(who)이 그 대상을 가리키는가. 종목 = 이름이 같음 · 업종 = 업종 낱말이 들었고 회사 이름이 아님 · 시장 = 그 시장 이름이거나, 넓은 대상이면서 제목에 그 나라 말이 있음."""
    who = (who or "").strip()
    if tg["kind"] == "종목":
        return who in tg["names"]
    if tg["kind"] == "업종":
        return any(w in who for w in tg["words"]) and who not in stocks
    return who in tg["names"] or (who in WIDE_WHO and bool(MARKET_HINT[tg["key"]].search(title or "")))


def headlines(root=None):
    """수집기 원본 기사 제목(kr/raw/headlines 모든 회차) — 같은 주소는 처음 잡힌 줄(제목 글은 잡힌 때의 것), 재료 줄(map_line)은 뒤 회차에 붙거나 바뀌므로 마지막 값. 발행 시각순."""
    if root not in _HL:
        files = state_git.ls(HEADLINES[0], HEADLINES[1], root)
        state_git.show_many([f"{HEADLINES[0]}:{f}" for f in files], root)
        hl, line = {}, {}
        for f in files:
            for h in (state_git.json_of(f"{HEADLINES[0]}:{f}", root) or {}).get("items") or []:
                if h.get("url") and h.get("publishedAt"): hl.setdefault(h["url"], h)
                if h.get("url") and h.get("map_line"): line[h["url"]] = h["map_line"]
        for u, h in hl.items():
            if u in line: h["map_line"] = line[u]
        _HL[root] = sorted(hl.values(), key=lambda h: h["publishedAt"])
    return _HL[root]


def words(text, skip=()):
    """이름 한 줄의 낱말 묶음(두 글자 이상) — skip 의 말이 든 낱말은 뺀다. 같은 일인지 견줄 때 쓴다."""
    return {w for w in re.findall(r"[0-9A-Za-z가-힣]+", text or "") if len(w) > 1 and not any(a in w for a in skip)}


def _merge(items, skip=()):
    """같은 거래일 · 같은 쪽에서 이름의 낱말이 둘 이상 겹치는 것끼리 한 묶음(시간순, 묶음 첫 이름의 낱말과 견줌). items = [{day, dir, name, at, …}] → [[item, …]]."""
    groups = []
    for it in sorted(items, key=lambda x: x["at"] or ""):
        w = words(it["name"], skip)
        g = next((g for g in groups if g["key"] == (it["day"], it["dir"]) and len(w & g["words"]) >= 2), None)
        if g is None:
            groups.append(g := {"key": (it["day"], it["dir"]), "words": w, "items": []})
        g["items"].append(it)
    return [g["items"] for g in groups]


def articles(sym, d0, d1, root=None, names=None):
    """기사 제목 가운데 그 대상(종목 · 업종 코드 · `us`)에 방향이 붙은 것 — 일 이름(event)마다 한 줄, 낱말이 둘 이상 겹치는 일은 합친다. 대상을 가리는 법 = who_hits.
    text = 가장 먼저 나온 일 이름, dir = 제목들의 쪽이 갈리면 None(how 에 `갈림`). 고르지 않는다 — outlets(보도한 곳) · titles(제목 수) · line(재료 줄)은 사실로 붙인다."""
    tg = target(sym, names)
    names, stocks = tg["names"] + tg["words"], _stock_names() if tg["kind"] == "업종" else ()
    ev = {}
    for h in headlines(root):
        ds = {q.get("dir") for q in h.get("dirs") or [] if who_hits(tg, q.get("who"), h.get("title"), stocks)}
        if not ds:
            continue
        at = h["publishedAt"]
        day = trade_day(at[:10] if at[11:19] == "00:00:00" else at)   # 0시 값은 날짜만 아는 것
        if d0 <= day <= d1:
            ev.setdefault((day, h.get("event") or h["title"]), []).append((at, ds, h))
    items = []
    for (day, name), v in ev.items():
        sides = {DIR.get(x) for _, ds, _ in v for x in ds}
        items.append({"day": day, "name": name, "at": min(a for a, _, _ in v), "dir": next(iter(sides)) if len(sides) == 1 else None, "rows": v, "split": len(sides) > 1})
    out = []
    for g in _merge(items, names):
        hs = sorted((x for it in g for x in it["rows"]), key=lambda x: x[0])
        first = g[0]
        out.append({"kind": "뉴스", "sym": sym, "at": first["at"], "day": first["day"], "text": first["name"], "dir": first["dir"], "how": "갈림" if first["split"] else hs[0][2].get("map_line"),
                    "id": hs[0][2]["url"], "line": hs[0][2].get("map_line"), "title": hs[0][2]["title"], "events": [it["name"] for it in g],
                    "outlets": sorted({h.get("outlet") for _, _, h in hs if h.get("outlet")}), "titles": len(hs)})
    return out


def broadcasts(sym, d0, d1, root=None):
    """방송 주제 기록 가운데 그 대상의 줄 — 종목 = 종목 칸에 있음 · 업종 = 범위가 업종이고 주제 이름에 업종 낱말이 있음 · 시장 = 범위가 시장이고 그 나라.
    같은 거래일 · 같은 쪽에서 주제 이름의 낱말이 둘 이상 겹치면 한 줄. text = 우리 분류가 붙인 주제 이름(subtopic), 나온 때 = 영상이 올라온 시각."""
    tg = target(sym)
    hit = {"종목": lambda r: sym in (r.get("symbols") or []),
           "업종": lambda r: r.get("scope") == "sector" and any(w in (r.get("subtopic") or "") for w in tg["words"]),
           "시장": lambda r: r.get("scope") == "market" and (r.get("country") or "").lower() == tg["key"]}[tg["kind"]]
    items = []
    for y in sorted({d0[:4], d1[:4]}):
        for r in state_git.jsonl(MEDIA.format(y=y), root):
            if not r.get("published") or not hit(r):
                continue
            day = trade_day(r["published"])
            if d0 <= day <= d1:
                items.append({"day": day, "name": r.get("subtopic") or r.get("title") or "", "at": r["published"], "dir": DIR.get(r.get("stance")), "r": r})
    out = []
    for g in _merge(items):
        first = g[0]
        out.append({"kind": "방송", "sym": sym, "at": first["at"], "day": first["day"], "text": first["name"], "dir": first["dir"], "how": first["r"].get("map_line"),
                    "id": f"media/{first['r'].get('id')}", "line": first["r"].get("map_line"), "scope": first["r"].get("scope"), "topics": [it["name"] for it in g],
                    "channels": sorted({it["r"].get("channel") for it in g if it["r"].get("channel")}), "videos": len({str(it["r"].get("id")).split("/")[0] for it in g})})
    return out


def rows(sym, d0, d1, root=None):
    """그 종목 · 기간의 재료 줄 전부(판정 · 공시 · 증권사 · 발언 · 뉴스 · 방송) — 거래일 · 나온 때 순."""
    out = verdicts(sym, d0, d1, root) + disclosures(sym, d0, d1, root) + brokers(sym, d0, d1, root) + people(sym, d0, d1, root) + articles(sym, d0, d1, root) + broadcasts(sym, d0, d1, root)
    return sorted(out, key=lambda r: (r["day"], _utc(r["at"])))


def main():
    """종목 · 기간을 받아 재료 줄을 한 줄씩 보여 준다(--json 이면 JSON 줄)."""
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sym, d0, d1 = args[0], args[1], args[2] if len(args) > 2 else args[1]
    for r in rows(sym, d0, d1):
        if "--json" in sys.argv:
            print(json.dumps(r, ensure_ascii=False))
        else:
            print(r["day"], r["kind"], r["dir"] or "·", (r["at"] or "")[:16], r["text"][:90], "|", (r.get("how") or "")[:60])


if __name__ == "__main__":
    main()
