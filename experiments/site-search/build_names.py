"""검색어 미리보기 목록 — 정식 · 간단 종목 전부의 이름 · 티커(코드) · 페이지 주소.

검색 창(search.js)은 처음 열 때 이 파일 하나를 더 읽어, 글자를 칠 때마다 이름 · 티커 · 코드 · 영문 이름으로 찾아 아래에 목록을 띄운다.
값(주가 · 실적)은 넣지 않는다 — 즉답 색인(search/us.json · kr.json)은 정식 종목만 그대로. 간단 종목을 고르면 그 종목 페이지로 간다.
주소: 정식 = 종목 분석 페이지, 간단 = 전용 페이지(shells.json, 발행된 것), 아직 발행 전 = /p/stock.html?s=코드(일반 페이지 — 발행되면 전용 페이지로 넘긴다).
순서 재료 c = 시가총액 억 원(한국 = 간단 실행 cap_rank.json, 정식 · 간단 같은 셈 · 미국 = 종목 목록 us/_lists.json 달러 시가총액 × 원/달러 환율).
상장 거래소 ex = NASDAQ · NYSE · ARCA · AMEX · CBOE · IEX(미국, 나스닥 공개 목록 하루 1번) · KOSPI · KOSDAQ(한국) — 댓글 종목 카드 · 검색 줄의 시장 이름.
AI 0 · 독자 1명당 요청 1번(Cloudflare Pages 정적 파일, 처음 검색 창을 열 때만).

    python experiments/site-search/build_names.py --cache /tmp/qcache --shells /tmp/qd/shells.json --out /tmp/cfp/names.json
"""
import argparse
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [EXP, os.path.join(EXP, "stock-radar"), os.path.join(EXP, "kr-stocks")]
import universe as U  # noqa: E402
import universe_kr as K  # noqa: E402
import etf_universe as E  # noqa: E402

BLOG = "https://www.newfact.app"
try:
    from build_search_index import EXTRA_ALIAS as ALIAS   # noqa: E402
except Exception:  # noqa: BLE001 — 줄임말 없이도 목록은 만든다
    ALIAS = {}


def _load(p, default):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return default


# 상장 거래소 칸 ex — 댓글 종목 카드 · 검색 줄의 `나스닥` · `뉴욕` · `코스피` · `코스닥`.
# 미국 = 나스닥 공개 목록 파일(거래되는 미국 상장 종목 전부 · 무료 · 키 없음)의 Listing Exchange 를 하루 1번 받아 저장값(cache/us_exchange.json)에 둔다.
# 같은 날 다시 부르면(한국 실행 · 페이지 정리 뒤 다시 만들기) 저장값 — 못 받으면 지난 저장값, 그것도 없으면 칸 없이(화면은 `미국`).
NT_URL = "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqtraded.txt"
EX_CODE = {"Q": "NASDAQ", "N": "NYSE", "P": "ARCA", "A": "AMEX", "Z": "CBOE", "V": "IEX"}
KST = datetime.timezone(datetime.timedelta(hours=9))


def parse_nasdaqtraded(text):
    """목록 파일 → {티커(점은 - 로, 우리 표기 BRK-B): 코드}. 시험 종목(Test Issue=Y) · 거래 안 되는 줄은 뺀다."""
    out = {}
    for line in text.splitlines()[1:]:
        p = line.split("|")
        if len(p) > 7 and p[0] == "Y" and p[7] == "N" and p[3] in EX_CODE:
            out[p[1].replace(".", "-")] = EX_CODE[p[3]]
    return out


