"""모의투자 `순위 분석` 화면 목업 — 순위를 본 독자가 궁금해하는 것을 가상 투자자 30명의 공개 거래 기록에서 센다.

    python experiments/my-stocks/mock_rank_why.py --pub <공개 폴더> --out <목업 폴더>   # → mock_invest-rank-analysis.html

재료 = 공개 폴더(bots.json · bots/<id>.json · people.json, bots_public.py 가 만든 것) + 종목 가격(공개 브랜치 quick-kr · quick-us 의 종목 파일 px) + 매수 이유 글(why/).
꼴 = MY 투자분석(mock_invest_report)과 같은 부품: 하위 탭 · 질문 카드(질문 · 답) · 캐릭터 말풍선 · 막대 · 선 · 원형. 자료가 아직 없는 질문은 빈 화면 공통 꼴(그림 · 안내)로 채운다.
숫자는 전부 기록에서 센다. 상승률 = 매수 가격에서 마지막 종가까지.
"""
import argparse
import collections
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [HERE, EXP, os.path.join(EXP, "my-forecast"), os.path.join(EXP, "mock-invest"), os.path.join(EXP, "comments")]
import design_kit as dk  # noqa: E402
import mock_invest_report as R  # noqa: E402  — 말풍선 · 원형 그래프
import mock_my_page as MP  # noqa: E402  — 하위 탭 · 빈 화면 · 목업 쓰기

C = R.MF.cards
esc = R.esc
NAME = "mock_invest-rank-analysis.html"
RANK_MOCK = "mock_invest-rank-why.html"
NAME_MEMBER = "mock_invest-rank-analysis-member.html"   # 회원이 섞였을 때의 꼴(--members) — 회원 줄은 보기로 꾸민 것
MEMBERS = False
# 보기 회원: 묶음 차례 → [(별명, 매수 이유, 거래 공개)] · 거래를 공개하지 않은 회원은 사람 수에만 든다 · 이유는 거래를 공개한 회원이 보낸 것만
DEMO = {0: [("느긋한고래", "실적 발표를 앞두고 매수했습니다.", True), ("씩씩한개미", "", True), ("", "", False)],
        1: [("씩씩한개미", "", True), ("", "", False), ("", "", False)]}
DEMO_ONLY = ("삼성전자", [("느긋한고래", "", True), ("", "", False)])   # 회원만 매수했고 이유가 없는 종목
GROUP = {"value": "회사 가치", "price": "가격 흐름", "alloc": "자금 관리"}
MORE_JS = ("<style>[data-rw-next][data-open] .acc-chev{transform:rotate(180deg);}</style>"
           "<script>(function(){document.addEventListener('click',function(e){var b=e.target.closest('[data-rw-next]');if(!b)return;"
           "var p=b.parentElement,u=b.getAttribute('data-rw-next'),all=[].filter.call(p.children,function(c){return c.hasAttribute('data-rw-chunk');}),lab=b.querySelector('[data-rw-label]');"
           "if(b.hasAttribute('data-open')){all.forEach(function(c){c.hidden=true;});b.removeAttribute('data-open');lab.textContent=all[0].children.length+u+' 더 보기';"
           "var t=p.getBoundingClientRect().top;if(t<0)window.scrollBy(0,t-80);return;}"
           "var cs=all.filter(function(c){return c.hidden;});if(!cs.length)return;cs[0].hidden=false;"
           "if(cs.length<2){b.setAttribute('data-open','');lab.textContent='접기';return;}lab.textContent=cs[1].children.length+u+' 더 보기';});})();</script>")


# ── 재료 ──────────────────────────────────────────────────────────────
def load(pub, cache):
    J = lambda *p: json.load(open(os.path.join(pub, *p), encoding="utf-8"))  # noqa: E731
    top, people = J("bots.json"), J("people.json")
    ws = {r["id"]: J("bots", r["id"] + ".json") for r in top["rows"]}
    way = {m["id"]: m for m in json.load(open(os.path.join(EXP, "comments", "methods.json"), encoding="utf-8"))["methods"]}
    px = json.load(open(cache, encoding="utf-8")) if os.path.exists(cache) else {}
    need = {(t["mkt"], t["code"]) for w in ws.values() for t in w["trades"]}
    for m, c in sorted(need):
        if m + c in px:
            continue
        try:
            d = json.loads(subprocess.check_output(["git", "show", f"origin/quick-{m}:{m}/{c}.json"], cwd=EXP, stderr=subprocess.DEVNULL))
            import datetime as dt
            d0 = dt.date.fromisoformat(d["d0"])
            px[m + c] = {"sec": d.get("sec") or "기타", "px": [[(d0 + dt.timedelta(days=k)).isoformat(), v] for k, v in zip(d["dd"], d["px"]) if v]}
        except Exception:
            px[m + c] = {"sec": "기타", "px": []}
    json.dump(px, open(cache, "w", encoding="utf-8"))
    why = {}
    root = os.path.join(os.path.dirname(pub), "invest-why-pub", "why", "bots")
    if os.path.isdir(root):
        for i in os.listdir(root):
            for f in os.listdir(os.path.join(root, i)):
                for k, bl in json.load(open(os.path.join(root, i, f), encoding="utf-8")).items():
                    t = next((b.get("text") for b in bl if b.get("id") == "why" and b.get("text")), None)
                    if t:
                        why[i + "|" + k] = t
    return top, people, ws, way, px, why


# ── 부품 ──────────────────────────────────────────────────────────────
def pct(v, d=1):
    return f"{v * 100:+.{d}f}%".replace("-", "−")


def col(v, text):
    return f'<span style="color:{dk.UP if v > 0 else dk.DOWN if v < 0 else "#111"};">{text}</span>'


def md(day):
    return f"{int(day[5:7])}.{day[8:]}"


def T(t):
    t = re.sub(r"\(([^()]*)\)", lambda p: f'<span style="font-weight:400;font-size:{dk.AXIS_FS};">({p.group(1)})</span>', esc(t))
    return f"{dk.CHART_TITLE_M}{t}</span>"


def say(text, img="point", down=False):
    h = R.says(text, img=img)
    if down:
        h = h.replace("c_up_say_", "c_down_say_").replace('alt="상승이"', 'alt="하락이"')
    return (h, "html")


def empty(title, text, img="mi_empty_report"):
    """자료가 아직 없는 질문 — 빈 화면 공통 꼴(제목 · 설명 · 그림)."""
    return (f'<div style="margin:0 {dk.CHART_CARD_X}px;background:#fff;border:1px solid {dk.EMPH_WHITE_BD};border-radius:8px;">{MP.empty_tab(title, text, MP.MI_IMG.format(img), under=True, pic=84)}</div>', "html")


