"""증권사 종목 리포트 첫 장에서 숫자 사실 뽑기 (AI 0) — 리포트 표(①)의 칸.

    python experiments/broker-reports/extract_facts.py BROKER PDF [PDF ...]     # 시험: 뽑은 칸을 JSON 으로 찍음

뽑는 칸 (못 읽은 칸은 None — 줄을 버리지 않고 `missing` 에 칸 이름을 남긴다)
  stock_code · stock_name       종목
  rating · rating_action        증권사가 적은 의견 그대로(BUY · Outperform …) · 유지/상향/하향(적혀 있을 때)
  target · target_dir           목표주가(원) · 상향/하향(적혀 있을 때)
  target_prev                   이전 목표주가(본문에 "기존 A원에서 B원" 이 있을 때만 — 없으면 같은 증권사 이전 리포트로 계산)
  price · price_date            리포트가 적은 현재가 · 그 날짜(MM/DD)
  est                           {연도: {sales, op, net, eps}} — sales · op · net 은 억원으로 맞춤, eps 는 원
  valuation                     목표가 계산법 문장 속 배수(예 "Target PER 15배") — 숫자 · 방식만

증권사별 틀: kiwoom(기업분석 CR) · hmsec(기업 노트 · 기업 리포트). 미래에셋증권 PDF 는 글자가 선으로 그려져(글꼴 0개) 글자를 뽑을 수 없다 — 이 모듈로는 못 읽음.
리포트 문장은 돌려주지 않는다(숫자 · 짧은 표시만).
"""
from __future__ import annotations

import io
import json
import re
import sys

import pypdf

UNIT = {"억원": 1.0, "십억원": 10.0, "백만원": 0.01, "조원": 10000.0}
NUM = r"-?[\d,]+(?:\.\d+)?"


def page_text(pdf: bytes | str, pages: int = 2) -> str:
    r = pypdf.PdfReader(io.BytesIO(pdf) if isinstance(pdf, bytes) else pdf)
    return "\n".join((r.pages[i].extract_text() or "") for i in range(min(pages, len(r.pages))))


def _num(s: str | None) -> float | None:
    if s is None:
        return None
    s = s.replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return None  # 적전 · 흑전 · N/A


def _won(s: str | None) -> int | None:
    v = _num(s)
    return int(v) if v is not None else None


def _stock(t: str) -> tuple[str | None, str | None]:
    m = re.search(r"([가-힣A-Za-z0-9&.\- ]{1,30}?)\s*\(\s*([0-9][0-9A-Z]{5})\s*\)", t)
    return (m.group(1).strip(), m.group(2)) if m else (None, None)


def _target_prev(t: str) -> int | None:
    m = re.search(r"기존\s*(" + NUM + r")\s*원\s*에서\s*(" + NUM + r")\s*원", t)        # 기존 580,000원에서 480,000원
    if not m:
        m = re.search(r"목표주가\s*" + NUM + r"\s*원\s*\(\s*기존\s*(" + NUM + r")\s*원", t)  # 목표주가 10,400원(기존 11,900원)
    return _won(m.group(1)) if m else None


def _valuation(t: str) -> str | None:
    # PDF 글자 사이가 벌어지는 일이 있다("T arget Multiple") — 빈칸을 지우고 찾는다
    m = re.search(r"(Target(?:P/?E|PER|P/?B|PBR|Multiple|EV/EBITDA)|목표(?:PER|PBR|배수))(?:를|은|는)?(\d+(?:\.\d+)?)배",
                  re.sub(r"[ \t]+", "", t), re.I)
    return f"{m.group(1)} {m.group(2)}배" if m else None


_ROW_KEYS = {"매출액": "sales", "영업이익": "op", "순이익": "net", "EPS": "eps"}


