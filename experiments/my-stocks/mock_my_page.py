"""`MY` 페이지 목업 — 하단 고정 메뉴 다섯째 칸(인물 발언 자리) `MY`.

    python experiments/my-stocks/mock_my_page.py   → output/mock_my-page.html · -edit · -empty (목업 서버 `my-stocks` 묶음)
    python experiments/my-stocks/mock_my_stocks.py → output/mock_my-page-send.html · -receive (설정 → 다른 기기로 옮기기)

화면 (비공개 기획 `doc/기획/MY-페이지-기획.md` 3절):
  제목 줄  = 뒤로 가기 · `MY` 글자 대신 내 캐릭터 그림 + 별명(로그인 안 함 = 사람 그림 + `로그인`) · 오른쪽 톱니바퀴(설정) · 전체 메뉴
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
    내 전망 -fc = 1단 탭 기록 · 성적표(전망 시나리오 `내 기록` 본문 그대로) / 로그인 안 함(-fc-empty) = 하락이 권유 말풍선
    모의투자 -invest = 1단 탭 자산(미국 · 한국 · 자산 · 현금) · 거래(매수 · 매도 · 미체결) · 수익 · 뉴스(뉴스 · 일정) · 알림 · 세금 · 순위 · 설정
  설정(톱니바퀴) = 창 하나 — 프로필 편집 · 홈 첫 화면 · 다른 기기로 옮기기 · 로그아웃(또는 로그인) · 이 브라우저에서 모두 지우기
회원 예시 = 댓글 · 전망 목업과 같은 `주린이탈출`(오리 캐릭터 a12). 저장은 이 브라우저(보유 · 관심 종목 · 설정), 글 · 전망은 서버. 인터넷 · AI 0.
"""
import json
import os
import re
import sys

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