def us_exchanges(cache, want):
    """want = 우리 미국 티커들 → {티커: 코드}. 저장값엔 want 만 남긴다(약 10KB)."""
    path = os.path.join(cache, "us_exchange.json") if cache else ""
    old = _load(path, {}) if path else {}
    today = datetime.datetime.now(KST).date().isoformat()
    if old.get("day") == today and old.get("ex"):
        return old["ex"]
    try:
        import requests
        r = requests.get(NT_URL, timeout=30, headers={"User-Agent": "AlphaScope-names/0.1"})
        r.raise_for_status()
        allx = parse_nasdaqtraded(r.text)
        if len(allx) < 5000:   # 정상 파일 = 1만 줄 넘음 — 잘린 파일로 저장값을 덮지 않는다
            raise ValueError(f"{len(allx)}줄뿐")
    except Exception as e:  # noqa: BLE001 — 거래소 칸만 지난 값(없으면 빠짐)
        print(f"::warning::[names] 미국 거래소 목록 못 받음 — 저장값({old.get('day') or '없음'}) 사용: {e!r}")
        return old.get("ex") or {}
    ex = {t: allx[t] for t in sorted(want) if t in allx}
    miss = sorted(t for t in want if t not in allx)
    if miss:
        print(f"[names] 거래소 목록에 없는 미국 티커 {len(miss)}개(화면은 `미국`): {', '.join(miss[:20])}")
    if path:
        json.dump({"day": today, "ex": ex}, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    return ex


# 고정 페이지 · 강좌 글 — 이름 = 테마 전체 메뉴와 같은 말(헌법 제10조), 별명 = 독자가 칠 말. Blogger 피드 검색은 고정 페이지를 못 찾는다.
# 행 = {"n": 이름, "t": "", "u": 주소, "x": 2, "k": 종류 라벨}. 테마 페이지(AI 투자 · 연준 · 임원)는 메뉴에 없고 보류라 넣지 않는다.
PAGES = [
    ("이란 전쟁", "/p/issue-iran.html", "Hot Issue", ["이란", "중동", "호르무즈"]),
    ("관세", "/p/issue-tariff.html", "Hot Issue", ["트럼프 관세", "상호관세"]),
    ("반도체 수출 통제", "/p/issue-export.html", "Hot Issue", ["수출 통제", "수출통제"]),
    ("엔비디아 CEO 복귀", "/p/issue-nvidia-ceo.html", "Hot Issue", ["젠슨 황", "젠슨황", "엔비디아 ceo"]),
    ("증시 전망", "/p/forecast-list.html", "증시 전망", ["전망", "증시전망"]),
    ("주요 인물 발언", "/search/label/%EC%9D%B8%EB%AC%BC%20%EB%B0%9C%EC%96%B8", "인물 발언", ["인물 발언", "발언"]),
    ("증시 시황", "/search/label/%EC%A6%9D%EC%8B%9C%20%EC%8B%9C%ED%99%A9", "증시 시황", ["시황"]),
    ("Newfact 뉴스", "/search/label/Newfact%20%EB%89%B4%EC%8A%A4", "뉴스", ["뉴스"]),
    ("종목 목록", "/p/stock-lists.html", "종목 목록", ["종목 모아보기", "모아보기"]),
    ("주식 공부", "/p/study.html", "주식 공부", ["강좌", "공부"]),
]
COURSE = {   # 강좌 글(course/published.json 키) → (짧은 제목, 별명)
    "착각-01-실적.md": ("실적이 좋다는데 왜 주가는 떨어질까?", ["좋은 실적"]),
    "착각-02-물림.md": ("고점에 물리면 얼마나 오래 가나?", ["물림", "물렸", "본전"]),
    "착각-03-공포매도.md": ("크게 빠진 날 팔면, 언제 특히 비쌌나?", ["공포 매도", "패닉 셀"]),
    "착각-04-되사기.md": ("판 값에 다시 사려다 더 비싸게 사는 이유", ["되사기", "다시 사기"]),
    "착각-05-분할매수.md": ("분할 매수, 하단을 기다리면 더 싸게 모일까?", ["분할 매수", "분할매수", "물타기"]),
    "착각-06-과열.md": ("과열이면 떨어진다고요?", ["과열", "rsi", "과매수"]),
    "착각-07-볼린저.md": ("볼린저 하단에서 샀는데 왜 더 떨어질까?", ["볼린저", "볼린저 밴드"]),
    "착각-08-골든크로스.md": ("골든크로스는 2010년대엔 틀리고 2020년대엔 맞았다?", ["골든크로스", "데드크로스"]),
    "착각-09-파동.md": ("동전 던지기에도 파동은 생긴다", ["파동", "엘리엇"]),
    "착각-10-마치며.md": ("지표는 방향이 아니라 크기를 잰다", ["기술 지표"]),
    "입문-01-주식이란.md": ("주식이 뭔가요? 주가는 왜 날마다 바뀌나요?", ["주식이란"]),
    "입문-02-얼마로-시작.md": ("얼마가 있어야 시작하나요? 잃으면 어떻게 되나요?", ["소액"]),
    "입문-03-계좌와-주문.md": ("계좌는 어디서 만들고 주문은 어떻게 넣나요?", ["계좌", "주문 방법"]),
    "입문-04-화면-읽기.md": ("앱 화면의 숫자와 색은 무슨 뜻인가요?", ["앱 화면"]),
    "입문-05-수수료와-세금.md": ("사고팔 때 드는 돈과 세금은 얼마인가요?", ["수수료", "세금", "양도세"]),
    "입문-06-종목과-시장.md": ("종목 하나를 고르나요, 시장을 통째로 사나요?", ["인덱스"]),
    "입문-07-한국과-미국.md": ("한국 주식과 미국 주식은 무엇이 다른가요?", ["미국 주식", "해외 주식"]),
    "입문-08-회사-소식.md": ("회사는 주주에게 어떤 소식을 보내나요?", ["공시"]),
    "입문-09-금리와-환율.md": ("뉴스는 왜 금리와 환율로 주가를 설명하나요?", []),
    "입문-10-비싼가-싼가.md": ("이 주식, 비싼 건가요 싼 건가요?", ["per", "pbr"]),
    "입문-11-차트와-지표.md": ("차트의 선과 지표는 무엇을 알려 주나요?", ["차트", "캔들", "이동평균"]),
    "입문-12-정보와-리딩방.md": ("정보는 어디서 얻고, 누구 말을 믿어야 하나요?", ["리딩방"]),
}


# 인물 — 인물 발언 레이더의 인물(people-radar/config.py PEOPLE 한 곳). 주소 = 라벨 목록(예비),
# 화면(search.js)이 p(인물 키)로 최신 인물 발언 글의 그 인물 화면(#person-키)을 찾아 간다 — 그 글에 없으면 라벨 목록 그대로.
PEOPLE_LABEL = "/search/label/%EC%9D%B8%EB%AC%BC%20%EB%B0%9C%EC%96%B8"


def people_rows():
    import importlib.util
    import re
    spec = importlib.util.spec_from_file_location("people_config", os.path.join(EXP, "people-radar", "config.py"))
    cfg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cfg)
    out = []
    for key, p in cfg.PEOPLE.items():
        name = p["name_ko"]
        alias = list(p.get("search_ko") or [])
        if " " in name and len(name.split()[-1]) >= 2:   # 성만 (머스크 · 베센트 · 우드)
            alias.append(name.split()[-1])
        alias += [m for m in re.findall(r'"([^"]+)"', p.get("news") or "") if not re.search(r"\b(said|says)$", m)]   # 영문 이름 (Elon Musk)
        alias += [a for a in p.get("aliases") or [] if re.fullmatch(r"[a-z ]+", a) and len(a) >= 4]   # trump · musk (fed's 같은 꼴은 뺌)
        out.append({"n": name, "t": "", "u": BLOG + PEOPLE_LABEL, "x": 2, "k": "인물 발언 · " + p["title_ko"], "a": list(dict.fromkeys(alias)), "p": key})
    return out


