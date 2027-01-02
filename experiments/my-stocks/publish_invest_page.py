"""모의투자 순위 고정 페이지 /p/invest.html 하나 만들기 · 고치기 (주소 끝 ?n=char-01 = 그 가상 투자자 한 명 · ?v=me = 이 브라우저의 독자 모의투자).

    python experiments/my-stocks/publish_invest_page.py --mock PUB   # 로컬 목업 output/mock_invest-live.html (PUB = bots_public.py 가 만든 폴더)
    python experiments/my-stocks/publish_invest_page.py --texts      # 투자법 · 투자자 소개 글을 고친 뒤 — 조각(mock-invest/texts/) 다시 만들기
    python experiments/my-stocks/publish_invest_page.py --dry        # 본문만 만들어 보기 (output/invest_page.html)
    python experiments/my-stocks/publish_invest_page.py              # Blogger 에 올리기 (처음 한 번 + 스크립트 · 디자인 · 인물 · 투자법 글을 고칠 때만)

본문 = page_kit.js(공용 조각) + candle_chart.js + invest_rank_why.js(순위 분석 ?v=why — 카드 자료를 그리기만) + hold_kit.js(보유 종목 화면 한 벌, MY 와 같은 것) + invest_me.js(독자 모의투자의 저장 · 정산 · 주문) + mock-invest/settle.js(정산 엔진) + invest_open.js + 인물 이름 · 얼굴 · 디자인 값(window.NF_INV_K). 성적 · 투자자 소개 · 투자법 글은 본문에 없다 — 브라우저가 공개 브랜치 quick-bots 에서 읽는다.
"""
import argparse
import base64
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [HERE, EXP, os.path.join(EXP, "stock-radar"), os.path.join(EXP, "comments"), os.path.join(EXP, "mock-invest")]
import design_kit as dk  # noqa: E402
import share_img as SI  # noqa: E402  # 카카오톡 · 주소 붙여넣기 그림 = 첫 화면 맨 위 그림(share_cards.PAGES)
import fav_kit as FK  # noqa: E402  — 관심 투자자(제목 줄의 별)
import hold_run  # noqa: E402  — 보유 종목 지갑의 투자법
import market_calendar as MC  # noqa: E402
import mock_methods as WAY  # noqa: E402  — 투자법 소개 글
import publish_my_page as MYP  # noqa: E402  — MY 와 같은 디자인 조각 · 실제 스크립트 목업 쓰기

MP, MS, MI = MYP.MY, MYP.MS, MYP.MI

KEY, TITLE = "invest", "모의투자 순위"   # 주소 /p/invest.html
OUT = os.path.join(HERE, "output")
BODY = os.path.join(OUT, "invest_page.html")
WAYS = "/p/methods.html"   # 시장의 투자법들(comments/publish_methods_page.py)
MOCK, MOCK_PUB = "mock_invest-live.html", "invest-pub"
MOCK_MY = MYP.MOCK   # 목업에서 `관심 투자자 보기` 가 가는 MY 목업
MOCK_TWO, TWO = "mock_invest-live-two.html", {"char-19": [["한국 종목", "char-25"], ["미국 종목", "char-19"]]}   # 목업에만 있는 예시 — 지금은 두 시장의 투자법이 다른 사람이 없다
# 목업에만 — 시작 직후 두 상태(주문 전 · 주문하고 체결 전)로 바로 열리는 화면. 주문 = [매수 · 환전, 시장, 종목, 수량, 묶어 둔 금액]
MOCK_EMPTY = [("mock_invest-live-empty.html", []), ("mock_invest-live-wait.html", [["buy", "us", "NVDA", 100, 21000], ["buy", "kr", "005930", 300, 35000000]]),
              ("mock_invest-live-held.html", [["buy", "us", "NVDA", 473, 90000, "2026-12-22"], ["buy", "kr", "005930", 386, 90000000]])]   # 여섯째 칸 = 주문한 날(지난 날 → 체결된 상태)
IMG = MYP.IMG + "board/"
# 빈 탭 = (그림 mi_empty_이름, 제목, 회색 설명) — 버튼 없음, 내 모의투자 · 가상 투자자 화면이 같은 글 (12-29 확정).
NONE = [("trade", "아직 주문한 기록이 없습니다", "주문하면 매수 · 매도 · 미체결로 나뉘어 쌓입니다"), ("profit", "아직 손익 기록이 없습니다", "종목을 매도하거나 배당을 받으면 쌓입니다"),
        ("report", "아직 투자 분석이 없습니다", "거래가 쌓이면 여기에 정리됩니다")]
