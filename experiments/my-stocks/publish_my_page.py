"""MY 고정 페이지 /p/my.html 하나 만들기 · 고치기 (한 페이지가 주소 끝 ?v= 로 MY · 편집 · 거래 · 설정 · 옮기기 · 뉴스 · 알림 일곱 화면).

    python experiments/my-stocks/publish_my_page.py --mock    # 로컬 목업 output/mock_my-live.html (실제 스크립트 + 공개 종가 파일)
    python experiments/my-stocks/publish_my_page.py --dry     # 본문만 만들어 보기 (output/my_page.html)
    python experiments/my-stocks/publish_my_page.py           # Blogger 에 올리기 (처음 한 번 + 스크립트 · 디자인을 고칠 때만)

본문 = page_kit.js(공용 조각) + hold_kit.js(보유 종목 화면 한 벌, 모의투자와 함께 씀) + my_page.js(화면 · 저장 · 계산) + my_report.js(투자 분석) + 종목 모아보기의 stock_lists.js(관심 종목 탭) + candle_chart.js(봉차트).
디자인 조각(카드 · 버튼 · 빈 화면 · 추가 창 · 확인 창)은 확정 목업의 함수로 그려 window.NF_MY_K 로 넣는다 — 목업과 화면이 갈라지지 않게.
그림은 img.newfact.app/my/ (img_store.py 가 올림). 이 페이지는 AI · 서버 호출이 없고, Blogger 쓰기는 고칠 때 한 번뿐이다.
"""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [HERE, EXP, os.path.join(EXP, "stock-lists"), os.path.join(EXP, "stock-radar")]
import design_kit as dk  # noqa: E402
import share_img as SI  # noqa: E402  # 카카오톡 · 주소 붙여넣기 그림 = 첫 화면 맨 위 그림(share_cards.PAGES)
import market_schedule  # noqa: E402  알림 화면의 주요 일정
import fav_kit as FK  # noqa: E402  — 관심 투자자(`관심투자자` 탭 · 알림 칸의 글 줄)
import mock_invest_report as IR  # noqa: E402
import mock_my_page as MY  # noqa: E402
import publish_stock_lists_page as SL  # noqa: E402
sys.path.append(os.path.join(EXP, "news-posts"))
import mock_kr_facts_page as KP  # noqa: E402  내 보유 종목 뉴스 팝업 = Newfact 브리핑(날짜별 페이지) 팝업과 같은 꼴(POP_CSS · 줄 행간)

MS, MI = MY.MS, MY.MI
KEY, TITLE = "my", "MY"   # 주소 /p/my.html
OUT = os.path.join(HERE, "output")
BODY = os.path.join(OUT, "my_page.html")
MOCK = "mock_my-live.html"
MOCK_INVEST, MOCK_PUB = "mock_invest-live.html", "invest-pub/"   # 목업에서 관심 투자자가 읽는 모의투자 목업 · 공개 파일 폴더
IMG = "https://img.newfact.app/"
MOVE_ON = False   # 다른 기기로 옮기기 — 개인정보처리방침에 받는 항목이 늘어 30일 전 공지가 먼저다. 여는 날 True(방침 render_site_pages.MOVE_ON 과 같이)
GH = "https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/"


def assets(html, mock):
    """목업 그림 주소 → 실제 주소. 목업은 로컬 그림 그대로."""
    if mock:
        return html
    for a, b in (("../../mock-invest/output/img/", IMG + "my/"), ("../../comments/output/stickers/", IMG + "board/stickers/"),
                 ('"img/', f'"{IMG}my/'), ("say/c_", IMG + "my/c_"), ("url('fonts/", "url('" + font_uri() + "#")):
        html = html.replace(a, b)
    return html


def font_uri():
    """제목 글꼴(3KB)은 본문에 바로 넣는다 — 글꼴 파일은 다른 도메인에서 부르면 허락 머리말이 따로 있어야 한다."""
    import base64
    return "data:font/woff;base64," + base64.b64encode(open(os.path.join(OUT, "fonts", "my_title.woff"), "rb").read()).decode()


def tip():
    return dk.tip("%T%").replace(f"margin:0 {dk.TIP_GAP}px;", "margin:0 4px 0 0;")


