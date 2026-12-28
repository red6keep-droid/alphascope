"""알파스코프 시황 해설 — 수집기에 보내는 묶음 파일 briefing/{날짜}-{am|pm}.json 만들기.

수집기(News-sub)가 시황 해설을 쓰고, 블로그는 이 묶음(이미 계산해 공개한 사실)만 보낸다.
형식 기준 문서: News-doc `요청-알파스코프-시황-해설.md` 4절 (형식은 블로그가 정하고, 바꾸면 v 를 올린다).

- AI 호출 0. 파이썬으로 공개 파일만 묶는다.
- 재료는 **사이트에 이미 공개한 것만**: gh-pages data.json(미국 지수 · 대형주 · 업종) · kr.json(한국) · hypo.json(증시 전망)
  · news.json(뉴스 요약 줄) + 데일리 리포트 입력의 일정(calendar) · VIX.
  issues.json(이슈 모니터링)은 관리자 미리보기 단계라 넣지 않는다.
- 상한 · 자르기 없음: 읽는 쪽이 수집기 하루 2번뿐이라 크기가 문제 되지 않고, 무엇을 쓸지는 수집기가 고른다(조용히 버리지 않기).
- am = 미국 마감(한국 아침 07:30 KST 무렵, 미국 데일리 리포트 실행 끝), pm = 한국 마감(16:30 KST 무렵, 한국 증시 리포트 실행 끝).
- pm 의 미국 일정은 그날 am 묶음의 calendar 를 다시 쓴다(한국 실행에는 일정 수집이 없다 — 일정 API 를 두 번 부르지 않음).
- 월요일 am(Q18, 2026-11-16): 미국 리포트가 월요일 아침엔 안 돌므로 토요일 실행이 월요일 묶음도 같이 만든다
  (`ahead: true`, generated = 토요일). 금요일 미국 마감 숫자 + 월요일 밤 미국 일정 + 월요일 한국장 시작 줄.
  토요일 am 묶음은 한국장이 쉬므로 장 시작 줄이 없다.
- next_session 줄마다 kind: open(한국장 시작 줄, Q17) · event(일정). event 는 us_day(미국 날짜)도 준다.

사용:
  python build_briefing.py --slot am --report-input experiments/daily-report/output/report_input.json --out-dir deploy-briefing
  python build_briefing.py --slot pm --kr deploy/kr.json --out-dir deploy-briefing
"""

import argparse
import datetime
import json
import os
import sys
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kr-stocks"))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))   # experiments/ — 공용 장 달력. 뒤에 붙여 같은 이름 파일을 가리지 않게
import market_calendar as MC  # noqa: E402  장 시각 원본 = 공용 장 달력
import price_source  # noqa: E402  야후에 빠진 장날 종가의 예비 출처
import universe_kr  # noqa: E402,F401
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "news-posts"))
import fact_rule as FR  # noqa: E402  한국 사실 싣는 규칙 = 수집기 eligible(67 · 68절)
import kr_day_kind  # noqa: E402  날 가름 · 몰린 업종 · 그 업종의 재료 — 한국 증시 리포트 머리 문장과 같은 함수


def kr_open_time(d):
    """한국장 여는 시각 — 공용 장 달력(수능일 · 새해 첫 거래일 10:00, 그 밖 09:00). 휴장이면 09:00(부르는 쪽이 거래일만 넘긴다)."""
    s = MC.session("kr", d)
    return f"{s.open:%H:%M}" if s else "09:00"

V = 1
KST = ZoneInfo("Asia/Seoul")
NY = ZoneInfo("America/New_York")
RAW = "https://raw.githubusercontent.com/red6keep-droid/alphascope/gh-pages"
SITE = "https://www.newfact.app"
UA = {"User-Agent": "alpha-scope/market-briefing"}