def bars(title, items, first=5, step=10, unit="개", signed=False, wide=None):
    """줄 막대 — items = [(이름, 크기 값, 값 글자(HTML), 보조 줄)]. signed = 값 부호 색 막대(상승 연빨강 · 하락 연파랑). 전부 싣고 first 개만 펼침."""
    if not items:
        return ("", "html")
    top = max(abs(v) for _, v, *_ in items) or 1
    w = wide or dk.bar_widths([esc(n) for n, *_ in items], [t for _, _, t, *_ in items])
    line = C.line_col("neutral")
    rows = []
    for k, (nm, v, vt, *sub) in enumerate(items):
        r = C.flat_rows([dk.bar_row(esc(nm), abs(v) / top, (C.sign_bg(v) if signed else dk.CHART_MAIN), vt, w, sub=sub[0] if sub else "", first=k == 0, val_px=C.FLAT_FS)], line)[0]
        rows.append(r)
    if len(rows) <= first:
        return (T(title) + '<span style="display:block;">' + "".join(rows) + "</span>", "html")
    ch = [rows[:first]] + [rows[i:i + step] for i in range(first, len(rows), step)]
    return (T(title) + '<span style="display:block;">' + "".join(ch[0]) + "".join(f'<div data-rw-chunk="1" hidden>{"".join(c)}</div>' for c in ch[1:])
            + f'<span data-rw-next="{unit}" style="display:block;padding-top:{C.MORE_GAP_TOP}px;cursor:pointer;"><span data-qmore="1" style="{dk.emph_more_style("neutral")}">'
            + f'<span data-rw-label="1">{len(ch[1])}{unit} 더 보기</span>{dk.ACC_CHEV}</span></span></span>', "html")


def vbars(title, items, fmt=lambda v: f"{v:+.1f}%".replace("-", "−"), signed=True, legend=()):
    cols = iter([c for *_, c in items])
    return (C.chart_card(T(title).replace(dk.CHART_TITLE_M, "").replace("</span>", "", 1) if False else title, [(nm, [v]) for nm, v, _ in items], [lambda v: next(cols) or C.sign_bg(v)],
                         [C.sign_fg if signed else (lambda v: "#111")], list(legend), fmt=fmt), "html")


def gbars(title, groups, series, fmt=lambda v: f"{v:+.1f}%".replace("-", "−"), signed=True):
    return (C.chart_card(title, groups, [(lambda c: lambda v: c)(c) for _, c in series], [C.sign_fg if signed else (lambda v: "#111")] * len(series), list(series), fmt=fmt), "html")


def qcard(title, ans, lines, tone="neutral", icon="bars", opened=False):
    """질문 카드 — MY 투자분석 질문 카드와 같은 꼴(질문 · 답 16/24 · 질문 앞 아이콘 · 말풍선 맨 앞)."""
    is_say = lambda t: t[1] == "html" and t[0].startswith('<div data-say="1"')  # noqa: E731
    is_ch = lambda t: len(t) == 2 and t[1] == "html" and dk.CHART_MARK in t[0][:600]  # noqa: E731
    lines = [t for t in lines if not (t[1] == "html" and not t[0])]
    lines = [t for t in lines if is_say(t)] + [t for t in lines if not is_say(t)]
    out = []
    for k, t in enumerate(lines):
        out.append((f'<div style="padding-top:14px;">{t[0]}</div>', "html") if is_ch(t) and not (k and is_ch(lines[k - 1])) else t)
    theme = {"up": "positive", "down": "negative"}.get(tone, "neutral")
    out = [(t[0].replace(dk.emph_more_style("neutral"), dk.emph_more_style(theme)), "html") if t[1] == "html" else t for t in out]   # 카드 안 더 보기 = 카드 색 버튼
    h = C.question_card(title, ans, theme, {"up": dk.UP, "down": dk.DOWN}.get(tone, "#111"), out, opened=opened)
    g = dk.ICON_GLYPHS[icon]
    ic = (f'<span aria-hidden="true" style="display:inline-flex;align-items:center;justify-content:center;flex:none;width:23px;height:23px;margin:0 6px 0 0;'
          f'box-sizing:border-box;background:none;border:1px solid {dk.CARD_DIR[theme][1]};border-radius:5px;color:#111;">'
          f'<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" style="display:block;">{g}</svg></span>')
    a, b = h.split("<summary", 1)
    b, c = b.split("</summary>", 1)
    b = b.replace(f"font-size:{dk.EMPH_Q};", "font-size:16px;").replace(f"line-height:{dk.LH_EMPH_Q};", "line-height:24px;")
    b = b.replace(f"flex:none;white-space:nowrap;font-weight:{dk.STATE_ANS_W};", "flex:none;white-space:nowrap;font-weight:700;")
    t0 = f"flex:1 1 auto;min-width:0;font-weight:{dk.STATE_TITLE_W};color:#111;font-size:16px;\">"
    b = b.replace(t0, f"flex:1 1 auto;min-width:0;display:flex;align-items:flex-start;font-weight:{dk.STATE_TITLE_W};color:#111;font-size:16px;\">{ic}<span>")
    b = b.replace('</span><span style="flex:none;white-space:nowrap;font-weight:700;', '</span></span><span style="flex:none;white-space:nowrap;font-weight:700;')
    c = c.replace(f"font-size:{dk.EMPH_Q};line-height:{dk.LH_EMPH_Q};", "font-size:16px;line-height:24px;")
    return '<div style="margin:0 0 7px;">' + a + "<summary" + b.replace("¶", "<br>") + "</summary>" + c + "</div>"


