"""전망 고르기 · 판정 시험 (만든 종가로 — 새 수집 0). python experiments/my-forecast/test_forecast.py"""
import datetime as dt
import json
import os
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forecast_run as R  # noqa: E402

DAY = "2026-11-30"


class Board:
    """종가 줄만 있는 시장."""

    def __init__(self, px, day, m="us"):
        ds = [DAY]
        while len(ds) < len(px):
            ds.append(R.cal.add_sessions(m, ds[-1], 1))
        d0 = dt.date.fromisoformat(DAY)
        self.m, self.day, self.etf, self.bench = m, day, {}, {}
        self.f = {"d0": DAY, "dd": [(dt.date.fromisoformat(d) - d0).days for d in ds], "px": px}

    def file(self, code):
        return self.f


def fc(way=R.UP, pct=5, n10=4):
    return {"no": "x", "mkt": "us", "code": "AAA", "dir": way, "pct": pct, "n10": n10, "day": DAY, "until": R.cal.add_sessions("us", DAY, 20), "rule_v": 1}


def test_judge():
    until = fc()["until"]
    v = R.verdict_of(fc(), Board([100, 103, 105, 90], "2026-12-03"))
    assert v["result"] == "맞음" and v["pts"] == 6 and v["hit_day"] == "2026-12-02", v
    assert R.verdict_of(fc(), Board([100, 104.9], "2026-12-01")) is None                      # 아직 닿지 않음
    v = R.verdict_of(fc(R.DN), Board([100, 96, 95], "2026-12-02"))
    assert v["result"] == "맞음", v
    v = R.verdict_of(fc(), Board([100] + [104] * 20, until))
    assert v["result"] == "틀림" and v["far"] == 4.0, v
    v = R.verdict_of(fc(), Board([100] + [104] * 20 + [120], R.cal.add_sessions("us", until, 1)))
    assert v["result"] == "틀림", v                                                       # 기간이 지난 뒤에 닿은 것은 세지 않음
    assert R.verdict_of(fc(), Board([100, 101], until)) is None                                # 종가가 늦음 — 기다림
    assert R.verdict_of(fc(), Board([100, 101], R.cal.add_sessions("us", until, 5)))["result"] == "판정 못 함"
    v = R.verdict_of(fc(), Board([50, 51, 52.5], "2026-12-02"))
    assert v["result"] == "맞음", v                                                       # 분할로 앞 날 종가까지 고쳐진 줄 — 비율로만 견줌


def test_signals():
    card, b = {"kind": "list"}, Board([1], DAY)
    was = {"now": ["A", "B"], "bad": ["X"], "held": ["X", "Y"]}
    got = R.fresh_signals({}, card, b, was, {"now": ["B", "C"], "bad": ["X", "Y", "Z"], "held": ["X", "Y", "Z"]})
    assert got == [("C", R.UP), ("Y", R.DN)], got       # X = 어제도 걸림 · Z = 어제는 가진 종목이 아님
    assert R.fresh_signals({}, card, b, None, was) == []
    assert R.fresh_signals({}, {"kind": "trend"}, b, {"now": True}, {"now": False}) == [("^GSPC", R.DN)]
    assert R.fresh_signals({}, {"kind": "trend"}, b, {"now": True}, {"now": True}) == []
    assert R.fresh_signals({}, {"kind": "best"}, b, {"now": "kr"}, {"now": "us"}) == [("^GSPC", R.UP)]
    assert R.fresh_signals({}, {"kind": "best"}, b, {"now": "us"}, {"now": "kr"}) == []   # 한국이 앞선 것은 한국 실행이 낸다


def test_record():
    rng = np.random.default_rng(1)
    ix = pd.bdate_range("2014-01-01", periods=3000)
    d = pd.DataFrame({"close": 100 * np.exp(np.cumsum(rng.normal(0, .015, 3000))), "volume": 1.0}, index=ix)
    r = R.past_record({"rec": "ma_up"}, d, None, R.UP, 5, None)
    a = d["close"].iloc[-2540:]
    up = (a.reset_index(drop=True).rolling(20).max().shift(-20) / a.reset_index(drop=True) - 1).dropna()
    assert r["days"] == 2520 and abs((up >= r["pct"] / 100).mean() * 100 - r["base"]) < .06, r      # 다른 방법으로 세도 같은 비율
    assert f"{r['n']}번 있었고" in r["sent"] and f"{r['base']:.1f}%" in r["sent"] and r["n10"] <= 6
    assert ("불리합니다" in r["sent"]) == (r["hit"] / r["n"] * 100 < r["base"])
    r = R.past_record({"no_rec": "실적 값이라"}, d, None, R.DN, 5, None)
    assert "실적 값이라 지난 때를" in r["sent"] and "5% 이상 하락" in r["sent"], r["sent"]


