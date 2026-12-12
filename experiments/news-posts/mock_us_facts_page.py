"""Newfact 브리핑 미국판 날짜별 페이지 목업 — 한국판(mock_kr_facts_page)과 같은 꼴: 중요 Newfact 카드 · 분야 탭 · 방향 막대 · 목록 · 팝업.

    python experiments/news-posts/mock_us_facts_page.py [--day YYYY-MM-DD] [--state <report-state 폴더>]

재료(한국 시간 그날):
- 기사 = gh-pages news_store_home.json(미국 홈 · 데일리가 같이 쓰는 CNBC 공용 처리, 8일치) — 한국어 제목 · 요약 · 분야(issue) · 방향(market_dir) · 관련 종목(scores 관련도 2 이상).
  팝업 줄 = 데일리 요약 다섯 줄(report-state news_summaries.json, --state) → 없으면 홈 news.json lines → 없으면 사실 · 요약 한 줄.
- 방송 = gh-pages news.json 의 방송 줄(kind=media: 제목 · 줄 · 분야 · 방향 · 방송 n곳 · 채널).
- 관련 종목 값 = gh-pages search/us.json(블로그 검색 목록 최신 값).
한국판과 다른 점: 기사마다 출처가 한 곳(CNBC 기사 요약)이라 `보도 n곳` 이 없다 — 팝업 맨 아래에 `CNBC 기사` 출처 + 작은 원문 링크(헌법 제13조 ②).
중요 Newfact = 여러 방송이 다룬 소식(`방송 n곳`) · 같은 분야 기사 묶음(`n건`). 목록 순서 = 시각(최근이 위). AI 0 · 로컬 HTML 만.
"""
import datetime
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import mock_kr_facts_page as KP  # noqa: E402
import news_store as NS  # noqa: E402
dk, NP = KP.dk, KP.NP

KST = datetime.timezone(datetime.timedelta(hours=9))


def kday(t):
    return KP.kst(t).date().isoformat()


def articles(day, summaries, home):
    """그날(한국 날짜) CNBC 기사 — AI 처리가 끝나 한국어 제목이 있는 것만."""
    store = KP._git("origin/gh-pages:news_store_home.json") or {}
    lines_by_link = {i.get("link"): i.get("lines") for i in home if i.get("lines") and i.get("kind") != "media"}
    heads = {NS.headline(x) for x in store.values() if NS.headline(x)}
    out = []
    for x in store.values():
        if not x.get("ai_model") or not NS.headline(x) or kday(x["published_at"]) != day:
            continue
        lines = (summaries.get(x["item_id"]) or {}).get("lines") or lines_by_link.get(x.get("url")) or []
        if any(l in heads for l in lines):   # 원문 첫 문단 대신 그 쪽 `관련 기사` 제목 목록을 읽어 요약한 줄(골드바 기사 12-10) — 다른 기사 제목이면 그 줄 전체를 버림
            lines = []
        lines = lines or [l for l in (x.get("fact"), NS.summary(x)) if l and l != NS.headline(x)] or [NS.headline(x)]
        one = next((l for l in [NS.summary(x)] + lines if l and l != NS.headline(x)), "")   # 목록 한 줄 = 제목과 다른 요약만(같으면 비움)
        out.append({"id": x["item_id"], "title": NS.headline(x), "sum": one, "lines": [l for l in lines if l],
                    "at": x["published_at"], "tab": NP.tab_of(dk.ISSUE_KO.get(x.get("issue") or "OTHER", "그 밖")),
                    "dir": x.get("market_dir") if x.get("market_dir") in ("positive", "negative", "uncertain") else "neutral",
                    "tickers": NS.related(x), "url": x.get("url"), "src": x.get("source") or "CNBC"})
    return out


def media(day, home):
    """그날(한국 날짜) 미국 방송 줄 — 홈 news.json 의 kind=media."""
    out = []
    for i in home:
        if i.get("kind") != "media" or kday(i["published"].replace(" ", "T") + ("" if "+" in i["published"] or "Z" in i["published"] else "Z")) != day:
            continue
        d = i.get("direction")
        out.append({"id": hashlib.sha1((i["title"] + i["published"]).encode()).hexdigest()[:12], "title": i.get("title_ko") or i["title"],
                    "sum": (i.get("lines") or [i.get("summary_ko") or ""])[0], "lines": i.get("lines") or [i.get("summary_ko") or ""],
                    "at": i["published"].replace(" ", "T") + "Z", "tab": NP.tab_of(i.get("tag") or "그 밖"),
                    "dir": d if d in ("positive", "negative", "uncertain") else "neutral", "tickers": [], "url": i.get("link"),
                    "src": i.get("source") or "", "n_ch": i.get("n_channels") or 1, "media": True})
    return out