def sheet():
    """보유 종목 추가 창 — 목업 add_form 의 창에 스크립트가 잡을 표시만 더한다."""
    h = MS.add_form([])[1]
    n0 = h.count('<div style="display:grid;grid-template-columns:minmax(0,2fr)')
    h = re.sub(r'<div (style="display:grid;grid-template-columns:minmax\(0,2fr\)[^"]*"><span style="position:relative)', r"<div data-line \1", h)
    h = h.replace('<input data-mock="1" style="', '<input data-ms-q="1" aria-label="수량" autocomplete="off" style="').replace('inputmode="numeric" placeholder="주"', 'inputmode="decimal" placeholder="주"')
    h = h.replace('data-ms-stock="1"', 'data-ms-stock="1" aria-label="종목"').replace('data-ms-price="1"', 'data-ms-price="1" aria-label="평균 매수가" autocomplete="off"')
    h = h.replace('<a data-mock="1" style="display:inline-flex;align-items:center;gap:8px;', '<a data-ms-more="1" role="button" tabindex="0" style="display:inline-flex;align-items:center;gap:8px;')
    h = h.replace(f'<a data-mock="1" style="{dk.BTN_GO}', f'<a data-ms-go="1" role="button" tabindex="0" style="{dk.BTN_GO}')
    assert (n0, h.count("data-line"), h.count("data-ms-q="), h.count("data-ms-more"), h.count("data-ms-go"), h.count("data-mock")) == (6, 5, 5, 1, 1, 0), "추가 창 표시가 어긋남"
    i = h.index("</style>") + 8
    return h[:i], h[i:]


def question_shells():
    """투자 분석 질문 카드 껍데기 — 색 셋(좋은 쪽 · 나쁜 쪽 · 방향 없음), %T% 질문 · %A% 답 · %G% 아이콘 · %L% 펼친 내용."""
    q = IR._cards(IR.view(IR.pick()), None, None, spec=True)["Q"]
    t = "수익은 몇 종목에서 나왔나?"
    out = {}
    for name, tone in (("up", "up"), ("down", "down"), ("flat", "neutral")):
        h = q(t, "%A%", [("@@L@@", "html")], opened=True, tone=tone)
        h = h.replace(dk.ICON_GLYPHS[IR.Q_ICON[t]], "%G%")
        h = re.sub(r"<span>수익은 몇 종목에서 <span[^>]*>나왔나\?</span></span>", "<span>%T%</span>", h)
        h, n = re.subn(r"<li [^>]*>@@L@@</li>", "%L%", h)
        assert n == 1 and all(h.count(x) == 1 for x in ("%T%", "%A%", "%G%", "%L%")), "질문 카드 껍데기가 어긋남"
        out[name] = h
    return out


Q_TITLES = ("지수에 넣었다면 어땠나?", "수익은 몇 종목에서 나왔나?", "수익 난 거래와 손실 난 거래,¶횟수와 크기는?", "미국과 한국, 어느 쪽에서¶더 벌었나?",
            "미국 종목 수익 중¶환율의 수익은 얼마인가?", "주로 어떤 이유로 매수했나?", "상승한 뒤에 매수하나,¶하락한 뒤에 매수하나?",
            "하락한 종목을 추가 매수하나,¶상승한 종목을 추가 매수하나?", "수익 난 종목과 손실 난 종목,¶어느 쪽을 먼저 매도했나?", "매도한 종목은¶뒤에 어떻게 됐나?",
            "매도한 종목을 재매수하나?¶더 비싸게 재매수하나?", "손실 난 종목을¶얼마나 오래 들고 있나?", "얼마나 자주 매수 · 매도했나?",
            "한 종목 · 한 업종에¶얼마나 몰려 있나?", "지수가 크게 하락한 날,¶내 종목은 얼마나 하락했나?")


def mock_calendar():
    """목업에 넣을 미국 발표 일정 — 이미 올라간 오늘 아침 묶음의 calendar 칸. 못 읽으면 None(그 줄만 빠짐)."""
    day = datetime.datetime.now(market_schedule.KST).date().isoformat()
    try:
        with urllib.request.urlopen(f"https://raw.githubusercontent.com/red6keep-droid/alphascope/gh-pages/briefing/{day}-am.json", timeout=20) as r:
            return json.load(r).get("calendar")
    except Exception as e:  # noqa: BLE001
        print(f"[MY] 오늘 묶음 못 읽음 — 미국 발표 없이 그림: {e}")
        return None


