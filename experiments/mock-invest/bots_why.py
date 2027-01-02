"""매수 이유 자세히 — 주문 기록의 det(strategy.make_orders 가 주문마다 남긴 값) → 화면이 그대로 그리는 묶음.

    blocks(det, m, names, order, fill=None, more=None)  →  [{"id", "h" 소제목, "rows": [[이름, 값, 작은 글, 강조 1]], "fold": 1 접어 두는 묶음}]
    by_trade(rec, daily, rule, names, cal)               →  {"체결한 날|시장|코드": 묶음들} — 한 지갑의 기록(records 줄)에서 체결된 매수마다

묶음 = why 매수 이유(한두 문장 — 줄 대신 text) · cond 조건과 그날 값 · near 함께 견준 종목 (여기까지 펼쳐 둠)
       when 매수한 날 · size 수량을 정한 셈 · after 매수 뒤 계좌 · out 매도 · 손절 기준 · st 그날 종목 상태 · past 그날까지 매도한 거래 · put 가장 최근에 넣은 금액 (접어 둠)
매수 이유 문장 = 그 투자법이 실제로 본 것만(WHY — 투자법 이름마다 한 틀, {값 이름} 자리에 그날 값). 투자법이 보지 않은 것(소식 · 수급 · 앞날 판단)은 이유로 쓰지 않는다.
종목을 가려 고르지 않는 투자법은 그렇다고 적는다. 모두 규칙이 그날 본 값과 기록에서 센 값이다. 글 · 단위는 여기 한 곳에서 붙인다(화면 코드는 줄만 그린다). 새 수집 · AI 호출이 없다.
"""
import os
import re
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
# 투자법 이름 → 매수 이유 문장. (펀드일 때, 종목일 때) 둘이면 짝으로. {값 이름} = 그날 값 · {i} 고른 순서 · {sec} {secv} 고른 업종과 그 값 · {gate} 지수 값 · {kr} {us} 두 나라 지수 수익률 · {calm} {level} 지수 움직임과 매수 비율
PLAIN = "종목을 가려서 고르지 않는 투자법입니다. "
WHY = {
    "정액 분할 매수": PLAIN + "정한 날마다 시가총액이 큰 종목에 같은 금액을 넣습니다. 시가총액 순서로 {i}번째였습니다.",
    "상대 모멘텀 투자": "최근 60거래일 동안 지수보다 많이 상승한 종목이어서 매수했습니다. 60거래일 지수 대비 {rel:60}였습니다.",
    "실적 발표 후 추세 투자": "새 분기 실적이 나왔고 영업이익이 한 해 전보다 늘어서 매수했습니다. 분기 영업이익 증감 {op_yoy}, 실적이 나온 지 {newq}였습니다.",
    "수익성 투자": "자산에 견줘 매출총이익이 큰 회사여서 매수했습니다. 매출총이익 ÷ 자산은 {gpa}였습니다.",
    "역발상 투자": "많이 하락해 매도가 몰린 종목이어서 매수했습니다. 1년 최고가 대비 {off_hi}, RSI {rsi:14}였습니다.",
    "캔슬림": "이익이 크게 늘었고 1년 최고가 근처에서 거래량이 붙으며 상승해서 매수했습니다. 분기 순이익 증감 {ni_yoy}, 1년 최고가 대비 {off_hi}, 거래량은 평소의 {vol}였습니다.",
    "업종 순환 투자": "최근 20거래일 동안 자금이 많이 들어온 업종의 큰 종목이어서 매수했습니다. 미국 {sec} 업종에 {secv}가 들어왔습니다.",
    "추세 추종 투자": "지수가 200일 평균 위에 있어서 지수 상장지수펀드를 매수했습니다. 지수는 200일 평균보다 {gate} 위였습니다.",
    "자사주 매입 투자": "회사가 자기 주식을 많이 매입해서 매수했습니다. 지난 1년 매입 금액이 시가총액의 {buy}였습니다.",
    "핵심 · 위성 전략": ("자산의 중심에 지수 상장지수펀드를 두는 투자법입니다. 종목을 가려서 고르지 않습니다.", "지수 상장지수펀드 옆에 시가총액이 큰 종목을 조금씩 담는 투자법입니다. 시가총액 순서로 {i}번째였습니다."),
    "우량주 장기 투자": "최근 네 분기 모두 흑자이고 영업이익률이 높은 회사여서 매수했습니다. 영업이익률은 {opm}였습니다.",
    "이익 전망 상향 투자": "증권사들이 이익 전망을 올린 종목이어서 매수했습니다. 이익 전망 평균이 한 달 전보다 {eps} 올라갔습니다.",
    "마법공식": "이익을 잘 내는데 가격은 낮은 회사여서 매수했습니다. 자본수익률 {roc}, 이익수익률 {ey}였습니다.",
    "저변동성 투자": "하루 움직임이 작은 종목이어서 매수했습니다. 평소 하루 움직임은 {move}였습니다.",
    "자산 배분과 정기 재조정": PLAIN + "정한 비율에 맞춰 시가총액이 큰 종목을 담습니다. 시가총액 순서로 {i}번째였습니다.",
    "능력 범위 투자": "잘 아는 업종 안에서만 매수하는 투자법입니다. {sector} 업종에서 시가총액 순서로 {i}번째였습니다.",
    "배당 성장 투자": "배당을 해마다 늘려 온 회사 가운데 배당수익률이 높아서 매수했습니다. 배당수익률 {dy}, 배당이 늘어난 햇수 {dup}였습니다.",
    "재무 건전성 점수 투자": "재무제표 여덟 항목을 본 점수가 높은 회사여서 매수했습니다. 점수는 {score}였습니다.",
    "합리적 가격의 성장주 투자": "이익이 늘고 있는데 그 성장에 견줘 가격이 낮아서 매수했습니다. 순이익 성장률 {grow}, 주가수익비율 ÷ 성장률은 {peg}였습니다.",
    "가치 분할 매수": PLAIN + "종목마다 목표 금액을 달마다 늘리고 모자란 만큼 매수합니다. 시가총액 순서로 {i}번째였습니다.",
    "변동성 조절 투자": "종목은 시가총액이 큰 순서로 담고, 시장이 흔들리는 정도로 매수 금액을 정하는 투자법입니다. 지수 움직임이 1년 평균의 {calm}배여서 자산의 {level}%를 매수했습니다.",
    "배당주 투자": "배당수익률이 높은 회사여서 매수했습니다. 배당수익률은 {dy}였습니다.",
    "반반 전략": "한국과 미국의 지수 상장지수펀드를 절반씩 담는 투자법입니다. 종목을 가려서 고르지 않습니다.",
    "52주 신고가 투자": "1년 최고가 근처까지 상승했고 거래량은 몰리지 않은 종목이어서 매수했습니다. 1년 최고가 대비 {off_hi}, 거래량은 평소의 {vol}였습니다.",
    "가치 투자": "이익과 자산에 견줘 가격이 낮은 종목이어서 매수했습니다. 주가수익비율 {per}, 주가순자산비율 {pbr}였습니다.",
    "이동평균 교차 매매": "20일 평균이 60일 평균 위로 올라선 지 얼마 되지 않은 종목이어서 매수했습니다. 올라선 지 {cross:20,60}였습니다.",
    "성장주 투자": "매출이 빠르게 늘고 있는 흑자 회사여서 매수했습니다. 분기 매출 증감은 {rev_yoy}였습니다.",
    "추세 점검표 투자": "상승 추세를 확인하는 다섯 조건을 모두 통과해서 매수했습니다. 200일 평균 대비 {above:200}, 60거래일 지수 대비 {rel:60}였습니다.",
    "듀얼 모멘텀 투자": "두 나라 지수 가운데 최근 수익률이 높은 쪽의 상장지수펀드를 매수했습니다. 한국 지수 {kr}, 미국 지수 {us}였습니다.",
    "주간 반전 투자": "일주일 사이 평소보다 크게 하락했다가 반등하기 시작한 우량 회사여서 매수했습니다. 5거래일 동안 {drop} 하락했고, 그 뒤 가장 낮은 종가보다 {up} 상승했습니다.",
    "지수 투자": "종목을 고르지 않고 지수 상장지수펀드를 담는 투자법입니다.",
}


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
    return cap_text(m, v) if name == "cap" else num(v, 2 if name == "peg" else 1) + unit(name)      # 주가수익비율 ÷ 성장률은 1 아래 값이 많다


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
    if d.get("dip"):
        x = d["dip"]
        rows += [["급락한 날", day_text(x["day"]), f"5거래일 동안 {num(x['drop'])}% · 평소 움직임의 {num(-x['drop'] / x['sd'])}배"],
                 ["급락 뒤 최저 종가 대비", num(x["up"]) + "%", f"기준 {num(x['need'])}% 이상"]]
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
    rows = [["반등한 종목" if d.get("dip") else "후보 종목", f"{d['pool']:,}종목", f"미국 {d['sec']['pick']} 업종" if d.get("sec") else ""]]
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
    if k == "back":
        sub = f"손절한 뒤 최저 종가보다 {num(w['need'])}% 넘게 상승 · 다시 매수"
    rows.append(["종가를 본 날", day_text(order["day"]), sub])
    if k == "add":
        rows.append(["평균 매수 가격 대비", num(w["chg"]) + "%", f"종목마다 {w['times']}번까지 추가 매수"])
    if k == "back":
        rows.append(["손절 뒤 최저 종가 대비", num(w["up"]) + "%", f"종목마다 {w['times']}번까지 다시 매수"])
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
    elif kind == "back":
        rows.append(["다시 매수하는 금액", won(s["tgt"] - s["have"]), "손절로 받은 금액"])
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


