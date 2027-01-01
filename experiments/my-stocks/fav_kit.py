"""관심 투자자(invest_fav.js)에 넘기는 값 · 스크립트 한 벌 — 모의투자 · MY · 가상 투자자 소개 페이지가 함께 쓴다.

    tag(invest, my, face, local="", full=True, fix=None)  →  <script>window.NF_FAV_K=…</script><script>invest_fav.js</script>
      invest · my = 모의투자 · MY 페이지 주소, face = 얼굴 그림 폴더 주소, local = 목업에서만 공개 파일 폴더.
      full=False = 별만 쓰는 페이지(가상 투자자 소개) — 이름 · 얼굴 · 주소 · 거래 이유 단위만 넣는다. fix = 빈 화면 그림 주소를 실제 주소로 바꾸는 함수(MY 발행).
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, EXP, os.path.join(EXP, "stock-lists"), os.path.join(EXP, "stock-radar"), os.path.join(EXP, "mock-invest")) if p not in sys.path]
import design_kit as dk  # noqa: E402
from strategy import UNIT  # noqa: E402  — 거래 이유 줄의 숫자에 붙이는 단위 (이름 끝, 단위). 매수 이유 묶음(bots_why.py)과 같은 표

# 매수 이유 묶음(bots_why.blocks 의 id) → 소제목 앞 아이콘
WHY_ICON = {"why": "person", "cond": "gauge", "near": "range", "when": "calendar", "size": "scale", "after": "pie", "out": "trend_down", "st": "pulse", "past": "bars", "put": "won"}
PLUS = '<path d="M12 5v14M5 12h14"/>'


def kit(invest, my, face, local="", full=True):
    J = lambda f: json.load(open(os.path.join(EXP, "comments", f), encoding="utf-8"))  # noqa: E731
    doc = J("methods.json")
    way = {m["id"]: m for m in doc["methods"]}
    k = {"who": {p["id"]: {"n": p["name"], "a": p["avatar"], "m": way[p["id"]]["name"]} for p in J("personas.json")["people"]},
         "invest": invest, "my": my, "face": face, "local": local, "unit": UNIT, "minus": "−"}
    if not full:
        return k
    import mock_my_page as MY
    import mock_my_stocks as MS
    add = re.search(r"<a data-ms-add.*?</a>", MY.hold_foot(), re.S).group(0)   # `보유 자산 추가` 와 같은 꼴
    assert add.count('data-ms-add="1"') == add.count("보유 종목 추가") == 1, "추가 링크 꼴이 바뀜"
    k.update({
        "up": dk.UP, "down": dk.DOWN, "spec": {m["id"]: m["spec"] for m in doc["methods"]}, "specHeads": doc["spec_heads"],
        "small": f"font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};", "multi": dk.MULTI, "sep": dk.MULTI_SEP, "card": dk.CARD,
        "foldBtn": dk.FOLD_BTN, "foldBox": dk.fold_btn(), "foldChev": dk.ACC_CHEV, "iconBtn": MS.ICON_BTN, "trash": MS.icon_svg(MS.TRASH_GLYPH),
        "chev": MY.CHEV, "logo": dk.LOGO_BASE, "logoVer": dk.LOGO_VER, "ico": {"seen": dk.soft_icon("gauge"), "pick": dk.soft_icon("range"), "rule": dk.soft_icon("target"), **{k: dk.soft_icon(v) for k, v in WHY_ICON.items()}}, "dot": dk.dot_li("%T%", margin="0 0 8px"),
        "sw": {x: re.search(r"<button.*</button>", MY.set_sw("알림", "", x == "on"), re.S).group(0).replace("data-set-sw", 'data-fav-sw="%ID%"') for x in ("on", "off")},
        "addLink": add.replace('data-ms-add="1"', 'data-news-pop="fav-add" tabindex="0"').replace("보유 종목 추가", "관심 투자자 추가"),
        "none": MY.empty_screen("아직 담은 투자자가 없네요.<br>눈여겨보는 투자자를 담아 보세요!", "my_empty_fav", MY.orange_btn("관심 투자자 추가", PLUS, 'data-news-pop="fav-add" tabindex="0"'), center=True)})
    return k


def tag(invest, my, face, local="", full=True, fix=None):
    js = open(os.path.join(HERE, "invest_fav.js"), encoding="utf-8").read()
    k = kit(invest, my, face, local, full)
    if fix:   # 목업 그림 주소 → 실제 주소(빈 화면 그림)
        k["none"] = fix(k["none"])
    data = json.dumps(k, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    if "</script" in js:
        sys.exit("invest_fav.js 안에 </script — 본문이 끊긴다")
    return f"<script>\nwindow.NF_FAV_K={data};\n</script>\n<script>\n{js}\n</script>\n"
