"""모의투자 `성적표` 탭 목업 — 수익이 났는지가 아니라 어떻게 거래했는지를 거래 기록에서 센다.

    mock_my_page.py 가 불러 쓴다 → output/mock_my-page-invest-report.html (모의투자 페이지 + `성적표` 탭)

꼴 = 전망 시나리오 성적표와 같은 부품(회색 질문 카드 · 파이 · 선 그래프 · 캐릭터 한마디).
예시 = 올해 100번 거래한 회원 — 정해진 씨앗으로 만든 가짜 가격 · 가짜 거래 기록이고, 화면의 숫자는 전부 그 기록에서 센다.
질문 카드 18개 = 하위 탭 넷(수익 · 매수 · 매도 · 거래 방식). 처음 다섯:
  가만히 있었다면 어땠나?            비교 대상 = 올해 첫날 가진 종목 · 현금을 그대로 둔 나
  얼마나 자주 매수 · 매도했나?            비교 대상 = 내 지난 달들
  수익 난 종목 · 손실 난 종목 어느 쪽을 먼저 매도했나?   비교 대상 = 두 비율끼리(판 날마다 수익 중 · 손실 중이던 종목 가운데 판 비율)
  매도한 종목은 뒤에 어떻게 됐나?      비교 대상 = 매도한 종목 대 새로 매수한 종목(판 날 · 산 날 = 0)
  어떤 이유로 매수했나?                  비교 대상 = 갈래끼리(주문 창에서 이유 갈래를 고른다고 놓은 예시)
상승이 한마디 = 기록에서 보이는 것까지만(종목 · 거래 권유 없음). 계산은 브라우저 몫(인터넷 · AI 0).
"""
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.path.insert(0, os.path.join(EXP, "my-forecast"))
import design_kit as dk  # noqa: E402
import mock_my_forecast as MF  # noqa: E402  — 파이 · 고리 · 캐릭터 한마디 · 질문 카드 = 전망 성적표 부품 그대로

FC = "../../my-forecast/output/"
sys.path.insert(0, os.path.join(EXP, "mock-invest"))
import mock_invest as MI  # noqa: E402  — 주문 창에서 고르는 이유 갈래(BUY_WHY · SELL_WHY)

BASIS = MI.BUY_WHY        # 산 이유 갈래 = 주문 창에서 고르는 갈래(전망 시나리오 근거 갈래와 같은 말, 헌법 제10조)
SELL_WHY = MI.SELL_WHY    # 판 이유 갈래
DAYS, PRE, AFTER = 240, 20, 60   # 올해 거래일 · 앞선 20거래일(직전 움직임) · 판 뒤 지켜보는 60거래일
START = 1_060_000_000     # 올해 첫날 모의투자 금액(예시)
TRADES = 100
esc = MF.esc


def simulate(seed):
    """가짜 종목 24개의 하루 가격과 한 회원의 거래 — 수익 중인 종목을 손실 중인 종목보다 쉽게 파는 사람으로 만든다."""
    r = random.Random(seed)
    n = 24
    mu = [r.uniform(-0.0012, 0.0016) for _ in range(n)]
    vol = [r.uniform(0.014, 0.03) for _ in range(n)]
    us = [i % 2 == 0 for i in range(n)]
    px = []
    for i in range(n):
        p, row = 100.0, []
        for _ in range(PRE + DAYS + 1):
            row.append(p)
            p *= 1 + r.gauss(mu[i], vol[i])
        px.append(row)
    P = lambda i, d: px[i][PRE + d]   # noqa: E731 — d = 올해 거래일(0 = 첫날)
    hold, cash = {}, START
    for i in r.sample(range(n), 6):   # 올해 첫날 가진 종목 6개
        amt = START * r.uniform(0.09, 0.13)
        hold[i] = {"q": amt / P(i, 0), "avg": P(i, 0) * r.uniform(0.82, 1.15), "d": -r.randint(20, 200), "basis": r.choices(BASIS, weights=[1, 2, 3, 4, 2])[0]}
        cash -= amt
    first = {i: dict(h) for i, h in hold.items()}
    cash0 = cash
    buys, sells, cost, V, Hs = [], [], 0.0, [START], [START]
    rg = pg = rl = pl = 0
    us_gain = 0.0
    RD = [0.0]   # 날마다 전날 가진 종목만의 등락(현금 뺌) — `지수가 크게 하락한 날` 카드
    # 시장별(True = 미국 · False = 한국) — 전체 · 미국 종목 · 한국 종목 탭 (12-19 사용자). 평가 금액 · 오간 금액 누적 · 첫날 종목 평가 금액 · 비용 · 판 비율 칸 · 하루 등락
    MV = {m: [sum(h["q"] * P(i, 0) for i, h in hold.items() if us[i] == m)] for m in (True, False)}
    FV = {m: [MV[m][0]] for m in (True, False)}
    CF = {m: [0.0] for m in (True, False)}
    CM = {True: 0.0, False: 0.0}
    PG = {True: [0, 0, 0, 0], False: [0, 0, 0, 0]}
    RDM = {True: [0.0], False: [0.0]}
    for d in range(1, DAYS + 1):
        before = list(hold.items())
        v0 = sum(h["q"] * P(i, d - 1) for i, h in before)
        RD.append(sum(h["q"] * P(i, d) for i, h in before) / v0 - 1 if v0 else 0.0)
        for m in (True, False):
            a0 = sum(h["q"] * P(i, d - 1) for i, h in before if us[i] == m)
            RDM[m].append(sum(h["q"] * P(i, d) for i, h in before if us[i] == m) / a0 - 1 if a0 else 0.0)
        cf = {True: 0.0, False: 0.0}
        sold = set()
        for i, h in before:
            if d - h["d"] < 3:
                continue
            g = P(i, d) / h["avg"] - 1
            if r.random() < (0.075 if g > 0.08 else 0.04 if g > 0 else 0.009 if g > -0.15 else 0.018):
                amt = h["q"] * P(i, d)
                fee = amt * (0.0025 if us[i] else 0.00015 + 0.002)   # 미국 수수료 0.25% · 한국 수수료 0.015% + 증권거래세 0.20%
                cost += fee
                cash += amt - fee
                CM[us[i]] += fee
                cf[us[i]] += amt - fee
                if us[i]:
                    us_gain += amt - h["q"] * h["avg"]
                why = r.choices(SELL_WHY, weights=[6, 0, 1, 3] if g > 0.08 else [2, 0, 2, 4] if g > 0 else [0, 5, 4, 2])[0]
                sells.append({"d": d, "i": i, "amt": amt, "g": g, "held": d - h["d"], "basis": h["basis"], "why": why})
                sold.add(i)
                del hold[i]
        if sold:   # 판 날마다 그날 가지고 있던 종목을 수익 중 · 손실 중으로 나눠 센다
            for i, h in before:
                up = P(i, d) > h["avg"]
                if i in sold:
                    rg, rl = rg + up, rl + (not up)
                    PG[us[i]][0] += up
                    PG[us[i]][2] += not up
                else:
                    pg, pl = pg + up, pl + (not up)
                    PG[us[i]][1] += up
                    PG[us[i]][3] += not up
        total = cash + sum(h["q"] * P(i, d) for i, h in hold.items())
        if cash > 0.12 * total and len(hold) < 9 and r.random() < 0.5:
            basis = r.choices(BASIS, weights=[1, 2, 3, 4, 2])[0]
            pool = [i for i in range(n) if i not in hold]
            if basis == "주가 움직임":      # 직전 20거래일에 가장 많이 상승한 종목
                i = max(pool, key=lambda k: P(k, d) / P(k, d - PRE))
            elif basis == "회사 실적":      # 흐름이 좋은 종목 쪽에서 고름
                i = r.choice(sorted(pool, key=lambda k: -mu[k])[:6])
            else:
                i = r.choice(pool)
            amt = cash * r.uniform(0.3, 0.6)
            fee = amt * (0.0025 if us[i] else 0.00015)   # 환전 비용은 달러를 새로 바꿀 때만 들어 예시에서는 뺀다
            cost += fee
            cash -= amt + fee
            CM[us[i]] += fee
            cf[us[i]] -= amt + fee
            hold[i] = {"q": amt / P(i, d), "avg": P(i, d), "d": d, "basis": basis}
            buys.append({"d": d, "i": i, "amt": amt, "basis": basis, "mom": P(i, d) / P(i, d - PRE) - 1})
        V.append(cash + sum(h["q"] * P(i, d) for i, h in hold.items()))
        Hs.append(cash0 + sum(h["q"] * P(i, d) for i, h in first.items()))
        for m in (True, False):
            MV[m].append(sum(h["q"] * P(i, d) for i, h in hold.items() if us[i] == m))
            FV[m].append(sum(h["q"] * P(i, d) for i, h in first.items() if us[i] == m))
            CF[m].append(CF[m][-1] + cf[m])
    tax = max(0.0, us_gain - 2_500_000) * 0.22   # 미국 주식 양도세(기본 공제 250만원 · 22%)
    for b in buys:   # 산 건의 지금 결과 = 판 건은 판 날, 가진 건은 마지막 날
        s = next((s for s in sells if s["i"] == b["i"] and s["d"] > b["d"]), None)
        b["g"] = (P(b["i"], s["d"]) if s else P(b["i"], DAYS)) / P(b["i"], b["d"]) - 1
    return {"P": P, "buys": buys, "sells": sells, "cost": cost + tax, "V": V, "H": Hs, "pgr": (rg, pg, rl, pl), "hold": hold, "n": n, "us": us, "RD": RD,
            "MV": MV, "FV": FV, "CF": CF, "CM": {True: CM[True] + tax, False: CM[False]}, "PG": PG, "RDM": RDM}


def view(S, m=None):
    """한 시장만 남긴 기록 — m = None 전체 · True 미국 · False 한국 (12-19 사용자 `투자 분석 = 전체 · 미국 종목 · 한국 종목 탭`).
    시장 하나를 따로 든 계좌로 본다: 기준 금액 = 첫날 그 시장 평가 금액 + 올해 그 시장에 더 넣은 금액의 가장 큰 값, 남는 몫은 그 시장 현금으로 셈."""
    if m is None:
        return dict(S, start=START, ix=list(range(S["n"])), mkt="all")
    us = S["us"]
    mv, fv, cf = S["MV"][m], S["FV"][m], S["CF"][m]
    c0 = max(0.0, -min(cf))
    base = mv[0] + c0
    return dict(S, buys=[b for b in S["buys"] if us[b["i"]] == m], sells=[x for x in S["sells"] if us[x["i"]] == m],
                hold={i: h for i, h in S["hold"].items() if us[i] == m}, cost=S["CM"][m], pgr=tuple(S["PG"][m]), RD=S["RDM"][m],
                V=[c0 + cf[d] + mv[d] for d in range(DAYS + 1)], H=[c0 + fv[d] for d in range(DAYS + 1)],
                start=base, ix=[i for i in range(S["n"]) if us[i] == m], mkt="us" if m else "kr")


MED = {"all": (4, 62, 31, 50, 38), "us": (3, 80, 35, 55, 42), "kr": (5, 45, 28, 45, 36)}   # 회원 평균(예시) — 한 달 거래 횟수 · 매도한 종목 보유 일 · 가장 큰 한 종목 비중 · 상승한 뒤에 매수한 비율 · 가장 큰 한 업종 비중, 시장별로 따로 센다
KIND_IMG = "../../mock-invest/output/img/{}.webp"   # 거래 스타일 스티커 넷 — 원본 = mock-invest/src/mi_kind_all.png (12-22 사용자 그림)
KIND_NM = {(True, True): "파도 타는 서퍼", (True, False): "바쁜 낚시꾼", (False, True): "순풍 항해사", (False, False): "느긋한 농부"}


def trade_kind(Sv):
    """거래 방식 이름 — 한 달 거래 횟수 · 상승한 뒤에 매수한 비율을 그 시장 회원 가운데 값과 견줌."""
    b = Sv["buys"]
    per_m = round((len(b) + len(Sv["sells"])) / 12)
    up_w = round(sum(x["mom"] > 0 for x in b) / len(b) * 100) if b else 0
    med = MED[Sv["mkt"]]
    return KIND_NM[(per_m >= med[0], up_w >= med[3])]


def pick():
    """거래가 꼭 100번인 예시 기록 — 씨앗을 차례로 넘기며 찾는다(늘 같은 결과)."""
    for seed in range(1218, 4000):
        s = simulate(seed)
        if len(s["buys"]) + len(s["sells"]) == TRADES and s["pgr"][2] >= 6:
            return s
    raise SystemExit("거래 100번 예시 기록을 못 찾음")


def won(v):
    """문장 안 금액 — `3억 2,400만원` 꼴(원은 붙여 쓴다)."""
    v = round(abs(v) / 10_000)
    a, b = divmod(v, 10_000)
    if a and b:
        return f"{a:,}억 {b:,}만원"
    return f"{a:,}억원" if a else f"{b:,}만원"


