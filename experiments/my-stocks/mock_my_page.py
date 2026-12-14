"""`MY` 페이지 목업 — 하단 고정 메뉴 다섯째 칸(인물 발언 자리) `MY`.

    python experiments/my-stocks/mock_my_page.py   → output/mock_my-page.html · -edit · -empty (목업 서버 `my-stocks` 묶음)
    python experiments/my-stocks/mock_my_stocks.py → output/mock_my-page-send.html · -receive (설정 → 다른 기기로 옮기기)

화면 (비공개 기획 `doc/기획/MY-페이지-기획.md` 3절):
  제목 줄  = 뒤로 가기 · `MY` 글자 대신 내 캐릭터 그림 + 별명(로그인 안 함 = 사람 그림 + `로그인`) · 오른쪽 톱니바퀴(설정) · 전체 메뉴
  탭 넷    = 보유 종목 · 관심 종목 · 내가 쓴 글 · 내 전망
    보유 종목   = 총액 카드 · 하위 탭(미국 종목 · 한국 종목 · 일정 · 뉴스) · 목록 끝 `종목 추가`(아래 입력 칸 열기) · `종목 편집`
                  비었으면 빈 카드 · 받아 오기 · 무엇을 하나요? · 입력 칸 열림 (옛 단독 보유 종목 화면을 이 탭으로 옮김, 12-14 밤)
    관심 종목   = 종목 모아보기 `관심` 탭 그대로(그룹 알약 · 차트 | 가격 · 종목 편집 / 비었으면 같은 빈 화면 문구)
    내가 쓴 글  = 댓글 프로필 화면의 `내가 쓴 글 | 댓글` 그대로(comments/mock_comments.profile_page) / 로그인 안 함 = 로그인 안내
    내 전망     = 전망 시나리오 `내 기록` 화면 본문 그대로(my-forecast/output/mock_myfc_mine.html) / 로그인 안 함 = 하락이 권유 말풍선
  설정(톱니바퀴) = 창 하나 — 프로필 편집 · 홈 첫 화면 · 다른 기기로 옮기기 · 로그아웃(또는 로그인) · 이 브라우저에서 모두 지우기
회원 예시 = 댓글 · 전망 목업과 같은 `주린이탈출`(오리 캐릭터 a12). 저장은 이 브라우저(보유 · 관심 종목 · 설정), 글 · 전망은 서버. 인터넷 · AI 0.
"""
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

OUT = os.path.join(HERE, "output")
EDIT_PAGE = "mock_my-page-edit.html"   # 보유 종목 편집(연필 · 휴지통) — MY 기준 화면 안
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


def subtabs(key, items, top=0):
    """탭 안 하위 탭 — 관심 종목 탭의 그룹 알약 줄(종목 모아보기 `.seg-row.sl-joined`)과 같은 꼴로 네 탭을 통일.
    items = [(이름, 본문)], 첫 칸이 열린 채. 누르면 title_js 의 [data-sub] 장치가 칸을 바꾼다."""
    row = (f'<div class="seg-row sl-joined" role="tablist" style="margin:{top}px 0 12px;">'
           + "".join(f'<button class="seg" type="button" role="tab" data-sub="{key}:{i}" aria-selected="{"true" if i == 0 else "false"}">{esc(n)}</button>'
                     for i, (n, _) in enumerate(items)) + '</div>')
    return row + "".join(f'<div data-subp="{key}:{i}"{"" if i == 0 else " hidden"}>{b}</div>' for i, (_, b) in enumerate(items))


def tabbar():
    """테마 하단 고정 메뉴 — 다섯째 칸 `인물 발언` → `MY`(지금 칸)."""
    t = open(os.path.join(EXP, "..", "index.html"), encoding="utf-8").read()
    i = t.index("<nav aria-label='주요 페이지' class='as-tabbar'>")
    nav = t[i:t.index("</nav>", i) + 6]
    for k, h in (("home", "../../home-split/output/mock_menu_home_us.html"), ("report", "../../kr-market-report/output/kr_report_mock.html"),
                 ("stock", WATCH_PAGE), ("forecast", "../../issue_store/output/mock_forecast-list-eh.html")):
        nav = re.sub(rf"(<a data-tab='{k}' href=')[^']*'", rf"\g<1>{h}'", nav)
    my = ("<a data-tab='my' href='mock_my-page.html' class='on' aria-current='page'><svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' "
          f"stroke-linecap='round' stroke-linejoin='round' aria-hidden='true' stroke-width='2.2'>{ICON_MY}</svg><span>MY</span></a>")
    return re.sub(r"<a data-tab='people'.*?</a>", my, nav, flags=re.S)


