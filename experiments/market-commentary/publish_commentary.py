"""AlphaScope 시황 해설 발행기.

수집기가 쓴 글 columns/{날짜}-{am|pm}(status ready, format story — News-doc 23절)을 읽어 검사하고, 배너를 그려 Blogger 에 공개 발행한다.
블로그 AI 0 — 글은 수집기가 쓰고, 여기서는 읽기 · 검사 · 그리기 · 발행만.

두 단계 (워크플로 commentary.yml 이 사이에 배너를 gh-pages 에 올린다):
    python experiments/market-commentary/publish_commentary.py prepare --slot am     # 읽기 · 검사 · 배너 · 본문 → output/publish/
    python experiments/market-commentary/publish_commentary.py publish --slot am     # 이미 발행됐나 확인 → Blogger 공개 발행

시험 (Firestore · Blogger 없이):
    python experiments/market-commentary/publish_commentary.py prepare --slot am --date 2026-11-18 --column-json 글.json

멈추는 규칙:
- 글이 없거나 status 가 ready 가 아니면(draft-test · skip) 조용히 끝 (exit 0, 수집기가 skip 이유를 남긴다).
- 일요일 아침 편은 없다(no_edition) — 토요일 미국장이 없어 묶음 파일을 만들지 않는다. 조용히 끝, 빠진 편 메우기도 보지 않는다.
- 발행 시각이 한참 지난 글은 내지 않는다(아침 12:00 · 저녁 23:59 KST 뒤) — 늦은 예비 실행이 지난 글을 뒤늦게 내지 않게(11-19 수집기 24절).
  단 수집기가 글을 막 저장하고 부른 실행은 마감 뒤라도 낸다 — 혼잡으로 건너뛴 편을 다시 쓴 글(늦은 발행).
- 검사에 걸리면 내지 않고 exit 1 (워크플로가 Slack 으로 알린다) — 독자가 먼저 보지 않게.
- 배너는 실패해도 글은 나간다(banner.py 가 기본 배너로 대신, 그것도 실패하면 배너 없이).

주간 시황(글에 kind = week-review · week-preview, News-doc 시황 57 · 58 · 69절):
- 자리 = 토 pm(한국 돌아보기) · 일 am(미국 돌아보기) · 일 pm(한국 미리 보기) · 월 am(미국 미리 보기). 주말 자리는 kind 가 붙은 글만 낸다.
- publishAt(토 09:00 · 일 07:00) 전에는 준비(검사 · 배너 · 본문)만 하고 내지 않는다 — 부르기 · 안전망 · 빠진 편 메우기 모두. 손 실행만 --force.
- 저녁 편 16:30 뒤 저장 검사 · 아침 편 1차 거르기는 kind 가 없는 글(평일)만. 화면 = weekly_render.render.
"""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(BASE, ".."))
sys.path.insert(0, os.path.join(BASE, "..", "daily-report"))
import famous_names as FN  # noqa: E402
import market_calendar as MCAL  # noqa: E402
import ops_log  # noqa: E402,F401  — 운영 기록(KV): 수집기가 혼잡으로 건너뛴 편 · 늦은 발행을 운영 현황 발행 시간 탭 원인 `Gemini 혼잡` 으로

KST = datetime.timezone(datetime.timedelta(hours=9))
RAW = "https://raw.githubusercontent.com/red6keep-droid/alphascope/gh-pages"
OUT = os.path.join(BASE, "output", "publish")
LATE = {"am": (12, 0), "pm": (23, 59)}   # 이 시각(KST) 뒤엔 그 편을 내지 않는다
# 저녁 편은 그날 이 시각(KST) 뒤에 저장된 글만 낸다 — 한국장 마감 재료 없이 낮에 미리 써진 rev
# (11-20 12:58 rev 1)가 17:00 · 21:00 에 나가지 않게. 수집기는 저장할 때마다 createdAt 을 서버 시각으로 새로 찍는다(= 그 rev 를 쓴 시각)
PM_MIN_WRITTEN = (16, 30)
BUSY_REASON = re.compile(r"호출 실패|503|혼잡|과부하")   # 수집기 skip 이유 가운데 Gemini 혼잡으로 보는 것 (수집기 24 · 44절: `호출 실패`)

# 검사 낱말 — 수집기도 거르지만 독자에게 나가기 전 마지막 한 번 (요청 문서 12절 Q13 · Q14, 메모 no-buy-sell-labels-computed)
ADVICE = re.compile(r"(?:매수|매도|사|팔|담으)세요|(?:매수|매도|투자|손절)하(?:세요|십시오|라)|비중을? ?(?:늘리|줄이)(?:세요|십시오)|추천합니다|권합니다|권유합니다|지금이 기회")
BAD_TITLE = re.compile(r"(폭망|대폭락 임박|무조건|100% 확실|확정적 상승|떡상|떡락)")


def log(msg):
    print(f"[시황 발행] {msg}", flush=True)


def kst_now():
    return datetime.datetime.now(KST)


def _get_json(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "alphascope"}), timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        log(f"못 받음 {url.rsplit('/', 1)[-1]} — {str(e)[:120]}")
        return None


def _exists(url):
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "alphascope"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status == 200
    except Exception:  # noqa: BLE001
        return False


def read_lists(slot):
    """종목 모아보기 목록 파일(간단 종목 실행이 매일 올림) — 종목 줄 가격 · 로고 · 업종 · 주소. 읽는 순서 = stock_lists.js 와 같다. 실패해도 글은 낸다(배지 · 가격 없이)."""
    m = "us" if slot == "am" else "kr"
    for url in (f"https://alpha-scope.pages.dev/{m}/_lists.json",
                f"https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@quick-{m}/{m}/_lists.json"):
        try:
            rows = (_get_json(url) or {}).get("rows") or []
            if rows:
                log(f"종목 목록 {len(rows)}줄 — {url}")
                return {str(r.get("t") or "").upper(): r for r in rows}
        except Exception as e:  # noqa: BLE001
            log(f"종목 목록 못 받음 {url}: {e}")
    return {}


