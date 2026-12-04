"""종목 위험 인자 검증 재료 — 지난 기록을 한 번 받는다(날마다 도는 수집 아님). AI 없음.

    python experiments/issue_store/fetch_stock_risk_inputs.py bars     # 일봉 묶음 밖 정식 종목 일봉 2005 ~ (yfinance, 수정 주가)
    python experiments/issue_store/fetch_stock_risk_inputs.py broker   # 미국 정식 종목 증권사 등급 · 목표가 이력 (yfinance upgrades_downgrades)
    python experiments/issue_store/fetch_stock_risk_inputs.py dart     # 한국 정식 종목 분기 매출 2015 ~ + 보고서 접수일 (OpenDART 주요계정, 키 = DART_API_KEY)
    python experiments/issue_store/fetch_stock_risk_inputs.py sec      # 미국 정식 종목 분기 매출 + 제출일 (SEC companyfacts, User-Agent = nvda-report 설정)

출력: data/store/stock_risk/ (깃 밖). 이미 받은 것은 다시 받지 않는다.
"""

import json
import os
import pickle
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "store" / "stock_risk"
sys.path.insert(0, str(ROOT / "experiments" / "stock-radar"))
sys.path.insert(0, str(ROOT / "experiments" / "kr-stocks"))
import universe as U  # noqa: E402
import universe_kr as UK  # noqa: E402

US = [c[0] for c in U.CANDIDATES]
KR = [c[0] for c in UK.CANDIDATES]


def _load(name, default):
    p = OUT / name
    if p.exists():
        with open(p, "rb") as f:
            return pickle.load(f)
    return default


def _save(name, obj):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "wb") as f:
        pickle.dump(obj, f)


def bars():
    import pandas as pd
    import yfinance as yf
    have_us = pd.read_pickle(ROOT / "data" / "store" / "character" / "bars_us.pkl")
    have_kr = pd.read_pickle(ROOT / "data" / "store" / "character" / "bars_kr.pkl")
    need = [s for s in US if s not in have_us] + [s for s in KR if s not in have_kr]
    got = _load("bars_extra.pkl", {})
    for s in need:
        if s in got:
            continue
        df = yf.download(s, start="2005-01-01", auto_adjust=True, progress=False, multi_level_index=False)
        if df is None or df.empty:
            print(f"[bars] {s} 없음")
            continue
        df = df.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]]
        got[s] = df
        print(f"[bars] {s} {df.index[0].date()} ~ {df.index[-1].date()} {len(df)}일")
        time.sleep(0.5)
    _save("bars_extra.pkl", got)
    print(f"[bars] {len(got)}/{len(need)}종목")


def broker():
    import yfinance as yf
    got = _load("broker_us.pkl", {})
    for s in US:
        if s in got:
            continue
        try:
            ud = yf.Ticker(s).upgrades_downgrades
        except Exception as e:  # noqa: BLE001
            print(f"[broker] {s} 실패 : {e}")
            continue
        got[s] = ud
        n = 0 if ud is None else len(ud)
        first = "" if not n else str(ud.index.min())[:10]
        print(f"[broker] {s} {n}건 {first}")
        time.sleep(0.5)
    _save("broker_us.pkl", got)
    print(f"[broker] {len(got)}/{len(US)}종목")


def dart():
    import requests
    import collect_kr_dart as D
    key = D._key()
    if not key:
        print("[dart] DART_API_KEY 없음")
        return
    codes = D.corp_codes(key)
    got = _load("dart_rev.pkl", {})
    calls = 0
    for s in KR:
        corp = codes.get(s.split(".")[0])
        if not corp:
            print(f"[dart] {s} 회사 코드 없음")
            continue
        mine = got.setdefault(s, {})
        for year in range(2015, 2027):
            for rc, _ in D.REPORTS:
                k = f"{year}-{rc}"
                if k in mine:
                    continue
                r = requests.get(f"{D.API}/fnlttSinglAcnt.json", params={"crtfc_key": key, "corp_code": corp, "bsns_year": str(year), "reprt_code": rc}, timeout=30).json()
                calls += 1
                time.sleep(0.2)
                if r.get("status") != "000":
                    if r.get("status") == "013":   # 자료 없음 — 아직 안 나온 보고서 포함
                        mine[k] = None
                    continue
                rows = r.get("list") or []
                for fs in ("CFS", "OFS"):
                    x = next((x for x in rows if x.get("fs_div") == fs and x.get("account_nm") in D.REV_NAMES), None)
                    if x and D._amount(x.get("thstrm_amount")) is not None:
                        mine[k] = {"rev": D._amount(x["thstrm_amount"]), "add": D._amount(x.get("thstrm_add_amount")), "fs": fs, "rcept": (x.get("rcept_no") or "")[:8]}
                        break
                else:
                    mine[k] = {"none": "no-revenue"}
        _save("dart_rev.pkl", got)
        print(f"[dart] {s} 보고서 {sum(1 for v in mine.values() if v and 'rev' in v)}개")
    print(f"[dart] 호출 {calls}번")


def sec():
    sys.path.insert(0, str(ROOT / "experiments" / "nvda-report"))
    import expect as EX
    got = _load("sec_rev.pkl", {})
    tickers = EX._sec("https://www.sec.gov/files/company_tickers.json")
    cik = {v["ticker"]: str(v["cik_str"]).zfill(10) for v in tickers.values()}
    for s in US:
        if s in got:
            continue
        if s not in cik:
            print(f"[sec] {s} CIK 없음")
            continue
        try:
            j = EX._sec(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik[s]}.json")
        except Exception as e:  # noqa: BLE001
            print(f"[sec] {s} 실패 : {e}")
            continue
        g = (j.get("facts") or {}).get("us-gaap") or {}
        got[s] = {c: (g.get(c) or {}).get("units", {}).get("USD", []) for c in EX.REV_CONCEPTS if c in g}
        print(f"[sec] {s} 매출 항목 {len(got[s])}개")
    _save("sec_rev.pkl", got)
    print(f"[sec] {len(got)}/{len(US)}종목")


if __name__ == "__main__":
    {"bars": bars, "broker": broker, "dart": dart, "sec": sec}[sys.argv[1]]()
