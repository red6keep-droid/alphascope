"""DART 공시 원문 읽기 — 목록 제목만으로는 모르는 칸을 원문에서 뽑아 그날 기록에 덧붙인다. AI 없음.

    python experiments/dart_docs.py --rec DIR --kr dart_list.json [--kr …]
    (quick-data `Disclosure records` 단계가 부른다 — 키 = DART_API_KEY)

뽑는 것 (재료 지도 줄):
- 공급계약(B5-2 거래처의 일 · A3): `단일판매ㆍ공급계약` 공시의 계약 상대 · 회사와의 관계 · 지역 · 금액 · 매출액 대비 · 기간 → records/contracts/kr
  (계약 상대가 쌓이면 회사마다 거래처 목록이 된다)
- 증권신고서 · 투자설명서(A23-2 보호예수 · N8 매물 부담 · C⑤ 신용평가): 전 시장(새 상장 회사 포함) 원문에서
  `보호예수 · 의무보유 · 매각제한` · `신용등급 · 신용평가` 가 든 문단을 그대로 → records/offers/kr
- 방향 칸(재료 지도 8절 · material_map.kr_doc_dir): 증자 · 사채 배정 방식 · 공급계약 정정 금액 · 합병 존속 · 소멸 ·
  분할 방법 · 소송 피고 · 잠정실적 영업이익 전년 대비 · 임원 · 대주주 사고팔기 · 주식 담보 · 타법인 주식 취득 상대 · 채무보증 · 자금대여 상대를 서식 칸에서 읽어 방향 · 어떻게 · 사실 칸 → records/disclosure_docs/kr
  (원문은 날마다 받고 버리니, 읽은 결과를 남겨야 지난 날을 다시 부르지 않는다)
- 자유 문장 공시(투자판단 관련 주요경영사항 · 기타경영사항 · 소송 등의 판결 · 결정): 원문 내용을 Gemini 가 읽고 파이썬이 검사(disclosure_read.py)
  → 같은 records/disclosure_docs/kr 에 방향 · 검사 결과(통과 · 버림 · 갈림 · 읽지 못함) · 모델 · 프롬프트 판. 키 = GEMINI_API_KEY(없으면 건너뜀)
  정정 공시가 같은 사건(판결 사건번호)의 앞 답과 방향이 다르면 `conflict` 칸에 앞 id. 버림 · 갈림 · 다름 수는 경고 줄 → 운영 현황.
원문은 접수 번호마다 한 번만 부른다(이미 적은 id 는 건너뜀). 하루 수십 번 — DART 하루 한도(키당 2만)의 작은 몫.
"""

import argparse
import datetime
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
import disclosure_read as RD  # noqa: E402
import material_map as MM  # noqa: E402

DOC = "https://opendart.fss.or.kr/api/document.xml"
LIST = "https://opendart.fss.or.kr/api/list.json"
FIELDS = [("party", "계약상대"), ("relation", "회사와의 관계"), ("region", "판매ㆍ공급지역"), ("amount", "계약금액"),
          ("sales_pct", "매출액대비"), ("start", "시작일"), ("end", "종료일"), ("signed", "계약(수주)일자")]
# kr_doc_dir 가 서식 칸으로 읽는 이름만 원문을 부른다 — 자유 문장(투자판단 · 기타경영사항 · 판결)은 disclosure_read(Gemini)
READS = re.compile(r"유상증자|사채권발행|청약결과|합병|주식교환|분할|소송등의제기|잠정.*실적|^\[?[^\]]*정정.*단일판매"
                   r"|특정증권등소유상황|최대주주등소유주식변동|대량보유상황|주식담보제공"   # 지분 변동(12-15)
                   r"|타법인주식및출자증권취득|특수관계인에대한출자|특수관계인으로부터주식의취득|채무보증|자금대여"   # 취득 · 보증 · 대여(12-15)
                   r"|조회공시요구(?!.*답변)|기업가치제고계획예고|중대재해발생|지주회사의자회사편입|증권발행실적보고서"
                   r"|신탁계약해지결과보고서|전환가액의조정|행사가액의조정|주권매매거래정지")   # 둘째 묶음(12-15)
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


