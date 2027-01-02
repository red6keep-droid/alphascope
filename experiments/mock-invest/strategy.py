"""투자법 틀 — 규칙 표 한 줄(언제 보나 · 무엇을 고르나 · 얼마나 사나 · 언제 파나) + 그날 재료 → 주문.

투자법마다 코드를 따로 짜지 않는다. 인물의 투자법은 표 한 줄이고, 여기 있는 부품이 그 줄을 읽는다.
재료 = 간단 종목 실행이 만든 파일(<폴더>/<시장>/_lists.json · bench.json · <코드>.json) + 쌓아 둔 저장값(재무 · 전망 · 소식 — bot_facts.py). 새 수집이 없다.
주문은 오늘 종가를 보고 내며 다음 거래일 종가에 체결된다(settle.py).

규칙 한 줄:
  {"id": "char-01", "markets": ["kr", "us"], "when": "monthly",          # daily · monthly · quarterly · half · yearly
   "pick": {"pool": 50, "where": [["above:50", ">", 0]], "sort": "ret:60", "desc": true, "top": 5},
   "size": {"kind": "equal"},                                            # equal · pct · fixed · cap
   "exit": [{"kind": "dropped"}, {"kind": "stop", "pct": 7}],            # never · dropped · stop · gain · days · where
   "max": 15, "credit": false, "over20": false, "trim": false,
   "gate": {"name": "above:200", "op": ">", "value": 0},                 # 그 나라 지수가 조건에 맞을 때만 매수
   "add": {"drop": 10, "pct": 2, "times": 4},                            # 평균 매수 가격보다 10% 하락하면 내 돈의 2% 를 더, 종목마다 4번까지(일부 매도한 뒤에는 하지 않음 · "unless": "cut" 을 적으면 그 표시가 붙은 종목도)
   "back": {"up": 3, "times": 1},                                        # 손절로 일부 매도한 뒤 그 뒤 최저 종가보다 3% 넘게 상승하면 손절로 받은 금액만큼 다시 매수, 종목마다 1번
   "tax": ["loss", "fill"]}                                              # 미국 양도세 전략(아래)
   when 은 꼴 둘: 낱말 하나, 또는 {"every": "monthly", "months": [11], "nth": [1, 11], "from_day": 25} · {"every": "weekly", "weekday": 4}
     months = 그 달에만 · nth = 그 달 몇 번째 거래일 · from_day = 그 날짜부터 첫 거래일 · weekday = 월 0 ~ 금 4(쉬는 날이면 다음 거래일)
     첫 정산 날 바로 고르는 것은 낱말 꼴과 every 만 적은 꼴뿐 — months · nth · from_day 를 적으면 그날을 기다린다
   pick 에 "sector": ["기술"] 을 적으면 그 업종만 · "not_sector" 는 그 업종을 빼고
   pick 에 "rank": [["per", "low"], ["pbr", "low"]] 를 적으면 값마다 순위를 매겨 더한 값이 작은 순(sort 대신)
   pick 에 "sector_top": {"by": "flow20", "n": 2, "each": 3} 을 적으면 미국 업종 펀드 값이 큰 n개 업종(0 보다 큰 것만)에서 업종마다 시가총액이 큰 each 종목
   pick 에 "etf": {"kr": ["069500"], "us": ["SPY"]} 을 적으면 그 상장지수펀드를 먼저 담는다("top" 이 있으면 그 뒤에 종목도, 없으면 펀드만)
   pick 의 "etf" 에 "best": 230 을 같이 적으면 두 나라 지수의 230거래일 수익률(지난달 마지막 거래일까지)을 견줘 높은 쪽 펀드 하나만 — 둘 다 0 이하면 현금.
     고른 나라는 한 달 동안 그대로다. 갈아탈 때는 앞의 펀드가 매도된 다음 정산 날에 매수 주문을 낸다(달러는 원화로 바꾸는 주문을 같이)
  size {"kind": "mix", "etf": 35, "stock": 5} = 펀드 하나마다 내 돈의 35%, 종목 하나마다 5%
  size {"kind": "cash", "n": 1} = 들어와 있는 현금으로 가장 적게 가진 종목부터 n개 · "wait": 0.5 를 적으면 살 금액이 모일 때까지 기다린다(cash_orders)
   exit 줄에 "due": true 를 적으면 고르는 날에만 본다(한 달에 한 번 보는 규칙은 매도도 한 달에 한 번). 이렇게 전부 매도한 자리는 그날 고른 종목으로 채운다
   each = 나라마다 이 종목 수까지(max 는 두 나라를 합친 수)
   lead = "us" 이면 미국 정산 때 그날 미국 업종을 보고 markets 의 한국 종목을 주문한다(다음 한국 거래일 종가에 체결)
   pick 에 "dip": {"days": 5, "k": 1.5, "base": 200, "watch": 20, "up": 3, "span": 20, "x": 0.8} 을 적으면 급락한 종목을 지켜보다 반등하면 매수한다 —
     급락 = days 거래일 수익률이 그 종목의 앞선 base 거래일 표준편차의 k 배보다 더 하락(where 조건도 맞을 때만) · 지켜봄 = watch 거래일 안에 급락 뒤 최저 종가보다 up % 상승하면 매수 신호
     목표 수익률(goal) = 앞선 base 거래일에서 상승한 span 거래일 구간들의 가운데 값 × x — 급락을 본 날 정해 보유가 끝날 때까지 그대로. 지켜보는 목록은 지갑의 watch 칸(watch_dips · dips_done)
   exit 의 {"kind": "goal", "x": 1, "part": 0.5} = 평균 매수 가격보다 목표 수익률의 x 배 넘게 상승하면 매도
   dip 에 "pull": {"base": 250, "span": 20, "q": 0.9, "min": 3} 을 적으면 눌림 폭(pull) = 앞선 base 거래일의 상승 구간(span 거래일 전보다 높은 날)에서
     span 거래일 최고 종가 대비 하락 폭의 q 자리(min % 이상) — 급락을 본 날 정한다. exit 의 {"kind": "pull", "if": "took"} = 그 표시가 붙은 날부터의 최고 종가보다 눌림 폭 넘게 하락하면 모두 매도
   exit 의 {"kind": "stop", "pct": 7, "part": 0.5, "mark": "cut"} = 가진 수량의 part 만 손절하고 표시를 남긴다(표시가 있으면 그 줄은 다시 쓰지 않음 · 받은 금액과 날짜가 종목에 남는다 — back)
   exit 줄에 "unless": "took" 을 적으면 그 표시가 붙은 종목은 건너뛴다
   size 더: {"kind": "goal", "step": 원} 종목마다 목표 평가 금액이 처음 매수한 달부터 달마다 step 씩 늘어남 — 모자라면 매수, 넘치면 매도(trim)
     {"kind": "calm", "levels": [[0.9, 1.5], [1.1, 1.0], [null, 0.5]]} 지수의 20거래일 움직임 ÷ 1년 평균이 0.9 아래면 내 돈의 150%, 1.1 까지 100%, 그 위 50%
       를 고른 종목에 같은 금액으로. credit 이면 현금이 모자란 만큼만 빌려서 산다
   exit 줄에 "if": "took" 을 적으면 그 표시가 붙은 종목(일부 매도한 뒤)에만
   exit 더: {"kind": "fails", "where": [...], "min": 3} 통과한 조건이 3개 아래면 매도 · {"kind": "gate"} 지수 조건이 깨지면 그 나라 종목 전부
   credit = 대출을 쓰는 규칙(한국 종목 · 목표 금액을 내 현금 60% 로 살 수 있는 만큼 키운다) · over20 = 한 종목 20% 상한을 쓰지 않음 · trim = 넘치는 만큼 매도
값 이름(pick · where · exit 에서 씀):
  cap 시가총액 · close 종가 · chg 그날 등락 % · vol 거래량 배수 · off_hi 1년 최고가 대비 % · move 평소 하루 움직임 %
  above:N 종가가 N일 평균보다 몇 % 위 · ret:N N거래일 수익률 % · rel:N 같은 기간 지수보다 몇 %p 앞섰나
  rsi:N · hi:N 종가가 앞선 N거래일 최고가보다 몇 % 위(0 넘으면 새 최고가) · cross:A,B A일 평균이 B일 평균 위로 올라간 지 며칠(아니면 없음)
  lo:N 종가가 앞선 N거래일 최저가보다 몇 % 위(0 아래면 새 최저가) · off_lo 1년 최저가 대비 % · ma:A,B A일 평균이 B일 평균보다 몇 % 위
  xdown:A,B A일 평균이 B일 평균 아래로 내려간 지 며칠(아니면 없음) · box:N 앞선 N거래일(오늘 빼고) 최고 종가가 최저 종가보다 몇 % 위
  calm:A,B A거래일 하루 움직임 평균 ÷ B거래일 평균(지수에 씀) · 재무 · 전망 · 소식 값 이름은 bot_facts.py
세금 전략(미국 종목 · 12월 셋째 월요일부터 첫 미국 거래일에 한 번 · 매도한 다음 거래일에 같은 수량을 다시 매수):
  loss = 그해 이익이 250만 원을 넘으면 손실 중인 종목을 손실이 큰 것부터, 넘는 만큼만 매도
  fill = 그해 이익이 250만 원에 못 미치면 이익 중인 종목을 이익이 큰 것부터, 모자란 금액의 90% 까지만 매도(다음 날 가격이 달라져 넘치지 않게)
"""
import datetime as dt
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import bot_facts as F  # noqa: E402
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
         "off_lo": "1년 최저가 대비", "ma": "일 평균끼리 견줌", "xdown": "평균선 아래로 엇갈린 지",
         "box": "거래일 최고 · 최저 종가 폭", "calm": "거래일 움직임 비율", **F.WORDS}
