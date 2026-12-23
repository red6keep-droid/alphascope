"""리포트 칼럼 재료 넓히기 — 리포트 묶음(column_material.py 결과)에 같은 기간의 뉴스 사실 · 방송 사실 · 방송 의견 · 목표가를 붙인다.

    python experiments/broker-reports/column_context.py --material material.json --out material2.json \
        [--kr-facts DIR] [--us-news DIR] [--broker-tg broker_tg.json] [--us-broker F1.jsonl …] [--media] [--media-json feed.json]

- 비공개 기획: alphascope-docs doc/기획/시장-전망-리포트-기획.md 16절. 1단계 = 리포트 묶음에 붙이기만(뉴스 · 방송만으로 후보를 만들지 않음).
- 싣는 규칙(헌법 제13조):
  · 한국 기사 사실 = 수집기 `eligible`(1급 한 곳 · 그 밖 두 곳 이상, news-posts/fact_rule.py) 을 넘은 사실 문장만. 문장 안에 그 사실을 낸 곳(기관 · 회사)이 있다.
  · 미국 기사 = 보도 매체 · 1차 자료(`opinion` 아님)만, 출처(매체 이름)를 붙인다.
  · 방송 = 수집기가 줄마다 적은 사실 · 의견(line_kinds). 한국 채널(묶음 kr)은 채널 이름을 쓰지 않고, 숫자가 든 사실 줄은 낸 곳을 모르므로 싣지 않는다.
    의견은 누구의 말인지 밝힐 수 있을 때만(한국 = 회사 · 기관 이름이 있는 줄, 외국 = 말한 사람 또는 채널 이름).
  · 목표가 = 한국 증권사 공식 리서치 채널(kr-state broker_tg.json) · 미국 증권사별 변경(nvda-state radar/records/broker).
- 문장에 끼우는 바깥 글은 쓰지 않는 말 · 오르다 내리다 · 권하는 말 · 따옴표가 있으면 본문에 쓰지 않는다(접기 표에는 그대로 둔다 — 버리지 않음).
- 점수 = 뉴스가 다뤘으면 +1, 방송이 다뤘으면 +1 (정의 변경 = doc/검증/정의-변경-이력.md).
- 로그에는 개수만(공개 Actions 로그).
AI 0.
"""
import argparse
import collections
import datetime as dt
import glob
import gzip
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.join(HERE, "..")
sys.path.insert(0, EXP)
sys.path.insert(0, os.path.join(EXP, "kr-stocks"))
sys.path.insert(0, os.path.join(EXP, "news-posts"))
import universe_kr as U  # noqa: E402
import fact_rule as FR  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
FIX = json.load(open(os.path.join(EXP, "ref", "kr_industry_fix.json"), encoding="utf-8"))
CARD = {c: v["group"] for c, v in FIX.get("card", {}).items()}
SPEAKER = re.compile(r"^\s*([^:：]{0,40}?)\s*(진행자 발언|기자 보도|발언|진행자|앵커|보도|발표)\s*[:：]\s*(.+)$")
GENERIC = {"", "진행자", "앵커", "방송", "패널", "출연자", "기자"}
ORG = re.compile(r"(증권|투자|자산운용|운용|은행|연구원|연구소|리서치|캐피탈|그룹|정부|부|청|위원회|공사|협회|거래소|대통령|총리|장관|총재|위원장|회장|의장|원장)")


def kst_day(utc):
    try:
        return dt.datetime.fromisoformat(str(utc)[:19].replace("Z", "")).replace(tzinfo=dt.timezone.utc).astimezone(KST).strftime("%Y-%m-%d")
    except ValueError:
        return str(utc)[:10]


# ── 읽기 ─────────────────────────────────────────────────

