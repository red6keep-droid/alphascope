"""회원이 적은 전망(내가 생각한 전망 시나리오)의 하루 한 번 판정 — 받아 가기 · 기준 붙이기 · 판정 · 읽기 파일 고치기 (AI 0).

    BOARD_ADMIN_KEY=… python experiments/my-forecast/readers_fc.py --data DIR --market kr us [--bars DIR] [--dry]

--data = 간단 종목 파일 폴더(<DIR>/kr · <DIR>/us) · --bars = 시험용 10년 일봉 폴더(없으면 야후 — 그날 기준을 붙일 대상과 간단 종목 파일에 없는 대상만)
BOARD_API = 시험할 때 서버 주소. 서버(infra/board)와는 운영 키로만 주고받는다 — 계정 번호(uid)는 받지 않는다(전망 번호 pid 만).

하는 일
  1) 지난번 뒤에 들어온 전망을 받아 장부(open)에 더한다. 탈퇴한 번호는 장부 · 달마다 결과에서 지우고 서버에 알린다.
  2) 기준 = 받은 시각 뒤에 처음 끝나는 장의 종가. 그날 종가가 나오면 기준일 · 판정일(기준일 + 20 · 40 · 60거래일) · 지난 10년 `10번 중 n번`을 붙인다.
  3) 판정 = 가상 투자자 전망과 같은 함수(forecast_run.verdict_of) — 기간 안에 종가가 한 번이라도 폭에 닿으면 맞음, 점수 11 − n.
  4) 바뀐 전망이 실린 읽기 파일(회원 · 대상 · 모아 보기)에 기준 · 결과 칸을 붙여 다시 올리고, 올리는 사이에 들어온 전망을 서버가 다시 싣게 한다.
장부 = 서버의 비공개 버킷(book.json 진행 중 · done/<연>-<월>.json 결과). git 에 두지 않는다 — 탈퇴하면 지운다.
업종 묶음(g-…)은 전망을 처음 받은 실행이 그날 구성을 그 줄(mem)에 고정하고, 그 종목들의 같은 비중 평균(sectors.average)을 기준일 = 100 으로 놓고 잰다.
묶음의 `10번 중 n번`은 달마다 세어 둔 표(<DIR>/<시장>/_n10.json)에서 읽는다 — 구성 종목의 10년 일봉을 받지 않는다.
"""
import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forecast_run as R  # noqa: E402
import n10_table as N  # noqa: E402
import sectors as S  # noqa: E402

cal, T = R.cal, R.T
BENCH = {"^GSPC": "US", "^KS11": "KOSPI", "^KQ11": "KOSDAQ"}     # 간단 종목 파일에 종가 줄이 있는 지수(나스닥은 10년 일봉으로)
WAY = {"up": R.UP, "down": R.DN}
RARE = 2                                                            # 10번 중 이만큼 이하를 맞히면 `드문 일을 맞힘`
KEEP = ("id", "pid", "kind", "mkt", "code", "way", "pct", "days", "at", "rule", "char")


# ---------------------------------------------------------------- 셈

def base_day(mkt, at_ms):
    """받은 시각 뒤에 처음 끝나는 장의 날짜."""
    t = dt.datetime.fromtimestamp(at_ms / 1000, dt.timezone.utc)
    d = cal.on_or_after(mkt, (t - dt.timedelta(days=1)).date().isoformat())
    while cal.session(mkt, d).close <= t:
        d = cal.add_sessions(mkt, d, 1)
    return d


def series(board, hist, row):
    """그 대상의 [(날짜, 종가)] — 간단 종목 파일에 있으면 그것, 없으면 10년 일봉. 묶음 = 구성 종목의 같은 비중 평균(기준일 = 100). 못 구하면 []."""
    code = row["code"]
    if code.startswith("g-"):
        line = S.average([series(board, hist, {"code": c}) for c in row.get("mem") or []])
        base = dict(line).get(row["day"])
        return [(d, p / base * 100) for d, p in line] if base else []
    f = R.index_px(board, BENCH[code]) if code in BENCH else None if code.startswith("^") else board.file(code)
    if f and f.get("d0"):
        d0 = dt.date.fromisoformat(f["d0"])
        return [((d0 + dt.timedelta(days=k)).isoformat(), p) for k, p in zip(f["dd"], f["px"]) if p]
    d = hist.get(R.symbol(board, code))
    return [] if d is None else [(i.date().isoformat(), float(c)) for i, c in d["close"].items()]


