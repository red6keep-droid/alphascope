"""모의투자 순위 분석 — 카드 자료 파일. 가상 투자자 공개 파일(bots_public.py 가 쓴 폴더) + 종목 재료 → 화면이 그리기만 하는 카드 목록.

    python experiments/mock-invest/rank_why_data.py --pub DIR --data DIR --methods FILE --out FILE [--open FILE --rank FILE --whys FILE]

  회원(--open = 서버의 v1/invest/open.json · --rank = v1/invest/rank.json · --whys = my-stocks/why_names.json): 성적표를 공개한 회원의 매수는 종목 · 날 묶음에 별명으로,
  나머지 회원은 사람 수로만 든다. 회원 줄에는 회원 번호를 달아 두고(보조 줄 m) 화면이 지금 공개 중인 회원만 남긴다 — 이 파일은 하루 한 번 만들고 공개는 언제든 끌 수 있어서다.

  셈은 여기 한 곳에서만 한다. 그리는 쪽은 둘 — 발행 화면 my-stocks/invest_rank_why.js · 목업 my-stocks/mock_rank_why.py — 이고 둘 다 이 파일의 카드 목록을 그대로 그린다.
  꾸밈(색 · 크기)은 넣지 않는다. 가벼운 모듈만 쓴다(공개 파일을 올리는 실행에서 돈다).

  꼴: {"v": 1, "day": 기준일, "tabs": [{"name": 탭 이름, "cards": [카드]}]}
  카드 = {"q": 질문(¶ = 줄바꿈), "a": 답, "tone": up | down | neutral, "icon": 아이콘 이름, "open": 처음 펼침, "parts": [조각]}
  조각(첫 칸이 종류):
    ["say", 글*, 그림, 하락이인가]                    캐릭터 말풍선
    ["bars", 제목, 줄, 선택]                         줄 막대. 줄 = [이름, 크기 값, 값 글자*, 보조 줄]. 선택 = {first, step, unit, signed, wide, head 보조 줄}
    ["vbars", 제목, [[이름, 값, 색]], 숫자 꼴, 부호 색인가]   세로 막대
    ["gbars", 제목, [[이름, [값…]]], [[계열, 색]], 숫자 꼴, 부호 색인가]   묶은 세로 막대
    ["pie", 제목, [[이름, 값, 색]], 가운데 글, 가운데 아래 글, 단위]
    ["line", 제목, 가로축 이름, [[계열, 값, 색, solid | dash]], 숫자 꼴, 선택]   선택 = {ends 끝값만, marks {자리: 색}}
    ["row", 이름, 값 글자*, 아래 글]
    ["empty", 제목, 글*, 그림]                       자료가 아직 없는 자리
    ["link", 글, 갈 곳]
  보조 줄 = [[종류, 글]] — t 작은 회색 한 줄 · b 글머리표 문장 · n 그 아래 이름 줄 · s 작은 회색 들여쓴 줄 · p 보통 보조 글
    회원 줄 = ["m", 이유 갈래 이름 또는 "", [[회원 번호, 별명]], 앞 글] — 갈래가 있으면 b(갈래) + n(별명들), 없으면 s(앞 글 + 별명들). 공개를 끈 회원은 그리는 쪽이 뺀다(남은 별명이 없으면 줄째로)
  * 붙은 글 = 표시가 든 글(그리는 쪽이 HTML 로 그대로 넣음): <b> · <br> · ⟦u|글⟧ 상승 색 · ⟦d|글⟧ 하락 색 · ⟦z|글⟧ 검정 · ⟦tu|글⟧ ⟦td|글⟧ 삼각형 + 색. 이름 · 이유 글은 여기서 HTML 글자를 바꿔 넣는다.
  색 = main · cmp · s1 · s2 · up · down · pu(연한 상승) · pd(연한 하락) · 없음(부호 색). 숫자 꼴 = spct1 · spct2(부호 붙은 %) · pct0 · pct1 · n0 · n1
"""
import argparse
import collections
import datetime as dt
import html
import json
import os
import re

GROUP = {"value": "회사 가치", "price": "가격 흐름", "alloc": "자금 관리"}
esc = html.escape


def pct(v, d=1):
    """비율(0.123) → 부호 붙은 퍼센트 글자(+12.3%). market_state.pct 와 같은 꼴(그 모듈은 무거워 여기서 부르지 않는다)."""
    return f"{v * 100:+.{d}f}%".replace("-", "−")


def col(v, text):
    return f"⟦{'u' if v > 0 else 'd' if v < 0 else 'z'}|{text}⟧"


def md(day):
    return f"{int(day[5:7])}.{day[8:]}"


def load(pub, data, methods, extra=()):
    """→ (순위 파일, 이름표, 지갑들, 투자법 설명, 종목 가격 {시장+코드: {sec, px [[날, 종가]]}}, 자세한 이유 글)."""
    J = lambda *p: json.load(open(os.path.join(pub, *p), encoding="utf-8"))  # noqa: E731
    top, people = J("bots.json"), J("people.json")
    ws = {r["id"]: J("bots", r["id"] + ".json") for r in top["rows"]}
    way = {m["id"]: m for m in json.load(open(methods, encoding="utf-8"))["methods"]}
    px = {}
    for m, c in sorted({(t["mkt"], t["code"]) for w in ws.values() for t in w["trades"]} | set(extra)):
        f = os.path.join(data, m, c + ".json")
        try:
            d = json.load(open(f, encoding="utf-8"))
            d0 = dt.date.fromisoformat(d["d0"])
            px[m + c] = {"sec": d.get("sec") or "기타", "n": d.get("n") or c, "px": [[(d0 + dt.timedelta(days=k)).isoformat(), v] for k, v in zip(d["dd"], d["px"]) if v]}
        except (OSError, ValueError, KeyError):
            px[m + c] = {"sec": "기타", "n": c, "px": []}
    why = {}
    root = os.path.join(pub, "why", "bots")
    if os.path.isdir(root):
        for i in os.listdir(root):
            for f in os.listdir(os.path.join(root, i)):
                for k, bl in json.load(open(os.path.join(root, i, f), encoding="utf-8")).items():
                    t = next((b.get("text") for b in bl if b.get("id") == "why" and b.get("text")), None)
                    if t:
                        why[i + "|" + k] = t
    return top, people, ws, way, px, why


def card(q, a, parts, tone="neutral", icon="bars", opened=False):
    return {"q": q, "a": a, "tone": tone, "icon": icon, "open": opened, "parts": [p for p in parts if p]}


def say(text, img="point", down=False):
    return ["say", text, img, down]