def test_cards():
    book = json.load(open(os.path.join(HERE, "forecast_cards.json"), encoding="utf-8"))
    rules = {r["id"]: r for r in json.load(open(os.path.join(R.EXP, "mock-invest", "rules_members.json"), encoding="utf-8"))["rules"]}
    assert set(book["rules"]) == set(rules) and len(rules) == 30
    for k, c in book["rules"].items():
        assert c["kind"] == "check" or (c.get("rec") or c.get("no_rec")), k
        can = any(x["kind"] == "fails" or x["kind"] == "where" and not x["name"].startswith("rsi") for x in rules[k].get("exit") or [])
        assert c["kind"] != "list" or can == ("down" in c), k      # 매도 조건이 있는 사람만 하락 카드
        assert c["kind"] != "check" or c["nth"] <= 15, k             # 거래일이 가장 적은 달에도 있는 날



def test_target_open():
    nxt = R.cal.add_sessions("us", DAY, 1)
    assert R.target_open("us", "^GSPC", None, DAY) and R.target_open("us", "AAPL", None, DAY)
    assert not R.target_open("us", "^GSPC", DAY, DAY)            # 지수도 같은 날 둘은 안 됨
    assert R.target_open("us", "^GSPC", DAY, nxt)
    assert not R.target_open("us", "AAPL", DAY, nxt) and not R.target_open("us", "XLK", DAY, R.cal.add_sessions("us", DAY, 19))
    assert R.target_open("us", "AAPL", DAY, R.cal.add_sessions("us", DAY, 20))


class Hist:
    """10년 일봉 흉내 — 하루 걸러 2% 오르내리는 종가 600일(DAY 까지)."""

    def get(self, sym):
        ix = pd.bdate_range(end=DAY, periods=600)
        return pd.DataFrame({"close": [100 * (1.02 if k % 2 else 1.0) for k in range(600)], "volume": 1.0}, index=ix)


def test_member_forecast():
    import readers_fc as M
    at = lambda s: int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)  # noqa: E731
    assert M.base_day("us", at("2026-11-30T20:00:00")) == DAY                       # 장중에 적음 = 그날 종가부터
    assert M.base_day("us", at("2026-11-30T21:30:00")) == "2026-12-01"              # 장이 끝난 뒤 = 다음 장 종가부터
    assert M.base_day("kr", at("2026-11-28T03:00:00")) == DAY                       # 토요일 = 월요일 종가부터
    row = lambda **k: {"id": "a-1", "pid": "a", "kind": "stock", "mkt": "us", "code": "AAA", "way": "up", "pct": 5, "days": 20, "at": at("2026-11-30T20:00:00"), "rule": 1, **k}  # noqa: E731
    rows = [row(), row(id="b-1", pid="b", way="down"), row(id="c-1", pid="c", at=at("2026-12-03T20:00:00")), row(id="d-1", pid="d", kind="sector", code="g-bio"), row(id="e-1", pid="e", mkt="kr")]
    based, ended, wait = M.settle(rows, Board([100, 103, 106], "2026-12-02"), Hist())
    assert [r["id"] for r in based] == ["a-1", "b-1"] and rows[0]["day"] == DAY and rows[0]["n"] == 0 and rows[0]["close"] == 100, based
    assert [(r["id"], r["res"]["state"], r["res"]["pts"]) for r in ended] == [("a-1", "hit", 10)] and ended[0]["res"]["rare"], ended
    assert wait == {"묶음 구성 없음": 1} and "day" not in rows[2] and "day" not in rows[4], wait      # 아직 안 온 날 · 다른 시장은 그대로
    f = M.patch({"pid": "a", "open": [{"id": "a-1", "pid": "a", "text": "글"}, {"id": "a-2", "pid": "a"}], "done": []}, {r["id"]: M.note(r) for r in based + ended})
    assert [x["id"] for x in f["open"]] == ["a-2"] and f["done"][0]["res"]["state"] == "hit" and f["done"][0]["base"]["close"] == 100 and f["done"][0]["text"] == "글", f
    assert M.patch({"items": [{"id": "z", "pid": "z"}]}, {"a-1": {"n": 1}}) is None                    # 바뀐 것이 없으면 다시 올리지 않는다
    assert M.patch({"items": [{"id": "z", "pid": "z"}, {"id": "y", "pid": "y"}]}, {}, {"z"})["items"] == [{"id": "y", "pid": "y"}]


