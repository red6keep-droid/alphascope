"""가격 원인 판정 기록부 — 미국 장 마감 뒤 하루치(또는 지난 날 여럿)를 같은 규칙으로 판정해 한 줄씩 적는다.

    python experiments/cause-records/cause_day.py 2026-11-10 2026-11-27 --out out.jsonl
        [--days 2026-11-10,2026-11-11]   그 범위 안에서 이 날들만
        [--news-ref state/news-records]  뉴스 분류 기록(records/quick · home)을 읽을 git 참조
        [--prev prev.jsonl]              앞서 적은 판정(이어짐 칸)

규칙 판 = v3(기본, `--rule v1 · v2` 로 지난 판). v3 = v2 + 임원 변경(8-K 5.02)은 원문에서 대표 · 재무 책임자가 바뀔 때만 후보
            (재료 지도 A11-1 — 그 밖 임원 변경 A11-2 = 재료 아님, 떨어진 후보에 `임원 변경 — 재료 아님`. 원문을 못 읽으면 그대로 후보, 12-19 사용자).
재료 방향 · 어긋남 칸(모든 판, 종목 줄 — 기준 0-3 의 15, 12-19): mat = 원인 재료의 방향(주주에게 좋은가 — 가격과 상관없이 원문 · 서식으로)
            {dir ▲ · ▼ · 없음 · 갈림 · 유보, how}. 등급 변경 = 의견 쪽 · 실적 = 주당순이익 예상 대비(야후 실적 표, 발표 때 있던 값) ·
            8-K 1.01 · 2.01 · 3.02 · 5.02 = 원문 읽기(edgar_docs) · 7.01 · 8.01 = 자유 문장 파이썬 규칙(AI 몫이면 유보) · 서식 = 정기 보고서 없음 ·
            발행 ▼ · 합병 서류 · 13D 유보. agree = 맞음 · 어긋남 · 비교 안 함(방향이 ▲ · ▼ 가 아님). gap_why = 어긋남의 까닭 갈래(㉠ ~ ㉥ —
            지금 자료로 가릴 규칙이 없어 `유보`, 제4조 10항 갱신 대상). against = 의견이 그날 움직임과 반대라 떨어진 등급 변경(판정은 그대로,
            어긋남 사례로 남김 — 12-19 사용자).
v2 = v1 + 하위 `발표 칸 시험`(정기 일정 재료):
            발표 일정 재료(연준 결정 뺌)는 그 줄의 대상이 발표가 든 1시간 칸에서 그날 방향으로, 직전 20거래일
            같은 시각 칸 평소의 1배를 넘게 움직였을 때만 범위 ○, 아니면 × `대상 발표 칸 평소 1배 안`.
            장 전 · 1시간 칸이 성긴 대상은 선물로 잼(OWN_PROXY). 칸이 없으면 시험 안 함(note).
            참고 값 = 5년 국채 선물(ZF=F) 발표 칸 움직임(rate_k, 거르지 않음).
            발표 일정 = FRED · 연준 + 국채 입찰(TreasuryDirect, 이표채) · EIA 원유 재고(수요일 10:30, 그 주
            공휴일이면 하루 뒤 11:00 — 추정) · 소비자 신뢰지수(마지막 화요일 10:00). EIA 는 유가 ○ · 에너지 묶음 △.
단계(AI 0 · 웹 검색 0, 판정은 파이썬만):
 0 기계적   수정 종가와 원래 종가의 등락 차이(배당락 · 분할)가 그날 움직임의 절반을 넘으면 `기계적`.
 1 크기     평소 = 직전 60거래일 표준편차.
            종목 = 같은 묶음 다른 종목 중앙값을 뺀 값이 평소 2배 넘음 + 자기 등락도 평소 1배 넘음.
            층   = 시장 · 업종 − S&P · 세부 − 업종 · 다른 자산 중 평소 1배 넘음.
 2 범위     업종 · 세부 · 종목에서 위층 뺀 값과 자기 등락의 부호가 다르거나 자기 등락이 평소 1배 안이면 `거울`
            (덜 움직여 걸린 줄) — 원인을 찾지 않음.
 3 모양     1시간 봉(장 밖 포함, 동부): 밤사이 갭 · 장중 두 덩어리, 가장 크게 움직인 칸.
            두 덩어리가 방향이 다르고 둘 다 평소 1배를 넘으면 덩어리마다 판정(줄의 판정 = 종가 방향 덩어리).
 4 후보     전날 16:00 ~ 그날 16:00. 종목 = SEC 접수(시각 UTC → 동부) · 야후 실적 시각 · 야후 등급 변경 · 뉴스 분류 기록.
            층 = 연준 · FRED 발표 일정(시각 = 표). 같은 사건(실적 8-K + 실적 시각)은 하나로.
            뉴스 분류 기록(종목 · 홈)은 `articles` 칸에 표시만 — 기사를 사건으로 묶는 일은 이 판(v0)에서 하지 않는다.
 5 시험     시각: 밤사이 덩어리 = 전날 16:00 ~ 그날 09:30 / 장중 = 몰린 칸 시작 3시간 전 ~ 칸 끝(보도는 칸 끝 2시간 뒤까지).
            모르는 시각 = △. 거시 일정은 가장 크게 움직인 칸 하나로 잼(24시간 자산의 밤사이 창이 하루 전체라서).
            몰린 칸이 정규장 첫 칸이면 창 시작 = 전날 16:00. 범위: 종목 후보는 그 종목 자신 ○ · 등급 변경은 의견 쪽이
            움직임과 반대면 ×, 거시 일정은 시장 · 다른 자산 ○ · 금리 민감 묶음(리츠 · 유틸리티 · 금융 · 은행 · 주택) △ · 그 밖 업종 ×.
 6 판정     깨끗(공식 · 시각 ○ · 범위 ○ · 일상 서류 아님) 하나 = 명확 · 둘 이상 = 쌓인 압력 · 약한 것만 = 유력 · 없음 = 못 찾음.
            떨어진 후보는 까닭과 함께 남김.
 영향       같은 날 같은 묶음에서 원인이 난 줄(출발점)이 있으면, 직전 60거래일 기울기의 부호로 방향이 맞는지 보고
            맞으면 `대상 등락 ÷ 출발점 등락 ÷ 기울기`(1 = 평소만큼)를 적음. 맞지 않으면 떨어진 까닭으로.
 이어짐     직전 5거래일 같은 대상에 원인 판정이 있으면 표시.
 뒤 값      다음 1 · 5 · 10거래일 위층 뺀 값 합 × 그날 방향 ÷ 평소 — `after` 줄로 따로 덧붙임(판정 줄은 고치지 않음).
"""
import argparse
import gzip
import json
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd
import requests
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "issue_store"))
sys.path.append(os.path.join(ROOT, "experiments"))
import state_git  # noqa: E402
from fetch_calendar import RELEASES  # noqa: E402

RULE = "v3"
RULE_NOW = RULE   # main 이 --rule 로 바꿈 — 후보 단계(sec_candidates)가 읽는다
_EPS = {}         # 종목 → [(발표 시각, 예상, 실제)] — 야후 실적 표(주당순이익)
RATE = "ZF=F"  # 5년 국채 선물 — 24시간 · 정각 1시간 칸
# 발표 칸 시험에서 장 전 칸이 없거나 성긴 대상 → 선물(부호 -1 = 가격과 금리가 반대)
OWN_PROXY = {"^GSPC": ("ES=F", 1), "QQQ": ("NQ=F", 1), "IWM": ("RTY=F", 1),
             "^TNX": ("ZN=F", -1), "^FVX": ("ZF=F", -1), "^IRX": ("ZT=F", -1)}
OIL = {"CL=F"}
OIL_GROUP = {"XLE", "XOP", "OIH"}
ET = "America/New_York"

SECTOR = {"Information Technology": "XLK", "Financials": "XLF", "Energy": "XLE", "Health Care": "XLV",
          "Consumer Staples": "XLP", "Consumer Discretionary": "XLY", "Utilities": "XLU", "Industrials": "XLI",
          "Materials": "XLB", "Real Estate": "XLRE", "Communication Services": "XLC"}