def read_column(key):
    """수집기 Firestore columns/{key} — media_feed 와 같은 읽기 전용 키(YTB_FIRESTORE_KEY). 읽기 1건."""
    import media_feed
    snap = media_feed._client().collection("columns").document(key).get()
    return snap.to_dict() if snap.exists else None


# ── 검사 ────────────────────────────────────────────────────────────

def _num(s):
    return float(s.replace(",", ""))


def no_edition(day, slot):
    """그 편이 원래 없는 날이면 이유, 아니면 None.
    일요일 아침 편 = 토요일 미국장이 없어 묶음 파일(briefing/{날짜}-am.json)을 만들지 않는다 — build_briefing 은 화~토 아침
    미국 리포트 실행과 토요일 실행의 월요일 묶음(Q18)만 만든다. 미국 휴장 다음 날 아침(11-27)은 묶음이 있어 여기에 넣지 않는다.
    수집기는 일요일 아침에도 글을 ready 로 써서, 11-29 am 이 검사(묶음 파일 없음)에 걸리고 빠진 편 메우기가 실행마다 다시 불러
    Slack 실패 알림이 7번 갔다(11-29~30)."""
    d = datetime.date.fromisoformat(day)
    if slot == "am" and d.weekday() == 6:
        return "일요일 아침 편 — 토요일 미국장이 없어 묶음 파일이 없는 날"
    # 저녁 편 = 한국장 마감 글. 주말 · 한국 휴장일은 KR Stocks(15:50)가 묶음을 만들지 않는다.
    # 주간 시황(토 · 일 pm = 주간 한국 편)을 붙일 때 이 줄을 글의 kind 로 가른다.
    if slot == "pm" and not MCAL.is_session("kr", d):
        return "한국장이 없는 날 저녁 편 — 묶음 파일을 만들지 않는 날"
    return None


def weekly_slot(day, slot):
    """주간 시황 주말 자리 — 토 pm(한국 돌아보기) · 일 am(미국 돌아보기) · 일 pm(한국 미리 보기). 평일 편이 없는 자리라
    no_edition 이 걸려도 글을 읽어 kind 가 붙어 있으면 낸다(월 am 미국 미리 보기는 평일 자리 그대로)."""
    wd = datetime.date.fromisoformat(day).weekday()
    return (wd == 5 and slot == "pm") or wd == 6


def weekly_on():
    """블로그 쪽 주간 발행 스위치 — 저장소 변수 COMMENTARY_WEEKLY_PUBLISH = 1 (워크플로가 WEEKLY_PUBLISH 로 넘김). 꺼져 있으면 정시 · 부르기 · 메우기가
    주간 글을 내지 않는다(사람이 손으로 돌린 준비만 됨). 켜는 날 = 수집기 COMMENTARY_WEEKLY 와 같은 날(59절)."""
    return os.environ.get("WEEKLY_PUBLISH", "").strip().lower() in ("1", "true", "on")


def is_weekly(col):
    return bool(col) and col.get("kind") in ("week-review", "week-preview")


def _publish_at(col):
    """publishAt(KST ISO) → 시각. 없거나 못 읽으면 None(= 바로 낼 수 있음)."""
    v = (col or {}).get("publishAt")
    if isinstance(v, datetime.datetime):
        return v if v.tzinfo else v.replace(tzinfo=KST)
    try:
        t = datetime.datetime.fromisoformat(str(v))
        return t if t.tzinfo else t.replace(tzinfo=KST)
    except (TypeError, ValueError):
        return None


INDEX_SYMBOLS = {"kr": (("코스피", "^KS11"), ("코스닥", "^KQ11")), "us": (("S&P 500", "^GSPC"), ("나스닥", "^IXIC"))}


def index_bars(market):
    """주간 돌아보기 머리 봉차트 재료 — 두 지수 1년 일봉 {이름: [[날짜, 시, 고, 저, 종, 거래량]]}(야후, 요청 2건). 못 받으면 None(봉차트 없이 낸다)."""
    try:
        import yfinance as yf
        out = {}
        for name, sym in INDEX_SYMBOLS[market]:
            df = yf.Ticker(sym).history(period="1y", interval="1d", auto_adjust=False)
            rows = [[i.strftime("%Y-%m-%d"), round(float(r["Open"]), 2), round(float(r["High"]), 2), round(float(r["Low"]), 2), round(float(r["Close"]), 2), int(r["Volume"]) if r["Volume"] == r["Volume"] else 0]
                    for i, r in df.iterrows() if r["Close"] == r["Close"]]
            if len(rows) < 20:
                log(f"지수 일봉 모자람 {name} {len(rows)}개 — 봉차트 없이")
                return None
            out[name] = rows
        log("지수 1년 일봉 " + " · ".join(f"{k} {len(v)}개" for k, v in out.items()))
        return out
    except Exception as e:  # noqa: BLE001
        log(f"지수 일봉 못 받음 — 봉차트 없이 ({str(e)[:100]})")
        return None


