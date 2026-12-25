"""투자법 틀 — 규칙 표 한 줄(언제 보나 · 무엇을 고르나 · 얼마나 사나 · 언제 파나) + 그날 재료 → 주문.

투자법마다 코드를 따로 짜지 않는다. 인물의 투자법은 표 한 줄이고, 여기 있는 부품이 그 줄을 읽는다.
재료 = 간단 종목 실행이 만든 파일(<폴더>/<시장>/_lists.json · bench.json · <코드>.json)만 — 새 수집이 없다.
주문은 오늘 종가를 보고 내며 다음 거래일 종가에 체결된다(settle.py).

규칙 한 줄:
  {"id": "char-01", "markets": ["kr", "us"], "when": "monthly",          # daily · monthly · quarterly · half · yearly
   "pick": {"pool": 50, "where": [["above:50", ">", 0]], "sort": "ret:60", "desc": true, "top": 5},
   "size": {"kind": "equal"},                                            # equal · pct · fixed · cap
   "exit": [{"kind": "dropped"}, {"kind": "stop", "pct": 7}],            # never · dropped · stop · gain · days · where
   "max": 15, "credit": false, "over20": false, "trim": false,
   "gate": {"name": "above:200", "op": ">", "value": 0},                 # 그 나라 지수가 조건에 맞을 때만 매수
   "add": {"drop": 10, "pct": 2, "times": 4},                            # 평균 매수 가격보다 10% 하락하면 내 돈의 2% 를 더, 종목마다 4번까지
   "tax": ["loss", "fill"]}                                              # 미국 양도세 전략(아래)
   when 은 꼴 둘: 낱말 하나, 또는 {"every": "monthly", "months": [11], "nth": [1, 11], "from_day": 25} · {"every": "weekly", "weekday": 4}
     months = 그 달에만 · nth = 그 달 몇 번째 거래일 · from_day = 그 날짜부터 첫 거래일 · weekday = 월 0 ~ 금 4(쉬는 날이면 다음 거래일)
     첫 정산 날 바로 고르는 것은 낱말 꼴과 every 만 적은 꼴뿐 — months · nth · from_day 를 적으면 그날을 기다린다
   pick 에 "sector": ["기술"] 을 적으면 그 업종만 · exit 줄에 "if": "took" 을 적으면 그 표시가 붙은 종목(일부 매도한 뒤)에만
   exit 더: {"kind": "fails", "where": [...], "min": 3} 통과한 조건이 3개 아래면 매도 · {"kind": "gate"} 지수 조건이 깨지면 그 나라 종목 전부
   credit = 대출을 쓰는 규칙(한국 종목 · 목표 금액을 내 현금 60% 로 살 수 있는 만큼 키운다) · over20 = 한 종목 20% 상한을 쓰지 않음 · trim = 넘치는 만큼 매도
값 이름(pick · where · exit 에서 씀):
  cap 시가총액 · close 종가 · chg 그날 등락 % · vol 거래량 배수 · off_hi 1년 최고가 대비 % · move 평소 하루 움직임 %
  above:N 종가가 N일 평균보다 몇 % 위 · ret:N N거래일 수익률 % · rel:N 같은 기간 지수보다 몇 %p 앞섰나
  rsi:N · hi:N 종가가 앞선 N거래일 최고가보다 몇 % 위(0 넘으면 새 최고가) · cross:A,B A일 평균이 B일 평균 위로 올라간 지 며칠(아니면 없음)
  lo:N 종가가 앞선 N거래일 최저가보다 몇 % 위(0 아래면 새 최저가) · off_lo 1년 최저가 대비 % · ma:A,B A일 평균이 B일 평균보다 몇 % 위
  xdown:A,B A일 평균이 B일 평균 아래로 내려간 지 며칠(아니면 없음)
세금 전략(미국 종목 · 12월 셋째 월요일부터 첫 미국 거래일에 한 번 · 매도한 다음 거래일에 같은 수량을 다시 매수):
  loss = 그해 이익이 250만 원을 넘으면 손실 중인 종목을 손실이 큰 것부터, 넘는 만큼만 매도
  fill = 그해 이익이 250만 원에 못 미치면 이익 중인 종목을 이익이 큰 것부터, 모자란 금액의 90% 까지만 매도(다음 날 가격이 달라져 넘치지 않게)
"""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import settle as S  # noqa: E402
import tech_signals  # noqa: E402

