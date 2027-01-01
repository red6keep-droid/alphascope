"""발행 시간 — 모든 서비스의 기준 발행 시각과 실제 시각, 늦은 날은 왜 늦었는지.

    "독자들한테 공지한 시간… 약속한 발행 시간에 실패했으면 그 누적 그래프를 계속 그려줘."
    "우리 발행시간 체크 페이지에서 모든 서비스의 기준 발행시간을 알고 싶고 왜 기준시간에 발행이 안되는지 현황 파악하고 싶다."
    (독자에게 새 시각을 알리지는 않는다 — 내부 기준은 이 페이지에만)

비교 대상(헌법 제1조) = 서비스마다 기준 시각.
  - 독자 약속 = 독자에게 알린 시각(안내 상자 · 홈 카드). 페이지에 `독자 약속` 으로 표시
  - 내부 기준 = 알리지 않은 서비스 — 11-14~24 실제 시각을 보고 정한 `보통 끝나는 시각`. 페이지에 `내부 기준`
실제 시각 (모두 공개 기록 · AI 0):
  - 글 = Blogger 공개 피드 게시 시각
  - 화면 자료 = gh-pages 파일 커밋 시각(GitHub API) — 그 시각 뒤 첫 커밋
  - 간단 종목 = 그 시장 quick-data 실행이 끝난 시각(GitHub Actions, 5분 넘게 돈 성공 실행)
판정: 기준 + GRACE_MIN 분 안 = 정시 · 그 뒤 = 늦음 · 그날 없음 = 안 나감 · 오늘 기준 전 = 기다림 · EXCLUDE = 제외.
원인(늦음 · 안 나감만): 그날 맡은 워크플로 실행 기록(GitHub Actions)으로 —
  앞 단계 늦음(이어 붙는 서비스) · 실행 없음(예약이 안 옴) · 실패(실패한 단계 이름) · 늦게 시작(예약보다 N분) · 오래 걸림(가장 오래 걸린 단계)
  지난 날 원인은 바뀌지 않으므로 cache(KV dash:ontime-why)에 두고 다시 묻지 않는다.

    python experiments/ops-dashboard/ontime.py        → output/ontime.html (로컬 — GITHUB_TOKEN 이 있으면 원인까지)
"""
import datetime as dt
import os
import re
import sys

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import design_kit as dk  # noqa: E402
import mock_ops as M  # noqa: E402

QC = M.QC
esc, V = dk.esc, dk.violet
NOTE_C = dk.NOTE
ok, warn, idle, over, white_card, chart_top = M.ok, M.warn, M.idle, M.over, M.white_card, M.chart_top

BLOG = "https://www.newfact.app"
REPO = "red6keep-droid/alphascope"
KST = dt.timezone(dt.timedelta(hours=9))
UA = {"User-Agent": "alphascope-ops-dashboard"}
START = dt.date(2026, 11, 1)    # 기록 시작
GRACE_MIN = 10                  # 기준 시각 10분 뒤까지 정시 (`무렵`)
GRID_DAYS = 7                   # `최근` 표 날짜 칸 수 — 폰 폭. 지난 날 전부는 `원인` 탭 목록 · 누적 그래프에

import market_calendar as MC  # noqa: E402  장날 = 공용 장 달력 (이 실행엔 라이브러리가 없어 우리 표 + 평일 규칙)


def _us_day(d):
    """KST d 아침 미국 자료 = 전날(미국 날짜)이 미국 장날 — KST 화~토, 미국 휴장 다음 날 빼고."""
    p = d - dt.timedelta(days=1)
    return MC.is_session("us", p)


def _us_am_day(d):
    """미국 시황 아침 편 — 실제로 나온 날(11-21 토 · 11-23 월)에 맞춰 월~토."""
    return d.weekday() < 6 and MC.is_session("us", d - dt.timedelta(days=1 if d.weekday() else 3))


def _kr_day(d):
    return MC.is_session("kr", d)


def _every(d):
    return True