def test_sector_group():
    import n10_table as N
    import readers_fc as M
    import sectors as S
    a = S.average([[("d1", 10), ("d2", 11), ("d3", 11)], [("d1", 100), ("d2", 100), ("d3", 110)], [("d2", 50), ("d3", 60)]])
    assert [round(p, 4) for _, p in a] == [100, 105, 115.5], a                   # 둘째 날 (10 + 0) ÷ 2 · 셋째 날 (0 + 10 + 20) ÷ 3 — 새로 든 종목은 다음 날부터
    a = S.average([[("d1", 10), ("d2", 11), ("d3", 11)], [("d1", 10), ("d3", 12)], [("d1", 10), ("d3", 10)]])
    assert [d for d, _ in a] == ["d1", "d3"] and round(a[1][1], 4) == 110, a      # 절반도 종가가 없는 날은 건너뛰고 다음 날에 이어 셈
    for m in ("us", "kr"):
        codes = {c for c in S.sector_table("kr", type("All", (), {"__contains__": lambda self, c: True})()).get("g-bio")["mem"]}
        t = S.sector_table(m, codes)
        assert len(t) == (12 if m == "us" else 6), t                               # 목록에 없는 종목은 구성에서 빠지고, 3개 미만 묶음은 없음

    class B(Board):
        def file(self, code):
            return {**self.f, "px": [p * k for p, k in zip(self.f["px"], {"A": (1, 1, 1), "B": (2, 2, 2.2), "C": (3, 3, 3)}[code])]} if code in "ABC" else None
    at = int(dt.datetime(2026, 11, 30, 20, tzinfo=dt.timezone.utc).timestamp() * 1000)
    r = {"id": "g-1", "pid": "g", "kind": "sector", "mkt": "us", "code": "g-bio", "way": "up", "pct": 5, "days": 20, "at": at, "rule": 1}
    t = {"steps": list(R.STEPS), "days": list(N.DAYS), "sectors": {"g-bio": {"name": "바이오", "mem": ["A", "B", "C"]}}, "rows": {"g-bio": "0" * 1 + "4" + "0" * 46}}
    rows = [dict(r)]
    based, ended, wait = M.settle(rows, B([100, 103], "2026-12-01"), None, t)
    assert len(based) == 1 and not ended and not wait and rows[0]["n"] == 4 and rows[0]["close"] == 100 and rows[0]["mem"] == ["A", "B", "C"], (based, ended, wait)
    t["sectors"]["g-bio"]["mem"] = ["A"]                                         # 구성이 바뀌어도 올라온 전망은 받은 날 구성으로
    based, ended, wait = M.settle(rows, B([100, 103, 103], "2026-12-02"), None, t)
    assert ended[0]["res"]["state"] == "hit" and ended[0]["res"]["far"] == 6.43 and ended[0]["res"]["pts"] == 6 and M.note(ended[0])["base"]["mem"] == 3, ended
    rows = [dict(r)]
    assert M.settle(rows, B([100, 103], "2026-12-01"), None, {**t, "rows": {}})[2] == {"표에 없음": 1} and "day" not in rows[0]


