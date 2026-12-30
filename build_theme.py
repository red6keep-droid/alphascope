"""alphaflow-home.html (표준 미리보기) → index.html / preview.html 생성.

디자인 CSS/마크업/JS 의 단일 출처는 alphaflow-home.html 이다.
디자인을 바꿀 때는 그 파일만 고치고 이 스크립트를 다시 돌린다.

    python build_theme.py              # index.html   — 블로거에 올리는 테마 XML
    python build_theme.py --preview    # preview.html — 브라우저로 여는 디자인 확인용
    python build_theme.py --check      # 만들기만 하고 지금 index.html 과 대조 (다르면 종료 코드 1, 커밋 훅이 쓴다)

index.html 은 결과물이다 — 손으로 고치지 않는다. 고치면 원본과 어긋나 다시 만들 때 그 수정이 지워진다.

Blogger 전용 부분(위젯 선언, 뷰 분기, 글 보기·댓글 스타일)은 이 파일이 갖는다.
그 영역은 블로거에 올리기 전에는 눈으로 볼 수 없으므로, preview.html 이
같은 CSS 에 더미 콘텐츠를 채워 홈 / 목록 / 글 보기 세 화면을 보여준다.
네트워크 없이 동작하도록 시세·뉴스 fetch 는 고정 목업으로 가로챈다.
"""

import html as html_mod
import io
import os
import json
import re
import sys
import xml.etree.ElementTree as ET
from urllib.parse import quote

# Windows 기본 콘솔(cp949)은 em dash 같은 문자를 못 찍어 죽는다.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

SOURCE = "alphaflow-home.html"
# 검색 즉답 — 원본은 목업과 같은 파일. 고치면 이 스크립트를 다시 돌린다. 미리보기는 experiments/site-search/mock_search.py
SEARCH_CSS = "experiments/site-search/search.css"
SEARCH_JS = "experiments/site-search/search.js"
# PC 화면(901 이상) 배치 — 오른쪽 메뉴 · 본문 840 · 홈 두 칸 · 공유 버튼 제목 줄 등. 원본은 목업(experiments/home-split/mock_pc_sidebar.py)과 같은 파일, 테마 CSS · JS 맨 끝에 붙는다
PC_LAYOUT_CSS = "experiments/home-split/pc-layout.css"
PC_LAYOUT_JS = "experiments/home-split/pc-layout.js"
INVEST_BAR_JS = "experiments/my-stocks/invest_bar.js"   # 종목 페이지 아래 모의투자 줄
CAUSE_CARD_JS = "experiments/cause-records/cause_card.js"   # `왜 이런 움직임일까?` 카드의 탭 · 지난 거래일 · 팝업 머리
TARGET = "index.html"
PREVIEW_TARGET = "preview.html"

# ---------------------------------------------------------------- 표준 파일에서 추출


def extract(src):
    """표준 파일에서 CSS / 마크업 / JS 를 원본 그대로 뽑아낸다."""

    def one(pattern, label):
        m = re.search(pattern, src, re.S)
        if not m:
            sys.exit(f"[build_theme] {label} 를 찾을 수 없습니다. {SOURCE} 구조가 바뀌었나요?")
        return m.group(1)

    return {
        "css": one(r"<style>\n(.*?)\n</style>", "<style> 블록"),
        "js": one(r"<script>\n(.*?)\n</script>", "<script> 블록"),
        "navbar": one(r'(<header class="navbar">.*?</header>)', "navbar"),
        "dashboard": one(r'<main class="main-content">\n(.*?)\n</main>', "<main> 대시보드"),
        "footer": one(r"(<footer class=\"site-footer\">.*?</footer>)", "footer"),
    }


def to_xml_attrs(html):
    """Blogger 테마는 XML 이므로 속성 구분자를 작은따옴표로 바꾼다.

    (expr: 표현식 안에서 큰따옴표를 문자열 구분자로 쓰기 위함)
    """
    return re.sub(r'(\s[a-zA-Z-]+)="([^"]*)"', r"\1='\2'", html)


# ------------------------------------------------------- Blogger 전용 추가 스타일

