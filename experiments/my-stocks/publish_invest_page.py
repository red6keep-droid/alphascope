"""모의투자 순위 고정 페이지 /p/invest.html 하나 만들기 · 고치기 (주소 끝 ?n=char-01 = 그 가상 투자자 한 명).

    python experiments/my-stocks/publish_invest_page.py --mock PUB   # 로컬 목업 output/mock_invest-live.html (PUB = bots_public.py 가 만든 폴더)
    python experiments/my-stocks/publish_invest_page.py --texts      # 투자법 · 투자자 소개 글을 고친 뒤 — 조각(mock-invest/texts/) 다시 만들기
    python experiments/my-stocks/publish_invest_page.py --dry        # 본문만 만들어 보기 (output/invest_page.html)
    python experiments/my-stocks/publish_invest_page.py              # Blogger 에 올리기 (처음 한 번 + 스크립트 · 디자인 · 인물 · 투자법 글을 고칠 때만)

본문 = page_kit.js(공용 조각) + candle_chart.js + hold_kit.js(보유 종목 화면 한 벌, MY 와 같은 것) + invest_open.js + 인물 이름 · 얼굴 · 디자인 값(window.NF_INV_K). 성적 · 투자자 소개 · 투자법 글은 본문에 없다 — 브라우저가 공개 브랜치 quick-bots 에서 읽는다.
"""
import argparse
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [HERE, EXP, os.path.join(EXP, "stock-radar"), os.path.join(EXP, "comments")]
import design_kit as dk  # noqa: E402
import mock_methods as WAY  # noqa: E402  — 투자법 소개 글
import publish_my_page as MYP  # noqa: E402  — MY 와 같은 디자인 조각 · 실제 스크립트 목업 쓰기

MP, MS = MYP.MY, MYP.MS

KEY, TITLE = "invest", "모의투자 순위"   # 주소 /p/invest.html
OUT = os.path.join(HERE, "output")
BODY = os.path.join(OUT, "invest_page.html")
MOCK, MOCK_PUB = "mock_invest-live.html", "invest-pub"
MOCK_TWO, TWO = "mock_invest-live-two.html", {"char-19": [["한국 종목", "char-25"], ["미국 종목", "char-19"]]}   # 목업에만 있는 예시 — 지금은 두 시장의 투자법이 다른 사람이 없다
IMG = MYP.IMG + "board/"
# 거래 이유 줄 숫자의 단위 — 기록의 값 이름 끝 글자로 찾는다
UNIT = [("일 평균 대비", "%"), ("거래일 지수 대비", "%p"), ("이익 전망 한 달 변화", "%"), ("분기 영업이익 증감", "%"), ("분기 순이익 증감", "%"), ("매출총이익 ÷ 자산", "%"),
        ("최고가 대비", "%"), ("최저가 대비", "%"), ("거래량 배수", "배"), ("그날 등락", "%"), ("자사주 매입 비율", "%"), ("흑자 분기", "번"), ("영업이익률", "%"), ("평소 하루 움직임", "%"),
        ("배당이 늘어난 햇수", "년"), ("배당수익률", "%"), ("순이익 성장률", "%"), ("주가수익비율", "배"), ("주가순자산비율", "배"), ("새 실적 나온 지", "거래일"), ("평균선 엇갈린 지", "거래일")]
RANK_TIP = (MP.WHO_TIP + "\n· 순위 : 처음 10억원에서 늘거나 줄어든 비율 순서입니다. 매일 장 마감 뒤 다시 매깁니다.\n· 최대 손실 : 그 기간 가장 높았던 날에서 가장 크게 하락한 폭입니다.\n"
            "· 한 종목 : 가장 큰 종목이 자산에서 차지한 비중입니다.")


BASIS_TIP = ("· 상승추세 : 종가가 200일 평균선보다 위에 있습니다.\n· 하락추세 : 종가가 200일 평균선보다 아래에 있습니다.\n· 수익률 : 평균 매수가 대비입니다. 수수료 · 세금은 `수익`에 따로 적습니다.\n"
             "· 미국 종목 : 금액은 환율로 원화로 바꾸고, 수익률은 달러 그대로 계산합니다.")
PAID_TIP = ("· 매매 수수료 : 매수 · 매도 금액의 한국 0.015% · 미국 0.25%\n· 환전 비용 : 바꾼 금액의 1%\n· 증권거래세 : 한국 주식 매도 금액의 0.20%\n"
            "· 미국 주식 양도세 : 한 해 동안 매도로 난 이익 · 손실을 원화로 더해 250만원을 뺀 뒤 22%(양도소득세 20% + 지방소득세 2%), 다음 해에 냅니다.")
