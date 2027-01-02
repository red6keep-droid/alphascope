"""한국 기사 공용 저장소 — 수집기 블로그 저장소(news-text-blog)의 사건별 사실(facts) · 기사 제목(headlines)을 날짜별 공개 JSON 으로.

    FIREBASE_SERVICE_ACCOUNT=<블로그 서비스 계정 키> python experiments/news-posts/kr_facts_store.py --out store
    python experiments/news-posts/kr_facts_store.py --out store --gcloud <gcloud 로그인 계정>      # 로컬 시험
    python experiments/news-posts/kr_facts_store.py --out store --samples                        # 받은 표본(samples/)으로만

- 읽기만: news-text-blog `facts`(정기 실행 07:00 · 16:30, 30일 보관) · `headlines`(07:00 · 14:40 · 16:30). 블로그 서비스 계정 = roles/datastore.viewer.
- 쓰는 것(--out 폴더 = 상태 브랜치 kr-facts 를 꺼낸 자리 → Cloudflare Pages `newfact-news` 에 통째로):
    kr/facts/{YYYY-MM-DD}.json  그날(KST) 가장 늦은 정기 실행 가운데 싣는 조건을 넘은 사건이 있는 실행의 사건 + 그날 기사 제목 전부. 수집기가 30일 뒤 지워도 여기엔 남는다(기록).
                                늦은 실행이 0건이면(수집기가 사실마다 sources 를 모두 1로 보낸 실행 — 12-01 · 12-03 · 12-05 등) 그 앞 실행으로. 실행끼리 합치지는 않는다(아래 runs_by_day).
    kr/facts/latest.json        가장 최근 날 파일과 같은 내용 — 한국 홈 · 한국 증시 리포트 뉴스 탭이 읽는다
    kr/facts/index.json         날짜 목록(사건 수 · 제목 수)
    _headers                    CORS(블로그 도메인에서 읽기) · 캐시 10분
- 싣는 조건: fact_rule — 수집기 `eligible`(1급 한 곳 · 그 밖 두 곳 이상, 12-14 헌법 제13조 ④), 칸이 없는 옛 문서는 사건 · 사실 2곳 이상 · 발언은 verified 이고 익명 아닐 때만 인용.
  `eligible` · `grade` 는 사실에 넘겨 홈 · 리포트가 같은 규칙으로 다시 거른다. 매체명(`outlets`)은 넘기지 않는다(헌법 ③, 원본 kr/raw 에만).
  `copied` 사실은 수집기가 이미 뺐다. 언론사 이름 · 주소는 사실에 붙이지 않고, 같은 사건 제목 묶음(headlines)의 원문 보기로만.
  이 조건은 공개 여부 규칙이지 개수 상한이 아니다 — 조건을 넘은 사건 · 사실 · 제목은 전부 싣는다(자르기 없음).
- 비교 대상(헌법 제1조): 보도한 곳 수(`sourceCount`) · 숫자의 발표/예상(`numbers.kind`) · 숫자가 매체끼리 맞았나(`agreed`).
- 대상별 방향(`map_dirs`, 수집기 73절) · `thread` 도 싣는다. `유보` 는 수집기 갱신 줄(블로그 `chains` 문서 `updates` 의 `of: facts`, 82-3)이 오면
  그 사건 · 그 종목의 `dir` 을 새 방향으로 바꾸고 앞 값 · 날 · 까닭은 사건의 `hist` 칸에(헌법 제4조 10항). 단 갱신 줄(다음 단계 사건)이
  사건 날보다 뒤 날이면 그날 뒤에 일어난 일이라 방향은 `유보` 그대로 두고 그 대상 칸의 `later`(나중에 밝혀진 것)에만 적는다. 날짜 파일은 회차마다 다시 만들어지므로
  갱신은 다시 만든 뒤 매번 적용한다(같은 갱신 줄 번호 = hist 의 id 면 건너뜀). 수집기가 30일 뒤 지운 날 파일도 폴더에 남아 있으면 그대로 고친다.
- AI 0 · gh-pages 0.
"""
import argparse
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import design_kit as dk  # noqa: E402
import famous_names as FN  # noqa: E402  누구나 아는 인물은 이름 + 짧은 직함
import fact_rule as FR  # noqa: E402  싣는 규칙 = 수집기 eligible(67 · 68절)