def us_prices():
    out = {}
    for st in (KP._git("origin/gh-pages:search/us.json") or {}).get("stocks") or []:
        p = st.get("p") or {}
        if p.get("c") is not None:
            out[st["s"]] = (st.get("n") or st["s"], p["c"], p.get("chg"), st.get("u"))
    return out


def stock_box(tickers, px):
    """팝업 관련 종목 = 한국판과 같은 연한 바탕 한 열: 로고 · 이름(종목 페이지 링크) 왼쪽, 현재 가격 + 등락 오른쪽. 블로그 검색 목록에 있는 종목만."""
    cells = []
    for t in tickers:
        if t not in px:
            continue
        name, price, chg, url = px[t]
        logo = dk.name_logo(t, name, size=20).replace("margin-right:8px;", "margin-right:6px;", 1)
        nm = f'<a href="{dk.esc(url)}" style="color:#111;text-decoration:none;min-width:0;overflow:hidden;text-overflow:ellipsis;">{dk.esc(name)}</a>' if url else f'<span>{dk.esc(name)}</span>'
        val = f'<span style="color:#111;">${price:,.2f}</span> ' + (dk.emph_tri(dk.arrow(chg), px=dk.tri_px(14)) if chg is not None else "")
        cells.append(f'<span style="display:flex;align-items:center;justify-content:space-between;gap:12px;min-width:0;padding:6px 0;">'
                     f'<span style="display:flex;align-items:center;min-width:0;color:#111;white-space:nowrap;">{logo}{nm}</span>'
                     f'<span style="flex:none;white-space:nowrap;font-size:{dk.TINY};">{val}</span></span>')
    if not cells:
        return ""
    return f'<div data-no-tri="1" style="margin:34px 0 0 10px;padding:8px 12px;background:#F8FAFC;border-radius:8px;font-size:15px;line-height:23px;">{"".join(cells[:6])}</div>'


ORIG = f"flex:none;font-size:13px;line-height:19px;color:{dk.SUB};text-decoration:underline;text-underline-offset:3px;white-space:nowrap;"   # 원문 = 아주 작은 회색 링크(독자를 원문으로 내보내지 않게, 미국 리포트 팝업과 같음)


def item(a, px):
    """목록 한 줄(한국판과 같은 꼴) + 팝업(글머리 줄 · 관련 종목 · 맨 아래 `분야 · 출처` + 작은 원문 링크)."""
    t = KP.kst(a["at"])
    row = f'<span style="{KP.SUM}{KP.ONE_LINE}margin:1px 0 0;min-width:0;">{dk.esc(a["sum"])}</span>' if a["sum"] else ""
    head = dk.news_item(dk.esc(a["title"]), None, "", [row] if row else [], dk.pill_row(KP.labels_html(a["tab"], a["dir"])), [KP.hm(t)])
    pid = dk.news_pop_id("usf", a["id"])
    body = dk.news_pop_body(pid, a["title"], a["lines"])
    body = KP.pop_lines(body.replace(f"padding-left:{dk.POP_LI_PAD}px;", f"padding-left:{dk.POP_LI_PAD + 5}px;"))
    box = stock_box(a["tickers"], px)
    if a.get("media"):
        meta, link = " · ".join(x for x in (a["tab"], f'방송 {a["n_ch"]}곳' if a["n_ch"] > 1 else "", f'{a["src"]} 방송' if a["src"] else "방송") if x), ("영상 보기" if a["url"] else "")
    else:
        meta, link = f'{a["tab"]} · {a["src"]} 기사', "원문 보기 (영어)"
    link_html = f'<a href="{dk.esc(a["url"])}" target="_blank" rel="noopener" data-trhelp="skip" style="{ORIG}">{link}</a>' if link and a["url"] else ""
    body = body[:-len("</div>")] + box + (f'<span style="display:flex;justify-content:space-between;align-items:center;gap:12px;margin:{14 if box else 34}px 0 0 10px;padding:12px 0 0;{"" if box else "border-top:1px solid #E2E8F0;"}">'
                                          f'<span style="{KP.META}min-width:0;">{dk.esc(meta)}</span>{link_html}</span>') + "</div>"
    return dk.news_pop_wrap(head, pid) + body, pid


