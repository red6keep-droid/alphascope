"""가상 투자자 댓글의 재료 — 그 사람의 지금 투자 상황 · 사연 조각 (AI 없음).

투자 기록 = 공개 브랜치 quick-bots 의 bots.json(순위) · bots/<id>.json(모의투자) · hold/<id>.json(보유 종목 지갑).
대기 주문 = 비공개 상태 폴더의 trial30/wallets.json · hold30/wallets.json (환경 변수 CHAR_ORDERS_DIR — 없으면 거래 계획 없이 쓴다).
로컬 시험은 CHAR_INVEST_DIR 에 bots_public.py 가 만든 폴더를 준다.

손익 · 거래 · 계획은 여기서 뽑은 사실만 AI 에게 간다 — AI 가 지어내지 않게 숫자는 어림(소수점 없음)으로 미리 바꾼다.
"""
import datetime
import json
import os

import requests

PUB = "https://raw.githubusercontent.com/red6keep-droid/alphascope/quick-bots/"
UA = {"User-Agent": "Newfact-characters/1.0"}
WALLETS = (("mock", "모의투자", "bots", "trial30"), ("hold", "제 계좌", "hold", "hold30"))
BIG_LOSS, BIG_GAIN = -0.15, 0.15     # 가진 종목 하나가 크게 하락 · 상승
NEW_DAYS, NEW_DOWN = 10, -0.05       # 매수한 지 얼마 안 된 종목이 하락
LOSING, WINNING = -0.03, 0.03        # 지갑 전체가 손실 · 수익 중
QUIET_DAYS = 14                      # 한동안 거래 없음(관망)
# 상황마다 먼저 쓰는 차례 — 그날 생긴 일이 먼저, 늘 있는 상태는 뒤
ORDER = ["trade_sell_loss", "trade_sell_gain", "trade_buy", "plan", "stock_big_loss", "new_down", "stock_big_gain",
         "envy", "losing", "winning", "quiet", "wait", "comfort"]


def _get(path):
    local = os.environ.get("CHAR_INVEST_DIR", "").strip()
    if local:
        return json.load(open(os.path.join(local, path), encoding="utf-8"))
    r = requests.get(PUB + path, headers=UA, timeout=30)
    r.raise_for_status()
    return r.json()


def pct(x):
    """수익률 어림 — `6%쯤` · `40% 가까이` · `1% 안쪽`."""
    a = abs(x) * 100
    f = int(a)
    if a < 1:
        return "1% 안쪽"
    if a - f >= 0.7:
        return f"{f + 1}% 가까이"
    return f"{f}%쯤" if a - f < 0.3 else f"{f}% 넘게"


def won(x):
    """금액 어림 — 262,622 → `26만원쯤` · 9,366,811 → `940만원쯤` · 12억 → `12억원쯤`."""
    a = abs(x)
    if a >= 1e8:
        return f"{a / 1e8:.0f}억원쯤"
    if a >= 1e7:
        return f"{round(a / 1e5) * 10:,}만원쯤"
    if a >= 1e4:
        return f"{round(a / 1e4):,}만원쯤"
    return "1만원이 안 되게"


def _days(a, b):
    return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days


