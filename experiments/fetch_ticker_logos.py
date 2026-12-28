"""종목 로고 받기 — 우리가 다루는 종목만 받아 output/logos 에 두고, gh-pages images/logos 로 올린다.

한국 종목(kr-stocks/universe_kr.py)은 같은 저장소 같은 커밋의 logos/korea/<종목코드> — 키는 005930.KS, 파일은 KR_005930.svg.

출처: MrChartist/global-stock-logos (코드 MIT, 로고 대부분은 TradingView 공개 로고 서비스에서 모은 것).
고정한 커밋에서만 받는다 — 저장소가 바뀌어도 우리 파일은 그대로. 받은 기록은 ref/ticker_logos.json.

운영지침 4-6: 로고는 종목 식별 용도로만, 원래 모양 그대로, 우리 gh-pages 사본만 쓴다.
없는 종목 · 삭제 요청이 온 종목은 design_kit.ticker_logo 가 티커 두 글자 배지로 그린다 (REMOVED 에 넣고 다시 돌린다).

    python experiments/fetch_ticker_logos.py         # 그 뒤 gh-pages 에 images/logos/* 복사 · 푸시
    python experiments/fetch_ticker_logos.py --etf   # ETF 로고만(운용사 로고 사본, 받기 없음) — 2026-11-16
"""

import datetime
import importlib.util
import json
import os
import re
import sys
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "output", "logos")
META = os.path.join(BASE, "ref", "ticker_logos.json")

REPO = "MrChartist/global-stock-logos"
COMMIT = "0f4bf995d9c90d752461ebb7f7604da3290f97a1"   # 2026-10-22 고정
RAW = f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/logos/us/{{sym}}.{{ext}}"   # 대부분 svg, 일부(META · JPM …)는 png 만 있다
RAW_KR = f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/logos/korea/{{sym}}.{{ext}}"   # 한국: 6자리 종목 코드 (2026-10-25)

# 위 묶음의 그림이 틀린 종목 — 다른 곳의 모양으로 {종목: (주소, 색)}. 현대차 자리에 현대코퍼레이션 로고가 들어 있었다(12-28)
FIXED = {"005380.KS": ("https://cdn.jsdelivr.net/npm/simple-icons@13.21.0/icons/hyundai.svg", "#002C5E")}
REMOVED = set()   # 삭제 요청 · 잘못된 로고 — 배지로 돌린다

EXTRA = ["SPY", "QQQ", "SMH", "SOXX", "XLK", "XLY", "XLF", "XLC", "XLE", "XLV", "XLI", "XLP", "XLU", "XLB", "XLRE",
         "TSLA", "NFLX", "PLTR", "COIN", "MSTR", "UBER", "SHOP", "CRM", "ADBE", "QCOM", "TXN", "ARM", "SMCI", "DELL"]

# <img> 로만 쓰므로 스크립트는 돌지 않지만, 받은 파일 자체도 깨끗해야 한다
BAD = re.compile(r"<script|<foreignObject|\son\w+\s*=|javascript:|(?:xlink:)?href\s*=\s*[\"'](?!#)|<!ENTITY|<iframe", re.I)


def _load(name, path):
    sys.path.insert(0, os.path.dirname(path))
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def tickers():
    syms = set(EXTRA)
    u = _load("sr_universe", os.path.join(BASE, "stock-radar", "universe.py"))
    syms |= {c[0] for c in u.CANDIDATES}
    syms |= {s for _, group in u.WATCH for s in group}
    syms |= {v[0] for v in u.SECTOR_ETF.values()} | {u.BENCH}
    t = _load("tm_themes", os.path.join(BASE, "theme-monitor", "themes.py"))
    syms |= {s for th in t.THEMES for _, group in th.get("baskets", []) for s in group}
    y = _load("dr_yahoo", os.path.join(BASE, "daily-report", "collect_yahoo.py"))
    syms |= set(y.HISTORY_UNIVERSE["mega"])
    syms |= {r["sym"] for r in _universe_all().get("us") or []}   # 전체 종목 범위 S&P 500
    return sorted(s for s in syms if re.fullmatch(r"[A-Z][A-Z.\-]{0,6}", s))


def kr_tickers():
    """한국 종목 — yfinance 표기(005930.KS) 그대로 키로 쓴다. 파일 이름은 KR_005930 (미국 숫자 티커와 겹치지 않게)."""
    u = _load("kr_universe", os.path.join(BASE, "kr-stocks", "universe_kr.py"))
    return sorted({c[0] for c in u.CANDIDATES} | {r["sym"] for r in _universe_all().get("kr") or []})   # + 코스피 200 · 코스닥 150 (universe_all)