# 값 이름 끝 → 단위. 거래 이유 줄(why)의 숫자와 매수 이유 자세히(bots_why)가 함께 쓴다 — 화면은 my-stocks/fav_kit.py 가 넘긴다
UNIT = [("일 평균 대비", "%"), ("거래일 지수 대비", "%p"), ("이익 전망 한 달 변화", "%"), ("분기 영업이익 증감", "%"), ("분기 순이익 증감", "%"), ("분기 매출 증감", "%"), ("자본수익률", "%"), ("이익수익률", "%"), ("매출총이익 ÷ 자산", "%"),
        ("최고가 대비", "%"), ("최저가 대비", "%"), ("거래량 배수", "배"), ("그날 등락", "%"), ("자사주 매입 비율", "%"), ("흑자 분기", "번"), ("영업이익률", "%"), ("평소 하루 움직임", "%"),
        ("배당이 늘어난 햇수", "년"), ("배당수익률", "%"), ("순이익 성장률", "%"), ("주가수익비율", "배"), ("주가순자산비율", "배"), ("새 실적 나온 지", "거래일"), ("평균선 엇갈린 지", "거래일"), ("재무 건전성 점수", "점")]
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
        self.etf = {}           # {코드: 종목 파일 꼴} — 상장지수펀드 종가(bot_facts.etf_files), 펀드를 담는 규칙이 있을 때 실행이 붙인다
        self.others = {}        # {다른 시장: Board} — 두 나라 지수를 견주는 규칙(best)이 있을 때 실행이 붙인다
        self.facts = None       # bot_facts.Facts — 재무 · 전망 · 소식 값을 쓰는 규칙이 있을 때 실행이 붙인다

    def file(self, code):
        if code in self.etf:
            return self.etf[code]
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
        if key in F.WORDS:
            return self.facts.value(code, key) if self.facts else None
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
            return tech_signals._rsi(px, int(arg))[-1] if len(px) > int(arg) else None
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
        if key == "box":
            n = int(arg)
            return (max(px[-1 - n:-1]) / min(px[-1 - n:-1]) - 1) * 100 if len(px) > n else None
        if key == "calm":
            a, b = (int(x) for x in arg.split(","))
            mv = [abs(y / x - 1) for x, y in zip(px, px[1:])][-b:]      # 1년 줄은 나라 · 해마다 거래일 수가 달라 b 의 80% 부터 쓴다
            return (sum(mv[-a:]) / a) / (sum(mv) / len(mv)) if len(mv) >= b * 0.8 and sum(mv) else None
        raise ValueError(f"모르는 값 이름: {key}:{arg}")


