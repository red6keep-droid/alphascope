"""홈 `투자자 전망` 카드 목업 — 실제 한국 홈을 받아 모의투자 순위 카드 바로 아래에 끼운다.

    .venv/bin/python experiments/my-forecast/mock_home_forecast.py      # output/mock_home_forecast.html

- 카드 = 왼쪽 전망 제목 · 투자자 · 기간, 오른쪽 반원 그래프 안에 `▲5%`, 아래 `상승예상`(12-31 사용자 확정). 반원 = 상승이면 오른쪽 반, 하락이면 왼쪽 반이 진함.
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
TRI_OLD = """(v > 0 ? '▲' : v < 0 ? '▼' : '') + Math.abs(v / 10).toFixed(1)"""   # 블로그의 모의투자 순위 줄 — 삼각형을 숫자와 같은 글자 크기로 찍던 것
TRI_NEW = """(v ? '<span class="as-tri">' + (v > 0 ? '▲' : '▼') + '</span>' : '') + Math.abs(v / 10).toFixed(1)"""
ALL = f'<a class="news-all" href="{PAGE}">전체 보기{HR.CHEV}</a>'

CSS = f"""<style>
.iv-name {{ font-size: 15px; }} .iv-pct {{ font-family: var(--num); font-size: 17px; }} .iv-pct .as-tri {{ font-size: 12px; }} .iv-pct .as-tri, .home-cards .cell-price small .as-tri {{ margin-right: 2px; }}   /* 테마 원본의 고침 — 블로그에 테마를 붙이기 전까지 목업에 미리 */
#hf-wrap {{ grid-column: 1 / -1; min-width: 0; }}
@media (min-width: 901px) {{ body.has-bar #hf-wrap {{ grid-row: 8; }} }}   /* PC = 모의투자 순위(7줄) 아래 */
.hf-tag {{ margin: 12px 16px 8px; font-size: 14px; line-height: 20px; color: #6D28D9; }}
.hf .ib-q {{ font-size: 18px; line-height: 26px; font-weight: 700; word-break: keep-all !important; }}
.hf .ib-slide {{ height: auto; min-height: 78px; padding-right: 116px; }}
.hf-meta {{ display: block; margin-top: 6px; font-size: 14px; line-height: 20px; color: {dk.NOTE}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.hf-art {{ position: absolute; right: 0; top: 5px; width: 100px; height: 78px; }}
.hf-art.up {{ color: {dk.UP}; }} .hf-art.dn {{ color: {dk.DOWN}; }}
.hf-art svg.arc {{ position: absolute; left: 0; top: 0; width: 100px; height: 52px; }}
.hf-val {{ position: absolute; left: 53px; top: 18px; transform: translateX(-50%); display: flex; align-items: baseline; font-size: 23px; line-height: 28px; font-weight: 800; white-space: nowrap; }}
.hf-val.is-two {{ font-size: 21px; }}   /* 두 자리(10% 이상) */
.hf-val svg {{ display: block; width: 11px; height: 10px; margin-right: 3px; position: relative; top: -3px; }}   /* 삼각형 높이 = 한 자리 10 · 두 자리 9. 위로 3 = 한 자리 숫자와 위아래 가운데, 두 자리는 그보다 2 아래 */
.hf-val.is-two svg {{ width: 10px; height: 9px; top: -1px; }}
.hf-val i {{ font-style: normal; font-size: 14px; }}
.hf-dir {{ position: absolute; left: 53px; top: 46px; transform: translateX(-50%); font-size: 11px; line-height: 17px; font-weight: 400; white-space: nowrap; }}
</style>"""


def theme_js(*names):
    """테마 원본의 함수를 글자 그대로 — `  function 이름(` 부터 같은 들여쓰기의 `  }` 까지."""
    src = open(os.path.join(ROOT, "alphaflow-home.html"), encoding="utf-8").read()
    return "\n".join(re.search(rf"^  function {n}\(.*?^  \}}$", src, re.S | re.M).group(0) for n in names)


def art(f):
    """반원(반지름 44 · 두께 6, 오른쪽 끝 = 카드 안쪽 끝) + 안쪽 ▲ 숫자 % + 아래 방향."""
    half = "M53 6a44 44 0 0 1 44 44" if f["up"] else "M9 50a44 44 0 0 1 44-44"
    tri = "M6.5 1 12 11H1z" if f["up"] else "M1 1h11L6.5 11z"   # 같은 색 선 2(둥근 이음)를 둘러 모서리 1 둥글게, 바깥 크기는 그대로
    return (f'<svg class="arc" viewBox="0 3 100 52" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="6" stroke-linecap="round"><path d="M9 50a44 44 0 0 1 88 0" stroke-opacity=".2"/><path d="{half}"/></g></svg>'
            f'<span class="hf-val{" is-two" if f["pct"] >= 10 else ""}"><svg viewBox="0 0 13 12" aria-hidden="true"><path d="{tri}" fill="currentColor" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>{f["pct"]}<i>%</i></span><span class="hf-dir">{"상승" if f["up"] else "하락"}예상</span>')


def load(k):
    by = {w["n"]: w for w in k["who"].values()}
    pick = lambda f, up, href: {**f, "up": up, "mon": MON[f["days"]], "how": by.get(f["nick"], {}).get("m", ""), "href": href}  # noqa: E731
    items = [pick(f, f["way"] == "up", f'{PAGE}?id={f["id"]}') for f in json.loads(HR.get(DATA))["items"]
             if f.get("char") and f["mkt"] == "kr" and f.get("title")][:SHOWN]
    down = [pick({**s, "nick": s["name"]}, False, PAGE) for s in json.load(open(os.path.join(HERE, "char_samples.json"), encoding="utf-8")) if not s["up"]]
    return items, down[:1]


def fc_slide(f):
    return (f'<a class="ib-slide" href="{esc(f["href"])}"><p class="ib-q">{esc(f["title"])}</p><span class="hf-meta">{esc(f["nick"])} · {f["mon"]}개월 안에</span>'
            f'<span class="hf-art {"up" if f["up"] else "dn"}">{art(f)}</span></a>')


def roll(slides):
    return (f'<div class="report-col hf"><div class="ib" role="region" aria-roledescription="carousel" aria-label="투자자 전망"><div class="ib-head">'
            f'<span class="ib-box" style="background:{COLOR};">투자자 전망</span><span class="ib-dots" aria-hidden="true"></span>{ALL}</div>'
            f'<div class="ib-view"><div class="ib-track" data-hf-roll>{"".join(slides)}</div></div></div></div>')


def forecast_home_card(items, down):
    tag = lambda t: f'<div class="hf-tag">{t}</div>'  # noqa: E731
    ten = [{**items[-1], "pct": 10}]   # 두 자리 폭 견본 — 실제 전망의 폭이 아니다
    return ('<div id="hf-wrap">' + roll([fc_slide(f) for f in items]) + tag("10% 상승일 때 (견본)") + roll([fc_slide(f) for f in ten])
            + tag("하락 전망일 때 (견본)") + roll([fc_slide(f) for f in down]) + "</div>")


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
    page = page[:at[0]] + CSS + forecast_home_card(items, down) + JS % theme_js("ibRoll") + page[at[0]:]
    page = page.replace(TRI_OLD, TRI_NEW)   # 테마를 붙인 뒤에는 바꿀 것이 없다
    page = re.sub(r"<title>.*?</title>", "<title>홈 투자자 전망 카드</title>", page, count=1, flags=re.S)
    out = os.path.join(HERE, "output", "mock_home_forecast.html")
    open(out, "w", encoding="utf-8").write(page)
    print(out, [f["nick"] for f in items], [f["nick"] for f in down])


if __name__ == "__main__":
    main()
