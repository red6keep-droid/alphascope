"""지난 공시 채우기(한 번) — 공시 기록이 시작되기 전 6개월(한국 06-07 ~ 12-06)을 종목마다 DART 목록으로 받아
지금 공시 기록과 같은 꼴의 줄로 만든다. 사슬의 앞 단계가 `기록 밖`이던 줄을 잇는 재료(12-20 사용자 `6개월만`).

    python experiments/disclosure_backfill.py list --out DIR [--from 2026-06-07 --to 2026-12-06]
    python experiments/disclosure_backfill.py us-list --out DIR --rec QREC [--from 2026-04-19 --to 2026-10-18]

list = 종목마다 DART 공시 검색(list.json, corp_code · 기간) 쪽마다 — 하루 전체 목록을 받는 정기 수집(collect_kr_dart.filings)과
같은 갈래(화면 공시 days · 지분 공시 stake_days · 우리 종목 채무증권 offer_days)로 나눠 DIR/window_kr.json 에 쓰고,
disclosure_records.kr_rows 로 DIR/records/disclosures/kr/YYYY-MM.jsonl 를 만든다(seen = 받은 날).
요청 = corpCode 1 + 종목마다 1 ~ 3쪽(약 350종목) · 쪽 사이 0.3초 · AI 0. 키 = DART_API_KEY(.env).
전 시장 지분증권 신고서(새 상장 보호예수)는 종목마다 받기로는 안 나와 뺀다.
us-list = 미국 공시 기록에 있는 종목(약 500)의 SEC 공시 목록(submissions — 종목마다 1 ~ 2회)에서 8-K · 사슬 서식(collect_extra.MORE_FORMS)만
정기 수집(collect_extra.edgar)과 같은 칸으로 → DIR/records/disclosures/us. Form 4 는 줄마다 요청이 둘 더 들어 뺀다(사슬 서식 아님).
미국 기록은 10-19 부터라 기간이 한국과 다르다(시작 앞 6개월).
"""
import argparse
import datetime as dt
import io
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
import zipfile

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "kr-stocks"))
import disclosure_records as DREC  # noqa: E402

API = "https://opendart.fss.or.kr/api"
SKIP_DISC = re.compile(r"소유상황보고서|임원ㆍ주요주주|주식등의대량보유|최대주주등소유주식|자기주식취득결과보고서|증권발행실적보고서|기업설명회")   # collect_kr_dart.SKIP_DISC 와 같게


def _env(name):
    k = os.environ.get(name)
    if not k:
        try:
            for line in open(os.path.join(HERE, "..", ".env"), encoding="utf-8"):
                if line.startswith(name + "="):
                    k = line.split("=", 1)[1].strip().strip('"')
        except OSError:
            pass
    if not k:
        sys.exit(f"{name} 없음")
    return k


def _key():
    return _env("DART_API_KEY").split(",")[0]


def corp_map(key, codes):
    r = requests.get(f"{API}/corpCode.xml", params={"crtfc_key": key}, timeout=60)
    r.raise_for_status()
    xml = zipfile.ZipFile(io.BytesIO(r.content)).read("CORPCODE.xml")
    m = {}
    for el in ET.fromstring(xml).iter("list"):
        sc = (el.findtext("stock_code") or "").strip()
        if sc in codes:
            m[sc] = el.findtext("corp_code")
    return m


def fetch(key, corp, bgn, end):
    out, page, calls = [], 1, 0
    while True:
        j = requests.get(f"{API}/list.json", timeout=60, params={"crtfc_key": key, "corp_code": corp, "bgn_de": bgn, "end_de": end,
                                                                  "page_no": page, "page_count": 100}).json()
        calls += 1
        if j.get("status") == "013":
            break
        if j.get("status") != "000":
            raise RuntimeError(f"{j.get('status')} {j.get('message')}")
        out += j.get("list") or []
        if page >= int(j.get("total_page") or 1):
            break
        page += 1
        time.sleep(0.3)
    return out, calls


def cmd_list(a):
    key = _key()
    ref = json.load(open(os.path.join(HERE, "ref", "quick_ref.json"), encoding="utf-8"))
    codes = {s.split(".")[0] for s in ref["kr"]}
    cm = corp_map(key, codes)
    bgn, end = a.frm.replace("-", ""), a.to.replace("-", "")
    win = {"days": {}, "stake_days": {}, "offer_days": {}}
    calls, fail = 1, []
    for i, (sc, corp) in enumerate(sorted(cm.items()), 1):
        try:
            got, c = fetch(key, corp, bgn, end)
        except Exception as e:  # noqa: BLE001
            fail.append(sc)
            print(f"  {sc} 못 받음 {type(e).__name__}: {str(e)[:60]}")
            continue
        calls += c
        for it in got:
            nm = re.sub(r"\s+", " ", it.get("report_nm", "")).strip()
            ds = it["rcept_dt"]
            if (it.get("stock_code") or "") != sc:
                continue
            row = {"c": sc, "t": nm, "no": it["rcept_no"], "d": ds, **({"f": it["flr_nm"]} if it.get("flr_nm") else {})}
            win["stake_days" if SKIP_DISC.search(it.get("report_nm", "")) else "days"].setdefault(ds, []).append(row)
            if "채무증권" in nm:
                win["offer_days"].setdefault(ds, []).append({"c": sc, "t": nm, "no": it["rcept_no"], "d": ds, "n": it.get("corp_name"), "k": corp})
        if i % 50 == 0:
            print(f"  {i}/{len(cm)} · 요청 {calls}")
        time.sleep(0.3)
    os.makedirs(a.out, exist_ok=True)
    json.dump(win, open(os.path.join(a.out, "window_kr.json"), "w", encoding="utf-8"), ensure_ascii=False)
    rows = DREC.kr_rows(win, {})
    seen = dt.datetime.now(DREC.KST).strftime("%Y-%m-%d")
    n = DREC.append(a.out, "kr", rows, seen)
    print(f"[지난 공시] 한국 {a.frm} ~ {a.to} · 종목 {len(cm)}/{len(codes)} · 요청 {calls} · 못 받음 {len(fail)} · 줄 {len(rows)} · 새로 {n}"
          f" (화면 {sum(map(len, win['days'].values()))} · 지분 {sum(map(len, win['stake_days'].values()))} · 채무증권 {sum(map(len, win['offer_days'].values()))})")


