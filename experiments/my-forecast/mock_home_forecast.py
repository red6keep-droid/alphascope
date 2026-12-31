"""홈 `투자자 전망` 카드 시안 — 실제 한국 홈을 받아 모의투자 순위 카드 바로 아래에 끼운다.

    .venv/bin/python experiments/my-forecast/mock_home_forecast.py      # output/mock_home_forecast.html

- 카드 = 왼쪽 전망 제목 · 투자자 · 기간, 오른쪽 `5% 이상 상승` 을 그린 그림(12-31 사용자 확정 틀). 오른쪽 그림만 다섯 가지(ARTS): 큰 숫자 · 색 상자 · 반원 안 숫자 · 꺾은선 · 막대 둘.
- 전망 = 전망 페이지가 읽는 new.json 의 가상 투자자 전망 가운데 한국 종목(지금 값). 하락 모양은 견본(char_samples.json)이고 화면에 견본이라고 적는다.
- 넘기기 = 테마 원본(alphaflow-home.html)의 ibRoll 을 그대로 가져다 씀. AI 0 · 블로그 쓰기 0.
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "my-stocks"))
import mock_home_rank as HR  # noqa: E402

dk, esc = HR.dk, html.escape
HOME = HR.HOMES["kr"][0]
DATA = "https://board.newfact.app/v1/fc/new.json"
PAGE = "https://www.newfact.app/p/scenario.html"
SHOWN = 3
MON = {20: 1, 40: 2, 60: 3}
COLOR = "#7C2D12"   # 제목 앞 네모 · 라벨 상자
ALL = f'<a class="news-all" href="{PAGE}">전체 보기{HR.CHEV}</a>'

CSS = f"""<style>
#hf-wrap {{ grid-column: 1 / -1; min-width: 0; }}
@media (min-width: 901px) {{ body.has-bar #hf-wrap {{ grid-row: 8; }} }}   /* PC = 모의투자 순위(7줄) 아래 */
.hf-tag {{ margin: 28px 16px 8px; font-size: 14px; line-height: 20px; font-weight: 700; color: #6D28D9; }}
.hf-tag.is-sub {{ margin-top: 12px; font-weight: 400; }}
.hf .ib-q {{ font-size: 18px; line-height: 26px; font-weight: 700; word-break: keep-all !important; }}
.hf .ib-slide {{ height: auto; min-height: 78px; padding-right: 116px; }}
.hf-meta {{ display: block; margin-top: 6px; font-size: 14px; line-height: 20px; color: {dk.NOTE}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.hf-art {{ position: absolute; right: 0; top: 0; width: 100px; height: 78px; display: flex; flex-direction: column; align-items: center; justify-content: center; }}
.hf-art.up {{ color: {dk.UP}; }} .hf-art.dn {{ color: {dk.DOWN}; }}
.hf-art b {{ font-size: 32px; line-height: 36px; font-weight: 800; white-space: nowrap; }}
.hf-art b i {{ font-style: normal; font-size: 16px; margin-right: 3px; vertical-align: 5px; }}
.hf-art small {{ margin-top: 2px; font-size: 14px; line-height: 20px; font-weight: 700; white-space: nowrap; }}
.hf-art svg {{ display: block; width: 100px; }}
.hf-box {{ width: 88px; height: 76px; border-radius: 12px; display: flex; flex-direction: column; align-items: center; justify-content: center; }}
.up .hf-box {{ background: #FDECEA; }} .dn .hf-box {{ background: #E8F0FE; }}
.hf-box b {{ font-size: 28px; line-height: 34px; }}
.hf-line b {{ font-size: 24px; line-height: 28px; }}
.hf-line small {{ margin: 0 0 0 4px; }}
.hf-line {{ display: flex; align-items: baseline; margin-top: 4px; }}
</style>"""


def theme_js(*names):
    """테마 원본의 함수를 글자 그대로 — `  function 이름(` 부터 같은 들여쓰기의 `  }` 까지."""
    src = open(os.path.join(ROOT, "alphaflow-home.html"), encoding="utf-8").read()
    return "\n".join(re.search(rf"^  function {n}\(.*?^  \}}$", src, re.S | re.M).group(0) for n in names)


def art_num(f, w):
    return f'<b><i>{"▲" if f["up"] else "▼"}</i>{f["pct"]}%</b><small>이상 {w}</small>'


def art_box(f, w):
    return f'<span class="hf-box"><b>{f["pct"]}%</b><small>이상 {w}</small></span>'


def art_arc(f, w):
    """반원 — 상승이면 오른쪽 반, 하락이면 왼쪽 반을 진하게, 숫자는 반원 안."""
    half = "M50 12a40 40 0 0 1 40 40" if f["up"] else "M10 52a40 40 0 0 1 40-40"
    return (f'<svg viewBox="0 0 100 78" height="78" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="8" stroke-linecap="round"><path d="M10 52a40 40 0 0 1 80 0" stroke-opacity=".2"/>'
            f'<path d="{half}"/></g><g fill="currentColor" text-anchor="middle"><text x="50" y="50" font-size="24" font-weight="800">{f["pct"]}%</text><text x="50" y="73" font-size="14" font-weight="700">이상 {w}</text></g></svg>')


def art_line(f, w):
    pts, y = ("8,32 34,18 54,25 88,8", 8) if f["up"] else ("8,8 34,22 54,15 88,32", 32)
    return (f'<svg viewBox="0 0 100 40" height="40" aria-hidden="true"><polyline points="{pts}" fill="none" stroke="currentColor" stroke-opacity=".3" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<circle cx="88" cy="{y}" r="4" fill="currentColor"/></svg><span class="hf-line"><b>{f["pct"]}%</b><small>이상 {w}</small></span>')


def art_bars(f, w):
    """막대 둘 — 회색 = 지금, 색 = 전망. 높이는 방향만 나타내고 비율은 아니다."""
    h1, h2 = (24, 40) if f["up"] else (40, 24)
    return (f'<svg viewBox="0 0 100 78" height="78" aria-hidden="true"><rect x="14" y="{60 - h1}" width="26" height="{h1}" rx="4" fill="#CBD5E1"/><rect x="56" y="{60 - h2}" width="34" height="{h2}" rx="4" fill="currentColor"/>'
            f'<g text-anchor="middle" font-size="12"><text x="27" y="75" fill="{dk.NOTE}">지금</text><text x="73" y="75" fill="currentColor" font-weight="700">이상 {w}</text>'
            f'<text x="73" y="{60 - h2 - 5}" font-size="18" font-weight="800" fill="currentColor">{f["pct"]}%</text></g></svg>')


ARTS = [("큰 숫자", art_num), ("색 상자", art_box), ("반원 안 숫자", art_arc), ("꺾은선 + 숫자", art_line), ("막대 둘 (지금 → 전망)", art_bars)]


def load(k):
    by = {w["n"]: w for w in k["who"].values()}
    pick = lambda f, up, href: {**f, "up": up, "mon": MON[f["days"]], "how": by.get(f["nick"], {}).get("m", ""), "href": href}  # noqa: E731
    items = [pick(f, f["way"] == "up", f'{PAGE}?id={f["id"]}') for f in json.loads(HR.get(DATA))["items"]
             if f.get("char") and f["mkt"] == "kr" and f.get("title")][:SHOWN]
    down = [pick({**s, "nick": s["name"]}, False, PAGE) for s in json.load(open(os.path.join(HERE, "char_samples.json"), encoding="utf-8")) if not s["up"]]
    return items, down[:1]


def fc_slide(f, art):
    return (f'<a class="ib-slide" href="{esc(f["href"])}"><p class="ib-q">{esc(f["title"])}</p><span class="hf-meta">{esc(f["nick"])} · {f["mon"]}개월 안에</span>'
            f'<span class="hf-art {"up" if f["up"] else "dn"}">{art(f, "상승" if f["up"] else "하락")}</span></a>')


def roll(slides):
    return (f'<div class="report-col hf"><div class="ib" role="region" aria-roledescription="carousel" aria-label="투자자 전망"><div class="ib-head">'
            f'<span class="ib-box" style="background:{COLOR};">투자자 전망</span><span class="ib-dots" aria-hidden="true"></span>{ALL}</div>'
            f'<div class="ib-view"><div class="ib-track" data-hf-roll>{"".join(slides)}</div></div></div></div>')


def home_alts(items, down):
    out = ""
    for i, (name, art) in enumerate(ARTS, 1):
        out += f'<div class="hf-tag">시안 {i} · {name}</div>' + roll([fc_slide(f, art) for f in items])
        out += '<div class="hf-tag is-sub">하락 전망일 때 (견본)</div>' + roll([fc_slide(f, art) for f in down])
    return f'<div id="hf-wrap">{out}</div>'


JS = """<script>(function () {
%s
  [].forEach.call(document.querySelectorAll('[data-hf-roll]'), function (t) { ibRoll(t, [].map.call(t.children, function (c) { return c.outerHTML; })); });
})();</script>"""


def main():
    k = HR.IP.kit(False)
    items, down = load(k)
    assert items, "한국 종목 가상 투자자 전망이 없음"
    page = HR.get(HOME).replace("<head>", f'<head><base href="{HOME}">', 1)
    at = [m.start() for m in re.finditer(r"<div class='report-col'[^>]*id='notable-col'", page)]   # 모의투자 순위 다음 · 주목할 종목 앞
    assert len(at) == 1 and "id='invest-col'" in page[:at[0]], f"끼울 자리 {len(at)}곳"
    page = page[:at[0]] + CSS + home_alts(items, down) + JS % theme_js("ibRoll") + page[at[0]:]
    page = re.sub(r"<title>.*?</title>", "<title>홈 투자자 전망 카드 — 오른쪽 표현 시안 다섯</title>", page, count=1, flags=re.S)
    out = os.path.join(HERE, "output", "mock_home_forecast.html")
    open(out, "w", encoding="utf-8").write(page)
    print(out, [f["nick"] for f in items], [f["nick"] for f in down])


if __name__ == "__main__":
    main()
