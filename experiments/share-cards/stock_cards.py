"""종목 · ETF 공유 카드 — 종목 이름 · 종가 · 등락 · 로고 + 상승한 날은 상승이, 하락한 날은 하락이. AI 0.

    python experiments/share-cards/stock_cards.py --qd /tmp/qd --names /tmp/cfp/names.json --out /tmp/card   # quick-data.yml 이 하루 두 번
    python experiments/share-cards/stock_cards.py --mock                                                       # 목업 output/mock_share_stocks.html

- 파일 이름 = 종목 페이지 주소 이름(/p/<이름>.html → <이름>.jpg). 테마 공유 버튼이 주소로 찾는다.
- base/<이름>.jpg = 가격 없는 카드(이름 · 코드 · 로고 · 캐릭터) — 주소를 붙여넣은 미리보기(og:image)용. 카톡이 며칠 기억하므로 가격을 넣지 않는다. 없는 것만 그린다.
  index.json = base 가 있는 이름 목록 — share_img.with_stock 이 읽고 페이지 본문에 그림 한 줄을 단다.
- 값 = 종목 목록 파일({us|kr}/_lists.json, 마지막 종가) · ETF 는 목록에 없어 야후 일봉 한 묶음.
- 캐릭터 자세 = 증시 전망에서 고른 컷(share_cards.UPS · DOWNS) 가운데 종목 · 날짜마다 무작위.
- 날짜 = 한국 시간. 카톡에 보낸 카드는 남으므로 언제 가격인지 꼭 적는다.
"""
import argparse
import base64
import concurrent.futures as cf
import functools
import html
import json
import os
import random
import sys
import tempfile
import time

import share_cards as S

sys.path.insert(0, S.EXP)
import design_kit as dk  # noqa: E402

PAGES = "https://alpha-scope.pages.dev/"
RED, BLUE, FLAT = "#D93025", "#1A73E8", "#111"
BATCH = 16


def get(url):
    import requests
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    return r


def load(path, url):
    """이번 실행이 만든 파일, 없으면 지금 올라가 있는 것."""
    if path and os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    return get(PAGES + url).json()


def day_text(day, market):
    return dk.kst_close_day(day, market.upper()) + (" 새벽 종가" if market == "us" else " 종가")


def etf_rows(names):
    """ETF 마지막 종가 · 등락 — 야후 일봉 한 묶음. 값이 없는 것은 뺀다(카드 없음 → 공유는 공용 그림)."""
    import etf_universe as E
    import yfinance as yf
    by = {n["t"]: n for n in names if n.get("x")}
    syms = [s for s in E.US_SYMS + E.KR_SYMS if E.key(s).upper() in by]
    close = yf.download(syms, period="10d", auto_adjust=False, progress=False)["Close"]
    out = []
    for s in syms:
        c = close[s].dropna() if s in close else []
        if len(c) < 2:
            continue
        n, m = by[E.key(s).upper()], "kr" if s.endswith(".KS") else "us"
        out.append({"t": n["t"], "n": n["n"], "u": n["u"], "lg": n.get("lg"), "m": m, "p": float(c.iloc[-1]), "r": round((c.iloc[-1] / c.iloc[-2] - 1) * 100, 2), "d": str(c.index[-1])[:10]})
    return out


def rows(qd=None, names=None):
    out = []
    for m in ("us", "kr"):
        d = load(qd and os.path.join(qd, m, "_lists.json"), f"{m}/_lists.json")
        out += [{**r, "m": m, "d": d["d"]} for r in d["rows"] if r.get("p") and "?" not in r["u"]]
    try:
        out += etf_rows(load(names, "names.json")["stocks"])
    except Exception as e:  # noqa: BLE001 — ETF 값이 없어도 종목 카드는 나간다
        print(f"::warning::[종목 카드] ETF 종가 못 받음 — ETF 카드 없음: {str(e)[:150]}")
    for r in out:
        r["slug"] = r["u"].rsplit("/", 1)[-1].removesuffix(".html")
    return out


@functools.lru_cache(None)
def logo(name):
    """로고 → data 주소(카드마다 다시 받지 않고, 그림이 비지 않게). 못 받으면 None = 코드 글자."""
    for _ in range(3):
        try:
            return f"data:{'image/svg+xml' if name.endswith('.svg') else 'image/jpeg'};base64," + base64.b64encode(get(S.LOGOS + name).content).decode()
        except Exception:  # noqa: BLE001
            time.sleep(1)
    return None