BLANK = [("buy", "trade", "아직 매수한 기록이 없습니다", "종목을 매수하면 여기에 쌓입니다"), ("sell", "trade", "아직 매도한 기록이 없습니다", "종목을 매도하면 여기에 쌓입니다"),
         ("profit", "profit", "아직 손익 기록이 없습니다", "종목을 매도하거나 배당을 받으면 쌓입니다"), ("period", "profit", "이 기간에는 손익 기록이 없습니다", "기간을 넓히면 지난 기록을 볼 수 있습니다"), ("rep", "report", "%T%", "%S%"),
         ("flow", "flow", "아직 자산 그래프가 없습니다", "거래일 5일이 쌓이면 그려집니다%N%")]   # rep = MY · 모의투자 투자분석의 하위 탭(my_report.js), flow = 자산 그래프(5 = hold_kit.js FLOW_MIN, %N% = 지금 며칠)


def kit(mock):
    """스크립트에 넘기는 디자인 조각."""
    here = MOCK if mock else "/p/my.html"
    css_sheet, sheet_html = sheet()
    MY.RECV_PAGE = here + "?v=move&r=1"
    google = lambda: (f'<button type="button" data-my-login style="{MS.WHITE_BTN}width:calc(52% + 30px);margin:14px auto 0;gap:8px;font-family:inherit;">{MS.G_LOGO}<span>Google 계정으로 로그인</span></button>')   # noqa: E731
    pops = {}
    # 확인 창 — 1단계에 있는 것만 적는다(모의투자 · 전망 시나리오는 아직 없음)
    pops["wipe"] = MY.confirm_pop("wipe", "이 브라우저의 내용을<br>모두 지울까요?", "down_noear", [
        "보유 종목 · 관심 종목 · 홈 첫 화면 · 매수 · 매도 기록이 지워집니다.", "지운 내용은 되돌릴 수 없습니다.", "댓글은 계정에 남습니다."], "모두 지우기", True)
    pops["logout"] = MY.confirm_pop("logout", "로그아웃할까요?", "up_walk", [
        "보유 종목 · 관심 종목 · 모의투자 기록이 화면에서 사라집니다.", "이 브라우저에서 같은 계정으로 다시 로그인하면 그대로 나옵니다."], "로그아웃")
    # 저장 알림창 — 확인 창과 같은 꼴에 버튼 하나(`확인`). %T% = 알릴 말(my_page.js say)
    pops["saved"], n = re.subn(r'<button class="cv-tno"[^>]*>취소</button>|<ul [^>]*></ul>', "", MY.confirm_pop("saved", "%T%", "down_thumb", [], "확인"))
    assert n == 2 and pops["saved"].count("%T%") == 1, "저장 알림창이 어긋남"
    bell = re.search(r"BELL='(.*?)';", MY.HOLD_JS, re.S).group(1).replace("\\'", "'")
    gray = "border:1px solid #D5DAE0;color:#111;background:#fff;"
    s0 = dk.CHART_SERIES[0]
    say = IR.says("%T%", img="@").replace(IR.UP_IMG.format("@"), "%I%").replace("margin:24px 0 0;", "margin:0;")
    k = {
        "sched": market_schedule.build(datetime.datetime.now(market_schedule.KST).date(), mock_calendar()) if mock else None,   # 게시본은 gh-pages schedule.json 을 읽는다
        "move": mock or MOVE_ON,   # 목업은 화면 확인용으로 켬
        "up": dk.UP, "down": dk.DOWN, "here": here, "logo": dk.LOGO_BASE, "logoVer": dk.LOGO_VER, "badge": dk.BADGE_COLORS, "stk": MS.STK.format("@").replace("c_@.webp", ""),
        "card": dk.CARD_DIR, "dcard": {d: dk.dcard("%T%", d) for d in ("positive", "negative", "neutral")},
        "efold": {d: dk.emph_fold_btn(dk.lighten(dk.CARD_DIR[d][0]), dk.CARD_DIR[d][1]) for d in ("positive", "negative", "neutral")},
        "wcol": MS.WEIGHT_COL, "pastel": dk.BAR_PASTEL, "dir": dk.DIR_FACT, "multi": dk.MULTI, "row": dk.MULTI_ROW, "sep": dk.MULTI_SEP, "lead": dk.SEO_LEAD,
        "dot": dk.dot_li("%T%", margin="0 0 8px"), "tip": tip(), "plus": dk.plus_btn(), "popFix": POP_FIX, "excl": dk.excl_note("%T%", margin="8px 0 0"), "fold": dk.fold_btn(), "foldBtn": dk.FOLD_BTN, "foldChev": dk.ACC_CHEV,
        "pill": {p: dk.pill("%T%", p, bare=True) for p in ("area", "positive", "negative", "uncertain", "neutral")},
        "box": dk.CARD, "foldCard": dk.fold_card("%A%", "%B%", "%L%"), "bell": bell, "iconBtn": MS.ICON_BTN, "whiteBtn": MS.WHITE_BTN,
        "icon": {"edit": MS.icon_svg(MS.EDIT_GLYPH), "trash": MS.icon_svg(MS.TRASH_GLYPH), "close": MS.icon_svg(MS.CLOSE_GLYPH), "cal": MY.CAL_ICON, "chev": MY.CHEV, "gear": MY.GEAR, "my": MY.ICON_MY},
        "addLink": re.search(r"<a data-ms-add.*?</a>", MY.hold_foot(), re.S).group(0), "why": {"buy": MS.BUY_WHY, "sell": MS.SELL_WHY},
        "main": dk.CHART_MAIN, "mainInk": dk.CHART_MAIN_TEXT, "cmp": dk.CHART_CMP, "series": [*dk.CHART_SERIES, "#94A3B8", "#F9A8D4", "#CBD5E1"],
        "barUp": MY.MF.cards.PASTEL_UP, "barDn": MY.MF.cards.PASTEL_DN, "chartTitle": dk.CHART_TITLE_M,
        "fee": MY.FEE, "tax": MI.TAX_KR_SELL, "feeTip": MY.FEE_TIP.rstrip("\n"), "sheet": sheet_html, "pops": pops, "hero": MY.hold_hero("" if not (mock or MOVE_ON) else MY.foot_note(
            f'다른 기기에서 쓰던 내용이 있나요? <a href="{here}?v=move&amp;r=1" style="{MY.WG.M.A2HS_BTN}text-decoration:none;">받아 오기</a>', center=True, margin="30px 0 0")).replace("data-my-hero=", "data-my-hero data-x="),
        "noWatch": MY.empty_screen("아직 담은 종목이 없네요.<br>눈여겨보는 종목을 담아 보세요!", "my_empty_watch", MY.orange_btn("종목 검색해서 담기", '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>', "data-sl-add"), center=True),
        "noPosts": MY.empty_screen("아직 쓴 글이 없네요.<br>생각을 한 줄 남겨 보세요!", "my_empty_posts", google(), center=True),
        "blank": {n: MY.empty_tab(t, s, MY.MI_IMG.format("mi_empty_" + i), pic=86 if n == "flow" else 108).replace("../../mock-invest/output/img/", "../../mock-invest/output/img/" if mock else IMG + "my/") for n, i, t, s in BLANK},   # 거래 · 손익 탭의 빈 칸(hold_kit.js) — 모의투자도 같은 것
        "noReport": MY.empty_tab(*MY.NO_REPORT, MY.MY_IMG.format("my_empty_report")),
        "noNews": MS.empty_card("보유 종목을 다룬 뉴스가 없습니다", "최근 7일 기준입니다"), "noSched": MS.empty_card("다가오는 실적 발표가 없습니다", MY.NO_SCHED),
        "q": question_shells(), "qi": {t: dk.ICON_GLYPHS[IR.Q_ICON[t.replace("¶", " ")]] for t in Q_TITLES}, "say": say, "sayImg": "say/c_%D%_say_%K%.webp",
        "mkBtn": IR.MK_BTN, "mkOn": f"border:1px solid {s0};box-shadow:0 0 0 1px {s0}33;color:{dk.tone_text(s0)};background:#fff;", "mkOff": gray,
    }
    k = json.loads(assets(json.dumps(k, ensure_ascii=False).replace('\\"img/', '\\"@IMG@'), mock).replace("@IMG@", "img/" if mock else IMG + "my/"))
    return k, css_sheet