def header(signed):
    """헤더 + 전체 메뉴(서랍). 폰에서는 테마 JS 가 메뉴 버튼을 제목 줄 오른쪽으로 옮기고 제목 줄은 맨 위에 붙는다. 서랍 맨 위 프로필 줄 = MY."""
    h = MM.parts("us", {"us": "../../home-split/output/mock_menu_home_us.html", "kr": "../../home-split/output/mock_menu_home_kr.html"})[4]
    h = re.sub(r'<span class="mk-new">[^<]*</span>', "", h)
    pic = (f'<span class="menu-me-pic"><img src="{CM}avatars/{ME_AVA}.webp" alt="" width="32" height="32" style="width:100%;height:100%;object-fit:cover;"></span><span class="menu-me-n">{esc(ME)}</span>' if signed else
           f'<span class="menu-me-pic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICON_MY}</svg></span><span class="menu-me-n">MY</span>')
    me = f'<div class="menu-me"><a class="menu-me-btn" href="mock_my-page.html" aria-label="MY" style="text-decoration:none;">{pic}</a></div>'
    h = re.sub(r'<div class="menu-me">.*?</div>', lambda m: me, h, count=1, flags=re.S)
    return f"<style>{MM.CSS}</style>" + h


def krw(s, v):
    return v * MS.FX if s["m"] == "us" else v


# ─────────────── 보유 종목 탭 ───────────────
def hold_news(held):
    """보유 종목 페이지의 소식 탭 → {이름: 본문}. 질문 제목은 보유 종목 페이지 탭처럼 뺀다."""
    parts = re.split(r'<h2 data-tab="([^"]*)"[^>]*>.*?</h2>', MS.news_block(held))
    assert not parts[0].strip(), "보유 종목 소식 칸 꼴이 바뀜"
    return {parts[i]: parts[i + 1] for i in range(1, len(parts), 2)}


LINK_ADD = "display:inline-flex;align-items:center;gap:8px;padding:8px 0;font-size:16px;line-height:24px;font-weight:700;color:#111;text-decoration:none;cursor:pointer;"
SMALL_BTN = "padding:5px 11px;border:1px solid #111;border-radius:8px;background:#fff;color:#111;font-size:14px;line-height:20px;font-weight:700;text-decoration:none;cursor:pointer;"


def hold_foot(right):
    """종목 목록 끝 한 줄 — 관심 종목 탭 목록 끝과 같은 꼴: 왼쪽 `⊕ 종목 추가`(누르면 아래 `보유 종목 입력` 칸이 열림) · 오른쪽 작은 버튼.
    넓은 큰 버튼은 뺌 — 고치기는 가끔 하는 일이라 목록 끝에 작게(12-14 사용자)."""
    return (f'<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:6px {dk.ALIGN_PX}px 4px;">'
            f'<a data-ms-add="1" role="button" style="{LINK_ADD}">{WG.M.PLUS_ICON}종목 추가</a>{right}</div>')


WHAT = ("보유 종목 · 수량 · 평균 매수가를 적어 두면 수익금 · 수익률을 매일 종가로 계산합니다.",
        "보유 종목의 추세 · 다음 실적 발표 · 최근 뉴스를 한 화면에 모아 봅니다.",
        "로그인 없이 씁니다. 적은 내용은 이 브라우저에만 저장합니다.",
        "증권사 계좌는 연결하지 않습니다. 직접 적은 숫자만 씁니다.")


