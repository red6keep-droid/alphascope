"""모의투자 `순위 분석` 화면 목업 — 순위를 본 독자가 궁금해하는 것을 가상 투자자 30명의 공개 거래 기록에서 센다.

    python experiments/my-stocks/mock_rank_why.py --pub <공개 폴더> --data <종목 재료 폴더> --out <목업 폴더>   # → mock_invest-rank-analysis.html

셈은 카드 자료 모듈(mock-invest/rank_why_data.py) 하나가 하고, 여기는 그 카드 목록을 목업 부품으로 그리기만 한다(발행 화면은 my-stocks/invest_rank_why.js 가 같은 목록을 그린다).
꼴 = MY 투자분석(mock_invest_report)과 같은 부품: 하위 탭 · 질문 카드(질문 · 답) · 캐릭터 말풍선 · 막대 · 선 · 원형. 자료가 아직 없는 질문은 빈 화면 공통 꼴(그림 · 안내)로 채운다.
"""
import argparse
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [HERE, EXP, os.path.join(EXP, "my-forecast"), os.path.join(EXP, "mock-invest"), os.path.join(EXP, "comments")]
import design_kit as dk  # noqa: E402
import rank_why_data as D  # noqa: E402  — 카드 자료(셈은 그 모듈 하나)
import mock_invest_report as R  # noqa: E402  — 말풍선 · 원형 그래프
import mock_my_page as MP  # noqa: E402  — 하위 탭 · 빈 화면 · 목업 쓰기

C = R.MF.cards
esc = R.esc
NAME = "mock_invest-rank-analysis.html"
RANK_MOCK = "mock_invest-rank-why.html"
NAME_MEMBER = "mock_invest-rank-analysis-member.html"   # 회원이 섞였을 때의 꼴(--members) — 회원 줄은 보기로 꾸민 것
MEMBERS = False
# 보기 회원(꾸민 것) — 서버 공개 파일(v1/invest/open.json)과 같은 꼴: rows = 성적표를 공개한 회원(이유 갈래 번호는 이유 공개도 켠 회원만) · cnt = 공개하지 않은 회원의 종목 · 날마다 사람 수 · hold = 보유한 사람 수
DEMO_OPEN = {"v": 1, "rows": [
    {"pid": "ex0", "nick": "느긋한고래", "pos": [{"mkt": "kr", "code": "207940", "avg": 1}, {"mkt": "kr", "code": "005930", "avg": 1}],
     "trades": [{"day": "2026-12-02", "mkt": "kr", "code": "207940", "kind": "매수", "px": 1, "why": 3}, {"day": "2026-12-16", "mkt": "kr", "code": "005930", "kind": "매수", "px": 0}]},
    {"pid": "ex1", "nick": "씩씩한개미", "pos": [{"mkt": "kr", "code": "207940", "avg": 1}],
     "trades": [{"day": "2026-12-02", "mkt": "kr", "code": "207940", "kind": "매수", "px": 1}, {"day": "2026-12-02", "mkt": "kr", "code": "267250", "kind": "매수", "px": 1}]}],
    "cnt": {"2026-12-02|kr|207940|b": 1, "2026-12-02|kr|267250|b": 2, "2026-12-16|kr|005930|b": 1}, "hold": {"kr|207940": 1, "kr|005930": 1}}
DEMO_RANK = {"rows": [{"pid": "ex9", "nick": "공개하지않은회원", "all": {"ret": 9}}]}   # 가상 투자자 1등보다 앞선 회원
MORE_JS = ("<style>[data-rw-next][data-open] .acc-chev{transform:rotate(180deg);}</style>"
           "<script>(function(){document.addEventListener('click',function(e){var b=e.target.closest('[data-rw-next]');if(!b)return;"
           "var p=b.parentElement,u=b.getAttribute('data-rw-next'),all=[].filter.call(p.children,function(c){return c.hasAttribute('data-rw-chunk');}),lab=b.querySelector('[data-rw-label]');"
           "if(b.hasAttribute('data-open')){all.forEach(function(c){c.hidden=true;});b.removeAttribute('data-open');lab.textContent=all[0].children.length+u+' 더 보기';"
           "var t=p.getBoundingClientRect().top;if(t<0)window.scrollBy(0,t-80);return;}"
           "var cs=all.filter(function(c){return c.hidden;});if(!cs.length)return;cs[0].hidden=false;"
           "if(cs.length<2){b.setAttribute('data-open','');lab.textContent='접기';return;}lab.textContent=cs[1].children.length+u+' 더 보기';});})();</script>")


