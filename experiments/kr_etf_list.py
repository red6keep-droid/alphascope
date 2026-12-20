"""한국 ETF 전체 목록 — 운용사 여섯(KODEX 삼성 · TIGER 미래에셋 · ACE 한국투자 · PLUS 한화 · SOL 신한 · RISE KB)의 공개 상품 목록에서 받는다.

    python experiments/kr_etf_list.py --out /tmp/kr_etfs.json      # 받아서 저장(2초 간격)

출처 · 예의 = stock-etf/kr_holdings.py 와 같다(운용사 공개 페이지만, 네이버 · KRX · 공공데이터 증권상품시세 X).
목록 엔드포인트(페이지 JS 에서 찾은 것):
  삼성      GET  /api/v1/kodex/product.do?ordrColm=NAV&ordrSort=DESC&pageNo=N    (20개씩, nav = 순자산 억원, listD, typeLnm · typeNm)
  ACE       GET  papi.aceetf.co.kr/api/funds?page=1&size=200                     (nastAmt 원, lstdDt, badge)
  미래에셋  POST /tigeretf/ko/product/search/list.ajax  listCnt=1000              (HTML — data-ksd-fund, 분류 · 순자산(억원) · 상장일)
  PLUS      POST www.plusetf.co.kr/api/v1/product/find/list  {page}              (10개씩, navPrice = 순자산 원, price = 기준가, wkdate)
            상장일은 목록에 없어 상품 페이지 /product/detail?n=<id> `상장일` — 국내 업종 · 테마만, 한 번 받아 meta 에 둔다
  SOL       POST www.soletf.com/api/common/searchByEtfNameOrFilter  viewCount=300 (한 번에 전부, TOT_ASSET 원 · FUND_PRI · WORK_DT · LIST_DT)
  RISE      kbam.co.kr(옛 riseetf.co.kr) — robots.txt 가 /api/ · /search 를 막아 **API 는 쓰지 않는다**. 사이트맵(sitemap.xml)의
            /products/<번호> → 상품 페이지 안 데이터(basic_info.net_asset_total 원 · base_dt · listing_dt, price.nav.close).
            분류를 모르는 새 번호만 한 번 열어 meta 에 두고, 날마다는 국내 업종 · 테마 상품 페이지만 연다.
robots.txt(12-01 확인): PLUS `Allow: /` · SOL `Allow:/` · kbam `Disallow: /api/ /auth/ /search …`(상품 페이지 · 사이트맵은 허용).
한 줄 = {code, name, brand, aum_eok, since, tags}. AI 0.
"""

import argparse
import html as html_lib
import json
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "stock-etf"))
import kr_holdings as K  # noqa: E402


def _ymd(s):
    s = re.sub(r"\D", "", str(s or ""))
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}" if len(s) >= 8 else None


def samsung():
    """삼성 KODEX ETF 목록을 페이지를 넘겨 받아 공용 형식 줄 목록으로 돌려준다."""
    out, page = [], 1
    while True:
        rows = K._get(f"{K.SAMSUNG}/api/v1/kodex/product.do",
                      params={"ordrColm": "NAV", "ordrSort": "DESC", "pageNo": page},
                      referer=f"{K.SAMSUNG}/etf/product/list.do")
        if not rows:
            break
        for r in rows:
            nav = K._num(r.get("nav"))
            out.append({"code": r.get("stkTicker"), "name": r.get("fNm"), "brand": "KODEX",
                        "aum_eok": round(nav) if nav is not None else None, "since": _ymd(r.get("listD")),
                        "nav": K._num(r.get("basp")), "as_of": _ymd(r.get("gijunYMD")),
                        "tags": [x for x in (r.get("typeLnm"), r.get("typeNm")) if x]})
        total = int(rows[0].get("totalCnt") or 0)
        if page * 20 >= total or page > 40:
            break
        page += 1
    return out


def ace():
    """ACE ETF 목록을 한 번에 500개까지 받아 공용 형식 줄 목록으로 돌려준다."""
    h = {"referer": K.ACE_WEB + "/", "origin": K.ACE_WEB}
    d = K._get(f"{K.ACE_API}/api/funds", params={"page": 1, "size": 500}, **h)
    out = []
    for r in d.get("data") or []:
        b = r.get("badge") or {}
        out.append({"code": (b.get("stockCode") or (r.get("stockCd") or "")[3:9]), "name": r.get("fundNm"), "brand": "ACE",
                     "aum_eok": round(r["nastAmt"] / 1e8) if r.get("nastAmt") else None, "since": _ymd(r.get("lstdDt")),
                     "aum_krw": int(r["nastAmt"]) if r.get("nastAmt") else None, "nav": K._num(r.get("stpr")), "as_of": _ymd(r.get("stdDt")),
                     "tags": [r.get("fundTypeNm")] + (b.get("regionTypeNames") or []) + (b.get("themeTypeNames") or [])})
    return out


