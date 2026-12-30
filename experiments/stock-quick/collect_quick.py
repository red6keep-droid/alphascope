"""간단 정보 데이터 · 화면 — 853종목 종목마다 파일 (2026-11-14, 기획 비공개 기획/회원-내-종목-기획.md 6-3-1 · 6-3-2 · 6-6).

    .venv/bin/python experiments/stock-quick/collect_quick.py --out DIR --cache DIR [--prev DIR] [--news FILE ...] [--radar DIR] [--calendar FILE] [--limit N]

하루 한 번(평일 17:40 KST — 한국 장 마감 뒤, 미국은 지난밤 종가). AI 0 · Blogger 0 · 그림 0.
  1. 일봉 2년 — 정식 수집과 같은 함수(미국 collect._bars · 한국 collect_kr._bars), 100개씩 묶음. 매일 새로 받으므로 분할 · 무상증자는 야후가 고친 값 그대로(6-3-1).
  2. 화면 = 정식 종목 렌더러 그대로. 빠지는 것 = 옵션 · 뉴스 · 방송 · 소송(6-6).
     상세 값(애널리스트 · 이익 예상 · 공매도 · 기업 · 분기 실적 · 고점 회복)은 주기에 맞춰 하루 상한만큼 받아 --cache 에 둔다(첫 주에 나눠 채움).
  3. 미국 실적일 = Finnhub 실적 달력(지난 2년 처음 한 번, 그 뒤 주 1회). 키는 첫 키만(price_source._key 규칙).
  4. 덧붙이는 카드 — 미국 `이름이 나온 기사`(이미 모은 기사 제목, --news) · 한국 `최근 공시`(DART 공시 목록) 7일 · 3줄. AI 0.
  결과 DIR/us/ · DIR/kr/  (각각 기록 없는 브랜치 quick-us · quick-kr — 한 묶음 150MB(jsDelivr) 안에 들게 시장별로 나눈다)
    version.json   기준일 · 종목 수 (발행 단계가 커밋 번호를 덧붙인다)
    bench.json     시장 지수 1년(S&P 500 · 코스피 · 코스닥)
    <코드>.json    가격 요약(검색 · 내 종목용) · <코드>.html  화면 조각(고정 페이지 stock-quick 이 끼워 넣는다). 정식 종목 = 종목 분석으로 넘기는 조각.
빈 값 막기: 오늘 일봉이 빈 종목은 --prev 의 전날 파일을 그대로(기준일 그대로). 받은 종목이 명단의 90% 밖이면 종료 코드 3 →
워크플로가 올리지 않는다(기록 없는 브랜치라 잘못 올리면 되돌릴 곳이 없다). 저장값(--cache)은 그래도 남긴다.
"""

import argparse
import datetime
import json
import math
import os
import re
import shutil
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
ROOT = os.path.dirname(EXP)
UA = {"User-Agent": "AlphaScope-quick/0.1"}
KST = datetime.timezone(datetime.timedelta(hours=9))
BENCH = {"US": ("^GSPC", "S&P 500"), "KOSPI": ("^KS11", "코스피"), "KOSDAQ": ("^KQ11", "코스닥")}
MIN_SHARE = 0.9
COMPACT = {"us"}   # 조각 줄이기를 쓰는 시장(12-02 사용자 목업 확인) — 되풀이 style → class + 공용 qs.css(style_compact) · 봉 자료 = 종목 파일 cb(candle_pack). 한국(quick-kr 95.9MB)은 넉넉해 그대로
NEWS_DAYS = 7   # 옛 NEWS_MAX = 3 자르기 없앰 — 화면이 전부 싣고 5건 펼침
sys.path.insert(0, EXP)
sys.path.insert(0, os.path.join(EXP, "stock-radar"))
sys.path.insert(0, os.path.join(EXP, "kr-stocks"))
import tech_signals as ts  # noqa: E402
sys.path.insert(0, HERE)
import render_quick as RQ  # noqa: E402
import design_kit as dk  # noqa: E402  — 늦음 상자(mark_stamp_late, 2026-11-21)
import style_compact as SC  # noqa: E402  — 미국 조각 줄이기(되풀이 style → class, quick-us 150MB 한도, 2026-12-02)
import candle_pack as CP  # noqa: E402  — 봉 자료 = 종목 파일 cb 칸 하나로(조각엔 표시만, 2026-12-02)
import candle_chart as CC  # noqa: E402

_LAP = [time.time(), time.time()]


def lap(name):
    """단계별 걸린 시간 — 11-16 17:40 실행이 출력 없이 80분 상한에 걸려 어디서 멈췄는지 몰랐다 (2026-11-16)"""
    now = time.time()
    print(f"[quick] ⏱ {name} {now - _LAP[1]:.0f}초 (누적 {(now - _LAP[0]) / 60:.1f}분)", flush=True)
    _LAP[1] = now