def label(name):
    """값 이름 → 읽는 말 — `ret:60` → `60거래일 수익률`."""
    key, _, arg = name.partition(":")
    return f"{arg.replace(',', ' · ')}{WORDS[key]}" if arg else WORDS[key]


def fact(name, v):
    """산 이유 줄에 적는 사실 한 조각 — `60거래일 수익률 12.3`."""
    return "시가총액 순" if name == "cap" else f"{label(name)} {v:.1f}"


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


def best_market(rule, board, cal):
    """두 나라 지수의 N거래일 수익률(지난달 마지막 거래일 종가까지) → (높은 나라 — 둘 다 0 이하면 None, {나라: %}). 종가 줄이 모자라거나 늦으면 None."""
    n, first, got = rule["pick"]["best"], f"{board.day[:7]}-01", {}
    end = (dt.date.fromisoformat(first) - dt.timedelta(days=1)).isoformat()
    for m in rule["markets"]:
        b = board if m == board.m else board.others.get(m)
        f = (b.bench.get(BENCH.get(m, "KOSPI")) if b else None) or {}
        if not f.get("d0"):
            return None
        off = (dt.date.fromisoformat(cal.on_or_before(m, end)) - dt.date.fromisoformat(f["d0"])).days
        if off not in f["dd"] or f["dd"].index(off) < n:
            return None
        i = f["dd"].index(off)
        got[m] = (f["px"][i] / f["px"][i - n] - 1) * 100
    top = max(got, key=got.get)
    return (top if got[top] > 0 else None), got


