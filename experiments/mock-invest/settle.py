"""모의투자 정산 엔진 — 지갑 + 대기 주문 + 그날 종가 · 환율 → 기록 줄 + 새 지갑.

네트워크를 쓰지 않는다. 같은 입력이면 같은 결과가 나온다(캐릭터 실행과 회원 순위 다시 계산이 함께 부른다).
시장(kr · us)마다 그 시장 거래일에 한 번 `settle` 을 부른다. 같은 날 두 번 부르면 두 번째는 아무것도 하지 않는다.

비용 · 세금은 실제 조건 그대로, 확인하지 못한 값은 비용이 더 드는 쪽으로 둔다.
- 수수료: 한국 0.015% · 미국 0.25%(매수 · 매도 모두), 원 · 센트 단위 올림
- 증권거래세: 한국 매도 0.20%(상장지수펀드는 없음 — 매수 주문의 "etf" 표시를 보유 종목이 이어받는다)
- 환전: 기준 환율에 1% 를 얹는다(양쪽 모두)
- 미국 주식 양도세: 결제일(체결 뒤 미국 2거래일째)이 든 해로 모으고, 결제일 환율로 원화 환산, 선입선출,
  한 해 이익 − 250만 원의 22% 를 다음 해 5월 31일(쉬는 날이면 다음 거래일)에 원화로 낸다. 손실은 다음 해로 넘어가지 않는다.
  매매 수수료만 경비로 빼고 환전 비용은 빼지 않는다. 못 낸 세금에는 하루 0.022% 가 붙는다.
- 대출(신용융자 · 한국 종목만): 매수 금액의 60% 는 내 현금, 40% 까지 빌린다. 이자는 빌린 날수 구간의 율을 전체 기간에
  거슬러 적용(1 ~ 7일 5.4% · 8 ~ 15일 7.7% · 16 ~ 90일 8.5% · 그 뒤 9.1%), 매달 첫 거래일과 갚을 때 뗀다.
  담보 비율(원화 현금 + 한국 주식 평가 ÷ 빌린 돈)이 140% 아래면 담보 부족, 다음 거래일에도 아래면 강제 매도
  (수량은 종가의 70% 로 셈해 넉넉히 판다). 360일이 지나면 만기 상환. 다 팔고도 빚이 남으면 파산.
- 배당: 배당락일 전날 갖고 있던 수량 × 1주당 배당금에서 한국 15.4% · 미국 15% 를 떼고, 배당락일 30일 뒤 그 시장 첫 거래일에 입금(미국은 달러로).
- 상장폐지 · 명단에서 빠짐: 새 종가가 10거래일 이어서 없으면 마지막 종가로 현금 정산(수수료 · 거래세 없음, 미국 양도 손익은 매도와 같이 셈).
"""
import copy
import datetime as dt
import math
import os
import sys

FEE = {"kr": 0.00015, "us": 0.0025}
KR_SELL_TAX = 0.0020
FX_COST = 0.01
US_TAX_FREE = 2_500_000
US_TAX_RATE = 0.22
US_SETTLE_SESSIONS = 2
TAX_LATE_PER_DAY = 0.00022
LOAN_OWN = 0.60
LOAN_KEEP = 1.40
LOAN_MAX = 2_000_000_000
LOAN_DAYS = 360
LOAN_RATES = ((7, 0.054), (15, 0.077), (90, 0.085), (None, 0.091))
FORCED_PRICE = 0.70
SPLIT_GAP = 0.2
DIV_TAX = {"kr": 0.154, "us": 0.15}
DIV_PAY_DAYS = 30
DIV_KEEP_DAYS = 400     # 입금이 끝난 배당을 지갑에 두는 날수(같은 배당을 두 번 받지 않게)
GONE_SESSIONS = 10
GONE = ("상장폐지", "명단에서 빠짐")


def _calendar():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import market_calendar
    return market_calendar


