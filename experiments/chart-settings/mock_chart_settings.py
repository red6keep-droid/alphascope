"""목업 — 종목 페이지 봉차트 전체 화면의 `MACD 배경` · 지표 설정 저장.

NAVER 종목 페이지(kr-stocks/output/035420.html, 로컬에서 만든 것)를 그대로 쓰고 봉차트 스크립트만 지금 candle_chart.js 로 바꿔 끼운다.
    python experiments/chart-settings/mock_chart_settings.py
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
SRC = os.path.join(EXP, "kr-stocks", "output", "035420.html")
OUT = os.path.join(HERE, "output", "mock_chart_settings.html")


def main():
    s = open(SRC, encoding="utf-8").read()
    js = open(os.path.join(EXP, "candle_chart.js"), encoding="utf-8").read()
    pat = re.compile(r"<script>(?:(?!</script>).)*?window\.__asCandle = 1;.*?</script>", re.S)
    if len(pat.findall(s)) != 1:
        raise SystemExit("봉차트 스크립트 자리를 못 찾음")
    s = pat.sub(lambda _: "<script>" + js + "</script>", s)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(s)
    print(OUT)


if __name__ == "__main__":
    main()
