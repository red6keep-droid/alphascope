"""미국 데일리 뉴스 재료 정리 — 기사(CNBC) 와 유튜브 방송 주제를 **같은 뉴스끼리 묶고**, 규칙으로 `꼭 볼 뉴스` 를 고르고,
팝업(요약 다섯 줄 · 관련 종목 오늘 등락 · 몇 곳이 다뤘나)의 재료를 만든다. 그리는 일은 render_html.sec_news.

왜 규칙인가 : 데일리 AI 가 고른 3~5건은 기준이 보이지 않았다. 점수는 전부 우리 데이터 — 다룬 방송 수 · 관련 자산의 그날 움직임 · 예상 밖 표시 · 최근성.
             툴팁에 그대로 적는다. AI 는 묶기(news_stories) · 요약(news_summary)만.
"""

import datetime
import hashlib
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, ".."))
import media_feed  # noqa: E402
import news_stories  # noqa: E402
import news_summary  # noqa: E402

STATE_DIR = os.path.join(BASE, "output", "state")
DATA_DIR = os.path.join(BASE, "output", "data")   # 깃 밖 — 첫 문단 캐시
PICK_N = 5
LIST_SHOWN = 10
RECENT_HOURS = 12
MOVE_CAP = 4.0
STOCKS_URL = "https://raw.githubusercontent.com/red6keep-droid/alphascope/gh-pages/stocks.json"
_stocks = None




def _seed_home_summaries(cache_path):
    """gh-pages 의 홈 요약 캐시(news_summaries_home.json, 열쇠 = 같은 item_id)를 데일리 캐시에 없는 것만 채운다. 못 받으면 그냥 지나간다."""
    import requests
    try:
        home = requests.get("https://raw.githubusercontent.com/red6keep-droid/alphascope/gh-pages/news_summaries_home.json", timeout=15).json()
    except Exception:  # noqa: BLE001
        return
    cache = news_summary._load(cache_path)
    add = {k: v for k, v in home.items() if k not in cache and isinstance(v, dict) and v.get("lines")}
    if add:
        cache.update(add)
        news_summary._save(cache_path, cache)
        print(f"[news_pick] 홈 요약 {len(add)}건 재사용")


# 뉴스 탭 분야 탭 = 8개 묶음.
# 근거 = 방송 이슈 12일 1,467건 하루 평균 — 하루 10건 안팎씩 되게 작은 분야를 뜻이 가까운 큰 탭에 붙였다
TAB_GROUP = {"AI_CAPEX": "AI · 반도체", "EARNINGS": "실적 · 기업", "CORP_EVENT": "실적 · 기업", "INVESTOR_CALLS": "실적 · 기업",
             "RATES_FED": "금리 · 경기", "INFLATION": "금리 · 경기", "GROWTH_JOBS": "금리 · 경기",
             "FISCAL_POLITICS": "정치 · 규제", "REGULATION": "정치 · 규제", "GEOPOLITICS": "지정학 · 무역", "TARIFF_TRADE": "지정학 · 무역",
             "OIL_ENERGY": "유가 · 원자재"}   # 나머지(수급 · 신용 · 환율 · 부동산 · 암호화폐 · 그 밖) = 시장 · 기타


def tab_of(theme_ko):
    import issue_codes
    code = next((c for c, n in issue_codes.ISSUE_KO.items() if n == theme_ko), "OTHER")
    return TAB_GROUP.get(code, "시장 · 기타")


def tab_order(picks, rest):
    """분야 탭 순서 (P358): 주요 뉴스 1번 기사의 탭 → 2번 … (같은 탭은 한 번) → 나머지 탭은 그날 건수 많은 순. 값 = [(탭, 건수)]."""
    counts = {}
    for g in picks + rest:
        t = tab_of(g["theme"])
        counts[t] = counts.get(t, 0) + 1
    order = list(dict.fromkeys(tab_of(g["theme"]) for g in picks))
    order += [t for t, _ in sorted(counts.items(), key=lambda kv: -kv[1]) if t not in order]
    return [(t, counts[t]) for t in order]

