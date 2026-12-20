"""그날 받은 값 기록 — 덮어쓰는 작업 파일 · 며칠 창에만 있던 값을 그날 그대로 덧붙인다.

다시 받을 수 있는 자료(일봉 · 공시 목록 · FRED · CFTC · 재무)도 그날 값을 남긴다 — 나중 값은 그날 알 수 있던 값과
다를 수 있고(수정 · 소급 · 지움), 재료끼리의 역학을 그날 통계로 내려면 같은 기준으로 날마다 쌓여 있어야 한다.

    {base}/records/{kind}/YYYY-MM.jsonl   줄 = {date, source, id, seen, ...}
같은 (date, id) 가 이미 있으면 건너뛴다 — 처음 적은 값(그날 값)을 고쳐 쓰지 않는다. seen = 우리가 처음 적은 날(한국 시간).
실패해도 부른 쪽은 계속(append_new 는 예외를 삼키고 0).
"""

import datetime
import json
import os

KST = datetime.timezone(datetime.timedelta(hours=9))


def today():
    """오늘 한국 날짜(KST)를 `YYYY-MM-DD` 문자열로 돌려준다."""
    return datetime.datetime.now(KST).strftime("%Y-%m-%d")


def append_new(base, kind, rows, seen=None):
    """rows 가운데 (date, id) 가 처음인 줄만 월별 파일에 덧붙인다. 쓴 줄 수."""
    if not base or not rows:
        return 0
    try:
        seen = seen or today()
        by_month = {}
        for r in rows:
            if r.get("date") and r.get("id") and r.get("source"):
                by_month.setdefault(str(r["date"])[:7], []).append(r)
        n = 0
        for month, new in sorted(by_month.items()):
            path = os.path.join(base, "records", kind, f"{month}.jsonl")
            have = set()
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    for line in f:
                        try:
                            d = json.loads(line)
                        except ValueError:
                            continue
                        have.add((d.get("date"), d.get("id")))
            add = []
            for r in sorted(new, key=lambda x: (str(x["date"]), str(x["id"]))):
                k = (r["date"], r["id"])
                if k in have:
                    continue
                have.add(k)
                add.append({**r, "seen": r.get("seen") or seen})
            if add:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "a", encoding="utf-8") as f:
                    for r in add:
                        f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
                n += len(add)
        return n
    except Exception as e:  # noqa: BLE001 — 기록은 다른 일을 막지 않는다
        print(f"::warning::[그날 기록] {kind} 실패: {e!r}")
        return 0


SETTLE_MIN = 20   # 마감 뒤 종가가 자리 잡을 여유 — check_session_closed.py 와 같은 값


def open_days(now=None):
    """{시장: 아직 안 끝난 장의 날짜}. 그 날짜 봉은 장중 값이다 — 처음 본 값만 적는 기록에 넣으면 종가로 바뀌지 않는다."""
    out = {}
    try:
        import market_calendar as mc
        now = now or datetime.datetime.now(datetime.timezone.utc)
        for m in ("us", "kr"):
            d = now.astimezone(mc.TZ[m]).date()
            s = mc.session(m, d)
            if s and now < s.close + datetime.timedelta(minutes=SETTLE_MIN):
                out[m] = d.isoformat()
    except Exception:  # noqa: BLE001 — 달력을 못 읽으면 예전처럼 전부 적는다
        pass
    return out


def _market(sym):
    return "kr" if str(sym).endswith((".KS", ".KQ")) or str(sym).startswith(("^KS", "^KQ")) else "us"


def bar_rows(bars, source, last=5, now=None):
    """{sym: [{day, open, high, low, close, adj, volume}]} → 최근 last 봉 줄. 빠진 날이 있어도 다음 실행이 메운다.
    아직 안 끝난 장의 봉(장중 · 마감 직후)은 뺀다 — 마감 뒤 실행이 적는다."""
    out = []
    live = open_days(now)
    for sym, bs in (bars or {}).items():
        skip_day = live.get(_market(sym))
        for b in (bs or [])[-last:]:
            if not b.get("day") or b.get("close") is None or str(b["day"])[:10] == skip_day:
                continue
            out.append({"date": b["day"], "source": source, "id": sym,
                        **{k: round(float(b[k]), 4) for k in ("open", "high", "low", "close", "adj", "volume") if b.get(k) is not None}})
    return out


