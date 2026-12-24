"""가격 원인 판정 기록부(한국) — 날마다 실행. 끝난 한국 장마다 파이썬으로 정할 수 있는 칸만 적어 덧붙인다.

    python experiments/cause-records/cause_kr_daily.py --store /tmp/cause-store [--dry] [--out 시험.jsonl]

읽는 것 = 상태 저장소 기록만(이 저장소의 `state` 원격 브랜치: kr-state · kr-facts · quick-records · broker-reports · cause-records).
종목 이름은 블로그 이름표(names.json — 요청 1회)에서 읽고, 못 읽으면 적지 않고 멈춘다(다음 실행이 이어서 적음). 그 밖에 새로 받는 것 · AI 호출 없음. 쓰는 곳 = records/cause/kr/{연}-{월}.jsonl (덧붙이기만).

하는 일
 1 적을 날 = 기록부의 마지막 한국 날 다음(없으면 START) ~ 어제까지 끝난 한국 장. 다음 날 아침에 적는다 — 그날 저녁 회차의 사건 줄 · 증권사 까닭까지 들어온 뒤.
 2 날 줄(`day`) = 코스피 · 코스닥 등락, 날 가름: 코스피가 MARKET_PCT 넘게 움직인 날만 `전체 날`(업종 ETF 가 모두 지수와 같은 쪽) / `몰린 날`(아니면).
   그 밖은 `해당 없음`. 대상이 없는 날도 날 줄은 남긴다.
 3 원인을 적는 줄 = 전체 날은 시장 줄 · 몰린 날은 몰린 업종(지수보다 더 크게 같은 쪽으로 움직인 업종 ETF) 줄. 판정 칸은 `대기` — 원인 이름은 파이썬이 적지 않는다.
   `us_price` = 바로 앞 미국 장의 판정 기록부 줄(같은 쪽 대상만 · 방향이 다르면 떨어뜨리고 남김 · 없으면 줄 없음). 표시만.
 4 후보 줄(`cands`) = 앞 장 마감 뒤 ~ 그날 장 마감에 알려진, 종목이 붙지 않은 재료 전부(사건 줄 · 제목 묶음). 재료마다 늦어도 알려진 때 · 시각 급 · 그날 가격과의 자리.
   원인을 적는 줄이 있는 날만 싣는다(앞 날들의 재료는 수집기 원본에 그대로 있다).
 5 종목 줄 = 그날 STOCK_PCT 넘게 움직인 종목. 자신의 재료 후보(공시 · 기사 사건 · 제목 · 증권사 까닭 — 그날 + 앞 5거래일)를 싣고,
   그날 장 마감까지 나온 자신의 재료가 없고 위 줄과 이어지면(전체 날 = 시장과 같은 쪽 / 몰린 날 = 업계 묶음이 몰린 업종과 같고 같은 쪽) `따라감`, 아니면 `대기`.
가격은 대상을 고르는 데만 쓴다. 재료의 크기 · 힘은 재지 않는다. 일봉만 읽는다.
"""
import argparse
import collections
import datetime as dt
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "kr-stocks"))
import crash_watch
import design_kit
import kr_filing_times
import market_calendar
import state_git
import universe_kr

RULE = "kr-v0.1"   # v0(12-14 ~ 12-23 줄) = 제목의 재료 줄을 처음 잡힌 회차 값으로 읽음 · v0.1 = 마지막 회차 값(재료 판과 같음)
START = "2026-12-14"                  # 제목에 재료 줄이 붙기 시작한 회차(12-13) 다음 장
MARKET_PCT = crash_watch.CRASH_PCT    # 홈 급락일 카드와 같은 선 — 상승 쪽에도 같은 값
STOCK_PCT = 7.0                       # 종목을 고르는 선(임시) — 상승 · 하락 같은 값
MK = "experiments/kr-stocks/data/records/market"
# 한국 줄 ↔ 같은 쪽 미국 대상 — 널리 알려진 것만(시장 = 지수 셋 · 업종 = 같은 업종 ETF). 없는 업종은 us_price 를 비운다
US_OF = {"시장": ["^GSPC", "QQQ", "IWM"], "반도체": ["SMH", "XLK"], "IT": ["XLK", "SMH"], "은행": ["KBE", "KRE", "XLF"]}
PRICE = re.compile(r"급락|급등|폭락|폭등|약세|강세|특징주|종목NOW|신저가|신고가|붕괴|주가.{0,12}(하락|상승|반토막)|%대\s?[↓↑]|(하락|상승) (마감|출발)")
JOSA = r"(?=[^가-힣]|[은는이가의을를와과도에로만]|$)"   # 두 글자 이하 이름은 다른 낱말의 앞머리에 걸린다 — 뒤에 한글이 오면 조사일 때만
DIR = {"up": "▲", "down": "▼", "mixed": "갈림", "neutral": "–", "positive": "▲", "negative": "▼"}


