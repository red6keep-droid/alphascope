"""주간 시황 — 수집기에 보내는 주간 묶음 파일 네 개 만들기.

평일 묶음(briefing/{날짜}-{am|pm}.json, build_briefing.py)을 한 주 치 읽어 주 단위로 다시 묶는다. AI 호출 0 · 새 수집 0.
토요일 아침 미국 리포트 실행 끝에 한 번 돈다(그때 금요일 미국 마감 · 14일 치 일정 · 한국 금요일 묶음이 모두 있다).

| 편 | 파일 | kind |
| 토 한국 돌아보기 | briefing/{토}-pm.json | week-review |
| 일 미국 돌아보기 | briefing/{일}-am.json | week-review |
| 일 한국 미리 보기 | briefing/{일}-pm.json | week-preview |
| 월 미국 미리 보기 | briefing/{월}-am.json | week-preview (토요일 실행이 미리 만든 월요일 묶음에 칸을 더함) |

- am = 미국 · pm = 한국 뜻은 평일과 같다. 주간 편은 `kind` 칸으로 가린다(평일 묶음에는 이 칸이 없다).
- 주간 등락: 지수 = 그 주 첫 장의 전날 종가(종가 ÷ (1 + 그날 등락)) → 마지막 장 종가. 업종 = 날마다 등락을 곱해 이은 값.
  한 주 안에 묶음이 빠진 장 날짜는 `missing_days` 로 알린다(그 주 숫자를 쓸지는 수집기가 고른다).
- 한국 일정 = 날짜가 정해진 것만 셈으로(휴장 · 옵션 만기 · 수출입 통계 발표일 · 금통위 표). 새 수집 없음.
- 한 주 분석 재료: `week.movers`(종목 한 주 등락 = 날마다 등락을 곱해 이은 값 + 하루씩 값) · `week.foreign_days`(한국, 외국인 순매수 하루씩 — 1차에 없는 날 = `foreign_pending`, 평일 한국 실행이 ECOS 값으로 채우고 `foreign_filled` 에 남김)
  · `records.forecasts`(증시 전망의 주 초 → 주말 국면 · 주 안에 난 판정 · 판정 기한) · `earnings`(미국, 다음 주 실적 발표 + 그 뒤 첫 순서).
- 상한 · 자르기 없음.

사용:
  python build_weekly.py --sat 2026-11-28 --out-dir deploy-briefing            # 공개 주소에서 평일 묶음을 읽음
  python build_weekly.py --sat 2026-11-28 --src-dir <받아 둔 briefing 폴더> --out-dir out
  python build_weekly.py --saturday-only --out-dir deploy-cards                # 미국 리포트 실행(test-daily-report.yml) — 토요일에만
  python build_weekly.py --fill-foreign <flows.json> --out-dir deploy-brief      # 한국 평일 실행(kr-stocks.yml) — 외국인 빠진 날 보강
"""

import argparse
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_briefing as BB  # noqa: E402
from build_briefing import MC, KST, RAW  # noqa: E402

V = 2
WD = "월화수목금토일"
# 한국은행 금융통화위원회 통화정책방향 결정 회의 — 한국은행이 공지한 날짜만 넣는다(비어 있으면 줄이 없다).
# 2027년 8회 = 2026-10-29 한국은행 발표(언론 보도로 확인). 금융안정회의(3 · 6 · 9 · 12월)는 금리 결정이 아니라 넣지 않는다. 2028년 일정은 발표되면 더한다
BOK_MPC = ["2027-01-14", "2027-02-25", "2027-04-09", "2027-05-27", "2027-07-15", "2027-08-26", "2027-10-15", "2027-11-25"]


def _day(s):
    return datetime.date.fromisoformat(s)


# 같은 실행이 방금 쓴 묶음 폴더(out-dir/briefing). 토요일 am 묶음(금요일 미국 장 · 14일 치 일정)은 아직 gh-pages 에 없어 여기서 먼저 읽는다
LOCAL_DIR = None