TOP_RANK = 100          # 거래 대상 = 시가총액이 코스피 이 순위 종목 이상
ONE_STOCK_MAX = 0.20    # 한 종목은 내 돈의 이 비율까지(규칙에 over20 이 있으면 예외)
EVERY = {"monthly": 1, "quarterly": 3, "half": 6, "yearly": 12}
OPS = {">": lambda a, b: a > b, ">=": lambda a, b: a >= b, "<": lambda a, b: a < b, "<=": lambda a, b: a <= b}
BENCH = {"us": "US"}
WORDS = {"cap": "시가총액", "close": "종가", "chg": "그날 등락", "vol": "거래량 배수", "off_hi": "1년 최고가 대비",
         "move": "평소 하루 움직임", "above": "일 평균 대비", "ret": "거래일 수익률", "rel": "거래일 지수 대비",
         "rsi": "RSI", "hi": "거래일 최고가 대비", "cross": "평균선 엇갈린 지", "lo": "거래일 최저가 대비",
         "off_lo": "1년 최저가 대비", "ma": "일 평균끼리 견줌", "xdown": "평균선 아래로 엇갈린 지"}
TAX_WORDS = {"loss": "세금 — 손실로 이익 줄이기", "fill": "세금 — 공제 채우기"}
TAX_FILL = 0.9          # 공제 채우기는 모자란 금액의 이만큼만(체결 가격 · 결제일 환율이 달라지는 몫)


def _load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


class Board:
    """한 시장의 그날 재료. 못 읽은 파일은 없는 것으로 둔다(그 종목은 그날 고르지 않는다)."""

    def __init__(self, root, market):
        self.m, self.dir = market, os.path.join(root, market)
        lists = _load(os.path.join(self.dir, "_lists.json")) or {}
        self.day = lists.get("d")
        self.rows = {r["t"]: r for r in lists.get("rows") or [] if r.get("p")}
        self.bench = _load(os.path.join(self.dir, "bench.json")) or {}
        self._files = {}

    def file(self, code):
        if code not in self._files:
            self._files[code] = _load(os.path.join(self.dir, f"{code}.json"))
        return self._files[code]

    def fresh(self, code):
        """그 종목 파일의 기준일이 오늘인가 — 아니면 오늘 종가가 없는 것."""
        f = self.file(code)
        return bool(f and f.get("d") == self.day and f.get("c"))

    def closes(self, codes):
        return {c: self.file(c)["c"] for c in codes if self.fresh(c)}

    def px(self, code):
        f = self.file(code)
        return (f or {}).get("px") or []

    def close_on(self, code, day):
        """그 종목 종가 줄에서 day 의 값 — 분할 확인에 쓴다."""
        f = self.file(code)
        if not f or not f.get("d0"):
            return None
        off = (dt.date.fromisoformat(day) - dt.date.fromisoformat(f["d0"])).days
        for d, p in zip(f.get("dd") or [], f.get("px") or []):
            if d == off:
                return p
        return None

    def value(self, code, name):
        """값 이름 → 숫자. 재료가 없으면 None."""
        row, key, _, arg = self.rows.get(code) or {}, *name.partition(":")
        if key in ("cap", "close", "chg", "vol", "off_hi", "move"):
            return row.get({"cap": "c", "close": "p", "chg": "r", "vol": "v", "off_hi": "h", "move": "w"}[key])
        px = self.px(code)
        if not px or not self.fresh(code):
            return None
        if key == "off_lo":
            lo = self.file(code).get("lo")
            return (px[-1] / lo - 1) * 100 if lo else None
        return self._series(px, key, arg, code)

    def bench_value(self, name):
        """그 나라 지수(한국 = 코스피 · 미국 = S&P 500)의 값 — above:N · ret:N · ma:A,B 같은 종가 줄 값만."""
        px = (self.bench.get(BENCH.get(self.m, "KOSPI")) or {}).get("px") or []
        key, _, arg = name.partition(":")
        return self._series(px, key, arg, None) if px and key != "rel" else None

    def _series(self, px, key, arg, code):
        if key == "above":
            n = int(arg)
            return (px[-1] / (sum(px[-n:]) / n) - 1) * 100 if len(px) >= n else None
        if key in ("ret", "rel"):
            n = int(arg)
            if len(px) <= n:
                return None
            r = (px[-1] / px[-1 - n] - 1) * 100
            if key == "ret":
                return r
            b = (self.bench.get(BENCH.get(self.m) or (self.file(code) or {}).get("mk")) or {}).get("px") or []
            return r - (b[-1] / b[-1 - n] - 1) * 100 if len(b) > n else None
        if key == "rsi":
            return tech_signals._rsi(px, int(arg))
        if key == "hi":
            n = int(arg)
            return (px[-1] / max(px[-1 - n:-1]) - 1) * 100 if len(px) > n else None
        if key == "cross":
            a, b = (int(x) for x in arg.split(","))
            x = tech_signals.ma_cross(px, (a, b))
            return x["days_ago"] if x and x["dir"] > 0 else None
        if key == "xdown":
            a, b = (int(x) for x in arg.split(","))
            x = tech_signals.ma_cross(px, (a, b))
            return x["days_ago"] if x and x["dir"] < 0 else None
        if key == "lo":
            n = int(arg)
            return (px[-1] / min(px[-1 - n:-1]) - 1) * 100 if len(px) > n else None
        if key == "ma":
            a, b = (int(x) for x in arg.split(","))
            return (sum(px[-a:]) / a / (sum(px[-b:]) / b) - 1) * 100 if len(px) >= max(a, b) else None
        raise ValueError(f"모르는 값 이름: {key}:{arg}")