def _closed(ch):
    """받침으로 끝나는 글자인가 — 한글 · 숫자(0 1 3 6 7 8). `였습니다` · `이었습니다` 를 고를 때."""
    return (ord(ch) - 0xAC00) % 28 != 0 if "가" <= ch <= "힣" else ch in "013678"


def say(d, m):
    """매수 이유 문장 — 투자법의 틀에 그날 값을 넣는다. 추가 매수는 그 까닭을 적는다. 틀이 없거나 넣을 값이 없으면 빈 글(문장을 지어내지 않는다)."""
    w = d.get("when") or {}
    if w.get("k") == "add":
        return f"평균 매수 가격보다 {num(-w['chg'])}% 하락해서, 정한 대로 추가 매수했습니다."
    if w.get("k") == "back":
        return f"손절한 뒤 최저 종가보다 {num(w['up'])}% 상승해서, 정한 대로 손절로 받은 금액만큼 다시 매수했습니다."
    if w.get("k") == "top":
        return "달마다 넣는 금액으로, 이미 가진 종목을 추가 매수했습니다."
    t = WHY.get(d.get("way"))
    if isinstance(t, tuple):
        t = t[0 if d.get("etf") else 1]
    if not t:
        return ""
    got = {c[0]: c[3] for c in d.get("cond") or []} | {r[0]: r[2] for r in d.get("rank") or []}
    if d.get("sort"):
        got[d["sort"][0]] = d["sort"][1]
    sec, best, size = d.get("sec") or {}, (d.get("best") or {}).get("got") or {}, d.get("size") or {}
    dip = d.get("dip") or {}
    flat = {"i": d.get("i"), "drop": num(-dip["drop"]) + "%" if dip else None, "up": num(dip["up"]) + "%" if dip else None, "sec": sec.get("pick"), "sector": (d.get("st") or {}).get("sec"),
            "secv": next((f"{num(v)}%" if sec["by"] == "day_pct" else f"{num(v / 1e8)}억 달러" for n, v in sec.get("all") or [] if n == sec["pick"]), None),
            "gate": num(d["gate"][3]) + "%" if d.get("gate") else None, "kr": f"{num(best['kr'])}%" if "kr" in best else None, "us": f"{num(best['us'])}%" if "us" in best else None,
            "calm": num(size["calm"], 2) if "calm" in size else None, "level": num(size["level"] * 100) if "level" in size else None}
    out, missing = t, False
    for key in re.findall(r"\{([^}]+)\}", t):
        v = flat[key] if key in flat else value(m, key, got[key]) if key in got else None
        missing |= v is None
        out = out.replace("{" + key + "}", str(v))
    if missing:     # 그 투자법의 규칙을 바꿔 쓰는 지갑(개인자산) — 종목 대신 펀드를 담으면 펀드 문장, 아니면 비운다
        return "지수 상장지수펀드를 담는 투자법입니다. 종목을 가려서 고르지 않습니다." if d.get("etf") else ""
    return re.sub(r"(.)였습니다", lambda x: x.group(1) + ("이었습니다" if _closed(x.group(1)) else "였습니다"), out)


