"""DART 공시 원문 읽기 — 목록 제목만으로는 모르는 칸을 원문에서 뽑아 그날 기록에 덧붙인다. AI 없음.

    python experiments/dart_docs.py --rec DIR --kr dart_list.json [--kr …]
    (quick-data `Disclosure records` 단계가 부른다 — 키 = DART_API_KEY)

뽑는 것 (재료 지도 줄):
- 공급계약(B5-2 거래처의 일 · A3): `단일판매ㆍ공급계약` 공시의 계약 상대 · 회사와의 관계 · 지역 · 금액 · 매출액 대비 · 기간 → records/contracts/kr
  (계약 상대가 쌓이면 회사마다 거래처 목록이 된다)
- 증권신고서 · 투자설명서(A23-2 보호예수 · N8 매물 부담 · C⑤ 신용평가): 전 시장(새 상장 회사 포함) 원문에서
  `보호예수 · 의무보유 · 매각제한` · `신용등급 · 신용평가` 가 든 문단을 그대로 → records/offers/kr
원문은 접수 번호마다 한 번만 부른다(이미 적은 id 는 건너뜀). 하루 수십 번 — DART 하루 한도(키당 2만)의 작은 몫.
"""

import argparse
import io
import json
import os
import re
import sys
import time
import zipfile

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import day_records as DR  # noqa: E402

DOC = "https://opendart.fss.or.kr/api/document.xml"
FIELDS = [("party", "계약상대"), ("relation", "회사와의 관계"), ("region", "판매ㆍ공급지역"), ("amount", "계약금액"),
          ("sales_pct", "매출액대비"), ("start", "시작일"), ("end", "종료일"), ("signed", "계약(수주)일자")]
NEXT = r"(?=\s(?:\d+\.\s|회사와의 관계|- |판매ㆍ공급지역|계약기간|시작일|종료일|주요 계약조건|최근매출액|매출액대비|대규모법인여부|$))"


def text_of(key, no):
    r = requests.get(DOC, params={"crtfc_key": key, "rcept_no": no}, timeout=90)
    time.sleep(0.3)
    z = zipfile.ZipFile(io.BytesIO(r.content))
    parts = []
    for name in z.namelist():
        t = z.read(name).decode("utf-8", "ignore")
        parts.append(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)))
    return " ".join(parts)


def contract_fields(txt):
    out = {}
    for k, label in FIELDS:
        m = re.search(re.escape(label) + r"(?:\(%\)|\(원\))?\s+(.+?)" + NEXT, txt)
        if m:
            out[k] = m.group(1).strip()[:200]
    return out


def snippets(txt, pat, width=600, most=6):
    out, last = [], -1
    for m in re.finditer(pat, txt):
        if m.start() < last:
            continue
        a, b = max(0, m.start() - 150), min(len(txt), m.start() + width)
        out.append(txt[a:b])
        last = b
        if len(out) >= most:
            break
    return out


def _have(rec, kind):
    ids = set()
    d = os.path.join(rec, "records", kind)
    if os.path.isdir(d):
        for f in os.listdir(d):
            if f.endswith(".jsonl"):
                with open(os.path.join(d, f), encoding="utf-8") as fh:
                    for line in fh:
                        try:
                            ids.add(json.loads(line).get("id"))
                        except ValueError:
                            pass
    return ids


def record(rec, windows, key=None):
    key = key or os.environ.get("DART_API_KEY")
    if not (rec and key):
        print("::warning::[공시 원문] 키 · 기록 폴더 없음 — 건너뜀")
        return 0
    con, off = {}, {}
    for w in windows:
        for rows in (w.get("days") or {}).values():
            for r in rows or []:
                if "공급계약" in r.get("t", "") and r.get("no"):
                    con[r["no"]] = r
        for rows in (w.get("offer_days") or {}).values():
            for r in rows or []:
                if r.get("no"):
                    off[r["no"]] = r
    have_c, have_o = _have(rec, "contracts/kr"), _have(rec, "offers/kr")
    rows_c, rows_o, fail = [], [], 0
    for no, r in sorted(con.items()):
        if f"kr/{no}" in have_c:
            continue
        try:
            f = contract_fields(text_of(key, no))
        except Exception:  # noqa: BLE001
            fail += 1
            continue
        d = r["d"]
        rows_c.append({"date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "source": "dart", "id": f"kr/{no}", "code": r.get("c"), "title": r.get("t"), **f})
    for no, r in sorted(off.items()):
        if f"kr/{no}" in have_o:
            continue
        try:
            txt = text_of(key, no)
        except Exception:  # noqa: BLE001
            fail += 1
            continue
        d = r["d"]
        rows_o.append({"date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "source": "dart", "id": f"kr/{no}", "code": r.get("c") or None,
                       "corp": r.get("n"), "corp_code": r.get("k"), "title": r.get("t"),
                       "lockup": snippets(txt, r"보호예수|의무보유|매각제한|매도제한"),
                       "rating": snippets(txt, r"신용등급|신용평가", width=400, most=4)})
    n = DR.append_new(rec, "contracts/kr", rows_c) + DR.append_new(rec, "offers/kr", rows_o)
    print(f"[공시 원문] 공급계약 {len(rows_c)} · 증권신고서 · 투자설명서 {len(rows_o)} · 실패 {fail} · 새로 적음 {n}")
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", required=True)
    ap.add_argument("--kr", action="append", default=[])
    a = ap.parse_args()
    ws = []
    for p in a.kr:
        try:
            with open(p, encoding="utf-8") as fh:
                ws.append(json.load(fh))
        except (OSError, ValueError):
            pass
    record(a.rec, ws)
