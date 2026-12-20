"""Newfact 뉴스 발행기 — 뉴스 수집기 글(블로그 저장소 news-text-blog posts)을 블로그 새 글로.

글은 수집기가 쓰고, 여기서는 읽기 · 검사 · 그리기(news_render) · 발행 · 기준일 고치기만.
블로그 AI = 방향 검사 하나(dir_check, 글마다 1회 · 기록만 — 글 내용 · 발행 여부를 바꾸지 않는다).
기획 = 비공개 doc/기획/뉴스-글-발행-기획.md (3절 발행기 · 2절 비교 칸), 요청 문서 = News-text-doc/요청-알파스코프-뉴스-글-발행.md.

    python experiments/news-posts/publish_news.py publish --draft        # 새 글 → Blogger 초안 (시험)
    python experiments/news-posts/publish_news.py publish                # 새 글 → 공개 발행 (운영)
    python experiments/news-posts/publish_news.py refresh [--draft]      # 장 마감 뒤: 아침 글의 관련 종목 표를 그날 값으로 고쳐 씀
    python experiments/news-posts/publish_news.py publish --dry --gcloud <계정>   # Blogger 없이 output/publish/ 에 HTML 만 (로컬 확인)

기준일:
- 관련 종목 표 = 한국 장이 끝난(15:40 KST 뒤) 마지막 날 값. 아침 글은 전 거래일 값으로 나가고, 표 제목 줄 오른쪽에 `11.23 종가 기준`.
- refresh 가 기준일 < 글 날짜인 글을 다시 그려 같은 주소에 고쳐 쓴다(PUT 1회). 고치기 전 · 뒤 값은 records.jsonl 에 둘 다 남긴다.
- 방문자 요청 0 — 값은 글 HTML 에 박힌다.

멈추는 규칙:
- 이미 나간 글(본문 data-news-post = slug)은 다시 내지 않는다.
- 글 날짜가 사흘보다 오래되면 내지 않는다(`지남` 기록).
- 검사(권유 말투 · 제목 금지 낱말 · 회사 이름 없는 주어 · 빈 본문)에 걸리면 그 글만 내지 않고 exit 1(워크플로가 알린다). 다른 글은 낸다.
- Blogger 가 새 글을 거절(429)하면 멈추고 다음 실행에 맡긴다.
"""
import argparse
import datetime
import json
import os
import re
import sys
import time
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(BASE, ".."))
sys.path.insert(0, os.path.join(BASE, "..", "daily-report"))
sys.path.insert(0, os.path.join(BASE, "..", "market-commentary"))
import news_render as NR  # noqa: E402
sys.path.insert(0, os.path.join(BASE, "..", "news_images"))
import dir_check as DC  # noqa: E402   방향 검사(기록만, 11-30) — 수집기 방향 칸을 Groq GPT-OSS 20B 에 한 번 더 묻는다. 글을 막지 않는다
import photo_pick as PP  # noqa: E402   자료 사진 — 사진 목록 photo_index.json · 사진 = photo.newfact.app

KST = datetime.timezone(datetime.timedelta(hours=9))
OUT = os.path.join(BASE, "output", "publish")
RAW = "https://raw.githubusercontent.com/red6keep-droid/alphascope/gh-pages"
MAX_AGE_DAYS = 0   # 오늘 날짜(한국 시간) 기사만 발행 · 고쳐 씀 — 어제 이전 기사는 내지 않는다
GAP_LIVE, GAP_DRAFT = 600, 3   # 새 글 사이 — 공개는 10분(기획 3절, 11-20 새 글 거절 1회 사례), 초안은 짧게. 운영(news-publish.yml)은 10분마다 1편이라 회차 안에서 기다리지 않는다(12-20)
ADVICE = re.compile(r"(?:매수|매도|사|팔|담으)세요|(?:매수|매도|투자|손절)하(?:세요|십시오|라)|비중을? ?(?:늘리|줄이)(?:세요|십시오)|추천합니다|권합니다|권유합니다|지금이 기회")
BAD_TITLE = re.compile(r"(폭망|대폭락 임박|무조건|100% 확실|확정적 상승|떡상|떡락)")   # 시황 해설 발행기와 같은 낱말
# 회사 이름 없이 회사를 주어로 쓴 꼴 — `회사 측` · `회사는` · `회사가` · `당사는`.
# 앞 글자가 한글이면 다른 낱말(자회사 · 모회사 · 지주회사), `두 회사` · `이 회사` 처럼 앞에서 가리키는 말이 있으면 그대로. 회사채 · 당사자는 꼴이 달라 안 걸린다.
NAMELESS_CO = re.compile(r"(?<![가-힣])(?<!두 )(?<!세 )(?<!네 )(?<!이 )(?<!그 )(?<!한 )(?<!각 )(?<!양 )(?<!여러 )(?<!같은 )(?<!다른 )(?<!모든 )(?<!해당 )"
                         r"(?:회사\s?측|회사(?:는|가)(?![가-힣])|당사(?:는|가)(?![가-힣]))")


def log(msg):
    print(f"[뉴스 발행] {msg}", flush=True)


def kst_now():
    return datetime.datetime.now(KST)


def _get_json(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "alphascope"}), timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        log(f"못 받음 {url.rsplit('/', 1)[-1]} — {str(e)[:120]}")
        return None


# ── 재료 ──────────────────────────────────────────────────────────────

def read_posts(a):
    if a.posts_json:
        return json.load(open(a.posts_json, encoding="utf-8"))
    import fetch_samples as F
    c = F.gcloud_token(a.gcloud) if a.gcloud else F.creds()
    return F.docs(c, "posts")


