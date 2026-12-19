"""모의투자 `성적표` 탭 목업 — 수익이 났는지가 아니라 어떻게 거래했는지를 거래 기록에서 센다.

    mock_my_page.py 가 불러 쓴다 → output/mock_my-page-invest-report.html (모의투자 페이지 + `성적표` 탭)

꼴 = 전망 시나리오 성적표와 같은 부품(회색 질문 카드 · 파이 · 선 그래프 · 캐릭터 한마디).
예시 = 올해 100번 거래한 회원 — 정해진 씨앗으로 만든 가짜 가격 · 가짜 거래 기록이고, 화면의 숫자는 전부 그 기록에서 센다.
질문 카드 다섯:
  가만히 있었다면 어땠나?            비교 대상 = 올해 첫날 가진 종목 · 현금을 그대로 둔 나
  얼마나 자주 사고팔았나?            비교 대상 = 내 지난 달들
  수익 난 종목 · 손실 난 종목 어느 쪽을 먼저 팔았나?   비교 대상 = 두 비율끼리(판 날마다 수익 중 · 손실 중이던 종목 가운데 판 비율)
  판 종목은 뒤에 어떻게 됐나?      비교 대상 = 판 종목 대 새로 산 종목(판 날 · 산 날 = 0)
  어떤 이유로 샀나?                  비교 대상 = 갈래끼리(주문 창에서 이유 갈래를 고른다고 놓은 예시)
상승이 한마디 = 기록에서 보이는 것까지만(종목 · 거래 권유 없음). 계산은 브라우저 몫(인터넷 · AI 0).
"""
import os
import random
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
    for d in range(1, DAYS + 1):
        before = list(hold.items())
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
                else:
                    pg, pl = pg + up, pl + (not up)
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
            hold[i] = {"q": amt / P(i, d), "avg": P(i, d), "d": d, "basis": basis}
            buys.append({"d": d, "i": i, "amt": amt, "basis": basis, "mom": P(i, d) / P(i, d - PRE) - 1})
        V.append(cash + sum(h["q"] * P(i, d) for i, h in hold.items()))
        Hs.append(cash0 + sum(h["q"] * P(i, d) for i, h in first.items()))
    tax = max(0.0, us_gain - 2_500_000) * 0.22   # 미국 주식 양도세(기본 공제 250만원 · 22%)
    for b in buys:   # 산 건의 지금 결과 = 판 건은 판 날, 가진 건은 마지막 날
        s = next((s for s in sells if s["i"] == b["i"] and s["d"] > b["d"]), None)
        b["g"] = (P(b["i"], s["d"]) if s else P(b["i"], DAYS)) / P(b["i"], b["d"]) - 1
    return {"P": P, "buys": buys, "sells": sells, "cost": cost + tax, "V": V, "H": Hs, "pgr": (rg, pg, rl, pl), "hold": hold, "n": n}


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


UP_IMG = "../../comments/output/stickers/c_up_book.webp"   # 책 읽는 상승이(댓글 스티커 사본, 자산 대장 `차트 책 읽기 · 공부`)


def says(text):
    """카드 끝 상승이 한마디 — 흰 말풍선(외곽선) + 오른쪽 꼬리, 캐릭터는 오른쪽. 기록에서 보이는 것까지만(종목 · 거래 권유 없음)."""
    return (f'<div style="display:flex;align-items:center;gap:12px;margin:10px 0 0;">'
            f'<div style="position:relative;flex:1;min-width:0;padding:8px 12px;border-radius:10px;background:#fff;border:1px solid #E2E8F0;font-size:15px;line-height:23px;color:#111;word-break:keep-all;">'
            f'<span aria-hidden="true" style="position:absolute;right:-6px;top:50%;margin-top:-5px;width:10px;height:10px;background:#fff;border-top:1px solid #E2E8F0;border-right:1px solid #E2E8F0;transform:rotate(45deg);"></span>'
            f'<span style="position:relative;display:block;">{text}</span></div>'
            f'<img src="{UP_IMG}" alt="상승이" width="44" height="44" style="flex:none;display:block;width:44px;height:44px;"></div>')


def top_bubble(line1, line2):
    """맨 위 상승이 말풍선 — 연한 회색 바탕 + 오른쪽 꼬리, 캐릭터는 오른쪽(전망 성적표 말풍선을 좌우로 뒤집은 꼴)."""
    return (f'<div style="display:flex;align-items:center;gap:10px;margin:0 0 16px;">'
            f'<div style="position:relative;flex:1;min-width:0;padding:10px 14px;border-radius:12px;background:#F1F5F9;color:#111;font-size:16px;line-height:24px;">'
            f'<span aria-hidden="true" style="position:absolute;right:-6px;top:50%;margin-top:-6px;width:12px;height:12px;background:#F1F5F9;transform:rotate(45deg);"></span>'
            f'<span style="position:relative;display:block;">{line1}</span><span style="position:relative;display:block;font-weight:700;">{line2}</span></div>'
            f'<img src="{UP_IMG}" alt="상승이" width="56" height="56" style="flex:none;display:block;width:56px;height:56px;"></div>')