# 거래 이유 줄 숫자의 단위 — 기록의 값 이름 끝 글자로 찾는다
# 가상의 인물 · 가상의 금액이라는 안내 — 순위 = 목록 아래 한 줄, 자산 = `종가 기준` 툴팁 첫 줄(모의투자 · 보유종목). 이 페이지에 꼭 있어야 하는 말(모의투자 기획 법 검토)
# 가상 투자자의 모의투자 지갑 자산 카드 이름 뒤 그림 = 과녁(그림 자산 대장 소품 p_target) · 좁은 화면(374 이하)에서는 숨김 — 금액이 아랫줄로 내려가지 않게(.inv-ic, 아래 style)
INV_ICON = '<img src="https://img.newfact.app/study/p_target.webp" alt="" class="inv-ic" width="24" height="24" style="width:24px;height:24px;vertical-align:-4px;margin-left:3px;">'
WHO_SAY = [MP.WHO_TIP, "· Newfact 가상 투자자 : 가상의 인물입니다. 인물의 형편에 맞춘 가상의 금액으로 매매하며, 실제 계좌나 거래가 아닙니다."]
RANK_SAY = f'<div style="padding:6px {dk.ALIGN_PX}px 4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">가상의 인물이 가상의 금액으로 매매한 성적입니다.</div>'
BASIS_TIP = ("· 상승추세 : 종가가 200일 평균선보다 위에 있습니다.\n· 하락추세 : 종가가 200일 평균선보다 아래에 있습니다.\n· 수익률 : 평균 매수가 대비입니다. 수수료 · 세금은 `손익`에 따로 적습니다.\n"
             "· 미국 종목 : 금액은 환율로 원화로 바꾸고, 수익률은 달러 그대로 계산합니다.")
PAID_TIP = ("· 매매 수수료 : 매수 · 매도 금액의 한국 0.015% · 미국 0.25%\n· 환전 비용 : 바꾼 금액의 1%\n· 증권거래세 : 한국 주식 매도 금액의 0.20%\n"
            "· 미국 주식 양도세 : 한 해 동안 매도로 난 이익 · 손실을 원화로 더해 250만원을 뺀 뒤 22%(양도소득세 20% + 지방소득세 2%), 다음 해에 냅니다.")
DIV_TIP = "· 받은 배당 : 고른 기간에 받은 배당입니다. 한국 주식은 세금 15.4%, 미국 주식은 15%를 떼고 받습니다."
# 투자분석 탭 = MY 투자분석의 글을 모의투자 말로 — MY 는 `적은 날`부터, 모의투자는 매수한 날부터 센다. 차례대로 바꾼다
REP_WORDS = [["추가 매수를 3번 이상 적으면", "매수를 3번 이상 하면"], ["매도를 3번 이상 적으면", "매도를 3번 이상 하면"],
             ["추가 매수 · 매도를 적으면", "매수 · 매도를 하면"], ["추가 매수를 적으면", "매수를 하면"], ["매도를 적으면", "매도를 하면"], ["적은 다음 거래일부터", "매수한 다음 거래일부터"],
             ["처음 적은 종목은 적은 날 종가부터, 추가 매수는 매수 가격부터 셉니다.", "매수 가격부터 셉니다."], ["보유 기간은 이 페이지에 적은 날부터", "보유 기간은 처음 매수한 날부터"], [" 이 페이지에 적기 전의 날도 들어갑니다.", ""],
             ["적은 날 환율 평균", "매수한 날 환율 평균"], ["적은 매수 · 매도를", "매수 · 매도를"], ["적은 뒤 지수가", "첫 매수 뒤 지수가"], ["적은 뒤 ", "매수한 뒤 "]]
REP_WORDS_WHO = [["오늘 ", "지금 "], ["내 평균 매수가", "평균 매수가"], ["내 종목", "보유 종목"]]
TEXTS = os.path.join(EXP, "mock-invest", "texts")   # 투자법 · 투자자 소개 글 조각(how/ · intro/) — 정산 뒤 공개 파일(bots_public.py)이 함께 싣는다
TEXT_CSS = re.sub(r"\.pc-text h2", ".pc-text [data-h2]", "".join(re.findall(r"^\.pc-(?:wrap|text|head|av|name|scene)[^\n]*\n", WAY.MP.CSS, re.M)) + WAY.CSS.replace("<style>", "").replace("</style>", "").replace(".pc-one ", "[data-inv-how] ") + WAY.MCH.CSS)

POP_CSS = "".join(l for l in re.findall(r"[^\n]*\n", MP.mc.CSS) if re.search(r"cv-toast|cv-tdlg|cv-tbtns|cv-tno|cv-tyes|@keyframes t", l)).replace("<style>", "")   # 알림창 = 댓글 화면과 같은 CSS
SHEET_CSS = "[data-iv-sheet] .mi-calc .mi-row>span:last-child{flex:none;white-space:nowrap;}[data-iv-sheet] .mi-chips a,[data-iv-sheet] .mi-seg a{user-select:none;}"