# 페이지 끝 — 글이 없는 푸터 · 숨긴 TOP 줄은 빈자리를 남기지 않는다(본문 끝 → 하단 메뉴 40). MY · 모의투자 페이지가 함께 쓴다
END_CSS = ("<style>html.no-disclaimer body.item-view .site-footer{padding:0;}"
           "body.item-view .post-shell .post-nav:has(.post-nav-top.is-short){height:0;padding:0 !important;overflow:hidden;}</style>")
# 내 보유 종목 뉴스 팝업 = Newfact 브리핑 팝업 꼴 — 머리 · 제목 CSS 는 그 페이지 것을 이 페이지 선택자로, 글머리 줄은 종목 페이지 팝업 글(dk.news_pop_body)을 브리핑과 같은 값으로 바꾼다(my_page.js 가 K.popFix 로)
POP_CSS = "".join(r + "}" for r in KP.POP_CSS.split("}") if r and ".news-pop" in r).replace("body:has([data-krfacts])", "body:has(#nf-my)")
POP_FIX = [[f"padding-left:{dk.POP_LI_PAD}px;", f"padding-left:{dk.POP_LI_PAD + 5}px;"], [f"line-height:{dk.POP_LH}px;color:#333;", f"line-height:{KP.POP_LH}px;color:#333;"],
           ["margin-top:12px;border-radius:50%", "margin-top:13px;border-radius:50%"]]
