"""한국 업종 · 테마 ETF 순자산 · 기준가 — 하루 한 줄 기록 (2026-12-01 시작).

    python experiments/kr_flow_records.py --state experiments/kr-stocks/data      # 정기 실행(한국 종목 kr-stocks.yml, 평일 15:50~)
    python experiments/kr_flow_records.py --dry                                    # 로컬 확인 — 표만 찍고 쓰지 않는다(미래에셋은 직접)

왜 지금: 운용사는 순자산 · 좌수의 지난 값을 주지 않는다(삼성 · 미래에셋 · ACE 목록 · 상품 페이지 12-01 확인) — 쌓기 시작한 날부터만
"ETF 로 실제 들어오고 나간 돈"을 셀 수 있다. 화면 · AI 없음. 기록만 쌓고, 무엇을 독자에게 보일지는 쌓인 뒤 사용자에게 묻는다.
미국 쪽 짝 = flow_records.py(업종 · 세부 업종 ETF, 야후 · SSGA).

범위: kr_etf_list.domestic_sector — 운용사 여섯의 국내 주식 업종 · 테마 ETF 전부(12-01 = 110개, 액티브 제외). 분야 대표로 뽑히지 않은 것도 기록한다
(대표는 순자산 순서가 바뀌면 달라질 수 있고, 지난 값은 다시 못 받는다). 대표면 `sector` 칸에 분야 이름.

받는 것(하루 약 45요청 · 약 2분, 2초 간격 — kr_holdings 예의 규칙):
  삼성 KODEX   상품 목록 13쪽(20개씩) — 순자산 억원(nav) · 기준가(basp) · 기준일(gijunYMD). 억 단위라 100억짜리는 ±0.5% 오차
  ACE          상품 목록 1번 — 순자산 원(nastAmt, 정확) · 기준가(stpr) · 기준일(stdDt)
  PLUS 한화    상품 목록 9쪽(10개씩) — 순자산 원 · 기준가 · 기준일. 상장일은 상품 페이지(새 국내 업종 · 테마만 한 번)
  SOL 신한     상품 목록 1번 — 순자산 원 · 기준가 · 기준일 · 상장일
  RISE KB      kbam.co.kr 사이트맵 1번 + 국내 업종 · 테마 상품 페이지(약 17) — robots 가 /api/ 를 막아 페이지 속 데이터만. 순자산 원 · 기준가 · 기준일
               PLUS 상장일 · RISE 번호 → 분류는 {state}/kr_etf_meta.json 에 두고 새 것만 받는다(없으면 저장소의 kr_etf_meta.json 부터)
  미래에셋 TIGER 상품 목록 1번 — 집 IP 실행(home-ip.yml 14:30)이 받아 둔 파일만 읽는다(GitHub 주소 403). 순자산 억원. **기준일이 목록에 없고
               기준가는 장중 추정값(iNAV)** → 기준가 · 좌수는 비우고 순자산 · 받은 시각만. 순자산이 어느 날 값인지는 첫 며칠 기록을
               삼성 · ACE(기준일 있음)와 견줘 정한다(인수인계 문서 0절).
못 받은 운용사 줄은 fund 를 비운다 — **전날 값을 복사하지 않는다**(복사하면 '돈이 안 움직인 날'로 읽힌다).

쓰는 곳: record_store `kr_flows` 월별 파일 — {state}/records/kr_flows/{YYYY-MM}.jsonl, 한 줄 = 한 ETF 의 하루, id = krflow/<코드>.
    fund   aum(원) · aum_step(1e8 = 억 단위 반올림 | 1 = 원 단위) · nav(기준가) · units(aum ÷ nav, 기준가가 있을 때) · as_of(운용사 기준일) · got(받은 시각)
좌수 변화로 순유입 ≈ (오늘 units − 어제 units) × 오늘 nav 는 읽는 쪽이 계산한다(record_store 원칙 — 기록은 그날 알 수 있던 것만).
"""

import argparse
import datetime
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import kr_etf_list as L  # noqa: E402
import record_store  # noqa: E402

KST = datetime.timezone(datetime.timedelta(hours=9))
KIND = "kr_flows"
FEED_NAME = "한국 업종 · 테마 ETF 순자산 (운용사)"


def _mirae_rows(path):
    """집 IP 실행이 받아 둔 미래에셋 목록 {got, rows}. GitHub 이 아니면 직접 받는다. (rows, 받은 시각 | None, 오류)"""
    on_gh = os.environ.get("GITHUB_ACTIONS") == "true"
    if not on_gh and not path:
        try:
            return L.mirae(), datetime.datetime.now(KST).isoformat(timespec="minutes"), ""
        except Exception as e:  # noqa: BLE001
            return [], None, f"미래에셋 {str(e)[:60]}"
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError, TypeError):
        return [], None, "미래에셋 집 IP 목록 없음"
    got = d.get("got") or ""
    today = datetime.datetime.now(KST).date().isoformat()
    if not got.startswith(today):   # 오늘 14:30 에 못 받았으면 지난 파일을 오늘 값으로 쓰지 않는다
        return [], None, f"미래에셋 집 IP 목록이 오늘 것 아님({got[:10] or '없음'})"
    return d.get("rows") or [], got, ""