# ---------------------------------------------------------------- 서비스 표
# key · 이름 · 짧은 이름(표) · 기준 · 독자 약속인가 · 근거 · 시작일 · 날 · 자료 · 워크플로 · 예약 시작(KST) · 앞 단계 key
#   자료 = ("post", 라벨 고르기) · ("file", gh-pages 경로, 이 시각 뒤 첫 커밋) · ("run", 워크플로, run-name 끝)
SERVICES = [
    dict(key="news_am", name="홈 주요 뉴스 (아침)", short="뉴스 아침", at="07:00", reader=False, why="예약 06:45 · 보통 06:46 끝",
         since=dt.date(2026, 11, 14), due=_every, src=("file", "news.json", "05:00"), wf="news.yml", start="06:45"),
    dict(key="us_report", name="미국 증시 리포트", short="미국 리포트", at="08:00", reader=True, why="안내 상자 `아침 8시 무렵`",
         since=START, due=_us_day, src=("post", lambda e: "데일리 브리핑" in e["labels"]), wf="test-daily-report.yml", start="06:40"),
    dict(key="issue_am", name="Hot Issue (아침)", short="Hot Issue", at="08:00", reader=False, why="미국 종목 실행 안 · 보통 07:34~07:40",
         since=dt.date(2026, 11, 14), due=_every, src=("file", "issues.json", "05:00"), wf="nvda-report.yml", start="07:30", up="us_report"),
    dict(key="hypo_am", name="증시 전망 (아침 판정)", short="전망 아침", at="08:00", reader=False, why="미국 종목 실행 안 · 보통 07:34~07:40",
         since=dt.date(2026, 11, 14), due=_every, src=("file", "hypo.json", "05:00"), wf="nvda-report.yml", start="07:30", up="us_report"),
    dict(key="us_pages", name="미국 종목 페이지", short="미국 종목", at="08:00", reader=True, why="안내 상자 `아침 8시 무렵` · 검색 색인 커밋",
         since=dt.date(2026, 11, 14), due=_us_day, src=("file", "search/us.json", "05:00"), wf="nvda-report.yml", start="07:30", up="us_report"),
    dict(key="themes", name="테마 페이지", short="테마", at="08:10", reader=False, why="미국 종목 실행 끝 무렵 · 보통 08:05~08:13 · 바뀐 날만 올려 화~토만 셈",
         since=dt.date(2026, 11, 14), due=_us_day, src=("file", "themes.json", "05:00"), wf="nvda-report.yml", start="07:30", up="us_report"),
    dict(key="radar", name="주요 인물 발언", short="인물 발언", at="08:30", reader=False, why="미국 종목 뒤 이어 붙이기 · 보통 08:22~08:37",
         since=START, due=_every, src=("post", lambda e: "인물 발언" in e["labels"]), wf="people-radar.yml", start="08:00", up="us_pages"),
    dict(key="us_brief", name="미국 증시시황 (아침 편)", short="미국 시황", at="08:40", reader=True, why="홈 시황 카드 `08:40`",
         since=dt.date(2026, 11, 21), due=_us_am_day, src=("post", lambda e: "증시 시황" in e["labels"] and "미국 증시" in e["labels"]),
         wf="commentary.yml", start="08:40", up="us_report"),
    dict(key="quick_us", name="간단 종목 853 (미국)", short="간단 미국", at="09:00", reader=True, why="안내 상자 `아침 9시 무렵` (11.24 고침)",
         since=dt.date(2026, 11, 17), due=_us_day, src=("run", "quick-data.yml", "· us"), wf="quick-data.yml", start="08:20", up="us_pages"),
    # 새벽 받기 — 한국 간단 종목 DART · 정식 종목 매출 · 수주 읽기. 결과가 화면에 바로 안 보여도 안 돌면 화면이 지난 값으로 나간다.
    # GitHub 예약이 08~13시에 와 `Too late?` 로 받기를 건너뛰고도 `성공` 이던 날(11-21~24)을 잡는다 — 5분 넘게 돈 실행만 `받음`
    dict(key="kr_dart", name="한국 DART 새벽 받기", short="새벽 받기", at="06:00", reader=False, why="03:20 Worker 예약 · 02~06시 창 안에서만 받음",
         since=dt.date(2026, 11, 21), due=_every, src=("run", "quick-dart.yml", ""), wf="quick-dart.yml", start="03:20"),
    dict(key="kr_report", name="한국 증시 리포트", short="한국 리포트", at="16:30", reader=True, why="안내 상자 `오후 4시 30분 무렵`",
         since=START, due=_kr_day, src=("post", lambda e: "한국 증시 리포트" in e["labels"]), wf="kr-stocks.yml", start="15:50"),
    dict(key="kr_pages", name="한국 종목 페이지", short="한국 종목", at="16:30", reader=True, why="안내 상자 `오후 4시 30분 무렵` · 검색 색인 커밋",
         since=dt.date(2026, 11, 14), due=_kr_day, src=("file", "search/kr.json", "15:00"), wf="kr-stocks.yml", start="15:50"),
    dict(key="kr_home", name="한국 홈 시세", short="한국 홈", at="16:30", reader=False, why="한국 종목 실행 안 · kr.json",
         since=dt.date(2026, 11, 14), due=_kr_day, src=("file", "kr.json", "15:00"), wf="kr-stocks.yml", start="15:50"),
    dict(key="hypo_pm", name="증시 전망 (한국 판정)", short="전망 한국", at="16:40", reader=False, why="한국 장 마감 뒤 forecast-kr · 보통 16:08~16:29",
         since=dt.date(2026, 11, 17), due=_kr_day, src=("file", "hypo.json", "15:00"), wf="kr-stocks.yml", start="15:50"),
    dict(key="quick_kr", name="간단 종목 853 (한국)", short="간단 한국", at="17:00", reader=True, why="안내 상자 `오후 5시 무렵` (11.24 고침)",
         since=dt.date(2026, 11, 17), due=_kr_day, src=("run", "quick-data.yml", "· kr"), wf="quick-data.yml", start="16:40", up="kr_pages"),
    dict(key="kr_brief", name="한국 증시시황 (저녁 편)", short="한국 시황", at="21:00", reader=True, why="홈 시황 카드 `21:00`",
         since=dt.date(2026, 11, 20), due=_kr_day, src=("post", lambda e: "증시 시황" in e["labels"] and "한국 증시" in e["labels"]),
         wf="commentary.yml", start="17:00"),
    dict(key="news_pm", name="홈 주요 뉴스 (저녁)", short="뉴스 저녁", at="22:00", reader=False, why="예약 21:45 · 보통 21:46 끝",
         since=dt.date(2026, 11, 14), due=_every, src=("file", "news.json", "21:00"), wf="news.yml", start="21:45"),
]
BY_KEY = {s["key"]: s for s in SERVICES}

# 기준을 바꾼 이력 — 그 날짜 전은 옛 시각으로 판정 (기록을 고쳐 쓰지 않는다)
AT_BEFORE = {
    "kr_report": [(dt.date(2026, 11, 24), "16:10")], "kr_pages": [(dt.date(2026, 11, 24), "16:10")],   # 11-24 안내 4시 30분으로
    "us_report": [(dt.date(2026, 11, 25), "07:30")], "us_pages": [(dt.date(2026, 11, 25), "07:30")],   # 11-24 안내 아침 8시로
}

# 세지 않는 날 — (key, 날짜): 까닭
_BUG = "코드 오류(Python 3.10 SyntaxError)로 미국 리포트가 세 번 멈춤 — 사용자 제외"
EXCLUDE = {(k, dt.date(2026, 11, 24)): _BUG for k in ("us_report", "us_brief", "us_pages", "issue_am", "hypo_am", "themes", "radar", "quick_us")}


# 예약 시작을 바꾼 이력 — 원인 `늦게 시작` 을 그날 예약과 견준다 (cron-trigger · 워크플로 주석 기준)
START_BEFORE = {
    "kr_report": [(dt.date(2026, 11, 20), "16:10")], "kr_pages": [(dt.date(2026, 11, 20), "16:10")],   # 11-20 한국 실행 16:10 → 15:50
    "kr_home": [(dt.date(2026, 11, 20), "16:10")], "hypo_pm": [(dt.date(2026, 11, 20), "16:10")],
    "us_report": [(dt.date(2026, 11, 20), "07:00")],   # 11-20 미국 실행 한 줄로 — 07:00 → 06:40
    "quick_kr": [(dt.date(2026, 11, 20), "17:40")],
    "kr_dart": [(dt.date(2026, 11, 25), "03:25")],   # 11-24 까지 GitHub 예약 03:25 만, 11-25 부터 Worker 03:20
    "us_pages": [(dt.date(2026, 11, 20), "07:30")], "themes": [(dt.date(2026, 11, 20), "07:30")],   # 11-20 리포트 뒤 이어 붙기 — 예약(예비) 07:30 은 그대로, 보통 · 정시는 이날부터
}


def start_on(key, d):
    for until, old in START_BEFORE.get(key, []):
        if d < until:
            return old
    return BY_KEY[key]["start"]


def at_on(key, d):
    for until, old in AT_BEFORE.get(key, []):
        if d < until:
            return old
    return BY_KEY[key]["at"]


def _hhmm(x):
    return dt.time(int(x[:2]), int(x[3:]))


# ---------------------------------------------------------------- 자료 읽기
_TITLE_DATE = re.compile(r"(\d{4})년 (\d{1,2})월 (\d{1,2})일")
_TITLE_MD = re.compile(r"^(\d{1,2})\.(\d{1,2}) ")


def _date_by_title(e):
    """제목 날짜(`2026년 11월 21일` · `11.21 증시 시황`)가 있으면 그 날, 없으면 게시 KST 날짜."""
    m = _TITLE_DATE.search(e["title"])
    if m:
        return dt.date(int(m[1]), int(m[2]), int(m[3]))
    m = _TITLE_MD.match(e["title"])
    if m:
        y = e["pub"].year - (1 if e["pub"].month == 1 and int(m[1]) == 12 else 0)
        return dt.date(y, int(m[1]), int(m[2]))
    return e["pub"].date()


