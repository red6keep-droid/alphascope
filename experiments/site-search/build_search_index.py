"""블로그 검색 즉답 색인 — 종목 이름 · 별명 → 최신 값.

    python experiments/site-search/build_search_index.py                 # output/search_index.json (목업 · 두 시장)
    python experiments/site-search/build_search_index.py --market us --out deploy-home/search/us.json   # 실행 때

AI 호출 0. 이미 모아 둔 자료만 읽는다:
  미국  stock-radar/data/snapshot.json(일봉 · 시총 · 실적 발표일) · extra.json(EPS · 목표가 · 회사 · 매출) · news.json(한국어 요약)
  한국  kr-stocks/data/snapshot.json · extra.json(EPS · 목표가 · 매출 · DART 회사 정보)
블로그: 미국 = nvda-report.yml(stock-radar 자료가 있는 실행) → gh-pages search/us.json,
  한국 = kr-stocks.yml → search/kr.json. 각 실행이 이미 하던 홈 JSON 푸시(deploy-home)에 얹는다 — gh-pages 쓰기 추가 없음.
  한 시장이 실패해도 다른 시장 파일은 그대로(전날 것) — 테마 JS(search.js) 가 둘을 따로 읽어 합친다.
값마다 기준일을 넣는다 — 화면은 "현재"가 아니라 "MM-DD 종가"로 쓴다(미국은 정규장 종가만).
"""
import argparse
import json
import os
import sys
from datetime import date, datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [EXP, os.path.join(EXP, "stock-radar"), os.path.join(EXP, "kr-stocks")]
import tech_signals as T  # noqa: E402
import universe as U  # noqa: E402
import universe_kr as UK  # noqa: E402
import etf_universe as E  # noqa: E402

BLOG = "https://www.newfact.app"
_LOGOS = None


def logo_file(sym):
    """검색 카드 머리 로고 — 우리 gh-pages 로고 파일 이름. 없으면 None(화면이 배지로)."""
    global _LOGOS
    if _LOGOS is None:
        try:
            _LOGOS = (load(os.path.join(EXP, "ref", "ticker_logos.json")) or {}).get("logos") or {}
        except (OSError, ValueError):
            _LOGOS = {}
    return (_LOGOS.get(str(sym).upper()) or {}).get("file")
OUT = os.path.join(HERE, "output", "search_index.json")

# 사람들이 실제로 치는 줄임말 · 영문 — 이름 · 티커 · 종목 코드 · 회사 영문 첫 단어는 자동으로 들어간다
EXTRA_ALIAS = {
    "NVDA": ["엔비", "엔디비아"], "GOOGL": ["구글", "알파벳", "goog"], "MSFT": ["마소", "마이크로소프트"],
    "AMZN": ["아마존"], "META": ["메타", "페이스북", "facebook"], "TSLA": ["테슬라", "테슬"], "BRK-B": ["버크셔", "brk.b", "brkb"],
    "AVGO": ["브로드컴", "브컴"], "AMD": ["에이엠디"], "MU": ["마이크론"], "JPM": ["제이피모건", "jp모건"],
    "005930.KS": ["삼전", "삼성"], "000660.KS": ["하이닉스", "하닉", "sk하닉"], "373220.KS": ["엘지엔솔", "lg엔솔", "엔솔"],
    "005380.KS": ["현차", "현대자동차"], "207940.KS": ["삼바"], "066570.KS": ["엘지전자"], "051910.KS": ["엘지화학"],
    "247540.KQ": ["에코비엠"], "015760.KS": ["한전"],
}
SHORT_TICKER = 3   # 이 길이 이하 영문 티커(V · MA · GE · HD · MU)는 낱말 그대로일 때만 — "mama" 속 MA 를 잡지 않게


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def pct(a, b):
    return None if not a or b is None else round((b / a - 1) * 100, 2)


def close_on_or_before(bars, day):
    hit = None
    for b in bars:
        if b["day"] <= day:
            hit = b
        else:
            break
    return hit