def text_files(dst):
    """탭 안에 넣는 글 조각 — how/<투자법>.html = 투자법 소개(시장의 투자법들), intro/<사람>.html = 자기소개 페이지 글. h2 는 테마가 탭으로 옮기지 않게 다른 태그로.
    뺀 것: 투자법의 이 사람 자신을 소개하는 카드, 자기소개의 `모의투자` 자리(옆 탭에 있다)."""
    doc, people, urls = WAY.load("methods.json"), {p["id"]: p for p in WAY.load("personas.json")["people"]}, WAY.study_urls()
    bad = WAY.check_pairs(doc, list(people.values()))
    if bad:
        sys.exit("[모의투자] 투자법 글: " + " / ".join(bad))
    for d in ("how", "intro"):
        shutil.rmtree(os.path.join(dst, d), ignore_errors=True)
        os.makedirs(os.path.join(dst, d))
    way = {m["id"]: m["name"] for m in doc["methods"]}
    with open(os.path.join(dst, "people.json"), "w", encoding="utf-8") as f:   # 홈 카드(home.json) 줄의 이름 n · 얼굴 a · 투자법 m
        json.dump({i: {"n": p["name"], "a": p["avatar"], "m": way[i]} for i, p in people.items()}, f, ensure_ascii=False, indent=0)

    def save(name, h, cut):
        h, n = re.subn(cut, "", h, flags=re.S)
        h = re.sub(r"^<section[^>]*>|</section>$", "", h.replace(WAY.RC.TABLE_JS, ""))   # 표 넘겨 보기 장치는 페이지에 한 번(body)
        h = h.replace("<h2 ", '<div role="heading" aria-level="2" data-h2 ').replace("</h2>", "</div>").replace("<img ", '<img loading="lazy" ')
        h = h.replace('src="methods/', f'src="{IMG}methods/').replace('src="personas/', f'src="{IMG}personas/').replace('src="avatars/', f'src="{IMG}avatars/')
        left = re.findall(r'(?:src|href)="(?!https://)[^"]{0,60}', h) + re.findall(r"<h[1-6]|<script|data:image|목업|pc-pick", h)
        if n != 1 or left:
            sys.exit(f"[모의투자] 글 조각 {name}: 뺀 자리 {n} · 남은 것 {left[:3]}")
        with open(os.path.join(dst, name + ".html"), "w", encoding="utf-8") as f:
            f.write(h)
    was, WAY.RC.IMG_BASE, seen = WAY.RC.IMG_BASE, MYP.IMG + "study/", {}
    for m in doc["methods"]:
        c = WAY.body_char(m)
        h = WAY.one(m, people[m["id"]], doc, urls, seen.get(c, 0))
        if h.count('<div class="pc-scene">') != 1:
            sys.exit(f"[모의투자] 투자법 맨 위 그림 없음: {m['id']}")
        seen[c] = seen.get(c, 0) + 1
        save("how/" + m["id"], h, r'<div class="pm-h">(?:(?!<div class="pm-h">).)*?이 투자법을 쓰는 Newfact 가상 투자자</span></div><a class="pm-who".*?</a>')
    for p in people.values():
        save("intro/" + p["id"], WAY.MP.one_intro(p), r'<div class="pc-h">모의투자 성적</div><div class="pc-slot">.*?</div>')
    WAY.RC.IMG_BASE = was


def kit(mock, two=None):
    """화면 스크립트에 넘기는 값. two = 목업에서만: {사람 id: [(탭 이름, 투자법 id), …]} — 한국 · 미국 투자법이 다른 사람의 예시."""
    J = lambda f: json.load(open(os.path.join(EXP, "comments", f), encoding="utf-8"))  # noqa: E731
    doc = J("methods.json")
    way = {m["id"]: m for m in doc["methods"]}
    hold = hold_run.froms()
    who = {p["id"]: {"n": p["name"], "a": p["avatar"], "m": way[p["id"]]["name"], "how": (two or {}).get(p["id"]) or [["", p["id"]]], "hold": [["", hold[p["id"]]]]} for p in J("personas.json")["people"]}
    small = f"font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};"
    pane = lambda i: f'<div data-inv="{i}"></div>'  # noqa: E731
    # data-lead = 테마 탭이 첫 탭으로 옮기는 머리의 시작(my_page.js 와 같음) — 없으면 성적 파일이 탭보다 먼저 올 때 카드가 탭 줄 위로 간다
    shell = ('<span data-lead="1" hidden></span><span data-title-back="%BACK%" data-title-back-label="순위" data-head-title="%NAME%" hidden></span>'
             + "".join(dk.section(n, pane(i), tab=n, one_line=True) for i, n in ((0, "자산"), (1, "거래"), (2, "손익"), ("r", "투자분석"), (3, "투자자"), (4, "투자법"))))
    my, _ = MYP.kit(mock)
    k = {**{x: my[x] for x in ("card", "dcard", "efold", "wcol", "tip", "foldCard", "fold", "fee", "tax", "feeTip", "mainInk", "blank", "pill", "plus", "box", "bell", "popFix", "sched")}, "icon": {"cal": my["icon"]["cal"], "inv": INV_ICON},   # hold_kit.js 가 쓰는 것 = MY 와 같은 값
         **{x: my[x] for x in ("cmp", "barUp", "barDn", "series", "chartTitle", "say", "sayImg", "q", "qi", "mkBtn", "mkOn", "mkOff")}, "repWords": REP_WORDS, "repWordsWho": REP_WORDS_WHO,   # my_report.js(투자분석, MY 와 같은 것)가 쓰는 것
         "whoSay": WHO_SAY, "rankSay": RANK_SAY, "basisTip": BASIS_TIP, "paidTip": PAID_TIP, "divTip": DIV_TIP, 
         "who": who, "here": MOCK if mock else f"/p/{KEY}.html", "local": MOCK_PUB + "/" if mock else "",
         "face": MP.CM + "avatars/" if mock else IMG + "avatars/", "crown": MP.CROWN_BIG, "logo": dk.LOGO_BASE, "logoVer": dk.LOGO_VER,
         "up": dk.UP, "down": dk.DOWN, "note": dk.NOTE, "minus": "−", "small": small,
         "multi": dk.MULTI, "row": dk.MULTI_ROW, "sep": dk.MULTI_SEP, "h": dk.CHART_TITLE, "max": MP.RANK_MAX, "go": dk.BTN_GO, "rankWhy": (MOCK if mock else f"/p/{KEY}.html") + "?v=why",   # rankWhy = 순위 분석 화면(같은 페이지의 ?v=why)
         "main": dk.CHART_MAIN, "badge": dk.BADGE_COLORS, "rw": rw_kit(mock, MOCK if mock else f"/p/{KEY}.html"),
         "shell": shell,
         "ways": f'<a href="{"../../comments/output/mock_methods-live.html" if mock else WAYS}" style="{MS.WHITE_BTN}display:flex;margin:28px 0 8px;text-decoration:none;">{WAY.TITLE} 모두 보기</a>',   # 투자법 탭 끝 → 투자법 30편 목록
         "none": {n: MP.empty_tab(t, s, MP.MI_IMG.format("mi_empty_" + n)) for n, t, s in NONE}}
    k["none"]["repWait"] = MP.empty_tab("아직 투자 분석이 없습니다", "매수 3번 · 매도 3번이 쌓이면 한꺼번에 열립니다<br>지금 매수 %B%번 · 매도 %S%번", MP.MI_IMG.format("mi_empty_report"))   # 3 = invest_open.js REP_MIN
    if not mock:
        k["none"] = {n: h.replace("../../mock-invest/output/img/", MYP.IMG + "my/") for n, h in k["none"].items()}
    return k


