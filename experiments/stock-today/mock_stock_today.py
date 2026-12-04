"""종목 페이지 `오늘의 특별한 변화` — 목업. 단추를 누르면 캐릭터가 그날 달라진 것만 채팅으로 알려 준다(차트 읽기와 같은 틀). AI 0 · 문장은 파이썬 틀.

    python experiments/stock-today/mock_stock_today.py fetch   → 발행된 종목 페이지 · 판정 기록을 받아 둔다(data/store/stock_risk, 깃 밖)
    python experiments/stock-today/mock_stock_today.py         → output/mock_today_<종목>.html

원본 = 발행된 종목 페이지의 본문. 탭 위(`<h2 data-tab="오늘"` 앞)에 단추 + 닫힌 채팅을 끼운다. 기존 탭 · 카드는 그대로.
무엇을 알리나 = 그 페이지 카드들의 답(판정 기록)이 **어제와 달라진 것 전부** + 평소 범위를 벗어난 등락 · 몰린 거래량 · 여러 날 연속 · 1년 최고가 대비 자리 · 다가온 일정.
날마다 있는 가격 변화(종가 · 등락)는 말하지 않는다. 방향을 가려 빼지 않고 사실로. 상황별 글 모아 보기 = mock_today_cases.py.
카드 답 = 날마다 쌓는 판정 기록(종목 · 날짜 · 카드 이름 · 답)에서 그 페이지 기준일과 바로 앞 기록을 견준다. 주가 · 거래량 = 페이지에 실린 일봉.
한 주의 마지막 거래일에는 `이번 주 결산`(한 주 등락 · 한 주 사이 답이 달라진 카드)이 같은 채팅에 덧붙는다. 달 · 분기 정보는 새로 나온 날 덧붙는 자리.
여닫기 = 목업 안 스크립트(data-tc-btn) — 발행 때는 candle_chart.js 클릭 위임에 합친다.
"""
import collections
import datetime as dt
import html as H
import json
import math
import os
import re
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments"))
import chart_talk as CT  # noqa: E402
import design_kit as dk  # noqa: E402

OUT = os.path.join(HERE, "output")
RISK = os.path.join(ROOT, "data", "store", "stock_risk")
SITE = "https://www.newfact.app/p/"
STATE_REPO = "red6keep-droid/alphascope-state"
RECORDS = {"kr": ("kr-state", "experiments/kr-stocks/data/records/verdicts/2026.jsonl"),
           "us": ("nvda-state", "experiments/nvda-report/output/state/radar/records/verdicts/2026.jsonl")}

# (시장, 기록의 종목 코드, 이름, 발행 주소 끝)
PAGES = [
    ("kr", "005930.KS", "삼성전자", "samsung-electronics-005930-stock"),
    ("kr", "086790.KS", "하나금융지주", "hana-financial-086790-stock"),
    ("us", "NVDA", "엔비디아", "nvidia-nvda-stock"),
    ("us", "CVX", "셰브론", "chevron-cvx-stock"),
]
ZONES = [(-0.10, "10%"), (-0.20, "20%"), (-0.30, "30%")]
WHO = {"up": "상승이", "down": "하락이", "mid": "분석이"}
HELLO = {"up": "안녕하세요, 상승이예요. {day} 종가까지 **{name}**에서 어제와 달라진 것 가운데 특별한 것만 알려 드릴게요.",
         "down": "안녕하세요, 하락이예요. {day} 종가까지 **{name}**에서 어제와 달라진 것 가운데 특별한 것만 있는 그대로 알려 드릴게요.",
         "mid": "안녕하세요, 분석이예요. {day} 종가까지 **{name}**에서 어제와 달라진 것 가운데 특별한 것만 알려 드릴게요."}
VOL_X, RUN_N = 2, 5   # 거래량 = 평소의 몇 배부터 · 연속 = 며칠부터 말하나
BYE = "오늘의 특별한 변화는 여기까지예요. 달라진 사실만 전해 드렸어요. 자세한 숫자는 아래 탭에 그대로 있어요."


def fetch():
    """발행된 페이지 · 판정 기록 받기 — 기록은 비공개 상태 저장소라 gh 로그인이 있어야 한다."""
    os.makedirs(os.path.join(RISK, "pages"), exist_ok=True)
    for mk, (ref, path) in RECORDS.items():
        r = subprocess.run(["gh", "api", "-H", "Accept: application/vnd.github.raw", f"repos/{STATE_REPO}/contents/{path}?ref={ref}"], capture_output=True)
        if r.returncode:
            print(f"[기록 못 받음] {mk}")
            continue
        open(os.path.join(RISK, f"verdicts_{mk}.jsonl"), "wb").write(r.stdout)
        print(f"기록 {mk} {len(r.stdout):,}바이트")
    for _, _, name, slug in PAGES:
        req = urllib.request.Request(SITE + slug + ".html", headers={"User-Agent": "Mozilla/5.0"})
        raw = urllib.request.urlopen(req, timeout=30).read()
        open(os.path.join(RISK, "pages", slug + ".html"), "wb").write(raw)
        print(f"페이지 {name} {len(raw):,}바이트")