# ── 화면 ──────────────────────────────────────────────────────────────
def build(pub, cache):
    top, people, ws, way, PX, WHY = load(pub, cache)
    last, days = top["last"], top["idx"]["d"]
    fx = lambda day: top["fx"].get(day, top["fx"][max(top["fx"])])["us"]  # noqa: E731
    who = lambda i: people[i]["n"]  # noqa: E731
    how = lambda i: people[i]["m"]  # noqa: E731
    rows = sorted(top["rows"], key=lambda r: -r["all"]["ret"])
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
            f = fx(t["day"]) if m == "us" else 1
            if t["kind"] == "매수":
                p1 = price(m, c, last) or next((p["last"] for p in w["pos"] if p["t"] == c), t["px"])
                buys.append({"i": i, "day": t["day"], "m": m, "c": c, "n": t["n"], "px": t["px"], "rise": p1 / t["px"] - 1, "why": t.get("say") or WHY.get(f'{i}|{t["day"]}|{m}|{c}') or ""})
            elif t["kind"] == "매도":
                p1 = price(m, c, last) or t["px"]
                sells.append({"i": i, "day": t["day"], "m": m, "c": c, "n": t["n"], "px": t["px"], "why": t.get("say") or "", "after": p1 / t["px"] - 1, "gain": t["gain"] / (t["net"] - t["gain"]) if t.get("net") and t["net"] != t["gain"] else 0})
    nb, ns = len(buys), len(sells)
    ups, dns = [b for b in buys if b["rise"] > 0], [b for b in buys if b["rise"] <= 0]
    unit_px = lambda m, v: f"{v:,.0f}원" if m == "kr" else f"{v:,.2f}달러"  # noqa: E731
    bsub = lambda b: f'{who(b["i"])} · {md(b["day"])} 매수' + (f'<br>{esc(b["why"])}' if b["why"] else f' · {how(b["i"])}')  # noqa: E731

    BUL = ('<span style="display:block;position:relative;margin-top:6px;padding-left:10px;font-size:15px;line-height:23px;color:#111;word-break:keep-all;">'
           '<span aria-hidden="true" style="position:absolute;left:1px;top:9px;width:4px;height:4px;border-radius:2px;background:#111;"></span>{}</span>')
    sents = lambda t: [x.strip() for x in re.findall(r"[^.]+(?:\.\d+[^.]*)*\.", t or "")]  # noqa: E731 — 문장 나누기(소수점은 가르지 않음)

    def pos_gain(w):
        """한 투자자의 보유 종목 → (모든 줄에 같은 것 HTML, [(종목, 상승률, 보조 줄)]). 모든 종목에 같은 문장 · 같은 매수일은 위로 올려 한 번만, 줄에는 달라지는 것만 남긴다."""
        say_of = {b["c"]: sents(b["why"]) for b in reversed(buys) if b["i"] == w["id"]}   # 그 종목을 처음 매수한 날의 이유 문장
        ps = w["pos"]
        same = [x for x in say_of.get(ps[0]["t"], []) if all(x in say_of.get(p["t"], []) for p in ps)] if ps else []
        days_ = collections.Counter(p["since"] for p in ps)
        main = days_.most_common(1)[0][0] if ps else ""   # 가장 많은 매수일 = 위에 한 번, 다른 날 매수한 줄에만 날짜
        head = "".join(BUL.format(esc(x)) for x in same) + (BUL.format(f'{md(main)}에 {"모두" if len(days_) == 1 else f"{days_[main]}종목"} 매수') if ps else "")
        out = []
        for p in ps:
            rest = " ".join(x for x in say_of.get(p["t"], []) if x not in same)
            out.append((p["n"], p["ret"], " · ".join(x for x in ("" if p["since"] == main else f'{md(p["since"])} 매수', esc(rest)) if x)))
        return (f'<span style="display:block;margin:0 0 10px;">{head}</span>' if head else ""), sorted(out, key=lambda x: -x[1])

    def mix(w):
        e, f = w["now"]["equity"], fx(last)
        kr, us = w["now"]["kr"] / e * 100, w["now"]["us"] * f / e * 100
        return kr, us, 100 - kr - us

    def eq(i):
        return dict((d, v) for d, v in ws[i]["equity"])

    def price_line(m, c, marks, n=60):
        """종목 가격 선 + 매수한 날 점. marks = [(날짜, 색)]."""
        s = [(d, v) for d, v in PX.get(m + c, {}).get("px", []) if d <= last][-n:]
        if len(s) < 5:
            return ""
        ds = [d for d, _ in s]
        lb, seen = [], None
        for d in ds:
            lb.append(f"{int(d[5:7])}월" if d[5:7] != seen else "")
            seen = d[5:7]
        at = {}
        for d, cl in marks:
            k = next((j for j, x in enumerate(ds) if x >= d), None)
            if k is not None:
                at[k] = cl
        f = (lambda v: f"{v:,.0f}") if m == "kr" else (lambda v: f"{v:,.1f}")
        return dk.trend_card("", lb, [("종가", [v for _, v in s], dk.CHART_MAIN, "solid")], f, marks=tuple(sorted(at)), mark_tone=at)

    def grouped(bs, demo=False):
        """매수 줄을 종목 · 매수일로 묶는다 → [(종목, 상승률, 값 글자, 보조 줄)]. 같은 것(종목 · 날짜 · 상승률)은 한 번, 달라지는 것(매수 이유 · 투자자)은 아래에 이유마다."""
        seen = collections.Counter((b["i"], b["why"]) for b in buys if b["why"])   # 같은 투자자가 같은 글로 매수한 종목 수
        g = collections.OrderedDict()
        for b in bs:
            g.setdefault((b["m"], b["c"], b["day"]), []).append(b)
        out = []
        NOTE_L = f'<span style="display:block;margin-top:6px;padding-left:10px;font-size:13px;line-height:19px;color:{dk.NOTE};word-break:keep-all;">{{}}</span>'
        for k, v in enumerate(g.values()):
            why, rep_ = collections.OrderedDict(), []
            mem = DEMO.get(k, []) if demo else []
            for b in v:
                if seen[(b["i"], b["why"])] > 1:
                    rep_.append(b)   # 종목마다 값이 달라지지 않는 이유
                else:
                    why.setdefault(b["why"] or f"{how(b['i'])}의 조건에 맞아 매수했습니다.", []).append(who(b["i"]))
            if not why:   # 달라지는 이유가 하나도 없는 종목 = 되풀이되는 이유를 그대로 보임
                for b in rep_:
                    why.setdefault(b["why"], []).append(who(b["i"]))
                rep_ = []
            for nick, txt, opened in mem:   # 회원 = 이유를 보낸 매수만 이유 줄에
                if opened and txt:
                    why.setdefault(txt, []).append(nick)
            bare = [nick for nick, txt, opened in mem if opened and not txt]
            ppl = len({b["i"] for b in v}) + len(mem)
            sub = f'<span style="display:block;white-space:nowrap;">{md(v[0]["day"])}에 {ppl}명 매수</span>' + "".join(
                f'<span style="display:block;position:relative;margin-top:6px;padding-left:10px;font-size:15px;line-height:23px;color:#111;word-break:keep-all;">'
                f'<span aria-hidden="true" style="position:absolute;left:1px;top:9px;width:4px;height:4px;border-radius:2px;background:#111;"></span>{esc(t)}</span>'
                f'<span style="display:block;padding-left:10px;font-size:13px;line-height:19px;color:{dk.NOTE};">{" · ".join(ns_)}</span>' for t, ns_ in why.items()) + (
                NOTE_L.format("투자법이 정한 대로 여러 종목을 함께 매수 : " + ", ".join(dict.fromkeys(who(b["i"]) for b in rep_))) if rep_ else "") + (
                NOTE_L.format("매수 이유 없이 매수 : " + ", ".join(bare)) if bare else "")
            out.append((v[0]["n"], v[0]["rise"], col(v[0]["rise"], pct(v[0]["rise"])), sub))
        if demo and len(out) > 3:   # 회원만 매수했고 이유가 없는 종목 = 종목 · 상승률 · 날짜 · 사람 수 · 별명만
            n_, mem = DEMO_ONLY
            r_ = (out[1][1] + out[2][1]) / 2
            bare = [nick for nick, txt, opened in mem if opened]
            out.insert(2, (n_, r_, col(r_, pct(r_)), f'<span style="display:block;white-space:nowrap;">{md(bs[0]["day"])}에 {len(mem)}명 매수</span>'
                           + (NOTE_L.format("매수 이유 없이 매수 : " + ", ".join(bare)) if bare else "")))
        return out

    # ══ 순위 탭 ══
    t1, tN = rows[0]["id"], rows[-1]["id"]
    h1, g1 = pos_gain(ws[t1])
    T1 = T(f"1등 {who(t1)} 님이 보유한 종목 (매수한 뒤 상승률)")
    up1 = sum(1 for x in g1 if x[1] > 0)
    s1 = qcard("1등은 무엇을 매수했나?", f"{len(g1)}종목", [
        say(f"1등 {who(t1)} 님은 {len(g1)}종목을 보유하고 있어요. {up1}종목이 매수한 가격보다 상승했고, {len(g1) - up1}종목이 하락했어요.", "bars"),
        (lambda b: (b[0].replace(T1, T1 + h1, 1), "html"))(bars(f"1등 {who(t1)} 님이 보유한 종목 (매수한 뒤 상승률)", [(n, g, col(g, pct(g)), sub) for n, g, sub in g1], signed=True, unit="종목")),
        ("row", "투자법", how(t1), way[t1]["one"]),
        ("row", "수익률", col(ret[t1], pct(ret[t1])), f"{N}명 가운데 1등"),
    ], "up", "target", True)

    low = next(r["id"] for r in reversed(rows) if ws[r["id"]]["pos"])
    hl, gl = pos_gain(ws[low])
    gl = gl[::-1]
    TL = T(f"{rank[low]}등 {who(low)} 님이 보유한 종목 (매수한 뒤 상승률)")
    dnl = sum(1 for x in gl if x[1] < 0)
    s3 = qcard(f"{rank[low]}등은 무엇을 매수했나?", f"{len(gl)}종목", [
        say(f"{rank[low]}등 {who(low)} 님은 {len(gl)}종목을 보유하고 있어요. {dnl}종목이 매수한 가격보다 하락했고, {len(gl) - dnl}종목이 상승했어요.", "scope", True),
        (lambda b: (b[0].replace(TL, TL + hl, 1), "html"))(bars(f"{rank[low]}등 {who(low)} 님이 보유한 종목 (매수한 뒤 상승률)", [(n, g, col(g, pct(g)), sub) for n, g, sub in gl], signed=True, unit="종목")),
        ("row", "투자법", how(low), way[low]["one"]),
        ("row", "수익률", col(ret[low], pct(ret[low])), f"{N}명 가운데 {rank[low]}등"),
    ], "down", "trend_down")

    a, b = mix(ws[t1]), mix(ws[tN])
    fb = lambda i: min((x["day"] for x in buys if x["i"] == i), default=None)  # noqa: E731
    s2 = qcard("1등과 꼴찌는¶무엇이 달랐나?", f"현금 {a[2]:.0f}% · {b[2]:.0f}%", [
        say(f"1등 {who(t1)} 님은 자산의 <b>{100 - a[2]:.0f}%</b>를 주식으로 보유했고, {N}등 {who(tN)} 님은 <b>{100 - b[2]:.0f}%</b>를 보유했어요.", "point"),
        gbars("자산 구성 (단위 : %)", [("한국 주식", [a[0], b[0]]), ("미국 주식", [a[1], b[1]]), ("현금", [a[2], b[2]])], [(f"1등 {who(t1)}", dk.CHART_MAIN), (f"{N}등 {who(tN)}", dk.CHART_CMP)], fmt=lambda v: f"{v:.0f}%", signed=False),
        ("row", "보유 종목 수", f"1등 {len(ws[t1]['pos'])}개 · {N}등 {len(ws[tN]['pos'])}개", ""),
        ("row", "처음 매수한 날", f"1등 {md(fb(t1)) if fb(t1) else '없음'} · {N}등 {md(fb(tN)) if fb(tN) else '없음'}", ""),
        ("row", "가장 큰 종목의 비중", f"1등 {rows[0]['all']['top_w'] * 100:.0f}% · {N}등 {rows[-1]['all']['top_w'] * 100:.0f}%", ""),
    ], icon="scale")

    bk, bu = top["bench"]["all"]["KOSPI"], top["bench"]["all"]["US"]
    rk = lambda v: sum(1 for r in rows if r["all"]["ret"] > v) + 1  # noqa: E731
    s4 = qcard("지수만 보유했다면¶몇 등인가?", f"KOSPI {rk(bk)}등", [
        say(f"같은 기간 KOSPI는 {col(bk, pct(bk))}, S&P 500은 {col(bu, pct(bu))}였어요. KOSPI보다 앞선 투자자는 {N}명 가운데 <b>{rk(bk) - 1}명</b>이에요.", "bars"),
        (T("KOSPI와 견준 투자자 수") + R.pie_block([("KOSPI보다 앞선 투자자", rk(bk) - 1, dk.CHART_MAIN), ("KOSPI보다 뒤진 투자자", N - rk(bk) + 1, dk.CHART_CMP)], f"{rk(bk) - 1}명", "앞섬", unit="명"), "html"),
        ("row", "KOSPI만 보유했다면", f"{rk(bk)}등", f"{md(days[0])} ~ {md(last)} {pct(bk)}"),
        ("row", "S&P 500만 보유했다면", f"{rk(bu)}등", f"{md(days[0])} ~ {md(last)} {pct(bu)}"),
    ], icon="gauge")

    hi, lo = rows[:10], rows[-10:]
    av = lambda rs, k: sum(r["all"][k] for r in rs) / len(rs) * 100  # noqa: E731
    loans = [i for i, w in ws.items() if w["now"]["loan"]]
    s5 = qcard("상위권은 위험을 더 져서¶상승했나?", f"비중 {av(hi, 'top_w'):.0f}% · {av(lo, 'top_w'):.0f}%", [
        say(f"상위 10명은 가장 큰 종목 하나에 자산의 평균 <b>{av(hi, 'top_w'):.0f}%</b>를, 하위 10명은 <b>{av(lo, 'top_w'):.0f}%</b>를 실었어요.", "point"),
        gbars("상위 10명과 하위 10명 (단위 : %)", [("가장 큰 종목 비중", [av(hi, "top_w"), av(lo, "top_w")]), ("최대하락", [av(hi, "worst"), av(lo, "worst")])],
              [("상위 10명", dk.CHART_MAIN), ("하위 10명", dk.CHART_CMP)], fmt=lambda v: f"{v:.1f}%".replace("-", "−"), signed=False),
        ("row", "금액을 빌린 투자자", f"{len(loans)}명" if loans else "없음", "빌려서 매수한 투자자"),
    ], icon="pulse")

    E = {i: eq(i) for i in ws}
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
    lb = [md(d) if k % 5 == 0 or k == len(days) - 1 else "" for k, d in enumerate(days)]
    ser = [(who(r["id"]), [round((E[r["id"]].get(d, seed) / seed - 1) * 100, 1) for d in days], c, "solid") for r, c in zip(rows[:3], (dk.CHART_MAIN, dk.CHART_SERIES[1], dk.CHART_SERIES[2]))]
    ser.append(("KOSPI", [round((v / top["idx"]["KOSPI"][0] - 1) * 100, 1) for v in top["idx"]["KOSPI"]], dk.CHART_CMP, "dash"))
    up5 = lambda x: f'{who(x[1])} {dk.tri_span(x[0] > 0, 15)}{abs(x[0])}계단'  # noqa: E731
    s6 = qcard("1등은 며칠째 1등인가?", f"{streak}거래일째", [
        say(f"{who(t1)} 님이 <b>{streak}거래일째</b> 1등이에요. {md(days[0])}부터 1등이 {changes}번 바뀌었어요.", "finger"),
        (T("상위 3명의 수익률 흐름 (단위 : %)") + dk.trend_card("", lb, ser, lambda v: f"{v:+.1f}%", ends_only=True), "html"),
        ("row", "최근 5거래일 가장 많이 올라온 투자자", f'<span style="color:{dk.UP};">{up5(mv[0])}</span>', f"{DR[d5].get(mv[0][1])}등 → {DR[last].get(mv[0][1])}등 · {how(mv[0][1])}"),
        ("row", "최근 5거래일 가장 많이 내려간 투자자", f'<span style="color:{dk.DOWN};">{up5(mv[-1])}</span>', f"{DR[d5].get(mv[-1][1])}등 → {DR[last].get(mv[-1][1])}등 · {how(mv[-1][1])}"),
        ("row", "순위가 가장 많이 바뀐 날", md(days[flip]), f"{sum(1 for i in ws if DR[days[flip]].get(i) != DR[days[flip - 1]].get(i))}명의 자리가 바뀜"),
    ], icon="calendar")

    s7 = qcard("시작한 지 한 달인 순위에서¶무엇을 알 수 있나?", f"{len(days)}거래일", [
        say(f"가상 투자자 {N}명이 {len(days)}거래일 동안 매수 <b>{nb}번</b>, 매도 <b>{ns}번</b>을 했어요. 매도가 쌓일수록 투자법의 차이가 더 잘 보여요.", "clip"),
        ("row", "순위 기간", f"{md(days[0])} ~ {md(last)}", "모두 가상의 10억원으로 시작"),
        ("row", "체결 가격", "다음 거래일 종가", "조건이 맞은 날의 다음 거래일 종가에 매수 · 매도한 것으로 계산"),
        ("row", "수수료 · 세금", "실제와 같은 비율", "거래 수수료 · 증권거래세 · 환전 비용 · 양도세를 뺀 성적"),
        (f'<a href="../../comments/output/mock_methods-live.html" style="{MP.MS.WHITE_BTN}display:flex;margin:14px 0 4px;text-decoration:none;">투자법 30가지 규칙 보기</a>', "html"),
    ], icon="clock")

    s8 = qcard("내 매수는 전체 가운데¶어느 자리인가?", "준비 중", [
        empty("회원 순위가 열리면 나옵니다", "내 매수의 자리와 나와 비슷하게 거래한<br>가상 투자자를 찾아 드립니다", "mi_empty_report"),
    ], icon="person")

    # ══ 매수 탭 ══
    U = sorted(ups, key=lambda b: -b["rise"])
    D = sorted(dns, key=lambda b: b["rise"])
    b1 = qcard("매수한 뒤 가장 많이¶상승한 종목은?", U[0]["n"], [
        say(f"매수 {nb}번 가운데 <b>{len(U)}번</b>이 매수한 가격보다 상승했어요. 가장 많이 상승한 종목은 {who(U[0]['i'])} 님이 {md(U[0]['day'])}에 매수한 {esc(U[0]['n'])}예요.", "finger"),
        bars("매수한 뒤 상승률과 매수 이유", grouped(U, MEMBERS), signed=True, unit="종목", wide=(112, 62)),
    ], "up", "trend", True)

    x = U[0]
    s = [(d, v) for d, v in PX.get(x["m"] + x["c"], {}).get("px", []) if d <= last]
    lo60 = min(v for _, v in s[-60:]) if s else x["px"]
    aft = [(v, d) for d, v in s if d >= x["day"]]
    lo_after = min(aft) if aft else (x["px"], x["day"])
    held = any(p["t"] == x["c"] for p in ws[x["i"]]["pos"])
    b3 = qcard(f"{x['n']} 매수는¶어떻게 나왔나?", f"{md(x['day'])} 매수", [
        say(f"{md(x['day'])}에 <b>{len({b['i'] for b in buys if b['c'] == x['c'] and b['day'] == x['day']})}명</b>이 매수했어요. 매수 가격은 최근 60거래일 가장 낮은 가격보다 {col(1, pct(x['px'] / lo60 - 1))} 높았어요.", "scope"),
        (T(f"{x['n']} 가격과 매수한 날 (최근 60거래일)") + price_line(x["m"], x["c"], [(x["day"], dk.UP)]), "html"),
        ("row", "매수 가격", unit_px(x["m"], x["px"]), f"{who(x['i'])} · {how(x['i'])}"),
        ("row", "매수한 뒤 가장 낮았던 가격", col(lo_after[0] / x["px"] - 1, pct(lo_after[0] / x["px"] - 1)), f"{md(lo_after[1])} 종가 · 매수 가격 대비"),
        ("row", "지금", "보유 중" if held else "매도함", f"{md(last)} 종가 기준 {pct(x['rise'])}"),
        empty("매수한 날의 소식은 준비 중입니다", "소식 기록이 쌓이면 매수한 날<br>종목에 있던 일을 함께 보여 드립니다", "mi_empty_news"),
    ], icon="news")

    by = collections.defaultdict(list)
    for b in buys:
        by[(b["m"], b["c"])].append(b)
    multi = sorted(((k, v) for k, v in by.items() if len({b["i"] for b in v}) > 1), key=lambda kv: -len({b["i"] for b in kv[1]}))
    b6 = qcard("매수한 뒤 가장 많이¶하락한 종목은?", D[0]["n"] if D else "없음", [
        say(f"매수 {nb}번 가운데 <b>{len(D)}번</b>은 매수한 가격보다 하락했어요. 가장 많이 하락한 종목은 {who(D[0]['i'])} 님이 {md(D[0]['day'])}에 매수한 {esc(D[0]['n'])}예요.", "look", True),
        bars("매수한 뒤 하락률과 매수 이유", grouped(D), signed=True, unit="종목", wide=(112, 62)),
    ], "down", "trend_down")

    # ══ 투자법 탭 ══
    grp = collections.defaultdict(list)
    for r in rows:
        grp[way[r["id"]]["group"]].append(r)
    ga = {g: sum(r["all"]["ret"] for r in rs) / len(rs) for g, rs in grp.items()}
    gbest = max(ga, key=ga.get)
    m1 = qcard("어떤 투자법의 성적이¶좋은가?", GROUP[gbest], [
        say(f"투자법 30가지를 세 갈래로 묶으면 <b>{GROUP[gbest]}</b> 갈래의 평균 수익률이 {col(ga[gbest], pct(ga[gbest]))}로 가장 높아요.", "bars"),
        vbars("갈래마다 평균 수익률 (단위 : %)", [(GROUP[g], ga[g] * 100, None) for g in GROUP if g in ga] + [("KOSPI", bk * 100, dk.CHART_CMP), ("S&P 500", bu * 100, dk.CHART_CMP)]),
    ] + [("row", f"{GROUP[g]} {len(grp[g])}가지", f'{col(grp[g][0]["all"]["ret"], pct(grp[g][0]["all"]["ret"]))} ~ {col(grp[g][-1]["all"]["ret"], pct(grp[g][-1]["all"]["ret"]))}',
          f'가장 높음 {how(grp[g][0]["id"])} · 가장 낮음 {how(grp[g][-1]["id"])}') for g in GROUP if g in grp], icon="bars", opened=True)

    gu = lambda g, up: sum(1 for b in buys if way[b["i"]]["group"] == g and (b["rise"] > 0) == up)  # noqa: E731
    PU, PD = C.sign_bg(1), C.sign_bg(-1)
    m3 = qcard("매수한 뒤 상승한 매수는¶몇 번인가?", f"{nb}번 중 {len(U)}번", [
        say(f"매수 {nb}번 가운데 {len(U)}번이 상승했고 {len(D)}번이 하락했어요.", "clip"),
        (T("매수한 뒤 가격 (전체)") + R.pie_block([("상승한 매수", len(U), PU), ("하락한 매수", len(D), PD)], f"{round(len(U) / nb * 100)}%", "상승", unit="번"), "html"),
        gbars("갈래마다 상승한 매수 · 하락한 매수 (단위 : 번)", [(GROUP[g], [gu(g, True), gu(g, False)]) for g in GROUP], [("상승한 매수", PU), ("하락한 매수", PD)], fmt=lambda v: f"{v:.0f}", signed=False),
    ], icon="pie")

    ik = top["idx"]["KOSPI"]
    wk = min(range(1, len(days)), key=lambda k: ik[k] / ik[k - 1])
    dday, dprev = days[wk], days[wk - 1]
    dch = {i: E[i][dday] / E[i][dprev] - 1 for i in ws if E[i].get(dday) and E[i].get(dprev)}
    inv = [i for i in dch if any(b["i"] == i and b["day"] < dday for b in buys)]
    kfall = ik[wk] / ik[wk - 1] - 1
    least = sorted(inv, key=lambda i: -dch[i])
    gd = {g: [dch[i] for i in inv if way[i]["group"] == g] for g in GROUP}
    m4 = qcard("지수가 크게 하락한 날¶누가 덜 하락했나?", who(least[0]) if least else "—", [
        say(f"{md(dday)}에 KOSPI가 {col(kfall, pct(kfall))} 하락했어요. 주식을 보유하고 있던 {len(inv)}명 가운데 {sum(1 for i in inv if dch[i] > kfall)}명이 KOSPI보다 덜 하락했어요.", "scope", True),
        vbars(f"{md(dday)} 하루 자산 변화 (갈래 평균 · 단위 : %)", [(GROUP[g], sum(v) / len(v) * 100, None) for g, v in gd.items() if v] + [("KOSPI", kfall * 100, dk.CHART_CMP)], fmt=lambda v: f"{v:+.2f}%".replace("-", "−")),
        bars(f"{md(dday)} 하루 자산 변화 (덜 하락한 순서)", [(who(i), dch[i], col(dch[i], pct(dch[i], 2)), how(i)) for i in least], signed=True, unit="명"),
    ], icon="trend_down") if least else ""

    mk = lambda m: [b for b in buys if b["m"] == m]  # noqa: E731
    avr = lambda bs: sum(b["rise"] for b in bs) / len(bs) * 100 if bs else 0  # noqa: E731
    m5 = qcard("한국 주식과 미국 주식,¶어디에서 더 상승했나?", "한국" if avr(mk("kr")) > avr(mk("us")) else "미국", [
        say(f"한국 주식 매수 {len(mk('kr'))}번의 평균 상승률은 {col(avr(mk('kr')), f'{avr(mk(chr(107) + chr(114))):+.1f}%')}, 미국 주식 매수 {len(mk('us'))}번은 {col(avr(mk('us')), f'{avr(mk(chr(117) + chr(115))):+.1f}%')}예요.", "bars"),
        gbars("매수한 뒤 평균 상승률과 지수 (단위 : %)", [("한국", [avr(mk("kr")), bk * 100]), ("미국", [avr(mk("us")), bu * 100])], [("가상 투자자의 매수", dk.CHART_MAIN), ("지수 (KOSPI · S&P 500)", dk.CHART_CMP)]),
        ("row", "한국 주식 매수", f"{len(mk('kr'))}번", f"상승 {sum(1 for b in mk('kr') if b['rise'] > 0)}번 · 하락 {sum(1 for b in mk('kr') if b['rise'] <= 0)}번"),
        ("row", "미국 주식 매수", f"{len(mk('us'))}번", f"상승 {sum(1 for b in mk('us') if b['rise'] > 0)}번 · 하락 {sum(1 for b in mk('us') if b['rise'] <= 0)}번 · 가격은 달러 기준"),
    ], icon="dollar")

    cnt = {i: sum(1 for t in w["trades"] if t["kind"] in ("매수", "매도")) for i, w in ws.items()}
    cl = [("10번 이상", [i for i in ws if cnt[i] >= 10]), ("1 ~ 9번", [i for i in ws if 0 < cnt[i] < 10]), ("거래 없음", [i for i in ws if not cnt[i]])]
    am = lambda ids: sum(ret[i] for i in ids) / len(ids) * 100 if ids else 0  # noqa: E731
    cb = max(cl, key=lambda x: am(x[1]))
    m6 = qcard("자주 거래한 투자자와 적게 거래한¶투자자, 누가 앞섰나?", cb[0], [
        say(f"거래 횟수로 셋으로 나누면 <b>{cb[0]}</b> 묶음의 평균 수익률이 가장 높아요. 보유 기간은 매도가 쌓이면 함께 보여 드려요.", "clip"),
        vbars("거래 횟수마다 평균 수익률 (단위 : %)", [(n, am(ids), None) for n, ids in cl if ids]),
    ] + [("row", n, f"{len(ids)}명", f"평균 수익률 {am(ids):+.1f}%".replace("-", "−")) for n, ids in cl if ids] + [
    ], icon="volume")

    cost = {}
    for i, w in ws.items():
        cost[i] = sum((t.get("fee", 0) + t.get("tax", 0)) * (fx(t["day"]) if t["mkt"] == "us" else 1) for t in w["trades"])
    gross = sorted(ws, key=lambda i: -(ws[i]["now"]["equity"] + cost[i]))
    moved = [i for k, i in enumerate(gross) if rank[i] != k + 1]
    cs = sorted(ws, key=lambda i: -cost[i])
    m7 = qcard("수수료 · 세금을 빼기 전과¶뒤에 순위가 달라지나?", f"{len(moved)}명 달라짐" if moved else "그대로", [
        say(f"수수료 · 세금은 한 명 평균 자산의 <b>{sum(cost.values()) / N / seed * 100:.2f}%</b>예요. 수수료 · 세금을 빼기 전 순위와 견주면 {len(moved)}명의 자리가 달라요." if moved else
            f"수수료 · 세금은 한 명 평균 자산의 <b>{sum(cost.values()) / N / seed * 100:.2f}%</b>예요. 수수료 · 세금을 빼기 전에도 순위는 같아요.", "clip"),
        bars("자산에서 수수료 · 세금이 차지한 비율", [(who(i), cost[i], f"{cost[i] / seed * 100:.2f}%", f"{how(i)} · 거래 {cnt[i]}번") for i in cs if cost[i] > 0], unit="명"),
    ], icon="won")

    idle = [r["id"] for r in rows if not cnt[r["id"]]]
    m8 = qcard("한 번도 매수하지 않은¶투자법이 있나?", f"{len(idle)}가지" if idle else "없음", [
        say(f"{len(idle)}가지 투자법은 조건이 맞는 날을 기다리고 있어요. 현금을 그대로 들고 있어서 수익률은 0%예요." if idle else "30가지 투자법이 모두 한 번 이상 매수했어요.", "look", True),
    ] + [("row", how(i), "매수 0번", f"{who(i)} · {way[i]['one']}") for i in idle], icon="clock")

    # ══ 종목 탭 ══
    hold = collections.defaultdict(list)
    val = collections.Counter()
    sec = collections.Counter()
    for i, w in ws.items():
        for p in w["pos"]:
            hold[(p["m"], p["t"], p["n"])].append(i)
            val[p["m"]] += p["krw"]
            sec[PX.get(p["m"] + p["t"], {}).get("sec", "기타")] += p["krw"]
    H = sorted(hold.items(), key=lambda kv: (-len(kv[1]), kv[0][2]))
    t1c = qcard("가상 투자자가 가장 많이¶보유한 종목은?", H[0][0][2], [
        say(f"{N}명이 보유한 종목은 모두 <b>{len(H)}개</b>예요. {esc(H[0][0][2])}는 {len(H[0][1])}명이 보유했어요.", "finger"),
        bars("보유한 투자자 수", [(k[2], len(v), f"{len(v)}명", " · ".join(who(i) for i in sorted(v, key=lambda i: rank[i]))) for k, v in H], unit="종목", wide=(112, 40)),
    ], icon="building", opened=True)

    rec = [b for b in buys if b["day"] >= d5]
    rs_ = [s for s in sells if s["day"] >= d5]
    t2c = qcard("요즘 가장 많이 매수 · 매도한¶종목은?", f"매수 {len(rec)}번", [
        say(f"최근 5거래일({md(d5)} ~ {md(last)}) 매수는 <b>{len(rec)}번</b>, 매도는 <b>{len(rs_)}번</b>이에요.", "clip"),
    ] + [("row", f"{who(i)} · {how(i)}", f"{len(v)}종목", " · ".join(b["n"] for b in v)) for i, v in sorted(((i, [b for b in rec if b["i"] == i]) for i in {b["i"] for b in rec}), key=lambda kv: -len(kv[1]))] + ([("row", f"{md(s['day'])} 매도 {s['n']}", who(s["i"]), how(s["i"])) for s in rs_] or [empty("최근 5거래일 매도가 없습니다", "매도가 나오면 종목과 투자자를 보여 드립니다", "mi_empty_trade")]), icon="volume")

    mm = sorted(multi, key=lambda kv: (-len({how(b["i"]) for b in kv[1]}), -sum(1 for b in kv[1] if b["why"])))
    (_, _), wv = next((kv for kv in mm if sum(1 for b in kv[1] if b["why"]) > 1), mm[0])
    seen, wrows = set(), []
    for b in sorted(wv, key=lambda b: b["day"]):
        if b["i"] in seen:
            continue
        seen.add(b["i"])
        wrows.append(("row", f"{who(b['i'])} · {how(b['i'])}", f"{md(b['day'])} 매수", b["why"] or "이유 글 준비 중"))
    t3c = qcard("서로 다른 투자법이¶같은 종목을 매수한 이유는?", wv[0]["n"], [
        say(f"{esc(wv[0]['n'])}는 투자법 <b>{len(seen)}가지</b>가 서로 다른 조건으로 매수했어요.", "scope"),
    ] + wrows, icon="news")

    sold = {(s["m"], s["c"]): s for s in sells}
    both = [(s, [b for b in by.get(k, []) if b["i"] != s["i"]]) for k, s in sold.items()]
    both = [(s, bs) for s, bs in both if bs]
    t4c = qcard("한쪽은 매수하고 다른 쪽은¶매도한 종목이 있나?", f"{len(both)}종목" if both else "아직 없음",
                ([say(f"매도된 {ns}종목 가운데 {len(both)}종목은 다른 투자자가 매수했어요.", "scope")]
                 + [("row", s["n"], f"{md(s['day'])} 매도", f"매도 {who(s['i'])}({how(s['i'])}) · 매수 " + " · ".join(f"{who(b['i'])}({md(b['day'])})" for b in bs)) for s, bs in both]) if both else
                [empty("아직 없습니다", f"매도가 {ns}번뿐입니다. 매도가 쌓이면<br>매수와 매도가 갈린 종목을 보여 드립니다", "mi_empty_trade")], icon="scale")

    tops, lows = {r["id"] for r in hi}, {r["id"] for r in lo}
    only_t = [k[2] for k, v in H if set(v) <= tops]
    only_l = [k[2] for k, v in H if set(v) <= lows]
    t5c = qcard("상위권만 보유한 종목 ·¶하위권만 보유한 종목은?", f"{len(only_t)}개 · {len(only_l)}개", [
        say(f"상위 10명만 보유한 종목은 <b>{len(only_t)}개</b>, 하위 10명만 보유한 종목은 <b>{len(only_l)}개</b>예요.", "point"),
        ("row", "상위 10명만 보유", f"{len(only_t)}개", " · ".join(only_t) or "없음"),
        ("row", "하위 10명만 보유", f"{len(only_l)}개", " · ".join(only_l) or "없음"),
    ], icon="target")

    solo = sorted((v[0] for v in by.values() if len({b["i"] for b in v}) == 1), key=lambda b: -b["rise"])
    t6c = qcard("혼자만 매수한 종목 가운데¶가장 많이 상승한 종목은?", solo[0]["n"], [
        say(f"{N}명 가운데 한 명만 매수한 종목은 <b>{len(solo)}개</b>예요. 가장 많이 상승한 종목은 {who(solo[0]['i'])} 님이 매수한 {esc(solo[0]['n'])}예요.", "finger"),
        bars("한 명만 매수한 종목의 상승률", [(b["n"], b["rise"], col(b["rise"], pct(b["rise"])), bsub(b)) for b in solo], signed=True, unit="종목", wide=(112, 62)),
    ], icon="person")

    allv = sum(w["now"]["equity"] for w in ws.values())
    cash = allv - val["kr"] - val["us"]
    sv = sum(sec.values()) or 1
    t7c = qcard("한국 · 미국, 어느 업종에¶몰려 있나?", sec.most_common(1)[0][0], [
        say(f"{N}명의 자산을 모두 더하면 <b>{round(cash / allv * 100)}%</b>가 현금이에요. 주식 가운데는 {sec.most_common(1)[0][0]} 업종이 가장 커요.", "bars"),
        vbars("30명의 자산 구성 (단위 : %)", [("한국 주식", val["kr"] / allv * 100, dk.CHART_MAIN), ("미국 주식", val["us"] / allv * 100, dk.CHART_SERIES[1]), ("현금", cash / allv * 100, dk.CHART_CMP)], fmt=lambda v: f"{v:.0f}%", signed=False),
        bars("업종마다 비중 (보유한 주식 가운데)", [(n, v / sv, f"{v / sv * 100:.0f}%") for n, v in sec.most_common()], unit="업종"),
    ], icon="pie")

    t8c = qcard("내 보유 종목 · 관심 종목을¶누가 보유했나?", "준비 중", [empty("준비 중입니다", "보유 종목 · 관심 종목을 등록하면<br>같은 종목을 보유한 가상 투자자를 찾아 드립니다", "mi_empty_alert")], icon="person")
    t9c = qcard("다음에 매수 · 매도하려는¶종목은?", "준비 중", [empty("준비 중입니다", "가상 투자자의 매수 예정 · 매도 예정은<br>공개가 정해지면 보여 드립니다", "mi_empty_flow")], icon="calendar")

    # ══ 매도 · 위험 탭 ══
    S_ = sorted(sells, key=lambda s: s["after"])
    x1 = qcard("매도한 뒤 가격은¶어떻게 됐나?", f"매도 {ns}번", [
        say(f"아직 매도가 <b>{ns}번</b>뿐이에요. 매도한 뒤 하락했으면 잘 나온 매도, 상승했으면 아쉬운 매도예요.", "scope"),
        bars("매도한 뒤 가격 변화", [(s["n"], s["after"], col(s["after"], pct(s["after"])), f'<span style="display:block;white-space:nowrap;">{md(s["day"])}에 {who(s["i"])} 님이 매도, 손익률 {pct(s["gain"])}</span>' + (BUL.format(esc(s["why"])) if s["why"] else "")) for s in S_], signed=True, unit="번"),
        ("row", "가장 큰 손실을 낸 거래", min(sells, key=lambda s: s["gain"])["n"], f'손익률 {pct(min(s["gain"] for s in sells))} · {who(min(sells, key=lambda s: s["gain"])["i"])}'),
    ], icon="trend", opened=True) if sells else ""
    x2 = qcard("손실 한도에 걸려 매도한¶종목은 어떻게 됐나?", "준비 중", [empty("손실 한도로 매도한 기록을 모으는 중입니다", "매도가 쌓이면 매도한 뒤의 가격을<br>그래프로 보여 드립니다", "mi_empty_profit")], icon="trend_down")
    wins = [s for s in sells if s["gain"] > 0]
    x3 = qcard("이익을 실현한 매도는¶며칠 보유한 뒤였나?", f"{len(wins)}번" if wins else "아직 없음", [empty("이익을 실현한 매도가 아직 없습니다", f"매도 {ns}번이 모두 손실이었습니다. 이익을 실현한<br>매도가 나오면 보유 기간을 보여 드립니다", "mi_empty_profit")], icon="calendar")

    safe = sorted([r for r in rows if r["all"]["ret"] > 0], key=lambda r: -r["all"]["worst"])
    x5 = qcard("최대하락이 작으면서¶수익을 낸 투자자는?", who(safe[0]["id"]) if safe else "없음", [
        say(f"수익을 낸 투자자는 <b>{len(safe)}명</b>이에요. 수익을 낸 투자자 가운데 자산이 가장 덜 줄었던 투자자는 {who(safe[0]['id'])} 님이에요.", "point"),
        bars("수익을 낸 투자자의 최대하락 (작은 순서)", [(who(r["id"]), r["all"]["worst"], pct(r["all"]["worst"]), f'수익률 {pct(r["all"]["ret"])} · {how(r["id"])}') for r in safe], unit="명"),
    ], icon="gauge") if safe else ""

    cs_ = sorted(ws, key=lambda i: -mix(ws[i])[2])
    full = [i for i in cs_ if not ws[i]["pos"]]
    x6 = qcard("현금을 가장 많이 들고 있는¶투자자는?", f"{len(full)}명 100%" if full else who(cs_[0]), [
        say(f"현금 비중이 90%를 넘는 투자자는 <b>{sum(1 for i in ws if mix(ws[i])[2] > 90)}명</b>이에요. 조건이 맞는 날까지 매수하지 않는 투자법이에요.", "look", True),
        bars("현금 비중", ([(f"매수하지 않은 {len(full)}명", 100, "100%", " · ".join(who(i) for i in full))] if full else [])
             + [(who(i), mix(ws[i])[2], f"{mix(ws[i])[2]:.0f}%", how(i)) for i in cs_ if i not in full], unit="명"),
    ], icon="won")
    x7 = qcard("금액을 빌려 투자한¶투자자가 있나?", f"{len(loans)}명" if loans else "없음", [empty("금액을 빌린 투자자가 아직 없습니다", "빌려서 매수한 투자자가 나오면<br>성적과 함께 보여 드립니다", "mi_empty_tax")], icon="dollar")

    tabs = [("순위", s1 + s3 + s2 + s4 + s5 + s6 + s7 + s8), ("매수", b1 + b3 + b6), ("투자법", m1 + m3 + m4 + m5 + m6 + m7 + m8),
            ("종목", t1c + t2c + t3c + t4c + t5c + t6c + t7c + t8c + t9c), ("매도 · 위험", x1 + x2 + x3 + x5 + x6 + x7)]
    return R.PIE_MOTION + MORE_JS + '<span data-lead="1" hidden></span>' + MP.joined_css() + MP.subtabs("rw", tabs, top=4)