KST = datetime.timezone(datetime.timedelta(hours=9))
MIN_SOURCES = FR.MIN_SOURCES   # news_render.FACTS_MIN_SOURCES 와 같은 값 — 화면과 저장 규칙을 하나로(fact_rule)
DIR_KIND = {"up": "positive", "down": "negative", "neutral": "neutral"}
HEADERS = ("/kr/*\n  Access-Control-Allow-Origin: *\n  Cache-Control: public, max-age=600\n")


def _kst(iso):
    t = datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    return (t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)).astimezone(KST)


def _quote(q):
    """확인된 · 이름 있는 발언만 남긴다. 아니면 None — 사실(what)은 그대로."""
    if q and q.get("verified") and not q.get("anonymous") and (q.get("text") or "").strip():
        return {k: q.get(k) or "" for k in ("speaker", "title", "venue", "text")}
    return None


def fact_parts(f):
    """화면 한 줄 = (글, 출처) — 글 = what + 확인된 발언, 출처 = 말한 사람 직함 · 자리 · 출처 기관(정부 발표 · 공시 …).
    출처는 글 끝 괄호로 붙이지 않고 따로 넘겨 화면이 작은 회색 `- 출처` 로 그린다. news_render.fact_parts 와 같은 규칙."""
    line = (f.get("what") or "").strip()
    by = []
    q = f.get("quote")
    if q:
        line += f' "{q["text"]}"'
        who = " ".join(x for x in (q.get("speaker"), q.get("title")) if x)
        if who:
            by.append(who + (f", {q['venue']}" if q.get("venue") else ""))
    src = (f.get("origin") or "").strip()
    if src and src not in line and not any(src in b for b in by):
        by.append(src)
    return FN.plain(line), FN.plain(" · ".join(by))


def _grams(s):
    """글자 묶음 — 한글은 두 글자씩, 영문 · 숫자는 낱말(2자 이상)."""
    out = set()
    for w in re.findall(r"[가-힣A-Za-z0-9]+", s or ""):
        w = w.lower()
        if re.fullmatch(r"[a-z0-9]+", w):
            if len(w) >= 2:
                out.add(w)
        else:
            out.update(w[i:i + 2] for i in range(len(w) - 1))
    return out


def name_matches(e, facts):
    """사건 이름이 사실 줄과 한 글자 묶음이라도 겹치나. 하나도 안 겹치면 수집기가 이름을 다른 기사에서 붙인 것
    (11-27: `국민은행 여자농구 경기 결과` 이름에 태국 해군 입찰 사실 · `금통위 금리 인상` 에 한남3구역 착공).
    11-27 표본 43건 = 겹침 0 이 4건(모두 어긋남) · 그다음이 0.07(같은 브리핑 속 다른 줄)이라 기준은 '0 이면 뺌'."""
    name = _grams(e.get("event"))
    if not name:
        return True
    text = " ".join(f"{f.get('what') or ''} {f.get('line') or ''}" for f in facts) + " " + " ".join(x.get("name") or "" for x in e.get("stocks") or [])
    if not name & _grams(text):
        return False
    return not name_conflict(e.get("event") or "", text)


def _kr_names():
    """한국 종목 이름(853 명단 ref/quick_ref.json 의 ko) — 긴 이름 먼저."""
    try:
        with open(os.path.join(HERE, "..", "ref", "quick_ref.json"), encoding="utf-8") as f:
            kr = json.load(f).get("kr") or {}
    except (OSError, ValueError):
        return []
    return sorted({v["ko"] for v in kr.values() if len(v.get("ko") or "") >= 2}, key=len, reverse=True)


KR_NAMES = _kr_names()
OPPOSITE = [("상향", "하향"), ("인상", "인하"), ("상승", "하락"), ("급등", "급락"), ("증가", "감소"), ("확대", "축소"), ("흑자", "적자")]