def kr_events(folder, since, until):
    """kr-facts 날짜 파일(kr/facts/{날짜}.json) → 사건 목록. 날마다 가장 늦은 실행 문서만(news_render.fact_events 와 같은 규칙)."""
    out = []
    for p in sorted(glob.glob(os.path.join(folder, "*.json"))):
        day = os.path.basename(p)[:10]
        if not since <= day <= until:
            continue
        try:
            d = json.load(open(p, encoding="utf-8"))
        except ValueError:
            continue
        docs = d.get("facts") or []
        if not docs:
            continue
        last = max((str(x.get("run")) for x in docs), key=lambda r: max(str(x.get("createdAt") or "") for x in docs if str(x.get("run")) == r))
        seen = set()
        for doc in [x for x in docs if str(x.get("run")) == last]:
            for e in doc.get("events") or []:
                if e.get("event") in seen or not FR.event_ok(e):
                    continue
                facts = [f for f in e.get("facts") or [] if FR.fact_ok(f) and (f.get("what") or "").strip()]
                if not facts:
                    continue
                seen.add(e.get("event"))
                for st in e.get("stocks") or []:
                    if isinstance(st, dict) and st.get("code") and st.get("name"):
                        NAMES.setdefault(str(st["code"])[:6], st["name"])
                out.append({"day": day, "event": e.get("event"), "cat": e.get("cat"), "dir": e.get("direction"), "stage": e.get("stage"),
                            "sources": e.get("sourceCount") or 0, "sector": e.get("sector") or "",
                            "stocks": [{"name": s.get("name"), "code": str(s.get("code") or "")} for s in e.get("stocks") or [] if isinstance(s, dict)],
                            "targets": [m.get("target") for m in e.get("map_dirs") or [] if isinstance(m, dict) and m.get("target")],
                            "facts": [{"what": f["what"].strip(), "by": (f.get("origin") or f.get("by") or "").strip(), "sources": f.get("sources") or 1,
                                       "grade": f.get("grade") or ""} for f in facts]})
    # 같은 사건이 여러 날 파일에 다시 나온다(수집기가 지난 36시간을 다시 묶음) — 사건 이름마다 처음 나온 날 · 가장 많은 보도 수 · 사실 합침
    by = {}
    for e in out:
        k = e["event"]
        if k not in by:
            by[k] = e
            continue
        b = by[k]
        b["sources"] = max(b["sources"], e["sources"])
        have = {f["what"] for f in b["facts"]}
        b["facts"] += [f for f in e["facts"] if f["what"] not in have]
        b["last_day"] = e["day"]
    return list(by.values())


def us_news(folder, since, until):
    """news-records quick(records/quick/{연}/{월-일}.jsonl.gz, 여기서는 {날짜}.jsonl.gz 로 받은 것) → 종목별 기사 사실. 의견 · 분석 매체(opinion)는 뺀다."""
    out, seen = [], set()
    lo = (dt.date.fromisoformat(since) - dt.timedelta(days=1)).isoformat()   # 파일 날 = 미국 날짜라 하루 앞부터
    for p in sorted(glob.glob(os.path.join(folder, "**", "*.jsonl.gz"), recursive=True)):
        name = os.path.basename(p)[:-9]   # records/quick/{연}/{월-일} 또는 {날짜}
        yr = os.path.basename(os.path.dirname(p))
        full = f"{yr}-{name}" if len(name) == 5 and yr.isdigit() else name
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", full) and not lo <= full <= until:   # 기간 밖 날짜 파일은 열지 않음
            continue
        try:
            rows = [json.loads(x) for x in gzip.open(p, "rt", encoding="utf-8") if x.strip()]
        except (OSError, ValueError):
            continue
        for r in rows:
            day = kst_day(r.get("published_at"))
            if not since <= day <= until or r.get("opinion") or not r.get("fact"):
                continue
            k = (r.get("fact"), r.get("source"))
            if k in seen:
                continue
            seen.add(k)
            tick = [s.get("ticker") for s in r.get("scores") or [] if isinstance(s, dict) and s.get("ticker") and (s.get("relevance") or 0) >= 1]
            if not tick:
                continue
            out.append({"day": day, "fact": r["fact"].strip(), "source": r.get("source") or "", "tickers": tick, "stage": r.get("stage") or "",
                        "dir": {s.get("ticker"): s.get("direction") for s in r.get("scores") or [] if isinstance(s, dict)}, "url": r.get("url")})
    return out


def media_rows(until, days, media_json=None):
    """방송(수집기 요약) → media_feed.rows. 못 읽으면 빈 목록."""
    if media_json:
        os.environ["MEDIA_FEED_JSON"] = media_json
    try:
        import media_feed as mf
        return mf, mf.rows(mf.load(until, days=days))
    except Exception as e:  # noqa: BLE001
        print(f"[context] 방송 읽기 실패 — 방송 없이: {type(e).__name__}")
        return None, []


