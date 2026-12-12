"""하단 메뉴 아래 여백 목업 — 크롬(아이폰) 아래 메뉴가 사라졌을 때 우리 하단 메뉴 아래에 남는 빈 칸, 지금 ↔ 바꾼 뒤.

    python experiments/home-split/mock_tabbar_gap.py     # output/mock_tabbar_gap.html

지금   = padding-bottom: max(15px, 홈 막대 자리)          → 크롬 메뉴가 숨으면 홈 막대 자리(아이폰 34) 만큼 뜸
바꾼 뒤 = padding-bottom: max(15px, 홈 막대 자리 − 19px)   → 아이폰 = 15 그대로(홈 막대가 메뉴 아래 15 안에 들어감, 네이버 증권과 같은 붙음)
화면 위 숫자 = 이 폰에서 지금 잰 홈 막대 자리 · 메뉴 아래 여백(브라우저 계산값).
"""
import io
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
src = io.open(os.path.join(ROOT, "build_theme.py"), encoding="utf-8").read()
nav = re.search(r"(<nav aria-label='주요 페이지' class='as-tabbar'>.*?</nav>)", src, re.S).group(1)
css = re.search(r"(/\* 하단 고정 메뉴 — .*?\n  \.a2hs .*?\n\})", src, re.S).group(1)

out = f"""<!doctype html><html lang="ko" class="now"><head><meta charset="utf-8">
<meta content='width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no' name='viewport'/>
<title>하단 메뉴 아래 여백 · 크롬 메뉴 숨을 때</title>
<style>
body {{ margin: 0; font: 16px/1.6 -apple-system, "Apple SD Gothic Neo", sans-serif; color: #111; background: #fff; }}
{css}
html.new .as-tabbar {{ height: calc(56px + max(15px, calc(env(safe-area-inset-bottom) - 19px))); padding-bottom: max(15px, calc(env(safe-area-inset-bottom) - 19px)); }}
html.new body {{ padding-bottom: calc(56px + max(15px, calc(env(safe-area-inset-bottom) - 19px))); }}
.bar {{ position: sticky; top: 0; z-index: 50; display: flex; gap: 8px; padding: 12px 16px; background: #fff; border-bottom: 1px solid #E2E8F0; }}
.bar button {{ flex: 1; height: 44px; border: 1px solid #E2E8F0; border-radius: 10px; background: #fff; font: 600 15px/1 inherit; color: #5b6370; }}
.bar button[aria-pressed=true] {{ background: #1d2127; border-color: #1d2127; color: #fff; }}
.info {{ padding: 12px 16px; font-size: 14px; line-height: 22px; color: #475569; background: #F8FAFC; }}
.info b {{ color: #111; }}
.fill p {{ margin: 0; padding: 14px 16px; border-bottom: 1px solid #F1F5F9; color: #94A3B8; }}
#probe {{ position: fixed; bottom: 0; height: 0; padding-bottom: env(safe-area-inset-bottom); visibility: hidden; }}
</style></head><body>
<div class="bar"><button type="button" data-k="now" aria-pressed="true">지금</button><button type="button" data-k="new" aria-pressed="false">바꾼 뒤</button></div>
<div class="info">아래로 내려 크롬 아래 메뉴가 숨은 뒤 하단 메뉴 아래 흰 칸을 보세요.<br>
이 폰 홈 막대 자리 <b id="v-env">-</b> · 메뉴 아래 여백 <b id="v-pad">-</b></div>
<div class="fill">{''.join(f'<p>본문 줄 {i}</p>' for i in range(1, 61))}</div>
<div id="probe"></div>
{nav}
<script>
function m() {{
  document.getElementById('v-env').textContent = Math.round(document.getElementById('probe').getBoundingClientRect().height) + 'px';
  document.getElementById('v-pad').textContent = getComputedStyle(document.querySelector('.as-tabbar')).paddingBottom;
}}
document.querySelectorAll('.bar button').forEach(function (b) {{ b.onclick = function () {{
  document.documentElement.className = b.dataset.k;
  document.querySelectorAll('.bar button').forEach(function (x) {{ x.setAttribute('aria-pressed', x === b); }}); m(); }}; }});
document.querySelector('.as-tabbar a').classList.add('on');
m(); addEventListener('resize', m); addEventListener('scroll', m, {{ passive: true }});
</script></body></html>"""
fp = os.path.join(HERE, "output", "mock_tabbar_gap.html")
io.open(fp, "w", encoding="utf-8", newline="\n").write(out)
print(fp)
