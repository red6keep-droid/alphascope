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
sys.path.insert(0, os.path.join(BASE, "..", "daily-report"))
import cards as C  # noqa: E402 — 세로 막대 그래프(col_chart · chart_card)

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
    "title": "급등락 끝에 제자리로 돌아온 코스피, 매수세는 반도체 밖으로 옮겨간 한 주",
    "overview": "코스피는 하루 6%대 급등과 급락을 오간 끝에 **지난주 금요일과 거의 같은 자리에서 한 주를 마쳤습니다**. 그런데 같은 한 주 동안 코스닥은 10% 가까이 올랐습니다. ==반도체 대형주가 제자리로 돌아오는 동안 매수세가 2차전지와 바이오로 옮겨간 것==이 두 지수를 갈랐습니다. 다만 외국인은 목요일까지 코스피에서 1조 6천억 원 넘게 팔아, 주 후반 반등은 외국인 매수보다 정책 기대가 받친 반등이었습니다.",
    # 주 초의 생각 → 한 주 뒤 결과: 그 주 평일 시황 글에 실린 시각(누가 · 무엇을)을 주말 숫자와 맞대어 본다. 평일 글 문장을 옮기지 않는다
    "thoughts": [   # verdict = 맞음 · 빗나감 · 지켜볼 일, line = 한 줄 결론
        {"when": "11월 23일 월요일", "said": "증시안정펀드 준비 소식이 나오자 유진투자증권 상무는 정부가 움직였다는 점에서 바닥이 가깝다는 신호로 봤습니다. 펀드 규모가 작아 효과가 낮다는 우려도 함께 나왔습니다.",
         "verdict": "지켜볼 일", "line": "금요일 종가는 월요일보다 높지만, 바닥인지는 아직 확인되지 않았습니다.",
         "result": "코스피는 수요일 4,697.51까지 한 번 더 밀린 뒤 **금요일 4,915.68로 마쳐 월요일 종가보다 4.40% 높았습니다**. 반등의 계기도 증시안정펀드 확대 논의였습니다. 다만 펀드는 아직 가동되지 않았고 외국인은 목요일까지 1조 6,404억 원을 순매도해, ==바닥 여부는 기대가 아닌 실제 자금으로 확인할 일==로 남았습니다."},
        {"when": "11월 24일 화요일", "said": "젠슨 황 복귀 소식에 코스피가 6.32% 뛴 날, iM증권 이사와 SK증권 차장은 수급에 따른 급반등이라며 V자 반등보다 눌림목을 먼저 확인해야 한다고 봤습니다.",
         "verdict": "맞음", "line": "급반등은 하루 만에 꺾였고, 금요일 종가도 화요일보다 낮았습니다.",
         "result": "하루 뒤 수요일 **코스피는 6.16% 내려 화요일 오름폭을 거의 그대로 내줬습니다**. 삼성전자가 10.19%, SK하이닉스가 11.57% 내렸습니다. 금요일 반등 뒤에도 코스피 종가는 화요일보다 1.80% 낮았습니다."},
        {"when": "11월 24일 화요일", "said": "반도체에서 시작한 매수세가 로봇과 자동차로 번지며 현대차가 11.11% 급등했고, 한국투자증권 애널리스트는 로봇 사업 가치가 부각되고 있다고 분석했습니다.",
         "verdict": "빗나감", "line": "매수세는 자동차에 머물지 않고 2차전지와 바이오로 옮겨갔습니다.",
         "result": "현대차는 목요일 3.90% 내리는 등 뒤로 밀려 한 주 오름폭이 6.34%로 줄었습니다. **주 후반 매수세가 실제로 옮겨간 곳은 2차전지와 바이오**였습니다. 삼성SDI가 한 주 13.30%, 에코프로가 12.89% 올랐고, 헬스케어는 13.87% 올라 업종 가운데 가장 크게 올랐습니다."},
    ],
    "drivers": [
        {"heading": "코스피는 제자리, 코스닥은 10% 가까이 오른 까닭",
         "body": "두 지수의 차이는 반도체에서 나왔습니다. 수요일 하루 10% 넘게 내렸던 **삼성전자는 한 주로 보면 0.84% 내렸고, SK하이닉스는 2.55% 올랐습니다**. @@CHART0@@하루하루는 크게 흔들렸지만 한 주를 합치면 거의 제자리입니다. 반면 삼성SDI · 에코프로 · LG전자는 한 주 11 ~ 13% 올랐고, 헬스케어 업종도 13.87% 올랐습니다. ==코스피는 반도체 두 종목의 몫이 커서 지수가 묶였고, 2차전지와 바이오의 몫이 큰 코스닥은 그대로 올랐습니다==. 하루씩 보면 반도체 급등락이 전부였던 한 주가, 합쳐 보면 반도체 밖으로 돈이 옮겨간 한 주였습니다."},
        {"heading": "외국인이 판 한 주에 지수가 오른 까닭",
         "body": "외국인은 월요일부터 목요일까지 **코스피에서 1조 6,404억 원을 순매도**했고, 수요일 하루에만 1조 9,068억 원을 팔았습니다. @@CHART1@@20거래일 누적 순매도는 지난주 금요일 14조 8천억 원에서 목요일 17조 5천억 원으로 불어났고, 원/달러 환율도 한 주 사이 11.9원 올랐습니다. 그런데도 지수가 오른 배경으로는 ==증시안정펀드 확대 논의와 거버넌스 개혁 기대==가 꼽혔습니다. 한편 목요일 한국은행은 기준금리를 3.25%로 올리고 추가 인상 가능성도 열어 두었습니다. 외국인 매도와 금리 부담은 그대로인 채 기대가 먼저 움직인 반등이어서, 다음 주에는 외국인 매도가 줄어드는지가 먼저 확인할 숫자입니다."},
    ],
    "takeaway": "주간 업종은 헬스케어와 소재 · 산업재가 크게 올랐고, 부동산만 내렸습니다.",
    # Newfact 기록으로 본 한 주 — 건수 나열이 아니라 경향(지난주 → 이번 주 · 주 초 → 주말). 값 = issue_state_log.json history · 증시 전망 페이지 Timeline(11-23 ~ 27) 실제 기록
    "records": {
        "issues": [
            ("관세", "방향 미정", "강화 쪽", "지난주에는 어느 쪽인지 정해지지 않았지만, 수요일부터 기사가 14건에서 81건으로 늘며 강화 쪽으로 기울었습니다. 금요일 주식 시장 반응은 평소 범위로 돌아왔습니다."),
            ("반도체 수출 통제", "강화 쪽", "강화 쪽 · 잠잠", "지난주 내내 미국 반도체가 강화 방향으로 움직였고 화 · 수요일까지 이어졌습니다. 금요일에는 기사도 시장 반응도 잦아들었지만, 방향이 완화 쪽으로 바뀐 것은 아닙니다."),
            ("이란 전쟁", "조용함", "조용함", "두 주째 시장 반응이 평소 범위입니다. 기사 수도 87건에서 43건으로 줄었습니다."),
        ],
        "forecasts": [
            ("알테오젠 급락, 반등할까 더 빠질까?", "하락 지속 조짐", "지켜보는 중", "화요일에는 급락 뒤 8.5%p 더 빠져 하락 지속 쪽으로 기울었지만, 주 후반 바이오 반등으로 금요일에는 급락 뒤 1.9%p 빠진 자리까지 돌아왔습니다. 어느 쪽으로도 기울지 않은 채 다음 주로 넘어갑니다."),
            ("기아 급락, 반등할까 더 빠질까?", "지켜보는 중", "지켜보는 중", "수 · 목요일에는 급락 폭의 절반 가까이 회복해 반등 쪽으로 기울었지만, 금요일에 다시 밀렸습니다. 1.5%p 더 회복하면 반등으로 판정됩니다."),
        ],
    },
    # 요일별 흐름 — 그날 지수를 움직인 까닭 한 문장(그 주 평일 글에서)
    "day_notes": {"2026-11-23": "미국 AI 투자 불안에 전 업종이 내렸습니다. 외국인 순매도가 7거래일째 이어졌습니다.",
                  "2026-11-24": "젠슨 황의 엔비디아 복귀 소식에 반도체와 자동차가 급등해 5,000선을 되찾았습니다.",
                  "2026-11-25": "간밤 엔비디아 급락과 관세 우려에 삼성전자 · SK하이닉스가 10% 넘게 내렸습니다.",
                  "2026-11-26": "한국은행의 성장률 전망 상향과 증시안정펀드 확대 검토에 소폭 반등했습니다.",
                  "2026-11-27": "거버넌스 개혁 기대에 2차전지와 바이오로 매수세가 번지며 코스닥이 8.13% 올랐습니다."},
    # 한 주 분석 그래프 재료 — 평일 묶음 실제 값(하루 등락 %, 월 ~ 금 · 외국인 순매수 억원 월 ~ 목)
    "charts": {"cum": [("삼성SDI", [-0.25, 13.64, -7.67, 0.0, 8.25]), ("삼성전자", [-1.37, 6.7, -10.19, 0.35, 4.55]), ("코스피", [-3.31, 6.32, -6.16, 0.29, 4.34])],
               "foreign": [("월", -2395), ("화", 6144), ("수", -19068), ("목", -1085)]},
    "next": ["외국인 수급 — 목요일까지 이어진 순매도가 줄어드는지",
             "증시안정펀드 — 규모와 가동 시점이 정해지는지",
             "화요일 11월 수출입 동향 — 반도체 수출이 숫자로 버텨 주는지",
             "관세 — 한 주 사이 기사가 크게 늘어난 이슈가 수출 업종으로 이어지는지"],
    "tail": {"heading": "금요일 밤 미국장",
             "body": "추수감사절 연휴 뒤 반나절만 열린 금요일 뉴욕 증시는 **11개 업종이 모두 오르며 나스닥이 2.33% 상승**했습니다. ==AI 투자 심리 회복과 블랙프라이데이 소비 호조==가 이유로 꼽혔고, 한 주로는 S&P 500 이 5.60% 올랐습니다. 다음 주 한국장은 미국장의 반등을 안고 출발합니다."},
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


