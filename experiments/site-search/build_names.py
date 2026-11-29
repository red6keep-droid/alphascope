"""검색어 미리보기 목록 — 정식 · 간단 종목 전부의 이름 · 티커(코드) · 페이지 주소.

검색 창(search.js)은 처음 열 때 이 파일 하나를 더 읽어, 글자를 칠 때마다 이름 · 티커 · 코드 · 영문 이름으로 찾아 아래에 목록을 띄운다.
값(주가 · 실적)은 넣지 않는다 — 즉답 색인(search/us.json · kr.json)은 정식 종목만 그대로. 간단 종목을 고르면 그 종목 페이지로 간다.
주소: 정식 = 종목 분석 페이지, 간단 = 전용 페이지(shells.json, 발행된 것), 아직 발행 전 = /p/stock.html?s=코드(일반 페이지 — 발행되면 전용 페이지로 넘긴다).
순서 재료 c = 시가총액(한국 = 간단 실행 cap_rank.json, 정식 · 간단 같은 셈). 미국 간단은 시총이 없어 0.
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


def page_rows():
    out = [{"n": n, "t": "", "u": BLOG + u, "x": 2, "k": k, "a": a} for n, u, k, a in PAGES]
    pub = _load(os.path.join(EXP, "course", "published.json"), {})
    for f, (title, alias) in COURSE.items():
        if pub.get(f):   # 발행된 편만
            out.append({"n": title, "t": "", "u": pub[f], "x": 2, "k": "주식 공부", "a": alias})
    return out


def build(ref, shells, caps, logos=None):
    """logos = ref/ticker_logos.json 의 logos — 미리보기 줄 앞 작은 로고. 없는 종목은 화면이 원 배지로."""
    logos = logos or {}
    out = []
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
            lg = (logos.get(sym.upper()) or {}).get("file")
            if lg:
                row["lg"] = lg
            out.append(row)
    for sym, name, _tracks, alias in E.US + E.KR:   # ETF 페이지(미국 · 한국) — 이름 · 티커(코드) · 별명으로 찾아 그 페이지로. x = ETF 표시(질문 속 티커도 찾는다)
        m = "kr" if sym.endswith((".KS", ".KQ")) else "us"
        row = {"n": name, "t": E.key(sym), "m": m, "u": E.page_url(sym), "x": 1}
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
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ref = _load(os.path.join(EXP, "ref", "quick_ref.json"), {})
    shells = _load(a.shells, {}) if a.shells else {}
    caps = (_load(os.path.join(a.cache, "kr", "cap_rank.json"), {}) or {}).get("caps") or {} if a.cache else {}
    logos = (_load(os.path.join(EXP, "ref", "ticker_logos.json"), {}) or {}).get("logos") or {}
    rows = build(ref, shells, caps, logos)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    json.dump({"built": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="minutes"), "stocks": rows},
              open(a.out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"[names] 종목 {len(rows)}개(미국 {sum(r.get('m') == 'us' for r in rows)} · 한국 {sum(r.get('m') == 'kr' for r in rows)}) · "
          f"ETF {sum(1 for r in rows if r.get('x') == 1)} · 페이지 · 강좌 {sum(1 for r in rows if r.get('x') == 2)} · 전용 페이지 {sum(1 for r in rows if '/p/stock.html?s=' not in r['u'])} · 로고 {sum(1 for r in rows if r.get('lg'))} · {os.path.getsize(a.out) / 1024:.0f}KB → {a.out}")


if __name__ == "__main__":
    main()
