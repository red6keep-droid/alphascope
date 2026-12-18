"""다른 종류 사슬 기록 — 한 회사의 일이 다른 종류의 다음 일로 이어지는가(X1 ~ X6). 가격 없음 · AI 0 · 새 수집 0.

공시 기록 · 원문 기록 · 같은 일 사슬(chain_records.py) 뒤에 돈다. 기록 전부를 처음부터 다시 맞대고, 아직 안 적은 줄만 덧붙인다.
    읽기  records/disclosures/{kr,us} · records/fund_use/kr(자금 목적) · records/contracts/kr(계약 상대)
          · 한국 증권사 목표가(kr-stocks/data/broker_tg.json) · 미국 증권사 변경(nvda-state radar/records/broker — 77종목)
    쓰기  records/cross/{kr,us}/YYYY-MM.jsonl
줄 세 꼴(id = 사슬:1차 id[>2차 id]):
    1차   = 앞 일이 나옴(맞댈 쓰임 · 상대 같은 사실 칸) — X1 은 자금 목적이 공시로 오는 쓰임(시설 · 타법인 취득 · 영업양수)일 때만 짝을 찾고,
            운영 · 채무 상환뿐이면 `2차 없음` 으로 적는다(공시로 오지 않는 쓰임)
    짝    = 1차 뒤 같은 회사(X6 은 계약 상대 회사)에 2차가 처음 나옴 — 달력 날 · 평일 · 창(5 · 10 · 20 · 60 · 120 · 250 평일 중 처음 넘지 않는 것)
            X4(실적 → 증권사)는 다음 실적 · 60평일 안의 증권사 변경을 모두 짝으로(누가 어느 쪽으로 고쳤나)
    창 끝 = 250평일이 지나도 2차가 없음
평일 = 주말만 뺀 날(한국 · 미국 휴장일 안 뺌 — 사슬 기록과 같음). 늦게 들어온 공시로 더 이른 2차가 생기면 짝이 한 줄 더 생길 수 있다(덧붙이기만).

    python experiments/cross_records.py --rec /tmp/qrec --kr-broker experiments/kr-stocks/data/broker_tg.json --us-broker /tmp/usbroker
"""

import argparse
import collections
import datetime as dt
import glob
import io
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chain_records as CR  # noqa: E402
import material_map as MM  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
WINS = (5, 10, 20, 60, 120, 250)
LONG, X4_DAYS = 250, 60

# 자금 목적 칸 → 2차 줄(X1). 유형자산 · 자산 양수(A8-2 안)는 시설자금으로 맞댄다.
USE_LINE = {"facility": ("A5",), "equity": ("A20",), "business": ("A8-2",)}
X1_FIRST = re.compile(r"유상증자결정|전환사채권발행결정|신주인수권부사채권발행결정|교환사채권발행결정|채무증권발행결정|조건부자본증권발행결정")
X2_FIRST = re.compile(r"신규시설투자|유형자산취득")
X2_SECOND = re.compile(r"단일판매ㆍ공급계약체결")
X5_SECOND = re.compile(r"자기주식취득결정|자기주식취득신탁계약체결|주식소각결정|현금ㆍ현물배당결정")
X4_FIRST = re.compile(r"영업\(잠정\)실적|매출액또는손익구조")
BROKER_KEYS = ("firm", "to", "from", "action", "pt_action", "pt", "pt_prior")


def _jsonl(paths):
    out = []
    for p in paths:
        try:
            with open(p, encoding="utf-8") as f:
                out += [json.loads(x) for x in f if x.strip()]
        except (OSError, ValueError):
            pass
    return out


def _files(rec, *parts):
    return sorted(glob.glob(os.path.join(rec, "records", *parts, "*.jsonl")))


def win(bgap):
    return next((w for w in WINS if bgap <= w), None)


def _kst(at):
    """`2026-12-04T21:19:13Z` → 한국 시각 datetime."""
    try:
        return dt.datetime.fromisoformat(str(at).replace("Z", "+00:00")).astimezone(KST)
    except ValueError:
        return None


def _after(first, at):
    """증권사 줄(at)이 1차 공시 뒤인가 — 1차 시각이 있으면 시각으로, 없으면 다음 날부터."""
    k = _kst(at)
    if not k:
        return False
    if first.get("when"):
        return k > first["when"]
    return k.date().isoformat() > first["date"]


