"""토론 모아보기 목업 — 하단 메뉴 `토론` 칸이 여는 화면. 여러 곳(시황 · 리포트 · 종목 · 핫이슈 · 증시 전망 · 기사)에 달린 댓글을 한 목록으로.

  output/mock_board.html        회원 — 연필 = 글쓰기 · 제목 위 `토론방을 선택해 주세요` → 방 고르기 알림창
  output/mock_board-guest.html  로그인 전 — 연필 · 좋아요 · 점 세 개 = 로그인 창

화면 = 확정된 댓글 보기(mock_comments.comment_page)와 같은 부품: 제목 줄(`토론방`) → 자리 거르기 줄 → 최신 글 카드(좌우로 넘어감 · 점) → 구분선 → 글 칸 목록(처음 5 · 10개씩 더 보기) → 금융감독원 신고 띠.
글 칸 = 댓글 보기 글 칸(mock_comments.item) + 맨 위 꼬리표 = 어디에 달린 댓글(누르면 그 글의 댓글 보기).
실제는 고정 페이지 하나(/p/board.html)가 board.newfact.app/v1/feed/{자리}.json 을 읽어 그린다(앱도 같은 파일). 순서 = 쓴 시각 최신순.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(EXP, "mock-invest"))
import design_kit as dk  # noqa: E402
import mock_comments as mc  # noqa: E402
import mock_invest as mi  # noqa: E402
sys.path.insert(0, os.path.join(EXP, "home-split"))
import mock_menu as MM  # noqa: E402  — 둥근 국기(전체 메뉴 FLAG_KR · FLAG_US)

esc = mc.esc
SHOW, STEP = 5, 10   # 더 보기 규칙(dk.more_list) — 처음 5 · 누를 때마다 10

_SV = '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" stroke-width="{w}">{g}</svg>'
_flag = lambda m: (MM.FLAG_US if m == "us" else MM.FLAG_KR).replace("mf-us", "bd-us").replace('class="mf"', 'width="24" height="24"', 1)
# 위쪽 탭 = 토론방 — (열쇠, 이름, 아이콘). 탭 글자 = 이름 / 토론방 두 줄. 아이콘 = 국기 · 테마 하단 메뉴 아이콘 · 디자인 키트 신문


def _box(vb, w, g, bg):
    """증시 전망 페이지 제목 아이콘 꼴 = 색 면 둥근 네모 + 흰 그림(그림 = 상자의 2/3) — 상자 23 · 그림 15(모서리 5).
    색 = 방마다 다르게, 테마에 이미 있는 기능 색: 종목 #6D28D9(홈 시총 TOP 10) · 핫이슈 #E8710A · 증시전망 #0E7490 · 뉴스 #475569(홈 주요 뉴스)."""
    return (f'<span class="bd-box" style="background:{bg};"><svg viewBox="0 0 {vb} {vb}" width="15" height="15" fill="none" stroke="currentColor" stroke-width="{w}" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{g}</svg></span>')


# 위쪽 탭 = 토론방 — (열쇠, 이름, 아이콘). 탭 글자 = 이름 / 토론방 두 줄. 전체 = 아이콘 없음 · 한국 · 미국 = 둥근 국기 · 나머지 = 증시 전망 아이콘 꼴
ROOMS = [("all", "전체", ""),
         ("board", "자유", _box(24, 2.2, mi.ICON["board"], "#1F2937")),   # 12-23 사용자: 토론방에서 쓴 글 = 토론방 글(어느 글에도 붙지 않음) — 탭 이름 `자유 / 토론방`
         ("kr", "한국증시", _flag("kr")), ("us", "미국증시", _flag("us")),
         ("stock", "종목", _box(24, 2.4, "<path d='M4 20h16'/><path d='M7.5 16v-5M12 16V6M16.5 16v-8'/>", "#6D28D9")),
         ("issue", "핫이슈", _box(24, 2.2, mi.ICON["hot"], "#E8710A")),
         ("forecast", "증시전망", _box(16, 1.6, '<path d="M8 2v12M4.5 14h7"/><path d="M2.5 5h11"/><path d="M4 5 2 9.5h4L4 5zM12 5l-2 4.5h4L12 5z"/>', "#0E7490")),   # 증시 전망 페이지 제목 아이콘 그대로
         ("news", "뉴스", _box(16, 1.6, dk.ICON_GLYPHS["news"], "#475569")),
         ("study", "주식공부", _box(24, 2.2, "<path d='M2.5 9.5L12 5l9.5 4.5L12 14z'/><path d='M6.5 11.5v4.5c0 1.3 2.5 2.5 5.5 2.5s5.5-1.2 5.5-2.5v-4.5'/><path d='M21.5 9.5v5'/>", "#48427F"))]   # 전체 메뉴 `주식 공부` 그림 · 색 = 주식 공부 배너 바탕
