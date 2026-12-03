"""주간 시황 — 주말 편 화면 목업 네 장(한국 돌아보기 · 한국 미리 보기 · 미국 돌아보기 · 미국 미리 보기).

    python experiments/market-commentary/mock_weekly.py [--src-dir <평일 묶음을 받아 둔 폴더>]

- 숫자 = build_weekly.build(11-28 토요일) — 11-23 ~ 27 주 실제 평일 묶음(공개 주소 또는 --src-dir).
- 글 = 그 주에 나간 평일 시황 글의 제목 · 첫 문단 사실로 블로그가 손으로 쓴 보기(수집기 글이 아님). 칸은 요청 57절 짜임.
- 그리기 = 평일 시황과 같은 story_render.render + 주간 구획(요일별 흐름 · 이번 주 일정 · 금요일 밤 미국장)을 덧붙임.
- 배너는 넣지 않는다(시황 배너는 미리 만든 그림 돌려 쓰기로 따로 정함). AI 0.
"""
import argparse
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(BASE, ".."))
import design_kit as dk  # noqa: E402
import build_weekly as BW  # noqa: E402
import story_render as SR  # noqa: E402

OUT = os.path.join(BASE, "output")
SAT = "2026-11-28"
BLOG = "https://www.newfact.app/"

# 그 주 평일 시황 글 제목(블로그 피드) — 요일별 흐름 줄에서 그날 글로 가는 이름. 운영에서는 발행기가 Blogger 에서 찾는다
DAY_TITLES = {
    "kr": {"2026-11-23": "미국 AI 투자 불안에 전 업종 약세, 코스피 3.31% 하락",
           "2026-11-24": "젠슨 황 엔비디아 복귀 훈풍에 코스피 5,000선 회복",
           "2026-11-25": "미국 기술주 급락과 반도체 약세에 코스피 5,000선 이탈",
           "2026-11-26": "한은 성장률 상향과 증안펀드 논의 속 코스피 0.29% 상승",
           "2026-11-27": "거버넌스 개혁 기대와 비반도체 온기에 양 지수 폭등 마감"},
    "us": {"2026-11-23": "젠슨 황 복귀에 반도체 급반등",   # 11-24 아침 편(피드 제목이 앞 글과 겹쳐 짧게 적음)
           "2026-11-24": "기술주 차익 매도와 수출 규제에 나스닥 1.49% 하락",
           "2026-11-25": "물가·관세 부담과 엔비디아 약세에도 장 후반 매수에 혼조 마감",
           "2026-11-27": "AI 심리 회복과 블랙프라이데이 호조에 나스닥 2.33% 상승"},
}

KR_REVIEW = {
    "date": "2026-11-28", "slot": "pm", "kind": "week-review",
    "title": "하루씩 엇갈린 급등락 끝에 코스닥 한 주 10% 가까이 상승",
    "overview": "코스피는 하루 걸러 6%대 급등과 급락을 오간 끝에 **지난주보다 조금 높은 자리에서 한 주를 마쳤고, 코스닥은 10% 가까이 올랐습니다**. 주 초반에는 ==미국 AI 투자를 둘러싼 불안과 엔비디아 소식==이 지수를 흔들었고, 주 후반에는 ==증시안정펀드 논의와 거버넌스 개혁 기대==가 반도체 밖 업종으로 매수세를 넓혔습니다. 다만 외국인은 목요일까지 코스피에서 1조 6천억 원 넘게 팔아, 이번 반등이 외국인 매수로 이어질지가 다음 주에 남은 물음입니다.",
    "drivers": [
        {"heading": "엔비디아에 따라 하루씩 뒤집힌 반도체",
         "body": "월요일 미국 AI 투자 불안에 3% 넘게 밀린 코스피는 화요일 **젠슨 황의 엔비디아 복귀 소식에 6.32% 뛰어 5,000선을 되찾았습니다**. 그러나 하루 만인 수요일, 간밤 미국 기술주 급락과 관세 우려가 겹치자 ==삼성전자와 SK하이닉스에 몰린 외국인 매도==가 다시 지수를 6% 넘게 끌어내렸습니다. 반도체 두 종목이 지수의 큰 몫을 차지하는 만큼, 미국 기술주 흐름에 한국 지수가 그대로 흔들리는 한 주였습니다."},
        {"heading": "증안펀드와 거버넌스 개혁 기대",
         "body": "반도체가 지수를 흔드는 사이, 주 후반 시장을 돌려세운 것은 정책이었습니다. 목요일 **한국은행이 내년 성장률 전망을 올리고 증시안정펀드 논의가 나오자** 지수는 하루 만에 반등했고, 금요일에는 ==주주 가치 제고와 거버넌스 개혁 기대==가 더해지며 코스닥이 8% 넘게 올랐습니다. 다만 펀드의 규모와 집행 시점은 아직 정해지지 않아, 기대가 실제 매수로 이어지는지는 다음 주에 확인할 일입니다."},
    ],
    "takeaway": "주간으로는 헬스케어와 소재 · 산업재가 크게 올랐고, 부동산만 한 주 내내 밀렸습니다.",
    "tail": {"heading": "금요일 밤 미국장",
             "body": "추수감사절 연휴 뒤 반나절만 열린 금요일 뉴욕 증시는 **11개 업종이 모두 오르며 나스닥이 2.33% 상승**했습니다. ==AI 투자 심리 회복과 블랙프라이데이 소비 호조==가 이유로 꼽혔고, 한 주로는 S&P 500 이 5.60% 올랐습니다. 다음 주 한국장은 이 반등을 안고 출발합니다."},
}