def issue_card(items, arts):
    """중요 Newfact — 여러 방송이 다룬 소식(`방송 n곳`, 많은 순) · 같은 분야 기사 2건 넘는 묶음마다 가장 최근 기사 (분야) `n건`. 줄을 누르면 그 팝업."""
    small = lambda t: f' <span style="color:{dk.SUB};font-size:{dk.TINY};white-space:nowrap;">- {dk.esc(t)}</span>'   # noqa: E731
    rows = [(a, dk.esc(a["title"]) + small(f'방송 {a["n_ch"]}곳')) for a in sorted((x for x in items if x.get("media") and x["n_ch"] > 1), key=lambda x: -x["n_ch"])]
    by = {}
    for a in arts:
        by.setdefault(a["tab"], []).append(a)
    for tab, hit in sorted(by.items(), key=lambda kv: -len(kv[1])):
        if len(hit) < 3 or tab in ("그 밖", "시장 · 기타"):
            continue
        a = sorted(hit, key=lambda x: x["at"])[-1]
        rows.append((a, dk.esc(a["title"]) + f' <span style="font-size:{int(dk.SMALL[:-2]) - 2}px;">({dk.esc(tab)})</span>' + small(f"{len(hit)}건")))
    if not rows:
        return ""
    lis = "".join(dk.dot_li(dk.news_pop_wrap(h, dk.news_pop_id("usf", a["id"])), size=3, lh=dk.LH_EMPH) for a, h in rows[:5])
    return (f'<div style="background:{KP.ISSUE_BG};border:1px solid {KP.ISSUE_BD};border-radius:10px;padding:{dk.EMPH_PAD - dk.VP_EMPH}px 14px;margin:0 0 8px;line-height:{dk.LH_EMPH};">'
            f'<span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:{KP.ISSUE_INK};margin:0 0 6px;">중요 Newfact</span>'
            f"<ul style='margin:0 0 -9px;padding:0;list-style:none;font-size:{dk.SMALL};color:#111;'>{lis}</ul></div>")


def week_dirs(day):
    """최근 7일 방향 건수 = 공용 처리 기사(8일치 보관)의 방향."""
    lo = (datetime.date.fromisoformat(day) - datetime.timedelta(days=6)).isoformat()
    out = {}
    for x in (KP._git("origin/gh-pages:news_store_home.json") or {}).values():
        if x.get("ai_model") and NS.headline(x) and lo <= kday(x["published_at"]) <= day:
            d = x.get("market_dir") if x.get("market_dir") in ("positive", "negative", "uncertain") else "neutral"
            out[d] = out.get(d, 0) + 1
    return out


def build(day, state=None):
    summaries = {}
    if state:
        p = os.path.join(state, "experiments", "daily-report", "output", "state", "news_summaries.json")
        if os.path.exists(p):
            summaries = json.load(open(p, encoding="utf-8"))
    home = (KP._git("origin/gh-pages:news.json") or {}).get("items") or []
    arts, med = articles(day, summaries, home), media(day, home)
    items = sorted(arts + med, key=lambda a: a["at"], reverse=True)
    px = us_prices()
    rows = []
    for a in items:
        h, pid = item(a, px)
        rows.append((h, a["tab"], pid, None))
    today = {}
    for a in items:
        today[a["dir"]] = today.get(a["dir"], 0) + 1
    chip_html, list_html = KP.news_list(rows)
    bars = dk.direction_bars(today, week_dirs(day), names=dk.DIR_FACT, today_label="오늘 Newfact", week_label="최근 7일 Newfact")
    y, m, dd = (int(x) for x in day.split("-"))
    page = (f'<span data-krfacts="1" data-head-title="Newfact 브리핑" data-head-date="{m}.{dd}" hidden></span><style>{KP.POP_CSS}</style>'
            + issue_card(items, arts) + chip_html + bars + list_html)
    return dk.WRAP_OPEN + page + dk.WRAP_CLOSE, {"day": day, "arts": len(arts), "media": len(med), "with_lines5": sum(1 for a in arts if len(a["lines"]) >= 3),
                                                 "with_stocks": sum(1 for a in arts if any(t in px for t in a["tickers"]))}


def main():
    args = sys.argv[1:]
    day = args[args.index("--day") + 1] if "--day" in args else datetime.datetime.now(KST).date().isoformat()
    state = args[args.index("--state") + 1] if "--state" in args else None
    body, n = build(day, state)
    out = os.path.join(KP.OUT, "mock_us_facts_day.html")
    print(dk.write_mock(body, out, "Newfact 브리핑 미국"), "·", n)


if __name__ == "__main__":
    main()
