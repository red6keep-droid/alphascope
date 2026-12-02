"""종목을 대업종 넷 · 부대(중업종)에 담은 편성표 초안을 만든다.

    python experiments/war-map/units.py          # 표를 찍고 data/store/war-map/units.json 에 저장(깃 밖)

담는 순서: ① 손으로 짚은 종목 ② 업계 묶음(us/kr_industry_fix.json 의 group) ③ 세부 업종 말 ④ 큰 업종.
주인공 = 부대 안에서 시가총액이 가장 큰 종목(주식 수 × 마지막 종가, 주식 수는 한 번 받아 깃 밖에 둔다).
"""
import io
import json
import os
import pickle
import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
STORE = os.path.join(ROOT, "data", "store", "character")
OUT = os.path.join(ROOT, "data", "store", "war-map")

SIDES = {
    "싸우는 쪽": ["돌격부대", "주력군"],
    "무기를 대는 쪽": ["군수 공장", "연구소", "공병대", "연료 보급"],
    "받치는 쪽": ["수송대", "통신 · 정찰대", "의무대"],
    "후방": ["군자금", "보급부대", "후방 도시", "원자재 광산"],
}

# ① 손으로 짚은 종목 — 새 산업을 들고 이미 실전에 나간 종목
HAND = {
    "us": {"TSLA": "돌격부대", "PLTR": "돌격부대", "COIN": "돌격부대", "APP": "돌격부대", "BE": "돌격부대",
           "UBER": "돌격부대", "FSLR": "돌격부대", "AXON": "돌격부대"},
    "kr": {"373220": "돌격부대", "006400": "돌격부대"},   # 2차전지인데 세부 업종이 `전기 제품`
}

# ② 업계 묶음 → 부대
GROUP = {
    "us": {
        "주력군": ["cloud", "ad", "software", "sw_invest", "electronics", "online", "itsvc", "payroll"],
        "군수 공장": ["semi", "hardware", "components", "netgear", "defense", "aero"],
        "공병대": ["elec_equip", "machine", "capgoods", "bldg", "aggregates", "homebuild"],
        "연료 보급": ["oil", "oilsvc", "refine", "midstream", "natgas"],
        "수송대": ["freight", "rail", "truck", "airline"],
        "통신 · 정찰대": ["telecom"],
        "의무대": ["pharma", "medtech", "managed", "hospital", "drugstore"],
        "군자금": ["bank", "broker", "pc_ins", "payments"],
        "보급부대": ["staples", "grocery", "mart", "tobacco", "alcohol", "power", "gasutil"],
        "후방 도시": ["travel", "food", "apparel", "media", "live", "home", "auto", "autoparts", "usedcar",
                  "hobby", "furniture", "apartment"],
        "원자재 광산": ["chem", "paper", "steel", "copper", "gold", "grain"],
    },
    "kr": {
        "돌격부대": ["2차전지", "로봇"],
        "주력군": ["플랫폼"],
        "군수 공장": ["반도체", "콘덴서", "인쇄회로기판", "통신장비", "방산"],
        "연구소": ["바이오"],
        "공병대": ["전력기기", "전선", "원전 · 발전설비", "건설", "조선"],
        "연료 보급": ["정유"],
        "수송대": ["해운", "항공"],
        "통신 · 정찰대": ["통신"],
        "의무대": ["의료기기"],
        "군자금": ["은행", "증권", "보험"],
        "보급부대": ["가공식품", "라면", "편의점", "대형마트", "전력"],
        "후방 도시": ["화장품", "엔터", "게임", "백화점", "면세점", "가전", "자동차"],
        "원자재 광산": ["석유화학", "철강"],
    },
}

# ③ 세부 업종 말(위에서부터 먼저 맞는 것)
SUB = [
    ("2차전지", "돌격부대"), ("연료전지", "돌격부대"), ("인공위성", "돌격부대"), ("우주항공", "돌격부대"),
    ("의료 AI", "돌격부대"), ("로봇", "돌격부대"),
    ("방위산업", "군수 공장"), ("탄약", "군수 공장"), ("반도체", "군수 공장"), ("전자 부품", "군수 공장"),
    ("전자부품", "군수 공장"), ("전자 장비", "군수 공장"), ("전자 생산 장비", "군수 공장"), ("디스플레이", "군수 공장"),
    ("카메라모듈", "군수 공장"), ("OLED", "군수 공장"), ("통신장비", "군수 공장"), ("통신 장비", "군수 공장"),
    ("컴퓨터 통신", "군수 공장"), ("광통신", "군수 공장"), ("보안 카메라", "군수 공장"), ("검사 장비", "군수 공장"),
    ("바이오", "연구소"), ("줄기세포", "연구소"), ("라이프 사이언스", "연구소"),
    ("제약", "의무대"), ("의료", "의무대"),
    ("결제", "군자금"), ("은행", "군자금"), ("증권", "군자금"), ("보험", "군자금"), ("금융", "군자금"),
    ("자산운용", "군자금"), ("다섹터 지주", "군자금"), ("인프라 펀드", "군자금"),
    ("IT 서비스", "주력군"), ("IT 컨설팅", "주력군"), ("소프트웨어", "주력군"),
    ("통신 타워", "통신 · 정찰대"), ("대형 통신", "통신 · 정찰대"), ("무선 통신", "통신 · 정찰대"),
    ("항공사", "수송대"), ("항공 화물", "수송대"), ("해운", "수송대"), ("택배", "수송대"), ("물류", "수송대"),
    ("정유", "연료 보급"), ("석유", "연료 보급"), ("가스", "연료 보급"), ("대체 전력", "연료 보급"),
    ("태양광", "연료 보급"), ("종합상사", "연료 보급"),
    ("전기 유틸리티", "보급부대"), ("수도", "보급부대"), ("환경", "보급부대"), ("식품", "보급부대"),
    ("담배", "보급부대"), ("제과", "보급부대"), ("급식", "보급부대"),
    ("전기 제품", "공병대"), ("산업 기계", "공병대"), ("건설", "공병대"), ("엔지니어링", "공병대"),
    ("조선", "공병대"), ("금속 가공", "공병대"), ("전선", "공병대"), ("발전", "공병대"), ("원전", "공병대"),
    ("풍력", "공병대"), ("건자재", "공병대"), ("모터", "공병대"), ("선박", "공병대"), ("1차전지", "공병대"),
    ("ESS", "공병대"),
    ("화학", "원자재 광산"), ("철강", "원자재 광산"), ("금속", "원자재 광산"), ("용기", "원자재 광산"),
    ("포장", "원자재 광산"), ("도료", "원자재 광산"), ("목재", "원자재 광산"), ("소재", "원자재 광산"),
]
# ④ 큰 업종
SECTOR = {"기술": "군수 공장", "금융": "군자금", "헬스케어": "의무대", "산업재": "공병대", "소재": "원자재 광산",
          "에너지": "연료 보급", "유틸리티": "보급부대", "필수 소비재": "보급부대", "경기 소비재": "후방 도시",
          "커뮤니케이션": "후방 도시", "부동산": "후방 도시"}