KR_PREVIEW = {
    "date": "2026-11-29", "slot": "pm", "kind": "week-preview",
    "title": "11월 수출과 미국 고용보고서, 반등이 이어질지 가를 한 주",
    "overview": "지난주 코스피는 급등락 끝에 4,915선에서, 코스닥은 한 주 10% 가까이 오른 채 마쳤습니다. 이번 주에는 **화요일 11월 수출입 동향과 금요일 밤 미국 고용보고서**가 가장 큰 일정입니다. ==반도체 수출이 숫자로 버텨 주는지, 미국 금리 경로가 흔들리는지==가 지난주 반등의 다음 걸음을 가를 갈림길입니다.",
    "drivers": [
        {"heading": "화요일 11월 수출입 동향",
         "body": "화요일 아침 9시 산업통상자원부가 **11월 수출입 동향**을 발표합니다. 지난주 지수를 하루씩 뒤집은 것이 반도체였던 만큼, ==반도체 수출이 전년보다 얼마나 늘었는지==가 삼성전자 · SK하이닉스 흐름의 첫 확인이 됩니다. 수출이 버티면 외국인 매도가 잦아들지, 미국 기술주에 계속 끌려다닐지가 함께 갈립니다."},
        {"heading": "금요일 밤 미국 고용보고서",
         "body": "금요일 밤 10시 30분에는 미국 11월 **고용보고서**가 나옵니다. 12월 9일 FOMC 를 앞둔 마지막 큰 지표라 ==고용이 강하면 금리 인하 기대가 줄고, 약하면 경기 걱정이 커지는== 양쪽 해석이 모두 열려 있습니다. 한국장에는 다음 주 월요일 첫 반응으로 이어집니다."},
        {"heading": "증안펀드 집행과 외국인 수급",
         "body": "지난주 후반 반등을 부른 **증시안정펀드는 규모와 시점이 아직 정해지지 않았습니다**. 외국인은 목요일까지 코스피에서 1조 6천억 원 넘게 팔았고, ==펀드 집행이 외국인 매도를 받아낼 만큼 빠르고 큰지==가 이번 주 수급을 가를 일입니다."},
    ],
}

US_REVIEW = {
    "date": "2026-11-29", "slot": "am", "kind": "week-review",
    "title": "젠슨 황 복귀로 시작해 블랙프라이데이로 끝난 반등의 한 주",
    "overview": "지난주 나스닥이 5% 넘게 급락한 뒤 맞은 이번 주, **뉴욕 증시는 S&P 500 이 5.60% 오르며 한 주 만에 낙폭을 거의 되찾았습니다**. 월요일 ==젠슨 황의 엔비디아 복귀==가 반도체를 끌어올렸고, 추수감사절 뒤 금요일에는 ==블랙프라이데이 소비 호조==가 11개 업종을 모두 밀어 올렸습니다. 다만 화요일 · 수요일에는 수출 규제와 물가 · 관세 부담에 기술주가 밀려, 반등의 힘이 AI 한 축에 기대고 있다는 점이 다음 주에 남았습니다.",
    "drivers": [
        {"heading": "엔비디아 리더십과 반도체",
         "body": "월요일 **젠슨 황의 엔비디아 복귀 소식에 S&P 500 이 4.61% 뛰었습니다**. 그러나 화요일에는 ==기술주 차익 매도와 대중국 수출 규제==가 겹쳐 나스닥이 1.49% 밀렸고, 수요일에도 엔비디아 약세가 이어졌습니다. 반도체가 지수를 끌어올리고 다시 끌어내린, 한 종목의 소식에 크게 흔들린 한 주였습니다."},
        {"heading": "물가 · 관세 부담과 연휴 소비",
         "body": "기술주가 흔들리는 사이, 시장의 다른 축은 소비였습니다. 수요일에는 ==물가와 관세 부담==에 장중 크게 밀렸다가 장 후반 매수로 혼조 마감했고, 금요일에는 **블랙프라이데이 소비 호조가 확인되며 11개 업종이 모두 올랐습니다**. 연휴 소비가 버텨 준 만큼, 다음 주 고용 지표가 이 흐름을 이어 줄지가 관건입니다."},
    ],
    "takeaway": "한 주 동안 소재 · 기술 · 커뮤니케이션이 크게 올랐고, 에너지와 필수소비재는 오름폭이 가장 작았습니다.",
}