def _read(src_dir, name):
    """평일 묶음 하나 — 받아 둔 폴더가 있으면 그것, 없으면 같은 실행이 쓴 파일 → 공개 주소. 없으면 None."""
    if not src_dir and LOCAL_DIR and os.path.exists(os.path.join(LOCAL_DIR, name)):
        src_dir = LOCAL_DIR
    if src_dir:
        p = os.path.join(src_dir, name)
        if not os.path.exists(p):
            return None
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except ValueError:
            return None
    return BB._get_json(f"{RAW}/briefing/{name}")


def _daily(market, mon, src_dir):
    """그 주(월 ~ 금) 장 날짜마다 평일 묶음 → ([묶음…] 장 날짜순, [묶음이 빠진 장 날짜…])."""
    out, missing = [], []
    for i in range(5):
        td = mon + datetime.timedelta(days=i)
        if not MC.is_session(market, td):
            continue
        b = _bundle_of(market, td, src_dir)   # 미국 장 날짜의 묶음 = 다음 날 아침(금요일 장 = 토요일 am)
        if not b:
            missing.append(td.isoformat())
            continue
        out.append(b)
    return out, missing


def _bundle_of(market, td, src_dir):
    """장 날짜 td 의 평일 묶음(미국 = 다음 날 am · 한국 = 그날 pm). 그 장 숫자가 아니면 None."""
    name = f"{(td + datetime.timedelta(days=1)).isoformat()}-am.json" if market == "us" else f"{td.isoformat()}-pm.json"
    b = _read(src_dir, name)
    return b if b and b.get("session") == "open" and b.get("trade_date") == td.isoformat() and not b.get("ahead") else None


def _prev_close(market, mon, src_dir):
    """지난주 마지막 장 종가 {지수 이름: 종가} — 지난주 마지막 묶음. 없으면 {} (부르는 쪽이 첫 장 등락으로 되짚음)."""
    td = _day(MC.prev_session(market, mon.isoformat()))
    b = _bundle_of(market, td, src_dir)
    return {i["name"]: i["close"] for i in (b or {}).get("close", {}).get("indices") or [] if i.get("close") is not None}


def _week(market, mon, src_dir):
    """한 주 요약 — 요일별 지수 · 주간 지수 등락 · 주간 업종 등락."""
    days, missing = _daily(market, mon, src_dir)
    fri = mon + datetime.timedelta(days=4)
    week = {"from": mon.isoformat(), "to": fri.isoformat(), "missing_days": missing,
            "days": [{"date": b["trade_date"], "weekday": WD[_day(b["trade_date"]).weekday()],
                      "indices": b["close"]["indices"]} for b in days],
            "indices": [], "sectors": []}
    if not days:
        return week, days
    first, last = days[0], days[-1]
    f_ix = {i["name"]: i for i in first["close"]["indices"]}
    prev_ix = _prev_close(market, mon, src_dir)
    for i in last["close"]["indices"]:
        f = f_ix.get(i["name"]) or {}
        prev = prev_ix.get(i["name"])
        if prev is None and None not in (f.get("close"), f.get("chg_pct")):   # 지난주 묶음이 없으면 첫 장 등락으로 되짚음(반올림 탓에 조금 어긋남)
            prev = f["close"] / (1 + f["chg_pct"] / 100)
        if prev is None or i.get("close") is None:
            continue
        week["indices"].append({"name": i["name"], "close": i["close"], "prev_close": BB._r(prev),
                                "chg_pct": BB._r((i["close"] / prev - 1) * 100),
                                "prev_basis": "bundle" if i["name"] in prev_ix else "derived"})
    week["movers"] = _movers(days)
    acc = {}
    for b in days:
        for s in b["close"].get("sectors") or []:
            if s.get("chg_pct") is None:
                continue
            a = acc.setdefault(s["name"], [1.0, 0])
            a[0] *= 1 + s["chg_pct"] / 100
            a[1] += 1
    week["sectors"] = sorted(({"name": k, "chg_pct": BB._r((v[0] - 1) * 100), "days": v[1]} for k, v in acc.items()),
                             key=lambda s: s["chg_pct"])
    return week, days