def price_block(bars):
    last, prev = bars[-1], bars[-2]
    d = date.fromisoformat(last["day"])
    def back(days):
        b = close_on_or_before(bars, (d - timedelta(days=days)).isoformat())
        return pct(b["close"], last["close"]) if b else None
    ye = close_on_or_before(bars, f"{d.year - 1}-12-31")
    yr = [b for b in bars if b["day"] > (d - timedelta(days=365)).isoformat()]
    hi = max(yr, key=lambda b: b["high"] or b["close"])
    lo = min(yr, key=lambda b: b["low"] or b["close"])
    vol20 = [b["volume"] for b in bars[-21:-1] if b.get("volume")]
    return {
        "d": last["day"], "c": round(last["close"], 2), "chg": pct(prev["close"], last["close"]),
        "r": {"1w": back(7), "1m": back(30), "3m": back(91), "ytd": pct(ye["close"], last["close"]) if ye else None, "1y": back(365)},
        "h52": [round(hi["high"] or hi["close"], 2), hi["day"]], "l52": [round(lo["low"] or lo["close"], 2), lo["day"]],
        "v": last.get("volume"), "va": round(sum(vol20) / len(vol20)) if vol20 else None,
    }


def tech_block(bars, mkt):
    rows = {r["key"]: r for r in T.indicators(bars)}
    out = {}
    for k in ("rsi", "macd", "adx"):
        r = rows.get(k)
        if r:
            out[k] = [r["name"], r["text"], r["label"]]
    out["ma"] = [[m["n"], round(m["sma"], 2), m["sma_above"]] for m in T.moving_averages(bars, T.MA_PERIODS[mkt]) if m.get("sma")]
    return out


def eps_block(x):
    e, a = x.get("eps") or {}, x.get("analysts") or {}
    rc = a.get("rating_counts") or {}
    out = {}
    # 수집(expect._eps)은 다음 회계연도(+1y) 예상이다 — 결산월(fy_end)을 같이 넣어 화면이 `2027년 12월 결산`으로 쓴다.
    #: 검색 창이 이것을 `올해 예상 EPS`로 보여 PER 까지 틀렸다(삼성전자 2.7배). 키 이름도 eps → ef 로 바꿔
    # 옛 테마(올해 라벨)가 새 색인을 받으면 EPS · PER 줄을 아예 안 그린다 — 틀린 라벨이 다시 나올 길을 막는다
    if e.get("current"):
        out["ef"] = [round(e["current"], 2), round(e.get("30daysAgo") or 0, 2) or None, e.get("fy_end")]
    if a.get("pt_mean"):
        out["pt"] = [round(a["pt_mean"], 2), round(a.get("pt_low") or 0, 2), round(a.get("pt_high") or 0, 2), sum(rc.values()) or None]
    return out


def rev_block(series):
    return [[q["cq"], q["rev"], None if q.get("yoy") is None else round(q["yoy"], 1)] for q in (series or [])[-4:]]


def next_earn(rows, today):
    fut = [r["day"] for r in rows or [] if r["day"] >= today]
    return min(fut) if fut else None


def aliases(sym, name, extra=()):
    out = {sym.lower(), name.lower().replace(" ", "")}
    base = sym.split(".")[0]
    out.add(base.lower())
    if "(" in name:   # 알파벳(구글) → 알파벳 · 구글
        a, b = name.rstrip(")").split("(", 1)
        out |= {a.strip().lower(), b.strip().lower()}
    first = (extra[0] if extra else "").strip()
    if first:
        out.add(first.lower())
    out |= {a.lower().replace(" ", "") for a in EXTRA_ALIAS.get(sym, [])}
    return sorted(a for a in out if a)


def us_news(news, sym, n=3):
    rows = [v for v in news.values() if sym in (v.get("queries") or [v.get("query")]) and (v.get("title_ko") or v.get("fact"))]
    rows.sort(key=lambda v: v.get("published_at") or "", reverse=True)
    # 원문 주소(구글 뉴스 긴 주소)는 넣지 않는다 — 색인 크기의 절반이 그것. 자세히는 종목 페이지 뉴스 칸으로
    return [[(v.get("published_at") or "")[:10], v.get("title_ko") or v.get("fact"), v.get("source") or ""] for v in rows[:n]]