# 일정 이름 (collect_calendar.py kind) · 발표 시각(뉴욕 기준)
EVENT_NAME = {
    "CPI": "미국 소비자물가(CPI)",
    "NFP": "미국 고용보고서",
    "GDP": "미국 GDP",
    "PCE": "미국 PCE 물가",
    "CLAIMS": "미국 주간 실업수당 청구",
    "FOMC": "FOMC 금리 결정",
    "OPEX": "미국 월간 옵션 만기",
}
EVENT_NY_TIME = {"CPI": (8, 30), "NFP": (8, 30), "GDP": (8, 30), "PCE": (8, 30), "CLAIMS": (8, 30), "FOMC": (14, 0)}
US_NAME = {"NVDA": "엔비디아", "AAPL": "애플", "MSFT": "마이크로소프트", "GOOGL": "알파벳", "AMZN": "아마존",
           "META": "메타", "AVGO": "브로드컴", "TSLA": "테슬라", "BRK-B": "버크셔 해서웨이", "LLY": "일라이 릴리"}
KIND_DIR = {"positive": "up", "negative": "down", "neutral": "flat"}


def _get_json(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        print(f"[묶음] 읽기 실패 {url}: {e}")
        return None


def _load(path_or_none, name):
    """로컬 파일이 있으면 그것(방금 만든 값), 없으면 gh-pages 공개 주소."""
    if path_or_none and os.path.exists(path_or_none):
        with open(path_or_none, encoding="utf-8") as f:
            return json.load(f)
    return _get_json(f"{RAW}/{name}")


def _r(x, n=2):
    return None if x is None else round(float(x), n)


def _kst_time(day, kind):
    """뉴욕 발표 시각 → KST 'HH:MM' (다음 날이면 '(다음 날)')."""
    hm = EVENT_NY_TIME.get(kind)
    if not hm:
        return "장중" if kind == "OPEX" else ""
    d = datetime.date.fromisoformat(day)
    ny = datetime.datetime(d.year, d.month, d.day, hm[0], hm[1], tzinfo=NY)
    k = ny.astimezone(KST)
    return k.strftime("%H:%M") + (" (다음 날)" if k.date() > d else "")


def _prev_weekday(d):
    """d 직전 평일(미국 장 날짜 후보). 휴장은 data.json trade_date 와 대조해 session 으로 걸러진다."""
    d -= datetime.timedelta(days=1)
    while d.weekday() >= 5:
        d -= datetime.timedelta(days=1)
    return d


def _event_rows(calendar, day):
    """calendar(14일) 중 그 미국 날짜의 일정 → [{time, what, market, kind: event, us_day}] (time 은 KST)."""
    out = []
    for r in (calendar or {}).get("items") or []:
        if r.get("day") != day:
            continue
        kind = r.get("kind")
        if kind == "EARNINGS":
            sym = r.get("symbol", "")
            out.append({"time": "장 마감 뒤" if r.get("after_close") else "장 시작 전",
                        "what": f"{US_NAME.get(sym, sym)} 실적 발표", "market": "US", "kind": "event", "us_day": day})
        elif kind in EVENT_NAME:
            out.append({"time": _kst_time(day, kind), "what": EVENT_NAME[kind], "market": "US", "kind": "event", "us_day": day})
    return out


def _news(news):
    rows = []
    for x in (news or {}).get("items") or []:
        t = x.get("title_ko") or x.get("title")
        if not t:
            continue
        rows.append({"title": t, "lines": x.get("lines") or [], "source": x.get("source") or "",
                     "published": x.get("published") or ""})
    return rows


KR_FACTS_MIN_SOURCES = FR.MIN_SOURCES   # news_render.FACTS_MIN_SOURCES 와 같은 규칙(fact_rule) — 수집기 eligible, 옛 문서는 2곳 이상


def _kr_news(day_kst, facts_doc):
    """pm 묶음 news = 한국 기사 공용 저장소(kr-facts.json)의 그날 사건(보도 2곳 이상) — 12-08 전에는 빈 칸이었다.
    news_render.fact_events 와 같은 고르기(그날 가장 늦은 실행 문서만 · 많이 보도된 순)를 여기서 다시 한다:
    kr-facts.yml(설치 가벼움)에서도 돌게 news_render 를 부르지 않는다. 줄 꼴 = am 묶음 news 와 같게(title · lines · source · published).
    언론사 이름은 넣지 않는다(한국 화면 규칙 — 출처 = `보도 n곳`)."""
    d = facts_doc or {}
    if d.get("day") != day_kst:
        return []
    docs = d.get("facts") or []
    runs = {}
    for doc in docs:
        r = str(doc.get("run"))
        runs[r] = max(runs.get(r, ""), str(doc.get("createdAt") or ""))
    if not runs:
        return []
    last = max(runs, key=runs.get)
    seen, evs = set(), []
    for doc in docs:
        if str(doc.get("run")) != last:
            continue
        for e in doc.get("events") or []:
            if e.get("event") in seen or not FR.event_ok(e, KR_FACTS_MIN_SOURCES):
                continue
            seen.add(e.get("event"))
            evs.append(dict(e, at=str(doc.get("createdAt") or "")))
    evs.sort(key=lambda e: -(e.get("sourceCount") or 0))
    rows = []
    for e in evs:
        lines = []
        for f in e.get("facts") or []:
            if not FR.fact_ok(f, KR_FACTS_MIN_SOURCES):
                continue
            line = (f.get("what") or "").strip()
            q = f.get("quote") or {}
            if q.get("verified") and not q.get("anonymous") and q.get("text"):
                line += f' "{q["text"]}"'
            if line:
                lines.append(line)
        if not lines:
            continue
        try:
            at = datetime.datetime.fromisoformat(e["at"].replace("Z", "+00:00")).astimezone(KST).isoformat(timespec="minutes")
        except ValueError:
            at = e["at"]
        # sources(보도한 곳 수) · cat(분야 코드) · direction(up · down · neutral) = 받는 쪽이 사건 무게를 셈하는 칸(공용 저장소 사건 값 그대로)
        rows.append({"title": e.get("event"), "lines": lines, "source": f"보도 {e.get('sourceCount')}곳", "published": at,
                     "sources": e.get("sourceCount"), "cat": e.get("cat"), "direction": e.get("direction")})
    return rows


def _hypotheses(hypo, market):
    rows = []
    for x in (hypo or {}).get("open") or []:
        if x.get("market") != market:
            continue
        # state · state_day · note = 그날 증시 전망 타임라인 마지막 줄(국면 이름 · 날짜 · 문장), end_day = 판정 기한 — 주간 묶음이 주 초 → 주말로 잇는다
        rows.append({"label": x.get("title"), "event": x.get("event"), "url": x.get("url"), "dir": None,
                     "state": x.get("state"), "state_day": x.get("state_day"), "note": x.get("note"), "end_day": x.get("end_day")})
    return rows


def _hypo_closed(hypo, market):
    """요즘 판정 난 전망(hypo.json closed) 가운데 그 나라 것 — 주간 묶음이 주 안에 끝난 전망을 읽는다."""
    return [{k: x.get(k) for k in ("title", "url", "day", "result", "happened", "note")}
            for x in (hypo or {}).get("closed") or [] if x.get("market") == market]


def build_am(day_kst, report_input, data=None, hypo=None, news=None):
    data = data if data is not None else (_load(None, "data.json") or {})
    hypo = hypo if hypo is not None else _load(None, "hypo.json")
    news = news if news is not None else _load(None, "news.json")
    d = datetime.date.fromisoformat(day_kst)
    us_day = _prev_weekday(d).isoformat()   # 직전 미국 장 날짜 (월요일 → 금요일)
    session = "open" if data.get("trade_date") == us_day else "closed"

    indices = [{"name": i.get("name"), "close": _r(i.get("p")), "chg_pct": _r(i.get("cp"))} for i in data.get("indices") or []]
    sectors = sorted(({"name": s.get("name"), "chg_pct": _r(s.get("cp"))} for s in data.get("sectors") or []),
                     key=lambda s: s["chg_pct"] if s["chg_pct"] is not None else 0)
    movers = sorted(({"name": US_NAME.get(s.get("s"), s.get("s")), "ticker": s.get("s"), "chg_pct": _r(s.get("cp"))}
                     for s in data.get("stocks") or []), key=lambda m: -abs(m["chg_pct"] or 0))

    signals = []
    ups = sum(1 for s in sectors if (s["chg_pct"] or 0) > 0)
    downs = sum(1 for s in sectors if (s["chg_pct"] or 0) < 0)
    if sectors:
        signals.append({"name": "업종 폭", "text": f"11개 업종 중 상승 {ups} · 하락 {downs}",
                        "dir": "up" if ups > downs else "down" if downs > ups else "flat"})
    vix = ((report_input or {}).get("macro") or {}).get("vix") or {}
    if vix.get("value") is not None:   # 수준만 있고 전날 대비가 없어 방향을 못 정함 → flat (근거 건수에 안 셈)
        signals.append({"name": "VIX", "text": f"VIX {vix['value']}", "dir": "flat", "date": vix.get("date")})

    calendar = (report_input or {}).get("calendar")
    # 관전 포인트 후보 맨 앞 = 한국장 시작 줄(Q16): 지난밤 가장 크게 움직인 업종 · 대형주. 숫자는 close 와 같다
    nxt = _event_rows(calendar, day_kst)
    if session == "open" and MC.is_session("kr", d):   # 한국장이 쉬는 날(토요일 · 성탄 · 연말 폐장 · 새해 첫날 등)은 장 시작 줄 없음
        pct = lambda x: f"{x:+.2f}%".replace("-", "−")
        top_s = max((x for x in sectors if x["chg_pct"] is not None), key=lambda x: abs(x["chg_pct"]), default=None)
        top_m = next((m for m in movers if m["chg_pct"] is not None), None)
        parts = ([f"{top_s['name']} 업종 {pct(top_s['chg_pct'])}"] if top_s else []) + ([f"{top_m['name']} {pct(top_m['chg_pct'])}"] if top_m else [])
        if parts:
            when = "지난밤 미국 " if us_day == (d - datetime.timedelta(days=1)).isoformat() else "지난 금요일 미국 "
            nxt.insert(0, {"time": kr_open_time(d), "what": when + " · ".join(parts) + " 뒤 한국장 첫 반응",
                           "market": "KR", "kind": "open"})
    return {
        "v": V, "date": day_kst, "slot": "am", "market": "US", "session": session, "trade_date": data.get("trade_date"),
        "close": {"indices": indices, "sectors": sectors, "movers": movers},
        "signals": signals,
        "hypotheses": _hypotheses(hypo, "us"),
        "hypotheses_closed": _hypo_closed(hypo, "us"),
        "news": _news(news),
        # 아침 편 관전 포인트 = 오늘 한국장. 한국 일정 재료는 아직 없어 오늘 밤(KST) 미국 일정을 같이 준다.
        "next_session": {"market": "KR", "items": nxt},
        "calendar": calendar,   # pm 묶음이 다시 쓴다
        "links": {"report": f"{SITE}/search/label/%EB%AF%B8%EA%B5%AD%20%EC%A6%9D%EC%8B%9C%20%EB%A6%AC%ED%8F%AC%ED%8A%B8",
                  "forecast": (hypo or {}).get("list_url")},
    }


LISTS_URLS = ("https://alpha-scope.pages.dev/{m}/_lists.json",
              "https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@quick-{m}/{m}/_lists.json")
SECTOR11 = {"기술", "커뮤니케이션", "경기 소비재", "필수 소비재", "헬스케어", "금융", "산업재", "소재", "에너지", "유틸리티", "부동산"}


def read_lists_doc(m):
    """종목 모아보기 목록 파일(간단 종목 실행이 매일 올림, build_lists.py) — 읽는 순서 = stock_lists.js 와 같다. 못 받으면 None."""
    for url in LISTS_URLS:
        doc = _get_json(url.format(m=m))
        if doc and doc.get("rows"):
            return doc
    return None


def sectors_from_lists(doc, day):
    """업종 등락 = 종목 모아보기 `업종` 탭 지도와 같은 셈.
    목록 파일의 그날 종목 전체(한국 약 350) · 같은 업종 분류(GICS 11) · 단순 평균(stock_lists.js heatmap avg).
    옛 셈 = kr.json 업종 묶음의 대형주 1~3개 평균 → 커뮤니케이션이 SK텔레콤 하나에 끌려 −6.63%(업종 탭 −3.08%), 경기 소비재 = 현대차 · 기아 둘(−4.14%, 업종 탭 −1.44%).
    목록 파일 날짜가 장 날짜와 다르면 None (부르는 쪽이 옛 셈으로). `기타`(분류 못 한 종목)는 업종이 아니라 뺀다."""
    if not doc or not day or doc.get("d") != day:
        return None
    by = {}
    for r in doc.get("rows") or []:
        if r.get("r") is not None and r.get("s") in SECTOR11:
            by.setdefault(r["s"], []).append(r["r"])
    return [{"name": k, "chg_pct": _r(sum(v) / len(v)), "n": len(v)} for k, v in by.items()] or None


def _day_kind(trade_day, indices, kr_record, raw_facts, until="23:59"):
    """pm 묶음 day_kind = 그날 움직임이 시장 전체였나 어느 업종에 몰렸나 + 몰린 업종의 재료(그날 + 앞 5거래일 사건 줄, 보도 2곳 이상).
    업종 = 한국 증시 리포트의 업종 ETF 12개(리포트가 방금 쓴 그날 시장 기록에서 읽음 — close.sectors 의 큰 묶음 평균과 다른 값이다).
    코스피가 선(±2%) 안이면 kind = `해당 없음`. 기록 · 원본을 못 읽으면 None 또는 빈 칸 — 묶음은 그대로 나간다. 원인을 정한 것이 아니다."""
    try:
        with open(os.path.join(kr_record, trade_day[:4], f"{trade_day}.json"), encoding="utf-8") as f:
            rec = json.load(f)
        kospi = next(i["chg_pct"] for i in indices if i.get("name") == "코스피" and i.get("chg_pct") is not None)
        sectors = {x["theme"]: x["ret_1d"] for x in rec.get("sectors") or [] if x.get("ret_1d") is not None}
        return kr_day_kind.evening(trade_day, kospi, sectors, raw_dir=raw_facts, until=until)
    except Exception as e:  # noqa: BLE001
        print(f"[묶음] 날 가름 못 만듦 — 칸을 비움: {str(e)[:100]}")
        return None


def build_pm(day_kst, kr_path, kr_record=None, raw_facts=None):
    kr = _load(kr_path, "kr.json") or {}
    hypo = _load(None, "hypo.json")
    session = "open" if kr.get("day") == day_kst else "closed"

    stocks = kr.get("stocks") or []
    movers = sorted(({"name": s.get("name"), "ticker": s.get("s"), "chg_pct": _r(s.get("cp"))} for s in stocks),
                    key=lambda m: -abs(m["chg_pct"] or 0))
    by_sym = {s.get("s"): s for s in stocks}
    sectors = sectors_from_lists(read_lists_doc("kr"), kr.get("day"))
    sectors_basis = "lists"
    if not sectors:   # 목록 파일이 아직 그날 것이 아니면(간단 종목 실행 17:01 전) 옛 셈 — 발행기가 글을 낼 때 목록 파일로 다시 셈한다
        sectors, sectors_basis = [], "kr-top"
        for g in kr.get("sectors") or []:
            cps = [by_sym[x]["cp"] for x in g.get("syms") or [] if x in by_sym and by_sym[x].get("cp") is not None]
            if cps:
                sectors.append({"name": g.get("sector"), "chg_pct": _r(sum(cps) / len(cps)), "n": len(cps)})
    print(f"[묶음] 업종 {len(sectors)}개 — {'종목 모아보기 목록 전체 평균' if sectors_basis == 'lists' else '대형주 묶음 평균(목록 파일 아직 없음)'}")
    # dir = 주가 쪽 방향(Q10): 밤사이 미국 EWY 상승 · 외국인 순매수 · 원화 강세 = up. 시장 열기(거래대금)는 방향이 아니라 늘 flat
    signals = [{"name": f.get("title"), "text": f"{f.get('state')} — {f.get('sub')}",
                "dir": "flat" if f.get("title") == "시장 열기" else KIND_DIR.get(f.get("kind"), "flat")}
               for f in kr.get("flows") or []]

    am = _get_json(f"{RAW}/briefing/{day_kst}-am.json") or {}
    indices = [{"name": i.get("name"), "close": _r(i.get("close")), "chg_pct": _r(i.get("chg_pct"))}
               for i in kr.get("indices") or [] if i.get("day") == kr.get("day")]
    return {
        "v": V, "date": day_kst, "slot": "pm", "market": "KR", "session": session, "trade_date": kr.get("day"),
        # 코스피 · 코스닥 종가 = kr.json indices(2026-11-17, 수집기 14절 장 날짜 첫 줄) — 봉 날짜가 장 날짜와 같은 것만. 옛 kr.json 이면 빈 칸
        "close": {"indices": indices,
                  "sectors": sectors, "sectors_basis": sectors_basis, "movers": movers,
                  # 외국인 순매수(코스피 · 코스닥 · 20일 누적 · 연속) · 원/달러 · 국고채 3년 — kr.json figures 그대로, 칸마다 day(ECOS 는 하루 늦는 날이 있어 거르지 않고 날짜로 알림, 수집기 Q20)
                  "figures": kr.get("figures") or []},
        "signals": signals,
        # 날 가름(2026-12-25) — 장이 선 날만. 수집기가 이 칸을 읽기 전까지 글은 달라지지 않는다
        "day_kind": _day_kind(kr.get("day"), indices, kr_record, raw_facts) if session == "open" and kr_record else None,
        "hypotheses": _hypotheses(hypo, "kr"),
        "hypotheses_closed": _hypo_closed(hypo, "kr"),
        "news": _kr_news(day_kst, _get_json(f"{RAW}/kr-facts.json")),   # 16:10 판 = 12:40 받기분, 16:15 받기(장 마감 기사, 1차 16:40 재료) · 18:20 받기(2차)에 kr-facts.yml 이 이 칸만 다시 씀
        "news_at": datetime.datetime.now(KST).isoformat(timespec="seconds"),
        "next_session": {"market": "US", "items": _event_rows(am.get("calendar"), day_kst)},
        "links": {"report": f"{SITE}/search/label/%ED%95%9C%EA%B5%AD%20%EC%A6%9D%EC%8B%9C%20%EB%A6%AC%ED%8F%AC%ED%8A%B8",
                  "forecast": (hypo or {}).get("list_url")},
    }


CLOSE_INDEX = {"US": ("^GSPC", "S&P", "us"), "KR": ("^KS11", "코스피", "kr")}
CLOSE_TOL = 0.1   # %p — 묶음 등락률과 야후 종가 등락률의 차이가 이보다 크면 장중 값으로 본다


def _yahoo_chart(sym):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(sym)}?range=10d&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))["chart"]["result"][0]