def js(ref, p): return state_git.json_of(f"state/{ref}:{p}", ROOT)
def jl(ref, p): return state_git.jsonl(f"state/{ref}:{p}", ROOT)
def ls(ref, p): return state_git.ls(f"state/{ref}", p, ROOT)


def kst(t):
    """수집기 createdAt(UTC) → 한국 시각 글."""
    try: return (dt.datetime.strptime((t or "")[:19], "%Y-%m-%dT%H:%M:%S") + dt.timedelta(hours=9)).strftime("%Y-%m-%d %H:%M")
    except ValueError: return ""


def kr_groups():
    """{종목 코드: 업계 묶음} — 정식 종목(universe_kr.BIZ_OF) + 간단 종목(ref/kr_industry_fix.json 의 card). 둘 다 우리 기록."""
    fix = json.load(open(os.path.join(ROOT, "experiments", "ref", "kr_industry_fix.json"), encoding="utf-8"))
    return {**{c: v["group"] for c, v in fix["card"].items()}, **dict(universe_kr.BIZ_OF)}


class Book:
    """여러 날을 이어 적을 때 한 번만 읽는 기록 — 제목 · 종목 없는 사건(수집기 원본 모든 회차) · 공시 · 증권사 까닭 · 업계 묶음."""

    def __init__(self, months):
        self.sources = {}
        hl, line = {}, {}
        for f in ls("kr-facts", "kr/raw/headlines"):
            for h in (js("kr-facts", f) or {}).get("items") or []:
                if h.get("url") and h.get("publishedAt"): hl.setdefault(h["url"], h)   # 같은 주소는 처음 잡힌 줄(제목 글은 잡힌 때의 것)
                if h.get("url") and h.get("map_line"): line[h["url"]] = h["map_line"]   # 재료 줄은 뒤 회차에 붙거나 바뀐다 — 마지막 값
        for u, h in hl.items():
            if u in line: h["map_line"] = line[u]
        self.hl = sorted(hl.values(), key=lambda h: h["publishedAt"])
        self.ev = []
        for f in ls("kr-facts", "kr/raw/facts"):
            o = js("kr-facts", f) or {}
            t = kst(o.get("createdAt"))
            if t: self.ev += [(t, e) for e in o.get("events") or []]
        self.ev.sort(key=lambda x: x[0])
        self.sources["기사 제목"] = len(self.hl) or "기록 없음"
        self.sources["기사 사건"] = len(self.ev) or "기록 없음"
        self.early = {}   # 사건 이름 · 줄기 번호 → 가장 이른 제목 발행 시각
        for h in self.hl:
            for k in (h.get("event"), h.get("thread")):
                if k and (k not in self.early or h["publishedAt"] < self.early[k]): self.early[k] = h["publishedAt"]
        self.dis = [r for m in months for r in jl("quick-records", f"records/disclosures/kr/{m}.jsonl")]
        self.doc = {r["id"]: r for m in months for r in jl("quick-records", f"records/disclosure_docs/kr/{m}.jsonl")}
        self.chain = {r["id"]: r for m in months for r in jl("quick-records", f"records/chains/kr/{m}.jsonl")}
        with state_git.folder("state/quick-records", "records/filing_times/kr", ROOT) as t:
            self.ftime = {"kr/" + no: tm for (_d, no), tm in kr_filing_times.times_of(t).items()}
        self.claims = [r for m in months for r in jl("broker-reports", f"claims/{m}.jsonl") if r.get("market") == "kr"]
        self.sources["공시"] = len(self.dis) or "기록 없음"
        self.sources["증권사 까닭"] = len(self.claims) or "기록 없음"
        self.group = kr_groups()
        self.us = {}

    def us_rows(self, day):
        m = day[:7]
        if m not in self.us:
            self.us[m] = [r for r in jl("cause-records", f"records/cause/us/{m}.jsonl") if r.get("type") == "verdict" and r.get("src") == "자동" and r.get("layer") == "층"]
        return {r["sym"]: r for r in self.us[m] if r["day"] == day}