def _movers(days):
    """종목 한 주 등락 — 평일 묶음 movers 의 하루 등락을 곱해 이은 값. daily = 하루씩(그래프 재료), days = 값이 있던 장 날 수.
    묶음에 빠진 날이 있는 종목은 days 가 주의 장 날 수보다 작다(그 종목을 쓸지는 받는 쪽이 고른다)."""
    acc = {}
    for b in days:
        for m in b["close"].get("movers") or []:
            if m.get("chg_pct") is None or not m.get("ticker"):
                continue
            a = acc.setdefault(m["ticker"], {"name": m.get("name"), "ticker": m["ticker"], "f": 1.0, "daily": []})
            a["f"] *= 1 + m["chg_pct"] / 100
            a["daily"].append({"date": b["trade_date"], "chg_pct": m["chg_pct"]})
    return sorted(({"name": a["name"], "ticker": a["ticker"], "chg_pct": BB._r((a["f"] - 1) * 100),
                    "days": len(a["daily"]), "daily": a["daily"]} for a in acc.values()), key=lambda m: m["chg_pct"])


def _foreign_days(days, mon):
    """외국인 순매수 하루씩 [{day, kospi, kosdaq, cum20}] — 평일 묶음 figures 를 칸의 day 로 모음(ECOS 가 하루 늦어 금요일 값은 토요일에 없을 수 있다)."""
    fri = (mon + datetime.timedelta(days=4)).isoformat()
    key = {"외국인 순매수 코스피": "kospi", "외국인 순매수 코스닥": "kosdaq", "외국인 순매수 코스피 20거래일 누적": "cum20"}
    rows = {}
    for b in days:
        for f in b["close"].get("figures") or []:
            d = f.get("day")
            if f.get("name") in key and d and mon.isoformat() <= d <= fri and f.get("v") is not None:
                rows.setdefault(d, {"day": d, "weekday": WD[_day(d).weekday()]})[key[f["name"]]] = f["v"]
    return [rows[d] for d in sorted(rows)]


def _foreign_pending(rows, mon):
    """그 주 한국 장 날짜 가운데 외국인 값이 아직 없는 날 — 1차(토요일)에 적고, 평일 한국 실행이 ECOS 값으로 보강한다(fill_foreign)."""
    have = {r["day"] for r in rows if r.get("kospi") is not None}
    return [d.isoformat() for d in (mon + datetime.timedelta(days=i) for i in range(5))
            if MC.is_session("kr", d) and d.isoformat() not in have]


FLOW_WINDOW = 20   # 20거래일 누적 — analyze_kr.FLOW_WINDOW 와 같게


def _flow_rows(flows, days):
    """ECOS 일별 자료(kr-stocks data/flows.json) → 그날 {day, weekday, kospi, kosdaq, cum20}. 평일 묶음 figures 와 같은 셈(억원 · 반올림)."""
    d = (flows or {}).get("daily") or {}
    fk, fq = d.get("foreign_kospi") or [], {x["day"]: x["v"] for x in d.get("foreign_kosdaq") or []}
    out = {}
    for i, x in enumerate(fk):
        if x["day"] not in days or x.get("v") is None:
            continue
        r = {"day": x["day"], "weekday": WD[_day(x["day"]).weekday()], "kospi": round(x["v"])}
        if fq.get(x["day"]) is not None:
            r["kosdaq"] = round(fq[x["day"]])
        r["cum20"] = round(sum(y["v"] for y in fk[max(0, i - FLOW_WINDOW + 1):i + 1]))
        out[x["day"]] = r
    return out