SUB_GICS = {"Semiconductors": "SMH", "Semiconductor Materials & Equipment": "SMH", "Application Software": "IGV",
            "Systems Software": "IGV", "Diversified Banks": "KBE", "Regional Banks": "KRE", "Biotechnology": "XBI",
            "Oil & Gas Exploration & Production": "XOP", "Oil & Gas Equipment & Services": "OIH",
            "Aerospace & Defense": "ITA", "Passenger Airlines": "JETS", "Homebuilding": "ITB", "Gold": "GDX",
            "Health Care Equipment": "IHI", "Pharmaceuticals": "IHE", "Investment Banking & Brokerage": "IAI",
            "Financial Exchanges & Data": "IAI"}
MKT = {"^GSPC": "S&P 500", "QQQ": "나스닥 100", "IWM": "러셀 2000"}
SEC_NAME = {"XLK": "기술", "XLF": "금융", "XLE": "에너지", "XLV": "헬스케어", "XLP": "필수 소비재", "XLY": "경기 소비재",
            "XLU": "유틸리티", "XLI": "산업재", "XLB": "소재", "XLRE": "부동산", "XLC": "커뮤니케이션"}
SUB = {"SMH": ("반도체", "XLK"), "IGV": ("소프트웨어", "XLK"), "CIBR": ("사이버 보안", "XLK"), "SKYY": ("클라우드", "XLK"),
       "KBE": ("은행", "XLF"), "KRE": ("지역 은행", "XLF"), "KIE": ("보험", "XLF"), "IAI": ("증권 · 거래소", "XLF"),
       "XBI": ("바이오", "XLV"), "IHI": ("의료 기기", "XLV"), "IHE": ("제약", "XLV"), "XOP": ("석유 · 가스 개발", "XLE"),
       "OIH": ("유전 서비스", "XLE"), "ITA": ("항공 우주 · 방산", "XLI"), "IYT": ("운송", "XLI"), "JETS": ("항공사", "XLI"),
       "ITB": ("주택 건설", "XLY"), "XRT": ("소매", "XLY"), "GDX": ("금 채굴", "XLB"), "XME": ("금속 · 광산", "XLB")}
OTH = {"^TNX": ("10년 금리", "diff"), "^FVX": ("5년 금리", "diff"), "^IRX": ("3개월 금리", "diff"),
       "^VIX": ("변동성 지수", "diff"), "HYG": ("하이일드", "pct"), "DX-Y.NYB": ("달러 지수", "pct"),
       "CL=F": ("유가", "pct"), "GC=F": ("금", "pct"), "HG=F": ("구리", "pct"), "NG=F": ("천연가스", "pct"),
       "BTC-USD": ("비트코인", "pct")}

# SEC 서류 — 빼는 것(대량 · 일상 거래 신고)과 약한 것(큰 움직임을 낸 적 거의 없는 일상 서류)
SKIP_FORMS = {"4", "3", "5", "144", "S-8", "S-8 POS", "FWP", "13F-HR", "SC 13G", "SC 13G/A", "11-K", "424B2", "424B3",
              "SD", "CORRESP", "UPLOAD", "DEFA14A", "ARS", "25-NSE", "CERT",
              "SCHEDULE 13G", "SCHEDULE 13G/A"}
ROUTINE_ITEMS = {"5.07", "9.01", "2.03", "3.02", "5.03", "5.08"}
ITEM_KIND = {"2.02": ("A1", "실적"), "1.01": ("A", "중요 계약"), "1.02": ("A", "계약 종료"), "2.01": ("A", "인수 · 매각 끝"),
             "2.05": ("A", "구조 조정 비용"), "2.06": ("A", "자산 손상"), "3.01": ("A", "상장 요건"), "4.02": ("A", "재무제표 정정"),
             "5.02": ("A11", "임원 변경"), "7.01": ("A", "공정 공시"), "8.01": ("A", "기타 발표"), "1.05": ("A", "보안 사고")}
RATE_SENSITIVE = {"XLRE", "XLU", "XLF", "KBE", "KRE", "ITB"}
NEWS_SKIP_AREA = {"Flows", "Other", None}
NEWS_SKIP_ISSUE = {"MARKET_STRUCTURE", "INVESTOR_CALLS", None}

WT = os.path.abspath(os.path.join(ROOT, ".."))
# 본 폴더(data/store · .env · 상태 참조) — worktree 에서는 옆의 AlphaScope, CI 에서는 체크아웃 폴더. CAUSE_MAIN 으로 정할 수 있다
MAIN = os.environ.get("CAUSE_MAIN") or next((p for p in (os.path.join(WT, "AlphaScope"), ROOT) if os.path.isdir(os.path.join(p, ".git")) or os.path.exists(os.path.join(p, ".git"))), ROOT)
MISSING = {}  # 못 받은 출처 — 줄의 sources 칸에 `못 받음`으로 적는다
FAILED = set()  # (출처, 종목) — 종목마다 못 받은 출처


def _env(name):
    v = os.environ.get(name, "").strip()
    for base in (ROOT, MAIN):
        p = os.path.join(base, ".env")
        if not v and os.path.exists(p):
            for line in open(p, encoding="utf-8"):
                if line.startswith(name + "="):
                    v = line.split("=", 1)[1].strip().strip('"').strip("'")
    return v


# ---------------------------------------------------------------- 시세
THIN = 0.2   # 그날 봉이 빠진 종목이 이 몫을 넘으면 그날은 판정하지 않는다


def daily(syms, d0, d1):
    px = yf.download(sorted(syms), start=(d0 - pd.Timedelta(days=160)).strftime("%Y-%m-%d"),
                     end=(d1 + pd.Timedelta(days=20)).strftime("%Y-%m-%d"), interval="1d",
                     auto_adjust=False, progress=False, threads=True)
    adj, raw = px["Adj Close"], px["Close"]
    for f in (adj, raw):
        f.index = pd.to_datetime(f.index).tz_localize(None)
    cal = adj["^GSPC"].dropna().index
    return adj.loc[cal], raw.loc[cal]


def hourly(syms, d0, d1):
    out = {}
    syms = sorted(syms)
    for i in range(0, len(syms), 40):
        part = syms[i:i + 40]
        h = yf.download(part, start=(d0 - pd.Timedelta(days=6)).strftime("%Y-%m-%d"),
                        end=(d1 + pd.Timedelta(days=2)).strftime("%Y-%m-%d"), interval="60m", prepost=True,
                        auto_adjust=True, progress=False, threads=True, group_by="ticker")
        if h.empty:
            continue
        h.index = h.index.tz_convert(ET).tz_localize(None)
        for s in part:
            try:
                f = h[s][["Open", "Close"]].dropna()
            except KeyError:
                continue
            if not f.empty:
                out[s] = f
    return out


def shape(h, d, prev, pc, sd, sign, unit="%"):
    """1시간 봉으로 덩어리 나누기. pc = 전날 종가(원래 값), sd = 평소(자기 등락 — % 또는 포인트)."""
    chg = (lambda a, b: (a / b - 1) * 100) if unit == "%" else (lambda a, b: a - b)
    if h is None:
        return {"note": "1시간 없음"}
    lo, hi = prev + pd.Timedelta(hours=16), d + pd.Timedelta(hours=16)
    w = h[(h.index >= lo) & (h.index < hi)]
    if w.empty:
        return {"note": "1시간 없음"}
    reg = w[w.index >= d + pd.Timedelta(hours=9, minutes=30)]
    op = reg["Open"].iloc[0] if not reg.empty else None
    cl = w["Close"].iloc[-1]
    gap = chg(op, pc) if op else None
    intra = chg(cl, op) if op else None
    cum = chg(w["Close"], pc)
    steps = cum.diff().fillna(cum.iloc[0])
    big = steps.abs().idxmax()
    chunks = []
    if gap is not None:
        chunks = [{"part": "밤사이", "move": round(gap, 2)}, {"part": "장중", "move": round(intra, 2)}]
    split = bool(gap is not None and np.sign(gap) != np.sign(intra) and abs(gap) > sd and abs(intra) > sd)
    if gap is None:
        main = "장중"
    elif split:
        main = "밤사이" if np.sign(gap) == sign else "장중"
    else:
        main = "밤사이" if abs(gap) >= abs(intra) else "장중"
    # 장중 덩어리의 몰린 칸 = 정규장 칸 중 가장 큰 칸
    rsteps = steps[steps.index >= d + pd.Timedelta(hours=9, minutes=30)]
    rbig = rsteps.abs().idxmax() if not rsteps.empty else big
    return {"gap": None if gap is None else round(gap, 2), "intra": None if intra is None else round(intra, 2),
            "big": big.strftime("%m-%d %H:%M"), "big_move": round(float(steps[big]), 2),
            "intra_big": rbig.strftime("%m-%d %H:%M"), "split": split, "main": main, "chunks": chunks,
            "_rbig": rbig, "_big": big, "_first": not reg.empty and rbig == reg.index[0]}