def mirae(session=None):
    """session = 집 IP 세션(home_ip.session) — GitHub 실행기 주소는 403. 목록에 기준일이 없고, 기준가는 장중엔 실시간 추정값(iNAV,
    상세 페이지 `10~20분 지연`)이라 기록에는 순자산만 쓴다."""
    r = (session or K._s).post(f"{K.MIRAE}/ko/product/search/list.ajax",
                  data={"pdfNameYn": "N", "pageIndex": 1, "firstIndex": 0, "listCnt": 1000, "periodType": "short",
                        "listType": "table", "cateNameYn": "N", "q": ""},
                  headers={"Referer": f"{K.MIRAE}/ko/product/search/list.do"}, timeout=K.TIMEOUT)
    r.raise_for_status()
    out = []
    for chunk in r.text.split('class="c-data-row"')[1:]:
        m = re.search(r'data-ksd-fund="(KR7\w{6})', chunk)
        if not m:
            continue
        cats = [html_lib.unescape(x).strip() for x in re.findall(r'<span class="each">(.*?)</span>', chunk)]
        name = re.search(r'data-ksd-fund-nm="([^"]+)"', chunk)
        t = K._text(chunk)
        aum = re.search(r"순자산 \(억원\) ([\d,]+)", t)
        since = re.search(r"상장일 (\d{4}\.\d{2}\.\d{2})", t)
        nav = re.search(r"기준가 \(원\) ([\d,.]+)원", t)
        out.append({"code": m.group(1)[3:9], "name": html_lib.unescape(name.group(1)) if name else None, "brand": "TIGER",
                    "aum_eok": int(aum.group(1).replace(",", "")) if aum else None,
                    "since": since.group(1).replace(".", "-") if since else None, "tags": cats,
                    "nav_live": K._num(nav.group(1)) if nav else None})
    return out


# ── 국내 업종 · 테마 ETF 거르기 · 분야마다 대표 하나 고르기 (사람이 건마다 고르지 않는다 — 자동화 원칙) ──

_ABROAD = re.compile(r"미국|글로벌|차이나|중국|일본|인도|베트남|유럽|S&P|나스닥|필라델피아|대만|홍콩|항셍|선진|신흥|월드|독일|브라질|"
                     r"멕시코|인도네시아|아시아|라틴|유로|빅테크|테슬라|엔비디아|애플|구글|아마존|TSMC|팔란티어|버크셔|니케이|토픽스")
# 분야 기준이 흔들리거나 '분야 가격'이 아닌 것: 배율 · 옵션 · 선물 · 합성 · 운용역 재량(액티브) · 그룹 · 배당 · 시장 전체 · 팩터
_NOT_SECTOR = re.compile(r"레버리지|인버스|커버드콜|프리미엄|2X|선물|합성|액티브|그룹|배당|밸류|우선주|200 |^.{0,8}200$|코스피|코스닥|KRX300|"
                         r"MSCI|KTOP|TOP5Plus|Top10동일|코리아TOP10|200TR|우량|가치주|성장주|모멘텀|로우볼|최소변동|멀티팩터|퀄리티|ESG|롱|숏|"
                         r"리츠|부동산|TDF|채권|혼합|금리|KOFR|저변동|200Top|주도업종", re.I)


def domestic_sector(r):
    """국내 주식 업종 · 테마 ETF 인가 — 매일 기록할 범위(대표로 뽑히지 않은 것도 기록한다: 지난 좌수는 다시 못 받는다)."""
    t, n = r.get("tags") or [], r.get("name") or ""
    if r["brand"] == "KODEX":
        ok = t[:1] == ["국내주식"] and (t[1:2] in (["섹터"], ["테마"]))
    elif r["brand"] == "ACE":
        ok = t[:2] == ["주식", "국내"]
    elif r["brand"] == "PLUS":
        ok = "국내" in t
    elif r["brand"] == "SOL":
        ok = "국내주식" in t
    elif r["brand"] == "RISE":
        ok = t[:1] == ["국내주식"] and (t[1:2] in (["섹터"], ["테마"]))
    else:
        ok = t[:1] == ["주식"] and not _ABROAD.search(n)
    return ok and not _NOT_SECTOR.search(n) and not _ABROAD.search(n)