def hold_tab(held, mode="view"):
    """보유 종목 탭 — 세 상태. 입력 칸(`보유 종목 입력`, 화면 아래 고정)은 보유 종목 페이지에서 정한 것 그대로, 이 탭 안에 두어 다른 탭에선 안 보인다.
      empty = 아직 안 적음: 빈 카드 · 받아 오기 링크 · 무엇을 하나요? · 입력 칸 열림
      view  = 적어 둔 뒤: 총액 카드 · 하위 탭(미국 종목 · 한국 종목 · 일정 · 뉴스) · 목록 끝 `종목 추가` · `종목 편집`
      edit  = `종목 편집`: 종목 줄마다 연필(추가 매수 · 매도 · 직접 고치기) · 휴지통 + `완료`"""
    sheet = MS.add_form(held)[1]   # 비었으면 처음부터 열림
    if not held:
        what = "".join(f'<li style="margin:0 0 6px;">{esc(t)}</li>' for t in WHAT)
        return (MS.empty_card("아직 적어 둔 보유 종목이 없습니다", "아래 칸에 종목 · 수량 · 평균 매수가를 적어 보세요")
                + f'<p style="{MS.SMALL}text-align:center;padding-left:0;margin:10px 0 12px;">다른 기기에서 쓰던 내용이 있나요? <a href="{RECV_PAGE}" style="color:#111;font-weight:700;text-decoration:underline;">받아 오기</a></p>'
                + dk.section("무엇을 하나요?", f'<ul style="font-size:{dk.BODY};line-height:{dk.LH_BODY};color:#333;margin:0 0 12px;padding-left:{dk.ALIGN_PX + 22}px;">{what}</ul>', one_line=True)
                + sheet)
    if mode == "edit":
        return (MS.add_form(held)[0]
                + hold_foot(f'<a href="mock_my-page.html" style="{SMALL_BTN}">완료</a>')
                + sheet)
    us = [h for h in held if h[0]["m"] == "us"]
    kr = [h for h in held if h[0]["m"] == "kr"]
    news = hold_news(held)
    foot = hold_foot(f'<a href="{EDIT_PAGE}" style="{SMALL_BTN}">종목 편집</a>')
    # 총액 카드(보유 종목 페이지에서 정한 것 그대로) 아래 하위 탭 = 미국 종목 · 한국 종목 · 일정 · 뉴스 (12-14 사용자)
    # 추세는 따로 탭 없이 종목 줄 윗줄 `오늘 | 수익률` 뒤 ▲상승추세 · ▼하락추세 글자로
    tabs = ([("미국 종목", MS.stock_rows(us, "us", trend=True) + foot + MS.basis_note())] if us else []) \
        + ([("한국 종목", MS.stock_rows(kr, "kr", trend=True) + foot + MS.basis_note())] if kr else []) \
        + [(n, news[k]) for n, k in (("일정", "일정"), ("뉴스", "뉴스")) if k in news]
    return dk.cards(MS.grand_card(held)) + subtabs("hold", tabs, top=8) + sheet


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


def title_js(signed):
    """제목 줄: 뒤로 가기(테마 그대로) 뒤 `MY` 자리에 캐릭터 그림 + 별명 · 오른쪽 톱니바퀴(전체 메뉴 앞). 테마가 제목 줄을 만든 뒤(load) 고친다."""
    who = (f'<img src="{CM}avatars/{ME_AVA}.webp" alt="" width="32" height="32" style="flex:none;width:32px;height:32px;border-radius:50%;object-fit:cover;background:#F1F5F9;">'
           f'<span>{esc(ME)}</span>') if signed else (
           f'<span style="flex:none;display:flex;align-items:center;justify-content:center;width:32px;height:32px;border-radius:50%;background:#F1F5F9;color:#6B7280;">'
           f'<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICON_MY}</svg></span>'
           f'<span data-mock="1">로그인</span>')
    gear = f'<button type="button" class="pr-back" data-my-gear aria-label="설정" style="margin-right:6px;">{GEAR}</button>'
    import json
    return ("<script>window.addEventListener('load',function(){setTimeout(function(){"
            "var h=document.querySelector('.pr-sticky');if(!h)return;"
            "var l=h.querySelector('.post-title-label')||h.querySelector('.post-title');if(l){l.innerHTML=" + json.dumps(who) + ";l.style.display='inline-flex';l.style.alignItems='center';l.style.gap='10px';}"
            "var meta=h.querySelector('.post-title-meta')||h.querySelector('.post-title'),tg=h.querySelector('.nav-toggle');"
            "var g=document.createElement('span');g.innerHTML=" + json.dumps(gear) + ";g=g.firstChild;"
            "if(tg&&tg.parentNode)tg.parentNode.insertBefore(g,tg);else meta.appendChild(g);"
            "var pop=document.querySelector('[data-my-set]');document.body.appendChild(pop);"
            "g.addEventListener('click',function(){pop.hidden=false;document.body.classList.add('menu-open');});"
            "function x(){pop.hidden=true;document.body.classList.remove('menu-open');}"
            "pop.querySelector('[data-my-set-x]').addEventListener('click',x);pop.addEventListener('click',function(e){if(e.target===pop)x();});"
            "},50);});"
            "document.querySelectorAll('[data-my-toggle]').forEach(function(a){a.addEventListener('click',function(){var s=a.querySelector('[data-my-home]');s.textContent=s.textContent==='미국'?'한국':'미국';});});"
            "document.querySelectorAll('[data-sub]').forEach(function(b){b.addEventListener('click',function(){var k=b.getAttribute('data-sub'),g=k.split(':')[0]+':';"
            "document.querySelectorAll('[data-sub^=\"'+g+'\"]').forEach(function(x){x.setAttribute('aria-selected',x===b);});"
            "document.querySelectorAll('[data-subp^=\"'+g+'\"]').forEach(function(p){p.hidden=p.getAttribute('data-subp')!==k;});});});"
            "</script>")