def time_test(t, part, d, prev, rbig, is_news, first=False, big=None):
    """○ · △ · × 와 앞섬(분, + = 사건이 칸보다 앞).
    big 을 주면(거시 재료) 덩어리 창 대신 가장 크게 움직인 칸 하나로 잰다 — 24시간 거래 자산의 밤사이 창이 하루 전체라서.
    first = 장중 몰린 칸이 정규장 첫 칸(09:30) — 장 밖 사건을 처음 받는 칸이라 창 시작을 전날 16:00 으로."""
    if t is None:
        return "△", None
    if big is not None:
        lo, hi = big - pd.Timedelta(hours=3), big + pd.Timedelta(hours=1) + (pd.Timedelta(hours=2) if is_news else pd.Timedelta(0))
        return ("○" if lo <= t <= hi else "×"), int((big - t).total_seconds() // 60)
    if part == "밤사이":
        lo, hi = prev + pd.Timedelta(hours=16), d + pd.Timedelta(hours=9, minutes=30)
        ok = lo <= t <= hi + (pd.Timedelta(hours=2) if is_news else pd.Timedelta(0))
        return ("○" if ok else "×"), int((hi - t).total_seconds() // 60)
    lo, hi = rbig - pd.Timedelta(hours=3), rbig + pd.Timedelta(hours=1) + (pd.Timedelta(hours=2) if is_news else pd.Timedelta(0))
    if first:
        lo = prev + pd.Timedelta(hours=16)
    return ("○" if lo <= t <= hi else "×"), int((rbig - t).total_seconds() // 60)


# ---------------------------------------------------------------- 후보
_CIK = None


def edgar(url):
    ua = _env("EDGAR_USER_AGENT")
    if not ua:  # 블로그 공개 문의 주소 — 사이트 페이지와 같은 값을 그대로 쓴다
        sys.path.insert(0, os.path.join(ROOT, "experiments", "site-pages"))
        from render_site_pages import CONTACT_EMAIL
        ua = f"Newfact {CONTACT_EMAIL}"
    for wait in (0, 2, 10):
        time.sleep(0.2 + wait)
        r = requests.get(url, headers={"User-Agent": ua, "Accept-Encoding": "gzip, deflate"}, timeout=30)
        if r.status_code == 200:
            return r.json()
        if r.status_code not in (429, 503):
            break
    raise RuntimeError(f"EDGAR {r.status_code}")


def cik(sym):
    global _CIK
    if _CIK is None:
        p = os.path.join(MAIN, "data", "store", "character", "earn_raw", "us_cik.json")
        if os.path.exists(p):
            _CIK = json.load(open(p))
        else:
            d = edgar("https://www.sec.gov/files/company_tickers.json")
            _CIK = {v["ticker"].upper(): int(v["cik_str"]) for v in d.values()}
    return _CIK.get(sym) or _CIK.get(sym.replace(".", "-"))


_SUBS = {}


def sec_candidates(sym, lo, hi):
    try:
        c = cik(sym)
    except Exception as e:  # noqa: BLE001 — 종목 번호 목록을 못 받으면 줄마다 `못 받음`, 판정은 이어 간다
        return [], f"SEC 못 받음({e})"
    if not c:
        return [], "CIK 없음"
    if sym not in _SUBS:
        try:
            _SUBS[sym] = edgar(f"https://data.sec.gov/submissions/CIK{int(c):010d}.json")["filings"]["recent"]
        except Exception as e:  # noqa: BLE001
            return [], f"SEC 못 받음({e})"
    rec = _SUBS[sym]
    out = []
    n = len(rec["form"])
    for f, t, it, acc, doc in zip(rec["form"], rec["acceptanceDateTime"], rec.get("items", [""] * n),
                                  rec.get("accessionNumber", [""] * n), rec.get("primaryDocument", [""] * n)):
        if f in SKIP_FORMS:
            continue
        t = pd.Timestamp(t).tz_convert(ET).tz_localize(None)
        if not (lo <= t <= hi):
            continue
        items = [x.strip() for x in (it or "").split(",") if x.strip()]
        main = [x for x in items if x not in ROUTINE_ITEMS]
        url = f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{acc.replace('-', '')}/{doc}" if acc and doc else None
        if f.startswith("8-K") and "5.02" in main and RULE_NOW not in ("v1", "v2") and officer_502(url) is False:
            main = [x for x in main if x != "5.02"]
            if not main:   # 임원 변경만 있던 8-K — 후보에서 뺌(떨어진 후보에 까닭과 함께)
                out.append({"src": "SEC", "form": f, "items": items, "t": t, "kind": "A11", "label": "임원 변경", "url": url,
                            "official": True, "routine": True, "event": f"{f}:임원 변경", "excluded": "임원 변경 — 재료 아님(재료 지도 A11-2)"})
                continue
        if f.startswith("8-K"):
            kind, label = ITEM_KIND.get(main[0], ("A", f"8-K {main[0]}")) if main else ("A", "8-K 일상(" + ",".join(items) + ")")
            routine = not main
        elif f in ("10-Q", "10-K"):
            kind, label, routine = "A", f"정기 보고서 {f}", True
        elif f in ("424B5", "424B7"):
            kind, label, routine = "A", "증권 발행(투자 설명서)", False
        elif f.startswith(("SC 13D", "SCHEDULE 13D")):
            kind, label, routine = "A", "5% 넘는 지분 신고(13D)", False
        elif f.startswith(("S-4", "DEFM14A", "PREM14A", "425")):
            kind, label, routine = "A", f"인수 · 합병 서류 {f}", False
        else:
            kind, label, routine = "A", f"서류 {f}", True
        out.append({"src": "SEC", "form": f, "items": items, "main_items": main, "t": t, "kind": kind, "label": label, "url": url,
                    "official": True, "routine": routine, "event": "실적" if "2.02" in items else f"{f}:{label}"})
    return out, None


_502 = {}


def officer_502(url):
    """8-K 5.02 원문 → True = 대표 · 재무 책임자가 바뀜(재료 지도 A11-1) · False = 그 밖 임원 · None = 못 읽음."""
    if not url:
        return None
    if url not in _502:
        try:
            sys.path.insert(0, os.path.join(ROOT, "experiments"))
            import edgar_docs as ED
            g = ED.read(url, ["5.02"]).get("5.02") or {}
            _502[url] = None if not g.get("how") or g["how"].startswith("원문에서") else \
                bool(g.get("ceo_leave") or g.get("ceo_join") or g.get("cfo_leave") or g.get("cfo_join"))
        except Exception:  # noqa: BLE001
            _502[url] = None
    return _502[url]


def eps_near(sym, t):
    """실적 후보 시각 t 앞뒤 하루 안의 야후 실적 표 줄 → (예상, 실제) 또는 None."""
    if t is None:
        return None
    for et, est, rep in _EPS.get(sym, []):
        if abs((et - t).total_seconds()) <= 86400 and est is not None and rep is not None:
            return est, rep
    return None


def material(c, sym):
    """원인 후보 → 재료 방향 {dir, how} (가격과 상관없이 — 기준 0-3 의 15)."""
    if not c:
        return None
    src = c.get("src")
    if src == "등급 변경":
        return {"dir": {1: "▲", -1: "▼"}.get(c.get("opdir"), "없음"), "how": "등급 의견"}
    if src == "실적 일정" or (src == "SEC" and "2.02" in (c.get("items") or [])):
        e = eps_near(sym, pd.Timestamp(c["_t"]) if c.get("_t") is not None else None)
        if e is None:
            return {"dir": "유보", "how": "예상 대비:주당순이익 자료 없음"}
        est, rep = e
        return {"dir": "▲" if rep > est else "▼" if rep < est else "없음", "how": f"주당순이익 {rep:g} · 예상 {est:g}"}
    if src != "SEC":
        return {"dir": "유보", "how": f"방향 규칙 없음({src})"}
    f = str(c.get("form") or "")
    its = c["main_items"] if c.get("main_items") is not None else [x for x in (c.get("items") or []) if x not in ROUTINE_ITEMS]   # v3 에서 뺀 5.02 는 빼고
    if f in ("10-Q", "10-K"):
        return {"dir": "없음", "how": "정기 보고서(실적을 따름)"}
    if f in ("424B5", "424B7"):
        return {"dir": "▼", "how": "증권 발행(일반공모 · 빚 = ▼)"}
    if f.startswith(("S-4", "DEFM14A", "PREM14A", "425")):
        return {"dir": "유보", "how": "합병 서류(쪽은 사슬)"}
    if f.startswith(("SC 13D", "SCHEDULE 13D")):
        return {"dir": "유보", "how": "5% 넘는 지분 신고"}
    if c.get("excluded") or not its:
        return {"dir": "없음", "how": c.get("excluded") or "일상 서류"}
    sys.path.insert(0, os.path.join(ROOT, "experiments"))
    import edgar_docs as ED
    import material_map as MM
    it = its[0]
    try:
        if it in ED.READERS and c.get("url"):
            g = ED.read(c["url"], [it]).get(it) or {}
            d, how = g.get("dir"), str(g.get("how") or "")
            return {"dir": d if d in ("▲", "▼") else ("없음" if how.startswith(("재료에서 뺌", "결과:", "견해:", "정정:")) else "유보"), "how": how}
        if it in ("7.01", "8.01") and c.get("url"):
            import edgar_free_text as FT
            keep = [x for x in (c.get("items") or []) if x in its or x in ROUTINE_ITEMS]   # v3 에서 뺀 5.02 는 `다른 항목이 맡음`으로 세지 않음
            got = FT.classify(keep, FT.segments(ED.text_of(c["url"])))
            if got["line"] == "ai":
                return {"dir": "유보", "how": "자유 문장(AI 몫)"}
            d = got.get("dir")
            return {"dir": d if d in ("▲", "▼", "갈림") else "없음", "how": f"자유 문장:{got.get('why')}"}
    except Exception as e:  # noqa: BLE001
        return {"dir": "유보", "how": f"원문 못 읽음({type(e).__name__})"}
    d, how = MM.US_8K_DIR.get(it, (None, "원문:항목 규칙 없음"))
    return {"dir": d if d in ("▲", "▼") else "유보", "how": how}


def gap_fields(r, main_full, tested):
    """종목 줄의 재료 방향 · 어긋남 칸."""
    out = {} if main_full else {"agree": "비교 안 함"}
    m = material(main_full, r["sym"]) if main_full else None
    if m:
        out["mat"] = m
        md = {"▲": 1, "▼": -1}.get(m["dir"])
        out["agree"] = "비교 안 함" if md is None else ("맞음" if md == r.get("dir") else "어긋남")
        if out["agree"] == "어긋남":
            out["gap_why"] = "유보"   # ㉠ 예상 · ㉡ 새어 나감 · ㉢ 덮음 · ㉣ 크기 · ㉤ 갈림 · ㉥ 시간 축 — 가릴 규칙 전
    ag = [{"label": c["label"], "t": c["t"]} for c in tested if c.get("why") == "의견 방향 반대"]
    if ag:
        out["against"] = ag
    return out


def eps_check(r, sec):
    """실적 판정 줄의 실제 주당순이익을 회사 보도자료와 맞춘 칸(eps_doc.read) — 못 읽으면 까닭만. 판정은 바꾸지 않는다."""
    import re
    import eps_doc
    m = re.search(r"주당순이익 (-?[\d.]+)", (r.get("mat") or {}).get("how") or "")
    try:
        return (eps_doc.read(sec, float(m.group(1))) if m else None) or {"kind": None, "why": "실적 공시 없음"}
    except Exception as e:  # noqa: BLE001
        return {"kind": None, "why": f"원문 못 읽음({type(e).__name__})"}


_EARN = {}


def earnings_candidates(sym, lo, hi):
    if sym not in _EARN:
        try:
            e = _ticker(sym.replace(".", "-")).get_earnings_dates(limit=12)
            _EARN[sym] = [] if e is None else [pd.Timestamp(x).tz_convert(ET).tz_localize(None) for x in e.index]
            if e is not None and sym not in _EPS:
                _EPS[sym] = [(pd.Timestamp(i).tz_convert(ET).tz_localize(None), _num(r.get("EPS Estimate")), _num(r.get("Reported EPS")))
                             for i, r in e.iterrows()]
        except Exception:  # noqa: BLE001
            _EARN[sym] = []
        if not _EARN[sym]:  # 지난 실적 날이 하나도 없으면 받지 못한 것
            FAILED.add(("실적 일정", sym))
    out = []
    for t in _EARN[sym]:
        if lo <= t <= hi:
            out.append({"src": "실적 일정", "t": t, "kind": "A1", "label": "실적", "official": True, "routine": False,
                        "event": "실적"})
    return out


_UD = {}
_TK = None


def _num(v):
    try:
        v = float(v)
        return None if v != v else v
    except (TypeError, ValueError):
        return None


def _ticker(sym):
    return yf.Ticker(sym)


def prefetch_tables(syms):
    """종목별 등급 변경 · 실적 일정을 따로 프로세스(yahoo_tables.py)로 야후 아시아 서버에서 받아 _UD · _EARN 을 채운다.
    미국 서버의 등급 변경 표는 11월 중순 뒤 줄이 비어 있다(experiments/yahoo_asia.py)."""
    if not syms:
        return
    import tempfile
    out = os.path.join(tempfile.mkdtemp(), "yahoo_tables.json")
    subprocess.run([sys.executable, os.path.join(HERE, "yahoo_tables.py"), ",".join(sorted(syms)), "--out", out], check=True)
    for sym, row in json.load(open(out, encoding="utf-8")).items():
        if "ud" in row:
            u = pd.DataFrame(row["ud"])
            if not u.empty:
                u.index = pd.to_datetime(u.pop("t"))
            _UD[sym] = u
            if u.empty:
                FAILED.add(("등급 변경", sym))
        else:
            _UD[sym] = pd.DataFrame()
            FAILED.add(("등급 변경", sym))
        _EARN[sym] = [pd.Timestamp(x).tz_convert(ET).tz_localize(None) for x in row.get("earn", [])]
        _EPS[sym] = [(pd.Timestamp(x["t"]).tz_convert(ET).tz_localize(None), _num(x.get("est")), _num(x.get("rep"))) for x in row.get("eps", [])]
        if not _EARN[sym]:
            FAILED.add(("실적 일정", sym))


def broker_candidates(sym, lo, hi):
    if sym not in _UD:
        try:
            u = _ticker(sym.replace(".", "-")).upgrades_downgrades
            _UD[sym] = u if u is not None else pd.DataFrame()
        except Exception:  # noqa: BLE001
            _UD[sym] = pd.DataFrame()
        if _UD[sym].empty:  # 큰 종목은 지난 등급 변경이 늘 있다 — 비었으면 받지 못한 것
            FAILED.add(("등급 변경", sym))
    u = _UD[sym]
    out = []
    if u.empty:
        return out
    for gd, r in u.iterrows():
        t = pd.Timestamp(gd)
        t = (t.tz_localize("UTC") if t.tzinfo is None else t).tz_convert(ET).tz_localize(None)
        if not (lo <= t <= hi):
            continue
        act = str(r.get("Action", "")).lower()
        if act not in ("up", "down", "init"):
            continue  # 목표가만 · 유지 = 시장의 반응(후보 아님)
        opdir = {"up": 1, "down": -1}.get(act, 0)
        if act == "init":
            g = str(r.get("ToGrade", "")).lower()
            opdir = 1 if any(w in g for w in ("buy", "outperform", "overweight")) else (-1 if any(w in g for w in ("sell", "underperform", "underweight")) else 0)
        out.append({"src": "등급 변경", "t": t if (t.hour, t.minute) != (19, 0) else None, "kind": "C", "opdir": opdir,
                    "label": f"{r.get('Firm')} {act} {r.get('FromGrade', '')}→{r.get('ToGrade', '')}",
                    "official": False, "routine": False, "event": f"등급:{r.get('Firm')}"})
    return out


_NEWS = {}


def news_items(ref, source, day):
    key = (source, day)
    if key in _NEWS:
        return _NEWS[key]
    p = f"{ref}:records/{source}/{day[:4]}/{day[5:]}.jsonl.gz"
    try:
        rows = state_git.jsonl(p, MAIN) if state_git.show(p, MAIN) is not None else None
    except Exception:  # noqa: BLE001
        rows = None
    _NEWS[key] = rows
    return rows


def news_window(ref, source, lo, hi):
    days = sorted({lo.strftime("%Y-%m-%d"), (lo + pd.Timedelta(hours=8)).strftime("%Y-%m-%d"),
                   hi.strftime("%Y-%m-%d"), (hi + pd.Timedelta(hours=8)).strftime("%Y-%m-%d")})
    got, missing = [], True
    for dd in days:
        rows = news_items(ref, source, dd)
        if rows is None:
            continue
        missing = False
        for x in rows:
            t = pd.Timestamp(x.get("published_at")).tz_convert(ET).tz_localize(None)
            if lo <= t <= hi:
                got.append((t, x))
    return got, missing


def stock_news_candidates(ref, sym, lo, hi):
    got, missing = news_window(ref, "quick", lo, hi)
    out = []
    for t, x in got:
        if not any(s.get("ticker") == sym for s in x.get("scores") or []):
            continue
        if x.get("area") in NEWS_SKIP_AREA or x.get("issue") in NEWS_SKIP_ISSUE or x.get("scope") != "stock":
            continue
        ev = "실적" if x.get("issue") == "EARNINGS" else f"보도:{x.get('issue')}"
        out.append({"src": "뉴스", "t": t, "kind": "A", "label": (x.get("title_ko") or x.get("title") or "")[:80],
                    "official": False, "routine": False, "event": ev, "news": True})
    return out, missing


def macro_candidates(ref, lo, hi, cal):
    out = [dict(c) for c in cal if lo <= c["t"] <= hi]
    got, missing = news_window(ref, "home", lo, hi)
    for t, x in got:
        if x.get("area") not in ("Macro",) or x.get("scope") not in (None, "market"):
            continue
        out.append({"src": "뉴스", "t": t, "kind": "B", "label": (x.get("title_ko") or x.get("title") or "")[:80],
                    "official": False, "routine": False, "event": f"거시보도:{x.get('item_id')}", "news": True, "macro": True})
    return out, missing


def macro_calendar(d0, d1):
    cal = []
    key = _env("FRED_API_KEY")
    for rid, (sub, t) in RELEASES.items():
        try:
            r = requests.get("https://api.stlouisfed.org/fred/release/dates", params={
                "release_id": rid, "api_key": key, "file_type": "json",
                "realtime_start": (d0 - pd.Timedelta(days=10)).strftime("%Y-%m-%d"),
                "realtime_end": (d1 + pd.Timedelta(days=3)).strftime("%Y-%m-%d"),
                "include_release_dates_with_no_data": "true"}, timeout=60)
            ds = [x["date"] for x in r.json().get("release_dates", [])]
        except Exception:  # noqa: BLE001
            ds = []
            MISSING["FRED 일정"] = "못 받음"
        for dd in ds:
            hh, mm = map(int, t.split(":"))
            cal.append({"src": "발표 일정", "t": pd.Timestamp(dd) + pd.Timedelta(hours=hh, minutes=mm), "kind": "B2",
                        "label": sub, "official": True, "routine": False, "event": f"지표:{sub}", "macro": True})
    ev = lambda t, label, **k: {"src": "발표 일정", "t": t, "kind": "B2", "label": label, "official": True,  # noqa: E731
                                "routine": False, "event": f"지표:{label}", "macro": True, **k}
    try:  # 국채 입찰(이표채) — 마감 시각 그대로
        r = requests.get("https://www.treasurydirect.gov/TA_WS/securities/auctioned",
                         params={"format": "json", "days": str((pd.Timestamp.now() - d0).days + 15)}, timeout=60,
                         headers={"User-Agent": "research-script"})
        for x in r.json():
            if x.get("securityType") not in ("Note", "Bond", "TIPS"):
                continue
            day = pd.Timestamp((x.get("competitiveAuctionCloseDate") or x.get("auctionDate"))[:10])
            tm = pd.to_datetime(x.get("competitiveAuctionCloseTime") or "01:00 PM", format="%I:%M %p")
            if d0 - pd.Timedelta(days=5) <= day <= d1 + pd.Timedelta(days=3):
                cal.append(ev(day + pd.Timedelta(hours=tm.hour, minutes=tm.minute), f"{x['securityTerm']} 국채 입찰"))
    except Exception:  # noqa: BLE001
        pass
    from pandas.tseries.holiday import USFederalHolidayCalendar
    hol = set(USFederalHolidayCalendar().holidays(d0 - pd.Timedelta(days=10), d1 + pd.Timedelta(days=10)))
    for day in pd.date_range(d0 - pd.Timedelta(days=5), d1 + pd.Timedelta(days=3)):
        if day.weekday() == 2:  # EIA 원유 재고
            wk = {day - pd.Timedelta(days=k) for k in range(3)}
            t = day + (pd.Timedelta(days=1, hours=11) if wk & hol else pd.Timedelta(hours=10, minutes=30))
            cal.append(ev(t, "EIA 원유 재고", scope="oil", guess=bool(wk & hol)))
        if day.weekday() == 1 and (day + pd.Timedelta(days=7)).month != day.month:
            cal.append(ev(day + pd.Timedelta(hours=10), "소비자 신뢰지수"))
    fomc = os.path.join(MAIN, "data", "store", "calendar", "fomc.csv")
    if not os.path.exists(fomc):
        MISSING["연준 일정"] = "못 받음"
    else:
        f = pd.read_csv(fomc)
        for _, r in f.iterrows():
            day = pd.Timestamp(r["day"])
            if d0 - pd.Timedelta(days=5) <= day <= d1 + pd.Timedelta(days=3):
                hh, mm = map(int, str(r.get("time_et") or "14:00").split(":"))
                cal.append({"src": "발표 일정", "t": day + pd.Timedelta(hours=hh, minutes=mm), "kind": "B2",
                            "label": "연준 결정", "official": True, "routine": False, "event": "지표:연준", "macro": True})
    return cal


def rate_test(cal, d0, d1):
    """발표 일정 지표마다 5년 국채 선물의 발표 칸 움직임 ÷ 평소(직전 20거래일 08 ~ 15시 칸 표준편차)."""
    h = yf.download(RATE, start=(d0 - pd.Timedelta(days=40)).strftime("%Y-%m-%d"),
                    end=(d1 + pd.Timedelta(days=2)).strftime("%Y-%m-%d"), interval="60m", prepost=True,
                    auto_adjust=True, progress=False)
    if h.empty:
        return
    c = h["Close"].squeeze()
    c.index = c.index.tz_convert(ET).tz_localize(None)
    st = (c.pct_change(fill_method=None) * 100).dropna()
    st = st[(st.index.hour >= 8) & (st.index.hour <= 15)]
    days = sorted({t.normalize() for t in st.index})
    for x in cal:
        if x["event"] == "지표:연준":
            continue
        bar = x["t"].floor("h")
        if bar not in st.index:
            x["rate_k"] = None
            continue
        before = [dd for dd in days if dd < bar.normalize()][-20:]
        base = st[(st.index.normalize() >= before[0]) & (st.index < bar.normalize())] if before else st.iloc[0:0]
        sd = base.std()
        x["rate_k"] = round(float(abs(st[bar]) / sd), 2) if sd else None


def own_hourly(syms, d0, d1):
    """발표 칸 시험용 — 직전 20거래일 평소를 재려고 40일 앞부터. 칸 시작 시각(동부) → 종가."""
    want = {s: OWN_PROXY.get(s, (s, 1)) for s in syms}
    got = {}
    ps = sorted({p for p, _ in want.values()})
    for i in range(0, len(ps), 40):
        part = ps[i:i + 40]
        h = yf.download(part, start=(d0 - pd.Timedelta(days=40)).strftime("%Y-%m-%d"),
                        end=(d1 + pd.Timedelta(days=2)).strftime("%Y-%m-%d"), interval="60m", prepost=True,
                        auto_adjust=True, progress=False, threads=True, group_by="ticker")
        if h.empty:
            continue
        h.index = h.index.tz_convert(ET).tz_localize(None)
        for p in part:
            try:
                c = h[p]["Close"].dropna()
            except KeyError:
                continue
            if not c.empty:
                got[p] = c
    return {s: (got.get(p), sign, p) for s, (p, sign) in want.items()}


def own_bar_k(ser, sign, t, move_dir, etf=False):
    """발표가 든 칸의 움직임(그날 방향 쪽 +) ÷ 직전 20거래일 같은 시각 칸의 평소. 칸이 없으면 None.
    정각이 아닌 발표(08:30 · 09:15 · 10:30)는 칸의 앞부분이 발표 전이라 다음 칸까지 보고 큰 쪽.
    ETF 는 장 전(09:30 앞) 칸이 성겨 시험하지 않음."""
    if ser is None or t is None or (etf and t < t.normalize() + pd.Timedelta(hours=9, minutes=30)):
        return None
    idx = ser.index[ser.index <= t]
    if len(idx) < 2 or t - idx[-1] >= pd.Timedelta(hours=1) or idx[-1].normalize() != t.normalize():
        return None
    st = ser.pct_change(fill_method=None) * 100
    pos = ser.index.get_loc(idx[-1])
    bars = [idx[-1]]
    if t != idx[-1] and pos + 1 < len(ser.index) and ser.index[pos + 1].normalize() == t.normalize():
        bars.append(ser.index[pos + 1])
    ks = []
    for bar in bars:
        same = st[(st.index.time == bar.time()) & (st.index.normalize() < bar.normalize())].dropna().iloc[-20:]
        sd = same.std()
        if sd and len(same) >= 10:
            ks.append(float(st[bar] * sign * (move_dir or 1) / sd))
    return round(max(ks), 2) if ks else None


# ---------------------------------------------------------------- 판정
def judge(cands, part, d, prev, rbig, layer_kind, first=False, big=None, layer_sym=None, move_dir=0, rule="v2"):
    """후보마다 시각 · 범위 시험 → 같은 사건 묶기 → 판정."""
    tested, pre = [], []
    for c in cands:
        if c.get("excluded"):
            pre.append({"label": c["label"], "src": c["src"], "t": None if c["t"] is None else c["t"].strftime("%m-%d %H:%M"), "why": c["excluded"]})
            continue
        tt, lead = time_test(c["t"], part, d, prev, rbig, c.get("news", False), first and part == "장중",
                             big if c.get("macro") else None)
        if c.get("scope") == "oil":
            rng = "○" if layer_sym in OIL else ("△" if layer_sym in OIL_GROUP else "×")
        elif c.get("macro"):
            # 업종 · 세부 줄은 S&P(또는 위 업종)를 뺀 값 — 시장 전체 재료는 이미 빠졌다. 금리에 민감하다고 널리 알려진 묶음만 △
            rng = "○" if layer_kind in ("시장", "다른 자산") else ("△" if layer_sym in RATE_SENSITIVE else "×")
        else:
            rng = "○"
        why = None
        if (rule != "v1" and rng != "×" and c.get("macro") and c["src"] == "발표 일정" and c["event"] != "지표:연준"
                and c.get("own_k") is not None and not c.get("own_ok")):
            rng, why = "×", f"대상 발표 칸 평소 1배 안({c['own_k']:+.2f})"
        clean = tt == "○" and rng == "○" and c["official"] and not c["routine"]
        tested.append({**c, **({"why": why} if why else {}), "time": tt, "lead_min": lead, "range": rng, "clean": clean,
                       "_t": c["t"], "t": None if c["t"] is None else c["t"].strftime("%m-%d %H:%M")})
    for c in tested:  # 등급 변경은 의견 쪽이 그날 움직임과 반대면 떨어뜨림
        if c.get("opdir") and move_dir and c["opdir"] != move_dir:
            c["range"] = "×"
            c["why"] = "의견 방향 반대"
    alive = [c for c in tested if c["time"] != "×" and c["range"] != "×"]
    dropped = pre + [{"label": c["label"], "src": c["src"], "t": c["t"],
                      "why": c.get("why") or ("시각 ×" if c["time"] == "×" else "범위 ×")}
                     for c in tested if c["time"] == "×" or c["range"] == "×"]
    events = {}
    for c in alive:
        e = events.setdefault(c["event"], [])
        e.append(c)
    clean_ev = {k: v for k, v in events.items() if any(c["clean"] for c in v)}
    pick = lambda v: sorted(v, key=lambda c: (not c["clean"], not c["official"], c["t"] or "99"))[0]  # noqa: E731
    if len(clean_ev) == 1:
        verdict, main = "명확", pick(next(iter(clean_ev.values())))
    elif len(clean_ev) > 1:
        verdict, main = "쌓인 압력", None
    elif events:
        verdict = "유력"
        order = sorted(events.values(), key=lambda v: (not pick(v)["official"], pick(v)["src"] == "뉴스",
                                                       pick(v)["time"] != "○", pick(v)["t"] or "99"))
        main = pick(order[0])
    else:
        verdict, main = "못 찾음", None
    side = [pick(v) for k, v in events.items() if main is None or k != main["event"]]
    cause = main["label"] if main else (" · ".join(pick(v)["label"] for v in clean_ev.values()) if clean_ev else None)
    kind = main["kind"] if main else (" · ".join(sorted({pick(v)["kind"] for v in clean_ev.values()})) if clean_ev else None)
    slim = lambda c: {k: c[k] for k in ("src", "label", "t", "time", "range", "lead_min", "clean", "kind", "rate_k", "own_k") if k in c}  # noqa: E731
    return {"verdict": verdict, "cause": cause, "kind": kind, "main": slim(main) if main else None,
            "side": [slim(c) for c in side][:8], "dropped": dropped[:12], "n_cand": len(tested),
            "_main": main, "_tested": tested}


def spot(c, i):
    """그날 앞(전날까지 종가)의 자리 — 60일선 · 60거래일 최고 · 최저 종가로. 위에서부터 먼저 맞는 것.
    옆걸음 = 앞 20거래일 동안 60일선이 처음 값의 ±2% 안 · 고점 근처 = 60일선 위 · 최고 종가 3% 안 ·
    눌림 = 60일선 위 · 3% 넘게 아래 · 첫 하락 = 60일선 아래 10거래일 이하 ·
    이어진 하락 = 60일선 아래 15거래일 넘음 · 최저 종가 5% 안 · 나머지. 자료가 모자라면 None."""
    c = c.iloc[:i].dropna()
    if len(c) < 81:
        return None
    ma = c.rolling(60).mean()
    w = ma.iloc[-21:]
    if w.max() <= w.iloc[0] * 1.02 and w.min() >= w.iloc[0] * 0.98:
        return "옆걸음"
    last, m = c.iloc[-1], ma.iloc[-1]
    if last > m:
        return "고점 근처" if last >= c.iloc[-60:].max() * 0.97 else "눌림"
    run = 0
    while run < len(c) and c.iloc[-1 - run] <= ma.iloc[-1 - run]:
        run += 1
    if run <= 10:
        return "첫 하락"
    if run > 15 and last <= c.iloc[-60:].min() * 1.05:
        return "이어진 하락"
    return "나머지"


def slope(a, b, i):
    x, y = b.iloc[max(0, i - 60):i], a.iloc[max(0, i - 60):i]
    m = x.notna() & y.notna()
    if m.sum() < 20 or x[m].var() == 0:
        return None
    return float(np.cov(y[m], x[m])[0, 1] / x[m].var())


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("d0")
    ap.add_argument("d1", nargs="?")
    ap.add_argument("--days")
    ap.add_argument("--out", required=True)
    ap.add_argument("--news-ref", default="state/news-records")
    ap.add_argument("--prev")
    ap.add_argument("--rule", default=RULE, choices=["v1", "v2", "v3"])
    ap.add_argument("--after-for", help="뒤 값만 더 셀 지난 판정 [{day, sym}] json — 판정 줄은 다시 만들지 않는다")
    ap.add_argument("--hourly-out", help="판정한 날의 1시간 시세를 날짜별 json.gz 로 남길 폴더")
    a = ap.parse_args()
    global RULE_NOW
    RULE_NOW = a.rule
    d0 = pd.Timestamp(a.d0)
    d1 = pd.Timestamp(a.d1 or a.d0)
    only = set(a.days.split(",")) - {"-"} if a.days else None  # `-` = 판정할 날 없음(뒤 값만)

    u = json.load(open(os.path.join(ROOT, "experiments", "ref", "universe_all.json"), encoding="utf-8"))["us"]
    for r in u:
        r["ysym"] = r["sym"].replace(".", "-")
        r["etf"] = SUB_GICS.get(r.get("sub"), SECTOR.get(r["sector"]))
    syms = {r["ysym"] for r in u} | set(MKT) | set(SEC_NAME) | set(SUB) | set(OTH)
    print("일봉 받기", len(syms))
    adj, raw = daily(syms, d0, d1)
    ret = adj.pct_change(fill_method=None) * 100
    rret = raw.pct_change(fill_method=None) * 100
    dif = adj.diff()
    cal = list(adj.index)
    days = [d for d in cal if d0 <= d <= d1 and (only is None or d.strftime("%Y-%m-%d") in only)]
    # 그날 봉이 빠진 종목이 많으면(야후가 옛 표를 준 날) 그날과 그 뒤 날은 판정하지 않는다 — 줄이 거의 안 나온 채 판정한 날로 남지 않게
    stocks = [r["ysym"] for r in u if r["ysym"] in adj]
    thin = []
    for d in days:
        miss = int(adj.loc[d, stocks].isna().sum())
        if miss > len(stocks) * THIN:
            thin.append({"type": "thin", "day": d.strftime("%Y-%m-%d"), "miss": miss, "of": len(stocks)})
            print(f"::warning::[판정 기록부] {d.date()} 일봉이 빠진 종목 {miss}/{len(stocks)} — 그날부터 판정하지 않음(다음 실행이 이어서)")
            break
    if thin:
        days = [d for d in days if d.strftime("%Y-%m-%d") < thin[0]["day"]]

    # 줄(시계열) — 대상 · 위층 뺀 값 · 자기 등락
    lines = {}
    members = {}
    for r in u:
        if r["ysym"] in ret and not ret[r["ysym"]].dropna().empty:
            members.setdefault(r["etf"], []).append(r["ysym"])
    for r in u:
        s, e = r["ysym"], r["etf"]
        if s not in ret or ret[s].dropna().empty:
            continue
        peers = [m for m in members[e] if m != s]
        base = ret[peers].median(axis=1) if peers else ret[e]
        lines[s] = {"layer": "종목", "kind": "종목", "sym": r["sym"], "name": r["name"], "group": e,
                    "resid": ret[s] - base, "own": ret[s], "unit": "%"}
    for s, n in MKT.items():
        lines[s] = {"layer": "층", "kind": "시장", "sym": s, "name": n, "group": "시장", "resid": ret[s], "own": ret[s], "unit": "%"}
    for s, n in SEC_NAME.items():
        lines[s] = {"layer": "층", "kind": "업종", "sym": s, "name": n, "group": s, "resid": ret[s] - ret["^GSPC"], "own": ret[s], "unit": "%"}
    for s, (n, p) in SUB.items():
        lines[s] = {"layer": "층", "kind": "세부", "sym": s, "name": n, "group": s, "parent": p,
                    "resid": ret[s] - ret[p], "own": ret[s], "unit": "%"}
    for s, (n, how) in OTH.items():
        v = dif[s] if how == "diff" else ret[s]
        lines[s] = {"layer": "층", "kind": "다른 자산", "sym": s, "name": n, "group": "다른 자산", "resid": v, "own": v,
                    "unit": "p" if how == "diff" else "%"}

    # 1 크기 · 2 거울
    rows = []
    for d in days:
        i = cal.index(d)
        mspot = spot(adj["^GSPC"], i)  # 시장 국면 = S&P 500 에 같은 자리 기준(전날까지)
        for s, L in lines.items():
            res, own = L["resid"], L["own"]
            v = res.iloc[i]
            if pd.isna(v):
                continue
            sd = res.iloc[max(0, i - 60):i].std()
            k = abs(v) / sd if sd else 0
            sd0 = own.iloc[max(0, i - 60):i].std()
            k0 = abs(own.iloc[i]) / sd0 if sd0 else 0
            need = 2 if L["kind"] == "종목" else 1
            if k <= need:
                continue
            if L["kind"] == "종목" and k0 <= 1:
                continue
            row = {"day": d.strftime("%Y-%m-%d"), "market": "us", "rule": a.rule, "layer": L["layer"], "kind_layer": L["kind"],
                   "sym": L["sym"], "ysym": s, "name": L["name"], "group": L["group"],
                   "dir": int(np.sign(v)), "move": round(float(own.iloc[i]), 2), "resid": round(float(v), 2),
                   "k": round(float(k), 2), "k_own": round(float(k0), 2), "unit": L["unit"], "mkt_spot": mspot}
            if L["unit"] == "%" and s in adj:
                row["spot"] = spot(adj[s], i)
            if L["kind"] in ("종목", "업종", "세부") and (np.sign(v) != np.sign(own.iloc[i]) or k0 <= 1):
                row["verdict"] = "거울"  # 덜 움직여 걸린 줄 · 자기 등락이 평소 안
            # 0 기계적
            if s in rret and L["unit"] == "%":
                mech = abs(rret[s].iloc[i] - ret[s].iloc[i])
                if mech > abs(own.iloc[i]) / 2 and mech > 0.3:
                    row["verdict"] = "기계적"
                    row["mech"] = round(float(rret[s].iloc[i] - ret[s].iloc[i]), 2)
            rows.append(row)
    print("거른 줄", len(rows))

    # 3 모양
    need_h = {r["ysym"] for r in rows if "verdict" not in r}
    print("1시간 받기", len(need_h))
    h0, h1 = (days[0], days[-1]) if days else (d1, d1)  # 1시간 · 일정은 판정할 날만(뒤 값 때문에 d0 이 앞당겨져도)
    H = hourly(need_h, h0, h1) if need_h else {}
    cands_cal = macro_calendar(h0, h1) if days else []
    if days:
        rate_test(cands_cal, h0, h1)  # 참고 값만
    OWNH = own_hourly({r["ysym"] for r in rows if "verdict" not in r and r["kind_layer"] != "종목"}, h0, h1) if a.rule != "v1" and days else {}
    prefetch_tables({r["sym"] for r in rows if "verdict" not in r and r["kind_layer"] == "종목"})
    prev_rec = []
    if a.prev and os.path.exists(a.prev):
        prev_rec = [json.loads(x) for x in open(a.prev, encoding="utf-8") if x.strip()]

    for n, r in enumerate(rows):
        if "verdict" in r:
            continue
        d = pd.Timestamp(r["day"])
        i = cal.index(d)
        prev = cal[i - 1]
        s = r["ysym"]
        pc = raw[s].iloc[i - 1]
        sd_own = lines[s]["own"].iloc[max(0, i - 60):i].std()
        sh = shape(H.get(s), d, prev, pc, sd_own, int(np.sign(lines[s]["own"].iloc[i])), lines[s]["unit"])
        part = sh.get("main", "장중")
        rbig = sh.pop("_rbig", None)
        big = sh.pop("_big", None)
        first = sh.pop("_first", False)
        r["shape"] = sh
        lo, hi = prev + pd.Timedelta(hours=16), d + pd.Timedelta(hours=16)
        if r["kind_layer"] == "종목":
            c1, err = sec_candidates(r["sym"], lo, hi)
            c2 = earnings_candidates(r["sym"], lo, hi)
            c3 = broker_candidates(r["sym"], lo, hi)
            c4, nmiss = stock_news_candidates(a.news_ref, r["sym"], lo, hi)
            cands = c1 + c2 + c3
            r["articles"] = [{"t": c["t"].strftime("%m-%d %H:%M"), "title": c["label"], "issue": c["event"]} for c in c4][:8]
            r["sources"] = {"SEC": err or len(c1), "실적 일정": "못 받음" if ("실적 일정", r["sym"]) in FAILED else len(c2),
                            "등급 변경": "못 받음" if ("등급 변경", r["sym"]) in FAILED else len(c3),
                            "뉴스": "기록 없음" if nmiss else len(c4)}
        else:
            allc, nmiss = macro_candidates(a.news_ref, lo, hi, cands_cal)
            cands = [c for c in allc if c["src"] != "뉴스"]
            arts = [c for c in allc if c["src"] == "뉴스"]
            if s in OWNH:
                ser, sgn, proxy = OWNH[s]
                for c in cands:
                    k = own_bar_k(ser, sgn, c["t"], r["dir"], etf=proxy == s and not (s.endswith("=F") or s in ("BTC-USD", "DX-Y.NYB", "^VIX")))
                    c["own_k"], c["own_ok"] = k, (k is not None and k > 1)
                r["own_proxy"] = proxy
            r["articles"] = [{"t": c["t"].strftime("%m-%d %H:%M"), "title": c["label"]} for c in arts][:8]
            r["sources"] = {"발표 일정": len(cands), "뉴스": "기록 없음" if nmiss else len(arts), **MISSING}
        if rbig is None:  # 1시간 없음 → 몰린 칸을 모름 = 시각 △
            jr = judge([{**c, "t": None} for c in cands], "장중", d, prev, d, r["kind_layer"], layer_sym=s,
                       move_dir=r["dir"] if r["kind_layer"] == "종목" else 0, rule=a.rule)
            jr["note"] = "1시간 없음 — 시각 △"
        else:
            jr = judge(cands, part, d, prev, rbig, r["kind_layer"], first, big, s, r["dir"] if r["kind_layer"] == "종목" else 0, a.rule)
        r.update({"verdict": jr["verdict"], "cause": jr["cause"], "kind": jr["kind"], "part": part,
                  "main": jr["main"], "side": jr["side"], "dropped": jr["dropped"], "n_cand": jr["n_cand"]})
        if r["kind_layer"] == "종목":
            r.update(gap_fields(r, jr["_main"], jr["_tested"]))
            if r["verdict"] == "명확" and r["cause"] == "실적" and r.get("agree") == "맞음":
                r["eps"] = eps_check(r, c1)
        if jr.get("note"):
            r["note"] = jr["note"]
        if sh.get("split"):
            other = "장중" if part == "밤사이" else "밤사이"
            jo = judge(cands, other, d, prev, rbig, r["kind_layer"], first, big, s, r["dir"] if r["kind_layer"] == "종목" else 0, a.rule) if rbig is not None else None
            if jo:
                r["other_chunk"] = {"part": other, "verdict": jo["verdict"], "cause": jo["cause"]}
        print(f"{n + 1}/{len(rows)} {r['day']} {r['sym']} {r['verdict']} {r['cause'] or ''}", flush=True)

    # 영향 · 이어짐
    by_day = {}
    for r in rows:
        by_day.setdefault(r["day"], []).append(r)
    for r in rows:
        if r.get("verdict") in ("거울", "기계적"):
            continue
        d = pd.Timestamp(r["day"])
        i = cal.index(d)
        srcs = []
        for o in by_day[r["day"]]:
            if o is r or o.get("verdict") not in ("명확", "유력", "쌓인 압력"):
                continue
            same = (o["group"] == r["group"] or o["group"] == lines[r["ysym"]].get("parent")
                    or (r["kind_layer"] in ("업종", "세부") and o["kind_layer"] == "종목" and (o["group"] == r["ysym"] or SUB.get(o["group"], (None, None))[1] == r["ysym"]))
                    or (r["kind_layer"] == "종목" and o["kind_layer"] in ("업종", "세부") and o["ysym"] in (r["group"], SUB.get(r["group"], (None, None))[1])))
            if same:
                srcs.append(o)
        infl, infl_drop = [], []
        for o in srcs:
            tgt, src = lines[r["ysym"]]["own"], lines[o["ysym"]]["own"]
            b = slope(tgt, src, i)
            if b is None or src.iloc[i] == 0:
                continue
            ok = np.sign(tgt.iloc[i]) == np.sign(b * src.iloc[i])
            item = {"from": o["sym"], "cause": o["cause"], "slope": round(b, 2),
                    "size": round(float(tgt.iloc[i] / src.iloc[i] / b), 2) if b else None}
            (infl if ok else infl_drop).append(item if ok else {**item, "why": "출발점 방향이 평소 관계와 맞지 않음"})
        if infl:
            r["infl"] = infl
        if infl_drop:
            r["infl_dropped"] = infl_drop
        past = [x for x in prev_rec + rows if x.get("sym") == r["sym"] and x.get("verdict") in ("명확", "유력", "쌓인 압력")
                and cal.index(pd.Timestamp(x["day"])) in range(max(0, i - 5), i) if pd.Timestamp(x["day"]) in cal]
        if past:
            r["cont"] = [{"day": x["day"], "cause": x["cause"]} for x in past]
        if r["verdict"] == "못 찾음":
            r["nf_kind"] = "4 영향 · 이어짐만" if (infl or past) else ("3 후보 떨어짐" if r["dropped"] else "1 우리 기록에 없음")

    # 뒤 값
    after = []
    for r in rows:
        d = pd.Timestamp(r["day"])
        i = cal.index(d)
        res = lines[r["ysym"]]["resid"]
        sd = res.iloc[max(0, i - 60):i].std()
        for k in (1, 5, 10):
            if i + k < len(cal) and not res.iloc[i + 1:i + k + 1].isna().all():
                v = float(res.iloc[i + 1:i + k + 1].sum()) * r["dir"]
                after.append({"type": "after", "day": r["day"], "sym": r["sym"], "n": k, "pp": round(v, 2),
                              "x": round(v / sd, 2) if sd else None, "upto": cal[i + k].strftime("%Y-%m-%d")})

    # 지난 판정의 뒤 값 — 판정 줄은 고치지 않고 after 줄만(제4조). 셀 수 없는 대상은 pp 빈칸 + 까닭으로 닫는다
    if a.after_for:
        by_sym = {L["sym"]: L for L in lines.values()}
        for q in json.load(open(a.after_for, encoding="utf-8")):
            L = by_sym.get(q["sym"])
            d = pd.Timestamp(q["day"])
            if L is None or d not in cal:
                for k in q.get("need", (1, 5, 10)):
                    after.append({"type": "after", "day": q["day"], "sym": q["sym"], "n": k, "pp": None, "x": None,
                                  "why": "일봉 줄 없음" if L is None else "거래일 아님"})
                continue
            i = cal.index(d)
            res = L["resid"]
            sd = res.iloc[max(0, i - 60):i].std()
            for k in q.get("need", (1, 5, 10)):
                if i + k < len(cal) and not res.iloc[i + 1:i + k + 1].isna().all():
                    v = float(res.iloc[i + 1:i + k + 1].sum()) * q["dir"]
                    after.append({"type": "after", "day": q["day"], "sym": q["sym"], "n": k, "pp": round(v, 2),
                                  "x": round(v / sd, 2) if sd else None, "upto": cal[i + k].strftime("%Y-%m-%d")})

    if a.hourly_out:
        os.makedirs(a.hourly_out, exist_ok=True)
        for d in days:
            i = cal.index(d)
            lo, hi = cal[i - 1] + pd.Timedelta(hours=16), d + pd.Timedelta(hours=16)
            keep = {}
            for s in sorted({r["ysym"] for r in rows if r["day"] == d.strftime("%Y-%m-%d")} & set(H)):
                w = H[s][(H[s].index >= lo) & (H[s].index < hi)]
                keep[s] = [[t.strftime("%m-%d %H:%M"), round(float(o), 4), round(float(c), 4)] for t, o, c in zip(w.index, w["Open"], w["Close"])]
            with gzip.open(os.path.join(a.hourly_out, d.strftime("%Y-%m-%d") + ".json.gz"), "wt", encoding="utf-8") as f:
                json.dump({"day": d.strftime("%Y-%m-%d"), "tz": "동부", "cols": ["t", "open", "close"], "bars": keep}, f, ensure_ascii=False)

    with open(a.out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps({"type": "verdict", **r}, ensure_ascii=False, default=str) + "\n")
        for x in after + thin:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    c = pd.Series([r["verdict"] for r in rows], dtype=object).value_counts()
    print(c.to_string())
    print("저장", a.out, len(rows), "줄 + 뒤 값", len(after))


if __name__ == "__main__":
    main()
