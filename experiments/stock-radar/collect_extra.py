"""상세 페이지 2 · 3 탭 재료 — 애널리스트 · 이익 예상 · 공매도 · 옵션 · 분기 매출. AI 없음, 무료 (NVDA 리포트 expect · collect_market 과 같은 정의).

- 매일 (yfinance) : 애널리스트 등급 분포 · 목표가, 내년 1주당 이익 예상 추이, 공매도, 30일 옵션 내재변동성(ATM), 실적 직후 만기 스트래들
- 매일 (yfinance 옵션 체인) : 옵션 상태판 — 30일 내재변동성 · 실적 직후 만기 스트래들 · 풋/콜 비율 · 최다 미결제 행사가 (NVDA collect_options 와 같은 정의, 감마 근사는 뺀다)
- 매일 (SEC submissions) : 임원 거래(Form 4) · 수시 공시(8-K) — 구조화된 공시라 AI 없이 읽는다 (NVDA collect_edgar 의 파서 재사용)
- 주 1회 (SEC XBRL companyfacts) : 분기 매출 — 후보 20개 전부. 비교 묶음 = 후보 20개 중앙값 (NVDA 리포트의 기술주 15개 자리)
- 같은 JSON 에서 (SEC XBRL companyfacts) : 돈을 어디에 쓰나 — 설비 투자 · 연구개발 · 영업현금흐름 · 부채 발행 · 상환 · 자사주 · 배당 (collect_capex, 2026-10-30) → data/capex.json
- 주 1회 (yfinance) : 함께 보는 회사(universe.PEERS) 가운데 후보 밖 종목의 실적 일정
결과는 data/extra.json (snapshot.json 과 따로 — 같은 날 다시 그릴 때 다시 받지 않게) · data/iv_history.json (변동성 순위용, 날마다 쌓는다).
"""

import datetime
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "..", "nvda-report"))
import expect as EX  # noqa: E402  — _eps · _short · _atm_iv · revenue_series 를 그대로 쓴다

import universe as U  # noqa: E402

EXTRA = os.path.join(BASE, "data", "extra.json")
IV_HIST = os.path.join(BASE, "data", "iv_history.json")
CAPEX = os.path.join(BASE, "data", "capex.json")   # 돈을 어디에 쓰나 — 분기 표 (collect_capex), nvda-state/radar 에 보존
EDGAR_DAYS = 30   # 공시는 최근 30일만 받아 둔다 (화면은 7일)
REV_MAX_AGE_DAYS = 7
EARN_LOOKAHEAD = 45   # 실적 발표가 이 안이면 실적 직후 만기 스트래들을 잰다 (NVDA config.OPTION_EARNINGS_LOOKAHEAD_DAYS)


def _analysts(t):
    out = {}
    rec = t.recommendations
    if rec is not None and not rec.empty:
        r0 = rec.iloc[0]
        out["rating_counts"] = {k: int(r0[k]) for k in ("strongBuy", "buy", "hold", "sell", "strongSell")}
    pt = t.analyst_price_targets or {}
    for k in ("mean", "median", "high", "low"):
        if pt.get(k):
            out["pt_" + k] = float(pt[k])
    try:
        out["changes"] = _changes(t)
    except Exception as e:  # noqa: BLE001 — 변경 기록이 없어도 집계는 쓴다
        print(f"[extra] 증권사 변경 실패: {str(e)[:80]}")
    return out


BROKER_DAYS = 30   # 증권사 등급 · 목표가 변경은 최근 30일
BROKER_STALE = 7   # 모든 종목을 통틀어 가장 늦은 변경이 이보다 오래되면 옛 표로 본다


