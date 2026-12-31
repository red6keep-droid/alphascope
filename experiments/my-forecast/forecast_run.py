"""가상 투자자 30명의 전망 — 고르기 · 기록 세기 · 저장 · 판정 (기획 4-1a절 · 3-1절).

    python experiments/my-forecast/forecast_run.py --data DIR --facts DIR --bots DIR --state DIR --market kr|us [--bars DIR] [--judge [--no-post]]

두 갈래(RULE_V)
  1 = --judge 없이: 투자법 신호가 곧 방향. AI 0 · 공개 0 — 기록만 쌓는다.
  2 = --judge: 투자법 신호 · 점검일은 계기일 뿐, 방향 · 자신감 · 글은 AI 가 재료 장부(forecast_mats.serve)를 읽고 정한다(forecast_ai.judge_forecast). 자기 재료가 없는 대상은 싣지 않고,
      하루 몫은 계기(조건이 새로 맞음 먼저 · 점검일 뒤) → 재료가 굳은 것부터 채운다. 검사를 넘은 글은 서버에 올린다(--no-post 면 올리지 않음). 재료 장부 = 원격 참조 state/* (부르는 쪽이 미리 받아 둔다).

--data  = 간단 종목 파일 폴더(<DIR>/kr · <DIR>/us) · --facts = bot_facts 저장값 폴더 · --bots = 모의투자 상태 폴더(trial30 — wallets · universe · seen, 읽기만)
--state = 전망 상태 폴더: state.json(사람마다 어제 고른 목록 · 매도 조건에 걸린 종목 · 신호 · 마지막으로 낸 날) · open.json(진행 중인 전망)
          records/<연>-<월>.jsonl(덧붙이기만 — kind 하루 · 전망 · 판정)
--bars  = 시험용 일봉 폴더(bars_kr.pkl · bars_us.pkl). 없으면 뽑힌 대상과 지수만 야후에서 10년 일봉을 받는다(한 시장에 많아야 몇 개)
모의투자 정산(bots_run.py)이 끝난 뒤 같은 재료로 돈다. 이미 한 날이면 아무것도 쓰지 않는다. 공개하는 것은 없다.

내는 때 = 투자법 조건에 `어제는 아니고 오늘` 맞은 것만. 어제 목록이 저장돼 있지 않으면(첫날 · 하루라도 빠진 뒤) 그날은 목록만 저장한다.
줄이는 규칙 = 한 사람 10거래일 쉼 · 하루 5건(한 시장 3건) · 같은 대상 20거래일에 1명(지수는 한 지수에 하루 1명) · 오래 쉰 사람부터. 남은 신호는 버린다.
맞음 = 20거래일 안에 종가가 한 번이라도 폭에 닿음. 폭 = 종목 · 업종 5% · 지수 3%, 지난 10년 기록이 10번 중 6번을 넘으면 그 위 단계.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(EXP, "mock-invest"), EXP, os.path.join(EXP, "site-search")]
import bot_facts as F  # noqa: E402
import market_calendar as cal  # noqa: E402
import strategy as T  # noqa: E402
import tech_signals  # noqa: E402
from bots_run import _append, _lines, _read, _write  # noqa: E402

RULE_V = 1              # 고르기 · 판정 규칙이 바뀌면 올린다(전망 줄마다 적힘). AI 가 방향을 정하는 갈래는 RULE_AI
RULE_AI = 2
REST, SAME, DAYS = 10, 20, 20
PER_DAY, PER_MARKET = 5, 3
STEPS, PICK_MAX = (3, 5, 7, 10, 15, 20, 30, 50), 6
BARS = 2520
FEW = 10                # 지난 횟수가 이보다 적으면 비율 대신 횟수만
LATE = 5                # 판정일 뒤 이만큼 지나도 종가가 없으면 `판정 못 함`
INDEX = {"us": ("^GSPC", "S&P 500"), "kr": ("^KS11", "코스피")}
UP, DN = "상승", "하락"
OPP = {UP: DN, DN: UP}


# ---------------------------------------------------------------- 대상

def index_px(board, name=None):
    b = board.bench.get(name or T.BENCH.get(board.m, "KOSPI")) or {}
    return b if b.get("px") and b.get("d0") else None


def target_file(board, code):
    """종목 · 업종 펀드 · 지수의 종가 줄 {d0, dd, px} — 없으면 None."""
    return index_px(board) if code == INDEX[board.m][0] else board.file(code)


def closes(board, code):
    """[(날짜, 종가)] — 분할이 있으면 파일의 앞 날 종가도 함께 고쳐져 있어 한 줄 안에서만 견준다."""
    f = target_file(board, code)
    if not f or not f.get("d0"):
        return []
    d0 = dt.date.fromisoformat(f["d0"])
    return [((d0 + dt.timedelta(days=k)).isoformat(), p) for k, p in zip(f["dd"], f["px"]) if p]


def symbol(board, code):
    """야후 심볼."""
    if code.startswith("^") or code in board.etf:
        return code
    if board.m == "us":
        return code.replace(".", "-")
    return code + (".KQ" if (board.file(code) or {}).get("mk") == "KOSDAQ" else ".KS")


def price(board, code, v):
    return f"{v:,.1f}" if code.startswith("^") else f"{v:,.0f}원" if board.m == "kr" else f"{v:,.2f}달러"


# ---------------------------------------------------------------- 신호 (어제는 아니고 오늘)

def sold(rule, board, code):
    """그 투자법의 매도 조건에 걸렸나 — 가격 · 재무 조건만(매수 가격 기준 손절 · 익절 · 날수 · 과매도 되돌림은 전망이 아니다)."""
    for x in rule.get("exit") or []:
        if x["kind"] == "where" and not x["name"].startswith("rsi"):
            v = board.value(code, x["name"])
            if v is not None and T.OPS[x["op"]](v, x["value"]):
                return True
        if x["kind"] == "fails":
            vals = [board.value(code, n) for n, _, _ in x["where"]]
            if None not in vals and sum(T.OPS[op](v, w) for v, (_, op, w) in zip(vals, x["where"])) < x["min"]:
                return True
    return False


def calm_level(rule, v):
    return next(i for i, (top, _) in enumerate(rule["size"]["levels"]) if top is None or v <= top)


def look(rule, card, board, codes, held):
    """이 사람의 오늘 상태 {"now": …} — 재료가 없으면 None(다음 날은 견줄 어제가 없는 것으로 본다)."""
    kind = card["kind"]
    if kind == "list":
        if T.lacks(rule, board, codes):
            return None
        return {"now": [c for c, _ in T.pick(rule, board, codes)],
                "bad": sorted(c for c in held if board.fresh(c) and sold(rule, board, c)), "held": sorted(held)}
    if kind == "trend":
        v = board.bench_value("above:200")
        return None if v is None else {"now": v > 0}
    if kind == "calm":
        v = board.bench_value("calm:20,250")
        return None if v is None else {"now": calm_level(rule, v)}
    if kind == "flow":
        got = board.facts.sectors("flow20") if board.facts else None
        return None if got is None else {"now": [n for n, v in got[:2] if v > 0]}
    if kind == "best":
        got = T.best_market(rule, board, cal)
        return None if not got else {"now": got[0] or ""}
    return None


def fresh_signals(rule, card, board, was, now):
    """[(코드, 방향)] — was = 바로 앞 거래일의 상태. 없으면 빈 목록."""
    if not was or not now:
        return []
    kind, idx = card["kind"], INDEX[board.m][0]
    a, b = was["now"], now["now"]
    if kind == "list":
        return [(c, UP) for c in b if c not in a] + [(c, DN) for c in now["bad"] if c in was["held"] and c not in was["bad"] and c not in b]
    if a == b:
        return []
    if kind == "trend":
        return [(idx, UP if b else DN)]
    if kind == "calm":
        return [(idx, UP if b < a else DN)]
    if kind == "flow":
        etf = {v: k for k, v in F.taxonomy.SECTORS.items()}
        return [(etf[n], UP) for n in b if n not in a and n in etf]
    if kind == "best":      # 더 많이 상승한 나라가 이 시장이 된 때 = 상승 · 두 나라 다 상승하지 못해 이 시장에서 빠진 때 = 하락
        return [(idx, UP)] if b == board.m else [(idx, DN)] if not b and a == board.m else []
    return []


def check_signal(rid, card, board, order):
    """한 달에 1번 점검일인 사람 — 지수가 200일 평균보다 위면 상승, 아래면 하락. 지수를 보는 사람은 달마다 한국 · 미국을 번갈아."""
    if card["target"] == "index":
        if ("kr", "us")[(int(board.day[5:7]) + order) % 2] != board.m:
            return []
        code = INDEX[board.m][0]
    else:
        code = card["target"]
        if board.m != "us" or not board.fresh(code):
            return []
    if T._nth_session(board.m, board.day, cal) != card["nth"]:
        return []
    px = (target_file(board, code) or {}).get("px") or []
    v = board._series(px, "above", "200", None) if code.startswith("^") else None
    return [(code, None if v is None else UP if v > 0 else DN)]     # 펀드 일봉은 몇 주 치뿐 — 방향은 10년 일봉을 받은 뒤 정한다


def target_open(market, code, last, day):
    """이 대상에 오늘 전망을 낼 수 있나 — 종목 · 업종 펀드는 20거래일에 1명, 지수는 대상이 둘뿐이라 하루 1명."""
    return not last or cal.add_sessions(market, last, 1 if code.startswith("^") else SAME) <= day


# ---------------------------------------------------------------- 지난 기록

class History:
    """10년 일봉(분할 · 배당 반영) {심볼: DataFrame(close, volume)} — 시험용 파일 또는 야후."""

    def __init__(self, day, folder=""):
        self.day, self.memo, self.local = day, {}, {}
        for m in ("kr", "us") if folder else ():
            with open(os.path.join(folder, f"bars_{m}.pkl"), "rb") as f:
                self.local.update(pickle.load(f))

    def get(self, sym):
        if sym not in self.memo:
            try:
                self.memo[sym] = self._clean(self.local.get(sym) if self.local else self._yahoo(sym))
            except Exception as e:  # noqa: BLE001
                print(f"[forecast] {sym} 10년 일봉 실패 — {type(e).__name__}")
                self.memo[sym] = None
        return self.memo[sym]

    def _yahoo(self, sym):
        import yfinance as yf
        d = yf.Ticker(sym).history(period="12y", interval="1d", auto_adjust=True)
        d.index = d.index.tz_localize(None).normalize()
        d = d.rename(columns=str.lower)
        if not len(d) or (dt.date.fromisoformat(self.day) - d.index[-1].date()).days > 7:
            raise ValueError("늦은 일봉")
        return d

    def _clean(self, d):
        if d is None or not len(d):
            return None
        d = d[["close", "volume"]].astype(float)
        d = d[(d["close"] > 0) & (d.index <= pd.Timestamp(self.day))]
        d = d[~d.index.duplicated(keep="last")].sort_index()
        return d if len(d) >= 500 else None


def reach(a, days=DAYS):
    """날마다 그 뒤 days 거래일 종가의 (가장 높은 %, 가장 낮은 %) — 뒤가 다 찬 날만."""
    v = np.asarray(a, float)
    w = np.lib.stride_tricks.sliding_window_view(v[1:], days)[:len(v) - days]
    return w.max(1) / v[:len(w)] - 1, w.min(1) / v[:len(w)] - 1


def widths(hi, lo, way, start):
    """(폭, 10번 중 n번) — start 부터 위로, 10번 중 PICK_MAX 번 이하인 첫 폭."""
    for p in STEPS:
        n = int(round(float((hi >= p / 100).mean() if way == UP else (lo <= -p / 100).mean()) * 10))
        if p >= start and n <= PICK_MAX:
            return p, n
    return None


def condition(kind, d, ix, way, now):
    """지난 날마다 조건이 맞았나(불 줄)와 기록 문장의 주어. now = 오늘 값(순위 조건을 값으로 바꿔 셀 때)."""
    c, ma = d["close"], lambda n: d["close"].rolling(n).mean()  # noqa: E731
    off = c / c.rolling(252, min_periods=200).max() - 1
    rel = (c / c.shift(60) - ix / ix.shift(60)) * 100 if ix is not None else None
    if kind == "rel60":     # 순위는 지난 명단을 알 수 없어, 오늘 앞선 만큼을 기준으로 센다
        line = int(now)
        return rel >= line, f"최근 60거래일 상승률이 지수를 {line}%포인트 이상 새로 앞선 때"
    if kind == "oversold":
        rsi = pd.Series(tech_signals._rsi(list(c), 14), index=c.index, dtype=float)
        return (off < -.30) & (rsi < 30), "이 조건이 새로 맞은 때"
    if kind == "near_high":
        return (off >= -.03) & (d["volume"] / d["volume"].shift(1).rolling(20).mean() <= 1.2), "이 조건이 새로 맞은 때"
    if kind == "off_high10":
        return off <= -.10, "이 조건이 새로 맞은 때"
    if kind in ("ma_up", "ma_down"):
        up = ma(20) > ma(60)
        return up if kind == "ma_up" else ma(20) < ma(60), "이 조건이 새로 맞은 때"
    if kind in ("five", "five_down"):
        ok = sum(x.astype(int) for x in (c > ma(200), c > ma(50), rel > 0, off >= -.25, c / c.rolling(252, min_periods=200).min() - 1 > .30))
        return (ok == 5, "다섯 칸을 새로 모두 통과한 때") if kind == "five" else ((ok < 3) & ma(200).notna(), "통과한 칸이 새로 3개보다 적어진 때")
    if kind in ("ma200", "ma200_all"):
        return (c > ma(200) if way == UP else c < ma(200)), "이 조건이 새로 맞은 때"
    if kind == "calm":
        mv = c.pct_change().abs()
        r = mv.rolling(20).mean() / mv.rolling(250).mean()
        return (r <= .9 if now == 0 else r > 1.1 if now == 2 else (r > .9) & (r <= 1.1)), "이 단계로 새로 바뀐 때"
    if kind == "best":
        a, b = c / c.shift(230), ix / ix.shift(230)
        return (a > b) & (a > 1), "230거래일 상승률이 다른 나라 지수를 새로 앞선 때"
    raise ValueError(kind)


def past_record(card, d, ix, way, start, now):
    """지난 기록 → {pct, n10, base, n, hit, opp, days, sent, bad} — sent 는 글에 그대로 옮기는 문장(코드가 끝까지 씀)."""
    a = d["close"].iloc[-(BARS + DAYS):]
    hi, lo = reach(a)
    got = widths(hi, lo, way, start)
    if not got:
        return None
    p, n10 = got
    q = p / 100
    win, lose = (hi >= q, lo <= -q) if way == UP else (lo <= -q, hi >= q)
    base = float(win.mean() * 100)
    years = "지난 10년" if len(win) >= BARS * .95 else f"일봉이 있는 지난 약 {max(1, round(len(win) / 252))}년"
    out = {"pct": p, "n10": n10, "base": round(base, 1), "days": len(win), "to": a.index[-1].date().isoformat()}
    tail = f"그 뒤 {DAYS}거래일 안에 종가가 {p}% 이상 {way}한 적이 있는"
    if card.get("plain"):       # 투자법 신호와 반대 방향 — 조건의 지난 때가 없어 모든 거래일만
        out["sent"] = f"{years} 모든 거래일을 재면, {tail} 날은 {base:.1f}%입니다."
        return out
    if not card.get("rec"):
        out["sent"] = (f"이 조건은 {card['no_rec']} 지난 때를 따로 세지 못했습니다. 조건과 상관없이 {years} 모든 거래일을 재면, "
                       f"{tail} 날은 {base:.1f}%입니다.")
        return out
    ok, who = condition(card["rec"], d, ix, way, now)
    ok = ok.reindex(a.index).fillna(False).to_numpy(bool)[:len(win)]
    if card["rec"] == "ma200_all":      # 점검일 = 조건이 새로 맞은 날이 아니라 그 상태인 날 전부
        n, k = int(ok.sum()), int((win & ok).sum())
        if not n:
            return None
        r = k / n * 100
        s = (f"{years} 동안 200일 평균보다 {'위' if way == UP else '아래'}였던 날은 {n:,}일이고, {tail} 날은 {r:.1f}%입니다. "
             f"조건과 상관없이 모든 거래일을 재면 이 비율은 {base:.1f}%입니다.")
        out.update(n=n, hit=k, opp=int((lose & ok).sum()))
    else:
        ev = []
        for i in range(1, len(ok)):
            if ok[i] and not ok[i - 1] and (not ev or i - ev[-1] >= DAYS):
                ev.append(i)
        n, k, o = len(ev), int(win[ev].sum()) if ev else 0, int(lose[ev].sum()) if ev else 0
        out.update(n=n, hit=k, opp=o)
        if not n:
            out["sent"] = f"{years} 동안 {who}는 없었습니다. 조건과 상관없이 모든 거래일을 재면, {tail} 날은 {base:.1f}%입니다."
            return out
        r = k / n * 100
        s = (f"{years} 동안 {who}는 {n}번 있었고, {tail} 경우는 {k}번{f'({r:.1f}%)' if n >= FEW else ''}입니다. "
             f"조건과 상관없이 모든 거래일을 재면 이 비율은 {base:.1f}%입니다. 같은 {n}번 가운데 {p}% 이상 {OPP[way]}한 적이 있는 경우는 {f'{o}번입니다' if o else '없습니다'}.")
        if n < FEW:
            s += f" 횟수가 {n}번뿐이라 표본이 적습니다."
    if r < base:
        s, out["bad"] = s + f" 이 기록은 {way} 전망에 불리합니다.", True
    out["sent"] = s
    return out


# ---------------------------------------------------------------- 글 재료 (문장 조각 — 수치는 소수점 한 자리까지)

def _move(v, unit="%"):
    return f"{abs(v):,.1f}{unit} {'상승' if v >= 0 else '하락'}"


def _yoy(what, q):
    """분기 값과 한 해 전 값 → 조각. 적자가 끼면 % 대신 말로."""
    if not q or q[1] is None or not q[2]:
        return None
    new, old = q[1], q[2]
    if old > 0 >= new:
        return f"최근 분기 {what}은 1년 전 흑자에서 적자로 바뀜", -1
    if old < 0 < new:
        return f"최근 분기 {what}은 1년 전 적자에서 흑자로 바뀜", 1
    if old < 0:
        return f"최근 분기 {what}은 적자이고, 적자가 1년 전보다 {'줄어듦' if new > old else '늘어남'}", 1 if new > old else -1
    v = (new / old - 1) * 100
    if v >= 900:
        return f"최근 분기 {what}은 1년 전의 {new / old:,.1f}배", 1
    return f"최근 분기 {what}은 1년 전보다 {abs(v):,.1f}% {'증가' if v >= 0 else '감소'}", 1 if v >= 0 else -1


def say(board, code, name, px=None):
    """값 이름 → (조각, 상승 쪽이면 1 · 하락 쪽이면 -1 · 어느 쪽도 아니면 0). 값이 없으면 None."""
    if name in ("rev_yoy", "op_yoy", "ni_yoy"):
        k, w = {"rev_yoy": ("rev", "매출"), "op_yoy": ("opinc", "영업이익"), "ni_yoy": ("ni", "순이익")}[name]
        return _yoy(w, board.facts._quarter(code, k)) if board.facts else None
    if name == "newq":
        return ("최근 7일 안에 새 실적이 나옴", 0) if board.value(code, "newq") is not None else None
    if px is not None:      # 지수 · 업종 펀드 — 종가 줄에서
        key, _, arg = name.partition(":")
        v = (px[-1] / max(px[-252:]) - 1) * 100 if key == "off_hi" else (px[-1] / px[-2] - 1) * 100 if key == "chg" else board._series(px, key, arg, None) if key in ("ret", "above") else None
        file = {"hi": max(px[-252:])}
    else:
        v, file = board.value(code, name), board.file(code) or {}
        if name == "off_hi" and v is not None and file.get("hi"):
            v = (file["c"] / file["hi"] - 1) * 100
    if v is None:
        return None
    pr = lambda x: price(board, code, x)  # noqa: E731
    key, _, arg = name.partition(":")
    line = px if px is not None else board.px(code)
    if key == "chg":
        return f"{int(board.day[5:7])}월 {int(board.day[8:])}일 하루 {_move(v)}", 1 if v >= 0 else -1
    if key == "ret":
        return f"최근 {arg}거래일 {_move(v)}", 1 if v >= 0 else -1
    if key == "rel":
        ix = "S&P 500" if board.m == "us" else "코스닥" if file.get("mk") == "KOSDAQ" else "코스피"
        return f"최근 {arg}거래일 {ix}보다 {abs(v):,.1f}%포인트 {'앞섬' if v >= 0 else '뒤처짐'}", 1 if v >= 0 else -1
    if key == "above":
        avg = "" if code in board.etf else f" {pr(sum(line[-int(arg):]) / int(arg))}"      # 펀드는 배당을 뺀 일봉이라 가격은 적지 않는다
        return f"{arg}일 평균{avg}보다 {abs(v):,.1f}% {'위' if v >= 0 else '아래'}", 1 if v >= 0 else -1
    if key == "off_hi":
        top = "" if code in board.etf else f" {pr(file['hi'])}"
        return (f"1년 최고가{top}보다 {abs(v):,.1f}% 낮음", 1 if v >= -5 else -1) if v <= -0.05 else ("종가 기준 1년 최고가", 1)
    if key == "off_lo":
        return f"1년 최저가보다 {v:,.1f}% 위", 1
    if key in ("cross", "ma", "xdown"):
        a, b = (int(x) for x in arg.split(","))
        return f"{a}일 평균 {pr(sum(line[-a:]) / a)}, {b}일 평균 {pr(sum(line[-b:]) / b)}", 0
    if key == "calm":
        return f"최근 20거래일 하루 움직임이 지난 1년 평균의 {v:.2f}배", 0
    if key == "vol":
        return f"거래량은 평소의 {v:.2f}배", 0
    if key == "rsi":
        return f"상대강도지수(14일) {v:.1f}", 0
    unit = {"move": ("평소 하루 움직임 {:.1f}%", 0), "eps": None, "per": ("최근 1년 이익의 {:.1f}배 가격", 0), "pbr": ("회사 순자산의 {:.1f}배 가격", 0),
            "opm": ("지난 4분기 영업이익률 {:.1f}%", 1), "black": ("지난 4분기 가운데 {:.0f}분기 흑자", 1), "roc": ("자본수익률 {:.1f}%", 1),
            "ey": ("이익수익률 {:.1f}%", 1), "gpa": ("지난 4분기 매출총이익은 자산의 {:.1f}%", 1), "buy": ("지난 1년 자사주 매입 금액은 시가총액의 {:.1f}%", 1),
            "dy": ("지난 1년 배당은 시가총액의 {:.1f}%", 1), "dup": ("배당 지급액이 {:.0f}년 이어서 증가", 1), "score": ("재무제표 여덟 항목 가운데 {:.0f}개 통과", 1),
            "grow": ("최근 1년 순이익이 1년 전보다 {:.1f}% 증가", 1), "peg": ("주가수익비율을 이익 성장률로 나눈 값 {:.2f}", 0)}
    if key == "eps":
        return f"증권사 이익 전망 평균이 한 달 전보다 {abs(v):,.1f}% {'높아짐' if v >= 0 else '낮아짐'}", 1 if v >= 0 else -1
    if key == "grow" and v >= F.GROW_MAX:
        return "최근 1년 순이익이 1년 전의 2배 이상", 1
    if key == "opm" and v < 0:
        return "지난 4분기 영업이익 합이 적자", -1
    return (unit[key][0].format(v), unit[key][1]) if unit.get(key) else None


MORE = ("chg", "ret:20", "ret:60", "rel:60", "above:200", "off_hi", "rev_yoy", "op_yoy", "per")


def materials(rule, card, board, code, way, long_px=None):
    """(오늘 실제 값 조각들, 전망과 같은 쪽 조각들, 반대쪽 · 알아 둘 조각들)."""
    px = long_px if long_px is not None else (target_file(board, code) or {}).get("px") if code.startswith("^") else None
    if card["kind"] == "list":
        if way == UP:
            p = rule["pick"]
            names = [w[0] for w in p.get("where") or []] + [n for n, _ in p.get("rank") or []] + [p.get("sort", "cap")]
        else:
            names = [n for x in rule["exit"] for n in ([x["name"]] if x["kind"] == "where" else [w[0] for w in x.get("where") or []])]
    else:
        names = {"calm": ["calm:20,250"]}.get(card["kind"], ["above:200"])
    names = [n for n in dict.fromkeys(names) if n != "cap"]
    now = [s[0] for s in (say(board, code, n, px) if not (px is not None and n.startswith("calm")) else
                          (f"최근 20거래일 하루 움직임이 지난 1년 평균의 {board.bench_value(n):.2f}배", 0) for n in names) if s]
    if card["kind"] == "flow":
        now = [f"최근 20거래일 순유입 {v / 1e8:,.1f}억 달러" for n, v in board.facts.sectors("flow20") if F.taxonomy.SECTORS.get(code) == n]
    if card["kind"] == "best":
        got = T.best_market(rule, board, cal)
        now = [f"지난달 말까지 230거래일 {'한국' if m == 'kr' else '미국'} 지수 {_move(v)}" for m, v in got[1].items()] if got else []
    same, other = [], []
    for n in MORE:
        if n in names or (px is not None and n in ("rel:60", "rev_yoy", "op_yoy", "per")):
            continue
        s = say(board, code, n, px)
        if s:
            (same if s[1] == (1 if way == UP else -1) else other).append(s[0])
    earn = ((board.file(code) or {}).get("earn") or {}).get("date") if px is None else None
    if earn and earn > board.day:
        other.append(f"다음 실적 발표 {int(earn[5:7])}월 {int(earn[8:])}일")
    return now, same, other


# ---------------------------------------------------------------- 판정

def verdict_of(f, board, line=None):
    """진행 중인 전망 하나 → 판정 줄 또는 None(아직). line = [(날짜, 종가)] 를 주면 그 줄로(회원 전망 — 간단 종목 파일에 없는 대상)."""
    line = line or closes(board, f["code"])
    by = dict(line)
    out = {"kind": "판정", "no": f["no"], "day": board.day, "mkt": f["mkt"], "code": f["code"], "rule_v": f["rule_v"], **({"conf": f["conf"]} if f.get("conf") else {})}
    if f["day"] in by:
        far = 0.0
        for d, p in line:
            if not f["day"] < d <= f["until"]:
                continue
            v = (p / by[f["day"]] - 1) * 100 * (1 if f["dir"] == UP else -1)
            far = max(far, v)
            if v >= f["pct"] - 1e-6:
                return {**out, "result": "맞음", "hit_day": d, "close": p, "far": round(v, 2), "pts": max(1, 10 - f["n10"])}
        if line and line[-1][0] >= f["until"]:
            return {**out, "result": "틀림", "far": round(far, 2), "pts": 0}
    if cal.add_sessions(f["mkt"], f["until"], LATE) <= board.day:
        return {**out, "result": "판정 못 함", "why": "종가가 없음"}
    return None


# ---------------------------------------------------------------- 하루

def cap_usd(board, code, fx):
    return (board.value(code, "cap") or 0) / (fx if board.m == "kr" else 1) if not code.startswith("^") and code not in board.etf else 9e15


def ledger_key(board, code):
    """재료 장부(cause_ledger)의 대상 열쇠 — 지수 = 시장 · 업종 펀드 = 업종 코드 · 한국 종목 = `005930.KS` 꼴 · 미국 종목 = 기호."""
    if code.startswith("^"):
        return board.m
    return code if code in board.etf or board.m == "us" else symbol(board, code)


def mats_strength(mats):
    """차린 재료가 얼마나 굳은가(큰 것이 먼저) — (대상 자신의 굳은 사실 수, 대상 자신의 방향 붙은 재료 수)."""
    own = [g for g in mats["items"] if not g["layer"] and g["side"] in ("up", "down")]
    return sum(g["cls"] == "hard" for g in own), len(own)


def run(data, facts, bots, state, market, bars="", history=None, judge=None, post=None, serve=None):
    """judge = AI 판단(전망 후보 → {ok, dir, conf, title, text, …}) — 주면 갈래 2 · post = 서버에 올리기(전망 줄 → 전망 번호) · serve = 재료 차림(시험에서 바꿔 끼움)."""
    board = T.Board(data, market)
    day = board.day
    if not day or not cal.is_session(market, day):
        return {"day": day, "skip": "재료의 기준일이 거래일이 아님"}
    st = _read(os.path.join(state, "state.json"), {"done": {}, "who": {}, "last": {}, "target": {}})
    if st["done"].get(market, "") >= day:
        return {"day": day, "skip": "이미 한 날"}
    wallets, seen = _read(os.path.join(bots, "wallets.json"), {}), _read(os.path.join(bots, "seen.json"), {})
    codes = _read(os.path.join(bots, "universe.json"), {}).get(market) or []
    if not codes or not wallets:
        return {"day": day, "skip": "모의투자 상태를 읽지 못함"}
    rules = {r["id"]: r for r in _read(os.path.join(EXP, "mock-invest", "rules_members.json"), {})["rules"]}
    book = _read(os.path.join(HERE, "forecast_cards.json"), {})
    cards = {k: ({**book["check"], **c} if c["kind"] == "check" else c) for k, c in book["rules"].items()}
    who = {p["id"]: p["name"] for p in _read(os.path.join(EXP, "comments", "personas.json"), {})["people"]}
    board.facts = F.Facts(facts, board)
    board.facts.seen = seen.get(market) or {}
    board.others = {m: T.Board(data, m) for m in ("kr", "us") if m != market}
    if market == "us":
        board.etf = F.etf_files(facts, market, day, set(F.taxonomy.SECTORS))
    hist = history or History(day, bars)
    fx = 1400       # 한 사람 신호가 여럿일 때 큰 종목을 고르는 어림 — 한 시장 안에서만 견줘 값은 순서에 영향이 없다
    lines = []

    # 1) 판정 먼저
    live, still = _read(os.path.join(state, "open.json"), []), []
    for f in live:
        v = verdict_of(f, board) if f["mkt"] == market else None
        lines.append(v) if v else still.append(f)

    # 2) 신호
    yesterday, sig, note = cal.prev_session(market, day), {}, {}
    checks = [k for k, c in cards.items() if c["kind"] == "check"]
    for rid, card in cards.items():
        if card["kind"] == "check":
            sig[rid] = check_signal(rid, card, board, checks.index(rid))
            continue
        if card["kind"] == "calm" and market != "kr" or card["kind"] == "flow" and market != "us" or market not in rules[rid]["markets"]:
            continue
        held = {c for c, p in (wallets.get(rid) or {}).get("pos", {}).items() if p["mkt"] == market}
        now, box = look(rules[rid], card, board, codes, held), st["who"].setdefault(rid, {})
        was = box.get(market)
        if now is None and card["kind"] == "best" and was:      # 한 달에 한 번 바뀌는 값 — 달 중간에 1년치 종가 줄이 모자라면 앞 상태를 이어 쓴다
            now = {"now": was["now"]}
        if now is None:
            note[rid] = "재료 없음"
            box.pop(market, None)
            continue
        if was and was["day"] == yesterday:
            sig[rid] = fresh_signals(rules[rid], card, board, was, now)
        else:
            note[rid] = "어제 목록 없음 — 오늘 것만 저장"
        box[market] = {"day": day, **now}

    # 3) 줄이기
    past = [x for x in _lines(os.path.join(state, "records")) if x["kind"] == "전망"]
    left = min(PER_MARKET, PER_DAY - sum(x["day"] == day for x in past))
    rested = lambda rid: not st["last"].get(rid) or cal.add_sessions(market, st["last"][rid], REST) <= day  # noqa: E731
    open_t = lambda c: target_open(market, c, st["target"].get(c), day)  # noqa: E731
    made, skipped = [], []
    order = sorted((r for r, s in sig.items() if s), key=lambda r: (st["last"].get(r, ""), hashlib.sha256((day + r).encode()).hexdigest()))
    if judge:       # 갈래 2 — 후보마다 재료를 차리고, 계기 · 재료가 굳은 차례로 AI 에게 묻는다
        if serve is None:
            import forecast_mats
            serve = forecast_mats.serve
        cands = []
        for i, rid in enumerate(order):
            if not rested(rid):
                note[rid] = "쉬는 중"
                continue
            cand = sorted((x for x in sig[rid] if open_t(x[0])), key=lambda x: -cap_usd(board, x[0], fx))
            if not cand:
                note[rid] = "오늘 같은 지수를 다른 사람이 냄" if all(x[0].startswith("^") for x in sig[rid]) else "같은 대상을 다른 사람이 냄"
                continue
            code, way = cand[0]
            file = target_file(board, code) or {}
            nm = INDEX[market][1] if code.startswith("^") else f"미국 {F.taxonomy.SECTORS[code]} 업종 펀드({code})" if code in board.etf else file.get("n") or code
            try:
                mats = serve(ledger_key(board, code), day, INDEX[market][1] if code.startswith("^") else F.taxonomy.SECTORS[code] if code in board.etf else nm, file.get("en") or "")
            except Exception as e:  # noqa: BLE001
                note[rid] = f"재료 장부를 읽지 못함 — {type(e).__name__}"
                continue
            if not mats["own"]:
                note[rid] = "자기 재료 없음 — 싣지 않음"
                skipped.append({"id": rid, "code": code, "sig": way, "why": "자기 재료 없음", "items": len(mats["items"])})
                continue
            cands.append((cards[rid]["kind"] == "check", tuple(-v for v in mats_strength(mats)), i, rid, code, way, mats))
        for _, _, _, rid, code, way, mats in sorted(cands, key=lambda c: c[:3]):
            if left <= 0:
                note[rid] = "하루 상한"
                skipped.append({"id": rid, "code": code, "sig": way, "why": "하루 상한", "items": len(mats["items"])})
                continue
            if not open_t(code):
                note[rid] = "같은 대상을 다른 사람이 냄"
                continue
            f = forecast(rid, who[rid], rules[rid], cards[rid], board, hist, code, way, both=True)
            if isinstance(f, str):
                note[rid] = f
                continue
            f["mats"] = {"from": mats["from"], "own": mats["own"], "items": mats["items"], "cut": len(mats["cut"]), "cut_rows": mats["cut"]}
            got = judge(f)
            if not got.get("ok"):
                note[rid] = "글을 싣지 못함 — " + " / ".join(got.get("why") or [])[:200]
                skipped.append({"id": rid, "code": code, "sig": f["sig"], "why": "검사에 걸림 · AI 실패", "detail": got.get("why"), "model": got.get("model"), "items": len(mats["items"])})
                continue
            rec = f.pop("recs")[got["dir"]]
            f.update(dir=got["dir"], pct=rec["pct"], n10=rec["n10"], rec=rec, rule_v=RULE_AI,
                     **{k: got.get(k) for k in ("conf", "conf_ai", "support", "against", "note", "title", "text", "pieces", "model", "tries", "prompt_v", "mended") if k in got})
            if post:
                try:
                    f["posted"] = post(f)
                except Exception as e:  # noqa: BLE001
                    f["post_err"] = str(e)[:200]
                    print(f"::warning::[forecast] {f['no']} 서버에 올리지 못함 — {f['post_err']}")
            made.append(f)
            left -= 1
            st["last"][rid] = st["target"][code] = day
        order = []
    for rid in order:
        if left <= 0:
            note[rid] = "하루 상한"
            continue
        if not rested(rid):
            note[rid] = "쉬는 중"
            continue
        cand = sorted((x for x in sig[rid] if open_t(x[0])), key=lambda x: -cap_usd(board, x[0], fx))
        if not cand:
            note[rid] = "오늘 같은 지수를 다른 사람이 냄" if all(x[0].startswith("^") for x in sig[rid]) else "같은 대상을 다른 사람이 냄"
            continue
        f = forecast(rid, who[rid], rules[rid], cards[rid], board, hist, *cand[0])
        if isinstance(f, str):
            note[rid] = f
            continue
        made.append(f)
        left -= 1
        st["last"][rid] = st["target"][f["code"]] = day

    lines.append({"kind": "하루", "day": day, "mkt": market, "rule_v": RULE_AI if judge else RULE_V, "signals": {k: v for k, v in sig.items() if v}, "note": note, "made": [f["no"] for f in made],
                  **({"skipped": skipped} if judge else {})})
    lines += made
    keep = ("no", "id", "mkt", "code", "dir", "pct", "n10", "day", "until", "close", "rule_v", "conf")
    still += [{k: f[k] for k in keep if k in f} for f in made]
    st["done"][market] = day
    _append(os.path.join(state, "records", f"{day[:7]}.jsonl"), lines)
    _write(os.path.join(state, "open.json"), still)
    _write(os.path.join(state, "state.json"), st)
    return {"day": day, "market": market, "신호": sum(len(v) for v in sig.values()), "신호 있는 사람": sum(bool(v) for v in sig.values()), "전망": [f"{f['name']} {f['nm']} {f['dir']} {f['pct']}% ({f['n10']}/10)" + (f" · 신호 {f['sig']} · 자신감 {f['conf']} · {'올림' if f.get('posted') else '안 올림'}" if judge else "") for f in made],
            **({"싣지 않음": [f"{who[x['id']]} {x['code']} — {x['why']}" for x in skipped]} if judge else {}),
            "판정": sum(x["kind"] == "판정" for x in lines), "진행 중": len(still), "재료 없음": [who[k] for k, v in note.items() if v == "재료 없음"]}


def forecast(rid, name, rule, card, board, hist, code, way, both=False):
    """전망 줄 하나 — 못 만들면 까닭(글자). both = 두 방향의 폭 · 기록 문장을 모두 센다(recs) — 방향은 AI 가 정하고, 투자법 신호의 방향은 sig 에 남긴다. 신호와 반대 방향은 모든 거래일 비율만."""
    d = hist.get(symbol(board, code))
    if d is None:
        return "10년 일봉을 받지 못함"
    is_index, etf = code.startswith("^"), code in board.etf
    long_px = list(d["close"].iloc[-253:]) if etf else None
    if way is None:         # 업종 펀드 점검일 — 200일 평균을 10년 일봉으로
        way = UP if d["close"].iloc[-1] > d["close"].iloc[-200:].mean() else DN
    c = card if way == UP or card["kind"] == "check" else {**card, "no_rec": None, "rec": None, **card["down"]}
    ix, now_v = None, None
    if c.get("rec") in ("rel60", "five", "five_down"):
        file = board.file(code) or {}
        ix = hist.get("^GSPC" if board.m == "us" else "^KQ11" if file.get("mk") == "KOSDAQ" else "^KS11")
    elif c.get("rec") == "best":
        ix = hist.get(INDEX["us" if board.m == "kr" else "kr"][0])
    if c.get("rec") in ("rel60", "five", "five_down", "best"):
        if ix is None:
            return "지수 10년 일봉을 받지 못함"
        ix = ix["close"].reindex(d.index).ffill()
    if c.get("rec") == "rel60":
        now_v = board.value(code, "rel:60")
    if c.get("rec") == "calm":
        now_v = calm_level(rule, board.bench_value("calm:20,250"))
    rec = past_record(c, d, ix, way, 3 if is_index else 5, now_v)
    if not rec:
        return "과거 기록을 세지 못함"
    f = target_file(board, code)
    nm = INDEX[board.m][1] if is_index else f"미국 {F.taxonomy.SECTORS[code]} 업종 펀드({code})" if etf else f["n"]
    now, same, other = materials(rule, card, board, code, way, long_px)
    cond = c["cond"].format(target=f"{nm}{'가' if nm == '코스피' else '이'}") if card["kind"] == "check" else c["cond"]
    return {"kind": "전망", "no": f"{board.day}-{board.m}-{rid[-2:]}", "id": rid, "name": name, "way": rule["name"], "mkt": board.m, "code": code, "nm": nm,
            "dir": way, "pct": rec["pct"], "n10": rec["n10"], "days": DAYS, "day": board.day, "until": cal.add_sessions(board.m, board.day, DAYS),
            "close": f["px"][-1], "price": price(board, code, f["px"][-1]), "cond": cond, "why": c["why"], "now": now, "same": same, "other": other,
            "rec": rec, "rule_v": RULE_V,
            **({"sig": way, "trig": "check" if card["kind"] == "check" else "cond", "etf": etf, "en": (f or {}).get("en") or "", "recs": {way: rec, **({OPP[way]: o} if (o := past_record({"plain": True}, d, None, OPP[way], 3 if is_index else 5, None)) else {})}} if both else {})}


def main():
    ap = argparse.ArgumentParser()
    for k in ("data", "facts", "bots", "state"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--market", required=True, choices=["kr", "us"])
    ap.add_argument("--bars", default="")
    ap.add_argument("--judge", action="store_true", help="방향 · 자신감 · 글을 AI 가 정한다(갈래 2)")
    ap.add_argument("--no-post", action="store_true", help="--judge 에서 서버에 올리지 않고 기록만")
    a = ap.parse_args()
    judge = post = None
    if a.judge:
        import tempfile
        import cause_market
        import forecast_ai
        import state_git
        judge, post = forecast_ai.judge_forecast, None if a.no_post else forecast_ai.poster()
        tmp = tempfile.mkdtemp(prefix="fc-ledger-")      # 재료 장부 = 상태 저장소의 기록 브랜치들(원격 `state`) — 얕게 받아 거기서 읽는다
        try:
            cause_market.fetch_records(tmp)
            state_git.ROOT = tmp
        except Exception as e:  # noqa: BLE001 — 장부를 못 받은 날은 전망을 새로 내지 않고(까닭이 기록에 남음) 판정만 한다
            print(f"::warning::[forecast] 재료 장부를 받지 못함 — 새 전망 없이 판정만: {e!r}"[:300])
            judge = lambda f: {"ok": False, "why": ["재료 장부를 받지 못함"]}  # noqa: E731
    print("[forecast]", json.dumps(run(a.data, a.facts, a.bots, a.state, a.market, a.bars, judge=judge, post=post), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
