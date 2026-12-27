"""모의투자 순위 고정 페이지 /p/invest.html 하나 만들기 · 고치기 (주소 끝 ?n=char-01 = 그 가상 투자자 한 명).

    python experiments/my-stocks/publish_invest_page.py --mock PUB   # 로컬 목업 output/mock_invest-live.html (PUB = bots_public.py 가 만든 폴더)
    python experiments/my-stocks/publish_invest_page.py --dry        # 본문만 만들어 보기 (output/invest_page.html)
    python experiments/my-stocks/publish_invest_page.py              # Blogger 에 올리기 (처음 한 번 + 스크립트 · 디자인 · 인물 · 투자법 글을 고칠 때만)

본문 = page_kit.js(공용 조각) + invest_open.js + 인물 이름 · 얼굴 · 투자법 글(personas.json · methods.json) · 디자인 값(window.NF_INV_K). 성적은 본문에 없다 — 브라우저가 공개 브랜치 quick-bots 에서 읽는다.
"""
import argparse
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [HERE, EXP, os.path.join(EXP, "stock-radar")]
import design_kit as dk  # noqa: E402
import publish_my_page as MYP  # noqa: E402  — 실제 스크립트 목업 쓰기

MP, MS = MYP.MY, MYP.MS
sys.path.insert(0, os.path.join(EXP, "comments"))
from char_intro import CROWN_BIG  # noqa: E402

KEY, TITLE = "invest", "모의투자 순위"   # 주소 /p/invest.html
OUT = os.path.join(HERE, "output")
BODY = os.path.join(OUT, "invest_page.html")
MOCK, MOCK_PUB = "mock_invest-live.html", "invest-pub"
IMG = MYP.IMG + "board/"
# 거래 이유 줄 숫자의 단위 — 기록의 값 이름 끝 글자로 찾는다
UNIT = [("일 평균 대비", "%"), ("거래일 지수 대비", "%p"), ("이익 전망 한 달 변화", "%"), ("분기 영업이익 증감", "%"), ("분기 순이익 증감", "%"), ("매출총이익 ÷ 자산", "%"),
        ("최고가 대비", "%"), ("최저가 대비", "%"), ("거래량 배수", "배"), ("그날 등락", "%"), ("자사주 매입 비율", "%"), ("흑자 분기", "번"), ("영업이익률", "%"), ("평소 하루 움직임", "%"),
        ("배당이 늘어난 햇수", "년"), ("배당수익률", "%"), ("순이익 성장률", "%"), ("주가수익비율", "배"), ("주가순자산비율", "배"), ("새 실적 나온 지", "거래일"), ("평균선 엇갈린 지", "거래일")]
WHO_TIP = "· Newfact 가상 투자자 : 가상의 인물입니다. 정해 둔 투자법대로 가상의 10억원으로 매매하며, 실제 계좌나 거래가 아닙니다."
RANK_TIP = (WHO_TIP + "\n· 순위 : 처음 10억원에서 늘거나 줄어든 비율 순서입니다. 매일 장 마감 뒤 다시 매깁니다.\n· 최대 손실 : 그 기간 가장 높았던 날에서 가장 크게 하락한 폭입니다.\n"
            "· 한 종목 : 가장 큰 종목이 자산에서 차지한 비중입니다.")


def kit(mock):
    J = lambda f: json.load(open(os.path.join(EXP, "comments", f), encoding="utf-8"))  # noqa: E731
    doc = J("methods.json")
    way = {m["id"]: m for m in doc["methods"]}
    who = {p["id"]: {"n": p["name"], "a": p["avatar"], "m": way[p["id"]]["name"], "one": way[p["id"]]["one"], "spec": way[p["id"]]["spec"]} for p in J("personas.json")["people"]}
    small = f"font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};"
    pane = lambda i: f'<div data-inv="{i}"></div>'  # noqa: E731
    # data-lead = 테마 탭이 첫 탭으로 옮기는 머리의 시작(my_page.js 와 같음) — 없으면 성적 파일이 탭보다 먼저 올 때 카드가 이름 줄 앞으로 간다
    shell = ('<span data-lead="1" hidden></span><span data-title-back="%BACK%" data-title-back-label="순위" data-head-title="%NAME%" hidden></span>'
             + dk.section("자산", "%HEAD%" + pane(0), tab="자산", one_line=True) + dk.section("거래", pane(1), tab="거래", one_line=True)
             + dk.section("투자법", "%HOW%", tab="투자법", one_line=True))
    more = (f'<button type="button" data-rk-more style="{dk.FOLD_IN_CARD}width:100%;border:0;border-top:1px solid #E2E8F0;background:none;font-family:inherit;">'
            f'<span>{MP.RANK_STEP}명 더 보기</span> {dk.ACC_CHEV}</button>')
    k = {"who": who, "heads": doc["spec_heads"], "unit": UNIT, "here": MOCK if mock else f"/p/{KEY}.html", "local": MOCK_PUB + "/" if mock else "",
         "face": MP.CM + "avatars/" if mock else IMG + "avatars/", "crown": CROWN_BIG, "logo": dk.LOGO_BASE, "logoVer": dk.LOGO_VER,
         "up": dk.UP, "down": dk.DOWN, "note": dk.NOTE, "minus": "−", "small": small,
         "multi": dk.MULTI, "row": dk.MULTI_ROW, "sep": dk.MULTI_SEP, "h": dk.CHART_TITLE, "tradePad": dk.SEP_GAP - dk.VP - 1, "first": MP.RANK_FIRST, "step": MP.RANK_STEP, "more": more,
         "main": dk.CHART_MAIN, "cmp": [dk.CHART_CMP_LINE, dk.CHART_CMP_LINE], "badge": dk.BADGE_COLORS,
         "tag": {x: MP.rec_tag(x) for x in ("매수", "매도")}, "fold": dk.fold_card("%A%", "%B%", "%L%"), "shell": shell,
         "rankTip": MP.tips_to_front(MP.foot_tip("매일 장 마감 뒤 갱신", RANK_TIP)), "whoTip": MP.tips_to_front(MP.foot_tip("매일 장 마감 뒤 갱신", WHO_TIP)),
         "none": MS.empty_card("아직 거래가 없습니다", ""), "fail": MS.empty_card("지금은 불러오지 못했습니다", "")}
    k["none"], k["fail"] = (x if mock else x.replace("../../comments/output/", IMG) for x in (k["none"], k["fail"]))
    return k


def body(mock=False):
    js, kit_js = (open(os.path.join(d, f), encoding="utf-8").read() for d, f in ((HERE, "invest_open.js"), (EXP, "page_kit.js")))
    data = json.dumps(kit(mock), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    rank_js = MP.RANK_JS.split("</script>")[0] + "</script>"   # `10명 더 보기` 장치만 — 뒤의 둘은 회원 순위(라벨 · 성적표 공개)용
    css = "<style>[data-rk-g][hidden]{display:none !important;}#nf-inv details[data-fold]>summary::-webkit-details-marker{display:none;}</style>"
    return f'{css}<span data-no-share="1" hidden></span>{dk.WRAP_OPEN}<div id="nf-inv"></div>{dk.WRAP_CLOSE}\n<script>\nwindow.NF_INV_K={data};\n</script>\n<script>\n{kit_js}\n</script>\n<script>\n{js}\n</script>\n{rank_js}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--mock", metavar="PUB")
    ap.add_argument("--out", default=OUT, help="목업을 쓸 폴더")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.mock:
        dst = os.path.join(a.out, MOCK_PUB)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(a.mock, dst)
        path, _ = MYP.live_mock(body(True), os.path.join(a.out, MOCK), TITLE)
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