DIV_TIP = "· 받은 배당 : 고른 기간에 받은 배당입니다. 한국 주식은 세금 15.4%, 미국 주식은 15%를 떼고 받습니다."
TEXTS = os.path.join(EXP, "mock-invest", "texts")   # 투자법 · 투자자 소개 글 조각(how/ · intro/) — 정산 뒤 공개 파일(bots_public.py)이 함께 싣는다
TEXT_CSS = re.sub(r"\.pc-text h2", ".pc-text [data-h2]", "".join(re.findall(r"^\.pc-(?:wrap|text|head|av|name|scene)[^\n]*\n", WAY.MP.CSS, re.M)) + WAY.CSS.replace("<style>", "").replace("</style>", "") + WAY.MCH.CSS)


def text_files(dst):
    """탭 안에 넣는 글 조각 — how/<투자법>.html = 투자법 소개(시장의 투자법들), intro/<사람>.html = 자기소개 페이지 글. h2 는 테마가 탭으로 옮기지 않게 다른 태그로.
    뺀 것: 투자법의 맨 위 그림 · 이 사람 자신을 소개하는 카드, 자기소개의 `모의투자` 자리(옆 탭에 있다)."""
    doc, people, urls = WAY.load("methods.json"), {p["id"]: p for p in WAY.load("personas.json")["people"]}, WAY.study_urls()
    bad = WAY.check_pairs(doc, list(people.values()))
    if bad:
        sys.exit("[모의투자] 투자법 글: " + " / ".join(bad))
    for d in ("how", "intro"):
        shutil.rmtree(os.path.join(dst, d), ignore_errors=True)
        os.makedirs(os.path.join(dst, d))

    def save(name, h, cut):
        h, n = re.subn(cut, "", h, flags=re.S)
        h = re.sub(r"^<section[^>]*>|</section>$", "", h.replace(WAY.RC.TABLE_JS, ""))   # 표 넘겨 보기 장치는 페이지에 한 번(body)
        h = h.replace("<h2 ", '<div role="heading" aria-level="2" data-h2 ').replace("</h2>", "</div>").replace("<img ", '<img loading="lazy" ')
        h = h.replace('src="personas/', f'src="{IMG}personas/').replace('src="avatars/', f'src="{IMG}avatars/')
        left = re.findall(r'(?:src|href)="(?!https://)[^"]{0,60}', h) + re.findall(r"<h[1-6]|<script|data:image|목업|pc-pick", h)
        if n != 1 or left:
            sys.exit(f"[모의투자] 글 조각 {name}: 뺀 자리 {n} · 남은 것 {left[:3]}")
        with open(os.path.join(dst, name + ".html"), "w", encoding="utf-8") as f:
            f.write(h)
    was, WAY.RC.IMG_BASE, seen = WAY.RC.IMG_BASE, MYP.IMG + "study/", {}
    for m in doc["methods"]:
        c = WAY.body_char(m)
        h = re.sub(r'<div class="pc-scene">.*?</div>', "", WAY.one(m, people[m["id"]], doc, urls, seen.get(c, 0)), flags=re.S)
        seen[c] = seen.get(c, 0) + 1
        save("how/" + m["id"], h, r'<div class="pm-h">(?:(?!<div class="pm-h">).)*?이 투자법을 쓰는 Newfact 가상 투자자</span></div><a class="pm-who".*?</a>')
    for p in people.values():
        save("intro/" + p["id"], WAY.MP.one_intro(p), r'<div class="pc-h">모의투자 성적</div><div class="pc-slot">.*?</div>')
    WAY.RC.IMG_BASE = was


