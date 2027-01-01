"""운영 대시보드 — 실제 자료로 그린다.

    python experiments/ops-dashboard/build_ops.py                       → output/ops.html (로컬 확인)
    python experiments/ops-dashboard/build_ops.py --state-heads FILE --upload   → KV dash:html (워크플로 ops-dashboard.yml)

모양은 목업(mock_ops.py)과 같은 도우미 · 공용 부품(design_kit · daily-report/cards)으로 그린다 — 디자인 규칙의 원본이 하나.
관리자 전용 Worker(infra/ops-console)가 로그인을 확인한 뒤 KV 의 dash:html 을 그대로 보낸다. 블로그 테마 CSS · JS 로 감싸
탭 · 서브탭 · 툴팁 · 더 보기가 블로그와 똑같이 움직인다.

자료 (AI 0 · 시세 API 0, 이미 있는 기록만 읽는다):
  - 운영 기록: Cloudflare KV ops:{날짜}:… (experiments/ops_log.py 가 실행마다 씀) — 발행 · AI 사용량 · 수집 실패
  - GitHub Actions 실행 목록 (공개 저장소, GITHUB_TOKEN)
  - gh-pages 데이터 파일(raw.githubusercontent.com) — 독자 화면의 갱신 시각 · 종목 색인 · 증시 전망 목록 · 크기(트리 API 1회)
  - Blogger 공개 피드 — 최근 14일 새 글 수
  - 상태 저장소(비공개) 브랜치 마지막 커밋 시각 — 워크플로가 --state-heads 파일로 넘긴다
가짜 값은 없다. 읽지 못한 자료는 그 칸에 `읽지 못함` 으로 적는다.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from collections import Counter, defaultdict

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import design_kit as dk  # noqa: E402
import market_calendar as MC  # noqa: E402  장날 (이 실행엔 라이브러리가 없어 우리 표 + 평일 규칙)
import mock_ops as M  # noqa: E402  — 같은 도우미(ok · warn · idle · over · white_card · chart_top · head_row)
import mock_ops_board as MB  # noqa: E402  — 댓글 탭 틀 · 카드 조각(가려진 글 · 확인할 신고, Worker 가 열 때마다 채움)
import mock_ops_members as MM  # noqa: E402  — 회원 탭 틀 · 카드 조각(찾기 · 조치가 필요한 회원 · 회원 한 명, Worker 가 열 때마다 채움)
import ontime  # noqa: E402  — 발행 시간 페이지 (/ontime)

QC = M.QC
esc, V = dk.esc, dk.violet
ok, warn, idle, over, white_card, chart_top = M.ok, M.warn, M.idle, M.over, M.white_card, M.chart_top

REPO = "red6keep-droid/alphascope"
BLOG = "https://www.newfact.app"
RAW = f"https://raw.githubusercontent.com/{REPO}/gh-pages/"
KST = dt.timezone(dt.timedelta(hours=9))
PT_OFFSET = -8   # 태평양 표준시(11월 ~ 3월). 서머타임이면 -7 — Gemini 하루 한도가 이 자정에 초기화된다 (AI-모델-현황 7절)
OUT = os.path.join(HERE, "output")
UA = {"User-Agent": "alphascope-ops-dashboard"}

# 정기 실행 — 이름 · 파일 · 예정(KST 시각, 요일 0=월). infra/cron-trigger JOBS 와 같게. 늦게 시작해도 경고하지 않도록 예정 + 90분부터 `실행 없음`
WORKFLOWS = [
    ("미국 종목 뉴스 먼저 분류", "radar-news-early.yml", "04:30", (1, 2, 3, 4, 5)),   # 2026-11-20 — 엔비디아 실행 뉴스 분류를 장 마감 전에
    ("미국 증시 리포트", "test-daily-report.yml", "06:40", (1, 2, 3, 4, 5)),   # 옛 07:00 — 미국 실행 한 줄로(2026-11-20), 엔비디아 · 인물 발언은 이어 붙이기(예정 시각은 예비)
    ("미국 종목 · ETF · 전망", "nvda-report.yml", "07:30", (0, 1, 2, 3, 4, 5, 6)),
    ("인물 발언", "people-radar.yml", "08:00", (0, 1, 2, 3, 4, 5, 6)),
    ("방송 브리핑", "media-daily.yml", "08:00", (0, 1, 2, 3, 4)),
    ("한국 종목 · 한국 증시 리포트", "kr-stocks.yml", "15:50", (0, 1, 2, 3, 4)),   # 옛 16:10 (2026-11-20)
    ("홈 시세", "update.yml", "10:00", (0, 1, 2, 3, 4)),
    ("홈 뉴스", "news.yml", "06:45", (0, 1, 2, 3, 4, 5, 6)),
    ("집 IP 받기 (미래에셋 · 버리)", "home-ip.yml", "14:30", (0, 1, 2, 3, 4, 5, 6)),   # 2026-11-17 집 공유기 VPN
    ("간단 종목 한국 DART 새벽 받기", "quick-dart.yml", "03:25", (0, 1, 2, 3, 4, 5, 6)),   # 2026-11-20 — 장 마감 뒤 실행에서 뺌(GitHub cron)
    # 하루 여러 번 도는 것은 첫 예약 시각만(그 뒤 실행은 같은 줄 `n번` 으로 셈)
    ("간단 종목 뉴스", "quick-news.yml", "06:20", (1, 2, 3, 4, 5)),
    ("간단 종목 853 주가", "quick-data.yml", "08:20", (1, 2, 3, 4, 5)),   # 미국 08:20(화~토) · 한국 16:40(평일)
    ("증시 시황 해설", "commentary.yml", "08:40", (0, 1, 2, 3, 4, 5, 6)),   # 아침 08:40 · 저녁 17:00(평일) · 21:00
    ("전장 일지", "war-diary.yml", "", ()),   # 시황 실행 뒤에 이어 붙음 — 정해진 시각 없음. 지수 등락이 시황 글과 달라 안 낸 편은 `값 다름`
    ("한국 기사 공용 저장소", "kr-facts.yml", "07:50", (0, 1, 2, 3, 4, 5, 6)),   # 07:50 · 09:20(예비) · 12:40 · 16:15(평일) · 18:20 (12-08 수집기 44절)
    ("Newfact 뉴스 발행", "news-posts.yml", "09:50", (0, 1, 2, 3, 4, 5, 6)),   # 09:50 · 13:50 · 16:10(평일, 기준일 고치기) · 18:50 · 22:50
    ("간단 종목 새 페이지", "quick-shells-new.yml", "23:40", (0, 1, 2, 3, 4, 5, 6)),
    ("기록 사본", "state-backup.yml", "23:40", (0, 1, 2, 3, 4, 5, 6)),
    ("증권사 리포트 받기", "broker-reports.yml", "19:30", (0, 1, 2, 3, 4, 5, 6)),   # 미국 · 한국 종목 리포트 받기 → 숫자 · 논리 뽑아 정보만 상태 저장소(GitHub cron, PDF 버림)
    ("증권사 리포트 칼럼", "broker-column.yml", "", ()),   # 12-12 — 화 · 금 07:00 후보 · 09 · 10 · 12 · 14시 초안 시도 칸(대기 있을 때만 AI), 정해진 실행 횟수 없음
    ("gh-pages 이력 접기", "gh-pages-squash.yml", "02:30", (0,)),   # 12-08 — 월요일 새벽 주 1회, 파일은 그대로 이력만 한 커밋으로
    ("모의투자 순위 공개 파일", "mock-invest-public.yml", "", ()),   # 30명 정산이 끝나면 이어서(정해진 시각 없음) — 지갑이 바뀌었을 때만 quick-bots 를 바꿔 올림
    ("소송 조사", "court-survey.yml", "", ()),
    ("Gemini 모델 점검", "gemini-model-check.yml", "", ()),
    ("가상 투자자 댓글 (하루 12개)", "characters.yml", "", ()),   # 모의투자 공개 파일 · 저녁 시황이 끝나면 이어서(정해진 시각 없음)
    ("가상 투자자 답글 (10분마다)", "characters-answers.yml", "", ()),   # 자기 글에 달린 독자 답글에 답함 — 새 답글이 있을 때만 AI
    ("모의투자 정산 (30명 · 비공개)", "mock-invest.yml", "", ()),   # 간단 종목 자료가 끝나면 이어서(정해진 시각 없음) — 새 거래일이 있을 때만 정산
]
COMMENT_WF = "comment-reply.yml"

# 하루 한도 (doc/운영/AI-모델-현황.md 7 · 7-1절). kind = req(요청 수) · tok(토큰). 단계 이름 = llm_chain.STEPS 키 (운영 기록 usage 의 키)
# llm_chain 에 새 단계를 넣으면 여기에도 한 줄 — 빠뜨려도 운영 기록에 나온 단계는 아래 ai_tab 이 `한도 표 없음` 줄로 따로 보여 준다
MODELS = [
    ("Gemini flash", "gemini", "req", 20, "pt"),
    ("Gemini 3.5 lite", "gemini-lite", "req", 500, "pt"),
    ("Gemini 3.1 lite", "gemini-lite31", "req", 500, "pt"),      # 2026-11-15 news-quick · kr-lead 첫 자리 (3.5 lite 와 따로 셈)
    ("Gemma 4 26B", "gemma-26b", "req", 14_400, "pt"),            # 2026-11-15 news-quick 셋째. 실제 상한은 분당 토큰 1만 6천
    ("Groq gpt-oss", "groq", "tok", 200_000, "24h"),
    ("Groq Qwen", "groq-qwen", "tok", 200_000, "24h"),
    ("NVIDIA Nemotron", "nvidia-nemotron", "req", 0, "24h"),
]

# 독자 화면 파일 — (이름, gh-pages 경로, 기준 문구, 늦음 판정)
SCREEN_FILES = [
    ("미국 홈 시세", "data.json", "평일 장 마감 뒤 하루 안"),
    ("한국 홈 · 한국 증시", "kr.json", "한국 장 마감(15:50 실행) 뒤"),
    ("홈 뉴스", "news.json", "하루 2번 (06:45 · 21:45)"),
    ("미국 증시 리포트 카드", "cards/report.json", "평일 아침"),
    ("한국 증시 리포트 카드", "cards/kr-report.json", "한국 장 마감 뒤"),
    ("인물 발언 카드", "cards/radar.json", "매일 아침"),
    ("증시 전망 카드", "hypo.json", "매일 아침"),
    # themes.json 은 바뀐 날만 올라가 시각으로 늦음을 가리지 못해 넣지 않음
    ("Hot Issue 카드", "issues.json", "매일 아침"),
    ("Newfact 주요 기사 카드", "news-posts.json", "하루 4번 (09:50 · 13:50 · 18:50 · 22:50)"),
    ("한국 기사 사실 (kr-facts)", "kr-facts.json", "하루 2~4번 (09:20 ~ 18:20)"),
]
STALE_HOURS = {"news.json": 16, "news-posts.json": 16, "kr-facts.json": 16}   # 밤 사이 가장 긴 빈틈 + 여유. 그 밖은 30시간

# 지금의 실패 줄 규칙 = ops_log._WARN 과 같게 (import 하면 이 실행도 운영 기록을 남긴다). 이미 쌓인 기록을 다시 거른다 — `40건` · `신규 0건` 오탐 (2026-11-21)
WARN_NOW = re.compile(r"실패|::warning::|::error::|Forbidden|Traceback|오류|에러|중단|(?<![\d,.])(?<!신규 )(?<!변경 )0건|없음 —")

# 수집 실패 줄 → 소스 이름 (ops_log warnings cat=collect · notify)
SOURCES = [
    ("CNN 공포탐욕", r"cnn|fear|공포"), ("Yahoo 시세", r"yahoo|yfinance|yf\b"), ("FRED", r"fred"),
    ("SEC EDGAR", r"edgar|sec\b|내부자"), ("Federal Register", r"fedreg|federal register"), ("CNBC", r"cnbc"),
    ("CourtListener", r"court"), ("ARK 매매", r"\bark\b"), ("Google News", r"google news|news\.google"),
    ("Firestore", r"firestore"), ("Polygon", r"polygon"), ("Twelve Data", r"twelve"), ("Alpha Vantage", r"alpha ?vantage"),
    ("한국 시세(KRX · 네이버)", r"krx|pykrx|naver|네이버"), ("FINRA 공매도", r"finra|공매도"), ("일정 · 실적", r"calendar|일정|실적"),
]

# 기록 브랜치 — (이름, 브랜치, 늦음 기준 시간 · 0 = 정기 실행 없음). *-state 7개는 비공개 상태 저장소(alphascope-state, 워크플로가 --state-heads 로),
# 소송 조사도 비공개 상태 저장소(12-08), 그림 브랜치는 공개 저장소(GitHub API /branches 2회)
BRANCHES = [
    ("미국 증시 리포트", "report-state", 30), ("엔비디아 · 종목", "nvda-state", 30), ("한국 종목", "kr-state", 30),
    ("인물 발언", "radar-state", 30), ("방송 기록", "media-state", 30), ("댓글", "comment-state", 30),
    ("트럼프 기록", "trump-state", 0), ("소송 조사", "court-survey", 0), ("한국 그림", "kr-images", 30), ("인물 그림", "radar-images", 30),
    # 비공개 상태 저장소의 기록 브랜치 — 워크플로가 --state-heads 로 넘긴다
    ("한국 기사 사실", "kr-facts", 30), ("Newfact 뉴스 기록", "news-posts", 30), ("뉴스 분류 기록", "news-records", 30),
    ("캐릭터 댓글", "characters-state", 30),
    ("모의투자 정산", "bots-state", 30),
    ("간단 종목 판정", "quick-records", 30),
    ("칼럼 기록", "columns-state", 0),   # 칼럼 발행 · 리포트 칼럼 후보 · 초안 — 쓰는 날만 커밋
    ("증권사 리포트", "broker-reports", 0),   # 새 리포트가 있는 날만 커밋(주말 · 휴일은 없음) — 늦음 판정 없이 마지막 커밋 시각만   # 바뀐 판정만 커밋 — 평일 하루 두 번 실행이라 30시간(주말 +48) 안에 늘 바뀐 줄이 있다
]


# ---------------------------------------------------------------- 시각
def now_kst():
    return dt.datetime.now(KST)


def parse_time(s):
    """'2026-11-13 01:15:37 UTC' · '2026-11-12T22:03:53Z' · ISO+09:00 → aware datetime."""
    if not s:
        return None
    s = str(s).strip().replace(" UTC", "Z").replace(" ", "T", 1)
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def ago(t, now):
    m = int((now - t).total_seconds() // 60)
    if m < 60:
        return f"{max(m, 0)}분 전"
    if m < 48 * 60:
        return f"{m // 60}시간 전"
    return f"{m // 1440}일 전"


def hm(t):
    return t.astimezone(KST).strftime("%H:%M")


def md(t):
    t = t.astimezone(KST)
    return f"{t.month}.{t.day}"


def biz_hours_since(t, now):
    """미국 리포트가 나오는 KST 날(전날이 미국 장날 = 화 ~ 토, 미국 휴장 다음 날 빼고)의 시간만 센 지난 시간 — 주말 · 미국 휴장 뒤를 늦음으로 보지 않게."""
    h, cur = 0.0, t.astimezone(KST)
    end = now.astimezone(KST)
    while cur < end:
        nxt = min(end, (cur + dt.timedelta(hours=1)).replace(minute=0, second=0, microsecond=0))
        if MC.is_session("us", cur.date() - dt.timedelta(days=1)):
            h += (nxt - cur).total_seconds() / 3600
        cur = nxt
    return h


def last_kr_day(now):
    """오늘이 한국 장날이고 16:40 이 지났으면 오늘, 아니면 그 전 거래일 (공용 장 달력 — 휴장 건너뜀)."""
    d = now.astimezone(KST)
    if MC.is_session("kr", d.date()) and (d.hour, d.minute) >= (16, 40):
        return d.date()
    return dt.date.fromisoformat(MC.prev_session("kr", d.date()))


# ---------------------------------------------------------------- 자료 읽기 (실패해도 계속 — 칸에 `읽지 못함`)
def gh(path, params=None):
    h = dict(UA, Accept="application/vnd.github+json")
    if os.environ.get("GITHUB_TOKEN"):
        h["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    r = requests.get(f"https://api.github.com/repos/{REPO}{path}", params=params, headers=h, timeout=30)
    r.raise_for_status()
    return r.json()


def raw(path):
    r = requests.get(RAW + path, headers=UA, timeout=30)
    r.raise_for_status()
    return r.json()


# ---------------------------------------------------------------- Gemini 혼잡(503)
# 블로그 실행의 Gemini 요청 가운데 503(혼잡) 응답 비율 — 시간대(KST) · 날짜별. llm_chain USAGE 의 req(보낸 요청) · busy(503 응답)를
# 실행 시작 시각으로 묶는다. 지난 날은 바뀌지 않으므로 KV dash:gemini-busy 에 날짜별로 쌓고(자르지 않음), 매시 어제 · 오늘만 다시 센다.
# busy 칸이 없는 옛 실행(12-04 전)은 세지 않는다 — 요청만 늘어 비율이 낮게 보이지 않게.
BUSY_KEY = "dash:gemini-busy"
BUSY_DAY = 0.30   # 하루 503 비율이 이 위면 `혼잡한 날`
# 수집기 시황 해설 집계(로그 601개, 11-15 ~ 12-04, 수집기 요청 문서 2-1절) — 블로그 기록이 쌓이기 전의 비교 대상
COLLECTOR_BUSY = [("22시 ~ 06시", "58 ~ 87%", "01 ~ 02시 가장 심함 · 미국 동부 업무 시간"),
                  ("07 · 08시", "45% · 36%", "아침 편 07:10 · 08:10"),
                  ("09시", "14%", "가장 한가"),
                  ("16 ~ 17시", "42 ~ 51%", "저녁 1차 16:40"),
                  ("20 ~ 21시", "50 ~ 57%", "저녁 2차 20:30")]


def busy_count(recs):
    """운영 기록 → {날짜: {시: [요청, 503]}} (Gemini · Gemma 단계만, busy 칸이 있는 실행만)."""
    out = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for x in recs or []:
        t = parse_time(x.get("started"))
        if not t:
            continue
        t = t.astimezone(KST)
        for step, u in ((x.get("llm") or {}).get("usage") or {}).items():
            if not step.startswith(("gemini", "gemma")) or "busy" not in u:
                continue
            c = out[t.date().isoformat()][f"{t.hour:02d}"]
            c[0] += u.get("req", 0)
            c[1] += u.get("busy", 0)
    return {d: dict(h) for d, h in out.items()}


def busy_merge(hist, recs2, days):
    """쌓아 둔 기록에 어제 · 오늘을 새로 센 값으로 덮어쓴다(그날 기록이 아직 없으면 그대로)."""
    hist = dict(hist or {})
    fresh = busy_count(recs2)
    for d in days:
        if d in fresh:
            hist[d] = fresh[d]
    return hist


def busy_section(now, hist, why_cache):
    """AI 탭 `Gemini 혼잡` — 오늘 503 비율 vs 최근 14일 · 시간대별 비율 · 혼잡한 날 · 혼잡으로 늦거나 빠진 시황 · 수집기 집계."""
    today = now.date()
    days14 = [(today - dt.timedelta(days=i)).isoformat() for i in range(14)]

    def tot(ds):
        r = b = 0
        for d in ds:
            for rq, bz in (hist.get(d) or {}).values():
                r, b = r + rq, b + bz
        return r, b
    r0, b0 = tot([today.isoformat()])
    r14, b14 = tot(days14[1:])
    pct = lambda b, r: f"{b / r * 100:.0f}%" if r else "—"
    per_day = [(d, *tot([d])) for d in days14[1:]]
    busy_days = [d for d, r, b in per_day if r and b / r > BUSY_DAY]
    counted = [d for d, r, b in per_day if r]
    hot = bool(r0) and b0 / r0 > max(BUSY_DAY, (b14 / r14 if r14 else 0) * 1.5)
    lead = (f"오늘 블로그의 Gemini 요청 {r0:,}번 가운데 {b0:,}번이 503(혼잡)으로 돌아왔습니다({pct(b0, r0)}). 지난 13일 평균은 {pct(b14, r14)}입니다."
            if r0 else "오늘은 Gemini 요청 기록이 아직 없습니다.")
    head = QC.question_card("Gemini 가 혼잡한가?", ("혼잡" if hot else "보통") if r0 else "기록 쌓는 중", "neutral", "#111",
                            [(lead, "plain"),
                             ("row", "오늘 503 비율", over(pct(b0, r0)) if hot else V(pct(b0, r0)), f"요청 {r0:,} · 503 {b0:,} · 한국 시간 자정부터"),
                             ("row", "지난 13일 평균", V(pct(b14, r14)), f"요청 {r14:,} · 503 {b14:,} · 비교 대상")], opened=True)
    hrs = defaultdict(lambda: [0, 0])
    for d in days14:
        for h, (rq, bz) in (hist.get(d) or {}).items():
            hrs[h][0] += rq
            hrs[h][1] += bz
    bars = [(str(int(h)), [round(bz / rq * 100)]) for h, (rq, bz) in sorted(hrs.items()) if rq]
    chart = chart_top(QC.chart_card(f"시간대별 503 비율 (%, 한국 시간 · 최근 {len(counted) + (1 if r0 else 0)}일)", bars, [QC.amber],
                                    [lambda v: "#111"], [], fmt=lambda v: f"{v:.0f}")) if bars else ""
    # 혼잡으로 늦거나 빠진 시황 — 발행 시간 원인(오늘 것까지, 없으면 저장된 지난 원인) · 다시 발행됐으면 그 시각 · 늦은 정도 · 글 제목 · 주소
    reasons = {**(why_cache or {}), **ontime.REASONS}
    late = sorted((k for k, v in reasons.items() if "Gemini 혼잡" in (v[0] if v else [])), key=lambda k: k.split("|")[1], reverse=True)
    ed_rows = []
    for k in late:
        key, d = k.split("|")
        dd = dt.date.fromisoformat(d)
        name = f"{dd.month}.{dd.day:02d} {ontime.BY_KEY.get(key, {}).get('short', key)}"
        st, t, m, url, title = ontime.RESULTS.get((key, dd), ("miss", None, 0, "", ""))
        due = ontime.at_on(key, dd) if key in ontime.BY_KEY else "?"
        if t:
            ed_rows.append((name, ok("다시 발행"),
                            f"기준 {dd.month}.{dd.day:02d} {due} → 발행 {t.month}.{t.day:02d} {t:%H:%M} ({ontime._late_text(m)} 늦음)"
                            + (f" · {ontime._link(url, title or '글 보기')}" if url else "")))
        else:
            ed_rows.append((name, over("안 나감"), f"기준 {dd.month}.{dd.day:02d} {due} · 수집기가 아직 다시 쓰지 않음"))
    n_re = sum(1 for r in ed_rows if "다시 발행" in r[1])
    rows = [("혼잡한 날", V(f"{len(busy_days)}일 / {len(counted)}일"),
             f"하루 503 비율 {BUSY_DAY * 100:.0f}% 넘은 날 · 지난 13일 중 기록 있는 날" + (f" · {', '.join(d[5:].replace('-', '.') for d in busy_days)}" if busy_days else "")),
            ("혼잡으로 늦거나 빠진 시황", over(f"{len(late)}편") if len(late) > n_re else V(f"{len(late)}편"),
             f"다시 발행 {n_re}편 · 안 나감 {len(late) - n_re}편 · 아래 목록, 원인은 `발행 시간` 탭" if late else "`발행 시간` 탭 원인 `Gemini 혼잡`")]
    coll = [(a, V(b), c) for a, b, c in COLLECTOR_BUSY]
    eds = (_busy_note("혼잡으로 늦거나 빠진 시황 — 다시 발행됐으면 발행 시각 · 글") + white_card(ed_rows, fold_at=5, noun="편")) if ed_rows else ""
    return (dk.sub_label("Gemini 혼잡") + head + chart + white_card(rows, fold_at=2, noun="항목") + eds
            + _busy_note("수집기 시황 503 비율 — 11.15 ~ 12.04 로그 601개 집계(수집기). 시황은 마감 시각에 묶여 시각을 옮겨 피할 수 없습니다.")
            + white_card(coll, fold_at=2, noun="시간대"))


def _busy_note(text):
    return M.note(text, margin="12px 0 8px")   # 카드 사이 안내 글 — ⓘ + 14/20 회색


def kv_conf():
    c = [os.environ.get(k, "").strip() for k in ("OPS_CF_ACCOUNT_ID", "OPS_CF_KV_NAMESPACE_ID", "OPS_CF_API_TOKEN")]
    return c if all(c) else None


def kv_url(c, tail):
    return f"https://api.cloudflare.com/client/v4/accounts/{c[0]}/storage/kv/namespaces/{c[1]}/{tail}"


def kv_records(days):
    """운영 기록 — days(KST 날짜 문자열) 의 ops:{날짜}:… 전부."""
    c = kv_conf()
    if not c:
        return None
    h = {"Authorization": f"Bearer {c[2]}"}
    out = []
    for d in days:
        cursor = ""
        while True:
            q = {"prefix": f"ops:{d}:", "limit": 1000}
            if cursor:
                q["cursor"] = cursor
            j = requests.get(kv_url(c, "keys"), params=q, headers=h, timeout=30).json()
            for k in j.get("result") or []:
                r = requests.get(kv_url(c, f"values/{k['name']}"), headers=h, timeout=30)
                if r.status_code == 200:
                    try:
                        out.append(r.json())
                    except ValueError:
                        pass
            cursor = (j.get("result_info") or {}).get("cursor") or ""
            if not cursor:
                break
    return out


# 주기 자료 — 기록이 아직 없어도 줄은 보인다
FEEDS = ["국민연금 대량보유 내역", "국민연금 국내주식 투자 현황", "한국 ETF 구성 · 보수 (운용사)", "미국 ETF 구성 · 보수 (야후)", "증권사 목표가 (텔레그램)", "집 IP 받기 (VPN)", "업종 · 세부 업종 ETF 순자산 (야후)", "한국 업종 · 테마 ETF 순자산 (운용사)"]


def kv_feeds():
    """feed:* 전부 → {이름: 기록}. KV 설정이 없으면 FEED_LOCAL 파일(로컬 확인용), 그것도 없으면 None."""
    c = kv_conf()
    if not c:
        p = os.environ.get("FEED_LOCAL", "").strip()
        if p and os.path.exists(p):
            return json.load(open(p, encoding="utf-8"))
        return None
    h = {"Authorization": f"Bearer {c[2]}"}
    j = requests.get(kv_url(c, "keys"), params={"prefix": "feed:", "limit": 1000}, headers=h, timeout=30).json()
    out = {}
    for k in j.get("result") or []:
        r = requests.get(kv_url(c, f"values/{requests.utils.quote(k['name'], safe='')}"), headers=h, timeout=30)
        if r.status_code == 200:
            try:
                v = r.json()
                out[v.get("name") or k["name"][5:]] = v
            except ValueError:
                pass
    return out


def kv_put(key, text):
    c = kv_conf()
    r = requests.put(kv_url(c, f"values/{key}"), data=text.encode("utf-8"),
                     headers={"Authorization": f"Bearer {c[2]}", "Content-Type": "text/plain; charset=utf-8"}, timeout=60)
    r.raise_for_status()


def kv_get_json(key):
    c = kv_conf()
    if not c:
        return None
    r = requests.get(kv_url(c, f"values/{key}"), headers={"Authorization": f"Bearer {c[2]}"}, timeout=30)
    return r.json() if r.status_code == 200 else None


def load_runs(now):
    """오늘(KST) 정기 실행 · 댓글 실행 목록 — 워크플로마다 1번(댓글은 5분마다라 3쪽까지)."""
    day = now.date()
    rng = f"{(day - dt.timedelta(days=1)).isoformat()}T15:00:00Z..{day.isoformat()}T14:59:59Z"
    runs = {}
    for _, f, _, _ in WORKFLOWS + [("", COMMENT_WF, "", ())]:
        got = []
        for page in range(1, 4 if f == COMMENT_WF else 2):
            j = gh(f"/actions/workflows/{f}/runs", {"created": rng, "per_page": 100, "page": page})
            got += j.get("workflow_runs") or []
            if len(j.get("workflow_runs") or []) < 100:
                break
        runs[f] = got
    return runs


def blog_posts(now, days=14):
    """Blogger 공개 피드 — 최근 days 일 새 글 수 (KST 날짜별)."""
    start = (now - dt.timedelta(days=days)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    c, idx = Counter(), 1
    for _ in range(30):   # 블로그 피드가 한 번에 5개 남짓만 준다 — start-index 로 넘긴다
        r = requests.get(f"{BLOG}/feeds/posts/summary", params={"alt": "json", "max-results": 150, "published-min": start, "start-index": idx},
                         headers=UA, timeout=30)
        r.raise_for_status()
        feed = r.json().get("feed") or {}
        es = feed.get("entry") or []
        for e in es:
            t = parse_time(e["published"]["$t"])
            if t:
                c[t.astimezone(KST).date()] += 1
        idx += len(es)
        if not es or idx > int((feed.get("openSearch$totalResults") or {}).get("$t") or 0):
            break
    return c


def gh_pages_size():
    sha = gh("/branches/gh-pages")["commit"]["commit"]["tree"]["sha"]
    t = gh(f"/git/trees/{sha}", {"recursive": "1"})
    return sum(x.get("size", 0) for x in t.get("tree") or [] if x.get("type") == "blob") / 1048576, bool(t.get("truncated"))


def safe(fn, *a):
    try:
        return fn(*a), ""
    except Exception as e:  # noqa: BLE001
        return None, f"{type(e).__name__}: {str(e)[:120]}"


# ---------------------------------------------------------------- 판정 → 칸
class Issues:
    """손볼 것 · 지켜볼 것(`오늘` 화면) · 영역별 상태."""

    def __init__(self):
        self.todo = []          # (이름, 값HTML, 보조)
        self.area = {}          # 영역 → (값HTML, 보조)
        self.need = 0
        self.watch = 0
        self.limits = []        # 리스크 탭 `한도 여유` — (이름, 쓴 비율, 값 문구, 보조)

    def add(self, name, value_html, sub, need=True, go=None):
        """go = (탭, 서브탭) — `오늘` 화면의 줄에서 그 자리로 가는 길."""
        self.todo.append((name, value_html, sub, need, go))
        if need:
            self.need += 1
        else:
            self.watch += 1


def screen_tab(now, I):
    rows, late = [], []
    for name, path, rule in SCREEN_FILES:
        j, err = safe(raw, path)
        if j is None:
            rows.append(("row", name, warn("읽지 못함"), err[:60]))
            late.append(name)
            continue
        t = parse_time(j.get("updated_at") or j.get("generated"))
        if path in ("kr.json", "cards/kr-report.json"):
            day = str(j.get("day") or j.get("date") or "").replace(".", "-")
            want = last_kr_day(now)
            stale = bool(day) and day < want.isoformat()
            val = (over(f"{day[5:].replace('-', '.').lstrip('0')} 값") if stale else (ago(t, now) if t else day))
        elif t is None:
            rows.append(("row", name, warn("시각 없음"), rule))
            continue
        else:
            limit = STALE_HOURS.get(path)
            stale = ((now - t).total_seconds() / 3600 > limit) if limit else (biz_hours_since(t, now) > 30 if path in ("data.json", "cards/report.json") else (now - t).total_seconds() / 3600 > 30)
            val = over(ago(t, now)) if stale else ago(t, now)
        if stale:
            late.append(name)
        rows.append(("row", name, val, f"기준 : {rule}"))
    if late:
        lead = f"{', '.join(late)}이 기준보다 늦습니다. 그 파일을 만드는 실행이 돌았는지 발행 탭에서 확인하세요."
        I.add("독자 화면 늦음", warn(f"{len(late)}곳"), " · ".join(late), go=("시스템", "화면"))
        I.area["화면"] = (warn(), f"{len(late)}곳 늦음 · " + late[0])
    else:
        lead = "독자가 보는 홈 시세 · 뉴스 · 카드 재료가 모두 기준 시간 안에 바뀌었습니다."
        I.area["화면"] = (ok(), f"{len(rows)}곳 모두 기준 안")
    fresh = QC.question_card("독자 화면은 최신인가?", f"{len(late)}곳 늦음" if late else "모두 최신", "neutral", "#111",
                             [(lead, "plain")] + rows, opened=True)

    pages = []
    for m, label in (("us", "미국"), ("kr", "한국")):
        j, err = safe(raw, f"search/{m}.json")
        if j is None:
            pages.append((f"{label} 종목 색인", warn("읽지 못함"), err[:60]))
            continue
        for key, kind in (("stocks", "종목"), ("etfs", "ETF")):
            items = [x for x in j.get(key) or [] if x.get("u")]
            if not items:
                continue
            days = Counter((x.get("p") or {}).get("d") for x in items)
            newest = max(d for d in days if d) if any(days) else ""
            fresh_n = days.get(newest, 0)
            if m == "kr" and newest and newest < last_kr_day(now).isoformat():
                fresh_n = 0   # 한국은 마지막 거래일 값이어야 최신 (공휴일은 모른다)
            val = f'{V(f"{len(items)}개")} 중 ' + (V(f"{fresh_n}개") if fresh_n == len(items) else over(f"{fresh_n}개"))
            pages.append((f"{label} {kind} 페이지", val, f"최근 값 {newest[5:].replace('-', '.')} 기준 · 색인 {key}" if newest else "가격 날짜 없음"))
            if fresh_n < len(items):
                I.add(f"{label} {kind} 페이지 지난 값", over(f"{len(items) - fresh_n}개"), f"{len(items)}개 중 최근 값 {fresh_n}개", need=False, go=("시스템", "화면"))
    return (dk.h2("화면", tab="화면", line=False) + fresh
            + dk.sub_label("고정 페이지 최근 값", "종목 검색 색인(search/us.json · kr.json)의 가격 날짜로 셉니다. 정식 페이지가 있는 종목 · ETF 만.")
            + white_card(pages))


def run_rows(runs, recs_by_run, now, I):
    rows, bad, done, expected = [], [], 0, 0
    for name, f, at, days in WORKFLOWS:
        rs = sorted(runs.get(f) or [], key=lambda r: r["created_at"])
        # 분으로 비교 — 예정 + 90분이 자정을 넘기면 오늘은 판정하지 않음
        due = bool(now.weekday() in days and at and now.hour * 60 + now.minute >= int(at[:2]) * 60 + int(at[3:]) + 90)
        if now.weekday() in days and at:
            expected += 1
        if not rs:
            if due:
                rows.append((0, name, warn("실행 없음"), f"{f.replace('.yml', '')} · 예정 {at} · 예약이 오지 않음"))
                bad.append(name)
            elif at and now.weekday() in days:
                rows.append((3, name, idle("실행 전"), f"예정 {at}"))
            else:
                rows.append((4, name, idle("오늘 없음"), "정기 실행 없음" if not at else "오늘은 쉬는 요일"))
            continue
        # 보여 줄 실행 = 글 · 페이지를 낸 마지막 실행, 없으면 마지막 실행 (예비 GitHub 예약이 1분 만에 `이미 있음` 으로 끝나는 경우)
        last = next((r for r in reversed(rs) if any(x.get("publish") for x in recs_by_run.get(str(r["id"]), []))), rs[-1])
        fails = [r for r in rs if r.get("conclusion") == "failure"]
        t0 = parse_time(last["created_at"])
        t1 = parse_time(last.get("updated_at"))
        mins = f"{max(1, round((t1 - t0).total_seconds() / 60))}분" if t0 and t1 and last.get("status") == "completed" else ""
        recs = [x for r in rs for x in recs_by_run.get(str(r["id"]), [])]
        pubs = [p for x in recs for p in x.get("publish") or []]
        posts = len({p.get("url") for p in pubs if p.get("status") == "published"})
        upd = len({p.get("url") for p in pubs if p.get("status") == "updated"})
        exc = next((x["exit"]["exception"] for x in recs if (x.get("exit") or {}).get("exception")), "")
        how = "GitHub 예약" if last.get("event") == "schedule" else "Worker · 수동"
        bits = [f.replace(".yml", ""), f"{how} {hm(t0)}"] + ([mins] if mins else []) + ([f"{len(rs)}번"] if len(rs) > 1 else [])
        bits += ([f"글 {posts}편"] if posts else []) + ([f"페이지 갱신 {upd}개"] if upd else [])
        if last.get("status") != "completed":
            rows.append((2, name, idle("진행 중"), " · ".join(bits)))
        elif last.get("conclusion") == "failure" or exc:
            rows.append((0, name, warn("실패"), " · ".join(bits + [exc[:80] if exc else "실행 기록에서 실패 단계를 보세요"])))
            bad.append(name)
        elif f == "war-diary.yml" and (diff := next((w["text"] for x in reversed(recs_by_run.get(str(rs[-1]["id"]), [])) for w in x.get("warnings") or [] if "값 다름" in w.get("text", "")), "")):
            # 실행은 성공이지만 그 편을 내지 않았다 — 코드가 일봉으로 센 등락과 시황 글의 등락이 다름(묶음이 장중 값이었을 때). 마지막 실행 기준
            rows.append((0, name, warn("값 다름"), " · ".join(bits + [diff.replace("::warning::", "").strip()[:120]])))
            bad.append(name)
        else:
            done += 1
            rows.append((1 if fails else 2, name, ok("성공"), " · ".join(bits + ([f"앞선 실패 {len(fails)}번"] if fails else []))))
    rows.sort(key=lambda r: r[0])
    cm = runs.get(COMMENT_WF) or []
    cm_fail = sum(r.get("conclusion") == "failure" for r in cm)
    rows.append(("댓글 답글", warn(f"실패 {cm_fail}") if cm_fail else ok("성공"), f"5분마다 · 오늘 {len(cm)}번"))
    for b in bad:
        I.add(f"{b} 실행", warn("확인필요"), "오늘 자동 실행에서 실행 기록 확인", go=("발행", "오늘"))
    I.area["발행"] = (warn() if bad else ok(), f"오늘 예정 {expected}개 중 {done}개 성공" + (f" · 문제 {len(bad)}개" if bad else ""))
    return [r[1:] if len(r) == 4 else r for r in rows]


def publish_tab(now, runs, recs, I):
    by_run = defaultdict(list)
    for x in recs or []:
        by_run[str(x.get("run_id"))].append(x)
    if runs is None:
        runs_html = white_card([("실행 목록", warn("읽지 못함"), "GitHub API")])
        I.area["발행"] = (warn("읽지 못함"), "GitHub 실행 목록")
    else:
        runs_html = white_card(run_rows(runs, by_run, now, I), fold_at=3, noun="실행")
    posts, err = safe(blog_posts, now)
    if posts is None:
        count = white_card([("최근 14일 새 글", warn("읽지 못함"), err[:60])])
    else:
        days = [(now - dt.timedelta(days=i)).date() for i in range(13, -1, -1)]
        today_n = posts.get(now.date(), 0)
        count = QC.question_card(
            "오늘 새 글은 몇 편?", f"{today_n}편", "neutral", "#111", [
                (f"오늘 {today_n}편, 최근 14일 {sum(posts.get(d, 0) for d in days)}편이 올라갔습니다. 고정 페이지 갱신은 세지 않습니다.", "plain"),
                (QC.chart_card("최근 14일 새 글 (편)", [(str(d.day), [posts.get(d, 0)]) for d in days],
                               [QC.amber], [lambda v: "#111"], [], fmt=lambda v: f"{v:.0f}"), "html"),
            ], opened=True)
    return (dk.h2("발행", tab="발행")
            + dk.sub_label("오늘 자동 실행", "GitHub Actions 실행 목록 + 운영 기록(글 · 페이지 수). 예정 시각 90분 뒤에도 실행이 없으면 `실행 없음`.")
            + runs_html + count)


def feeds_card(now, feeds, I):
    """`주기 자료는 제때 받았나?` — 분기 · 연 · 주마다 받는 자료의 마지막 확인 · 가진 자료 · 다음 기한. 판정 = feed_log.status."""
    import feed_log
    rows, bad, late = [], [], []
    for name in FEEDS + sorted(set(feeds or {}) - set(FEEDS)):
        rec = (feeds or {}).get(name)
        if feeds is None:
            rows.append((name, warn("읽지 못함"), "운영 기록(KV)"))
            continue
        if not rec:
            rows.append((name, idle("기록 없음"), "아직 한 번도 확인하지 않음 — 첫 정기 실행 뒤 생긴다"))
            continue
        st, why = feed_log.status(rec, now)
        t = parse_time(rec.get("checked"))
        bits = [rec.get("label") or "자료 없음", f"확인 {ago(t, now)}" if t else ""]
        if rec.get("expect_new") and st == "정상":
            bits.append(f"다음 기한 {rec['expect_new'][2:].replace('-', '.')}")
        sub = " · ".join(b for b in bits if b) + (f" — {why}" if why else "")
        if st == "실패":
            rows.append((name, warn("실패"), sub))
            bad.append(name)
        elif st == "늦음":
            rows.append((name, warn("늦음"), sub))
            late.append(name)
        else:
            rows.append((name, ok(), sub))
    rows.sort(key=lambda r: 0 if ("실패" in r[1] or "늦음" in r[1]) else 1)
    if bad or late:
        I.add("주기 자료", warn(f"{len(bad) + len(late)}곳"), " · ".join(bad + late), need=bool(bad), go=("시스템", "수집"))
    state = f"{len(bad)}곳 실패" if bad else f"{len(late)}곳 늦음" if late else "제때" if feeds is not None else "읽지 못함"
    head = QC.question_card("주기 자료는 제때 받았나?", state, "neutral", "#111",
                            [("분기 · 연 · 주마다 받는 자료입니다. 받기 · 읽기가 실패하면 실패, 확인이 주기의 2배 넘게 없거나 새 자료 기한이 지나면 늦음.", "plain")]
                            + [("row", n, v, s) for n, v, s in rows[:3]], opened=True)
    return head + (dk.sub_label("주기 자료") + white_card(rows, fold_at=4, noun="자료") if len(rows) > 3 else "")


def collect_tab(recs, I, feeds=None, now=None):
    lines = []
    for x in recs or []:
        lines += [w["text"] for w in x.get("warnings") or [] if w.get("cat") == "collect" and WARN_NOW.search(w["text"])]   # 이미 쌓인 기록도 지금 규칙으로 다시 거른다(40건 · 신규 0건 오탐, 2026-11-21)
        lines += [k for k in (x.get("notify") or {})]
    by = defaultdict(list)
    for ln in dict.fromkeys(lines):
        src = next((n for n, pat in SOURCES if re.search(pat, ln, re.I)), "그 밖")
        by[src].append(ln)
    srcs = sorted(by.items(), key=lambda kv: (kv[0] == "그 밖", -len(kv[1])))
    if recs is None:
        head_line, state = "운영 기록(KV)을 읽지 못했습니다. 워크플로 설정의 OPS_CF 값을 확인하세요.", "읽지 못함"
        I.area["수집"] = (warn("읽지 못함"), "운영 기록")
    elif not srcs:
        head_line, state = "오늘 운영 기록에 수집 실패 줄이 없습니다.", "없음"
        I.area["수집"] = (ok(), "오늘 수집 실패 줄 없음")
    else:
        names = [n for n, _ in srcs if n != "그 밖"]
        head_line = (f"오늘 {', '.join(names[:3])}{' 등' if len(names) > 3 else ''}에서 실패 줄이 나왔습니다. 예비가 받았는지는 줄 내용을 보세요."
                     if names else "소스를 가리지 못한 실패 줄이 있습니다.")
        state = f"{len(srcs)}곳"
        I.area["수집"] = (warn(), f"{len(srcs)}곳 실패 줄 · {srcs[0][0]}")
        I.add("수집 실패 줄", warn(f"{len(srcs)}곳"), " · ".join(n for n, _ in srcs[:3]), need=False, go=("시스템", "수집"))
    rows = [("row", n, over(f"{len(ls)}줄"), ls[0][:70]) for n, ls in srcs[:4]]
    head = QC.question_card("막힌 수집 소스가 있나?", state, "neutral", "#111", [(head_line, "plain")] + rows, opened=True)
    every = [(n, f"{len(ls)}줄", ls[0][:90]) for n, ls in srcs]
    return (dk.h2("수집", tab="수집", line=False) + feeds_card(now or now_kst(), feeds, I) + head
            + (dk.sub_label("소스별 실패 줄", "운영 기록의 수집 경고(cat=collect)와 운영 알림(notify)을 소스 이름으로 묶었습니다. 오늘(KST) 실행만.")
               + white_card(every, fold_at=3, noun="소스") if every else ""))


def ai_tab(now, recs2, I, busy=""):
    """recs2 = 어제 · 오늘 운영 기록 (Gemini 창은 태평양 자정부터, Groq · NVIDIA 는 최근 24시간). busy = `Gemini 혼잡` 묶음(busy_section)."""
    if recs2 is None:
        I.area["AI 한도"] = (warn("읽지 못함"), "운영 기록")
        return dk.h2("AI", tab="AI", line=False) + white_card([("운영 기록", warn("읽지 못함"), "OPS_CF 설정 확인")])
    pt_now = now.astimezone(dt.timezone(dt.timedelta(hours=PT_OFFSET)))
    pt_start = pt_now.replace(hour=0, minute=0, second=0, microsecond=0)
    win = {"pt": pt_start, "24h": now - dt.timedelta(hours=24)}
    used = defaultdict(lambda: {"req": 0, "tok": 0, "old": 0})
    hours = Counter()
    events = Counter()
    for x in recs2:
        t = parse_time(x.get("started"))
        if not t:
            continue
        for step, u in ((x.get("llm") or {}).get("usage") or {}).items():
            for w, start in win.items():
                if t >= start:
                    k = (step, w)
                    used[k]["req"] += u.get("req", u.get("ok", 0) + u.get("fail", 0))
                    used[k]["tok"] += u.get("tok", 0)
                    used[k]["old"] += "tok" not in u
            if t.astimezone(KST).date() == now.date():
                hours[t.astimezone(KST).hour] += u.get("tok", 0)
        if t.astimezone(KST).date() == now.date():
            for k, n in ((x.get("llm") or {}).get("events") or {}).items():
                kind = (re.match(r"(검사 탈락|전부 실패|Gemini 실패|예비|대체|한도)", k) or [None, "그 밖"])[1]
                events[kind] += n
    rows, heads, hot = [], [], []
    known = {m[1] for m in MODELS}
    extra = sorted({step for step, _ in used if step not in known})   # 운영 기록엔 있는데 MODELS 에 없는 단계 — 버리지 않고 한도 없이 보여 준다
    models = MODELS + [(step, step, "req", 0, "24h") for step in extra]
    names = [m[0] for m in models]
    vals = []
    for name, step, kind, limit, w in models:
        u = used[(step, w)]
        n = u[kind]
        if kind == "tok":
            v = f"{n / 10000:.1f}만 / {limit // 10000}만" if limit else f"{n / 10000:.1f}만"
            sub = f"전체 {limit // 10000}만 토큰 · 쓴 {n / 10000:.1f}만 · 여유 {max(limit - n, 0) / 10000:.1f}만 · 최근 24시간"
        else:
            v = f"{n:,} / {limit:,}회" if limit else f"{n:,}회"
            sub = (f"전체 {limit:,}회 · 쓴 {n:,}회 · 여유 {max(limit - n, 0):,}회 · 태평양 자정부터" if limit
                   else "한도 표 없음 · build_ops MODELS 에 추가 필요 · 최근 24시간" if step in extra
                   else "하루 한도 표시 없음 · 예비 자리 · 최근 24시간")
        if u["old"] and kind == "tok":
            sub += " · 토큰 기록 전 실행 있음"
        frac = n / limit if limit else 0
        vals.append(v)
        rows.append((name, frac, v, sub))
        if limit:
            I.limits.append((f"AI · {name}", frac, v, sub))
        if limit and frac >= 0.8:
            hot.append(name)
            heads.append(("row", name, over(v), sub))
    mw = dk.bar_widths(names, vals)
    mrows = [dk.bar_row(esc(n), min(f, 1), dk.CHART_MAIN, over(v) if f >= 0.8 else v, mw, sub=s, first=(i == 0)) for i, (n, f, v, s) in enumerate(rows)]
    if hot:
        lead = f"{', '.join(hot)}이 하루 한도의 80%를 넘었습니다. 넘치면 사슬의 다음 모델로 내려갑니다(llm_chain)."
        I.area["AI 한도"] = (over(f"{len(hot)}개 80%"), " · ".join(hot))
        I.add("AI 한도 80% 넘음", over(f"{len(hot)}개"), " · ".join(hot), need=False, go=("시스템", "AI"))
    else:
        lead = "모든 모델이 하루 한도의 80% 아래입니다."
        I.area["AI 한도"] = (ok(), "모두 80% 아래")
    head = QC.question_card("AI 한도는 넉넉한가?", f"{len(hot)}개 80% 넘음" if hot else "넉넉함", "neutral", "#111",
                            [(lead, "plain")] + (heads or [("row", r[0], r[2], r[3]) for r in rows[:2]]), opened=True)
    hrs = [(str(h), [round(hours[h] / 10000, 1)]) for h in sorted(hours) if hours[h]]
    hour_chart = chart_top(QC.chart_card("시간대별 AI 사용 (만 토큰, 한국 시간)", hrs, [QC.amber], [lambda v: "#111"], [], fmt=lambda v: f"{v:.1f}")) if hrs else ""
    ev = [("예비 모델로 넘어감", V(f"{events['예비']}번"), "Groq · NVIDIA 등 다른 공급자로"),
          ("Gemini 안에서 바꿈", V(f"{events['대체']}번"), "flash ↔ lite"),
          ("한도에 걸림", V(f"{events['한도']}번"), "429 · 하루 · 분당"),
          ("검사 탈락", V(f"{events['검사 탈락']}번"), "답 검사에서 떨어져 다음 모델로"),
          ("사슬 전체 실패", over(f"{events['전부 실패']}번") if events["전부 실패"] else V("0번"), "모든 모델이 답하지 못함")]
    if events["전부 실패"]:
        I.add("AI 사슬 전체 실패", over(f"{events['전부 실패']}번"), "예비전환 줄", go=("시스템", "AI"))
    return (dk.h2("AI", tab="AI", line=False) + head
            + dk.sub_label("모델별") + dk.card_of(mrows, fold_at=2, noun="모델") + hour_chart
            + dk.sub_label("예비전환") + white_card(ev, fold_at=3, noun="항목") + busy)


def record_tab(now, heads, I):
    rows, late = [], []
    heads = dict(heads or {}) if heads is not None else None
    for br in ("kr-images", "radar-images"):
        d, _ = safe(lambda b: gh(f"/branches/{b}")["commit"]["commit"]["committer"]["date"], br)
        if d and heads is not None:
            heads[br] = d
    if heads is None:
        rows.append(("상태 저장소", warn("읽지 못함"), "워크플로가 브랜치 시각을 넘기지 않음"))
    else:
        for name, br, hrs in BRANCHES:
            t = parse_time(heads.get(br))
            if not t:
                rows.append((name, warn("없음"), br))
                continue
            age = (now - t).total_seconds() / 3600
            if hrs and age > hrs + (48 if now.weekday() in (5, 6, 0) else 0):
                rows.append((name, warn("늦음"), f"{br} · {md(t)} {hm(t)}"))
                late.append(name)
            else:
                rows.append((name, ok() if hrs else idle("정기 없음"), f"{br} · {ago(t, now)}"))
        rows.sort(key=lambda r: 0 if "늦음" in r[1] or "없음" in r[1] and "정기" not in r[1] else 1)
    if late:
        I.add("기록 브랜치 늦음", warn(f"{len(late)}곳"), " · ".join(late), go=("시스템", "기록"))
    I.area["기록"] = ((warn(), f"{len(late)}곳 늦음") if late else (ok(), f"상태 브랜치 {len(rows)}개 기준 안")) if heads is not None else (warn("읽지 못함"), "상태 저장소")
    size, err = safe(gh_pages_size)
    if size:
        I.limits.append(("gh-pages 크기", size[0] / 50, f"{size[0]:.1f} / 50MB", "jsDelivr 가 읽는 상자 약 50MB"))
    hist = kv_get_json("dash:hist") or {}
    if size:
        hist[now.date().isoformat()] = round(size[0], 2)
        hist = dict(sorted(hist.items())[-60:])
    pts = sorted(hist.items())[-30:]
    size_html = ""
    if len(pts) >= 2:
        size_html = chart_top(dk.trend_card("gh-pages 크기 (MB)", ontime.thin_labels([d[5:].replace("-", ".").lstrip("0") for d, _ in pts]),
                                            [("gh-pages", [v for _, v in pts], dk.CHART_MAIN, "solid"),
                                             ("jsDelivr 제한", [50] * len(pts), dk.CHART_CMP, "dash")], lambda v: f"{v:.0f}"))
    size_row = [("gh-pages 크기", V(f"{size[0]:.1f}MB") if size else warn("읽지 못함"),
                 "jsDelivr 제한 약 50MB · 공식 문서로 다시 확인할 값" if size else err[:60])]
    head = QC.question_card("기록이 제때 쌓이나?", f"{len(late)}곳 늦음" if late else "제때", "neutral", "#111",
                            [("상태 저장소(비공개) 브랜치의 마지막 저장 시각입니다. 정기 실행이 있는 브랜치는 30시간(주말 +48) 넘게 그대로면 늦음.", "plain")]
                            + [("row", n, v, s) for n, v, s in rows[:3]], opened=True)
    return (dk.h2("기록", tab="기록", line=False) + head
            + records_status_card(now)
            + dk.sub_label("상태 브랜치") + white_card(rows, fold_at=3, noun="브랜치")
            + dk.sub_label("gh-pages") + white_card(size_row) + size_html), hist


def records_status_card(now, st=None):
    """기록 현황 — 기록 대장 줄마다 처음 · 마지막 날짜 · 쌓인 양.
    재료 = KV dash:records(밤 기록 사본 실행이 experiments/record_status.py 로 센 것). 알림 · `지금 문제` 줄은 넣지 않는다."""
    if st is None:
        st = kv_get_json("dash:records")
        p = os.environ.get("RECORDS_LOCAL", "").strip()   # 로컬 목업 확인용 — record_status.py --out 파일 (FEED_LOCAL 과 같은 방식)
        if st is None and p and os.path.exists(p):
            st = json.load(open(p, encoding="utf-8"))
    if not st:
        return dk.sub_label("기록 현황") + white_card([("기록 현황", warn("읽지 못함"), "밤 기록 사본 실행(state-backup.yml)이 dash:records 를 아직 안 올림")])
    def _d(s):
        return f"{int(s[5:7])}.{s[8:10]}" if s else ""
    rows = []
    for it in st.get("items") or []:
        if it.get("missing"):
            rows.append((it["name"], idle("브랜치 없음"), it.get("where") or ""))
            continue
        if not it.get("files"):
            rows.append((it["name"], idle("아직 없음"), f"{it.get('asset')} · {it.get('where')}"))
            continue
        span = f"{_d(it.get('first'))} ~ {_d(it.get('last'))} · " if it.get("first") else ""
        rows.append((it["name"], V(_d(it.get("last")) or f"{it['files']}개"),
                     f"{span}{it['n']:,}줄 · {it['bytes'] / 1e6:.1f}MB · {it.get('asset')} · {it.get('where')}"))
    made = parse_time(st.get("made"))
    note = f"기준 {md(made)} {hm(made)} (밤 기록 사본 실행이 셈)" if made else ""
    bk = st.get("backup") or {}
    bt = parse_time(bk.get("made"))
    back = [("기록 사본", V(f"{(bk.get('gz') or 0) / 1e6:.1f}MB") if bk else warn("읽지 못함"),
             f"{bk.get('where', '')} · {md(bt)} {hm(bt)} · 가장 큰 파일 {((bk.get('biggest') or {}).get('gz') or 0) / 1e6:.1f}MB" if bk and bt else "")]
    return (dk.sub_label("기록 현황") + (M.note(f"{note} · 값 = 마지막으로 쌓인 날, 아래 줄 = 처음 ~ 마지막 · 쌓인 양 · 자산 · 브랜치", margin="0 0 8px") if note else "")
            + white_card(rows, fold_at=5, noun="기록") + white_card(back))


def forecast_tab(now, I):
    j, err = safe(raw, "hypo.json")
    if j is None:
        I.area["증시 전망"] = (warn("읽지 못함"), "hypo.json")
        return dk.h2("전망", tab="전망") + white_card([("전망 목록", warn("읽지 못함"), err[:60])])
    live = j.get("open") or []
    done = j.get("done_count") or {}
    rows = [(x.get("title", ""), "미국" if x.get("market") == "us" else "한국", f"등록 {x.get('posted', '')} · {x.get('event', '')}") for x in live]
    stalled = (j.get("ops") or {}).get("stalled") or []   # 판정이 멈춘 전망 — forecast_daily(event_results.stalled)가 hypo.json ops 에
    I.area["증시 전망"] = ((warn(f"판정 멈춤 {len(stalled)}건"), " · ".join(x.get("title", "") for x in stalled)[:60]) if stalled else
                          (V(f"{len(live)}건"), "진행 중 · 끝난 " + " · ".join(f"{'미국' if k == 'us' else '한국'} {v}" for k, v in done.items())))
    stall_rows = [(x.get("title", ""), warn("판정 멈춤"), x.get("why", "")[:80]) for x in stalled]
    if stalled:   # 요약 탭 `지금 문제` 에도
        I.add("증시 전망 판정 멈춤", warn(f"{len(stalled)}건"), " · ".join(x.get("title", "") for x in stalled)[:80], go=("발행", "전망"))
    head = QC.question_card("진행 중인 전망은?", f"{len(live)}건", "neutral", "#111",
                            [(f"공개된 전망 {len(live)}건이 진행 중입니다. 판정이 2거래일 넘게 안 쌓이거나 사건 뒤 결과 칸이 비면 아래 `판정 멈춤` 에 올라옵니다.", "plain")]
                            + [("row", mk, f"{n}건", " · ".join(t for t, m, _ in rows if m == mk)[:60])
                               for mk, n in Counter(m for _, m, _ in rows).items()], opened=True)
    return (dk.h2("전망", tab="전망", line=False) + head
            + dk.sub_label("판정 멈춤") + white_card(stall_rows or [("멈춘 전망", "없음", "매일 아침 전망 실행이 검사")])
            + dk.sub_label("진행중") + white_card(rows or [("진행 중인 전망", "없음", "")], fold_at=3, noun="전망")
            + dk.sub_label("끝난 전망") + white_card([(f"{'미국' if k == 'us' else '한국'}", V(f"{v}건"), "목록의 끝난 전망") for k, v in done.items()] or [("끝난 전망", "없음", "")]))


# ---------------------------------------------------------------- 리스크 · 메모
# 리스크 = 아직 깨지지 않았지만 곧 문제가 될 곳. 자동 = 한도 여유 · 되풀이 실패, 적어 둔 리스크 = 메모 탭에서 종류 `리스크` 로 쓴 것.
# 메모 = 운영자가 찾은 문제를 적고 Claude 가 점검 · 답을 다는 곳. 저장 = KV memo:item:{id} 메모마다 키 하나 (지우지 않음, 관리자 Worker 만 읽고 씀).
# 메모 목록은 Worker 가 화면을 보낼 때 <!--MEMO_LIST--> · <!--RISK_MEMOS--> · <!--MEMO_OPTIONS--> 자리에 채운다 — 쓰자마자 보이게.
MEMO_PREFIX = "memo:item:"   # 메모마다 키 하나 — Worker 와 같게


def kv_memos():
    """메모 전부 — 요약 탭 `열린 메모` 수에만 쓴다. KV 목록 1번 + 메모 수만큼 읽기."""
    c = kv_conf()
    if not c:
        return None
    h = {"Authorization": f"Bearer {c[2]}"}
    j = requests.get(kv_url(c, "keys"), params={"prefix": MEMO_PREFIX, "limit": 1000}, headers=h, timeout=30).json()
    out = []
    for k in j.get("result") or []:
        r = requests.get(kv_url(c, f"values/{requests.utils.quote(k['name'], safe='')}"), headers=h, timeout=30)
        if r.status_code == 200:
            try:
                out.append(r.json())
            except ValueError:
                pass
    return {"items": out}
OPEN_STATES = ("열림", "확인 중", "보류")


def week_fails(now):
    """정기 실행마다 최근 7일 끝난 실행 — {파일: [(시각, 결과) …] 시간순}. 워크플로마다 GitHub API 1번."""
    since = (now - dt.timedelta(days=7)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = {}
    for _, f, _, _ in WORKFLOWS:
        j = gh(f"/actions/workflows/{f}/runs", {"created": f">={since}", "status": "completed", "per_page": 100})
        out[f] = sorted((parse_time(r["created_at"]), r.get("conclusion")) for r in j.get("workflow_runs") or [] if r.get("created_at"))
    return out


def risk_tab(now, I, fails, kv_writes):
    limits = list(I.limits)
    if kv_writes is not None:
        limits.append(("Cloudflare KV 쓰기 (오늘, 추정)", kv_writes / 1000, f"{kv_writes:,} / 1,000건",
                       "운영 기록 · 대시보드 · 메모 · 주기 자료가 같은 KV 를 씀 · 하루 1,000건 무료"))
    limits.sort(key=lambda r: -r[1])
    hot = [r for r in limits if r[1] >= 0.8]
    lrows = [(n, over(f"{f * 100:.0f}%") if f >= 0.8 else V(f"{f * 100:.0f}%"), f"{v} · {s}") for n, f, v, s in limits]

    rep, frows = [], []
    if fails is None:
        frows = [("최근 7일 실패", warn("읽지 못함"), "GitHub 실행 목록")]
    else:
        calm = []
        for name, f, _, _ in WORKFLOWS:
            runs = fails.get(f) or []
            ts = [t for t, c in runs if c == "failure"]
            if len(ts) < 2:
                continue
            after = [c for t, c in runs if t > ts[-1]]
            ok_after = len(after) if after and all(c in ("success", "skipped") for c in after) else 0
            when = f"{f.replace('.yml', '')} · " + " · ".join(f"{md(t)} {hm(t)}" for t in ts)
            if ok_after >= 2:   # 마지막 실패 뒤 2번 넘게 연이어 정상 — 원인이 풀린 것으로 보고 리스크에서 내림(줄은 남김)
                calm.append((name, idle(f"{len(ts)}번 · 그 뒤 정상"), f"{when} · 그 뒤 {ok_after}번 정상"))
            else:
                rep.append(name)
                frows.append((name, warn(f"{len(ts)}번"), when + (f" · 그 뒤 {len(after)}번" if after else " · 마지막 실행이 실패")))
        frows = (frows or [("되풀이 실패", ok("없음"), "최근 7일 2번 넘게 실패하고 아직 풀리지 않은 실행 없음")]) + calm
    for n in rep:
        I.add(f"{n} 되풀이 실패", warn("리스크"), "최근 7일 2번 넘게 실패", need=False, go=("시스템", "한도"))
    bits = ([f"한도 80% 넘음 {len(hot)}곳"] if hot else []) + ([f"되풀이 실패 {len(rep)}곳"] if rep else [])
    I.area["리스크"] = (warn(f"{len(hot) + len(rep)}곳"), " · ".join(bits)) if bits else (ok(), "한도 여유 · 되풀이 실패 없음")
    lead = ("곧 문제가 될 곳입니다. " + " · ".join(bits) + ".") if bits else "한도는 모두 80% 아래이고, 최근 7일 되풀이해 실패한 실행이 없습니다."
    head = QC.question_card("곧 문제가 될 곳은?", " · ".join(bits) if bits else "없음", "neutral", "#111",
                            [(lead, "plain")] + [("row", *r) for r in (lrows[:len(hot)] + frows[:len(rep)])], opened=True)
    return (dk.h2("리스크", tab="리스크") + head
            + dk.sub_label("한도 여유", "하루 한도 · 저장 한도 가운데 이미 쓴 비율. 80% 를 넘으면 주황.")
            + white_card(lrows or [("한도", warn("읽지 못함"), "")], fold_at=5, noun="한도")
            + dk.sub_label("되풀이 실패", "최근 7일 같은 정기 실행이 2번 넘게 실패. 한 번은 우연, 되풀이는 원인이 남아 있다는 뜻. 마지막 실패 뒤 2번 넘게 연이어 정상이면 회색 `그 뒤 정상`.")
            + white_card(frows, fold_at=5, noun="실행")
            + dk.sub_label("적어 둔 리스크", "관리 탭 메모에서 종류를 `리스크` 로 쓴 것 가운데 해결되지 않은 것.")
            + "<!--RISK_MEMOS-->")


FIELD = ("display:block;box-sizing:border-box;width:100%;margin:0 0 8px;padding:12px;border:1px solid #E2E8F0;border-radius:8px;"
         "background:#fff;color:#111;font:inherit;font-size:16px;line-height:24px;")
BUTTON = f"display:inline-block;{dk.BTN_GO}font-size:16px;line-height:24px;padding:8px 24px;"   # 실행 버튼 — 흰 바탕 · 1px #111 · 굵게


def memo_tab(memos):
    items = (memos or {}).get("items") or []
    n_open = sum(x.get("status") in OPEN_STATES for x in items)
    lead = ("운영하다 찾은 문제를 적어 두면 Claude 가 점검해 원인 · 고친 것을 그 메모에 답으로 답니다. "
            "메모와 답은 지우지 않고 쌓입니다(관리자만 보는 저장소, 해결한 건은 비공개 문서 저장소에도 한 줄).")
    new_form = (f'<form method="post" action="/memo" style="margin:0 0 8px;">'
                f'<select name="kind" aria-label="종류" style="{FIELD}"><option value="문제">문제 — 지금 안 되는 것</option>'
                f'<option value="리스크">리스크 — 아직 괜찮지만 곧 문제가 될 것</option></select>'
                f'<textarea name="text" rows="4" required maxlength="4000" placeholder="무엇을 봤나요? 어느 화면 · 몇 시 · 무엇이 이상한지" style="{FIELD}"></textarea>'
                f'<button type="submit" style="{BUTTON}">메모 남기기</button></form>')
    note_form = (f'<form method="post" action="/memo/note" style="margin:0 0 8px;">'
                 f'<select name="id" required aria-label="메모" style="{FIELD}"><!--MEMO_OPTIONS--></select>'
                 f'<select name="status" aria-label="상태" style="{FIELD}"><option value="">상태 그대로</option>'
                 + "".join(f'<option value="{s}">{s}</option>' for s in ("열림", "확인 중", "보류", "해결")) +
                 f'</select><textarea name="note" rows="3" maxlength="4000" placeholder="덧붙일 말 (선택)" style="{FIELD}"></textarea>'
                 f'<button type="submit" style="{BUTTON}">덧붙이기</button></form>')
    return (dk.h2("메모", tab="메모")
            + M.note(lead + " 화면을 열 때마다 새로 읽습니다.")
            + dk.sub_label("새 메모") + new_form
            + dk.sub_label("메모 목록") + M.note("열린 것 먼저. 아래 줄 = 쓴 때 · 종류 · 답과 상태가 바뀐 이력.")
            + "<!--MEMO_LIST-->"
            + dk.sub_label("답 · 상태 바꾸기") + note_form
            + "<!--MEMO_TPL_SLOT-->"), n_open


def memo_templates():
    """Worker 가 메모 줄을 그릴 때 쓰는 카드 조각 — 디자인 규칙의 원본(dk.ccard · 라벨)을 그대로 잘라 넘긴다."""
    html = white_card([("__N__", "__V__", "__S__"), ("__N__", "__V__", "__S__")])
    key = '<span style="display:flex;justify-content:space-between'
    i1 = html.index(key)
    i2 = html.index(key, i1 + 1)
    end = html.rindex("</span></div>")
    t = {"open": html[:i1], "first": html[i1:i2], "next": html[i2:end], "close": html[end:],
         "pill": {"열림": warn("__T__"), "확인 중": idle("__T__"), "보류": idle("__T__"), "해결": ok("__T__")}}
    return "<!--MEMO_TPL " + json.dumps(t, ensure_ascii=False) + " MEMO_TPL-->"


# ---------------------------------------------------------------- 오늘 화면 · 탭 다시 묶기
# 1단 탭 = 운영자가 들어오는 까닭 차례(오늘 → 발행 → 시스템 → 회원 → 관리). 옛 탭은 그 안의 서브탭이 된다.
# 서브탭은 테마가 패널 바로 아래 소제목(data-sub) 셋 이상으로 만든다 — 그래서 옛 탭 안의 소제목은 data-sub 를 떼어 그냥 소제목으로 둔다(_flat).
# 서브탭 이름은 소제목 글자 전체라 툴팁을 달지 않는다.
GROUPS = [("발행", ["발행 시간", "발행", "증시 전망"]), ("시스템", ["화면", "수집", "AI 한도", "리스크", "기록"])]
AREA_GO = {"발행 시간": ("발행", ""), "발행": ("발행", "오늘"), "증시 전망": ("발행", "전망"), "화면": ("시스템", "화면"), "수집": ("시스템", "수집"),
           "AI 한도": ("시스템", "AI"), "리스크": ("시스템", "한도"), "기록": ("시스템", "기록")}
_WARN_SIG = warn("\x00").split("\x00")[0]   # 주황 라벨의 앞머리 — 영역 값이 `확인필요` 계열인지 가린다


def go_text(tab, sub=""):
    return f"{tab} → {sub}" if sub else tab


def go_card(rows, **kw):
    """rows = [(이름, 값HTML, 보조, go)] — go 가 있는 줄은 줄 전체가 그 탭 · 서브탭으로 가는 링크(가이드라인 10절 줄 전체 링크, 누르면 OPS_JS 가 탭을 고른다)."""
    def _where(n, go):
        return go_text(*go) if go and (go[1] or go[0] != n) else ""

    html = white_card([(n, v, s + (" · " if s and _where(n, go) else "") + _where(n, go)) for n, v, s, go in rows], **kw)
    key = '<span style="display:flex;justify-content:space-between'
    bits = html.split(key)
    assert len(bits) == len(rows) + 1, "카드 줄 수가 다름"
    return bits[0] + "".join((f'<span data-row-link="1" data-go="{esc(go[0])}|{esc(go[1])}" role="link" tabindex="0" ' + key[6:] if go else key) + x
                             for x, (_, _, _, go) in zip(bits[1:], rows))


def _title(t, tip=None):
    """탭 안 소제목 — 서브탭이 되지 않는다."""
    return dk.sub_label(t, tip).replace(' data-sub="1"', "", 1)


def _cut_h2(html):
    return re.sub(r"^\s*<h2 data-tab=.*?</h2>", "", html, count=1, flags=re.S)


def _flat(html):
    """옛 탭 하나를 서브탭(2단) 속으로 — 그 안의 소제목은 3단(data-sub3, OPS_JS 가 캡슐 줄로 만든다)."""
    return _cut_h2(html).replace(' data-sub="1"', ' data-sub3="1"')


def _split_subs(html):
    """옛 탭 하나 → (첫 소제목 앞 머리, [소제목부터 다음 소제목 앞까지 …]). 조각의 소제목은 data-sub 를 떼어 그냥 제목으로 둔다."""
    html = _cut_h2(html)
    cuts = [m.start() for m in re.finditer(r'<div data-sub="1"', html)]
    if not cuts:
        return html, []
    segs = [html[a:b].replace(' data-sub="1"', "", 1) for a, b in zip(cuts, cuts[1:] + [len(html)])]
    return html[:cuts[0]], segs


def today_tab(now, todo, area):
    """`오늘` — 지금 손볼 것이 있나? todo = [(이름, 값HTML, 보조, need, go)], area = {영역: (값HTML, 보조)}."""
    need = [(n, v, s, go) for n, v, s, nd, go in todo if nd]
    watch = [(n, v, s, go) for n, v, s, nd, go in todo if not nd]
    lead = (f'<p data-seo-lead="1" style="{dk.SEO_LEAD}">{now.month}월 {now.day}일 {now:%H:%M} 기준으로 손볼 것 '
            f'{V(f"{len(need)}개")}, 지켜볼 것 {V(f"{len(watch)}개")}이 있습니다.</p>')
    head = (f'<div style="display:flex;align-items:center;gap:8px;margin:0 0 12px;padding-left:{dk.ALIGN_PX}px;">'
            f'{dk.solid_icon("pulse", M.OPS_COLOR)}'
            f'<span style="font-size:{dk.H2_SIZE};line-height:{dk.LH_H2};font-weight:700;color:#111;">지금 손볼 것은?</span></div>')
    need_card = go_card(need or [("손볼 것", ok("없음"), "모든 칸이 기준 안", None)], fold_at=5, noun="손볼 것")
    rows = []
    for g, names in GROUPS:
        bad = [a for a in names if _WARN_SIG in area.get(a, ("", ""))[0] or dk.WARN in area.get(a, ("", ""))[0]]
        rows.append((g, warn(f"{len(bad)}곳") if bad else ok(), " · ".join(f"{a} {area[a][1]}" for a in bad) if bad else " · ".join(names) + " 모두 기준 안", (g, "")))
    for name, key, go in (("신고 · 가린 글", "댓글", ("회원", "신고")), ("회원", "회원", ("회원", "회원")), ("메모", "메모", ("관리", ""))):
        v, sub = area.get(key, (idle("자료 없음"), ""))
        rows.append((name, v, sub, go))
    detail = go_card([(a if a != "화면" else "독자 화면", *area.get(a, (idle("자료 없음"), "")), AREA_GO[a]) for _, names in GROUPS for a in names])
    return (dk.cards(lead + head + need_card)
            + dk.h2("오늘", tab="오늘", line=False)
            + (_title("지켜볼 것", "아직 문제는 아니지만 이어지면 손봐야 하는 것. 한도 80% · 한 번 실패 · 지난 값.") + go_card(watch, fold_at=5, noun="지켜볼 것") if watch else "")
            + _title("영역") + go_card(rows)
            + dk.fold("영역별 자세히 보기", detail)
            + dk.guide("자료", "운영 기록 · GitHub 실행 목록 · 화면 파일 · 글 목록 · 기록 브랜치를 한 시간마다 읽어 만듭니다. "
                       "신고 · 가린 글 · 회원 · 메모는 화면을 열 때마다 새로 읽습니다."))


def regroup(now, today, parts):
    """옛 탭 조각(parts = {옛 탭 이름: h2 로 시작하는 HTML}) → 새 1단 탭 다섯.
    탭 세 층(가이드라인 12절): 1단 빨간 막대 탭 → 2단 테두리 탭(data-sub) → 3단 캡슐(data-sub3).
    발행 = 오늘 · 미국 · 한국 · 누적 · 전망 / 시스템 = 화면 · 수집 · AI · 한도 · 기록 / 회원 = 회원 · 신고 · 가린 글 / 관리 = 메모."""
    ot_head, ot_subs = _split_subs(parts["발행 시간"])   # 머리 = `기준 시각에 나갔나?` + 시장별 오늘 상태, 조각 = 미국 · 한국 · 누적
    runs_btn = (f'<div style="margin:12px 0 0;"><a href="/runs" data-row-link="1" style="display:flex;justify-content:space-between;align-items:center;gap:8px;box-sizing:border-box;height:38px;padding:8px 12px;'
                f'border:1px solid #E2E8F0;border-radius:8px;background:#fff;color:#111;font-size:14px;line-height:20px;font-weight:700;text-decoration:none;">'
                f'<span>날짜별 실행 보기</span>{dk.OUT_ICON}</a></div>')   # div 로 감싼다 — 서브탭의 hidden 이 먹게
    publish = (dk.h2("발행", tab="발행", line=False) + ot_head
               + dk.sub_label("오늘") + _flat(parts["발행"]) + runs_btn
               + "".join(x.replace("<div ", '<div data-sub="1" ', 1) for x in ot_subs)
               + dk.sub_label("전망") + _flat(parts["전망"]))
    system = (dk.h2("시스템", tab="시스템", line=False)
              + "".join(dk.sub_label(n) + _flat(parts[k]) for n, k in (("화면", "화면"), ("수집", "수집"), ("AI", "AI"), ("한도", "리스크"), ("기록", "기록"))))
    b_head, b_subs = _split_subs(parts["댓글"])   # 조각 = 가려진 글 · 확인할 신고 (+ 맨 끝 카드 조각 자리)
    people = (dk.h2("회원", tab="회원", line=False)
              + dk.sub_label("회원") + _cut_h2(parts["회원"]).replace(' data-sub="1"', "")
              + dk.sub_label("신고") + b_head + (b_subs[1] if len(b_subs) > 1 else "")
              + dk.sub_label("가린 글") + (b_subs[0] if b_subs else ""))
    manage = dk.h2("관리", tab="관리", line=False) + _cut_h2(parts["메모"])
    return today + publish + system + people + manage


# 운영 화면에만 있는 CSS — 2단 탭(테마가 data-sub 로 만든 .rt-sub)을 테두리 탭 꼴로(종목 모아보기 .seg-row.sl-joined 와 같은 값).
# 1단 탭 바로 아래 = 높이 34 · 글자 14 / 위에 다른 내용이 낀 줄(data-mid) = 콘텐츠 탭 꼴 높이 44 · 글자 15 · 위아래 12. 3단 = 회색 바탕 캡슐(테마 .mkt-tabs).
OPS_CSS = (".rt-sub{display:flex;gap:0!important;margin:0 0 12px;border-bottom:0;overflow-x:auto;scrollbar-width:none}.rt-sub::-webkit-scrollbar{display:none}"
           ".rt-sub[data-mid]{margin:12px 0}"
           ".rt-sub .rt-subtab{flex:1 0 auto;position:relative;margin:0;padding:6px 14px;border:1px solid #E2E8F0;border-radius:0;background:#fff;color:#4B5563;"
           "font-size:14px;line-height:20px;font-weight:400;text-align:center}"
           ".rt-sub .rt-subtab+.rt-subtab{margin-left:-1px}"
           ".rt-sub .rt-subtab:first-child{border-radius:7px 0 0 7px}.rt-sub .rt-subtab:last-child{border-radius:0 7px 7px 0}"
           '.rt-sub .rt-subtab[aria-selected="true"]{z-index:1;color:#111;font-weight:700;border-color:#111}'
           ".rt-sub[data-mid] .rt-subtab{padding:11px 14px;font-size:15px;line-height:20px}"
           ".ops-sw{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:16px 0 12px}"
           ".ops-sw .mkt-tabs{margin:0;min-width:0;overflow-x:auto;scrollbar-width:none}.ops-sw .mkt-tabs::-webkit-scrollbar{display:none}"
           ".ops-sw .mkt-tabs .seg{flex:none;white-space:nowrap}.ops-sw>span{flex:none;font-size:0!important;margin-right:0!important}"   # 캡슐 옆 툴팁은 아이콘만(글자 `읽는 법` 은 숨김 — 캡슐 셋과 한 줄에 들게)
           ".ops-off{display:none!important}")

OPS_JS = """(function(){
  function nm(x){return x.textContent.replace(/\\(.*\\)$/,'').replace(/\\s*\\d+명$/,'').trim();}
  function pick(cls,name){var b=[].slice.call(document.querySelectorAll(cls)).filter(function(x){return (cls==='.rt-tab'||x.offsetParent!==null)&&nm(x)===name;})[0];if(b)b.click();return !!b;}
  function on(cls){var b=[].slice.call(document.querySelectorAll(cls)).filter(function(x){return x.offsetParent!==null&&x.getAttribute('aria-selected')==='true';})[0];return b?nm(b):'';}
  function mem(){try{return JSON.parse(sessionStorage.getItem('ops-nav')||'{}')||{};}catch(e){return {};}}
  function keepNav(){var t=on('.rt-tab');if(!t)return;var m=mem(),o=m[t]||{caps:{}},s=on('.rt-subtab'),c=on('.ops-sw .seg');if(s)o.sub=s;if(c)o.caps[s||'']=c;m[t]=o;try{sessionStorage.setItem('ops-nav',JSON.stringify(m));}catch(e){}}
  function back(){var q=new URLSearchParams(location.search),one=q.has('member')||q.has('u'),lst=q.has('mr')||q.has('mp'),o=mem()[on('.rt-tab')]||{caps:{}};
    var s=q.get('sub')||((one||lst)?'회원':'')||o.sub||'';if(s)pick('.rt-subtab',s);sync();
    var k=(o.caps||{})[s||on('.rt-subtab')]||'',c=(!one&&lst)?((q.has('sub')&&k)||'새 가입'):k;if(c)pick('.ops-sw .seg',c);sync();keepNav();
    if(!one&&lst)toList();}
  function toList(){var m=document.querySelector('[data-mperiod]'),t=m&&m.previousElementSibling;if(t&&t.tagName==='STYLE')t=t.previousElementSibling;t=t||m;if(!t||t.offsetParent===null)return;
    var h=document.querySelector('.pr-sticky'),b=document.querySelector('.rt-tab').closest('.rt-tabs').parentNode,top=(h?h.getBoundingClientRect().height:0)+b.getBoundingClientRect().height+14;
    window.scrollTo(0,Math.max(0,t.getBoundingClientRect().top+window.pageYOffset-top));}
  function go(tab,sub){if(tab)pick('.rt-tab',tab);if(sub)setTimeout(function(){pick('.rt-subtab',sub);sync();},0);window.scrollTo(0,0);}
  var rows=[];
  function ends(){[].forEach.call(document.querySelectorAll('[data-end-right]'),function(x){if(x.offsetParent!==null&&!x.getAttribute('data-end-done')){x.scrollLeft=x.scrollWidth;x.setAttribute('data-end-done','1');}});}
  function sync(){rows.forEach(function(r){r.row.classList.toggle('ops-off',r.items[0].head.hidden);});ends();}
  function isQ(n){return !!n&&n.tagName==='DIV'&&!n.hasAttribute('data-cards')&&!!n.firstElementChild&&n.firstElementChild.matches('details[data-acc]');}
  function build(){
    var groups=[],cur=null,last=null;
    [].slice.call(document.querySelectorAll('[data-sub3]')).forEach(function(h){
      var p=h.parentNode,k=h;while(k.previousElementSibling&&!k.previousElementSibling.hasAttribute('data-sub')&&k.previousElementSibling.tagName!=='H2')k=k.previousElementSibling;
      var owner=k.previousElementSibling||p;
      if(owner!==last){cur={items:[]};groups.push(cur);last=owner;}
      var it={head:h,nodes:[]},n=h.nextElementSibling;
      while(n&&!n.hasAttribute('data-sub3')&&!n.hasAttribute('data-sub')&&n.tagName!=='H2'&&!n.classList.contains('rt-sub')){it.nodes.push(n);n=n.nextElementSibling;}
      cur.items.push(it);
    });
    groups.forEach(function(g){
      if(g.items.length<2)return;
      var first=g.items[0].head,own=false;
      g.items.forEach(function(it,i){if(!i)return;var pv=g.items[i-1].nodes,q=pv[pv.length-1];if(isQ(q)&&q.nextElementSibling===it.head){pv.pop();it.nodes.unshift(q);own=true;}});
      if(own&&isQ(first.previousElementSibling)){first=first.previousElementSibling;g.items[0].nodes.unshift(first);}
      var row=document.createElement('div');row.className='ops-sw';
      var box=document.createElement('div');box.className='mkt-tabs seg-row';box.setAttribute('role','tablist');row.appendChild(box);
      function sel(i){g.items.forEach(function(it,j){it.b.setAttribute('aria-selected',String(i===j));it.nodes.forEach(function(n){n.classList.toggle('ops-off',i!==j);});if(it.tip)it.tip.classList.toggle('ops-off',i!==j);});ends();}
      g.items.forEach(function(it,i){
        var name=(it.head.querySelector('span > span')||it.head).textContent.trim();
        var b=document.createElement('button');b.className='seg';b.type='button';b.setAttribute('role','tab');b.textContent=name;b.onclick=function(){sel(i);};box.appendChild(b);it.b=b;
        var tip=it.head.querySelector('span > span + span');if(tip){it.tip=tip;row.appendChild(tip);}
        it.head.style.display='none';
      });
      first.parentNode.insertBefore(row,first);
      if(own)row.style.marginTop='0';
      g.row=row;rows.push(g);sel(0);
    });
    sync();
  }
  document.addEventListener('click',function(e){
    var a=e.target.closest&&e.target.closest('[data-go]');
    if(a){e.preventDefault();var p=a.getAttribute('data-go').split('|');go(p[0],p[1]);return;}
    if(e.target.closest&&e.target.closest('.rt-tab,.rt-subtab,.ops-sw .seg'))setTimeout(function(){sync();keepNav();},0);
  });
  document.addEventListener('change',function(){setTimeout(ends,0);});
  window.addEventListener('load',function(){build();setTimeout(back,0);});
})();"""   # 3단 캡슐 줄 만들기(소제목 바로 앞 질문 카드는 그 캡슐에 딸림) · 옆으로 넘기는 표는 처음에 최신 쪽 · `오늘` 줄에서 그 탭으로 가기 · 화면이 새로 열려도 보던 2단 탭 · 캡슐로(주소가 정한 자리 먼저 — 기간 · 쪽 = `회원` 의 `새 가입`, 그다음 이 창에서 마지막에 고른 자리 · `회원 목록으로`(sub 가 붙은 주소)는 보던 캡슐 먼저) · 기간 · 쪽으로 열면 `가입한 기간으로 보기` 목록까지 내려 줌 — 운영 화면에만 있는 코드(테마는 탭을 두 층까지만 만들고 서브탭을 주소에 남기지 않는다)


def shell(body, now, title="운영 현황"):
    """블로그 테마 CSS · JS 로 감싼 한 페이지 (dk.write_mock 과 같은 추출, 목업 표시 · 공유 위젯 없음). title = 운영 현황 · 발행 시간(/ontime)."""
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    css = re.search(r"<b:skin version='1.0'><!\[CDATA\[(.*?)\]\]></b:skin>", idx, re.S).group(1)
    js = re.findall(r"//<!\[CDATA\[(.*?)//\]\]>", idx, re.S)   # 테마 스크립트 전부 — 본체 · 검색(검색 버튼 자리) · PC 배치(오른쪽 메뉴 · 본문 글자, 12-23)
    foot = (f'<p style="margin:24px 0 0;font-size:14px;line-height:20px;color:#6B7280;">{now.month}.{now.day} {now:%H:%M} 만듦 · '
            + ('<a href="/">운영 현황</a>' if title != "운영 현황" else '<a href="/ontime">발행 시간 한 장으로</a>')
            + ' · <a href="/logout">로그아웃</a></p>')
    # 머리 줄 · 전체 메뉴 = 블로그와 같은 것(12-23) — PC 에서 위 로고 줄 · 오른쪽 메뉴 · 본문 외곽선 없음이 다른 글 화면과 같게. 운영 주소(ops)라 블로그 링크는 절대 주소로
    head = re.search(r"<header class='navbar'>.*?</header>", idx, re.S).group(0)
    head = re.sub(r"<b:comment>.*?</b:comment>", "", head, flags=re.S)
    head = re.sub(r"<b:attr[^>]*/>", "", head)
    head = re.sub(r"</?b:(section|widget|includable)[^>]*>", "", head)
    head = head.replace("expr:href='data:blog.homepageUrl'", "href='" + BLOG + "/'")
    head = re.sub(r"(href|action)='/", lambda m: m.group(1) + "='" + BLOG + "/", head)
    assert "expr:" not in head and "<b:" not in head, "머리 줄에 블로거 식이 남음"
    return ('<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<meta name="robots" content="noindex,nofollow"><title>{title}</title><style>{css}</style>'
            f'<style>.title-share{{display:none!important}}{OPS_CSS}</style></head>'   # 공유 버튼 없음 — 관리자 화면은 공유할 곳이 아니다
            f'<body class="item-view no-dashboard pc-menu-right">{head}<main class="main-content"><div class="post-shell"><article class="post-outer-container"><div class="post">'
            f'<h3 class="post-title">{title}</h3><div class="post-body entry-content">{body}{foot}</div></div></article></div></main>'
            + ''.join(f'<script>{x}</script>' for x in js) + f'<script>{OPS_JS}</script></body></html>')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state-heads", help="상태 저장소 브랜치 → 마지막 커밋 ISO 시각 JSON (워크플로가 만든다)")
    ap.add_argument("--upload", action="store_true", help="KV dash:html · dash:hist · dash:ontime(+ ontime-why) 으로 올린다")
    a = ap.parse_args()
    now = now_kst()
    I = Issues()
    today, yday = now.date().isoformat(), (now.date() - dt.timedelta(days=1)).isoformat()
    recs2, err = safe(kv_records, [yday, today])
    if err:
        print(f"[ops] 운영 기록 읽기 실패 {err}")
    recs_today = None if recs2 is None else [x for x in recs2 if str(x.get("started", ""))[:10] == today]
    runs, err = safe(load_runs, now)
    if err:
        print(f"[ops] 실행 목록 읽기 실패 {err}")
    heads = None
    if a.state_heads and os.path.exists(a.state_heads):
        heads = json.load(open(a.state_heads, encoding="utf-8"))

    # 발행 시간(/ontime) — 약속 시각에 글이 나갔나, 어긴 횟수 누적. 요약 탭 맨 위 칸 · 할 일에도
    ontime_page = None
    why_cache = (safe(kv_get_json, "dash:ontime-why")[0] or {}) if kv_conf() else {}   # 지난 날 늦은 원인 — 바뀌지 않으므로 다시 묻지 않는다 (GitHub API 아낌)
    got, err = safe(ontime.build, now, why_cache, recs2)   # 운영 기록 = 소리 없이 멈춘 스크립트 원인
    if got:
        ontime_body, ontime_tab, (ot_val, ot_sub, ot_today), why_cache = got   # 탭 = 운영 현황 안 `발행 시간`(요약 다음), 단독 페이지 /ontime 도 그대로
        I.area["발행 시간"] = (ot_val, ot_sub)
        for n, v, _, _ in ot_today:
            I.add(f"{n} 기준 시각", v, "늦은 원인은 시장 서브탭 `원인`", go=("발행", ""))   # 알림은 보내지 않는다 — 모든 건 페이지에서
        ontime_page = shell(dk.align_titles(dk.WRAP_OPEN + ontime_body + dk.WRAP_CLOSE), now, title="발행 시간")
    else:
        I.area["발행 시간"] = (warn("읽지 못함"), err[:60])
        ontime_tab = dk.h2("발행 시간", tab="발행 시간") + white_card([("발행 시간", warn("읽지 못함"), err[:60])])
        print(f"[ops] 발행 시간 만들기 실패 {err}")
    # 문법 검사(syntax-check.yml) — 마지막 검사가 실패면 할 일에
    sc, _ = safe(lambda: (gh("/actions/workflows/syntax-check.yml/runs", {"per_page": 1}).get("workflow_runs") or [None])[0])
    if sc and sc.get("conclusion") == "failure":
        I.add("파이썬 문법 검사 실패", warn("확인필요"), f"{sc.get('head_sha', '')[:8]} 푸시 · 이대로면 그 파일을 쓰는 실행이 멈춤")
    screen = screen_tab(now, I)
    publish = publish_tab(now, runs, recs_today, I)
    feeds, err = safe(kv_feeds)
    if err:
        print(f"[ops] 주기 자료 기록 읽기 실패 {err}")
    collect = collect_tab(recs_today, I, feeds, now)
    busy_hist = None
    if recs2 is not None:
        old_hist = (safe(kv_get_json, BUSY_KEY)[0] or {}) if kv_conf() else {}
        busy_hist = busy_merge(old_hist, recs2, [yday, today])
    busy, err = safe(busy_section, now, busy_hist or {}, why_cache) if busy_hist is not None else ("", None)
    if err:
        print(f"[ops] Gemini 혼잡 만들기 실패 {err}")
    ai = ai_tab(now, recs2, I, busy or "")
    record, hist = record_tab(now, heads, I)
    forecast = forecast_tab(now, I)
    fails, err = safe(week_fails, now)
    if err:
        print(f"[ops] 최근 7일 실패 읽기 실패 {err}")
    # KV 쓰기 추정 = 오늘 운영 기록 건수 + 대시보드(시간마다 4건) — 주기 자료 · 메모는 드물어 뺌
    kv_writes = None if recs_today is None else len(recs_today) + 5 * (now.hour + 1)   # dash:html · hist · ontime · ontime-why · gemini-busy
    risk = risk_tab(now, I, fails, kv_writes)
    memos = (safe(kv_memos)[0] or {}) if kv_conf() else None
    memo, n_open = memo_tab(memos)
    I.area["메모"] = ((warn(f"열림 {n_open}개"), "Claude 가 점검할 것") if n_open else (ok("없음"), "열린 메모 없음")) if memos is not None \
        else (idle("자료 없음"), "운영 화면(Worker)에서 봄")
    # 댓글 = 가려진 글 · 확인할 신고 — 숫자 · 목록은 Worker 가 페이지를 보낼 때 새 댓글 서버에서 바로 읽어 채운다(__BOARD_V__ · __BOARD_S__ · <!--BOARD_*-->)
    I.area["댓글"] = ("__BOARD_V__", "__BOARD_S__")
    board = MB.board_tab("<!--BOARD_HIDDEN-->", "<!--BOARD_REPORTS-->", "__BH_N__", "__BR_N__") + "<!--BOARD_TPL_SLOT-->"
    # 회원 = 요약 숫자 · 조치가 필요한 회원 · 회원 한 명 — 댓글과 같이 Worker 가 열 때 댓글 서버에서 바로 읽어 채운다(__MEM_* · <!--MEMBERS_*-->)
    I.area["회원"] = ("__MEM_V__", "__MEM_S__")
    members = MM.members_tab_tpl() + "<!--MEMBERS_TPL_SLOT-->"
    body = regroup(now, today_tab(now, I.todo, I.area), {"발행 시간": ontime_tab, "리스크": risk, "화면": screen, "발행": publish, "수집": collect, "AI": ai,
                                                         "기록": record, "전망": forecast, "댓글": board, "회원": members, "메모": memo})
    body = dk.align_titles(dk.WRAP_OPEN + body + dk.WRAP_CLOSE)
    html = dk.fix_colons(body) if hasattr(dk, "fix_colons") else body
    page = shell(html, now).replace("<!--MEMO_TPL_SLOT-->", memo_templates()).replace("<!--BOARD_TPL_SLOT-->", MB.board_tpl()).replace("<!--MEMBERS_TPL_SLOT-->", MM.members_tpl())   # 글자 다듬기(fix_colons) 뒤에 — 조각이 바뀌지 않게
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "ops.html"), "w", encoding="utf-8") as f:
        f.write(page)
    if ontime_page:
        with open(os.path.join(OUT, "ontime.html"), "w", encoding="utf-8") as f:
            f.write(ontime_page)
    print(f"[ops] output/ops.html {len(page) // 1024}KB · 손 {I.need} · 지켜볼 {I.watch}")
    if a.upload:
        if not kv_conf():
            sys.exit("[ops] OPS_CF 값이 없어 올리지 못함")
        kv_put("dash:html", page)
        kv_put("dash:hist", json.dumps(hist))
        if ontime_page:
            kv_put("dash:ontime", ontime_page)
            kv_put("dash:ontime-why", json.dumps(why_cache, ensure_ascii=False))
        if busy_hist is not None:
            kv_put(BUSY_KEY, json.dumps(busy_hist, ensure_ascii=False))
        print("[ops] KV dash:html 올림")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