def rich(text, color):
    return SR.who(SR.emph(SR.directional(dk.tint(dk.esc(text))), True, color))


VERDICT = {"맞음": ("#047857", "#ECFDF5"), "빗나감": ("#4B5563", "#F3F4F6"), "지켜볼 일": ("#B45309", "#FFFBEB")}


def chip(text, ink="#4B5563", bg="#F3F4F6", bold=False):
    return (f'<span style="display:inline-block;padding:2px 9px;border-radius:6px;background:{bg};color:{ink};font-size:{dk.TINY};line-height:{dk.LH_TINY};'
            f'font-weight:{700 if bold else 400};white-space:nowrap;">{dk.esc(text)}</span>')


def thoughts_card(items, color):
    """전문가 의견, 맞았을까 — 위 = `전문가 의견` + 오른쪽 날짜 · 요일, 아래 = 판정 이름표 + `결과` → 다음 줄 한 줄 결론 → 풀이."""
    out = []
    tag = f"font-size:{dk.TINY};line-height:{dk.LH_TINY};"
    txt = f"display:block;margin-top:4px;font-size:17px;line-height:28px;color:#333;{SR.BODY_WRAP}"
    for x in items:
        ink, bg = VERDICT[x["verdict"]]
        out.append('<div data-cards="1" style="margin:0 0 8px;"><span style="display:block;background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:18px 16px;">'
                   f'<span style="display:flex;justify-content:space-between;align-items:center;{tag}"><b style="color:#111;">전문가 의견</b><span style="color:#6B7280;">{dk.esc(x["when"])}</span></span>'
                   f'<span style="{txt}">{rich(x["said"], color)}</span>'
                   f'<span style="display:flex;align-items:center;gap:8px;margin-top:14px;padding-top:14px;border-top:1px solid #E2E8F0;{tag}">{chip(x["verdict"], ink, bg, True)}<b style="color:#111;">결과</b></span>'
                   f'<span style="display:block;margin-top:8px;font-size:17px;line-height:26px;font-weight:700;color:#111;{SR.BODY_WRAP}">{dk.esc(x["line"])}</span>'
                   f'<span style="{txt}margin-top:6px;">{rich(x["result"], color)}</span></span></div>')
    return "".join(out)