def _issue_ko(n):
    """CNBC 기사 분야 = 기록 이슈 코드 이름. 옛 theme(8개 화면 어휘)은 issue 가 없을 때만."""
    import issue_codes
    iss = n.get("issue")
    return issue_codes.ISSUE_KO.get(iss) if iss in issue_codes.ISSUE_KO else (n.get("theme") or "그 밖")

def item_id(link):
    return hashlib.sha1(str(link or "").encode()).hexdigest()[:12]   # fetch_news._iid · collect_news.process 와 같은 열쇠


def _iso(s):
    """'YYYY-MM-DD HH:MM:SS'(UTC, 기사) · ISO(방송) → 'YYYY-MM-DDTHH:MM' 비교용."""
    s = str(s or "").replace(" ", "T")
    return s[:16]


def stocks():
    """{티커: {name, p, cp}} — 홈 종목 카드가 쓰는 gh-pages stocks.json (오늘 등락). 못 읽으면 {}."""
    global _stocks
    if _stocks is not None:
        return _stocks
    data = None
    try:
        path = os.environ.get("STOCK_PAGES_JSON")
        if path and os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        else:
            import urllib.request
            with urllib.request.urlopen(urllib.request.Request(STOCKS_URL, headers={"User-Agent": "alphascope"}), timeout=15) as r:
                data = json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"[news_pick] 종목 등락 목록 없음 : {str(e)[:80]}")
    _stocks = {x["s"]: x for x in ((data or {}).get("stocks") or []) if x.get("s")}
    global _notable
    _notable = (data or {}).get("notable") or {}
    return _stocks


_notable = None


def notable():
    """같은 stocks.json 의 `notable` — 최근 급락일에 버틴 종목(종목 레이더 crash_watch, 홈 `주목할 종목` 카드와 같은 재료). 데일리 `급락한 날 버틴 종목은?`. 못 읽으면 {}."""
    if _notable is None:
        stocks()
    return _notable or {}


def prev_run():
    """지난 실행의 기사 주소 집합 · 시각 — `N`(새 뉴스) 표시용. state/last 는 이번 실행 전 마지막 글."""
    try:
        with open(os.path.join(STATE_DIR, "last", "report_input.json"), encoding="utf-8") as f:
            d = json.load(f)
        return {"links": {x.get("link") for x in d.get("news") or []}, "at": _iso(str(d.get("updated_at") or "").replace("Z", ""))}
    except (OSError, ValueError):
        return {"links": set(), "at": ""}


