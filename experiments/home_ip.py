"""집 IP(집 공유기 VPN)로만 받는 곳 — GitHub 실행기(해외 데이터센터 주소)는 막고 한국 가정 주소는 받는 사이트.

막힌 곳(11-17 시험, News-sub trial run 44086583552 — 바로 = GitHub 주소, 집 = VPN):
  - 미래에셋 TIGER 상품 페이지 · 구성 JSON   바로 403 · 집 200
    (같은 곳의 상품 목록 list.ajax — 업종 · 테마 ETF 순자산 하루 기록, 2026-12-01 추가, 하루 1요청)
  - PLUS(plusetf.co.kr) · RISE(kbam.co.kr) 상품 목록      바로 연결 시간 초과(12-02 · 12-03 kr-stocks 이틀 연속) — 같은 업종 ETF 기록,
    2026-12-03 옮김. PLUS 목록 9쪽 + RISE 사이트맵 1 + 상품 페이지 약 17 = 하루 약 27요청(2초 간격, 약 1분)
  - 마이클 버리 substack RSS                 바로 403 · 집 200
  - 비즈니스포스트 RSS                       바로 약 85% 403(CloudFront, 실행기 IP 마다 다름) · 집 200
  - 현대차증권 리포트(www.hmsec.com) 목록 · PDF      바로 연결 시간 초과(12-16 밤부터 broker-reports 7번 내리) · 집 200
    (2026-12-20 추가 · 받기는 broker-reports/fetch_reports.py 가 adapter() 로 — home-ip.yml 의 현대차증권 단계, 목록 3곳 + 새 PDF 만)
  - 국민연금 공시 게시판(fund.nps.or.kr)            11-17 엔 바로도 200 → 11-30 · 12-01 바로 접속 끊김 · 집 200 (2026-12-01 추가,
    주 1회 · 받기는 kr-stocks/collect_nps.py 가 HOME_SOURCE_ADDRESS 로 — home-ip.yml 의 국민연금 단계)
  - DART 날짜별 공시 화면(dart.fss.or.kr/dsac001 — 접수 시각)   바로 연결 시간 초과(12-23 · 12-24 quick-data 세 번 내리) · 집 200
    (2026-12-24 추가 · 받기는 kr_filing_times.py --out 이 HOME_SOURCE_ADDRESS 로 — home-ip.yml 의 접수 시각 단계, 하루 약 10 ~ 30요청.
    quick-data 는 그 작업 파일을 기록에 덧붙이고, 바로 받기도 그대로 한 번 해 본다)
  (야후 종목별 등급 변경은 IP 문제가 아니다 — 미국 서버 표가 11월 중순에 멈춤, 아시아 서버로 받는다: experiments/yahoo_asia.py)

흐름: 하루 한 번 14:30 KST `.github/workflows/home-ip.yml` 이 VPN 을 열어 이 곳들만 받아 비공개 상태 저장소
`homeip-state` 브랜치(experiments/home-ip/data/)에 둔다 → 한국 종목(16:10) · 인물 발언(08:00) 실행은 그 파일만 읽는다.
GitHub 실행 중에는 이 곳들에 직접 요청하지 않는다(어차피 403).

지킬 것:
  - 집 IP 로 가는 요청은 여기 적힌 곳만. newfact VPN 계정은 유튜브 수집과 계정 · IP 가 따로다(2026-11-23 나눔).
  - 같은 newfact 계정을 두 실행이 동시에 열지 않게 시각을 나눈다: 14:30 집 IP 받기 · 15:50 한국 종목 · 16:40 quick-data.
"""

import os

import requests
from requests.adapters import HTTPAdapter

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.environ.get("HOMEIP_DIR") or os.path.join(HERE, "home-ip", "data")

# 집 IP 로 받아 파일로 두는 RSS — 주소 → 파일 이름
FEEDS = {
    "https://michaeljburry.substack.com/feed": "burry_feed.xml",
    "https://www.businesspost.co.kr/rss/Article.xml": "businesspost_feed.xml",   # 한국 기사 공용 저장소(만들기 전)가 읽을 곳 — 피드 약 5일치 · 약 480KB
}
MIRAE_FILE = "mirae.json"   # 미래에셋 TIGER 구성 · 보수 — {sym: kr_holdings._mirae 결과 + got}
MIRAE_LIST_FILE = "mirae_list.json"   # 미래에셋 TIGER 상품 목록(순자산) — {got, rows}, 하루 1요청 · kr_flow_records.py 가 읽는다 (2026-12-01)
ETF_LISTS_FILE = "kr_etf_lists.json"  # PLUS · RISE 상품 목록 — {"PLUS": {got, rows}, "RISE": {got, rows}}, 하루 약 27요청 · kr_flow_records.py 가 읽는다 (2026-12-03)
ETF_META_FILE = "kr_etf_meta.json"    # 그 둘의 PLUS 상장일 · RISE 번호 → 분류(새 것만 받는다) — 처음엔 저장소 씨앗 experiments/kr_etf_meta.json


def on_github():
    """GITHUB_ACTIONS 환경변수가 true 면 깃허브 액션 안에서 도는 중이므로 True."""
    return os.environ.get("GITHUB_ACTIONS") == "true"


class _SourceAdapter(HTTPAdapter):
    """나가는 연결을 VPN(ppp0) 주소에 묶는다 → 정책 경로(table 100)가 집 공유기로 보낸다."""

    def __init__(self, ip, **kw):
        self._ip = ip
        super().__init__(**kw)

    def init_poolmanager(self, *a, **kw):
        kw["source_address"] = (self._ip, 0)
        return super().init_poolmanager(*a, **kw)


def adapter():
    """집 IP 로 나가는 연결 어댑터 — 다른 Session 의 한 주소에만 끼울 때. HOME_SOURCE_ADDRESS 가 없으면 예외."""
    ip = os.environ.get("HOME_SOURCE_ADDRESS", "").strip()
    if not ip:
        raise RuntimeError("집 IP(VPN) 주소 없음")
    return _SourceAdapter(ip)


def session(headers=None):
    """집 IP 로 나가는 Session. HOME_SOURCE_ADDRESS(VPN 주소)가 없으면 예외 — 몰래 GitHub 주소로 나가지 않게."""
    s = requests.Session()
    a = adapter()
    s.mount("https://", a)
    s.mount("http://", a)
    if headers:
        s.headers.update(headers)
    return s


def path(name):
    """작업 폴더 DIR 안의 name 파일 경로를 돌려준다."""
    return os.path.join(DIR, name)


def feed_bytes(url):
    """집 IP 로 받아 둔 RSS 내용. 없으면 None."""
    f = FEEDS.get(url)
    if not f or not os.path.exists(path(f)):
        return None
    with open(path(f), "rb") as fh:
        return fh.read()