def trend_rows(rows, th):
    """경향 줄 — 왼쪽 이름(길면 줄바꿈) · 오른쪽 `앞 → 뒤` 상태 이름표(뒤 = 색) · 아래 한 주 동안 어떻게 바뀌었나."""
    out = []
    arrow = '<span style="color:#9CA3AF;font-size:14px;">→</span>'
    for i, (name, was, now, text) in enumerate(rows):
        out.append(f'<span style="display:block;padding:16px 14px;{"" if i == 0 else "border-top:1px solid #E2E8F0;"}">'
                   f'<span style="display:flex;justify-content:space-between;align-items:center;gap:10px;">'
                   f'<b style="flex:1 1 0;min-width:0;font-size:17px;line-height:24px;color:#111;word-break:keep-all;">{dk.esc(name)}</b>'
                   f'<span style="flex:none;display:flex;align-items:center;gap:5px;">{chip(was)}{arrow}{chip(now, th["soft"][1], th["card"], True)}</span></span>'
                   f'<span style="display:block;margin-top:8px;font-size:16px;line-height:26px;color:#333;{SR.BODY_WRAP}">{SR.directional(dk.tint(dk.esc(text)))}</span></span>')
    return SR.white_card("".join(out))


def records_card(r, th):
    """Newfact 기록으로 본 한 주 — 이슈(지난주 → 이번 주) · 열려 있는 증시 전망(주 초 → 주말)을 한 카드에."""
    return trend_rows(r["issues"] + r["forecasts"], th)


