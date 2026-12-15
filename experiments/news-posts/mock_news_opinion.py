"""Newfact 기사 Timeline 견해 줄 목업 — 발행 경로(publish_news.draw) 그대로, 짝이 확인된 견해가 붙은 글 두 편.

    python experiments/news-posts/fetch_samples.py ...   # 수집기 글 JSON 을 받아 둔 뒤
    OPINION_DIR=<claims/ · verdicts.jsonl 폴더> python experiments/news-posts/mock_news_opinion.py <글 JSON>

짝 규칙 = opinion_pair.py. 카카오 인적분할 연기(IBK 리포트 두 줄) · 네이버 물류센터(IBK 산업 리포트 — 공시 줄이 없어 사건 날 `이 기사` 줄).
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import publish_news as PN  # noqa: E402
import news_render as NR  # noqa: E402

dk = NR.dk
PICK = {"kakao-spinoff-delay-share-cancellation": "kakao", "naver-logistics-delivery-expansion": "naver"}


def main():
    posts = [p for p in json.load(open(sys.argv[1], encoding="utf-8")) if p.get("slug") in PICK]
    lists, themes = PN.read_lists()
    issues, forecasts = PN.read_links()
    now = PN.kst_now()
    svg = re.search(r"<svg class='logo-full'.*?</svg>", open(os.path.join(HERE, "..", "..", "index.html"), encoding="utf-8").read(), re.S)
    for p in posts:
        _, html, _ = PN.draw(p, lists, themes, issues, forecasts, now)
        if svg:
            html = html.replace(dk.WRAP_OPEN, dk.WRAP_OPEN + f"<template data-nf-logo>{svg.group(0)}</template>", 1)
        out = os.path.join(HERE, "output", f"mock_news_opinion_{PICK[p['slug']]}.html")
        print(dk.write_mock(html, out, "Newfact 주요 기사 : " + p["title"]))


if __name__ == "__main__":
    main()