def fill_foreign(today, flows, out_dir, src_dir=None):
    """보강 — 가장 가까운 지난 토요일의 한국 주간 묶음 두 개(토 pm 돌아보기 · 일 pm 미리 보기)에서 `week.foreign_pending` 날을 ECOS 값으로 채운다.
    채운 날은 `week.foreign_filled` [{day, at}] 에 남긴다. 채울 것이 없거나 바뀐 것이 없으면 쓰지 않는다(gh-pages 쓰기 0). 이미 낸 글은 고치지 않는다."""
    sat = today - datetime.timedelta(days=(today.weekday() - 5) % 7)
    if sat == today:
        return 0
    now = datetime.datetime.now(KST).isoformat(timespec="seconds")
    n = 0
    for name in (f"{sat.isoformat()}-pm.json", f"{(sat + datetime.timedelta(days=1)).isoformat()}-pm.json"):
        b = _read(src_dir, name)
        w = (b or {}).get("week") or {}
        pend = w.get("foreign_pending") or []
        if not pend:
            continue
        got = _flow_rows(flows, set(pend))
        if not got:
            print(f"[외국인 보강] {name} 기다림 {', '.join(pend)} — ECOS 에 아직 없음")
            continue
        rows = {r["day"]: r for r in w.get("foreign_days") or []}
        rows.update(got)
        w["foreign_days"] = [rows[d] for d in sorted(rows)]
        w["foreign_pending"] = [d for d in pend if d not in got]
        w["foreign_filled"] = (w.get("foreign_filled") or []) + [{"day": d, "at": now} for d in sorted(got)]
        os.makedirs(os.path.join(out_dir, "briefing"), exist_ok=True)
        with open(os.path.join(out_dir, "briefing", name), "w", encoding="utf-8") as f:
            f.write(json.dumps(b, ensure_ascii=False, separators=(",", ":")))
        n += 1
        print(f"[외국인 보강] {name} 채움 {', '.join(sorted(got))} · 남음 {len(w['foreign_pending'])}")
    return n


def _forecasts(market, mon, days, src_dir):
    """증시 전망의 한 주 — 주 초 → 주말 국면. 평일 묶음 hypotheses(그날 국면) · hypotheses_closed(판정 난 전망)를 url 로 이음.
    start = 지난주 마지막 묶음의 국면(그 주에 새로 연 전망은 None, opened = 처음 보인 장 날짜) · end = 주 마지막 묶음의 국면 · closed = 주 안에 난 판정.
    국면 칸이 없는 옛 묶음이면 state 가 None 이다."""
    def snap(h, b):
        return {"day": h.get("state_day") or b["trade_date"], "state": h.get("state"), "note": h.get("note")}
    fri = (mon + datetime.timedelta(days=4)).isoformat()
    prev = _bundle_of(market, _day(MC.prev_session(market, mon.isoformat())), src_dir) or {}
    rows = {}
    for h in prev.get("hypotheses") or []:
        rows[h["url"]] = {"label": h.get("label"), "event": h.get("event"), "url": h["url"], "end_day": h.get("end_day"),
                          "opened": None, "start": snap(h, prev), "end": None, "closed": None}
    for b in days:
        for h in b.get("hypotheses") or []:
            r = rows.setdefault(h["url"], {"label": h.get("label"), "event": h.get("event"), "url": h["url"], "end_day": h.get("end_day"),
                                           "opened": b["trade_date"], "start": None, "end": None, "closed": None})
            r["end"], r["end_day"] = snap(h, b), h.get("end_day") or r["end_day"]
        for c in b.get("hypotheses_closed") or []:
            if not (mon.isoformat() <= str(c.get("day") or "") <= fri):
                continue
            r = rows.setdefault(c["url"], {"label": c.get("title"), "event": None, "url": c["url"], "end_day": None,
                                           "opened": None, "start": None, "end": None, "closed": None})
            r["closed"] = {k: c.get(k) for k in ("day", "result", "happened", "note")}
    last = days[-1] if days else {}
    still = {h["url"] for h in last.get("hypotheses") or []}
    for r in rows.values():   # open = 주 마지막 묶음에도 열려 있음(다음 주로 넘어가는 전망)
        r["open"] = r["url"] in still
    return list(rows.values())


