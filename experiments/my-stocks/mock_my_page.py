"""`MY` 페이지 목업 — 하단 고정 메뉴 다섯째 칸(인물 발언 자리) `MY`.

    python experiments/my-stocks/mock_my_page.py   → output/mock_my-page.html · -edit · -empty (목업 서버 `my-stocks` 묶음)
    python experiments/my-stocks/mock_my_stocks.py → output/mock_my-page-send.html · -receive (설정 → 다른 기기로 옮기기)

화면 (비공개 기획 `doc/기획/MY-페이지-기획.md` 3절):
  제목 줄  = 뒤로 가기 · `MY` 글자 대신 내 캐릭터 그림 + 별명(로그인 안 함 = 사람 그림 + `로그인`) · 오른쪽 종(알림) · 전체 메뉴. 설정 톱니바퀴 = 전체 메뉴 맨 위 로그아웃 앞(테마)
  탭 셋    = 보유 종목 · 관심 종목 · 내가 쓴 글 (내 전망 · 모의투자 · 뉴스 = 따로 페이지, 하단 MY 메뉴 `홈 · MY · 모의투자 · 내 전망 · 뉴스` + 토글)
    보유 종목   = 총액 카드 · 콘텐츠 탭(미국 · 한국 · 자산 · 거래 · 수익). 종목 탭 = `가격 | 차트`(가격이 먼저 · 기본) — 가격일 때 오른쪽 `? 추세는 200일 평균선 기준` · 연필(→ 보유 종목 편집),
                  차트일 때 오른쪽 `네 칸 | 두 칸` · `일봉 | 주봉`(관심 종목과 같음). 목록 끝 = 왼쪽 `종가 기준입니다 ?` · 오른쪽 `⊕ 보유 종목 추가`(누를 때만 아래 창)
                  종목 줄 = 오늘 등락 · 수익률 · 추세(가운데 점, 숫자 보통 굵기)
                  비었으면 빈 카드 · `보유 종목 추가` 버튼 · 받아 오기 · 무엇을 하나요?
    보유 종목 편집 = 따로 한 화면(제목 줄 `보유 종목 편집`, MY 탭 없음): `미국 종목 · 한국 종목` 1단 탭(밑줄) · 줄마다 연필(수정 칸이 열리면 연필 대신 휴지통, 닫기 = 취소)
                  끝 한 줄 = 왼쪽 `⊕ 보유 종목 추가` · 오른쪽 `저장`(무언가 바꿨을 때만 나옴)
    관심 종목   = 종목 모아보기 `관심` 탭 그대로(그룹 알약 · 차트 | 가격 · 종목 편집 / 비었으면 같은 빈 화면 문구)
    내가 쓴 글  = 댓글 프로필 화면의 `내가 쓴 글 | 댓글` 그대로(comments/mock_comments.profile_page) / 로그인 안 함 = 로그인 안내
  따로 페이지 (제목 글자 · 뒤로 가기 = MY)
    뉴스 -news  = 1단 탭 뉴스 · 일정. 뉴스 = 종목 고르기(전체 · 보유 종목마다) + 종목 페이지 뉴스 구획 꼴, 일정 = 실적 발표 날짜 · D-10 라벨
    내 전망 -fc = 1단 탭 기록 · 성적표(전망 시나리오 `내 기록` 본문 그대로) / 로그인 안 함(-fc-empty) = 처음 화면(제목 · 그림 · 쓰기 버튼) + 쓰면 이런 게 좋아요(그림 카드) · 이렇게 써 보세요(걸음 줄) · 쓰기 전에 궁금한 것(묻고 답하기)
    모의투자 -invest = 1단 탭 자산(미국 · 한국 · 자산 · 현금) · 거래(매수 · 매도 · 미체결) · 수익 · 성적표 · 뉴스(뉴스 · 일정) · 알림 · 세금 · 순위 · 설정
    설정 -settings = 전체 메뉴의 톱니바퀴. 프로필 · 보유 종목(보유 종목 공개 · 매수 가격대 공개) · 모의투자(켜기 · 내 수익 공개 · 성적표 공개 · 다시 시작)
                  · 전망 시나리오(성적표 공개) · 홈 화면(홈 첫 화면) · 계정(옮기기 · 로그아웃 · 지우기 · 탈퇴) / 로그인 안 함 = -settings-guest
회원 예시 = 댓글 · 전망 목업과 같은 `주린이탈출`(오리 캐릭터 a12). 저장은 이 브라우저(보유 · 관심 종목 · 설정), 글 · 전망은 서버. 인터넷 · AI 0.
"""
import json
import os
import re
import subprocess
import sys
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.path.insert(0, HERE)
import design_kit as dk  # noqa: E402
import mock_my_stocks as MS  # noqa: E402  — 예시 보유 · 금액 꼴 · 종목 줄 · 소식 · 빈 카드 재사용
sys.path.insert(0, os.path.join(EXP, "home-split"))
import mock_menu as MM  # noqa: E402  — 헤더 · 전체 메뉴(서랍) = 확정된 전체 메뉴 목업과 같은 것
sys.path.insert(0, os.path.join(EXP, "comments"))
import mock_comments as mc  # noqa: E402  — 내 프로필(내가 쓴 글 · 댓글) · 캐릭터 그림 · 댓글 CSS
sys.path.insert(0, os.path.join(EXP, "stock-lists"))
import mock_watch_groups as WG  # noqa: E402  — 관심 종목 탭 = 종목 모아보기 관심 탭(그룹 · 편집 · 차트 보기) 그대로
sys.path.insert(0, os.path.join(EXP, "mock-invest"))
import mock_invest as MI  # noqa: E402  — 모의투자 탭 = 모의투자 목업의 지갑 · 세금 · 기록 · 알림 · 순위 · 설정 부품 그대로
sys.path.insert(0, os.path.join(EXP, "my-forecast"))
import mock_my_forecast as MF  # noqa: E402  — 순위 줄 별명 옆 전망 시나리오 라벨(등급 아이콘) 그대로
from char_intro import CROWN_BIG  # noqa: E402  — 가상 투자자 이름 옆 왕관
import mock_invest_report as IR  # noqa: E402  — 모의투자 `성적표` 탭 시안

OUT = os.path.join(HERE, "output")
EDIT_PAGE = "mock_my-page-edit.html"   # 보유 종목 편집 — 따로 한 화면(MY 탭 없음)
SEND_PAGE, RECV_PAGE = "mock_my-page-move.html", "mock_my-page-move.html?r=1"   # 옮기기 한 화면(mock_my_stocks.py 가 만듦) — 받아 오기 = ?r=1 (12-18)
WATCH_PAGE = "../../stock-lists/output/mock_stock-lists-live-us.html"
CM = "../../comments/output/"
FC = "../../my-forecast/output/"
ME, ME_AVA = mc.ME, mc.ME_AVA
SHOW = 5

ICON_MY = "<circle cx='12' cy='8.5' r='3.5'/><path d='M5 19.5c.9-3.3 3.6-5 7-5s6.1 1.7 7 5'/>"
GEAR = ('<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>')
CHEV = ('<svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="#9CA3AF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none;">'
        '<path d="M6 3.5l4.5 4.5L6 12.5"/></svg>')
BELL = GEAR[:GEAR.index("<circle")] + '<path d="M6.5 16.5V11a5.5 5.5 0 0 1 11 0v5.5l1.5 1.5H5z"/><path d="M10 20.5a2.2 2.2 0 0 0 4 0"/></svg>'   # 제목 줄 알림 = 모의투자 알림과 같은 종
ALERT_PAGE = "mock_my-live.html?v=alert"   # 알림 화면 = 실제 스크립트로 그린 목업
esc = MS.esc
GRAY = dk.NOTE


# 콘텐츠 탭(테두리 탭) 꼴 — 높이 39(위아래 8 + 테두리 1.5, 12-16 사용자: 44 → 5 줄임) · 글자 15 · 테두리 1.5 · 고른 탭 = 테두리 자체를 검정 · 굵게.
# MY 보유 종목 `미국 · 한국 · 자산 …` · 모의투자 자산 · 뉴스 페이지 종목 고르기(12-16 사용자)가 같이 쓴다
CONTENT_CSS = ('<style>.sl-joined.sl-content .seg{position:relative;padding:8px 14px;font-size:15px;border-width:1.5px;}'
               '.sl-joined.sl-content .seg+.seg{border-left:1.5px solid #E2E8F0;margin-left:-1.5px;}'
               '.sl-joined.sl-content .seg[aria-selected="true"]{z-index:1;font-weight:700;border-color:#111;box-shadow:none;}</style>')


def subtabs(key, items, top=0, switch=False, content=False):
    """탭 안 하위 탭 — 관심 종목 탭의 그룹 알약 줄(종목 모아보기 `.seg-row.sl-joined`)과 같은 꼴로 네 탭을 통일.
    items = [(이름, 본문)], 첫 칸이 열린 채. 누르면 title_js 의 [data-sub] 장치가 칸을 바꾼다.
    content = **콘텐츠 탭** — 1단 탭(빨간 바)과 사이에 다른 내용(모의투자 금액 카드 등)이 끼어 떨어져 있는 하위 탭: 높이 +10(34 → 44) · 글자 한 단계 위(14 → 15) (12-15 사용자)."""
    btns = "".join(f'<button class="seg" type="button" role="tab" data-sub="{key}:{i}" aria-selected="{"true" if i == 0 else "false"}">{esc(n)}</button>'
                   for i, (n, _) in enumerate(items))
    if switch:   # 셋째 줄 = 종목 탭 `가격 | 차트` 스위치와 같은 꼴(회색 바탕 작은 알약)
        row = f'<div class="wg-sw" style="margin-top:{top}px;"><div class="mkt-tabs seg-row" role="tablist">{btns}</div></div>'
    else:
        row = f'<div class="seg-row sl-joined{" sl-content" if content else ""}" role="tablist" style="margin:{top}px 0 12px;">{btns}</div>'
    if content:
        # 고른 탭 = 테두리 선 자체를 검정으로(안쪽 그림자 X) — 옆 칸과 테두리를 겹쳐(-1.5) 고른 칸이 위로 올라와 바깥 선과 같은 자리 (12-15 사용자)
        row = CONTENT_CSS + row
    return row + "".join(f'<div data-subp="{key}:{i}"{"" if i == 0 else " hidden"}>{b}</div>' for i, (_, b) in enumerate(items))


NEWS_MY = "mock_my-page-news.html"   # 뉴스 = 보유 종목 뉴스 · 일정 페이지(12-16 사용자: MY 보유 종목 탭에서 따로)
FC_PAGE = "mock_my-page-fc.html"     # 내 전망 = 따로 한 페이지(12-16 사용자). 제목 = `내 전망 시나리오 기록` + 뒤에 등급 라벨 (12-17 사용자) · 처음 온 사람 화면은 `내가 생각한 전망 시나리오`
# 제목 뒤 등급 = 전망 시나리오 화면에서 별명 옆에 붙는 라벨 그대로(회색 알약 + 등급 아이콘, .mf-gr.is-big · .gi)
FC_GRADE = (f'<span class="mf-gr is-big" style="display:inline-flex;align-items:center;">'
            f'<span style="display:inline-flex;margin-right:4px;"><span class="gi gi-1" style="width:18px;height:18px;">'
            f'<img src="{FC}grade/g1.png" alt=""></span></span>작가 지망생</span>')   # 예시 회원 = 첫 등급(GRADES[0])
EMPTY_PAGE = "mock_my-page-empty-farm.html"   # 처음 온 사람 = 텃밭 그림 꼴(12-20 사용자 고름)
FC_PAGE_EMPTY = "mock_my-page-fc-empty.html"   # 로그인 안 함 = fc_empty
ICON_INVEST = dk.ICON_GLYPHS["trend"]   # 모의투자 = 상승 그래프(viewBox 16, 12-16 사용자: 지갑 → 그래프 상승)
# MY 쪽 하단 메뉴(12-16 사용자): MY · 모의투자 · 내 전망 · 뉴스 화면에 들어오면 `홈 · MY · 모의투자 · 내 전망 · 뉴스`, 오른쪽 토글 = 기본 메뉴(홈 · 증시 리포트 · 종목 · 증시 전망 · MY)와 바꿔 보기.
#   토글 꼴 = 옛 모의투자 목업 `하단 메뉴 두 줄`의 세로 알약(mock_invest.NAV_CSS) 그대로. MY 쪽 화면은 열 때마다 MY 메뉴로 시작(고른 줄을 기억하지 않음)
MYNAV_CSS = """<style>
@media (max-width:900px){
 .as-tabbar.my-two{grid-template-columns:repeat(5,1fr) 52px !important;}
 .as-tabbar.my-two[data-set=a] a[data-set=b],.as-tabbar.my-two[data-set=b] a[data-set=a]{display:none !important;}
 .my-tog{position:relative;display:flex;align-items:center;justify-content:center;margin:12px 0;padding:0;border:0;border-left:1px solid #E2E8F0;background:none;cursor:pointer;-webkit-tap-highlight-color:transparent;}
 .my-tog i{position:relative;display:block;width:18px;height:30px;box-sizing:border-box;border:1px solid #111;border-radius:9px;}   /* 12-16 사용자: 선 1 · 22×38 → 18×30 */
 .my-tog i::after{content:'';position:absolute;left:3px;top:3px;width:10px;height:10px;border-radius:5px;background:#111;transition:top .2s cubic-bezier(.2,.8,.2,1);}
 .as-tabbar[data-set=b] .my-tog i::after{top:15px;}
 .as-tabbar.my-two a.my-up{animation:myUp .34s cubic-bezier(.2,.8,.2,1) both;}   /* 바꿀 때 새 칸들이 왼쪽부터 차례로 밑에서 올라옴(12-16 사용자) */
 @keyframes myUp{from{opacity:0;transform:translateY(14px);}to{opacity:1;transform:none;}}
 @media (prefers-reduced-motion:reduce){.as-tabbar.my-two a.my-up{animation:none;}}
 a[aria-label="목업 목록으로"]{bottom:calc(86px + env(safe-area-inset-bottom)) !important;}   /* 목업 서버 `목록` 버튼이 토글을 덮지 않게(목업에만 있는 버튼) */
}
</style>"""


def tabbar(here="my", signed=True):
    """테마 하단 고정 메뉴 + MY 쪽 메뉴 · 토글. 기본 메뉴(data-set a) = 테마 그대로, 다섯째 칸 `인물 발언` → `MY`.
    MY 메뉴(data-set b) = 홈 · MY · 모의투자 · 내 전망 · 뉴스 — 홈 칸은 두 메뉴가 같이 쓴다. 처음 = MY 메뉴."""
    t = open(os.path.join(EXP, "..", "index.html"), encoding="utf-8").read()
    i = t.index("<nav aria-label='주요 페이지' class='as-tabbar'>")
    nav = t[i:t.index("</nav>", i) + 6]
    for k, h in (("home", "../../home-split/output/mock_menu_home_us.html"), ("report", "../../kr-market-report/output/kr_report_mock.html"),
                 ("stock", WATCH_PAGE), ("forecast", "../../issue_store/output/mock_forecast-list-eh.html")):
        nav = re.sub(rf"(<a data-tab='{k}' href=')[^']*'", rf"\g<1>{h}'", nav)
    my_page = "mock_my-page.html" if signed else EMPTY_PAGE
    a = lambda k, h, ic, n, s, vb="0 0 24 24": (f"<a data-set='{s}' data-tab='{k}' href='{h}'><svg xmlns='http://www.w3.org/2000/svg' viewBox='{vb}' fill='none' stroke='currentColor' "
                                                 f"stroke-linecap='round' stroke-linejoin='round' aria-hidden='true' stroke-width='2'>{ic}</svg><span>{n}</span></a>")
    nav = re.sub(r"<a data-tab='(?:people|my)'.*?</a>", a("my", my_page, ICON_MY, "MY", "a"), nav, flags=re.S)
    nav = re.sub(r"<a data-tab='(report|stock|forecast)'", r"<a data-set='a' data-tab='\1'", nav)
    b = (a("my", my_page, ICON_MY, "MY", "b") + a("invest", INVEST_PAGE if signed else INVEST_START, ICON_INVEST, "모의투자", "b", "0 0 16 16")
         + a("myfc", FC_PAGE if signed else FC_PAGE_EMPTY, dk.ICON_GLYPHS["target"], "내 전망", "b", "0 0 16 16")
         + a("news", NEWS_MY, re.search(r'aria-hidden="true">(.*)</svg>', MM.IC["news"]).group(1).replace('"', "'"), "뉴스", "b"))
    tog = "<button class='my-tog' type='button' aria-label='하단 메뉴 바꾸기'><i></i></button>"
    nav = nav.replace("<nav aria-label='주요 페이지' class='as-tabbar'>", "<nav aria-label='주요 페이지' class='as-tabbar my-two' data-set='b'>").replace("</nav>", b + tog + "</nav>")
    js = ("<script>(function(){var nav=document.querySelector('.as-tabbar.my-two');if(!nav)return;var here=" + json.dumps(here) + ";"
          "nav.querySelector('.my-tog').addEventListener('click',function(){var s=nav.getAttribute('data-set')==='a'?'b':'a';nav.setAttribute('data-set',s);"
          # 새로 보이는 칸(홈 칸은 두 메뉴가 같이 써서 제외) = 왼쪽부터 0.05초씩 늦게 밑에서 올라옴
          "nav.querySelectorAll('a[data-set=\"'+s+'\"]').forEach(function(x,i){x.classList.remove('my-up');void x.offsetWidth;x.style.animationDelay=(i*50)+'ms';x.classList.add('my-up');});});"
          # 지금 칸 = MY 메뉴는 그 페이지 칸, 기본 메뉴는 MY 칸(MY 쪽 화면 모두)
          "function mark(){nav.querySelectorAll('a').forEach(function(x){var k=x.getAttribute('data-tab'),s=x.getAttribute('data-set');"
          "var on=s==='a'?k==='my':k===here;"
          "x.classList.toggle('on',on);if(on)x.setAttribute('aria-current','page');else x.removeAttribute('aria-current');});}"
          "setTimeout(mark,0);window.addEventListener('load',function(){setTimeout(mark,80);});})();</script>")
    return MYNAV_CSS + nav + js


def header(signed, here="my"):
    """헤더 + 전체 메뉴(서랍). 폰에서는 테마 JS 가 메뉴 버튼을 제목 줄 오른쪽으로 옮기고 제목 줄은 맨 위에 붙는다. 서랍 맨 위 프로필 줄 = MY."""
    h = MM.parts("us", {"us": "../../home-split/output/mock_menu_home_us.html", "kr": "../../home-split/output/mock_menu_home_kr.html"})[4]
    h = re.sub(r'<span class="mk-new">[^<]*</span>', "", h)
    pic = (f'<span class="menu-me-pic"><img src="{CM}avatars/{ME_AVA}.webp" alt="" width="32" height="32" style="width:100%;height:100%;object-fit:cover;"></span><span class="menu-me-n">{esc(ME)}</span>' if signed else
           f'<span class="menu-me-pic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICON_MY}</svg></span><span class="menu-me-n">MY</span>')
    me = f'<div class="menu-me"><a class="menu-me-btn" href="mock_my-page.html" aria-label="MY" style="text-decoration:none;">{pic}</a></div>'
    h = re.sub(r'<div class="menu-me">.*?</div>', lambda m: me, h, count=1, flags=re.S)
    # 전체 메뉴 줄 더함(12-15 사용자): 주식 공부 아래 `MY` · `모의투자`. 아이콘 = 하단 메뉴 MY 사람 그림 · 모의투자 상승 그래프. 지금 화면 줄 = is-here
    add = "".join(f'<div class="menu-row"><a class="nav-item{" is-here" if k == here else ""}" href="{href}">{ic}<span>{n}</span></a></div>'
                  for k, n, href, ic in (("my", "MY", "mock_my-page.html", MM.svg(ICON_MY)),
                                         ("invest", "모의투자", INVEST_PAGE, MM.svg(ICON_INVEST).replace('viewBox="0 0 24 24"', 'viewBox="0 0 16 16"').replace('stroke-width="1.8"', 'stroke-width="1.2"'))))
    i = h.index('<div class="menu-site">')
    h = h[:i] + add + h[i:]
    return f"<style>{MM.CSS}</style>" + h


def krw(s, v):
    return v * MS.FX if s["m"] == "us" else v


# ─────────────── 보유 종목 탭 ───────────────
LINK_ADD = "display:inline-flex;align-items:center;gap:8px;padding:8px 0;font-size:16px;line-height:24px;font-weight:700;color:#111;text-decoration:none;cursor:pointer;"


def hold_foot(left=""):
    """종목 목록 끝 한 줄 — 왼쪽 `left`(MY = `종가 기준입니다 ?`) · 오른쪽 `⊕ 보유 종목 추가`(누르면 아래에서 입력 창이 올라옴).
    `종목 편집`은 이 줄에서 빼고 `가격` 스위치 줄 오른쪽 연필로 (12-14 밤 사용자). 이름 = `보유 종목 추가`(12-14 밤 사용자)."""
    return (f'<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:6px {dk.ALIGN_PX}px 4px;">'
            f'<span style="min-width:0;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};word-break:keep-all;">{left}</span>'   # 문장이 길면 이 칸만 줄바꿈
            f'<a data-ms-add="1" role="button" style="{LINK_ADD}flex:none;white-space:nowrap;">{WG.M.PLUS_ICON}보유 종목 추가</a></div>')


# `무엇을 하나요?` = 모의투자 빈 지갑 `주문 가능 금액` 카드와 같은 꼴 (12-18 사용자 확정) — ※ 작은 제목 · 줄 앞 기본형 회색 원 아이콘 · 이름 아래 설명.
# 체크 목록 꼴은 시안이었고 버렸다(휴지통). 보유 종목 탭에만 둔다 — 관심 종목 · 내가 쓴 글은 빈 화면에 이 칸이 없다.
# 12-19 확정 = 추가하면 볼 수 있는 것만 다섯 줄. `로그인 없이` · `계좌 연결 없음` 은 카드 아래 작은 글씨 한 줄로.
# 설명 = 글머리표 줄(12-20 사용자) — 글자 크기 · 색은 `보유 종목 추가` 창 머리 줄(종목 · 수량 · 평균 매수가)과 같은 TINY · NOTE
WHAT_NEW = (("pie", "투자 분석", ("적어 둔 매수 · 매도 기록에서 나도 몰랐던 내 거래 습관을 찾아 보여 줍니다",
                                  "지수에 넣었다면 얼마였을지, 수익이 몇 종목에서 나왔는지 그래프로 보여 줍니다",
                                  "판 종목이 판 뒤에 어떻게 움직였는지 확인할 수 있습니다",
                                  "내 거래 방식으로 내 투자 성향을 분석해 드립니다")),
            ("news", "보유 종목 뉴스 · 실적 일정", ("수많은 기사 가운데 내 종목을 다룬 뉴스만 모아, 종목마다 찾아다니지 않아도 됩니다",
                                                  "실적 발표는 10일 전부터 남은 날을 세어 미리 준비할 수 있습니다",
                                                  "내가 적은 손절가 · 목표가와 하락 기사를 종목 줄 아래 알림으로 모아 줍니다")),
            ("scale", "시장과 비교", ("내 미국 종목은 S&P 500과, 한국 종목은 코스피와 한 그래프에 그립니다",
                                     "수익이 났어도 시장보다 덜 올랐는지, 손실이 났어도 시장보다 잘 버텼는지 한눈에 보입니다",
                                     "내 선택이 시장을 그대로 따라가는 것보다 나았는지 확인할 수 있습니다")),
            ("bars", "수익금 · 수익률", ("수량 · 평균 매수가만 적으면 매일 종가로 계산합니다",
                                       "수익금 = 실제로 늘거나 줄어든 금액을 원 단위로 보여 줍니다",
                                       "수익률 = 넣은 금액에 견준 성과라, 많이 산 종목과 적게 산 종목을 같은 잣대로 견줍니다",
                                       "미국 종목은 그날 환율로 원화까지 보여 줍니다")),
            ("won", "배당 · 수수료 · 세금", ("받은 배당과 올해 낸 수수료 · 세금을 따로 모아 보여 줍니다",
                                           "주가 수익에 가려 보이지 않던 배당 수입과 거래마다 빠져나간 비용까지 챙깁니다",
                                           "실제로 손에 남는 금액을 알 수 있습니다")))


FLOW_END = "2026-12-11"   # 목업 마지막 날(금)


def flow_series(seed, start, target, vol):
    """예시 흐름 — 시작일 0% 에서 마지막 날 target(%)으로 가는 평일 값(무작위 걸음을 끝 값에 맞춤). 목업 전용."""
    import datetime as D
    import random
    rnd = random.Random(seed)
    d, e, days = D.date.fromisoformat(start), D.date.fromisoformat(FLOW_END), []
    while d <= e:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += D.timedelta(days=1)
    w = [0.0]
    for _ in days[1:]:
        w.append(w[-1] + rnd.gauss(0, vol))
    n = len(days) - 1
    return days, [round(x - i / n * (w[-1] - target), 2) for i, x in enumerate(w)]


def flow_pick(days, vals, per):
    """월별 = 달마다 마지막 날(처음부터) · 주별 = 주마다 마지막 날, 최근 6개월(26주) · 일별 = 최근 3개월(63거래일). 주별 · 일별은 넘겨 보기."""
    import datetime as D
    if per == "일별":
        return days[-63:], vals[-63:]
    if per == "주별":
        days, vals = days[-130:], vals[-130:]   # 6개월 ≈ 26주 × 5거래일
    key = (lambda d: d[:7]) if per == "월별" else (lambda d: D.date.fromisoformat(d).isocalendar()[:2])
    out = {}
    for d, v in zip(days, vals):
        out[key(d)] = (d, v)
    return [d for d, _ in out.values()], [v for _, v in out.values()]


MK_SHORT = {"전체": "시장", "미국": "S&P 500", "한국": "코스피"}   # 말풍선의 비교 대상 이름(짧게)


TIP_RE = r'<span data-tip="[^"]*"(?: data-src="[^"]*")? tabindex="0" role="button" aria-label="[^"]*" style="[^"]*">(?:(?!</span>).)*?</svg></span>'


_TIP = re.compile(TIP_RE, re.S)
_CLOSE = re.compile(r"</(b|strong|span)>\Z")
_OPEN = re.compile(r"<(b|strong|span)(?: [^>]*)?>([^<]*)")


def tips_to_front(html):
    """? 툴팁 아이콘은 모두 글자 앞 (12-16 사용자) — 글자(또는 글자 칸 <b> · <span>) 바로 뒤에 붙은 아이콘을 그 앞으로 옮기고,
    양옆 3 → 오른쪽만 4 · 글자와 세로 가운데. <script> 안은 건드리지 않는다."""
    def fix(tip):
        return tip.replace(f"margin:0 {dk.TIP_GAP}px;", "margin:0 4px 0 0;")
    def after_text(h):   # ① `>글자` 바로 뒤 아이콘 → `>아이콘글자`
        out, at = [], 0
        for m in _TIP.finditer(h):
            gt = h.rfind(">", at, m.start())
            text = h[gt + 1:m.start()] if gt >= 0 else ""
            if gt < 0 or "<" in text or not text.strip():
                continue
            out += [h[at:gt + 1], fix(m.group(0)), text.lstrip()]
            at = m.end()
        return "".join(out) + h[at:]
    def after_tag(h):    # ② `<b|strong|span …>글자</…>` 바로 뒤 아이콘 → 아이콘을 그 칸 앞으로
        out, at = [], 0
        for m in _TIP.finditer(h):
            c = _CLOSE.search(h, max(at, m.start() - 9), m.start())
            if not c:
                continue
            lt = h.rfind("<", at, c.start())
            o = _OPEN.fullmatch(h, lt, c.start()) if lt >= 0 else None
            if not o or o.group(1) != c.group(1) or not o.group(2).strip():
                continue
            out += [h[at:lt], fix(m.group(0)), h[lt:m.start()]]
            at = m.end()
        return "".join(out) + h[at:]
    def part(h):
        if "data-tip=" not in h:
            return h
        return after_tag(after_text(h))
    out = re.split(r"(<script\b.*?</script>)", html, flags=re.S)
    return "".join(x if x.startswith("<script") else part(x) for x in out)