# ── 그리기 — 카드 자료(mock-invest/rank_why_data.py)를 그대로 그린다. 셈은 여기서 하지 않는다 ──────────────
COLOR = {"main": dk.CHART_MAIN, "cmp": dk.CHART_CMP, "s1": dk.CHART_SERIES[1], "s2": dk.CHART_SERIES[2], "up": dk.UP, "down": dk.DOWN, "pu": C.sign_bg(1), "pd": C.sign_bg(-1)}
MINUS = lambda t: t.replace("-", "−")  # noqa: E731
FMT = {"spct1": lambda v: MINUS(f"{v:+.1f}%"), "spct2": lambda v: MINUS(f"{v:+.2f}%"), "pct0": lambda v: f"{v:.0f}%", "pct1": lambda v: MINUS(f"{v:.1f}%"),
       "n0": lambda v: f"{v:,.0f}", "n1": lambda v: f"{v:,.1f}"}
TONE = {"u": dk.UP, "d": dk.DOWN, "z": "#111", "tu": dk.UP, "td": dk.DOWN}


def marks(t):   # 공용과 다른 일: market_state.marks 는 시장 상태판 줄의 표시(굵게 · 증감)를 바꾸고, 여기는 카드 자료의 ⟦색|글⟧ 표시를 바꾼다
    """표시가 든 글 → HTML. ⟦u|글⟧ 상승 색 · ⟦d|글⟧ 하락 색 · ⟦z|글⟧ 검정 · ⟦tu|글⟧ ⟦td|글⟧ 삼각형 + 색."""
    return re.sub(r"⟦(tu|td|u|d|z)\|(.*?)⟧", lambda m: f'<span style="color:{TONE[m.group(1)]};">{dk.tri_span(m.group(1) == "tu", 15) if m.group(1)[0] == "t" else ""}{m.group(2)}</span>', t)


def T(t):
    t = re.sub(r"\(([^()]*)\)", lambda p: f'<span style="font-weight:400;font-size:{dk.AXIS_FS};">({p.group(1)})</span>', esc(t))
    return f"{dk.CHART_TITLE_M}{t}</span>"


def say(text, img="point", down=False):
    h = R.says(marks(text), img=img)
    if down:
        h = h.replace("c_up_say_", "c_down_say_").replace('alt="상승이"', 'alt="하락이"')
    return (h, "html")


def empty(title, text, img="mi_empty_report"):
    """자료가 아직 없는 질문 — 빈 화면 공통 꼴(제목 · 설명 · 그림)."""
    return (f'<div style="margin:0 {dk.CHART_CARD_X}px;background:#fff;border:1px solid {dk.EMPH_WHITE_BD};border-radius:8px;">{MP.empty_tab(title, text, MP.MI_IMG.format(img), under=True, pic=84)}</div>', "html")


def sub_html(lines):
    """보조 줄 [[종류, 글]] → HTML. t 작은 회색 한 줄 · b 글머리표 문장(공용 점 글머리표) · n 그 아래 이름 줄 · s 작은 회색 들여쓴 줄 · p 보통 보조 글."""
    note = f"padding-left:10px;font-size:13px;line-height:19px;color:{dk.NOTE};"
    one = {"t": lambda x: f'<span style="display:block;white-space:nowrap;">{esc(x)}</span>',
           "b": lambda x: '<ul style="margin:0;padding:0;list-style:none;font-size:15px;word-break:keep-all;">' + dk.dot_li(esc(x), lh=23, margin="6px 0 0") + "</ul>",
           "n": lambda x: f'<span style="display:block;{note}">{esc(x)}</span>',
           "s": lambda x: f'<span style="display:block;margin-top:6px;{note}word-break:keep-all;">{esc(x)}</span>'}
    one["m"] = lambda x, ps=(), pre="": one["b"](x) + one["n"](" · ".join(n for _, n in ps)) if x else one["s"](pre + ", ".join(n for _, n in ps))   # 회원 줄(발행 화면은 공개를 끈 회원을 뺀다)
    return "".join(one[l[0]](*l[1:]) for l in lines if l[0] != "p") + "<br>".join(esc(l[1]) for l in lines if l[0] == "p")