@functools.lru_cache(None)
def local(*path):
    return S.uri(os.path.join(S.EXP, *path), "image/svg+xml" if path[-1].endswith("svg") else "image/webp")


def wide(s):
    return sum(1 if ord(x) > 255 else .6 for x in s)


def name_lines(n):
    """긴 이름만 낱말 사이에서 두 줄."""
    w = n.split(" ")
    if wide(n) <= 10 or len(w) < 2:
        return [n]
    k = min(range(1, len(w)), key=lambda i: max(wide(" ".join(w[:i])), wide(" ".join(w[i:]))))
    return [" ".join(w[:k]), " ".join(w[k:])]


def base_card(r):
    """가격 없는 카드 — 바뀌지 않으므로 자세도 종목마다 고정."""
    ls = name_lines(r["n"])
    size = int(min(100 if len(ls) == 1 else 72, 590 / (max(map(wide, ls)) * .92)))
    left = f'<div style="font-size:{size}px">{"<br>".join(map(html.escape, ls))}</div><div style="font-size:44px;font-weight:600;color:#64748B;letter-spacing:0;margin-top:12px">{html.escape(r["t"])}</div>'
    return frame(r, S.GRAY, left, random.Random(r["slug"]).choice(S.UPS + S.DOWNS), "")


def card(r):
    chg = r.get("r")
    up = chg > 0 if chg else None
    ink = RED if up else FLAT if up is None else BLUE
    cuts = S.UPS + S.DOWNS if up is None else S.UPS if up else S.DOWNS
    cut = random.Random(f'{r["slug"]} {r["d"]}').choice(cuts)
    ls = name_lines(r["n"])
    size = int(min(84 if len(ls) == 1 else 62, 590 / (max(map(wide, ls)) * .92)))
    price = f'${r["p"]:,.2f}' if r["m"] == "us" else f'{r["p"]:,.0f}<span style="font-size:58px;font-weight:600">원</span>'
    pct = "" if chg is None else f'{"" if up is None else "▲ " if up else "▼ "}{abs(chg):.2f}%'
    left = (f'<div style="font-size:{size}px">{"<br>".join(map(html.escape, ls))}</div>'
            f'<div style="font-size:92px;margin-top:10px;color:{ink}">{price}</div>'
            f'<div style="font-size:54px;color:{ink};margin-top:4px;letter-spacing:0">{pct}</div>')
    return frame(r, S.GRAY if up is None else S.WARM if up else S.COOL, left, cut, day_text(r["d"], r["m"]))


def frame(r, bg, left, cut, day):
    """카드 틀 — 왼쪽 글자 · 오른쪽 캐릭터에 겹친 로고(없으면 코드 글자) · 아래 날짜."""
    lg = r.get("lg") and logo(r["lg"])
    pic = f'<img src="{lg}" style="width:100%;height:100%;object-fit:cover">' if lg else f'<b style="font-size:{int(min(56, 150 / (len(r["t"]) * .7)))}px;color:#475569">{html.escape(r["t"])}</b>'
    return (f'<div class="c" style="background:{bg}"><div class="t" style="line-height:1.2">{left}</div>'
            f'<img class="l" src="{local("..", "pwa", "logo_newfact.svg")}">'
            f'<div style="position:absolute;right:72px;bottom:52px;height:38px;line-height:38px;font-size:28px;font-weight:600;color:#64748B">{day}</div>'
            f'<img class="h" src="{local("course", "chars", cut + ".webp")}" style="right:72px;top:72px;width:306px;height:306px">'
            f'<div class="g" style="right:248px;top:260px;width:187px;height:187px;box-shadow:0 0 0 9px #fff">{pic}</div></div>')