def page_rows():
    out = [{"n": n, "t": "", "u": BLOG + u, "x": 2, "k": k, "a": a} for n, u, k, a in PAGES] + people_rows()
    pub = _load(os.path.join(EXP, "course", "published.json"), {})
    for f, (title, alias) in COURSE.items():
        if pub.get(f):   # 발행된 편만
            out.append({"n": title, "t": "", "u": pub[f], "x": 2, "k": "주식 공부", "a": alias})
    return out + forecast_rows()


# 증시 전망 각 편 — 고정 페이지라 Blogger 검색이 못 찾는다. 재료 = 공개 hypo.json(전망 실행이 매일 씀)의 pages(발행된 전망 전부),
# 없으면(옛 파일) 진행 중 open + 요즘 끝난 closed. 별명 = `증시 전망 ○○` · `○○ 전망`(○○ = 제목 쉼표 앞에서 급락 · 급등 뗀 이름) — `증시 전망` 을 치면 목록 페이지 아래 각 편이 같이 나온다.
HYPO_URL = "https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/hypo.json"


def forecast_rows(doc=None):
    import re
    doc = doc if doc is not None else (_get_json(HYPO_URL) or {})
    items = doc.get("pages") or ((doc.get("open") or []) + (doc.get("closed") or []))
    out, seen = [], set()
    for it in items:
        title, url = (it.get("title") or "").strip(), it.get("url") or ""
        if not title or not url or url in seen:
            continue
        seen.add(url)
        subj = re.sub(r"\s*(급락|급등|하락|상승)$", "", title.split(",")[0].split("?")[0]).strip()
        alias = ["증시 전망 " + subj, subj + " 전망"] if subj and subj != title else ["증시 전망 " + title]
        out.append({"n": title, "t": "", "u": url, "x": 2, "k": "증시 전망", "a": alias})
    return out


