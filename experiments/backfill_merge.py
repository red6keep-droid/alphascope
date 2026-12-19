"""지난 공시 채우기 합치기 — 로컬에서 한 번 받은 지난 줄(상태 저장소 backfill-records 브랜치)을 기록에 덧붙이고
사슬을 처음부터 다시 만든다(공시 줄이 새로 들어간 시장만). quick-data `Disclosure records` 단계가 사슬 기록 앞에서 부른다(받을 줄이 없으면 할 일 없음).

    python experiments/backfill_merge.py --rec /tmp/qrec --src /tmp/backfill

src = backfill-records 브랜치를 받은 폴더(records/{kind}/YYYY-MM.jsonl — 지난 줄만). 같은 (date, id) 가 이미 있으면 건너뜀(DR.append_new).
공시 줄이 새로 들어간 회차에만 그 시장 사슬을 다시 만든다 — 앞 단계가 `기록 밖`이던 줄이 지난 줄과 이어지게.
  있던 사슬 줄은 값이 바뀌면 바뀐 칸의 앞 값을 hist 에(헌법 제4조 10항, by `채움`) · seen · 앞 hist 는 그대로.
  지난 날 사슬 줄은 새로 덧붙임. open.json 의 그 시장 몫은 다시 만든 것으로. 다른 시장은 다시 만들 때 손대지 않게 잠시 빼 둔다.
AI 0 · 새 수집 0.
"""
import argparse
import datetime as dt
import glob
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chain_records as CR  # noqa: E402
import day_records as DR  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
WHY = {m: f"지난 공시 채우기({d})로 사슬을 처음부터 다시 만듦 — 앞 단계 이음 + 그 뒤 더한 칸 · 고친 규칙(접수 번호 · 열쇠 등)도 같이 들어감"
       for m, d in (("kr", "06-07 ~ 12-06"), ("us", "04-19 ~ 10-18"))}   # 지금 기록만 다시 만들어도 바뀌는 줄(12-20 셈: 한국 190 · 미국 6)이 있어 까닭을 나눠 적지 못함
SKIP = {"seen", "hist"}