def name_conflict(name, text):
    """이름이 사실에 없는 말을 하나 — ① 이름에 든 종목이 사실 · 종목 칸에 없음 ② 이름의 방향 낱말과 반대 낱말만 사실에 있음.
    11-27 `에이피알 목표가 상향 및 알테오젠 저평가`(사실 = 에이피알 실적 · 다른 보도는 목표가 하향, 알테오젠 없음).
    11-24 ~ 27 기록 서로 다른 이름 85개 시험: ① 1건(이 건) · ② 0건, 맞는 이름을 뺀 것 0. `매수 · 매도`는 `공매도` 에 걸려 넣지 않음."""
    hit = [s for s in KR_NAMES if s in name]
    hit = [s for s in hit if not any(s != o and s in o for o in hit)]   # `삼성` 이 `삼성전자` 안에 든 것은 셈 안 함
    if any(s not in text for s in hit):
        return True
    return any(x in name and y in text and x not in text for a, b in OPPOSITE for x, y in ((a, b), (b, a)))


DROPPED = []   # 이번 실행에서 이름 ↔ 사실이 어긋나 뺀 사건 이름 — 로그 한 줄 (원본은 kr_facts_raw 가 그대로 쌓는다)


def clean_event(e, at):
    """공개해도 되는 칸만 · 조건 넘은 사실만. 사실이 하나도 안 남으면 None."""
    facts = []
    for f in e.get("facts") or []:
        if not FR.fact_ok(f) or not (f.get("what") or "").strip():
            continue
        g = {k: f.get(k) for k in ("what", "who", "when", "origin", "sources", "numbers", "stocks", "sector", "cat", "direction", "stage", "eligible", "grade") if k in f or k not in ("eligible", "grade")}
        g["what"], g["who"] = FN.plain(g["what"]), FN.plain(g["who"])   # 누구나 아는 인물은 이름 + 짧은 직함(원본 기록 kr/raw 는 그대로)
        g["quote"] = _quote(f.get("quote"))
        g["line"], g["by"] = fact_parts(g)
        facts.append(g)
    if not FR.event_ok(dict(e, facts=facts)) or not facts:
        return None
    if not name_matches(e, facts):   # 틀린 제목을 사실처럼 싣느니 빼는 쪽(홈 · 리포트 · 종목 페이지 모두 이 파일을 읽는다)
        DROPPED.append(e.get("event") or "")
        return None
    out = {k: e.get(k) for k in ("event", "cat", "direction", "stage", "sourceCount", "outletCount", "stocks", "sector", "numbers",
                                 "scheduled", "surprise", "post", "map_dirs", "thread", "map_line", "map_who")}   # 수집기 19 · 20절 scheduled · surprise(리포트 `예상 밖` 점수) · 28 · 30절 post(그 사건으로 쓴 Newfact 글 slug — 같은 사건 두 줄 합치기), 2026-11-25 — 전엔 버려졌다
    # map_line · map_who = 재료 지도 줄 번호 · 당사자(12-20 — 원본에만 있었음). 후보 map_cand · 모델 map_by 는 원본 kr/raw 에만
    out = {k: v for k, v in out.items() if v is not None or k not in ("map_line", "map_who")}   # 칸 없는 옛 회차는 칸을 만들지 않음
    if isinstance(out.get("map_dirs"), list):   # 근거 사실 번호(f)는 원본 kr/raw 에만 — 홈이 받는 파일 크기
        out["map_dirs"] = [{k: v for k, v in o.items() if k != "f"} for o in out["map_dirs"] if isinstance(o, dict)]
    out.update(tag=dk.ISSUE_KO.get(e.get("cat"), "그 밖"), dir=DIR_KIND.get(e.get("direction"), "neutral"), at=at, facts=facts,
               event=FN.plain(out["event"]))   # 사건 이름도 인물은 이름 + 짧은 직함
    return out


