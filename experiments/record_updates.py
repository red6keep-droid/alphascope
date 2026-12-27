"""유보 갱신 — 결론이 나면 기록 줄의 값을 바꾸고 앞 값은 같은 줄 `hist` 칸에 남긴다(헌법 제4조 10항 · 가격 원인 판정 기준 0-3 의 16).

기록 브랜치(quick-records)의 월 파일에서 그 줄만 바꿔 쓴다. 바꾼 줄 = `hist: [{at, from: {칸: 앞 값}, why, by}]` 가 늘어남.
통계 · 화면은 바뀐 값을 읽고, 그날 알 수 있던 것으로 다시 잴 때는 `hist` 첫 `from` 을 쓴다. 유보가 아니던 줄 · 뒤에 일어난 일은 바꾸지 않는다.

결론을 내는 길(쉬운 것부터):
  reread   한국 공시 원문 기록(disclosure_docs/kr) 가운데 방향이 빈 유보 줄(`원문:` · `대기:` · `방향 모름:`)을 같은 공시 원문으로
           지금 규칙(material_map.kr_doc_dir)에 다시 읽힘 — 정정 금액 견주기 · 합병 정정 서류 등. 결론이 나면 그 줄과 같은 공시의 사슬 줄(chains/kr)
           방향 칸을 함께 바꾼다. 원문은 그날 나온 서류라 `그날 알 수 있던 것`. 결론이 안 나면 7일 뒤 다시(updates/tried.json).
  reread_us 미국 8-K 원문 기록(disclosure_docs/us)의 유보 항목(`방향 모름:계약 내용` · `원문:배정 방식` · `원문:매각 대가 · 쓰임` ·
           `원문에서 항목을 못 찾음`)을 같은 원문으로 지금 규칙(edgar_docs.read)에 다시 읽힘 — 끌어 쓴 항목 본문 · 공모 · 자사주 · 연금 신탁 · 인수 대가 등.
           결론이 나면 그 항목 칸(items/항목/dir · how · kind · use)을 바꾸고, 1.01 · 2.01 이면 같은 공시 · 같은 항목의 사슬 줄(chains/us)도
           그 줄이 유보 표시였을 때 dir · how 를 바꾼다(사슬 번호는 그대로 — 사슬 기록이 원문 값을 쓰는 항목이 1.01 · 2.01 뿐).
  free     미국 8-K 자유 문장(free_text/us) `pending: 합병 쪽` 유보 줄 — 같은 회사 열린 합병 사슬(K1)에서 그 줄 날까지 나온 공시로 쪽이 밝혀지면(side_book until)
           그 줄의 AI 답(ai_line · ai_dir)과 같은 원문을 같은 검사(check, known_side)에 다시 넣는다 — 첫 회차에 쪽을 알았다면 나왔을 값과 같다.
           결론이 나면 자유 문장 줄(line · dir · verdict · fix · side_from · pending)과 같은 공시의 자유 문장 사슬 줄(dir · lines · how)을 바꾼다.
           그 줄 날 뒤 공시로만 밝혀졌으면 줄은 유보 그대로 두고 `later`(나중에 밝혀진 것)에만 적는다(헌법 제4조 10항).
  checks   점검 고침(상태 저장소 record-checks 브랜치 checks.jsonl — 비공개 ops/audit.py `grade` · ops/reread.py 가 덧붙임).
           한 줄 = {n, kind(disclosure_docs/kr · free_text/us), id, set, chain_set, why, by(점검 · 규칙), fixed}. 그 줄 값을 set 으로 바꾸고
           같은 공시의 사슬 줄(chains/kr 같은 id · chains/us 같은 id 의 자유 문장 줄 · `chain_item` 이 있으면 그 항목 줄)은 chain_set 으로. 같은 id 는 뒤 줄이 이김.
           사람 점검은 정답이라 유보 여부와 상관없이 바꾼다(제4조 2항이 막는 것은 결과를 보고 뒤집기 — 점검은 원문 기준).
  news     기사 사슬 갱신 줄(chains/news_updates/kr, 수집기 82-3) `of: chains` → 원래 기사 사슬 줄(rid)의 칸을 바꿈.
           `of: facts`(기사 사실 방향 유보)는 사실 기록(kr-facts 브랜치)을 쓰는 kr_facts_store.py 가 적용한다 — 여기서는 세기만.

    python experiments/record_updates.py --rec DIR          (quick-data 공시 단계 · 기사 사슬 짝짓기 뒤 · DART_API_KEY)
"""

