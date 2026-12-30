"""목업 보기 서버 — 태블릿·휴대폰에서 즐겨찾기 하나로 모든 목업을 연다.

    python experiments/mock_server.py          # 포트 8800 고정
    python experiments/mock_server.py 8801     # 포트 바꾸기

- `/` 인덱스는 열 때마다 experiments/*/output/*.html 을 새로 읽는다 — 목업이 늘거나 바뀌어도 새로고침만 하면 된다.
- 주소가 바뀌지 않게 포트를 고정하고, IP 대신 맥 이름(.local) 주소도 함께 찍는다.
- 같은 와이파이에 열리므로 output 폴더 밖(.env 등)은 내주지 않는다.
- 즐겨찾기(☆ 누르기)는 맨 위에. 기록(즐겨찾기 · 휴지통 · 보관 · 고친 기록)은 비공개 저장소 alphascope-docs/mock-prefs/<PC이름>.json —
  PC 마다 자기 파일만 쓰고 목록은 모든 PC 파일을 합친다(같은 목업을 다르게 정했으면 나중 것). 서버를 켤 때 · 10분마다 다른 PC 기록을 받고,
  누르면 20초 뒤 자기 파일만 커밋 · 푸시 → 집 · 회사가 같은 목록, git 충돌 없음 (12-02). 옆에 alphascope-docs 가 없으면 옛 .mock_prefs.json.
  아래 `.mock_prefs.json "…"` 은 그 기록 안의 칸 이름.
-: 이름으로 찾기 · 자주 연 목업 삭제, 종목 목업은 `한국 종목` · `미국 종목` 대신 종목 이름(삼성전자 · 애플)을 보인다.
-: ① 쓰지 않는 목업은 지우지 않고 `/archive` 한 곳에 묶는다(목록 · 최근 · 묶음에서 빠짐, 되돌리기 버튼). 기록 = .mock_prefs.json "archive".
  ② 사용자 여정 테스트 `/j/…` — 같은 목업 파일을 보내면서 하단 고정 메뉴(홈 · 미국 증시 · 한국 증시 · 종목 · 인물)를 붙이고,
  블로그 주소 링크(종목 페이지 · 리포트 · 인물 발언 · 증시 전망)를 다른 목업으로 이어 준다. 목업 파일은 건드리지 않는다(보낼 때만) — 목업을 다시 그리면 여정도 최신.
-: 목업 목록 오른쪽 위 수정(연필) 아이콘을 누르면 목업 줄마다 `보관`(확정 → 보관 중인 목업 /week) · `휴지통`(/archive).
  보관한 줄은 /week 에서 연필을 누르면 `진행 중으로` 로 되돌린다(발행된 화면 LIVE 는 표가 정하므로 버튼 없음).
  `/archive` 에서는 줄마다 `복원`. 파일은 지우지 않는다.
-. Claude 가 목업을 만들거나 고치면
      python experiments/mock_server.py --new "stock-lists/mock_stock-lists-guest-kr.html" "stock-lists/mock_stock-lists-member.html" --note "무엇을 바꿨나 한 줄"
  로 고친 기록을 남긴다(파일 패턴 가능, 서버가 꺼져 있어도 됨). 기록 = .mock_prefs.json "changed" — 목록의 고친 순서 · 보관 판정에 쓴다.
  rebuild_mocks 다시 그리기처럼 내용이 그대로인 갱신은 기록하지 않는다.
-. 첫 화면 = 진행 중인 목업만(PLAN = 발행 예정 · 미확정 · 보류 + 즐겨찾기). 확정 · 발행된 목업(LIVE)은 날짜와 상관없이
  맨 아래 버튼 `보관 중인 목업`(/week) 으로. `쓰지 않는 목업` 은 휴지통(/archive)으로 이름을 바꿨다 — 시안이 확정되면 Claude 가
  대표 목업을 PLAN 에서 LIVE 로 옮기고(= 보관 중인 목업), 지난 시안은
      python experiments/mock_server.py --trash "stock-board/mock_board_*" --note "11-22 시안 A 확정"
  로 지난 시안을 바로 휴지통에 넣는다(파일은 그대로, 휴지통에서 복원).
  `고친 시각` = --new 기록(열어도 남는 "changed") 과 git 마지막 커밋(`목업 다시 그리기` 커밋 · 합치기 제외) 중 늦은 것.
  파일 수정 시각은 rebuild_mocks 가 모든 목업을 다시 써서 쓰지 않는다. git 에 없는 파일(.gitignore 폴더)은 만든 시각(birthtime).
-. PLAN 에 남겨 둔 채 보관하려면
      python experiments/mock_server.py --week "course/mock_study_list.html" "course/mock_착각-*"
  로 `보관 중인 목업` 으로 넘긴다(기록 = .mock_prefs.json "week"). 그 뒤에 다시 고치면(--new · 실제 커밋) 첫 화면으로 돌아온다.
"""
import html
import re
import json
import threading
import os
import socket
import subprocess
import sys
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, unquote, urlparse

BASE = os.path.dirname(os.path.abspath(__file__))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8800
IS_WIN = os.name == "nt"
# 윈도우: 작업 스케줄러가 창 없는 pythonw 로 켜므로, git 등을 부를 때마다 콘솔 창이 깜빡이지 않게 숨긴다(Mac 은 그대로)
NOWIN = {"creationflags": subprocess.CREATE_NO_WINDOW} if IS_WIN else {}
# 윈도우(회사 PC) = 이 PC 안에서만(127.0.0.1) — 사내망의 다른 기기가 목업 · 휴지통 비우기에 닿지 않게. Mac = 태블릿으로 보니 그대로 0.0.0.0
HOST = os.environ.get("MOCK_HOST") or ("127.0.0.1" if IS_WIN else "0.0.0.0")

# 폴더 이름 → 인덱스에 보일 이름. 없는 폴더는 폴더 이름 그대로.
LABELS = {
    "asset-catalog": "그림 자산 대장",
    "future-diary": "미래 일기",
    "kr-stocks": "한국 종목",
    "kr-market-report": "한국 증시 리포트",
    "stock-radar": "미국 종목",
    "nvda-report": "엔비디아 리포트",
    "daily-report": "데일리 리포트",
    "people-radar": "주요 인물 발언",
    "theme-monitor": "테마",
    "media-daily": "미디어 데일리",
    "competitiveness": "국가 경쟁력",
    "market-map": "시장 지도",   # 네모 칸 지도 + 손가락 확대 · 축소 + 전체 화면
    "broker-reports": "증권사 리포트로 쓴 글",   # 증권사 리포트를 재료로 쓴 글 화면 — 시범 2판 (12-10)
    "market-outlook": "시장 전망 지도(가칭)",   # 투자회사 시장 전망 — 미국 S&P 500 연말 목표 · 작년 전망과 지금
    "today-changes": "오늘 달라진 것",   # 홈 맨 위 카드 · 증시 리포트 첫 구획
    "stock-today": "종목 오늘의 특별한 변화",   # 종목 페이지 탭 위 단추 → 캐릭터 채팅(그날 달라진 것 · 금요일 주 결산)
    "home-split": "홈 나누기",   # 미국 화면 · 한국 화면
    "issue_store": "증시 전망",   # 사건 가설 질문 페이지 · 목록 · 홈 카드 목업 (2026-11-06)
    "site-search": "검색 · 질문하기",   # 헤더 검색 아이콘 · 즉답 카드 · 질문하기
    "mock-invest": "모의투자",   # 가상의 10억원 · 종가 체결 · 세금
    "comments": "댓글 다듬기",   # 신고 · 가려진 댓글 · 하루 30개 · 자리 댓글 · 별명
    "post-footer": "글 아래 버튼 줄",   # 💬 댓글 · 홈으로 · TOP 한 줄, 함께 보는 페이지는 그 아래
    "stock-etf": "ETF",   # ETF 고정 페이지 37개
    "ops-dashboard": "운영 대시보드",   # 관리자 전용 운영 페이지 목업
    "home-thumb": "홈 증시 카드 그래프",   # 홈 미국 · 한국 증시 카드 그래프 시안
    "course": "주식 공부",   # 0편 · 1편 글 목업
    "stock-lists": "종목 목록",   # 하단 메뉴 `종목` 탭 목록
    "fantasy-world": "주식마을 3D",   # 업종 = 마을 · 종목 = 건물 · 시장 = 계절, A안 코드 조립 3D
    "stock-character": "개성 있는 아이 찾기 게임",   # 평범의 범위(가운데 70 ~ 90%) 조절 화면
    "news-posts": "Newfact 주요 기사",   # 뉴스 수집기 글 → 블로그 새 글 · 한국 기사 제목 묶음
    "stock-title": "종목 제목 줄",   # 제목 꼬리 13/19 · 공유 버튼 = 회색 기준 상자 오른쪽
    "stock-links": "종목 이름 링크",   # 문장 속 종목 이름 → 상세 페이지 링크 모양 시안
    "market-state": "시장 상태판",   # 고점에서 얼마나 내려왔나 — 흔한 범위 · 큰 하락 (거시 검증 뒤)
    "my-forecast": "내가 생각한 전망 시나리오",
    "stock-monthly": "이 종목을 말한다",   # 종목 심층 리포트(월 단위) 글 화면 — 1편 엔비디아 2026년 11월 (12-04)
    "war-map": "가상 전장 지도",   # 뉴팩트 실험실 — 전장 이야기 네 칸 만화(층 겹치기)   # 독자 · 캐릭터가 미리 적는 전망 · 코드 판정 (11-30)
}
RECENT_N = 12
STOCK_DIRS = ("kr-stocks", "stock-radar", "stock-etf")   # 폴더 이름 대신 종목 이름을 보이는 폴더
PREFS = os.path.join(BASE, ".mock_prefs.json")   # {"star": ["폴더/파일"]} — output 밖이라 서버가 내주지 않는다
# 목업 기록(즐겨찾기 · 휴지통 · 보관 · 고친 기록)은 비공개 저장소 alphascope-docs/mock-prefs/<PC이름>.json 에 PC 마다 따로 (12-02).
# 각 PC 는 자기 파일만 쓰고, 목록은 모든 PC 파일을 합쳐 보인다 → 집 · 회사가 같은 목록, git 충돌 없음.
# 옆 폴더에 alphascope-docs 가 없는 PC 는 옛 방식(.mock_prefs.json 한 파일) 그대로.
DOCS = os.path.join(os.path.dirname(os.path.dirname(BASE)), "alphascope-docs")
SYNC = os.path.isdir(os.path.join(DOCS, ".git"))
SYNC_DIR = os.path.join(DOCS, "mock-prefs")
PC = re.sub(r"[^0-9A-Za-z._-]", "_", os.environ.get("MOCK_PC") or socket.gethostname().split(".")[0]) or "pc"
MINE = os.path.join(SYNC_DIR, PC + ".json")
_lock = threading.Lock()


# 쓰지 않는 목업 첫 목록 (2026-11-12 Claude 판단 — 지금 블로그 기준). 한 번 prefs 에 적힌 뒤로는 prefs 가 기준(되돌리기 가능)
ARCHIVE_SEED = [
    "issue_store/mock_forecast-list-auto.html", "issue_store/mock_forecast-list-auto-2026-11-10.html",   # 11-11 자동 등록 일회 시험
    "issue_store/mock_forecast-2026-003.html", "issue_store/mock_forecast-2026-004.html",
    "issue_store/mock_kr_forecast-2026-001.html", "issue_store/mock_kr_forecast-2026-002.html",           # 11-12 한국 등록 일회 시험
    "people-radar/radar.html", "people-radar/radar_body.html",                                           # 게시용 본문 사본 (목업 = radar_mock)
    "home-preview/home_preview.html",                                                                    # 옛 홈 디자인 미리보기 (지금 = 홈 나누기)
    "post-footer/mock_post_footer.html", "stock-title/mock_stock_title_us.html", "stock-title/mock_stock_title_kr.html",   # 블로그에 반영 끝난 디자인 시안
    "competitiveness/mock_themes.html",                                                                  # 발행 안 한 기획 시안
]