def runs_by_day(fact_docs):
    """facts 문서(part 여럿) → {날짜: [(시각, 실행, 문서들) …] 늦은 순}. ⑤ 가 지난 36시간을 다시 묶으므로 같은 날 실행끼리 합치지 않는다(사건 이름이 실행마다 달라 겹침)."""
    runs = {}
    for d in fact_docs:
        if (d.get("market") or "kr") != "kr":   # 미국 회차 문서(market "us", 59절 R77)는 한국 날짜 파일에 넣지 않는다 — 12-11 파일이 미국 회차 48801380144 로 채워졌던 것(12-13)
            continue
        runs.setdefault(str(d.get("run")), []).append(d)
    days = {}
    for run, ds in runs.items():
        at = max(str(x.get("createdAt") or "") for x in ds)
        days.setdefault(_kst(at).strftime("%Y-%m-%d"), []).append((at, run, sorted(ds, key=lambda x: x.get("part") or 1)))
    return {day: sorted(rs, key=lambda r: r[0], reverse=True) for day, rs in days.items()}


def pick_day(day, rs, head_docs):
    """그날 쓸 실행 = 늦은 실행부터, 싣는 조건을 넘은 사건이 하나라도 있는 첫 실행. 모두 0건이면 가장 늦은 실행(0건 그대로).
    → (날짜 파일, 건너뛴 0건 실행 수)."""
    skipped = 0
    for at, run, docs in rs:
        d = day_file(day, at, run, docs, head_docs)
        if d["count"]:
            return d, skipped
        skipped += 1
    at, run, docs = rs[0]
    return day_file(day, at, run, docs, head_docs), skipped - 1


def day_file(day, at, run, docs, head_docs):
    seen, evs = set(), []
    for d in docs:
        for e in d.get("events") or []:
            if e.get("event") in seen:
                continue
            c = clean_event(e, at)
            if c:
                seen.add(e.get("event"))
                evs.append(c)
    evs.sort(key=lambda e: -(e.get("sourceCount") or 0))   # 많이 보도된 순
    urls, heads = set(), []
    for h in head_docs:
        for it in h.get("items") or []:
            u, t = it.get("url"), it.get("publishedAt") or it.get("foundAt") or ""
            if u and u not in urls and t.startswith(day):
                urls.add(u)
                row = {k: it.get(k) for k in ("event", "title", "outlet", "url", "cat", "stocks", "publishedAt", "foundAt")}
                if it.get("dirs"):   # 대상별 방향 [{who, dir: up · down · mixed}] — 중립은 수집기가 적지 않음(없는 대상 = 중립), 12-05 부터
                    row["dirs"] = it["dirs"]
                heads.append(row)
    heads.sort(key=lambda x: x.get("publishedAt") or x.get("foundAt") or "", reverse=True)
    # facts_section(fact_docs, head_docs, day) 에 그대로 넣을 수 있는 꼴 — facts = 문서 하나, headlines = 문서 하나
    return {"version": 1, "day": day, "run": run, "at": at,
            "generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "count": len(evs), "headlineCount": len(heads),
            "facts": [{"run": run, "createdAt": at, "events": evs}],
            "headlines": [{"createdAt": at, "items": heads}]}