def fact(name, v):
    """산 이유 줄에 적는 사실 한 조각 — `60거래일 수익률 12.3`."""
    key, _, arg = name.partition(":")
    if key == "cap":
        return "시가총액 순"
    return f"{arg.replace(',', ' · ')}{WORDS[key]} {v:.1f}" if arg else f"{WORDS[key]} {v:.1f}"


def universe(boards, fx):
    """거래 대상 {시장: [코드]} — 오늘 종가가 있고 시가총액(원)이 코스피 100위 종목 이상. 미국 시가총액은 달러라 환율을 곱한다."""
    kr = boards["kr"]
    kospi = sorted((r["c"] for t, r in kr.rows.items() if r.get("c") and (kr.file(t) or {}).get("mk") == "KOSPI"), reverse=True)
    if len(kospi) < TOP_RANK:
        return None
    line = kospi[TOP_RANK - 1]
    out = {"line": line, "kr": sorted(t for t, r in kr.rows.items() if (r.get("c") or 0) >= line and kr.fresh(t))}
    if "us" in boards:
        out["us"] = sorted(t for t, r in boards["us"].rows.items() if (r.get("c") or 0) * fx >= line and boards["us"].fresh(t))
    return out


def _nth_session(market, day, cal):
    """day 가 그 달의 몇 번째 거래일인가."""
    n, d = 1, cal.prev_session(market, day)
    while d[:7] == day[:7]:
        n, d = n + 1, cal.prev_session(market, d)
    return n


def due(rule, market, day, start, cal, first=False):
    """오늘이 이 규칙이 고르는 날인가. first = 이 시장의 첫 정산 날."""
    when = rule["when"]
    when = {"every": when} if isinstance(when, str) else when
    every = when["every"]
    if every == "daily":
        return True
    if every == "weekly":
        d = dt.date.fromisoformat(day)
        want = d - dt.timedelta(days=(d.weekday() - when.get("weekday", 4)) % 7)
        return cal.on_or_after(market, want.isoformat()) == day
    fixed = any(k in when for k in ("months", "nth", "from_day"))
    if first and not fixed:
        return True
    if when.get("months") and int(day[5:7]) not in when["months"]:
        return False
    if "from_day" in when:
        hit = cal.on_or_after(market, f"{day[:8]}{when['from_day']:02d}") == day
    else:
        hit = _nth_session(market, day, cal) in when.get("nth", [1])
    if not hit or when.get("months"):
        return hit
    months = (int(day[:4]) - int(start[:4])) * 12 + int(day[5:7]) - int(start[5:7])
    return months % EVERY[every] == 0


def gate(rule, board):
    """지수 조건 — 조건이 없으면 True, 지수 재료가 없으면 None(매수도 매도도 하지 않는다)."""
    g = rule.get("gate")
    if not g:
        return True
    v = board.bench_value(g["name"])
    return None if v is None else OPS[g["op"]](v, g["value"])