def broadcast(mf, rows, since, until):
    """방송 줄 → [{day, topic, korea, kr_channel, channel, codes, tickers, facts, opinions}]."""
    out = []
    for r in rows:
        day = kst_day(r.get("published_at"))
        if not since <= day <= until or r.get("category") == "OTHER":
            continue
        kr_ch = r.get("group") == "kr"
        facts, ops = [], []
        for line, kind in zip(r.get("lines") or [], (r.get("line_kinds") or []) + [""] * 9):
            m = SPEAKER.match(line)
            who, text = (m.group(1).strip(), m.group(3).strip()) if m else ("", line.strip())
            if m and m.group(2) == "기자 보도":
                who = ""
            if kind == "opinion" or (m and who not in GENERIC and m.group(2) in ("발언", "진행자 발언")):
                if who in GENERIC or re.fullmatch(r"(출연자|진행자|패널)", who.split()[-1] if who else ""):
                    who = r.get("channel") or ""   # 말한 사람을 모르면 채널 이름 — 사이트의 방송 의견 줄과 같은 규칙(media_feed.kr_line_no_name)
                if kr_ch and not ORG.search(who) and re.search(r"\d", text):   # 한국 방송 숫자 = 낸 곳(회사 · 기관)이 밝혀진 의견만(제13조 3항)
                    continue
                if who:
                    ops.append({"who": who, "text": text, "org": bool(ORG.search(who))})
            elif kind in ("fact", ""):
                if kr_ch and re.search(r"\d", text):   # 한국 방송 숫자 = 낸 곳을 모름(제13조 3항)
                    continue
                facts.append(text)
        if not facts and not ops:
            continue
        codes = sorted(mf.kr_stocks_for(r)) if mf and hasattr(mf, "kr_stocks_for") else []
        out.append({"day": day, "topic": r.get("topic"), "korea": bool(mf and mf.is_korea(r)), "kr_channel": kr_ch,
                    "channel": "" if kr_ch else r.get("channel") or "", "codes": codes, "tickers": r.get("tickers") or [],
                    "scope": r.get("scope"), "facts": facts, "opinions": ops, "url": None if kr_ch else r.get("url"),
                    "_channel_name": r.get("channel") or ""})
    return out


def kr_targets(path, since, until):
    try:
        rows = json.load(open(path, encoding="utf-8")).get("rows") or []
    except (OSError, ValueError):
        return []
    out = []
    for r in rows:
        day = kst_day(r.get("at"))
        if since <= day <= until and r.get("pt"):
            out.append({"day": day, "firm": r.get("firm"), "code": str(r.get("code") or ""), "pt": r.get("pt"), "pt_prior": r.get("pt_prior"),
                        "rating": r.get("to"), "url": r.get("url")})
    return out


def us_targets(paths, since, until):
    out = []
    for p in paths or []:
        try:
            rows = [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]
        except (OSError, ValueError):
            continue
        for r in rows:
            day = kst_day(r.get("at")) if r.get("at") else str(r.get("date") or "")
            if since <= day <= until and r.get("pt") and r.get("sym"):
                out.append({"day": day, "firm": r.get("firm"), "code": r["sym"], "pt": r.get("pt"), "pt_prior": r.get("pt_prior"), "rating": r.get("to")})
    return out


# ── 묶음에 붙이기 ──────────────────────────────────────────

def change(pt, prior):
    if not pt or not prior:
        return None
    return "상향" if pt > prior else "하향" if pt < prior else "유지"


def group_names(g):
    """묶음이 다루는 회사 이름 → 코드(리포트에 나온 회사 + 사업 묶음 · 업종 카드 구성 회사)."""
    out = {}
    for r in g.get("reports") or []:
        c = str(r.get("stock_code") or "")
        if r.get("stock_name") and c:
            out[r["stock_name"]] = c[:6] if c[:6].isdigit() else c
    return out


QREF = json.load(open(os.path.join(EXP, "ref", "quick_ref.json"), encoding="utf-8")).get("kr", {})
NAMES = {}   # kr-facts 사건의 종목 이름(읽을 때 채움) — 우리 종목표에 없는 회사