def two_rings(items, word):
    """작은 고리 나란히 — items = [(이름, 판 수, 전체)]. 고리 = 판 비율, 아래 = 이름 · n번 중 m번."""
    cells = ""
    for nm, h, t in items:
        rate = round(h / t * 100) if t else 0
        cells += (f'<div style="flex:1 1 0;min-width:0;text-align:center;"><span style="display:inline-block;">'
                  f'{MF.donut([("판 것", h, dk.CHART_MAIN), ("둔 것", t - h, "#E2E8F0")], f"{rate}%", size=84, w=12)}</span>'
                  f'<span style="display:block;margin-top:6px;font-size:14px;line-height:20px;font-weight:700;color:#111;word-break:keep-all;">{esc(nm)}</span>'
                  f'<span style="display:block;font-family:var(--num);font-size:13px;line-height:19px;color:#6B7280;">{t}번 중 {h}번 {word}</span></div>')
    return f'<div style="display:flex;gap:6px;padding:14px 8px 12px;background:#fff;border:1px solid #E2E8F0;border-radius:10px;">{cells}</div>'


def body(who=None, hold=False):
    """hold = MY `투자 분석` 탭(보유 종목 편집의 추가 매수 · 매도 기록에서 셈) — 공개 스위치 없음(이 브라우저에만 저장), 낱말만 보유 종목 쪽으로 바꾼다.
    who = 다른 회원 성적표로 그릴 때 맨 위에 둘 회원 카드 HTML (12-19 사용자 — 순위 줄의 별명을 누르면 열리는 화면).
    내 성적표에만 `성적표 공개` 스위치를 두고, 다른 회원 성적표에서는 `내 수익률` 을 `수익률` 로 적는다."""
    S = pick()
    P, buys, sells, V, H = S["P"], S["buys"], S["sells"], S["V"], S["H"]
    pc = lambda a, b: round(a / b * 100) if b else 0   # noqa: E731
    B = lambda t: f"<b>{t}</b>"   # noqa: E731
    T = lambda t: f'{dk.CHART_TITLE_M}{esc(t)}</span>'   # noqa: E731
    # tone = 답의 방향: "up" 좋은 쪽 = 상승 색 카드 · "down" 나쁜 쪽 = 하락 색 카드 · 방향이 없는 답(횟수 · 갈래 이름) = 회색 카드
    Q = lambda title, ans, lines, opened=True, tone="neutral": (   # noqa: E731
        f'<div style="margin:0 0 10px;">{MF.cards.question_card(title, ans, {"up": "positive", "down": "negative"}.get(tone, "neutral"), {"up": dk.UP, "down": dk.DOWN}.get(tone, "#111"), lines, opened=opened)}</div>')
    # 말풍선 속 수익률 = 부호 대신 삼각형(옆 숫자 높이의 80%, dk.tri_span) + 증감 색
    sgn = lambda v, px=16: (f"{abs(v):.1f}%" if round(v, 1) == 0 else   # noqa: E731
                            f'<span style="color:{dk.UP if v > 0 else dk.DOWN};white-space:nowrap;">{dk.tri_span(v > 0, px)}{abs(v):.1f}%</span>')
    say = lambda t: (says(t), "html")   # noqa: E731
    mon = lambda d: min(12, 1 + (d - 1) // 20)   # noqa: E731 — 거래일 → 달
    ends = [min(DAYS, m * 20) for m in range(1, 13)]

    # 1) 가만히 있었다면 — 내 수익률 vs 올해 첫날 그대로 둔 나
    me = [round((V[d] / START - 1) * 100, 1) for d in ends]
    still = [round((H[d] / START - 1) * 100, 1) for d in ends]
    diff = round(me[-1] - still[-1], 1)
    line1 = dk.trend_card("", ["1월", "", "3월", "", "5월", "", "7월", "", "9월", "", "", "12월"], [("내 수익률", me, dk.CHART_MAIN, "solid"), ("가만히 있었다면", still, dk.CHART_CMP, "dash")],
                          lambda v: f"{v:+.1f}%", ends_only=True)
    c1 = Q("가만히 있었다면 어땠나?", f"{abs(diff):.1f}%p {'높음' if diff >= 0 else '낮음'}", [
        ("row", "올해 내 수익률", f"{me[-1]:+.1f}%", ""),
        ("row", "가만히 있었다면", f"{still[-1]:+.1f}%", "올해 첫날 가진 종목과 현금을 그대로 둔 값"),
        (T("올해 수익률 흐름 (단위 : %)") + line1, "html"),
        say(f"올해 {len(buys) + len(sells)}번 거래한 수익률은 {B(f'{me[-1]:+.1f}%')}예요. 올해 첫날 가진 종목을 그대로 뒀다면 {B(f'{still[-1]:+.1f}%')}였어요.")],
           tone="up" if diff > 0 else "down" if diff < 0 else "neutral")

    # 2) 얼마나 자주 — 달마다 거래 횟수 · 보유 기간 · 비용
    cnt = [sum(mon(t["d"]) == m for t in buys + sells) for m in range(1, 13)]
    line2 = dk.trend_card("", [f"{m}월" for m in range(1, 13)], [("한 달 거래 횟수", cnt, dk.CHART_MAIN, "solid")], lambda v: f"{v:.0f}")
    cal = lambda td: round(td * 7 / 5)   # noqa: E731 — 거래일 → 달력 날짜
    cut = [("1주 이내", lambda x: x <= 7), ("1달 이내", lambda x: 7 < x <= 30), ("3달 이내", lambda x: 30 < x <= 90), ("3달 넘게", lambda x: x > 90)]
    hcol = [dk.CHART_MAIN, dk.CHART_SERIES[1], dk.CHART_SERIES[2], "#94A3B8"]
    pie_hold = MF.pie_block([(nm, sum(f(cal(s["held"])) for s in sells), hcol[i]) for i, (nm, f) in enumerate(cut)], f"{len(sells)}건", "판 종목")
    moved = sum(t["amt"] for t in buys + sells)
    avg_v = sum(V) / len(V)
    busy = max(range(12), key=lambda k: cnt[k])
    c2 = Q("얼마나 자주 사고팔았나?", f"한 달 {round(sum(cnt) / 12)}번", [
        ("row", "올해 거래", f"{len(buys) + len(sells)}번", f"매수 {len(buys)}번 · 매도 {len(sells)}번"),
        (T("달마다 거래 횟수 (단위 : 번)") + line2, "html"),
        (T("판 종목을 들고 있던 기간") + pie_hold, "html"),
        ("row", "올해 사고판 금액", won(moved), f"평균 모의투자 금액의 {moved / avg_v:.1f}배"),
        ("row", "올해 낸 수수료 · 세금", won(S["cost"]), f"평균 모의투자 금액의 {S['cost'] / avg_v * 100:.1f}%"),
        say(f"거래가 가장 많았던 달은 {B(f'{busy + 1}월')}({cnt[busy]}번)이에요. 올해 낸 수수료 · 세금은 {B(won(S['cost']))}이에요.")])

    # 3) 수익 난 종목 · 손실 난 종목 — 판 날마다 수익 중 · 손실 중이던 종목 가운데 판 비율
    rg, pg, rl, pl = S["pgr"]
    win = [s for s in sells if s["g"] > 0]
    lose = [s for s in sells if s["g"] <= 0]
    dw = round(sum(cal(s["held"]) for s in win) / len(win)) if win else 0
    dl = round(sum(cal(s["held"]) for s in lose) / len(lose)) if lose else 0
    a, b = pc(rg, rg + pg), pc(rl, rl + pl)
    c3 = Q("수익 난 종목과 손실 난 종목, 어느 쪽을 먼저 팔았나?", "수익 난 종목" if a > b else "손실 난 종목" if b > a else "비슷함", [
        (T("종목을 판 날, 가지고 있던 종목 가운데 판 비율") + two_rings([("수익 중이던 종목", rg, rg + pg), ("손실 중이던 종목", rl, rl + pl)], "팜"), "html"),
        ("row", "수익을 내고 판 종목", f"평균 {dw}일 보유", f"{len(win)}건"),
        ("row", "손실을 보고 판 종목", f"평균 {dl}일 보유", f"{len(lose)}건"),
        ("미국 증권사 1만 계좌 기록(1987 ~ 1993년)에서는 수익 중이던 종목을 판 비율이 14.8%, 손실 중이던 종목은 9.8%였습니다. (Odean, 1998)", "note"),
        say(f"수익 중이던 종목은 {B(f'{a}%')}, 손실 중이던 종목은 {B(f'{b}%')} 팔았어요. 수익을 내고 판 종목은 평균 {dw}일, 손실을 보고 판 종목은 평균 {dl}일 들고 있었어요.")])

    # 4) 판 뒤 — 판 종목 vs 새로 산 종목, 뒤 60거래일(3달)
    path = lambda xs: [round(sum(P(t["i"], t["d"] + k) / P(t["i"], t["d"]) - 1 for t in xs) / len(xs) * 100, 1) for k in range(AFTER + 1)]   # noqa: E731
    s_ok = [s for s in sells if s["d"] + AFTER <= DAYS]
    b_ok = [x for x in buys if x["d"] + AFTER <= DAYS]
    ps, pb = path(s_ok), path(b_ok)
    lb = [""] * (AFTER + 1)
    lb[0], lb[20], lb[40], lb[60] = "0", "1달 뒤", "2달 뒤", "3달 뒤"
    line4 = dk.trend_card("", lb, [("판 종목 (판 날 = 0)", ps, dk.CHART_MAIN, "solid"), ("새로 산 종목 (산 날 = 0)", pb, dk.CHART_SERIES[1], "solid")], lambda v: f"{v:+.1f}%")
    up_after = sum(P(s["i"], s["d"] + AFTER) > P(s["i"], s["d"]) for s in s_ok)
    after = lambda xs: sum(P(t["i"], t["d"] + AFTER) / P(t["i"], t["d"]) - 1 for t in xs) / len(xs) * 100   # noqa: E731
    wcol = [dk.CHART_MAIN, dk.CHART_SERIES[1], dk.CHART_SERIES[2], "#94A3B8"]
    ws = [(nm, [s for s in sells if s["why"] == nm], [s for s in s_ok if s["why"] == nm]) for nm in SELL_WHY]
    pie_w = MF.pie_block([(nm, len(a), wcol[i]) for i, (nm, a, _) in enumerate(ws)], f"{len(sells)}건", "매도",
                         extra={nm: f"3달 뒤 평균 {after(ok):+.1f}%({len(ok)}건)" for nm, _, ok in ws if ok})
    w_hi = max((w for w in ws if w[2]), key=lambda w: after(w[2]))
    ext = lambda f: sum(f(P(t["i"], t["d"] + k) for k in range(1, AFTER + 1)) / P(t["i"], t["d"]) - 1 for t in s_ok) / len(s_ok) * 100   # noqa: E731
    hi_after, lo_after = ext(max), ext(min)
    c4 = Q("판 종목은 뒤에 어떻게 됐나?", "판 종목이 더 상승" if ps[-1] > pb[-1] else "산 종목이 더 상승", [
        (T("판 뒤 · 산 뒤 3달 수익률 (단위 : %)") + line4, "html"),
        ("row", "판 종목의 3달 뒤", f"{ps[-1]:+.1f}%", f"3달이 지난 매도 {len(s_ok)}건 평균"),
        ("row", "새로 산 종목의 3달 뒤", f"{pb[-1]:+.1f}%", f"3달이 지난 매수 {len(b_ok)}건 평균"),
        ("row", "판 뒤 3달 동안 상승한 종목", f"{len(s_ok)}건 중 {up_after}건", ""),
        ("row", "판 뒤 3달 가운데 가장 높았던 종가", f"{hi_after:+.1f}%", "판 가격 대비 · 평균"),
        ("row", "판 뒤 3달 가운데 가장 낮았던 종가", f"{lo_after:+.1f}%", "판 가격 대비 · 평균"),
        (T("팔 때 고른 이유의 갈래") + pie_w, "html"),
        ("미국 증권사 1만 계좌 기록(1987 ~ 1993년)에서는 새로 산 종목이 판 종목보다 다음 1년 동안 3.3%p 덜 상승했습니다. (Odean, 1999)", "note"),
        say(f"판 종목은 3달 뒤 평균 {B(f'{ps[-1]:+.1f}%')}, 새로 산 종목은 3달 뒤 평균 {B(f'{pb[-1]:+.1f}%')}였어요. 판 {len(s_ok)}건 중 {up_after}건이 판 뒤 3달 동안 상승했어요. "
            f"판 뒤 3달 동안 가장 많이 상승한 갈래는 {B(w_hi[0])}({after(w_hi[2]):+.1f}%)였어요.")],
           tone="up" if pb[-1] > ps[-1] else "down" if ps[-1] > pb[-1] else "neutral")   # 새로 산 종목이 판 종목보다 더 상승 = 좋은 쪽

    # 5) 어떤 이유로 샀나 — 갈래마다 건수 · 수익 난 비율
    bcol = [dk.CHART_MAIN, dk.CHART_SERIES[1], dk.CHART_SERIES[2], "#94A3B8", "#F9A8D4"]
    bs = [(nm, sum(x["basis"] == nm and x["g"] > 0 for x in buys), sum(x["basis"] == nm for x in buys)) for nm in BASIS]
    pie_b = MF.pie_block([(nm, t, bcol[i]) for i, (nm, h, t) in enumerate(bs)], f"{len(buys)}건", "매수",
                         extra={nm: f"{h}건 수익({pc(h, t)}%)" for nm, h, t in bs})
    most = max(bs, key=lambda x: x[2])
    have = [x for x in bs if x[2]]
    best, worst = max(have, key=lambda x: x[1] / x[2]), min(have, key=lambda x: x[1] / x[2])
    c5 = Q("어떤 이유로 샀나?", most[0], [
        (T("살 때 고른 이유의 갈래") + pie_b, "html"),
        say(f"가장 자주 고른 이유는 {B(most[0])}({most[2]}건)이에요. 수익 난 비율이 가장 높은 갈래는 {B(best[0])}({pc(best[1], best[2])}%), "
            f"가장 낮은 갈래는 {B(worst[0])}({pc(worst[1], worst[2])}%)였어요.")])


    # ── 12-19 더한 질문 카드 (처음엔 접힘) ──
    QC = lambda *a, **k: Q(*a, opened=False, **k)   # noqa: E731
    # 6) 재료 방향 — 산 날 · 판 날과 그 앞 거래일(이틀, 12-19 확정)에 그 종목에 나온 재료의 방향과 같은 쪽이었나. 평가하지 않고 횟수만 가른다(`운 · 실력` 말 쓰지 않음, 12-19 사용자)
    R2 = random.Random(77)   # 목업 = 거래마다 그날 재료 방향을 정해 둔 예시 값. 실제 = 그 종목 재료 줄의 방향 라벨(산 날과 그 앞 거래일)
    kinds = ["재료 방향대로", "내 판단으로", "재료가 갈린 날", "재료가 없던 날"]
    mcol = [dk.CHART_MAIN, dk.CHART_SERIES[1], dk.CHART_SERIES[2], "#94A3B8"]
    mb = R2.choices(kinds, weights=[46, 22, 12, 20], k=len(buys))
    msl = R2.choices(kinds, weights=[30, 34, 10, 26], k=len(sells))
    cnt_k = lambda xs: [(k, xs.count(k), mcol[i]) for i, k in enumerate(kinds)]   # noqa: E731
    pie_mb = MF.pie_block(cnt_k(mb), f"{len(buys)}건", "매수", extra={kinds[0]: "상승 재료가 나온 날 매수", kinds[1]: "하락 재료가 나온 날 매수", kinds[2]: "상승 · 하락 재료가 함께 나온 날"})
    pie_ms = MF.pie_block(cnt_k(msl), f"{len(sells)}건", "매도", extra={kinds[0]: "하락 재료가 나온 날 매도", kinds[1]: "상승 재료가 나온 날 매도", kinds[2]: "상승 · 하락 재료가 함께 나온 날"})
    sm, ot = mb.count(kinds[0]), mb.count(kinds[1])
    c6 = QC("재료 방향대로 샀나, 내 판단으로 샀나?", kinds[0] if sm > ot else kinds[1] if ot > sm else "비슷함", [
        (T("산 날과 그 앞 거래일에 나온 재료의 방향") + pie_mb, "html"),
        (T("판 날과 그 앞 거래일에 나온 재료의 방향") + pie_ms, "html"),
        say(f"매수 {len(buys)}건 중 {B(f'{sm}건')}은 재료 방향대로, {B(f'{ot}건')}은 내 판단으로 샀어요. "
            f"매도 {len(sells)}건 중 {B(f'{msl.count(kinds[0])}건')}은 재료 방향대로, {B(f'{msl.count(kinds[1])}건')}은 내 판단으로 팔았어요.")])

    # 7) 지수에 넣었다면 — 산 날마다 같은 금액을 지수에 넣은 나 (목업 지수 = 가짜 종목 24개 평균)
    idx = lambda d: sum(P(i, d) / P(i, 0) for i in range(S["n"])) / S["n"]   # noqa: E731
    put = sum(b["amt"] for b in buys)
    mine = sum(b["amt"] * (1 + b["g"]) for b in buys) / put * 100 - 100
    asidx = sum(b["amt"] * idx(DAYS) / idx(b["d"]) for b in buys) / put * 100 - 100
    d7 = mine - asidx
    c7 = QC("지수에 넣었다면 어땠나?", f"{abs(d7):.1f}%p {'높음' if d7 >= 0 else '낮음'}", [
        ("row", "올해 산 종목의 수익률", f"{mine:+.1f}%", f"매수 {len(buys)}건 · 판 종목은 판 날까지"),
        ("row", "지수에 넣었다면", f"{asidx:+.1f}%", "산 날마다 같은 금액을 미국 종목은 S&P 500, 한국 종목은 코스피에 넣은 값"),
        say(f"올해 산 종목의 수익률은 {B(f'{mine:+.1f}%')}예요. 같은 날 같은 금액을 지수에 넣었다면 {B(f'{asidx:+.1f}%')}였어요.")],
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
    c8 = QC("수익은 몇 종목에서 나왔나?", f"수익 종목 {len(plus)}개", [
        ("row", "올해 수익금", sgn_won(tot_g), f"사고판 종목 {len(gain)}개 · 판 종목 + 가진 종목"),
        ("row", "수익금이 가장 큰 한 종목", sgn_won(top_g), ""),
        ("row", "그 종목을 뺀 수익금", sgn_won(tot_g - top_g), ""),
        ("row", "수익 난 종목 · 손실 난 종목", f"{len(plus)}개 · {len(gain) - len(plus)}개", ""),
        say(f"수익금이 가장 큰 한 종목이 {B(sgn_won(top_g))}을 벌었어요. 그 종목을 빼면 올해 수익금은 {B(sgn_won(tot_g - top_g))}이에요.")])

    # 9) 수익 난 거래 · 손실 난 거래의 횟수와 크기
    aw = sum(x["g"] for x in win) / len(win) * 100 if win else 0
    al = sum(x["g"] for x in lose) / len(lose) * 100 if lose else 0
    c9 = QC("수익 난 거래와 손실 난 거래, 횟수와 크기는?", f"{pc(len(win), len(sells))}%가 수익", [
        (T("판 종목 가운데 수익을 낸 비율") + two_rings([("수익을 내고 판 종목", len(win), len(sells)), ("손실을 보고 판 종목", len(lose), len(sells))], ""), "html"),
        ("row", "수익을 내고 판 종목의 평균 수익률", f"{aw:+.1f}%", f"{len(win)}건"),
        ("row", "손실을 보고 판 종목의 평균 수익률", f"{al:+.1f}%", f"{len(lose)}건"),
        say(f"판 {len(sells)}건 중 {B(f'{len(win)}건')}이 수익이었어요. 수익을 낸 거래는 평균 {B(f'{aw:+.1f}%')}, 손실을 본 거래는 평균 {B(f'{al:+.1f}%')}였어요.")])

    # 10) 상승한 뒤에 사나, 하락한 뒤에 사나 — 사기 전 20거래일 등락
    bu, bd = [x for x in buys if x["mom"] > 0], [x for x in buys if x["mom"] <= 0]
    wr = lambda xs: f"{sum(x['g'] > 0 for x in xs)}건 수익({pc(sum(x['g'] > 0 for x in xs), len(xs))}%)" if xs else ""   # noqa: E731
    pie_m = MF.pie_block([("상승한 뒤에 산 종목", len(bu), dk.CHART_MAIN), ("하락한 뒤에 산 종목", len(bd), dk.CHART_SERIES[1])], f"{len(buys)}건", "매수",
                         extra={"상승한 뒤에 산 종목": wr(bu), "하락한 뒤에 산 종목": wr(bd)})
    am = sum(x["mom"] for x in buys) / len(buys) * 100
    c10 = QC("상승한 뒤에 사나, 하락한 뒤에 사나?", "상승한 뒤" if len(bu) > len(bd) else "하락한 뒤" if len(bd) > len(bu) else "비슷함", [
        (T("사기 전 20거래일 동안의 주가 방향") + pie_m, "html"),
        ("row", "사기 전 20거래일 등락", f"{am:+.1f}%", f"매수 {len(buys)}건 평균"),
        say(f"매수 {len(buys)}건 중 {B(f'{len(bu)}건')}은 20거래일 동안 상승한 종목, {B(f'{len(bd)}건')}은 하락한 종목이었어요.")])

    # 11) 거래 방식 — 축 넷마다 내 자리와 회원 가운데 값. 이름 넷 = 우리가 지은 것(12-19 확정): 한 달 거래 횟수 × 상승한 뒤에 산 비율, 가르는 선 = 회원 가운데 값
    hv = sorted((h["q"] * P(i, DAYS) for i, h in S["hold"].items()), reverse=True)
    top_w = pc(hv[0], sum(hv)) if hv else 0
    per_m = round(sum(cnt) / 12)
    hold_d = round(sum(cal(x["held"]) for x in sells) / len(sells))
    up_w = pc(len(bu), len(buys))
    AX = [("한 달 거래 횟수", "가끔", "자주", per_m, 4, f"{per_m}번", "4번"),
          ("판 종목을 들고 있던 기간", "짧게", "오래", hold_d, 62, f"{hold_d}일", "62일"),
          ("가장 큰 한 종목의 비중", "여러 종목에 나눔", "몇 종목에 모음", top_w, 31, f"{top_w}%", "31%"),
          ("상승한 뒤에 산 비율", "하락한 뒤에 삼", "상승한 뒤에 삼", up_w, 50, f"{up_w}%", "50%")]

    def axis(name, lo, hi, v, mid, vt, mt):
        x = max(4, min(96, round(v / (2 * mid) * 100)))
        return (f'<div style="padding:12px 12px 10px;background:#fff;border:1px solid #E2E8F0;border-radius:10px;margin:0 0 6px;">'
                f'<div style="display:flex;justify-content:space-between;gap:8px;font-size:15px;line-height:22px;color:#111;"><b>{esc(name)}</b>'
                f'<span style="font-family:var(--num);white-space:nowrap;"><b>{vt}</b> <span style="font-size:13px;color:#6B7280;">회원 가운데 {mt}</span></span></div>'
                f'<div style="position:relative;height:16px;margin:8px 0 4px;"><i style="position:absolute;left:0;right:0;top:7px;height:2px;background:#E2E8F0;"></i>'
                f'<i style="position:absolute;left:50%;top:2px;width:2px;height:12px;margin-left:-1px;background:#94A3B8;"></i>'
                f'<i style="position:absolute;left:{x}%;top:2px;width:12px;height:12px;margin-left:-6px;border-radius:50%;background:{dk.CHART_MAIN};"></i></div>'
                f'<div style="display:flex;justify-content:space-between;font-size:13px;line-height:19px;color:#6B7280;"><span>{esc(lo)}</span><span>{esc(hi)}</span></div></div>')
    often, chase = per_m >= 4, up_w >= 50
    kind_nm = {(True, True): "파도 타는 서퍼", (True, False): "바쁜 낚시꾼", (False, True): "순풍 항해사", (False, False): "느긋한 농부"}[(often, chase)]
    c11 = QC("나는 어떤 방식으로 거래하나?", kind_nm, [
        (T("내 자리(주황 점)와 회원 가운데 값(회색 선)") + "".join(axis(*a) for a in AX), "html"),
        say(f"한 달 {B(f'{per_m}번')} 거래하고, 판 종목은 평균 {B(f'{hold_d}일')} 들고 있었어요. 산 종목의 {B(f'{up_w}%')}는 20거래일 동안 상승한 종목이었어요.")])

    # 12) 추가 매수 — 가진 종목을 더 살 때 그 가격이 내 평균 매수가 아래였나 위였나, 갈래마다 뒤 3달
    # 목업 = 예시 기록(simulate)은 가진 종목을 더 사지 않아, 가지고 있던 기간 안에서 추가 매수 날을 따로 정해 둔 예시 값이다(위 거래 횟수에는 안 들어감). 실제 = 편집 칸 `추가 매수` 줄
    R3 = random.Random(31)
    adds = []
    for b in buys:
        end = next((x["d"] for x in sells if x["i"] == b["i"] and x["d"] > b["d"]), DAYS)
        if end - b["d"] > 25 and R3.random() < 0.42:
            d = R3.randint(b["d"] + 5, min(end - 1, DAYS - AFTER)) if b["d"] + 5 <= min(end - 1, DAYS - AFTER) else None
            if d:
                adds.append({"below": P(b["i"], d) < P(b["i"], b["d"]), "aft": P(b["i"], d + AFTER) / P(b["i"], d) - 1})
    lo_a, hi_a = [x for x in adds if x["below"]], [x for x in adds if not x["below"]]
    avg_a = lambda xs: sum(x["aft"] for x in xs) / len(xs) * 100 if xs else 0   # noqa: E731
    pie_a = MF.pie_block([("하락한 종목을 더 삼", len(lo_a), dk.CHART_SERIES[1]), ("상승한 종목을 더 삼", len(hi_a), dk.CHART_MAIN)], f"{len(adds)}건", "추가 매수",
                         extra={"하락한 종목을 더 삼": f"평균 매수가보다 낮은 가격 · 3달 뒤 평균 {avg_a(lo_a):+.1f}%", "상승한 종목을 더 삼": f"평균 매수가보다 높은 가격 · 3달 뒤 평균 {avg_a(hi_a):+.1f}%"})
    c12 = QC("하락한 종목을 더 사나, 상승한 종목을 더 사나?", "하락한 종목" if len(lo_a) > len(hi_a) else "상승한 종목" if len(hi_a) > len(lo_a) else "비슷함", [
        (T("추가 매수 가격이 내 평균 매수가보다 낮았나, 높았나") + pie_a, "html"),
        say(f"추가 매수 {len(adds)}건 중 {B(f'{len(lo_a)}건')}은 평균 매수가보다 낮은 가격에, {B(f'{len(hi_a)}건')}은 높은 가격에 샀어요. "
            f"3달 뒤 수익률은 낮은 가격에 산 쪽이 평균 {B(f'{avg_a(lo_a):+.1f}%')}, 높은 가격에 산 쪽이 평균 {B(f'{avg_a(hi_a):+.1f}%')}였어요.")])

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
    c13 = QC("손실 난 종목을 얼마나 오래 들고 있나?", f"평균 {u_days}일째 손실" if under else "손실 종목 없음", [
        ("row", "지금 손실 중인 종목", f"{len(under)}개", f"평균 수익률 {u_rate:+.1f}%" if under else ""),
        ("row", "손실로 지낸 날", f"평균 {u_days}일", "종가가 평균 매수가 아래로 내려간 뒤 이어진 날"),
        ("row", "손실 중인 종목을 가진 기간", f"평균 {u_hold}일", ""),
        ("row", "지금 수익 중인 종목", f"{len(over)}개", f"가진 기간 평균 {o_hold}일"),
        ("row", "손실을 보고 판 종목을 가졌던 기간", f"평균 {dl}일", f"올해 {len(lose)}건"),
        say(f"지금 가진 {len(under) + len(over)}종목 중 {B(f'{len(under)}개')}가 손실 중이에요. 손실 중인 종목은 평균 {B(f'{u_days}일')}째 평균 매수가 아래에 있어요."
            if under else f"지금 가진 {len(over)}종목은 모두 수익 중이에요.")])
    more = c7 + c8 + c9 + c10 + c12 + c13 + c6 + c11
    tri = dk.fix_colons   # 카드 안 `+5.0%` → 삼각형 + 증감 색(그래프 안은 그대로) — 12-19 확정
    nbox = '<div style="margin:0 0 14px;padding:12px 14px;border-radius:10px;background:#F8FAFC;border:1px dashed #CBD5E1;font-size:14px;line-height:21px;color:#475569;word-break:keep-all;">'
    note = (nbox + '<b style="display:block;color:#111;">목업 안내 · 예시 = 올해 100번 거래한 회원</b>'
            '다른 탭의 예시 회원(거래 8건)과 다른 사람입니다. 가격 · 거래는 만든 값이고, 숫자는 전부 거래 100번에서 센 값입니다. '
            '이유 갈래는 주문 창에서 고른 값입니다(매수 5갈래 · 매도 4갈래).</div>')
    share = ('<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;margin:0 0 14px;padding:12px 14px;border:1px solid #E2E8F0;border-radius:10px;background:#fff;">'
             '<span style="min-width:0;"><b style="display:block;font-size:16px;line-height:24px;color:#111;">성적표 공개</b>'
             '<small style="display:block;font-size:13px;line-height:19px;color:#6B7280;">켜면 내 프로필에서 다른 회원도 봅니다</small></span>'
             '<button type="button" role="switch" aria-checked="false" aria-label="성적표 공개" data-ir-sw style="flex:none;position:relative;width:48px;height:28px;padding:0;border:0;border-radius:14px;background:#CBD5E1;cursor:pointer;">'
             '<i style="position:absolute;left:3px;top:3px;width:22px;height:22px;border-radius:50%;background:#fff;transition:left .15s;"></i></button></div>'
             "<script>(function(){var s=document.querySelector('[data-ir-sw]');if(!s)return;s.addEventListener('click',function(){var on=s.getAttribute('aria-checked')!=='true';"
             "s.setAttribute('aria-checked',on);s.style.background=on?'#111':'#CBD5E1';s.firstChild.style.left=on?'23px':'3px';});})();</script>")
    head = top_bubble(f"올해 {len(buys) + len(sells)}번 거래했어요.", f"가만히 있었다면 수익률은 {sgn(still[-1])}예요.")
    if hold:   # 보유 종목 = 현금을 적지 않는다 → 기준 = 올해 첫날 적어 둔 종목의 평가 금액, 판 금액은 그대로 둔 셈
        # 목업 안내 상자 없음 — 실제 화면 그대로 (예시 = 거래 100번 기록, 보유 종목 탭의 예시와 다른 기록)
        out = head + tri(c1 + c2 + c3 + c4 + c5 + more)
        for a, b in (("가진 종목과 현금을", "적어 둔 종목을"), ("가진 종목을", "적어 둔 종목을"), ("평균 모의투자 금액", "평균 보유 금액")):
            out = out.replace(a, b)
        return out
    if who:   # 회원 카드 → 본문 (목업 안내 상자 없음 — 실제 화면 그대로, 12-19 사용자)
        return (who + head + tri(c1 + c2 + c3 + c4 + c5 + more)).replace("내 수익률", "수익률")
    return note + share + head + tri(c1 + c2 + c3 + c4 + c5 + more)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    S = pick()
    print(len(S["buys"]), len(S["sells"]), S["pgr"], round(S["V"][-1] / START - 1, 3), round(S["H"][-1] / START - 1, 3), won(S["cost"]))