BLOGGER_CSS = """
/* ==========================================================================
   Blogger — 최신 리포트 카드 목록
   ========================================================================== */

.reports { display: flex; flex-direction: column; gap: 16px; }
body.label-view .reports .section-title { margin-left: 10px; }   /* 글 목록 머리 제목 왼쪽 +10 (테마 JS 가 머리 줄 .pr-sticky 로 바꾸기 전 · 스크립트가 꺼진 화면) */
body.label-view .reports > .pr-sticky { margin: 0; }   /* 라벨 목록 머리 줄 — 아래 카드와 사이는 .reports gap */

.post-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 24px;
}

.post-card {
  display: flex;
  flex-direction: column;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;   /* 목록 페이지 통일(B안 — 줄마다 상자): 칼럼 · 증시 전망 목록 카드와 같은 12 */
  overflow: hidden;
  transition: box-shadow .18s ease, transform .18s ease;
}
.post-card:hover {
  box-shadow: 0 6px 24px rgba(15, 23, 42, .07);
  transform: translateY(-2px);
}


.post-card-body { display: flex; flex-direction: column; gap: 8px; padding: 18px 20px; }
.post-card-meta {
  display: flex; align-items: center; gap: 8px;
  font-family: var(--num);
  font-size: 14px;
  color: var(--gray-400);
}
.post-card-title {
  margin: 0;
  font-weight: 700;
  font-size: 18px;   /* 목록 카드 제목 18 (칼럼 목록 페이지와 같음) */
  line-height: 26px;
  letter-spacing: -.3px;
  color: var(--ink);
}
.post-card-title a:hover, .post-card-title a:active, .post-card-title a:focus-visible { color: #6D28D9; }   /* 목록 카드 제목 누를 때 = 보라(VIOLET) */
.post-card-snippet, .post-card-snippet p { margin: 0; font-size: 16px; line-height: 27px; color: var(--gray-500); }
/* 목록 카드 요약: 테마 JS가 홈 카드와 같은 2줄 요약(.report-columns)으로 바꾼다. 바꾸기 전 · 실패 시 블로거 기본 요약은 2줄에서 자른다 */
.post-card-snippet:not(.report-columns) { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; }

.blog-pager { display: flex; justify-content: center; gap: 12px; padding-top: 4px; }
/* 글 더 보기 = 기본 버튼(가이드라인 10절 — 흰 바탕 · 1px #111 · #111 굵은 글자 · 모서리 8 · 화살표 없음) */
.blog-pager a {
  padding: 9px 42px;
  background: #fff;
  border: 1px solid #111;
  border-radius: 8px;
  font-size: 14px;
  line-height: 20px;
  font-weight: 700;
  color: #111;
}
.blog-pager a:hover { background: #F8FAFC; color: #111; }

/* ==========================================================================
   Blogger — 글 보기
   ========================================================================== */

/* main-content 는 border-box 라 좌우 gutter 가 안쪽 폭을 그만큼 깎는다. gutter 를 더해 콘텐츠 폭이 정확히 --shell(980).
   홈 · 목록도 테마 .main-content 가 같은 식이라 이 줄은 글 보기용 중복 (지워도 같다) */
body.item-view .main-content { max-width: calc(var(--shell) + var(--gutter) * 2); }

.post-shell { width: 100%; max-width: var(--shell); margin: 0 auto; min-width: 0; }

.post-outer-container {
  padding: 40px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 16px;
}

.post-title {
  margin: 0 0 10px;
  font-weight: 700;
  font-size: 34px;
  line-height: 48px;   /* 홀짝 — 줄 높이 − 글자 = 짝수 */
  letter-spacing: -.6px;
  color: var(--ink);
}
.post-title a { color: inherit; }
.post-title, .post-card-title { word-break: keep-all; overflow-wrap: break-word; }   /* 글 제목 · 목록 카드 제목도 낱말 단위 줄바꿈 */
.post-title .title-logo { width: 32px; height: 32px; border-radius: 50%; margin-right: 5px; vertical-align: -5px; background: #F1F5F9; }   /* 엔비디아 리포트 제목 앞 티커 로고 */
.title-badge { display: inline-flex; align-items: center; justify-content: center; background: #E2E8F0; color: #334155; font-weight: 700; font-size: 13px; line-height: 1; }   /* 로고 핫링크 대신 티커 두 글자 배지 (운영지침 4-6) */
.post-card-title .title-logo { width: 24px; height: 24px; border-radius: 50%; margin-right: 5px; vertical-align: -5px; background: #F1F5F9; }   /* 목록 카드 제목 앞 로고 */
.post-card-title .title-badge { width: 24px; height: 24px; border-radius: 50%; margin-right: 5px; vertical-align: -5px; font-size: 11px; }
@media (max-width: 680px) { .post-title { --logo-size: 26px; } .post-title .title-logo { width: 26px; height: 26px; vertical-align: -4px; } .post-title .title-badge { font-size: 11px; } }
/* 글 제목 끝의 날짜는 16px, 볼드 없이 — 모든 리포트·모든 화면 폭. 테마 JS가 span.post-title-date 로 감싼다.
   날짜는 오른쪽 정렬 — 목록 카드는 제목 줄 오른쪽 끝, 좁으면 다음 줄 오른쪽 */
.post-title .post-title-date, .post-card-title .post-title-date { font-size: 16px; font-weight: 400; white-space: nowrap; }
.post-card-title a:has(.post-title-date) { display: flex; flex-wrap: wrap; align-items: baseline; column-gap: 8px; }
.post-card-title .post-title-date { margin-left: auto; }
.post-title .post-title-date { font-size: 14px; line-height: 20px; }   /* 제목 행간(49 · 37 · 33)을 물려받으면 홀짝이 어긋난다 */
.post-title-sub { font-size: 13px; line-height: 19px; font-weight: 400; letter-spacing: 0; color: #6B7280; white-space: nowrap; margin-left: 9px; }   /* 13/19 = 기준 상자 글씨와 같은 가장 작은 글씨 · 종목 제목 꼬리 `주가 실적 일정` — 숨기지 않고 작게만 · 14px = `넘겨 보기` 와 같게 */
/* 이름 ~ 꼬리 사이 = 띄어쓰기의 1.5배(실측 5.7 · 5.1 · 4.6px → 9 · 8 · 7px), 꼬리는 이름 줄의 세로 가운데. 칸이 flex 라 띄어쓰기는 접히고 여백만 남는다 */
.post-title-label:has(> .post-title-sub) { display: flex; flex-wrap: wrap; align-items: center; }
@media (max-width: 900px) { .post-title-sub { margin-left: 8px; } }
@media (max-width: 680px) { .post-title-sub { margin-left: 7px; } }
/* 공유 버튼이 없는 화면(초안 미리보기 · 목업)에서도 날짜는 제목 줄 오른쪽 끝 */
.post-title:has(> .post-title-date), .post-title a:has(> .post-title-date) { display: flex; flex-wrap: wrap; align-items: baseline; column-gap: 8px; }
.post-title > .post-title-date, .post-title a > .post-title-date { margin-left: auto; }   /* 글 보기 제목 옆 날짜 = 홈 리포트 제목 옆 날짜(.report-card-date) 14px */
/* 글 보기 제목: 날짜 줄 오른쪽 끝에 공유 아이콘 버튼 — 테마 JS가 날짜 + 버튼을 .post-title-meta 로 묶는다.
   날짜 · 버튼 둘 다 오른쪽 끝 — 제목과 같은 줄에 들어가면 그 줄 오른쪽, 모자라면 다음 줄 오른쪽 */
.post-title:has(.post-title-meta) { display: flex; flex-wrap: nowrap; align-items: center; column-gap: 8px; }   /* 한 줄 고정 — 긴 제목은 글자 칸 안에서 줄바꿈, 공유 버튼은 오른쪽 끝 */
.post-title-text { flex: 1 1 auto; min-width: 0; display: flex; align-items: flex-start; gap: 5px; }   /* 로고(왼쪽 따로) + 글자 칸 — 줄바꿈된 둘째 줄은 로고 아래가 아니라 첫 글자 선에 맞는다 */
.post-title-label { flex: 1 1 auto; min-width: 0; }
.post-title-text .title-logo { flex: none; margin-right: 0; vertical-align: top; margin-top: calc((1lh - var(--logo-size, 32px)) / 2); }   /* 로고는 첫 줄 글자 높이의 가운데에 — 가운데 정렬 아님 */
.post-title-text .title-badge { line-height: inherit; }   /* 글자 배지(한국 종목 · ETF `T`)는 line-height:1 이라 1lh 가 배지 글자 크기가 되어 위로 뜬다 → 제목 줄 높이를 물려받아 첫 줄 가운데 */
.post-title-meta { flex: none; margin-left: auto; display: flex; align-items: center; justify-content: flex-end; gap: 8px; letter-spacing: 0; }
.post-title-meta .title-share { margin-left: 0; }
.title-share { flex: none; display: inline-flex; align-items: center; justify-content: center; width: 32px; height: 32px; margin-left: auto; padding: 0;
  background: #fff; border: 1px solid #E2E8F0; border-radius: 8px; color: #111; cursor: pointer; }
.title-share:hover { border-color: #111; }
/* 공유 팝업 (툴팁 팝업과 같은 상자) — 플랫폼 버튼은 왼쪽부터 한 줄로, 넘치면 다음 줄 */
.share-pop .share-buttons { justify-content: flex-start !important; }
/* 링크 복사 강조: 맨 위 한 줄 가득 · 높이 48 · 16 굵게 · 흰 바탕 · 진한 테두리 */
.share-pop .share-buttons li.share-main { flex: 1 0 100%; }
.share-pop .share-buttons li.share-main .sharing-platform-button { display: flex; width: 100%; justify-content: center; gap: 8px; padding: 11px 16px; font-size: 16px; line-height: 24px; background: #fff; border-color: #B5BAC0; color: #111; }
.share-pop .share-buttons { display: grid !important; grid-template-columns: repeat(4, 1fr); gap: 8px; }   /* 채널 = 링크 복사 아래 4칸 격자, 칸 = 로고 22 위 · 이름 12 보통 아래 */
.share-pop .share-buttons li.share-main { grid-column: 1 / -1; }
.share-pop .share-buttons li:not(.share-main) { min-width: 0; }
.share-pop .share-buttons li:not(.share-main) .sharing-platform-button { display: flex; flex-direction: column; width: 100%; justify-content: center; gap: 4px; padding: 10px 4px 8px; font-size: 12px; line-height: 18px; font-weight: 400; }
.share-pop .share-buttons li:not(.share-main) svg { width: 22px !important; height: 22px !important; }
.post-timestamp { display: none !important; }
/* 글 보기: 첫 제목 위 여백 10 + 12 */
body.item-view .main-content, body.item-view.no-dashboard .main-content { padding-top: 25px; }   /* 상세 제목 줄 위 여백 −5 */
/* 글 제목 위 보이는 여백 30px. 행간 반쪽만큼 뺀 값 */
body.item-view .post-outer-container { padding-top: 13px; }

/* 리포트 본문은 인라인 스타일을 갖고 있어 컨테이너만 잡아준다 */
.post-body { font-size: 19px; line-height: 35px; color: #333; overflow-wrap: anywhere; word-break: keep-all; }   /* 줄바꿈은 낱말(띄어쓰기) 단위 — 한 글자씩 떨어지지 않게. 한 낱말이 줄보다 길 때만 글자 사이에서 끊는다 */   /* 행간 px 정수 — 리포트 본문과 같은 34px */
/* 데일리 문단: PC 는 문장마다 한 줄(data-sent 블록), 모바일은 문장이 이어 흐른다(아래 @media) — 좁은 화면에서 "니다." 만 남는 고아 줄 방지.
   keep-all 로 단어 중간에서 끊지 않고, text-wrap: pretty 로 마지막 줄이 너무 짧지 않게 (지원 브라우저만) */
.post-body [data-para] { word-break: keep-all; text-wrap: pretty; }
.post-body [data-sent] { display: block; }
.post-body img { max-width: 100%; height: auto; border-radius: 12px; }
.post-body table { width: 100%; border-collapse: collapse; }
/* 셀에 nowrap 이 있는 표(리포트 본문)는 글 폭을 밀어내지 않고 표 안에서만 가로 스크롤한다 */
.post-body table { display: block; max-width: 100%; overflow-x: auto; }
/* 표 칸은 글자 중간에서 끊지 않는다 — 좁은 화면에서 칸을 쥐어짜지 말고 표가 옆으로 넘쳐 스크롤되게 */
.post-body td, .post-body th { word-break: keep-all; overflow-wrap: normal; }
/* 아코디언 (리포트 details[data-acc]): 기본 삼각형 숨기고 화살표 아이콘을 펼치면 위로 */
.post-body details[data-acc] > summary::-webkit-details-marker { display: none; }
.post-body details[data-acc][open] > summary .acc-chev { transform: rotate(180deg); }
/* 가격 정보 강조 카드 펼침 = 가격 범위 (1년)가 카드 안으로 이어진다 — 머리 줄 아래 모서리를 편다 */
.post-body details[data-acc][open] > summary:has(+ [data-in-card]) > span:first-child { border-bottom-left-radius: 0 !important; border-bottom-right-radius: 0 !important; border-bottom-color: transparent !important; }   /* 머리 아래 선은 펼침 맨 위에 좌우 12px 안쪽으로 그린다 */
/* 카드 안 펼침: 테마 JS가 펼친 줄을 버튼 위로 옮기고 글자를 '접기'로 — .is-open 이면 화살표 위로 */
.post-body details[data-fold] > summary::-webkit-details-marker { display: none; }
.post-body details[data-fold].is-open > summary .acc-chev { transform: rotate(180deg); }
.post-body [data-fold-more][hidden] { display: none !important; }
.post-body [data-fold-more] [data-fold-off] { display: none !important; }   /* 펼친 줄 중 아직 안 연 줄 — 10줄씩 */
/* 툴팁 (리포트 [data-tip]) → 팝업창. ? 아이콘을 누르면(PC 클릭 · 폰 탭 · Enter) 화면 가운데 창이 뜬다.
   테마 JS가 .rt-pop 을 만든다. 닫기: × 버튼 · 바깥 누르기 · Esc. 줄바꿈(&#10;)은 창 안에서 줄을 바꾼다 */
.post-body [data-tip] { outline: none; cursor: pointer; }
.post-body [data-tip]:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; border-radius: 50%; }
.rt-pop { position: fixed; inset: 0; z-index: 1000; display: flex; align-items: center; justify-content: center; padding: 16px; background: transparent; }
.rt-pop::before, .as-search-layer::before { content: ""; position: fixed; top: -100px; right: 0; bottom: -100px; left: 0; z-index: -1; background: rgba(15,23,42,.45); pointer-events: none; }   /* 가림막 = 화면보다 위아래 100 더 — 폰 브라우저 아래 주소 줄 · 도구 줄 자리까지 덮는다. 누르면 팝업 바깥(.rt-pop) 누르기로 닫힌다 */
html.pop-lock, html.pop-lock body { overflow: hidden !important; }   /* 팝업이 열린 동안 뒤 본문이 스크롤되지 않게 */
.rt-pop[hidden] { display: none; }
.rt-pop-box { position: relative; display: flex; flex-direction: column; width: 100%; max-width: 520px; max-height: 80vh; overflow: hidden; padding: 0; background: #fff; border-radius: 12px; box-shadow: 0 12px 40px rgba(0,0,0,.25); }
/* 팝업 제목 · 닫기는 위에 고정, 내용만 스크롤 */
.rt-pop-head { position: relative; flex: none; padding: 20px 60px 12px 20px; }
.rt-pop-head::after { content: ""; position: absolute; left: 20px; right: 12px; bottom: 0; border-bottom: 1px solid #E2E8F0; }   /* 제목 아래 가로 구분선 = 카드 테두리 색. 폭은 제목 왼쪽 선(20px) ~ 닫기 버튼 오른쪽 선(12px)까지 */
.rt-pop-body, .share-pop-body { flex: 1 1 auto; min-height: 0; overflow-y: auto; padding: 12px 20px 22px; }
.rt-pop-title { margin: 0; font-size: 19px; font-weight: 700; line-height: 25px; color: #111; word-break: keep-all; overflow-wrap: anywhere; }   /* 줄바꿈 = 띄어쓰기 기준 */
.rt-pop-body { overscroll-behavior: contain; font-size: 19px; font-weight: 400; line-height: 28px; color: #333; word-break: keep-all; }   /* 팝업 글 = 이슈 날짜 팝업과 같은 19/28, 폰도 같다 */
/* 툴팁 내용 행간 = 본문 35px. 팝업 글머리표: 점 칸(3px, 첫 줄 가운데 = (34 − 3) / 2 → 15px)과 글 칸을 나눠 둘째 줄이 점 아래로 들어가지 않게 */
.rt-pop-li { display: flex; align-items: flex-start; gap: 7px; margin: 21px 0 11px; padding-left: 7px; }   /* 줄 사이 보이는 간격 = 이슈 날짜 팝업(행간 28 · 여백 21)과 같게 — 행간 35 라 여백 14 · 들여쓰기 7 */   /* 팝업 글머리표 들여쓰기 8px */   /* 글머리표 사이 +6 */
.rt-pop-dot { flex: none; width: 3px; height: 3px; margin-top: 12px; border-radius: 50%; background: #111; }   /* 행간 28 가운데 · 점 색 #111 = 다른 팝업과 같게 */
.rt-pop-li > span:last-child { min-width: 0; }
.rt-pop-p.has-label:not(:first-child), .rt-pop-li + .rt-pop-p { margin-top: 21px; }   /* 묶음 사이 21 = 이슈 날짜 팝업 기사 사이 */
.rt-pop-body > .rt-pop-p:first-child, .rt-pop-body > .rt-pop-li:first-child { margin-top: 14px; }   /* 툴팁 내용 시작 = 구분선 아래 26(위 12 + 14), 이슈 날짜 팝업과 같다 */
.share-pop .share-buttons { margin-top: 14px; }   /* 공유 · 계정 내용 시작 = 구분선 아래 26 (위 12 + 14), 이슈 날짜 팝업 기준 */
.as-acct .rt-pop-body > :first-child { margin-top: 14px; }   /* 용어 묶음 사이 · 글머리표 뒤 문단 띄움 */
.rt-pop-p b { color: #111; }
.rt-pop-src { margin-top: 14px; padding-top: 10px; border-top: 1px solid #E2E8F0; font-size: 13px; line-height: 19px; color: #6B7280; }   /* 팝업 맨 아래 작은 글자 = 원문 보기 링크와 같은 13/19 #6B7280 */   /* 툴팁 맨 아래 데이터 출처 한 줄 — 매번 같은 말이라 작은 회색 */
/* 기사 번역 안내 — 기사 제목은 원문, 옆 '번역 방법' 14px 회색 밑줄 글자 버튼. 누르면 브라우저 번역법 팝업(툴팁 팝업과 같은 상자). 구글 번역 주소로 여는 방식은 한국에서 막혀 있어 쓰지 않는다 */
/* 뉴스 팝업 — 툴팁 팝업 상자 그대로, 글만 16px · 행간 26. 분야 칩은 눌린 것만 검정 */
.news-pop-body { font-size: 16px; line-height: 26px; }
.news-pop .rt-pop-box { position: relative; }
.news-pop .pop-shade { position: absolute; left: 0; right: 0; height: 14px; pointer-events: none; background: radial-gradient(farthest-side at 50% 100%, rgba(15,23,42,.18), rgba(15,23,42,0)); }
.news-pop .pop-shade[hidden], .news-pop .pop-more[hidden] { display: none; }
.news-pop .pop-more { flex: none; display: flex; align-items: center; justify-content: center; gap: 2px; padding: 16px 0 22px; font-size: 13px; line-height: 18px; color: #848B97; }   /* 팝업 아래 안내 = 그래프 `넘겨 보기` 와 같은 13 · 그보다 조금 진한 회색, 영역 높이 56 */
.news-pop .pop-more svg { width: 16px; height: 16px; display: block; position: relative; top: 1px; }   /* 아래 화살표 16 — 글자와 세로 가운데에서 1 아래 */
.news-pop.is-scrolled .rt-pop-head::after { display: block !important; }   /* 팝업 안을 내리면 제목 아래 선 — 맨 위에서 선을 뺀 화면(Newfact 브리핑)도 */
body:has([data-krfacts]) .news-pop .rt-pop-head::after { right: 30px; }   /* Newfact 브리핑 = 선 폭 = 내용 폭(왼쪽 30 · 오른쪽 30) */
.post-body [data-news-chips] { scrollbar-width: none; }
.post-body [data-news-chips]::-webkit-scrollbar { display: none; }
.post-body [data-chip][aria-pressed="true"] { color: #111 !important; font-weight: 700 !important; box-shadow: inset 0 0 0 1px #111; }   /* !important — 버튼 인라인 font:inherit 이 굵기를 덮지 않게 */   /* 분야 탭 선택 = 홈 테마 종목 묶음 탭과 같게: 굵은 검정 + 1px 검정 외곽선 */
.post-body [data-news-more] .acc-chev { transition: transform .2s; }
/* 그래프 확대 팝업 — 전체 화면 어두운 배경, 위 제목 줄 + 닫기, 가운데 가로 스크롤 그림, 아래 안내. 가이드 8절 */
.img-pop { position: fixed; inset: 0; z-index: 1000; display: flex; flex-direction: column; background: rgba(15,23,42,.92); cursor: pointer; }   /* cursor:pointer — 아이폰은 누를 수 있는 모양이 없는 요소의 탭을 click 으로 올리지 않아 바깥 탭이 두 번째에야 닫혔다 */
.img-pop-scroll img { cursor: default; }
/* 그래프 등장 모션 — 글 화면을 내려 그래프가 보일 때 한 번. .gm = 준비(스크립트가 붙임), .in = 화면에 들어옴, 끝나면 스크립트가 둘 다 뗀다.
   스크립트가 안 돌면 클래스가 없어 그래프는 그대로 보인다. 기준 길이 0.9초 */
.post-body .gm .m-up, .post-body .gm .m-dn { transform: scaleY(0); }
.post-body .gm .m-up { transform-origin: 50% 100%; }
.post-body .gm .m-dn { transform-origin: 50% 0; }
.post-body .gm.in .m-up, .post-body .gm.in .m-dn { transform: none; transition: transform .9s cubic-bezier(.22,.9,.3,1) var(--t, 0ms); }
.post-body .gm .m-lbl { opacity: 0; }
.post-body .gm.in .m-lbl { opacity: 1; transition: opacity .2s linear calc(var(--t, 0ms) + .54s); }
.post-body .gm .m-line { stroke-dasharray: var(--len, 99999); stroke-dashoffset: var(--off, 99999); }
.post-body .gm.in .m-line { stroke-dashoffset: 0; transition: stroke-dashoffset 1.35s ease-out; }
.post-body .gm .m-dot { opacity: 0; }
.post-body .gm.in .m-dot { opacity: 1; transition: opacity .16s linear calc(var(--f, 1) * 1.2s); }
.post-body .gm .m-slide { translate: var(--dx, -40px) 0; }
.post-body .gm.in .m-slide { translate: 0 0; transition: translate 1.08s cubic-bezier(.22,.9,.3,1); }
.post-body .gm .m-fill { transform: scaleX(0); transform-origin: 0 50%; }
.post-body .gm.in .m-fill { transform: none; transition: transform 1.08s cubic-bezier(.22,.9,.3,1) var(--t, 0ms); }
.post-body .gm .m-wipe { clip-path: inset(0 100% 0 0 round 6px); }
.post-body .gm.in .m-wipe { clip-path: inset(0 0 0 0 round 6px); transition: clip-path 1.08s cubic-bezier(.22,.9,.3,1); }
.post-body .gm .m-needle { transform-box: view-box; transform-origin: var(--ox) var(--oy); transform: rotate(var(--rot, 0deg)); }
.post-body .gm.in .m-needle { transform: rotate(0deg); transition: transform 1.26s cubic-bezier(.3,1.25,.5,1); }
/* 인물 발언 — 추이 탭 인물 목록 · 인물 상세. 줄 눌림 표시, 상세 맨 위 '목록으로' 버튼 */
.post-body [data-person].is-pressed, .post-body [data-person]:active { background-color: #EEF2F7; }
/* 인물 발언 고정 머리: 글 제목을 네모 화살표와 함께 헤더 바로 아래 붙인다(top 은 JS 가 헤더 높이로), 아래 구분선, 본문만 스크롤.
   목록 화면 = 글 제목 · 화살표는 글 목록, 인물 화면 = 이름 · 직함 · 화살표는 목록으로. 글자 크기는 글 제목(.post-title) 그대로 */
/* 외부 링크 표시. 새 창 링크(target=_blank)의 글자 끝에 자동으로 붙는다.
   그림 링크(확대) · 이미 아이콘이 든 링크 · 굵은 제목 링크는 제외. 색은 링크 글자색을 따라가되 연하게 */
.post-body a[target="_blank"]:not([data-zoom]):not([style*="font-weight:700"]):not(:has(img, svg))::after {
  content: ""; display: inline-block; width: 11px; height: 11px; margin-left: 1px; vertical-align: 0; background: currentColor; opacity: .45;
  -webkit-mask: url("data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='none' stroke='black' stroke-width='1.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4.5 11.5 11.5 4.5'/%3E%3Cpath d='M6 4.5h5.5V10'/%3E%3C/svg%3E") center / contain no-repeat; mask: url("data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='none' stroke='black' stroke-width='1.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4.500 11.500 11.500 4.500'/%3E%3Cpath d='M6 4.500h5.500V10'/%3E%3C/svg%3E") center / contain no-repeat;
}
/* 글 보기: 제목 오른쪽 날짜는 숨긴다 — 날짜는 요약글 맨 앞. 글 제목 자체(검색 결과 · 목록 · 탭 이름)에는 날짜가 그대로 있다 */
body.item-view .post-title .post-title-date { display: none; }
body.item-view .navbar { position: static; }
/* 상세 페이지(폰 680px 이하) = 로고 줄 없음, 메뉴 버튼은 제목 줄 공유 버튼 뒤, 공유 버튼 36 = 메뉴 · 뒤로 버튼과 같은 상자.
   body.detail-nav 는 테마 JS 가 폰 폭 + 고정 제목 줄일 때만 붙인다 */
@media (max-width: 680px) { body.item-view .title-share { width: 36px; height: 36px; } }
/* 종목 페이지 공유 버튼 = 제목 아래 회색 기준 상자 오른쪽 — 31 상자 · 아이콘 19, 위아래 −6 · 오른쪽 −6 이라 상자(위아래 10 + 글 19 = 39) 높이는 그대로, 상자 세로 가운데 */
body.item-view .post-body [data-report-stamp].has-share .title-share { width: 31px; height: 31px; margin: -6px -6px -6px auto; align-self: center; }
body.item-view .post-body [data-report-stamp].has-share .title-share svg { width: 19px; height: 19px; }
body.item-view .post-title-meta .post-title-basis { font-size: 13px; line-height: 19px; font-weight: 400; letter-spacing: 0; color: #6B7280; white-space: nowrap; }   /* 시황 해설 기준 날짜 = 제목 줄 오른쪽 · 공유 버튼 앞, 13/19 = 기준 상자 글씨 */
body.detail-nav .navbar { display: none; }
/* 폰 상세 페이지를 여는 동안(html.nf-head-wait = 맨 앞 스크립트가 붙이고, 제목 줄이 다 만들어지면 뗀다) — 로고 줄을 처음부터 숨기고
   제목을 완성된 제목 줄(.pr-sticky 61)과 같은 크기 · 자리로 잡아 본문이 밀리지 않게 한다. 위아래 여백 = .pr-sticky 와 같게(기본 −10 · 14, 탭 글 −26 · 0) */
@media (max-width: 680px) {
  html.nf-head-wait .navbar { display: none; }
  html.nf-head-wait .post > .post-title { display: block; box-sizing: border-box; height: 61px; margin: -10px 0 14px; padding: 14px 0 15px 48px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  html.nf-head-wait .post:has([data-headline]) > .post-title { margin-bottom: 0; }
  html.nf-head-wait .post:has(h2[data-tab], [data-report-stamp]) > .post-title { margin-top: -26px; margin-bottom: 0; }   /* 기준 상자(data-report-stamp)가 있는 글 = 탭 글 — 탭 제목보다 먼저 온다 */
  /* 봉차트 자리 = 폰에서 다 그린 높이(본문 인라인 300 은 모자라 그릴 때 아래가 밀린다). 지수는 거래량이 다음 줄로 내려가 21 더 높다.
     차트가 style 을 고쳐 쓰면 `min-height: 300px`(띄어쓰기)가 되므로 두 꼴을 다 잡는다. 전체 화면은 0px 이라 걸리지 않는다 */
  .post-body [data-candle]:is([style*='min-height:300px'], [style*='min-height: 300px']) { min-height: 342px !important; }
  .post-body [data-candle]:is([data-candle*='"name":"코스피"'], [data-candle*='P 500","dec"']):is([style*='min-height:300px'], [style*='min-height: 300px']) { min-height: 363px !important; }
}
body.detail-nav .pr-sticky .nav-toggle { display: flex; align-items: center; justify-content: center; width: 36px; height: 36px; flex: none; padding: 0; background: #fff; border: 1px solid var(--border-strong); border-radius: 8px; color: var(--gray-600); }   /* 글 보기: 로고 줄은 스크롤되어 사라지고 제목 줄(.pr-sticky)만 맨 위에 고정 */
.pr-sticky { position: sticky; top: 0; z-index: 40; display: flex; align-items: center; gap: 12px; margin: 0 0 14px; padding: 4px 0 12px; background: var(--surface, #fff); border-bottom: 1px solid transparent; }
.pr-sticky .post-title { margin: 0; min-width: 0; }
.nf-title { display: inline-flex; align-items: center; gap: 8px; }
.post-title:has(.nf-title) .post-title-text, .post-title:has(.nf-title) .post-title-label { display: flex; align-items: center; line-height: 22px; }   /* 로고 · 주요 기사 · 오른쪽 11.23 기사를 한 가로선에 — 제목 줄 행간(48)이 로고 칸을 아래로 밀지 않게 */
@media (min-width: 681px) { .post-title:has(.nf-title) .post-title-text, .post-title:has(.nf-title) .post-title-label { line-height: 28px; } }
.nf-title-logo { width: 122px; height: 28px; flex: none; display: block; }   /* Newfact 주요 기사 제목 줄 로고 = 머리 줄 로고 144 × 33 의 85% */
.nf-title-sub { display: inline-flex; align-items: center; gap: 8px; font-size: 13px; line-height: 19px; font-weight: 400; letter-spacing: 0; color: #6B7280; white-space: nowrap; }
.nf-title-sub::before { content: ''; width: 1px; height: 13px; background: #CBD5E1; }   /* 로고 | 주요 기사 — 사이 막대 */
@media (max-width: 680px) { .nf-title-logo { width: 96px; height: 22px; } }   /* 폰 113 × 26 의 85% */
.pr-sticky .post-title .pr-role { margin-left: 10px; font-size: 16px; line-height: 24px; font-weight: 400; letter-spacing: 0; color: #7A7A7A; white-space: nowrap; }
.pr-back { display: inline-flex; flex: none; align-items: center; justify-content: center; width: 36px; height: 36px; padding: 0; background: #fff; border: 1px solid #E2E8F0; border-radius: 8px; color: #111 !important; cursor: pointer; text-decoration: none; }   /* 네모 박스 안 화살표 — 공식 접기 버튼과 같은 상자 */
.pr-back svg { width: 20px; height: 20px; }
.pr-sticky .post-title { display: flex; align-items: center; }
.pr-sticky .post-title { flex: 1 1 auto; }   /* 날짜가 든 제목도 날짜는 오른쪽 끝 — 가이드라인 3-1 */
.pr-sticky .post-title .post-title-date, .pr-sticky .post-title .post-title-meta { margin-left: auto; }
.pr-sticky .post-title .post-title-asof { flex: none; font-family: var(--num); font-size: 14px; line-height: 20px; font-weight: 400; letter-spacing: 0; color: #7A7A7A; white-space: nowrap; }   /* 머리 줄 `11.22 아침` = 본문 data-head-date(Hot Issue · 증시 전망) — 공유 버튼 앞, 홈 카드 날짜와 같은 말 */
.pr-sticky .post-title > .post-title-asof { margin-left: auto; }
.pr-sticky .post-title .pr-photo { flex: none; width: 36px; height: 36px; margin-right: 10px; border-radius: 50%; object-fit: cover; background: #F1F5F9; border: 1px solid #E2E8F0; }   /* 상세 제목 앞 공직자 얼굴 */
@media (max-width: 680px) { .pr-sticky { background: var(--bg); padding-top: 12px; margin-top: -10px; }   /* 위 여백 12 = 아래와 같게(내려서 맨 위에 붙어도 버튼이 화면 끝에 닿지 않게) · margin -10 = 처음 화면 제목 위치는 그대로 */
  .pr-sticky .post-title .pr-role { font-size: 14px; line-height: 20px; margin-left: 8px; }
  body.item-view .post:has(.rt-tabs-wrap) > .pr-sticky { margin-top: -26px; margin-bottom: 0; } }   /* 탭 화면(1단 탭 있는 글): 처음 위치 = 내려서 붙은 위치 — 제목 줄은 맨 위(본문 위 여백 26 을 끌어올림) · 탭 줄은 제목 줄 바로 밑 */
/* 고정 제목 줄 아래 선 = 모든 상세 페이지 · 모든 화면 폭 같은 규칙: 맨 위에서는 없고, 내리면(html.nf-scrolled = 테마 JS) 나온다.
   선은 border-image 로만 그린다 — 글마다 넣은 border-bottom 덮어쓰기(칼럼 · 기사 · 시황 · 댓글 배너)와 상관없이 같은 자리 · 같은 색 1px #E2E8F0.
   흰 면과 선은 화면 양 끝까지(outset 100vmax) — 넓은 화면의 글 카드 여백 · 테두리까지 덮어 아래 글이 비치지 않게. outset 은 칸 크기 · 가로 스크롤에 들어가지 않는다.
   탭 줄(2px #eee)도 늘 같은 방식으로 끝까지 */
/* 맨 위에서도 같은 크기(outset 100vmax)의 투명 border-image 를 둔다 — 아이폰 사파리(홈 화면 앱)는 border-image 가 나중에 생기면 그리는 범위를 다시 재지 않아
   글 폭에서 잘랐다(탭을 눌러 다시 배치해야 끝까지). 처음부터 같은 범위로 두고 내릴 때는 색만 바꾼다 */
.pr-sticky { border-image: linear-gradient(transparent, transparent) fill 0 / 0 / 0 100vmax; }
html.nf-scrolled .pr-sticky { border-image: linear-gradient(to top, #E2E8F0 1px, var(--surface, #fff) 1px) fill 0 / 0 / 0 100vmax; }
/* 아이폰 사파리는 선 스타일이 없는 칸의 border-image 를 그리지 않는다 — 제목 줄은 아래 1px 투명 선을 늘 두고(글마다 넣은 border-bottom:0 보다 앞서게),
   탭 줄은 위 여백 12 중 1 을 투명 선으로 바꿔 높이는 그대로 */
.pr-sticky { border-bottom: 1px solid transparent !important; }   /* 색도 투명 고정 — border-bottom:0 은 색을 글자색으로 되돌린다. 보이는 선은 위 border-image 만 */
html .post-body .rt-tabs-wrap { padding-top: 11px; border-top: 1px solid transparent; }   /* 아래 기본 규칙(위 여백 12)보다 앞서게 html 붙임 */
.post-body .rt-tabs-wrap { border-image: linear-gradient(to top, #eee 2px, var(--bg) 2px) fill 0 / 0 / 0 100vmax; }
/* 탭 줄 선은 평소 글 폭까지, 화면 위에 붙었을 때(data-stuck, JS)만 화면 끝까지 — 아이폰 사파리 때문에 border-image 범위는 그대로 두고 색만 투명으로 */
.post-body .rt-tabs-wrap:not([data-stuck]) { border-image: linear-gradient(transparent, transparent) fill 0 / 0 / 0 100vmax; background-image: linear-gradient(#eee, #eee); background-repeat: no-repeat; background-size: 100% 2px; background-position: left bottom; }
@media (max-width: 680px) { html.nf-scrolled .pr-sticky { border-image: linear-gradient(to top, #E2E8F0 1px, var(--bg) 1px) fill 0 / 0 / 0 100vmax; } }
.img-pop[hidden] { display: none; }
.img-pop-head { position: relative; flex: none; display: flex; align-items: center; min-height: 56px; padding: 12px 60px 12px 16px; color: #fff; }
.img-pop-title { font-size: 16px; line-height: 24px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.img-pop .rt-pop-close { top: 8px; width: 40px; height: 40px; line-height: 36px; touch-action: manipulation; }   /* 손가락 크기 — 폰에서 한 번에 닫히게 */
.img-pop-scroll { flex: 1 1 auto; min-height: 0; display: flex; align-items: center; overflow-x: auto; overflow-y: hidden; -webkit-overflow-scrolling: touch; padding: 0 16px; }
.img-pop-scroll img { display: block; flex: none; max-width: none; height: auto; border-radius: 8px; background: #fff; }
.img-pop-hint { flex: none; padding: 10px 16px calc(12px + env(safe-area-inset-bottom)); font-size: 14px; line-height: 20px; color: rgba(255,255,255,.8); text-align: center; }
.rt-pop-close { position: absolute; top: 12px; right: 12px; display: flex; align-items: center; justify-content: center; width: 32px; height: 32px; padding: 0; border: 1px solid #E2E8F0; border-radius: 8px; background: #fff; color: #111; font-size: 0; cursor: pointer; }
.rt-pop-close::before { content: ""; width: 14px; height: 14px; background: currentColor; -webkit-mask: url("data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 14 14' fill='none' stroke='black' stroke-width='2' stroke-linecap='round'%3E%3Cpath d='M3 3l8 8M11 3l-8 8'/%3E%3C/svg%3E") center / contain no-repeat; mask: url("data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 14 14' fill='none' stroke='black' stroke-width='2' stroke-linecap='round'%3E%3Cpath d='M3 3l8 8M11 3l-8 8'/%3E%3C/svg%3E") center / contain no-repeat; }
.rt-pop-close:hover { border-color: #111; }   /* 닫기 = 테두리 네모 32 · #E2E8F0 · 모서리 8 · 흰 바탕 · #111 × 선 2 — 모든 닫기 통일. 글자 × 는 font-size 0 으로 숨기고 그림만 */
/* 리포트 탭 (엔비디아 글 보기, 가이드라인 11절): 상단 탭은 액센트 빨강 밑줄 4px(탭 폭 90%), 서브탭은 밑줄형 14px 회색 */
.post-body .rt-tabs { display: flex; gap: 7px; overflow-x: auto; scrollbar-width: none; margin: 12px 0 14px; box-shadow: inset 0 -2px 0 #eee; }   /* 회색 선 = 안쪽 바닥 그림자 — border 면 넘치는 상자(overflow-x)라 선택 밑줄이 선 위로 못 겹친다 */
.post-body .rt-tabs::-webkit-scrollbar { display: none; }
/* 탭이 폭을 넘으면 가로로 넘겨 본다 — 넘길 것이 남은 쪽에 흐린 그림자 32px */
/* 탭 줄 위 고정 — top = 제목 줄(.pr-sticky) 높이, JS 가 정수 px 로 넣는다.
   위 여백 12 는 고정 띠 안(padding)으로 옮겨 붙었을 때 제목 줄과 띄우고, 아래 14 는 밑줄 밖(margin)이라 고정 띠는 밑줄에서 끝난다 */
.post-body .rt-tabs-wrap { position: sticky; top: 0; z-index: 30; padding-top: 12px; margin-bottom: 14px; background: var(--bg, #fff); }
.post-body .rt-tabs-wrap > .rt-tabs { margin: 0; }
/* 전망 카드 호재 · 리스크 줄로 찾아간 기사 줄 — 연한 노랑 강조 3초 */
.post-body .goto-flash { animation: goto-flash 3s ease-out; border-radius: 6px; }
@keyframes goto-flash { 0%, 30% { background: #FEF3C7; } 100% { background: transparent; } }
.post-body .rt-tabs-wrap::before, .post-body .rt-tabs-wrap::after { content: ""; position: absolute; top: 12px; bottom: 2px; width: 32px; pointer-events: none; opacity: 0; transition: opacity .15s; }
.post-body .rt-tabs-wrap::before { left: 0; background: linear-gradient(to right, var(--bg), rgba(255,255,255,0)); }
.post-body .rt-tabs-wrap::after { right: 0; background: linear-gradient(to left, var(--bg), rgba(255,255,255,0)); }
.post-body .rt-tabs-wrap[data-more*="l"]::before, .post-body .rt-tabs-wrap[data-more*="r"]::after { opacity: 1; }
/* 탭 이름 사이 간격 — 탭 33, 서브탭 24, 전환 32, 하위탭 22 */
.post-body .rt-tab { flex: none; padding: 8px 13px; font: inherit; font-size: 18px; line-height: 24px; font-weight: 700; color: #6B7280; border: 0; background: none; border-bottom: 4px solid transparent; position: relative; white-space: nowrap; cursor: pointer; }   /* 탭 18px */
.post-body .rt-tab[aria-selected="true"] { color: var(--accent); }
.post-body .rt-tab[aria-selected="true"]::after { content: ""; position: absolute; left: 5%; right: 5%; bottom: -4px; height: 4px; background: var(--accent); }   /* 선택 밑줄 4px · 회색 선과 아래 끝 맞춤 · 길이 = 탭 폭 90% */
.post-body .rt-panel[hidden] { display: none; }
.post-body .rt-sub { display: flex; align-items: center; gap: 2px; overflow-x: auto; scrollbar-width: none; margin: 0 0 12px; border-bottom: 1px solid #E2E8F0; }
.post-body .rt-sub[data-mid] { margin: 20px 0 22px; }   /* 중간 서브탭(앞에 보이는 내용이 있을 때) = 위 +20 · 아래 +10 */
.post-body .rt-subtab { flex: none; padding: 6px 11px; font: inherit; font-size: 19px; line-height: 25px; font-weight: 400; color: #6B7280; background: none; border: 0; border-bottom: 3px solid transparent; margin-bottom: -1px; white-space: nowrap; cursor: pointer; }
.post-body .rt-subtab[aria-selected="true"] { color: #111; font-weight: 700; border-bottom-color: var(--accent); }
/* 데스크톱 2열: 렌더러가 단 data-grid 표시를 테마가 그린다.
   data-grid=2 (C 카드 줄 묶음) → 2열 그리드 + 짝수 칸 왼쪽 세로 구분선. 둘째 칸의 인라인 border-top 은 지운다(첫 줄에 선이 생기지 않게).
   data-grid=cards (상태 카드 묶음) → 카드 둘씩 나란히. 모바일(680px 이하)은 그대로 한 줄 */
@media (min-width: 681px) {
  .post-body [data-grid="2"] { display: grid !important; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
  .post-body [data-grid="2"] > span:nth-child(even) { border-left: 1px solid var(--grid-line, #E2E8F0); }   /* 강조 카드는 --grid-line 으로 오렌지 */
  .post-body [data-grid="2"] > span:nth-child(2) { border-top: 0 !important; }
  .post-body [data-grid="cards"] { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 8px; align-items: stretch; }
  .post-body [data-grid="cards"] > div { margin: 0 !important; }
  /* 읽는 법 카드의 글머리표 2열 */
  .post-body ul[data-guide-grid] { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); column-gap: 28px; }
}
/* 전환 버튼 (data-switch, 당일 · 5일 그래프): 회색 바탕 알약 둘, 선택은 흰 바탕 · 검정 굵게 */
.post-body .rt-segs { display: inline-flex; gap: 2px; padding: 3px; margin: 4px 0 8px; background: #F1F5F9; border-radius: 8px; }
.post-body .rt-segs[hidden] { display: none; }
.post-body .rt-seg { padding: 6px 15px; font: inherit; font-size: 19px; line-height: 25px; font-weight: 400; color: #6B7280; background: none; border: 0; border-radius: 6px; cursor: pointer; }
.post-body .rt-seg[aria-pressed="true"] { background: #fff; color: #111; font-weight: 700; box-shadow: 0 1px 3px rgba(0,0,0,.12); }
.post-body [data-switch-panel][hidden], .post-body [data-hz-panel][hidden] { display: none; }
.post-body .rt-segs--in-sub { margin: 0 0 4px auto; flex: none; }
/* 하위탭 (부정 발언 · 긍정 발언 · 전체): 서브탭보다 한 단계 아래 — 16px, 밑줄 2px 검정, 줄 아래 선 없음. 표본이 모자란 탭은 흐리게 */
.post-body .rt-dirs { display: flex; gap: 4px; overflow-x: auto; scrollbar-width: none; margin: 0 0 8px; }
.post-body .rt-dirs[hidden] { display: none; }
.post-body .rt-dir { flex: none; padding: 4px 9px; font: inherit; font-size: 19px; line-height: 25px; font-weight: 400; color: #6B7280; background: none; border: 0; border-bottom: 2px solid transparent; white-space: nowrap; cursor: pointer; }
.post-body .rt-dir[aria-selected="true"] { color: #111; font-weight: 700; border-bottom-color: #111; }
.post-body .rt-dir[data-empty] { color: #CBD5E1; }
/* E 2열 카드는 폰에서도 2열.
   반 폭 칸에는 이름과 값이 한 줄에 들었다 안 들었다 해서, 폰에서는 칸마다 이름 위 · 값 아래 오른쪽으로 고르게 둔다 */
@media (max-width: 680px) {
  .post-body [data-pair] > span > span:last-child { flex-basis: 100% !important; text-align: right; }
}
/* 테마가 ul 을 전역 초기화(list-style:none, padding 0)하므로 글 본문의 목록은 글머리표를 되살린다.
   글머리표는 글 바깥 칸에(outside) — 줄이 바뀌어도 글이 글머리표 아래로 들어가지 않는다.
   리포트 목록은 인라인 padding:0 · list-style:none + 점 칸(dot_li)이라 이 규칙을 받지 않는다 — 점 칸이 없는 글 목록용 */
.post-body ul { list-style: disc outside; padding-left: 20px; }
.post-body ol { list-style: decimal outside; padding-left: 24px; }
.post-body a { color: var(--down); }

.byline, .post-footer, .post-bottom, .post-labels {
  font-size: 14px;
  color: var(--gray-400);
}
/* 글 아래 라벨(데일리 브리핑 · 미국 증시 · 자동 리포트 …)은 보이지 않게.
   라벨 자체는 글에 남긴다 — 홈 카드 · 목록 · 메뉴가 라벨 피드로 글을 찾는다 */
.post-labels { display: none !important; }
/* 헤더 아래 빈 띠는 두지 않는다 — 제목 위 여백은 본문 영역이 갖는다 */
.header-bar { height: 0 !important; padding: 0 !important; }
.post-labels a {
  display: inline-block;
  margin: 6px 6px 0 0;
  padding: 3px 10px;
  background: var(--surface-sub);
  border: 1px solid var(--border-strong);
  border-radius: 999px;
  font-size: 13px;
  font-weight: 700;
  color: var(--gray-600);
}
.jump-link { display: none; }

/* 글 아래 목록으로 돌아가는 버튼 */
.post-nav { display: flex; justify-content: center; margin: 40px 0 0; }
.post-nav-list {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 9px clamp(42px, calc((100vw - 238px) / 2), 70px);   /* 가로 70. 폰이 좁으면 양옆 댓글 · TOP 자리를 남기고 줄어든다 — 375 폭 ≈ 167 · 360 ≈ 152 · 320 이하 = 42. 위아래 안쪽은 짝수(홀수면 글자가 반 px 치우침) */
  background: #111;
  border: 1px solid #111;
  border-radius: 8px;
  font-size: 14px;   /* 14 */
  line-height: 20px;   /* 홀짝 14/20 */
  font-weight: 700;
  color: #fff;
}
.post-nav-list:hover { background: #000; color: #fff; }   /* 검은 테마 버튼 */
/* 글 아래 줄: 목록(검은 버튼)은 가운데, 오른쪽 끝에 TOP 글자 버튼 16px */
.post-nav { display: grid; grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr); align-items: center; gap: 8px; }
.post-nav .post-nav-list { grid-column: 2; }
.post-nav-top { grid-column: 3; justify-self: end; display: inline-flex; align-items: center; gap: 4px; padding: 8px 0; background: none; border: 0;
  font: inherit; font-size: 14px; line-height: 24px; font-weight: 700; color: #111; cursor: pointer; -webkit-tap-highlight-color: transparent; }   /* `TOP` 글자 14 — 화살표 원 22 */
.post-nav-top:hover { color: var(--accent); }
.as-star { display: inline-flex; flex: none; align-items: center; justify-content: center; width: 22px; height: 22px; margin: 0 0 0 5px; position: relative; top: 1px; vertical-align: middle; padding: 0; border: 0; background: none; cursor: pointer; color: #9CA3AF; -webkit-tap-highlight-color: transparent; }   /* 종목 제목 옆 관심 종목 ☆ 22 · 이름과 5 · 아래선 = 글자 아래선 — 담기면 채운 노랑 */
.as-star svg { width: 22px; height: 22px; display: block; }
.as-star[aria-pressed="true"] { color: #F5B400; }
.as-toast { position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); z-index: 60; display: flex; gap: 14px; align-items: center; justify-content: center; width: max-content; max-width: calc(100% - 64px); box-sizing: border-box; padding: 18px 27px; background: #fff; color: #111; border: 3px solid #111; border-radius: 24px; font-size: 16px; line-height: 24px; font-weight: 700; text-align: center; word-break: keep-all; box-shadow: 0 8px 24px rgba(0,0,0,.18); animation: asToastIn .45s ease-out; }   /* 알림창(토스트) = 화면 가운데 · 모서리 24 · 흰 바탕 · 3px 외곽선 · 굵은 16 · 좌우로 흔들리며 나타남 (디자인 가이드라인 11절) */
.as-toast a { color: #7C3AED; font-weight: 700; text-decoration: none; white-space: nowrap; }   /* 안쪽 페이지 링크 = 보라(10절) */
.as-toast.is-out { animation: asToastOut .2s ease-in forwards; }
@keyframes asToastIn { 0% { opacity: 0; transform: translate(-50%, -50%); } 15% { opacity: 1; } 30% { transform: translate(calc(-50% - 8px), -50%); } 45% { transform: translate(calc(-50% + 8px), -50%); } 60% { transform: translate(calc(-50% - 5px), -50%); } 75% { transform: translate(calc(-50% + 5px), -50%); } 100% { opacity: 1; transform: translate(-50%, -50%); } }
@keyframes asToastOut { from { opacity: 1; } to { opacity: 0; } }
.post-nav-top.is-short { visibility: hidden; }   /* 페이지가 화면 2배보다 짧으면 숨김 — 자리는 남긴다 */
.post-nav-top { gap: 6px; }   /* 화살표는 원형 외곽선 22px 안 */
.post-nav .post-nav-top { margin-right: 10px; }   /* 오른쪽 끝에서 10px 안쪽 */
.post-nav-cm { grid-column: 1; grid-row: 1; justify-self: start; display: inline-flex; align-items: center; gap: 6px; margin-left: 10px; padding: 8px 0; background: none; border: 0;
  font: inherit; font-size: 14px; line-height: 24px; font-weight: 700; color: #111; cursor: pointer; -webkit-tap-highlight-color: transparent; }   /* 글자 14 = TOP 과 같게 · 댓글 = 왼쪽 끝 글자 버튼, 말풍선 · 댓글 — TOP 과 거울 */
.post-nav-cm:hover { color: var(--accent); }   /* TOP 과 같은 규칙 — 열린 상태 색은 두지 않는다(빨강 = ▲상승과 겹침) */
.post-nav .post-nav-list, .post-nav .post-nav-top { grid-row: 1; }
/* 목록 버튼 위: 본문과 40px. 본문이 카드 밖 글로 끝나면 20px · 구분선 · 20px */
body.item-view .post-outer-container { padding-bottom: 0 !important; }
body.item-view .post-bottom, body.item-view .post-footer { margin: 0; padding: 0; }
.post-shell .post-nav { margin: 40px 0 0; }
.post-shell.ends-text .post-nav { margin-top: 17px; padding-top: 20px; border-top: 1px solid #E2E8F0; }   /* 끝 글자 → 구분선 20 (행간 반쪽 3 을 뺌) */

/* 이미 게시된 글 보정 — 리포트 본문은 인라인 font-size 를 달고 나오므로 CSS 가 밀린다.
   15/14/12px 로 나온 지난 글만 골라 덮어쓰도록 태그 종류까지 지정한다. 지금 렌더러는
   18/17/14px 로 내보내므로 아래 선택자에 걸리지 않는다. */
.post-body > div[style*="font-size:15px"] { font-size: 18px !important; }
.post-body table[style*="font-size:14px"] { font-size: 17px !important; }
.post-body div[style*="font-size:14px"] { font-size: 17px !important; }
.post-body p[style*="font-size:12px"] { font-size: 14px !important; }
.post-body img[style*="max-width:760px"] { max-width: 1024px !important; }
/* 새 디자인 글은 위 보정에서 제외 — 안내 글 14px·표를 그대로 둔다 */
.post-body [data-design="2"] div[style*="font-size:14px"] { font-size: 14px !important; }
.post-body [data-design="2"] table[style*="font-size:14px"] { font-size: 14px !important; }
.post-body [data-design="2"] > div[style*="font-size:15px"] { font-size: 15px !important; }

/* 공유 버튼 — b:css='false' 라 블로거 위젯 CSS 가 없다.
   기본은 "공유" 버튼 하나, 누르면(.is-open, 테마 JS) 플랫폼 버튼 줄이 아래에 펼쳐진다. 창을 여는 JS 도 테마가 직접 단다 */
.post-share-buttons { margin: 20px 0 0; }
.post-share-buttons-bottom { display: flex; justify-content: flex-end; margin: 28px 0 0; padding-top: 16px; border-top: 1px solid var(--border); }   /* 공유는 콘텐츠 오른쪽 */
.goog-inline-block { display: inline-block; }
.sharing { position: relative; display: flex; flex-direction: column; align-items: flex-end; }
/* 공유 버튼은 16px 작은 버튼 */
.sharing-button {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 6px 12px; line-height: 24px;
  background: var(--surface); border: 1px solid var(--border-strong); border-radius: 8px;
  font-size: 16px; font-weight: 700; color: var(--ink); cursor: pointer;
}
.sharing-button::after { content: '공유'; }
.sharing-button:hover, .sharing.is-open .sharing-button { border-color: #111; }
.share-buttons-container { display: none; margin-top: 10px; }
.sharing.is-open .share-buttons-container { display: block; }
.share-buttons, .share-buttons.hidden { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; margin: 0; padding: 0; list-style: none; }
.share-buttons li { margin: 0; }
.sharing-platform-button {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 8px 12px;
  background: var(--surface-sub); border: 1px solid var(--border-strong); border-radius: 8px;
  font-size: 14px; line-height: 20px; font-weight: 700; color: var(--gray-600); cursor: pointer;   /* 홀짝 14/20 */
}
.sharing-platform-button:hover { border-color: #111; color: #111; }
.platform-sharing-text { white-space: nowrap; }
.post-share-buttons svg, .sharing svg, svg.svg-icon-24, .touch-icon { width: 20px; height: 20px; flex: none; fill: currentColor; }
.sharing-button svg, .sharing-button .touch-icon { width: 16px; height: 16px; }

/* 댓글 — 우리 것.
   블로거 댓글(blogger.com iframe · 전체 페이지)을 버리고 테마 JS 가 Firebase(Firestore REST + Google 로그인)로 그린다.
   마크업은 테마 JS "댓글" IIFE 가 만든다 — 열기 버튼만 카드, 펼친 목록 · 쓰기 칸은 카드 밖 본문 폭 전체, 댓글 사이 1px 구분선.
   글자: 이름 16px 굵게, 글 19px · 행간 25, 날짜 · 안내 · 버튼 14px. 사진 24px. 입력창은 본문 폭 전체(폰 화면 − 28px). */
.comments {
  width: 100%; max-width: var(--shell); margin: 0 auto;   /* 열기 버튼이 버튼 줄로 올라가 닫히면 빈 자리 */
  font-size: 19px; line-height: 25px; color: #333; word-break: keep-all;
}
.comments .comments-title { margin: 0; padding: 0; border: 0; font-size: 16px; line-height: 24px; }
/* 열기 버튼 = 흰 카드, `댓글 n` 16px 굵게 · 오른쪽 공식 접기 화살표(테두리 없이). 기본 닫힘, 주소가 #comments · #c… 면 열린 채로 */
.comments-toggle { display: flex; width: 100%; align-items: center; justify-content: space-between; gap: 12px; margin: 0; padding: 8px 8px 8px 16px; background: #fff; border: 1px solid #E2E8F0; border-radius: 8px; font: inherit; font-size: 16px; font-weight: 700; line-height: 24px; color: #111; text-align: left; cursor: pointer; -webkit-tap-highlight-color: transparent; }
.comments-panel[hidden] { display: none; }
.comments .comments-title[hidden] { display: none; }
.post-nav ~ .comments .comments-panel { padding-top: 2px; }   /* 버튼 줄 바로 아래에 열린다 — 첫 댓글(위 18) · 로그인 버튼(위 14)까지 20px대 */
.post-shell .post-nav { padding-bottom: 20px; border-bottom: 1px solid #E2E8F0; }   /* 목록 · 홈으로 버튼 줄 아래 구분선 — 버튼 → 20 · 선 · 20 → 다음(함께 보는 페이지 · 열린 댓글), 위쪽 `20 · 구분선 · 20`(.ends-text)과 같은 모양 */
.post-shell > [data-related].is-moved { margin-top: 65px !important; }   /* 버튼 줄(+ 댓글 판) 아래 `함께 보는 페이지` — 65 */
.post-shell > [data-related].is-moved > div:first-child { font-size: 14px !important; line-height: 20px !important; padding-bottom: 8px !important; color: #6B7280 !important; }   /* 제목 = 푸터 제목과 같은 14/20 굵게 */
.post-shell > [data-related].is-moved > a { font-size: 14px !important; line-height: 20px !important; padding-top: 9px !important; padding-bottom: 9px !important; }   /* 줄 = 14/20 · 위아래 9 — 이미 게시된 글의 인라인 값을 덮는다 */
body.item-view .main-content { padding-bottom: 0; }   /* 글 끝 → 푸터 제목 38 = 본문 아래 0 · 푸터 위 38. 홈 · 목록은 그대로 */
body.no-dashboard .site-footer, body.item-view .site-footer { padding-top: 19px; }   /* 위 19 */   /* 제목 = 아래 줄 글씨(16)와 같은 크기 · 굵게 — 게시된 글 인라인 값을 덮는다 */
/* 공식 접기 버튼 (가이드 10-6) — 31px 네모 · 모서리 7 · 화살표 18 · 왼쪽 4 */
/* 댓글 목록 — 댓글 사이 1px 구분선(위아래 14), 첫 댓글은 선 없이 위 18 */
.comments .cm-list, .comments .cm-replies { list-style: none; margin: 0; padding: 0; }
.comments .cm-list > .cm-item { padding: 18px 0; border-top: 1px solid #E2E8F0; }   /* 댓글 사이 위아래 18 */
.comments .cm-list > .cm-item:first-child { border-top: 0; padding-top: 18px; }
/* 댓글 한 개 = 두 칸 grid(사진 | 글). 답글 묶음 · 답글 쓰기 칸은 글 칸 아래 줄 */
.comments .cm-item { display: grid; grid-template-columns: 24px minmax(0, 1fr); column-gap: 7px; align-items: start; }   /* 사진 · 이름 7 */
.comments .cm-avatar { grid-column: 1; grid-row: 1; display: flex; align-items: center; justify-content: center; width: 24px; height: 24px; margin-top: 0; border-radius: 50%; overflow: hidden; background: #94A3B8; color: #fff; font-family: var(--num); font-weight: 700; font-size: 12px; line-height: 24px; }   /* 사진 24px — 사진이 없으면 머리글자 원 */
.comments .cm-avatar img { width: 24px; height: 24px; display: block; }
.comments .cm-avatar.is-owner { background: #fff; border: 1px solid #E2E8F0; box-sizing: border-box; }   /* 운영자 = AlphaScope 로고 */
.comments .cm-avatar.is-owner svg { width: 14px; height: 13px; display: block; }
.comments .cm-body { grid-column: 2; grid-row: 1; min-width: 0; }
.comments .cm-head { display: flex; align-items: center; flex-wrap: wrap; gap: 4px 10px; margin: 0; line-height: 24px; }
.comments .cm-name { font-size: 14px; line-height: 20px; font-weight: 400; color: #111; }   /* 작성자 이름 = 가장 작은 글씨 14/20 보통 */
.comments .cm-date { font-family: var(--num); font-size: 14px; line-height: 20px; color: #7A7A7A; white-space: nowrap; }
.comments .cm-text { margin: 4px 0 0; font-size: 16px; line-height: 26px; color: #333; white-space: pre-wrap; overflow-wrap: anywhere; }   /* 댓글 글 16/26 어디서나 */
.comments .cm-text.is-deleted { color: #94A3B8; font-size: 14px; line-height: 20px; }   /* 원 댓글이 지워진 답글 묶음의 자리 */
/* 동작 버튼(답글 · 삭제)은 할 수 있는 사람에게만 — 로그인 전에는 보이지 않는다 */
.comments .cm-actions { display: flex; flex-wrap: wrap; justify-content: flex-start; gap: 6px; margin-top: 8px; }
.comments .cm-actions:empty { display: none; }
.comments .cm-btn { display: inline-flex; align-items: center; margin: 0; padding: 5px 12px; background: #fff; border: 1px solid #E2E8F0; border-radius: 8px; font: inherit; font-size: 14px; line-height: 22px; font-weight: 700; color: #111; cursor: pointer; -webkit-tap-highlight-color: transparent; }
.comments .cm-btn:hover { border-color: #111; }
.comments .cm-btn[disabled] { opacity: .4; cursor: default; }
.comments .cm-replies { grid-column: 2; margin: 0; }   /* 답글은 원 댓글 글 왼쪽 선에 맞춰 */
.comments .cm-replies > .cm-item { padding: 18px 0 0; border-top: 0; }
.comments .cm-replybox { grid-column: 2; margin-top: 10px; }
.comments .cm-replybox:empty { display: none; }
.comments .cm-more { display: block; width: 100%; margin: 14px 0 0; padding: 11px 12px; background: #fff; border: 1px solid #B5BAC0; border-radius: 8px; color: #111; font: inherit; font-size: 16px; line-height: 24px; font-weight: 700; text-align: center; cursor: pointer; -webkit-tap-highlight-color: transparent; }   /* `이전 댓글 n개 더 보기` — 목록 위, 로그인 버튼과 같은 공식 흰 버튼 */
.comments .cm-more:hover { border-color: #111; }
.comments .cm-more[disabled] { opacity: .5; cursor: default; }
.comments .cm-more[hidden] { display: none; }
.comments .cm-status { padding: 14px 0; font-size: 14px; line-height: 20px; color: #7A7A7A; text-align: center; }   /* 불러오는 중 · 못 불러옴 · 첫 댓글 안내도 가운데 */
.comments .cm-status[hidden] { display: none; }
/* 쓰기 칸 — 윗선 아래. 댓글이 없으면 선 없이 */
.comments .cm-write { margin-top: 0; padding-top: 14px; border-top: 1px solid #E2E8F0; }
.comments .cm-write.is-first { border-top: 0; }
/* `댓글 쓰기` 작은 버튼 — 댓글이 있을 때만, 목록 아래 오른쪽. 답글 · 삭제(.cm-btn)와 같은 14 외곽선 + 연필 14 */
.comments .cm-write-row { display: flex; justify-content: flex-end; }
.comments .cm-write-btn { display: inline-flex; align-items: center; gap: 4px; margin: 0; padding: 5px 12px; background: #fff; border: 1px solid #E2E8F0; border-radius: 8px; font: inherit; font-size: 14px; line-height: 22px; font-weight: 700; color: #111; cursor: pointer; -webkit-tap-highlight-color: transparent; }
.comments .cm-write-btn:hover { border-color: #111; }
.comments .cm-login { display: block; width: 100%; padding: 11px 12px; background: #fff; border: 1px solid #B5BAC0; border-radius: 8px; color: #111; font: inherit; font-size: 16px; line-height: 24px; font-weight: 700; text-align: center; cursor: pointer; -webkit-tap-highlight-color: transparent; }   /* 공식 흰 버튼 — 외곽선 #B5BAC0 */
.comments .cm-login:hover { border-color: #111; }
.comments .cm-login[disabled] { opacity: .5; cursor: default; }
.comments .cm-me { display: flex; align-items: center; gap: 7px; margin-bottom: 10px; line-height: 24px; }
.comments .cm-me .cm-avatar { grid-column: auto; grid-row: auto; }
.comments .cm-link { margin-left: auto; padding: 0; background: none; border: 0; font: inherit; font-size: 14px; line-height: 20px; color: #7A7A7A; cursor: pointer; }
.comments .cm-link:hover { color: #111; }
/* 입력창 — 본문 폭 전체, 테두리 #E2E8F0 · 모서리 8, 안쪽 11 · 12, 글 19px · 행간 24, 처음 4줄 높이. 글을 쓰면 아래로 늘어난다 */
.comments .cm-input { display: block; width: 100%; min-height: 128px; margin: 0; padding: 11px 12px; box-sizing: border-box; background: #fff; border: 1px solid #E2E8F0; border-radius: 8px; font: inherit; font-size: 16px; line-height: 26px; color: #333; resize: none; overflow: hidden; }   /* 입력창 16/26 = 댓글 글과 같게 · 처음 4줄 높이 128 = 26 × 4 + 위아래 22 + 테두리 2 */
.comments .cm-input:focus { outline: none; border-color: #111; }
.comments .cm-input::placeholder { color: #94A3B8; }
.comments .cm-foot { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 8px; }
.comments .cm-count { font-family: var(--num); font-size: 14px; line-height: 20px; color: #7A7A7A; font-variant-numeric: tabular-nums; }
.comments .cm-foot-btns { display: flex; align-items: center; gap: 6px; }
.comments .cm-submit { display: inline-flex; align-items: center; margin: 0; padding: 8px 24px; background: #fff; border: 1px solid #111; border-radius: 8px; font: inherit; font-size: 16px; line-height: 24px; font-weight: 700; color: #111; cursor: pointer; -webkit-tap-highlight-color: transparent; }   /* 등록 — 검은 테마 버튼 */
.comments .cm-submit:hover { background: #F8FAFC; }
.comments .cm-submit[disabled] { opacity: .4; cursor: default; }
.comments .cm-error { margin-top: 8px; font-size: 14px; line-height: 20px; color: #B91C1C; text-align: center; }   /* 오류 안내는 가운데 */
.comments .cm-error:empty { display: none; }

/* 레이아웃 모드에서만 보이는 보관용 위젯 */
.hidden-widgets { display: none; }

/* 대시보드가 없는 뷰는 상단 여백을 조금 준다 */
body.no-dashboard .main-content { padding-top: 32px; }

@media (max-width: 900px) {
  .post-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .post-outer-container { padding: 24px; }
  body.item-view .post-outer-container { padding-top: 13px; }   /* 카드 위 → 제목 글자 보이는 20 */
  .post-title { font-size: 26px; line-height: 36px; }   /* −1 */
}
@media (max-width: 680px) {
  .post-grid { grid-template-columns: minmax(0, 1fr); gap: 12px; }   /* 목록 카드 사이 12 (B안) */
  /* 글 보기(모바일): 화면 가장자리에서 본문까지 정확히 20px. 카드 테두리·안쪽 패딩은 없앤다 */
  body.item-view .main-content { padding-left: 14px; padding-right: 14px; }   /*: 콘텐츠 영역 좌우 14px — 인물 발언의 기사 목록만 +6 */
  .post-outer-container { padding: 16px 0 24px; border: 0; border-radius: 0; background: transparent; }
  body.item-view .post-outer-container { padding-top: 0; }
  body.item-view .main-content, body.item-view.no-dashboard .main-content { padding-top: 26px; }   /* 헤더 → 제목 글자 보이는 30 − 5 */
  .post-title { font-size: 22px; line-height: 32px; letter-spacing: -.3px; }   /* 폰 제목 22 */
  .post-body h2 { font-size: 20px !important; line-height: 26px !important; }   /* 폰 구획 제목 20 */   /* 리포트 구획 제목 19 — 렌더러 인라인 크기를 덮는다 */
  .post-body { font-size: 19px; line-height: 35px; }   /* 본문 19 */
  .post-body [data-sent] { display: inline; }   /* 모바일: 문장 줄바꿈 없이 이어 흐른다 — 문단(빈 줄)만 남는다 */
  /* 데스크톱용 커버 이미지 확대 규칙(1024px !important)이 모바일에서 글 폭을 벌리지 않게 */
  .post-body img, .post-body img[style*="max-width"] { max-width: 100% !important; }
}
"""