# ---------------------------------------------------------------- 작업 파일 값 — 바뀐 날만
# 덮어쓰는 작업 파일(상세 값 캐시 · 재무 · FRED · 공시 숫자 …)을 날마다 통째로 복사하면 1년에 수백 MB 가 된다.
# 항목(id)마다 직전에 적은 값과 다르면 그날 한 줄 — 같으면 적지 않는다(읽는 쪽 = id 의 마지막 줄이 그날 값).
#     {base}/records/{kind}/YYYY-MM.jsonl   줄 = {date(우리가 본 날), source, id, v(그 항목 값 전체)}
#     {base}/records/{kind}/_last.json      {id: 값 지문} — 매번 기록 전체를 읽지 않게

def _sig(v):
    import hashlib
    return hashlib.sha1(json.dumps(v, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:16]


def append_changed(base, kind, items, source, date=None):
    """items = {id: 값}. 직전 값과 다른 id 만 덧붙인다. 쓴 줄 수."""
    if not base or not items:
        return 0
    try:
        date = date or today()
        d = os.path.join(base, "records", kind)
        lp = os.path.join(d, "_last.json")
        last = {}
        if os.path.exists(lp):
            with open(lp, encoding="utf-8") as f:
                last = json.load(f)
        rows = []
        for k in sorted(items):
            s = _sig(items[k])
            if last.get(k) != s:
                rows.append({"date": date, "source": source, "id": k, "v": items[k]})
                last[k] = s
        if rows:
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, f"{date[:7]}.jsonl"), "a", encoding="utf-8") as f:
                for r in rows:
                    f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
            with open(lp, "w", encoding="utf-8") as f:
                json.dump(last, f, ensure_ascii=False, separators=(",", ":"))
        return len(rows)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::[그날 기록] {kind} 실패: {e!r}")
        return 0


def file_items(path, name, depth=1, sub=None, skip=()):
    """json 작업 파일 → {id: 값}. depth 1 = 맨 위 열쇠마다, 2 = 그 아래 열쇠마다. sub = 먼저 들어갈 칸(예: stocks).
    id = name/열쇠(/아래 열쇠). 파일이 없으면 {}."""
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return {}
    if sub:
        d = (d or {}).get(sub) or {}
    out = {}
    if not isinstance(d, dict):
        return {name: d}
    for k, v in d.items():
        if k in skip:
            continue
        if depth >= 2 and isinstance(v, dict):
            for k2, v2 in v.items():
                out[f"{name}/{k}/{k2}"] = v2
        else:
            out[f"{name}/{k}"] = v
    return out


def record_files(base, kind, source, specs):
    """specs = [(경로, 이름, depth, sub, skip)] → 바뀐 값만 한 번에. 로그 한 줄."""
    items = {}
    for spec in specs:
        path, name, depth, sub, skip = list(spec) + [None, None, 1, None, ()][len(spec):]
        items.update(file_items(path, name, depth, sub, skip))
    n = append_changed(base, kind, items, source)
    print(f"[그날 기록] {kind} 항목 {len(items)} · 바뀐 것 {n}줄")
    return n