def draw(rs, out, one_card=card):
    """카드 전부 → out/<주소 이름>.jpg (800×400). 한 묶음이 실패하면 한 번 더, 그래도 안 되면 그 묶음만 뺀다."""
    os.makedirs(out, exist_ok=True)
    with cf.ThreadPoolExecutor(16) as ex:
        list(ex.map(logo, {r["lg"] for r in rs if r.get("lg")}))

    def one(batch):
        with tempfile.TemporaryDirectory() as d:
            for k in (1, 2):
                try:
                    S.shoot([(r["slug"], r) for r in batch], d, draw=lambda c: one_card(c[1]), width=800)
                    break
                except Exception as e:  # noqa: BLE001
                    if k == 2:
                        print(f"::warning::[종목 카드] {batch[0]['slug']} 묶음 {len(batch)}장 못 그림: {str(e)[:120]}")
                        return 0
            for r in batch:
                os.replace(os.path.join(d, f"share_{r['slug']}.jpg"), os.path.join(out, r["slug"] + ".jpg"))
        return len(batch)
    with cf.ThreadPoolExecutor(min(4, os.cpu_count() or 2)) as ex:
        return sum(ex.map(one, [rs[i:i + BATCH] for i in range(0, len(rs), BATCH)]))


def mock(rs):
    """상승 · 하락 · 그대로 · 긴 이름 · 로고 없는 종목 · ETF 를 섞은 목업."""
    by = {r["t"]: r for r in rs}
    pick = [by[t] for t in ("NVDA", "AAPL", "GOOGL", "MSFT", "TSLA", "AVGO", "005930", "000660", "267260", "247540", "068270", "035420", "QQQ", "SPY", "069500", "381180", "ARE", "DD") if t in by]
    pick += [r for r in rs if r.get("r") == 0][:2]
    body = ""
    with tempfile.TemporaryDirectory() as d:
        draw(pick, d)
        draw(pick[:6], os.path.join(d, "base"), base_card)
        pic = lambda p: f'<img alt="" src="data:image/jpeg;base64,{base64.b64encode(open(os.path.join(d, p + ".jpg"), "rb").read()).decode()}">'   # noqa: E731
        for title, g in (("상승이", [r for r in pick if (r.get("r") or 0) > 0]), ("하락이", [r for r in pick if (r.get("r") or 0) < 0]), ("등락 없는 날", [r for r in pick if not r.get("r")])):
            body += f"<h2>{title}</h2><div class=w>" + "".join(pic(r["slug"]) for r in g) + "</div>"
        body += "<h2>주소를 붙여넣을 때 (가격 없음)</h2><div class=w>" + "".join(pic("base/" + r["slug"]) for r in pick[:6]) + "</div>"
    p = os.path.join(S.OUT, "mock_share_stocks.html")
    open(p, "w", encoding="utf-8").write(
        "<!doctype html><html lang=ko><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>종목 공유 카드</title><style>"
        "body{max-width:1080px;margin:auto;padding:24px 16px 60px;font-family:-apple-system,'Apple SD Gothic Neo',sans-serif;color:#111;background:#fff}h1{font-size:24px;margin:0}h2{font-size:20px;margin:36px 0 12px}"
        ".w{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}img{display:block;width:100%;border-radius:14px}</style>"
        f"<h1>종목 공유 카드</h1>{body}</html>")
    print("[종목 카드] 목업", p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--qd")
    ap.add_argument("--names")
    ap.add_argument("--out")
    ap.add_argument("--mock", action="store_true")
    a = ap.parse_args()
    if not (a.out or a.mock):
        ap.error("--out 이나 --mock")
    rs, t = rows(a.qd, a.names), time.time()
    if a.mock:
        return mock(rs)
    n = draw(rs, a.out)
    base = os.path.join(a.out, "base")
    new = [r for r in rs if not os.path.exists(os.path.join(base, r["slug"] + ".jpg"))]
    b = draw(new, base, base_card) if new else 0
    json.dump(sorted(f[:-4] for f in os.listdir(base) if f.endswith(".jpg")), open(os.path.join(a.out, "index.json"), "w"))
    size = sum(os.path.getsize(os.path.join(p, f)) for p, _, fs in os.walk(a.out) for f in fs) / 1e6
    print(f"[종목 카드] {n}/{len(rs)}장 · 가격 없는 카드 새로 {b}/{len(new)}장 · {size:.0f}MB · {time.time() - t:.0f}초 · 로고 없음 {sum(not (r.get('lg') and logo(r['lg'])) for r in rs)}")
    if n < len(rs) * .9:
        sys.exit(1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