# ------------------------------------------------------------------ 테마 스켈레톤

TEMPLATE = """<?xml version="1.0" encoding="UTF-8" ?>
<!DOCTYPE html>
<html b:css='false' b:defaultwidgetversion='2' b:layoutsVersion='3' b:responsive='true' b:templateUrl='indie.xml' b:templateVersion='1.3.3' expr:dir='data:blog.languageDirection' expr:lang='data:blog.locale' xmlns='http://www.w3.org/1999/xhtml' xmlns:b='http://www.google.com/2005/gml/b' xmlns:data='http://www.google.com/2005/gml/data' xmlns:expr='http://www.google.com/2005/gml/expr'>
  <head>
    <!-- 숫자 글꼴(Inter)을 맨 먼저 받는다 — 주소는 alphaflow-home.html 의 AS Num 규칙과 같아야 한다 -->
    <link as='font' crossorigin='anonymous' href='https://fonts.gstatic.com/s/inter/v20/UcC73FwrK3iLTeHuS_nVMrMxCp50SjIa1ZL7W0Q5nw.woff2' rel='preload' type='font/woff2'/>
    <meta content='width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no' name='viewport'/>
    <!-- 화면 확대 · 축소 없음: 안드로이드 = 위 viewport, 아이폰 사파리 = viewport 를 무시해서 두 손가락 손짓(gesturestart)을 막음 -->
    <script>document.addEventListener('gesturestart', function (e) { e.preventDefault(); }, { passive: false });</script>
    <!-- 내린 화면 표시(html.nf-scrolled) = 고정 제목 줄 아래 선을 내렸을 때만 화면 끝까지 그린다(CSS). 맨 앞 독립 스크립트 — 뒤 스크립트가 멈춰도 돈다.
         홈 화면 앱 · 뒤로 가기로 돌아온 화면(pageshow)에서도 다시 잰다. 스크롤 값 = 창 · 문서 둘 중 큰 것 -->
    <script>(function () { var h = document.documentElement; function m() { var y = Math.max(window.pageYOffset || 0, h.scrollTop || 0, document.body ? document.body.scrollTop : 0); h.classList.toggle('nf-scrolled', y > 0); } m(); window.addEventListener('scroll', m, { passive: true }); document.addEventListener('scroll', m, { passive: true, capture: true }); window.addEventListener('pageshow', m); window.addEventListener('load', m); document.addEventListener('DOMContentLoaded', m); })();</script>
    <!-- 홈 화면 아이콘으로 열 때 = 고른 홈(MY 설정 `홈 첫 화면` · 미국 | 한국 스위치, as-home-mkt)으로 넘긴다. 아이콘의 시작 주소는 하나라 고른 홈과 다를 수 있다.
         앱을 켠 첫 화면 한 번만(sessionStorage), 그 화면이 미국 홈 · 한국 홈일 때만. 브라우저로 연 주소는 넘기지 않는다. 고른 적이 없으면 그대로 -->
    <script>(function () { try { var sa = navigator.standalone === true || (window.matchMedia ? window.matchMedia('(display-mode: standalone)').matches : false); if (!sa || sessionStorage.getItem('as-home-go')) return; sessionStorage.setItem('as-home-go', '1'); var p = localStorage.getItem('as-home-mkt'), at = location.pathname, to = p === 'kr' ? '/p/korea.html' : p === 'us' ? '/' : ''; if (!to || at === to) return; if (at === '/' || at === '/p/korea.html') location.replace(to); } catch (e) {} })();</script>
    <title><data:view.title.escaped/></title>
    <!-- 홈 · 목록 페이지는 Blogger 가 목록 속 글 그림을 og:image 로 먼저 단다 → 그 목록의 공유 그림(share-cards), 없는 목록 · 홈은 로고를 그보다 앞에 -->
    <b:if cond='data:view.isMultipleItems'>
      <b:if cond='data:view.isLabelSearch and data:view.search.label == &quot;데일리 브리핑&quot;'>
        <meta content='https://img.newfact.app/board/share/share_report_us.jpg' property='og:image'/>
      <b:elseif cond='data:view.isLabelSearch and data:view.search.label == &quot;__PEOPLE_LABEL__&quot;'/>
        <meta content='https://img.newfact.app/board/share/share_remarks.jpg' property='og:image'/>
      <b:elseif cond='data:view.isLabelSearch and data:view.search.label == &quot;오늘의 Newfact&quot;'/>
        <meta content='https://img.newfact.app/board/share/share_briefing.jpg' property='og:image'/>
      <b:elseif cond='data:view.isLabelSearch and data:view.search.label == &quot;증시 시황&quot;'/>
        <meta content='https://img.newfact.app/board/share/share_list_market.jpg' property='og:image'/>
      <b:elseif cond='data:view.isLabelSearch and data:view.search.label == &quot;Newfact 뉴스&quot;'/>
        <meta content='https://img.newfact.app/board/share/share_list_news.jpg' property='og:image'/>
      <b:elseif cond='data:view.isLabelSearch and data:view.search.label == &quot;Newfact 칼럼&quot;'/>
        <meta content='https://img.newfact.app/board/share/share_list_column.jpg' property='og:image'/>
      <b:else/>
        <meta content='https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/images/share/share_logo.png' property='og:image'/>
      </b:if>
      <meta content='1200' property='og:image:width'/>
      <meta content='600' property='og:image:height'/>
    </b:if>
    <b:include data='blog' name='all-head-content'/>
    <b:if cond='data:view.url contains &quot;/p/comment.html&quot;'><meta content='noindex' name='robots'/></b:if>
    <!-- 공유 썸네일: 본문에 그림이 없는 페이지는 공통 로고. 그림이 있으면 Blogger 가 첫 그림을 og:image 로 단다(주식 공부 = 본문 맨 앞 숨은 썸네일 data-share-img) -->
    <b:if cond='!data:view.featuredImage and !data:view.isMultipleItems'>
      <meta content='https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/images/share/share_logo.png' property='og:image'/>
      <meta content='1200' property='og:image:width'/>
      <meta content='600' property='og:image:height'/>
      <meta content='summary_large_image' name='twitter:card'/>
    </b:if>
    <!-- 검색: Google Search Console 소유 확인. 블로거 설정의 검색 설명이 비어 있으면 홈 · 목록에 기본 설명을 단다. 글 · 페이지에는 블로거가 설명을 달지 않는다 -->
    <meta content='GWtZLHo2CgnmBBgSxQQg0BKY_xKZJTSba7BBOZ6e4Ts' name='google-site-verification'/>
    <meta content='D33-RszxUaQWbaIA-4TzFNhG75Al749JcPqbuCeDY8w' name='google-site-verification'/>
    <meta content='17c1be0804f8668af1284f87d0cce9f3f48982e1' name='naver-site-verification'/>
    <!-- 네이버 서치어드바이저 소유 확인. 블로거는 루트에 HTML 파일을 못 올려 메타 태그 방식 -->
    <meta content='4b16f0e43da3e199130fd61a86cb96dff343fb9d' name='naver-site-verification'/>
    <b:if cond='!data:view.isSingleItem and data:blog.metaDescription == &quot;&quot;'>
      <meta content='__SITE_DESC__' name='description'/>
    </b:if>
    <!-- 고정 페이지(종목 · 목록 · 전망) 검색 설명 = 페이지 제목 + 공통 꼬리.
         Blogger API 의 Page 에는 설명 칸이 없어 테마가 만든다. 글(날짜별 리포트)은 맨 위 요약이 있어 그대로 -->
    <b:if cond='data:view.isPage'>
      <meta expr:content='data:view.title + &quot; — 매 거래일 장 마감 뒤 종가와 그날 눈에 띄는 사실, 실적 일정을 정리합니다&quot;' name='description'/>
    </b:if>
    <!-- 글(날짜별 리포트 · 시황 · 칼럼 · 뉴스) 검색 설명 = 글 제목 + 공통 꼬리.
         Blogger API 로는 글의 검색 설명 칸을 못 채우고, 본문 앞부분은 일부 글이 스타일 코드로 시작해 쓰지 않는다 -->
    <b:if cond='data:view.isPost'>
      <meta expr:content='data:view.title + &quot; — 뉴팩트가 데이터로 확인한 사실만 정리합니다&quot;' name='description'/>
    </b:if>
    <!-- 홈 화면 아이콘. 블로거에는 파일을 못 올리므로 리포 pwa/ 를 jsDelivr 로 쓴다 -->
    <link href='https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@main/pwa/manifest.json' rel='manifest'/>
    <link href='https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@main/pwa/apple-touch-icon.png' rel='apple-touch-icon'/>
    <meta content='#FFFFFF' name='theme-color'/>
    <meta content='yes' name='mobile-web-app-capable'/>
    <meta content='yes' name='apple-mobile-web-app-capable'/>
    <meta content='Newfact' name='apple-mobile-web-app-title'/>
    <meta content='default' name='apple-mobile-web-app-status-bar-style'/>
    <!-- 본문 글꼴 CSS 는 미리 받아 두었다가 다 받으면 입힌다 — 받는 동안 첫 화면을 막지 않게(그동안은 기본 글꼴) -->
    <link as='style' href='https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&amp;display=swap' onload='this.onload=null;this.rel=&quot;stylesheet&quot;' rel='preload'/>
    <noscript><link href='https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&amp;display=swap' rel='stylesheet'/></noscript>

    <b:skin version='1.0'><![CDATA[/*
<Variable name="keycolor" description="Main Color" type="color" default="#FF3333" value="#FF3333"/>
<Group description="Page Text">
  <Variable name="body.text.color" description="Text color" type="color" default="#0F172A" value="#0F172A"/>
</Group>
<Group description="Backgrounds">
  <Variable name="body.background.color" description="Page background" type="color" default="#FFFFFF" value="#FFFFFF"/>
  <Variable name="posts.background.color" description="Card background" type="color" default="#FFFFFF" value="#FFFFFF"/>
</Group>
<Group description="Links">
  <Variable name="body.link.color" description="Link color" type="color" default="#FF3333" value="#FF3333"/>
</Group>
*/

__CSS__

__BLOGGER_CSS__

__SEARCH_CSS__
/* ==========================================================================
   하단 고정 메뉴 · 전체 메뉴 · 글 끝 순서
   ========================================================================== */
/* 전체 메뉴(서랍): 가로 360(폰 화면의 90%까지) · 맨 위 프로필 · 미국 증시 · 한국 증시 버튼(위 간격 18 · 높이 35) · 네 묶음 접기(.menu-grp) · 줄 앞 아이콘 20 회색 · Hot Issue 접기 · 맨 아래 소개 줄 */
.menu-items, body.has-bar .menu-items { width: min(360px, 90vw); padding-top: 61px; }
.menu-items > * { flex-shrink: 0; }
.menu-items .menu-mk { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; padding: 7px 20px 14px; border-bottom: 1px solid var(--border); }
.menu-items .menu-mk .nav-item { flex-direction: row; align-items: center; justify-content: center; gap: 6px; height: 35px; padding: 0 !important; border: 1px solid #E2E8F0 !important; border-radius: 8px; font-size: 15px !important; line-height: 20px !important; font-weight: 400; color: #111; }
.menu-items .menu-mk .nav-item[aria-current="page"] { border-color: #111 !important; font-weight: 700; color: #111; }
.menu-items .menu-mk .nav-item::after, .menu-items .menu-mk .nav-item[aria-current="page"]::after { content: none !important; display: none !important; }
.menu-items .menu-mk .mf { width: 18px; height: 18px; flex: none; display: block; }
.menu-items .menu-row { display: flex; align-items: stretch; border-bottom: 1px solid var(--border); }
.menu-items .menu-row .nav-item { display: flex; flex-direction: row; align-items: center; justify-content: flex-start; gap: 12px; flex: 1 1 auto; min-width: 0; border-bottom: 0 !important; padding: 14px 12px 14px 20px !important; font-size: 16px !important; line-height: 24px !important; font-weight: 600; color: #111; text-align: left; white-space: normal; }
.menu-items .menu-row .nav-item > span { white-space: nowrap; }
.menu-items .mi { width: 20px; height: 20px; flex: none; display: block; color: #6B7280; }
.menu-items .mi * { vector-effect: non-scaling-stroke; }
.menu-items .menu-past { flex: none; display: flex; align-items: center; padding: 0 20px 0 12px; color: #6B7280; font-size: 13px; line-height: 18px; text-decoration: none; -webkit-tap-highlight-color: transparent; }
.menu-items .menu-acc { border-bottom: 1px solid var(--border); }
.menu-items .menu-acc summary { display: flex; align-items: center; gap: 12px; padding: 14px 20px; font-size: 16px; line-height: 24px; font-weight: 600; color: #111; cursor: pointer; list-style: none; -webkit-tap-highlight-color: transparent; }
.menu-items .menu-acc summary::-webkit-details-marker { display: none; }
.menu-items .menu-acc .mc { width: 18px; height: 18px; flex: none; margin-left: auto; color: #6B7280; transition: transform .15s ease; }
.menu-items .menu-acc[open] .mc { transform: rotate(180deg); }
.menu-items .menu-acc-b { padding: 0 0 8px; }
.menu-items .menu-acc-b .nav-item { border-bottom: 0 !important; padding: 10px 20px 10px 52px !important; font-size: 15px !important; line-height: 22px !important; font-weight: 400; color: #333; }
/* 묶음 접기 — 폰 · 태블릿만. PC 왼쪽 메뉴는 묶음 제목 없이 늘 모두 펼침 */
.menu-items .menu-grp > summary { display: none; }
@media (max-width: 900px) {
  .menu-items .menu-grp { border-bottom: 1px solid var(--border); }
  .menu-items .menu-grp > summary { display: flex; align-items: center; gap: 12px; padding: 14px 20px; font-size: 16px; line-height: 24px; font-weight: 600; color: #111; cursor: pointer; list-style: none; -webkit-tap-highlight-color: transparent; }
  .menu-items .menu-grp > summary::-webkit-details-marker { display: none; }
  .menu-items .menu-grp > summary:active { background: #F1F5F9; }
  .menu-items .menu-grp > summary em { margin-left: auto; font-style: normal; font-size: 13px; line-height: 18px; font-weight: 400; color: #6B7280; }
  .menu-items .menu-grp[open] > summary em { visibility: hidden; }
  .menu-items .menu-grp > summary .mc { width: 18px; height: 18px; flex: none; color: #6B7280; transition: transform .15s ease; }
  .menu-items .menu-grp[open] > summary .mc { transform: rotate(180deg); }
  .menu-items .menu-grp-b { padding: 0 0 8px; background: #F8FAFC; }
  .menu-items .menu-grp-b .menu-row, .menu-items .menu-grp-b .menu-acc { border-bottom: 0; }
  .menu-items .menu-grp-b .menu-row .nav-item, .menu-items .menu-grp-b .menu-acc summary { padding-top: 11px !important; padding-bottom: 11px !important; font-size: 15px !important; font-weight: 500; }
  .menu-items .menu-grp-b .nav-item.is-here { background: #F1F5F9; font-weight: 700; }
  .menu-items .menu-grp-b .brand-word { font-weight: inherit; }
}
.menu-items .menu-site { display: flex; align-items: center; justify-content: center; flex-wrap: wrap; margin-top: auto; padding: 12px 14px 0; border-top: 1px solid var(--border); }   /* 서랍 맨 아래(메뉴가 짧으면 화면 아래, 길면 마지막 메뉴 다음) · 아이콘 없음 · 개인정보처리방침만 굵게 · 검정 */
.menu-items .menu-site a { display: block; padding: 6px; font-size: 14px; line-height: 20px; color: #6B7280; text-decoration: none; }
.menu-items .menu-site i { font-style: normal; font-size: 14px; line-height: 20px; color: #CBD5E1; }
.menu-items .menu-site a.fl-privacy { color: #6B7280; font-weight: 400; }   /* 개인정보처리방침도 다른 링크와 같은 보통 글씨 · 회색 */
.menu-items .menu-site a:active, .menu-items .menu-acc summary:active, .menu-items .menu-acc-b .nav-item:active { background: #F1F5F9; }
.menu-items .menu-row .nav-item:active, .menu-items .menu-past:active { background: #F1F5F9; }
.menu-items .nav-item.is-here { background: #F8FAFC; box-shadow: inset 3px 0 0 #111; font-weight: 700; }   /* 지금 보는 메뉴 — 빨강은 ▲상승과 겹쳐 안 씀 */
.menu-items .menu-admin[hidden] { display: none; }   /* 관리자 줄 — .menu-row 의 flex 가 hidden 을 이기지 않게 */
/* 로그인 · 계정 = 전체 메뉴 맨 위 왼쪽, 닫기 버튼(위 18 · 높이 32)과 같은 줄. 로그인 뒤 = 내 사진 32 원 + 별명 */
.menu-items .menu-me { position: absolute; top: 18px; left: 20px; right: 144px; }
.menu-items .menu-out, .menu-items .menu-set, .menu-items .menu-alert { position: absolute; top: 18px; right: 58px; display: flex; align-items: center; justify-content: center; width: 32px; height: 32px; padding: 0; border: 1px solid #E2E8F0; border-radius: 8px; background: #fff; color: #111; cursor: pointer; }   /* 알림 · 설정 · 로그아웃 아이콘 = 닫기 버튼과 같은 네모 32, 사이 8. 차례 = 알림 · 설정 · 로그아웃 · 닫기 */
.menu-items .menu-alert { right: 98px; }
.menu-alert b { position: absolute; top: -7px; right: -7px; min-width: 18px; height: 18px; padding: 0 5px; box-sizing: border-box; border-radius: 9px; background: var(--accent,#FF3333); color: #fff; font: 700 12px/18px var(--num,inherit); text-align: center; }   /* 안 본 알림 수 — MY 보유 종목 종(.hc-bell)과 같은 꼴 */
.menu-items .menu-out[hidden] { display: none; }
.menu-items .menu-out:hover, .menu-items .menu-set:hover, .menu-items .menu-alert:hover { border-color: #111; }
.menu-items .menu-out svg, .menu-items .menu-set svg, .menu-items .menu-alert svg { width: 18px; height: 18px; display: block; }
.menu-items:has(.menu-out:not([hidden])) .menu-set { right: 98px; }   /* 로그인한 기기 = 로그아웃 앞, 아니면 그 자리 */
.menu-items:has(.menu-out:not([hidden])) .menu-alert { right: 138px; }
.menu-items:has(.menu-out:not([hidden])) .menu-me { right: 184px; }   /* 긴 이름이 알림 아이콘에 닿지 않게 */
@media (min-width: 1420px) { body.has-bar .menu-items .menu-out, body.has-bar .menu-items .menu-set { right: 18px; } body.has-bar .menu-items:has(.menu-out:not([hidden])) .menu-set, body.has-bar .menu-items .menu-alert { right: 58px; } body.has-bar .menu-items:has(.menu-out:not([hidden])) .menu-alert { right: 98px; } }   /* 늘 펼친 메뉴 = 닫기 버튼 없음 */
.menu-me-btn { display: flex; align-items: center; gap: 10px; max-width: 100%; height: 32px; padding: 0; border: 0; background: none; font: inherit; font-size: 15px; line-height: 22px; font-weight: 700; color: #111; cursor: pointer; -webkit-tap-highlight-color: transparent; }
.menu-me-n { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.menu-me-pic { display: flex; align-items: center; justify-content: center; width: 32px; height: 32px; flex: none; border-radius: 50%; background: #F1F5F9; color: #6B7280; overflow: hidden; }
.menu-me-pic svg { width: 20px; height: 20px; display: block; }
.menu-me-pic img, .menu-me-pic .as-ini { width: 32px; height: 32px; border-radius: 50%; display: block; object-fit: cover; }
.menu-me-pic .as-ini { display: flex; align-items: center; justify-content: center; background: #94A3B8; color: #fff; font-family: var(--num); font-size: 14px; font-weight: 700; line-height: 32px; }
.as-acct .rt-pop-box, .share-pop .rt-pop-box { max-width: 400px; }   /* 짧은 창(계정 · 공유) = 400 */
.as-acct-x { position: absolute; top: 12px; right: 12px; display: flex; align-items: center; justify-content: center; width: 32px; height: 32px; padding: 0; border: 1px solid #E2E8F0; border-radius: 8px; background: #fff; color: #111; cursor: pointer; }   /* 계정 닫기 = 다른 팝업과 같은 테두리 네모 32 */
.as-acct-x:hover { border-color: #111; }
.as-acct-x svg { width: 14px; height: 14px; display: block; }
.as-acct-note { margin: 0 0 14px; font-size: 14px; line-height: 20px; color: #6B7280; word-break: keep-all; }
.as-acct-me { display: flex; align-items: center; gap: 10px; margin: 2px 0 14px; font-size: 16px; line-height: 24px; color: #111; }
.as-acct-me img, .as-acct-me .as-ini { width: 32px; height: 32px; border-radius: 50%; flex: none; object-fit: cover; }
.as-acct-me .as-ini { display: flex; align-items: center; justify-content: center; background: #94A3B8; color: #fff; font-weight: 700; font-size: 14px; }
.as-acct-btn { display: flex; align-items: center; justify-content: center; gap: 8px; width: 100%; margin: 8px 0 0; padding: 11px 12px; background: #fff; border: 1px solid #B5BAC0; border-radius: 8px; font: inherit; font-size: 16px; line-height: 24px; font-weight: 700; color: #111; text-decoration: none; cursor: pointer; -webkit-tap-highlight-color: transparent; }   /* 흰 버튼 = 가이드라인 10절 .cm-login */
.as-acct-btn:hover { border-color: #111; }
.as-acct-btn[disabled] { opacity: .5; cursor: default; }
.as-acct-err { margin: 10px 0 0; font-size: 14px; line-height: 20px; color: #B91C1C; text-align: center; }
.as-acct-err:empty { display: none; }
/* 로그아웃 확인 창 = MY 확인 창(mock_my_page.py confirm_pop)과 같은 값 */
.nf-ask-box { width: 100%; max-width: 420px; box-sizing: border-box; padding: 20px; background: #fff; border: 3px solid #111; border-radius: 24px; box-shadow: 0 8px 24px rgba(0,0,0,.18); }
.nf-ask-h { display: flex; align-items: center; justify-content: center; gap: 10px; margin: 0 0 12px; font-size: 19px; line-height: 28px; font-weight: 700; color: #111; }
.nf-ask-h img { flex: none; width: 64px; height: 64px; object-fit: contain; }
.nf-ask-box ul { margin: 0; padding: 0; list-style: none; }
.nf-ask-box li { position: relative; margin: 0 0 8px; padding: 0 0 0 10px; font-size: 16px; line-height: 24px; color: #111; }
.nf-ask-box li::before { content: ""; position: absolute; left: 0; top: 10px; width: 3px; height: 3px; border-radius: 50%; background: #111; }
.nf-ask-b { display: flex; gap: 8px; margin: 36px 0 0; }
.nf-ask-b button { flex: 1; margin: 0; padding: 11px 14px; background: #fff; border: 1px solid #E2E8F0; border-radius: 8px; font: inherit; font-size: 15px; line-height: 22px; color: #6B7280; white-space: nowrap; cursor: pointer; }
.nf-ask-b .nf-ask-yes { padding-left: 15px; border-color: #111; font-weight: 700; color: #111; }
.nf-ask-b button[disabled] { opacity: .5; cursor: default; }
.nf-ask-b button:focus:not(:focus-visible) { outline: none; }

/* 하단 고정 메뉴 — 폰 · 태블릿(900 이하)만. 칸 56 + 아래 여백 15, 선택 = 색 #111 + 칸 바탕 #F1F5F9 · 아래 모서리 10. 선 굵기는 화면 px 그대로(non-scaling-stroke) */
.as-tabbar { display: none; }
@media (max-width: 900px) {
  .as-tabbar { position: fixed; left: 0; right: 0; bottom: 0; z-index: 44; display: grid; grid-template-columns: repeat(5, 1fr); box-sizing: border-box;
    height: calc(56px + max(15px, calc(env(safe-area-inset-bottom) - 19px))); padding-bottom: max(15px, calc(env(safe-area-inset-bottom) - 19px));   /* 아래 여백 = 늘 15 — 크롬 아래 메뉴가 숨으면 아이폰이 홈 막대 자리 34 를 알려 와 34 로 떠 보였다(12-13 사용자: 네이버 증권보다 20 정도 더 뜸). 홈 막대는 아래 15 안에 겹쳐 둔다 = 15 와 (홈 막대 자리 − 19) 중 큰 것 */ background: #fff; border-top: 1px solid #E2E8F0; }
  .as-tabbar a { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px; color: #6B7280; text-decoration: none; font-size: 11px; line-height: 14px; -webkit-tap-highlight-color: transparent; }
  .as-tabbar a.on { color: #111; background: #F1F5F9; border-radius: 0 0 10px 10px; }
  .as-tabbar a:active { background: #F1F5F9; }
  .as-tabbar svg { width: 22px; height: 22px; display: block; }
  .as-tabbar svg * { vector-effect: non-scaling-stroke; }
  /* 하단 메뉴 = 두 벌(모든 화면 같음, 스위치는 테마 JS 가 붙임) — MY 메뉴(홈 · MY · 모의투자 · 투자법 · 뉴스)와 기본 다섯 칸을 오른쪽 스위치로 바꾼다. 칸을 더할 땐 data-set='b' 로 */
  .as-tabbar a[hidden] { display: none; }
  .as-tabbar.my-two { grid-template-columns: repeat(5, 1fr) 52px; }
  .my-tog { position: relative; display: flex; align-items: center; justify-content: center; margin: 12px 0; padding: 0; border: 0; border-left: 1px solid #E2E8F0; background: none; cursor: pointer; -webkit-tap-highlight-color: transparent; }
  .my-tog i { position: relative; display: block; width: 18px; height: 30px; box-sizing: border-box; border: 1px solid #111; border-radius: 9px; }
  .my-tog i::after { content: ''; position: absolute; left: 3px; top: 3px; width: 10px; height: 10px; border-radius: 5px; background: #111; transition: top .2s cubic-bezier(.2,.8,.2,1); }
  .as-tabbar[data-set=b] .my-tog i::after { top: 15px; }
  .as-tabbar.my-two a.my-up { animation: myUp .34s cubic-bezier(.2,.8,.2,1) both; }
  @keyframes myUp { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
  @media (prefers-reduced-motion: reduce) { .as-tabbar.my-two a.my-up { animation: none; } }
  body { padding-bottom: calc(56px + max(15px, calc(env(safe-area-inset-bottom) - 19px))); }
  .a2hs { bottom: calc(66px + max(15px, calc(env(safe-area-inset-bottom) - 19px))); }   /* 홈 화면 추가 안내 = 하단 메뉴 위 10 */
}

/* 글 끝 — 본문 → 함께 보는 페이지 → [댓글 · TOP] → 푸터. 검은 `목록` · `홈으로` 버튼은 숨김(주소는 위쪽 뒤로 가기가 읽는다), 버튼 줄 위아래 구분선 없음 */
.post-shell .post-nav .post-nav-list { display: none !important; }
.post-shell .post-nav .post-nav-list.post-nav-study { display: inline-flex !important; padding: 9px 25px; }   /* 주식 공부 글만 가운데 `주식 공부 목록` — 댓글 · TOP 사이, 높이 40 = 양옆 글자 버튼과 같게 · 양옆 안쪽 25(폰 375 에서 세 버튼이 한 줄) */
.post-shell .post-nav, .post-shell.ends-text .post-nav { border-top: 0 !important; border-bottom: 1px solid #E2E8F0 !important; padding-top: 0 !important; padding-bottom: 12px !important; }   /* 버튼 줄 아래 구분선 — 버튼 글자 → 선 20(버튼 안쪽 8 + 12), 그 아래 푸터 · 열린 댓글 */
.post-shell:has(.post-body [data-head-sub]) .post-nav, .post-shell:has(.post-body [data-head-sub]) .post-share-buttons-bottom { border-top: 0 !important; border-bottom: 0 !important; }   /* 주식 공부 글(머리 줄 옆 `- 주식공부` 표시 data-head-sub)만 버튼 줄 아래 · 푸터 위 구분선 없음 */
html.no-comments .comments, html.no-comments .post-nav-cm { display: none !important; }   /* 댓글이 필요 없는 화면(푸터 앞 스크립트가 정함) */
html.no-comments .post-shell .post-nav { border-bottom: 0 !important; }   /* 아래 댓글이 없으니 버튼 줄 아래 구분선도 없음 — 토론 운영 원칙 페이지와 같게 */
html.no-disclaimer .footer-disclaimer { display: none; }   /* 사이트 안내 · 목록 화면 = 푸터에 개인정보처리방침 줄만 */
.post-nav-cm { color: #6B7280; }   /* 댓글이 없거나 아직 개수를 모를 때 = 회색(글자 · 말풍선 아이콘 모두 currentColor) — 안 고른 칸 색과 같다 */
.post-nav-cm.has-cm { color: #111; }   /* 댓글이 하나라도 있으면 검정 */
.post-nav-cm.has-cm:hover { color: var(--accent); }
.post-shell.ends-text:not(.rel-first) .post-nav { margin-top: 40px !important; }
.post-shell.rel-first > [data-related].is-moved { margin-top: 40px !important; }
.post-shell.rel-first .post-nav { margin-top: 24px !important; }
/* 줄바꿈 = 한글은 글자 단위, 숫자 · 영문은 통째로 — normal = 한글 음절 사이에서 끊고 숫자 · 영문 낱말 안에서는 안 끊는다.
   줄보다 긴 영문 · URL 만 break-word 로 넘긴다. 위의 keep-all · 글 안 인라인 keep-all 을 모두 덮는다 (break-all 은 숫자 · 영문까지 쪼개 쓰지 않는다) */
body, body * { word-break: normal !important; overflow-wrap: break-word !important; }

__PC_LAYOUT_CSS__
]]></b:skin>

    <b:template-skin><![CDATA[
      body#layout .navbar,
      body#layout .header-bar,
      body#layout .site-footer { display: none; }
      body#layout .hidden-widgets { display: block; }
      body#layout .main-content { display: block; max-width: none; padding: 0; }
    ]]></b:template-skin>
  </head>

  <body>
    <b:comment>홈 나누기: 홈(/) = 미국 화면, 고정 페이지 /p/__KR_HOME_SLUG__.html(제목 __KR_HOME_TITLE__) = 한국 화면.
      두 화면 모두 대시보드를 그리고 body data-home-mkt 로 시장을 알린다 — 카드 거르기 · 국기 스위치는 alphaflow-home.html 쪽. 한국 화면은 글 보기(item-view)가 아니다</b:comment>
    <b:class cond='data:view.isSingleItem and !(data:view.isPage and data:view.title == &quot;__KR_HOME_TITLE__&quot;)' name='item-view'/>
    <b:class cond='data:view.isArchive' name='archive-view'/>
    <b:class cond='data:view.isLabelSearch' name='label-view'/>
    <b:class cond='true' name='pc-menu-right'/>
    <b:comment>PC 배치 표시를 처음부터 — 메뉴 스크립트(페이지 맨 끝)가 붙이면 다 그린 뒤 배치가 통째로 바뀌어 밀린다. 블로거 레이아웃 편집 화면은 뺀다</b:comment>
    <b:class cond='!data:view.isLayoutMode' name='has-bar'/>
    <b:class cond='!(data:view.isHomepage or (data:view.isPage and data:view.title == &quot;__KR_HOME_TITLE__&quot;))' name='no-dashboard'/>
    <b:attr cond='data:view.isHomepage' name='data-home-mkt' value='us'/>
    <b:attr cond='data:view.isPage and data:view.title == &quot;__KR_HOME_TITLE__&quot;' name='data-home-mkt' value='kr'/>

    <!-- PC 세로 스크롤바 폭(sbw)을 그리기 전에 — 값은 pc-layout.js 가 다시 맞춘다 -->
    <script>(function () { if (!window.matchMedia || !window.matchMedia('(min-width: 901px)').matches) return; var t = document.createElement('div'); t.style.cssText = 'position:absolute;top:-99px;width:50px;height:50px;overflow:scroll'; document.body.appendChild(t); document.documentElement.style.setProperty('--sbw', (t.offsetWidth - t.clientWidth) + 'px'); document.body.removeChild(t); })();</script>

    <!-- 폰 상세 페이지 = 로고 줄 없이 연다(위 CSS nf-head-wait). 제목 줄 스크립트가 끝나면 떼고, 그 스크립트가 멈춰도 load 때 떼어 로고 줄 · 메뉴가 돌아온다 -->
    <script>(function () { var d = document.documentElement; if (!document.body.classList.contains('item-view') || !window.matchMedia) return; if (!window.matchMedia('(max-width: 680px)').matches) return; d.classList.add('nf-head-wait'); window.addEventListener('load', function () { d.classList.remove('nf-head-wait'); }); })();</script>

    <!-- =================================================================
         navbar
         ================================================================= -->
    <header class='navbar'>
      <div class='nav-left'>
        <b:section class='logo-holder' id='header' maxwidgets='1' name='Header' showaddelement='false'>
          <b:widget id='Header1' locked='true' title='Newfact (Header)' type='Header' visible='true'>
            <b:includable id='main'>
              <a class='logo' expr:href='data:blog.homepageUrl'>
                <svg class='logo-full' viewBox='0 0 510 116' role='img' aria-label='Newfact'><path d='M126 53.9424L66.4091 115.131H14.0898L76.0954 53.9424H126Z' fill='#DD0000'/> <path d='M66.228 0H115.534L51.9111 59.1757H0L66.228 0Z' fill='black'/><g transform='translate(5 0)'> <path d='M151.012 21.7601C151.012 21.7601 162.153 18.3535 169.298 28.067C179.821 42.3732 185.785 50.1492 196.016 64.6673C195.638 50.375 195.532 36.0771 195.696 21.7809L210.016 21.7601L210.004 66.0935C210.005 73.5849 210.219 82.0147 209.962 89.3999L209.588 89.5911H196.944C193.488 84.5453 189.292 79.1862 185.631 74.2212L165.039 46.1654C165.583 60.7354 165.458 75.0219 165.454 89.5862L151 89.5886L151.012 21.7601Z' fill='black'/> <path d='M325.899 38.8512C330.505 38.8141 335.111 38.8287 339.717 38.8947L336.017 51.7443C334.631 55.3061 333.009 61.8938 331.878 65.8313L324.93 89.585L310.76 89.5919C307.925 78.7753 304.517 67.748 301.715 56.9495C300.589 60.7604 299.626 64.9358 298.508 68.8249C296.573 75.5581 294.439 82.7785 292.852 89.5838L278.533 89.5874C277.299 84.8051 275.757 80.2845 274.385 75.5832L265.851 46.1993C265.515 45.0509 263.646 39.6768 263.849 38.8746C268.446 38.7886 273.271 38.8499 277.885 38.8421C278.71 41.8614 279.457 45.161 280.226 48.2279C282.224 56.1955 284.565 64.571 286.26 72.5841C287.648 68.3643 288.932 62.8758 290.084 58.5135C291.826 51.943 293.645 45.3933 295.541 38.8655C299.766 38.8145 303.992 38.8261 308.217 38.8999C309.401 42.0923 310.945 48.8042 311.88 52.3412L317.391 72.5468C318.057 68.7152 319.58 64.0169 320.51 60.1576C322.229 53.0213 323.955 45.9312 325.899 38.8512Z' fill='black'/> <path d='M237.517 37.8668C239.514 37.6377 242.66 37.6586 244.671 37.9914C260.146 40.5512 264.991 53.4441 262.995 67.6847H229.404C230.25 73.5623 232.972 77.9553 239.157 79.1933C246.62 80.6873 253.081 78.7702 259.24 74.7477L259.506 74.6716C259.809 75.1737 259.87 84.5345 259.897 85.9773C250.145 92.2875 233.831 92.6222 224.527 85.2478C213.475 76.4874 212.55 57.4641 220.949 46.6195C224.973 41.4236 231.098 38.5854 237.517 37.8668Z' fill='black'/> <path d='M237.584 48.1142C245.133 47.6973 248.312 51.213 248.883 58.5671L240.197 58.5713L228.49 58.5569C229.626 53.0715 231.609 49.235 237.584 48.1142Z' fill='white'/> <path d='M396.832 37.8711C397.91 37.8042 398.989 37.7651 400.067 37.7534C406.17 37.7218 412.649 39.1666 417.157 43.5345C423.335 49.5228 422.014 59.5886 422.012 67.4958L422.01 89.5916L410.078 89.5932L409.204 84.2531C402.223 91.9497 390.483 93.0655 382.379 86.4962L382.268 86.3877C377.167 81.31 376.206 72.4019 380.448 66.5342C386.526 58.1284 399.08 58.3305 408.376 58.3518C408.053 50.967 404.226 48.4647 397.089 48.6854C391.905 48.8457 387.73 50.6349 383.087 52.7283C382.673 49.2186 382.234 45.712 381.771 42.2086C386.47 39.8212 391.583 38.3491 396.832 37.8711Z' fill='black'/> <path d='M403.107 66.9374C404.67 66.834 406.719 66.8843 408.321 66.8807C408.34 69.7738 408.329 72.6669 408.287 75.5599C405.655 79.7325 402.006 80.7368 397.38 80.681C392.002 79.8278 389.706 74.7627 393.055 70.2042C395.009 67.5422 399.939 67.1112 403.107 66.9374Z' fill='white'/> <path d='M367.283 15.1324C370.017 14.77 374.294 15.2164 376.98 15.6917C375.527 19.044 373.047 23.2588 371.332 26.9459C371.025 26.9306 370.717 26.919 370.41 26.9105C363.182 26.726 363.822 33.7 363.832 38.8712C367.833 38.8212 371.89 38.8493 375.894 38.8438L375.898 49.4388L363.826 49.4349V89.0428L363.757 89.3808C363.037 89.7764 351.474 89.5902 349.787 89.5857L349.793 49.4408L342.762 49.4347L342.797 38.8552L349.785 38.8297C349.779 32.5107 349.638 26.4977 353.926 21.354C357.411 17.1746 362.086 15.6555 367.283 15.1324Z' fill='black'/> <path d='M490.654 25.7241L490.795 25.7546C491.058 26.1875 490.957 37.5293 490.957 38.8594L504.417 38.843L504.419 49.44C499.969 49.39 495.413 49.4353 490.957 49.4365C490.957 54.1743 490.464 71.9873 491.43 75.039C491.918 76.5874 492.873 78.0077 494.359 78.7441C497.436 80.2703 501.907 79.1589 505.001 78.1502C505.003 81.7624 504.916 85.4482 504.868 89.0657C503.308 89.6483 501.083 90.0886 499.447 90.3585C490.981 91.8373 479.801 89.7353 477.69 79.9603C476.727 75.5066 477.002 70.5556 477.006 66.005L476.994 49.4276L470.236 49.4181L470.317 44.307C477.006 37.846 483.726 31.5397 490.654 25.7241Z' fill='black'/> <path d='M450.737 37.8689C456.121 37.1016 462.635 38.6231 467.558 40.7086C465.56 44.0096 463.669 47.3737 461.886 50.7956C457.966 49.0053 453.814 48.4019 449.634 49.7743C438.622 53.3894 438.135 73.6553 448.425 78.2609C453.12 80.3626 459.107 79.2887 463.753 77.5557C464.644 80.0641 465.517 82.5788 466.371 85.0997L467.21 87.5039C458.407 92.5764 443.718 91.7186 435.772 85.1902C424.973 76.3171 424.297 57.7503 432.736 47.0996C437.237 41.4186 443.659 38.5391 450.737 37.8689Z' fill='black'/></g></svg>
              </a>
            </b:includable>
          </b:widget>
        </b:section>

        <nav class='menu-items' id='primary-menu'>
          <b:comment>메뉴 = 미국 · 한국(data-bar · data-flag → 로고 오른쪽 국기 스위치) · 증시 전망(서랍만). 홈 · 미국 증시 리포트 · 시총 TOP 10 은 홈 카드 · 글 아래 함께 보는 페이지로 간다</b:comment>
          <b:comment>전체 메뉴 (목업 experiments/home-split/mock_menu.py): 맨 위 왼쪽 프로필(로그인 → 구글 로그인 창 · MY, 닫기 버튼과 같은 줄) →
            미국 증시 · 한국 증시(data-bar — 국기 스위치가 읽는다, 글자 그대로 스위치 이름) → 네 묶음 접기(폰 · 태블릿은 열 때마다 시장만 펼침, PC 는 묶음 제목 없이 모두 펼침 — 테마 JS foldGroups) → 묶음 안 줄마다 앞 아이콘 · 이름(오늘, data-latest) · 오른쪽 작은 `지난 …` → 맨 아래 소개 · 이용약관 · 개인정보처리방침 · 문의 한 줄.
            순서 = 시장(리포트 둘 · 시황 · 전망 · Hot Issue · 종목 목록) · 뉴스(뉴스 · 칼럼 · 인물 발언) · MY · 모의투자(MY · 모의투자 · 순위 · 가상 투자자) · 공부 · 토론(주식 공부 · 투자법들 · 토론방)</b:comment>
          <div class='menu-me'><button aria-label='로그인' class='menu-me-btn' type='button'><span class='menu-me-pic'><svg aria-hidden='true' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><circle cx='12' cy='8.5' r='3.5'/><path d='M5 19.5c.9-3.3 3.6-5 7-5s6.1 1.7 7 5'/></svg></span><span class='menu-me-n'>로그인</span></button></div>
          <b:comment>설정 아이콘 = 로그아웃 앞. 로그인하지 않아도 보인다(홈 첫 화면 · 모두 지우기는 로그인 없이 쓴다)</b:comment>
          <a aria-label='알림' class='menu-alert' href='/p/my.html?v=alert'><svg viewBox='0 0 24 24' width='20' height='20' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'><path d='M6.5 16.5V11a5.5 5.5 0 0 1 11 0v5.5l1.5 1.5H5z'/><path d='M10 20.5a2.2 2.2 0 0 0 4 0'/></svg></a>
          <a aria-label='설정' class='menu-set' href='/p/my.html?v=set'><svg viewBox='0 0 24 24' width='20' height='20' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'><circle cx='12' cy='12' r='3'/><path d='M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z'/></svg></a>
          <b:comment>로그아웃 아이콘 = 닫기 버튼 바로 앞. 로그인해 둔 기기(localStorage as-signed)에서만 보인다</b:comment>
          <button aria-label='로그아웃' class='menu-out' hidden='hidden' type='button'><svg aria-hidden='true' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M10 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h4'/><path d='M15 8l4 4-4 4M19 12H9.5'/></svg></button>
          <div class='menu-mk'>
          <a class='nav-item' data-bar='1' data-flag='us' href='/'>
            <b:attr cond='data:view.isHomepage' name='aria-current' value='page'/><svg class="mf" viewBox="0 0 22 22" aria-hidden="true"><defs><clipPath id="mf-us"><circle cx="11" cy="11" r="11"/></clipPath></defs><g clip-path="url(#mf-us)"><rect width="22" height="22" fill="#fff"/><rect y="0.00" width="22" height="1.69" fill="#B22234"/><rect y="3.38" width="22" height="1.69" fill="#B22234"/><rect y="6.77" width="22" height="1.69" fill="#B22234"/><rect y="10.15" width="22" height="1.69" fill="#B22234"/><rect y="13.54" width="22" height="1.69" fill="#B22234"/><rect y="16.92" width="22" height="1.69" fill="#B22234"/><rect y="20.31" width="22" height="1.69" fill="#B22234"/><rect width="11" height="11.85" fill="#3C3B6E"/></g><circle cx="11" cy="11" r="10.5" fill="none" stroke="rgba(0,0,0,.12)"/></svg>미국 증시</a>
          <a class='nav-item' data-bar='1' data-flag='kr' href='/p/__KR_HOME_SLUG__.html'>
            <b:attr cond='data:view.isPage and data:view.title == &quot;__KR_HOME_TITLE__&quot;' name='aria-current' value='page'/><svg class="mf" viewBox="0 0 22 22" aria-hidden="true"><g transform="rotate(33.7 11 11)"><circle cx="11" cy="11" r="11" fill="#0047A0"/><path d="M0 11a11 11 0 0 1 22 0z" fill="#CD2E3A"/><circle cx="5.5" cy="11" r="5.5" fill="#CD2E3A"/><circle cx="16.5" cy="11" r="5.5" fill="#0047A0"/></g></svg>한국 증시</a>
          </div>
__NAV_ITEMS__
        </nav>
      </div>

      <div class='nav-right'>
        <b:section class='search-holder' id='search_top' maxwidgets='1' name='Search' showaddelement='false'>
          <b:widget id='BlogSearch1' locked='true' title='Search This Blog' type='BlogSearch' visible='true'>
            <b:includable id='main'><b:comment>위젯 틀만 남기고 아무것도 그리지 않는다</b:comment></b:includable>
          </b:widget>
        </b:section>

        <!-- 헤더 오른쪽은 메뉴 버튼만 -->
        <!-- 검색 즉답 아이콘 — search.js 가 국기 스위치 줄 맨 앞으로 옮긴다 -->
        <button aria-label='종목 검색 (단축키 /)' class='as-search-btn' data-as-search='' type='button'><svg aria-hidden='true' viewBox='0 0 24 24'><circle cx='11' cy='11' r='7'/><path d='M20 20l-3.5-3.5'/></svg>종목</button>

        <!-- 로그인 · 계정 버튼 = 전체 메뉴 맨 위 왼쪽(.menu-me-btn) -->

        <button class='nav-toggle' type='button' aria-controls='primary-menu' aria-expanded='false'>
          <svg viewBox='0 0 24 24' width='20' height='20' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round'>
            <path d='M3 6h18M3 12h18M3 18h18'/>
          </svg>
          <span class='sr-only'>메뉴 열기</span>
        </button>

      </div>
    </header>

    <div class='header-bar'></div>

    <main class='main-content'>
      <!-- 대시보드: 홈(미국) · 한국 홈에서 -->
      <b:if cond='(data:view.isHomepage or (data:view.isPage and data:view.title == &quot;__KR_HOME_TITLE__&quot;)) and !data:view.isLayoutMode'>
__DASHBOARD__
      </b:if>

      <!-- 게시글: 홈 하단의 최신 리포트 목록 / 글 보기 본문 -->
      <b:section class='page-body' id='page_body' name='Page Body' showaddelement='false'>
        <b:widget id='FeaturedPost1' locked='true' title='' type='FeaturedPost' visible='true'>
          <b:includable id='main'><b:comment>Newfact 테마에서는 표시하지 않음</b:comment></b:includable>
        </b:widget>

        <b:widget id='Blog1' locked='true' title='Blog Posts' type='Blog' visible='true'>
          <b:includable id='main'>
            <b:if cond='data:view.isSingleItem and !(data:view.isPage and data:view.title == &quot;__KR_HOME_TITLE__&quot;)'>
              <div class='post-shell'>
                <b:loop values='data:posts' var='post'>
                  <article class='post-outer-container'>
                    <b:include data='post' name='post'/>
                  </article>
                  <p class='post-nav'>
                    <b:comment>목록 버튼은 글의 연재(라벨)로 간다 — 고정 페이지는 홈으로, 아니면 데일리 리포트 목록.
                      오른쪽 끝 TOP 은 맨 위로.</b:comment>
                    <b:if cond='data:post.labels any (l =&gt; l.name == &quot;__KR_REPORT_LABEL__&quot;)'>
                      <a class='post-nav-list' href='/__KR_REPORT_LIST_PATH__'>목록</a>
                    <b:elseif cond='data:post.labels any (l =&gt; l.name == &quot;__PEOPLE_LABEL__&quot;)'/>
                      <a class='post-nav-list' href='/__PEOPLE_LIST_PATH__'>목록</a>
                    <b:elseif cond='data:post.labels any (l =&gt; l.name == &quot;주식 공부&quot;)'/>
                      <b:comment>주식 공부 = 댓글 · TOP 사이 가운데 `주식 공부 목록` 버튼 — 다른 글의 검은 목록 버튼은 숨긴 채</b:comment>
                      <a class='post-nav-list post-nav-study' href='/p/study.html'>주식 제대로 알기 목록</a>
                    <b:elseif cond='data:view.isPage'/>
                      <b:comment>고정 페이지 = 홈으로</b:comment>
                      <a class='post-nav-list' expr:href='data:blog.homepageUrl'>홈으로</a>
                    <b:else/>
                      <a class='post-nav-list' href='/__LIST_PATH__'>목록</a>
                    </b:if>
                    <button aria-label='맨 위로' class='post-nav-top' type='button'>TOP<svg aria-hidden='true' fill='none' height='22' stroke='currentColor' stroke-linecap='round' stroke-linejoin='round' stroke-width='1.6' viewBox='0 0 22 22' width='22'><circle cx='11' cy='11' r='10'/><path d='M11 15.5V7M7.5 10.5 11 7l3.5 3.5'/></svg></button>
                  </p>
                  <b:comment>댓글은 우리 것 — 테마 JS "댓글" IIFE 가 Firebase 로 그린다. 블로거 댓글(commentPicker)은 더 쓰지 않는다.</b:comment>
                  <section class='comments' expr:data-post-id='data:post.id' id='comments'><h3 class='comments-title'>댓글</h3></section>
                </b:loop>
              </div>
            <b:elseif cond='data:view.isHomepage or (data:view.isPage and data:view.title == &quot;__KR_HOME_TITLE__&quot;)'/>
              <b:comment>홈 · 한국 홈은 위 대시보드만 — 한국 홈 페이지 본문은 그리지 않는다.</b:comment>
            <b:else/>
              <section class='reports'>
                <div class='section-head'>
                  <h2 class='section-title'>
                    <b:if cond='data:view.isLabelSearch and data:view.search.label == &quot;데일리 브리핑&quot;'>미국 증시 리포트 목록
                    <b:elseif cond='data:view.isLabelSearch and data:view.search.label == &quot;__PEOPLE_LABEL__&quot;'/>인물 발언 목록
                    <b:elseif cond='data:view.isLabelSearch'/><data:view.search.label/> 목록
                    <b:else/><data:view.title.escaped/></b:if>
                  </h2>
                  <b:comment>제목 = 라벨 이름 + 목록(데일리 브리핑 = 미국 증시 리포트), 제목 옆 안내 줄 없음</b:comment>
                </div>
                <div class='post-grid'>
                  <b:loop values='data:posts' var='post'>
                    <article class='post-card'>
                      <b:comment>목록 카드 위 이미지는 두지 않는다 — 날짜 · 제목 · 요약만</b:comment>
                      <div class='post-card-body'>
                        <div class='post-card-meta'>
                          <b:eval expr='data:post.date format &quot;yyyy.MM.dd&quot;'/>
                        </div>
                        <h3 class='post-card-title'>
                          <a expr:href='data:post.url'><data:post.title/></a>
                        </h3>
                        <div class='post-card-snippet'>
                          <b:include data='post' name='postSnippet'/>
                        </div>
                      </div>
                    </article>
                  </b:loop>
                </div>
                <b:include name='postPagination'/>
              </section>
            </b:if>
          </b:includable>
__BLOG_INCLUDABLES__
        </b:widget>

        <b:widget id='PopularPosts1' locked='true' title='' type='PopularPosts' visible='true'>
          <b:includable id='main'><b:comment>Newfact 테마에서는 표시하지 않음</b:comment></b:includable>
        </b:widget>
      </b:section>
    </main>

    <!-- 댓글 · 푸터 안내 문단(매수 · 매도 권유 안 함)이 필요 없는 화면 — 사이트 안내 · 목록 · 본인 화면.
         no-comments = 테마 댓글 칸 · 글 끝 `댓글` 버튼 · 새 댓글(board.js, NF_BOARD_OFF) 모두 끔 / no-disclaimer = 푸터 안내 문단만 숨김.
         본문이 이미 그려진 뒤 · 푸터 · 댓글 코드보다 먼저 돌아야 해서 이 자리. 새 화면은 본문에 data-nf-board-off 를 넣으면 같이 꺼진다.
         CDATA 없이 쓴다(꺾쇠 · 앰퍼샌드 안 씀) — 목업 틀 · 팝업 기준표가 테마의 첫 CDATA 스크립트를 테마 JS 로 집는다 -->
    <script>
      (function () {
        var p = location.pathname, h = document.documentElement;
        var QUIET = ['/p/about.html', '/p/privacy.html', '/p/contact.html', '/p/board-rules.html',   /* 사이트 안내 */
                     '/p/nvda-report-guide.html', '/p/blog-page.html',                                /* 리포트 읽는 법 */
                     '/p/stock-lists.html', '/p/forecast-list.html', '/p/study.html',                 /* 목록 */
                     '/p/us-market-cap-top10.html', '/p/kr-market-cap-top10.html'];
        var brief = /\\/kr-market-news-\\d{4}-\\d{2}-\\d{2}\\.html$/.test(p);   /* Newfact 브리핑(날짜별 뉴스 목록) = 목록 화면 */
        var off = brief || QUIET.indexOf(p) !== -1 ||!!document.querySelector('.post-body [data-nf-board-off], .post-body [data-no-share]');
        var list = /^\\/search(\\/|$)/.test(p) || /^\\/\\d{4}\\/(\\d{2}\\/?)?$/.test(p);   /* 라벨 · 검색 목록 · 날짜 묶음 */
        if (off) { h.classList.add('no-comments'); window.NF_BOARD_OFF = true; }
        if (off || list || p === '/p/comment.html') h.classList.add('no-disclaimer');   /* 댓글 보기 화면 = 댓글은 그대로, 안내 문단만 뺌 */
      })();
    </script>
__FOOTER_BLOCK__

    <!-- 하단 고정 메뉴 — 주소 · 지금 칸은 테마 JS 가 채운다(나라 = 지금 페이지 · 고른 홈) -->
    <nav aria-label='주요 페이지' class='as-tabbar'>
      <a data-tab='home' href='/'><svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true' stroke-width='2.2'><path d='M4 11l8-7 8 7'/><path d='M6 10v10h12V10'/></svg><span>홈</span></a>
      <a data-tab='report' href='/search/label/%EB%8D%B0%EC%9D%BC%EB%A6%AC%20%EB%B8%8C%EB%A6%AC%ED%95%91'><svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true' stroke-width='2.2'><path d='M4 19h16'/><path d='M6 16l4-5 3 3 5-7'/></svg><span>증시 리포트</span></a>
      <a data-tab='stock' href='/p/stock-lists.html'><svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true' stroke-width='2.2'><path d='M4 20h16'/><path d='M7.5 16v-5M12 16V6M16.5 16v-8'/></svg><span>종목</span></a>
      <a data-tab='forecast' href='/p/forecast-list.html'><svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true' stroke-width='1.8'><path d='M12 3v18M7.5 21h9'/><path d='M4 7h16'/><path d='M6 7l-3 7h6zM18 7l-3 7h6z'/></svg><span>증시 전망</span></a>
      <a data-tab='my' href='/p/my.html'><svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true' stroke-width='2'><circle cx='12' cy='8.5' r='3.5'/><path d='M5 19.5c.9-3.3 3.6-5 7-5s6.1 1.7 7 5'/></svg><span>MY</span></a>
      <a data-set='b' data-tab='invest' hidden='hidden' href='/p/invest.html?v=me'><svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='none' stroke='currentColor' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true' stroke-width='2'><path d='M2 11.5l4-4 3 3 5-6'/><path d='M10.5 4.5H14v3.5'/></svg><span>모의투자</span></a>
      <a data-set='b' data-tab='myfc' hidden='hidden' href='/p/scenario.html?me=1'><svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='none' stroke='currentColor' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true' stroke-width='2'><circle cx='8' cy='8' r='5.5'/><circle cx='8' cy='8' r='2.5'/></svg><span>내 전망</span></a>
      <a data-set='b' data-tab='mynews' hidden='hidden' href='/p/my.html?v=news'><svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true' stroke-width='2'><path d='M4 5h12v14H6.5A2.5 2.5 0 0 1 4 16.5z'/><path d='M16 9h4v7.5a2.5 2.5 0 0 1-5 0'/><path d='M7.5 9h5M7.5 12.5h5M7.5 16h3'/></svg><span>뉴스</span></a>
    </nav>

    <!-- =================================================================
         보관용 위젯 — 화면에는 나오지 않지만 레이아웃 모드에서 관리 가능
         ================================================================= -->
    <div class='hidden-widgets'>
      <b:section class='clearboth' id='page_list_top' name='Page List (Top)' showaddelement='false'>
        <b:widget id='PageList1' locked='true' title='' type='PageList' visible='true'>
          <b:includable id='main'><b:comment>상단 메뉴는 테마가 직접 렌더링함</b:comment></b:includable>
        </b:widget>
      </b:section>

      <b:section ads='true' id='ads' name='Ads' showaddelement='false'>
        <b:widget id='AdSense1' locked='true' title='' type='AdSense' visible='true'>
          <b:includable id='main'><b:comment>미사용</b:comment></b:includable>
        </b:widget>
        <b:widget id='AdSense2' locked='true' title='' type='AdSense' visible='true'>
          <b:includable id='main'><b:comment>미사용</b:comment></b:includable>
        </b:widget>
      </b:section>

      <b:section id='sidebar_top' name='Sidebar (Top)'>
        <b:widget id='Profile1' locked='true' title='About Me' type='Profile' visible='true'>
          <b:includable id='main'><b:comment>미사용</b:comment></b:includable>
        </b:widget>
      </b:section>

      <b:section id='sidebar_bottom' name='Sidebar (Bottom)' preferred='yes'>
        <b:widget id='BlogArchive1' locked='false' title='' type='BlogArchive' visible='true'>
          <b:includable id='main'><b:comment>미사용</b:comment></b:includable>
        </b:widget>
        <b:widget id='Label1' locked='false' title='Labels' type='Label' visible='true'>
          <b:includable id='main'><b:comment>미사용</b:comment></b:includable>
        </b:widget>
        <b:widget id='ReportAbuse1' locked='true' title='' type='ReportAbuse' visible='true'>
          <b:includable id='main'><b:comment>미사용</b:comment></b:includable>
        </b:widget>
      </b:section>
    </div>

    <script>
      //<![CDATA[
__JS__
      //]]>
    </script>
    <script>
      //<![CDATA[
      window.AS_SEARCH_OPTS = { chat: false };   // 질문하기 버튼은 목업에서만
__SEARCH_JS__
      //]]>
    </script>
    <script>
      //<![CDATA[
__PC_LAYOUT_JS__
__INVEST_BAR_JS__
__CAUSE_CARD_JS__
      //]]>
    </script>
  </body>
</html>
"""

