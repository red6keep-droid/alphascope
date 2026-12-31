"""내가 생각한 전망 시나리오 — 목업 (선별표 A 만).

    python experiments/my-forecast/mock_my_forecast.py   → output/mock_myfc_*.html (목업 서버 `my-forecast` 묶음)

화면 — 모두 같은 따로 페이지 하나 안의 화면(12-29 시안 정리 끝, 1차 = 성적표만 빼고 전부):
  mock_myfc_list.html         모아 보기 — 종류 탭 · 예상 전망 / 전망 결과 · 전망 줄(접어 둠) · 맞힌 줄 = 결과 상자(win_box) · `전망 적기` 버튼
  mock_myfc_open.html         전망을 연 화면 — 그 전망 + 같은 대상의 다른 전망(상승 쪽 · 하락 쪽 위아래) + 댓글
  mock_myfc_open-char.html    가상 투자자의 전망을 연 화면 — 세 문단 글(12-29 확정 형식), 다른 전망이 없으면 그 영역도 없음
  mock_myfc_mine.html         내 기록 / mock_myfc_report.html 성적표(2차)
  mock_myfc_grade.html        라벨 설명 / mock_myfc_grade-empty.html 전망이 없는 회원 · 로그인 안 한 방문자
  mock_myfc_join · leave      가입 동의 · 회원 탈퇴
  전망 적기 = mock_write_alts.py(대화 화면 mock_myfc_write-d.html)
가상 투자자 다섯 명의 글 · 종가 = char_samples.json(12-28 견본 6판 그대로).

과거 기록 `10번 중 n번` = 실제 일봉 최근 10년 · 기간 안에 종가가 한 번이라도 그 폭에 닿은 비율(기획 27 · 41번).
  지수 · 종목 = data/store/character/bars_*.pkl, 나스닥 · KODEX 반도체 · XLK = 야후 11년(11-30 계산, rates.json).
별명 · 근거 글 · 판정 결과는 예시 값. 인터넷 · AI 0. 기획 = 비공개 doc/기획/내가-생각한-전망-시나리오-기획.md 9절.
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "comments"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "daily-report"))
import design_kit as dk  # noqa: E402
import mock_comments as mc  # noqa: E402
import candle_chart  # noqa: E402 — 종목 페이지와 같은 봉차트(12-02 사용자: 종목 전망 줄에 우리 종목 그래프)
import cards  # noqa: E402 — 회색 질문 카드(가이드라인 7-1) = 증시 리포트와 같은 함수
from grade_icons import GRADE_ICON_CSS, icon  # noqa: E402 — 등급 아이콘 8개(11-30) — 캐릭터 · 왕관 · 그림 · 테마 틀을 댓글 목업과 같이 쓴다

OUT = os.path.join(HERE, "output")
RATES = json.load(open(os.path.join(HERE, "rates.json"), encoding="utf-8"))
MATS = json.load(open(os.path.join(HERE, "materials.json"), encoding="utf-8"))["m"]   # 근거 고르기 재료 — 실제 기록(build_materials.py), 재료가 없는 대상은 묶음 없이 적기 칸만
esc = lambda t: html.escape(str(t), quote=False)
AV = "../../comments/output/avatars/"
CHAR_PAGE = "../../comments/output/mock_comments_characters.html"
ME = "주린이탈출"

# 대상 — (이름, 종류, 찾기용 다른 이름 · 티커, 무엇으로 재나)
TARGETS = [
    ("S&P 500", "idx", "", ""), ("나스닥", "idx", "NASDAQ", ""), ("코스피", "idx", "KOSPI", ""), ("코스닥", "idx", "KOSDAQ", ""),
    ("삼성전자", "stk", "005930", ""), ("SK하이닉스", "stk", "000660 하이닉스", ""), ("엔비디아", "stk", "NVDA", ""),
    ("테슬라", "stk", "TSLA", ""), ("애플", "stk", "AAPL", ""),
    ("네패스", "stk", "033640", ""), ("태웅", "stk", "044490", ""),   # 작은 종목 예(11-30 시가총액 약 4,400억 · 3,600억)
]
# 업종 = industries.json — 미국 큰 업종 11 + 반도체(ETF), 한국 업종 ETF 5 + ETF 없는 우리 묶음(종목 3개 이상, 같은 비중 평균) · 최근 10년
IND = json.load(open(os.path.join(HERE, "industries.json"), encoding="utf-8"))
MKT = {"us": "미국", "kr": "한국"}
for _x in IND:
    _x["full"] = f'{MKT[_x["m"]]} {_x["name"]}'
    RATES[_x["full"]] = _x["r"]
    TARGETS.append((_x["full"], "ind", _x["alt"], _x["how"]))
RATE_KEY = {}
# 폭 단계 여덟 칸(3 ~ 50%) 과거 기록(build_rates.py) — 있는 대상은 옛 네 칸 위에 덮는다
try:
    for _n, _v in json.load(open(os.path.join(HERE, "rates_wide.json"), encoding="utf-8"))["r"].items():
        RATES.setdefault(_n, {}).update(_v)
except OSError:
    pass
PICK_MAX = 6   # 12-01 확정: 폭 선택지 = 그 대상 · 방향 · 기간의 지난 10년 기록이 10번 중 6번 이하인 폭만(낮은 것부터 네 칸)
STEPS = (3, 5, 7, 10, 15, 20, 30, 50)
KIND_NAME = {"idx": "지수", "ind": "업종", "stk": "개별 종목"}


def n10(target, up, pct, days):
    return RATES[RATE_KEY.get(target, target)][f"{'u' if up else 'd'}{pct}_{days}"]


MONTH = {20: 1, 40: 2, 60: 3}   # 화면 = 1 · 2 · 3개월 후까지, 과거 기록 = 20 · 40 · 60거래일(약 1 · 2 · 3개월)로 셈
UNTIL = {20: "12.30", 40: "1.30", 60: "2.28"}   # 오늘(11.30) 적으면 판정하는 날
# 전망 = (누가, 대상, 상승?, 폭, 기간, 언제까지, 상태, 근거)  상태: run 진행 중 · hit 맞음 · miss 틀림
FC = [
    ("실적부터보기", "SK하이닉스", True, 5, 20, "12.30", "run", "이익 예상이 한 달 새 4% 올랐어요. 증권사들이 다음 분기 숫자를 연달아 올려 잡고 있다는 뜻이에요. "
     "지난 분기 영업이익은 1년 전보다 632% 늘었고, 메모리 값도 몇 달째 오르는 중이에요. 업계 회사들의 벌이가 함께 나아지고 있어서 하이닉스 혼자 좋은 게 아니라는 점도 마음에 들어요. "
     "밤사이 미국에서 함께 움직이는 종목들이 올랐고, 최근 며칠 주가 흐름도 상승 쪽이에요. 다만 1년 동안 이미 많이 오른 종목이라 숨 고르기가 나올 수는 있어요. "
     "12월 4일 고용, 9일 금리, 10일 물가 발표가 이어지는데, 이 일정들이 큰 탈 없이 지나가면 실적 기대가 다시 주가를 끌어올릴 거라고 봐요. "
     "실적 발표 전까지 이 숫자가 그대로인지, 한 달 동안 매주 확인해 볼게요."),
    ("반대로생각", "SK하이닉스", False, 5, 20, "12.30", "run", "다들 상승 쪽을 볼 때, 외국인 돈은 5일째 빠졌어요. 반대쪽 지표가 맞을 수도 있지 않을까요?"),
    ("반도체곰", "SK하이닉스", True, 10, 40, "1.30", "run", "메모리 값이 두 달째 오르고 있고 다음 실적 발표까지 이 흐름이 이어질 것 같습니다."),
    ("밤샘미국장", "SK하이닉스", True, 5, 20, "12.30", "run", "밤새 미국 반도체 지수가 3% 올랐는데, 한국 반도체는 아직 덜 움직였더라고요."),
    ("신중한배당수집가", "SK하이닉스", False, 5, 40, "1.30", "run", "올해 너무 많이 올랐습니다. 연말에 차익 실현이 나올 때가 많았어요."),
    (ME, "삼성전자", True, 5, 20, "12.30", "run", "반도체 업종에 돈이 계속 들어오고 있어서 삼성전자도 따라갈 것 같아요."),
    ("반도체곰", "S&P 500", False, 5, 20, "11.26", "hit", "금리 발표 앞두고 기술주 쏠림이 너무 커 보였습니다. 한 번은 크게 흔들릴 거라고 봤어요."),
    ("느긋한개미", "엔비디아", True, 15, 60, "11.27", "hit", "데이터센터 매출이 계속 늘고 있어서 석 달 안에 15% 는 넘을 거라고 봤습니다."),
    ("거래량관찰", "테슬라", False, 10, 20, "11.25", "miss", "가격은 내렸는데 거래량은 평소의 절반! 따라 내릴 힘이 없을 수도 있어요."),
    ("숫자메모장", "코스피", True, 3, 20, "12.30", "run", "지난 10년 오늘 같은 날이 12번 있었고, 그중 8번은 20일 안에 3% 넘게 올랐습니다."),
    ("이티에프모으기", "한국 반도체 업종", True, 5, 20, "12.30", "run", "반도체 ETF 에… 실제 돈이 5일째 들어왔네요. 급할 건 없어요, 내일도 셀 거니까요."),
    ("분할매수러", "미국 기술 업종", False, 3, 20, "11.20", "miss", "빅테크 실적이 기대에 못 미칠 거라고 봤는데 틀렸네요."),
    ("뉴스읽는저녁", "나스닥", True, 5, 40, "1.30", "run", "관세 이슈가 확정 단계로 넘어갔다고 해요. 불확실성이 줄어든 쪽이에요."),
    (ME, "엔비디아", True, 7, 20, "11.24", "hit", "실적 발표가 좋으면 7% 는 금방 닿을 것 같아요."),
    (ME, "코스닥", False, 5, 20, "11.18", "miss", "2차전지 쪽이 약해서 코스닥도 빠질 줄 알았어요."),
    (ME, "애플", True, 5, 20, "11.21", "hit", "새 아이폰 판매가 생각보다 좋다는 기사가 많아서요."),
    (ME, "네패스", True, 10, 20, "11.19", "hit", "반도체 후공정 쪽에 새 주문 소식이 있어서 크게 움직일 것 같았어요."),
    ("차트탐험가", "태웅", True, 10, 20, "12.30", "run", "풍력 쪽 수주 소식이 이어지고 있어서 한 달 안에 10% 는 오를 것 같아요."),
]
# 가상 투자자의 전망(12-29 확정 형식) — 하루 치 견본 다섯 건. 과거 기록 n · 종가 · 등락도 그날 값
INV = {x["name"]: x for x in json.load(open(os.path.join(HERE, "char_samples.json"), encoding="utf-8"))}
for _x in INV.values():
    if _x["target"] not in {t[0] for t in TARGETS}:
        TARGETS.append((_x["target"], "stk", _x["sym"].split(".")[0], ""))
    RATES.setdefault(_x["target"], {})[f'{"u" if _x["up"] else "d"}{_x["pct"]}_{_x["days"]}'] = _x["n"]
    FC.append((_x["name"], _x["target"], _x["up"], _x["pct"], _x["days"], _x["until"], "run", _x["text"]))
KIND_OF = {t[0]: t[1] for t in TARGETS}


def written(f):
    """쓴 날(목업) — 판정하는 날(`12.30`)에서 기간(1 · 2 · 3개월)만큼 앞의 같은 날."""
    if f[0] in INV:
        return INV[f[0]]["wrote"]
    mo, d = map(int, f[5].split("."))
    mo -= MONTH[f[4]]
    while mo < 1:
        mo += 12
    return f"{mo}.{d}"

RARE = "드문 일을 맞힘"   # 10번 중 2번 이하였던 일을 맞힘 (12-29 확정)

STAR = ('<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true" style="flex:none;vertical-align:-1px;margin-right:3px;">'
        '<path d="M8 1.5l1.9 4.1 4.4.5-3.3 3 .9 4.4L8 11.3l-3.9 2.2.9-4.4-3.3-3 4.4-.5z" fill="#F4B942" stroke="#C9870F" stroke-width=".8" stroke-linejoin="round"/></svg>')

CSS = """<style>""" + GRADE_ICON_CSS + """
.mf{font-family:var(--report-font);}
.post-body .mf ul.mf-list{list-style:none;margin:0;padding:0;}
.mf-row[data-href]{cursor:pointer;}
.mf-row{display:block;margin:0 0 32px;padding:0;color:inherit;text-decoration:none;}   /* 외곽선은 차트 영역(.mf-chart)에만(12-30 사용자) — 전망끼리는 여백으로 가른다 */
.mf-list{padding-top:16px !important;}
.mf-row[hidden]{display:none;}
.mf-who{display:flex;align-items:center;gap:7px;min-height:24px;font-size:14px;line-height:20px;color:#333;}
.mf-who .cm-avatar{flex:none;width:24px;height:24px;border-radius:50%;overflow:hidden;display:inline-flex;}
.mf-who .cm-avatar img{width:24px;height:24px;border-radius:50%;transform:scale(1.06);}
.mf a.mf-nm,.mf a.mf-nm:visited{color:#111 !important;}
.mf-who .mf-nm{display:inline-flex;align-items:center;gap:2px;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:#111;text-decoration:none;}
.mf-who .mf-st{margin-left:auto;flex:none;}
.mf-t{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:10px 0 0;}
.mf-t b{font-size:16px;line-height:24px;font-weight:700;color:#111;}   /* 로고 35 · 사이 11 · 종목명 16/24 = 홈 화면 종목 줄(.home-cards)과 같게(12-30 사용자) */
.mf-dir{font-size:16px;line-height:24px;font-weight:700;}
.mf-up{color:#D93025;}.mf-dn{color:#1A73E8;}
.mf-when{margin:2px 0 0;font-family:var(--num);font-size:14px;line-height:20px;color:#6B7280;}
.mf-past{position:relative;margin:8px 0 0;font-size:14px;line-height:20px;color:#333;}
.mf-past b{font-family:var(--num);}
.mf-conf{display:inline-flex;flex:none;}
.mf-t b{display:inline-flex;align-items:center;}
.mf-t b img{vertical-align:0 !important;}
.mf-big{display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 10px;margin:4px 0 0;}
.mf-big .mf-dir{font-size:26px;line-height:32px;}
.mf-exp{font-size:17px;line-height:32px;font-weight:400;color:#6B7280;white-space:pre;}
.mf-past-li{position:relative;}.mf-past-li b{font-family:var(--num);}
.mf-facts em{width:12px;text-align:center;}
.mf-ev-h{margin:20px 0 6px;font-size:15px;line-height:22px;font-weight:700;color:#111;}.mf-fold summary+.mf-ev-h{margin-top:8px;}
.mf-ev-s{margin:12px 0 0;font-size:13px;line-height:18px;font-weight:700;color:#6B7280;}.mf-ev-h+.mf-ev-s{margin-top:0;}
.post-body .mf p.mf-ev-p{margin:0;font-size:15px;line-height:22px;color:#333;}
.mf-big .mf-when{margin:0;}
/* 그래프 = 관심 탭 두 칸씩과 같이 봉차트 그림만 */
.mf-chart [data-candle]>div:not(:has(>canvas)){display:none !important;}
.mf-chart [data-candle] canvas~:nth-child(2),.mf-chart [data-candle] canvas~:nth-child(3),.mf-chart [data-candle] canvas~:nth-child(5){display:none !important;}
.mf-chart [data-candle]{min-height:0 !important;}
/* 12-02 줄 아래 — 종목 그래프 · 시나리오 · 근거(접기) · 좋아요 · 싫어요 */
.mf-chart{position:relative;box-sizing:border-box;margin:14px 0 0;padding:10px 12px;border:1px solid #E2E8F0;border-radius:8px;background:#fff;width:0;min-width:100%;overflow:hidden;touch-action:pan-y;cursor:grab;user-select:none;-webkit-user-select:none;}
.mf-candle{margin:14px 0 0;}
.mf-candle > span{margin:0 !important;}   /* 봉차트 카드는 양쪽 5px 넓게 나오는데 전망 줄이 넘치는 것을 자름 — 줄 폭에 맞춰야 외곽선 네 면이 보임 */
.mfc-plot{width:100%;height:164px;}
.mfc-plot svg{max-width:none;}
.mfc-p{position:absolute;right:12px;top:10px;padding:1px 6px;border-radius:4px;background:rgba(255,255,255,.92);font-family:var(--num);font-size:13px;line-height:19px;font-weight:700;color:#111;pointer-events:none;}
.mfc-p[hidden]{display:none;}
.mf-t{flex-wrap:nowrap !important;}
.mf-t b{flex:0 1 auto;min-width:0;}.mf-t b img{flex:none;}.mf-tn{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}.mf-px,.mf-pc{flex:none;}   /* 긴 이름은 줄임표 — 가격 · 등락 · 펼치기 버튼은 그대로 */
.mf-px{font-family:var(--num);font-size:15px;line-height:22px;font-weight:400;color:#111;}
.mf-px.mf-up{color:#D93025;}.mf-px.mf-dn{color:#1A73E8;}   /* 가격 = 등락과 같은 색 */
.mf-d{margin-left:6px;font-family:var(--num);font-size:13px;line-height:20px;color:#6B7280;}
.mf-st{display:inline-flex;align-items:center;gap:6px;}
.mf-subtag{margin:0 0 6px;}.mf-subtag .mf-tagname{display:table;}
.mf-pc{font-family:var(--num);font-size:14px;line-height:22px;}
.mf-pc i{font-style:normal;font-size:10px;margin-right:2px;vertical-align:1px;}
.mf-full{flex:none;display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;margin:0;padding:0;border:1px solid #E2E8F0;border-radius:6px;background:#fff;cursor:pointer;}   /* 그래프가 페이지 폭을 밀어내지 않게 */
.mf-row{min-width:0;overflow:hidden;}
.mf-h{margin:16px 0 0;font-size:14px;line-height:20px;font-weight:700;color:#6B7280;}
.mf-body > .mf-why{margin-top:12px;}
.mf-why.is-story{-webkit-line-clamp:3;color:#333;font-size:16px;line-height:26px;}
.mf-fold{margin:12px 0 0;border-top:1px solid #E2E8F0;}
.mf-fold summary{display:flex;align-items:center;justify-content:space-between;min-height:44px;padding:8px 0 0;list-style:none;cursor:pointer;font-size:15px;line-height:22px;font-weight:700;color:#111;}
.mf-fold summary::-webkit-details-marker{display:none;}
.mf-fold summary b{font-family:var(--num);}
.mf-fold[open] summary svg{transform:rotate(180deg);}
.post-body .mf ul.mf-facts{list-style:none;margin:6px 0 0;padding:0;}
.mf-facts li{display:flex;align-items:flex-start;gap:6px;padding:8px 0;border-top:1px solid #F1F5F9;font-size:15px;line-height:22px;color:#333;}
.mf-facts li:first-child{border-top:0;}
.mf-facts li span{flex:1;min-width:0;}
.mf-facts em{flex:none;font-style:normal;font-size:12px;}.mf-facts em.is-up{color:#D93025;}.mf-facts em.is-dn{color:#1A73E8;}
.mf-facts small{flex:none;font-family:var(--num);font-size:13px;color:#6B7280;}
.mf-react{display:flex;align-items:center;gap:12px;margin:10px 0 0;padding:10px 0 0;border-top:1px solid #E2E8F0;}
.mf-sides{display:flex;flex-direction:column;align-items:flex-start;min-width:0;}
.mf-side-b{display:inline-flex;align-items:center;gap:5px;min-height:32px;margin:0;padding:4px 0;background:none;border:0;font:inherit;font-size:13px;line-height:20px;color:#333;cursor:pointer;text-align:left;-webkit-tap-highlight-color:transparent;}
.mf-side-b i{font-style:normal;font-size:9px;line-height:1;}
.mf-side-b span{font-family:var(--num);color:#6B7280;margin-left:1px;}
.mf-side-b[aria-pressed="true"]{font-weight:700;color:#111;}
.mf-side-b[aria-pressed="true"] span{color:#111;}
.mf-lk{display:inline-flex;gap:16px;margin-left:auto;flex:none;}
/* 12-02 밤: 목록 줄 = 접어 둠(이름 줄 · 자신감 · 종목 · `+5% 이상 상승이 예상됩니다`), 펼치면 날짜 · 그래프 · 시나리오 · 근거 · 버튼 */
.mf-row.is-fold .mf-body{display:none;}   /* 12-03: 기간(`12.30까지 (1개월)`)은 접힌 줄에도 보임 */
.mf-tog{flex:none;display:inline-flex;margin:0 0 0 auto;padding:0;background:none;border:0;cursor:pointer;}
.mf-tog > span{margin-left:0 !important;}
.mf-row:not(.is-fold) .mf-tog svg{transform:rotate(180deg);}
.mf-win{display:flex;align-items:center;justify-content:space-between;gap:10px;margin:10px 0 0;padding:10px 14px;border:1px solid #BBF7D0;border-radius:10px;background:#F0FDF4;}
.mf-win > span{display:flex;flex-direction:column;min-width:0;}
.mf-win-h{display:inline-flex;align-items:center;font-size:17px;line-height:24px;font-weight:700;color:#15803D;}
.mf-win-s{font-size:13px;line-height:19px;color:#6B7280;}
.mf-win-pt{flex:none;font-family:var(--num);font-size:30px;line-height:36px;font-weight:700;color:#15803D;}
.mf-win-pt span{font-size:16px;margin-left:1px;}
.mf-win.is-rare{border-color:#FDBA74;background:#FFF7ED;}
.mf-win.is-rare .mf-win-h,.mf-win.is-rare .mf-win-pt{color:#C2410C;}
.mf-win.is-rare .mf-win-h svg{width:17px;height:17px;}
.mf-pt.is-big{font-size:20px;line-height:24px;}
.mf-lab.is-big > span{font-size:17px !important;padding:5px 10px 4px !important;}
.mf-fsrow{display:flex;justify-content:flex-end;margin:8px 0 0;}
.mf-fsrow + .mf-chart{margin-top:8px;}
.mf-lab{margin:8px 0 0;}
.mf-why{margin:8px 0 0;font-size:15px;line-height:23px;color:#6B7280;display:-webkit-box;-webkit-line-clamp:1;-webkit-box-orient:vertical;overflow:hidden;}
.mf-ttl{margin:12px 0 0;font-size:17px;line-height:26px;font-weight:700;color:#111;}
.mf-ttl + .mf-why{margin-top:4px;}
.mf-why.is-full{white-space:pre-line;display:block;-webkit-line-clamp:unset;color:#333;font-size:16px;line-height:26px;}
.mf-fab{position:fixed;right:16px;bottom:84px;z-index:900;display:inline-flex;align-items:center;gap:6px;height:48px;padding:0 18px;border:1px solid #111;border-radius:24px;background:#fff;color:#111 !important;box-shadow:0 2px 10px rgba(0,0,0,.16);font-size:16px;font-weight:700;text-decoration:none;}
.mf-fab svg{width:18px;height:18px;}
/* 시안 상자 — 목업에서 고르는 자리(블로그엔 없음) */
.mf-alt{margin:28px 0 0;padding:14px 12px 6px;border:2px dashed #CBD5E1;border-radius:10px;background:#F8FAFC;}
.mf-alt h3{margin:0 0 4px;font-size:16px;line-height:24px;font-weight:700;color:#111;}
.mf-alt > p{margin:0 0 12px;font-size:13px;line-height:19px;color:#6B7280;}
.mf-tagname{display:inline-block;margin:0 0 6px;padding:2px 8px;border-radius:4px;background:#111;color:#fff;font-size:12px;line-height:18px;font-weight:700;}
.mf-tagname.is-sub{background:#64748B;}
.mf-alt-one{margin:0 0 14px;}
.mf-alt small{display:block;margin:4px 0 0;font-size:13px;line-height:19px;color:#6B7280;}
/* 같은 대상의 다른 전망 */
.mf-sec{margin:26px 0 0;}
.mf-sec h2{margin:0 0 10px;font-size:19px;line-height:28px;font-weight:700;color:#111;}
.mf-side{display:flex;align-items:baseline;gap:6px;margin:14px 0 6px;font-size:16px;line-height:24px;font-weight:700;}
.mf-side small{font-family:var(--num);font-size:13px;font-weight:400;color:#6B7280;}
.mf-mini{display:block;padding:10px 0;border-top:1px solid #E2E8F0;}
.mf-mini:first-of-type{border-top:0;}
.mf-mini .mf-t{margin:6px 0 0;}
.mf-mini .mf-t b{font-size:16px;line-height:24px;}
.mf-box + .mf-box{margin-top:8px;}
.mf-box{padding:0 12px;border:1px solid #E2E8F0;border-radius:8px;background:#fff;}
/* 적기 */
.mf-w-lab{margin:22px 0 8px;font-size:15px;line-height:22px;font-weight:700;color:#111;}
.mf-w-lab:first-child{margin-top:4px;}
.mf-chips{display:flex;flex-wrap:wrap;gap:6px;}
.mf-chip{margin:0;padding:8px 14px;border:1px solid #E2E8F0;border-radius:8px;background:#fff;font:inherit;font-size:15px;line-height:22px;color:#333;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.mf-chip[aria-pressed="true"]{border-color:#111;color:#111;font-weight:700;background:#F1F5F9;}
.mf-dirs{display:flex;gap:8px;}
.mf-dirs .mf-chip{flex:1;padding:12px 0;font-size:17px;font-weight:700;}
.mf-dirs .mf-chip[data-dir="up"][aria-pressed="true"]{border-color:#D93025;color:#D93025;background:#FEF2F2;}
.mf-dirs .mf-chip[data-dir="dn"][aria-pressed="true"]{border-color:#1A73E8;color:#1A73E8;background:#EFF6FF;}
.mf-pcts .mf-chip[hidden]{display:none;}
.mf-pcts .mf-chip[aria-pressed="true"]{border-color:#D93025;color:#D93025;background:#FEF2F2;}
.mf-pcts.is-dn .mf-chip[aria-pressed="true"]{border-color:#1A73E8;color:#1A73E8;background:#EFF6FF;}
.mf-find{position:relative;}
.mf-how{display:flex;gap:0;margin:0 0 10px;border:1px solid #E2E8F0;border-radius:8px;overflow:hidden;}
.mf-how button{flex:1;margin:0;padding:8px 0;border:0;background:#fff;font:inherit;font-size:15px;line-height:22px;color:#6B7280;cursor:pointer;}
.mf-how button+button{border-left:1px solid #E2E8F0;}
.mf-how button[aria-selected="true"]{background:#F1F5F9;color:#111;font-weight:700;}
.mf-grp{margin:12px 0 6px;font-size:14px;line-height:20px;font-weight:700;color:#6B7280;}
.mf-grp:first-child{margin-top:0;}
.mf-find input{display:block;width:100%;box-sizing:border-box;margin:0;padding:11px 12px;border:1px solid #E2E8F0;border-radius:8px;font:inherit;font-size:16px;line-height:24px;color:#111;background:#fff;}
.mf-find input:focus{outline:none;border-color:#111;}
.post-body .mf ul.mf-sugg{list-style:none;margin:6px 0 0;padding:0;border:1px solid #E2E8F0;border-radius:8px;background:#fff;}
.mf-sugg:empty{display:none;}
.mf-sugg li{display:flex;justify-content:space-between;gap:8px;padding:10px 12px;border-top:1px solid #E2E8F0;font-size:16px;line-height:24px;color:#111;cursor:pointer;}
.mf-sugg li:first-child{border-top:0;}
.mf-sugg li small{font-family:var(--num);font-size:13px;color:#6B7280;}
.mf-picked{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:11px 12px;border:1px solid #111;border-radius:8px;font-size:16px;line-height:24px;font-weight:700;color:#111;}
.mf-picked button{margin:0;padding:0;border:0;background:none;font:inherit;font-size:14px;font-weight:400;color:#6B7280;cursor:pointer;}
.mf-picked small{display:block;font-size:13px;line-height:19px;font-weight:400;color:#6B7280;}
.mf-result{margin:22px 0 0;padding:14px 12px;border-radius:10px;background:#F8FAFC;border:1px solid #E2E8F0;}
.mf-result p{margin:0;font-size:17px;line-height:26px;color:#111;}
.mf-result p.mf-sum{margin:0 0 6px;font-size:15px;line-height:22px;color:#333;}
.mf-result b{font-family:var(--num);}
.mf-w textarea{display:block;width:100%;box-sizing:border-box;min-height:130px;margin:0;padding:11px 12px;border:1px solid #E2E8F0;border-radius:8px;font:inherit;font-size:16px;line-height:26px;color:#333;resize:none;}
.mf-w textarea:focus{outline:none;border-color:#111;}
.mf-w ::placeholder{color:#94A3B8;}
/* 근거 고르기(12-01) — 세 스텝: 큰 분류(칸) → 세부(줄, 누르면 펼침) → 기록의 사실 한 줄(체크). 줄 전체가 누르는 자리 */
.mf-mats{margin:0 0 14px;}
.post-body .mf ul.mf-mat{list-style:none;margin:10px 0 0;padding:0;border:1px solid #E2E8F0;border-radius:8px;background:#fff;overflow:hidden;}
.mf-mat>li{border-top:1px solid #E2E8F0;}
.mf-mat>li:first-child{border-top:0;}
.mf-mat-n{display:flex;align-items:center;justify-content:space-between;gap:10px;width:100%;min-height:44px;box-sizing:border-box;margin:0;padding:10px 12px;border:0;background:none;font:inherit;font-size:16px;line-height:24px;color:#111;text-align:left;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.mf-mat-n:active{background:#F8FAFC;}
.mf-mat-n::after{content:"";flex:none;width:7px;height:7px;margin-right:3px;border-right:2px solid #94A3B8;border-bottom:2px solid #94A3B8;transform:rotate(45deg);}
.mf-mat-n[aria-expanded="true"]{font-weight:700;}
.mf-mat-n[aria-expanded="true"]::after{transform:rotate(-135deg);margin-top:5px;}
.mf-mat-l{display:flex;align-items:flex-start;gap:10px;min-height:44px;box-sizing:border-box;padding:10px 12px;background:#F8FAFC;border-top:1px solid #E2E8F0;font-size:15px;line-height:22px;color:#333;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.mf-mat-l>span{flex:1;min-width:0;}
.mf-mat.is-flat .mf-mat-l{background:#fff;border-top:0;font-size:16px;line-height:24px;}
.mf-mat.is-flat .mf-mat-l small{line-height:24px;}
.mf-mat.is-flat .mf-mat-l i{margin-top:3px;}
.mf-mat-s{display:block;margin-top:2px;font-size:14px;line-height:20px;color:#6B7280;}
.mf-mat-l em{font-style:normal;font-weight:700;margin-right:4px;}
.mf-mat-l em.is-up{color:#D93025;}.mf-mat-l em.is-dn{color:#1A73E8;}
.mf-mat-l small{flex:none;font-family:var(--num);font-size:13px;line-height:22px;color:#6B7280;}
.mf-mat-l i{flex:none;width:18px;height:18px;margin-top:2px;box-sizing:border-box;border:1px solid #CBD5E1;border-radius:4px;background:#fff;}
.mf-mat-l[aria-checked="true"]{color:#111;}
.mf-mat-l[aria-checked="true"] i{border-color:#111;background:#111 url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 18 18'%3E%3Cpath d='M4 9l3 3 7-7' fill='none' stroke='%23fff' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/16px 16px no-repeat;}
.post-body .mf ul.mf-got{list-style:none;margin:0 0 14px;padding:0;}
.mf-got:empty{display:none;}
.mf-got li{display:flex;align-items:flex-start;gap:8px;margin:6px 0 0;padding:9px 12px;border:1px solid #111;border-radius:8px;font-size:15px;line-height:22px;color:#111;}
.mf-got li:first-child{margin-top:0;}
.mf-got li span{flex:1;min-width:0;}
.mf-got li button{flex:none;width:22px;height:22px;margin:0;padding:0;border:0;background:none;font:inherit;font-size:18px;line-height:22px;color:#6B7280;cursor:pointer;}
.mf-w-sub{margin:0 0 6px;font-size:14px;line-height:20px;font-weight:700;color:#6B7280;}
.mf-send{display:block;width:100%;margin:18px 0 0;padding:12px 0;border:1px solid #111;border-radius:8px;background:#fff;font:inherit;font-size:17px;line-height:25px;font-weight:700;color:#111;cursor:pointer;}
.mf-send[disabled]{opacity:.4;cursor:default;}
.mf-small{margin:4px 0 0;font-size:13px;line-height:19px;color:#6B7280;}
.mf-st .mf-pt + span,.mf-st > span + span{margin-left:6px !important;}
.mf-result .mf-small{margin:8px 0 0;}
.mf-pt{margin-right:6px;font-family:var(--num);font-size:14px;color:#15803D;}
/* 등급 — 이름 옆 작은 글자 · 내 기록의 단계 줄 */
.mf a.mf-gr,.mf a.mf-gr:visited{color:#475569 !important;text-decoration:none;}
.mf-steps[data-href]{cursor:pointer;}
.mf-gr{flex:none;margin-left:2px;padding:1px 6px;border-radius:10px;background:#F1F5F9;font-size:12px;line-height:18px;color:#475569;white-space:nowrap;}
.mf-gr.is-big{display:inline-block;margin:0 0 0 8px;font-size:13px;line-height:20px;padding:1px 8px;vertical-align:3px;}
.post-body .mf ol.mf-steps{list-style:none;display:flex;flex-wrap:wrap;gap:6px 0;margin:14px 0 0;padding:0;}
.mf-steps li{display:flex;align-items:center;font-size:13px;line-height:20px;color:#94A3B8;}
.mf-steps li+li::before{content:"›";margin:0 6px;color:#CBD5E1;}
.mf-steps li.is-done{color:#475569;}
.mf-steps li.is-on{color:#111;font-weight:700;}
/* 내 기록 */
.mf-me{display:flex;align-items:center;gap:10px;margin:4px 0 0;}
.mf-me>b{font-size:19px;line-height:28px;color:#111;}
.mf-me>img{width:48px;height:48px;border-radius:50%;}   /* > = 프로필 그림만 — 옛 `.mf-me img` 가 라벨 아이콘 그림까지 48 로 키워 깨져 보였다(12-02) */
.mf-me .mf-gr{cursor:pointer;display:inline-flex;align-items:center;}   /* 이름 · 라벨 = 세로 가운데(12-02 사용자 확인 요청) */
.mf-gr.is-big{margin:0 !important;vertical-align:0 !important;}
.mf-open-row{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:0 0 16px;padding:12px 14px;border:1px solid #E2E8F0;border-radius:10px;background:#fff;}
.mf-open-row b{display:block;font-size:16px;line-height:24px;color:#111;}
.mf-open-row small{display:block;font-size:13px;line-height:19px;color:#6B7280;}
.mf-sw{flex:none;position:relative;width:46px;height:28px;margin:0;padding:0;border:0;border-radius:14px;background:#CBD5E1;cursor:pointer;transition:background .15s;}
.mf-sw i{position:absolute;left:3px;top:3px;width:22px;height:22px;border-radius:50%;background:#fff;box-shadow:0 1px 2px rgba(0,0,0,.2);transition:left .15s;}
.mf-sw[aria-checked="true"]{background:#111;}.mf-sw[aria-checked="true"] i{left:21px;}
.mf-pg{display:flex;align-items:center;justify-content:center;gap:4px;margin:18px 0 0;}
.mf-pn,.mf-pa{display:inline-flex;align-items:center;justify-content:center;min-width:40px;height:40px;margin:0;padding:0 6px;border:1px solid transparent;border-radius:8px;background:none;font:inherit;font-family:var(--num);font-size:16px;line-height:24px;color:#6B7280;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.mf-pn[aria-current="page"]{border-color:#111;color:#111;font-weight:700;}   /* 지금 쪽 = 실행 버튼 꼴(1px #111 굵게, 가이드라인 10절) */
.mf-pa{color:#111;}.mf-pa[disabled]{color:#CBD5E1;cursor:default;}
/* 내 시나리오 기록 = 목록(12-02 사용자: 많아질 수 있으니 한 줄씩 · 쓴 날 순 · 내 이름 반복 없음 · 누르면 그 기록 글 화면 → 댓글) */
.mf-mon{margin:22px 0 6px;font-size:15px;line-height:22px;font-weight:700;color:#6B7280;}
.post-body .mf ul.mf-rec{list-style:none;margin:0;padding:0;border-top:1px solid #E2E8F0;}
.mf a.mf-ri,.mf a.mf-ri:visited{display:flex;align-items:center;gap:10px;min-height:44px;padding:12px 2px;border-bottom:1px solid #E2E8F0;color:#111 !important;text-decoration:none;-webkit-tap-highlight-color:transparent;}
.mf a.mf-ri:active{background:#F8FAFC;}
.mf-rd{flex:none;width:40px;white-space:nowrap;font-family:var(--num);font-size:14px;line-height:20px;color:#6B7280;}
.mf-rm{flex:1;min-width:0;}
.mf-r1{display:flex;align-items:center;gap:6px;font-size:16px;line-height:24px;white-space:nowrap;overflow:hidden;}
.mf-r1 b{font-weight:700;color:#111;overflow:hidden;text-overflow:ellipsis;}
.mf-r1 .mf-dir{font-size:15px;}
.mf-r2{margin:2px 0 0;font-family:var(--num);font-size:13px;line-height:19px;color:#6B7280;}
.mf-rs{flex:none;display:flex;align-items:center;gap:6px;}
.mf-rs .mf-pt{margin:0;}
.mf-rw{font-family:var(--num);font-size:13px;line-height:19px;color:#6B7280;}
.mf-ri::after{content:"";flex:none;width:7px;height:7px;border-top:1.5px solid #94A3B8;border-right:1.5px solid #94A3B8;transform:rotate(45deg);margin:0 4px 0 0;}
.mf-me b{font-size:19px;line-height:28px;color:#111;}
.post-shell .post-nav,.post-shell.ends-text .post-nav{border-bottom:0 !important;}
</style>"""

PEN = ('<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
       '<path d="M10.5 2.5l3 3L6 13H3v-3z"/><path d="M9 14h4.5"/></svg>')


# 등급 8단계(11-30 사용자 확정) — 많이 맞힐수록 위로. 목업의 회원 등급은 예시, 캐릭터는 등급 없음(초안)
GRADES = ["작가 지망생", "신인 작가", "초보 다큐 감독", "전문 다큐 감독", "흥행 감독", "백만 감독", "천만 감독", "거장"]
GRADE_OF = {ME: 0, "반도체곰": 2, "느긋한개미": 5, "신중한배당수집가": 4, "분할매수러": 1, "차트탐험가": 7}


def grade_icon(g, w=18):
    """별명 옆 등급 아이콘 — 누르면 테마 툴팁 창(제목 = 숨은 등급 이름, 내용 = 몇 단계 · 오르는 법 한 줄)."""
    tip = f"8단계 중 {g + 1}단계입니다.&#10;전망을 맞힐수록 올라갑니다. 자세한 내용은 라벨 설명 화면에서 볼 수 있습니다."
    return (f'<span class="mf-gi"><span class="gi-name">{GRADES[g]}</span>'
            f'<span data-tip="{tip}" tabindex="0" role="button" aria-label="{GRADES[g]} — 8단계 중 {g + 1}단계" class="gi-tap">{icon(g, w)}</span></span>')


def term(days, until):
    """전망 기간 — `1개월 (1.28)`(12-30 사용자: 날짜는 점으로 · 괄호 · `까지` 를 쓰지 않음)."""
    return f"{MONTH[days]}개월 ({until})"


def grade_link(g, w=18):
    """별명 옆 등급 아이콘 — 누르면 라벨 설명 화면(12-30 사용자: 팝업 말고 페이지). 발행 코드는 아직 grade_icon(툴팁)을 쓴다."""
    return (f'<span class="mf-gi"><a class="gi-link" href="mock_myfc_grade.html" aria-label="{GRADES[g]} — 라벨 설명 보기" style="display:inline-flex;align-items:center;text-decoration:none;">{icon(g, w)}</a></span>')


def who(name):
    av = INV[name]["ava"] if name in INV else mc.ava_of(name)
    img = f'<span class="cm-avatar"><img src="{AV}{av}.webp" alt="" width="24" height="24"></span>'
    if name in mc.CHAR or name in INV:
        crown = mc.CROWN.replace('width="14" height="14"', 'width="18" height="18"')
        return f'{img}<a class="mf-nm" href="{CHAR_PAGE}#{name}">{esc(name)}{crown}</a>'
    href = "mock_myfc_mine.html"   # 별명을 누르면 그 사람 기록(목업 = 내 기록 화면 하나)
    return f'{img}<a class="mf-nm" href="{href}">{esc(name)}</a>{grade_link(GRADE_OF.get(name, 0), 20)}'


def status(st):
    """12-02 사용자: 기다리는 중은 모든 진행 중 전망이 같으니 라벨 없음 — 맞음 · 틀림만."""
    return {"run": "", "hit": dk.pill("맞음", "good", bare=True),
            "miss": dk.pill("틀림", "area", bare=True)}[st]


# 작은 종목 = 시가총액이 코스피 100위 선 아래(11-30 확정 — 캐릭터 대상과 같은 선) → 전망은 적지만 점수 · 등급 · 순위에 안 셈
SMALL = {"네패스", "태웅"}
SMALL_LINE = "시가총액이 작은 종목이라 점수에는 들어가지 않습니다"
SMALL_WRITE = "시가총액이 작은 종목이라 점수 · 라벨에는 들어가지 않습니다. 전망은 그대로 남고 맞음 · 틀림도 똑같이 가립니다."


def pts(n, st, tgt=""):
    """맞힌 전망이 받은 점수 = 기본 1 + 가산점 = 10 − n (11-30 확정). 틀림 · 기다리는 중 · 작은 종목 = 표시 없음."""
    return f'<b class="mf-pt">+{10 - n}점</b>' if st == "hit" and tgt not in SMALL else ""


def past_tip(f, n):
    """`과거 기록 10번 중 n번` 툴팁 — 뜻 한 문장 + 작은 종목이면 점수에 안 들어가는 까닭 (11-30 사용자: 설명 문장은 툴팁으로)."""
    _, tgt, up, pct, days, _, _, _ = f
    t = f"{tgt} 지난 10년 기록으로 보면, {MONTH[days]}개월 안에 {'+' if up else '−'}{pct}% 이상 {'상승' if up else '하락'}한 일은 10번 중 {n}번 있었습니다."
    return t + ("\n" + SMALL_LINE + "." if tgt in SMALL else "")


def title_line(f, fold=False):
    """12-02 사용자: 대상 줄(로고 + 이름 + 현재가 · 등락) → 줄 바꿔 `+5%` 만 24px · `이상 상승이 예상됩니다` 는 17px 한 글꼴 · 그 오른쪽에 `1개월 (1.28)`(12-30). `▲5%` 왼쪽 = 로고 왼쪽 끝, 글자 크기 = OPEN_CSS.
    12-02 밤: 목록 줄은 접어 둠 — 이름 줄 오른쪽 = 접기 버튼(펼치면 지금 모양)."""
    _, tgt, up, pct, days, until, st, _ = f
    exp = (f'{"상승" if up else "하락"}이 예상됩니다' if st == "run" else f'{"상승" if up else "하락"}을 예상했습니다')   # 12-03: 결과 나온 줄 = 지난 말
    lg = "" if tgt not in SYMS else dk.ticker_logo(SYMS[tgt], 22) if fold else dk.ticker_logo(SYMS[tgt], 35).replace("margin-right:6px;", "margin-right:11px;")   # 목록 카드 = 22, 연 화면 = 홈 종목 줄과 같은 35(12-30 사용자)
    tog = (f'<button type="button" class="mf-tog" data-mf-tog aria-expanded="false" aria-label="{esc(tgt)} 전망 펼치기">{dk.fold_btn()}</button>' if fold
           else f'<span class="mf-st" style="margin-left:auto;flex:none;font-size:14px;line-height:20px;">{"" if st == "hit" else status(st)}<span class="mf-d">{written(f)}</span></span>')   # 연 화면 = 쓴 날짜를 이 줄 끝에
    return (f'<div class="mf-t"><b>{lg}<span class="mf-tn">{esc(tgt)}</span></b>{price_tag(tgt, INV.get(f[0]))}{tog}</div>'
            f'<div class="mf-big"><span><span class="mf-dir {"mf-up" if up else "mf-dn"}">{dk.tri_span(up, 26)}{pct}%</span><span class="mf-exp"> 이상 {exp}</span></span>'
            f'<span class="mf-when">{term(days, until)}</span></div>')


def win_box(f, n):
    """맞힌 전망 결과 상자(12-29 확정) — 맞힌 줄 아래 결과 상자: 왼쪽 `맞힘`(드문 일이면 ★ 드문 일을 맞힘) + 과거 기록 한 줄, 오른쪽 점수 크게."""
    tgt = f[1]
    big = n <= 2
    head = f'{STAR}{esc(RARE)}' if big else "맞음"
    sub = f"과거 기록 10번 중 {n}번{'만' if big else ''} 있던 일"
    pt = "" if tgt in SMALL else f'<b class="mf-win-pt">+{10 - n}<span>점</span></b>'
    return (f'<div class="mf-win{" is-rare" if big else ""}"><span><b class="mf-win-h">{head}</b><span class="mf-win-s">{sub}</span></span>{pt}</div>')


def row(f, link=True):
    """전망 줄. link = 목록(접어 둠, 누르면 연 화면) / False = 연 화면 맨 위(전부 펼침). 맞힌 전망은 점수 · 맞음을 결과 상자 하나로."""
    name, tgt, up, pct, days, until, st, why = f
    n = n10(tgt, up, pct, days)
    page = "open-char" if name in INV else "open"
    href = f' data-href="mock_myfc_{page}.html"' if link else ""
    return (f'<li class="mf-row{" is-fold" if link else ""}"{href} data-kind="{KIND_OF[tgt]}" data-res="{"run" if st == "run" else "done"}">'
            + (f'<div class="mf-who">{who(name)}{conf_line(f)}<span class="mf-st">{"" if st == "hit" else status(st)}<span class="mf-d">{written(f)}</span></span></div>' if link else "")   # 연 화면 = 이름 줄은 제목 줄에 있음
            + title_line(f, fold=link) + (win_box(f, n) if st == "hit" else "") + body_parts(f, not link) + '</li>')


# 자신감 = 라벨(12-02 사용자: 점 세 개 말고 `자신해요` · `잘 모르겠어요` 같은 라벨). 재미용 — 점수 · 판정에 안 씀
CONF_NAME = {1: "살짝이요", 2: "꽤 자신 있어요", 3: "확신해요!"}   # 12-02 밤: 전망 글쓰기 과정의 고르는 말 그대로(헌법 제10조)
CONF_KIND = {1: "neutral", 2: "uncertain", 3: "positive"}   # 단계마다 색 — 회색 · 주황 · 빨강(세질수록 진하게)
CONF_OF = {0: 2, 1: 3, 2: 2, 3: 1, 4: 2, 5: 1, 6: 3, 7: 3, 8: 2, 9: 1, 10: 2, 11: 1, 12: 1, 13: 3, 14: 2, 15: 2, 16: 3, 17: 3}   # FC 번호 → 자신감(예시)


def conf_line(f):
    """자신감 = 빨간 라벨(positive) · 이름 줄 오른쪽(12-02 사용자)."""
    if f[0] in INV:   # 가상 투자자 = AI 가 고르고 근거 줄로 확인한 자신감(12-30 — 옛 견본처럼 칸이 없으면 라벨 없음)
        c = INV[f[0]].get("conf")
        if not c:
            return ""
    else:
        c = CONF_OF[FC.index(f)]
    return f'<span class="mf-conf">{dk.pill(CONF_NAME[c], CONF_KIND[c], bare=True)}</span>'


# 시나리오 근거 = 전망 글쓰기에서 고른 기록 속 사실(materials.json, 실제 기록 · 날짜). 예시 = 그 대상 재료 중 전망 방향과 같은 쪽 두 줄.
# 재료가 없는 대상(작은 종목 · 업종 일부)은 근거 없이 시나리오만. 근거 줄 = 방향 ▲▼ + 사실 + 날짜(오른쪽)
MAT_LABEL = {"밤사이 미국 증시": "증시 데이터", "한국 증시 흐름": "증시 데이터", "큰 흐름": "증시 데이터", "투자자 예탁금": "수급", "업계 경기": "경제 지표", "메모리 값": "경제 지표", "제품 값": "경제 지표",
             "생산": "경제 지표", "판매": "경제 지표", "회사들 벌이": "실적", "업계로 오는 돈": "수급", "지난 분기 실적": "실적", "매출": "실적", "이익 예상": "증권사", "외국인": "수급",
             "증권사 목표 주가": "증권사", "증권사 의견": "증권사", "증권사 평균 목표 주가": "증권사", "유명 인물 발언": "발언", "최근 1년": "증시 데이터", "최근 며칠": "증시 데이터", "평균 가격과 견주면": "증시 데이터"}


def mat_label(n):
    """materials.json 의 재료 이름 → 출처 라벨(원인 카드와 같은 아홉 가지 가운데). 표에 없으면 경제 발표 일정 = 경제 지표, 만기 = 증시 데이터, 그 밖(기사 이름) = 뉴스."""
    return MAT_LABEL.get(n) or ("경제 지표" if n.endswith(("발표", "금리 결정")) and n[:2].isdigit() else "증시 데이터" if n.endswith("만기") else "뉴스")


def src_pills(k):
    """출처 라벨 — `증권사 · 방송` 처럼 둘이면 라벨 둘을 나란히."""
    return dk.pill_row("".join(dk.pill(x, "neutral", bare=True) for x in k.split(" · ")))


def same_side(inv):
    """가상 투자자 전망의 같은 쪽 근거 — 글에 쓴 줄 먼저, 다음 같은 쪽의 다른 종류 재료(12-30 사용자: 뉴스 · 방송 · 공시 · 증권사 · 발언이 다 재료)."""
    return inv["ev"].get("same", []) + inv["ev"].get("more", [])


def fact_li(d, text, k):
    """근거 한 줄 — 날짜 · 내용 · 바로 뒤 라벨(회원 전망과 가상 투자자 전망이 같은 꼴)."""
    return f'<li><small>{d}</small><span>{esc(text)}{f" {src_pills(k)}" if k else ""}</span></li>'


def facts(tgt, up, many=False):
    if many:
        out = []
        for grp in MATS.get(tgt, []):
            for it in grp["i"]:
                if it.get("h"):   # 기사에서 고른 근거 = 2차
                    continue
                for l in it["l"]:
                    if l["s"] == ("up" if up else "dn"):
                        out.append({**l, "k": mat_label(it["n"])})
                    elif l.get("vu" if up else "vd"):
                        out.append({"s": "up" if up else "dn", "t": l["vu" if up else "vd"], "d": l["d"], "k": mat_label(it["n"])})
        return out[:10]
    out = []
    for grp in MATS.get(tgt, []):
        for it in grp["i"]:
            if it.get("h"):   # 기사에서 고른 근거 = 2차
                continue
            for l in it["l"]:
                if l["s"] == ("up" if up else "dn"):
                    out.append({**l, "k": mat_label(it["n"])})
    return out[1:3] if len(out) > 2 else out[:2]


BARS = {}


def bars_of(tgt):
    """종목 봉차트 자료 — data/store/character 일봉(최근 2년). 지수 · 업종은 그래프 없음(12-02: 종목만)."""
    sym = SYMS.get(tgt)
    if not sym:
        return None
    if not BARS:
        import pickle
        for m in ("kr", "us"):
            p = os.path.join(HERE, "..", "..", "data", "store", "character", f"bars_{m}.pkl")
            if os.path.exists(p):
                BARS.update(pickle.load(open(p, "rb")))
        BARS.setdefault("", None)
    if sym not in BARS:      # 일봉 캐시(깃 밖)가 없는 컴퓨터 — 그 종목만 받아 그림
        import yfinance
        df = yfinance.Ticker(sym).history(period="2y", auto_adjust=False)
        BARS[sym] = df.rename(columns=str.lower) if len(df) else None
    df = BARS.get(sym)
    if df is None:
        return None
    df = df.tail(candle_chart.DAYS)
    return [{"day": str(d)[:10], "open": float(r.open), "high": float(r.high), "low": float(r.low), "close": float(r.close), "volume": float(r.volume)} for d, r in df.iterrows()]


SYMS = {"삼성전자": "005930.KS", "SK하이닉스": "000660.KS", "엔비디아": "NVDA", "테슬라": "TSLA", "애플": "AAPL", "네패스": "033640.KQ", "태웅": "044490.KQ"}
SYMS.update({x["target"]: x["sym"] for x in INV.values() if x["sym"]})


def thumb(src, w=330, H=164):
    """전망 줄의 작은 봉차트 — 봉 칸 · 몸통 · 보이는 봉 수는 종목 페이지 봉차트(candle_chart.js)와 같게(12-30 사용자: 너무 촘촘함 · 우리 봉차트와 같게):
    봉 한 칸 7(DEF_SLOT) · 많아야 최근 60봉(VIEW.D — 넓은 화면은 칸이 넓어짐) · 몸통 = 칸의 0.7(홀수). 이동평균 20 · 60 · 격자 · 날짜(13봉마다) · 높이 164 는 그대로. 지난 구간은 옆으로 밀어 본다."""
    SLOT, AX = max(7, w / 60), 16
    BW = max(3, min(int(SLOT) - 2, int(SLOT * .7))); BW -= 1 - BW % 2
    h = H - AX
    n = min(60, int(w // SLOT), len(src))
    off = len(src) - n
    v = src[off:]
    lo = min(b[3] for b in v); hi = max(b[2] for b in v); rg = (hi - lo) or 1
    Y = lambda p: round((5 + (h - 10) * (1 - (p - lo) / rg)) * 10) / 10
    X = lambda i: i * SLOT + SLOT / 2
    g, tx, STEP = "", "", 13
    for q in (1, 2, 3):
        g += f"M0 {round(h * q / 4) + .5}H{w}"
    for i, b in enumerate(v):
        if (off + i) % STEP:
            continue
        x = round(X(i)) + .5
        g += f"M{x} 0V{h}"
        pv = src[off + i - STEP] if off + i - STEP >= 0 else None
        ny = pv and pv[0][:4] != b[0][:4]
        lab = (b[0][2:4] + "/" if ny else "") + b[0][5:7] + "/" + b[0][8:10]
        ed = 26 if ny else 16
        if ed < x < w - ed:
            tx += f'<text x="{x}" y="{h + 13}" text-anchor="middle" font-size="12" fill="#6B7280"{" font-weight=\"700\"" if ny else ""}>{lab}</text>'
    g += f"M0 {h + .5}H{w}"
    o = f'<path d="{g}" stroke="#ECF0F5" stroke-width="1" fill="none"/>' + tx
    for pn, col in ((20, "#E5534B"), (60, "#F08C2E")):
        d = ""
        for i in range(n):
            j = off + i
            if j < pn - 1:
                continue
            y = Y(sum(src[k][4] for k in range(j - pn + 1, j + 1)) / pn)
            if 0 <= y <= h:
                d += ("L" if d else "M") + f"{X(i)} {y}"
        if d:
            o += f'<path d="{d}" fill="none" stroke="{col}" stroke-width="1" opacity=".8"/>'
    wu = wd = wf = bu = bd = ""
    for i, b in enumerate(v):
        x = round(X(i)) + .5
        t1 = f"M{x} {Y(b[2])}V{Y(b[3])}"
        y1, y2 = Y(max(b[1], b[4])), Y(min(b[1], b[4]))
        if y2 - y1 < 1:
            y2 = y1 + 1
        r = f"M{x - BW / 2} {y1}h{BW}V{y2}h-{BW}z"
        if b[4] > b[1]:
            wu += t1; bu += r
        elif b[4] < b[1]:
            wd += t1; bd += r
        else:
            wf += t1 + f"M{x - BW / 2} {y1 + .5}h{BW}"
    o += (f'<path d="{wu}" stroke="#d93025" stroke-width="1"/><path d="{wd}" stroke="#1a73e8" stroke-width="1"/><path d="{wf}" stroke="#9CA3AF" stroke-width="1"/>'
          f'<path d="{bu}" fill="#d93025"/><path d="{bd}" fill="#1a73e8"/>')
    return f'<svg viewBox="0 0 {w} {H}" width="100%" aria-hidden="true" style="display:block;">{o}</svg>'


def dec_of(tgt):
    return 0 if SYMS[tgt].endswith((".KS", ".KQ")) else 2


def chart(tgt):
    """전망 줄의 그래프 = 종목 페이지 봉차트 카드 그대로(12-30). 아래 두 줄은 옛 작은 봉차트(thumb · MFC_JS) 설명 — 코드는 남아 있으나 쓰지 않는다.
    누르면 그날에 검은 세로선 · 밀거나 누르는 동안 오른쪽 위에 가격만(고정 자리). 날짜 = 블로그 숫자 중 가장 작은 10px(세로축 숫자와 같게)."""
    b = bars_of(tgt)
    if not b:
        return ""
    inv = next((x for x in INV.values() if x["target"] == tgt), None)
    if inv:   # 견본 글을 쓴 날까지만(그 뒤 봉이 있으면 글 위 가격과 그래프 끝 값이 달라짐)
        m, d = inv["wrote"].split(".")
        b = [x for x in b if x["day"][5:] <= f"{int(m):02d}-{int(d):02d}" or x["day"][:4] < b[-1]["day"][:4]] or b
    # 12-30 사용자 `종목 페이지 봉차트를 통째로` — 종목 페이지와 같은 봉차트 카드(candle_chart.card: 가격 축 · 일 · 주 · 월 · 이동평균 · 전체 화면). 제목 줄은 뺌(전망 줄이 제목).
    return f'<div class="mf-candle">{candle_chart.card(tgt, b, dec_of(tgt), title="")}</div>'


def price_tag(tgt, inv=None):
    """이름 옆 현재가 · 오늘 등락(마지막 종가 · 앞날 대비) — 목업 = 저장된 일봉 마지막 날."""
    b = bars_of(tgt)
    if not b or len(b) < 2:
        return ""
    c, r = (inv["close"], inv["chg"]) if inv else (b[-1]["close"], (b[-1]["close"] / b[-2]["close"] - 1) * 100)
    kr = dec_of(tgt) == 0
    px = f"{c:,.0f}원" if kr else f"${c:,.2f}"
    cls = "mf-up" if r > 0 else "mf-dn" if r < 0 else ""
    tri = "▲" if r > 0 else "▼" if r < 0 else ""
    return f'<span class="mf-px {cls}">{px}</span><span class="mf-pc {cls}"><i>{tri}</i>{abs(r):.2f}%</span>'


FS_ICON = ('<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#111" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
           '<path d="M10 2h4v4M14 2l-4 4M6 2H2v4M2 2l4 4M10 14h4v-4M14 14l-4-4M6 14H2v-4M2 14l4-4"/></svg>')   # 관심 탭 · 종목 봉차트 전체 화면과 같은 그림

# 작은 봉차트(봉 칸 · 봉 수 = 종목 페이지 봉차트와 같게, 12-30) — 밀기 · 누르기 · 오른쪽 위 고정 가격 · 전체 화면(종목 페이지 봉차트 candle_chart.js)
MFC_JS = """<script>(function(){
var UP='#d93025',DN='#1a73e8',SLOT=7,BW=3,AX=16,H=164,MAXN=60;   /* 칸 7 · 많아야 60봉 = 종목 페이지 봉차트(candle_chart.js DEF_SLOT · VIEW.D)와 같게 */
function fmt(x,d){return x.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});}
var ALL=[];
[].forEach.call(document.querySelectorAll('[data-mfc]'),function(box){
 var D=JSON.parse(box.getAttribute('data-mfc')),src=D.b,pl=box.querySelector('.mfc-plot'),lab=box.querySelector('.mfc-p'),pan=0,sel=-1,pin=false,n=0,off=0,v=[];
 function price(b){return (D.dec?'$':'')+fmt(b[4],D.dec)+(D.dec?'':'원');}
 function draw(){var w=pl.clientWidth;if(!w)return;var h=H-AX;SLOT=Math.max(7,w/MAXN);BW=Math.max(3,Math.min(Math.floor(SLOT)-2,Math.floor(SLOT*.7)));if(BW%2===0)BW-=1;n=Math.min(MAXN,Math.floor(w/SLOT),src.length);var mx=src.length-n;pan=Math.max(0,Math.min(pan,mx));off=src.length-n-pan;v=src.slice(off,off+n);
  var lo=Infinity,hi=-Infinity;v.forEach(function(b){if(b[3]<lo)lo=b[3];if(b[2]>hi)hi=b[2];});var rg=hi-lo||1;
  function Y(p){return Math.round((5+(h-10)*(1-(p-lo)/rg))*10)/10;}function X(i){return i*SLOT+SLOT/2;}
  var g='',tx='',o='',ST=13;for(var q=1;q<=3;q++){g+='M0 '+(Math.round(h*q/4)+.5)+'H'+w;}
  v.forEach(function(b,i){if((off+i)%ST)return;var x=Math.round(X(i))+.5;g+='M'+x+' 0V'+h;var pv=src[off+i-ST],ny=pv&&pv[0].slice(0,4)!==b[0].slice(0,4),lb=(ny?b[0].slice(2,4)+'/':'')+b[0].slice(5,7)+'/'+b[0].slice(8,10),ed=ny?22:14;
   if(x>ed&&x<w-ed)tx+='<text x="'+x+'" y="'+(h+12)+'" text-anchor="middle" font-size="10" fill="#6B7280"'+(ny?' font-weight="700"':'')+'>'+lb+'</text>';});
  g+='M0 '+(h+.5)+'H'+w;o+='<path d="'+g+'" stroke="#ECF0F5" stroke-width="1" fill="none"/>'+tx;
  [[20,'#E5534B'],[60,'#F08C2E']].forEach(function(m){var d='';for(var i=0;i<n;i++){var j=off+i;if(j<m[0]-1)continue;var s=0;for(var k=j-m[0]+1;k<=j;k++)s+=src[k][4];var y=Y(s/m[0]);if(y<0||y>h)continue;d+=(d?'L':'M')+X(i)+' '+y;}if(d)o+='<path d="'+d+'" fill="none" stroke="'+m[1]+'" stroke-width="1" opacity=".8"/>';});
  var wu='',wd='',wf='',bu='',bd='';v.forEach(function(b,i){var x=Math.round(X(i))+.5,t1='M'+x+' '+Y(b[2])+'V'+Y(b[3]),y1=Y(Math.max(b[1],b[4])),y2=Y(Math.min(b[1],b[4]));if(y2-y1<1)y2=y1+1;var r='M'+(x-BW/2)+' '+y1+'h'+BW+'V'+y2+'h-'+BW+'z';
   if(b[4]>b[1]){wu+=t1;bu+=r;}else if(b[4]<b[1]){wd+=t1;bd+=r;}else wf+=t1+'M'+(x-BW/2)+' '+(y1+.5)+'h'+BW;});
  o+='<path d="'+wu+'" stroke="'+UP+'" stroke-width="1"/><path d="'+wd+'" stroke="'+DN+'" stroke-width="1"/><path d="'+wf+'" stroke="#9CA3AF" stroke-width="1"/><path d="'+bu+'" fill="'+UP+'"/><path d="'+bd+'" fill="'+DN+'"/>';
  var k=sel>=0?sel:(pin?n-1:-1);if(k>=0&&k<n)o+='<path d="M'+(Math.round(X(k))+.5)+' 0V'+h+'" stroke="#111" stroke-width="1"/>';
  pl.innerHTML='<svg viewBox="0 0 '+w+' '+H+'" width="'+w+'" height="'+H+'" aria-hidden="true" style="display:block;">'+o+'</svg>';}
 function show(b){if(!b){lab.hidden=true;return;}lab.textContent=price(b);lab.hidden=false;}
 var DR=null;
 box.addEventListener('pointerdown',function(e){DR={x:e.clientX,p:pan,mv:false};try{box.setPointerCapture(e.pointerId);}catch(_){}});
 box.addEventListener('pointermove',function(e){if(!DR)return;var dx=e.clientX-DR.x;if(!DR.mv&&Math.abs(dx)<6)return;DR.mv=true;sel=-1;pin=true;pan=DR.p+Math.round(dx/SLOT);draw();show(v[n-1]);});
 function up(e){if(!DR)return;if(!DR.mv){var r=pl.getBoundingClientRect(),i=Math.floor((e.clientX-r.left)/SLOT);if(i>=0&&i<n){sel=sel===i?-1:i;draw();show(sel>=0?v[sel]:null);}}else{clearTimeout(box.t);box.t=setTimeout(function(){if(sel<0){pin=false;draw();show(null);}},1500);}DR=null;}
 box.addEventListener('pointerup',up);box.addEventListener('pointercancel',function(){DR=null;});
 box.__clear=function(){if(sel>=0||pin){sel=-1;pin=false;draw();show(null);}};box.__draw=draw;ALL.push(box);draw();
 /* 전체 화면 = 종목 페이지 봉차트(candle_chart.js) — 처음 누를 때 화면 밖 칸에 만들어 두고 연다 */
 var row=box.closest('.mf-row'),fb=row&&row.querySelector('[data-mf-full]'),hold=null;
 if(fb)fb.addEventListener('click',function(ev){ev.stopPropagation();if(!hold){hold=document.createElement('div');hold.style.cssText='position:absolute;left:-9999px;top:0;width:360px;height:0;overflow:hidden;';hold.setAttribute('aria-hidden','true');
  var el=document.createElement('div');el.style.minHeight='300px';el.setAttribute('data-candle',JSON.stringify({name:D.name,dec:D.dec,bars:src}));hold.appendChild(el);document.body.appendChild(hold);if(window.__asCandleInit)window.__asCandleInit();}
  var c=hold.firstChild.__c;if(c)c.toggleFull();});
});
document.addEventListener('pointerdown',function(e){ALL.forEach(function(b){if(!b.contains(e.target))b.__clear();});});
window.addEventListener('resize',function(){ALL.forEach(function(b){b.__draw();});});
})();</script>"""


EV_HOOK = None
BODY_HOOK = None   # 가상 투자자 글을 묶음 제목 · 그래프로 나눠 그리는 시안 — mock_write_alts.char_parts_page 가 넣는다(견본 줄에 `parts` 가 있을 때만)
FACT_HOOK = None   # 회원 전망을 연 화면의 근거 칸(줄마다 팝업) — mock_write_alts.fact_page 가 넣는다


POP_ICO = ('<svg aria-hidden="true" class="mf-popi" width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">'
           '<rect x="2" y="2" width="14" height="14" rx="2.5"/><path d="M2 5.8h14M9 8.2v5.4M6.3 10.9h5.4"/></svg>')   # 팝업이 뜬다는 표시 = 머리 줄이 있는 작은 창 + 더하기(12-30 사용자, 겹친 네모는 복사 아이콘처럼 보여 뺌)


EV_TONE = {"up": dk.UP, "dn": dk.DOWN, "gray": "#6B7280"}


def ev_head(glyph, text, tone=None):
    """근거 칸 제목 — 기본형 아이콘(회색 원 22, 글자와 6) + 글자(12-30 사용자).
    tone(12-31 사용자) = 강조형 아이콘(색 네모 안 흰 그림 — 증시 시황 구획 제목과 같은 꼴, 제목 글자 15 에 맞춰 18) + 같은 색 글자: 상승 전망 up 빨강 · 하락 전망 dn 파랑 · 지난 기록 gray."""
    if tone:
        return f'<span style="display:inline-flex;align-items:center;gap:6px;color:{EV_TONE[tone]};">{dk.solid_icon(glyph, EV_TONE[tone], 18)}<span>{text}</span></span>'
    return f'<span style="display:inline-flex;align-items:center;gap:6px;">{dk.soft_icon(glyph)}<span>{text}</span></span>'


def rec_short(inv):
    """지난 기록 한 줄 — 이 신호가 나온 때를 따로 센 기록이 있을 때만. 없으면 ""(평소 비율만으로는 이 전망의 근거가 되지 않아 칸을 두지 않음, 12-30 사용자)."""
    hit = dict(inv["rec_y"].get("rows") or []).get("신호가 나온 때")
    if not hit:
        return ""
    a, b = re.findall(r"\d+", hit)
    return f'같은 신호 {a}번 중 {b}번 {inv["pct"]}% 이상 {"상승" if inv["up"] else "하락"}'


def evidence(inv, past_li):
    """가상 투자자 전망의 근거 칸 — 전망과 같은 쪽 근거만(투자법 신호 + 글이 댄 재료) · 지난 기록(12-30 사용자). 반대쪽 재료는 전망 글 셋째 문단에 있다."""
    if EV_HOOK:   # 줄을 누르면 팝업으로 풀이를 보여 주는 꼴 — mock_write_alts.char_page 가 넣는다
        return EV_HOOK(inv, past_li)
    rows = [(inv["trig_t"], inv["trig_day"], "")] if (inv["trig_d"] == "up") == inv["up"] else []
    rows += [(x["t"], x["d"], x["k"]) for x in same_side(inv)]
    li = "".join(fact_li(d, t, k) for t, d, k in rows)
    rec = rec_short(inv)
    return (f'<ul class="mf-facts">{li}</ul>'
            + (f'<div class="mf-ev-h">{ev_head("clock", "지난 기록", "gray")}</div><p class="mf-ev-p">{esc(rec)}</p>' if rec else ""))


def body_parts(f, full=False):
    """전망 줄 아래 — 종목 그래프 → 시나리오(펼쳐 둠, 목록은 3줄까지) → 시나리오 근거(연 화면에만, 12-30 사용자) → 상승 · 하락 생각 버튼."""
    name, tgt, up, pct, days, until, st, why = f
    inv = INV.get(name)
    fs = [] if inv else facts(tgt, up, many=f is FC[0])   # 12-02 밤 사용자: 이야기 10줄 · 근거 10개를 고른 꽉 찬 예시 = 첫 줄(실적이 SK하이닉스)
    li = "".join(fact_li(l["d"], l["t"], l["k"]) for l in fs)
    n = n10(tgt, up, pct, days)
    past = f'<li class="mf-past-li"><span>과거 기록 <b>10번 중 {n}번</b>{dk.tip(past_tip(f, n))}</span></li>'   # 12-02: 과거 기록 = 근거 안 맨 아래 줄
    li += past
    why_box = (f'<details class="mf-fold" data-acc="1" open><summary>{ev_head("news", "시나리오 근거", "up" if up else "dn")}{dk.fold_btn()}</summary>'
               + (evidence(inv, li) if inv and inv.get("ev") else FACT_HOOK(fs, past) if FACT_HOOK else f'<ul class="mf-facts">{li}</ul>') + '</details>') if full else ""
    fs_btn = ""   # 전체 화면 버튼은 봉차트 카드 안에 있다(12-30 — 줄 위 따로 버튼 뺌)
    return ('<div class="mf-body">' + fs_btn + chart(tgt)
            + (f'<div class="mf-ttl">{esc(inv["title"])}</div>' if inv else "")   # 가상 투자자 글 = 제목 + 세 문단
            + (BODY_HOOK(inv) if BODY_HOOK and full and inv and inv.get("parts") else f'<div class="mf-why{" is-full" if full else " is-story"}">{esc(why)}</div>')
            + why_box
            + f'<div class="mf-react comments">{sides(name + tgt, up)}</div></div>')


def sides(seed, up):
    """생각 버튼 둘 — 아이콘 + `상승 17` · `하락 1`, 테두리 없이 가운데(12-30 사용자 시안 A). 늘 상승이 왼쪽. 앞 = 상승 · 하락 아이콘(원인 카드와 같은 원 22)."""
    h = sum(ord(ch) * (i + 1) for i, ch in enumerate(seed))
    same, other = 3 + h % 17, h % 6
    def b(d, word, k):
        tri = dk.soft_icon("trend", bg="#FDE8E8", ink="#B91C1C") if d else dk.soft_icon("trend_down", bg="#DCE9FC", ink="#1D4ED8")
        return (f'<button class="mf-side-b" type="button" data-side="{"up" if d else "dn"}" aria-pressed="false" aria-label="{word} {"상승" if d else "하락"}이라고 생각해요 {k}">{tri}'
                f'<span class="t"><span class="w">{"상승" if d else "하락"}</span><span class="n">{k}</span></span></button>')
    return f'<div class="mf-sides">{b(True, "저도" if up else "저는", same if up else other)}{b(False, "저는" if up else "저도", other if up else same)}</div>'


# 같은 대상의 다른 전망 예시 — 삼성전자 상승 쪽을 5건으로 채움(12-30 사용자 `5건이라고 샘플로`)
MORE_SAMPLE = [
    ("반도체곰", "삼성전자", True, 5, 20, "1.28", "run", "메모리 값이 계속 오르고 있어서 다음 실적도 좋을 것 같습니다. 새해 주문이 줄지 않는지만 확인하려고 합니다."),
    ("느긋한개미", "삼성전자", True, 7, 40, "2.26", "run", "당장은 조용해도 두 달쯤 보면 실적이 주가에 담길 거라고 봐요."),
    ("뉴스읽는저녁", "삼성전자", True, 5, 20, "1.28", "run", "새해 HBM 공급이 늘어난다는 기사가 이어지고 있어요."),
    ("분할매수러", "삼성전자", True, 3, 20, "1.28", "run", "많이 내려온 자리라 조금씩 회복하는 쪽을 생각하고 있습니다."),
]


def other_row(f):
    """같은 대상의 다른 전망 한 줄 — 왼쪽 투자자, 오른쪽 끝 `▲5% 이상 상승`. 줄 전체를 누르면 그 전망."""
    name, _, up, pct, *_ = f
    return (f'<li class="mf-or" data-href="mock_myfc_open.html"><span class="mf-who">{who(name)}</span>'
            f'<span class="mf-or-b"><b class="{"mf-up" if up else "mf-dn"}">{dk.tri_span(up, 16)}{pct}%</b> 이상 {"상승" if up else "하락"}</span></li>')


def other_block(tgt, fs):
    """`SK하이닉스의 다른 전망` 제목 + 오른쪽 끝 `상승 2건 하락 2건` → 아래로 한 줄씩(12-30 사용자: 바로 아래 댓글이 미는 카드라 같은 카드로 하지 않음)."""
    n = [(nm, cls, sum(f[2] is u for f in fs)) for nm, cls, u in (("상승", "mf-up", True), ("하락", "mf-dn", False))]
    cnt = "".join(f'<span class="{cls}">{nm} {k}건</span>' for nm, cls, k in n if k)
    return (f'<div class="mf-sec"><div class="mf-oc-h"><h2>{dk.ticker_logo(SYMS[tgt], 35).replace("margin-right:6px;", "margin-right:11px;") if tgt in SYMS else ""}{esc(tgt)}의 다른 전망</h2><span class="mf-oc-n">{cnt}</span></div>'
            f'<ul class="mf-ors">{"".join(other_row(f) for f in fs)}</ul></div>'
            "<script>document.querySelectorAll('.mf-or').forEach(function(c){c.addEventListener('click',function(e){if(!e.target.closest('a'))location.href=c.dataset.href;});});</script>")


# 연 화면에만 — 제목 줄 = 투자자(그림 · 별명 · 라벨 · 자신감) · 글 제목 위 +20(12-30 사용자)
ONE_CSS = """<style>
.mf-react{padding-top:20px;margin-bottom:20px;}   /* 상승 · 하락 버튼 위 여백 +10(구분선과 버튼 사이 10 → 20) · 아래 +20(12-30 사용자) */
.post-body .mf ul.mf-list.is-open{padding-top:1px !important;}   /* 제목 줄과 대상 줄 사이 −15(16 → 1, 12-30 사용자) */
.mf-list .mf-row > .mf-t{margin-top:0;}.mf-ttl{margin-top:32px;}
.mf-hd{display:flex;align-items:center;gap:7px;min-width:0;}
.mf-hd .cm-avatar{flex:none;display:inline-flex;width:32px;height:32px;border-radius:50%;overflow:hidden;}
.mf-hd .cm-avatar img{width:32px;height:32px;transform:scale(1.06);}
.mf-hd .mf-nm{display:inline-flex;align-items:center;gap:3px;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:18px;line-height:26px;font-weight:700;color:#111;text-decoration:none;}
.mf-hd .mf-gi,.mf-hd .mf-conf{flex:none;}
.mf-hd .mf-conf > span{font-weight:400;letter-spacing:0;}
@media (max-width:374px){.mf-hd{gap:4px;}.mf-hd .cm-avatar,.mf-hd .cm-avatar img{width:24px;height:24px;}.mf-hd .mf-nm{font-size:15px;}.mf-hd .mf-conf > span{font-size:11px !important;padding:2px 3px 1px !important;}}
</style>"""
# 12-30 밤 사용자 고침 — 목업 두 화면(모아 보기 · 연 화면)에만 붙임. CSS 상수는 발행 코드도 가져다 써서 거기에 넣지 않는다.
OPEN_CSS = """<style>
.mf-conf > span{font-size:13px !important;}
body .pr-sticky{border-bottom-color:transparent !important;}   /* 제목 줄 아래 구분선 없음 = 발행 화면과 같게 */
.mf-big{gap:0 8px;margin-top:9px;}   /* 왼쪽 끝 = 로고 왼쪽 끝 */
.mf-exp{font-size:19px;line-height:35px;color:#333;}
.mf-ttl{font-size:19px;line-height:35px;}
.mf-ttl + .mf-why{margin-top:0;}
.mf-why.is-full,.mf-why.is-story{font-size:19px;line-height:35px;}   /* 강좌 본문 = 폰 19 · PC 16, 행간 35 */
@media (min-width:768px){.mf-exp,.mf-ttl,.mf-why.is-full,.mf-why.is-story{font-size:16px;}}
/* 목록 줄만 두 단계 작게 — `▲5%` 26 → 20, `이상 상승이 예상됩니다` 폰 19 → 17 · PC 16 → 14. 연 화면은 그대로(12-30 사용자) */
.mf-row[data-href] .mf-big .mf-dir{font-size:20px;line-height:26px;}
.mf-row[data-href] .mf-big .mf-dir [data-tri]{font-size:%TRI%px !important;}
.mf-row[data-href] .mf-exp{font-size:17px;line-height:31px;}
.mf-row[data-href] .mf-px{font-size:14px;}   /* 목록의 가격 = 등락 % 와 같은 크기 */
.mf-row[data-href] .mf-up + .mf-exp{color:#D93025;}.mf-row[data-href] .mf-dn + .mf-exp{color:#1A73E8;}   /* 목록 = `▲5% 이상 상승이 예상됩니다` 끝까지 방향 색 */
@media (min-width:768px){.mf-row[data-href] .mf-exp{font-size:14px;line-height:30px;}}
.mf-react{display:block;}
.mf-sides{display:flex;flex-direction:row;justify-content:center;gap:10px;}   /* 가운데 · 캡슐 외곽선 버튼 둘(12-30 사용자) */
.mf-side-b{gap:6px;min-height:44px;padding:0 18px 0 10px;border:1px solid #E2E8F0;border-radius:999px;background:#fff;font-size:15px;line-height:22px;color:#333;white-space:nowrap;}   /* 연한 외곽선 캡슐 · 높이 44 */
.mf-side-b > span[aria-hidden]{width:26px !important;height:26px !important;margin:0;}.mf-side-b > span[aria-hidden] svg{width:14px;height:14px;}   /* 아이콘 22 → 26(20% 크게, 12-30 사용자) */
.mf-side-b .t{display:inline-block;margin:0;font-family:inherit;line-height:22px;color:inherit;}   /* 글자와 수 = 한 줄 글(같은 밑줄에 놓임 — 따로 가운데 맞추면 글자꼴마다 높이가 달라 어긋남, 12-30 사용자) */
.mf-side-b .w{color:inherit;font-family:inherit;margin:0;}
.mf-side-b .n{margin-left:5px;}
.mf-side-b[aria-pressed="true"][data-side="up"],.mf-side-b[aria-pressed="true"][data-side="up"] :is(.t,.w,.n){color:#D93025;}
.mf-side-b[aria-pressed="true"][data-side="up"]{border-color:#F5B7B1;}.mf-side-b[aria-pressed="true"]:is([data-side="dn"],[data-side="down"]){border-color:#A9C9F8;}
.mf-side-b[aria-pressed="true"]:is([data-side="dn"],[data-side="down"]),.mf-side-b[aria-pressed="true"]:is([data-side="dn"],[data-side="down"]) :is(.t,.w,.n){color:#1A73E8;}
.mf-side-b:active{opacity:.6;}
.mf-oc-h{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:0 10px;}
.mf-sec .mf-oc-h h2{display:flex;align-items:center;margin:0;min-width:0;font-size:16px !important;line-height:24px !important;white-space:nowrap;}   /* 로고 + 글자 = 위 대상 이름 줄과 같은 크기 */
.mf-sec .mf-oc-h h2 img{flex:none;vertical-align:0 !important;}
.mf-oc-n{flex:none;margin-left:auto;display:inline-flex;flex-wrap:wrap;justify-content:flex-end;gap:0 8px;font-size:14px;line-height:20px;font-weight:700;}
.mf .mf-ors{list-style:none;margin:6px 0 0;padding:0;}
.mf-ors li{border-top:1px solid #E2E8F0;}   /* 첫 줄 위 · 줄 사이 가로 구분선(12-30 사용자) */
.mf-facts li{align-items:baseline;gap:8px;padding:6px 0;border-top:0;font-size:16px;line-height:24px;color:#111;}   /* 회원 전망의 근거 줄 = 가상 투자자 전망과 같은 꼴 */
.mf-facts small{width:38px;font-size:14px;line-height:20px;}
.mf-facts li span span{flex:none;}
.mf-or{display:flex;align-items:center;gap:10px;min-height:44px;margin:0;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.mf-or .mf-who{flex:1;min-width:0;}
.mf-or-b{flex:none;font-size:15px;line-height:22px;color:#333;white-space:nowrap;}
.mf-or-b b{font-size:16px;}
</style>""".replace("%TRI%", str(dk.tri_px(20)))


# 좋아요 · 싫어요 누름(목업) — 댓글 목업과 같은 꼴 · 같은 튀어 오름, 둘 중 하나만
REACT_JS = """<script>document.querySelectorAll('.mf-react [data-react]').forEach(function(b){b.addEventListener('click',function(){var on=!b.classList.contains('is-on'),n=b.querySelector('span');
b.parentNode.querySelectorAll('[data-react]').forEach(function(x){if(x.classList.contains('is-on')){x.classList.remove('is-on');var k=x.querySelector('span');k.textContent=+k.textContent-1;}});
if(on){b.classList.add('is-on');n.textContent=+n.textContent+1;b.classList.remove('is-pop');void b.offsetWidth;b.classList.add('is-pop');setTimeout(function(){b.classList.remove('is-pop');},600);}});});</script>"""
FOLD_JS = """<script>document.querySelectorAll('[data-mf-tog]').forEach(function(b){b.addEventListener('click',function(e){e.stopPropagation();var r=b.closest('.mf-row'),op=r.classList.toggle('is-fold')===false;
b.setAttribute('aria-expanded',op);b.setAttribute('aria-label',b.getAttribute('aria-label').replace(op?'펼치기':'접기',op?'접기':'펼치기'));window.dispatchEvent(new Event('resize'));});});
document.querySelectorAll('.mf-sides').forEach(function(g){var bs=g.querySelectorAll('.mf-side-b');bs.forEach(function(b){b.addEventListener('click',function(e){e.stopPropagation();var on=b.getAttribute('aria-pressed')!=='true';
bs.forEach(function(x){if(x.getAttribute('aria-pressed')==='true'){x.setAttribute('aria-pressed','false');var k=x.querySelector('.n');k.textContent=+k.textContent-1;}});
if(on){b.setAttribute('aria-pressed','true');var n=b.querySelector('.n');n.textContent=+n.textContent+1;}});});});</script>"""
ROW_JS = """<script>document.querySelectorAll('.mf-row[data-href],.mf-steps[data-href]').forEach(function(r){r.addEventListener('click',function(e){if(e.target.closest('a,[data-tip],button,summary,details,[data-candle],[data-mfc]'))return;location.href=r.dataset.href;});});</script>"""


# 전망을 연 화면 댓글 예시(SK하이닉스 +5% · 실적이) — 댓글 목업과 같은 글 끝 카드(최신 3개, 저절로 넘어감)
FC_CMTS = [
    ("반도체곰", "12.02 21:40", "이익 예상 4%는 어디서 보셨어요?", "실적 탭 숫자인가요? 판정일까지 같이 지켜보겠습니다.", "", []),
    ("느긋한개미", "12.02 20:15", "한 달이면 빠듯해 보여요", "최근 며칠 흐름이 약해서 5%가 쉽진 않을 것 같아요.", "", []),
    ("새내기", "12.02 19:02", "과거 기록 10번 중 6번이면 반반이네요", "12.30에 결과 나오면 꼭 다시 와 볼게요.", "", []),
    ("조심조심", "12.02 18:30", "근거가 기록이라 믿음이 갑니다", "메모리 값 줄은 저도 보고 있었어요.", "", []),
]
CM_PAGE = "../../comments/output/mock_comments_page-forecast.html"   # 댓글 화면 = 댓글 목업의 증시 전망 댓글 화면(목업 연결용)


def add_comments(p, cmts):
    """글 끝 `댓글 n` 버튼 줄 + 댓글 카드 칸 — 댓글 목업 build_cc(page=None)와 같은 꼴 · 같은 CSS · 같은 JS(CC_JS)."""
    total = len(cmts)
    nav = '<p class="post-nav">'
    i = p.index(nav) + len(nav)
    p = (p[:i] + f'<a class="post-nav-cm has-cm" href="{CM_PAGE}" style="text-decoration:none;" aria-label="댓글 {total}개 · 댓글 화면으로">{mc.BUBBLE_NAV}'
         f'<span class="cm-label">댓글 {total}</span></a>' + p[i:])
    end = p.index("</p>", i) + 4
    cards = (mc.cards_block(cmts, CM_PAGE).replace('href="mock_comments_thread.html"', 'href="../../comments/output/mock_comments_thread.html"')
             .replace('src="avatars/', f'src="{AV}'))
    sec = ('<style>.post-shell .post-nav,.post-shell.ends-text .post-nav{border-bottom:0 !important;padding-bottom:0 !important;}#comments-mock .cc-track{margin-top:11px;}</style>'
           f'<section class="comments is-foldable is-open" id="comments-mock"><div class="comments-panel">{cards}</div></section>')
    p = p[:end] + sec + p[end:]
    return p.replace("</body>", mc.CC_JS + "</body>", 1)


def frame(title, body, name, back=None, cmts=None, title_html=""):
    p = open(mc.BASE, encoding="utf-8").read()
    p = re.sub(r'(<h3 class="post-title">)[^<]*(</h3>)', lambda m: m.group(1) + (title_html or esc(title)) + m.group(2), p, count=1)
    op = '<div class="post-body entry-content">'
    a = p.index(op) + len(op)
    e = p.index('</div><div class="post-share-buttons', a)
    mark = f'<span data-title-back="{back}" data-title-back-label="돌아가기" hidden></span>' if back else ""
    p = p[:a] + mc.CSS + mc.CC_CSS + CSS + f'<div class="mf" data-design="2">{mark}{body}{ROW_JS}</div>' + p[e:]
    p = re.sub(r"<title>[^<]*</title>", f"<title>내가 생각한 전망 시나리오 — {esc(name)} — 목업</title>", p, count=1)
    p = mc.KEY_RE.sub(r"\1\2", p)
    if cmts:
        p = add_comments(p, cmts)
    os.makedirs(OUT, exist_ok=True)
    fn = os.path.join(OUT, f"mock_myfc_{name_file(name)}.html")
    open(fn, "w", encoding="utf-8").write(p)
    print(f"[전망 시나리오] {os.path.basename(fn)}")


def name_file(n):
    return {"모아 보기": "list", "전망을 연 화면": "open", "가상 투자자 전망을 연 화면": "open-char", "라벨 설명 (처음)": "grade-empty", "적기": "write", "내 기록": "mine", "성적표": "report", "라벨 설명": "grade", "가입 동의": "join", "회원 탈퇴": "leave",
            "적기 시안 A": "write-a", "적기 시안 B": "write-b", "적기 시안 C": "write-c", "적기 시안 D": "write-d", "첫 장면 시안": "scene1", "전망 글쓰기 과정": "write-d", "확정된 장면들": "scene1", "둘째 장면 시안": "scene2", "셋째 장면 시안": "scene3", "넷째 장면 시안": "scene4", "자료 찾기 말 시안": "words1"}[n]


TAB_JS = """<script>(function(){
var tabs=document.querySelectorAll('.mf-tab'),res=document.querySelectorAll('.mf-res'),K='stk',R='run';
function show(k,r){K=k||K;R=r||R;tabs.forEach(function(t){t.setAttribute('aria-selected',t.dataset.k===K);});res.forEach(function(t){t.setAttribute('aria-selected',t.dataset.r===R);});
document.querySelectorAll('[data-main] .mf-row').forEach(function(x){x.hidden=x.dataset.kind!==K||(x.dataset.res&&x.dataset.res!==R);});window.dispatchEvent(new Event('resize'));}
tabs.forEach(function(t){t.addEventListener('click',function(){show(t.dataset.k);});});
res.forEach(function(t){t.addEventListener('click',function(){show(null,t.dataset.r);});});
show('stk','run');})();</script>"""


def list_page():
    order = [FC[i] for i in (18, 0, 20, 5, 21, 17, 22, 1, 7, 8, 13, 19, 9, 6, 12, 10, 11)]   # 회원과 가상 투자자를 섞어서
    tabs = "".join(f'<button class="rt-tab mf-tab" type="button" data-k="{k}">{KIND_NAME[k]}</button>' for k in ("stk", "ind", "idx"))   # 12-02: 테마 탭(빨간 밑줄) · 개별 종목 먼저
    # 12-03 확정: 결과가 나온 전망(맞음 · 틀림)은 지우지 않고 `전망 결과` 서브탭에 계속 남김
    sub = ('<div class="rt-sub"><button class="rt-subtab mf-res" type="button" data-r="run" aria-selected="true">예상 전망</button>'
           '<button class="rt-subtab mf-res" type="button" data-r="done" aria-selected="false">전망 결과</button></div>')
    body = (OPEN_CSS + f'<div class="rt-tabs" role="tablist">{tabs}</div>{sub}<ul class="mf-list" data-main>{"".join(row(f) for f in order)}</ul>'
            f'<a class="mf-fab" href="mock_myfc_write-d.html">{PEN}전망 적기</a>'
            + TAB_JS + REACT_JS + FOLD_JS + candle_chart.SCRIPT + MFC_JS)
    frame("투자자 전망", body, "모아 보기")


def open_page(me, name, cmts=None):
    """전망을 연 화면 — 아래에 같은 대상의 다른 전망(상승 쪽 먼저)을 한 줄씩 아래로. 하나도 없으면 영역 없음."""
    others = sorted((f for f in FC + MORE_SAMPLE if f[1] == me[1] and f is not me and f[6] == "run"), key=lambda f: not f[2])
    sec = other_block(me[1], others) if others else ""
    body = OPEN_CSS + ONE_CSS + f'<ul class="mf-list is-open">{row(me, link=False)}</ul>{sec}' + REACT_JS + FOLD_JS + candle_chart.SCRIPT + MFC_JS
    frame(me[0], body, name, back="mock_myfc_list.html", cmts=cmts, title_html=f'<span class="mf-hd">{who(me[0])}{conf_line(me)}</span>')   # 12-02: 줄을 누르면 이 화면 · 댓글 달기


def write_page():
    data = {"sw": SMALL_WRITE, "s": sorted(SMALL), "t": [[n, k, alt, how] for n, k, alt, how in TARGETS], "r": {n: RATES[RATE_KEY.get(n, n)] for n, *_ in TARGETS}, "m": MATS}
    ind_list = "".join(f'<div class="mf-grp">{MKT[m]}</div><div class="mf-chips" data-g="ind">'
                       + "".join(f'<button class="mf-chip" type="button" data-t="{esc(x["full"])}" aria-pressed="false">{esc(x["name"].replace(" 업종", ""))}</button>' for x in IND if x["m"] == m)
                       + '</div>' for m in ("us", "kr"))
    idx = "".join(f'<button class="mf-chip" type="button" data-t="{esc(n)}" aria-pressed="false">{esc(n)}</button>' for n, k, *_ in TARGETS if k == "idx")
    kinds = "".join(f'<button class="mf-chip" type="button" data-kind="{k}" aria-pressed="{str(k == "stk").lower()}">{v}</button>' for k, v in KIND_NAME.items())
    pcts = "".join(f'<button class="mf-chip" type="button" data-pct="{p}" aria-pressed="{str(p == 5).lower()}">+{p}%</button>' for p in STEPS)
    days = "".join(f'<button class="mf-chip" type="button" data-days="{d}" aria-pressed="{str(d == 20).lower()}">{MONTH[d]}개월 후까지</button>' for d in (20, 40, 60))
    body = (
        '<div class="mf-w">'
        f'<div class="mf-w-lab">무엇을 전망하시겠습니까?</div><div class="mf-chips" data-g="kind">{kinds}</div>'
        '<div class="mf-w-lab">어떤 대상입니까?</div>'
        f'<div data-pane="idx" hidden><div class="mf-chips" data-g="idx">{idx}</div></div>'
        '<div data-pane="how" hidden><div class="mf-how"><button type="button" data-how="list" aria-selected="true">목록에서 고르기</button><button type="button" data-how="find" aria-selected="false">이름 입력</button></div></div>'
        f'<div data-pane="ilist" hidden>{ind_list}</div>'
        '<div data-pane="find"><div class="mf-find"><input type="text" value="하이" placeholder="이름 입력 (예: 삼성)" autocomplete="off"><ul class="mf-sugg"></ul></div></div>'
        '<div data-pane="picked" hidden><div class="mf-picked"><span><span data-pn></span><small data-ph></small></span><button type="button" data-repick>바꾸기</button></div></div>'
        '<div class="mf-w-lab">상승입니까, 하락입니까?</div><div class="mf-dirs" data-g="dir">'
        '<button class="mf-chip" type="button" data-dir="up" aria-pressed="true">▲ 상승</button>'
        '<button class="mf-chip" type="button" data-dir="dn" aria-pressed="false">▼ 하락</button></div>'
        f'<div class="mf-w-lab">언제까지입니까?</div><div class="mf-chips" data-g="days">{days}</div>'
        f'<div class="mf-w-lab">그때까지 얼마나 움직이겠습니까?</div><div class="mf-chips mf-pcts" data-g="pct">{pcts}</div>'
        '<div class="mf-result" hidden><p class="mf-sum"></p><p style="position:relative;">과거 기록 <b data-n></b>' + dk.tip("·").replace('data-tip="·"', 'data-tip="" data-ptip') + '</p></div>'
        '<div class="mf-w-lab">왜 그렇게 생각하십니까?</div><div class="mf-mats" hidden></div><div class="mf-w-sub" hidden data-gh>고른 근거</div><ul class="mf-got"></ul><div class="mf-w-sub" hidden data-th>직접 적기</div><textarea placeholder="생각한 이유를 적어 주십시오"></textarea>'
        '<button class="mf-send" type="button" disabled>등록</button>'
        '</div>'
        "<script>(function(){var D=" + json.dumps(data, ensure_ascii=False) + r""";
var S={kind:'stk',t:'',dir:'up',pct:5,days:20},UNTIL={"20":"12.30","40":"1.30","60":"2.28"};
function sign(){var up=S.dir==='up';var g=W.querySelector('[data-g="pct"]');g.classList.toggle('is-dn',!up);g.querySelectorAll('.mf-chip').forEach(function(b){b.textContent=(up?'+':'−')+b.dataset.pct+'%';});}
var W=document.querySelector('.mf-w'),inp=W.querySelector('.mf-find input'),ul=W.querySelector('.mf-sugg');
function pane(n,on){W.querySelector('[data-pane="'+n+'"]').hidden=!on;}
function press(g,el){W.querySelectorAll('[data-g="'+g+'"] .mf-chip').forEach(function(b){b.setAttribute('aria-pressed',b===el);});}
function info(n){for(var i=0;i<D.t.length;i++)if(D.t[i][0]===n)return D.t[i];}
var TA=W.querySelector('textarea'),MB=W.querySelector('.mf-mats'),GOT=W.querySelector('.mf-got'),CH=[],CAT=0,OPEN='';
function got(){GOT.innerHTML='';W.querySelector('[data-gh]').hidden=!CH.length;
 CH.forEach(function(t){var li=document.createElement('li');li.innerHTML='<span></span><button type="button" aria-label="빼기">×</button>';li.firstChild.textContent=t;
  li.lastChild.addEventListener('click',function(){CH.splice(CH.indexOf(t),1);mats(1);});GOT.appendChild(li);});}
function mats(keep){var m=D.m[S.t];if(!keep){CH=[];CAT=0;OPEN='';}MB.innerHTML='';MB.hidden=!m;W.querySelector('[data-th]').hidden=!m;got();if(!m){draw();return;}
 var chips=document.createElement('div');chips.className='mf-chips';
 m.forEach(function(c,ci){var b=document.createElement('button');b.type='button';b.className='mf-chip';b.textContent=c.c;b.setAttribute('aria-pressed',ci===CAT);
  b.addEventListener('click',function(){CAT=ci;OPEN='';mats(1);});chips.appendChild(b);});MB.appendChild(chips);
 var ul=document.createElement('ul');ul.className='mf-mat';
 function line(li,x,it){var r=document.createElement('div');r.className='mf-mat-l';r.setAttribute('role','checkbox');var key=(it&&it.h)?it.n:x.t;r.setAttribute('aria-checked',CH.indexOf(key)>=0);
   r.innerHTML='<i></i><span></span><small></small>';if(x.s){var e=document.createElement('em');e.className='is-'+x.s;e.textContent=x.s==='up'?'▲':'▼';r.children[1].appendChild(e);}
   r.children[1].appendChild(document.createTextNode(key));if(it&&it.h&&x.t!==it.n){var sm=document.createElement('span');sm.className='mf-mat-s';sm.textContent=x.t;r.children[1].appendChild(sm);}
   r.children[2].textContent=key.indexOf(x.d)===0?'':x.d;r.addEventListener('click',function(){var k=CH.indexOf(key);if(k>=0)CH.splice(k,1);else CH.push(key);mats(1);});li.appendChild(r);}
 if(m[CAT].f){ul.classList.add('is-flat');m[CAT].i.forEach(function(it){var li=document.createElement('li');line(li,it.l[0],it);ul.appendChild(li);});MB.appendChild(ul);draw();return;}
 m[CAT].i.forEach(function(it){var li=document.createElement('li'),h=document.createElement('button');h.type='button';h.className='mf-mat-n';h.textContent=it.n;h.setAttribute('aria-expanded',OPEN===it.n);
  h.addEventListener('click',function(){OPEN=OPEN===it.n?'':it.n;mats(1);});li.appendChild(h);
  if(OPEN===it.n)it.l.forEach(function(x){line(li,x);});
  ul.appendChild(li);});MB.appendChild(ul);draw();}
function fitP(){if(!S.t||!D.r[S.t])return;var k=(S.dir==='up'?'u':'d'),rr=D.r[S.t],st=[3,5,7,10,15,20,30,50].filter(function(p){return rr[k+p+'_'+S.days]!==undefined;});
 var i=0;while(i<st.length-1&&rr[k+st[i]+'_'+S.days]>6)i++;var ok=st.slice(i,i+4);if(ok.indexOf(S.pct)<0)S.pct=ok[0];
 W.querySelectorAll('[data-g="pct"] .mf-chip').forEach(function(b){var p=+b.dataset.pct;b.hidden=ok.indexOf(p)<0;b.setAttribute('aria-pressed',p===S.pct);});}
function draw(){fitP();var r=W.querySelector('.mf-result');W.querySelector('.mf-send').disabled=!S.t||!(CH.length||TA.value.trim());
 if(!S.t){r.hidden=true;return;}r.hidden=false;
 var n=D.r[S.t][(S.dir==='up'?'u':'d')+S.pct+'_'+S.days];
 var hw=(info(S.t)||[])[3];r.querySelector('.mf-sum').textContent=S.t+' · '+UNTIL[S.days]+'까지 '+(S.dir==='up'?'+':'−')+S.pct+'% 이상 '+(S.dir==='up'?'상승':'하락')+(hw?' ('+hw+')':'');
 r.querySelector('[data-n]').textContent='10번 중 '+n+'번';
 var tt=S.t+' 지난 10년 기록으로 보면, '+({20:1,40:2,60:3})[S.days]+'개월 안에 '+(S.dir==='up'?'+':'−')+S.pct+'% 이상 '+(S.dir==='up'?'상승':'하락')+'한 일은 10번 중 '+n+'번 있었습니다.'+(D.s.indexOf(S.t)>=0?'\n'+D.sw:'');
 var ic=r.querySelector('[data-ptip]');ic.setAttribute('data-tip',tt);ic.setAttribute('aria-label',tt);}
function pick(n){S.t=n;var x=info(n);W.querySelectorAll('[data-g="ind"] .mf-chip').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.t===n);});W.querySelector('[data-pn]').textContent=n;W.querySelector('[data-ph]').textContent=x[3]||'';
 if(S.kind!=='idx'){pane('find',false);pane('picked',true);}mats();draw();}
function find(){var q=inp.value.trim().toLowerCase();ul.innerHTML='';if(!q)return;
 D.t.forEach(function(x){if(x[1]!==S.kind)return;var hay=(x[0]+' '+x[2]).toLowerCase();if(hay.indexOf(q)<0)return;
  var li=document.createElement('li');li.innerHTML='<span></span><small></small>';li.firstChild.textContent=x[0];li.lastChild.textContent=x[1]==='ind'?(x[2]||'묶음 평균'):x[2].split(' ')[0];
  li.addEventListener('click',function(){pick(x[0]);});ul.appendChild(li);});}
var HOW='list';
function how(h){HOW=h;W.querySelectorAll('[data-how]').forEach(function(b){b.setAttribute('aria-selected',b.dataset.how===h);});
 if(S.kind!=='ind')return;var picked=!!S.t;pane('ilist',h==='list');pane('find',h==='find'&&!picked);pane('picked',h==='find'&&picked);}
W.querySelectorAll('[data-how]').forEach(function(b){b.addEventListener('click',function(){how(b.dataset.how);});});
W.querySelectorAll('[data-g="ind"] .mf-chip').forEach(function(b){b.addEventListener('click',function(){W.querySelectorAll('[data-g="ind"] .mf-chip').forEach(function(x){x.setAttribute('aria-pressed',x===b);});S.t=b.dataset.t;var x=info(S.t);W.querySelector('[data-pn]').textContent=S.t;W.querySelector('[data-ph]').textContent=x[3]||'';mats();draw();});});
function kind(k){S.kind=k;S.t='';pane('idx',k==='idx');pane('how',k==='ind');pane('ilist',k==='ind'&&HOW==='list');pane('find',k==='stk'||(k==='ind'&&HOW==='find'));pane('picked',false);press('idx',null);
 W.querySelectorAll('[data-g="ind"] .mf-chip').forEach(function(x){x.setAttribute('aria-pressed','false');});
 inp.value=k==='stk'?'하이':k==='ind'?'반도':'';inp.placeholder=k==='ind'?'업종 이름 입력 (예: 반도체)':'이름 입력 (예: 삼성)';find();mats();draw();}
W.querySelectorAll('[data-g="kind"] .mf-chip').forEach(function(b){b.addEventListener('click',function(){press('kind',b);kind(b.dataset.kind);});});
W.querySelectorAll('[data-g="idx"] .mf-chip').forEach(function(b){b.addEventListener('click',function(){press('idx',b);pick(b.dataset.t);});});
W.querySelectorAll('[data-g="dir"] .mf-chip').forEach(function(b){b.addEventListener('click',function(){press('dir',b);S.dir=b.dataset.dir;sign();draw();});});
W.querySelectorAll('[data-g="pct"] .mf-chip').forEach(function(b){b.addEventListener('click',function(){press('pct',b);S.pct=+b.dataset.pct;draw();});});
W.querySelectorAll('[data-g="days"] .mf-chip').forEach(function(b){b.addEventListener('click',function(){press('days',b);S.days=+b.dataset.days;draw();});});
W.querySelector('[data-repick]').addEventListener('click',function(){S.t='';pane('picked',false);pane('find',true);inp.focus();mats();draw();});
TA.addEventListener('input',draw);
inp.addEventListener('input',find);
pick('SK하이닉스');CAT=1;OPEN='메모리 값';CH=['반도체 업계 메모리 값이 오르고 있습니다'];mats(1);
W.querySelector('.mf-send').addEventListener('click',function(){location.href='mock_myfc_mine.html';});
find();})();</script>""")
    frame("전망 적기", body, "적기", back="mock_myfc_list.html")


# 내 시나리오 기록 예시 — 쓴 날(월.일) 붙임. FC 의 내 전망 + 목록이 길어진 모습용 지난 기록(이 화면에서만)
WROTE = {("삼성전자", "12.30"): "11.30", ("엔비디아", "11.24"): "10.24", ("코스닥", "11.18"): "10.18", ("애플", "11.21"): "10.21", ("네패스", "11.19"): "10.19"}
MINE_OLD = [   # (대상, 상승?, 폭, 기간, 판정일, 상태, 쓴 날) — 지난 기록은 모두 틀림(작가 지망생 점수 9점 = 라벨 설명 화면과 같게)
    ("SK하이닉스", True, 10, 40, "11.07", "miss", "09.09"), ("테슬라", False, 5, 20, "10.30", "miss", "09.30"),
    ("코스피", True, 3, 20, "10.15", "miss", "09.15"), ("S&P 500", True, 5, 40, "10.31", "miss", "09.02"),
    ("삼성전자", True, 10, 60, "10.28", "miss", "08.01"), ("나스닥", False, 5, 20, "9.05", "miss", "08.06"),
]
PER_PAGE = 10   # 12-02 사용자: 쪽 번호로 — 한 쪽 10줄


def _more_old():
    """쪽이 여럿인 모습용 예시 — 7 · 8 · 9월에 쓴 틀린 전망(폭 = 그 대상 · 기간에서 10번 중 6번 이하인 가장 낮은 폭)."""
    out, tg = [], ["엔비디아", "애플", "코스닥", "SK하이닉스", "삼성전자", "테슬라", "코스피", "나스닥", "S&P 500"]
    for k in range(16):
        t, up, days = tg[k % len(tg)], k % 3 != 1, (20, 40, 60)[k % 3]
        pct = next((p for p in STEPS if f"{'u' if up else 'd'}{p}_{days}" in RATES[t] and n10(t, up, p, days) <= PICK_MAX), 10)
        m, d = 9 - k // 7, 28 - (k % 7) * 4
        out.append((t, up, pct, days, f"{m + MONTH[days]}.{d:02d}", "miss", f"{m:02d}.{d:02d}"))
    return out


def mine_tabs(on):
    """내 시나리오 기록 탭 둘 — 기록(목록) · 성적표(통계). 2차에서 성적표를 열 때 내 기록 화면에도 붙인다(12-29: 1차는 탭 없음). 테마 탭(빨간 밑줄), 목업은 파일 둘을 오간다."""
    return ('<div class="rt-tabs" role="tablist" style="margin-top:14px;">'
            + "".join(f'<a class="rt-tab" role="tab" aria-selected="{"true" if n == on else "false"}" href="mock_myfc_{f}.html" style="text-decoration:none;">{n}</a>'
                      for n, f in (("기록", "mine"), ("성적표", "report"))) + '</div>')


# ── 성적표(12-03 사용자: 내 시나리오 기록 = 내 성적표 — 파이 · 선 그래프 위주 대시보드, 공개 · 비공개 선택, 캐릭터 한마디) ──
# 예시 = 시나리오 100건이 쌓인 회원(정해진 씨앗으로 만든 가짜 기록 — 숫자는 전부 그 기록에서 셈). 비교 대상 = 전망마다 붙은 과거 기록(10번 중 n번).
BASIS = ["시장 분위기", "업계 사정", "회사 실적", "주가 움직임", "요즘 일어난 일"]
GAPS = ["방향은 같았지만 폭이 모자람", "반대로 5% 미만", "반대로 5% 이상"]


def report_data():
    import random
    r = random.Random(1203)
    out = []
    for k in range(100):
        up = r.random() < 0.72
        n = r.choice([2, 3, 4, 4, 5, 5, 6, 6])
        conf = r.choice([1, 2, 2, 3, 3])
        kind = r.choice(["stk"] * 6 + ["ind"] * 2 + ["idx"] * 2)
        basis = r.choices(BASIS, weights=[1, 2, 3, 4, 2])[0]
        pr = n / 10 + (0.06 if up else -0.16) + (-0.06 if conf == 3 else 0.03) + {"회사 실적": 0.12, "주가 움직임": -0.1}.get(basis, 0) + (k / 100) * 0.12
        hit = r.random() < max(0.03, min(0.95, pr))
        gap = None if hit else r.choices(GAPS, weights=[5, 3, 2] if up else [2, 3, 5])[0]
        out.append({"k": k, "mon": 1 + k * 11 // 100, "up": up, "n": n, "conf": conf, "kind": kind, "basis": basis, "hit": hit, "gap": gap})
    return out


def donut(parts, center="", sub="", size=120, w=18):
    """파이(도넛) — parts = [(이름, 값, 색)]. 12시부터 시계 방향, 조각 사이 흰 틈 2. 가운데 = 큰 글자 + 작은 글자. (그래프 유형에 새로 넣을 후보 — 가이드라인 9절엔 아직 없음)"""
    tot = sum(v for _, v, _ in parts) or 1
    R_ = (size - w) / 2
    C = 2 * 3.141592653589793 * R_
    o, acc = "", 0.0
    for _, v, col in parts:
        ln = C * v / tot
        if v:
            o += (f'<circle cx="{size / 2}" cy="{size / 2}" r="{R_}" fill="none" stroke="{col}" stroke-width="{w}" '
                  f'stroke-dasharray="{max(ln - 2, 0.1):.2f} {C - max(ln - 2, 0.1):.2f}" stroke-dashoffset="{-acc:.2f}" transform="rotate(-90 {size / 2} {size / 2})"/>')
        acc += ln
    mid = (f'<span style="position:absolute;left:0;right:0;top:50%;transform:translateY(-50%);text-align:center;">'
           f'<b style="display:block;font-family:var(--num);font-size:{20 if size >= 110 else 16}px;line-height:{26 if size >= 110 else 22}px;color:#111;">{center}</b>'
           + (f'<span style="display:block;font-size:12px;line-height:16px;color:#6B7280;">{sub}</span>' if sub else "") + '</span>') if center else ""
    return (f'<span style="position:relative;flex:none;display:block;width:{size}px;height:{size}px;">'
            f'<svg viewBox="0 0 {size} {size}" width="{size}" height="{size}" aria-hidden="true" style="display:block;">{o}</svg>{mid}</span>')


def pie_block(parts, center="", sub="", unit="건", extra=None):
    """파이 왼쪽 + 범례 오른쪽(색 점 · 이름 · 값 · 비율). extra = {이름: 범례 아래 작은 회색 줄}."""
    tot = sum(v for _, v, _ in parts) or 1
    leg = "".join(
        f'<span style="display:block;margin:0 0 8px;"><span style="display:flex;align-items:center;gap:6px;font-size:15px;line-height:22px;color:#111;">'
        f'<i style="flex:none;width:10px;height:10px;border-radius:5px;background:{col};"></i><span style="flex:1;min-width:0;">{esc(nm)}</span>'
        f'<b style="flex:none;font-family:var(--num);font-weight:700;">{round(v / tot * 100)}%</b></span>'
        f'<span style="display:block;padding-left:16px;font-family:var(--num);font-size:13px;line-height:19px;color:#6B7280;">{v}{unit}{" · " + extra[nm] if extra and nm in extra else ""}</span></span>'
        for nm, v, col in parts)
    return (f'<div style="display:flex;align-items:center;gap:18px;padding:14px 14px 6px;background:#fff;border:1px solid #E2E8F0;border-radius:10px;">'
            f'{donut(parts, center, sub)}<div style="flex:1;min-width:0;">{leg}</div></div>')


def rings(items):
    """작은 고리 여럿 나란히 — items = [(이름, 맞힌 수, 전체, 과거 기록대로면 %)]. 고리 = 맞힌 비율, 아래 = 이름 · n건 중 m건 · 과거 기록대로면."""
    cells = ""
    for nm, h, t, base in items:
        rate = round(h / t * 100) if t else 0
        cells += (f'<div style="flex:1 1 0;min-width:0;text-align:center;"><span style="display:inline-block;">'
                  f'{donut([("맞음", h, dk.CHART_MAIN), ("틀림", t - h, "#E2E8F0")], f"{rate}%", size=84, w=12)}</span>'
                  f'<span style="display:block;margin-top:6px;font-size:14px;line-height:20px;font-weight:700;color:#111;word-break:keep-all;">{esc(nm)}</span>'
                  f'<span style="display:block;font-family:var(--num);font-size:13px;line-height:19px;color:#6B7280;">{t}건 중 {h}건</span>'
                  f'<span style="display:block;font-family:var(--num);font-size:13px;line-height:19px;color:#6B7280;">과거 기록대로면 {base}%</span></div>')
    return f'<div style="display:flex;gap:6px;padding:14px 8px 12px;background:#fff;border:1px solid #E2E8F0;border-radius:10px;">{cells}</div>'


def says(text, img="grade/mid_question.webp", alt="분석이"):
    """카드 끝 캐릭터 한마디 — 기록에서 보이는 것 + 시나리오 쓰는 습관까지만(종목 · 매매 권유 X — 한국 법 투자자문 선)."""
    return (f'<div style="display:flex;align-items:flex-start;gap:8px;margin:10px 0 0;"><img src="{img}" alt="{alt}" width="36" height="36" style="flex:none;width:36px;height:36px;">'
            f'<div style="flex:1;min-width:0;padding:8px 12px;border-radius:10px;background:#fff;border:1px solid #E2E8F0;font-size:15px;line-height:23px;color:#111;word-break:keep-all;">{text}</div></div>')


def report_page():
    D = report_data()
    tot, hits = len(D), sum(d["hit"] for d in D)
    exp = sum(d["n"] for d in D) / 10   # 과거 기록대로였다면 맞았을 건수(기대값)
    pc = lambda a, b: round(a / b * 100) if b else 0
    sub = lambda f: [d for d in D if f(d)]
    hb = lambda xs: (sum(x["hit"] for x in xs), len(xs), pc(sum(x["n"] for x in xs) / 10, len(xs)))   # (맞힌 수, 전체, 과거 기록대로면 %)
    # 1) 쌓인 맞힌 건수 — 나 vs 과거 기록대로였다면 (선 둘)
    mons = list(range(1, 12))
    cum_me, cum_ex, a, b = [], [], 0, 0.0
    for m in mons:
        a += sum(d["hit"] for d in D if d["mon"] == m)
        b += sum(d["n"] for d in D if d["mon"] == m) / 10
        cum_me.append(a)
        cum_ex.append(round(b, 1))
    line1 = dk.trend_card("", [f"{m}월" for m in mons], [("내가 맞힌 건수(누적)", cum_me, dk.CHART_MAIN, "solid"), ("과거 기록대로였다면", cum_ex, dk.CHART_CMP, "dash")],
                          lambda v: f"{v:.0f}", ends_only=True)
    # 2) 맞힌 비율 흐름 — 최근 20건씩 움직이며: 전체 · 상승 전망만 · 과거 기록대로였다면 (선 셋)
    W = 20
    idx = list(range(W, tot + 1))
    roll = [pc(sum(d["hit"] for d in D[i - W:i]), W) for i in idx]
    roll_ex = [pc(sum(d["n"] for d in D[i - W:i]) / 10, W) for i in idx]
    roll_up = []
    for i in idx:
        ups = [d for d in D[max(0, i - 30):i] if d["up"]][-W:]
        roll_up.append(pc(sum(d["hit"] for d in ups), len(ups)))
    lb = [""] * len(idx)
    for q in (20, 40, 60, 80, 100):
        lb[q - W] = f"{q}번째"
    line2 = dk.trend_card("", lb, [("최근 20건 중 맞힌 비율", roll, dk.CHART_MAIN, "solid"), ("상승 전망만", roll_up, dk.CHART_SERIES[1], "solid"),
                                   ("과거 기록대로였다면", roll_ex, dk.CHART_CMP, "dash")], lambda v: f"{v:.0f}%")
    # 3) 방향
    up_h, up_t, up_b = hb(sub(lambda d: d["up"]))
    dn_h, dn_t, dn_b = hb(sub(lambda d: not d["up"]))
    pie_dir = pie_block([("상승 전망", up_t, dk.CHART_UP), ("하락 전망", dn_t, dk.CHART_DN)], f"{tot}건", "전체",
                        extra={"상승 전망": f"{up_h}건 맞음", "하락 전망": f"{dn_h}건 맞음"})
    ring_dir = rings([("상승 전망", up_h, up_t, up_b), ("하락 전망", dn_h, dn_t, dn_b)])
    # 4) 자신감
    cf = [(CONF_NAME[c],) + hb(sub(lambda d, c=c: d["conf"] == c)) for c in (1, 2, 3)]
    ring_cf = rings(cf)
    # 5) 틀렸을 때
    miss = [d for d in D if not d["hit"]]
    gcol = ["#CBD5E1", dk.CHART_SERIES[2], dk.CHART_DN]
    pie_gap = pie_block([(g, sum(d["gap"] == g for d in miss), gcol[i]) for i, g in enumerate(GAPS)], f"{len(miss)}건", "틀린 전망")
    far = sum(d["gap"] == GAPS[2] for d in miss)
    far_dn = sum(d["gap"] == GAPS[2] and not d["up"] for d in miss)
    # 6) 근거
    bcol = [dk.CHART_MAIN, dk.CHART_SERIES[1], dk.CHART_SERIES[2], "#94A3B8", "#F9A8D4"]
    bs = [(nm,) + hb(sub(lambda d, nm=nm: d["basis"] == nm)) for nm in BASIS]
    pie_b = pie_block([(nm, t, bcol[i]) for i, (nm, h, t, _) in enumerate(bs)], f"{tot}건", "고른 근거",
                      extra={nm: f"{h}건 맞음({pc(h, t)}%) · 과거 기록대로면 {base}%" for nm, h, t, base in bs})
    best = max(bs, key=lambda x: pc(x[1], x[2]) - x[3])
    worst = min(bs, key=lambda x: pc(x[1], x[2]) - x[3])
    most = max(bs, key=lambda x: x[2])
    # 7) 대상
    kn = {"stk": "개별 종목", "ind": "업종", "idx": "지수"}
    ks = [(kn[k],) + hb(sub(lambda d, k=k: d["kind"] == k)) for k in ("stk", "ind", "idx")]
    pie_k = pie_block([(nm, t, dk.CHART_SERIES[i]) for i, (nm, h, t, _) in enumerate(ks)], f"{tot}건", "전망한 대상",
                      extra={nm: f"{h}건 맞음({pc(h, t)}%) · 과거 기록대로면 {base}%" for nm, h, t, base in ks})
    V = lambda t: f"<b>{t}</b>"
    diff = hits - exp
    Q = lambda title, ans, lines, opened=True: f'<div style="margin:0 0 10px;">{cards.question_card(title, ans, "neutral", "#111", lines, opened=opened)}</div>'
    T = lambda t: f'{dk.CHART_TITLE_M}{esc(t)}</span>'
    c1 = Q("과거 기록보다 잘 맞혔나?", f"{abs(diff):.0f}건 {'더' if diff >= 0 else '덜'} 맞힘", [
        ("row", "맞힌 전망", f"{tot}건 중 {hits}건", ""), ("row", "과거 기록대로였다면", f"{exp:.0f}건", "전망마다 붙은 `10번 중 n번`을 더한 값"),
        (T("쌓인 맞힌 건수 (단위 : 건)") + line1, "html"), (T("맞힌 비율 흐름 (단위 : %)") + line2, "html"),
        (says(f"과거 기록대로였다면 {exp:.0f}건인데 {hits}건을 맞혔어요. {V(f'{abs(diff):.0f}건')} 차이라 아직은 과거 기록과 비슷한 수준이에요. 최근 20건만 보면 {V(f'{roll[-1]}%')} 맞혔어요."), "html")])
    c2 = Q("상승 · 하락 어느 쪽을 많이 봤나?", f"상승 {pc(up_t, tot)}%", [
        (T("전망한 방향") + pie_dir, "html"), (T("방향마다 맞힌 비율") + ring_dir, "html"),
        (says(f"하락 전망은 {V(f'{dn_t}건 중 {dn_h}건')} 맞았어요. 과거 기록대로면 {dn_b}%인데 그보다 낮아요. "
              "하락 시나리오를 쓸 때는 과거 기록 줄을 한 번 더 보고 폭을 정하는 방법도 있어요."), "html")])
    hi, lo = cf[2], cf[0]
    c3 = Q("자신감만큼 맞았나?", "자신할수록 덜 맞음" if pc(hi[1], hi[2]) < pc(lo[1], lo[2]) else "자신할수록 더 맞음", [
        (T("자신감마다 맞힌 비율") + ring_cf, "html"),
        (says(f"`{CONF_NAME[3]}`라고 한 {hi[2]}건은 {V(f'{pc(hi[1], hi[2])}%')}, `{CONF_NAME[1]}`라고 한 {lo[2]}건은 {V(f'{pc(lo[1], lo[2])}%')} 맞았어요. "
              "자신감과 결과가 같은 방향으로 움직이지는 않았네요."), "html")])
    c4 = Q("틀렸을 때 얼마나 빗나갔나?", f"크게 빗나감 {far}건", [
        (T("틀린 전망의 빗나간 정도") + pie_gap, "html"),
        ("row", "반대로 5% 이상 움직임", f"{far}건", f"그중 하락 전망이 {far_dn}건"),
        (says(f"틀린 {len(miss)}건 중 {V(f'{far}건')}은 전망과 반대로 5% 넘게 움직였어요. 그 {far}건 가운데 {far_dn}건이 하락 전망이었어요."), "html")])
    c5 = Q("어떤 근거를 주로 골랐나?", most[0], [
        (T("고른 근거의 갈래") + pie_b, "html"),
        (says(f"가장 자주 고른 근거는 {V(most[0])}({most[2]}건)이에요. 과거 기록보다 가장 잘 맞은 갈래는 {V(best[0])}({pc(best[1], best[2])}%), "
              f"가장 덜 맞은 갈래는 {V(worst[0])}({pc(worst[1], worst[2])}%)였어요. 근거 하나로 결과가 정해지지는 않으니 기록으로만 봐 주세요."), "html")])
    c6 = Q("무엇을 주로 전망했나?", ks[0][0] if ks[0][2] >= max(k[2] for k in ks) else max(ks, key=lambda x: x[2])[0], [
        (T("전망한 대상") + pie_k, "html")], opened=False)
    g = 5   # 예시 회원 라벨(백만 감독)
    gr = (f'<span class="mf-gr is-big" data-href="mock_myfc_grade.html" role="link" tabindex="0"><span style="display:inline-flex;margin-right:4px;">{icon(g, 18)}</span>{GRADES[g]}</span>')
    share = ('<div class="mf-open-row"><span><b>성적표 공개</b><small>켜면 내 프로필에서 다른 회원도 봅니다</small></span>'
             '<button type="button" class="mf-sw" role="switch" aria-checked="false" aria-label="성적표 공개"><i></i></button></div>')
    note = ('<div class="mf-alt" style="margin:0 0 14px;"><h3>예시 = 시나리오 100건이 쌓인 회원</h3>'
            '<p>`기록` 탭 예시(26건 · 작가 지망생)와 다른 회원입니다. 숫자는 만든 예시 기록 100건에서 그대로 센 값. 파이 그래프는 새 그래프 유형(확정되면 디자인 가이드라인 9절에 넣음).</p></div>')
    js = """<script>(function(){var s=document.querySelector('.mf-sw');if(s)s.addEventListener('click',function(){s.setAttribute('aria-checked',s.getAttribute('aria-checked')!=='true');});
document.querySelectorAll('.mf-gr[data-href]').forEach(function(g){g.addEventListener('click',function(){location.href=g.dataset.href;});});})();</script>"""
    body = (f'<div class="mf-me"><img src="{AV}{mc.ME_AVA}.webp" alt=""><b>{esc(ME)}</b>{gr}</div>'
            + mine_tabs("성적표") + note + share
            + cheer_bubble(f"시나리오 {tot}건 중 {hits}건을 맞혔어요.", f"과거 기록대로였다면 {exp:.0f}건이에요.", img="grade/mid_question.webp", alt="분석이")
            + c1 + c2 + c3 + c4 + c5 + c6 + js)
    frame("내 시나리오 기록", body, "성적표", back="mock_myfc_list.html")


def mine_page():
    """12-02 사용자: 제목 `내 시나리오 기록` · 라벨 단계 줄 삭제 · 쓴 날 순(최신 위, 달마다 묶음) · 한 줄 목록(내 이름 반복 X) ·
    누르면 그 기록의 글 화면(전망을 연 화면 — 그 아래 댓글). 아래 = 쪽 번호(한 쪽 10줄).
    맨 위 회색 카드 = 맞힌 전망 n건 중 m건 → 총 점수 → 구분선 아래 다음 라벨까지 막대(라벨 설명 화면과 같은 막대)."""
    mine = [(f[1], f[2], f[3], f[4], f[5], f[6], WROTE[(f[1], f[5])]) for f in FC if f[0] == ME] + MINE_OLD + _more_old()
    mine.sort(key=lambda r: r[6], reverse=True)
    done = [r for r in mine if r[5] != "run"]
    hit = sum(r[5] == "hit" for r in done)
    score, g = my_score(), GRADE_OF[ME]
    pages = [mine[k:k + PER_PAGE] for k in range(0, len(mine), PER_PAGE)]
    lst = ""
    for pi, pg in enumerate(pages):
        one, mon = "", ""
        for tgt, up, pct, days, until, st, wrote in pg:
            m = int(wrote.split(".")[0])
            if m != mon:
                one += ("</ul>" if mon else "") + f'<div class="mf-mon">2026년 {m}월</div><ul class="mf-rec">'
                mon = m
            n = n10(tgt, up, pct, days)
            right = (f'{pts(n, st, tgt)}{status(st)}' if st != "run" else f'<span class="mf-rw">{until} 판정</span>')
            one += (f'<li><a class="mf-ri" href="mock_myfc_open.html"><span class="mf-rd">{wrote.lstrip("0")}</span><span class="mf-rm">'
                    f'<span class="mf-r1"><b>{esc(tgt)}</b><span class="mf-dir {"mf-up" if up else "mf-dn"}">{"+" if up else "−"}{pct}% 이상 {"상승" if up else "하락"}</span></span>'
                    f'<span class="mf-r2" style="display:block;">{term(days, until)} · 과거 기록 10번 중 {n}번</span></span>'
                    f'<span class="mf-rs">{right}</span></a></li>')
        lst += f'<div data-pg-pane="{pi + 1}"{"" if pi == 0 else " hidden"}>{one}</ul></div>'
    arrow = lambda d, path: (f'<button type="button" class="mf-pa" data-pg-step="{d}" aria-label="{"이전" if d < 0 else "다음"} 쪽">'
                             f'<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="{path}"/></svg></button>')
    pager = ('<nav class="mf-pg" aria-label="쪽 번호">' + arrow(-1, "M10 3 5 8l5 5")
             + "".join(f'<button type="button" class="mf-pn" data-pg="{k + 1}" aria-current="{"page" if k == 0 else "false"}">{k + 1}</button>' for k in range(len(pages)))
             + arrow(1, "M6 3l5 5-5 5") + '</nav>') if len(pages) > 1 else ""
    gr = (f'<span class="mf-gr is-big" data-href="mock_myfc_grade.html" role="link" tabindex="0"><span style="display:inline-flex;margin-right:4px;">'
          f'{icon(g, 18)}</span>{GRADES[g]}</span>')
    gauge = f'<div style="background:#fff;border:1px solid #E2E8F0;border-radius:10px;padding:10px 29px 18px;">{grade_gauge(g, score)}</div>'
    # 12-17 사용자: 캐릭터로 꾸밈 — 하락이(엄지 척 · 윙크 `down_thumb`) + 말풍선(맞힌 전망 · 총 점수), 아래 등급 막대 그대로
    stk = "../../comments/output/stickers/c_down_thumb.webp"   # 댓글 스티커 사본(자산 대장)
    say = (f'<span style="display:block;">맞힌 전망은 {len(done)}건 중 <b style="font-weight:700;color:#111;">{hit}건</b>이에요.</span>'
           f'<span style="display:block;margin-top:4px;">총 점수는 <b style="font-weight:700;color:#111;">{score}점</b>이에요.</span>')
    talk = (f'<div style="display:flex;align-items:flex-end;gap:10px;margin:0 0 12px;">'   # 말풍선 꼴 = 모의투자 다시 시작 안내(mock_invest.char_say)와 같음
            f'<img src="{stk}" alt="" width="72" height="72" style="flex:none;display:block;width:72px;height:72px;">'
            f'<div style="position:relative;flex:1 1 auto;min-width:0;background:#fff;border:1px solid #E2E8F0;border-radius:12px;padding:10px 12px;font-size:16px;line-height:24px;color:#333;">'
            f'<span aria-hidden="true" style="position:absolute;left:-6px;bottom:18px;width:10px;height:10px;background:#fff;border-left:1px solid #E2E8F0;border-bottom:1px solid #E2E8F0;transform:rotate(45deg);"></span>'
            f'{say}</div></div>')
    card = dk.dcard(talk + gauge, "neutral")
    js = """<script>(function(){var P=1,N=document.querySelectorAll('[data-pg-pane]').length;
function go(k){P=Math.max(1,Math.min(N,k));document.querySelectorAll('[data-pg-pane]').forEach(function(x){x.hidden=+x.dataset.pgPane!==P;});
document.querySelectorAll('.mf-pn').forEach(function(b){b.setAttribute('aria-current',+b.dataset.pg===P?'page':'false');});
document.querySelectorAll('.mf-pa').forEach(function(b){b.disabled=(+b.dataset.pgStep<0&&P===1)||(+b.dataset.pgStep>0&&P===N);});
var t=document.querySelector('.mf-rec-top');if(t&&t.getBoundingClientRect().top<0)t.scrollIntoView({block:'start'});}
document.querySelectorAll('.mf-pn').forEach(function(b){b.addEventListener('click',function(){go(+b.dataset.pg);});});
document.querySelectorAll('.mf-pa').forEach(function(b){b.addEventListener('click',function(){go(P+(+b.dataset.pgStep));});});go(1);
document.querySelectorAll('.mf-gr[data-href]').forEach(function(g){g.addEventListener('click',function(){location.href=g.dataset.href;});});})();</script>"""
    body = (f'<div class="mf-me"><img src="{AV}{mc.ME_AVA}.webp" alt=""><b>{esc(ME)}</b>{gr}</div>'
            + f'<div style="margin:16px 0 0;">{card}</div><div class="mf-rec-top"></div>' + lst + pager + js)
    frame("내 시나리오 기록", body, "내 기록", back="mock_myfc_list.html")


# 등급 설명 화면 (기획 3-5 · 3-6절) — 아래 셋 = 점수, 위 다섯 = 과거 기록보다 얼마나 더 맞혔나(운만으로 닿는 비율)
#   11-30 디자인 가이드라인대로 다시 그림 — 값은 모두 design_kit · cards(따로 적은 CSS 없음)
# 라벨 단계 = (이름, 오른쪽 값, 왜 그 이름인지 풀이) — 11-30 사용자: 값만 두지 말고 단계마다 재미있는 말로 풀기(합니다체)
# 라벨 단계 = (이름, 그림 속 캐릭터, 풀이) — 11-30 사용자: 줄마다 캐릭터 그림(왼쪽) + 라벨 · 풀이(오른쪽), 점수는 문장 속에(아래 세 단계만)
LADDER = [("작가 지망생", "하락이", "누구나 <b>0점</b>, 여기서 시작합니다. 아직 맞힌 전망은 없어도, 머릿속 시나리오만큼은 이미 대작입니다."),
          ("신인 작가", "상승이", "<b>10점</b>이 되면 드디어 데뷔입니다. 상상으로 쓴 이야기가 몇 번은 현실이 됐다는 뜻입니다."),
          ("초보 다큐 감독", "하락이", "<b>30점</b>이 되면 쓴 이야기가 자꾸 사실이 됩니다. 이쯤 되면 상상이 아니라 기록이라, 펜을 내려놓고 카메라를 듭니다."),
          ("전문 다큐 감독", "상승이", "여기부터는 점수로 오를 수 없습니다. 운으로 기대되는 것보다 훨씬 많이 맞혀야 합니다. 감이 좋다는 말을 듣기 시작합니다."),
          ("흥행 감독", "하락이", "우연이라고 하기 어려워집니다. 촉이 남다르다는 소문이 돌고, 사람들이 다음 작품을 기다립니다."),
          ("백만 감독", "상승이", "극장 간판에 불이 켜집니다. 이쯤 되면 족집게 소리를 듣습니다."),
          ("천만 감독", "하락이", "시사회 하늘에 서치라이트가 켜집니다. 점쟁이도 울고 갈 수준입니다."),
          ("거장", "상승이", "거장의 반열에 올랐습니다. 우주의 기운이 모여야 오를 수 있는 자리입니다. 거의 예언자, 미래를 아는 자입니다.")]
CAST_PX = 130   # 라벨 단계 오른쪽 캐릭터 그림 — 72 × 1.8 = 129.6 → 130 (11-30 사용자 1.8배). 좁은 폭에서는 칸 폭까지만(정사각 유지)


def cast(i, who_):
    """전문 다큐 감독(4) ~ 거장(8) 줄 오른쪽 캐릭터 그림 = output/grade/cast_n.webp. 아직 없으면 점선 자리(누가 나오는지)."""
    f = f"cast_{i + 1}.webp"   # 1 ~ 3 = 아래 세 단계(11-30 둘째 판 ref/cast_sheet_123.webp)
    if os.path.exists(os.path.join(OUT, "grade", f)):
        return f'<img src="grade/{f}" alt="" width="{CAST_PX}" height="{CAST_PX}" style="display:block;width:100%;height:auto;aspect-ratio:1/1;">'
    return (f'<span style="display:flex;align-items:center;justify-content:center;width:100%;aspect-ratio:1/1;box-sizing:border-box;'
            f'border:2px dashed #CBD5E1;border-radius:12px;background:#F8FAFC;font-size:12px;line-height:18px;font-weight:400;color:#6B7280;text-align:center;">그림 자리<br>{who_}</span>')


NOW_PILL = dk.pill("현재", "area")   # 현재 단계 표시 = 외곽선 라벨(가이드라인 8절) — 라벨 설명 · 내 기록 같은 꼴 (11-30 사용자 `지금` → `현재`)


def ladder_icon(i, w=31):   # 31 = 값 줄(17/25)과 높이 차가 짝수 → 세로 가운데가 정수
    """사다리 줄 아이콘 — 거장(1.35배)도 줄 높이를 바꾸지 않게 w × w 칸 안에 두고 넘치는 만큼 음수 여백(정수)."""
    ic = icon(i, w)
    if i < 7:
        return ic
    over = round(w * 1.35) - w   # 31 → 11
    a, b = over // 2, over - over // 2
    return (f'<span style="display:inline-flex;flex:none;width:{w}px;height:{w}px;">'
            f'<span style="display:inline-flex;margin:-{a}px -{b}px -{b}px -{a}px;">{ic}</span></span>')


def mid_card(rows, left=None, short=False):
    """이름 · 값 카드(dk.crow) — 보조 줄을 이름 칸 아래(sub_block)에 두어 오른쪽 값이 두 줄의 세로 가운데(가이드라인 7-1)."""
    inner = "".join(dk.crow(n, v, sub, first=(i == 0), left=left, short=short, sub_block=True) for i, (n, v, sub) in enumerate(rows))
    out = f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{inner}</span></div>'
    return out


def cheer_bubble(line1, line2, img="grade/up_walk.webp", alt="상승이"):
    """상승이 + 말풍선 — 연한 회색 바탕 #F1F5F9 · 글자 검정(11-30 사용자). 둘째 줄 = 시나리오 말 한마디(11-30 사용자: 상투적인 `힘내세요` 말고)."""
    up = img   # 기본 = 가방 메고 걸어가는 상승이(강좌 c_up_walk 사본 — 목업 서버는 output 폴더만 내줌) = 데뷔를 향해 가는 중
    return (f'<div style="display:flex;align-items:center;gap:10px;margin:0 0 16px;">'
            f'<img src="{up}" alt="{alt}" width="56" height="56" style="flex:none;display:block;width:56px;height:56px;">'
            f'<div style="position:relative;flex:1;min-width:0;padding:10px 14px;border-radius:12px;background:#F1F5F9;color:#111;font-size:16px;line-height:24px;">'
            f'<span style="position:absolute;left:-6px;top:50%;margin-top:-6px;width:12px;height:12px;background:#F1F5F9;transform:rotate(45deg);"></span>'
            f'<span style="position:relative;display:block;color:#111;">{line1}</span><span style="position:relative;display:block;font-weight:700;">{line2}</span></div></div>')


def icon_title(glyph, t, top=54):
    """아이콘 소제목 — 기본형 아이콘(회색 원 22, 글자와 6) + 18px 굵게(11-30 사용자: 카드 문장 `신인 작가까지 …` 과 같은 크기)."""
    return (f'<div data-sub="1" style="display:flex;align-items:center;gap:6px;margin:{top}px 0 10px;padding-left:{dk.ALIGN_PX}px;'
            f'font-size:18px;line-height:28px;font-weight:700;color:#111;">{dk.soft_icon(glyph)}<span>{esc(t)}</span></div>')


def bare_gauge(g):
    """범위 막대에서 `※ 제목 · 범례` 줄과 흰 카드 틀을 뺌 — 흰 카드 안이라 카드 안 카드가 되지 않게(가이드라인 7-1)."""
    head_end = g.index(f'<span style="{dk.MULTI}')
    g = g[head_end:]
    g = g.replace(f'<span style="{dk.MULTI}margin:0 {dk.CHART_CARD_X}px;">', '<span style="display:block;">', 1)
    g = g.replace(f'padding:{dk.SEP_GAP - dk.VP - 1}px 12px {12 - 3}px;', 'padding:6px 0 0;', 1)
    # 11-30 사용자: 상승이 = 우리 상승 색 — 채운 구간 = 막대 그래프 연한 빨강(dk.BAR_PASTEL 상승), 말풍선 = 상승 20% 밝게, 점 = 상승(가이드라인 9절 가로 막대 + 말풍선)
    return g.replace("#BFDBFE", dk.BAR_PASTEL["positive"][0]).replace("#64748B", dk.lighten(dk.UP, 0.2))


def body_p(t, extra=""):
    """카드 밖 본문 문단 = 19/35 #333 · 왼쪽 시작선 6 (가이드라인 2 · 3절)."""
    return f'<p style="{dk.SEO_LEAD}padding-left:{dk.ALIGN_PX}px;{extra}">{t}</p>'


def grade_gauge(g, score, nxt=10):
    """다음 라벨까지 막대 — 라벨 설명 화면 · 내 시나리오 기록 같은 것(양 끝 = 지금 라벨 0점 · 다음 라벨 n점, 점 = 지금 점수)."""
    gauge = cards.range_gauge(0, nxt, score / nxt * 100, 0, lambda v: f"{v}점", "", f"{GRADES[g + 1]}까지", f"현재 {score}점", f"{score}점",
                              ends_text=(f"@@E0@@{GRADES[g]} 0점", f"{GRADES[g + 1]} {nxt}점@@E1@@"))
    tag = lambda i, side: f'<span style="display:inline-flex;vertical-align:-4px;margin-{side}:4px;">{icon(i, 18)}</span>'
    return bare_gauge(gauge).replace("@@E0@@", tag(g, "right")).replace("@@E1@@", tag(g + 1, "left"))


def my_score():
    """내 점수 = 맞힌 전망(작은 종목 제외)마다 10 − n."""
    return sum(10 - n10(f[1], f[2], f[3], f[4]) for f in FC if f[0] == ME and f[6] == "hit" and f[1] not in SMALL)


def grade_page(empty=False):
    mine = [f for f in FC if f[0] == ME and f[6] == "hit" and f[1] not in SMALL]
    score = sum(10 - n10(f[1], f[2], f[3], f[4]) for f in mine)
    g = GRADE_OF[ME]
    nxt = 10   # 다음 라벨(신인 작가) 점수
    V = lambda t: f'<span style="color:#111;font-weight:700;">{t}</span>'   # 핵심 숫자 = 우선 검정 굵게(11-30 사용자: 보라 말고 — 가이드라인 5절 강조 ③ 와 다름, 확정 때 가이드 정리)
    # 아이콘은 자리표만 넣고 카드를 만든 뒤 바꿔 끼움 — dk.crow 의 괄호 처리(paren) · 질문 카드의 esc 가 아이콘 HTML 을 건드림
    # 줄 = 왼쪽 캐릭터 그림(130, 좁은 폭에서는 카드 폭 40%까지) · 오른쪽 라벨(아이콘 + 이름 + 현재) → 풀이 14/20 회색. 구분선 · 위아래 보이는 22 = 이름 · 값 카드와 같게(dk.SEP_GAP)
    pad = dk.SEP_GAP - dk.VP - 1
    # 11-30 사용자: 신인 작가 · 거장 그림 +10%(130 → 144, 칸은 그대로 · 양옆 7 넘침) · 초보 다큐 감독 −15%(→ 110, 가운데) · 그림 ~ 글 14 + 15 = 29
    size = {1: "width:calc(100% + 14px);margin-left:-7px;", 7: "width:calc(100% + 14px);margin-left:-7px;", 2: "width:calc(100% - 20px);margin-left:10px;"}
    ladder = "".join(
        f'<div style="display:flex;align-items:center;gap:29px;padding:{pad}px 12px;{"" if i == 0 else dk.MULTI_SEP}">'
        f'<div style="flex:0 0 {CAST_PX}px;max-width:40%;"><div style="{size.get(i, "")}">{cast(i, who_)}</div></div>'
        f'<div style="flex:1;min-width:0;">'
        f'<div style="display:flex;align-items:center;gap:{16 if i == 7 else 8}px;font-size:{dk.NAME};line-height:{dk.LH_CARD};font-weight:700;color:#111;">@@GI{i}@@<span>{esc(n)}{NOW_PILL if i == g else ""}</span></div>'
        f'<div style="margin-top:{14 if i == 7 else 6}px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.SUB};">{sub.replace("<b>", "<b style=\'color:#111;\'>")}</div></div></div>'
        for i, (n, who_, sub) in enumerate(LADDER))
    ladder = f'<div data-cards="1" style="margin:0 0 8px;background:#fff;border:1px solid #E2E8F0;border-radius:8px;">{ladder}</div>'
    for i in range(8):
        ladder = ladder.replace(f"@@GI{i}@@", ladder_icon(i, 24))
    # 내 현재 상태 = 회색 질문 카드: 질문 앞 내 캐릭터(동그라미) · 답 = 라벨 아이콘 + 이름 · 펼친 쪽 = 다음 라벨까지 막대(cards.range_gauge, 양 끝 = 지금 라벨 · 다음 라벨)
    gauge = grade_gauge(g, score, nxt)
    bubble = cheer_bubble(f"{GRADES[g + 1]}까지 {V(f'{nxt - score}점')} 남았습니다.", f"{GRADES[g + 1]} 데뷔가 코앞입니다!")
    # 11-30 사용자: `내 현재 상태는? 작가 지망생` 줄 지움 → 말풍선(카드 밖) + 막대만 든 카드(흰 바탕 · 연한 테두리 · 좌우 29). 6점 = 막대 위 점 · 말풍선
    me_card = bubble + f'<div style="margin:0 0 8px;background:#fff;border:1px solid #E2E8F0;border-radius:10px;padding:10px 29px 18px;">{gauge}</div>'
    # 전망을 한 번도 안 올린 회원 = 막대 카드 없이 하락이(작가 지망생 그림의 주인공) 말풍선만 — grade-empty 화면
    # 11-30 사용자: 건방져 보이지 않게 부드럽게 권유 · 로그인 안 한 방문자에게도 보임. 그림 = 엄지 든 하락이(강좌 c_down_thumb 사본). 누르면 회원 = 적기 · 방문자 = 로그인 → 가입 동의
    no_fc = cheer_bubble("아직 올린 시나리오가 없습니다.", "가볍게 한 편 써 보세요. 처음엔 안 맞는 게 당연합니다.", img="grade/down_thumb.webp", alt="하락이")
    no_fc = f'<a href="mock_myfc_join.html" style="display:block;color:inherit;text-decoration:none;">{no_fc}</a>'
    # 점수 = 기본 1점 + 더 받는 점수(9 − n) = 10 − n (3-6절) — 10번 중 9번 있던 사실은 기본 1점만, 한 번 드물어질 때마다 1점씩 더
    ex1 = mid_card([("과거에 꽤 있었던 사실을 맞히면", V("4점"), "지난 10년 10번 중 6번 · 기본 1점 + 3점"),
                    ("과거 드물었던 사실을 맞히면", V("8점"), "지난 10년 10번 중 2번 · 기본 1점 + 7점")], short=True)   # 값이 짧아 이름 칸 75%(가이드라인 7-4)
    # 맨 위 그림 = 시황 글 배너처럼 좌우 끝까지 꽉(모서리 없음, story_render 와 같은 방식) + 제목 줄 아래 구분선 없음
    side = 14   # 폰 본문 좌우 여백
    hero = (f'<style>body:has([data-label-hero]) .pr-sticky{{border-bottom:0;margin-bottom:0;box-shadow:-{side}px 0 0 var(--surface,#fff),{side}px 0 0 var(--surface,#fff);}}</style>'
            f'<figure data-label-hero="1" data-bleed="1" style="margin:0 -{side}px 20px;"><img src="grade/hero_label.webp" '
            'alt="상승이가 시나리오에 그린 상승 그래프가 실제 주가 그래프와 맞아 기뻐하고, 하락이가 그 순간을 카메라로 찍는 그림" width="1280" height="721" '
            'style="display:block;width:100%;height:auto;border-radius:0;"></figure>')
    body = (hero + f'<p data-seo-lead="1" style="{dk.SEO_LEAD}margin-bottom:{dk.LEAD_CARD_GAP}px;padding-left:{dk.ALIGN_PX}px;">'
            '상상으로 쓴 이야기가 실제로 맞아 가면 사실의 기록, 다큐가 됩니다. 더 많이 맞히면 많은 사람이 찾는 영화가 됩니다. 그래서 라벨 이름이 작가에서 다큐 감독, 흥행 감독으로 올라갑니다.</p>'
            + (no_fc if empty else me_card)
            + icon_title("target", "점수 받는 법")
            + body_p("전망이 맞으면 기본 1점을 받습니다. 여기에 과거 기록에서 드물었던 사실일수록 점수를 더 받습니다. 전망할 수 있는 가장 흔한 사실(지난 10년 10번 중 6번)을 맞히면 4점, 그보다 한 번 드물 때마다 1점씩 더 받습니다.") + ex1
            + icon_title("trend", "전문 다큐 감독이 빨리 되는 방법")
            + body_p("전문 다큐 감독부터는 점수로 오르지 않습니다. 방법은 하나, 운으로 기대되는 것보다 더 많이 맞히는 것입니다. "
                     "아무렇게나 적어도 어느 정도는 맞기 마련인데, 그보다 얼마나 더 맞혔는지를 봅니다.")
            + icon_title("bars", "라벨 단계") + ladder
            + dk.excl_note("틀려도 점수는 깎이지 않고, 한번 오른 라벨은 내려가지 않습니다.", margin=f"14px 0 0 {dk.ALIGN_PX + 6}px"))
    frame("라벨 설명", body, "라벨 설명 (처음)" if empty else "라벨 설명", back="mock_myfc_mine.html")


JOIN_CSS = """<style>
.mf-j-lab{margin:26px 0 12px;font-size:16px;line-height:24px;font-weight:400;color:#333;}
.mf-j-lab:first-child{margin-top:4px;}
.mf-j-all{display:flex;align-items:center;gap:10px;padding:14px 12px;border:1px solid #E2E8F0;border-radius:8px;background:#F8FAFC;font-size:16px;line-height:24px;font-weight:700;color:#111;cursor:pointer;}
.post-body .mf ul.mf-j-list{list-style:none;margin:6px 0 0;padding:0;}
.mf-j-list li{display:flex;align-items:center;gap:10px;padding:12px;font-size:16px;line-height:24px;color:#333;}
.mf-j-list li label{display:flex;align-items:center;gap:10px;flex:1;min-width:0;cursor:pointer;}
.mf-j-list li a{flex:none;font-size:14px;line-height:20px;color:#6B7280 !important;text-decoration:underline;}
.mf-j input[type=checkbox]{flex:none;width:20px;height:20px;margin:0;accent-color:#111;}
.mf-j-need{flex:none;font-size:14px;line-height:20px;color:#6B7280;}
</style>"""


def join_page():
    """가입 동의 — 구글 로그인 뒤 처음 온 사람에게 한 번만, 동의 셋만(11-30 사용자: 별명은 여기서 받지 않음).
    순서 = 구글 로그인 → 이 화면(약관 동의) → 이미 있는 `프로필 만들기`(별명 · 그림, comments/board/board.js · 목업 mock_comments_pset-*) → 하려던 일(글쓰기 · 전망 적기). 댓글 · 전망 시나리오 공통 · 공개 전 법 검토 대상(기획 7절).
    저장하는 것 = 회원 구분값(구글이 준 계정 번호) · 별명 · 프로필 그림 고른 것 · 소개 글 · 가입한 때 · 쓴 글과 전망 · 제재 기록. 이메일은 우리 서버에 두지 않음(infra/board schema.sql users)."""
    items = [("이용약관에 동의합니다", "보기", "../../site-pages/output/mock_terms.html"),   # 초안 = site-pages/terms_text.py
             ("개인정보 수집 · 이용에 동의합니다", "보기", "../../site-pages/output/mock_privacy-v2.html"),
             ("만 14세 이상입니다", "", "")]
    lis = "".join(f'<li><label><input type="checkbox" data-need><span>{esc(t)}</span><span class="mf-j-need">(필수)</span></label>'
                  + (f'<a href="{h}">{esc(a)}</a>' if a else "") + '</li>' for t, a, h in items)
    body = (JOIN_CSS + '<div class="mf-w mf-j" data-no-share="1">'   # 본인만 보는 화면 = 공유 버튼 숨김
            '<div class="mf-j-lab">Newfact를 쓰려면 아래 내용에 동의해 주세요.</div>'
            '<label class="mf-j-all"><input type="checkbox" data-all><span>모두 동의합니다</span></label>'
            f'<ul class="mf-j-list">{lis}</ul>'
            '<button class="mf-send" type="button" disabled>동의하고 계속</button>'
            '</div>'
            """<script>(function(){var W=document.querySelector('.mf-j'),all=W.querySelector('[data-all]'),ns=W.querySelectorAll('[data-need]'),btn=W.querySelector('.mf-send');
function ok(){var a=true;ns.forEach(function(c){if(!c.checked)a=false;});all.checked=a;btn.disabled=!a;}
all.addEventListener('change',function(){ns.forEach(function(c){c.checked=all.checked;});ok();});
ns.forEach(function(c){c.addEventListener('change',ok);});
btn.addEventListener('click',function(){location.href='../../comments/output/mock_comments_pset-locked.html';});})();</script>""")
    frame("약관 동의", body, "가입 동의", back="mock_myfc_grade.html")


def leave_page():
    """회원 탈퇴 — 실제 화면은 댓글 목업(comments/mock_comments_leave.html · leave_win)이 같은 꼴로 가져감, 이 목업은 같은 값으로 맞춰 둠(12-01 버튼 = 가이드 기본 버튼).
    프로필 설정 화면 맨 아래 `회원 탈퇴`에서 들어옴(11-30 밤 사용자: 탈퇴하면 전부 지움 · 보관 없음 · 탈퇴 화면 필요).
    서버 = 이미 있는 DELETE /v1/me(infra/board leave) — 지금은 제재 · 하루 수를 남기므로 `전부 지움`으로 고쳐야 함(댓글 맥). 전망 기록 삭제는 전망 서버를 만들 때."""
    gone = ["내가 쓴 댓글과 답글", "전망 시나리오와 맞음 · 틀림 기록", "점수와 라벨", "별명 · 소개 · 프로필 그림", "좋아요 · 싫어요 · 신고 기록"]
    lis = "".join(f'<li><span>{esc(t)}</span></li>' for t in gone)
    body = (JOIN_CSS + '<style>.post-body .mf ul.mf-l-list{list-style:none;margin:0 0 4px;padding:6px 12px 6px 14px;border:1px solid #E2E8F0;border-radius:8px;background:#fff;}'
            '.mf-l-list li{display:flex;align-items:center;gap:8px;padding:9px 0;font-size:16px;line-height:24px;color:#111;}'
            '.mf-l-list li::before{content:"";flex:none;width:3px;height:3px;border-radius:50%;background:#111;}'
            '</style>'
            '<style>.mf-lv .mf-j-lab:first-child{margin:14px 0 12px 13px;}.mf-lv .mf-j-all input{accent-color:#2563EB;}.mf-lv .mf-send{width:50%;margin:33px auto 0;}</style>'   # 11-30 밤: 위 여백 +10 · 첫 문장 = 글머리표 점 세로선 · 체크 파랑 · 버튼 가로 50%
            '<div class="mf-w mf-j mf-lv" data-no-share="1">'
            '<div class="mf-j-lab">탈퇴하면 아래 정보가 모두 삭제됩니다.</div>'
            f'<ul class="mf-l-list">{lis}</ul>'
            + dk.excl_note("삭제된 정보는 복구할 수 없습니다. 답글이 달린 글은 다른 사람의 답글을 지키기 위해 ‘삭제된 글입니다’로 자리만 남습니다.", margin="10px 0 0 13px")
            + '<label class="mf-j-all" style="margin-top:22px;"><input type="checkbox" data-ok><span>모두 삭제되는 것을 확인했습니다</span></label>'
            '<button class="mf-send mf-l-out" type="button" disabled>탈퇴하기</button>'
            '</div>'
            """<script>(function(){var W=document.querySelector('.mf-j'),ok=W.querySelector('[data-ok]'),btn=W.querySelector('.mf-send');
ok.addEventListener('change',function(){btn.disabled=!ok.checked;});
btn.addEventListener('click',function(){location.href='mock_myfc_list.html';});})();</script>""")
    frame("회원 탈퇴", body, "회원 탈퇴", back="../../comments/output/mock_comments_pset-locked.html")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    list_page()
    open_page(FC[0], "전망을 연 화면", FC_CMTS)
    # 가상 투자자 전망을 연 화면 = mock_write_alts.char_page(근거 줄마다 근거 풀이를 붙여 그림)
    report_page()
    mine_page()   # 옛 적기 화면(write_page → mock_myfc_write.html)은 12-02 사용자 삭제 — 전망 글쓰기 과정(mock_write_alts.py D)만
    grade_page()
    grade_page(empty=True)
    join_page()
    leave_page()