def md(s):
    """날짜 = `11.20` 꼴(달 · 두 자리 날, 12-16 사용자) — `11월 20일` · `2026-11-20` 모두 받음."""
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)", s) or re.match(r"()(\d{1,2})월 (\d{1,2})일", s)
    return f"{int(m.group(2))}.{int(m.group(3)):02d}" if m else s


DATE_RE = re.compile(r"(?<![\d.])(\d{1,2})월 (\d{1,2})일(?!에| 정산| ~ \d)")


def dates_short(html):
    """화면의 날짜 칸 `12월 16일` → `12.16` (12-16 사용자: 날짜는 모두 11.20 꼴). 문장 속 날짜(`해마다 1월 1일에` · `6월 1일 정산 때`) ·
    따옴표 메모 · <script> · <style> · 주석은 그대로."""
    def node(m):
        s = m.group(1)
        if "니다" in s or "“" in s or len(s) > 48:
            return m.group(0)
        return ">" + DATE_RE.sub(lambda d: f"{int(d.group(1))}.{int(d.group(2)):02d}", s) + "<"
    out = re.split(r"(<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->)", html, flags=re.S)
    return "".join(x if x.startswith(("<script", "<style", "<!--")) else re.sub(r">([^<>]+)<", node, x) for x in out)


def tip_front(text):
    """글자 앞에 두는 ? 툴팁 — 양옆 여백 없이(사이는 줄의 gap 4). MY · 모의투자 안내 줄은 ? 가 글자 앞 (12-16 사용자)."""
    return dk.tip(text).replace(f"margin:0 {dk.TIP_GAP}px;", "margin:0;")


def flow_block(ns, start, rows, note, extra=""):
    """자산 흐름 = 위 스위치 `전체 · 미국 · 한국` | `월별 · 주별 · 일별` → 고른 그래프 하나. 보유 종목 · 모의투자가 같이 쓴다.
    rows = [(나라, 그래프 제목, 주인공 이름, 끝 값, 비교 이름, 비교 끝 값)] — 비교 대상 = 미국 S&P 500 · 한국 코스피 · 전체 둘 반반(제1조).
    월별 = 점마다 숫자(달 이름) · 주별 · 일별 = 촘촘한 선 · 가로축은 달 바뀌는 자리만."""
    pct = lambda v: "0.0%" if abs(v) < 0.05 else f"{v:+.1f}%".replace("-", "−")   # −0.0% 가 찍히지 않게
    panes = []
    for ci, (c, title, me_n, me_end, mk_n, mk_end) in enumerate(rows):
        days, me = flow_series(f"{ns}{c}", start, me_end, 0.9 if c != "전체" else 0.6)
        _, mk = flow_series(f"{ns}{c}mk", start, mk_end or 0, 0.6 if c != "전체" else 0.45)   # mk_n 없음 = 비교선 없음(전체, 12-16 사용자)
        for pi, per in enumerate(("월별", "주별", "일별")):
            d1, a = flow_pick(days, me, per)
            _, b = flow_pick(days, mk, per)
            labels = [f"{int(d[5:7])}월" for d in d1] if per == "월별" else dk.month_ticks(d1, every=1)
            # 주별 · 일별 = 촘촘한 선을 넓게 그려 넘겨 보기(처음엔 최신 쪽) — 한 칸 주 28px · 날 12px
            # 월별 · 주별 = 점마다 숫자, 일별 = 최근 한 달(21거래일)만 숫자 · 그 앞은 점만. 셋 다 점을 누르면 말풍선(날짜 · 내 값 · 비교 값) (12-15 사용자)
            when = (lambda d: f"{int(d[5:7])}월 말") if per == "월별" else (lambda d: md(d))   # 날짜 = 11.20 꼴 (12-16 사용자)
            pops = [f"{me_n} {pct(x)}" + (f" · {MK_SHORT.get(c, mk_n)} {pct(z)}" if mk_n else "") for x, z in zip(a, b)]   # 날짜는 아래 가로축 꼬리표로 (12-15)
            card = dk.trend_card("", labels, [(me_n, a, dk.CHART_MAIN, "solid")] + ([(mk_n, b, dk.CHART_CMP, "dash")] if mk_n else []), pct,
                                 dots_all=True, step=40 if per == "일별" else 46, pops=pops, pop_dates=[when(d) for d in d1], end_updown=True, fit=per == "월별")   # 월별 = 카드 폭에 꽉 차게 · 일별도 모든 점에 숫자 (12-16 사용자)
            span = {"월별": "", "주별": "· 최근 6개월을 주마다 보여 줍니다.\n", "일별": "· 최근 3개월을 날마다 보여 줍니다.\n"}[per]
            tip = f"{span}· 점을 누르면 그날 날짜와 값이 나옵니다.\n· {note}" + (f"\n· {extra}" if extra else "")
            panes.append(f'<div data-flp="{c}|{per}"{"" if ci == 0 and pi == 0 else " hidden"}>{card}'
                         f'<div style="display:flex;align-items:center;gap:4px;position:relative;padding:8px {dk.ALIGN_PX}px 4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">'
                         f'{tip_front(tip)}{esc(title)}</div></div>')   # 그래프 기준 한 줄 + 나머지 안내는 툴팁, ? 아이콘은 글자 앞 (12-16 사용자)
    seg = lambda k, xs: ('<div class="mkt-tabs seg-row" role="tablist">' + "".join(
        f'<button class="seg" type="button" data-fl="{k}:{x}" aria-selected="{"true" if i == 0 else "false"}">{x}</button>' for i, x in enumerate(xs)) + "</div>")
    sw = f'<div class="wg-sw">{seg("c", [r[0] for r in rows])}{seg("p", ["월별", "주별", "일별"])}</div>'
    return f'<div data-flg="1">{sw}{"".join(panes)}</div>'


FLOW_JS = ("<script>document.addEventListener('click',function(e){var b=e.target.closest('[data-fl]');if(!b)return;var G=b.closest('[data-flg]'),k=b.getAttribute('data-fl').split(':')[0];"
           "G.querySelectorAll('[data-fl^=\"'+k+':\"]').forEach(function(x){x.setAttribute('aria-selected',x===b);});"
           "var c=G.querySelector('[data-fl^=\"c:\"][aria-selected=\"true\"]').getAttribute('data-fl').slice(2),p=G.querySelector('[data-fl^=\"p:\"][aria-selected=\"true\"]').getAttribute('data-fl').slice(2);"
           "G.querySelectorAll('[data-flp]').forEach(function(x){x.hidden=x.getAttribute('data-flp')!==c+'|'+p;"
           "if(!x.hidden)x.querySelectorAll('*').forEach(function(s){if(s.scrollWidth>s.clientWidth+1&&getComputedStyle(s).overflowX!=='visible')s.scrollLeft=s.scrollWidth;});});});</script>")   # 넘겨 보기는 처음엔 최신 쪽


def gain_pct(rows):
    """매수 금액 대비 % (원화로 바꿔 더함)."""
    cost = sum(krw(s, q * a) for s, q, a in rows)
    now = sum(krw(s, q * s["p"]["c"]) for s, q, a in rows)
    return round((now - cost) / cost * 100, 1) if cost else 0.0


def hold_flow(held):
    """보유 종목 자산 흐름 — 매수 금액 대비 %. 실제 = 적어 둔 날부터 브라우저가 매일 종가 × 그날 수량으로 한 줄씩 쌓는다(지난날로 거슬러 만들지 않음). 목업 값 = 예시."""
    us = [h for h in held if h[0]["m"] == "us"]
    kr = [h for h in held if h[0]["m"] == "kr"]
    rows = [("전체", "매수 금액 대비 수익률(%)", "내 보유 종목", gain_pct(held), None, None)]   # 전체 = 비교 대상 없음(미국 · 한국이 섞여 맞는 시장이 없음, 12-16 사용자)
    rows += [("미국", "미국 종목의 매수 금액 대비 수익률(%)", "미국 보유 종목", gain_pct(us), "S&P 500", 3.2)] if us else []
    rows += [("한국", "한국 종목의 매수 금액 대비 수익률(%)", "한국 보유 종목", gain_pct(kr), "코스피", -4.1)] if kr else []
    return flow_block("hold", "2026-09-01", rows, "보유 종목을 처음 적은 날부터 매일 종가로 쌓입니다. 전체 = 미국 종목을 그날 환율로 원화로 바꿔 더한 값입니다.")


def mi_flow(held3, total_pct):
    """모의투자 자산 흐름 — 전체 = 처음 10억 대비(현금 포함), 미국 · 한국 = 그 나라 종목의 매수 금액 대비. 목업 값 = 예시."""
    us = [h for h in held3 if h[0]["m"] == "us"]
    kr = [h for h in held3 if h[0]["m"] == "kr"]
    rows = [("전체", "처음 10억원 대비 수익률(%)", "내 자산", total_pct, None, None),   # 전체 = 비교 대상 없음 (12-16 사용자)
            ("미국", "미국 종목의 매수 금액 대비 수익률(%)", "미국 종목", gain_pct(us), "S&P 500", -4.7),
            ("한국", "한국 종목의 매수 금액 대비 수익률(%)", "한국 종목", gain_pct(kr), "코스피", -8.9)]
    return flow_block("mi", "2026-03-02", rows, "모의투자를 시작한 날부터 매일 장 마감 정산 때 쌓입니다. 전체에는 현금이 들어갑니다.", extra=MI.DISCLAIM)


# ─────────────── 보유 종목 기록 ───────────────
REC = [  # (날짜, 종류, 종목, 수량, 가격, 덧붙임) — 보유 종목 편집의 추가 매수 · 매도 · 직접 수정이 남는 줄. 목업 = 예시
    ("12월 8일", "매도", "TSLA", 3, 412.50, ""),
    ("11월 20일", "매수", "NVDA", 10, 138.20, ""),
    ("11월 3일", "매도", "035720.KS", 10, 45_600, ""),
    ("10월 15일", "수정", "AAPL", 0, 0, "평균 매수가를 $300.00 으로 고침"),
    ("10월 2일", "매수", "000660.KS", 2, 1_380_000, ""),
    ("9월 1일", "적음", "", 0, 0, "보유 종목 15개를 처음 적음"),
]
REC_WHY = {("11월 20일", "NVDA"): "11.20 3분기 데이터센터 매출이 예상보다 높고 다음 분기 안내도 올림",   # 편집 칸 메모(원인 찾기로 넣은 줄 · 직접 쓴 줄) — 목업 예시
           ("12월 8일", "TSLA"): "목표한 수익에 닿아 일부만 판다"}
REC_AVG = {"TSLA": 260.00, "NVDA": 152.40, "035720.KS": 42_000, "000660.KS": 1_420_000}   # 그날 평균 매수가(예시)
# 수수료 · 세금 = 모의투자와 같은 키움증권 영웅문S# 기본 요율(이벤트 우대 없음). 실제 계좌의 요율과 다를 수 있다
FEE = {"us": MI.FEE["us"], "kr": MI.FEE["kr"]}
FEE_TIP = ("· 매매 수수료 : 매수 · 매도 금액의 한국 0.015% · 미국 0.25%\n"
           "· 기준 : 키움증권 앱 기본 요율(이벤트 우대 없음)입니다. 쓰는 증권사 요율과 다를 수 있습니다.")
TAX_TIP = ("· 증권거래세 : 한국 주식 매도 금액의 0.20%\n"
           "· 미국 주식 양도세 : 한 해 동안 매도로 난 이익 · 손실을 원화로 더해 250만원을 뺀 뒤 22%(양도소득세 20% + 지방소득세 2%), 다음 해 5월 신고\n"
           "· 미국 주식 금액은 1달러 " + f"{MS.FX:,.0f}" + "원으로 바꿔 셉니다.")


RATE_TIP = ("· 수익률 : 정산 금액 ÷ 매수 금액 − 1\n· 정산 금액 : 매도 금액에서 매도 수수료 · 증권거래세(한국)를 뺀, 계좌에 들어온 금액\n· 매수 금액 : 그날 평균 매수가 × 수량 + 매수 수수료\n"
            "· 미국 주식 양도세는 한 해를 모아 내므로 종목마다 빼지 않고 아래 `낸 수수료 · 세금`에 따로 적습니다.")


DIV_TIP = "· 받은 배당 : 고른 기간에 받은 배당입니다. 미국 주식 배당은 미국에서 세금 15%를 떼고 받습니다."


small_head = MI.small_head   # 작은 제목(※ · 끝 ?) — 모의투자 세금 탭과 같은 부품


def iso(d):
    """`12월 8일` → 2026-12-08 (목업 기록은 모두 2026년)."""
    m = re.match(r"(\d+)월 (\d+)일", d)
    return f"2026-{int(m.group(1)):02d}-{int(m.group(2)):02d}"


PERIOD_IN = "height:41px;box-sizing:border-box;padding:0 8px;border:1px solid #E2E8F0;border-radius:8px;background:#fff;font:inherit;font-size:15px;color:#111;min-width:0;flex:1 1 0;"


CAL_ICON = (f'<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none;display:block;">'
            f'{dk.ICON_GLYPHS["calendar"]}</svg>')


def period_bar(custom=False):
    """수익률 기간 = `전체 · 1개월 · 3개월 · 6개월 · 직접 입력`(스위치 꼴, 처음 = 전체) — 12-16 사용자: 보유 종목도 모의투자처럼 직접 입력 · 전체가 맨 앞 · 기본.
    고르면 그 기간에 판 줄 · 배당만 보이고 합계를 다시 센다(REC_JS). 스위치 오른쪽 = 고른 기간 날짜(달력 아이콘 + 글자, 폭이 모자라면 다음 줄 오른쪽).
    날짜 두 칸은 `직접 입력` 을 골랐을 때만 아래에 열린다. 달력 아이콘 = 입력 칸 안 왼쪽(12-16 사용자). custom 은 옛 호출 이름 — 두 화면 모두 같은 꼴."""
    keys = ("전체", "1개월", "3개월", "직접 입력")   # 12-16 사용자: 6개월 뺌
    seg = "".join(f'<button class="seg" type="button" data-rp="{k}" aria-selected="{"true" if k == "전체" else "false"}">{k}</button>' for k in keys)
    box = lambda k, lab: (f'<span style="position:relative;display:block;flex:1 1 0;min-width:0;">'   # noqa: E731
                          f'<span style="position:absolute;left:10px;top:0;bottom:0;display:flex;align-items:center;color:{dk.NOTE};pointer-events:none;z-index:1;">{CAL_ICON}</span>'
                          f'<input type="date" data-rd="{k}" aria-label="{lab}" style="{PERIOD_IN}display:block;width:100%;min-width:0;max-width:100%;padding-left:30px;border-color:#6B7280;-webkit-appearance:none;appearance:none;"></span>')   # 테두리 = 주문 창 수량 칸처럼 진하게 · 칸 폭을 넘지 않게 (12-16 사용자)
    return (f'<div style="margin:0 0 10px;"><div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin:0 0 8px;">'
            f'<div class="mkt-tabs seg-row" role="tablist" aria-label="기간" style="margin:0;">{seg}</div>'
            f'<span style="margin-left:auto;display:inline-flex;align-items:center;gap:4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};white-space:nowrap;">{CAL_ICON}<span data-rtext></span></span></div>'
            f'<div data-rcustom hidden style="display:flex;align-items:center;gap:8px;">{box("from", "시작 날짜")}'
            f'<span style="color:{dk.NOTE};">~</span>{box("to", "끝 날짜")}</div></div>')


REC_JS = ("<style>[data-rg] [data-d][hidden],[data-rg] [hidden][data-rcard],[data-rg] [data-rsec][hidden],[data-rec-sumrow][hidden],[data-rcustom][hidden]{display:none !important;}[data-rd]{position:relative;overflow:hidden;}[data-rd]{line-height:39px;}[data-rd]::-webkit-date-and-time-value{text-align:left;min-width:0;margin:0;line-height:39px;}[data-rd]::-webkit-datetime-edit{padding:0;line-height:39px;}[data-rd]::-webkit-datetime-edit-fields-wrapper{padding:0;}[data-rd]::-webkit-calendar-picker-indicator{position:absolute;inset:0;width:auto;height:auto;margin:0;padding:0;opacity:0;cursor:pointer;}</style><script>(function(){var UP='" + dk.UP + "',DN='" + dk.DOWN + "',FIRST={},CD=" + json.dumps(dk.CARD_DIR) + ";"
          "function today(){var m=/[?&]today=(\\d{4}-\\d\\d-\\d\\d)/.exec(location.search);return m?m[1]:new Date(Date.now()+9*36e5).toISOString().slice(0,10);}"
          "function fmt(s){if(s==='0000'||s==='9999')return '';var y=s.slice(0,4);return (y===today().slice(0,4)?'':y+'.')+(+s.slice(5,7))+'.'+s.slice(8,10);}"
          "function back(n){var t=new Date(today()+'T00:00:00Z');t.setUTCMonth(t.getUTCMonth()-n);return t.toISOString().slice(0,10);}"
          "function run(G){var f=G.querySelector('[data-rd=from]').value||'0000',t=G.querySelector('[data-rd=to]').value||'9999',sum=0,n=0;"
          "var L=G.querySelector('[data-rtext]');if(L)L.textContent=fmt(f)+' ~ '+fmt(t);"
          "G.querySelectorAll('[data-rcard]').forEach(function(c){var i=0;c.querySelectorAll('[data-d]').forEach(function(r){var d=r.getAttribute('data-d'),on=d>=f&&d<=t;r.hidden=!on;"
          "if(on){r.style.borderTop=i++?'1px solid #E2E8F0':'0';if(r.hasAttribute('data-g')){sum+=+r.getAttribute('data-g');n++;}}});c.hidden=!i;var sc=c.closest('[data-rsec]');if(sc)sc.hidden=!i;});"
          "var S=G.querySelector('[data-rec-sum]');S.textContent=Math.abs(Math.round(sum)).toLocaleString('en-US');S.parentNode.style.color=sum>0?UP:sum<0?DN:'#6B7280';var K=G.querySelector('[data-rec-sumcard]');if(K){var c=sum>0?CD.positive:sum<0?CD.negative:CD.neutral;K.style.background=c[0];K.style.borderColor=c[1];}"
          "G.querySelector('[data-rec-none]').hidden=!!n;G.querySelectorAll('[data-rec-sumrow]').forEach(function(x){x.hidden=!n;});}"
          "function preset(G,k){var C=G.querySelector('[data-rcustom]');if(C)C.hidden=k!=='직접 입력';var RT=G.querySelector('[data-rtext]');if(RT)RT.parentNode.style.display=k==='직접 입력'?'none':'inline-flex';if(k==='직접 입력'){run(G);return;}var to=today(),fr=k==='1개월'?back(1):k==='3개월'?back(3):k==='6개월'?back(6):k==='올해'?to.slice(0,4)+'-01-01':G.getAttribute('data-rstart');"
          "G.querySelector('[data-rd=from]').value=fr;G.querySelector('[data-rd=to]').value=to;run(G);}"
          "document.querySelectorAll('[data-rg]').forEach(function(G){preset(G,'전체');"
          "G.addEventListener('click',function(e){var b=e.target.closest('[data-rp]');if(!b)return;G.querySelectorAll('[data-rp]').forEach(function(x){x.setAttribute('aria-selected',x===b);});preset(G,b.getAttribute('data-rp'));});"
          "G.addEventListener('change',function(e){if(!e.target.closest('[data-rd]'))return;G.querySelectorAll('[data-rp]').forEach(function(x){x.setAttribute('aria-selected',x.getAttribute('data-rp')==='직접 입력');});var RT=G.querySelector('[data-rtext]');if(RT)RT.parentNode.style.display='none';run(G);});});})();</script>")


def rec_tag(kind):
    col = {"매수": dk.UP, "매도": dk.DOWN}.get(kind, "#6B7280")   # 배당 · 수정 · 적음 = 회색
    return f'<span style="display:inline-block;margin-right:6px;padding:0 6px;border:1px solid {col};border-radius:4px;color:{col};font-size:13px;line-height:20px;font-weight:700;">{kind}</span>'


def rec_list(rows, noun):
    rows = [r.replace("{SEP}", "" if i == 0 else dk.MULTI_SEP) for i, r in enumerate(rows)]
    if len(rows) > 5:
        return dk.fold_card("".join(rows[:5]), "".join(rows[5:]), f"{noun} {len(rows) - 5}건 더 보기")
    return f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{"".join(rows)}</span></div>'


def hold_record(by_sym):
    """보유 종목 (거래, 수익) — 거래 = `매수 | 매도` 스위치, 수익 = 기간 · 판 종목 수익률 · 배당 · 낸 수수료 · 세금."""
    return record_tabs(REC, by_sym, REC_AVG, why=REC_WHY, split=True)


def record_tabs(rec, by_sym, avg_map, why=None, paid=True, tail="", switch=True, split=False, extra=()):
    """기록 = 하위 탭 `매수 · 매도 · 수익률` (12-15 사용자).
      매수 = 추가 매수 · 직접 수정 · 처음 적음(평균 매수가가 바뀌는 줄) — 줄마다 낸 수수료
      매도 = 판 줄 — 정산 금액(판 금액에서 수수료 · 세금을 뺀 금액, 12-17 사용자: `받은 금액` 쓰지 않음)
      수익률 = 올해 판 종목마다 (정산 금액 − 산 금액) ÷ 산 금액 · 금액, 아래 낸 수수료 · 세금 합계. 수수료 · 세금 설명은 ? 툴팁.
    산 금액 = 그날 평균 매수가 × 수량 + 살 때 수수료, 정산 금액 = 판 금액 − 팔 때 수수료 − 증권거래세(한국). 미국 = 원화로 바꿔 셈."""
    def line(d, kind, name, amt, sub="", w="", fees=()):
        d = md(d)   # 날짜 = 11.20 꼴 (12-16)
        # 거래 줄 (12-15 모의투자 → 12-16 보유 종목도): 라벨 · 종목 이름 가운데 정렬, 수수료 · 증권거래세는 오른쪽 날짜 아래 = `10주 × 가격` 줄
        r = lambda t: f'<span style="font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};white-space:nowrap;">{t}</span>'   # noqa: E731
        right = [r(d)] + [r(f) for f in fees]
        left = [f'<span style="display:flex;align-items:center;font-size:16px;line-height:24px;font-weight:700;color:#111;">{rec_tag(kind)}{esc(name)}</span>',
                f'<span style="font-size:15px;line-height:22px;color:#333;">{esc(amt)}</span>'] + ([f'<span style="font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">{sub}</span>'] if sub else [])
        n = max(len(left), len(right))
        # 두 칸 격자(왼쪽 | 오른쪽 날짜 · 수수료) · 칸 사이 20 — 긴 메모는 왼쪽 칸 안에서만 줄바꿈 = 수수료 글자 앞 20 에서 꺾임 (12-16 사용자)
        # 둘째 줄(`10주 × 가격` | 수수료) 위 3 띄움 (12-16 사용자)
        cell = lambda h, i, side: (f'<span style="display:flex;align-items:center;min-width:0;{"justify-content:flex-end;" if side else ""}'   # noqa: E731
                                   f'{"margin-top:6px;" if i == 1 else ""}">{h}</span>')   # 라벨 줄과 `10주 × 가격` 줄 사이 +6 (12-16 사용자 3 → 3 더)
        body = "".join(cell(left[i] if i < len(left) else "", i, 0) + cell(right[i] if i < len(right) else "", i, 1) for i in range(n))
        memo = (f'<span style="grid-column:1;margin:4px 0 0;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};white-space:normal;word-break:keep-all;">“{esc(w)}”</span>' if w else "")
        return (f'<span style="display:block;padding:{dk.SEP_GAP - dk.VP - 1}px 12px;{{SEP}}">'
                f'<span style="display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:20px;align-items:center;">{body}{memo}</span></span>')

    def money(s, v):
        return f"${v:,.2f}" if s["m"] == "us" else f"{v:,.0f}원"
    buys, sells, done = [], [], []
    fee_sum = tax_sum = 0.0
    us_gain = 0.0
    why = why or {}
    divs = []
    for d, kind, sym, q, px, memo in rec:
        s = by_sym.get(sym)
        if kind == "매도" and s:
            m, avg = s["m"], avg_map[sym]
            sell = px * q
            f_sell, tax = sell * FEE[m], (sell * MI.TAX_KR_SELL if m == "kr" else 0)
            cost = avg * q * (1 + FEE[m])
            got = sell - f_sell - tax
            fee_sum += krw(s, f_sell + avg * q * FEE[m])
            tax_sum += krw(s, tax)
            g = krw(s, got - cost)
            us_gain += g if m == "us" else 0
            sells.append(line(d, "매도", s["n"], f"{q:,}주 × {money(s, px)}", f"정산 금액 {money(s, got)}", why.get((d, sym), ""),
                                  fees=[f"수수료 {money(s, f_sell)}"] + ([f"증권거래세 {money(s, tax)}"] if tax else [])))
            done.append((s["n"], q, d, avg, s, (got - cost) / cost * 100, g))
        elif kind == "배당" and s:
            calc_t, _, got_t = memo.partition(" · 받은 금액 ")   # 받은 금액 = 따로 오른쪽 (12-16 사용자: 계산 글 속에 묻혀 안 보임)
            got_h = (f'<span style="font-size:{dk.TINY};color:{dk.NOTE};">받은 금액</span> <span style="font-size:16px;line-height:24px;color:#111;">{esc(got_t)}</span>') if got_t else ""
            divs.append(line(d, "배당", s["n"], calc_t, fees=[got_h] if got_h else ()).replace('font-size:15px;line-height:22px;color:#333;', f'font-size:{dk.TINY};line-height:{dk.LH_TINY};color:#333;', 1).replace("<span ", f'<span data-d="{iso(d)}" ', 1))   # 배당 금액 줄 = 14 (12-16 사용자)
        elif s:
            fee = px * q * FEE[s["m"]]
            fee_sum += krw(s, fee) if kind == "매수" else 0
            fee_t = f"수수료 {money(s, fee)}" if kind == "매수" else ""
            buys.append(line(d, "매수" if kind == "매수" else kind, s["n"], f"{q:,}주 × {money(s, px)}" if q else memo, "", why.get((d, sym), ""),
                             fees=[fee_t] if fee_t else ()))
        else:
            buys.append(line(d, kind, "", memo))
    us_tax = round(max(us_gain - 2_500_000, 0) * 0.22, -3)
    rows = [({**s, "n": f"{n} {q}주"}, f"{md(d)} · 평균 {money(s, avg)}", MS.updown(g, MS.won_html(g, 16), 16, tri=False), MS.updown(r, f"{abs(r):.1f}%", 15), iso(d), g) for n, q, d, avg, s, r, g in done]
    tot = sum(g for *_, g in done)
    # 판 종목 줄 = 종목 줄과 같은 왼쪽(로고 · 이름 굵게 · 보조 줄 회색) (12-16 사용자: 이름 앞 로고). 로고도 보유 종목 줄과 같은 35 (12-17)
    plc = "".join(f'<span data-d="{dd}" data-g="{gg:.0f}" style="{dk.MULTI_ROW}{"" if i == 0 else dk.MULTI_SEP}">'
                  f'{MS.stock_left(s, esc(sub), logo=MS.LOGO_BIG)}'
                  f'<span style="flex:none;display:flex;flex-direction:column;align-items:flex-end;white-space:nowrap;"><b style="font-size:15px;line-height:22px;">{r}</b><span style="font-size:16px;line-height:24px;">{v}</span></span></span>'
                  for i, (s, sub, v, r, dd, gg) in enumerate(rows))
    # 합계 = 판 종목 목록 위 따로 카드 · 색 = 총 평가 카드와 같은 규칙(이익 주황 · 손실 파랑 · 0 회색, 기간 바꾸면 REC_JS 가 다시 칠함) (12-16 사용자)
    kind = "positive" if tot > 0 else "negative" if tot < 0 else "neutral"
    bg, bd = dk.CARD_DIR[kind]
    sumc = (f'<div data-rec-sumrow data-rec-sumcard style="display:flex;justify-content:space-between;align-items:center;gap:12px;background:{bg};border:1px solid {bd};border-radius:10px;'
            f'padding:{14 - dk.VP}px 14px;margin:0 0 8px;line-height:{dk.LH_CARD};position:relative;">'
            f'<span style="font-size:16px;line-height:24px;color:#111;">총 수익 금액</span>'
            f'<span style="font-size:16px;line-height:24px;white-space:nowrap;">{MS.updown(tot, MS.won_html(tot, 16).replace(f"{abs(tot):,.0f}", f'<b data-rec-sum style="font-weight:700;">{abs(tot):,.0f}</b>', 1), 16, tri=False)}</span></div>')
    # 낸 수수료 · 세금 = 이름 · 금액 한 줄씩(보조 글 `올해 산 것 · 판 것` 등은 ? 툴팁에 있어 뺌, 12-16 사용자)
    paid_rows = [("매매 수수료", FEE_TIP, fee_sum), ("증권거래세", TAX_TIP, tax_sum), ("미국 주식 양도세 (예상)", TAX_TIP, us_tax)]
    paidc = MI.dot_rows([(n, v) for n, _, v in paid_rows])
    card = lambda h: f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{h}</span></div>'   # noqa: E731
    rcard = lambda h: f'<div data-cards="1" data-rcard style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{h}</span></div>'   # noqa: E731 — 기간으로 거르는 카드
    divc = "".join(r.replace("{SEP}", "") for r in divs)
    none = f'<p data-rec-none hidden style="{MS.SMALL}padding:20px 0;text-align:center;">이 기간에 판 종목이 없습니다.</p>'
    start = iso(rec[-1][0])   # `전체` = 처음 기록한 날부터
    profit = (f'<div data-rg data-rstart="{start}">' + period_bar(custom=not paid) + none + sumc + rcard(plc)
              + ('<div data-rsec>' + small_head("받은 배당은?", DIV_TIP, fold=rcard(divc)) + '</div>' if divs else "") + '</div>'
              + (small_head("올해 낸 수수료 · 세금은?", FEE_TIP + "\n" + TAX_TIP, fold=card(paidc)) if paid else "") + tail)
    if split:   # `거래`(매수 · 매도)와 `수익`을 따로 탭으로 — (거래, 수익) 둘로 돌려줌 (12-15 사용자: 기록 → 거래 · 수익 분리)
        k = "rec" if paid else "recmi"
        # 모의투자 `매수 | 매도` = 고른 칸 테두리 · 글자를 매수 빨강 · 매도 파랑으로 (12-15 사용자). 옆 칸과 테두리를 겹쳐 고른 칸 선이 바깥 선 자리에
        # extra = 뒤에 붙는 칸(모의투자 `미체결`, 12-16 사용자) — 고른 칸 = 검정 테두리
        tone = "" if paid else (f'<style>.sl-joined [data-sub^="recmi:"]{{position:relative;}}.sl-joined [data-sub="recmi:1"],.sl-joined [data-sub="recmi:2"]{{border-left:1px solid #E2E8F0 !important;margin-left:-1px;}}'
                                f'.sl-joined [data-sub="recmi:2"][aria-selected="true"]{{z-index:1;color:#111 !important;border-color:#111 !important;box-shadow:none !important;}}'
                                f'.sl-joined [data-sub="recmi:0"][aria-selected="true"]{{z-index:1;color:{dk.UP} !important;border-color:{dk.UP} !important;box-shadow:none !important;}}'
                                f'.sl-joined [data-sub="recmi:1"][aria-selected="true"]{{z-index:1;color:{dk.DOWN} !important;border-color:{dk.DOWN} !important;box-shadow:none !important;}}</style>')
        return tone + subtabs(k, [("매수", rec_list(buys, "매수")), ("매도", rec_list(sells, "매도"))] + list(extra), top=0 if switch else 4, switch=switch), profit
    return subtabs("rec", [("매수", rec_list(buys, "매수")), ("매도", rec_list(sells, "매도")), ("수익률", profit)], top=0 if switch else 4, switch=switch).replace('data-sub="rec:', f'data-sub="rec{"" if paid else "mi"}:').replace('data-subp="rec:', f'data-subp="rec{"" if paid else "mi"}:')