UP_IMG = "say/c_up_say_{}.webp"   # 말풍선 상승이 여섯 컷 — 원본 = course/chars, 목업 사본 = output/say(목업 서버가 course 를 열지 않음)(12-19 사용자 그림, 자산 대장 `말풍선 상승이`) — 책 그림(c_up_book) 대신
# 어디에 = 맨 위 말풍선 손가락(알려 줌) · `가만히 있었다면` 맨 위 말풍선 지시봉(말풍선 쪽을 가리킴) · 하위 탭마다 하나(수익 막대그래프 팻말 · 매수 클립보드 · 매도 망원경 · 거래 방식 돋보기)
SAY_IMG = {"top": "finger", "c1": "point", "수익": "bars", "매수": "clip", "매도": "scope", "거래 방식": "look"}
SAY_DEF = "@@SAY_IMG@@"
SAY_DEF_DN = "@@SAY_DN@@"   # 파란 카드 말풍선 자리 — 탭으로 묶을 때 하락이 그림으로
DN_IMG = "say/c_down_say_{}.webp"   # 말풍선 하락이 여섯 컷(상승이와 같은 소품) — 사용자 그림 대기(12-19)
DN_READY = all(os.path.exists(os.path.join(HERE, "output", DN_IMG.format(k))) for k in ("look", "clip", "point", "scope", "bars", "finger"))   # 카드 말풍선 자리 표시 — 탭으로 묶을 때 그 탭 그림으로 바꾼다


Q_ICON = {   # 질문 앞 그림 = 공용 아이콘 자산(dk.ICON_GLYPHS)에서 뜻으로 고름 (12-19)
    "가만히 있었다면 어땠나?": "clock", "지수에 넣었다면 어땠나?": "pulse", "수익은 몇 종목에서 나왔나?": "pie",
    "수익 난 거래와 손실 난 거래, 횟수와 크기는?": "bars", "미국과 한국, 어느 쪽에서 더 벌었나?": "scale", "미국 종목 수익 중 환율의 수익은 얼마인가?": "dollar",
    "주로 어떤 이유로 매수했나?": "target", "상승한 뒤에 매수하나, 하락한 뒤에 매수하나?": "trend", "하락한 종목을 추가 매수하나, 상승한 종목을 추가 매수하나?": "trend_down",
    "재료 방향대로 매수했나, 내 판단으로 매수했나?": "news", "수익 난 종목과 손실 난 종목, 어느 쪽을 먼저 매도했나?": "scale", "매도한 종목은 뒤에 어떻게 됐나?": "trend",
    "매도한 종목을 재매수하나? 더 비싸게 재매수하나?": "won", "손실 난 종목을 얼마나 오래 들고 있나?": "calendar",
    "나는 어떤 방식으로 거래하나?": "person", "얼마나 자주 매수 · 매도했나?": "volume", "한 종목 · 한 업종에 얼마나 몰려 있나?": "pie",
    "지수가 크게 하락한 날, 내 종목은 얼마나 하락했나?": "gauge"}
SAY_PX = 72   # 말풍선 캐릭터 = 차트 읽기 상승이(86px)보다 20% 작게(12-19) → 5% 크게(12-20 사용자)


def says(text, big=True, img=None):
    """카드 맨 앞 상승이 한마디 — 흰 말풍선(외곽선) + 오른쪽 꼬리, 캐릭터는 오른쪽. 기록에서 보이는 것까지만(종목 · 거래 권유 없음).
    모든 카드에서 펼치면 첫 줄(질문 카드 Q 가 앞으로 옮김) · 글자 16/24 (12-19 사용자)."""
    return (f'<div data-say="1" style="display:flex;align-items:center;gap:8px;margin:24px 0 0;">'
            f'<div style="position:relative;flex:1;min-width:0;padding:8px 12px;border-radius:10px;background:#fff;border:1px solid #E2E8F0;font-size:{16 if big else 15}px;line-height:{24 if big else 23}px;color:#111;word-break:keep-all;">'
            f'<span aria-hidden="true" style="position:absolute;right:-6px;top:50%;margin-top:-5px;width:10px;height:10px;background:#fff;border-top:1px solid #E2E8F0;border-right:1px solid #E2E8F0;transform:rotate(45deg);"></span>'
            f'<span style="position:relative;display:block;">{text}</span></div>'
            f'<img src="{UP_IMG.format(img) if img else SAY_DEF}" alt="상승이" width="{SAY_PX}" height="{SAY_PX}" style="flex:none;display:block;width:{SAY_PX}px;height:{SAY_PX}px;"></div>')


def top_bubble(line1, line2):
    """맨 위 상승이 말풍선 — 연한 회색 바탕 + 오른쪽 꼬리, 캐릭터는 오른쪽(전망 성적표 말풍선을 좌우로 뒤집은 꼴)."""
    return (f'<div style="display:flex;align-items:center;gap:10px;margin:0 0 16px;">'
            f'<div style="position:relative;flex:1;min-width:0;padding:10px 14px;border-radius:12px;background:#F1F5F9;color:#111;font-size:16px;line-height:24px;">'
            f'<span aria-hidden="true" style="position:absolute;right:-6px;top:50%;margin-top:-6px;width:12px;height:12px;background:#F1F5F9;transform:rotate(45deg);"></span>'
            f'<span style="position:relative;display:block;">{line1}</span><span style="position:relative;display:block;font-weight:700;">{line2}</span></div>'
            f'<img src="{UP_IMG.format(SAY_IMG["top"])}" alt="상승이" width="59" height="59" style="flex:none;display:block;width:59px;height:59px;"></div>')


PIE, RING = 138, 97   # 원형 그래프 지름 = 전망 성적표 부품(120 · 84)보다 15% 크게, 가운데 숫자 크기는 그대로 (12-19 사용자)
PIE_MOTION = ("<style>[data-iv-pie].iv-wait .iv-arc{stroke-dasharray:0 1000 !important;}"
              "[data-iv-pie].iv-go .iv-arc{animation:ivArc .9s cubic-bezier(.2,.8,.2,1) both;}"
              "@keyframes ivArc{from{stroke-dasharray:0 1000;}}"
              "@media (prefers-reduced-motion:reduce){[data-iv-pie].iv-wait .iv-arc{stroke-dasharray:none !important;}[data-iv-pie].iv-go .iv-arc{animation:none;}}</style>"
              "<script>(function(){if(window.__ivPie)return;window.__ivPie=1;function go(){var ps=document.querySelectorAll('[data-iv-pie]:not(.iv-wait):not(.iv-go)');"
              "if(!('IntersectionObserver' in window)||matchMedia('(prefers-reduced-motion: reduce)').matches)return;"
              "var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){var t=e.target;t.classList.remove('iv-wait');void t.offsetWidth;t.classList.add('iv-go');io.unobserve(t);}});},{threshold:.4});"
              "ps.forEach(function(p){p.classList.add('iv-wait');io.observe(p);});}"
              "if(document.readyState!=='loading')go();else document.addEventListener('DOMContentLoaded',go);})();</script>")
# 조각마다 12시 쪽 제 자리에서 자라 나온다(0.9초, 가이드라인 9절 등장 모션 기준 길이). 처음 화면에 보일 때 한 번, 움직임 줄이기 설정이면 끔


def donut(parts, center="", sub="", size=PIE, w=18):
    """MF.donut + 등장 모션 표시(data-iv-pie · 조각 class)."""
    return MF.donut(parts, center, sub, size=size, w=w).replace("<circle ", '<circle class="iv-arc" ').replace('<span style="position:relative;flex:none;', '<span data-iv-pie style="position:relative;flex:none;', 1)


PIE_IN = round(PIE * 0.9)   # 범례 옆 원형 = 10% 작게, 자리(PIE)는 그대로 두어 범례 위치 유지 (12-19 사용자)


def pie_block(parts, center="", sub="", unit="건", extra=None, pct_first=False, below=False):
    """MF.pie_block 과 같은 꼴 — 흰 상자 위아래 +15. pct_first = 범례 줄을 `● 84% 이름`(비율 앞) · 아래 줄 정보 (12-19 사용자).
    범례 줄 = 위쪽 정렬(점 · 비율이 이름 첫 줄과 같은 줄, 12-19 사용자). below = 원형을 가운데 두고 범례를 아래에(범례에 덧붙인 정보가 긴 원형 — 매도 이유 유형)."""
    tot = sum(v for _, v, _ in parts) or 1
    row = 'display:flex;align-items:flex-start;gap:6px;font-size:15px;line-height:22px;color:#111;'
    dot = lambda col: f'<i style="flex:none;width:10px;height:10px;margin-top:6px;border-radius:5px;background:{col};"></i>'   # noqa: E731 — 첫 줄 가운데(22 줄 높이)
    pct = lambda v: f'<b style="flex:none;font-family:var(--num);font-weight:700;">{round(v / tot * 100)}%</b>'   # noqa: E731
    info = lambda nm, v: (f'<span style="display:block;padding-left:16px;font-family:var(--num);font-size:13px;line-height:19px;color:#6B7280;">'   # noqa: E731
                          f'{v}{unit}{" · " + extra[nm] if extra and nm in extra else ""}</span>')
    # 비율 앞이 아닌 범례 = 건수를 비율 앞 같은 줄에(`2건 · 4%`, 건수 = 비율과 같은 15 · 레귤러), 아래 줄 = 덧붙인 정보만 (12-19 사용자, 원형 모두)
    cnt = lambda v: f'<span style="flex:none;font-family:var(--num);font-weight:400;">{v}{unit}<span style="color:#9CA3AF;"> · </span></span>'   # noqa: E731
    ext = lambda nm: (f'<span style="display:block;padding-left:16px;font-family:var(--num);font-size:13px;line-height:19px;color:#6B7280;">{extra[nm]}</span>'   # noqa: E731
                      if extra and nm in extra else "")
    if pct_first:
        leg = "".join(f'<span style="display:block;margin:0 0 8px;"><span style="{row}">{dot(col)}{pct(v)}<span style="flex:1;min-width:0;">{esc(nm)}</span></span>{info(nm, v)}</span>'
                      for nm, v, col in parts)
    else:
        leg = "".join(f'<span style="display:block;margin:0 0 8px;"><span style="{row}">{dot(col)}<span style="flex:1;min-width:0;">{esc(nm)}</span>{cnt(v)}{pct(v)}</span>{ext(nm)}</span>'
                      for nm, v, col in parts)
    if below:   # 범례 사이 = 막대 그래프 눈금 가로선과 같은 선(dk.GRID_LINE) (12-19 사용자)
        leg = "".join(f'<span style="display:block;padding:10px 0;border-top:1px solid {dk.GRID_LINE};"><span style="{row}">{dot(col)}<span style="flex:1;min-width:0;">{esc(nm)}</span>{cnt(v)}{pct(v)}</span>{ext(nm)}</span>'
                      for nm, v, col in parts)   # 첫 줄 위에도 선 (12-19 사용자)
        return (f'<div style="background:#fff;border:1px solid #E2E8F0;border-radius:10px;">'   # 위 안쪽 여백 0 — 시장 버튼 줄이 막대 그래프와 같은 자리에 들어감
                f'<div style="display:flex;justify-content:center;padding:29px 14px 14px;">{donut(parts, center, sub, size=PIE_IN)}</div><div style="padding:0 14px 4px;">{leg}</div></div>')
    return (f'<div style="display:flex;align-items:center;gap:18px;padding:29px 14px 21px;background:#fff;border:1px solid #E2E8F0;border-radius:10px;">'
            f'<span style="flex:none;display:flex;justify-content:center;width:{PIE}px;">{donut(parts, center, sub, size=PIE_IN)}</span><div style="flex:1;min-width:0;">{leg}</div></div>')


def two_rings(items, word):
    """작은 고리 나란히 — items = [(이름, 판 수, 전체)]. 고리 = 판 비율, 아래 = 이름 · n번 중 m번."""
    cells = ""
    for nm, h, t in items:
        rate = round(h / t * 100) if t else 0
        cells += (f'<div style="flex:1 1 0;min-width:0;text-align:center;"><span style="display:inline-block;">'
                  f'{donut([("판 것", h, dk.CHART_MAIN), ("둔 것", t - h, "#E2E8F0")], f"{rate}%", size=RING, w=12)}</span>'
                  f'<span style="display:block;margin-top:6px;font-size:14px;line-height:20px;font-weight:700;color:#111;word-break:keep-all;">{esc(nm)}</span>'
                  f'<span style="display:block;font-family:var(--num);font-size:13px;line-height:19px;color:#6B7280;">{t}번 중 {h}번 {word}</span></div>')
    return f'<div style="display:flex;gap:6px;padding:29px 8px 27px;background:#fff;border:1px solid #E2E8F0;border-radius:10px;">{cells}</div>'


def market_cards(S, tabs=None, kinds=None):
    """한 시장(S = view 결과)의 카드 — 하위 탭 넷(수익 · 매수 · 매도 · 거래 방식). kinds = 전체 탭에서 시장별 거래 방식 이름 {"us": …, "kr": …}."""
    return _cards(S, tabs, kinds)