LOOSE = ("i", "gate", "sector", "kr", "us")      # 옛 이유 글에 없을 수 있는 자리 — 없으면 그 문장만 뺀다


def say_old(way, why, etf, m):
    """자세한 이유(det)가 없는 옛 매수의 이유 문장 — 기록의 이유 글(`주가수익비율 5.9 · 주가순자산비율 0.4`)에서 값을 읽어 같은 틀에 넣는다.
    투자법의 값 자리가 하나라도 안 맞으면 빈 글(그때 투자법이 지금과 달랐을 수 있다). 순서 · 지수 값처럼 옛 글에 없는 자리는 그 문장만 뺀다."""
    t = WHY.get(way)
    if isinstance(t, tuple):
        t = t[0 if etf else 1]
    if not t or not why:
        return ""
    parts, flat = [p.strip() for p in why.split(" · ")], {}
    for p in parts:
        for pat, keys in ((r"미국 (.+) 업종 20거래일 순유입 (-?[\d.]+억 달러)$", ("sec", "secv")), (r"지수 움직임이 1년 평균의 ([\d.]+)배$", ("calm",)), (r"자산의 ([\d.]+)%$", ("level",)),
                          (r"한국 지수 \d+거래일 ([+-]?[\d.]+)%$", ("kr",)), (r"미국 지수 \d+거래일 ([+-]?[\d.]+)%$", ("us",))):
            g = re.match(pat, p)
            if g:
                flat.update(zip(keys, g.groups()))
    for k in ("kr", "us"):
        if k in flat:
            flat[k] = num(float(flat[k])) + "%"
    out = []
    for one in re.findall(r"[^.]*(?:\d\.\d[^.]*)*\.", t):       # 문장 하나씩(소수점은 문장 끝이 아니다)
        ok = True
        for key in re.findall(r"\{([^}]+)\}", one):
            g = key.partition(":")[0] in T.WORDS and re.search(r"(?:^| · )" + re.escape(T.label(key)) + r" (-?[\d.]+)(?= · |$)", why)
            v = flat.get(key) or (value(m, key, float(g.group(1))) if g else None)
            if key == "peg" and g:          # 옛 글은 소수 한 자리라 1 아래 값이 0 으로 뭉개진다 → 그 문장을 뺀다
                v, g = None, "loose"
            if v is None and key not in LOOSE and g != "loose":
                return ""
            ok &= v is not None
            one = one.replace("{" + key + "}", str(v))
        if ok:
            out.append(one.strip())
    return re.sub(r"(.)였습니다", lambda x: x.group(1) + ("이었습니다" if _closed(x.group(1)) else "였습니다"), " ".join(out))