def more_btn(unit, label, theme="neutral"):
    """줄 막대 아래 더 보기 버튼 — 카드 색 버튼(theme). 발행 화면 틀(publish_invest_page.rw_kit)도 이것을 쓴다."""
    return (f'<span data-rw-next="{unit}" style="display:block;padding-top:{C.MORE_GAP_TOP}px;cursor:pointer;"><span data-qmore="1" style="{dk.emph_more_style(theme)}">'
            f'<span data-rw-label="1">{label}</span>{dk.ACC_CHEV}</span></span>')


def bar_one(name, frac, color, value, widths, sub="", first=False):
    """줄 막대 한 줄(구분선 줄 꼴 · 값 글자 15)."""
    return C.flat_rows([dk.bar_row(name, frac, color, value, widths, sub=sub, first=first, val_px=C.FLAT_FS)], C.line_col("neutral"))[0]


def bars(title, rows, o):
    """줄 막대 — 줄 = [이름, 크기 값, 값 글자, 보조 줄]. signed = 값 부호 색 막대(상승 연빨강 · 하락 연파랑). 전부 싣고 first 개만 펼침."""
    top = max(abs(v) for _, v, *_ in rows) or 1
    w = tuple(o["wide"]) if o.get("wide") else dk.bar_widths([esc(n) for n, *_ in rows], [marks(t) for _, _, t, *_ in rows])
    first, step, unit = o["first"], o["step"], o["unit"]
    hs = [bar_one(esc(nm), abs(v) / top, (C.sign_bg(v) if o["signed"] else dk.CHART_MAIN), marks(vt), w, sub_html(sub), k == 0) for k, (nm, v, vt, sub) in enumerate(rows)]
    head = T(title) + (f'<span style="display:block;margin:0 0 10px;">{sub_html(o["head"])}</span>' if o.get("head") else "")
    if len(hs) <= first:
        return (head + '<span style="display:block;">' + "".join(hs) + "</span>", "html")
    ch = [hs[:first]] + [hs[i:i + step] for i in range(first, len(hs), step)]
    return (head + '<span style="display:block;">' + "".join(ch[0]) + "".join(f'<div data-rw-chunk="1" hidden>{"".join(c)}</div>' for c in ch[1:])
            + more_btn(unit, f"{len(ch[1])}{unit} 더 보기") + "</span>", "html")


def part(p):
    """조각 하나 → 질문 카드 줄."""
    k = p[0]
    fg = lambda signed, n=1: [C.sign_fg if signed else (lambda v: "#111")] * n  # noqa: E731
    if k == "say":
        return say(p[1], p[2], p[3])
    if k == "bars":
        return bars(p[1], p[2], p[3])
    if k == "vbars":
        cols = iter([COLOR.get(c) for *_, c in p[2]])
        return (C.chart_card(p[1], [(nm, [v]) for nm, v, _ in p[2]], [lambda v: next(cols) or C.sign_bg(v)], fg(p[4]), [], fmt=FMT[p[3]]), "html")
    if k == "gbars":
        return (C.chart_card(p[1], [(n, vs) for n, vs in p[2]], [(lambda c: lambda v: c)(COLOR[c]) for _, c in p[3]], fg(p[5], len(p[3])), [(n, COLOR[c]) for n, c in p[3]], fmt=FMT[p[4]]), "html")
    if k == "pie":
        return (T(p[1]) + R.pie_block([(n, v, COLOR[c]) for n, v, c in p[2]], p[3], p[4], unit=p[5]), "html")
    if k == "line":
        ser, o = [(n, vs, COLOR[c], d) for n, vs, c, d in p[3]], p[5]
        at = {int(i): COLOR[c] for i, c in o.get("marks", {}).items()}
        return (T(p[1]) + (dk.trend_card("", p[2], ser, FMT[p[4]], ends_only=True) if o.get("ends") else dk.trend_card("", p[2], ser, FMT[p[4]], marks=tuple(sorted(at)), mark_tone=at)), "html")
    if k == "row":
        return ("row", p[1], marks(p[2]), p[3])
    if k == "empty":
        return empty(p[1], p[2], p[3])
    if k == "link":
        return (f'<a href="{LINKS[p[2]]}" style="{MP.MS.WHITE_BTN}display:flex;margin:14px 0 4px;text-decoration:none;">{esc(p[1])}</a>', "html")
    raise ValueError(k)


