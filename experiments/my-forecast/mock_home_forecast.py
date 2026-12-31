"""홈 `투자자 전망` 카드 시안 넷 — 실제 한국 홈을 받아 모의투자 순위 카드 바로 아래에 끼운다.

    .venv/bin/python experiments/my-forecast/mock_home_forecast.py      # output/mock_home_forecast.html

- 1 = 내용 · 오른쪽 투자자 얼굴(Newfact 주요 기사 카드 꼴) / 2 = 내용 · 오른쪽 반원 계기판(Hot Issue 카드 꼴) / 3 = 왼쪽 한 사람의 얼굴과 프로필 · 오른쪽 내용 / 4 = 왼쪽 얼굴 · 오른쪽 내용(모의투자 순위 카드 꼴, 세 줄).
- 전망 = 전망 페이지가 읽는 new.json 의 가상 투자자 전망 가운데 한국 종목(지금 값). 2 의 하락 모양만 견본(char_samples.json)이고 화면에 견본이라고 적는다.
- 넘기기 · 계기판 = 테마 원본(alphaflow-home.html)의 ibRoll · ibGauge 를 그대로 가져다 씀. AI 0 · 블로그 쓰기 0.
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
NEEDLE = {1: .3, 2: .55, 3: .8}   # 자신감 세 단계 → 바늘이 기우는 정도
ALL = f'<a class="news-all" href="{PAGE}">전체 보기{HR.CHEV}</a>'

CSS = f"""<style>
#hf-wrap {{ grid-column: 1 / -1; min-width: 0; }}
@media (min-width: 901px) {{ body.has-bar #hf-wrap {{ grid-row: 8; }} }}   /* PC = 모의투자 순위(7줄) 아래 */
.hf-tag {{ margin: 24px 16px 8px; font-size: 14px; line-height: 20px; font-weight: 700; color: #6D28D9; }}
.hf-up {{ color: {dk.UP}; font-weight: 700; }} .hf-dn {{ color: {dk.DOWN}; font-weight: 700; }}
.hf .ib-q {{ font-size: 18px; line-height: 26px; font-weight: 700; word-break: keep-all !important; }}
.hf .ib-slide {{ height: auto; min-height: 78px; }}
.hf-meta {{ display: block; margin-top: 6px; font-size: 14px; line-height: 20px; color: {dk.NOTE}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.hf-1 .ib-slide {{ padding-right: 90px; }}
.hf-1 .hf-pic {{ position: absolute; right: 0; top: 5px; width: 68px; height: 68px; border-radius: 8px; }}
.hf-2 .ib-art {{ top: 11px; }}
.hf-3 .ib-slide {{ display: flex; align-items: center; gap: 16px; padding-right: 0; }}
.hf-3 .hf-prof {{ flex: none; width: 96px; text-align: center; }}
.hf-3 .hf-prof img {{ display: block; width: 64px; height: 64px; margin: 0 auto 6px; border-radius: 50%; }}
.hf-3 .hf-prof b {{ display: block; font-size: 14px; line-height: 20px; color: #111; }}
.hf-3 .hf-prof span {{ display: block; font-size: 12px; line-height: 17px; color: {dk.NOTE}; word-break: keep-all; }}
.hf-3 .hf-txt {{ flex: 1 1 0; min-width: 0; }}
.hf-card {{ padding: 0 16px 14px; }}
.hf-row {{ display: flex; align-items: flex-start; gap: 12px; padding: 12px 0; border-top: 1px solid #EEF2F7; color: #111; text-decoration: none; }}
.hf-row:first-child {{ border-top: 0; }}
.hf-row img {{ flex: none; width: 44px; height: 44px; border-radius: 50%; }}
.hf-row .hf-txt {{ flex: 1 1 0; min-width: 0; }}
.hf-top {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 14px; line-height: 20px; white-space: nowrap; }}
.hf-top .n {{ display: flex; align-items: center; gap: 4px; min-width: 0; color: {dk.NOTE}; }}
.hf-t {{ display: block; margin-top: 2px; font-size: 16px; line-height: 24px; font-weight: 700; word-break: keep-all; }}
</style>"""


def theme_js(*names):
    """테마 원본의 함수를 글자 그대로 — `  function 이름(` 부터 같은 들여쓰기의 `  }` 까지."""
    src = open(os.path.join(ROOT, "alphaflow-home.html"), encoding="utf-8").read()
    return "\n".join(re.search(rf"^  function {n}\(.*?^  \}}$", src, re.S | re.M).group(0) for n in names)


def way(f, long=True):
    c, t, w = ("hf-up", "▲", "상승") if f["up"] else ("hf-dn", "▼", "하락")
    return f'<span class="{c}">{t} {f["pct"]}%</span> 이상 {w}' if long else f'<span class="{c}">{t} {f["pct"]}% 이상 {w}</span>'


def load(k):
    by = {w["n"]: w for w in k["who"].values()}
    pick = lambda f, up, href: {**f, "up": up, "mon": MON[f["days"]], "how": by.get(f["nick"], {}).get("m", ""), "href": href}  # noqa: E731
    items = [pick(f, f["way"] == "up", f'{PAGE}?id={f["id"]}') for f in json.loads(HR.get(DATA))["items"]
             if f.get("char") and f["mkt"] == "kr" and f.get("title")][:SHOWN]
    down = [pick({**s, "nick": s["name"]}, False, PAGE) for s in json.load(open(os.path.join(HERE, "char_samples.json"), encoding="utf-8")) if not s["up"]]
    return items, down[:1]


def fc_slide(f, body, art="", cls=""):
    return f'<a class="ib-slide {cls}" href="{esc(f["href"])}">{body}{art}</a>'


def roll(no, slides):
    return (f'<div class="report-col hf hf-{no}"><div class="ib" role="region" aria-roledescription="carousel" aria-label="투자자 전망"><div class="ib-head">'
            f'<span class="ib-box" style="background:{COLOR};">투자자 전망</span><span class="ib-dots" aria-hidden="true"></span>{ALL}</div>'
            f'<div class="ib-view"><div class="ib-track" data-hf-roll>{"".join(slides)}</div></div></div></div>')


def home_alts(items, down, k):
    pic = lambda f, c="": f'<img{c} alt="" src="{k["face"]}{f["ava"]}.webp"/>'  # noqa: E731
    q = lambda f: f'<p class="ib-q">{esc(f["title"])}</p>'  # noqa: E731
    meta = lambda f: f'<span class="hf-meta">{f["mon"]}개월 안에 {way(f)}</span>'  # noqa: E731
    s1 = [fc_slide(f, q(f) + meta(f), pic(f, ' class="hf-pic"')) for f in items]
    gauge = lambda f: fc_slide(f, q(f) + meta(f), f'<i data-hf-gauge="{NEEDLE[f["conf"]] * (1 if f["up"] else -1)}"></i>', "positive" if f["up"] else "negative")  # noqa: E731
    s3 = [fc_slide(f, f'<span class="hf-prof">{pic(f)}<b>{esc(f["nick"])}</b><span>{esc(f["how"])}</span></span><span class="hf-txt">{q(f)}{meta(f)}</span>') for f in items]
    rows = "".join(f'<a class="hf-row" href="{esc(f["href"])}">{pic(f)}<span class="hf-txt"><span class="hf-top"><span class="n">{esc(f["nick"])}{k["crown"]}</span>'
                   f'<span>{way(f, False)}</span></span><span class="hf-t">{esc(f["title"])}</span></span></a>' for f in items)
    head = (f'<h3 class="report-title"><span class="report-icon" style="background:{COLOR};" aria-hidden="true"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 3h11v7.5H8L5 13.5v-3H2.5z"/></svg></span>투자자 전망{ALL}</h3>')
    tag = lambda t: f'<div class="hf-tag">{t}</div>'  # noqa: E731
    return ('<div id="hf-wrap">' + tag("시안 1 · 왼쪽 내용 + 오른쪽 투자자 얼굴") + roll(1, s1)
            + tag("시안 2 · 왼쪽 내용 + 오른쪽 반원 그래프") + roll(2, [gauge(f) for f in items])
            + (tag("시안 2 · 하락 전망일 때 (견본)") + roll(2, [gauge(f) for f in down]) if down else "")
            + tag("시안 3 · 왼쪽 한 사람 프로필 + 오른쪽 내용") + roll(3, s3)
            + tag("시안 4 · 왼쪽 얼굴 + 오른쪽 내용, 여러 사람") + f'<div class="report-col">{head}<div class="report-card hf-card"><div>{rows}</div></div></div></div>')


JS = """<script>(function () {
%s
  [].forEach.call(document.querySelectorAll('[data-hf-gauge]'), function (i) {
    var v = +i.getAttribute('data-hf-gauge'), d = document.createElement('div');
    d.innerHTML = ibGauge(v); i.parentNode.replaceChild(d.firstChild, i);
  });
  [].forEach.call(document.querySelectorAll('[data-hf-roll]'), function (t) { ibRoll(t, [].map.call(t.children, function (c) { return c.outerHTML; })); });
})();</script>"""


def main():
    k = HR.IP.kit(False)
    items, down = load(k)
    assert items, "한국 종목 가상 투자자 전망이 없음"
    js = theme_js("ibGauge", "ibRoll")
    js, n = re.subn(r"function ibGauge\(q\) \{\n.*?net = [^\n]*\n", "function ibGauge(net) {\n", js, count=1, flags=re.S)   # 바늘 값만 바로 받게
    assert n == 1, "ibGauge 꼴이 바뀜"
    page = HR.get(HOME).replace("<head>", f'<head><base href="{HOME}">', 1)
    at = [m.start() for m in re.finditer(r"<div class='report-col'[^>]*id='notable-col'", page)]   # 모의투자 순위 다음 · 주목할 종목 앞
    assert len(at) == 1 and "id='invest-col'" in page[:at[0]], f"끼울 자리 {len(at)}곳"
    page = page[:at[0]] + CSS + home_alts(items, down, k) + JS % js + page[at[0]:]
    page = re.sub(r"<title>.*?</title>", "<title>홈 투자자 전망 카드 — 시안 넷</title>", page, count=1, flags=re.S)
    out = os.path.join(HERE, "output", "mock_home_forecast.html")
    open(out, "w", encoding="utf-8").write(page)
    print(out, [f["nick"] for f in items], [f["nick"] for f in down])


if __name__ == "__main__":
    main()
