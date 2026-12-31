"""홈 `투자자 전망` 카드 목업 — 실제 한국 · 미국 홈을 받아, 테마 원본(alphaflow-home.html)의 카드(모양 · 자리 · 스크립트)를 그대로 모의투자 순위 아래에 끼운다.

    .venv/bin/python experiments/my-forecast/mock_home_forecast.py      # output/mock_home_forecast.html(한국) · mock_home_forecast_us.html(미국)

- 카드를 고칠 때는 테마 원본만 고치고 다시 그린다. 테마를 블로그에 붙인 뒤에는 실제 홈에 카드가 있으니 그 홈을 그대로 쓴다.
- 전망 = 전망 페이지가 읽는 new.json(지금 값) — 그 주소는 블로그에서만 읽혀 목업에는 받은 값을 넣는다. AI 0 · 블로그 쓰기 0.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "my-stocks"))
import mock_home_rank as HR  # noqa: E402

DATA = "https://board.newfact.app/v1/fc/new.json"
OUTS = {"kr": "mock_home_forecast.html", "us": "mock_home_forecast_us.html"}
JS = """<script>(function () {
  var HOME_MKT = '%s', DATA = %s, fetch = function () { return Promise.resolve({ ok: true, json: function () { return Promise.resolve(DATA); } }); };
%s
  fcastCard();
})();</script>"""


def theme_piece(pattern):
    """테마 원본에서 한 조각을 글자 그대로."""
    src = open(os.path.join(ROOT, "alphaflow-home.html"), encoding="utf-8").read()
    got = re.findall(pattern, src, re.S | re.M)
    assert len(got) == 1, f"테마 조각 {len(got)}개: {pattern[:50]}"
    return got[0]


def main():
    css = "<style>" + theme_piece(r"^#fcast-col \{ grid-column.*?^\.fcast-dir [^\n]*\n") + theme_piece(r"^#invest-card \{.*?^\.iv-pct \.as-tri [^\n]*\n") + ".home-cards .cell-price small .as-tri { margin-right: 2px; }</style>"
    card = theme_piece(r'^        <div class="report-col" id="fcast-col".*?\n        </div>\n')
    js = "\n".join([theme_piece(r"^  function ibEsc\([^\n]*\n"), theme_piece(r"^  function ibRoll\(.*?^  \}$"), theme_piece(r"^  function fcastCard\(.*?^  \}$")])
    data = json.dumps(json.loads(HR.get(DATA)), ensure_ascii=False).replace("</", "<\\/")
    tri = theme_piece(r"\(v \? '<span class=\"as-tri\">[^\n]*?toFixed\(1\)")
    for mkt, (url, ko) in HR.HOMES.items():
        page = HR.get(url).replace("<head>", f'<head><base href="{url}">', 1)   # 상대 주소 = 블로그
        if "id='fcast-col'" not in page:
            at = [m.start() for m in re.finditer(r"<div class='report-col'[^>]*id='notable-col'", page)]   # 모의투자 순위 다음 · 주목할 종목 앞
            assert len(at) == 1 and "id='invest-col'" in page[:at[0]], f"끼울 자리 {len(at)}곳"
            page = page[:at[0]] + css + card + JS % (mkt, data, js) + page[at[0]:]
            page = page.replace("(v > 0 ? '▲' : v < 0 ? '▼' : '') + Math.abs(v / 10).toFixed(1)", tri)
        else:       # 실제 홈에 이미 카드가 있으면 그 자리에서 카드 스크립트만 테마 원본 것으로 바꾼다
            fc = theme_piece(r"^  function fcastCard\(.*?^  \}$")
            page, n = re.subn(r"^ *function fcastCard\(\) \{.*?^ *fcastCard\(\);$", lambda _: "(function () { var DATA = " + data + ", fetch = function () { return Promise.resolve({ ok: true, json: function () { return Promise.resolve(DATA); } }); };\n" + fc + "\nfcastCard(); })();", page, flags=re.S | re.M)
            assert n == 1, f"실제 홈의 카드 스크립트 {n}곳"
        page = re.sub(r"<title>.*?</title>", f"<title>홈 투자자 전망 카드 — {ko} 홈</title>", page, count=1, flags=re.S)
        out = os.path.join(HERE, "output", OUTS[mkt])
        open(out, "w", encoding="utf-8").write(page)
        print(out)


if __name__ == "__main__":
    main()