def load_env():
    p = os.path.join(ROOT, ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.rstrip("\n").split("=", 1)
                v = v.strip()
                if not v.startswith(("'", '"')):
                    v = re.split(r"\s+#", v, 1)[0]   # 줄 끝 메모(` # …`) 떼기 — python-dotenv 와 같게 (2026-11-15: 메모까지 붙은 Gemini 키로 400)
                os.environ.setdefault(k.strip(), v.strip().strip('"\''))


def first_key(name):
    return (os.environ.get(name) or "").split(",")[0].strip()


def r4(x):
    """유효 숫자 5자리 — 파일을 작게(1년 종가 250개)."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    return float(f"{x:.5g}")


def pct(a, b):
    return round((a / b - 1) * 100, 2) if a and b else None


def changes(closes, dates):
    """1일 · 1주 · 1달 · 연초 · 1년 등락(%)."""
    c = closes
    if len(c) < 2:
        return {}
    last = c[-1]
    out = {"1d": pct(last, c[-2]), "1w": pct(last, c[-6]) if len(c) > 5 else None,
           "1m": pct(last, c[-22]) if len(c) > 21 else None, "1y": pct(last, c[0]) if len(c) >= 240 else None}
    y = dates[-1][:4]
    prev_year = [v for d, v in zip(dates, c) if d[:4] < y]
    out["ytd"] = pct(last, prev_year[-1]) if prev_year else None
    return out


def series(bars):
    """정식 일봉 [{day, open, high, low, close, adj, volume}] → 최근 1년(날짜 · 종가 · 거래량 · 고가 · 저가) — 가격 요약 JSON 용."""
    if not bars:
        return None
    cut = str(datetime.date.fromisoformat(bars[-1]["day"]) - datetime.timedelta(days=365))
    b = [x for x in bars if x["day"] > cut and x.get("close")]
    return ([x["day"] for x in b], [x["close"] for x in b], [x.get("volume") or 0 for x in b],
            [x.get("high") or x["close"] for x in b], [x.get("low") or x["close"] for x in b],
            [x.get("open") or x["close"] for x in b])


def tech(dates, c, hi, lo, market):
    """기술지표의 방향은? — 정식 종목과 같은 계산(tech_signals), 파일엔 요약만(일봉 · 주봉 · 월봉 전체 요약 + 지표 · 이동평균 개수)."""
    try:
        sig = ts.compute([{"day": d, "close": x, "high": h, "low": l} for d, x, h, l in zip(dates, c, hi, lo)], market)
    except Exception as e:  # noqa: BLE001
        print(f"[quick] 기술지표 실패: {str(e)[:80]}")
        return None
    if not sig:
        return None
    f = lambda a: {"net": round(a["net"], 3), "word": ts.word(a["net"]), "up": a["up"], "down": a["down"], "neutral": a["neutral"]} if a else None  # noqa: E731
    return {"d": f(sig["all"]), "w": f(sig.get("weekly")), "m": f(sig.get("monthly")),
            "ind": sig["counts"], "ma": sig["ma_counts"]}


def candle_fields(c, op_s, hi_s, lo_s, v):
    """봉차트용 시가 · 고가 · 저가 · 거래량 — 파일을 작게 적는다(quick-<시장> 브랜치 한 묶음이 jsDelivr 150MB 안에 들어야 한다).
    ob · hb · lb = 그날 종가 대비 십만분율(정수, 0.001% 단위 — 되읽으면 유효 숫자 5자리까지 원래 값): 시가 = 종가 × (1 + ob / 100000). vs = 거래량 0 ~ 999(가장 많은 날 = 999), vu = 한 칸의 주식 수."""
    def bp(x, close):
        try:
            return int(round((float(x) / float(close) - 1) * 100000)) if close else 0
        except (TypeError, ValueError, ZeroDivisionError):
            return 0
    vv = [float(x or 0) for x in v]
    vmax = max(vv) if vv else 0
    vu = vmax / 999 if vmax > 0 else 0
    return {"ob": [bp(o, x) for o, x in zip(op_s, c)], "hb": [max(0, bp(h, x)) for h, x in zip(hi_s, c)], "lb": [min(0, bp(l, x)) for l, x in zip(lo_s, c)],
            "vs": [int(round(x / vu)) if vu else 0 for x in vv], "vu": r4(vu)}


def stock_file(meta, dates, c, v, hi_s, lo_s, today_by_market, op_s=None):
    last = c[-1]
    hi, lo = max(c[-250:]), min(c[-250:])
    ma = lambda n: sum(c[-n:]) / n if len(c) >= n else None  # noqa: E731
    m50, m200 = ma(50), ma(200)
    vol20 = sum(v[-21:-1]) / 20 if len(v) > 21 else None
    vr = (v[-1] / vol20) if vol20 else None
    status = "ok"
    if len(c) < 240:
        status = "short"   # 상장 1년 안 — 화면은 목록에만(6-3-2 ④)
    newest = today_by_market.get(meta["mk"])
    if newest and (datetime.date.fromisoformat(newest) - datetime.date.fromisoformat(dates[-1])).days > 7:
        status = "halted"  # 7일 넘게 새 봉 없음 — 거래정지로 표시
    d0 = datetime.date.fromisoformat(dates[0])
    return {
        "s": meta["sym"], "n": meta["ko"], "en": meta["en"], "m": meta["m"], "mk": meta["mk"],
        "sec": meta.get("sector"), "sub": meta.get("sub"), "full": bool(meta.get("full")),
        "d": dates[-1], "c": r4(last), "chg": changes(c, dates),
        "hi": r4(hi), "lo": r4(lo), "pos": round((last - lo) / (hi - lo), 3) if hi > lo else None,
        "off_hi": pct(last, hi), "ma50": r4(m50), "ma200": r4(m200),
        "vol": r4(v[-1]), "vol_ratio": round(vr, 2) if vr else None,
        "status": status, "tech": tech(dates, c, hi_s, lo_s, "kr" if meta["m"] == "KR" else "us"),
        "d0": dates[0], "dd": [(datetime.date.fromisoformat(x) - d0).days for x in dates], "px": [r4(x) for x in c],
        # 봉차트(종목 모아보기 관심 탭 차트 보기) — 시가 · 고가 · 저가 · 거래량, px 와 같은 날짜 순서. 이미 받은 일봉을 줄여 적는다(새 수집 0, candle_fields)
        **(candle_fields(c, op_s, hi_s, lo_s, v) if op_s else {}),
    }


# ── 미국 기사 이름 찾기 (AI 0) ─────────────────────────────────────
SUFFIX = re.compile(r"[,.]?\s+(Inc|Corp|Corporation|Co|Company|Ltd|plc|Holdings|Group|Incorporated|N\.V|Class [A-C])\.?$", re.I)
AMBIG = {"Target", "Visa", "Block", "Apple", "Ball", "Gap", "Oracle", "Match", "Fox", "News", "Waters", "Mosaic", "Corning",
         "Equity", "Public", "General", "United", "American", "First", "Global", "Southern", "Progressive", "Republic",
         "Regions", "Principal", "Copart", "Dover", "Textron", "Masco", "Snap-on", "Loews", "Pool", "Insulet"}


NOISE = re.compile(r"\bETF\b|SPDR|iShares|xStock|Live Charts|Marketcap|Price Prediction|\bcrypto|Coinbase", re.I)   # ETF 이름 · 코인 시세 페이지에 회사 이름이 섞인 제목


def load_titles(paths):
    out = []
    for p in paths or []:
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            print(f"[quick] 기사 파일 못 읽음: {p}")
            continue
        items = d.values() if isinstance(d, dict) else d
        for it in items:
            if isinstance(it, dict) and it.get("title") and it.get("url") and not NOISE.search(it["title"]):
                out.append({"t": it["title"], "u": it["url"], "src": it.get("source") or "",
                            "d": (it.get("published_at") or it.get("date") or "")[:10]})
    seen, uniq = set(), []
    for it in sorted(out, key=lambda x: x["d"], reverse=True):
        if it["t"] not in seen:
            seen.add(it["t"])
            uniq.append(it)
    return uniq


def news_for(name_en, titles, cut):
    nm = name_en
    for _ in range(2):
        nm = SUFFIX.sub("", nm).strip()
    nm = re.sub(r"\s*\(.*?\)$", "", nm)
    if nm in AMBIG or len(nm) < 4:
        return []
    pat = re.compile(r"\b" + re.escape(nm) + r"\b")
    return [t for t in titles if t["d"] >= cut and pat.search(t["t"])]


# ── 한국 공시 (DART 공시 목록) — 정식 한국 실행과 같은 함수 (kr-stocks/collect_kr_dart.filings, 2026-11-16) ──
def kr_caps(cache, ref_kr, bars_kr, kr_syms):
    """한국 시가총액 · 순위 — 정식 · 간단 모두 같은 셈.
    순위 = 우리 명단(코스피200 · 코스닥150 · 정식) 보통주 안에서 큰 순 → 화면은 RANK_SHOW 위까지만 순위, 그 밖은 금액만(명단 밖 큰 회사가 끼어들 수 있어서).
    전체 명단을 이번 실행에서 받았을 때만 kr/cap_rank.json 을 새로 쓴다 — 정식 한국 실행이 읽어 같은 순위를 쓴다. → {sym: {"cap", "rank"}}"""
    import collect_kr_dart as KD
    try:
        n = KD.shares(os.path.join(cache, "kr", "dart_shares.json"), {s: ref_kr[s].get("corp") for s in kr_syms}, key=first_key("DART_API_KEY"), tag="quick", minutes=8)
    except Exception as e:  # noqa: BLE001 — 시가총액 줄만 빠진다
        print(f"::warning::[quick] 발행 주식 수 건너뜀: {e!r}")
        return {}
    caps = {s: n[s] * bars_kr[s][-1]["close"] for s in n if bars_kr.get(s) and bars_kr[s][-1].get("close")}
    whole = len(caps) >= 0.9 * len(ref_kr)
    rank = KD.cap_ranks(caps) if whole else {}
    out = {s: {"cap": v, "rank": rank.get(s) if (rank.get(s) or 999) <= RANK_SHOW else None} for s, v in caps.items()}
    if whole:
        day = max(b[-1]["day"] for s, b in bars_kr.items() if s in caps)
        json.dump({"day": day, "show": RANK_SHOW, "caps": {s: {"cap": round(v), "rank": out[s]["rank"]} for s, v in caps.items()}},
                  open(os.path.join(cache, "kr", "cap_rank.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(f"[quick] 한국 시가총액 {len(caps)}/{len(ref_kr)}종목 · 순위 {'매김' if whole else '못 매김(명단 일부만)'}")
    return out


RANK_SHOW = 100   # 이 위까지만 `한국 n위` — 명단(코스피200 · 코스닥150)이 큰 회사를 거의 다 담는 범위


def dart_list(cache_path, codes):
    import collect_kr_dart as KD
    return KD.filings(cache_path, codes, key=first_key("DART_API_KEY"), days=NEWS_DAYS, tag="quick")


PAGES_BASE = os.environ.get("QUICK_PAGES_BASE", "https://alpha-scope.pages.dev")


def cb_of(out, d, k):
    """이미 쓴 종목 파일(out/d/k.json)의 봉 자료 cb — 없으면 None(조각 자료 그대로)."""
    try:
        return json.load(open(os.path.join(out, d, k + ".json"), encoding="utf-8")).get("cb")
    except (OSError, ValueError):
        return None


def share_styles(out, d, prev):
    """d/ 조각들의 <style data-qs> 규칙을 공용 d/qs.css 한 파일로(style_compact.externalize). 전날 qs.css = --prev 먼저, 없으면 Pages.
    규칙을 못 찾은 이름이 있으면 조각을 그대로 두고 알린다(그날은 조각마다 규칙 — 화면은 그대로, 크기만 그대로)."""
    old = ""
    pp = os.path.join(prev, d, SC.CSS_FILE) if prev else ""
    if pp and os.path.exists(pp):
        old = open(pp, encoding="utf-8").read()
    else:
        try:
            r = requests.get(f"{PAGES_BASE}/{d}/{SC.CSS_FILE}", timeout=30)
            old = r.text if r.status_code == 200 else ""
        except Exception:  # noqa: BLE001
            old = ""
    names = [x for x in os.listdir(os.path.join(out, d)) if x.endswith(".html")]
    frags = {x: open(os.path.join(out, d, x), encoding="utf-8").read() for x in names}
    new, css, missing = SC.externalize(frags, old)
    if missing:
        print(f"[quick] {d} 공용 모양 파일: 규칙 없는 이름 {len(missing)}개 — 조각을 그대로 둠(전날 {SC.CSS_FILE} 를 못 읽음?)")
        try:   # 전날 조각을 그대로 올린 종목은 모양이 빠져 보일 수 있다 — 다음 실행(새 조각)까지. 알려서 손으로 다시 돌리게
            import notify
            notify.event("수집 실패", f"간단 종목 {d}: 공용 모양 파일(qs.css) 규칙 {len(missing)}개를 못 찾음 — 전날 조각 화면이 깨질 수 있음, 다시 실행 필요")
        except Exception:  # noqa: BLE001
            pass
        if old:
            open(os.path.join(out, d, SC.CSS_FILE), "w", encoding="utf-8").write(old)   # 전날 조각이 쓰던 규칙은 남긴다
        return
    for x, h in new.items():
        if h != frags[x]:
            open(os.path.join(out, d, x), "w", encoding="utf-8").write(h)
    open(os.path.join(out, d, SC.CSS_FILE), "w", encoding="utf-8").write(css)
    print(f"[quick] {d} 공용 모양 파일 {SC.CSS_FILE} {len(css) // 1024}KB · 규칙 {css.count(chr(10))}개")


def carry(d, names, prev, out):
    """쉬는 시장 조각(d/ 아래 종목 .json · .html + bench · version)을 그대로 옮긴다 — 지난 결과(--prev) 먼저, 없으면 Pages 에서 받는다. 옮긴 종목 수."""
    dst = os.path.join(out, d)
    src = os.path.join(prev, d) if prev else ""
    if src and os.path.isdir(src) and len(os.listdir(src)) > 10:
        shutil.copytree(src, dst, dirs_exist_ok=True)
        return sum(1 for n in names if os.path.exists(os.path.join(dst, n + ".html")))
    import concurrent.futures
    import requests

    def get(fn):
        try:
            r = requests.get(f"{PAGES_BASE}/{d}/{fn}", timeout=30)
            if r.status_code == 200:
                open(os.path.join(dst, fn), "wb").write(r.content)
                return fn
        except Exception:  # noqa: BLE001
            pass
        return None
    fns = [n + ext for n in names for ext in (".json", ".html")] + ["bench.json", "version.json", SC.CSS_FILE]
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        got = {x for x in ex.map(get, fns) if x}
    print(f"[quick] {d} 조각 Pages 에서 {len(got)}/{len(fns)} 파일")
    return sum(1 for n in names if n + ".html" in got)


def side_bars(bars_all, active, out):
    """지수 · 업종 ETF 봉 자료 → <시장>/_bars/<코드>.json (^ → _) — 전망 화면(my-forecast/forecast_page.js)의 봉차트가 읽는다. 이미 받은 일봉만 쓴다. {시장: 쓴 수}."""
    sys.path.append(os.path.join(EXP, "my-forecast"))
    import sectors
    index = {"us": {"^GSPC": "S&P 500", "^IXIC": "나스닥"}, "kr": {"^KS11": "코스피", "^KQ11": "코스닥"}}
    n = {}
    for d in active:
        os.makedirs(os.path.join(out, d, "_bars"), exist_ok=True)
        for code, name in {**index[d], **sectors.ETF[d]}.items():
            etf_kr = d == "kr" and code[0] != "^"
            dec = 0 if etf_kr else 2
            rows = CC.rows(bars_all.get(code + ".KS" if etf_kr else code), dec)
            cb = CP.pack(rows, dec)
            if cb:
                n[d] = n.get(d, 0) + 1
                with open(os.path.join(out, d, "_bars", code.replace("^", "_") + ".json"), "w", encoding="utf-8") as f:
                    json.dump({"s": code, "n": name, "d": rows[-1][0], "cb": cb}, f, ensure_ascii=False, separators=(",", ":"))
    return n


def main():
    load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", required=True, help="저장값 폴더(워크플로 = 비공개 상태 저장소 quick-state)")
    ap.add_argument("--prev", default="", help="전날 결과(us/ · kr/)")
    ap.add_argument("--news", nargs="*", default=[])
    ap.add_argument("--market", choices=("all", "us", "kr"), default="all",
                    help="이 시장만 새로 만든다 — 나머지 시장 조각은 --prev(없으면 Pages)에서 그대로 옮긴다. 미국 = 아침 08:20(정식과 같은 종가), 한국 = 17:40 (2026-11-15 사용자)")
    ap.add_argument("--qnews", default="", help="간단 종목 뉴스 상태(quick-news-state: news.json · summaries.json) — 있으면 미국 오늘 탭에 중요 이슈 · 뉴스")
    ap.add_argument("--radar", default="", help="미국 정식 상태(nvda-state radar/) — 비교 묶음 `시총 상위 20개`")
    ap.add_argument("--calendar", default="", help="엔비디아 리포트 calendar.jsonl — 시장 일정")
    ap.add_argument("--limit", type=int, default=0, help="시험용 — 시장마다 앞 N종목만")
    ap.add_argument("--only", default="", help="시험용 — 이 종목들만(쉼표, 예: UBER,259960.KS)")
    ap.add_argument("--records", default="", help="판정 기록 폴더(워크플로 = 비공개 quick-records 브랜치) — 바뀐 판정만 덧붙인다")
    a = ap.parse_args()

    ref = json.load(open(os.path.join(EXP, "ref", "quick_ref.json"), encoding="utf-8"))
    full = RQ.full_index(ref)   # 정식 명단에 간단 종목을 얹기 전에
    metas = []
    for sym, e in ref["us"].items():
        metas.append({"sym": sym, "m": "US", "mk": "US", "ko": e["ko"], "en": e["en"], "sector": e.get("sector"),
                      "sub": e.get("sub"), "full": e.get("full"), "dir": "us", "file": sym})
    for sym, e in ref["kr"].items():
        metas.append({"sym": sym, "m": "KR", "mk": e["market"], "ko": e["ko"], "en": e["en"], "sector": e.get("sector"),
                      "sub": e.get("sub_ours") or e.get("sub"), "full": e.get("full"), "dir": "kr", "file": sym.split(".")[0]})
    if a.limit:
        metas = [m for m in metas if m["m"] == "US"][:a.limit] + [m for m in metas if m["m"] == "KR"][:a.limit]
    only = {x.strip() for x in a.only.split(",") if x.strip()}
    if only:
        metas = [m for m in metas if m["sym"] in only]
    out, cache = a.out, a.cache
    if os.path.exists(out):
        shutil.rmtree(out)
    for d in ("us", "kr"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    os.makedirs(cache, exist_ok=True)
    prev = a.prev if a.prev and os.path.isdir(a.prev) else ""
    if a.market != "all" and not only:
        other = "kr" if a.market == "us" else "us"
        names = [m["file"] for m in metas if m["dir"] == other]
        got_n = carry(other, names, prev, out)
        if got_n >= len(names) * MIN_SHARE:
            metas = [m for m in metas if m["dir"] == a.market]
            print(f"[quick] {a.market} 만 새로 · {other} 조각 {got_n}/{len(names)} 옮김")
        else:   # 옮길 것이 모자라면(첫 실행 · 그림자 모드라 지난 결과가 없음) 그 시장도 새로 만든다 — 빈 시장이 배포되지 않게
            print(f"[quick] {other} 조각 {got_n}/{len(names)} 뿐 — 두 시장 다 새로")
            shutil.rmtree(os.path.join(out, other))
            os.makedirs(os.path.join(out, other), exist_ok=True)
    active = {m["dir"] for m in metas}

    import full_us as FU
    import full_kr as FK
    t0 = time.time()
    us_syms = [m["sym"] for m in metas if m["m"] == "US"]
    kr_syms = [m["sym"] for m in metas if m["m"] == "KR"]
    bars_us = FU.bars(us_syms) if us_syms else {}
    bars_kr = FK.bars(kr_syms) if kr_syms else {}
    bars_all = {**bars_kr, **bars_us}   # 한국 쪽에 미국 연결 종목 일봉이 같이 오므로 미국 수집(예비 사슬)이 이기게
    secs = round(time.time() - t0)
    lap("일봉")
    if a.records:   # 그날 받은 일봉 = 기록(최근 5봉, 처음 적은 값 그대로) — 받은 값은 다시 받을 수 있어도 그날 남긴다
        import day_records as DR
        kr_b = {s: b for s, b in bars_all.items() if s.endswith((".KS", ".KQ"))}
        us_b = {s: b for s, b in bars_all.items() if s not in kr_b}
        print(f"[그날 기록] 일봉 한국 {DR.append_new(a.records, 'bars/kr', DR.bar_rows(kr_b, 'yahoo'))}줄 · "
              f"미국 {DR.append_new(a.records, 'bars/us', DR.bar_rows(us_b, 'yahoo'))}줄")
        if kr_syms:   # 한국 공매도 거래 · 잔고(한국거래소, 밤 10시 · 이틀 늦게 나옴 → 최근 7일을 다시 묻고 처음 본 값만)
            try:
                import kr_short_records as KSR
                KSR.record(a.records, kr_syms)
            except Exception as e:  # noqa: BLE001
                print(f"::warning::[공매도] 실패: {e!r}")
        if us_syms:   # 미국 하루 공매도 거래량(FINRA 일별 파일, 키 없음) — 최근 7일을 다시 묻고 처음 본 값만
            try:
                import us_short_records as USR
                USR.record(a.records, us_syms)
            except Exception as e:  # noqa: BLE001
                print(f"::warning::[미국 공매도] 실패: {e!r}")
    got = {m["sym"]: series(bars_all.get(m["sym"])) for m in metas if len(bars_all.get(m["sym"]) or []) >= 2}
    newest = {}
    for m in metas:
        if m["sym"] in got:
            newest[m["mk"]] = max(newest.get(m["mk"], ""), got[m["sym"]][0][-1])
    # 늦음 상자 기준 = 그 나라 종목이 받은 마지막 날. 이보다 이른 종목 · 전날 조각은 늦음 상자로
    late_day = {d: max((got[m["sym"]][0][-1] for m in metas if m["dir"] == d and m["sym"] in got), default=None) for d in ("us", "kr")}
    FU.LATE_DAY, FK.LATE_DAY = late_day["us"], late_day["kr"]

    # 시장 지수
    bench = {}
    for mk, (bs, bn) in BENCH.items():
        ser = series(bars_all.get(bs))
        if ser:
            dates, c = ser[0], ser[1]
            d0 = datetime.date.fromisoformat(dates[0])
            bench[mk] = {"s": bs, "n": bn, "d": dates[-1], "chg": changes(c, dates), "d0": dates[0],
                         "dd": [(datetime.date.fromisoformat(x) - d0).days for x in dates], "px": [r4(x) for x in c]}
    for d in active:   # 쉬는 시장의 bench.json 은 옮겨 온 것 그대로
        json.dump(bench, open(os.path.join(out, d, "bench.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    try:
        print(f"[quick] 지수 · 업종 봉 자료 {side_bars(bars_all, active, out)}")
    except Exception as e:  # noqa: BLE001 — 전망 화면의 그래프만 비고 종목 자료는 그대로 나간다
        print(f"::warning::[quick] 지수 · 업종 봉 자료 실패: {e!r}")

    # 덧붙일 것 — 실적일 · 기사 · 공시
    earn = FU.earnings(cache, set(us_syms), first_key("FINNHUB_API_KEY")) if us_syms else {}
    titles = load_titles(a.news)
    cut = str(datetime.date.today() - datetime.timedelta(days=NEWS_DAYS))
    disc = {"days": {}}
    if kr_syms:
        disc = dart_list(os.path.join(cache, "dart_list.json"), {m["file"] for m in metas if m["m"] == "KR"})
        json.dump(disc, open(os.path.join(cache, "dart_list.json"), "w", encoding="utf-8"), ensure_ascii=False)
    import collect_kr_dart as KD
    disc_by = KD.filings_by_code(disc)
    lap("실적일 · 기사 · 공시 목록")

    fresh = carried = missing = 0
    stats = {"short": 0, "halted": 0, "earn": 0, "news": 0, "disc": 0}
    files = {}
    for m in metas:
        path = os.path.join(out, m["dir"], m["file"] + ".json")
        if m["sym"] in got:
            dates, c, v, hi_s, lo_s, op_s = got[m["sym"]]
            f = stock_file(m, dates, c, v, hi_s, lo_s, newest, op_s)
            if m["dir"] in COMPACT:   # 봉 자료 = 2년 정확한 값 한 칸(cb) — 종목 화면 · 관심 탭이 같이 읽는다. 옛 칸(ob · hb · lb · vs · vu, 1년 어림값)은 뺀다
                cb = CP.pack(CC.rows(bars_all.get(m["sym"]), 0 if m["m"] == "KR" else 2), 0 if m["m"] == "KR" else 2)
                if cb:
                    f["cb"] = cb
                    for k in ("ob", "hb", "lb", "vs", "vu"):
                        f.pop(k, None)
            if m["m"] == "US":   # 배당 [[배당락일, 1주당 달러]] — 최근 1년, 모의투자 정산이 읽는다(한국은 배당 공시 기록)
                dv = [[b["day"], round(b["div"], 6)] for b in bars_all.get(m["sym"]) or [] if b.get("div") and b["day"] >= dates[0]]
                if dv:
                    f["dv"] = dv
            fresh += 1
        elif prev and os.path.exists(os.path.join(prev, m["dir"], m["file"] + ".json")):
            f = json.load(open(os.path.join(prev, m["dir"], m["file"] + ".json"), encoding="utf-8"))
            f["carried"] = True   # 오늘 못 받아 전날 값 — 기준일이 다르게 보인다
            carried += 1
        else:
            missing += 1
            continue
        if m["m"] == "US":
            nxt = next((x for x in earn.get(m["sym"]) or [] if x["day"] >= str(datetime.date.today())), None)
            f["earn"] = {"date": nxt["day"], "hour": nxt.get("when") or ""} if nxt else None
            f["news"] = [] if m.get("full") else news_for(m["en"], titles, cut)
        else:
            f["disc"] = disc_by.get(m["file"], [])
        for k in ("short", "halted"):
            stats[k] += f.get("status") == k
        stats["earn"] += bool(f.get("earn"))
        stats["news"] += bool(f.get("news"))
        stats["disc"] += bool(f.get("disc"))
        files[m["sym"]] = f
        json.dump(f, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    lap("가격 파일")
    # 화면 조각 — 정식 렌더러 그대로 (full_us · full_kr)
    rel = lambda s, e, mk: RQ.related({"s": s, "sec": e.get("sector"), "m": mk}, full)  # noqa: E731
    xtra = lambda s: RQ.extra_cards(files[s]) if s in files else ""  # noqa: E731
    pages = {}
    import quick_records as QR
    bag = QR.new_bag() if a.records else None   # 판정 기록 — 화면을 만든 종목만, 바뀐 것만 (quick_records)
    try:   # 기업 소개 두 문장 — 하루 상한만큼 만들고(Gemini lite 하루 25회까지), 만든 것은 정식 렌더러 ABOUT 표에. 실패해도 화면은 나간다
        import company_intro as CI
        if not a.limit:
            CI.run(cache, ref, only=only or None)
        print(f"[quick] 기업 소개 {CI.apply(cache)}종목")
    except Exception as e:  # noqa: BLE001
        print(f"::warning::[quick] 기업 소개 건너뜀: {e!r}")
    lap("기업 소개")
    try:
        if not us_syms:
            raise LookupError("미국은 이번 실행에서 쉼")
        q_us = [s for s in us_syms if not ref["us"][s].get("full")]
        bar_day = (bars_all.get("SPY") or [{}])[-1].get("day") or str(datetime.date.today())
        det = FU.details(cache, q_us, bar_day, earn)
        lap("미국 상세 값")
        sec = FU.sec_tables(cache, q_us)
        lap("미국 SEC 표")
        hist = FU.history(cache, q_us)
        fred = FU.fred(cache)
        macro = FU.macro_rows_from(a.calendar) if a.calendar else None
        lap("미국 기록 · FRED · 일정")
        filings = FU.edgar(cache, q_us, [s for s in us_syms if ref["us"][s].get("full")])   # 정식 종목은 기록 전용 파일로만
        lap("미국 SEC 공시")
        qn, qs = FU.load_news(a.qnews)
        print(f"[quick] 간단 종목 뉴스 {len(qn)}건 · 요약 {len(qs)}건" + ("" if qn else " — 없음, `이름이 나온 기사` 카드로"))
        for s, h in FU.build(ref["us"], bars_us, earn, det, sec, hist, fred, macro=macro, only=set(us_syms),
                             related=lambda s, e: rel(s, e, "US"), radar_dir=a.radar or None, extra_today=xtra, news=qn, summaries=qs, filings=filings, records=bag).items():
            pages[("us", s)] = h
        lap("미국 화면")
    except LookupError as e:
        print(f"[quick] {e}")
    except Exception as e:  # noqa: BLE001 — 한 시장이 통째로 실패해도 다른 시장 · 가격 파일은 나간다
        print(f"::warning::[quick] 미국 화면 실패: {e!r}")
    try:
        if not kr_syms:
            raise LookupError("한국은 이번 실행에서 쉼")
        q_kr = [s for s in kr_syms if not ref["kr"][s].get("full")]
        flows = FU._load(os.path.join(EXP, "kr-stocks", "data", "flows.json"), {})
        hist_full = FU._load(os.path.join(EXP, "kr-stocks", "data", "history.json"), {})
        det = FK.details(cache, q_kr)
        lap("한국 상세 값")
        dd = FK.dart(cache, q_kr)
        lap("한국 DART")
        hq = FK.history(cache, q_kr)
        caps = kr_caps(cache, ref["kr"], bars_kr, kr_syms)
        lap("한국 기록 · 시총")
        FK.earn_kr(cache, ref["kr"], q_kr, key=first_key("DART_API_KEY"))
        lap("한국 잠정실적 날짜")
        us_earn = (FU._load(os.path.join(cache, "earn_us.json"), {}) or {}).get("rows") or {}   # 미국 간단 실행(아침)이 받아 둔 실적 달력 — 새로 부르지 않는다
        try:   # 잠정실적 숫자 — 7일 공시 목록에 잠정실적 줄이 보인 회사만 원문 1회, 캐시에 없는 회사는 처음 한 번 목록(하루 60곳). AI 0
            import dart_prelim
            cmap = (FU._load(os.path.join(cache, "kr", "dart_corp.json"), {}) or {}).get("map") or {}
            render_kr_mod = sys.modules.get("render_kr")
            pre = dart_prelim.run([s.split(".")[0] for s in q_kr], cmap, disc_by, cache_path=os.path.join(cache, "kr", "dart_prelim.json"))
            if render_kr_mod:
                render_kr_mod.PRELIM.clear()
                render_kr_mod.PRELIM.update(pre)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::[quick] 잠정실적 건너뜀: {e!r}")
        lap("한국 잠정실적 숫자")
        for c, h in FK.build(ref["kr"], bars_kr, flows, hist_full, det, dd, hq, only=set(kr_syms),
                             related=lambda s, e: rel(s, e, "KR"), extra_today=None, caps=caps, us_earn=us_earn,
                             disc=lambda s: (files.get(s) or {}).get("disc") or [], records=bag).items():   # 최근 공시 = 기업 탭 끝
            pages[("kr", c)] = h
        lap("한국 화면")
    except LookupError as e:
        print(f"[quick] {e}")
    except Exception as e:  # noqa: BLE001
        print(f"::warning::[quick] 한국 화면 실패: {e!r}")
    try:   # 최근 7일 상승 · 하락 뉴스 = 종목 파일 `good` · `bad` 칸 — MY 보유 종목의 `상승 요인` · `하락 요인` 줄이 읽는다. 전날 파일을 옮긴 종목도 오늘 것으로 바꾼다
        import down_news as DN
        now, ways = datetime.datetime.now(datetime.timezone.utc), {}
        if us_syms:   # 정식 종목 = 미국 모은 기사, 나머지 = 간단 종목 뉴스
            q_news, q_sum = FU.load_news(a.qnews)
            r_sum = {k: v.get("lines") or [] for k, v in FU._load(os.path.join(a.radar, "news_summaries.json"), {}).items()} if a.radar else {}
            r_news = next((x for x in (FU._load(p, {}) for p in a.news if os.path.basename(p) == "radar.json") if x), {})
            ko = FU.RP.R.rr.SOURCE_KO
        for key, way in (("good", "positive"), ("bad", "negative")):
            got_w = ways.setdefault(key, {})
            if us_syms:
                q_way, r_way = DN.us(q_news, q_sum, now, ko, way), DN.us(r_news, r_sum, now, ko, way)
                got_w.update({s: (r_way if ref["us"][s].get("full") else q_way).get(s) for s in us_syms})
            if kr_syms:
                import render_kr
                k_way = DN.kr(render_kr, [s.split(".")[0] for s in kr_syms], now, way)
                got_w.update({s: k_way.get(s.split(".")[0]) for s in kr_syms})
        for m in metas:
            f = files.get(m["sym"])
            if f is None:
                continue
            for key, got_w in ways.items():
                f.pop(key, None)
                if got_w.get(m["sym"]):
                    f[key] = got_w[m["sym"]]
            json.dump(f, open(os.path.join(out, m["dir"], m["file"] + ".json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print("[quick] 7일 뉴스 — " + " · ".join(f"{n} {sum(1 for x in ways[k].values() if x)}종목" for k, n in (("good", "상승"), ("bad", "하락"))))
    except Exception as e:  # noqa: BLE001 — 덤, 가격 파일 · 화면은 나간다
        print(f"::warning::[quick] 7일 상승 · 하락 뉴스 건너뜀: {e!r}")
    lap("상승 · 하락 뉴스")
    if bag is not None:
        os.makedirs(a.records, exist_ok=True)
        QR.save(a.records, bag["rows"], bag["done"])
        lap("판정 기록")
    if a.records:   # 그날 받은 값 = 기록(바뀐 항목만) — 덮어쓰는 저장값(상세 값 · 재무 · 실적 · FRED · 공시 숫자 · 주식 수 · 시총)
        import day_records as DR
        j = lambda *p: os.path.join(cache, *p)  # noqa: E731
        DR.record_files(a.records, "values/quick", "quick", [
            (j("detail_cache.json"), "us_detail", 2, "stocks"), (j("kr", "detail_cache.json"), "kr_detail", 2, "stocks"),
            (j("sec_us.json"), "us_sec", 2, None, ("day",)), (j("earn_us.json"), "us_earn_day", 1, "rows"),
            (j("fred_us.json"), "us_fred", 1, None, ("fetched",)),
            (j("kr", "dart_prelim.json"), "kr_prelim"), (j("kr", "dart_fin_all.json"), "kr_fin", 2),
            (j("kr", "dart_earn.json"), "kr_earn_day", 1, "days"), (j("kr", "dart_shares.json"), "kr_shares"),
            (j("kr", "cap_rank.json"), "kr_cap", 1, "caps")])
        lap("그날 값 기록")
    for sym, (name, _sec, url) in full.items():   # 정식 종목 = 종목 분석으로 넘기는 조각
        d = "kr" if sym.endswith((".KS", ".KQ")) else "us"
        if d in active:
            pages[(d, sym.split(".")[0])] = RQ.redirect(name, url)
    reused = 0
    for m in metas:   # 오늘 화면을 못 만든 종목 = 전날 조각 그대로
        key = (m["dir"], m["file"])
        if key not in pages and prev and os.path.exists(os.path.join(prev, m["dir"], m["file"] + ".html")):
            h = open(os.path.join(prev, m["dir"], m["file"] + ".html"), encoding="utf-8").read()
            if late_day.get(m["dir"]):   # 오늘 다른 종목보다 날짜가 이르면 늦음 상자
                h = dk.mark_stamp_late(h, dk.kst_close_day(late_day[m["dir"]], "US" if m["dir"] == "us" else "KR"))
            pages.setdefault(key, h)
            reused += 1
    for (d, k), h in pages.items():
        if d in COMPACT:
            h = SC.compact(CP.detach(h, cb_of(out, d, k)))
        open(os.path.join(out, d, k + ".html"), "w", encoding="utf-8").write(h)
    for d in sorted(COMPACT & active):
        share_styles(out, d, prev)

    total = len(metas)
    for d in sorted(active):
        n = [m for m in metas if m["dir"] == d]
        hs = [os.path.getsize(os.path.join(out, d, x)) for x in os.listdir(os.path.join(out, d)) if x.endswith(".html")]
        version = {"built": datetime.datetime.now(KST).isoformat(timespec="minutes"), "date": newest, "n": len(n),
                   "pages": len(hs), "fresh": sum(1 for m in n if m["sym"] in got)}
        json.dump(version, open(os.path.join(out, d, "version.json"), "w", encoding="utf-8"), ensure_ascii=False)
        tot = sum(os.path.getsize(os.path.join(out, d, x)) for x in os.listdir(os.path.join(out, d)))
        print(f"[quick] {d}: 화면 조각 {len(hs)}개 평균 {sum(hs) // max(1, len(hs)) // 1024}KB · 폴더 합계 {tot // 1024 // 1024}MB")
    print(f"[quick] 일봉 {secs}초 · 받음 {fresh}/{total} · 전날 값 {carried} · 없음 {missing} · 전날 조각 {reused} · 기준일 {newest} · 전체 {round(time.time() - t0)}초")
    print(f"[quick] 1년 미만 {stats['short']} · 거래정지 {stats['halted']} · 실적일 {stats['earn']} · 기사 {stats['news']} · 공시 {stats['disc']}")
    # 옛: 오늘 받은 종목이 90% 밖이면 통째로 안 올림 → 받은 종목은 오늘 값, 못 받은 종목은 전날 값 + 늦음 상자로 올린다.
    # 막는 것은 올리면 페이지가 사라질 때뿐 — 오늘 값도 전날 값도 없는 종목이 10% 넘으면(지난 결과를 못 읽은 날 등) 지난 배포를 그대로 둔다
    if fresh < total * MIN_SHARE:
        try:
            import notify
            notify.event("수집 실패", f"간단 종목 일봉 {fresh}/{total} — 못 받은 {carried}종목은 전날 값 · 늦음 상자로 올림" + (f", 없음 {missing}" if missing else ""))
        except Exception as e:  # noqa: BLE001
            print(f"::warning::[quick] 알림 실패: {e!r}")
    if fresh + carried < total * MIN_SHARE:
        print(f"[quick] 오늘 값 · 전날 값이 다 없는 종목이 {missing}개 — 올리면 페이지가 사라져 올리지 않는다")
        sys.exit(3)


if __name__ == "__main__":
    main()