def bundle_thin_facts(stories):
    """한국 사실 기사 한 줄짜리 묶음 — design_kit `한 줄짜리 묶음` · 미국 종목 페이지(nvda _bundles) · 한국 홈과 같은 규칙.
    같은 사건 묶기(news_stories) 뒤에도 혼자 남은 사실 1줄 사건만: 같은 분야 2 ~ 10건 한 줄(bundle_sizes), 분야에 하나뿐이면 `그 밖`.
    대표(굵은 제목) = 보도 많은 사건 · 보조 줄 = 둘째 사건 · 출처 = 대표의 `보도 n곳` · 팝업 = 묶인 사건의 사실 줄 전부(kind head → bundle_pop_body).
    한국 사실이 없으면(미국) 그대로. AI 0."""
    import design_kit as _dk
    def thin(g):
        it = g["items"][0] if len(g["items"]) == 1 else None
        return bool(it) and it["kind"] == "fact" and len([x for x in it.get("lines") or [] if x]) < 2
    keep = [g for g in stories if not thin(g)]
    pool = {}
    for g in stories:
        if thin(g):
            pool.setdefault(g["items"][0].get("theme") or "그 밖", []).append(g["items"][0])
    lone = [x for k, v in pool.items() if k != "그 밖" and len(v) == 1 for x in v]
    pool = {k: v for k, v in pool.items() if k == "그 밖" or len(v) > 1}
    if lone:
        pool["그 밖"] = pool.get("그 밖", []) + lone
    for k, rows in pool.items():
        if len(rows) == 1:   # 한 줄짜리가 전체에 하나뿐 = 그대로
            x = rows[0]
            keep.append({"id": "h" + x["id"], "name": x["text"][:16], "short": x["text"][:8], "items": [x], "channels": [], "n_media": 0, "n_articles": 1,
                         "n_channels": 0, "theme": k, "latest": x.get("published_at") or ""})
            continue
        rows.sort(key=lambda x: str(x.get("published_at") or ""), reverse=True)
        rows.sort(key=lambda x: -(x.get("n_out") or 0))   # 대표 = 보도 많은 사건(같으면 최근)
        i = 0
        for n in _dk.bundle_sizes(len(rows)):
            part, i = rows[i:i + n], i + n
            rep = part[0]
            dirs = {x.get("market_dir") for x in part}
            pops = [{"line": rep["text"]}] + [{"line": (ln[0] if isinstance(ln, (tuple, list)) else ln), "by": (ln[1] if isinstance(ln, (tuple, list)) else "")}
                                            for x in part for ln in ((x.get("lines") or [x.get("detail") or x["text"]])[:1])]
            it = {"id": "b" + hashlib.sha1("|".join(x["id"] for x in part).encode()).hexdigest()[:11], "kind": "head", "text": rep["text"], "title": rep["text"],
                  "theme": k, "published_at": max(str(x.get("published_at") or "") for x in part), "url": None, "source": rep.get("source") or "",
                  "detail": part[1]["text"], "lines": [part[1]["text"]], "rows": pops, "related": list(dict.fromkeys(s for x in part for s in x.get("related") or []))[:4],
                  "surprise": next((x.get("surprise") for x in part if x.get("surprise")), None), "market_dir": dirs.pop() if len(dirs) == 1 else "neutral",
                  "n_out": rep.get("n_out") or 0, "new": any(x.get("new") for x in part)}
            keep.append({"id": "h" + it["id"], "name": it["text"][:16], "short": it["text"][:8], "items": [it], "channels": [], "n_media": 0, "n_articles": len(part),
                         "n_channels": 0, "theme": k, "latest": it["published_at"]})
    return keep