def _est_by_rows(t: str) -> dict:
    """키움 꼴: (억원, IFRS) 2024 2025 2026F 2027F / 매출액 a b c d / …"""
    m = re.search(r"\(\s*(억|십억|백만)\s*원[^)]*\)\s*((?:20\d\d[A-Z]?\s*){2,6})", t)   # "(십억 원)" 처럼 빈칸이 끼기도
    if not m:
        return {}
    mul = UNIT[m.group(1) + "원"]
    years = re.findall(r"20\d\d[A-Z]?", m.group(2))
    body = t[m.end(): m.end() + 1500]
    est: dict = {y: {} for y in years}
    for line in body.splitlines():
        line = line.strip()
        for label, key in _ROW_KEYS.items():
            if line.startswith(label) and not any(key in est[y] for y in years):
                vals = re.findall(r"(" + NUM + r"|적전|흑전|적지|N/A|-)(?=\s|$)", line[len(label):].replace("(원)", ""))
                vals = vals[-len(years):]
                if len(vals) == len(years):
                    for y, v in zip(years, vals):
                        x = _num(v)
                        est[y][key] = (x if key == "eps" else (round(x * mul, 1) if x is not None else None))
    return {y: v for y, v in est.items() if v}


def _est_by_cols(t: str) -> dict:
    """현대차 꼴: 구분 매출액 영업이익 순이익 EBITDA EPS … / (십억원) … / 2026F a b c d e …"""
    m = re.search(r"구분((?:\s+[A-Za-z가-힣/]+){3,14})\s*\n\s*\((억원|십억원|백만원)\)", t)
    if not m:
        return {}
    cols = m.group(1).split()
    mul = UNIT[m.group(2)]
    est: dict = {}
    for line in t[m.end(): m.end() + 1200].splitlines():
        mm = re.match(r"\s*(20\d\d[A-Z]?)\s+(.*)", line)
        if not mm:
            continue
        vals = re.findall(NUM + r"|적전|흑전|N/A", mm.group(2))
        if len(vals) < len(cols):
            continue
        row = {}
        for c, v in zip(cols, vals):
            key = _ROW_KEYS.get(c)
            if key:
                x = _num(v)
                row[key] = x if key == "eps" else (round(x * mul, 1) if x is not None else None)
        est[mm.group(1)] = row
    return est


def parse_kiwoom(t: str) -> dict:
    out: dict = {}
    m = re.search(r"\b(BUY|Outperform|Marketperform|Underperform|HOLD|SELL|Not Rated|Trading Buy)\b\s*(?:\(([A-Za-z ]+)\))?", t, re.I)
    out["rating"], out["rating_action"] = (m.group(1), (m.group(2) or "").strip() or None) if m else (None, None)
    m = re.search(r"목표주가\s*:\s*(" + NUM + r")\s*원\s*(?:\((상향|하향|유지)\))?", t)
    out["target"], out["target_dir"] = (_won(m.group(1)), m.group(2)) if m else (None, None)
    m = re.search(r"주가\s*\((\d{1,2}/\d{1,2})\)\s*:\s*(" + NUM + r")\s*원", t)
    out["price_date"], out["price"] = (m.group(1), _won(m.group(2))) if m else (None, None)
    out["est"] = _est_by_rows(t)
    return out


def parse_hmsec(t: str) -> dict:
    out: dict = {}
    m = re.search(r"\b(BUY|HOLD|SELL|Not Rated|Trading Buy|Outperform|Marketperform)\s+TP\s+(" + NUM + r")\s*원", t, re.I)
    out["rating"], out["target"] = (m.group(1), _won(m.group(2))) if m else (None, None)
    out["rating_action"] = None
    m = re.search(r"목표주가[^.\n]{0,40}?(상향|하향|유지)", t)
    out["target_dir"] = m.group(1) if m else None
    m = re.search(r"현재주가\s*\((\d{1,2}/\d{1,2})\)", t)
    out["price_date"], out["price"] = (m.group(1), None) if m else (None, None)
    if m:  # 칸 이름들이 먼저 줄지어 나오고 값이 같은 순서로 뒤따른다 — 첫 "숫자원" 줄이 현재주가
        mm = re.search(r"^\s*(" + NUM + r")\s*원\s*$", t[m.end():], re.M)
        out["price"] = _won(mm.group(1)) if mm else None
    out["est"] = _est_by_cols(t)
    return out