def body_of(raw):
    """발행된 페이지에서 리포트 본문(<div data-design="2" …> 한 덩어리)만."""
    i = raw.find('<div data-design="2"')
    depth, j = 0, i
    for m in re.finditer(r"<(/?)div\b", raw[i:]):
        depth += -1 if m.group(1) else 1
        if not depth:
            j = i + m.end() + raw[i + m.end():].find(">") + 1
            break
    return raw[i:j]


def records(mk, sym):
    """판정 기록 → {기준일(as_of): {카드 이름: (답, 방향)}} (날짜순)."""
    by = collections.defaultdict(dict)
    for line in open(os.path.join(RISK, f"verdicts_{mk}.jsonl"), encoding="utf-8"):
        if sym not in line:
            continue
        r = json.loads(line)
        if r.get("sym") == sym and r.get("label") and r.get("state"):
            by[r["as_of"]][r["label"]] = (r["state"], r.get("direction") or 0)
    return dict(sorted(by.items()))


def zscores(close):
    """그날 등락이 평소 하루 움직임의 몇 배인가(최근에 무게를 더 둔 평균)."""
    var, z = None, [0.0] * len(close)
    for i in range(1, len(close)):
        r = math.log(close[i] / close[i - 1])
        if var:
            z[i] = r / math.sqrt(var)
        var = r * r if var is None else 0.94 * var + 0.06 * r * r
    return z


def zone_of(x):
    return sum(1 for cut, _ in ZONES if x <= cut)


def page_text(raw):
    t = re.sub(r"<script.*?</script>", " ", raw, flags=re.S)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", t)))


def tdays(day, target):
    n, d = 0, day
    while d < target:
        d += dt.timedelta(days=1)
        n += d.weekday() < 5
    return n


def money(mk, v):
    return f"{v:,.0f}원" if mk == "kr" else f"${v:,.2f}"


def iga(word):
    """`…이/가`."""
    return word + ("이" if "가" <= word[-1] <= "힣" and (ord(word[-1]) - 0xAC00) % 28 else "가")


def chg(x, digits=1):
    """부호 있는 % → 채팅 표시(▲ 빨강 · ▼ 파랑)."""
    return f"{{+{abs(x):.{digits}f}%}}" if x > 0 else f"{{-{abs(x):.{digits}f}%}}" if x < 0 else "0.0%"


def ans(state, direction):
    """카드 답 → 채팅 표시. 답에 붙어 있는 방향 그대로 색만(오름 쪽 빨강 · 내림 쪽 파랑)."""
    w = state.lstrip("▲▼ ")
    return f"{{+{w}}}" if direction > 0 else f"{{-{w}}}" if direction < 0 else f"**{w}**"


def moved(a, b):
    """두 날의 카드 답을 견줘 달라진 것 — [(카드 이름, 앞 답, 뒤 답)]. 두 날 모두 있는 카드만."""
    return [(k, a[k], b[k]) for k in b if k in a and a[k][0] != b[k][0]]


