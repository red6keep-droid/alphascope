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


def rows(d):
    """[(한국 시각, 줄 HTML, 팝업 id 또는 None, 글 주소 또는 None)] 최근 순."""
    day = d["day"]
    evs = KP.events(d)
    px, kospi = KP.prices(day, {st["code"] for e in evs for st in e.get("stocks") or [] if st.get("code")})
    urls = KP.post_urls()
    posts = KP.posts_of(day)
    by_slug = {p.get("slug"): p for p in posts}
    out, used = [], set()
    for e in evs:
        p = by_slug.get(e.get("post"))
        if p:   # Newfact 기사가 있는 사건 = 기사 줄 · 누르면 기사로 (사용자 12-10)
            used.add(p["slug"])
            out.append((KP.kst(p["published"]), KP.post_item(p, e), None, p["url"]))
        else:
            t = KP.kst(e.get("at") or day + "T00:00:00Z")
            out.append((t, KP.event_item(e, day, px, kospi, urls, None, t), dk.news_pop_id("krf", e["event"]), None))
    out += [(KP.kst(it["at"]), KP.media_item(it), dk.news_pop_id("krm", it["title"] + it["at"]), None) for it in KP.media_of(day)]
    out += [(KP.kst(p["published"]), KP.post_item(p), None, p["url"]) for p in posts if p["slug"] not in used]
    out.sort(key=lambda r: -r[0].timestamp())
    return out


def card(d):
    rs = rows(d)[:SHOWN]
    lis = []
    for _, h, pid, href in rs:
        attr = f' data-news-pop="{dk.esc(pid)}"' if pid else f' data-row-link="1" data-href="{dk.esc(href)}"'
        lis.append(f'<li{attr} style="margin:0;padding:{KP.GAP_TOP}px {dk.ALIGN_PX}px {KP.GAP_TOP}px;line-height:{dk.LH_BODY};box-shadow:inset 0 1px 0 #E2E8F0;">{h}</li>')
    head = (f'<div style="display:flex;align-items:center;gap:12px;padding:0 0 6px;border-bottom:2px solid #eee;">'
            f'<h2 style="margin:0;font-size:20px;line-height:26px;font-weight:700;color:#111;">오늘의 Newfact</h2>'
            f'<a href="{page_url(d["day"])}" style="{ALL_LINK}">전체 보기{CHEV}</a></div>')
    ul = f'<ul style="margin:0;padding:0;list-style:none;font-size:{dk.SMALL};">{"".join(lis)}</ul>'
    return f'<span data-krfacts="1" hidden></span><style>{KP.POP_CSS}</style><section style="margin:23px 0 0;">{head}{ul}</section>', len(rs)


def main():
    KP.use_updown()   # 시안 — 방향 라벨 `상승 쪽 · 하락 쪽`
    d = KP.load(sys.argv[1] if len(sys.argv) > 1 else None)
    html, n = card(d)
    out = os.path.join(KP.OUT, "mock_home_newfact_card.html")
    print(dk.write_mock(dk.WRAP_OPEN + html + dk.WRAP_CLOSE, out, "한국 홈 오늘의 Newfact"), "· 줄", n)


if __name__ == "__main__":
    main()