def _earnings(calendar, mon):
    """다음 주(월 ~ 금) 미국 실적 발표 + 그 뒤 첫 순서(다음 주에 없을 때 `다음 첫 순서` 한 줄 재료). calendar = 14일 치."""
    fri = (mon + datetime.timedelta(days=4)).isoformat()
    items, after = [], None
    for r in sorted((calendar or {}).get("items") or [], key=lambda r: r.get("day") or ""):
        if r.get("kind") != "EARNINGS" or not r.get("day") or r["day"] < mon.isoformat():
            continue
        sym = r.get("symbol", "")
        row = {"day": r["day"], "weekday": WD[_day(r["day"]).weekday()], "symbol": sym, "name": BB.US_NAME.get(sym, sym),
               "time": "장 마감 뒤" if r.get("after_close") else "장 시작 전"}
        if r["day"] <= fri:
            items.append(row)
        elif after is None:
            after = row
    return {"items": items, "after": after, "calendar_to": (calendar or {}).get("to")}


def _kr_figures(days, mon):
    """한국 주간 숫자 — 외국인 순매수 합(값이 있는 날만, 날짜를 같이 줌) · 원/달러 주간 변화."""
    fri = mon + datetime.timedelta(days=4)
    seen, fx = {}, []
    for b in days:
        for f in b["close"].get("figures") or []:
            d = f.get("day")
            if not d or not (mon.isoformat() <= d <= fri.isoformat()) or f.get("v") is None:
                continue
            if f["name"] in ("외국인 순매수 코스피", "외국인 순매수 코스닥"):
                seen.setdefault(f["name"], {})[d] = f["v"]
            elif f["name"] == "원/달러 환율":
                fx.append(f)
    out = [{"name": f"{k} 주간 합", "v": round(sum(v.values())), "unit": "억원", "days": sorted(v)} for k, v in seen.items()]
    if fx:
        fx.sort(key=lambda f: f["day"])
        a, z = fx[0], fx[-1]
        if a.get("chg_1d") is not None:
            prev = a["v"] - a["chg_1d"]
            out.append({"name": "원/달러 환율", "v": z["v"], "unit": "원", "day": z["day"],
                        "prev_week": BB._r(prev, 1), "chg_week": BB._r(z["v"] - prev, 1)})
    return out


def _second_thursday(y, m):
    d = datetime.date(y, m, 1)
    d += datetime.timedelta(days=(3 - d.weekday()) % 7)
    return d + datetime.timedelta(days=7)


def _kr_events(mon):
    """다음 주 한국 일정 — 날짜가 정해진 것만. 발표일이 휴일이면 다음 영업일로 옮긴다."""
    rows, fri = [], mon + datetime.timedelta(days=4)
    for i in range(5):
        d = mon + datetime.timedelta(days=i)
        if not MC.is_session("kr", d):
            rows.append((d, "", "한국 증시 휴장", "holiday"))
            continue
        s = MC.session("kr", d)
        if s and f"{s.open:%H:%M}" != "09:00":
            rows.append((d, f"{s.open:%H:%M}", "한국 증시 늦게 시작", "session"))
    months = {(mon.year, mon.month), (fri.year, fri.month)}
    for y, m in months:
        exp = _second_thursday(y, m)
        while not MC.is_session("kr", exp):   # 만기일이 휴장이면 앞 거래일
            exp -= datetime.timedelta(days=1)
        if mon <= exp <= fri:
            rows.append((exp, "장중", "선물 · 옵션 동시 만기" if m in (3, 6, 9, 12) else "옵션 만기", "expiry"))
        pm_ = 12 if m == 1 else m - 1
        for dom, what in ((1, f"{pm_}월 수출입 동향"), (11, f"{m}월 1 ~ 10일 수출입"), (21, f"{m}월 1 ~ 20일 수출입")):
            d = datetime.date(y, m, dom)
            while d.weekday() >= 5 or d.isoformat() in MC.KR_HOLIDAYS:
                d += datetime.timedelta(days=1)
            if mon <= d <= fri:
                rows.append((d, "09:00", what, "trade"))
    for s in BOK_MPC:
        d = _day(s)
        if mon <= d <= fri:
            rows.append((d, "오전", "한국은행 금융통화위원회 기준금리 결정", "bok"))
    return [{"day": d.isoformat(), "weekday": WD[d.weekday()], "time": t, "what": w, "market": "KR", "kind": k}
            for d, t, w, k in sorted(rows, key=lambda r: (r[0], r[1]))]


