"""분류된 발언 → output/radar.json (기획 3절 · 5절). LLM 없음.

신호 = 같은 인물 · 같은 주제(+하위주제) · 최근 24시간의 시장 관련 발언(관련도 ≥ RELEVANCE_EVENT_MIN) 묶음.
  1차와 2차가 같이 있으면 1차가 대표(원문 링크), 2차는 '보도 매체 수'로만 남는다.
인물 순서 = 가장 강한 신호의 (강도, 관련도, 보도 매체 수). 신호 0개면 게시하지 않는다 (publish 가 event_count 를 본다).
접힘 '인물별 추이' = 최근 7일 인물 × 주제 신호 수 — 직전 7일과 달라진 줄만 (매일 같은 표를 내지 않는다, 기획 3절).
오늘 시장 맥락 = 데일리 리포트 이력(report-state)의 시장 상태 점수 · S&P 500 · 나스닥 하루 등락 — 없으면 구획 생략.
"""

import csv
import datetime
import json
import os
import re
import subprocess
import sys

import config
sys.path.append(os.path.join(config.BASE_DIR, ".."))
import issue_codes  # noqa: E402
import db
import paths
import prices

RELEVANCE_EVENT_MIN = 2   # trump-trend 와 같다
WINDOW_HOURS = 24
# 매드머니(크레이머) = **그날(KST) 올라온 회차만**. 뉴욕 18시 방송 → 유튜브 KST 09:30 ~ 10:30 게시라
# 08:00 아침 글엔 없고, 방송 분배가 기록한 뒤 `main.py --madmoney-only` 갱신이 같은 글에 붙인다. 어제 회차는 어제 글에 이미 실렸다 (옛 11-11 A안 40시간 창 폐지)
TREND_DAYS = 7