assert POP_CSS.count(".news-pop") == 6, "브리핑 팝업 CSS 가 바뀜"


def css(sheet_css):
    pop = "".join(l for l in re.findall(r"[^\n]*\n", MY.mc.CSS) if re.search(r"cv-tdlg|cv-tbtns|cv-tno|cv-tyes", l) and not re.search(r"cv-toast|tdv-|\.tc|\.tt", l)).replace("<style>", "")
    return (END_CSS + SL.CSS + SL.WATCH_CSS + MY.CONTENT_CSS + MY.HOLD_CSS + MS.WEIGHT_CSS + MS.SWIPE_CSS + MS.SWIPE_JS + sheet_css   # 보유 종목 줄 넘겨보기 = 목업과 같은 CSS · 스크립트
            + "<style>html.nf-scrolled .pr-sticky{border-image:linear-gradient(var(--bg,#fff),var(--bg,#fff)) fill 0 / 0 / 0 100vmax;}</style>"   # 스크롤할 때 제목 줄 아래 선 없음(가상 투자자 화면과 같음)
            # 제목 줄 · 탭 줄의 흰 바탕을 시작 화면 그림 너비(좌우 14 더 넓음)까지 — 스크롤할 때 옆으로 그림이 비치지 않게. 선 길이는 그대로
            + "<style>.post:has(#nf-my) .pr-sticky,.post-body:has(#nf-my) .rt-tabs-wrap{margin-left:-14px;margin-right:-14px;padding-left:14px;padding-right:14px;}"
              "html .post-body:has(#nf-my) .rt-tabs-wrap:not([data-stuck]){background-size:calc(100% - 28px) 2px;background-position:center bottom;}"
              ".post-body:has(#nf-my) .rt-tabs-wrap::before{left:14px;}.post-body:has(#nf-my) .rt-tabs-wrap::after{right:14px;}</style>"
            + f"<style>{MS.WHY_RULES}{pop}[data-mi-pop][hidden]{{display:none !important;}}"
              ".mv-lab{font-size:16px;line-height:24px;font-weight:400;color:#333;}details[open]>summary .mv-lab{font-weight:700;color:#111;}"
              "#nf-my .sl-title-day,.sl-title-day[hidden]{display:none !important;}#nf-my details>summary::-webkit-details-marker{display:none;}"
              "#nf-my details[open]>summary .acc-chev{transform:rotate(180deg);}#nf-my details[data-fold]>summary .acc-chev{transform:none;}"
              "#my-posts .comments,html.no-comments body>.comments:not([hidden]){display:block !important;}"   # 테마가 댓글 없는 화면의 .comments 를 숨긴다 — 내가 쓴 글 · 프로필 창은 보이게
              + POP_CSS +
              "[data-my-who] img,[data-my-who] span{vertical-align:middle;}.ms-sheet input::placeholder{color:#9CA3AF;}"
              # 보유 자산 추가 창의 제목 자리 탭 = 테마 1단 탭(.rt-tab)과 같은 값 — 창은 본문 밖이라 따로 적는다
              ".ms-sheet-head.ms-tabs{align-items:flex-start;margin:0 0 17px;padding:10px 0 0;border-bottom:2px solid #eee;}.ms-tabs>span{display:flex;gap:7px;min-width:0;margin:15px 0 -2px;}"
              ".ms-tabs [data-as]{position:relative;padding:8px 13px 12px;border:0;background:none;font:inherit;font-size:18px;line-height:24px;font-weight:700;color:#6B7280;white-space:nowrap;cursor:pointer;}"
              ".ms-tabs [data-as][aria-selected=\"true\"]{color:var(--accent);}.ms-tabs [data-as][aria-selected=\"true\"]::after{content:\"\";position:absolute;left:5%;right:5%;bottom:0;height:4px;background:var(--accent);}"
              "@media (max-width:359px){.ms-tabs>span{gap:0;}.ms-tabs [data-as]{padding-left:9px;padding-right:9px;font-size:17px;}}</style>")