# 홈 · 목록의 검색 설명
# 특정 종목 이름은 넣지 않는다 — 종목별 리포트는 늘어날 수 있다
SITE_DESC = "오늘 달라진 것을 데이터로 찾아 시장 · 업종과 견주고, 확인된 사실만 전하는 미국 · 한국 증시 리포트"   #: 12-08 구글 AI 요약 오해(AI 질의응답) 대응 — 데이터로 찾는다는 뜻, Blogger 설정 검색 설명과 같은 문장 (138바이트, 150 안 — 한도는 바이트, 화면 숫자는 글자 수). 옛 11-10 문장(113바이트)

# 상단 메뉴 = 지금 있는 리포트 연재. (보이는 이름, 블로거 라벨)
# 엔비디아 리포트는 뺐다 — 2026-11-01 부터 날짜별 글 없이 종목 고정 페이지(시총 TOP 10 에서 들어감). 지난 글 목록 화면 · 목록 버튼은 아래 NVDA_LABEL 로 그대로
NAV_LABELS = [("미국 증시 리포트", "데일리 브리핑")]   # 트럼프 연재 메뉴 삭제

# 데일리 리포트 목록 화면. publish_blogger.LABELS 의 첫 라벨과 같아야 한다 —
# 파이프라인이 실제로 붙이는 라벨이라야 목록에 글이 잡힌다.
REPORT_LABEL = "데일리 브리핑"
LIST_PATH = "search/label/" + quote(REPORT_LABEL)

