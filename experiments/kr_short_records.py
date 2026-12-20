"""한국 종목 공매도 — 한국거래소 정보데이터시스템(회원 로그인)에서 받아 그날 기록에 덧붙인다.

    python experiments/kr_short_records.py --rec DIR --codes 005930,000660 [--days 7]
    (collect_quick 이 한국 실행에서 부른다 — 기록 = {rec}/records/short/kr/{연}-{월}.jsonl)

받는 것 (거래일마다 · 시장 = 코스피 · 코스닥, 우리 종목만 거름):
- 공매도 거래(vol) — 그날 공매도 수량 · 금액 · 전체 거래 대비 비중. 거래소는 그날 밤 10시 뒤 낸다 → 다음 실행이 받는다
- 공매도 잔고(bal) — 잔고 수량 · 금액 · 상장 주식 대비 비중. 이틀 늦게 나온다(T+2)
그래서 실행마다 최근 --days 일을 다시 묻고, (날짜, 종목/종류) 처음 본 값만 적는다(day_records.append_new).
- 지수 구성 종목(코스피 200 · 코스닥 150, 재료 지도 A23-1 한국) — 같은 로그인으로, 바뀐 날만 {rec}/records/index/kr

계정 = 환경 변수 KRX_ID · KRX_PW(무료 회원, 2025-12 부터 조회에 로그인 필요). 공개 저장소 실행 로그라
아이디 · 비밀번호 · 쿠키는 어디에도 찍지 않는다. 로그인 실패 · 자료 없음이면 경고 한 줄 뒤 0(다른 수집은 계속).
"""

import argparse
import datetime
import os
import sys
import time

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import day_records as DR  # noqa: E402

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
LOGIN_PAGE = "https://data.krx.co.kr/contents/MDC/COMS/client/MDCCOMS001.cmd"
LOGIN_JSP = "https://data.krx.co.kr/contents/MDC/COMS/client/view/login.jsp?site=mdc"
LOGIN_URL = "https://data.krx.co.kr/contents/MDC/COMS/client/MDCCOMS001D1.cmd"
DATA_URL = "https://data.krx.co.kr/comm/bldAttendant/getJsonData.cmd"
REFERER = "https://data.krx.co.kr/contents/MDC/MDI/outerLoader/index.cmd"
GAP = 0.6   # 호출 사이(초)


def login(sess):
    """KRX 에 KRX_ID · KRX_PW 로 로그인해 세션을 연다. 이미 다른 곳에 로그인돼 있으면 넘겨받는다. 성공하면 True, 아니면 False."""
    uid, pw = os.environ.get("KRX_ID"), os.environ.get("KRX_PW")
    if not (uid and pw):
        print("::warning::[공매도] KRX_ID · KRX_PW 없음 — 건너뜀")
        return False
    try:
        sess.get(LOGIN_PAGE, headers={"User-Agent": UA}, timeout=15)
        sess.get(LOGIN_JSP, headers={"User-Agent": UA, "Referer": LOGIN_PAGE}, timeout=15)
        data = {"mbrNm": "", "telNo": "", "di": "", "certType": "", "mbrId": uid, "pw": pw}
        hdr = {"User-Agent": UA, "Referer": LOGIN_PAGE}
        j = sess.post(LOGIN_URL, data=data, headers=hdr, timeout=15).json()
        if j.get("_error_code") == "CD011":   # 다른 곳에 로그인돼 있음 — 이 세션으로 넘겨받는다
            j = sess.post(LOGIN_URL, data={**data, "skipDup": "Y"}, headers=hdr, timeout=15).json()
        code = j.get("_error_code", "")
    except Exception as e:  # noqa: BLE001
        print(f"::warning::[공매도] 로그인 요청 실패: {type(e).__name__}")
        return False
    if code != "CD001":
        print(f"::warning::[공매도] 로그인 거절(코드 {code or '없음'}) — CD010 = 비밀번호 바꿀 때")
        return False
    return True


def _num(v):
    try:
        s = str(v).replace(",", "").strip()
        return float(s) if s not in ("", "-") else None
    except ValueError:
        return None


def _read(sess, **params):
    r = sess.post(DATA_URL, data=params, headers={"User-Agent": UA, "Referer": REFERER}, timeout=20)
    time.sleep(GAP)
    try:
        return r.json().get("OutBlock_1") or []
    except ValueError:
        return []