OUT = os.path.join(HERE, "output")
EDIT_PAGE = "mock_my-page-edit.html"   # 보유 종목 편집 — 따로 한 화면(MY 탭 없음)
SEND_PAGE, RECV_PAGE = "mock_my-page-send.html", "mock_my-page-receive.html"   # 옮기기 두 화면(mock_my_stocks.py 가 만듦)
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
    content = **콘텐츠 탭** — 1단 탭(빨간 바)과 사이에 다른 내용(총자산 카드 등)이 끼어 떨어져 있는 하위 탭: 높이 +10(34 → 44) · 글자 한 단계 위(14 → 15) (12-15 사용자)."""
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
FC_PAGE = "mock_my-page-fc.html"     # 내 전망 = 따로 한 페이지(12-16 사용자). 제목 = `내 전망 시나리오 기록` + 뒤에 등급 라벨 (12-17 사용자)
# 제목 뒤 등급 = 전망 시나리오 화면에서 별명 옆에 붙는 라벨 그대로(회색 알약 + 등급 아이콘, .mf-gr.is-big · .gi)
FC_GRADE = (f'<span class="mf-gr is-big" style="display:inline-flex;align-items:center;">'
            f'<span style="display:inline-flex;margin-right:4px;"><span class="gi gi-1" style="width:18px;height:18px;">'
            f'<img src="{FC}grade/g1.png" alt=""></span></span>작가 지망생</span>')   # 예시 회원 = 첫 등급(GRADES[0])
FC_PAGE_EMPTY = "mock_my-page-fc-empty.html"   # 로그인 안 함 = 권유 말풍선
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
    my_page = "mock_my-page.html" if signed else "mock_my-page-empty.html"
    a = lambda k, h, ic, n, s, vb="0 0 24 24": (f"<a data-set='{s}' data-tab='{k}' href='{h}'><svg xmlns='http://www.w3.org/2000/svg' viewBox='{vb}' fill='none' stroke='currentColor' "
                                                 f"stroke-linecap='round' stroke-linejoin='round' aria-hidden='true' stroke-width='2'>{ic}</svg><span>{n}</span></a>")
    nav = re.sub(r"<a data-tab='people'.*?</a>", a("my", my_page, ICON_MY, "MY", "a"), nav, flags=re.S)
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


WHAT = ("보유 종목 · 수량 · 평균 매수가를 적어 두면 수익금 · 수익률을 매일 종가로 계산합니다.",
        "보유 종목의 추세 · 다음 실적 발표 · 최근 뉴스를 한 화면에 모아 봅니다.",
        "로그인 없이 씁니다. 적은 내용은 이 브라우저에만 저장합니다.",
        "증권사 계좌는 연결하지 않습니다. 직접 적은 숫자만 씁니다.")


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
    rows = [("전체", "처음 10억 원 대비 수익률(%)", "내 자산", total_pct, None, None),   # 전체 = 비교 대상 없음 (12-16 사용자)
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
FEE_TIP = ("· 매매 수수료 : 살 때 · 팔 때 거래 금액의 한국 0.015% · 미국 0.25%\n"
           "· 기준 : 키움증권 앱 기본 요율(이벤트 우대 없음)입니다. 쓰는 증권사 요율과 다를 수 있습니다.")
TAX_TIP = ("· 증권거래세 : 한국 주식을 팔 때 판 금액의 0.20%\n"
           "· 미국 주식 양도세 : 한 해 동안 판 이익 · 손실을 원화로 더해 250만 원을 뺀 뒤 22%(양도소득세 20% + 지방소득세 2%), 다음 해 5월 신고\n"
           "· 미국 주식 금액은 1달러 " + f"{MS.FX:,.0f}" + "원으로 바꿔 셉니다.")


RATE_TIP = ("· 수익률 : 정산 금액 ÷ 산 금액 − 1\n· 정산 금액 : 판 금액에서 팔 때 수수료 · 증권거래세(한국)를 뺀, 계좌에 들어온 금액\n· 산 금액 : 그날 평균 매수가 × 수량 + 살 때 수수료\n"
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


REC_JS = ("<style>[data-rg] [data-d][hidden],[data-rg] [hidden][data-rcard],[data-rg] [data-rsec][hidden],[data-rec-sumrow][hidden],[data-rcustom][hidden]{display:none !important;}[data-rd]{position:relative;overflow:hidden;}[data-rd]::-webkit-date-and-time-value{text-align:left;min-width:0;}[data-rd]::-webkit-calendar-picker-indicator{position:absolute;inset:0;width:auto;height:auto;margin:0;padding:0;opacity:0;cursor:pointer;}</style><script>(function(){var UP='" + dk.UP + "',DN='" + dk.DOWN + "',FIRST={},CD=" + json.dumps(dk.CARD_DIR) + ";"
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


def hold_tab(held):
    """보유 종목 탭 — 두 상태. 입력 창(`보유 종목 추가`)은 늘 떠 있지 않고 `⊕ 보유 종목 추가`를 누를 때만 아래에서 올라온다.
      empty = 아직 안 적음: 빈 카드 · `보유 종목 추가` 버튼 · 받아 오기 링크 · 무엇을 하나요?
      view  = 적어 둔 뒤: 총액 카드 · 콘텐츠 탭(미국 · 한국 · 자산 · 거래 · 수익) · 종목 탭 = 가격 | 차트 · 목록 끝 `종가 기준입니다` · `⊕ 보유 종목 추가`"""
    sheet = MS.add_form(held)[1]
    if not held:
        what = "".join(f'<li style="margin:0 0 6px;">{esc(t)}</li>' for t in WHAT)
        return (MS.empty_card("아직 적어 둔 보유 종목이 없습니다", "종목 · 수량 · 평균 매수가를 적어 보세요")
                + f'<a data-ms-add="1" role="button" style="{dk.BTN_GO}display:flex;align-items:center;justify-content:center;width:100%;box-sizing:border-box;margin:10px 0 0;font-size:16px;line-height:24px;padding:11px 12px;">보유 종목 추가</a>'
                + f'<p style="{MS.SMALL}text-align:center;padding-left:0;margin:10px 0 12px;">다른 기기에서 쓰던 내용이 있나요? <a href="{RECV_PAGE}" style="color:#111;font-weight:700;text-decoration:underline;">받아 오기</a></p>'
                + dk.section("무엇을 하나요?", f'<ul style="font-size:{dk.BODY};line-height:{dk.LH_BODY};color:#333;margin:0 0 12px;padding-left:{dk.ALIGN_PX + 22}px;">{what}</ul>', one_line=True)
                + sheet)
    us = [h for h in held if h[0]["m"] == "us"]
    kr = [h for h in held if h[0]["m"] == "kr"]
    foot = hold_foot(MS.basis_text(trend=True))   # `종가 기준이며, 추세는 200일 평균선 기준입니다` 한 문장 (12-16 사용자)
    # 총액 카드(보유 종목 페이지에서 정한 것 그대로) 아래 하위 탭 = 미국 종목 · 한국 종목 · 일정 · 뉴스 (12-14 사용자)
    # 종목 탭 = `가격 | 차트`(가격이 먼저, 12-14 밤 사용자). 가격 = 종목 줄(오늘 | 수익률 | 추세 · 수익금)
    trade, profit = hold_record({s["s"]: s for s, _, _ in held})
    # 탭 이름은 짧게 = 미국 · 한국 · 자산 · 거래 · 수익 (12-15 사용자: `기록` → `거래`, 수익률 따로). 뉴스 · 일정은 따로 `뉴스` 페이지로 (12-16 사용자)
    tabs = ([("미국", hold_view(us, "us") + foot)] if us else []) \
        + ([("한국", hold_view(kr, "kr") + foot)] if kr else []) \
        + [("자산", hold_flow(held)), ("거래", trade), ("수익", profit)]
    return dk.cards(MS.grand_card(held)) + subtabs("hold", tabs, top=12, content=True) + hold_holders(held) + sheet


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
def hold_view(rows, m, pen=True):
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
    return (f'<div data-hc-box="{m}"{"" if pen else " data-nopen"} data-info="{data}">{note}<div data-hc-sw></div><div data-hc-grid style="position:relative;"></div>'
            f'<div data-hc-list>{MS.stock_rows(rows, m, trend=True).replace('style="margin:0 0 8px;"', 'style="margin:0;"', 1)}</div></div>')   # 아래 안내 줄 위 여백 = 차트 칸과 같게 (12-16 사용자)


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
    나라 = 종목 모아보기와 같이 고른 홈(as-home-mkt), 목업은 미국."""
    body, tail = WG.watch_parts("us", "watch" if has else "empty")
    WG_TAIL[:] = [tail]
    return body


# ─────────────── 내가 쓴 글 탭 ───────────────
def login_block(title, sub):
    return (f'<div style="text-align:center;padding:32px 6px 8px;"><div style="font-size:17px;line-height:26px;color:#111;">{esc(title)}</div>'
            f'<div style="font-size:15px;line-height:24px;color:{GRAY};margin:4px 0 0;">{esc(sub)}</div></div>'
            f'<a data-mock="1" style="{MS.WHITE_BTN}width:100%;margin:12px 0 0;gap:8px;">{MS.G_LOGO}<span>Google 계정으로 로그인</span></a>')