def attach_lines(a, posts):
    """수집기가 사건에 붙인 재료 지도 줄(facts.events `map_line`, 12-14 ~)을 글에 붙인다 — 글 주소(`post`)로, 없으면 사건 이름(`event`)으로.
    블로그 저장소 facts 문서(30일치 약 100개)를 실행마다 한 번 읽는다. 못 읽으면 줄 없이(같은 일 판정은 공시 줄만)."""
    if a.posts_json:
        return posts
    try:
        import fetch_samples as F
        c = F.gcloud_token(a.gcloud) if a.gcloud else F.creds()
        docs = sorted(F.docs(c, "facts"), key=lambda d: str(d.get("createdAt") or ""))
    except (Exception, SystemExit) as e:   # noqa: BLE001
        log(f"재료 줄 못 읽음 — {e}")
        return posts
    by_post, by_event = {}, {}
    for d in docs:   # 오래된 것부터 — 같은 사건은 최근 줄이 남는다
        for e in d.get("events") or []:
            line = e.get("map_line") or ""
            if not line:
                continue
            if e.get("post"):
                by_post[e["post"]] = line
            if e.get("event"):
                by_event[e["event"]] = line
    out = [dict(p, map_line=by_post.get(p.get("slug")) or by_event.get(p.get("event")) or "") for p in posts]
    log(f"재료 줄 붙음 {sum(1 for p in out if p['map_line'])}/{len(out)}편")
    return out


def read_lists():
    """종목 모아보기 목록(간단 종목 실행이 매일 올림) — 관련 종목 이름 · 주소 · 테마 구성. 시황 해설 발행기와 같은 읽는 순서."""
    lists, themes = {}, {}
    for mk in ("kr", "us"):
        for url in (f"https://alpha-scope.pages.dev/{mk}/_lists.json",
                    f"https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@quick-{mk}/{mk}/_lists.json"):
            d = _get_json(url)
            if d and d.get("rows"):
                lists.update({r["t"]: dict(r, mk=mk, _d=d.get("d")) for r in d["rows"]})   # _d = 목록 기준일 — 업종 평균(news_render.sector_moves)은 기사 기준일과 같을 때만
                themes[mk] = d.get("themes") or []
                log(f"종목 목록 {mk} {len(d['rows'])}줄")
                break
    return lists, themes


def read_links():
    iss = (_get_json(f"{RAW}/issues.json") or {}).get("issues") or []
    hyp = (_get_json(f"{RAW}/hypo.json") or {}).get("open") or []
    return iss, hyp


_closes = {}


NAVER_INDEX = {"^KS11": "KOSPI", "^KQ11": "KOSDAQ"}


def _naver_closes(sym, days=20):
    """네이버 일봉 종가 {날짜: 종가} 최근 days 일 — 한국 지수 · 종목의 예비(collect_kr 와 같은 출처 · 같은 주소). 못 받으면 {}."""
    code = NAVER_INDEX.get(sym) or (sym.split(".")[0] if sym.endswith((".KS", ".KQ")) else None)
    if not code:
        return {}
    end = kst_now().date()
    start = end - datetime.timedelta(days=days)
    url = (f"https://api.finance.naver.com/siseJson.naver?symbol={code}&requestType=1"
           f"&startTime={start:%Y%m%d}&endTime={end:%Y%m%d}&timeframe=day")
    try:
        txt = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=10).read().decode("utf-8", "ignore")
    except Exception as e:  # noqa: BLE001
        log(f"네이버 못 받음 {sym}: {str(e)[:80]}")
        return {}
    return {f"{d[:4]}-{d[4:6]}-{d[6:]}": float(c) for d, c in re.findall(r'\["(\d{8})",\s*[0-9.]+,\s*[0-9.]+,\s*[0-9.]+,\s*([0-9.]+)', txt)}


def closes_of(sym):
    """[(날짜, 종가)] 1년. 사슬 = 블로그 시세 규칙과 같게:
    한국 지수 · 종목 = 야후 → 네이버(최근 20일 — 빈 날짜를 메우고 다른 종가는 네이버 값으로, collect_kr._fix_last 와 같은 규칙.
    한국투자증권 대조 파일은 집 IP 실행에만 있어 여기선 없음) · 미국 = 야후 → 실패하면 price_source 예비 사슬(FRED · Polygon · Twelve Data …).
    11-26 아침 야후 코스피 · 코스닥에 11-25 가 빠져 뉴스 기준일이 11-24 로 밀렸던 것. 못 받으면 빈 목록(그 종목만 빠진다)."""
    if sym not in _closes:
        rows = []
        try:
            import yfinance as yf
            h = yf.Ticker(sym).history(period="1y", auto_adjust=False)["Close"].dropna()
            rows = [(str(i.date()), float(v)) for i, v in h.items()]
        except Exception as e:  # noqa: BLE001
            log(f"야후 못 받음 {sym}: {str(e)[:80]}")
        nav = _naver_closes(sym)
        if nav:
            have = dict(rows)
            fixed = [d for d, c in nav.items() if d not in have or abs(have[d] - c) > 1e-6 * max(1.0, c)]
            if fixed:
                have.update(nav)
                rows = sorted(have.items())
                log(f"{sym} 네이버로 메움 · 바꿈: {', '.join(sorted(fixed)[-5:])}")
        elif not rows and not NAVER_INDEX.get(sym) and not sym.endswith((".KS", ".KQ")):
            try:
                import price_source
                rows = price_source.daily_closes(sym, str(kst_now().date() - datetime.timedelta(days=370)))
                if rows:
                    log(f"{sym} 야후 대신 예비 사슬 {len(rows)}일")
            except Exception as e:  # noqa: BLE001
                log(f"예비 사슬 못 받음 {sym}: {str(e)[:80]}")
        _closes[sym] = rows
    return _closes[sym]