def _us_events(calendar, mon):
    """다음 주 미국 일정 — day = 미국 날짜, time = 한국 시각(build_briefing 과 같은 셈)."""
    rows = []
    for i in range(5):
        d = mon + datetime.timedelta(days=i)
        if not MC.is_session("us", d):
            rows.append({"day": d.isoformat(), "weekday": WD[d.weekday()], "time": "", "what": "미국 증시 휴장", "market": "US", "kind": "holiday"})
            continue
        for r in BB._event_rows(calendar, d.isoformat()):
            rows.append({"day": d.isoformat(), "weekday": WD[d.weekday()], "time": r["time"], "what": r["what"], "market": "US", "kind": "event"})
    return rows


def build(sat, src_dir=None, monday_bundle=None):
    """토요일 날짜 → 주간 묶음 네 개 [(파일 이름, 묶음)…]."""
    mon = sat - datetime.timedelta(days=5)
    sun, nmon = sat + datetime.timedelta(days=1), sat + datetime.timedelta(days=2)
    us_week, us_days = _week("us", mon, src_dir)
    kr_week, kr_days = _week("kr", mon, src_dir)
    kr_week["figures"] = _kr_figures(kr_days, mon)
    kr_week["foreign_days"] = _foreign_days(kr_days, mon)
    kr_week["foreign_pending"] = _foreign_pending(kr_week["foreign_days"], mon)   # 1차에 없는 날(금요일은 늘 · ECOS 가 늦은 날) — 평일 한국 실행이 보강
    kr_week["last_figures"] = (kr_days[-1]["close"].get("figures") or []) if kr_days else []   # 주 마지막 묶음 숫자 그대로(20거래일 누적 · 연속 일수 — 다음 주가 출발하는 자리)
    sat_am = _read(src_dir, f"{sat.isoformat()}-am.json") or {}
    us_ev = _us_events(sat_am.get("calendar"), nmon)
    kr_ev = _kr_events(nmon)
    nfri = nmon + datetime.timedelta(days=4)
    span = {"from": nmon.isoformat(), "to": nfri.isoformat()}
    us_last = ({"trade_date": us_days[-1]["trade_date"], "indices": us_days[-1]["close"]["indices"],
                "sectors": us_days[-1]["close"]["sectors"]} if us_days else None)
    hyp = {"us": (us_days[-1] if us_days else {}).get("hypotheses") or [], "kr": (kr_days[-1] if kr_days else {}).get("hypotheses") or []}
    # Newfact 기록의 한 주 — 증시 전망만. 이슈 기록은 날마다 쌓는 운영 파일이 아직 없어 빈 칸(생기면 issues 에 `지난주 → 이번 주`)
    rec = {"us": {"issues": [], "forecasts": _forecasts("us", mon, us_days, src_dir)},
           "kr": {"issues": [], "forecasts": _forecasts("kr", mon, kr_days, src_dir)}}
    earn = _earnings(sat_am.get("calendar"), nmon)
    lnk = {"us": (us_days[-1] if us_days else {}).get("links") or {}, "kr": (kr_days[-1] if kr_days else {}).get("links") or {}}

    def doc(date, slot, kind, m, week, events, **more):
        return dict({"v": V, "kind": kind, "date": date.isoformat(), "slot": slot, "market": m.upper(),
                     "session": "open" if week["days"] else "closed",   # 그 주에 장이 하루도 없었으면(묶음이 하나도 없으면) 그 편 skip
                     "week": week, "next_week": dict(span, items=events),
                     "records": rec[m], "hypotheses": hyp[m], "links": lnk[m]}, **more)

    outs = [
        (f"{sat.isoformat()}-pm.json", doc(sat, "pm", "week-review", "kr", kr_week, kr_ev + us_ev, us_last=us_last)),
        (f"{sun.isoformat()}-am.json", doc(sun, "am", "week-review", "us", us_week, us_ev)),
        (f"{sun.isoformat()}-pm.json", doc(sun, "pm", "week-preview", "kr", kr_week, kr_ev + us_ev, us_last=us_last)),
    ]
    # 월요일 미국 미리 보기 = 토요일 실행이 미리 만든 월요일 묶음(금요일 마감 숫자 · 월요일 밤 일정 · 한국장 시작 줄)에 주간 칸을 더한다
    base = monday_bundle or _read(src_dir, f"{nmon.isoformat()}-am.json")
    if base:
        outs.append((f"{nmon.isoformat()}-am.json", dict(base, kind="week-preview", week=us_week, next_week=dict(span, items=us_ev),
                                                               records=rec["us"], earnings=earn)))
    return outs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sat", help="토요일 날짜 YYYY-MM-DD (기본 = 오늘이나 그 전 가장 가까운 토요일)")
    ap.add_argument("--src-dir", help="평일 묶음을 받아 둔 폴더(없으면 공개 주소)")
    ap.add_argument("--out-dir", default="deploy-briefing")
    ap.add_argument("--saturday-only", action="store_true",
                    help="오늘(KST)이 토요일일 때만 만든다 — 평일 실행이 지난 토요일 치를 다시 만들어 월요일 묶음을 덮지 않게")
    ap.add_argument("--fill-foreign", metavar="FLOWS_JSON",
                    help="보강만 — 지난 토요일 한국 주간 묶음의 빠진 외국인 날을 이 ECOS 파일(kr-stocks data/flows.json)로 채움(평일 한국 실행)")
    a = ap.parse_args()
    today = datetime.datetime.now(KST).date()
    if a.fill_foreign:
        if not os.path.exists(a.fill_foreign):
            print(f"[외국인 보강] {a.fill_foreign} 없음 — 건너뜀")
            return 0
        with open(a.fill_foreign, encoding="utf-8") as f:
            flows = json.load(f)
        fill_foreign(_day(a.sat) + datetime.timedelta(days=2) if a.sat else today, flows, a.out_dir, a.src_dir)
        return 0
    if a.saturday_only and not a.sat and today.weekday() != 5:
        print(f"[주간 묶음] 오늘({today} {WD[today.weekday()]})은 토요일이 아님 — 건너뜀")
        return 0
    sat = _day(a.sat) if a.sat else today
    while sat.weekday() != 5:
        sat -= datetime.timedelta(days=1)
    global LOCAL_DIR
    LOCAL_DIR = os.path.join(a.out_dir, "briefing")
    # 같은 실행의 build_briefing 이 방금 쓴 월요일 묶음이 있으면 그것에 더한다
    mon_path = os.path.join(a.out_dir, "briefing", f"{(sat + datetime.timedelta(days=2)).isoformat()}-am.json")
    mon_local = None
    if os.path.exists(mon_path):
        with open(mon_path, encoding="utf-8") as f:
            mon_local = json.load(f)
    now = datetime.datetime.now(KST).isoformat(timespec="seconds")
    os.makedirs(os.path.join(a.out_dir, "briefing"), exist_ok=True)
    for name, out in build(sat, a.src_dir, mon_local):
        out["generated"] = now
        body = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
        with open(os.path.join(a.out_dir, "briefing", name), "w", encoding="utf-8") as f:
            f.write(body)
        w = out["week"]
        print(f"[주간 묶음] {name} {len(body.encode('utf-8')):,}B {out['kind']} 장 {len(w['days'])}일 · 빠진 날 {len(w['missing_days'])}"
              f" · 다음 주 일정 {len(out['next_week']['items'])} · 종목 {len(w.get('movers') or [])} · 증시 전망 {len(out['records']['forecasts'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
