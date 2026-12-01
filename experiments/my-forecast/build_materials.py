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
NEWS_DAYS, BROKER_DAYS, PER, MANY, EVENTS = 7, 30, 4, 3, 2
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


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    kr, facts, nv = tip("kr-state"), tip("kr-facts"), tip("nvda-state")
    today = datetime.date.fromisoformat(json.loads(show(facts, "kr/facts/latest.json"))["day"])
    since = (today - datetime.timedelta(days=NEWS_DAYS)).isoformat()
    out = {n: {"up": [], "dn": []} for n in STOCKS}

    def add(name, up, kind, day, text):
        rows = out[name]["up" if up else "dn"]
        if not any(r["t"] == text for r in rows):
            rows.append({"k": kind, "d": day, "t": text})

    # 카드 판정
    for h, path, key in ((kr, KR_REC, "kr"), (nv, US + "records/verdicts/2026.jsonl", "us")):
        rows = [json.loads(x) for x in show(h, path).splitlines() if x.strip()]
        for name, (code, m) in STOCKS.items():
            mine = [r for r in rows if m == key and r.get("sym", "").split(".")[0] == code and r.get("direction") in (1, -1) and r.get("label")]
            if mine:
                last = max(r["date"] for r in mine)
                for r in mine:
                    if r["date"] == last:
                        t = say(r)
                        if t:
                            add(name, r["direction"] == 1, "card", last, t)
                        else:
                            print("  [옮기지 못한 카드]", r["id"], r["label"], r["state"])
    # 한국 뉴스 사건
    idx = json.loads(show(facts, "kr/facts/index.json"))
    days = [d for d in (idx.get("days") or idx if isinstance(idx, (dict, list)) else []) if isinstance(d, str)] or []
    d = today
    while d.isoformat() >= since:
        raw = show(facts, f"kr/facts/{d.isoformat()}.json")
        for run in (json.loads(raw)["facts"] if raw else []):
            for e in run["events"]:
                st = e.get("stocks") or []
                if e.get("direction") not in ("up", "down") or len(st) > MANY or (e.get("outletCount") or 0) < 2:
                    continue
                for name, (code, m) in STOCKS.items():
                    if any(s.get("code") == code or s.get("name") == name for s in st) and (len(st) == 1 or name in e["event"]):   # 여러 종목이 같이 붙은 시장 사건(코스피 급등 …)은 그 종목의 재료가 아니다
                        add(name, e["direction"] == "up", "news", d.isoformat(), e["event"])
        d -= datetime.timedelta(days=1)
    # 미국 뉴스 분류
    raw = show(nv, US + "news.json")
    for a in (json.loads(raw).values() if raw else []):
        day = str(a.get("published_at", ""))[:10]
        if day < since or not a.get("title_ko"):
            continue
        for s in a.get("scores") or []:
            for name, (code, m) in STOCKS.items():
                if s.get("ticker") == code and (s.get("relevance") or 0) >= 3 and s.get("direction") in ("positive", "negative"):
                    add(name, s["direction"] == "positive", "news", day, a["title_ko"])
    # 증권사 목표가
    bsince = (today - datetime.timedelta(days=BROKER_DAYS)).isoformat()
    for r in json.loads(show(kr, "experiments/kr-stocks/data/broker_tg.json"))["rows"]:
        for name, (code, m) in STOCKS.items():
            if r["code"] == code and r["at"][:10] >= bsince and r.get("pt_action") in ("Raises", "Lowers"):
                add(name, r["pt_action"] == "Raises", "broker", r["at"][:10], f'{r["firm"]} 목표가 {"올림" if r["pt_action"] == "Raises" else "내림"}')
    for name in out:
        for side in ("up", "dn"):
            rows = sorted(out[name][side], key=lambda r: r["d"], reverse=True)
            ev = [r for r in rows if r["k"] != "card"][:EVENTS]              # 그 종목에 일어난 일(뉴스 · 목표가)이 먼저 — 카드 판정에 밀려 안 보이던 것
            rows = ev + [r for r in rows if r["k"] == "card"][:PER - len(ev)]
            out[name][side] = [{"k": r["k"], "d": md(r["d"]), "t": r["t"]} for r in rows]
    json.dump({"day": today.isoformat(), "m": out}, open(os.path.join(HERE, "materials.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for name, v in out.items():
        print(name)
        for side in ("up", "dn"):
            for r in v[side]:
                print("  ", side, r["k"], r["d"], r["t"])


if __name__ == "__main__":
    main()
