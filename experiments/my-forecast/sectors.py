"""업종 전망을 무엇으로 재나 — 업종 표와 묶음 평균 (AI 0 · 수집 0).

업종 ETF 가 있으면 그 ETF 종가로, 없으면 우리 사업 묶음(universe_kr.BIZ — 업계 카드와 같은 구성)의 같은 비중 평균으로 잰다.
대상 코드 = ETF 코드(XLK · 091160) 또는 묶음 `g-…`. 한 번 쓴 코드는 다른 업종에 다시 쓰지 않는다.
묶음은 종목이 3개 이상일 때만(한두 종목 평균은 업종이 아니라 그 종목).
"""
import json
import os
import sys

import pandas as pd

EXP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_MEMBERS = 3
ETF = {
    "us": {"XLK": "기술", "XLF": "금융", "XLE": "에너지", "XLV": "헬스케어", "XLI": "산업재", "XLY": "경기 소비재", "XLP": "필수 소비재",
           "XLU": "유틸리티", "XLB": "소재", "XLRE": "부동산", "XLC": "커뮤니케이션", "SMH": "반도체"},
    "kr": {"091160": "반도체", "091170": "은행", "091180": "자동차", "117460": "에너지화학", "305720": "2차전지"},
}
GROUP = {   # 묶음 코드 → universe_kr.BIZ 이름 (한국만 — ETF 로 재는 업종은 넣지 않는다)
    "g-bio": "바이오", "g-construction": "건설", "g-cosmetics": "화장품", "g-insurance": "보험", "g-powergen": "원전 · 발전설비",
    "g-game": "게임", "g-cable": "전선", "g-food": "가공식품", "g-securities": "증권", "g-ship": "조선", "g-power-equip": "전력기기",
    "g-robot": "로봇", "g-entertainment": "엔터", "g-capacitor": "콘덴서", "g-airline": "항공", "g-department": "백화점", "g-pcb": "인쇄회로기판",
    "g-petrochem": "석유화학", "g-telecom-equip": "통신장비", "g-medical": "의료기기", "g-platform": "플랫폼", "g-defense": "방산",
    "g-telecom": "통신", "g-steel": "철강", "g-utility": "전력",
}


def sector_table(market, codes):
    """그 시장의 업종 {코드: {name, mem(묶음만 — 종목 코드들)}} — codes = 종목 목록에 있는 코드(없는 종목은 구성에서 뺀다)."""
    out = {c: {"name": n} for c, n in ETF[market].items()}
    if market != "kr":
        return out
    sys.path.append(os.path.join(EXP, "kr-stocks"))
    import universe_kr as K
    with open(os.path.join(EXP, "ref", "kr_industry_fix.json"), encoding="utf-8") as f:
        of = {**K.BIZ_OF, **{c: x["group"] for c, x in json.load(f)["card"].items()}}
    for g, name in GROUP.items():
        mem = sorted(c for c, n in of.items() if n == name and c in codes)
        if len(mem) >= MIN_MEMBERS:
            out[g] = {"name": name, "mem": mem}
    return out


def average(lines):
    """종목마다의 [(날짜, 종가)] → 묶음의 [(날짜, 값)] — 날마다 종목 등락률의 단순 평균을 이어 붙인 값(첫날 100).
    상장 전인 종목은 그날 평균에서 빠지고, 종가가 없는 날(거래 정지)은 0% 로 둔다. 상장된 종목의 절반도 종가가 없는 날은 싣지 않는다."""
    lines = [x for x in lines if len(x)]
    if not lines:
        return []
    raw = pd.DataFrame({k: pd.Series(dict(x), dtype=float) for k, x in enumerate(lines)}).sort_index()
    full = raw.ffill()
    full = full[raw.notna().sum(axis=1) * 2 >= full.notna().sum(axis=1)]
    level = (1 + full.pct_change(fill_method=None).mean(axis=1).fillna(0)).cumprod() * 100
    return list(zip(level.index, level.tolist()))