def fetch_day(sess, ymd):
    """ymd = YYYYMMDD → {code: {"vol": {...}, "bal": {...}}}"""
    out = {}
    for mkt in ("STK", "KSQ"):
        for r in _read(sess, bld="dbms/MDC/STAT/srt/MDCSTAT30101", trdDd=ymd, mktId=mkt, inqCond="STMFRTSCIFDRFS"):
            v = {"qty": _num(r.get("CVSRTSELL_TRDVOL")), "trd_qty": _num(r.get("ACC_TRDVOL")), "qty_pct": _num(r.get("TRDVOL_WT")),
                 "amt": _num(r.get("CVSRTSELL_TRDVAL")), "trd_amt": _num(r.get("ACC_TRDVAL")), "amt_pct": _num(r.get("TRDVAL_WT"))}
            if r.get("ISU_CD") and any(x is not None for x in v.values()):
                out.setdefault(r["ISU_CD"], {})["vol"] = v
    for tp in (1, 2):
        for r in _read(sess, bld="dbms/MDC/STAT/srt/MDCSTAT30501", trdDd=ymd, mktTpCd=tp):
            v = {"bal_qty": _num(r.get("BAL_QTY")), "list_shrs": _num(r.get("LIST_SHRS")), "bal_amt": _num(r.get("BAL_AMT")),
                 "mktcap": _num(r.get("MKTCAP")), "bal_pct": _num(r.get("BAL_RTO"))}
            if r.get("ISU_CD") and v["bal_qty"] is not None:
                out.setdefault(r["ISU_CD"], {})["bal"] = v
    return out


INDEXES = {"kospi200": ("1", "028"), "kosdaq150": ("2", "203")}   # (indIdx 묶음, indIdx2 지수 번호)


def index_members(sess):
    """최근 거래일의 지수 구성 종목 {이름: [종목 코드]} — 오늘 것이 아직 없으면 하루씩 앞으로(최대 7일)."""
    out = {}
    day = datetime.datetime.now(DR.KST).date()
    for name, (g, t) in INDEXES.items():
        for i in range(8):
            d = day - datetime.timedelta(days=i)
            if d.weekday() >= 5:
                continue
            r = sess.post(DATA_URL, data={"bld": "dbms/MDC/STAT/standard/MDCSTAT00601", "indIdx": g, "indIdx2": t, "trdDd": d.strftime("%Y%m%d")},
                          headers={"User-Agent": UA, "Referer": REFERER}, timeout=20)
            time.sleep(GAP)
            try:
                rows = r.json().get("output") or []
            except ValueError:
                rows = []
            codes = sorted(x["ISU_SRT_CD"] for x in rows if x.get("ISU_SRT_CD"))
            if len(codes) >= 100:   # 덜 읽힌 날은 적지 않는다(가짜 편출 막기)
                out[name] = codes
                break
    return out


def record(rec, codes, days=7):
    """최근 days 일(주말 뺌)을 묻고 우리 종목만 덧붙인다. 쓴 줄 수."""
    codes = {c.split(".")[0] for c in codes if c}
    if not rec or not codes:
        return 0
    sess = requests.Session()
    if not login(sess):
        return 0
    today = datetime.datetime.now(DR.KST).date()
    rows, seen_days = [], []
    for i in range(days, -1, -1):
        d = today - datetime.timedelta(days=i)
        if d.weekday() >= 5:
            continue
        try:
            got = fetch_day(sess, d.strftime("%Y%m%d"))
        except Exception as e:  # noqa: BLE001
            print(f"::warning::[공매도] {d} 받기 실패: {type(e).__name__}")
            continue
        n0 = len(rows)
        for code, kinds in got.items():
            if code in codes:
                for kind, v in kinds.items():
                    rows.append({"date": d.isoformat(), "source": "krx", "id": f"{code}/{kind}", "kind": kind, **v})
        if len(rows) > n0:
            seen_days.append(d.strftime("%m-%d"))
    n = DR.append_new(rec, "short/kr", rows)
    print(f"[공매도] 받은 날 {' '.join(seen_days) or '없음'} · 우리 종목 줄 {len(rows)} · 새로 적음 {n}")
    try:
        mem = index_members(sess)
        print(f"[지수 구성] {' · '.join(f'{k} {len(v)}' for k, v in mem.items()) or '없음'} · 바뀐 것 {DR.append_changed(rec, 'index/kr', mem, 'krx')}줄")
    except Exception as e:  # noqa: BLE001
        print(f"::warning::[지수 구성] 실패: {type(e).__name__}")
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", required=True)
    ap.add_argument("--codes", required=True, help="쉼표 — 005930 또는 005930.KS")
    ap.add_argument("--days", type=int, default=7)
    a = ap.parse_args()
    record(a.rec, a.codes.split(","), a.days)