def kr_name(code):
    for suf in (".KS", ".KQ"):
        v = U.BY_SYM.get(code + suf)
        if v:
            return v[1]
        q = QREF.get(code + suf)
        if q and q.get("ko"):
            return q["ko"]
    return NAMES.get(code, code)


def kr_codes(g):
    name = g["group"]
    codes = {c for c in group_names(g).values() if c.isdigit()}
    codes |= {c for c, x in U.BIZ_OF.items() if x == name} | {c for c, x in CARD.items() if x == name}
    return codes


def word_hit(name, text, others):
    """묶음 이름이 글에 따로 떨어진 낱말로 있나(`방산 협력` O · `이동통신사` X) — 더 긴 다른 묶음 이름(전력 ↔ 전력기기)에 든 것이면 아님."""
    if len(name) < 2 or not re.search(rf"(?:^|[\s·,(/]){re.escape(name)}(?=$|[\s·,)/]|업|주|기업|산업|부품|수출|협력|기업들)", text):
        return False
    return not any(o != name and name in o and o in text for o in others)


def attach(mat, ctx):
    """mat 의 업종 · 종목 묶음마다 news · broadcast · targets_more 를 붙이고 점수에 더한다. 주제 묶음은 업종 묶음 값을 모은다."""
    names_all = [g["group"] for g in mat["groups"] if not g["group"].startswith(("주제:", "us:"))]
    for g in mat["groups"]:
        if g["group"].startswith("주제:"):
            continue
        names = group_names(g)
        news, bc, tg = [], [], []
        if g["market"] == "kr":
            codes = kr_codes(g)
            for e in ctx.get("kr_events", []):
                text = (e["event"] or "") + " " + " ".join(f["what"] for f in e["facts"])
                # 사건에 딸려 붙은 종목(코스피 급락 사건의 셀트리온)은 빼고, 사건 이름이나 사실 문장에 이름이 나온 회사만
                hit = [s["name"] for s in e["stocks"] if s["code"][:6] in codes and s.get("name") and s["name"] in text]
                if hit:
                    fs = [f for f in e["facts"] if any(h in f["what"] for h in hit)]
                    news.append(dict(e, about=hit, facts=fs or e["facts"]))
                elif e["sector"] == g["group"] or g["group"] in e["targets"] or word_hit(g["group"], e["event"] or "", names_all):
                    news.append(dict(e, about=[]))
            co = {kr_name(c) for c in codes} | set(names)   # 이 업종 회사 이름
            mine = lambda t: g["group"] in t or any(n and n in t for n in co)   # noqa: E731
            for b in ctx.get("broadcast", []):
                hit = sorted(set(b["codes"]) & codes)
                if hit and any(kr_name(c) in (b["topic"] or "") for c in hit):   # 주제가 이 업종 회사 이야기
                    bc.append(dict(b, about=[n for n, c in names.items() if c in hit]))
                elif hit or (b["korea"] and word_hit(g["group"], b["topic"] or "", names_all)):
                    # 종목 칸에만 걸렸거나(조선 주제에 방산으로 묶인 HD현대중공업) 업종 낱말로만 맞은 주제 = 이 업종 이름이나 이 업종 회사 이름이 든 줄만
                    fs, ops = [t for t in b["facts"] if mine(t)], [o for o in b["opinions"] if mine(o["text"])]
                    if fs or ops:
                        bc.append(dict(b, facts=fs, opinions=ops, about=[n for n in names if any(n in t for t in fs + [o["text"] for o in ops])]))
            have = {(r.get("broker"), str(r.get("stock_code") or "")[:6], r.get("date")) for r in g.get("reports") or []}
            name_of = {c: n for n, c in names.items()}
            for t in ctx.get("kr_targets", []):
                if t["code"] in codes and (t["firm"], t["code"], t["day"]) not in have:
                    tg.append(dict(t, name=name_of.get(t["code"]) or kr_name(t["code"]), change=change(t["pt"], t["pt_prior"])))
        else:
            syms = {c for c in names.values()}
            for n in ctx.get("us_news", []):
                # 회사 이름(첫 낱말, `팔란티어 테크` → 팔란티어)이 사실 문장에 있는 기사만 — 같은 업종 다른 회사 기사(스타벅스 ↔ 웬디스)가 붙지 않게
                about = [k for k, c in names.items() if c in n["tickers"] and k.split()[0] in n["fact"]]
                if about:
                    news.append(dict(n, about=about))
            for b in ctx.get("broadcast", []):
                if b["scope"] == "stock" and syms & set(b["tickers"][:2]):
                    bc.append(dict(b, about=[k for k, c in names.items() if c in b["tickers"]]))
            for t in ctx.get("us_targets", []):
                if t["code"] in syms:
                    tg.append(dict(t, name=next((k for k, c in names.items() if c == t["code"]), t["code"]), change=change(t["pt"], t["pt_prior"])))
        news.sort(key=lambda x: (-(x.get("sources") or 0), x["day"]), reverse=False)
        bc.sort(key=lambda x: x["day"], reverse=True)
        tg.sort(key=lambda x: x["day"], reverse=True)
        g["news"], g["broadcast"], g["targets_more"] = news, bc, tg
        bonus = (1 if news else 0) + (1 if bc else 0)
        g["context_bonus"] = bonus
        if g.get("candidate"):
            g["score"] = round(g["score"] + bonus, 1)
    by = {g["group"]: g for g in mat["groups"]}
    for g in mat["groups"]:
        if g["group"].startswith("주제:"):
            bonus = max((by[s].get("context_bonus", 0) for s in g.get("sectors", []) if s in by), default=0)
            g["context_bonus"] = bonus
            if g.get("candidate"):
                g["score"] = round(g["score"] + bonus, 1)
    mat["groups"].sort(key=lambda x: -x["score"])
    mat["context"] = {"kr_events": len(ctx.get("kr_events", [])), "us_news": len(ctx.get("us_news", [])), "broadcast": len(ctx.get("broadcast", [])),
                      "kr_targets": len(ctx.get("kr_targets", [])), "us_targets": len(ctx.get("us_targets", [])),
                      "kr_channels": sorted({b["_channel_name"] for b in ctx.get("broadcast", []) if b["kr_channel"] and b["_channel_name"]})}
    for b in ctx.get("broadcast", []):
        b.pop("_channel_name", None)
    return mat