def _now():
    """UTC 지금. PEOPLE_NOW(ISO) 가 있으면 그 시각 — 지난 날 radar.json 과 같은 창으로 목업을 다시 만들 때 (2026-10-25)."""
    v = os.environ.get("PEOPLE_NOW")
    if v:
        return datetime.datetime.strptime(v, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    return datetime.datetime.now(datetime.timezone.utc)


def _ago(**kw):
    return (_now() - datetime.timedelta(**kw)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _kst_midnight():
    """기준 시각(_now)의 한국 날짜 0시를 UTC 문자열로."""
    k = _now().astimezone(datetime.timezone(datetime.timedelta(hours=9)))
    return (k.replace(hour=0, minute=0, second=0, microsecond=0) - datetime.timedelta(hours=9)).replace(tzinfo=None).strftime("%Y-%m-%dT%H:%M:%SZ")


def _labeled(conn, since, until=None, today=False):
    """since ~ until 의 분류된 발언. today(오늘 글 창)면 매드머니만 since 대신 기준 시각의 한국 날짜 0시부터 — 그날 회차만."""
    q = """SELECT * FROM statements WHERE analyzed_at IS NOT NULL AND noise_reason IS NULL AND ai_market_relevance >= ?"""
    if today:
        q += " AND ((collector != 'madmoney' AND published_at >= ?) OR (collector = 'madmoney' AND published_at >= ?))"
        args = [RELEVANCE_EVENT_MIN, since, _kst_midnight()]
    else:
        q += " AND published_at >= ?"
        args = [RELEVANCE_EVENT_MIN, since]
    if until:
        q += " AND published_at < ?"
        args.append(until)
    return conn.execute(q + " ORDER BY published_at", args).fetchall()


def _loads(v):
    try:
        return json.loads(v) if v else []
    except ValueError:
        return []


def build_signals(rows):
    sig = {}
    for r in rows:
        key = (r["speaker"], r["ai_topic"], (r["ai_subtopic"] or "").strip().lower())
        s = sig.setdefault(key, {"speaker": key[0], "topic": r["ai_topic"], "subtopic": r["ai_subtopic"] or "",
                                 "items": [], "companies": [], "sectors": [], "countries": []})
        s["items"].append(r)
        for f, col in (("companies", "ai_mentioned_companies"), ("sectors", "ai_target_sector"), ("countries", "ai_target_country")):
            s[f] += [x for x in _loads(r[col]) if x not in s[f]]
    out = []
    for s in sig.values():
        items = s.pop("items")
        prim = [r for r in items if r["source_kind"] == "primary"]
        lead = max(prim or items, key=lambda r: (r["ai_intensity"], r["ai_market_relevance"]))
        dirs = [r["ai_direction"] for r in items]
        # 한 묶음 안에 긍정 · 부정이 같이 있으면 중립 (: 머스크 `사이버트럭 주문 급증` 이 부정 — 같은 주제 묶음의
        # 단종 · 환불 기사가 다수결로 이겼고, 헤드라인은 대표 기사의 주문 적체 쪽을 골라 둘이 정반대였다)
        mixed = "positive" in dirs and "negative" in dirs
        s.update({
            "intensity": max(r["ai_intensity"] for r in items),
            "relevance": max(r["ai_market_relevance"] for r in items),
            "issue": (lead["ai_issue"] if "ai_issue" in lead.keys() else None) or issue_codes.FROM_PEOPLE_TOPIC.get(s["topic"], "OTHER"),   # 이슈 코드 — 기록(records)용 (2026-10-22)
            "direction": "neutral" if mixed else lead["ai_direction"] if dirs.count(lead["ai_direction"]) * 2 >= len(dirs) else max(set(dirs), key=dirs.count),
            "source_kind": "primary" if prim else "secondary",
            "attribution": lead["attribution"],
            "n_primary": len(prim),
            "n_reports": sum((r["group_size"] or 1) for r in items if r["source_kind"] == "secondary"),
            "first_at": items[0]["published_at"], "last_at": items[-1]["published_at"],
            "lead": {"id": lead["id"], "title": lead["title"], "quote": lead["quote"], "url": lead["url"],
                     "publisher": lead["publisher"], "body": (lead["body"] or "")[:600], "sub_speaker": lead["sub_speaker"]},
            "others": [{"title": r["title"], "url": r["url"], "publisher": r["publisher"], "kind": r["source_kind"]}
                       for r in items if r["id"] != lead["id"]][:5],
        })
        # 순서 점수 = 관련도 × 10 + 강도 + 보도 매체 수(10 상한) — 많이 보도된 발언 = 시장이 주목한 발언 (10-19 Claude 확정)
        s["score"] = s["relevance"] * 10 + s["intensity"] + min(s["n_reports"], 10)
        out.append(s)
    out.sort(key=lambda s: -s["score"])
    return out


def by_person(signals):
    people = {}
    for s in signals:
        people.setdefault(s["speaker"], []).append(s)
    order = sorted(people, key=lambda k: -people[k][0]["score"])
    return [{"speaker": k, "name_ko": config.PEOPLE[k]["name_ko"], "title_ko": config.PEOPLE[k]["title_ko"],
             "group": config.PEOPLE[k]["group"], "signals": people[k]} for k in order]


def trend_changes(conn):
    """인물 × 주제 신호 수: 최근 7일 vs 직전 7일 — 달라진 줄만."""
    def counts(since, until):
        c = {}
        for s in build_signals(_labeled(conn, since, until)):
            c[(s["speaker"], s["topic"])] = c.get((s["speaker"], s["topic"]), 0) + 1
        return c
    # 신호는 24시간 단위가 아니라 기간 전체 묶음이라, 날짜별로 따로 세어 더한다
    def daily(days_from, days_to):
        total = {}
        for d in range(days_from, days_to):
            for k, v in counts(_ago(days=d + 1), _ago(days=d)).items():
                total[k] = total.get(k, 0) + v
        return total
    now7, prev7 = daily(0, TREND_DAYS), daily(TREND_DAYS, TREND_DAYS * 2)
    rows = []
    for k in set(now7) | set(prev7):
        a, b = now7.get(k, 0), prev7.get(k, 0)
        if a != b:
            rows.append({"speaker": k[0], "name_ko": config.PEOPLE[k[0]]["name_ko"], "topic": k[1], "days7": a, "prev7": b})
    rows.sort(key=lambda r: (-r["days7"], -(r["days7"] - r["prev7"])))
    return rows


KEYWORDS_MAX = 6   # 인물 상세 '많이 말한 키워드' 수
STRIP_DAYS = 30   # 인물 발언 띠 — 최근 30일 vs 직전 30일


def history(conn):
    """날짜별 신호를 60일 치 모아 추이 탭 재료를 만든다.
    신호는 24시간 단위가 아니라 기간 전체 묶음이라 하루씩 따로 세어 더한다 (trend_changes 와 같은 이유).
    people_trend: 인물별 최근 7일 · 직전 7일 신호 수(전원). topic_trend: 주제별 7일 · 직전 7일 · 말한 인물 · 며칠째 이어지는지.
    targets7: 최근 7일 언급 종목 · 섹터와 누가 몇 번. strips: 인물별 60일 띠(하루 신호 수 · 가장 많은 주제)."""
    days = []   # days[d] = d일 전 하루의 신호 목록 (0 = 오늘)
    for d in range(STRIP_DAYS * 2):
        days.append(build_signals(_labeled(conn, _ago(days=d + 1), _ago(days=d))))

    def window(a, b):
        return [s for d in range(a, b) for s in days[d]]

    now7, prev7 = window(0, TREND_DAYS), window(TREND_DAYS, TREND_DAYS * 2)

    def count_by(sigs, key):
        c = {}
        for s in sigs:
            c[key(s)] = c.get(key(s), 0) + 1
        return c

    pn, pp = count_by(now7, lambda s: s["speaker"]), count_by(prev7, lambda s: s["speaker"])
    people_trend = {k: {"days7": pn.get(k, 0), "prev7": pp.get(k, 0)} for k in set(pn) | set(pp)}

    tn, tp = count_by(now7, lambda s: s["topic"]), count_by(prev7, lambda s: s["topic"])
    topic_trend = []
    for t in set(tn) | set(tp):
        streak = 0
        for d in range(STRIP_DAYS):   # 오늘부터 거슬러 올라가며 그 주제 신호가 있는 날이 이어지는 수
            if any(s["topic"] == t for s in days[d]):
                streak += 1
            else:
                break
        who = {}
        for s in now7:
            if s["topic"] == t:
                who[s["speaker"]] = who.get(s["speaker"], 0) + 1
        topic_trend.append({"topic": t, "days7": tn.get(t, 0), "prev7": tp.get(t, 0), "streak": streak,
                            "speakers": [{"speaker": k, "name_ko": config.PEOPLE[k]["name_ko"], "n": v}
                                         for k, v in sorted(who.items(), key=lambda kv: -kv[1])]})
    topic_trend.sort(key=lambda r: (-r["days7"], -(r["days7"] - r["prev7"])))

    tg = {}
    for s in now7:
        for kind, names in (("company", s["companies"]), ("sector", s["sectors"])):
            for n in names:
                e = tg.setdefault((kind, n), {"kind": kind, "name": n, "n": 0, "speakers": {}, "dirs": {"positive": 0, "negative": 0, "neutral": 0}})
                e["n"] += 1
                e["dirs"][s["direction"] if s["direction"] in e["dirs"] else "neutral"] += 1   # 그 대상에 긍정 · 부정 · 중립 몇 번
                e["speakers"][s["speaker"]] = e["speakers"].get(s["speaker"], 0) + 1
    targets7 = sorted(({"kind": e["kind"], "name": e["name"], "n": e["n"], "dirs": e["dirs"],
                        "speakers": [{"speaker": k, "name_ko": config.PEOPLE[k]["name_ko"], "n": v}
                                     for k, v in sorted(e["speakers"].items(), key=lambda kv: -kv[1])]}
                       for e in tg.values()), key=lambda r: -r["n"])

    strips = {}
    for d, sigs in enumerate(days):
        for s in sigs:
            cell = strips.setdefault(s["speaker"], [{"n": 0, "topic": None, "by_topic": {}} for _ in range(STRIP_DAYS * 2)])[d]
            cell["n"] += 1
            bt = cell["by_topic"].setdefault(s["topic"], {"n": 0, "positive": 0, "negative": 0, "neutral": 0})   # 주제별 건수 · 방향
            bt["n"] += 1
            bt[s["direction"] if s["direction"] in bt else "neutral"] += 1
    for cells in strips.values():
        for c in cells:
            c["topic"] = max(c["by_topic"].items(), key=lambda kv: kv[1]["n"])[0] if c["n"] else None
    # 인물별 키워드 = 최근 30일 세부 주제(ai_subtopic, 분류 LLM 이 "Tariff" · "Oil Prices" 처럼 짧은 명사구로 통일) 건수 · 긍정 · 부정 (:
    # "에너지 · 지정학 · 무역으로는 모르겠다, 키워드로"). 세부 주제가 없으면 큰 주제. 한국어 표기는 narrate 가 채우는 subtopic_ko.json (render 가 읽는다)
    kw = {}
    for s in window(0, STRIP_DAYS):
        key = (s.get("subtopic") or "").strip() or s["topic"]
        e = kw.setdefault(s["speaker"], {}).setdefault(key.lower(), {"key": key, "n": 0, "positive": 0, "negative": 0, "neutral": 0})
        e["n"] += 1
        e[s["direction"] if s["direction"] in e else "neutral"] += 1
    keywords = {sp: sorted(d.values(), key=lambda x: -x["n"])[:KEYWORDS_MAX] for sp, d in kw.items()}
    # 새로운가 재료 (기획 9-1 4번): 날짜별 (인물|주제) 집합 — enrich 가 오늘 신호마다 며칠째 · 30일 만에 처음을 센다
    topic_days = [sorted({f'{x["speaker"]}|{x["topic"]}' for x in day}) for day in days]
    return {"people_trend": people_trend, "topic_trend": topic_trend, "targets7": targets7, "strips": strips, "keywords": keywords,
            "person7": person_counts(now7),   # 인물 페이지 요약 카드 `최근 7일 …` 재료 — 파이썬 셈, AI 없음
            "profiles": profiles(conn, window(0, STRIP_DAYS)),   # 인물별 발언 특징 (2026-10-25)
            "topic_days": topic_days}


def person_counts(sigs):
    """인물별 세부 주제(ai_subtopic) · 언급 종목 건수와 방향 — {speaker: {"n", "dirs", "subs": {key: {positive, negative, neutral}}, "companies": {sym: {…}}}}.
    한국어 이슈 이름 · 같은 뜻 합치기는 화면(people_section.person_cards → stock_mentions._issue_key)이 한다."""
    out = {}
    for s in sigs:
        p = out.setdefault(s["speaker"], {"n": 0, "dirs": {"positive": 0, "negative": 0, "neutral": 0}, "subs": {}, "companies": {}})
        d = s["direction"] if s["direction"] in p["dirs"] else "neutral"
        p["n"] += 1
        p["dirs"][d] += 1
        k = (s.get("subtopic") or "").strip()
        if k:
            e = p["subs"].setdefault(k, {"positive": 0, "negative": 0, "neutral": 0})
            e[d] += 1
        for c in s.get("companies") or []:
            e = p["companies"].setdefault(c, {"positive": 0, "negative": 0, "neutral": 0})
            e[d] += 1
    return out


CAL_DIR = os.path.join(config.BASE_DIR, "..", "..", "data", "store", "calendar")   # 30년 저장소 캘린더 (로컬만 — 없으면 _next_fomc · _next_earn 이 저장소 파일 · 검색 색인에서 읽는다)
CEO_TICKER = {"huang": "NVDA", "musk": "TSLA"}   # CEO 군 자사 티커 (올트먼 OpenAI 는 비상장)
# 자사 티커는 발언이 그 회사 이야기일 때만 붙인다 (: 머스크의 Grok(xAI) 지연 · 앤트로픽 칭찬이 테슬라 발언으로 집계됐다).
# 분류가 그 티커를 직접 짚었거나, 세부 주제 · 제목 · 인용 · 함께 보도된 제목에 회사 · 제품 이름이 있을 때. xAI · 스페이스X · X 는 비상장 — 연결 종목 없음
OWN_WORDS = {
    "TSLA": re.compile(r"tesla|cybertruck|cybercab|robotaxi|\bfsd\b|full self-driving|autopilot|optimus|\bmodel [3sxy]\b|megapack|powerwall"
                       r"|테슬라|사이버트럭|사이버캡|로보택시|옵티머스", re.I),
    "NVDA": re.compile(r"nvidia|geforce|blackwell|\brubin\b|\bcuda\b|\bdgx\b|\bgpus?\b|엔비디아", re.I),
}


def _about_own(s, ticker):
    if ticker in (s.get("companies") or []):
        return True
    rx = OWN_WORDS.get(ticker)
    ld = s.get("lead") or {}
    text = " ".join([s.get("subtopic") or "", ld.get("title") or "", ld.get("quote") or ""] + [o.get("title") or "" for o in s.get("others") or []])
    return bool(rx and rx.search(text))
PROFILE_TOP = 6


def _next_cal(path, today, **where):
    """캘린더 csv 에서 today 이후 가장 가까운 줄 (day 열). where = 열:값 조건."""
    try:
        with open(path, encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r["day"] >= today and all(r.get(k) == v for k, v in where.items())]
    except OSError:
        return None
    if not rows:
        return None
    r = min(rows, key=lambda r: r["day"])
    d = (datetime.date.fromisoformat(r["day"]) - datetime.date.fromisoformat(today)).days
    return {"day": r["day"], "days_left": d, **{k: r[k] for k in ("eps_est", "decision") if k in r}}


DAILY_STATS = os.path.join(config.BASE_DIR, "..", "daily-report", "static", "daily_stats.json")   # 저장소에 있는 FOMC 예정일(fomc_upcoming)
SEARCH_US = "https://raw.githubusercontent.com/red6keep-droid/alphascope/gh-pages/search/us.json"   # 블로그 검색 색인 — 종목마다 다음 실적일(ne)
_search_ne = None


def _days_left(day, today):
    return (datetime.date.fromisoformat(day) - datetime.date.fromisoformat(today)).days


def _next_fomc(today):
    """다음 FOMC 정기 결정일 — 로컬 저장소 캘린더, 없으면(정기 실행) 저장소의 daily_stats.json."""
    r = _next_cal(os.path.join(CAL_DIR, "fomc.csv"), today, scheduled="True")
    if r:
        return r
    try:
        with open(DAILY_STATS, encoding="utf-8") as f:
            fut = [d for d in json.load(f).get("fomc_upcoming") or [] if d >= today]
    except (OSError, ValueError):
        return None
    return {"day": min(fut), "days_left": _days_left(min(fut), today)} if fut else None


def _next_earn(sym, today):
    """다음 자사 실적일 — 블로그 검색 색인(종목 페이지와 같은 값, 하루 한 번 갱신), 받지 못하면 로컬 저장소 캘린더."""
    global _search_ne
    if _search_ne is None:
        _search_ne = {}
        try:
            import urllib.request
            with urllib.request.urlopen(SEARCH_US, timeout=15) as resp:
                _search_ne = {x.get("s"): x.get("ne") for x in json.load(resp).get("stocks") or [] if x.get("ne")}
        except Exception as e:  # noqa: BLE001
            print(f"[aggregate] 검색 색인 실적일 없음 — 로컬 캘린더로: {str(e)[:80]}")
    ne = _search_ne.get(sym)
    if ne and ne >= today:
        return {"day": ne, "days_left": _days_left(ne, today)}
    return _next_cal(os.path.join(CAL_DIR, "earnings.csv"), today, symbol=sym)


def _ark_trades(conn, since):
    """우드 — ARK 매매 공시 최근 줄 (제목 "ARK trades YYYY-MM-DD: buy A, B / sell C")  → [{day, buy[], sell[]}] 최신 순 3일."""
    out = []
    for r in conn.execute("SELECT title FROM statements WHERE speaker='wood' AND attribution='trade' AND published_at >= ? ORDER BY published_at DESC LIMIT 3", (since,)):
        t = r["title"]
        if ": " not in t:
            continue
        day = t.split(":")[0].split()[-1]
        buy, sell = [], []
        for part in t.split(": ", 1)[1].split(" / "):
            part = part.strip()
            if part.startswith("buy "):
                buy = [x.strip() for x in part[4:].split(",") if x.strip()]
            elif part.startswith("sell "):
                sell = [x.strip() for x in part[5:].split(",") if x.strip()]
        out.append({"day": day, "buy": buy, "sell": sell})
    return out


def profiles(conn, sigs30=None):
    """인물별 '발언 특징' — 최근 30일 신호에서
    주제 · 대상 국가 · 언급 종목의 건수와 방향, 발언 경로(본인 글 · 기관 발표 · 매매 공시 · 보도), 연준 연설자, ARK 매매, 다음 FOMC · 다음 실적.
    화면은 인물군별로 다른 줄을 고른다 (render_html._profile_card). 값이 없는 줄은 생략."""
    if sigs30 is None:
        sigs30 = build_signals(_labeled(conn, _ago(days=STRIP_DAYS)))
    today = _now().astimezone(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d")
    fomc = _next_fomc(today)
    out = {}
    for s in sigs30:
        p = out.setdefault(s["speaker"], {"n": 0, "dirs": {"positive": 0, "negative": 0, "neutral": 0}, "paths": {},
                                         "topics": {}, "countries": {}, "companies": {}, "sub_speakers": {}})
        d = s["direction"] if s["direction"] in p["dirs"] else "neutral"
        p["n"] += 1
        p["dirs"][d] += 1
        path = s["attribution"] if s["source_kind"] == "primary" else "report"
        p["paths"][path] = p["paths"].get(path, 0) + 1
        for field, names in (("topics", [s["topic"]]), ("countries", [c for c in s["countries"] if c != "US"]), ("companies", s["companies"]),
                             ("sub_speakers", [s["lead"]["sub_speaker"]] if s["speaker"] == "fed" and s["lead"]["sub_speaker"] not in (None, "", "fomc") else [])):
            for n in names:
                e = p[field].setdefault(n, {"name": n, "n": 0, "positive": 0, "negative": 0, "neutral": 0})
                e["n"] += 1
                e[d] += 1
    for sp, p in out.items():
        for field in ("topics", "countries", "companies", "sub_speakers"):
            p[field] = sorted(p[field].values(), key=lambda e: -e["n"])[:PROFILE_TOP]
        g = config.PEOPLE[sp]["group"]
        if sp == "fed":
            p["next_fomc"] = fomc
        if sp == "wood":
            p["trades"] = _ark_trades(conn, _ago(days=STRIP_DAYS))
        if g == "ceo" and sp in CEO_TICKER:
            p["ticker"] = CEO_TICKER[sp]
            p["next_earnings"] = _next_earn(CEO_TICKER[sp], today)
    return out


BROAD_TOPICS = {"Industry View", "Other", "Personal", "Media/Press"}   # 무엇이든 담기는 넓은 주제 — 말이 많은 인물은 매일 걸려 `N일째 같은 주제` 가 의미 없이 늘어난다 (머스크가 25일째로 나오던 것)


def _novelty(key, topic_days):
    """{"streak": 오늘 포함 며칠째, "first30": 직전 30일에 없던 주제}. 오늘 칸(0)이 비어 있으면(집계 시각 차이) 어제부터 센다.
    넓은 주제(BROAD_TOPICS)는 세지 않는다."""
    if not topic_days or key.split("|", 1)[-1] in BROAD_TOPICS:
        return None
    start = 0 if key in topic_days[0] else (1 if len(topic_days) > 1 and key in topic_days[1] else 0)
    streak = 0
    for d in range(start, min(len(topic_days), STRIP_DAYS)):
        if key in topic_days[d]:
            streak += 1
        else:
            break
    first30 = not any(key in topic_days[d] for d in range(start + 1, min(len(topic_days), STRIP_DAYS + 1)))
    return {"streak": streak, "first30": first30}


def enrich(people, out):
    """발언마다 (기획 9-4): path = 경로표(paths.resolve) · reaction = 닿는 자산의 D 일 등락 · novelty · next = 다음 날짜(FOMC · 자사 실적).
    가격은 prices.ensure 로 한 번에 받는다 (yfinance 가 막히면 캐시, 없으면 그 자산 줄만 빠진다)."""
    today = _now().astimezone(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d")
    fomc = _next_fomc(today)
    earn = {}
    need = set()
    for p in people:
        for s in p["signals"]:
            s["group"] = p["group"]
            own = CEO_TICKER.get(p["speaker"])
            s["path"] = paths.resolve(s, own_ticker=own if own and _about_own(s, own) else None)
            if s["path"]:
                need.update(s["path"]["assets"])
    try:
        prices.ensure(sorted(need))
    except Exception as e:  # noqa: BLE001
        print(f"[aggregate] 가격 갱신 실패 — 캐시로: {str(e)[:80]}")
    for p in people:
        for s in p["signals"]:
            s["novelty"] = _novelty(f'{s["speaker"]}|{s["topic"]}', out.get("topic_days") or [])
            s["reaction"] = None
            if s["path"]:
                d = prices.effective_day(s["first_at"])
                rs = [(sym, prices.reaction(sym, d)) for sym in s["path"]["assets"]]
                rs = [(sym, r) for sym, r in rs if r]
                mkt = prices.reaction("SPY", d) if "SPY" not in s["path"]["assets"] else None   # 비교 대상 (가이드라인 1-4-1): 시장 전체가 같이 움직인 날인지
                s["reaction"] = {"day": d, "assets": [{"symbol": sym, **r} for sym, r in rs],
                                 "market": ({"symbol": "SPY", **mkt} if mkt and not mkt.get("pending") else None)} if rs else None
            nxt = None
            if s["topic"] == "Fed" and fomc:
                nxt = {"kind": "FOMC", **fomc}
            elif p["group"] == "ceo" and p["speaker"] in CEO_TICKER and _about_own(s, CEO_TICKER[p["speaker"]]):   # 자사 이야기일 때만 (머스크 모든 발언에 테슬라 실적일이 붙던 것)
                t = CEO_TICKER[p["speaker"]]
                if t not in earn:
                    earn[t] = _next_earn(t, today)
                if earn[t]:
                    nxt = {"kind": f"{t} 실적", **earn[t]}
            s["next"] = nxt if (nxt and nxt["days_left"] > 0) else None


def market_context():
    """데일리 리포트 최신 이력 — 로컬은 상태 브랜치에서, CI 는 꺼내 둔 파일에서. 실패하면 None."""
    hist_dir = os.path.join(config.BASE_DIR, "..", "daily-report", "output", "state", "history")
    try:
        if os.path.isdir(hist_dir) and os.listdir(hist_dir):
            with open(os.path.join(hist_dir, sorted(os.listdir(hist_dir))[-1]), encoding="utf-8") as f:
                d = json.load(f)
        else:
            names = subprocess.run(["git", "ls-tree", "--name-only", "state/report-state",
                                    "experiments/daily-report/output/state/history/"], capture_output=True, text=True,
                                   check=True, cwd=config.BASE_DIR).stdout.split()
            d = json.loads(subprocess.run(["git", "show", f"state/report-state:{sorted(names)[-1]}"], capture_output=True,
                                          text=True, check=True, cwd=config.BASE_DIR).stdout)
    except Exception as e:  # noqa: BLE001
        print(f"[aggregate] 시장 맥락 없음: {str(e)[:80]}")
        return None
    rg, sr = d.get("regime") or {}, d.get("series") or {}
    return {"as_of": d.get("as_of"), "score": rg.get("score"), "label": rg.get("label"), "delta": rg.get("delta"),
            "spx_1d": (sr.get("^GSPC") or {}).get("ret_1d"), "ndx_1d": (sr.get("^IXIC") or {}).get("ret_1d")}


def build(conn, path=None):
    signals = build_signals(_labeled(conn, _ago(hours=WINDOW_HOURS), today=True))
    people = by_person(signals)
    pend = conn.execute("""SELECT COUNT(*) FROM statements WHERE published_at >= ? AND noise_reason IS NULL AND analyzed_at IS NULL
                             AND (source_kind='primary' OR (group_id=id AND is_statement=1 AND dup_of_primary IS NULL))""",
                        (_ago(hours=WINDOW_HOURS),)).fetchone()[0]
    out = {
        "generated_at": _now().strftime("%Y-%m-%dT%H:%M:%SZ"), "window_hours": WINDOW_HOURS,   # 기준 시각 — 매드머니 갱신(PEOPLE_NOW = 아침 기준)도 아침 값을 그대로 이어 쓴다
        "event_count": len(signals), "people_count": len(people),
        "only_reports": bool(signals) and all(s["source_kind"] == "secondary" for s in signals),
        "pending": pend,
        "people": people,
        "trend_changes": trend_changes(conn),
        "market": market_context(),
    }
    out.update(history(conn))   # 추이 탭 — 인물 목록 · 주제 반복 막대 · 언급 대상 · 인물 띠
    enrich(people, out)   # 발언 카드의 닿는 곳 · 그날 시장 · 새로운가 · 다음 날짜 (기획 9절, 2026-10-25)
    path = path or os.path.join(config.OUTPUT_DIR, "radar.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, default=str)
    print(f"[aggregate] 신호 {len(signals)}개 · 인물 {len(people)}명 · 추이 변화 {len(out['trend_changes'])}줄 · 미분류 {pend} → {path}")
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    build(db.connect())
