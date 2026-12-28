"""Newfact 가상 투자자 자기소개 고정 페이지 /p/investors.html 하나 만들기 · 고치기 (주소 끝 #별명 = 그 사람 한 명).

    python experiments/comments/publish_investors_page.py --mock      # 로컬 목업 output/mock_investors-live.html
    python experiments/comments/publish_investors_page.py             # 본문만 만들어 보기 (output/investors_page.html)
    python experiments/comments/publish_investors_page.py --publish   # Blogger 에 올리기
    (--data FILE = 다른 personas.json 으로 만들기 — 목업 · 본문 확인용, 발행에는 못 씀)

글 · 모양 = personas.json + mock_personas.py(확정 목업) 그대로. 목업과 다른 것 = 성적 자리 대신 가상의 인물 안내와 모의투자 화면(INVEST_OPEN) · 그 투자법 글로 가는 단추 · 그림 주소 · 그림은 보일 때만 받기.
올리기 전 검사(preflight): 인물 글 판 · 단추가 가리키는 모의투자 페이지 · 그림이 모두 올라가 있는지. 하나라도 어긋나면 올리지 않는다.
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [HERE, EXP, os.path.join(EXP, "stock-radar"), os.path.join(EXP, "my-stocks")]
import mock_personas as MP  # noqa: E402
import design_kit as dk  # noqa: E402
import publish_invest_page as INV  # noqa: E402  — 모의투자 주소 · 안내 문장

KEY, TITLE = "investors", "Newfact 가상 투자자"   # 주소 /p/investors.html
MIN_VERSION = 17   # 보유 종목 투자법을 나눠 쓴 판 — 이보다 옛 글은 올리지 않는다
OUT = os.path.join(HERE, "output")
BODY = os.path.join(OUT, "investors_page.html")
MOCK = "mock_investors-live.html"
IMG = "https://img.newfact.app/"
INVEST = f"/p/{INV.KEY}.html"
INVEST_OPEN = True   # 모의투자 페이지(/p/invest.html)가 열려 있는 동안 True — False 면 단추를 빼고 뒤로 가기는 홈으로
BACK = INVEST if INVEST_OPEN else "/"
NOTE = ('<div class="pc-h">모의투자</div><p class="pc-story" style="margin:8px 0 0;">{tip}</p>')
TALK = ('<div class="pc-h">댓글</div><p class="pc-story" style="margin:8px 0 0;">이 이름으로 올라오는 댓글은 Newfact가 모은 자료를 바탕으로 AI가 씁니다. 매매를 권하지 않으며, 판단은 읽는 분의 몫입니다.</p>')   # 댓글을 쓰는 10명(characters.json)에게만
GO = ('<a href="{url}" style="display:flex;align-items:center;justify-content:center;min-height:44px;margin:14px 0 0;border:1px solid #CBD5E1;border-radius:8px;'
      'font-size:16px;line-height:24px;font-weight:700;color:#111;text-decoration:none;">{text}</a>')
# 글 맨 아래 버튼 둘(왼쪽 자산 · 오른쪽 순위) — `모의투자` 자리를 통째로 대신한다(12-28 사용자). 확정 전 = 목업에만, 확정하면 아래 NOTE · GO 와 함께 정리
MOCK_INVEST = "../../my-stocks/output/" + INV.MOCK
TWO_CSS = ("<style>.pc-two{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:28px 0 0;}.pc-two a{white-space:nowrap;}"
           "@media(max-width:359px){.pc-two a{font-size:14px !important;padding-left:4px !important;padding-right:4px !important;}}</style>")
TWO = "".join(f'<a href="{{url}}{q}" style="{dk.BTN_GO}display:flex;align-items:center;justify-content:center;box-sizing:border-box;min-height:48px;padding:11px 8px;font-size:16px;line-height:24px;text-decoration:none;">{t}</a>'
              for q, t in (("?n={id}", "투자자 자산 보기"), ("", "모의투자 순위 보기")))
# 제목 왼쪽 화살표 = 한 사람 화면에서는 목록으로, 목록에서는 모의투자 순위(열기 전 = 홈)로 (밖에서 바로 들어왔을 때)
BACK_JS = """<script>(function(){var m=document.querySelector('[data-title-back]');function f(){m.setAttribute('data-title-back',document.querySelector('.pc-one.is-on')?'%s':'%s');}
window.addEventListener('hashchange',f);f();})();</script>"""


def body(doc, mock=False):
    MP.RC.IMG_BASE = None if mock else IMG + "study/"
    h = MP.body(doc, intro=True)
    ids = {MP.esc(p["name"]): p["id"] for p in doc["people"]}
    talk = {c["id"] for c in json.load(open(os.path.join(HERE, "characters.json"), encoding="utf-8")).get("chars", doc["people"])}   # 3판부터 사람 목록이 없음 = 30명 모두 댓글을 씀
    tip = INV.MP.WHO_TIP.split(" : ", 1)[1]

    def person(m):   # 성적 자리(목업 표시) → 모의투자 그 사람 화면
        if mock:
            two = f'<div class="pc-two">{TWO.format(url=MOCK_INVEST, id=ids[m.group(1)])}</div>'
            return re.sub(r'<div class="pc-h">모의투자 성적</div><div class="pc-slot">.*?</div>', lambda _: (TALK if ids[m.group(1)] in talk else "") + two, m.group(0), flags=re.S)
        s, n = re.subn(r'<div class="pc-h">모의투자 성적</div><div class="pc-slot">.*?</div>',
                       lambda _: NOTE.format(tip=tip) + (GO.format(url=f"{INVEST}?n={ids[m.group(1)]}", text="모의투자 자산 · 거래 보기") if INVEST_OPEN else "")
                       + GO.format(url=f"{INV.WAYS}#{ids[m.group(1)]}", text="모의투자 투자법 보기")
                       + (TALK if ids[m.group(1)] in talk else ""), m.group(0), flags=re.S)
        if n != 1:
            sys.exit(f"[가상 투자자] {m.group(1)} 성적 자리를 못 찾음")
        return s
    h, n = re.subn(r'<section class="pc-one" data-pc="([^"]+)">.*?</section>', person, h, flags=re.S)
    if n != len(ids):
        sys.exit(f"[가상 투자자] 자기소개 {n}명 — {len(ids)}명이어야 함")
    if mock:
        h = TWO_CSS + h
    if not mock:
        h = h.replace('src="personas/', f'src="{IMG}board/personas/').replace('src="avatars/', f'src="{IMG}board/avatars/')
    h = h.replace("<img ", '<img loading="lazy" ')   # 숨은 사람의 그림은 열 때 받는다
    here = MOCK if mock else f"/p/{KEY}.html"
    return (f'<span data-title-back="{BACK}" data-title-back-label="뒤로" hidden></span><span data-nf-board-off="1" hidden></span>'
            + h + BACK_JS % (here, BACK))


def check_body(b):
    """본문에 목업 흔적 · 상대 주소 그림이 남았는지."""
    bad = [x for x in ("목업", "pc-slot\">", 'class="pc-pick"', "data:image", "../") if x in b]
    bad += re.findall(r'<img [^>]*src="(?!https://)[^"]{0,60}', b)
    if bad:
        sys.exit(f"[가상 투자자] 본문에 남으면 안 되는 것: {bad[:5]}")


def preflight(doc, b):
    """올리기 전 검사 — 어긋난 것 목록(비면 통과)."""
    import requests
    bad = []
    if doc["version"] < MIN_VERSION:
        bad.append(f'인물 글이 {doc["version"]}판 — {MIN_VERSION}판부터 올림')
    urls = sorted(set(re.findall(r'src="(https://[^"]+)"', b))) + ["https://www.newfact.app" + u for u in [INV.WAYS] + ([INVEST] if INVEST_OPEN else [])]

    def code(u):
        try:
            return u, requests.get(u, timeout=15, stream=True).status_code
        except requests.RequestException as e:
            return u, type(e).__name__
    with cf.ThreadPoolExecutor(8) as ex:
        miss = [f"{u} ({c})" for u, c in ex.map(code, urls) if c != 200]
    return bad + ([f"열리지 않는 주소 {len(miss)}개: " + " · ".join(miss[:3])] if miss else [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--publish", action="store_true")
    ap.add_argument("--data")
    a = ap.parse_args()
    if a.data and a.publish:
        sys.exit("[가상 투자자] --data 로는 올리지 않음")
    doc = json.load(open(a.data, encoding="utf-8")) if a.data else MP.load()
    if MP.check_money(doc):
        sys.exit("[가상 투자자] 돈 살림 셈이 안 맞음")
    if a.mock:
        print("[가상 투자자] 목업", INV.MYP.live_mock(body(doc, True), os.path.join(OUT, MOCK), TITLE)[0], f'{doc["version"]}판')
        return
    b = dk.safe_js(body(doc))
    check_body(b)
    open(BODY, "w", encoding="utf-8").write(b)
    print(f'[가상 투자자] 본문 {len(b.encode()) / 1024:.0f}KB · {doc["version"]}판')
    bad = preflight(doc, b)
    print("[가상 투자자] 발행 전 검사:", " / ".join(bad) or "통과")
    if not a.publish:
        return
    if bad:
        sys.exit("[가상 투자자] 올리지 않음")
    import publish_pages as PP
    sys.exit(0 if PP.publish_one(KEY, TITLE, BODY, os.path.join(HERE, "data"), "investors_") else 1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from dotenv import load_dotenv
    load_dotenv(os.path.join(EXP, "..", ".env"))
    main()