def tax_day(day, cal):
    """세금 전략을 보는 날 — 12월 셋째 월요일부터 첫 미국 거래일(다음 거래일 체결 · 그 뒤 2거래일 결제가 그해 안에 든다)."""
    d = dt.date(int(day[:4]), 12, 1)
    mon = d + dt.timedelta(days=(7 - d.weekday()) % 7 + 14)
    return cal.on_or_after("us", mon.isoformat()) == day


def tax_orders(rule, wallet, board, day, fx, cal, busy):
    """미국 양도세 전략의 주문. busy = 이미 주문이 걸렸거나 오늘 매도하는 종목(건드리지 않는다)."""
    out = []
    for o in wallet["orders"]:      # 세금 매도가 오늘 체결되면(오늘 종가가 있음) 같은 수량을 다시 매수 — 다음 거래일에 체결
        if o.get("tax") and o["side"] == "sell" and o["day"] < day and board.fresh(o["code"]):
            out.append({"mkt": "us", "code": o["code"], "side": "buy", "qty": o["qty"], "why": TAX_WORDS[o["tax"]] + " · 다시 매수"})
    kinds = rule.get("tax") or []
    if not kinds or not tax_day(day, cal):
        return out
    view = S.tax_view(wallet, day[:4], fx)
    total = view["gain"] + view["wait"]
    kind = "loss" if total > view["free"] else "fill"
    if kind not in kinds:
        return out
    left = total - view["free"] if kind == "loss" else (view["free"] - total) * TAX_FILL
    sign = -1 if kind == "loss" else 1
    cands = sorted(((sign * v, c) for c, v in view["held"].items() if sign * v > 0 and c not in busy and board.fresh(c)), reverse=True)
    for _, code in cands:
        if left <= 0:
            break
        price, qty, got = board.file(code)["c"] * fx, 0, 0.0
        for l in wallet["pos"][code]["lots"]:       # 선입선출 — 먼저 산 묶음부터 팔린다
            per = sign * (price - l["px"] * (l["fx"] or fx))
            n = int(l["qty"])
            if per <= 0 and kind == "fill":
                break
            if per > 0 and got + per * n > left:
                k = (left - got) / per
                k = int(k) if kind == "fill" else min(n, int(k) + (k > int(k)))
                qty, got = qty + k, got + per * k
                break
            qty, got = qty + n, got + per * n
        if qty > 0 and got > 0:
            left -= got
            out.append({"mkt": "us", "code": code, "side": "sell", "qty": qty, "why": TAX_WORDS[kind], "tax": kind})
    return out


def pick(rule, board, codes):
    """고르기 → [(코드, 사실 한 줄)]. 같은 값이면 시가총액이 큰 종목이 앞."""
    p = rule["pick"]
    cap = lambda c: board.value(c, "cap") or 0  # noqa: E731
    pool = sorted((c for c in codes if c in board.rows and board.fresh(c)
                   and (not p.get("sector") or board.rows[c].get("s") in p["sector"])), key=cap, reverse=True)
    if p.get("pool"):
        pool = pool[:p["pool"]]
    out = []
    for c in pool:
        facts, ok = [], True
        for name, op, want in p.get("where") or []:
            v = board.value(c, name)
            if v is None or not OPS[op](v, want):
                ok = False
                break
            facts.append(fact(name, v))
        if not ok:
            continue
        key = board.value(c, p.get("sort", "cap"))
        if key is None:
            continue
        if p.get("sort", "cap") != "cap":
            facts.append(fact(p["sort"], key))
        facts = list(dict.fromkeys(facts))
        out.append((key, cap(c), c, " · ".join(facts) or "시가총액 순"))
    out.sort(key=lambda x: (x[0] if p.get("desc", True) else -x[0], x[1]), reverse=True)
    return [(c, f) for _, _, c, f in out[:p.get("top") or len(out)]]