# ---------------------------------------------------------------- 실행별 묶음 — 워크플로가 부른다
#   python experiments/day_records.py radar --data experiments/stock-radar/data --out "$STATE_DIR/radar"
#   python experiments/day_records.py kr    --data experiments/kr-stocks/data   --out experiments/kr-stocks/data
# 이미 날짜별로 쌓이는 파일(est_history · iv_history · records/)과 받은 값에서 계산만 한 파일(history · rets · mclose)은 뺀다.
PRESETS = {
    "radar": {
        "bars": [("snapshot.json", "bars", "yahoo")],
        "values": [
            ("snapshot.json", "caps", 1, "caps"),
            ("snapshot.json", "earnings", 1, "earnings"),
            ("detail_cache.json", "detail", 2, "stocks"),
            ("detail_cache.json", "blob", 1, "blobs"),
            ("extra.json", "extra", 2, None, ("day", "capex", "stocks", "edgar")),
            ("extra.json", "extra_stock", 2, "stocks"),
            ("extra.json", "edgar", 1, "edgar"),
            ("capex.json", "capex", 1, "series"),
            ("court.json", "court", 1),
            ("etf_flows.json", "etf_flows", 1, "funds"),
            ("etf_fund.json", "etf_fund", 1),
            ("fred_us.json", "fred_us", 1, None, ("fetched",)),
            ("fred_industry.json", "fred_industry", 1, None, ("fetched",)),
            ("fred_bigtech.json", "fred_bigtech", 1, None, ("fetched",)),
            ("peer_fin.json", "peer_px", 1, "px"),
            ("peer_fin.json", "peer_info", 1, "info"),
            ("peer_fin.json", "peer_rows", 1, "rows"),
            ("peer_fin.json", "peer_shares", 1, "shares"),
            ("peer_fin.json", "peer_earn", 1, "earn"),
            ("peer_fin.json", "peer_groups", 1, "groups"),   # 같은 업종 비교 묶음 = 경쟁사 목록(재료 지도 B5-1)
            ("rank_state.json", "rank", 1, None, ("history",)),
        ],
    },
    "kr": {
        "bars": [("snapshot.json", "bars", "yahoo"), ("snapshot.json", "us_bars", "yahoo")],
        "values": [
            ("snapshot.json", "caps", 1, "caps"),
            ("detail_cache.json", "detail", 2, "stocks"),
            ("detail_cache.json", "blob", 1, "blobs"),
            ("extra.json", "extra", 2, None, ("day", "stocks")),
            ("extra.json", "extra_stock", 2, "stocks"),
            ("dart_prelim.json", "dart_prelim", 1),
            ("dart_fin_all.json", "dart_fin", 1),
            ("dart_biz.json", "dart_biz", 1),
            ("dart_earn.json", "dart_earn", 1, "days"),
            ("dart_company.json", "dart_company", 1, "map"),
            ("nps.json", "nps", 1, None, ("checked",)),
            ("etf_kr_holdings.json", "etf_kr", 1),
            ("etf_fund.json", "etf_fund", 1),
            ("flows.json", "flows", 2, None, ("fetched_at", "source", "bsi", "fin_q")),
            ("flows.json", "flows_bsi", 2, "bsi"),
            ("flows.json", "flows_fin_q", 2, "fin_q"),
            ("bsi_down.json", "bsi_down", 1),
            ("turns.json", "turns", 1),
            ("rank_state.json", "rank", 1, None, ("history",)),
        ],
    },
}


def run_preset(name, data, out):
    """프리셋 하나의 일봉 · 값 파일을 그날 기록에 덧붙이고 기록 줄 수를 출력한다. record_files 결과를 돌려준다."""
    p = PRESETS[name]
    n_bar = 0
    for fname, key, source in p["bars"]:
        try:
            with open(os.path.join(data, fname), encoding="utf-8") as f:
                bars = (json.load(f) or {}).get(key) or {}
        except (OSError, ValueError):
            bars = {}
        n_bar += append_new(out, "bars", bar_rows(bars, source))
    print(f"[그날 기록] {name} 일봉 {n_bar}줄")
    specs = [(os.path.join(data, s[0]),) + tuple(s[1:]) for s in p["values"]]
    return record_files(out, f"values/{name}", name, specs)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("preset", choices=sorted(PRESETS))
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    run_preset(a.preset, a.data, a.out)
