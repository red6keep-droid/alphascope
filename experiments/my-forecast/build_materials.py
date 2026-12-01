"""근거 고르기 재료 — 종목마다 우리가 이미 쌓는 기록에서 `상승 쪽 재료` · `하락 쪽 재료` 줄을 뽑아 materials.json 으로.

    python experiments/my-forecast/build_materials.py        (비공개 상태 저장소를 읽을 수 있는 PC 에서만 — 목업은 materials.json 만 읽는다)

재료(모두 이미 날마다 쌓는 기록 · AI 0 · 새 수집 0):
  card    종목 카드 판정(verdicts — 코드 규칙이 낸 ▲▼, 가장 최근 날)       한국 kr-state · 미국 nvda-state radar/records
  news    종목 뉴스 방향  한국 = 뉴스 수집기 사건(kr-facts, 종목 코드가 붙은 사건 · 보도 2곳 이상) · 미국 = 공용 분류(news.json, 관련도 2 이상)
  broker  증권사 목표가 변경(한국 broker_tg · 미국 broker 기록)
규칙: 최근 NEWS_DAYS 일 · 방향이 상승 / 하락인 것만(중립 · 판단 유보는 싣지 않음) · 종목이 MANY 개 넘게 붙은 사건은 시장 사건이라 뺌 · 쪽마다 PER 줄 = 뉴스 · 목표가 최신 EVENTS 줄 먼저 + 카드 판정.
"""
import datetime
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = "https://github.com/red6keep-droid/alphascope-state"
STOCKS = {"SK하이닉스": ("000660", "kr"), "삼성전자": ("005930", "kr"), "엔비디아": ("NVDA", "us"), "테슬라": ("TSLA", "us"), "애플": ("AAPL", "us")}
# 지수 · 업종 대상 — 시장 재료는 그 시장 것, 업종 재료는 같은 업계 정식 종목의 업계 카드에서
INDEXES = {"코스피": "kr", "코스닥": "kr", "S&P 500": "us", "나스닥": "us"}
IND_FROM = {"한국 반도체 업종": "SK하이닉스", "미국 반도체 업종": "엔비디아"}
# 세 스텝 = 큰 분류(독자 말) → 세부 → 기록의 사실 한 줄. 카드 종류 → (큰 분류, 세부 이름). {m} 한국 · 미국
CATS = ["시장 분위기", "업계 사정", "회사 실적", "주가 움직임", "요즘 일어난 일", "전문가 의견", "큰손 움직임"]
WHERE = {"regime": ("시장 분위기", "{m} 증시 흐름"), "shock": ("시장 분위기", "시장 충격"), "pairs": ("시장 분위기", "밤사이 미국 증시"),
         "bsi": ("업계 사정", "업계 경기"), "biz_money": ("업계 사정", "회사들 벌이"), "sector_flow": ("업계 사정", "업계로 오는 돈"),
         "revenue": ("회사 실적", "매출"), "eps": ("회사 실적", "이익 예상"),
         "tech": ("주가 움직임", "최근 며칠"), "momentum": ("주가 움직임", "최근 1년"), "ma": ("주가 움직임", "평균 가격과 견주면"), "short": ("주가 움직임", "하락에 거는 돈"),
         "broker": ("전문가 의견", "증권사 목표 주가")}
NEWS_DAYS, MANY, MARKET_EVENTS = 7, 3, 3
KR_REC = "experiments/kr-stocks/data/records/verdicts/2026.jsonl"
US = "experiments/nvda-report/output/state/radar/"


def git(*a):
    return subprocess.run(["git", "-C", HERE, *a], capture_output=True, text=True).stdout


def tip(branch):
    git("fetch", "-q", "--depth", "1", "--filter=blob:none", STATE, branch)
    return git("rev-parse", "FETCH_HEAD").strip()


def show(h, p):
    out = git("show", f"{h}:{p}")
    if not out:                       # 파일 내용 없이 받은 가지(blob:none) — 그 파일만 따로 받아 다시 읽는다
        sha = git("rev-parse", f"{h}:{p}").strip()
        if sha:
            git("fetch", "-q", STATE, sha)
            out = git("show", f"{h}:{p}")
    return out