NAME_OPEN = "mock_invest-rank-analysis-open.html"   # 회원 거래 공개 설정 꼴(--open) — 모의투자 설정 카드 + 확인 창에 들어갈 줄
OPEN_SUB = "켜면 내 프로필 · 순위 · 모의투자 순위 분석에서 다른 회원이 내 성적표와 매수 · 매도한 종목을 봅니다."
WHY_SUB = "켜면 주문할 때 고른 이유가 내 거래와 함께 보입니다. 메모는 보내지 않습니다."
OPEN_LINES = [
    ("순위에 참가할까요? (고친 줄)", [
        "참가하는 동안 주문한 종목 · 수량 · 시각을 서버에 보관하고, 순위를 계산하는 데 씁니다.",
        "모의투자 순위 분석에는 종목마다 매수 · 매도한 사람 수로만 셉니다. 별명과 종목은 함께 보이지 않습니다.",
        "매수 · 매도 이유와 메모는 보내지 않습니다."]),
    ("성적표를 공개할까요? (새 확인 창)", [
        "내 프로필 · 순위 · 모의투자 순위 분석에서 다른 회원이 내 성적표와 매수 · 매도한 종목 · 날짜를 봅니다.",
        "매수 · 매도 이유는 `매수 · 매도 이유도 공개`를 켠 뒤에 주문한 것만 보입니다. 메모는 보내지 않습니다.",
        "끄면 바로 보이지 않습니다."]),
]


