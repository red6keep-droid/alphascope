"""PC 화면 왼쪽 메뉴 목업 — 오른쪽 서랍 · 오른쪽 고정 메뉴를 왼쪽 좁은 메뉴로, 아이콘으로 접고 펴기.

    python experiments/home-split/mock_pc_sidebar.py     # output/mock_pc_sidebar_us.html · mock_pc_sidebar_kr.html

바탕 = 확정된 홈 목업(output/mock_menu_home_us.html · _kr.html, 테마 CSS · JS 그대로).
그 위에 PC 규칙 한 덩어리(CSS · JS)만 더한다. 모든 규칙은 `(min-width: 901px)` 안이라 폰 · 태블릿(900 이하)은 바탕과 한 글자도 다르지 않다.
  ① 메뉴 = 화면 왼쪽 끝 위에서 아래까지(로고는 메뉴 맨 위), 펼침 가로 200 · 접힘 가로 64(아이콘만, 마우스를 올리면 이름)
  ② 맨 아래 `메뉴 접기` 아이콘으로 접고 펴기, 고른 상태는 브라우저에 기억(as-side). 처음 = 화면 1180 이상 펼침 · 그보다 좁으면 접힘
  ③ 헤더 오른쪽 메뉴 버튼 · 서랍 닫기 · 가림막은 PC 에서 쓰지 않음. `지난 리포트` 줄 링크는 이름 링크와 주소가 같아 PC 메뉴에선 뺌
적용 때: PC_CSS → alphaflow-home.html 의 옛 PC 서랍 규칙(901 · 1420 has-bar) 자리, PC_JS → 메뉴 스크립트 끝.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
SRC = {"us": "mock_menu_home_us.html", "kr": "mock_menu_home_kr.html"}
DST = {"us": "mock_pc_sidebar_us.html", "kr": "mock_pc_sidebar_kr.html"}

PC_CSS = """
/* PC 왼쪽 메뉴 — 901 이상만. 폰 · 태블릿 서랍은 위 규칙 그대로 */
@media (min-width: 901px) {
  :root { --side-w: 200px; }
  html.side-mini { --side-w: 64px; }
  body.has-bar { padding-left: var(--side-w); padding-right: 0 !important; transition: padding-left .18s ease; }
  body.has-bar .nav-toggle, body.has-bar .nav-close, body.has-bar .nav-overlay { display: none !important; }
  /* 로고 = 메뉴 맨 위. 접히면 마크만 */
  body.has-bar .navbar .logo { position: fixed; top: 0; left: 0; z-index: 46; width: var(--side-w); height: 64px; padding: 0 20px; box-sizing: border-box; overflow: hidden; transition: width .18s ease, padding .18s ease; }
  body.has-bar .navbar .logo-full { width: 114px; height: 26px; }
  html.side-mini body.has-bar .navbar .logo { padding: 0 0 0 18px; }
  html.side-mini body.has-bar .navbar .logo-full { clip-path: inset(0 78% 0 0); }
  /* 메뉴 틀 */
  html body.has-bar .menu-items { position: fixed; top: 0; left: 0; right: auto; bottom: 0; z-index: 45; width: var(--side-w) !important; padding: 64px 0 0; transform: none !important; transition: width .18s ease; box-shadow: none !important; border-left: 0; border-right: 1px solid var(--border); overflow-x: hidden; overflow-y: auto; scrollbar-width: thin; }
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
  body.has-bar .menu-items .menu-site { justify-content: flex-start; margin-top: auto; padding: 12px 14px 8px; border-top: 1px solid var(--border); }
  body.has-bar .menu-items .menu-site a { padding: 2px 6px; font-size: 12px; line-height: 18px; }
  body.has-bar .menu-items .menu-site i { display: none; }
  /* 맨 아래 접기 버튼 — 메뉴가 길어도 늘 보이게 바닥에 붙인다 */
  .side-fold { display: flex; align-items: center; gap: 10px; position: sticky; bottom: 0; flex: none; width: 100%; height: 48px; padding: 0 22px; border: 0; border-top: 1px solid var(--border); background: var(--surface, #fff); font: inherit; font-size: 14px; line-height: 20px; color: #6B7280; cursor: pointer; white-space: nowrap; }
  .side-fold:hover { color: #111; background: #F8FAFC; }
  .side-fold svg { width: 20px; height: 20px; flex: none; transition: transform .18s ease; }
  /* 접힘 = 아이콘만 */
  html.side-mini body.has-bar .menu-items .menu-row .nav-item, html.side-mini body.has-bar .menu-items .menu-acc summary, html.side-mini body.has-bar .menu-items .menu-mk .nav-item, html.side-mini body.has-bar .menu-items .menu-me-btn { justify-content: center; padding: 0 !important; gap: 0; }
  html.side-mini body.has-bar .menu-items .nav-item > span, html.side-mini body.has-bar .menu-items .menu-acc summary > span, html.side-mini body.has-bar .menu-items .menu-acc .mc, html.side-mini body.has-bar .menu-items .menu-me-n, html.side-mini .side-fold span { display: none; }
  html.side-mini body.has-bar .menu-items .menu-mk .nav-item { font-size: 0 !important; }
  html.side-mini body.has-bar .menu-items .menu-acc-b, html.side-mini body.has-bar .menu-items .menu-site { display: none; }
  html.side-mini .side-fold { justify-content: center; padding: 0; }
  html.side-mini .side-fold svg { transform: rotate(180deg); }
}
@media (max-width: 900px) { .side-fold { display: none; } }
"""

PC_JS = """
/* PC 왼쪽 메뉴 접기 · 펴기 — 901 이상에서만 html.side-mini 를 붙인다. 폰 · 태블릿은 아무것도 바꾸지 않는다 */
(function () {
  var menu = document.getElementById('primary-menu');
  if (!menu || !document.body.classList.contains('has-bar')) return;
  var KEY = 'as-side', pc = window.matchMedia('(min-width: 901px)'), root = document.documentElement;
  var btn = document.createElement('button');
  btn.type = 'button'; btn.className = 'side-fold';
  btn.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3.5" y="4" width="17" height="16" rx="2.5"/><path d="M9 4v16"/><path d="M15.5 9.5L13 12l2.5 2.5"/></svg><span>메뉴 접기</span>';
  menu.appendChild(btn);
  function saved() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function names(on) {   /* 접혔을 때만 마우스를 올리면 이름이 보이게 */
    [].forEach.call(menu.querySelectorAll('.menu-row .nav-item, .menu-mk .nav-item, .menu-acc summary, .menu-me-btn'), function (a) {
      if (on) a.setAttribute('title', a.textContent.replace(/\\s+/g, ' ').trim()); else a.removeAttribute('title');
    });
  }
  function apply() {
    var mini = pc.matches && (saved() ? saved() === 'mini' : window.innerWidth < 1180);
    root.classList.toggle('side-mini', mini);
    btn.setAttribute('aria-expanded', String(!mini));
    btn.setAttribute('aria-label', mini ? '메뉴 펴기' : '메뉴 접기');
    names(mini);
    if (pc.matches && menu.classList.contains('is-open')) { var c = menu.querySelector('.nav-close'); if (c) c.click(); }   /* 폰에서 연 서랍을 연 채로 넓히면 닫는다 */
  }
  btn.addEventListener('click', function () {
    var mini = !root.classList.contains('side-mini');
    try { localStorage.setItem(KEY, mini ? 'mini' : 'open'); } catch (e) {}
    apply();
  });
  /* 접힌 상태에서 Hot Issue 를 누르면 메뉴를 펴고 연다 */
  menu.addEventListener('click', function (e) {
    var s = e.target.closest && e.target.closest('.menu-acc summary');
    if (s && root.classList.contains('side-mini')) { try { localStorage.setItem(KEY, 'open'); } catch (er) {} apply(); }
  });
  (pc.addEventListener ? pc.addEventListener('change', apply) : pc.addListener(apply));
  apply();
})();
"""

MOCK_ONLY = "@media (min-width: 901px) { .mk-new { display: none !important; } }"   # 바탕 목업의 `새로 넣음` 표시 — 이번 목업 주제가 아니라 숨김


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