def rw_kit(mock, here):
    """순위 분석(?v=why · invest_rank_why.js)이 쓰는 틀 — 목업(mock_rank_why.py)이 그리는 HTML 에서 뽑는다(목업과 발행 화면이 같은 HTML)."""
    import mock_rank_why as RW
    row = RW.bar_one("%N%", 0.5, "%C%", "%V%", (111, 222), sub="@@S@@")
    m = re.search(r'<span style="display:block;color:[^"]*">(?:<span [^>]*>)?@@S@@(?:</span>)?</span>', row)
    assert m, "줄 막대 보조 줄 틀이 어긋남"
    row = row.replace(m.group(0), "%SUB%").replace("111px", "%LN%px").replace("222px", "%LV%px")
    row, n = re.subn(r"width:50(?:\.0+)?%", "width:%W%%", row)
    assert n == 1 and all(row.count(x) == 1 for x in ("%N%", "%C%", "%V%", "%LN%", "%LV%", "%SUB%")), "줄 막대 틀이 어긋남"
    fix = (lambda h: h) if mock else (lambda h: h.replace("../../mock-invest/output/img/", MYP.IMG + "my/"))
    icons = ("target", "trend_down", "scale", "gauge", "pulse", "calendar", "clock", "person", "trend", "news", "bars", "pie", "dollar", "volume", "won", "building")
    return {"barRow": row, "barSub": m.group(0).replace("@@S@@", "%S%"), "sub": {k: RW.sub_html([[k, "%T%"]]) for k in "tbns"},
            "more": {n: RW.more_btn("%U%", "%N%", t) for n, t in (("up", "positive"), ("down", "negative"), ("flat", "neutral"))},
            "empty": fix(RW.empty("%T%", "%S%", "%I%")[0]), "tri": [dk.tri_span(False, 15), dk.tri_span(True, 15)], "icons": {n: dk.ICON_GLYPHS[n] for n in icons},
            "links": {"methods": "../../comments/output/mock_methods-live.html" if mock else WAYS}, "linkBtn": f"{MS.WHITE_BTN}display:flex;margin:14px 0 4px;text-decoration:none;",
            "head": ('<style>[data-rw-next][data-open] .acc-chev{transform:rotate(180deg);}</style><span data-lead="1" hidden></span>'
                     f'<span data-title-back="{here}" data-title-back-label="순위" data-head-title="모의투자 순위 분석" hidden></span>')}


# 성적표 공개 · 이유 공개 문구(2027-01-02) — 설정 스위치 설명 · 성적표 공개를 켤 때 확인 창 줄
OPEN_SUB = "켜면 내 프로필 · 순위 · 모의투자 순위 분석에서 다른 회원이 내 성적표와 매수 · 매도한 종목을 봅니다."
WHY_SUB = "켜면 주문할 때 고른 이유가 내 거래와 함께 보입니다. 메모는 보내지 않습니다."
OPEN_LINES = ["내 프로필 · 순위 · 모의투자 순위 분석에서 다른 회원이 내 성적표와 매수 · 매도한 종목 · 날짜를 봅니다.",
              "매수 · 매도 이유는 ‘매수 · 매도 이유도 공개’를 켠 뒤에 주문한 것만 보입니다. 메모는 보내지 않습니다.",
              "끄면 바로 보이지 않습니다."]