# 미국 시가총액 → 원화 — 한국과 같은 단위(억 원)여야 두 나라 종목이 한 목록에서 같은 셈으로 줄 선다.
# 달러 시가총액 = 종목 목록 파일 us/_lists.json 의 c(build_lists — 저장값 주식 수 × 종가 · 정식은 검색 색인), 환율 = 홈 한국 파일 kr.json figures `원/달러 환율`.
# 둘 다 이미 공개하는 파일 — 새 수집 0. 하나라도 못 읽으면 미국은 시가총액 없이(지금처럼 정식 종목 → 이름 짧은 순).
LISTS_URL = "https://alpha-scope.pages.dev/us/_lists.json"
KR_HOME_URL = "https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/kr.json"


def _get_json(url):
    try:
        import requests
        r = requests.get(url, timeout=30, headers={"User-Agent": "AlphaScope-names/0.1"})
        r.raise_for_status()
        return r.json()
    except Exception as e:  # noqa: BLE001
        print(f"::warning::[names] 못 받음 {url}: {e!r}")
        return None


def usd_krw(cache):
    """원/달러 환율 — kr.json 을 받고, 못 받으면 저장값(cache/usdkrw.json). 없으면 None."""
    path = os.path.join(cache, "usdkrw.json") if cache else ""
    home = _get_json(KR_HOME_URL) or {}
    fx = next((f for f in home.get("figures") or [] if f.get("name") == "원/달러 환율" and f.get("v")), None)
    if fx and 500 < float(fx["v"]) < 5000:   # 단위가 바뀌었거나 깨진 값이면 쓰지 않는다
        if path:
            json.dump({"day": fx.get("day"), "v": float(fx["v"])}, open(path, "w", encoding="utf-8"))
        return float(fx["v"])
    old = _load(path, {}) if path else {}
    if old.get("v"):
        print(f"[names] 환율 저장값 {old['v']}({old.get('day')}) 사용")
    return old.get("v")


def us_caps(qd, fx):
    """{미국 티커: {"cap": 원}} — qd/us/_lists.json(이번 실행), 없으면 Pages 의 것."""
    if not fx:
        return {}
    p = os.path.join(qd, "us", "_lists.json") if qd else ""
    lists = _load(p, None) if p and os.path.exists(p) else _get_json(LISTS_URL)
    rows = (lists or {}).get("rows") or []
    return {r["t"]: {"cap": r["c"] * fx} for r in rows if r.get("t") and isinstance(r.get("c"), (int, float)) and r["c"] > 0}