META_SEED = os.path.join(_HERE, "kr_etf_meta.json")   # PLUS 상장일 · RISE 상품 번호 → 분류 (12-01 처음 받은 것, 저장소에 둠)


def _load_meta(path):
    for p in (path, META_SEED):
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError, TypeError):
            continue
    return {}


def build(mirae_path=None, meta=None):
    now = datetime.datetime.now(KST)
    lists, fails = [], []
    meta = {} if meta is None else meta
    for name, fn in (("삼성", L.samsung), ("ACE", L.ace), ("PLUS", lambda: L.plus(meta)), ("SOL", L.sol), ("RISE", lambda: L.rise(meta))):
        try:
            got = now.isoformat(timespec="minutes")
            lists += [dict(r, got=got) for r in fn()]
        except Exception as e:  # noqa: BLE001
            fails.append(f"{name} {str(e)[:60]}")
            print(f"[kr-flow] {name} 목록 실패: {str(e)[:120]}")
    m_rows, m_got, m_err = _mirae_rows(mirae_path)
    if m_err:
        fails.append(m_err)
        print(f"[kr-flow] {m_err}")
    lists += [dict(r, got=m_got) for r in m_rows]

    reps = {p["code"]: name for name, p, _ in L.pick(lists) if p}
    today = now.date().isoformat()
    rows = []
    for r in lists:
        if not L.domestic_sector(r):
            continue
        tiger = r["brand"] == "TIGER"
        aum = r.get("aum_krw") or (r["aum_eok"] * 10**8 if r.get("aum_eok") is not None else None)
        nav = None if tiger else r.get("nav")
        fund = {"aum": aum, "aum_step": 1 if r.get("aum_krw") else 10**8, "nav": nav,
                "units": round(aum / nav) if aum and nav else None, "as_of": None if tiger else r.get("as_of"), "got": r.get("got")}
        if tiger and r.get("nav_live"):
            fund["nav_live"] = r["nav_live"]   # 받은 때의 장중 추정 기준가 — 참고로만
        row = {"date": today, "source": "kr", "id": f"krflow/{r['code']}", "target": r["code"], "name": r["name"],
               "brand": r["brand"], "since": r.get("since"), "fund": fund if aum else None}
        if r["code"] in reps:
            row["sector"] = reps[r["code"]]
        rows.append(row)
    return rows, fails


def _table(rows):
    for r in sorted(rows, key=lambda r: -((r.get("fund") or {}).get("aum") or 0)):
        f = r.get("fund") or {}
        print(f"{r['target']:7}{r['name'][:22]:24}{(f.get('aum') or 0) / 1e8:>9,.0f}억  기준가 {f.get('nav') or '-':>10}  "
              f"좌수 {f.get('units') or '-':>12}  {f.get('as_of') or '기준일?'}  {r.get('sector') or ''}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", help="record_store 상태 폴더 (정기 실행: experiments/kr-stocks/data)")
    ap.add_argument("--mirae", help="집 IP 실행이 받은 미래에셋 목록 파일 (home-ip/data/mirae_list.json)")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    meta_path = os.path.join(a.state, "kr_etf_meta.json") if a.state else None
    meta = _load_meta(meta_path)
    rows, fails = build(a.mirae, meta)
    if meta_path and not a.dry and meta:
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False)
    _table(rows)
    have = sum(1 for r in rows if r.get("fund"))
    as_of = max((r["fund"]["as_of"] for r in rows if r.get("fund") and r["fund"].get("as_of")), default="")
    print(f"[kr-flow] {len(rows)}줄 · 순자산 {have}개 · 기준일 {as_of or '-'}" + (f" · 실패: {' / '.join(fails)}" if fails else ""))
    if a.dry or not a.state:
        return
    if rows:
        n = record_store.append(a.state, KIND, rows, monthly=True)
        print(f"[kr-flow] 기록 {n}줄 → {a.state}/records/{KIND}")
    try:
        import feed_log
        by = {}
        for r in rows:
            if r.get("fund"):
                by[r["brand"]] = by.get(r["brand"], 0) + 1
        feed_log.feed(FEED_NAME, ok=not fails and have > 0, label=f"{have}개", data_date=as_of, got_new=have > 0, every_days=1,
                      error=" / ".join(fails)[:200], detail=" · ".join(f"{b} {n}개" for b, n in by.items()))
    except Exception as ex:  # noqa: BLE001
        print(f"[kr-flow] 주기 자료 기록 실패: {ex}")


if __name__ == "__main__":
    main()