# 목업 = 기능 단위 세 칸.
# 발행 예정 = 아직 블로그에 없는 기능(남은 일 한 줄) · 발행된 화면 = 블로그에 있는 기능의 목업(접어 둠) · 어느 표에도 없는 파일 = 자동으로 `쓰지 않는 목업`.
# 기능이 발행되면 Claude 가 PLAN → LIVE 로 옮긴다(사용자 몫 아님). 새 목업 묶음을 만들면 같은 커밋에서 PLAN 에 한 줄.
# 발행 예정 줄 = 전부 `미확정`(사용자가 아직 확정하지 않은 시안 · 기획) — 묶음 제목에 라벨이 붙고, 며칠이 지나도 첫 화면에 남는다 (
# "미확정은 라벨로 계속 — 그래야 내가 다시 확정을 짓지"). 넷째 칸 = 라벨 글자(기본 `미확정`, 미뤄 둔 것은 `보류`).
# 발행 여부는 블로그 실제 페이지(www.newfact.app 글자 · 피드)와 origin/main 코드로 확인해 옮긴다 — 발행된 기능은 LIVE 로, 대표가 아닌 지난 시안은 표에서 빼 휴지통으로.
# 11-26 대조: 업계상황 탭 · Newfact 뉴스(글 · 홈 카드 · 사실) · 종목 새 카드 넷 · 회사 소개 안내 줄 · 늦은 날 상자 · 푸터 링크 = 블로그에 있음 → 발행 예정에서 뺌.
PLAN = [   # (기능 이름, 남은 일 — 한 줄, 파일 패턴 "폴더/파일")
    ("금융주 `회사는 돈을 더 벌고 있나?` 카드 — 매출 대신 분기 순이익 막대 (KB금융 · 신한지주 · 하나금융지주 · 삼성생명 · 삼성화재 · 카카오뱅크, 실적 탭 첫 카드)", "확정(12-29) · 발행 코드 main → 다음 15:50 실행 뒤 블로그 확인", ["kr-stocks/mock_fin_profit_105560.html"], "확정"),
    ("MY 일정 알림 D-3 · 알림 화면 (전체 메뉴에 알림 · 설정 아이콘 · 보유 종목 위 시장 일정 · 종목 줄 실적 발표)", "발행 끝(12-28) · 남은 것 = 테마 붙여넣기(전체 메뉴의 알림 · 설정 아이콘) · 매수예정 · 매도예정 공개 여부", ["my-stocks/mock_my-alert.html"]),
    ("공유 썸네일 — 공용 그림 16장 · 글마다 다른 카드 30장(칼럼 · 이슈 · 증시 전망) · 개별 화면 84장(투자자 · 투자법 · 강좌)", "확정(12-28) · 그림과 글 발행 끝 → 테마 붙여넣기(사용자) 뒤 개별 투자자 · 투자법 공유 확인", ["share-cards/mock_share_cards.html"]),
    ("관심 투자자 (가상 투자자 제목 줄의 별 · MY 관심투자자 탭 · MY 알림 칸의 거래 글 줄)", "발행 끝(12-28) · 남은 것 = 테마 붙여넣기(전체 메뉴의 알림 · 설정 아이콘) · 매수예정 · 매도예정 공개 여부", ["my-stocks/mock_my-fav.html", "my-stocks/mock_invest-fav.html", "comments/mock_investors-fav.html"]),
    ("왜 이런 움직임일까? 기록에서만 만든 여섯 장 — 미국 증시 · 반도체 업종 · 엔비디아 · 한국 증시 · 한국 반도체 업종 · 삼성전자 (단계 줄 · 다음 일정 · 같은 일 한 줄)", "목업 확인(사용자) → 날마다 AI 잇기를 운영할지 결정", ["cause-records/mock_cause_us_r.html", "cause-records/mock_cause_smh_r.html", "cause-records/mock_cause_nvda_r.html", "cause-records/mock_cause_kr_r.html", "cause-records/mock_cause_krsemi_r.html", "cause-records/mock_cause_samsung_r.html", "cause-records/mock_cause_kr_fit.html", "cause-records/mock_cause_us_fit.html", "cause-records/mock_cause_samsung_fit.html", "cause-records/mock_cause_nvda_fit.html"]),
    ("Newfact 가상 투자자 소개 — 글 맨 아래 버튼 둘 (투자자 자산 보기 · 모의투자 순위 보기)", "발행 끝 (12-28 실제 화면 확인)", ["comments/mock_investors-live.html"]),
    ("홈 `모의투자 순위` 카드 — 한국 홈 · 미국 홈 (주요 인물 발언 아래 · 상위 3명 · 제목 오른쪽 전체 순위 ›)", "발행 끝 (12-28 두 홈 확인)", ["my-stocks/mock_home_rank_kr.html", "my-stocks/mock_home_rank_us.html"]),
    ("리포트 칼럼 새 방식 시험 — 삼성전자 · SK하이닉스 편 ↔ 12-18 반도체 편 (같은 때 재료로 다시 씀)", "글 확인 대기 → 이 방식으로 바꿀지 결정 (기획 = 비공개 시장-전망-리포트-기획.md 16-0)", ["future-diary/mock_column_trial_new.html", "future-diary/mock_column_trial_now.html"]),
    ("왜 이런 움직임일까? 최종 목업 — 미국 종목이 실적으로 움직인 날만 (자빌 12월 16일 상승 · 레너 12월 17일 하락)", "목업 확인(사용자) → 저장소 변수 CAUSE_CARD=true 로 켬", ["cause-records/mock_cause_day_JBL.html", "cause-records/mock_cause_day_LEN.html"]),
    ("왜 이런 움직임일까? 질문 카드 (답 = 원인이 명확하면 그 원인 · 아니면 상승 n 하락 n → 펼치면 요인 → 지난 6거래일 → 날짜를 누르면 팝업) · 미국 증시 리포트 · 엔비디아 · 반도체 업종(SMH) · 요인을 장부에서만 읽은 시안(엔비디아 · 크라우드스트라이크 7일)", "목업 확인(사용자) — 답 · 카드 안 모양 · 발언 줄(엔비디아 7일) · 계약 공시 줄(크라우드스트라이크 7일) → 요인을 자동으로 고르는 일", ["cause-records/mock_cause_us.html", "cause-records/mock_cause_nvda.html", "cause-records/mock_cause_smh.html", "cause-records/mock_cause_nvda7.html", "cause-records/mock_cause_crwd7.html"]),
    ("주식 공부 3과정 `알려진 투자 상식, 데이터로 확인하기` 1 · 3 · 4 · 6편 — 1편 쌍바닥형 · 머리어깨형 (566종목: 날짜를 안 고른 날과 같음) · 3편 물타기 · 오를 때 더 사기 (석 달 뒤 흔히 하는 말과 반대쪽) · 4편 눌림목 (2020년 이후 48번 · 한 달 뒤 더 낮음) · 6편 200일선 (같음)", "4편 새 글 꼴 확인 대기 → 1 · 3 · 6편 같은 꼴로 → 과정 색 · 아이콘 · 목록 줄 · 주소 이름 정하기 → 발행 · 2편 미룸 · 5편 글을 쓸지 답 대기 (기획 = 비공개 책-주장-검증-계획.md · 주식-공부-커리큘럼.md 2-2절)", ["course/mock_책-*"]),
    ("주식 공부 2과정 `숫자 읽는 법` 1편 — 덜 오른 종목이 따라잡는다? 살아남은 종목만 보면 그렇게 보인다 (같은 규칙 · 명단 둘: 오늘 남은 종목만 +1.09%p ↔ 빠진 종목까지 −0.09%p)", "글 확인 대기 → 편 번호 · 과정 색 · 아이콘 정하기 → 발행 (기획 = 비공개 주식-공부-커리큘럼.md 2-3절)", ["course/mock_숫자-*"]),
    ("주식 공부 4과정 `큰 흐름 읽기` 1 · 2편 — 1편 고점에서 10% 빠지면 더 빠진다? (10% 빠진 첫날 · 조용해진 하락 · 바닥에서 10% 반등) · 2편 경기가 나빠진 걸 알았을 땐 이미 늦었다 (그날의 실업수당 · 회사채 가산금리)", "글 확인 대기 → 1편 반대로 간 해 채우기(집 PC) · 들어가며 · 과정 색 · 아이콘 정하기 → 발행 (기획 = 비공개 주식-공부-커리큘럼.md 2-3절)", ["course/mock_흐름-*"]),
    ("종목 히스토리 시험 — LG에너지솔루션 · 한화오션 (06-07 ~ 12-20 공시 · 뉴스를 같은 일끼리 묶은 사건 · ▲ 상승 / ▼ 하락 · 코스피 대비 그래프)", "시험 화면 확인 대기 — 뉴스 기사 히스토리 영역 · 히스토리에서 출발한 글의 바탕 (기획 = 비공개 뉴스-새-묶음-기획.md 2-3-2)", ["news-posts/mock_stock_history_test.html"]),
    ("Newfact 기사 본문 작은 제목 — 수집기 새 글(질문 꼴 작은 제목 `## `)을 블로그 렌더러로 그림 (대우건설 LNG 수주 · 대한항공 · SK네트웍스, 12-19 수집기 80절)", "블로그 그리기 main 끝(1297ffbe6) — 꼴 확인 대기 · 수집기 배포 뒤 실제 글 확인", ["news-posts/mock_news_post_subhead_*"]),
    ("Newfact 기사 Timeline 견해 줄 — 사건과 짝이 확인된 증권사 리포트 요지 · 방송 의견 (카카오 인적분할 연기 · 네이버 물류센터)", "목업 확인 대기 — 발행 코드 함께 만듦, 지난 7일 글에 새 짝이 생기면 16:10 고쳐 쓰기에서 더함 (기획 = 비공개 뉴스-새-묶음-기획.md 0절)", ["news-posts/mock_news_opinion_kakao.html", "news-posts/mock_news_opinion_naver.html"]),
    ("기사 고르기 기준 비교 — 한국 · 미국 (12-13 아침 회차 · 지금 기준 = 보도 2곳 이상 ↔ 새 기준 = 종목 사건(우리 종목 + 관련 공시 · 보도 · 방송) · 시장 사건 두 갈래)", "보류(12-13) — 한국 기사 재구성 뒤 그 틀로 다시 봄 (기획 = 비공개 뉴스-새-묶음-기획.md 0절)", ["news-posts/mock_pick_compare.html"]),
    ("미국 Newfact 기사 시험 — 엔비디아 임원 주식 보상 (한국 기사와 같은 틀 · 뼈대 = SEC 8-K · Form 4 · NT 10-Q, 비교 = TSMC · 브로드컴 · S&P 500)", "보류(12-13) — 목업 확인 끝, 한국 기사 재구성 뒤 같은 틀로 다시 적용 → 발행 코드 연결 (기획 = 비공개 뉴스-새-묶음-기획.md 0절)", ["news-posts/mock_news_us_nvda.html"]),
    ("시황 배너 — 미리 만든 그림 묶음 56장 (운영 묶음 static/pool, 분위기별 · 운영과 같은 글자 처리)", "56장 banner.py 연결 끝(12-16) → 운영 첫 실행 확인 (기획 = 비공개 주간-시황-기획.md 12-10 줄)", ["market-commentary/mock_banner_pool.html"]),
    ("한국 홈 `오늘의 Newfact` · 한국 증시 리포트 뉴스 탭 — 날짜별 페이지 줄 꼴(분야 · ▲ 상승 / ▼ 하락 · 시각) · 홈 5줄 시각 순 + 전체 보기", "확정 · main — 테마 붙여넣기(홈) 대기 · 리포트 뉴스 탭은 다음 15:50 실행부터 (기획 = 비공개 한국-사실-페이지-기획.md 0절)", ["home-split/mock_home_kr.html", "kr-market-report/kr_report_mock.html"]),
    ("미국 사실 날짜별 페이지 (오늘의 Newfact 미국판 — 중요 이슈 · 분야 탭 · 방향 막대 · CNBC 기사 요약 · 방송 · 누르면 팝업)", "목업 확인 대기 (한국판과 같은 꼴, 재료 = 미국 홈 공용 기사 · 방송)", ["news-posts/mock_us_facts_day.html"]),
    ("한국 사실 날짜별 페이지 (검색에 나가는 독립 페이지 — 주요 내용 카드 · 사건 목록 · 누르면 사실 팝업)", "발행 중 (오늘의 Newfact — 날마다 /YYYY/MM/kr-market-news-YYYY-MM-DD.html) → 사건 누적 페이지(수집기 thread 뒤) (기획 = 비공개 한국-사실-페이지-기획.md 0절)", ["news-posts/mock_kr_facts_day.html"]),
    ("업종별 그래프 비교 (종목 페이지 업종 탭 하위 탭 `히트맵 보기` · `업종별 그래프 비교`, 미국 · 1년 · 일 단위 / 주 단위, 선 셋 = 실제 시세에서 뽑음)", "목업 확인 → 데일리 리포트 prices.json 재사용 코드 · 목록 파일 옆 sector_compare.json → 기록 대장 한 줄 (기획 = 비공개 업종-그래프-비교-기획.md 0절)", ["stock-lists/mock_sector_compare.html"]),
    ("이 종목을 말한다 — 엔비디아 2026년 11월 (종목 심층 리포트 1편, 글 화면)", "초안 확인(길이 · 지난 비슷한 자리 표 · 제목 · 그래프 · 한 곳 보도 목록) → 틀 확정 → 숫자를 build.py 로 → 발행 + 기록 대장 한 줄 (기획 = 비공개 종목-심층-리포트-기획.md 0절)", ["stock-monthly/mock_monthly_*"]),
    ("가상 전장 지도 — 전장 이야기 위 한 장 시험 (캐릭터 참고 그림 + FLUX.2) · 네 칸 만화(거둔 시안) · 시황 글 떠 있는 일지 원(mock_float_story — 원을 누르면 만화로 보는 증시시황이 펼쳐짐)", "떠 있는 원 확인(하락이 걷기 A안 · 자리 · 숨김 · 네이비 다크 펼침 · 그림 2장 · 접기) → B안 · 상승이 · 분석이 루프 → 장면 시험 결과 확인 → 전선 지도 · 주인공 일지 (기획 = 비공개 뉴팩트-실험실/가상-전장-지도로-보기.md)", ["war-map/mock_*"]),
    ("내 전망 · 투자자 전망 새 구성 (한 번도 안 쓴 사람의 첫 화면 → 전망 글쓰기 → 내 전망 = 탭 둘 `내 시나리오 기록` · `내 전망 분석`, 투자자 전망 = 모두의 목록)", "목업 확인 대기 → 확정하면 발행 (기획 내가-생각한-전망-시나리오-기획.md 12절)", ["my-forecast/mock_myfc-live-empty.html", "my-forecast/mock_myfc-live-write.html", "my-forecast/mock_myfc-live-one.html", "my-forecast/mock_myfc-live-many.html", "my-forecast/mock_myfc-live.html"]),
    ("내가 생각한 전망 시나리오 — 1차 (모아 보기 · 전망을 연 화면 · 가상 투자자의 전망 · 전망 글쓰기 · 근거 풀이 · 내 기록 · 라벨 설명)", "실제 스크립트 화면(mock_myfc-live) 확인 → 이유 재료 · 생각 버튼 → 공개 승인 (기획 내가-생각한-전망-시나리오-기획.md 0절)", ["my-forecast/mock_myfc_list.html", "my-forecast/mock_myfc_open.html", "my-forecast/mock_myfc_open-char.html", "my-forecast/mock_myfc_open-char-index.html", "my-forecast/mock_myfc_write-d.html", "my-forecast/mock_myfc_why-types.html", "my-forecast/mock_myfc_mine.html", "my-forecast/mock_myfc_grade.html", "my-forecast/mock_myfc_grade-empty.html"]),
    ("내가 생각한 전망 시나리오 — 2차 (성적표 · 기사에서 근거 고르기)", "1차 공개 뒤 이어서 (기획 9-3절 · 9-5절)", ["my-forecast/mock_myfc_report.html", "my-forecast/mock_myfc_news-check.html"]),
    ("개성 있는 아이 찾기 게임 — 평범의 범위 · 설정으로 나온 답 · 그림 확인", "기준 설정(80% · 20일 간격)에서 나온 그룹 후보를 여덟 명씩 그림으로 확인 · 길잡이 = 비공개 doc/기획/종목-그래프-패턴-분류-목적.md", ["stock-character/mock_*.html"]),
    ("주식마을 3D (날씨 도시 · 마을 · 행성 시안)", "날씨 도시 판 모델링 · 연출 다듬기(물에 잠김 · 남은 날씨 7가지) → 방향 확정 뒤 휴대폰 발열 줄이기 5가지 · 날씨 기준 정하기 · Blogger 모듈 스크립트 시험 (흰 도시 · 3D 시험 1판은 11-24 사용자 삭제)", ["fantasy-world/mock_city_weather.html", "fantasy-world/mock_village_flat.html", "fantasy-world/mock_village_polish.html", "fantasy-world/mock_village_3d_v2.html"]),
    ("시장 지도 (업종 · 종목 네모 칸 지도, 손가락 확대 · 축소 · 전체 화면, 미국 · 한국 따로)", "목업 확인(사용자 판단) → 어디에 둘지 · 색 기준 정하기 → 한국 시가총액을 목록 파일에 채우기", ["market-map/mock_market_map_*"]),
    ("증권사 리포트로 쓴 글 — 시범 2판 (증시 23% 하락 · 원화 3.4% 강세, 실적으로 이어지는 두 길)", "글 꼴 확인(우리 데이터 앞 · 증권사는 묶어서 한 줄 + 출처 줄) → 분석 모듈 매일 받기에 붙이기 → 쌓인 표로 다음 시범 (기획 = 비공개 시장-전망-리포트-기획.md 0절)", ["broker-reports/mock_broker_post.html"]),
    ("홈 칼럼 카드 소품 아이콘 — 81개 전부 받음 · 카드 여섯 장 + 81개 모음 (64 크기 · 위 20 · 글 간격 18, 제목은 시험용)", "전체 확인 → 그림 서버 올리기 · 테마 아이콘 위치 · 간격 반영 (프롬프트 = 비공개 칼럼-아이콘-프롬프트.md)", ["future-diary/mock_column_icon_trial.html"]),
    ("리포트 칼럼 파이썬 틀 초안 셋 (AI 없이 제목 · 첫 문단 · 결론 · 소제목 · 본문 · 만약 칸을 사실 묶음에서 조립 — 12-15 반도체 · 로봇 / 12-12 로봇 · 바이오 / 12-15 통신)", "글 꼴 확인 → 이 틀로 자동 발행을 바꿀지 · 까닭 문장만 AI 가 풀어 쓸지 결정 (기획 = 비공개 시장-전망-리포트-기획.md 15-10)", ["future-diary/mock_column_py_*.html"]),
    ("리포트 칼럼 결론 말하기 컷 셋 (하락이 · 상승이 · 분석이 — 12-12 바이오 편 결론으로 그림, 말풍선 색 = 파랑 · 연한 주황 · 회색)", "분석이 말풍선 색(회색) 확인 → 12-15(화) 자동 회차부터 셋 차례 (기획 = 비공개 시장-전망-리포트-기획.md 15-9)", ["future-diary/mock_column_talk_chars.html"]),
    ("시장 전망 지도(가칭) — 미국 (투자회사 S&P 500 연말 목표 · 작년 전망과 지금)", "목업 확인 → 며칠 그림자 실행(구글 뉴스 제목만 · AI 0) → 기록 records/outlooks · 고정 페이지. 한국 = 수집기 요청 25절 답 대기", ["market-outlook/mock_outlook_us*"]),
    ("오늘 달라진 것 (홈 맨 위 카드 · 증시 리포트 첫 구획, 미국 · 한국 따로)", "목업 배치 확인(사용자 판단) → 며칠 계산만 돌려 줄 다듬기 → 테마 · 리포트에 붙이기", ["today-changes/mock_today_*"]),
    ("종목 페이지 `오늘의 변화` (탭 위 단추 → 캐릭터가 그날 달라진 것만 채팅으로, 금요일은 이번 주 결산 덧붙임 — 가격 변화는 말하지 않음 · 이름 `오늘의 특별한 변화` · mock_today_cases = 평소 날 · 특별한 날 · 금요일 · 달 · 분기 상황의 글만 모아 보기)", "목업 확인 → 기존 탭 내용과 겹치는 줄 판단(사용자) → 달 · 분기 정보가 새로 나온 날 문장 → 문장 함수 · 기록 그림자 실행 → 테마 · 발행 (기획 = 비공개 종목-상세-개선-이어가기)", ["stock-today/mock_today_*"]),
    ("종목 이슈 (종목 페이지 가격 카드 아래 Hot Issue)", "목업 확인 → 뉴스 양으로 자동 열고 닫는 코드 (블로그에 아직 없음)", ["issue_store/mock_stock_issue*"]),
    ("회원 `내 종목` · MY 페이지 (하단 메뉴 인물 발언 → MY, 보유 종목 · 관심 종목 · 홈 첫 화면 · 옮기기 · 계정)", "MY 14화면(적어 둔 뒤 · 종목 편집 · 처음 온 사람 · 설정 · 설정 로그인 안 함 · 모의투자 · 빈 지갑 첫 화면 · 모의투자 시작 전 · 순위 열린 뒤 · 성적표 · 다른 회원 성적표 · 뉴스 · 내 전망 · 내 전망 로그인 안 함) + 옮기기 2화면. MY 탭 = 보유 종목 · 관심 종목 · 내가 쓴 글, 모의투자 · 내 전망 · 뉴스 = 따로 페이지(뒤로 가기 = MY) · MY 쪽 하단 메뉴 `홈 · MY · 모의투자 · 내 전망 · 뉴스` + 토글 (기획 = 비공개 MY-페이지-기획.md 0절)", ["my-stocks/*"]),
    ("댓글 다듬기 (신고 · 가려진 댓글 · 하루 30개 · 날짜를 넘어 이어지는 시황 댓글 · 별명 · 캐릭터 10명 왕관 · 캐릭터 소개 페이지)", "목업 확인(캐릭터 이름 · 왕관 모양 · 소개 페이지) → 토론 저장소 Cloudflare 적용 → 테마 JS · 캐릭터 글 넣기 (기획 댓글-토론방-기획.md · 댓글-캐릭터-기획.md)", ["comments/mock_comments_*"]),
    ("모의투자 (가상의 10억원 · 종가 체결 · 세금까지 실전처럼 · 순위는 100명부터)", "목업 확인 → 댓글 저장 확인 · 별명 → Cloudflare D1 · R2 · Worker → 정산 코드 (2026-11-21 기획 모의투자-기획.md, 결정 전부 확정)", ["mock-invest/mock_invest-*"]),
]
PLAN_NOMOCK = [   # 목업 파일이 이 PC 에 없는 발행 예정 기능 — 줄만 보인다
]
# 블로그에 있는 기능 — 대표 목업만.
# 종목 100여 개 · 지난 시안 · 게시용 본문은 표에 안 적어 자동으로 `쓰지 않는 목업` (주소로는 그대로 열림).
LIVE = [
    ("빈 화면 공통 규칙 (모의투자 자산 그래프 · 거래 · 수익 · 성적표, MY 투자분석, 종목 모아보기 관심 — 버튼 없이 제목 · 설명 · 캐릭터) — 12-29 확정 · 발행", ["my-stocks/mock_empty-screens.html", "my-stocks/mock_invest-live-empty.html", "my-stocks/mock_invest-live-wait.html"]),   # 규칙 = 비공개 디자인-가이드라인.md 2절 12번
    ("토론 모아보기 (하단 메뉴 `토론` — 여러 곳의 댓글을 한 목록 최신순 · 어디에 달린 댓글 꼬리표 · 자리 거르기 · 연필 → 어디에 쓸까요) — 12-24 확정", ["comments/mock_board*"]),   # 기획 = 비공개 댓글-토론방-기획.md 맨 아래 절
    ("PC 화면 배치 (홈 미국 · 한국 · 증시 리포트 · 시황 · 종목 · 글 · 고정 페이지 · 목록 20장 — 메뉴 + 본문 840 · 홈 2열 격자, 폰 · 태블릿(900 이하)은 그대로) — 12-24 확정", ["home-split/mock_pc_*"]),   # 원본 = home-split/pc-layout.css · pc-layout.js, 다시 = home-split/mock_pc_sidebar.py · 남은 것 = 테마 붙여넣기 뒤 블로그 PC 확인
    ("목록 페이지 통일 B안 — 줄마다 상자 (미국 · 한국 증시 리포트 · 증시 시황 · 증시 전망 · Newfact 뉴스 · Newfact 칼럼 · 주요 인물 발언) — 12-12 확정", ["list-pages/unify_*_b.html"]),   # 만들기 = list-pages/mock_list_unify.py(출력 gitignore) · 라벨 목록 = 테마 붙여넣기 뒤 블로그 반영
    ("Newfact 기사 자동 발행 (한화오션 처음 판 · 이어 쓴 판 · 코오롱티슈진, 발행 코드가 그린 판) — 12-12 확정 · 자동 발행 중", ["news-posts/mock_news_form_hanwha_first.html", "news-posts/mock_news_form_hanwha.html", "news-posts/mock_news_form_kolon.html"]),   # 기획 = 비공개 뉴스-새-묶음-기획.md 0절
    ("주간 시황 (주말 편 — 한국 돌아보기 · 한국 미리 보기 · 미국 돌아보기 · 미국 미리 보기) — 확정", ["market-commentary/mock_weekly_*"]),   # 남은 일 = 수집기 시험 글 확인 → 예약 · 기록 대장 (기획 = 비공개 주간-시황-기획.md 0절)
    ("증권사 리포트로 쓴 칼럼 — 시범 2판 (KOSPI가 42% 하락하는 동안, 화장품과 라면은 왜 상승했을까?) — 12-10 칼럼 꼴 확정", ["future-diary/mock_future_broker_pilot.html"]),   # 남은 일 = 주제 고르는 법 · 반자동 초안 (기획 = 비공개 시장-전망-리포트-기획.md 0절)
    ("한국 홈 `Newfact 주요 기사` 카드 (페이지가 있는 Newfact 기사만 · 왼쪽 제목 · 오른쪽 정사각형 사진 68 · 라벨 Newfact 네이비 · 한국 증시 카드 아래) — 12-12 발행", ["news-posts/mock_home_nf_articles.html"]),   # 발행 = 테마 nfPostCard · news-posts.json img 칸. rebuild_mocks JOBS 에 넣지 않음 — 바탕(실제 한국 홈)에 이제 카드가 있어 다시 만들면 두 장. 지금 화면 = `홈 (미국 · 한국)` 대표
    ("종목 차트 전체 화면 `MACD 배경` · 지표 설정 저장 (NAVER — MACD선이 0 위 = 옅은 살구색 · 아래 = 옅은 파랑, 고른 지표는 다음 방문에도 그대로) — 12-09 확정", ["chart-settings/mock_chart_settings.html"]),
    ("운영 현황 AI 탭 `Gemini 혼잡` (오늘 503 비율 vs 지난 13일 · 시간대별 비율 · 혼잡한 날 · 혼잡으로 늦거나 빠진 시황 · 수집기 집계) — 12-09 확정", ["ops-dashboard/mock_ai_busy.html"]),
    ("홈 카드 날짜 — 한 화면 한 날짜 (아침 · 오후 · 휴장, 상황 8개 지금 ↔ 바뀐 뒤) — 12-09 확정", ["home-split/mock_card_dates.html"]),
    ("Newfact 칼럼 (글 화면 = 5편 합병 무산 · 홈 Newfact 칼럼 카드 · 목록 페이지 /p/columns.html) — 12-09 5편 발행 · 3 · 4편 제목 아래 알림 줄", ["future-diary/mock_future_tesla_spacex_off.html", "future-diary/mock_future_home_*", "future-diary/mock_column_list.html"]),   # 기획 = 비공개 미래-일기-기획.md 0절 · 새 편 시안은 같은 폴더 mock_future_* 로 생김
    ("글 목록 화면 (지난 기록 페이지 — 미국 · 한국 증시 리포트 · 증시 시황 · Newfact 뉴스 · 인물 발언) — 11-29 확정", ["list-pages/mock_list_*"]),
    ("Newfact 가상 투자자 자기소개 (30명 — 목록 → 한 사람: 장면 그림 · 본인이 쓰는 소개 글) — 12-27 발행", ["comments/mock_investors-live.html"]),   # /p/investors.html = comments/publish_investors_page.py
    ("시장의 투자법들 (투자법 30가지 — 목록 → 투자법 한 편: 맨 위 그림 · 이어 읽는 글 · 모의투자 규칙) — 12-27 발행", ["comments/mock_methods-live.html"]),   # /p/methods.html = comments/publish_methods_page.py
    ("Newfact 캐릭터 소개 (캐릭터 10명 · 히어로 그림) — 11-27 확정", ["comments/mock_comments_characters.html"]),   # 기획 댓글-캐릭터-기획.md 4번 확정 · 블로그 적용 = 토론 저장소 Cloudflare 적용 뒤
    ("댓글 보기 화면 (Newfact 기사 · 리포트 · Hot Issue · 증시 전망 · 시황 · 종목 카드 · 글쓰기 · 글 화면 · 알림창 · 프로필 등) — 11-28 · 11-29 확정",
     ["comments/mock_comments_page-article.html", "comments/mock_comments_page-report.html", "comments/mock_comments_page-report-us.html", "comments/mock_comments_page-issue.html", "comments/mock_comments_page-forecast.html", "comments/mock_comments_page.html", "comments/mock_comments_cards.html", "comments/mock_comments_card-one.html", "comments/mock_comments_cards-empty.html", "comments/mock_comments_page-stock.html", "comments/mock_comments_page-days-many.html", "comments/mock_comments_member.html", "comments/mock_comments_guest.html", "comments/mock_comments_write.html", "comments/mock_comments_write-notitle.html", "comments/mock_comments_thread.html", "comments/mock_comments_write-filled.html", "comments/mock_comments_thread-guest.html", "comments/mock_comments_toasts.html", "comments/mock_comments_write-edit.html", "comments/mock_comments_first.html", "comments/mock_comments_profile.html", "comments/mock_comments_profile-nointro.html", "comments/mock_comments_pset-locked.html", "comments/mock_comments_profile-replies.html", "comments/mock_comments_profile-empty.html", "comments/mock_comments_loading.html", "comments/mock_comments_page-empty.html"]),   # 블로그 적용 = 토론 저장소 Cloudflare 적용 뒤 테마 JS (기획 댓글-토론방-기획.md 0-0절)
    ("댓글 실제 화면 시험 (board.js — 글 끝 카드 · 댓글 보기 · 글 화면 · 쓰기 · 프로필, 실제 자료 · 가짜 API) — 12-01 확정", ["comments-board/board_test.html"]),   # board.js 고칠 때 확인용 · 남은 것 = 테마에 불러오는 줄
    ("토론 운영 원칙 (/p/board-rules.html)", ["comments/mock_comments_rules.html"]),   # 11-29 확정 · 발행(site-pages/render_site_pages.py board-rules)
    ("뉴스 글 자료 사진 (제목 아래 사진 · 규칙대로 자동 고르기) — 11-29 확정", ["news-posts/mock_news_photo_all.html", "news-posts/mock_news_photo_post*"]),   # 발행기 publish_news.py 에 붙임 d92483bc
    ("시장 상태판 (미국 · 한국 증시 리포트 오늘 탭 끝 `큰 흐름` — 고점에서 얼마나 내려왔나)", ["market-state/mock_state_detail.html"]),   # 11-29 확정 — A 만(선별표 = 비공개 거시-흐름-지도 0-7) · 발행 설계 승인
    ("홈 (미국 · 한국)", ["home-split/mock_menu_home_kr.html", "home-split/mock_menu_home_us.html", "home-split/mock_menu_item_kr.html"]),   # 11-27 새 헤더 · 전체 메뉴 · 푸터 확정 — 홈 둘 + 상세 페이지 푸터(삼성전자). 옛 mock_home_* 은 이 화면들의 재료(여정 테스트도 씀)
    ("전체 메뉴 (네 묶음 접기)", ["home-split/mock_menu_tidy.html"]),
    ("증시 시황 글", ["market-commentary/mock_story.html", "market-commentary/mock_story_us.html"]),
    ("문장 속 종목 이름 링크", ["stock-links/mock_stock_links.html"]),   # 모든 종목 이름 → 상세 페이지 (검은 굵게 · 연한 회색 점선), 1 ~ 4단계 · 테마 반영
    ("종목 모아보기", ["stock-lists/mock_stock-lists-live-kr.html", "stock-lists/mock_stock-lists-live-us.html"]),
    ("미국 종목 페이지", ["stock-radar/mock_NVDA.html", "stock-radar/mock_AAPL.html"]),
    ("차트 읽기 버튼 (종목 페이지 맨 위 차트 아래 · 캐릭터가 대화체로 설명)", ["chart-talk/mock_chart_talk_down.html", "chart-talk/mock_chart_talk_up.html", "chart-talk/mock_chart_talk_mid.html"]),   # 하락 · 상승 · 팽팽한 날(분석이), 다시 = chart-talk/mock_chart_talk.py
    ("한국 종목 페이지", ["kr-stocks/mock_005930.html", "kr-stocks/mock_000660.html", "kr-stocks/mock_op_summary_000660.html"]),   # 셋째 = 의견 탭 맨 위 요약 문단(지난 기록일과 달라진 것부터, 2026-11-27)
    ("ETF 페이지", ["stock-etf/mock_etf_SPY.html", "stock-etf/mock_etf_069500.html"]),
    ("간단 종목 (종목을 누르면 나오는 페이지)", ["stock-quick/mock_qpage_UBER.html", "stock-quick/mock_qpage_011200.html", "stock-quick/mock_qpage_late_UBER.html"]),   # late = 늦은 날 기준일 상자(11-21 발행)
    ("업계상황 탭 (한국 · 미국 종목 — 사업 묶음 · 함께 볼 지표)", ["stock-quick/mock_industry_tab_kr.html", "stock-quick/mock_industry_tab_us.html"]),   # 11-25 main · 다시 = stock-quick/mock_industry_tab.py · mock_industry_tab_us.py · 이어가기 = 비공개 doc/기획/업종-묶음-이어가기.md
    ("Newfact 뉴스 (글 · 한국 홈 `오늘의 Newfact` · 리포트 뉴스 사실)", ["news-posts/mock_news_post.html", "news-posts/mock_news_related_stock.html", "news-posts/mock_news_post_5.html", "news-posts/mock_news_home_kr.html", "news-posts/mock_news_facts.html"]),   # 11-25 발행(피드 `Newfact 뉴스` 라벨 확인 11-26) · 표본 글 20여 개는 휴지통
    ("미국 증시 리포트", ["daily-report/daily_mock.html"]), ("한국 증시 리포트", ["kr-market-report/kr_report_mock.html", "kr-market-report/mock_money_flow.html"]),   # 11-29 시장 상태판 합친 꼴 확정(MS_MERGED 기본 켬)
    ("주요 인물 발언", ["people-radar/radar_mock.html"]), ("테마", ["theme-monitor/mock_theme-ai-capex.html"]),
    ("Hot Issue", ["issue_store/mock_issue_watch.html"]),   # 이란 (관세 · 수출 통제 = 같은 화면 다른 예시라 12-03 정리 — 다시 그리면 휴지통으로)
    ("증시 전망", ["issue_store/mock_forecast-list-eh.html", "issue_store/mock_forecast-2.html", "issue_store/mock_forecast-nvda-2026q3.html",
                "issue_store/mock_real_forecast-nvda-2026q3.html", "issue_store/mock_real_forecast-list.html", "issue_store/mock_real_forecast-2026-007.html", "issue_store/mock_real_forecast-2026-008.html", "issue_store/mock_real_forecast-2.html"]),   # mock_real_ = 상태 저장소 실제 판정 기록으로 그린 것 (2026-11-22 모든 날짜 줄 확인용)
    ("증시 전망 판정 뒤 기록 (타임라인 맨 위 `판정 뒤 n거래일` 줄 · 11-29 A안 확정)", ["issue_store/mock_after_verdict.html"]),   # 코드 적용 전 — 적용 뒤에도 대표
    ("주식 제대로 알기", ["course/mock_study_list.html", "course/mock_입문-*.html", "course/mock_착각-*.html"]),   # 목록 + 나온 편 전부 · 입문 12편 발행 11-22
    ("검색", ["site-search/mock_search.html"]),
    ("Newfact 소개 · 안내 페이지 (소개 · 개인정보처리방침 · 문의)", ["site-pages/mock_about.html", "site-pages/mock_privacy.html", "site-pages/mock_contact.html"]),   # 소개 = 강좌 느낌 문장 · 삽화 발행(12-04)
    ("이용약관 (/p/terms.html) · 개인정보처리방침 다시 쓴 초안 — 12-01 확정", ["site-pages/mock_terms.html", "site-pages/mock_privacy-v2.html"]),   # 이용약관 발행 공개 3ae62ec5 · 방침 초안은 댓글 공개 때 발행
    ("푸터 · 전체 메뉴 이용약관 링크 — 12-01 확정", ["site-pages/mock_footer_links.html"]),   # 테마 코드 공개 d8c8514f · 테마 붙여넣기 남음
    ("회원 탈퇴 (프로필 설정 맨 아래 → 탈퇴 화면) — 12-01 확정", ["comments/mock_comments_leave.html"]),   # board.js 공개 1dfe5e8a · 댓글 서버 2fd44e67
    ("개인정보처리방침 — 새 댓글 판 — 12-01 확정", ["site-pages/mock_privacy-board.html"]),   # 모두에게 여는 날 PRIVACY_BOARD = True 로 발행 · 문의 페이지는 위 안내 페이지 묶음
    ("디자인 기준표 (그래프 · 팝업 · 아이콘)", ["design-samples/*"]),
    ("운영 현황 (관리자)", ["ops-dashboard/*"]),
]
PINNED = ["asset-catalog/mock_asset_catalog.html", "design-samples/mock_graphs.html", "design-samples/mock_graphs_all.html"]   # 늘 진행 중 목록 맨 아래(휴지통 · 보관 버튼 위) — 보관 · 휴지통 · 개수에서 뺀다
STALE_H = 24   # 같은 묶음의 가장 최근 파일보다 이만큼(시간) 먼저 만든 파일 = 지난 버전 → 자동 보관


