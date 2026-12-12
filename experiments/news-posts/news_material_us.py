"""Newfact 기사 재료 · 미국판 — SEC EDGAR 공시로 기사에 우리 데이터를 붙인다(뼈대 = 공시, 한국판 news_material.py 와 같은 꼴).

① 재료 묶음 문단 — 보상(8-K 5.02 (e) 목표 금액 + Form 4 받은 주식 수 · 1주 값 · 기준일 종가로 친 값)
                    매도(Form 4 공개 시장 매도 S · 미리 정한 매도 계획 10b5-1 여부)
② Timeline 줄 — 사건 날 앞 14일 ~ 기준일의 8-K(항목) · NT 10-Q · 10-Q · S-3 · 424B · Form 4(받음 · 매도만)
③ 같은 일 판정 열쇠 — (종목, 재료 종류)

받기 = 기사 한 편에 회사 공시 목록 1번 + 창 안 Form 4 · 8-K 원문 몇 건(초당 10번 한도 → 0.15초 쉼). AI 0 · 키 없음(User-Agent 만).
시험판(12-12 미국 기사 시험) — 발행 코드에 아직 연결하지 않았다. 8-K · NT 10-Q 의 서술 문단은 영어라 문장으로 옮기지 않고 항목 이름만 쓴다.
"""
import datetime
import html as H
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import design_kit as dk  # noqa: E402

UA = {"User-Agent": "Newfact research bot", "Accept-Encoding": "gzip, deflate"}
TL_BACK = 14
ITEM_KO = {"1.01": "중요 계약 체결", "1.02": "중요 계약 종료", "1.05": "사이버 보안 사고", "2.01": "인수 · 매각 완료", "2.02": "실적 발표",
           "2.05": "구조 조정 비용", "2.06": "자산 손상", "3.01": "상장 기준 미달 통지", "4.02": "이전 재무제표 신뢰 불가",
           "5.02": "임원 · 이사 변동 또는 보수", "5.03": "정관 변경", "5.07": "주주총회 결과", "7.01": "공정 공시", "8.01": "기타 중요 사항"}
SKIP_ITEMS = {"9.01"}   # 첨부 목록 — 무슨 일인지 말하지 않는다
FORM_KO = {"10-Q": "분기 보고서 제출", "10-K": "연차 보고서 제출", "NT 10-Q": "분기 보고서 기한 연장 신청", "NT 10-K": "연차 보고서 기한 연장 신청",
           "S-3": "증권 발행 등록(S-3)", "424B5": "증권 발행 설명서(424B)", "424B2": "증권 발행 설명서(424B)", "424B3": "증권 발행 설명서(424B)"}

_cache = {}


def _get(url):
    import requests
    if url not in _cache:
        r = requests.get(url, headers=UA, timeout=30)
        r.raise_for_status()
        _cache[url] = r
        time.sleep(0.15)
    return _cache[url]


def cik(ticker):
    m = {v["ticker"]: v["cik_str"] for v in _get("https://www.sec.gov/files/company_tickers.json").json().values()}
    return m.get(ticker.upper())


