"""가격 원인 판정 기록부 — 날마다 실행. 기록부(상태 저장소 cause-records 브랜치)를 읽고 빠진 날을 판정해 덧붙인다.

    python experiments/cause-records/cause_daily.py --store /tmp/cause-store [--news-ref state/news-records] [--dry] [--redo 2026-12-22]

하는 일(AI 0 · 웹 검색 0):
 1 판정할 날 = 기록부의 마지막 자동 판정 날 다음 ~ 끝난 미국 정규장 마지막 날. 빠진 날이 여럿이면 전부(상한 없음).
   판정 줄이 0 인 날도 `day` 줄을 남겨 그날 돌았음을 적는다.
 2 뒤 값 = 판정 줄(자동 · 시범)마다 1 · 5 · 10거래일 after 줄이 없으면 센다. 판정 줄은 고치지 않는다(제4조).
   셀 수 없는 대상은 pp 빈칸 + 까닭으로 닫아 다시 세지 않는다.
 3 판정한 날의 1시간 시세 = records/cause/us/hourly/{날}.json.gz
   그날 봉이 빠진 종목이 많은 날(cause_day THIN)은 판정하지 않고 그 뒤 날도 미룬다 — 다음 실행이 이어서.
 4 --redo 날[,날] = 이미 판정한 날을 다시 걸러 기록부에 없는 대상의 줄만 덧붙인다(있는 줄은 그대로 · 새 줄에 `late` 칸 · `day` 줄 `redo`).
쓰는 곳 = records/cause/us/{연}-{월}.jsonl (덧붙이기만).
"""
import argparse
import datetime as dt
import glob
import json
import os
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

import pandas as pd
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
ET = ZoneInfo("America/New_York")


def load(store):
    rows = []
    for p in sorted(glob.glob(os.path.join(store, "records", "cause", "us", "*.jsonl"))):
        rows += [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]
    return rows


def sessions(since):
    """끝난 미국 정규장 날들(^GSPC 일봉) — 동부 16:30 전이면 오늘은 뺀다."""
    px = yf.download("^GSPC", start=(since - pd.Timedelta(days=5)).strftime("%Y-%m-%d"),
                     end=(pd.Timestamp.now() + pd.Timedelta(days=2)).strftime("%Y-%m-%d"), interval="1d", progress=False)
    days = [pd.Timestamp(d).tz_localize(None).normalize() for d in px.dropna(how="all").index]
    now = dt.datetime.now(ET)
    today = pd.Timestamp(now.date())
    if now.hour * 60 + now.minute < 16 * 60 + 30:
        days = [d for d in days if d < today]
    return [d for d in days if d > since]


def append(store, rows):
    by = {}
    for r in rows:
        by.setdefault(r["day"][:7], []).append(r)
    base = os.path.join(store, "records", "cause", "us")
    os.makedirs(base, exist_ok=True)
    for m, rs in sorted(by.items()):
        with open(os.path.join(base, m + ".jsonl"), "a", encoding="utf-8") as f:
            for r in rs:
                f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
        print(f"덧붙임 {m}.jsonl {len(rs)}줄")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--news-ref", default="state/news-records")
    ap.add_argument("--rule", default="v3")
    ap.add_argument("--dry", action="store_true", help="기록부에 쓰지 않고 할 일만 보여 줌")
    ap.add_argument("--redo", default="", help="다시 거를 지난 날(쉼표) — 기록부에 없는 대상의 줄만 덧붙임")
    ap.add_argument("--redo-why", default="일봉이 빠진 채 판정한 날")
    a = ap.parse_args()

    rec = load(a.store)
    auto_days = {r["day"] for r in rec if r.get("src") == "자동" and r["type"] in ("verdict", "day")}
    last = pd.Timestamp(max(auto_days))
    new = sessions(last)
    new_s = [d.strftime("%Y-%m-%d") for d in new]
    redo = sorted({d.strip() for d in a.redo.split(",") if d.strip()} & auto_days)
    had = {(r["day"], r["sym"]) for r in rec if r["type"] == "verdict"}

    have = {(r["day"], r["sym"], r["n"]) for r in rec if r["type"] == "after"}
    want = {}
    for r in rec:
        if r["type"] != "verdict" or not r.get("dir"):
            continue
        need = [k for k in (1, 5, 10) if (r["day"], r["sym"], k) not in have]
        if need:
            q = want.setdefault((r["day"], r["sym"]), {"day": r["day"], "sym": r["sym"], "dir": r["dir"], "need": need})
            q["need"] = sorted(set(q["need"]) | set(need))
    print("마지막 자동 판정", last.date(), "· 판정할 날", new_s or "없음", "· 다시 거를 날", redo or "없음", "· 뒤 값 셀 줄", len(want))
    if a.dry or (not new and not want and not redo):
        return

    d0 = min([pd.Timestamp(q["day"]) for q in want.values()] + new + [pd.Timestamp(d) for d in redo])
    d1 = max(new + [last])
    prev = [r for r in rec if r["type"] == "verdict" and r.get("src") == "자동" and pd.Timestamp(r["day"]) >= d1 - pd.Timedelta(days=14)]
    with tempfile.TemporaryDirectory() as tmp:
        pp, qp, op = (os.path.join(tmp, n) for n in ("prev.jsonl", "after_for.json", "out.jsonl"))
        with open(pp, "w", encoding="utf-8") as f:
            for r in prev:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        json.dump(list(want.values()), open(qp, "w", encoding="utf-8"), ensure_ascii=False)
        cmd = [sys.executable, os.path.join(HERE, "cause_day.py"), d0.strftime("%Y-%m-%d"), d1.strftime("%Y-%m-%d"),
               "--days", ",".join(redo + new_s) or "-", "--out", op, "--news-ref", a.news_ref, "--prev", pp, "--rule", a.rule,
               "--after-for", qp, "--hourly-out", os.path.join(a.store, "records", "cause", "us", "hourly")]
        subprocess.run(cmd, check=True)
        out = [json.loads(x) for x in open(op, encoding="utf-8") if x.strip()]

    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    add = []
    thin = min([r["day"] for r in out if r["type"] == "thin"], default=None)
    if thin:
        print(f"일봉이 빠져 미룬 날 {thin} ~")
        new_s = [d for d in new_s if d < thin]
        redo = [d for d in redo if d < thin]
    for d in redo:
        vs = [r for r in out if r["type"] == "verdict" and r["day"] == d and (d, r["sym"]) not in had]
        add.append({"type": "day", "src": "자동", "day": d, "market": "us", "rule": a.rule, "n": len(vs), "run": stamp, "redo": a.redo_why})
        add += [{"type": "verdict", "src": "자동", **{k: v for k, v in r.items() if k != "type"}, "late": {"at": stamp, "why": a.redo_why}} for r in vs]
        print(f"다시 거름 {d} · 덧붙일 줄 {len(vs)}")
    for d in new_s:
        vs = [r for r in out if r["type"] == "verdict" and r["day"] == d]
        add.append({"type": "day", "src": "자동", "day": d, "market": "us", "rule": a.rule, "n": len(vs), "run": stamp})
        add += [{"type": "verdict", "src": "자동", **{k: v for k, v in r.items() if k != "type"}} for r in vs]
    seen = set()
    for r in out:
        if r["type"] != "after":
            continue
        key = (r["day"], r["sym"], r["n"])
        if key in have or key in seen:
            continue
        seen.add(key)
        add.append({"type": "after", "src": "자동", **{k: v for k, v in r.items() if k != "type"}})
    append(a.store, add)


if __name__ == "__main__":
    main()
