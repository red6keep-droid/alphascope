# 엔비디아 데일리 리포트 — 코드

기획서: [`doc/보관/기획/엔비디아-리포트-기획.md`](../../doc/보관/기획/엔비디아-리포트-기획.md) · 이벤트 정의: [`doc/보관/기획/엔비디아-리포트-이벤트-정의.md`](../../doc/보관/기획/엔비디아-리포트-이벤트-정의.md)

NVDA 한 종목의 **사실 추적** 리포트다. 매수·매도 신호를 만들지 않는다. 숫자는 파이썬이 계산하고 Gemini는 문서 분류와 (⑤단계부터) 문장만 맡는다.

## 상태

- **과열 지표 카드 (2026-10-11, 사용자: "구현해줘").** `judge.overheat` — RSI14 ≥ 80 · 200일 평균 +40% · 20일 +25% 중 해당 조건(meta `overheat`로 진입일 판정 → 이벤트), 글 머리 넷째 상태 카드(해당일만), 조건별 10년 진입일 통계(`history_stats.json`의 rsi80·ma200_40·ret20_25). 구간 지시 없음 — 빈도만.
- **볼린저 밴드 카드 · 공포·탐욕 지수 · 조건부 통계 (2026-10-11, 사용자; **2026-10-17 10년 → 상장 이후 전체 기간(엔비디아 1999년~)으로 변경** — `history_stats.py` 가 30년 저장소를 읽고, 카드 문구는 파일의 from 에서 "1999년 이후" 를 읽는다).** `judge.bollinger` — 20일 ± 2σ, %B, 하단·상단 도달·연속 일수, 진입일 이벤트(`bollinger_events`); 글 머리 셋째 상태 카드는 닿은 날만. `history_stats.py` → `static/history_stats.json`(NVDA 10년 진입일 통계, 1년에 한 번 갱신) — 카드 글머리표에 n·상승 비율·아무 날 비율. `collect_fng.py` CNN Fear & Greed → `daily_state.fng_score/rating` → 시장 국면 글머리표. "이익 실현 구간"은 10년 통계로 답했다(README 아래 표 참고 없음 — 기획서 7절 볼린저 행): RSI≥80 n=17 20일 뒤 상승 47%(아무 날 66%) 정도가 유일한 약한 신호, 표본이 작아 구간으로 쓰지 않는다.
- **발언자 라벨 (2026-10-11, 사용자: "추가해").** 분류 프롬프트에 `speaker`(ceo · nvidia_exec · government · customer_partner · none) → `items.ai_speaker` → 이벤트 `speaker` → 뉴스 알약 세 번째(`SPEAKER_KO`). 이미 분류된 문서에는 없고 새 분류부터. 기획서 4-A.
- **N 라벨 (2026-10-11, 사용자).** `judge.occasional_values` → meta `new_values`와 비교 → `analysis.new_flags`(키 목록) → `render_html._new()`가 구분명 옆에 빨강 외곽선 `N`. 대상은 가끔 바뀌는 칸만(가이드라인 5절), 바뀐 그날만. 첫 실행은 이전 묶음이 없어 N이 없다. `output/mock_tabs.html`은 탭 시안 미리보기(머리 CSS·탭 JS는 그 파일에만 있음) — `python render_html.py --mock-tabs`로 본문만 갈아 끼운다.
- **반도체 자금 방향 (2026-10-11, 사용자 승인).** `judge.sector_flow` — SMH 20일 수익률 − S&P 500(%p)로 모이는 중 / 빠져나가는 중 / 뚜렷하지 않음. 섹터 ETF 11개(`SECTOR_ETFS`, 일봉만 `EXTRA_BAR_SYMBOLS`)를 같은 창에서 비교해 앞선·뒤처진 섹터 둘씩 이름으로. SMH 발행주식수 5일 변화가 반대면 뚜렷하지 않음. 글 머리 C 카드 한 줄 + ⓘ 쉬운 설명(`render_html.sector_flow_text`), 상태 전환일만 이벤트(meta `sector_flow`). 기획서 6·7절.
- **스마트 머니 흔적 세 가지 (2026-10-11, 사용자: "시작해").** ① `collect_edgar` SC 13D/13G(/A) → `items.kind=13dg`, 제목 "대량 보유 신고 SC 13G — 보고자 n% (단순 투자)", 13D만 강조(`parse_13dg`: XML 태그 또는 표지 정규식). NVDA는 2024-11 이후 신고가 없어 당분간 조용하다. ② `collect_finra.py` FINRA Reg SHO 일별 파일 → `daily_state.finra_short_ratio`(장외 보고분만), 20일 평균 대비 ±10%p 이벤트, 상태판 수급 칸 둘. ③ SMH·SOXX 발행주식수를 yfinance `info.sharesOutstanding`으로 매일 저장, 5일 ±2% 이벤트. 전부 사실 문장 — "스마트 머니" 판단 문구는 쓰지 않는다. 기획서 6·7절.
- **긍정·부정 요인 구획 — 만들었다가 뺐다 (2026-10-11, 사용자: 뉴스와 중복).** 참조 앱(Stock-Insight-Pro-0424 `generateAIReport`)의 Positive Catalysts / Risk Factors, AI 목표가·등급·결론 문장·손절가·상승 확률은 가져오지 않는다.
- **시장 국면·반도체 자금은 상태 카드 (2026-10-11 사용자: "별도 카드로 분리하고 이유도 카드에 포함").** `render_html.sec_state_cards` — 머리 C 카드 아래 D 카드 둘, 첫 줄 구분명·상태, 아래 ⓘ 이유(`regime_text`·`sector_flow_text`). N 라벨은 `NEW_PILL`(10px 흰 글자·`#B91C1C` 바탕).
- **평균 등급 (2026-10-11, 사용자: 네이버 컨센서스 4.32/5가 뭐냐 → 같은 것을 한 줄로).** 목표가 아코디언 안, 등급 막대 아래 `평균 등급 (강매수 5 · 강매도 1)  4.1 / 5` — yfinance rating_counts 가중 평균. 리포트의 판단이 아니라 애널리스트 의견의 평균 (`render_html.sec_targets`).
- **시장 국면 (2026-10-11, 사용자 승인: "매수, 매도, 비중 조절, 관망 이런 말은 쓰지 마").** `judge.market_regime` — SPY 종가로 52주 고점 대비·200일 평균·VIX(`^VIX` 일봉, `EXTRA_BAR_SYMBOLS`)·연속 등락일을 계산해 상승 추세 · 단기 조정 · 조정장 · 불안 국면 넷 중 하나. 글 머리 C 카드 마지막 줄 + 카드 아래 ⓘ 규칙, 전 거래일과 달라진 날만 이벤트(meta `market_regime`). 참조 앱(Stock-Insight-Pro)의 "보수 관망 권장·권장 비중 46%" 같은 지시문·비중 숫자는 넣지 않았다 — 기획서 6·7절. 데일리 브리핑에는 점수형 "시장 상태(Risk-On/Off)"가 이미 있어 따로 붙이지 않았다(정의 통일은 열린 질문).
- **용어 쉬운 한국어 (2026-10-11, 사용자: Stock-Insight-Pro의 "어려운 영어 용어를 쓰지 않는다" 원칙 참고 → 상단 가이드 블록은 두지 않기로).** 구분명·소제목을 한국어로(`render_report.LABEL_KO`·`GROUP_KO`·`KIND_KO`, `judge.checklist`, `collect_edgar` 제목: 내재변동성·변동성 순위·실적 발표 예상 변동폭·주당순이익·주가수익비율·임원 거래 공시·사전 매도 계획·회사 전망…), 기준은 구분명 괄호에, 묶음 설명은 카드 아래 ⓘ 한 줄(`render_html.GROUP_NOTE`). 긴 설명은 블로그 고정 페이지 **리포트 읽는 법**(`static/reading_guide.html` → `publish.py --guide-page`, 주소 `config.GUIDE_URL`)에 모으고 글 꼬리에서 링크 아이콘으로 건다. 서술 프롬프트에도 약어 금지 줄 추가. 규칙은 디자인-가이드라인 3-4절.
- **① 아래 가격 그래프 (2026-10-11, 사용자: "표를 그래프로, 5·20·30일 누적 방향").** `chart_price.py`가 daily_bars로 30거래일 봉차트 + 5·20·60일선 + 볼린저 PNG를 만든다(graph-v1 앱의 색·구성을 따름: 상승 빨강·하락 파랑, 5일 주황·20일 보라·60일 파랑, 오른쪽 현재가 태그). 정적 그림이라 기간 버튼 대신 5·20거래일 전 세로선과 제목의 5·20·30일 변화율로 대신한다. 그림 글자는 영문(CI에 한글 폰트 없음), 한글 변화율 한 줄은 HTML에 — 홈 카드가 이 줄을 "오늘 한 줄" 아래에 같이 보여준다. 게시 경로는 daily-report 커버와 같다: 워크플로가 output/images/*.png를 gh-pages에 올리고 jsDelivr를 비운 뒤 `publish.py --publish`로 게시(그래서 main.py의 --publish는 워크플로에서 더 이상 쓰지 않는다). 다음 패널 후보: 거래량·RSI, 옵션(IV·P/C, 5일 쌓인 뒤), 추정치·목표가, 이벤트 영역별 누적.
- **홈 카드 (2026-10-11, 사용자: 블로그에서 안 보인다 → 2번).** 블로그 홈은 글 목록을 내지 않고 라벨 피드 카드만 그리므로 글이 발행돼도 보이지 않았다. `alphaflow-home.html`에 '엔비디아' 라벨 피드 카드 추가(① 오늘 한 줄 + ⑦ 오늘의 해석, ⑦이 없는 날은 ② 오늘 바뀐 것). h2의 ①②… 번호와 "(3건)" 괄호는 `sectionKey`로 떼고 찾는다. 테마는 `python build_theme.py` → index.html을 Blogger에 올려야 반영된다.

- **①단계 뼈대 완료 (2026-10-08).** Gemini 없이 수집 → 판정 → MD. 연속 실행 멱등.
- **②단계 문서 수집·분류 구현 완료 (2026-10-08).** 뉴스룸·블로그·CNBC·Google News·연방관보·CourtListener → 중복 제거 → Gemini 분류 → 보정 규칙.
  30일치 111건 분류, 검증 탈락 0, 이벤트 24건. **50건 수동 검증 48/50 = 96% (2026-10-10, 1차 Claude·최종 사용자)** — ng 2건(NVIDIA 자체 소비자 제품 가격 변경 → rel 2~3·new, 고객사 제품 출시 → rel 2)은 프롬프트 예시로 반영. rel 1의 novelty는 채점하지 않기로 함. `review_sample.py`에 Gemini가 본 `입력 요약` 열 추가.
- **③ 소송 부분 완료 (2026-10-10):** `cases_survey.py`(검토 표) → `cases_init.py`(`cases` 12행, watch 2 = 증권만) → `cases_watch.py`(매일: watch=1 도켓의 일정 명령문에서 심리·재판 날짜만 `calendar(COURT)`로, 판결·합의·기각 명령만 `items(court)` 이벤트). 사용자 지시: **단순하게 — 주가에 닿을 판결이 잡혀 있을 때만 미리 경고.** 법원 일정은 30일 창(`COURT_LOOKAHEAD_DAYS`). **법적 기사 모니터링 강화 완료 (2026-10-10, 아래 표). 트럼프 브리지 완료 (`trump_bridge.py`, 한 줄).** ③ 끝.
- **④ 점검표 완료 (2026-10-10):** `extract_quarterly.py` — SEC XBRL(매출·총마진·자사주) + 8-K 보도자료(데이터센터 매출·가이던스·non-GAAP 총마진) + 10-Q/10-K(중국 비중·10% 고객) 정규식. Gemini 없음. 최근 5분기 백필, 그 뒤엔 새 공시 날만. capex 가이던스·TSMC 월매출은 뺐다.
- **⑤ 렌더·Actions 완료 (2026-10-10):** `narrate.py`(⑦ 3문장 이내, 이벤트 0건이면 생략) · `render_html.py` · `publish.py`(dry-run 기본) · `state_io.py`(모든 테이블 JSONL) · `.github/workflows/nvda-report.yml`(22:45 UTC, `nvda-state`, `NVDA_PUBLISH` 게이트). **첫 수동 실행 성공(2026-10-10, run 38048054858, 487초) → `nvda-state` 시드 · `cases` 12행은 따로 심음 · main 머지 · 매일 22:45 UTC 스케줄 활성. **게시 켜짐 (2026-10-10, 테스트 라벨, `TEST_MODE=True`, 첫 글 https://alpha-scope.blogspot.com/2026/10/2026-10-10_01684406788.html).** 그림자 기간은 사용자 결정으로 생략.**

```
experiments/nvda-report/
├── main.py              # 실행 (일봉 → 캘린더 → 상태판 → EDGAR → 문서 → 중복 제거·분류 → 판정 → MD)
├── config.py            # 확정값·임계값 전부 (6절 임계값은 초안)
├── db.py                # SQLite 스키마 — items · daily_state · option_snapshots · calendar · cases · quarterly · monthly · filings_text · daily_bars · meta
├── indicators.py        # 기술 지표(RSI·이평·52주·거래량 배수) · 옵션 수식(BS 감마·GEX 근사·IV 보간)
├── collect_market.py    # yfinance — 일봉 5심볼 · 옵션 체인 스냅샷 · 추정치 · 애널리스트(items analyst) · 기관/공매도
├── collect_edgar.py     # SEC EDGAR — Form 4(XML 파싱, 10b5-1) · 8-K(Item) · 10-Q/10-K(URL) → items
├── collect_calendar.py  # FOMC(정적) · FRED(CPI·NFP·GDP·PCE) · 실적 12종목 · OPEX/INDEX(셋째 금요일) · static/events.json
├── collect_feeds.py     # RSS — 뉴스룸(releases.xml, 도메인으로 보도자료/블로그 분리) · 블로그 · CNBC 2종 · Google News q=Nvidia 7일
├── collect_regulatory.py# Federal Register(용어 3개, 브라우저 UA) · CourtListener(party:"NVIDIA" 도켓, 100초+)
├── dedupe.py            # 키워드 1차 필터(news만) · 제목 토큰 자카드 ≥ 0.6 중복 표시 (공식 소스가 대표)
├── classify_items.py    # Gemini 배치 분류(20건, 오래된 것부터) → ai_* · is_event. 검증 탈락 2회면 classify_failed
├── labels.py            # 결정적 보정 — 해설 매체·주가 기사 relevance 상한 1·repeat / 같은 사건 병합(사실 2-gram 자카드 ≥ 0.30)
├── review_sample.py     # 수동 검증 표본 50건 → output/review_sample.md
├── cases_survey.py      # ③ CourtListener suitNature 쿼리(증권·반독점·특허 1년) → output/cases_survey.md/.json 검토 표
├── cases_init.py        # ③ 검토 표 + MANUAL 덮어쓰기 → cases 테이블 (watch=1은 증권만)
├── cases_watch.py       # ③ watch=1 도켓 → 심리·재판 일정(calendar COURT, 30일 경고) · 판결·합의·기각 명령(items court 이벤트). Gemini 없음
├── trump_bridge.py      # ③ trump-state의 trump_analysis.json(raw URL, 실패 시 git show) → 그날 NVDA 발언 이벤트(강도 ≥ 5) 한 줄. robust 통계 있을 때만 괄호
├── extract_quarterly.py # ④ XBRL companyfacts + 8-K 보도자료(*pr.htm) + 10-Q/10-K 본문 → quarterly 테이블 (9지표). 정규식, Gemini 없음
├── narrate.py           # ⑤ ⑦ 오늘의 해석 — Gemini 3문장 이내, 금지어 검증, 이벤트 0건이면 건너뜀
├── chart_price.py       # ① 아래 가격 그래프 PNG (30거래일 봉·5/20/60일선·볼린저) → output/images, chart.json. 워크플로가 gh-pages로
├── render_html.py       # ⑤ nvda_analysis.json + narrative.json → Blogger 본문·미리보기 (trump-trend 시각 규칙)
├── publish.py           # ⑤ daily-report publish_blogger 재사용, 같은 제목이면 건너뜀. 기본 dry-run
├── report_title.py      # ⑤ 제목 '엔비디아 데일리 — YYYY년 M월 D일' · 라벨
├── state_io.py          # ⑤ 모든 테이블 ↔ output/state/<table>.jsonl (Actions 상태 브랜치용)
├── prompts/narrate.txt  # ⑤ 서술 규칙 (관찰 어법 · 평가어·인과·예측·매매 어휘 금지 · 60자)
├── judge.py             # 이벤트 판정 · 상태판 · 다가오는 것 · 점검표 · 기사 수 → output/nvda_analysis.json
├── render_report.py     # → output/nvda_report.md · title.txt
├── prompts/classify.txt # 영역 enum · 관련성 기준표 · 신규성 규칙 · 1차 행위 규칙
├── static/events.json   # GTC · Computex · CES (연 1회 수동 갱신, 추정일은 confirmed=false)
├── data/nvda.db         # gitignore
└── output/              # gitignore
```

## 실행

리포 루트의 `.env`에서 `FRED_API_KEY` · `GEMINI_API_KEY`(여러 키는 `;`) · `COURTLISTENER_TOKEN`을 읽는다.

```powershell
pip install -r experiments/nvda-report/requirements.txt

python experiments/nvda-report/main.py                  # 전체 (첫 실행 약 3분: 일봉 2y · EDGAR 90일 · 문서 30일 분류 6배치 · CourtListener 100초)
python experiments/nvda-report/main.py --skip-classify  # Gemini 없이 (수집·중복 제거·판정·렌더)
python experiments/nvda-report/main.py --skip-courts    # CourtListener 없이 (느리다)
python experiments/nvda-report/main.py --skip-options   # 옵션 체인 없이
python experiments/nvda-report/main.py --day 2026-10-06 # 특정 거래일 기준 판정·렌더
python experiments/nvda-report/review_sample.py         # 수동 검증 표본
python experiments/nvda-report/main.py --narrate --publish   # ⑦ 서술 + Blogger 실제 게시 (없으면 dry-run)
python experiments/nvda-report/main.py --import-state DIR --export-state DIR   # Actions: 상태 JSONL 불러오기/내보내기
python experiments/nvda-report/labels.py --verbose      # 보정·병합 결과 보기
```

결과: `output/nvda_report.md` (점검용 MD) · `output/nvda_analysis.json` (렌더·서술의 유일한 입력) · `output/narrative.json` · `output/nvda_report_body.html`(Blogger 본문) · `output/nvda_report.html`(미리보기) · `output/review_sample.md`.

## 설계에서 못 박은 것

### ①단계 (2026-10-08)

| 항목 | 결정 | 이유 |
| --- | --- | --- |
| 거시 캘린더 테이블 | trump-trend의 `macro_calendar`를 따로 두지 않고 `calendar` 한 테이블에 kind로 섞는다 | "다가오는 것"을 한 쿼리로 읽는다 |
| trump-trend 코드 재사용 | import 공유가 아니라 **복사·개조** (`collect_prices` → `collect_market.collect_bars`, `calendar_macro` → `collect_calendar`, `gemini_client` 복사) | 양쪽 다 `config`·`db` 모듈명을 써서 sys.path 공유가 충돌한다 |
| 기준 거래일 | NVDA 마지막 일봉 날짜. 제목 날짜는 실행일(KST) | KST 아침에 전날 뉴욕 장을 본다 |
| 공시·문서의 "오늘 바뀐 것" 범위 | `reported_on IS NULL`인 항목 중 **지난 리포트 날짜(meta `last_report_day`) 이후** 발행분. 첫 실행은 3일. 그보다 오래된 백필분은 `reported_on='backfill'` | 백필이 첫 리포트에 한꺼번에 뜨지 않게. 재실행은 `reported_on = day`로 멱등 |
| 상태값 조건의 발화 | IV 랭크 극단·30일 상향/하향 쏠림은 **들어간 날만** 이벤트 | 매일 같은 줄이 반복되는 것을 막는다 |
| Form 4 꼬리표 | 공개시장 매도·매수(S·P)에만 `[10b5-1 계획]`/`[계획 외]`. 세금 납부(F)·부여(A)·증여(G)는 거래 종류만 | 비매매 거래에 "계획 외"가 붙으면 오해 |
| Form 4 강조 | 계획 외 매도 · 매수 · 10% 보유자 | 기획 6절 |
| 옵션 만기 선택 | 가까운 4개 + 30일을 감싸는 둘 + 실적이 45일 안이면 실적 직후 만기 | 주간 만기만으로는 30일 IV를 보간할 수 없다 |
| 옵션 스냅샷 범위 | 현재가 ±30% 행사가만 저장, P/C 비율은 전체 체인으로 | 90일 보관 용량 |
| EPS 7일 변화 | yfinance `eps_trend`의 `7daysAgo` 열 | 이력 불필요. 매출 7일 변화는 우리 스냅샷(7일 뒤부터) |
| 선행 PER | 종가 ÷ yfinance `forwardEps`(12개월 선행) | "다음 4분기 합"은 yfinance가 2분기까지만 준다 |
| 실적일 | 미래 실적일은 매 실행 지우고 다시 넣는다. NVDA는 `Ticker.calendar` 우선 | 추정일 변경 대응. 미래 실적일은 `confirmed=0`("추정") |

### ②단계 (2026-10-08)

| 항목 | 결정 | 이유 |
| --- | --- | --- |
| 뉴스룸 피드 | `releases.xml` 하나만 쓰고 **링크 도메인으로 보도자료(newsroom)/블로그(blog)를 가른다.** 카테고리 피드(`cats/*.xml`)는 2021년에 멈춰 안 쓴다 | "All News" 피드가 둘을 섞어 준다 (20건 중 보도자료 2) |
| Reuters | 공식 RSS 대신 **Google News RSS `q=Nvidia when:7d`** (100건, 매체명은 `<source>`) | Reuters 피드 가용성 미확인. Google News가 로이터·FT·블룸버그를 다 덮는다 |
| 외부 기사 본문 | 저장하지 않는다. 제목·요약·링크만. Google News는 설명도 비운다(제목 반복) | 기획 원칙 |
| 연방관보 1차 필터 | SEC 자율규제 공지 제외 + **허용 기관(BIS·상무부·ITC·USTR·FTC·DOJ·OSTP·재무부) 또는 제목 키워드(semiconductor·export·China·tariff…)일 때만** 분류 | "Nvidia" 전문 검색이 HFC 배분·약가 모델까지 끌어온다 (21건 중 11건 무관) |
| CourtListener | `type=d` 도켓 검색, `filed_after` = 지난 확인일, 타임아웃 180초, 429·타임아웃이면 그 실행은 건너뜀 | 검색 한 번에 100초 (2026-10-08). 도켓별 신규 문서 추적은 ③ |
| 분류 순서 | **오래된 것부터** | 최신부터 하면 원보도가 나중 기사의 "repeat"로 밀린다 (확인됨) |
| 신규성 두 겹 | Gemini `recent_facts`(저장된 7일치) + 프롬프트의 같은 배치 규칙 + **`labels.dedupe_facts`**(같은 영역·±2일 이벤트의 사실 문장 글자 2-gram 자카드 ≥ 0.30 → repeat) | 같은 배치의 형제 기사는 Gemini가 서로 모른다 — 밀수 체포 5건이 전부 "new"였다 |
| 해설·주가 기사 상한 | `labels.adjust` — Motley Fool·TIKR·Seeking Alpha 등 매체, "Why/What/Prediction/Should you…" 제목, 신고가·시총·CEO 자산 제목(행위 단어 없을 때) → relevance ≤ 1 · repeat. Yahoo Finance는 전재가 많아 제외 | 첫 분류에서 논평이 relevance 2~3·new로 올라와 ②가 18건이었다 → 11건 |
| Form 4·8-K·애널리스트 | Gemini를 거치지 않는다 (수집 시 `analyzed_at` 채움) | 구조화 공시 |
| 기사 수 지표 | 기준일 기사 수(repeat·중복 포함, 키워드 탈락 제외) ÷ 직전 7일 하루 평균 ≥ 2 **and** ≥ 5건 → 이벤트 | #48 헤드라인 톤 |

### ③단계 (2026-10-10)

| 항목 | 결정 | 이유 |
| --- | --- | --- |
| 추적 범위 | `cases_survey.py`가 suitNature 쿼리 3개(증권·반독점 전부, 특허 1년)로 433건 중 59건만 받는다. 저장은 미종결 12건, **watch=1은 증권 2건** | 사용자: 특허 NPE 소송 10건이 ⑤에 늘 떠 있는 것은 원치 않음. 반독점은 전부 종결(최근 2008) |
| CL 종결일 수동 덮어쓰기 | `cases_init.MANUAL` — 4:18-cv-07669는 CL이 2021 종결로 두지만 2023 파기환송·2024-12 대법원 각하 후 진행 중(도켓 문서 2026-10-08까지 확인) | CL의 dateTerminated는 항소 전 기준일 수 있다 |
| 도켓 문서 처리 | **분류하지 않는다.** 일정 명령문의 `… set for M/D/YYYY` 중 심리·재판·약식판결·기각 신청·집단소송 인증만 캘린더로, 명령문 머리가 ORDER/JUDGMENT이고 결정 어구가 있을 때만 이벤트. Gemini 호출 0 | 사용자: "리포트를 복잡하게 만들지 마라. 주가에 영향 줄 판결이 예정될 때만 미리 경고" |
| 경고 창 | 법원 일정만 30일, 나머지 캘린더는 7일 | 판결은 포지션을 미리 생각할 시간이 필요 |
| ⑤ 섹션 | 사건명·상태·다음 일정 세 칸. 판결은 ②로 간다 | 단순화 |
| 수정 일정 명령 | 그 사건의 미래 COURT 행을 지우고 최신 명령 기준으로 다시 넣는다 | 2026-05-04 수정 일정이 4월 일정을 대체한 사례 |
| 첫 실행 판결 소급 | 3일(`COURT_RULING_BACKFILL_DAYS`) | 2026-03-25 집단소송 인증 명령 같은 과거 판결이 첫 리포트에 뜨지 않게 |

### 트럼프 브리지 (2026-10-10, 사용자: "한 줄만 붙여")

| 항목 | 결정 | 이유 |
| --- | --- | --- |
| 읽는 곳 | `https://raw.githubusercontent.com/<repo>/trump-state/experiments/trump-trend/output/state/trump_analysis.json` (공개 리포). 실패하면 `git show origin/trump-state:…`, 그것도 실패하면 0건 | 기획서 9절 "trump-state에서 재계산" 대신 **이미 계산된 JSON을 읽는다** — 재계산도 DB 공유도 없음 |
| 선택 | `recent_events` 중 effective_day = 기준일 · (affected에 NVDA 또는 rule_id ∈ trade_china_semis·trade_semis_sector) · intensity ≥ 5 | 기획서 9절 조건 그대로 |
| 한 줄 | `트럼프 발언 — 주제/하위주제 · 강도 n · 방향 · 매핑 경로` (② 강조, kind=trump 우선순위 1). 영역은 Company면 기업, 아니면 규제 | 복잡하게 만들지 않는다 |
| 통계 | `reactions[주제/하위주제 → 주제].symbols.NVDA`의 next_close·close·d3·d5 중 **placebo.robust가 true인 것 하나만** 괄호로. 없으면 아무 말 없음 | "구분되지 않음" 문구도 쓰지 않는다 — 한 줄 원칙 |
| 신선도 | 상태 파일 generated_at 날짜 < 기준일이면 " (트럼프 데이터 전일 기준)" | 두 워크플로 시각 차 (22:30 / 22:45 UTC) |
| 확인 | 2026-10-09 실제 상태: 에너지 발언 1건뿐 → 0건. 합성 이벤트로 선택·강도 하한·무관 규칙 제외·렌더 문구 확인 | |

### ④단계 (2026-10-10)

| 항목 | 결정 | 이유 |
| --- | --- | --- |
| 추출 방식 | **정규식, Gemini 없음.** 숫자는 XBRL 구조화 값이거나 원문 문장·표를 그대로 긁은 것이라 "원문 대조" 단계가 따로 없다 | 기획서 8절의 "Gemini 추출 → 파이썬 대조"를 대체. 복잡하게 만들지 않는다 |
| 뺀 지표 | 하이퍼스케일러 capex 가이던스 · TSMC 월매출 YoY | 각사 표현이 제각각 / TSMC IR 403이라 뉴스 제목 긁기뿐. 사용자 확정 |
| XBRL | `Revenues`·`GrossProfit`은 분기 프레임, Q4 = 10-K 연간 − Q1~Q3. `PaymentsForRepurchaseOfCommonStock`은 누적치라 차분 | companyfacts는 Q4 분기값을 따로 주지 않는다 |
| 보도자료 | 8-K index.json에서 `*pr.htm`(ex99 이름이 아님). 분기는 **제목 앞 400자**에서만 — "Fourth Quarter and Fiscal 2026" 패턴 포함 | 본문의 전망 문구("first quarter of fiscal 2027")에 끌려 4분기 자료가 다음 분기로 들어가 1분기 값을 덮어쓴 적 있음 |
| 10-Q/10-K 분기 | **보고 기간 날짜로만** (1월→Q4, 4월→Q1, 7월→Q2, 10월→Q3) | 본문 텍스트 매칭은 틀린다 (위와 같은 이유) |
| 중국 비중 | "Geographic Revenue based upon Customer Headquarters Location" 표의 China 행 첫 숫자 ÷ Total revenue 첫 숫자. 10-K는 연간 | |
| 10% 고객 | "For the second quarter of fiscal year 2027, one direct customer represented 16% of total revenue" — 그 분기 문장의 직접·간접 각 첫 문장만 합산, 반기·누적 제외 | 매출채권 기준 문장과 섞이지 않게 |
| DC QoQ·YoY | 보도자료 문구가 없으면 연속 분기 `dc_revenue`에서 계산 | 보도자료 머리 글머리표에는 YoY만 있다 |
| 가이던스 대비 실제 | `guidance_revenue_next`는 **다음 분기** 행에 저장(`value_json.given_in`에 발표 분기), 실제 매출이 들어오면 `guidance_beat_pct` 계산 | |
| 갱신 조건 | meta `quarterly_seen_accessions`에 없는 8-K 2.02·10-Q·10-K가 EDGAR submissions에 있을 때만. `--force`로 백필 | 하루 호출 1회(submissions)로 끝 |
| 확인 | FY2027Q2: 매출 $96.22B · DC $89.0B(YoY +117%, QoQ +18.4%) · non-GAAP GM 75.0% · 다음 분기 가이던스 $108B ±2% · 가이던스 대비 +5.7% · 중국 8.2% · 10% 고객 16% · 자사주 $19.73B | 10-Q 원문 표와 일치 |

### ⑤단계 (2026-10-10)

| 테스트 발행 (2026-10-10 저녁) | `config.TEST_MODE` → 라벨 "테스트 중" + 글 머리 노란 안내 띠 + 분류 대기 건수 경고. 빈 칸은 `MISSING_HINTS`(이유·채워질 시점)로, "미수집"·"—" 금지. 제목은 그대로 | 사용자: "테스트 중이라고 라벨을 붙이고 우선 발행, 부족한 데이터는 안내 문구로" |

| 항목 | 결정 | 이유 |
| --- | --- | --- |
| ⑦ 서술 | Gemini, **3문장 이내, 60자**. 1문장 = 맨 위 이벤트, 2문장 = 임계 초과 칸 또는 가장 가까운 일정, 3문장 = 점검표에서 ↓인 칸. 평가어·인과·예측·매매 어휘 금지(정규식 검증, 2회 실패면 서술 없이 렌더). 이벤트 0건이면 Gemini를 부르지 않는다 | 사용자: 세 문장 이내, robust 통계 없으면 숫자 해석 금지 |
| 상태 저장 | trump-trend처럼 테이블을 골라 내보내지 않고 **모든 테이블을 JSONL 한 벌로** (`state_io`, 10테이블 1.5 MB). 불러오기는 INSERT OR IGNORE, meta만 REPLACE | DB가 작고 코드가 짧다. 기획서 11절의 파일 목록(items.jsonl·daily_state.csv…)을 이것으로 대체 |
| HTML | `render_html.py`가 MD와 같은 섹션·라벨(render_report의 fmt·LABEL_KO 재사용), trump-trend 시각 규칙. 법원 일정은 주황 굵게 | |
| 게시 | daily-report `publish_blogger` 재사용, 제목 중복이면 건너뜀. `--publish` 없으면 dry-run. 라벨 엔비디아 · 미국 증시 · 자동 리포트 | |
| Actions | `nvda-report.yml` — 22:45 UTC(옵션 체인 유효 창 안, trump-trend 15분 뒤), `nvda-state` 브랜치에 commit-tree로 쌓음, `NVDA_PUBLISH` 변수 게이트, 시크릿에 `COURTLISTENER_TOKEN` 추가 | 기획서 11절 |
| 확인 | 로컬 전 단계 통과(44초, 수집 생략): 상태 내보내기→빈 DB 불러오기 왕복 일치 · 서술 3문장 · HTML 28.5K자 · 게시 dry-run | |

### 법적·규제 기사 모니터링 강화 (2026-10-10, 사용자: "법적 문제 기사는 꼼꼼히")

| 항목 | 결정 | 이유 |
| --- | --- | --- |
| 전용 Google News 쿼리 `gnews_legal` | `Nvidia (lawsuit OR antitrust OR DOJ OR FTC OR "export control" OR BIS OR tariff OR "export license" OR "chips to China" OR H20 OR H200 OR court OR ruling OR probe OR subpoena) when:7d` | `q=Nvidia` 100건 상한을 주가 해설이 채워 30일간 Legal 3건·Regulation 0건이었다. 추가 후 Legal 37건. `China` 단독은 SEO 사이트를 끌어와 뺐다 |
| 키워드 필터 예외 `REGULATORY_KEYWORDS` | 제목에 Nvidia가 없어도 export control·chip export·AI chip·semiconductor tariff·BIS·entity list 등이 있으면 분류 | "미국, 중국 반도체 수출 규제 강화" 같은 기사. 무관하면 Gemini가 0 |
| 우선 영역 `PRIORITY_AREAS` = Legal·Regulation | `config.event_min(area)`: 이 두 영역은 **relevance ≥ 1**이면 이벤트(나머지 ≥ 2), 강조·접히지 않음·② 맨 위 | 신규성 조건(new·update)은 그대로라 해설은 걸러진다 |
| 2차 출처 `SECONDARY_SOURCES` + 도메인 문자열 정규식 | 중복 제거의 대표가 되지 못하고(공식 → 1차 매체 → 2차 순), 단독이면 relevance ≤ 1·repeat | 법적 쿼리가 YouTube·Stocktwits·tech-insider.org 같은 출처를 relevance 3로 올렸고, **TradingView 전재가 Reuters보다 20분 먼저 떠 대표가 되는 바람에 Reuters 보도가 통째로 사라졌다** (확인·수정) |

### 모델 역할 분담과 예비 사슬 (2026-10-11, 사용자: "역할별로 나누자" → "무료 한도·갑작스런 차단 대비 2중 3중으로")

후보를 실제 프롬프트(분류 6건·20건 배치, 서술, 번역)로 돌려 본 뒤 정했다. 키는 `GEMINI_API_KEY`(5개) · `GROQ_API_KEY` · `NVIDIA_API_KEY`, .env와 GitHub secret 둘 다.

| 역할 | 1순위 | 2순위 | 3순위 |
| --- | --- | --- | --- |
| 분류(classify) · 한 문장 사실 | **Gemini 3.5 Flash** (키 하나 — 2026-10-19 사용자: 여러 키로 한도 늘리기는 약관 위반) | Groq gpt-oss-120b (사고 low) | NVIDIA DeepSeek V4.1 Flash (사고 끔) |
| 서술(narrate) | **Gemini 3.5 Flash** | Groq gpt-oss-120b | NVIDIA DeepSeek |
| 홈 뉴스 제목 번역 (`fetch_news.py`) | **Groq gpt-oss-120b** (0.9초) | NVIDIA gpt-oss-20b (5초) | Gemini |

- 분류·서술은 모든 리포트 공용 `experiments/llm_chain.py`(2026-10-14, 예전 gemini_client.py · backup_llm.py 를 합침)의 사슬 "json"을 쓴다 — Gemini 가 한도(429)·일시 오류(503/500)·형식 오류면 NVIDIA DeepSeek → Groq Qwen → Groq gpt-oss 로 넘긴다 (2026-10-14 순서 변경 — 비교 결과는 llm_chain.py 머리말) (503은 2026-10-11 CI 드라이런에서 배치 하나가 그냥 실패한 뒤 추가). 답한 모델 이름이 `ai_model`에 남는다. 요약(ai_fact)은 분류 호출에 묶여 있어 떼지 않는다.
- Gemini를 주 모델로 두는 이유: 수동 검증 96%를 통과한 조합이고 임계값 튜닝 중이라 라벨 분포를 흔들지 않는다. Gemini는 사고 기본값(켜짐) 유지.
- Groq: 분류 20건 6.5초, Gemini 라벨과 24필드 중 18~19 일치, 서술 검증 통과. **무료 등급 분당 8,000토큰** → 20건 배치(≈7,000) 뒤 60초 간격(`min_interval`). 한 문장 사실이 존댓말로 나오는 경향.
- NVIDIA DeepSeek: 18/24, 20건 배치 2분 안팎. 공용 엔드포인트라 지연이 들쭉날쭉(같은 모델이 3초↔19분) → 마지막 단.
- 사고(reasoning) 모드: 라벨은 안 나아지고(low 18 → medium 19 → high 빈 응답, DeepSeek 켜면 5분 초과) 서술은 길어져 검증 탈락 → 예비는 전부 low/끔. 리포트 자체가 해석·전망을 넣지 않는 설계라 사고가 필요한 단계가 없다.
- 떨어진 후보: Mistral — Large/Medium/Small/Magistral은 계정 등급 밖(분당 허용 0), Ministral 14B는 14/24에 Legal→Regulation 오분류·서술에 없는 내용 지어냄 · gpt-oss-20b 분류 전부 Other·0 · Nemotron 3 Super 빈 응답 · GLM 5.3 Flash 무응답 · Kimi K3 163초 · Gemma 4 31B 키와 무관하게 무응답(504).

## 소스 확인 (실제 호출)

| 소스 | 결과 |
| --- | --- |
| yfinance 일봉·옵션 체인·추정치·eps_trend·애널리스트·기관·공매도·실적일 | 전부 응답. 옵션 체인 만기 6개 210행 |
| SEC EDGAR submissions · Form 4 XML · 8-K index | 응답. Form 4에 `aff10b5One` 플래그 |
| FRED release dates | 응답 |
| NVIDIA `releases.xml` · 블로그 `feed/` · CNBC Top/Tech · Google News RSS | 응답. 첫 수집 172건 |
| Federal Register API | **기본 UA는 Cloudflare 403**, 브라우저 UA로 200 |
| CourtListener `search/?type=d` | 익명 호출 **약 100초**, 토큰 있으면 **1~2초** (2026-10-10). 30일 신규 도켓 1건 (특허) |
| CourtListener `docket-entries/?docket=` | 토큰으로 1초. 4:18-cv-07669 문서 366건, 일정 명령문(#296)에 `Motion Hearing set for 5/20/2027`·`Trial set for 8/17/2027`. Hu 사건(53건)은 최근 문서 설명이 비어 있음(RECAP 미수집) |
| TSMC IR 월매출 | 브라우저 UA로도 403 — ④단계에서 뉴스 RSS 대체 |

## 알아둘 함정

- **소송 추적 목록(`cases`)은 로컬 스크립트(`cases_survey`→`cases_init`)로 만든다.** Actions는 `nvda-state`의 `cases.jsonl`을 읽을 뿐 스스로 만들지 않는다. 목록을 바꾸면 로컬에서 다시 만들고 `state_io.export_state` 결과의 `cases.jsonl`을 `nvda-state`에 커밋한다 (2026-10-10 첫 시드 `1dbb2f4`).
- **Gemini 503/500이 잦다** (2026-10-10 첫 Actions 실행에서 8배치 중 1배치만 성공). 분류는 다음 실행이 이어받으므로 리포트가 며칠 얇을 수 있다. 연속 실패 시 그 실행을 중단하는 로직이 있다.
- **옵션 체인은 미국 장 마감 후 ~ 미국 자정(≈ 20:00–04:00 UTC) 사이에 받아야 한다.** 그 밖의 시각에 Yahoo는 호가 0·OI 0·IV≈0으로 리셋된 체인을 준다 (2026-10-08 04:34 UTC에 확인 — ATM IV 0.4%, P/C 31). `collect_options`의 품질 게이트가 그런 체인을 버리고 미수집으로 두지만, 그날 스냅샷은 비게 된다. Actions 22:45 UTC는 창 안이다. 로컬 점검은 `--skip-options`로.
- IV 랭크(60일)·선행 PER 1년 분위는 스냅샷이 쌓여야 켜진다. **매일 돌려야 쌓인다.**
- `upgrades_downgrades`는 첫 실행에 최근 14일만. 그 뒤는 meta `analyst_last_seen` 이후만.
- EDGAR `User-Agent`는 `config.EDGAR_USER_AGENT`(환경변수로 덮어쓸 수 있음). 없으면 403.
- `daily_state`의 가격·기술 칸은 매 실행 전 기간을 다시 계산한다. 옵션·추정치 칸은 수집한 날만 있다.
- 분류 결과를 지우고 다시 돌리면(`analyzed_at=NULL`) 신규성이 달라진다 — `recent_facts`에 남은 형제 기사의 사실 때문에 원보도가 "repeat"가 될 수 있다. 과거 행은 지우지 말고, 규칙 변경은 `labels.py`(멱등)로.
- `labels.adjust`는 Gemini 값을 **깎기만** 한다. 올리는 규칙은 두지 않는다.
- Google News 링크는 리다이렉트 URL이다. 원문 주소가 필요하면 ⑤단계에서 풀어야 한다.
- 이벤트 임계값은 전부 초안이다. ⑥단계에서 "오늘 바뀐 것" 하루 1~3건이 되도록 `config`만 바꾼다.