ROOM_NAME = {k: n for k, n, _ in ROOMS}
# 댓글이 달린 곳 — (자리, 글 이름, 그 글의 댓글 보기). 라벨 = 종목 이름 · 핫이슈 제목 · 증시 전망 제목 · 뉴스 제목(길면 …), 한국 · 미국 증시 글 = 라벨 없음
WHERE = {
    "board": ("board", "토론방", "mock_board.html"),
    "story": ("kr", "11.27 증시 시황", "mock_comments_page.html"),
    "report": ("kr", "11.27 한국 증시 리포트", "mock_comments_page-report.html"),
    "us": ("us", "11.27 미국 증시 리포트", "mock_comments_page-report-us.html"),
    "stock": ("stock", "SK하이닉스", "mock_comments_page-stock.html"),
    "issue": ("issue", "젠슨 황 사임, 엔비디아는 수습되나?", "mock_comments_page-issue.html"),
    "forecast": ("forecast", "S&P 500 급락, 반등할까 더 빠질까?", "mock_comments_page-forecast.html"),
    "article": ("news", "크래프톤, 자체 개발 거대언어모델 정식 출시", "mock_comments_page-article.html"),
    "study": ("study", "주식이 뭔가요? 주가는 왜 날마다 바뀌나요?", "mock_comments_page-article.html"),
}


def tag_text(src):
    """라벨 글자 — 그 글의 이름(종목 이름 · 핫이슈 제목 · 증시 전망 제목 · 뉴스 제목). 한국 · 미국 증시 글 = 방 이름(한국증시 · 미국증시, 전체 방에서만 보임)."""
    room, label, _ = WHERE[src]
    return "토론방" if room == "board" else ROOM_NAME[room] if room in ("kr", "us") else label
US_CMTS = [   # 미국 증시 리포트 댓글 예시(댓글 보기 목업은 0개라 여기서만)
    ("새벽장지기", "11.27 07:48", "나스닥만 하락한 밤이었네요", "기술주가 빠지고 다른 업종은 버틴 날이라 지수마다 달랐습니다.", "", []),
    ("달러모으기", "11.27 07:31", "환율도 같이 봐야겠어요", "밤사이 달러가 강해져서 원화로 바꾸면 차이가 더 났습니다[:mid_think:]", "", []),
]
STUDY_CMTS = [   # 주식 공부 글 댓글 예시(댓글 보기 목업에는 없어 여기서만)
    ("새내기투자", "11.27 09:12", "주가가 왜 바뀌는지 이제 알겠어요", "사려는 사람과 팔려는 사람이 만나는 값이라는 설명이 쉬웠습니다.", "", []),
    ("천천히가자", "11.26 21:40", "다음 편도 기다립니다", "그림으로 보니 처음 보는 말도 덜 어렵네요[:mid_think:]", "", []),
]
BOARD_CMTS = [   # 토론방에서 바로 쓴 글 예시 — 하나는 종목을 붙임(쓴 날 종가)
    ("연말정리중", "11.27 10:05", "올해 마지막 주 다들 어떻게 하세요?", "배당 받을 종목만 남기고 나머지는 조금씩 줄이는 중입니다[:mid_think:]", "", []),
    ("반도체덕후", "11.26 20:31", "하이닉스 오늘 다시 담았습니다", "사흘 빠진 뒤라 조금만 더 샀어요. 길게 보려고 합니다.", "000660", []),
]
SOURCES = [("board", BOARD_CMTS), ("story", mc.STORY_CMTS), ("report", mc.REPORT_CMTS), ("us", US_CMTS), ("stock", mc.STOCK_CMTS),
           ("issue", mc.ISSUE_CMTS), ("forecast", mc.FORECAST_CMTS), ("article", mc.ARTICLE_CMTS), ("study", STUDY_CMTS)]
