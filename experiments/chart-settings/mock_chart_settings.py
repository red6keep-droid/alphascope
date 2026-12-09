"""목업 — 종목 페이지 봉차트 전체 화면의 `MACD 배경` · 지표 설정 저장.

NAVER 종목 페이지 본문(kr-stocks/output/035420.html, 로컬에서 만든 것)을 블로그 테마로 감싸고(design_kit.write_mock) 봉차트 스크립트만 지금 candle_chart.js 로 바꿔 끼운다.
    python experiments/chart-settings/mock_chart_settings.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
SRC = os.path.join(EXP, "kr-stocks", "output", "035420.html")
OUT = os.path.join(HERE, "output", "mock_chart_settings.html")
sys.path.insert(0, EXP)
import design_kit as dk  # noqa: E402


def main():
    s = open(SRC, encoding="utf-8").read()
    js = open(os.path.join(EXP, "candle_chart.js"), encoding="utf-8").read()
    pat = re.compile(r"<script>(?:(?!</script>).)*?window\.__asCandle = 1;.*?</script>", re.S)
    if len(pat.findall(s)) != 1:
        raise SystemExit("봉차트 스크립트 자리를 못 찾음")
    s = pat.sub(lambda _: "<script>" + js + "</script>", s)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if not dk.write_mock(s, OUT, "NAVER 차트 — MACD 배경 · 지표 설정 저장 — 목업"):
        raise SystemExit("테마(index.html)를 못 읽음")
    print(OUT)


if __name__ == "__main__":
    main()