def md(day):
    return f"{int(day[5:7])}.{day[8:10]}"


def josa(word, a, b):
    """받침 있으면 a, 없으면 b (값이 · 수주가)."""
    c = ord(word[-1])
    return a if 0xAC00 <= c <= 0xD7A3 and (c - 0xAC00) % 28 else b


# 카드 판정 → 독자 말 — 카드 이름(12개월 모멘텀 · 평균선 대비 …)은 우리 안의 이름이라 그대로 내지 않는다.
# 열쇠 = 카드 종류, 값 = {방향: 문장}. {x} = 업계 이름까지(`반도체 업계`). 표에 없는 종류 · 꼴은 싣지 않는다(뜻 모를 줄을 내놓지 않음).
SAY = {
    "momentum": {1: "최근 1년 동안 다른 종목들보다 많이 올랐습니다", -1: "최근 1년 동안 다른 종목들보다 성적이 나빴습니다"},
    "ma": {1: "주가가 최근 평균 가격들보다 위에 있습니다", -1: "주가가 최근 평균 가격들보다 아래에 있습니다"},
    "tech": {1: "최근 며칠 주가 흐름이 상승 쪽입니다", -1: "최근 며칠 주가 흐름이 하락 쪽입니다"},
    "pairs": {1: "밤사이 미국에서 함께 움직이는 종목이 올랐습니다", -1: "밤사이 미국에서 함께 움직이는 종목이 내렸습니다"},
    "sector_flow": {1: "{x} 쪽으로 돈이 들어오고 있습니다", -1: "{x}에서 돈이 빠져나가고 있습니다"},
    "bsi": {1: "{x} 경기가 좋아지고 있습니다", -1: "{x} 경기가 나빠지고 있습니다"},
    "biz_money": {1: "{x} 회사들의 벌이가 나아졌습니다", -1: "{x} 회사들의 벌이가 나빠졌습니다"},
    "revenue": {1: "회사 매출이 늘고 있습니다", -1: "회사 매출이 줄고 있습니다"},
    "eps": {1: "증권사들이 이익 예상을 올리고 있습니다", -1: "증권사들이 이익 예상을 내리고 있습니다"},
    "broker": {1: "증권사들이 목표 주가를 올렸습니다", -1: "증권사들이 목표 주가를 내렸습니다"},
    "short": {1: "주가 하락에 거는 거래(공매도)가 줄고 있습니다", -1: "주가 하락에 거는 거래(공매도)가 늘고 있습니다"},
}
MARKET_SAY = {"조정장": "{m} 증시 전체가 조정을 받고 있습니다", "상승 추세": "{m} 증시 전체가 상승 흐름입니다", "충격 국면 중": "시장 전체가 큰 충격을 받은 상태입니다"}
STATE_SAY = {"오르는 중": "오르고 있습니다", "늘고 있음": "늘고 있습니다", "줄고 있음": "줄고 있습니다", "커지는 중": "커지고 있습니다", "내리는 중": "내리고 있습니다"}


def say(r):
    """카드 판정 한 줄 → 독자 말 한 문장. 못 옮기면 None."""
    key, lab, st, d = r["id"].split("/", 1)[1], r["label"], str(r["state"]).lstrip("▲▼ "), r["direction"]
    x = lab.rsplit(" 업계", 1)[0] + " 업계" if " 업계" in lab else ""
    if key in SAY:
        t = SAY[key][d]
        if key == "tech" and st.startswith("강한"):
            t = t.replace("상승 쪽", "강한 상승 쪽").replace("하락 쪽", "강한 하락 쪽")
        return t.format(x=x)
    if key in ("regime", "shock") and st in MARKET_SAY:
        return MARKET_SAY[st].format(m=lab.split(" ")[0])
    if key.startswith("biz_work") and st in STATE_SAY:      # `반도체 업계 메모리 값` + `오르는 중` → 반도체 업계 메모리 값이 오르고 있습니다
        return f'{lab}{josa(lab, "이", "가")} {STATE_SAY[st]}'
    return None


