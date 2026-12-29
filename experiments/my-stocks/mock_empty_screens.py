"""빈 화면 모음 · 공통 규칙 목업 — 지금 있는 빈 화면을 실제 부품 그대로 모으고, 한 규칙으로 맞춘 꼴을 나란히 본다. 발행 코드는 건드리지 않는다.

    python experiments/my-stocks/mock_empty_screens.py
      → output/mock_empty-screens.html   탭 셋: 모의투자 세 탭(버튼 없는 꼴 · 지금) · 빈 화면 모음 · 공통 규칙
      → output/mock_invest-empty.html    발행 코드 그대로인 독자 모의투자에 버튼 없는 빈 탭만 넣은 화면(시작하기를 누르면 빈 탭이 보임, 저장 칸은 따로)
      → output/mock_invest-empty-flow.html   주문하고 체결 전인 화면(mock_invest-live-wait.html — 브랜치 invest-empty 의 publish_invest_page.py 가 만든 것)에 자산 그래프 빈 칸만 바꿔 넣음. 그 파일이 없으면 건너뜀
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import publish_invest_page as PI  # noqa: E402  — 경로 준비 + 발행 코드

dk, FK, MYP = PI.dk, PI.FK, PI.MYP
MP, MS = PI.MP, PI.MS
import mock_comments as mc  # noqa: E402
import mock_stock_lists as SL  # noqa: E402

OUT, LIVE, ALL = PI.OUT, "mock_invest-empty.html", "mock_empty-screens.html"
WAIT, FLOW = "mock_invest-live-wait.html", "mock_invest-empty-flow.html"
MI_IMG, MY_IMG, STK = MP.MI_IMG, MP.MY_IMG, MP.STK
FULL = "min-height:calc(100svh - 280px);"
HAS_FLOW = os.path.exists(os.path.join(HERE, "..", "mock-invest", "output", "img", "mi_empty_flow.webp"))   # 자산 그래프 그림도 같음
HAS_REP = os.path.exists(os.path.join(HERE, "..", "mock-invest", "output", "img", "mi_empty_report.webp"))   # 사용자 그림이 오면 저절로 바뀜
PIC = {"flow": (MI_IMG.format("mi_empty_flow"), 108) if HAS_FLOW else (STK.format("up_wait"), 130), "trade": (MI_IMG.format("mi_empty_trade"), 108), "profit": (MI_IMG.format("mi_empty_profit"), 108),
       "report": (MI_IMG.format("mi_empty_report"), 108) if HAS_REP else (STK.format("pair_study"), 140),
       "alert": (MI_IMG.format("mi_empty_alert"), 108), "watch": (MY_IMG.format("my_empty_watch"), 108)}
TWO = {"trade": ("아직 주문한 기록이 없습니다", "주문하면 매수 · 매도 · 미체결로 나뉘어 쌓입니다"),
       "profit": ("아직 수익 기록이 없습니다", "종목을 매도하거나 배당을 받으면 쌓입니다"),
       "report": ("아직 성적표가 없습니다", "거래가 쌓이면 여기에 정리됩니다")}
FLOW2 = ("아직 자산 그래프가 없습니다", "첫 거래 다음 날부터 그려집니다")
FLOW_NOTE = "" if HAS_FLOW else "그림은 임시(스티커 `기다림`). 그래프 그림을 받으면 바뀝니다."
REP_NOTE = "" if HAS_REP else "그림은 임시(강좌의 `둘이 공부`). 성적표 그림을 받으면 바뀝니다."


def full(lines, pic):
    """규칙 1번 꼴(12-29 사용자: 버튼 없는 스타일) — 화면 가운데 · 제목 18/27 · 회색 설명 15/23 · 27 띄우고 그림."""
    src, h = PIC[pic]
    return (f'<div style="display:flex;flex-direction:column;justify-content:center;align-items:center;{FULL}text-align:center;word-break:keep-all;">'
            f'<div style="font-size:18px;line-height:27px;color:#111;">{lines[0]}</div>'
            f'<div style="margin-top:4px;font-size:15px;line-height:23px;color:#6B7280;">{lines[1]}</div>'
            f'<img src="{src}" alt="" style="display:block;margin:27px auto 0;height:{h}px;width:auto;max-width:100%;border-radius:0;"></div>')


def under(lines, pic):
    """규칙 1번 꼴을 카드 아래 하위 탭에 — 위에 카드가 있어 화면 가운데 대신 위아래 44. 문단(p) 안에도 들어가게 span 만 쓴다."""
    src, h = PIC[pic]
    return (f'<span style="display:block;padding:44px 0;text-align:center;word-break:keep-all;"><span style="display:block;font-size:18px;line-height:27px;color:#111;">{lines[0]}</span>'
            f'<span style="display:block;margin-top:4px;font-size:15px;line-height:23px;color:#6B7280;">{lines[1]}</span>'
            f'<img src="{src}" alt="" style="display:block;margin:27px auto 0;height:{h}px;width:auto;border-radius:0;"></span>')


def flow():
    f = os.path.join(OUT, WAIT)
    if not os.path.exists(f):
        return print("[빈 화면] 건너뜀 —", WAIT, "없음")
    s = open(f, encoding="utf-8").read().replace(WAIT, FLOW)
    s = swap(s, "'첫 거래 다음 날부터 그래프가 그려집니다.'", "'" + under(FLOW2, "flow") + "'")
    s = swap(s, "<title>모의투자 — 목업</title>", "<title>모의투자 · 자산 그래프 빈 화면 (주문하고 체결 전) — 목업</title>")
    open(os.path.join(OUT, FLOW), "w", encoding="utf-8", newline="\n").write(s)
    print("[빈 화면]", os.path.join(OUT, FLOW))


def line(t, pad=24):
    """규칙 3번 꼴 — 목록 안 한 부분만 빔: 회색 한 줄."""
    return f'<p style="{MS.SMALL}margin:0;padding:{pad}px 0;text-align:center;">{t}</p>'


def swap(s, a, b, n=1):
    assert s.count(a) == n, (a, s.count(a))
    return s.replace(a, b)


# ─────────────── ① 실제 화면에 버튼 없는 빈 탭 ───────────────
def live():
    import json
    PI.MOCK = LIVE
    s = PI.body(True)
    tabs = {k: full(v, k) for k, v in TWO.items()}   # 버튼이 없어 내 화면 · 가상 투자자 화면이 같은 글
    pick = "NF_EMPTY."
    s = swap(s, "HD.view('trade') : pd ? '' : K.none", "HD.view('trade') : pd ? '' : " + pick + "trade")
    s = swap(s, "HD.view('trade') : K.none", "HD.view('trade') : " + pick + "trade")
    s = swap(s, "HD.view('profit') : K.none", "HD.view('profit') : " + pick + "profit", 2)
    s = swap(s, "'<div data-inv-rep></div>' : K.none", "'<div data-inv-rep></div>' : " + pick + "report")
    s = swap(s, "KEY = 'as-invest'", "KEY = 'as-invest-empty'")   # 다른 모의투자 목업에서 하던 지갑을 건드리지 않게
    first = "<script>if(!/[?&](v|n)=/.test(location.search))history.replaceState(null,'',location.pathname+'?v=me'+location.hash);window.NF_EMPTY=" + json.dumps(tabs, ensure_ascii=False).replace("</", "<\\/") + ";</script>"
    path, _ = MYP.live_mock(first + PI.mock_board() + s, os.path.join(OUT, LIVE), "모의투자 · 처음 시작한 화면 (버튼 없는 빈 탭)")
    print("[빈 화면]", path)


# ─────────────── ② 모음 ───────────────
def old_tabs():
    """12-18 확정 목업(빈 지갑)의 빈 탭 여섯 — invest_new() 가 그린 것을 그대로 잘라 온다."""
    xs = re.findall(r'<div style="display:flex;flex-direction:column;justify-content:center;align-items:center;min-height:calc\(100svh - 280px\);.*?<img [^>]*></div>', MP.invest_new(), re.S)
    assert len(xs) == 6, len(xs)
    return dict(zip(("trade", "profit", "report", "news", "alert", "tax"), xs))


def phone(name, inner, title="", tabs=(), on="", note="", h=430, ok=None):
    """폰 틀 하나 — 제목 줄 · 탭 줄 · 내용. note = 틀 아래 설명, ok = True 규칙과 같음 · False 고칠 곳."""
    bar = f'<div style="padding:12px 14px 8px;font-size:18px;line-height:26px;font-weight:700;color:#111;">{title}</div>' if title else ""
    row = ('<div style="display:flex;gap:18px;padding:0 14px;border-bottom:1px solid #E2E8F0;overflow:hidden;white-space:nowrap;">' + "".join(
        f'<span style="padding:8px 0;font-size:16px;line-height:24px;{"font-weight:700;color:#111;box-shadow:inset 0 -2px 0 #111;" if t == on else f"color:{dk.NOTE};"}">{t}</span>' for t in tabs) + "</div>") if tabs else ""
    chip = "" if ok is None else (f'<span style="flex:none;font-size:13px;line-height:20px;padding:0 7px;border-radius:5px;{"background:#ECFDF5;color:#047857;" if ok else "background:#FFF7ED;color:#C2410C;"}">{"규칙과 같음" if ok else "고칠 곳"}</span>')
    inner = inner.replace(FULL, f"min-height:{h - 16}px;").replace("min-height:calc(100svh - 280px)", f"min-height:{h - 16}px")
    return (f'<div class="es-item"><div style="display:flex;align-items:center;gap:8px;margin:0 0 8px;"><b style="font-size:16px;line-height:24px;color:#111;">{name}</b>{chip}</div>'
            f'<div class="es-phone">{bar}{row}<div style="padding:8px 14px;">{inner}</div></div>'
            + (f'<p style="{MS.SMALL}margin:8px 0 0;word-break:keep-all;">{note}</p>' if note else "") + "</div>")


def grid(*xs):
    return '<div class="es-grid">' + "".join(xs) + "</div>"


def sub(t, d=""):
    return (f'<div style="margin:34px 0 14px;"><div style="font-size:20px;line-height:28px;font-weight:700;color:#111;">{t}</div>'
            + (f'<div style="font-size:15px;line-height:23px;color:{dk.NOTE};margin-top:2px;word-break:keep-all;">{d}</div>' if d else "") + "</div>")


INV, MY = ("자산", "거래", "수익", "성적표", "설정"), ("보유종목", "투자분석", "관심종목", "내가 쓴 글")
KO = {"trade": "거래", "profit": "수익", "report": "성적표"}


def tab_invest():
    now = MS.empty_card("아직 거래가 없습니다", "")
    three = lambda f, notes=("", "", ""): grid(*(phone(KO[k], f(k), "모의투자", INV, KO[k], n) for k, n in zip(KO, notes)))  # noqa: E731
    return (sub("버튼 없는 꼴", f'제목 한 줄 · 회색 설명 한 줄 · 그림. 가상 투자자 화면에도 같은 글을 씁니다. <a href="{LIVE}">실제 화면에서 눌러 보기 ›</a>')
            + three(lambda k: full(TWO[k], k), ("영수증을 든 상승이와 기록철 세 권을 쌓는 하락이 = 기록이 셋으로 나뉘어 쌓임", "새싹에 물을 주는 상승이와 달력을 든 하락이 = 아직 자라는 중", REP_NOTE or "빈 성적표를 든 상승이와 도장을 든 하락이 = 거래가 쌓이면 채워짐"))
            + sub("자산 탭 안의 자산 그래프", f'주문하고 첫 거래 전에 자산을 눌렀을 때. 회색 한 줄 대신 다른 탭과 같은 꼴. <a href="{FLOW}">실제 화면에서 눌러 보기 ›</a>')
            + grid(phone("바꾼 꼴", under(FLOW2, "flow"), "모의투자", ("미국", "한국", "자산", "현금"), "자산", FLOW_NOTE or "첫 점만 찍힌 그래프 판과 시계 = 다음 날부터 선이 이어짐", h=60),
                   phone("앞의 꼴", line("첫 거래 다음 날부터 그래프가 그려집니다."), "모의투자", ("미국", "한국", "자산", "현금"), "자산", h=60))
            + sub("지금 발행된 화면", "세 탭이 모두 같은 카드입니다.") + three(lambda k: now))


def tab_all(old):
    k = MYP.kit(True)[0]
    com = f'<div class="comments">{mc.empty_guide("첫 댓글을 남겨 보세요", "가볍게 한마디도 좋아요")}</div>'.replace('src="stickers/', f'src="{MP.CM}stickers/')
    com2 = f'<div class="comments">{mc.empty_guide("아직 쓴 댓글이 없습니다", "다른 회원의 글에 한마디 남겨 보세요")}</div>'.replace('src="stickers/', f'src="{MP.CM}stickers/')
    fav = MP.empty_screen("아직 담은 투자자가 없네요.<br>눈여겨보는 투자자를 담아 보세요!", "my_empty_fav", MP.orange_btn("관심 투자자 추가", FK.PLUS), center=True)
    lst = SL.empty_box("담은 종목이 없습니다", "종목을 검색해서 바로 담거나, 종목 페이지 제목 옆 ★ 를 누르면 여기에 모입니다.")
    first = MP.invest_first(["종목 찾아보기를 누르고 이름을 검색해 보세요.", "수량을 넣고 주문하면 장 마감 종가로 체결돼요."], "")
    big = lambda t, img, btn, href: (f'<a href="{href}" style="display:block;text-decoration:none;color:#111;text-align:center;margin:-8px -14px;"><img src="{img}" alt="" style="display:block;width:100%;height:auto;border-radius:0;">'  # noqa: E731
                                     f'<span style="display:block;padding:14px 14px 4px;font-size:22px;line-height:30px;font-weight:800;word-break:keep-all;">{t}</span>{btn}<span style="display:block;padding:12px 0 18px;{MS.SMALL}">전체 화면 보기 ›</span></a>')
    ob = lambda t: MP.orange_btn(t, "").replace("<a ", "<span ").replace("</a>", "</span>")  # noqa: E731
    return (
        sub("1. 탭 전체가 빈 화면")
        + grid(phone("MY · 관심종목", k["noWatch"], "MY", MY, "관심종목", "이 자리에서 검색해야 담을 수 있어 버튼을 둡니다.", ok=True),
               phone("MY · 내가 쓴 글 (로그인 전)", k["noPosts"], "MY", MY, "내가 쓴 글", "로그인해야 볼 수 있어 로그인 버튼을 둡니다.", ok=True),
               phone("MY · 투자분석", k["noReport"], "MY", MY, "투자분석", "그림은 12-29 새 그림. 글 꼴(제목 한 줄 + 회색 설명)과 버튼은 규칙에 맞출 곳입니다.", ok=False),
               phone("MY · 관심 투자자", fav, "MY", ("보유종목", "관심종목", "관심투자자"), "관심투자자", "그림은 12-29 새 그림. 이 자리에서 찾아야 담을 수 있어 버튼을 둡니다.", ok=True),
               phone("모의투자 · 자산", first, "모의투자", INV, "자산", "아래에 현금 카드가 이어져 가운데 맞춤은 하지 않습니다. 제목과 그림 사이가 다른 화면보다 15 넓습니다.", ok=False),
               phone("모의투자 · 거래 (12-18 목업)", old["trade"], "모의투자", INV, "거래", "규칙의 바탕이 된 꼴. 수익 · 성적표 · 뉴스 · 알림 · 세금도 같습니다.", ok=True),
               phone("종목 모아보기 · 관심", lst, "종목 모아보기", ("시가총액", "업종", "관심"), "관심", "그림이 없고 글자가 모두 회색입니다.", h=200, ok=False))
        + sub("2. 화면 안 한 칸이 빈 카드")
        + grid(phone("글 아래 댓글 0", com, h=80, ok=True), phone("내 댓글 0", com2, note="제목이 `~습니다` 로 끝납니다.", h=80, ok=False),
               phone("보유 종목 뉴스", k["noNews"], note="제목이 `~습니다` 로 끝납니다.", h=80, ok=False),
               phone("실적 발표 일정", k["noSched"], note="둘째 줄이 비어 있습니다.", h=80, ok=False),
               phone("모의투자 자료를 못 받음", MS.empty_card("지금은 불러오지 못했습니다", ""), note="빈 것이 아니라 오류인데 빈 화면과 똑같이 생겼습니다.", h=80, ok=False))
        + sub("3. 목록 안 한 부분이 빈 줄")
        + grid(*(phone(n, line(t), h=60, ok=True) for n, t in (("거래 탭 · 매도", "매도 기록이 없습니다."), ("수익 탭 · 기간", "이 기간에 판 종목이 없습니다."), ("종목 찾기", "찾는 종목이 없습니다."), ("이번 주 일정", "이번 주 주요 일정이 없습니다."))))
        + sub("4. 처음 온 사람에게 소개하는 화면", "빈 화면이 아니라 소개 화면이라 아래 규칙에서 뺍니다. 큰 그림 · 큰 제목 · 카드가 이어집니다.")
        + grid(phone("MY · 보유종목", big("나는 주식을 잘하고 있을까요?", MY_IMG.format("my_hero_farm"), ob("보유 종목 등록"), MP.EMPTY_PAGE), "MY", MY, "보유종목"),
               phone("모의투자 · 시작 전", big("가상의 10억원으로 실전처럼", MI_IMG.format("mi_start_full"), ob("10억원 받고 시작하기"), MP.INVEST_START), "모의투자"),
               phone("내 전망 시나리오", big("내 전망 시나리오 쓰기", MY_IMG.format(MP.FC_HERO[0]) if "/" not in MP.FC_HERO[0] else MP.FC_HERO[0], ob("내 전망 시나리오 쓰기"), MP.FC_PAGE_EMPTY), "MY")))


def tab_rule():
    card = MS.empty_card
    li = lambda *xs: '<ul style="margin:0 0 14px;padding:0;">' + "".join(dk.dot_li(x, margin="0 0 8px") for x in xs) + "</ul>"  # noqa: E731
    retry = (f'<div style="text-align:center;padding:24px 0;"><div style="font-size:16px;line-height:24px;color:#111;">지금은 불러오지 못했습니다</div>'
             f'<span role="button" style="{MS.WHITE_BTN}display:inline-flex;margin:12px 0 0;padding-left:18px;padding-right:18px;">다시 불러오기</span></div>')
    return (sub("먼저 어디가 비었는지로 고른다")
            + grid(phone("1. 탭 전체가 비었다", full(TWO["trade"], "trade"), "모의투자", INV, "거래", "화면 가운데 · 제목 한 줄 · 회색 설명 한 줄 · 그림 · 버튼 없음"),
                   '<div class="es-item" style="display:flex;flex-direction:column;gap:22px;">'
                   + phone("2. 화면 안 한 칸이 비었다", card("보유 종목 뉴스가 없습니다", "최근 7일 기준입니다"), note="작은 카드 · 캐릭터 56 · 두 줄", h=80)
                   + phone("3. 목록 안 한 부분이 비었다", line("이 기간에 판 종목이 없습니다."), note="회색 한 줄 · 그림과 버튼 없음", h=60)
                   + phone("4. 불러오지 못했다", retry, note="빈 화면과 다른 꼴 · 캐릭터 없음 · 다시 불러오기", h=100) + "</div>")
            + sub("글") + li("첫 줄은 지금 없는 것, 둘째 줄은 무엇을 하면 채워지는지 씁니다.", "모두 `~습니다` 로 씁니다.", "제목은 18 보통 굵기 검정, 설명은 15 회색. 0원 · 0% · 빈 표는 보이지 않습니다.")
            + sub("그림") + li("글에 나온 일을 하는 상승이와 하락이. 같은 그림을 두 탭에 쓰지 않습니다.", "흰 바탕 · 원래 비율 그대로 · 캐릭터 키가 화면마다 같아 보이게(그림 높이 108).", "설명 아래 27.")
            + sub("버튼") + li("탭 전체가 빈 화면에는 버튼을 두지 않습니다.", "카드 아래 하위 탭(모의투자 자산 그래프)도 같은 꼴이고, 화면 가운데 대신 위아래 44 를 띄웁니다.", "예외는 그 자리에서 검색하거나 로그인해야만 채울 수 있는 화면(MY 관심종목 · 관심투자자 · 내가 쓴 글)뿐입니다.", "매수 | 매도 스위치와 기간 버튼은 첫 거래 뒤부터 보입니다.")
            + sub("규칙으로 맞추면", "지금 어긋난 화면을 1번 꼴로 바꾼 모습.")
            + grid(phone("종목 모아보기 · 관심", full(("담은 종목이 없습니다", "종목 페이지 제목 옆 ★ 를 누르면 여기에 모입니다"), "watch"), "종목 모아보기", ("시가총액", "업종", "관심"), "관심"),
                   phone("MY · 투자분석", full(("아직 투자 분석이 없습니다", "보유 종목을 사고팔면 여기에 정리됩니다"), "report"), "MY", MY, "투자분석", "성적표와 같은 내용이라 같은 그림." + (" " + REP_NOTE if REP_NOTE else "")),
                   phone("알림", full(("아직 알림이 없습니다", "체결되면 여기에 알려 드립니다"), "alert"), "알림")))


CSS = ("<style>.es-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:26px 18px;align-items:start;}.es-item{min-width:0;}"
       ".es-phone{border:1px solid #CBD5E1;border-radius:16px;overflow:hidden;background:#fff;}</style>")


def main():
    live()
    flow()
    old = old_tabs()
    body = (mc.CSS + CSS + '<span data-lead="1" hidden></span>' + dk.section("모의투자 세 탭", tab_invest(), tab="모의투자", one_line=True)
            + dk.section("빈 화면 모음", tab_all(old), tab="모음", one_line=True) + dk.section("공통 규칙", tab_rule(), tab="공통 규칙", one_line=True))
    body = re.sub(r"`([^`<]+)`", r"‘\1’", body)
    print("[빈 화면]", dk.write_mock(dk.WRAP_OPEN + body + dk.WRAP_CLOSE, os.path.join(OUT, ALL), "빈 화면 모음 · 공통 규칙"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
