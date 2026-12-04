"""종목 페이지 `오늘 달라진 것` 카드 — 목업. AI 0 · 새 수집 0(야후 일봉 · 이미 받은 목표가 이력만).

    python experiments/stock-today/mock_stock_today.py   → output/mock_today_<종목>.html

기존 종목 목업(kr-stocks · stock-radar output/mock_*.html)을 읽어, 요약 · 그래프 밑 · 탭 위(`<h2 data-tab="오늘"` 앞)에 카드 하나를 끼운다.
숫자는 그 목업의 기준일 종가까지의 일봉으로 계산한다. 줄은 사실만(검증 문장 없음).
지켜보는 일곱 가지 = 평소 범위 밖 하락 · 최고가 대비 구간 · 증권사 목표가 하향 · 매출 감소 실적 · 실적 발표 임박 · 연관 회사 실적 임박 · 시장.
`이번 주` = 달력 주(월 ~ 기준일). 오늘 · 이번 주 단추는 목업 안 작은 스크립트 — 발행 때는 테마 JS 로 옮긴다.
"""
import datetime as dt
import html as H
import math
import os
import pickle
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments"))
import design_kit as dk  # noqa: E402

OUT = os.path.join(HERE, "output")
RISK = os.path.join(ROOT, "data", "store", "stock_risk")
WD = "월화수목금토일"

# (시장, 티커, 이름, 원본 목업, 기준일 = 원본 목업의 종가일)
PAGES = [
    ("kr", "005930.KS", "삼성전자", "kr-stocks/output/mock_005930.html", "2026-11-24"),
    ("kr", "000660.KS", "SK하이닉스", "kr-stocks/output/mock_000660.html", None),
    ("us", "NVDA", "엔비디아", "stock-radar/output/mock_NVDA.html", "2026-10-30"),
    ("us", "TSLA", "테슬라", "stock-radar/output/mock_TSLA.html", "2026-10-30"),
]
ZONES = [(-0.10, "10%"), (-0.20, "20%"), (-0.30, "30%")]