def make_orders(rule, wallet, board, day, fx, codes, cal):
    """이 규칙이 오늘 이 시장에 내는 주문 목록. 재료가 없으면 빈 목록."""
    m = board.m
    if m not in rule["markets"] or wallet.get("end") or board.day != day:
        return []
    rate = fx if m == "us" else 1
    held = {c: p for c, p in wallet["pos"].items() if p["mkt"] == m}
    waiting = {o["code"] for o in wallet["orders"] if o.get("code")}
    orders, selling = [], set()

    def sell(code, qty, memo, mark=None):
        if code not in waiting and code not in selling and qty > 0:
            selling.add(code)
            orders.append({"mkt": m, "code": code, "side": "sell", "qty": qty, "why": memo, **({"mark": mark} if mark else {})})

    equity = S.value(wallet, fx)["equity"]
    is_open = gate(rule, board)
    for code, p in held.items():
        if not board.fresh(code):
            continue
        c = board.file(code)["c"]
        chg = round((c / p["avg"] - 1) * 100, 6)
        for ex in rule.get("exit") or []:
            if ex.get("if") and not p.get(ex["if"]):
                continue
            if ex["kind"] == "gate" and is_open is False:
                sell(code, p["qty"], "지수가 조건 아래")
            elif ex["kind"] == "fails":
                vals = [board.value(code, n) for n, _, _ in ex["where"]]
                ok = sum(v is not None and OPS[op](v, want) for v, (_, op, want) in zip(vals, ex["where"]))
                if None not in vals and ok < ex["min"]:
                    sell(code, p["qty"], f"통과한 조건 {ok}개")
            elif ex["kind"] == "stop" and chg <= -ex["pct"]:
                sell(code, p["qty"], f"매수가보다 {chg:.1f}%")
            elif ex["kind"] == "gain" and chg >= ex["pct"] and not p.get("took"):
                sell(code, max(1, int(p["qty"] * ex.get("part", 1))), f"매수가보다 +{chg:.1f}%", "took" if ex.get("part", 1) < 1 else None)
            elif ex["kind"] == "days" and cal.add_sessions(m, p["day0"], ex["n"]) <= day:
                sell(code, p["qty"], f"매수한 지 {ex['n']}거래일")
            elif ex["kind"] == "where":
                v = board.value(code, ex["name"])
                if v is not None and OPS[ex["op"]](v, ex["value"]):
                    sell(code, p["qty"], fact(ex["name"], v))
        add = rule.get("add")
        if add and is_open and chg <= -add["drop"] and p.get("adds", 0) < add["times"] and code not in waiting | selling:
            price = c * rate
            target = p["qty"] * price + equity * add["pct"] / 100
            if not rule.get("over20"):
                target = min(target, equity * ONE_STOCK_MAX)
            qty = int((target - p["qty"] * price) // price)
            if qty > 0:
                selling.add(code)
                orders.append({"mkt": m, "code": code, "side": "buy", "qty": qty, "count": "adds",
                               "why": f"평균 매수 가격보다 {chg:.1f}%"})

    if m == "us":
        for o in tax_orders(rule, wallet, board, day, fx, cal, waiting | selling):
            selling.add(o["code"])
            orders.append(o)

    if not is_open:
        return orders
    if not due(rule, m, day, wallet["start"], cal, first=m not in wallet["done"]):
        return orders
    picks = pick(rule, board, codes)
    names = {c for c, _ in picks}
    if any(ex["kind"] == "dropped" for ex in rule.get("exit") or []):
        for code, p in held.items():
            if code not in names:
                sell(code, p["qty"], "고른 목록에서 빠짐")

    size = rule["size"]
    share = (rule.get("alloc") or {}).get(m, 1 / len(rule["markets"]))
    room = (rule.get("max") or 10 ** 6) - len(set(wallet["pos"]) | waiting)
    caps = sum(board.value(c, "cap") or 0 for c, _ in picks) or 1
    for code, memo in picks:
        if code in waiting or code in selling:
            continue
        price = board.file(code)["c"] * rate
        have = held[code]["qty"] * price if code in held else 0
        if size["kind"] == "equal":
            target = equity * share / max(1, len(picks))
        elif size["kind"] == "cap":
            target = equity * share * (board.value(code, "cap") or 0) / caps
        elif size["kind"] == "fixed":
            target = have + size["amount"]
        else:
            if code in held and not size.get("add"):
                continue
            target = have + equity * size["pct"] / 100
        if rule.get("credit") and m == "kr":
            target /= S.LOAN_OWN
        if not rule.get("over20"):
            target = min(target, equity * ONE_STOCK_MAX)
        qty = int((target - have) // price)
        if qty < 0 and rule.get("trim"):
            sell(code, -qty, "비율 맞추기")
        elif qty > 0 and (code in held or room > 0):
            room -= code not in held
            orders.append({"mkt": m, "code": code, "side": "buy", "qty": qty, "why": memo,
                           **({"credit": True} if rule.get("credit") and m == "kr" else {})})
    return orders