def pub_kit(mock):
    """순위 참가(내 수익 공개) 조각 — 스위치 · 내 순위 카드 · 확인 창. 순위를 여는 날(MI.RANK_OPEN)까지는 목업에만, 발행 화면에는 pub 이 비어 아무것도 안 보인다."""
    if not (mock or MI.RANK_OPEN):
        return {"pub": ""}
    sw = lambda on: MP.set_card([MP.set_sw("내 수익 공개 (순위 참가)", MP.PUB_SUB, on).replace("data-set-sw", "data-iv-pub")])  # noqa: E731
    card = MP.rank_card("%P%", "%N%", "%Q%", "%V%")
    one = lambda name, sub, attr, on: MP.set_card([MP.set_sw(name, sub, on).replace("data-set-sw", attr)])  # noqa: E731
    return {"pub": MOCK_PUB + "/rank.json" if mock else "https://board.newfact.app/v1/invest/rank.json", "ava": MP.CM + "avatars/" if mock else IMG + "avatars/",
            "swOn": sw(True), "swOff": sw(False), "rankCard": card,
            # 성적표 공개 · 이유 공개(2027-01-02) — 순위에 참가한 회원에게만 보이는 스위치 둘. 이유 공개는 성적표 공개를 켠 뒤에만 보인다
            "repOn": one("성적표 공개", OPEN_SUB, "data-iv-rep", True), "repOff": one("성적표 공개", OPEN_SUB, "data-iv-rep", False),
            "whyOn": one("매수 · 매도 이유도 공개", WHY_SUB, "data-iv-whyp", True), "whyOff": one("매수 · 매도 이유도 공개", WHY_SUB, "data-iv-whyp", False),
            "rankWait": MP.set_card([f'<span style="font-size:17px;line-height:24px;font-weight:700;color:#111;">내 순위</span><span style="font-size:15px;line-height:22px;color:#333;text-align:right;">%T%</span>']),
            "pubLines": {"used": "순위는 모두 10억원에서 시작합니다. 지금 보유 종목 · 현금 · 미체결 주문은 지워지고 10억원으로 새로 시작합니다.",
                         "fresh": "순위는 모두 10억원에서 시작합니다.",
                         "send": "참가하는 동안 주문한 종목 · 수량 · 시각을 서버에 보관하고, 순위를 계산하는 데 씁니다.",
                         "count": "모의투자 순위 분석에는 종목마다 매수 · 매도한 사람 수로만 셉니다. 별명과 종목은 함께 보이지 않습니다.",
                         "why": "매수 · 매도 이유와 메모는 보내지 않습니다.",
                         "show": "순위에는 별명 · 프로필 그림 · 수익률 · 최대하락 · 가장 큰 종목의 비중이 보입니다.",
                         "again": "다시 참가하는 것은 다시 시작 1번으로 세고, 30일이 지나야 순위에 오릅니다.",
                         "off": "스위치를 끄거나 탈퇴하면 서버의 주문과 성적은 바로 지워집니다. 참가하지 않아도 모의투자는 그대로 할 수 있습니다."}}


def pub_pops():
    """순위 참가 확인 창 셋 — 켜기(줄은 화면이 상황에 맞게 넣음) · 끄기 · 다른 기기에서 하던 것 이어서."""
    return {"repOn": MP.confirm_pop("repOn", "성적표를 공개할까요?", "mid_explain", OPEN_LINES, "공개"),
            "pubOn": re.sub(r"(<ul [^>]*>)</ul>", r"\1%L%</ul>", MP.confirm_pop("pubOn", "순위에 참가할까요?", "up_walk", [], "참가")),
            "pubOff": MP.confirm_pop("pubOff", "순위에서 빠질까요?", "mid_explain", ["순위에서 별명과 성적이 빠지고, 서버의 주문과 성적이 지워집니다.", "지갑과 기록은 이 브라우저에 그대로 남습니다.", "다시 참가하면 10억원으로 새로 시작하고, 30일이 지나야 순위에 오릅니다."], "순위에서 빼기", True),
            "carry": MP.confirm_pop("carry", "다른 기기에서 하던<br>모의투자가 있어요", "mid_explain", ["이어서 하면 이 브라우저의 모의투자가 그 내용으로 바뀝니다.", "매매 이유와 메모는 옮겨지지 않습니다."], "이어서 하기")}