def build_ctx(since, until, kr_facts=None, us_news_dir=None, broker_tg=None, us_broker=None, media=False, media_json=None):
    ctx = {}
    if kr_facts:
        ctx["kr_events"] = kr_events(kr_facts, since, until)
    if us_news_dir:
        ctx["us_news"] = us_news(us_news_dir, since, until)
    if broker_tg:
        ctx["kr_targets"] = kr_targets(broker_tg, since, until)
    if us_broker:
        ctx["us_targets"] = us_targets(us_broker, since, until)
    if media or media_json:
        days = (dt.date.fromisoformat(until) - dt.date.fromisoformat(since)).days + 1
        mf, rows = media_rows(until, days, media_json)
        ctx["broadcast"] = broadcast(mf, rows, since, until)
    return ctx


def log_line(mat):
    c = mat.get("context") or {}
    hit = collections.Counter()
    for g in mat["groups"]:
        for k in ("news", "broadcast", "targets_more"):
            if g.get(k):
                hit[k] += 1
    return (f"[context] 한국 사건 {c.get('kr_events', 0)} · 미국 기사 {c.get('us_news', 0)} · 방송 {c.get('broadcast', 0)} · 목표가 한국 {c.get('kr_targets', 0)} · 미국 {c.get('us_targets', 0)}"
            f" → 붙은 묶음 뉴스 {hit['news']} · 방송 {hit['broadcast']} · 목표가 {hit['targets_more']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--material", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--kr-facts")
    ap.add_argument("--us-news")
    ap.add_argument("--broker-tg")
    ap.add_argument("--us-broker", nargs="*")
    ap.add_argument("--media", action="store_true")
    ap.add_argument("--media-json")
    a = ap.parse_args()
    mat = json.load(open(a.material, encoding="utf-8"))
    ctx = build_ctx(mat["since"], mat["until"], a.kr_facts, a.us_news, a.broker_tg, a.us_broker, a.media, a.media_json)
    attach(mat, ctx)
    json.dump(mat, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(log_line(mat))


if __name__ == "__main__":
    main()