def body(mock=False):
    k, sheet_css = kit(mock)
    js = {f: open(os.path.join(d, f), encoding="utf-8").read() for f, d in (("page_kit.js", EXP), ("hold_kit.js", HERE), ("hold_alert.js", HERE), ("my_report.js", HERE), ("my_page.js", HERE), ("candle_chart.js", EXP), ("stock_lists.js", os.path.join(EXP, "stock-lists")))}
    data = json.dumps(k, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    fav = FK.tag(MOCK_INVEST, MOCK, MY.CM + "avatars/", MOCK_PUB) if mock else FK.tag("/p/invest.html", f"/p/{KEY}.html", IMG + "board/avatars/", fix=lambda h: assets(h, False))
    for f, t in js.items():
        if "</script" in t:
            sys.exit(f"{f} 안에 </script — 본문이 끊긴다")
    # 목록 · 공유 버튼 없이(내 것만 보이는 화면 — 보유 종목을 적기 전 첫 화면만 my_page.js 가 켠다) · 본문 뼈대는 my_page.js 가 넣는다 — 테마 탭 장치(글 끝)보다 먼저 돈다
    return (SI.tag(SI.BASE + "share_page_my.jpg") + css(sheet_css) + '<span data-no-share="1" data-nf-board-off hidden></span>' + dk.WRAP_OPEN + '<div id="nf-my"></div>' + dk.WRAP_CLOSE   # 본문 글꼴 틀 — 모의투자 · 다른 페이지와 같게
            + f"\n<script>\nwindow.NF_MY_K={data};\n</script>\n<script>\n{js['page_kit.js']}\n</script>\n<script>\n{js['candle_chart.js']}\n</script>\n<script>\n{js['hold_kit.js']}\n</script>\n<script>\n{js['hold_alert.js']}\n</script>\n<script>\n{js['my_report.js']}\n</script>\n{fav}<script>\n{js['my_page.js']}\n</script>\n"
              f"<script>\n{js['stock_lists.js']}\n</script>\n{dk.TC_POP_JS}")


def live_mock(html, path, title):
    """실제 스크립트로 그리는 목업 — 목업 틀에 테마의 하단 메뉴를 그대로 더해 쓴다. (경로, 쓴 글)."""
    path = dk.write_mock(html, path, title)
    pg, idx = open(path, encoding="utf-8").read(), open(os.path.join(EXP, "..", "index.html"), encoding="utf-8").read()
    pg = pg.replace("</div></main>", "</div></main>" + re.search(r"<nav aria-label='주요 페이지' class='as-tabbar'>.*?</nav>", idx, re.S).group(0), 1)
    open(path, "w", encoding="utf-8").write(pg)
    return path, pg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--mock", action="store_true")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.mock:
        path, pg = live_mock(body(True), os.path.join(OUT, MOCK), TITLE)
        pg = pg.replace("path === '/p/my.html'", f"/{MOCK}$/.test(path)").replace("'/p/my.html", f"'{MOCK}")
        open(path, "w", encoding="utf-8").write(pg)
        print("[MY] 목업", path)
        return
    b = dk.safe_js(body())
    left = re.findall(r'(?:\.\./\.\./|["\'(]img/|["\'(]say/)[^"\')\s]{0,60}', b)
    if left:
        sys.exit(f"목업 그림 주소가 남음: {sorted(set(left))[:5]}")
    open(BODY, "w", encoding="utf-8").write(b)
    print(f"[MY] 본문 {len(b.encode()) / 1024:.0f}KB")
    if a.dry:
        return
    import publish_pages as PP
    sys.exit(0 if PP.publish_one(KEY, TITLE, BODY, os.path.join(HERE, "data")) else 1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from dotenv import load_dotenv
    load_dotenv(os.path.join(EXP, "..", ".env"))
    main()