TOTAL = {"board": 12, "kr": mc.STORY_TOTAL + mc.REPORT_TOTAL, "us": 41, "stock": mc.STOCK_TOTAL, "issue": mc.ISSUE_TOTAL,
         "forecast": mc.FORECAST_TOTAL, "news": mc.ARTICLE_TOTAL, "study": 24}   # 목업 댓글 수 — 자리마다 그 종류 글 전부의 합
TOTAL["all"] = sum(TOTAL.values())


def when_key(w):
    """`11.27 15:21` → 정렬 열쇠(월 · 일 · 시 · 분)."""
    return tuple(int(x) for x in re.findall(r"\d+", w))


def feed():
    """모든 곳의 댓글을 한 줄로 — 쓴 시각 최신순.
    목업: 예시 댓글은 곳마다 시각이 몰려 있어(리포트 16시대 · 기사 11시대 …) 곳마다 차례로 섞고 시각을 7분씩 다시 매긴다(실서비스 = 쓴 시각 그대로)."""
    srcs = [(src, sorted(cs, key=lambda c: when_key(c[1]), reverse=True)) for src, cs in SOURCES]
    mixed = [(src, cs[i]) for i in range(max(len(cs) for _, cs in srcs)) for src, cs in srcs if i < len(cs)]
    t = 17 * 60 + 5
    out = []
    for src, c in mixed:
        out.append((src, (c[0], f"11.27 {t // 60:02d}:{t % 60:02d}") + tuple(c[2:])))
        t -= 7
    return out


def row(k, src, c, member):
    """댓글 보기 글 칸 그대로 + 이름 줄 아래 · 제목 바로 위 라벨(그 글의 이름, 누르면 그 글의 댓글 보기). 라벨은 제목과 같은 왼쪽 선."""
    room, label, href = WHERE[src]
    link = "mock_comments_thread.html" if member else "mock_comments_thread-guest.html"
    li = mc.item(c, member, f"f{k}", link)
    t = tag_text(src)
    tag = f'<a class="bd-tag{" bd-tag-room" if room in ("kr", "us") else ""}" href="{href}" aria-label="{esc(label)} 댓글 보기">{esc(t)}</a>'   # 회색 면 라벨 · 글자 = 뉴스 라벨 14px · 길면 …
    return li.replace('<li class="cv-item">', f'<li class="cv-item" data-room="{room}">', 1).replace('<a class="cv-main"', tag + '<a class="cv-main"', 1)


def rooms(joined=True):
    """위쪽 탭 = 외곽선 탭(콘텐츠 탭 테두리 1.5 · 고른 칸 = 검정 테두리 굵게), 칸마다 아이콘 + 두 줄(`한국증시` / `토론방`). 넘치면 옆으로 밀림."""
    return (f'<div class="bd-rooms{" bd-joined" if joined else ""}" role="tablist" aria-label="토론방">'
            + "".join(f'<button class="bd-room" type="button" role="tab" data-room-pick="{k}" aria-selected="{str(k == "all").lower()}">'
                      + (f'<span class="bd-ico">{ico}</span>' if ico else "") + f'<span class="bd-nm">{n}<small>토론방</small></span></button>' for k, n, ico in ROOMS)
            + '</div>')


