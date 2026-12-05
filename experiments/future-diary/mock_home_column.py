"""홈 `Newfact 칼럼` 카드 목업 — 홈 목업(home-split/output/mock_menu_home_*.html)의 증시 전망 카드 바로 아래에 칼럼 카드를 끼운다.

    python experiments/future-diary/mock_home_column.py     # output/mock_future_home_kr.html · mock_future_home_us.html

- 카드 꼴 = Hot Issue · 증시 전망과 같은 배너 카드(.ib): 라벨 상자 + 날짜, 질문 한 줄(20 / 28, 두 줄까지), 오른쪽 그림 자리 100 × 56.
- 오른쪽 그림 = 그 홈 시장의 칼럼 결론 캐릭터(정사각 · 바탕 없음, 56 × 56). 결론이 시장마다 갈리면 한국 홈 · 미국 홈 그림이 다르다.
- 홈 목업을 먼저 그려 둔다(home-split/mock_menu.py). 테마 = index.html · alphaflow-home.html `column-col` · renderColumns(자료 = gh-pages columns.json, publish_column.py). AI 0.
"""
import base64
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.join(BASE, "..", "home-split", "output")
CHARS = os.path.join(BASE, "..", "course", "chars")
OUT = os.path.join(BASE, "output")
COLOR = "#15803D"   # 라벨 상자 — Hot Issue 빨강 · 증시 전망 보라와 겹치지 않는 녹색
LABEL = "Column"   # 라벨 = 영어 Column 하나(Newfact 붙이지 않음, 2026-12-05)
ART = 80   # 캐릭터 80 × 80(72 에서 10% 키워 정수로) — 카드 세로 가운데(390 폭 계산값: 카드 154 · 위아래 37 · 증시 전망 카드와 같은 높이). 카드 줄 높이는 다른 배너 카드와 같은 56 (2026-12-05)
# 한 편 = 한 장. q = 홈 카드 문장(강조만 <b>), img = 칼럼 캐릭터 그림(시장별 dict 또는 한 장 · 여러 장 list), href = 글
# 그림 = 그 홈 시장의 결론 캐릭터 — 칼럼 결론이 시장마다 갈리면 한국 홈 · 미국 홈 그림이 다르다(글 본문 결론 말풍선과 같은 그림)
CARDS = [
    {"q": "<b>양자 컴퓨터 공포</b>, 비트코인 급락은 계속될까?", "href": "mock_future_quantum.html", "img": "column_quantum_coin.webp"},
    {"q": "올 연말 <b>산타 랠리</b>, 정말 올까?", "href": "mock_future_santa.html", "img": "column_santa_hat.webp"},
]
# 한 편 = 캐릭터 하나, 편마다 상승이 · 하락이를 번갈아(넘어갈 때 같은 캐릭터가 이어 나오지 않게, 2026-12-05). 최신 편 먼저(테마 columns.json 순서)
ROLL_JS = """<script>(function(){var col=document.getElementById('column-col');if(!col)return;var tr=col.querySelector('.ib-track'),ds=[].slice.call(col.querySelectorAll('.ib-dots i')),pics=[].slice.call(col.querySelectorAll('[data-col-pic]')),n=ds.length,cur=0;if(n<2)return;
function go(i,anim){tr.style.transition=anim===false?'none':'';cur=i;tr.style.transform='translateX('+(-100*i)+'%)';ds.forEach(function(d,k){d.classList.toggle('on',k===i%n);});pics.forEach(function(p,k){p.style.opacity=k===i%n?1:0;});}
tr.addEventListener('transitionend',function(){if(cur===n){go(0,false);void tr.offsetHeight;tr.style.transition='';}});
if(!(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches))setInterval(function(){go(cur+1);},4000);})();</script>"""
def _b64(name):
    with open(os.path.join(CHARS, name), "rb") as f:
        return base64.b64encode(f.read()).decode()


def art(img, mkt):
    if isinstance(img, dict):
        img = img[mkt]
    if isinstance(img, list):   # 둘 나란히 — 오른쪽 그림 자리(100 × 56) 안에 48 × 48 둘
        return ('<span class="ib-art" style="left:auto;width:100px;height:56px;display:flex;align-items:center;justify-content:flex-end;gap:4px;">'
                + "".join(f'<img alt="" src="data:image/webp;base64,{_b64(n)}" style="width:48px;height:48px;object-fit:contain;">' for n in img)
                + "</span>")
    return (f'<img alt="" data-col-pic="1" src="data:image/webp;base64,{_b64(img)}" '
            f'style="position:absolute;right:0;top:50%;transform:translateY(-50%);width:{ART}px;height:{ART}px;object-fit:contain;pointer-events:none;transition:opacity .3s;">')


def card(mkt, img=None, label=""):
    one = [f'<a class="ib-slide" href="{c["href"]}" style="padding-right:{ART + 12}px;"><p class="ib-q">{c["q"]}</p></a>' for c in CARDS]
    slides = "".join(one + (one[:1] if len(one) > 1 else []))   # 끝에 첫 장을 한 번 더 — 테마 ibRoll 과 같은 이어 넘김
    pic = "".join(art(c["img"], mkt).replace('pointer-events:none;', f'pointer-events:none;opacity:{0 if k else 1};') for k, c in enumerate(CARDS)) if not img else art(img, mkt)   # 그림 = 카드(.ib) 기준 세로 가운데 — 글 칸(.ib-slide) 안에 두면 카드 가운데로 못 옴. 여러 편이면 테마에서 넘길 때 그림도 바꾼다
    dots = "".join(f'<i{" class=\'on\'" if k == 0 else ""}></i>' for k in range(len(CARDS))) if len(CARDS) > 1 else ""
    tag = (f'<p style="margin:0 0 8px;font-size:13px;line-height:20px;font-weight:700;color:#B45309;">{label}</p>' if label else "")
    return ('<div class="report-col" id="column-col" style="grid-column:1 / -1;">' + tag +
            f'<div class="ib" role="region" aria-label="{LABEL}">'
            f'<div class="ib-head"><span class="ib-box" style="background:{COLOR};">{LABEL}</span>'
            f'<span class="ib-dots" aria-hidden="true">{dots}</span></div>'
            f'<div class="ib-view"><div class="ib-track">{slides}</div></div>{pic}</div></div>\n' + ROLL_JS)


def main():
    os.makedirs(OUT, exist_ok=True)
    for mkt in ("kr", "us"):
        src = os.path.join(HOME, f"mock_menu_home_{mkt}.html")
        if not os.path.exists(src):
            sys.exit(f"홈 목업이 없다: {src} (home-split/mock_menu.py 먼저)")
        html = open(src, encoding="utf-8").read()
        mark = '<div class="report-col" id="radar-col"'
        if html.count(mark) != 1:
            sys.exit("끼울 자리(증시 전망 카드 아래)를 못 찾음")
        html = html.replace(mark, card(mkt) + mark, 1)
        name = "한국" if mkt == "kr" else "미국"
        html = re.sub(r"<title>.*?</title>", f"<title>홈 Newfact 칼럼 카드 — {name} 홈 (증시 전망 아래)</title>", html, count=1, flags=re.S)
        dst = os.path.join(OUT, f"mock_future_home_{mkt}.html")
        open(dst, "w", encoding="utf-8").write(html)
        print("만듦:", dst)


if __name__ == "__main__":
    main()