# 분야 → (이름에 있어야 할 말, 빼는 말). 전망 시나리오 한국 분야(industries.json) + 독자가 찾는 분야(방산 · 철강 · 소프트웨어 …)
SECTORS = [
    ("반도체", r"반도체", r"장비|공정|소부장|한중|전략산업|테크"),
    ("반도체 장비", r"반도체.*(장비|공정|소부장)", None),
    ("2차전지", r"2차전지", r"핵심소재|전고체"),
    ("자동차", r"자동차", None),
    ("은행", r"은행", None),
    ("증권", r"증권", None),
    ("보험", r"보험", None),
    ("에너지화학 · 석유화학", r"에너지화학", None),
    ("철강", r"철강", None),
    ("건설", r"건설", None),
    ("조선", r"조선", None),
    ("방산", r"방산", r"소부장"),
    ("우주항공", r"우주항공", None),
    ("신재생 · 태양광", r"신재생|태양광", None),
    ("원전 · 발전설비", r"원자력|원전|SMR", None),
    ("전력기기", r"전력", None),
    ("로봇", r"로봇|휴머노이드", None),
    ("바이오", r"바이오", r"BBIG"),
    ("헬스케어", r"헬스케어", None),
    ("의료기기", r"의료기기", None),
    ("화장품", r"화장품", None),
    ("게임", r"게임", None),
    ("엔터 · 콘텐츠", r"KPOP|엔터|미디어컨텐츠|K콘텐츠|웹툰", None),
    ("소프트웨어 · 인터넷", r"소프트웨어|인터넷", None),
    ("IT", r"(^| )IT$", None),
    ("운송", r"운송", None),
    ("여행레저", r"여행", None),
    ("필수소비재", r"필수소비재", None),
    ("경기소비재", r"경기소비재", None),
    ("기계장비", r"기계장비", None),
    ("지주회사", r"지주회사", None),
]
MIN_YEARS = 1.0   # 상장 1년 이상 먼저(지난 기록으로 '10번 중 몇 번'을 셀 기간) — 없으면 짧은 것 중 큰 것


def pick(rows, today=None):
    """[(분야, 고른 것 | None, 후보 순자산 순)] — 같은 분야면 상장 1년 이상 먼저, 그 안에서 순자산 큰 것."""
    import datetime
    today = today or datetime.date.today()
    pool = [r for r in rows if domestic_sector(r)]
    out = []
    for name, inc, exc in SECTORS:
        c = [r for r in pool if re.search(inc, r["name"]) and not (exc and re.search(exc, r["name"]))]
        for r in c:
            r["years"] = round((today - datetime.date.fromisoformat(r["since"])).days / 365.25, 1) if r.get("since") else 0
        c.sort(key=lambda r: (r["years"] < MIN_YEARS, -(r["aum_eok"] or 0)))
        out.append((name, c[0] if c else None, c))
    return out


PLUS = "https://www.plusetf.co.kr"
SOL = "https://www.soletf.com"
RISE = "https://kbam.co.kr"


def plus(meta=None):
    """meta["plus_since"] = {코드: 상장일} — 없는 국내 업종 · 테마만 상품 페이지 1번씩."""
    out, page = [], 0
    while page < 30:
        _wait()
        r = K._s.post(f"{PLUS}/api/v1/product/find/list", json={"searchSortTy": None, "searchSort": "DESC", "page": page,
                      "searchAnnuityOptionTy": None, "searchWord": ""},
                      headers={"Referer": f"{PLUS}/product/find", "Accept": "application/json"}, timeout=K.TIMEOUT)
        K._last[0] = __import__("time").monotonic()
        r.raise_for_status()
        d = r.json()
        for x in d.get("content") or []:
            out.append({"code": x.get("nameCode"), "name": x.get("displayName"), "brand": "PLUS", "id": x.get("id"),
                        "aum_eok": round(x["navPrice"] / 1e8) if x.get("navPrice") else None,
                        "aum_krw": int(x["navPrice"]) if x.get("navPrice") else None, "nav": x.get("price"),
                        "as_of": _ymd(x.get("wkdate")), "since": None, "tags": (x.get("optionList") or []) + [x.get("fundType") or ""]})
        if d.get("last") or not d.get("content"):
            break
        page += 1
    if meta is not None:
        since = meta.setdefault("plus_since", {})
        for r in out:
            if r["code"] in since:
                r["since"] = since[r["code"]]
            elif domestic_sector(r) and r.get("id"):
                try:
                    t = K._text(K._get(f"{PLUS}/product/detail", params={"n": r["id"]}, as_json=False))
                    m = re.search(r"상장일 (\d{4})\.(\d{2})\.(\d{2})", t)
                    if m:
                        r["since"] = since[r["code"]] = "-".join(m.groups())
                except Exception as e:  # noqa: BLE001
                    print(f"[etf-list] PLUS {r['code']} 상장일 실패: {str(e)[:80]}")
    return out