def shares(mkt, syms):
    path = os.path.join(STORE, f"shares_{mkt}.json")
    if os.path.exists(path):
        return json.load(open(path))
    import yfinance as yf

    def one(s):
        try:
            return s, float(yf.Ticker(s).fast_info["shares"] or 0)
        except Exception:
            return s, 0.0
    with ThreadPoolExecutor(8) as ex:
        sh = dict(ex.map(one, syms))
    json.dump(sh, open(path, "w"))
    return sh


def build(mkt):
    ref = json.load(open(os.path.join(ROOT, "experiments", "ref", "quick_ref.json"), encoding="utf-8"))[mkt]
    fix = json.load(open(os.path.join(ROOT, "experiments", "ref", f"{mkt}_industry_fix.json"), encoding="utf-8"))
    g2u = {g: u for u, gs in GROUP[mkt].items() for g in gs}
    bars = pickle.load(open(os.path.join(STORE, f"bars_{mkt}.pkl"), "rb"))
    last = {k: float(d["close"][d["close"] > 0].iloc[-1]) for k, d in bars.items() if len(d)}
    sh = shares(mkt, [s.replace(".", "-") if mkt == "us" else s for s in ref])
    rows = []
    for sym, v in ref.items():
        code = sym.split(".")[0] if mkt == "kr" else sym
        fx = fix["card"].get(code) or fix["card_off"].get(code) or {}
        g = fx.get("group")
        gs = g if isinstance(g, list) else ([g] if g else [])
        sub = (fix.get("stocks", {}).get(code, {}).get("real") or v.get("sub") or "")
        unit = how = None
        if code in HAND[mkt]:
            unit, how = HAND[mkt][code], "손으로"
        if not unit:
            for x in gs:
                if x in g2u:
                    unit, how = g2u[x], "묶음 " + x
                    break
        if not unit:
            for word, u in SUB:
                if word in sub:
                    unit, how = u, "세부 업종 " + sub
                    break
        if not unit:
            unit, how = SECTOR.get(v.get("sector"), "후방 도시"), "큰 업종 " + str(v.get("sector"))
        key = sym.replace(".", "-") if mkt == "us" else sym
        cap = sh.get(key, 0) * last.get(key, 0)
        rows.append({"sym": sym, "name": v.get("ko") or sym, "mkt": mkt, "unit": unit, "how": how,
                     "sub": sub, "group": gs, "cap": cap})
    return rows


def main():
    rows = build("us") + build("kr")
    os.makedirs(OUT, exist_ok=True)
    json.dump(rows, open(os.path.join(OUT, "units.json"), "w", encoding="utf-8"), ensure_ascii=False)
    df = pd.DataFrame(rows)
    print(f"전체 {len(df)} · 미국 {(df.mkt == 'us').sum()} · 한국 {(df.mkt == 'kr').sum()}")
    for side, units in SIDES.items():
        n = df[df.unit.isin(units)]
        print(f"\n■ {side} — 미국 {(n.mkt == 'us').sum()} · 한국 {(n.mkt == 'kr').sum()}")
        for u in units:
            for mkt in ("us", "kr"):
                d = df[(df.unit == u) & (df.mkt == mkt)].sort_values("cap", ascending=False)
                if not len(d):
                    print(f"  {u} [{mkt}] 0")
                    continue
                share = d.cap.sum() / df[df.mkt == mkt].cap.sum()
                print(f"  {u} [{mkt}] {len(d)}명 · 시가총액 비중 {share:.0%} · 주인공 {d.iloc[0]['name']} · 다음 "
                      + ", ".join(d.name.iloc[1:6]))
    low = df[df.how.str.startswith("큰 업종")]
    print(f"\n큰 업종으로만 담은 종목 {len(low)}: " + ", ".join(f"{r['name']}→{r.unit}" for _, r in low.iterrows()))


if __name__ == "__main__":
    main()