def prior_sigs(key, corp_code, no, most=8):
    """기록에 앞 답이 없을 때의 예비 — DART 목록에서 같은 회사의 앞 1년 풍문 해명 · 조회공시 답변을 찾아
    답 알맹이(RD.answer_sig) 목록을 만든다(최근 것부터 최대 most 건). 되풀이 재공시 가림용(12-17)."""
    end = datetime.date(int(no[:4]), int(no[4:6]), int(no[6:8]))
    r = requests.get(LIST, timeout=30, params={"crtfc_key": key, "corp_code": corp_code, "pblntf_ty": "I", "page_count": 100,
                                             "bgn_de": (end - datetime.timedelta(days=365)).strftime("%Y%m%d"), "end_de": end.strftime("%Y%m%d")}).json()
    time.sleep(0.3)
    if r.get("status") not in ("000", "013"):
        raise RuntimeError(f"DART 목록 {r.get('status')}")
    got = sorted((x["rcept_no"] for x in r.get("list") or []
                  if x.get("rcept_no", "") < no and RD.HOLD_T.search(re.sub(r"\s", "", x.get("report_nm", "")))), reverse=True)
    return [RD.answer_sig(RD.body_of(text_of(key, n))) for n in got[:most]]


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


def _rows(rec, kind):
    out = []
    d = os.path.join(rec, "records", kind)
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if f.endswith(".jsonl"):
                with open(os.path.join(d, f), encoding="utf-8") as fh:
                    for line in fh:
                        try:
                            out.append(json.loads(line))
                        except ValueError:
                            pass
    return out