# 트럼프 SNS 트렌드 연재. experiments/trump-trend/report_title.LABELS 의 첫 라벨과 같아야 한다.
# 글 하단 '목록' 버튼과 라벨 목록 화면 제목이 이 라벨로 연재를 가른다.
TRUMP_LABEL = "트럼프 트렌드"
TRUMP_LIST_PATH = "search/label/" + quote(TRUMP_LABEL)

# 엔비디아 리포트 연재 (experiments/nvda-report/report_title.LABELS 의 첫 라벨). 목록 버튼이 데일리 목록으로 가던 것을 바로잡음 (2026-10-12)
NVDA_LABEL = "엔비디아"
NVDA_LIST_PATH = "search/label/" + quote(NVDA_LABEL)

# 한국 증시 리포트 연재 (experiments/kr-market-report/publish_report.LABEL). 글 아래 목록 버튼이 미국(데일리) 목록으로 가고, 라벨 목록 제목도 `미국 증시 리포트 목록` 이던 것
KR_REPORT_LABEL = "한국 증시 리포트"
KR_REPORT_LIST_PATH = "search/label/" + quote(KR_REPORT_LABEL)

# 인물 발언 (experiments/people-radar/render_html.LABELS 첫 라벨) = 인물 발언 목록, 미디어 데일리(experiments/media-daily/config.LABELS 첫 라벨) = 홈으로
PEOPLE_LABEL = "인물 발언"
PEOPLE_LIST_PATH = "search/label/" + quote(PEOPLE_LABEL)
MEDIA_LABEL = "미디어 데일리"