def closed_through(now):
    """한국 장이 끝난 마지막 날 — 15:40 KST 뒤면 오늘, 아니면 어제(주말 · 휴장은 _move 가 마지막 거래일로)."""
    return now.strftime("%Y-%m-%d") if now.hour * 60 + now.minute >= 15 * 60 + 40 else (now - datetime.timedelta(days=1)).strftime("%Y-%m-%d")


# ── 검사 · 그리기 ──────────────────────────────────────────────────────

def check(post):
    bad = []
    for k in ("title", "body", "date", "slug"):
        if not str(post.get(k) or "").strip():
            bad.append(f"빈 칸 {k}")
    for where in ("title", "summary", "body"):
        m = ADVICE.search(str(post.get(where) or ""))
        if m:
            bad.append(f"권유 말투 ({where}): {m.group(0)}")
    m = BAD_TITLE.search(str(post.get("title") or ""))
    if m:
        bad.append(f"제목 금지 낱말: {m.group(0)}")
    for where in ("title", "summary", "body"):
        m = NAMELESS_CO.search(str(post.get(where) or ""))
        if m:
            bad.append(f"회사 이름 없음 ({where}): {m.group(0)}")
    return bad


PHOTO_SRC = re.compile(r'src="https://photo\.newfact\.app/([0-9a-f]+)\.webp"')


def _utc(ts):
    try:
        return datetime.datetime.fromisoformat((ts or "").replace("Z", "+00:00")).astimezone(datetime.timezone.utc).isoformat(timespec="seconds")
    except ValueError:
        return ""


def used_photos(have, skip=None):
    """블로그 글(existing 결과)에 붙은 자료 사진 → {사진 id: 마지막 쓴 시각(UTC)}. 같은 분류 글끼리 돌려 쓰기(photo_pick._choose, 12-10). skip = 고칠 글 자신."""
    used = {}
    for slug, bp in have.items():
        m = PHOTO_SRC.search(bp.get("content") or "")
        if not m or slug == skip:
            continue
        at = _utc(bp.get("published") or bp.get("updated"))
        if at > used.get(m.group(1), ""):
            used[m.group(1)] = at
    return used


def draw(post, lists, themes, issues, forecasts, now, used=None, keep=None):
    market = NR.same_day(post, lists, closes_of, closed_through(now), now_kst=now, themes=themes)
    try:   # 사진 고르기가 실패해도 글은 사진 없이 낸다(빠진 자료는 빼고 발행)
        pick = PP.pick(post, NR.match_stocks(post, lists), used=used, keep=keep)
    except Exception as e:   # noqa: BLE001
        print(f"[자료 사진] 고르기 실패 — 사진 없이: {post.get('slug')} {e}")
        pick = None
    stored, html, meta = NR.render(post, market, lists, issues, forecasts, photo_html=PP.figure(pick, NR.dk.ticker_logo) if pick else "")
    rows = [{"t": x["ticker"], "chg": x["chg_pct"], "vs": x.get("vs"), "base": x.get("base")} for x in market.get("stocks") or []]
    photo = {"id": pick["photo"]["id"], "kind": pick["kind"], "why": pick["why"]} if pick else None   # 사진 없음 = None → records.jsonl 로 하루 몇 편인지 센다
    try:   # 고른 사진을 한 번 더 본 결과(제목과 어긋나 보이는 꼴) — 기록만, 발행은 막지 않는다
        doubt = PP.doubts(post, pick) if pick else []
    except Exception:   # noqa: BLE001
        doubt = []
    if photo and doubt:
        photo["doubt"] = doubt
        print(f"[자료 사진] 다시 볼 것 — {post.get('slug')}: {' · '.join(doubt)}")
    m = market.get("material") or {}
    mat = {"kind": m.get("kind"), "nth": m.get("nth"), "timeline_days": len(m.get("timeline") or [])} if m else None   # 기록 — 재료 종류 · 올해 n번째
    return stored, html, {**meta, "us_basis": market.get("us_basis"), "rows": rows, "photo": photo, "thread": NR.thread_key(market, post), "thread_by": NR.thread_by(market), "event_words": NR.event_words(post, market),
                          "material": mat, "trail": (market.get("trail") or {}).get("d0")}