# 한 사람 화면(html.inv-who = invest_open.js)만 — 제목 줄 · 탭 줄의 흰 바탕을 실제 칸으로 화면 끝까지(테마의 border-image 는 아이폰에서 옆을 못 덮는 때가 있다),
# 투자법 탭 소제목 = 강좌 소제목과 같은 크기 · 행간(테마는 h2 에만 폰 20/26 · PC 26/45 · 아이콘 1.44배를 주는데 여기 소제목은 h2 가 아니라서 직접 준다),
# 맨 위 두 줄 = 여는 동안 아래가 밀리지 않게: 탭이 만들어지기 전 쌓인 탭 제목 · 칸을 숨기고 자산이 오기 전 화면 높이만큼 자리를 잡음(html.inv-ready = invest_open.js 가 load 때 붙이는 예비),
# 폰은 이름이 잘리지 않게 제목 줄 공유 버튼을 숨김, 스크롤할 때 제목 줄 아래 선 없음, 투자자 · 투자법 탭은 맨 위 그림이 탭 줄 선에 바로 붙음(선도 그림 너비 · 투자법에 하위 탭이 있으면 빼고)
WHO_CSS = """
@media(max-width:480px){html.inv-who .title-share{display:none !important;}}
html:not(.inv-ready) .post-body:not(:has(.rt-tabs-wrap)) #nf-inv:has(>h2[data-tab])>*{display:none !important;}
html:not(.inv-ready) .post-body:not(:has(.rt-tabs-wrap)) #nf-inv:has(>h2[data-tab]),.post-body .rt-panel:has([data-inv="0"]:empty){min-height:100vh;}
html.inv-who .pr-sticky,html.inv-who .post-body .rt-tabs-wrap{margin-left:-14px;margin-right:-14px;padding-left:14px;padding-right:14px;}
html.inv-who.nf-scrolled .pr-sticky{border-image:linear-gradient(var(--bg,#fff),var(--bg,#fff)) fill 0 / 0 / 0 100vmax;}
html.inv-who .post-body .rt-tabs-wrap:not([data-stuck]){background-size:calc(100% - 28px) 2px;background-position:center bottom;}
html.inv-who .post-body .rt-tabs-wrap::before{left:14px;}
html.inv-who .post-body .rt-tabs-wrap::after{right:14px;}
html.inv-who .post-body .rt-tabs-wrap:has(~ .rt-panel:not([hidden]) [data-inv-intro]),html.inv-who .post-body .rt-tabs-wrap:has(~ .rt-panel:not([hidden]) [data-inv-how]:first-child){margin-bottom:0;background-size:100% 2px;}
@media (max-width:680px){html.inv-who .post-body .rt-tabs-wrap>.rt-tabs{gap:0;justify-content:space-between;}html.inv-who .post-body .rt-tabs-wrap .rt-tab{padding-left:6px;padding-right:6px;}}
@media (max-width:680px){html.inv-who .post-body [data-inv-how] [data-h2]{font-size:20px !important;line-height:26px !important;}}
@media (min-width:901px){html.inv-who body .post-body [data-inv-how] [data-h2]>span:last-child{font-size:26px !important;line-height:45px !important;margin-top:calc((36px * 1.44 - 1lh) / 2) !important;}html.inv-who body .post-body [data-inv-how] [data-h2]>span[aria-hidden]{zoom:1.44 !important;position:relative;top:-1px !important;}}
@media (max-width:374px){html.inv-who .post-body .rt-tabs-wrap .rt-tab{padding-left:2px;padding-right:2px;font-size:16px;}}
"""
FONT = "../../mock-invest/output/fonts/mi_title.woff"   # 시작 화면 제목 글꼴 — 발행 본문에는 바로 넣는다(MYP.font_uri 와 같은 까닭)


def mock_rank(pub, last):
    """목업의 독자 순위 — 예시 회원(MP.RANK_USERS). 서버가 만드는 rank.json 과 같은 꼴."""
    rows = [{"pid": f"ex{i}", "nick": n, "run": run, "n": 3, **{k: {"from": last, "ret": r / 100, "worst": -w / 100, "top_w": t / 100} for k in ("1m", "3m", "ytd", "all")}}
            for i, (n, r, w, t, run) in enumerate(MP.RANK_USERS) if n != MP.ME]
    with open(os.path.join(pub, "rank.json"), "w", encoding="utf-8") as f:
        json.dump({"v": 1, "n": len(rows), "rets": {k: [r[k]["ret"] for r in rows] for k in ("1m", "3m", "ytd", "all")}, "rows": rows}, f, ensure_ascii=False)


def mock_board():
    """목업 = 실제 댓글 코드(board.js)와 가짜 로그인 · 가짜 서버(fakeapi.js)를 그대로 넣음 — 스위치 · 로그인 · 별명 창까지 눌러 볼 수 있다."""
    css, js, fake = (open(os.path.join(EXP, "comments", "board", f), encoding="utf-8").read().replace("</script", "<\\/script") for f in ("board.css", "board.js", "test/fakeapi.js"))
    first = 'if(!/fakeapi=/.test(location.search))history.replaceState(null,"",location.pathname+(location.search?location.search+"&":"?")+"fakeapi=member"+location.hash);window.NF_BOARD_OFF=true;'
    lock = '(function(a){Object.defineProperty(window,"NFAuth",{get:function(){return a;},set:function(){}});})(window.NFAuth);'   # 목업 틀의 테마 코드가 진짜 로그인으로 덮어쓰지 않게
    return f"<style>{css}</style><script>{first}\n{fake}\n{lock}</script><script>{js}</script>"


def seed_js(name, orders):
    """목업 하나 = 지갑 하나 — 저장 자리를 파일마다 따로 두고(다른 목업의 지갑을 건드리지 않음) 열 때마다 그 상태로 시작한다."""
    return ("<script>(function(){var P=Storage.prototype,g=P.getItem,s=P.setItem,k=function(x){return x==='as-invest'?'as-invest:" + name + "':x;};P.getItem=function(x){return g.call(this,k(x));};P.setItem=function(x,v){return s.call(this,k(x),v);};"
            "if(!/[?&]v=me/.test(location.search))history.replaceState(null,'',location.pathname+'?v=me'+location.hash);"
            "window.NF_SEED=function(E){var d=E.tag('kr'),w=E.newWallet('me',d);" + json.dumps(orders) + ".forEach(function(o,i){w.orders.push({side:o[0],mkt:o[1],code:o[2],qty:o[3],lk:o[4],day:o[5]||E.tag(o[1]),why:'',memo:'',no:i+1,at:o[5]?Date.parse(o[5]+'T10:00:00+09:00'):Date.now()});w.seq=i+1;if(o[5]&&o[5]<w.start)w.start=o[5];});"
            "localStorage.setItem('as-invest',JSON.stringify({v:1,run:1,w:w,rec:[],eq:[],re:{},past:[]}));};})();</script>")


