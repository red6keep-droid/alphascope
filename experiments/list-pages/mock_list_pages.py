"""글 목록 화면(라벨 목록) 목업 — 블로그 테마(index.html)의 CSS · JS 를 그대로 쓰고, 지금 블로그 피드(요약)를 받아 넣는다.

    python experiments/list-pages/mock_list_pages.py      # output/mock_list_<이름>.html 5장

테마 JS 는 주소가 /search/label/… 일 때 피드로 카드를 다시 그린다 — 목업은 열자마자 주소를 그 꼴로 바꾸고(history.replaceState),
피드 요청(fetch)은 이 파일에 넣어 둔 자료로 답한다. 그래서 블로그에 붙이기 전 테마로 실제와 같은 화면을 본다. 바깥 요청 = 만들 때 피드 5번뿐.
"""
import json
import os
import re
import ssl
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "output")
BLOG = "https://www.newfact.app"
LISTS = [   # (파일 이름, 라벨, 머리 제목 — 테마 Blogger 조건과 같은 값)
    ("us-report", "데일리 브리핑", "미국 증시 리포트 목록"),
    ("kr-report", "한국 증시 리포트", "한국 증시 리포트 목록"),
    ("commentary", "증시 시황", "증시 시황 목록"),
    ("newfact-news", "Newfact 뉴스", "Newfact 뉴스 목록"),
    ("people", "인물 발언", "인물 발언 목록"),
]


def get(url):
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        ctx = None
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (newfact mock)"})
    return urllib.request.urlopen(req, timeout=30, context=ctx).read().decode("utf-8")


def theme():
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    css = re.search(r"<b:skin version='1.0'><!\[CDATA\[(.*?)\]\]></b:skin>", idx, re.S).group(1)
    js = re.search(r"//<!\[CDATA\[(.*?)//\]\]>", idx, re.S).group(1)
    fonts = "".join(re.findall(r"<link[^>]+fonts\.googleapis\.com/css2[^>]+>", idx)).replace("&amp;", "&")
    foot = re.search(r"<footer class='site-footer'>(.*?)<b:section", idx, re.S).group(1)   # 면책 문단까지(위젯 앞)
    foot = ("<footer class='site-footer'>" + foot +
            "<div class='footer-row'><p class='footer-copy'>© 2026 <span class='brand-word'>Newfact</span>. All rights reserved.</p>"
            "<nav aria-label='사이트 안내' class='footer-links'><a class='fl-privacy' href='#'>개인정보처리방침</a></nav></div></footer>")
    return css, js, fonts, foot


def page(label, title, feed, css, js, fonts, foot):
    path = "/search/label/" + urllib.parse.quote(label)
    shim = ("<script>(function(){var FEED=" + json.dumps(feed, ensure_ascii=False) + ";"
            "var real=location.pathname+location.search;history.replaceState(null,'','" + path + "');"
            "window.addEventListener('load',function(){setTimeout(function(){history.replaceState(null,'',real);},1500);});"
            "var of=window.fetch;window.fetch=function(u){if(String(u).indexOf('/feeds/posts/')>=0){"
            "var m=/start-index=(\\d+)/.exec(u),n=/max-results=(\\d+)/.exec(u),s=m?+m[1]:1,k=n?+n[1]:25;"
            "var f=JSON.parse(JSON.stringify(FEED));f.feed.entry=(FEED.feed.entry||[]).slice(s-1,s-1+k);"
            "return Promise.resolve({ok:true,json:function(){return Promise.resolve(f);}});}return of.apply(this,arguments);};})();</script>")
    return ('<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{title} — 목업</title>{fonts}<style>{css}</style>{shim}</head>'
            '<body class="label-view no-dashboard"><main class="main-content">'
            f'<section class="reports"><div class="section-head"><h2 class="section-title">{title}</h2></div>'
            '<div class="post-grid"><article class="post-card"><div class="post-card-body"><div class="post-card-meta">불러오는 중</div>'
            '<h3 class="post-card-title"><a href="#">…</a></h3><div class="post-card-snippet"></div></div></article></div>'
            '<div class="blog-pager"><a class="blog-pager-older-link" href="#">더 보기</a></div></section></main>'
            f'{foot}<script>{js}</script></body></html>')


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(OUT, exist_ok=True)
    css, js, fonts, foot = theme()
    for name, label, title in LISTS:
        feed, got, start = None, [], 1
        while len(got) < 30:   # 피드가 한 번에 몇 편만 줄 때가 있어 start-index 로 이어 받는다(테마 JS 와 같은 방식)
            f = json.loads(get(f"{BLOG}/feeds/posts/summary/-/{urllib.parse.quote(label)}?alt=json&start-index={start}&max-results=30"))
            es = f["feed"].get("entry") or []
            feed = feed or f
            if not es:
                break
            got += es
            start += len(es)
        feed["feed"]["entry"] = got
        # 블로그 주소는 그대로(카드를 누르면 실제 글) — 목업은 화면만
        out = os.path.join(OUT, f"mock_list_{name}.html")
        open(out, "w", encoding="utf-8").write(page(label, title, feed, css, js, fonts, foot))
        print(out, len(feed["feed"].get("entry") or []), "편")


if __name__ == "__main__":
    main()