def posts_tab(signed):
    """댓글 프로필 화면의 `내가 쓴 글 | 댓글` 탭과 목록 그대로 — 프로필 머리(그림 · 별명)는 MY 제목 줄이 맡아 뺀다."""
    if not signed:
        return login_block("로그인하면 내가 쓴 글과 댓글이 여기 모입니다", "댓글에 쓰는 구글 계정과 같습니다")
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
        return (f'<a data-mock="1" style="display:flex;align-items:center;gap:10px;margin:24px 0 0;color:inherit;text-decoration:none;cursor:pointer;">'
                f'<img src="{FC}grade/down_thumb.webp" alt="하락이" width="56" height="56" style="flex:none;display:block;width:56px;height:56px;">'
                f'<span style="position:relative;flex:1;min-width:0;padding:10px 14px;border-radius:12px;background:#F1F5F9;color:#111;font-size:16px;line-height:24px;">'
                f'<span style="position:absolute;left:-6px;top:50%;margin-top:-6px;width:12px;height:12px;background:#F1F5F9;transform:rotate(45deg);"></span>'
                f'<span style="position:relative;display:block;">아직 올린 시나리오가 없습니다.</span>'
                f'<span style="position:relative;display:block;font-weight:700;">가볍게 한 편 써 보세요. 처음엔 안 맞는 게 당연합니다.</span></span></a>')
    return subtabs("fc", [("기록", fc_body("mock_myfc_mine.html")), ("성적표", fc_body("mock_myfc_report.html"))], top=16)


def fc_body(name):
    """전망 시나리오 화면 본문 — 위 `기록 | 성적표` 밑줄 탭은 MY 하위 탭이 맡아 뺀다."""
    p = open(os.path.join(EXP, "my-forecast", "output", name), encoding="utf-8").read()
    op = '<div class="post-body entry-content">'
    a = p.index(op) + len(op)
    body = p[a:p.index('</div><div class="post-share-buttons', a)]
    body = re.sub(r'<span data-title-back="[^"]*"[^>]*></span>', "", body)
    body = re.sub(r'<div class="mf-me">.*?</div>', "", body, count=1, flags=re.S)
    body, n = re.subn(r'<div class="rt-tabs" role="tablist"[^>]*>.*?</div>', "", body, count=1, flags=re.S)
    assert n == 1, f"{name} 기록 | 성적표 탭을 못 찾음"
    body = re.sub(r'((?:src|href|data-href)=")(grade/|mock_myfc_)', lambda m: m.group(1) + FC + m.group(2), body)
    body = body.replace("url(grade/", f"url({FC}grade/")
    return body


# ─────────────── 설정 창 (톱니바퀴) ───────────────
def settings_pop(signed):
    def row(name, right="", attr='data-mock="1"'):
        return (f'<a {attr} style="display:flex;justify-content:space-between;align-items:center;gap:12px;padding:14px 0;border-top:1px solid #F1F5F9;'
                f'color:#111;text-decoration:none;cursor:pointer;font-size:16px;line-height:24px;"><span>{name}</span>'
                f'<span style="display:flex;align-items:center;gap:4px;font-size:{dk.TINY};color:{GRAY};">{right}{CHEV}</span></a>')
    rows = ""
    if signed:
        rows += row("프로필 편집", "별명 · 그림 · 소개", f'href="{CM}mock_comments_profile.html"')
    rows += row("홈 첫 화면", '<span data-my-home="1">미국</span>', 'data-my-toggle="1"')
    rows += row("다른 기기로 옮기기", f"보관 {MS.KEEP_DAYS}일", f'href="{SEND_PAGE}"')
    rows += row("로그아웃") if signed else row("로그인", "댓글 · 전망 시나리오 · 옮기기")
    rows += row(f'<span style="color:{GRAY};">이 브라우저에서 모두 지우기</span>')
    rows = rows.replace("border-top:1px solid #F1F5F9;", "", 1)
    return ('<div class="rt-pop as-acct" data-my-set hidden><div class="rt-pop-box" role="dialog" aria-modal="true" aria-labelledby="my-set-t">'
            '<div class="rt-pop-head"><div class="rt-pop-title" id="my-set-t">설정</div>'
            '<button type="button" class="as-acct-x" data-my-set-x aria-label="닫기"><svg viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M3 3l8 8M11 3l-8 8"/></svg></button></div>'
            f'<div class="rt-pop-body">{rows}</div></div></div>')