def test_levels():
    import readers_fc as M
    end = lambda pid, n, state="hit", **k: {"pid": pid, "n": n, "res": {"state": state, "pts": 10 - n if state == "hit" else 0}, **k}  # noqa: E731
    who = {}
    M.tally(who, [end("a", 6), end("a", 5), end("b", 2, "miss"), end("c", 2, char=True), end("d", 2, small=True), end("e", 2, "none")])
    assert who["a"]["pts"] == 9 and who["a"]["lv"] == 0 and set(who) == {"a", "b"}, who
    M.tally(who, [end("a", 6)])
    assert who["a"]["pts"] == 13 and who["a"]["lv"] == 1, who
    M.tally(who, [end("h", 5) for _ in range(29)])
    assert who["h"]["lv"] == 2, who["h"]                                          # 점수로는 초보 다큐 감독까지, 30건 전에는 더 오르지 않음
    M.tally(who, [end("h", 5)])
    assert who["h"]["lv"] == 7, who["h"]                                          # 30건 모두 맞음 = (30 − 15) ÷ √7.5 = 5.48
    M.tally(who, [end("h", 5, "miss") for _ in range(60)])
    assert who["h"]["lv"] == 7 and M.level(who["h"]) == 2, who["h"]               # 셈은 내려가도 라벨은 그대로


def test_small():
    import readers_fc as M
    at = int(dt.datetime(2026, 11, 30, 20, tzinfo=dt.timezone.utc).timestamp() * 1000)
    r = {"id": "a-1", "pid": "a", "kind": "stock", "mkt": "us", "code": "AAA", "way": "up", "pct": 5, "days": 20, "at": at, "rule": 1}
    ended = M.settle([dict(r)], Board([100, 103, 106], "2026-12-02"), Hist(), None, {"BBB"})[1]
    assert M.note(ended[0])["small"] and "pts" not in ended[0]["res"] and ended[0]["res"]["state"] == "hit", ended
    ended = M.settle([dict(r)], Board([100, 103, 106], "2026-12-02"), Hist(), None, {"AAA"})[1]
    assert "small" not in M.note(ended[0]) and ended[0]["res"]["pts"] == 10, ended


def test_n10_table():
    import n10_table as N
    flat = [100.0] * 400
    s = N.line(flat)
    assert len(s) == 48 and set(s) == {"0"}, s                                   # 움직이지 않은 대상 = 어느 폭도 0번
    up = [100.0 * 1.01 ** k for k in range(400)]                                 # 날마다 1% 오름
    s = N.line(up)
    assert s[:8] == "xxxxxx00" and s[8:16] == "00000000", s                      # 20거래일: +20%(1.01^20 = 1.22)까지 늘 닿음 · +30%는 0 · 하락은 0
    assert s[32:40] == "xxxxxxxx", s                                             # 60거래일: +50%(1.01^60 = 1.82)까지
    assert N.line(flat[:300]) is None                                            # 1년 + 60거래일에 못 미치면 싣지 않음
    one = [100.0, 106.0] + [100.0] * 9                                           # 11일에 하루만 +6%
    s = N.line((one * 40)[:400])
    assert s[:3] == "990" and s[8:11] == "110", s                                # 100 인 날(11일 중 10일)은 +5% 에 닿음 · 106 인 날(11일 중 1일)만 −5%
    assert M_same(up)
    t = {"steps": list(R.STEPS), "days": list(N.DAYS), "rows": {"A": "".join(str(k % 10) for k in range(47)) + "x"}}
    assert (N.look(t, "A", "up", 3, 20), N.look(t, "A", "down", 5, 40), N.look(t, "A", "down", 50, 60), N.look(t, "B", "up", 3, 20)) == (0, 5, 10, None)


def M_same(c):
    """표의 값 = 판정 실행이 전망에 붙이는 값."""
    import n10_table as N
    import readers_fc as M
    d = pd.DataFrame({"close": c}, index=pd.bdate_range(end=DAY, periods=len(c)))
    hist = type("H", (), {"get": lambda self, sym: d})()
    s = N.line(c)
    for i, days in enumerate(N.DAYS):
        for j, p in enumerate(R.STEPS):
            for k, way in enumerate(("up", "down")):
                got = M.n10(hist, "AAA", {"day": DAY, "days": days, "pct": p, "way": way})
                assert ("x" if got == 10 else str(got)) == s[i * 16 + k * 8 + j], (days, p, way, got, s)
    return True