def recent():
    """탭 아래 카드 — 글 아래 댓글 카드(mc.cards_block) 그대로: 3개 · 좌우로 밀기 · 저절로 넘어감 · 점. 방마다 한 묶음, 고른 탭의 것만 보임.
    순서 = 반응(좋아요 + 답글 수) 많은 순, 같으면 최신 — 반응이 하나도 없으면 최신 글이 그대로 앞에 온다."""
    f = feed()
    out = ""
    score = lambda c: mc.counts(c[0] + c[2])[0] + mc.rcount(c[0] + c[2])
    for k, _, _ in ROOMS:
        cs = sorted([c for src, c in f if k == "all" or WHERE[src][0] == k], key=score, reverse=True)
        out += mc.cards_block(cs, "mock_comments_thread.html").replace("<div data-cc", f'<div data-rc="{k}"{"" if k == "all" else " hidden"} data-cc', 1)
    return f'<div class="bd-recent">{out}</div><div class="bd-line"></div>'   # 카드 아래 = 탭 아래 구분선


CSS = """<style>
/* 위쪽 탭 = 외곽선 탭(콘텐츠 탭 mock_my_page.CONTENT_CSS 값: 테두리 1.5 #E2E8F0 · 고른 칸 = 검정 테두리 · 굵게), 칸 = 아이콘 + 두 줄 */
.bd-rooms{display:flex;gap:6px;margin:4px -14px 0;padding:0 14px;overflow-x:auto;scrollbar-width:none;}
.bd-rooms::-webkit-scrollbar{display:none;}
body:has(.bd-rooms) .pr-sticky{border-bottom:0;}   /* 제목 줄 아래 구분선 뺌 — 구분선은 탭 아래로 */
.bd-recent .cc-track{margin-top:12px;}
.bd-line{margin:14px 0 0;border-top:1px solid #E2E8F0;}
.bd-room{flex:none;display:flex;align-items:center;gap:8px;margin:0;padding:8px 14px 8px 10px;border:1.5px solid #E2E8F0;border-radius:10px;background:#fff;font:inherit;color:#4B5563;text-align:left;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.bd-room[aria-selected="true"]{border-color:#111;color:#111;}
.bd-room[aria-selected="true"] .bd-nm small{font-weight:400;}
.bd-ico{flex:none;display:flex;width:23px;height:23px;}   /* 아이콘 = 24 의 약 95% → 정수 23 */
.bd-ico>svg{width:23px;height:23px;}
.bd-box{display:flex;align-items:center;justify-content:center;width:23px;height:23px;border-radius:5px;color:#fff;}
.bd-room:not(:has(.bd-ico)){padding-left:14px;}
/* 탭 = 붙은 테두리 탭(12-23 사용자 확정, 콘텐츠 탭 mock_my_page.CONTENT_CSS 꼴) — 칸이 한 테두리로 붙고 칸 사이는 구분선 하나, 끝 칸만 둥글게 · 고른 칸 = 검정 테두리 */
.bd-joined{gap:0;}
.bd-joined .bd-room{position:relative;border-radius:0;padding-left:13px;padding-right:17px;}   /* 칸 안 좌우 여백 = 떨어진 탭보다 3씩 더 */
.bd-joined .bd-room:not(:has(.bd-ico)){padding-left:17px;}
.bd-joined .bd-room+.bd-room{margin-left:-1.5px;}
.bd-joined .bd-room:first-child{border-radius:7px 0 0 7px;}
.bd-joined .bd-room:last-child{border-radius:0 7px 7px 0;}
.bd-joined .bd-room[aria-selected="true"]{z-index:1;}
.bd-nm{display:block;font-size:14px;line-height:20px;font-weight:700;white-space:nowrap;}
.bd-nm small{display:block;font-size:12px;line-height:16px;font-weight:400;color:#6B7280;}   /* 둘째 줄 `토론방` = 작게 */
/* 라벨 = 그 글의 이름(뉴스 라벨 꼴) — 이름 줄 아래 · 제목 바로 위, 제목과 같은 왼쪽 선(31). 한 줄, 길면 … · 누르면 그 글의 댓글 보기 */
.comments .cv-list .bd-tag + .cv-main .cv-title{margin-top:6px;}
/* 한국증시 · 미국증시 라벨 = 전체 방에서만(그 방 안에서는 다 같은 곳이라 뺌) — 뺐을 때 제목 여백은 라벨 없는 글과 같게 */
.comments .bd-list:not([data-cur="all"]) .bd-tag-room{display:none;}
.comments .bd-list:not([data-cur="all"]) .bd-tag-room + .cv-main .cv-title{margin-top:1px;}   /* 라벨 ~ 제목 = 6(cv-main 2 와 겹쳐 큰 값 하나) — 이름 줄 ~ 라벨 4 */
.comments .bd-tag{display:block;width:fit-content;max-width:calc(100% - 31px);box-sizing:border-box;overflow:hidden;text-overflow:ellipsis;margin:4px 0 0 31px;padding:4px 6px 3px;border-radius:4px;background:#F3F4F6;font-size:14px;line-height:1;font-weight:400;color:#4B5563;text-decoration:none;white-space:nowrap;}   /* 회색 면 라벨(외곽선 없음, 내 프로필 `어느 글` 라벨 색) · 글자 = 뉴스 라벨 dk.pill 14px */
.cc-page.bd-page{margin-top:0;}
/* 한 댓글 화면(토론방에서 연 이슈 · 전망 · 뉴스 · 주식 공부 댓글) = 댓글 제목 위 같은 라벨에 그 글 이름 — 이름 줄 ~ 라벨 14 · 라벨 ~ 제목 6, 왼쪽 선 = 제목 */
.comments .bd-tag.cv-plabel{margin:14px 0 0;max-width:100%;}
.comments .cv-plabel + .cv-ptitle{margin-top:6px;}
.cv-item[hidden]{display:none;}
.comments .bd-list > .cv-item.bd-first{border-top:0;}
.bd-where .cv-sym-row small{margin-left:auto;padding-left:12px;font-size:13px;line-height:19px;color:#6B7280;white-space:nowrap;}
.bd-where .cv-sym-row .bd-logo{flex:none;margin-right:8px;}
.bd-where-h{margin:14px 0 6px;font-size:13px;line-height:19px;font-weight:700;color:#6B7280;}
</style>"""