# ---------------------------------------------------------------- `왜 떨어졌어 · 왜 올랐어` 근거
# 증시 전망 이유 카드(issue_store/forecast_register)와 같은 재료 · 같은 함수 — 새 수집 · AI 0:
#   ① 기사 요약 줄 태그의 좋은 소식 · 나쁜 소식 · 방향 안 정해진 일(side_news, 이 종목 lv3 · 같은 업종 lv2)  ② 애널리스트 목표가 · 의견 변경(est_history, 날짜별)
#   ③ 평소 하루 움직임(직전 60거래일 하루 변화 표준편차)  ④ 알파스코프 신호(종목 페이지 판정 기록 — 상태 저장소가 있을 때만)
# 최근 WHY_DAYS 일만 담고, 화면(search.js)이 질문 기간(그날 · 1주 · 1달)으로 다시 거른다. 갈래마다 WHY_KEEP 줄 상한.
WHY_DAYS, WHY_KEEP = 31, 8


def _sd60(bars):
    import statistics
    cl = [b["close"] for b in bars[-61:] if b.get("close")]
    ch = [(b / a - 1) * 100 for a, b in zip(cl, cl[1:])]
    return round(statistics.pstdev(ch), 2) if len(ch) >= 20 else None


def _analyst_days(sym, lo, hi, est):
    """lo ~ hi 에 바뀐 목표가 · 의견 → [[날짜, 'down' | 'up' | 'cut']] (forecast_register._analyst 와 같은 중복 제거)."""
    seen, out = set(), []
    for day in sorted(est):
        for ch in (((est[day] or {}).get(sym) or {}).get("analysts") or {}).get("changes") or []:
            at = str(ch.get("at") or "")[:10]
            key = (ch.get("firm"), at, ch.get("pt"))
            if key in seen or not (lo <= at <= hi):
                continue
            seen.add(key)
            if ch.get("pt_action") == "Lowers":
                out.append([at, "down"])
            elif ch.get("pt_action") == "Raises":
                out.append([at, "up"])
            if ch.get("action") == "down":
                out.append([at, "cut"])
    return out


def why_block(sym, bars, news, data_dir, state_dir):
    day = bars[-1]["day"]
    lo = (date.fromisoformat(day) - timedelta(days=WHY_DAYS)).isoformat()
    hi = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
    out = {"sd": _sd60(bars)}
    try:
        sys.path.insert(0, os.path.join(EXP, "issue_store"))
        import forecast_register as FR
        side = FR.side_news({"sym": sym, "mkt": FR._etf_of(sym), "stock": True}, lo, hi, news, os.path.join(data_dir, "news_summaries.json"))
        for k in ("bad", "good", "open"):
            rows = [[r["day"], r["t"], r.get("src") or "", r["lv"]] for r in side.get(k) or []]
            if rows:
                out[k] = rows[:WHY_KEEP]
    except Exception as e:  # noqa: BLE001
        print(f"[search] {sym} 근거 줄 실패: {type(e).__name__}: {e}")
    est_path = os.path.join(data_dir, "est_history.json")
    if os.path.exists(est_path):
        an = _analyst_days(sym, lo, day, load(est_path))
        if an:
            out["an"] = an
    if state_dir:
        try:
            import forecast_register as FR
            sg = FR.our_signals({"sym": sym, "mkt": FR._etf_of(sym), "stock": True}, lo, day, os.path.join(state_dir, "radar"))
            if sg and sg.get("rows"):
                out["sig"] = {"d": sg.get("as_of"), "rows": [[r["name"], r["state"], r["dir"], r["hz"]] for r in sg["rows"] if r.get("dir")]}
        except Exception as e:  # noqa: BLE001
            print(f"[search] {sym} Newfact 신호 실패: {type(e).__name__}: {e}")
    return out


def us_stocks(today, state_dir=None):
    us_snap = load(os.path.join(EXP, "stock-radar", "data", "snapshot.json"))
    us_x = load(os.path.join(EXP, "stock-radar", "data", "extra.json"))
    news_path = os.path.join(EXP, "stock-radar", "data", "news.json")
    news = load(news_path) if os.path.exists(news_path) else {}
    stocks = []
    for sym, name, slug, sector in U.CANDIDATES:
        bars = us_snap["bars"].get(sym)
        if not bars or len(bars) < 30:
            continue
        x = us_x["stocks"].get(sym, {})
        co = x.get("company") or {}
        s = {"s": sym, "n": name, "m": "us", "sec": sector, "u": f"{BLOG}/p/{slug}.html",
             "a": aliases(sym, name, [(co.get("name") or "").split(" ")[0]]),
             "p": price_block(bars), "t": tech_block(bars, "us"), "cap": us_snap["caps"].get(sym),
             "rev": rev_block(us_x["revenue"]["series"].get(sym)), "ne": next_earn(us_snap["earnings"].get(sym), today),
             "news": us_news(news, sym), "why": why_block(sym, bars, news, os.path.join(EXP, "stock-radar", "data"), state_dir)}
        s.update(eps_block(x))
        s["lg"] = logo_file(sym)
        if co:
            s["co"] = {"nm": co.get("name"), "ceo": (co.get("ceo") or "").replace("  ", " "), "hq": ", ".join(v for v in (co.get("city"), co.get("state"), co.get("country")) if v),
                       "web": co.get("website"), "emp": co.get("employees"), "ex": co.get("exchange"), "listed": co.get("listed")}
        stocks.append(s)
    return stocks