def test_why_headlines():
    """소식 제목 — 가격 이야기 · 묻는 제목 · 두 쪽에 다 있는 제목 · 오래된 것은 빼고 쪽마다 셋까지."""
    import why_rows as W
    it = lambda t, tm="1.02 09:00", w="1.02 09:00 · 가나일보": {"t": t, "tm": tm, "w": w}  # noqa: E731
    f = {"good": {"i": [it("새 공장 가동"), it("주가 5% 상승"), it("지금 사도 될까"), it("갈린 소식"), it("작년 끝 계약", "12.30 10:00", "12.30 10:00"), it("셋째"), it("넷째")]}, "bad": {"i": [it("갈린 소식"), it("옛 소송", "12.01 10:00")]}}
    got = W.news_titles(f, dt.date(2027, 1, 3))
    assert got == [("up", "새 공장 가동", "2027-01-02", "가나일보"), ("up", "작년 끝 계약", "2026-12-30", ""), ("up", "셋째", "2027-01-02", "가나일보")], got
    assert W.news_titles(None, dt.date(2027, 1, 3)) == []
    for t in ("12월 29일 매수할 만한 최고의 성장주", "더 나은 배당주: 맥코믹 vs 펩시코", "앱티브, 투자 전 알아야 할 사실", "1월 매수할 고배당 오피스 리츠 3선", "허쉬 주가, 경쟁사 대비 저평가인가", "CME 그룹, 최근 주목받는 이유는", "카바나: 지금 당장 매도하라", "듀크에너지, 요금 인상 승인으로 호재 맞나"):
        assert W.news_titles({"good": {"i": [it(t)]}}, dt.date(2027, 1, 3)) == [], t       # 고르는 글 · 견주는 글 · 권하는 글 · 묻는 글
    for t in ("카니발, 배당금 33% 인상", "일라이 릴리 알약, FDA 승인 획득", "바클레이즈, 할리버튼 투자의견 유지 및 목표주가 50달러로 하향", "애벗 래버러토리스, 원심분리기 화재 위험으로 리콜 실시", "일론 머스크의 AI 칩 공장이 텍사스 자금을 확보하면서 주목받아"):
        assert len(W.news_titles({"good": {"i": [it(t)]}}, dt.date(2027, 1, 3))) == 1, t   # 일어난 일은 남긴다


def test_why_facts():
    """시장 카드의 팩트 — 시장 이야기만, 날짜 꼴(12-29), 해가 바뀐 때."""
    import why_rows as W
    rows = [["down", "12-31 09:51", "코스닥 외국인 순매도", "뉴스"], ["up", "01-02 08:00", "동네 축제 열림", "뉴스"], ["up", "01-02", "소매 판매", "경제 지표"], ["up", "01-02 15:40", "코스피 상승 마감", "뉴스"]]
    assert W.pick_facts(rows, "2027-01-02") == [("up", "경제 지표", "소매 판매", "2027-01-02"), ("dn", "뉴스", "코스닥 외국인 순매도", "2026-12-31")]


def test_why_file():
    """이유 파일 — 날짜가 바뀌어도 번호가 같고, 빠진 줄은 o 칸에 이틀 둔다."""
    import why_rows as W
    with tempfile.TemporaryDirectory() as t:
        def day(n, texts):
            o = W.Rows()
            for x in texts:
                o.verdict("회사 실적", "up", x, f"2026-12-{n}")
            os.makedirs(os.path.join(t, str(n), "us"))
            W.write("us", os.path.join(t, str(n)), os.path.join(t, str(n - 1)), {"^GSPC": o}, dt.date(2026, 12, n))
            return W.load(os.path.join(t, str(n), "us", "_why", "_GSPC.json"))
        a, b, c, e = day(20, ["가", "나"]), day(21, ["나"]), day(22, ["나"]), day(23, ["나"])
        k = {x["t"]: x["k"] for x in a["r"]}
        assert [x["k"] for x in b["r"]] == [k["나"]] and [x["k"] for x in b["o"]] == [x["k"] for x in c["o"]] == [k["가"]] and "o" not in e, (b, c, e)