def spot(day, at_day, hm, ses):
    """재료의 `늦어도 알려진 때`가 그날 가격 움직임의 앞인가 뒤인가 — 한국은 일봉뿐이라 장 전 · 장중 · 장 뒤로만 가른다."""
    if at_day < day: return "앞"
    if at_day > day: return "뒤"
    if not hm: return "그날(때 모름)"
    return "앞(장 전)" if hm < ses[0] else "장중(걸침)" if hm <= ses[1] else "뒤(장 뒤)"


def rets_of(rec, bars, day):
    """{종목 코드: (그날 등락 %, 이름)} — 일봉 기록(수정 종가)이 먼저, 없으면 시장 기록 속 종목 등락."""
    out = {}
    for s, b in bars.items():
        ds = sorted(d for d in b if d <= day)
        if len(ds) > 1 and ds[-1] == day and re.fullmatch(r"\d{6}\.K[SQ]", s): out[s[:6]] = [(b[day] / b[ds[-2]] - 1) * 100, None]
    def walk(o):
        if isinstance(o, dict):
            if o.get("sym") and o.get("ret_1d") is not None and o.get("day") == day and re.fullmatch(r"\d{6}\.K[SQ]", o["sym"]):
                out.setdefault(o["sym"][:6], [o["ret_1d"], None])[1] = o.get("name")
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk({k: rec.get(k) for k in ("top", "groups")})
    return out


def us_price(book, day, unit, ret):
    """원인을 적는 줄의 다른 시장 가격 후보 — 바로 앞 미국 장의 판정 기록부 줄. 미국 장 마감은 한국 06:00 무렵이라 가 급 · 앞(장 전)."""
    if unit not in US_OF: return None
    ud = market_calendar.add_sessions("us", day, -1)
    by = book.us_rows(ud)
    out = {"us_day": ud, "same": [], "diff": [], "none": []}
    for s in US_OF[unit]:
        r = by.get(s)
        if not r or r.get("move") is None: out["none"].append(s); continue
        c = {"sym": s, "name": r.get("name"), "move": r["move"], "verdict": r.get("verdict"), "cause": r.get("cause") or ""}
        out["same" if (r["move"] < 0) == (ret < 0) else "diff"].append(c)
    return out


def wide_cands(book, day, prev, ses):
    """종목이 붙지 않은 재료 — 앞 장 마감 뒤 ~ 그날 장 마감에 알려진 것 전부(자르지 않음). 사건 줄(줄기마다 한 줄) + 제목 묶음(재료 줄이 바깥 요인 B)."""
    lo, hi = f"{prev}T{ses[1]}", f"{day}T{ses[1]}"
    ev = {}
    for t, e in book.ev:
        if t[:10] > day or [s for s in e.get("stocks") or [] if s.get("code")]: continue
        r = ev.setdefault(e.get("thread") or f"{e['event']}|{e.get('cat')}", {"first_run": t, "e": e, "single": True})
        if t <= f"{day} 23:59": r["e"] = e; r["single"] = r["single"] and bool(e.get("single"))
    events = []
    for k, r in ev.items():
        e = r["e"]
        at = min([x for x in (book.early.get(e["event"]), book.early.get(e.get("thread"))) if x] or [""])
        if at[11:19] == "00:00:00": at = ""   # 날짜만 있는 목록은 수집기가 0시로 적는다
        whens = sorted({f.get("when") for f in e.get("facts") or [] if f.get("when") and len(f["when"]) == 10})
        if at:
            if not (lo < at[:16] <= hi): continue
            grade, known, where = "가(제목으로 좁힘)", at[:16].replace("T", " "), spot(day, at[:10], at[11:16], ses)
        else:   # 제목으로 못 좁힌 줄 = 날짜만. 처음 실린 회차가 이 구간이거나 일어난 날이 그날이면 싣는다(회차 시각은 수집 때 — 알려진 때가 아님)
            if not (lo.replace("T", " ") < r["first_run"] <= f"{day} 23:59" or day in whens): continue
            grade, known, where = "나", "", "그날(때 모름)"
        c = {"kind": "사건", "name": e["event"], "thread": e.get("thread") or "", "line": e.get("map_line") or "", "dir": DIR.get(e.get("direction"), e.get("direction") or ""),
             "dirs": [f"{x.get('target')} {DIR.get(x.get('dir'), x.get('dir'))}" for x in e.get("map_dirs") or []], "single": r["single"], "first_run": r["first_run"],
             "known": known, "grade": grade, "spot": where}
        early = [x for x in whens if x < day]
        if early and not where.startswith("앞"): c["note"] = f"일어난 날은 앞({early[-1]}) · 알려진 때는 상한만"
        events.append(c)
    g = collections.OrderedDict()
    for h in book.hl:
        p = h["publishedAt"]
        if not (lo < p[:16] <= hi) or not (h.get("map_line") or "").startswith("B") or h.get("stocks"): continue
        g.setdefault(h.get("event") or h["title"], []).append(h)
    titles = []
    for name, hs in g.items():
        h = hs[0]; p = h["publishedAt"]; zero = p[11:19] == "00:00:00"
        late = [x for x in hs if x["publishedAt"][:10] == day == (x.get("foundAt") or "")[:10] and x["publishedAt"][11:16] < ses[0] <= x["foundAt"][11:16]]
        c = {"kind": "제목", "name": name, "title": h["title"], "url": h["url"], "n": len(hs), "lines": dict(collections.Counter(x["map_line"] for x in hs)),
             "dirs": sorted({f"{x.get('who')} {DIR.get(x.get('dir'), x.get('dir'))}" for x in h.get("dirs") or []}),
             "known": "" if zero else p[:16].replace("T", " "), "grade": "나(0시 값 = 날짜만)" if zero else "가", "spot": spot(day, p[:10], "" if zero else p[11:16], ses),
             "price_titles": sum(1 for x in hs if PRICE.search(x.get("title") or ""))}
        if late: c["late_found"] = {"n": len(late), "found": sorted({x["foundAt"][11:16] for x in late})}   # 장 전 발행 · 장 시작 뒤 처음 잡힌 제목 — 제목 글은 잡힌 때의 것
        titles.append(c)
    return events, titles


