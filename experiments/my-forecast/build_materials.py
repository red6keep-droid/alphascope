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
    return git("show", f"{h}:{p}")


def md(day):
    return f"{int(day[5:7])}.{day[8:10]}"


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
                        add(name, r["direction"] == 1, "card", last, f'{r["label"]} {str(r["state"]).lstrip("▲▼ ")}')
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
