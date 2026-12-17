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
  ※ PLUS · RISE 는 12-03 부터 집 IP 실행(home-ip.yml 14:30)이 받아 둔 kr_etf_lists.json 만 읽는다(GitHub 주소 연결 시간 초과).
  PLUS 한화    상품 목록 9쪽(10개씩) — 순자산 원 · 기준가 · 기준일. 상장일은 상품 페이지(새 국내 업종 · 테마만 한 번)
  SOL 신한     상품 목록 1번 — 순자산 원 · 기준가 · 기준일 · 상장일
  RISE KB      kbam.co.kr 사이트맵 1번 + 국내 업종 · 테마 상품 페이지(약 17) — robots 가 /api/ 를 막아 페이지 속 데이터만. 순자산 원 · 기준가 · 기준일
               PLUS 상장일 · RISE 번호 → 분류는 {state}/kr_etf_meta.json 에 두고 새 것만 받는다(없으면 저장소의 kr_etf_meta.json 부터)
  미래에셋 TIGER 상품 목록 1번 — 집 IP 실행(home-ip.yml 14:30)이 받아 둔 파일만 읽는다(GitHub 주소 403). 순자산 억원. **기준일이 목록에 없고
               기준가는 장중 추정값(iNAV)** → 기준가 · 좌수는 비우고 순자산 · 받은 시각만. 순자산이 어느 날 값인지는 첫 며칠 기록을
               삼성 · ACE(기준일 있음)와 견줘 정한다(인수인계 문서 0절).
예비 사슬(12-01): 운용사 → 네이버(같은 단계, ETF 마다 1요청, 전날 순자산 억 · 전날 기준가)
  → 한국투자증권(잡 끝 집 IP 단계, 그래도 빈 ETF 만, 토큰 1번 = 폰 알림 1번 · 상장좌수 정확). 명단 = meta["universe"](운용사 목록이 통째로
  실패해도 어느 ETF 가 비었는지 안다). fund.src = 어디서 받았나. 셋 다 못 받으면 fund 를 비운다 — **전날 값을 복사하지 않는다**.
  → 공공데이터(금융위 증권상품시세 _V2, 그날 1~3요청으로 전 ETF) — 네이버 뒤 · 한국투자증권 앞(VPN · 알림 없음).
지난 값(12-01 밤 추가): 공공데이터가 2020-01 부터 날짜별 순자산(원) · 기준가를 준다 → records/kr_flows_hist(date = 기준일),
  ETF 마다 한 번(meta["hist_done"], 한 실행 60개 상한 — 새 ETF 도 자동) + 매일 최근 기준일 한 줄씩 이어 붙임.
  공공누리 4유형 추정 → 비공개 기록에만(운영지침 D4-15-1), 화면에 낼 땐 따로 결정.
기준가 날짜: 삼성 · 미래에셋 목록의 기준가는 그날 값, 순자산은 전날 값 → 그 둘은 nav_live 로만 두고 좌수는 비운다.
  좌수 = 오늘 줄 순자산 ÷ 전날 줄 nav_live (읽는 쪽). ACE · PLUS · SOL · RISE 는 같은 날 짝(좌수가 정수로 떨어짐).

쓰는 곳: record_store `kr_flows` 월별 파일 — {state}/records/kr_flows/{YYYY-MM}.jsonl, 한 줄 = 한 ETF 의 하루, id = krflow/<코드>.
    fund   aum(원) · aum_step(1e8 = 억 단위 반올림 | 1 = 원 단위) · nav(기준가) · units(aum ÷ nav, 기준가가 있을 때) · as_of(운용사 기준일) · got(받은 시각)
