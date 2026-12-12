"""한국 홈 `Newfact 주요 기사` 카드 목업 — 페이지가 있는 뉴스(Newfact 기사 = 블로그 글)만, Hot Issue · Column 같은 배너 카드.

한 장 = 기사 하나: 왼쪽 제목 · 오른쪽 기사 자료 사진을 정사각형으로 자른 그림(object-fit: cover). 4초마다 왼쪽으로 넘김 · 점.
A안 확정(제목 20 두 줄 · 오른쪽 정사각형 사진) — 사진 한 변 62 · 68 두 시안(같은 파일 안, 카드 위 이름표).
바탕 = 실제 블로그 한국 홈(www.newfact.app/p/korea.html)을 받아 <base> 를 붙이고 카드 하나만 끼운다 — 자리 = 한국 증시 카드 바로 아래. 그 밖은 손대지 않는다.
확정 = A안 · 사진 68 · 제목 두 줄까지(넘으면 …) · 사진 ↔ 제목 22 (사용자 12-12).
값 = 12월 11일 실제 발행 기사 셋(사진 = 그 글의 자료 사진 주소). AI 0 · 블로그 쓰기 0, 로컬 HTML 만.

    python experiments/news-posts/mock_home_nf_articles.py
"""
import html
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = "https://www.newfact.app/p/korea.html"   # 바탕 = 실제 블로그 한국 홈(받을 때마다 지금 화면)
OUT = os.path.join(HERE, "output", "mock_home_nf_articles.html")

# 라벨 = 영어 `Newfact` · 네이비 #1E3A8A(홈 맨 위 일정 띠와 같은 색) — 사용자 12-12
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


CSS = """<style>
.nfv .ib-slide { padding-right: 0; height: 68px; display: flex; align-items: center; gap: 22px; }   /* 사진 ↔ 제목 22 */
.nfv .nfv-txt { flex: 1; min-width: 0; }
.nfv .ib-q { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; word-break: keep-all !important; overflow-wrap: anywhere; }   /* 제목 두 줄까지, 넘으면 … · 낱말 단위 줄바꿈(테마 다른 규칙이 normal 로 덮음) */
.nfv .nfv-pic { flex: none; object-fit: cover; border-radius: 8px; background: #F1F5F9; display: block; }
/* A안 확정 = 제목 20 · 28 두 줄(쉼표 앞 굵게) · 사진 정사각형 68(사용자 12-12) · 글 칸 높이 = 사진 한 변(글은 세로 가운데) */
.nfv .nfv-pic { width: 68px; height: 68px; }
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
            f'<div class="ib-head"><span class="ib-box" style="background:#1E3A8A;">Newfact</span><span class="ib-dots" aria-hidden="true">{dots}</span>'
            f'<span class="report-card-date">{DATE}</span></div>'
            f'<div class="ib-view"><div class="ib-track">{"".join(slide(r) for r in ROWS)}</div></div></div></div>\n')




# 아래 `오늘의 Newfact` 구획 이름 시안(사용자 12-12: 사실만 빠르게 팝업으로 확인하는 자리 — 이름 후보) — 화면 아래 단추로 바꿔 봄(목업 전용)
NAMES = [("now", "지금", "오늘의 @"), ("a", "A안 (추천)", "@ 한눈에"), ("b", "B안", "@ 한 줄 사실"), ("c", "C안", "@ 브리핑"), ("d", "D안", "@ 짧은 소식")]   # @ = Newfact(로고 글꼴)
NAME_BAR = ('<div style="position:fixed;left:50%;bottom:84px;transform:translateX(-50%);z-index:999;display:flex;gap:4px;padding:6px;background:#111;border-radius:12px;box-shadow:0 4px 16px rgba(0,0,0,.25);white-space:nowrap;">'
            + "".join(f'<button data-nm="{k}" data-nm-t="{html.escape(t)}" style="font:700 13px/18px sans-serif;padding:9px 9px;border:0;border-radius:8px;background:transparent;color:#fff;">{lab}</button>' for k, lab, t in NAMES)
            + '</div><script>(function(){var set=function(b,go){var nt=document.getElementById("news-title");if(!nt)return;var t=b.getAttribute("data-nm-t").split("@");'
            'var sp=document.createElement("span");sp.appendChild(document.createTextNode(t[0]));var w=document.createElement("span");w.className="brand-word";w.textContent="Newfact";sp.appendChild(w);sp.appendChild(document.createTextNode(t[1]));'
            '[].slice.call(nt.childNodes).forEach(function(c){if(!(c.classList&&c.classList.contains("report-icon")))nt.removeChild(c);});nt.appendChild(sp);'
            'document.querySelectorAll("[data-nm]").forEach(function(x){var on=x===b;x.style.background=on?"#fff":"transparent";x.style.color=on?"#111":"#fff";});'
            'if(go)nt.scrollIntoView({block:"center"});};'
            'document.addEventListener("click",function(e){var b=e.target.closest("[data-nm]");if(b)set(b,true);});'
            'var m=/nm=(\\w+)/.exec(location.search);setTimeout(function(){set(document.querySelector("[data-nm=\\""+(m?m[1]:"now")+"\\"]"),!!m);},800);})();</script>')


def main():
    import subprocess
    page = subprocess.run(["curl", "-s", "-m", "30", LIVE], capture_output=True, check=True).stdout.decode("utf-8")   # 이 맥 파이썬은 인증서 묶음이 없어 curl
    page = page.replace("<head>", '<head><base href="https://www.newfact.app/p/korea.html">', 1)   # 상대 주소 = 블로그
    key = "<div class='report-col' hidden='hidden' id='issue-col'>"   # 한국 증시 카드 다음 · Hot Issue 앞
    i = page.index(key)
    page = page[:i] + CSS + "\n<!-- (목업) Newfact 주요 기사 A안 -->\n" + card() + page[i:]
    page = page.replace("</body>", ROLL + NAME_BAR + "</body>", 1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(page)
    print(OUT)


if __name__ == "__main__":
    main()