ORANGE = "#F97316"   # 빈 화면 주황 버튼 = 모의투자 빈 지갑 `종목 찾아보기` 와 같은 색


def orange_btn(label, glyph, attrs="", wide=False):
    """빈 화면 가운데 주황 버튼 — 앞에 선 그림 18 · 폭 52% (12-18 사용자). wide = 글이 길어 30 넓게(내가 쓴 글 로그인 · 전망 쓰기)."""
    icon = (f'<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true" style="flex:none;display:block;">{glyph}</svg>')
    return (f'<a {attrs} role="button" style="{dk.BTN_GO}display:flex;align-items:center;justify-content:center;gap:6px;{"width:calc(52% + 30px);box-sizing:border-box;" if wide else "width:52%;"}'
            f'margin:14px auto 0;font-size:16px;line-height:24px;padding:11px 12px;text-decoration:none;background:{ORANGE};border-color:{ORANGE};color:#fff;">{icon}<span>{esc(label)}</span></a>')


def empty_tab(title, text, src, under=False, pic=108):
    """빈 화면 공통 꼴 (12-29 확정, 디자인-가이드라인 2절) — 버튼 없음. 제목 18/27 #111 → 회색 설명 15/23 → 27 띄우고 그림(높이 pic, 원래 비율).
      기본 = 화면 한가운데(data-blank — page_kit.js midBlank 가 위에 놓인 것의 높이를 재서 맞춤), under = 아래에 목록이 이어지는 탭(위아래 44). 문단(p) 안에도 들어가게 span 만 쓴다."""
    box = "padding:44px 0;" if under else "display:flex;flex-direction:column;justify-content:center;min-height:calc(100svh - 280px);"
    return (f'<span{"" if under else " data-blank"} style="display:block;{box}text-align:center;word-break:keep-all;"><span style="display:block;font-size:18px;line-height:27px;font-weight:400;color:#111;">{title}</span>'
            f'<span style="display:block;margin-top:4px;font-size:15px;line-height:23px;color:#6B7280;">{text}</span>'
            f'<img src="{src}" alt="" style="display:block;margin:27px auto 0;height:{pic}px;width:auto;max-width:100%;border-radius:0;"></span>').replace("display:block;display:flex;", "display:flex;")


NO_SCHED = "발표일이 정해지면 여기에 나옵니다"   # 실적 일정 빈 카드 둘째 줄
NO_REPORT = ("아직 투자 분석이 없습니다", "보유 종목을 사고팔면 여기에 정리됩니다")   # MY 투자 분석 — 발행(publish_my_page)과 같은 글


def empty_screen(head, img, btn, dots=(), extra="", center=False):
    """빈 탭 첫 화면 — 제목 두 줄 → 캐릭터 그림 → 가운데 버튼 (12-18 사용자).
      center = 모의투자 빈 탭(거래 · 수익 · 뉴스 · 알림 · 세금)처럼 화면 세로 가운데 — 아래에 아무것도 없는 탭(관심 종목 · 내가 쓴 글).
      dots = 회색 카드 안내 줄, extra = 버튼 아래 한 줄. 둘 다 보유 종목 탭에만 쓴다.
      그림 = my-stocks/output/img/{img}.webp — img 가 여럿이면 있는 첫 그림, 하나도 없으면 모의투자 빈 탭 그림을 임시로 쓴다."""
    have = [n for n in ((img,) if isinstance(img, str) else img)
            if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "img", f"{n}.webp"))]
    src = MY_IMG.format(have[0]) if have else MI_IMG.format("mi_empty_news")
    dot_rows = "".join(f'<span style="display:flex;align-items:flex-start;gap:7px;{"" if j == 0 else "margin-top:6px;"}">'
                       f'<span aria-hidden="true" style="flex:none;width:3px;height:3px;border-radius:50%;background:#333;margin-top:10px;"></span>'
                       f'<span style="min-width:0;">{esc(x)}</span></span>' for j, x in enumerate(dots))
    card = (f'<div style="margin-top:20px;text-align:left;background:#F1F5F9;border-radius:12px;padding:14px 14px;font-size:15px;line-height:22px;color:#333;white-space:normal;word-break:keep-all;">{dot_rows}</div>'
            if dots else "")
    box = ("display:flex;flex-direction:column;justify-content:center;min-height:calc(100svh - 280px);margin:0;text-align:center;"   # 모의투자 빈 탭과 같은 가운데 배치
           if center else "padding-top:62px;margin:0 0 8px;text-align:center;")   # 제목 위 = 12 + 50 (12-18 사용자). margin 이 아니라 padding — 탭 패널 첫 요소의 margin-top 은 위로 빠져나가 여백이 사라진다
    return (f'<div{" data-blank" if center else ""} style="{box}word-break:keep-all;">'
            f'<div style="font-size:18px;line-height:27px;font-weight:400;color:#111;">{head}</div>'
            f'<img src="{src}" alt="" width="720" height="320" style="display:block;margin:12px auto 0;width:min(50%,200px);height:auto;aspect-ratio:720/320;border-radius:0;">'
            f'{btn}{extra}{card}'
            f'<div style="height:12px;"></div></div>')


def hold_empty():
    """보유 종목이 비었을 때 = 텃밭 그림 꼴(12-20 사용자가 시안 셋 가운데 고름 — 시상대 · 건강검진 · 그림 없는 꼴은 휴지통)."""
    recv = foot_note(f'다른 기기에서 쓰던 내용이 있나요? <a href="{RECV_PAGE}" style="{WG.M.A2HS_BTN}text-decoration:none;">받아 오기</a>', center=True, margin="30px 0 0")   # 버튼 = 관심 종목 아래 `홈 화면에 추가` 와 같은 꼴(A2HS_BTN — 둘이 늘 같이 바뀐다)
    return hold_hero(recv)


HERO_UP = 15   # 탭 구분선과 그림 사이 빈 칸을 없애는 값(탭 칸 위 여백)
HERO_SKY = "#EEF6DA"   # 그림(my-stocks/output/img/my_hero_farm.webp) 아래쪽이 번져 이어지는 판 색 = 그림 맨 아래 색을 연하게
HERO_ASK = (("지수에 넣었다면 어땠나?", "매수일마다 같은 금액을 S&P 500 · 코스피에 넣은 값과 비교합니다.", "2.1%p 낮음", "down"),
            ("매도한 종목은 뒤에 어떻게 됐나?", "매도한 종목과 그 금액으로 매수한 종목의 뒤 흐름을 비교합니다.", "매도한 종목이 더 상승", "down"),
            ("손실 난 종목을 얼마나 오래 들고 있나?", "손실 중인 종목과 수익 중인 종목의 보유 기간을 비교합니다.", "평균 142일", ""),
            ("내 투자 성향은 어떤가?", "거래 횟수와 매수 시점으로 내 거래 방식을 보여 줍니다.", "자주 · 상승한 뒤 매수", ""))


def fold_rows(rules):
    """접는 줄 묶음 — 위아래 구분선만(카드 아님) · 줄 = 회색 원 아이콘 · 이름 · (오른쪽 짧은 말) · 접기 버튼, 누르면 점 줄.
    줄 = (아이콘, 이름, 점 줄) 또는 (아이콘, 이름, 짧은 말, 점 줄) — 보유 종목 빈 화면 · 모의투자 시작 전 · 내 전망 빈 화면이 같이 쓴다."""
    def row(i, k, name, *rest):
        short, lines = (rest[0], rest[1]) if len(rest) == 2 else ("", rest[0])
        words = " ".join(f'<span style="white-space:nowrap;">{esc(w)}</span>' for w in short.split())   # 좁은 폰 = 띄어쓰기에서만 줄 바꿈(테마가 word-break 를 덮음)
        right = (f'<span style="display:flex;align-items:center;gap:10px;min-width:0;"><span style="min-width:0;font-size:15px;line-height:22px;color:#333;white-space:normal;text-align:right;">{words}</span>{dk.fold_btn()}</span>'
                 if short else dk.fold_btn())
        dots = "".join(f'<span style="display:flex;align-items:flex-start;gap:7px;{"" if j == 0 else "margin-top:6px;"}">'
                       f'<span aria-hidden="true" style="flex:none;width:3px;height:3px;border-radius:50%;background:#333;margin-top:10px;"></span>'
                       f'<span style="min-width:0;">{esc(x)}</span></span>' for j, x in enumerate(lines))
        return (f'<details data-acc="1" style="display:block;{"" if i == 0 else dk.MULTI_SEP}">'
                f'<summary style="list-style:none;cursor:pointer;{dk.MULTI_ROW.replace("padding:19px 12px;", "padding:10px 0 10px 7px;")}">'
                f'<span style="display:flex;flex:none;align-items:center;gap:6px;font-size:16px;line-height:24px;font-weight:700;color:#111;">{dk.soft_icon(k)}{esc(name)}</span>'
                f'{right}</summary>'
                f'<div style="padding:5px 12px 19px 17px;font-size:15px;line-height:22px;color:#333;white-space:normal;word-break:keep-all;">{dots}</div></details>')
    return ('<div style="margin:0 0 8px;border-top:1px solid #E2E8F0;border-bottom:1px solid #E2E8F0;">'
            + "".join(row(i, *r) for i, r in enumerate(rules)) + '</div>')


def cards_part(title, icon, items, img_fmt, prefix, sizes=None, line=True):
    """그림 카드 구획 = 점선 위 구획 제목(앞 아이콘 36) + 그림 카드 줄 — 보유 종목 빈 화면 · 모의투자 시작 전 · 내 전망 빈 화면.
    icon = 소품 그림 이름 또는 이미 그린 아이콘 HTML(`<` 로 시작) · line=False = 점선 없이, 제목 위 여백 24 · 아래 12(보유 종목 · 모의투자 · 내 전망 첫 화면)."""
    head = big_head(title, None if icon.startswith("<") else icon,
                    "margin:18px 0 20px;padding-top:44px;border-top:2px dotted rgba(203,213,225,.7);" if line else "margin:24px 0 12px;",
                    icon=icon if icon.startswith("<") else None)
    return head + f'<div style="margin:0 0 8px;">{pic_cards(items, img_fmt, prefix, sizes)}</div>'



def folds_part(title, rows):
    """접는 줄 구획 = 저울 아이콘 구획 제목(위 여백 49) + 접는 줄 묶음 — cards_part 아래에 온다."""
    head = big_head(title, "scale", "margin:49px 0 10px;").replace("border-radius:0;", "border-radius:0;position:relative;top:-2px;", 1)
    return head + fold_rows(rows)


def steps_part(title, icon, items, icons, head_gap=14, tint=None):
    """head_gap = 구획 제목 아래 여백 · tint = 원 아이콘 (바탕, 선) 색 — 없으면 회색 기본형.
    걸음 줄 구획 = 구획 제목(앞 소품 아이콘 icon) + 세로로 이어진 걸음 줄(회색 원 아이콘 · 아이콘 사이 세로선 · 이름 16 굵게 · 설명 15) — 그림 카드보다 덜 내세우는 `하는 법` 자리."""
    head = big_head(title, icon, f"margin:49px 0 {head_gap}px;")
    n = len(items)
    rows = "".join(
        f'<div style="position:relative;display:flex;align-items:flex-start;gap:12px;padding:0 0 {0 if i == n - 1 else 22}px;">'
        + ("" if i == n - 1 else '<span aria-hidden="true" style="position:absolute;left:15px;top:32px;bottom:0;width:2px;background:#E2E8F0;"></span>')
        + (dk.soft_icon(icons[i], 32, *tint) if tint else dk.soft_icon(icons[i], 32))
        + f'<span style="min-width:0;flex:1 1 auto;padding-top:4px;"><span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;word-break:keep-all;">{esc(q)}</span>'
        f'<span style="display:block;margin-top:2px;font-size:15px;line-height:22px;color:#333;white-space:normal;word-break:keep-all;">{esc(d)}</span></span></div>'
        for i, (q, d) in enumerate(items))
    return head + f'<div style="margin:0 0 8px;padding:0 {dk.ALIGN_PX}px;">{rows}</div>'


def qa_part(title, rows):
    """묻고 답하기 구획 = 구획 제목 + 회색 판 하나 안에 질문(주황 Q · 16 굵게) · 답(15) 줄 — 펼쳐 둔 꼴(접는 줄 구획과 가름)."""
    head = big_head(title, "question", "margin:49px 0 10px;")
    body = "".join(
        f'<div style="{"" if i == 0 else "margin-top:18px;"}">'
        f'<span style="display:flex;align-items:flex-start;gap:6px;font-size:16px;line-height:24px;font-weight:700;color:#111;word-break:keep-all;">'
        f'<span aria-hidden="true" style="flex:none;font-family:Inter,system-ui,sans-serif;color:{ORANGE};">Q</span><span style="min-width:0;">{esc(q)}</span></span>'
        f'<span style="display:block;margin:4px 0 0 18px;font-size:15px;line-height:22px;color:#333;white-space:normal;word-break:keep-all;">{esc(a)}</span></div>'
        for i, (q, a) in enumerate(rows))
    return head + f'<div style="margin:0 0 8px;background:#F2F6FA;border-radius:12px;padding:16px 14px;">{body}</div>'


def foot_note(text, center=False, margin="10px 0 0"):
    """구획 아래 작은 회색 글 한 줄(HTML) — center = 가운데(버튼 아래), 아니면 기준선 들여쓰기."""
    pos = "text-align:center;padding-left:0;" if center else f"padding:0 {dk.ALIGN_PX}px;word-break:keep-all;"
    return f'<p style="{MS.SMALL}{pos}margin:{margin};">{text}</p>'


def pic_cards(items, img_fmt, prefix, sizes=None):
    """그림 카드 줄 — 줄마다 흰 카드(테두리 · 둥근 12) 안에 왼쪽 글(제목 19 굵게 · 한 줄 설명 15) · 오른쪽 그림 101.
    보유 종목 빈 화면 `등록하면 이런 걸 알 수 있어요` · 모의투자 시작 전 `이렇게 투자해요` 가 같이 쓴다(12-20 사용자 `동일하게`).
    그림 101(10% 작게) · 글 칸 왼쪽 여백 10 · 제목 · 설명은 낱말 단위 줄바꿈 = 블로그 전체 글자 단위 규칙(body * !important)의 예외(12-20 사용자).
    그림 = {prefix}_1 ~ n.webp(사용자 그림 한 장을 칸마다 자른 것, 흰 바탕), 아직 없으면 연한 바탕 + 스티커를 임시로.
    items 의 None = 그 카드는 싣지 않음(그림 번호는 그대로) · sizes = 칸마다 그림 크기(px) — 칸은 101 그대로 두고 그림만 가운데에 줄인다(글 칸 폭이 카드마다 같게)."""
    tint = ("#E8F3FF", "#FFF1E0", "#F1ECFF", "#E6F6EC")
    W = "word-break:keep-all!important;overflow-wrap:break-word!important;"

    def pic(i):
        dirs = {MY_IMG: "my-stocks", MI_IMG: "mock-invest"}
        f = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), dirs[img_fmt], "output", "img", f"{prefix}_{i + 1}.webp")
        if os.path.exists(f):
            z = sizes[i] if sizes else 101
            img = (f'<img src="{img_fmt.format(f"{prefix}_{i + 1}")}" alt="" width="{z}" height="{z}" '
                   f'style="flex:none;display:block;width:{z}px;height:{z}px;max-width:none;border-radius:12px;object-fit:cover;">')
            return img if z == 101 else f'<span style="flex:none;display:flex;align-items:center;justify-content:center;width:101px;height:101px;">{img}</span>'
        return (f'<span style="flex:none;display:flex;align-items:center;justify-content:center;width:101px;height:101px;border-radius:12px;background:{tint[i % 4]};">'
                f'<img src="{STK.format("up_buy" if i % 2 == 0 else "down_calm")}" alt="" width="76" height="76" style="display:block;width:76px;height:76px;max-width:none;border-radius:0;"></span>')
    return "".join(f'<div style="display:flex;flex-direction:row-reverse;align-items:center;gap:14px;margin:{0 if i == 0 else 10}px 0 0;padding:12px;'
                   f'background:#fff;border:1px solid #E2E8F0;border-radius:12px;">{pic(i)}'
                   f'<span style="min-width:0;flex:1 1 auto;padding-left:10px;"><span style="display:block;font-size:19px;line-height:28px;font-weight:700;color:#0F172A;{W}">{esc(q)}</span>'
                   f'<span style="display:block;margin-top:2px;font-size:15px;line-height:22px;color:#333;white-space:normal;{W}">{esc(d)}</span></span></div>'
                   for i, (q, d) in ((i, x) for i, x in enumerate(items) if x))


TITLE_TTF = os.path.join(EXP, "market-commentary", "fonts", "GangwonEduPower.ttf")   # 상단 판 큰 제목 글꼴 = 강원교육튼튼(웹 · 무료 사용 허락)


def title_font(name, text):
    """큰 제목 글꼴 @font-face — 원본에서 제목 글자만 담아 줄인 woff(output/fonts/{name}.woff, 몇 KB)를 그릴 때마다 만든다.
    fontTools 가 없는 파이썬이면 이미 있는 파일을 그대로 쓴다."""
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "fonts", f"{name}.woff")
    try:
        from fontTools import subset
        opt = subset.Options()
        opt.flavor = "woff"
        font = subset.load_font(TITLE_TTF, opt)
        sub = subset.Subsetter(opt)
        sub.populate(text="".join(sorted(set(text))))
        sub.subset(font)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        subset.save_font(font, out, opt)
    except ImportError:
        pass
    return (f"<style>@font-face{{font-family:'{name}';font-weight:400;font-display:swap;"
            f"src:url('fonts/{name}.woff') format('woff');}}</style>")


def hero_btn(label, attrs, margin="20px auto 0"):
    """상단 판 큰 주황 버튼 — 가로 60% · 가운데 · 그림자 (보유 종목 등록 · 10억원 받고 시작하기 · 내 전망 시나리오 쓰기)."""
    return (f'<a {attrs} role="button" style="{dk.BTN_GO}display:flex;align-items:center;justify-content:center;width:60%;margin:{margin};'
            f'font-size:19px;line-height:26px;padding:17px 12px;background:#F97316;border-color:#F97316;color:#fff;box-shadow:0 6px 16px rgba(249,115,22,.30);">{label}</a>')


def hero_link(label, attrs):
    """상단 판의 큰 버튼 아래 텍스트 버튼 — 보유 종목 화면의 버튼 아래 줄과 같은 14 회색 글씨 + 오른쪽 꺾쇠 · 큰 버튼과 글자 사이 30 (12-30 사용자).
    누르는 자리 = 높이 44(글자 20 + 위아래 12) — 그 12 를 위 여백 30 과 판 아래 여백 28 에서 뺀다."""
    return (f'<a {attrs} role="button" style="display:flex;align-items:center;justify-content:center;gap:6px;width:max-content;margin:18px auto -12px;padding:12px 10px;'
            f'font-size:14px;line-height:20px;font-weight:400;color:#6B7280;text-decoration:none;">{label}'
            '<span aria-hidden="true" style="flex:none;width:6px;height:6px;margin-left:-1px;border-top:1.5px solid #6B7280;border-right:1.5px solid #6B7280;transform:rotate(45deg);"></span></a>')


def hero_part(img, sky, title, sub, btn, note="", img_fmt=None, font_css=None, family="my_title",
              fade=26, title_top=-16, bleed_top=HERO_UP, sticky=False, key="data-my-hero", title_attr=""):
    """상단 판 = 가로 끝까지 그림(1672 × 941) → 그림 아래쪽이 sky 색 판으로 번져 이어짐 → 큰 제목(38 · 제목 글꼴) · 보조 문장(18 굵게) · 버튼 · 작은 한 줄.
    보유 종목 빈 화면 · 모의투자 시작 전 · 내 전망 빈 화면이 같이 쓴다.
    sticky = 제목 줄(.pr-sticky)이 있는 따로 한 페이지 — 제목 줄 좌우 여백까지 흰 바탕으로 덮어 스크롤 때 그림이 옆으로 비치지 않게.
    font_css 가 없으면 title 글자로 제목 글꼴(family)을 만든다."""
    side = 14   # 폰 본문 좌우 여백
    r, g, b = (int(sky[i:i + 2], 16) for i in (1, 3, 5))
    if font_css is None:
        font_css = title_font(family, re.sub(r"<[^>]+>", "", title))
    # PC 테마는 글 속 글꼴을 모두 본문 글꼴로 바꾼다(!important, build_theme.py) — 큰 제목만 제목 글꼴 그대로
    fk = f'[style*="{family}"]'
    font_css += f"<style>html .post-body {fk * 4}{{font-family:'{family}','Noto Sans KR',sans-serif !important;}}</style>"
    cover = (f'<style>html.nf-head-wait body:has([{key}]) .post>.post-title{{margin-bottom:0;}}body:has([{key}]) .pr-sticky{{border-bottom:0;margin-bottom:0;box-shadow:-{side}px 0 0 var(--surface,#fff),{side}px 0 0 var(--surface,#fff);}}</style>'
             if sticky else "")
    return (font_css + cover + f'<div {key}="1" data-bleed="1" style="margin:{f"-{bleed_top}px" if bleed_top else "0"} -{side}px{" 0" if bleed_top else ""};">'
            f'<div style="position:relative;"><img src="{(img_fmt or MY_IMG).format(img)}" alt="" width="1672" height="941" '
            f'style="display:block;width:100%;height:auto;aspect-ratio:1672/941;border-radius:0;">'
            f'<span aria-hidden="true" style="position:absolute;left:0;right:0;bottom:0;height:{fade}%;background:linear-gradient(to bottom,rgba({r},{g},{b},0),{sky});"></span></div>'
            f'<div style="background:linear-gradient(to bottom,{sky} 0,{sky} 55%,#fff 100%);text-align:center;padding:0 12px 28px;">'
            f'<div{" " + title_attr if title_attr else ""} style="font-size:38px;line-height:48px;font-weight:400;font-synthesis:none;font-family:\'{family}\',\'Noto Sans KR\',system-ui,-apple-system,sans-serif;color:#0F172A;margin-top:{title_top}px;position:relative;word-break:keep-all;letter-spacing:-0.5px;">{title}</div>'
            f'<div style="font-size:18px;line-height:27px;font-weight:700;color:#0F172A;margin:10px 0 0;">{sub}</div>'
            + btn + (foot_note(note, center=True, margin="22px 0 0") if note else "") + '</div></div>')


def hold_hero(recv):
    """보유 종목 빈 화면 — 모의투자 시작 전 화면과 같은 차례 · 같은 꼴:
    상단 판(텃밭 그림 · 큰 제목 · 보조 문장 · 주황 버튼) → 그림 카드(등록하면 알 수 있는 것) → 접는 줄(볼 수 있는 5가지)."""
    hero = hero_part("my_hero_farm", HERO_SKY, '나는 주식을<br><span style="color:#EA580C;">잘하고</span> 있을까요?',
                     "보유 종목만 등록하면<br>내 투자를 <span style=\"color:#EA580C;\">매일 분석</span>해 드려요!", hero_btn("보유 종목 등록", 'data-ms-add="1"'),
                     "회원가입 없이 등록할 수 있고, 이 기기에만 저장됩니다.", sticky=True)
    return (hero + cards_part("등록하면 이런 걸 알 수 있어요", "p_report", [(q, d) for q, d, _, _ in HERO_ASK], MY_IMG, "my_good", line=False)
            + folds_part("등록하면 볼 수 있는 5가지", WHAT_NEW)
            + recv
            + '<div style="height:12px;"></div>')