def fetch_posts(since):
    start = dt.datetime.combine(since - dt.timedelta(days=1), dt.time(), KST).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out, idx = [], 1
    for _ in range(40):
        r = requests.get(f"{BLOG}/feeds/posts/summary", params={"alt": "json", "max-results": 150, "published-min": start, "start-index": idx},
                         headers=UA, timeout=30)
        r.raise_for_status()
        es = (r.json().get("feed") or {}).get("entry") or []
        for e in es:
            pub = dt.datetime.fromisoformat(e["published"]["$t"]).astimezone(KST)
            link = next((x["href"] for x in e.get("link") or [] if x.get("rel") == "alternate"), "")
            out.append({"title": e["title"]["$t"], "labels": {c["term"] for c in e.get("category") or []}, "pub": pub, "url": link})
        idx += len(es)
        if not es:
            break
    return out


def _gh_headers():
    h = {"Accept": "application/vnd.github+json", **UA}
    if os.environ.get("GITHUB_TOKEN"):
        h["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    return h


def gh(path, params=None):
    r = requests.get(f"https://api.github.com/repos/{REPO}{path}", headers=_gh_headers(), params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def _t(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(KST)


def fetch_commits(path, since):
    out = []
    for page in range(1, 8):
        js = gh("/commits", {"sha": "gh-pages", "path": path, "since": f"{since - dt.timedelta(days=1)}T00:00:00Z", "per_page": 100, "page": page})
        out += [(_t(c["commit"]["committer"]["date"]), c.get("html_url", "")) for c in js]
        if len(js) < 100:
            break
    return out


def fetch_runs(wf, since):
    """워크플로 실행 — [{id, start, end, event, concl, title, url}] (created ≥ since 전날 KST)."""
    out = []
    for page in range(1, 11):
        js = gh(f"/actions/workflows/{wf}/runs", {"created": f">={since - dt.timedelta(days=1)}", "per_page": 100, "page": page})
        rs = js.get("workflow_runs") or []
        for r in rs:
            out.append({"id": r["id"], "start": _t(r.get("run_started_at") or r["created_at"]), "end": _t(r["updated_at"]), "event": r.get("event", ""),
                        "status": r.get("status"), "concl": r.get("conclusion") or "", "title": r.get("display_title") or "", "url": r.get("html_url", "")})
        if len(rs) < 100:
            break
    return out


# ---------------------------------------------------------------- 실제 시각
def actuals(svc, posts, commits, runs):
    """→ {날짜: (시각, 주소)} — 그날 첫 것."""
    kind = svc["src"][0]
    first = {}

    def put(d, t, url):
        if d not in first or t < first[d][0]:
            first[d] = (t, url)

    if kind == "post":
        for p in posts:
            if svc["src"][1](p):
                put(_date_by_title(p), p["pub"], p["url"])
    elif kind == "file":
        after = _hhmm(svc["src"][2])
        for t, url in commits.get(svc["src"][1]) or []:
            if t.time() >= after:
                put(t.date(), t, url)
    else:   # run — 그 시장 실행 가운데 5분 넘게 돈 성공 실행이 끝난 시각
        for r in runs.get(svc["src"][1]) or []:
            if r["title"].endswith(svc["src"][2]) and r["concl"] == "success" and (r["end"] - r["start"]).total_seconds() >= 300:
                put(r["end"].date(), r["end"], r["url"])
    return first


def judge(svc, first, now):
    """→ [(날짜, 상태, 실제 시각 | None, 늦은 분, 주소)]."""
    out, d = [], svc["since"]
    while d <= now.date():
        if svc["due"](d):
            t, url = first.get(d, (None, ""))
            if (svc["key"], d) in EXCLUDE:
                out.append((d, "skip", t, 0, url))
            else:
                promise = dt.datetime.combine(d, _hhmm(at_on(svc["key"], d)), KST)
                limit = promise + dt.timedelta(minutes=GRACE_MIN)
                if t:
                    late = round((t - promise).total_seconds() / 60)
                    out.append((d, "on" if t <= limit else "late", t, late, url))
                elif now <= limit:
                    out.append((d, "wait", None, 0, ""))
                else:
                    out.append((d, "miss", None, round((now - promise).total_seconds() / 60), ""))
        d += dt.timedelta(days=1)
    return out


# ---------------------------------------------------------------- 원인
TAGS = ["앞 단계 늦음", "Gemini 혼잡", "실행 없음", "수집기 부름 없음", "실패", "늦게 시작", "여유 부족", "오래 걸림", "다시 돌림", "원인 못 찾음"]


def _steps(run_id):
    js = gh(f"/actions/runs/{run_id}/jobs", {"per_page": 50})
    return [(j.get("name", ""), s) for j in js.get("jobs") or [] for s in j.get("steps") or []]


CALLED_SVCS = {"us_brief", "kr_brief"}   # 수집기가 글 저장 직후 블로그 commentary.yml 을 부르는 서비스 (실행 이름에 `collector`)
CALL_FROM = dt.date(2026, 11, 27)        # 수집기 부르기를 켠 날 — 그 전 실행 이름엔 부른 곳이 없다
CALLED = {}   # (서비스 key, 날짜) → "수집기 부름" · "안전망 실행" — build 가 채우고 `오늘` 줄에 붙인다
RESULTS = {}    # (서비스 key, 날짜) → (상태, 실제 시각, 늦은 분, 주소, 글 제목) — build 가 채운다. 운영 현황 AI 탭 `Gemini 혼잡` 이 다시 발행된 글을 보여 줄 때
REASONS = {}    # "key|날짜" → [태그, 글] — build 가 채운 늦음 · 안 나감 원인(오늘 것 포함)
OPS_RECS = []   # 운영 기록(KV ops:…) — build(…, recs) 가 채운다. 실행이 `성공` 인데 스크립트가 멈춘 것(continue-on-error)을 여기서 본다
# Gemini 혼잡(503) — 수집기가 시황 글을 쓰지 못하고 건너뛴 편. 시황 발행기가 운영 기록에 남기는 줄(publish_commentary BUSY_REASON)로 찾는다.
# 그 줄을 남기기 전의 날은 수집기 작업기록(12-04 집계: 503으로 빠진 편)을 그대로 옮긴다 — 11-24 아침은 코드 오류로 제외된 날
BUSY_LINE = "Gemini 혼잡으로 건너뜀"
BUSY_KNOWN = {("kr_brief", dt.date(2026, 11, 21)), ("us_brief", dt.date(2026, 11, 22)), ("us_brief", dt.date(2026, 11, 24)),
              ("kr_brief", dt.date(2026, 12, 3))}


def why(svc, d, st, t, res_by_key, runs):
    """늦음 · 안 나감 하나의 원인 → (태그 목록, 글). 실행 기록이 없으면 ([`원인 못 찾음`], …)."""
    tags, bits = [], []
    up = svc.get("up")
    if up:
        u = next((x for x in res_by_key.get(up, []) if x[0] == d), None)
        if u and u[1] in ("late", "miss", "skip"):
            tags.append("앞 단계 늦음")
            bits.append(f"앞 단계 {BY_KEY[up]['short']} " + (f"{_hm(u[2])}" if u[2] else "안 나감"))
    st_at = start_on(svc["key"], d)
    sched = dt.datetime.combine(d, _hhmm(st_at), KST)
    end = t or dt.datetime.combine(d, dt.time(23, 59), KST)
    rs = [r for r in runs.get(svc["wf"]) or [] if sched - dt.timedelta(hours=2) <= r["start"] <= end]
    if svc["src"][0] == "run":
        rs = [r for r in rs if r["title"].endswith(svc["src"][2])]
    if runs.get(svc["wf"]) is None:
        return (tags or ["원인 못 찾음"]), (" · ".join(bits) or "실행 기록을 읽지 못함")
    ids0 = {str(r["id"]) for r in rs}
    busy = (svc["key"], d) in BUSY_KNOWN or any(
        str(x.get("run_id")) in ids0 and any(BUSY_LINE in str(w.get("text", "")) for w in x.get("warnings") or []) for x in OPS_RECS)
    if svc["key"] in CALLED_SVCS and busy:
        tags.append("Gemini 혼잡")
        bits.append("수집기가 Gemini 503(혼잡)으로 글을 쓰지 못하고 그 편을 건너뜀" + (" — 다시 쓴 글이 늦게 나감" if t else ""))
    if svc["key"] in CALLED_SVCS and d >= CALL_FROM and not busy and not any("collector" in r["title"] for r in rs):
        # 수집 완료 즉시 발행 — 수집기가 블로그를 부르지 않았으면 Worker 안전망(08:40 · 17:00 · 21:00)으로만 나간다
        tags.append("수집기 부름 없음")
        bits.append("수집기가 글 저장 뒤 블로그를 부르지 않음(토큰 만료 · 수집기 실패 · 1차만 저장) — 정시 안전망 실행으로 나감")
    if not rs:
        tags.append("실행 없음")
        bits.append(f"{st_at} 예약 뒤 {svc['wf'].replace('.yml', '')} 실행이 없음")
        return tags, " · ".join(bits)
    # 실패 = 실패 · 시간 초과 · 5분 넘게 돌다 취소(겹친 실행이 곧바로 취소된 것은 빼고)
    bad = [r for r in rs if r["concl"] in ("failure", "timed_out") or (r["concl"] == "cancelled" and (r["end"] - r["start"]).total_seconds() >= 300)]
    ids = {str(r["id"]) for r in rs}
    soft = [x for x in OPS_RECS if str(x.get("run_id")) in ids and (x.get("exit") or {}).get("exception")]
    if soft and not bad:   # 실행은 성공인데 스크립트가 예외로 멈춤 — 11-23 한국 리포트 `abs(None)`
        x = soft[0]
        tags.append("실패")
        bits.append(f"실행은 성공이지만 `{x.get('script', '')}` 가 멈춤 — {str(x['exit']['exception'])[:120]}")
    if bad:
        r = bad[0]
        step = ""
        try:
            step = next((f"{s['name']}" for _, s in _steps(r["id"]) if s.get("conclusion") == "failure"), "")
        except Exception:  # noqa: BLE001
            pass
        word = {"failure": "실패", "cancelled": "취소", "timed_out": "시간 초과"}[r["concl"]]
        tags.append("실패")
        bits.append(f"{_hm(r['start'])} 실행 {word}" + (f" — `{step}`" if step else "") + (f" (모두 {len(bad)}번)" if len(bad) > 1 else ""))
    first = min(rs, key=lambda r: r["start"])
    gap = round((first["start"] - sched).total_seconds() / 60)
    if gap > 10 and "앞 단계 늦음" not in tags:
        tags.append("늦게 시작")
        bits.append(f"예약 {st_at} → 시작 {_hm(first['start'])} ({gap}분 늦음)"
                    + (" · 실행은 `성공` 이지만 할 일을 건너뜀(5분 안에 끝남)" if svc["src"][0] == "run" and not t
                       and all((r["end"] - r["start"]).total_seconds() < 300 for r in rs) else ""))
    good = [r for r in rs if r["concl"] == "success" and (not t or r["end"] >= t - dt.timedelta(minutes=5))]
    main = min(good, key=lambda r: r["start"]) if good else None
    if main and not bad:
        mins = round((main["end"] - main["start"]).total_seconds() / 60)
        if mins >= 20:
            slow = ""
            try:
                ss = [(s["name"], (_t(s["completed_at"]) - _t(s["started_at"])).total_seconds() / 60) for _, s in _steps(main["id"])
                      if s.get("started_at") and s.get("completed_at")]
                if ss:
                    n, m = max(ss, key=lambda x: x[1])
                    slow = f" — 가장 긴 단계 `{n}` {round(m)}분"
            except Exception:  # noqa: BLE001
                pass
            tags.append("오래 걸림")
            bits.append(f"{_hm(main['start'])} 시작 · {mins}분 걸림{slow}")
    # 여유 부족 — 예약 시작부터 기준까지 시간이 실행이 결과를 내는 데 걸린 시간보다 짧다 (11-20 전 한국 = 16:10 예약 · 16:10 약속)
    made = [r for r in rs if t and r["start"] <= t <= r["end"] + dt.timedelta(minutes=5)]
    rerun = bool(made) and made[0]["id"] != first["id"] and made[0]["start"] - first["start"] > dt.timedelta(minutes=30)
    if t and not bad and not rerun and gap <= 10:
        need = round((t - first["start"]).total_seconds() / 60)
        slack = round((dt.datetime.combine(d, _hhmm(at_on(svc["key"], d)), KST) - sched).total_seconds() / 60)
        if need > slack + GRACE_MIN:
            tags.append("여유 부족")
            bits.append(f"예약 {st_at} ~ 기준 {at_on(svc['key'], d)} 여유 {slack}분인데 결과까지 {need}분")
    if rerun:   # 결과가 나온 실행이 첫 실행이 아니면 — 다시 돌린 실행
        how = {"workflow_dispatch": "수동 · Worker", "schedule": "GitHub 예약", "workflow_run": "이어 붙이기"}.get(made[0]["event"], made[0]["event"])
        tags.append("다시 돌림")
        bits.append(f"{_hm(made[0]['start'])} 다시 돌린 실행({how})에서 나감")
    if not tags:
        tags.append("원인 못 찾음")
        bits.append(f"실행 {len(rs)}번 · 첫 시작 {_hm(first['start'])} — 실행은 제때였는데 결과가 늦음(게시 · 올리기 단계 확인)")
    pairs = sorted(zip(tags, bits), key=lambda x: TAGS.index(x[0]))   # 원인 순서 고정 — 앞 단계 · 실행 없음 · 실패 · 늦게 시작 · 여유 부족 · 오래 걸림 · 다시 돌림
    return [x[0] for x in pairs], " · ".join(x[1] for x in pairs)


# ---------------------------------------------------------------- 그리기 도우미
def _hm(t):
    return t.astimezone(KST).strftime("%H:%M")


def _md(d):
    return f"{d.month}.{d.day}"


def _late_text(m):
    return f"{m // 60}시간 {m % 60}분" if m >= 60 else f"{m}분"


def _pill(st, late):
    if st == "on":
        return ok("정시")
    if st == "late":
        return warn(f"{_late_text(late)} 늦음")
    if st == "miss":
        return warn("안 나감")
    if st == "skip":
        return idle("제외")
    return idle("기다림")


def _link(url, text):
    return f'<a href="{esc(url)}" style="color:inherit;">{esc(text)}</a>' if url else esc(text)


WEEK = "월화수목금토일"
GOOD, BAD, GRAY, LINE = "#15803D", "#C2410C", "#94A3B8", "#E2E8F0"


def _cell(x):
    """표 칸 — 실제 시각(누르면 글 · 커밋 · 실행), 색 = 판정."""
    if not x:
        return f'<span style="color:{LINE};">·</span>'
    d, st, t, m, url = x
    if st == "miss":
        return f'<span style="color:{BAD};font-weight:700;">없음</span>'
    if st == "wait":
        return f'<span style="color:{GRAY};">대기</span>'
    if st == "skip":
        return f'<span style="color:{GRAY};">{_link(url, _hm(t)) if t else "제외"}</span>'
    col = GOOD if st == "on" else BAD
    sub = f'<br><span style="font-size:11px;font-weight:400;">+{f"{m // 60}:{m % 60:02d}" if m >= 60 else f"{m}분"}</span>' if st == "late" else ""
    return f'<span style="color:{col};font-weight:{700 if st == "late" else 400};">{_link(url, _hm(t))}{sub}</span>'


DAY_COL = 48   # 날짜 칸 폭(폰 360 에서 다섯 칸이 딱 보임) — 넘치면 표만 옆으로 넘김(처음엔 최신 쪽 = 오른쪽 끝, 운영 화면 스크립트 data-end-right), 서비스 칸은 고정
NAME_COL = 90   # 서비스 칸 폭


def _grid_table(res, now, days):
    """줄 = 서비스(기준 시각 순), 칸 = 날짜(최신 오른쪽). 칸 폭 고정 · 옆으로 넘김 · 서비스 칸 고정 — 7일 표도 폰 폭에서는 넘긴다(시각 다섯 글자가 서로 붙지 않게)."""
    stick = "position:sticky;left:0;z-index:1;background:#fff;"
    th = (f'<th style="{stick}width:{NAME_COL}px;padding:8px 2px 8px 12px;text-align:left;font-weight:400;font-size:12px;line-height:16px;color:{NOTE_C};">서비스 · 기준</th>'
          + "".join(f'<th style="width:{DAY_COL}px;padding:8px 1px;text-align:center;font-weight:400;font-size:12px;line-height:16px;color:{"#111" if d == now.date() else NOTE_C};">'
                    f'{_md(d)}<br>{WEEK[d.weekday()]}</th>' for d in days))
    rows = ""
    for svc, ds in res:
        by = {x[0]: x for x in ds}
        mark = "" if svc["reader"] else f'<span style="color:{GRAY};"> 내부</span>'
        rows += (f'<tr><td style="{stick}border-top:1px solid {LINE};padding:7px 2px 7px 12px;font-size:13px;line-height:17px;color:#333;word-break:keep-all;">'
                 f'{esc(svc["short"])}<br><span style="font-size:11px;color:{NOTE_C};">{svc["at"]}{mark}</span></td>'
                 + "".join(f'<td style="border-top:1px solid {LINE};padding:7px 1px;text-align:center;font-size:12px;line-height:16px;white-space:nowrap;">{_cell(by.get(d))}</td>'
                           for d in days) + "</tr>")
    tbl = (f'<table style="display:table;width:{NAME_COL + DAY_COL * len(days)}px;min-width:100%;border-collapse:collapse;table-layout:fixed;">'
           f'<tr>{th}</tr>{rows}</table>')   # display:table — 테마 .post-body table{display:block} 이 표를 좁게 만든다
    tbl = f'<span data-end-right="1" style="display:block;overflow-x:auto;-webkit-overflow-scrolling:touch;">{tbl}</span>'
    return f'<div data-cards="1" style="margin:0 0 8px;"><span style="{dk.MULTI}">{tbl}</span></div>'


def grid(res, now, gid="ot"):
    """`7일` 표 + 월로 보기 버튼.
    버튼 = 7일 · 이번 달 · 지난 달들(기록 시작 START 부터, 최신 먼저). 월 표 = 그달 1일 ~ 말일(이번 달은 오늘까지), 옆으로 넘김.
    자바스크립트 없이 라디오 + CSS 로 바꾼다 — gid 는 시장 탭마다 달라야 한다(한 페이지에 둘)."""
    views = [("7일", [now.date() - dt.timedelta(days=i) for i in range(GRID_DAYS - 1, -1, -1)])]
    m = now.date().replace(day=1)
    while m >= START.replace(day=1):
        nxt = (m + dt.timedelta(days=32)).replace(day=1)
        end = min(nxt - dt.timedelta(days=1), now.date())
        views.append((f"{m.month}월" if m.year == now.year else f"{m.year % 100}년 {m.month}월",
                      [m + dt.timedelta(days=i) for i in range((end - m).days + 1)]))
        m = (m - dt.timedelta(days=1)).replace(day=1)
    css = (f".{gid} input{{position:absolute;opacity:0;pointer-events:none;}}.{gid} .otp{{display:none;}}"
           f".{gid} .otb label{{display:inline-block;margin:0 6px 0 0;padding:3px 10px;border:1px solid #D5DAE0;border-radius:8px;"
           f"font-size:13px;line-height:19px;font-weight:700;color:{NOTE_C};background:#fff;cursor:pointer;}}"
           + "".join(f"#{gid}-{k}:checked~.otps>.otp{k}{{display:block;}}"
                     f"#{gid}-{k}:checked~.otb label[for={gid}-{k}]{{color:#111;border-color:#111;box-shadow:0 0 0 1px rgba(17,17,17,.2);}}" for k in range(len(views))))
    radios = "".join(f'<input type="radio" name="{gid}" id="{gid}-{k}"{" checked" if k == 0 else ""}>' for k in range(len(views)))
    bar = (f'<div class="otb" style="margin:0 0 8px;padding-left:{dk.ALIGN_PX}px;">'
           + "".join(f'<label for="{gid}-{k}">{esc(nm)}</label>' for k, (nm, _) in enumerate(views)) + "</div>")
    panes = "".join(f'<div class="otp otp{k}">{_grid_table(res, now, ds)}</div>' for k, (_, ds) in enumerate(views))
    return f'<div class="{gid}"><style>{css}</style>{radios}{bar}<div class="otps">{panes}</div></div>'


DAYS = {_us_day: "화~토", _us_am_day: "월~토", _kr_day: "평일", _every: "매일"}
HOW = {"post": "글이 올라간 시각", "file": "화면 자료가 바뀐 시각", "run": "실행이 끝난 시각"}


def std_table(res, now):
    """기준 탭 표 — 기준 · 서비스(독자 약속 / 내부, 무엇으로 재나) · 요일 · 보통(최근 14일 가운데 값) · 정시(최근 14일). 기준 시각 순, 접지 않는다."""
    cut = now.date() - dt.timedelta(days=13)
    th = "".join(f'<th style="padding:8px 4px;{al}font-weight:400;font-size:12px;line-height:16px;color:{NOTE_C};">{h}</th>'
                 for h, al in (("기준", "text-align:left;padding-left:12px;width:54px;"), ("서비스", "text-align:left;"), ("요일", "text-align:center;width:42px;"),
                               ("보통", "text-align:center;width:46px;"), ("정시", "text-align:center;width:50px;padding-right:12px;")))   # 칸 폭 = 가장 긴 값(08:00 · 화~토 · 14/14)이 한 줄에 드는 값, 나머지는 서비스 이름에
    rows = ""
    for svc, ds in res:
        since = max([cut] + [u for u, _ in START_BEFORE.get(svc["key"], [])])   # 예약 시각이 바뀐 서비스는 바뀐 날부터 — 옛 일정 탓 주황이 섞이지 않게
        recent = [x for x in _counted(ds) if x[0] >= since]
        times = sorted(x[2].hour * 60 + x[2].minute for x in recent if x[2])
        med = f"{times[(len(times) - 1) // 2] // 60:02d}:{times[(len(times) - 1) // 2] % 60:02d}" if times else "—"
        a = svc["at"]   # 지금 기준만 — 옛 기준은 보이지 않는다
        lim = int(a[:2]) * 60 + int(a[3:]) + GRACE_MIN
        mcol = GOOD if times and times[(len(times) - 1) // 2] <= lim else (BAD if times else NOTE_C)
        n_on = sum(x[1] == "on" for x in recent)
        kind = ('<span style="color:#111;">독자 약속</span>' if svc["reader"] else f'<span style="color:{GRAY};">내부</span>')
        td = f'border-top:1px solid {LINE};padding:8px 4px;font-size:13px;line-height:19px;vertical-align:top;'
        rows += (f'<tr><td style="{td}padding-left:12px;font-weight:700;color:#111;white-space:nowrap;">{a}</td>'
                 f'<td style="{td}color:#333;word-break:keep-all;">{esc(svc["name"])}<br><span style="font-size:11px;line-height:17px;color:{NOTE_C};">{kind} · {HOW[svc["src"][0]]}</span></td>'
                 f'<td style="{td}text-align:center;color:#333;white-space:nowrap;">{DAYS.get(svc["due"], "")}</td>'
                 f'<td style="{td}text-align:center;color:{mcol};white-space:nowrap;">{med}</td>'
                 f'<td style="{td}text-align:center;padding-right:12px;color:#333;white-space:nowrap;">{f"{n_on}/{len(recent)}" if recent else "—"}</td></tr>')
    tbl = (f'<table style="display:table;width:100%;border-collapse:collapse;table-layout:fixed;"><tr>{th}</tr>{rows}</table>')
    return f'<div data-cards="1" style="margin:0 0 8px;"><span style="{dk.MULTI}">{tbl}</span></div>'


# ---------------------------------------------------------------- 페이지
def _counted(ds):
    return [x for x in ds if x[1] in ("on", "late", "miss")]


def summary(res, now, reasons=None):
    """운영 대시보드 요약 칸 · 할 일 · Slack — (값HTML, 보조, 오늘 어긴 것 [(이름, 라벨HTML, 알림 key, {line, cause})])."""
    reasons = reasons or {}
    today = []
    for svc, ds in res:
        for d, st, t, m, url in ds:
            if d != now.date() or st not in ("late", "miss"):
                continue
            k = f"{svc['key']}|{d}"
            a = at_on(svc["key"], d)
            what = f"{_hm(t)} 에 {_late_text(m)} 늦게 나감" if t else f"{_hm(now)} 까지 아직 없음"
            r = reasons.get(k)
            line = f"{svc['name']} — 기준 {a}" + ("" if svc["reader"] else " (내부)") + f" · {what}"
            today.append((svc["name"], _pill(st, m), k, {"line": line, "cause": r[1] if r else "원인을 아직 보지 않음"}))
    # 요약 칸 값 = 오늘 기준 — 11.1부터 쌓인 횟수가 오늘 문제처럼 주황으로 보이던 것.
    # 주황은 오늘 늦음 · 안 나감이 있을 때만. 누적은 보조 줄에 비교와 함께: 이번 달 1일부터 vs 지난달 같은 날까지(발행 시간 탭 그래프와 같은 비교 대상).
    td = now.date()
    wait = sum(1 for _, ds in res for x in ds if x[0] == td and x[1] == "wait")
    val = warn(f"오늘 {len(today)}개 늦음") if today else (idle(f"{wait}개 기다림") if wait else ok("오늘 정시"))
    m0 = td.replace(day=1)
    p0 = (m0 - dt.timedelta(days=1)).replace(day=1)
    p_end = p0.replace(day=min(td.day, (m0 - p0).days))   # 지난달이 더 짧으면 말일까지

    def bad_between(a, b):
        return sum(1 for _, ds in res for x in ds if a <= x[0] <= b and x[1] in ("late", "miss"))

    sub = f"{td.month}월 누적 {bad_between(m0, td)}번"
    sub += (f" · 지난달 같은 날까지 {bad_between(p0, p_end)}번" if p0 >= START
            else f" · 비교 대상 없음(기록이 {START.month}.{START.day}부터)")
    return val, sub, today


# 시장 — 탭 나누기. 홈 주요 뉴스(news.json) · Hot Issue · 전망 아침 · 테마 · 인물 발언은 미국 아침 실행이라 미국
KR_KEYS = {"kr_dart", "kr_report", "kr_pages", "kr_home", "hypo_pm", "quick_kr", "kr_brief"}


def market(svc):
    return "한국" if svc["key"] in KR_KEYS else "미국"


ORDER = {"miss": 0, "late": 1, "wait": 2, "on": 3, "skip": 4}


def today_rows(res, reasons, now):
    """오늘 — 문제(늦음 · 안 나감) 먼저, 그다음 기다림 · 정시 · 제외."""
    rows = []
    for svc, ds in res:
        x = next((x for x in ds if x[0] == now.date()), None)
        if not x:
            continue
        d, st, t, m, url = x
        a = at_on(svc["key"], d)
        if t:
            txt = f"기준 {a} → " + _link(url, _hm(t))
        elif st == "wait":
            left = round((dt.datetime.combine(d, _hhmm(a), KST) - now).total_seconds() / 60)
            txt = f"기준 {a} · " + (f"{_late_text(left)} 남음" if left > 0 else f"{GRACE_MIN}분 유예 중")
        else:
            txt = f"기준 {a} · 아직 없음"
        if CALLED.get((svc["key"], d)):
            txt += " · " + CALLED[(svc["key"], d)]
        r = reasons.get(f"{svc['key']}|{d}")
        if r:
            txt += " · " + esc(r[1])
        elif st == "skip":
            txt += " · " + esc(EXCLUDE[(svc["key"], d)])
        rows.append((ORDER[st], a, svc["name"] + ("" if svc["reader"] else " (내부 기준)"), _pill(st, m), txt))
    rows.sort(key=lambda r: (r[0], r[1]))
    return [r[2:] for r in rows]


def cause_parts(res, reasons, now):
    """원인별 횟수 · 늦은 날 하나하나 (최신 위)."""
    evs = []
    for svc, ds in res:
        for d, st, t, m, url in ds:
            if st in ("late", "miss"):
                tags, text = reasons.get(f"{svc['key']}|{d}", (["원인 못 찾음"], "실행 기록을 아직 보지 않음"))
                evs.append((d, at_on(svc["key"], d), svc, st, t, m, tags, text))
    evs.sort(key=lambda e: (e[0], e[1]), reverse=True)
    cut = now.date() - dt.timedelta(days=13)
    tally = []
    for tg in TAGS:
        n14 = sum(tg in e[6] for e in evs if e[0] >= cut)
        nall = sum(tg in e[6] for e in evs)
        if nall:
            tally.append((tg, V(f"{n14}번"), f"최근 14일 · 11.1부터 {nall}번"))
    ev_rows = [(f"{_md(d)} {svc['short']}", _pill(st, m), f"기준 {a} → " + (_hm(t) if t else "없음") + " · " + esc(text))
               for d, a, svc, st, t, m, tags, text in evs]
    return tally, ev_rows


def _note(text):
    """표 · 카드 아래 안내 글 — ⓘ + 14/20 회색(가이드라인 11절). text = HTML."""
    return M.note(text, margin="4px 0 12px", raw=True)


def thin_labels(labels, n=5):
    """촘촘한 선의 가로축 이름 — 처음 · 마지막과 그 사이를 고르게 나눈 n 개만 남기고 나머지는 빈 글자.
    양 끝 이름은 그림 안쪽으로 밀려 그려지므로, 이웃 이름과의 간격이 그림 폭의 23% 보다 좁으면 개수를 줄인다(폰 폭 360 에서 잰 값)."""
    last = len(labels) - 1
    if last < n:
        return list(labels)
    k = n - 1
    while k > 1 and (last // k) / last < 0.23:
        k -= 1
    keep = {round(j * last / k) for j in range(k + 1)}
    return [lb if i in keep else "" for i, lb in enumerate(labels)]


def _inner_title(t):
    """운영 현황 `발행` 탭 안, 시장 서브탭 안의 작은 제목 — data-sub3 = 운영 화면 스크립트가 캡슐 줄(3단)로 만든다. 스크립트가 없으면 그냥 제목."""
    return f'<div data-sub3="1" style="font-size:17px;line-height:25px;color:#111;font-weight:700;margin:20px 0 8px;">{esc(t)}</div>'


def market_tab(name, res, reasons, now, legend, in_tab=False):
    """시장 탭 — 서브탭 4개(오늘 · 7일 · 기준 · 원인). 탭 안 sub_label 은 테마가 서브탭으로 만든다 — 툴팁을 달면 이름에 붙어 나와 안내는 아래 줄로.
    in_tab=True = 운영 현황의 `발행 시간` 탭 안: 시장이 서브탭, 오늘 · 7일 · 기준 · 원인은 서브탭 안의 작은 제목으로 펼친다."""
    tally, ev_rows = cause_parts(res, reasons, now)
    tr = today_rows(res, reasons, now)
    head, T = (dk.sub_label(name), _inner_title) if in_tab else (dk.h2(name, tab=name), dk.sub_label)
    return (head
            + T("오늘") + white_card(tr or [("오늘 나올 것", idle("없음"), "오늘은 쉬는 날")], fold_at=5, noun="서비스")
            + T("7일") + grid(res, now, "ot-us" if name == "미국" else "ot-kr") + legend
            + T("기준") + std_table(res, now)
            + _note(f"기준 = 이 시각 + {GRACE_MIN}분 안에 나와야 정시. 보통 = 최근 14일 실제 시각의 가운데 값(초록 = 기준 안). 정시 = 최근 14일, 그날의 기준으로 셈. 실행 일정을 바꾼 서비스(11.20 한국 15:50 · 미국 이어 붙기)는 바꾼 날부터 셉니다.")
            + T("원인") + white_card(tally or [("늦은 일", ok("없음"), "")])
            + _note("원인별 횟수 — 한 번 늦은 데 원인이 둘이면 둘 다 셉니다. 아래는 늦은 날 하나하나(최신 위).")
            + white_card(ev_rows or [("늦은 날", ok("없음"), "")], fold_at=5, noun="건"))


def page_body(res, reasons, now, in_tab=False):
    """in_tab=False = 단독 페이지 /ontime (탭 미국 · 한국 · 누적). in_tab=True = 운영 현황 안 `발행 시간` 탭 하나(서브탭 미국 · 한국 · 누적)."""
    allc = [x for _, ds in res for x in _counted(ds)]
    late = sum(x[1] == "late" for x in allc)
    miss = sum(x[1] == "miss" for x in allc)
    lead = (f'<p data-seo-lead="1" style="{dk.SEO_LEAD}">{now.month}월 {now.day}일 {now:%H:%M} 기준, 서비스 {len(res)}개의 기준 시각 '
            f'{V(f"{len(allc)}번")} 가운데 정시 {V(f"{len(allc) - late - miss}번")}, 늦음 {V(f"{late}번")}, 안 나감 {V(f"{miss}번")}입니다.</p>')
    head = (f'<div style="display:flex;align-items:center;gap:8px;margin:0 0 12px;padding-left:{dk.ALIGN_PX}px;">'
            f'{dk.solid_icon("clock", M.OPS_COLOR)}'
            f'<span style="font-size:{dk.H2_SIZE};line-height:{dk.LH_H2};font-weight:700;color:#111;">기준 시각에 나갔나?</span></div>')
    by_mk = {mk: [(svc, ds) for svc, ds in res if market(svc) == mk] for mk in ("미국", "한국")}
    mk_rows = []
    for mk, sub in by_mk.items():
        c = [x for _, ds in sub for x in _counted(ds)]
        bad_today = sum(1 for _, ds in sub for x in ds if x[0] == now.date() and x[1] in ("late", "miss"))
        wait = sum(1 for _, ds in sub for x in ds if x[0] == now.date() and x[1] == "wait")
        val = warn(f"오늘 {bad_today}개 늦음") if bad_today else (idle(f"{wait}개 기다림") if wait else ok("오늘 정시"))
        mk_rows.append((f"{mk} ({len(sub)}개)", val, f"11.1부터 정시 {sum(x[1] == 'on' for x in c)}/{len(c)}"))
    top = dk.cards(lead + head + white_card(mk_rows))

    # 누적 = 이번 달 1일부터, 매달 새로 센다 — 끝없이 쌓으면 선이 위로만 가서 요즘 늘었는지 안 보인다.
    # 비교 대상 = 지난달 같은 날까지의 누적(모두). 지난달이 기록 시작(START) 전이면 비교 대상 없음. 날마다 판정 기록은 그대로 둔다 — 그래프 기간만 바꿈.
    m0 = now.date().replace(day=1)
    days = [m0 + dt.timedelta(days=i) for i in range((now.date() - m0).days + 1)]
    p0 = (m0 - dt.timedelta(days=1)).replace(day=1)
    p_len = (m0 - p0).days

    def bad_on(d, pred):
        return sum(1 for svc, ds in res if pred(svc) for x in ds if x[0] == d and x[1] in ("late", "miss"))

    def cum(pred, ds_):
        c, xs = 0, []
        for d in ds_:
            c += bad_on(d, pred) if d else 0
            xs.append(c)
        return xs

    series = [("모두", cum(lambda s: True, days), "#111827", "solid"), ("미국", cum(lambda s: market(s) == "미국", days), dk.CHART_SERIES[0], "solid"),
              ("한국", cum(lambda s: market(s) == "한국", days), dk.CHART_SERIES[1], "solid")]
    if p0 >= START:   # 지난달 k일까지 — 지난달이 더 짧으면 마지막 날 값 그대로
        series.append(("지난달 같은 날까지", cum(lambda s: True, [p0 + dt.timedelta(days=i) if i < p_len else None for i in range(len(days))]),
                       dk.CHART_CMP, "dash"))
        cmp_note = "비교 대상 = 지난달 같은 날까지의 누적(모두)"
    else:
        cmp_note = f"비교 대상 없음 — 기록이 {START.month}.{START.day}부터라 지난달이 없습니다"
    xlab = thin_labels([_md(d) for d in days])   # 가로축 = 카드 폭에 다 넣고(넘겨 보기 X) 날짜는 5개쯤만
    title = f"기준 시각을 넘긴 횟수 ({now.month}월 누적, 번)"
    if len(days) < 2:   # 1일 = 점 하나라 선을 못 그림
        cumc = white_card([(title, warn(f"{series[0][1][-1]}번") if series[0][1][-1] else ok("0번"), "오늘 1일 — 내일부터 선으로")])
    else:
        cumc = chart_top(dk.trend_card(title, xlab, series,
                                       lambda v: f"{v:.0f}", legend_note=f"늦음 + 안 나감 · 기준 {GRACE_MIN}분 뒤까지 정시", ends_only=True), top=0)
    cumc += _note(f"매달 1일부터 새로 셉니다. {cmp_note}. 지난 달들의 늦은 날 하나하나는 미국 · 한국 탭 `원인` 목록에 그대로 있습니다.")
    legend = _note(f'<span style="color:{GOOD};">초록 = 정시</span> · <span style="color:{BAD};font-weight:700;">주황 = 늦음 · 없음</span> · '
                   f'회색 = 제외 · 대기 · 점 = 나오지 않는 날. 시각을 누르면 그 글 · 커밋 · 실행이 열립니다. `내부` = 독자에게 알리지 않은 기준.')
    if in_tab:   # 운영 현황 머리 카드가 따로 있으므로 이 탭은 질문 줄 + 시장별 오늘 상태부터
        top = dk.h2("발행 시간", tab="발행 시간") + head + white_card(mk_rows)
        cum_head = dk.sub_label("누적")
    else:
        cum_head = dk.h2("누적", tab="누적")
    return (top
            + market_tab("미국", by_mk["미국"], reasons, now, legend, in_tab)
            + market_tab("한국", by_mk["한국"], reasons, now, legend, in_tab)
            + cum_head + cumc
            + dk.guide("판정", f"기준 시각 {GRACE_MIN}분 뒤까지 정시, 그 뒤는 늦음, 그날 결과가 없으면 안 나감입니다. 오늘 기준 전이면 세지 않습니다. "
                       "원인은 그날 맡은 GitHub 실행 기록으로 봅니다 — 앞 단계 늦음(이어 붙는 서비스) · 실행 없음 · 수집기 부름 없음(시황 — 수집기가 글 저장 뒤 블로그를 안 부름) · 실패(실패한 단계) · 늦게 시작(예약보다 10분 넘게) · "
                       "여유 부족(예약 ~ 기준 시간보다 실행이 오래 걸림) · 오래 걸림(20분 넘게, 가장 긴 단계) · 다시 돌림(첫 실행이 아닌 실행에서 나감). "
                       "Hot Issue 오후 · 방송 줄처럼 바뀐 날만 올리는 자료는 `안 나감`을 가릴 수 없어 넣지 않았습니다. "
                       "미국 탭 = 미국 장 마감 뒤 아침 실행(홈 뉴스 포함), 한국 탭 = 한국 장 마감 뒤."))


def build(now, cache=None, recs=None):
    """→ (단독 페이지 본문, 운영 현황 탭 본문, 요약, 원인 cache). cache = {"key|날짜": [태그, 글]} — 오늘이 아닌 날 원인은 다시 묻지 않는다."""
    cache = dict(cache or {})
    OPS_RECS[:] = recs or []
    posts = fetch_posts(START)
    commits = {p: fetch_commits(p, START) for p in sorted({s["src"][1] for s in SERVICES if s["src"][0] == "file"})}
    res = []
    run_cache = {}

    def runs_for(wf):
        if wf not in run_cache:
            try:
                run_cache[wf] = fetch_runs(wf, START)
            except Exception as e:  # noqa: BLE001
                print(f"[ontime] {wf} 실행 목록 못 읽음 {type(e).__name__}")
                run_cache[wf] = None
        return run_cache[wf]

    for svc in SERVICES:
        runs = {svc["src"][1]: runs_for(svc["src"][1])} if svc["src"][0] == "run" else {}
        res.append((svc, judge(svc, actuals(svc, posts, commits, runs), now)))
    res.sort(key=lambda r: r[0]["at"])
    CALLED.clear()
    for svc, ds in res:   # 수집 완료 즉시 발행 — 글을 낸 실행이 수집기가 부른 것인지(실행 이름), 정시 안전망인지
        if svc["key"] not in CALLED_SVCS:
            continue
        for d, st, t, m, url in ds:
            if not t or d < CALL_FROM:
                continue
            made = [r for r in runs_for(svc["wf"]) or [] if r["start"] <= t <= r["end"] + dt.timedelta(minutes=5)]
            if made:
                CALLED[(svc["key"], d)] = "수집기 부름" if "collector" in made[0]["title"] else "안전망 실행"
    res_by_key = {svc["key"]: ds for svc, ds in res}
    reasons = {}
    for svc, ds in res:
        for d, st, t, m, url in ds:
            if st not in ("late", "miss"):
                continue
            k = f"{svc['key']}|{d}"
            stale = (svc["key"], d) in BUSY_KNOWN and "Gemini 혼잡" not in (cache.get(k) or [[]])[0]   # 혼잡 원인을 넣기 전에 저장된 원인은 다시
            if k in cache and d < now.date() and not stale:
                reasons[k] = cache[k]
                continue
            rs = runs_for(svc["wf"])
            reasons[k] = list(why(svc, d, st, t, res_by_key, {svc["wf"]: rs}))
            if d < now.date() and rs is not None:
                cache[k] = reasons[k]
    titles = {p["url"]: p["title"] for p in posts}
    RESULTS.clear()
    RESULTS.update({(svc["key"], d): (st, t, m, url, titles.get(url, "")) for svc, ds in res for d, st, t, m, url in ds})
    REASONS.clear()
    REASONS.update(reasons)
    return page_body(res, reasons, now), page_body(res, reasons, now, in_tab=True), summary(res, now, reasons), cache


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    import build_ops as B
    now = dt.datetime.now(KST)
    body, _, (val, sub, today), cache = build(now)
    page = B.shell(dk.align_titles(dk.WRAP_OPEN + body + dk.WRAP_CLOSE), now, title="발행 시간")
    os.makedirs(B.OUT, exist_ok=True)
    with open(os.path.join(B.OUT, "ontime.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print(f"[ontime] output/ontime.html {len(page) // 1024}KB · {sub} · 원인 {len(cache)}건 저장할 것")