def parse_kiwoom_ai(t: str) -> dict:
    """키움증권 AI 리포트(미국 종목 실적 리뷰) — 증권사 자신의 의견 · 목표가가 없다. 첫 장 숫자는 시장 컨센서스(자료: Refinitiv).
    그래서 rating · target 은 비우고 consensus_* 칸에 따로 담는다 — 사람이 쓴 리포트의 의견과 섞어 세지 않는다."""
    out: dict = {"rating": None, "rating_action": None, "target": None, "target_dir": None}
    m = re.search(r"현재주가\s*\(\s*['‘’]?(\d\d)\.(\d{1,2})\.(\d{1,2})\s*\)\s*:\s*\$?\s*(" + NUM + ")", t)
    out["price_date"], out["price"] = (f"{int(m.group(2))}/{int(m.group(3))}", _num(m.group(4))) if m else (None, None)   # '26.12.7 → 12/7
    out["price_currency"] = "USD"
    m = re.search(r"목표주가\s*컨센서스\s*:\s*\$?\s*(" + NUM + ")", t)
    out["consensus_target"] = _num(m.group(1)) if m else None
    head = t[:400]
    out["consensus_rating"] = {k: int(v) for k, v in re.findall(r"(매수|보유|매도)\s*(\d{1,3})\s*%", head)} or None
    m = re.search(r"자료\s*:\s*([A-Za-z]+)\s*컨센서스", t)
    out["est_source"] = f"{m.group(1)} 컨센서스" if m else "컨센서스(출처 못 읽음)"
    # (백만 $) FY24 FY25 FY26E FY27E — 외화는 바꾸지 않고 단위를 같이 남긴다
    m = re.search(r"\(\s*(백만|십억)\s*([$A-Z]{1,3})\s*\)\s*((?:FY\s*\d\d[A-Z]?\s*){2,6})", t)
    est: dict = {}
    if m:
        out["est_unit"] = f"{m.group(1)} {m.group(2)}"
        years = [re.sub(r"\s", "", y) for y in re.findall(r"FY\s*\d\d[A-Z]?", m.group(3))]
        for line in t[m.end(): m.end() + 800].splitlines():
            line = line.strip()
            for label, key in _ROW_KEYS.items():
                if line.startswith(label + " ") or line == label:
                    vals = re.findall(NUM + r"|-(?=\s|$)", line[len(label):])[-len(years):]
                    if len(vals) == len(years):
                        for y, v in zip(years, vals):
                            est.setdefault(y, {}).setdefault(key, _num(v))
    out["est"] = est
    return out


PARSERS = {"kiwoom": parse_kiwoom, "hmsec": parse_hmsec, "kiwoom_ai": parse_kiwoom_ai}
AI_MARK = re.compile(r"당사\s*AI\s*서비스를\s*사용하여\s*생성")


def extract(broker: str, pdf: bytes | str | None, text: str | None = None) -> dict:
    """text = PDF 에서 글자가 안 나와 다른 길(pdf_read)로 읽은 글자 — 주면 PDF 대신 이것에서 뽑는다."""
    t = text if text is not None else page_text(pdf)
    if len(re.sub(r"\s", "", t)) < 200:
        return {"text_ok": False, "missing": ["text"]}
    ai = bool(AI_MARK.search(t))
    if broker == "kiwoom" and ai:
        broker = "kiwoom_ai"
    parser = PARSERS.get(broker)
    out = parser(t) if parser else {"rating": None, "rating_action": None, "target": None, "target_dir": None, "price": None, "price_date": None, "est": {}}
    if not parser:
        out["parser"] = "없음"   # 이 증권사 숫자 틀이 아직 없다 — 종목 · 이전 목표가 · 계산법만 공통으로 찾는다
    out["ai"] = ai
    out["stock_name"], out["stock_code"] = _stock(t)
    m = re.search(r"([가-힣A-Za-z0-9&.\-() ]{1,40}?)\s*\(\s*([A-Z][A-Z0-9.\-]{0,9})\.US\s*\)", t)
    if m and not out["stock_code"]:
        out["stock_name"], out["stock_code"] = re.sub(r"^\[[^\]]*\]\s*", "", m.group(1)).strip(), m.group(2)
    out["target_prev"] = _target_prev(t)
    if not out.get("target_dir") and out["target_prev"] and out.get("target"):
        out["target_dir"] = "상향" if out["target"] > out["target_prev"] else "하향" if out["target"] < out["target_prev"] else "유지"
    out["valuation"] = _valuation(t)
    out["text_ok"] = True
    need = ("consensus_target", "price", "est", "stock_code") if broker == "kiwoom_ai" else ("rating", "target", "price", "est", "stock_code")
    out["missing"] = [k for k in need if not out.get(k)]
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    b = sys.argv[1]
    for p in sys.argv[2:]:
        print(p)
        print(json.dumps(extract(b, p), ensure_ascii=False, indent=1))