def me_kit(mock, here):
    """독자 모의투자(?v=me) 디자인 조각 — 시작 화면 · 빈 지갑 · 주문 창은 확정 목업(mock_my_page.py · mock_invest.py)의 부품 그대로. (조각, 시작 단추 움직임 스크립트)."""
    start, motion = re.fullmatch(r"(.*?)(<script>.*</script>)", MP.invest_start(live=True, see=here), re.S).groups()
    motion = motion.replace(json.dumps(MP.INVEST_NEW), json.dumps(here + "?v=me"))
    pops = {"reset": MP.confirm_pop("reset", "다시 시작할까요?", "mid_explain", ["보유 종목 · 현금 · 미체결 주문이 지워지고 10억원으로 시작합니다.", "지금 회차의 기간과 수익률은 설정에 남습니다.", "되돌릴 수 없습니다."], "다시 시작", True),
            **pub_pops(), "fill": re.sub(r'c_up_buy\.webp', "c_%C%.webp", re.sub(r"(<ul [^>]*>)</ul>", r"\1%L%</ul>", MP.confirm_pop("fill", "%T%", "up_buy", [], "거래 보기").replace(">취소<", ">닫기<")))}
    assert pops["fill"].count("%C%") == pops["fill"].count("%L%") == pops["fill"].count("%T%") == 1, "체결 안내 창이 어긋남"
    on_sw = lambda on: MP.set_card([MP.set_sw("모의투자 켜기", "끄면 종목 페이지의 매수 · 매도 줄과 하단 메뉴의 모의투자 칸이 숨고, 지갑 · 기록은 남습니다.", on).replace("data-set-sw", "data-iv-off")])   # 문구 = 확정 목업(MP.mi_settings)  # noqa: E731
    fxb = lambda k, lab: f'<button type="button" data-iv-fx="{k}" style="{MS.WHITE_BTN}width:100%;font-family:inherit;margin:0 0 8px;">{lab}</button>'  # noqa: E731
    tabs = "".join(dk.section(n, "<div data-inv-fav></div>" if i == "f" else f'<div data-inv="{i}"></div>', tab=n, one_line=True) for i, n in ((0, "자산"), (1, "거래"), (2, "손익"), ("f", "관심투자자"), ("r", "투자분석"), (3, "설정")))   # 관심투자자 = MY 와 같은 탭(invest_fav.js list), 담아 둔 사람도 같다
    k = {"start": '<span data-title-back="%s" data-title-back-label="순위" data-head-title="모의투자" hidden></span>' % here + start,
         "shellMe": f'<span data-lead="1" hidden></span><span data-title-back="{here}" data-title-back-label="순위" data-head-title="모의투자" hidden></span>' + tabs,
         "first": MP.invest_first(["종목 찾아보기를 누르고 이름을 검색해 보세요.", "수량을 넣고 주문하면 장 마감 종가로 체결돼요."], 'data-iv-open="1" tabindex="0"'),
         "firstCash": MP.invest_cash("%W%", "%D%", "%B%"), "fxKrw": '<span style="display:block;padding:0 12px 6px;">' + fxb("krw", MI.kx_label(18)) + "</span>",
         "fxBtns": '<span style="display:block;padding:0 12px 6px;">' + fxb("krw", MI.kx_label(18)) + fxb("usd", MI.fx_label(18).replace("바꾸기", "환전")) + "</span>", "fxLab": {"krw": MI.kx_label(20, 1), "usd": MI.fx_label(20, 1).replace("바꾸기", "환전")},
         "swYes": on_sw(True), "swNo": on_sw(False), "orderTip": dk.tip("수수료 · 환전 비용 = 키움증권 영웅문S# 기본 요율(이벤트 우대 없음).\n" + MI.DISCLAIM).replace("margin:0 3px", "margin:0 0 0 4px", 1), **pub_kit(mock), "pops": pops, "x": MI.X_SVG, "clock": MI.CLOCK, "why": {"buy": MS.BUY_WHY, "sell": MS.SELL_WHY},
         "whiteBtn": MS.WHITE_BTN, "danger": dk.BTN_DANGER, "dot": dk.dot_li("%T%", margin="0 0 8px"), "stk": MP.STK.format("@").replace("c_@.webp", ""),
         "rate": {"fee": MI.FEE, "lock": MI.LOCK, "fx": MI.FX_COST, "tax": MI.TAX_KR_SELL}, "cal": {"off": {"kr": MC.KR_HOLIDAYS, "us": MC.US_HOLIDAYS}, "half": MC.US_HALF_DAYS, "exam": MC.KR_EXAM_DAYS}}
    out = MYP.assets(json.dumps([k, motion], ensure_ascii=False), mock)
    if not mock:
        with open(os.path.join(OUT, FONT), "rb") as f:
            out = out.replace(FONT, "data:font/woff;base64," + base64.b64encode(f.read()).decode())
    return json.loads(out)