class Invest:
    """가상 투자자 모두의 지금 투자 상황. 못 받으면 ok = False — 그날은 투자 이야기 없이(위로 · 지켜보자) 쓴다."""
    def __init__(self):
        self.ok, self.err, self.w, self.rank, self.orders, self.day = True, "", {}, {}, {}, {}
        try:
            top = _get("bots.json")
            self.last, self.day = top["last"], top["day"]
            rows = sorted(top["rows"], key=lambda r: -r["all"]["ret"])
            self.rank = {r["id"]: (i + 1, r["all"]["ret"]) for i, r in enumerate(rows)}
            for kind, _label, folder, _state in WALLETS:
                for cid in self.rank:
                    self.w[(kind, cid)] = _get(f"{folder}/{cid}.json")
        except Exception as e:  # noqa: BLE001
            self.ok, self.err = False, repr(e)[:160]
        base = os.environ.get("CHAR_ORDERS_DIR", "").strip()
        for kind, _label, _folder, state in WALLETS:
            p = os.path.join(base, state, "wallets.json") if base else ""
            if p and os.path.exists(p):
                for cid, w in json.load(open(p, encoding="utf-8")).items():
                    self.orders[(kind, cid)] = [o for o in w.get("orders") or [] if o.get("code")]

    def holders(self, sym):
        """그 종목을 지금 가진 사람 {id: [(지갑 종류, 줄)]} — 종목 댓글 칸에 먼저 붙인다."""
        out = {}
        for (kind, cid), w in self.w.items():
            for p in w.get("pos") or []:
                if p["t"].upper() == sym.upper():
                    out.setdefault(cid, []).append((kind, p))
        return out

    def _name(self, code, w):
        for x in (w.get("pos") or []) + (w.get("trades") or []):
            if code in (x.get("t"), x.get("code")):
                return x.get("n") or code
        return code

    def situations(self, cid, top_name=None):
        """그 사람에게 지금 맞는 상황들 [{sit, wallet, facts[줄], syms}] — ORDER 차례. 마지막은 늘 comfort."""
        out = []
        if not self.ok:
            return [{"sit": "comfort", "wallet": "", "facts": ["오늘은 투자 기록을 확인하지 못했습니다. 자기 수익 · 손실 · 거래 이야기는 쓰지 않습니다."], "syms": []}]
        for kind, label, _folder, _state in WALLETS:
            w = self.w.get((kind, cid))
            if not w:
                continue
            ret = w["periods"]["all"]["ret"]
            base = [f"지갑: {label}" + ("(가상의 10억원으로 하는 모의투자 · 31명이 같은 조건)" if kind == "mock" else "(형편에 맞춰 넣는 자기 계좌)"),
                    f"시작한 날 {w['start']} · 지금까지 {pct(ret)} {'수익' if ret >= 0 else '손실'}" if abs(ret) >= 0.001 else f"시작한 날 {w['start']} · 지금까지 거의 그대로"]
            add = lambda sit, facts, syms=(): out.append({"sit": sit, "wallet": label, "facts": base + facts, "syms": list(syms)})  # noqa: E731
            trades = w.get("trades") or []
            day = max((t["day"] for t in trades), default="")
            for t in [t for t in trades if t["day"] == self.day.get(t.get("mkt"))]:   # 그 시장의 가장 최근 정산일에 체결된 거래
                why = f" · 기록된 이유: {t['why']}" if t.get("why") else ""
                if t["kind"] == "매수":
                    add("trade_buy", [f"{t['day']} {t['n']} 매수 체결{why}"], [t["code"]])
                elif t["kind"] == "매도":
                    g = (t.get("gain") or 0) * (w.get("fx") or 1 if t.get("mkt") == "us" else 1)
                    add("trade_sell_gain" if g >= 0 else "trade_sell_loss",
                        [f"{t['day']} {t['n']} 매도 체결 · {won(g)} {'수익' if g >= 0 else '손실'}{why}"], [t["code"]])
            for o in self.orders.get((kind, cid)) or []:
                side = "매수" if o.get("side") == "buy" else "매도"
                why = f" · 정해 둔 이유: {o['why']}" if o.get("why") else ""
                add("plan", [f"다음 거래일에 {self._name(o['code'], w)} {side} 주문이 체결될 예정{why}"], [o["code"]])
            pos = sorted(w.get("pos") or [], key=lambda p: p["ret"])
            for p in pos:
                held = f"{p['n']}: {p['since']} 매수 · 지금 {pct(p['ret'])} {'상승' if p['ret'] >= 0 else '하락'}"
                if p["ret"] <= BIG_LOSS:
                    add("stock_big_loss", [held], [p["t"]])
                elif p["ret"] <= NEW_DOWN and _days(p["since"], self.last) <= NEW_DAYS:
                    add("new_down", [held], [p["t"]])
                elif p["ret"] >= BIG_GAIN:
                    add("stock_big_gain", [held], [p["t"]])
            if kind == "mock":
                rk, _r = self.rank[cid]
                head = next((c for c, (n, _x) in self.rank.items() if n == 1), None)
                if rk > 15 and head and head != cid and top_name:
                    add("envy", [f"모의투자 순위: {len(self.rank)}명 가운데 {rk}위", f"1위는 {top_name}님 · {pct(self.rank[head][1])} {'수익' if self.rank[head][1] >= 0 else '손실'}"])
            names = " · ".join(p["n"] for p in pos[:4]) or "없음"
            if ret <= LOSING:
                add("losing", [f"가진 종목: {names}"])
            elif ret >= WINNING:
                add("winning", [f"가진 종목: {names}"])
            if not trades or _days(day, self.last) >= QUIET_DAYS:
                add("quiet", [f"마지막 거래: {day or '아직 없음'} · 가진 종목: {names}"])
            elif LOSING < ret < WINNING:
                add("wait", [f"가진 종목: {names}"])
        out.sort(key=lambda s: ORDER.index(s["sit"]))
        best = self.w.get(("hold", cid)) or self.w.get(("mock", cid))
        r = best["periods"]["all"]["ret"] if best else 0
        out.append({"sit": "comfort", "wallet": "제 계좌", "syms": [],
                    "facts": [f"지갑: 제 계좌 · 지금까지 {pct(r)} {'수익' if r >= 0 else '손실'}" if abs(r) >= 0.001 else "지갑: 제 계좌 · 지금까지 거의 그대로"]})
        return out

    def brief(self, cid):
        """독자 질문에 답할 때 주는 그 사람의 기록 전체 요약(두 지갑) — 가진 종목 · 최근 거래 · 대기 주문 · 수익률."""
        lines = []
        for kind, label, _folder, _state in WALLETS:
            w = self.w.get((kind, cid))
            if not w:
                continue
            ret = w["periods"]["all"]["ret"]
            lines.append(f"[{label}] 투자법 이름: {w['name']} · 시작 {w['start']} · 지금까지 {pct(ret)} {'수익' if ret >= 0 else '손실'}"
                         + (f" · 모의투자 순위 {len(self.rank)}명 가운데 {self.rank[cid][0]}위" if kind == "mock" else ""))
            for p in sorted(w.get("pos") or [], key=lambda p: -p["krw"]):
                lines.append(f"  가진 종목 {p['n']}: {p['since']} 매수 · {pct(p['ret'])} {'상승' if p['ret'] >= 0 else '하락'}")
            for t in (w.get("trades") or [])[-40:]:   # 왜 · 언제 매수했는지 물으면 답할 수 있게 넉넉히
                g = f" · {won((t.get('gain') or 0) * (w.get('fx') or 1 if t.get('mkt') == 'us' else 1))} {'수익' if (t.get('gain') or 0) >= 0 else '손실'}" if t["kind"] == "매도" else ""
                lines.append(f"  거래 {t['day']} {t['n']} {t['kind']}{g} · 기록된 이유: {t.get('why') or '없음'}")
            for o in self.orders.get((kind, cid)) or []:
                lines.append(f"  대기 주문 {self._name(o['code'], w)} {'매수' if o.get('side') == 'buy' else '매도'} · 정해 둔 이유: {o.get('why') or '없음'}")
        return "\n".join(lines) or "(오늘은 투자 기록을 확인하지 못했습니다)"