def test_ai_branch():
    import forecast_ai as A
    import readers_fc as M
    b = Board([1], DAY)
    b.etf = {"XLK": 1}
    assert [R.ledger_key(b, c) for c in ("^GSPC", "XLK", "BRK.B")] == ["us", "XLK", "BRK.B"]
    kb = Board([1], DAY, "kr")
    assert R.ledger_key(kb, "^KS11") == "kr" and R.ledger_key(kb, "005930") == "005930.KS"
    it = lambda cls, side, layer=None: {"cls": cls, "side": side, "layer": layer}  # noqa: E731
    assert R.mats_strength({"items": [it("hard", "up"), it("hard", "down", "업종"), it("news", "down"), it("view", "none")]}) == (1, 2)
    # 반대 방향 = 모든 거래일 문장만
    rec = R.past_record({"plain": True}, Hist().get("x"), None, R.DN, 5, None)
    assert rec and rec["sent"].count("모든 거래일") == 1 and "조건" not in rec["sent"], rec
    # AI 1회 + 걸리면 까닭을 붙여 1회 — 두 번 걸리면 싣지 않음
    fj = {"who": "가", "tone": "t", "invest": "i", "nm": "AAA", "price": "100달러", "day": DAY, "trigger": "조건", "view": "v",
          "items": [{"n": 1, "side": "up", "cls": "hard", "kind": "공시", "layer": None, "d0": DAY, "d1": DAY, "text": "공급계약 체결"}],
          "rec": {R.UP: {"sent": "지난 10년 기록 문장입니다.", "pct": 5, "n10": 4}, R.DN: {"sent": "지난 10년 하락 기록 문장입니다.", "pct": 5, "n10": 3}}}
    seen = []
    def bad(p):
        seen.append(p)
        return {"dir": "옆", "conf": 2, "title": "제목", "open": "글", "good": [{"n": 1, "t": "글"}], "view": "글", "other": [], "weigh": ""}
    out = A.ask(fj, bad)
    assert not out["ok"] and out["tries"] == 2 and "검사에 걸린 까닭" in seen[1] and "검사에 걸린 까닭" not in seen[0], out
    def boom(p):
        raise RuntimeError("한도")
    assert A.ask(fj, boom) == {"ok": False, "why": ["AI 실패: 한도"], "tries": 1}
    # 칸으로 받은 답 → 검사 통과 · 글(문단만) · 화면 조각(묶음 제목 + 값이 바뀐 줄의 앞뒤 막대) · 낱말 꼴 바로잡기
    import forecast_judge as J
    import forecast_parts as P
    it = [{"n": 1, "side": "up", "cls": "hard", "kind": "공시", "layer": None, "d0": DAY, "d1": DAY, "text": "공급계약 금액 정정: 100억 원 → 150억 원"},
          {"n": 2, "side": "down", "cls": "hard", "kind": "수급", "layer": "시장", "d0": DAY, "d1": DAY, "text": "외국인, 코스피에서 순매수에서 순매도로 전환"}]
    fj2 = {**fj, "items": it}
    ans = {"dir": R.UP, "conf": 2, "title": "AAA 공급계약 정정", "open": "AAA 주가는 평균보다 위에 있습니다.", "good": [{"n": 1, "t": "11월 30일 공급계약 금액이 정정되어 늘었고 주가도 올랐습니다."}],
           "view": "받을 금액이 커져 상승할 것으로 봅니다.", "other": [{"n": 2, "t": "11월 30일 외국인이 코스피에서 순매도로 전환했습니다."}], "weigh": "시장 전체의 일이라 회사의 계약을 더 무겁게 봤습니다."}
    out = A.ask(fj2, lambda p: json.loads(json.dumps(ans)))
    assert out["ok"] and out["mended"] and "상승했습니다" in out["text"] and out["support"] == [1] and out["against"] == [2] and out["text"].count("\n\n") == 4, out
    ps = P.build({"mats": {"items": it}, "dir": R.UP, "now": ["200일 평균 90달러보다 11.1% 위"], "close": 100.0, "day": DAY}, out["pieces"])
    assert [p["k"] for p in ps] == ["p", "g", "h", "p", "g", "p", "h", "p"] and [p["i"] for p in ps if p["k"] == "h"] == ["up", "mkt"] and "공급계약 금액 정정" in ps[4]["h"], [p["k"] for p in ps]
    why, _ = J.check(fj2, {**ans, "open": "제 투자법의 조건이 맞았어요!"})
    assert any("모르는 말" in w for w in why) and any("합니다체" in w for w in why), why
    # 여는 문단의 자리 말 = 계기의 그날 값에 그 값이 있을 때만(지시문 예시를 옮겨 쓴 글)
    long = {**ans, "open": "주가는 긴 흐름의 평균보다 위에 있습니다."}
    assert any("그날 값에 없는 값(200일 평균)" in w for w in J.check({**fj2, "trigger": "그날 값: 20일 평균 7.71달러, 60일 평균 7.61달러"}, long)[0])
    assert not any("그날 값에 없는" in w for w in J.check({**fj2, "trigger": "그날 값: 200일 평균 90달러보다 11.1% 위"}, long)[0])
    # good 문장이 재료 줄을 날짜만 붙여 옮긴 글 · `20거래일 평균`은 전망 기간이 아님
    moved = {**ans, "good": [{"n": 1, "t": "11월 30일 공급계약 금액이 정정되었다는 소식이 있었습니다."}]}
    assert any("옮기기만" in w for w in J.check(fj2, moved)[0]) and not any("옮기기만" in w for w in J.check(fj2, ans)[0])
    assert not any("전망 기간" in w for w in J.check(fj2, {**ans, "open": "AAA 주가는 20거래일 평균보다 위에 있습니다."})[0])
    assert any("전망 기간" in w for w in J.check(fj2, {**ans, "view": "받을 금액이 커져 20거래일 동안 상승할 것으로 봅니다."})[0])
    # 제목 = 투자법 이름 · 가벼운 재료(수상 · 인증 · 평가 등급)로 삼지 않음
    assert any("투자법 이름 `상대 모멘텀`" in w for w in J.check({**fj2, "method": "상대 모멘텀 투자"}, {**ans, "title": "AAA 상대 모멘텀 상승"})[0])
    assert not any("투자법 이름" in w for w in J.check({**fj2, "method": "상대 모멘텀 투자"}, ans)[0])
    itw = it + [{"n": 3, "side": "up", "cls": "news", "kind": "A18", "layer": None, "d0": DAY, "d1": DAY, "text": "AAA 첫 공정거래 등급평가 획득"}]
    light = {**ans, "good": ans["good"] + [{"n": 3, "t": "11월 30일 공정거래 등급평가를 처음 획득해 거래처의 믿음이 커집니다."}]}
    assert any("가벼운 재료(3번" in w for w in J.check({**fj2, "items": itw}, {**light, "title": "AAA 공정거래 등급 획득"})[0])
    assert not any("가벼운 재료" in w for w in J.check({**fj2, "items": itw}, light)[0])
    # 대상 자신의 굳은 사실을 두고 소식만 고른 글 · view 칸이 다른 칸에 없는 일을 꺼낸 글
    it3 = it + [{"n": 3, "side": "up", "cls": "news", "kind": "뉴스", "layer": None, "d0": DAY, "d1": DAY, "text": "유럽 판매 허가 신청"},
                {"n": 4, "side": "up", "cls": "news", "kind": "뉴스", "layer": None, "d0": DAY, "d1": DAY, "text": "분기 영업이익 20% 증가 전망"}]
    ans = {**ans, "good": [{"n": 1, "t": "11월 30일 공급계약 금액이 정정되어 늘었습니다. 회사가 받을 몫이 커집니다."}]}
    soft = {**ans, "good": [{"n": 3, "t": "11월 30일 유럽 판매 허가를 신청했습니다."}], "view": "팔 수 있는 나라가 늘어 상승할 것으로 봅니다."}
    assert any("확인된 사실 줄이 있는데" in w for w in J.check({**fj, "items": it3}, soft)[0])
    assert not J.check({**fj, "items": it3}, ans)[0], J.check({**fj, "items": it3}, ans)[0]
    why, _ = J.check({**fj, "items": it3}, {**ans, "view": "분기 영업이익도 20% 늘 전망이라 상승할 것으로 봅니다."})
    assert any("4번" in w and "새로 꺼냄" in w for w in why) and any("`영업이익`" in w for w in why), why
    f = {"id": "char-03", "code": "005930", "nm": "삼성전자", "mkt": "kr", "dir": R.DN, "pct": 5, "days": 20, "conf": 2, "title": "제", "text": "글"}
    assert A.body(f) == {"as": "char-03", "kind": "stock", "mkt": "kr", "code": "005930", "way": "down", "pct": 5, "days": 20, "conf": 2, "title": "제", "text": "글"}
    assert A.body({**f, "code": "^KS11"})["kind"] == "index"
    # 근거 파일의 more = 글이 쓰지 않은 줄(고르지 않은 줄 + 못 실은 줄), 글이 쓴 줄은 없다
    g = lambda n, side, layer=None: {"n": n, "side": side, "cls": "news", "kind": "x", "layer": layer, "d0": "2026-12-01", "d1": "2026-12-01", "text": f"줄 {n}", "src": ["뉴스"]}  # noqa: E731
    ev = A.evidence({**f, "day": "2026-12-01", "support": [2], "pieces": {"good": [{"n": 2, "t": "가"}], "other": [{"n": 1, "t": "나"}]},
                     "mats": {"items": [g(1, "up"), g(2, "down"), g(3, "down"), g(4, "up", "시장"), g(5, "flat")], "cut_rows": [{"side": "down", "d0": "2026-11-30", "d1": "2026-11-30", "text": "넘친 줄"}]}})
    assert [(m["i"], [r["t"] for r in m["rows"]]) for m in ev["more"]] == [("down", ["줄 3", "넘친 줄"]), ("mkt", ["줄 4"]), ("flat", ["줄 5"])], ev["more"]
    # 올린 뒤 바로잡은 글 = 화면 조각 끝에 정정 한 줄
    fx = A.evidence({**f, "day": "2026-12-01", "support": [2], "pieces": {"open": "여는 글", "good": [{"n": 2, "t": "가"}], "other": []}, "mats": {"items": [g(2, "down")]}, "fix": [{"day": "2027-01-01", "t": "정정 한 줄"}]})
    assert fx["parts"][-1] == {"k": "p", "t": "정정 한 줄"} and fx["parts"][0]["t"] == "여는 글", fx["parts"]
    # 가상 투자자 글의 기준일 = 올린 시각에 이미 끝난 마지막 장
    at = int(dt.datetime(2026, 12, 1, 22, 0, tzinfo=dt.timezone.utc).timestamp() * 1000)       # 12-01 장이 끝난 뒤
    row = lambda **k: {"id": "a-1", "pid": "a", "kind": "stock", "mkt": "us", "code": "AAA", "way": "up", "pct": 5, "days": 20, "at": at, "rule": 1, **k}  # noqa: E731
    rows = [row(char=True), row(id="b-1", pid="b")]
    based, _, _ = M.settle(rows, Board([100, 103, 106], "2026-12-02"), Hist())
    assert [(r["id"], r["day"], r["close"]) for r in based] == [("a-1", "2026-12-01", 103), ("b-1", "2026-12-02", 106)], based