# 12-23 사용자: 연필 = 글쓰기 화면을 바로 연다. 제목 위 칸 = 처음부터 `토론방`(토론방 글) — 고르고 싶은 사람만 눌러 다른 곳에 붙인다(필수 아님).
# 고르기 = 캐릭터 알림창(방 8개 2열) → 한국 · 미국 증시 = 리포트 · 시황 중 하나 / 핫이슈 · 증시 전망 · 주식 공부 = 그 글 목록 / 종목 = 종목 찾기 / 뉴스 = 가장 최근 뉴스 글.
SUB = {"kr": [("11.27 한국 증시 리포트", "리포트"), ("11.27 증시 시황", "시황")],
       "us": [("11.27 미국 증시 리포트", "리포트"), ("11.27 미국 증시 시황", "시황")],
       "issue": [(WHERE["issue"][1], "진행 중"), ("관세, 다시 오르나?", "진행 중"), ("반도체 수출 통제, 넓어지나?", "진행 중")],
       "forecast": [(WHERE["forecast"][1], "11.26"), ("엔비디아 급등, 조정 올까 더 오를까?", "11.24"), ("테슬라 급락, 반등할까 더 빠질까?", "11.21")],
       "study": [(WHERE["study"][1], "기초 1"), ("차트의 선과 지표는 무엇을 알려 주나요?", "기초 11"), ("실적이 좋다는데 왜 주가는 떨어질까?", "오해 1")]}