def hold_tab(held, swipe=False):
    """보유 종목 탭 — 두 상태. 입력 창(`보유 종목 추가`)은 늘 떠 있지 않고 `⊕ 보유 종목 추가`를 누를 때만 아래에서 올라온다.
      empty = 아직 안 적음: 빈 카드 · `보유 종목 추가` 버튼 · 받아 오기 링크 · 무엇을 하나요?
      view  = 적어 둔 뒤: 총액 카드 · 콘텐츠 탭(미국 · 한국 · 자산 · 거래 · 수익) · 종목 탭 = 가격 | 차트 · 목록 끝 `종가 기준입니다` · `⊕ 보유 종목 추가`"""
    sheet = MS.add_form(held)[1]
    if not held:
        return hold_empty() + sheet
    us = [h for h in held if h[0]["m"] == "us"]
    kr = [h for h in held if h[0]["m"] == "kr"]
    foot = hold_foot(f'<span data-hc-basis>{MS.basis_text(trend=True)}</span>')   # 차트 보기에선 숨김 — 가격 줄 추세 설명이라 (12-20 사용자)   # `종가 기준이며, 추세는 200일 평균선 기준입니다` 한 문장 (12-16 사용자)
    # 총액 카드(보유 종목 페이지에서 정한 것 그대로) 아래 하위 탭 = 미국 종목 · 한국 종목 · 일정 · 뉴스 (12-14 사용자)
    # 종목 탭 = `가격 | 차트`(가격이 먼저, 12-14 밤 사용자). 가격 = 종목 줄(오늘 | 수익률 | 추세 · 수익금)
    trade, profit = hold_record({s["s"]: s for s, _, _ in held})
    # 탭 이름은 짧게 = 미국 · 한국 · 자산 · 거래 · 수익 (12-15 사용자: `기록` → `거래`, 수익률 따로). 뉴스 · 일정은 따로 `뉴스` 페이지로 (12-16 사용자)
    tabs = ([("미국", hold_view(us, "us", swipe=swipe) + foot)] if us else []) \
        + ([("한국", hold_view(kr, "kr", swipe=swipe) + foot)] if kr else []) \
        + [("자산", hold_flow(held)), ("거래", trade), ("수익", profit)]
    return dk.cards(MS.grand_card(held)) + MS.hold_weight(held) + subtabs("hold", tabs, top=12, content=True) + hold_holders(held) + sheet




def analysis_tab(held):
    """`투자 분석` 탭 (12-19 사용자) — 보유 종목 편집의 추가 매수 · 매도 기록(이유 갈래 · 메모 포함)에서 모의투자 성적표와 같은 질문 카드 다섯을 센다.
    계산 = 브라우저(이 브라우저에 적은 기록 + 종가 파일), 서버 · AI 0. 비었으면 관심 종목 · 내가 쓴 글처럼 화면 가운데 빈 화면."""
    if not held:
        return empty_tab(*NO_REPORT, MY_IMG.format("my_empty_report"))
    return IR.body(hold=True, tabs=subtabs)


def hold_edit(held):
    """`가격` 줄 연필을 누른 뒤 = 따로 한 화면. 제목 줄 `보유 종목 편집` · MY 탭 · 총액 카드 없음.
    `미국 종목 · 한국 종목` = 1단 탭(MY 첫 화면 `보유 종목 · 관심 종목 …` 과 같은 밑줄 탭 — 하위 탭 꼴을 쓰지 않음, 12-14 밤 사용자).
    줄마다 연필 — 수정 칸이 열리면 연필 대신 휴지통(닫기 = 칸 안 `취소`). 끝 한 줄 = 왼쪽 `⊕ 보유 종목 추가` · 오른쪽 `저장`(칸 안 저장 · 삭제를 한 번이라도 눌러야 나옴)"""
    us = [h for h in held if h[0]["m"] == "us"]
    kr = [h for h in held if h[0]["m"] == "kr"]
    foot = (f'<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:46px;padding:6px {dk.ALIGN_PX}px 4px;">'
            f'<a data-ms-add="1" role="button" style="{LINK_ADD}">{WG.M.PLUS_ICON}보유 종목 추가</a>'
            f'<a href="mock_my-page.html" data-ms-save="1" hidden style="{MS.WHITE_BTN}{MS.GO}min-width:96px;text-decoration:none;">저장</a></div>')
    body = "".join(dk.section(t, MS.add_form(rows, k)[0] + foot, tab=t, one_line=True) for t, rows, k in (("미국 종목", us, "us-"), ("한국 종목", kr, "kr-")) if rows)
    # 현금 = 원화 · 달러를 따로 적는다(선택). 추가 매수를 적으면 그 금액만큼 차감 · 매도를 적으면 더한다. 수익률 계산에는 넣지 않고 비중에만 쓴다 (12-19 사용자)
    cinp = ("display:block;width:100%;box-sizing:border-box;height:52px;padding:0 12px;border:1px solid #6B7280;border-radius:8px;font-size:18px;line-height:26px;color:#111;background:#fff;min-width:0;")
    clab = f"display:block;margin:0 0 4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};"
    cash = (f'<div data-cards="1" style="margin:0 0 8px;"><span style="{dk.MULTI}display:block;padding:14px 12px 16px;">'
            f'<span style="display:grid;grid-template-columns:1fr 1fr;gap:6px;"><span><span style="{clab}">원화 (원)</span><input style="{cinp}" inputmode="numeric" value="3,200,000" placeholder="원"></span>'
            f'<span><span style="{clab}">달러 ($)</span><input style="{cinp}" inputmode="decimal" value="1,850.00" placeholder="$"></span></span>'
            + dk.excl_note("추가 매수를 적으면 그 금액만큼 자동으로 차감되고, 매도를 적으면 그 금액만큼 자동으로 더해집니다.", margin="8px 0 0")   # 느낌표 안내 줄 (12-22 사용자)
            + f'<a data-mock="1" data-ms-dirty="1" style="{MS.WHITE_BTN}{MS.GO}width:100%;margin:12px 0 0;">저장</a></span></div>')
    body += dk.section("보유 현금", cash, tab="보유 현금", one_line=True)
    return (joined_css() + '<style>[data-ms-save][hidden]{display:none !important;}</style><span data-lead="1" hidden></span>'
            + body + MS.add_form(held)[1])


def joined_css():
    """고치기 세 칸(`추가 매수 · 매도 · 직접 수정`) = 모의투자 `거래` 탭과 같은 `.seg-row.sl-joined` 스위치.
    편집 화면에는 관심 종목 탭이 없어 그 CSS 가 실리지 않는다 — 원본(종목 모아보기 PAGE_CSS)에서 그 규칙만 뽑아 넣는다(값을 다시 적지 않는다)."""
    return "<style>" + "".join(r.strip() for r in re.findall(r"[^{}]*sl-joined[^{}]*\{[^}]*\}", WG.M.PAGE_CSS)) + "</style>"


