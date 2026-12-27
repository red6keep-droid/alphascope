"""재료 장부 읽기 — 대상(종목) · 날짜로 우리 기록에서 재료 줄을 꺼낸다. 읽기만 · AI 0 · 새 수집 0.

    python experiments/cause_ledger.py NVDA 2026-12-16 2026-12-24

읽는 기록(상태 저장소 브랜치, state_git 으로 체크아웃 없이):
  판정   cause-records  records/cause/us            — 가격 원인 판정 기록부 줄(판정 · 원인 · 재료 방향 · 떨어진 후보)
  공시   quick-records  records/disclosures/us      — 접수 줄 + 원문 읽기(disclosure_docs) · 자유 문장(free_text) · 사슬(chains)을 접수 번호로 이음
  증권사 nvda-state     radar/records/broker        — 등급 · 목표가 변경
  발언   radar-state    people-radar records/issues — 인물 발언(종목이 붙은 것)
줄 꼴 = {kind, sym, at(UTC), day(그 재료를 받는 거래일), text, dir(▲ · ▼ · None), how, id, …}.
day = 뉴욕 정규장 마감(16:00) 뒤 · 휴장일에 나온 것은 다음 거래일.
방향 · 재료 지도 줄은 대응표(material_map)가 붙인다 — 여기서 새로 정하지 않는다. 독자 문장은 만들지 않는다(text = 기록의 제목 그대로).
"""
import datetime as dt
import json
import os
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
DIR = {"positive": "▲", "negative": "▼", "neutral": None, "up": "▲", "down": "▼"}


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
    """인물 발언 기록 가운데 그 종목이 붙은 줄 — 나온 때 = 기사가 나온 시각(published), 없으면 기록 날짜. n_sym = 그 글에 붙은 종목 수."""
    out = []
    for y in sorted({d0[:4], d1[:4]}):
        for r in state_git.jsonl(PEOPLE.format(y=y), root):
            if sym not in (r.get("symbols") or []) or not r.get("date"):
                continue
            at = r.get("published") or r["date"]
            day = trade_day(at)
            if d0 <= day <= d1:
                out.append({"kind": "발언", "sym": sym, "at": at, "day": day, "text": f"{r.get('speaker_ko')} · {r.get('title')}", "dir": DIR.get(r.get("direction")),
                            "how": r.get("subtopic") or r.get("topic"), "id": f"people/{r['date']}/{r.get('id')}", "speaker": r.get("speaker_ko"), "n_sym": len(r["symbols"]), "url": r.get("url"), "headline_ko": r.get("headline_ko")})
    return out


def rows(sym, d0, d1, root=None):
    """그 종목 · 기간의 재료 줄 전부(판정 · 공시 · 증권사 · 발언) — 거래일 · 나온 때 순."""
    out = verdicts(sym, d0, d1, root) + disclosures(sym, d0, d1, root) + brokers(sym, d0, d1, root) + people(sym, d0, d1, root)
    return sorted(out, key=lambda r: (r["day"], r["at"] or ""))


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