def _days(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def _cent(x):
    return math.ceil(x * 100 - 1e-9) / 100


def _won(x):
    return math.ceil(x - 1e-9)


def new_wallet(wid, day, krw=1_000_000_000, credit=False):
    """빈 지갑. credit = 대출을 쓰는 지갑인지."""
    return {"id": wid, "start": day, "in": krw, "out": 0, "krw": krw, "usd": 0.0, "pos": {}, "orders": [],
            "loans": [], "tax": {"wait": [], "gain": {}, "paid": {}, "unpaid": 0, "unpaid_day": None},
            "divs": [], "call": None, "end": None, "done": {}, "seq": 0, "credit": credit}


def loan_total(w):
    return sum(l["amt"] for l in w["loans"])


def loan_rate(days):
    for top, rate in LOAN_RATES:
        if top is None or days <= top:
            return rate


def interest_owed(loan, day):
    """이 대출에 오늘까지 붙었는데 아직 안 뗀 이자."""
    d = max(1, _days(loan["day"], day))
    return max(0, _won(loan["amt"] * loan_rate(d) * d / 365) - loan["paid"])


def value(w, fx):
    """평가 값 묶음. equity = 내 돈(빌린 돈 · 못 낸 세금을 뺀 값)."""
    kr = sum(p["qty"] * p["last"] for p in w["pos"].values() if p["mkt"] == "kr")
    us = sum(p["qty"] * p["last"] for p in w["pos"].values() if p["mkt"] == "us")
    loan = loan_total(w)
    gross = kr + us * fx + w["krw"] + w["usd"] * fx
    equity = gross - loan - w["tax"]["unpaid"]
    tops = [p["qty"] * p["last"] * (fx if p["mkt"] == "us" else 1) for p in w["pos"].values()]
    return {"equity": round(equity), "kr": round(kr), "us": round(us, 2), "krw": round(w["krw"]),
            "usd": round(w["usd"], 2), "loan": round(loan), "fx": fx,
            "top_w": round(max(tops) / gross, 4) if tops and gross > 0 else 0,
            "lev": round(loan / equity, 4) if equity > 0 else None}


def keep_ratio(w):
    """담보 비율 — 빌린 돈이 없으면 None."""
    loan = loan_total(w)
    if loan <= 0:
        return None
    kr = sum(p["qty"] * p["last"] for p in w["pos"].values() if p["mkt"] == "kr")
    return (w["krw"] + kr) / loan


def tax_view(w, year, fx):
    """투자법이 세금을 따질 때 보는 값 — 그해 확정 이익, 결제를 기다리는 매도의 어림 이익, 들고 있는 미국 종목의 어림 평가 손익(원)."""
    year = str(year)
    wait = 0
    for s in w["tax"]["wait"]:
        if s["settle"][:4] == year:
            wait += s["usd"] * fx - sum(c["usd"] * (c["fx"] or fx) for c in s["cost"])
    held = {}
    for code, p in w["pos"].items():
        if p["mkt"] == "us":
            held[code] = round(sum(l["qty"] * (p["last"] * fx - l["px"] * (l["fx"] or fx)) for l in p["lots"]))
    return {"gain": w["tax"]["gain"].get(year, 0), "wait": round(wait), "held": held, "free": US_TAX_FREE}


def stats(dailies, seed, records=()):
    """날마다 평가 줄 → 수익률 · 가장 크게 잃은 폭 · 가장 큰 종목 비중 · 빌린 돈 비율(모두 그 기간의 값).
    records = 그 지갑의 기록 줄(입금이 있는 보유 종목 지갑) — 넣고 뺀 금액이 수익으로 잡히지 않게 기준가로 센다: 줄마다
    (그날 내 돈 − 그날 넣은 금액 + 뺀 금액) ÷ 앞 줄의 내 돈을 이어 곱함(입금은 체결 뒤에 들어와 그날 수익에 섞이지 않는다).
    put = 기간 첫 금액 + 넣은 금액 − 뺀 금액 · gain = 지금 내 돈 − put."""
    moved = {}
    for x in records:
        if x["kind"] in ("입금", "출금"):
            k = (x["day"], x["mkt"])
            moved[k] = moved.get(k, 0) + (x["amt"] if x["kind"] == "입금" else -x["amt"])
    peak, worst, top, lev = None, 0.0, 0.0, 0.0
    unit, before, put = seed, seed, seed        # unit = 기준가(넣은 금액이 없으면 내 돈과 같다)
    for d in dailies:
        flow = moved.get((d["day"], d["mkt"]), 0) if moved else 0
        put += flow
        unit = d["equity"] if not moved else unit * (d["equity"] - flow) / before if before > 0 else unit
        before = d["equity"]
        e = unit
        peak = e if peak is None else max(peak, e)
        if peak > 0:
            worst = min(worst, e / peak - 1)
        top = max(top, d.get("top_w") or 0)
        lev = max(lev, d.get("lev") or 0)
    last = dailies[-1]["equity"] if dailies else seed
    return {"ret": unit / seed - 1, "worst": worst, "top_w": top, "lev": lev, "put": put, "gain": last - put}


def held_on(records, code, ex):
    """배당락일 ex 의 전날 마감 뒤 갖고 있던 수량 — 한 지갑의 기록 줄(날짜 순)로 다시 센다. 배당이 늦게 공시돼도 그날 수량이 나온다."""
    q = 0
    for x in records:
        if x.get("code") != code or x["day"] >= ex:
            continue
        if x["kind"] == "매수":
            q += x["qty"]
        elif x["kind"] in ("매도", "강제 매도") + GONE:
            q -= x["qty"]
        elif x["kind"] == "분할 고침":
            q = x["qty"]
    return q


def settle(wallet, market, day, closes, fx, orders=(), flows=(), same_day=None, fx_hist=None, cal=None, divs=(), gone=None):
    """한 시장의 하루 정산.

    closes = {종목 코드: 그날 종가}(그 시장 종목만) · fx = 그날 원/달러 · orders = 오늘 새로 내는 주문(다음 거래일 종가에 체결,
    매도 주문에 "mark" 를 달면 일부만 판 뒤 그 종목에 표시를 남긴다 — 같은 조건으로 두 번 팔지 않게,
    매수 주문에 "goal" 을 달면 그 종목의 목표 수익률 %로 남고("pull" 눌림 폭 %도), "count" 를 달면 체결될 때마다 그 종목의 그 이름 숫자가 1 는다 — 추가 매수 횟수.
    매도 주문의 "stamp" = 표시와 함께 체결한 날(<표시>_day)을 남김 · "bank" = 매도한 금액을 그 종목의 back 에 더함(손절로 받은 금액). 매수 주문의 "used" = 체결되면 그 칸을 지움)
    flows = [{"kind": "입금" | "출금", "amt": 원, "memo": …}] · same_day = {코드: 새 종가 줄에서 본, 지갑이 마지막으로 평가한 날의 종가}(분할 확인)
    fx_hist = {날짜: 원/달러}(결제일 환율 찾기) · divs = [{"key", "code", "ex": 배당락일, "per": 1주당, "qty": held_on 수량}](이미 아는 key 는 건너뜀)
    gone = {코드: GONE 가운데 하나}(새 종가가 GONE_SESSIONS 거래일 이어서 없는 종목). 돌려주는 값 = (새 지갑, 기록 줄 목록).
    """
    cal = cal or _calendar()
    w = copy.deepcopy(wallet)
    lines = []
    fx_hist = dict(fx_hist or {})
    fx_hist[day] = fx

    def log(kind, **kw):
        lines.append({"day": day, "mkt": market, "id": w["id"], "kind": kind, **kw})

    if w["end"]:
        return w, lines
    if w["done"].get(market, "") >= day:
        return w, lines

    def fx_at(d):
        if d in fx_hist:
            return fx_hist[d]
        before = [k for k in fx_hist if k <= d]
        return fx_hist[max(before)] if before else fx

    def repay(amount, code=None):
        """원화 amount 까지 빚을 갚는다(이자 먼저 · 오래된 것부터, code 를 주면 그 종목 빚부터). 쓴 금액을 돌려준다."""
        used, amount = 0, int(amount)
        order = sorted(w["loans"], key=lambda l: (l["code"] != code, l["day"]))
        for l in order:
            left = amount - used
            if left <= 0:
                break
            i = min(interest_owed(l, day), left)
            if i:
                l["paid"] += i
                used += i
                log("이자", code=l["code"], amt=i)
            p = min(l["amt"], amount - used)
            if p > 0:
                keep = (l["amt"] - p) / l["amt"]
                l["amt"] -= p
                l["paid"] = round(l["paid"] * keep)
                used += p
                log("갚음", code=l["code"], amt=p, left=l["amt"])
        w["loans"] = [l for l in w["loans"] if l["amt"] > 0]
        return used

    def sell(code, qty, px, why="", memo="", forced=False, gone=None):
        p = w["pos"][code]
        qty = min(qty, p["qty"])
        if qty <= 0:
            return 0
        m = p["mkt"]
        gross = qty * px
        if m == "kr":
            fee, tax = (0, 0) if gone else (_won(gross * FEE["kr"]), 0 if p.get("etf") else _won(gross * KR_SELL_TAX))
            net = gross - fee - tax
            w["krw"] += net
            back = repay(min(net, w["krw"]), code) if any(l["code"] == code for l in w["loans"]) or forced else 0
            w["krw"] -= back
            log(gone or ("강제 매도" if forced else "매도"), code=code, qty=qty, px=px, fee=fee, tax=tax, net=net,
                gain=round(net - qty * p["avg"]), why=why, memo=memo)
        else:
            fee = 0 if gone else _cent(gross * FEE["us"])
            net = round(gross - fee, 2)
            w["usd"] = round(w["usd"] + net, 2)
            cost, need = [], qty
            for l in p["lots"]:
                if need <= 0:
                    break
                take = min(l["qty"], need)
                cost.append({"usd": round(take * l["px"] + l["fee"] * take / l["qty0"], 4), "fx": l["fx"], "settle": l["settle"]})
                l["qty"] -= take
                need -= take
            p["lots"] = [l for l in p["lots"] if l["qty"] > 0]
            stl = cal.add_sessions("us", day, US_SETTLE_SESSIONS)
            w["tax"]["wait"].append({"day": day, "settle": stl, "code": code, "qty": qty, "usd": net, "cost": cost})
            log(gone or "매도", code=code, qty=qty, px=px, fee=fee, net=net, settle=stl,
                gain=round(net - qty * p["avg"], 2), why=why, memo=memo)
        p["qty"] -= qty
        if p["qty"] == 0:
            del w["pos"][code]
        return qty

    def buy(o, px):
        m, code, want = o["mkt"], o["code"], o["qty"]
        f = FEE[m]
        loan = 0
        if m == "kr":
            credit = bool(o.get("credit")) and w["credit"]
            own = (LOAN_OWN if credit else 1) + f
            q = min(want, int(w["krw"] // (px * own)))
            if credit:
                room = max(0, LOAN_MAX - loan_total(w))
                q = min(q, int(room // (px * (1 - LOAN_OWN))) if room else q)
                loan = int(q * px * (1 - LOAN_OWN)) if room else 0
            if q <= 0:
                log("취소", code=code, qty=want, why="금액이 모자라 매수하지 못함")
                return
            fee = _won(q * px * f)
            w["krw"] -= q * px - loan + fee
            if loan:
                w["loans"].append({"code": code, "amt": loan, "day": day, "paid": 0})
                log("빌림", code=code, amt=loan)
            lot = None
        else:
            q = want
            while q > 0:
                fee = _cent(q * px * f)
                need = round(q * px + fee, 2)
                short = max(0.0, round(need - w["usd"], 2))
                swap = _won(short * fx * (1 + FX_COST))
                if swap <= w["krw"]:
                    break
                q = min(q - 1, int((w["usd"] + w["krw"] / (fx * (1 + FX_COST))) // (px * (1 + f))))
            if q <= 0:
                log("취소", code=code, qty=want, why="금액이 모자라 매수하지 못함")
                return
            if short > 0:
                w["krw"] -= swap
                w["usd"] = round(w["usd"] + short, 2)
                log("환전", frm="krw", krw=swap, usd=short, fx=fx, cost=round(swap - short * fx))
            w["usd"] = round(w["usd"] - need, 2)
            stl = cal.add_sessions("us", day, US_SETTLE_SESSIONS)
            lot = {"qty": q, "qty0": q, "px": px, "fee": fee, "day": day, "settle": stl, "fx": None}
        p = w["pos"].setdefault(code, {"mkt": m, "qty": 0, "avg": 0.0, "lots": [], "last": px, "last_day": day, "day0": day})
        p["avg"] = (p["avg"] * p["qty"] + q * px) / (p["qty"] + q)
        p["qty"] += q
        if lot:
            p["lots"].append(lot)
        if o.get("etf"):
            p["etf"] = True
        if o.get("goal"):
            p["goal"] = o["goal"]
        if o.get("pull"):
            p["pull"] = o["pull"]
        if o.get("count"):
            p[o["count"]] = p.get(o["count"], 0) + 1
        if o.get("used"):
            p.pop(o["used"], None)
        log("매수", code=code, qty=q, px=px, fee=fee, loan=loan, why=o.get("why", ""), memo=o.get("memo", ""),
            part=q < want)

    def forced(target, only=None):
        """빚을 target 원만큼 줄일 때까지 한국 종목을 평가 금액이 큰 것부터 강제로 판다. 수량은 종가의 70% 로 셈한다."""
        left = target
        while left > 0:
            cand = [(p["qty"] * p["last"], c) for c, p in w["pos"].items()
                    if p["mkt"] == "kr" and c in closes and (only is None or c == only)]
            if not cand:
                break
            _, code = max(cand)
            px = closes[code]
            before = loan_total(w)
            sell(code, math.ceil(left / (px * FORCED_PRICE)), px, why="담보 부족", forced=True)
            if loan_total(w) >= before:
                break
            left -= before - loan_total(w)
        return left

    # 1. 분할 — 지갑이 마지막으로 평가한 날의 종가가 새 종가 줄에서 크게 달라졌으면 그 비율로 수량 · 평균가를 고친다
    for code, old in (same_day or {}).items():
        p = w["pos"].get(code)
        if not p or p["mkt"] != market or not old:
            continue
        r = p["last"] / old
        if abs(r - 1) > SPLIT_GAP:
            exact = p["qty"] * r
            q = int(exact + 1e-9)
            odd = (exact - q) * old
            p["avg"] /= r
            for l in p.get("lots", []):
                l["px"] /= r
                l["qty"] = round(l["qty"] * r, 6)
                l["qty0"] = round(l["qty0"] * r, 6)
            if market == "kr":
                w["krw"] += round(odd)
            else:
                w["usd"] = round(w["usd"] + odd, 2)
            log("분할 고침", code=code, ratio=round(r, 4), qty_from=p["qty"], qty=q, odd=round(odd, 2))
            p["qty"], p["last"] = q, old

    # 1-1. 배당 — 처음 본 배당을 적어 두고(정정 공시로 금액이 바뀌면 입금 전까지 고침), 입금할 날이 된 것을 세금을 떼고 넣는다
    book = w.setdefault("divs", [])
    for d in divs:
        if _days(d["ex"], day) > DIV_KEEP_DAYS:     # 받은 기록을 지운 뒤 같은 배당을 다시 받지 않게
            continue
        old = next((b for b in book if b["key"] == d["key"]), None)
        if old is None and d["ex"] <= day and d["qty"] > 0:
            pay = (dt.date.fromisoformat(d["ex"]) + dt.timedelta(days=DIV_PAY_DAYS)).isoformat()
            book.append({**d, "mkt": market, "pay": pay, "paid": None})
            log("배당 예정", code=d["code"], ex=d["ex"], qty=d["qty"], per=d["per"], pay=pay)
        elif old and not old["paid"] and old["per"] != d["per"]:
            log("배당 고침", code=d["code"], ex=d["ex"], per_from=old["per"], per=d["per"])
            old["per"] = d["per"]
    for b in book:
        if b["mkt"] != market or b["paid"] or b["pay"] > day:
            continue
        gross = b["qty"] * b["per"]
        if market == "kr":
            gross = int(gross + 1e-9)
            tax = _won(gross * DIV_TAX["kr"])
            net = gross - tax
            w["krw"] += net
        else:
            gross = int(gross * 100 + 1e-6) / 100
            tax = _cent(gross * DIV_TAX["us"])
            net = round(gross - tax, 2)
            w["usd"] = round(w["usd"] + net, 2)
        b["paid"] = day
        log("배당", code=b["code"], ex=b["ex"], qty=b["qty"], per=b["per"], gross=gross, tax=tax, net=net)
    w["divs"] = [b for b in book if not b["paid"] or _days(b["ex"], day) <= DIV_KEEP_DAYS]

    # 2. 결제 환율 — 결제일이 온 미국 매수 묶음 · 매도에 그날 환율을 찍고, 매도는 그해 이익으로 모은다
    for p in w["pos"].values():
        for l in p.get("lots", []):
            if l["fx"] is None and l["settle"] <= day:
                l["fx"] = fx_at(l["settle"])
    still = []
    for s in w["tax"]["wait"]:
        if s["settle"] > day:
            still.append(s)
            continue
        sfx = fx_at(s["settle"])
        cost = sum(c["usd"] * (c["fx"] or fx_at(c["settle"])) for c in s["cost"])
        gain = round(s["usd"] * sfx - cost)
        y = s["settle"][:4]
        w["tax"]["gain"][y] = w["tax"]["gain"].get(y, 0) + gain
        log("양도 손익 확정", code=s["code"], qty=s["qty"], gain=gain, year=y, fx=sfx, sold=s["day"])
    w["tax"]["wait"] = still

    if market == "kr":
        # 3. 못 낸 세금 — 하루 0.022% 를 붙이고 원화가 있으면 낸다
        t = w["tax"]
        if t["unpaid"] > 0:
            add = _won(t["unpaid"] * TAX_LATE_PER_DAY * _days(t["unpaid_day"], day))
            t["unpaid"] += add
            t["unpaid_day"] = day
            pay = min(t["unpaid"], max(0, w["krw"]))
            w["krw"] -= pay
            t["unpaid"] -= pay
            log("미납 세금", added=add, paid=pay, left=t["unpaid"])
        # 4. 양도세 납부 — 지난해 몫을 5월 31일(쉬는 날이면 다음 거래일)에
        y = str(int(day[:4]) - 1)
        if y not in t["paid"] and y >= w["start"][:4] and day >= cal.on_or_after("kr", f"{day[:4]}-05-31") \
                and not any(s["settle"][:4] == y for s in t["wait"]):
            gain = t["gain"].get(y, 0)
            due = int(max(0, gain - US_TAX_FREE) * US_TAX_RATE)
            pay = min(due, max(0, w["krw"]))
            w["krw"] -= pay
            if pay < due and w["usd"] > 0:
                usd = min(w["usd"], _cent((due - pay) / (fx * (1 - FX_COST))))
                got = min(due - pay, int(usd * fx * (1 - FX_COST)))
                w["usd"] = round(w["usd"] - usd, 2)
                pay += got
                log("환전", frm="usd", usd=usd, krw=got, fx=fx, cost=round(usd * fx - got))
            if pay < due:
                t["unpaid"] += due - pay
                t["unpaid_day"] = day
            t["paid"][y] = {"day": day, "gain": gain, "tax": due, "paid": pay}
            log("양도세", year=y, gain=gain, tax=due, paid=pay)
        # 5. 이자 — 매달 첫 거래일에 뗀다. 원화가 모자란 만큼은 빌린 돈에 더해진다
        if w["loans"] and cal.prev_session("kr", day)[:7] != day[:7]:
            for l in w["loans"]:
                i = interest_owed(l, day)
                if i <= 0:
                    continue
                cash = min(i, max(0, w["krw"]))
                w["krw"] -= cash
                l["paid"] += i
                l["amt"] += i - cash
                log("이자", code=l["code"], amt=i, added=i - cash)

    # 5-1. 상장폐지 · 명단에서 빠짐 — 기다리던 주문을 없애고 마지막 종가로 현금 정산
    for code, kind in (gone or {}).items():
        for o in [o for o in w["orders"] if o.get("code") == code]:
            log("취소", code=code, qty=o["qty"], why=kind)
        w["orders"] = [o for o in w["orders"] if o.get("code") != code]
        p = w["pos"].get(code)
        if p and p["mkt"] == market:
            sell(code, p["qty"], p["last"], why=f"새 종가가 {GONE_SESSIONS}거래일 이어서 없음 · 마지막 종가 {p['last_day']}", gone=kind)

    # 6. 체결 — 앞선 거래일까지 낸 주문을 오늘 종가로. 매도 먼저, 그다음 금액이 큰 매수부터
    wait, todo = [], []
    for o in w["orders"]:
        if o["day"] >= day or (o["side"] != "fx" and o["mkt"] != market):
            wait.append(o)
        elif o["side"] != "fx" and o["code"] not in closes:
            wait.append(o)
            log("체결 늦어짐", code=o["code"], side=o["side"])
        else:
            todo.append(o)
    for o in [o for o in todo if o["side"] == "sell"]:
        if o["code"] in w["pos"]:
            had = w["pos"][o["code"]]["qty"]
            sell(o["code"], o["qty"], closes[o["code"]], o.get("why", ""), o.get("memo", ""))
            if o.get("mark") and o["code"] in w["pos"]:
                p = w["pos"][o["code"]]
                p[o["mark"]] = True
                if o.get("stamp"):
                    p[o["mark"] + "_day"] = day
                if o.get("bank"):
                    p["back"] = round(p.get("back", 0) + (had - p["qty"]) * closes[o["code"]], 2)
        else:
            log("취소", code=o["code"], qty=o["qty"], why="가진 수량이 없음")
    for o in [o for o in todo if o["side"] == "fx"]:
        if o["from"] == "krw":
            krw = min(o["amt"], max(0, int(w["krw"])))
            usd = int(krw / (fx * (1 + FX_COST)) * 100) / 100
            w["krw"] -= krw
            w["usd"] = round(w["usd"] + usd, 2)
        else:
            usd = min(o["amt"], w["usd"])
            krw = int(usd * fx * (1 - FX_COST))
            w["usd"] = round(w["usd"] - usd, 2)
            w["krw"] += krw
        log("환전", frm=o["from"], usd=usd, krw=krw, fx=fx, cost=round(abs(usd * fx - krw)))
    for o in sorted([o for o in todo if o["side"] == "buy"], key=lambda o: -o["qty"] * closes[o["code"]]):
        buy(o, closes[o["code"]])
    w["orders"] = wait

    # 7. 오늘 종가로 평가
    for code, p in w["pos"].items():
        if p["mkt"] == market and code in closes:
            p["last"], p["last_day"] = closes[code], day

    # 8. 입금 · 출금 — 출금할 원화가 모자라면 이 시장 종목을 평가 금액이 큰 것부터 판다
    for fl in flows:
        if fl["kind"] == "입금":
            w["krw"] += fl["amt"]
            w["in"] += fl["amt"]
            log("입금", amt=fl["amt"], memo=fl.get("memo", ""))
            continue
        while w["krw"] < fl["amt"]:
            cand = [(p["qty"] * p["last"], c) for c, p in w["pos"].items() if p["mkt"] == market and c in closes]
            if not cand:
                break
            _, code = max(cand)
            p = w["pos"][code]
            if market == "us":
                short_usd = (fl["amt"] - w["krw"]) / (fx * (1 - FX_COST)) - w["usd"]
                if short_usd > 0:
                    sell(code, math.ceil(short_usd / (p["last"] * (1 - FEE["us"]))), p["last"], why="출금")
                usd = min(w["usd"], _cent((fl["amt"] - w["krw"]) / (fx * (1 - FX_COST))))
                krw = int(usd * fx * (1 - FX_COST))
                w["usd"] = round(w["usd"] - usd, 2)
                w["krw"] += krw
                log("환전", frm="usd", usd=usd, krw=krw, fx=fx, cost=round(usd * fx - krw))
                if short_usd <= 0 and krw <= 0:
                    break
            else:
                rate = 1 - FEE["kr"] - KR_SELL_TAX
                sell(code, math.ceil((fl["amt"] - w["krw"]) / (p["last"] * rate)), p["last"], why="출금")
        out = min(fl["amt"], max(0, int(w["krw"])))
        w["krw"] -= out
        w["out"] += out
        log("출금", amt=out, asked=fl["amt"], memo=fl.get("memo", ""))

    if market == "kr" and w["loans"]:
        # 9. 만기 — 360일이 지난 빚은 원화로 갚고, 모자라면 그 종목을 강제로 판다
        for l in list(w["loans"]):
            if l in w["loans"] and _days(l["day"], day) > LOAN_DAYS:
                owe = l["amt"] + interest_owed(l, day)
                used = repay(min(owe, max(0, int(w["krw"]))), l["code"])
                w["krw"] -= used
                log("만기 상환", code=l["code"], amt=used)
                if used < owe:
                    forced(owe - used, only=l["code"])
        # 10. 담보 — 어제 담보 부족이었고 오늘도 아래면 강제 매도. 다 팔고도 빚이 남으면 달러까지 써서 갚고, 그래도 남으면 파산
        r = keep_ratio(w)
        if w["call"] and r is not None and r < LOAN_KEEP:
            loan = loan_total(w)
            kr = sum(p["qty"] * p["last"] for p in w["pos"].values() if p["mkt"] == "kr")
            forced((LOAN_KEEP * loan - kr - w["krw"]) / (LOAN_KEEP - 1))
            if w["loans"] and not any(p["mkt"] == "kr" for p in w["pos"].values()):
                used = repay(max(0, int(w["krw"])))
                w["krw"] -= used
                if w["loans"] and w["usd"] > 0:
                    usd = w["usd"]
                    krw = int(usd * fx * (1 - FX_COST))
                    w["usd"] = 0.0
                    log("환전", frm="usd", usd=usd, krw=krw, fx=fx, cost=round(usd * fx - krw))
                    w["krw"] += krw - repay(krw)
                if w["loans"]:
                    w["end"] = day
                    w["orders"] = []
                    log("파산", left=loan_total(w))
        r = keep_ratio(w)
        w["call"] = day if (r is not None and r < LOAN_KEEP and not w["end"]) else None
        if w["call"]:
            log("담보 부족", ratio=round(r, 4))

    # 11. 오늘 새로 내는 주문 — 다음 거래일 종가에 체결
    if not w["end"]:
        for o in orders:
            w["seq"] += 1
            w["orders"].append({**o, "day": day, "no": w["seq"]})
            log("주문", no=w["seq"], **o)       # mkt = 그 주문의 시장(미국을 보고 한국 종목을 주문하면 kr)

    w["done"][market] = day
    log("평가", **value(w, fx))
    return w, lines