def cmd_us_list(a):
    import glob
    sys.path.insert(0, os.path.join(HERE, "stock-radar"))
    import collect_extra as CX
    import collect_edgar as CE
    ua = {"User-Agent": _env("EDGAR_USER_AGENT")}

    def sec(url):
        r = requests.get(url, headers=ua, timeout=60)
        r.raise_for_status()
        time.sleep(0.15)
        return r.json()
    syms = sorted({json.loads(x)["sym"] for p in glob.glob(os.path.join(a.rec, "records", "disclosures", "us", "*.jsonl"))
                   for x in open(p, encoding="utf-8") if x.strip()} - {None})
    cik = {v["ticker"].replace(".", "-"): str(v["cik_str"]).zfill(10) for v in sec("https://www.sec.gov/files/company_tickers.json").values()}
    win, calls, fail = {}, 1, []
    for i, sym in enumerate(syms, 1):
        if sym not in cik:
            fail.append(sym)
            continue
        try:
            sub = sec(f"https://data.sec.gov/submissions/CIK{cik[sym]}.json")
            calls += 1
            parts = [sub["filings"]["recent"]]
            for f in sub["filings"].get("files") or []:   # 최근 목록이 기간 시작에 못 미치면 앞 쪽 파일
                if min(parts[0]["filingDate"] or [a.frm]) > a.frm and f.get("filingTo", "") >= a.frm:
                    parts.append(sec(f"https://data.sec.gov/submissions/{f['name']}"))
                    calls += 1
        except Exception as e:  # noqa: BLE001
            fail.append(sym)
            print(f"  {sym} 못 받음 {type(e).__name__}")
            continue
        base = f"https://www.sec.gov/Archives/edgar/data/{int(cik[sym])}"
        for rec in parts:
            n = len(rec["form"])
            for j, form in enumerate(rec["form"]):
                filed = rec["filingDate"][j]
                if not (a.frm <= filed <= a.to) or not (form == "8-K" or form in CX.MORE_FORMS):
                    continue
                acc = rec["accessionNumber"][j]
                row = {"sym": sym, "form": form, "filed": filed, "at": rec["acceptanceDateTime"][j].replace(".000Z", "Z"),
                       "url": f"{base}/{acc.replace('-', '')}/{rec['primaryDocument'][j]}"}
                if form == "8-K":
                    items = [x.strip() for x in (rec.get("items") or [""] * n)[j].split(",") if x.strip()]
                    row.update(title=("수시 공시 8-K · " + ", ".join(f"Item {x} {CE.ITEM_KO.get(x, '')}".strip() for x in items)) if items else "수시 공시 8-K",
                               direction="neutral", area="Earnings" if "2.02" in items else "Corporate", emphasis=True)
                else:
                    row.update(period=(rec.get("reportDate") or [""] * n)[j] or None, title=f"{CX.MORE_FORMS[form]} {form}")
                win[f"{sym}:{acc}"] = row
        if i % 100 == 0:
            print(f"  {i}/{len(syms)} · 요청 {calls}")
    os.makedirs(a.out, exist_ok=True)
    json.dump(win, open(os.path.join(a.out, "window_us.json"), "w", encoding="utf-8"), ensure_ascii=False)
    rows = DREC.us_rows(win)
    n = DREC.append(a.out, "us", rows, dt.datetime.now(DREC.KST).strftime("%Y-%m-%d"))
    forms = {}
    for r in rows:
        forms[r["form"]] = forms.get(r["form"], 0) + 1
    print(f"[지난 공시] 미국 {a.frm} ~ {a.to} · 종목 {len(syms) - len(fail)}/{len(syms)} · 요청 {calls} · 줄 {len(rows)} · 새로 {n} · "
          + " · ".join(f"{k} {v}" for k, v in sorted(forms.items(), key=lambda x: -x[1])[:8]))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list")
    p.add_argument("--out", required=True)
    p.add_argument("--from", dest="frm", default="2026-06-07")
    p.add_argument("--to", default="2026-12-06")
    p = sub.add_parser("us-list")
    p.add_argument("--out", required=True)
    p.add_argument("--rec", required=True)
    p.add_argument("--from", dest="frm", default="2026-04-19")
    p.add_argument("--to", default="2026-10-18")
    a = ap.parse_args()
    {"list": cmd_list, "us-list": cmd_us_list}[a.cmd](a)


if __name__ == "__main__":
    main()
