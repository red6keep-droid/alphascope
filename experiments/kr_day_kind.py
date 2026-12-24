"""한국 장 날 가름 — 그날 움직임이 시장 전체였나, 어느 업종에 몰렸나. 그리고 몰린 업종의 재료(기사 사건 줄).

한국 판정 기록부(cause-records/cause_kr_daily) · 한국 증시 리포트 머리 문장 · 저녁 시황 묶음(market-commentary/build_briefing)이 같은 함수를 부른다.
가격은 날과 업종을 고르는 데만 쓴다. 재료의 크기 · 힘은 재지 않고, 원인을 정하지도 않는다 — 재료를 나란히 놓을 뿐이다. AI 0 · 새로 받는 것 0.

- 날 가름: 코스피가 MARKET_PCT 넘게 움직인 날만 가른다(홈 급락일 카드와 같은 선 · 상승에도 같은 값).
  `전체 날` = 업종 ETF 가 모두 지수와 같은 쪽 / `몰린 날` = 아니면 / `해당 없음` = 코스피가 선 안.
- 몰린 업종: 지수보다 더 크게 같은 쪽으로 움직인 업종 ETF 전부, 크게 움직인 순. 몰린 날에 하나도 없으면 가장 크게 움직인 하나.
- 몰린 업종의 재료: 그날 + 앞 5거래일에 실린 기사 사건 줄 가운데 그 업종 것(사건의 업종 칸 · 종목의 업계 묶음 · 사건 이름).
"""
import datetime as dt
import glob
import gzip
import json
import os

import crash_watch
import market_calendar

HERE = os.path.dirname(os.path.abspath(__file__))
MARKET_PCT = crash_watch.CRASH_PCT
DIR = {"up": "▲", "down": "▼", "mixed": "갈림", "neutral": "–", "positive": "▲", "negative": "▼"}


def day_kind(kospi_ret, sectors):
    """sectors = {업종 이름: 그날 등락 %} → {"kind": 전체 날 / 몰린 날 / 해당 없음, "side": 하락 / 상승 / "", "crowd": [몰린 업종]}."""
    side = "하락" if kospi_ret <= -MARKET_PCT else "상승" if kospi_ret >= MARKET_PCT else ""
    if not side or not sectors:
        return {"kind": "해당 없음", "side": side if sectors else "", "crowd": []}
    sgn = -1 if side == "하락" else 1
    if all(v * sgn > 0 for v in sectors.values()):
        kind = "전체 날"
    else:
        kind = "몰린 날"
    crowd = [t for t, v in sorted(sectors.items(), key=lambda x: x[1] * sgn, reverse=True) if v * sgn > kospi_ret * sgn]
    if kind == "몰린 날" and not crowd:
        crowd = [max(sectors, key=lambda t: sectors[t] * sgn)]
    return {"kind": kind, "side": side, "crowd": crowd}


def kr_groups():
    """{종목 코드: 업계 묶음} — 정식 종목(universe_kr.BIZ_OF) + 간단 종목(ref/kr_industry_fix.json 의 card). 둘 다 우리 기록."""
    import sys
    sys.path.insert(0, os.path.join(HERE, "kr-stocks"))
    import universe_kr
    with open(os.path.join(HERE, "ref", "kr_industry_fix.json"), encoding="utf-8") as f:
        fix = json.load(f)
    return {**{c: v["group"] for c, v in fix["card"].items()}, **dict(universe_kr.BIZ_OF)}


def run_time(created_at):
    """수집기 createdAt(UTC) → 한국 시각 `YYYY-MM-DD HH:MM`. 못 읽으면 빈 글."""
    try:
        return (dt.datetime.strptime((created_at or "")[:19], "%Y-%m-%dT%H:%M:%S") + dt.timedelta(hours=9)).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return ""


def raw_events(folder):
    """수집기 원본 사건 폴더(kr/raw/facts — 회차마다 받은 그대로) → [(회차 한국 시각, 사건)] 이른 회차가 앞.
    회차 시각은 수집 때이지 재료가 알려진 때가 아니다. 한 곳만 보도한 사건도 들어 있다."""
    out = []
    for p in sorted(glob.glob(os.path.join(folder, "*.json.gz"))):
        try:
            with gzip.open(p, "rt", encoding="utf-8") as f:
                o = json.load(f)
        except (OSError, ValueError):
            continue
        t = run_time(o.get("createdAt"))
        if t:
            out += [(t, e) for e in o.get("events") or []]
    out.sort(key=lambda x: x[0])
    return out


def _of_theme(e, theme, groups):
    """사건 줄이 그 업종 것인가 — 업종 칸이 그 이름이거나(`·` 로 나뉜 칸 포함), 사건 이름에 업종 이름이 들었거나, 붙은 종목의 반 이상이 그 업계 묶음.
    그날 장을 말하는 줄(시황 줄 — 업종 칸 `증시` · 재료 줄 N · 시장 구조 갈래)은 재료가 아니라 설명이라 뺀다."""
    if (e.get("sector") or "") == "증시" or (e.get("map_line") or "").startswith("N") or e.get("cat") == "MARKET_STRUCTURE":
        return False
    if theme in (e.get("sector") or "").split("·") or theme in (e.get("event") or ""):
        return True
    codes = [s.get("code") for s in e.get("stocks") or [] if s.get("code")]
    return bool(codes) and sum(1 for c in codes if groups.get(c) == theme) * 2 >= len(codes)