def record(kind, post, meta, extra=None):
    """기록 한 줄 — 워크플로가 상태 저장소에 붙인다(기획 1절 `기록`: 사건 분류 × 관련 종목 × 그날 움직임)."""
    os.makedirs(OUT, exist_ok=True)
    row = {"kind": kind, "at": kst_now().isoformat(timespec="seconds"), "postId": post.get("id"), "slug": post.get("slug"),
           "date": post.get("date"), "cat": post.get("cat"), "direction": post.get("direction"),
           "basis": meta.get("basis"), "us_basis": meta.get("us_basis"), "stocks": meta.get("rows"), "photo": meta.get("photo"),
           "thread": meta.get("thread"), "news_thread": post.get("thread"), "material": meta.get("material"), "trail_d0": meta.get("trail"), "ev": post.get("_thread_ev"), **(extra or {})}
    with open(os.path.join(OUT, "records.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


# ── Blogger ──────────────────────────────────────────────────────────

class Blog:
    def __init__(self):
        import publish_blogger as PB
        self.PB = PB
        self.creds = PB._credentials()
        self.id = PB._blog_id(self.creds, os.environ.get("BLOG_URL", PB.DEFAULT_BLOG_URL))

    def _h(self):
        return {"Authorization": f"Bearer {self.creds.token}", "Content-Type": "application/json"}

    def existing(self, drafts, pages=0):
        """라벨 글(공개 · 초안) → {slug: Blogger 글}. 본문의 data-news-post 표시로 찾는다(제목은 수집기가 고칠 수 있어 쓰지 않는다).
        pages = 최근 고친 순으로 그 쪽수만(발행 확인 check 용 — 오늘 새 글 · 이어 쓴 글은 최근에 고친 글이다). 0 = 평소(최근 300편)."""
        import requests
        out, tok, n = {}, None, 0
        status = ["live", "draft"] if drafts else ["live"]
        while True:
            params = {"labels": NR.LABEL, "maxResults": 50, "fetchBodies": "true", "fetchImages": "false", "view": "ADMIN", "status": status}
            if pages:
                params["orderBy"] = "updated"
            if tok:
                params["pageToken"] = tok
            r = requests.get(f"{self.PB.BLOGGER_API}/blogs/{self.id}/posts", params=params, headers=self._h(), timeout=60)
            r.raise_for_status()
            j = r.json()
            for p in j.get("items") or []:
                m = re.search(r'data-news-post="([^"]+)"', p.get("content") or "")
                if m and m.group(1) not in out:
                    out[m.group(1)] = p
                a = re.search(r'data-news-also="([^"]*)"', p.get("content") or "")   # 이어 쓴 글 = 앞 글 slug 들도 이 글로(다시 새 글로 내지 않게)
                for old in filter(None, (a.group(1) if a else "").split(",")):
                    out.setdefault(old, p)
            tok = j.get("nextPageToken")
            n += 1
            if pages and n >= pages:
                return out
            if not tok or len(out) >= 300:   # 최근 300편이면 사흘 치를 넉넉히 덮는다
                return out

    def create(self, title, html, slug, draft):
        if not draft:   # 공개 = 영문 주소로 먼저 올리고 한글 제목으로 바꾼다(기획 3절)
            return self.PB.publish(title, html, labels=[NR.LABEL], slug_title=slug.replace("-", " "))
        r = self.PB._write("post", f"{self.PB.BLOGGER_API}/blogs/{self.id}/posts/", params={"isDraft": "true"}, headers=self._h(),
                           json={"kind": "blogger#post", "title": title, "content": html, "labels": [NR.LABEL]}, timeout=60)
        r.raise_for_status()
        return r.json().get("url") or f"(초안 {r.json().get('id')})"

    def delete(self, post_id):
        r = self.PB._write("delete", f"{self.PB.BLOGGER_API}/blogs/{self.id}/posts/{post_id}", headers=self._h(), timeout=60)
        r.raise_for_status()

    def revert(self, post_id):
        """공개 글 → 초안(주소에서 내림 · 글은 남는다)."""
        r = self.PB._write("post", f"{self.PB.BLOGGER_API}/blogs/{self.id}/posts/{post_id}/revert", headers=self._h(), timeout=60)
        r.raise_for_status()

    def update(self, old, html, title=None):
        r = self.PB._write("put", f"{self.PB.BLOGGER_API}/blogs/{self.id}/posts/{old['id']}", headers=self._h(),
                           json={"kind": "blogger#post", "id": old["id"], "title": title or old.get("title"), "content": html, "labels": old.get("labels") or [NR.LABEL]}, timeout=60)
        r.raise_for_status()


# ── 단계 ────────────────────────────────────────────────────────────

CONT_DAYS = 7   # 같은 일 판정 — 같은 종목 · 같은 재료 지도 줄 글이 7일 안에 있으면 그 주소를 이어 쓴다
OLD_KIND = {"수주": "A3", "증자": "A9-1"}   # 12-14 전 글의 data-news-kind(재료 종류) → 지도 줄


def _attr(content, name):
    m = re.search(name + r'="([^"]*)"', content or "")
    return m.group(1) if m else ""


def thread_of(p, meta, have):
    """같은 일로 이어 쓸 앞 글(Blogger 글) — 열쇠(종목, 재료 지도 줄)가 같고 글 날짜가 7일 안 · 공개 글 · 자기 자신 아님. 여럿이면 가장 최근.
    열쇠 줄을 수집기 사건 줄(뉴스)로 정한 글은 앞 글과 사건 이름 낱말(종목 이름 뺀 것)이 하나라도 겹쳐야 같은 일 — 같은 줄의 다른 일
    (한 회사의 다른 신제품 등)을 한 주소로 합치지 않는다. 앞 글에 낱말이 없으면(12-14 전 글) 이어 쓰지 않는다."""
    lo = (datetime.date.fromisoformat(p["date"]) - datetime.timedelta(days=CONT_DAYS)).isoformat()
    tid = str(p.get("thread") or "")
    if tid:   # 수집기 사건 번호(News-text-doc 69 · 71절, 본문 사실의 주체 · 대상으로 판정) — 있으면 이것만 본다(종목 · 줄 · 낱말 비교 안 함)
        best = None
        for slug, bp in have.items():
            c = bp.get("content") or ""
            if slug == p["slug"] or str(bp.get("status") or "").upper() == "DRAFT" or _attr(c, "data-news-post") != slug:
                continue
            if _attr(c, "data-news-thread") == tid and lo <= _attr(c, "data-news-date") <= p["date"]:
                if not best or _attr(c, "data-news-date") > _attr(best[1].get("content"), "data-news-date"):
                    best = (slug, bp)
        if best:
            return best
    main, kind = meta.get("thread") or ("", "")
    if not main or not kind:
        return None
    words = set(meta.get("event_words") or [])
    best = None
    for slug, bp in have.items():
        c = bp.get("content") or ""
        if slug == p["slug"] or str(bp.get("status") or "").upper() == "DRAFT" or _attr(c, "data-news-post") != slug:
            continue
        if tid and _attr(c, "data-news-thread"):   # 둘 다 사건 번호가 있는데 다르면 다른 일
            continue
        pk = _attr(c, "data-news-kind")
        if _attr(c, "data-news-main") != main or OLD_KIND.get(pk, pk) != kind or not lo <= _attr(c, "data-news-date") <= p["date"]:
            continue
        if meta.get("thread_by") == "뉴스" and not words & set(_attr(c, "data-news-event").split()):
            continue
        if not best or _attr(c, "data-news-date") > _attr(best[1].get("content"), "data-news-date"):
            best = (slug, bp)
    return best


def carry_thread(p, bp, old_slug):
    """앞 글에서 줄기 값을 넘겨받는다 — 첫 사건 날(Timeline · 재료 창 · 주가 기준일을 거기서부터) · 앞 글 slug 들."""
    c = bp.get("content") or ""
    also = [x for x in _attr(c, "data-news-also").split(",") if x]
    p = dict(p, _thread_ev=_attr(c, "data-news-ev") or None, _also=list(dict.fromkeys(also + [old_slug])))
    return p


THIN_CHARS = 400   # 12-20 사용자: 긴 글만 기사로 — 겹친 문단을 뺀 본문(작은 제목 빼고)이 이보다 짧으면 기사로 내지 않는다. 수집기 86절 R131(사실 수) 들어오면 다시 맞춤


def thin(p):
    """얇은 글 = 요약 상자 · 앞 문단과 겹친 문단을 뺀 뒤(news_render.fresh_paras) 본문 문단이 하나 이하이거나 글자가 THIN_CHARS 미만.
    새 글로 내지 않는다 — 같은 사건의 사실 줄은 홈 `오늘의 Newfact` 한 줄로 따로 실린다. 앞 글에 이어 쓰는 글(같은 일)은 얇아도 이어 쓴다."""
    own = (p.get("summary") or "").strip()
    shown, _ = NR.fresh_paras(own or NR._first_sentence(p.get("body")), p.get("body"), derived=not own)
    paras = [x for x in shown if not NR.HEAD.match(x)]
    return len(paras) <= 1 or sum(len(x) for x in paras) < THIN_CHARS


def stage_check(a):
    """10분마다 도는 발행 회차의 문(12-20) — 낼 글이 있나만 가볍게 본다: 수집기 오늘 글(조건 읽기) − 검사 걸림 − 이미 나간 글(최근 고친 100편).
    낼 글 수를 GITHUB_OUTPUT pending 으로. 0 이면 워크플로가 나머지 단계(견해 자료 받기 · 발행 · 기록 · 홈 카드)를 건너뛴다.
    여기서 놓쳐 '있다'로 잘못 보면 발행 단계가 전체 목록으로 다시 걸러 아무것도 안 낸다(해는 없음)."""
    import fetch_samples as F
    oldest = (kst_now().date() - datetime.timedelta(days=MAX_AGE_DAYS)).isoformat()
    c = F.gcloud_token(a.gcloud) if a.gcloud else F.creds()
    cand = [p for p in F.docs_since(c, "posts", "date", oldest) if p.get("slug") and not check(p) and not thin(p)]   # 얇은 글은 낼 글로 세지 않는다
    pend = []
    if cand:
        done = Blog().existing(drafts=False, pages=2)
        pend = [p["slug"] for p in cand if p["slug"] not in done]
    log(f"확인 — 오늘 글 {len(cand)}편 · 낼 글 {len(pend)}편" + (f" (먼저 {pend[0]})" if pend else ""))
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        open(out, "a", encoding="utf-8").write(f"pending={len(pend)}\n")
    return 0


def stage_publish(a):
    now = kst_now()
    posts = attach_lines(a, [p for p in read_posts(a) if p.get("slug")])
    log(f"수집기 글 {len(posts)}편")
    blog = None if a.dry else Blog()
    done = blog.existing(drafts=True) if blog else {}
    used = used_photos(done)   # 다른 글에 붙은 자료 사진 — 안 쓴 · 오래전 쓴 사진 먼저(12-10)
    # 공개 발행 때 같은 글의 시험 초안이 있으면 지우고 공개로 다시 낸다(영문 주소 · 홈 카드) — 공개 글이 이미 있으면 건너뜀
    drafts = {} if a.draft else {s: bp for s, bp in done.items() if str(bp.get("status") or "").upper() == "DRAFT"}
    done = {s: bp for s, bp in done.items() if s not in drafts}
    oldest = (now.date() - datetime.timedelta(days=MAX_AGE_DAYS)).isoformat()
    todo = sorted((p for p in posts if p["slug"] not in done), key=lambda p: str(p.get("createdAt") or p.get("date")))
    if not todo:
        log("새 글 없음")
        if blog and not a.draft:
            write_card(blog)
        return 0
    lists, themes = read_lists()
    issues, forecasts = read_links()
    blocked, sent, held = 0, 0, 0
    os.makedirs(OUT, exist_ok=True)
    for p in todo:
        if str(p.get("date") or "") < oldest:
            log(f"지남 — {p['slug']} ({p.get('date')}), 내지 않음")
            if not a.limit:   # 10분마다 1편 회차(--limit 1)는 기록하지 않는다 — 같은 지난 글이 회차마다 쌓인다(12-20 시험: 회차당 19줄)
                record("stale", p, {})
            continue
        bad = check(p)
        if bad:
            blocked += 1
            log(f"검사 걸림 — {p['slug']}: " + " · ".join(bad))
            record("blocked", p, {}, {"problems": bad})
            continue
        title, html, meta = draw(p, lists, themes, issues, forecasts, now, used=used)
        cont = thread_of(p, meta, done)   # 같은 일이면 새 글 대신 앞 글 주소를 이어 쓴다(기획 4절 ③)
        if cont:
            p = carry_thread(p, cont[1], cont[0])
            keep = PHOTO_SRC.search(cont[1].get("content") or "")
            title, html, meta = draw(p, lists, themes, issues, forecasts, now, used=used, keep=keep.group(1) if keep else None)
        if meta.get("photo"):   # 이번 실행에 낸 글끼리도 돌려 쓴다
            used[meta["photo"]["id"]] = _utc(kst_now().isoformat())
        if cont and not a.dry:
            if a.limit and sent >= a.limit:
                log(f"이번 실행 상한 {a.limit}편 — 나머지는 다음 실행")
                break
            blog.update(cont[1], html, title=title)
            done[p["slug"]] = dict(cont[1], content=html)
            sent += 1
            record("continue", p, meta, {"url": cont[1].get("url"), "into": cont[0], "dir_check": DC.ask(p, log)})
            log(f"이어 씀 — {title} · 앞 글 {cont[0]} · {cont[1].get('url')}")
            continue
        if thin(p):   # 새 글로는 내지 않는다(이어 쓰기는 위에서 끝남) — 회차마다 같은 줄이 쌓이지 않게 기록은 손 실행 때만
            held += 1
            log(f"얇은 글 — {p['slug']}, 새 글로 내지 않음")
            if not a.limit and not a.dry:
                record("thin", p, {})
            continue
        if a.dry:
            open(os.path.join(OUT, f"{p['slug']}.html"), "w", encoding="utf-8").write(html)
            log(f"dry — {title} · 기준 {meta['basis']} · 관련 종목 {len(meta['rows'])}" + (f" · 이어 씀 → {cont[0]}" if cont else ""))
            if a.dir_check:
                DC.ask(p, log)
            continue
        if a.limit and sent >= a.limit:
            log(f"이번 실행 상한 {a.limit}편 — 나머지는 다음 실행")
            break
        if sent:
            time.sleep(GAP_DRAFT if a.draft else GAP_LIVE)
        try:
            url = blog.create(title, html, p["slug"], a.draft)
        except Exception as e:  # noqa: BLE001
            if "429" in str(e):
                log("Blogger 새 글 거절(429) — 멈추고 다음 실행에")
                break
            raise
        if p["slug"] in drafts:   # 공개 글이 올라간 뒤에만 시험 초안을 지운다 (11-24 첫 공개 실행: 먼저 지우고 429 로 초안만 사라졌다)
            try:
                blog.delete(drafts[p["slug"]]["id"])
                log(f"시험 초안 지움 — {p['slug']}")
            except Exception as e:  # noqa: BLE001 — 초안이 남아도 공개 글은 나갔다
                log(f"시험 초안 못 지움 {p['slug']}: {str(e)[:80]}")
        sent += 1
        try:   # 방금 낸 글도 같은 일 판정 대상으로 — 한 회차에 같은 일 두 편(2곳 이상 사건 · 1급 한 곳 사건)이 오면 뒤 글은 이 글에 이어 쓴다
            done = {s: bp for s, bp in blog.existing(drafts=True).items() if a.draft or str(bp.get("status") or "").upper() != "DRAFT"}
        except Exception as e:  # noqa: BLE001
            log(f"글 목록 다시 읽기 실패 — 이번 회차 안 같은 일 판정은 앞 목록으로: {str(e)[:80]}")
        record("draft" if a.draft else "publish", p, meta, {"url": url, "dir_check": DC.ask(p, log)})
        log(f"{'초안' if a.draft else '발행'} — {title} · 기준 {meta['basis']} · {url}")
    log(f"끝 — {'초안' if a.draft else '발행'} {sent}편 · 검사 걸림 {blocked}편 · 얇은 글 {held}편")
    if blog and not a.draft:
        write_card(blog)
    return 1 if blocked else 0


def _text(html, attr):
    m = re.search(attr + r'[^>]*>(.*?)</p>', html or "", re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else ""


def _cat_dir(content):
    """글 본문 data-news-cat · data-news-dir(수집기 cat · direction) → {"cat", "direction"} — 오늘의 Newfact 줄 라벨(분야 · 방향). 옛 글은 빈 칸.
    mk = 수집기가 붙인 시장(data-news-mk, 수집기 posts.market "us" · 없으면 한국) — 홈 Newfact 카드가 한국 홈 · 미국 홈으로 나눈다(12-20). 칸 없는 옛 글 = kr."""
    m = re.search(r'data-news-mk="(us|kr)"', content or "")
    out = {"mk": m.group(1) if m else "kr"}
    for k, attr in (("cat", "data-news-cat"), ("direction", "data-news-dir")):
        m = re.search(attr + r'="([^"]*)"', content or "")
        if m and m.group(1):
            out[k] = m.group(1)
    return out


def _photo(content):
    """글 맨 위 자료 사진 주소(figure data-news-photo 안 img) — 홈 `Newfact 주요 기사` 카드의 정사각형 그림. 없으면 ""."""
    m = re.search(r'<figure[^>]*data-news-photo[^>]*>.{0,600}?<img[^>]*?src="([^"]+)"', content or "", re.S)
    return m.group(1) if m else ""


def write_card(blog):
    """홈 카드 `Newfact 주요 기사` 자료 = 오늘(한국 시간) 공개 글 전부(제목 · 요약 한 줄 · 주소 · 발행 시각) → output/publish/news-posts.json.
    워크플로가 gh-pages news-posts.json 으로 올린다 — 방문자는 이 파일 하나만 읽는다(jsDelivr, 다른 홈 카드와 같은 방식). 자르지 않는다(화면이 5개 + 접기)."""
    import html as H
    live = blog.existing(drafts=False)
    today = kst_now().date().isoformat()
    items = []
    for slug, bp in live.items():
        if _attr(bp.get("content"), "data-news-post") != slug:   # 이어 쓴 글의 앞 글 slug 줄 — 한 번만
            continue
        pub = (bp.get("updated") if _attr(bp.get("content"), "data-news-also") else None) or bp.get("published") or ""   # 이어 쓴 글 = 이어 쓴 시각
        try:
            pday = datetime.datetime.fromisoformat(pub.replace("Z", "+00:00")).astimezone(KST).date().isoformat()
        except ValueError:
            continue
        nd = re.search(r'data-news-date="([\d-]+)"', bp.get("content") or "")
        if pday != today or not nd or nd.group(1) != today:   # 기사 날짜도 오늘 — 11-23 기사를 11-24 에 공개해도 홈 카드엔 안 싣는다
            continue
        title = re.sub(r"^" + re.escape(NR.NAME) + r"\s*:\s*", "", bp.get("title") or "")
        items.append({"slug": slug, "title": H.unescape(title), "summary": H.unescape(_text(bp.get("content"), "data-seo-lead")),
                      "url": bp.get("url"), "published": pub, "date": nd.group(1), "img": _photo(bp.get("content")), **_cat_dir(bp.get("content"))})
    items.sort(key=lambda x: x["published"], reverse=True)
    # recent = 최근 48시간 공개 글 + 관련 정보에 나온 한국 종목 코드 — 종목 페이지 · 한국 리포트 뉴스에 Newfact 글 줄로. 홈은 items 만 읽는다(그대로)
    recent, cut = [], datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=48)
    for slug, bp in live.items():
        if _attr(bp.get("content"), "data-news-post") != slug:
            continue
        try:
            pt = datetime.datetime.fromisoformat(((bp.get("updated") if _attr(bp.get("content"), "data-news-also") else None) or bp.get("published") or "").replace("Z", "+00:00"))
        except ValueError:
            continue
        if pt < cut:
            continue
        c = bp.get("content") or ""
        m = re.search(r'data-news-stocks="([^"]*)"', c)
        codes = [x for x in (m.group(1).split(",") if m else re.findall(r'data-href="[^"]*-(\d{6})-stock\.html"', c)) if re.fullmatch(r"\d{6}", x)]   # 옛 글(칸 없음) = 관련 정보 종목 줄 주소
        title = re.sub(r"^" + re.escape(NR.NAME) + r"\s*:\s*", "", bp.get("title") or "")
        recent.append({"slug": slug, "title": H.unescape(title), "summary": H.unescape(_text(c, "data-seo-lead")), "url": bp.get("url"),
                       "published": bp.get("published"), "stocks": list(dict.fromkeys(codes)), "img": _photo(c), **_cat_dir(c)})
    recent.sort(key=lambda x: x["published"], reverse=True)
    os.makedirs(OUT, exist_ok=True)
    json.dump({"generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "items": items, "recent": recent},
              open(os.path.join(OUT, "news-posts.json"), "w", encoding="utf-8"), ensure_ascii=False)
    log(f"홈 카드 자료 {len(items)}편 · 최근 48시간 글 {len(recent)}편(종목 붙은 글 {sum(1 for x in recent if x['stocks'])})")


def new_opinions(post, lists, have_keys, now):
    """나간 글에 아직 없는 견해 짝 → [{d, text, by, key}] (없으면 []). 주인공 종목 = 그릴 때와 같은 규칙(NR.lead_stock)."""
    kr = [{"ticker": t, "name": n, "why": "기사", "mk": "kr"} for t, n, mk in NR.match_stocks(post, lists) if mk == "kr"]
    main = NR.lead_stock(post, {"stocks": kr, "market_wide": post.get("cat") in NR.MARKET_CATS})
    if not main:
        return []
    have = set(x for x in (have_keys or "").split(",") if x)
    ops = NR.OP.pairs(main["ticker"], main["name"], post.get("event") or "", NR.thread_day(post), now.date().isoformat(), NR.EVENT_STOP, NR.aliases_of(post, main))
    return [{k: o[k] for k in ("d", "text", "by", "key")} for o in ops if o["key"] not in have]


def stage_refresh(a):
    """기준일 < 글 날짜인 글(아침 글)을 그날 값으로 다시 그려 같은 주소에 고쳐 쓴다. 기준일이 안 바뀌면(휴장 · 아직 마감 전) 건드리지 않는다."""
    now = kst_now()
    blog = Blog()
    have = blog.existing(drafts=a.draft)
    oldest = (now.date() - datetime.timedelta(days=MAX_AGE_DAYS)).isoformat()
    stale, op_cands, op_new = {}, {}, {}
    op_from = (now.date() - datetime.timedelta(days=NR.OP.OP_DAYS)).isoformat()
    for slug, bp in have.items():
        c = bp.get("content") or ""
        if _attr(c, "data-news-post") != slug:   # 이어 쓴 글의 앞 글 slug 줄 — 글은 지금 slug 줄에서 한 번만 고친다
            continue
        d = re.search(r'data-news-date="([\d-]+)"', c)
        b = re.search(r'data-basis="([\d-]*)"', c)
        if a.redraw:   # 손으로: 그 날짜(YYYY-MM-DD) 또는 그 slug 글을 지금 규칙으로 다시 그림(11-29 자료 사진 붙여 보기) — 기준일 비교 안 함
            if a.redraw in (slug, d.group(1) if d else None):
                stale[slug] = (bp, b.group(1) if b else "")
        elif d and d.group(1) >= oldest and (not b or b.group(1) < d.group(1)):
            stale[slug] = (bp, b.group(1) if b else "")
        elif d and d.group(1) >= op_from:   # 지난 며칠 글 — 새 견해 짝이 생겼는지는 수집기 글을 읽은 뒤 본다
            op_cands[slug] = (bp, b.group(1) if b else "")
    if a.redraw and a.limit:
        stale = dict(list(stale.items())[:a.limit])
    lists, themes = read_lists()
    all_posts = None
    if op_cands and not a.redraw:
        log("견해 자료 — 리포트 요지 {}줄 · 방송 의견 {}줄 · 목표가 확인용 글 {}줄".format(*NR.OP.loaded()))
        all_posts = read_posts(a)
        for p in all_posts:
            if p.get("slug") in op_cands:
                bp, ob = op_cands[p["slug"]]
                c = bp.get("content") or ""
                if _attr(c, "data-news-also"):   # 이어 쓴 글 = 줄기의 첫 사건 날부터
                    p = dict(p, _thread_ev=_attr(c, "data-news-ev") or None)
                new = new_opinions(p, lists, _attr(c, "data-news-ops"), now)
                if new:
                    stale[p["slug"]], op_new[p["slug"]] = (bp, ob), new
    if not stale:
        log("고칠 글 없음")
        return 0
    posts = {p["slug"]: p for p in attach_lines(a, [p for p in (all_posts if all_posts is not None else read_posts(a)) if p.get("slug") in stale])}
    issues, forecasts = read_links()
    fixed, picked, pulled = 0, {}, 0
    for slug, (bp, old_basis) in stale.items():
        p = posts.get(slug)
        if not p:
            log(f"수집기에 글이 없어 못 고침 — {slug}")
            continue
        c = bp.get("content") or ""
        if _attr(c, "data-news-also"):   # 이어 쓴 글 = 줄기 값(첫 사건 날 · 앞 글 slug) 그대로
            p = dict(p, _thread_ev=_attr(c, "data-news-ev") or None, _also=[x for x in _attr(c, "data-news-also").split(",") if x])
        if a.redraw and a.withdraw_thin and thin(p) and str(bp.get("status") or "").upper() != "DRAFT" and not _attr(bp.get("content") or "", "data-news-also"):
            blog.revert(bp["id"])   # 이미 나간 얇은 글 = 초안으로 돌려 내림(이어 쓴 글은 두고 다시 그린다). 사실 줄은 홈 한 줄에 그대로
            pulled += 1
            record("withdraw", p, {}, {"url": bp.get("url"), "why": "thin"})
            log(f"내림(초안으로) — {slug} · {bp.get('url')}")
            continue
        cur = PHOTO_SRC.search(bp.get("content") or "")   # 기준일 고치기 = 붙은 사진 그대로 · 다시 그리기 = 다른 글과 안 겹치게 새로 고름
        title, html, meta = draw(p, lists, themes, issues, forecasts, now, used={**used_photos(have, skip=slug), **picked},
                                 keep=None if a.redraw else (cur.group(1) if cur else None))
        if meta.get("photo"):   # 이번 실행에 다시 그린 글끼리도 돌려 쓴다
            picked[meta["photo"]["id"]] = _utc(kst_now().isoformat())
        if not a.redraw and slug not in op_new and (not meta.get("basis") or meta["basis"] <= old_basis):
            log(f"기준일 그대로 {old_basis or '없음'} — {slug}")
            continue
        blog.update(bp, html)
        fixed += 1
        kind = "redraw" if a.redraw else "opinion" if slug in op_new else "refresh"
        record(kind, p, meta, {"before_basis": old_basis, "url": bp.get("url"), "opinions": op_new.get(slug)})
        log(f"고쳐 씀 — {slug} · 기준 {old_basis} → {meta['basis']}" + (f" · 견해 {len(op_new[slug])}줄 더함" if slug in op_new else ""))
    log(f"끝 — {fixed}편 고침" + (f" · {pulled}편 내림" if pulled else ""))
    if pulled and not a.draft:   # 내린 글이 홈 카드에 남지 않게(12-20) — 카드 파일은 원래 발행 단계만 다시 썼다
        write_card(blog)
    return 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["check", "publish", "refresh"])
    ap.add_argument("--draft", action="store_true", help="초안으로 (시험) — refresh 는 초안도 고친다")
    ap.add_argument("--dry", action="store_true", help="publish: Blogger 없이 output/publish/<slug>.html 만")
    ap.add_argument("--limit", type=int, default=0, help="publish: 이번 실행에 낼 최대 편수 (0 = 전부)")
    ap.add_argument("--dir-check", action="store_true", help="publish --dry: 방향 검사도 해 본다(로그만)")
    ap.add_argument("--posts-json", help="시험: 수집기 글 JSON 파일 (Firestore 대신)")
    ap.add_argument("--redraw", default="", help="refresh: 그 날짜(YYYY-MM-DD) 또는 slug 글을 지금 규칙으로 다시 그림(기준일 비교 없이, --limit 편수까지)")
    ap.add_argument("--withdraw-thin", action="store_true", help="refresh --redraw: 그 날짜 · slug 글 중 얇은 글(thin)은 다시 그리지 않고 초안으로 돌려 내린다")
    ap.add_argument("--gcloud", metavar="ACCOUNT", help="로컬: 서비스 계정 키 없이 gcloud 계정 토큰으로 읽기")
    a = ap.parse_args()
    sys.exit(stage_check(a) if a.stage == "check" else stage_publish(a) if a.stage == "publish" else stage_refresh(a))


if __name__ == "__main__":
    main()
