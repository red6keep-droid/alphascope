"""한국 홈 `Newfact 주요 기사` 카드 목업 — 페이지가 있는 뉴스(Newfact 기사 = 블로그 글)만, Hot Issue · Column 같은 배너 카드.

한 장 = 기사 하나: 왼쪽 제목 · 오른쪽 기사 자료 사진을 정사각형으로 자른 그림(object-fit: cover). 4초마다 왼쪽으로 넘김 · 점.
A안 확정(제목 20 두 줄 · 오른쪽 정사각형 사진) — 사진 한 변 62 · 68 두 시안(같은 파일 안, 카드 위 이름표).
바탕 = 실제 블로그 한국 홈(www.newfact.app/p/korea.html)을 받아 <base> 를 붙이고 카드 하나만 끼운다 — 자리 = 한국 증시 카드 바로 아래. 그 밖은 손대지 않는다.
사진 크기 시안 = 화면 아래 단추(목업 전용)로 바꿔 본다.
값 = 12월 11일 실제 발행 기사 셋(사진 = 그 글의 자료 사진 주소). AI 0 · 블로그 쓰기 0, 로컬 HTML 만.

    python experiments/news-posts/mock_home_nf_articles.py
"""
import html
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = "https://www.newfact.app/p/korea.html"   # 바탕 = 실제 블로그 한국 홈(받을 때마다 지금 화면)
OUT = os.path.join(HERE, "output", "mock_home_nf_articles.html")

DATE = "12.11"
ROWS = [   # (제목, 쉼표 앞 강조, 우리 문장 또는 요약 첫 문장, 우리 문장인가, 시각, 이어 쓴 기사인가, 주소, 사진)
    ("한화오션, 미주 · 아시아서 액화천연가스 운반선 · 설비 수주", "한화오션,",
     "두 계약을 합치면 지난해 매출의 28.9%입니다.", True, "12.11 09:51", True,
     "https://www.newfact.app/2026/12/hanwha-ocean-lng-carrier-facility-orders.html", "https://photo.newfact.app/5dc3e2eba4.webp"),
    ("LG에너지솔루션, 사이버 공격 87시간 만에 글로벌 공장 가동 재개", "LG에너지솔루션,",
     "6개 나라 15개 생산시설이 복구와 점검을 마치고 모두 생산을 재개했습니다.", False, "12.11 10:01", False,
     "https://www.newfact.app/2026/12/lg-energy-solution-resumes-global-plants.html", "https://photo.newfact.app/5fce3f7998.webp"),
    ("미국 11월 소비자물가지수 둔화 발표 및 국제 유가 동향", "",
     "미국 노동통계국이 11월 소비자물가지수 둔화를 발표했습니다.", False, "12.11 18:51", False,
     "https://www.newfact.app/2026/12/us-nov-cpi-slowdown-oil-price.html", "https://photo.newfact.app/3d0a3f58fb.webp"),
]

VARIANTS = [("62", "사진 62"), ("68", "사진 68")]   # 사용자 12-12: A안 확정 · 56 에서 10% (62) · 다시 10% (68)

CSS = """<style>
.nfv .ib-slide { padding-right: 0; height: auto; display: flex; align-items: center; gap: 12px; }
.nfv .nfv-txt { flex: 1; min-width: 0; }
.nfv .nfv-pic { flex: none; object-fit: cover; border-radius: 8px; background: #F1F5F9; display: block; }
/* A = 제목 20 · 28 두 줄(쉼표 앞 굵게) · 사진 = 정사각형, 글 칸 높이 = 사진 한 변(글은 세로 가운데) */
body[data-pic="62"] .nfv .ib-slide { height: 62px; } body[data-pic="62"] .nfv .nfv-pic { width: 62px; height: 62px; }
body[data-pic="68"] .nfv .ib-slide { height: 68px; } body[data-pic="68"] .nfv .nfv-pic { width: 68px; height: 68px; }
</style>"""

ROLL = """<script>
document.querySelectorAll('.nfv .ib').forEach(function (box) {
  var tr = box.querySelector('.ib-track'), dots = box.querySelectorAll('.ib-dots i'), n = dots.length, k = 0;
  var go = function (i) { k = i % n; tr.style.transform = 'translateX(' + (-100 * k) + '%)'; dots.forEach(function (d, j) { d.className = j === k ? 'on' : ''; }); };
  go(0); if (/still/.test(location.search)) return; setInterval(function () { go(k + 1); }, 4000);
});
</script>"""


def q(t, lead):
    if not lead or not t.startswith(lead):
        return html.escape(t)
    return f"<b>{html.escape(lead)}</b> {html.escape(t[len(lead):].strip())}"


def slide(r):
    t, lead, s, ours, at, cont, href, pic = r
    txt = f'<p class="ib-q">{q(t, lead)}</p>'
    return (f'<a class="ib-slide" href="{html.escape(href)}"><div class="nfv-txt">{txt}</div>'
            f'<img class="nfv-pic" alt="" src="{html.escape(pic)}"/></a>')


def card():
    dots = "".join("<i></i>" for _ in ROWS)
    return ('<div class="report-col nfv" id="nf-post-col">'
            '<div class="ib" role="region" aria-roledescription="carousel" aria-label="Newfact 주요 기사">'
            f'<div class="ib-head"><span class="ib-box" style="background:#111;">News</span><span class="ib-dots" aria-hidden="true">{dots}</span>'
            f'<span class="report-card-date">{DATE}</span></div>'
            f'<div class="ib-view"><div class="ib-track">{"".join(slide(r) for r in ROWS)}</div></div></div></div>\n')


BAR = ('<div style="position:fixed;left:50%;bottom:84px;transform:translateX(-50%);z-index:999;display:flex;gap:6px;padding:6px;background:#111;border-radius:12px;box-shadow:0 4px 16px rgba(0,0,0,.25);">'
       + "".join(f'<button data-pic-btn="{k}" style="font:700 14px/20px sans-serif;padding:10px 14px;border:0;border-radius:8px;background:transparent;color:#fff;">{name}</button>' for k, name in VARIANTS)
       + '</div><script>(function(){var set=function(v){document.body.setAttribute("data-pic",v);document.querySelectorAll("[data-pic-btn]").forEach(function(b){var on=b.getAttribute("data-pic-btn")===v;b.style.background=on?"#fff":"transparent";b.style.color=on?"#111":"#fff";});};'
       'var m=/pic=(\\d+)/.exec(location.search);set(m?m[1]:"62");document.addEventListener("click",function(e){var b=e.target.closest("[data-pic-btn]");if(b)set(b.getAttribute("data-pic-btn"));});})();</script>')   # 목업 전용


def main():
    import subprocess
    page = subprocess.run(["curl", "-s", "-m", "30", LIVE], capture_output=True, check=True).stdout.decode("utf-8")   # 이 맥 파이썬은 인증서 묶음이 없어 curl
    page = page.replace("<head>", '<head><base href="https://www.newfact.app/p/korea.html">', 1)   # 상대 주소 = 블로그
    key = "<div class='report-col' hidden='hidden' id='issue-col'>"   # 한국 증시 카드 다음 · Hot Issue 앞
    i = page.index(key)
    page = page[:i] + CSS + "\n<!-- (목업) Newfact 주요 기사 A안 -->\n" + card() + page[i:]
    page = page.replace("</body>", ROLL + BAR + "</body>", 1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(page)
    print(OUT)


if __name__ == "__main__":
    main()