def n10(hist, sym, row):
    """기준일까지의 지난 10년 기록에서 이 폭 · 기간 · 방향이 10번 중 몇 번이었나 — 일봉이 없으면 None."""
    d = hist.get(sym)
    if d is None:
        return None
    c = d["close"][d.index <= pd.Timestamp(row["day"])].to_numpy()[-R.BARS:]
    if len(c) <= row["days"] + 1:
        return None
    hi, lo = R.reach(c, row["days"])
    return int(round(float((hi >= row["pct"] / 100).mean() if row["way"] == "up" else (lo <= -row["pct"] / 100).mean()) * 10))


def settle(rows, board, hist, table=None):
    """이 시장의 진행 중인 전망(rows — 고쳐 쓴다)에 기준을 붙이고 판정한다 → (새로 기준이 붙은 줄, 끝난 줄, 기다리는 까닭 세기). table = 그 시장의 `10번 중 n번` 표(묶음의 구성 · n)."""
    m, based, ended, wait = board.m, [], [], {}
    for r in rows:
        if r["mkt"] != m:
            continue
        line, group = None, r["code"].startswith("g-")
        if group and "mem" not in r:
            mem = (((table or {}).get("sectors") or {}).get(r["code"]) or {}).get("mem")
            if mem:
                r["mem"] = mem
        if "day" not in r:
            bd = base_day(m, r["at"])
            if bd > board.day:
                continue
            line = series(board, hist, {**r, "day": bd})
            by = dict(line)
            got = None if bd not in by else N.look(table, r["code"], r["way"], r["pct"], r["days"]) if group else n10(hist, R.symbol(board, r["code"]), {**r, "day": bd})
            if got is None:      # 종가나 10년 일봉이 없다 — 다음 날 다시. 판정일 + 늦은 여유가 지나도록 없으면 `판정 못 함`
                if cal.add_sessions(m, bd, r["days"] + R.LATE) <= board.day:
                    ended.append({**r, "day": bd, "res": {"state": "none", "day": board.day}})
                else:
                    why = "묶음 구성 없음" if group and "mem" not in r else "종가 없음" if bd not in by else "표에 없음" if group else "10년 일봉 없음"
                    wait[why] = wait.get(why, 0) + 1
                continue
            r.update(day=bd, until=cal.add_sessions(m, bd, r["days"]), close=by[bd], n=got)
            based.append(r)
        v = R.verdict_of({"no": r["id"], "mkt": m, "code": r["code"], "dir": WAY[r["way"]], "pct": r["pct"], "n10": r["n"],
                          "day": r["day"], "until": r["until"], "rule_v": r.get("rule", 1)}, board, line or series(board, hist, r))
        if v:
            hit = v["result"] == "맞음"
            res = {"state": "hit" if hit else "miss" if v["result"] == "틀림" else "none", "day": v.get("hit_day") or board.day}
            if "far" in v:
                res.update(far=v["far"], pts=v["pts"])
            if hit:
                res["close"] = v["close"]
                if r["n"] <= RARE:
                    res["rare"] = True
            ended.append({**r, "res": res})
    return based, ended, wait


def note(r):
    """읽기 파일의 전망 줄에 붙이는 칸 — 기준 · 판정일 · 10번 중 n번 · 결과."""
    out = {}
    if "close" in r:
        out.update(base={"day": r["day"], "close": r["close"]}, until=r["until"], n=r["n"])
        if "mem" in r:
            out["base"]["mem"] = len(r["mem"])      # 묶음 = 종목 몇 개의 같은 비중 평균으로 쟀나(close 는 100)
    if "res" in r:
        out["res"] = r["res"]
    return out


def patch(f, notes, gone=()):
    """읽기 파일 하나(회원 · 대상 · 모아 보기)에 칸을 붙인다 — 회원 파일은 끝난 줄을 done 앞으로. 바뀐 것이 없으면 None."""
    if not f:
        return None
    before = json.dumps(f, sort_keys=True)
    for k in ("open", "done", "items"):
        if k in f:
            f[k] = [{**x, **notes.get(x["id"], {})} for x in f[k] if x.get("pid") not in gone]
    if "open" in f:
        end = [x for x in f["open"] if "res" in x]
        f["open"] = [x for x in f["open"] if "res" not in x]
        f["done"] = end + [x for x in f.get("done", []) if x["id"] not in {e["id"] for e in end}]
    return f if json.dumps(f, sort_keys=True) != before else None