def _josa(text, a, b):
    """받침에 맞는 조사 — _josa("수익률", "은", "는")."""
    return a if _closed(text[-1]) else b


def say_sell(why, m, kind="매도", rule=None):
    """매도 이유 문장 — 매도 주문의 이유 글(`매수가보다 -10.2%` · `고른 목록에서 빠짐`)을 읽어 만든다. 모르는 글이면 빈 글(화면은 기록 글을 그대로 적는다)."""
    why = why or ""
    if kind == "강제 매도":
        return "빌린 금액에 견준 담보 비율이 두 거래일 이어서 기준 아래여서 강제로 매도됐습니다."
    if why == T.TAX_WORDS["loss"]:
        return "올해 확정한 이익에 붙는 양도소득세를 줄이려고, 손실이 난 수량을 매도했습니다."
    if why == T.TAX_WORDS["fill"]:
        return "양도소득세가 붙지 않는 한 해 공제 금액을 채우려고, 이익이 난 수량을 매도했습니다."
    if why == "지수가 조건 아래":
        return f"{INDEX.get(m, '지수')} 지수가 투자법이 정한 기준 아래로 내려가서 매도했습니다."
    if why == "고른 목록에서 빠짐":
        return "종목을 다시 고르는 날, 투자법의 조건으로 고른 목록에 들지 못해서 매도했습니다."
    if why == "비율 맞추기":
        return "자산에서 차지하는 비율이 정해 둔 비율보다 커져서, 넘는 만큼 매도했습니다."
    g = re.match(r"통과한 조건 (\d+)개$", why)
    if g:
        return f"투자법의 조건 가운데 {g.group(1)}개만 통과해, 계속 보유하는 기준에 못 미쳐서 매도했습니다."
    g = re.match(r"매수가보다 ([+-]?)([\d.]+)%$", why)
    if g:
        pct = num(float(g.group(2)))
        return (f"평균 매수 가격보다 {pct}% 상승해, 투자법이 정한 이익 실현 기준에 이르러 매도했습니다." if g.group(1) == "+"
                else f"평균 매수 가격보다 {pct}% 하락해, 투자법이 정한 손실 한도에 이르러 매도했습니다.")
    g = re.match(r"매수한 지 (\d+)거래일$", why)
    if g:
        return f"매수한 지 {g.group(1)}거래일이 지나, 투자법이 정한 보유 기간이 끝나서 매도했습니다."
    got = dict(re.findall(r"(한국|미국) 지수 \d+거래일 ([+-]?[\d.]+)%", why))
    if len(got) == 2:
        n = re.search(r"지수 (\d+)거래일", why).group(1)
        here, there = ("한국", "미국") if m == "kr" else ("미국", "한국")
        nums = f"최근 {n}거래일 동안 한국 지수는 {num(float(got['한국']))}%, 미국 지수는 {num(float(got['미국']))}% 움직였습니다. "
        if max(float(v) for v in got.values()) <= 0:
            return nums + "두 지수 모두 상승하지 않아서 매도했습니다."
        return nums + f"{there} 지수가 {here} 지수보다 더 상승해서 매도했습니다."
    g = re.match(r"(.+) (-?[\d.]+)$", why)
    if g:
        text, v = g.group(1), float(g.group(2))
        ex = next((e for e in (rule or {}).get("exit") or [] if e["kind"] == "where" and T.label(e["name"]) == text), None)
        val = num(v) + next((u for tail, u in T.UNIT if text.endswith(tail)), "")
        base = f"({value(m, ex['name'], ex['value'])}{OP[ex['op']]})" if ex else ""
        return f"매도한 날 {text}{_josa(text, '은', '는')} {val}{'였' if val.endswith('%') else _josa(val, '이었', '였')}습니다. 투자법이 정한 매도 기준{base}에 해당해 매도했습니다."
    return ""


