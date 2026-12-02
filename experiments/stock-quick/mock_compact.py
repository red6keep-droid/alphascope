"""조각 줄이기 전 · 후 목업 — 같은 미국 종목 하나를 지금 그대로 · 줄인 뒤로 두 장 (2026-12-02).

    .venv/bin/python experiments/stock-quick/mock_compact.py [--sym BSX]

줄인 뒤 = 실제 실행과 같은 세 가지: 되풀이 style → class(style_compact.compact) · 규칙은 공용 qs.css(externalize) · 봉 자료는 종목 파일 cb 칸(candle_pack).
두 장 다 실제 페이지처럼 quick_page.js 가 조각(+ 공용 모양 · 종목 파일)을 받아 끼우고 봉차트 스크립트가 그린다 — 목업 서버(8800)로 열 것.
자료 = origin/quick-us 브랜치의 us/<코드>.html · .json (git fetch origin quick-us 먼저). 봉 자료는 조각 안 자료로 cb 를 만든다(실행 = 같은 일봉 → 같은 값).
"""

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.path.insert(0, HERE)
import design_kit as dk  # noqa: E402
import candle_chart as CC  # noqa: E402
import candle_pack as CP  # noqa: E402
import style_compact as SC  # noqa: E402

OUT = os.path.join(HERE, "output")


def show(ref):
    return subprocess.run(["git", "-C", EXP, "show", ref], capture_output=True, text=True, check=True).stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sym", default="BSX")
    a = ap.parse_args()
    raw = show(f"origin/quick-us:us/{a.sym}.html")
    js = json.loads(show(f"origin/quick-us:us/{a.sym}.json"))
    # 줄인 뒤 — collect_quick 과 같은 순서: 봉 자료 떼기 → 되풀이 style → 공용 qs.css
    d = json.loads(html.unescape(re.search(r'data-candle="([^"]*)"', raw).group(1)))
    cb = CP.pack(d["bars"], d["dec"])
    jsa = {k: v for k, v in js.items() if k not in ("ob", "hb", "lb", "vs", "vu")}
    jsa["cb"] = cb
    new, css, missing = SC.externalize({"f": SC.compact(CP.detach(raw, cb))})
    assert not missing and CP.MARK in new["f"], "줄이기 실패"
    qp = open(os.path.join(HERE, "quick_page.js"), encoding="utf-8").read()
    for tag, frag, data, extra, label in (("before", raw, js, None, "지금"), ("after", new["f"], jsa, css, "줄인 뒤")):
        base = os.path.join(OUT, f"quick-compact-{tag}")
        shutil.rmtree(base, ignore_errors=True)
        os.makedirs(os.path.join(base, "us"))
        open(os.path.join(base, "us", a.sym + ".html"), "w", encoding="utf-8").write(frag)
        json.dump(data, open(os.path.join(base, "us", a.sym + ".json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        if extra:
            open(os.path.join(base, "us", SC.CSS_FILE), "w", encoding="utf-8").write(extra)
        size = sum(os.path.getsize(os.path.join(base, "us", a.sym + x)) for x in (".html", ".json"))   # qs.css 는 모든 종목이 같이 쓰는 한 파일 — 빼고 셈
        body = (f'<div id="as-quick" data-local="quick-compact-{tag}/" data-default="{a.sym}"></div>\n'
                f"<script>\n{qp}\n</script>\n" + CC.SCRIPT)
        print(dk.write_mock(body, os.path.join(OUT, f"mock_compact_{tag}_{a.sym}.html"), f"{a.sym} 종목 화면 · {label} {size // 1024}KB"))


if __name__ == "__main__":
    main()
