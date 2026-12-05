"""홈 띠 순위 다시 매기기 — 한국 장이 쉬는 날(주말 · 휴장일)에 kr-news.json 의 top 칸만 새로 쓴다.

    python experiments/kr-market-report/strip_refresh.py --facts STORE/kr/facts/latest.json --out deploy-home/kr-news.json
    python experiments/kr-market-report/strip_refresh.py --facts ... --out ... --force   # 장 여는 날에도 (시험)

평일은 한국 증시 리포트(main.py _strip_top, kr-stocks 15:50)가 방송 · 사실 기사 · Newfact 글로 순위를 매긴다.
쉬는 날은 그 실행이 없어 띠가 금요일 것에 머문다 → 한국 기사 공용 저장소 실행(kr-facts, 매일 09:20 · 18:20) 끝에서
그날 사실 기사 · Newfact 글을 새로 넣고, 지난 순위의 방송 줄은 점수 그대로 둔다. 점수 무게 = news_pick.build 와 같게
(보도 곳 수 ×2 · 시장 방향 +1 · 예상 밖 +2 · 12시간 안 +1). 쉬는 날이라 관련 종목 움직임 점수는 없다.
items(방송, 홈 아래 뉴스 목록 재료)는 그대로 둔다. AI 0 · Firestore 0 · 받기 = gh-pages kr-news.json · news-posts.json 각 1번.
쓸 것이 없으면(장 여는 날 · 받기 실패) 파일을 만들지 않는다 — 워크플로는 파일이 있을 때만 올린다.
"""
import argparse
import datetime
import hashlib
import json
import os
import sys
import urllib.request

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, os.path.join(_HERE, "..", "news-posts"))
import market_calendar as mc  # noqa: E402
import news_render as NR  # noqa: E402

KR_NEWS_URL = "https://raw.githubusercontent.com/red6keep-droid/alphascope/gh-pages/kr-news.json"
UTC = datetime.timezone.utc


def _utc16(iso):
    try:
        t = datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        return (t if t.tzinfo else t.replace(tzinfo=UTC)).astimezone(UTC).strftime("%Y-%m-%dT%H:%M")
    except ValueError:
        return str(iso)[:16]


def _score(n_out, direction, surprise, at16, recent):
    s = min(n_out, 10) * 2 if n_out >= 2 else 0
    if surprise:
        s += 2
    if direction in ("positive", "negative"):
        s += 1
    if at16 >= recent:
        s += 1
    return s


def build(facts_doc, old, posts, now=None):
    now = now or datetime.datetime.now(UTC)
    recent = (now - datetime.timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M")
    slugs = {p.get("slug") for p in posts}
    n_out_of_post, rows = {}, []
    for e in NR.fact_events((facts_doc or {}).get("facts") or []):
        facts = [f for f in e.get("facts") or [] if (f.get("sources") or 1) >= NR.FACTS_MIN_SOURCES]
        if not facts:
            continue
        sc = e.get("sourceCount") or 0
        if e.get("post") and e["post"] in slugs:   # 같은 사건 Newfact 글이 있으면 글 줄만 — 보도 곳 수는 글의 무게로
            n_out_of_post[e["post"]] = max(n_out_of_post.get(e["post"], 0), sc)
            continue
        parts = [(f["line"], f.get("by") or "") if f.get("line") else NR.fact_parts(f) for f in facts]
        at = _utc16(e.get("at"))
        rows.append({"title": e["event"], "kind": "fact", "score": _score(sc, NR.DIR_KIND.get(e.get("direction")), e.get("surprise"), at, recent),
                     "published": at, "lines": [p[0] for p in parts], "bys": [p[1] for p in parts], "link": None,
                     "id": "f" + hashlib.sha1(e["event"].encode()).hexdigest()[:11]})
    for p in posts:
        at = _utc16(p.get("published"))
        rows.append({"title": str(p.get("title") or "").strip(), "kind": "post", "published": at, "lines": [], "bys": [], "link": p.get("url"),
                     "score": _score(n_out_of_post.get(p.get("slug"), 0), None, None, at, recent)})
    for x in (old or {}).get("top") or []:   # 지난 순위의 방송 줄은 점수 그대로 — 사실 · 글은 위에서 새로 넣었다
        if x.get("kind") == "media":
            rows.append(dict(x, published=str(x.get("published") or "").replace("Z", "")[:16]))
    rows = [x for x in rows if x.get("title")]
    rows.sort(key=lambda x: x["published"], reverse=True)
    rows.sort(key=lambda x: -(x.get("score") or 0))
    for x in rows:
        x.pop("id", None)
        x["published"] = (x["published"] + ":00Z") if x["published"] else ""
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--facts", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    today = datetime.datetime.now(mc.KST).date().isoformat()
    if mc.is_session("kr", today) and not a.force:
        print(f"[strip] {today} 한국 장 여는 날 — 순위는 한국 증시 리포트가 매긴다, 건너뜀")
        return
    try:
        with urllib.request.urlopen(KR_NEWS_URL, timeout=20) as r:
            old = json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa: BLE001 — 지난 파일을 못 받으면 items 를 지울 수 있어 쓰지 않는다
        print(f"[strip] kr-news.json 못 받음 — 건너뜀: {str(e)[:100]}")
        return
    try:
        facts_doc = json.load(open(a.facts, encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"[strip] 사실 파일 못 읽음 — 방송 줄 · 글만: {str(e)[:100]}")
        facts_doc = None
    top = build(facts_doc, old, NR.recent_posts(48))
    if not top:
        print("[strip] 순위가 비었음 — 지난 파일 그대로")
        return
    old["top"] = top
    old["top_refreshed"] = datetime.datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(old, f, ensure_ascii=False)
    kinds = {}
    for x in top:
        kinds[x["kind"]] = kinds.get(x["kind"], 0) + 1
    print(f"[strip] 띠 순위 {len(top)}줄 {kinds} · 1위 {top[0]['title']} ({top[0]['score']})")


if __name__ == "__main__":
    main()
