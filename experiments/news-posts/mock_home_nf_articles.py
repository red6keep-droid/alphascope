"""한국 홈 `Newfact 주요 기사` 카드 목업 — 페이지가 있는 뉴스(Newfact 기사 = 블로그 글)만 모은 카드.

화면이 답하는 질문 = "오늘 Newfact 가 페이지로 깊이 쓴 기사는 무엇이고, 다른 기사에 없는 우리 내용은 무엇인가".
줄 = 제목(오늘의 Newfact 줄과 같은 17 · 31 · 700, 두 줄까지) → 우리 문장 한 줄(기사 요약 상자에 붙는 우리 내용 = news_render.our_lead 첫 문장,
없으면 기사 요약 첫 문장) → 시각 · `이어 쓴 기사`(같은 주소에 이어 쓴 글만). 한 화면 한 날짜 = 가장 최근 기사가 있는 날, 5줄 펼침 + 나머지 접기.
바탕 = 한국 홈 목업(home-split/output/mock_home_kr.html)에 카드 하나만 끼운다 — 자리 = 한국 증시 카드 바로 아래. 그 밖은 손대지 않는다.
값 = 12월 11일 실제 발행 기사 세 편(우리 문장은 확정 목업 `한화오션 이어 쓴 판` 소제목). AI 0 · 받기 0, 로컬 HTML 만.

    python experiments/home-split/mock_home_split.py      # 바탕 먼저
    python experiments/news-posts/mock_home_nf_articles.py
"""
import html
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..", "home-split", "output", "mock_home_kr.html")
OUT = os.path.join(HERE, "output", "mock_home_nf_articles.html")

DAY = "12월 11일"
ROWS = [   # (제목, 우리 문장 또는 요약 첫 문장, 우리 문장인가, 시각, 이어 쓴 기사인가, 주소)
    ("미국 11월 소비자물가지수 둔화 발표 및 국제 유가 동향",
     "미국 노동통계국이 11월 소비자물가지수 둔화를 발표한 가운데 전문가들의 금리와 유가 진단이 이어졌습니다.", False,
     "12.11 18:51", False, "https://www.newfact.app/2026/12/us-nov-cpi-slowdown-oil-price.html"),
    ("LG에너지솔루션, 사이버 공격 87시간 만에 글로벌 공장 가동 재개",
     "랜섬웨어로 추정되는 외부 공격으로 가동이 중단되었던 LG에너지솔루션의 6개 나라 15개 생산시설이 복구와 점검을 마치고 모두 생산을 재개했습니다.", False,
     "12.11 10:01", False, "https://www.newfact.app/2026/12/lg-energy-solution-resumes-global-plants.html"),
    ("한화오션, 미주 · 아시아서 액화천연가스 운반선 · 설비 수주",
     "두 계약을 합치면 지난해 매출의 28.9%입니다.", True,
     "12.11 09:51", True, "https://www.newfact.app/2026/12/hanwha-ocean-lng-carrier-facility-orders.html"),
]

MARK = ("<svg viewBox='0 0 126 116' width='14' height='13' aria-hidden='true' style='display:block;'>"
        "<path d='M126 53.9424L66.4091 115.131H14.0898L76.0954 53.9424H126Z' fill='#DD0000'/>"
        "<path d='M66.228 0H115.534L51.9111 59.1757H0L66.228 0Z' fill='#000'/></svg>")   # 오늘의 Newfact 줄 배지와 같은 마크

CSS = """<style>
#nf-post-col .report-icon.nfp-icon { background:#fff; box-shadow: inset 0 0 0 1px #CBD5E1; }
#nf-post-col .nfp-list { padding: 0 16px; }
#nf-post-col .nfp-row { display:block; padding: 19px 0; color: inherit; text-decoration: none; box-shadow: inset 0 1px 0 #E2E8F0; }
#nf-post-col .nfp-row:first-child { box-shadow: none; }
#nf-post-col .nfp-t { margin:0; font-size:17px; line-height:26px; font-weight:700; color:#111; word-break: keep-all;
  display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }
#nf-post-col .nfp-s { margin:6px 0 0; font-size:15px; line-height:23px; font-weight:400; color:#4B5563;
  display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }
#nf-post-col .nfp-s.ours { color:#111; font-weight:500; }
#nf-post-col .nfp-m { display:flex; align-items:center; gap:6px; margin:8px 0 0; font-family: var(--num); font-size:13px; line-height:19px; color:#7A7A7A; }
#nf-post-col .nfp-cont { display:inline-flex; align-items:center; height:19px; padding:0 6px; border-radius:4px; background:#F1F5F9; color:#475569; font-size:12px; font-weight:500; }
</style>"""


def card():
    rows = []
    for t, s, ours, at, cont, href in ROWS:
        rows.append(f'<a class="nfp-row" href="{html.escape(href)}"><p class="nfp-t">{html.escape(t)}</p>'
                    f'<p class="nfp-s{" ours" if ours else ""}">{html.escape(s)}</p>'
                    f'<p class="nfp-m"><span>{at}</span>{"<span class=nfp-cont>이어 쓴 기사</span>" if cont else ""}</p></a>')
    return (CSS + '\n        <!-- (목업) Newfact 주요 기사 — 페이지가 있는 뉴스만 -->\n'
            '        <div class="report-col" id="nf-post-col">\n'
            f'        <h3 class="report-title"><span class="report-icon nfp-icon" aria-hidden="true">{MARK}</span>'
            f'<span><span class="brand-word">Newfact</span> 주요 기사</span><span class="report-card-date">{DAY}</span></h3>\n'
            f'        <div class="report-card nfp-list" style="gap:0;padding-top:0;padding-bottom:0;">{"".join(rows)}</div>\n'
            '        </div>\n')


def main():
    page = open(BASE, encoding="utf-8").read()
    key = '<div class="report-col" id="issue-col"'   # 한국 증시 카드 다음 · Hot Issue 앞
    i = page.index(key)
    page = page[:i] + card() + page[i:]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(page)
    print(OUT)


if __name__ == "__main__":
    main()