def nav_items():
    # 전체 메뉴 줄 — 미국 · 한국 홈 버튼은 템플릿(.menu-mk)에 직접.
    # 주소는 '/' 로 시작 (2026-11-09): 폰 화면(?m=1)에서 homepageUrl 이 `/?m=1` 이라 `/?m=1p/...` 로 붙어 메뉴 · 목록이 모두 홈으로 갔다
    return """          <details class='menu-grp' open='open'><summary><span>시장</span><em>리포트 · 전망 · 이슈 · 종목</em><svg class="mc" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></summary><div class='menu-grp-b'>
          <div class='menu-row'><a class='nav-item' data-latest='데일리 브리핑' href='/search/label/%EB%8D%B0%EC%9D%BC%EB%A6%AC%20%EB%B8%8C%EB%A6%AC%ED%95%91'><svg class="mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d='M4 19h16'/><path d='M6 16l4-5 3 3 5-7'/></svg><span>미국 증시 리포트</span></a><a class='menu-past' href='/search/label/%EB%8D%B0%EC%9D%BC%EB%A6%AC%20%EB%B8%8C%EB%A6%AC%ED%95%91'>지난 리포트</a></div>
          <div class='menu-row'><a class='nav-item' data-latest='한국 증시 리포트' href='/search/label/%ED%95%9C%EA%B5%AD%20%EC%A6%9D%EC%8B%9C%20%EB%A6%AC%ED%8F%AC%ED%8A%B8'><svg class="mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d='M4 19h16'/><path d='M6 16l4-5 3 3 5-7'/></svg><span>한국 증시 리포트</span></a><a class='menu-past' href='/search/label/%ED%95%9C%EA%B5%AD%20%EC%A6%9D%EC%8B%9C%20%EB%A6%AC%ED%8F%AC%ED%8A%B8'>지난 리포트</a></div>
          <div class='menu-row'><a class='nav-item' data-latest='증시 시황' href='/search/label/%EC%A6%9D%EC%8B%9C%20%EC%8B%9C%ED%99%A9'><svg class="mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x='4' y='3.5' width='16' height='17' rx='2'/><path d='M8 8.5h8M8 12.5h8M8 16.5h5'/></svg><span>증시 시황</span></a><a class='menu-past' href='/search/label/%EC%A6%9D%EC%8B%9C%20%EC%8B%9C%ED%99%A9'>지난 시황</a></div>
          <div class='menu-row'><a class='nav-item' href='/p/forecast-list.html'><svg class="mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d='M12 3v18M7.5 21h9'/><path d='M4 7h16'/><path d='M6 7l-3 7h6zM18 7l-3 7h6z'/></svg><span>증시 전망</span></a></div>
          <div class='menu-row'><a class='nav-item' href='/p/scenario.html'><svg class="mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx='9' cy='8' r='3.2'/><path d='M3 19c.7-3 3-4.6 6-4.6 1.2 0 2.3.2 3.2.7'/><path d='M13.5 19l3-3.5 2 1.8 3-4'/></svg><span>투자자 전망</span></a></div>
          <details class='menu-acc'><summary><svg class="mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d='M12 3.5c.6 3 4.5 4.8 4.5 9.5a4.5 4.5 0 0 1-9 0c0-2.2 1-3.6 2.2-4.6.1 1.7.8 2.8 2 3.1-.6-2.6-.3-5.4.3-8z'/></svg><span>Hot Issue</span><svg class="mc" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></summary><div class='menu-acc-b'><a class='nav-item' href='/p/issue-iran.html'>이란 전쟁</a><a class='nav-item' href='/p/issue-tariff.html'>관세</a><a class='nav-item' href='/p/issue-export.html'>반도체 수출 통제</a><a class='nav-item' href='/p/issue-nvidia-ceo.html'>엔비디아 CEO 복귀</a></div></details>
          <div class='menu-row'><a class='nav-item' href='/p/stock-lists.html'><svg class="mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d='M4 20h16'/><path d='M7.5 16v-5M12 16V6M16.5 16v-8'/></svg><span>종목 목록</span></a></div>
          </div></details>
          <details class='menu-grp'><summary><span>뉴스</span><em>뉴스 · 칼럼 · 발언</em><svg class="mc" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></summary><div class='menu-grp-b'>
          <div class='menu-row'><a class='nav-item' href='/search/label/Newfact%20%EB%89%B4%EC%8A%A4'><svg class="mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d='M4 5h12v14H6.5A2.5 2.5 0 0 1 4 16.5z'/><path d='M16 9h4v7.5a2.5 2.5 0 0 1-5 0'/><path d='M7.5 9h5M7.5 12.5h5M7.5 16h3'/></svg><span><span class='brand-word'>Newfact</span> 뉴스</span></a></div>
          <div class='menu-row'><a class='nav-item' href='/p/columns.html'><svg class="mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d='M5 19.5v-3.2L15.6 5.7a2.1 2.1 0 0 1 3 3L8 19.5z'/><path d='M13.8 7.5l3 3'/><path d='M12.5 19.5H19'/></svg><span><span class='brand-word'>Newfact</span> 칼럼</span></a></div>
          <div class='menu-row'><a class='nav-item' data-latest='인물 발언' href='/search/label/%EC%9D%B8%EB%AC%BC%20%EB%B0%9C%EC%96%B8'><svg class="mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect height='11' rx='3' width='6' x='9' y='3'/><path d='M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7'/></svg><span>주요 인물 발언</span></a><a class='menu-past' href='/search/label/%EC%9D%B8%EB%AC%BC%20%EB%B0%9C%EC%96%B8'>지난 발언</a></div>
          </div></details>
          <details class='menu-grp'><summary><span>MY · 모의투자 · 내 전망</span><em>투자 · 순위</em><svg class="mc" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></summary><div class='menu-grp-b'>
          <div class='menu-row'><a class='nav-item' href='/p/my.html'><svg class="mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx='12' cy='8.5' r='3.5'/><path d='M5 19.5c.9-3.3 3.6-5 7-5s6.1 1.7 7 5'/></svg><span>MY</span></a></div>
          <div class='menu-row'><a class='nav-item' href='/p/invest.html?v=me'><svg class="mi" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d='M2 11.5l4-4 3 3 5-6'/><path d='M10.5 4.5H14v3.5'/></svg><span>모의투자</span></a></div>
          <div class='menu-row'><a class='nav-item' href='/p/scenario.html?me=1'><svg class="mi" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx='8' cy='8' r='5.5'/><circle cx='8' cy='8' r='2.5'/></svg><span>내 전망</span></a></div>
          <div class='menu-row'><a class='nav-item' href='/p/invest.html'><svg class="mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d='M3.8 6l3.4 11h9.6l3.4-11-4.8 4.5L12 4.5l-3.4 6z'/><path d='M7.2 20.5h9.6'/></svg><span>모의투자 순위</span></a></div>
          <div class='menu-row'><a class='nav-item' href='/p/investors.html'><svg class="mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx='9' cy='8.5' r='3.2'/><path d='M3 19c.7-3 3-4.6 6-4.6s5.3 1.6 6 4.6'/><path d='M15.5 5.6a3 3 0 0 1 0 5.8M17.5 14.8c1.8.6 3 2 3.5 4.2'/></svg><span><span class='brand-word'>Newfact</span> 가상 투자자</span></a></div>
          </div></details>
          <details class='menu-grp'><summary><span>공부 · 토론</span><em>공부 · 투자법 · 토론방</em><svg class="mc" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></summary><div class='menu-grp-b'>
          <div class='menu-row'><a class='nav-item' href='/p/study.html'><svg class="mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d='M2.5 9.5L12 5l9.5 4.5L12 14z'/><path d='M6.5 11.5v4.5c0 1.3 2.5 2.5 5.5 2.5s5.5-1.2 5.5-2.5v-4.5'/><path d='M21.5 9.5v5'/></svg><span>주식 공부</span></a></div>
          <div class='menu-row'><a class='nav-item' href='/p/methods.html'><svg class="mi" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx='8' cy='8' r='5.5'/><circle cx='8' cy='8' r='2.5'/></svg><span>시장의 투자법들</span></a></div>
          <div class='menu-row'><a class='nav-item' href='/p/board.html'><svg class="mi" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d='M4.5 4.5h13a2 2 0 0 1 2 2v7.5a2 2 0 0 1-2 2H10l-4 3.5v-3.5H4.5a2 2 0 0 1-2-2V6.5a2 2 0 0 1 2-2z'/><path d='M8.5 10.25h.01M13.5 10.25h.01' stroke-width='2.4'/></svg><span>토론방</span></a></div>
          </div></details>
          <b:comment>관리자 줄 — 블로그 주인이 구글 로그인한 기기에서만 보인다(localStorage as-admin, 방문자 요청 0). 누르면 Firebase ID 토큰을 운영 Worker 로 POST</b:comment>
          <div class='menu-row menu-admin' hidden='hidden'><a class='nav-item' href='https://ops.newfact.app/' rel='nofollow'>운영 현황</a></div>
          <div class='menu-site'><a href='/p/about.html'>소개</a><i>·</i><a href='/p/terms.html'>이용약관</a><i>·</i><a class='fl-privacy' href='/p/privacy.html'>개인정보처리방침</a><i>·</i><a href='/p/contact.html'>문의</a></div>"""


TOP10_SLUG, TOP10_NAME = "us-market-cap-top10", "시총 TOP 10"
FORECAST_SLUG, FORECAST_NAME = "forecast-list", "증시 전망"
# 한국 홈 고정 페이지 — 테마는 제목으로 알아본다(Blogger 조건식에서 주소 비교가 불안정). 제목을 바꾸면 페이지 제목도 같이 (experiments/home-split/publish_korea_home.py)
KR_HOME_SLUG, KR_HOME_TITLE = "korea", "한국 증시 · 종목 주가"


def blog_includables(backup_path="index.indie-backup.html"):
    """기존 테마의 Blog1 위젯에서 main 이외의 includable 을 그대로 가져온다.

    글 렌더링(post/postBody/postFooter)과 댓글(comments/threadedComments) 로직은
    Blogger 가 검증한 기존 구현을 재사용하는 편이 안전하다.
    """
    src = io.open(backup_path, encoding="utf-8").read()
    m = re.search(
        r"<b:widget id='Blog1'.*?</b:widget>", src, re.S
    )
    if not m:
        sys.exit("[build_theme] 백업에서 Blog1 위젯을 찾을 수 없습니다.")
    widget = m.group(0)

    # main 은 새로 쓰므로 제외하고, 나머지 includable 만 추출
    blocks = re.findall(
        r"(<b:includable id='(?!main')[^>]*>.*?</b:includable>|<b:includable id='(?!main')[^>]*/>)",
        widget,
        re.S,
    )
    if len(blocks) < 20:
        sys.exit(f"[build_theme] Blog1 includable 추출이 부족합니다 ({len(blocks)}개).")
    # 글 보기 제목은 h1. 원래 테마는 h3. 모양은 .post-title 클래스라 그대로
    for i, b in enumerate(blocks):
        if b.startswith("<b:includable id='postTitle'"):
            if "<h3 class='post-title entry-title'>" not in b:
                sys.exit("[build_theme] postTitle 의 h3 제목을 찾을 수 없습니다.")
            blocks[i] = b.replace("<h3 class='post-title entry-title'>", "<h1 class='post-title entry-title'>").replace("</h3>", "</h1>")
    return "\n".join("          " + b.strip() for b in blocks), len(blocks)


def indent(text, spaces):
    pad = " " * spaces
    return "\n".join(pad + line if line.strip() else line for line in text.split("\n"))


# PC 글자 — 네이버 블로그 글(스마트에디터 ONE) 기준 (: "blog.naver.com/lmkek41/224417597667 화면 참고해서 폰트 적용,
# 본문 폰트 사이즈도 이것으로, 행간은 기존보다 늘었어, 폰트 두께는 1단계 두껍게" — PC 만).
# 그 글: 나눔바른고딕(se-ff-nanumbarungothic) · 본문 16px(se-fs-fs16) · 행간 2.0 · 자간 0.
# 그래서 본문 19 → 16, 16px 보다 큰 글자는 같은 비율(16/19)로 줄이되 16 아래로는 내리지 않는다(17 · 18 → 16). 16px 이하는 그대로.
# 문단 글(행간이 글자의 1.6배 이상)은 행간 = 글자 × 2.0, 한 줄짜리 글은 글자와 같은 비율로.
# 굵기: 나눔바른고딕은 Regular 다음이 Bold 라 Medium 이 없다 → 아주 얇은 윤곽선(0.25px)으로 한 단계 두껍게 보이게 (사용자 선택).
# (같은 날 앞서: 본문 16 · 16/19 → 네이버 뉴스 기사 17 · 행간 1.56 · 자간 -0.3 → 지금)
# 손으로 적지 않고 빌드 때 테마 CSS 를 읽어 만든다 — 새로 넣는 큰 글자도 PC 에서 같이 줄어든다.
# 모바일 · 태블릿(900px 이하)용 규칙은 읽지 않고, 결과는 모두 @media (min-width: 901px) 안이다(@font-face 만 밖 — 쓰일 때만 내려받는다).
PC_MIN = 901
PC_BODY = 16
PC_RATIO = PC_BODY / 19
PC_PARA_LH = 2.0           # 네이버 블로그 본문 문단 line-height:2.0
PC_FONT = "'AS Num', 'AS Barun', 'NanumBarunGothic', 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif"
PC_STROKE = "0.25px"       # 한 단계 두껍게 (Medium 대신)
BARUN = "https://hangeul.pstatic.net/hangeul_static/webfont/NanumBarunGothic/"   # 네이버 한글 글꼴 공식 배포
PC_FIXED = {".post-title": (27, 35), ".post-card-title": (14, None)}
PC_KEEP = {".rt-pop-body"}   # 폰에서도 줄이지 않는 규칙 — 팝업 글은 폰도 19/28 하나   # 글 제목 28 · 36 (네이버 뉴스 기사 제목, 같은 날)
PC_AFTER = {".news-item a": ['  body[data-home-mkt="kr"] #news-list .news-item a { line-height: 30px; }']}   # 그 선택자 바로 뒤에 붙는 PC 전용 줄
POST_INLINE_SIZES = (17, 18, 19, 20, 21, 22, 26, 28)   # 리포트 렌더러가 본문에 인라인으로 넣는 16 초과 크기
POST_INLINE_LH = {27: 19, 28: 22, 32: 18, 34: 19}       # 렌더러 인라인 행간 → 그 행간을 쓰는 글자 크기


def _half(x):
    v = round(x * 2) / 2
    return f"{v:g}px"


def _pc_size(size):
    return max(float(PC_BODY), round(size * PC_RATIO * 2) / 2)


def _pc_lh(size, lh):
    new = _pc_size(size)
    return new * PC_PARA_LH if lh / size >= 1.6 else lh * new / size


def pc_type_css(css):
    """16px 초과 font-size 규칙을 PC 에서 네이버 기사 기준(본문 17)으로 줄이는 CSS. 같은 선택자는 마지막 선언 기준."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    rules = {}   # 선택자 → (크기, 행간, !important) — 순서 유지, 같은 선택자는 나중 것이 이긴다

    def walk(text, skip):
        i = 0
        while i < len(text):
            j = text.find("{", i)
            if j < 0:
                return
            head = text[i:j].strip()
            depth, k = 1, j + 1
            while depth and k < len(text):
                depth += {"{": 1, "}": -1}.get(text[k], 0)
                k += 1
            body = text[j + 1:k - 1]
            if head.startswith("@media"):
                walk(body, skip or "max-width" in head or "prefers-reduced-motion" in head)
            elif head.startswith("@"):
                pass   # @keyframes 등
            elif not skip:
                fs = re.search(r"(?<![-\w])font-size:\s*([\d.]+)px\s*(!important)?", body)
                if fs:
                    lh = re.search(r"(?<![-\w])line-height:\s*([\d.]+)px", body)
                    rules.pop(head, None)
                    rules[head] = (float(fs.group(1)), float(lh.group(1)) if lh else None, bool(fs.group(2)))
            i = k

    walk(css, False)
    out = []
    for sel, (size, lh, imp) in rules.items():
        if size <= 16 or sel in PC_KEEP:
            continue
        bang = " !important" if imp else ""
        if sel in PC_FIXED:
            fs_, lh_ = PC_FIXED[sel]
            out.append(f"  {sel} {{ font-size: {fs_}px{bang}; line-height: {lh_}px{bang}; }}" if lh_ else f"  {sel} {{ font-size: {fs_}px{bang}; }}")
            continue
        decl = f"font-size: {_pc_size(size):g}px{bang};"
        if lh:
            decl += f" line-height: {_half(_pc_lh(size, lh))}{bang};"
        out.append(f"  {sel} {{ {decl} }}")
        out.extend(PC_AFTER.get(sel, []))
    # 리포트 본문의 인라인 크기 (렌더러 style="font-size:19px" 등) — 테마 규칙보다 이기도록 !important
    for n in POST_INLINE_SIZES:
        out.append(f'  .post-body [style*="font-size:{n}px"], .post-body [style*="font-size: {n}px"] {{ font-size: {_pc_size(n):g}px !important; }}')
    for n, size in POST_INLINE_LH.items():
        new_lh = round(_pc_lh(size, n) * 2) / 2
        out.append(f'  .post-body [style*="line-height:{n}px"], .post-body [style*="line-height: {n}px"] {{ line-height: {new_lh:g}px !important; }}')
        # 글머리표 점(design_kit.dot_li)은 첫 줄 가운데 = (행간 − 점) / 2 — 행간이 줄면 점도 올린다
        for dot in (2, 3):
            out.append(f'  .post-body li[style*="line-height:{n}px"] > span[style*="height:{dot}px"][style*="margin-top:{(n - dot) // 2}px"]'
                       f' {{ margin-top: {round((new_lh - dot) / 2)}px !important; }}')
    # 테마의 3px 점 — 본문 행간(17 × 1.56 = 26.5)의 첫 줄 가운데
    out.append(f"  .report-columns li::before {{ margin-top: {round((round(PC_BODY * PC_PARA_LH * 2) / 2 - 3) / 2)}px; }}")
    # 글꼴 — 나눔바른고딕. 테마의 글꼴 변수와 리포트 본문 인라인 글꼴(design_kit.WRAP_OPEN)을 바꾼다. 숫자 칸은 그대로
    out.append(f"  :root {{ --sans: {PC_FONT}; --report-font: {PC_FONT}; }}")
    out.append("  .logo-word { font-family: 'Noto Sans KR', sans-serif; }")   # 로고 글자는 그대로
    out.append("  .post-body [style*=\"font-family\"]:not([style*=\"monospace\"]):not([data-brand-font]) { font-family: var(--report-font) !important; }")
    # 브랜드 `AlphaScope`(render_html.brand_mark · 강조 카드 질문) = 로고 글꼴 그대로 ·
    # 문장 속 브랜드는 둘레 글자 − 2 — 둘레가 PC 크기로 줄면 브랜드도 PC 둘레 − 2 (data-brand-font = 둘레 px)
    out.append("  .post-body [data-brand-font] { font-family: 'Noto Sans KR', sans-serif !important; }")
    for n in POST_INLINE_SIZES:
        out.append(f'  .post-body [data-brand-font="{n}"] {{ font-size: {round(_pc_size(n)) - 3}px !important; }}')
    out.append(f"  body {{ -webkit-text-stroke: {PC_STROKE}; }}")
    face = ("@font-face {{ font-family: 'AS Barun'; font-weight: {w}; font-display: swap; "
            "src: url({u}NanumBarunGothicWeb{s}.woff) format('woff'); }}")
    return ("/* PC 글자 — build_theme.pc_type_css 가 만든다. 직접 고치지 말 것 */\n"
            + face.format(w=400, u=BARUN, s="") + "\n" + face.format(w=700, u=BARUN, s="Bold") + "\n"
            f"@media (min-width: {PC_MIN}px) {{\n" + "\n".join(out) + "\n}")


def firebase_web_key():
    """Firebase 웹 키 — 원본(alphaflow-home.html)에는 자리표 __NF_FIREBASE_KEY__ 만 둔다.
    테마를 만들 때 환경 변수 NF_FIREBASE_KEY, 없으면 지금 index.html 에 든 키로 채운다."""
    key = os.environ.get("NF_FIREBASE_KEY", "")
    if not key and os.path.exists(TARGET):
        m = re.search(r"AIza[0-9A-Za-z_\-]{35}", io.open(TARGET, encoding="utf-8").read())
        key = m.group(0) if m else ""
    if not key:
        sys.exit("[build_theme] Firebase 웹 키가 없습니다 — 환경 변수 NF_FIREBASE_KEY 를 주거나 키가 든 index.html 옆에서 돌리십시오.")
    return key


def build_theme(parts, check=False):
    """블로거에 붙여넣는 테마 XML 을 만든다."""
    includables, n = blog_includables()
    # 공유 버튼: 제목 아래(headerByline)에는 두지 않고 본문 아래(postFooter)에만
    includables = includables.replace(
        "<b:include cond='data:view.isMultipleItems or data:widgets.Blog.first.headerByline.items.share' data='{ shareButtonClass: &quot;post-share-buttons-top&quot;, overridden: true }' name='maybeAddShareButtons'/>",
        "<b:comment>공유 버튼은 본문 아래(postFooter)에만 둔다</b:comment>")
    includables = includables.replace("post-share-buttons-bottom invisible", "post-share-buttons-bottom")

    out = TEMPLATE
    out = out.replace("__CSS__", parts["css"])
    out = out.replace("__BLOGGER_CSS__", BLOGGER_CSS.strip() + "\n\n" + pc_type_css(parts["css"] + "\n" + BLOGGER_CSS))
    out = out.replace("__NAV_ITEMS__", nav_items())
    out = out.replace("__KR_HOME_SLUG__", KR_HOME_SLUG).replace("__KR_HOME_TITLE__", html_mod.escape(KR_HOME_TITLE, quote=True))
    out = out.replace("__SITE_DESC__", html_mod.escape(SITE_DESC, quote=True))
    out = out.replace("__LIST_PATH__", LIST_PATH)
    out = out.replace("__TRUMP_LABEL__", TRUMP_LABEL)
    out = out.replace("__TRUMP_LIST_PATH__", TRUMP_LIST_PATH)
    out = out.replace("__NVDA_LABEL__", NVDA_LABEL)
    out = out.replace("__NVDA_LIST_PATH__", NVDA_LIST_PATH)
    out = out.replace("__KR_REPORT_LABEL__", KR_REPORT_LABEL)
    out = out.replace("__KR_REPORT_LIST_PATH__", KR_REPORT_LIST_PATH)
    out = out.replace("__PEOPLE_LABEL__", PEOPLE_LABEL)
    out = out.replace("__PEOPLE_LIST_PATH__", PEOPLE_LIST_PATH)
    out = out.replace("__MEDIA_LABEL__", MEDIA_LABEL)
    out = out.replace("__DASHBOARD__", indent(to_xml_attrs(parts["dashboard"]), 6))
    out = out.replace("__BLOG_INCLUDABLES__", includables)
    out = out.replace(
        "__FOOTER_BLOCK__",
        indent(footer_with_attribution(to_xml_attrs(parts["footer"])), 4),
    )
    out = out.replace("__JS__", indent(parts["js"], 6))
    search_css = io.open(SEARCH_CSS, encoding="utf-8").read().strip()
    search_js = io.open(SEARCH_JS, encoding="utf-8").read().strip()
    if "]]>" in search_css + search_js:
        sys.exit("[build_theme] 검색 CSS/JS 안에 ']]>' — CDATA 가 끊긴다")
    out = out.replace("__SEARCH_CSS__", search_css)
    out = out.replace("__SEARCH_JS__", indent(search_js, 6))
    pc_css = io.open(PC_LAYOUT_CSS, encoding="utf-8").read().strip()
    pc_js = io.open(PC_LAYOUT_JS, encoding="utf-8").read().strip()
    if "]]>" in pc_css + pc_js:
        sys.exit("[build_theme] PC 배치 CSS/JS 안에 ']]>' — CDATA 가 끊긴다")
    out = out.replace("__PC_LAYOUT_CSS__", pc_css)
    out = out.replace("__PC_LAYOUT_JS__", indent(pc_js, 6))
    out = out.replace("__INVEST_BAR_JS__", indent(io.open(INVEST_BAR_JS, encoding="utf-8").read().strip(), 6))
    out = out.replace("__CAUSE_CARD_JS__", indent(io.open(CAUSE_CARD_JS, encoding="utf-8").read().strip(), 6))

    out = out.replace("__NF_FIREBASE_KEY__", firebase_web_key())
    # 남은 플레이스홀더 확인
    left = re.findall(r"__[A-Z_]+__", out)
    if left:
        sys.exit(f"[build_theme] 치환되지 않은 플레이스홀더: {set(left)}")

    # XML 검증 (CDATA 안의 CSS/JS 는 파서가 통째로 넘긴다)
    try:
        ET.fromstring(out.split("<!DOCTYPE html>", 1)[1])
    except ET.ParseError as e:
        ln, col = e.position
        line = out.split("<!DOCTYPE html>", 1)[1].split("\n")[ln - 1]
        sys.exit(f"[build_theme] XML 오류 {e}\n  {line[max(0, col - 70):col + 70]!r}")

    if check:
        check_theme(out)
        return
    io.open(TARGET, "w", encoding="utf-8", newline="\n").write(out)
    print(f"{TARGET} 생성 완료 — {out.count(chr(10)) + 1}줄, Blog1 includable {n}개 재사용, XML 검증 통과")


def check_theme(out):
    """다시 만든 테마와 지금 index.html 을 대조한다. 다르면 다른 곳을 보여 주고 종료 코드 1."""
    import difflib
    now = io.open(TARGET, encoding="utf-8").read() if os.path.exists(TARGET) else ""
    if now == out:
        print(f"[build_theme] {TARGET} = 원본으로 다시 만든 것과 같음")
        return
    a, b = now.split("\n"), out.split("\n")
    hunks = [o for o in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o[0] != "equal"]
    print(f"[build_theme] {TARGET} 이 원본으로 다시 만든 것과 {len(hunks)}군데 다릅니다 (< 지금 index.html · > 원본으로 만든 것)")
    for tag, i1, i2, j1, j2 in hunks[:8]:
        print(f"  --- {TARGET} {i1 + 1}줄")
        for x in a[i1:i2][:3]:
            print("  < " + x.strip()[:110])
        for x in b[j1:j2][:3]:
            print("  > " + x.strip()[:110])
    if len(hunks) > 8:
        print(f"  … 나머지 {len(hunks) - 8}군데")
    print("  index.html 만 고쳤으면 → 그 수정을 원본(alphaflow-home.html · build_theme.py · experiments/site-search/ · experiments/home-split/pc-layout.*)에 옮기고 python build_theme.py")
    print("  원본만 고쳤으면 → python build_theme.py 로 index.html 을 다시 만들어 같이 커밋")
    sys.exit(1)


def footer_with_attribution(footer_html):
    """푸터 안에 Attribution1 위젯 섹션을 넣는다 (Blogger 필수 위젯)."""
    attribution = (
        "  <b:section class='attribution' id='footer' name='Footer' showaddelement='false' tag='div'>\n"
        "    <b:widget id='Attribution1' locked='true' title='' type='Attribution' visible='true'>\n"
        '      <b:widget-settings>\n'
        "        <b:widget-setting name='copyright'/>\n"
        '      </b:widget-settings>\n'
        "      <b:includable id='main' var='this'>\n"
        "        <div class='footer-row'><nav aria-label='사이트 안내' class='footer-links'><a href='/p/about.html'>소개</a><i>·</i><a href='/p/terms.html'>이용약관</a><i>·</i><a class='fl-privacy' href='/p/privacy.html'>개인정보처리방침</a><i>·</i><a href='/p/contact.html'>문의</a></nav><p class='footer-copy'>\n"
        "          <b:if cond='data:copyright != &quot;&quot;'>\n"
        '            <data:copyright/>\n'
        '          <b:else/>\n'
        "            © 2026 <span class='brand-word'>Newfact</span>. All rights reserved.\n"
        '          </b:if>\n'
        '        </p></div>\n'
        '      </b:includable>\n'
        '    </b:widget>\n'
        '  </b:section>\n'
    )
    # 정적 링크 줄 · copyright 문단(footer-row)을 Attribution 위젯으로 교체
    return re.sub(
        r"  <div class='footer-row'>.*?</p></div>\n",
        attribution,
        footer_html,
        flags=re.S,
    )



# ==========================================================================
#  preview.html — 브라우저로 여는 디자인 확인용
# ==========================================================================
#
#  index.html 은 블로거 XML 이라 브라우저가 <b:widget> 을 렌더링하지 못한다.
#  그래서 같은 CSS 에 더미 콘텐츠를 채운 평범한 HTML 을 따로 뽑는다.
#  확인 대상은 배치·여백·크기이므로 데이터는 전부 고정 목업이다.

PREVIEW_CSS = """
/* ==========================================================================
   preview.html 전용 — 테마(index.html)에는 들어가지 않는다
   ========================================================================== */

/* 뷰 전환: 홈 / 목록 / 글 보기.
   홈은 글 목록을 내지 않는다 — 오늘 리포트는 상단 브리핑이 대신한다. */
body[data-pv-view="home"] #pv-post,
body[data-pv-view="home"] #pv-reports { display: none; }
body[data-pv-view="list"] #pv-dashboard,
body[data-pv-view="list"] #pv-post { display: none; }
body[data-pv-view="post"] #pv-dashboard,
body[data-pv-view="post"] #pv-reports { display: none; }

