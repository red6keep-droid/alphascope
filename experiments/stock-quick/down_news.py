# -*- coding: utf-8 -*-
"""종목마다 최근 7일 상승 · 하락 뉴스 — 종목 파일(<시장>/<코드>.json)의 `good`(상승) · `bad`(하락) 칸. MY 보유 종목의 `상승 요인` · `하락 요인` 줄이 읽는다(my_page.js alerts).
good · bad = {d 만든 날, n 최근 7일 그 방향 뉴스 건수, i: [{t 제목, w 시각 · 매체, tm 시각, p 팝업 글(HTML)}]} — i 는 많아야 MAX 건, 새 것부터.
새 수집 · AI 0 : 종목 페이지와 같은 재료(분류된 기사 · 요약 줄 · 한국 방송 이슈 · 사건별 사실)만 다시 고른다.
건수(미국) = 종목 페이지 뉴스 막대 `최근 7일` 과 같은 셈(관련도 1 이상), 한국 = 방송 이슈 + 기사 사건."""
import datetime
import re
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import design_kit as dk  # noqa: E402

KST = datetime.timezone(datetime.timedelta(hours=9))
DAYS, MAX = 7, 5
_WORD = re.compile(r"[가-힣A-Za-z0-9]{2,}")


def _ts(s):
    try:
        t = datetime.datetime.fromisoformat(str(s or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)


def _same(a, b):
    """같은 소식 = 제목 낱말이 절반 넘게 겹침."""
    x, y = set(_WORD.findall(a)), set(_WORD.findall(b))
    return bool(x and y) and len(x & y) * 2 > min(len(x), len(y))


def _item(title, lines, at, src, url=None, kind="기사"):
    h = dk.news_pop_body("x", title, lines, source=src if kind == "기사" else "", kind=kind, url=url)
    tm = at.astimezone(KST).strftime("%m.%d %H:%M")
    return {"t": title, "tm": tm, "w": " · ".join(x for x in (tm, src) if x), "p": re.sub(r"^<div [^>]*>|</div>$", "", h)}


def _pick(rows):
    """rows = [(순위 열쇠, 시각, 제목, 만들 값)] → 앞 순위부터 겹치지 않게 MAX 건, 새 것부터."""
    got = []
    for r in sorted(rows, key=lambda r: (r[0], -r[1].timestamp())):
        if len(got) < MAX and not any(_same(r[2], g[2]) for g in got):
            got.append(r)
    return [_item(*r[3]) for r in sorted(got, key=lambda r: r[1], reverse=True)]


def us(news, summ, now, src_ko=None, way="negative"):
    """news = {열쇠: 분류된 기사}, summ = {item_id: [요약 줄]}, way = positive · negative → {종목: 칸}. 팝업 줄 = 요약 줄, 두 줄이 안 되면 사실 문장 + 요약 한 줄."""
    cut, n, rows = now - datetime.timedelta(days=DAYS), {}, {}
    for x in news.values():
        at = _ts(x.get("published_at"))
        if not at or at < cut:
            continue
        for sc in x.get("scores") or []:
            if sc.get("direction") != way or (sc.get("relevance") or 0) < 1:
                continue
            t = sc["ticker"]
            n[t] = n.get(t, 0) + 1
            title, lines = x.get("title_ko") or x.get("fact"), [y for y in summ.get(x.get("item_id")) or [] if y]
            if not x.get("fact") or not title:
                continue   # 사실 문장 검사에서 떨어진 기사는 종목 페이지도 싣지 않는다
            full = len(lines) >= 2
            if not full:
                lines = [y for y in dict.fromkeys((x["fact"], x.get("detail"))) if y and y != title]
            if not lines:
                continue
            src = (src_ko or {}).get(x.get("source") or "", x.get("source") or "")
            src = "" if src == "googlenews" else src
            rows.setdefault(t, []).append(((sc["relevance"] < 2, bool(x.get("opinion")), not full), at, title, (title, lines, at, src, x.get("url"))))
    return {t: {"d": str(now.astimezone(KST).date()), "n": k, "i": _pick(rows.get(t) or [])} for t, k in n.items()}


def kr(RK, codes, now, way="negative"):
    """RK = render_kr(MEDIA_WEEK · 사건별 사실을 이미 읽은 모듈) → {코드: 칸}. 방송 줄은 한국 종목 페이지처럼 채널 이름 · 영상 링크 없이."""
    MF, out = RK.media_feed, {}
    for c in codes:
        rows = []
        for r in MF.for_kr_page(RK.MEDIA_WEEK, c):
            at, lines = _ts(r.get("published_at")), [y for y in r.get("lines") or [] if y]
            if r.get("split") or r.get("direction") != way or not at:
                continue
            lines = lines or [y for y in (r.get("note"),) if y]
            rows.append(((bool(len(lines) < 2),), at, r["topic"], (r["topic"], lines, at, "", None, "방송")))
        for e in RK._kr_facts_by_code().get(c, []):
            at, fs = _ts(e.get("at")), [(f.get("line") or f.get("what") or "", f.get("by") or "") for f in e.get("facts") or []]
            if e.get("dir") == way and at:
                rows.append(((False,), at, e["event"], (e["event"], [f for f in fs if f[0]], at, f'보도 {e.get("sourceCount")}곳')))
        if rows:
            items = _pick([r for r in rows if r[3][1]])
            for i in items:
                i["p"] = RK._no_generic_by(i["p"])
            out[c] = {"d": str(now.astimezone(KST).date()), "n": len(rows), "i": items}
    return out