def blocks(det, m, names, order, fill=None, more=None):
    """det → 화면 묶음. order = 주문 줄(day · code · qty) · fill = 체결 줄(없으면 예정 주문) · more = by_trade 가 기록에서 센 묶음 {id: 줄들}."""
    more = more or {}
    out = [("cond", "조건과 그날 값", _cond(det, m), 0), ("near", "함께 견준 종목", _near(det, m, order["code"], names), 0),
           ("when", "매수한 날" if fill else "주문한 날", _when(det, m, order, fill), 1), ("size", "수량을 정한 셈", _size(det, m, order, fill), 1),
           ("after", "매수 뒤 계좌", more.get("after") or [], 1), ("out", "매도 · 손절 기준", more.get("out") or [], 1), ("st", "그날 종목 상태", _st(det, m), 1),
           ("past", "그날까지 매도한 거래", more.get("past") or [], 1), ("put", "가장 최근에 넣은 금액", more.get("put") or [], 1)]
    text = say(det, m)
    return ([{"id": "why", "h": "매수 이유", "text": text}] if text else []) + [{"id": i, "h": h, "rows": [[x for x in (r + ["", "", 0])[:4]] if any(r[2:]) else r[:2] for r in rows], **({"fold": 1} if fold else {})}
            for i, h, rows, fold in out if rows or i == "out"]