def page(held, by_name, signed, has_watch, mode="view"):
    # 빈 머리 표시 — 테마 탭 장치는 `첫 data-cards/data-lead 부터 첫 h2 전까지`를 첫 탭 머리로 옮긴다(종목 모아보기와 같은 까닭).
    # 없으면 보유 종목이 빈 화면일 때 관심 탭의 숨은 목록 칸이 첫 data-cards 로 잡혀 관심 탭 내용이 보유 종목 탭으로 끌려갔다
    return (mc.CSS + '<span data-lead="1" hidden></span>'
            + dk.section("보유 종목", hold_tab(held, mode), tab="보유 종목", one_line=True)
            + dk.section("관심 종목", watch_tab(has_watch), tab="관심 종목", one_line=True)
            + dk.section("내가 쓴 글", posts_tab(signed), tab="내가 쓴 글", one_line=True)
            + dk.section("내 전망", fc_tab(signed), tab="내 전망", one_line=True))


def write(body, name, signed):
    label = ME if signed else "로그인"
    path = dk.write_mock(MS.head_label(label) + '<span data-no-share="1" hidden></span>' + dk.align_titles(dk.WRAP_OPEN + body + dk.WRAP_CLOSE),
                         os.path.join(OUT, name), "MY")
    if path:
        pg = open(path, encoding="utf-8").read()
        pg = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + header(signed), pg, count=1)
        pg = pg.replace("</body>", "".join(WG_TAIL) + MS.MOCK_JS + PICKER[0] + ADD_JS + settings_pop(signed) + title_js(signed) + tabbar() + "</body>", 1)
        open(path, "w", encoding="utf-8").write(pg)
    print(f"[MY] {name}")


PICKER = [""]
# `종목 추가` = 아래 `보유 종목 입력` 칸을 연다(보유 종목 탭 안에 있어 다른 탭에선 안 보임)
ADD_JS = ("<script>document.querySelectorAll('[data-ms-add]').forEach(function(a){a.addEventListener('click',function(){"
          "var d=document.querySelector('.ms-sheet details');if(d){d.open=true;var i=d.querySelector('[data-ms-stock]');if(i)i.focus();}});});</script>")


def main():
    os.makedirs(OUT, exist_ok=True)
    st = MS.load()
    PICKER[0] = MS.picker_js(st)
    by_name = {s["n"]: s for s in st.values()}
    held = [(st[k], q, a) for k, (q, a) in MS.HOLD.items() if k in st]
    write(page(held, by_name, True, True), "mock_my-page.html", True)        # 적어 둔 뒤 · 로그인함
    write(page(held, by_name, True, True, "edit"), "mock_my-page-edit.html", True)   # `종목 편집` 누른 뒤
    write(page([], by_name, False, False), "mock_my-page-empty.html", False)   # 처음 온 사람 · 로그인 안 함 · 보유 종목 없음


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