def own_cands(book, code, name, day, win, ses):
    """종목 자신의 재료 후보 — 그날 + 앞 5거래일. 공시(접수 시각) · 기사 사건(종목 코드 · 이름) · 제목 묶음 · 증권사 까닭(날짜만)."""
    out = []
    for r in book.dis:
        if r.get("code") != code or r["date"] not in win: continue
        doc, ch = book.doc.get(r["id"]) or {}, book.chain.get(r["id"]) or {}
        tm = r.get("time") or book.ftime.get(r["id"]) or ""
        out.append({"kind": "공시", "id": r["id"], "name": r["title"], "known": f"{r['date']} {tm}".strip(), "grade": "가" if tm else "나", "spot": spot(day, r["date"], tm, ses),
                    "dir": (doc.get("dir") if doc else ch.get("dir")) or "", "how": doc.get("how") or ch.get("how") or "", "chain": ch.get("chain") or ""})
    alias = design_kit.names_label(code) or name
    rx = re.compile(re.escape(alias) + (JOSA if len(alias) <= 2 else ""))
    seen = set()
    for t, e in book.ev:
        if not (win[0] <= t[:10] <= day) or not (any(s.get("code") == code for s in e.get("stocks") or []) or rx.search(e["event"])): continue
        k = e.get("thread") or e["event"]
        if k in seen: continue
        seen.add(k)
        at = min([x for x in (book.early.get(e["event"]), book.early.get(e.get("thread"))) if x] or [""])
        if at[11:19] == "00:00:00": at = ""
        out.append({"kind": "사건", "name": e["event"], "thread": e.get("thread") or "", "line": e.get("map_line") or "", "dir": DIR.get(e.get("direction"), e.get("direction") or ""),
                    "single": bool(e.get("single")), "first_run": t, "known": at[:16].replace("T", " "), "grade": "가(제목으로 좁힘)" if at else "나",
                    "spot": spot(day, at[:10], at[11:16], ses) if at else ("앞" if t[:10] < day else "그날(때 모름)")})
    g = collections.OrderedDict()
    for h in book.hl:
        p = h["publishedAt"]
        if not (win[0] <= p[:10] <= day): continue
        who = " ".join(x.get("who") or "" for x in h.get("dirs") or [])
        if any(s.get("code") == code for s in h.get("stocks") or []) or rx.search(h.get("title") or "") or rx.search(who): g.setdefault((p[:10], h.get("event") or h["title"]), []).append(h)
    for (d, nm), hs in g.items():
        h = hs[0]; p = h["publishedAt"]; zero = p[11:19] == "00:00:00"
        out.append({"kind": "제목", "name": nm, "title": h["title"], "url": h["url"], "n": len(hs), "lines": dict(collections.Counter(x.get("map_line") or "없음" for x in hs)),
                    "known": p[:10] if zero else p[:16].replace("T", " "), "grade": "나(0시 값 = 날짜만)" if zero else "가", "spot": spot(day, p[:10], "" if zero else p[11:16], ses),
                    "price_titles": sum(1 for x in hs if PRICE.search(x.get("title") or "")) if d == day else 0})
    for r in book.claims:
        if r.get("stock_code") == code and r["date"] in win:
            out.append({"kind": "증권사 까닭", "id": r.get("key"), "name": f"{r.get('broker')} · {r.get('tag')} · {r.get('point')}", "dir": r.get("dir") or "", "known": r["date"], "grade": "나",
                        "spot": "앞" if r["date"] < day else "그날(때 모름)"})
    return out