# ---------------------------------------------------------------- 사연 조각
PIECES = [
    ("job", "하는 일", lambda p: f"{p['job']} · {p.get('job_years', '')}".strip(" ·")),
    ("day", "시장을 보는 때", lambda p: p.get("day")),
    ("worry", "요즘 걱정", lambda p: p.get("worry")),
    ("goal", "목표", lambda p: p.get("goal")),
    ("lossx", "지난 손실 경험", lambda p: p.get("lossx")),
    ("gain", "자산이 늘었던 경험", lambda p: p.get("gain")),
    ("crisis", "살면서 힘들었던 때", lambda p: p.get("crisis")),
    ("joy", "기뻤던 때", lambda p: p.get("joy")),
    ("hobby", "취미", lambda p: p.get("hobby")),
    ("likes", "좋아하는 것", lambda p: p.get("likes")),
    ("family", "가족", lambda p: p.get("family")),
    ("never", "하지 않는 것", lambda p: p.get("never")),
    ("ep1", "일상 이야기", lambda p: (p.get("episodes") or [None])[0]),
    ("ep2", "일상 이야기", lambda p: (p.get("episodes") or [None, None])[1]),
]
# 상황에 잘 맞는 조각 — 그 가운데 최근에 안 쓴 것을 먼저
FIT = {"trade_sell_loss": ["lossx", "never", "goal"], "stock_big_loss": ["goal", "lossx", "worry"], "new_down": ["day", "lossx", "worry"],
       "losing": ["lossx", "worry", "goal", "crisis"], "envy": ["job", "goal", "day"], "comfort": ["crisis", "lossx", "job", "joy"],
       "quiet": ["job", "day", "hobby", "ep1", "ep2"], "wait": ["day", "hobby", "likes", "ep1", "ep2"], "plan": ["goal", "family", "worry", "never"],
       "winning": ["worry", "goal", "family", "gain"], "stock_big_gain": ["worry", "goal", "family"], "trade_buy": ["day", "job", "goal"],
       "trade_sell_gain": ["goal", "worry", "family"], "stock_place": ["day", "job", "hobby"]}


def who_line(p):
    return f"{p['age']}세 · {p['sex']} · {p['job']} · {p['home']} · {p['family']}"


MONEY = ("goal", "worry", "gain", "family")   # 살림과 이어지는 조각 — 가상의 10억원으로 하는 모의투자 이야기에는 붙이지 않는다


def piece(p, sit, used, mock=False):
    """오늘 꺼낼 사연 한 조각 (열쇠, 지시문 줄). used = 그 사람이 지금까지 쓴 조각 열쇠(오래된 것부터) — 덜 쓴 것을 먼저."""
    have = {k: (label, f(p)) for k, label, f in PIECES if f(p) and not (mock and k in MONEY)}
    order = [k for k in FIT.get(sit, []) if k in have] + [k for k in have if k not in FIT.get(sit, [])]
    count = {k: used.count(k) for k in order}
    last = {k: max((i for i, u in enumerate(used) if u == k), default=-1) for k in order}
    k = min(order, key=lambda k: (count[k], last[k], order.index(k)))
    return k, f"{have[k][0]}: {have[k][1]}"
