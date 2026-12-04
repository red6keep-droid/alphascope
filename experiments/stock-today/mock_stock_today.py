"""종목 페이지 `오늘의 변화` — 목업. 단추를 누르면 캐릭터가 그날 달라진 것만 채팅으로 알려 준다(차트 읽기와 같은 틀). AI 0 · 문장은 파이썬 틀.

    python experiments/stock-today/mock_stock_today.py   → output/mock_today_<종목>.html

기존 종목 목업(kr-stocks · stock-radar output/mock_*.html)의 탭 위(`<h2 data-tab="오늘"` 앞)에 단추 + 닫힌 채팅을 끼운다. 기존 탭 · 카드는 그대로.
무엇을 알리나 = 독자가 흔히 보는 기본 정보(주가 · 거래량 · 차트 자리 · 증시 분위기 · 증권사 목표가 · 일정)가 **어제와 달라진 것**. 방향을 가려 빼지 않고 사실로.
한 주의 마지막 거래일에는 `이번 주 결산`이 같은 채팅에 덧붙는다. 달 · 분기 정보는 새로 나온 날 덧붙는 자리(이 목업 기준일에는 없음).
숫자 = 그 목업 기준일 종가까지의 야후 일봉 · 이미 받은 목표가 이력. 여닫기 = 목업 안 스크립트(data-tc-btn) — 발행 때는 candle_chart.js 클릭 위임에 합친다.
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
import chart_talk as CT  # noqa: E402
import tech_signals as T  # noqa: E402

OUT = os.path.join(HERE, "output")
RISK = os.path.join(ROOT, "data", "store", "stock_risk")

# (시장, 티커, 이름, 원본 목업, 기준일 = 원본 목업의 종가일)
PAGES = [
    ("kr", "005930.KS", "삼성전자", "kr-stocks/output/mock_005930.html", "2026-11-24"),
    ("kr", "000660.KS", "SK하이닉스", "kr-stocks/output/mock_000660.html", "2026-11-24"),
    ("us", "NVDA", "엔비디아", "stock-radar/output/mock_NVDA.html", "2026-10-30"),
    ("us", "TSLA", "테슬라", "stock-radar/output/mock_TSLA.html", "2026-10-30"),
]
ZONES = [(-0.10, "10%"), (-0.20, "20%"), (-0.30, "30%")]
WHO = {"up": "상승이", "down": "하락이", "mid": "분석이"}
HELLO = {"up": "안녕하세요, 상승이예요. {day} 종가까지 **{name}**에서 어제와 달라진 것만 알려 드릴게요.",
         "down": "안녕하세요, 하락이예요. {day} 종가까지 **{name}**에서 어제와 달라진 것만 있는 그대로 알려 드릴게요.",
         "mid": "안녕하세요, 분석이예요. {day} 종가까지 **{name}**에서 어제와 달라진 것만 알려 드릴게요."}
BYE = "오늘의 변화는 여기까지예요. 달라진 사실만 전해 드렸어요. 자세한 숫자는 아래 탭에 그대로 있어요."


def yf_close(sym, end, col=None):
    import yfinance as yf
    d = yf.download(sym, start="2023-01-01", end=(pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
                    auto_adjust=False, progress=False, multi_level_index=False)
    d.index = pd.to_datetime(d.index).tz_localize(None).normalize()
    d = d.dropna(subset=["Close"])
    return d[col] if col else d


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
    return sum(1 for cut, _ in ZONES if x <= cut)


def mood_word(c, vix=None):
    """증시 분위기 한 마디 — 화면 규칙(analyze.market_regime)."""
    ph = round((c.iloc[-1] / c.iloc[-252:].max() - 1) * 100, 1)
    ma = c.iloc[-200:].mean()
    if vix is not None and vix >= 30:
        return "불안 국면"
    return "조정장" if ph <= -10 or c.iloc[-1] < ma else "단기 조정" if ph <= -3 else "상승 추세"


def page_text(raw):
    t = re.sub(r"<script.*?</script>", " ", raw, flags=re.S)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", t)))


def tdays(day, target):
    return int(np.busday_count(day.date() + dt.timedelta(days=1), target + dt.timedelta(days=1)))


def money(mk, v):
    return f"{v:,.0f}원" if mk == "kr" else f"${v:,.2f}"


def ro(word):
    """`…(으)로` — 받침이 있고 ㄹ 이 아니면 으로."""
    j = (ord(word[-1]) - 0xAC00) % 28 if "가" <= word[-1] <= "힣" else 0
    return word + ("으로" if j and j != 8 else "로")


def chg(x, digits=1):
    """부호 있는 % → 채팅 표시(▲ 빨강 · ▼ 파랑)."""
    return f"{{+{abs(x):.{digits}f}%}}" if x > 0 else f"{{-{abs(x):.{digits}f}%}}" if x < 0 else "0.0%"


def talk(mk, sym, name, text, asof):
    b = yf_close(sym, asof)
    b = b[b.index <= asof]
    c, v = b["Close"], b["Volume"]
    day, prev = c.index[-1], c.index[-2]
    ret = (c.iloc[-1] / c.iloc[-2] - 1) * 100
    z = zscores(c).iloc[-1]
    close_txt = money(mk, c.iloc[-1])
    pg = re.search(r"종가는 (\$?[\d,.]+원?)(?:으로|로) 전날보다 ([▲▼]) ?([\d.]+)%", text)   # 원본 목업 요약의 값(장중에 찍은 목업은 확정 종가와 다르다) — 같은 화면의 숫자와 맞춘다
    if pg:
        pret = float(pg.group(3)) * (1 if pg.group(2) == "▲" else -1)
        if abs(pret - ret) > 0.05 and ret:
            z = z * pret / ret
        ret, close_txt = pret, pg.group(1)
    mood = "mid" if abs(z) < 0.3 else "up" if ret > 0 else "down"
    said = []   # (글, 갈래)

    # 1 주가 — 날마다 달라지는 기본 값
    out = abs(z) >= 2
    said.append((f"종가는 **{close_txt}**, 전날보다 {chg(ret, 2)}예요. 이 종목 평소 하루 움직임의 **{abs(z):.1f}배**"
                 + ("라서 평소 범위를 벗어난 날이에요." if out else "로 평소 범위 안이에요."), "주가"))
    # 2 거래량 — 평소(20일 평균)와 다를 때만
    avgv = v.iloc[-21:-1].mean()
    if avgv and (v.iloc[-1] >= CT.VOL_BIG * avgv or v.iloc[-1] <= CT.VOL_SMALL * avgv):
        said.append((f"거래량은 평소(20일 평균)의 **{v.iloc[-1] / avgv:.1f}배**였어요. 평소보다 {'많은' if v.iloc[-1] > avgv else '적은'} 날이에요.", "거래량"))
    # 3 차트 자리 — 1년 최고가 대비 구간 · 평균선을 넘은 날
    peak = b["High"].rolling(252, min_periods=120).max()
    dd = c / peak - 1
    a, n = zone_of(dd.iloc[-2]), zone_of(dd.iloc[-1])
    rec = re.search(r"지금처럼 (−\d+%) 넘게 내려가면 회복까지 보통 ([\d,]+거래일(?:\([^)]*\))?) 걸렸습니다", text)
    if n > a:
        said.append((f"1년 최고가보다 {{-{ZONES[n - 1][1]} 넘게 아래}}로 내려왔어요(지금 {chg(dd.iloc[-1] * 100)})."
                     + (f" 지난 기록에서는 이만큼 내려갔을 때 최고가를 되찾기까지 보통 {rec.group(2)} 걸렸어요." if rec else ""), "차트"))
    elif n < a:
        said.append((f"1년 최고가 대비 {{+{ZONES[a - 1][1]} 안쪽}}으로 올라왔어요(지금 {chg(dd.iloc[-1] * 100)}).", "차트"))
    if b["High"].iloc[-1] >= peak.iloc[-2]:
        said.append(("장중에 {+1년 최고가}를 새로 썼어요.", "차트"))
    up, dn = [], []
    for k in (20, 60, 120, 200):
        m1, m0 = c.rolling(k).mean().iloc[-1], c.rolling(k).mean().iloc[-2]
        if c.iloc[-2] < m0 and c.iloc[-1] >= m1:
            up.append(k)
        elif c.iloc[-2] >= m0 and c.iloc[-1] < m1:
            dn.append(k)
    if up:
        said.append((f"종가가 {' · '.join(f'{k}일' for k in up)} 평균 {{+위}}로 올라섰어요. 어제는 아래였어요.", "차트"))
    if dn:
        said.append((f"종가가 {' · '.join(f'{k}일' for k in dn)} 평균 {{-아래}}로 내려갔어요. 어제는 위였어요.", "차트"))
    # 4 기술지표의 방향 — 카드 답이 어제와 달라졌을 때
    bars = [{"day": d.strftime("%Y-%m-%d"), "open": float(r.Open), "high": float(r.High), "low": float(r.Low), "close": float(r.Close), "volume": float(r.Volume)}
            for d, r in b.iterrows()]
    s1, s0 = T.compute(bars, mk), T.compute(bars[:-1], mk)
    if s1 and s0 and s1["word"] != s0["word"]:
        said.append((f"`기술지표의 방향` 답이 **{s0['word']}**에서 **{ro(s1['word'])}** 바뀌었어요.", "차트"))
    # 5 증시 분위기 — 답이 어제와 달라졌을 때
    ic = yf_close("SPY" if mk == "us" else "^KS11", day, "Close")
    vix = yf_close("^VIX", day, "Close") if mk == "us" else None
    w1 = mood_word(ic, vix.iloc[-1] if vix is not None else None)
    w0 = mood_word(ic.iloc[:-1], vix.iloc[-2] if vix is not None else None)
    idx_nm = "S&P 500" if mk == "us" else "KOSPI"
    if w1 != w0:
        said.append((f"증시 분위기가 **{w0}**에서 **{ro(w1)}** 바뀌었어요. {idx_nm} 기준이에요.", "시장"))
    # 6 증권사 목표가 · 등급 — 오늘 바꾼 곳(미국, 이미 받은 이력)
    if mk == "us" and os.path.exists(os.path.join(RISK, "broker_us.pkl")):
        bk = pickle.load(open(os.path.join(RISK, "broker_us.pkl"), "rb")).get(sym)
        if bk is not None and len(bk):
            x = bk.reset_index()
            y = x[pd.to_datetime(x.iloc[:, 0]).dt.normalize() == day]
            lo = int((y["priceTargetAction"].astype(str).str.startswith("Lower") | (y["Action"] == "down")).sum())
            hi = int((y["priceTargetAction"].astype(str).str.startswith("Raise") | (y["Action"] == "up")).sum())
            if lo or hi:
                said.append((f"오늘 증권사 **{hi}곳**이 목표가나 등급을 {{+올리고}} **{lo}곳**이 {{-내렸어요}}.", "의견"))
    # 7 일정 — 5거래일 안으로 들어온 것
    m = re.search(r"다음 실적 발표는 (\d+)월 (\d+)일", text)
    if m:
        t = dt.date(day.year + (1 if int(m.group(1)) < day.month - 6 else 0), int(m.group(1)), int(m.group(2)))
        k = tdays(day, t)
        if 0 < k <= 5:
            said.append((f"**{name}** 실적 발표가 **{k}거래일 뒤**({t.month}월 {t.day}일)예요.", "일정"))
    sec = re.search(r"(?:함께 보는 회사 일정은\?|미국 연관 종목 일정은\?) \d+곳 앞으로 60일 안에 (.*?)이 실적을 발표합니다", text)
    if sec:
        by_day = {}
        for nm, mo, da in re.findall(r"([^·()]+?) ?\((\d+)월 (\d+)일\)", sec.group(1)):
            t = dt.date(day.year + (1 if int(mo) < day.month - 6 else 0), int(mo), int(da))
            if 0 < tdays(day, t) <= 5:
                by_day.setdefault(t, []).append(nm.strip())
        for t, nms in sorted(by_day.items()):
            said.append((f"함께 보는 회사 **{' · '.join(nms)}**의 실적 발표가 **{tdays(day, t)}거래일 뒤**({t.month}월 {t.day}일)예요.", "일정"))

    lines = [{"text": HELLO[mood].format(day=f"{day.month}월 {day.day}일", name=name), "pic": None, "cut": "hello"}]
    lines += [{"text": t, "pic": None, "cut": None} for t, _ in said]
    if len(said) == 1:
        lines.append({"text": "가격 말고는 어제와 달라진 것이 없어요.", "pic": None, "cut": None})
    # 한 주의 마지막 거래일 → 이번 주 결산
    week = None
    if day.weekday() == 4:
        w0_ = day - pd.Timedelta(days=4)
        wk = c[c.index >= w0_]
        base = c[c.index < w0_].iloc[-1]
        ibase = ic[ic.index < w0_].iloc[-1]
        wret, iret = (c.iloc[-1] / base - 1) * 100, (ic.iloc[-1] / ibase - 1) * 100
        zz = zscores(c)
        outs = int((zz[zz.index >= w0_].abs() >= 2).sum())
        week = [f"금요일이라 **이번 주 결산**도 알려 드릴게요. 한 주 동안 {chg(wret)}, 같은 기간 {idx_nm}{'은' if mk == 'us' else '는'} {chg(iret)}였어요.",
                f"이번 주 종가는 **{money(mk, wk.min())}**에서 **{money(mk, wk.max())}** 사이였어요. 평소 범위를 벗어난 날은 {len(wk)}거래일 중 **{outs}일**이에요."]
        lines.append({"text": week[0], "pic": None, "cut": "mid"})
        lines.append({"text": week[1], "pic": None, "cut": None})
    lines.append({"text": BYE, "pic": None, "cut": "bye"})
    return {"mood": mood, "who": WHO[mood], "lines": lines, "day": day, "n": len(said), "week": bool(week), "said": said}


JS = ("<script>(function(){var b=document.currentScript.previousElementSibling.previousElementSibling,x=b.nextElementSibling;"
      "b.addEventListener('click',function(){var open=x.hidden;x.hidden=!open;b.setAttribute('aria-expanded',open?'true':'false');"
      "b.querySelector('[data-tc-word]').textContent=open?'오늘의 변화 접기':'오늘의 변화';var r=x.querySelectorAll('.ct-row');"
      "for(var i=0;i<r.length;i++){r[i].classList.remove('on');if(open)(function(e,k){setTimeout(function(){e.classList.add('on');},120+k*500);})(r[i],i);}});})();</script>")
BELL = ('<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#111" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M4 11V7a4 4 0 0 1 8 0v4l1.2 1.5H2.8L4 11z"/><path d="M6.6 14a1.5 1.5 0 0 0 2.8 0"/></svg>')


def render(t):
    (bg, bd), cuts = CT.TONE[t["mood"]], dict(zip(("hello", "mid", "bye"), CT.FACE[t["mood"]]))
    rows = "".join(CT.said(x, t["mood"], cuts.get(x["cut"]), x["cut"] == "mid") for x in t["lines"])
    cnt = f'<span style="font-weight:400;color:#6B7280;">{t["n"]}가지{" · 이번 주 결산" if t["week"] else ""}</span>'
    return (CT.CSS + '<div style="margin:14px 5px 6px;">'
            f'<button class="ct-btn" type="button" data-tc-btn aria-expanded="false">{BELL}<span data-tc-word>오늘의 변화</span>{cnt}{CT.ARROW}</button>'
            f'<div class="ct-box" hidden style="--bd:{bd};background:{bg};border:1px solid {bd};">{rows}</div>{JS}</div>')


def main():
    os.makedirs(OUT, exist_ok=True)
    for mk, sym, name, src, asof in PAGES:
        p = os.path.join(ROOT, "experiments", src)
        if not os.path.exists(p):
            print(f"[없음] {src}")
            continue
        raw = open(p, encoding="utf-8").read()
        t = talk(mk, sym, name, page_text(raw), pd.Timestamp(asof))
        i = raw.find('<h2 data-tab="오늘"')
        out = raw[:i] + render(t) + raw[i:]
        out = re.sub(r"AIza[0-9A-Za-z_\-]{35}", "__NF_FIREBASE_KEY__", out)   # 옛 원본 목업에 남은 웹 키 → 자리표시(목업 서버가 보낼 때 끼움)
        fn = f"mock_today_{sym.split('.')[0]}.html"
        open(os.path.join(OUT, fn), "w", encoding="utf-8").write(out)
        print(f"{name} {t['day'].date()} · {t['who']} · {t['n']}가지{' · 주 결산' if t['week'] else ''} → {fn}")
        for x in t["lines"]:
            print("   ", x["text"])


if __name__ == "__main__":
    main()
