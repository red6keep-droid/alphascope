"""한국 홈 `오늘의 Newfact` 카드 목업 — 오늘의 Newfact 날짜별 페이지(mock_kr_facts_page)와 같은 줄 · 같은 팝업, 5줄만.

    python experiments/news-posts/mock_home_newfact_card.py      # output/mock_home_newfact_card.html

바뀌는 것(지금 홈 카드 대비):
- 제목 줄 오른쪽 `전체 보기 ›` → 그날 날짜별 페이지(/YYYY/MM/kr-market-news-YYYY-MM-DD.html). 꼴 = 페이지 팝업 `Newfact 기사 보기 ›` 와 같은 14 굵게 검정.
- 5줄만, `Newfact 10건 더 보기` 없음.
- 줄 = 날짜별 페이지 목록 줄(사건 이름 + 첫 사실 줄 한 줄 + 분야 · 방향 라벨 · 시각 — Newfact 기사 줄도), 순서 = 시각(최근이 위).
- 누르면: Newfact 기사가 있는 사건 · 글 = 그 기사로 바로(팝업 없음) / 그 밖 = 날짜별 페이지와 같은 팝업.
AI 0 · 로컬 HTML 만.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mock_kr_facts_page as KP  # noqa: E402
dk = KP.dk

SHOWN = 5
ALL_LINK = (f"display:inline-flex;align-items:center;gap:2px;margin-left:auto;flex:none;font-size:{dk.TINY};line-height:{dk.LH_TINY};"
            "color:#111;font-weight:700;text-decoration:none;white-space:nowrap;")   # 페이지 팝업 `Newfact 기사 보기 ›` 와 같은 꼴
CHEV = ('<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round"><path d="M6 4l4 4-4 4"/></svg>')


def page_url(day):
    y, m, _ = day.split("-")
    return f"https://www.newfact.app/{y}/{m}/kr-market-news-{day}.html"


def rows(d, keys=False):
    """[(한국 시각, 줄 HTML, 팝업 id 또는 None, 글 주소 또는 None)] 최근 순. keys=True 면 끝에 (글 slug, 사건의 글 slug) 를 더 붙인다."""
    day = d["day"]
    evs = KP.events(d)
    px, kospi = KP.prices(day, {st["code"] for e in evs for st in e.get("stocks") or [] if st.get("code")})
    urls = KP.post_urls()
    posts = KP.posts_of(day)
    by_slug = {p.get("slug"): p for p in KP.recent_posts()}   # 사건의 글은 날짜와 상관없이 — 전날 저녁에 쓴 글이 오늘 사건과 맞는 일이 있다
    out, used = [], set()
    for e in evs:
        p = by_slug.get(e.get("post"))
        if p and p.get("url"):   # Newfact 기사가 있는 사건 = 기사 줄 · 누르면 기사로 (사용자 12-10)
            used.add(p["slug"])
            t = KP.kst(p["published"])
            if t.date().isoformat() != day:   # 전날 글 = 줄 자리는 오늘 사건 시각으로(글 시각이면 오늘 줄 아래로 밀려 홈 10줄에서 빠짐), 줄에 보이는 시각은 글 시각
                t = KP.kst(e.get("at") or day + "T00:00:00Z")
            out.append((t, KP.post_item(p, e), None, p["url"], p["slug"], None))
        else:
            t = KP.kst(e.get("at") or day + "T00:00:00Z")
            out.append((t, KP.event_item(e, day, px, kospi, urls, None, t), dk.news_pop_id("krf", e["event"]), None, None, e.get("post") or None))
    out += [(KP.kst(it["at"]), KP.media_item(it), dk.news_pop_id("krm", it["title"] + it["at"]), None, None, None) for it in KP.media_of(day)]
    out += [(KP.kst(p["published"]), KP.post_item(p), None, p["url"], p["slug"], None) for p in posts if p["slug"] not in used]
    out.sort(key=lambda r: -r[0].timestamp())
    return out if keys else [r[:4] for r in out]


HOME_ROWS = 10   # 홈 자료에 싣는 줄 = 최근 팝업 줄 10(홈은 5줄). 전체는 `전체 보기` 날짜별 페이지 — 홈 파일 크기(방문자마다 받음)를 작게


def home_data(d):
    """한국 홈 `Newfact 브리핑` 자료(gh-pages kr-facts-home.json) — 줄 HTML · 팝업은 날짜별 페이지와 같은 코드로 미리 그린다.
    Newfact 기사(페이지가 있는 글)는 홈 `Newfact 주요 기사` 카드에 있어 뺀다: 글 줄(slug) · 글로 쓴 사건 줄(post). 남는 = 팝업 줄, 테마가 시각 순 5줄."""
    import datetime
    rs = [r for r in rows(d, keys=True) if r[2] and not r[4] and not r[5]]
    out = [{"at": t.isoformat(timespec="seconds"), "html": h, "pop": pid, "href": href, "slug": slug, "post": ev_post}
           for t, h, pid, href, slug, ev_post in rs[:HOME_ROWS]]
    stamp = KP.kst("2000-01-02T03:04:00+09:00")
    tpl = KP.post_item({"title": "@@T@@", "summary": "@@S@@", "published": stamp.isoformat()}).replace(KP.hm(stamp), "@@W@@")
    labels = {}
    for cat in dk.ISSUE_KO:
        for dd in ("up", "down", "neutral"):
            tab, dk_dir = KP.post_tab_dir({"cat": cat, "direction": dd})
            labels[f"{cat}|{dd}"] = dk.pill_row(dk.pill_row(KP.labels_html(tab, dk_dir)))   # news_item 이 한 번 더 pill_row
    tpl_l = KP.post_item({"title": "@@T@@", "summary": "@@S@@", "published": stamp.isoformat(), "cat": "OTHER", "direction": "neutral"}).replace(KP.hm(stamp), "@@W@@")
    assert labels["OTHER|neutral"] in tpl_l
    tpl_l = tpl_l.replace(labels["OTHER|neutral"], "@@L@@")
    css = KP.POP_CSS.replace("body:has([data-krfacts]) .pr-sticky{border-bottom:0;}", "").replace("[data-krfacts]", "[data-krfacts-home]")
    return {"generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "day": d["day"],
            "page": page_url(d["day"]) if KP.events(d) else None, "rows": out, "li": LI, "tpl": tpl, "tpl_labels": tpl_l, "labels": labels, "css": css}


LI = f"margin:0;padding:{KP.GAP_TOP}px 0;line-height:{dk.LH_BODY};box-shadow:inset 0 1px 0 #E2E8F0;"   # 줄 칸 = 날짜별 페이지 목록 줄, 좌우 여백만 0 — 미국 홈 뉴스 줄(.news-item)과 같은 시작선


def card(d):
    rs = rows(d)[:SHOWN]
    lis = []
    for _, h, pid, href in rs:
        attr = f' data-news-pop="{dk.esc(pid)}"' if pid else f' data-row-link="1" data-href="{dk.esc(href)}"'
        lis.append(f'<li{attr} style="{LI}">{h}</li>')
    head = (f'<div style="display:flex;align-items:center;gap:12px;padding:0 0 6px;border-bottom:2px solid #eee;">'
            f'<h2 style="margin:0;font-size:20px;line-height:26px;font-weight:700;color:#111;">오늘의 Newfact</h2>'
            f'<a href="{page_url(d["day"])}" style="{ALL_LINK}">전체 보기{CHEV}</a></div>')
    ul = f'<ul style="margin:0;padding:0;list-style:none;font-size:{dk.SMALL};">{"".join(lis)}</ul>'
    return f'<span data-krfacts="1" hidden></span><style>{KP.POP_CSS}</style><section style="margin:23px 0 0;">{head}{ul}</section>', len(rs)


def main():
    d = KP.load(sys.argv[1] if len(sys.argv) > 1 else None)
    html, n = card(d)
    out = os.path.join(KP.OUT, "mock_home_newfact_card.html")
    print(dk.write_mock(dk.WRAP_OPEN + html + dk.WRAP_CLOSE, out, "한국 홈 오늘의 Newfact"), "· 줄", n)


if __name__ == "__main__":
    main()
