"""홈 `투자자 전망` 카드 목업 — 실제 한국 홈을 받아 모의투자 순위 카드 바로 아래에 끼운다.

    .venv/bin/python experiments/my-forecast/mock_home_forecast.py      # output/mock_home_forecast.html

- 카드 = 왼쪽 전망 제목 · 투자자 · 기간, 오른쪽 반원 그래프 안에 `▲5%`, 아래 `이상 상승`(12-31 사용자 확정). 반원 = 상승이면 오른쪽 반, 하락이면 왼쪽 반이 진함.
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
.hf-tag {{ margin: 12px 16px 8px; font-size: 14px; line-height: 20px; color: #6D28D9; }}
.hf .ib-q {{ font-size: 18px; line-height: 26px; font-weight: 700; word-break: keep-all !important; }}
.hf .ib-slide {{ height: auto; min-height: 78px; padding-right: 116px; }}
.hf-meta {{ display: block; margin-top: 6px; font-size: 14px; line-height: 20px; color: {dk.NOTE}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.hf-art {{ position: absolute; right: 0; top: 0; width: 100px; height: 78px; }}
.hf-art.up {{ color: {dk.UP}; }} .hf-art.dn {{ color: {dk.DOWN}; }}
.hf-art svg.arc {{ position: absolute; left: 0; top: 0; width: 100px; height: 52px; }}
.hf-val {{ position: absolute; left: 53px; top: 20px; transform: translateX(-50%); display: flex; align-items: baseline; font-size: 24px; line-height: 30px; font-weight: 800; white-space: nowrap; }}
.hf-val svg {{ display: block; width: 12px; height: 11px; margin-right: 3px; position: relative; top: -3px; }}   /* 삼각형 높이 = 숫자 높이(17)의 65%, 위로 3 = 숫자와 위아래 가운데 */
.hf-val i {{ font-style: normal; font-size: 16px; }}
.hf-dir {{ position: absolute; left: 53px; top: 51px; transform: translateX(-50%); font-size: 13px; line-height: 19px; font-weight: 400; white-space: nowrap; }}   /* 홈 카드 날짜(.report-card-date)와 같은 크기 */
.hf-b .hf-val {{ font-size: 20px; top: 21px; line-height: 28px; }}   /* 작은 시안 — 숫자 높이 14.5 */
.hf-b .hf-val svg {{ width: 10px; height: 9px; }}
.hf-b .hf-val i {{ font-size: 14px; }}
</style>"""


def theme_js(*names):
    """테마 원본의 함수를 글자 그대로 — `  function 이름(` 부터 같은 들여쓰기의 `  }` 까지."""
    src = open(os.path.join(ROOT, "alphaflow-home.html"), encoding="utf-8").read()
    return "\n".join(re.search(rf"^  function {n}\(.*?^  \}}$", src, re.S | re.M).group(0) for n in names)


def art(f):
    """반원(반지름 44 · 두께 6, 오른쪽 끝 = 카드 안쪽 끝) + 안쪽 ▲ 숫자 % + 아래 방향."""
    half = "M53 6a44 44 0 0 1 44 44" if f["up"] else "M9 50a44 44 0 0 1 44-44"
    tri = "M6.5 0 13 12H0z" if f["up"] else "M0 0h13L6.5 12z"
    return (f'<svg class="arc" viewBox="0 3 100 52" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="6" stroke-linecap="round"><path d="M9 50a44 44 0 0 1 88 0" stroke-opacity=".2"/><path d="{half}"/></g></svg>'
            f'<span class="hf-val"><svg viewBox="0 0 13 12" aria-hidden="true"><path d="{tri}" fill="currentColor"/></svg>{f["pct"]}<i>%</i></span><span class="hf-dir">이상 {"상승" if f["up"] else "하락"}</span>')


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
    out = ""
    for cls, name in (("hf-a", "시안 A · 숫자 24"), ("hf-b", "시안 B · 숫자 20 (전체를 작게)")):
        out += (f'<div class="{cls}">' + tag(f"<b>{name}</b>") + roll([fc_slide(f) for f in items]) + tag("10% 상승일 때 (견본)") + roll([fc_slide(f) for f in ten])
                + tag("하락 전망일 때 (견본)") + roll([fc_slide(f) for f in down]) + "</div>")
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
    page = page[:at[0]] + CSS + forecast_home_card(items, down) + JS % theme_js("ibRoll") + page[at[0]:]
    page = re.sub(r"<title>.*?</title>", "<title>홈 투자자 전망 카드</title>", page, count=1, flags=re.S)
    out = os.path.join(HERE, "output", "mock_home_forecast.html")
    open(out, "w", encoding="utf-8").write(page)
    print(out, [f["nick"] for f in items], [f["nick"] for f in down])


if __name__ == "__main__":
    main()