def _name(s):
    return re.sub(r"\(주\)|㈜|주식회사|\s", "", str(s or ""))


def listed_codes(key):
    """DART 회사 목록(corpCode.xml)에서 상장사 이름 → 종목 코드(X6 계약 상대 찾기). 한 실행에 한 번."""
    import requests
    r = requests.get("https://opendart.fss.or.kr/api/corpCode.xml", params={"crtfc_key": key}, timeout=60)
    z = zipfile.ZipFile(io.BytesIO(r.content))
    x = z.read(z.namelist()[0]).decode("utf-8", "ignore")
    out = {}
    for m in re.finditer(r"<corp_name>([^<]+)</corp_name>\s*<corp_eng_name>[^<]*</corp_eng_name>\s*<stock_code>\s*(\d{6})\s*</stock_code>", x):
        out.setdefault(_name(m.group(1)), m.group(2))
    return out


def kr_events(rec):
    """한국 공시 기록 → 정정 아닌 줄(종목 · 대상 · 재료 줄 · 시각)."""
    out = []
    for r in _jsonl(_files(rec, "disclosures", "kr")):
        if CR.is_fix(r.get("title")):
            continue
        t = CR.norm(r.get("title"))
        ls = MM.kr_title_lines(r.get("title"))
        when = None
        if r.get("time"):
            try:
                when = dt.datetime.fromisoformat(f"{r['date']}T{str(r['time'])[:5]}").replace(tzinfo=KST)
            except ValueError:
                when = None
        out.append({"date": r["date"], "code": r.get("code"), "sub": MM.kr_is_subsidiary(r.get("title")), "id": r["id"],
                    "title": r.get("title"), "t": t, "lines": [] if ls == MM.NOT_MATERIAL else list(ls), "when": when})
    out.sort(key=lambda e: (e["date"], e["id"]))
    return out


def _pair(x, f, s, step="2차", facts=None):
    g = (dt.date.fromisoformat(s["date"]) - dt.date.fromisoformat(f["date"])).days
    b = CR.bdays(f["date"], s["date"])
    return {"date": s["date"], "source": "cross", "id": f"{x}:{f['id']}>{s['id']}", "x": x, "kind": "짝", "step": step,
            "code": s.get("code"), "first": f["id"], "first_date": f["date"], "first_code": f.get("code"),
            "second": s["id"], "title": s.get("title"), "gap": g, "bgap": b, "win": win(b), **({"facts": facts} if facts else {})}


def _first(x, f, facts=None, note=None):
    return {"date": f["date"], "source": "cross", "id": f"{x}:{f['id']}", "x": x, "kind": "1차", "code": f.get("code"),
            "sub": f.get("sub"), "first": f["id"], "title": f.get("title"), **({"facts": facts} if facts else {}), **({"note": note} if note else {})}


def _end(x, f, today):
    return {"date": today, "source": "cross", "id": f"{x}:{f['id']}>창 끝", "x": x, "kind": "창 끝", "code": f.get("code"),
            "first": f["id"], "first_date": f["date"], "bgap": CR.bdays(f["date"], today)}


def _first_after(f, cands, ok=lambda s: True):
    """f 뒤(날이 늦은) 같은 종목 · 같은 대상의 첫 2차(250평일 안)."""
    for s in cands:
        if s["date"] > f["date"] and s["code"] == f["code"] and s["sub"] == f["sub"] and ok(s) and CR.bdays(f["date"], s["date"]) <= LONG:
            return s
    return None


def simple_pairs(x, firsts, seconds, today, facts_of=lambda f: None, ok=lambda f, s: True):
    out = []
    for f in firsts:
        out.append(_first(x, f, facts_of(f)))
        s = _first_after(f, seconds, lambda s: ok(f, s))
        if s:
            out.append(_pair(x, f, s))
        elif CR.bdays(f["date"], today) > LONG:
            out.append(_end(x, f, today))
    return out


