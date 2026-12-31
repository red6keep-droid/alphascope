"""PC 화면 왼쪽 메뉴 목업 — 오른쪽 서랍 · 오른쪽 고정 메뉴를 왼쪽 좁은 메뉴로, 본문 폭 840.

    python experiments/home-split/mock_pc_sidebar.py     # output/mock_pc_sidebar_us.html · _kr.html(홈) + PAGES 의 페이지 유형 17개(mock_pc_*.html)

바탕 = 지금 테마 그대로 — 홈 미리보기(build_theme.py --preview → preview.html: 카드 · CSS · JS) + 머리 줄 · 전체 메뉴는 index.html 의 것(운영 사이트와 같은 메뉴),
       카드 자료는 운영과 같은 공개 파일(jsDelivr gh-pages)을 직접 읽는다(블로거 피드만 미리보기 가짜 — 피드는 다른 주소에서 못 읽음)
     + 리포트 목업(daily-report/output/daily_mock.html · kr-market-report/output/kr_report_mock.html — 메뉴는 여정 보기(/j/)에서 붙는다).
그 위에 PC 규칙 한 덩어리(CSS · JS)만 더한다. 모든 규칙은 `(min-width: 901px)` 안이라 폰 · 태블릿(900 이하)은 바탕과 한 글자도 다르지 않다.
  ① 메뉴 = 가로 200 늘 보임 · 네 묶음 접기(처음엔 모두 펼침) · 글자 14(하위 13) · 미국 증시 · 한국 증시 줄 뺌. 화면 왼쪽에 붙이지 않고 본문과 50 띄움
  ② 본문 폭(--shell) = 840 (지금 980), 홈만 1008. 메뉴 200 + 여백 50 + 본문 한 덩어리를 화면 가운데에
  ③ 머리 줄(높이 64) = 왼쪽 로고, 오른쪽 끝부터 로그인 · 한국 증시(미국 증시) · 종목 검색(글자 = 메뉴 줄 14 · 500). 로그인은 PC 에서만 메뉴 → 머리 줄로 옮김(JS)
     머리 줄 아래 가로 구분선 = 화면 왼쪽 끝부터 오른쪽 끝까지 · 머리 줄은 모든 화면(글 화면 포함)에서 위에 고정 · 메뉴 첫 줄 위 여백 37(시장 줄 가운데 = 제목 줄 공유 버튼 가운데)
  ④ 홈 = 왼쪽 582 | 오른쪽 414: 시황 배너 | Hot Issue · 증시 전망 → 증시 카드 | Column · 인물 발언 → 주목할 종목 | (Newfact 글) · 주식 공부, 표 카드는 한 줄 전체 · 리포트 카드 묶음 · 글 속 질문 카드(data-grid=cards) = 1열 · 질문 제목 왼쪽 24 · 오른쪽 = 접기 버튼 위 여백 · 펼친 영역 맨 위 구분선만 좌우 18(버튼 아래 19), 그 아래 글 · 구분선 · 그래프는 좌우 34 · 펼치면 제목 굵게 · 카드 끝 `n개 더 보기` 버튼 아래 = 좌우 35 · 파랑 · 빨강 카드 바탕 10% 밝게
     시황 배너(+ 일정 띠) = 카드 한 장(테두리 · 모서리 12 · 그림자 = 홈 카드), 머리 줄 아래 20 띄움 · 고정 머리 줄 = 화면 끝에서 끝까지 흰 면
     글 카드 위 여백 = 좌우 40 · 글 속 그래프 상자 · 차트 읽기 · 지수 칸 줄 = 본문 좌우 끝선에 맞춤
  ⑤ 본문 글자 한 단계 얇게 = PC 글자 테두리(-webkit-text-stroke 0.25px, build_theme.PC_STROKE) 뺌 · 글 머리 `글쓴이 Newfact` 뺌
  ⑥ 메뉴 맨 아래 = 소개 · 이용약관 · 개인정보처리방침 · 문의(점으로 잇기)(홈은 푸터에 같은 줄이 있어 뺌) · 글 속 단락 제목 위 여백 48
  ⑦ 가로로 넘치는 탭 줄 = 누른 탭을 줄 가운데로 옮김(JS) — 오른쪽에 가려진 탭도 고를 수 있게
  ⑩ 그래프 `넘겨 보기` 안내 앞 = 테두리 있는 ‹ › 버튼(눌러 넘김 · 끝에 닿은 쪽 흐리게), 안내 앞 글자 `‹` 는 PC 에서만 숨김 · 폰 · 태블릿은 `‹ 넘겨 보기` 그대로
  ⑧ 헤더 오른쪽 메뉴 버튼 · 서랍 닫기 · 가림막은 PC 에서 쓰지 않음. `지난 리포트 · 지난 시황 · 지난 발언` 줄 링크는 PC 메뉴에선 뺌
규칙 원본 = pc-layout.css · pc-layout.js — build_theme.py 가 테마 CSS · JS 맨 끝에 붙인다(12-23 적용). 메뉴는 오른쪽(MENU_RIGHT, 테마 body 클래스 pc-menu-right).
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

# PC 규칙 = 테마와 같은 원본 파일(build_theme.py 가 테마 CSS · JS 맨 끝에 붙인다). 고치면 이 목업과 python build_theme.py 를 함께 다시 돌린다
PC_CSS = "\n" + open(os.path.join(HERE, "pc-layout.css"), encoding="utf-8").read()
PC_JS = "\n" + open(os.path.join(HERE, "pc-layout.js"), encoding="utf-8").read()

ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments"))
import state_git  # noqa: E402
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
    ("mock_pc_study.html", "us", "post", "course/output/mock_착각-08-골든크로스.html", "PC 화면 — 주식 공부 글"),
    ("mock_pc_study_list.html", "us", "post", "course/output/mock_study_list.html", "PC 화면 — 주식 공부 목록"),
    ("mock_pc_about.html", "us", "post", "site-pages/output/mock_about.html", "PC 화면 — 소개 · 고정 페이지"),
    ("mock_pc_list.html", "us", "post", "@label-list", "PC 화면 — 글 목록(라벨)"),
]

# 글 목록(라벨) = 폰 목록 꼴(B안 줄마다 상자, 12-12 확정) 그대로 한 줄 한 상자 — 테마 PC 는 3열 카드(그림 칸 자리)였다.
#   머리 줄 = 메뉴 이름(데일리 브리핑 → 미국 증시 리포트) · 줄 = 날짜가 맨 앞인 제목(18 굵게) + 요약 두 줄(16 회색), 위 작은 날짜 줄 없음(제목에 날짜) ·
#   아래 = `리포트 10개 더 보기`(테마 라벨 목록 다시 그리기와 같은 글자). 자료 = 로컬 gh-pages 기록의 최근 리포트(바깥 받기 없음) + 모자란 줄은 목업 예시
LIST_NAME = "미국 증시 리포트"
LIST_SAMPLE = [   # 로컬 기록이 모자랄 때 채우는 목업 예시(날짜 · 첫 문장) — 화면 꼴 확인용
    ("2026.12.18", "기술주가 숨 고르기에 들어간 가운데 전통 대기업 중심으로 매수세가 이어진 하루였습니다. 업종별로 엇갈린 흐름이 나타났습니다."),
    ("2026.12.17", "금리 발표를 앞두고 관망 분위기 속에 주요 지수가 좁은 폭에서 움직였습니다. 소형주는 상대적으로 약한 모습을 보였습니다."),
    ("2026.12.16", "반도체 종목이 반등하며 기술주(나스닥)가 시장을 이끌었습니다. 미국 증시 전체(S&P 500)도 함께 오름세를 보였습니다."),
    ("2026.12.15", "주요 지수가 함께 내린 하루였습니다. 에너지 업종의 약세가 두드러졌고 변동성 지수는 올랐습니다."),
    ("2026.12.12", "대형 기술주가 강세를 보이며 지수 상승을 이끌었습니다. 전통 대기업(다우)은 제자리걸음을 했습니다."),
    ("2026.12.11", "물가 지표 발표 뒤 금리 부담이 줄며 시장 전반에 매수세가 들어왔습니다. 소형주(러셀 2000)의 오름폭이 컸습니다."),
    ("2026.12.10", "기술주와 커뮤니케이션 업종이 엇갈린 흐름을 보였습니다. 미국 증시 전체(S&P 500)는 작게 내리며 마쳤습니다."),
]


def list_rows(n=10):
    """최근 미국 증시 리포트 (날짜, 첫 문장) — 로컬 gh-pages 기록(cards/report.json 의 지난 판)에서. 모자란 줄은 LIST_SAMPLE."""
    import html as H
    rows, seen = [], set()
    try:
        log = subprocess.run(["git", "log", "--format=%h", "origin/gh-pages", "--", "cards/report.json"], cwd=ROOT,
                             capture_output=True, text=True, encoding="utf-8").stdout.split()
    except OSError:
        log = []
    for h in log:
        try:
            j = state_git.json_of(h + ":cards/report.json")
        except ValueError:
            continue
        if not j:
            continue
        d = j.get("date")
        if not d or d in seen:
            continue
        seen.add(d)
        s = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", " ".join((j.get("sections") or {}).values())))).strip()
        rows.append((d, s))
    for d, s in LIST_SAMPLE:
        if d not in seen and len(rows) < n:
            rows.append((d, s))
    return sorted(rows, reverse=True)[:n]


def list_shell():
    """글 목록(라벨) 글 칸 — 제목(h3.post-title)은 테마 JS 가 다른 PC 글 화면과 같은 머리 줄(‹ · 이름)로 바꾼다."""
    import html as H
    cards = []
    for d, s in list_rows():
        y, m, dd = d.split(".")
        t = f"{int(y)}년 {int(m)}월 {int(dd)}일 {LIST_NAME}"
        cards.append('<article class="post-card"><div class="post-card-body">'
                     f'<h3 class="post-card-title"><a href="mock_pc_report_us.html">{H.escape(t)}</a></h3>'
                     f'<div class="post-card-snippet">{H.escape(s)}</div></div></article>')
    # 머리 줄 = 제목 한 줄만 — 테마 스크립트가 다른 글 화면과 같은 ‹ 뒤로 · 메뉴 이름 · 공유 줄로 바꾼다(라벨 목록 머리 줄과 같은 꼴)
    head = f'<h3 class="post-title entry-title">{LIST_NAME}</h3>'
    # 목업만 — 글 칸(.post-body) 안이라 링크가 글 속 링크색(파랑)을 받는다 → 운영 목록(.reports)과 같은 검정 · 누를 때 보라
    fix = ('<style>.pc-label-list .post-card-title a{color:var(--ink);text-decoration:none;}'
           '.pc-label-list .post-card-title a:hover{color:#6D28D9;}'
           '.pc-label-list .blog-pager a{color:#111;text-decoration:none;}</style>')
    return ('<div class="post-shell"><article class="post-outer-container"><div class="post">' + fix + head +
            '<div class="post-body entry-content pc-label-list">'
            '<div class="post-grid dated-list">' + "".join(cards) + '</div>'
            '<div class="blog-pager"><a class="blog-pager-older-link" href="#">리포트 10개 더 보기</a></div>'
            '</div></div></article></div>')


MENU_RIGHT = True   # 메뉴 오른쪽 배치 = PC 목업 모두(12-23, 소개 고정 페이지 시험 배치를 일괄 적용). False 면 예전 왼쪽 메뉴


def page_shell(src):
    """본문 목업 → 글 칸(<div class="post-shell"> … </main> 앞). 상대 주소 그림(src=)은 그 목업 폴더 기준으로 고쳐 다른 폴더에서도 보이게."""
    if src == "@label-list":
        return list_shell()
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
              "\n    if (/^https:\\/\\/(cdn\\.jsdelivr\\.net|img\\.newfact\\.app)\\//.test(u)) return __realFetch.apply(window, arguments);   /* PC 목업 — 운영과 같은 공개 자료 */"
              "\n    if (/stock-lists\\/output\\/lists\\//.test(u)) return __realFetch.apply(window, arguments);   /* PC 목업 — 종목 모아보기 = 로컬 목록 파일 */")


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
    # 글 화면 = 처음부터 item-view(운영 블로거와 같게) — 미리보기는 화면 고르기(setView)가 테마 스크립트보다 늦게 붙여, 공유 버튼을 제목 줄로 옮기는 스크립트가 그냥 지나갔다
    h, n2 = re.subn(r'<body data-pv-view="home"', '<body data-pv-view="' + view + '"' + (' data-home-mkt="' + mkt + '"' if view == "home" else '')
                    + ' class="' + ('item-view no-dashboard' if view == "post" else '') + (' pc-menu-right' if MENU_RIGHT else '') + '"', h, count=1)
    assert n1 and n2 and FETCH in h, f"미리보기 구조가 다름 (머리 줄 {n1} · body {n2} · fetch {FETCH in h})"
    assert PV_VIEW in h, "미리보기 화면 고르기 코드가 바뀜 — PV_VIEW 를 다시 맞출 것"
    h = h.replace(PV_VIEW, "setView('" + view + "');   /* PC 목업 — 화면 고정(앞서 본 화면 기억 · 주소 #home 을 따르지 않게) */", 1)
    if src:   # 글 칸 = 본문 목업 것. 미리보기 글 칸은 <div id="pv-post"> 바로 안 한 덩어리(두 칸 들여 쓴 </div> 가 끝)
        a = h.index('<div id="pv-post">') + len('<div id="pv-post">')
        b = h.index("\n  </div>", a)
        shell = page_shell(src)
        h = h[:a] + "\n" + shell + h[b:]
    if (dst or "") == "mock_pc_weekly.html":   # 주간 시황 `Newfact 기록으로 본 한 주` 카드 = PC 1열 표시(원본 weekly_render.records_card 에도 넣음 — 그 목업 원본은 공개 자료를 받아 회사 PC 에선 다시 안 만듦)
        k = h.index("Newfact 기록으로 본 한 주</h2>")
        e = min(x for x in (h.find("<h2", k), h.find("다음 주에 볼 것은", k), h.find("<script", k)) if x > 0)   # 기록 카드 칸만
        h = h[:k] + h[k:e].replace('data-grid="2"', 'data-grid="2" data-pc-col="1"') + h[e:]
    h = h.replace(FETCH, FETCH_REAL, 1)
    h = h.replace('<div id="as-lists" data-local="lists/">', '<div id="as-lists" data-local="../../stock-lists/output/lists/">')   # 종목 모아보기 = 로컬 목록 파일(목업 서버로 열 때)
    if mkt == "us" and view == "home":   # 공개 자료를 진짜로 읽는 줄보다 앞에
        h = h.replace(FETCH, FETCH + FAKE_US_FETCH, 1)
    if "거래량 · 거래대금 = 시총 TOP 10 과 같은 값" not in h:   # 테마 원본에 이미 들어갔으면(12-23 적용) 건너뜀
        assert WATCH_ROW in h, "테마 종목 줄 코드가 바뀜 — WATCH_ROW 를 다시 맞출 것"
        h = h.replace(WATCH_ROW, WATCH_ROW_VOL, 1)
    if "NT_PC" not in h:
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
