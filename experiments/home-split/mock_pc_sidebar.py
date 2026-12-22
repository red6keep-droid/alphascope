"""PC 화면 왼쪽 메뉴 목업 — 오른쪽 서랍 · 오른쪽 고정 메뉴를 왼쪽 좁은 메뉴로, 본문 폭 760.

    python experiments/home-split/mock_pc_sidebar.py     # output/mock_pc_sidebar_us.html · _kr.html · mock_pc_report_us.html · _kr.html

바탕 = 확정된 홈 목업(output/mock_menu_home_us.html · _kr.html, 테마 CSS · JS 그대로)
     + 리포트 목업(daily-report/output/daily_mock.html · kr-market-report/output/kr_report_mock.html — 메뉴 없음, 메뉴와 상관없는 규칙만 보임).
그 위에 PC 규칙 한 덩어리(CSS · JS)만 더한다. 모든 규칙은 `(min-width: 901px)` 안이라 폰 · 태블릿(900 이하)은 바탕과 한 글자도 다르지 않다.
  ① 메뉴 = 가로 200 늘 펼침(접기 없음), 로고는 메뉴 맨 위. 화면 왼쪽에 붙이지 않고 본문과 20 띄움
  ② 본문 폭(--shell) = 760 (지금 980). 메뉴 200 + 여백 20 + 본문 760 = 980 한 덩어리를 화면 가운데에
  ③ 홈 카드 · 리포트 카드 묶음 · 글 속 질문 카드(data-grid=cards) = 1열(2열 배치 없음) · 시황 배너도 본문 폭 안(화면 끝까지 X)
  ④ 본문 글자 한 단계 얇게 = PC 글자 테두리(-webkit-text-stroke 0.25px, build_theme.PC_STROKE) 뺌
  ⑤ 헤더 오른쪽 메뉴 버튼 · 서랍 닫기 · 가림막은 PC 에서 쓰지 않음. `지난 리포트` 줄 링크는 이름 링크와 주소가 같아 PC 메뉴에선 뺌
적용 때: PC_CSS → alphaflow-home.html 의 옛 PC 서랍 규칙(901 · 1420 has-bar) 자리, PC_JS → 메뉴 스크립트 끝.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
SRC = {"us": "mock_menu_home_us.html", "kr": "mock_menu_home_kr.html"}
DST = {"us": "mock_pc_sidebar_us.html", "kr": "mock_pc_sidebar_kr.html"}

PC_CSS = """
/* PC 왼쪽 메뉴 · 본문 폭 760 — 901 이상만. 폰 · 태블릿 서랍은 위 규칙 그대로 */
@media (min-width: 901px) {
  :root { --side-w: 200px; --side-gap: 20px; --shell: 760px;
    --side-x: max(12px, calc((100vw - var(--sbw, 0px) - var(--side-w) - var(--side-gap) - var(--shell)) / 2)); }   /* 메뉴 왼쪽 끝 = 980 덩어리를 가운데에 둔 자리 */
  body { -webkit-text-stroke: 0; }   /* 글자 한 단계 얇게 */
  .post-body [data-grid="cards"] { grid-template-columns: minmax(0, 1fr); }   /* 글 속 질문 카드 1열 — 681 ~ 900 태블릿은 테마 2열 그대로 */
  body.has-bar { padding-left: calc(var(--side-x) + var(--side-w) + var(--side-gap)); padding-right: var(--side-x) !important; }
  body.has-bar .main-content, body.has-bar.item-view .main-content { max-width: var(--shell); padding-left: 0; padding-right: 0; }
  body.has-bar .navbar { padding-left: 0; padding-right: 0; }
  body.has-bar .nav-toggle, body.has-bar .nav-close, body.has-bar .nav-overlay { display: none !important; }
  /* 1열 — 홈 카드 · 리포트 카드 묶음 */
  body.has-bar .home-cards, body.has-bar .briefing-main { grid-template-columns: minmax(0, 1fr); }
  /* 시황 배너 · 그 아래 뉴스 띠 = 본문 폭 안, 둘이 한 덩어리로 위 · 아래 모서리 12 */
  body.has-bar .cm-wide { margin-left: 0; margin-right: 0; border-radius: 12px 12px 0 0; overflow: hidden; }
  body.has-bar .event-banner { box-shadow: none; clip-path: none; border-radius: 0 0 12px 12px; }
  body.has-bar .cm-wide[hidden] + .event-banner { border-radius: 12px; }
  /* 로고 = 메뉴 맨 위 */
  body.has-bar .navbar .logo { position: fixed; top: 0; left: var(--side-x); z-index: 46; width: var(--side-w); height: 64px; padding: 0 20px; box-sizing: border-box; overflow: hidden; }
  body.has-bar .navbar .logo-full { width: 114px; height: 26px; }
  /* 메뉴 틀 */
  html body.has-bar .menu-items { position: fixed; top: 0; left: var(--side-x); right: auto; bottom: 0; z-index: 45; width: var(--side-w) !important; padding: 64px 0 0; transform: none !important; transition: none; box-shadow: none !important; border: 0; background: transparent; overflow-x: hidden; overflow-y: auto; scrollbar-width: thin; }
  body.has-bar .menu-items .menu-me { position: static; padding: 4px 8px 8px; }
  body.has-bar .menu-items .menu-me-btn { width: 100%; height: 40px; padding: 0 12px; border-radius: 8px; font-size: 15px; gap: 10px; }
  body.has-bar .menu-items .menu-me-btn:hover { background: #F1F5F9; }
  body.has-bar .menu-items .menu-me-pic { flex: none; }
  /* 미국 증시 · 한국 증시 = 다른 줄과 같은 꼴(국기가 아이콘) */
  body.has-bar .menu-items .menu-mk { display: flex; flex-direction: column; gap: 2px; padding: 0 8px 8px; margin-bottom: 8px; border-bottom: 1px solid var(--border); }
  body.has-bar .menu-items .menu-mk .nav-item { justify-content: flex-start; gap: 10px; height: 40px; padding: 0 12px !important; border: 0 !important; border-radius: 8px; font-size: 15px !important; white-space: nowrap; }
  body.has-bar .menu-items .menu-mk .nav-item[aria-current="page"] { background: #F1F5F9; }
  body.has-bar .menu-items .menu-mk .mf { width: 20px; height: 20px; }
  /* 줄 */
  body.has-bar .menu-items .menu-row, body.has-bar .menu-items .menu-acc { border-bottom: 0; padding: 0 8px; }
  body.has-bar .menu-items .menu-row + .menu-row, body.has-bar .menu-items .menu-acc, body.has-bar .menu-items .menu-acc + .menu-row { margin-top: 2px; }
  body.has-bar .menu-items .menu-past { display: none; }
  body.has-bar .menu-items .menu-row .nav-item, body.has-bar .menu-items .menu-acc summary { gap: 10px; height: 40px; padding: 0 12px !important; border-radius: 8px; font-size: 15px !important; line-height: 22px !important; font-weight: 500; white-space: nowrap; }
  body.has-bar .menu-items .menu-row .nav-item:hover, body.has-bar .menu-items .menu-acc summary:hover, body.has-bar .menu-items .menu-mk .nav-item:hover, body.has-bar .menu-items .menu-acc-b .nav-item:hover { background: #F1F5F9; }
  body.has-bar .menu-items .nav-item.is-here { background: #F1F5F9; box-shadow: none; font-weight: 700; }
  body.has-bar .menu-items .menu-acc .mc { width: 16px; height: 16px; }
  body.has-bar .menu-items .menu-acc-b { padding: 2px 0 4px; }
  body.has-bar .menu-items .menu-acc-b .nav-item { padding: 8px 12px 8px 42px !important; border-radius: 8px; font-size: 14px !important; line-height: 20px !important; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  body.has-bar .menu-items .menu-site { justify-content: flex-start; margin-top: auto; padding: 12px 14px 12px; border-top: 1px solid var(--border); }
  body.has-bar .menu-items .menu-site a { padding: 2px 6px; font-size: 12px; line-height: 18px; }
  body.has-bar .menu-items .menu-site i { display: none; }
}
"""

PC_JS = """
/* 폰 · 태블릿에서 연 서랍을 연 채로 PC 폭으로 넓히면 닫는다(화면 잠금이 남지 않게). 폰 · 태블릿에서는 아무것도 하지 않는다 */
(function () {
  var menu = document.getElementById('primary-menu'), pc = window.matchMedia('(min-width: 901px)');
  if (!menu || !document.body.classList.contains('has-bar')) return;
  function onPc() { if (pc.matches && menu.classList.contains('is-open')) { var c = menu.querySelector('.nav-close'); if (c) c.click(); } }
  (pc.addEventListener ? pc.addEventListener('change', onPc) : pc.addListener(onPc));
  /* 세로 스크롤바 폭(--sbw) — 100vw 에 스크롤바가 들어가 메뉴 · 본문 덩어리가 반 칸 밀리지 않게 */
  function sbw() { document.documentElement.style.setProperty('--sbw', (window.innerWidth - document.documentElement.clientWidth) + 'px'); }
  sbw(); window.addEventListener('resize', sbw); window.addEventListener('load', sbw);
})();
"""

MOCK_ONLY = "@media (min-width: 901px) { .mk-new { display: none !important; } }"   # 바탕 목업의 `새로 넣음` 표시 — 이번 목업 주제가 아니라 숨김


ROOT = os.path.dirname(os.path.dirname(HERE))
REPORT = {"mock_pc_report_us.html": os.path.join(ROOT, "experiments", "daily-report", "output", "daily_mock.html"),
          "mock_pc_report_kr.html": os.path.join(ROOT, "experiments", "kr-market-report", "output", "kr_report_mock.html")}


def build_report(dst, src):
    """리포트 목업에 PC 규칙(CSS)만 넣는다 — 메뉴가 없는 목업이라 본문 폭 · 글자 굵기 · 카드 1열만 보인다."""
    with open(src, encoding="utf-8") as f:
        h = f.read()
    h = h.replace("</style></head>", PC_CSS + "\n</style></head>", 1)
    h = h.replace("<head>", '<head><base href="' + os.path.relpath(os.path.dirname(src), OUT).replace(os.sep, "/") + '/">', 1)   # 그림 · 데이터 상대 주소
    with open(os.path.join(OUT, dst), "w", encoding="utf-8") as f:
        f.write(h)
    print("wrote", dst)


def build(mkt):
    """바탕 홈 목업 하나에 PC 규칙(CSS · JS)을 넣고 미국 ↔ 한국 링크를 새 파일로 바꿔 쓴다."""
    with open(os.path.join(OUT, SRC[mkt]), encoding="utf-8") as f:
        h = f.read()
    for m in SRC:
        h = h.replace(SRC[m], DST[m])
    h = h.replace("</style></head>", PC_CSS + MOCK_ONLY + "\n</style></head>", 1)
    h = h.replace("</body>", "<script>" + PC_JS + "</script></body>", 1)
    with open(os.path.join(OUT, DST[mkt]), "w", encoding="utf-8") as f:
        f.write(h)
    print("wrote", DST[mkt])


if __name__ == "__main__":
    for k in SRC:
        build(k)
    for d, s_ in REPORT.items():
        build_report(d, s_)