def build(ref, shells, caps, logos=None, us_ex=None):
    """logos = ref/ticker_logos.json 의 logos — 미리보기 줄 앞 작은 로고. 없는 종목은 화면이 원 배지로.
    us_ex = {미국 티커: 거래소 코드}(us_exchanges) — 한국은 명단의 시장(KOSPI · KOSDAQ), 명단 밖은 .KS · .KQ 로."""
    logos, us_ex = logos or {}, us_ex or {}
    out = []

    def ex_of(m, sym, market=None):
        if m == "us":
            return us_ex.get(sym.split(".")[0])
        return market if market in ("KOSPI", "KOSDAQ") else ("KOSDAQ" if sym.endswith(".KQ") else "KOSPI")

    for m, rows in (("us", ref.get("us") or {}), ("kr", ref.get("kr") or {})):
        for sym, e in rows.items():
            file = sym.split(".")[0]
            full = bool(e.get("full"))
            if full and sym in (U.BY_SYM if m == "us" else K.BY_SYM):
                url = (U if m == "us" else K).page_url(sym)
            else:
                url = shells.get(file) or f"{BLOG}/p/stock.html?s={file}"
            row = {"n": e.get("ko") or sym, "t": file, "m": m, "u": url}
            if e.get("en"):
                row["e"] = e["en"]
            c = (caps.get(sym) or {}).get("cap")
            if c:
                row["c"] = round(c / 1e8)   # 억 원 — 순서만 쓴다
            if full:
                row["f"] = 1
            ex = ex_of(m, sym, e.get("market"))
            if ex:
                row["ex"] = ex
            if ALIAS.get(sym):
                row["a"] = ALIAS[sym]   # 줄임말(삼전 · 하닉) — 즉답 색인과 같은 표
            lg = (logos.get(sym.upper()) or {}).get("file")
            if lg:
                row["lg"] = lg
            out.append(row)
    for sym, *_ in U.CANDIDATES + K.CANDIDATES:   # 명단(quick_ref) 밖 정식 종목도 — 빠짐 없이
        m = "kr" if sym.endswith((".KS", ".KQ")) else "us"
        if not any(r["t"] == sym.split(".")[0] and r["m"] == m for r in out):
            row = {"n": (U if m == "us" else K).name(sym), "t": sym.split(".")[0], "m": m, "u": (U if m == "us" else K).page_url(sym), "f": 1}
            c = (caps.get(sym) or caps.get(sym.split(".")[0] if m == "us" else sym) or {}).get("cap")
            if c:
                row["c"] = round(c / 1e8)
            ex = ex_of(m, sym)
            if ex:
                row["ex"] = ex
            lg = (logos.get(sym.upper()) or {}).get("file")
            if lg:
                row["lg"] = lg
            out.append(row)
    for sym, name, _tracks, alias in E.US + E.KR:   # ETF 페이지(미국 · 한국) — 이름 · 티커(코드) · 별명으로 찾아 그 페이지로. x = ETF 표시(질문 속 티커도 찾는다)
        m = "kr" if sym.endswith((".KS", ".KQ")) else "us"
        row = {"n": name, "t": E.key(sym), "m": m, "u": E.page_url(sym), "x": 1}
        ex = ex_of(m, sym)
        if ex:
            row["ex"] = ex
        if alias:
            row["a"] = list(alias)
        lg = (logos.get(sym.upper()) or {}).get("file")
        if lg:
            row["lg"] = lg
        out.append(row)
    return out + page_rows()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="", help="quick-state 폴더 (kr/cap_rank.json)")
    ap.add_argument("--shells", default="", help="전용 페이지 주소표 {파일 이름: 주소}")
    ap.add_argument("--qd", default="", help="간단 실행 결과 폴더 (us/_lists.json = 미국 시가총액) — 없으면 Pages 의 것")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ref = _load(os.path.join(EXP, "ref", "quick_ref.json"), {})
    shells = _load(a.shells, {}) if a.shells else {}
    caps = (_load(os.path.join(a.cache, "kr", "cap_rank.json"), {}) or {}).get("caps") or {} if a.cache else {}
    logos = (_load(os.path.join(EXP, "ref", "ticker_logos.json"), {}) or {}).get("logos") or {}
    want = {s.split(".")[0] for s in (ref.get("us") or {})} | {s for s, *_ in U.CANDIDATES if not s.endswith((".KS", ".KQ"))} \
        | {E.key(s) for s, *_ in E.US}
    us_ex = us_exchanges(a.cache, want)
    caps = {**us_caps(a.qd, usd_krw(a.cache)), **caps}
    rows = build(ref, shells, caps, logos, us_ex)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    json.dump({"built": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="minutes"), "stocks": rows},
              open(a.out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"[names] 종목 {len(rows)}개(미국 {sum(r.get('m') == 'us' for r in rows)} · 한국 {sum(r.get('m') == 'kr' for r in rows)}) · "
          f"ETF {sum(1 for r in rows if r.get('x') == 1)} · 시가총액 미국 {sum(1 for r in rows if r.get('c') and r.get('m') == 'us')} · 한국 {sum(1 for r in rows if r.get('c') and r.get('m') == 'kr')} · 거래소 칸 {sum(1 for r in rows if r.get('ex'))} · 페이지 · 강좌 {sum(1 for r in rows if r.get('x') == 2)} · 전용 페이지 {sum(1 for r in rows if '/p/stock.html?s=' not in r['u'])} · 로고 {sum(1 for r in rows if r.get('lg'))} · {os.path.getsize(a.out) / 1024:.0f}KB → {a.out}")


if __name__ == "__main__":
    main()