def cum(xs):
    out, p = [0.0], 1.0
    for x in xs:
        p *= 1 + x / 100
        out.append(round((p - 1) * 100, 2))
    return out


def cum_chart(series):
    """한 주 누적 등락 선 그래프 — 지난주 금요일 = 0, 주인공 둘 + 비교 대상 코스피(회색 선)."""
    cols = [dk.CHART_MAIN, "#14B8A6"]
    ss = [(nm, cum(xs), cols[i] if i < 2 else dk.CHART_CMP, "solid" if i < 2 else "dash") for i, (nm, xs) in enumerate(series)]
    return dk.trend_card("한 주 누적 등락 (전주 금요일 종가 = 0)", ["전주", "월", "화", "수", "목", "금"], ss, lambda v: f"{v:+.1f}%".replace("-", "−"), ends_only=True)


def foreign_chart(rows):
    """외국인 코스피 순매수 세로 막대 — 조 원, 금요일 값은 하루 늦게 나와 없음."""
    g = [(wd, [round(v / 10000, 2)]) for wd, v in rows]
    return (C.chart_card("외국인 코스피 순매수 (조 원)", g, [C.sign_bg], [C.sign_fg], [], fmt=lambda v: f"{v:+.2f}".replace("-", "−"))
            + caption("위 = 산 날 · 아래 = 판 날 · 금요일 값은 다음 거래일에 나옵니다"))


def sector_bars(secs, base_name, base_chg):
    """주간 업종 등락 세로 막대 — 낮은 것 → 높은 것(가장 높은 업종이 오른쪽, 넘치면 넘겨 보기), 비교 대상(대표 지수) = 회색 막대."""
    rows = sorted([(x["name"], x["chg_pct"]) for x in secs] + [(base_name, base_chg + 1e-7)], key=lambda r: r[1])   # 1e-7 = 비교 대상 막대를 색 함수에서 가려내는 표시
    is_base = lambda v: abs(v - (base_chg + 1e-7)) < 1e-9   # noqa: E731
    return C.chart_card("", [(n, [v]) for n, v in rows], [lambda v: C.GRAY_BAR if is_base(v) else C.sign_bg(v)], [lambda v: C.NOTE if is_base(v) else C.sign_fg(v)],
                        [(base_name, C.GRAY_BAR)], fmt=lambda v: f"{v:+.2f}".replace("-", "−"))


def sector_section(col, b, th):
    tb, ti = th["take"]
    w = b["week"]
    base = w["indices"][0]
    take = (f'<div style="background:{tb};border-radius:10px;padding:{18 - dk.VP}px 14px {18 - dk.VP}px 22px;margin:0 0 8px;">'
            f'<p style="margin:0;{SR.BODY_WRAP}font-size:{SR.FLOW_FS};line-height:{SR.FLOW_LH};font-weight:700;color:{ti};">{SR.directional(dk.tint(dk.esc(col["takeaway"])))}</p></div>')
    return section("주간 업종 흐름", take + caption("지난주 금요일 종가 대비 한 주 등락 (%)") + sector_bars(w["sectors"], base["name"], base["chg_pct"]), "bars", th["solid"])