.pv-bar {
  position: fixed;
  right: 16px;
  bottom: 16px;
  z-index: 9999;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 7px 8px;
  background: rgba(15, 23, 42, .93);
  border-radius: 10px;
  box-shadow: 0 8px 24px rgba(15, 23, 42, .28);
  font: 500 12px/1 system-ui, -apple-system, 'Segoe UI', sans-serif;
  color: #E2E8F0;
}
.pv-bar-label { padding: 0 4px; font-size: 12px; font-weight: 700; letter-spacing: 1px; color: #64748B; }
.pv-bar button {
  padding: 6px 11px;
  background: transparent;
  border: 1px solid rgba(226, 232, 240, .22);
  border-radius: 6px;
  font: inherit;
  color: #E2E8F0;
  cursor: pointer;
}
.pv-bar button:hover { border-color: rgba(226, 232, 240, .55); }
.pv-bar button[aria-pressed="true"] { background: #FFFFFF; border-color: #FFFFFF; color: #0F172A; }
.pv-bar-w {
  min-width: 54px;
  padding-left: 4px;
  font-variant-numeric: tabular-nums;
  text-align: right;
  color: #94A3B8;
}
@media print { .pv-bar { display: none; } }
"""


def _svg_data_uri(top, bottom):
    """오프라인에서도 뜨는 인라인 SVG 커버.

    실제 커버 이미지와 같은 1024x400 비율이라 카드에서 잘리는 정도까지 볼 수 있다.
    """
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1024 400'>"
        "<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>"
        "<stop offset='0' stop-color='{0}'/><stop offset='1' stop-color='{1}'/>"
        "</linearGradient></defs>"
        "<rect width='1024' height='400' fill='url(#g)'/>"
        "<circle cx='838' cy='96' r='150' fill='#FFFFFF' opacity='.14'/>"
        "<circle cx='150' cy='330' r='96' fill='#FFFFFF' opacity='.10'/>"
        "<path d='M0 300 L205 244 L400 286 L620 178 L822 232 L1024 148' fill='none' "
        "stroke='#FFFFFF' stroke-width='11' stroke-linecap='round' stroke-linejoin='round' "
        "opacity='.55'/>"
        "</svg>"
    ).format(top, bottom)
    return "data:image/svg+xml," + quote(svg, safe="")


def _avatar_data_uri(fill):
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 36 36'>"
        "<rect width='36' height='36' fill='{0}'/>"
        "<circle cx='18' cy='14' r='6' fill='#FFFFFF' opacity='.85'/>"
        "<path d='M6 36c0-7 5.4-11 12-11s12 4 12 11z' fill='#FFFFFF' opacity='.85'/>"
        "</svg>"
    ).format(fill)
    return "data:image/svg+xml," + quote(svg, safe="")


# 카드가 깨지기 쉬운 경우를 일부러 섞었다.
# 긴 제목(줄바꿈) / 커버 없는 글(그라데이션 대체) / 짧은 스니펫.
PREVIEW_POSTS = [
    {
        "date": "2026.09.03",
        "title": "미국 증시 리포트 — 나스닥 사상 최고치 경신, 반도체와 소프트웨어가 함께 끌어올린 하루",
        "snippet": "3대 지수가 모두 상승 마감했습니다. 나스닥은 1.4% 오르며 사상 최고치를 다시 썼고, "
                   "반도체 섹터가 지수 상승분의 절반 이상을 설명했습니다.",
        "cover": ("#2563EB", "#7DD3FC"),
    },
    {
        "date": "2026.09.02",
        "title": "연준 의사록 공개 앞두고 관망세, 러셀 2000만 나 홀로 약세",
        "snippet": "중소형주 지수가 0.6% 밀리며 대형주와 온도차를 보였습니다. 금리 민감도가 높은 종목군에서 "
                   "차익 실현 물량이 나왔습니다.",
        "cover": ("#0EA5E9", "#A7F3D0"),
    },
    {
        "date": "2026.09.01",
        "title": "9월 첫 거래일, 에너지 섹터 반등",
        "snippet": "유가가 배럴당 3% 오르며 에너지 섹터가 시장을 앞섰습니다.",
        "cover": None,  # 커버 이미지가 없는 글 — .post-card-img 그라데이션 대체 확인용
    },
    {
        "date": "2026.08.29",
        "title": "8월 마지막 거래일 요약과 9월 관전 포인트",
        "snippet": "8월 한 달간 S&P 500은 2.8% 상승했습니다. 9월에는 고용지표와 CPI 발표가 몰려 있어 "
                   "변동성이 커질 수 있습니다. 특히 둘째 주에 이벤트가 집중됩니다.",
        "cover": ("#6366F1", "#FBCFE8"),
    },
    {
        "date": "2026.08.28",
        "title": "빅테크 실적 시즌 마무리, 가이던스는 엇갈렸다",
        "snippet": "클라우드 매출 성장률이 시장 기대를 웃돈 반면, 광고 부문 전망은 보수적이었습니다.",
        "cover": ("#F59E0B", "#FDE68A"),
    },
    {
        "date": "2026.08.27",
        "title": "VIX 15선 회복, 위험 선호 심리 재점화",
        "snippet": "변동성 지수가 다시 15선을 회복하며 위험 자산 선호가 살아났습니다.",
        "cover": ("#14B8A6", "#BAE6FD"),
    },
]

PREVIEW_COMMENTS = [   # 우리 댓글(Firestore 문서)과 같은 꼴 — avatar 는 미리보기용 색 (2026-10-14)
    {"id": "c1", "uid": "u1", "name": "김투자", "avatar": "#2563EB", "parent": "", "created": "2026-09-03T00:12:00Z",
     "text": "반도체 비중 확대 의견 잘 봤습니다. 다만 밸류에이션 부담은 어떻게 보시나요?"},
    {"id": "c2", "uid": "owner", "name": "Newfact", "avatar": "#DD0000", "parent": "c1", "created": "2026-09-03T01:04:00Z",
     "text": "선행 PER 기준으로는 5년 평균을 웃돌지만, 실적 상향 속도가 더 빨라 부담이 완화되는 구간으로 "
             "보고 있습니다. 다만 가이던스가 꺾이면 되돌림이 클 수 있어 분할 접근을 권합니다."},
    {"id": "c3", "uid": "u3", "name": "장기보유", "avatar": "#14B8A6", "parent": "", "created": "2026-09-03T05:47:00Z",
     "text": "매일 잘 보고 있습니다.\n러셀 2000 지표도 같이 실어주시면 좋겠어요."},
]

PREVIEW_POST_TITLE = "미국 증시 리포트 2026년 9월 3일"

FALLBACK_POST_BODY = """<div style="font-family:-apple-system,'Apple SD Gothic Neo','Malgun Gothic',sans-serif;font-size:19px;line-height:35px;color:#333;">

  <img src="__COVER__" alt="데일리 브리핑 커버 이미지" style="width:100%;max-width:1024px;border-radius:8px;margin:0 0 16px 0;display:block;"/>

  <h2 style="color:#111;border-bottom:2px solid #eee;padding-bottom:8px;">오늘 한 줄</h2>
  <div><div>오늘 미국 증시는 3대 지수가 일제히 상승 마감했습니다. 반도체 섹터가 상승을 주도한 가운데
  소프트웨어와 온라인 서비스가 뒤를 받쳤고, 변동성 지수는 15선 아래에서 안정적인 흐름을 유지했습니다.</div></div>

  <h2 style="color:#111;border-bottom:2px solid #eee;padding-bottom:8px;">주요 지수</h2>
  <table style="width:100%;border-collapse:collapse;margin:8px 0;font-size:17px;">
    <tr style="background:#f5f5f5;">
      <th style="padding:8px;border:1px solid #ddd;text-align:left;">지수</th>
      <th style="padding:8px;border:1px solid #ddd;text-align:right;">종가</th>
      <th style="padding:8px;border:1px solid #ddd;text-align:right;">등락률</th>
    </tr>
    <tr>
      <td style="padding:8px;border:1px solid #ddd;">S&amp;P 500</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;">7,747.71</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;"><span style="color:#d93025;">+1.06%</span></td>
    </tr>
    <tr>
      <td style="padding:8px;border:1px solid #ddd;">Nasdaq</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;">26,584.06</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;"><span style="color:#d93025;">+1.40%</span></td>
    </tr>
    <tr>
      <td style="padding:8px;border:1px solid #ddd;">Russell 2000</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;">2,968.27</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;"><span style="color:#1a73e8;">-0.24%</span></td>
    </tr>
  </table>

  <h2 style="color:#111;border-bottom:2px solid #eee;padding-bottom:8px;">시장 분위기</h2>
  <div><div>위험 자산 선호가 이어지며 방어 섹터에서 성장 섹터로 자금이 옮겨갔습니다.</div></div>

  <h2 style="color:#111;border-bottom:2px solid #eee;padding-bottom:8px;">오늘의 급등주 TOP 5</h2>
  <table style="width:100%;border-collapse:collapse;margin:8px 0;font-size:17px;">
    <tr style="background:#f5f5f5;">
      <th style="padding:8px;border:1px solid #ddd;text-align:left;">종목</th>
      <th style="padding:8px;border:1px solid #ddd;text-align:right;">가격</th>
      <th style="padding:8px;border:1px solid #ddd;text-align:right;">등락률</th>
      <th style="padding:8px;border:1px solid #ddd;text-align:right;">거래량</th>
    </tr>
    <tr>
      <td style="padding:8px;border:1px solid #ddd;">TSLA</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;">$376.37</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;"><span style="color:#d93025;font-weight:bold;">+4.26%</span></td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;">112,905,600</td>
    </tr>
    <tr>
      <td style="padding:8px;border:1px solid #ddd;">NVDA</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;">$228.45</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;"><span style="color:#d93025;font-weight:bold;">+3.71%</span></td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;">198,442,100</td>
    </tr>
    <tr>
      <td style="padding:8px;border:1px solid #ddd;">AVGO</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;">$357.16</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;"><span style="color:#d93025;font-weight:bold;">+2.94%</span></td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;">29,771,200</td>
    </tr>
    <tr>
      <td style="padding:8px;border:1px solid #ddd;">AAPL</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;">$328.21</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;"><span style="color:#d93025;font-weight:bold;">+1.62%</span></td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;">53,370,900</td>
    </tr>
    <tr>
      <td style="padding:8px;border:1px solid #ddd;">GOOGL</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;">$342.48</td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;"><span style="color:#d93025;font-weight:bold;">+1.05%</span></td>
      <td style="padding:8px;border:1px solid #ddd;text-align:right;">26,890,400</td>
    </tr>
  </table>
  <div style="margin-top:6px;"><div>반도체와 전기차가 상승을 이끌었고 거래량도 평균을 크게 웃돌았습니다.</div></div>

  <h2 style="color:#111;border-bottom:2px solid #eee;padding-bottom:8px;">주요 뉴스</h2>
  <ul>
    <li><a href="#" style="color:#1a73e8;">반도체 ETF에 사상 최대 자금 유입</a> — CNBC</li>
    <li><a href="#" style="color:#1a73e8;">연준 위원 "금리 인하 서두를 필요 없다"</a> — Reuters</li>
  </ul>

  <h2 style="color:#111;border-bottom:2px solid #eee;padding-bottom:8px;">종합 — 현재 시장 상태</h2>
  <div><div>상승 추세는 유지되나 지수 상승분이 소수 대형주에 쏠려 있어 참여폭을 함께 봐야 합니다.</div>
  <div>금리 여건은 중립이며 연준의 다음 신호를 기다리는 국면입니다.</div></div>

  <h2 style="color:#111;border-bottom:2px solid #eee;padding-bottom:8px;">주의할 위험요인</h2>
  <div><div>반도체 밸류에이션 부담과 차익 실현 물량이 단기 변동성을 키울 수 있습니다.</div>
  <div>이번 주 발표될 고용지표가 금리 기대를 되돌릴 위험이 남아 있습니다.</div></div>

  <p style="margin-top:24px;font-size:14px;color:#999;border-top:1px solid #eee;padding-top:10px;">
    본 리포트는 데이터 수집(FRED · Yahoo Finance)과 AI 분석(Gemini)을 자동으로 결합해 생성한 테스트 산출물입니다.
    투자 판단의 근거로 활용하지 마십시오. 데이터 출처: FRED, Yahoo Finance, CNBC.<br/>
    기준일: 2026-09-03 · 데이터 갱신: 2026-09-03 21:05 KST
  </p>

</div>"""

SAVED_POST_BODY = "experiments/daily-report/output/report_body.html"

# 홈 두 번째 카드(트럼프 SNS 트렌드)용. 글 보기 탭은 데일리 리포트만 보여주므로
# 이 본문은 홈 카드에만 쓰인다. h2 는 experiments/trump-trend/render_html.py build_body 와 같아야 한다.
SAVED_TRUMP_BODY = "experiments/trump-trend/output/trump_report_body.html"
SAVED_NVDA_BODY = "experiments/nvda-report/output/nvda_report_body.html"
PREVIEW_NVDA_TITLE = "엔비디아 NVDA 주가 2026년 9월 3일"
PREVIEW_TRUMP_TITLE = "트럼프 SNS 발언 트렌드 2026년 9월 3일"
SAVED_RADAR_BODY = "experiments/people-radar/output/radar_body.html"   # 인물 발언 홈 카드 (2026-10-21)
PREVIEW_RADAR_TITLE = "주요 인물 발언"
SAVED_MEDIA_BODY = "experiments/media-daily/output/media_body.html"   # 미디어 데일리 홈 카드 (2026-10-23) — media_body_mock.html 이 있으면 그것
PREVIEW_MEDIA_TITLE = "미디어 데일리 2026년 10월 23일"

# 홈 테마 · 관심 종목 · 섹터 종목 탭 카드 (2026-10-21) — stocks.json · themes.json 흉내. 실제 파일은 gh-pages 에만 있다
MOCK_PICK_STOCKS = [
    {"s": "NVDA", "name": "엔비디아", "sector": "반도체", "p": 183.22, "cp": 1.84, "page": True, "slug": "nvidia-nvda", "mc": 5171000000000},
    {"s": "AVGO", "name": "브로드컴", "sector": "반도체", "p": 346.10, "cp": -0.92, "page": True, "slug": "broadcom-avgo", "mc": 1600000000000},
    {"s": "AMD", "name": "AMD", "sector": "반도체", "p": 232.40, "cp": 3.21, "page": False, "slug": "", "mc": 380000000000},
    {"s": "TSM", "name": "TSMC", "sector": "반도체", "p": 301.15, "cp": 0.44, "page": True, "slug": "tsmc-tsm", "mc": 1300000000000},
    {"s": "MSFT", "name": "마이크로소프트", "sector": "소프트웨어", "p": 512.30, "cp": -0.31, "page": True, "slug": "microsoft-msft", "mc": 3800000000000},
    {"s": "VRT", "name": "버티브", "sector": "산업재", "p": 162.80, "cp": 2.75, "page": False, "slug": "", "mc": 62000000000},
    {"s": "RKLB", "name": "로켓랩", "sector": "우주항공", "p": 61.42, "cp": -4.10, "page": False, "slug": "", "mc": 28000000000},
    {"s": "LMT", "name": "록히드마틴", "sector": "방산", "p": 498.60, "cp": 0.12, "page": True, "slug": "lockheed-lmt", "mc": 115000000000},
    {"s": "PG", "name": "P&G", "sector": "필수소비재", "p": 151.20, "cp": 0.65, "page": True, "slug": "procter-pg", "mc": 360000000000},
    {"s": "JNJ", "name": "존슨앤드존슨", "sector": "헬스케어", "p": 188.74, "cp": -0.22, "page": True, "slug": "jnj", "mc": 450000000000},
    {"s": "XOM", "name": "엑슨모빌", "sector": "에너지", "p": 112.05, "cp": 1.10, "page": True, "slug": "exxon-xom", "mc": 470000000000},
    {"s": "JPM", "name": "JP모건", "sector": "금융", "p": 309.40, "cp": 0.58, "page": True, "slug": "jpmorgan-jpm", "mc": 850000000000},
    # 2026-10-25 가상자산 · 에너지 · 양자 컴퓨터 탭 확인용 — 값은 모양 확인용 가짜
    {"s": "COIN", "name": "코인베이스", "sector": "금융", "p": 312.50, "cp": 4.12, "page": False, "slug": "", "mc": 80000000000},
    {"s": "MSTR", "name": "스트래티지", "sector": "기술", "p": 341.20, "cp": 5.33, "page": False, "slug": "", "mc": 95000000000},
    {"s": "HOOD", "name": "로빈후드", "sector": "금융", "p": 118.70, "cp": 2.01, "page": False, "slug": "", "mc": 105000000000},
    {"s": "MARA", "name": "마라 홀딩스", "sector": "기술", "p": 18.40, "cp": 6.80, "page": False, "slug": "", "mc": 7000000000},
    {"s": "CRCL", "name": "서클", "sector": "금융", "p": 128.90, "cp": -1.45, "page": False, "slug": "", "mc": 30000000000},
    {"s": "CVX", "name": "셰브론", "sector": "에너지", "p": 156.30, "cp": 0.84, "page": False, "slug": "", "mc": 270000000000},
    {"s": "COP", "name": "코노코필립스", "sector": "에너지", "p": 94.10, "cp": 1.32, "page": False, "slug": "", "mc": 118000000000},
    {"s": "SLB", "name": "SLB", "sector": "에너지", "p": 36.20, "cp": -0.55, "page": False, "slug": "", "mc": 50000000000},
    {"s": "EOG", "name": "EOG 리소시스", "sector": "에너지", "p": 121.40, "cp": 0.97, "page": False, "slug": "", "mc": 66000000000},
    {"s": "VST", "name": "비스트라", "sector": "유틸리티", "p": 198.60, "cp": 3.05, "page": False, "slug": "", "mc": 67000000000},
    {"s": "SMR", "name": "뉴스케일 파워", "sector": "산업재", "p": 38.20, "cp": 7.42, "page": False, "slug": "", "mc": 11000000000},
    {"s": "IONQ", "name": "아이온큐", "sector": "기술", "p": 62.80, "cp": 8.15, "page": False, "slug": "", "mc": 20000000000},
    {"s": "RGTI", "name": "리게티 컴퓨팅", "sector": "기술", "p": 31.40, "cp": 9.62, "page": False, "slug": "", "mc": 10000000000},
    {"s": "QBTS", "name": "디웨이브 퀀텀", "sector": "기술", "p": 27.10, "cp": 7.03, "page": False, "slug": "", "mc": 9000000000},
    {"s": "QUBT", "name": "퀀텀 컴퓨팅", "sector": "기술", "p": 19.80, "cp": -2.36, "page": False, "slug": "", "mc": 3500000000},
    {"s": "IBM", "name": "IBM", "sector": "기술", "p": 285.40, "cp": 1.21, "page": False, "slug": "", "mc": 265000000000},
    {"s": "ANET", "name": "아리스타 네트웍스", "sector": "기술", "p": 141.60, "cp": 2.44, "page": False, "slug": "", "mc": 178000000000},
]
MOCK_PICKS = {
    "day": "2026-09-03", "stocks": MOCK_PICK_STOCKS,
    "watch": [{"group": "반도체", "syms": ["NVDA", "AVGO", "AMD", "TSM"]}, {"group": "데이터 센터", "syms": ["MSFT", "VRT", "NVDA"]},
              {"group": "우주항공", "syms": ["RKLB", "LMT"]}, {"group": "경기 방어주", "syms": ["PG", "JNJ"]},
              {"group": "가상자산", "syms": ["COIN", "MSTR", "HOOD", "MARA", "CRCL"]},
              {"group": "에너지", "syms": ["XOM", "CVX", "COP", "SLB", "EOG", "VST", "SMR"]},
              {"group": "양자 컴퓨터", "syms": ["IONQ", "RGTI", "QBTS", "QUBT", "IBM"]}],
    "sectors": [{"sector": "반도체", "syms": ["NVDA", "AVGO", "TSM"]}, {"sector": "소프트웨어", "syms": ["MSFT"]}, {"sector": "기술", "syms": ["IBM", "ANET", "MSTR"]}, {"sector": "에너지", "syms": ["XOM", "CVX", "COP"]},
                {"sector": "금융", "syms": ["JPM", "HOOD", "COIN"]}, {"sector": "헬스케어", "syms": ["JNJ"]}, {"sector": "방산", "syms": ["LMT"]}],
    # 홈 일정 배너 (2026-10-28) — 날짜는 미리보기를 만든 날 기준으로 채운다 (preview_events). 지난 날은 홈 JS 가 거른다
    "events": [],
}
# 미리보기 일정 배너: (시장, 며칠 뒤, 종목, 이름, slug, 발표 시점). 누르면 로컬 종목 목업(output/mock_*.html)의 캘린더 탭
PREVIEW_EVENTS = [   # 배너 6장 — D-DAY · D-1 · D-3 · 4일 이상(회색 표시)이 모두 보이게 (2026-10-29)
    ("us", 0, "MSFT", "마이크로소프트", "microsoft-msft-stock", "amc"),
    ("us", 1, "AMZN", "아마존", "amazon-amzn-stock", "amc"),
    ("us", 3, "XOM", "엑슨모빌", "exxon-mobil-xom-stock", "bmo"),
    ("us", 5, "AAPL", "애플", "apple-aapl-stock", "amc"),
    ("kr", 0, "005930", "삼성전자", "samsung-electronics-005930-stock", None),
    ("kr", 1, "005380", "현대차", "hyundai-motor-005380-stock", None),
    ("kr", 3, "000270", "기아", "kia-000270-stock", None),
]


def preview_events(market):
    import datetime
    today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).date()
    return [{"kind": "earnings", "day": (today + datetime.timedelta(days=d)).isoformat(), "when": w, "s": sym, "name": name, "slug": slug}
            for m, d, sym, name, slug, w in PREVIEW_EVENTS if m == market]
# 홈 한국 탭 (2026-10-24) — kr.json 은 experiments/kr-stocks/home_feed_kr.py 가 만든다. 로컬 결과가 있으면 그것, 없으면 빈 값(탭을 누르면 "불러올 수 없습니다")
SAVED_KR_HOME = "experiments/kr-stocks/output/home/kr.json"


def preview_kr_home():
    try:
        with io.open(SAVED_KR_HOME, encoding="utf-8") as f:
            kr = json.load(f)
    except (OSError, ValueError):
        kr = {"day": None, "stocks": [], "watch": [], "sectors": [], "flows": []}
    kr["events"] = preview_events("kr")   # 로컬에는 발행 페이지 목록이 없어 실제 events 가 비므로 미리보기 일정으로
    return kr


MOCK_THEMES = {"day": "2026-09-03", "themes": [
    {"title": "AI 반도체", "state": "강세", "kind": "positive", "sub": "20일 S&P 500 대비 +6.2%p", "url": "#list"},
    {"title": "금리 인하", "state": "관망", "kind": "neutral", "sub": "10년물 4.12% · 전주 −8bp", "url": "#list"},
    {"title": "관세", "state": "약세", "kind": "negative", "sub": "관련 종목 20일 −3.4%p", "url": "#list"},
    {"title": "전력 인프라", "state": "강세", "kind": "positive", "sub": "20일 S&P 500 대비 +4.1%p", "url": "#list"},
]}
FALLBACK_TRUMP_BODY = """<div style="font-family:-apple-system,'Apple SD Gothic Neo','Malgun Gothic',sans-serif;font-size:19px;line-height:35px;color:#333;">
<h2 style="color:#111;border-bottom:2px solid #eee;padding-bottom:8px;margin-top:28px;">오늘 한 줄</h2>
<div style="font-size:20px;font-weight:bold;color:#111;">지난 24시간 게시물 <b>36</b>건 중 정책 관련 <b>2</b>건, 이벤트 <b>2</b>개. 가장 강한 발언은 <b>Regulation / Artificial Intelligence</b> (강도 10).</div>
<h2 style="color:#111;border-bottom:2px solid #eee;padding-bottom:8px;margin-top:28px;">오늘의 발언</h2>
<table style="width:100%;border-collapse:collapse;"><tr><th>시각</th><th>주제</th></tr><tr><td>10-04 21:23</td><td>Regulation / AI</td></tr></table>
<h2 style="color:#111;border-bottom:2px solid #eee;padding-bottom:8px;margin-top:28px;">무엇이 달라졌나</h2>
<ul style='margin:8px 0 8px 20px;'><li style='margin:4px 0;'>최근 90일간 등장하지 않았던 Regulation / Medicare 주제가 최근 7일간 1건 나타났으며 트렌드 점수 68.8점이 관찰됐다.</li><li style='margin:4px 0;'>Trade / Tariff 주제는 직전 7일간 0건에서 최근 7일간 2건으로 증가한 변화가 관찰됐다.</li><li style='margin:4px 0;'>신규 진입 대상으로는 South Korea와 BAYRY, CVS가 나타났다.</li></ul>
<h2 style="color:#111;border-bottom:2px solid #eee;padding-bottom:8px;margin-top:28px;">내일 볼 것</h2>
<ul style='margin:8px 0 8px 20px;'><li style='margin:4px 0;'>과거 Regulation 이벤트 28건에서 익일 평균 -0.54% 초과 반응이 발언 없는 날 대비 드문 크기(p=0.002)로 관찰된 XLI가 관찰 대상으로 나타났다.</li><li style='margin:4px 0;'>과거 Trade 이벤트 23건에서 +3거래일 평균 2.001% 초과 반응이 발언 없는 날 대비 드문 크기(p=0.002)로 관찰된 AAPL이 관찰 대상으로 나타났다.</li></ul>
<div style="margin-top:32px;padding-top:12px;border-top:1px solid #eee;font-size:15px;color:#777;line-height:21px;">데이터: Truth Social 게시물 공개 아카이브(CNN) · 가격 Yahoo Finance · 거시 일정 FRED. 이 글의 시장 반응 수치는 과거 발언 이후 <b>관찰된 값</b>이며 인과 관계나 향후 방향을 의미하지 않습니다. 투자 권고가 아닙니다.</div>
</div>"""


def preview_post_body():
    """실제로 생성된 리포트 본문이 로컬에 있으면 그걸 쓰고, 없으면 더미로 대체한다.

    output/ 은 gitignore 대상이라 다른 환경에서는 없는 게 정상이다.
    """
    try:
        body = io.open(SAVED_POST_BODY, encoding="utf-8").read().strip()
        # 로컬에서 만든 그래프는 gh-pages 에 없다(404) — 미리보기만 가장 최근 발행된 날짜의 그래프로 바꿔 홈 카드 · 글 보기에 그림이 보이게 (2026-10-21)
        body = re.sub(r"images/spx-price-\d{4}-\d{2}-\d{2}\.(?:png|webp)", "images/spx-price-2026-10-21.png", body)
        return body, f"실제 리포트 본문({SAVED_POST_BODY})"
    except OSError:
        cover = _svg_data_uri("#2563EB", "#7DD3FC")
        return FALLBACK_POST_BODY.replace("__COVER__", cover), "더미 본문"


FALLBACK_NVDA_BODY = """<div style="font-size:19px;line-height:35px;color:#333;">
<h2>① 오늘 한 줄</h2>
<div style="font-size:20px;color:#111;"><b>NVDA $229.28</b> (-0.52%) · SPY 대비 -1.12%p · SMH 대비 +0.13%p · AMD 대비 +1.51%p · 거래량 20일 평균의 0.77×</div>
<h2>② 오늘 바뀐 것 (2건)</h2>
<ul><li>수급 중립 · Form 4 — 이사 증여</li><li>기업 긍정 · 월드 모델 스타트업 투자</li></ul>
<h2>⑦ 오늘의 해석</h2>
<ul><li>수급 영역에서 중립 방향의 Form 4 이사 증여 사실이 공시됐다.</li><li>2026년 10월 14일에 CPI 일정이 잡혀 있다.</li><li>데이터센터 매출 QoQ는 직전 분기보다 낮아진 18.4%로 나타났다.</li></ul>
<div style="margin-top:32px;padding-top:12px;border-top:1px solid #eee;font-size:15px;color:#999;">데이터 출처 · 투자 권고가 아닙니다.</div>
</div>"""


def preview_nvda_body():
    """엔비디아 데일리 본문 — 로컬 산출물이 있으면 그것, 없으면 더미."""
    try:
        body = io.open(SAVED_NVDA_BODY, encoding="utf-8").read().strip()
        return body, f"엔비디아 본문({SAVED_NVDA_BODY})"
    except OSError:
        return FALLBACK_NVDA_BODY, "엔비디아 더미 본문"


def preview_trump_body():
    """트럼프 트렌드 본문 — 로컬 산출물이 있으면 그것, 없으면 더미."""
    try:
        body = io.open(SAVED_TRUMP_BODY, encoding="utf-8").read().strip()
        return body, f"트럼프 본문({SAVED_TRUMP_BODY})"
    except OSError:
        return FALLBACK_TRUMP_BODY, "트럼프 더미 본문"


def preview_radar_body():
    """인물 발언 본문 — 로컬 산출물이 있으면 그것, 없으면 빈 글(카드는 '불러올 수 없습니다')."""
    try:
        mock = SAVED_RADAR_BODY.replace("radar_body.html", "radar_body_mock.html")   # 목업 본문이 있으면 그것 (새 구조를 홈 카드로 확인, 2026-10-21)
        if os.path.exists(mock):
            return io.open(mock, encoding="utf-8").read().strip(), f"인물 발언 목업 본문({mock})"
        return io.open(SAVED_RADAR_BODY, encoding="utf-8").read().strip(), f"인물 발언 본문({SAVED_RADAR_BODY})"
    except OSError:
        return "", "인물 발언 본문 없음"


def preview_media_body():
    """미디어 데일리 본문 — 목업 본문(실제 발행 글을 받아 둔 것)이 있으면 그것, 없으면 로컬 산출물, 둘 다 없으면 빈 글."""
    for path in (SAVED_MEDIA_BODY.replace("media_body.html", "media_body_mock.html"), SAVED_MEDIA_BODY):
        if os.path.exists(path):
            return io.open(path, encoding="utf-8").read().strip(), f"미디어 데일리 본문({path})"
    return "", "미디어 데일리 본문 없음"


def preview_reports():
    """홈 하단·라벨 목록에 쓰이는 글 카드 그리드."""
    cards = []
    for post in PREVIEW_POSTS:
        title = html_mod.escape(post["title"], quote=False)
        if post["cover"]:
            thumb = (
                "<img class=\"post-card-img\" src=\"%s\" alt=\"%s\"/>"
                % (_svg_data_uri(*post["cover"]), html_mod.escape(post["title"]))
            )
        else:
            thumb = "<span class=\"post-card-img\"></span>"

        cards.append(
            "      <article class=\"post-card\">\n"
            "        <a href=\"#\">%s</a>\n"
            "        <div class=\"post-card-body\">\n"
            "          <div class=\"post-card-meta\">%s</div>\n"
            "          <h3 class=\"post-card-title\"><a href=\"#\">%s</a></h3>\n"
            "          <div class=\"post-card-snippet\"><p>%s</p></div>\n"
            "        </div>\n"
            "      </article>"
            % (thumb, post["date"], title, html_mod.escape(post["snippet"], quote=False))
        )

    return (
        "  <section class=\"reports\" id=\"pv-reports\">\n"
        "    <div class=\"section-head\">\n"
        "      <h2 class=\"section-title\" id=\"pv-reports-title\">미국 증시 리포트 목록</h2>\n"
        "      <span class=\"section-note\">AI 자동 생성 · 매 거래일 아침 · 미국장 마감 후</span>\n"
        "    </div>\n"
        "    <div class=\"post-grid\">\n"
        + "\n".join(cards) + "\n"
        "    </div>\n"
        "    <div class=\"blog-pager\">\n"
        "      <a class=\"blog-pager-older-link\" href=\"#\">More posts</a>\n"
        "    </div>\n"
        "  </section>"
    )


def preview_comments():
    """템플릿과 같은 빈 댓글 영역 — 안은 테마 JS "댓글" IIFE 가 PV_COMMENTS_MOCK 으로 그린다 (2026-10-14)."""
    return (
        "      <section class=\"comments\" id=\"comments\" data-post-id=\"preview\"><h3 class=\"comments-title\">댓글</h3></section>"
    )


# 블로거가 실제로 내보내는 공유 위젯 마크업. 아이콘 sprite 는 blogspot 도메인
# 기준이라 로컬에서 못 받아오므로, 같은 클래스에 인라인 도형만 채워 넣는다.
PREVIEW_SHARE_ICON = (
    "<svg class=\"svg-icon-24 touch-icon\" viewBox=\"0 0 24 24\" aria-hidden=\"true\">"
    "<circle cx=\"18\" cy=\"5\" r=\"3\"/><circle cx=\"6\" cy=\"12\" r=\"3\"/>"
    "<circle cx=\"18\" cy=\"19\" r=\"3\"/>"
    "<path d=\"M8.6 10.7l6.8-4M8.6 13.3l6.8 4\" stroke=\"currentColor\" "
    "stroke-width=\"2\" fill=\"none\"/></svg>"
)

PREVIEW_SHARE_PLATFORMS = ["링크 가져오기", "Facebook", "X", "Pinterest", "이메일"]


def preview_share_buttons():
    items = "\n".join(
        "            <li><span class=\"sharing-platform-button\">%s"
        "<span class=\"platform-sharing-text\">%s</span></span></li>"
        % (PREVIEW_SHARE_ICON, html_mod.escape(name, quote=False))
        for name in PREVIEW_SHARE_PLATFORMS
    )
    return (
        "          <div class=\"post-share-buttons post-share-buttons-bottom\">\n"
        "            <div class=\"byline post-share-buttons goog-inline-block\">\n"
        "              <div class=\"sharing\">\n"
        "                <button class=\"sharing-button touch-icon-button\">%s</button>\n"
        "                <div class=\"share-buttons-container\">\n"
        "                  <ul class=\"share-buttons hidden\">\n"
        "%s\n"
        "                  </ul>\n"
        "                </div>\n"
        "              </div>\n"
        "            </div>\n"
        "          </div>" % (PREVIEW_SHARE_ICON, items)
    )


def preview_post():
    body, _ = preview_post_body()
    return (
        "  <div id=\"pv-post\">\n"
        "    <div class=\"post-shell\">\n"
        "      <article class=\"post-outer-container\">\n"
        "        <div class=\"post\">\n"
        "          <h3 class=\"post-title entry-title\">%s</h3>\n"
        "          <div class=\"byline post-author vcard\">글쓴이 <span class=\"fn\">Newfact</span></div>\n"
        "          <div class=\"byline post-timestamp\">2026년 9월 3일 오전 6:00</div>\n"
        "          <div class=\"post-body entry-content float-container\">\n"
        "%s\n"
        "          </div>\n"
        "%s\n"
        "          <div class=\"post-bottom\">\n"
        "            <div class=\"post-footer float-container\">\n"
        "              <div class=\"post-labels\">라벨:\n"
        "                <a href=\"#\">시장</a><a href=\"#\">거시경제</a><a href=\"#\">종목</a>\n"
        "              </div>\n"
        "            </div>\n"
        "          </div>\n"
        "        </div>\n"
        "      </article>\n"
        "      <p class=\"post-nav\">\n"
        "        <a class=\"post-nav-list\" href=\"#list\">목록</a>\n"
        "        <button class=\"post-nav-top\" type=\"button\" aria-label=\"맨 위로\">TOP<svg viewBox=\"0 0 22 22\" width=\"22\" height=\"22\" aria-hidden=\"true\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"11\" cy=\"11\" r=\"10\"/><path d=\"M11 15.5V7M7.5 10.5 11 7l3.5 3.5\"/></svg></button>\n"
        "      </p>\n"
        "%s\n"
        "    </div>\n"
        "  </div>"
        % (html_mod.escape(PREVIEW_POST_TITLE, quote=False), indent(body, 12),
           preview_share_buttons(), preview_comments())
    )


# ------------------------------------------------------------- 목업 시세·뉴스

MOCK_INDICES = [
    {"s": "^GSPC", "name": "S&P 500", "p": 7747.71, "c": 81.11, "cp": 1.06,
     "prev": 7666.60, "dh": 7756.76, "dl": 7686.71, "yh": 7816.70, "yl": 6316.91, "st": "장마감"},
    {"s": "^IXIC", "name": "나스닥 종합", "p": 26584.06, "c": 366.23, "cp": 1.40,
     "prev": 26217.83, "dh": 26644.57, "dl": 26325.06, "yh": 27190.21, "yl": 20690.25, "st": "장마감"},
    {"s": "^DJI", "name": "다우존스", "p": 53061.95, "c": -624.16, "cp": -1.16,
     "prev": 53686.11, "dh": 53700.02, "dl": 52918.44, "yh": 54744.33, "yl": 45057.28, "st": "장마감"},
    {"s": "^RUT", "name": "러셀 2000", "p": 2953.17, "c": -15.10, "cp": -0.51,
     "prev": 2968.27, "dh": 2976.62, "dl": 2941.08, "yh": 3069.71, "yl": 2303.46, "st": "장마감"},
]

# (티커, 가격, 등락률, 거래량) — 상승·하락과 거래량 편차를 섞어 정렬 탭까지 확인한다.
_MOCK_ROWS = [
    ("AAPL", 328.21, 1.62, 53370900),
    ("MSFT", 510.12, 0.84, 21044300),
    ("NVDA", 228.45, 3.71, 198442100),
    ("AMZN", 258.90, -0.42, 38122700),
    ("GOOGL", 342.48, 1.05, 26890400),
    ("META", 610.68, -1.87, 15330800),
    ("TSLA", 376.37, 4.26, 112905600),
    ("BRK-B", 508.13, 0.11, 3204100),
    ("AVGO", 357.16, 2.94, 29771200),
    ("LLY", 1257.03, -0.73, 3880500),   # 2026-10-18 시총 TOP 10 (JPM → LLY)
]
_MOCK_CAP = {"NVDA": 5171, "AAPL": 5013, "GOOGL": 4165, "MSFT": 3928, "AMZN": 2697, "META": 1807, "AVGO": 1569, "TSLA": 1401, "BRK-B": 1139, "LLY": 1121}   # $B, 시가총액 탭

MOCK_STOCKS = [
    {"s": t, "p": p, "c": round(p * cp / (100 + cp), 2), "cp": cp, "v": v, "mc": _MOCK_CAP[t] * 10**9, "n": 26, "candles": []}
    for t, p, cp, v in _MOCK_ROWS
]

MOCK_NEWS = [
    {"title": "Semiconductor ETFs see record inflows as AI capex guidance climbs",
     "summary": "Investors poured a record $4.1 billion into chip-focused funds last week, "
                "betting that AI infrastructure spending has further to run.",
     "source": "CNBC", "published": "2026-09-03 20:41:00", "link": "#",
     "title_ko": "AI 설비투자 전망 상향에 반도체 ETF로 사상 최대 자금 유입",
     "why_ko": "지난주 반도체 펀드에 41억 달러가 들어와 AI 투자 기대가 이어지고 있다.",
     "summary_ko": "대형 기술 기업 AI 설비투자 확대로 지난주 반도체 ETF에 41억 달러 유입, 주간 최대 기록"},   # 기사 소개 미리보기 (2026-10-19)   # 선정 이유 미리보기 (2026-10-14)
    {"title": "Fed official says there is no rush to cut rates further",
     "summary": "The policymaker pointed to resilient consumer spending.",
     "source": "Reuters", "published": "2026-09-03 19:55:00", "link": "#"},
    {"title": "Oil steadies near $74 after inventory draw",
     "summary": "Crude held gains following a larger-than-expected drawdown.",
     "source": "Bloomberg", "published": "2026-09-03 18:30:00", "link": "#"},
    {"title": "Retail earnings point to a resilient but value-seeking consumer",
     "summary": "Discount chains outperformed department stores again this quarter.",
     "source": "CNBC", "published": "2026-09-03 17:12:00", "link": "#"},
    {"title": "Treasury yields slip as August jobs report comes into focus",
     "summary": "The 10-year yield eased three basis points ahead of Friday's payrolls print.",
     "source": "MarketWatch", "published": "2026-09-03 16:04:00", "link": "#"},
    {"title": "Dollar weakens against the yen for a third straight session",
     "summary": "Traders trimmed long dollar positions.",
     "source": "Reuters", "published": "2026-09-03 15:20:00", "link": "#"},
    {"title": "Housing starts beat forecasts but permits signal a slowdown ahead",
     "summary": "Single-family permits fell for a second month.",
     "source": "Bloomberg", "published": "2026-09-03 14:02:00", "link": "#"},
    {"title": "Gold holds near record as central bank buying continues",
     "summary": "Official sector demand remains the dominant bid.",
     "source": "CNBC", "published": "2026-09-03 13:15:00", "link": "#"},
]


def _js_json(obj):
    """<script> 안에 넣을 JSON. 본문 속 `</script>` 가 바깥 스크립트를 닫지 않게 `</` → `<\\/` (2026-11-10: 데일리 본문 안 스크립트 때문에 미리보기 맨 아래로 글이 새어 나왔다)"""
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def preview_mock_js():
    """fetch 를 가로채 고정 데이터를 돌려준다. 네트워크도 서버도 필요 없다."""
    data = {
        "updated_at": "2026-09-03 20:45:00 UTC",
        "interval": "1d",
        "market": "장마감", "trade_date": "2026-09-03",
        "indices": MOCK_INDICES,
        "stocks": MOCK_STOCKS,
    }
    news = {"updated_at": "2026-09-03 20:41:00 UTC", "items": MOCK_NEWS}

    # 상단 브리핑은 블로거 피드에서 최신 글을 읽어 채운다. 글 본문은 글 보기
    # 탭과 같은 것을 써서, 두 화면의 내용이 어긋나 보이지 않게 한다.
    body, _ = preview_post_body()
    trump_body, _ = preview_trump_body()
    nvda_body, _ = preview_nvda_body()

    def one_entry_feed(title, body, href):
        return {
            "feed": {
                "entry": [{
                    "title": {"$t": title},
                    "published": {"$t": "2026-09-03T06:00:00.000+09:00"},
                    "content": {"$t": body},
                    "link": [{"rel": "alternate", "href": href}],
                }]
            }
        }

    feed = one_entry_feed(PREVIEW_POST_TITLE, body, "#post")
    # 트럼프 카드. 글 보기 탭이 데일리 리포트 전용이라 라벨 목록 흉내(#list)로 보낸다.
    trump_feed = one_entry_feed(PREVIEW_TRUMP_TITLE, trump_body, "#list")
    nvda_feed = one_entry_feed(PREVIEW_NVDA_TITLE, nvda_body, "#list")
    radar_body, _ = preview_radar_body()
    radar_feed = one_entry_feed(PREVIEW_RADAR_TITLE, radar_body, "#list") if radar_body else {"feed": {"entry": []}}
    media_body, _ = preview_media_body()
    # 카드를 누르면 상세 목업(design_kit.write_mock 으로 만든 글 보기 화면)이 열리게 — 없으면 목록 흉내
    media_detail = "experiments/media-daily/output/media_mock_live.html"
    media_feed = (one_entry_feed(PREVIEW_MEDIA_TITLE, media_body, media_detail if os.path.exists(media_detail) else "#list")
                  if media_body else {"feed": {"entry": []}})

    return (
        "  var PV_DATA = %s;\n"
        "  var PV_NEWS = %s;\n"
        "  var PV_FEED = %s;\n"
        "  var PV_TRUMP_FEED = %s;\n"
        "  var PV_NVDA_FEED = %s;\n"
        "  var PV_RADAR_FEED = %s;\n"
        "  var PV_MEDIA_FEED = %s;\n"
        "  var PV_PICKS = %s;\n"
        "  var PV_THEMES = %s;\n"
        "  var PV_KR = %s;\n"
        "\n"
        "  /* 일정 배너를 누르면 로컬 종목 목업의 캘린더 탭으로 (블로그에서는 고정 페이지 주소) */\n"
        "  window.PV_EVENT_HREF = function (e, m) {\n"
        "    return (m === 'kr' ? 'experiments/kr-stocks/output/mock_' : 'experiments/stock-radar/output/mock_') + e.s + '.html#tab-' + encodeURIComponent('캘린더');\n"
        "  };\n"
        "\n"
        "  /* 디자인만 확인하므로 실제 시세를 부르지 않는다. 피드는 라벨로 가른다. */\n"
        "  window.fetch = function (url) {\n"
        "    var u = String(url), body;\n"
        "    if (u.indexOf('/feeds/posts') >= 0) {\n"
        "      var lab = decodeURIComponent(u);\n"
        "      body = lab.indexOf('트럼프 트렌드') >= 0 ? PV_TRUMP_FEED : lab.indexOf('엔비디아') >= 0 ? PV_NVDA_FEED : lab.indexOf('인물 발언') >= 0 ? PV_RADAR_FEED : lab.indexOf('미디어 데일리') >= 0 ? PV_MEDIA_FEED : PV_FEED;\n"
        "    }\n"
        "    else if (u.indexOf('issues.json') >= 0) { body = window.PV_ISSUES; return Promise.resolve({ ok: !!body, status: body ? 200 : 404, json: function () { return Promise.resolve(body); } }); }   /* Hot Issue 카드 — 목업이 window.PV_ISSUES 를 넣을 때만 (2026-11-16) */\n"
        "    else if (u.indexOf('hypo.json') >= 0) { body = window.PV_HYPO; return Promise.resolve({ ok: !!body, status: body ? 200 : 404, json: function () { return Promise.resolve(body); } }); }   /* 증시 전망 카드 — 목업이 window.PV_HYPO 를 넣을 때만 (홈 나누기 목업, 2026-11-12) */\n"
        "    else if (u.indexOf('news-posts.json') >= 0) { body = window.PV_NF_POSTS; return Promise.resolve({ ok: !!body, status: body ? 200 : 404, json: function () { return Promise.resolve(body); } }); }   /* Newfact 글 (2026-11-25 홈 `오늘의 Newfact` 줄) */\n"
        "    else if (u.indexOf('kr-facts-home.json') >= 0) { body = window.PV_KR_HOME; return Promise.resolve({ ok: !!body, status: body ? 200 : 404, json: function () { return Promise.resolve(body); } }); }   /* 한국 홈 `오늘의 Newfact` 자료 — 목업이 넣을 때만 */\n"
        "    else if (u.indexOf('kr-facts.json') >= 0) { body = window.PV_KR_FACTS; return Promise.resolve({ ok: !!body, status: body ? 200 : 404, json: function () { return Promise.resolve(body); } }); }   /* 한국 기사 공용 저장소(사건별 사실) — 목업이 넣을 때만 (2026-11-24) */\n"
        "    else if (u.indexOf('kr-news.json') >= 0) body = (window.PV_KR_NEWS || { items: [] });   /* 한국 홈 주요 뉴스 · 한 줄 롤링 — 목업이 넣을 때만 (2026-11-24) */\n"
        "    else if (u.indexOf('news.json') >= 0) body = PV_NEWS;\n"
        "    else if (u.indexOf('stocks.json') >= 0) body = PV_PICKS;\n"
        "    else if (u.indexOf('themes.json') >= 0) body = PV_THEMES;\n"
        "    else if (u.indexOf('kr.json') >= 0) body = PV_KR;\n"
        "    else if (u.indexOf('/cards/') >= 0) return Promise.resolve({ ok: false, status: 404, json: function () { return Promise.reject(new Error('404')); } });   /* 카드 재료 JSON 은 미리보기에 없다 → 피드 목업으로 (H31) */\n"
        "    else body = PV_DATA;\n"
        "    return Promise.resolve({ json: function () { return Promise.resolve(body); } });\n"
        "  };\n"
        "\n"
        "  /* 댓글 미리보기 — Firebase 대신 메모리. 로그인 버튼을 누르면 운영자(Newfact)로 로그인한 셈이 된다 (2026-10-14) */\n"
        "  var PV_CM = %s, pvUser = null, pvCb = function () {};\n"
        "  window.PV_COMMENTS_MOCK = {\n"
        "    owner: 'owner',\n"
        "    list: function () { return Promise.resolve(PV_CM.slice()); },\n"
        "    add: function (d) { d.id = 'm' + Date.now(); d.created = new Date().toISOString(); PV_CM.push(d); return Promise.resolve(d); },\n"
        "    del: function (id) { PV_CM = PV_CM.filter(function (c) { return c.id !== id; }); return Promise.resolve({}); },\n"
        "    auth: {\n"
        "      onAuth: function (cb) { pvCb = cb; cb(pvUser); },\n"
        "      login: function () { pvUser = { uid: 'owner', name: 'Newfact', photo: '' }; pvCb(pvUser); return Promise.resolve(); },\n"
        "      logout: function () { pvUser = null; pvCb(null); return Promise.resolve(); },\n"
        "      token: function () { return Promise.resolve('mock'); }\n"
        "    }\n"
        "  };"
        % (
            _js_json(data),
            _js_json(news),
            _js_json(feed),
            _js_json(trump_feed),
            _js_json(nvda_feed),
            _js_json(radar_feed),
            _js_json(media_feed),
            _js_json(dict(MOCK_PICKS, events=preview_events("us"))),
            _js_json(MOCK_THEMES),
            _js_json(preview_kr_home()),
            _js_json([dict(c, photo=_avatar_data_uri(c["avatar"])) for c in PREVIEW_COMMENTS]),
        )
    )


PREVIEW_SWITCH_JS = """  (function () {
    var body = document.body;
    var buttons = document.querySelectorAll('.pv-bar button');
    var homeLink = document.querySelector('.menu-items .nav-item');

    /* 테마는 홈이 아닌 뷰에 no-dashboard 를 붙인다 (b:class cond=!isHomepage). */
    function setView(view) {
      body.setAttribute('data-pv-view', view);
      body.classList.toggle('no-dashboard', view !== 'home');
      /* 테마의 b:class cond=data:view.isSingleItem 에 해당한다. */
      body.classList.toggle('item-view', view === 'post');
      /* 메뉴의 현재 위치 표시도 뷰를 따라간다 (테마의 b:attr aria-current 흉내). */
      if (homeLink) {
        if (view === 'home') homeLink.setAttribute('aria-current', 'page');
        else homeLink.removeAttribute('aria-current');
      }
      Array.prototype.forEach.call(buttons, function (b) {
        b.setAttribute('aria-pressed', String(b.getAttribute('data-pv-view') === view));
      });
      try { sessionStorage.setItem('pv-view', view); } catch (e) {}
      document.dispatchEvent(new Event('pv-view-change'));
    }

    Array.prototype.forEach.call(buttons, function (b) {
      b.addEventListener('click', function () {
        var view = b.getAttribute('data-pv-view');
        location.hash = view;
        setView(view);
      });
    });

    /* preview.html#post 처럼 주소로 바로 열 수도 있다. */
    var VIEWS = ['home', 'list', 'post'];
    function fromHash() {
      var v = String(location.hash || '').replace('#', '');
      return VIEWS.indexOf(v) >= 0 ? v : null;
    }
    window.addEventListener('hashchange', function () {
      var v = fromHash();
      if (v) setView(v);
    });

    var saved = null;
    try { saved = sessionStorage.getItem('pv-view'); } catch (e) {}
    setView(fromHash() || saved || 'home');

    /* 브레이크포인트(1360 / 1180 / 900 / 680) 확인용 폭 표시.
       글 보기에서는 리포트가 실제로 몇 px 로 그려졌는지 같이 보여준다. */
    var readout = document.getElementById('pv-width');
    function showWidth() {
      var text = window.innerWidth + 'px';
      var shell = document.querySelector('#pv-post .post-shell');
      if (shell && body.getAttribute('data-pv-view') === 'post') {
        text += ' · 본문 ' + Math.round(shell.getBoundingClientRect().width) + 'px';
      }
      readout.textContent = text;
    }
    window.addEventListener('resize', showWidth);
    document.addEventListener('pv-view-change', showWidth);
    showWidth();
  })();"""


PREVIEW_TEMPLATE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Newfact — 디자인 미리보기</title>
<!-- build_theme.py --preview 가 생성한 파일입니다. 직접 고치지 마십시오.
     디자인은 alphaflow-home.html, 블로거 전용 영역은 build_theme.py 에서 고칩니다. -->
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&amp;display=swap" rel="stylesheet"/>
<style>
__CSS__

__BLOGGER_CSS__

__PREVIEW_CSS__
</style>
</head>
<body data-pv-view="home">

__NAVBAR__

<div class="header-bar"></div>

<main class="main-content">
  <div id="pv-dashboard">
__DASHBOARD__
  </div>

__REPORTS__

__POST__
</main>

__FOOTER__

<div class="pv-bar" role="group" aria-label="미리보기 화면 전환">
  <span class="pv-bar-label">PREVIEW</span>
  <button type="button" data-pv-view="home" aria-pressed="true">홈</button>
  <button type="button" data-pv-view="list">목록</button>
  <button type="button" data-pv-view="post">글 보기</button>
  <span class="pv-bar-w" id="pv-width">—</span>
</div>

<script>
(function () {
  'use strict';
__MOCK__
})();
</script>

<script>
__JS__
</script>

<script>
__SWITCH__
</script>
</body>
</html>
"""


def build_preview(parts):
    """브라우저로 여는 디자인 확인용 HTML 을 만든다."""
    _, body_source = preview_post_body()
    _, trump_source = preview_trump_body()

    out = PREVIEW_TEMPLATE
    out = out.replace("__CSS__", parts["css"])
    out = out.replace("__BLOGGER_CSS__", BLOGGER_CSS.strip() + "\n\n" + pc_type_css(parts["css"] + "\n" + BLOGGER_CSS))
    out = out.replace("__PREVIEW_CSS__", PREVIEW_CSS.strip())
    out = out.replace("__NAVBAR__", parts["navbar"])
    out = out.replace("__DASHBOARD__", indent(parts["dashboard"], 2))
    out = out.replace("__REPORTS__", preview_reports())
    out = out.replace("__POST__", preview_post())
    out = out.replace("__FOOTER__", parts["footer"])
    out = out.replace("__MOCK__", preview_mock_js())
    out = out.replace("__JS__", parts["js"])
    out = out.replace("__SWITCH__", PREVIEW_SWITCH_JS)

    left = [x for x in re.findall(r"__[A-Z_]+__", out) if x != "__NF_FIREBASE_KEY__"]   # 웹 키 자리표시는 목업 서버(fill_key)가 보여 줄 때 채운다
    if left:
        sys.exit(f"[build_theme] 치환되지 않은 플레이스홀더: {set(left)}")

    io.open(PREVIEW_TARGET, "w", encoding="utf-8", newline="\n").write(out)
    print(
        f"{PREVIEW_TARGET} 생성 완료 — {out.count(chr(10)) + 1}줄, "
        f"글 카드 {len(PREVIEW_POSTS)}개 · 댓글 {len(PREVIEW_COMMENTS)}개, {body_source}, {trump_source}"
    )
    print("  브라우저로 열어 홈 / 목록 / 글 보기 를 전환하며 확인하십시오.")


def main():
    parts = extract(io.open(SOURCE, encoding="utf-8").read())
    if "--preview" in sys.argv[1:]:
        build_preview(parts)
    else:
        build_theme(parts, check="--check" in sys.argv[1:])


if __name__ == "__main__":
    main()