def title_js(signed, edit=False, title=None, back=None, sub=""):
    """제목 줄: 뒤로 가기(테마 그대로) 뒤 `MY` 자리에 캐릭터 그림 + 별명 · 오른쪽 톱니바퀴(전체 메뉴 앞). 테마가 제목 줄을 만든 뒤(load) 고친다."""
    who = (f'<img src="{CM}avatars/{ME_AVA}.webp" alt="" width="32" height="32" style="flex:none;width:32px;height:32px;border-radius:50%;object-fit:cover;background:#F1F5F9;">'
           f'<span>{esc(ME)}</span>') if signed else (
           f'<span style="flex:none;display:flex;align-items:center;justify-content:center;width:32px;height:32px;border-radius:50%;background:#F1F5F9;color:#6B7280;">'
           f'<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICON_MY}</svg></span>'
           f'<span data-mock="1">로그인</span>')
    if edit:   # `보유 종목 편집` · `모의투자` 화면 = 제목 글자만(내 그림 · 별명 · 톱니바퀴 없음)
        # sub = 제목 뒤 작은 라벨(HTML) — 전망 시나리오 기록의 내 등급 알약 (12-17 사용자)
        who = f"<span>{esc(title or '보유 종목 편집')}</span>" + (sub or "")
    gear = f'<button type="button" class="pr-back" data-my-gear aria-label="설정" style="margin-right:6px;">{GEAR}</button>'
    return ("<script>window.addEventListener('load',function(){setTimeout(function(){"
            "var h=document.querySelector('.pr-sticky');if(!h)return;"
            "var l=h.querySelector('.post-title-label')||h.querySelector('.post-title');if(l){l.innerHTML=" + json.dumps(who) + ";l.style.display='inline-flex';l.style.alignItems='center';l.style.gap='10px';}"
            + ("" if edit else "var meta=h.querySelector('.post-title-meta')||h.querySelector('.post-title'),tg=h.querySelector('.nav-toggle');"
            "var g=document.createElement('span');g.innerHTML=" + json.dumps(gear) + ";g=g.firstChild;"
            "if(tg&&tg.parentNode)tg.parentNode.insertBefore(g,tg);else meta.appendChild(g);"
            "var pop=document.querySelector('[data-my-set]');document.body.appendChild(pop);"
            "g.addEventListener('click',function(){pop.hidden=false;document.body.classList.add('menu-open');});"
            "function x(){pop.hidden=true;document.body.classList.remove('menu-open');}"
            "pop.querySelector('[data-my-set-x]').addEventListener('click',x);pop.addEventListener('click',function(e){if(e.target===pop)x();});")
            + ("var bk=h.querySelector('.pr-back');if(bk)bk.addEventListener('click',function(e){e.preventDefault();e.stopImmediatePropagation();location.href=" + json.dumps(back) + ";},true);" if back else "")
            + ("" if edit or not signed else "document.addEventListener('click',function(e){var t=e.target.closest('.rt-tab');if(t&&t.textContent.trim()==='모의투자'){e.preventDefault();e.stopImmediatePropagation();location.href=" + json.dumps(INVEST_PAGE) + ";}},true);")   # MY `모의투자` 탭 = 새 페이지로
            + "},50);});"
            "document.querySelectorAll('[data-my-toggle]').forEach(function(a){a.addEventListener('click',function(){var s=a.querySelector('[data-my-home]');s.textContent=s.textContent==='미국'?'한국':'미국';});});"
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
INVEST_RANK = "mock_my-page-invest-rank.html"     # 참가자 100명이 넘어 순위가 열린 뒤(순위 탭으로 열림)
STK = "../../comments/output/stickers/c_{}.webp"   # 캐릭터 컷 = 댓글 스티커 사본(자산 대장)


def foot_tip(text, tip):
    """그래프 · 목록 아래 한 줄 + ? 툴팁 — 설명은 툴팁으로 (12-15 사용자)."""
    return (f'<div style="display:flex;align-items:center;gap:4px;position:relative;padding:6px {dk.ALIGN_PX}px 4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">'
            f'{esc(text)}{dk.tip(tip)}</div>')


def invest_start():
    """모의투자 시작 전 (12-15 사용자: 휴지통의 옛 시작 화면을 지금 MY 모의투자 페이지 꼴로, 사용자 관점).
    읽는 순서 = 무엇을 얻나(캐릭터 + 한 문장) → 바로 시작 버튼 → 어떻게 하나(3단계) → 실전과 같은 규칙(짧게, 자세한 숫자는 ? 툴팁) → 아래 시작 버튼 한 번 더.
    옛 화면의 `모의투자 켜기` 스위치는 뺌 — 시작하면 켜진다(끄기는 설정 탭)."""
    btn = lambda m: (f'<a data-mock="1" role="button" style="{dk.BTN_GO}display:flex;align-items:center;justify-content:center;width:100%;margin:{m};'   # noqa: E731
                     f'font-size:17px;line-height:24px;padding:13px 12px;background:#111;color:#fff;">10억 원 받고 시작하기</a>')
    hero = (f'<div style="text-align:center;padding:12px 6px 4px;">'
            f'<img src="{STK.format("up_buy")}" alt="" width="96" height="96" style="display:block;margin:0 auto 8px;">'
            f'<div style="font-size:22px;line-height:31px;font-weight:800;color:#111;">가상의 10억 원으로<br>실전처럼 투자해 보세요</div>'
            f'<div style="font-size:16px;line-height:25px;color:#333;margin:8px 0 0;">내 판단이 맞았는지, 시장보다 잘했는지<br>날마다 기록으로 남습니다.</div></div>')
    steps = [("종목 페이지에서 사고팔기", "종목 페이지 아래 모의투자 줄에서 수량을 넣어 주문합니다."),
             ("장이 끝나면 체결", "주문한 뒤 처음 오는 장 마감 종가로 체결됩니다."),
             ("MY 에서 성적 보기", "자산 · 수익 · 거래가 매일 쌓이고, 시장과 나란히 비교됩니다.")]
    num = lambda i: (f'<span style="flex:none;display:inline-flex;align-items:center;justify-content:center;width:26px;height:26px;border-radius:13px;'   # noqa: E731
                     f'background:#111;color:#fff;font-size:14px;font-weight:700;">{i}</span>')
    step_rows = "".join(f'<span style="{dk.MULTI_ROW}{"" if i == 0 else dk.MULTI_SEP}justify-content:flex-start;gap:12px;align-items:flex-start;">{num(i + 1)}'
                        f'<span style="min-width:0;"><span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;">{esc(t)}</span>'
                        f'<span style="display:block;font-size:15px;line-height:22px;color:#333;white-space:normal;">{esc(d)}</span></span></span>'
                        for i, (t, d) in enumerate(steps))
    rules = [("비용 · 세금", "실전처럼 뗍니다", "· 매매 수수료 : 키움증권 앱 기본, 한국 0.015% · 미국 0.25%\n· 환전 비용 : 1%\n· 증권거래세 : 한국 주식 팔 때 0.20%\n· 배당 세금 · 미국 주식 양도세(250만 원 공제 뒤 22%)"),
             ("달러", "미국 주식은 달러로", "미국 주식은 달러로 사고, 판 금액은 달러로 남습니다. 환율이 수익과 세금에 들어갑니다."),
             ("다시 시작", "1년에 2번", "충전은 없습니다. 1년에 2번 10억 원으로 다시 시작할 수 있고, 지난 회차 기록은 남습니다."),
             ("순위", "수익 공개한 사람만", "설정에서 내 수익 공개를 켠 회원만 순위에 오릅니다(별명과 성적만 보임). 공개한 참가자가 100명이 되면 열립니다. 공개하지 않으면 모든 기록이 이 브라우저에만 남습니다.")]
    rule_rows = "".join(f'<span style="{dk.MULTI_ROW}{"" if i == 0 else dk.MULTI_SEP}position:relative;">'
                        f'<span style="display:flex;align-items:center;gap:4px;font-size:16px;line-height:24px;font-weight:700;color:#111;">{esc(n)}{dk.tip(t)}</span>'
                        f'<span style="font-size:16px;line-height:24px;color:#333;white-space:nowrap;">{esc(v)}</span></span>'
                        for i, (n, v, t) in enumerate(rules))
    card = lambda h: f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{h}</span></div>'   # noqa: E731
    return (hero + btn("16px 0 6px")
            + f'<p style="{MS.SMALL}text-align:center;padding-left:0;margin:0 0 8px;">댓글과 같은 구글 계정 · 별명을 씁니다</p>'
            + dk.sub_label("어떻게 하나요?") + card(step_rows)
            + dk.sub_label("실전과 같은 규칙") + card(rule_rows)
            + foot_tip("가상의 금액입니다", MI.DISCLAIM) + btn("16px 0 0"))


def rank_open():
    """순위가 열린 뒤 (12-15 사용자: 휴지통의 옛 순위 화면을 지금 꼴로, 사용자 관점).
    기간 = `1개월 · 3개월 · 올해` 스위치(종목 탭 `가격 | 차트`와 같은 꼴) → 내 순위 카드(몇 위 · 상위 몇 % · 내 수익률 vs 시장) → 전체 순위(5줄 + 펼침),
    시장(코스피 · S&P 500) 줄이 순위 사이에 끼어 시장보다 잘했는지 바로 보임. 설명은 아래 한 줄 ? 툴팁."""
    import random
    me_by = {"1개월": (1688, -1.1), "3개월": (1204, -2.4), "올해": (941, -2.4)}   # 내 순위 · 내 %
    total = 3812
    panes = []
    for pi, per in enumerate(("1개월", "3개월", "올해")):
        rnd = random.Random(7 + pi)
        k = {"1개월": 0.35, "3개월": 1.0, "올해": 1.6}[per]
        people = []
        for i, n in enumerate(MI.NICKS):
            r = round((rnd.uniform(-18, 26) if i else 41.3) * k, 1)
            dd = round(rnd.uniform(4, 30) if i else 38.2, 1)
            top = rnd.choice([18, 22, 27, 31, 35, 42, 55]) if i else 94
            people.append((n, 2 if i in (5, 11) else 1, r, dd, top))
        mk = {"1개월": (-1.9, 1.2), "3개월": (-8.9, -4.7), "올해": (-12.4, 6.1)}[per]
        people += [("코스피", 0, mk[0], 0, 0), ("S&P 500", 0, mk[1], 0, 0)]
        people.sort(key=lambda x: -x[2])
        rows, rank = [], 0
        for i, (n, rd, r, dd, top) in enumerate(people):
            sep = "" if i == 0 else dk.MULTI_SEP
            if rd == 0:   # 시장 줄 = 회색 바탕 · 순위 번호 없음
                rows.append(f'<span style="{dk.MULTI_ROW}{sep}background:#F8FAFC;"><span style="display:flex;align-items:center;gap:10px;min-width:0;">'
                            f'<span style="flex:none;width:28px;"></span><span style="font-size:15px;line-height:22px;font-weight:700;color:{dk.NOTE};">시장 · {esc(n)}</span></span>'
                            f'<span style="font-size:15px;line-height:22px;">{MS.updown(r, f"{abs(r):.1f}%", 15)}</span></span>')
                continue
            rank += 1
            warn = f"color:{dk.UP};font-weight:700;" if top >= 80 else ""
            rows.append(f'<span style="{dk.MULTI_ROW}{sep}"><span style="display:flex;align-items:flex-start;gap:10px;min-width:0;">'
                        f'<span style="flex:none;width:28px;font-size:17px;line-height:24px;font-weight:800;color:#111;text-align:center;">{rank}</span>'
                        f'<span style="min-width:0;"><span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;">{esc(n)}{" <span style=" + chr(34) + f"font-size:{dk.TINY};font-weight:400;color:{dk.NOTE};" + chr(34) + ">2회차</span>" if rd == 2 else ""}</span>'
                        f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};white-space:normal;">최대 손실 {dd:.1f}% · <span style="{warn}">한 종목 {top}%</span></span></span></span>'
                        f'<span style="font-size:16px;line-height:24px;font-weight:700;">{MS.updown(r, f"{abs(r):.1f}%", 16)}</span></span>')
        shown_n = sum(1 for r in rows[:6] if "background:#F8FAFC" not in r)   # 보이는 참가자 수(시장 줄 빼고)
        lst = dk.fold_card("".join(rows[:6]), "".join(rows[6:]), f"{total - shown_n:,}명 더 보기")
        pos, mine = me_by[per]
        upper = round(pos / total * 100)
        me = (f'<div data-cards="1" style="margin:0 0 8px;"><div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:16px 14px;">'
              f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;"><span style="font-size:17px;line-height:24px;font-weight:700;color:#111;">내 순위</span>'
              f'<span style="font-size:24px;line-height:32px;font-weight:800;color:#111;white-space:nowrap;">{pos:,}위<span style="font-size:15px;font-weight:400;color:{dk.NOTE};"> / {total:,}명</span></span></div>'
              f'<div style="text-align:right;font-size:14px;line-height:20px;color:{dk.NOTE};margin:0 0 8px;">상위 {upper}%</div>'
              f'<span aria-hidden="true" style="display:block;height:1px;background:#E2E8F0;margin:0 0 8px;"></span>'
              f'<div style="display:flex;justify-content:space-between;font-size:15px;line-height:24px;color:#333;"><span>내 수익률</span><b>{MS.updown(mine, f"{abs(mine):.1f}%", 15)}</b></div>'
              '</div></div>')
        tip = ("· 순위 = 고른 기간의 수익률 순서, 매일 장 마감 뒤 다시 매깁니다.\n· 최대 손실 = 그 기간 가장 높았던 날에서 가장 크게 떨어진 폭입니다.\n"
               "· 한 종목 = 가장 큰 종목이 자산에서 차지하는 비중, 80% 이상은 빨간 글씨입니다.\n· 회차가 바뀐 지 30일이 안 된 참가자는 빠집니다.\n· " + MI.DISCLAIM)
        panes.append((per, me + dk.sub_label("전체 순위는?") + lst + foot_tip("매일 장 마감 뒤 갱신", tip)))
    return dk.section("순위", subtabs("rk", panes, switch=True), tab="순위", one_line=True)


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


