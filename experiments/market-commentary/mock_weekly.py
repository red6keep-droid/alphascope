"""주간 시황 — 주말 편 화면 목업 네 장(한국 돌아보기 · 한국 미리 보기 · 미국 돌아보기 · 미국 미리 보기).

    python experiments/market-commentary/mock_weekly.py [--src-dir <평일 묶음을 받아 둔 폴더>]

- 숫자 = build_weekly.build(11-28 토요일) — 11-23 ~ 27 주 실제 평일 묶음(공개 주소 또는 --src-dir).
- 글 = 그 주에 나간 평일 시황 글의 제목 · 첫 문단 사실로 블로그가 손으로 쓴 보기(수집기 글이 아님). 칸은 요청 57절 짜임.
- 그리기 = 평일 시황과 같은 story_render.render + 주간 구획(요일별 흐름 · 이번 주 일정 · 금요일 밤 미국장)을 덧붙임.
- 위 = 평일 만화 시황 목업 틀 그대로(제목 줄 = 돌아보기 `주간 시황` · 미리 보기 `주간 미리 보기` + 몇째 주 · 배너 자리 채우기 그림 · 떠 있는 캐릭터 원 → 쩐의 전쟁 칸). 지수 칸 없음 · 색 글씨 강조 = 검정 굵게. AI 0.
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
        {"when": "11.23 월", "said": "증시안정펀드 준비 소식이 나오자 유진투자증권 상무는 정부가 움직였다는 점에서 바닥이 가깝다는 신호로 봤습니다. 펀드 규모가 작아 효과가 낮다는 우려도 함께 나왔습니다.",
         "verdict": "지켜볼 일", "line": "금요일 종가는 월요일보다 높지만, 바닥인지는 아직 확인되지 않았습니다.",
         "result": "코스피는 수요일 4,697.51까지 한 번 더 밀린 뒤 **금요일 4,915.68로 마쳐 월요일 종가보다 4.40% 높았습니다**. 반등의 계기도 증시안정펀드 확대 논의였습니다. 다만 펀드는 아직 가동되지 않았고 외국인은 목요일까지 1조 6,404억 원을 순매도해, ==바닥 여부는 기대가 아닌 실제 자금으로 확인할 일==로 남았습니다."},
        {"when": "11.24 화", "said": "젠슨 황 복귀 소식에 코스피가 6.32% 뛴 날, iM증권 이사와 SK증권 차장은 수급에 따른 급반등이라며 V자 반등보다 눌림목을 먼저 확인해야 한다고 봤습니다.",
         "verdict": "맞음", "line": "급반등은 하루 만에 꺾였고, 금요일 종가도 화요일보다 낮았습니다.",
         "result": "하루 뒤 수요일 **코스피는 6.16% 내려 화요일 오름폭을 거의 그대로 내줬습니다**. 삼성전자가 10.19%, SK하이닉스가 11.57% 내렸습니다. 금요일 반등 뒤에도 코스피 종가는 화요일보다 1.80% 낮았습니다."},
        {"when": "11.24 화", "said": "반도체에서 시작한 매수세가 로봇과 자동차로 번지며 현대차가 11.11% 급등했고, 한국투자증권 애널리스트는 로봇 사업 가치가 부각되고 있다고 분석했습니다.",
         "verdict": "빗나감", "line": "매수세는 자동차에 머물지 않고 2차전지와 바이오로 옮겨갔습니다.",
         "result": "현대차는 목요일 3.90% 내리는 등 뒤로 밀려 한 주 오름폭이 6.34%로 줄었습니다. **주 후반 매수세가 실제로 옮겨간 곳은 2차전지와 바이오**였습니다. 삼성SDI가 한 주 13.30%, 에코프로가 12.89% 올랐고, 헬스케어는 13.87% 올라 업종 가운데 가장 크게 올랐습니다."},
    ],
    "drivers": [
        {"heading": "코스피는 제자리, 코스닥은 10% 가까이 오른 까닭", "icon": "bars",
         "body": "두 지수의 차이는 반도체에서 나왔습니다. 수요일 하루 10% 넘게 내렸던 **삼성전자는 한 주로 보면 0.84% 내렸고, SK하이닉스는 2.55% 올랐습니다**. @@CHART0@@하루하루는 크게 흔들렸지만 한 주를 합치면 거의 제자리입니다. 반면 삼성SDI · 에코프로 · LG전자는 한 주 11 ~ 13% 올랐고, 헬스케어 업종도 13.87% 올랐습니다. ==코스피는 반도체 두 종목의 몫이 커서 지수가 묶였고, 2차전지와 바이오의 몫이 큰 코스닥은 그대로 올랐습니다==. 하루씩 보면 반도체 급등락이 전부였던 한 주가, 합쳐 보면 반도체 밖으로 돈이 옮겨간 한 주였습니다."},
        {"heading": "외국인이 판 한 주에 지수가 오른 까닭", "icon": "person",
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
    "next_link": True,   # 12-09: `다음 주 지켜볼 것` 목록 대신 한 줄 안내 — 다음 주 볼 것은 다음 날 아침 주간 미리 보기 몫
    "tail": {"heading": "금요일 밤 미국장",
             "body": "추수감사절 연휴 뒤 반나절만 열린 금요일 뉴욕 증시는 **11개 업종이 모두 오르며 나스닥이 2.33% 상승**했습니다. ==AI 투자 심리 회복과 블랙프라이데이 소비 호조==가 이유로 꼽혔고, 한 주로는 S&P 500 이 5.60% 올랐습니다. 다음 주 한국장은 미국장의 반등을 안고 출발합니다."},
}

KR_PREVIEW = {
    "date": "2026-11-29", "slot": "pm", "kind": "week-preview",
    "title": "11월 수출과 미국 고용보고서, 반등이 이어질지 가를 한 주",
    "overview": "지난주 코스피는 급등락 끝에 4,915선에서, 코스닥은 한 주 10% 가까이 오른 채 마쳤습니다. 이번 주에는 **화요일 11월 수출입 동향과 금요일 밤 미국 고용보고서**가 가장 큰 일정입니다. ==반도체 수출이 숫자로 버텨 주는지, 미국 금리 경로가 흔들리는지==가 지난주 반등의 다음 걸음을 가를 갈림길입니다.",
    "drivers": [
        {"heading": "화요일 11월 수출입 동향", "icon": "t_ship",
         "body": "화요일 아침 9시 산업통상자원부가 **11월 수출입 동향**을 발표합니다. 지난주 지수를 하루씩 뒤집은 것이 반도체였던 만큼, ==반도체 수출이 전년보다 얼마나 늘었는지==가 삼성전자 · SK하이닉스 흐름의 첫 확인이 됩니다. 수출이 버티면 외국인 매도가 잦아들지, 미국 기술주에 계속 끌려다닐지가 함께 갈립니다."},
        {"heading": "금요일 밤 미국 고용보고서", "icon": "person",
         "body": "금요일 밤 10시 30분에는 미국 11월 **고용보고서**가 나옵니다. 12월 9일 FOMC 를 앞둔 마지막 큰 지표라 ==고용이 강하면 금리 인하 기대가 줄고, 약하면 경기 걱정이 커지는== 양쪽 해석이 모두 열려 있습니다. 앞서 목요일 밤 10시 30분에는 **주간 실업수당 청구**가 나와 금요일 아침 한국장에 먼저 닿고, 고용보고서는 ==다음 주 월요일(12.07) 아침 한국장의 첫 반응==으로 이어집니다."},
    ],
    # 전문가들이 본 이번 주 — 금요일 시황 글(11.27 저녁 편)에 실린 의견. 다음 돌아보기의 `전문가 의견, 맞았을까`가 이 의견을 그대로 판정한다. check = 이번 주에 그 의견을 확인할 숫자
    "views": [{"when": "11.27 금", "said": "코스피가 4.34% 오른 날, NH투자증권 부장은 통화정책을 확인한 뒤 수급 여건이 나아질 것이라며 실적 성장이 기대되는 업종을 긍정적으로 봤습니다.",
               "check": "목요일까지 1조 6천억 원 넘게 판 외국인이 이번 주 순매수로 돌아서는지가 확인할 숫자입니다."}],
    # 이번 주 일정과 닿는 업종 — events = 업종 이름 · 일정 이름표 · 볼 까닭 한 문장
    "watch": {"events": [("기술", "화 09:00 수출입 동향", "11월 반도체 수출이 전년보다 얼마나 늘었는지가 나옵니다. 삼성전자와 SK하이닉스가 든 업종입니다."),
                         ("경기 소비재", "화 09:00 수출입 동향", "자동차 수출과 대미 수출 숫자가 함께 나옵니다. 현대차와 기아가 든 업종입니다."),
                         ("금융", "금 22:30 미국 고용보고서", "미국 금리 전망이 움직이면 먼저 반응하는 업종입니다. 한국장에는 다음 주 월요일 아침에 닿습니다.")]},
    # 지난주에서 넘어온 질문 = 돌아보기에서 `지켜볼 일`로 판정된 전문가 의견(when 으로 짝) + 이번 주 확인할 것
    "carry": {"11.23 월": "증시안정펀드의 규모와 가동 시점이 정해지는지, 그리고 목요일까지 1조 6천억 원 넘게 판 외국인 매도가 줄어드는지가 이번 주 확인할 숫자입니다."},
    # 이번 주 Newfact 기록 — 이슈(지금 상태) · 열려 있는 증시 전망(지금 상태 + 판정까지 남은 거리). 값 = 지난주 돌아보기 기록과 같은 출처
    "records": {
        "issues": [("관세", None, "강화 쪽", "지난주 강화 쪽으로 기운 채 넘어왔습니다. 화요일 11월 수출입 동향의 대미 수출이 이 이슈를 숫자로 보는 첫 자리입니다.")],
        "forecasts": [("기아 급락, 반등할까 더 빠질까?", None, "지켜보는 중", "급락 폭에서 1.5%p 더 회복하면 반등으로 판정됩니다. 지난주 금요일 다시 밀린 자리에서 출발합니다."),
                      ("알테오젠 급락, 반등할까 더 빠질까?", None, "지켜보는 중", "급락 뒤 1.9%p 빠진 자리에서 한 주를 마쳐, 어느 쪽으로도 기울지 않은 채 이번 주로 넘어왔습니다.")],
    },
}

US_REVIEW = {
    "date": "2026-11-29", "slot": "am", "kind": "week-review",
    "title": "젠슨 황 복귀로 시작해 블랙프라이데이로 끝난 반등의 한 주",
    "overview": "지난주 나스닥이 5% 넘게 급락한 뒤 맞은 이번 주, **S&P 500 은 5.60%, 나스닥은 6.68% 올랐습니다**. 다만 오름폭의 대부분은 ==젠슨 황의 엔비디아 복귀 소식이 나온 월요일 하루==에 나왔습니다. 화 · 수요일에는 물가와 수출 통제 부담에 나스닥이 밀렸지만 다우와 소형주가 버텼고, 추수감사절 뒤 금요일에는 블랙프라이데이 소비 호조에 11개 업종이 모두 올랐습니다.",
    # 주 초 전문가 의견 → 한 주 뒤 결과: 그 주 평일 미국 시황 글(11.25 · 11.26 아침 편)에 실린 의견을 주말 숫자와 맞댐. 월요일 장 글은 발행되지 않아 화요일부터
    "thoughts": [
        {"when": "11.24 화", "said": "엔비디아가 5.98% 내린 날, 트리바리에이트 대표 애덤 파커는 기술주가 내린 만큼 가격 매력이 높아졌다고 봤습니다.",
         "verdict": "맞음", "line": "나스닥은 금요일 화요일 종가보다 1.67% 높게 마쳤습니다.",
         "result": "수요일까지 한 번 더 밀린 나스닥은 **금요일 기술 업종이 2.66% 오르며 24,129.50 으로 마쳤습니다**. 브로드컴이 금요일 3.55% 올랐고 메타는 수요일과 금요일에 3.87%, 2.94% 올랐습니다. 다만 ==엔비디아는 이 반등에 끼지 못했습니다==."},
        {"when": "11.24 화", "said": "같은 날 로슈포트 자산운용 대표 카일 배스는 엔비디아 매출에서 중국 · 동남아 비중이 약 40%라 수출 제한이 부담이라고 짚었습니다.",
         "verdict": "맞음", "line": "엔비디아는 기술 업종이 반등한 금요일에도 홀로 내렸습니다.",
         "result": "수요일 말레이시아 등 동남아 칩 선적 중단 소식에 **엔비디아는 2.22% 내렸고**, 금요일에는 최신 블랙웰 칩이 중국 시설에서 발견된 정황이 알려지며 0.02% 내렸습니다. 금요일 종가는 화요일보다 2.24% 낮았습니다."},
        {"when": "11.25 수", "said": "10월 PCE 물가가 3.8% 오른 날, 알리안츠 수석 경제 자문 모하메드 엘에리언은 12월 금리 인상이 불가피하다고 봤습니다.",
         "verdict": "지켜볼 일", "line": "판단은 12월 9일 FOMC 에서 나옵니다.",
         "result": "목요일 휴장 뒤 금요일 증시는 금리보다 **소비와 AI 심리에 반응해 11개 업종이 모두 올랐습니다**. 금리 인상 여부는 다음 주 고용보고서를 거쳐 ==12월 9일 FOMC 에서 확인할 일==로 남았습니다."},
    ],
    "drivers": [
        {"heading": "엔비디아는 한 주 17% 올랐는데, 화요일부터는 내리기만 한 까닭", "icon": "t_chip",
         "body": "**엔비디아는 한 주로 보면 17.25% 올랐습니다**. 그런데 오름폭은 모두 월요일 하루(27.56%)에서 나왔고, 화요일부터 금요일까지 세 거래일은 모두 내렸습니다. @@CHART0@@화요일에는 차익 매도에 5.98% 내렸고, 수요일에는 동남아 칩 선적 중단과 S&P 글로벌의 신용등급 하향 검토 소식이 겹쳐 2.22% 내렸습니다. 금요일에는 기술 업종이 2.66% 오르는 동안에도 홀로 0.02% 내렸습니다. ==젠슨 황 복귀라는 한 번의 소식이 한 주 오름폭을 만들었고, 그 뒤로는 수출 통제가 발목을 잡았습니다==. 같은 기간 메타는 수요일과 금요일에 더 올라 한 주 11.22% 올랐습니다."},
        {"heading": "나스닥이 내린 이틀, 다우와 소형주는 오른 까닭", "icon": "bars",
         "body": "화요일과 수요일 **나스닥은 1.49%, 0.63% 내렸지만, 다우와 러셀 2000 은 이틀 모두 올랐습니다**. @@CHART1@@기술주에서 나온 돈이 화요일에는 일라이 릴리(2.82% 상승) 등 헬스케어와 필수소비재로, 수요일에는 소재와 부동산으로 옮겨갔습니다. 10월 PCE 물가가 3.8% 오르며 12월 금리 인상 경계가 커진 이틀이었지만, ==기술주가 쉬는 날에는 다른 업종이 지수를 받쳐== S&P 500 은 이틀을 합쳐 0.76% 내리는 데 그쳤습니다. 금요일에는 블랙프라이데이 소비 호조로 아마존이 3.34% 오르는 등 11개 업종이 모두 올랐습니다."},
    ],
    "takeaway": "한 주 동안 소재 · 기술 · 커뮤니케이션이 크게 올랐고, 에너지와 필수소비재는 오름폭이 가장 작았습니다.",
    # Newfact 기록 = 미국 증시 전망(증시 전망 페이지 Timeline 11.23 ~ 27 실제 기록). 이슈 줄은 한국 편과 같은 이슈 기록이라 미국 편에는 싣지 않음
    "records": {
        "issues": [],
        "forecasts": [
            ("엔비디아 급등, 조정 올까 더 오를까?", "개시", "조정 조짐", "화요일에 전망을 열었고, 수요일에는 지켜보는 중이었습니다. 금요일에는 급등 폭의 39%를 반납해 조정 쪽으로 기울었습니다. 1.9%p 더 반납하면 조정으로 판정됩니다."),
            ("S&P 500 급락, 반등할까 더 빠질까?", "개시", "맞음", "11.20 급락 뒤 주 초에 전망을 열었고, 하루 만에 급락 폭의 109%를 되찾아 ‘반등’이 맞았습니다."),
            ("브로드컴 급락, 반등할까 더 빠질까?", "개시", "반등 조짐", "수요일에는 급락 폭의 절반 가까이 회복했다가 금요일에는 40% 회복한 자리로 조금 물러섰습니다. 1.2%p 더 회복하면 반등으로 판정됩니다."),
            ("에너지 업종 급락, 반등할까 더 빠질까?", "개시", "반등 조짐", "급락 폭의 37%를 회복한 채 한 주를 마쳤습니다. 0.8%p 더 회복하면 반등으로 판정됩니다."),
        ],
    },
    "day_notes": {"2026-11-23": "젠슨 황의 엔비디아 복귀 소식에 엔비디아가 27.56% 뛰며 나스닥이 6.35% 올랐습니다.",
                  "2026-11-24": "엔비디아 차익 매도와 수출 블랙리스트 추가에 기술주가 내렸고, 돈은 헬스케어로 옮겨갔습니다.",
                  "2026-11-25": "10월 PCE 물가가 3.8% 오르며 금리 인상 경계가 커졌지만, 장 후반 매수에 낙폭을 줄였습니다.",
                  "2026-11-27": "블랙프라이데이 소비 호조와 AI 심리 회복에 11개 업종이 모두 올랐습니다."},
    # 한 주 분석 그래프 재료 — 평일 묶음 실제 값(하루 등락 %, 월 ~ 금, 목요일 휴장 = 0)
    "charts": {"cum": [("엔비디아", [27.56, -5.98, -2.22, 0.0, -0.02]), ("메타", [5.46, -1.37, 3.87, 0.0, 2.94]), ("S&P 500", [4.61, -0.49, -0.27, 0.0, 1.6])],
               "idx": {"names": ("나스닥", "러셀 2000"), "rows": [("월", [6.35, 3.38]), ("화", [-1.49, 0.60]), ("수", [-0.63, 0.73]), ("금", [2.33, 1.73])]}},
    "next_link": True,
}

US_PREVIEW = {
    "date": "2026-11-30", "slot": "am", "kind": "week-preview",
    "title": "12월 FOMC 앞 마지막 고용보고서가 나오는 한 주",
    "overview": "지난주 S&P 500 은 5.60% 오르며 그 전 주 급락을 대부분 되찾았습니다. 이번 주에는 **목요일 실업수당 청구와 금요일 11월 고용보고서**가 나옵니다. ==12월 9일 FOMC 를 앞두고 금리 경로를 가를 마지막 큰 지표==라, 반등이 이어질지는 이 숫자에 달려 있습니다.",
    "drivers": [
        {"heading": "금요일 11월 고용보고서", "icon": "person",
         "body": "목요일에는 **주간 실업수당 청구**가, 금요일 오전 8시 30분(한국 시각 밤 10시 30분)에는 **11월 고용보고서**가 나옵니다. ==고용이 강하면 금리 인하 기대가 줄고, 약하면 경기 걱정이 커지는== 양쪽 해석이 모두 열려 있습니다. 지난주 반등이 AI 와 연휴 소비에 기댄 만큼, 이 숫자가 소비의 바탕을 확인해 줄지가 갈림길입니다."},
        {"heading": "엔비디아와 반도체 규제", "icon": "t_chip",
         "body": "지난주 지수를 위아래로 흔든 것은 **엔비디아와 대중국 수출 규제**였습니다. 이번 주에도 ==규제 세부 내용과 엔비디아 경영 소식==이 나오면 반도체가 다시 지수를 끌고 갈 수 있습니다."},
    ],
    # 금요일 장 글(11.28 아침 편)에 실린 엇갈린 두 의견
    "views": [{"when": "11.27 금", "said": "딥워터 자산관리의 진 먼스터는 AI 도입률이 아직 1%에 못 미친다며, 탄탄한 바탕이 투자 심리를 되돌릴 것으로 봤습니다.",
               "check": "지난주 6.68% 오른 나스닥이 이번 주에도 오름폭을 지키는지가 확인할 숫자입니다."},
              {"when": "11.27 금", "said": "BFG 웰스 파트너스 CEO 피터 북바는 AI 설비투자가 정점에 가깝고 내년 이익이 둔해질 수 있다며, 이번 반등을 팔 기회로 평가했습니다.",
               "check": "지난주 반등 폭을 이번 주에 얼마나 내주는지가 확인할 숫자입니다. 두 의견은 같은 숫자를 반대로 봅니다."}],
    "watch": {"events": [("금융", "금 08:30 고용보고서", "금리 전망이 움직이면 먼저 반응하는 업종입니다. 한국 시각으로는 금요일 밤 10시 30분입니다."),
                         ("부동산", "금 08:30 고용보고서", "금리가 오를 것으로 보이면 부담이 커지는 업종입니다.")]},
    "carry": {"11.25 수": "FOMC 전 마지막 큰 지표인 금요일 11월 고용보고서가 이번 주 확인할 숫자입니다."},
    "records": {
        "issues": [],
        "forecasts": [("엔비디아 급등, 조정 올까 더 오를까?", None, "조정 조짐", "급등 폭의 39%를 반납한 자리에서 출발합니다. 1.9%p 더 반납하면 조정으로 판정됩니다."),
                      ("브로드컴 급락, 반등할까 더 빠질까?", None, "반등 조짐", "급락 폭의 40%를 회복한 자리에서 출발합니다. 1.2%p 더 회복하면 반등으로 판정됩니다."),
                      ("에너지 업종 급락, 반등할까 더 빠질까?", None, "반등 조짐", "급락 폭의 37%를 회복한 자리에서 출발합니다. 0.8%p 더 회복하면 반등으로 판정됩니다.")],
    },
    # 실적 발표 예정 — 묶음 calendar(14일 치) 실제 값: 이번 주 대형주 실적 없음, 다음 주 첫 순서 = 12.09 장 마감 뒤 브로드컴(같은 날 FOMC)
    "earnings": {"items": [], "after": "이번 주에는 실적을 발표하는 대형주가 없습니다. 다음 주 수요일(12.09) 장 마감 뒤 **브로드컴**이 첫 순서이고, 같은 날 FOMC 결과도 나옵니다."},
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


GRAY_ICON = "#6B7280"   # 보합 대신 회색 톤 구획(요일별 흐름 · 한 주 분석 · 주간 업종 흐름 · 금요일 밤 미국장): 제목 검정 · 강조형 아이콘 회색


def gsection(title, inner, icon):
    return section(title, inner, icon, "#111").replace(dk.solid_icon(icon, "#111"), dk.solid_icon(icon, GRAY_ICON), 1)


TITLE_TOP = SR.BIG_TOP + 15   # 주간 편 구획 제목 위 여백 = 평일보다 15 넓게


def section(title, inner, icon, color):
    return SR.tinted(SR.iconed(dk.section(title, inner, line=False), dk.solid_icon(icon, color)), color).replace(
        f"margin:{SR.H2_TOP}px 0 11px;", f"margin:{TITLE_TOP}px 0 11px;", 1)


EMPH_INK = "#111;font-weight:700"   # 색 글씨 강조(==말==) = 검정 굵게 — 테마 색을 쓰지 않는다


def rich(text, color):
    return SR.who(SR.emph(SR.directional(dk.tint(dk.esc(text))), True, EMPH_INK))


VERDICT = {"맞음": ("#047857", "#ECFDF5"), "빗나감": ("#4B5563", "#F3F4F6"), "지켜볼 일": ("#B45309", "#FFFBEB")}


def chip(text, ink="#4B5563", bg="#F3F4F6", bold=False):
    return (f'<span style="display:inline-block;padding:2px 9px;border-radius:6px;background:{bg};color:{ink};font-size:{dk.TINY};line-height:{dk.LH_TINY};'
            f'font-weight:{700 if bold else 400};white-space:nowrap;">{dk.esc(text)}</span>')


def thoughts_card(items, color):
    """전문가 의견, 맞았을까 — 접힌 꼴 = `전문가 의견` · 오른쪽 날짜(`11.23 월`) · 공식 접기 버튼 + 의견 글.
    누르면 아래에 판정 이름표(맞음 · 빗나감 · 지켜볼 일) → 한 줄 결론 → 풀이."""
    out = []
    tag = f"font-size:{dk.TINY};line-height:{dk.LH_TINY};"
    txt = f"display:block;margin-top:4px;font-size:17px;line-height:28px;color:#333;{SR.BODY_WRAP}"
    for x in items:
        ink, bg = VERDICT[x["verdict"]]
        out.append('<div data-cards="1" style="margin:0 0 8px;"><details data-acc="1" style="display:block;background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:18px 16px;">'
                   '<summary style="display:block;list-style:none;cursor:pointer;-webkit-tap-highlight-color:transparent;">'
                   f'<span style="display:flex;align-items:center;gap:8px;{tag}"><b style="flex:1 1 auto;color:#111;">전문가 의견</b><span style="color:#6B7280;">{dk.esc(x["when"])}</span>{dk.fold_btn()}</span>'
                   f'<span style="{txt}">{rich(x["said"], color)}</span></summary>'
                   f'<span style="display:block;margin-top:14px;padding-top:14px;border-top:1px solid #E2E8F0;">{chip(x["verdict"], ink, bg, True)}'
                   f'<span style="display:block;margin-top:8px;font-size:17px;line-height:26px;font-weight:700;color:#111;{SR.BODY_WRAP}">{dk.esc(x["line"])}</span>'
                   f'<span style="{txt}margin-top:6px;">{rich(x["result"], color)}</span></span></details></div>')
    if len(out) <= 2:
        return "".join(out)
    return "".join(out[:2]) + dk.fold(f"전문가 의견 {len(out) - 2}개 더 보기", "".join(out[2:]))   # 2장 먼저, 나머지는 카드 아래 더 보기


# 코스피 · 코스닥 = 관심 종목 `네 칸씩` 작은 봉차트 그대로(experiments/stock-lists/stock_lists.js thumb — 봉 · 이동평균 20 · 60 · 격자 · 날짜,
# 옆으로 밀면 지난 구간 · 손을 떼면 미끄러지다 멈춤). 자료 = 1년 일봉(목업 = static/weekly-mock/index_bars_2026-11-27.json, 운영에서는 주간 묶음이 실어야 함)
IDX_BARS = os.path.join(BASE, "static", "weekly-mock", "index_bars_2026-11-27.json")
IDX_BARS_US = os.path.join(BASE, "static", "weekly-mock", "index_bars_us_2026-11-27.json")   # S&P 500 · 나스닥 1년 일봉(목업 자리 채우기 — 운영은 주간 묶음에)
WG_CSS = ("<style>.wk-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:0 0 8px;}"
          ".wk-cell{display:block;min-width:0;margin:0;padding:8px 6px 4px;overflow:hidden;touch-action:pan-y;-webkit-user-select:none;user-select:none;border:1px solid #E2E8F0;border-radius:8px;box-sizing:border-box;background:#fff;cursor:grab;}"
          ".wk-cell b{display:block;font-size:15px;line-height:22px;font-weight:700;color:#111;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}"
          ".wk-cell .wk-l2{display:flex;align-items:baseline;gap:4px;font-size:13px;line-height:19px;white-space:nowrap;overflow:hidden;margin:0 0 4px;}"
          ".wk-cell svg{display:block;}</style>")
WG_JS = r"""<script>(function(){
var C_UP='#d93025',C_DOWN='#1a73e8',PAN={},DRAG=null,GLIDE=0;
function src(c){return c.__b||(c.__b=JSON.parse(c.getAttribute('data-bars')));}
function thumb(c,w,H){var s=src(c),t=c.getAttribute('data-cell');
 var SLOT=4,BW=3,AX=16,h=H-AX,n=Math.min(Math.floor(w/SLOT),s.length),mx=s.length-n,pan=Math.max(0,Math.min(PAN[t]||0,mx));PAN[t]=pan;
 var off=s.length-n-pan,v=s.slice(off,off+n),ma=[20,60],MC=['#E5534B','#F08C2E'];
 var lo=Infinity,hi=-Infinity;v.forEach(function(b){if(b[3]<lo)lo=b[3];if(b[2]>hi)hi=b[2];});var rg=hi-lo||1;
 function Y(p){return Math.round((5+(h-10)*(1-(p-lo)/rg))*10)/10;}function X(i){return i*SLOT+(SLOT-1)/2+.5;}
 var o='',g='',tx='',STEP=13;for(var q=1;q<=3;q++){var gy=Math.round(h*q/4)+.5;g+='M0 '+gy+'H'+w;}
 v.forEach(function(b,i){if((off+i)%STEP)return;var x=Math.round(X(i))+.5;g+='M'+x+' 0V'+h;
  var pv=s[off+i-STEP],ny=pv&&pv[0].slice(0,4)!==b[0].slice(0,4),lab=(ny?b[0].slice(2,4)+'/':'')+b[0].slice(5,7)+'/'+b[0].slice(8,10),ed=ny?26:16;
  if(x>ed&&x<w-ed)tx+='<text x="'+x+'" y="'+(h+13)+'" text-anchor="middle" font-size="12" fill="#6B7280"'+(ny?' font-weight="700"':'')+'>'+lab+'</text>';});
 g+='M0 '+(h+.5)+'H'+w;o+='<path d="'+g+'" stroke="#ECF0F5" stroke-width="1" fill="none"/>'+tx;
 ma.forEach(function(pn,mi){var d='';for(var i=0;i<n;i++){var j=off+i;if(j<pn-1)continue;var sum=0;for(var k=j-pn+1;k<=j;k++)sum+=s[k][4];
  var y=Y(sum/pn);if(y<0||y>h)continue;d+=(d?'L':'M')+X(i)+' '+y;}if(d)o+='<path d="'+d+'" fill="none" stroke="'+MC[mi]+'" stroke-width="1" opacity=".8"/>';});
 var wu='',wd='',wf='',bu='',bd='';
 v.forEach(function(b,i){var x=Math.round(X(i))+.5,t1='M'+x+' '+Y(b[2])+'V'+Y(b[3]);var y1=Y(Math.max(b[1],b[4])),y2=Y(Math.min(b[1],b[4]));if(y2-y1<1)y2=y1+1;
  var r='M'+(x-BW/2)+' '+y1+'h'+BW+'V'+y2+'h-'+BW+'z';if(b[4]>b[1]){wu+=t1;bu+=r;}else if(b[4]<b[1]){wd+=t1;bd+=r;}else wf+=t1+'M'+(x-BW/2)+' '+(y1+.5)+'h'+BW;});
 o+='<path d="'+wu+'" stroke="'+C_UP+'" stroke-width="1"/><path d="'+wd+'" stroke="'+C_DOWN+'" stroke-width="1"/><path d="'+wf+'" stroke="#9CA3AF" stroke-width="1"/><path d="'+bu+'" fill="'+C_UP+'"/><path d="'+bd+'" fill="'+C_DOWN+'"/>';
 return '<svg viewBox="0 0 '+w+' '+H+'" width="'+w+'" height="'+H+'" aria-hidden="true">'+o+'</svg>';}
function draw(c){c.querySelector('[data-th]').innerHTML=thumb(c,+c.getAttribute('data-w'),+c.getAttribute('data-h'));}
function grid(){var box=document.querySelector('[data-wk-grid]');if(!box)return;var bw=box.clientWidth||358,cw=(Math.floor((bw-8)/2)-14)&~1,ch=230,sh=ch-66;
 [].forEach.call(box.querySelectorAll('[data-cell]'),function(c){c.setAttribute('data-w',cw);c.setAttribute('data-h',sh);c.style.height=ch+'px';draw(c);});}
function panTo(c,v){PAN[c.getAttribute('data-cell')]=v;draw(c);return PAN[c.getAttribute('data-cell')];}
document.addEventListener('pointerdown',function(e){var c=e.target.closest('[data-wk-grid] [data-cell]');if(!c)return;var t=c.getAttribute('data-cell');
 cancelAnimationFrame(GLIDE);DRAG={c:c,x:e.clientX,p:PAN[t]||0,mv:false,lx:e.clientX,lt:e.timeStamp,vx:0};try{c.setPointerCapture(e.pointerId);}catch(_){}});
document.addEventListener('pointermove',function(e){if(!DRAG)return;var dx=e.clientX-DRAG.x;if(!DRAG.mv&&Math.abs(dx)<6)return;DRAG.mv=true;
 var dt=e.timeStamp-DRAG.lt;if(dt>0){DRAG.vx=.6*DRAG.vx+.4*(e.clientX-DRAG.lx)/dt;DRAG.lx=e.clientX;DRAG.lt=e.timeStamp;}panTo(DRAG.c,DRAG.p+Math.round(dx/4));});
function end(e){var d=DRAG;DRAG=null;if(!d||!d.mv||e.type==='pointercancel'||e.timeStamp-d.lt>80)return;var t=d.c.getAttribute('data-cell'),vx=d.vx,pos=(PAN[t]||0)*4,t0=0;if(Math.abs(vx)<.15)return;
 (function step(ts){if(!t0){t0=ts;GLIDE=requestAnimationFrame(step);return;}var dt=Math.min(40,ts-t0);t0=ts;pos+=vx*dt;vx*=Math.pow(.996,dt);
  var want=Math.round(pos/4),got=panTo(d.c,want);if(got!==want||Math.abs(vx)<.02)return;GLIDE=requestAnimationFrame(step);})(0);}
document.addEventListener('pointerup',end);document.addEventListener('pointercancel',end);
window.addEventListener('resize',grid);grid();window.addEventListener('load',grid);
})();</script>"""


EN = {"코스피": "KOSPI", "코스닥": "KOSDAQ", "S&P 500": "S&P 500", "나스닥": "NASDAQ"}   # 지수 차트 머리 · 버튼 글자


def index_charts(to, prev_to, names=("코스피", "코스닥"), bars_file=IDX_BARS):
    """머리글 아래 지수 봉차트 한 칸 = 관심 종목 `두 칸씩` 크기(종목 페이지 봉차트 candle_chart.js 그림만, 1년 일봉).
    머리 = 이름 · 한 주 등락 · 종가 | `코스닥 보기`(누르면 코스닥 차트로, 글자는 `코스피 보기`) · 전체 화면. 전체 화면에서는 봉차트의 머리 · 버튼이 다 나온다."""
    import json
    data = json.load(open(bars_file, encoding="utf-8"))
    css = re.search(r'WATCH_CSS = """(.*?)"""', open(os.path.join(BASE, "..", "stock-lists", "publish_stock_lists_page.py"), encoding="utf-8").read(), re.S).group(1)
    js = open(os.path.join(BASE, "..", "candle_chart.js"), encoding="utf-8").read()
    heads, roots = {}, []
    for i, nm in enumerate(names):
        bars = [b for b in data[nm] if b[0] <= to]
        cl = bars[-1][4]
        prev = next(b[4] for b in reversed(bars) if b[0] <= prev_to)
        cp = (cl / prev - 1) * 100
        ink = dk.UP if cp > 0 else dk.DOWN if cp < 0 else "#9CA3AF"
        tri = "▲" if cp > 0 else "▼" if cp < 0 else ""
        heads[nm] = (f'<span style="color:{ink};font-weight:700;white-space:nowrap;"><span style="font-size:12px;vertical-align:1px;margin-right:2px;">{tri}</span>{abs(cp):.2f}%</span>', f"{cl:,.2f}")
        roots.append(f'<div data-wg-c="{nm}" data-candle=\'{json.dumps({"name": EN[nm], "dec": 2, "bars": bars}, ensure_ascii=False, separators=(",", ":"))}\''
                     f' style="min-height:300px;{"" if i == 0 else "display:none;"}"></div>')
    FSI = ('<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#111" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
           '<path d="M10 2h4v4M14 2l-4 4M6 2H2v4M2 2l4 4M10 14h4v-4M14 14l-4-4M6 14H2v-4M2 14l4-4"/></svg>')
    a, b = names
    sw = ('<button type="button" data-wk-sw="1" style="flex:none;height:30px;padding:0 10px;box-sizing:border-box;border:1px solid #CAD1DC;border-radius:6px;background:#fff;'
          f'font:inherit;font-size:13px;line-height:19px;color:#111;cursor:pointer;-webkit-tap-highlight-color:transparent;">{EN[b]} 보기</button>')
    cell = ('<div class="wg-grid" data-wk-idx="1" style="grid-template-columns:1fr;margin:0 0 8px;"><div class="wg-cell wg-big">'
            f'<span class="wg-ch"><span class="wg-nm"><span class="wg-l1"><b data-wk-n>{EN[a]}</b><span class="wg-pc" data-wk-p>{heads[a][0]}</span><span class="wg-x1" data-wk-x>{heads[a][1]}</span></span></span>'
            f'{sw}<button type="button" class="wg-fs" data-wk-fs="1" aria-label="전체 화면">{FSI}</button></span>' + "".join(roots) + "</div></div>")
    sw_js = ("<script>(function(){var H=" + json.dumps(heads, ensure_ascii=False) + ",N=" + json.dumps(list(names), ensure_ascii=False) + ",E=" + json.dumps(EN, ensure_ascii=False) + ",cur=0;"
             "var box=document.querySelector('[data-wk-idx]');if(!box)return;if(window.__asCandleInit)window.__asCandleInit();"
             "function root(i){return box.querySelector('[data-wg-c=\"'+N[i]+'\"]');}"
             "box.querySelector('[data-wk-sw]').onclick=function(){root(cur).style.display='none';cur=1-cur;var r=root(cur);r.style.display='';"
             "box.querySelector('[data-wk-n]').textContent=E[N[cur]];box.querySelector('[data-wk-p]').innerHTML=H[N[cur]][0];box.querySelector('[data-wk-x]').textContent=H[N[cur]][1];"
             "this.textContent=E[N[1-cur]]+' 보기';if(r.__c)requestAnimationFrame(function(){r.__c.draw();});};"
             "box.querySelector('[data-wk-fs]').onclick=function(){var r=root(cur);if(r.__c)r.__c.toggleFull();};})();</script>")
    return css + cell + "<script>" + js + "</script>" + sw_js


def trend_row(name, was, now, text, first):
    arrow = '<span style="color:#9CA3AF;font-size:14px;">→</span>'
    return (f'<span style="display:block;padding:16px 14px;{"" if first else "border-top:1px solid #E2E8F0;"}">'
            f'<span style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px 10px;">'   # 이름 + 이름표가 한 줄에 안 들어가면 이름표가 이름 아래 줄로
            f'<b style="flex:0 1 auto;font-size:17px;line-height:24px;color:#111;word-break:keep-all;">{dk.esc(name)}</b>'
            f'<span style="flex:none;margin-left:auto;display:flex;align-items:center;gap:5px;">{(chip(was) + arrow) if was else ""}{chip(now, "#111", "#F3F4F6", True)}</span></span>'
            f'<span style="display:block;margin-top:8px;font-size:16px;line-height:26px;color:#333;{SR.BODY_WRAP}">{SR.directional(dk.tint(dk.esc(text)))}</span></span>')


def records_card(r, th, show=2):
    """Newfact 기록으로 본 한 주 — 이슈(지난주 → 이번 주) · 열려 있는 증시 전망(주 초 → 주말). 앞 두 줄(관세 · 반도체 수출 통제) + 나머지는 카드 아래 더 보기."""
    rows = r["issues"] + r["forecasts"]
    shown = "".join(trend_row(*x, i == 0) for i, x in enumerate(rows[:show]))
    more = "".join(trend_row(*x, i == 0) for i, x in enumerate(rows[show:]))
    return dk.fold_card(shown, more, f"{len(rows) - show}개 더 보기") if more else SR.white_card(shown)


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


def idx_day_chart(d):
    """두 지수 하루 등락 세로 막대 나란히 — 미국 돌아보기(나스닥 = 주인공 색 · 러셀 2000 = 청록). 휴장일은 칸 없음."""
    a, b = d["names"]
    cols = [dk.CHART_MAIN, "#14B8A6"]
    return (C.chart_card(f"{a} · {b} 하루 등락 (%)", d["rows"], [lambda v: cols[0], lambda v: cols[1]], [C.sign_fg, C.sign_fg],
                         [(a, cols[0]), (b, cols[1])], fmt=lambda v: f"{v:+.2f}".replace("-", "−")))


def sector_bars(secs, base_name, base_chg):
    """주간 업종 등락 세로 막대 — 낮은 것 → 높은 것(가장 높은 업종이 오른쪽, 넘치면 넘겨 보기), 비교 대상(대표 지수) = 회색 막대."""
    rows = sorted([(x["name"], x["chg_pct"]) for x in secs] + [(base_name, base_chg + 1e-7)], key=lambda r: r[1])   # 1e-7 = 비교 대상 막대를 색 함수에서 가려내는 표시
    is_base = lambda v: abs(v - (base_chg + 1e-7)) < 1e-9   # noqa: E731
    return C.chart_card("", [(n, [v]) for n, v in rows], [lambda v: C.GRAY_BAR if is_base(v) else C.sign_bg(v)], [lambda v: C.NOTE if is_base(v) else C.sign_fg(v)],
                        [(base_name, C.GRAY_BAR)], fmt=lambda v: f"{v:+.2f}".replace("-", "−"))


def sector_section(col, b, th):
    tb, ti = dk.CARD_DIR["neutral"][0], "#111"
    w = b["week"]
    base = w["indices"][0]
    take = (f'<div style="background:{tb};border-radius:10px;padding:{18 - dk.VP}px 14px {18 - dk.VP}px 22px;margin:0 0 8px;">'
            f'<p style="margin:0;{SR.BODY_WRAP}font-size:{SR.FLOW_FS};line-height:{SR.FLOW_LH};font-weight:700;color:{ti};">{SR.directional(dk.tint(dk.esc(col["takeaway"])))}</p></div>')
    return gsection("주간 업종 흐름", take + sector_bars(w["sectors"], base["name"], base["chg_pct"]), "bars")


def days_chart(b, notes, th):
    """요일별 흐름 — 대표 지수 하루 등락 세로 막대(월 ~ 금). 고른 요일 막대(오른 날 = 숫자 위) 바로 위에 작은 말풍선이 떠서 그날의 까닭.
    막대나 아래 날짜를 누르면 그 요일로 옮겨 간다. 말풍선 바탕 = 그날 방향의 테마 바탕 톤, 테두리 = 바탕보다 10% 진하게. 처음 = 월요일."""
    first = b["week"]["indices"][0]["name"]
    days = b["week"]["days"]
    vals = [next(i["chg_pct"] for i in x["indices"] if i["name"] == first) for x in days]
    n = len(days)
    names = [f'{x["weekday"]} {md(x["date"])}' for x in days]
    frame = dk.col_frame

    def hit(bars_html, *a, **k):   # 막대 칸마다 누르는 자리(칸 전체 높이)
        hits = "".join(f'<span data-wk="{i}" style="position:absolute;left:{i * 100 / n:.3f}%;width:{100 / n:.3f}%;top:0;bottom:0;cursor:pointer;"></span>' for i in range(n))
        return frame(bars_html + hits, *a, **k)
    dk.col_frame = hit
    try:
        chart = C.chart_card("", [(nm, [v]) for nm, v in zip(names, vals)], [C.sign_bg], [C.sign_fg], [])
    finally:
        dk.col_frame = frame
    k = [0]

    def mark(m):   # 막대 · 숫자 짝 — 막대에 요일 번호 · 테두리 색 · 말풍선 색, 숫자에 요일 번호
        i, bar = k[0] // 2, k[0] % 2 == 0
        k[0] += 1
        if not bar:
            return f'<span data-wk-lab="{i}" style="position:absolute;left:calc('
        tone = SR.MOOD_THEME["up" if vals[i] >= 0 else "down"]["card"]
        return (f'<span data-wk-bar="{i}" data-wk-ink="{dk.UP if vals[i] >= 0 else dk.DOWN}" data-wk-bg="{tone}" data-wk-bd="{dk.darken(tone, 0.1)}" '
                'style="position:absolute;left:calc(')
    chart = re.sub(r'<span style="position:absolute;left:calc\(', mark, chart, count=2 * n)
    for i, nm in enumerate(names):   # 가로축 날짜 = 눌러서 고르기
        chart = chart.replace(f">{nm}<", f' data-wk-ax="{i}">{nm}<', 1)
    notes_html = "".join(f'<span data-wk-note="{i}" style="display:none;">{dk.esc(notes.get(x["date"], ""))}</span>' for i, x in enumerate(days))
    bubble = ('<div data-wk-bubble="1" style="position:absolute;z-index:3;left:0;top:0;max-width:290px;box-sizing:border-box;padding:7px 10px;border-radius:8px;border:1px solid #E2E8F0;background:#fff;box-shadow:0 2px 6px rgba(15,23,42,.06);'
              f'font-size:14px;line-height:21px;color:#111;pointer-events:none;{SR.BODY_WRAP}"><span data-wk-text="1"></span>'
              '<span data-wk-tail="1" style="position:absolute;bottom:-6px;left:20px;width:10px;height:10px;box-sizing:border-box;border-right:1px solid #E2E8F0;border-bottom:1px solid #E2E8F0;background:#fff;transform:rotate(45deg);"></span></div>')
    js = ('<script>(function(){var r=document.getElementById("wk-days");if(!r)return;var cur="0";function sel(i){cur=i;'
          'var bb=r.querySelector("[data-wk-bubble]"),tail=r.querySelector("[data-wk-tail]"),bar=r.querySelector("[data-wk-bar=\\""+i+"\\"]"),lab=r.querySelector("[data-wk-lab=\\""+i+"\\"]");'
          'r.querySelector("[data-wk-text]").textContent=r.querySelector("[data-wk-note=\\""+i+"\\"]").textContent;'
          'var bg=bar.getAttribute("data-wk-bg"),bd=bar.getAttribute("data-wk-bd");bb.style.background=bg;bb.style.borderColor=bd;tail.style.background=bg;tail.style.borderColor=bd;'
          'r.querySelectorAll("[data-wk-bar]").forEach(function(e){e.style.boxShadow=e===bar?"inset 0 0 0 2px "+e.getAttribute("data-wk-ink"):"";});'
          'r.querySelectorAll("[data-wk-ax]").forEach(function(e){var on=e.getAttribute("data-wk-ax")==i;e.style.fontWeight=on?"700":"";e.style.color=on?"#111":"";});'
          'var R=r.getBoundingClientRect(),a=bar.getBoundingClientRect(),top=Infinity;r.querySelectorAll("[data-wk-bar],[data-wk-lab]").forEach(function(e){var t=e.getBoundingClientRect().top;if(t<top)top=t;});'
          'bb.style.left="0px";var P=r.parentElement.getBoundingClientRect(),h=r;while(h&&h.tagName!=="H2")h=h.previousElementSibling;var ic=h&&h.querySelector("span"),L0=(ic?ic.getBoundingClientRect().left:P.left+6)-R.left,R0=P.right-R.left;'
          'var cx=a.left+a.width/2-R.left,w=bb.offsetWidth,x=Math.round(Math.max(L0,Math.min(R0-w,cx-w/2)));'
          'bb.style.left=x+"px";bb.style.top=Math.round(top-R.top-bb.offsetHeight-9)+"px";tail.style.left=Math.round(Math.max(8,Math.min(w-18,cx-x-5)))+"px";}'
          'r.addEventListener("click",function(ev){var t=ev.target.closest("[data-wk],[data-wk-ax]");if(t)sel(t.getAttribute("data-wk")||t.getAttribute("data-wk-ax"));});'
          'window.addEventListener("resize",function(){sel(cur);});sel("0");setTimeout(function(){sel(cur);},300);window.addEventListener("load",function(){sel(cur);});})();</script>')
    return (f'<style>#wk-days [data-wk-ax]{{cursor:pointer;}}</style><div id="wk-days" style="position:relative;padding-top:39px;margin:0 -8px;">' + chart + bubble + notes_html + '</div>'), js   # 카드 폭 = 본문보다 넓게, 그래프 카드 자체 바깥 5 + 8 = 화면 끝 1px 안쪽(390 폭) — 더 넓히면 화면을 넘어 좌우로 흔들림


def next_link():
    """돌아보기 끝 한 줄 — 다음 주 볼 것은 다음 날 아침 `주간 미리 보기`(한국 = 토 → 일, 미국 = 일 → 월). 목록을 싣지 않아 두 편이 겹치지 않는다."""
    nb, nd = dk.CARD_DIR["neutral"]
    return (f'<a href="#" style="display:flex;align-items:center;gap:8px;text-decoration:none;background:{nb};border:1px solid {nd};border-radius:10px;padding:14px 16px;margin:{TITLE_TOP // 2}px 0 0;">'
            f'<span style="flex:none;display:flex;">{dk.soft_icon("target")}</span>'
            f'<span style="flex:1 1 auto;min-width:0;font-size:16px;line-height:24px;color:#333;{SR.BODY_WRAP}">다음 주에 볼 것은 내일 아침 <b style="color:#111;">주간 미리 보기</b>에서 이어집니다.</span>'
            '<span style="flex:none;font-size:20px;line-height:24px;color:#9CA3AF;">›</span></a>')


def carry_card(review, checks, color):
    """지난주에서 넘어온 질문 — 돌아보기에서 `지켜볼 일`로 판정된 전문가 의견을 이어받는다.
    줄 = `지난주 전문가 의견` · 오른쪽 날짜 → 의견 → 이름표 `지켜볼 일` + 지난주 한 줄 결론 → `이번 주 확인할 것`."""
    ink, bg = VERDICT["지켜볼 일"]
    tag = f"font-size:{dk.TINY};line-height:{dk.LH_TINY};"
    txt = f"display:block;margin-top:4px;font-size:17px;line-height:28px;color:#333;{SR.BODY_WRAP}"
    out = []
    for x in review.get("thoughts") or []:
        if x["verdict"] != "지켜볼 일" or x["when"] not in checks:
            continue
        out.append(f'<div style="background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:18px 16px;margin:0 0 8px;">'
                   f'<span style="display:flex;align-items:center;gap:8px;{tag}"><b style="flex:1 1 auto;color:#111;">지난주 전문가 의견</b><span style="color:#6B7280;">{dk.esc(x["when"])}</span></span>'
                   f'<span style="{txt}">{rich(x["said"], color)}</span>'
                   f'<span style="display:block;margin-top:14px;padding-top:14px;border-top:1px solid #E2E8F0;">{chip("지켜볼 일", ink, bg, True)}'
                   f'<span style="display:block;margin-top:8px;font-size:17px;line-height:26px;font-weight:700;color:#111;{SR.BODY_WRAP}">{dk.esc(x["line"])}</span>'
                   f'<span style="display:block;margin-top:12px;{tag}font-weight:700;color:#111;">이번 주 확인할 것</span>'
                   f'<span style="{txt}">{rich(checks[x["when"]], color)}</span></span></div>')
    return "".join(out)


def watch_row(name, right, text, first):
    return (f'<span style="display:block;padding:14px 14px;{"" if first else "border-top:1px solid #E2E8F0;"}">'
            f'<span style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px 10px;">'
            f'<b style="flex:0 1 auto;font-size:17px;line-height:24px;color:#111;">{dk.esc(name)}</b>'
            f'<span style="flex:none;margin-left:auto;font-size:16px;line-height:24px;">{right}</span></span>'
            f'<span style="display:block;margin-top:4px;font-size:15px;line-height:24px;color:#4B5563;{SR.BODY_WRAP}">{dk.esc(text)}</span></span>')


def watch_section(watch, b):
    """이번 주 일정과 닿는 업종 — 볼 까닭이 날짜로 있는 것만(업종 이름 · 일정 이름표 · 까닭 한 문장 + 지난주 등락).
    지난주 크게 움직인 업종 · 종목 줄은 싣지 않는다: 이번 주에 대한 뜻이 없고 전날 돌아보기와 겹친다."""
    sec = {x["name"]: x["chg_pct"] for x in b["week"]["sectors"]}
    ev = "".join(watch_row(n, chip(when, "#111", "#F3F4F6", True), f'{why} 지난주 {SR_plain(sec.get(n))}', i == 0)
                 for i, (n, when, why) in enumerate(watch.get("events") or []))
    return SR.white_card(ev) if ev else ""


def views_card(items, color):
    """전문가들이 본 이번 주 — 줄 = `전문가 의견` · 오른쪽 날짜 → 의견 → `이번 주 확인할 것`. 넘어온 질문 카드와 같은 꼴(판정 이름표만 없음)."""
    tag = f"font-size:{dk.TINY};line-height:{dk.LH_TINY};"
    txt = f"display:block;margin-top:4px;font-size:17px;line-height:28px;color:#333;{SR.BODY_WRAP}"
    return "".join(
        f'<div style="background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:18px 16px;margin:0 0 8px;">'
        f'<span style="display:flex;align-items:center;gap:8px;{tag}"><b style="flex:1 1 auto;color:#111;">전문가 의견</b><span style="color:#6B7280;">{dk.esc(x["when"])}</span></span>'
        f'<span style="{txt}">{rich(x["said"], color)}</span>'
        f'<span style="display:block;margin-top:14px;padding-top:14px;border-top:1px solid #E2E8F0;{tag}font-weight:700;color:#111;">이번 주 확인할 것</span>'
        f'<span style="{txt}">{rich(x["check"], color)}</span></div>' for x in items)


def _num(v, n=2):
    return f"{v:,.{n}f}"


def start_section(b, market):
    """이번 주가 출발하는 자리 — 지수마다 종가 · 1년 고점 대비 · 몇 주 연속 상승(하락), 한국은 외국인 수급 · 원/달러. 예측 없이 지금 자리만.
    지수 = 1년 일봉(목업 자리 채우기 파일), 수급 · 환율 = 그 주 마지막 평일 묶음 figures."""
    import datetime as _dt
    import json as _json
    bars = _json.load(open(IDX_BARS if market == "kr" else IDX_BARS_US, encoding="utf-8"))
    rows = []
    for name, xs in bars.items():
        last = xs[-1]
        hi = max(xs, key=lambda r: r[4])
        gap = (last[4] / hi[4] - 1) * 100
        wk = {}   # 주마다 마지막 종가(월요일 날짜로 묶음)
        for r in xs:
            d = _dt.date.fromisoformat(r[0])
            wk[(d - _dt.timedelta(days=d.weekday())).isoformat()] = r[4]
        cl = [wk[k] for k in sorted(wk)]
        sign = 1 if cl[-1] >= cl[-2] else -1
        n = 1
        while n < len(cl) - 1 and (cl[-n - 1] - cl[-n - 2]) * sign > 0:
            n += 1
        where = "1년 가운데 가장 높은 자리" if hi[0] == last[0] else f'1년 고점({_num(hi[4])} · {md(hi[0])})보다 {abs(gap):.1f}% 낮은 자리'
        rows.append((EN.get(name, name), f'<b style="color:#111;">{_num(last[4])}</b>', f'{where}입니다. ' + (f'주간으로는 {n}주 연속 {"상승" if sign > 0 else "하락"}했습니다.' if n > 1 else f'지난주에 {"상승" if sign > 0 else "하락"}으로 돌아섰습니다.')))
    if market == "kr":
        fig = {f["name"]: f for f in b["week"].get("last_figures") or []}
        f20, seq = fig.get("외국인 순매수 코스피 20거래일 누적"), next((f for k, f in fig.items() if k.startswith("외국인 코스피 연속")), None)
        if f20:
            word = "순매도" if f20["v"] < 0 else "순매수"
            tail = f' 최근 {seq["v"]}거래일 연속 {seq["name"].split()[-1]}입니다.' if seq else ""
            rows.append(("외국인", f'<b style="color:#111;">{abs(f20["v"]) / 10000:.1f}조 원 {word}</b>', f'코스피 20거래일 누적입니다({md(f20["day"])} 기준).{tail}'))
        fx = next((f for f in b["week"].get("figures") or [] if f["name"] == "원/달러 환율"), None)
        if fx:
            rows.append(("원/달러", f'<b style="color:#111;">{_num(fx["v"], 1)}원</b>', f'지난주 {abs(fx["chg_week"]):.1f}원 {"올랐" if fx["chg_week"] > 0 else "내렸"}습니다.'))
    return SR.white_card("".join(watch_row(n, r, t, i == 0) for i, (n, r, t) in enumerate(rows)))


def SR_plain(v):
    """문장 속 업종 등락 — `5.56% 상승했습니다` (값이 없으면 빈 말)."""
    return "" if v is None else f'{abs(v):.2f}% {"상승" if v >= 0 else "하락"}했습니다.'


def earnings_card(e):
    """실적 발표 예정 — 이번 주 대형주 실적(묶음 calendar). 없는 주는 다음 첫 순서를 한 줄로."""
    body = "".join(f'<p style="margin:0;{SR.BODY_WRAP}font-size:17px;line-height:28px;color:#333;">{rich(t, "#111")}</p>' for t in ([e["after"]] if not e["items"] else e["items"]))
    return SR.white_card(f'<span style="display:block;padding:16px 14px;">{body}</span>')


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


def tail_section(t, us_last, color):
    idx = SR.index_row(us_last["indices"])
    body = SR.para(SR.who(SR.emph(SR.directional(dk.tint(dk.esc(t["body"]))), True, color)))
    sec = gsection(t["heading"], idx + body, "clock")
    k = sec.find("</h2>")   # 제목 줄 오른쪽 = `11.27 미국 종가`
    return sec[:k] + (f'<span style="margin-left:auto;font-size:{dk.TINY};line-height:{dk.LH_TINY};font-weight:400;color:#6B7280;white-space:nowrap;">'
                      f'{md(us_last["trade_date"])} 미국 종가</span>') + sec[k:]


def week_label(monday):
    """`11월 넷째 주` — 그 주 목요일이 든 달 · 그 달의 몇째 목요일인가(달을 걸친 주는 날이 더 많은 달로)."""
    import datetime as _dt
    th = _dt.date.fromisoformat(monday) + _dt.timedelta(days=3)
    return f'{th.month}월 {["첫째", "둘째", "셋째", "넷째", "다섯째"][(th.day - 1) // 7]} 주'


def icon_heads(html, col, first_gap=False):
    """소제목 = 칼럼 소제목 아이콘 꼴(기본형 원 30, 둘째 줄은 아래로 흐르고 아이콘은 첫 줄 가운데). 돌아보기 `한 주 분석` · 미리 보기 `이번 주 볼 것` 같이.
    first_gap = 소제목 위 여백 = TITLE_TOP (구획 제목을 뺀 돌아보기)."""
    KEEP = "word-break:keep-all !important;"   # 테마의 글자 단위 줄바꿈을 덮음 = 띄어쓰기에서 줄바꿈
    for x in col.get("drivers") or []:
        if not x.get("icon"):
            continue
        for i in range(1, 6):
            # 소제목 안 숫자에 방향 색(▲17%)이 입혀져도 찾도록 — 글자만 비교하고, 바꿀 때는 색 없는 소제목으로
            pat = re.compile(r'<span style="display:flex;align-items:center;gap:7px;"><span>' + f"{i}. " + r'((?:(?!</?span[ >]).|<span[^>]*>(?:[^<]|<span[^>]*>[^<]*</span>)*</span>)*?)</span>')
            hits = [m.group(0) for m in pat.finditer(html) if re.sub(r"<[^>]+>|[▲▼]", "", m.group(1)) == re.sub(r"[▲▼]", "", dk.esc(x["heading"]))]
            if not hits:
                continue
            old = hits[0]
            while old in html:   # 같은 글이 화면에 두 번 그려지는 자리까지 모두
                k = html.find(old)
                if first_gap:   # 한 주 분석 소제목 위 여백 = 구획 제목과 같은 TITLE_TOP — 그 소제목 칸(data-sub)의 여백만 바꿈
                    d = html.rfind("<div data-sub", 0, k)
                    tag = re.sub(r"margin:\d+px 0 10px;", f"margin:{TITLE_TOP}px 0 10px;", html[d:k], count=1)
                    html = html[:d] + tag + html[k:]
                    k = html.find(old)
                html = (html[:k] + '<span style="display:flex;align-items:flex-start;gap:7px;">'
                        f'<span style="flex:none;display:flex;align-items:center;height:29px;height:1lh;">{dk.soft_icon(x["icon"], 30)}</span>'
                        f'<span style="{KEEP}">{dk.esc(x["heading"])}</span>' + html[k + len(old):])
            break
    return html


def page(col, b, market, mood, banner=None):
    br = week_brief(b)
    deep0 = bool(col.get("thoughts"))
    if deep0:
        br["close"]["sectors"] = []
    _, html, _ = SR.render(dict(col, sectors=[], points=[], **({"takeaway": ""} if deep0 else {})), br, lists_live=False, mood_base=mood,
                           banner_url=banner, banner_alt="AI 생성 이미지")
    w = b["week"]
    basis_old = f'{md(w["to"])} {"미국" if col["slot"] == "am" else "한국"} 종가'
    review = col["kind"] == "week-review"
    import datetime as _dt
    monday = w["from"] if review else (_dt.date.fromisoformat(w["to"]) + _dt.timedelta(days=3)).isoformat()   # 미리 보기 = 다가오는 주
    html = html.replace(f">{basis_old}<", f'>{week_label(monday)}<', 1)   # 제목 줄 오른쪽 작은 글씨 = 몇째 주
    th = SR.MOOD_THEME[SR.mood_of(br["close"]["indices"]) or "flat"]
    h0 = html.find('<h2 data-headline="1"')   # 머리글 위 여백 +5 — 바깥 여백(margin)으로: 떠 있는 원 스크립트가 제목 칸 안 여백(padding-top)을 다시 잰다며 지우므로
    if h0 >= 0:
        e0 = html.find(">", h0)
        html = html[:h0] + html[h0:e0].replace("margin:0 0 22px;", "margin:5px 0 22px;", 1) + html[e0:]
    html = html.replace(f'<span style="color:{th["ink"]};">', f'<span style="color:{EMPH_INK};">')   # 한눈에 보기 · 분석 글의 색 글씨 강조도 검정 굵게
    i = html.find("data-idx-cell")   # 지수 칸(지난주 금요일 종가 대비) 뺌 — 머리글 바로 아래 첫 지수 칸 ~ 한눈에 보기 카드 앞
    if i > 0:
        a = html.rfind('<div data-cards="1"', 0, i)
        html = html[:a] + html[html.find('<div style="background:', i):]
    if review:
        deep = bool(col.get("thoughts"))   # 깊이 보는 새 짜임(12-03 사용자: 나열 말고 분석 · 전문가 의견 → 결과 판정 · 그래프 · 우리 기록의 경향 · 다음 주 지켜볼 것)
        html = html.replace(">장을 움직인 변수<", ">한 주 분석<" if deep else ">한 주를 움직인 변수<", 1)
        html = html.replace(">업종과 주요 종목<", ">한 주 업종 흐름<", 1)
        js = ""
        if deep:
            html = icon_heads(html, col, first_gap=True)
            h0 = html.find(">한 주 분석<")   # 구획 제목 없이 소제목부터
            if h0 > 0:
                a0 = html.rfind("<h2", 0, h0)
                html = html[:a0] + html[html.find("</h2>", h0) + len("</h2>"):]
            k = html.find("</h2>", html.find("data-headline")) + len("</h2>")   # 머리글 아래 = 대표 지수 1년 봉차트 한 칸(두 번째 지수로 바꿔 보기)
            import datetime as _d2
            prev_fri = (_d2.date.fromisoformat(w["from"]) - _d2.timedelta(days=3)).isoformat()
            html = html[:k] + (index_charts(w["to"], prev_fri) if market == "kr" else index_charts(w["to"], prev_fri, ("S&P 500", "나스닥"), IDX_BARS_US)) + html[k:]
            ch = col.get("charts") or {}
            for token, chart in (("@@CHART0@@", cum_chart(ch["cum"]) if ch.get("cum") else ""), ("@@CHART1@@", foreign_chart(ch["foreign"]) if ch.get("foreign") else idx_day_chart(ch["idx"]) if ch.get("idx") else "")):
                k = html.find(token)   # 문단을 그 자리에서 끊고 그래프를 끼운 뒤 같은 모양의 문단으로 잇는다
                if k < 0:
                    continue
                p0 = html.rfind("<p ", 0, k)
                p_open = html[p0:html.find(">", p0) + 1]
                html = html[:k].rstrip() + "</p>" + chart + '<div style="height:12px;"></div>' + p_open + html[k + len(token):]   # 그래프 ~ 이어지는 문단 12
            body, js = days_chart(b, col.get("day_notes") or {}, th)
            days = gsection("지수 변화 분석", body, "calendar")
            k = html.find('</p></div>', html.find('data-lead="1"')) + len('</p></div>')   # 순서 = 한눈에 보기 → 요일별 흐름 → 한 주 분석 → 주간 업종 → 전문가 의견 → 기록
            html = html[:k] + dk.fix_colons(days) + html[k:]
            days = ""
        else:
            days = section("요일별 흐름", days_card(b, market), "calendar", th["solid"])
        k = html.find('<div data-related')
        extra = sector_section(col, b, th) if deep else ""
        extra += gsection("이번 주 전문가 의견, 맞았을까", thoughts_card(col["thoughts"], th["ink"]), "scale") if deep else ""
        extra += ((gsection("Newfact 기록으로 본 한 주", records_card(col["records"], th), "news") if col.get("records") else "")
                  + days + (tail_section(col["tail"], b["us_last"], th["ink"]) if col.get("tail") and b.get("us_last") else "")
                  + (next_link() if col.get("next_link") else ""))
        html = html[:k] + dk.fix_colons(extra) + js + html[k:]
    else:
        html = html.replace(">장을 움직인 변수<", ">이번 주 볼 것<", 1)
        html = icon_heads(html, col)
        # 12-09 사용자: 일정 표 · 밤사이 미국 일정 표는 `이번 주 볼 것`과 겹친다 → 싣지 않고 볼 것 문장(요일 · 한국 시각 · 한국장 반응 때)으로 통일
        review_col = KR_REVIEW if market == "kr" else US_REVIEW   # 지난주 돌아보기 = 넘어온 질문의 출처
        extra = ""
        # 순서 = 이번 주 볼 것 → 일정과 닿는 업종 → 출발하는 자리 → 전문가들이 본 이번 주 → 넘어온 질문 → Newfact 기록 → 실적 발표 예정
        if col.get("watch"):
            extra += gsection("이번 주 일정과 닿는 업종", watch_section(col["watch"], b), "target")
        extra += gsection("이번 주가 출발하는 자리", start_section(b, market), "bars")
        if col.get("views"):
            extra += gsection("전문가들이 본 이번 주", views_card(col["views"], th["ink"]), "person")
        if col.get("carry"):
            c = carry_card(review_col, col["carry"], th["ink"])
            extra += gsection("지난주에서 넘어온 질문", c, "scale") if c else ""
        if col.get("records"):
            extra += gsection("이번 주 Newfact 기록", records_card(col["records"], th), "news")
        if col.get("earnings"):
            extra += gsection("실적 발표 예정", earnings_card(col["earnings"]), "bars")
        k = html.find('<div data-related')
        html = html[:k] + dk.fix_colons(extra) + html[k:]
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
        mood_ = SR.mood_of(week_brief(bundles[bn])["close"]["indices"]) or "flat"
        html = page(col, bundles[bn], market, md_, BANNERS[mood_])
        out = os.path.join(OUT, fn)
        title = "주간 시황" if col["kind"] == "week-review" else "주간 미리 보기"   # 12-09 사용자 결정: 미리 보기 편 제목 줄
        print(dk.write_mock(html, out, title) or "index.html 없음")   # 제목 줄 = 편 이름 + 오른쪽 작은 글씨 몇째 주(미리 보기 = 다가오는 주)
        if os.path.exists(out):
            float_wrap(out, SR.mood_of(week_brief(bundles[bn])["close"]["indices"]) or "flat")


# 배너 자리 채우기 — 장 분위기 색이 맞는 평일 목업 배너(상승 = 주황 · 하락 = 파랑 · 보합 = 보라). 주간 편 배너는 미리 만든 그림을 돌려 쓰기로(따로 정함)
BANNERS = {"up": "story-mock/images/commentary-2026-11-18-pm.webp", "down": "story-mock/images/commentary-2026-11-18-am.webp", "flat": "story-mock/images/commentary-2026-11-16-pm.webp"}
WAR = "../../war-map/output/"   # 만화 시황(쩐의 전쟁) 그림 · 원 그림 — 전장 일지 목업 폴더 것 그대로


def float_wrap(path, mood):
    """평일 만화 시황 목업(war-map/mock_float_story.py)의 상단 틀을 그대로 — 전체 메뉴 버튼 · 떠 있는 캐릭터 원 · 누르면 펼쳐지는 `쩐의 전쟁` 칸.
    일지 글 · 그림은 그 목업의 자리 채우기 그대로(주간 일지는 전장 일지 창 몫)."""
    import json
    sys.path.insert(0, os.path.join(BASE, "..", "war-map"))
    import mock_float_story as F
    img = {"down": "img/float_down_b.gif", "up": "img/float_up_b.gif", "flat": "img/float_mid_b.gif"}[mood]
    diary = F.diary_html().replace('src="img/', f'src="{WAR}img/')
    js = F.JS % {"D": F.D, "GUT": F.GUT, "GAP": F.GAP, "IMGSRC": WAR + img, "DIARY": json.dumps(diary, ensure_ascii=False)}
    css = F.CSS
    for old, new in zip(F.NAVY, F.PANEL[mood]):
        css = css.replace(old, new)
    h = open(path, encoding="utf-8").read()
    h = h.replace("</head>", css + "</head>", 1).replace("</body>", js + "</body>", 1)
    open(path, "w", encoding="utf-8").write(h)


if __name__ == "__main__":
    main()
