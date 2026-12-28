"""공유 썸네일 달기 — 본문 맨 앞 숨은 그림(data-share-img) 한 장. 테마 카카오톡 버튼이 이 그림을 쓰고, Blogger 가 첫 그림을 og:image(주소 붙여넣기 미리보기)로 쓴다. AI 0.

    import share_img as SI
    body = SI.with_share(body, "remarks")                       # 종류마다 한 장(share-cards/share_cards.py COMMON)
    body = SI.with_card(body, slug, title, "forecast", logo=…)   # 글마다 다른 카드 — 없으면 그려서 gh-pages images/share/cards/ 에 올림

- 카드 이름 = 영문 주소 이름(slug). 저장소 share-cards/output/cards 에 있으면 img.newfact.app 것, 아니면 gh-pages 것, 둘 다 없으면 새로 그린다(크롬 + 웹 글꼴).
- 그리기 · 올리기가 실패하면 그 종류의 공용 그림으로 — 발행은 막지 않는다. 다음 발행 때 다시 해 본다.
- 이 파일은 맨 위에서 다른 모듈을 부르지 않는다(가벼운 실행에서도 with_share 를 쓰게).
"""
import functools
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = "https://img.newfact.app/board/share/"
CARDS = os.path.join(HERE, "share-cards", "output", "cards")
GH_DIR = "images/share/cards"
GH_RAW = "https://raw.githubusercontent.com/red6keep-droid/alphascope/gh-pages/" + GH_DIR + "/"
GH_CDN = "https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/" + GH_DIR + "/"
FALLBACK = {"forecast": "list_forecast", "column": "list_column", "issue": "list_forecast"}


def tag(url):
    return f'<img data-share-img="1" src="{url}" alt="" width="1200" height="600" hidden style="display:none">'


def with_share(body, name):
    """종류마다 한 장인 공용 그림(name = COMMON 의 파일 이름)을 본문 맨 앞에. 이미 있으면 그대로."""
    return body if "data-share-img" in body else tag(f"{BASE}share_{name}.jpg") + body


def with_card(body, slug, title, kind, logo=None, char=None, make=True):
    """글마다 다른 카드. make=False 면 그리지 않는다(미리 보기 실행)."""
    if "data-share-img" in body:
        return body
    f = f"share_{slug}.jpg"
    if os.path.exists(os.path.join(CARDS, f)):   # ?v = 그림 내용 — 같은 이름으로 다시 그려도 옛 그림(캐시 일주일)이 나가지 않게
        return f'{tag(BASE + f + "?v=" + hashlib.md5(open(os.path.join(CARDS, f), "rb").read()).hexdigest()[:10])}{body}'
    try:
        if _exists(GH_RAW + f):
            return tag(GH_CDN + f) + body
        if make:
            _draw_push(slug, title, kind, logo, char)
            return tag(GH_CDN + f) + body
    except Exception as e:  # noqa: BLE001 — 그림 때문에 글이 안 나가면 안 된다
        print(f"::warning::[공유 카드] {slug}: 공용 그림으로 대신 — {str(e)[:200]}")
    return with_share(body, FALLBACK[kind])


STOCK = "https://alpha-scope.pages.dev/card/"


@functools.lru_cache(None)
def _stock_index():
    import requests
    try:
        return frozenset(requests.get(STOCK + "index.json", timeout=15).json())
    except Exception as e:  # noqa: BLE001 — 그림 때문에 페이지가 안 나가면 안 된다
        print(f"[공유 카드] 종목 카드 목록 못 읽음 — 이번에는 안 달음: {str(e)[:100]}")
        return None


def with_stock(body, url):
    """종목 · ETF 페이지(주소 이름) 본문에 가격 없는 카드(share-cards/stock_cards.py)를 단다. 카드가 올라가 있는 것만, 종목 주소가 아니면 그대로."""
    name = url.rsplit("/", 1)[-1].removesuffix(".html")
    if "data-share-img" in body or not re.search(r"-(stock|etf)$", name) or name not in (_stock_index() or ()):
        return body
    return tag(f"{STOCK}base/{name}.jpg").replace('width="1200" height="600"', 'width="800" height="400"') + body


def _exists(url):
    import requests
    return requests.head(url, timeout=15).status_code == 200


def _draw_push(slug, title, kind, logo, char):
    sys.path.insert(0, os.path.join(HERE, "share-cards"))
    import share_cards as SC
    with tempfile.TemporaryDirectory() as d:
        path = SC.draw_one(SC.auto_card(slug, title, kind, logo, char), d)
        _push(path)
    import requests
    requests.get("https://purge.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/" + GH_DIR + "/" + os.path.basename(path), timeout=30)
    print(f"[공유 카드] {slug} 그려서 올림")


def _push(path):
    """그림 한 장 → gh-pages. 체크아웃 없이 임시 인덱스로 커밋(다른 실행이 먼저 밀었으면 다시)."""
    def git(*a, env=None):
        return subprocess.run(["git", "-C", ROOT, *a], check=True, capture_output=True, text=True, timeout=120, env=env).stdout.strip()
    ident = {k: v for k, v in (("GIT_AUTHOR_NAME", "github-actions[bot]"), ("GIT_AUTHOR_EMAIL", "41898282+github-actions[bot]@users.noreply.github.com"))}
    ident.update({k.replace("AUTHOR", "COMMITTER"): v for k, v in ident.items()})
    blob = git("hash-object", "-w", path)
    for i in range(4):
        git("fetch", "-q", "--depth", "1", "origin", "gh-pages") if os.environ.get("GITHUB_ACTIONS") else git("fetch", "-q", "origin", "gh-pages")
        parent = git("rev-parse", "FETCH_HEAD")
        with tempfile.TemporaryDirectory() as t:
            env = {**os.environ, **ident, "GIT_INDEX_FILE": os.path.join(t, "index")}
            git("read-tree", parent, env=env)
            git("update-index", "--add", "--cacheinfo", f"100644,{blob},{GH_DIR}/{os.path.basename(path)}", env=env)
            commit = git("commit-tree", git("write-tree", env=env), "-p", parent, "-m", f"공유 썸네일 {os.path.basename(path)} [skip ci]", env=env)
        try:
            git("push", "-q", "origin", f"{commit}:refs/heads/gh-pages")
            return
        except subprocess.CalledProcessError:
            if i == 3:
                raise
            time.sleep(3 * (i + 1))