def check_weekly(col, b, day, slot):
    """주간 글 검사 — 빈 칸 · 편 짝 · 권유 말투 · 제목 금지 낱말. 숫자는 수집기가 주간 묶음과 대조해 쓴다(58 · 70절)."""
    bad = []
    if col.get("format") != "story":
        bad.append(f"format {col.get('format')!r} — story 만 낸다")
    if col.get("date") != day or col.get("slot") != slot:
        bad.append(f"날짜 · 편이 다름 {col.get('date')}-{col.get('slot')}")
    for k in ("title", "overview"):
        if not str(col.get(k) or "").strip():
            bad.append(f"빈 칸 {k}")
    if not [d for d in col.get("drivers") or [] if d.get("heading") and d.get("body")]:
        bad.append("한 주 분석 · 이번 주 볼 것 없음")
    if not b:
        bad.append("묶음 파일 없음 — 주간 묶음(토요일 아침 미국 리포트 실행) 확인")
    elif b.get("kind") != col.get("kind") or not (b.get("week") or {}).get("indices"):
        bad.append(f"주간 묶음 짝이 다름 — 묶음 {b.get('kind')!r} · 글 {col.get('kind')!r}")
    texts = [("제목", col.get("title")), ("한눈에 보기", col.get("overview")), ("업종 한 줄", col.get("takeaway")),
             ("금요일 밤 미국장", (col.get("tail") or {}).get("body")), ("실적 한 줄", col.get("earnings_note"))]
    texts += [(f"분석 {i}", f'{d.get("heading", "")} {d.get("body", "")}') for i, d in enumerate(col.get("drivers") or [], 1)]
    texts += [("요일 한 줄", " ".join(str(v) for v in (col.get("day_notes") or {}).values()))]
    texts += [("전문가 의견", " ".join(f'{x.get("said", "")} {x.get("line", "")} {x.get("result", "")} {x.get("check", "")}' for x in (col.get("thoughts") or []) + (col.get("views") or [])))]
    texts += [("일정과 닿는 업종", " ".join(str(x.get("why") or "") for x in col.get("watch") or []))]
    texts += [("넘어온 질문 · 기록", " ".join(str(v) for v in list((col.get("carry") or {}).values()) + list((col.get("records_notes") or {}).values())))]
    for where, t in texts:
        m = ADVICE.search(str(t or ""))
        if m:
            bad.append(f"권유 말투 ({where}): {m.group(0)}")
    m = BAD_TITLE.search(str(col.get("title") or ""))
    if m:
        bad.append(f"제목 금지 낱말: {m.group(0)}")
    return bad


def check(col, briefing, day, slot):
    """문제 목록(빈 목록 = 통과). 숫자는 묶음에 있는 것만 대조한다(Q9) — 지수 줄 · 업종 표."""
    bad = []
    if col.get("format") != "story":
        bad.append(f"format {col.get('format')!r} — story 만 낸다")
    if col.get("date") != day or col.get("slot") != slot:
        bad.append(f"날짜 · 편이 다름 {col.get('date')}-{col.get('slot')}")
    for k in ("title", "overview"):   # market · oneLine 은 화면에 쓰지 않는다 (2026-11-19 새 틀: 숫자는 묶음 표 · 핵심 한 줄은 머리글과 같은 말) — 비어도 낸다
        if not str(col.get(k) or "").strip():
            bad.append(f"빈 칸 {k}")
    if not [d for d in col.get("drivers") or [] if d.get("heading") and d.get("body")]:
        bad.append("장을 움직인 변수 없음")
    if not briefing:
        bad.append("묶음 파일 없음 — 지수 칸 · 숫자 대조 불가")

    texts = [("제목", col.get("title")), ("핵심 한 줄", col.get("oneLine")), ("요약", col.get("summary")),
             ("한눈에 보기", col.get("overview")), ("지수 · 업종 흐름", col.get("market"))]
    texts += [(f"변수 {i}", f'{d.get("heading", "")} {d.get("body", "")}') for i, d in enumerate(col.get("drivers") or [], 1)]
    texts += [("관전 포인트", " ".join(col.get("points") or []))]
    for where, t in texts:
        t = str(t or "")
        if ADVICE.search(t):
            bad.append(f"권유 말투 ({where}): {ADVICE.search(t).group(0)}")
    for where, t in texts[:2]:
        if BAD_TITLE.search(str(t or "")):
            bad.append(f"제목 금지 낱말 ({where}): {BAD_TITLE.search(t).group(0)}")

    close = (briefing or {}).get("close") or {}
    idx = {x["name"]: x for x in close.get("indices") or [] if x.get("chg_pct") is not None}
    line = str(col.get("indexLine") or "")
    for name, x in idx.items():
        m = re.search(re.escape(name) + r"\s+(\d+(?:\.\d+)?)%\s*(하락|상승)", line)
        if m:
            v = _num(m.group(1)) * (-1 if m.group(2) == "하락" else 1)
            if abs(v - x["chg_pct"]) > 0.011:
                bad.append(f"지수 숫자 다름 {name}: 글 {v:+.2f} · 묶음 {x['chg_pct']:+.2f}")
    sec = {x["name"]: x["chg_pct"] for x in close.get("sectors") or [] if x.get("chg_pct") is not None}
    for s in col.get("sectors") or []:
        if s.get("name") in sec and s.get("chg_pct") is not None and abs(s["chg_pct"] - sec[s["name"]]) > 0.011:
            bad.append(f"업종 숫자 다름 {s['name']}: 글 {s['chg_pct']:+.2f} · 묶음 {sec[s['name']]:+.2f}")
    return bad


# ── 단계 ────────────────────────────────────────────────────────────