def stale_keys(items):
    """묶음(표의 한 줄)마다 가장 최근 파일보다 STALE_H 시간 넘게 오래된 파일 — rebuild_mocks 가 다시 그리지 않은 옛 시안이다."""
    top = {}
    for d, f, t in items:
        s = stage_of(d, f)
        if s:
            top[s] = max(top.get(s, 0), t)
    return {f"{d}/{f}" for d, f, t in items if (s := stage_of(d, f)) and t < top[s] - STALE_H * 3600}


_GIT = {"at": 0, "t": {}, "tracked": set()}


def git_changes():
    """{"폴더/파일": 마지막 실제 변경(초)} — git 커밋 중 `목업 다시 그리기`(rebuild_mocks) · 합치기를 뺀 것. 1분 캐시."""
    import time
    if time.time() - _GIT["at"] < 60:
        return _GIT
    root = os.path.dirname(BASE)
    try:
        out = subprocess.run(["git", "-C", root, "log", "--no-merges", "--format=@%ct %s", "--name-only", "--", "experiments/*/output/*.html"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20, **NOWIN).stdout
        tracked = set(subprocess.run(["git", "-C", root, "ls-files", "experiments/*/output/*.html"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20, **NOWIN).stdout.split())
    except (OSError, subprocess.SubprocessError):
        return _GIT
    t, cur, real = {}, 0, False
    for line in out.splitlines():
        if line.startswith("@"):
            ts, _, subj = line[1:].partition(" ")
            cur, real = int(ts), not subj.startswith("목업 다시 그리기")
        elif line.strip() and real:
            sp = line.strip().split("/")   # experiments/<폴더>/output/<파일>
            if len(sp) == 4:
                k = f"{sp[1]}/{sp[3]}"
                t[k] = max(t.get(k, 0), cur)
    _GIT.update(at=time.time(), t=t, tracked={"/".join((x.split("/")[1], x.split("/")[3])) for x in tracked if x.count("/") == 3})
    return _GIT


def synced_times():
    """{"폴더/파일": 만든 시각} — mock_sync.py 가 비공개 저장소로 맞춘 목업. 아직 맞춘 적 없으면 빈 것."""
    try:
        with open(os.path.join(BASE, ".mock_times.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def last_change(items, prefs):
    """{"폴더/파일": (고친 시각, 메모)} — --new 기록(changed · new) · git 실제 커밋 중 늦은 것. git 에 없는 파일은 만든 시각도."""
    g, times = git_changes(), synced_times()
    rec = dict(prefs.get("changed", {}))
    for k, v in prefs["new"].items():   # 예전 N 기록(changed 생기기 전)도 고친 기록으로
        if v.get("t", 0) > rec.get(k, {}).get("t", 0):
            rec[k] = v
    out = {}
    for d, f, mt in items:
        k = f"{d}/{f}"
        r = rec.get(k, {})
        t = max(r.get("t", 0), g["t"].get(k, 0))
        if k not in g["tracked"]:   # git 에 없는 목업(.gitignore 폴더 · 새 파일) = 만든 시각. 수정 시각은 rebuild_mocks 가 매번 바꾼다
            try:
                st = os.stat(os.path.join(BASE, d, "output", f))
                t = max(t, times.get(k) or getattr(st, "st_birthtime", 0) or st.st_ctime)   # PC 끼리 맞춘 목업 = 맞춘 시각(mock_sync)
            except OSError:
                pass
        out[k] = (t, r.get("note", "") if r.get("t", 0) >= g["t"].get(k, 0) - 3600 else "")
    return out


def ago(t):
    d = (datetime.now().date() - datetime.fromtimestamp(t).date()).days   # 달력 날짜로 (어제 저녁 = 어제)
    return "오늘" if d <= 0 else "어제" if d == 1 else f"{d}일 전"


def stage_of(d, f):
    """('plan', 번호) · ('live', 번호) · None(= 자동 보관)."""
    from fnmatch import fnmatch
    k = f"{d}/{f}"
    # 순서: PLAN 정확한 이름 → LIVE 정확한 이름 → PLAN 묶음(*) → LIVE 묶음 — 보관한 목업을 PLAN 의 넓은 묶음
    # (comments/mock_comments_*)이 다시 붙잡지 않게, PLAN 에 이름을 적어 붙잡아 둔 것(시장 상태판 시안)은 그대로 (11-29)
    for i, (_, _, pats, *_st) in enumerate(PLAN):
        if k in pats:
            return ("plan", i)
    for i, (_, pats) in enumerate(LIVE):
        if k in pats:
            return ("live", i)
    for i, (_, _, pats, *_st) in enumerate(PLAN):
        if any(fnmatch(k, p) for p in pats):
            return ("plan", i)
    for i, (_, pats) in enumerate(LIVE):
        if any(fnmatch(k, p) for p in pats):
            return ("live", i)
    return None


def _local_prefs():
    """옛 한 파일 기록(.mock_prefs.json) — 비공개 저장소가 없는 PC 에서만 쓴다."""
    try:
        with open(PREFS, encoding="utf-8") as fh:
            p = json.load(fh)
    except (OSError, ValueError):
        p = {}
    return {"star": p.get("star", []), "archive": p.get("archive", list(ARCHIVE_SEED)), "new": p.get("new", {}),
            "changed": p.get("changed", {}), "trash_note": p.get("trash_note", {}), "week": p.get("week", {})}


def _read(fp):
    try:
        with open(fp, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        d = {}
    for key in ("star", "archive", "trash_note", "changed", "new", "week", "unweek"):
        d.setdefault(key, {})
    return d


def _write(m):
    os.makedirs(SYNC_DIR, exist_ok=True)
    m["pc"] = PC
    with open(MINE + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(m, fh, ensure_ascii=False, indent=0, sort_keys=True)   # 한 줄에 한 항목 — git 차이가 읽기 쉽게
    os.replace(MINE + ".tmp", MINE)


def _migrate():
    """이 PC 기록 파일이 없으면 옛 .mock_prefs.json 을 옮겨 만든다(처음 한 번). 옛 기록 시각 = 1 → 나중 판단이 언제나 이긴다."""
    if os.path.exists(MINE):
        return
    old = _local_prefs()
    m = _read(os.path.join(SYNC_DIR, "_없음_"))
    for key in ("star", "archive"):
        for k in old[key]:
            m[key][k] = [1, 1]
    for k in ARCHIVE_SEED:
        if k not in old["archive"]:   # 휴지통에서 되살린 기본 목업
            m["archive"][k] = [1, 0]
    m["trash_note"] = {k: [1, v] for k, v in old["trash_note"].items()}
    m["changed"], m["new"], m["week"] = old["changed"], old["new"], old["week"]
    _write(m)


def load_prefs():
    """PC 마다 따로 쓰는 기록(mock-prefs/<PC>.json)을 모두 읽어 합친다 — 같은 목업을 두 PC 가 다르게 정했으면 나중 것."""
    if not SYNC:
        return _local_prefs()
    _migrate()
    files = [os.path.join(SYNC_DIR, f) for f in sorted(os.listdir(SYNC_DIR)) if f.endswith(".json")]
    ev = {key: {} for key in ("star", "archive", "trash_note", "changed", "new", "week", "unweek")}
    for fp in files:
        d = _read(fp)
        for key in ("star", "archive", "trash_note"):   # {목업: [시각, 켬(1 · 0) 또는 메모]}
            for k, v in d[key].items():
                if k not in ev[key] or v[0] >= ev[key][k][0]:
                    ev[key][k] = v
        for key in ("changed", "new"):   # {목업: {"t": 시각, …}} — "del" = 지운 표시
            for k, v in d[key].items():
                if k not in ev[key] or v.get("t", 0) >= ev[key][k].get("t", 0):
                    ev[key][k] = v
        for k, v in d["week"].items():
            ev["week"][k] = max(v, ev["week"].get(k, 0))
        for k, v in d["unweek"].items():   # {목업: 보관에서 꺼낸 시각}
            ev["unweek"][k] = max(v, ev["unweek"].get(k, 0))
    arch = [k for k in ARCHIVE_SEED if k not in ev["archive"]] + [k for k, v in ev["archive"].items() if v[1]]
    return {"star": [k for k, v in ev["star"].items() if v[1]], "archive": arch,
            "new": {k: v for k, v in ev["new"].items() if not v.get("del")},
            "changed": {k: v for k, v in ev["changed"].items() if not v.get("del")},
            "trash_note": {k: v[1] for k, v in ev["trash_note"].items() if v[1]},
            "week": {k: v for k, v in ev["week"].items() if v > ev["unweek"].get(k, 0)}}


def save_prefs(p):
    """바뀐 것만 이 PC 기록 파일에 시각과 함께 적는다 — 다른 PC 파일은 건드리지 않아 git 충돌이 없다."""
    if not SYNC:
        with open(PREFS + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(p, fh, ensure_ascii=False)
        os.replace(PREFS + ".tmp", PREFS)
        return
    import time
    now = round(time.time(), 1)
    cur = load_prefs()
    m = _read(MINE)
    for key in ("star", "archive"):
        a, b = set(p[key]), set(cur[key])
        for k in a - b:
            m[key][k] = [now, 1]
        for k in b - a:
            m[key][k] = [now, 0]
    for k in set(p["trash_note"]) | set(cur["trash_note"]):
        if p["trash_note"].get(k) != cur["trash_note"].get(k):
            m["trash_note"][k] = [now, p["trash_note"].get(k, "")]
    for key in ("changed", "new"):
        for k, v in p[key].items():
            if v != cur[key].get(k):
                m[key][k] = v
        for k in set(cur[key]) - set(p[key]):
            m[key][k] = {"t": now, "del": 1}
    for k, v in p["week"].items():
        if v != cur["week"].get(k):
            m["week"][k] = v
    for k in set(cur["week"]) - set(p["week"]):
        m["unweek"][k] = now
    _write(m)
    sync_later()


def _git(*a, timeout=60):
    return subprocess.run(["git", "-C", DOCS, *a], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, **NOWIN)


_sync_lock = threading.Lock()
_sync_timer = [None]
_SYNC_ERR = {"msg": "", "at": 0}   # 마지막 받기 · 올리기 실패 — 성공하면 비운다, 목록 맨 위 알림에 쓴다 (12-03)


def _sync_fail(what, detail):
    import time
    _SYNC_ERR.update(msg=what, at=time.time())
    print(f"[목업 기록] {what} — 다음 번에 다시: {str(detail).strip()[:200]}", flush=True)


def sync_now():
    """이 PC 기록 파일만 커밋 → 다른 PC 기록 받기(pull) → 올리기(push). 실패하면 다음 번에 다시 — 목록은 그대로 열린다."""
    if not SYNC or not _sync_lock.acquire(blocking=False):
        return
    try:
        rel = f"mock-prefs/{PC}.json"
        if os.path.exists(MINE) and _git("status", "--porcelain", "--", rel).stdout.strip():
            _git("add", "--", rel)
            _git("commit", "-q", "-m", f"목업 기록 — {PC}", "--only", "--", rel)
        r = _git("pull", "-q", "--rebase", "--autostash")
        if r.returncode:
            return _sync_fail("다른 PC 기록 받기 실패", r.stderr)
        if _git("rev-list", "--count", "@{u}..HEAD").stdout.strip() not in ("", "0"):
            r = _git("push", "-q")
            if r.returncode:
                return _sync_fail("이 PC 기록 올리기 실패", r.stderr)
        _SYNC_ERR.update(msg="", at=0)
    except (OSError, subprocess.SubprocessError) as e:
        _sync_fail("목업 기록 git 실패", e)
    finally:
        _sync_lock.release()


# 켤 때 · 10분마다 점검 — 다른 PC 와 목록이 어긋날 원인을 미리 찾아 서버 창 · 목록 맨 위에 알린다 (12-03)
ROOT = os.path.dirname(BASE)
_CHECK = {"behind": 0, "ahead": 0, "fetch_err": "", "files": [], "gone": [], "at": 0}


def _rgit(*a, timeout=60):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, **NOWIN)


def check_repo(fetch=True):
    """이 저장소: 원격보다 뒤(받을 커밋) · 앞(안 올린 커밋) · 커밋 안 한 목업 파일(목록에 보이는 것만)."""
    import time
    try:
        if fetch:
            r = _rgit("fetch", "-q")
            _CHECK["fetch_err"] = "" if r.returncode == 0 else (r.stderr.strip()[:200] or "fetch 실패")
        cnt = _rgit("rev-list", "--left-right", "--count", "HEAD...@{u}").stdout.split()
        if len(cnt) == 2:
            _CHECK["ahead"], _CHECK["behind"] = int(cnt[0]), int(cnt[1])
        st = _rgit("-c", "core.quotepath=false", "status", "--porcelain", "--untracked-files=all", "--", "experiments").stdout
        shown = {f"{d}/{f}" for d, f, _ in mockups()} - set(synced_times())   # 비공개 저장소로 맞춘 목업은 다른 PC 에도 보인다
        files, gone = [], []
        for line in st.splitlines():
            p = line[3:].strip().strip('"')
            sp = p.split("/")   # experiments/<폴더>/output/<파일>
            if len(sp) == 4 and sp[2] == "output" and p.endswith(".html"):
                if "D" in line[:2]:
                    gone.append(f"{sp[1]}/{sp[3]}")   # 지웠지만 커밋 안 함 — 다른 PC 에는 남아 있다
                elif f"{sp[1]}/{sp[3]}" in shown:
                    files.append(("새 파일" if line.startswith("??") else "고침", f"{sp[1]}/{sp[3]}"))
        _CHECK["files"], _CHECK["gone"] = sorted(files), sorted(gone)
        _CHECK["at"] = time.time()
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        _CHECK["fetch_err"] = str(e)[:200]


def warnings():
    """[(제목, 설명, [세부 줄])] — 없으면 빈 목록."""
    out = []
    if _SYNC_ERR["msg"]:
        out.append((_SYNC_ERR["msg"], f"{ago(_SYNC_ERR['at'])} — 휴지통 · 보관 · 즐겨찾기 바꾼 것이 다른 PC 에 아직 안 보일 수 있습니다. 10분 뒤 다시 시도합니다.", []))
    if _CHECK["fetch_err"]:
        out.append(("원격 저장소 확인 실패", "인터넷 · git 계정을 확인해 주세요. 아래 점검은 마지막으로 받은 상태 기준입니다.", []))
    if _CHECK["behind"]:
        out.append((f"이 PC 코드가 원격보다 {_CHECK['behind']}커밋 뒤", "다른 PC 에서 올린 목업 · 목록 묶음이 여기 안 보입니다. pull 한 뒤 서버를 다시 켜 주세요.", []))
    if _CHECK["ahead"]:
        out.append((f"올리지 않은 커밋 {_CHECK['ahead']}개", "푸시해야 다른 PC 에 보입니다.", []))
    if _CHECK["files"]:
        out.append((f"커밋 안 한 목업 {len(_CHECK['files'])}개", "이 PC 목록에만 보입니다(고침 = 다른 PC 는 고치기 전 내용). 커밋 · 푸시해야 같아집니다.",
                    [f"{k} · {LABELS.get(p.split('/')[0], p.split('/')[0])} · {p.split('/')[1]}" for k, p in _CHECK["files"]]))
    if _CHECK["gone"]:
        out.append((f"지운 목업 {len(_CHECK['gone'])}개를 커밋 안 함", "다른 PC 목록에는 아직 남아 있습니다. 커밋 · 푸시하면 그쪽에서도 빠집니다.",
                    [f"{LABELS.get(p.split('/')[0], p.split('/')[0])} · {p.split('/')[1]}" for p in _CHECK["gone"]]))
    return out


def print_warnings():
    w = warnings()
    if not w:
        print("[점검] 다른 PC 와 어긋날 원인 없음", flush=True)
        return
    print("[점검] 다른 PC 와 목록이 어긋날 수 있습니다:", flush=True)
    for t, d, lines in w:
        print(f"  ! {t} — {d}", flush=True)
        for x in lines:
            print(f"      {x}", flush=True)


def warn_html():
    w = warnings()
    if not w:
        return ""
    out = ['<div class="warn"><b class="wt">다른 PC 와 목록이 어긋날 수 있습니다</b>']
    for t, d, lines in w:
        out.append(f'<div class="wi"><b>{html.escape(t)}</b><span>{html.escape(d)}</span>')
        if lines:
            esc = [f"<li>{html.escape(x)}</li>" for x in lines]
            out.append("<ul>" + "".join(esc[:5]) + "</ul>")   # 5개 펼침 · 나머지 접기 (자르지 않음)
            if len(esc) > 5:
                out.append(f'<details class="wm"><summary>{len(esc) - 5}개 더 보기</summary><ul>{"".join(esc[5:])}</ul></details>')
        out.append("</div>")
    out.append("</div>")
    return "".join(out)


PURGE_DAYS = 30   # 휴지통에서 마지막으로 고친 지 이만큼 지난 목업 = 지워도 되는 목업 (12-03, 지우기는 버튼으로만)


def trash_keys(items, prefs):
    """휴지통에 보이는 목업 키 — index_page 와 같은 규칙(직접 휴지통 · 표에 없는 파일 · 지난 버전)."""
    return set(prefs["archive"]) | {f"{d}/{f}" for d, f, _ in items if stage_of(d, f) is None} | stale_keys(items)


def purge_list():
    """[(폴더, 파일, 며칠 전, git 에 있음)] — 휴지통에서 한 달 지난 목업, 오래된 순."""
    import time
    items = mockups()
    with _lock:
        prefs = load_prefs()
    arch, lc, tr = trash_keys(items, prefs), last_change(items, prefs), git_changes()["tracked"]
    now = time.time()
    out = [(d, f, int((now - lc[k][0]) / 86400), k in tr) for d, f, _ in items
           if (k := f"{d}/{f}") in arch and now - lc[k][0] > PURGE_DAYS * 86400]
    return sorted(out, key=lambda x: -x[2])


def purge_html():
    rows = purge_list()
    if not rows:
        return ""
    local = sum(1 for r in rows if not r[3])
    esc = [f"<li>{html.escape(LABELS.get(d, d))} · {html.escape(f)} · {n}일 전{'' if t else ' · 로컬만'}</li>" for d, f, n, t in rows]
    more = f'<details class="wm"><summary>{len(esc) - 5}개 더 보기</summary><ul>{"".join(esc[5:])}</ul></details>' if len(esc) > 5 else ""
    return (f'<div class="warn purge"><b class="wt">지워도 되는 목업 {len(rows)}개</b>'
            f'<span class="ps">휴지통에서 {PURGE_DAYS}일 넘게 고치지 않은 목업입니다. git 에 있는 것은 이력에서 되살릴 수 있고, '
            f'로컬만 있는 {local}개는 지우면 되살릴 수 없습니다(스크립트로 다시 그리기만). 이 PC 에서만 지웁니다.</span>'
            f'<ul>{"".join(esc[:5])}</ul>{more}'
            f'<button class="pbtn" type="button" data-n="{len(rows)}">{len(rows)}개 지우기</button></div>')


def purge_now():
    """purge_list 를 다시 계산해 그 파일만 지운다(화면을 연 뒤 바뀐 것은 다시 계산한 기준)."""
    n = 0
    for d, f, _, _ in purge_list():
        try:
            os.remove(os.path.join(BASE, d, "output", f))
            n += 1
        except OSError:
            pass
    _CHECK["at"] = 0   # 다음 목록에서 점검 다시
    print(f"[휴지통 정리] {n}개 지움", flush=True)
    return n


def sync_later(delay=3):
    """누를 때마다 커밋하지 않게, 마지막으로 누른 뒤 3초 기다렸다 한 번에 올린다 (12-03 20초 → 3초, 바로 끄는 경우 대비)."""
    if _sync_timer[0]:
        _sync_timer[0].cancel()
    t = threading.Timer(delay, sync_now)
    t.daemon = True
    _sync_timer[0] = t
    t.start()


def sync_files():
    """저장소에 없는 목업 파일을 다른 PC 와 맞춘다(mock_sync.py). 실패하면 목록 맨 위에 알리고 다음 번에 다시."""
    try:
        r = subprocess.run([sys.executable, os.path.join(BASE, "mock_sync.py")], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=900, env=dict(os.environ, PYTHONIOENCODING="utf-8"), **NOWIN)
        if r.returncode:
            _sync_fail("목업 파일 맞추기 실패", (r.stderr.strip().splitlines() or ["?"])[-1])
        else:
            print(r.stdout.strip(), flush=True)
    except (OSError, subprocess.SubprocessError) as e:
        _sync_fail("목업 파일 맞추기 실패", e)


def sync_loop(every=600):
    """서버를 켜 둔 동안 10분마다 다른 PC 기록을 받고, 어긋날 원인을 다시 점검한다(첫 번 = 켤 때)."""
    import time
    first, n = True, 0
    while True:
        sync_now()
        if n % 6 == 0:   # 저장소에 없는 목업 파일은 한 시간마다(첫 번 = 켤 때)
            sync_files()
        n += 1
        check_repo()
        if first or warnings():
            print_warnings()
        first = False
        time.sleep(every)


_themed = {}   # 경로 → (수정 시각, 테마 있음, 종목 이름, 페이지 제목, 본문 질문 제목)
_TITLE = re.compile(r"<title>([^<]*?) 주가", re.I)


def themed(path, mtime):
    """블로그 테마(스타일)를 입힌 미리보기인가. 게시용 본문(X.html · *_body.html)은 스타일이 없어
    날것으로 보이므로 목록에서 뺀다 — 주소로는 그대로 열린다. 이름 규칙이 리포트마다 달라 내용으로 가른다."""
    hit = _themed.get(path)
    if not hit or hit[0] != mtime:
        with open(path, encoding="utf-8", errors="replace") as fh:
            raw = fh.read()
        s = raw.lower()
        m = _TITLE.search(raw)   # `애플 AAPL 주가 …` → 애플 · `삼성전자 주가 …` → 삼성전자
        nm = re.sub(r"\s+[A-Z][A-Z0-9.\-]*$", "", m.group(1).strip()) if m else ""
        hit = _themed[path] = (mtime, "<style" in s or 'rel="stylesheet"' in s, html.unescape(nm), *page_titles(raw))
    return hit[1]


_DATE = re.compile(r"\s*\d{4}년\s*\d{1,2}월\s*\d{1,2}일")


def _clean(t):
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    t = re.sub(r"\s+", " ", t).strip()
    t = _DATE.sub("", t)
    t = re.sub(r"^목업\s*·\s*", "", t)
    t = re.sub(r"(\s*—\s*목업|\s+목업)+$", "", t)
    return t.replace(" — ", " · ").strip()


def page_titles(raw):
    """(페이지 제목, 본문 질문 제목) — 질문 = 본문 h2 · h3 중 `?` 가 든 첫 줄의 앞부분(`결과 : 11.03` 같은 꼬리 뺌).
    증시 전망 · 이슈 모니터링처럼 페이지 제목이 다 같은 목업을 질문으로 가른다."""
    m = re.search(r"<title>([^<]*)", raw, re.I)
    title = _clean(m.group(1)) if m else ""
    i = raw.lower().find("<body")
    heads = [html.unescape(re.sub(r"<[^>]+>", " ", h)).strip()
             for h in re.findall(r"<h[23][^>]*>(.*?)</h[23]>", raw[i:] if i >= 0 else raw, re.S | re.I)[:2]]
    q = ""
    # 첫 머리 = 페이지 제목(`증시 전망` · `이슈 모니터링`)이고 둘째 머리가 질문일 때만 — 검색 창 `오늘?` 같은 본문 질문은 아니다
    # 전망 · 이슈 질문 제목은 뒤에 `결과 : 11.03` · `게시 : 11.13` 꼬리가 붙는다 — 꼬리 있는 질문만 (보유 종목 `무엇을 하나요?` 는 아님)
    parts = re.split(r"\s{3,}", heads[1]) if len(heads) == 2 else []
    if len(parts) > 1 and _clean(heads[0]) == title and "?" in parts[0]:
        q = re.sub(r"\s+", " ", parts[0]).strip()
    return title, q


# 같은 폴더에 페이지 제목이 같은 목업이 여럿이면(증시 전망 목록 등) 파일 이름 조각을 한국어로 붙여 가른다
HINTS = {"list": "목록", "auto": "자동 등록", "eh": "실제 등록", "tabs": "상황 탭", "typical": "대표 상황",
         "cases": "경우의 수", "why": "근거", "week": "일주일", "kr": "한국", "us": "미국", "nvda": "엔비디아",
         "map": "지도", "timeline": "타임라인", "long": "긴", "empty": "빈 화면", "full": "가득 찬 화면",
         "guest": "로그인 전", "member": "로그인", "live": "실제 자료", "star": "☆ 담기", "g5": "C5 청록", "point": "포인트 색", "search": "검색 창", "demo": "예시", "tariff": "관세", "export": "수출 통제"}
SKIP_TOKENS = {"radar", "mock", "forecast", "my", "stocks", "issue", "watch", "home", "split", "report", "body", "stock", "lists"}


def file_hint(f):
    base = f[:-5]
    date = re.search(r"(\d{4})-(\d{2})-(\d{2})", base)
    base = re.sub(r"\d{4}-\d{2}-\d{2}", "", base)
    words = [HINTS.get(x, x) for x in re.split(r"[-_]", base) if x and x not in SKIP_TOKENS]
    if date:
        words.append(f"{date.group(2)}-{date.group(3)}")
    return " · ".join(words)


def display_names(items):
    """{(폴더, 파일): 큰 제목}. 종목 폴더 = 종목 이름, 질문이 있으면 질문, 아니면 페이지 제목(겹치면 파일 이름 조각 붙임)."""
    raw = {}
    for d, f, _ in items:
        hit = _themed.get(os.path.join(BASE, d, "output", f)) or (0, 0, "", "", "")
        raw[(d, f)] = hit
    seen = {}
    for (d, f), h in raw.items():
        if not h[4]:
            seen.setdefault((d, h[3]), []).append(f)
    out = {}
    for (d, f), h in raw.items():
        if d in STOCK_DIRS and h[2]:
            out[(d, f)] = h[2]
        elif h[4]:
            out[(d, f)] = h[4]
            out[("label", d, f)] = h[3]   # 작은 회색 묶음 이름 = 페이지 제목(`이슈 모니터링`) — 폴더 이름(`증시 전망`)과 다를 때
        elif h[3]:
            hint = file_hint(f) if len(seen[(d, h[3])]) > 1 else ""
            out[(d, f)] = f"{h[3]} · {hint}" if hint else h[3]
        else:
            out[(d, f)] = f[:-5]
    return out


def stock_name(d, f):
    """종목 목업이면 제목의 종목 이름, 아니면 빈 문자열."""
    if d not in STOCK_DIRS:
        return ""
    hit = _themed.get(os.path.join(BASE, d, "output", f))
    return hit[2] if hit else ""


def mockups():
    """[(폴더, 파일 이름, 수정 시각)] — 최근 수정 순."""
    out = []
    for d in sorted(os.listdir(BASE)):
        od = os.path.join(BASE, d, "output")
        if not os.path.isdir(od):
            continue
        for f in os.listdir(od):
            p = os.path.join(od, f)
            if d in STOCK_DIRS and not f.startswith("mock_"):   # 게시용 본문(AAPL.html)은 목업이 아니다 — mock_AAPL 과 같은 내용, 주소로는 열린다
                continue
            if f.endswith(".html") and themed(p, t := os.path.getmtime(p)):
                out.append((d, f, t))
    return sorted(out, key=lambda x: -x[2])


def design_mtime():
    """공통 디자인이 마지막으로 바뀐 시각 — 테마(index.html) · 공통 부품(design_kit.py). 이보다 먼저 만든 목업 = `옛 버전`
."""
    return max(os.path.getmtime(x) for x in (os.path.join(os.path.dirname(BASE), "index.html"), os.path.join(BASE, "design_kit.py")) if os.path.exists(x))


OLD_TAG = '<span class="old">옛 버전</span>'


def row(d, f, t, show_dir=False, stars=(), restore=False, names=None, ref=0, new=None, note="", when_t=None, keep=None):
    """큰 검은 글씨 = 목업 이름(종목 이름 · 전망 질문 · 페이지 제목), 작은 회색 = 묶음 이름 · 파일 이름 · 수정 시각"""
    href = f"/{quote(d)}/output/{quote(f)}"
    when = (datetime.fromtimestamp(when_t).strftime("%m-%d %H:%M 고침") if when_t else "고친 기록 없음") if when_t is not None else datetime.fromtimestamp(t).strftime("%m-%d %H:%M")
    title = (names or {}).get((d, f)) or f[:-5]
    label = ((names or {}).get(("label", d, f)) or LABELS.get(d, d)) if show_dir else ""
    sub = " · ".join(x for x in (label, f[:-5], when) if x)
    name = html.escape(title)
    if note:
        sub = note + " · " + sub
    key = html.escape(f"{d}/{f}")
    on = f"{d}/{f}" in stars
    if restore:   # 쓰지 않는 목업 화면 — 별 대신 복원
        return (f'<div class="row"><a class="go" href="{href}">'
                f'<span class="name">{name}</span></a>'
                f'<button class="back" data-k="{key}" aria-label="휴지통에서 꺼내기">복원</button></div>')
    # keep = 1 진행 중(보관 버튼) · 0 보관한 것(진행 중으로 버튼) · None 버튼 없음(발행된 화면 · 자산)
    kb = "" if keep is None else (f'<button class="mv" data-k="{key}" data-to="week" data-on="{keep}" '
                                  f'aria-label="{"보관 중인 목업으로 옮기기" if keep else "진행 중인 목업으로 되돌리기"}">{"보관" if keep else "진행 중으로"}</button>')
    return (f'<div class="row"><a class="go" href="{href}">'
            f'<span class="name">{name}</span></a>'
            f'<button class="star{" on" if on else ""}" data-k="{key}" aria-label="즐겨찾기">{"★" if on else "☆"}</button>{kb}'
            f'<button class="mv" data-k="{key}" aria-label="휴지통으로 옮기기">휴지통</button></div>')


RELOAD_BTN = '<button class="edit-btn reload-btn" type="button" aria-label="새로고침 — 목록 다시 읽기" onclick="location.reload()"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 3v6h-6"/></svg></button>'   # 목업 목록 오른쪽 위 연필 왼쪽 — 누르면 목록 새로 읽기
EDIT_BTN = '<button class="edit-btn" aria-label="수정 — 보관 · 휴지통 버튼 보이기" aria-pressed="false"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg></button>'   # 목업 목록 오른쪽 위 연필 — 누르면 줄마다 `보관` · `휴지통`


JOURNEY_START = "/j/home-split/output/mock_home_kr.html"


ARCHIVED_LINKS = [   # 파일 목업이 아닌 화면 — 쓰지 않는 목업 쪽에 둔다. 되돌리려면 index_page 첫 화면으로 옮긴다
    f'<a class="big" href="{JOURNEY_START}">사용자 여정 테스트 <span>홈에서 시작 · 상단 · 하단 메뉴로 이동 ›</span></a>',
    '<a class="big" href="/icons">하단 메뉴 아이콘 비교 <span>스타일 8가지 ›</span></a>',
]


TRASH_ICON = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6M14 11v6"/></svg>'


def index_page(mode="main"):
    """mode = main(진행 중인 목업 = 발행 예정) · week(보관 중인 목업 = 확정 · 발행된 것) · trash(휴지통 = 예전 `쓰지 않는 목업`)."""
    archive = mode == "trash"
    items = every = mockups()
    with _lock:
        prefs = load_prefs()
    stars = prefs["star"]
    arch = set(prefs["archive"]) | {f"{d}/{f}" for d, f, _ in items if stage_of(d, f) is None} | stale_keys(items)   # 표에 없는 파일 · 지난 버전 = 자동 보관
    old = [x for x in items if f"{x[0]}/{x[1]}" in arch and f"{x[0]}/{x[1]}" not in PINNED]
    kept = [x for x in items if f"{x[0]}/{x[1]}" not in arch and f"{x[0]}/{x[1]}" not in PINNED]
    lc = last_change(every, prefs)
    wk = prefs["week"]   # --week 로 넘긴 목업 = 그 뒤에 다시 고치기 전까지 `보관 중인 목업`
    # 첫 화면 = 진행 중인 것(발행 예정)만 — 확정 · 발행된 목업(LIVE)은 날짜와 상관없이 `보관 중인 목업`
    recent = [x for x in kept if stage_of(x[0], x[1])[0] == "plan" and not ((k := f"{x[0]}/{x[1]}") in wk and wk[k] >= lc[k][0])]
    ref = design_mtime()
    stale = [x for x in kept if x not in recent]
    items = old if archive else recent if mode == "main" else stale
    items = sorted(items, key=lambda x: -lc[f"{x[0]}/{x[1]}"][0])   # 고친 순
    by_key = {f"{d}/{f}": (d, f, t) for d, f, t in items}
    names = display_names(every)
    n_old = sum(1 for x in items if x[2] < ref)
    W = lambda x: lc[f"{x[0]}/{x[1]}"][0]
    keep = lambda x: 1 if x in recent else 0 if x in stale and stage_of(x[0], x[1])[0] == "plan" else None   # 보관 버튼 종류(row)
    parts = []
    nav_week = f'<a class="big" href="/week">보관 중인 목업<span class="cnt">{len(stale)}개 ›</span></a>'   # 오른쪽 = 들어 있는 목업 수(12-05)
    nav_main = '<a class="big" href="/">← 진행 중인 목업</a>'
    nav_trash = f'<a class="big" href="/archive"><b class="ti">{TRASH_ICON}휴지통</b><span class="cnt">{len(old)}개 ›</span></a>'
    if archive:
        parts.append('<a class="big" href="/">← 목업 목록으로</a>')
        tn = prefs["trash_note"]
        groups = {}
        for d, f, t in items:
            groups.setdefault(d, []).append((d, f, t))
        for d in sorted(groups, key=lambda k: -max(W(x) for x in groups[k])):
            parts += [f'<section><h2>{html.escape(LABELS.get(d, d))}</h2>',
                      *(row(*x, restore=True, names=names, note=tn.get(f"{x[0]}/{x[1]}", ""), when_t=W(x)) for x in groups[d]), "</section>"]
        parts += ARCHIVED_LINKS   # 사용자 여정 테스트 · 아이콘 비교
        if not items and not ARCHIVED_LINKS:
            parts.append('<div class="meta">휴지통이 비었습니다</div>')
    else:
        every_key = {f"{d}/{f}": (d, f, t) for d, f, t in every}
        if mode == "main":
            fav = [every_key[k] for k in stars if k in every_key and k not in arch]   # 즐겨찾기는 날짜와 상관없이 첫 화면에 (누른 순서대로)
            if fav:
                parts += ['<section><h2>★ 즐겨찾기</h2>', *(row(*x, show_dir=True, stars=stars, names=names, ref=ref, when_t=W(x), keep=keep(x)) for x in fav), "</section>"]
        else:
            parts.append(nav_main)
        plan, live = {}, {}
        for x in items:
            st = stage_of(x[0], x[1])
            (plan if st[0] == "plan" else live).setdefault(st[1], []).append(x)

        def block(name, todo, rows, opened, tag=""):
            last = max(W(x) for x in rows)
            note = next((lc[f"{x[0]}/{x[1]}"][1] for x in rows if lc[f"{x[0]}/{x[1]}"][1]), "")
            when = f'{ago(last)} 고침' if last else "고친 기록 없음"
            out = [f'<details{" open" if opened else ""}><summary>{f"""<span class="st{" hold" if tag == "보류" else " done" if tag in ("확정", "완료") else ""}">{tag}</span>""" if tag else ""}{html.escape(name)}</summary>']
            out += [row(*x, stars=stars, names=names, ref=ref, when_t=W(x), keep=keep(x)) for x in rows]
            out.append("</details>")
            return out

        order = lambda dct: sorted(dct, key=lambda i: -max(W(x) for x in dct[i]))   # 최근에 고친 기능이 위로
        if plan or (mode == "main" and PLAN_NOMOCK):
            parts.append('<h2 class="zone">발행 예정</h2>')
            tag_of = lambda i: PLAN[i][3] if len(PLAN[i]) > 3 else "미확정"
            rank = {"미확정": 0, "보류": 1, "확정": 2, "완료": 3}   # 첫 화면 = 확인용 — 미확정 위 · 확정 맨 아래(11-29), 같은 칸 안은 최근 고친 순
            for n, i in enumerate(sorted(order(plan), key=lambda i: rank.get(tag_of(i), 0))):
                parts += block(PLAN[i][0], PLAN[i][1], plan[i], mode == "main" and n == 0, tag=PLAN[i][3] if len(PLAN[i]) > 3 else "미확정")
            if mode == "main":
                for name, todo in PLAN_NOMOCK:
                    parts.append(f'<div class="nomock"><b>{html.escape(name)}</b></div>')
        if live:
            parts.append('<h2 class="zone">발행된 화면</h2>')
            for i in order(live):
                parts += block(LIVE[i][0], "", live[i], False)
        if not items and mode == "main":
            parts.append('<div class="meta">진행 중인 목업이 없습니다</div>')
        pin = [every_key[k] for k in PINNED if k in every_key]
        if mode == "main" and pin:   # 그림 자산 대장 = 목록 맨 아래 고정(그림을 등록하면 열 때 저절로 다시 만든다)
            parts += ['<h2 class="zone">그림 · 그래프 자산</h2>', *(row(*x, names=names, ref=ref, when_t=W(x)) for x in pin)]
        parts.append('<div class="foot">')
        parts.append(nav_week if mode == "main" else nav_main)
        parts.append(nav_trash)
        parts.append('</div>')
    import time
    if time.time() - _CHECK["at"] > 30:   # 커밋 안 한 목업은 30초마다 다시 본다(원격 받기는 10분마다)
        check_repo(fetch=False)
    warn = (warn_html() if mode == "main" else "") + (purge_html() if mode in ("main", "trash") else "")
    now = datetime.now().strftime("%m-%d %H:%M:%S")
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>목업 목록</title>
<style>
body{{margin:0;padding:16px;font:16px/1.4 -apple-system,"Apple SD Gothic Neo",sans-serif;background:#f6f7f9;color:#1d2127}}
h1{{font-size:20px;margin:0 0 4px}} .meta{{color:#8a919c;font-size:13px;margin-bottom:16px}}
h2{{font-size:15px;color:#5b6370;margin:0 0 8px}} section{{margin-bottom:20px}}
details{{background:#fff;border:1px solid #e3e6eb;border-radius:10px;margin-bottom:10px}}
summary{{padding:14px;font-weight:600;cursor:pointer}} .todo{{display:block;margin-top:4px;color:#5b6370;font-size:13px;font-weight:400;line-height:1.45}}
h2.zone{{font-size:17px;color:#1d2127;margin:24px 0 10px}} .nomock{{background:#fff;border:1px dashed #c9ced6;border-radius:10px;padding:14px;margin-bottom:10px}} .n{{color:#8a919c;font-weight:400;font-size:14px}}
details .row{{border:0;border-top:1px solid #eef0f3;border-radius:0;margin:0}}
.row{{display:flex;align-items:stretch;min-height:48px;background:#fff;border:1px solid #e3e6eb;border-radius:10px;margin-bottom:8px}}
.go{{flex:1 1 auto;min-width:0;display:flex;flex-direction:column;justify-content:center;gap:2px;padding:10px 4px 10px 14px;color:inherit;text-decoration:none}}
.go:active{{background:#eef2f8}} .name{{color:#1d2127;font-size:16px;font-weight:600;word-break:keep-all;overflow-wrap:anywhere}} .sub{{color:#8a919c;font-size:12px;word-break:break-all}} .old{{display:inline-block;margin-right:6px;padding:0 5px;border-radius:4px;background:#FEF3C7;color:#92400E;font-size:11px;font-weight:600}}
.star{{flex:0 0 48px;border:0;background:none;font-size:22px;color:#c3c8d0;cursor:pointer;padding:0}} .star.on{{color:#f5a623}}
.mv{{display:none;flex:0 0 auto;border:0;border-left:1px solid #eef0f3;background:none;font-size:13px;color:#5b6370;cursor:pointer;padding:0 14px;white-space:nowrap}}
body.edit .mv{{display:block}}
.top{{display:flex;justify-content:space-between;align-items:center;gap:12px}}
.edit-btn{{flex:0 0 auto;width:44px;height:44px;border:1px solid #e3e6eb;border-radius:10px;background:#fff;color:#5b6370;cursor:pointer;display:flex;align-items:center;justify-content:center;padding:0}}
.tbtns{{display:flex;gap:8px}} .reload-btn:active{{background:#eef2f8}}
body.edit .edit-btn:not(.reload-btn){{background:#1d2127;border-color:#1d2127;color:#fff}}
.back{{flex:0 0 auto;border:0;background:none;font-size:13px;color:#5b6370;cursor:pointer;padding:0 14px}}
.big{{display:flex;justify-content:space-between;align-items:center;gap:12px;min-height:48px;padding:0 14px;margin:0 0 16px;background:#fff;border:1px solid #e3e6eb;border-radius:10px;color:inherit;text-decoration:none;font-weight:600}}
.big span{{color:#8a919c;font-weight:400;font-size:13px}} .ti{{display:inline-flex;align-items:center;gap:8px}}
.st{{display:inline-block;margin-right:7px;padding:1px 7px;border-radius:5px;background:#EDE9FE;color:#5B21B6;font-size:12px;font-weight:700;vertical-align:1px}} .st.hold{{background:#F1F5F9;color:#475569}} .st.done{{background:#DCFCE7;color:#166534}} .zs{{display:block;margin-top:3px;color:#8a919c;font-size:12px;font-weight:400}}
.when{{display:block;margin-top:4px;color:#2563EB;font-size:13px;font-weight:400}} .cut{{color:#5b6370;font-size:13px;margin:-6px 0 16px}} .cut a{{color:#2563EB}}
.warn{{background:#FFFBEB;border:1px solid #F59E0B;border-radius:10px;padding:12px 14px;margin-bottom:16px;font-size:14px}} .warn .wt{{display:block;color:#92400E;margin-bottom:6px}}
.purge{{background:#F8FAFC;border-color:#CBD5E1}} .purge .wt{{color:#1d2127}} .ps{{display:block;color:#5b6370;font-size:13px}}
.pbtn{{margin-top:10px;min-height:40px;padding:0 16px;border:1px solid #B91C1C;border-radius:8px;background:#fff;color:#B91C1C;font:inherit;font-weight:600;cursor:pointer}}
.wi{{margin-top:8px}} .wi b{{display:block;color:#1d2127}} .wi span{{color:#5b6370;font-size:13px}} .warn ul{{margin:4px 0 0;padding-left:18px;color:#5b6370;font-size:13px;overflow-wrap:anywhere}} .wm summary{{color:#2563EB;font-size:13px;cursor:pointer;margin-top:4px}}
.foot{{margin-top:24px}} details.more{{background:none;border:0}} details.more>summary{{padding:10px 14px;color:#2563EB;font-weight:600;font-size:14px}} details.more .row{{border:1px solid #e3e6eb;border-radius:10px;margin-bottom:8px}} .big.dark{{background:#1d2127;border-color:#1d2127;color:#fff}} .big.dark span{{color:#c3c8d0}}
</style></head><body>
<div class="top" style="margin-bottom:16px"><h1>{"휴지통" if archive else "목업 목록" if mode == "main" else "보관 중인 목업"}</h1><span class="tbtns">{RELOAD_BTN}{"" if archive else EDIT_BTN}</span></div>
{warn}{''.join(parts)}
<script>
const ds = [...document.querySelectorAll('details')];
document.querySelectorAll('.back').forEach(b => b.addEventListener('click', async () => {{
  await fetch('/archive?k=' + encodeURIComponent(b.dataset.k), {{method: 'POST'}}); location.reload();
}}));
// 휴지통 한 달 지난 목업 지우기 — 확인 창 뒤에만 (12-03)
const pb = document.querySelector('.pbtn');
if (pb) pb.addEventListener('click', async () => {{
  if (!confirm(pb.dataset.n + '개를 이 PC 에서 지웁니다. 로컬만 있는 것은 되살릴 수 없습니다. 지울까요?')) return;
  pb.disabled = true;
  await fetch('/purge', {{method: 'POST'}}); location.reload();
}});
// 수정(연필) 아이콘 = 삭제 버튼 보이기 · 숨기기, 삭제 뒤 새로고침에도 유지 (2026-11-13 사용자)
const eb = document.querySelector('.edit-btn');
if (eb) {{
const setEdit = on => {{ document.body.classList.toggle('edit', on); eb.setAttribute('aria-pressed', on);
  try {{ sessionStorage.setItem('mockEdit', on ? '1' : ''); }} catch (e) {{}} }};
try {{ setEdit(sessionStorage.getItem('mockEdit') === '1'); }} catch (e) {{}}
eb.addEventListener('click', () => setEdit(!document.body.classList.contains('edit')));
}}
// 보관 · 진행 중으로 = /week, 휴지통 = /archive (복원은 휴지통 화면에서) — 연필 켠 상태 · 스크롤은 그대로
document.querySelectorAll('.mv').forEach(b => b.addEventListener('click', async () => {{
  await fetch((b.dataset.to ? '/week?on=' + b.dataset.on + '&k=' : '/archive?k=') + encodeURIComponent(b.dataset.k), {{method: 'POST'}});
  try {{ sessionStorage.setItem('mockIndex', JSON.stringify({{
    open: ds.filter(d => d.open).map(d => d.querySelector('summary').textContent), y: scrollY }})); }} catch (e) {{}}
  location.reload();
}}));
// ☆ 누르면 즐겨찾기 넣기 · 빼기 → 목록을 다시 받아 맨 위 즐겨찾기에 반영
document.querySelectorAll('.star').forEach(b => b.addEventListener('click', async () => {{
  await fetch('/star?k=' + encodeURIComponent(b.dataset.k), {{method: 'POST'}});
  try {{ sessionStorage.setItem('mockIndex', JSON.stringify({{
    open: ds.filter(d => d.open).map(d => d.querySelector('summary').textContent), y: scrollY }})); }} catch (e) {{}}
  location.reload();
}}));
// 목업에서 '목록으로' 눌러 돌아오면 펼친 접기 · 스크롤을 그대로 (같은 창 전환)
try {{
  const s = JSON.parse(sessionStorage.getItem('mockIndex') || 'null');
  if (s) {{ ds.forEach((d, i) => d.open = s.open.includes(d.querySelector('summary').textContent));
           scrollTo(0, s.y); }}
}} catch (e) {{}}
addEventListener('pagehide', () => {{
  try {{ sessionStorage.setItem('mockIndex', JSON.stringify({{
    open: ds.filter(d => d.open).map(d => d.querySelector('summary').textContent), y: scrollY }})); }} catch (e) {{}}
}});
</script></body></html>"""

# 목업 오른쪽 아래에 떠 있는 작은 '목록' 버튼 — 목업 파일은 건드리지 않고 보낼 때만 붙인다.
#
def num_font_css():
    """숫자 = Inter(테마 'AS Num', 11-21 Roboto → Inter) — 테마를 새로 복사하지 않은 옛 목업 · 단독 목업에도 보여 줄 때 넣는다.
    값은 늘 저장소 index.html 에서 읽는다(테마와 어긋나지 않게)."""
    try:
        t = open(os.path.join(os.path.dirname(BASE), "index.html"), encoding="utf-8").read()
    except OSError:
        return ""
    i = t.find("/* 숫자 글꼴 =")
    if i < 0:
        return ""
    face = t[i:t.index("\n", t.index(".post-body svg text", i))]
    v = {k: re.search(r"--" + k + r":\s*([^;]+);", t).group(1) for k in ("sans", "num", "report-font")}
    pc = re.search(r":root \{ --sans: ('AS Num', 'AS Barun'[^;]+); --report-font: ([^;]+); \}", t)   # PC 폭(901 이상) 나눔바른고딕 줄
    css = (face + f"\n:root {{ --sans: {v['sans']}; --num: {v['num']}; --report-font: {v['report-font']}; }}"
           "\n[style*=\"font-family:-apple-system\"], [style*=\"font-family: -apple-system\"] { font-family: var(--report-font) !important; }"
           "\nsvg text { font-family: var(--report-font); }")
    if pc:
        css += f"\n@media (min-width: 901px) {{ :root {{ --sans: {pc.group(1)}; --report-font: {pc.group(2)}; }} }}"
    return "<style data-num-font>" + css + "</style>"


BACK_BAR = ('<a href="/" aria-label="목업 목록으로" style="position:fixed;right:16px;bottom:calc(16px + env(safe-area-inset-bottom));'
            'z-index:2147483000;display:flex;align-items:center;gap:6px;height:44px;padding:0 16px;border-radius:22px;'
            'background:rgba(29,33,39,.86);color:#fff;font:600 14px/1 -apple-system,\'Apple SD Gothic Neo\',sans-serif;'
            'text-decoration:none;box-shadow:0 2px 8px rgba(0,0,0,.24);-webkit-tap-highlight-color:transparent">'
            '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round">'
            '<path d="M4 6h16M4 12h16M4 18h16"/></svg>목록</a>')


# ---------------------------------------------------------------- 사용자 여정 테스트
# 독자 여정: 홈 → 한국 증시 → 종목 → 인물 발언 → 증시 전망 … 을 목업끼리 눌러서 다닌다.
# 시험하는 것: ① 하단 고정 메뉴 5칸 = 홈 · 증시 리포트 · 종목 · 증시 전망 · 인물 발언 — 홈 · 리포트 · 종목은 지금 보는 나라(미국 · 한국)를 따라간다
#   ② 상단 전체 메뉴(서랍) — 주요 메뉴 전체 + 하위 칸(오늘 · 지난 리포트). 목업 껍데기(dk.write_mock)엔 헤더가 없어 여기서 붙인다
#   ③ 글 끝 = 최신 테마 순서(댓글 · TOP 버튼 줄 → 함께 보는 페이지 → 푸터)에서 검은 `목록` 버튼만 뺀 모양 — `지난 리포트`는 서랍 메뉴 하위 칸으로
J = "/j/"
J_PAGES = {
    "home_kr": "home-split/output/mock_home_kr.html", "home_us": "home-split/output/mock_home_us.html",
    "us": "daily-report/output/daily_mock.html", "kr": "kr-market-report/output/kr_report_mock.html",
    "list_us": "stock-radar/output/mock_list.html", "list_kr": "kr-stocks/output/mock_list.html",
    "people": "people-radar/output/radar_mock.html", "forecast": "issue_store/output/mock_forecast-list.html",
    "media": "media-daily/output/media_mock.html",
    "th_ai": "theme-monitor/output/mock_theme-ai-capex.html", "th_fed": "theme-monitor/output/mock_theme-fed-rate-cut-expectations.html",
    "th_ins": "theme-monitor/output/mock_theme-insider-trading.html",
}
_ICON = {   # 22px 선 아이콘 (viewBox 24, 선 1.8)
    "home": '<path d="M4 11l8-7 8 7"/><path d="M6 10v10h12V10"/>',
    "report": '<path d="M4 19h16"/><path d="M6 16l4-5 3 3 5-7"/>',
    "stock": '<path d="M9 7h11M9 12h11M9 17h11"/><path d="M4.5 7h.01M4.5 12h.01M4.5 17h.01"/>',   # 목록 모양 — 돋보기는 검색으로 읽힌다
    "forecast": '<path d="M12 3v18M7.5 21h9"/><path d="M4 7h16"/><path d="M6 7l-3 7h6zM18 7l-3 7h6z"/>',   # 저울 — 홈 · 증시 전망 질문 줄과 같은 그림
    "people": '<circle cx="12" cy="8" r="4"/><path d="M4 20c1.5-4 4.5-6 8-6s6.5 2 8 6"/>',
}
# 하단 메뉴 아이콘 스타일 비교. 선 = 테두리만, 면 = 채운 모양
_FILL = {
    "home": '<path d="M3.2 10.6 12 3l8.8 7.6V20a1 1 0 0 1-1 1H15v-6.2H9V21H4.2a1 1 0 0 1-1-1z"/>',
    "report": '<path d="M4 3h16a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z"/><path d="M6.5 15.5l3.5-4 3 2.5 4.5-6" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
    "stock": '<rect x="3" y="4.5" width="18" height="4" rx="1.5"/><rect x="3" y="10" width="18" height="4" rx="1.5"/><rect x="3" y="15.5" width="18" height="4" rx="1.5"/>',
    "forecast": '<path fill-rule="evenodd" d="M12 2a10 10 0 1 1 0 20 10 10 0 0 1 0-20zm0 4.5a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11z"/><circle cx="12" cy="12" r="2.6"/>',
    "people": '<circle cx="12" cy="7.5" r="4.5"/><path d="M3.5 21c.8-5 4.2-8 8.5-8s7.7 3 8.5 8z"/>',
}
ICON_STYLES = [   # (키, 이름, 설명)
    ("A", "가는 선", "지금 목업 — 선 1.8, 지금 칸은 검정 굵은 글자"),
    ("B", "굵은 선", "선 2.2 — 작은 화면에서 더 또렷 (정함)"),
    ("C", "채운 모양", "모든 칸을 채운 아이콘, 지금 칸만 검정"),
    ("D", "지금 칸만 채움", "다른 칸은 선, 지금 칸만 채운 모양 (앱에서 흔한 방식)"),
    ("E", "둥근 바탕", "지금 칸 아이콘 뒤에 옅은 둥근 바탕"),
    ("F", "글자만", "아이콘 없이 글자, 지금 칸 아래 짧은 막대"),
    ("G", "컬러 네모", "홈 카드 제목 앞과 같은 색 네모 + 흰 그림, 모든 칸 컬러 · 홈 = Newfact 로고(신호 카드와 같음)"),
    ("H", "지금 칸만 컬러", "다른 칸은 같은 그림을 회색으로, 지금 칸만 색 네모"),
]
# 컬러 아이콘 = 홈 카드 제목 앞 .report-icon 과 같은 그림 · 색. 그림 viewBox 16
_HOME_GLYPH = {
    "report": ("fill", "<rect x='2' y='9' width='3' height='5' rx='.5'/><rect x='6.5' y='5' width='3' height='9' rx='.5'/><rect x='11' y='2' width='3' height='12' rx='.5'/>"),
    "stock": ("fill", "<rect x='2' y='8' width='3' height='6' rx='.5'/><rect x='6.5' y='3' width='3' height='11' rx='.5'/><rect x='11' y='10' width='3' height='4' rx='.5'/>"),
    "forecast": ("line", "<path d='M8 2v12M4.5 14h7'/><path d='M2.5 5h11'/><path d='M4 5 2 9.5h4L4 5zM12 5l-2 4.5h4L12 5z'/>"),
    "people": ("line", "<circle cx='8' cy='5.5' r='2.5'/><path d='M3 13.5c.6-2.6 2.6-4 5-4s4.4 1.4 5 4'/>"),
}
_HOME_COLOR = {"report_us": "#E53E3E", "report_kr": "#1D4ED8", "stock": "#6D28D9", "forecast": "#7C3AED", "people": "#0F766E"}   # 홈 카드 색 그대로 (미국 증시 · 한국 증시 · 시총 TOP 10 · 증시 전망 · 주요 인물 발언)
_LOGO_MARK = "<path d='M313 134L164.968 286H35L189.03 134H313Z' fill='{r}'/><path d='M164.519 0H287L128.954 147H0L164.519 0Z' fill='{k}'/>"


def _color_icon(key, on, all_color, mkt="kr"):
    """G · H 스타일 아이콘 — 24 칸 안. 색 칸 = 6 둥근 네모 + 흰 16 그림, 회색 칸 = 같은 그림 회색."""
    box = "class=\"ji jc\" style=\"display:inline-flex;align-items:center;justify-content:center;width:24px;height:24px;border-radius:6px;{bg}\""
    if key == "home":   # 홈 = 블로그 로고 (Alpha Scope 신호 카드 제목 앞과 같은 그림)
        col = all_color or on
        r, k = ("#DD0000", "#000000") if col else ("#9CA3AF", "#9CA3AF")
        return f'<span class="ji" style="display:inline-flex;align-items:center;justify-content:center;width:24px;height:24px;"><svg viewBox="0 0 313 286" width="22" height="20" aria-hidden="true">{_LOGO_MARK.format(r=r, k=k)}</svg></span>'
    kind, g = _HOME_GLYPH[key]
    colored = all_color or on
    color = _HOME_COLOR.get(f"{key}_{mkt}") or _HOME_COLOR[key]
    attrs = "fill='currentColor'" if kind == "fill" else "fill='none' stroke='currentColor' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'"
    bg = f"background:{color};color:#fff;" if colored else "color:#6B7280;"
    return f'<span {box.format(bg=bg)} aria-hidden="true"><svg viewBox="0 0 16 16" width="16" height="16" {attrs}>{g}</svg></span>'

JTABS = [("home", "홈"), ("report", "증시 리포트"), ("stock", "종목"), ("forecast", "증시 전망"), ("people", "인물 발언")]
BAR_PAD = 15   # 하단 메뉴 아래 여백 — 화면 맨 아래에서 15px 위로
BAR_H = 56


# 종목 · 인물 아이콘 시안. viewBox 24 선 그림. 0 = 지금 것
STOCK_V = [
    ("목록 (지금)", _ICON["stock"]),
    ("캔들 차트", '<path d="M7 3v18M17 3v18"/><rect x="4.5" y="7" width="5" height="8" rx="1"/><rect x="14.5" y="5" width="5" height="10" rx="1"/>'),
    ("세로 막대", '<path d="M4 20h16"/><path d="M7.5 16v-5M12 16V6M16.5 16v-8"/>'),
    ("네 칸 타일", '<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>'),
    ("건물 (회사)", '<path d="M5 20V4.5h9V20M14 9h5v11M3 20h18"/><path d="M8 8h3M8 12h3M8 16h3"/>'),
    ("파이 차트", '<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5V12h8.5"/>'),
    ("가방 (포트폴리오)", '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5h6v2M3 12.5h18"/>'),
]
PEOPLE_V = [
    ("사람 (지금)", _ICON["people"]),
    ("사람 + 말풍선", '<circle cx="9" cy="9" r="3.5"/><path d="M2.5 20.5c.6-3.6 3.1-5.6 6.5-5.6s5.9 2 6.5 5.6"/><path d="M15 3.5h6.5v5h-3.2L16 10.5v-2h-1z"/>'),
    ("말풍선", '<path d="M4 4.5h16a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1h-8.5L6 20.5v-4H4a1 1 0 0 1-1-1v-10a1 1 0 0 1 1-1z"/><path d="M8 10.5h.01M12 10.5h.01M16 10.5h.01"/>'),
    ("마이크", '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7"/>'),
    ("확성기", '<path d="M3.5 10v4h3.5l7.5 4.5v-13L7 10z"/><path d="M17.5 9a4.2 4.2 0 0 1 0 6M19.8 6.5a7.5 7.5 0 0 1 0 11"/>'),
    ("두 사람", '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.6-3.6 3.1-5.6 6.5-5.6s5.9 2 6.5 5.6"/><path d="M15.5 4.6a3.5 3.5 0 0 1 0 6.8M18 14.8c1.9.8 3.1 2.6 3.5 5.2"/>'),
    ("따옴표", '<path d="M10 6.5H6.5a2 2 0 0 0-2 2V12H10z"/><path d="M10 12c0 3.2-1.6 4.8-4.5 5.5"/><path d="M19.5 6.5H16a2 2 0 0 0-2 2V12h5.5z"/><path d="M19.5 12c0 3.2-1.6 4.8-4.5 5.5"/>'),
]


ON_STYLES = [   # 선택한 칸 표시 시안. 모두 회색 → 검정 색은 같고 그 위에 더하는 것만 다르다
    ("1", "색만 진하게", "지금 — 회색에서 검정으로만"),
    ("2", "색 + 굵은 글자", "예전 방식 — 글자 굵게"),
    ("3", "색 + 굵은 아이콘 선", "아이콘 선 2.2 → 2.8"),
    ("4", "색 + 위쪽 막대", "메뉴 줄 맨 위에 짧은 검정 막대"),
    ("5", "색 + 아래 점", "글자 아래 작은 점"),
    ("6", "색 + 둥근 바탕", "아이콘 뒤 옅은 회색 둥근 바탕"),
    ("7", "색 + 칸 바탕", "선택한 칸 전체에 옅은 회색 바탕, 아래 모서리 둥글게"),
]
ON_PICK = "7"   # 정함 = 칸 바탕 + 아래 모서리 둥글게
ON_RADIUS = 10   # 칸 바탕 아래 모서리 — 카드 모서리(10)와 같게
ST_PICK, PP_PICK = 2, 3   # 정한 시안


def icon_svg(style, key, on, mkt="kr", sv=0, pv=0):
    """하단 메뉴 아이콘 한 개 — 스타일 · 지금 칸 여부에 따라."""
    if style == "F":
        return ""
    if style in ("G", "H"):
        return _color_icon(key, on, style == "G", mkt)
    if style == "C" or (style == "D" and on):
        return f'<svg class="ji" viewBox="0 0 24 24" width="22" height="22" fill="currentColor" aria-hidden="true">{_FILL[key]}</svg>'
    w = {"forecast": "1.8", "people": "2"}.get(key, "2.2") if style == "B" else "1.8"   # B = 2.2px · 마이크 2px · 저울 1.8px
    g = STOCK_V[sv][1] if key == "stock" else PEOPLE_V[pv][1] if key == "people" else _ICON[key]
    return (f'<svg class="ji" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="{w}" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{g}</svg>')


def bar_css():
    """하단 메뉴 공통 CSS — 여정 화면 · 아이콘 비교 화면이 같이 쓴다. 스타일은 #jbar 의 data-style."""
    return (f"#jbar{{position:fixed;left:0;right:0;bottom:0;z-index:44;display:grid;grid-template-columns:repeat(5,1fr);box-sizing:border-box;"
            f"height:calc({BAR_H + BAR_PAD}px + env(safe-area-inset-bottom));padding-bottom:calc({BAR_PAD}px + env(safe-area-inset-bottom));background:#fff;border-top:1px solid #E2E8F0;font-family:inherit}}"
            "#jbar a{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;color:#6B7280;text-decoration:none;font-size:11px;line-height:14px;-webkit-tap-highlight-color:transparent;position:relative}"
            "#jbar a.on{color:#111} #jbar a:active{background:#F1F5F9}"   # 선택 = 색만 진하게, 굵기는 그대로
            "#jbar[data-on='2'] a.on{font-weight:700}"
            "#jbar[data-on='3'] a.on svg{stroke-width:2.8}"
            "#jbar[data-on='4'] a.on::before{content:'';position:absolute;top:-1px;left:50%;width:28px;height:2px;margin-left:-14px;border-radius:0 0 2px 2px;background:#111}"
            "#jbar[data-on='5'] a.on span{position:relative} #jbar[data-on='5'] a.on span::after{content:'';position:absolute;left:50%;bottom:-7px;width:4px;height:4px;margin-left:-2px;border-radius:50%;background:#111}"
            "#jbar[data-on='6'] a .ji{box-sizing:content-box;padding:3px 14px;border-radius:14px} #jbar[data-on='6'] a.on .ji{background:#E8EDF3}"
            f"#jbar[data-on='7'] a.on{{background:#F1F5F9;border-radius:0 0 {ON_RADIUS}px {ON_RADIUS}px}}"
            "#jbar svg *{vector-effect:non-scaling-stroke}"   # 선 굵기 = 화면 px 그대로 (22px 로 줄여 그려도 2.2 · 2 가 그대로 나온다)
            "#jbar[data-style=E] a .ji{box-sizing:content-box;padding:3px 16px;border-radius:15px}"
            "#jbar[data-style=E] a.on .ji{background:#E8EDF3}"
            "#jbar[data-style=F] a{font-size:13px;line-height:18px}"
            "#jbar[data-style=F] a.on::after{content:'';position:absolute;bottom:8px;left:50%;width:18px;height:2px;margin-left:-9px;border-radius:1px;background:#111}")


def bar_html(style, cur="", sv=0, pv=0, on="1"):
    return (f'<nav class="jsample" data-style="{style}" data-on="{on}">'
            + "".join(f'<a data-jt="{k}" href="#"' + (' class="on"' if k == cur else '') + f'>{icon_svg(style, k, k == cur, sv=sv, pv=pv)}<span>{t}</span></a>' for k, t in JTABS)
            + "</nav>")


def icons_page():
    """아이콘 스타일 비교 화면 — 스타일마다 하단 메뉴 견본(지금 칸 = 종목) + `이 스타일로 여정 보기`."""
    rows = ['<div class="sep">선택한 칸 표시 시안 (정한 아이콘 · 지금 칸 = 종목)</div>']
    for k, name, why in ON_STYLES:
        rows.append(f'<section><h2>선택 {k}. {html.escape(name)}{" ✓ 지금" if k == ON_PICK else ""}</h2><div class="why">{html.escape(why)}</div>'
                    f'{bar_html("B", "stock", sv=ST_PICK, pv=PP_PICK, on=k)}<a class="go" href="{JOURNEY_START}?icon=B&amp;on={k}">이 선택 표시로 여정 보기 ›</a></section>')
    rows.append('<details class="old"><summary>종목 · 인물 아이콘 시안 (세로 막대 · 마이크로 정함)</summary>')
    rows.append('<div class="sep">B 굵은 선 · 증시 전망 = 저울 — 종목 아이콘 시안 (지금 칸 = 종목)</div>')
    for i, (nm, _) in enumerate(STOCK_V):
        rows.append(f'<section><h2>종목 {i + 1}. {html.escape(nm)}{" ✓ 정함" if i == ST_PICK else ""}</h2>{bar_html("B", "stock", sv=i)}'
                    f'<a class="go" href="{JOURNEY_START}?icon=B&amp;st={i}">이 종목 아이콘으로 여정 보기 ›</a></section>')
    rows.append('<div class="sep">B 굵은 선 — 인물 아이콘 시안 (지금 칸 = 인물 발언)</div>')
    for i, (nm, _) in enumerate(PEOPLE_V):
        rows.append(f'<section><h2>인물 {i + 1}. {html.escape(nm)}{" ✓ 정함" if i == PP_PICK else ""}</h2>{bar_html("B", "people", pv=i)}'
                    f'<a class="go" href="{JOURNEY_START}?icon=B&amp;pp={i}">이 인물 아이콘으로 여정 보기 ›</a></section>')
    rows.append('</details><details class="old"><summary>지난 비교 — 스타일 8가지 (B 로 정함)</summary>')
    for k, name, why in ICON_STYLES:
        if k == "G":
            rows.append('<div class="sep">강조 카드 · 홈 카드 컬러 아이콘</div>')
        rows.append(f'<section><h2>{k}. {html.escape(name)}</h2><div class="why">{html.escape(why)}</div>{bar_html(k, "stock")}'
                    f'<a class="go" href="{JOURNEY_START}?icon={k}">이 스타일로 여정 보기 ›</a></section>')
    rows.append('</details>')
    css = bar_css().replace("#jbar", ".jsample").replace("position:fixed;left:0;right:0;bottom:0;z-index:44;", "position:relative;")
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>하단 메뉴 아이콘 비교</title><style>
body{{margin:0;padding:16px;font:16px/1.4 -apple-system,"Apple SD Gothic Neo",sans-serif;background:#f6f7f9;color:#1d2127}}
h1{{font-size:20px;margin:0 0 4px}} .meta{{color:#8a919c;font-size:13px;margin-bottom:16px}}
section{{background:#fff;border:1px solid #e3e6eb;border-radius:12px;margin:0 0 14px;overflow:hidden}}
h2{{font-size:16px;margin:14px 14px 2px}} .why{{color:#6B7280;font-size:13px;margin:0 14px 12px}}
.sep{{margin:22px 2px 10px;color:#5b6370;font-size:14px;font-weight:600}}
.old{{margin-top:28px}} .old>summary{{padding:14px;background:#fff;border:1px solid #e3e6eb;border-radius:10px;font-weight:600;cursor:pointer;margin-bottom:10px}}
.go{{display:block;padding:12px 14px;border-top:1px solid #eef0f3;color:#1d2127;text-decoration:none;font-size:14px;font-weight:600}}
{css}
</style></head><body><h1>하단 메뉴 아이콘 비교</h1><div class="meta">아래 여백 {BAR_PAD}px 포함 · 종목 · 인물 시안을 하나씩 고르면 여정에서 둘 다 기억 · <a href="/">목업 목록으로</a></div>
{''.join(rows)}</body></html>"""


LOGO_FULL = ('<svg viewBox="0 0 510 116" width="122" height="28" role="img" aria-label="Newfact"><path d="M126 53.9424L66.4091 115.131H14.0898L76.0954 53.9424H126Z" fill="#DD0000"/> <path d="M66.228 0H115.534L51.9111 59.1757H0L66.228 0Z" fill="black"/><g transform="translate(5 0)"> <path d="M151.012 21.7601C151.012 21.7601 162.153 18.3535 169.298 28.067C179.821 42.3732 185.785 50.1492 196.016 64.6673C195.638 50.375 195.532 36.0771 195.696 21.7809L210.016 21.7601L210.004 66.0935C210.005 73.5849 210.219 82.0147 209.962 89.3999L209.588 89.5911H196.944C193.488 84.5453 189.292 79.1862 185.631 74.2212L165.039 46.1654C165.583 60.7354 165.458 75.0219 165.454 89.5862L151 89.5886L151.012 21.7601Z" fill="black"/> <path d="M325.899 38.8512C330.505 38.8141 335.111 38.8287 339.717 38.8947L336.017 51.7443C334.631 55.3061 333.009 61.8938 331.878 65.8313L324.93 89.585L310.76 89.5919C307.925 78.7753 304.517 67.748 301.715 56.9495C300.589 60.7604 299.626 64.9358 298.508 68.8249C296.573 75.5581 294.439 82.7785 292.852 89.5838L278.533 89.5874C277.299 84.8051 275.757 80.2845 274.385 75.5832L265.851 46.1993C265.515 45.0509 263.646 39.6768 263.849 38.8746C268.446 38.7886 273.271 38.8499 277.885 38.8421C278.71 41.8614 279.457 45.161 280.226 48.2279C282.224 56.1955 284.565 64.571 286.26 72.5841C287.648 68.3643 288.932 62.8758 290.084 58.5135C291.826 51.943 293.645 45.3933 295.541 38.8655C299.766 38.8145 303.992 38.8261 308.217 38.8999C309.401 42.0923 310.945 48.8042 311.88 52.3412L317.391 72.5468C318.057 68.7152 319.58 64.0169 320.51 60.1576C322.229 53.0213 323.955 45.9312 325.899 38.8512Z" fill="black"/> <path d="M237.517 37.8668C239.514 37.6377 242.66 37.6586 244.671 37.9914C260.146 40.5512 264.991 53.4441 262.995 67.6847H229.404C230.25 73.5623 232.972 77.9553 239.157 79.1933C246.62 80.6873 253.081 78.7702 259.24 74.7477L259.506 74.6716C259.809 75.1737 259.87 84.5345 259.897 85.9773C250.145 92.2875 233.831 92.6222 224.527 85.2478C213.475 76.4874 212.55 57.4641 220.949 46.6195C224.973 41.4236 231.098 38.5854 237.517 37.8668Z" fill="black"/> <path d="M237.584 48.1142C245.133 47.6973 248.312 51.213 248.883 58.5671L240.197 58.5713L228.49 58.5569C229.626 53.0715 231.609 49.235 237.584 48.1142Z" fill="white"/> <path d="M396.832 37.8711C397.91 37.8042 398.989 37.7651 400.067 37.7534C406.17 37.7218 412.649 39.1666 417.157 43.5345C423.335 49.5228 422.014 59.5886 422.012 67.4958L422.01 89.5916L410.078 89.5932L409.204 84.2531C402.223 91.9497 390.483 93.0655 382.379 86.4962L382.268 86.3877C377.167 81.31 376.206 72.4019 380.448 66.5342C386.526 58.1284 399.08 58.3305 408.376 58.3518C408.053 50.967 404.226 48.4647 397.089 48.6854C391.905 48.8457 387.73 50.6349 383.087 52.7283C382.673 49.2186 382.234 45.712 381.771 42.2086C386.47 39.8212 391.583 38.3491 396.832 37.8711Z" fill="black"/> <path d="M403.107 66.9374C404.67 66.834 406.719 66.8843 408.321 66.8807C408.34 69.7738 408.329 72.6669 408.287 75.5599C405.655 79.7325 402.006 80.7368 397.38 80.681C392.002 79.8278 389.706 74.7627 393.055 70.2042C395.009 67.5422 399.939 67.1112 403.107 66.9374Z" fill="white"/> <path d="M367.283 15.1324C370.017 14.77 374.294 15.2164 376.98 15.6917C375.527 19.044 373.047 23.2588 371.332 26.9459C371.025 26.9306 370.717 26.919 370.41 26.9105C363.182 26.726 363.822 33.7 363.832 38.8712C367.833 38.8212 371.89 38.8493 375.894 38.8438L375.898 49.4388L363.826 49.4349V89.0428L363.757 89.3808C363.037 89.7764 351.474 89.5902 349.787 89.5857L349.793 49.4408L342.762 49.4347L342.797 38.8552L349.785 38.8297C349.779 32.5107 349.638 26.4977 353.926 21.354C357.411 17.1746 362.086 15.6555 367.283 15.1324Z" fill="black"/> <path d="M490.654 25.7241L490.795 25.7546C491.058 26.1875 490.957 37.5293 490.957 38.8594L504.417 38.843L504.419 49.44C499.969 49.39 495.413 49.4353 490.957 49.4365C490.957 54.1743 490.464 71.9873 491.43 75.039C491.918 76.5874 492.873 78.0077 494.359 78.7441C497.436 80.2703 501.907 79.1589 505.001 78.1502C505.003 81.7624 504.916 85.4482 504.868 89.0657C503.308 89.6483 501.083 90.0886 499.447 90.3585C490.981 91.8373 479.801 89.7353 477.69 79.9603C476.727 75.5066 477.002 70.5556 477.006 66.005L476.994 49.4276L470.236 49.4181L470.317 44.307C477.006 37.846 483.726 31.5397 490.654 25.7241Z" fill="black"/> <path d="M450.737 37.8689C456.121 37.1016 462.635 38.6231 467.558 40.7086C465.56 44.0096 463.669 47.3737 461.886 50.7956C457.966 49.0053 453.814 48.4019 449.634 49.7743C438.622 53.3894 438.135 73.6553 448.425 78.2609C453.12 80.3626 459.107 79.2887 463.753 77.5557C464.644 80.0641 465.517 82.5788 466.371 85.0997L467.21 87.5039C458.407 92.5764 443.718 91.7186 435.772 85.1902C424.973 76.3171 424.297 57.7503 432.736 47.0996C437.237 41.4186 443.659 38.5391 450.737 37.8689Z" fill="black"/></g></svg>')   # 머리 줄 로고 = 테마 .logo-full 과 같은 그림
LOGO = ('<svg viewBox="0 0 313 286" width="31" height="28" aria-hidden="true"><path d="M313 134L164.968 286H35L189.03 134H313Z" fill="#DD0000"/>'
        '<path d="M164.519 0H287L128.954 147H0L164.519 0Z" fill="#000000"/></svg>')
CM_ICON = ('<svg viewBox="0 0 22 22" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
           '<path d="M4.5 4.5h13a2 2 0 0 1 2 2v7.5a2 2 0 0 1-2 2H10l-4 3.5v-3.5H4.5a2 2 0 0 1-2-2V6.5a2 2 0 0 1 2-2z"/><path d="M8.5 10.25h.01M13.5 10.25h.01" stroke-width="2"/></svg>')
# 서랍 메뉴 = 블로그 주요 메뉴 전체 (2026-11-12 Claude 정리, 2차: 하위가 오늘 · 지난 둘뿐인 곳은 타이틀 없이 —
# 메뉴 이름을 누르면 오늘 화면, `지난 …` 은 같은 줄 오른쪽 작은 글자. 타이틀은 하위 이름만으로 뜻이 안 통하는 묶음(테마)에만).
# 줄 = ("row", 이름, 목업 키, 지난 이름 또는 None) · 묶음 = ("group", 타이틀, [(이름, 목업 키)])
MENU = [
    ("row", "미국 증시 리포트", "us", "지난 리포트"),
    ("row", "한국 증시 리포트", "kr", "지난 리포트"),
    ("row", "미국 시가총액 상위 10 종목", "list_us", None),
    ("row", "한국 시가총액 상위 10 종목", "list_kr", None),
    ("row", "증시 전망", "forecast", None),
    ("row", "주요 인물 발언", "people", "지난 발언"),
    ("row", "방송 브리핑", "media", "지난 브리핑"),
    ("group", "테마", [("AI 투자 자금 방향", "th_ai"), ("연준 금리 인하 기대", "th_fed"), ("임원 기관 매매 동향", "th_ins")]),
]


def _slug_map():
    """블로그 종목 페이지 주소(slug) → 목업 파일. 목업이 있는 종목만."""
    import importlib.util
    out = {}
    for rel, mod, name_of in (("stock-radar", "universe.py", lambda s: s), ("kr-stocks", "universe_kr.py", lambda s: s.split(".")[0])):
        try:
            spec = importlib.util.spec_from_file_location("_mock_" + mod[:-3], os.path.join(BASE, rel, mod))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            for c in m.CANDIDATES:
                f = f"mock_{name_of(c[0])}.html"
                if os.path.isfile(os.path.join(BASE, rel, "output", f)):
                    out[c[2]] = f"{rel}/output/{f}"
        except Exception:  # noqa: BLE001
            continue
    try:   # ETF 페이지 /p/<티커|코드>-etf.html → stock-etf/output/mock_etf_<키>.html (2026-11-12)
        spec = importlib.util.spec_from_file_location("_mock_etf_universe", os.path.join(BASE, "etf_universe.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        for sym in m.US_SYMS + m.KR_SYMS:
            f = f"mock_etf_{m.key(sym)}.html"
            if os.path.isfile(os.path.join(BASE, "stock-etf", "output", f)):
                out[m.slug(sym)] = f"stock-etf/output/{f}"
    except Exception:  # noqa: BLE001
        pass
    return out


_THEME = {}


def theme_parts():
    """지금 저장소 index.html 의 테마 CSS · JS (수정 시각이 바뀌면 다시 읽음) — dk.write_mock 과 같은 방법으로 꺼낸다."""
    path = os.path.join(os.path.dirname(BASE), "index.html")
    try:
        mt = os.path.getmtime(path)
    except OSError:
        return None
    if _THEME.get("mt") != mt:
        idx = open(path, encoding="utf-8").read()
        css = re.search(r"<b:skin version='1.0'><!\[CDATA\[(.*?)\]\]></b:skin>", idx, re.S)
        js = re.search(r"//<!\[CDATA\[(.*?)//\]\]>", idx, re.S)
        _THEME.update(mt=mt, css=css.group(1) if css else None, js=js.group(1) if js else None)
    return _THEME


def fresh_theme(page):
    """목업은 그릴 때의 테마를 파일 안에 담는다(11-08 목업 = 11-08 테마). 여정 모드에서는 dk.write_mock 이 만든 글 보기 목업의
    테마 CSS · JS 를 지금 index.html 것으로 바꿔 끼운다 — 댓글 버튼 · 함께 보는 페이지 자리 등 최신 테마 기준."""
    t = theme_parts()
    if not t or not t["css"] or '<body class="item-view no-dashboard">' not in page:
        return page
    i = page.find("<style>"); j = page.find("</style>", i)
    if 0 <= i < j < page.lower().find("</head>"):
        page = page[:i + 7] + t["css"] + page[j:]
    if t["js"]:
        k = page.rfind("<script>"); e = page.find("</script>", k)
        if k > 0 and e > k and page.find("</body>", e) >= 0:
            page = page[:k + 8] + t["js"] + page[e:]
    return page


def journey_head():
    """상단 헤더 + 전체 메뉴(서랍) — <body> 바로 뒤에 넣는다."""
    rows = []
    for it in MENU:
        if it[0] == "row":
            _, name, k, past = it
            pa = f'<a class="jpast" data-jnone href="#">{html.escape(past)}</a>' if past else ""
            rows.append(f'<div class="jrow"><a class="jmain" data-jk="{k}" href="#">{html.escape(name)}</a>{pa}</div>')
        else:
            _, title, subs = it
            items = "".join(f'<a data-jk="{k}" href="#">{html.escape(n)}<span aria-hidden="true">›</span></a>' for n, k in subs)
            rows.append(f'<div class="jgrp"><div class="jgt">{html.escape(title)}</div>{items}</div>')
    return f"""
<header id="jhead"><a class="jlogo" data-jk="home" href="#">{LOGO_FULL}</a>
  <span class="jr"><a class="jflag" href="#"></a>
  <button class="jic" data-jsearch type="button" aria-label="검색"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg></button>
  <button class="jic" data-jmenu type="button" aria-label="전체 메뉴"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M3 6h18M3 12h18M3 18h18"/></svg></button></span></header>
<div id="jover" hidden></div>
<aside id="jdrawer" aria-label="전체 메뉴" hidden><div class="jdtop"><b>전체 메뉴</b><button class="jic" data-jclose type="button" aria-label="닫기"><svg viewBox="0 0 16 16" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M3 3l10 10M13 3L3 13"/></svg></button></div>
  <div class="jmk"><a data-jmk="us" href="#">미국 홈</a><a data-jmk="kr" href="#">한국 홈</a></div>{"".join(rows)}</aside>"""


def journey_bar(d, f):
    """하단 고정 메뉴 · 글 끝 정리 · 푸터 · 링크 잇기 스크립트 — </body> 앞에 넣는다."""
    od = os.path.join(BASE, "issue_store", "output")
    fore = {x[:-5].replace("mock_", "", 1): f"issue_store/output/{x}" for x in os.listdir(od)
            if x.startswith("mock_forecast-") and x.endswith(".html")} if os.path.isdir(od) else {}
    tabs = JTABS
    icons = {st: {**{k: [icon_svg(st, k, False), icon_svg(st, k, True)] for k, _ in JTABS},
                  "stock_v": [[icon_svg(st, "stock", False, sv=i), icon_svg(st, "stock", True, sv=i)] for i in range(len(STOCK_V))],
                  "people_v": [[icon_svg(st, "people", False, pv=i), icon_svg(st, "people", True, pv=i)] for i in range(len(PEOPLE_V))],
                  **{f"report_{m}": [icon_svg(st, "report", False, m), icon_svg(st, "report", True, m)] for m in ("us", "kr")}} for st, _, _ in ICON_STYLES}
    btns = "".join(f'<a data-jt="{k}" href="#"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" '
                   f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_ICON[k]}</svg><span>{t}</span></a>' for k, t in tabs)
    cfg = json.dumps({"pages": J_PAGES, "slugs": _slug_map(), "fore": fore, "dir": d, "file": f, "icons": icons}, ensure_ascii=False)
    footer = ('<footer class="site-footer"><details class="footer-disclaimer"><summary><span class="footer-title"><span class="brand-word">Newfact</span> 주식 리포트</span></summary>'
              '<p>해설 문장 일부는 AI 가 씁니다. 모든 정보는 참고용이며, 앞으로의 결과는 지난 기록과 다를 수 있습니다.</p></details>'
              '<nav class="footer-links" aria-label="사이트 안내"><a href="/p/about.html">소개</a>·<a class="fl-privacy" href="/p/privacy.html">개인정보처리방침</a>·<a href="/p/contact.html">문의</a></nav>'   # 테마와 같은 링크 줄 (2026-11-21)
              '<p class="footer-copy">© 2026 <span class="brand-word">Newfact</span>. All rights reserved.</p></footer>')
    bar_css_esc = bar_css()
    return f"""
{footer}
<style>
header.navbar, .header-bar {{display:none !important}}   /* 홈 목업의 옛 헤더 — 여정에서는 아래 헤더 하나로 */
#jhead{{display:flex;align-items:center;justify-content:space-between;height:56px;padding:0 6px 0 16px;background:#fff;border-bottom:1px solid #E2E8F0;box-sizing:border-box}}
#jhead .jlogo{{display:inline-flex;align-items:center;gap:8px;color:#111;text-decoration:none;font-size:20px;letter-spacing:-.3px}}
#jhead .jr{{display:inline-flex;align-items:center;gap:2px}}
.jflag{{display:inline-flex;align-items:center;height:32px;padding:0 10px;margin-right:4px;border:1px solid #E2E8F0;border-radius:16px;color:#111;text-decoration:none;font-size:14px;line-height:20px}}
.jic{{display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px;border:0;background:none;color:#111;cursor:pointer;padding:0}}
#jover{{position:fixed;inset:0;z-index:58;background:rgba(15,23,42,.35)}}
#jdrawer{{position:fixed;top:0;right:0;bottom:0;z-index:60;width:min(320px,86vw);overflow-y:auto;background:#fff;box-shadow:-8px 0 30px rgba(15,23,42,.18);padding:0 0 24px}}
#jover[hidden],#jdrawer[hidden]{{display:none}}
.jdtop{{display:flex;align-items:center;justify-content:space-between;height:56px;padding:0 6px 0 20px;border-bottom:1px solid #E2E8F0;font-size:16px}}
.jmk{{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:14px 20px}}
.jmk a{{display:flex;align-items:center;justify-content:center;height:40px;border:1px solid #E2E8F0;border-radius:8px;color:#111;text-decoration:none;font-size:15px}}
.jmk a.on{{border-color:#111;font-weight:700}}
.jrow{{display:flex;align-items:stretch;border-top:1px solid #E2E8F0}}
.jrow .jmain{{flex:1 1 auto;display:flex;align-items:center;min-height:52px;padding:0 12px 0 20px;color:#111;text-decoration:none;font-size:16px;line-height:24px;font-weight:600}}
.jrow .jpast{{flex:none;display:flex;align-items:center;padding:0 20px 0 12px;color:#6B7280;text-decoration:none;font-size:13px;line-height:18px}}
.jrow a:active{{background:#F1F5F9}} .jrow .jmain.on, .jgrp a.on{{background:#F8FAFC;box-shadow:inset 3px 0 0 #111;font-weight:700}}   /* 지금 보는 메뉴 — 빨강은 ▲상승과 겹쳐 안 씀 */
.jgrp{{padding:6px 0 8px;border-top:1px solid #E2E8F0}}
.jgt{{padding:12px 20px 4px;font-size:16px;line-height:24px;font-weight:700;color:#111}}
.jgrp a{{display:flex;align-items:center;justify-content:space-between;min-height:44px;padding:0 20px 0 32px;color:#333;text-decoration:none;font-size:15px;line-height:22px}}
.jgrp a span{{color:#9CA3AF}} .jgrp a[data-jnone]{{color:#6B7280}} .jgrp a:active{{background:#F1F5F9}} .jgrp a.on{{color:#111;font-weight:700}}
{bar_css_esc}
body{{padding-bottom:calc({BAR_H + BAR_PAD}px + env(safe-area-inset-bottom)) !important}}
/* 글 끝 순서 (같은 날 사용자 4차): 본문 → 함께 보는 페이지 → [댓글 · TOP] → 푸터. 버튼 줄 위아래 구분선 없음 */
.post-shell .post-nav, .post-shell.ends-text .post-nav{{border-top:0 !important;border-bottom:0 !important;padding-top:0 !important;padding-bottom:0 !important;margin-top:24px !important}}
.post-shell > [data-related].is-moved{{margin-top:40px !important}}
.post-nav .post-nav-list{{display:none !important}}   /* 검은 `목록` · `홈으로` 버튼 뺌 — 지난 리포트는 서랍 메뉴 하위 칸, 홈은 하단 메뉴 */
#jtoast{{position:fixed;left:50%;bottom:{BAR_H + BAR_PAD + 20}px;transform:translateX(-50%);z-index:10001;padding:10px 16px;border-radius:8px;background:#111;color:#fff;font-size:13px;line-height:18px;white-space:nowrap;opacity:0;transition:opacity .2s;pointer-events:none}}
#jmock{{display:block;padding:18px 16px 26px;text-align:center;font:13px/18px -apple-system,'Apple SD Gothic Neo',sans-serif;color:#8a919c}}
#jmock a{{color:#8a919c}}
</style>
<div id="jmock">사용자 여정 테스트 · <a href="/">목업 목록으로</a></div>
<nav id="jbar" data-style="A" aria-label="주요 페이지">{btns}</nav><div id="jtoast"></div>
<script>
(function () {{
  var ST_PICK = {ST_PICK}, PP_PICK = {PP_PICK};
  var C = {cfg}, J = '{J}', here = C.dir + '/output/' + C.file, P = C.pages;
  var mk = sessionStorage.getItem('jMarket') || 'kr';   // 지금 보는 나라 — 홈 · 증시 리포트 · 종목 칸이 따라간다
  if (/kr-stocks|kr-market-report|mock_home_kr/.test(here)) mk = 'kr';
  if (/stock-radar|daily-report|mock_home_us/.test(here)) mk = 'us';
  try {{ sessionStorage.setItem('jMarket', mk); }} catch (e) {{}}
  var tab = {{home: P['home_' + mk], report: P[mk], stock: P['list_' + mk], forecast: P.forecast, people: P.people}};
  var cur = /home-split/.test(here) ? 'home' : /daily-report|kr-market-report/.test(here) ? 'report' : /stock-radar|kr-stocks/.test(here) ? 'stock'
          : /issue_store/.test(here) ? 'forecast' : /people-radar/.test(here) ? 'people' : '';
  function go(key) {{ return J + (P[key] || key); }}
  var ic = (location.search.match(/[?&]icon=([A-H])/) || [])[1];   // 아이콘 스타일 — 비교 화면에서 고른 것을 이 탭 동안 기억
  if (ic) {{ try {{ sessionStorage.setItem('jIcon2', ic); }} catch (e) {{}} }}
  try {{ ic = ic || sessionStorage.getItem('jIcon2'); }} catch (e) {{}}
  ic = ic || 'B';   // 정한 스타일 = B 굵은 선 (2026-11-12 사용자)
  document.getElementById('jbar').setAttribute('data-style', ic);
  var onv = (location.search.match(/[?&]on=([1-7])/) || [])[1];   // 선택한 칸 표시 시안
  if (onv) {{ try {{ sessionStorage.setItem('jOn', onv); }} catch (e) {{}} }}
  try {{ onv = onv || sessionStorage.getItem('jOn'); }} catch (e) {{}}
  document.getElementById('jbar').setAttribute('data-on', onv || '{ON_PICK}');
  function pick(name, re, def) {{   // 종목 · 인물 시안 번호 — 주소에 있으면 기억, 없으면 기억한 것
    var v = (location.search.match(re) || [])[1];
    if (v) {{ try {{ sessionStorage.setItem(name, v); }} catch (e) {{}} }}
    try {{ v = v || sessionStorage.getItem(name); }} catch (e) {{}}
    return +(v || def);
  }}
  var stv = pick('jSt2', /[?&]st=(\\d+)/, ST_PICK), ppv = pick('jPp2', /[?&]pp=(\\d+)/, PP_PICK);   // 정한 시안 = 종목 세로 막대 · 인물 마이크
  document.querySelectorAll('#jbar a').forEach(function (a) {{
    var k = a.dataset.jt, on = k === cur, svg = a.querySelector('.ji') || a.querySelector('svg'), ics = C.icons[ic] || C.icons.A;
    var set = k === 'report' ? ics['report_' + mk] : k === 'stock' && ics.stock_v ? ics.stock_v[stv] || ics.stock : k === 'people' && ics.people_v ? ics.people_v[ppv] || ics.people : ics[k];
    var sv = set[on ? 1 : 0];
    if (svg) svg.remove();
    if (sv) a.insertAdjacentHTML('afterbegin', sv);
    a.href = J + tab[k]; if (on) a.className = 'on';
  }});
  // 헤더 — 로고 = 지금 나라 홈, 국기 스위치 = 다른 나라 홈
  document.querySelectorAll('[data-jk]').forEach(function (a) {{ var k = a.dataset.jk; a.href = k === 'home' ? J + P['home_' + mk] : go(k); if (go(k) === location.pathname) a.classList.add('on'); }});
  var other = mk === 'kr' ? 'us' : 'kr', fl = document.querySelector('.jflag');
  fl.textContent = other === 'kr' ? '한국' : '미국'; fl.href = J + P['home_' + other];
  fl.addEventListener('click', function () {{ try {{ sessionStorage.setItem('jMarket', other); }} catch (e) {{}} }});
  document.querySelectorAll('[data-jmk]').forEach(function (a) {{
    a.href = J + P['home_' + a.dataset.jmk]; if (a.dataset.jmk === mk) a.className = 'on';
    a.addEventListener('click', function () {{ try {{ sessionStorage.setItem('jMarket', a.dataset.jmk); }} catch (e) {{}} }});
  }});
  var ov = document.getElementById('jover'), dr = document.getElementById('jdrawer');
  function menu(open) {{ ov.hidden = dr.hidden = !open; document.body.style.overflow = open ? 'hidden' : ''; }}
  document.querySelector('[data-jmenu]').addEventListener('click', function () {{ menu(true); }});
  document.querySelector('[data-jclose]').addEventListener('click', function () {{ menu(false); }});
  ov.addEventListener('click', function () {{ menu(false); }});
  function toast(t) {{ var e = document.getElementById('jtoast'); e.textContent = t; e.style.opacity = 1; clearTimeout(e._t); e._t = setTimeout(function () {{ e.style.opacity = 0; }}, 1600); }}
  document.querySelectorAll('[data-jnone]').forEach(function (a) {{ a.addEventListener('click', function (e) {{ e.preventDefault(); toast('지난 글 목록 화면 (목업 없음)'); }}); }});
  document.querySelector('[data-jsearch]').addEventListener('click', function () {{ toast('검색 (목업에서는 열지 않음)'); }});
  // 글 끝 — 함께 보는 페이지(테마가 버튼 줄 아래로 옮겨 둔 것) 뒤로 버튼 줄 · 댓글 칸을 옮긴다
  document.querySelectorAll('.post-shell').forEach(function (sh) {{
    var nav = sh.querySelector('.post-nav'), rel = sh.querySelectorAll(':scope > [data-related]');
    if (!nav || !rel.length) return;
    var last = rel[rel.length - 1], cm = sh.querySelector(':scope > .comments');
    last.parentNode.insertBefore(nav, last.nextSibling);
    if (cm) nav.parentNode.insertBefore(cm, nav.nextSibling);
  }});
  // [댓글 · TOP] 줄. 목업 껍데기엔 댓글 칸이 없어 버튼만 흉내
  document.querySelectorAll('.post-nav').forEach(function (n) {{
    if (n.querySelector('.post-nav-cm')) return;
    var b = document.createElement('button'); b.type = 'button'; b.className = 'post-nav-cm'; b.innerHTML = '{CM_ICON}<span class="cm-label">댓글</span>';
    b.addEventListener('click', function () {{ toast('댓글 열림 (목업에서는 흉내만)'); }});
    n.insertBefore(b, n.firstChild);
  }});
  function map(href) {{   // 블로그 주소 → 목업 주소. null = 바깥 링크(그대로), '' = 목업 없음
    var u; try {{ u = new URL(href, location.href); }} catch (e) {{ return null; }}
    var blog = u.host === 'www.newfact.app' || u.host === 'alpha-scope.blogspot.com';   // 2026-11-21 새 도메인
    if (!blog && u.host !== location.host) return null;
    var p = decodeURIComponent(u.pathname);
    if (!blog && p.indexOf(J) === 0) return null;   // 이미 여정 안
    var m;
    if (p === '/' || p === '') return P['home_' + mk];
    if (p === '/p/korea.html') return P.home_kr;
    if ((m = p.match(/^\\/p\\/(.+-stock)\\.html$/))) return C.slugs[m[1]] || '';
    if ((m = p.match(/^\\/p\\/(.+-etf)\\.html$/))) return C.slugs[m[1]] || '';
    if (p === '/p/us-market-cap-top10.html') return P.list_us;
    if (p === '/p/kr-market-cap-top10.html') return P.list_kr;
    if (p === '/p/forecast-list.html') return P.forecast;
    if ((m = p.match(/^\\/p\\/(forecast-.+)\\.html$/))) return C.fore[m[1]] || P.forecast;
    if ((m = p.match(/^\\/p\\/theme-(.+)\\.html$/))) return {{'ai-capex': P.th_ai, 'fed-rate-cut-expectations': P.th_fed, 'insider-trading': P.th_ins}}[m[1]] || '';
    if (p.indexOf('/search/label/') === 0) {{
      if (/인물/.test(p)) return P.people; if (/한국/.test(p)) return P.kr; if (/데일리/.test(p)) return P.us; if (/미디어/.test(p)) return P.media; return '';
    }}
    if (/^\\/20\\d\\d\\//.test(p)) return /remarks|people/.test(p) ? P.people : /media/.test(p) ? P.media : /kr|korea/.test(p) ? P.kr : P.us;
    return blog ? '' : null;
  }}
  document.addEventListener('click', function (ev) {{
    var el = ev.target.closest && ev.target.closest('a[href],[data-href]');
    if (!el || el.closest('#jbar') || el.closest('#jmock') || el.closest('#jhead') || el.closest('#jdrawer')) return;
    if (el.classList.contains('pr-back')) {{   // 위쪽 뒤로 가기 = 방금 보던 화면, 없으면 홈 (인물 화면이 열려 있으면 테마가 맡는다)
      if (el.onclick) return;
      ev.preventDefault(); ev.stopPropagation();
      if (history.length > 1) history.back(); else location.href = J + P['home_' + mk];
      return;
    }}
    var raw = el.getAttribute('href') || el.getAttribute('data-href') || '';
    if (!raw || raw.charAt(0) === '#') return;
    var to = map(raw);
    if (to === null) return;
    ev.preventDefault(); ev.stopPropagation();
    if (to === '') {{ toast('목업에 없는 페이지입니다'); return; }}
    var hash = ''; try {{ hash = new URL(raw, location.href).hash; }} catch (e) {{}}
    location.href = J + to + hash;
  }}, true);
}})();
</script>"""


_KEY = {"mt": 0, "v": ""}


def fill_key(page):
    """목업 파일의 키 자리표시(__NF_FIREBASE_KEY__ · 옛 MOCK-API-KEY)를 테마 index.html 의 Firebase 웹 키로 — 파일에는 키를 두지 않는다 (12-03)."""
    if "__NF_FIREBASE_KEY__" not in page and "MOCK-API-KEY" not in page:
        return page
    theme = os.path.join(ROOT, "index.html")
    try:
        mt = os.path.getmtime(theme)
        if mt != _KEY["mt"]:
            m = re.search(r"AIza[0-9A-Za-z_\-]{35}", open(theme, encoding="utf-8").read())
            _KEY.update(mt=mt, v=m.group(0) if m else "")
    except OSError:
        return page
    return page.replace("__NF_FIREBASE_KEY__", _KEY["v"]).replace("MOCK-API-KEY", _KEY["v"]) if _KEY["v"] else page


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")   # 목업을 고친 뒤 새로고침하면 바로 보이게
        super().end_headers()

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == "/purge":
            purge_now()
            self.send_response(204)
            self.end_headers()
            return
        if u.path not in ("/star", "/archive", "/week"):
            self.send_error(404)
            return
        key = u.path[1:]
        q = dict(x.split("=", 1) for x in u.query.split("&") if "=" in x)
        k = unquote(q.get("k", ""))
        with _lock:
            p = load_prefs()
            if key == "week":
                keep_week(p, k, q.get("on") != "0")
            else:
                p[key] = [x for x in p[key] if x != k] if k in p[key] else p[key] + [k]
            if key == "archive" and k not in p[key]:   # 휴지통에서 복원하면 이유 메모도 지움
                p["trash_note"].pop(k, None)
            save_prefs(p)
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        journey = path.startswith("/j/")   # 사용자 여정 테스트 — 같은 파일 + 하단 메뉴 · 링크 잇기
        if journey:
            path = path[2:]
        if path == "/icons":
            body = icons_page().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path in ("/", "/index.html", "/archive", "/week"):
            body = index_page({"/archive": "trash", "/week": "week"}.get(path, "main")).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        seg = path.strip("/").split("/")
        if len(seg) < 3 or seg[1] != "output" or ".." in seg:   # output 폴더 안만
            self.send_error(404)
            return
        fp = os.path.join(BASE, *seg)
        if f"{seg[0]}/{seg[-1]}" in PINNED and seg[0] == "asset-catalog":   # 그림 자산 대장 = 새 그림이 있으면 열 때 다시 만든다(asset_catalog --if-stale)
            py = os.path.join(BASE, "..", ".venv", "Scripts", "pythonw.exe") if IS_WIN else os.path.join(BASE, "..", ".venv", "bin", "python")
            try:
                subprocess.run([py if os.path.exists(py) else sys.executable, os.path.join(BASE, "asset_catalog.py"), "--if-stale", "--no-md"], timeout=120, capture_output=True, **NOWIN)
            except Exception as e:   # noqa: BLE001
                print(f"[자산 대장] 다시 만들기 실패 — 있는 파일로: {e}", flush=True)
        if f"{seg[0]}/{seg[-1]}" in PINNED and seg[0] == "design-samples":   # 그래프 모음 = 열 때 지금 목업 결과에서 다시 모은다(build_graphs --all, 4초쯤)
            try:
                subprocess.run([sys.executable, os.path.join(BASE, "design-samples", "build_graphs.py"), "--all"], timeout=120, capture_output=True, **NOWIN)
            except Exception as e:   # noqa: BLE001
                print(f"[그래프 모음] 다시 만들기 실패 — 있는 파일로: {e}", flush=True)
        if len(seg) == 3 and fp.endswith(".html") and os.path.isfile(fp):
            with open(fp, encoding="utf-8", errors="replace") as fh:
                page = fh.read()
            page = fill_key(page)
            if journey:
                page = fresh_theme(page)
            if "AS Num" not in page:   # 옛 · 단독 목업도 숫자 = Inter
                h = page.lower().find("</head>")
                css = num_font_css()
                page = page[:h] + css + page[h:] if h >= 0 else css + page
            i = page.lower().rfind("</body>")
            extra = journey_bar(seg[0], seg[2]) if journey else BACK_BAR
            page = page[:i] + extra + page[i:] if i >= 0 else page + extra
            if journey:   # 상단 헤더 · 서랍 = <body …> 바로 뒤
                m = re.search(r"<body[^>]*>", page, re.I)
                page = page[:m.end()] + journey_head() + page[m.end():] if m else journey_head() + page
            body = page.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if journey:   # 그림 등 딸린 파일 — /j 를 뗀 주소로
            self.path = path
        super().do_GET()

    def log_message(self, *a):
        pass


def mark_new(pats, note):
    """--new 패턴… --note 메모 — Claude 가 만들거나 고친 목업의 고친 기록. 서버가 꺼져 있어도 기록만 남긴다."""
    from fnmatch import fnmatch
    import time
    keys = [f"{d}/{f}" for d, f, _ in mockups()]
    hit = [k for k in keys if any(fnmatch(k, x) for x in pats)]
    with _lock:
        p = load_prefs()
        for k in hit:
            p["changed"][k] = {"t": time.time(), "note": note}   # 열어도 남는 고친 기록 — 첫 화면(최근 7일) 판정 (2026-11-22)
        save_prefs(p)
    print(f"고친 기록 {len(hit)}개: " + ", ".join(hit) if hit else f"맞는 목업 없음: {pats}")


def mark_trash(pats, note):
    """--trash 패턴… --note 이유 — 확정돼 안 볼 시안을 휴지통으로. 파일은 그대로, 휴지통에서 복원."""
    from fnmatch import fnmatch
    keys = [f"{d}/{f}" for d, f, _ in mockups()]
    hit = [k for k in keys if any(fnmatch(k, x) for x in pats)]
    with _lock:
        p = load_prefs()
        p["archive"] += [k for k in hit if k not in p["archive"]]
        for k in hit:
            if note:
                p["trash_note"][k] = note
            p["new"].pop(k, None)
        save_prefs(p)
    print(f"휴지통 {len(hit)}개: " + ", ".join(hit) if hit else f"맞는 목업 없음: {pats}")


def keep_week(p, k, on=True):
    """기록 p 에서 목업 하나를 `보관 중인 목업` 으로(on) · 다시 진행 중으로(off) — --week 와 목록의 보관 버튼이 함께 쓴다."""
    import time
    if on:
        p["week"][k] = time.time()
        p["new"].pop(k, None)
    else:
        p["week"].pop(k, None)


def mark_week(pats):
    """--week 패턴… — 발행 예정(PLAN)에 남긴 목업을 `보관 중인 목업` 으로. 다시 고치면 첫 화면으로 돌아온다."""
    from fnmatch import fnmatch
    keys = [f"{d}/{f}" for d, f, _ in mockups()]
    hit = [k for k in keys if any(fnmatch(k, x) for x in pats)]
    with _lock:
        p = load_prefs()
        for k in hit:
            keep_week(p, k)
        save_prefs(p)
    print(f"보관 중인 목업으로 {len(hit)}개: " + ", ".join(hit) if hit else f"맞는 목업 없음: {pats}")


def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "?"


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="replace")   # cp949 창에서 — · ← 같은 글자로 멈추지 않게
    except (AttributeError, ValueError):
        pass
    if "--new" in sys.argv:
        a = sys.argv[sys.argv.index("--new") + 1:]
        note = a[a.index("--note") + 1] if "--note" in a else ""
        mark_new([x for x in (a[:a.index("--note")] if "--note" in a else a)], note)
        sync_now()
        sys.exit(0)
    if "--week" in sys.argv:
        mark_week(sys.argv[sys.argv.index("--week") + 1:])
        sync_now()
        sys.exit(0)
    if "--trash" in sys.argv:
        a = sys.argv[sys.argv.index("--trash") + 1:]
        note = a[a.index("--note") + 1] if "--note" in a else ""
        mark_trash([x for x in (a[:a.index("--note")] if "--note" in a else a)], note)
        sync_now()
        sys.exit(0)
    try:   # scutil = Mac 전용 — 윈도우에서는 부르지 않는다
        host = "" if IS_WIN else subprocess.run(["scutil", "--get", "LocalHostName"], capture_output=True, text=True).stdout.strip()
    except OSError:
        host = ""
    print("목업 목록:")
    if host:
        print(f"  http://{host}.local:{PORT}/   ← 즐겨찾기 추천 (와이파이 IP 가 바뀌어도 그대로)")
    print(f"  http://{lan_ip()}:{PORT}/" if HOST == "0.0.0.0" else f"  http://localhost:{PORT}/   (이 PC 안에서만)")
    print(f"목업 기록: {MINE if SYNC else PREFS}" + (" — 켤 때 · 10분마다 다른 PC 기록 받기, 누르면 3초 뒤 올리기 · 끌 때 올리기" if SYNC else ""))
    print("끄기: Ctrl+C", flush=True)
    if SYNC:
        _migrate()
        threading.Thread(target=sync_loop, daemon=True).start()
    else:
        threading.Thread(target=lambda: (check_repo(), print_warnings()), daemon=True).start()
    try:
        ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        if SYNC:
            if _sync_timer[0]:
                _sync_timer[0].cancel()
            print("끄기 전에 목업 기록 올리는 중…", flush=True)
            _sync_lock.acquire(timeout=60)   # 돌고 있던 받기 · 올리기가 끝나길 기다린 뒤
            _sync_lock.release()
            sync_now()
            print(f"[목업 기록] 올리기 실패 — 다음에 켤 때 올립니다" if _SYNC_ERR["msg"] else "[목업 기록] 올림", flush=True)