US_PREVIEW = {
    "date": "2026-11-30", "slot": "am", "kind": "week-preview",
    "title": "12월 FOMC 앞 마지막 고용보고서가 나오는 한 주",
    "overview": "지난주 S&P 500 은 5.60% 오르며 그 전 주 급락을 대부분 되찾았습니다. 이번 주에는 **목요일 실업수당 청구와 금요일 11월 고용보고서**가 나옵니다. ==12월 9일 FOMC 를 앞두고 금리 경로를 가를 마지막 큰 지표==라, 반등이 이어질지는 이 숫자에 달려 있습니다.",
    "drivers": [
        {"heading": "금요일 11월 고용보고서",
         "body": "금요일 오전 8시 30분(한국 시각 밤 10시 30분)에 **11월 고용보고서**가 나옵니다. ==고용이 강하면 금리 인하 기대가 줄고, 약하면 경기 걱정이 커지는== 양쪽 해석이 모두 열려 있습니다. 지난주 반등이 AI 와 연휴 소비에 기댄 만큼, 이 숫자가 소비의 바탕을 확인해 줄지가 갈림길입니다."},
        {"heading": "엔비디아와 반도체 규제",
         "body": "지난주 지수를 위아래로 흔든 것은 **엔비디아와 대중국 수출 규제**였습니다. 이번 주에도 ==규제 세부 내용과 엔비디아 경영 소식==이 나오면 반도체가 다시 지수를 끌고 갈 수 있습니다."},
    ],
}


def week_brief(b):
    """주간 묶음 → render 가 읽는 묶음 꼴(지수 = 주간 등락 · 업종 = 주간 등락 · 종목 없음)."""
    w = b["week"]
    return {"trade_date": w["to"], "close": {"indices": [{"name": i["name"], "close": i["close"], "chg_pct": i["chg_pct"]} for i in w["indices"]],
                                             "sectors": [] if b["kind"] == "week-preview" else w["sectors"], "movers": []}}


def caption(text):
    """지수 칸 위 작은 회색 줄 — 무엇과 견준 숫자인지(헌법 제1조)."""
    return f'<p style="margin:0 0 6px;padding:0 0 0 {dk.ALIGN_PX}px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:#6B7280;">{text}</p>'


def md(iso):
    m, d = SR.md(iso)
    return f"{m}.{d:02d}"


def section(title, inner, icon, color):
    return SR.tinted(SR.iconed(dk.section(title, inner, line=False), dk.solid_icon(icon, color)), color).replace(
        f"margin:{SR.H2_TOP}px 0 11px;", f"margin:{SR.BIG_TOP}px 0 11px;", 1)


def days_card(b, market):
    """요일별 흐름 — 줄마다 `요일 날짜` + 그날 글 제목(그날 글로) │ 대표 지수 등락. 휴장일은 회색 한 줄."""
    first = b["week"]["indices"][0]["name"] if b["week"]["indices"] else ""
    rows, by = [], {x["date"]: x for x in b["week"]["days"]}
    mon = BW._day(b["week"]["from"])
    for i in range(5):
        d = (mon + BW.datetime.timedelta(days=i)).isoformat()
        x = by.get(d)
        wd = BW.WD[i]
        if not x:
            rows.append((f'<b style="color:#111;">{wd}</b> <span style="color:#6B7280;">{md(d)}</span>',
                         '<span style="color:#6B7280;">휴장</span>', "", 70))
            continue
        cp = next((i2["chg_pct"] for i2 in x["indices"] if i2["name"] == first), None)
        t = DAY_TITLES[market].get(d, "")
        name = (f'<b style="color:#111;">{wd}</b> <span style="color:#6B7280;">{md(d)}</span>'
                + (f'<span style="display:block;margin-top:2px;font-weight:400;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:#374151;white-space:normal;">{dk.esc(t)}</span>' if t else ""))
        rows.append((name, f'<span style="font-size:16px;">{SR.chg(cp)}</span>' if cp is not None else "", "", 70))
    pad = dk.SEP_GAP - 5 - 1
    return caption(f"{dk.esc(first)} 하루 등락 · 줄을 누르면 그날 시황") + dk.ccard(rows, pad=pad)