def kr_lines(rec, today, kr_broker=None, names=None):
    ev = kr_events(rec)
    has = lambda e, *ls: any(l in e["lines"] for l in ls)  # noqa: E731
    out = []
    # X1 조달 → 쓰임 — 자금 목적이 2차 줄과 맞을 때만
    uses = {r["id"]: r.get("use") or {} for r in _jsonl(_files(rec, "fund_use", "kr"))}
    for f in [e for e in ev if X1_FIRST.search(e["t"]) and e["id"] in uses]:
        use = {k: v for k, v in uses[f["id"]].items() if v}
        want = [k for k in USE_LINE if use.get(k)]
        if not want:
            out.append(_first("X1", f, {"use": use}, "2차 없음: 운영 · 채무 상환 · 기타 — 공시로 오지 않는 쓰임"))
            continue
        out.append(_first("X1", f, {"use": use}))
        for k in want:   # 쓰임마다 첫 2차
            def ok(s, k=k):
                if k == "facility":
                    return has(s, "A5") or (has(s, "A8-2") and re.search(r"유형자산양수|자산양수", s["t"]) and "영업양수" not in s["t"])
                if k == "business":
                    return has(s, "A8-2") and "영업양수" in s["t"]
                return has(s, *USE_LINE[k])
            s = _first_after(f, ev, ok)
            if s:
                out.append(dict(_pair("X1", f, s, facts={"use": k, "amount": use[k]}), id=f"X1:{f['id']}>{k}>{s['id']}"))
            elif CR.bdays(f["date"], today) > LONG:
                out.append(dict(_end("X1", f, today), id=f"X1:{f['id']}>{k}>창 끝", use=k))
    # X2 시설 투자 → 수주
    out += simple_pairs("X2", [e for e in ev if X2_FIRST.search(e["t"])], [e for e in ev if X2_SECOND.search(e["t"])], today)
    # X5 자산 매각 → 주주환원
    out += simple_pairs("X5", [e for e in ev if has(e, "A8-3 자산 매각")], [e for e in ev if X5_SECOND.search(e["t"])], today)
    # X6 거래처 — 계약 상대가 상장사면 그 회사의 수주 · 시설 투자
    if names is not None:
        by_id = {e["id"]: e for e in ev}
        for c in _jsonl(_files(rec, "contracts", "kr")):
            f = by_id.get(c["id"])
            pc = names.get(_name(c.get("party")))
            if not f or not pc or pc == f["code"]:
                continue
            out.append(_first("X6", f, {"party": c.get("party"), "party_code": pc, "amount": c.get("amount")}))
            g = dict(f, code=pc, sub=False)
            s = _first_after(g, [e for e in ev if e["code"] == pc], lambda s: has(s, "A3", "A5") and not re.search(r"해지", s["t"]))
            if s:
                out.append(_pair("X6", f, s, facts={"party_code": pc}))
            elif CR.bdays(f["date"], today) > LONG:
                out.append(_end("X6", f, today))
    # X4 실적 → 증권사(목표가 · 의견) — 다음 실적 · 60평일 안의 변경 모두
    if kr_broker is not None:
        firsts = [e for e in ev if X4_FIRST.search(e["t"]) and not e["sub"]]
        out += x4_lines(firsts, [dict(b, code=b.get("code")) for b in kr_broker])
    return out


def x4_lines(firsts, broker):
    out = []
    by = collections.defaultdict(list)
    for b in broker:
        if b.get("code") and b.get("at"):
            by[b["code"]].append(b)
    nxt = {}
    for f in sorted(firsts, key=lambda e: (e["code"], e["date"])):
        nxt.setdefault(f["code"], []).append(f)
    for code, fs in nxt.items():
        for i, f in enumerate(fs):
            stop = fs[i + 1] if i + 1 < len(fs) else None
            out.append(_first("X4", f))
            for b in sorted(by.get(code, []), key=lambda b: b["at"]):
                k = _kst(b["at"])
                if not k or not _after(f, b["at"]):
                    continue
                d = k.date().isoformat()
                if (stop and _after(stop, b["at"])) or CR.bdays(f["date"], d) > X4_DAYS:   # 다음 실적 뒤 · 60평일 넘음 = 다음 1차의 몫
                    continue
                s = {"date": d, "code": code, "id": f"broker:{b.get('firm')}:{b['at']}", "title": f"{b.get('firm')} {b.get('pt_action') or b.get('action') or ''}".strip()}
                out.append(_pair("X4", f, s, facts={k2: b.get(k2) for k2 in BROKER_KEYS if b.get(k2) not in (None, "")}))
    return out


