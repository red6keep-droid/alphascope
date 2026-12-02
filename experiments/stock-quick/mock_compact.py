"""조각 줄이기(style_compact) 전 · 후 목업 — 같은 미국 조각 하나를 줄이기 전 그대로 · 줄인 뒤로 두 장 (2026-12-02).

    .venv/bin/python experiments/stock-quick/mock_compact.py [--sym BSX]

조각 = origin/quick-us 브랜치의 us/<코드>.html (git fetch origin quick-us 먼저). 실제 페이지처럼 #as-quick 안에 넣고 봉차트 스크립트를 붙인다.
"""

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.path.insert(0, HERE)
import design_kit as dk  # noqa: E402
import candle_chart as CC  # noqa: E402
import style_compact as SC  # noqa: E402

OUT = os.path.join(HERE, "output")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sym", default="BSX")
    a = ap.parse_args()
    raw = subprocess.run(["git", "-C", EXP, "show", f"origin/quick-us:us/{a.sym}.html"], capture_output=True, text=True, check=True).stdout
    after = SC.compact(raw)
    kb = lambda s: f"{len(s.encode('utf-8')) / 1024:.0f}KB"   # noqa: E731
    for tag, frag, label in (("before", raw, "줄이기 전(지금)"), ("after", after, "줄인 뒤")):
        body = f'<div id="as-quick">{frag}</div>\n' + CC.SCRIPT
        p = dk.write_mock(body, os.path.join(OUT, f"mock_compact_{tag}_{a.sym}.html"), f"{a.sym} 종목 화면 · {label} {kb(frag)}")
        print(p)


if __name__ == "__main__":
    main()
