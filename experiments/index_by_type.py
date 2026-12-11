"""색인된 페이지 · 안 된 페이지를 글 종류별로 나눠 센다.

    python experiments/index_by_type.py                       # 종류별 전체 수만
    python experiments/index_by_type.py --indexed a.csv --not-indexed b.csv c.csv

넣는 파일 = Search Console 페이지 색인 보고서에서 내보낸 CSV(주소가 든 칸이 하나라도 있으면 된다).
안 된 쪽 파일은 까닭마다 따로 내보내므로 여러 개를 넣을 수 있고, 파일 이름이 까닭 칸에 그대로 나온다.

종류는 글 = Blogger 라벨, 페이지 = 주소 끝말로 정한다. 전체 수는 공개 피드와 사이트맵에서 센다.
"""
import argparse
import collections
import csv
import json
import re
import sys
import urllib.request

SITE = "https://www.newfact.app"
UA = {"User-Agent": "Mozilla/5.0"}

# 라벨 → 종류. 위에서부터 먼저 맞는 것.
LABEL_KIND = [
    ("Newfact 뉴스", "뉴스 다시 쓰기"),
    ("오늘의 Newfact", "날짜 묶음(오늘의 Newfact)"),
    ("Newfact 칼럼", "칼럼"),
    ("주식 공부", "주식 공부"),
    ("증시 시황", "증시 시황"),
    ("인물 발언", "인물 발언"),
    ("한국 증시 리포트", "한국 증시 리포트"),
    ("데일리 브리핑", "미국 증시 리포트"),
]


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()


def norm(url):
    """주소를 견줄 수 있는 꼴로: 새 도메인 · https · 물음표 뒤 없음."""
    u = url.strip().split("#")[0].split("?")[0]
    u = re.sub(r"^https?://(www\.)?(newfact\.app|alpha-scope\.blogspot\.com)", SITE, u)
    return u.rstrip("/") or SITE


def post_kind(labels):
    for label, kind in LABEL_KIND:
        if label in labels:
            return kind
    return "글(그 밖): " + (" · ".join(sorted(labels)) or "라벨 없음")


def page_kind(url):
    slug = url.rsplit("/", 1)[-1].replace(".html", "")
    if re.search(r"-\d{6}-stock$", slug):
        return "한국 종목 페이지"
    if slug.endswith("-stock"):
        return "미국 종목 페이지"
    if slug.endswith("-etf"):
        return "ETF 페이지"
    if slug.startswith("forecast-"):
        return "증시 전망 페이지"
    if slug.startswith(("theme-", "issue-")):
        return "테마 · 이슈 페이지"
    return "고정 페이지"


def kind_of(url, posts):
    if url in posts:
        return posts[url]
    if "/p/" in url:
        return page_kind(url)
    if url == SITE:
        return "홈"
    if "/search" in url:
        return "검색 · 라벨 목록"
    if "/feeds/" in url:
        return "피드"
    if re.search(r"/\d{4}/\d{2}/", url):
        return "글(지금 피드에 없음)"
    return "그 밖"


def load_posts():
    posts, start = {}, 1
    while True:
        feed = json.loads(get(f"{SITE}/feeds/posts/summary?alt=json&max-results=150&start-index={start}"))["feed"]
        entries = feed.get("entry", [])
        if not entries:
            return posts
        for e in entries:
            href = next(l["href"] for l in e["link"] if l["rel"] == "alternate")
            posts[norm(href)] = post_kind({c["term"] for c in e.get("category", [])})
        start += len(entries)


def load_pages():
    pages, n = [], 1
    while True:
        locs = re.findall(r"<loc>([^<]+)</loc>", get(f"{SITE}/sitemap-pages.xml?page={n}").decode("utf-8"))
        if not locs:
            return pages
        pages += [norm(u) for u in locs]
        n += 1


def urls_in(path):
    out = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f):
            out += [norm(c) for c in row if c.strip().startswith("http")]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--indexed", nargs="*", default=[])
    ap.add_argument("--not-indexed", nargs="*", default=[])
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    posts = load_posts()
    total = collections.Counter(posts.values())
    total.update(page_kind(u) for u in load_pages())
    total["홈"] = 1

    ok = collections.Counter()
    no = collections.defaultdict(collections.Counter)  # 종류 → 까닭(파일 이름) → 수
    seen = set()
    for path in a.indexed:
        for u in urls_in(path):
            if u not in seen:
                seen.add(u)
                ok[kind_of(u, posts)] += 1
    for path in a.not_indexed:
        why = re.sub(r"\.csv$", "", re.split(r"[\\/]", path)[-1])
        for u in set(urls_in(path)) - seen:
            no[kind_of(u, posts)][why] += 1

    kinds = sorted(set(total) | set(ok) | set(no), key=lambda k: -total[k])
    print("| 종류 | 전체 | 색인됨 | 색인 비율 | 안 됨 | 안 된 까닭 |")
    print("|---|---|---|---|---|---|")
    for k in kinds:
        t, i, n = total[k], ok[k], sum(no[k].values())
        rate = f"{i * 100 // t}%" if t and a.indexed else "-"
        why = " · ".join(f"{w} {c}" for w, c in no[k].most_common())
        print(f"| {k} | {t or '-'} | {i} | {rate} | {n} | {why} |")
    print(f"\n전체 {sum(total.values())} · 색인됨 {sum(ok.values())} · 안 됨 {sum(sum(c.values()) for c in no.values())}")
    print("내보낸 파일은 까닭마다 1,000줄까지라, 수가 그보다 많은 줄은 보고서 숫자와 다를 수 있다.")


if __name__ == "__main__":
    main()
