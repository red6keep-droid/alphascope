"""PC 화면 왼쪽 메뉴 목업 — 오른쪽 서랍 · 오른쪽 고정 메뉴를 왼쪽 좁은 메뉴로, 본문 폭 840.

    python experiments/home-split/mock_pc_sidebar.py     # output/mock_pc_sidebar_us.html · _kr.html(홈) + PAGES 의 페이지 유형 17개(mock_pc_*.html)

바탕 = 지금 테마 그대로 — 홈 미리보기(build_theme.py --preview → preview.html: 카드 · CSS · JS) + 머리 줄 · 전체 메뉴는 index.html 의 것(운영 사이트와 같은 메뉴),
       카드 자료는 운영과 같은 공개 파일(jsDelivr gh-pages)을 직접 읽는다(블로거 피드만 미리보기 가짜 — 피드는 다른 주소에서 못 읽음)
     + 리포트 목업(daily-report/output/daily_mock.html · kr-market-report/output/kr_report_mock.html — 메뉴는 여정 보기(/j/)에서 붙는다).
그 위에 PC 규칙 한 덩어리(CSS · JS)만 더한다. 모든 규칙은 `(min-width: 901px)` 안이라 폰 · 태블릿(900 이하)은 바탕과 한 글자도 다르지 않다.
  ① 메뉴 = 가로 200 늘 펼침(접기 없음) · 글자 14(하위 13) · 미국 증시 · 한국 증시 줄 뺌. 화면 왼쪽에 붙이지 않고 본문과 50 띄움
  ② 본문 폭(--shell) = 840 (지금 980), 홈만 1008. 메뉴 200 + 여백 50 + 본문 한 덩어리를 화면 가운데에
  ③ 머리 줄(높이 64) = 왼쪽 로고, 오른쪽 끝부터 로그인 · 한국 증시(미국 증시) · 종목 검색(글자 = 메뉴 줄 14 · 500). 로그인은 PC 에서만 메뉴 → 머리 줄로 옮김(JS)
     머리 줄 아래 가로 구분선 = 로고 왼쪽 끝부터 본문 오른쪽 끝까지 · 머리 줄은 모든 화면(글 화면 포함)에서 위에 고정 · 메뉴 첫 줄 위 여백 32
  ④ 홈 = 왼쪽 582 | 오른쪽 414: 시황 배너 | Hot Issue · 증시 전망 → 증시 카드 | Column · 인물 발언 → 주목할 종목 | (Newfact 글) · 주식 공부, 표 카드는 한 줄 전체 · 리포트 카드 묶음 · 글 속 질문 카드(data-grid=cards) = 1열 · 질문 제목 왼쪽 24 · 오른쪽 = 접기 버튼 위 여백 · 펼친 영역 맨 위 구분선만 좌우 18(버튼 아래 19), 그 아래 글 · 구분선 · 그래프는 좌우 34 · 펼치면 제목 굵게 · 카드 끝 `n개 더 보기` 버튼 아래 = 좌우 35 · 파랑 · 빨강 카드 바탕 10% 밝게
     시황 배너(+ 일정 띠) = 카드 한 장(테두리 · 모서리 12 · 그림자 = 홈 카드), 머리 줄 아래 20 띄움 · 고정 머리 줄 = 화면 끝에서 끝까지 흰 면
     글 카드 위 여백 = 좌우 40 · 글 속 그래프 상자 · 차트 읽기 · 지수 칸 줄 = 본문 좌우 끝선에 맞춤
  ⑤ 본문 글자 한 단계 얇게 = PC 글자 테두리(-webkit-text-stroke 0.25px, build_theme.PC_STROKE) 뺌 · 글 머리 `글쓴이 Newfact` 뺌
  ⑥ 메뉴 맨 아래 = 소개 · 이용약관 · 개인정보처리방침 · 문의(점으로 잇기)(홈은 푸터에 같은 줄이 있어 뺌) · 글 속 단락 제목 위 여백 48
  ⑦ 가로로 넘치는 탭 줄 = 누른 탭을 줄 가운데로 옮김(JS) — 오른쪽에 가려진 탭도 고를 수 있게
  ⑩ 그래프 `넘겨 보기` 안내 앞 = 테두리 있는 ‹ › 버튼(눌러 넘김 · 끝에 닿은 쪽 흐리게), 안내 앞 글자 `‹` 는 PC 에서만 숨김 · 폰 · 태블릿은 `‹ 넘겨 보기` 그대로
  ⑧ 헤더 오른쪽 메뉴 버튼 · 서랍 닫기 · 가림막은 PC 에서 쓰지 않음. `지난 리포트 · 지난 시황 · 지난 발언` 줄 링크는 PC 메뉴에선 뺌
적용 때: PC_CSS → alphaflow-home.html 의 옛 PC 서랍 규칙(901 · 1420 has-bar) 자리, PC_JS → 메뉴 스크립트 끝.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
DST = {"us": "mock_pc_sidebar_us.html", "kr": "mock_pc_sidebar_kr.html"}
TITLE = {"us": "PC 화면 — 미국 홈", "kr": "PC 화면 — 한국 홈"}   # 목업 목록 이름


def retitle(h, t):
    """첫 <title> = 목록에 보일 이름(바탕 목업 제목 `전체 메뉴 고침 — 한국 홈` 이 그대로 보여 PC 홈인지 몰랐다)."""
    import re
    return re.sub(r"<title>[^<]*</title>", "<title>" + t + "</title>", h, count=1)

PC_CSS = """
/* PC 왼쪽 메뉴 · 본문 폭 840 — 901 이상만. 폰 · 태블릿 서랍은 위 규칙 그대로 */
.pc-sb { display: none; }   /* 그래프 넘겨 보기 ‹ › 버튼 = PC 만. 폰 · 태블릿은 안내 글자 `‹ 넘겨 보기` 그대로 */
@media (min-width: 901px) {
  :root { --side-w: 200px; --side-gap: 50px; --shell: 840px; --head-h: 64px;
    --side-x: max(12px, calc((100vw - var(--sbw, 0px) - var(--side-w) - var(--side-gap) - var(--shell)) / 2)); }   /* 메뉴 왼쪽 끝 = 메뉴 + 여백 + 본문 덩어리를 가운데에 둔 자리 */
  body[data-home-mkt] { --shell: 1008px; --side-x: max(12px, calc((100vw - var(--sbw, 0px) - var(--side-w) - var(--side-gap) - var(--shell)) / 2)); }   /* 홈만 본문 폭 1008(배너 582 + 12 + 카드 414), 상세 화면은 840 */
  body { -webkit-text-stroke: 0; }   /* 글자 한 단계 얇게 */
  /* 글 속 질문 카드 — 1열(681 ~ 900 태블릿은 테마 2열 그대로) · 카드 안 좌우 여백 14 → 34 */
  .post-body [data-grid="cards"] { grid-template-columns: minmax(0, 1fr); }
  /* 질문 카드 안 여백 — 왼쪽 14 → 34, 오른쪽 = 접기 버튼 위 여백과 같게(테두리 1 + 18 = 19) */
  .post-body div[style*="border-radius:10px;padding:18px 14px"] { padding-left: 24px !important; padding-right: 18px !important; }   /* 질문 제목 왼쪽 24 */
  /* 펼친 영역 — 맨 위 구분선만 길게(좌우 18) · 버튼 아래 ~ 구분선 = 19(버튼 위 · 오른쪽과 같게), 안의 글 · 근거 줄 구분선 · 그래프는 좌우 34 */
  .post-body div[style*="border-radius:10px;padding:18px 14px"] > details > div[style*="border-top"] { margin-left: -6px; padding-left: 16px; padding-right: 16px; margin-top: 19px !important; }
  .post-body div[style*="border-radius:10px;padding:18px 14px"] > details[open] > summary > span > span:first-child { font-weight: 700 !important; }   /* 펼치면 질문 제목만 굵게 */
  .post-body div[style*="border-radius:10px;padding:18px 14px"] li:last-child > [data-qmore-end]:last-child { padding-bottom: 20px; }   /* 카드 맨 끝 `○○ n개 더 보기` 버튼 아래 15 → 35 = 버튼 좌우 여백(뒤에 안내 줄이 오는 카드는 그대로) */
  .post-body h2[style*="line-height:28px;margin:28px 0"] { margin-top: 48px !important; }   /* 글 속 단락 제목(오늘 · 종목 · 업종 · 시장 환경 · 뉴스 …) 위 28 → 48 */
  /* 파랑 · 빨강 카드 바탕 10% 밝게(dk.lighten 0.1) */
  .post-body [style*="background:#EFF6FF;border:1px solid #D6E8FE"] { background: #F1F7FF !important; }
  .post-body [style*="background:#FFF7EE;border:1px solid #FEE6CA"] { background: #FFF8F0 !important; }
  .byline.post-author { display: none; }   /* 글 머리 `글쓴이 Newfact` */
  body.item-view .post-outer-container { padding-top: 40px; }   /* 글 카드 위 여백 = 좌우 여백 40 */
  /* 글 속 상자 좌우 끝선 맞추기 — 그래프 상자 · 차트 읽기 버튼(양옆 −5) · 지수 칸 줄(오른쪽 −14, 폰 넘겨 보기용)을 본문 끝선에 */
  .post-body [style*="margin:0 -5px"] { margin-left: 0 !important; margin-right: 0 !important; }
  .post-body .ct-box { margin-left: 0 !important; margin-right: 0 !important; }
  .post-body .ct-btn { width: 100% !important; margin-left: 0 !important; margin-right: 0 !important; }
  .post-body [data-idx-scroll] { margin-right: 0 !important; padding-right: 0 !important; }
  .post-body [data-idx-scroll] > span { width: 100% !important; }
  .post-body [data-idx-cell] { flex: 1 1 0 !important; min-width: 0 !important; }
  /* 그래프 `넘겨 보기` 앞 좌우 화살표 버튼(테두리) — 마우스로 넘긴다. 끝에 닿은 쪽은 흐리게 */
  .pc-lt { display: none; }   /* PC 는 안내 앞 `‹` 대신 버튼 */
  .pc-sb { display: inline-flex; gap: 4px; margin-right: 8px; vertical-align: middle; }
  .pc-sb button { display: inline-flex; align-items: center; justify-content: center; width: 24px; height: 24px; padding: 0; border: 1px solid #D1D5DB; border-radius: 6px; background: #fff; color: #4B5563; cursor: pointer; }
  .pc-sb button:hover { border-color: #94A3B8; background: #F8FAFC; color: #111; }
  .pc-sb button:disabled { opacity: .35; cursor: default; background: #fff; border-color: #D1D5DB; color: #4B5563; }
  .pc-sb svg { width: 14px; height: 14px; }
  body.has-bar { padding-left: calc(var(--side-x) + var(--side-w) + var(--side-gap)); padding-right: var(--side-x) !important; }
  body.has-bar .main-content, body.has-bar.item-view .main-content { max-width: var(--shell); padding-left: 0; padding-right: 0; }
  body.has-bar .nav-toggle, body.has-bar .nav-close, body.has-bar .nav-overlay { display: none !important; }
  /* 머리 줄 — 높이 64, 오른쪽 끝부터 로그인 · 시장 전환 · 종목 검색. 아래 구분선은 로고 왼쪽 끝부터 본문 끝까지 */
  body.has-bar .navbar { height: var(--head-h); padding: 0; gap: 8px; border-bottom: 0; }
  body.has-bar.item-view .navbar { position: sticky; top: 0; }   /* 글 화면도 머리 줄(구분선까지) 위에 고정 — 테마는 글 화면에서 고정하지 않았다 */
  body.has-bar .navbar::before { content: ''; position: absolute; z-index: -1; top: 0; bottom: 0; left: calc(-1 * (var(--side-x) + var(--side-w) + var(--side-gap))); right: calc(-1 * var(--side-x)); background: var(--surface); pointer-events: none; }   /* 고정 머리 줄 = 화면 끝에서 끝까지 흰 면(로고 · 메뉴 위 칸 포함) — 내려도 카드 · 회색 바탕이 비치지 않게 */
  body.has-bar .navbar::after { content: ''; position: absolute; left: calc(-1 * (var(--side-w) + var(--side-gap))); right: 0; bottom: 0; height: 1px; background: var(--border-strong); pointer-events: none; }
  body.has-bar .nav-left { flex: 1 1 auto; min-width: 0; }
  body.has-bar .menu-quick { margin-left: auto; gap: 8px; }
  body.has-bar .nav-right { flex: none; gap: 8px; }
  body.has-bar .nav-right .menu-me { position: static; padding: 0; }
  body.has-bar .nav-right .menu-me-btn { width: auto; height: 36px; padding: 0 12px 0 6px; gap: 6px; border: 1px solid var(--border-strong); border-radius: 8px; background: #fff; font-size: 14px; line-height: 20px; }
  body.has-bar .navbar .as-search-btn, body.has-bar .navbar .nav-switch, body.has-bar .nav-right .menu-me-btn { font-size: 14px; font-weight: 500; }   /* 머리 줄 버튼 글자 = 메뉴 줄 글자(14 · 500) */
  body.has-bar .nav-right .menu-me-btn:hover { border-color: #94A3B8; background: #F8FAFC; }
  body.has-bar .nav-right .menu-me-pic, body.has-bar .nav-right .menu-me-pic img, body.has-bar .nav-right .menu-me-pic .as-ini { width: 24px; height: 24px; }
  body.has-bar .nav-right .menu-me-pic svg { width: 16px; height: 16px; }
  /* 홈 = 두 칸(왼쪽 582 · 오른쪽 414, 사이 12 → 폭 1008), 카드 자리를 정해 둔다. 표 카드(시장 흐름과 종목 · 시총 TOP 10)는 그 아래 한 줄 전체.
       1 · 2줄 = 시황 배너(그림 비율 그대로 580 × 241 + 일정 띠 48 = 290) | Hot Issue · 증시 전망(각 139 = 안쪽 위아래 여백 14 → 7 · 6)
       3 · 4줄 = 미국(한국) 증시 카드(높이 = 오른쪽 두 장 + 사이) | Column · 주요 인물 발언
       5 · 6줄 = 주목할 종목 | Newfact 글 · 주식 공부 배너 (미국 · 한국 홈 같음)
     리포트 카드 묶음(.briefing → .briefing-body → .briefing-main)은 상자를 풀어(display: contents) 카드가 격자에 바로 들어간다. 머리 줄 아래 20 */
  body.has-bar .home-cards { display: grid; grid-template-columns: minmax(0, 582fr) minmax(0, 414fr); align-items: stretch; gap: 12px; padding-top: 20px; }   /* 카드 사이 12 */
  body.has-bar .home-cards { background: #fff; box-shadow: 0 0 0 100vmax #fff; }   /* 홈 카드 뒤 바탕 = 흰색(테마는 회색 #F3F4F6) — 카드는 테두리로 나뉜다 */
  body.has-bar .home-cards .briefing, body.has-bar .home-cards .briefing-body, body.has-bar .home-cards .briefing-main { display: contents; }
  body.has-bar .home-cards :is(.report-col, .rankings) { box-shadow: none; border-color: #E5E7EB; }   /* 카드 = 그림자 없음 · 테두리 = 카드 안 구분선 색(제목 줄 아래 선 #E5E7EB) */
  body.has-bar .home-cards .study-banner a { box-shadow: none; }
  /* 자리 — 테마는 Newfact 글 · Column · 주목할 종목을 한 줄 전체로 둔다 → 여기서 칸 · 줄을 정한다 */
  body.has-bar .pc-hero { display: flex; flex-direction: column; min-width: 0; grid-column: 1; grid-row: 1 / span 2; align-self: start; }   /* 시황 배너 · 일정 띠 = 카드 한 장, JS 가 .pc-hero 로 감싼다(PC 에서만) */
  body.has-bar .pc-hero:not(:has(> :not([hidden]))) { display: none; }   /* 시황 · 일정 둘 다 없는 날 = 빈칸 없이 */
  body.has-bar #issue-col { grid-column: 2; grid-row: 1; }
  body.has-bar #hypo-col { grid-column: 2; grid-row: 2; }
  body.has-bar :is(#us-report-col, #kr-report-col) { grid-column: 1; grid-row: 3 / span 2; }
  body.has-bar #column-col { grid-column: 2; grid-row: 3; }
  body.has-bar #radar-col { grid-column: 2; grid-row: 4; }
  /* 미국 · 한국 홈 같은 자리 — 증시 카드 = Column · 주요 인물 발언 두 장과 같은 높이(3 · 4줄), 5 · 6줄 = 주목할 종목 | Newfact 글 · 주식 공부 배너.
     Newfact 글(그 시장 글만 · 없으면 카드 숨김)이 없는 날은 오른쪽 5줄이 비고 배너는 6줄 */
  body.has-bar #nfpost-col { grid-column: 2; grid-row: 5; }
  body.has-bar #notable-col { grid-column: 1; grid-row: 5 / span 2; }
  body.has-bar .home-cards > .study-banner { grid-column: 2; grid-row: 6; align-self: start; }   /* 주식 공부 배너 = 414 폭(그림 1110 × 344 비율 그대로) */
  body.has-bar .home-cards > .rankings { grid-column: 1 / -1; }
  /* 아이콘 있는 제목 = 글자를 아이콘 24 의 세로 가운데에 — 줄 상자(28)는 글꼴 위아래 여백이 달라 가운데가 어긋난다 → 글자 윗선(cap) · 기준선으로 잘라 그 사이를 가운데로(JS 가 .pc-tt 로 감쌈, 지원 안 하는 브라우저는 지금 모양) */
  body.has-bar .home-cards :is(.report-title, .section-title) > .pc-tt { display: block; text-box: trim-both cap alphabetic; }
  /* 표 카드(시장 흐름과 종목 · 시총 TOP 10) = 한 줄 전체라 폭이 남는다 → 줄마다 정보를 한 줄로(폰 · 태블릿은 두 줄 그대로)
       종목 = 이름 옆에 보조(티커 · 업종) · 가격 옆에 증감, 시장 흐름 = 이름 · 설명 · 상태 칸 한 줄(설명이 길면 그 칸 안에서만 줄바꿈) */
  body.has-bar .home-cards .rankings .stock-label { flex-direction: row; align-items: baseline; gap: 8px; }
  body.has-bar .home-cards .rankings .stock-name { white-space: nowrap; }
  body.has-bar .home-cards .rankings .cell-price { flex-direction: row; align-items: baseline; gap: 8px; }
  body.has-bar .home-cards .rankings .cell-price small { font-size: 16px; line-height: 24px; }
  body.has-bar .home-cards .rankings .rank-table td { vertical-align: middle; }
  body.has-bar .home-cards .picks-section :is(td.col-vol, td.col-turn) { width: 1%; padding-left: 24px; font-size: 15px; line-height: 24px; color: #6B7280; }   /* 테마 종목 거래량 · 거래대금 = 가격 오른쪽, 회색 15 */
  /* 주목할 종목 — 지수 정보 = 제목 오른쪽 날짜 앞(13 회색, 숫자만 오름 빨강 · 내림 파랑), 더 보기 = 표 카드 더 보기 꼴(위 구분선 · 카드 맨 아래) */
  body.has-bar #notable-col .nt-idx { margin-left: auto; font-family: var(--num); font-size: 13px; font-weight: 400; line-height: 19px; color: #7A7A7A; white-space: nowrap; }
  body.has-bar #notable-col .nt-idx + .report-card-date { margin-left: 8px; }
  body.has-bar #notable-card .nt-head[hidden] { display: none; }   /* .nt-head 의 display: flex 가 hidden 을 덮지 않게 */
  body.has-bar #notable-card .nt-grid:has(.nt-fold) { padding-bottom: 0; }
  body.has-bar #notable-card .nt-fold { margin-top: 7px; border: 0; border-top: 1px solid #E2E8F0; border-radius: 0; padding-top: 13px; background: transparent; }
  body.has-bar .home-cards .theme-row { display: flex; align-items: center; gap: 16px; }
  body.has-bar .home-cards .theme-head { display: contents; }
  body.has-bar .home-cards .theme-name { flex: none; white-space: nowrap; }
  body.has-bar .home-cards .theme-sub { flex: 1 1 auto; min-width: 0; margin-top: 0; }
  body.has-bar .home-cards .theme-state { order: 1; }
  body.has-bar :is(#issue-col, #hypo-col) .ib { padding-top: 7px; padding-bottom: 6px; }
  /* 카드 위 테두리 → 라벨 위 = 25(Hot Issue · 증시 전망 기준): 라벨 카드(Newfact · Column)는 .ib 위 7, 제목 카드(증시 · 인물 발언 · 주목할 종목 · 표 카드)는 제목 위 8 */
  body.has-bar .home-cards .report-col .ib { padding-top: 7px; }
  body.has-bar .home-cards .report-col > .report-title, body.has-bar .home-cards .rankings > .section-head { padding-top: 8px; }
  body.has-bar .cm-wide { margin: 0; border: 1px solid #E5E7EB; border-bottom: 0; border-radius: 12px 12px 0 0; overflow: hidden; }
  body.has-bar .cm-wide:not(:has(+ .event-banner:not([hidden]))) { border-bottom: 1px solid #E5E7EB; border-radius: 12px; }
  body.has-bar .event-banner { margin-top: 0; clip-path: none; box-shadow: none; border: 1px solid #E5E7EB; border-top: 0; border-radius: 0 0 12px 12px; }
  body.has-bar .cm-wide[hidden] + .event-banner { border-top: 1px solid #E5E7EB; border-radius: 12px; }
  /* 로고 = 메뉴 맨 위, 머리 줄과 같은 높이 */
  body.has-bar .navbar .logo { position: fixed; top: 0; left: var(--side-x); z-index: 51; width: var(--side-w); height: var(--head-h); padding: 0 20px; box-sizing: border-box; overflow: hidden; }
  body.has-bar .navbar .logo-full { width: 114px; height: 26px; }
  /* 메뉴 틀 */
  html body.has-bar .menu-items { position: fixed; top: 0; left: var(--side-x); right: auto; bottom: 0; z-index: 45; width: var(--side-w) !important; padding: calc(var(--head-h) + 32px) 0 0 !important; transform: none !important; transition: none; box-shadow: none !important; border: 0; background: transparent; overflow-x: hidden; overflow-y: auto; scrollbar-width: thin; }
  /* 미국 증시 · 한국 증시 줄 · 그 아래 구분선 = PC 메뉴에서 뺌(시장 전환은 머리 줄 버튼) */
  body.has-bar .menu-items .menu-mk { display: none; }
  /* 줄 — 글자 14 */
  body.has-bar .menu-items .menu-row, body.has-bar .menu-items .menu-acc { border-bottom: 0; padding: 0 8px; }
  body.has-bar .menu-items .menu-row + .menu-row, body.has-bar .menu-items .menu-acc, body.has-bar .menu-items .menu-acc + .menu-row { margin-top: 2px; }
  body.has-bar .menu-items .menu-past { display: none; }   /* 지난 리포트 · 지난 시황 · 지난 발언 = PC 메뉴에서 뺌(사용자 결정 12-22) */
  body.has-bar .menu-items .menu-row .nav-item, body.has-bar .menu-items .menu-acc summary { gap: 10px; height: 38px; padding: 0 12px !important; border-radius: 8px; font-size: 14px !important; line-height: 20px !important; font-weight: 500; white-space: nowrap; }
  body.has-bar .menu-items .menu-row .nav-item:hover, body.has-bar .menu-items .menu-acc summary:hover, body.has-bar .menu-items .menu-acc-b .nav-item:hover { background: #F1F5F9; }
  body.has-bar .menu-items .nav-item.is-here { background: #F1F5F9; box-shadow: none; font-weight: 700; }
  body.has-bar .menu-items .mi { width: 18px; height: 18px; }
  body.has-bar .menu-items .menu-acc .mc { width: 16px; height: 16px; }
  body.has-bar .menu-items .menu-acc-b { padding: 2px 0 4px; }
  body.has-bar .menu-items .menu-acc-b .nav-item { padding: 7px 12px 7px 40px !important; border-radius: 8px; font-size: 13px !important; line-height: 20px !important; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  /* 맨 아래 = 소개 · 이용약관 · 개인정보처리방침 · 문의 */
  body.has-bar .menu-items .menu-site { justify-content: flex-start; margin-top: auto; padding: 12px 16px 14px; border-top: 1px solid var(--border); row-gap: 2px; }
  body.has-bar .menu-items .menu-site a { padding: 0; font-size: 12px; line-height: 18px; }
  body.has-bar .menu-items .menu-site i { display: inline; padding: 0 4px; font-size: 12px; line-height: 18px; }
  body.has-bar[data-home-mkt] .menu-items .menu-site { display: none; }   /* 홈 = 푸터에 같은 링크 줄(소개 · 이용약관 · 개인정보처리방침 · 문의)이 있어 메뉴에서 뺌. 상세 화면 푸터엔 그 줄이 없어 메뉴에 둔다 */
}
"""

PC_JS = """
/* PC 머리 줄 · 메뉴 — 901 이상에서만 움직이고, 900 이하로 돌아오면 원래 자리로 되돌린다.
   메뉴 스크립트(body.has-bar 를 붙임)가 먼저 돌도록 페이지를 다 읽은 뒤에 시작 */
(function () {
  function start() {
  var menu = document.getElementById('primary-menu'), pc = window.matchMedia('(min-width: 901px)');
  /* 가로로 넘치는 탭 줄(뉴스 묶음 · 서브탭 등) — 누른 탭을 줄 가운데로 옮겨, 오른쪽에 가려진 탭도 마우스로 고를 수 있게. 폰은 손가락으로 밀어 그대로 */
  document.addEventListener('click', function (e) {
    if (!pc.matches || !e.target.closest) return;
    var b = e.target.closest('button, a, [role="tab"]'), row = b && b.parentElement;
    for (var i = 0; row && i < 3; i++, row = row.parentElement) {
      var ox = getComputedStyle(row).overflowX;
      if ((ox === 'auto' || ox === 'scroll') && row.scrollWidth > row.clientWidth + 1) break;
    }
    if (!b || !row || i === 3) return;
    var br = b.getBoundingClientRect(), rr = row.getBoundingClientRect();
    row.scrollBy({ left: (br.left + br.width / 2) - (rr.left + rr.width / 2), behavior: 'smooth' });
  });
  /* 그래프 `‹ 넘겨 보기` 안내 앞에 ‹ › 버튼 — 안내 안에 넣어 안내가 숨을 때(안 넘치는 그래프) 같이 숨는다. PC 에서는 앞 글자 `‹ ` 를 버튼이 대신한다(폰 · 태블릿은 그대로).
     안내 ↔ 그래프 짝 = 테마 안내 스크립트와 같은 규칙: 막대 [data-scroll-x] 는 바로 앞 형제(안이나 자신), 선 [data-lscroll] 은 그래프 틀 바로 앞 형제, 없으면 같은 그래프 상자 첫 안내 */
  var SVG = function (d) { return '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + d + '"/></svg>'; };
  function hintOf(b) {
    var t, h;
    if (b.hasAttribute('data-scroll-x')) { t = b.previousElementSibling; h = t && (t.hasAttribute('data-scroll-hint') ? t : t.querySelector('[data-scroll-hint]')); }
    else { t = b.parentNode && b.parentNode.previousElementSibling; h = t && (t.hasAttribute('data-lhint') ? t : t.querySelector('[data-lhint]'));
      if (!h) { var c = b.closest('span[style*="border-radius:8px"]'); h = c && c.querySelector('[data-lhint]'); } }
    return h;
  }
  function ends(b, bt) {
    var max = b.scrollWidth - b.clientWidth, x = Math.abs(b.scrollLeft), rtl = b.hasAttribute('data-lscroll');   /* 선 그래프 = rtl, 오른쪽 끝 0 */
    var fromL = rtl ? max - x : x;
    bt[0].disabled = fromL <= 1; bt[1].disabled = max - fromL <= 1;
  }
  function arrows() {   /* 폭과 관계없이 붙이고 보이기는 CSS(901 이상)가 정한다 — 창 폭을 바꿔도 맞게 */
    var bs = document.querySelectorAll('[data-scroll-x], [data-lscroll]');
    for (var i = 0; i < bs.length; i++) {
      var b = bs[i], h = hintOf(b);
      if (!h || h.querySelector('.pc-sb')) continue;
      var g = document.createElement('span'); g.className = 'pc-sb';
      g.innerHTML = '<button type="button" aria-label="왼쪽으로 넘기기">' + SVG('M10 3.5 5.5 8l4.5 4.5') + '</button><button type="button" aria-label="오른쪽으로 넘기기">' + SVG('M6 3.5 10.5 8 6 12.5') + '</button>';
      var tn = h.firstChild, m = tn && tn.nodeType === 3 && /^\\s*‹\\s*/.exec(tn.nodeValue);   /* 앞 `‹ ` 는 지우지 않고 감싸 PC 에서만 숨긴다 */
      if (m) { var lt = document.createElement('span'); lt.className = 'pc-lt'; lt.textContent = m[0]; tn.nodeValue = tn.nodeValue.slice(m[0].length); h.insertBefore(lt, tn); }
      h.insertBefore(g, h.firstChild);
      (function (box, bt) {
        bt[0].addEventListener('click', function (e) { e.preventDefault(); e.stopPropagation(); box.scrollBy({ left: -box.clientWidth * 0.7, behavior: 'smooth' }); });
        bt[1].addEventListener('click', function (e) { e.preventDefault(); e.stopPropagation(); box.scrollBy({ left: box.clientWidth * 0.7, behavior: 'smooth' }); });
        box.addEventListener('scroll', function () { ends(box, bt); }, { passive: true });
        ends(box, bt);
      })(b, g.querySelectorAll('button'));
    }
    /* 펼친 카드 · 탭 전환 뒤 폭이 생기면 끝 상태 다시 */
    for (var j = 0; j < bs.length; j++) { var hh = hintOf(bs[j]), s = hh && hh.querySelector('.pc-sb'); if (s) ends(bs[j], s.querySelectorAll('button')); }
  }
  /* 아이콘 있는 홈 카드 제목(미국 증시 · 주요 인물 발언 · 시총 TOP 10 …) — 제목 글자를 한 조각(.pc-tt)으로 감싼다. 보이는 모양은 PC CSS 가 정한다(폰 · 태블릿 그대로) */
  var ics = document.querySelectorAll('.home-cards .report-title > .report-icon, .home-cards .section-title > .report-icon');
  for (var k = 0; k < ics.length; k++) {
    for (var n = ics[k].nextSibling; n; n = n.nextSibling) {
      if (n.nodeType !== 3) break;
      if (!/\\S/.test(n.nodeValue)) continue;
      var tt = document.createElement('span'); tt.className = 'pc-tt'; tt.textContent = n.nodeValue.trim();
      n.parentNode.replaceChild(tt, n); break;
    }
  }
  var at = 0; function later() { clearTimeout(at); at = setTimeout(arrows, 60); }
  arrows(); window.addEventListener('load', later); window.addEventListener('resize', later);
  document.addEventListener('toggle', later, true); document.addEventListener('click', later, true);
  if (window.MutationObserver) new MutationObserver(later).observe(document.body, { childList: true, subtree: true });
  if (!menu || !document.body.classList.contains('has-bar')) return;
  var me = menu.querySelector('.menu-me'), right = document.querySelector('.navbar .nav-right'), mark = document.createComment('menu-me');
  if (me) me.parentNode.insertBefore(mark, me);
  /* 홈 시황 배너 + 뉴스 띠 = PC 격자에서 한 칸 — 감싸기(.pc-hero), 900 이하로 돌아오면 풀어 원래 자리(폰 · 태블릿 규칙이 `.home-cards > .cm-wide` 를 쓴다) */
  var hc = document.querySelector('.home-cards'), cw = document.getElementById('cm-banner'), eb = document.getElementById('event-banner'), hero = null;
  function heroPlace() {
    if (!hc || !cw || cw.parentNode !== hc && !hero) return;
    if (pc.matches) {
      if (!hero) { hero = document.createElement('div'); hero.className = 'pc-hero'; }
      if (hero.parentNode !== hc) { hc.insertBefore(hero, cw); hero.appendChild(cw); if (eb && eb.parentNode === hc) hero.appendChild(eb); }
    } else if (hero && hero.parentNode === hc) { hc.insertBefore(cw, hero); if (eb && eb.parentNode === hero) hc.insertBefore(eb, hero); hc.removeChild(hero); }
  }
  function place() {
    heroPlace();
    /* 로그인 = PC 는 머리 줄 맨 오른쪽, 폰 · 태블릿은 서랍 맨 위(원래 자리) */
    if (me && right) { if (pc.matches) right.appendChild(me); else if (mark.parentNode) mark.parentNode.insertBefore(me, mark.nextSibling); }
    /* 폰 · 태블릿에서 연 서랍을 연 채로 PC 폭으로 넓히면 닫는다(화면 잠금이 남지 않게) */
    if (pc.matches && menu.classList.contains('is-open')) { var c = menu.querySelector('.nav-close'); if (c) c.click(); }
  }
  (pc.addEventListener ? pc.addEventListener('change', place) : pc.addListener(place));
  place();
  /* 세로 스크롤바 폭(--sbw) — 100vw 에 스크롤바가 들어가 메뉴 · 본문 덩어리가 반 칸 밀리지 않게 */
  function sbw() { document.documentElement.style.setProperty('--sbw', (window.innerWidth - document.documentElement.clientWidth) + 'px'); }
  sbw(); window.addEventListener('resize', sbw); window.addEventListener('load', sbw);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { setTimeout(start, 0); });
  else setTimeout(start, 0);
})();
"""

ROOT = os.path.dirname(os.path.dirname(HERE))
# PC 화면 페이지 유형 — 홈과 같은 바탕(지금 테마 미리보기 + 운영 머리 줄 · 메뉴 + PC 규칙)에 유형마다 본문 목업의 글 칸(.post-shell)만 바꿔 끼운다.
# (파일, 머리 줄 시장, 미리보기 화면 post · list, 본문 목업(experiments/ 아래, list 는 없음), 목업 목록 이름)
PAGES = [
    ("mock_pc_report_us.html", "us", "post", "daily-report/output/daily_mock.html", "PC 화면 — 미국 증시 리포트"),
    ("mock_pc_report_kr.html", "kr", "post", "kr-market-report/output/kr_report_mock.html", "PC 화면 — 한국 증시 리포트"),
    ("mock_pc_commentary.html", "us", "post", "market-commentary/output/mock_story_us.html", "PC 화면 — 증시 시황"),
    ("mock_pc_weekly.html", "us", "post", "market-commentary/output/mock_weekly_us_review.html", "PC 화면 — 주간 시황"),
    ("mock_pc_people.html", "us", "post", "people-radar/output/radar_mock.html", "PC 화면 — 주요 인물 발언"),
    ("mock_pc_news.html", "kr", "post", "news-posts/output/mock_news_post_subhead_1.html", "PC 화면 — Newfact 기사"),
    ("mock_pc_column.html", "us", "post", "future-diary/output/mock_column_py_1.html", "PC 화면 — Column 글"),
    ("mock_pc_column_list.html", "us", "post", "future-diary/output/mock_column_list.html", "PC 화면 — Column 목록"),
    ("mock_pc_forecast_list.html", "us", "post", "issue_store/output/mock_forecast-list-eh.html", "PC 화면 — 증시 전망 목록"),
    ("mock_pc_forecast.html", "us", "post", "issue_store/output/mock_forecast-2.html", "PC 화면 — 증시 전망 글"),
    ("mock_pc_issue.html", "us", "post", "issue_store/output/mock_issue_watch.html", "PC 화면 — Hot Issue 페이지"),
    ("mock_pc_stock_us.html", "us", "post", "stock-radar/output/mock_NVDA.html", "PC 화면 — 종목 상세(미국)"),
    ("mock_pc_stock_kr.html", "kr", "post", "kr-stocks/output/mock_005930.html", "PC 화면 — 종목 상세(한국)"),
    ("mock_pc_stock_lists.html", "us", "post", "stock-lists/output/mock_stock-lists-live-us.html", "PC 화면 — 종목 목록"),
    ("mock_pc_study.html", "us", "post", "course/output/mock_입문-11-차트와-지표.html", "PC 화면 — 주식 공부 글"),
    ("mock_pc_about.html", "us", "post", "site-pages/output/mock_about.html", "PC 화면 — 소개 · 고정 페이지"),
    ("mock_pc_list.html", "us", "list", None, "PC 화면 — 글 목록(라벨)"),
]


def page_shell(src):
    """본문 목업 → 글 칸(<div class="post-shell"> … </main> 앞). 상대 주소 그림(src=)은 그 목업 폴더 기준으로 고쳐 다른 폴더에서도 보이게."""
    fp = os.path.join(ROOT, "experiments", *src.split("/"))
    with open(fp, encoding="utf-8") as f:
        h = f.read()
    i = h.find('<div class="post-shell"', h.find("<body"))
    e = h.find("</main>", i)
    assert i > 0 and e > i, "글 칸을 못 찾음: " + src
    rel = os.path.relpath(os.path.dirname(fp), OUT).replace(os.sep, "/")
    return re.sub(r'(\ssrc=["\'])(?!https?:|data:|/|#)', lambda m: m.group(1) + rel + "/", h[i:e].rstrip())


PV_VIEW = "setView(fromHash() || saved || 'home');"


def clean_blogger(x):
    """테마 XML 조각 → 그냥 HTML: 주석 · 조건 속성 · 위젯 껍데기 태그를 뺀다."""
    x = re.sub(r"<b:comment>.*?</b:comment>", "", x, flags=re.S)
    x = re.sub(r"<b:attr[^>]*/>", "", x)
    return re.sub(r"</?b:(section|widget|includable)[^>]*>", "", x)


# 미리보기는 모든 fetch 를 가짜 자료로 돌린다 → 공개 파일(jsDelivr gh-pages · 그림 저장소)은 운영처럼 진짜로 읽게 앞에 한 줄
FETCH = "window.fetch = function (url) {\n    var u = String(url), body;"
FETCH_REAL = ("var __realFetch = window.fetch.bind(window);\n  " + FETCH +
              "\n    if (/^https:\\/\\/(cdn\\.jsdelivr\\.net|img\\.newfact\\.app)\\//.test(u)) return __realFetch.apply(window, arguments);   /* PC 목업 — 운영과 같은 공개 자료 */")


# 미국 홈 `Newfact 주요 기사` 카드 = 미국 글(mk us)이 아직 없어 운영에선 숨김 → 미국 홈 목업만 가상 미국 글을 news-posts.json 오늘 글(items)에 끼운다.
# 사진 = 사진 저장소(photo_index.json)의 엔비디아 · 브로드컴 · 물가 · 코스트코, 글 주소 = PC 화면 Newfact 기사 목업. 시각 = 목업을 연 때 기준 1 ~ 4시간 전
FAKE_US_POSTS = [
    ("엔비디아, 차세대 AI 칩 출하 일정 앞당긴다고 밝혀", "25edaebe7c"),
    ("브로드컴, 4분기 매출 시장 예상 웃돌아", "25fc8592c5"),
    ("미국 11월 소비자물가 2.7% 상승, 10월과 같아", "16112d5d46"),
    ("코스트코, 12월 매출 1년 전보다 8% 늘어", "f80ce8d838"),
]
FAKE_US_FETCH = (
    "\n    if (/news-posts\\.json/.test(u)) return __realFetch.apply(window, arguments).then(function (r) { return r.json(); }).then(function (j) {   /* PC 목업 — 가상 미국 글 */\n"
    "      var now = Date.now(); j.items = (j.items || []).concat(" + json.dumps(
        [{"title": t, "img": "https://photo.newfact.app/" + p + ".webp", "url": "mock_pc_news.html", "mk": "us", "h": k + 1}
         for k, (t, p) in enumerate(FAKE_US_POSTS)], ensure_ascii=False) + ".map(function (x) { x.published = new Date(now - x.h * 36e5).toISOString(); return x; }));\n"
    "      return new Response(JSON.stringify(j), { headers: { 'Content-Type': 'application/json' } });\n"
    "    });")


def preview():
    """지금 테마 원본으로 홈 미리보기(preview.html)를 다시 만들어 읽는다."""
    subprocess.run([sys.executable, os.path.join(ROOT, "build_theme.py"), "--preview"], cwd=ROOT, check=True,
                   stdout=subprocess.DEVNULL, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    with open(os.path.join(ROOT, "preview.html"), encoding="utf-8") as f:
        return f.read()


# 시장 흐름과 종목 › 테마 종목 줄 = 가격 오른쪽에 거래량 · 거래대금 칸(시총 TOP 10 과 같은 자료 · 같은 꼴). 칸 이름이 없는 표라 글자 앞에 이름을 붙인다.
# 폰 · 태블릿(900 이하)은 테마 규칙(.home-cards .rank-card td.col-vol · col-turn 숨김)으로 지금처럼 두 칸. 적용 때: 테마 renderWatch() 에 그대로
WATCH_ROW = "var tdPrice = el('td'); tdPrice.appendChild(feedPrice(r)); tr.appendChild(tdPrice);\n      if (isKR(r) && LIVE_ENABLED) tr.appendChild(chartTd('watch', r));"
WATCH_ROW_VOL = ("var tdPrice = el('td'); tdPrice.appendChild(feedPrice(r)); tr.appendChild(tdPrice);\n"
                 "      var wv = vOf(r), wt = (pOf(r) || 0) * (wv || 0);   /* 거래량 · 거래대금 = 시총 TOP 10 과 같은 값 */\n"
                 "      var tdVol = el('td', 'col-vol'); tdVol.appendChild(el('span', 'cell-num', wv ? '거래량 ' + Number(wv).toLocaleString('en-US') + '주' : '거래량 —')); tr.appendChild(tdVol);\n"
                 "      var tdTurn = el('td', 'col-turn'); tdTurn.appendChild(el('span', 'cell-num', '거래대금 ' + (isKR(r) ? eokWon(wt) : eok(wt)))); tr.appendChild(tdTurn);\n"
                 "      if (isKR(r) && LIVE_ENABLED) tr.appendChild(chartTd('watch', r));")


# 주목할 종목(PC 만 — 그릴 때 901 이상이면) = 머리 줄 `한국 · 코스피 −n% 날짜` 빼고 그 지수 정보를 카드 제목 오른쪽 날짜 앞에,
# 종목 4개 + `종목 n개 더 보기` 버튼(시장 흐름과 종목 · 시총 TOP 10 의 더 보기와 같은 꼴: 위 구분선 · 굵은 14 · 화살표, 누를 때마다 10개씩 · 끝까지 펴면 접기).
# 폰 · 태블릿은 지금 그대로(5개 + 파란 `+ n개 더 보기`). 적용 때: 테마 renderNotable() 에 그대로
NOTABLE_PATCH = [
    ("var NT_SHOW = 5, ntDays = {};",
     "var NT_PC = !!(window.matchMedia && window.matchMedia('(min-width: 901px)').matches), NT_SHOW = NT_PC ? 4 : 5, ntDays = {};   /* PC 목업 — PC 는 4개 */"),
    ("    box.appendChild(head);\n    var rows = n.stocks || [];",
     "    box.appendChild(head);\n"
     "    if (NT_PC && (!HOME_MKT || market === HOME_MKT)) {   /* PC 목업 — 지수 정보 = 카드 제목 오른쪽 날짜 앞, 머리 줄은 뺌 */\n"
     "      head.hidden = true;\n"
     "      var ntT = document.querySelector('#notable-col > .report-title'), ntD = ntT && ntT.querySelector('.report-card-date');\n"
     "      if (ntT) { var old = ntT.querySelector('.nt-idx'); if (old) old.parentNode.removeChild(old);\n"
     "        var ix = el('span', 'nt-idx', (n.recent ? '' : '마지막 급락일 ' + ntMd(n.day) + ' · ') + n.index + ' ');\n"
     "        var iv = el('span', null, ntPct(n.index_ret)); iv.style.color = n.index_ret >= 0 ? '#d93025' : '#1a73e8'; ix.appendChild(iv);\n"
     "        ntT.insertBefore(ix, ntD || null); }\n"
     "    }\n"
     "    var rows = n.stocks || [];"),
    ("      var more = el('div', 'nt-more', ntLab());\n",
     "      var more = el('div', 'nt-more', ntLab());\n"
     "      if (NT_PC) {   /* PC 목업 — 시총 TOP 10 · 시장 흐름과 종목의 더 보기 버튼 꼴(카드 링크 <a> 안이라 div + role=button) */\n"
     "        ntLab = function () { var h = rows.length - ntN; return h > 0 ? '종목 ' + Math.min(10, h) + '개 더 보기' : '접기'; };\n"
     "        more = el('div', 'fold-btn nt-fold'); more.setAttribute('role', 'button'); more.setAttribute('tabindex', '0'); more.setAttribute('aria-expanded', 'false');\n"
     "        more.innerHTML = '<span></span><svg class=\"acc-chev\" viewBox=\"0 0 16 16\" width=\"16\" height=\"16\" aria-hidden=\"true\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M4 6l4 4 4-4\"/></svg>';\n"
     "        more.firstChild.textContent = ntLab();\n"
     "      }\n"),
    ("        more.setAttribute('data-open', ntN >= rows.length ? '1' : '0');\n        more.textContent = ntLab();",
     "        more.setAttribute('data-open', ntN >= rows.length ? '1' : '0');\n"
     "        if (NT_PC) { more.setAttribute('aria-expanded', String(ntN >= rows.length)); more.firstChild.textContent = ntLab(); } else more.textContent = ntLab();"),
]


def build(mkt, pv, view="home", dst=None, src=None, title=None):
    """미리보기(pv) → 시장 하나(mkt)의 PC 목업: 운영 머리 줄 · 메뉴로 바꾸고, 공개 자료를 진짜로 읽고, PC 규칙(CSS · JS)을 더한다.
    view = home(홈) · post(글 칸을 src 본문 목업 것으로) · list(글 목록)."""
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as f:
        idx = f.read()
    head = clean_blogger(re.search(r"<header class='navbar'>.*?</header>", idx, re.S).group(0))
    head = head.replace("expr:href='data:blog.homepageUrl'", "href='" + DST["us"] + "'", 1)
    head = head.replace("data-flag='us' href='/'", "data-flag='us' href='" + DST["us"] + "'" + (" aria-current='page'" if mkt == "us" else ""), 1)
    head = head.replace("data-flag='kr' href='/p/korea.html'", "data-flag='kr' href='" + DST["kr"] + "'" + (" aria-current='page'" if mkt == "kr" else ""), 1)
    theme_css = re.search(r"<b:skin version='1.0'><!\[CDATA\[(.*?)\]\]></b:skin>", idx, re.S).group(1)
    h, n1 = re.subn(r'<header class="navbar">.*?</header>', lambda m: head, pv, count=1, flags=re.S)
    h, n2 = re.subn(r'<body data-pv-view="home"', '<body data-pv-view="' + view + '"' + (' data-home-mkt="' + mkt + '"' if view == "home" else ''), h, count=1)
    assert n1 and n2 and FETCH in h, f"미리보기 구조가 다름 (머리 줄 {n1} · body {n2} · fetch {FETCH in h})"
    assert PV_VIEW in h, "미리보기 화면 고르기 코드가 바뀜 — PV_VIEW 를 다시 맞출 것"
    h = h.replace(PV_VIEW, "setView('" + view + "');   /* PC 목업 — 화면 고정(앞서 본 화면 기억 · 주소 #home 을 따르지 않게) */", 1)
    if src:   # 글 칸 = 본문 목업 것. 미리보기 글 칸은 <div id="pv-post"> 바로 안 한 덩어리(두 칸 들여 쓴 </div> 가 끝)
        a = h.index('<div id="pv-post">') + len('<div id="pv-post">')
        b = h.index("\n  </div>", a)
        shell = page_shell(src)
        h = h[:a] + "\n" + shell + h[b:]
    h = h.replace(FETCH, FETCH_REAL, 1)
    if mkt == "us" and view == "home":   # 공개 자료를 진짜로 읽는 줄보다 앞에
        h = h.replace(FETCH, FETCH + FAKE_US_FETCH, 1)
    assert WATCH_ROW in h, "테마 종목 줄 코드가 바뀜 — WATCH_ROW 를 다시 맞출 것"
    h = h.replace(WATCH_ROW, WATCH_ROW_VOL, 1)
    for old, new in NOTABLE_PATCH:
        assert h.count(old) == 1, "주목할 종목 코드가 바뀜 — NOTABLE_PATCH 를 다시 맞출 것: " + old[:40]
        h = h.replace(old, new, 1)
    h = retitle(h, title or TITLE[mkt])
    h = h.replace("</head>", "<style>" + theme_css + "</style><style>.pv-bar{display:none!important}" + PC_CSS + "</style></head>", 1)   # 운영 테마 CSS(메뉴 포함) 뒤에 PC 규칙
    # 검색 버튼 = 시장 전환 앞(운영 search.js 가 옮기는 자리) — 미리보기에는 search.js 가 없어 여기서
    mv = ('<script>(function(){function mv(){var q=document.querySelector(".menu-quick"),b=document.querySelector(".as-search-btn");if(q&&b&&b.parentNode!==q)q.insertBefore(b,q.firstChild);}'
          'if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",mv);else mv();})();</script>')
    h = h.replace("</body>", mv + "<script>" + PC_JS + "</script></body>", 1)
    with open(os.path.join(OUT, dst or DST[mkt]), "w", encoding="utf-8") as f:
        f.write(h)
    print("wrote", dst or DST[mkt])


if __name__ == "__main__":
    pv = preview()
    for k in DST:
        build(k, pv)
    for dst, mkt, view, src, title in PAGES:
        build(mkt, pv, view, dst, src, title)