def invest_page(rank=False):
    """모의투자 페이지 (12-15 사용자: 하위 탭이 많아 MY 안 탭에서 따로 한 페이지로, 탭 단계를 하나씩 올림).
      1단 탭(테마 빨간 막대) = 자산 · 거래 · 수익 · 뉴스 · 알림 · 세금 · 순위 · 설정 (12-16 사용자 순서)
      자산 = 총자산 카드 → 콘텐츠 탭 `미국 · 한국 · 자산 · 현금`(12-16 사용자 순서) → 종목 탭 `가격 | 차트`(연필 없음 — 주문으로만 바뀜)
      거래 = 알약 줄 `매수 · 매도 · 미체결` · 뉴스 = 알약 줄 `뉴스 · 일정`(모의투자로 가진 종목만, 12-16 사용자: 자산에서 1단 탭으로)
      세금 · 알림 · 순위 · 설정 = 모의투자 목업 부품 그대로."""
    st, held = MI.load()
    h3 = [(s, q, a) for s, q, a, *_ in held]
    us3 = [h for h in h3 if h[0]["m"] == "us"]
    kr3 = [h for h in h3 if h[0]["m"] == "kr"]
    foot = (f'<div style="display:flex;align-items:center;gap:4px;padding:6px {dk.ALIGN_PX}px 4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">'
            f'종가 기준 · 1달러 {MI.FX:,.0f}원 · 추세 200일 평균선{dk.tip("· 상승추세 : 종가가 200일 평균선보다 위에 있습니다.\n· 하락추세 : 종가가 200일 평균선보다 아래에 있습니다.\n· " + MI.DISCLAIM)}</div>')   # 추세 문구 · 툴팁을 이 줄에 합침 (12-16 사용자)
    news, sched = hold_newstab(h3, ns="mi-"), hold_schedule(h3)
    sub = ([("미국", hold_view(us3, "us", pen=False) + foot)] if us3 else []) \
        + ([("한국", hold_view(kr3, "kr", pen=False) + foot)] if kr3 else []) \
        + [("자산", mi_flow(h3, round((MI.totals(held)[1] - MI.START) / MI.START * 100, 1))), ("현금", MI.cash_card())]
    asset = dk.cards(MI.wallet_head(held)) + subtabs("mia", sub, top=12, content=True) + hold_holders(h3)
    swcard, reset = MI.settings_parts()
    rec_log, rec_pl = mi_record(st)
    cancel_js = ("<script>document.addEventListener('click',function(e){var b=e.target.closest('[data-mi-cancel]');if(!b)return;"   # 미체결 `취소` → 줄 지움 + 캐릭터 알림창 (12-16 사용자)
                 "var r=b.closest('[data-mi-pend]'),w=b.getAttribute('data-mi-cancel').split(' '),side=w.pop();if(r)r.remove();"
                 "var t=document.createElement('div');t.className='cv-toast is-in ta-c';t.innerHTML='<span class=\"tc\"><img src=\"" + STK.format("up_buy") + "\" alt=\"\" data-k=\"up_buy\" width=\"80\" height=\"80\" style=\"width:80px;height:80px;\"></span><span class=\"tt\"></span>';"
                 "t.classList.add('is-multi');t.querySelector('.tt').textContent=w.join(' ')+' '+side+' 주문을';t.querySelector('.tt').appendChild(document.createElement('br'));t.querySelector('.tt').appendChild(document.createTextNode('취소했습니다.'));document.body.appendChild(t);"
                 "setTimeout(function(){t.classList.add('is-out');setTimeout(function(){t.remove();},250);},1800);});</script>")
    fx = MI.BAR_CSS + MI.fx_sheet().replace("data-fx-sheet", f'data-fx-sheet data-stk="{STK.format("up_buy")}"', 1) + MI.FX_JS   # 현금 탭 `달러 → 원화 바꾸기` 창 (12-17 사용자)
    return ('<span data-lead="1" hidden></span><span data-mi-page="1" hidden></span>' + fill_pop() + cancel_js + fx
            + dk.section("자산", asset, tab="자산", one_line=True)
            + dk.section("거래", rec_log, tab="거래", one_line=True)
            + dk.section("수익", rec_pl, tab="수익", one_line=True)
            + dk.section("뉴스", subtabs("min", [("뉴스", news or MS.empty_card("모의투자 종목을 다룬 뉴스가 없습니다", "최근 7일 기준입니다")),
                                                ("일정", sched or MS.empty_card("다가오는 실적 발표가 없습니다", ""))], top=4), tab="뉴스", one_line=True)
            + dk.section("알림", MI.alerts_body().replace('href="mock_invest-wallet.html"', 'data-mock="1" href="#"'), tab="알림", one_line=True)
            + MI.tax_tab()
            + (rank_open() if rank else MI.rank_locked())
            + dk.section("설정", swcard + reset, tab="설정", one_line=True))


