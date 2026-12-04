"""근거 고르기 재료 — 종목마다 우리가 이미 쌓는 기록에서 `상승 쪽 재료` · `하락 쪽 재료` 줄을 뽑아 materials.json 으로.

    python experiments/my-forecast/build_materials.py        (비공개 상태 저장소를 읽을 수 있는 PC 에서만 — 목업은 materials.json 만 읽는다)

재료(모두 이미 날마다 쌓는 기록 · AI 0 · 새 수집 0):
  card    종목 카드 판정(verdicts — 코드 규칙이 낸 ▲▼, 가장 최근 날)       한국 kr-state · 미국 nvda-state radar/records
          정식 기록에 없는 종목(간단 종목) = quick-records 의 지금 판정(quick_last.json — 바뀐 날만 쌓는 기록의 종목 · 카드별 마지막 값)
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
# 세 스텝 = 큰 분류(독자 말) → 세부 → 기록의 사실 한 줄(요즘 일어난 일만 두 스텝). 카드 종류 → (큰 분류, 세부 이름). {m} 한국 · 미국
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


def kday(day):
    return f"{int(day[5:7])}월 {int(day[8:10])}일"


# 방향 없는 사실 → 고른 쪽의 생각 문장(12-02 사용자: `발표가 있습니다`만으로는 오를 만한 이유로 고를 수 없다).
# 일정은 수치가 어느 쪽이면 오른다고 단정하지 않는다(고용이 늘어도 금리 걱정으로 내리는 날이 있다) → `시장에 긍정적으로 · 부정적으로 작용`으로 통일(12-04 사용자).
def cal_view(day, nm):
    a = f'{kday(day)} {nm}{josa(nm, "이", "가")} 시장에 '
    return (f"{kday(day)} {nm}", a + "긍정적으로 작용할 것 같습니다", a + "부정적으로 작용할 것 같습니다")


def peak_view(idx, peak_day, pct):
    return (f"가장 높았던 때({md(peak_day)})보다 {pct}% 아래", f'{idx}{josa(idx, "이", "가")} 바닥에 가깝다고 생각합니다', f'{idx}{josa(idx, "이", "가")} 아직 더 내릴 것 같습니다')


def hot_view(nm, r):
    fact = f'지금 {r["state"]} · 최근 이틀 뉴스 {r["n48"]}건(평소 {round(r["base48"])}건)'
    quiet = r["state"] == "조용함"
    return (fact, f'{nm} 이슈가 {"계속 조용할" if quiet else "곧 가라앉을"} 것 같습니다', f'{nm} 이슈가 {"다시 커질" if quiet else "더 커질"} 것 같습니다')


def josa(word, a, b):
    """받침 있으면 a, 없으면 b (값이 · 수주가)."""
    if word[-1].isdigit():            # 숫자로 끝나는 이름(S&P 500) — 읽는 소리의 받침(영 · 일 · 삼 · 육 · 칠 · 팔)
        return a if word[-1] in "013678" else b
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


# 시장 대상(지수 · 업종)의 `요즘 일어난 일`에 올릴 사건 = 시장 전체 일(이 분야)만 — 개별 회사 일(기업 사건 · 실적)이 섞이지 않게
MACRO = {"RATES_FED", "INFLATION", "GROWTH_JOBS", "TARIFF_TRADE", "GEOPOLITICS", "OIL_ENERGY", "FISCAL_POLITICS", "CREDIT_BANKS", "MARKET_STRUCTURE", "FX_GLOBAL"}
RECAP = __import__("re").compile(r"달러로 (하락|상승|마감)|주가 (상승|하락|급등|급락)$")   # 주가가 얼마로 끝났다는 기사는 근거가 아니라 결과
HOT = {"TARIFF": "관세", "EXPORT": "반도체 수출 규제", "IRAN": "이란", "NVDA_CEO": "엔비디아 CEO"}
NV = "experiments/nvda-report/output/state/"


def best_line(e, name=""):
    """사건의 사실 줄 가운데 사건 이름(· 종목 이름)과 낱말이 가장 많이 겹치는 줄. 하나도 안 겹치면 사건 이름만(안 맞는 문장을 내놓지 않는다)."""
    words = [w for w in e["event"].replace(",", " ").replace("·", " ").split() if len(w) >= 2] + ([name] if name else [])
    best, top = "", 0
    for f in e.get("facts") or []:
        line = (f.get("line") or "").split(' "')[0].strip()
        n = sum(1 for w in words if w[:3] in line)
        if n > top:
            best, top = line, n
    return best if top >= 2 else e["event"]      # 낱말 하나만 겹친 줄(`의회`)은 다른 이야기일 수 있다


def where(r):
    key, lab = r["id"].split("/", 1)[1], r["label"]
    if key.startswith("biz_work"):
        return "업계 사정", lab.rsplit(" 업계 ", 1)[-1]          # 세부 이름 = 지표 이름 그대로(메모리 값 · 수출 · 생산 …)
    c, n = WHERE.get(key, (None, None))
    return c, (n or "").format(m=lab.split(" ")[0])


def quick_now():
    """간단 종목 지금 판정 — quick-records 브랜치 quick_last.json 을 정식 verdicts 줄 모양으로. 브랜치가 없으면(첫 실행 전) 빈 목록."""
    h = tip("quick-records")
    try:
        q = json.loads(show(h, "quick_last.json")) if h else {}
    except ValueError:
        q = {}
    day = q.get("day") or {}
    return [{"id": k, "sym": x.get("sym"), "label": x.get("label"), "card": x.get("card"), "state": x["sig"][0], "direction": x["sig"][1],
             "date": day.get(x.get("source")), "source": x.get("source")}
            for k, x in (q.get("v") or {}).items() if isinstance(x.get("sig"), list) and day.get(x.get("source"))]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    kr, facts, nv = tip("kr-state"), tip("kr-facts"), tip("nvda-state")
    today = datetime.date.fromisoformat(json.loads(show(facts, "kr/facts/latest.json"))["day"])
    since = (today - datetime.timedelta(days=NEWS_DAYS)).isoformat()
    out = {}          # 대상 → {큰 분류: {세부: [줄]}}

    heads = set()     # 세부 이름이 뉴스 제목인 줄 — 화면에서 제목 + 작은 사실 문장으로

    def add(name, cat, item, side, day, text, head=False):
        """text 가 (사실, 오를 쪽 생각, 내릴 쪽 생각) 이면 방향 없는 사실 — 화면은 고른 쪽의 생각 문장을 굵게, 사실은 작은 줄로(12-02)."""
        if head:
            heads.add((name, item))
        view = text[1:] if isinstance(text, tuple) else None
        text = text[0] if view else text
        rows = out.setdefault(name, {}).setdefault(cat, {}).setdefault(item, [])
        if not any(r["t"] == text for r in rows):
            rows.append({"s": side, "d": md(day), "t": text, **({"vu": view[0], "vd": view[1]} if view else {})})

    # 1) 카드 판정 — 종목마다 가장 최근 날, 방향이 있는 줄만
    market = {}       # 시장 줄(증시 흐름 · 충격 · 밤사이 미국) — 지수 · 업종 대상에도 같이 쓴다
    quick = quick_now()
    print(f"  간단 종목 지금 판정 {len(quick)}줄")
    for h, path, key in ((kr, KR_REC, "kr"), (nv, US + "records/verdicts/2026.jsonl", "us")):
        rows = [json.loads(x) for x in show(h, path).splitlines() if x.strip()]
        for name, (code, m) in STOCKS.items():
            pick = lambda rs: [r for r in rs if m == key and (r.get("sym") or "").split(".")[0] == code and r.get("direction") in (1, -1) and r.get("label")]  # noqa: E731
            mine = pick(rows) or pick(r for r in quick if r["source"] == f"quick-{key}")   # 정식 기록이 없으면 간단 종목 지금 판정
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
        kr_extra.append(("큰 흐름", "", day, peak_view("코스피", st["peak_day"], abs(round(st["from_peak"])))))
    dep = money.get("deposits") or {}
    if dep.get("pct") is not None and abs(dep["pct"]) >= 10:
        kr_extra.append(("투자자 예탁금", "dn" if dep["pct"] < 0 else "up", day, f'투자자 예탁금(대기 자금)이 가장 많았던 때보다 {abs(round(dep["pct"]))}% {"줄었습니다" if dep["pct"] < 0 else "늘었습니다"}'))
    fo = money.get("foreign") or {}
    if (fo.get("months") or 0) >= 3:
        kr_big.append(("외국인", "dn" if fo["sign"] < 0 else "up", day, f'외국인이 {fo["months"]}달째 한국 주식을 {"팔고" if fo["sign"] < 0 else "사고"} 있습니다'))
    for c in (rec.get("cal") or {}).get("upcoming") or []:
        nm = {"FOMC": "미국 금리 결정", "CPI": "미국 물가 발표", "NFP": "미국 고용 발표", "KR_OPEX": "국내 옵션 만기"}.get(c.get("kind"))
        if nm:
            cal.append((f'{md(c["day"])} {nm}', "", c["day"], cal_view(c["day"], nm)))
    # 3) 한국 뉴스 사건 — 세부 이름 = 사건 이름 그대로. 방향 꼬리표는 틀린 것이 있어 싣지 않는다(방향 없이 고름)
    ev_stock, ev_market = {}, []
    d = today
    while d.isoformat() >= since:
        raw = show(facts, f"kr/facts/{d.isoformat()}.json")
        for run in (json.loads(raw)["facts"] if raw else []):
            for e in run["events"]:
                st_ = e.get("stocks") or []
                if (e.get("outletCount") or 0) < 2:
                    continue
                if not st_ and d == today and e.get("cat") in MACRO:
                    ev_market.append((e.get("outletCount"), e["event"], d.isoformat(), best_line(e)))
                for name, (code, m) in STOCKS.items():
                    if any(x.get("code") == code or x.get("name") == name for x in st_) and (len(st_) == 1 or name in e["event"]):
                        ev_stock.setdefault(name, []).append((e["event"], d.isoformat(), best_line(e, name)))
        d -= datetime.timedelta(days=1)
    ev_market = [x[1:] for x in sorted(ev_market, reverse=True)[:MARKET_EVENTS]]
    # 3-2) 미국 큰 흐름 자리 · 시장 뉴스(데일리가 고른 것, 시장 전체 범위) — 세부 이름 = 분야 이름(금리 · 연준 …)
    rs = tip("report-state")
    us_extra, us_market_news = [], []
    D = "experiments/daily-report/output/state/records/"
    vr = [json.loads(x) for x in show(rs, D + "verdicts/2026.jsonl").splitlines() if x.strip()]
    ms = next((r for r in reversed(vr) if r.get("id") == "market_state:us"), None)
    if ms and ms.get("from_peak") is not None:
        us_extra.append(("큰 흐름", "", ms["as_of"], peak_view("S&P 500", ms["peak_day"], abs(round(ms["from_peak"])))))
    ir = [json.loads(x) for x in show(rs, D + "issues/2026.jsonl").splitlines() if x.strip()]
    last = max((r["date"] for r in ir), default="")
    for r in ir:
        if r["date"] == last and r.get("scope") == "market" and r.get("issue") in MACRO and r.get("title_ko"):
            us_market_news.append((r["theme"], "", r["as_of"], r["title_ko"]))
    # 3-3) 미국 종목 뉴스(정식 종목 분류 기록) — 관련도 3 · 의견 글 아님 · 최근 NEWS_DAYS 일, 세부 이름 = 사실 문장
    us_news = {}
    for mon in sorted({since[:7], today.isoformat()[:7]}):
        for x in show(nv, f"{NV}radar/records/issues/{mon}.jsonl").splitlines():
            a = json.loads(x)
            dd = str(a.get("published_at", ""))[:10]
            if dd < since or a.get("opinion") or not a.get("fact") or RECAP.search(a["fact"]):
                continue
            for sc in a.get("scores") or []:
                for name, (code, m) in STOCKS.items():
                    if m == "us" and sc.get("ticker") == code and (sc.get("relevance") or 0) >= 3:
                        us_news.setdefault(name, {})[a["fact"]] = (dd, a.get("title_ko") or a["fact"])
    # 3-4) Hot Issue 단계(방향 없는 사실) · 소송 · 애널리스트 · 인물 발언 · 한국 잠정 실적
    hot = []
    for k, nm in HOT.items():
        rows = show(nv, f"{NV}records/issues/{k}.jsonl").splitlines()
        r = json.loads(rows[-1]) if rows else {}
        if r.get("state"):
            hot.append((f"{nm} 이슈", "", r["day"], hot_view(nm, r)))
    court = {}
    for c in json.loads(show(nv, NV + "radar/court.json") or "{}").values():
        if c.get("status") != "settled":
            court[c["sym"]] = court.get(c["sym"], 0) + 1
    an = {}
    for r in [json.loads(x) for x in show(nv, US + "records/verdicts/2026.jsonl").splitlines() if "/analysts" in x]:
        an[r["sym"]] = r
    try:
        people = {x["name"]: x for x in json.loads(show(tip("radar-state"), "experiments/people-radar/output/state/people_mentions.json"))["summary"]["stocks"]}
    except (ValueError, KeyError):
        people = {}
    prelim = json.loads(show(kr, "experiments/kr-stocks/data/dart_prelim.json") or "{}")
    for name, (code, m) in STOCKS.items():
        for fact, (dd, title) in sorted(us_news.get(name, {}).items(), key=lambda x: x[1][0], reverse=True)[:3]:
            add(name, "요즘 일어난 일", fact, "", dd, title, head=True)
        if court.get(code):
            add(name, "요즘 일어난 일", "주주 소송", "", today.isoformat(), f'주주들이 낸 소송 {court[code]}건이 진행 중입니다')
        a = (an.get(code) or {}).get("value") or {}
        rc = a.get("rating_counts") or {}
        tot = sum(rc.values())
        if tot:
            good = rc.get("strongBuy", 0) + rc.get("buy", 0)
            add(name, "전문가 의견", "증권사 의견", "", an[code]["as_of"], f'증권사 {tot}곳 가운데 {good}곳이 긍정 의견입니다')
        if a.get("pt_mean") and an[code].get("close"):
            gap = round((a["pt_mean"] / an[code]["close"] - 1) * 100)
            add(name, "전문가 의견", "증권사 평균 목표 주가", "", an[code]["as_of"], f'증권사 평균 목표 주가는 지금 주가보다 {abs(gap)}% {"높습니다" if gap >= 0 else "낮습니다"}')
        pp = people.get(name)
        if pp:
            add(name, "전문가 의견", "유명 인물 발언", "", today.isoformat(), f'{" · ".join(pp["who"][:3])}{josa(pp["who"][:3][-1], "이", "가")} 최근 7일 동안 {pp["n"]}번 말했습니다')
        op = ((prelim.get(code) or {}).get("rows") or {}).get("opinc") or {}
        if op.get("yoy") is not None:
            q = prelim[code]["period"]
            add(name, "회사 실적", "지난 분기 실적", "up" if op["yoy"] > 0 else "dn", q[1],
                f'지난 분기({int(q[0][5:7])} ~ {int(q[1][5:7])}월) 영업이익이 1년 전보다 {abs(round(op["yoy"]))}% {"늘었습니다" if op["yoy"] > 0 else "줄었습니다"}')
        for item, side, dd, t in (us_extra if m == "us" else []):
            add(name, "시장 분위기", item, side, dd, t)
        for item, side, dd, t in (cal if m == "us" else []):
            if "국내" not in item:
                add(name, "요즘 일어난 일", item, side, dd, t)
    for name, m in INDEXES.items():
        if m == "us":
            for item, side, dd, t in us_extra:
                add(name, "시장 분위기", item, side, dd, t)
            for item, side, dd, t in us_market_news[:3]:
                add(name, "요즘 일어난 일", item, side, dd, t)
            for item, side, dd, t in cal:
                if "국내" not in item:
                    add(name, "요즘 일어난 일", item, side, dd, t)
        for item, side, dd, t in hot:
            add(name, "요즘 일어난 일", item, side, dd, t)
    # 4) 대상마다 묶기
    for name, (code, m) in STOCKS.items():
        for item, side, dd, t in (kr_extra if m == "kr" else []):
            add(name, "시장 분위기", item, side, dd, t)
        for ev, dd, line in ([] if us_news.get(name) else ev_stock.get(name, [])[:3]):      # 미국 종목은 미국 뉴스 기록이 있으면 그것만(같은 일이 두 번 뜨지 않게)
            add(name, "요즘 일어난 일", ev, "", dd, line, head=True)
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
                add(name, "요즘 일어난 일", ev, "", dd, line, head=True)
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
            # 요즘 일어난 일 = 두 스텝(분류 → 바로 고름): 세부 이름과 고르는 문장이 거의 같아 한 번 더 누르게 하지 않는다
            res[name].append({"c": title, "f": int(c == "요즘 일어난 일"),
                              "i": [{"n": n, "l": rows, "h": int((name, n) in heads or (IND_FROM.get(name), n) in heads)} for n, rows in cats[c].items()]})
    json.dump({"day": today.isoformat(), "m": res}, open(os.path.join(HERE, "materials.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for name, cats in res.items():
        print(name)
        for c in cats:
            print("  ■", c["c"])
            for it in c["i"]:
                for r in it["l"]:
                    print("      ", it["n"], "|", {"up": "▲", "dn": "▼", "": "·"}[r["s"]], r["t"][:70], "→", r.get("vu", ""), "/", r.get("vd", ""))


if __name__ == "__main__":
    main()