# ---------------------------------------------------------------- 서버

class Api:
    def __init__(self, base, key):
        self.base, self.key = base.rstrip("/"), key

    def call(self, method, path, body=None):
        data = None if body is None else json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
        req = urllib.request.Request(self.base + path, data=data, method=method, headers={
            "Authorization": "Bearer " + self.key, "Content-Type": "application/json", "User-Agent": "Newfact-forecast/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode() or "null")
        except urllib.error.HTTPError as e:
            if e.code == 404 and method == "GET":
                return None
            raise RuntimeError(f"{method} {path.split('?')[0]} → {e.code} {e.read()[:120]!r}") from None

    def dump(self, since):
        rows, gone, after = [], [], ""
        while True:
            r = self.call("GET", f"/v1/admin/forecast?since={since}&after={after}")
            rows += r["rows"]
            gone = r.get("gone") or gone
            if not r["next"]:
                return rows, gone
            after = r["next"]

    def file(self, p, obj=None):
        return self.call("GET" if obj is None else "PUT", "/v1/admin/forecast/file?p=" + p, obj)

    def book(self, p, obj=None):
        return self.call("GET" if obj is None else "PUT", "/v1/admin/forecast/book?p=" + p, obj)


def run(api, data, markets, bars="", dry=False):
    book = api.book("book.json") or {"v": 1, "since": 0, "open": []}
    new, gone = api.dump(book["since"])
    have = {r["id"] for r in book["open"]}
    fresh = [{k: r[k] for k in KEEP if k in r} for r in new if r["id"] not in have]
    book["open"] = [r for r in book["open"] if r["pid"] not in gone] + fresh
    book["since"] = max([book["since"]] + [r["at"] for r in new])
    based, ended, wait, days = [], [], {}, {}
    for m in markets:
        board = T.Board(data, m)
        if not board.day or not cal.is_session(m, board.day):
            continue
        days[m] = board.day
        b, e, w = settle(book["open"], board, R.History(board.day, bars), N.load(os.path.join(data, m, N.NAME)))
        based, ended = based + b, ended + e
        for k, v in w.items():
            wait[k] = wait.get(k, 0) + v
    done_ids = {r["id"] for r in ended}
    book["open"] = [r for r in book["open"] if r["id"] not in done_ids]
    notes = {r["id"]: note(r) for r in based + ended}
    files = {"v1/fc/new.json"} | {f"v1/fc/m/{r['pid']}.json" for r in based + ended} | {f"v1/fc/t/{r['mkt']}/{r['code'].replace('^', '_')}.json" for r in based + ended}
    out = {"days": days, "받음": len(fresh), "기준 붙임": len(based), "판정": len(ended), "맞음": sum(r["res"]["state"] == "hit" for r in ended),
           "진행 중": len(book["open"]), "기다림": wait, "탈퇴": len(gone), "파일": 0}
    if dry:
        return out
    if notes or gone:
        for p in sorted(files) if notes else ["v1/fc/new.json"]:
            f = patch(api.file(p), notes, set(gone))
            if f:
                api.file(p, f)
                out["파일"] += 1
    months = {}
    for r in ended:
        months.setdefault(r["res"]["day"][:7], []).append(r)
    keys = (api.call("GET", "/v1/admin/forecast/book?list=done/") or {}).get("keys", []) if gone else []
    for k in sorted(set(keys) | {f"done/{m}.json" for m in months}):
        old = api.book(k) or []
        rows = [r for r in old if r["pid"] not in gone] + months.get(k[5:12], [])
        if len(rows) != len(old):
            api.book(k, rows)
    api.book("book.json", book)
    if gone:
        api.call("POST", "/v1/admin/forecast/gone", {"pids": gone})
    out["다시 실음"] = api.call("POST", "/v1/admin/forecast/replay", {"since": book["since"]}) if book["since"] else None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--market", nargs="+", default=["kr", "us"], choices=["kr", "us"])
    ap.add_argument("--bars", default="")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    api = Api(os.environ.get("BOARD_API") or "https://api.newfact.app", os.environ["BOARD_ADMIN_KEY"])
    print("[forecast-members] " + json.dumps(run(api, a.data, a.market, a.bars, a.dry), ensure_ascii=False))


if __name__ == "__main__":
    main()
