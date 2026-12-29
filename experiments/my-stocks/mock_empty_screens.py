"""빈 화면 모음 · 공통 규칙 목업 — 여러 화면의 빈 꼴을 실제 부품 그대로 모으고, 확정한 규칙(12-29)을 한 장에서 본다.

    python experiments/my-stocks/mock_empty_screens.py   → output/mock_empty-screens.html (탭 셋: 모의투자 · 모음 · 공통 규칙)

공통 꼴 = mock_my_page.empty_tab, 모의투자의 글 = publish_invest_page.NONE. 눌러 보는 실제 화면 = publish_invest_page.py --mock 이 만드는 mock_invest-live-empty · -wait.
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

OUT, LIVE, ALL = PI.OUT, "mock_invest-live-empty.html", "mock_empty-screens.html"
FLOW = "mock_invest-live-wait.html"
MI_IMG, MY_IMG = MP.MI_IMG, MP.MY_IMG
FULL = "min-height:calc(100svh - 280px);"
MI = lambda n: MI_IMG.format("mi_empty_" + n)  # noqa: E731
TWO = {n: (t, s) for n, t, s in PI.NONE}


def full(lines, src):
    """규칙 1번 꼴 — 탭 전체가 빔."""
    return MP.empty_tab(*lines, src)


def line(t, pad=24):
    """규칙 3번 꼴 — 목록 안 한 부분만 빔: 회색 한 줄."""
    return f'<p style="{MS.SMALL}margin:0;padding:{pad}px 0;text-align:center;">{t}</p>'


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
            + three(lambda k: full(TWO[k], MI(k)), ("영수증을 든 상승이와 기록철 세 권을 쌓는 하락이 = 기록이 셋으로 나뉘어 쌓임", "새싹에 물을 주는 상승이와 달력을 든 하락이 = 아직 자라는 중", "빈 성적표를 든 상승이와 도장을 든 하락이 = 거래가 쌓이면 채워짐"))
            + sub("자산 탭 안의 자산 그래프", f'주문하고 첫 거래 전에 자산을 눌렀을 때. 회색 한 줄 대신 다른 탭과 같은 꼴. <a href="{FLOW}">실제 화면에서 눌러 보기 ›</a>')
            + grid(phone("바꾼 꼴", MP.empty_tab(*TWO["flow"], MI("flow"), under=True), "모의투자", ("미국", "한국", "자산", "현금"), "자산", "첫 점만 찍힌 그래프 판과 시계 = 다음 날부터 선이 이어짐", h=60),
                   phone("앞의 꼴", line("첫 거래 다음 날부터 그래프가 그려집니다."), "모의투자", ("미국", "한국", "자산", "현금"), "자산", h=60))
            + sub("12-29 앞의 화면", "세 탭이 모두 같은 카드였습니다.") + three(lambda k: now))


def tab_all(old):
    k = MYP.kit(True)[0]
    com = f'<div class="comments">{mc.empty_guide("첫 댓글을 남겨 보세요", "가볍게 한마디도 좋아요")}</div>'.replace('src="stickers/', f'src="{MP.CM}stickers/')
    com2 = f'<div class="comments">{mc.empty_guide("아직 쓴 댓글이 없습니다", "다른 회원의 글에 한마디 남겨 보세요")}</div>'.replace('src="stickers/', f'src="{MP.CM}stickers/')
    fav = MP.empty_screen("아직 담은 투자자가 없네요.<br>눈여겨보는 투자자를 담아 보세요!", "my_empty_fav", MP.orange_btn("관심 투자자 추가", FK.PLUS), center=True)
    lst = MP.empty_tab("담은 종목이 없습니다", '종목 페이지 제목 옆 <span style="color:#F5B400;">★</span> 를 누르면 여기에 모입니다', MY_IMG.format("my_empty_watch"), under=True)
    first = MP.invest_first(["종목 찾아보기를 누르고 이름을 검색해 보세요.", "수량을 넣고 주문하면 장 마감 종가로 체결돼요."], "")
    big = lambda t, img, btn, href: (f'<a href="{href}" style="display:block;text-decoration:none;color:#111;text-align:center;margin:-8px -14px;"><img src="{img}" alt="" style="display:block;width:100%;height:auto;border-radius:0;">'  # noqa: E731
                                     f'<span style="display:block;padding:14px 14px 4px;font-size:22px;line-height:30px;font-weight:800;word-break:keep-all;">{t}</span>{btn}<span style="display:block;padding:12px 0 18px;{MS.SMALL}">전체 화면 보기 ›</span></a>')
    ob = lambda t: MP.orange_btn(t, "").replace("<a ", "<span ").replace("</a>", "</span>")  # noqa: E731
    return (
        sub("1. 탭 전체가 빈 화면")
        + grid(phone("MY · 관심종목", k["noWatch"], "MY", MY, "관심종목", "이 자리에서 검색해야 담을 수 있어 버튼을 둡니다.", ok=True),
               phone("MY · 내가 쓴 글 (로그인 전)", k["noPosts"], "MY", MY, "내가 쓴 글", "로그인해야 볼 수 있어 로그인 버튼을 둡니다.", ok=True),
               phone("MY · 투자분석", k["noReport"], "MY", MY, "투자분석", "12-29 규칙대로 바꿈.", ok=True),
               phone("MY · 관심 투자자", fav, "MY", ("보유종목", "관심종목", "관심투자자"), "관심투자자", "그림은 12-29 새 그림. 이 자리에서 찾아야 담을 수 있어 버튼을 둡니다.", ok=True),
               phone("모의투자 · 자산", first, "모의투자", INV, "자산", "아래에 현금 카드가 이어져 가운데 맞춤은 하지 않습니다. 제목과 그림 사이가 다른 화면보다 15 넓습니다.", ok=False),
               phone("모의투자 · 거래 (12-18 목업)", old["trade"], "모의투자", INV, "거래", "규칙의 바탕이 된 꼴. 수익 · 성적표 · 뉴스 · 알림 · 세금도 같습니다.", ok=True),
               phone("종목 모아보기 · 관심", lst, "종목 모아보기", ("시가총액", "업종", "관심"), "관심", "12-29 규칙대로 바꿈. 아래에 최근 본 종목이 이어져 위아래 44.", h=200, ok=True))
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
            + grid(phone("1. 탭 전체가 비었다", full(TWO["trade"], MI("trade")), "모의투자", INV, "거래", "화면 가운데 · 제목 한 줄 · 회색 설명 한 줄 · 그림 · 버튼 없음"),
                   '<div class="es-item" style="display:flex;flex-direction:column;gap:22px;">'
                   + phone("2. 화면 안 한 칸이 비었다", card("보유 종목 뉴스가 없습니다", "최근 7일 기준입니다"), note="작은 카드 · 캐릭터 56 · 두 줄", h=80)
                   + phone("3. 목록 안 한 부분이 비었다", line("이 기간에 판 종목이 없습니다."), note="회색 한 줄 · 그림과 버튼 없음", h=60)
                   + phone("4. 불러오지 못했다", retry, note="빈 화면과 다른 꼴 · 캐릭터 없음 · 다시 불러오기", h=100) + "</div>")
            + sub("글") + li("첫 줄은 지금 없는 것, 둘째 줄은 무엇을 하면 채워지는지 씁니다.", "모두 `~습니다` 로 씁니다.", "제목은 18 보통 굵기 검정, 설명은 15 회색. 0원 · 0% · 빈 표는 보이지 않습니다.")
            + sub("그림") + li("글에 나온 일을 하는 상승이와 하락이. 같은 그림을 두 탭에 쓰지 않습니다.", "흰 바탕 · 원래 비율 그대로 · 캐릭터 키가 화면마다 같아 보이게(그림 높이 108).", "설명 아래 27.")
            + sub("버튼") + li("탭 전체가 빈 화면에는 버튼을 두지 않습니다.", "카드 아래 하위 탭(모의투자 자산 그래프)도 같은 꼴이고, 화면 가운데 대신 위아래 44 를 띄웁니다.", "예외는 그 자리에서 검색하거나 로그인해야만 채울 수 있는 화면(MY 관심종목 · 관심투자자 · 내가 쓴 글)뿐입니다.", "매수 | 매도 스위치와 기간 버튼은 첫 거래 뒤부터 보입니다.")
            + sub("규칙으로 맞춘 화면", "1번 꼴로 바꾼 모습.")
            + grid(phone("종목 모아보기 · 관심", full(("담은 종목이 없습니다", "종목 페이지 제목 옆 ★ 를 누르면 여기에 모입니다"), MY_IMG.format("my_empty_watch")), "종목 모아보기", ("시가총액", "업종", "관심"), "관심"),
                   phone("MY · 투자분석", full(MP.NO_REPORT, MY_IMG.format("my_empty_report")), "MY", MY, "투자분석", "성적표와 같은 내용이라 같은 그림."),
                   phone("알림", full(("아직 알림이 없습니다", "체결되면 여기에 알려 드립니다"), MI("alert")), "알림")))


CSS = ("<style>.es-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:26px 18px;align-items:start;}.es-item{min-width:0;}"
       ".es-phone{border:1px solid #CBD5E1;border-radius:16px;overflow:hidden;background:#fff;}</style>")


def main():
    old = old_tabs()
    body = (mc.CSS + CSS + '<span data-lead="1" hidden></span>' + dk.section("모의투자 세 탭", tab_invest(), tab="모의투자", one_line=True)
            + dk.section("빈 화면 모음", tab_all(old), tab="모음", one_line=True) + dk.section("공통 규칙", tab_rule(), tab="공통 규칙", one_line=True))
    body = re.sub(r"`([^`<]+)`", r"‘\1’", body)
    print("[빈 화면]", dk.write_mock(dk.WRAP_OPEN + body + dk.WRAP_CLOSE, os.path.join(OUT, ALL), "빈 화면 모음 · 공통 규칙"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