def _read(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def merge(rec, src):
    """지난 줄 덧붙이기. {kind: 새로 적은 줄 수}."""
    out = {}
    for p in sorted(glob.glob(os.path.join(src, "records", "**", "*.jsonl"), recursive=True)):
        kind = os.path.relpath(os.path.dirname(p), os.path.join(src, "records"))
        if kind.startswith("chains"):
            continue   # 사슬은 여기서 다시 만든다
        rows = _read(p)
        seen = {r.get("seen") for r in rows}
        n = DR.append_new(rec, kind, rows, seen=next(iter(seen)) if len(seen) == 1 else None)
        if n:
            out[kind] = out.get(kind, 0) + n
    return out


def _key(r):
    return (r["id"], r.get("item"), r.get("how") if str(r.get("how") or "").startswith("자유 문장:") else None)   # 미국 = 한 8-K 에 항목마다 한 줄 · 자유 문장 줄 따로


def rebuild(rec, today, markets):
    """markets 의 사슬을 한 번의 사슬 기록 실행으로 처음부터 다시 만들고 있던 줄과 맞춘다. {시장: 셈}."""
    base = os.path.join(rec, "records", "chains")
    old, keep = {}, {}
    for m in markets:
        old[m] = {}
        for p in glob.glob(os.path.join(base, m, "*.jsonl")):
            for r in _read(p):
                old[m].setdefault(_key(r)[:2], []).append(r)
        keep[m] = os.path.join(base, m + ".before-backfill")
        if os.path.isdir(os.path.join(base, m)):
            shutil.move(os.path.join(base, m), keep[m])
    sp = os.path.join(base, "open.json")
    try:
        state = json.load(open(sp, encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    for m in markets:
        state.pop(m, None)
    json.dump(state, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    try:
        CR.run(rec, today)   # 다시 만들지 않는 시장은 평소처럼 새 공시만 덧붙임
    except Exception:
        for m in markets:
            shutil.rmtree(os.path.join(base, m), ignore_errors=True)
            if os.path.isdir(keep[m]):
                shutil.move(keep[m], os.path.join(base, m))
        raise
    out = {}
    for m in markets:
        n = {"같음": 0, "바뀜": 0, "새 줄": 0, "사라짐": 0}
        new_ids = set()
        for p in sorted(glob.glob(os.path.join(base, m, "*.jsonl"))):
            rows = _read(p)
            for r in rows:
                k = _key(r)[:2]
                new_ids.add(k)
                cand = old[m].get(k) or []
                o = next((x for x in cand if _key(x) == _key(r)), None) or (cand[0] if len(cand) == 1 and not _key(r)[2] and not _key(cand[0])[2] else None)
                if o is None:
                    n["새 줄"] += 1
                    continue
                frm = {f: o.get(f) for f in set(o) | set(r) if f not in SKIP and o.get(f) != r.get(f)}
                r["seen"] = o.get("seen", r.get("seen"))
                if o.get("hist"):
                    r["hist"] = list(o["hist"])
                if frm:
                    r.setdefault("hist", []).append({"at": today, "from": frm, "why": WHY[m], "by": "채움"})
                    n["바뀜"] += 1
                else:
                    n["같음"] += 1
            with open(p, "w", encoding="utf-8") as f:
                for r in rows:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
        gone = [o for k, xs in old[m].items() for o in xs if k not in new_ids]   # 다시 만든 사슬에 없는 줄 — 지우지 않고 사슬 번호만 뺌(앞 값 hist)
        for o in gone:
            o.setdefault("hist", []).append({"at": today, "from": {"cid": o.get("cid"), "link": o.get("link")},
                                             "why": WHY[m] + " — 다시 만든 사슬에 이 줄 없음(회차 순서로 붙었던 줄)", "by": "채움"})
            o["cid"], o["link"] = None, "다시 만든 사슬에 없음"
            with open(os.path.join(base, m, f"{o['date'][:7]}.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps(o, ensure_ascii=False) + "\n")
        n["사라짐"] = len(gone)
        shutil.rmtree(keep[m], ignore_errors=True)
        out[m] = n
    out["짝 번호"] = fix_pairs(rec, today)
    return out


def fix_pairs(rec, today):
    """기사 ↔ 공시 짝(records/chain_pairs)의 공시 사슬 번호를 다시 만든 사슬 번호로 — 바뀐 줄만, 앞 값은 hist."""
    cid = {}
    for p in glob.glob(os.path.join(rec, "records", "chains", "kr", "*.jsonl")):
        for r in _read(p):
            cid.setdefault(r["id"], r.get("cid"))
    n = 0
    for p in glob.glob(os.path.join(rec, "records", "chain_pairs", "**", "*.jsonl"), recursive=True):
        rows, hit = _read(p), False
        for r in rows:
            new = cid.get(r.get("disc"))
            if r.get("disc") and new and r.get("disc_cid") and new != r["disc_cid"]:
                r.setdefault("hist", []).append({"at": today, "from": {"disc_cid": r["disc_cid"]}, "why": "공시 사슬을 다시 만들어 번호가 바뀜", "by": "채움"})
                r["disc_cid"], hit, n = new, True, n + 1
        if hit:
            with open(p, "w", encoding="utf-8") as f:
                for r in rows:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return n


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", required=True)
    ap.add_argument("--src", required=True)
    ap.add_argument("--today")
    a = ap.parse_args()
    if not os.path.isdir(os.path.join(a.src, "records")):
        print("[지난 공시 채우기] 받을 줄 없음")
        return
    today = a.today or dt.datetime.now(KST).date().isoformat()
    got = merge(a.rec, a.src)
    msg = " · ".join(f"{k} {v}" for k, v in sorted(got.items())) or "새 줄 0(이미 합침)"
    ms = [m for m in ("kr", "us") if got.get(f"disclosures/{m}")]
    if ms:
        res = rebuild(a.rec, today, ms)
        pairs = res.pop("짝 번호")
        for m, n in res.items():
            msg += f" · {'한국' if m == 'kr' else '미국'} 사슬 다시 만듦(있던 줄 같음 {n['같음']} · 바뀜 {n['바뀜']} · 다시 만든 데 없음 {n['사라짐']}(번호 뺌) · 새 줄 {n['새 줄']})"
        msg += f" · 기사 짝 공시 사슬 번호 고침 {pairs}"
    print(f"[지난 공시 채우기] {msg}")


if __name__ == "__main__":
    main()
