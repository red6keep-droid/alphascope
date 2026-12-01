"""간단 종목 판정 기록 — 화면을 만든 판정(정식과 같은 verdict_items)을 '바뀐 날만' 덧붙인다.

정식 종목(stock_records)은 매일 전부 한 줄씩. 간단 종목은 수가 많아(한국 약 316 · 미국 약 442) 직전 판정과 같으면 적지 않는다.
읽는 쪽 = 종목 · 카드(id)별 마지막 줄이 지금 판정. 그날 줄이 없으면 '직전과 같음'.

    records/verdicts/YYYY-MM.jsonl   stock_records.verdict_rows 와 같은 칸 · source = quick-kr · quick-us (월별 — 지난달 파일은 더 바뀌지 않는다)
    quick_last.json                  지금 판정 v {id: {sig, card, label, sym, name, source}} · 방송 의견 id picks {id: 날짜} · day {source: 마지막 실행 날짜}
                                     — 매번 기록 전체를 읽지 않게. 읽는 쪽도 '지금 판정' 은 이 파일 하나로(my-forecast/build_materials.py)

카드가 사라진 날(이번 실행에서 화면을 만든 종목인데 그 카드 판정이 없음) = state · direction 이 null 인 줄 하나(gone: true).
화면을 못 만든 종목(전날 조각 그대로)은 아무것도 적지 않는다 — 사라짐으로 읽히지 않게.
저장 위치 = 비공개 alphascope-state 의 quick-records 브랜치(덮어쓰지 않음). quick-state 는 다시 모을 수 있는 캐시라 덮어쓰므로 거기 두지 않는다.
실패해도 화면 · 게시는 계속(record_store.append 가 삼킨다).
"""

import datetime
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import record_store  # noqa: E402
import stock_records  # noqa: E402

LAST = "quick_last.json"
PICK_KEEP_DAYS = 30   # 방송 의견 id 를 기억하는 날 — 의견은 최근 5거래일만 다시 보인다


def today():
    return datetime.datetime.now(stock_records.KST).strftime("%Y-%m-%d")


def rows(market, s, items, picks=()):
    """한 종목의 판정 줄 — 정식과 같은 helper, source 만 quick-kr · quick-us."""
    return stock_records.verdict_rows(today(), f"quick-{market}", s, items, picks)


def new_bag():
    """build 가 채우는 주머니 — rows = 판정 줄, done = 판정을 다 만든 종목(사라진 카드를 가릴 때만 쓴다)."""
    return {"rows": [], "done": set()}


def collect(bag, market, s, items_fn, picks=(), more=None):
    """화면을 만든 종목 하나의 판정 줄을 주머니에. 실패하면 그 종목은 done 에 넣지 않는다(카드가 사라진 것으로 읽히지 않게).
    more = {카드 키: 덧붙일 칸} — 화면에 없는 기준을 줄에 같이 적을 때(한국 최근 1년 순위의 비교 묶음)."""
    if bag is None:
        return
    try:
        got = rows(market, s, items_fn(s), picks)
        for r in got:
            r.update((more or {}).get(r["id"].split("/", 1)[1]) or {})
        bag["rows"] += got
        bag["done"].add(s["sym"])
    except Exception as e:  # noqa: BLE001
        print(f"::warning::[quick-records] {s.get('sym')} 판정 줄 실패: {e!r}")


MOM_GROUP_KR = "코스피 200 · 코스닥 150"


def mom_ranks(bars_all, syms, momentum):
    """한국 최근 1년 순위(12-1 모멘텀) — 정식 화면은 `우리 35종목 안` 이지만 간단 기록은 명단 전체(정식 포함) 안에서 매긴다.
    화면에는 싣지 않는다(정식 화면 문구와 갈리지 않게) — 기록 줄에 rank · rank_group 으로 비교 묶음을 같이 적는다. {sym: (순위, 전체)}"""
    m = {s: momentum(bars_all.get(s) or []) for s in syms}
    ranked = sorted((s for s, v in m.items() if v is not None), key=lambda s: -m[s])
    return {s: (i, len(ranked)) for i, s in enumerate(ranked, 1)}


def _sig(r):
    if r["id"].endswith("/analysts"):
        return json.dumps(r.get("value"), ensure_ascii=False, sort_keys=True, default=str)
    return [r.get("state"), r.get("direction")]


def load_last(rec_dir):
    try:
        with open(os.path.join(rec_dir, LAST), encoding="utf-8") as f:
            v = json.load(f)
        return {"v": v.get("v") or {}, "picks": v.get("picks") or {}, "day": v.get("day") or {}}
    except (OSError, ValueError):
        return {"v": {}, "picks": {}, "day": {}}


def keep_changed(all_rows, last, done, date=None):
    """오늘 줄 중 직전과 다른 것 + 사라진 카드 줄. done = 이번 실행에서 화면을 만든 종목 sym. last 를 고쳐 둔다(저장은 save)."""
    date = date or today()
    v, pk = last["v"], last["picks"]
    out, seen = [], set()
    for r in all_rows:
        if "/pick/" in r["id"]:
            if r["id"] not in pk:
                out.append(r)
                pk[r["id"]] = r["date"]
            continue
        seen.add(r["id"])
        sig = _sig(r)
        if (v.get(r["id"]) or {}).get("sig") != sig:
            out.append(r)
        v[r["id"]] = {"sig": sig, "card": r.get("card"), "label": r.get("label"), "sym": r["sym"], "name": r.get("name"), "source": r["source"]}
    for k in [k for k, x in v.items() if x.get("sym") in done and k not in seen]:
        x = v.pop(k)
        out.append({"date": date, "source": x.get("source"), "target": x["sym"], "sym": x["sym"], "name": x.get("name"), "id": k,
                    "card": x.get("card"), "label": x.get("label"), "state": None, "direction": None, "gone": True})
    for src in {r["source"] for r in all_rows}:   # 지금 판정이 어느 날 실행 기준인지 — 읽는 쪽(전망 시나리오 재료)이 날짜로 쓴다
        last["day"][src] = date
    cut = (datetime.date.fromisoformat(date) - datetime.timedelta(days=PICK_KEEP_DAYS)).isoformat()
    for k in [k for k, d in pk.items() if str(d) < cut]:
        pk.pop(k)
    return out


def save(rec_dir, all_rows, done):
    """바뀐 줄만 기록에 덧붙이고 지금 판정 파일을 고친다. 기록 쓰기가 실패하면 지금 판정도 그대로(다음 실행이 다시 적게)."""
    try:
        last = load_last(rec_dir)
        new = keep_changed(all_rows, last, done)
        n = record_store.append(rec_dir, "verdicts", new, monthly=True) if new else 0
        if new and n != len(new):
            print(f"::warning::[quick-records] 기록 {n}/{len(new)}줄만 — 지금 판정 파일은 그대로")
            return 0
        with open(os.path.join(rec_dir, LAST), "w", encoding="utf-8") as f:
            json.dump(last, f, ensure_ascii=False, separators=(",", ":"))
        by = {}
        for r in new:
            by[r["source"]] = by.get(r["source"], 0) + 1
        print(f"[quick-records] 판정 {len(all_rows)}줄 · 종목 {len(done)} → 바뀐 것 {len(new)}줄 {by} (사라진 카드 {sum(1 for r in new if r.get('gone'))})")
        return len(new)
    except Exception as e:  # noqa: BLE001 — 기록은 게시를 막지 않는다
        print(f"::warning::[quick-records] 저장 실패 (게시는 계속): {e!r}")
        return 0