def days_chart(b, notes, th):
    """요일별 흐름 — 대표 지수 하루 등락 세로 막대(월 ~ 금) 위에 말풍선 하나. 꼬리가 고른 요일 막대를 가리키고 안에는 그날의 까닭만.
    막대를 누르면 꼬리 · 글이 그 요일로 옮겨 가고, 그 막대 테두리와 아래 날짜가 진해진다. 처음 = 월요일. 막대는 흐리게 하지 않는다."""
    first = b["week"]["indices"][0]["name"]
    days = b["week"]["days"]
    vals = [next(i["chg_pct"] for i in x["indices"] if i["name"] == first) for x in days]
    n = len(days)
    names = [f'{x["weekday"]} {md(x["date"])}' for x in days]
    frame = dk.col_frame

    def hit(bars_html, *a, **k):   # 막대 칸마다 누르는 자리(칸 전체 높이)를 얹는다
        hits = "".join(f'<span data-wk="{i}" style="position:absolute;left:{i * 100 / n:.3f}%;width:{100 / n:.3f}%;top:0;bottom:0;cursor:pointer;"></span>' for i in range(n))
        return frame(bars_html + hits, *a, **k)
    dk.col_frame = hit
    try:
        chart = C.chart_card("", [(nm, [v]) for nm, v in zip(names, vals)], [C.sign_bg], [C.sign_fg], [])
    finally:
        dk.col_frame = frame
    k = [0]

    def mark(m):   # 막대(짝수 번째)에 요일 번호 · 테두리 색(오름 빨강 · 내림 파랑)
        i, bar = k[0] // 2, k[0] % 2 == 0
        k[0] += 1
        return (f'<span data-wk-bar="{i}" data-wk-ink="{dk.UP if vals[i] >= 0 else dk.DOWN}" ' if bar else '<span ') + 'style="position:absolute;left:calc('
    chart = re.sub(r'<span style="position:absolute;left:calc\(', mark, chart, count=2 * n)
    for i, nm in enumerate(names):   # 가로축 날짜
        chart = chart.replace(f">{nm}<", f' data-wk-ax="{i}">{nm}<', 1)
    notes_html = "".join(f'<span data-wk-note="{i}" style="display:none;">{dk.esc(notes.get(x["date"], ""))}</span>' for i, x in enumerate(days))
    bubble = ('<div data-wk-bubble="1" style="position:relative;margin:0 0 12px;padding:12px 14px;min-height:52px;box-sizing:border-box;background:#111;border-radius:10px;'
              f'font-size:16px;line-height:26px;color:#fff;{SR.BODY_WRAP}"><span data-wk-text="1"></span>{notes_html}'
              '<span data-wk-tail="1" style="position:absolute;bottom:-6px;left:20px;width:12px;height:12px;background:#111;transform:rotate(45deg);border-radius:2px;"></span></div>')
    js = ('<script>(function(){var r=document.getElementById("wk-days");if(!r)return;var cur="0";function sel(i){cur=i;'
          'var bb=r.querySelector("[data-wk-bubble]"),tail=r.querySelector("[data-wk-tail]");'
          'r.querySelector("[data-wk-text]").textContent=r.querySelector("[data-wk-note=\\""+i+"\\"]").textContent;'
          'r.querySelectorAll("[data-wk-bar]").forEach(function(e){var on=e.getAttribute("data-wk-bar")==i;e.style.boxShadow=on?"inset 0 0 0 2px "+e.getAttribute("data-wk-ink"):"";'
          'if(on){var a=e.getBoundingClientRect(),c=bb.getBoundingClientRect();var x=Math.round(a.left+a.width/2-c.left-6);tail.style.left=Math.max(12,Math.min(c.width-24,x))+"px";}});'
          'r.querySelectorAll("[data-wk-ax]").forEach(function(e){var on=e.getAttribute("data-wk-ax")==i;e.style.fontWeight=on?"700":"";e.style.color=on?"#111":"";});}'
          'r.addEventListener("click",function(ev){var t=ev.target.closest("[data-wk]");if(t)sel(t.getAttribute("data-wk"));});'
          'window.addEventListener("resize",function(){sel(cur);});sel("0");setTimeout(function(){sel(cur);},300);})();</script>')
    return (f'<div id="wk-days">' + caption(f"{dk.esc(first)} 하루 등락 (%) · 막대를 누르면 그날의 까닭") + bubble + chart + '</div>'), js