def bars(sym, end):
    import yfinance as yf
    d = yf.download(sym, start="2023-01-01", end=(pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
                    auto_adjust=False, progress=False, multi_level_index=False)
    d.index = pd.to_datetime(d.index).tz_localize(None).normalize()
    return d.dropna(subset=["Close"])


def zscores(close):
    r = np.log(close / close.shift(1)).values
    var, z = None, np.full(len(r), np.nan)
    for i in range(1, len(r)):
        if np.isnan(r[i]):
            continue
        if var:
            z[i] = r[i] / math.sqrt(var)
        var = r[i] ** 2 if var is None else 0.94 * var + 0.06 * r[i] ** 2
    return pd.Series(z, close.index)


def zone_of(x):
    k = 0
    for i, (cut, _) in enumerate(ZONES):
        if x <= cut:
            k = i + 1
    return k


def regime(c, vix=None):
    ph = (c / c.rolling(252, min_periods=200).max() - 1) * 100
    ma = c.rolling(200).mean()
    bad = (ph.round(1) <= -10.0) | (c < ma)
    if vix is not None:
        bad = bad | (vix.reindex(c.index).ffill(limit=5) >= 30.0)
    return bad


def md(d):
    return f"{d.month}.{d.day}({WD[d.weekday()]})"


def page_text(raw):
    t = re.sub(r"<script.*?</script>", " ", raw, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", H.unescape(t))


def asof_of(text):
    m = re.search(r"(\d+)월 (\d+)일 (?:새벽 )?(?:마감|종가) 기준", text)
    return m


def trading_days_until(day, target):
    return int(np.busday_count(day.date() + dt.timedelta(days=1), target + dt.timedelta(days=1)))


def lines_for(mk, sym, name, text, asof):
    """→ (오늘 줄, 이번 주 줄, 시장 줄들(오늘, 주)) — 줄 = (구분명 html, 값 html, 보조 html)."""
    b = bars(sym, asof)
    b = b[b.index <= asof]
    c, v = b["Close"], b["Volume"]
    day = c.index[-1]
    week0 = day - pd.Timedelta(days=day.weekday())
    wk = c.index[c.index >= week0]
    z = zscores(c)
    avgv = v.shift(1).rolling(20).mean()
    peak = b["High"].rolling(252, min_periods=120).max()   # 화면 `최고가 대비` = 1년 장중 최고가
    dd = c / peak - 1
    rec = re.search(r"지금처럼 (−\d+%) 넘게 내려가면 회복까지 보통 ([\d,]+거래일(?:\([^)]*\))?) 걸렸습니다", text)
    today, week = [], []

    def add(d, row):
        (today if d == day else week).append((d, row))

    for d in wk:   # 1 평소 범위 밖 하락
        i = c.index.get_loc(d)
        if z.iloc[i] <= -2:
            ret = c.iloc[i] / c.iloc[i - 1] - 1
            sub = f"거래량 평소의 {v.iloc[i] / avgv.iloc[i]:.1f}배" if avgv.iloc[i] and v.iloc[i] >= 2 * avgv.iloc[i] else ""
            add(d, (f"평소 하루 움직임의 {abs(z.iloc[i]):.1f}배 하락", f"▼ {abs(ret) * 100:.1f}%", sub, "가격 카드"))
    for d in wk:   # 2 최고가 대비 구간
        i = c.index.get_loc(d)
        a, b_ = zone_of(dd.iloc[i - 1]), zone_of(dd.iloc[i])
        if b_ > a:
            sub = f"지금처럼 {rec.group(1)} 넘게 내려가면 회복까지 보통 {rec.group(2)}" if rec and d == day else ""
            add(d, (f"1년 최고가보다 {ZONES[b_ - 1][1]} 넘게 아래로", f"▼ {abs(dd.iloc[i]) * 100:.1f}%", sub, "가격 범위"))
    if mk == "us":   # 3 증권사 목표가 · 등급 하향
        bk = pickle.load(open(os.path.join(RISK, "broker_us.pkl"), "rb")).get(sym)
        if bk is not None and len(bk):
            x = bk.reset_index()
            x["d"] = pd.to_datetime(x.iloc[:, 0]).dt.normalize()
            for d in wk:
                y = x[x["d"] == d]
                down = int((y["priceTargetAction"].astype(str).str.startswith("Lower") | (y["Action"] == "down")).sum())
                up = int((y["priceTargetAction"].astype(str).str.startswith("Raise") | (y["Action"] == "up")).sum())
                if down:
                    add(d, (f"증권사 {down}곳 목표가 · 등급 내림", f"올림 {up}곳", "", "목표가 변경"))
    # 4 매출 감소 실적 — 이번 목업 기준일 주에 나온 실적 없음(있으면 같은 꼴: `3분기 매출 1년 전보다 n% 줄어듦`)
    m = re.search(r"다음 실적 발표는 (\d+)월 (\d+)일", text)   # 5 실적 발표가 다가옴
    if m:
        y = day.year + (1 if int(m.group(1)) < day.month - 6 else 0)
        t = dt.date(y, int(m.group(1)), int(m.group(2)))
        n = trading_days_until(day, t)
        if 0 < n <= 5:
            typ = re.search(r"평소 하루 \(최근 1년 중앙값\) (±[\d.]+%)", text)
            today.append((day, (f"실적 발표 {n}거래일 뒤", f"{t.month}월 {t.day}일", f"평소 하루 {typ.group(1)}" if typ else "", "다음 실적 발표")))
    sec = re.search(r"(?:함께 보는 회사 일정은\?|미국 연관 종목 일정은\?) \d+곳 앞으로 60일 안에 (.*?)이 실적을 발표합니다", text)   # 6 연관 회사
    if sec:
        by_day = {}
        for nm, mo, da in re.findall(r"([^·()]+?) ?\((\d+)월 (\d+)일\)", sec.group(1)):
            t = dt.date(day.year + (1 if int(mo) < day.month - 6 else 0), int(mo), int(da))
            if 0 < trading_days_until(day, t) <= 5:
                by_day.setdefault(t, []).append(nm.strip())
        for t, nms in sorted(by_day.items()):   # 같은 날 발표하는 회사는 한 줄
            today.append((day, (f"{' · '.join(nms)} 실적 발표 {trading_days_until(day, t)}거래일 뒤", f"{t.month}월 {t.day}일", "", "함께 보는 회사 일정")))
    # 7 시장
    import yfinance as yf
    idx = "SPY" if mk == "us" else "^KS11"
    ic = yf.download(idx, start="2023-01-01", end=(day + pd.Timedelta(days=1)).strftime("%Y-%m-%d"), auto_adjust=False, progress=False, multi_level_index=False)["Close"]
    ic.index = pd.to_datetime(ic.index).tz_localize(None).normalize()
    vix = None
    if mk == "us":
        vix = yf.download("^VIX", start="2023-01-01", end=(day + pd.Timedelta(days=1)).strftime("%Y-%m-%d"), auto_adjust=False, progress=False, multi_level_index=False)["Close"]
        vix.index = pd.to_datetime(vix.index).tz_localize(None).normalize()
    rg = regime(ic, vix)
    mkt = []
    who = "미국 증시(S&P 500)" if mk == "us" else "한국 증시(KOSPI)"
    for d in wk:
        if d in rg.index and rg.loc[d] and not rg.shift(1).fillna(False).loc[d]:
            mkt.append((d, (f"{who}가 조정장으로 바뀜", "", "", "증시 분위기")))
        if vix is not None and d in vix.index and vix.loc[d] > 35 and vix.shift(1).loc[d] <= 35:
            mkt.append((d, (f"시장 충격 국면에 들어감 (VIX {vix.loc[d]:.1f})", "", "", "시장 충격 국면")))
    return day, week0, today, week, mkt


ROW_GO = f'<span style="display:block;color:{dk.SUB};font-size:{dk.TINY};line-height:{dk.LH_TINY};margin-top:2px;">{{go}}에서 보기 ›</span>'


def row_html(d, r, first, with_day):
    nm, val, sub, go = r
    left = (f'<span style="color:{dk.SUB};font-weight:400;">{md(d)}</span> ' if with_day else "") + dk.esc(nm)
    subs = (f'<span style="display:block;color:{dk.SUB};font-size:{dk.TINY};line-height:{dk.LH_TINY};margin-top:2px;">{dk.esc(sub)}</span>' if sub else "")
    val_html = (f'<span style="color:{dk.DOWN};">{dk.esc(val)}</span>' if val.startswith("▼") else dk.esc(val))
    return (f'<span style="{dk.MULTI_ROW}white-space:normal;{"" if first else dk.MULTI_SEP}">'
            f'<span style="display:block;flex:1 1 auto;min-width:0;"><span style="font-weight:700;color:#111;font-size:{dk.NAME};line-height:{dk.LH_CARD};">{left}</span>{subs}'
            f'{ROW_GO.format(go=dk.esc(go))}</span>'
            f'<span style="flex:none;font-weight:700;white-space:nowrap;">{val_html}</span></span>')


def pane(rows, mkt, with_day, empty):
    if not rows and not mkt:
        return f'<span style="display:block;padding:{dk.SEP_GAP - dk.VP - 1}px 12px;color:{dk.SUB};font-size:{dk.TINY};line-height:{dk.LH_TINY};">{empty}</span>'
    out = [row_html(d, r, i == 0, with_day) for i, (d, r) in enumerate(rows)]
    if mkt:
        lab = f'<span style="display:block;padding:12px 12px 0;{dk.MULTI_SEP if out else ""}color:{dk.SUB};font-size:{dk.TINY};line-height:{dk.LH_TINY};">시장</span>'
        out.append(lab + "".join(row_html(d, r, True, with_day) for d, r in mkt))
    return "".join(out)


def card(day, today, week, mkt):
    t_items = [x for x in today]
    t_mkt = [x for x in mkt if x[0] == day]
    w_items = sorted(week + today, key=lambda x: x[0])
    n_today = len({r[3] for _, r in t_items}) + (1 if t_mkt else 0)
    n_week = len({r[3] for _, r in w_items}) + (1 if mkt else 0)
    head = (f"지켜보는 7가지 중 오늘 {n_today}가지가 달라졌습니다" if n_today else "지켜보는 7가지 모두 오늘 달라지지 않았습니다")
    btn = ("box-sizing:border-box;border:1px solid #E2E8F0;border-radius:8px;background:#fff;color:#6B7280;font:inherit;font-size:14px;line-height:20px;"
           "padding:5px 12px;cursor:pointer;")
    tabs = (f'<span style="display:flex;gap:6px;padding:0 12px 12px;">'
            f'<button type="button" data-td-btn="today" style="{btn}">오늘</button>'
            f'<button type="button" data-td-btn="week" style="{btn}">이번 주</button></span>')
    seven = ("지켜보는 7가지 = 평소 범위 밖 하락 · 1년 최고가 대비 · 증권사 목표가 · 매출 · 실적 발표 · 연관 회사 실적 · 시장")
    body = (f'<span style="display:block;padding:{dk.SEP_GAP - dk.VP - 1}px 12px 10px;font-weight:700;color:#111;font-size:{dk.SMALL};line-height:{dk.LH_EMPH};">{head}</span>'
            + tabs
            + f'<span data-td-pane="today" style="display:block;border-top:1px solid #E2E8F0;">{pane(t_items, t_mkt, False, "오늘 달라진 것이 없습니다.")}</span>'
            + f'<span data-td-pane="week" style="display:none;border-top:1px solid #E2E8F0;">{pane(w_items, mkt, True, "이번 주 달라진 것이 없습니다.")}</span>'
            + f'<span style="display:block;border-top:1px solid #E2E8F0;padding:10px 12px;color:{dk.SUB};font-size:{dk.TINY};line-height:{dk.LH_TINY};">{seven}</span>')
    js = ("<script>(function(){var c=document.currentScript.previousElementSibling;function go(k){c.querySelectorAll('[data-td-pane]').forEach(function(p){p.style.display=p.getAttribute('data-td-pane')===k?'block':'none';});"
          "c.querySelectorAll('[data-td-btn]').forEach(function(b){var on=b.getAttribute('data-td-btn')===k;b.style.borderColor=on?'#111':'#E2E8F0';b.style.color=on?'#111':'#6B7280';b.style.fontWeight=on?'700':'400';});}"
          "c.querySelectorAll('[data-td-btn]').forEach(function(b){b.addEventListener('click',function(){go(b.getAttribute('data-td-btn'));});});go('today');})();</script>")
    return f'<div data-td="1" style="margin:0 0 8px;"><span style="{dk.MULTI}">{body}</span></div>{js}'


def main():
    os.makedirs(OUT, exist_ok=True)
    made = []
    for mk, sym, name, src, asof in PAGES:
        p = os.path.join(ROOT, "experiments", src)
        if not os.path.exists(p):
            print(f"[없음] {src}")
            continue
        raw = open(p, encoding="utf-8").read()
        text = page_text(raw)
        if asof is None:
            m = re.search(r"(\d+)월 (\d+)일 [^ ]+ 종가는", text)
            asof = f"2026-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
        day, week0, today, week, mkt = lines_for(mk, sym, name, text, pd.Timestamp(asof))
        when = f"{day.month}월 {day.day}일 {'새벽 마감' if mk == 'us' else '종가'} 기준"
        aside = f'<span style="font-size:{dk.TINY};font-weight:400;color:{dk.NOTE};margin-left:auto;">{when}</span>'
        sec = dk.h2("오늘 달라진 것", line=False, aside=aside) + card(day, today, week, mkt)
        i = raw.find('<h2 data-tab="오늘"')
        out = raw[:i] + sec + raw[i:]
        out = re.sub(r"AIza[0-9A-Za-z_\-]{35}", "__NF_FIREBASE_KEY__", out)   # 옛 원본 목업에 남은 웹 키 → 자리표시(목업 서버가 보낼 때 끼움)
        fn = f"mock_today_{sym.split('.')[0]}.html"
        open(os.path.join(OUT, fn), "w", encoding="utf-8").write(out)
        made.append(fn)
        print(f"{name} {day.date()} · 오늘 {len(today) + sum(1 for x in mkt if x[0] == day)}줄 · 이번 주 {len(today) + len(week) + len(mkt)}줄 → {fn}")
        for d, r in sorted(today + week + mkt, key=lambda x: x[0]):
            print("   ", d.date(), r[0], r[1], r[2])
    return made


if __name__ == "__main__":
    main()