def filings(c, since):
    r = _get(f"https://data.sec.gov/submissions/CIK{int(c):010d}.json").json()["filings"]["recent"]
    out = []
    for i, d in enumerate(r["filingDate"]):
        if d < since:
            break
        out.append({"d": d, "rd": (r.get("reportDate") or [""] * (i + 1))[i] or d, "form": r["form"][i], "items": [x for x in (r.get("items") or [""] * (i + 1))[i].split(",") if x],
                    "acc": r["accessionNumber"][i], "doc": r["primaryDocument"][i].split("/")[-1],
                    "url": f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{r['accessionNumber'][i].replace('-', '')}/{r['primaryDocument'][i].split('/')[-1]}"})
    return out[::-1]   # 오래된 것부터


def text_of(row):
    t = _get(row["url"]).text
    t = re.sub(r"(?s)<(script|style|ix:header).*?</\1>", "", t)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", t)))


def form4(row):
    """→ {"who", "title", "tx": [{d, code, n, px, ad}], "plan": 10b5-1 표시}. code A = 받음 · S = 공개 시장 매도 · F = 세금으로 뗀 주식 · G = 증여."""
    x = _get(row["url"]).text
    g = lambda k, s: (re.search(rf"(?s)<{k}>\s*(?:<value>)?(.*?)<", s) or [None, ""])[1].strip()   # noqa: E731
    tx = []
    for t in re.findall(r"(?s)<nonDerivativeTransaction>.*?</nonDerivativeTransaction>", x):
        tx.append({"d": g("transactionDate", t), "code": g("transactionCode", t), "n": float(g("transactionShares", t) or 0),
                   "px": float(g("transactionPricePerShare", t) or 0), "ad": g("transactionAcquiredDisposedCode", t)})
    return {"who": g("rptOwnerName", x), "title": g("officerTitle", x), "tx": tx, "plan": g("aff10b5One", x) in ("1", "true")}


def usd(v):
    """달러 → `8,000만 달러` · `1억 8,900만 달러` · `25만 달러` · `131.52달러`(1만 미만은 소수 둘째 자리)."""
    if v < 10 ** 4:
        return f"{v:,.2f}달러"
    v = int(round(v / 10 ** 4))
    eok, man = divmod(v, 10 ** 4)
    return (f"{eok:,}억 {man:,}만 달러" if man else f"{eok:,}억 달러") if eok else f"{man:,}만 달러"


def shares(v):
    v = int(round(v))
    man, rest = divmod(v, 10 ** 4)
    return (f"{man:,}만 {rest:,}주" if rest else f"{man:,}만 주") if man else f"{rest:,}주"


def material(ticker, ev, basis, closes, names=None):
    """→ {"market": "us", "kind", "grants", "target", "sales", "timeline"} 또는 None. closes = {날짜: 종가}(1주 값 견주기). names = Form 4 이름 → 한글 이름."""
    names = names or {}
    c = cik(ticker)
    if not c:
        return None
    since = (datetime.date.fromisoformat(ev) - datetime.timedelta(days=TL_BACK)).isoformat()
    rows = [r for r in filings(c, since) if r["d"] <= max(basis, ev)]
    out = {"market": "us", "kind": None, "grants": [], "target": None, "sales": [], "timeline": []}
    days = {}
    f4 = []
    for r in rows:
        if r["form"] == "4":
            f = form4(r)
            f["d"] = r["d"]
            f4.append(f)
            nm = names.get(f["who"], f["who"])
            got = [t for t in f["tx"] if t["code"] == "A" and t["px"] == 0]
            sold = [t for t in f["tx"] if t["code"] == "S"]
            if got:
                days.setdefault(r["d"], []).append((f"{nm} 주식 {shares(sum(t['n'] for t in got))} 받음 신고", "Form 4", None))
            if sold:
                n = sum(t["n"] for t in sold)
                days.setdefault(r["d"], []).append((f"{nm} {shares(n)} 매도 신고" + (" (미리 정한 매도 계획)" if f["plan"] else ""), "Form 4", None))
        elif r["form"] == "8-K":
            its = [i for i in r["items"] if i not in SKIP_ITEMS]
            if its:
                names_ = [ITEM_KO.get(i, f"항목 {i}") for i in its]
                if "5.02" in its:   # 5.02 = 사임 · 선임 · 복귀 · 보수가 한 항목 — 원문 낱말로 가른다(같은 이름 셋이 나란히 서던 것)
                    t = text_of(r)
                    sub = ["임원 보수 변경"] if "Compensatory" in t and "Compensation Committee" in t and re.search(r"\(e\)", t) else [w for k, w in (("resign", "임원 사임"), ("reinstat", "임원 복귀"), ("appoint", "임원 선임"), ("Compensation Committee", "임원 보수 변경")) if k in t]
                    names_[its.index("5.02")] = " · ".join(dict.fromkeys(sub)) or ITEM_KO["5.02"]
                days.setdefault(r["d"], []).append((" · ".join(names_), "8-K", None))
            if "5.02" in its and r["d"] <= basis:
                t = text_of(r)
                if "Compensatory" in t and re.search(r"\(e\)", t):
                    amts = [int(a.replace(",", "")) for a in re.findall(r"\$(\d{1,3}(?:,\d{3}){2,})", t)]
                    out["kind"], out["target"] = "보상", sum(amts) if amts else None
                    out["ev"] = r["rd"]   # 미국 사건 날 = 보수 8-K 에 적힌 날(뼈대 = 공시) — 기사 글의 `n일` 은 배경 날짜를 잡기 쉽다
                    out["named"] = t   # 보상 받은 사람 = 이 8-K 에 성이 나온 사람만(같은 날 정기 보상을 받은 다른 임원이 섞이던 것)
                    m = re.search(r"cash stipend of \$([\d,]+)", t)
                    out["cash"] = int(m.group(1).replace(",", "")) if m else None
        elif r["form"] in FORM_KO:
            days.setdefault(r["d"], []).append((FORM_KO[r["form"]], r["form"], None))
    ev = out.get("ev") or ev
    for f in f4:
        if not ev <= f["d"] <= basis:
            continue
        for t in f["tx"]:
            if t["code"] == "A" and t["px"] == 0 and (not out.get("named") or f["who"].split()[0].title() in out["named"]):
                out["grants"].append((names.get(f["who"], f["who"]), t["n"], t["d"]))
            if t["code"] == "S":
                out["sales"].append((names.get(f["who"], f["who"]), t["n"], t["px"], t["d"], f["plan"]))
    if out["grants"] and not out["kind"]:
        out["kind"] = "보상"
    out["timeline"] = [(f"{d[5:7]}.{d[8:10]}", days[d]) for d in sorted(days, reverse=True)]
    out["closes"] = closes
    return out


def paragraphs(m):
    """재료 묶음 문단 → [(소제목, 본문)]. 소제목 규칙(한국판과 같음): 받쳐 줄 문장이 있는 문단만 소제목, 사실 하나뿐이면 다른 문단의 한 문장."""
    if not m or m.get("kind") != "보상" or not m.get("grants"):
        return []
    out = []
    g = m["grants"]
    tot = sum(n for _, n, _ in g)
    who = {}
    for nm, n, _ in g:
        who[nm] = who.get(nm, 0) + n
    same = {}
    for nm, n in who.items():
        same.setdefault(round(n), []).append(nm)
    parts = [(" · ".join(v) + (f" {len(v)}명은 {shares(k)}씩" if len(v) > 1 else f" {shares(k)}")) for k, v in sorted(same.items(), key=lambda x: -x[0])]
    gd = g[0][2]
    s = [f"{int(gd[5:7])}월 {int(gd[8:10])}일 자 Form 4 신고로 보면 " + ", ".join(parts[:-1] + [dk.josa(parts[-1], '을')]).replace("씩을", "씩") + " 받았습니다."]
    if m.get("target"):
        per = m["target"] / tot
        s.append(f"8-K 에 적힌 목표 금액 {dk.josa(usd(m['target']), '을')} 받은 주식 수로 나누면 1주 {usd(per)}입니다.")
        px = (m.get("closes") or {}).get(gd)
        if px:
            s.append(f"{int(gd[8:10])}일 종가 {usd(px)}로 치면 =={usd(tot * px)}어치==입니다.")
    out.append((f"임원 {len(who)}명이 받은 주식은 모두 {shares(tot)}입니다.", " ".join(s)))
    if m.get("sales"):
        by = {}
        for nm, n, px, d, plan in m["sales"]:
            a = by.setdefault((nm, d, plan), [0, 0.0])
            a[0] += n
            a[1] += n * px
        sent = []
        rows = sorted(by.items(), key=lambda x: x[0][1])
        for (nm, d, plan), (n, v) in rows:
            sent.append(f"{dk.josa(nm, '은')} {int(d[8:10])}일 {shares(n)}를 평균 {usd(v / n)}에 팔았습니다.")
        if rows and all(k[2] for k, _ in rows):
            sent.append((("두 매도 모두 " if len(rows) == 2 else "모두 " if len(rows) > 2 else "")) + "==미리 정해 둔 매도 계획==에 따른 것이라고 신고했습니다.")
        out[-1] = (out[-1][0], out[-1][1] + " " + " ".join(sent))   # 매도 사실이 하나뿐이면 소제목 없이 보상 문단 안 문장으로
    return out