def page(held, by_name, signed, has_watch, mode="view"):
    if mode == "edit":   # `보유 종목 편집` = 따로 한 화면 — MY 탭(보유 · 관심 · 글 · 전망) 없이
        WG_TAIL[:] = []
        return hold_edit(held)
    # 빈 머리 표시 — 테마 탭 장치는 `첫 data-cards/data-lead 부터 첫 h2 전까지`를 첫 탭 머리로 옮긴다(종목 모아보기와 같은 까닭).
    # 없으면 보유 종목이 빈 화면일 때 관심 탭의 숨은 목록 칸이 첫 data-cards 로 잡혀 관심 탭 내용이 보유 종목 탭으로 끌려갔다
    return (mc.CSS + '<span data-lead="1" hidden></span>'
            + dk.section("보유 종목", hold_tab(held), tab="보유 종목", one_line=True)
            + dk.section("관심 종목", watch_tab(has_watch), tab="관심 종목", one_line=True)
            + dk.section("내가 쓴 글", posts_tab(signed), tab="내가 쓴 글", one_line=True))   # 내 전망 · 모의투자 · 뉴스 = 따로 페이지, 하단 MY 메뉴로 (12-16 사용자)


def news_page(held):
    """`뉴스` 페이지 (12-16 사용자: MY 보유 종목 콘텐츠 탭의 뉴스를 따로 한 페이지로, 일정 탭도 여기로).
    1단 탭 = 뉴스 · 일정. 뉴스 = 보유 종목 뉴스(방향 막대 → 종목 고르기 → 기사 목록), 일정 = 다음 실적 발표 · D-10 라벨."""
    news, sched = hold_newstab(held), hold_schedule(held)
    return ('<span data-lead="1" hidden></span>'
            + dk.section("뉴스", news or MS.empty_card("보유 종목을 다룬 뉴스가 없습니다", "최근 7일 기준입니다"), tab="뉴스", one_line=True)   # 12-17 사용자: 제목 줄 = `내 보유 종목 뉴스` · 탭은 `뉴스`
            + dk.section("일정", sched or MS.empty_card("다가오는 실적 발표가 없습니다", ""), tab="일정", one_line=True))