def talk(mk, sym, name, body, asof=None):
    """asof(YYYY-MM-DD) = 그날 종가까지만 보고 말한다(지난 날 다시 보기). 없으면 페이지의 마지막 거래일."""
    text = page_text(body)
    bars = json.loads(H.unescape(re.search(r'data-candle="([^"]+)"', body).group(1)))["bars"]   # [날짜, 시가, 고가, 저가, 종가, 거래량]
    past = bool(asof) and asof < bars[-1][0]
    if asof:
        bars = [x for x in bars if x[0] <= asof]
    days = [dt.date.fromisoformat(x[0]) for x in bars]
    c, hi, v = [x[4] for x in bars], [x[2] for x in bars], [x[5] for x in bars]
    day = days[-1]
    ret, zs = (c[-1] / c[-2] - 1) * 100, zscores(c)
    z = zs[-1]
    mood = "mid" if abs(z) < 0.3 else "up" if ret > 0 else "down"
    said = []   # (글, 붙임 말 = 모아 보기 화면에서만 보이는 설명)

    # 1 평소 범위를 벗어난 등락 — 날마다 있는 가격 변화는 말하지 않는다. 평소 하루 움직임의 2배부터만
    if abs(z) >= 2:
        n6 = sum(1 for x in zs[-125:] if abs(x) >= 2)
        said.append((f"오늘은 **평소 범위를 벗어난 날**이에요. 평소 하루 움직임의 **{abs(z):.1f}배**만큼 {'올랐어요' if ret > 0 else '내렸어요'}({chg(ret, 2)}).", f"6개월에 {n6}번"))
    # 2 거래량 — 평소(20일 평균)의 2배부터
    avgv = sum(v[-21:-1]) / 20
    if avgv and v[-1] >= VOL_X * avgv:
        n6 = sum(1 for i in range(len(v) - 125, len(v)) if v[i] >= VOL_X * sum(v[i - 20:i]) / 20)
        said.append((f"거래량이 평소(20일 평균)의 **{v[-1] / avgv:.1f}배**로 몰렸어요.", f"6개월에 {n6}번"))
    # 3 며칠째 같은 쪽 — 5거래일부터
    run, sign = 1, c[-1] > c[-2]
    while run < len(c) - 1 and c[-run - 1] != c[-run - 2] and (c[-run - 1] > c[-run - 2]) == sign:
        run += 1
    if run >= RUN_N and c[-1] != c[-2]:
        said.append((f"**{run}거래일 연속** {'{+올랐어요}' if sign else '{-내렸어요}'}.", "5거래일부터"))
    # 4 1년 최고가 대비 자리 — 구간이 바뀐 날 · 최고가를 새로 쓴 날
    p0, p1 = max(hi[-253:-1]), max(hi[-252:])
    d0, d1 = c[-2] / p0 - 1, c[-1] / p1 - 1
    a, n = zone_of(d0), zone_of(d1)
    if n > a:
        said.append((f"1년 최고가보다 {{-{ZONES[n - 1][1]} 넘게 아래}}로 내려왔어요(지금 {chg(d1 * 100)}).", "구간이 바뀐 날만"))
    elif n < a:
        said.append((f"1년 최고가 대비 {{+{ZONES[a - 1][1]} 안쪽}}으로 올라왔어요(지금 {chg(d1 * 100)}).", "구간이 바뀐 날만"))
    if hi[-1] >= p0:
        said.append(("장중에 {+1년 최고가}를 새로 썼어요.", "새로 쓴 날만"))
    # 5 카드 답 — 판정 기록에서 어제와 달라진 것 전부(드물게 달라지는 것부터)
    rec = records(mk, sym)
    keys = [k for k in rec if k <= day.isoformat()]
    allk = list(rec)
    freq = collections.Counter(k for x, y in zip(allk, allk[1:]) for k, _, _ in moved(rec[x], rec[y]))
    today, same = rec.get(day.isoformat()), None
    if today and len(keys) >= 2:
        ch = sorted(moved(rec[keys[-2]], today), key=lambda x: freq[x[0]])
        for label, s0, s1 in ch:
            said.append((f"**{iga(label)}** 달라졌어요. 어제는 {ans(*s0)}, 오늘은 {ans(*s1)}.", f"기록 {len(allk)}거래일 중 {freq[label]}번 달라진 답"))
        same = len(today) - len(ch)
    # 6 일정 — 5거래일 안으로 들어온 것(지난 날 다시 보기에서는 뺀다 — 페이지의 일정은 오늘 기준)
    m = None if past else re.search(r"다음 실적 발표는 (\d+)월 (\d+)일", text)
    if m:
        t = dt.date(day.year + (1 if int(m.group(1)) < day.month - 6 else 0), int(m.group(1)), int(m.group(2)))
        if 0 < tdays(day, t) <= 5:
            said.append((f"**{name}** 실적 발표가 **{tdays(day, t)}거래일 뒤**({t.month}월 {t.day}일)예요.", "5거래일 안으로 들어온 날"))
    sec = None if past else re.search(r"(?:함께 보는 회사 일정은\?|미국 연관 종목 일정은\?) \d+곳 앞으로 60일 안에 (.*?)이 실적을 발표합니다", text)
    if sec:
        by_day = {}
        for nm, mo, da in re.findall(r"([^·()]+?) ?\((\d+)월 (\d+)일\)", sec.group(1)):
            t = dt.date(day.year + (1 if int(mo) < day.month - 6 else 0), int(mo), int(da))
            if 0 < tdays(day, t) <= 5:
                by_day.setdefault(t, []).append(nm.strip())
        for t, nms in sorted(by_day.items()):
            said.append((f"함께 보는 회사 **{' · '.join(nms)}**의 실적 발표가 **{tdays(day, t)}거래일 뒤**({t.month}월 {t.day}일)예요.", "5거래일 안으로 들어온 날"))

    L = lambda text, cut=None, note="": {"text": text, "pic": None, "cut": cut, "note": note}   # noqa: E731
    lines = [L(HELLO[mood].format(day=f"{day.month}월 {day.day}일", name=name), "hello")]
    lines += [L(t, None, nt) for t, nt in said]
    if not said:
        lines.append(L("오늘은 특별한 변화가 없어요." + (f" 카드 답 **{same}가지**도 어제와 모두 같아요." if same is not None else ""), None, "아무것도 없는 날"))
    elif same is not None:
        lines.append(L(f"나머지 카드 답 **{same}가지**는 어제와 같아요.", None, "맺는 줄"))
    # 한 주의 마지막 거래일 → 이번 주 결산
    week = False
    if day.weekday() == 4:
        mon = day - dt.timedelta(days=4)
        i0 = next(i for i, d in enumerate(days) if d >= mon)
        wk, wret = c[i0:], (c[-1] / c[i0 - 1] - 1) * 100
        outs = sum(1 for x in zs[i0:] if abs(x) >= 2)
        lines.append(L(f"금요일이라 **이번 주 결산**도 알려 드릴게요. 한 주 동안 {chg(wret)}였어요. 종가는 **{money(mk, min(wk))}**에서 **{money(mk, max(wk))}** 사이였고, "
                       f"평소 범위를 벗어난 날은 {len(wk)}거래일 중 **{outs}일**이에요.", "mid", "주 결산 — 한 주 등락"))
        before = [k for k in keys if k < mon.isoformat()]
        if today and before:
            wch = moved(rec[before[-1]], today)
            for label, s0, s1 in wch:
                lines.append(L(f"한 주 사이 **{iga(label)}** 달라졌어요. 지난주 금요일은 {ans(*s0)}, 이번 주 금요일은 {ans(*s1)}.", None, "주 결산 — 지난주 금요일과 견줌"))
            if not wch:
                lines.append(L("지난주 금요일과 견주면 카드 답은 모두 그대로예요.", None, "주 결산 — 지난주 금요일과 견줌"))
        week = True
    lines.append(L(BYE, "bye"))
    return {"mood": mood, "who": WHO[mood], "lines": lines, "day": day, "n": len(said), "week": week, "rec": rec, "bars": bars}