def best_orders(rule, wallet, board, equity, fx, cal, waiting):
    """두 나라 가운데 한 펀드만 담는 규칙의 주문."""
    m, etf = board.m, rule["pick"]["etf"]
    code, found = etf[m][0], best_market(rule, board, cal)
    if not found or not board.fresh(code) or waiting:
        return []
    top, got = found
    memo = " · ".join(f"{'한국' if k == 'kr' else '미국'} 지수 {rule['pick']['best']}거래일 {v:+.1f}%" for k, v in got.items())
    price = board.file(code)["c"]
    det = {"way": rule.get("name"), "etf": True, "best": {"n": rule["pick"]["best"], "got": {k: round(v, 4) for k, v in got.items()}}, "st": {"px": price}}
    if code in wallet["pos"]:
        if top != m:
            return [{"mkt": m, "code": code, "side": "sell", "qty": wallet["pos"][code]["qty"], "why": memo}]
        rate = fx if m == "us" else 1
        more = int((wallet["krw"] + wallet["usd"] * fx) * (1 - (S.FX_COST if m == "us" else 0)) / (1 + S.FEE[m]) // (board.file(code)["c"] * rate))
        return [{"mkt": m, "code": code, "side": "buy", "qty": more, "why": "넣은 금액으로 추가 매수", "etf": True, "det": {"way": rule.get("name"), "etf": True, "when": {"k": "top"}, "st": {"px": price}}}] if rule.get("topup") and more > 0 and due({"when": "monthly"}, m, board.day, wallet["start"], cal) else []
    if top != m or wallet["pos"]:       # 다른 나라 펀드가 아직 매도되지 않았으면 다음 정산 날로
        return []
    qty = int(equity * rule["size"]["etf"] / 100 // (board.file(code)["c"] * (fx if m == "us" else 1)))
    swap = [{"side": "fx", "from": "usd", "amt": wallet["usd"], "why": memo}] if m == "kr" and wallet["usd"] > 0 else []
    det |= {"when": {"k": "first" if m not in wallet["done"] else "due", "w": rule["when"]},
            "size": {"r": rule["size"], "eq": round(equity), "tgt": round(equity * rule["size"]["etf"] / 100), "have": 0, "px": price, **({"fx": fx} if m == "us" else {})}}
    return swap + [{"mkt": m, "code": code, "side": "buy", "qty": qty, "why": memo, "etf": True, "det": det}] if qty > 0 else []


def _dip(px, d):
    """오늘이 급락인가 → {"drop" 수익률 %, "sd" 평소 움직임 %, "goal" 목표 수익률 %} 또는 None(급락이 아니거나 종가 줄이 모자람)."""
    n, base, span = d["days"], d["base"], d["span"]
    if len(px) <= base + n:
        return None
    past = [px[i] / px[i - n] - 1 for i in range(len(px) - 1 - base, len(px) - 1)]
    mean = math.fsum(past) / base
    sd, now = math.sqrt(math.fsum((x - mean) ** 2 for x in past) / base), px[-1] / px[-1 - n] - 1
    if not sd or now > -d["k"] * sd:
        return None
    ups = [x for x in (px[i] / px[i - span] - 1 for i in range(len(px) - 1 - base + span, len(px))) if x > 0]
    if not ups:
        return None
    out = {"drop": round(now * 100, 4), "sd": round(sd * 100, 4), "goal": round(statistics.median(ups) * d["x"] * 100, 4)}
    if d.get("pull"):
        u = d["pull"]
        dd = sorted(1 - px[i] / max(px[i - u["span"]:i + 1]) for i in range(max(u["span"], len(px) - u["base"]), len(px)) if px[i] > px[i - u["span"]])
        out["pull"] = round(max(dd[int(len(dd) * u["q"])] * 100, u["min"]), 4) if dd else u["min"]
    return out


def _since(board, code, day):
    """그날부터 오늘까지의 종가들."""
    f = board.file(code)
    d0 = dt.date.fromisoformat(f["d0"])
    return [p for d, p in zip(f["dd"], f["px"]) if (d0 + dt.timedelta(days=d)).isoformat() >= day]


def rebounds(rule, wallet, board):
    """지켜보는 종목 가운데 오늘 반등 신호가 난 것 {코드: {급락 날 · 하락 폭 · 평소 움직임 · 목표 · up 최저 뒤 상승 % · need 기준 %}}."""
    out, need = {}, rule["pick"]["dip"]["up"]
    for code, x in (wallet.get("watch") or {}).get(board.m, {}).items():
        if x.get("off") or not board.fresh(code):
            continue
        since = _since(board, code, x["day"])
        up = (since[-1] / min(since) - 1) * 100
        if up >= need:
            out[code] = {**x, "up": round(up, 4), "need": need}
    return out


def watch_dips(rule, wallet, board, day, codes, cal):
    """주문을 내기 전에 — 기간이 끝난 지켜보기를 빼고 오늘 급락한 종목을 지갑의 watch 에 더한다. 돌려주는 값 = 기록 줄에 넣을 것들."""
    d, m, out = rule["pick"]["dip"], board.m, []
    watch = wallet.setdefault("watch", {}).setdefault(m, {})
    for code in [c for c, x in watch.items() if cal.add_sessions(m, x["day"], d["watch"]) <= day]:
        if not watch.pop(code).get("off"):
            out.append({"kind": "급락 끝", "code": code, "why": "반등 없음"})
    busy = set(wallet["pos"]) | {o["code"] for o in wallet["orders"] if o.get("code")}
    for code in codes:
        if code in watch or code in busy or not board.fresh(code):
            continue
        x = _dip(board.px(code), d)
        if x and all((v := board.value(code, n)) is not None and OPS[op](v, want) for n, op, want in rule["pick"].get("where") or []):
            watch[code] = {"day": day, **x}
            out.append({"kind": "급락", "code": code, "px": board.file(code)["c"], **x, "near": board.facts.around(code) if board.facts else None})
    return out


def dips_done(rule, wallet, board, orders, skipped):
    """주문을 낸 뒤에 — 매수 주문을 낸 종목은 지켜보기에서 빼고, 신호가 났는데 주문하지 못한 종목은 기간이 끝날 때까지 다시 보지 않는다. skipped = 고를 재료가 빠진 날(신호를 그대로 둔다)."""
    watch, out = (wallet.get("watch") or {}).get(board.m, {}), []
    bought = {o["code"] for o in orders if o["side"] == "buy"}
    for code in () if skipped else rebounds(rule, wallet, board):
        if code in bought:
            del watch[code]
        else:
            watch[code]["off"] = 1
        out.append({"kind": "급락 끝", "code": code, "why": "매수 주문" if code in bought else "매수하지 못함"})
    return out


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


def facts_used(rule):
    """이 규칙이 고를 때 읽는 bot_facts 값 이름."""
    p = rule["pick"]
    names = [w[0] for w in p.get("where") or []] + [n for n, _ in p.get("rank") or []] + [p.get("sort", "cap")]
    return [n for n in dict.fromkeys(names) if n in F.WORDS]


def needs_facts(rule):
    """bot_facts 재료를 읽는 규칙인가(고르기 · 매도 · 업종)."""
    outs = [n for ex in rule.get("exit") or [] for n in ([ex["name"]] if "name" in ex else [w[0] for w in ex.get("where") or []])]
    return bool(facts_used(rule) or "sector_top" in rule["pick"] or any(n in F.WORDS for n in outs))


def lacks(rule, board, codes, lead=None):
    """고를 재료가 빠졌나 — 까닭 한 줄 또는 None. 빠진 날은 새로 고르지도, 목록에서 빠졌다고 매도하지도 않는다."""
    if any(not board.fresh(c) for c in (rule["pick"].get("etf") or {}).get(board.m) or []):
        return "상장지수펀드 종가 없음"
    if rule["pick"].get("best") and not best_market(rule, board, S._calendar()):
        return "두 나라 지수 종가 줄이 모자람"
    if not needs_facts(rule):
        return None
    if "sector_top" in rule["pick"]:
        src = lead or board
        if not src.facts or src.facts.sectors(rule["pick"]["sector_top"]["by"]) is None:
            return "업종 펀드 재료 없음"
    names = facts_used(rule)
    return None if not names else board.facts.lacks(names, codes) if board.facts else "재무 · 전망 · 소식 재료 없음"


def pick(rule, board, codes, lead=None, seen=None):
    """고르기 → [(코드, 사실 한 줄)]. 같은 값이면 시가총액이 큰 종목이 앞. lead = 업종을 보는 다른 시장의 재료.
    seen = 빈 dict 를 주면 고른 종목마다 고른 과정을 채운다 {코드: {cond 조건마다 [값 이름, 견줌, 기준, 그날 값] · sort [값 이름, 그날 값, 큰 순인가] 또는 rank [[값 이름, 방향, 그날 값, 순위]] + sum 순위 합
      · pool 후보 종목 수 · ok 조건을 통과한 종목 수 · i 몇 번째 · top 고르는 종목 수 · near 바로 앞 · 뒤 순위 [[순위, 코드, 값]] · etf 상장지수펀드 · sec 업종 고르기}}"""
    p, seen = rule["pick"], {} if seen is None else seen
    if "dip" in p:      # 지갑의 지켜보는 목록이 있어야 고른다 — make_orders 가 반등한 종목만 추려 이 칸을 떼고 부른다
        return []
    if "etf" in p:
        out = [(c, "상장지수펀드") for c in p["etf"].get(board.m) or [] if board.fresh(c)]
        seen.update({c: {"etf": True} for c, _ in out})
        return out + (pick({"pick": {k: v for k, v in p.items() if k != "etf"}}, board, codes, seen=seen) if p.get("top") else [])
    if "sector_top" in p:
        t = p["sector_top"]
        unit = (lambda v: f"{v:+.1f}%") if t["by"] == "day_pct" else (lambda v: f"20거래일 순유입 {v / 1e8:.1f}억 달러")
        out = []
        secs = (lead or board).facts.sectors(t["by"]) or []
        for name, v in secs[:t["n"]]:
            if v > 0:
                sub, mine = {"pick": {"sector": [name], "top": t["each"]}}, {}
                out += [(c, f"미국 {name} 업종 {unit(v)}") for c, _ in pick(sub, board, codes, seen=mine)]
                seen.update({c: {**d, "sec": {"by": t["by"], "n": t["n"], "pick": name, "all": [[s, round(x, 4)] for s, x in secs]}} for c, d in mine.items()})
        return out
    cap = lambda c: board.value(c, "cap") or 0  # noqa: E731
    pool = sorted((c for c in codes if c in board.rows and board.fresh(c)
                   and (not p.get("sector") or board.rows[c].get("s") in p["sector"])
                   and board.rows[c].get("s") not in (p.get("not_sector") or ())), key=cap, reverse=True)
    if p.get("pool"):
        pool = pool[:p["pool"]]
    out, how = [], {}
    for c in pool:
        facts, ok, conds = [], True, []
        for name, op, want in p.get("where") or []:
            v = board.value(c, name)
            if v is None or not OPS[op](v, want):
                ok = False
                break
            facts.append(fact(name, v))
            conds.append([name, op, want, round(v, 4)])
        if not ok:
            continue
        how[c] = {"cond": conds} if conds else {}
        if p.get("rank"):
            vals = [board.value(c, n) for n, _ in p["rank"]]
            if None not in vals:
                out.append((vals, cap(c), c, " · ".join(dict.fromkeys(facts + [fact(n, v) for (n, _), v in zip(p["rank"], vals)]))))
                how[c]["rank"] = [[n, way, round(v, 4)] for (n, way), v in zip(p["rank"], vals)]
            continue
        key = board.value(c, p.get("sort", "cap"))
        if key is None:
            continue
        if p.get("sort", "cap") != "cap":
            facts.append(fact(p["sort"], key))
        facts = list(dict.fromkeys(facts))
        out.append((key, cap(c), c, " · ".join(facts) or "시가총액 순"))
        how[c]["sort"] = [p.get("sort", "cap"), round(key, 4), bool(p.get("desc", True))]
    if p.get("rank"):       # 값마다 순위(1 = 가장 좋음, 같은 값은 같은 순위)를 더해 작은 순
        tot = {x[2]: 0 for x in out}
        for i, (_, way) in enumerate(p["rank"]):
            order = sorted((x[0][i] for x in out), reverse=way == "high")
            for x in out:
                tot[x[2]] += order.index(x[0][i]) + 1
                how[x[2]]["rank"][i].append(order.index(x[0][i]) + 1)
        for c in tot:
            how[c]["sum"] = tot[c]
        out = [(-tot[c], k, c, f"{f} · 순위 합 {tot[c]}") for _, k, c, f in out]
    out.sort(key=lambda x: (x[0] if p.get("desc", True) else -x[0], x[1]), reverse=True)
    top = out[:p.get("top") or len(out)]
    near = lambda j: [j + 1, out[j][2], how[out[j][2]]["sum"] if p.get("rank") else how[out[j][2]]["sort"][1]]  # noqa: E731
    for i, (_, _, c, _) in enumerate(top):
        seen[c] = {**how[c], "pool": len(pool), "ok": len(out), "i": i + 1, **({"top": p["top"]} if p.get("top") else {}),
                   "near": [near(j) for j in (i - 1, i + 1) if 0 <= j < len(out)]}
    return [(c, f) for _, _, c, f in top]


def markets_now(rule, wallet, equity):
    """지금 매수하는 시장 — rule["us_from"] 금액에 못 미치고 미국 종목이 없으면 한국만(작은 지갑)."""
    ms = rule["markets"]
    if rule.get("us_from") and equity < rule["us_from"] and not any(p["mkt"] == "us" for p in wallet["pos"].values()):
        return [x for x in ms if x != "us"]
    return ms


def grown(rule, equity):
    """rule["grow"] = [[금액, 종목 수]] — 내 돈이 그 금액을 넘으면 고르는 종목 수를 늘린다."""
    for amount, top in rule.get("grow") or []:
        if equity >= amount:
            rule = {**rule, "pick": {**rule["pick"], "top": top}}
    return rule


def affordable(rule, board, codes, held, equity, share, rate):
    """rule["afford"] — 한 종목 몫으로 1주를 살 수 있는 종목만 남긴다(가진 종목은 그대로). 몫을 미리 알 수 없는 규칙은 그대로."""
    size, n = rule["size"], rule["pick"].get("top")
    per = {"equal": equity * share / n if n else None, "cash": equity * share / n if n else None,
           "pct": equity * size.get("pct", 0) / 100, "fixed": size.get("amount"),
           "mix": equity * size.get("stock", 0) / 100}.get(size["kind"])
    if not rule.get("afford") or not per:
        return codes
    return [c for c in codes if c in held or (board.fresh(c) and board.file(c)["c"] * rate <= per)]


def cash_orders(rule, wallet, board, day, fx, picks, held, ms, room, busy, equity):
    """들어와 있는 현금으로 매수(size "cash") — 고른 종목 가운데 가장 적게 가진 종목부터 size["n"]개, 1주 가격이 몫보다 크면 다음 종목.
    size["wait"] = 0.5 이면 1주 가격이 내 돈의 절반을 넘지 않는 종목만 놓고 가장 적게 가진 종목을 1주씩 — 현금이 모자라면 건너뛰지 않고 다음 달까지 모은다.
    rule["turn"] 이 있으면 시작한 달부터 달마다 시장을 번갈아 매수한다."""
    m, n = board.m, rule["size"].get("n", 1)
    if rule.get("turn") and len(ms) > 1:
        k = (int(day[:4]) - int(wallet["start"][:4])) * 12 + int(day[5:7]) - int(wallet["start"][5:7])
        if ms[k % len(ms)] != m:
            return []
    rate = fx if m == "us" else 1
    cash = wallet["krw"] + wallet["usd"] * fx
    per = cash * (1 - (S.FX_COST if m == "us" else 0)) / (1 + S.FEE[m]) / n
    have = lambda c: held[c]["qty"] * board.file(c)["c"] if c in held else 0  # noqa: E731
    out = []
    if rule["size"].get("wait"):
        price = {c: board.file(c)["c"] * rate for c, _ in picks if c not in busy and board.file(c)["c"] * rate <= equity * rule["size"]["wait"]}
        mine, qty, left = {c: have(c) * rate for c in price}, {}, per * n
        while price:
            can = [c for c in price if c in held or c in qty or room > 0]
            code = min(can, key=mine.get, default=None)
            if code is None or price[code] > left:
                break
            room -= code not in held and code not in qty
            qty[code], left, mine[code] = qty.get(code, 0) + 1, left - price[code], mine[code] + price[code]
        return [{"mkt": m, "code": c, "side": "buy", "qty": qty[c], "why": memo} for c, memo in picks if c in qty]
    for code, memo in sorted(picks, key=lambda x: have(x[0])):
        qty = int(per // (board.file(code)["c"] * rate))
        if code in busy or qty <= 0 or (code not in held and room <= 0):
            continue
        room -= code not in held
        out.append({"mkt": m, "code": code, "side": "buy", "qty": qty, "why": memo, **({"etf": True} if code in board.etf else {})})
        if len(out) == n:
            break
    return out


def make_orders(rule, wallet, board, day, fx, codes, cal, lead=None):
    """이 규칙이 오늘 이 시장에 내는 주문 목록. 재료가 없으면 빈 목록.
    lead = 방금 마감한 다른 시장의 재료(rule["lead"]) — 그 값을 보고 board 시장의 종목을 매수하는 주문만 낸다. 매도는 board 시장 정산 때."""
    m = board.m
    if m not in rule["markets"] or wallet.get("end") or (lead or board).day != day:
        return []
    rate = fx if m == "us" else 1
    held = {c: p for c, p in wallet["pos"].items() if p["mkt"] == m}
    waiting = {o["code"] for o in wallet["orders"] if o.get("code")}
    orders, selling, freed = [], set(), set()       # freed = 고르는 날에 전부 매도하는 종목 — 그 자리에 오늘 고른 종목을 넣는다

    def sell(code, qty, memo, mark=None, cut=False, stamp=False):
        if code not in waiting and code not in selling and qty > 0:
            selling.add(code)
            orders.append({"mkt": m, "code": code, "side": "sell", "qty": qty, "why": memo, **({"mark": mark} if mark else {}),
                           **({"stamp": True} if cut or stamp else {}), **({"bank": True} if cut else {})})

    equity = S.value(wallet, fx)["equity"]
    rule, ms = grown(rule, equity), markets_now(rule, wallet, equity)
    seen, order_of = {}, {}

    def det(code, when, size=None):
        """매수 주문에 붙이는 자세한 이유 — 투자법 이름(way) + 고른 과정(pick 의 seen) + 왜 그날(when) + 수량을 정한 셈(size) + 지수 조건(gate) + 그날 종목 상태(st). 기록의 `주문` 줄에 남는다."""
        if not order_of and codes:
            order_of.update({c: i for i, c in enumerate(sorted((c for c in codes if c in board.rows), key=lambda c: -(board.rows[c].get("c") or 0)), 1)})
        row, g = board.rows.get(code) or {}, rule.get("gate")
        st = {"px": board.file(code)["c"], "chg": row.get("r"), "hi": row.get("h"), "vol": row.get("v"), "sec": row.get("s"),
              "cap_i": order_of.get(code), "cap_n": len(order_of) if code in order_of else None}
        return {"way": rule.get("name"), **seen.get(code, {}), "when": when, **({"size": size} if size else {}),
                **({"gate": [g["name"], g["op"], g["value"], round(board.bench_value(g["name"]), 4)]} if g else {}),
                "st": {k: v for k, v in st.items() if v is not None}}

    if m not in ms and not held:
        return []
    if rule["pick"].get("best"):
        return best_orders(rule, wallet, board, equity, fx, cal, wallet["orders"])
    is_open = gate(rule, board)
    today = not lead and (due(rule, m, day, wallet["start"], cal, first=m not in wallet["done"])
                          or bool(rule.get("start_pick")) and m not in wallet["done"])
    for code, p in held.items() if not lead else ():
        if not board.fresh(code):
            continue
        c = board.file(code)["c"]
        chg = round((c / p["avg"] - 1) * 100, 6)
        for ex in rule.get("exit") or []:
            if (ex.get("if") and not p.get(ex["if"])) or (ex.get("unless") and p.get(ex["unless"])) or (ex.get("due") and not today):
                continue
            before = code in selling
            if ex["kind"] == "gate" and is_open is False:
                sell(code, p["qty"], "지수가 조건 아래")
            elif ex["kind"] == "fails":
                vals = [board.value(code, n) for n, _, _ in ex["where"]]
                ok = sum(v is not None and OPS[op](v, want) for v, (_, op, want) in zip(vals, ex["where"]))
                if None not in vals and ok < ex["min"]:
                    sell(code, p["qty"], f"통과한 조건 {ok}개")
            elif ex["kind"] == "stop" and chg <= -ex["pct"] and not (ex.get("mark") and p.get(ex["mark"])):
                sell(code, max(1, int(p["qty"] * ex.get("part", 1))), f"매수가보다 {chg:.1f}%", ex.get("mark"), cut=ex.get("part", 1) < 1)
            elif ex["kind"] == "pull" and p.get("pull") and (top := max(_since(board, code, p[ex["if"] + "_day"]))) and c <= top * (1 - p["pull"] / 100):
                sell(code, p["qty"], f"목표 뒤 최고 종가보다 {(c / top - 1) * 100:.1f}%")
            elif ex["kind"] == "gain" and chg >= ex["pct"] and not p.get("took"):
                sell(code, max(1, int(p["qty"] * ex.get("part", 1))), f"매수가보다 +{chg:.1f}%", "took" if ex.get("part", 1) < 1 else None)
            elif ex["kind"] == "goal" and p.get("goal") and chg >= p["goal"] * ex["x"] and not (ex.get("part", 1) < 1 and p.get("took")):
                sell(code, max(1, int(p["qty"] * ex.get("part", 1))), f"매수가보다 +{chg:.1f}%", "took" if ex.get("part", 1) < 1 else None, stamp=bool(p.get("pull")))
            elif ex["kind"] == "days" and cal.add_sessions(m, p["day0"], ex["n"]) <= day:
                sell(code, p["qty"], f"매수한 지 {ex['n']}거래일")
            elif ex["kind"] == "where":
                v = board.value(code, ex["name"])
                if v is not None and OPS[ex["op"]](v, ex["value"]):
                    sell(code, p["qty"], fact(ex["name"], v))
            if ex.get("due") and not before and code in selling and orders[-1]["qty"] == p["qty"]:
                freed.add(code)
        add = rule.get("add")
        if add and is_open and chg <= -add["drop"] and p.get("adds", 0) < add["times"] and not p.get("took") and not (add.get("unless") and p.get(add["unless"])) and code not in waiting | selling:
            price = c * rate
            target = p["qty"] * price + equity * add["pct"] / 100
            if not rule.get("over20"):
                target = min(target, equity * ONE_STOCK_MAX)
            qty = int((target - p["qty"] * price) // price)
            if qty > 0:
                selling.add(code)
                orders.append({"mkt": m, "code": code, "side": "buy", "qty": qty, "count": "adds", "why": f"평균 매수 가격보다 {chg:.1f}%",
                               "det": det(code, {"k": "add", "chg": round(chg, 4), "nth": p.get("adds", 0) + 1, **add},
                                          {"r": {"kind": "pct", "pct": add["pct"]}, "eq": round(equity), "tgt": round(target), "have": round(p["qty"] * price), "px": c,
                                           **({"fx": fx} if m == "us" else {}), **({"cap20": True} if not rule.get("over20") and target >= equity * ONE_STOCK_MAX else {})})})

        back = rule.get("back")
        if back and p.get("back") and p.get("backs", 0) < back["times"] and not p.get("took") and code not in waiting | selling:
            since = _since(board, code, max(v for k, v in p.items() if k.startswith("cut") and k.endswith("_day")))
            up, qty = (c / min(since) - 1) * 100, int(p["back"] // c)
            if up >= back["up"] and qty > 0:
                selling.add(code)
                orders.append({"mkt": m, "code": code, "side": "buy", "qty": qty, "count": "backs", "used": "back", "why": f"손절 뒤 최저 종가보다 +{up:.1f}%",
                               "det": det(code, {"k": "back", "up": round(up, 4), "need": back["up"], "chg": round(chg, 4), "times": back["times"]},
                                          {"r": {"kind": "back"}, "eq": round(equity), "tgt": round((p["qty"] * c + p["back"]) * rate), "have": round(p["qty"] * c * rate), "px": c,
                                           **({"fx": fx} if m == "us" else {})})})

    if m == "us" and not lead:
        for o in tax_orders(rule, wallet, board, day, fx, cal, waiting | selling):
            selling.add(o["code"])
            orders.append(o)

    if not is_open:
        return orders
    if bool(rule.get("lead")) != bool(lead):
        return orders
    top = bool(not lead and not today and rule.get("topup") and due({"when": "monthly"}, m, day, wallet["start"], cal))
    if not lead and not today and not top:      # top = 고르는 날이 아닌 달의 첫 거래일 — 넣은 금액으로 지금 가진 종목만 추가 매수
        return orders
    if not top and lacks(rule, board, codes, lead):
        return orders
    if top and rule.get("us_from"):     # 미국 종목은 고르는 날에 시작한다 — 그 전까지 추가 매수는 한국 몫을 줄이지 않는다
        ms = markets_now(rule, wallet, 0)
    share = (rule.get("alloc") or {}).get(m, 1 / len(ms))
    dips, among = {}, codes       # among = 고를 종목 — codes(거래 대상 전체)는 매수 이유의 시가총액 순위를 셀 때도 쓴다
    if "dip" in rule["pick"] and not top:
        dips = rebounds(rule, wallet, board)
        rule, among = {**rule, "pick": {k: v for k, v in rule["pick"].items() if k != "dip"}}, [c for c in codes if c in dips]
    picks = ([(c, "넣은 금액으로 추가 매수") for c in held if board.fresh(c)] if top
             else pick(rule, board, affordable(rule, board, among, held, equity, share, rate), lead, seen))
    for c, x in dips.items():
        if c in seen:
            seen[c]["dip"] = x
    when = ({"k": "top"} if top else {"k": "lead", "src": lead.m, "w": rule["when"]} if lead
            else {"k": "first" if m not in wallet["done"] else "due", "w": rule["when"]})
    cash = round(wallet["krw"] + wallet["usd"] * fx)
    names = {c for c, _ in picks}
    if not top and any(ex["kind"] == "dropped" for ex in rule.get("exit") or []):
        for code, p in held.items():
            if code not in names:
                sell(code, p["qty"], "고른 목록에서 빠짐")

    size = rule["size"]
    room = (rule.get("max") or 10 ** 6) - len((set(wallet["pos"]) | waiting) - freed)
    if rule.get("each"):
        here = (set(held) | {o["code"] for o in wallet["orders"] if o.get("mkt") == m}) - freed
        room = min(room, rule["each"] - len(here))
    level = None
    if size["kind"] == "calm":
        v = board.bench_value("calm:20,250")
        if v is None:
            return orders
        level = next(k for top, k in size["levels"] if top is None or v <= top)
    if size["kind"] == "cash" and (m in wallet["done"] or size.get("wait")):      # 첫 정산 날에는 같은 금액으로 나눠 담고, 그 뒤로는 들어온 현금으로
        return orders + [{**o, "det": det(o["code"], when, {"r": size, "eq": round(equity), "cash": cash, "px": board.file(o["code"])["c"], **({"fx": fx} if m == "us" else {})})}
                         for o in cash_orders(rule, wallet, board, day, fx, picks, held, ms, room, waiting | selling, equity)]
    caps = sum(board.value(c, "cap") or 0 for c, _ in picks) or 1
    for code, memo in picks:
        if code in waiting or code in selling:
            continue
        price = board.file(code)["c"] * rate
        have = held[code]["qty"] * price if code in held else 0
        if size["kind"] in ("equal", "cash"):
            target = equity * share / max(1, len(picks))
        elif size["kind"] == "cap":
            target = equity * share * (board.value(code, "cap") or 0) / caps
        elif size["kind"] == "fixed":
            target = have + size["amount"]
        elif size["kind"] == "mix":
            target = equity * size["etf" if code in board.etf else "stock"] / 100
            if code in board.etf and len(ms) < len(rule["markets"]):       # 아직 한국만 매수하는 작은 지갑 — 미국 몫까지 한국 펀드로
                target *= len(rule["markets"]) / len(ms)
        elif size["kind"] == "calm":
            target, memo = equity * level / max(1, len(picks)), f"지수 움직임이 1년 평균의 {v:.2f}배 · 자산의 {level * 100:.0f}%"
        elif size["kind"] == "goal":
            d0 = held[code]["day0"] if code in held else day
            target = size.get("base", 0) + size["step"] * ((int(day[:4]) - int(d0[:4])) * 12 + int(day[5:7]) - int(d0[5:7]) + 1)
        else:
            if code in held and not size.get("add"):
                continue
            target = have + equity * size["pct"] / 100
        if rule.get("credit") and m == "kr" and level is None:
            target /= S.LOAN_OWN
        capped = not rule.get("over20") and target > equity * ONE_STOCK_MAX
        if capped:
            target = equity * ONE_STOCK_MAX
        qty = int((target - have) // price)
        if qty < 0 and rule.get("trim") and not top:
            sell(code, -qty, "비율 맞추기")
        elif qty > 0 and (code in held or room > 0):
            room -= code not in held
            orders.append({"mkt": m, "code": code, "side": "buy", "qty": qty, "why": memo,
                           "det": det(code, when, {"r": size, "eq": round(equity), "cash": cash, "n": len(picks), "share": round(share, 4), "tgt": round(target), "have": round(have),
                                                   "px": board.file(code)["c"], **({"fx": fx} if m == "us" else {}), **({"cap20": True} if capped else {}),
                                                   **({"calm": round(v, 4), "level": level} if level is not None else {})}),
                           **({"etf": True} if code in board.etf else {}),
                           **({"goal": dips[code]["goal"]} if code in dips else {}),
                           **({"pull": dips[code]["pull"]} if dips.get(code, {}).get("pull") else {}),
                           **({"credit": True} if rule.get("credit") and m == "kr" and level is None else {})})
    if level is not None and level > 1 and rule.get("credit"):      # 현금과 오늘 매도할 금액으로 모자란 만큼만 빌린다 — 금액이 큰 매수부터 대출로
        amt = lambda o: o["qty"] * board.file(o["code"])["c"] * rate  # noqa: E731
        buys = sorted((o for o in orders if o["side"] == "buy"), key=amt, reverse=True)
        short = sum(map(amt, buys)) * (1 + S.FEE[m]) - wallet["krw"] - sum(amt(o) for o in orders if o["side"] == "sell")
        for o in buys:
            if short <= 0:
                break
            o["credit"] = True
            short -= amt(o) * (1 - S.LOAN_OWN)
    return orders