# ---------------------------------------------------------------- 한국 종목 `왜` · 소식 (6-53)
# 재료 = 종목 페이지와 같은 것 — gh-pages kr-facts.json(사건 기사, 최근 실행분) · 증권사 텔레그램 목표가 기록(broker_tg.json) · 일봉. 새 수집 · AI 0.
# kr-facts 는 최근 실행분만 담아 오래된 기사는 없다 → `nf`(기사를 모은 첫날)를 같이 넣어 화면이 그 앞 기간을 `없음`으로 말하지 않게 한다.
KR_FACTS_URL = "https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/kr-facts.json"
_KRF = None


def kr_facts():
    """{종목 코드: [[KST 날짜, 사건 이름, '보도 n곳', 방향]]}, 기사 첫날. 사흘보다 오래됐거나 못 받으면 ({}, None)."""
    global _KRF
    if _KRF is not None:
        return _KRF
    _KRF = ({}, None)
    try:
        import urllib.request
        with urllib.request.urlopen(KR_FACTS_URL, timeout=20) as r:
            d = json.loads(r.read().decode("utf-8"))
        if (date.today() - date.fromisoformat(d["day"])).days > 3:
            print(f"[search] 한국 사건 기사가 오래됨({d['day']}) — 한국 `왜` · 소식 칸 비움")
            return _KRF
        by, first = {}, None
        for doc in d.get("facts") or []:
            for e in doc.get("events") or []:
                try:
                    at = datetime.fromisoformat(str(e.get("at") or "").replace("Z", "+00:00"))
                except ValueError:
                    continue
                day = (at + timedelta(hours=9)).date().isoformat() if at.tzinfo else at.date().isoformat()
                first = min(first or day, day)
                for x in e.get("stocks") or []:
                    c = str(x.get("code") or "")
                    if c:
                        by.setdefault(c, []).append([day, e.get("event") or "", f"보도 {e.get('sourceCount')}곳" if e.get("sourceCount") else "", e.get("dir") or "neutral"])
        for v in by.values():
            v.sort(key=lambda r: r[0], reverse=True)
        _KRF = (by, first)
        print(f"[search] 한국 사건 기사 {d['day']} — 종목 {len(by)} · {first}부터")
    except Exception as e:  # noqa: BLE001 — 덤이라 색인을 막지 않는다
        print(f"[search] 한국 사건 기사 못 읽음: {str(e)[:120]}")
    return _KRF


def kr_why(code, bars, broker):
    by, first = kr_facts()
    ev = by.get(code) or []
    out = {"sd": _sd60(bars)}
    for k, d in (("bad", "negative"), ("good", "positive"), ("open", "neutral")):
        rows = [[r[0], r[1], r[2], 3] for r in ev if r[3] == d]
        if rows:
            out[k] = rows[:WHY_KEEP]
    if first:
        out["nf"] = first
    day = bars[-1]["day"]
    lo = (date.fromisoformat(day) - timedelta(days=WHY_DAYS)).isoformat()
    an = []
    for r in broker:
        at = str(r.get("at") or "")[:10]
        if not (lo <= at <= day):
            continue
        if r.get("pt_action") == "Lowers":
            an.append([at, "down"])
        elif r.get("pt_action") == "Raises":
            an.append([at, "up"])
        if r.get("action") == "down":
            an.append([at, "cut"])
    if an:
        out["an"] = sorted(an)
    return out, [[r[0], r[1], r[2]] for r in ev[:3]]