def bars(title, rows, first=5, step=10, unit="개", signed=False, wide=None, head=None):
    return ["bars", title, [list(r) + [[]] * (4 - len(r)) for r in rows], {"first": first, "step": step, "unit": unit, "signed": signed, "wide": wide, "head": head or []}] if rows else None


def P(text):
    """보통 보조 글 한 줄."""
    return [["p", text]] if text else []


def build(pub, data, methods, mem=None):
    """mem = 회원 자료 {"open": open.json, "rank": rank.json, "whys": {"buy": [갈래 이름], "sell": […]}} — 없으면 가상 투자자만."""
    mem = mem or {}
    OP, WN = mem.get("open") or {}, (mem.get("whys") or {}).get("buy") or []
    MB, HM = {}, collections.Counter()   # 회원 매수 {(시장, 코드, 날): {open {회원 번호: (별명, 갈래)}, anon 사람 수, px}} · 회원 보유 사람 수 {(시장, 코드)}
    for r in OP.get("rows", []):
        for t in r.get("trades", []):
            if t["kind"] == "매수":
                e = MB.setdefault((t["mkt"], t["code"], t["day"]), {"open": {}, "anon": 0, "px": t["px"]})
                w = t.get("why") or 0
                if not e["open"].get(r["pid"], ("", ""))[1]:
                    e["open"][r["pid"]] = (r["nick"], WN[w - 1] if 0 < w <= len(WN) else "")
        for p in r.get("pos", []):
            HM[(p["mkt"], p["code"])] += 1
    for k, n in OP.get("cnt", {}).items():
        day, m, c, side = k.split("|")
        if side == "b":
            MB.setdefault((m, c, day), {"open": {}, "anon": 0, "px": None})["anon"] += n
    for k, n in OP.get("hold", {}).items():
        HM[tuple(k.split("|"))] += n
    top, people, ws, way, PX, WHY = load(pub, data, methods, {k[:2] for k in MB})
    last, days = top["last"], top["idx"]["d"]
    fx = lambda day: top["fx"].get(day, top["fx"][max(top["fx"])])["us"]  # noqa: E731
    who = lambda i: people[i]["n"]  # noqa: E731
    how = lambda i: people[i]["m"]  # noqa: E731
    rows = sorted(top["rows"], key=lambda r: -r["all"]["ret"])
    above = any(r["all"]["ret"] > rows[0]["all"]["ret"] for r in (mem.get("rank") or {}).get("rows", []) if r.get("all"))   # 회원이 가상 투자자 1등보다 앞에 있음
    G1 = "가상 투자자 1등" if above else "1등"
    rank = {r["id"]: k + 1 for k, r in enumerate(rows)}
    ret = {r["id"]: r["all"]["ret"] for r in rows}
    N = len(rows)

    def price(m, c, day):
        s = [v for d, v in PX.get(m + c, {}).get("px", []) if d <= day]
        return s[-1] if s else None

    buys, sells = [], []
    for i, w in ws.items():
        for t in w["trades"]:
            m, c = t["mkt"], t["code"]
            if t["kind"] == "매수":
                p1 = price(m, c, last) or next((p["last"] for p in w["pos"] if p["t"] == c), t["px"])
                buys.append({"i": i, "day": t["day"], "m": m, "c": c, "n": t["n"], "px": t["px"], "rise": p1 / t["px"] - 1, "why": t.get("say") or WHY.get(f'{i}|{t["day"]}|{m}|{c}') or ""})
            elif t["kind"] == "매도":
                p1 = price(m, c, last) or t["px"]
                sells.append({"i": i, "day": t["day"], "m": m, "c": c, "n": t["n"], "px": t["px"], "why": t.get("say") or "", "after": p1 / t["px"] - 1,
                              "gain": t["gain"] / (t["net"] - t["gain"]) if t.get("net") and t["net"] != t["gain"] else 0})
    nb, ns = len(buys), len(sells)
    BK = {(b["m"], b["c"], b["day"]) for b in buys}
    ups, dns = [b for b in buys if b["rise"] > 0], [b for b in buys if b["rise"] <= 0]
    unit_px = lambda m, v: f"{v:,.0f}원" if m == "kr" else f"{v:,.2f}달러"  # noqa: E731
    sents = lambda t: [x.strip() for x in re.findall(r"[^.]+(?:\.\d+[^.]*)*\.", t or "")]  # noqa: E731 — 문장 나누기(소수점은 가르지 않음)

    def pos_gain(w):
        """한 투자자의 보유 종목 → (목록 위 보조 줄, [(종목, 상승률, 보조 줄)]). 모든 종목에 같은 문장 · 가장 많은 매수일은 위로 올려 한 번만, 줄에는 달라지는 것만 남긴다."""
        say_of = {b["c"]: sents(b["why"]) for b in reversed(buys) if b["i"] == w["id"]}   # 그 종목을 처음 매수한 날의 이유 문장
        ps = w["pos"]
        same = [x for x in say_of.get(ps[0]["t"], []) if all(x in say_of.get(p["t"], []) for p in ps)] if ps else []
        days_ = collections.Counter(p["since"] for p in ps)
        main = days_.most_common(1)[0][0] if ps else ""
        head = [["b", x] for x in same] + ([["b", f'{md(main)}에 {"모두" if len(days_) == 1 else f"{days_[main]}종목"} 매수']] if ps else [])
        out = []
        for p in ps:
            rest = " ".join(x for x in say_of.get(p["t"], []) if x not in same)
            out.append((p["n"], p["ret"], P(" · ".join(x for x in ("" if p["since"] == main else f'{md(p["since"])} 매수', rest) if x))))
        return head, sorted(out, key=lambda x: -x[1])

    def mix(w):
        e, f = w["now"]["equity"], fx(last)
        kr, us = w["now"]["kr"] / e * 100, w["now"]["us"] * f / e * 100
        return kr, us, 100 - kr - us

    def price_line(title, m, c, marks, n=60):
        """종목 가격 선 + 매수한 날 점. marks = [(날짜, 색)]."""
        s = [(d, v) for d, v in PX.get(m + c, {}).get("px", []) if d <= last][-n:]
        if len(s) < 5:
            return None
        ds = [d for d, _ in s]
        lb, seen = [], None
        for d in ds:
            lb.append(f"{int(d[5:7])}월" if d[5:7] != seen else "")
            seen = d[5:7]
        at = {}
        for d, cl in marks:
            k = next((j for j, x in enumerate(ds) if x >= d), None)
            if k is not None:
                at[str(k)] = cl
        return ["line", title, lb, [["종가", [v for _, v in s], "main", "solid"]], "n0" if m == "kr" else "n1", {"marks": at}]

    def grouped(bs, up):
        """매수 줄을 종목 · 매수일로 묶는다 → [(종목, 상승률, 값 글자, 보조 줄)]. 같은 것(종목 · 날짜 · 상승률)은 한 번, 달라지는 것(매수 이유 · 투자자)은 아래에 이유마다.
        회원: 같은 종목 · 같은 날 묶음에 사람 수로 들고, 성적표를 공개한 회원은 별명(이유 갈래를 보냈으면 갈래 아래)으로. 회원만 매수한 종목은 up(상승한 쪽 목록인가)에 맞는 것만 새 줄로."""
        seen = collections.Counter((b["i"], b["why"]) for b in buys if b["why"])   # 같은 투자자가 같은 글로 매수한 종목 수
        g = collections.OrderedDict()
        for b in bs:
            g.setdefault((b["m"], b["c"], b["day"]), []).append(b)

        def member(key):
            e = MB.get(key) or {"open": {}, "anon": 0}
            by_, bare = collections.OrderedDict(), []
            for pid, (nick, w) in e["open"].items():
                (by_.setdefault(w, []) if w else bare).append([pid, nick])
            return len(e["open"]) + e["anon"], [["m", w, ps, ""] for w, ps in by_.items()], ([["m", "", bare, "매수 이유 없이 매수 : "]] if bare else [])

        out = []
        for key, v in g.items():
            why, rep_ = collections.OrderedDict(), []
            for b in v:
                if seen[(b["i"], b["why"])] > 1:
                    rep_.append(b)   # 종목마다 값이 달라지지 않는 이유
                else:
                    why.setdefault(b["why"] or f"{how(b['i'])}의 조건에 맞아 매수했습니다.", []).append(who(b["i"]))
            if not why:   # 달라지는 이유가 하나도 없는 종목 = 되풀이되는 이유를 그대로 보임
                for b in rep_:
                    why.setdefault(b["why"], []).append(who(b["i"]))
                rep_ = []
            n_, picked, bare = member(key)
            sub = [["t", f'{md(v[0]["day"])}에 {len({b["i"] for b in v}) + n_}명 매수']]
            for t, ns_ in why.items():
                sub += [["b", t], ["n", " · ".join(ns_)]]
            sub += picked
            if rep_:
                sub.append(["s", "투자법이 정한 대로 여러 종목을 함께 매수 : " + ", ".join(dict.fromkeys(who(b["i"]) for b in rep_))])
            out.append((v[0]["n"], v[0]["rise"], col(v[0]["rise"], pct(v[0]["rise"])), sub + bare))
        for key, e in MB.items():   # 가상 투자자는 매수하지 않은 종목 · 날
            m, c, day = key
            p0, p1 = e["px"] or price(m, c, day), price(m, c, last)
            if key in BK or not p0 or not p1 or (p1 / p0 - 1 > 0) != up:
                continue
            n_, picked, bare = member(key)
            out.append((PX[m + c]["n"], p1 / p0 - 1, col(p1 / p0 - 1, pct(p1 / p0 - 1)), [["t", f"{md(day)}에 {n_}명 매수"]] + picked + bare))
        return sorted(out, key=lambda x: -x[1] if up else x[1])

    # ══ 순위 탭 ══
    t1, tN = rows[0]["id"], rows[-1]["id"]
    h1, g1 = pos_gain(ws[t1])
    up1 = sum(1 for x in g1 if x[1] > 0)
    s1 = card("가상 투자자 1등은¶무엇을 매수했나?" if above else "1등은 무엇을 매수했나?", f"{len(g1)}종목", [
        say(f"{G1} {esc(who(t1))} 님은 {len(g1)}종목을 보유하고 있어요. {up1}종목이 매수한 가격보다 상승했고, {len(g1) - up1}종목이 하락했어요.", "bars"),
        bars(f"{G1} {who(t1)} 님이 보유한 종목 (매수한 뒤 상승률)", [(n, g, col(g, pct(g)), sub) for n, g, sub in g1], signed=True, unit="종목", head=h1),
        ["row", "투자법", esc(how(t1)), way[t1]["one"]],
        ["row", "수익률", col(ret[t1], pct(ret[t1])), f"{'가상 투자자 ' if above else ''}{N}명 가운데 1등"],
    ], "up", "target", True)

    low = next(r["id"] for r in reversed(rows) if ws[r["id"]]["pos"])
    hl, gl = pos_gain(ws[low])
    gl = gl[::-1]
    dnl = sum(1 for x in gl if x[1] < 0)
    s3 = card(f"{rank[low]}등은 무엇을 매수했나?", f"{len(gl)}종목", [
        say(f"{rank[low]}등 {esc(who(low))} 님은 {len(gl)}종목을 보유하고 있어요. {dnl}종목이 매수한 가격보다 하락했고, {len(gl) - dnl}종목이 상승했어요.", "scope", True),
        bars(f"{rank[low]}등 {who(low)} 님이 보유한 종목 (매수한 뒤 상승률)", [(n, g, col(g, pct(g)), sub) for n, g, sub in gl], signed=True, unit="종목", head=hl),
        ["row", "투자법", esc(how(low)), way[low]["one"]],
        ["row", "수익률", col(ret[low], pct(ret[low])), f"{N}명 가운데 {rank[low]}등"],
    ], "down", "trend_down")

    a, b = mix(ws[t1]), mix(ws[tN])
    fb = lambda i: min((x["day"] for x in buys if x["i"] == i), default=None)  # noqa: E731
    s2 = card("가상 투자자 1등과 꼴찌는¶무엇이 달랐나?" if above else "1등과 꼴찌는¶무엇이 달랐나?", f"현금 {a[2]:.0f}% · {b[2]:.0f}%", [
        say(f"{G1} {esc(who(t1))} 님은 자산의 <b>{100 - a[2]:.0f}%</b>를 주식으로 보유했고, {N}등 {esc(who(tN))} 님은 <b>{100 - b[2]:.0f}%</b>를 보유했어요.", "point"),
        ["gbars", "자산 구성 (단위 : %)", [["한국 주식", [a[0], b[0]]], ["미국 주식", [a[1], b[1]]], ["현금", [a[2], b[2]]]], [[f"1등 {who(t1)}", "main"], [f"{N}등 {who(tN)}", "cmp"]], "pct0", False],
        ["row", "보유 종목 수", f"1등 {len(ws[t1]['pos'])}개 · {N}등 {len(ws[tN]['pos'])}개", ""],
        ["row", "처음 매수한 날", f"1등 {md(fb(t1)) if fb(t1) else '없음'} · {N}등 {md(fb(tN)) if fb(tN) else '없음'}", ""],
        ["row", "가장 큰 종목의 비중", f"1등 {rows[0]['all']['top_w'] * 100:.0f}% · {N}등 {rows[-1]['all']['top_w'] * 100:.0f}%", ""],
    ], icon="scale")

    bk, bu = top["bench"]["all"]["KOSPI"], top["bench"]["all"]["US"]
    rk = lambda v: sum(1 for r in rows if r["all"]["ret"] > v) + 1  # noqa: E731
    s4 = card("지수만 보유했다면¶몇 등인가?", f"KOSPI {rk(bk)}등", [
        say(f"같은 기간 KOSPI는 {col(bk, pct(bk))}, S&P 500은 {col(bu, pct(bu))}였어요. KOSPI보다 앞선 투자자는 {N}명 가운데 <b>{rk(bk) - 1}명</b>이에요.", "bars"),
        ["pie", "KOSPI와 견준 투자자 수", [["KOSPI보다 앞선 투자자", rk(bk) - 1, "main"], ["KOSPI보다 뒤진 투자자", N - rk(bk) + 1, "cmp"]], f"{rk(bk) - 1}명", "앞섬", "명"],
        ["row", "KOSPI만 보유했다면", f"{rk(bk)}등", f"{md(days[0])} ~ {md(last)} {pct(bk)}"],
        ["row", "S&P 500만 보유했다면", f"{rk(bu)}등", f"{md(days[0])} ~ {md(last)} {pct(bu)}"],
    ], icon="gauge")

    hi, lo = rows[:10], rows[-10:]
    av = lambda rs, k: sum(r["all"][k] for r in rs) / len(rs) * 100  # noqa: E731
    loans = [i for i, w in ws.items() if w["now"]["loan"]]
    s5 = card("상위권은 위험을 더 져서¶상승했나?", f"비중 {av(hi, 'top_w'):.0f}% · {av(lo, 'top_w'):.0f}%", [
        say(f"상위 10명은 가장 큰 종목 하나에 자산의 평균 <b>{av(hi, 'top_w'):.0f}%</b>를, 하위 10명은 <b>{av(lo, 'top_w'):.0f}%</b>를 실었어요.", "point"),
        ["gbars", "상위 10명과 하위 10명 (단위 : %)", [["가장 큰 종목 비중", [av(hi, "top_w"), av(lo, "top_w")]], ["최대하락", [av(hi, "worst"), av(lo, "worst")]]],
         [["상위 10명", "main"], ["하위 10명", "cmp"]], "pct1", False],
        ["row", "금액을 빌린 투자자", f"{len(loans)}명" if loans else "없음", "빌려서 매수한 투자자"],
    ], icon="pulse")

    E = {i: dict((d, v) for d, v in ws[i]["equity"]) for i in ws}
    seed = top["seed"]

    def day_rank(d):
        v = {i: round(E[i][d]) for i in ws if E[i].get(d)}   # 같은 자산 = 같은 등수
        return {i: sum(1 for x in v.values() if x > e) + 1 for i, e in v.items()}
    DR = {d: day_rank(d) for d in days}
    firsts = [(lambda f: f[0] if len(f) == 1 else None)([i for i, k in DR[d].items() if k == 1]) for d in days]
    firsts_seq = [f for f in firsts if f]
    streak = 0
    for f in reversed(firsts):
        if f != t1:
            break
        streak += 1
    changes = sum(1 for k in range(1, len(firsts_seq)) if firsts_seq[k] != firsts_seq[k - 1])
    d5 = days[-6] if len(days) > 5 else days[0]
    mv = sorted(((DR[d5].get(i, N) - DR[last].get(i, N), i) for i in ws), reverse=True)
    flip = max(range(1, len(days)), key=lambda k: sum(1 for i in ws if DR[days[k]].get(i) != DR[days[k - 1]].get(i)))
    lb = [md(d) if (k % 5 == 0 and len(days) - 1 - k >= 3) or k == len(days) - 1 else "" for k, d in enumerate(days)]   # 끝 날짜와 겹치는 이름은 뺀다
    ser = [[who(r["id"]), [round((E[r["id"]].get(d, seed) / seed - 1) * 100, 1) for d in days], c, "solid"] for r, c in zip(rows[:3], ("main", "s1", "s2"))]
    ser.append(["KOSPI", [round((v / top["idx"]["KOSPI"][0] - 1) * 100, 1) for v in top["idx"]["KOSPI"]], "cmp", "dash"])
    up5 = lambda x: f'⟦{"u" if x[0] > 0 else "d"}|{esc(who(x[1]))} ⟧⟦{"tu" if x[0] > 0 else "td"}|{abs(x[0])}계단⟧'  # noqa: E731
    s6 = card("가상 투자자 1등은¶며칠째 1등인가?" if above else "1등은 며칠째 1등인가?", f"{streak}거래일째", [
        say(f"{esc(who(t1))} 님이 <b>{streak}거래일째</b> {G1}이에요. {md(days[0])}부터 1등이 {changes}번 바뀌었어요.", "finger"),
        ["line", "상위 3명의 수익률 흐름 (단위 : %)", lb, ser, "spct1", {"ends": True}],
        ["row", "최근 5거래일 가장 많이 올라온 투자자", up5(mv[0]), f"{DR[d5].get(mv[0][1])}등 → {DR[last].get(mv[0][1])}등 · {how(mv[0][1])}"],
        ["row", "최근 5거래일 가장 많이 내려간 투자자", up5(mv[-1]), f"{DR[d5].get(mv[-1][1])}등 → {DR[last].get(mv[-1][1])}등 · {how(mv[-1][1])}"],
        ["row", "순위가 가장 많이 바뀐 날", md(days[flip]), f"{sum(1 for i in ws if DR[days[flip]].get(i) != DR[days[flip - 1]].get(i))}명의 자리가 바뀜"],
    ], icon="calendar")

    s7 = card("시작한 지 한 달인 순위에서¶무엇을 알 수 있나?", f"{len(days)}거래일", [
        say(f"가상 투자자 {N}명이 {len(days)}거래일 동안 매수 <b>{nb}번</b>, 매도 <b>{ns}번</b>을 했어요. 매도가 쌓일수록 투자법의 차이가 더 잘 보여요.", "clip"),
        ["row", "순위 기간", f"{md(days[0])} ~ {md(last)}", "모두 가상의 10억원으로 시작"],
        ["row", "체결 가격", "다음 거래일 종가", "조건이 맞은 날의 다음 거래일 종가에 매수 · 매도한 것으로 계산"],
        ["row", "수수료 · 세금", "실제와 같은 비율", "거래 수수료 · 증권거래세 · 환전 비용 · 양도세를 뺀 성적"],
        ["link", "투자법 30가지 규칙 보기", "methods"],
    ], icon="clock")

    s8 = card("내 매수는 전체 가운데¶어느 자리인가?", "준비 중", [
        ["empty", "회원 순위가 열리면 나옵니다", "내 매수의 자리와 나와 비슷하게 거래한<br>가상 투자자를 찾아 드립니다", "mi_empty_report"],
    ], icon="person")

    # ══ 매수 탭 ══
    U = sorted(ups, key=lambda b: -b["rise"])
    D = sorted(dns, key=lambda b: b["rise"])
    b1 = card("매수한 뒤 가장 많이¶상승한 종목은?", U[0]["n"], [
        say(f"매수 {nb}번 가운데 <b>{len(U)}번</b>이 매수한 가격보다 상승했어요. 가장 많이 상승한 종목은 {esc(who(U[0]['i']))} 님이 {md(U[0]['day'])}에 매수한 {esc(U[0]['n'])}예요.", "finger"),
        bars("매수한 뒤 상승률과 매수 이유", grouped(U, True), signed=True, unit="종목", wide=[112, 62]),
    ], "up", "trend", True)

    x = U[0]
    s = [(d, v) for d, v in PX.get(x["m"] + x["c"], {}).get("px", []) if d <= last]
    lo60 = min(v for _, v in s[-60:]) if s else x["px"]
    aft = [(v, d) for d, v in s if d >= x["day"]]
    lo_after = min(aft) if aft else (x["px"], x["day"])
    held = any(p["t"] == x["c"] for p in ws[x["i"]]["pos"])
    b3 = card(f"{x['n']} 매수는¶어떻게 나왔나?", f"{md(x['day'])} 매수", [
        say(f"{md(x['day'])}에 <b>{len({b['i'] for b in buys if b['c'] == x['c'] and b['day'] == x['day']})}명</b>이 매수했어요. 매수 가격은 최근 60거래일 가장 낮은 가격보다 {col(1, pct(x['px'] / lo60 - 1))} 높았어요.", "scope"),
        price_line(f"{x['n']} 가격과 매수한 날 (최근 60거래일)", x["m"], x["c"], [(x["day"], "up")]),
        ["row", "매수 가격", unit_px(x["m"], x["px"]), f"{who(x['i'])} · {how(x['i'])}"],
        ["row", "매수한 뒤 가장 낮았던 가격", col(lo_after[0] / x["px"] - 1, pct(lo_after[0] / x["px"] - 1)), f"{md(lo_after[1])} 종가 · 매수 가격 대비"],
        ["row", "지금", "보유 중" if held else "매도함", f"{md(last)} 종가 기준 {pct(x['rise'])}"],
        ["empty", "매수한 날의 소식은 준비 중입니다", "소식 기록이 쌓이면 매수한 날<br>종목에 있던 일을 함께 보여 드립니다", "mi_empty_news"],
    ], icon="news")

    by = collections.defaultdict(list)
    for b in buys:
        by[(b["m"], b["c"])].append(b)
    multi = sorted(((k, v) for k, v in by.items() if len({b["i"] for b in v}) > 1), key=lambda kv: -len({b["i"] for b in kv[1]}))
    b6 = card("매수한 뒤 가장 많이¶하락한 종목은?", D[0]["n"] if D else "없음", [
        say(f"매수 {nb}번 가운데 <b>{len(D)}번</b>은 매수한 가격보다 하락했어요. 가장 많이 하락한 종목은 {esc(who(D[0]['i']))} 님이 {md(D[0]['day'])}에 매수한 {esc(D[0]['n'])}예요.", "look", True),
        bars("매수한 뒤 하락률과 매수 이유", grouped(D, False), signed=True, unit="종목", wide=[112, 62]),
    ], "down", "trend_down") if D else None

    # ══ 투자법 탭 ══
    grp = collections.defaultdict(list)
    for r in rows:
        grp[way[r["id"]]["group"]].append(r)
    ga = {g: sum(r["all"]["ret"] for r in rs) / len(rs) for g, rs in grp.items()}
    gbest = max(ga, key=ga.get)
    m1 = card("어떤 투자법의 성적이¶좋은가?", GROUP[gbest], [
        say(f"투자법 30가지를 세 갈래로 묶으면 <b>{GROUP[gbest]}</b> 갈래의 평균 수익률이 {col(ga[gbest], pct(ga[gbest]))}로 가장 높아요.", "bars"),
        ["vbars", "갈래마다 평균 수익률 (단위 : %)", [[GROUP[g], ga[g] * 100, None] for g in GROUP if g in ga] + [["KOSPI", bk * 100, "cmp"], ["S&P 500", bu * 100, "cmp"]], "spct1", True],
    ] + [["row", f"{GROUP[g]} {len(grp[g])}가지", f'{col(grp[g][0]["all"]["ret"], pct(grp[g][0]["all"]["ret"]))} ~ {col(grp[g][-1]["all"]["ret"], pct(grp[g][-1]["all"]["ret"]))}',
          f'가장 높음 {how(grp[g][0]["id"])} · 가장 낮음 {how(grp[g][-1]["id"])}'] for g in GROUP if g in grp], icon="bars", opened=True)

    gu = lambda g, up: sum(1 for b in buys if way[b["i"]]["group"] == g and (b["rise"] > 0) == up)  # noqa: E731
    m3 = card("매수한 뒤 상승한 매수는¶몇 번인가?", f"{nb}번 중 {len(U)}번", [
        say(f"매수 {nb}번 가운데 {len(U)}번이 상승했고 {len(D)}번이 하락했어요.", "clip"),
        ["pie", "매수한 뒤 가격 (전체)", [["상승한 매수", len(U), "pu"], ["하락한 매수", len(D), "pd"]], f"{round(len(U) / nb * 100)}%", "상승", "번"],
        ["gbars", "갈래마다 상승한 매수 · 하락한 매수 (단위 : 번)", [[GROUP[g], [gu(g, True), gu(g, False)]] for g in GROUP], [["상승한 매수", "pu"], ["하락한 매수", "pd"]], "n0", False],
    ], icon="pie")

    ik = top["idx"]["KOSPI"]
    wk = min(range(1, len(days)), key=lambda k: ik[k] / ik[k - 1])
    dday, dprev = days[wk], days[wk - 1]
    dch = {i: E[i][dday] / E[i][dprev] - 1 for i in ws if E[i].get(dday) and E[i].get(dprev)}
    inv = [i for i in dch if any(b["i"] == i and b["day"] < dday for b in buys)]
    kfall = ik[wk] / ik[wk - 1] - 1
    least = sorted(inv, key=lambda i: -dch[i])
    gd = {g: [dch[i] for i in inv if way[i]["group"] == g] for g in GROUP}
    m4 = card("지수가 크게 하락한 날¶누가 덜 하락했나?", who(least[0]), [
        say(f"{md(dday)}에 KOSPI가 {col(kfall, pct(kfall))} 하락했어요. 주식을 보유하고 있던 {len(inv)}명 가운데 {sum(1 for i in inv if dch[i] > kfall)}명이 KOSPI보다 덜 하락했어요.", "scope", True),
        ["vbars", f"{md(dday)} 하루 자산 변화 (갈래 평균 · 단위 : %)", [[GROUP[g], sum(v) / len(v) * 100, None] for g, v in gd.items() if v] + [["KOSPI", kfall * 100, "cmp"]], "spct2", True],
        bars(f"{md(dday)} 하루 자산 변화 (덜 하락한 순서)", [(who(i), dch[i], col(dch[i], pct(dch[i], 2)), P(how(i))) for i in least], signed=True, unit="명"),
    ], icon="trend_down") if least else None

    mk = lambda m: [b for b in buys if b["m"] == m]  # noqa: E731
    avr = lambda bs: sum(b["rise"] for b in bs) / len(bs) * 100 if bs else 0  # noqa: E731
    sp = lambda v: f"{v:+.1f}%".replace("-", "−")  # noqa: E731
    m5 = card("한국 주식과 미국 주식,¶어디에서 더 상승했나?", "한국" if avr(mk("kr")) > avr(mk("us")) else "미국", [
        say(f"한국 주식 매수 {len(mk('kr'))}번의 평균 상승률은 {col(avr(mk('kr')), sp(avr(mk('kr'))))}, 미국 주식 매수 {len(mk('us'))}번은 {col(avr(mk('us')), sp(avr(mk('us'))))}예요.", "bars"),
        ["gbars", "매수한 뒤 평균 상승률과 지수 (단위 : %)", [["한국", [avr(mk("kr")), bk * 100]], ["미국", [avr(mk("us")), bu * 100]]], [["가상 투자자의 매수", "main"], ["지수 (KOSPI · S&P 500)", "cmp"]], "spct1", True],
        ["row", "한국 주식 매수", f"{len(mk('kr'))}번", f"상승 {sum(1 for b in mk('kr') if b['rise'] > 0)}번 · 하락 {sum(1 for b in mk('kr') if b['rise'] <= 0)}번"],
        ["row", "미국 주식 매수", f"{len(mk('us'))}번", f"상승 {sum(1 for b in mk('us') if b['rise'] > 0)}번 · 하락 {sum(1 for b in mk('us') if b['rise'] <= 0)}번 · 가격은 달러 기준"],
    ], icon="dollar")

    cnt = {i: sum(1 for t in w["trades"] if t["kind"] in ("매수", "매도")) for i, w in ws.items()}
    cl = [("10번 이상", [i for i in ws if cnt[i] >= 10]), ("1 ~ 9번", [i for i in ws if 0 < cnt[i] < 10]), ("거래 없음", [i for i in ws if not cnt[i]])]
    am = lambda ids: sum(ret[i] for i in ids) / len(ids) * 100 if ids else 0  # noqa: E731
    cb = max(cl, key=lambda x: am(x[1]))
    m6 = card("자주 거래한 투자자와 적게 거래한¶투자자, 누가 앞섰나?", cb[0], [
        say(f"거래 횟수로 셋으로 나누면 <b>{cb[0]}</b> 묶음의 평균 수익률이 가장 높아요. 보유 기간은 매도가 쌓이면 함께 보여 드려요.", "clip"),
        ["vbars", "거래 횟수마다 평균 수익률 (단위 : %)", [[n, am(ids), None] for n, ids in cl if ids], "spct1", True],
    ] + [["row", n, f"{len(ids)}명", f"평균 수익률 {sp(am(ids))}"] for n, ids in cl if ids], icon="volume")

    cost = {i: sum((t.get("fee", 0) + t.get("tax", 0)) * (fx(t["day"]) if t["mkt"] == "us" else 1) for t in w["trades"]) for i, w in ws.items()}
    gross = sorted(ws, key=lambda i: -(ws[i]["now"]["equity"] + cost[i]))
    moved = [i for k, i in enumerate(gross) if rank[i] != k + 1]
    cs = sorted(ws, key=lambda i: -cost[i])
    share = f"{sum(cost.values()) / N / seed * 100:.2f}%"
    m7 = card("수수료 · 세금을 빼기 전과¶뒤에 순위가 달라지나?", f"{len(moved)}명 달라짐" if moved else "그대로", [
        say(f"수수료 · 세금은 한 명 평균 자산의 <b>{share}</b>예요. 수수료 · 세금을 빼기 전 순위와 견주면 {len(moved)}명의 자리가 달라요." if moved else
            f"수수료 · 세금은 한 명 평균 자산의 <b>{share}</b>예요. 수수료 · 세금을 빼기 전에도 순위는 같아요.", "clip"),
        bars("자산에서 수수료 · 세금이 차지한 비율", [(who(i), cost[i], f"{cost[i] / seed * 100:.2f}%", P(f"{how(i)} · 거래 {cnt[i]}번")) for i in cs if cost[i] > 0], unit="명"),
    ], icon="won")

    idle = [r["id"] for r in rows if not cnt[r["id"]]]
    m8 = card("한 번도 매수하지 않은¶투자법이 있나?", f"{len(idle)}가지" if idle else "없음", [
        say(f"{len(idle)}가지 투자법은 조건이 맞는 날을 기다리고 있어요. 현금을 그대로 들고 있어서 수익률은 0%예요." if idle else "30가지 투자법이 모두 한 번 이상 매수했어요.", "look", True),
    ] + [["row", how(i), "매수 0번", f"{who(i)} · {way[i]['one']}"] for i in idle], icon="clock")

    # ══ 종목 탭 ══
    hold = collections.defaultdict(list)
    val = collections.Counter()
    sec = collections.Counter()
    for i, w in ws.items():
        for p in w["pos"]:
            hold[(p["m"], p["t"], p["n"])].append(i)
            val[p["m"]] += p["krw"]
            sec[PX.get(p["m"] + p["t"], {}).get("sec", "기타")] += p["krw"]
    hm = lambda k: HM[(k[0], k[1])]  # noqa: E731 — 그 종목을 보유한 회원 수
    H = sorted(hold.items(), key=lambda kv: (-len(kv[1]) - hm(kv[0]), kv[0][2]))
    t1c = card("가상 투자자가 가장 많이¶보유한 종목은?", H[0][0][2], [
        say(f"{N}명이 보유한 종목은 모두 <b>{len(H)}개</b>예요. {esc(H[0][0][2])}는 {len(H[0][1]) + hm(H[0][0])}명이 보유했어요.", "finger"),
        bars("보유한 투자자 수", [(k[2], len(v) + hm(k), f"{len(v) + hm(k)}명", P(" · ".join([who(i) for i in sorted(v, key=lambda i: rank[i])] + ([f"회원 {hm(k)}명"] if hm(k) else [])))) for k, v in H], unit="종목", wide=[112, 40]),
    ], icon="building", opened=True)

    rec = [b for b in buys if b["day"] >= d5]
    rs_ = [s for s in sells if s["day"] >= d5]
    t2c = card("요즘 가장 많이 매수 · 매도한¶종목은?", f"매수 {len(rec)}번", [
        say(f"최근 5거래일({md(d5)} ~ {md(last)}) 매수는 <b>{len(rec)}번</b>, 매도는 <b>{len(rs_)}번</b>이에요.", "clip"),
    ] + [["row", f"{who(i)} · {how(i)}", f"{len(v)}종목", " · ".join(b["n"] for b in v)] for i, v in sorted(((i, [b for b in rec if b["i"] == i]) for i in {b["i"] for b in rec}), key=lambda kv: (-len(kv[1]), kv[0]))]
        + ([["row", f"{md(s['day'])} 매도 {s['n']}", esc(who(s["i"])), how(s["i"])] for s in rs_] or [["empty", "최근 5거래일 매도가 없습니다", "매도가 나오면 종목과 투자자를 보여 드립니다", "mi_empty_trade"]]), icon="volume")

    t3c = None
    if multi:
        mm = sorted(multi, key=lambda kv: (-len({how(b["i"]) for b in kv[1]}), -sum(1 for b in kv[1] if b["why"])))
        _, wv = next((kv for kv in mm if sum(1 for b in kv[1] if b["why"]) > 1), mm[0])
        seen, wrows = set(), []
        for b in sorted(wv, key=lambda b: b["day"]):
            if b["i"] in seen:
                continue
            seen.add(b["i"])
            wrows.append(["row", f"{who(b['i'])} · {how(b['i'])}", f"{md(b['day'])} 매수", b["why"] or "이유 글 준비 중"])
        t3c = card("서로 다른 투자법이¶같은 종목을 매수한 이유는?", wv[0]["n"], [
            say(f"{esc(wv[0]['n'])}는 투자법 <b>{len(seen)}가지</b>가 서로 다른 조건으로 매수했어요.", "scope"),
        ] + wrows, icon="news")

    sold = {(s["m"], s["c"]): s for s in sells}
    both = [(s, [b for b in by.get(k, []) if b["i"] != s["i"]]) for k, s in sold.items()]
    both = [(s, bs) for s, bs in both if bs]
    t4c = card("한쪽은 매수하고 다른 쪽은¶매도한 종목이 있나?", f"{len(both)}종목" if both else "아직 없음",
               ([say(f"매도된 {ns}종목 가운데 {len(both)}종목은 다른 투자자가 매수했어요.", "scope")]
                + [["row", s["n"], f"{md(s['day'])} 매도", f"매도 {who(s['i'])}({how(s['i'])}) · 매수 " + " · ".join(f"{who(b['i'])}({md(b['day'])})" for b in bs)] for s, bs in both]) if both else
               [["empty", "아직 없습니다", f"매도가 {ns}번뿐입니다. 매도가 쌓이면<br>매수와 매도가 갈린 종목을 보여 드립니다", "mi_empty_trade"]], icon="scale")

    tops, lows = {r["id"] for r in hi}, {r["id"] for r in lo}
    only_t = [k[2] for k, v in H if set(v) <= tops]
    only_l = [k[2] for k, v in H if set(v) <= lows]
    t5c = card("상위권만 보유한 종목 ·¶하위권만 보유한 종목은?", f"{len(only_t)}개 · {len(only_l)}개", [
        say(f"상위 10명만 보유한 종목은 <b>{len(only_t)}개</b>, 하위 10명만 보유한 종목은 <b>{len(only_l)}개</b>예요.", "point"),
        ["row", "상위 10명만 보유", f"{len(only_t)}개", " · ".join(only_t) or "없음"],
        ["row", "하위 10명만 보유", f"{len(only_l)}개", " · ".join(only_l) or "없음"],
    ], icon="target")

    solo = sorted((v[0] for v in by.values() if len({b["i"] for b in v}) == 1), key=lambda b: -b["rise"])
    bsub = lambda b: P(f'{who(b["i"])} · {md(b["day"])} 매수' + ("" if b["why"] else f' · {how(b["i"])}')) + P(b["why"])  # noqa: E731
    t6c = card("혼자만 매수한 종목 가운데¶가장 많이 상승한 종목은?", solo[0]["n"], [
        say(f"{N}명 가운데 한 명만 매수한 종목은 <b>{len(solo)}개</b>예요. 가장 많이 상승한 종목은 {esc(who(solo[0]['i']))} 님이 매수한 {esc(solo[0]['n'])}예요.", "finger"),
        bars("한 명만 매수한 종목의 상승률", [(b["n"], b["rise"], col(b["rise"], pct(b["rise"])), bsub(b)) for b in solo], signed=True, unit="종목", wide=[112, 62]),
    ], icon="person") if solo else None

    allv = sum(w["now"]["equity"] for w in ws.values())
    cash = allv - val["kr"] - val["us"]
    sv = sum(sec.values()) or 1
    t7c = card("한국 · 미국, 어느 업종에¶몰려 있나?", sec.most_common(1)[0][0], [
        say(f"{N}명의 자산을 모두 더하면 <b>{round(cash / allv * 100)}%</b>가 현금이에요. 주식 가운데는 {esc(sec.most_common(1)[0][0])} 업종이 가장 커요.", "bars"),
        ["vbars", "30명의 자산 구성 (단위 : %)", [["한국 주식", val["kr"] / allv * 100, "main"], ["미국 주식", val["us"] / allv * 100, "s1"], ["현금", cash / allv * 100, "cmp"]], "pct0", False],
        bars("업종마다 비중 (보유한 주식 가운데)", [(n, v / sv, f"{v / sv * 100:.0f}%") for n, v in sec.most_common()], unit="업종"),
    ], icon="pie") if sec else None

    t8c = card("내 보유 종목 · 관심 종목을¶누가 보유했나?", "준비 중", [["empty", "준비 중입니다", "보유 종목 · 관심 종목을 등록하면<br>같은 종목을 보유한 가상 투자자를 찾아 드립니다", "mi_empty_alert"]], icon="person")
    t9c = card("다음에 매수 · 매도하려는¶종목은?", "준비 중", [["empty", "준비 중입니다", "가상 투자자의 매수 예정 · 매도 예정은<br>공개가 정해지면 보여 드립니다", "mi_empty_flow"]], icon="calendar")

    # ══ 매도 · 위험 탭 ══
    S_ = sorted(sells, key=lambda s: s["after"])
    worst = min(sells, key=lambda s: s["gain"]) if sells else None
    x1 = card("매도한 뒤 가격은¶어떻게 됐나?", f"매도 {ns}번", [
        say(f"아직 매도가 <b>{ns}번</b>뿐이에요. 매도한 뒤 하락했으면 잘 나온 매도, 상승했으면 아쉬운 매도예요.", "scope"),
        bars("매도한 뒤 가격 변화", [(s["n"], s["after"], col(s["after"], pct(s["after"])), [["t", f'{md(s["day"])}에 {who(s["i"])} 님이 매도, 손익률 {pct(s["gain"])}']] + ([["b", s["why"]]] if s["why"] else [])) for s in S_], signed=True, unit="번"),
        ["row", "가장 큰 손실을 낸 거래", esc(worst["n"]), f'손익률 {pct(worst["gain"])} · {who(worst["i"])}'],
    ], icon="trend", opened=True) if sells else None
    x2 = card("손실 한도에 걸려 매도한¶종목은 어떻게 됐나?", "준비 중", [["empty", "손실 한도로 매도한 기록을 모으는 중입니다", "매도가 쌓이면 매도한 뒤의 가격을<br>그래프로 보여 드립니다", "mi_empty_profit"]], icon="trend_down")
    wins = [s for s in sells if s["gain"] > 0]
    x3 = card("이익을 실현한 매도는¶며칠 보유한 뒤였나?", f"{len(wins)}번" if wins else "아직 없음", [["empty", "이익을 실현한 매도가 아직 없습니다", f"매도 {ns}번이 모두 손실이었습니다. 이익을 실현한<br>매도가 나오면 보유 기간을 보여 드립니다", "mi_empty_profit"]], icon="calendar")

    safe = sorted([r for r in rows if r["all"]["ret"] > 0], key=lambda r: -r["all"]["worst"])
    x5 = card("최대하락이 작으면서¶수익을 낸 투자자는?", who(safe[0]["id"]), [
        say(f"수익을 낸 투자자는 <b>{len(safe)}명</b>이에요. 수익을 낸 투자자 가운데 자산이 가장 덜 줄었던 투자자는 {esc(who(safe[0]['id']))} 님이에요.", "point"),
        bars("수익을 낸 투자자의 최대하락 (작은 순서)", [(who(r["id"]), r["all"]["worst"], pct(r["all"]["worst"]), P(f'수익률 {pct(r["all"]["ret"])} · {how(r["id"])}')) for r in safe], unit="명"),
    ], icon="gauge") if safe else None

    cs_ = sorted(ws, key=lambda i: -mix(ws[i])[2])
    full = [i for i in cs_ if not ws[i]["pos"]]
    x6 = card("현금을 가장 많이 들고 있는¶투자자는?", f"{len(full)}명 100%" if full else who(cs_[0]), [
        say(f"현금 비중이 90%를 넘는 투자자는 <b>{sum(1 for i in ws if mix(ws[i])[2] > 90)}명</b>이에요. 조건이 맞는 날까지 매수하지 않는 투자법이에요.", "look", True),
        bars("현금 비중", ([(f"매수하지 않은 {len(full)}명", 100, "100%", P(" · ".join(who(i) for i in full)))] if full else [])
             + [(who(i), mix(ws[i])[2], f"{mix(ws[i])[2]:.0f}%", P(how(i))) for i in cs_ if i not in full], unit="명"),
    ], icon="won")
    x7 = card("금액을 빌려 투자한¶투자자가 있나?", f"{len(loans)}명" if loans else "없음", [["empty", "금액을 빌린 투자자가 아직 없습니다", "빌려서 매수한 투자자가 나오면<br>성적과 함께 보여 드립니다", "mi_empty_tax"]], icon="dollar")

    tabs = [("순위", [s1, s3, s2, s4, s5, s6, s7, s8]), ("매수", [b1, b3, b6]), ("투자법", [m1, m3, m4, m5, m6, m7, m8]),
            ("종목", [t1c, t2c, t3c, t4c, t5c, t6c, t7c, t8c, t9c]), ("매도 · 위험", [x1, x2, x3, x5, x6, x7])]
    return {"v": 1, "day": last, "tabs": [{"name": n, "cards": [c for c in cs if c]} for n, cs in tabs]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pub", required=True, help="가상 투자자 공개 파일 폴더(bots.json · bots/ · people.json)")
    ap.add_argument("--data", required=True, help="종목 재료 폴더(<DIR>/kr · <DIR>/us)")
    ap.add_argument("--methods", required=True, help="투자법 설명 파일(comments/methods.json)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--open", default="", help="회원 공개 파일(v1/invest/open.json) — 없거나 못 읽으면 가상 투자자만")
    ap.add_argument("--rank", default="", help="회원 순위 파일(v1/invest/rank.json)")
    ap.add_argument("--whys", default="", help="이유 갈래 이름(my-stocks/why_names.json)")
    a = ap.parse_args()
    mem = {}
    for k in ("open", "rank", "whys"):
        try:
            mem[k] = json.load(open(getattr(a, k), encoding="utf-8")) if getattr(a, k) else None
        except (OSError, ValueError):
            mem[k] = None
    try:
        d = build(a.pub, a.data, a.methods, mem if mem["open"] or mem["rank"] else None)
    except Exception as e:   # 회원 자료가 틀려도 가상 투자자 카드는 낸다
        if not (mem["open"] or mem["rank"]):
            raise
        print(f"::warning::회원 자료를 섞지 못함 — 가상 투자자만 ({type(e).__name__}: {e})")
        d = build(a.pub, a.data, a.methods)
    json.dump(d, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"[순위 분석] 카드 {sum(len(t['cards']) for t in d['tabs'])}개 · 기준 {d['day']} · {os.path.getsize(a.out) // 1024}KB")


if __name__ == "__main__":
    main()