def stage_prepare(a):
    import banner as BN
    from story_render import render
    day, slot = a.date, a.slot
    key = f"{day}-{slot}"
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):   # 지난 실행의 결과가 남아 다음 단계가 옛 글을 내지 않게
        p = os.path.join(OUT, f)
        if os.path.isfile(p):
            os.remove(p)

    ne = no_edition(day, slot)
    if ne and not a.column_json and not weekly_slot(day, slot):
        log(f"{key} — {ne}, 내지 않음")
        return 0
    # 정시 · 예비 실행만 — 사람이 손으로 돌릴 땐 시각 상관없이 준비.
    # 수집기가 부른 실행(CALLER=collector)도 막지 않는다: 수집기는 글을 막 저장한 직후에만 부르므로 옛 글이 아니다 —
    # Gemini 혼잡(503)으로 건너뛴 편을 수집기가 마감 뒤에 다시 쓰면 그 자리에서 늦게라도 낸다(늦은 예비 실행만 막는다)
    h, mi = LATE[slot]
    if not a.column_json and os.environ.get("CALLER") == "collector" and             kst_now() > datetime.datetime.fromisoformat(day).replace(hour=h, minute=mi, tzinfo=KST):
        log(f"{key} 늦은 발행 — 마감({h:02d}:{mi:02d}) 뒤 수집기가 다시 쓴 글(Gemini 혼잡으로 건너뛴 편)")
    if not a.column_json and os.environ.get("IS_SCHEDULED") == "true" and os.environ.get("CALLER") != "collector":
        h, mi = LATE[slot]
        # 그 편 날짜의 마감 시각과 비교 — 자정을 넘겨 온 예비(11-19 저녁 예비가 11-20 05:53)도 막는다
        deadline = datetime.datetime.fromisoformat(day).replace(hour=h, minute=mi, tzinfo=KST)
        if kst_now() > deadline:
            log(f"{key} — 발행 시각이 지나 내지 않음 ({h:02d}:{mi:02d} KST 뒤)")
            return 0
    col = json.load(open(a.column_json, encoding="utf-8")) if a.column_json else read_column(key)
    col = FN.clean_obj(col) if col else col   # 누구나 아는 인물은 이름 + 짧은 직함 — 직함 앞 나라 · 회사 이름 뺌(수집기 글에 남아 있을 때의 안전망)
    if a.column_json and col:   # 손으로 쓴 글 — 발행되면 gh-pages commentary/columns/ 에 함께 올려 전장 일지가 재료로 씀(수집기 기록은 skip 그대로라서)
        json.dump(dict(col, status=col.get("status") or "ready"), open(os.path.join(OUT, "hand_column.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1, default=str)
    if not col:
        log(f"columns/{key} 없음 — 수집기가 아직 안 썼거나 skip 문서도 없음" + (f" ({ne})" if ne else ""))
        return 0
    weekly = is_weekly(col)
    if ne and not weekly and not a.column_json:   # 주말 자리에 주간 글이 아닌 것(평일 틀 · skip 문서) — 평일 편이 없는 날이라 내지 않는다
        log(f"{key} — {ne}, 주간 글 아님(kind {col.get('kind')!r}) · 내지 않음")
        return 0
    if weekly:
        log(f"{key} 주간 글 — {col['kind']} · publishAt {col.get('publishAt') or '없음'}")
        if not a.column_json and os.environ.get("IS_SCHEDULED") == "true" and not weekly_on():
            log(f"{key} — 주간 발행 꺼짐(저장소 변수 COMMENTARY_WEEKLY_PUBLISH) · 내지 않음. 켜는 날 = 수집기 COMMENTARY_WEEKLY 와 같은 날")
            return 0
    status = col.get("status") or ("ready" if a.column_json else "")
    if status != "ready":
        log(f"columns/{key} status {status!r} — 내지 않음" + (f" (이유: {col.get('reason')})" if col.get("reason") else ""))
        if status == "skip" and BUSY_REASON.search(str(col.get("reason") or "")):
            log(f"{key} 수집기 호출 실패 — Gemini 혼잡으로 건너뜀(수집기가 덜 붐빌 때 다시 쓰면 그때 냄)")   # 운영 기록 → 발행 시간 원인 `Gemini 혼잡`
        return 0
    written = col.get("createdAt")
    if isinstance(written, datetime.datetime) and written.tzinfo is None:
        written = written.replace(tzinfo=datetime.timezone.utc)   # Firestore 시각은 UTC
    log(f"columns/{key} 읽음 — rev {col.get('rev')} · 저장 {written.astimezone(KST):%m-%d %H:%M} KST" if isinstance(written, datetime.datetime)
        else f"columns/{key} 읽음 — rev {col.get('rev')} · 저장 시각 없음")
    log(f"  모델 {col.get('model')} · 요청 {col.get('calls')}")
    if slot == "am" and not weekly and os.environ.get("CALLER") == "collector" and str(col.get("round")) == "1":
        # 아침 편은 완성본(2차)만 — 수집기가 1차 저장 뒤 불러도 내지 않는다.
        # 2차가 실패해 1차만 남은 날은 Worker 08:40 안전망이 그 1차를 낸다(그때는 CALLER 가 비어 있음)
        log(f"{key} — 아침 편 1차(rev {col.get('rev')})라 내지 않음 · 2차 또는 08:40 안전망을 기다림")
        return 0
    if slot == "pm" and not weekly and not a.column_json and os.environ.get("IS_SCHEDULED") == "true":   # 정시 · 예비만(주간 글 pm 은 아침에 저장 — 59절) — 사람이 손으로 돌릴 땐 막지 않음
        h, mi = PM_MIN_WRITTEN
        floor = datetime.datetime.fromisoformat(day).replace(hour=h, minute=mi, tzinfo=KST)
        if not isinstance(written, datetime.datetime) or written < floor:
            log(f"{key} — {h:02d}:{mi:02d} KST 전에 저장된 글(rev {col.get('rev')})이라 내지 않음 · 마감 뒤 수집기 1차를 기다림")
            return 0

    if not a.column_json and os.environ.get("IS_SCHEDULED") == "true":
        # 같은 편 · 같은(또는 높은) rev 가 이미 나갔으면 검사 전에 끝낸다 — 12-09 저녁 편: 16:43 발행 뒤 묶음 업종 숫자가
        # 목록 전체 평균으로 다시 계산돼, 17:00 예비가 이미 나간 글을 바뀐 묶음과 견주다 '업종 숫자 다름' 거짓 실패 알림
        pub = _published_rev(key)
        try:
            new_rev = int(col.get("rev"))
        except (TypeError, ValueError):
            new_rev = None
        if pub is not None and new_rev is not None and pub >= new_rev:
            log(f"{key} 이미 발행됨 (rev {pub}) — 검사 · 준비 건너뜀")
            return 0

    briefing = (json.load(open(a.briefing_json, encoding="utf-8")) if a.briefing_json
                else _get_json(f"{RAW}/briefing/{key}.json"))
    bad = check_weekly(col, briefing, day, slot) if weekly else check(col, briefing, day, slot)
    if bad:
        for b in bad:
            log(f"검사 걸림: {b}")
        json.dump({"key": key, "problems": bad}, open(os.path.join(OUT, "blocked.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return 1

    deploy = os.path.join(OUT, "deploy")
    ref = f"images/commentary-{key}.webp"
    if not a.column_json and not a.redraw and _exists(f"{RAW}/{ref}"):   # 앞 실행(정시 · 예비 겹침)이 이미 그려 올렸으면 다시 그리지 않는다(같은 주소 · 같은 그림)
        info = {"ref": None, "url": f"https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/{ref}", "source": "gh-pages 기존"}
        log(f"배너 이미 있음 — 다시 안 그림 ({ref})")
    elif weekly:   # 주간 편 배너 = 평일과 같은 미리 만든 그림 묶음 + 글자 — AI 0(그 칸 그림이 없으면 기본 배너)
        import weekly_render as WR
        info = BN.make(WR.week_brief(briefing), col, deploy)
    else:
        info = BN.make(briefing, col, deploy)   # deploy/images/commentary-{key}.webp
    banner_url = info["url"] if info else None
    if info:   # 글에 넣는 배너 = 그림 내용 해시가 든 이름(images/commentary-날짜-편-해시.webp) — 같은 이름에 다시 그리면 jsDelivr 가 브랜치 주소를
        # 몇 시간 붙잡아 옛 그림을 내주고(11-19 다시 그리기 때 확인 실패 → 배너 없이 나감), 브라우저도 7일 저장. 해시 이름은 늘 처음 보는 주소라 바로 새 그림.
        # 날짜 이름(commentary-날짜-편.webp)은 홈 시황 배너가 쓰므로 그대로 둔다. 이름에 날짜가 있어 30일 정리(image_prune) 대상
        try:
            import hashlib
            raw = open(info["path"], "rb").read() if info.get("path") else urllib.request.urlopen(f"{RAW}/{ref}", timeout=30).read()
            vref = f"images/commentary-{key}-{hashlib.md5(raw).hexdigest()[:8]}.webp"
            if info.get("path") or not _exists(f"{RAW}/{vref}"):   # 이번에 그렸거나 해시 이름이 아직 없으면 올릴 묶음(deploy)에 넣는다 → 워크플로가 올리고 jsDelivr 확인
                os.makedirs(os.path.join(deploy, "images"), exist_ok=True)
                open(os.path.join(deploy, vref), "wb").write(raw)
                info["ref"] = vref
            banner_url = f"https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/{vref}"
        except Exception as e:  # noqa: BLE001 — 해시 이름을 못 만들면 날짜 이름 그대로
            log(f"배너 해시 이름 못 만듦: {str(e)[:80]}")
    alt = "AI 생성 이미지"
    if info:
        b = BN.banner_text(col)
        first = (b.get("titles") or [[]])[0] if b.get("titles") else (b.get("lines") or [])
        alt = "AI 생성 이미지 — " + " ".join(first) if first else alt
    if weekly:
        return _prepare_weekly(a, col, briefing, key, banner_url, alt, info)
    if slot == "pm" and briefing and (briefing.get("close") or {}).get("sectors_basis") != "lists":
        # 묶음을 만들 때(16:40 무렵) 목록 파일이 아직 없었으면 지금 목록 파일로 업종 표를 다시 셈 — 업종 탭과 같은 숫자.
        # 검사(check)는 위에서 수집기 글과 묶음 원래 숫자로 이미 끝났다. 여기선 화면 표만 바꾼다
        import build_briefing as BB
        secs = BB.sectors_from_lists(BB.read_lists_doc("kr"), briefing.get("trade_date"))
        if secs:
            briefing["close"]["sectors"], briefing["close"]["sectors_basis"] = secs, "lists"
            log(f"업종 표 = 종목 모아보기 목록 전체 평균 ({len(secs)}개)")
        else:
            log("업종 표 = 묶음 그대로(대형주 묶음 평균) — 그날 목록 파일 없음")
    lists_live = True   # 종목 모아보기 페이지는 11-19 발행 뒤 늘 있다 — 확인 요청을 하지 않는다(GitHub 실행기에서는 블로그가 확인 요청에 정상 답을 주지 않아 '없음'으로 잘못 판단, 11-19 첫 발행)
    from story_render import MOOD_BASE
    mood_ok = _exists(MOOD_BASE + "market-up.webp")   # 장 분위기 아이콘이 gh-pages 에 아직 없으면 아이콘 없이 낸다(깨진 그림 대신)
    title, html, meta = render(col, briefing, banner_url=banner_url, banner_alt=alt, lists_live=lists_live, lists=read_lists(slot),
                               mood_base=MOOD_BASE if mood_ok else None)
    post = {"key": key, "title": title, "labels": meta["labels"], "banner_ref": info["ref"] if info else None,
            "banner_source": info["source"] if info else None, "linked": meta["linked"], "model": col.get("model"), "rev": col.get("rev")}
    open(os.path.join(OUT, "body.html"), "w", encoding="utf-8").write(html)
    json.dump(post, open(os.path.join(OUT, "post.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if info and info.get("ref"):
        open(os.path.join(OUT, "banner_ref.txt"), "w").write(info["ref"])
    log(f"준비 끝 — {title} · 배너 {post['banner_source']} · 종목 링크 {', '.join(meta['linked']) or '없음'}")
    return 0


def _prepare_weekly(a, col, briefing, key, banner_url, alt, info):
    """주간 글 본문 — weekly_render. 미리 보기 = 전날 같은 편 자리의 돌아보기 글(넘어온 질문 출처), 돌아보기 = 지수 1년 일봉(머리 봉차트)."""
    import weekly_render as WR
    from story_render import MOOD_BASE
    review_col = None
    if col["kind"] == "week-preview":   # 한국 = 일 pm ← 토 pm · 미국 = 월 am ← 일 am (같은 편 자리의 전날)
        rkey = f"{(datetime.date.fromisoformat(a.date) - datetime.timedelta(days=1)).isoformat()}-{a.slot}"
        try:
            review_col = json.load(open(a.review_json, encoding="utf-8")) if a.review_json else (None if a.column_json else read_column(rkey))
        except Exception as e:  # noqa: BLE001
            log(f"돌아보기 글 {rkey} 못 읽음 — 넘어온 질문 구획 없이 ({str(e)[:80]})")
        if review_col and (review_col.get("kind") != "week-review" or review_col.get("status") != "ready"):
            review_col = None
        log(f"넘어온 질문 출처 {rkey} — {'있음' if review_col else '없음(구획 없이)'}")
    bars = None
    if col["kind"] == "week-review":
        bars = json.load(open(a.bars_json, encoding="utf-8")) if a.bars_json else index_bars("us" if a.slot == "am" else "kr")
    mood_ok = _exists(MOOD_BASE + "market-up.webp")
    title, html, meta = WR.render(col, briefing, review_col=review_col, bars=bars, banner_url=banner_url, banner_alt=alt,
                                  mood_base=MOOD_BASE if mood_ok else None)
    left = WR.leftover_tokens(html)
    if left:
        log(f"검사 걸림: 그래프 자리 표시가 남음 {left}")
        json.dump({"key": key, "problems": [f"그래프 자리 표시가 남음 {left}"]}, open(os.path.join(OUT, "blocked.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return 1
    pa = _publish_at(col)
    post = {"key": key, "kind": col["kind"], "publish_at": pa.isoformat() if pa else None, "title": title, "labels": meta["labels"],
            "banner_ref": info["ref"] if info else None, "banner_source": info["source"] if info else None, "linked": meta["linked"],
            "model": col.get("model"), "rev": col.get("rev")}
    open(os.path.join(OUT, "body.html"), "w", encoding="utf-8").write(html)
    json.dump(post, open(os.path.join(OUT, "post.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if info and info.get("ref"):
        open(os.path.join(OUT, "banner_ref.txt"), "w").write(info["ref"])
    log(f"준비 끝(주간) — {title} · 배너 {post['banner_source']}" + (f" · 발행 시각 {pa:%m-%d %H:%M} KST" if pa else ""))
    return 0


def already(creds, blog_id, key):
    """같은 편이 이미 나갔나 — `증시 시황` 라벨 최근 글 본문의 data-commentary 표시로 (제목은 수집기가 고쳐 쓰면 바뀔 수 있어 쓰지 않는다)."""
    import requests
    import publish_blogger as PB
    r = requests.get(f"{PB.BLOGGER_API}/blogs/{blog_id}/posts", params={"labels": "증시 시황", "maxResults": 6, "fetchBodies": "true", "fetchImages": "false"},
                     headers={"Authorization": f"Bearer {creds.token}"}, timeout=30)
    r.raise_for_status()
    for p in r.json().get("items", []):
        if f'data-commentary="{key}"' in (p.get("content") or ""):
            return p
    return None


def _published_rev(key):
    """이미 나간 같은 편의 rev(없거나 확인 못 하면 None — 그때는 원래대로 검사 · 준비를 이어 간다)."""
    try:
        import publish_blogger as PB
        creds = PB._credentials()
        blog_id = PB._blog_id(creds, os.environ.get("BLOG_URL", PB.DEFAULT_BLOG_URL))
        old = already(creds, blog_id, key)
    except Exception as e:  # noqa: BLE001
        log(f"발행 여부 확인 못 함 — 검사를 이어 감 ({str(e)[:80]})")
        return None
    if not old:
        return None
    m = re.search(r'data-rev="(\d+)"', old.get("content") or "")
    return int(m.group(1)) if m else None


PUBLISHED_PATH = "commentary/published.json"   # gh-pages — 수집기가 다시 쓰기 전에 읽는 발행 편 목록(News-doc 시황 82절 Q81-3)
PUBLISHED_KEEP_DAYS = 60
HAND_COLUMNS_DIR = "commentary/columns"   # gh-pages — 손으로 낸 편의 글(수집기 Firestore 는 skip 그대로) · 전장 일지가 읽음


def _published_list():
    """gh-pages 의 지금 목록 — git(캐시 없음) 먼저, 안 되면 raw. 없으면 빈 목록."""
    import subprocess
    try:
        subprocess.run(["git", "fetch", "-q", "--depth=1", "origin", "gh-pages"], cwd=BASE, check=True, timeout=60,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        import state_git
        txt = state_git.text(f"origin/gh-pages:{PUBLISHED_PATH}", timeout=30, fresh=True)   # 방금 받은 것을 다시 읽는다(담아 둔 것 X)
        if txt is None:
            raise FileNotFoundError(PUBLISHED_PATH)
        return json.loads(txt)
    except Exception:  # noqa: BLE001
        pass
    try:
        return _get_json(f"{RAW}/{PUBLISHED_PATH}") or {}
    except Exception:  # noqa: BLE001
        return {}


def record_published(key, url, rev=None):
    """블로그에 나간(또는 이미 나가 있는) 편을 목록에 더해 OUT/record/ 에 쓴다 — 워크플로가 gh-pages 에 올린다.
    수집기는 이 목록에 든 편을 skip 이어도 다시 쓰지 않는다(손으로 낸 편 · 블로그가 낸 편). 형식 {"keys": {key: {url, rev, at}}}."""
    try:
        keys = (_published_list().get("keys") or {})
        if isinstance(keys, list):
            keys = {k: {} for k in keys}
        keys[key] = {"url": url, "rev": rev, "at": kst_now().isoformat(timespec="seconds")}
        cut = (kst_now().date() - datetime.timedelta(days=PUBLISHED_KEEP_DAYS)).isoformat()
        keys = {k: v for k, v in sorted(keys.items()) if k[:10] >= cut}
        path = os.path.join(OUT, "record", PUBLISHED_PATH)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump({"updated": kst_now().isoformat(timespec="seconds"), "keys": keys}, open(path, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        log(f"발행 편 목록에 {key} 더함 ({len(keys)}편) — {PUBLISHED_PATH}")
        hand = os.path.join(OUT, "hand_column.json")
        hc = json.load(open(hand, encoding="utf-8")) if os.path.exists(hand) else {}
        if (hc.get("date"), hc.get("slot")) == (key[:10], key[11:]):
            dst = os.path.join(OUT, "record", HAND_COLUMNS_DIR, f"{key}.json")
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            json.dump(hc, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            log(f"손으로 낸 글을 {HAND_COLUMNS_DIR}/{key}.json 에 함께 올림 — 전장 일지 재료")
    except Exception as e:  # noqa: BLE001  목록은 수집기 요청 아끼기용 — 실패해도 발행은 그대로
        log(f"발행 편 목록 쓰기 실패 ({str(e)[:80]}) — 발행은 그대로")


def stage_publish(a):
    import publish_blogger as PB
    pj = os.path.join(OUT, "post.json")
    if not os.path.exists(pj):
        log("낼 글 없음 (준비 단계에서 멈춤)")
        return 0
    post = json.load(open(pj, encoding="utf-8"))
    if post.get("publish_at") and not a.force:   # 주간 편 — 발행 시각(토 09:00 · 일 07:00) 전이면 준비만 하고 끝. 그 시각 예약 실행이 낸다
        at = datetime.datetime.fromisoformat(post["publish_at"])
        if kst_now() < at:
            log(f"{post['key']} 발행 시각 전({at.astimezone(KST):%m-%d %H:%M} KST) — 준비만 하고 내지 않음")
            return 0
    html = open(os.path.join(OUT, "body.html"), encoding="utf-8").read()
    if post.get("banner_ref") and a.banner_failed:   # CDN 확인 실패 — 깨진 그림 대신 배너 없이
        html = re.sub(r'<figure[^>]*><img [^>]*></figure>', "", html, count=1)   # 배너 figure 모양이 바뀌어도(화면 끝까지 data-bleed) 지워지게
        log("배너 CDN 확인 실패 — 배너 없이 낸다")
    blog_url = os.environ.get("BLOG_URL", PB.DEFAULT_BLOG_URL)
    creds = PB._credentials()
    blog_id = PB._blog_id(creds, blog_url)
    old = already(creds, blog_id, post["key"])
    newer = False
    if old:   # 수집기 2차(rev 가 오름) — 저녁 편 17:00 1차 뒤 21:00 에 저녁 방송을 보탠 rev 2
        m = re.search(r'data-rev="(\d+)"', old.get("content") or "")
        old_rev = int(m.group(1)) if m else None
        try:
            new_rev = int(post.get("rev"))
        except (TypeError, ValueError):
            new_rev = None
        newer = old_rev is not None and new_rev is not None and new_rev > old_rev   # 표시 없는 옛 글은 고치지 않는다
        if newer:
            log(f"{post['key']} rev {old_rev} → {new_rev} — 같은 주소에 고쳐 쓴다")
    if old and not a.replace and not newer:
        log(f"{post['key']} 이미 발행됨 (rev 같음) — {old.get('url')}")
        record_published(post["key"], old.get("url"), post.get("rev"))
        return 0
    if old:   # 고쳐 쓰기 (rev 가 올랐거나 사람이 --replace 로 부를 때) — 주소 · 라벨은 그대로, 제목 · 본문만 새로
        r = PB._write("put", f"{PB.BLOGGER_API}/blogs/{blog_id}/posts/{old['id']}",
                      headers={"Authorization": f"Bearer {creds.token}", "Content-Type": "application/json"},
                      json={"kind": "blogger#post", "id": old["id"], "title": post["title"], "content": html, "labels": old.get("labels") or post["labels"]}, timeout=60)
        r.raise_for_status()
        log(f"{post['key']} 고쳐 씀 — {old.get('url')}")
        record_published(post["key"], old.get("url"), post.get("rev"))
        return 0
    try:
        url = PB.publish(post["title"], html, labels=post["labels"], blog_url=blog_url)
    except Exception as ex:  # noqa: BLE001
        # 429 = Blogger 가 잠시 새 글을 막은 것(11-24 종목 페이지 몰아 만들기 뒤 4시간 넘게) — 워크플로가 30분 뒤 다시 부른다
        if getattr(getattr(ex, "response", None), "status_code", None) == 429:
            log("Blogger 429 — 새 글을 잠시 막음, 다시 시도 대기 (종료 코드 75)")
            return 75
        raise
    json.dump({**post, "url": url, "published_at": kst_now().isoformat(timespec="seconds")},
              open(os.path.join(OUT, "post_meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log(f"발행 끝 — {url}")
    record_published(post["key"], url, post.get("rev"))
    return 0


def previous_editions(day, slot, n=2):
    """(day, slot) 바로 앞 n 편 — 최근 것부터. am 앞 = 전날 pm, pm 앞 = 그날 am."""
    d = datetime.date.fromisoformat(day)
    out = []
    for _ in range(n):
        d, slot = (d - datetime.timedelta(days=1), "pm") if slot == "am" else (d, "am")
        out.append((d.isoformat(), slot))
    return out


def stage_missing(a):
    """빠진 편 찾기 — 정시 실행 끝에 직전 두 편을 본다. 수집기 글이 ready 인데 Blogger 에 없으면 '슬롯 날짜' 한 줄(가장 오래된 것 하나만).
    워크플로가 그 편을 손 실행처럼(마감 시각 검사 없이) 다시 부른다 — 11-24 저녁 편이 Blogger 429 로 빠지고 사람이 다음 날 손으로 낸 것을 자동으로.
    한 실행에 하나만: concurrency 묶음에서 기다리는 실행은 하나만 남아 둘을 부르면 앞의 것이 취소된다. 남은 편은 다음 실행이 메운다."""
    import publish_blogger as PB
    creds = PB._credentials()
    blog_id = PB._blog_id(creds, os.environ.get("BLOG_URL", PB.DEFAULT_BLOG_URL))
    found = None
    for day, slot in previous_editions(a.date, a.slot):
        key = f"{day}-{slot}"
        ne = no_edition(day, slot)
        if ne and not weekly_slot(day, slot):
            log(f"{key} — {ne}, 메울 것 없음")
            continue
        col = read_column(key)
        if not col or col.get("status") != "ready":
            log(f"{key} — 수집기 글 없음 · ready 아님, 메울 것 없음")
            continue
        weekly = is_weekly(col)
        if weekly and not weekly_on():
            log(f"{key} — 주간 발행 꺼짐, 메우지 않음")
            continue
        if ne and not weekly:
            log(f"{key} — {ne}, 주간 글 아님 · 메울 것 없음")
            continue
        pa = _publish_at(col) if weekly else None
        if pa and kst_now() < pa:   # 일요일 두 편은 토요일 저녁부터 ready — 발행 시각 전에 메우지 않는다(58절)
            log(f"{key} — 발행 시각 전({pa.astimezone(KST):%m-%d %H:%M} KST), 메우지 않음")
            continue
        if slot == "pm" and not weekly:   # 정시 실행과 같은 조건 — 16:30 전에 쓴 글(한국장 마감 재료 없음)은 일부러 안 낸 것이라 메우지 않는다
            w = col.get("createdAt")
            if isinstance(w, datetime.datetime) and w.tzinfo is None:
                w = w.replace(tzinfo=datetime.timezone.utc)
            h, mi = PM_MIN_WRITTEN
            if not isinstance(w, datetime.datetime) or w < datetime.datetime.fromisoformat(day).replace(hour=h, minute=mi, tzinfo=KST):
                log(f"{key} — {h:02d}:{mi:02d} KST 전에 저장된 글이라 메우지 않음")
                continue
        if already(creds, blog_id, key):
            log(f"{key} — 발행돼 있음")
            continue
        if not _exists(f"{RAW}/briefing/{key}.json"):   # 다시 불러도 같은 검사(묶음 파일 없음)에 걸려 실패 알림만 쌓인다 — 묶음이 올라오면 다음 실행이 메운다
            log(f"{key} — 묶음 파일 없음, 다시 불러도 검사에 걸려 메우지 않음(묶음을 만드는 실행 확인)")
            continue
        log(f"{key} — 수집기 글은 ready 인데 Blogger 에 없음 → 다시 발행")
        found = (slot, day)   # 오래된 것이 뒤에 오므로 마지막 것 = 가장 오래된 빠진 편
    if found:
        print(f"MISSING {found[0]} {found[1]}")
    return 0


HINT = {"묶음 파일 없음": {"pm": "숫자 묶음을 만드는 한국 증시 실행(15:50)이 실패했거나 아직 안 돎",
                          "am": "숫자 묶음을 만드는 미국 리포트 실행(아침)이 실패했거나 아직 안 돎"}}


def stage_alert(a):
    """실패 알림 한 줄 — 어느 편 · 왜(검사에 걸린 까닭을 한국어로). GITHUB_OUTPUT 에 msg · akey(같은 편 · 같은 까닭이면 같은 값 → 알림 한 번만)."""
    import hashlib
    key = f"{a.date}-{a.slot}"
    try:
        blocked = json.load(open(os.path.join(OUT, "blocked.json"), encoding="utf-8"))
    except Exception:  # noqa: BLE001
        blocked = None
    ed = f"{a.date[5:7]}-{a.date[8:10]} {'주간' if weekly_slot(a.date, a.slot) else '아침' if a.slot == 'am' else '저녁'} 편"
    if blocked and blocked.get("problems"):
        parts = []
        for p in blocked["problems"][:3]:
            head = p.split(" — ")[0]
            hint = (HINT.get(head) or {}).get(a.slot)
            parts.append(f"{head} → {hint}" if hint else p)
        why = "검사 걸림: " + " · ".join(parts)
    else:
        why = "검사는 통과했거나 검사 전 단계에서 오류(준비 · 배너 · 발행) — 로그 확인"
    akey = key + "-" + hashlib.sha1(why.encode("utf-8")).hexdigest()[:10]
    msg = f"{ed} — {why}"
    print(msg)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
            fh.write(f"msg={msg}\nakey={akey}\n")
    return 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["prepare", "publish", "missing", "alert"])
    ap.add_argument("--slot", choices=["am", "pm"], required=True)
    ap.add_argument("--date", help="KST 날짜 YYYY-MM-DD (기본 오늘)")
    ap.add_argument("--column-json", help="시험: 수집기 글 JSON 파일 (Firestore 대신)")
    ap.add_argument("--briefing-json", help="시험: 묶음 파일 (gh-pages 대신)")
    ap.add_argument("--banner-failed", action="store_true", help="publish: 배너 CDN 확인 실패 — 배너 빼고 낸다")
    ap.add_argument("--redraw", action="store_true", help="prepare: 그 편 배너가 gh-pages 에 있어도 다시 그린다(사람이 손으로 부를 때만, 그림 묶음에서 같은 그림)")
    ap.add_argument("--replace", action="store_true", help="publish: 같은 편이 이미 나갔으면 그 글을 고쳐 쓴다(사람이 손으로 부를 때만)")
    ap.add_argument("--force", action="store_true", help="publish: 주간 편 발행 시각(publishAt) 전이라도 낸다(사람이 손으로 부를 때만 — 시험용)")
    ap.add_argument("--review-json", help="시험: 주간 미리 보기의 넘어온 질문 출처 돌아보기 글 JSON (Firestore 대신)")
    ap.add_argument("--bars-json", help="시험: 주간 돌아보기 지수 1년 일봉 JSON {이름: [[날짜, 시, 고, 저, 종, 거래량]]} (야후 대신)")
    a = ap.parse_args()
    a.date = a.date or kst_now().date().isoformat()
    sys.exit({"prepare": stage_prepare, "publish": stage_publish, "missing": stage_missing, "alert": stage_alert}[a.stage](a))


if __name__ == "__main__":
    main()