import argparse
import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
KST = dt.timezone(dt.timedelta(hours=9))
YUBO_HOW = ("원문:", "대기:", "방향 모름:")
KEEP_HOW = ("원문:앞 배당과", "원문:이름")      # 다른 길(배당 견주기 · 이름 규칙)이 맡는 표시 — 다시 읽기로 덮지 않음
RETRY_DAYS = 7
CHAIN_DOC_ITEMS = ("1.01", "2.01")   # chain_records.US_DOC_ITEMS — 3.02 · 5.02 사슬 줄은 원문 값을 안 씀
US_YUBO = ("방향 모름:계약 내용", "원문:배정 방식", "원문:매각 대가", "원문에서 항목을 못 찾음")


def _today():
    return dt.datetime.now(KST).date().isoformat()


def _files(rec, kind):
    return sorted(glob.glob(os.path.join(rec, "records", kind, "*.jsonl")))


def _read(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                try:
                    out.append(json.loads(line))
                except ValueError:
                    out.append({"_raw": line.rstrip("\n")})
    return out


def _get(r, k):
    for part in k.split("/"):
        r = r.get(part) if isinstance(r, dict) else None
    return r


def _put(r, k, v):
    parts = k.split("/")
    for part in parts[:-1]:
        r = r.setdefault(part, {})
    r[parts[-1]] = v


def apply(rec, kind, ups, today=None):
    """ups = {id: {set, why, by[, where]}} → 기록 kind 의 그 줄들을 바꿈. 이미 같은 값이면 건너뜀. 바꾼 줄 수.
    set 의 칸 이름에 `/` 가 있으면 안쪽 칸(items/1.01/dir). where = 줄이 맞아야 하는 칸(같은 공시의 사슬 줄이 항목마다 있을 때 item)."""
    if not ups:
        return 0
    today = today or _today()
    n = 0
    for path in _files(rec, kind):
        rows = _read(path)
        changed = False
        for r in rows:
            u = ups.get(r.get("id"))
            if u and "_by_item" in u:
                u = u["_by_item"].get(r.get("item"))
            if not u or any(not (v(r.get(k)) if callable(v) else r.get(k) == v) for k, v in (u.get("where") or {}).items()):
                continue
            frm = {k: _get(r, k) for k, v in u["set"].items() if _get(r, k) != v}
            if not frm:
                continue
            for k, v in u["set"].items():
                _put(r, k, v)
            r.setdefault("hist", []).append({"at": today, "from": frm, "why": u["why"], "by": u["by"]})
            changed = True
            n += 1
        if changed:
            with open(path, "w", encoding="utf-8") as f:
                for r in rows:
                    f.write((r["_raw"] if "_raw" in r else json.dumps(r, ensure_ascii=False)) + "\n")
    return n


def is_yubo_kr(r):
    how = str(r.get("how") or "")
    return r.get("dir") is None and how.startswith(YUBO_HOW) and not how.startswith(KEEP_HOW) and not r.get("reader")   # AI 읽기 줄은 빼고(ops/reread.py 와 같은 기준)


def reread(rec, key, today=None, limit=40):
    """한국 공시 원문 유보 줄 다시 읽기 → (바꾼 원문 줄, 바꾼 사슬 줄, 다시 읽은 수, 결론 안 남, 실패)."""
    import dart_docs as DD
    import material_map as MM
    today = today or _today()
    tried_p = os.path.join(rec, "records", "updates", "tried.json")
    try:
        with open(tried_p, encoding="utf-8") as f:
            tried = json.load(f)
    except (OSError, ValueError):
        tried = {}
    todo = []
    for p in _files(rec, "disclosure_docs/kr"):
        for r in _read(p):
            last = tried.get(r.get("id"))
            if is_yubo_kr(r) and not (last and (dt.date.fromisoformat(today) - dt.date.fromisoformat(last)).days < RETRY_DAYS):
                todo.append(r)
    todo = todo[:limit]
    ups, chain_ups, still, fail = {}, {}, 0, 0
    for r in todo:
        try:
            d, how, facts = MM.kr_doc_dir(r.get("title"), DD.text_of(key, r["id"].split("/", 1)[1]))
        except Exception:  # noqa: BLE001 — 다음 회차에 다시
            fail += 1
            continue
        tried[r["id"]] = today
        if how.startswith(KEEP_HOW) or (d is None and how.startswith(YUBO_HOW)):
            still += 1                                   # 결론 안 남 — 7일 뒤 다시
            continue
        why = f"원문 다시 읽기({r['id']})"
        ups[r["id"]] = {"set": {"dir": d, "how": how, **{k: v for k, v in facts.items() if v is not None}}, "why": why, "by": "원문"}
        chain_ups[r["id"]] = {"set": {"dir": d, "how": how}, "why": why, "by": "원문"}
    n1 = apply(rec, "disclosure_docs/kr", ups, today)
    n2 = apply(rec, "chains/kr", chain_ups, today)
    os.makedirs(os.path.dirname(tried_p), exist_ok=True)
    with open(tried_p, "w", encoding="utf-8") as f:
        json.dump(tried, f, ensure_ascii=False, indent=0)
    return n1, n2, len(todo), still, fail


def is_yubo_us(it):
    return isinstance(it, dict) and it.get("dir") is None and str(it.get("how") or "").startswith(US_YUBO)


def reread_us(rec, today=None, limit=40):
    """미국 8-K 원문 유보 항목 다시 읽기 → (바꾼 원문 줄, 바꾼 사슬 줄, 다시 읽은 공시 수, 결론 안 남 항목, 실패)."""
    import time
    import edgar_docs as ED
    today = today or _today()
    tried_p = os.path.join(rec, "records", "updates", "tried.json")
    try:
        with open(tried_p, encoding="utf-8") as f:
            tried = json.load(f)
    except (OSError, ValueError):
        tried = {}
    urls = {r.get("id"): r.get("url") for p in _files(rec, "disclosures/us") for r in _read(p)}
    todo = []
    for p in _files(rec, "disclosure_docs/us"):
        for r in _read(p):
            its = [k for k, it in (r.get("items") or {}).items() if is_yubo_us(it)]
            last = tried.get(r.get("id"))
            if its and urls.get(r.get("id")) and not (last and (dt.date.fromisoformat(today) - dt.date.fromisoformat(last)).days < RETRY_DAYS):
                todo.append((r, its))
    todo = todo[:limit]
    ups, chain_ups, still, fail = {}, {}, 0, 0
    for r, its in todo:
        try:
            got = ED.read(urls[r["id"]], its)
        except Exception:  # noqa: BLE001 — 다음 회차에 다시
            fail += 1
            continue
        finally:
            time.sleep(0.15)                              # SEC 요청 사이
        tried[r["id"]] = today
        why = f"원문 다시 읽기({r['id']})"
        st, ct = {}, {}
        for k in its:
            g = got.get(k) or {}
            if is_yubo_us(g) or not g.get("how"):
                still += 1
                continue
            for c in ("dir", "how", "kind", "use", "lines"):
                if c in g:
                    st[f"items/{k}/{c}"] = g[c]
            if k in CHAIN_DOC_ITEMS:   # 사슬 기록이 원문 값을 쓰는 항목만 · 그 사슬 줄도 유보였을 때만
                ct[k] = {"set": {"dir": g.get("dir"), "how": g["how"], **({"kind": g["kind"]} if g.get("kind") else {})}, "why": why, "by": "원문",
                         "where": {"how": lambda v: str(v or "").startswith(US_YUBO)}}
        if st:
            ups[r["id"]] = {"set": st, "why": why, "by": "원문"}
            chain_ups[r["id"]] = {"_by_item": ct}
    n1 = apply(rec, "disclosure_docs/us", ups, today)
    n2 = apply(rec, "chains/us", chain_ups, today)
    os.makedirs(os.path.dirname(tried_p), exist_ok=True)
    with open(tried_p, "w", encoding="utf-8") as f:
        json.dump(tried, f, ensure_ascii=False, indent=0)
    return n1, n2, len(todo), still, fail


def free_pending(rec, today=None):
    """미국 자유 문장 합병 쪽 유보 → (바꾼 자유 문장 줄, 바꾼 사슬 줄, 유보 줄, 쪽 아직 모름, 실패)."""
    import edgar_docs as ED
    import edgar_free_text as FT
    allf = [r for p in _files(rec, "free_text/us") for r in _read(p)]
    todo = [r for r in allf if r.get("pending") == "합병 쪽" and r.get("verdict") == "유보"]
    if not todo:
        return 0, 0, 0, 0, 0
    sides = FT.side_book(rec, allf)               # 지금 아는 쪽 — 그 줄 날 뒤 공시로만 밝혀졌으면 `later`(나중에 밝혀진 것)에만
    urls = {r.get("id"): r.get("url") for p in _files(rec, "disclosures/us") for r in _read(p)}
    ups, chain_ups, wait, fail = {}, {}, 0, 0
    later = {}
    for r in todo:
        side = FT.side_book(rec, allf, until=r["date"]).get(r.get("sym")) if sides.get(r.get("sym")) else None
        if not side and sides.get(r.get("sym")):
            if not any(x.get("side") == sides[r["sym"]] for x in r.get("later") or []):
                later[r["id"]] = {"set": {"later": (r.get("later") or []) + [{"at": today or _today(), "side": sides[r["sym"]],
                                                                              "why": "같은 회사 합병 사슬의 뒤 공시"}]},
                                  "why": "나중에 밝혀진 것(그날 뒤 공시 — 그날 판정은 유보 그대로)", "by": "사슬"}
            wait += 1
            continue
        if not side or not urls.get(r["id"]):
            wait += 1
            continue
        try:
            text = FT.text_for(r.get("items") or [], FT.segments(ED.text_of(urls[r["id"]])))
        except Exception:  # noqa: BLE001
            fail += 1
            continue
        chk = FT.check({"line": r.get("ai_line"), "dir": r.get("ai_dir"), "why": r.get("why")}, text, known_side=side)
        if chk.get("verdict") in ("유보", "버림"):
            wait += 1
            continue
        why = f"합병 쪽 밝혀짐(같은 회사 열린 합병 사슬 → {side})"
        ups[r["id"]] = {"set": {"line": chk.get("line"), "dir": chk.get("dir"), "verdict": chk["verdict"], "fix": chk.get("fix"),
                                "side_from": "열린 사슬" if "열린 사슬" in str(chk.get("fix") or "") else "본문", "pending": None},
                        "why": why, "by": "사슬"}
        chain_ups[r["id"]] = {"set": {"dir": chk.get("dir"), "lines": [chk.get("line")],
                                      "how": f"자유 문장:{r.get('by')}:{chk['verdict']}:{r.get('why') or ''}"[:80]},
                              "why": why, "by": "사슬", "where": {"how": lambda v: str(v or "").startswith("자유 문장:") and ":유보:" in str(v)}}
    apply(rec, "free_text/us", later, today)
    return apply(rec, "free_text/us", ups, today), apply(rec, "chains/us", chain_ups, today), len(todo), wait, fail


def checks(rec, path, today=None):
    """점검 고침 줄 → 기록 줄 · 사슬 줄. (바꾼 기록 줄, 바꾼 사슬 줄, 고침 줄 수)."""
    try:
        rows = _read(path)
    except OSError:
        return 0, 0, 0
    by_kind, chains = {}, {}
    for c in rows:
        kind, i = c.get("kind"), c.get("id")
        if kind not in ("disclosure_docs/kr", "disclosure_docs/us", "free_text/us") or not i or not isinstance(c.get("set"), dict):
            continue
        why = f"{c.get('by', '점검')} {c.get('fixed', '')} #{c.get('n', '')}: {str(c.get('why') or '')[:80]}"
        by_kind.setdefault(kind, {})[i] = {"set": c["set"], "why": why, "by": c.get("by", "점검")}
        if isinstance(c.get("chain_set"), dict):
            ck = "chains/kr" if kind.endswith("/kr") else "chains/us"
            u = {"set": c["chain_set"], "why": why, "by": c.get("by", "점검")}
            if ck == "chains/us":
                u["where"] = {"item": c["chain_item"]} if c.get("chain_item") else {"how": lambda v: str(v or "").startswith("자유 문장:")}
            chains.setdefault(ck, {})[i] = u
    n1 = sum(apply(rec, k, v, today) for k, v in by_kind.items())
    n2 = sum(apply(rec, k, v, today) for k, v in chains.items())
    return n1, n2, len(rows)


def news(rec, today=None):
    """기사 사슬 갱신 줄 → 원래 기사 사슬 줄. (바꾼 줄, 원래 줄 못 찾음, 사실 갱신 줄 수)."""
    ups, facts, miss = {}, 0, 0
    have = {r.get("id") for p in _files(rec, "chains/news/kr") for r in _read(p)}
    for p in _files(rec, "chains/news_updates/kr"):
        for u in _read(p):
            if u.get("of") == "facts":
                facts += 1
                continue
            rid = u.get("update_of")
            if u.get("of") != "chains" or not rid or not isinstance(u.get("set"), dict):
                continue
            if rid not in have:
                miss += 1
                continue
            ups[rid] = {"set": u["set"], "why": f"수집기 갱신 줄 {u.get('id')} — {str(u.get('why') or '')[:80]}", "by": "기사"}
    return apply(rec, "chains/news/kr", ups, today), miss, facts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", required=True)
    ap.add_argument("--checks", help="점검 고침 파일(record-checks 브랜치 checks.jsonl)")
    a = ap.parse_args()
    msg = []
    if a.checks:   # 점검 고침 먼저 — 정답이 들어간 줄은 아래 다시 읽기의 유보 대상에서 빠진다(how 가 `점검:`)
        try:
            n1, n2, n = checks(a.rec, a.checks)
            msg.append(f"점검 고침 {n}줄 → 기록 줄 {n1} · 사슬 줄 {n2} 바꿈")
        except Exception as e:  # noqa: BLE001
            msg.append(f"점검 고침 실패 {type(e).__name__}: {e}")
    key = os.environ.get("DART_API_KEY")
    try:
        if key:
            n1, n2, tried, still, fail = reread(a.rec, key)
            msg.append(f"원문 다시 읽기 {tried}건 → 공시 줄 {n1} · 사슬 줄 {n2} 바꿈 · 결론 안 남 {still} · 실패 {fail}")
        else:
            msg.append("원문 다시 읽기 건너뜀(DART_API_KEY 없음)")
    except Exception as e:  # noqa: BLE001
        msg.append(f"원문 다시 읽기 실패 {type(e).__name__}: {e}")
    try:
        if os.environ.get("EDGAR_USER_AGENT") or os.environ.get("CONTACT_USER_AGENT"):
            n1, n2, tried, still, fail = reread_us(a.rec)
            msg.append(f"미국 원문 다시 읽기 {tried}건 → 공시 줄 {n1} · 사슬 줄 {n2} 바꿈 · 결론 안 난 항목 {still} · 실패 {fail}")
        else:
            msg.append("미국 원문 다시 읽기 건너뜀(EDGAR_USER_AGENT 없음)")
    except Exception as e:  # noqa: BLE001
        msg.append(f"미국 원문 다시 읽기 실패 {type(e).__name__}: {e}")
    try:
        n1, n2, pend, wait, fail = free_pending(a.rec)
        msg.append(f"자유 문장 합병 쪽 유보 {pend} → 자유 문장 줄 {n1} · 사슬 줄 {n2} 바꿈 · 쪽 아직 모름 {wait} · 실패 {fail}")
    except Exception as e:  # noqa: BLE001
        msg.append(f"자유 문장 합병 쪽 실패 {type(e).__name__}: {e}")
    try:
        n, miss, facts = news(a.rec)
        msg.append(f"기사 사슬 갱신 {n}줄 · 원래 줄 못 찾음 {miss} · 사실 갱신 줄 {facts}(사실 저장 회차가 적용)")
    except Exception as e:  # noqa: BLE001
        msg.append(f"기사 사슬 갱신 실패 {type(e).__name__}: {e}")
    print("[유보 갱신] " + " / ".join(msg))


if __name__ == "__main__":
    main()