def sol():
    """SOL ETF 목록을 받아 코드가 있는 것만 공용 형식 줄 목록으로 돌려준다."""
    _wait()
    r = K._s.post(f"{SOL}/api/common/searchByEtfNameOrFilter", data={"viewCount": 300},
                  headers={"Referer": f"{SOL}/ko/fund", "Accept": "application/json"}, timeout=K.TIMEOUT)
    K._last[0] = __import__("time").monotonic()
    r.raise_for_status()
    out = []
    for x in r.json().get("items") or []:
        if not x.get("ETF_CD6"):
            continue
        aum = x.get("TOT_ASSET") or None
        out.append({"code": x["ETF_CD6"], "name": re.sub(r"\s+", " ", x.get("Name") or "").strip(), "brand": "SOL",
                    "aum_eok": round(aum / 1e8) if aum else None, "aum_krw": int(aum) if aum else None,
                    "nav": K._num(x.get("FUND_PRI")), "as_of": _ymd(x.get("WORK_DT")), "since": _ymd(x.get("LIST_DT")),
                    "tags": (x.get("assetNameList") or []) + (x.get("themeNameList") or [])})
    return out


def _rise_page(fid):
    """상품 페이지 안 데이터 → 한 줄. 페이지 속 JSON 은 \\" 로 감싸여 있다."""
    t = K._get(f"{RISE}/products/{fid}", as_json=False).replace('\\"', '"')
    h = re.search(r'"initialHeader":\{"fund_cd":"(\w+)","name":"([^"]+)","krx_cd":"(\w+)","category1":(?:"([^"]*)"|null),"category2":(?:"([^"]*)"|null)', t)
    if not h:
        raise ValueError("상품 데이터 없음")
    b = re.search(r'"basic_info":\{"base_dt":"(\d+)","net_asset_total":([\d.]+).*?"listing_dt":"(\d{4}-\d{2}-\d{2})', t)
    nav = re.search(r'"nav":\{"close":([\d.]+)', t)
    aum = float(b.group(2)) if b else None
    name = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), h.group(2))   # 페이지 속 & = &
    return {"code": h.group(3), "name": name, "brand": "RISE", "id": h.group(1),
            "aum_eok": round(aum / 1e8) if aum else None, "aum_krw": int(aum) if aum else None,
            "nav": float(nav.group(1)) if nav else None, "as_of": _ymd(b.group(1)) if b else None,
            "since": b.group(3) if b else None, "tags": [h.group(4) or "", h.group(5) or ""]}


def rise(meta, max_new=150):
    """meta["rise"] = {상품 번호: {code, name, tags, since}}. 새 번호만 한 번 열어 분류를 알아 두고, 국내 업종 · 테마만 날마다 연다.
    사이트맵에 없는(내려간) 번호는 meta 에서 지운다."""
    known = meta.setdefault("rise", {})
    sm = K._get(f"{RISE}/sitemap.xml", as_json=False)
    ids = sorted(set(re.findall(r"<loc>https://kbam\.co\.kr/products/(\w+)</loc>", sm)))   # 번호에 영숫자도 있다(44I0)
    if not ids:
        raise ValueError("사이트맵에 상품 번호 없음")
    for k in [k for k in known if k not in ids]:
        known.pop(k)
    out, opened = [], set()
    for fid in [i for i in ids if i not in known][:max_new]:
        try:
            r = _rise_page(fid)
        except Exception as e:  # noqa: BLE001
            print(f"[etf-list] RISE {fid} 실패: {str(e)[:80]}")
            continue
        known[fid] = {k: r[k] for k in ("code", "name", "tags", "since")}
        opened.add(fid)
        if domestic_sector(r):
            out.append(r)
    for fid, m in known.items():
        if fid in opened or not domestic_sector(dict(m, brand="RISE")):
            continue
        try:
            out.append(_rise_page(fid))
        except Exception as e:  # noqa: BLE001
            print(f"[etf-list] RISE {fid} {m['name']} 실패: {str(e)[:80]}")
    return out


def _wait():
    import time
    w = K._last[0] + K.GAP - time.monotonic()
    if w > 0:
        time.sleep(w)


def fetch_all():
    """운용사 여섯 곳의 ETF 목록을 차례로 받아 (전체 줄, 실패 목록)을 돌려준다. 실패한 곳은 기록만 남긴다."""
    rows, fails = [], []
    meta = {}
    for name, fn in (("삼성", samsung), ("ACE", ace), ("미래에셋", mirae), ("PLUS", lambda: plus(meta)), ("SOL", sol), ("RISE", lambda: rise(meta))):
        try:
            got = fn()
            print(f"[etf-list] {name} {len(got)}개")
            rows += got
        except Exception as e:  # noqa: BLE001
            fails.append(f"{name} {str(e)[:80]}")
            print(f"[etf-list] {name} 실패: {str(e)[:120]}")
    return rows, fails


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows, fails = fetch_all()
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=0)
    print(f"[etf-list] {len(rows)}개 → {a.out}" + (f" (실패: {fails})" if fails else ""))