def us_events(rec):
    out = []
    for r in _jsonl(_files(rec, "disclosures", "us")):
        if str(r.get("form")) != "8-K":
            continue
        items = re.findall(r"Item (\d\.\d\d)", str(r.get("title") or ""))
        if not items:
            continue
        out.append({"date": r["date"], "code": r.get("sym"), "sub": False, "id": r["id"], "title": r.get("title"), "items": items,
                    "when": _kst(r["at"]) if r.get("at") else None})
    out.sort(key=lambda e: (e["date"], e["id"]))
    return out


def us_lines(rec, today, us_broker=None):
    ev = us_events(rec)
    out = []
    # X3 구조조정 — 감원(2.05) → 손상(2.06) · 채무 조기 상환 사유(2.04) → 상장 기준 통지(3.01)
    for f in [e for e in ev if "2.05" in e["items"]]:
        out.append(_first("X3", f))
        for step, its in (("2차", ("2.06", "2.04")), ("3차", ("3.01",))):
            s = _first_after(f, ev, lambda s, its=its: any(i in s["items"] for i in its))
            if s:
                out.append(dict(_pair("X3", f, s, step=step), id=f"X3:{f['id']}>{step}>{s['id']}"))
            elif CR.bdays(f["date"], today) > LONG:
                out.append(dict(_end("X3", f, today), id=f"X3:{f['id']}>{step}>창 끝", step=step))
    if us_broker is not None:
        syms = {b.get("sym") for b in us_broker}
        firsts = [e for e in ev if "2.02" in e["items"] and e["code"] in syms]   # 증권사 기록이 있는 종목만(77)
        out += x4_lines(firsts, [dict(b, code=b.get("sym")) for b in us_broker])
    return out


def write(rec, market, lines, today):
    have = {x["id"] for x in _jsonl(_files(rec, "cross", market))}
    new = []
    for x in lines:
        if x["id"] not in have:
            have.add(x["id"])
            new.append(dict(x, seen=today))
    base = os.path.join(rec, "records", "cross", market)
    os.makedirs(base, exist_ok=True)
    by = collections.defaultdict(list)
    for x in new:
        by[x["date"][:7]].append(x)
    for m, xs in sorted(by.items()):
        with open(os.path.join(base, f"{m}.jsonl"), "a", encoding="utf-8") as f:
            for x in xs:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
    return new


def summary(lines):
    c = collections.Counter((x["x"], x["kind"]) for x in lines)
    xs = sorted({x["x"] for x in lines})
    return " · ".join(f"{x} 1차 {c[(x, '1차')]} 짝 {c[(x, '짝')]}" + (f" 창 끝 {c[(x, '창 끝')]}" if c[(x, "창 끝")] else "") for x in xs) or "0"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", required=True)
    ap.add_argument("--kr-broker", help="한국 증권사 목표가(broker_tg.json) — 없으면 X4 한국 건너뜀")
    ap.add_argument("--us-broker", help="미국 증권사 변경 기록 폴더(*.jsonl) — 없으면 X4 미국 건너뜀")
    ap.add_argument("--today")
    a = ap.parse_args()
    today = a.today or dt.datetime.now(KST).date().isoformat()
    try:
        kb = None
        if a.kr_broker and os.path.exists(a.kr_broker):
            with open(a.kr_broker, encoding="utf-8") as f:
                kb = json.load(f).get("rows") or []
        ub = _jsonl(sorted(glob.glob(os.path.join(a.us_broker, "**", "*.jsonl"), recursive=True))) if a.us_broker else None
        names = None
        if os.environ.get("DART_API_KEY"):
            try:
                names = listed_codes(os.environ["DART_API_KEY"])
            except Exception as e:  # noqa: BLE001
                print(f"::warning::[다른 종류 사슬] 상장사 이름표 못 받음 — X6 건너뜀: {type(e).__name__}")
        msg = []
        for market, lines in (("kr", kr_lines(a.rec, today, kb, names)), ("us", us_lines(a.rec, today, ub or None))):
            new = write(a.rec, market, lines, today)
            msg.append(f"{market} 새 {len(new)}줄 · 전체 {summary(lines)}")
        print("[다른 종류 사슬] " + " / ".join(msg)
              + ("" if names is not None else " · X6 건너뜀") + ("" if kb is not None else " · X4 한국 건너뜀") + ("" if ub else " · X4 미국 건너뜀"))
    except Exception as e:  # noqa: BLE001 — 기록 실패가 다른 단계를 막지 않게
        print(f"::warning::다른 종류 사슬 기록 실패 — {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
