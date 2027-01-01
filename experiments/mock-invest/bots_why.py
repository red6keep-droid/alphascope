"""매수 이유 자세히 — 주문 기록의 det(strategy.make_orders 가 주문마다 남긴 값) → 화면이 그대로 그리는 묶음.

    blocks(det, m, names, order, fill=None, more=None)  →  [{"id", "h" 소제목, "rows": [[이름, 값, 작은 글, 강조 1]], "fold": 1 접어 두는 묶음}]
    by_trade(rec, daily, rule, names, cal)               →  {"체결한 날|시장|코드": 묶음들} — 한 지갑의 기록(records 줄)에서 체결된 매수마다

묶음 = cond 조건과 그날 값 · near 함께 견준 종목 · when 매수한 날 · size 수량을 정한 셈 (여기까지 펼쳐 둠)
       after 매수 뒤 계좌 · out 매도 · 손절 기준 · st 그날 종목 상태 · past 그날까지 매도한 거래 · put 가장 최근에 넣은 금액 (접어 둠)
모두 규칙이 그날 본 값과 기록에서 센 값이다. 글 · 단위는 여기 한 곳에서 붙인다(화면 코드는 줄만 그린다). 새 수집 · AI 호출이 없다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import strategy as T  # noqa: E402

MINUS = "−"
OP = {">": "보다 높음", ">=": " 이상", "<": "보다 낮음", "<=": " 이하"}
EVERY = {"daily": "날마다", "monthly": "달마다 첫 거래일", "quarterly": "3개월마다 첫 거래일", "half": "6개월마다 첫 거래일", "yearly": "1년마다 첫 거래일"}
WEEKDAY = "월화수목금"
INDEX = {"kr": "코스피", "us": "S&P 500"}
SELLS = ("매도", "강제 매도")


def num(v, digits=1):
    """수 → 글자. 소수 한 자리(끝 .0 은 뗌) · 천 단위 쉼표 · 빼기표."""
    s = f"{v:,.{digits}f}"
    s = s.rstrip("0").rstrip(".") if "." in s else s
    return (MINUS + s[1:]) if s.startswith("-") and s.strip("-0.") else s.lstrip("-")


def unit(name):
    """값 이름의 단위 — strategy.UNIT(이름 끝으로 찾음)."""
    text = T.label(name)
    return next((u for tail, u in T.UNIT if text.endswith(tail)), "")


def won(v):
    """원 → `8,018만원` · `10억 234만원` · `9,500원`."""
    v = round(v)
    if abs(v) < 10000:
        return f"{v:,}원"
    man = round(v / 10000)
    eok, rest = divmod(abs(man), 10000)
    return ("-" if man < 0 else "") + (f"{eok:,}억" if eok else "") + (" " if eok and rest else "") + (f"{rest:,}만" if rest else "") + "원"


def price(m, v):
    return f"${v:,.2f}" if m == "us" else f"{round(v):,}원"


def cap_text(m, v):  # 공용과 다른 일: 미국 종목은 달러로 적는다(공용은 원화만)
    """시가총액 — 한국 = 원, 미국 = 달러."""
    jo, eok = v / 1e12, v / 1e8
    tail = " 달러" if m == "us" else "원"
    return f"{num(jo)}조{tail}" if jo >= 1 else f"{num(eok, 0)}억{tail}"


def value(m, name, v):
    """값 이름과 숫자 → `16.4%` · `1.5배` · `1,403조원`."""
    return cap_text(m, v) if name == "cap" else num(v) + unit(name)


def day_text(d):
    return d.replace("-", ".")


def when_text(w):
    """규칙의 `언제 보나` 칸 → 글."""
    if isinstance(w, str):
        return EVERY[w]
    if w["every"] == "weekly":
        return f"{WEEKDAY[w.get('weekday', 4)]}요일마다"
    head = "·".join(f"{x}월" for x in w["months"]) if w.get("months") else EVERY[w["every"]].split(" ")[0]
    if "from_day" in w:
        return f"{head} {w['from_day']}일부터 첫 거래일"
    return f"{head} " + " · ".join("첫 거래일" if n == 1 else f"{n}번째 거래일" for n in w.get("nth", [1]))


def _cond(d, m):
    rows = []
    if d.get("gate"):
        name, op, want, v = d["gate"]
        rows.append([f"{INDEX[m]} {T.label(name)}", value(m, name, v), f"기준 {value(m, name, want)}{OP[op]}"])
    if d.get("best"):
        top = max(d["best"]["got"], key=d["best"]["got"].get)
        for k, v in d["best"]["got"].items():
            rows.append([f"{'한국' if k == 'kr' else '미국'} 지수 {d['best']['n']}거래일 수익률", num(v) + "%", "수익률이 높은 나라의 상장지수펀드를 고름" if k == top else "", int(k == top)])
    if d.get("sec"):
        s = d["sec"]
        for i, (name, v) in enumerate(s["all"]):
            rows.append([f"미국 {name} 업종", f"{num(v)}%" if s["by"] == "day_pct" else f"{num(v / 1e8)}억 달러",
                         f"{'그날 등락' if s['by'] == 'day_pct' else '20거래일 순유입'}이 큰 {s['n']}개 업종" if i < s["n"] and v > 0 else "", int(name == s["pick"])])
    for name, op, want, v in d.get("cond") or []:
        rows.append([T.label(name), value(m, name, v), f"기준 {value(m, name, want)}{OP[op]}"])
    if d.get("sort") and not d.get("sec"):
        name, v, desc = d["sort"]
        if name == "cap":
            rows.append(["시가총액", cap_text(m, v), "큰 순으로 고름"])
        elif not any(c[0] == name for c in d.get("cond") or []):
            rows.append([T.label(name), value(m, name, v), f"{'높은' if desc else '낮은'} 순으로 고름"])
        else:       # 조건에 이미 나온 값으로 줄을 세운다 — 그 줄에 덧붙인다
            next(r for r in reversed(rows) if r[0] == T.label(name))[2] += f" · {'높은' if desc else '낮은'} 순으로 고름"
    for name, way, v, i in d.get("rank") or []:
        rows.append([T.label(name), value(m, name, v), f"{'높은' if way == 'high' else '낮은'} 순 {i}번째"])
    if d.get("rank"):
        rows.append(["순위 합", str(d["sum"]), "작은 순으로 고름"])
    return rows


def _near(d, m, code, names):
    if "pool" not in d:
        return []
    rows = [["후보 종목", f"{d['pool']:,}종목", f"미국 {d['sec']['pick']} 업종" if d.get("sec") else ""]]
    if d["ok"] < d["pool"]:
        rows.append(["조건을 통과한 종목", f"{d['ok']:,}종목"])
    name = None if d.get("rank") else d["sort"][0]      # 순위 합으로 고르면 값 이름이 없다
    text = lambda v: f"순위 합 {v}" if name is None else value(m, name, v)  # noqa: E731
    mine = d["sum"] if d.get("rank") else d["sort"][1]
    for i, c, v in sorted(d["near"] + [[d["i"], code, mine]]):
        rows.append([f"{i}번째 {names.get(c, c)}", text(v), f"위에서 {d['top']}종목까지 고름" if c == code and d.get("top") else "", int(c == code)])
    return rows


def _when(d, m, order, fill):
    w, rows = d.get("when") or {}, []
    k = w.get("k")
    sub = {"first": "시작한 날", "top": "달마다 첫 거래일 · 넣은 금액으로 추가 매수", "lead": "미국 장이 끝난 뒤 미국 업종을 보고 주문"}.get(k) or (when_text(w["w"]) if w.get("w") else "")
    if k == "add":
        sub = f"평균 매수 가격보다 {num(w['drop'])}% 넘게 하락 · 추가 매수 {w['nth']}번째"
    rows.append(["종가를 본 날", day_text(order["day"]), sub])
    if k == "add":
        rows.append(["평균 매수 가격 대비", num(w["chg"]) + "%", f"종목마다 {w['times']}번까지 추가 매수"])
    rows.append(["체결한 날", day_text(fill["day"]), "다음 거래일 종가"] if fill else ["체결", "다음 거래일 종가"])
    if fill and d.get("st", {}).get("px"):
        rows.append(["가격", f"{price(m, d['st']['px'])} → {price(m, fill['px'])}", "종가를 본 날 → 체결한 날"])
    return rows


def _size(d, m, order, fill):
    s = d.get("size")
    if not s:
        return []
    r, rows = s["r"], [["그날 자산", won(s["eq"])]]
    kind, n = r["kind"], s.get("n")
    share = f"{'한국' if m == 'kr' else '미국'} 종목 몫 = 자산의 {num(s['share'] * 100)}%" if s.get("share") and s["share"] < 1 else ""
    if kind == "equal" or (kind == "cash" and "tgt" in s):
        rows.append(["한 종목 몫", f"{n}종목에 같은 금액", share])
    elif kind == "cash":
        rows.append(["들어와 있는 현금", won(s["cash"])])
    elif kind == "pct":
        rows.append(["한 종목 몫", f"자산의 {num(r['pct'])}%"])
    elif kind == "fixed":
        rows.append(["한 번에 매수하는 금액", won(r["amount"])])
    elif kind == "cap":
        rows.append(["한 종목 몫", "시가총액 비율대로", share])
    elif kind == "mix":
        rows.append(["한 종목 몫", f"자산의 {num(r['etf' if d.get('etf') else 'stock'])}%"])
    elif kind == "goal":
        rows.append(["달마다 늘리는 목표", won(r["step"])])
    elif kind == "calm":
        rows.append(["지수 20거래일 움직임 ÷ 1년 평균", f"{num(s['calm'], 2)}배"])
        rows.append(["매수하는 금액", f"자산의 {num(s['level'] * 100)}%", f"{n}종목에 같은 금액"])
    if "tgt" in s:
        rows.append(["목표 평가 금액" if kind == "goal" else "목표 금액", won(s["tgt"]), "한 종목 상한 = 자산의 20%" if s.get("cap20") else ""])
    if s.get("have"):
        rows.append(["이미 가진 금액", won(s["have"])])
    rows.append(["종가를 본 날 가격", price(m, s["px"]), f"1달러 {s['fx']:,.0f}원" if s.get("fx") else ""])
    rows.append(["주문 수량", f"{order['qty']:,}주"])
    if fill and fill["qty"] < order["qty"]:
        rows.append(["체결 수량", f"{fill['qty']:,}주", "금액이 모자라 일부만 체결"])
    if fill and fill.get("loan"):
        rows.append(["빌린 금액", won(fill["loan"])])
    return rows


def _st(d, m):
    st, used = d.get("st") or {}, {c[0] for c in d.get("cond") or []} | {(d.get("sort") or [""])[0]}
    rows = [["그날 등락", num(st["chg"]) + "%"]] if "chg" in st and "chg" not in used else []
    if "hi" in st and "off_hi" not in used:
        rows.append(["1년 최고가 대비", num(st["hi"]) + "%"])
    if "vol" in st and "vol" not in used:
        rows.append(["거래량 배수", num(st["vol"]) + "배", "평소 거래량의 몇 배인지"])
    if st.get("cap_i"):
        rows.append(["시가총액 순위", f"{st['cap_i']}번째", f"거래 대상 {st['cap_n']}종목 가운데"])
    if st.get("sec"):
        rows.append(["업종", st["sec"]])
    return rows


def blocks(det, m, names, order, fill=None, more=None):
    """det → 화면 묶음. order = 주문 줄(day · code · qty) · fill = 체결 줄(없으면 예정 주문) · more = by_trade 가 기록에서 센 묶음 {id: 줄들}."""
    more = more or {}
    out = [("cond", "조건과 그날 값", _cond(det, m), 0), ("near", "함께 견준 종목", _near(det, m, order["code"], names), 0),
           ("when", "매수한 날" if fill else "주문한 날", _when(det, m, order, fill), 0), ("size", "수량을 정한 셈", _size(det, m, order, fill), 0),
           ("after", "매수 뒤 계좌", more.get("after") or [], 1), ("out", "매도 · 손절 기준", more.get("out") or [], 1), ("st", "그날 종목 상태", _st(det, m), 1),
           ("past", "그날까지 매도한 거래", more.get("past") or [], 1), ("put", "가장 최근에 넣은 금액", more.get("put") or [], 1)]
    return [{"id": i, "h": h, "rows": [[x for x in (r + ["", "", 0])[:4]] if any(r[2:]) else r[:2] for r in rows], **({"fold": 1} if fold else {})}
            for i, h, rows, fold in out if rows or i == "out"]


def _out(rule, m, avg, day0, cal):
    """매도 기준 가운데 가격 · 날짜로 적을 수 있는 것."""
    rows = []
    for ex in rule.get("exit") or []:
        if ex["kind"] == "stop":
            rows.append(["손절 기준 가격", price(m, avg * (1 - ex["pct"] / 100)), f"평균 매수 가격보다 {num(ex['pct'])}% 하락"])
        elif ex["kind"] == "gain":
            part = f" · 가진 수량의 {num(ex['part'] * 100)}% 매도" if ex.get("part", 1) < 1 else ""
            rows.append(["이익 실현 기준 가격", price(m, avg * (1 + ex["pct"] / 100)), f"평균 매수 가격보다 {num(ex['pct'])}% 상승{part}"])
        elif ex["kind"] == "days":
            rows.append(["보유 기간이 끝나는 날", day_text(cal.add_sessions(m, day0, ex["n"])), f"처음 매수한 뒤 {ex['n']}거래일"])
    return rows


def by_trade(rec, daily, rule, names, cal):
    """한 지갑의 기록 줄(날짜 순)에서 체결된 매수마다 묶음을 만든다 → {"체결한 날|시장|코드": 묶음들}. det 가 없는 옛 주문은 건너뛴다.
    daily = 그 지갑의 평가 줄 · rule = 그 지갑의 규칙 줄 · names = {(시장, 코드): {n 이름}}."""
    name_of = lambda m: {c: v.get("n") or c for (mk, c), v in names.items() if mk == m}  # noqa: E731
    eq = {(x["day"], x["mkt"]): x for x in daily}
    pos, wait, sold, puts, out = {}, {}, [], [], {}
    for x in rec:
        k, key = x["kind"], (x.get("mkt"), x.get("code"))
        if k == "주문" and x.get("side") == "buy" and x.get("det"):
            wait[key] = x
        elif k == "입금":
            puts.append(x)
        elif k == "분할 고침" and key in pos:
            r = x["qty"] / x["qty_from"]
            pos[key]["qty"], pos[key]["avg"] = pos[key]["qty"] * r, pos[key]["avg"] / r
        elif k in SELLS or k in T.S.GONE:
            sold.append(x)
            p = pos.get(key)
            if p:
                p["qty"] -= x["qty"]
                if p["qty"] <= 0:
                    del pos[key]
        elif k == "매수":
            m, p = x["mkt"], pos.setdefault(key, {"qty": 0, "avg": 0.0, "n": 0, "day0": x["day"]})
            a0 = p["avg"]
            p["avg"] = (p["avg"] * p["qty"] + x["qty"] * x["px"]) / (p["qty"] + x["qty"])
            p["qty"], p["n"] = p["qty"] + x["qty"], p["n"] + 1
            o = wait.pop(key, None)
            if not o or o["day"] >= x["day"]:
                continue
            e, label = eq.get((x["day"], m)), name_of(m)
            after = [["매수", "처음 매수" if p["n"] == 1 else f"추가 매수 · {p['n']}번째 매수"]]
            if p["n"] > 1:
                after.append(["평균 매수 가격", f"{price(m, a0)} → {price(m, p['avg'])}"])
            if e and e["equity"]:
                after.append(["자산에서 차지하는 비중", f"{num(p['qty'] * x['px'] * (e['fx'] if m == 'us' else 1) / e['equity'] * 100)}%", "체결한 날 종가 기준"])
            for kind, head in (("매수", "같은 날 매수"), ("매도", "같은 날 매도")):
                same = [(y["mkt"], y["code"]) for y in rec if y["kind"] == kind and y["day"] == x["day"] and (y["mkt"], y["code"]) != key]
                if same:
                    after.append([head, " · ".join(dict.fromkeys(names.get(s, {}).get("n") or s[1] for s in same))])
            done = [y for y in sold if y["day"] <= o["day"] and y.get("gain") is not None]
            past = [["매도", f"{len(done)}건"], ["이익", f"{sum(y['gain'] > 0 for y in done)}건"], ["손실", f"{sum(y['gain'] < 0 for y in done)}건"]] if done else []
            last = [y for y in puts if y["day"] <= o["day"]][-1:]
            put = [[f"{day_text(y['day'])} {y.get('memo') or '입금'}", won(y["amt"])] for y in last]
            out[f"{x['day']}|{m}|{x['code']}"] = blocks(o["det"], m, label, o, x, {"after": after, "out": _out(rule, m, p["avg"], p["day0"], cal), "past": past, "put": put})
    return out