WAIT = '<div style="min-height:100vh;margin-top:10px;"></div>'   # 순위가 오기 전 빈자리 = 화면 높이(아래 버튼 · 하단이 밀리지 않게), 위 여백 = 순위 화면과 같은 10. invest_open.js 도 같은 값


def body(mock=False, two=None):
    js = {f: open(os.path.join(d, f), encoding="utf-8").read() for f, d in (("page_kit.js", EXP), ("candle_chart.js", EXP), ("hold_kit.js", HERE), ("hold_alert.js", HERE), ("my_report.js", HERE), ("invest_rank_why.js", HERE), ("settle.js", os.path.join(EXP, "mock-invest")), ("invest_me.js", HERE), ("invest_open.js", HERE))}
    k = kit(mock, two)
    mine, motion = me_kit(mock, k["here"])
    data = json.dumps({**k, **mine}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    css = (MYP.END_CSS + MYP.SL.CSS + MYP.SL.WATCH_CSS + MP.CONTENT_CSS + MP.HOLD_CSS + MS.WEIGHT_CSS + MS.SWIPE_CSS + MS.SWIPE_JS   # MY 보유 종목과 같은 CSS
           + f"<style>#nf-inv details>summary::-webkit-details-marker{{display:none;}}@media(max-width:374px){{#nf-inv .inv-ic{{display:none;}}}}#nf-inv details[open]>summary .acc-chev{{transform:rotate(180deg);}}#nf-inv details[data-fold]>summary .acc-chev{{transform:none;}}[data-my-who] img,[data-my-who] span{{vertical-align:middle;}}@media(max-width:383px){{[data-my-who]{{gap:8px !important;font-size:17px !important;}}}}{TEXT_CSS}{WHO_CSS}</style>")
    css += MI.BAR_CSS + f"<style>{MYP.POP_CSS.replace("#nf-my", "#nf-inv")}{POP_CSS}[data-mi-pop][hidden]{{display:none !important;}}{SHEET_CSS}</style>" + MI.LOCK_JS
    run = "\n".join(f"<script>\n{js[f]}\n</script>" for f in js if f != "invest_open.js") + "\n" + FK.tag(k["here"], MOCK_MY if mock else f"/p/{MYP.KEY}.html", k["face"], k["local"], fix=None if mock else lambda h: MYP.assets(h, False)) + f"<script>\n{js['invest_open.js']}\n</script>"
    return f'{SI.tag(SI.BASE + "share_page_invest.jpg")}{css}<span data-no-share="1" data-nf-board-off hidden></span>{dk.WRAP_OPEN}<div id="nf-inv">{WAIT}</div>{dk.WRAP_CLOSE}\n<script>\nwindow.NF_INV_K={data};\n</script>\n{run}\n{motion}{dk.TC_POP_JS}{WAY.RC.TABLE_JS}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--mock", metavar="PUB")
    ap.add_argument("--out", default=OUT, help="목업을 쓸 폴더")
    ap.add_argument("--texts", action="store_true", help="투자법 · 투자자 소개 글 조각(mock-invest/texts)만 다시 만들기 — 글을 고친 뒤")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.texts:
        text_files(TEXTS)
        print("[모의투자] 글 조각", {d: len(os.listdir(os.path.join(TEXTS, d))) for d in ("how", "intro")})
        return
    if a.mock:
        dst = os.path.join(a.out, MOCK_PUB)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(a.mock, dst)
        text_files(dst)
        mock_rank(dst, json.load(open(os.path.join(dst, "bots.json"), encoding="utf-8"))["last"])
        path, _ = MYP.live_mock(mock_board() + body(True), os.path.join(a.out, MOCK), TITLE)
        MYP.live_mock(body(True, TWO), os.path.join(a.out, MOCK_TWO), TITLE)
        for name, orders in MOCK_EMPTY:
            h = body(True).replace(MOCK, name)
            at = h.index("<script>", h.index("window.NFInvest = function"))   # 정산 엔진(settle.js) 다음, 화면 스크립트 앞
            MYP.live_mock(mock_board() + seed_js(name, orders) + h[:at] + "<script>NF_SEED(NFSettle(NF_INV_K.cal.off,NF_INV_K.cal));</script>" + h[at:], os.path.join(a.out, name), "모의투자")
        print("[모의투자] 목업", path)
        return
    b = dk.safe_js(body())
    if "../" in b:
        sys.exit("목업 그림 주소가 남음")
    open(BODY, "w", encoding="utf-8").write(b)
    print(f"[모의투자] 본문 {len(b.encode()) / 1024:.0f}KB")
    if a.dry:
        return
    import publish_pages as PP
    sys.exit(0 if PP.publish_one(KEY, TITLE, BODY, os.path.join(HERE, "data"), "invest_") else 1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from dotenv import load_dotenv
    load_dotenv(os.path.join(EXP, "..", ".env"))
    main()