LINK = {"news": WHERE["article"][1]}   # 뉴스 = 고르지 않고 가장 최근 뉴스 글
PICK_CSS = """<style>
.bd-wroom{display:flex;align-items:center;gap:8px;width:100%;box-sizing:border-box;height:50px;margin:0 0 8px;padding:0 10px 0 12px;background:#fff;border:1px solid #E2E8F0;border-radius:8px;font:inherit;font-size:16px;line-height:26px;color:#111;font-weight:700;text-align:left;cursor:pointer;}
.bd-wroom .bd-wroom-t{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.bd-wroom svg.bd-chev{flex:none;width:16px;height:16px;color:#9CA3AF;}
.bd-wroom + .cv-where{margin:-2px 0 10px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}   /* 붙을 글 = 칸 바로 아래 한 줄 · 길면 … (토론방이면 없음) */
.cv-tdlg .bd-pick{flex:0 0 100%;display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:28px;}   /* 방 = 2열, 탭과 같은 아이콘 · 이름 */
.bd-pick .bd-room{width:100%;min-width:0;padding:10px;justify-content:flex-start;}
.bd-pick .bd-room[aria-pressed="true"]{border-color:#111;}
.bd-pick .bd-nm{font-size:15px;}
</style>"""
CHEV = '<svg class="bd-chev" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3.5L10.5 8 6 12.5"/></svg>'


def room_field():
    """글쓰기 화면 제목 위 = 쓸 곳 칸(처음 = 토론방) + 붙을 글 한 줄(다른 곳을 골랐을 때만)."""
    ico = dict((k, i) for k, _, i in ROOMS)["board"]
    return (f'<button class="bd-wroom" type="button" data-wroom aria-haspopup="dialog" aria-label="쓸 곳 바꾸기"><span class="bd-ico" data-wroom-ico>{ico}</span>'
            f'<span class="bd-wroom-t" data-wroom-t>토론방</span>{CHEV}</button><p class="cv-where" data-wroom-link hidden></p>')


def room_pick():
    """쓸 곳 고르기 = 로그인 창과 같은 알림창(상승이 태블릿 + 문장) 아래 방 8개 2열(토론방이 처음 고른 칸)."""
    btns = "".join(f'<button class="bd-room" type="button" data-pick="{k}" data-name="{esc("토론방" if k == "board" else n)}" data-link="{esc(LINK.get(k, ""))}" aria-pressed="{str(k == "board").lower()}">'
                   f'<span class="bd-ico">{ico}</span><span class="bd-nm">{esc("토론방" if k == "board" else n)}</span></button>'
                   for k, n, ico in ROOMS if k != "all")
    return ('<div class="cv-tdlg-wrap" data-win="room" hidden><div class="cv-toast cv-tdlg tdv-mid tbA is-in ta-c" role="dialog" aria-modal="true" aria-label="토론방 선택">'
            '<span class="tc"><img src="stickers/c_up_tablet.webp" alt="" data-k="up_tablet" width="80" height="80" style="width:80px;height:80px;"></span>'
            f'<span class="tt">글을 쓸 토론방을<br>선택해 주세요.</span><div class="bd-pick">{btns}</div></div></div>')


def sub_wins():
    """방 다음 고르기 — 한국 · 미국 증시(리포트 · 시황) · 핫이슈 · 증시 전망 · 주식 공부(그 글 목록). 고른 줄 = 그 글에 붙는다."""
    out = ""
    for k, rows in SUB.items():
        body = "".join(f'<button class="cv-sym-row" type="button" data-where="{esc(t)}">{esc(t)}<small>{esc(sm)}</small></button>' for t, sm in rows)
        out += mc.win("sub-" + k, ROOM_NAME[k], body, "bd-where")
    return out


def stock_win():
    """종목 방을 골랐을 때 = 어느 종목인지 찾기(종목 칸에 붙는다)."""
    syms = "".join(f'<button class="cv-sym-row" type="button" data-where="{esc(v[0])}" data-symrow="{esc(v[0])} {k}">'
                   f'<span class="bd-logo">{dk.name_logo(k + ".KS" if k.isdigit() else k, v[0], 24)}</span>{esc(v[0])}<small>{esc(v[1])}</small></button>'
                   for k, v in mc.STOCKS.items())
    body = '<input class="cv-in" data-bdq placeholder="종목 이름 · 코드" aria-label="종목 찾기" style="margin:0 0 4px;">' + syms
    return mc.win("where", "어느 종목인가요?", body, "bd-where")