def kr_stocks(today):
    kr_snap = load(os.path.join(EXP, "kr-stocks", "data", "snapshot.json"))
    kr_x = load(os.path.join(EXP, "kr-stocks", "data", "extra.json"))
    try:
        sys.path.insert(0, os.path.join(EXP, "broker-research"))
        import collect_tg as TG
        tg = TG.load() if os.path.exists(TG.OUT) else {}
    except Exception as e:  # noqa: BLE001
        print(f"[search] 증권사 목표가 기록 못 읽음: {str(e)[:120]}")
        TG, tg = None, {}
    stocks = []
    for sym, name, slug, sector, _groups in UK.CANDIDATES:
        bars = kr_snap["bars"].get(sym)
        if not bars or len(bars) < 30:
            continue
        code = sym.split(".")[0]
        co = kr_x["company"].get(code) or {}
        eng = (co.get("corp_name_eng") or "").split(" ")[0]
        s = {"s": sym, "n": name, "m": "kr", "sec": sector, "u": f"{BLOG}/p/{slug}.html",
             "a": aliases(sym, name, [eng] if eng else ()),
             "p": price_block(bars), "t": tech_block(bars, "kr"), "cap": kr_snap["caps"].get(sym),
             "rev": rev_block(kr_x["revenue"]["series"].get(sym)), "ne": next_earn(kr_x["earnings"].get(sym), today)}
        broker = TG.for_code(code, bars[-1].get("close"), days=WHY_DAYS, data=tg) if TG and tg else []
        s["why"], s["news"] = kr_why(code, bars, broker)
        s.update(eps_block(kr_x["stocks"].get(sym, {})))
        s["lg"] = logo_file(sym)
        if co:
            est = co.get("est_dt") or ""
            s["co"] = {"nm": co.get("corp_name"), "ceo": co.get("ceo_nm"), "hq": " ".join((co.get("adres") or "").split()),
                       "web": co.get("hm_url"), "est": f"{est[:4]}-{est[4:6]}-{est[6:]}" if len(est) == 8 else None,
                       "ex": {"Y": "유가증권", "K": "코스닥"}.get(co.get("corp_cls"))}
        stocks.append(s)
    return stocks


def etfs(market):
    """회원 `내 종목` ETF (2026-11-12) — 가격 · 평균선만. 페이지 · 실적 · 뉴스 없음. `etfs` 칸이라 검색창(search.js, `stocks` 만 읽음)에는 안 나온다."""
    snap = load(os.path.join(EXP, "stock-radar" if market == "us" else "kr-stocks", "data", "snapshot.json"))
    out = []
    for sym, name, tracks, extra in (E.US if market == "us" else E.KR):
        bars = snap["bars"].get(sym)
        if not bars or len(bars) < 30:
            continue
        out.append({"s": sym, "n": name, "m": market, "k": "etf", "tr": tracks, "u": E.page_url(sym), "a": aliases(sym, name, extra),
                    "p": price_block(bars), "t": {"ma": tech_block(bars, market)["ma"]}})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--market", choices=("us", "kr", "all"), default="all")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--state", default=None, help="상태 저장소 폴더 — 있으면 Newfact 신호(radar/records/verdicts)를 근거에 넣는다")
    a = ap.parse_args()
    today = date.today().isoformat()
    stocks = (us_stocks(today, a.state) if a.market in ("us", "all") else []) + (kr_stocks(today) if a.market in ("kr", "all") else [])
    # 종목이 너무 적으면 자료가 덜 받아진 날 — 올리지 않고 전날 파일을 둔다
    want = {"us": 20, "kr": 10, "all": 30}[a.market]
    if len(stocks) < want:
        sys.exit(f"색인 종목 {len(stocks)}개 < {want} — 만들지 않음(전날 파일 유지)")
    out = os.path.abspath(a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    doc = {"built": datetime.now().strftime("%Y-%m-%d %H:%M"), "stocks": stocks,
           "etfs": [x for m in (("us", "kr") if a.market == "all" else (a.market,)) for x in etfs(m)]}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    print(f"만듦: {out} — 미국 {sum(s['m'] == 'us' for s in stocks)} · 한국 {sum(s['m'] == 'kr' for s in stocks)}종목 · ETF {len(doc['etfs'])}개, {os.path.getsize(out) / 1024:.0f}KB")


if __name__ == "__main__":
    main()