def next_card(items):
    nb, nd = dk.CARD_DIR["neutral"]
    return (f'<div style="background:{nb};border:1px solid {nd};border-radius:10px;padding:{23 - dk.VP}px 19px;margin:{SR.BIG_TOP}px 0 0;">'
            + SR.head_row(dk.soft_icon("target"), "다음 주 지켜볼 것", margin="0 0 27px") + SR.points(items, lambda t: t, pad=0) + '</div>')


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
    deep0 = bool(col.get("thoughts"))
    if deep0:
        br["close"]["sectors"] = []
    _, html, _ = SR.render(dict(col, sectors=[], points=[], **({"takeaway": ""} if deep0 else {})), br, lists_live=False, mood_base=mood)
    w = b["week"]
    basis_old = f'{md(w["to"])} {"미국" if col["slot"] == "am" else "한국"} 종가'
    review = col["kind"] == "week-review"
    html = html.replace(f">{basis_old}<", f'>{md(w["from"])} ~ {md(w["to"])} {"미국" if market == "us" else "한국"} 한 주<', 1)
    th = SR.MOOD_THEME[SR.mood_of(br["close"]["indices"]) or "flat"]
    # 지수 칸 위 = 무엇과 견준 숫자인지
    cap = caption("지난주 금요일 종가 대비 한 주 등락" if review else "지난주 한 주 등락(그 전 주 금요일 종가 대비)")
    html = html.replace('<div data-cards="1"', cap + '<div data-cards="1"', 1)
    if review:
        deep = bool(col.get("thoughts"))   # 깊이 보는 새 짜임(12-03 사용자: 나열 말고 분석 · 전문가 의견 → 결과 판정 · 그래프 · 우리 기록의 경향 · 다음 주 지켜볼 것)
        html = html.replace(">장을 움직인 변수<", ">한 주 분석<" if deep else ">한 주를 움직인 변수<", 1)
        html = html.replace(">업종과 주요 종목<", ">한 주 업종 흐름<", 1)
        js = ""
        if deep:
            k = html.find('</p></div>', html.find('data-lead="1"')) + len('</p></div>')
            html = html[:k] + dk.fix_colons(section("전문가 의견, 맞았을까", thoughts_card(col["thoughts"], th["ink"]), "scale", th["solid"])) + html[k:]
            ch = col.get("charts") or {}
            for token, chart in (("@@CHART0@@", cum_chart(ch["cum"]) if ch.get("cum") else ""), ("@@CHART1@@", foreign_chart(ch["foreign"]) if ch.get("foreign") else "")):
                k = html.find(token)   # 문단을 그 자리에서 끊고 그래프를 끼운 뒤 같은 모양의 문단으로 잇는다
                if k < 0:
                    continue
                p0 = html.rfind("<p ", 0, k)
                p_open = html[p0:html.find(">", p0) + 1]
                html = html[:k].rstrip() + "</p>" + chart + '<div style="height:12px;"></div>' + p_open + html[k + len(token):]   # 그래프 ~ 이어지는 문단 12
            body, js = days_chart(b, col.get("day_notes") or {}, th)
            days = section("요일별 흐름", body, "calendar", th["solid"])
        else:
            days = section("요일별 흐름", days_card(b, market), "calendar", th["solid"])
        k = html.find('<div data-related')
        extra = sector_section(col, b, th) if deep else ""
        extra += ((section("Newfact 기록으로 본 한 주", records_card(col["records"], th), "news", th["solid"]) if col.get("records") else "")
                  + days + (tail_section(col["tail"], b["us_last"], th["ink"]) if col.get("tail") and b.get("us_last") else "")
                  + (next_card(col["next"]) if col.get("next") else ""))
        html = html[:k] + dk.fix_colons(extra) + js + html[k:]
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