def fc_page(signed):
    """`내 전망` 페이지 (12-16 사용자: MY 탭에서 따로 한 페이지로). 1단 탭 = 기록 · 성적표 — 모의투자처럼 탭 단계를 하나 올림.
    로그인 안 함 = 하락이 권유 말풍선 한 화면."""
    if not signed:
        return '<span data-lead="1" hidden></span>' + fc_tab(False)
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
        pg = pg.replace("</body>", "".join(WG_TAIL) + MS.MOCK_JS + PICKER[0] + ADD_JS + FLOW_JS + REC_JS + HOLD_CSS + HOLD_JS + ("" if edit else settings_pop(signed)) + title_js(signed, edit, title, back, sub) + tabbar(here, signed)
                             + ("" if edit and not title else MI.RESET_POP.replace("__B1__", MS.WHITE_BTN).replace("__B2__", MS.WHITE_BTN + f"color:{dk.UP};") + MI.POP_JS) + "</body>", 1)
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
HOLD_CSS = ("<style>[data-hc-note][hidden]{display:none !important;}.hc-hold{position:absolute;left:-9999px;top:0;width:360px;height:0;overflow:hidden;}"
            "[data-hc-grid][hidden],[data-hc-list][hidden]{display:none !important;}"
            ".wg-big [data-hc]>div:not(:has(>canvas)){display:none !important;}"
            ".wg-big [data-hc] canvas~:nth-child(2),.wg-big [data-hc] canvas~:nth-child(3),.wg-big [data-hc] canvas~:nth-child(5){display:none !important;}"
            ".wg-big [data-hc]{min-height:0 !important;}</style>")