def hold_schedule(held):
    """일정 = 다음 실적 발표, 날짜 가까운 순. 종목 줄 한 줄 = 로고 · 이름(굵게 16) · `실적 발표`(가운데 점 뒤 회색), 오른쪽 = 날짜(이름과 같은 16 · 보통 굵기).
    발표 10일 전부터 날짜 앞에 작은 라벨 `D-10` … `D-1` · `D-day` — 오늘 날짜로 페이지에서 센다(주소 끝 ?today=2027-01-20 로 확인) (12-14 밤 사용자)."""
    ev = sorted(((s["ne"], s) for s, _, _ in held if s.get("ne")), key=lambda x: x[0])
    rule = MS.DOT   # 종목 줄 `오늘 · 수익률` 가운데 점과 같은 꼴
    lab = dk.pill("D-0", "area").replace("<span ", '<span data-dday hidden ', 1)
    rows = "".join(f'<span data-ev="{d}" style="{dk.MULTI_ROW}align-items:center;{"" if i == 0 else dk.MULTI_SEP}">'
                   f'<span style="display:flex;align-items:center;min-width:0;flex:1 1 auto;">{dk.ticker_logo(s["s"], 22).replace("vertical-align:-4px;", "vertical-align:0;")}'
                   f'<span style="min-width:0;font-size:16px;line-height:24px;font-weight:700;color:#111;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{esc(s["n"])}</span>{rule}'
                   f'<span style="flex:none;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};white-space:nowrap;">실적 발표</span></span>'
                   f'<span style="flex:none;display:inline-flex;align-items:center;font-size:16px;line-height:24px;font-weight:400;color:#111;white-space:nowrap;padding-left:8px;">{lab}{md(d)}</span></span>'
                   for i, (d, s) in enumerate(ev))
    js = ("<style>[data-dday][hidden]{display:none !important;}</style>"   # 라벨 꼴(inline-block)이 hidden 을 이기던 것
          "<script>(function(){var m=/[?&]today=(\\d{4}-\\d\\d-\\d\\d)/.exec(location.search),t=m?m[1]:new Date(Date.now()+9*36e5).toISOString().slice(0,10);"   # 한국 날짜
          "document.querySelectorAll('[data-ev]').forEach(function(r){var n=Math.round((Date.parse(r.getAttribute('data-ev'))-Date.parse(t))/864e5),l=r.querySelector('[data-dday]');"
          "if(l&&n>=0&&n<=10){l.textContent=n?'D-'+n:'D-day';l.hidden=false;}});})();</script>")
    return (f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{rows}</span></div>' + js) if rows else ""


DIR_KEY = {"긍정": "positive", "부정": "negative", "불확실": "uncertain", "중립": "neutral"}


def hold_newstab(held, ns=""):
    """뉴스 = 보유 종목 뉴스만. 방향 막대 아래 종목 고르기(`전체` · 보유 종목 전부, 최근 7일 건수 많은 순 · 많으면 옆으로 밀기)
    → 위 막대 · 아래 기사 목록이 그 종목 것으로 바뀐다. 뉴스가 없는 종목도 고르기에 두고 막대 자리에 `오늘 0건` 한 줄 (12-17 — 없다는 것도 사실, 건수로 거르지 않는다).
    아래 꼴 = 종목 페이지 `뉴스` 구획 그대로: 방향 막대(오늘 n건 · 펼치면 최근 7일) + 기사 목록(처음 5건 · 더 보기).
    첫 칸 `Newfact` = 종목마다 건수를 더한 막대 + 기사를 시각순으로 섞고 시각 줄 앞에 종목 이름(같은 기사가 두 종목에 걸리면 한 번).
    막대 방향 말 = 상승팩트 · 하락팩트(dk.DIR_FACT — 홈 · 오늘의 Newfact 와 같은 말, 12-17 사용자).
    목업 자료 = 종목 페이지 목업(stock-radar · kr-stocks output)의 뉴스 구획. 목업이 없는 종목은 빠진다.
    실제 = 종목 페이지가 이미 만드는 뉴스 자료를 종목마다 읽어 합친다(새 수집 없음)."""
    per, ul = [], None
    for s, _, _ in held:
        f = os.path.join(EXP, "stock-radar" if s["m"] == "us" else "kr-stocks", "output", f'mock_{s["s"].split(".")[0]}.html')
        t = open(f, encoding="utf-8").read() if os.path.exists(f) else ""
        i = t.find(">뉴스</h2>")
        if i < 0:   # 실제는 보유 종목마다 뉴스 자료가 있다. 목업에서는 자료가 없는 종목이 `0건` 보기 노릇을 한다
            print(f"[MY] {s['n']} 종목 페이지 목업 없음 — 0건 칸으로 넣음")
            per.append((s, {}, {}, []))
            continue
        sec = t[i:t.find("<h2", i + 10)]
        today, week, items = {}, {}, []
        bars = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", sec[sec.find('data-bars="1"'):sec.find("</details>")]))
        for m in re.finditer(r"(오늘|최근 7일) (\d+)건(.*?)(?=(?:오늘|최근 7일) \d+건|$)", bars):
            n, box = int(m.group(2)), (today if m.group(1) == "오늘" else week)
            for k, v in re.findall(r"(긍정|부정|불확실|중립) (\d+)%", m.group(3)):
                box[DIR_KEY[k]] = box.get(DIR_KEY[k], 0) + round(n * int(v) / 100)
        u = re.search(r'<ul data-more-list="1"[^>]*>', sec)
        if u:
            ul = ul or u.group(0)
            for li in re.findall(r'<li style="[^"]*">.*?</li>', sec[u.end():sec.find("</ul>", u.end())], re.S):
                tm = re.search(r'(<span style="color:#6B7280;font-size:14px;[^"]*">)(\d\d\.\d\d \d\d:\d\d)', li)
                items.append((tm.group(2) if tm else "", tm.start(2) if tm else -1, li))
        per.append((s, today, week, items))   # 0건 종목도 그대로 — 고르기에서 빼지 않는다
    if not per:
        return ""
    per.sort(key=lambda x: -sum(x[2].values()))   # 최근 7일 건수 많은 종목부터
    ul = ul or '<ul data-more-list="1" data-shown="5" data-step="10" data-noun="뉴스" style="margin:0 0 8px;padding:0;list-style:none;">'

    def listing(items, name=None):
        out, seen = [], set()
        for tm, at, li in sorted(items, key=lambda x: x[0], reverse=True):
            key = re.sub(r"<[^>]+>", "", li)[:60]
            if key in seen:   # 같은 기사가 두 종목에 걸리면 한 번만
                continue
            seen.add(key)
            nm = name(li) if name else ""
            out.append(li[:at] + nm + li[at:] if nm and at >= 0 else li)
        line = "box-shadow:inset 0 1px 0 #E2E8F0;"   # 기사 사이 가로 구분선 — 종목 페이지는 첫 줄만 없음. 섞은 뒤 다시 매김(원래 첫 줄이던 기사가 가운데 오면 선이 빠지던 것)
        out = [re.sub(r"padding:\d+px 6px", "padding:19px 6px" if i else "padding:18px 6px", li.replace(line, ""), count=1) for i, li in enumerate(out)]
        out = [li if i == 0 else li.replace('line-height:35px;', 'line-height:35px;' + line, 1) for i, li in enumerate(out)]
        return ul + "".join(out) + "</ul>" if out else ""

    def add(a, b):
        return {k: a.get(k, 0) + b.get(k, 0) for k in set(a) | set(b)}

    t_all, w_all, every, owner = {}, {}, [], {}
    for s, td, wk, items in per:
        t_all, w_all = add(t_all, td), add(w_all, wk)
        every += items
        for _, _, li in items:
            owner.setdefault(li, s["n"])
    panes = [("all", "Newfact", (dk.direction_bars(t_all, w_all, "오늘은 보유 종목을 다룬 뉴스가 없습니다.", names=dk.DIR_FACT), listing(every, lambda li: f"{esc(owner[li])} · ")))]
    panes += [(s["s"], s["n"], (dk.direction_bars(td, wk, "오늘은 이 종목을 다룬 뉴스가 없습니다.", names=dk.DIR_FACT, zero=True), listing(items))) for s, td, wk, items in per]
    btns = "".join(f'<button class="seg" type="button" data-nf="{esc(k)}" aria-selected="{"true" if i == 0 else "false"}" style="flex:none;">{esc(n)}</button>'
                   for i, (k, n, _) in enumerate(panes))
    if ns:   # 모의투자 = `뉴스 · 일정` 알약 줄 아래 셋째 줄 → 스위치 꼴
        pills = ('<div style="overflow-x:auto;margin:4px 0 2px;scrollbar-width:none;-webkit-overflow-scrolling:touch;">'   # 종목이 많으면 이 줄만 옆으로 밀기(화면은 그대로)
                 f'<div class="mkt-tabs seg-row" role="tablist" aria-label="뉴스 종목" style="display:inline-flex;flex-wrap:nowrap;margin:0;max-width:none;">{btns}</div></div>')
    else:    # 뉴스 페이지 = 1단 탭 바로 아래 → 테두리 탭(콘텐츠 탭 꼴, 12-16 사용자: 셋째 줄 스위치 꼴 X). 많으면 옆으로 밀기
        pills = CONTENT_CSS + f'<div class="seg-row sl-joined sl-content" role="tablist" aria-label="뉴스 종목" style="margin:12px 0 4px;">{btns}</div>'
    panes = [(ns + k, n, b) for k, n, b in panes]   # 보유 종목 · 모의투자 두 칸이 한 화면에 — 고르기가 서로 섞이지 않게
    pane = lambda part: "".join(f'<div data-nfp="{esc(k)}"{"" if i == 0 else " hidden"}>{part(b)}</div>' for i, (k, _, b) in enumerate(panes))   # noqa: E731
    return '<div data-nfg="1">' + pane(lambda b: b[0]) + pills + pane(lambda b: b[1]) + '</div>'


# ─────────────── 보유 종목 차트 보기 ───────────────
def hold_view(rows, m, pen=True, bell=None, swipe=False):
    """미국 · 한국 종목 탭 본문 = 위 스위치(차트 | 가격 · 네 칸 | 두 칸 · 일봉 | 주봉, 관심 종목과 같은 꼴 · 같은 CSS) + 차트 칸 + 종목 줄.
    스위치 · 차트는 HOLD_JS 가 그린다. 고른 보기는 미국 · 한국 탭이 같이 따른다(관심 종목처럼 한 번 고르면 그대로)."""
    info = {}
    for s, _, _ in rows:
        chg = s["p"]["chg"] or 0
        info[s["s"]] = {"n": s["n"], "l": dk.ticker_logo(s["s"], 22), "pc": MS.updown(chg, f"{abs(chg):.1f}%", 14),
                        "p": MS.money(s["p"]["c"], "us") if m == "us" else MS.won(s["p"]["c"])}
    data = html_attr(json.dumps(info, ensure_ascii=False, separators=(",", ":")))
    note = (f'<span data-hc-note hidden style="display:inline-flex;align-items:center;gap:4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};white-space:nowrap;">'
            f'{TREND_TIP}추세는 200일 평균선 기준</span>')   # ? 아이콘은 글자 앞 (12-16 사용자)   # 연필 앞 = 종목 줄 `▲상승추세 · ▼하락추세` 가 무엇인지 (12-14 밤 사용자). 판정은 둘뿐 — 종가가 200일 평균선 위 · 아래
    note = ""   # 추세 문구 = 목록 끝 `종가 기준` 줄로 합침 — MY · 모의투자 둘 다 (12-16 사용자)
    bell = pen if bell is None else bell   # 모의투자 = 연필 없이 종 · 알림만 (12-22 사용자: 보유 종목과 같은 기능)
    n = MS.alert_count(rows) if bell else 0   # 종 버튼 숫자 = 알림이 있는 종목 수 (12-20 사용자)
    akey = (("" if pen else "mi:") + MS.alert_key(rows)) if bell else ""   # 본 표식 = MY · 모의투자 따로
    close = f' data-close="{md(dk.kst_close_day(max(s["p"]["d"] for s, _, _ in rows), m.upper()))} 종가"' if swipe and rows else ""   # 시안 = 연필 앞 `11월 19일 종가` (12-22 사용자: 실시간 가격이 아님을)
    return (f'<div data-hc-box="{m}"{close}{"" if pen else " data-nopen"} data-alerts="{n}" data-akey="{html_attr(akey)}" data-info="{data}">{note}<div data-hc-sw></div><div data-hc-grid style="position:relative;"></div>'
            f'<div data-hc-list>{MS.stock_rows(rows, m, trend=not swipe, alerts=bell, swipe=swipe).replace('style="margin:0 0 8px;"', 'style="margin:0;"', 1)}</div></div>')   # 아래 안내 줄 위 여백 = 차트 칸과 같게 (12-16 사용자)


def html_attr(t):
    import html as H
    return H.escape(t, quote=True)


def hold_holders(held):
    """보유 종목마다 화면 밖 봉차트 칸([data-candle] · data-hc) — 작은 차트가 이 일봉을 읽고, 두 칸 보기 · 전체 화면은 이 칸을 그대로 쓴다.
    목업 자료 = 관심 종목과 같게 종목 페이지 목업의 실제 일봉, 없으면 간단 종목 파일 종가로 만든 근사(시가 = 전날 종가)."""
    import html as H
    out = ""
    for s, _, _ in held:
        m, code = s["m"], s["s"].split(".")[0]
        f = os.path.join(EXP, "stock-radar" if m == "us" else "kr-stocks", "output", f"mock_{code}.html")
        d = None
        if os.path.exists(f):
            mm = re.search(r'data-candle="([^"]*)"', open(f, encoding="utf-8").read())
            if mm:
                d = json.loads(H.unescape(mm.group(1)))
                d.pop("avg", None)
        if d is None:
            raw = WG.M.git_show(f"origin/quick-{m}:{m}/{code}.json")
            c = [round(float(v), 2) for v in (json.loads(raw).get("px") or [])] if raw else []
            if len(c) > 5:
                d = {"name": s["n"], "dec": 2 if m == "us" else 0,
                     "bars": [[f"2026-01-{1 + i % 28:02d}", c[i - 1], max(c[i - 1], c[i]), min(c[i - 1], c[i]), c[i], 0] for i in range(1, len(c))]}
        if d:
            out += f'<div data-candle="{H.escape(json.dumps(d, ensure_ascii=False, separators=(",", ":")), quote=True)}" data-hc="{H.escape(s["s"])}" style="min-height:300px;"></div>'
        else:
            print(f"[MY] {s['n']} 일봉 없음 — 차트 칸 빈칸")
    return f'<div class="hc-hold" aria-hidden="true">{out}</div>'


# ─────────────── 관심 종목 탭 ───────────────
WG_TAIL = []   # 관심 탭 스크립트 · CSS — 이 화면에 관심 탭이 있을 때만 붙인다



def watch_tab(has):
    """종목 모아보기 `관심` 탭 그대로(stock-lists/mock_watch_groups.py — 그룹 알약 · 차트 | 가격 · 종목 편집 · 빈 화면 문구).
    나라 = 종목 모아보기와 같이 고른 홈(as-home-mkt), 목업은 미국.
    빈 화면만 MY 쪽에서 바꾼다 — 보유 종목 빈 화면과 같은 차례(제목 두 줄 · 그림 · 주황 버튼 · 점 줄 · 무엇을 하나요), 12-18 사용자.
    `이 기기에서 최근 본 종목` 아래 칸과 검색 팝업(data-sl-add)은 종목 모아보기 것을 그대로 쓴다."""
    body, tail = WG.watch_parts("us", "watch" if has else "empty")
    WG_TAIL[:] = [tail]
    if has:
        return body
    btn = orange_btn("종목 검색해서 담기", '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>', 'data-sl-add')
    new_empty = empty_screen("아직 담은 종목이 없네요.<br>눈여겨보는 종목을 담아 보세요!", "my_empty_watch", btn)
    a = body.index('<div data-sl-empty')
    a = body.index(">", a) + 1
    b = body.index('<div style="display:flex;align-items:center;gap:6px;margin:8px 0 0;', a)   # `이 기기에서 최근 본 종목` 머리
    c = body.index("</div>", b) + len("</div>")
    head = (f'<div style="display:flex;align-items:center;margin:38px 0 0;padding:0 {dk.ALIGN_PX}px 12px;border-bottom:1px solid #E2E8F0;">{dk.CHART_TITLE}이 기기에서 최근 본 종목</span></div>')   # 버튼과 30 + 20 (12-18 사용자) · 아래 구분선은 옛 제목 그대로
    return body[:a] + new_empty + head + body[c:]


# ─────────────── 내가 쓴 글 탭 ───────────────
def login_block(title, sub):
    return (f'<div style="text-align:center;padding:32px 6px 8px;"><div style="font-size:17px;line-height:26px;color:#111;">{esc(title)}</div>'
            f'<div style="font-size:15px;line-height:24px;color:{GRAY};margin:4px 0 0;">{esc(sub)}</div></div>'
            f'<a data-mock="1" style="{MS.WHITE_BTN}width:100%;margin:12px 0 0;gap:8px;">{MS.G_LOGO}<span>Google 계정으로 로그인</span></a>')


def posts_tab(signed):
    """댓글 프로필 화면의 `내가 쓴 글 | 댓글` 탭과 목록 그대로 — 프로필 머리(그림 · 별명)는 MY 제목 줄이 맡아 뺀다."""
    if not signed:   # 모의투자 빈 탭처럼 화면 가운데 — 제목 두 줄 · 그림 · 구글 로그인 버튼만 (12-18 사용자)
        btn = (f'<a data-mock="1" style="{MS.WHITE_BTN}width:calc(52% + 30px);box-sizing:border-box;margin:14px auto 0;gap:8px;">{MS.G_LOGO}<span>Google 계정으로 로그인</span></a>')   # 글이 길어 다른 버튼보다 30 넓게 (12-18 사용자)
        return empty_screen("아직 쓴 글이 없네요.<br>생각을 한 줄 남겨 보세요!", "my_empty_posts", btn, center=True)
    s = mc.profile_page(tab="post")
    body = s[s.index('<div class="cv-stk-tabs cv-prof-tabs"'):-len("</div></div>")]
    body = body.replace('href="mock_comments_', f'href="{CM}mock_comments_').replace('src="avatars/', f'src="{CM}avatars/').replace('src="stickers/', f'src="{CM}stickers/')
    m = re.match(r'<div class="cv-stk-tabs cv-prof-tabs"[^>]*>.*?</div><div data-ppanel="post">(.*)</div><div data-ppanel="reply"[^>]*>(.*)</div>$', body, re.S)
    assert m, "댓글 프로필 탭 꼴이 바뀜"
    return f'<div class="comments">{subtabs("post", [("내가 쓴 글", m.group(1)), ("댓글", m.group(2))], top=16)}</div>'


# ─────────────── 내 전망 탭 ───────────────
def fc_tab(signed):
    """전망 시나리오 `내 기록` 화면 본문 그대로(맞힌 전망 카드 · 달마다 목록 · 쪽 번호, 기록 | 성적표 탭). 별명 줄은 MY 제목 줄과 겹쳐 뺀다."""
    if not signed:
        return fc_empty()
    return subtabs("fc", [("기록", fc_body("mock_myfc_mine.html")), ("성적표", fc_body("mock_myfc_report.html"))], top=16)


# 내 전망 시나리오 처음 화면 (12-21 사용자: 상단 판 → 쓰면 얻는 것 → 쓰는 법 — 얻는 것이 쓰는 법보다 먼저)
# 얻는 것 넷 = 느낌이 또렷해진다 · 금액을 걸지 않고 결과를 본다 · 다른 회원의 생각 · 나를 알게 된다
FC_GET = (("내 생각은 실제로 맞았을까?", "금액을 걸지 않고, 정한 날까지의 종가로 결과를 확인합니다."),
          ("내 생각에는 근거가 있을까?", "기사와 데이터에서 내 생각을 뒷받침하는 이유를 찾아 담습니다."),
          ("나는 어떤 투자자일까?", "쌓인 기록으로 내가 자주 고르는 이유와 잘 맞히는 쪽을 보여 줍니다."),
          ("다른 회원은 어떻게 생각할까?", "같은 종목을 나와 반대로 본 회원의 이유를 나란히 봅니다."))
FC_GET_SIZE = (82, 77, 91, 91)   # 카드 그림 크기 — 맞았을까 10% · 근거 15% 작게 → 넷 다 10% 더 작게(12-21 사용자)
STEP_TINT = ("#FFEDD5", "#EA580C")   # 걸음 줄 원 아이콘 = 연한 주황 바탕 · 주황 선(제목 강조 · 쓰기 버튼과 같은 주황)
FC_HOW_ICON = ("target", "trend", "news", "calendar")   # 쓰는 법 걸음 줄 앞 아이콘 — 대상 · 방향과 폭 · 이유 · 결과
FC_HOW = (("전망할 종목을 골라 보세요", "지수 · 업종 · 개별 종목 가운데 내 생각을 걸어 볼 대상을 고릅니다."),
          ("얼마나 오를지, 내릴지 정해 보세요", "방향 · 폭 · 기간을 정합니다. 예를 들어 1개월 안에 5% 이상 상승처럼요. 지난 10년에 그만큼 움직인 횟수도 함께 보입니다."),
          ("이유를 골라 담아 보세요", "오를 이유 · 내릴 이유를 기사와 데이터에서 미리 모아 보여 드립니다. 내 생각과 맞는 것을 고르면 시나리오가 됩니다."),
          ("맞았는지 저절로 알려 드려요", "정한 날까지 종가가 그 폭에 이르렀는지 확인해 기록에 남깁니다."))
# 쓰기 전에 망설이는 것 — 정해진 규칙만 (전망 기획 3절 6 · 7 · 8 · 13번)
FC_ASK = (("주식을 잘 몰라도 쓸 수 있나요?", "기사와 데이터에서 모아 둔 상승 이유 · 하락 이유 가운데 내 생각과 맞는 것을 고르고, 내 생각을 한 줄만 적어도 됩니다."),
          ("쓴 시나리오는 누가 보나요?", "시나리오와 이유는 별명으로 공개됩니다. 성적표는 공개를 켜야 다른 회원에게 보입니다."),
          ("쓴 뒤에 생각이 바뀌면 어떻게 하나요?", "쓴 시나리오는 고치거나 지울 수 없습니다. 생각이 바뀌면 새 시나리오를 씁니다."),
          ("하루에 몇 개까지 쓸 수 있나요?", "하루 3개까지 쓸 수 있습니다. 같은 대상 · 같은 기간은 결과가 나오기 전까지 1개만 씁니다."))


FC_HERO = ("my_fc_hero_3", "#E2EADD")   # 상단 판 그림 = 들판 위 첫 장(12-21 사용자 확정, 원본 my-stocks/src/my_fc_hero_3.png) · 판 색 = 그림 맨 아래 색을 흰색 쪽으로 83%


def fc_empty(write=None, see=None):
    """see = 투자자 전망 주소 — 주면 큰 버튼 아래에 `다른 투자자 전망 보기`, 그 아래 점선 없이 바로 그림 카드 구획.
    write = 발행 페이지(my-forecast/publish_forecast_page.py)의 글쓰기 주소 — 주면 아직 열지 않은 성적표 이야기(`누가 보나요` 둘째 문장)를 뺀다.
    로그인 안 함 · 아직 쓴 시나리오 없음 — 보유 종목 빈 화면 · 모의투자 시작 전과 같은 차례:
    상단 판(들판 위 첫 장 그림 · 큰 제목 · 보조 문장 · `내 전망 시나리오 쓰기`, 버튼 아래 작은 줄 없음) → 그림 카드 `쓰면 이런 게 좋아요`(앞 나침반 38)
    → 걸음 줄 `이렇게 써 보세요`(앞 메모 아이콘 · 제목 아래 여백 15 더함 · 원 아이콘 연한 주황) → 회색 판 묻고 답하기 `쓰기 전에 궁금한 것`(앞 물음표 아이콘). 구획마다 꼴을 달리한다(12-21 사용자).
    보조 문장 = 맞춰 가며 투자 감각을 키운다(12-21 사용자 문구 그대로 — 다큐 · 영화 비유는 라벨 설명 없이 읽으면 어색해 뺌)."""
    img, sky = FC_HERO
    pen = '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M14 6l4 4"/>'
    btn = hero_btn(f'<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true" style="flex:none;display:block;margin-right:6px;">{pen}</svg>내 전망 시나리오 쓰기',
                   f'href="{write or FC + "mock_myfc_write-d.html"}"')
    if see:
        btn += hero_link("다른 투자자 전망 보기", f'href="{see}"')
    btn = btn.replace("width:60%;", "width:60%;min-width:220px;")   # 좁은 폰(360)에서도 `쓰기`가 끊기지 않게
    asks = [(q, a.replace(" 성적표는 공개를 켜야 다른 회원에게 보입니다.", "") if write else a) for q, a in FC_ASK]
    return (hero_part(img, sky, '내가 생각한 <span style="color:#EA580C;">전망</span><br><span style="color:#EA580C;">시나리오</span>를 써 보세요',
                      '전망 시나리오를 맞춰 가며<br>내 <span style="color:#EA580C;">투자 감각</span>을 키워 보세요!', btn,   # 보조 문장 강조 = `투자 감각` 주황(큰 제목 강조와 같은 색)
                      family="my_fc_title", bleed_top=0, sticky=True)
            + cards_part("쓰면 이런 게 좋아요", prop_icon("p_compass", 38),   # 제목 앞 = 나침반 소품, 다른 제목 아이콘(36)보다 5% 크게
                          FC_GET, MY_IMG, "my_fc_get", FC_GET_SIZE, line=not see)
            + steps_part("전망 시나리오 이렇게 써 보세요", "memo", FC_HOW, FC_HOW_ICON, 14 + 15, STEP_TINT)
            + qa_part("쓰기 전에 궁금한 것", asks)
            + '<div style="height:12px;"></div>')


def fc_body(name):
    """전망 시나리오 화면 본문 — 위 `기록 | 성적표` 밑줄 탭은 MY 하위 탭이 맡아 뺀다."""
    p = open(os.path.join(EXP, "my-forecast", "output", name), encoding="utf-8").read()
    op = '<div class="post-body entry-content">'
    a = p.index(op) + len(op)
    body = p[a:p.index('</div><div class="post-share-buttons', a)]
    body = re.sub(r'<span data-title-back="[^"]*"[^>]*></span>', "", body)
    body = re.sub(r'<div class="mf-me">.*?</div>', "", body, count=1, flags=re.S)
    body = re.sub(r'<div class="mf-open-row">.*?</button></div>', "", body, count=1, flags=re.S)   # 성적표 공개 스위치 = 설정 페이지로
    body, n = re.subn(r'<div class="rt-tabs" role="tablist"[^>]*>.*?</div>', "", body, count=1, flags=re.S)
    assert n == 1, f"{name} 기록 | 성적표 탭을 못 찾음"
    body = re.sub(r'((?:src|href|data-href)=")(grade/|mock_myfc_)', lambda m: m.group(1) + FC + m.group(2), body)
    body = body.replace("url(grade/", f"url({FC}grade/")
    return body


# ─────────────── 설정 페이지 (톱니바퀴) ───────────────
SET_PAGE = "mock_my-page-settings.html"         # 톱니바퀴 → 설정 = 따로 한 페이지(창 아님). 뒤로 가기 = MY
SET_GUEST = "mock_my-page-settings-guest.html"  # 로그인 안 함
SW_ON = "#FF9F0A"   # 켠 스위치 = 밝은 주황(노랑 쪽, 12-22 사용자 — 옛 #F97316)


def set_card(rows):
    """설정 줄 묶음 = 흰 카드 하나, 줄 사이 가로선."""
    return (f'<div data-cards="1" style="margin:0 0 8px;"><span style="{dk.MULTI}">'
            + "".join(f'<span style="{dk.MULTI_ROW}{"" if i == 0 else dk.MULTI_SEP}white-space:normal;">{r}</span>' for i, r in enumerate(rows))
            + '</span></div>')


def set_name(name, sub=""):
    return (f'<span style="min-width:0;"><span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;">{name}</span>'
            + (f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{GRAY};word-break:keep-all;">{sub}</span>' if sub else "")
            + '</span>')


def set_sw(name, sub, on=False):
    """켜고 끄는 줄 — 오른쪽 스위치(누르면 바뀜)."""
    return (set_name(name, sub)
            + f'<button type="button" role="switch" aria-checked="{"true" if on else "false"}" aria-label="{name}" data-set-sw '
            f'style="flex:none;position:relative;width:43px;height:25px;padding:0;border:0;border-radius:13px;background:{SW_ON if on else "#CBD5E1"};cursor:pointer;">'   # 48 × 28 → 10% 작게 (12-22 사용자)
            f'<i style="position:absolute;left:{20 if on else 2}px;top:2px;width:21px;height:21px;border-radius:50%;background:#fff;transition:left .15s;"></i></button>')


def set_link(name, right="", href=None):
    """다른 화면으로 가는 줄 — 오른쪽 보조 글 + 꺾쇠."""
    go = f'href="{href}"' if href else 'data-mock="1"'
    return (f'<a {go} style="display:flex;justify-content:space-between;align-items:center;gap:12px;width:100%;color:#111;text-decoration:none;cursor:pointer;">'
            + set_name(name) + f'<span style="display:flex;align-items:center;gap:4px;font-size:{dk.TINY};color:{GRAY};white-space:nowrap;">{right}{CHEV}</span></a>')


def set_act(name, key, danger=False):
    """그 자리에서 실행하는 줄(로그아웃 · 지우기 · 탈퇴 · 다시 시작) — 다른 화면으로 가지 않으므로 꺾쇠 없음, 누르면 확인 창. 되돌릴 수 없는 일 = 상승색 글자(dk.BTN_DANGER 와 같은 색)."""
    return (f'<a role="button" data-mi-open="{key}" style="display:block;width:100%;font-size:16px;line-height:24px;font-weight:700;'
            f'color:{dk.UP if danger else "#111"};text-decoration:none;cursor:pointer;">{name}</a>')


def confirm_pop(key, title, char, lines, ok, danger=False, html=False):
    """확인 창 — 캐릭터 + 제목 묶음(창 가운데) · 점 목록 · 버튼 줄 위 36 · `취소 | 실행` = 공용 알림창 버튼(.cv-tbtns), 되돌릴 수 없으면 실행만 상승색."""
    lis = "".join(dk.dot_li(t if html else esc(t), margin="0 0 8px") for t in lines)   # html = 줄에 색 · 굵게가 든 것(다시 시작 회차 수익률)
    return (f'<div data-mi-pop="{key}" hidden style="position:fixed;inset:0;z-index:60;background:rgba(15,23,42,.45);display:flex;align-items:center;justify-content:center;padding:16px;overscroll-behavior:contain;touch-action:none;">'
            '<div class="cv-tdlg tbA" style="width:100%;max-width:420px;box-sizing:border-box;background:#fff;border:3px solid #111;border-radius:24px;padding:20px;box-shadow:0 8px 24px rgba(0,0,0,.18);">'   # 캐릭터 알림창(.cv-toast)과 같은 진한 외곽선 (12-22 사용자)
            f'<div style="display:flex;align-items:center;justify-content:center;gap:10px;margin:0 0 12px;"><img src="{STK.format(char)}" alt="" width="64" height="64" style="flex:none;width:64px;height:64px;object-fit:contain;{"transform:translateY(-8px);" if char == "down_noear" else ""}">'
            f'<div style="font-size:19px;line-height:28px;font-weight:700;color:#111;word-break:keep-all;overflow-wrap:normal;text-wrap:balance;">{title}</div></div>'   # 제목 = 낱말 단위로 꺾음 · 줄 길이 고르게 (12-22 사용자)
            f'<ul style="margin:0;padding:0;list-style:none;font-size:16px;color:#333;word-break:keep-all;">{lis}</ul>'
            # 버튼 = 공용 캐릭터 알림창 버튼(.cv-tbtns · 아니요 .cv-tno · 실행 .cv-tyes, tbA = 1px · `기` 왼쪽 +1) — 위 36 도 공용 값. 되돌릴 수 없으면 실행만 상승색
            f'<span class="cv-tbtns"><button class="cv-tno" type="button" data-mi-close="1">취소</button>'
            f'<button class="cv-tyes" type="button" data-mi-close="1"{f' style="border-color:{dk.UP};color:{dk.UP};"' if danger else ""}>{esc(ok)}</button></span></div></div>')


def confirm_pops(signed):
    """설정 · 모의투자 페이지의 확인 창 넷(다시 시작 · 로그아웃 · 이 브라우저에서 모두 지우기 · 탈퇴)."""
    css = "".join(l for l in re.findall(r"[^\n]*\n", mc.CSS) if re.search(r"cv-tdlg|cv-tbtns|cv-tno|cv-tyes", l) and not re.search(r"cv-toast|tdv-|\.tc|\.tt", l))   # 버튼 줄 CSS 만
    out = ("<style>" + css.replace("<style>", "") + "[data-mi-pop][hidden]{display:none !important;}</style>"
           + confirm_pop("reset", "다시 시작할까요?", "mid_explain", [
               "보유 종목 · 현금 · 체결 대기 주문이 지워지고 10억원으로 시작합니다.",
               f'지금 회차(1회차 · <b style="color:{dk.DOWN};white-space:nowrap;"><span style="font-size:{dk.tri_px(16)}px;vertical-align:1px;margin-right:2px;">▼</span>2.4%</b>)는 기록에 남습니다.',   # 수익률 = 굵게 · 증감 색, 삼각형 = 사이트 규칙 dk.tri_px(숫자 16 × 71% = 11) (12-22 사용자)
               "그 회차에 낼 세금은 빠지지 않고 기록으로만 남습니다.",
               "2026년에 남는 다시 시작은 1번입니다."], "다시 시작", True, html=True)
           + confirm_pop("wipe", "이 브라우저의 내용을<br>모두 지울까요?", "down_noear", [   # 캐릭터 = 탈퇴 창과 같은 그림 (12-22 사용자)
               "보유 종목 · 관심 종목 · 홈 첫 화면 · 매수 · 매도 기록이 지워집니다.",
               "지운 내용은 되돌릴 수 없습니다."] + (["댓글 · 전망 시나리오 · 모의투자 기록은 계정에 남습니다."] if signed else []), "모두 지우기", True))
    if signed:
        out += (confirm_pop("logout", "로그아웃할까요?", "up_walk", [
                    "보유 종목 · 관심 종목 · 모의투자 기록이 화면에서 사라집니다.",
                    "이 브라우저에서 같은 계정으로 다시 로그인하면 그대로 나옵니다."], "로그아웃")
                + confirm_pop("leave", "탈퇴할까요?", "down_noear", [
                    "댓글 · 전망 시나리오 · 모의투자 기록이 모두 지워집니다.",
                    "이 브라우저의 보유 종목 · 관심 종목도 지워집니다.",
                    "지운 내용은 되돌릴 수 없습니다."], "탈퇴하기", True))
    return out


def mi_settings():
    """모의투자 설정 카드 — MY 설정 페이지 `모의투자` 구획과 모의투자 페이지 `설정` 탭이 같이 쓴다. 다시 시작 = 줄 하나 + 버튼(누르면 확인 창)."""
    left, total = 2, 2
    again = (set_name("다시 시작", f"10억원으로 돌아가고, 지금 회차 기록은 남습니다. 해마다 1월 1일에 {total}번 · 올해 {left}번 남았습니다.")
             + f'<a role="button" data-mi-open="reset" style="{dk.BTN_DANGER}display:inline-flex;align-items:center;justify-content:center;flex:none;padding:6px 12px;font-size:14px;line-height:20px;text-decoration:none;">다시 시작</a>')
    return set_card([
        set_sw("모의투자 켜기", "끄면 종목 페이지의 매수 · 매도 줄과 하단 메뉴의 모의투자 칸이 숨고, 지갑 · 기록은 남습니다.", True),
        set_sw("내 수익 공개 (순위 참가)", PUB_SUB, True),
        set_sw("성적표 공개", "켜면 내 프로필과 순위에서 다른 회원이 내 성적표를 봅니다."),
        again])


def settings_page(signed):
    """설정 = 흩어져 있던 설정을 한 페이지에 모음 — 기능 차례(프로필 · 보유 종목 · 모의투자 · 전망 시나리오 · 홈 화면 · 계정).
    공개 스위치는 기능마다 그 구획 안에: 보유 종목 공개 · 매수 가격대 공개 / 모의투자 내 수익 공개 · 성적표 공개 / 전망 시나리오 성적표 공개.
    성적표 탭 위 · 전망 성적표 위의 공개 스위치는 여기로 옮겨 그 자리에서 뺐다. 모의투자 페이지 `설정` 탭은 그대로 둔다(같은 부품).
    로그인 안 함 = 서버에 올리지 않는 것만(매수 가격대 공개 · 홈 화면 · 옮기기 · 지우기) + 로그인 줄."""
    band = set_sw("매수 가격대 공개", "종목 · 매수 가격대만 보냅니다. 수량 · 금액 · 별명은 보내지 않습니다.")
    seg = ('<div class="mkt-tabs seg-row" role="tablist" aria-label="홈 첫 화면" style="flex:none;">'
           '<button class="seg" type="button" data-set-home aria-selected="true">미국</button>'
           '<button class="seg" type="button" data-set-home aria-selected="false">한국</button></div>')
    home = '<div style="height:16px;"></div>' + "".join([set_card([set_name("홈 첫 화면", "홈을 열면 먼저 보이는 시장입니다. 보유 종목 · 모의투자의 미국 · 한국 순서도 이 시장이 먼저입니다.") + seg])])   # 제목 `홈 화면` 없음 — 줄 이름 `홈 첫 화면` 과 겹침 (12-27 사용자)
    if not signed:
        return ('<span data-lead="1" hidden></span>'
                + dk.section("보유 종목", set_card([band]), one_line=True) + home
                + dk.section("계정", set_card([set_link("로그인", "댓글 · 전망 시나리오 · 모의투자"), set_link("다른 기기로 옮기기", "", SEND_PAGE),
                                              set_act("이 브라우저에서 모두 지우기", "wipe", True)]), line=False, one_line=True))
    prof = (f'<div data-cards="1" style="margin:0 0 8px;"><span style="{dk.MULTI}"><span style="{dk.MULTI_ROW}white-space:normal;">'
            f'<span style="display:flex;align-items:center;gap:12px;min-width:0;"><img src="{CM}avatars/{ME_AVA}.webp" alt="" width="48" height="48" '
            'style="flex:none;width:48px;height:48px;border-radius:50%;object-fit:cover;background:#F1F5F9;">'
            f'<b style="font-size:17px;line-height:26px;color:#111;">{esc(ME)}</b>{FC_GRADE}</span>'
            f'<a href="{CM}mock_comments_profile.html" style="{MS.WHITE_BTN}flex:none;font-size:14px;padding:6px 12px;">편집</a></span></span></div>')
    return ('<span data-lead="1" hidden></span>'
            + "<style>" + MF.GRADE_ICON_CSS + MF_GR_CSS + "</style>" + prof   # 프로필 = 구획 제목 없이 카드만 · 별명 옆 전망 시나리오 등급 라벨
            + dk.section("보유 종목", set_card([
                set_sw("보유 종목 공개", "켜면 내 프로필에서 다른 회원이 종목과 수익률을 봅니다. 수량 · 금액은 보이지 않습니다."), band]), one_line=True)
            + dk.section("모의투자", mi_settings(), one_line=True)
            + dk.section("전망 시나리오", set_card([set_sw("성적표 공개", "켜면 내 프로필에서 다른 회원이 내 전망 성적표를 봅니다.")]), one_line=True)
            + home
            + dk.section("계정", set_card([set_link("다른 기기로 옮기기", "", SEND_PAGE),   # 로그아웃 = 제목 줄 오른쪽(title_js out)
                                          set_act("이 브라우저에서 모두 지우기", "wipe", True), set_act("탈퇴하고 모든 내용 지우기", "leave", True)]), line=False, one_line=True))


MF_GR_CSS = (".mf-gr{flex:none;padding:1px 8px;border-radius:10px;background:#F1F5F9;font-size:13px;line-height:20px;color:#475569;white-space:nowrap;}"
             ".mf-gr .gi{display:inline-block;}.mf-gr .gi img{display:block;width:100%;height:100%;}")   # 전망 시나리오 등급 라벨(mock_my_forecast 와 같은 꼴)
SET_JS = ("<script>document.addEventListener('click',function(e){var s=e.target.closest('[data-set-sw]'),h=e.target.closest('[data-set-home]');"
          "if(s){var on=s.getAttribute('aria-checked')!=='true';s.setAttribute('aria-checked',on);s.style.background=on?'" + SW_ON + "':'#CBD5E1';s.firstChild.style.left=on?'20px':'2px';}"
          "if(h)h.parentNode.querySelectorAll('[data-set-home]').forEach(function(x){x.setAttribute('aria-selected',x===h);});});</script>")


def title_js(signed, edit=False, title=None, back=None, sub="", out=False):
    """제목 줄: 뒤로 가기(테마 그대로) 뒤 `MY` 자리에 캐릭터 그림 + 별명 · 오른쪽 종(전체 메뉴 앞). 테마가 제목 줄을 만든 뒤(load) 고친다."""
    who = (f'<img src="{CM}avatars/{ME_AVA}.webp" alt="" width="32" height="32" style="flex:none;width:32px;height:32px;border-radius:50%;object-fit:cover;background:#F1F5F9;">'
           f'<span>{esc(ME)}</span>') if signed else (
           f'<span style="flex:none;display:flex;align-items:center;justify-content:center;width:32px;height:32px;border-radius:50%;background:#F1F5F9;color:#6B7280;">'
           f'<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICON_MY}</svg></span>'
           f'<span data-mock="1">로그인</span>')
    if edit:   # `보유 종목 편집` · `모의투자` 화면 = 제목 글자만(내 그림 · 별명 · 톱니바퀴 없음)
        # sub = 제목 뒤 작은 라벨(HTML) — 전망 시나리오 기록의 내 등급 알약 (12-17 사용자)
        who = f"<span>{esc(title or '보유 종목 편집')}</span>" + (sub or "")
    bell = f'<button type="button" class="pr-back" data-my-bell aria-label="알림" style="margin-right:6px;">{BELL}</button>'
    return ("<script>window.addEventListener('load',function(){setTimeout(function(){"
            "var h=document.querySelector('.pr-sticky');if(!h)return;"
            "var l=h.querySelector('.post-title-label')||h.querySelector('.post-title');if(l){l.innerHTML=" + json.dumps(who) + ";l.style.display='inline-flex';l.style.alignItems='center';l.style.gap='10px';}"
            + ("" if edit else "var meta=h.querySelector('.post-title-meta')||h.querySelector('.post-title'),tg=h.querySelector('.nav-toggle');"
            "var g=document.createElement('span');g.innerHTML=" + json.dumps(bell) + ";g=g.firstChild;"
            "if(tg&&tg.parentNode)tg.parentNode.insertBefore(g,tg);else meta.appendChild(g);"
            "g.addEventListener('click',function(){location.href=" + json.dumps(ALERT_PAGE) + ";});")
            + ("var tg=h.querySelector('.nav-toggle'),o=document.createElement('button');o.type='button';o.className='pr-back';o.setAttribute('data-mi-open','logout');o.textContent='로그아웃';"   # 설정 제목 줄 오른쪽 `로그아웃` = my_page.js outBtn 과 같은 꼴
               "o.style.cssText='width:auto;padding:0 12px;font:inherit;font-size:14px;line-height:20px;font-weight:700;letter-spacing:0;white-space:nowrap;';if(tg)tg.parentNode.insertBefore(o,tg);else h.appendChild(o);" if out else "")
            + ("var bk=h.querySelector('.pr-back');if(bk)bk.addEventListener('click',function(e){e.preventDefault();e.stopImmediatePropagation();location.href=" + json.dumps(back) + ";},true);" if back else "")
            + ("" if edit or not signed else "document.addEventListener('click',function(e){var t=e.target.closest('.rt-tab');if(t&&t.textContent.trim()==='모의투자'){e.preventDefault();e.stopImmediatePropagation();location.href=" + json.dumps(INVEST_PAGE) + ";}},true);")   # MY `모의투자` 탭 = 새 페이지로
            + "},50);});"
            "document.querySelectorAll('[data-sub]').forEach(function(b){b.addEventListener('click',function(){var k=b.getAttribute('data-sub'),g=k.split(':')[0]+':';"
            "document.querySelectorAll('[data-sub^=\"'+g+'\"]').forEach(function(x){x.setAttribute('aria-selected',x===b);});"
            "document.querySelectorAll('[data-subp^=\"'+g+'\"]').forEach(function(p){p.hidden=p.getAttribute('data-subp')!==k;});});});"
            "</script>")


# ─────────────── 모의투자 탭 ───────────────
def unh2(h):
    """모의투자 목업의 구획 제목(h2) → 소제목. MY 탭 안에 h2 를 두면 테마 탭 장치가 그 구획을 MY 탭으로 끌어낸다."""
    return re.sub(r"<h2[^>]*>(.*?)</h2>", lambda m: dk.sub_label(re.sub(r"<[^>]+>", "", m.group(1))), h, flags=re.S)


# 모의투자 거래(모의투자 목업 거래 기록과 같은 예시) — (날짜, 종류, 종목, 수량, 가격, 덧붙임)
MI_REC = [("11월 14일", "매도", "AAPL", 300, 231.40, ""), ("10월 2일", "매수", "000660.KS", 50, 1_382_000, ""),
          ("9월 2일", "매수", "000660.KS", 70, 1_418_000, ""), ("8월 19일", "매도", "TSLA", 500, 331.20, ""),
          ("5월 14일", "배당", "MSFT", 0, 0, "200주 × $0.91 = $182.00 − 세금 15% · 받은 금액 $154.70"),
          ("4월 22일", "매수", "MSFT", 200, 455.10, ""), ("3월 11일", "매수", "005930.KS", 800, 168_000, ""),
          ("3월 5일", "매수", "NVDA", 1_000, 182.40, "")]
MI_AVG = {"AAPL": 262.00, "TSLA": 258.60}   # 판 날 평균 매수가(예시)
MI_WHY = {("11월 14일", "AAPL"): "실적 발표 뒤 아이폰 판매 안내가 낮아져서 정리했다.", ("10월 2일", "000660.KS"): "나눠 사기 두 번째.",
          ("9월 2일", "000660.KS"): "HBM 공급 계약 뉴스 뒤 조정 받을 때 나눠 사기로 했다.", ("8월 19일", "TSLA"): "목표로 적어 둔 값에 왔다.",
          ("4월 22일", "MSFT"): "클라우드 성장률이 다시 빨라지는지 보려고 일부만 샀다.", ("3월 11일", "005930.KS"): "메모리 가격이 바닥을 지났다는 증권사 보고서가 이어졌다.",
          ("3월 5일", "NVDA"): "데이터센터 매출이 두 분기 연속 예상을 넘었고, 다음 분기 안내도 올렸다."}


def mi_record(st):
    """모의투자 기록 = 보유 종목 기록과 같은 `매수 · 매도 · 수익률`(살 때 적은 이유 줄 포함). 수익률 끝 = 배당 · 해마다 성적.
    낸 수수료 · 세금 합계는 모의투자 `세금` 탭에 있어 여기서는 뺀다."""
    years = unh2(MI.record_tab(st))
    years = years[years.index(dk.sub_label("해마다 성적은?")):]
    note = re.search(r'<p style="[^"]*">(12월 31일 정산 때[^<]*)</p>', years)
    lab = dk.sub_label("해마다 성적은?")
    rest = years[years.index(lab) + len(lab):].replace(note.group(0), "")   # 제목 아래 = 회차 카드
    years = small_head("해마다 성적은?", "· " + note.group(1).replace(" 다시", "\n· 다시"), fold=rest)   # 12-16 사용자: 작은 제목 + ? · 12-17 사용자: 접기 + 아래 구분선
    # 거래 = `매수 · 매도 · 미체결` — 미체결은 자산 콘텐츠 탭에서 옮김 (12-16 사용자)
    return record_tabs(MI_REC, st, MI_AVG, why=MI_WHY, paid=False, tail=years, switch=False, split=True, extra=[("미체결", MI.pending_card(st))])


INVEST_PAGE = "mock_my-page-invest.html"   # 모의투자 = 따로 한 페이지(제목 `모의투자` · 뒤로 가기 = MY)


INVEST_START = "mock_my-page-invest-start.html"   # 로그인했지만 아직 시작 전
INVEST_NEW = "mock_my-page-invest-new.html"       # `10억원 받고 시작하기` 누른 바로 뒤 = 빈 지갑(현금 10억 · 보유 0)
INVEST_RANK = "mock_my-page-invest-rank.html"     # 순위 탭 — 독자와 가상 투자자를 한 순위에 섞은 안
INVEST_SPLIT = "mock_my-page-invest-rank-split.html"   # 순위 탭 — 칸을 나눈 안
INVEST_GUEST = "mock_my-page-invest-guest.html"   # 시작 전 방문자가 여는 순위
INVEST_REPORT = "mock_my-page-invest-report.html" # 모의투자 페이지 + `성적표` 탭 시안(성적표 탭으로 열림)
INVEST_WHO = "mock_my-page-invest-report-who.html"  # 순위 줄의 별명을 누른 뒤 = 그 회원의 성적표(공개로 켠 회원만)
STK = "../../comments/output/stickers/c_{}.webp"  # 캐릭터 컷 = 댓글 스티커 사본(자산 대장)


def foot_tip(text, tip):
    """그래프 · 목록 아래 한 줄 + ? 툴팁 — 설명은 툴팁으로 (12-15 사용자)."""
    return (f'<div style="display:flex;align-items:center;gap:4px;position:relative;padding:6px {dk.ALIGN_PX}px 4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">'
            f'{esc(text)}{dk.tip(tip)}</div>')


MY_IMG = "img/{}.webp"   # MY 페이지 그림(원본 = my-stocks/src) — 목업 출력 폴더 안 img
MI_IMG = "../../mock-invest/output/img/{}.webp"   # 모의투자 그림 · 소품 아이콘(원본 = course/icons, mock_invest.main() 이 복사)
MI_NARROW = "<style>@media(max-width:383px){[data-mi-title]{font-size:34px !important;line-height:44px !important;}}@media(max-width:345px){[data-mi-title]{font-size:30px !important;line-height:40px !important;}}</style>"   # 시작 화면 제목 — 좁은 폰에서 `보세요` 가 두 줄로 끊기지 않게


def prop_icon(k, px=22):
    """소품 아이콘(course/icons 원본 → mock-invest/output/img) — 체크 줄 22 · 구획 제목 앞 36."""
    return (f'<img src="{MI_IMG.format(k)}" alt="" width="{px}" height="{px}" '
            f'style="display:block;flex:none;width:{px}px;height:{px}px;max-width:none;border-radius:0;">')


def big_head(title, icon_key, margin, icon=None):
    """체크 목록 위 구획 제목 — 앞에 소품 아이콘 36 · 글자 23 (12-18 사용자). icon = 소품 그림 대신 쓸 아이콘 HTML."""
    return (dk.sub_label(title).replace("font-size:19px;line-height:29px;", "font-size:23px;line-height:36px;", 1)
            .replace('gap:7px;">', f'gap:7px;">{icon or prop_icon(icon_key, 36)}', 1)
            .replace("margin:24px 0 10px;", margin, 1))


def invest_start(live=False, see=INVEST_GUEST):
    """see = 모의투자 순위 주소 — 시작 버튼 아래 `다른 투자자의 모의투자 보기`(내 전망 첫 화면과 같은 hero_link · 같은 여백, 점선 없음).
    live = 발행 페이지(publish_invest_page.py) — 주문하는 곳이 모의투자 페이지 안이고, 독자 순위 줄은 순위 참가를 열 때까지 뺀다.
    모의투자 시작 전 (12-15 사용자: 휴지통의 옛 시작 화면을 지금 MY 모의투자 페이지 꼴로, 사용자 관점).
    읽는 순서 = 맨 위 덩어리(그림 → 하늘색 판: 제목 34 · 900 · 기사 제목 글꼴 → 보조 문장 → 상승이 → 시작 버튼)
    → 어떻게 하나(제목 앞 아이콘 · 체크 목록, 카드 아님) → 실전과 같은 규칙(제목 앞 저울 · 위 여백 +15 · 줄마다 오른쪽 접기 버튼, 누르면 자세한 내용) (아래 시작 버튼 없음).
    시작 버튼 = 주황 · 가로 60% · 가운데 · 짧은 말 ↔ 접기 버튼 사이 +10 · 어떻게 하나요 아래 +10 · 위 점선 · 규칙 줄 위아래 10 (12-18 사용자). 구글 계정 안내 · `가상의 금액입니다` 줄은 뺌(모의투자라 따로 말하지 않음, 12-18 사용자).
    규칙 줄 앞 아이콘은 뺌(12-18 사용자).
    옛 화면의 `모의투자 켜기` 스위치는 뺌 — 시작하면 켜진다(끄기는 설정 탭)."""
    # 제목 글꼴 = 강원교육튼튼 — 모의투자 폴더의 mi_title.woff(모의투자 화면들이 같이 씀). 판 색 = 그림 아래 구름 색
    font = ("<style>@font-face{font-family:'MI Title';font-weight:400;font-display:swap;"
            "src:url('../../mock-invest/output/fonts/mi_title.woff') format('woff');}</style>")
    char = (
            # 상승이 = 시작 버튼 바로 위 — 처음 = 스티커(up_buy), 누르면 캐릭터 앞 종이 가루(폭죽)로 덮으며 사용자 움직이는 그림(mi_up_phone)으로 바뀜 (12-18 사용자: 움직이는 그림의 첫 장면 정지는 어색)
            # 두 그림을 한 칸(156 × 88)에 겹침 — 움직이는 그림 칸 240 중 캐릭터 = 위 93 ~ 아래 228 → 156 칸이면 캐릭터 위 60 · 높이 88 이라 top −60 으로 스티커 몸과 맞춤
            f'<div data-mi-charbox="1" style="position:relative;width:156px;height:88px;margin:16px auto 0;">'
            f'<img src="{STK.format("up_buy")}" alt="" width="88" height="88" data-mi-char="1" style="position:absolute;left:34px;top:0;width:88px;height:88px;transition:opacity .12s ease;">'
            f'<img alt="" width="156" height="156" data-mi-gif="{MI_IMG.format("mi_up_phone")}" style="position:absolute;left:0;top:-60px;width:156px;height:156px;max-width:none;border-radius:0;opacity:0;transition:opacity .12s ease;"></div>')
    hero = hero_part("mi_start_full", "#EAF2FC", '가상의 <span style="color:#EA580C;">10억원</span>으로<br>실전처럼 투자해 보세요',
                     '<span style="color:#0F172A;">‘<b style="font-weight:700;color:#EA580C;">살 걸</b>, <b style="font-weight:700;color:#1a73e8;">팔 걸</b>’ 하던 내 감을<br>부담 없이 시험해 보세요.</span><br>왜 벌고 왜 잃었는지, 기록이 알려 줍니다.',
                     char + hero_btn("10억원 받고 시작하기", 'href="#" data-mi-go="1"', "13px auto 0")
                     + hero_link("다른 투자자의 모의투자 보기", f'href="{see}"'),
                     img_fmt=MI_IMG, font_css=font + MI_NARROW, family="MI Title", fade=28, title_top=-6, bleed_top=0, sticky=True, key="data-mi-hero", title_attr='data-mi-title="1"')
    steps = [("종목 페이지에서 거래해 보세요", "종목 페이지 아래 모의투자 줄에서 수량을 넣어 주문합니다."),   # 제목 = 사용자 문구 그대로 (12-20)
             ("장이 끝나면 체결됩니다", "주문한 뒤 처음 오는 장 마감 종가로 체결됩니다."),
             ("MY 페이지에서 확인해 보세요", "자산 · 손익 · 거래가 매일 쌓이고, 시장과 나란히 비교됩니다.")]
    if live:
        steps[0] = ("종목을 찾아 거래해 보세요", "종목 이름을 검색하고 수량을 넣어 주문합니다.")
        steps[2] = ("매일 확인해 보세요", "자산 · 거래 · 손익이 매일 쌓입니다.")
    # 줄마다 = 앞 아이콘 · 이름 · 오른쪽 짧은 말 + 공식 접기 버튼, 누르면 옛 ? 툴팁 내용이 줄 아래로 펼쳐짐 (12-18 사용자)
    rules = [("pie", "수수료 · 세금 내기", "실전처럼 뗍니다",
              ["매매 수수료 : 키움증권 앱 기본, 한국 0.015% · 미국 0.25%", "환전 비용 : 1%", "증권거래세 : 한국 주식 매도 금액의 0.20%",
               "배당 세금 · 미국 주식 양도세(250만원 공제 뒤 22%)"]),
             ("pulse", "환율까지 수익에 반영", "미국 주식은 달러로", ["미국 주식은 달러로 매수하고, 매도 금액은 달러로 남습니다. 환율이 수익과 세금에 들어갑니다."]),
             ("calendar", "10억원으로 다시 시작", "1년에 2번", ["충전은 없습니다. 1년에 2번 10억원으로 다시 시작할 수 있고, 지난 회차 기록은 남습니다."]),
             ("bars", "참가자끼리 순위 겨루기", "수익 공개한 사람만",
              ["설정에서 내 수익 공개를 켠 회원만 순위에 오릅니다(별명과 성적만 보임).", "Newfact 가상 투자자 30명도 함께 겨룹니다.",
               "공개하지 않으면 모든 기록이 이 브라우저에만 남습니다."])]

    return (hero
            + cards_part("실전처럼 투자해 보세요", "p_flag", steps, MI_IMG, "mi_how", line=False)   # 제목 앞 = 출발 깃발 소품
            + folds_part("실전과 같은 규칙", rules if MI.RANK_OPEN or not live else rules[:3])   # 아래 시작 버튼은 뺌 (12-18 사용자)
            + start_motion())


def start_motion():
    """`10억원 받고 시작하기` 누른 뒤 (12-18 사용자 `버튼 누를 때 모션`):
    ① 누르는 동안 버튼이 살짝 눌림(0.96)
    ② 손을 떼면 상승이 앞에서 폭죽처럼 알록달록 종이 가루 20장이 살짝 터져 팔랑이며 떨어지고(범위 = 움직이는 그림의 동전 정도, 과하지 않게), 그 사이(0.11초) 스티커 → 사용자 움직이는 그림(mi_up_phone)으로 바뀜 (12-18 사용자) — 2.2초
    ③ 화면 전체에 흰 판(12-18 사용자: 흰 바탕 그림 · 움직이는 그림을 자르지 않고 그대로 쓰게) — 숫자(48px)가 시작 화면 제목 자리에서 0 → 1,000,000,000원으로 2.5초 동안 천천히 오르고, 아래에 상승이 · 하락이가 같이 보급 상자를 여는 사용자 움직이는 그림(흰 바탕 그대로), 위에서 금화가 쏟아짐
    ④ 그림(원래 30장 중 앞 0.5초 멈춘 5장을 자른 25장 × 0.1초 + 마지막 장면 0.5초 더 멈춤 = 3초, 한 번만 재생, 12-18 사용자)을 판이 뜰 때 처음부터 틀어 끝나기 직전(2.9초)에 빈 지갑 첫 화면(INVEST_NEW)으로 — 움직임이 멈춘 뒤 넘어가면 어색함(12-18 사용자), 튕기는 효과 없음. 판을 누르면 바로 넘어감.
    실제 서비스 = ③ 동안 지갑 만들기 요청(로그인 안 했으면 먼저 구글 로그인 창). 움직임 줄이기 설정이면 그림 바뀜 · 금화 · 튀기 없이 숫자만 바로 보임."""
    css = ("<style>"
           "[data-mi-go]{transition:transform .12s ease,box-shadow .12s ease;-webkit-tap-highlight-color:transparent;}"
           "[data-mi-go]:active{transform:scale(.96);box-shadow:0 2px 8px rgba(249,115,22,.30)!important;}"
           ".mi-coin{position:fixed;z-index:60;width:16px;height:16px;border-radius:50%;pointer-events:none;"
           "background:radial-gradient(circle at 35% 35%,#FFF3B0 0,#FACC15 45%,#D97706 100%);box-shadow:0 0 0 1px rgba(180,83,9,.35);}"
           ".mi-paper{position:fixed;z-index:60;border-radius:1px;pointer-events:none;}"
           ".mi-done{position:fixed;inset:0;z-index:59;display:flex;flex-direction:column;align-items:center;justify-content:flex-start;"
           "background:#fff;opacity:0;transition:opacity .25s ease;cursor:pointer;text-align:center;padding:0 20px;overflow:hidden;}"
           ".mi-done.on{opacity:1;}"
           ".mi-done b{display:block;font-family:'AS Num','Noto Sans KR',sans-serif;font-size:48px;line-height:58px;font-weight:900;color:#EA580C;letter-spacing:-1px;font-variant-numeric:tabular-nums;white-space:nowrap;}"
           ".mi-done span{display:block;margin-top:8px;font-size:18px;line-height:27px;color:#0F172A;font-weight:700;}"
           ".mi-duo{margin-top:14px;}"
           ".mi-duo img{display:block;width:min(360px,calc(100vw - 40px));height:auto;aspect-ratio:16/9;max-width:none;mix-blend-mode:multiply;transform-origin:50% 90%;}"
           "@media (prefers-reduced-motion:reduce){.mi-duo img{animation:none}.mi-coin,.mi-paper{display:none}}"
           "</style>")
    WON48 = '<span style="font-weight:400;font-size:46px;"> 원</span>'   # 축하 화면 금액의 `원` (12-19 사용자)
    duo = f'<div class="mi-duo"><img src="{MI_IMG.format("mi_duo_crate_anim")}" alt="" width="640" height="360"></div>'   # 사용자 움직이는 그림(둘이 보급 상자 여는 장면, 흰 바탕 · 3초 반복, 원본 = mock-invest/src/mi_duo_crate.gif)
    js = ("<script>(function(){var still=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;"
          "document.querySelectorAll('[data-mi-go]').forEach(function(b){b.addEventListener('click',function(e){e.preventDefault();e.stopImmediatePropagation();"
          "if(b.dataset.busy)return;b.dataset.busy='1';"
          # 버튼 위 상승이 = 움직이는 그림으로 바꿔 처음부터 한 번 · 숫자 자리 = 누른 때 제목 윗선
          "var ch=document.querySelector('[data-mi-char]'),gf=document.querySelector('[data-mi-gif]');"
          "if(ch&&gf&&!still){var q=ch.getBoundingClientRect(),hx=q.left+q.width/2,hy=q.top+q.height*.6;"
          "var cl=['#F97316','#FACC15','#1a73e8','#22C55E','#EC4899','#A855F7'];"
          "for(var i=0;i<20;i++){var c=document.createElement('span'),w=5+Math.round(Math.random()*3),h=8+Math.round(Math.random()*5);c.className='mi-paper';c.style.width=w+'px';c.style.height=h+'px';c.style.background=cl[i%cl.length];"
          "c.style.left=(hx-w/2+(Math.random()-.5)*20)+'px';c.style.top=(hy-h/2+(Math.random()-.5)*14)+'px';document.body.appendChild(c);"
          "var a=-Math.PI/2+(Math.random()-.5)*2.8,d=60+Math.random()*60,x=Math.cos(a)*d,y=Math.sin(a)*d,r0=Math.random()*360,r1=r0+(Math.random()<.5?-1:1)*(360+Math.random()*360),sw=(Math.random()-.5)*30;"
          "c.animate([{transform:'translate(0,0) rotate('+r0+'deg) scale(.4)',opacity:1},{transform:'translate('+x+'px,'+y+'px) rotate('+(r0+r1)/2+'deg) scale(1)',opacity:1,offset:.35},"
          "{transform:'translate('+(x+sw)+'px,'+(y+50)+'px) rotate('+r1+'deg) rotateX(180deg)',opacity:1,offset:.7},{transform:'translate('+(x-sw)+'px,'+(y+95)+'px) rotate('+(r1+90)+'deg) rotateX(360deg)',opacity:0}],"
          "{duration:1100+Math.random()*400,easing:'cubic-bezier(.15,.6,.4,1)',fill:'forwards'}).onfinish=(function(n){return function(){n.remove();};})(c);}"
          "setTimeout(function(){gf.src=gf.dataset.miGif+'?t='+Date.now();gf.style.opacity=1;ch.style.opacity=0;},110);}"
          "var ti=document.querySelector('[data-mi-title]'),ty=ti?ti.getBoundingClientRect().top:120;"
          "setTimeout(function(){var o=document.createElement('div');o.className='mi-done';"
          "o.innerHTML=" + json.dumps('<b>0' + WON48 + '</b><span>모의투자 지갑에 들어왔습니다</span>' + duo) + ";"
          "o.style.paddingTop=Math.max(16,ty)+'px';"
          "document.body.appendChild(o);requestAnimationFrame(function(){o.classList.add('on');});var n=o.querySelector('b'),dim=o.querySelector('.mi-duo img'),T=1000000000,t0=null,D=still?0:2500;"
          # 숫자가 오르는 동안 위에서 금화가 쏟아짐
          "var rain=still?0:setInterval(function(){var c=document.createElement('span');c.className='mi-coin';c.style.left=(Math.random()*(innerWidth-16))+'px';c.style.top='0';"
          "document.body.appendChild(c);var a=c.animate([{transform:'translateY(-40px) rotate(0)'},{transform:'translateY('+(innerHeight+40)+'px) rotate(540deg)'}],{duration:1300+Math.random()*800,easing:'cubic-bezier(.4,0,.8,.6)'});a.onfinish=function(){c.remove();};},90);"
          "function go(){location.href=" + json.dumps(INVEST_NEW) + ";}o.addEventListener('click',go);"
          "function step(ts){if(t0===null)t0=ts;var k=D?Math.min(1,(ts-t0)/D):1,v=Math.round(T*(1-Math.pow(1-k,2)));n.innerHTML=v.toLocaleString('ko-KR')+" + json.dumps(WON48) + ";"
          "if(k<1)requestAnimationFrame(step);else if(rain)clearInterval(rain);}requestAnimationFrame(step);if(dim)dim.src=dim.src.split('?')[0]+'?t='+Date.now();setTimeout(go,still?1600:2900);},still?0:2200);"
          "});});})();</script>")
    return css + js

def rank_bots():
    """가상 투자자 30명의 성적 = 공개 브랜치 quick-bots 의 실제 값(지어내지 않는다). 받아 둔 것이 없으면 한 번 받는다."""
    git = lambda *a: subprocess.run(["git", "-C", os.path.dirname(os.path.abspath(__file__)), *a], capture_output=True, text=True)   # noqa: E731
    got = git("show", "origin/quick-bots:bots.json")
    if got.returncode:
        git("fetch", "-q", "--depth", "1", "origin", "quick-bots:refs/remotes/origin/quick-bots")
        got = git("show", "origin/quick-bots:bots.json")
    if got.returncode:
        sys.exit("순위 목업: 공개 브랜치 quick-bots 를 받지 못함")
    return json.loads(got.stdout)


def rank_people():
    """막 연 직후의 순위 = 가상 투자자 30명(실제 성적) + 독자 예시 7명 + 시장 두 줄, 수익률 순. 체결이 없는 사람은 등수 없이 맨 아래.
    줄 = {n 이름, kind bot · me · user · mk, r 수익률 %, dd 최대 손실, top 한 종목, rd 회차, id, way 투자법, ava 그림, rank 등수}"""
    J = lambda f: json.load(open(os.path.join(os.path.dirname(os.path.abspath(mc.__file__)), f), encoding="utf-8"))   # noqa: E731
    way, who, top = {m["id"]: m["name"] for m in J("methods.json")["methods"]}, {p["id"]: p for p in J("personas.json")["people"]}, rank_bots()
    out = [{"n": who[b["id"]]["name"], "kind": "bot", "id": b["id"], "way": way[b["id"]], "ava": who[b["id"]]["avatar"], "r": b["all"]["ret"] * 100 if b["n"] else None,
            "dd": abs(b["all"]["worst"]) * 100, "top": b["all"]["top_w"] * 100} for b in top["rows"]]
    out += [{"n": n, "kind": "me" if n == ME else "user", "ava": ME_AVA if n == ME else mc.ava_of(n), "r": r, "dd": dd, "top": tp, "rd": rd} for n, r, dd, tp, rd in RANK_USERS]
    out += [{"n": n, "kind": "mk", "r": top["bench"]["all"][k] * 100} for n, k in (("코스피", "KOSPI"), ("S&P 500", "US"))]
    out.sort(key=lambda x: (x["r"] is None, -(x["r"] or 0)))
    k = 0
    for x in out:
        if x["kind"] != "mk" and x["r"] is not None:
            k += 1
            x["rank"] = k
    return out, top


def rank_pub(n):
    """예시로 성적표를 공개로 켜 둔 회원 — 별명 글자로 고정 배정(실서비스 = 그 회원의 `성적표 공개` 스위치).
    1위 회원은 늘 공개(성적표 화면 예시)."""
    return n == RANK_USERS[0][0] or sum(map(ord, n)) % 4 != 0


def rank_year():
    """독자 별명 → (순위, 수익률) — 성적표 머리에 적는다."""
    return {x["n"]: (x["rank"], round(x["r"], 1)) for x in rank_people()[0] if x["kind"] in ("user", "me")}


def rank_list(people, split=False):
    """순위 목록 카드 — 5명 + `10명 더 보기`(10명씩 · 50위까지), 시장 줄은 바로 위 사람과 같이 나온다. split = 한쪽만 모은 목록(등수를 그 안에서 다시 매김)."""
    rows, rank = [], 0
    grp = lambda k: 0 if k <= RANK_FIRST else (k - RANK_FIRST - 1) // RANK_STEP + 1   # noqa: E731  몇 번째 `10명 더 보기`에 나오는 줄인지
    small = f"display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};white-space:normal;"
    for x in people:
        sep = dk.MULTI_SEP if rows else ""
        if x["kind"] == "mk":   # 시장 줄 = 회색 바탕 · 순위 번호 없음
            g = grp(max(rank, 1))
            rows.append(f'<span data-rk-g="{g}" data-rk-mk{" hidden" if g else ""} style="{dk.MULTI_ROW}{sep}background:#F8FAFC;"><span style="padding-left:80px;font-size:15px;line-height:22px;font-weight:700;color:{dk.NOTE};">시장 · {esc(x["n"])}</span>'
                        f'<span style="font-size:15px;line-height:22px;">{MS.updown(x["r"], f"{abs(x['r']):.1f}%", 15)}</span></span>')
            continue
        if rank == RANK_MAX:   # 50위까지만 (12-19 사용자)
            break
        rank += 1
        g, bot, first = grp(rank), x["kind"] == "bot", x["r"] is None
        # 1위 숫자 = 다른 순위 숫자(17)보다 더 크게 (12-19 사용자)
        num = "" if first else f'{rank if split else x["rank"]}'
        ns = f'font-size:24px;line-height:24px;color:{dk.UP};' if num == "1" else 'font-size:17px;line-height:24px;color:#111;'
        # 얼굴 · 별명을 누르면 = 가상 투자자는 그 사람 화면, 독자는 성적표(공개로 켠 회원만 · 안 켠 회원은 알림창) (12-19 사용자)
        st = "display:flex;align-items:flex-start;gap:10px;min-width:0;text-decoration:none;color:inherit;"
        href = f'https://www.newfact.app/p/invest.html?n={x["id"]}' if bot else f'{INVEST_WHO}?n={quote(x["n"])}' if rank_pub(x["n"]) else ""
        a, z = ((f'<a href="{href}" style="{st}">', "</a>") if href else
                (f'<button type="button" data-rk-no="1" style="{st}padding:0;border:0;background:none;font:inherit;text-align:left;cursor:pointer;">', "</button>"))
        rd = f'<span style="font-size:{dk.TINY};font-weight:400;color:{dk.NOTE};margin-left:4px;">2회차</span>' if x.get("rd") == 2 else ""
        line2 = f'<span style="display:block;font-size:15px;line-height:22px;color:#333;white-space:normal;word-break:keep-all;">{esc(x["way"]) if split else "Newfact 가상 투자자"}</span>' if bot else ""   # 섞은 순위 = 누구인지만(투자법까지 넣으면 390 폭에서 두 줄), 투자법은 눌러 들어간 화면에
        warn = f"color:{dk.UP};font-weight:700;" if x["top"] >= 80 else ""
        line3 = "" if first else f'<span style="{small}">최대하락 −{x["dd"]:.1f}% · <span style="{warn}">한 종목 {x["top"]:.0f}%</span></span>'
        val = (f'<span style="flex:none;font-size:15px;line-height:24px;color:{dk.NOTE};">첫 거래 전</span>' if first else
               f'<span style="flex:none;font-size:16px;line-height:24px;font-weight:700;">{MS.updown(round(x["r"], 1), f"{abs(x['r']):.1f}%", 16)}</span>')
        rows.append(f'<span data-rk-g="{g}"{" hidden" if g else ""} style="{dk.MULTI_ROW}{sep}">{a}<span style="flex:none;width:28px;{ns}font-weight:800;text-align:center;padding-top:4px;">{num}</span>'
                    f'<img src="{CM}avatars/{x["ava"]}.webp" alt="" width="32" height="32" style="flex:none;display:block;width:32px;height:32px;border-radius:50%;">'
                    f'<span style="min-width:0;"><span style="display:flex;align-items:center;gap:4px;font-size:16px;line-height:24px;font-weight:700;color:#111;">{esc(x["n"])}{CROWN_BIG if bot else rank_grade(x["n"])}{rd}</span>{line2}{line3}</span>{z}{val}</span>')
    btn = "" if rank <= RANK_FIRST else (f'<button type="button" data-rk-more style="{dk.FOLD_IN_CARD}width:100%;border:0;border-top:1px solid #E2E8F0;background:none;font-family:inherit;">'
                                         f'<span>{min(RANK_STEP, rank - RANK_FIRST)}명 더 보기</span> {dk.ACC_CHEV}</button>')
    return f'<div data-cards="1" style="margin:0 0 8px;"><span data-rk-list style="{dk.MULTI}"><span data-grid="2" style="display:block;">{"".join(rows)}</span>{btn}</span></div>'


def rank_card(pos, total, pct, ret):
    """내 순위 카드 — `순위 / 참가자 · 상위 %` 와 내 수익률. 목업과 발행 화면(publish_invest_page.py)이 같이 쓴다."""
    return (f'<div data-cards="1" style="margin:0 0 8px;"><div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:16px 14px;">'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;"><span style="font-size:17px;line-height:24px;font-weight:700;color:#111;">내 순위</span>'
            f'<span style="font-size:23px;line-height:32px;font-weight:800;color:#111;white-space:nowrap;">{pos}{MS.unit("위", 23, 7)}<span style="font-size:15px;font-weight:400;color:{dk.NOTE};"> / {total}명 · 상위 {pct}%</span></span></div>'   # 숫자 23 · `위` = 보통 굵기 · 앞에 한 칸 (12-19 사용자)
            f'<span aria-hidden="true" style="display:block;height:1px;background:#E2E8F0;margin:12px 0 8px;"></span>'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;font-size:17px;line-height:24px;color:#333;"><span>내 수익률</span><b style="font-size:19px;">{ret}</b></div>'   # 글씨 17, 수익률 숫자만 19 (12-19 사용자)
            '</div></div>')


def rank_open(split=False, mode="me", bare=False):
    """모의투자 순위 — 독자와 가상 투자자 30명이 처음부터 함께 있다(12-27 사용자: 100명을 기다리지 않음).
    split = 독자 · 가상 투자자 칸을 나눈 안. mode = 맨 위 칸: me 내 순위 카드 · off 아직 공개를 안 켠 회원(켜는 스위치) · guest 시작 전 방문자(시작 버튼).
    기간 스위치는 값이 달라질 때부터(발행된 순위와 같은 규칙). bare = 탭 없이 이 화면 하나."""
    people, top = rank_people()
    d0 = min(b["start"] for b in top["rows"])
    span = f'{d0[:4]}.{d0[5:7]}.{d0[8:]} ~ {top["last"][5:7]}.{top["last"][8:]}'
    head = lambda t: (f'<div style="display:flex;align-items:center;justify-content:space-between;margin:24px 0 8px;padding:0 {dk.ALIGN_PX}px;">{dk.CHART_TITLE}{t}</span>'   # noqa: E731
                      f'<span style="font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">{span}</span></div>')
    users, bots = ([x for x in people if x["kind"] in ks] for ks in (("user", "me", "mk"), ("bot", "mk")))
    if mode == "off":
        up = set_card([set_sw("내 수익 공개 (순위 참가)", PUB_SUB)])
    elif mode == "guest":
        up = '<div style="padding:4px 0 6px;">' + hero_btn("10억원 받고 시작하기", f'href="{INVEST_START}"', "0 auto") + "</div>"
    else:
        pool = [x for x in (users if split else people) if x.get("rank")]
        pos, mine = next((i, x["r"]) for i, x in enumerate(pool, 1) if x["kind"] == "me")
        up = rank_card(f"{pos:,}", f"{len(pool):,}", round(pos / len(pool) * 100), MS.updown(mine, f"{abs(mine):.1f}%", 19))
    tip = (WHO_TIP + "\n· 순위 : 처음 10억원에서 늘거나 줄어든 비율 순서입니다. 매일 장 마감 뒤 다시 매깁니다.\n· 최대하락 : 그 기간 가장 높았던 날에서 가장 크게 하락한 폭입니다.\n"
           "· 한 종목 : 가장 큰 종목이 자산에서 차지한 비중입니다. 80% 이상은 빨간 글씨입니다.\n· 다시 시작한 회원은 30일이 지나면 순위에 오릅니다.")
    body = (subtabs("rk", [("회원", head("회원 순위") + rank_list(users, True)), ("Newfact 가상 투자자", head("Newfact 가상 투자자 순위") + rank_list(bots, True))], top=8, switch=True)
            if split else head("전체 순위") + rank_list(people)) + foot_tip("매일 장 마감 뒤 갱신", tip)
    css = "<style>" + MF.GRADE_ICON_CSS + "[data-rk-g][hidden]{display:none !important;}</style>"
    out = css + RANK_JS.replace("__STK__", STK.format("mid_clap"))
    return out + '<span data-lead="1" hidden></span>' + up + body if bare else out + dk.section("순위", up + body, tab="순위", one_line=True)


# 가상 투자자 설명 — 발행 화면(publish_invest_page.py)과 같은 문장
WHO_TIP = "· Newfact 가상 투자자 : 가상의 인물입니다. 정해 둔 투자법대로 가상의 10억원으로 매매하며, 실제 계좌나 거래가 아닙니다."
PUB_SUB = "켜면 주문이 서버에 기록되고, 그 뒤 첫 체결부터 순위에 별명과 성적이 오릅니다. 끄면 모든 기록이 이 브라우저에만 남고 순위에서 빠집니다."
# 독자 예시(막 연 직후라 적음) — 별명 · 수익률 % · 최대 손실 % · 한 종목 % · 회차
RANK_USERS = [("느긋한고래", 3.4, 7.1, 94, 1), ("용감한배당수집가", 1.2, 2.3, 22, 1), ("침착한분할매수러", 0.2, 1.4, 31, 1), ("씩씩한개미", -0.6, 2.8, 27, 1),
              (ME, -1.1, 3.0, 35, 1), ("용감한장기투자자", -2.2, 4.9, 42, 1), ("성실한거북이", -4.8, 8.6, 55, 1)]
RANK_FIRST, RANK_STEP, RANK_MAX = 5, 10, 50   # 처음 5명 · 10명씩 더 보기 · 50위까지만 (12-19 사용자)
RANK_JS = ("""<script>(function(){document.addEventListener('click',function(e){var b=e.target.closest('[data-rk-more]');if(!b)return;
var box=b.closest('[data-rk-list]'),rows=box.querySelectorAll('[data-rk-g]'),max=0,open=+(box.dataset.open||0);
rows.forEach(function(r){max=Math.max(max,+r.dataset.rkG);});
open=open>=max?0:open+1;box.dataset.open=open;
rows.forEach(function(r){r.hidden=+r.dataset.rkG>open;});
var n=0;rows.forEach(function(r){if(+r.dataset.rkG===open+1&&!r.hasAttribute('data-rk-mk'))n++;});
b.querySelector('span').textContent=open>=max?'접기':n+'명 더 보기';
b.querySelector('.acc-chev').style.transform=open>=max?'rotate(180deg)':'';
if(!open)box.scrollIntoView({block:'start',behavior:'smooth'});});})();</script>"""
    # 별명 옆 전망 시나리오 라벨은 줄 안에 있어도 제 툴팁만 연다 — 성적표로 넘어가지 않게 (라벨 ? 팝업이 열린 뒤 글자를 다시 누르면 성적표)
    + "<script>document.addEventListener('click',function(e){if(e.target.closest('.gi-tap')&&e.target.closest('[data-rk-list]'))e.preventDefault();},true);</script>"
    # 성적표를 공개하지 않은 회원의 줄 = 그 자리에서 캐릭터 알림창(가이드라인 11절) (12-19 사용자)
    + "<script>document.addEventListener('click',function(e){if(!e.target.closest('[data-rk-no]')||e.target.closest('.gi-tap'))return;"
      "var t=document.createElement('div');t.className='cv-toast is-in ta-c';"
      "t.innerHTML='<span class=\"tc\"><img src=\"__STK__\" alt=\"\" data-k=\"mid_clap\" width=\"80\" height=\"80\" style=\"width:80px;height:80px;\"></span><span class=\"tt\">아직 성적표를<br>공개하지 않은 회원이에요.</span>';"
      "document.body.appendChild(t);setTimeout(function(){t.classList.add('is-out');setTimeout(function(){t.remove();},250);},1800);});</script>")


# 순위 줄 예시 등급 — 1위 느긋한고래 = 백만 감독(6단계), 나머지는 별명 글자로 고정 배정(실서비스 = 그 회원의 전망 시나리오 라벨)
RANK_GRADE = {"느긋한고래": 5}


def rank_grade(n):
    """별명 뒤 전망 시나리오 라벨 = 전망 목업 별명 옆 등급 아이콘(mock_my_forecast.grade_icon) 그대로, 그림 주소만 이 페이지 기준으로."""
    g = RANK_GRADE.get(n, sum(map(ord, n)) % 5)
    return MF.grade_icon(g, 20).replace('src="grade/', f'src="{FC}grade/').replace("url(grade/", f"url({FC}grade/")


def fill_pop():
    """체결 안내 팝업 (12-15 사용자) — 정산 뒤 MY 나 모의투자 페이지 중 **먼저 연 곳에서 한 번만**(브라우저가 본 정산 번호를 기억).
    **결과가 생긴 정산에만** 뜬다 — 체결 · 일부 체결 · 취소. 주문이 없거나 · 아직 장 마감 전이거나 · 거래정지로 기다리면 안 뜸(`미체결` 탭에만).
    세 가지 꼴(가이드라인 11절 캐릭터 알림창 캐릭터 그대로):
      all  = 모두 체결 → 상승이 폰 들고 웃음 `up_buy` (성공)
      part = 일부 체결 · 취소 섞임 → 분석이 날개 모음 `mid_clap` (안내)
      none = 모두 취소 → 하락이 눈 찡그림 `down_noear` (실수)
    지갑 파일 = 대기 주문이 있는 회원 브라우저만 정산 뒤 1번 받아 담고 두 페이지가 같이 씀(대기 주문이 없으면 받지 않음).
    확인용: 주소 끝 ?fill=1 · ?fill=part · ?fill=none = 본 적 있어도 그 꼴로 다시 띄움."""
    st, _ = MI.load()
    ROW = "display:block;padding:8px 0;font-size:15px;line-height:22px;font-weight:400;color:#333;"

    def line(sym, side, q, note="", first=False, done=True):
        x = st[sym]
        px = f"${x['p']['c']:,.2f}" if x["m"] == "us" else f"{x['p']['c']:,.0f}원"
        col = dk.UP if side == "매수" else dk.DOWN
        right = px if done else "취소"
        return (f'<span style="{ROW}{"" if first else "border-top:1px solid #F1F5F9;"}"><span style="display:flex;justify-content:space-between;gap:12px;">'
                f'<span><b style="color:#111;">{esc(x["n"])}</b> {q} <b style="color:{col};">{side}</b></span><span style="white-space:nowrap;{"" if done else f"color:{dk.NOTE};"}">{right}</span></span>'
                + (f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">{esc(note)}</span>' if note else "") + '</span>')
    (a_sym, a_side, a_q), (b_sym, b_side, b_q) = MI.PENDING
    extra = "MSFT"   # 셋째 주문(예시) — 종가가 올라 묶어 둔 돈으로 다 못 산 주문
    kinds = {
        "all": ("up_buy", "모의투자 주문 2건이<br>체결됐어요",
                line(a_sym, a_side, f"{a_q:,}주", first=True) + line(b_sym, b_side, f"{b_q:,}주")),
        "part": ("mid_clap", "주문 3건 중 2건이<br>체결됐어요",
                 line(a_sym, a_side, f"{a_q:,}주", first=True) + line(b_sym, b_side, f"{b_q:,}주")
                 + line(extra, "매수", "200주 중 150주", "금액이 모자라 50주는 취소됐어요")),
        "none": ("down_noear", "주문이<br>체결되지 않았어요",
                 line(extra, "매수", "200주", "체결 때 주문 가능 금액이 모자랐어요. 금액은 다시 풀렸어요.", first=True, done=False)),
    }
    css = "".join(l for l in re.findall(r"[^\n]*\n", mc.CSS) if re.search(r"cv-toast|cv-tdlg|cv-tbtns|cv-tno|cv-tyes|cv-yes|@keyframes t", l))
    wins = "".join(
        f'<div class="cv-tdlg-wrap" data-mifill-win="{k}" hidden><div class="cv-toast cv-tdlg tdv-mid tbA is-in ta-c" role="dialog" aria-modal="true" aria-label="체결 안내">'
        f'<span class="tc"><img src="{STK.format(img)}" alt="" data-k="{img}" width="80" height="80" style="width:80px;height:80px;"></span>'
        f'<span class="tt">{tt}</span><span class="mi-fills">{rows}</span>'
        '<span class="cv-tbtns"><button class="cv-tno" type="button" data-mifill-x>닫기</button><button class="cv-yes cv-tyes" type="button" data-mifill-go>거래 보기</button></span></div></div>'
        for k, (img, tt, rows) in kinds.items())
    return ('<style>' + css.replace("<style>", "") + '.cv-tdlg .mi-fills{flex:0 0 100%;margin:14px 0 0;padding:0 2px;border-top:1px solid #E2E8F0;}</style>' + wins
            + "<script>(function(){var K='nf-mi-fill-seen',ID='2026-12-15-kr',q=/[?&]fill=(1|part|none)/.exec(location.search),k=q?(q[1]==='1'?'all':q[1]):'all';"   # ID = 마지막 정산(실제 = 지갑 파일 안 정산 번호) · 꼴 = 지갑 파일의 정산 결과(목업 = 주소로)
              "var W=document.querySelector('[data-mifill-win=\"'+k+'\"]');document.querySelectorAll('[data-mifill-win]').forEach(function(x){document.body.appendChild(x);});"   # 탭 칸 밖(body)으로 — 숨은 탭 안에 있으면 안 보임
              "var seen='';try{seen=localStorage.getItem(K)||'';}catch(e){}"
              "if(seen!==ID||q){W.hidden=false;try{localStorage.setItem(K,ID);}catch(e){}}"
              "document.addEventListener('click',function(e){var w=e.target.closest('[data-mifill-win]')||(e.target.matches&&e.target.matches('[data-mifill-win]')?e.target:null);if(!w)return;"
              "if(e.target===w||e.target.closest('[data-mifill-x]')){w.hidden=true;return;}"
              "if(e.target.closest('[data-mifill-go]')){w.hidden=true;var t=[].find.call(document.querySelectorAll('.rt-tab'),function(b){return b.textContent.trim()==='거래';});"
              f"if(t&&document.querySelector('[data-mi-page]'))t.click();else location.href='{INVEST_PAGE}#tab-'+encodeURIComponent('거래');}}}});}})();</script>")


def who_report():
    """다른 회원 성적표 (12-19 사용자) — 전체 순위 줄의 얼굴 · 별명을 누르면 열린다.
    주소 끝 `?n=별명` 으로 누구인지 정한다(실서비스 = 회원 열쇠, 앱도 같은 주소를 쓴다).
    머리 = 얼굴 · 별명 · 전망 시나리오 라벨 · 올해 순위 · 수익률. 본문은 내 성적표와 같은 부품, `성적표 공개` 스위치만 없다.
    공개로 켠 회원만 이 화면이 열리고, 안 켠 회원은 순위 줄에서 알림창으로 알린다."""
    heads = {}
    for n, (pos, r) in rank_year().items():
        if not rank_pub(n):
            continue
        heads[n] = (f'<img src="{CM}avatars/{mc.ava_of(n)}.webp" alt="" width="48" height="48" style="flex:none;display:block;width:48px;height:48px;border-radius:50%;">'
                    f'<span style="min-width:0;"><span style="display:flex;align-items:center;font-size:17px;line-height:24px;font-weight:700;color:#111;">{esc(n)}{rank_grade(n)}</span>'
                    f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">순위 {pos}위 · 수익률 {MS.updown(r, f"{abs(r):.1f}%", 14)}</span></span>')
    first = json.dumps(RANK_USERS[0][0], ensure_ascii=False)   # 주소에 별명이 없을 때 = 1위 회원
    card = ('<div data-cards="1" style="margin:0 0 14px;"><div data-who-head style="display:flex;align-items:center;gap:12px;'
            'background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:14px;"></div></div>')
    js = ("<script>(function(){var H=" + json.dumps(heads, ensure_ascii=False) + ",m=/[?&]n=([^&]*)/.exec(location.search),"
          "n=m?decodeURIComponent(m[1].replace(/\\+/g,' ')):" + first + ",b=document.querySelector('[data-who-head]');"
          "if(b)b.innerHTML=H[n]||H[" + first + "];"
          # 제목 줄 = `별명 성적표` (12-19 사용자) — 테마가 제목을 만든 뒤(title_js 50ms) 고쳐 쓴다
          "window.addEventListener('load',function(){setTimeout(function(){var h=document.querySelector('.pr-sticky');if(!h)return;"
          "var l=h.querySelector('.post-title-label')||h.querySelector('.post-title');if(l)l.textContent=(H[n]?n:" + first + ")+' 성적표';},120);});})();</script>")
    return "<style>" + MF.GRADE_ICON_CSS + "</style><span data-lead=\"1\" hidden></span>" + IR.body(who=card, tabs=subtabs) + js


def invest_page(split=False, quiet=False):
    """모의투자 페이지 (12-15 사용자: 하위 탭이 많아 MY 안 탭에서 따로 한 페이지로, 탭 단계를 하나씩 올림).
      1단 탭(테마 빨간 막대) = 자산 · 거래 · 수익 · 성적표 · 뉴스 · 알림 · 세금 · 순위 · 설정
      자산 = 모의투자 금액 카드 → 콘텐츠 탭 `미국 · 한국 · 자산 · 현금`(12-16 사용자 순서) → 종목 탭 `가격 | 차트`(연필 없음 — 주문으로만 바뀜)
      거래 = 알약 줄 `매수 · 매도 · 미체결` · 뉴스 = 알약 줄 `뉴스 · 일정`(모의투자로 가진 종목만, 12-16 사용자: 자산에서 1단 탭으로)
      세금 · 알림 · 순위 · 설정 = 모의투자 목업 부품 그대로."""
    st, held = MI.load()
    h3 = [(s, q, a) for s, q, a, *_ in held]
    us3 = [h for h in h3 if h[0]["m"] == "us"]
    kr3 = [h for h in h3 if h[0]["m"] == "kr"]
    foot = (f'<div style="display:flex;align-items:center;gap:4px;padding:6px {dk.ALIGN_PX}px 4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">'
            f'종가 기준 · 1달러 {MI.FX:,.0f}원 · 추세 200일 평균선{dk.tip("· 상승추세 : 종가가 200일 평균선보다 위에 있습니다.\n· 하락추세 : 종가가 200일 평균선보다 아래에 있습니다.\n· " + MI.DISCLAIM)}</div>')   # 추세 문구 · 툴팁을 이 줄에 합침 (12-16 사용자)
    news, sched = hold_newstab(h3, ns="mi-"), hold_schedule(h3)
    sub = ([("미국", hold_view(us3, "us", pen=False, bell=True) + foot)] if us3 else []) \
        + ([("한국", hold_view(kr3, "kr", pen=False, bell=True) + foot)] if kr3 else []) \
        + [("자산", mi_flow(h3, round((MI.totals(held)[1] - MI.START) / MI.START * 100, 1))), ("현금", MI.cash_card())]
    asset = dk.cards(MI.wallet_head(held)) + MI.wallet_weight(held) + subtabs("mia", sub, top=12, content=True) + hold_holders(h3)
    rec_log, rec_pl = mi_record(st)
    cancel_js = ("<script>document.addEventListener('click',function(e){var b=e.target.closest('[data-mi-cancel]');if(!b)return;"   # 미체결 `취소` → 줄 지움 + 캐릭터 알림창 (12-16 사용자)
                 "var r=b.closest('[data-mi-pend]'),w=b.getAttribute('data-mi-cancel').split(' '),side=w.pop();if(r)r.remove();"
                 "var t=document.createElement('div');t.className='cv-toast is-in ta-c';t.innerHTML='<span class=\"tc\"><img src=\"" + STK.format("up_buy") + "\" alt=\"\" data-k=\"up_buy\" width=\"80\" height=\"80\" style=\"width:80px;height:80px;\"></span><span class=\"tt\"></span>';"
                 "t.classList.add('is-multi');t.querySelector('.tt').textContent=w.join(' ')+' '+side+' 주문을';t.querySelector('.tt').appendChild(document.createElement('br'));t.querySelector('.tt').appendChild(document.createTextNode('취소했습니다.'));document.body.appendChild(t);"
                 "setTimeout(function(){t.classList.add('is-out');setTimeout(function(){t.remove();},250);},1800);});</script>")
    fx = MI.BAR_CSS + MI.fx_sheet().replace("data-fx-sheet", f'data-fx-sheet data-stk="{STK.format("up_buy")}"', 1) + MI.FX_JS   # 현금 탭 `달러 → 원화 바꾸기` 창 (12-17 사용자)
    return ('<span data-lead="1" hidden></span><span data-mi-page="1" hidden></span>' + ("" if quiet else fill_pop()) + cancel_js + fx
            + dk.section("자산", asset, tab="자산", one_line=True)
            + dk.section("거래", rec_log, tab="거래", one_line=True)
            + dk.section("수익", rec_pl, tab="수익", one_line=True)
            + dk.section("성적표", IR.body(tabs=subtabs), tab="성적표", one_line=True)   # 거래 기록에서 센 거래 습관(mock_invest_report.py) — 예시 회원은 거래 100번인 다른 사람
            + dk.section("뉴스", subtabs("min", [("뉴스", news or MS.empty_card("모의투자 종목을 다룬 뉴스가 없습니다", "최근 7일 기준입니다")),
                                                ("일정", sched or MS.empty_card("다가오는 실적 발표가 없습니다", NO_SCHED))], top=4), tab="뉴스", one_line=True)
            + dk.section("알림", MI.alerts_body().replace('href="mock_invest-wallet.html"', 'data-mock="1" href="#"'), tab="알림", one_line=True)
            + MI.tax_tab()
            + rank_open(split)
            + dk.section("설정", mi_settings(), tab="설정", one_line=True))


def invest_first(dots, go):
    """빈 지갑 가운데 묶음 — 제목 두 줄 → 캐릭터 그림 → 주황 단추(go = 단추의 속성) → 회색 카드(점 줄). 목업과 발행 페이지(publish_invest_page.py)가 함께 쓴다."""
    mag = ('<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true" style="flex:none;display:block;">'
           '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>')   # 사이트 검색 창 돋보기와 같은 그림(site-search/search.js)
    btn = (f'<a {go} role="button" style="{dk.BTN_GO}display:flex;align-items:center;justify-content:center;gap:6px;width:52%;'
          f'margin:14px auto 0;font-size:16px;line-height:24px;padding:11px 12px;text-decoration:none;background:#F97316;border-color:#F97316;color:#fff;">{mag}<span>종목 찾아보기</span></a>')
    dot_rows = "".join(f'<span style="display:flex;align-items:flex-start;gap:7px;{"" if j == 0 else "margin-top:6px;"}">'
                       f'<span aria-hidden="true" style="flex:none;width:3px;height:3px;border-radius:50%;background:#333;margin-top:10px;"></span>'
                       f'<span style="min-width:0;">{esc(x)}</span></span>' for j, x in enumerate(dots))
    return (f'<div style="margin:52px 0 8px;text-align:center;">'   # 모의투자 금액 카드 아래 22 → 52 (12-18 사용자 +30)
             f'<div style="font-size:18px;line-height:27px;font-weight:400;color:#111;word-break:keep-all;">'   # 제목 = 캐릭터 위 · 굵기 없음 (12-18 사용자)
             f'아직 산 종목이 없네요.<br>이제 투자할 때가 왔어요!</div>'
             f'<img src="{MI_IMG.format("mi_new_shop")}" alt="" width="720" height="320" style="display:block;margin:27px auto 0;width:min(50%,200px);height:auto;aspect-ratio:720/320;border-radius:0;">'
             f'{btn}'
             f'<div style="margin-top:20px;text-align:left;background:#F1F5F9;border-radius:12px;padding:14px 14px;font-size:15px;line-height:22px;color:#333;white-space:normal;word-break:keep-all;">{dot_rows}</div>'
             f'<div style="height:12px;"></div></div>')


def invest_cash(won, usd, btn):
    """빈 지갑 `주문 가능 금액` 카드(btn = 카드 아래 환전 버튼). 목업과 발행 페이지(publish_invest_page.py)가 함께 쓴다."""
    # 주문 가능 금액 = 줄 앞 기본형 회색 원 아이콘(₩ · $) · 이름 아래 설명 · 오른쪽 금액 (12-18 사용자)
    cash_rows = [("won", "원화", won, ""),   # 원화 설명 줄 = 뺌(누구나 아는 말) (12-19 사용자)
                 ("dollar", "달러", usd, "미국 주식을 매수할 때 부족한 달러만큼 원화에서 자동으로 환전됩니다")]
    sub_line = lambda sb: (f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.SUB};word-break:keep-all;">{esc(sb)}</span>' if sb else "")   # 설명이 없으면 줄 자체를 두지 않는다
    cash = "".join(f'<span style="{dk.MULTI_ROW}{"" if i == 0 else dk.MULTI_SEP}align-items:flex-start;white-space:normal;">'
                   f'<span style="display:flex;align-items:flex-start;gap:6px;min-width:0;"><span style="flex:none;margin-top:1px;">{dk.soft_icon(k)}</span>'
                   f'<span style="min-width:0;"><span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;">{esc(n)}</span>'
                   f'{sub_line(sb)}</span></span>'
                   f'<span style="flex:none;font-size:16px;line-height:24px;font-weight:700;color:#111;white-space:nowrap;">{v}</span></span>'
                   for i, (k, n, v, sb) in enumerate(cash_rows))
    # 제목 = `올해 낸 수수료 · 세금은?` 과 같은 작은 제목(앞 ※ · 16 굵게)
    # ※ 작은 제목 · 툴팁 없음 (12-18 사용자)
    return (f'<div style="display:flex;align-items:center;margin:24px 0 8px;padding:0 {dk.ALIGN_PX}px;">{dk.CHART_TITLE}주문 가능 금액</span></div>') + f'<div data-cards="1" style="margin:0 0 8px;"><span style="{dk.MULTI}">{cash}{btn}</span></div>'


def invest_new():
    """빈 지갑 첫 화면 (12-18 사용자) — `10억원 받고 시작하기` 바로 뒤. 탭은 모의투자 페이지와 같은 9개(자산 · 거래 · 수익 · 성적표 · 뉴스 · 알림 · 세금 · 순위 · 설정).
      자산 = 모의투자 금액 카드(주황 · 금액 빨강 · 10억 · 수익 0) → 30 더 띄우고 가운데 제목(보통 굵기) → 캐릭터 그림 → 가운데 `종목 찾아보기`(돋보기) → 회색 카드(안내 세 줄) → 주문 가능 금액(원화 10억 · 달러 0).
      이름 = `총자산` 대신 `모의투자 금액` — 진짜 자산처럼 읽히지 않게, `가상 금액`은 가상자산(암호화폐) 법 용어와 겹쳐 안 씀 (12-18). `현금` 대신 `주문 가능 금액`.
      `종목 찾아보기` = 종목 모아보기(한국 시가총액 탭) — 무엇을 살지 아직 모르는 사람이 많아 검색보다 목록부터.
      거래 · 수익 · 뉴스 · 알림 · 세금 = 빈 카드(댓글 0 카드와 같은 꼴), 순위 · 설정 = 모의투자 페이지 부품 그대로.
      그림 = 카트 미는 상승이 · 쇼핑 목록 든 하락이(12-18 사용자 확정, 빌딩 · 망원경 시안과 카드 안 시안은 뺌).
      그림 = 사용자 그림 한 장(mock-invest/src/mi_new_ab.png)을 위 · 아래로 잘라 씀, 망원경 상승이 오른눈 꼬리선은 지우고 동그란 눈동자로 다시 그림(mi_new_ab_fixed.png)."""
    head = MS.big_card("모의투자 금액", MI.START, MI.START, [("수익 금액", 0, MI.START, False)], "positive")
    head = head.replace("font-size:21px;line-height:28px;font-weight:800;color:#111;", f"font-size:21px;line-height:28px;font-weight:800;color:{dk.UP};", 1)   # 금액 = 오른 가격 색(빨강) (12-18 사용자)   # 카드 색 = 상승 · 이익 테마 카드(주황) — 숫자 색은 수익 0 그대로 (12-18 사용자)
    # 가운데 제목(두 줄) → 캐릭터 그림 → `종목 찾아보기`(가운데, 앞에 검색 돋보기) → 20 띄우고 회색 카드(점 세 줄) (12-18 사용자)
    # 그림 = 카트(mi_new_shop) — 사용자 그림 한 장(mock-invest/src/mi_new_ab.png)의 아래 장면
    dots = ["종목 찾아보기를 누르면 종목 모아보기로 가요.",   # 점 세 줄 (12-18 사용자)
            "마음에 드는 종목을 골라 Newfact 의 뉴스 · 실적 · 차트를 살펴보세요.",
            "종목 페이지 맨 아래 모의투자 줄에서 수량을 넣으면 첫 매수가 돼요."]
    first = invest_first(dots, 'href="../../stock-lists/output/mock_stock-lists-live-kr.html"')
    # 달러 미리 사 두기 = 카드 아래 흰 버튼 → `원화 → 달러 바꾸기` 창 (12-18 사용자: 실전처럼 환전 먼저도 되게, 자동 환전은 그대로)
    kx_btn = (f'<span style="display:block;padding:0 12px 14px;"><a role="button" data-kx-open="1" style="{MS.WHITE_BTN}width:100%;">{MI.kx_label(18)}</a></span>')
    cash = invest_cash(MS.won_html(MI.START, 16), MI.usd(0), kx_btn)
    cash += MI.BAR_CSS + MI.kx_sheet(MI.START).replace("data-kx-sheet", f'data-kx-sheet data-stk="{STK.format("up_buy")}"', 1) + MI.KX_JS
    def empty(t, sb, img):
        """빈 탭 안내 = 카드 없이 화면 가운데 — 위 글(18/27 보통 #111 · 아래 15/23 #6B7280) → 27 띄우고 캐릭터 그림 (12-18 사용자: `아직 산 종목이 없네요` 같은 꼴).
        그림 = mock-invest/output/img/mi_empty_{img}.webp(16:9) — 아직 없으면 빈 카드 스티커를 임시로."""
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mock-invest", "output", "img", f"mi_empty_{img}.webp")
        pic = (f'<img src="{MI_IMG.format("mi_empty_" + img)}" alt="" width="640" height="360" style="display:block;margin:27px auto 0;width:min(48%,192px);height:auto;aspect-ratio:16/9;">'
               if os.path.exists(f) else
               f'<img src="{MS.EMPTY_STK}" alt="" width="96" height="96" style="display:block;margin:27px auto 0;width:96px;height:96px;object-fit:contain;">')
        return (f'<div style="display:flex;flex-direction:column;justify-content:center;align-items:center;min-height:calc(100svh - 280px);text-align:center;word-break:keep-all;">'
                f'<div style="font-size:18px;line-height:27px;font-weight:400;color:#111;">{esc(t)}</div>'
                f'<div style="margin-top:4px;font-size:15px;line-height:23px;color:#6B7280;">{esc(sb)}</div>{pic}</div>')
    return ('<span data-lead="1" hidden></span><span data-mi-page="1" hidden></span>'
            + dk.section("자산", dk.cards(head) + first + cash, tab="자산", one_line=True)
            + dk.section("거래", empty("아직 주문한 기록이 없습니다", "주문하면 매수 · 매도 · 미체결로 나뉘어 쌓입니다", "trade"), tab="거래", one_line=True)
            + dk.section("수익", empty("아직 수익 기록이 없습니다", "종목을 매도하거나 배당을 받으면 쌓입니다", "profit"), tab="수익", one_line=True)
            + dk.section("성적표", empty("아직 성적표가 없습니다", "거래가 쌓이면 여기에 정리됩니다", "report"), tab="성적표", one_line=True)
            + dk.section("뉴스", empty("모의투자 종목을 다룬 뉴스가 없습니다", "종목을 사면 그 종목 뉴스가 모입니다", "news"), tab="뉴스", one_line=True)
            + dk.section("알림", empty("아직 알림이 없습니다", "체결되면 여기에 알려 드립니다", "alert"), tab="알림", one_line=True)
            + dk.section("세금", empty("아직 낸 비용 · 세금이 없습니다", "수수료 · 세금은 체결 때 실전처럼 뗍니다", "tax"), tab="세금", one_line=True)
            + rank_open(mode="off")
            + dk.section("설정", mi_settings(), tab="설정", one_line=True)
            + '<style>.post-shell .post-nav,.post-shell.ends-text .post-nav{border-bottom:0 !important;}</style>')   # 글 끝 목록 · TOP 줄 아래 구분선 빼기 (12-18 사용자)


def page(held, by_name, signed, has_watch, mode="view", swipe=True):
    if mode == "edit":   # `보유 종목 편집` = 따로 한 화면 — MY 탭(보유 · 관심 · 글 · 전망) 없이
        WG_TAIL[:] = []
        return hold_edit(held)
    # 빈 머리 표시 — 테마 탭 장치는 `첫 data-cards/data-lead 부터 첫 h2 전까지`를 첫 탭 머리로 옮긴다(종목 모아보기와 같은 까닭).
    # 없으면 보유 종목이 빈 화면일 때 관심 탭의 숨은 목록 칸이 첫 data-cards 로 잡혀 관심 탭 내용이 보유 종목 탭으로 끌려갔다
    return (mc.CSS + '<span data-lead="1" hidden></span>'
            + dk.section("보유종목", hold_tab(held, swipe), tab="보유종목", one_line=True)
            + dk.section("투자분석", analysis_tab(held), tab="투자분석", one_line=True)   # 보유 종목 매수 · 매도 기록에서 센 거래 습관 = 모의투자 성적표와 같은 부품 (12-19 사용자)
            + dk.section("관심종목", watch_tab(has_watch), tab="관심종목", one_line=True)
            + dk.section("내가 쓴 글", posts_tab(signed), tab="내가 쓴 글", one_line=True))   # 내 전망 · 모의투자 · 뉴스 = 따로 페이지, 하단 MY 메뉴로 (12-16 사용자)


def news_page(held):
    """`뉴스` 페이지 (12-16 사용자: MY 보유 종목 콘텐츠 탭의 뉴스를 따로 한 페이지로, 일정 탭도 여기로).
    1단 탭 = 뉴스 · 일정. 뉴스 = 보유 종목 뉴스(방향 막대 → 종목 고르기 → 기사 목록), 일정 = 다음 실적 발표 · D-10 라벨."""
    news, sched = hold_newstab(held), hold_schedule(held)
    return ('<span data-lead="1" hidden></span>'
            + dk.section("뉴스", news or MS.empty_card("보유 종목을 다룬 뉴스가 없습니다", "최근 7일 기준입니다"), tab="뉴스", one_line=True)   # 12-17 사용자: 제목 줄 = `내 보유 종목 뉴스` · 탭은 `뉴스`
            + dk.section("일정", sched or MS.empty_card("다가오는 실적 발표가 없습니다", NO_SCHED), tab="일정", one_line=True))


def fc_page(signed):
    """`내 전망` 페이지 (12-16 사용자: MY 탭에서 따로 한 페이지로). 1단 탭 = 기록 · 성적표 — 모의투자처럼 탭 단계를 하나 올림.
    로그인 안 함 = fc_empty (내가 쓴 글 빈 화면 꼴 + 쓰는 법 · 볼 수 있는 것)."""
    if not signed:
        return '<span data-lead="1" hidden></span>' + fc_empty()
    return ('<span data-lead="1" hidden></span>'
            + dk.section("기록", fc_body("mock_myfc_mine.html"), tab="기록", one_line=True)
            + dk.section("성적표", fc_body("mock_myfc_report.html"), tab="성적표", one_line=True))


def write(body, name, signed, edit=False, title=None, back=None, here="my", sub="", doc=None):
    """doc = 목업 목록에 보이는 한글 이름(페이지 <title>). 화면마다 다르게 적어야 목록이 파일 이름 조각(`· page · edit`)을 붙이지 않는다."""
    label = title or (ME if signed else "로그인")
    path = dk.write_mock(MS.head_label(label) + '<span data-no-share="1" hidden></span>' + dk.align_titles(dk.WRAP_OPEN + body + dk.WRAP_CLOSE),
                         os.path.join(OUT, name), doc or title or "MY")
    if path:
        pg = open(path, encoding="utf-8").read()
        pg = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + header(signed, here), pg, count=1)
        pg = pg.replace("</body>", "".join(WG_TAIL) + MS.MOCK_JS + PICKER[0] + ADD_JS + FLOW_JS + REC_JS + HOLD_CSS + HOLD_JS + SET_JS + title_js(signed, edit, title, back, sub, out=here == SET_PAGE) + tabbar(here, signed)
                             + ("" if edit and not title else confirm_pops(signed) + MI.POP_JS) + "</body>", 1)
        open(path, "w", encoding="utf-8").write(dates_short(tips_to_front(pg)))
    print(f"[MY] {name}")


PICKER = [""]
# `⊕ 보유 종목 추가` = 아래에서 입력 창이 올라온다(늘 떠 있지 않음). 닫기 = X · 어두운 바깥. 테마 탭 칸 밖(body)으로 옮겨 화면 전체 위에 띄운다
ADD_JS = ("<script>(function(){function sheet(){return document.querySelector('[data-ms-sheet]');}"
          "function open(){var sh=sheet();if(!sh)return;if(sh.parentNode!==document.body)document.body.appendChild(sh);sh.hidden=false;document.body.classList.add('menu-open');window.nfSheetLock(true);"
          "requestAnimationFrame(function(){requestAnimationFrame(function(){sh.classList.add('on');});});}"   # 한 번 그린 뒤 on → 밑에서 올라옴
          "function close(){var sh=sheet();sh.classList.remove('on');document.body.classList.remove('menu-open');window.nfSheetLock(false);setTimeout(function(){if(!sh.classList.contains('on'))sh.hidden=true;},300);}"
          "document.addEventListener('click',function(e){var sh=sheet(),b;if(e.target.closest('[data-ms-add]')){open();return;}"
          "if(sh&&(e.target.closest('[data-ms-sheet-x]')||e.target===sh)){close();return;}"
          "if(e.target.closest('[data-ms-dirty]')){document.querySelectorAll('[data-ms-save]').forEach(function(x){x.hidden=false;});return;}"   # 칸 안 저장 · 삭제 = 바뀐 것 있음 → 끝 줄 저장
          "if((b=e.target.closest('[data-nf]'))){var k=b.getAttribute('data-nf'),G=b.closest('[data-nfg]')||document;G.querySelectorAll('[data-nf]').forEach(function(x){x.setAttribute('aria-selected',x===b);});"
          "G.querySelectorAll('[data-nfp]').forEach(function(p){p.hidden=p.getAttribute('data-nfp')!==k;});}});"
          # 확인용: 주소 끝 ?sheet=1 = 입력 창 연 모습 · ?row=us-0 = 그 줄 수정 칸 · ?del=us-0 = 삭제 확인 · ?changed=1 = 저장이 나온 모습
          "window.addEventListener('load',function(){setTimeout(function(){var q=location.search,m;if(/[?&]sheet=1/.test(q))open();"
          "if(/[?&]changed=1/.test(q))document.querySelectorAll('[data-ms-save]').forEach(function(x){x.hidden=false;});"
          "if((m=/[?&](row|del)=([\\w-]+)/.exec(q))){var b=document.querySelector('[data-ms-open=\"'+(m[1]==='row'?'edit-':'del-')+m[2]+'\"]');if(b)b.click();}},150);});})();</script>")

# 보유 종목 차트 보기 — 관심 종목 탭(stock-lists/mock_watch_groups.py)의 `.wg-*` CSS · 작은 봉차트 그리기를 그대로 옮김.
# 두 칸 보기 · 전체 화면 = 종목 페이지 봉차트(candle_chart.js, 관심 탭이 이미 붙임)
HOLD_CSS = ("<style>[data-hc-note][hidden],[data-hc-basis][hidden],[data-alert][hidden]{display:none !important;}"
            ".wg-swl{display:inline-flex;align-items:center;gap:10px;min-width:0;}"
            ".hc-bell{position:relative;padding:0;font:inherit;}.hc-bell[aria-pressed=\"true\"]{border-color:#111 !important;}[data-alert] details[open]>summary .fc-plus-v{display:none;}"   # 알림을 펼친 동안 = 테두리 1px #111(고른 탭 테두리와 같게) · 뉴스 줄 + 는 펼치면 −
            ".hc-bell b{position:absolute;top:-7px;right:-7px;min-width:18px;height:18px;padding:0 5px;box-sizing:border-box;border-radius:9px;"
            "background:var(--accent,#FF3333);color:#fff;font:700 12px/18px var(--num,inherit);text-align:center;}.hc-hold{position:absolute;left:-9999px;top:0;width:360px;height:0;overflow:hidden;}"
            "[data-hc-grid][hidden],[data-hc-list][hidden]{display:none !important;}"
            ".wg-big [data-hc]>div:not(:has(>canvas)){display:none !important;}"
            ".wg-big [data-hc] canvas~:nth-child(2),.wg-big [data-hc] canvas~:nth-child(3),.wg-big [data-hc] canvas~:nth-child(5){display:none !important;}"
            ".wg-big [data-hc]{min-height:0 !important;}</style>")
TREND_TIP = tip_front("· 상승추세 : 종가가 200일 평균선보다 위에 있습니다.\n· 하락추세 : 종가가 200일 평균선보다 아래에 있습니다.\n· 기준 : 블로그 종목 페이지와 같은 종가로 매일 다시 판정합니다.")
HOLD_JS = r"""<script>(function(){if(!document.querySelector('[data-hc-box]'))return;
var UP='__UP__',DN='__DN__',VIEW='price',COLS=2,UNIT='D',PAN={},DRAG=null,PEN='__PEN__',BELL='__BELL__';   /* 가격이 먼저 · 기본 (12-14 밤 사용자) */
var FSI='<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#111" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 2h4v4M14 2l-4 4M6 2H2v4M2 2l4 4M10 14h4v-4M14 14l-4-4M6 14H2v-4M2 14l4-4"/></svg>',
 ICO4='<svg viewBox="0 0 16 16" width="16" height="16" role="img" aria-label="네 칸씩 보기"><path d="M2.5 2.5h4.5v4.5h-4.5zM9 2.5h4.5v4.5H9zM2.5 9h4.5v4.5h-4.5zM9 9h4.5v4.5H9z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>',
 ICO2='<svg viewBox="0 0 16 16" width="16" height="16" role="img" aria-label="두 칸씩 보기"><path d="M2.5 2.5h11v4.5h-11zM2.5 9h11v4.5h-11z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>';
function seenKey(B){return 'as-alert-seen-'+B.getAttribute('data-hc-box');}
function seen(B){try{return localStorage.getItem(seenKey(B))===B.getAttribute('data-akey');}catch(e){return !!B.__seen;}}   /* 한 번 눌러 본 알림 묶음 = 숫자 숨김, 새 알림이 생기면 다시 (12-20 사용자) */
function bellOf(B){var n=+B.getAttribute('data-alerts')||0;if(!n)return '';var on=!!B.querySelector('[data-alert]:not([hidden])');
 var h=BELL.replace(/__N__/g,n).replace('__ON__',on);return seen(B)?h.replace(/<b>.*?<\/b>/,''):h;}
function hold(s){return document.querySelector('[data-hc="'+s+'"]');}
function weekly(b){var out=[],k0='';b.forEach(function(x){var t=new Date(x[0]+'T00:00:00Z');t.setUTCDate(t.getUTCDate()-(t.getUTCDay()+6)%7);var k=t.toISOString().slice(0,10);
 if(k!==k0){k0=k;out.push(x.slice());}else{var c=out[out.length-1];c[2]=Math.max(c[2],x[2]);c[3]=Math.min(c[3],x[3]);c[4]=x[4];}});return out;}
function src(s){var h=hold(s);if(!h)return [];var k='__'+UNIT;if(!h[k]){var b;try{b=JSON.parse(h.getAttribute('data-candle')).bars;}catch(e){b=[];}h[k]=UNIT==='W'?weekly(b):b;}return h[k];}
/* 작은 봉차트 = 관심 탭 thumb() 와 같은 그림(봉 3 · 칸 4 · 이동평균 둘 · 뒤 격자 · 아래 날짜 줄) */
function thumb(s,w,H){var sr=src(s);if(sr.length<5)return '';
 var SLOT=4,BW=3,AX=16,h=H-AX,n=Math.min(Math.floor(w/SLOT),sr.length),mx=sr.length-n,pan=Math.max(0,Math.min(PAN[s]||0,mx));PAN[s]=pan;
 var off=sr.length-n-pan,v=sr.slice(off,off+n),ma=UNIT==='W'?[13,26]:[20,60],MC=['#E5534B','#F08C2E'];
 var lo=Infinity,hi=-Infinity;v.forEach(function(b){if(b[3]<lo)lo=b[3];if(b[2]>hi)hi=b[2];});var rg=hi-lo||1;
 function Y(p){return Math.round((5+(h-10)*(1-(p-lo)/rg))*10)/10;}
 function X(i){return i*SLOT+(SLOT-1)/2+.5-(BW%2?0:.5);}
 var o='',g='',tx='',STEP=13;for(var q=1;q<=3;q++){var gy=Math.round(h*q/4)+.5;g+='M0 '+gy+'H'+w;}
 v.forEach(function(b,i){if((off+i)%STEP)return;var x=Math.round(X(i))+.5;g+='M'+x+' 0V'+h;
  var pv=sr[off+i-STEP],ny=pv&&pv[0].slice(0,4)!==b[0].slice(0,4),lab=(ny?b[0].slice(2,4)+'/':'')+b[0].slice(5,7)+'/'+b[0].slice(8,10),ed=ny?26:16;
  if(x>ed&&x<w-ed)tx+='<text x="'+x+'" y="'+(h+13)+'" text-anchor="middle" font-size="12" fill="#6B7280"'+(ny?' font-weight="700"':'')+'>'+lab+'</text>';});
 g+='M0 '+(h+.5)+'H'+w;o+='<path d="'+g+'" stroke="#ECF0F5" stroke-width="1" fill="none"/>'+tx;
 ma.forEach(function(pn,mi){var d='';for(var i=0;i<n;i++){var j=off+i;if(j<pn-1)continue;var sum=0;for(var k=j-pn+1;k<=j;k++)sum+=sr[k][4];
   var y=Y(sum/pn);if(y<0||y>h)continue;d+=(d?'L':'M')+X(i)+' '+y;}
  if(d)o+='<path d="'+d+'" fill="none" stroke="'+MC[mi]+'" stroke-width="1" opacity=".8"/>';});
 var wu='',wd='',wf='',bu='',bd='';v.forEach(function(b,i){var x=Math.round(X(i))+.5,t='M'+x+' '+Y(b[2])+'V'+Y(b[3]);
  var y1=Y(Math.max(b[1],b[4])),y2=Y(Math.min(b[1],b[4]));if(y2-y1<1)y2=y1+1;var r='M'+(x-BW/2)+' '+y1+'h'+BW+'V'+y2+'h-'+BW+'z';
  if(b[4]>b[1]){wu+=t;bu+=r;}else if(b[4]<b[1]){wd+=t;bd+=r;}else wf+=t+'M'+(x-BW/2)+' '+(y1+.5)+'h'+BW;});
 o+='<path d="'+wu+'" stroke="'+UP+'" stroke-width="1"/><path d="'+wd+'" stroke="'+DN+'" stroke-width="1"/><path d="'+wf+'" stroke="#9CA3AF" stroke-width="1"/><path d="'+bu+'" fill="'+UP+'"/><path d="'+bd+'" fill="'+DN+'"/>';
 return '<svg viewBox="0 0 '+w+' '+H+'" width="'+w+'" height="'+H+'" aria-hidden="true">'+o+'</svg>';}
function sw2(at,xs,on,lab){return '<div class="mkt-tabs seg-row" role="tablist" aria-label="'+lab+'">'+xs.map(function(x){return '<button class="seg" type="button" '+at+'="'+x[0]+'" aria-selected="'+(on===x[0])+'">'+x[1]+'</button>';}).join('')+'</div>';}
function home(){var hd=document.querySelector('.hc-hold');[].forEach.call(document.querySelectorAll('[data-hc-grid] [data-hc]'),function(r){hd.appendChild(r);});}
function draw(){home();[].forEach.call(document.querySelectorAll('[data-hc-box]'),function(B){var info=JSON.parse(B.getAttribute('data-info')),syms=Object.keys(info),nt=B.querySelector('[data-hc-note]');
 if(nt){nt.hidden=true;B.insertBefore(nt,B.firstChild);}   /* 다시 그리기 전에 추세 문구를 제자리로(지우지 않게) */
 B.querySelector('[data-hc-sw]').innerHTML='<div class="wg-sw"><span class="wg-swl">'+sw2('data-hv',[['price','가격'],['chart','차트']],VIEW,'종목 표시')+(VIEW==='chart'?'':bellOf(B))+'</span>'+(VIEW==='chart'?'<span class="wg-swr">'+sw2('data-hcols',[[2,ICO4],[1,ICO2]],COLS,'한 화면에 보이는 수')+sw2('data-hunit',[['D','일봉'],['W','주봉']],UNIT,'차트 봉')+'</span>':(B.hasAttribute('data-nopen')?'<span data-hc-slot></span>':PEN))+'</div>';
 [].forEach.call((B.parentNode||B).querySelectorAll('[data-hc-basis]'),function(x){x.hidden=VIEW==='chart';});   /* 종가 기준 · 추세 문구 = 가격 보기에서만 (12-20 사용자) */
 var sl=B.querySelector('[data-hc-slot]');if(sl&&nt){sl.appendChild(nt);nt.hidden=false;}
 var cl=B.getAttribute('data-close');if(cl&&sl&&VIEW!=='chart'){var ce=document.createElement('span');ce.textContent=cl;ce.style.cssText='font-size:14px;line-height:20px;color:#6B7280;white-space:nowrap;margin-right:4px;';sl.parentNode.insertBefore(ce,sl);}   /* 넘겨보기 시안 = 연필 앞 종가 날짜 */
 var g=B.querySelector('[data-hc-grid]'),L=B.querySelector('[data-hc-list]');
 if(VIEW!=='chart'){g.hidden=true;L.hidden=false;return;}
 g.hidden=false;L.hidden=true;
 var bw=g.clientWidth||358,cw=((COLS===1?bw:Math.floor((bw-8)/2))-14)&~1,ch=230,sh=ch-66;
 g.innerHTML='<div class="wg-grid"'+(COLS===1?' style="grid-template-columns:1fr;"':'')+'>'+syms.map(function(s){var r=info[s],
   fs='<button type="button" class="wg-fs" data-hfull="'+s+'" aria-label="'+r.n+' 전체 화면">'+FSI+'</button>';
  if(COLS===1)return '<div class="wg-cell wg-big"><span class="wg-ch"><span class="wg-lg">'+r.l+'</span><span class="wg-nm"><span class="wg-l1"><b>'+r.n+'</b><span class="wg-pc">'+r.pc+'</span><span class="wg-x1">'+r.p+'</span></span></span>'+fs+'</span><div data-hslot="'+s+'"></div></div>';
  return '<div class="wg-cell" data-hcell="'+s+'" data-w="'+cw+'" data-h="'+sh+'" style="height:'+ch+'px;"><span class="wg-ch wg-ch4"><span class="wg-nm"><span class="wg-l1"><span class="wg-lg wg-lg4">'+r.l+'</span><b>'+r.n+'</b></span>'+
   '<span class="wg-l2">'+r.pc+'<span class="wg-x1">'+r.p+'</span></span></span>'+fs+'</span><span data-th>'+thumb(s,cw,sh)+'</span></div>';}).join('')+'</div>';
 if(COLS===1)[].forEach.call(g.querySelectorAll('[data-hslot]'),function(sl){var r=hold(sl.getAttribute('data-hslot'));
  if(r){sl.appendChild(r);if(r.__c){if(r.__c.unit!==UNIT){r.__c.unit=UNIT;r.__c.build();}r.__c.topBar();r.__c.draw();}}});});}
document.addEventListener('click',function(e){var b;
 if((b=e.target.closest('[data-hbell]'))){var B=b.closest('[data-hc-box]'),on=b.getAttribute('aria-pressed')!=='true';   /* 종 = 이 탭 종목 줄 아래 알림 칸 펼치기 · 접기 */
  [].forEach.call(B.querySelectorAll('[data-alert]'),function(x){x.hidden=!on;});b.setAttribute('aria-pressed',on);
  B.__seen=true;try{localStorage.setItem(seenKey(B),B.getAttribute('data-akey'));}catch(e){}var nb=b.querySelector('b');if(nb)nb.remove();return;}
 if((b=e.target.closest('[data-hv]'))){VIEW=b.getAttribute('data-hv');draw();return;}
 if((b=e.target.closest('[data-hcols]'))){COLS=+b.getAttribute('data-hcols');draw();return;}
 if((b=e.target.closest('[data-hunit]'))){UNIT=b.getAttribute('data-hunit');PAN={};draw();return;}
 if((b=e.target.closest('[data-hfull]'))){var h=hold(b.getAttribute('data-hfull'));if(h&&h.__c)h.__c.toggleFull();return;}
 if(e.target.closest('[data-sub^="hold:"]')||e.target.closest('[role="tab"]'))setTimeout(draw,0);});   /* 숨은 탭이 열리면 그 폭으로 다시 */
/* 작은 차트 = 옆으로 밀면 지난 구간(관심 탭과 같음) */
document.addEventListener('pointerdown',function(e){var c=e.target.closest('[data-hcell]');if(!c||e.target.closest('[data-hfull]'))return;var s=c.getAttribute('data-hcell');
 DRAG={c:c,s:s,x:e.clientX,p:PAN[s]||0,mv:false};try{c.setPointerCapture(e.pointerId);}catch(_){}});
document.addEventListener('pointermove',function(e){if(!DRAG)return;var dx=e.clientX-DRAG.x;if(!DRAG.mv&&Math.abs(dx)<6)return;DRAG.mv=true;
 PAN[DRAG.s]=DRAG.p+Math.round(dx/4);DRAG.c.querySelector('[data-th]').innerHTML=thumb(DRAG.s,+DRAG.c.getAttribute('data-w'),+DRAG.c.getAttribute('data-h'));});
function up(){DRAG=null;}document.addEventListener('pointerup',up);document.addEventListener('pointercancel',up);
window.addEventListener('load',function(){setTimeout(draw,80);});window.addEventListener('resize',draw);draw();
})();</script>""".replace("__UP__", dk.UP).replace("__DN__", dk.DOWN).replace(
    "__PEN__", (f'<span style="display:inline-flex;align-items:center;gap:4px;min-width:0;">'
                # 연필 앞 = 종목 줄 `▲상승추세 · ▼하락추세` 가 무엇인지 (12-14 밤 사용자). 판정은 둘뿐 — 종가가 200일 평균선 위 · 아래
                '<span data-hc-slot></span>'   # 추세 문구는 페이지 HTML 에 두고(테마 ? 팝업이 처음 불러올 때 붙는다) 여기로 옮긴다
                f'<a href="{EDIT_PAGE}" aria-label="보유 종목 편집" title="보유 종목 편집" style="{MS.ICON_BTN}text-decoration:none;">{MS.icon_svg(MS.EDIT_GLYPH)}</a></span>')
    .replace("'", "\\'")).replace(
    "__BELL__", (f'<button type="button" class="hc-bell" data-hbell aria-pressed="__ON__" aria-label="알림 __N__건" title="알림" style="{MS.ICON_BTN}color:var(--accent,#FF3333);">'
                 # 종 = 연필 버튼과 같은 테두리 버튼 · 그림만 면, 숫자 = 동그라미(탭 밑줄 강조 색) 안 흰 글자 — `가격 | 차트` 스위치 옆, 가격 보기에서만 (12-20 사용자)
                 '<svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor" aria-hidden="true">'
                 '<path d="M12 2.5a1.2 1.2 0 0 1 1.2 1.2v.7A6.3 6.3 0 0 1 18.3 10.6V15l1.7 1.9a.8.8 0 0 1-.6 1.3H4.6a.8.8 0 0 1-.6-1.3L5.7 15v-4.4a6.3 6.3 0 0 1 5.1-6.2v-.7A1.2 1.2 0 0 1 12 2.5z"/>'
                 '<path d="M9.6 19.4h4.8a2.4 2.4 0 0 1-4.8 0z"/></svg><b>__N__</b></button>').replace("'", "\\'"))


def main():
    os.makedirs(OUT, exist_ok=True)
    st = MS.load()
    PICKER[0] = MS.picker_js(st)
    by_name = {s["n"]: s for s in st.values()}
    held = [(st[k], q, a) for k, (q, a) in MS.HOLD.items() if k in st]
    write(page(held, by_name, True, True) + fill_pop(), "mock_my-page.html", True, doc="MY 페이지")        # 적어 둔 뒤 · 로그인함 · 정산 뒤 처음 열면 체결 팝업
    write(page(held, by_name, True, True, swipe=True), "mock_my-page-swipe.html", True, doc="MY 페이지 · 가격 넘겨보기 (시안)")   # 12-22 사용자 시안 — 종목 줄 오른쪽 넘겨보기
    write(page(held, by_name, True, True, "edit"), EDIT_PAGE, True, edit=True, doc="보유 종목 편집")   # `종목 편집` 누른 뒤 = `보유 종목 편집` 화면
    write(page([], by_name, False, False), EMPTY_PAGE, False, doc="MY 페이지 · 처음 온 사람")
    _, tail = WG.watch_parts("us", "watch")   # 모의투자 페이지 = 관심 탭 없음 — `가격 | 차트` 스위치 · 차트 전체 화면에 쓰는 CSS · 차트 스크립트만
    WG_TAIL[:] = ["".join(re.findall(r"<style>.*?</style>|<script src=[^>]*></script>", WG.M.PAGE_CSS + tail, flags=re.S))]   # 알약 줄(sl-joined) 꼴 = 관심 탭 본문 CSS
    write(invest_page(), INVEST_PAGE, True, edit=True, title="모의투자", back="mock_my-page.html", here="invest", doc="모의투자")
    write(invest_new(), INVEST_NEW, True, edit=True, title="모의투자", back="mock_my-page.html", here="invest", doc="모의투자 빈 지갑 첫 화면")   # 시작 버튼 누른 바로 뒤
    write(invest_start(), INVEST_START, True, edit=True, title="모의투자", back="mock_my-page.html", here="invest", doc="모의투자 시작 전")   # 로그인 · 시작 전 = 탭 없는 한 화면
    write("<script>if(!location.hash)history.replaceState(null,'',location.pathname+location.search+'#tab-'+encodeURIComponent('순위'));</script>"
          + invest_page(quiet=True), INVEST_RANK, True, edit=True, title="모의투자", back="mock_my-page.html", here="invest", doc="모의투자 순위 · 한 순위에 섞은 안")
    write("<script>if(!location.hash)history.replaceState(null,'',location.pathname+location.search+'#tab-'+encodeURIComponent('순위'));</script>"
          + invest_page(split=True, quiet=True), INVEST_SPLIT, True, edit=True, title="모의투자", back="mock_my-page.html", here="invest", doc="모의투자 순위 · 칸을 나눈 안")
    write(rank_open(mode="guest", bare=True), INVEST_GUEST, True, edit=True, title="모의투자 순위", back="mock_my-page.html", here="invest", doc="모의투자 순위 · 시작 전 방문자")
    write("<script>if(!location.hash)history.replaceState(null,'',location.pathname+location.search+'#tab-'+encodeURIComponent('성적표'));</script>"
          + invest_page(quiet=True), INVEST_REPORT, True, edit=True, title="모의투자", back="mock_my-page.html", here="invest", doc="모의투자 성적표 (시안)")   # 성적표 탭으로 열림
    write(who_report(), INVEST_WHO, True, edit=True, title="성적표", back=INVEST_RANK, here="invest", doc="모의투자 다른 회원 성적표")   # 순위 줄 별명을 누른 뒤
    write(news_page(held), NEWS_MY, True, edit=True, title="내 보유 종목 뉴스", back="mock_my-page.html", here="news", doc="내 보유 종목 뉴스")
    write(fc_page(True), FC_PAGE, True, edit=True, title="내 전망 시나리오 기록", sub=FC_GRADE, back="mock_my-page.html", here="myfc", doc="내 전망 시나리오 기록")
    write(settings_page(True), SET_PAGE, True, edit=True, title="설정", back="mock_my-page.html", doc="설정")
    write(settings_page(False), SET_GUEST, False, edit=True, title="설정", back=EMPTY_PAGE, doc="설정 · 로그인 안 함")
    write(fc_page(False), FC_PAGE_EMPTY, False, edit=True, title="내가 생각한 전망 시나리오", back=EMPTY_PAGE, here="myfc", doc="내가 생각한 전망 시나리오 · 처음 온 사람")   # 순위 열린 뒤 = 순위 탭으로 열림   # 처음 온 사람 · 로그인 안 함 · 보유 종목 없음


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