def _cards(S, tabs, mkinds, spec=False):
    mkt = S["mkt"]
    IXN = {"us": "S&P 500", "kr": "코스피"}.get(mkt, "지수")   # 시장마다 지수 이름
    MW = {"all": "전체 종목", "us": "미국 종목", "kr": "한국 종목"}[mkt]   # 말풍선 속 시장 이름
    SPEC, H2T, NUMS = {}, {}, {}   # spec = 카드마다 재료(질문 · 답 · 줄)를 돌려줌 — 카드 안 시장 스위치로 합칠 때
    med = MED[mkt]
    S0 = S["start"]
    """hold = MY `투자 분석` 탭(보유 종목 편집의 추가 매수 · 매도 기록에서 셈) — 공개 스위치 없음(이 브라우저에만 저장), 낱말만 보유 종목 쪽으로 바꾼다.
    who = 다른 회원 성적표로 그릴 때 맨 위에 둘 회원 카드 HTML (12-19 사용자 — 순위 줄의 별명을 누르면 열리는 화면).
    내 성적표에만 `성적표 공개` 스위치를 두고, 다른 회원 성적표에서는 `내 수익률` 을 `수익률` 로 적는다.
    tabs = 하위 탭 부품(mock_my_page.subtabs) — 카드 18개를 네 묶음 탭으로(12-19 사용자). 탭마다 첫 카드만 펼친 채."""
    P, buys, sells, V, H = S["P"], S["buys"], S["sells"], S["V"], S["H"]
    pc = lambda a, b: round(a / b * 100) if b else 0   # noqa: E731
    B = lambda t: f"<b>{t}</b>"   # noqa: E731
    T = lambda t: f'{dk.CHART_TITLE_M}{esc(t)}</span>'   # noqa: E731
    TT_TIP = lambda t, tip: f'{dk.CHART_TITLE_M}{dk.tip_icon(tip).replace(f"margin:0 {dk.TIP_GAP}px;", "margin:0 4px 0 0;")}{esc(t)}</span>'   # noqa: E731 — 그래프 제목 + 툴팁(MY 규칙 = ? 아이콘은 글자 앞, `※ ?제목`)
    # tone = 답의 방향: "up" 좋은 쪽 = 상승 색 카드 · "down" 나쁜 쪽 = 하락 색 카드 · 방향이 없는 답(횟수 · 갈래 이름) = 회색 카드
    is_ch = lambda t: isinstance(t, tuple) and len(t) == 2 and t[1] == "html" and dk.CHART_MARK in t[0][:600]   # noqa: E731

    def gap(lines):   # 그래프 제목 위 여백 (12-19 사용자 `질문과 바로 시작되는 그래프가 붙어 있다`)
        out = []
        for k, t in enumerate(lines):
            out.append((f'<div style="padding-top:14px;">{t[0]}</div>', "html") if is_ch(t) and not (k and is_ch(lines[k - 1])) and not t[0].startswith('<div data-grp') else t)
        return out
    is_say = lambda t: isinstance(t, tuple) and len(t) == 2 and t[1] == "html" and t[0].startswith('<div data-say="1"')   # noqa: E731

    def head16(h, icon):   # 접힌 줄 질문 · 답 18/30 → 16/24, 답 500 → 700 · 질문 앞 아이콘 · 펼친 근거 줄 18/30 → 16/24 (12-19 사용자)
        a, b = h.split("<summary", 1)
        b, c = b.split("</summary>", 1)
        b = b.replace(f"font-size:{dk.EMPH_Q};", "font-size:16px;").replace(f"line-height:{dk.LH_EMPH_Q};", "line-height:24px;")
        b = b.replace(f"flex:none;white-space:nowrap;font-weight:{dk.STATE_ANS_W};", "flex:none;white-space:nowrap;font-weight:700;")
        t0 = f"flex:1 1 auto;min-width:0;font-weight:{dk.STATE_TITLE_W};color:#111;font-size:16px;\">"
        assert b.count(t0) == 1 and b.count('</span><span style="flex:none;white-space:nowrap;font-weight:700;') == 1
        b = b.replace(t0, f"flex:1 1 auto;min-width:0;display:flex;align-items:flex-start;font-weight:{dk.STATE_TITLE_W};color:#111;font-size:16px;\">{icon}<span>")
        b = b.replace('</span><span style="flex:none;white-space:nowrap;font-weight:700;', '</span></span><span style="flex:none;white-space:nowrap;font-weight:700;')
        c = c.replace(f"font-size:{dk.EMPH_Q};line-height:{dk.LH_EMPH_Q};", "font-size:16px;line-height:24px;")   # 근거 줄(이름 · 값) = 질문과 같은 16
        return a + "<summary" + b.replace("¶", "<br>") + "</summary>" + c

    def Q(title, ans, lines, opened=True, tone="neutral"):
        raw = lines   # 시장 칸을 다시 그릴 때 쓰는 처음 줄(묶음 · 괄호 처리 전)
        if tone == "down" and DN_READY:   # 파란(손실 · 낮음) 카드 말풍선 = 하락이 (12-19 사용자) — 그림이 들어오기 전엔 상승이 그대로
            lines = [(t[0].replace(SAY_DEF, SAY_DEF_DN).replace("c_up_say_", "c_down_say_").replace('alt="상승이"', 'alt="하락이"'), "html") if is_say(t) else t for t in lines]
        lines = [t for t in lines if is_say(t)] + [t for t in lines if not is_say(t)]   # 말풍선 = 늘 내용 맨 앞
        theme = {"up": "positive", "down": "negative"}.get(tone, "neutral")
        # 묶음 = 그래프 + 바로 아래 근거 줄(그래프를 설명하는 줄). 그래프와 첫 줄 사이 선 없음, 묶음 아래(다음 그래프 위)에 선 (12-19 사용자)
        bd = C.CARD_DIR[theme][1]
        sep = dk.darken(dk.lighten(dk.lighten(bd), 0.3), 0.02)   # 질문 카드 줄 구분선과 같은 색
        is_row = lambda t: isinstance(t, tuple) and t[0] == "row"   # noqa: E731
        out, grp = [], False
        for t in lines:
            if is_row(t):
                if out and is_ch(out[-1]):
                    t, grp = tuple(t) + ("noline",), True
            elif grp and is_ch(t):
                t = (f'<div data-grp="1" style="margin-top:9px;padding-top:20px;border-top:1px solid {sep};">{t[0]}</div>', "html")   # 선 = 근거 줄 바로 아래(li 위 6 상쇄), 선 아래 = 그래프 제목 위 여백 규칙 그대로(li 6 + 14 = 20)
                grp = False
            elif not (isinstance(t, tuple) and t[1] == "note"):
                grp = False
            out.append(t)
        lines = out
        # 질문 앞 아이콘 = 종목 페이지 `Newfact 신호는?` 분류 제목 아이콘 꼴(nvda render_html.group_head) — 20px 둥근 네모 · 흰 선 그림 12px, 면 = 카드 색의 진한 색 30%
        g = dk.ICON_GLYPHS[Q_ICON[title.replace("¶", " ")]]
        TT = dk.CHART_TITLE_M
        # 그래프 제목의 괄호 = 굵기 빼고 가로축 이름 글자(13px) — `(단위 : %)` · `(평가 금액)` (12-19 사용자)
        small = lambda txt: re.sub(r"\(([^()]*)\)", lambda p: f'<span style="font-weight:400;font-size:{dk.AXIS_FS};">({p.group(1)})</span>', txt)   # noqa: E731
        TT2 = TT.replace("margin:0 0 4px;", "margin:0;", 1)   # 버튼을 제목 줄 오른쪽에 붙인 제목(mk_inject)
        lines = [(re.sub("(" + re.escape(TT) + "|" + re.escape(TT2) + r")([^<]*)</span>", lambda m: m.group(1) + small(m.group(2)) + "</span>", t[0]), "html")
                 if isinstance(t, tuple) and len(t) == 2 and t[1] == "html" and (TT in t[0] or TT2 in t[0]) else t for t in lines]
        icon = (f'<span aria-hidden="true" style="display:inline-flex;align-items:center;justify-content:center;flex:none;width:23px;height:23px;margin:0 6px 0 0;'   # 20 → 23px(15% 크게, 12-20 사용자) · 위 여백 = (24 − 23) // 2
                f'box-sizing:border-box;background:none;border:1px solid {dk.CARD_DIR[theme][1]};border-radius:5px;color:#111;">'   # 면 없이 테두리(= 그 카드 접기 버튼 테두리) · 그림 검정 (12-20 사용자 시안 확정)
                f'<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" style="display:block;">{g}</svg></span>')
        h = (f'<div style="margin:0 0 7px;">' + head16(MF.cards.question_card(title.replace(",¶", "¶"), ans, theme,   # 줄 끝 쉼표 없음 (12-19 사용자)   # 카드 사이 = 위 10 → 7 (−3, 12-19 사용자)
             {"up": dk.UP, "down": dk.DOWN}.get(tone, "#111"), gap(lines), opened=opened), icon) + '</div>')
        SPEC[title] = {"ans": ans, "tone": tone, "lines": raw, "opened": opened}
        H2T[h] = title
        return h
    # 말풍선 속 수익률 = 부호 대신 삼각형(옆 숫자 높이의 80%, dk.tri_span) + 증감 색
    sgn = lambda v, px=16: (f"{abs(v):.1f}%" if round(v, 1) == 0 else   # noqa: E731
                            f'<span style="color:{dk.UP if v > 0 else dk.DOWN};white-space:nowrap;">{dk.tri_span(v > 0, px)}{abs(v):.1f}%</span>')
    say = lambda t: (says(t), "html")   # noqa: E731
    C = MF.cards
    MAIN, CMP, TEAL = dk.CHART_MAIN, dk.CHART_CMP, dk.CHART_SERIES[1]
    pct_f = lambda v: f"{v:+.1f}%".replace("-", "−")   # noqa: E731 — 막대 끝 숫자(그래프 안은 부호 그대로)

    def vbars(title, items, fmt=pct_f, signed=True, legend=()):
        """세로 막대 — items = [(가로축 이름, 값, 색 또는 None)]. 색 None = 부호 색(연빨강 · 연파랑). 주인공 주황 · 비교 대상 회색(가이드라인 9절)."""
        cols = iter([c for *_, c in items])
        return (C.chart_card(title, [(nm, [v]) for nm, v, _ in items], [lambda v: next(cols) or C.sign_bg(v)],
                             [C.sign_fg if signed else (lambda v: "#111")], list(legend), fmt=fmt), "html")

    def gbars(title, groups, series, fmt=pct_f, signed=True):
        """묶음 세로 막대 — groups = [(가로축 이름, [값, …])], series = [(범례 이름, 색)]. 회색 계열 = `비교 대상 : 이름`."""
        return (C.chart_card(title, groups, [(lambda c: lambda v: c)(c) for _, c in series],
                             [C.sign_fg if signed else (lambda v: "#111")] * len(series), list(series), fmt=fmt), "html")

    def hbars(title, items, fmt=lambda v: f"{v:.0f}%", more=0, first=0):
        """줄 막대 — items = [(이름, 0~1 비중, 값)]. 부호 없는 크기 = 주황(가이드라인 9절 줄 막대) · 꼴 = flat_bars.
        first = 처음 보이는 줄 수 · more = `더 보기` 를 누를 때마다 더 보이는 줄 수 (12-19 사용자 `10개 보이고 5개씩 더 보기`)."""
        top = max(f for _, f, _ in items) or 1
        rows = flat_bars([(nm, f / top, fmt(v), "", None) for nm, f, v in items], scale=1, rows=True)
        if not (more and len(rows) > first):
            return (T(title) + '<span style="display:block;">' + "".join(rows) + "</span>", "html")
        ch = [rows[:first]] + [rows[i:i + more] for i in range(first, len(rows), more)]
        body = ('<span style="display:block;">' + "".join(ch[0])
                + "".join(f'<div data-more-chunk="1" hidden>{"".join(c)}</div>' for c in ch[1:])
                + f'<span data-more-next="1" style="display:block;padding-top:{C.MORE_GAP_TOP}px;cursor:pointer;"><span data-qmore="1" style="{dk.emph_more_style("neutral")}">'
                + f'<span data-more-label="1">종목 {len(ch[1])}개 더 보기</span>{dk.ACC_CHEV}</span></span></span>')
        return (T(title) + body, "html")
    def flat_bars(items, scale=None, rows=False):
        """줄 막대 공용 꼴 = 미국 증시 리포트 `업종의 움직임`(흰 상자 없이 구분선 줄) · 값 글자 = 이름 글자(15) (12-19 사용자 — 줄 막대 모두).
        items = [(이름(HTML 가능), 값, 값 글자, 보조 줄, (회원 평균 값, 표시 아래 값 글자) 또는 None[, 뜻 줄])] — 보조 줄 = 왼쪽(`회원 평균 거래 횟수`), 값만 표시 아래(`4번`) — 회원 평균 = 막대 위 짧은 세로 표시 + 바로 아래 작은 글자(12-19 사용자). 가운데 값 = 막대 위 짧은 세로 표시(회색), 막대 끝 = 두 값 중 큰 쪽의 110%."""
        nmh = lambda nm: nm if nm.startswith("<") else esc(nm)   # noqa: E731
        w = dk.bar_widths([nmh(it[0]) for it in items], [it[2] for it in items])
        line = C.line_col("neutral")
        outs = []
        for k, (nm, v, vt, sub, avg, *mean) in enumerate(items):
            mid, mt = avg if avg else (None, "")
            top = scale or (max(v, mid or 0) * 1.1 or 1)
            r = C.flat_rows([dk.bar_row(nmh(nm), v / top, MAIN, vt, w, sub=sub, first=k == 0)], line)[0]
            vc = '<span style="margin-left:10px;font-weight:700;display:flex;">'
            assert vc in r
            r = r.replace(vc, f'<span style="margin-left:10px;font-weight:700;display:flex;font-size:{C.FLAT_FS}px;">')   # 값 = 이름과 같은 글자
            if mid is not None:
                x = mid / top * 100
                tick = f'<i aria-hidden="true" style="position:absolute;left:{x:.1f}%;top:-4px;width:2px;height:{C.FLAT_BAR_H + 8}px;margin-left:-1px;border-radius:1px;background:#475569;"></i>'
                side = f"left:{x:.1f}%;transform:translateX(-50%);"   # 값 = 표시 가운데 (12-19 사용자)
                lab = (f'<span style="position:absolute;top:{C.FLAT_LH - (C.FLAT_LH - C.FLAT_BAR_H) // 2}px;{side}'
                       f'white-space:nowrap;font-size:{C.FLAT_SUB_FS}px;line-height:{C.FLAT_SUB_LH}px;font-weight:400;color:{dk.SUB};">{esc(mt)}</span>')
                head, rest = r.split('border-radius:3px;overflow:hidden;">', 1)
                fill_end = rest.index("</span>") + 7
                r = head + 'border-radius:3px;position:relative;">' + rest[:fill_end] + tick + lab + rest[fill_end:]
            if mean:   # 뜻 줄 = 보조 줄 아래 한 줄 더
                cut = r.rstrip().rindex("</span>")
                r = r[:cut] + f'<span style="display:block;color:{dk.SUB};font-size:{C.FLAT_SUB_FS}px;line-height:{C.FLAT_SUB_LH}px;word-break:keep-all;">{esc(mean[0])}</span>' + r[cut:]
            outs.append(r)
        return outs if rows else f'<span style="display:block;">{"".join(outs)}</span>'
    NM = lambda i: f"종목 {chr(65 + i)}"   # noqa: E731 — 목업 가짜 종목 이름
    mon = lambda d: min(12, 1 + (d - 1) // 20)   # noqa: E731 — 거래일 → 달
    ends = [min(DAYS, m * 20) for m in range(1, 13)]
    cal = lambda td: round(td * 7 / 5)   # noqa: E731 — 거래일 → 달력 날짜

    # 1) 가만히 있었다면 — 내 수익률 vs 올해 첫날 그대로 둔 나
    me = [round((V[d] / S0 - 1) * 100, 1) for d in ends]
    still = [round((H[d] / S0 - 1) * 100, 1) for d in ends]
    diff = round(me[-1] - still[-1], 1)
    pk, dd, dd_pk, dd_lo = 0, 0.0, 0, 0   # 가장 크게 줄었던 때 = 그때까지 가장 높았던 날 대비 가장 낮은 날(28번)
    for d in range(1, DAYS + 1):
        if V[d] > V[pk]:
            pk = d
        if V[d] / V[pk] - 1 < dd:
            dd, dd_pk, dd_lo = V[d] / V[pk] - 1, pk, d
    back = next((d for d in range(dd_lo, DAYS + 1) if V[d] >= V[dd_pk]), None)
    m_ret = [(V[ends[m]] / V[ends[m - 1] if m else 0] - 1) * 100 for m in range(12)]
    line1 = dk.trend_card("", ["1월", "", "3월", "", "5월", "", "7월", "", "9월", "", "", "12월"], [("내 수익률", me, dk.CHART_MAIN, "solid"), ("가만히 있었다면", still, dk.CHART_CMP, "dash")],
                          lambda v: f"{v:+.1f}%", ends_only=True)
    c1 = Q("가만히 있었다면 어땠나?", f"{abs(diff):.1f}%p {'높음' if diff >= 0 else '낮음'}", [
        (says(f"올해 {MW} {len(buys) + len(sells)}번 거래한 수익률은 {B(f'{me[-1]:+.1f}%')}예요. 올해 첫날 가진 {'' if mkt == 'all' else MW[:2] + ' '}종목을 그대로 뒀다면 {B(f'{still[-1]:+.1f}%')}였어요.", img=SAY_IMG["c1"]), "html"),   # 펼치면 바로 말풍선 (12-19 사용자)
        (T("올해 수익률 흐름 (단위 : %)") + line1, "html"),
        ("row", "올해 가장 크게 줄었던 폭", f"{dd * 100:+.1f}%", f"{mon(max(dd_pk, 1))}월 가장 높았던 날 → {mon(dd_lo)}월 가장 낮았던 날 · "
         + (f"회복까지 {cal(back - dd_lo)}일" if back else "아직 그 높이로 돌아오지 않음")),   # 그래프를 설명하는 줄 = 그래프 아래 (12-19 사용자)
        (C.chart_card("달마다 수익률 (단위 : %)", [(f"{m + 1}월", [round(m_ret[m], 1)]) for m in range(12)], [C.sign_bg], [C.sign_fg], [], fmt=pct_f), "html"),
        ],
           tone="up" if diff > 0 else "down" if diff < 0 else "neutral")

    # 2) 얼마나 자주 — 달마다 거래 횟수 · 보유 기간 · 비용
    cnt = [sum(mon(t["d"]) == m for t in buys + sells) for m in range(1, 13)]
    line2 = dk.trend_card("", [f"{m}월" for m in range(1, 13)], [("한 달 거래 횟수", cnt, dk.CHART_MAIN, "solid")], lambda v: f"{v:.0f}")
    cut = [("1주 이내", lambda x: x <= 7), ("1개월 이내", lambda x: 7 < x <= 30), ("3개월 이내", lambda x: 30 < x <= 90), ("3개월 넘게", lambda x: x > 90)]
    hcol = [dk.CHART_MAIN, dk.CHART_SERIES[1], dk.CHART_SERIES[2], "#94A3B8"]
    pie_hold = pie_block([(nm, sum(f(cal(s["held"])) for s in sells), hcol[i]) for i, (nm, f) in enumerate(cut)], f"{len(sells)}건", "매도한 종목", below=True)
    moved = sum(t["amt"] for t in buys + sells)
    avg_v = sum(V) / len(V)
    busy = max(range(12), key=lambda k: cnt[k])
    by_cnt = sorted(range(12), key=lambda k: (-cnt[k], k))
    many, few = by_cnt[:6], by_cnt[6:]
    mr = lambda ks: sum(m_ret[k] for k in ks) / len(ks)   # noqa: E731
    c2 = Q("얼마나 자주 매수 · 매도했나?", f"한 달 {round(sum(cnt) / 12)}번", [
        (T("달마다 거래 횟수 (단위 : 번)") + line2, "html"),
        ("row", "올해 거래", f"{len(buys) + len(sells)}번", f"매수 {len(buys)}번 · 매도 {len(sells)}번"),
        ("row", "올해 매수 · 매도 금액", won(moved), f"평균 모의투자 금액의 {moved / avg_v:.1f}배"),
        ("row", "올해 낸 수수료 · 세금", won(S["cost"]), f"평균 모의투자 금액의 {S['cost'] / avg_v * 100:.1f}%"),
        (T("매도한 종목의 보유 기간") + pie_hold, "html"),
        vbars("거래 횟수로 나눈 달의 한 달 평균 수익률 (단위 : %)", [(f"많았던 6개월\n({min(cnt[k] for k in many)} ~ {max(cnt[k] for k in many)}번)", mr(many), MAIN),
                                                              (f"적었던 6개월\n({min(cnt[k] for k in few)} ~ {max(cnt[k] for k in few)}번)", mr(few), CMP)]),
        say(f"거래가 가장 많았던 달은 {B(f'{busy + 1}월')}({cnt[busy]}번)이에요. 올해 낸 수수료 · 세금은 {B(won(S['cost']))}이에요.")], opened=False)

    # 3) 수익 난 종목 · 손실 난 종목 — 판 날마다 수익 중 · 손실 중이던 종목 가운데 판 비율
    rg, pg, rl, pl = S["pgr"]
    win = [s for s in sells if s["g"] > 0]
    lose = [s for s in sells if s["g"] <= 0]
    dw = round(sum(cal(s["held"]) for s in win) / len(win)) if win else 0
    dl = round(sum(cal(s["held"]) for s in lose) / len(lose)) if lose else 0
    a, b = pc(rg, rg + pg), pc(rl, rl + pl)
    c3 = Q("수익 난 종목과 손실 난 종목,¶어느 쪽을 먼저 매도했나?", "수익 난 종목" if a > b else "손실 난 종목" if b > a else "비슷함", [
        (T("매도일에 가지고 있던 종목 가운데 매도한 비율") + two_rings([("수익 중이던 종목", rg, rg + pg), ("손실 중이던 종목", rl, rl + pl)], "팜"), "html"),
        vbars("매도한 종목의 평균 보유 기간 (단위 : 일)", [("수익을 내고\n매도한 종목", dw, C.PASTEL_UP), ("손실을 보고\n매도한 종목", dl, C.PASTEL_DN)],
              fmt=lambda v: f"{v:.0f}일", signed=False),
        say(f"수익 중이던 종목은 {B(f'{a}%')}, 손실 중이던 종목은 {B(f'{b}%')} 매도했어요. 수익을 내고 매도한 종목은 평균 {dw}일, 손실을 보고 매도한 종목은 평균 {dl}일 보유했어요.")])

    # 4) 판 뒤 — 매도한 종목 vs 새로 매수한 종목, 뒤 60거래일(3달)
    path = lambda xs: [round(sum(P(t["i"], t["d"] + k) / P(t["i"], t["d"]) - 1 for t in xs) / len(xs) * 100, 1) for k in range(AFTER + 1)]   # noqa: E731
    s_ok = [s for s in sells if s["d"] + AFTER <= DAYS]
    b_ok = [x for x in buys if x["d"] + AFTER <= DAYS]
    ps, pb = path(s_ok), path(b_ok)
    lb = [""] * (AFTER + 1)
    lb[0], lb[20], lb[40], lb[60] = "0", "1개월 후", "2개월 후", "3개월 후"
    line4 = dk.trend_card("", lb, [("매도한 종목 (매도일 = 0)", ps, dk.CHART_MAIN, "solid"), ("새로 매수한 종목 (매수일 = 0)", pb, dk.CHART_SERIES[1], "solid")], lambda v: f"{v:+.1f}%", marks=(20, 40))   # 1개월 후 · 2개월 후 값(매수 후 3개월 그래프와 같은 규칙)
    up_after = sum(P(s["i"], s["d"] + AFTER) > P(s["i"], s["d"]) for s in s_ok)
    after = lambda xs: sum(P(t["i"], t["d"] + AFTER) / P(t["i"], t["d"]) - 1 for t in xs) / len(xs) * 100   # noqa: E731
    wcol = [dk.CHART_MAIN, dk.CHART_SERIES[1], dk.CHART_SERIES[2], "#94A3B8"]
    ws = [(nm, [s for s in sells if s["why"] == nm], [s for s in s_ok if s["why"] == nm]) for nm in SELL_WHY]
    pie_w = pie_block([(nm, len(a), wcol[i]) for i, (nm, a, _) in enumerate(ws)], f"{len(sells)}건", "매도", below=True,
                         extra={nm: f"3개월 후 평균 {after(ok):+.1f}%({len(ok)}건)" for nm, _, ok in ws if ok})
    w_hi = max((w for w in ws if w[2]), key=lambda w: after(w[2]))
    ext = lambda f: sum(f(P(t["i"], t["d"] + k) for k in range(1, AFTER + 1)) / P(t["i"], t["d"]) - 1 for t in s_ok) / len(s_ok) * 100   # noqa: E731
    hi_after, lo_after = ext(max), ext(min)
    c4 = Q("매도한 종목은¶뒤에 어떻게 됐나?", "매도한 종목이 더 상승" if ps[-1] > pb[-1] else "매수한 종목이 더 상승", [
        (T("매도 후 · 매수 후 3개월 수익률 (단위 : %)") + line4, "html"),
        ("row", "매도 후 3개월 동안 상승한 종목", f"{len(s_ok)}건 중 {up_after}건", ""),
        vbars("매도 후 3개월 동안의 종가, 매도가 대비 평균 (단위 : %)", [("가장 높았던\n종가", hi_after, None), ("3개월 후\n종가", ps[-1], MAIN), ("가장 낮았던\n종가", lo_after, None)]),
        (T("매도 이유 유형") + pie_w, "html"),
        say(f"매도한 종목은 3개월 후 평균 {B(f'{ps[-1]:+.1f}%')}, 새로 매수한 종목은 3개월 후 평균 {B(f'{pb[-1]:+.1f}%')}였어요. 매도 {len(s_ok)}건 중 {up_after}건이 매도 후 3개월 동안 상승했어요. "
            f"매도 후 3개월 동안 가장 많이 상승한 유형은 {B(w_hi[0])}({after(w_hi[2]):+.1f}%)였어요.")],
           opened=False, tone="up" if pb[-1] > ps[-1] else "down" if ps[-1] > pb[-1] else "neutral")   # 새로 매수한 종목이 매도한 종목보다 더 상승 = 좋은 쪽

    # 5) 어떤 이유로 매수했나 — 갈래마다 건수 · 수익 난 비율
    bs = [(nm, sum(x["basis"] == nm and x["g"] > 0 for x in buys), sum(x["basis"] == nm for x in buys)) for nm in BASIS]
    most = max(bs, key=lambda x: x[2])
    have = [x for x in bs if x[2]]
    best, worst = max(have, key=lambda x: x[1] / x[2]), min(have, key=lambda x: x[1] / x[2])
    c5 = Q("주로 어떤 이유로 매수했나?", most[0], [
        vbars("이유 유형 (단위 : 건)", [(nm.replace(" ", "\n", 1), t, MAIN) for nm, h, t in bs], fmt=lambda v: f"{v:.0f}건", signed=False),
        vbars("이유 유형별 수익 난 비율 (단위 : %)", [(nm.replace(" ", "\n", 1), pc(h, t), MAIN) for nm, h, t in bs], fmt=lambda v: f"{v:.0f}%", signed=False),
        say(f"가장 자주 고른 이유는 {B(most[0])}({most[2]}건)이에요. 수익 난 비율이 가장 높은 유형은 {B(best[0])}({pc(best[1], best[2])}%), "
            f"가장 낮은 유형은 {B(worst[0])}({pc(worst[1], worst[2])}%)였어요.")])


    # ── 12-19 더한 질문 카드 (처음엔 접힘) ──
    QC = lambda *a, **k: Q(*a, opened=False, **k)   # noqa: E731
    # 6) 재료 방향 — 산 날 · 판 날과 그 앞 거래일(이틀, 12-19 확정)에 그 종목에 나온 재료의 방향과 같은 쪽이었나. 평가하지 않고 횟수만 가른다(`운 · 실력` 말 쓰지 않음, 12-19 사용자)
    R2 = random.Random(77)   # 목업 = 거래마다 그날 재료 방향을 정해 둔 예시 값. 실제 = 그 종목 재료 줄의 방향 라벨(산 날과 그 앞 거래일)
    kinds = ["재료 방향대로", "내 판단으로", "재료가 갈린 날", "재료가 없던 날"]
    mb = R2.choices(kinds, weights=[46, 22, 12, 20], k=len(buys))
    msl = R2.choices(kinds, weights=[30, 34, 10, 26], k=len(sells))
    sm, ot = mb.count(kinds[0]), mb.count(kinds[1])
    c6 = QC("재료 방향대로 매수했나,¶내 판단으로 매수했나?", kinds[0] if sm > ot else kinds[1] if ot > sm else "비슷함", [
        gbars("거래한 날과 그 앞 거래일에 나온 재료의 방향 (단위 : %)",
              [(k.replace("재료 ", "재료\n").replace("내 판단", "내\n판단"), [pc(mb.count(k), len(buys)), pc(msl.count(k), len(sells))]) for k in kinds],
              [(f"매수 {len(buys)}건", MAIN), (f"매도 {len(sells)}건", TEAL)], fmt=lambda v: f"{v:.0f}%", signed=False),
        ("재료 방향대로 = 상승 재료가 나온 날 매수 · 하락 재료가 나온 날 매도, 내 판단으로 = 그 반대", "note"),
        say(f"매수 {len(buys)}건 중 {B(f'{sm}건')}은 재료 방향대로, {B(f'{ot}건')}은 내 판단으로 매수했어요. "
            f"매도 {len(sells)}건 중 {B(f'{msl.count(kinds[0])}건')}은 재료 방향대로, {B(f'{msl.count(kinds[1])}건')}은 내 판단으로 매도했어요.")])

    # 7) 지수에 넣었다면 — 매수일마다 같은 금액을 지수에 넣은 나 (목업 지수 = 가짜 종목 24개 평균)
    idx = lambda d: sum(P(i, d) / P(i, 0) for i in S["ix"]) / len(S["ix"])   # noqa: E731 — 그 시장 종목 평균(미국 = S&P 500 · 한국 = 코스피 자리)
    put = sum(b["amt"] for b in buys)
    mine = sum(b["amt"] * (1 + b["g"]) for b in buys) / put * 100 - 100
    asidx = sum(b["amt"] * idx(DAYS) / idx(b["d"]) for b in buys) / put * 100 - 100
    d7 = mine - asidx
    NUMS["c7"] = (mine, asidx, d7)
    c7 = QC("지수에 넣었다면 어땠나?", f"{abs(d7):.1f}%p {'높음' if d7 >= 0 else '낮음'}", [
        vbars("올해 매수한 종목의 수익률 (단위 : %)", [(f"올해 매수한 종목\n({len(buys)}건)", mine, MAIN), (f"{IXN}에\n넣었다면", asidx, CMP)]),
        ({"all": "지수에 넣었다면 = 매수일마다 같은 금액을 미국 종목은 S&P 500, 한국 종목은 코스피에 넣은 값 · 매도한 종목은 매도일까지", "us": "지수에 넣었다면 = 매수일마다 같은 금액을 S&P 500에 넣은 값 · 매도한 종목은 매도일까지", "kr": "지수에 넣었다면 = 매수일마다 같은 금액을 코스피에 넣은 값 · 매도한 종목은 매도일까지"}[mkt], "note"),
        say(f"올해 매수한 종목의 수익률은 {B(f'{mine:+.1f}%')}예요. 같은 날 같은 금액을 {IXN}에 넣었다면 {B(f'{asidx:+.1f}%')}였어요.")],
        tone="up" if d7 > 0 else "down" if d7 < 0 else "neutral")

    # 8) 수익은 몇 종목에서 — 종목마다 수익금(판 것 + 가진 것), 가장 큰 한 종목을 뺀 나
    gain = {}
    for x in sells:
        gain[x["i"]] = gain.get(x["i"], 0) + x["amt"] - x["amt"] / (1 + x["g"])
    for i, h in S["hold"].items():
        gain[i] = gain.get(i, 0) + h["q"] * (P(i, DAYS) - h["avg"])
    tot_g, top_g = sum(gain.values()), max(gain.values())
    plus = sorted((v for v in gain.values() if v > 0), reverse=True)
    sgn_won = lambda v: ("+" if v > 0 else "-" if v < 0 else "") + won(v)   # noqa: E731
    # 말풍선 속 수익금 = 수익률과 같게 삼각형 + 증감 색(이익 빨강 · 손실 파랑, 12-19 사용자)
    sgn_won = lambda v: (won(v) if round(v / 10_000) == 0 else   # noqa: E731
                         f'<span style="color:{dk.UP if v > 0 else dk.DOWN};white-space:nowrap;">{dk.tri_span(v > 0, 16)}{won(v)}</span>')
    c8 = QC("수익은 몇 종목에서 나왔나?", f"수익 종목 {len(plus)}개", [
        (C.chart_card(f"종목마다 올해 수익금 (단위 : 만원) · {len(gain)}종목", [(NM(i), [round(v / 10_000)]) for i, v in sorted(gain.items(), key=lambda kv: kv[1])],
                      [C.sign_bg], [C.sign_fg], [], fmt=lambda v: f"{v:+,.0f}".replace("-", "−")), "html"),
        vbars("올해 수익금 (단위 : 만원)", [("전체", round(tot_g / 10_000), MAIN), ("가장 큰 종목\n뺀 수익금", round((tot_g - top_g) / 10_000), CMP)],
              fmt=lambda v: f"{v:+,.0f}".replace("-", "−")),
        say(f"수익금이 가장 큰 한 종목이 {B(sgn_won(top_g))}을 벌었어요. 그 종목을 빼면 올해 수익금은 {B(sgn_won(tot_g - top_g))}이에요.")])

    # 9) 수익 난 거래 · 손실 난 거래의 횟수와 크기
    aw = sum(x["g"] for x in win) / len(win) * 100 if win else 0
    al = sum(x["g"] for x in lose) / len(lose) * 100 if lose else 0
    c9 = QC("수익 난 거래와 손실 난 거래,¶횟수와 크기는?", f"{pc(len(win), len(sells))}%가 수익", [
        (T("매도한 종목 가운데 수익을 낸 비율") + two_rings([("수익을 내고 매도한 종목", len(win), len(sells)), ("손실을 보고 매도한 종목", len(lose), len(sells))], ""), "html"),
        vbars("매도한 종목의 평균 수익률 (단위 : %)", [(f"수익 내고 매도\n{len(win)}건", aw, None), (f"손실 보고 매도\n{len(lose)}건", al, None)]),
        say(f"매도 {len(sells)}건 중 {B(f'{len(win)}건')}이 수익이었어요. 수익을 낸 거래는 평균 {B(f'{aw:+.1f}%')}, 손실을 본 거래는 평균 {B(f'{al:+.1f}%')}였어요.")])

    # 10) 상승한 뒤에 매수하나, 하락한 뒤에 매수하나 — 매수 전 20거래일 등락
    bu, bd = [x for x in buys if x["mom"] > 0], [x for x in buys if x["mom"] <= 0]
    wr = lambda xs: f"{sum(x['g'] > 0 for x in xs)}건 수익({pc(sum(x['g'] > 0 for x in xs), len(xs))}%)" if xs else ""   # noqa: E731
    pie_m = pie_block([("상승한 뒤에 매수한 종목", len(bu), dk.CHART_MAIN), ("하락한 뒤에 매수한 종목", len(bd), dk.CHART_SERIES[1])], f"{len(buys)}건", "매수",
                         extra={"상승한 뒤에 매수한 종목": wr(bu), "하락한 뒤에 매수한 종목": wr(bd)}, pct_first=True)
    am = sum(x["mom"] for x in buys) / len(buys) * 100
    c10 = QC("상승한 뒤에 매수하나,¶하락한 뒤에 매수하나?", "상승한 뒤" if len(bu) > len(bd) else "하락한 뒤" if len(bd) > len(bu) else "비슷함", [
        (T("매수 전 20거래일 동안의 주가 방향") + pie_m, "html"),
        ("row", "매수 전 20거래일 등락", f"{am:+.1f}%", f"매수 {len(buys)}건 평균"),
        (T("매수 후 3개월 수익률 (단위 : %)") + dk.trend_card("", lb, [("상승한 뒤에 매수한 종목", path([x for x in bu if x["d"] + AFTER <= DAYS]), MAIN, "solid"),
                                                          ("하락한 뒤에 매수한 종목", path([x for x in bd if x["d"] + AFTER <= DAYS]), TEAL, "solid")], lambda v: f"{v:+.1f}%", marks=(20, 40)), "html"),
        say(f"매수 {len(buys)}건 중 {B(f'{len(bu)}건')}은 20거래일 동안 상승한 종목, {B(f'{len(bd)}건')}은 하락한 종목이었어요.")])

    # 11) 거래 방식 — 축 넷마다 내 자리와 회원 가운데 값. 이름 넷 = 우리가 지은 것(12-19 확정): 한 달 거래 횟수 × 상승한 뒤에 매수한 비율, 가르는 선 = 회원 가운데 값
    hv = sorted((h["q"] * P(i, DAYS) for i, h in S["hold"].items()), reverse=True)
    top_w = pc(hv[0], sum(hv)) if hv else 0
    per_m = round(sum(cnt) / 12)
    hold_d = round(sum(cal(x["held"]) for x in sells) / len(sells))
    up_w = pc(len(bu), len(buys))
    # 회원 가운데 값과 견준 막대 = 미국 증시 리포트 `업종의 움직임` 줄 막대 꼴(dk.bar_row → 카드 안 구분선 줄), 항목마다 나(주황) · 회원 가운데(회색) 두 줄 + 뜻 (12-19 사용자)
    # (이름, 뜻 줄, 내 값, 회원 평균, 내 값 글자, 왼쪽 보조 줄, 표시 아래 값) — 뜻 줄 = 이름만으로 알 수 있으면 없음 (12-19 사용자)
    AX = [("한 달 거래 횟수", "", per_m, med[0], f"{per_m}번", "회원 평균 거래 횟수", f"{med[0]}번"),
          ("평균 보유 기간", "", hold_d, med[1], f"{hold_d}일", "회원 평균 보유 기간", f"{med[1]}일"),
          ("한 종목 비중", "", top_w, med[2], f"{top_w}%", "회원 평균 비중", f"{med[2]}%"),
          ("상승한 뒤 매수", "", up_w, med[3], f"{up_w}%", "회원 평균 비중", f"{med[3]}%")]

    def ax_rows():
        return flat_bars([(nm, v, vt, lt, (mid, mt)) + ((mean,) if mean else ()) for nm, mean, v, mid, vt, lt, mt in AX])

    def axis(name, lo, hi, v, mid, vt, mt):
        x = max(4, min(96, round(v / (2 * mid) * 100)))
        return (f'<div style="padding:12px 12px 10px;background:#fff;border:1px solid #E2E8F0;border-radius:10px;margin:0 0 6px;">'
                f'<div style="display:flex;justify-content:space-between;gap:8px;font-size:15px;line-height:22px;color:#111;"><b>{esc(name)}</b>'
                f'<span style="font-family:var(--num);white-space:nowrap;"><b>{vt}</b> <span style="font-size:13px;color:#6B7280;">회원 가운데 {mt}</span></span></div>'
                f'<div style="position:relative;height:16px;margin:8px 0 4px;"><i style="position:absolute;left:0;right:0;top:7px;height:2px;background:#E2E8F0;"></i>'
                f'<i style="position:absolute;left:50%;top:2px;width:2px;height:12px;margin-left:-1px;background:#94A3B8;"></i>'
                f'<i style="position:absolute;left:{x}%;top:2px;width:12px;height:12px;margin-left:-6px;border-radius:50%;background:{dk.CHART_MAIN};"></i></div>'
                f'<div style="display:flex;justify-content:space-between;font-size:13px;line-height:19px;color:#6B7280;"><span>{esc(lo)}</span><span>{esc(hi)}</span></div></div>')
    often, chase = per_m >= med[0], up_w >= med[3]
    kind_nm = KIND_NM[(often, chase)]
    split_kind = bool(mkt == "all" and mkinds)   # 합친 카드 = 넷 칸에 미국 · 한국 자리를 따로 찍음(같은 방식이면 한 칸에 둘)
    me_tags = {}
    if split_kind:
        me_tags.setdefault(mkinds["us"], []).append("미국")
        me_tags.setdefault(mkinds["kr"], []).append("한국")
    else:
        me_tags = {kind_nm: ["나"]}
    def kinds_grid():   # 이름 넷이 무엇인지 — 한 달 거래 횟수(회원 가운데 4번) × 상승한 뒤에 매수한 비율(50%) (12-19 사용자 `파도 타는 서퍼가 뭔지 알려 줘야`)
        cell = lambda nm, a, b, me, im: (f'<span style="display:flex;align-items:center;gap:12px;padding:10px 12px;border-radius:8px;background:#fff;'   # noqa: E731 — 내 스타일 = 테두리만(12-22 사용자 `배경 노랗게 하지 마`)
                                     f'border:{"2px solid " + MAIN if me else "1px solid #E2E8F0"};">'
                                     f'<img src="{KIND_IMG.format(im)}" alt="" width="58" height="58" style="flex:none;display:block;width:58px;height:58px;border-radius:0;">'   # 스타일 스티커 앞 · 글 뒤, 64 → 58px(12-22 사용자 `10% 작게`)(12-22 사용자 `한 줄에 한 카드씩`, 서퍼 · 항해사 = 하락이, 낚시꾼 · 농부 = 상승이)
                                     f'<span style="flex:1;min-width:0;"><b style="display:flex;align-items:center;flex-wrap:wrap;gap:4px;font-size:15px;line-height:22px;color:#111;word-break:keep-all;">{esc(nm)}'
                                     + "".join(f'<span style="flex:none;padding:0 6px;border-radius:9px;background:{MAIN};color:#fff;font-size:12px;line-height:18px;">{t}</span>' for t in (me or []))
                                     + f'</b><span style="display:block;margin-top:2px;font-size:13px;line-height:19px;color:#6B7280;word-break:keep-all;">{a} · {b}</span></span></span>')   # 설명 한 줄(12-22 사용자)
        g = [cell(nm, "자주 거래" if of else "가끔 거래", "상승한 뒤에 매수하는 편" if ch else "하락한 뒤에 매수하는 편", me_tags.get(nm), im)
             for nm, of, ch, im in (("파도 타는 서퍼", True, True, "mi_kind_surfer"), ("바쁜 낚시꾼", True, False, "mi_kind_fisher"),
                                    ("순풍 항해사", False, True, "mi_kind_sailor"), ("느긋한 농부", False, False, "mi_kind_farmer"))]
        often_t = f"미국 {MED['us'][0]}번 · 한국 {MED['kr'][0]}번" if split_kind else f"{med[0]}번"
        chase_t = f"미국 {MED['us'][3]}% · 한국 {MED['kr'][3]}%" if split_kind else f"{med[3]}%"
        tip = (f"거래 횟수와 매수 시점으로 나눈 네 가지 스타일입니다.\n· 자주 : 한 달 거래 횟수가 회원 평균({often_t}) 이상"
               f"\n· 상승한 뒤 : 매수한 종목 가운데 매수 전 20거래일 동안 상승한 종목의 비중이 회원 평균({chase_t}) 이상")   # 옛 아래 안내 줄 → 툴팁 (12-19 사용자)
        return (TT_TIP("거래 스타일", tip) + f'<span style="display:grid;grid-template-columns:1fr;gap:6px;">{"".join(g)}</span>', "html")
    c11 = Q("나는 어떤 방식으로 거래하나?", ("시장마다 다름" if mkinds["us"] != mkinds["kr"] else mkinds["us"]) if split_kind else kind_nm, [
        kinds_grid(),
        (TT_TIP("거래 습관", "회원 평균과 견준 내 거래 습관입니다.\n· 한 종목 비중 : 가장 많이 가진 한 종목의 평가 금액 비중\n· 상승한 뒤 매수 : 매수 전 20거래일 동안 상승한 종목의 비중\n· 세로 표시 : 회원 평균") + ax_rows(), "html"),
        say(f"한 달 {B(f'{per_m}번')} 거래하고, 매도한 종목은 평균 {B(f'{hold_d}일')} 보유했어요. 매수한 종목의 {B(f'{up_w}%')}는 20거래일 동안 상승한 종목이었어요.")])

    # 12) 추가 매수 — 가진 종목을 더 살 때 그 가격이 내 평균 매수가 아래였나 위였나, 갈래마다 뒤 3달
    # 목업 = 예시 기록(simulate)은 가진 종목을 더 사지 않아, 가지고 있던 기간 안에서 추가 매수 날을 따로 정해 둔 예시 값이다(위 거래 횟수에는 안 들어감). 실제 = 편집 칸 `추가 매수` 줄
    R3 = random.Random(31)
    adds, split = [], set()
    for bi, b in enumerate(buys):
        end = next((x["d"] for x in sells if x["i"] == b["i"] and x["d"] > b["d"]), DAYS)
        if end - b["d"] > 25 and R3.random() < 0.42:
            d = R3.randint(b["d"] + 5, min(end - 1, DAYS - AFTER)) if b["d"] + 5 <= min(end - 1, DAYS - AFTER) else None
            if d:
                split.add(bi)
                adds.append({"below": P(b["i"], d) < P(b["i"], b["d"]), "aft": P(b["i"], d + AFTER) / P(b["i"], d) - 1})
    lo_a, hi_a = [x for x in adds if x["below"]], [x for x in adds if not x["below"]]
    avg_a = lambda xs: sum(x["aft"] for x in xs) / len(xs) * 100 if xs else 0   # noqa: E731
    pie_a = pie_block([("하락한 종목을 추가 매수", len(lo_a), dk.CHART_SERIES[1]), ("상승한 종목을 추가 매수", len(hi_a), dk.CHART_MAIN)], f"{len(adds)}건", "추가 매수",
                         extra={"하락한 종목을 추가 매수": "평균 매수가보다 낮은 가격", "상승한 종목을 추가 매수": "평균 매수가보다 높은 가격"})
    c12 = QC("하락한 종목을 추가 매수하나,¶상승한 종목을 추가 매수하나?", "하락한 종목" if len(lo_a) > len(hi_a) else "상승한 종목" if len(hi_a) > len(lo_a) else "비슷함", [
        (T("추가 매수 가격이 내 평균 매수가보다 낮았나, 높았나") + pie_a, "html"),
        vbars("추가 매수 후 3개월 수익률 평균 (단위 : %)", [("낮은 가격에\n추가 매수", avg_a(lo_a), TEAL), ("높은 가격에\n추가 매수", avg_a(hi_a), MAIN)]),
        ("row", "분할 매수", f"{len(split)}건", f"올해 매수 {len(buys)}건 중 · 나머지 {len(buys) - len(split)}건은 한 번에 매수"),
        say(f"추가 매수 {len(adds)}건 중 {B(f'{len(lo_a)}건')}은 평균 매수가보다 낮은 가격에, {B(f'{len(hi_a)}건')}은 높은 가격에 추가 매수했어요. "
            f"3개월 후 수익률은 낮은 가격에 추가 매수한 쪽이 평균 {B(f'{avg_a(lo_a):+.1f}%')}, 높은 가격에 추가 매수한 쪽이 평균 {B(f'{avg_a(hi_a):+.1f}%')}였어요.")])

    # 13) 손실 난 종목을 얼마나 오래 들고 있나 — 지금 가진 종목: 손실 중인 종목이 손실로 지낸 날 수 대 수익 중인 종목의 보유 기간
    under, over = [], []
    for i, h in S["hold"].items():
        d0 = max(h["d"], 0)
        if P(i, DAYS) < h["avg"]:
            k = DAYS
            while k > d0 and P(i, k - 1) < h["avg"]:
                k -= 1
            under.append((cal(DAYS - k), cal(DAYS - d0), (P(i, DAYS) / h["avg"] - 1) * 100))
        else:
            over.append(cal(DAYS - d0))
    u_days = round(sum(x[0] for x in under) / len(under)) if under else 0
    u_hold = round(sum(x[1] for x in under) / len(under)) if under else 0
    o_hold = round(sum(over) / len(over)) if over else 0
    u_rate = sum(x[2] for x in under) / len(under) if under else 0
    c13 = QC("손실 난 종목을¶얼마나 오래 들고 있나?", f"평균 {u_days}일째 손실" if under else "손실 종목 없음", tone="down" if under else "neutral", lines=[
        vbars("평균 날 수 (단위 : 일)", [("손실로\n지낸 날", u_days, C.PASTEL_DN), ("손실 종목을\n가진 기간", u_hold, CMP),
                                     ("수익 종목을\n가진 기간", o_hold, C.PASTEL_UP), ("손실 보고\n매도한 종목", dl, CMP)], fmt=lambda v: f"{v:.0f}일", signed=False),
        ("row", "지금 손실 중인 종목", f"{len(under)}개", f"평균 수익률 {u_rate:+.1f}%" if under else ""),
        ("row", "지금 수익 중인 종목", f"{len(over)}개", ""),
        ("손실로 지낸 날 = 종가가 평균 매수가 아래로 내려간 뒤 이어진 날", "note"),
        say(f"지금 가진 {len(under) + len(over)}종목 중 {B(f'{len(under)}개')}가 손실 중이에요. 손실 중인 종목은 평균 {B(f'{u_days}일')}째 평균 매수가 아래에 있어요."
            if under else f"지금 가진 {len(over)}종목은 모두 수익 중이에요.")])

    # ── 12-19 선별표 A 로 더한 카드 다섯 (처음엔 접힘) ──
    US = S["us"]
    # 14) 미국 · 한국 — 시장마다 수익금 · 매수한 종목 수익률 대 같은 날 그 시장 지수(목업 지수 = 그 시장 가짜 종목 평균)
    def mk(is_us):
        ks = [i for i in range(S["n"]) if US[i] == is_us]
        ix = lambda d: sum(P(i, d) / P(i, 0) for i in ks) / len(ks)   # noqa: E731
        bb = [b for b in buys if US[b["i"]] == is_us]
        amt = sum(b["amt"] for b in bb)
        mine_r = sum(b["amt"] * (1 + b["g"]) for b in bb) / amt * 100 - 100 if amt else 0
        ix_r = sum(b["amt"] * ix(DAYS) / ix(b["d"]) for b in bb) / amt * 100 - 100 if amt else 0
        return sum(v for i, v in gain.items() if US[i] == is_us), mine_r, ix_r, len(bb)
    g_us, r_us, x_us, n_us = mk(True)
    g_kr, r_kr, x_kr, n_kr = mk(False)
    c14 = QC("미국과 한국, 어느 쪽에서¶더 벌었나?", "미국 종목" if g_us > g_kr else "한국 종목" if g_kr > g_us else "비슷함", [
        vbars("올해 수익금 (단위 : 만원)", [(f"미국 종목\n({n_us}건)", round(g_us / 10_000), None), (f"한국 종목\n({n_kr}건)", round(g_kr / 10_000), None)],
              fmt=lambda v: f"{v:+,.0f}".replace("-", "−")),
        gbars("매수한 종목의 수익률과 같은 날 지수 (단위 : %)", [("미국\n(S&P 500)", [r_us, x_us]), ("한국\n(코스피)", [r_kr, x_kr])],
              [("매수한 종목", MAIN), ("지수", CMP)]),
        say(f"올해 수익금은 미국 종목 {B(sgn_won(g_us))}, 한국 종목 {B(sgn_won(g_kr))}이에요. "
            f"같은 날 같은 금액을 지수에 넣었다면 미국은 {B(f'{x_us:+.1f}%')}, 한국은 {B(f'{x_kr:+.1f}%')}였어요.")])

    # 15) 환율 몫 — 미국 종목 원화 수익률 = 달러 주가 몫 + 환율 몫. 목업 환율 = 정해 둔 예시 흐름(실제 = 그날 원 · 달러 환율)
    R4 = random.Random(55)
    fx = [1380.0]
    for _ in range(DAYS):
        fx.append(fx[-1] * (1 + R4.gauss(0.0002, 0.004)))
    ub = [b for b in buys if US[b["i"]]]
    u_end = lambda b: next((x["d"] for x in sells if x["i"] == b["i"] and x["d"] > b["d"]), DAYS)   # noqa: E731
    ua = sum(b["amt"] for b in ub) or 1   # 한국 종목 탭 = 미국 매수 없음(환율 카드는 안 보임)
    usd_r = sum(b["amt"] * b["g"] for b in ub) / ua * 100
    krw_r = sum(b["amt"] * ((1 + b["g"]) * fx[u_end(b)] / fx[b["d"]] - 1) for b in ub) / ua * 100
    fx_part = krw_r - usd_r
    fx_in = sum(b["amt"] * fx[b["d"]] for b in ub) / ua
    fx_out = sum(b["amt"] * fx[u_end(b)] for b in ub) / ua
    c15 = QC("미국 종목 수익 중¶환율의 수익은 얼마인가?", f"환율 수익 {fx_part:+.1f}%p", [
        vbars(f"미국 종목 수익률, 매수 {len(ub)}건 (단위 : %)", [("주가 수익\n(달러)", usd_r, None), ("환율 수익", fx_part, None), ("원화로 본\n수익률", krw_r, MAIN)]),
        (T("올해 원 · 달러 환율 (단위 : 원)") + dk.trend_card("", ["1월", "", "3월", "", "5월", "", "7월", "", "9월", "", "", "12월"],
                                                         [("원 · 달러 환율", [round(fx[d]) for d in ends], MAIN, "solid")], lambda v: f"{v:,.0f}", ends_only=True), "html"),
        ("row", "매수일 환율 평균", f"{fx_in:,.0f}원", f"매도일 · 오늘 평균 {fx_out:,.0f}원"),
        say(f"미국 종목 수익률 {B(f'{krw_r:+.1f}%')} 가운데 주가 수익은 {B(f'{usd_r:+.1f}%')}, 환율 수익은 {B(f'{fx_part:+.1f}%p')}예요.")],
        tone="up" if fx_part > 0 else "down" if fx_part < 0 else "neutral")

    # 16) 매도한 종목을 다시 사나 — 판 뒤 같은 종목을 재매수 가격 대 판 가격
    rb = []
    for x in sells:
        nb = next((b for b in buys if b["i"] == x["i"] and b["d"] > x["d"]), None)
        if nb:
            rb.append((P(x["i"], nb["d"]) / P(x["i"], x["d"]) - 1, cal(nb["d"] - x["d"])))
    dear = [r for r in rb if r[0] > 0]
    c16 = QC("매도한 종목을 재매수하나?¶더 비싸게 재매수하나?", f"{len(rb)}번 재매수" if rb else "재매수한 종목 없음", [
        vbars("재매수 가격, 매도가 대비 (단위 : 건)", [(nm, sum(lo <= r[0] * 100 < hi for r in rb), C.PASTEL_DN if hi <= 0 else C.PASTEL_UP)
                                                   for nm, lo, hi in (("10% 넘게\n싸게", -1e9, -10), ("0 ~ 10%\n싸게", -10, 0), ("0 ~ 10%\n비싸게", 0, 10),
                                                                      ("10 ~ 20%\n비싸게", 10, 20), ("20% 넘게\n비싸게", 20, 1e9))],
              fmt=lambda v: f"{v:.0f}건", signed=False),
        ("row", "매도 후 같은 종목을 재매수한 거래", f"{len(rb)}건", f"매도 {len(sells)}건 중"),
        ("row", "재매수 가격", f"{sum(r[0] for r in rb) / len(rb) * 100:+.1f}%" if rb else "", "매도가 대비 · 평균"),
        ("row", "재매수까지", f"평균 {round(sum(r[1] for r in rb) / len(rb))}일" if rb else "", ""),
        say(f"매도한 종목 가운데 {B(f'{len(rb)}건')}을 재매수했어요. 그중 {B(f'{len(dear)}건')}은 매도가보다 비싸게 재매수했어요." if rb
            else "매도한 종목을 재매수한 거래는 없어요.")])

    # 17) 한 종목 · 한 업종에 몰려 있나 — 지금 가진 종목의 평가 금액 비중. 비교 = 회원 평균(거래 방식 카드와 같은 값). 목업 업종 = 가짜 종목마다 정해 둔 예시
    hs = [h for h in SAMPLE_HOLD if mkt == "all" or h[2] == (mkt == "us")]   # 목업 = 예시 보유 종목(더 보기를 보이려고 15종목)
    hw = {nm: v for nm, _, _, v, _ in hs}
    tk = {nm: t for nm, _, _, _, t in hs}   # 이름 앞 로고(dk.ticker_logo)
    tw = sum(hw.values())
    sw = {}
    for nm, sec, _, v, _ in hs:
        sw[sec] = sw.get(sec, 0) + v
    s_ord = sorted(sw.items(), key=lambda kv: -kv[1])
    scol = [dk.CHART_MAIN, dk.CHART_SERIES[1], dk.CHART_SERIES[2], "#94A3B8", "#F9A8D4", "#CBD5E1"]
    pie_s = pie_block([(nm, round(v / 10_000), scol[k]) for k, (nm, v) in enumerate(s_ord)], f"{len(hw)}종목", "", unit="만원", below=True)
    for nm, v in s_ord:   # 범례 금액 = `1억 2,300만원` 꼴
        pie_s = pie_s.replace(f">{round(v / 10_000)}만원", f">{won(v)}", 1)
    top_s = pc(s_ord[0][1], tw)
    c17 = QC("한 종목 · 한 업종에¶얼마나 몰려 있나?", f"{s_ord[0][0]} {top_s}%", [
        (T("지금 가진 종목의 업종 비중 (평가 금액)") + pie_s, "html"),
        hbars("종목마다 비중 (평가 금액)", [(dk.ticker_logo(tk[nm], 20) + esc(nm), v / tw, round(v / tw * 100)) for nm, v in sorted(hw.items(), key=lambda kv: -kv[1])], more=5, first=10),
        gbars("가장 큰 한 업종 · 한 종목의 비중 (단위 : %)", [(f"가장 큰 한 업종\n({s_ord[0][0]})", [top_s, med[4]]), ("가장 큰\n한 종목", [pc(max(hw.values()), tw), med[2]])],
              [("나", MAIN), ("회원 평균", CMP)], fmt=lambda v: f"{v:.0f}%", signed=False),
        say(f"지금 가진 {len(hw)}종목 가운데 {B(s_ord[0][0])} 업종이 {B(f'{top_s}%')}, 가장 큰 한 종목이 {B(f'{pc(max(hw.values()), tw)}%')}예요.")])

    # 18) 지수가 크게 하락한 날 — 올해 지수가 가장 많이 하락한 5일(기준선을 두지 않고 순서로 고름). 비교 = 그날 지수 · 그날 내 매수 · 매도(31번)
    ixd = [0.0] + [idx(d) / idx(d - 1) - 1 for d in range(1, DAYS + 1)]
    worst = sorted(range(1, DAYS + 1), key=lambda d: ixd[d])[:5]
    rd = S["RD"]
    more_dn = sum(rd[d] < ixd[d] for d in worst)
    nb_w, ns_w = sum(b["d"] in worst for b in buys), sum(x["d"] in worst for x in sells)
    NUMS["c18"] = (more_dn, nb_w, ns_w)
    md = lambda d: f"{mon(d)}월 {((d - 1) % 20) * 3 // 2 + 1}일"   # noqa: E731 — 목업 거래일 → 날짜(예시)
    c18 = QC("지수가 크게 하락한 날,¶내 종목은 얼마나 하락했나?", f"5일 중 {more_dn}일 더 하락", [
        gbars("올해 지수가 가장 많이 하락한 5일 (단위 : %)", [(md(d), [rd[d] * 100, ixd[d] * 100]) for d in sorted(worst)], [("내 종목", MAIN), (IXN, CMP)]),
        ("row", "그 5일에 한 거래", f"매수 {nb_w}번 · 매도 {ns_w}번", ""),
        say(f"{IXN}{'가' if IXN == '지수' else '가' if IXN == '코스피' else '이'} 가장 많이 하락한 5일 중 {B(f'{more_dn}일')}은 내 종목이 {IXN}보다 더 하락했어요. 그 5일 동안 {B(f'매수 {nb_w}번')}, {B(f'매도 {ns_w}번')} 했어요.")],
        tone="down" if more_dn > 2 else "up")
    tri = dk.fix_colons   # 카드 안 `+5.0%` → 삼각형 + 증감 색(그래프 안은 그대로) — 12-19 확정
    # 하위 탭 넷(12-19 사용자) — 묶음 = 기획 문서 질문 갈래(성과 · 사는 습관 · 파는 습관 · 구성), 탭마다 첫 카드 = 그 묶음의 바탕 질문
    # 하위 탭 넷(12-19 사용자) — 묶음 = 기획 문서 질문 갈래(성과 · 사는 습관 · 파는 습관 · 구성), 탭마다 첫 카드 = 그 묶음의 바탕 질문
    # `미국과 한국` = 전체 탭에서만 · `환율 몫` = 전체 · 미국 종목 탭에서만
    GROUPS = [("수익", [c1, c7, c8, c9] + ([c14] if mkt == "all" else []) + ([c15] if mkt != "kr" else [])),
              ("매수", [c5, c10, c12, c6]),
              ("매도", [c3, c4, c16, c13]),
              ("거래 방식", [c11, c2, c17, c18])]
    tab_html = lambda nm, cs: tri("".join(cs)).replace(SAY_DEF, UP_IMG.format(SAY_IMG[nm])).replace(SAY_DEF_DN, DN_IMG.format(SAY_IMG[nm]))   # noqa: E731
    if spec:
        return {"spec": SPEC, "nums": NUMS, "Q": Q, "groups": [(nm, [H2T[c] for c in cs]) for nm, cs in GROUPS]}
    if not tabs:
        return "".join(tab_html(nm, cs) for nm, cs in GROUPS)
    # 셋째 줄 탭 = 보유 종목 `매수 · 매도 · 수익률` 과 같은 맨 아래 탭 꼴(회색 바탕 작은 알약, subtabs switch) (12-19 사용자)
    return tabs(f"ira{mkt}", [(nm, tab_html(nm, cs)) for nm, cs in GROUPS], top=12, switch=True)


MKT_ONLY = {"지수에 넣었다면 어땠나?", "지수가 크게 하락한 날,¶내 종목은 얼마나 하락했나?"}   # 지수가 시장마다 달라(S&P 500 · 코스피) 전체 칸 없음
NO_SW = {"미국과 한국, 어느 쪽에서¶더 벌었나?", "미국 종목 수익 중¶환율의 수익은 얼마인가?"}   # 이미 시장을 갈라 보이거나 미국만 — 스위치 없음
MK_NM = {"all": "전체", "us": "미국", "kr": "한국"}
MK_BTN = "display:inline-flex;align-items:center;padding:3px 10px;border-radius:8px;font-size:13px;line-height:19px;font-weight:700;white-space:nowrap;cursor:pointer;font-family:inherit;"
MK_JS = ("<script>(function(){if(window.__mk)return;window.__mk=1;document.addEventListener('click',function(e){var b=e.target.closest('[data-mk]');if(!b)return;"
         "var v=b.getAttribute('data-mk'),g=v.split(':')[0];document.querySelectorAll('[data-mkp^=\"'+g+':\"]').forEach(function(p){p.hidden=p.getAttribute('data-mkp')!==v;});});})();</script>")


def mk_btns(key, ks, on):
    """그래프 안 시장 버튼 — 실적 탭 `분기 이익률` 버튼 꼴(흰 작은 외곽선 버튼 · 오른쪽 정렬, render_html.line_tabs). 고른 버튼 = 실적 탭 `매출총이익률` 을 눌렀을 때 색(노란 주황 테두리 · 글자 · 연한 바탕, 12-19 사용자).
    그래프마다 따로 — 누른 그래프와 바로 아래 근거 줄만 바뀜."""
    return "".join(f'<button type="button" data-mk="{key}:{k}" aria-pressed="{"true" if k == on else "false"}" style="{MK_BTN}'
                   + (f"padding:2px 9px;border:2px solid {dk.CHART_SERIES[0]};color:{dk.tone_text(dk.CHART_SERIES[0])};background:#fff;" if k == on else "border:1px solid #D5DAE0;color:#111;background:#fff;")   # 고른 버튼 = 흰 바탕 · 테두리 2px(12-22 사용자 `흰색 · 테두리 1.5`, 정수 px 로 2), 테두리 굵어진 만큼 안쪽 여백 -1
                   + f'">{MK_NM[k]}</button>' for k in ks)


def mk_inject(h, btns):
    """그래프 한 칸(제목 + 흰 상자)의 흰 상자 맨 위 오른쪽에 버튼 줄. 흰 상자가 바로 없으면(거래 방식 넷 · 내 자리) 제목 줄 오른쪽."""
    TT = dk.CHART_TITLE_M
    i = h.find(TT)
    if i < 0:
        return h
    depth, j = 1, i + len(TT)
    while depth:   # 제목 span 의 짝 닫는 태그(제목 안 툴팁 span 을 건너뜀)
        o, c = h.find("<span", j), h.find("</span>", j)
        if o != -1 and o < c:
            depth, j = depth + 1, o + 5
        else:
            depth, j = depth - 1, c + 7
    row = f'<span style="display:flex;justify-content:flex-end;flex-wrap:wrap;gap:6px;padding:10px 10px 2px;">{btns}</span>'
    m = re.search(r'<(span|div)((?: data-[a-z-]+(?:="[^"]*")?)*) style="([^"]*background:#fff;border:1px solid #E2E8F0;[^"]*)">', h[j:j + 600])
    if m and m.start() < 80 and not m.group(3).startswith("padding:12px 12px 10px"):   # 내 자리 막대 넷 = 상자가 여럿 → 제목 줄 오른쪽
        k0, k1 = j + m.start(), j + m.end()
        st = m.group(3)
        if "display:flex" in st:   # 원형 · 고리 = 가로로 놓인 상자 → 흰 상자를 한 겹 더 씌워 버튼 줄을 위에
            st2 = re.sub(r"background:#fff;border:1px solid #E2E8F0;border-radius:\d+px;", "", st)
            st2 = re.sub(r"padding:\d+px", "padding:27px", st2, count=1)   # 버튼 아래 +15 (12-19 사용자)
            return (h[:k0] + '<div style="background:#fff;border:1px solid #E2E8F0;border-radius:10px;">' + row
                    + f'<{m.group(1)}{m.group(2)} style="{st2}">' + h[k1:] + "</div>")
        return h[:k1] + row + h[k1:]
    title = h[i:j].replace("margin:0 0 4px;", "margin:0;", 1)
    gap_b = 9 if "mi_kind_" in h[j:j + 3000] else 4   # 거래 방식 넷 = 버튼 줄 아래 +5(12-22 사용자)
    return h[:i] + f'<span style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin:0 0 {gap_b}px;">{title}<span style="display:flex;gap:6px;">{btns}</span></span>' + h[j:]


def merged_cards(VW, kinds, tabs):
    """시장 탭 없이 카드 하나에 — 그래프 상자 안 버튼 `전체 · 미국 · 한국` 을 누르면 그 그래프와 바로 아래 근거 줄만 그 시장 것으로 바뀜(말풍선 = 전체 기준, 12-19 사용자 `하나의 그래프에`)
    (12-19 사용자 `실적 탭 분기 이익률처럼 그래프 안에 버튼`). 하위 탭 = 수익 · 매수 · 매도 · 거래 방식."""
    R = {k: _cards(v, tabs, kinds, spec=True) for k, v in VW.items()}
    Q, A = R["all"]["Q"], R["all"]["spec"]
    UL = "<ul style='margin:-9px 0;padding:0;list-style:none;'>"
    MARK = "@@MKT_SW@@"
    TT = dk.CHART_TITLE_M
    n = 0
    is_say = lambda t: isinstance(t, tuple) and len(t) == 2 and t[1] == "html" and t[0].startswith('<div data-say="1"')   # noqa: E731
    is_ch = lambda t: isinstance(t, tuple) and len(t) == 2 and t[1] == "html" and TT in t[0]   # noqa: E731
    B = lambda t: f"<b>{t}</b>"   # noqa: E731

    def segs(lines):
        """말풍선을 뺀 줄을 묶음으로 — 그래프 하나 + 바로 아래 근거 줄 · 안내(시장 버튼이 함께 바꾸는 단위)."""
        out = []
        for t in lines:
            if is_say(t):
                continue
            if is_ch(t) or not out or not is_ch(out[-1][0]):
                out.append([t])
            else:
                out[-1].append(t)
        return out

    def card(title):
        nonlocal n
        a = A[title]
        if title in NO_SW:
            return Q(title, a["ans"], a["lines"], opened=a["opened"], tone=a["tone"])
        ks = ("us", "kr") if title in MKT_ONLY else ("all", "us", "kr")
        ans, tone = a["ans"], a["tone"]
        if title == "지수에 넣었다면 어땠나?":
            du, dkr = R["us"]["nums"]["c7"][2], R["kr"]["nums"]["c7"][2]
            ans = f"미국 {'높음' if du >= 0 else '낮음'} · 한국 {'높음' if dkr >= 0 else '낮음'}"
            tone = "up" if du > 0 and dkr > 0 else "down" if du < 0 and dkr < 0 else "neutral"
        if title.startswith("지수가 크게 하락한 날"):
            au, ak = R["us"]["nums"]["c18"][0], R["kr"]["nums"]["c18"][0]
            ans = f"미국 {au}일 · 한국 {ak}일"
            tone = "down" if au + ak > 5 else "up"
        n += 1
        say0 = [t for t in a["lines"] if is_say(t)]   # 말풍선 = 전체 기준 그대로(그래프마다 시장을 바꾸므로)
        if title == "지수에 넣었다면 어땠나?":
            (mu, xu, _), (mk_, xk, _) = R["us"]["nums"]["c7"], R["kr"]["nums"]["c7"]
            say0 = [(says(f"올해 매수한 종목의 수익률은 미국 종목 {B(f'{mu:+.1f}%')}, 한국 종목 {B(f'{mk_:+.1f}%')}예요. "
                          f"같은 날 같은 금액을 S&P 500에 넣었다면 {B(f'{xu:+.1f}%')}, 코스피에 넣었다면 {B(f'{xk:+.1f}%')}였어요."), "html")]
        if title.startswith("지수가 크게 하락한 날"):
            say0 = [(says(f"올해 지수가 가장 많이 하락한 5일 가운데 내 종목이 지수보다 더 하락한 날은 미국 종목 {B(f'{au}일')}(S&P 500과 견줌), "
                          f"한국 종목 {B(f'{ak}일')}(코스피와 견줌)이에요."), "html")]
        SG = {k: segs(R[k]["spec"][title]["lines"]) for k in ks if title in R[k]["spec"]}
        base = SG[ks[0]]
        assert all(len(v) == len(base) for v in SG.values()), title
        outl = list(say0)
        marks = {}
        for i, seg in enumerate(base):
            if not is_ch(seg[0]):
                outl += seg
                continue
            key = f"irc{n}g{i}"
            panes = ""
            for k in ks:
                lines = [(mk_inject(SG[k][i][0][0], mk_btns(key, ks, k)), "html")] + SG[k][i][1:]
                h = Q(title, ans, lines, tone=tone)
                panes += (f'<div data-mkp="{key}:{k}"{"" if k == ks[0] else " hidden"}><ul style="margin:0;padding:0;list-style:none;">'
                          + h[h.index(UL) + len(UL):h.rindex("</ul></div>")] + "</ul></div>")
            line_top = bool(i) and any(isinstance(t, tuple) and t[0] == "row" for t in base[i - 1])   # 앞 묶음이 근거 줄로 끝나면 위 구분선
            mk = f"{MARK}{n}g{i}@"
            marks[mk] = (line_top, panes)
            outl.append((mk, "html"))
        h = Q(title, ans, outl, opened=a["opened"], tone=tone)
        sep = dk.darken(dk.lighten(dk.lighten(MF.cards.CARD_DIR[{"up": "positive", "down": "negative"}.get(tone, "neutral")][1]), 0.3), 0.02)
        for mk, (lt, panes) in marks.items():
            h, cnt = re.subn(r'<li style="list-style:none;margin:[^"]*">' + re.escape(mk) + "</li>",
                             lambda _: f'<li style="list-style:none;margin:{"9px" if lt else "0"} 0 0;{"border-top:1px solid " + sep + ";" if lt else ""}">{panes}</li>', h)
            assert cnt == 1, (title, mk)
        return h

    tri = dk.fix_colons
    out = [(nm, tri("".join(card(t) for t in ts)).replace(SAY_DEF, UP_IMG.format(SAY_IMG[nm])).replace(SAY_DEF_DN, DN_IMG.format(SAY_IMG[nm]))) for nm, ts in R["all"]["groups"]]
    return MK_JS + MORE_JS + tabs("ira", out, top=16)


SAMPLE_HOLD = [   # 지금 가진 종목 예시 — 이름 · 업종 · 미국인가 · 평가 금액(원) · 티커(로고). `종목마다 비중` 더 보기를 보이려고 15종목(미국 5 · 한국 10)
    ("엔비디아", "반도체", True, 92_000_000, "NVDA"), ("애플", "인터넷", True, 61_000_000, "AAPL"), ("마이크로소프트", "인터넷", True, 48_000_000, "MSFT"),
    ("테슬라", "자동차", True, 35_000_000, "TSLA"), ("아마존", "인터넷", True, 27_000_000, "AMZN"),
    ("삼성전자", "반도체", False, 84_000_000, "005930.KS"), ("SK하이닉스", "반도체", False, 66_000_000, "000660.KS"), ("현대차", "자동차", False, 41_000_000, "005380.KS"),
    ("KB금융", "은행", False, 33_000_000, "105560.KS"), ("셀트리온", "바이오", False, 30_000_000, "068270.KS"), ("네이버", "인터넷", False, 24_000_000, "035420.KS"),
    ("기아", "자동차", False, 21_000_000, "000270.KS"), ("LG에너지솔루션", "2차전지", False, 18_000_000, "373220.KS"), ("카카오", "인터넷", False, 12_000_000, "035720.KS"),
    ("삼성바이오로직스", "바이오", False, 9_000_000, "207940.KS")]
MORE_JS = ("<style>[data-more-next][data-open] .acc-chev{transform:rotate(180deg);}</style>"
           "<script>(function(){if(window.__more5)return;window.__more5=1;document.addEventListener('click',function(e){var b=e.target.closest('[data-more-next]');if(!b)return;"
           "var p=b.parentElement,all=[].filter.call(p.children,function(c){return c.hasAttribute('data-more-chunk');}),lab=b.querySelector('[data-more-label]');"
           "if(b.hasAttribute('data-open')){all.forEach(function(c){c.hidden=true;});b.removeAttribute('data-open');lab.textContent='종목 '+all[0].children.length+'개 더 보기';"
           "var t=p.getBoundingClientRect().top;if(t<0)window.scrollBy(0,t-80);return;}"
           "var cs=all.filter(function(c){return c.hidden;});if(!cs.length)return;cs[0].hidden=false;"
           "if(cs.length<2){b.setAttribute('data-open','');lab.textContent='접기';return;}lab.textContent='종목 '+cs[1].children.length+'개 더 보기';});})();</script>")
# 더 보기 = 누를 때마다 다음 묶음(5개) · 다 펼치면 `접기`(화살표 위로) → 처음 10개로 (12-19 사용자)


FIRST_OPEN = ("<script>(function(){document.addEventListener('click',function(e){var b=e.target.closest('[data-sub^=\"ira\"]');if(!b)return;"
              "setTimeout(function(){var p=document.querySelector('[data-subp=\"'+b.getAttribute('data-sub')+'\"]');if(!p)return;"
              "p.querySelectorAll('details[data-acc]').forEach(function(d,i){var top=!d.parentElement.closest('details');if(top)d.open=(i===0);});},0);});})();</script>")   # 탭을 누를 때마다 첫 카드만 열림 (12-19 사용자)


def body(who=None, hold=False, tabs=None):
    """hold = MY `투자 분석` 탭(보유 종목 편집의 추가 매수 · 매도 기록에서 셈) — 공개 스위치 없음(이 브라우저에만 저장), 낱말만 보유 종목 쪽으로 바꾼다.
    who = 다른 회원 성적표로 그릴 때 맨 위에 둘 회원 카드 HTML (12-19 사용자 — 순위 줄의 별명을 누르면 열리는 화면).
    내 성적표에만 `성적표 공개` 스위치를 두고, 다른 회원 성적표에서는 `내 수익률` 을 `수익률` 로 적는다.
    tabs = 탭 부품(mock_my_page.subtabs) — 하위 탭 `수익 · 매수 · 매도 · 거래 방식`, 카드 안 스위치 `전체 · 미국 · 한국` (12-19 사용자)."""
    S = pick()
    VW = {"all": view(S), "us": view(S, True), "kr": view(S, False)}
    kinds = {"us": trade_kind(VW["us"]), "kr": trade_kind(VW["kr"])}
    cards = PIE_MOTION + FIRST_OPEN + (merged_cards(VW, kinds, tabs) if tabs else market_cards(VW["all"], None, kinds))
    share = ('<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;margin:0 0 14px;padding:12px 14px;border:1px solid #E2E8F0;border-radius:10px;background:#fff;">'
             '<span style="min-width:0;"><b style="display:block;font-size:16px;line-height:24px;color:#111;">성적표 공개</b>'
             '<small style="display:block;font-size:13px;line-height:19px;color:#6B7280;">켜면 내 프로필에서 다른 회원도 봅니다</small></span>'
             '<button type="button" role="switch" aria-checked="false" aria-label="성적표 공개" data-ir-sw style="flex:none;position:relative;width:48px;height:28px;padding:0;border:0;border-radius:14px;background:#CBD5E1;cursor:pointer;">'
             '<i style="position:absolute;left:3px;top:3px;width:22px;height:22px;border-radius:50%;background:#fff;transition:left .15s;"></i></button></div>'
             "<script>(function(){var s=document.querySelector('[data-ir-sw]');if(!s)return;s.addEventListener('click',function(){var on=s.getAttribute('aria-checked')!=='true';"
             "s.setAttribute('aria-checked',on);s.style.background=on?'#111':'#CBD5E1';s.firstChild.style.left=on?'23px':'3px';});})();</script>")
    head = ""   # 맨 위 말풍선 지움 (12-19 사용자) — 하위 탭이 1단 탭 바로 아래
    if hold:   # 보유 종목 = 현금을 적지 않는다 → 기준 = 올해 첫날 적어 둔 종목의 평가 금액, 판 금액은 그대로 둔 셈
        # 목업 안내 상자 없음 — 실제 화면 그대로 (예시 = 거래 100번 기록, 보유 종목 탭의 예시와 다른 기록)
        out = head + cards
        for a, b in (("가진 종목과 현금을", "적어 둔 종목을"), ("가진 종목을", "적어 둔 종목을"), ("가진 미국 종목을", "적어 둔 미국 종목을"), ("가진 한국 종목을", "적어 둔 한국 종목을"), ("평균 모의투자 금액", "평균 보유 금액")):
            out = out.replace(a, b)
        return out
    if who:   # 회원 카드 → 본문 (목업 안내 상자 없음 — 실제 화면 그대로, 12-19 사용자)
        return (who + head + cards).replace("내 수익률", "수익률")
    return share + head + cards   # 목업 안내 상자 없음 — 실제 화면 그대로 (12-19 사용자)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    S = pick()
    print(len(S["buys"]), len(S["sells"]), S["pgr"], round(S["V"][-1] / START - 1, 3), round(S["H"][-1] / START - 1, 3), won(S["cost"]))