TREND_TIP = tip_front("· 상승추세 : 종가가 200일 평균선보다 위에 있습니다.\n· 하락추세 : 종가가 200일 평균선보다 아래에 있습니다.\n· 기준 : 블로그 종목 페이지와 같은 종가로 매일 다시 판정합니다.")
HOLD_JS = r"""<script>(function(){if(!document.querySelector('[data-hc-box]'))return;
var UP='__UP__',DN='__DN__',VIEW='price',COLS=2,UNIT='D',PAN={},DRAG=null,PEN='__PEN__';   /* 가격이 먼저 · 기본 (12-14 밤 사용자) */
var FSI='<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#111" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 2h4v4M14 2l-4 4M6 2H2v4M2 2l4 4M10 14h4v-4M14 14l-4-4M6 14H2v-4M2 14l4-4"/></svg>',
 ICO4='<svg viewBox="0 0 16 16" width="16" height="16" role="img" aria-label="네 칸씩 보기"><path d="M2.5 2.5h4.5v4.5h-4.5zM9 2.5h4.5v4.5H9zM2.5 9h4.5v4.5h-4.5zM9 9h4.5v4.5H9z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>',
 ICO2='<svg viewBox="0 0 16 16" width="16" height="16" role="img" aria-label="두 칸씩 보기"><path d="M2.5 2.5h11v4.5h-11zM2.5 9h11v4.5h-11z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>';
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
 B.querySelector('[data-hc-sw]').innerHTML='<div class="wg-sw">'+sw2('data-hv',[['price','가격'],['chart','차트']],VIEW,'종목 표시')+(VIEW==='chart'?'<span class="wg-swr">'+sw2('data-hcols',[[2,ICO4],[1,ICO2]],COLS,'한 화면에 보이는 수')+sw2('data-hunit',[['D','일봉'],['W','주봉']],UNIT,'차트 봉')+'</span>':(B.hasAttribute('data-nopen')?'<span data-hc-slot></span>':PEN))+'</div>';
 var sl=B.querySelector('[data-hc-slot]');if(sl&&nt){sl.appendChild(nt);nt.hidden=false;}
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
    .replace("'", "\\'"))


def main():
    os.makedirs(OUT, exist_ok=True)
    st = MS.load()
    PICKER[0] = MS.picker_js(st)
    by_name = {s["n"]: s for s in st.values()}
    held = [(st[k], q, a) for k, (q, a) in MS.HOLD.items() if k in st]
    write(page(held, by_name, True, True) + fill_pop(), "mock_my-page.html", True, doc="MY 페이지")        # 적어 둔 뒤 · 로그인함 · 정산 뒤 처음 열면 체결 팝업
    write(page(held, by_name, True, True, "edit"), EDIT_PAGE, True, edit=True, doc="보유 종목 편집")   # `종목 편집` 누른 뒤 = `보유 종목 편집` 화면
    write(page([], by_name, False, False), "mock_my-page-empty.html", False, doc="MY 페이지 · 처음 온 사람")
    _, tail = WG.watch_parts("us", "watch")   # 모의투자 페이지 = 관심 탭 없음 — `가격 | 차트` 스위치 · 차트 전체 화면에 쓰는 CSS · 차트 스크립트만
    WG_TAIL[:] = ["".join(re.findall(r"<style>.*?</style>|<script src=[^>]*></script>", WG.M.PAGE_CSS + tail, flags=re.S))]   # 알약 줄(sl-joined) 꼴 = 관심 탭 본문 CSS
    write(invest_page(), INVEST_PAGE, True, edit=True, title="모의투자", back="mock_my-page.html", here="invest", doc="모의투자")
    write(invest_start(), INVEST_START, True, edit=True, title="모의투자", back="mock_my-page.html", here="invest", doc="모의투자 시작 전")   # 로그인 · 시작 전 = 탭 없는 한 화면
    write("<script>if(!location.hash)history.replaceState(null,'',location.pathname+location.search+'#tab-'+encodeURIComponent('순위'));</script>"
          + invest_page(rank=True), INVEST_RANK, True, edit=True, title="모의투자", back="mock_my-page.html", here="invest", doc="모의투자 순위 열린 뒤")
    write(news_page(held), NEWS_MY, True, edit=True, title="내 보유 종목 뉴스", back="mock_my-page.html", here="news", doc="내 보유 종목 뉴스")
    write(fc_page(True), FC_PAGE, True, edit=True, title="내 전망 시나리오 기록", sub=FC_GRADE, back="mock_my-page.html", here="myfc", doc="내 전망 시나리오 기록")
    write(fc_page(False), FC_PAGE_EMPTY, False, edit=True, title="내 전망 시나리오 기록", back="mock_my-page-empty.html", here="myfc", doc="내 전망 시나리오 기록 · 로그인 안 함")   # 순위 열린 뒤 = 순위 탭으로 열림   # 처음 온 사람 · 로그인 안 함 · 보유 종목 없음


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