def kit(mock, two=None):
    """화면 스크립트에 넘기는 값. two = 목업에서만: {사람 id: [(탭 이름, 투자법 id), …]} — 한국 · 미국 투자법이 다른 사람의 예시."""
    J = lambda f: json.load(open(os.path.join(EXP, "comments", f), encoding="utf-8"))  # noqa: E731
    doc = J("methods.json")
    way = {m["id"]: m for m in doc["methods"]}
    who = {p["id"]: {"n": p["name"], "a": p["avatar"], "m": way[p["id"]]["name"], "how": (two or {}).get(p["id"]) or [["", p["id"]]]} for p in J("personas.json")["people"]}
    small = f"font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};"
    pane = lambda i: f'<div data-inv="{i}"></div>'  # noqa: E731
    # data-lead = 테마 탭이 첫 탭으로 옮기는 머리의 시작(my_page.js 와 같음) — 없으면 성적 파일이 탭보다 먼저 올 때 카드가 탭 줄 위로 간다
    shell = ('<span data-lead="1" hidden></span><span data-title-back="%BACK%" data-title-back-label="순위" data-head-title="%NAME%" hidden></span>'
             + "".join(dk.section(n, pane(i), tab=n, one_line=True) for i, n in enumerate(("자산", "거래", "수익", "투자자 소개", "투자법"))))
    my, _ = MYP.kit(mock)
    more = (f'<button type="button" data-rk-more style="{dk.FOLD_IN_CARD}width:100%;border:0;border-top:1px solid #E2E8F0;background:none;font-family:inherit;">'
            f'<span>{MP.RANK_STEP}명 더 보기</span> {dk.ACC_CHEV}</button>')
    k = {**{x: my[x] for x in ("card", "dcard", "efold", "wcol", "tip", "foldCard", "fold", "fee", "tax", "feeTip", "mainInk")}, "icon": {"cal": my["icon"]["cal"]},   # hold_kit.js 가 쓰는 것 = MY 와 같은 값
         "basisTip": BASIS_TIP, "paidTip": PAID_TIP, "divTip": DIV_TIP, 
         "who": who, "unit": UNIT, "here": MOCK if mock else f"/p/{KEY}.html", "local": MOCK_PUB + "/" if mock else "",
         "face": MP.CM + "avatars/" if mock else IMG + "avatars/", "crown": MP.CROWN_BIG, "logo": dk.LOGO_BASE, "logoVer": dk.LOGO_VER,
         "up": dk.UP, "down": dk.DOWN, "note": dk.NOTE, "minus": "−", "small": small,
         "multi": dk.MULTI, "row": dk.MULTI_ROW, "sep": dk.MULTI_SEP, "h": dk.CHART_TITLE, "first": MP.RANK_FIRST, "step": MP.RANK_STEP, "more": more,
         "main": dk.CHART_MAIN, "badge": dk.BADGE_COLORS,
         "shell": shell,
         "rankTip": MP.tips_to_front(MP.foot_tip("매일 장 마감 뒤 갱신", RANK_TIP)), "whoTip": MP.tips_to_front(MP.foot_tip("매일 장 마감 뒤 갱신", MP.WHO_TIP)),
         "none": MS.empty_card("아직 거래가 없습니다", ""), "fail": MS.empty_card("지금은 불러오지 못했습니다", "")}
    k["none"], k["fail"] = (x if mock else x.replace("../../comments/output/", IMG) for x in (k["none"], k["fail"]))
    return k


def body(mock=False, two=None):
    js = {f: open(os.path.join(d, f), encoding="utf-8").read() for f, d in (("page_kit.js", EXP), ("candle_chart.js", EXP), ("hold_kit.js", HERE), ("invest_open.js", HERE))}
    data = json.dumps(kit(mock, two), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    rank_js = MP.RANK_JS.split("</script>")[0] + "</script>"   # `10명 더 보기` 장치만 — 뒤의 둘은 회원 순위(라벨 · 성적표 공개)용
    css = (MYP.SL.CSS + MYP.SL.WATCH_CSS + MP.CONTENT_CSS + MP.HOLD_CSS + MS.WEIGHT_CSS + MS.SWIPE_CSS + MS.SWIPE_JS   # MY 보유 종목과 같은 CSS
           + f"<style>[data-rk-g][hidden]{{display:none !important;}}#nf-inv details>summary::-webkit-details-marker{{display:none;}}#nf-inv details[open]>summary .acc-chev{{transform:rotate(180deg);}}#nf-inv details[data-fold]>summary .acc-chev{{transform:none;}}[data-my-who] img,[data-my-who] span{{vertical-align:middle;}}{TEXT_CSS}</style>")
    run = "\n".join(f"<script>\n{js[f]}\n</script>" for f in js)
    return f'{css}<span data-no-share="1" hidden></span>{dk.WRAP_OPEN}<div id="nf-inv"></div>{dk.WRAP_CLOSE}\n<script>\nwindow.NF_INV_K={data};\n</script>\n{run}\n{rank_js}{dk.TC_POP_JS}{WAY.RC.TABLE_JS}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--mock", metavar="PUB")
    ap.add_argument("--out", default=OUT, help="목업을 쓸 폴더")
    ap.add_argument("--texts", action="store_true", help="투자법 · 투자자 소개 글 조각(mock-invest/texts)만 다시 만들기 — 글을 고친 뒤")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.texts:
        text_files(TEXTS)
        print("[모의투자] 글 조각", {d: len(os.listdir(os.path.join(TEXTS, d))) for d in ("how", "intro")})
        return
    if a.mock:
        dst = os.path.join(a.out, MOCK_PUB)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(a.mock, dst)
        text_files(dst)
        path, _ = MYP.live_mock(body(True), os.path.join(a.out, MOCK), TITLE)
        MYP.live_mock(body(True, TWO), os.path.join(a.out, MOCK_TWO), TITLE)
        print("[모의투자] 목업", path)
        return
    b = dk.safe_js(body())
    if "../" in b:
        sys.exit("목업 그림 주소가 남음")
    open(BODY, "w", encoding="utf-8").write(b)
    print(f"[모의투자] 본문 {len(b.encode()) / 1024:.0f}KB")
    if a.dry:
        return
    import publish_pages as PP
    sys.exit(0 if PP.publish_one(KEY, TITLE, BODY, os.path.join(HERE, "data"), "invest_") else 1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from dotenv import load_dotenv
    load_dotenv(os.path.join(EXP, "..", ".env"))
    main()