def kr_day_rows(book, day, run):
    """한 날의 줄들 — 날 줄 · 원인을 적는 줄 · 후보 줄 · 종목 줄."""
    y = day[:4]
    rec = js("kr-state", f"{MK}/{y}/{day}.json")
    prev = market_calendar.add_sessions("kr", day, -1)
    win = [market_calendar.add_sessions("kr", day, -k) for k in range(5, -1, -1)]
    s = market_calendar.session("kr", day); ses = (s.open.strftime("%H:%M"), s.close.strftime("%H:%M"))
    bars = collections.defaultdict(dict)
    for ref, p in (("quick-records", "records/bars/kr/{}.jsonl"), ("kr-state", "experiments/kr-stocks/data/records/bars/{}.jsonl")):
        for m in sorted({prev[:7], day[:7]}):
            for r in jl(ref, p.format(m)):
                if r.get("adj"): bars[r["id"]][r["date"]] = r["adj"]
    k, q = rec["idx"]["^KS11"], rec["idx"]["^KQ11"]
    side = "하락" if k["ret"] <= -MARKET_PCT else "상승" if k["ret"] >= MARKET_PCT else ""
    sgn = -1 if side == "하락" else 1
    sectors = {x["theme"]: x["ret_1d"] for x in rec["sectors"]}
    base = {"src": "자동", "day": day, "market": "kr", "rule": RULE}
    rows, tops = [], []
    if side:
        with_idx = [t for t, v in sectors.items() if v * sgn > 0]
        kind = "전체 날" if len(with_idx) == len(sectors) else "몰린 날"
        crowd = [t for t, v in sorted(sectors.items(), key=lambda x: x[1] * sgn, reverse=True) if v * sgn > k["ret"] * sgn]   # 지수보다 더 크게 같은 쪽으로 — 크게 움직인 순
        if kind == "몰린 날" and not crowd: crowd = [max(sectors, key=lambda t: sectors[t] * sgn)]
    else:
        kind, crowd = "해당 없음", []
    idx_row = lambda sym, nm, v: {"type": "verdict", **base, "day_kind": kind, "layer": "시장", "unit": "시장", "sym": sym, "name": nm, "ret": round(v["ret"], 2),
                                  "gap": round(v["gap"], 2), "intra": round(v["intra"], 2)}
    if kind == "전체 날":
        r = idx_row("^KS11", "코스피", k); r.update(verdict="대기", pending="원인 이름", cands_ref=day, us_price=us_price(book, day, "시장", k["ret"])); rows.append(r); tops = ["시장"]
        if q["ret"] * sgn > 0: r = idx_row("^KQ11", "코스닥", q); r.update(verdict="따라감", follows="시장", basis="전체 날 · 코스피와 같은 쪽"); rows.append(r)
    elif kind == "몰린 날":
        for t in crowd:
            rows.append({"type": "verdict", **base, "day_kind": kind, "layer": "업종", "unit": t, "sym": next(x["etf"] for x in rec["sectors"] if x["theme"] == t), "name": t + " ETF",
                         "ret": round(sectors[t], 2), "verdict": "대기", "pending": "원인 이름", "cands_ref": day, "us_price": us_price(book, day, t, sectors[t])})
        tops = crowd
        for sym, nm, v in (("^KS11", "코스피", k), ("^KQ11", "코스닥", q)):
            if v["ret"] * sgn > 0: r = idx_row(sym, nm, v); r.update(verdict="따라감", follows=crowd[0], basis="업종 ETF", crowd=crowd); rows.append(r)
    if tops:
        ev, ti = wide_cands(book, day, prev, ses)
        rows.append({"type": "cands", **base, "from": f"{prev} {ses[1]}", "to": f"{day} {ses[1]}", "events": ev, "titles": ti})
    for code, (v, nm) in sorted(rets_of(rec, bars, day).items(), key=lambda x: x[1][0]):
        if abs(v) < STOCK_PCT: continue
        name = design_kit.names_label(code) or nm
        if not name: continue   # 이름표에 없는 코드는 우리 종목이 아님
        own = own_cands(book, code, name, day, win, ses)
        today = [c for c in own if c["spot"] in ("앞(장 전)", "장중(걸침)", "그날(때 모름)")]
        grp = book.group.get(code, "")
        r = {"type": "verdict", **base, "day_kind": kind, "layer": "종목", "sym": code, "name": name, "ret": round(v, 2), "group": grp, "own": own, "own_today": len(today)}
        same = side and v * sgn > 0
        if same and not today and kind == "전체 날": r.update(verdict="따라감", follows="시장", basis="전체 날 · 시장과 같은 쪽")
        elif same and not today and kind == "몰린 날" and grp in tops: r.update(verdict="따라감", follows=grp, basis=f"업계 묶음 기록({grp})")
        else: r.update(verdict="대기", pending="원인 이름")
        rows.append(r)
    n = sum(1 for r in rows if r["type"] == "verdict")
    day_row = {"type": "day", **base, "day_kind": kind, "side": side, "crowd": crowd, "kospi": round(k["ret"], 2), "kosdaq": round(q["ret"], 2),
               "sectors": {t: round(v, 2) for t, v in sectors.items()}, "n": n, "sources": book.sources, "run": run}
    return [day_row] + rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--dry", action="store_true", help="기록부에 쓰지 않고 할 일만 보여 줌")
    ap.add_argument("--out", help="--dry 일 때 줄을 이 파일에 씀(시험)")
    a = ap.parse_args()
    base = os.path.join(a.store, "records", "cause", "kr")
    done = set()
    for p in sorted(glob.glob(os.path.join(base, "*.jsonl"))):
        done |= {json.loads(x)["day"] for x in open(p, encoding="utf-8") if x.strip() and '"src": "자동"' in x}
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d")
    have = sorted(f.split("/")[-1][:-5] for y in sorted({START[:4], today[:4]}) for f in ls("kr-state", f"{MK}/{y}"))
    days = [d for d in have if START <= d < today and d not in done and d > max(done, default="")]
    print(f"[한국 기록부] 적을 날 {len(days)}: {' · '.join(days) or '없음'}")
    if not days: return
    if not design_kit.names_keys(): sys.exit("[한국 기록부] 종목 이름표를 못 읽음 — 적지 않고 멈춤(이름 없는 종목 줄이 빠지지 않게)")
    months = sorted({market_calendar.add_sessions("kr", days[0], -5)[:7]} | {d[:7] for d in days})
    book = Book(months)
    run = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    out = []
    for d in days:
        rows = kr_day_rows(book, d, run); out += rows
        dr = rows[0]; v = collections.Counter(r["verdict"] for r in rows if r["type"] == "verdict")
        c = next((r for r in rows if r["type"] == "cands"), None)
        print(f"  {d} 코스피 {dr['kospi']:+.2f} · {dr['day_kind']}{'(' + ' · '.join(dr['crowd']) + ')' if dr['crowd'] else ''} · 줄 {dr['n']}({' · '.join(f'{x} {n}' for x, n in v.items())})"
              + (f" · 후보 사건 {len(c['events'])} · 제목 묶음 {len(c['titles'])}" if c else ""))
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out)
    print(f"[한국 기록부] 줄 {len(out)} · {len(text.encode()) // 1024} KB")
    if a.dry:
        if a.out: open(a.out, "w", encoding="utf-8").write(text)
        return
    os.makedirs(base, exist_ok=True)
    by = collections.defaultdict(list)
    for r in out: by[r["day"][:7]].append(r)
    for m, rs in sorted(by.items()):
        with open(os.path.join(base, m + ".jsonl"), "a", encoding="utf-8") as f:
            for r in rs: f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"덧붙임 kr/{m}.jsonl {len(rs)}줄")


if __name__ == "__main__":
    main()