JS = ("<script>(function(){var b=document.currentScript.previousElementSibling.previousElementSibling,x=b.nextElementSibling;"
      "b.addEventListener('click',function(){var open=x.hidden;x.hidden=!open;b.setAttribute('aria-expanded',open?'true':'false');"
      "b.querySelector('[data-tc-word]').textContent=open?'오늘의 특별한 변화 접기':'오늘의 특별한 변화';var r=x.querySelectorAll('.ct-row');"
      "for(var i=0;i<r.length;i++){r[i].classList.remove('on');if(open)(function(e,k){setTimeout(function(){e.classList.add('on');},120+k*500);})(r[i],i);}});})();</script>")
BELL = ('<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#111" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M4 11V7a4 4 0 0 1 8 0v4l1.2 1.5H2.8L4 11z"/><path d="M6.6 14a1.5 1.5 0 0 0 2.8 0"/></svg>')


def render(t):
    (bg, bd), cuts = CT.TONE[t["mood"]], dict(zip(("hello", "mid", "bye"), CT.FACE[t["mood"]]))
    rows = "".join(CT.said(x, t["mood"], cuts.get(x["cut"]), x["cut"] == "mid") for x in t["lines"])
    cnt = f'<span style="font-weight:400;color:#6B7280;">{str(t["n"]) + "가지" if t["n"] else "없음"}{" · 이번 주 결산" if t["week"] else ""}</span>'
    return (CT.CSS + '<div style="margin:14px 5px 6px;">'
            f'<button class="ct-btn" type="button" data-tc-btn aria-expanded="false">{BELL}<span data-tc-word>오늘의 특별한 변화</span>{cnt}{CT.ARROW}</button>'
            f'<div class="ct-box" hidden style="--bd:{bd};background:{bg};border:1px solid {bd};">{rows}</div>{JS}</div>')


def main():
    if sys.argv[1:] == ["fetch"]:
        return fetch()
    os.makedirs(OUT, exist_ok=True)
    for mk, sym, name, slug in PAGES:
        p = os.path.join(RISK, "pages", slug + ".html")
        if not os.path.exists(p):
            print(f"[없음] {name} — 먼저 fetch")
            continue
        body = body_of(open(p, encoding="utf-8").read())
        t = talk(mk, sym, name, body)
        i = body.find('<h2 data-tab="오늘"')
        fn = f"mock_today_{sym.split('.')[0]}.html"
        dk.write_mock(body[:i] + render(t) + body[i:], os.path.join(OUT, fn), f"{name} — 오늘의 특별한 변화")
        print(f"{name} {t['day']} · {t['who']} · {t['n']}가지{' · 주 결산' if t['week'] else ''} → {fn}")
        for x in t["lines"]:
            print("   ", x["text"])


if __name__ == "__main__":
    main()