좌수 변화로 순유입 ≈ (오늘 units − 어제 units) × 오늘 nav 는 읽는 쪽이 계산한다(record_store 원칙 — 기록은 그날 알 수 있던 것만).
"""

import argparse
import datetime
import json
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import kr_etf_list as L  # noqa: E402
import record_store  # noqa: E402

KST = datetime.timezone(datetime.timedelta(hours=9))
KIND = "kr_flows"
FEED_NAME = "한국 업종 · 테마 ETF 순자산 (운용사)"


def _last_session():
    """오늘이 한국 장날이면 오늘, 주말 · 휴장일이면 그 전 마지막 장날 — 집 IP 실행(평일 14:30)이 받았어야 할 날."""
    import market_calendar as MCAL
    return MCAL.on_or_before("kr", datetime.datetime.now(KST).date().isoformat())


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
    today = _last_session()
    if not got.startswith(today):   # 마지막 장날 14:30 에 못 받았으면 지난 파일을 그날 값으로 쓰지 않는다
        return [], None, f"미래에셋 집 IP 목록이 마지막 장날({today}) 것 아님({got[:10] or '없음'})"
    return d.get("rows") or [], got, ""


HOME_BRANDS = ("PLUS", "RISE")   # 12-02 · 12-03 GitHub 실행기에서 이틀 연속 ConnectTimeout → 12-03 부터 집 IP 실행(home-ip.yml)으로


def _home_lists(mirae_path):
    """집 IP 실행이 받아 둔 PLUS · RISE 목록 {운용사: (rows, 받은 시각, 오류)}. GitHub 이 아니고 파일도 안 주면 None(직접 받는다).
    파일 = 미래에셋 목록과 같은 폴더의 kr_etf_lists.json."""
    on_gh = os.environ.get("GITHUB_ACTIONS") == "true"
    if not on_gh and not mirae_path:
        return None
    path = os.path.join(os.path.dirname(mirae_path or ""), "kr_etf_lists.json")
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError, TypeError):
        d = {}
    today = _last_session()
    out = {}
    for b in HOME_BRANDS:
        x = d.get(b) or {}
        got = x.get("got") or ""
        if not got.startswith(today):   # 마지막 장날 14:30 에 못 받았으면 지난 것을 그날 값으로 쓰지 않는다 → 네이버 예비로
            out[b] = ([], None, f"{b} 집 IP 목록이 마지막 장날({today}) 것 아님({got[:10] or '없음'})")
        else:
            out[b] = (x.get("rows") or [], got, "")
    return out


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
    """운용사 → (빈 ETF) 네이버. 그래도 빈 ETF 는 need 로 돌려준다 → 잡 끝 한국투자증권(--kis-fill)."""
    now = datetime.datetime.now(KST)
    lists, fails, ok_brands = [], [], set()
    meta = {} if meta is None else meta
    home = _home_lists(mirae_path)
    for name, brand, fn in (("삼성", "KODEX", L.samsung), ("ACE", "ACE", L.ace), ("PLUS", "PLUS", lambda: L.plus(meta)),
                            ("SOL", "SOL", L.sol), ("RISE", "RISE", lambda: L.rise(meta))):
        if home is not None and brand in HOME_BRANDS:   # GitHub 주소로는 연결 시간 초과 — 집 IP 14:30 이 받아 둔 것만
            rows, got, err = home.get(brand) or ([], None, f"{name} 집 IP 목록 없음")
            if err:
                fails.append(err)
                print(f"[kr-flow] {err}")
            else:
                lists += [dict(r, got=got) for r in rows]
                ok_brands.add(brand)
            continue
        try:
            got = now.isoformat(timespec="minutes")
            lists += [dict(r, got=got) for r in fn()]
            ok_brands.add(brand)
        except Exception as e:  # noqa: BLE001
            fails.append(f"{name} {type(e).__name__}")   # 시간 초과 · 연결 거부 · 403 이 갈리게 — 앞 60자는 주소만 나왔다
            print(f"[kr-flow] {name} 목록 실패: {type(e).__name__} {str(e)[-200:]}")
    m_rows, m_got, m_err = _mirae_rows(mirae_path)
    if m_err:
        fails.append(m_err)
        print(f"[kr-flow] {m_err}")
    else:
        ok_brands.add("TIGER")
    lists += [dict(r, got=m_got) for r in m_rows]

    today = now.date().isoformat()
    by_code = {}
    for r in lists:
        if not L.domestic_sector(r):
            continue
        aum = r.get("aum_krw") or (r["aum_eok"] * 10**8 if r.get("aum_eok") is not None else None)
        if r["brand"] in ("TIGER", "KODEX"):
            # 미래에셋 · 삼성 목록의 기준가는 그날(장중이면 추정) 값인데 순자산은 전날 값 — 나누면 좌수가 틀린다(12-01 한국투자증권
            # 상장좌수로 확인: KODEX 반도체 순자산 ÷ 전날 기준가 = 41,975,000 딱 맞음, ÷ 그날 기준가 = 41,708,508). 기준가는 nav_live 로만.
            nav, live = None, (r.get("nav_live") if r["brand"] == "TIGER" else r.get("nav"))
        else:
            nav, live = r.get("nav"), None
        fund = {"src": r["brand"], "aum": aum, "aum_step": 1 if r.get("aum_krw") else 10**8, "nav": nav,
                "units": round(aum / nav) if aum and nav else None, "as_of": None if r["brand"] == "TIGER" else r.get("as_of"),
                "got": r.get("got")}
        if live:
            fund["nav_live"] = live
        by_code[r["code"]] = {"date": today, "source": "kr", "id": f"krflow/{r['code']}", "target": r["code"], "name": r["name"],
                              "brand": r["brand"], "since": r.get("since"), "fund": fund if aum else None}

    # 명단 = 지난 실행까지 본 국내 업종 · 테마 ETF. 목록을 받은 운용사는 오늘 것으로 바꾸고(내려간 것은 지움), 못 받은 운용사는 지난 명단 그대로
    uni = meta.setdefault("universe", {})
    # 못 받은 운용사의 ETF 가 지난 명단에도 없으면(첫 실행부터 그 운용사가 실패) 저장소 씨앗 명단에서 가져온다 — 예비 사슬이 빈 ETF 로 알게
    for c, u in (_load_meta(None).get("universe") or {}).items():
        if u.get("brand") not in ok_brands and c not in uni:
            uni[c] = u
    for c in [c for c, u in uni.items() if u.get("brand") in ok_brands and c not in by_code]:
        uni.pop(c)
    for c, row in by_code.items():
        uni[c] = {"name": row["name"], "brand": row["brand"], "since": row.get("since")}
    for c, u in uni.items():
        if c not in by_code:
            by_code[c] = {"date": today, "source": "kr", "id": f"krflow/{c}", "target": c, "name": u["name"], "brand": u["brand"],
                          "since": u.get("since"), "fund": None}

    empty = [c for c, row in by_code.items() if not row["fund"]]
    for c in empty:
        f = naver_fund(c)
        if f:
            by_code[c]["fund"] = f
    after_naver = [c for c in empty if not by_code[c]["fund"]]
    fsc = {}
    try:
        fsc = fsc_latest()   # 매일 1~3요청 — 예비 겸 지난 값 이어 붙이기(main)
    except Exception as e:  # noqa: BLE001
        fails.append(f"공공데이터 {str(e)[:60]}")
        print(f"[kr-flow] 공공데이터 실패: {str(e)[:100]}")
    for c in after_naver:
        if fsc.get(c):
            by_code[c]["fund"] = dict(fsc[c], got=now.isoformat(timespec="minutes"))
    need = {c: by_code[c]["name"] for c in empty if not by_code[c]["fund"]}
    if empty:
        print(f"[kr-flow] 운용사에서 빈 {len(empty)}개 → 네이버 {len(empty) - len(after_naver)} · 공공데이터 {len(after_naver) - len(need)}개 채움 · "
              f"남은 {len(need)}개(한국투자증권으로)")

    rows = list(by_code.values())
    reps = {p["code"]: name for name, p, _ in L.pick([dict(uni[r["target"]], code=r["target"], aum_eok=round(((r["fund"] or {}).get("aum") or 0) / 1e8),
                                                            tags=_tags_ok(r)) for r in rows]) if p}
    for r in rows:
        if r["target"] in reps:
            r["sector"] = reps[r["target"]]
    return rows, fails, need, fsc


def _tags_ok(r):
    """pick 이 다시 거르지 않게 — 여기 줄은 이미 국내 업종 · 테마로 걸러진 것."""
    return {"KODEX": ["국내주식", "섹터"], "ACE": ["주식", "국내"], "PLUS": ["국내"], "SOL": ["국내주식"],
            "RISE": ["국내주식", "섹터"]}.get(r["brand"], ["주식"])


def _eok(text):
    """'3조 9,433억' · '95.8억'(100억 아래는 소수 한 자리) → 원."""
    t = str(text or "").replace(",", "").replace(" ", "")
    m = re.match(r"^(?:(\d+)조)?(?:([\d.]+)억)?$", t)
    if not m or not any(m.groups()):
        return None
    return int(round((int(m.group(1) or 0) * 10**4 + float(m.group(2) or 0)) * 10**8))


def naver_fund(code):
    """예비 1 — 네이버 종목 정보(etfKeyIndicator): 전날 순자산(억 단위) · 전날 기준가(같은 날 짝). 기준일은 주지 않는다."""
    import time
    import requests
    w = _NAVER_LAST[0] + 2.0 - time.monotonic()
    if w > 0:
        time.sleep(w)
    try:
        r = requests.get(f"https://m.stock.naver.com/api/stock/{code}/integration", headers={"User-Agent": L.K.UA}, timeout=20)
        _NAVER_LAST[0] = time.monotonic()
        k = (r.json() or {}).get("etfKeyIndicator") or {}
        aum, nav = _eok(k.get("totalNav")), L.K._num(k.get("nav"))
        if not aum:
            return None
        return {"src": "naver", "aum": aum, "aum_step": 10**7 if "." in str(k.get("totalNav")) else 10**8, "nav": nav, "units": round(aum / nav) if nav else None,
                "as_of": None, "got": datetime.datetime.now(KST).isoformat(timespec="minutes")}
    except Exception as e:  # noqa: BLE001
        print(f"[kr-flow] 네이버 {code} 실패: {str(e)[:80]}")
        return None


_NAVER_LAST = [0.0]


FSC = "https://apis.data.go.kr/1160100/GetSecuritiesProductInfoService_V2/getETFPriceInfo_V2"   # 옛 주소(service/…, _V2 없음)는 403 — 키 문제 아님
HIST_KIND = "kr_flows_hist"     # 공공데이터 날짜별 — 한 줄 = ETF 하루(date = 기준일), 2020-01 부터
HIST_START = "20200101"
HIST_PER_RUN = 60               # 한 실행에 지난 값 채우기 상한(ETF 수) — 처음 110개는 두 번에 나눠, 새 ETF 는 그다음 실행에 자동으로


def _fsc(**params):
    """금융위원회 증권상품시세(공공데이터, 공공누리 4유형 추정 → 비공개 기록 · 예비에만, 운영지침 D4-15-1). 키 = DATA_GO_KR_API_KEY."""
    import requests
    key = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
    if not key:
        raise RuntimeError("DATA_GO_KR_API_KEY 없음")
    r = requests.get(FSC, params={"serviceKey": key, "resultType": "json", **params}, timeout=120)
    if r.status_code != 200:
        raise RuntimeError(f"공공데이터 {r.status_code} {r.text[:80]}")
    body = r.json()["response"]["body"]
    items = (body.get("items") or {}).get("item") or []
    return items if isinstance(items, list) else [items]


def _fsc_fund(x):
    aum, nav = L.K._num(x.get("nPptTotAmt")), L.K._num(x.get("nav"))
    if not aum:
        return None
    # 좌수 = 순자산 ÷ 기준가 (stLstgCnt 상장좌수는 하루 어긋남 — 12-01 KODEX 반도체 11-30: 42,075,000 vs 41,975,000)
    return {"src": "fsc", "aum": int(aum), "aum_step": 1, "nav": nav, "units": round(aum / nav) if nav else None,
            "as_of": L._ymd(x.get("basDt"))}


def fsc_latest():
    """가장 최근 기준일의 ETF 전부(약 1,200개) — 요청 1~3번(휴장일이면 하루씩 앞으로). {코드: fund}."""
    day = datetime.datetime.now(KST).date()
    for back in range(1, 8):
        d = (day - datetime.timedelta(days=back)).strftime("%Y%m%d")
        items = _fsc(basDt=d, numOfRows=3000)
        if items:
            return {x["srtnCd"]: _fsc_fund(x) for x in items if x.get("srtnCd")}
    return {}


def fsc_backfill(state, meta, codes):
    """아직 안 채운 ETF 만 2020-01 부터 날짜별 순자산 · 기준가 · 좌수 → records/kr_flows_hist. ETF 하나 = 요청 1번(약 1.5초)."""
    done = meta.setdefault("hist_done", {})
    todo = [c for c in codes if c not in done][:HIST_PER_RUN]
    if not todo:
        return 0
    end = datetime.datetime.now(KST).strftime("%Y%m%d")
    rows, got = [], []
    for c in todo:
        try:
            items = [x for x in _fsc(beginBasDt=HIST_START, endBasDt=end, likeSrtnCd=c, numOfRows=5000) if x.get("srtnCd") == c]
        except Exception as e:  # noqa: BLE001
            print(f"[kr-flow] 지난 값 {c} 실패: {str(e)[:80]}")
            continue
        for x in items:
            f = _fsc_fund(x)
            if f:
                rows.append({"date": f["as_of"], "source": "kr", "id": f"krflow/{c}", "aum": f["aum"], "nav": f["nav"], "units": f["units"]})
        done[c] = {"from": min((x["basDt"] for x in items), default=None), "n": len(items)}
        got.append(c)
    n = record_store.append(state, HIST_KIND, rows, monthly=True) if state and rows else 0
    print(f"[kr-flow] 지난 값 채움 ETF {len(got)}개 · {len(rows)}줄 (남은 {len([c for c in codes if c not in done])}개는 다음 실행)")
    return n


def kis_fill(state, need_path):
    """예비 2 — 한국투자증권 ETF 현재가(FHPST02400000)로 남은 ETF 만. 집 IP(VPN)에서만 · 토큰 1번(= 폰 알림 1번).
    상장좌수(lstn_stcn)가 정확한 좌수 · etf_ntas_ttam = 전날 순자산(억) · prdy_last_nav = 전날 기준가."""
    import time
    try:
        with open(need_path, encoding="utf-8") as f:
            need = json.load(f)
    except (OSError, ValueError):
        need = {}
    if not need:
        print("[kr-flow] 한국투자증권 예비 건너뜀(필요 0)")
        return 0
    key, sec = os.environ.get("KIS_APP_KEY", "").strip(), os.environ.get("KIS_APP_SECRET", "").strip()
    sys.path.insert(0, os.path.join(_HERE, "kr-stocks"))
    import home_ip
    import kis_last
    sess = home_ip.session()
    t = kis_last.token(sess, key, sec) if key and sec else None
    if not t:
        print("::warning::[kr-flow] 한국투자증권 토큰 없음 — 빈 칸 그대로")
        return 0
    _, base, tok = t
    hdr = {"content-type": "application/json; charset=utf-8", "authorization": "Bearer " + tok, "appkey": key, "appsecret": sec,
           "tr_id": "FHPST02400000", "custtype": "P"}
    today = datetime.datetime.now(KST).date().isoformat()
    old = {r["id"]: r for r in record_store.read(state, KIND, today[:4]) if r.get("date") == today}
    rows = []
    for code, name in need.items():
        try:
            o = sess.get(base + "/uapi/etfetn/v1/quotations/inquire-price", headers=hdr,
                         params={"fid_cond_mrkt_div_code": "J", "fid_input_iscd": code}, timeout=15).json().get("output") or {}
            units, aum, nav = L.K._num(o.get("lstn_stcn")), L.K._num(o.get("etf_ntas_ttam")), L.K._num(o.get("prdy_last_nav"))
            if not (units or aum):
                raise ValueError("값 없음")
            row = dict(old.get(f"krflow/{code}") or {"date": today, "source": "kr", "id": f"krflow/{code}", "target": code, "name": name})
            row["fund"] = {"src": "kis", "aum": int(aum * 10**8) if aum else None, "aum_step": 10**8, "nav": nav,
                           "units": int(units) if units else None, "as_of": None, "got": datetime.datetime.now(KST).isoformat(timespec="minutes")}
            rows.append(row)
        except Exception as e:  # noqa: BLE001
            print(f"[kr-flow] 한국투자증권 {code} 실패: {str(e)[:80]}")
        time.sleep(kis_last.GAP)
    n = record_store.append(state, KIND, rows, monthly=True) if rows else 0
    print(f"[kr-flow] 한국투자증권 예비 {len(rows)}/{len(need)}개 채움 (값은 파일에만 — 로그엔 종목 수만)")
    return n


def _table(rows):
    for r in sorted(rows, key=lambda r: -((r.get("fund") or {}).get("aum") or 0)):
        f = r.get("fund") or {}
        print(f"{r['target']:7}{r['name'][:22]:24}{(f.get('aum') or 0) / 1e8:>9,.0f}억  기준가 {f.get('nav') or '-':>10}  "
              f"좌수 {f.get('units') or '-':>12}  {f.get('as_of') or '기준일?'}  {r.get('sector') or ''}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", help="record_store 상태 폴더 (정기 실행: experiments/kr-stocks/data)")
    ap.add_argument("--mirae", help="집 IP 실행이 받은 미래에셋 목록 파일 (home-ip/data/mirae_list.json)")
    ap.add_argument("--need-out", help="운용사 · 네이버 둘 다 못 받은 ETF {코드: 이름} — 잡 끝 한국투자증권 단계가 읽는다")
    ap.add_argument("--kis-fill", help="need 파일 — 한국투자증권으로 그 ETF 만 채운다(집 IP 단계에서)")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if a.kis_fill:
        kis_fill(a.state, a.kis_fill)
        return
    meta_path = os.path.join(a.state, "kr_etf_meta.json") if a.state else None
    meta = _load_meta(meta_path)
    rows, fails, need, fsc = build(a.mirae, meta)
    if a.state and not a.dry:
        codes = [r["target"] for r in rows]
        fsc_backfill(a.state, meta, codes)
        hist = [{"date": f["as_of"], "source": "kr", "id": f"krflow/{c}", "aum": f["aum"], "nav": f["nav"], "units": f["units"]}
                for c, f in fsc.items() if f and c in (meta.get("hist_done") or {})]
        if hist:
            record_store.append(a.state, HIST_KIND, hist, monthly=True)
    if meta_path and not a.dry and meta:
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False)
    if a.need_out:
        with open(a.need_out, "w", encoding="utf-8") as f:
            json.dump(need, f, ensure_ascii=False)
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
                by[r["fund"]["src"]] = by.get(r["fund"]["src"], 0) + 1
        full = have > 0 and have == len(rows)   # 운용사 하나가 실패해도 예비(네이버 · 공공데이터)가 다 채우면 알림 없이 운영 현황에만 (12-17)
        src = " · ".join(f"{b} {n}개" for b, n in by.items())
        feed_log.feed(FEED_NAME, ok=full or (not fails and have > 0), label=f"{have}/{len(rows)}개", data_date=as_of, got_new=have > 0, every_days=1,
                      error="" if full else " / ".join(fails)[:200],
                      detail=(f"운용사 실패({' / '.join(fails)}) → 예비로 다 채움 · " if fails and full else "") + src)
    except Exception as ex:  # noqa: BLE001
        print(f"[kr-flow] 주기 자료 기록 실패: {ex}")


if __name__ == "__main__":
    main()