def events_card(items):
    """이번 주 일정 — 줄마다 왼쪽 = `요일 날짜` 작은 회색 + 무엇(굵게) │ 오른쪽 = 한국 시각. 한국 · 미국이 섞이면 무엇 앞에 나라."""
    both = len({x["market"] for x in items}) > 1
    rows = []
    for x in items:
        flag = (("한국 " if x["market"] == "KR" else "미국 ") if both and not x["what"].startswith(("한국", "미국")) else "")
        name = (f'<span style="display:block;font-weight:400;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:#6B7280;">{x["weekday"]}요일 {md(x["day"])}</span>'
                f'<span style="display:block;margin-top:2px;color:#111;white-space:normal;">{dk.esc(flag + x["what"])}</span>')
        rows.append((name, f'<span style="font-size:15px;color:#111;">{dk.esc(x["time"])}</span>', "", 75))
    pad = dk.SEP_GAP - 5 - 1
    return caption("시각은 한국 시각") + dk.ccard(rows, pad=pad)


def tail_section(t, us_last, color):
    idx = SR.index_row(us_last["indices"])
    body = SR.para(SR.who(SR.emph(SR.directional(dk.tint(dk.esc(t["body"]))), True, color)))
    return section(t["heading"], caption(f'{md(us_last["trade_date"])} 미국 종가') + idx + body, "clock", "#6B7280")


def page(col, b, market, mood):
    br = week_brief(b)
    _, html, _ = SR.render(dict(col, sectors=[], points=[]), br, lists_live=False, mood_base=mood)
    w = b["week"]
    basis_old = f'{md(w["to"])} {"미국" if col["slot"] == "am" else "한국"} 종가'
    review = col["kind"] == "week-review"
    html = html.replace(f">{basis_old}<", f'>{md(w["from"])} ~ {md(w["to"])} {"미국" if market == "us" else "한국"} 한 주<', 1)
    th = SR.MOOD_THEME[SR.mood_of(br["close"]["indices"]) or "flat"]
    # 지수 칸 위 = 무엇과 견준 숫자인지
    cap = caption("지난주 금요일 종가 대비 한 주 등락" if review else "지난주 한 주 등락(그 전 주 금요일 종가 대비)")
    html = html.replace('<div data-cards="1"', cap + '<div data-cards="1"', 1)
    if review:
        html = html.replace(">장을 움직인 변수<", ">한 주를 움직인 변수<", 1)
        html = html.replace(">업종과 주요 종목<", ">한 주 업종 흐름<", 1)
        days = section("요일별 흐름", days_card(b, market), "calendar", th["solid"])
        k = html.find('<div data-related')
        extra = days + (tail_section(col["tail"], b["us_last"], th["ink"]) if col.get("tail") and b.get("us_last") else "")
        html = html[:k] + dk.fix_colons(extra) + html[k:]
    else:
        html = html.replace(">장을 움직인 변수<", ">이번 주 볼 것<", 1)
        ev = section("이번 주 일정", events_card(b["next_week"]["items"]), "calendar", th["solid"])
        k = html.find('</p></div>', html.find('data-lead="1"')) + len('</p></div>')   # 한눈에 보기 카드 바로 뒤
        html = html[:k] + dk.fix_colons(ev) + html[k:]
    return html


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src-dir")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    bundles = {name: b for name, b in BW.build(BW._day(SAT), a.src_dir)}
    import shutil
    shutil.copytree(os.path.join(BASE, "static", "mood"), os.path.join(OUT, "story-mock", "mood"), dirs_exist_ok=True)
    mood = "story-mock/mood/"
    jobs = [("mock_weekly_kr_review.html", KR_REVIEW, "2026-11-28-pm.json", "kr", mood, "한국 지난 한 주"),
            ("mock_weekly_kr_preview.html", KR_PREVIEW, "2026-11-29-pm.json", "kr", None, "한국 다음 한 주"),
            ("mock_weekly_us_review.html", US_REVIEW, "2026-11-29-am.json", "us", mood, "미국 지난 한 주"),
            ("mock_weekly_us_preview.html", US_PREVIEW, "2026-11-30-am.json", "us", None, "미국 이번 주")]
    for fn, col, bn, market, md_, what in jobs:
        html = page(col, bundles[bn], market, md_)
        m, d = SR.md(col["date"])
        # 화면 제목 줄 = `11.28 주간 시황 · 한국 지난 한 주` — 같은 날 두 편(일요일 한국 · 미국)이 제목으로 갈리게
        print(dk.write_mock(html, os.path.join(OUT, fn), f"{m}.{d:02d} 주간 시황 · {what}") or "index.html 없음")


if __name__ == "__main__":
    main()