def open_page():
    card = MP.set_card([
        MP.set_sw("모의투자 켜기", "끄면 종목 페이지의 매수 · 매도 줄과 하단 메뉴의 모의투자 칸이 숨고, 지갑 · 기록은 남습니다.", True),
        MP.set_sw("내 수익 공개 (순위 참가)", MP.PUB_SUB, True),
        MP.set_sw("성적표 공개", OPEN_SUB, True),
        MP.set_sw("매수 · 매도 이유도 공개", WHY_SUB)])
    pops = "".join(T(t) + '<ul style="margin:0 0 16px;padding:0;list-style:none;font-size:16px;color:#333;word-break:keep-all;">'
                   + "".join(dk.dot_li(esc(x).replace("`", ""), margin="0 0 8px") for x in ls) + "</ul>" for t, ls in OPEN_LINES)
    return dk.section("모의투자", card) + pops


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pub", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", default=os.path.join(os.path.expanduser("~"), ".cache", "newfact-rank-why-px.json"))
    ap.add_argument("--members", action="store_true", help="회원이 섞였을 때의 꼴(보기 회원)을 따로 만든다")
    ap.add_argument("--open", action="store_true", help="회원 거래 공개 설정 꼴(스위치 · 확인 창 줄)을 만든다")
    a = ap.parse_args()
    global MEMBERS, NAME
    if a.members:
        MEMBERS, NAME = True, NAME_MEMBER
    if a.open:
        NAME = NAME_OPEN
    os.makedirs(os.path.dirname(a.cache), exist_ok=True)
    body = open_page() if a.open else build(a.pub, a.cache)
    MP.write(body, NAME, True, edit=True, title="모의투자 순위 분석", back=RANK_MOCK, here="invest", doc="모의투자 순위 분석")
    src = os.path.join(MP.OUT, NAME)
    if os.path.abspath(a.out) != os.path.abspath(MP.OUT):
        shutil.copy(src, os.path.join(a.out, NAME))
    print("[순위 분석] 목업", os.path.join(a.out, NAME))


if __name__ == "__main__":
    main()