def fact_updates(chain_docs):
    """블로그 chains 문서 → 사실 갱신 줄(of: facts) — 번호는 news_chain_pairs 와 같은 셈(줄 내용의 sha1 앞 12자리)."""
    import hashlib
    out = []
    for d in chain_docs:
        for u in d.get("updates") or []:
            if u.get("of") == "facts" and u.get("code") and isinstance(u.get("set"), dict) and u["set"].get("dir") and u.get("at"):
                uid = hashlib.sha1(json.dumps(u, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]
                out.append({**u, "id": uid})
    return sorted(out, key=lambda u: str(u["at"]))


def _same_event(e, u):
    if u.get("update_of") and e.get("thread") == u["update_of"]:
        return True
    return FN.plain(str(u.get("event") or "")) == e.get("event") or str(u.get("event") or "") == e.get("event")


def apply_fact_updates(fdir, ups):
    """사실 갱신 줄 → 그날 · 그 앞 날짜 파일에서 같은 사건(thread 또는 이름) · 같은 종목의 `유보` 를 새 방향으로.
    → (바꿈, 나중에 밝혀진 것, 이미 적음, 못 찾음). 사건 줄을 찾았는데 그 종목이 유보가 아니면(수집기 사건 줄이 이미 다른 방향) 못 찾음에 셈."""
    files = sorted(n for n in os.listdir(fdir) if len(n) == 15 and n.endswith(".json") and n[:4].isdigit())
    cache, dirty = {}, set()
    done = later = already = miss = 0
    for u in ups:
        day = _kst(str(u["at"])).strftime("%Y-%m-%d")
        hit = None
        for name in reversed([n for n in files if n[:10] <= day]):
            if name not in cache:
                with open(os.path.join(fdir, name), encoding="utf-8") as f:
                    cache[name] = json.load(f)
            for e in (ev for fd in cache[name].get("facts") or [] for ev in fd.get("events") or []):
                if not _same_event(e, u):
                    continue
                if any(h.get("id") == u["id"] for h in e.get("hist") or []) or \
                        any(x.get("id") == u["id"] for o in e.get("map_dirs") or [] for x in o.get("later") or []):
                    hit = "already"
                    break
                o = next((o for o in e.get("map_dirs") or [] if o.get("kind") == "종목" and o.get("code") == u["code"] and o.get("dir") == "유보"), None)
                if o and name[:10] < day:   # 그날 뒤에 일어난 일 — 그날 방향은 바꾸지 않음(헌법 제4조 10항)
                    o.setdefault("later", []).append({"at": str(u["at"])[:10], "dir": u["set"]["dir"], "why": str(u.get("why") or "")[:200], "id": u["id"]})
                    hit, _ = "later", dirty.add(name)
                    break
                if o:
                    o["dir"] = u["set"]["dir"]
                    e.setdefault("hist", []).append({"at": str(u["at"])[:10], "from": {f"map_dirs:{u['code']}:dir": "유보"},
                                                     "why": str(u.get("why") or "")[:200], "by": "기사", "id": u["id"]})
                    hit, _ = "done", dirty.add(name)
                    break
            if hit:
                break
        done, later, already, miss = done + (hit == "done"), later + (hit == "later"), already + (hit == "already"), miss + (hit is None)
    for name in dirty:
        with open(os.path.join(fdir, name), "w", encoding="utf-8") as f:
            json.dump(cache[name], f, ensure_ascii=False)
    return done, later, already, miss


def write_store(out, fact_docs, head_docs, fact_ups=()):
    fdir = os.path.join(out, "kr", "facts")
    os.makedirs(fdir, exist_ok=True)
    days = runs_by_day(fact_docs)
    before = {}
    frozen = (datetime.date.fromisoformat(max(days)) - datetime.timedelta(days=3)).isoformat() if days else ""
    for day, rs in sorted(days.items()):
        d, skipped = pick_day(day, rs, head_docs)
        if skipped:
            print(f"  {day}: 늦은 실행 {skipped}개가 싣는 조건을 넘은 사건 0건 — 그 앞 실행({d['at'][:16]}Z, 사건 {d['count']})으로")
        path = os.path.join(fdir, f"{day}.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                before[day] = f.read()
            # 수집기가 내주는 기간의 끝에 걸린 날은 기사 제목 · 사건이 빠진 채로 온다 — 사흘 넘게 지난 날 파일은 줄어드는 쪽으로 다시 적지 않는다.
            old = json.loads(before[day])
            if day < frozen and (d["headlineCount"] < old.get("headlineCount", 0) or d["count"] < old.get("count", 0)):
                print(f"  {day}: 받은 것이 저장된 것보다 적음(사건 {d['count']} < {old.get('count')} 또는 기사 제목 {d['headlineCount']} < {old.get('headlineCount')}) — 저장된 파일 그대로")
                del before[day]
                continue
        with open(path, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
    if fact_ups:
        n, later, old, miss = apply_fact_updates(fdir, fact_ups)
        print(f"[사실 유보 갱신] 갱신 줄 {len(fact_ups)} → 바꿈(같은 날) {n} · 나중에 밝혀진 것 {later} · 이미 적음 {old} · 못 찾음 {miss}")
    # 지난 날 파일은 만든 시각 말고 달라진 것이 없으면 앞 실행이 적은 그대로 둔다 — 같은 내용을 실행마다 다시 저장하지 않게.
    # 가장 최근 날은 늘 새 시각으로 적는다(운영 현황이 그 시각으로 실행이 돌았는지 봄).
    for day in sorted(before):
        if day == max(days):
            continue
        path = os.path.join(fdir, f"{day}.json")
        with open(path, encoding="utf-8") as f:
            new = json.load(f)
        old = json.loads(before[day])
        if {**new, "generated": None} == {**old, "generated": None}:
            with open(path, "w", encoding="utf-8") as f:
                f.write(before[day])
    index = []
    for name in sorted(os.listdir(fdir)):
        if len(name) == 15 and name.endswith(".json") and name[:4].isdigit():
            with open(os.path.join(fdir, name), encoding="utf-8") as f:
                d = json.load(f)
            index.append({"day": d["day"], "run": d["run"], "at": d["at"], "count": d["count"], "headlineCount": d["headlineCount"]})
    index.sort(key=lambda x: x["day"], reverse=True)
    if index:
        with open(os.path.join(fdir, f'{index[0]["day"]}.json'), encoding="utf-8") as f:
            latest = f.read()
        with open(os.path.join(fdir, "latest.json"), "w", encoding="utf-8") as f:
            f.write(latest)
    with open(os.path.join(fdir, "index.json"), "w", encoding="utf-8") as f:
        json.dump({"days": index}, f, ensure_ascii=False)
    with open(os.path.join(out, "_headers"), "w", encoding="utf-8") as f:
        f.write(HEADERS)
    return days, index


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--gcloud", metavar="ACCOUNT")
    ap.add_argument("--samples", action="store_true", help="samples/facts_blog.json · samples/headlines.json 으로만")
    ap.add_argument("--chains", metavar="FILE", help="시험: 사슬 문서 파일(chains 문서 목록 또는 {rows, updates} 하나)")
    a = ap.parse_args()
    if a.samples:
        sd = os.path.join(HERE, "samples")
        fact_docs = json.load(open(os.path.join(sd, "facts_blog.json"), encoding="utf-8"))
        head_docs = json.load(open(os.path.join(sd, "headlines.json"), encoding="utf-8"))
    else:
        import fetch_samples as F
        c = F.gcloud_token(a.gcloud) if a.gcloud else F.creds()
        fact_docs, head_docs = F.docs(c, "facts"), F.docs(c, "headlines")
    if a.chains:
        cd = json.load(open(a.chains, encoding="utf-8"))
        chain_docs = cd if isinstance(cd, list) else [cd]
    elif a.samples:
        chain_docs = []
    else:
        try:
            chain_docs = F.docs(c, "chains")   # 사실 유보 갱신 줄 — 못 받아도 날짜 파일은 그대로 씀
        except Exception as e:  # noqa: BLE001
            print(f"::warning::chains 문서 못 받음 — 사실 유보 갱신 건너뜀 ({type(e).__name__})")
            chain_docs = []
    days, index = write_store(a.out, fact_docs, head_docs, fact_updates(chain_docs))
    print(f"facts 문서 {len(fact_docs)}개 · headlines 문서 {len(head_docs)}개 → 이번에 쓴 날 {sorted(days)}")
    if DROPPED:
        print(f"이름 ↔ 사실 어긋나 뺀 사건 {len(DROPPED)}개: " + " · ".join(DROPPED[:20]))
    for x in index[:5]:
        print(f'  {x["day"]} 실행 {x["run"]} · 사건 {x["count"]} · 기사 제목 {x["headlineCount"]}')
    if not fact_docs:
        print("::warning::facts 문서 0 — 수집기 정기 실행 확인")


if __name__ == "__main__":
    main()