def close_problem(out, chart=None, now=None, fallback=None):
    """묶음의 대표 지수 등락률이 그 장 종가 기준인가 — 아니면 까닭 한 줄, 맞거나 가릴 수 없으면 None.
    늦게 돈 실행이 장중 값으로 묶음을 만들면 시황 글 · 전장 일지까지 장중 값이 된다. 야후 지수의 마지막 거래 시각 · 종가와 대조한다.
    앞 장 봉이 야후에 없으면 예비 출처(price_source.close_on, 시험은 fallback)의 종가로 대조한다.
    못 받음 · 예비 출처에도 앞 장 종가 없음 · 그 장 봉 없음은 가릴 수 없는 것으로 보고 넘긴다(묶음이 빠지면 시황이 안 나간다)."""
    if out.get("session") != "open" or not out.get("trade_date") or out.get("market") not in CLOSE_INDEX:
        return None
    sym, key, mkt = CLOSE_INDEX[out["market"]]
    mine = next((i.get("chg_pct") for i in (out.get("close") or {}).get("indices") or [] if key in str(i.get("name") or "") and i.get("chg_pct") is not None), None)
    day = out["trade_date"]
    ses = MC.session(mkt, day)
    if mine is None or not ses:
        return None
    try:
        r = chart or _yahoo_chart(sym)
        m, q = r["meta"], r["indicators"]["quote"][0]["close"]
        tz = MC.TZ[mkt]
        bars = {datetime.datetime.fromtimestamp(t, tz).date().isoformat(): q[i] for i, t in enumerate(r.get("timestamp") or [])}
        last_t = datetime.datetime.fromtimestamp(m["regularMarketTime"], tz)
    except Exception as e:  # noqa: BLE001
        print(f"[묶음] 종가 대조 못 함 — 야후 {sym} 못 받음({str(e)[:80]})")
        return None
    if last_t.date().isoformat() == day and last_t < ses.close - datetime.timedelta(minutes=2):
        if (now or datetime.datetime.now(datetime.timezone.utc)) < ses.close:
            return f"{key} 마지막 거래 {last_t:%H:%M} — 그 장 마감({ses.close:%H:%M}) 전"
        print(f"[묶음] 종가 대조 못 함 — 야후 {sym} 마지막 거래 {last_t:%H:%M}(지연 시세가 아직 마감 전)")
        return None
    prev_day = MC.prev_session(mkt, day)
    prev = bars.get(prev_day)
    if not prev:   # 야후에 앞 장 봉이 빠진 날(12-24: 12-22 없음 → 이틀치 등락이 그대로 나감) — 예비 출처 종가로 대조
        try:
            prev = (fallback or price_source.close_on)(sym, prev_day)
        except Exception as e:  # noqa: BLE001
            print(f"[묶음] 앞 장 종가 예비 출처 실패({str(e)[:80]})")
        if prev:
            print(f"[묶음] 야후 {sym} 에 {prev_day} 봉 없음 — 예비 출처 종가 {prev:,.2f} 로 대조")
    last = bars.get(day) or (m.get("regularMarketPrice") if last_t.date().isoformat() == day else None)
    if not prev or not last:
        print(f"[묶음] 종가 대조 못 함 — 야후 {sym} {day} 봉 또는 앞 장 종가 없음")
        return None
    real = (last / prev - 1) * 100
    if abs(real - mine) > CLOSE_TOL:
        return f"{key} 등락률 묶음 {mine:+.2f}% · 종가 기준 {real:+.2f}%"
    print(f"[묶음] 종가 대조 맞음 — {key} 묶음 {mine:+.2f}% · 야후 {real:+.2f}%")
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slot", choices=["am", "pm"], required=True)
    ap.add_argument("--date", help="KST 날짜 YYYY-MM-DD (기본 오늘)")
    ap.add_argument("--report-input", help="am: 데일리 리포트 report_input.json (일정 · VIX)")
    ap.add_argument("--kr", help="pm: 방금 만든 kr.json (없으면 공개 주소)")
    ap.add_argument("--out-dir", default="deploy-briefing")
    ap.add_argument("--kr-record", help="pm: 한국 증시 리포트가 쓴 그날 시장 기록 폴더(kr-stocks/data/records/market) — 날 가름의 업종 ETF 등락")
    ap.add_argument("--raw-facts", help="pm: 수집기 원본 사건 폴더(kr/raw/facts) — 몰린 업종의 재료. 없으면 그 칸만 비움")
    ap.add_argument("--refresh-news", metavar="KR_FACTS_JSON",
                    help="pm: 이미 올라간 그날 묶음의 news 칸만 이 kr-facts 파일로 다시 씀(kr-facts.yml 18:20 — 저녁 2차 재료). 묶음이 없거나 사건이 늘지 않으면 파일을 만들지 않는다")
    a = ap.parse_args()

    day = a.date or datetime.datetime.now(KST).date().isoformat()
    if a.refresh_news:
        old = _get_json(f"{RAW}/briefing/{day}-pm.json")
        if not old or old.get("date") != day:
            print(f"[묶음] {day}-pm 묶음이 아직 없음 — news 다시 쓰기 건너뜀")
            return 0
        with open(a.refresh_news, encoding="utf-8") as f:
            news = _kr_news(day, json.load(f))
        if news == (old.get("news") or []) and not (a.raw_facts and (old.get("day_kind") or {}).get("crowd")):
            print(f"[묶음] {day}-pm news 그대로({len(news)}건) — 올리지 않음")
            return 0
        old["news"], old["news_at"] = news, datetime.datetime.now(KST).isoformat(timespec="seconds")   # generated 는 그대로(묶음 숫자는 16:10 판)
        dk = old.get("day_kind") or {}
        if a.raw_facts and dk.get("crowd"):   # 몰린 업종의 재료도 방금 받은 회차까지로 다시(날 가름 · 몰린 업종은 16:10 판 그대로)
            try:
                dk["materials"] = kr_day_kind.crowd_materials(kr_day_kind.raw_events(a.raw_facts), old.get("trade_date") or day,
                                                              [c["name"] for c in dk["crowd"]], kr_day_kind.kr_groups())
            except Exception as e:  # noqa: BLE001
                print(f"[묶음] 몰린 업종의 재료 다시 못 읽음 — 16:10 판 그대로: {str(e)[:100]}")
        path = os.path.join(a.out_dir, "briefing", f"{day}-pm.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(old, ensure_ascii=False, separators=(",", ":")))
        print(f"[묶음] {path} news {len(old.get('news') or [])}건으로 다시 씀")
        return 0
    outs = []
    if a.slot == "am":
        ri = None
        if a.report_input and os.path.exists(a.report_input):
            with open(a.report_input, encoding="utf-8") as f:
                ri = json.load(f)
        data, hypo, news = _load(None, "data.json") or {}, _load(None, "hypo.json"), _load(None, "news.json")
        outs.append(build_am(day, ri, data, hypo, news))
        if datetime.date.fromisoformat(day).weekday() == 5:   # 토요일 실행 → 월요일 am 묶음도 (Q18)
            monday = (datetime.date.fromisoformat(day) + datetime.timedelta(days=2)).isoformat()
            outs.append(dict(build_am(monday, ri, data, hypo, news), ahead=True))
    else:
        outs.append(build_pm(day, a.kr, a.kr_record, a.raw_facts))
    bad = close_problem(outs[0])
    if bad:   # 파일을 만들지 않는다 — 발행기는 `묶음 파일 없음` 으로 그 편을 내지 않고, 마감 뒤 실행이 만든 묶음으로 다음 실행이 낸다
        print(f"::error::[묶음] 종가 기준이 아님 — {bad}. 묶음을 만들지 않습니다.")
        return 1
    now = datetime.datetime.now(KST).isoformat(timespec="seconds")
    for out in outs:
        out["generated"] = now
        body = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
        path = os.path.join(a.out_dir, "briefing", f"{out['date']}-{a.slot}.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(body)
        print(f"[묶음] {path} {len(body.encode('utf-8')):,}B session={out['session']} "
              f"뉴스 {len(out['news'])} · 일정 {len(out['next_session']['items'])} · 신호 {len(out['signals'])}")
    if a.slot == "am":   # MY 알림 화면의 주요 일정 — 같은 푸시에 얹는다. 실패해도 묶음은 그대로 나간다(전날 파일이 남음)
        try:
            import market_schedule
            sch = market_schedule.build(datetime.date.fromisoformat(day), outs[0].get("calendar"))
            with open(os.path.join(a.out_dir, "schedule.json"), "w", encoding="utf-8") as f:
                f.write(json.dumps(sch, ensure_ascii=False, separators=(",", ":")))
            print(f"[묶음] schedule.json {len(sch['weeks'])}주")
        except Exception as e:  # noqa: BLE001
            print(f"::warning::[묶음] 주요 일정 파일 못 만듦: {str(e)[:120]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