def where(r):
    key, lab = r["id"].split("/", 1)[1], r["label"]
    if key.startswith("biz_work"):
        return "업계 사정", lab.rsplit(" 업계 ", 1)[-1]          # 세부 이름 = 지표 이름 그대로(메모리 값 · 수출 · 생산 …)
    c, n = WHERE.get(key, (None, None))
    return c, (n or "").format(m=lab.split(" ")[0])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    kr, facts, nv = tip("kr-state"), tip("kr-facts"), tip("nvda-state")
    today = datetime.date.fromisoformat(json.loads(show(facts, "kr/facts/latest.json"))["day"])
    since = (today - datetime.timedelta(days=NEWS_DAYS)).isoformat()
    out = {}          # 대상 → {큰 분류: {세부: [줄]}}

    def add(name, cat, item, side, day, text):
        rows = out.setdefault(name, {}).setdefault(cat, {}).setdefault(item, [])
        if not any(r["t"] == text for r in rows):
            rows.append({"s": side, "d": md(day), "t": text})

    # 1) 카드 판정 — 종목마다 가장 최근 날, 방향이 있는 줄만
    market = {}       # 시장 줄(증시 흐름 · 충격 · 밤사이 미국) — 지수 · 업종 대상에도 같이 쓴다
    for h, path, key in ((kr, KR_REC, "kr"), (nv, US + "records/verdicts/2026.jsonl", "us")):
        rows = [json.loads(x) for x in show(h, path).splitlines() if x.strip()]
        for name, (code, m) in STOCKS.items():
            mine = [r for r in rows if m == key and r.get("sym", "").split(".")[0] == code and r.get("direction") in (1, -1) and r.get("label")]
            last = max((r["date"] for r in mine), default="")
            for r in mine:
                if r["date"] != last:
                    continue
                (cat, item), t = where(r), say(r)
                if not (cat and t):
                    print("  [자리 · 문장 없는 카드]", r["id"], r["label"], r["state"])
                    continue
                side = "up" if r["direction"] == 1 else "dn"
                add(name, cat, item, side, last, t)
                if cat == "시장 분위기":
                    market.setdefault(m, []).append((item, side, last, t))
    # 2) 한국 시장 그날 상태 — 큰 흐름 자리(방향 없는 사실) · 대기 자금 · 외국인 · 일정
    mk = sorted(x for x in git("ls-tree", "-r", "--full-tree", "--name-only", kr).splitlines() if "records/market/" in x)[-1]
    rec = json.loads(show(kr, mk))
    day, st, money = rec["day"], rec.get("market_state") or {}, (rec.get("market") or {}).get("money") or {}
    kr_extra, kr_big, cal = [], [], []
    if st.get("from_peak") is not None:
        kr_extra.append(("큰 흐름", "", day, f'코스피는 가장 높았던 때({md(st["peak_day"])})보다 {abs(round(st["from_peak"]))}% 아래에 있습니다'))
    dep = money.get("deposits") or {}
    if dep.get("pct") is not None and abs(dep["pct"]) >= 10:
        kr_extra.append(("주식 살 대기 자금", "dn" if dep["pct"] < 0 else "up", day, f'주식을 사려고 맡겨 둔 돈이 가장 많았던 때보다 {abs(round(dep["pct"]))}% {"줄었습니다" if dep["pct"] < 0 else "늘었습니다"}'))
    fo = money.get("foreign") or {}
    if (fo.get("months") or 0) >= 3:
        kr_big.append(("외국인", "dn" if fo["sign"] < 0 else "up", day, f'외국인이 {fo["months"]}달째 한국 주식을 {"팔고" if fo["sign"] < 0 else "사고"} 있습니다'))
    for c in (rec.get("cal") or {}).get("upcoming") or []:
        nm = {"FOMC": "미국 금리 결정", "CPI": "미국 물가 발표", "NFP": "미국 고용 발표", "KR_OPEX": "국내 옵션 만기"}.get(c.get("kind"))
        if nm:
            cal.append((f'{md(c["day"])} {nm}', "", c["day"], f'{md(c["day"])}에 {nm}{josa(nm, "이", "가")} 있습니다'))
    # 3) 한국 뉴스 사건 — 세부 이름 = 사건 이름 그대로. 방향 꼬리표는 틀린 것이 있어 싣지 않는다(방향 없이 고름)
    ev_stock, ev_market = {}, []
    d = today
    while d.isoformat() >= since:
        raw = show(facts, f"kr/facts/{d.isoformat()}.json")
        for run in (json.loads(raw)["facts"] if raw else []):
            for e in run["events"]:
                st_, line = e.get("stocks") or [], ((e.get("facts") or [{}])[0].get("line") or "").split(' "')[0]
                if (e.get("outletCount") or 0) < 2 or not line:
                    continue
                if not st_ and d == today:
                    ev_market.append((e.get("outletCount"), e["event"], d.isoformat(), line))
                for name, (code, m) in STOCKS.items():
                    if any(x.get("code") == code or x.get("name") == name for x in st_) and (len(st_) == 1 or name in e["event"]):
                        ev_stock.setdefault(name, []).append((e["event"], d.isoformat(), line))
        d -= datetime.timedelta(days=1)
    ev_market = [x[1:] for x in sorted(ev_market, reverse=True)[:MARKET_EVENTS]]
    # 4) 대상마다 묶기
    for name, (code, m) in STOCKS.items():
        for item, side, dd, t in (kr_extra if m == "kr" else []):
            add(name, "시장 분위기", item, side, dd, t)
        for ev, dd, line in ev_stock.get(name, [])[:3]:
            add(name, "요즘 일어난 일", ev, "", dd, line)
        for item, side, dd, t in (cal if m == "kr" else []):
            add(name, "요즘 일어난 일", item, side, dd, t)
        for item, side, dd, t in (kr_big if m == "kr" else []):
            add(name, "큰손 움직임", item, side, dd, t)
    for name, m in INDEXES.items():
        seen = set()
        for item, side, dd, t in market.get(m, []):
            if item != "밤사이 미국 증시" and (item, t) not in seen:
                seen.add((item, t))
                add(name, "시장 분위기", item, side, dd, t)
        if m == "kr":
            for item, side, dd, t in kr_extra:
                add(name, "시장 분위기", item, side, dd, t)
            for ev, dd, line in ev_market:
                add(name, "요즘 일어난 일", ev, "", dd, line)
            for item, side, dd, t in cal:
                add(name, "요즘 일어난 일", item, side, dd, t)
            for item, side, dd, t in kr_big:
                add(name, "큰손 움직임", item, side, dd, t)
    for name, src in IND_FROM.items():
        for cat in ("시장 분위기", "업계 사정", "큰손 움직임"):
            for item, rows in (out.get(src, {}).get(cat) or {}).items():
                for r in rows:
                    out.setdefault(name, {}).setdefault(cat, {}).setdefault(item, []).append(r)
    # 화면 순서 = CATS, 업계 사정은 대상의 업계 이름으로(`반도체 업계 사정`)
    res = {}
    for name, cats in out.items():
        res[name] = []
        for c in CATS:
            if c not in cats:
                continue
            title = c
            if c == "업계 사정":
                biz = next((r["t"].split(" 업계")[0] for rows in cats[c].values() for r in rows if " 업계" in r["t"]), "")
                title = f"{biz} 업계 사정" if biz else c
            res[name].append({"c": title, "i": [{"n": n, "l": rows} for n, rows in cats[c].items()]})
    json.dump({"day": today.isoformat(), "m": res}, open(os.path.join(HERE, "materials.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for name, cats in res.items():
        print(name)
        for c in cats:
            print("  ■", c["c"])
            for it in c["i"]:
                for r in it["l"]:
                    print("      ", it["n"], "|", {"up": "▲", "dn": "▼", "": "·"}[r["s"]], r["t"][:70])


if __name__ == "__main__":
    main()
