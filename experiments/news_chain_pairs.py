"""기사 사슬 받기 · 기사 사슬 ↔ 공시 사슬 짝짓기 (수집기 문서 75 · 76절 — 짝짓기는 블로그가 맡음). 새 AI 0 · 가격 없음.

받기(fetch) — 수집기가 블로그 Firestore(news-text-blog)에 쓰는 `chains/{실행 번호}-n`(그 회차 사슬 줄 `rows` · 갱신 줄 `updates`)을
  상태 저장소 quick-records 에 덧붙여 쌓는다(적은 줄은 고치지 않음 — 수집기는 30일 뒤 지운다).
    records/chains/news/kr/{연}-{월}.jsonl          기사 사슬 줄(id = rid)
    records/chains/news_updates/kr/{연}-{월}.jsonl  갱신 줄(82-3: of · update_of · set · why · at)
짝짓기(pair) — 76-3: 같은 종목 · 같은 사슬 번호에서 열쇠(상대 이름) → 날짜 순서로 공시 사슬 줄(records/chains/kr)과 맞댄다.
  · 기사 `추진` = 공시 `시작`의 앞 단계 — 같은 기사 사슬이 끝나기 전에 온 그 뒤 공시 `시작`을 찾는다(기한 없음).
  · 그 밖 단계 = 공시와 평일 ±1일. 단계가 다르면 `단계 다름`(사슬의 단계는 공시를 따름 — 76절 Q65).
  · 후보가 둘 이상이고 열쇠로 못 가르면 `못 짝지음`(억지로 잇지 않음).
    records/chain_pairs/kr/{연}-{월}.jsonl   짝 줄(기사가 먼저 · 공시를 옮김 · 못 짝지음) — 덧붙이기만, 기사 줄마다 한 번
    records/chain_pairs/kr_open.json         아직 짝이 없는 줄(기사만 · 공시만) — 회차마다 다시 셈(사슬 줄에서 다시 만들 수 있는 값)
  뉴스 전용 사슬(M1 · M2 · M3)은 공시에 없어 짝짓지 않는다. 종목 코드가 없는 기사 줄도 짝짓지 않는다(`종목 없음`으로 셈).

    python experiments/news_chain_pairs.py --rec DIR                    운영(FIREBASE_SERVICE_ACCOUNT — 블로그 서비스 계정, 읽기만)
    python experiments/news_chain_pairs.py --rec DIR --file chains.json 시험(수집기 시험 결과 파일 {rows, updates})
"""

import argparse
import collections
import datetime as dt
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "news-posts"))
import day_records as DR  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
NEWS_ONLY = {"M1", "M2", "M3"}
NAME_KEYS = ("상대:", "처분:", "공개매수:", "보고:")   # 공시 사슬 열쇠 가운데 이름인 것(K4 계약 상대는 앞말 없이 이름)
NOT_NAME = re.compile(r"^(회차|요구|보도|기간|결의|발행|공시|요청):")


def _jsonl(rec, *kind):
    import glob
    out = []
    for p in sorted(glob.glob(os.path.join(rec, "records", *kind, "*.jsonl"))):
        with open(p, encoding="utf-8") as f:
            for x in f:
                try:
                    out.append(json.loads(x))
                except ValueError:
                    pass
    return out


