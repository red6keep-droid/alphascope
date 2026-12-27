"""홈 `모의투자 순위` 카드 목업 — 실제 블로그 홈(한국 · 미국)을 받아 주요 인물 발언 카드 바로 아래에 카드 하나만 끼운다.

    python experiments/my-stocks/mock_home_rank.py      # output/mock_home_rank_kr.html · mock_home_rank_us.html

- 카드 = 다른 홈 카드와 같은 제목 줄(네모 아이콘 · 이름 · 오른쪽 기간) + 상위 5명(등수 · 얼굴 · 이름 · 투자법 · 수익률) + 그 홈 시장 지수 한 줄 + 전체 순위 보기.
- 줄을 누르면 그 투자자, 단추를 누르면 순위 페이지(/p/invest.html). 이름 · 얼굴 · 투자법 = 순위 페이지와 같은 값(publish_invest_page.kit), 성적 = 공개 브랜치 quick-bots 의 bots.json(지금 값).
- AI 0 · 블로그 쓰기 0, 로컬 HTML 만.
"""
import html
import json
import os
import re
import subprocess

import publish_invest_page as IP

dk = IP.dk
OUT = IP.OUT
HOMES = {"kr": ("https://www.newfact.app/p/korea.html", "KOSPI", "코스피", "한국"), "us": ("https://www.newfact.app/", "US", "S&P 500", "미국")}
BOTS = "https://raw.githubusercontent.com/red6keep-droid/alphascope/quick-bots/bots.json"
SITE = "https://www.newfact.app/p/invest.html"
SHOWN, KEY = 5, "1m"   # 순위 페이지를 열면 처음 보이는 기간과 같게
COLOR = "#BE185D"      # 제목 앞 네모 — 다른 홈 카드에 없는 색

CSS = f"""<style>
#invest-col {{ grid-column: 1 / -1; }}
#invest-card {{ padding: 0 16px 14px; }}
.iv-row {{ display: flex; align-items: center; gap: 10px; padding: 10px 0; border-top: 1px solid #EEF2F7; color: #111; text-decoration: none; }}
.iv-row:first-child {{ border-top: 0; }}
.iv-no {{ flex: none; width: 20px; font-size: 17px; line-height: 24px; font-weight: 800; text-align: center; }}
.iv-row:first-child .iv-no {{ font-size: 22px; color: {dk.UP}; }}
.iv-face {{ flex: none; display: block; width: 36px; height: 36px; border-radius: 50%; }}
.iv-who {{ flex: 1 1 auto; min-width: 0; }}
.iv-name {{ display: flex; align-items: center; gap: 4px; font-size: 16px; line-height: 24px; font-weight: 700; white-space: nowrap; }}
.iv-way {{ display: block; font-size: 14px; line-height: 20px; color: {dk.NOTE}; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.iv-pct {{ flex: none; font-size: 16px; line-height: 24px; font-weight: 700; white-space: nowrap; }}
.iv-mk {{ display: flex; justify-content: space-between; margin: 0 0 12px; padding: 8px 12px; border-radius: 8px; background: #F8FAFC; font-size: 15px; line-height: 22px; color: {dk.NOTE}; }}
.iv-all {{ {dk.BTN_GO}display: flex; align-items: center; justify-content: center; width: 100%; height: 44px; font-size: 16px; line-height: 24px; text-decoration: none; }}
@media (min-width: 901px) {{   /* PC = 두 칸 카드들 아래 한 줄 전체 — 옆 카드가 길게 늘어나지 않게. 이름 · 투자법은 한 줄로 */
  body.has-bar #invest-col {{ grid-column: 1 / -1; grid-row: 7; }}
  body.has-bar .iv-who {{ display: flex; align-items: center; gap: 12px; }}
}}
</style>"""


def get(url):
    return subprocess.run(["curl", "-sL", "-m", "30", url], capture_output=True, check=True).stdout.decode("utf-8")


def pct(v):
    r = round(v * 1000)
    c, s = (dk.UP, "▲") if r > 0 else (dk.DOWN, "▼") if r < 0 else ("#111", "")
    return f'<span style="color:{c};">{s}{abs(v * 100):.1f}%</span>'


def card(d, k, bench, name):
    md = lambda x: x[5:7] + "." + x[8:10]  # noqa: E731
    top = sorted((r for r in d["rows"] if r["n"]), key=lambda r: -r[KEY]["ret"])[:SHOWN]
    rows = "".join(
        f'<a class="iv-row" href="{SITE}?n={r["id"]}"><span class="iv-no">{i}</span><img class="iv-face" alt="" src="{k["face"]}{w["a"]}.webp" width="36" height="36"/>'
        f'<span class="iv-who"><span class="iv-name">{html.escape(w["n"])}{k["crown"]}</span><span class="iv-way">{html.escape(w["m"])}</span></span>'
        f'<span class="iv-pct">{pct(r[KEY]["ret"])}</span></a>'
        for i, r in enumerate(top, 1) for w in [k["who"][r["id"]]])
    return (f'<div class="report-col" id="invest-col"><h3 class="report-title"><span class="report-icon" style="background:{COLOR};" aria-hidden="true">'
            f'<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{dk.ICON_GLYPHS["won"]}</svg></span>'
            f'모의투자 순위<span class="report-card-date">{md(top[0][KEY]["from"])} ~ {md(d["last"])}</span></h3>'
            f'<div class="report-card" id="invest-card"><div>{rows}</div>'
            f'<div><div class="iv-mk"><span>시장 · {html.escape(name)}</span>{pct(d["bench"][KEY][bench])}</div><a class="iv-all" href="{SITE}">전체 순위 보기</a></div></div></div>\n')


def main():
    d, k = json.loads(get(BOTS)), IP.kit(False)
    for mkt, (url, bench, name, ko) in HOMES.items():
        page = get(url).replace("<head>", f'<head><base href="{url}">', 1)   # 상대 주소 = 블로그
        at = [m.start() for m in re.finditer(r"<div class='report-col'[^>]*id='notable-col'", page)]   # 주요 인물 발언 다음 · 주목할 종목 앞
        assert len(at) == 1 and "<base " in page, f"끼울 자리 {len(at)}곳"
        page = page[:at[0]] + CSS + card(d, k, bench, name) + page[at[0]:]
        page = re.sub(r"<title>.*?</title>", f"<title>홈 모의투자 순위 카드 — {ko} 홈</title>", page, count=1, flags=re.S)
        out = os.path.join(OUT, f"mock_home_rank_{mkt}.html")
        open(out, "w", encoding="utf-8").write(page)
        print(out)


if __name__ == "__main__":
    main()