def build(input_data, analysis, media_lines, now=None, summarize=True, all_channels=None, prev=None, stories_cache=None, label="daily-stories", extra=None):
    """재료 → {"stories", "picks", "rest", "chips", "n_channels_all", "channels_all", "prev", "lines", "stocks"}.
    media_lines = media_feed.market_top(issues) (시장 · 업종 이슈, 48시간). analysis 는 없을 수 있다.
    한국 증시 리포트(M82) = 방송 + 한국 기사(extra), prev · stories_cache 를 따로 준다 (미국 데일리 상태를 쓰지 않게).
    extra = 이미 만든 항목 — kind "fact"(뉴스 수집기 사건별 사실: lines = (글, 출처) 줄 · n_out = 보도 곳 수)는
    방송과 같은 사건 묶기에 넣고, kind "head"(제목만 있는 기사 묶음: rows = 제목 · 매체 · 주소)는 AI 묶기 없이 한 줄씩. 미국 데일리는 extra 없이 지금 그대로."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    series = (analysis or {}).get("series") or {}
    sx = stocks()
    prev = prev if prev is not None else prev_run()
    items, src = [], {}
    for i, n in enumerate(input_data.get("news") or []):
        if not (n.get("headline_ko") or n.get("title")):
            continue
        it = {"id": item_id(n.get("link")), "kind": "article", "text": n.get("headline_ko") or n.get("title") or "", "theme": _issue_ko(n),
              "published_at": _iso(n.get("published")), "index": i, "url": n.get("link"), "source": n.get("source") or "CNBC",
              "detail": n.get("detail_ko") or "", "related": [s for s in (n.get("related") or []) if isinstance(s, str)],
              "surprise": n.get("surprise"), "market_dir": n.get("market_dir"), "title": n.get("title") or "", "snippet": n.get("summary") or "",
              "new": n.get("link") not in prev["links"]}
        items.append(it)
        src[it["id"]] = it
    for r in media_lines or []:
        it = {"id": "m" + str(r["id"]), "kind": "media", "text": r["topic"], "theme": r.get("theme") or "기타", "published_at": _iso(r["published_at"]),
              "url": r.get("url"), "source": r.get("channel") or "", "detail": r.get("note") or "", "related": list(r.get("tickers") or [])[:4],
              "surprise": r.get("surprise"), "market_dir": "uncertain" if r.get("split") else r.get("direction"), "channels": list(r.get("channels") or []),
              "n_videos": r.get("n_videos") or 1, "title": r["topic"],   # lines = 수집기 요약 다섯 줄 (batch 9 ⑧)
              "lines": [str(x) for x in (r.get("lines") or []) if x][:5], "new": _iso(r["published_at"]) > prev["at"] if prev["at"] else False}
        items.append(it)
        src[it["id"]] = it
    heads = []
    for it in extra or []:
        it = dict(it, new=it.get("published_at", "") > prev["at"] if prev["at"] else False)
        (heads if it["kind"] == "head" else items).append(it)
        src[it["id"]] = it
    stories = news_stories.group(items, cache_path=stories_cache or os.path.join(STATE_DIR, "news_stories.json"), label=label)
    for it in heads:   # 제목 묶음 = 이미 같은 사건끼리(수집기 event) — AI 묶기에 넣지 않고 한 줄씩
        stories.append({"id": "h" + it["id"], "name": it["text"][:16], "short": it["text"][:8], "items": [it], "channels": [], "n_media": 0, "n_articles": 1,
                        "n_channels": 0, "theme": it.get("theme") or "그 밖", "latest": it.get("published_at") or ""})
    stories = bundle_thin_facts(stories)   # 한국 사실 한 줄짜리 = 분야 묶음 (미국 · 홈과 같은 규칙)
    story_of = {it["id"]: g for g in stories for it in g["items"]}
    recent = (now - datetime.timedelta(hours=RECENT_HOURS)).strftime("%Y-%m-%dT%H:%M")

    def move(it):
        best = 0.0
        for s in it.get("related") or []:
            v = (series.get(s) or {}).get("ret_1d")
            if v is None and s in sx:
                v = sx[s].get("cp")
            if v is not None:
                best = max(best, abs(float(v)))
        return min(best, MOVE_CAP)

    for g in stories:   # 대표 = 요약 줄이 있는 최신 기사(한국 사실 기사 포함) → 없으면 최신 기사 → 최신 방송
        arts = [x for x in g["items"] if x["kind"] in ("article", "fact", "head")]
        g["rep"] = next((x for x in arts if x.get("detail")), arts[0] if arts else g["items"][0])
        g["new"] = any(x.get("new") for x in g["items"])
        why = []
        score = 0.0
        if g["n_channels"] >= 2:
            score += min(g["n_channels"], 10) * 2
            why.append(f"방송 {g['n_channels']}곳")
        n_out = max((x.get("n_out") or 0 for x in g["items"]), default=0)   # 한국 사실 기사 = 보도 곳 수, 방송 곳 수와 같은 무게
        if n_out >= 2:
            score += min(n_out, 10) * 2
            why.append(f"보도 {n_out}곳")
        mv = max((move(x) for x in g["items"]), default=0.0)
        if mv >= 1:
            score += mv
            why.append(f"관련 자산 {mv:.1f}% 움직임")
        if any(x.get("surprise") for x in g["items"]):
            score += 2
            why.append("예상 밖")
        if any(x.get("market_dir") in ("positive", "negative") for x in g["items"]):
            score += 1
            why.append("시장 방향 있음")
        if g["latest"] >= recent:
            score += 1
            why.append("12시간 안")
        g["score"], g["why"] = score, why
    lines = {}
    if os.environ.get("NEWS_NO_AI"):
        lines = {k: v["lines"] for k, v in news_summary._load(os.path.join(STATE_DIR, "news_summaries.json")).items()}
    if summarize and not os.environ.get("NEWS_NO_AI"):   # NEWS_NO_AI=1: 캐시된 요약만 (목업 · 다시 그리기)
        reps = [g["rep"] for g in stories if g["rep"]["kind"] == "article"]
        _seed_home_summaries(os.path.join(STATE_DIR, "news_summaries.json"))   # 홈(06:45)이 이미 요약한 CNBC 기사는 다시 AI 에 보내지 않는다 (2026-11-07 P342)
        try:
            lines = news_summary.summarize([{"item_id": x["id"], "title": x["title"], "url": x["url"], "snippet": x["snippet"]} for x in reps],
                                           cache_path=os.path.join(STATE_DIR, "news_summaries.json"), lead_cache=os.path.join(DATA_DIR, "leads.json"), label="daily-summary")
        except Exception as e:  # noqa: BLE001
            print(f"[news_pick] 요약 실패 — 요약 줄 하나로 : {str(e)[:100]}")
    # 요약 두 줄 못 되는 뉴스는 독자 목록에서 뺀다 — 기록 · 방향 막대 · n곳은 그대로
    # 묶음 안에 두 줄 이상인 기사 · 방송이 있으면 그것을 대표로 바꾼다
    checked = bool(summarize or os.environ.get("NEWS_NO_AI"))   # 요약을 안 돌린 호출(기록용 summarize=False)은 기사를 거르지 않는다 — 방송은 수집기 줄이 늘 있다

    def pop_of(x):
        if x["kind"] == "article" and not checked:
            return ["", ""]
        ln = (lines.get(x["id"]) if x["kind"] == "article" else x.get("lines")) or []
        return [l for l in ln if l] if x["kind"] != "article" or checked else ln
    shown, hidden = [], 0
    for g in stories:
        if g["rep"]["kind"] in ("fact", "head") and pop_of(g["rep"]):   # 한국 사실 기사(2곳 이상 확인된 사실) · 제목 묶음은 한 줄이어도 싣는다 — 버리지 않기
            shown.append(g)
            continue
        if len(pop_of(g["rep"])) < 2:
            alt = [x for x in g["items"] if len(pop_of(x)) >= 2]
            if not alt:
                hidden += 1
                continue
            g["rep"] = next((x for x in alt if x["kind"] == "article"), alt[0])
        shown.append(g)
    if hidden:
        print(f"[news_pick] 요약 두 줄 못 된 뉴스 {hidden}건은 목록에서 뺌 (기록은 그대로)")
    ranked = sorted(shown, key=lambda g: g["latest"], reverse=True)   # 점수가 같으면 최근 것
    ranked.sort(key=lambda g: -g["score"])
    picks = [g for g in ranked if g["score"] > 0][:PICK_N]   # 빠진 자리는 다음 점수 순으로 채운다
    pick_ids = {g["id"] for g in picks}
    rest = sorted([g for g in shown if g["id"] not in pick_ids], key=lambda g: g["latest"], reverse=True)
    chips = {}
    for g in rest:
        chips[g["theme"]] = chips.get(g["theme"], 0) + 1
    all_ch = sorted(set(all_channels) if all_channels else {c for r in (media_lines or []) for c in (r.get("channels") or [])})   # 분모 = 48시간 안 영상이 있던 방송 전부
    return {"stories": stories, "picks": picks, "rest": rest, "chips": chips, "story_of": story_of, "lines": lines, "stocks": sx,
            "channels_all": all_ch, "n_channels_all": len(all_ch), "series": series, "prev": prev, "n_items": len(items)}


def as_report_news(built):
    """꼭 볼 뉴스 → report.out.json 의 news 칸 모양 [{index, why}] — 기록(record_store.daily_rows) · 검증이 보는 것. 기사가 대표인 묶음만(방송 대표는 index 가 없다)."""
    out = []
    for g in built["picks"]:
        if g["rep"]["kind"] == "article":
            out.append({"index": g["rep"]["index"], "why": " · ".join(g["why"]), "story": g["name"], "n_channels": g["n_channels"]})
    return out