# ---------------------------------------------------------------- 받기
def fetch(rec, docs):
    rows, ups = [], []
    for d in docs:
        run = str(d.get("run") or d.get("id", "").split("-")[0])
        for r in d.get("rows") or []:
            if r.get("rid") and r.get("date"):
                rows.append({**r, "id": r["rid"], "source": "news", "run": r.get("run") or run})
        for u in d.get("updates") or []:
            at = str(u.get("at") or "")
            uid = hashlib.sha1(json.dumps(u, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]
            if at:
                ups.append({**u, "id": uid, "date": at[:10], "source": "news", "run": run})
    n1 = DR.append_new(rec, "chains/news/kr", rows)
    n2 = DR.append_new(rec, "chains/news_updates/kr", ups)
    return len(rows), n1, len(ups), n2


def firestore_docs():
    import fetch_samples as F
    return F.docs(F.creds(), "chains")


# ---------------------------------------------------------------- 짝짓기
def _norm(s):
    return re.sub(r"\(주\)|㈜|주식회사|\s|[.,·]", "", str(s or "")).lower()


def disc_name(key, chain=""):
    k = str(key or "")
    if k.startswith("발행:") and "K16" in _chains(chain):   # 타법인 주식 취득의 `발행` = 주식을 낸 회사 = 인수 대상
        return _norm(k[3:])
    if not k or NOT_NAME.match(k):
        return ""
    for p in NAME_KEYS:
        if k.startswith(p):
            return _norm(k[len(p):])
    return "" if ":" in k else _norm(k)


def news_names(r):
    names = [str(x) for x in (r.get("object") or []) if x]
    k = str(r.get("key") or "")
    if ":" in k:
        names.append(k.split(":", 1)[1])
    return {_norm(x) for x in names if len(_norm(x)) >= 2}


def name_hit(dn, nn):
    return bool(dn) and any(dn in x or x in dn for x in nn)


def bdays(a, b):
    """a → b 평일 차(부호 있음)."""
    d0, d1 = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    s = 1 if d1 >= d0 else -1
    n, d = 0, d0
    while d != d1:
        d += dt.timedelta(days=s)
        n += s * (d.weekday() < 5)
    return n


def _chains(c):
    return set(str(c or "").split("|"))


def _clock(r):
    """날 · 시각 → 견줄 수 있는 글자(시각을 모르면 그날 끝)."""
    t = str(r.get("time") or "")
    m = re.search(r"(\d\d):(\d\d)", t)
    if m and t.endswith("Z"):   # 미국 8-K = UTC — 여기서는 한국만
        return r["date"] + " 99:99"
    return r["date"] + " " + (f"{m.group(1)}:{m.group(2)}" if m else "99:99")


def pair(rec, today=None):
    today = today or dt.datetime.now(KST).date().isoformat()
    news = [r for r in _jsonl(rec, "chains", "news", "kr")]
    disc = [r for r in _jsonl(rec, "chains", "kr") if not r.get("fix")]
    done = {r["news"] for r in _jsonl(rec, "chain_pairs", "kr")}
    closed = {}   # 기사 사슬 → 끝 · 끊김 날
    for r in news:
        if r.get("stage") in ("끝", "끊김"):
            closed[r["cid"]] = min(closed.get(r["cid"], "9999"), r["date"])
    by_code = collections.defaultdict(list)
    for d in disc:
        by_code[d.get("code")].append(d)
    out, c = [], collections.Counter()
    pending_news = []
    first_push = {}   # 기사 사슬 → 첫 `추진` 줄(88절 Q74: 세부 단계 phase 마다 `추진` 줄이 더 나와도 공시 `시작`과는 첫 줄만 짝)
    for r in sorted(news, key=lambda x: (x["date"], x["id"])):
        if r.get("stage") == "추진" and r.get("cid"):
            first_push.setdefault(r["cid"], r["id"])
    for r in sorted(news, key=lambda x: (x["date"], x["id"])):
        if r["id"] in done:
            continue
        if r.get("stage") == "추진" and r.get("cid") and first_push.get(r["cid"]) != r["id"]:
            c["같은 사슬 뒤 추진"] += 1
            continue
        cs = _chains(r.get("chain"))
        if cs <= NEWS_ONLY:
            c["뉴스 전용"] += 1
            continue
        if not r.get("code"):
            c["종목 없음"] += 1
            continue
        nn = news_names(r)
        cands = []
        for d in by_code.get(r["code"], []):
            if not (cs & _chains(d.get("chain"))):
                continue
            if r.get("stage") == "추진":
                if d.get("stage") != "시작" or d["date"] < r["date"] or d["date"] > closed.get(r.get("cid"), "9999"):
                    continue
            elif abs(bdays(r["date"], d["date"])) > 1:
                continue
            dn = disc_name(d.get("key"), d.get("chain"))
            if dn and nn and not name_hit(dn, nn):
                continue                                   # 열쇠가 다른 공시 = 다른 일
            cands.append(d)
        also = []
        if len(cands) > 1:
            named = [d for d in cands if name_hit(disc_name(d.get("key"), d.get("chain")), nn)]
            names = {disc_name(d.get("key"), d.get("chain")) for d in cands}
            same_day = [d for d in cands if bdays(r["date"], d["date"]) == 0]
            if len(named) == 1:
                cands = named
            elif len(names) == 1 and "" not in names:      # 모두 같은 이름 = 같은 일을 여러 공시로(본 공시 · 종속회사 공시) → 가장 이른 것, 나머지는 also
                cands = sorted(cands, key=_clock)
                also = [d["id"] for d in cands[1:]]
                cands = cands[:1]
            elif len({d.get("cid") for d in cands}) == 1:   # 같은 공시 사슬의 여러 줄 = 날이 가장 가까운 줄
                cands = sorted(cands, key=lambda d: abs(bdays(r["date"], d["date"])))[:1]
            elif len(same_day) == 1 and r.get("stage") != "추진":   # 같은 날 공시가 하나뿐 = 그 공시(한화오션 12-10 수주)
                cands = same_day
        base = {"date": r["date"], "id": r["id"], "news": r["id"], "news_cid": r.get("cid"), "code": r["code"],
                "chain": r.get("chain"), "news_stage": r.get("stage"), "event": r.get("event"), "source": "pair"}
        if not cands:
            pending_news.append(r)
            continue
        if len(cands) > 1:
            out.append({**base, "kind": "못 짝지음", "cands": [d["id"] for d in cands]})
            c["못 짝지음"] += 1
            continue
        d = cands[0]
        early = r.get("stage") == "추진" or _clock(r) < _clock(d)
        kind = "기사가 먼저" if early else "공시를 옮김"
        row = {**base, "kind": kind, "disc": d["id"], "disc_cid": d.get("cid"), "disc_chain": d.get("chain"),
               "disc_stage": d.get("stage"), "disc_date": d["date"], "bgap": bdays(r["date"], d["date"]),
               "by": "열쇠" if name_hit(disc_name(d.get("key"), d.get("chain")), nn) else "날짜"}
        if also:
            row["also"] = also
        if r.get("stage") != d.get("stage") and not (r.get("stage") == "추진" and d.get("stage") == "시작"):
            row["stage_diff"] = True
        out.append(row)
        c[kind] += 1
        c["단계 다름"] += bool(row.get("stage_diff"))
    n = DR.append_new(rec, "chain_pairs/kr", out)
    # 아직 짝이 없는 줄 — 기사만(기다리는 중 포함) · 공시만(기사 사슬이 덮는 날 · 사슬 번호 안)
    paired_disc = {r.get("disc") for r in _jsonl(rec, "chain_pairs", "kr")}
    news_chains = set().union(*[_chains(r.get("chain")) for r in news]) - NEWS_ONLY if news else set()
    lo = min((r["date"] for r in news), default=today)
    only_disc = [d for d in disc if d["date"] >= lo and d["id"] not in paired_disc and _chains(d.get("chain")) & news_chains]
    view = {"today": today, "news_only": [{k: r.get(k) for k in ("id", "date", "code", "chain", "stage", "event", "cid")} for r in pending_news],
            "disc_only": [{k: d.get(k) for k in ("id", "date", "code", "chain", "stage", "title", "cid")} for d in only_disc]}
    os.makedirs(os.path.join(rec, "records", "chain_pairs"), exist_ok=True)
    with open(os.path.join(rec, "records", "chain_pairs", "kr_open.json"), "w", encoding="utf-8") as f:
        json.dump(view, f, ensure_ascii=False, indent=0)
    print(f"[기사 ↔ 공시 사슬] 기사가 먼저 {c['기사가 먼저']} · 공시를 옮김 {c['공시를 옮김']} · 못 짝지음 {c['못 짝지음']} · 단계 다름 {c['단계 다름']}"
          f" · 기사만 {len(pending_news)} · 공시만 {len(only_disc)} (뉴스 전용 {c['뉴스 전용']} · 종목 없음 {c['종목 없음']} · 같은 사슬 뒤 추진 {c['같은 사슬 뒤 추진']}) · 새로 적음 {n}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", required=True)
    ap.add_argument("--file", help="시험 — 수집기 사슬 결과 파일({rows, updates})")
    a = ap.parse_args()
    try:
        if a.file:
            with open(a.file, encoding="utf-8") as f:
                docs = [json.load(f)]
        elif os.environ.get("FIREBASE_SERVICE_ACCOUNT"):
            docs = firestore_docs()
        else:
            print("::warning::[기사 사슬] FIREBASE_SERVICE_ACCOUNT 없음 — 받기 건너뜀(짝짓기는 쌓인 줄로)")
            docs = []
        got, n1, gu, n2 = fetch(a.rec, docs)
        print(f"[기사 사슬] 받은 문서 {len(docs)} · 사슬 줄 {got}(새로 {n1}) · 갱신 줄 {gu}(새로 {n2})")
    except (Exception, SystemExit) as e:  # noqa: BLE001 — 받기가 실패해도 짝짓기는 쌓인 줄로
        print(f"::warning::기사 사슬 받기 실패 — {type(e).__name__}: {e}")
    try:
        pair(a.rec)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::기사 ↔ 공시 사슬 짝짓기 실패 — {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