JS = """<script>(function(){
var q=function(s,r){return (r||document).querySelector(s);},qa=function(s,r){return [].slice.call((r||document).querySelectorAll(s));};
var list=q('.bd-list'),all=qa('li.cv-item',list),btn=q('[data-bdmore]'),num=q('.bd-h .cc-n'),TOTAL=__TOTAL__,room='all',shown=__SHOW__,STEP=__STEP__;
function fmt(n){return String(n).replace(/\\B(?=(\\d{3})+(?!\\d))/g,',');}
function draw(){qa('.bd-add',list).forEach(function(x){x.remove();});list.setAttribute('data-cur',room);qa('[data-rc]').forEach(function(x){x.hidden=x.getAttribute('data-rc')!==room;});
var m=all.filter(function(li){return room==='all'||li.getAttribute('data-room')===room;}),t=TOTAL[room];
all.forEach(function(li){li.hidden=true;li.classList.remove('bd-first');});m.slice(0,shown).forEach(function(li){li.hidden=false;});if(m[0])m[0].classList.add('bd-first');   /* 보이는 첫 글 = 윗선 없음(탭 아래 구분선과 겹치지 않게) */
for(var i=m.length;i<shown&&i<t;i++){var c=m[i%m.length].cloneNode(true);c.hidden=false;c.classList.add('bd-add');list.appendChild(c);}   /* 목업: 예시가 모자라면 돌려 붙임(실서비스 = 다음 10개를 받아 옴) */
if(num)num.textContent=fmt(t);var r=t-shown;btn.querySelector('span').textContent=r>0?'댓글 '+Math.min(STEP,r)+'개 더 보기':'접기';btn.classList.toggle('is-open',r<=0);btn.hidden=t<=__SHOW__;}
qa('[data-room-pick]').forEach(function(b){b.addEventListener('click',function(){room=b.getAttribute('data-room-pick');shown=__SHOW__;
qa('[data-room-pick]').forEach(function(x){x.setAttribute('aria-selected',String(x===b));});draw();});});
btn.addEventListener('click',function(){if(shown>=TOTAL[room]){shown=__SHOW__;draw();btn.scrollIntoView({block:'center'});return;}shown+=STEP;draw();});
draw();
var fab=q('.cv-fab');if(fab&&!fab.hasAttribute('data-guest')){var f=fab.cloneNode(true);fab.parentNode.replaceChild(f,fab);   /* 회원 연필 = 글쓰기 바로(12-23) */
f.addEventListener('click',function(){var w=q('[data-win="write"]');if(w)w.hidden=false;});}
var wr=q('[data-wroom]'),wrT=q('[data-wroom-t]'),wrI=q('[data-wroom-ico]'),wrL=q('[data-wroom-link]'),rw=q('[data-win="room"]');
function setRoom(b,link){wrT.textContent=b.getAttribute('data-name');wrI.innerHTML=q('.bd-ico',b).innerHTML;wrL.textContent=link?link+'에 쓰는 댓글':'';wrL.hidden=!link;
qa('[data-pick]').forEach(function(x){x.setAttribute('aria-pressed',String(x===b));});}
var picked=null;
if(wr)wr.addEventListener('click',function(){rw.hidden=false;});
if(rw)rw.addEventListener('click',function(e){if(e.target===rw)rw.hidden=true;});
qa('[data-pick]').forEach(function(b){b.addEventListener('click',function(){rw.hidden=true;picked=b;var k=b.getAttribute('data-pick'),sub=q('[data-win="sub-'+k+'"]');
if(k==='stock'){q('[data-win="where"]').hidden=false;return;}if(sub){sub.hidden=false;return;}setRoom(b,b.getAttribute('data-link'));});});
qa('[data-where]').forEach(function(b){b.addEventListener('click',function(){var w=b.closest('[data-win]');w.hidden=true;if(picked)setRoom(picked,b.getAttribute('data-where'));});});
var sq=q('[data-bdq]');if(sq)sq.addEventListener('input',function(){var v=sq.value.trim().toLowerCase();qa('[data-symrow]').forEach(function(r){r.hidden=v&&r.getAttribute('data-symrow').toLowerCase().indexOf(v)<0;});});
qa('.bd-where[data-win]').forEach(function(w){w.addEventListener('click',function(e){if(e.target===w||e.target.closest('[data-win-close]'))w.hidden=true;});});
})();</script>"""