def _out(rule, m, avg, day0, cal, goal=None, pull=None):
    """매도 기준 가운데 가격 · 날짜로 적을 수 있는 것. goal = 그 종목의 목표 수익률 % · pull = 눌림 폭 %(급락을 지켜보는 투자법)."""
    rows, left, exits = [], 1.0, list(rule.get("exit") or [])
    cuts = [i for i, ex in enumerate(exits) if ex["kind"] == "stop" and ex.get("part", 1) < 1]      # 나눠 손절하는 줄은 하락 폭이 작은 것부터 적는다
    for i, ex in zip(cuts, sorted((exits[i] for i in cuts), key=lambda ex: ex["pct"])):
        exits[i] = ex
    for ex in exits:
        if ex["kind"] == "stop" and ex.get("part", 1) < 1:
            left *= 1 - ex["part"]
            rows.append([f"손절 기준 가격 {'둘' if ex.get('if') else '첫'}째", price(m, avg * (1 - ex["pct"] / 100)), f"평균 매수 가격보다 {num(ex['pct'])}% 하락 · 처음 수량의 {num((1 - left) * 100)}%까지 매도"])
        elif ex["kind"] == "stop":
            rows.append(["손절 기준 가격", price(m, avg * (1 - ex["pct"] / 100)), f"평균 매수 가격보다 {num(ex['pct'])}% 하락"])
        elif ex["kind"] == "pull" and pull:
            rows.append(["남은 수량 매도 기준", f"최고 종가보다 {num(pull)}% 하락", "목표 가격에서 일부 매도한 뒤"])
        elif ex["kind"] == "gain":
            part = f" · 가진 수량의 {num(ex['part'] * 100)}% 매도" if ex.get("part", 1) < 1 else ""
            rows.append(["이익 실현 기준 가격", price(m, avg * (1 + ex["pct"] / 100)), f"평균 매수 가격보다 {num(ex['pct'])}% 상승{part}"])
        elif ex["kind"] == "goal" and goal:
            part = f" · 가진 수량의 {num(ex['part'] * 100)}% 매도" if ex.get("part", 1) < 1 else " · 남은 수량 모두 매도"
            one = sum(e["kind"] == "goal" for e in exits) == 1
            rows.append(["목표 가격" if one else f"목표 가격 {'첫' if ex['x'] == 1 else '둘'}째", price(m, avg * (1 + goal * ex["x"] / 100)), f"평균 매수 가격보다 {num(goal * ex['x'])}% 상승{part}"])
        elif ex["kind"] == "days":
            rows.append(["보유 기간이 끝나는 날", day_text(cal.add_sessions(m, day0, ex["n"])), f"처음 매수한 뒤 {ex['n']}거래일" + (" · 목표 가격에서 일부 매도한 종목은 빼고" if ex.get("unless") == "took" else "")])
    return rows


def by_trade(rec, daily, rule, names, cal):
    """한 지갑의 기록 줄(날짜 순)에서 체결된 매수마다 묶음을 만든다 → {"체결한 날|시장|코드": 묶음들}. det 가 없는 옛 주문은 이유 문장 하나만(say_old).
    daily = 그 지갑의 평가 줄 · rule = 그 지갑의 규칙 줄 · names = {(시장, 코드): {n 이름}}."""
    name_of = lambda m: {c: v.get("n") or c for (mk, c), v in names.items() if mk == m}  # noqa: E731
    eq = {(x["day"], x["mkt"]): x for x in daily}
    pos, wait, sold, puts, out = {}, {}, [], [], {}
    for x in rec:
        k, key = x["kind"], (x.get("mkt"), x.get("code"))
        if k == "주문" and x.get("side") == "buy" and not x.get("tax"):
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
            if not o.get("det"):        # 옛 매수 — 이유 문장만(나머지는 화면이 앞의 꼴로 그린다)
                text = say_old(rule.get("name"), o.get("why"), o.get("etf"), x["mkt"])
                if text:
                    out[f"{x['day']}|{x['mkt']}|{x['code']}"] = [{"id": "why", "h": "매수 이유", "text": text}]
                continue
            if o.get("goal"):
                p["goal"] = o["goal"]
            if o.get("pull"):
                p["pull"] = o["pull"]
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
            out[f"{x['day']}|{m}|{x['code']}"] = blocks(o["det"], m, label, o, x, {"after": after, "out": _out(rule, m, p["avg"], p["day0"], cal, p.get("goal"), p.get("pull")), "past": past, "put": put})
    return out