def free_rows(rec, frees, key, have_d):
    """자유 문장 공시 — Gemini 가 읽고 파이썬이 검사. (기록 줄들, 실패 수)"""
    todo = [(no, r) for no, r in sorted(frees.items()) if f"kr/{no}" not in have_d]
    if not todo:
        return [], 0
    if not os.environ.get("GEMINI_API_KEY"):
        print(f"::warning::[공시 AI] GEMINI_API_KEY 없음 — 자유 문장 공시 {len(todo)}건 건너뜀(다음 회차에 다시)")
        return [], 0
    from llm_chain import LLMPool
    pool = LLMPool("disclosure-read", label="disclosure-read", quiet=True)
    try:   # 정식 창 줄에는 회사 이름이 없다 — DART 회사 개황 캐시(코드 → 이름). 판결에서 회사 자리를 읽는 데 씀
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kr-stocks", "data", "dart_company.json"), encoding="utf-8") as fh:
            names = {c: (v or {}).get("corp_name") for c, v in (json.load(fh).get("map") or {}).items()}
    except (OSError, ValueError):
        names = {}
    prev, sigs, seeded = {}, {}, set()
    for p in _rows(rec, "disclosure_docs/kr"):
        if p.get("case_no") and p.get("dir"):
            prev[(p.get("code"), p["case_no"])] = p
        if p.get("sig"):   # 답변 · 계획 5종류의 답 알맹이 — 되풀이 재공시 가림(12-17)
            sigs.setdefault(p.get("code"), []).append(p["sig"])
    rows, fail = [], 0
    for no, r in todo:
        try:
            txt = text_of(key, no)
        except Exception:  # noqa: BLE001
            fail += 1
            continue
        if RD.is_rest(r.get("t")) and RD.HOLD_T.search(re.sub(r"\s", "", r.get("t") or "")) and r.get("k") and r.get("c") not in seeded:
            seeded.add(r.get("c"))   # 회사마다 회차에 한 번 — 기록이 12-15 부터라 그 전 원 공시는 DART 에서
            try:
                sigs.setdefault(r.get("c"), []).extend(prior_sigs(key, r["k"], no))
            except Exception as e:  # noqa: BLE001
                print(f"::warning::[공시 AI] 앞 답 찾기 실패 {r.get('c')} — 기록만으로 견줌: {str(e)[:80]}")
        got = RD.read(r.get("t"), txt, r.get("n") or names.get(r.get("c")) or "", pool, sigs.get(r.get("c"), []))
        if got.get("sig"):
            sigs.setdefault(r.get("c"), []).append(got["sig"])
        d = r["d"]
        row = {"date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "source": "dart", "id": f"kr/{no}", "code": r.get("c"), "title": r.get("t"), **got}
        if row.get("dir") == RD.HOLD:   # 부인 · 미확정 답변 — 다시 볼 날(재공시 예정일)을 같이 적어 뒤 공시와 잇는다
            row["hold_until"] = RD.hold_due(RD.body_of(txt), row["date"])
        before = prev.get((row["code"], row.get("case_no")))
        if before and row.get("dir") and before["dir"] != row["dir"] and "정정" in (row["title"] or ""):
            row["conflict"] = before["id"]
        if row.get("case_no") and row.get("dir"):
            prev[(row["code"], row["case_no"])] = row
        rows.append(row)
    c = {k: sum(1 for x in rows if x.get("check") == k) for k in ("통과", "버림", "갈림", "읽지 못함")}
    other = sum(1 for x in rows if x.get("conflict"))
    print(f"[공시 AI] 자유 문장 {len(rows)} · 통과 {c['통과']}(유보 {sum(1 for x in rows if x.get('dir') == RD.HOLD)}) · 버림 {c['버림']} · 갈림 {c['갈림']} · 읽지 못함 {c['읽지 못함']} · 앞 답과 다름 {other}")
    wait = c["버림"] + c["갈림"] + c["읽지 못함"] + other
    if wait:
        print(f"::warning::[공시 AI] 점검 대기 {wait}건 — 버림 {c['버림']} · 갈림 {c['갈림']} · 읽지 못함 {c['읽지 못함']} · 앞 답과 다름 {other}")
    return rows, fail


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
    dirs, frees = {}, {}
    for w in windows:
        for rows in [*(w.get("days") or {}).values(), *(w.get("stake_days") or {}).values()]:   # stake = 임원 · 대주주 지분 공시
            for r in rows or []:
                t = str(r.get("t", "")).replace(" ", "")
                if r.get("no") and READS.search(t) and MM.kr_title_dir(r.get("t"))[1].startswith(("원문", "예상 대비", "방향 모름")):
                    dirs[r["no"]] = r
                elif r.get("no") and RD.is_free(t):
                    frees[r["no"]] = r
    have_c, have_o, have_d = _have(rec, "contracts/kr"), _have(rec, "offers/kr"), _have(rec, "disclosure_docs/kr")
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
    rows_d = []
    for no, r in sorted(dirs.items()):
        if f"kr/{no}" in have_d:
            continue
        try:
            if re.match(r"\s*\[첨부(?:정정|추가)\]", str(r.get("t", ""))):   # 첨부만 고친 정정 — 원문 본문이 없음(DART 가 zip 을 안 줌)
                dr, how, facts = None, "정정:첨부 서류만(새 재료 아님)", {}
            else:
                dr, how, facts = MM.kr_doc_dir(r.get("t"), text_of(key, no))
        except Exception:  # noqa: BLE001
            fail += 1
            continue
        d = r["d"]
        rows_d.append({"date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "source": "dart", "id": f"kr/{no}", "code": r.get("c"), "title": r.get("t"),
                       "dir": dr, "how": how, **facts})
    rows_f, fail_f = free_rows(rec, frees, key, have_d)
    fail += fail_f
    n = (DR.append_new(rec, "contracts/kr", rows_c) + DR.append_new(rec, "offers/kr", rows_o)
         + DR.append_new(rec, "disclosure_docs/kr", rows_d + rows_f))
    print(f"[공시 원문] 공급계약 {len(rows_c)} · 증권신고서 · 투자설명서 {len(rows_o)} · 방향 칸 {len(rows_d)} · 자유 문장 {len(rows_f)} · 실패 {fail} · 새로 적음 {n}")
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