def body(member, joined=True):
    """제목 줄 아래 본문 — 자리 거르기 → 최신 글 카드 → 구분선 → 목록 → 더 보기 → 신고 띠."""
    rows = "".join(row(k, src, c, member) for k, (src, c) in enumerate(feed()))
    more = (f'<button type="button" data-bdmore style="{dk.FOLD_BTN}width:100%;"><span></span> {dk.ACC_CHEV}</button>')
    return (f'<div data-design="2" style="font-family:var(--report-font);">{CSS}{rooms(joined)}{recent()}{mc.PAGE_CSS}'
            f'<div class="comments is-open cc-page bd-page"><ol class="cv-list bd-list">{rows}</ol>{more}{mc.fss_band()}</div></div>')


def build(name, member, joined=True):
    p = open(mc.BASE, encoding="utf-8").read()
    p = re.sub(r'(<h3 class="post-title">)[^<]*(</h3>)', r"\g<1>토론방\g<2>", p, count=1)
    op = '<div class="post-body entry-content">'
    a = p.index(op) + len(op)
    e = p.index('</div><div class="post-share-buttons', a)
    p = p[:a] + mc.CSS + mc.CC_CSS + body(member, joined) + p[e:]
    js = (mc.JS.replace("__NICK_A__", mc.json.dumps(mc.NICK_A, ensure_ascii=False)).replace("__NICK_B__", mc.json.dumps(mc.NICK_B, ensure_ascii=False))
          .replace("__RLEFT__", str(mc.REACT_LEFT)).replace("__TOAST_PX__", mc.json.dumps({k: round(80 * (100 - s) / 100) for s, ks in mc.STK_SHRINK.items() for k in ks}))
          .replace("__STK_MAX__", str(mc.STK_MAX)).replace("__ME__", mc.json.dumps(mc.ME, ensure_ascii=False)))
    mine = JS.replace("__TOTAL__", mc.json.dumps(TOTAL)).replace("__SHOW__", str(SHOW)).replace("__STEP__", str(STEP))
    fab = f'<button class="cv-fab" type="button" aria-label="글쓰기"{"" if member else " data-guest"}>{mc.PENCIL}</button>'
    # 하단 메뉴 = 테마 메뉴 첫 줄 6칸(홈 · 리포트 · 종목 · 전망 · 핫이슈 · 토론), 토론 칸 켜짐
    nav = (mi.NAV_CSS + mi.theme_tabbar()
           + "<script>setTimeout(function(){var a=document.querySelector(\".as-tabbar a[data-tab='board']\");if(a)a.classList.add('on');},0);</script>")
    p = re.sub(r"<nav[^>]*as-tabbar[^>]*>.*?</nav>", "", p, count=1, flags=re.S)
    wins = mc.windows(member, False).replace('<p class="cv-where">11.27 증시 시황에 쓰는 댓글</p>', room_field(), 1)
    p = p.replace("</body>", PICK_CSS + fab + wins + (room_pick() + sub_wins() + stock_win() if member else "") + js + mc.CC_JS + mine + nav + "</body>", 1)
    p = re.sub(r"<title>[^<]*</title>", f"<title>토론 모아보기{'' if member else ' · 로그인 전'} — 목업</title>", p, count=1)
    mc.write_out(name, p)


def main():
    build("mock_board.html", True)
    build("mock_board-guest.html", False)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