def _changes(t, days=BROKER_DAYS):
    """증권사별 등급 · 목표가 변경 (yfinance upgrades_downgrades, NVDA collect_market 과 같은 칸) — 최근 days 일, 최신 먼저.
    days=None = 야후가 주는 이력 전부(기록 첫 담기 broker_history, 2026-11-25 — 화면용 작업 파일에는 넣지 않는다)."""
    ud = t.upgrades_downgrades
    if ud is None or ud.empty:
        return []
    num = lambda v: float(v) if v is not None and v == v and float(v) > 0 else None   # noqa: E731 — NaN · 0 = 없음
    cut = (datetime.datetime.utcnow() - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ") if days else ""
    out = []
    for ts, r in ud.sort_index(ascending=False).iterrows():
        at = ts.strftime("%Y-%m-%dT%H:%M:%SZ")
        if at < cut:
            break
        out.append({"at": at, "firm": str(r.get("Firm") or "").strip(), "to": str(r.get("ToGrade") or "").strip(), "from": str(r.get("FromGrade") or "").strip(),
                    "action": str(r.get("Action") or "").strip(), "pt_action": str(r.get("priceTargetAction") or "").strip(),
                    "pt": num(r.get("currentPriceTarget")), "pt_prior": num(r.get("priorPriceTarget"))})
    return out


def broker_stale(cache, day):
    """저장된 증권사 변경 가운데 가장 늦은 날이 day 보다 BROKER_STALE 일 넘게 앞이면 그 날짜, 아니면 None — 옛 표를 받은 채 같은 거래일 동안 다시 안 받는 것을 막는다."""
    ats = [c["at"][:10] for sym, *_ in U.CANDIDATES for c in (cache.get(sym, "analysts") or {}).get("changes") or [] if c.get("at")]
    if not ats:
        return None
    last = max(ats)
    return last if (datetime.date.fromisoformat(day) - datetime.date.fromisoformat(last)).days > BROKER_STALE else None


def broker_history(sym):
    """한 종목의 증권사 변경 이력 전부 — 기록(records/broker) 첫 담기용. 종목마다 한 번만 부른다(stock-radar/main.record_broker)."""
    import yfinance as yf
    return _changes(yf.Ticker(sym), days=None)


def _company(t):
    """`기업` 탭 기본 정보 — 야후 회사 개요. 대표 = 직함에 CEO 가 든 사람."""
    i = t.info or {}
    ceo = next((o.get("name") for o in i.get("companyOfficers") or [] if "CEO" in (o.get("title") or "") or "Chief Executive" in (o.get("title") or "")), None)
    fy = i.get("lastFiscalYearEnd")
    return {"name": i.get("longName"), "ceo": ceo, "city": i.get("city"), "state": i.get("state"), "country": i.get("country"), "website": i.get("website"),
            "employees": i.get("fullTimeEmployees"), "exchange": i.get("fullExchangeName") or i.get("exchange"),
            "fy_month": datetime.datetime.utcfromtimestamp(fy).month if fy else None,
            # 1970년 이전 상장(음수 타임스탬프)은 Windows utcfromtimestamp 가 Errno 22 — 기준일 + timedelta 로 (2026-11-02)
            "listed": (datetime.datetime(1970, 1, 1) + datetime.timedelta(milliseconds=i["firstTradeDateMilliseconds"])).year if i.get("firstTradeDateMilliseconds") else None}


def _mid(row):
    bid, ask, last = row.get("bid") or 0, row.get("ask") or 0, row.get("lastPrice") or 0
    return (bid + ask) / 2 if bid and ask else (last or None)


def _straddle(t, spot, day, next_earn):
    """실적 직후 첫 만기의 ATM 콜 + 풋 중간값 ÷ 현재가 (%) — NVDA collect_options 의 implied_move_next_earnings 와 같은 값."""
    if not next_earn or not 0 <= (datetime.date.fromisoformat(next_earn) - datetime.date.fromisoformat(day)).days <= EARN_LOOKAHEAD:
        return None
    after = [e for e in t.options if e > next_earn]
    if not after:
        return None
    ch = t.option_chain(after[0])
    calls, puts = ch.calls.set_index("strike"), ch.puts.set_index("strike")
    atm = min(set(calls.index) & set(puts.index), key=lambda k: abs(k - spot))
    cm, pm = _mid(calls.loc[atm].to_dict()), _mid(puts.loc[atm].to_dict())
    return (cm + pm) / spot * 100 if cm and pm else None


def _options(t, spot, day, next_earn):
    """옵션 상태판 — NVDA collect_market.collect_options 와 같은 만기 고르기 · 같은 값 (DB 저장 · 감마 근사 없음).
    Yahoo 가 미국 자정 뒤 OI · 호가를 0 으로 비운 체인을 주는 때는 None (다음 실행에서 다시)."""
    import collect_market as CM
    import indicators
    chosen, earn_exp = CM.pick_expiries(list(t.options), day, next_earn)
    oi = {"c": 0.0, "p": 0.0}
    vol = {"c": 0.0, "p": 0.0}
    by_strike, exp_iv, implied = {}, {}, None
    lo, hi = spot * (1 - CM.config.OPTION_STRIKE_BAND), spot * (1 + CM.config.OPTION_STRIKE_BAND)
    for e in chosen:
        c = CM._chain(t, e, attempts=2)
        if c is None:
            continue
        calls, puts = c.calls.drop_duplicates("strike").set_index("strike"), c.puts.drop_duplicates("strike").set_index("strike")
        oi["c"] += float(calls["openInterest"].fillna(0).sum())
        oi["p"] += float(puts["openInterest"].fillna(0).sum())
        vol["c"] += float(calls["volume"].fillna(0).sum())
        vol["p"] += float(puts["volume"].fillna(0).sum())
        strikes = sorted(set(calls.index) | set(puts.index))
        atm = min(strikes, key=lambda k: abs(k - spot)) if strikes else None
        ivs = [v for df in (calls, puts) if atm in df.index for v in [CM._clean_iv(df.loc[atm, "impliedVolatility"])] if v]
        if ivs:
            exp_iv[e] = sum(ivs) / len(ivs)
        if e == earn_exp and atm in calls.index and atm in puts.index:
            cm, pm = CM._mid(calls.loc[atm].to_dict()), CM._mid(puts.loc[atm].to_dict())
            implied = (cm + pm) / spot * 100 if cm and pm else None
        for k in strikes:
            if lo <= k <= hi:
                s = by_strike.setdefault(float(k), [0.0, 0.0])
                s[0] += float(calls.loc[k, "openInterest"] or 0) if k in calls.index and calls.loc[k, "openInterest"] == calls.loc[k, "openInterest"] else 0
                s[1] += float(puts.loc[k, "openInterest"] or 0) if k in puts.index and puts.loc[k, "openInterest"] == puts.loc[k, "openInterest"] else 0
    iv30 = indicators.atm_iv_interpolated(exp_iv, day)
    if oi["c"] + oi["p"] <= 0 or not iv30:
        return None
    return {"iv_atm_30d": iv30, "implied_move_next_earnings": implied,
            "pc_ratio_oi": oi["p"] / oi["c"] if oi["c"] else None, "pc_ratio_vol": vol["p"] / vol["c"] if vol["c"] else None,
            "max_oi_strike_call": max(by_strike, key=lambda k: by_strike[k][0]) if by_strike else None,
            "max_oi_strike_put": max(by_strike, key=lambda k: by_strike[k][1]) if by_strike else None}


FIELDS = ("analysts", "eps", "short", "options", "company")   # 종목별 상세 칸 — detail_cache 주기로 받는다
DAILY = ("analysts", "eps")   # 새 거래일마다(같은 날 실행 4번은 한 번만) — 옛 3~7일이면 증권사 등급 · 목표가 변경이 며칠 늦게 떴다


def _one(args, only=None):
    sym, spot, day, next_earn = args
    import yfinance as yf
    t = yf.Ticker(sym)
    out = {}
    for key, f in (("analysts", lambda: _analysts(t)), ("eps", lambda: EX._eps(t)), ("short", lambda: EX._short(t)),
                   ("options", lambda: _options(t, spot, day, next_earn)), ("company", lambda: _company(t))):
        if only and key not in only:
            continue
        try:
            out[key] = f()
        except Exception as e:   # noqa: BLE001
            print(f"[extra] {sym} {key} 실패 : {e}")
            out[key] = None
    o = out.get("options") or {}
    out["iv"] = o.get("iv_atm_30d")          # 실적과 기대 `시장 예상 흔들림은?` 의 재료 = 상태판과 같은 값 (NVDA 와 같다)
    out["straddle"] = o.get("implied_move_next_earnings")
    if not out["iv"] and (not only or "options" in only):   # 상태판 체인이 비었으면 예전 방식(30일 근처 만기 ATM) 한 번
        try:
            out["iv"] = EX._atm_iv(t, spot, day)
            out["straddle"] = out["straddle"] or _straddle(t, spot, day, next_earn)
        except Exception as e:   # noqa: BLE001
            print(f"[extra] {sym} 옵션 예비 실패 : {e}")
    return sym, out


def iv_history(stocks, day):
    """30일 내재변동성을 날마다 쌓아 변동성 순위(최근 60거래일 중 0~100)를 낸다 — NVDA judge.iv_rank 와 같은 식. 60일 전에는 None + 쌓인 날 수."""
    try:
        with open(IV_HIST, encoding="utf-8") as f:
            h = json.load(f)
    except (OSError, ValueError):
        h = {}
    window = EX.config.IV_RANK_WINDOW
    for sym, v in stocks.items():
        if v.get("iv"):
            h.setdefault(sym, {})[day] = v["iv"]
        vals = [x for _, x in sorted(h.get(sym, {}).items())][-window:]
        v["iv_rank_n"] = len(vals)
        v["iv_rank"] = ((vals[-1] - min(vals)) / (max(vals) - min(vals)) * 100 if max(vals) > min(vals) else 50.0) if len(vals) >= window else None
    with open(IV_HIST, "w", encoding="utf-8") as f:
        json.dump(h, f)


def peer_earnings(have):
    """함께 보는 회사 가운데 후보 20개 밖 종목의 실적 일정 (주 1회). 후보 안 종목은 snapshot 의 실적일을 쓴다."""
    if have and (datetime.date.today() - datetime.date.fromisoformat(have["built"])).days < REV_MAX_AGE_DAYS:
        return have
    import collect
    syms = sorted({p for v in U.PEERS.values() for p in v} - set(U.BY_SYM))
    with ThreadPoolExecutor(6) as ex:
        dates = dict(ex.map(collect._earnings, syms))
    print(f"[extra] 함께 보는 회사 실적일 {sum(1 for v in dates.values() if v)}/{len(syms)}종목")
    return {"built": datetime.date.today().isoformat(), "dates": dates}


MORE_FORMS = {   # 기록 전용 서식(화면 안 씀) — 같은 공시 목록에서 골라 more 에 담는다. 사슬 단계는 chain_records.US_CHAIN_FORM
    "425": "합병 안내문", "S-4": "합병 신고서", "S-4/A": "합병 신고서 정정", "PREM14A": "합병 주총 안건 예비", "DEFM14A": "합병 주총 안건",
    "EFFECT": "신고서 효력", "25-NSE": "상장폐지", "25": "상장폐지", "8-K12B": "후속 회사 등록", "15-12B": "등록 끝", "15-12G": "등록 끝",
    "SC TO-T": "공개매수", "SC TO-T/A": "공개매수 정정", "SC TO-C": "공개매수 안내", "SC 14D9": "공개매수 대상 회사 의견", "SC 14D9/A": "공개매수 대상 회사 의견 정정",
    "SC TO-I": "자기 공개매수", "SC TO-I/A": "자기 공개매수 정정",
    "424B5": "발행 조건", "424B7": "기존 주주 매도", "S-3": "선반 등록", "S-3ASR": "선반 등록", "POSASR": "선반 등록 정정",
    "SCHEDULE 13D": "경영 참여 지분", "SCHEDULE 13D/A": "경영 참여 지분 변동", "SC 13D": "경영 참여 지분", "SC 13D/A": "경영 참여 지분 변동",
    "10-Q": "분기 보고서", "10-K": "연간 보고서", "10-Q/A": "분기 보고서 정정", "10-K/A": "연간 보고서 정정",
    "NT 10-Q": "분기 보고서 늦게 냄", "NT 10-K": "연간 보고서 늦게 냄",
}


def edgar(have, cik, syms=None, days=EDGAR_DAYS, more=None):
    """임원 거래(Form 4) · 수시 공시(8-K) 최근 days 일 — NVDA collect_edgar 의 파서 · 제목 · 방향 규칙을 그대로. 한 번 읽은 공시는 다시 받지 않는다.
    syms = 종목 목록(없으면 정식 명단) — 간단 종목(stock-quick/full_us.edgar)도 같은 함수 (2026-11-15).
    more = dict 를 주면 같은 목록의 MORE_FORMS 서식을 {종목:접수 번호: 줄} 로 더 담는다(기록 전용 · 새 요청 없음). 창 자르기는 부른 쪽이."""
    import collect_edgar as CE
    cut = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    keep = {k: v for k, v in (have or {}).items() if v["filed"] >= cut}
    for sym in (syms if syms is not None else [c[0] for c in U.CANDIDATES]):
        if sym in U.REPORT_TYPE or sym not in cik:
            continue
        try:
            rec = EX._sec(f"https://data.sec.gov/submissions/CIK{cik[sym]}.json")["filings"]["recent"]
        except Exception as e:   # noqa: BLE001
            print(f"[extra] {sym} 공시 목록 실패 : {e}")
            continue
        base = f"https://www.sec.gov/Archives/edgar/data/{int(cik[sym])}"
        for i, form in enumerate(rec["form"]):
            if more is not None and form in MORE_FORMS and rec["filingDate"][i] >= cut:
                acc = rec["accessionNumber"][i]
                more.setdefault(f"{sym}:{acc}", {
                    "sym": sym, "form": form, "filed": rec["filingDate"][i], "at": rec["acceptanceDateTime"][i].replace(".000Z", "Z"),
                    "period": (rec.get("reportDate") or [""] * len(rec["form"]))[i] or None,
                    "title": f"{MORE_FORMS[form]} {form}", "url": f"{base}/{acc.replace('-', '')}/{rec['primaryDocument'][i]}"})
            if form not in ("4", "8-K") or rec["filingDate"][i] < cut:
                continue
            acc = rec["accessionNumber"][i]
            key = f"{sym}:{acc}"
            if key in keep:
                continue
            row = {"sym": sym, "form": form, "filed": rec["filingDate"][i], "at": rec["acceptanceDateTime"][i].replace(".000Z", "Z"),
                   "url": f"{base}/{acc.replace('-', '')}/{rec['primaryDocument'][i]}"}
            if form == "4":
                try:
                    idx = EX._sec(f"{base}/{acc.replace('-', '')}/index.json")
                    xml = [it["name"] for it in idx["directory"]["item"] if it["name"].lower().endswith(".xml") and not it["name"].lower().startswith("xsl")]
                    if not xml:
                        continue
                    import requests
                    r = requests.get(f"{base}/{acc.replace('-', '')}/{xml[0]}", headers={"User-Agent": EX.config.EDGAR_USER_AGENT}, timeout=60)
                    r.raise_for_status()
                    info = CE.parse_form4(r.text)
                except Exception as e:   # noqa: BLE001
                    print(f"[extra] {sym} Form 4 {acc} 실패 : {e}")
                    continue
                row.update(title=CE._form4_title(info), direction=CE._direction(info), area="Flows",
                           emphasis=bool((info["shares_sold"] and not info["is_plan"]) or info["shares_bought"] or info["is_ten_percent"]))
            else:
                items = [x.strip() for x in (rec.get("items") or [""] * len(rec["form"]))[i].split(",") if x.strip()]
                row.update(title=("수시 공시 8-K · " + ", ".join(f"Item {x} {CE.ITEM_KO.get(x, '')}".strip() for x in items)) if items else "수시 공시 8-K",
                           direction="neutral", area="Earnings" if "2.02" in items else "Corporate", emphasis=True)
            keep[key] = row
    print(f"[extra] 공시 {len(keep)}건 (최근 {days}일 · Form 4 {sum(1 for v in keep.values() if v['form'] == '4')})")
    return keep


def revenue(have):
    """분기 매출 + 돈을 어디에 쓰나(설비 투자 · 연구개발 · 현금흐름 · 자금 조달, collect_capex) — companyfacts JSON 한 번으로 둘 다 (2026-10-30).
    돈 표는 data/capex.json 에도 따로 남긴다(nvda-state 에 보존 — 기록). 한 회사가 실패하면 그 회사는 지난 표를 그대로 둔다."""
    import collect_capex as CX
    old_cols = any("ni" not in r for rows in ((load_capex() or {}).get("series") or {}).values() for r in rows)   # 이익 열이 없는 옛 표 → 한 번 다시 받는다 (2026-11-03)
    if have and not old_cols and (datetime.date.today() - datetime.date.fromisoformat(have["built"])).days < REV_MAX_AGE_DAYS:
        return have
    tickers = EX._sec("https://www.sec.gov/files/company_tickers.json")
    cik = {v["ticker"]: str(v["cik_str"]).zfill(10) for v in tickers.values()}
    series, cash = {}, dict((load_capex() or {}).get("series") or {})
    for sym, *_ in U.CANDIDATES:
        try:
            facts = EX.company_facts(cik[sym.replace("-", "")] if sym not in cik else cik[sym])   # BRK-B 는 SEC 표에 BRK-B 로 있다
        except Exception as e:   # noqa: BLE001
            print(f"[extra] {sym} companyfacts 실패 : {e}")
            continue
        try:
            series[sym] = EX.revenue_rows(facts)
        except Exception as e:   # noqa: BLE001
            print(f"[extra] {sym} 매출 실패 : {e}")
        try:
            rows = CX.rows_from_facts(facts, cik.get(sym) or cik[sym.replace("-", "")])
            stale = rows and (datetime.date.today() - datetime.date.fromisoformat(rows[-1]["end"])).days > 120   # SEC 공용 자료가 멈춘 회사 (NEE)
            if rows and (len(rows) < 4 or stale or any(r.get("capex") is None for r in rows[-4:])):   # 빈 칸만 Yahoo 로 (P280)
                try:
                    import yfinance as yf
                    rows = CX.fill_yahoo(rows, yf.Ticker(sym))
                except Exception as e:   # noqa: BLE001 — SEC 표 그대로
                    print(f"[extra] {sym} Yahoo 현금흐름 실패 : {str(e)[:80]}")
            if rows:
                cash[sym] = rows
        except Exception as e:   # noqa: BLE001
            print(f"[extra] {sym} 돈 표 실패 : {e}")
    print(f"[extra] 분기 매출 {len(series)}/{len(U.CANDIDATES)}종목 · 돈 표 {sum(1 for k in cash if k in U.BY_SYM)}종목 (SEC XBRL)")
    with open(CAPEX, "w", encoding="utf-8") as f:
        json.dump({"built": datetime.date.today().isoformat(), "series": cash}, f, ensure_ascii=False)
    return {"built": datetime.date.today().isoformat(), "series": series}


def load_capex():
    """capex 자료 파일을 읽어 dict 를 돌려준다. 파일이 없거나 깨졌으면 None."""
    try:
        with open(CAPEX, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def run(snap):
    """미국 종목의 옵션 · 이익 예상 등 칸을 주기에 맞춰 새로 받고, 캐시와 함께 extra.json 에 저장한 dict 를 돌려준다."""
    have = load() or {}
    day = max(b[-1]["day"] for b in snap["bars"].values() if b)
    sys.path.insert(0, os.path.join(BASE, ".."))
    import detail_cache as DC
    cache = DC.shared(os.path.join(BASE, "data"))   # 칸마다 바뀌는 주기에만 새로 받는다 — 옵션 · 의견 · 이익 예상 = 새 거래일(11-16), 공매도 14일, 기업 정보 90일
    out = {"day": day, "revenue": have.get("revenue")}
    import yahoo_asia
    yahoo_asia.use_for_yfinance()   # 앞의 일봉 받기(yf.download)가 세션을 기본 서버로 되돌려 놓는다 — 증권사 변경 표를 받기 전에 다시
    stale = broker_stale(cache, day)
    if stale:
        print(f"::warning::[extra] 증권사 변경 표가 오래됨 — 가장 늦은 변경 {stale} · 모든 종목 의견을 다시 받음")
    jobs, plan = [], {}
    for sym, *_ in U.CANDIDATES:
        bars = snap["bars"].get(sym) or []
        if not bars:
            continue
        past = [e["day"] for e in snap["earnings"].get(sym) or [] if e["day"] <= day]
        nxt = next((e["day"] for e in snap["earnings"].get(sym) or [] if e["day"] >= day), None)
        due = tuple(f for f in FIELDS if cache.due(sym, f, bar=day, earn_days=past, next_earn=nxt, daily=DAILY) or (stale and f == "analysts"))
        plan[sym] = due
        if due:
            jobs.append(((sym, bars[-1]["close"], day, nxt), due))
    with ThreadPoolExecutor(3) as ex:   # 6 → 3 (운영지침 D6-1, 2026-10-21)
        got = dict(ex.map(lambda j: _one(j[0], only=j[1]), jobs))
    out["stocks"] = {}
    for sym, due in plan.items():
        g = got.get(sym) or {}
        for f in due:
            v = {"options": g.get("options"), "iv": g.get("iv"), "straddle": g.get("straddle")} if f == "options" else g.get(f)
            cache.put(sym, f, None if f == "options" and not (g.get("options") or g.get("iv")) else v, bar=day if f == "options" or f in DAILY else None)
        cache.reused += len(FIELDS) - len(due)
        st = {f: cache.get(sym, f) for f in FIELDS if f != "options"}
        o = cache.get(sym, "options") or {}
        st.update(options=o.get("options"), iv=o.get("iv"), straddle=o.get("straddle"))
        out["stocks"][sym] = st
    if cache.due("^SPY", "options", bar=day):
        _, spy = _one((U.BENCH, snap["bars"][U.BENCH][-1]["close"], day, None), only=("options",))   # S&P 500 은 옵션만 (ETF 라 재무 값이 없다)
        cache.put("^SPY", "options", {"iv": spy.get("iv")} if spy.get("iv") else None, bar=day)
    out["spy_iv"] = (cache.get("^SPY", "options") or {}).get("iv")
    print(f"[extra] 새로 받은 종목 {len(jobs)}/{len(plan)} · 칸 {sum(len(d) for d in plan.values())}/{len(plan) * len(FIELDS)}")
    iv_history(out["stocks"], day)
    try:   # 추정치 · 등급 · 목표가 · 공매도 날짜별 기록 (K16, 2026-10-31 — 야후는 오늘 값만 준다)
        sys.path.insert(0, os.path.join(BASE, ".."))
        import est_history
        est_history.append(os.path.join(BASE, "data", "est_history.json"), day, out["stocks"])
    except Exception as e:   # noqa: BLE001
        print(f"[extra] 추정치 기록 실패 : {e}")
    have.setdefault("revenue", cache.blob("revenue", 10 ** 6))   # 실행 사이에 남는 저장값 — '주 1회'가 실제로 주 1회가 되게 (extra.json 은 실행마다 새로 만든다)
    have.setdefault("peer_earnings", cache.blob("peer_earnings", 10 ** 6))
    try:
        out["revenue"] = revenue(have.get("revenue"))
        cache.put_blob("revenue", out["revenue"])
    except Exception as e:   # noqa: BLE001
        print(f"[extra] 매출 수집 실패 — 지난 값으로 계속 : {e}")
    out["capex"] = (load_capex() or {}).get("series") or {}   # 돈을 어디에 쓰나 — revenue() 가 방금 쓴 표 (실패했으면 지난 표)
    try:
        out["peer_earnings"] = peer_earnings(have.get("peer_earnings"))
        cache.put_blob("peer_earnings", out["peer_earnings"])
    except Exception as e:   # noqa: BLE001
        print(f"[extra] 함께 보는 회사 실적일 실패 — 지난 값으로 계속 : {e}")
        out["peer_earnings"] = have.get("peer_earnings")
    try:
        tickers = EX._sec("https://www.sec.gov/files/company_tickers.json")
        cik = {v["ticker"]: str(v["cik_str"]).zfill(10) for v in tickers.values()}
        out["edgar"] = edgar(have.get("edgar"), cik)
    except Exception as e:   # noqa: BLE001
        print(f"[extra] 공시 수집 실패 — 지난 값으로 계속 : {e}")
        out["edgar"] = have.get("edgar")
    cache.save("미국 종목")
    with open(EXTRA, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    ok = sum(1 for v in out["stocks"].values() if v.get("iv"))
    print(f"[extra] {day} · {len(out['stocks'])}종목 (옵션 {ok}) → {EXTRA}")
    return out


def load():
    """extra.json 을 읽어 dict 를 돌려준다. capex 칸은 capex 파일에서 채운다. 파일이 없거나 깨졌으면 None."""
    try:
        with open(EXTRA, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    d.setdefault("capex", (load_capex() or {}).get("series") or {})
    return d