LINKS = {"methods": "../../comments/output/mock_methods-live.html"}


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


def build(pub, data):
    """카드 자료 → 목업 본문."""
    with open(os.path.join(HERE, "why_names.json"), encoding="utf-8") as f:
        demo = {"open": DEMO_OPEN, "rank": DEMO_RANK, "whys": json.load(f)} if MEMBERS else None
    d = D.build(pub, data, os.path.join(EXP, "comments", "methods.json"), demo)
    tabs = [(t["name"], "".join(qcard(c["q"], c["a"], [part(p) for p in c["parts"]], c["tone"], c["icon"], c["open"]) for c in t["cards"])) for t in d["tabs"]]
    return R.PIE_MOTION + MORE_JS + '<span data-lead="1" hidden></span>' + MP.joined_css() + MP.subtabs("rw", tabs, top=4)


NAME_OPEN = "mock_invest-rank-analysis-open.html"   # 회원 거래 공개 설정 꼴(--open) — 모의투자 설정 카드 + 확인 창에 들어갈 줄
def open_lines():
    """확인 창에 들어갈 줄 — 문구 원본은 발행 코드(publish_invest_page)에 하나."""
    import publish_invest_page as PI
    ls = PI.pub_kit(True)["pubLines"]
    return PI, [("순위에 참가할까요? (고친 줄)", [ls["send"], ls["count"], ls["why"]]), ("성적표를 공개할까요? (새 확인 창)", PI.OPEN_LINES)]


def open_page():
    PI, lines = open_lines()
    card = MP.set_card([
        MP.set_sw("모의투자 켜기", "끄면 종목 페이지의 매수 · 매도 줄과 하단 메뉴의 모의투자 칸이 숨고, 지갑 · 기록은 남습니다.", True),
        MP.set_sw("내 수익 공개 (순위 참가)", MP.PUB_SUB, True),
        MP.set_sw("성적표 공개", PI.OPEN_SUB, True),
        MP.set_sw("매수 · 매도 이유도 공개", PI.WHY_SUB)])
    pops = "".join(T(t) + '<ul style="margin:0 0 16px;padding:0;list-style:none;font-size:16px;color:#333;word-break:keep-all;">'
                   + "".join(dk.dot_li(esc(x), margin="0 0 8px") for x in ls) + "</ul>" for t, ls in lines)
    return dk.section("모의투자", card) + pops


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pub", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--data", required=True, help="종목 재료 폴더(<DIR>/kr · <DIR>/us — 공개 브랜치 quick-kr · quick-us 를 푼 것)")
    ap.add_argument("--members", action="store_true", help="회원이 섞였을 때의 꼴(보기 회원)을 따로 만든다")
    ap.add_argument("--open", action="store_true", help="회원 거래 공개 설정 꼴(스위치 · 확인 창 줄)을 만든다")
    a = ap.parse_args()
    global MEMBERS, NAME
    if a.members:
        MEMBERS, NAME = True, NAME_MEMBER
    if a.open:
        NAME = NAME_OPEN
    body = open_page() if a.open else build(a.pub, a.data)
    MP.write(body, NAME, True, edit=True, title="모의투자 순위 분석", back=RANK_MOCK, here="invest", doc="모의투자 순위 분석")
    src = os.path.join(MP.OUT, NAME)
    if os.path.abspath(a.out) != os.path.abspath(MP.OUT):
        shutil.copy(src, os.path.join(a.out, NAME))
    print("[순위 분석] 목업", os.path.join(a.out, NAME))


if __name__ == "__main__":
    main()