def _universe_all():
    try:
        with open(os.path.join(BASE, "ref", "universe_all.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "AlphaScope-logos/0.1"})
    return urllib.request.urlopen(req, timeout=30).read()


def fixed_logo(url, color):
    """한 색 모양(24×24) → 다른 로고와 같은 56×56 흰 바탕."""
    d = re.search(r'<path d="([^"]+)"', get(url).decode("utf-8")).group(1)
    return f'<svg width="56" height="56" viewBox="0 0 56 56" xmlns="http://www.w3.org/2000/svg"><path fill="#FFFFFF" d="M0 0h56v56H0z"/><path fill="{color}" transform="translate(9.4 9.4) scale(1.55)" d="{d}"/></svg>'


def main():
    os.makedirs(OUT, exist_ok=True)
    meta, missing = {}, []
    today = datetime.date.today().isoformat()
    jobs = [(s, RAW, [s, s.replace("-", "."), s.replace("-", "")], s) for s in tickers()]
    jobs += [(s, RAW_KR, [s.split(".")[0]], "KR_" + s.split(".")[0]) for s in kr_tickers()]
    for sym, raw, cands, fname in jobs:
        if sym in REMOVED:
            continue
        data = ext = None
        if sym in FIXED:
            with open(os.path.join(OUT, f"{fname}.svg"), "w", encoding="utf-8") as f:
                f.write(fixed_logo(*FIXED[sym]))
            meta[sym] = {"file": f"{fname}.svg", "source": "simple-icons@13.21.0", "fetched": today}
            continue
        for cand in dict.fromkeys(cands):
            for e in ("svg", "png"):
                try:
                    data, ext = get(raw.format(sym=cand, ext=e)), e
                    break
                except Exception:
                    continue
            if data:
                break
        if ext == "svg":
            svg = data.decode("utf-8", "replace")
            if "<svg" not in svg or BAD.search(svg):
                print(f"{sym}: SVG 가 아니거나 위험한 요소가 있어 버림")
                missing.append(sym)
                continue
            svg = re.sub(r"^\s*<!--.*?-->\s*", "", svg, flags=re.S)   # 원본 주석 — 출처는 ref 에 남긴다
            data = svg.replace('fill="#F0F3FA" d="M0 0h56v56H0z"', 'fill="#FFFFFF" d="M0 0h56v56H0z"', 1).encode("utf-8")   # 원본의 연회청 바탕 네모만 흰색 — 그림은 그대로
        elif ext == "png" and data.startswith(b"\xff\xd8\xff"):
            ext = "jpg"   # 출처의 META · JPM · ABBV · PG 는 이름만 .png 인 JPEG — 실제 형식대로 저장 (2026-11-07 P374)
        elif ext == "png" and not data.startswith(bytes([0x89]) + b"PNG"):
            data = None
        if not data:
            missing.append(sym)
            continue
        with open(os.path.join(OUT, f"{fname}.{ext}"), "wb") as f:
            f.write(data)
        meta[sym] = {"file": f"{fname}.{ext}", "source": f"{REPO}@{COMMIT[:7]}", "fetched": today}
    etf_logos(meta)
    _save(meta)
    print(f"로고 {len(meta)}개 받음 · 없음 {len(missing)}: {missing}")


def etf_logos(meta):
    """ETF 로고 = 운용사 로고 사본. 이미 받은 운용사(상장 계열사) 파일을 ETF 이름으로 복사한다 — 새로 받는 것 없음.
    파일 이름 = 테마가 찾는 이름(etf_universe.logo_name): 한국 KR_<코드>, 미국 티커. 운용사 사본이 없는 ETF(뱅가드 등)는 배지 그대로."""
    import shutil
    sys.path.insert(0, BASE)
    import etf_universe as E
    n = 0
    for sym in E.US_SYMS + E.KR_SYMS:
        src = meta.get(E.issuer_logo(sym) or "")
        if not src:
            continue
        ext = src["file"].rsplit(".", 1)[1]
        fname = f"{E.logo_name(sym)}.{ext}"
        shutil.copyfile(os.path.join(OUT, src["file"]), os.path.join(OUT, fname))
        meta[sym] = {"file": fname, "source": f"운용사 로고 = {E.issuer_logo(sym)} 사본 ({src['source']})", "fetched": src["fetched"]}
        n += 1
    print(f"ETF 로고 {n}개 (운용사 로고 사본)")


def _save(meta):
    os.makedirs(os.path.dirname(META), exist_ok=True)
    with open(META, "w", encoding="utf-8") as f:
        json.dump({"_note": "종목 로고 — 식별 용도. 각 로고는 해당 회사의 상표. 출처 MrChartist/global-stock-logos (TradingView 로고 서비스)",
                   "logos": dict(sorted(meta.items()))}, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--etf" in sys.argv:   # 받기 없이 ETF 사본만 — 기존 기록에 더한다
        with open(META, encoding="utf-8") as f:
            m = json.load(f)["logos"]
        etf_logos(m)
        _save(m)
    else:
        main()
