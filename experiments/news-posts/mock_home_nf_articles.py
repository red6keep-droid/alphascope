"""한국 홈 `Newfact 주요 기사` 카드 목업 — 페이지가 있는 뉴스(Newfact 기사 = 블로그 글)만, Hot Issue · Column 같은 배너 카드.

한 장 = 기사 하나: 왼쪽 제목 · 오른쪽 기사 자료 사진을 정사각형으로 자른 그림(object-fit: cover). 4초마다 왼쪽으로 넘김 · 점.
시안 넷(같은 파일 안, 카드 위 이름표): A = 다른 배너 카드와 같은 높이 · B = 사진 크게 + 시각 줄 · C = 제목 + 우리 문장 · D = 사진이 카드 오른쪽 끝까지.
바탕 = 한국 홈 목업(home-split/output/mock_home_kr.html)에 끼운다 — 자리 = 한국 증시 카드 바로 아래. 그 밖은 손대지 않는다.
값 = 12월 11일 실제 발행 기사 셋(사진 = 그 글의 자료 사진 주소). AI 0 · 블로그 쓰기 0, 로컬 HTML 만.

    python experiments/home-split/mock_home_split.py      # 바탕 먼저
    python experiments/news-posts/mock_home_nf_articles.py
"""
import html
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..", "home-split", "output", "mock_home_kr.html")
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

VARIANTS = [   # (열쇠, 이름표, 설명)
    ("a", "A안", "다른 배너 카드와 같은 높이 — 제목 20 두 줄 · 사진 56"),
    ("b", "B안 (추천)", "사진 크게 — 제목 18 굵게 세 줄까지 · 시각 줄 · 사진 88"),
    ("c", "C안", "제목 + 우리 문장 — 제목 17 굵게 두 줄 · 우리 문장 두 줄까지 · 사진 88"),
    ("d", "D안", "사진이 카드 오른쪽 끝까지 — 정사각 = 카드 높이"),
]

CSS = """<style>
.nfv-tag { grid-column: 1 / -1; margin: 0 16px -2px; font-size: 13px; line-height: 19px; font-weight: 700; color: #B91C1C; }
.nfv-tag span { font-weight: 400; color: #6B7280; }
.nfv .ib-slide { padding-right: 0; height: auto; display: flex; align-items: center; gap: 12px; }
.nfv .nfv-txt { flex: 1; min-width: 0; }
.nfv .nfv-pic { flex: none; object-fit: cover; border-radius: 8px; background: #F1F5F9; display: block; }
.nfv .nfv-time { display: flex; align-items: center; gap: 6px; margin: 8px 0 0; font-family: var(--num); font-size: 13px; line-height: 19px; color: #7A7A7A; }
.nfv .nfv-cont { display: inline-flex; align-items: center; height: 19px; padding: 0 6px; border-radius: 4px; background: #F1F5F9; color: #475569; font-size: 12px; font-weight: 500; }
/* A = 배너 카드 높이 56 */
.nfv-a .ib-slide { height: 56px; }
.nfv-a .nfv-pic { width: 56px; height: 56px; }
/* B = 제목 18 · 26 · 700 세 줄까지 + 시각 · 사진 88 */
.nfv-b .ib-q { font-size: 18px; line-height: 26px; font-weight: 700; -webkit-line-clamp: 3; }
.nfv-b .ib-slide { height: 104px; }
.nfv-b .nfv-pic { width: 88px; height: 88px; }
/* C = 제목 17 · 25 · 700 두 줄 + 우리 문장 14 · 21 두 줄까지 · 사진 88 */
.nfv-c .ib-q { font-size: 17px; line-height: 25px; font-weight: 700; }
.nfv-c .nfv-s { margin: 6px 0 0; font-size: 14px; line-height: 21px; color: #4B5563; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.nfv-c .nfv-s.ours { color: #111; font-weight: 500; }
.nfv-c .ib-slide { height: 98px; }
.nfv-c .nfv-pic { width: 88px; height: 88px; }
/* D = 사진이 카드 오른쪽 · 위아래 끝까지 (카드 높이 = 사진 한 변 140) */
.home-cards .report-col.nfv-d { position: relative; overflow: hidden; padding: 0 0 0 10px; }
.nfv-d .ib { margin-right: 0; padding: 0; }
.nfv-d .ib-head { position: absolute; left: 0; top: 30px; z-index: 2; margin: 0; }
.nfv-d .ib-slide { height: 140px; gap: 0; }
.nfv-d .nfv-txt { padding: 66px 14px 0 0; align-self: stretch; }
.nfv-d .ib-q { font-size: 18px; line-height: 26px; font-weight: 700; }
.nfv-d .nfv-pic { width: 140px; height: 140px; border-radius: 0; }
</style>"""

ROLL = """<script>
document.querySelectorAll('.nfv .ib').forEach(function (box) {
  var tr = box.querySelector('.ib-track'), dots = box.querySelectorAll('.ib-dots i'), n = dots.length, k = 0;
  var go = function (i) { k = i % n; tr.style.transform = 'translateX(' + (-100 * k) + '%)'; dots.forEach(function (d, j) { d.className = j === k ? 'on' : ''; }); };
  go(0); if (/still/.test(location.search)) return; setInterval(function () { go(k + 1); }, 4000);
});
</script>"""


def q(t, lead, bold_all=False):
    if bold_all or not lead or not t.startswith(lead):
        return html.escape(t)
    return f"<b>{html.escape(lead)}</b> {html.escape(t[len(lead):].strip())}"


def slide(key, r):
    t, lead, s, ours, at, cont, href, pic = r
    txt = f'<p class="ib-q">{q(t, lead, key != "a")}</p>'
    if key == "b":
        txt += f'<p class="nfv-time"><span>{at}</span>{"<span class=nfv-cont>이어 쓴 기사</span>" if cont else ""}</p>'
    if key == "c":
        txt += f'<p class="nfv-s{" ours" if ours else ""}">{html.escape(s)}</p>'
    return (f'<a class="ib-slide" href="{html.escape(href)}"><div class="nfv-txt">{txt}</div>'
            f'<img class="nfv-pic" alt="" src="{html.escape(pic)}"/></a>')


def card(key, tag, note):
    dots = "".join("<i></i>" for _ in ROWS)
    date = "" if key == "d" else f'<span class="report-card-date">{DATE}</span>'
    return (f'<p class="nfv-tag">{tag} <span>{html.escape(note)}</span></p>\n'
            f'        <div class="report-col nfv nfv-{key}" style="grid-column:1 / -1;">'
            f'<div class="ib" role="region" aria-roledescription="carousel" aria-label="Newfact 주요 기사">'
            f'<div class="ib-head"><span class="ib-box" style="background:#111;">News</span><span class="ib-dots" aria-hidden="true">{dots}</span>{date}</div>'
            f'<div class="ib-view"><div class="ib-track">{"".join(slide(key, r) for r in ROWS)}</div></div></div></div>\n')


def main():
    page = open(BASE, encoding="utf-8").read()
    key = '<div class="report-col" id="issue-col"'   # 한국 증시 카드 다음 · Hot Issue 앞
    i = page.index(key)
    block = CSS + "\n        <!-- (목업) Newfact 주요 기사 시안 넷 -->\n" + "".join(card(*v) for v in VARIANTS)
    page = page[:i] + block + page[i:]
    page = page.replace("</body>", ROLL + "</body>", 1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(page)
    print(OUT)


if __name__ == "__main__":
    main()
