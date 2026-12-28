"""시장의 투자법들 고정 페이지 /p/methods.html 하나 만들기 · 고치기 (주소 끝 #char-25 = 그 투자법 한 편).

    python experiments/comments/publish_methods_page.py --mock      # 로컬 목업 output/mock_methods-live.html
    python experiments/comments/publish_methods_page.py             # 본문만 만들어 보기 (output/methods_page.html)
    python experiments/comments/publish_methods_page.py --publish   # Blogger 에 올리기

글 · 모양 = methods.json · methods_sample/ + mock_methods.py(확정 목업) 그대로. 목업과 다른 것 = 그림 주소(그림은 보일 때만 받기) · 투자자 보기 주소 · 제목 화살표.
그림을 더하거나 고치면 먼저 img_store.py 로 올린다. 올리기 전 검사(preflight): 그림 · 이어지는 페이지가 모두 열리는지. 하나라도 어긋나면 올리지 않는다.
"""
import argparse
import concurrent.futures as cf
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [HERE, EXP, os.path.join(EXP, "stock-radar"), os.path.join(EXP, "my-stocks"), os.path.join(EXP, "share-cards")]
import design_kit as dk  # noqa: E402
import mock_methods as WAY  # noqa: E402
import share_cards as SC  # noqa: E402  — 개별 화면의 공유 그림 주소
import publish_my_page as MYP  # noqa: E402  — 실제 테마 스크립트로 그리는 목업(live_mock) · 그림 저장소 주소

KEY = "methods"   # 주소 /p/methods.html
OUT = os.path.join(HERE, "output")
BODY = os.path.join(OUT, "methods_page.html")
MOCK = "mock_methods-live.html"
SHARE = MYP.IMG + "board/share/share_methods.jpg"   # 공유 썸네일 — 목록 맨 위 그림을 1200×600 으로 자른 것
INVESTORS = "/p/investors.html"   # 투자자 보기 = 가상 투자자 자기소개 페이지(publish_investors_page.py)
SITE = "https://www.newfact.app"
# 제목 왼쪽 화살표 = 투자법 한 편에서는 목록으로, 목록에서는 홈으로
BACK_JS = """<script>(function(){var m=document.querySelector('[data-title-back]');function f(){m.setAttribute('data-title-back',document.querySelector('.pc-one.is-on')?'%s':'/');}
window.addEventListener('hashchange',f);f();})();</script>"""


def body(mock=False):
    doc, people = WAY.load("methods.json"), WAY.load("personas.json")["people"]
    bad = WAY.check_pairs(doc, people)
    if bad:
        sys.exit("[투자법] 칸이 안 맞음: " + " / ".join(bad))
    WAY.RC.IMG_BASE = None if mock else MYP.IMG + "study/"
    h = WAY.body(doc, people, WAY.study_urls()).replace(WAY.BACK_JS, "")
    if h.count('<section class="pc-one"') != len(doc["methods"]) or h.count('<div class="pc-scene">') != len(doc["methods"]) + 1:
        sys.exit("[투자법] 투자법 수나 맨 위 그림 수가 안 맞음")
    h = SC.tag_sections(h, "method", {m["id"]: f'{m["name"]} · {WAY.TITLE}' for m in doc["methods"]})
    if not mock:
        h = h.replace(f'href="{WAY.PERSONA_PAGE}', f'href="{INVESTORS}')
        h = h.replace('src="methods/', f'src="{MYP.IMG}board/methods/').replace("url(methods/", f"url({MYP.IMG}board/methods/").replace('src="avatars/', f'src="{MYP.IMG}board/avatars/')
    h = h.replace("<img ", '<img loading="lazy" ')   # 숨은 투자법의 그림은 열 때 받는다
    here = MOCK if mock else f"/p/{KEY}.html"
    return WAY.RC.share_tag(SHARE) + ('<span data-title-back="/" data-title-back-label="뒤로" hidden></span><span data-nf-board-off="1" hidden></span>' + h + BACK_JS % here)


def check_body(b):
    """본문에 목업 흔적 · 상대 주소 · 빈 주소가 남았는지."""
    bad = [x for x in ("목업", "mock_", "data:image", "../") if x in b]
    bad += re.findall(r'<img [^>]*src="(?!https://)[^"]{0,60}', b) + re.findall(r"url\((?!https://)[^)]{0,60}", b) + re.findall(r'href="#"', b)
    if bad:
        sys.exit(f"[투자법] 본문에 남으면 안 되는 것: {bad[:5]}")


def preflight(b):
    """그림 · 이어지는 페이지가 열리는지 — 안 열리는 주소 목록(비면 통과)."""
    import requests
    urls = set(re.findall(r'src="(https://[^"]+)"', b)) | set(re.findall(r"url\((https://[^)]+)\)", b))
    urls |= {u for u in re.findall(r'class="pm-study" href="([^"]+)"', b)} | {SITE + INVESTORS}

    def code(u):
        try:
            return u, requests.get(u, timeout=15, stream=True).status_code
        except requests.RequestException as e:
            return u, type(e).__name__
    with cf.ThreadPoolExecutor(8) as ex:
        return [f"{u} ({c})" for u, c in ex.map(code, sorted(urls)) if c != 200]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--publish", action="store_true")
    a = ap.parse_args()
    if a.mock:
        print("[투자법] 목업", MYP.live_mock(body(True), os.path.join(OUT, MOCK), WAY.TITLE)[0])
        return
    b = dk.safe_js(body())
    check_body(b)
    with open(BODY, "w", encoding="utf-8") as f:
        f.write(b)
    print(f"[투자법] 본문 {len(b.encode()) / 1024:.0f}KB")
    bad = preflight(b)
    print(f"[투자법] 발행 전 검사: {f'열리지 않는 주소 {len(bad)}개 — ' + ' · '.join(bad[:3]) if bad else '통과'}")
    if not a.publish:
        return
    if bad:
        sys.exit("[투자법] 올리지 않음")
    import publish_pages as PP
    sys.exit(0 if PP.publish_one(KEY, WAY.TITLE, BODY, os.path.join(HERE, "data"), "methods_") else 1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from dotenv import load_dotenv
    load_dotenv(os.path.join(EXP, "..", ".env"))
    main()
