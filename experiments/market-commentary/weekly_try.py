"""주간 시황 발행기 시험 화면 — 발행기가 그릴 본문을 Blogger 없이 목업 목록에 띄운다.

    python experiments/market-commentary/weekly_try.py                       # 확정 목업 글(mock_weekly) → 69절 칸 꼴로 바꿔 11-28 주 묶음으로
    python experiments/market-commentary/weekly_try.py --dry <폴더>          # 수집기 dry 시험 글 네 편(JSON, 이름 = {날짜}-{am|pm}.json) + 그 주 묶음

- 그리기 = weekly_render.render (발행기와 같은 함수). 배너 = 목업 자리 채우기 그림. 지수 1년 일봉 = 목업 정적 파일(운영은 발행기가 받음).
- 확정 목업 글 시험에서만: 11-23 ~ 27 주 묶음에는 증시 전망 국면 값이 없어(12-09 뒤부터 쌓임) 목업 글의 국면을 묶음에 채워 넣는다.
- 결과 = output/mock_weekly_pub_{kr|us}_{review|preview}.html (목업 목록 `주간 시황` 줄).
"""
import argparse
import json
import os

import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(BASE, ".."))
import design_kit as dk  # noqa: E402
import build_weekly as BW  # noqa: E402
import mock_weekly as MW  # noqa: E402
import story_render as SR  # noqa: E402
import weekly_render as WR  # noqa: E402

OUT = os.path.join(BASE, "output")


def _bars():
    kr = json.load(open(MW.IDX_BARS, encoding="utf-8"))
    us = json.load(open(MW.IDX_BARS_US, encoding="utf-8"))
    return {**kr, **us}


def _sentences_before(body, token):
    k = body.find(token)
    return len(WR.SENT_END.findall(body[:k])) if k >= 0 else None


def to69(col, b):
    """목업 글(옛 꼴) → 수집기 69절 칸 꼴. 그래프는 묶음 movers 이름으로 티커를 찾는다."""
    out = {k: col[k] for k in ("date", "slot", "kind", "title", "overview")}
    out.update(format="story", status="ready", rev=1, points=[], sectors=[], indexLine="")
    movers = {x["name"]: x["ticker"] for x in b["week"].get("movers") or []}
    ch = col.get("charts") or {}
    drivers = []
    for i, d in enumerate(col.get("drivers") or []):
        tok = f"@@CHART{i}@@"
        after = _sentences_before(d["body"], tok)
        x = {"heading": d["heading"], "body": d["body"].replace(tok, "")}
        if after is not None:
            if i == 0 and ch.get("cum"):
                x["chart"] = {"kind": "cum", "tickers": [movers.get(n) for n, _ in ch["cum"][:2] if movers.get(n)], "after": after}
            elif i == 1 and ch.get("foreign"):
                x["chart"] = {"kind": "foreign", "after": after}
            elif i == 1 and ch.get("idx"):
                x["chart"] = {"kind": "idx", "names": list(ch["idx"]["names"]), "after": after}
        drivers.append(x)
    out["drivers"] = drivers
    review = col["kind"] == "week-review"
    if review:
        out.update(day_notes=col.get("day_notes") or {}, takeaway=col.get("takeaway") or "", thoughts=col.get("thoughts") or [],
                   tail=col.get("tail"))
    else:
        out["watch"] = [{"sector": s, "event": e, "why": w} for s, e, w in (col.get("watch") or {}).get("events") or []]
        out["views"] = col.get("views") or []
        out["carry"] = col.get("carry") or {}
        e = col.get("earnings") or {}
        out["earnings_note"] = e.get("after") if not e.get("items") else ""
    # 기록: 목업 줄을 묶음 증시 전망 줄과 이름으로 짝지어 풀이(records_notes) + 국면 값(시험용 채움)
    notes = {}
    fc = {f["label"]: f for f in (b.get("records") or {}).get("forecasts") or []}
    for label, was, now, text in (col.get("records") or {}).get("forecasts") or []:
        f = fc.get(label)
        if not f:
            continue
        notes[f["url"]] = text
        f["start"] = {**(f.get("start") or {}), "state": was if was not in (None, "개시") else None}
        if was == "개시":
            f["opened"] = f.get("opened") or b["week"]["from"]
        f["end"] = {**(f.get("end") or {}), "state": now}
        f["open"] = True
    out["records_notes"] = notes
    return out


def page(col, b, review_col, bars, banner, fn):
    title, html, meta = WR.render(col, b, review_col=review_col, bars=bars, banner_url=banner, mood_base="story-mock/mood/")
    left = WR.leftover_tokens(html)
    out = os.path.join(OUT, fn)
    dk.write_mock(html, out, WR.EDITION[col["kind"]])
    print(f"{fn} — {title} · 라벨 {meta['labels']}" + (f" · 남은 표시 {left}" if left else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", help="수집기 dry 글 폴더(JSON 네 편) — 없으면 확정 목업 글")
    ap.add_argument("--src-dir", help="평일 묶음을 받아 둔 폴더(주간 묶음 만들 때)")
    ap.add_argument("--sat", default=MW.SAT)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    import shutil
    shutil.copytree(os.path.join(BASE, "static", "mood"), os.path.join(OUT, "story-mock", "mood"), dirs_exist_ok=True)
    bundles = {name: b for name, b in BW.build(BW._day(a.sat), a.src_dir)}
    names = sorted(bundles)   # 토 pm · 일 am · 일 pm · 월 am
    keys = {"kr_review": names[0], "us_review": names[1], "kr_preview": names[2], "us_preview": names[3]}
    bars = _bars()
    if a.dry:
        cols = {k: json.load(open(os.path.join(a.dry, v), encoding="utf-8")) for k, v in keys.items() if os.path.exists(os.path.join(a.dry, v))}
    else:
        src = {"kr_review": MW.KR_REVIEW, "us_review": MW.US_REVIEW, "kr_preview": MW.KR_PREVIEW, "us_preview": MW.US_PREVIEW}
        cols = {k: to69(src[k], bundles[keys[k]]) for k in src}
    for k in ("kr_review", "us_review", "kr_preview", "us_preview"):
        if k not in cols:
            print(f"{k} 글 없음 — 건너뜀")
            continue
        b = bundles[keys[k]]
        mood = SR.mood_of(WR.week_brief(b)["close"]["indices"]) or "flat"
        review_col = cols.get(k.replace("preview", "review")) if k.endswith("preview") else None
        page(cols[k], b, review_col, bars, MW.BANNERS[mood], f"mock_weekly_pub_{k}.html")


if __name__ == "__main__":
    main()