def test_rated_other():
    # 목표가 · 투자의견 줄 = 대상 이름이 없고 다른 회사 이름이 있으면 그 회사의 일(쉼표 앞 · 증권사 이름은 말한 곳) · 그렇게 뺀 줄은 근거 칸의 접힌 묶음에 싣지 않는다
    import forecast_ai as A
    import forecast_mats as M
    o = {"애플", "현대차", "카카오페이", "골드만삭스", "테슬라"}
    assert M.rated_other("CNBC, 애플의 2027년 상반기 목표 주가 400달러 제시", o, ("화이자",))
    assert M.rated_other("현대차증권 카카오페이 본업 신사업 확장 목표가 상향", o, ("삼성전자",))
    assert not M.rated_other("골드만삭스, 목표가 475달러 → 490달러로 상향", o, ("테슬라",))
    assert not M.rated_other("골드만삭스, 테슬라 목표가 상향", o, ("테슬라",))
    assert not M.rated_other("애플 신제품 출시", o, ("화이자",))
    row = lambda t, **k: {"side": "up", "cls": "news", "kind": "뉴스", "layer": None, "d0": DAY, "d1": DAY, "text": t, "src": ["뉴스"], **k}  # noqa: E731
    ev = A.evidence({"dir": R.UP, "sig": "하락", "mats": {"items": [], "cut_rows": [row("줄 수로 못 실은 일"), row("애플 목표 주가 상향", why="다른 회사의 목표가 · 투자의견")]}})
    assert [x["t"] for m in ev["more"] for x in m["rows"]] == ["줄 수로 못 실은 일"], ev


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("통과", name)