def crowd_materials(events, day, crowd, groups, until="23:59"):
    """몰린 업종마다 그날 + 앞 5거래일의 사건 줄 — {업종: [줄]}. events = raw_events() 꼴, until = 그날 이 시각(한국)까지 실린 회차만.
    같은 이름은 한 줄(줄기가 달라도), 여러 곳이 보도한 것만(한 곳 보도는 독자 글의 재료로 쓰지 않는다), 많이 보도된 순. 자르지 않는다.
    줄 = {name, first_run(처음 실린 회차), outlets(보도한 곳 수), dir(▲ ▼ 갈림 –), line(재료 줄), stocks([이름])}."""
    lo = market_calendar.add_sessions("kr", day, -5)
    out = {}
    for theme in crowd:
        seen = {}
        for t, e in events:
            if not (lo <= t[:10] and t <= f"{day} {until}") or not _of_theme(e, theme, groups):
                continue
            r = seen.setdefault(e["event"], {"first_run": t, "e": e, "single": True})
            r["e"] = e
            r["single"] = r["single"] and bool(e.get("single"))
        rows = [{"name": r["e"]["event"], "first_run": r["first_run"], "outlets": r["e"].get("outletCount") or 0,
                 "dir": DIR.get(r["e"].get("direction"), r["e"].get("direction") or ""), "line": r["e"].get("map_line") or "",
                 "stocks": [s.get("name") for s in r["e"].get("stocks") or [] if s.get("name")]}
                for r in seen.values() if not r["single"] and (r["e"].get("outletCount") or 0) >= 2]
        out[theme] = sorted(rows, key=lambda x: (-x["outlets"], x["first_run"]))
    return out


# 한국 줄 ↔ 같은 쪽 미국 대상 — 널리 알려진 것만(시장 = 지수 셋 · 업종 = 같은 업종 ETF). 없는 업종은 비운다
US_OF = {"시장": ["^GSPC", "QQQ", "IWM"], "반도체": ["SMH", "XLK"], "IT": ["XLK", "SMH"], "은행": ["KBE", "KRE", "XLF"]}


def us_prev(us_rows, day, unit, ret):
    """바로 앞 미국 장의 판정 기록부 줄 — us_rows = 미국 기록부의 자동 판정 · 층 줄 목록. 대응이 없는 대상은 None.
    같은 쪽 대상만 싣고, 한국 줄과 방향이 다르면 diff 로 떨어뜨리고 남기며, 기록부에 줄이 없으면 none. 표시만 — 크기는 재지 않는다.
    미국 장 마감은 한국 06:00 무렵이라 그날 한국 장의 앞(장 전)이다."""
    if unit not in US_OF:
        return None
    ud = market_calendar.add_sessions("us", day, -1)
    by = {r["sym"]: r for r in us_rows if r.get("day") == ud}
    out = {"us_day": ud, "same": [], "diff": [], "none": []}
    for s in US_OF[unit]:
        r = by.get(s)
        if not r or r.get("move") is None:
            out["none"].append(s)
            continue
        c = {"sym": s, "name": r.get("name"), "move": r["move"], "verdict": r.get("verdict"), "cause": r.get("cause") or ""}
        out["same" if (r["move"] < 0) == (ret < 0) else "diff"].append(c)
    return out


def us_layer_rows(folder):
    """미국 판정 기록부 폴더(records/cause/us 의 월 파일들) → 자동 판정 · 층 줄. 폴더가 없으면 빈 목록."""
    out = []
    for p in sorted(glob.glob(os.path.join(folder, "*.jsonl"))):
        with open(p, encoding="utf-8") as f:
            for x in f:
                if '"verdict"' in x and '"층"' in x:
                    r = json.loads(x)
                    if r.get("type") == "verdict" and r.get("src") == "자동" and r.get("layer") == "층":
                        out.append(r)
    return out


def evening(day, kospi_ret, sectors, raw_dir=None, us_dir=None, until="23:59"):
    """그날 저녁 글(한국 증시 리포트 머리 문장 · 저녁 시황 묶음)에 넘기는 한 벌 — 날 가름 · 몰린 업종 · 그 업종의 재료 · 앞 미국 장 줄.
    raw_dir = 수집기 원본 사건 폴더(kr/raw/facts), us_dir = 미국 판정 기록부 폴더. 못 읽는 칸은 비운다(글은 그대로 나간다).
    {"kind", "side", "crowd": [{"name", "chg_pct"}], "materials": {업종: [줄]}} + us_dir 를 줬을 때만 "us_prev": {대상: us_prev()}.
    미국 판정 줄은 공개하지 않는 기록이라 공개 파일(묶음)을 만드는 쪽은 us_dir 를 주지 않는다."""
    dk = day_kind(kospi_ret, sectors)
    out = {"kind": dk["kind"], "side": dk["side"], "crowd": [{"name": t, "chg_pct": round(sectors[t], 2)} for t in dk["crowd"]],
           "sectors_same_side": sum(1 for v in sectors.values() if dk["side"] and v * (-1 if dk["side"] == "하락" else 1) > 0), "sectors_n": len(sectors),
           "materials": {}}
    if dk["kind"] == "해당 없음":
        return out
    if raw_dir and os.path.isdir(raw_dir):
        try:
            out["materials"] = crowd_materials(raw_events(raw_dir), day, dk["crowd"], kr_groups(), until)
        except Exception as e:  # noqa: BLE001
            print(f"[날 가름] 몰린 업종의 재료 못 읽음 — 비움: {str(e)[:100]}")
    if us_dir and os.path.isdir(us_dir):
        try:
            rows = us_layer_rows(us_dir)
            out["us_prev"] = {}
            for unit, ret in ([("시장", kospi_ret)] if dk["kind"] == "전체 날" else [(t, sectors[t]) for t in dk["crowd"]]):
                u = us_prev(rows, day, unit, ret)
                if u:
                    out["us_prev"][unit] = u
        except Exception as e:  # noqa: BLE001
            print(f"[날 가름] 앞 미국 장 줄 못 읽음 — 비움: {str(e)[:100]}")
    return out
