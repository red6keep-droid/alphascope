"""주간 시황 · 주간 미리 보기 — 발행 화면 그리기.

수집기 글(columns/{날짜}-{am|pm}, kind = week-review · week-preview, 칸 = News-doc 시황 69절)과
주간 묶음(briefing/{날짜}-{am|pm}.json v2)을 받아 Blogger 본문 HTML 을 만든다. AI 0 · 새 수집 0(지수 1년 일봉만 발행기가 받아 넘김).

화면 짜임 = 12-09 사용자가 확정한 목업 네 장(mock_weekly.py) 그대로. 목업은 손으로 쓴 글 칸(옛 꼴)이라 page 만 따로 두고,
구획을 그리는 함수는 모두 이 파일 것을 같이 쓴다.

    render(col, bundle, review_col=None, bars=None, banner_url=None, banner_alt="", mood_base=...) → (저장 제목, 본문 HTML, meta)
"""
import datetime
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(BASE, ".."))
import design_kit as dk  # noqa: E402
import story_render as SR  # noqa: E402
sys.path.insert(0, os.path.join(BASE, "..", "daily-report"))
import cards as C  # noqa: E402 — 세로 막대 그래프(col_chart · chart_card)

WD = "월화수목금토일"

WEEKLY_KINDS = ("week-review", "week-preview")
PREVIEW_LEAD = "미리 보는 한 주"   # 미리 보기 편 `한눈에 보기` 카드 이름(12-20)
EDITION = {"week-review": "주간 시황", "week-preview": "주간 미리 보기"}   # 12-09 사용자 결정: 편 이름(제목 줄)
LABELS = {"am": ["증시 시황", "주간 시황", "미국 증시"], "pm": ["증시 시황", "주간 시황", "한국 증시"]}   # `증시 시황` = 평일과 같이 모아 봄(이미 나갔나 확인도 이 라벨) · `주간 시황` = 주간 두 편만
WEEKLY_LABEL_URL = "https://www.newfact.app/search/label/%EC%A3%BC%EA%B0%84%20%EC%8B%9C%ED%99%A9"   # 돌아보기 끝 안내 줄 — 다음 날 아침 미리 보기가 맨 위에 옴
VERDICTS = ("맞음", "빗나감", "지켜볼 일")


def week_brief(b):
    """주간 묶음 → story_render.render 가 읽는 묶음 꼴(지수 = 주간 등락 · 업종 = 주간 등락 · 종목 없음)."""
    w = b["week"]
    return {"date": b.get("date"), "slot": b.get("slot"), "trade_date": w["to"],
            "close": {"indices": [{"name": i["name"], "close": i["close"], "chg_pct": i["chg_pct"]} for i in w["indices"]],
                      "sectors": [] if b.get("kind") == "week-preview" else w.get("sectors") or [], "movers": []}}


def caption(text):
    """그래프 아래 작은 회색 줄 — 무엇과 견준 숫자인지(헌법 제1조)."""
    return f'<p style="margin:0 0 6px;padding:0 0 0 {dk.ALIGN_PX}px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:#6B7280;">{text}</p>'


def md(iso):
    m, d = SR.md(iso)
    return f"{m}.{d:02d}"


GRAY_ICON = "#6B7280"   # 회색 톤 구획(지수 변화 분석 · 주간 업종 흐름 · 금요일 밤 미국장 …): 제목 검정 · 강조형 아이콘 회색
TITLE_TOP = SR.BIG_TOP + 15   # 주간 편 구획 제목 위 여백 = 평일보다 15 넓게
EMPH_INK = "#111;font-weight:700"   # 색 글씨 강조(==말==) = 검정 굵게 — 테마 색을 쓰지 않는다


def section(title, inner, icon, color):
    return SR.tinted(SR.iconed(dk.section(title, inner, line=False), dk.solid_icon(icon, color)), color).replace(
        f"margin:{SR.H2_TOP}px 0 11px;", f"margin:{TITLE_TOP}px 0 11px;", 1)


def gsection(title, inner, icon):
    return section(title, inner, icon, "#111").replace(dk.solid_icon(icon, "#111"), dk.solid_icon(icon, GRAY_ICON), 1)


def rich(text, color=None):
    return SR.who(SR.emph(SR.directional(dk.tint(dk.esc(text))), True, EMPH_INK))


VERDICT = {"맞음": ("#047857", "#ECFDF5"), "빗나감": ("#4B5563", "#F3F4F6"), "지켜볼 일": ("#B45309", "#FFFBEB")}


def chip(text, ink="#4B5563", bg="#F3F4F6", bold=False):
    return (f'<span style="display:inline-block;padding:2px 9px;border-radius:6px;background:{bg};color:{ink};font-size:{dk.TINY};line-height:{dk.LH_TINY};'
            f'font-weight:{700 if bold else 400};white-space:nowrap;">{dk.esc(text)}</span>')


def thoughts_card(items, color=None):
    """전문가 의견, 맞았을까 — 접힌 꼴 = `전문가 의견` · 오른쪽 날짜(`11.23 월`) · 공식 접기 버튼 + 의견 글.
    누르면 아래에 판정 이름표(맞음 · 빗나감 · 지켜볼 일) → 한 줄 결론 → 풀이."""
    out = []
    tag = f"font-size:{dk.TINY};line-height:{dk.LH_TINY};"
    txt = f"display:block;margin-top:4px;font-size:17px;line-height:28px;color:#333;{SR.BODY_WRAP}"
    for x in items:
        ink, bg = VERDICT.get(x["verdict"], VERDICT["지켜볼 일"])
        out.append('<div data-cards="1" style="margin:0 0 8px;"><details data-acc="1" style="display:block;background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:18px 16px;">'
                   '<summary style="display:block;list-style:none;cursor:pointer;-webkit-tap-highlight-color:transparent;">'
                   f'<span style="display:flex;align-items:center;gap:8px;{tag}"><b style="flex:1 1 auto;color:#111;">전문가 의견</b><span style="color:#6B7280;">{dk.esc(x["when"])}</span>{dk.fold_btn()}</span>'
                   f'<span style="{txt}">{rich(x["said"])}</span></summary>'
                   f'<span style="display:block;margin-top:14px;padding-top:14px;border-top:1px solid #E2E8F0;">{chip(x["verdict"], ink, bg, True)}'
                   f'<span style="display:block;margin-top:8px;font-size:17px;line-height:26px;font-weight:700;color:#111;{SR.BODY_WRAP}">{dk.esc(x["line"])}</span>'
                   f'<span style="{txt}margin-top:6px;">{rich(x["result"])}</span></span></details></div>')
    if len(out) <= 2:
        return "".join(out)
    return "".join(out[:2]) + dk.fold(f"전문가 의견 {len(out) - 2}개 더 보기", "".join(out[2:]))   # 2장 먼저, 나머지는 카드 아래 더 보기


EN = {"코스피": "KOSPI", "코스닥": "KOSDAQ", "S&P 500": "S&P 500", "나스닥": "NASDAQ"}   # 지수 차트 머리 · 버튼 글자
INDEX_PAIR = {"kr": ("코스피", "코스닥"), "us": ("S&P 500", "나스닥")}


def index_charts(to, prev_to, names, data):
    """머리글 아래 지수 봉차트 한 칸 = 관심 종목 `두 칸씩` 크기(종목 페이지 봉차트 candle_chart.js 그림만, 1년 일봉).
    머리 = 이름 · 한 주 등락 · 종가 | `코스닥 보기`(누르면 코스닥 차트로, 글자는 `코스피 보기`) · 전체 화면.
    data = {이름: [[날짜, 시, 고, 저, 종, 거래량], …]}. 두 지수 가운데 하나라도 없으면 빈 글(구획 없이 낸다)."""
    if not data or any(len([b for b in data.get(nm) or [] if b[0] <= to]) < 20 for nm in names):
        return ""
    css = re.search(r'WATCH_CSS = """(.*?)"""', open(os.path.join(BASE, "..", "stock-lists", "publish_stock_lists_page.py"), encoding="utf-8").read(), re.S).group(1)
    js = open(os.path.join(BASE, "..", "candle_chart.js"), encoding="utf-8").read()
    heads, roots = {}, []
    for i, nm in enumerate(names):
        bars = [b for b in data[nm] if b[0] <= to]
        cl = bars[-1][4]
        prev = next((b[4] for b in reversed(bars) if b[0] <= prev_to), None)
        cp = (cl / prev - 1) * 100 if prev else 0.0
        ink = dk.UP if cp > 0 else dk.DOWN if cp < 0 else "#9CA3AF"
        tri = "▲" if cp > 0 else "▼" if cp < 0 else ""
        heads[nm] = (f'<span style="color:{ink};font-weight:700;white-space:nowrap;"><span style="font-size:12px;vertical-align:1px;margin-right:2px;">{tri}</span>{abs(cp):.2f}%</span>', f"{cl:,.2f}")
        roots.append(f'<div data-wg-c="{nm}" data-candle=\'{json.dumps({"name": EN[nm], "dec": 2, "bars": bars}, ensure_ascii=False, separators=(",", ":"))}\''
                     f' style="min-height:300px;{"" if i == 0 else "display:none;"}"></div>')
    FSI = ('<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#111" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
           '<path d="M10 2h4v4M14 2l-4 4M6 2H2v4M2 2l4 4M10 14h4v-4M14 14l-4-4M6 14H2v-4M2 14l4-4"/></svg>')
    a, b = names
    sw = ('<button type="button" data-wk-sw="1" style="flex:none;height:30px;padding:0 10px;box-sizing:border-box;border:1px solid #CAD1DC;border-radius:6px;background:#fff;'
          f'font:inherit;font-size:13px;line-height:19px;color:#111;cursor:pointer;-webkit-tap-highlight-color:transparent;">{EN[b]} 보기</button>')
    cell = ('<div class="wg-grid" data-wk-idx="1" style="grid-template-columns:1fr;margin:0 0 8px;"><div class="wg-cell wg-big">'
            f'<span class="wg-ch"><span class="wg-nm"><span class="wg-l1"><b data-wk-n>{EN[a]}</b><span class="wg-pc" data-wk-p>{heads[a][0]}</span><span class="wg-x1" data-wk-x>{heads[a][1]}</span></span></span>'
            f'{sw}<button type="button" class="wg-fs" data-wk-fs="1" aria-label="전체 화면">{FSI}</button></span>' + "".join(roots) + "</div></div>")
    sw_js = ("<script>(function(){var H=" + json.dumps(heads, ensure_ascii=False) + ",N=" + json.dumps(list(names), ensure_ascii=False) + ",E=" + json.dumps(EN, ensure_ascii=False) + ",cur=0;"
             "var box=document.querySelector('[data-wk-idx]');if(!box)return;if(window.__asCandleInit)window.__asCandleInit();"
             "function root(i){return box.querySelector('[data-wg-c=\"'+N[i]+'\"]');}"
             "box.querySelector('[data-wk-sw]').onclick=function(){root(cur).style.display='none';cur=1-cur;var r=root(cur);r.style.display='';"
             "box.querySelector('[data-wk-n]').textContent=E[N[cur]];box.querySelector('[data-wk-p]').innerHTML=H[N[cur]][0];box.querySelector('[data-wk-x]').textContent=H[N[cur]][1];"
             "this.textContent=E[N[1-cur]]+' 보기';if(r.__c)requestAnimationFrame(function(){r.__c.draw();});};"
             "box.querySelector('[data-wk-fs]').onclick=function(){var r=root(cur);if(r.__c)r.__c.toggleFull();};})();</script>")
    return css + cell + "<script>" + js + "</script>" + sw_js


def trend_row(name, was, now, text, first, href=None):
    arrow = '<span style="color:#9CA3AF;font-size:14px;">→</span>'
    nm = (f'<a href="{dk.esc(href)}" style="color:#111;text-decoration:none;">{dk.esc(name)}</a>' if href else dk.esc(name))
    return (f'<span style="display:block;padding:16px 14px;{"" if first else "border-top:1px solid #E2E8F0;"}">'
            f'<span style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px 10px;">'   # 이름 + 이름표가 한 줄에 안 들어가면 이름표가 이름 아래 줄로
            f'<b style="flex:0 1 auto;font-size:17px;line-height:24px;color:#111;word-break:keep-all;">{nm}</b>'
            f'<span style="flex:none;margin-left:auto;display:flex;align-items:center;gap:5px;">{(chip(was) + arrow) if was else ""}{chip(now, "#111", "#F3F4F6", True)}</span></span>'
            f'<span style="display:block;margin-top:8px;font-size:16px;line-height:26px;color:#333;{SR.BODY_WRAP}">{SR.directional(dk.tint(dk.esc(text)))}</span></span>')


def records_card(rows, show=2):
    """Newfact 기록 — 줄 = (이름, 지난 상태 | None, 지금 상태, 풀이, 주소). 앞 두 줄 + 나머지는 카드 아래 더 보기."""
    shown = "".join(trend_row(*x[:4], i == 0, x[4] if len(x) > 4 else None) for i, x in enumerate(rows[:show]))
    more = "".join(trend_row(*x[:4], i == 0, x[4] if len(x) > 4 else None) for i, x in enumerate(rows[show:]))
    out = dk.fold_card(shown, more, f"{len(rows) - show}개 더 보기") if more else SR.white_card(shown)
    return out.replace('data-grid="2"', 'data-grid="2" data-pc-col="1"')   # PC(901 이상) = 1열(12-23 결정) — 폰 · 태블릿은 그대로


def cum(xs):
    out, p = [0.0], 1.0
    for x in xs:
        p *= 1 + x / 100
        out.append(round((p - 1) * 100, 2))
    return out


def cum_chart(series, labels=None):
    """한 주 누적 등락 선 그래프 — 지난주 금요일 = 0, 주인공 둘 + 비교 대상 지수(회색 점선)."""
    cols = [dk.CHART_MAIN, "#14B8A6"]
    ss = [(nm, cum(xs), cols[i] if i < 2 else dk.CHART_CMP, "solid" if i < 2 else "dash") for i, (nm, xs) in enumerate(series)]
    labels = labels or ["전주", "월", "화", "수", "목", "금"]
    return dk.trend_card("한 주 누적 등락 (전주 금요일 종가 = 0)", labels, ss, lambda v: f"{v:+.1f}%".replace("-", "−"), ends_only=True)


def foreign_chart(rows, pending=None):
    """외국인 코스피 순매수 세로 막대 — 조원. 아직 안 나온 날(묶음 week.foreign_pending, 금요일은 늘)은 요일만 알린다."""
    g = [(wd, [round(v / 10000, 2)]) for wd, v in rows]
    note = "위 = 산 날 · 아래 = 판 날"
    if pending:
        note += f" · {'·'.join(pending)}요일 값은 다음 거래일에 나옵니다"
    return (C.chart_card("외국인 코스피 순매수 (조원)", g, [C.sign_bg], [C.sign_fg], [], fmt=lambda v: f"{v:+.2f}".replace("-", "−"))
            + caption(note))


def idx_day_chart(d):
    """두 지수 하루 등락 세로 막대 나란히 — 미국 돌아보기(첫 지수 = 주인공 색 · 둘째 = 청록). 휴장일은 칸 없음."""
    a, b = d["names"]
    cols = [dk.CHART_MAIN, "#14B8A6"]
    return (C.chart_card(f"{a} · {b} 하루 등락 (%)", d["rows"], [lambda v: cols[0], lambda v: cols[1]], [C.sign_fg, C.sign_fg],
                         [(a, cols[0]), (b, cols[1])], fmt=lambda v: f"{v:+.2f}".replace("-", "−")))


def sector_bars(secs, base_name, base_chg):
    """주간 업종 등락 세로 막대 — 낮은 것 → 높은 것(가장 높은 업종이 오른쪽, 넘치면 넘겨 보기), 비교 대상(대표 지수) = 회색 막대."""
    rows = sorted([(x["name"], x["chg_pct"]) for x in secs] + [(base_name, base_chg + 1e-7)], key=lambda r: r[1])   # 1e-7 = 비교 대상 막대를 색 함수에서 가려내는 표시
    is_base = lambda v: abs(v - (base_chg + 1e-7)) < 1e-9   # noqa: E731
    return C.chart_card("", [(n, [v]) for n, v in rows], [lambda v: C.GRAY_BAR if is_base(v) else C.sign_bg(v)], [lambda v: C.NOTE if is_base(v) else C.sign_fg(v)],
                        [(base_name, C.GRAY_BAR)], fmt=lambda v: f"{v:+.2f}".replace("-", "−"))


def sector_section(takeaway, b):
    w = b["week"]
    secs = [x for x in w.get("sectors") or [] if x.get("chg_pct") is not None]
    if not secs:
        return ""
    tb, ti = dk.CARD_DIR["neutral"][0], "#111"
    base = w["indices"][0]
    take = (f'<div style="background:{tb};border-radius:10px;padding:{18 - dk.VP}px 14px {18 - dk.VP}px 22px;margin:0 0 8px;">'
            f'<p style="margin:0;{SR.BODY_WRAP}font-size:{SR.FLOW_FS};line-height:{SR.FLOW_LH};font-weight:700;color:{ti};">{SR.directional(dk.tint(dk.esc(takeaway)))}</p></div>') if str(takeaway or "").strip() else ""
    return gsection("주간 업종 흐름", take + sector_bars(secs, base["name"], base["chg_pct"]), "bars")


def days_chart(b, notes):
    """지수 변화 분석 — 대표 지수 하루 등락 세로 막대(장이 열린 날). 고른 요일 막대 바로 위에 작은 말풍선이 떠서 그날의 까닭.
    막대나 아래 날짜를 누르면 그 요일로 옮겨 간다. 말풍선 바탕 = 그날 방향의 테마 바탕 톤, 테두리 = 바탕보다 10% 진하게. 처음 = 첫 장 날."""
    first = b["week"]["indices"][0]["name"]
    days = [x for x in b["week"]["days"] if any(i["name"] == first and i.get("chg_pct") is not None for i in x["indices"])]
    vals = [next(i["chg_pct"] for i in x["indices"] if i["name"] == first) for x in days]
    n = len(days)
    names = [f'{x["weekday"]} {md(x["date"])}' for x in days]
    frame = dk.col_frame

    def hit(bars_html, *a, **k):   # 막대 칸마다 누르는 자리(칸 전체 높이)
        hits = "".join(f'<span data-wk="{i}" style="position:absolute;left:{i * 100 / n:.3f}%;width:{100 / n:.3f}%;top:0;bottom:0;cursor:pointer;"></span>' for i in range(n))
        return frame(bars_html + hits, *a, **k)
    dk.col_frame = hit
    try:
        chart = C.chart_card("", [(nm, [v]) for nm, v in zip(names, vals)], [C.sign_bg], [C.sign_fg], [])
    finally:
        dk.col_frame = frame
    k = [0]

    def mark(m):   # 막대 · 숫자 짝 — 막대에 요일 번호 · 테두리 색 · 말풍선 색, 숫자에 요일 번호
        i, bar = k[0] // 2, k[0] % 2 == 0
        k[0] += 1
        if not bar:
            return f'<span data-wk-lab="{i}" style="position:absolute;left:calc('
        tone = SR.MOOD_THEME["up" if vals[i] >= 0 else "down"]["card"]
        return (f'<span data-wk-bar="{i}" data-wk-ink="{dk.UP if vals[i] >= 0 else dk.DOWN}" data-wk-bg="{tone}" data-wk-bd="{dk.darken(tone, 0.1)}" '
                'style="position:absolute;left:calc(')
    chart = re.sub(r'<span style="position:absolute;left:calc\(', mark, chart, count=2 * n)
    for i, nm in enumerate(names):   # 가로축 날짜 = 눌러서 고르기
        chart = chart.replace(f">{nm}<", f' data-wk-ax="{i}">{nm}<', 1)
    notes_html = "".join(f'<span data-wk-note="{i}" style="display:none;font-size:14px;">{SR.emph(SR.directional(dk.tint(dk.esc(notes.get(x["date"], "")))), False)}</span>' for i, x in enumerate(days))   # 증감 = 증감 색 · 삼각형(fix_colons) — 말풍선은 innerHTML 로 옮김(12-23)
    bubble = ('<div data-wk-bubble="1" style="position:absolute;z-index:3;left:0;top:0;max-width:290px;box-sizing:border-box;padding:7px 10px;border-radius:8px;border:1px solid #E2E8F0;background:#fff;box-shadow:0 2px 6px rgba(15,23,42,.06);'
              f'font-size:14px;line-height:21px;color:#111;pointer-events:none;{SR.BODY_WRAP}"><span data-wk-text="1"></span>'
              '<span data-wk-tail="1" style="position:absolute;bottom:-6px;left:20px;width:10px;height:10px;box-sizing:border-box;border-right:1px solid #E2E8F0;border-bottom:1px solid #E2E8F0;background:#fff;transform:rotate(45deg);"></span></div>')
    js = ('<script>(function(){var r=document.getElementById("wk-days");if(!r)return;var cur="0";function sel(i){cur=i;'
          'var bb=r.querySelector("[data-wk-bubble]"),tail=r.querySelector("[data-wk-tail]"),bar=r.querySelector("[data-wk-bar=\\""+i+"\\"]"),lab=r.querySelector("[data-wk-lab=\\""+i+"\\"]");'
          'r.querySelector("[data-wk-text]").innerHTML=r.querySelector("[data-wk-note=\\""+i+"\\"]").innerHTML;'
          'var bg=bar.getAttribute("data-wk-bg"),bd=bar.getAttribute("data-wk-bd");bb.style.background=bg;bb.style.borderColor=bd;tail.style.background=bg;tail.style.borderColor=bd;'
          'r.querySelectorAll("[data-wk-bar]").forEach(function(e){e.style.boxShadow=e===bar?"inset 0 0 0 2px "+e.getAttribute("data-wk-ink"):"";});'
          'r.querySelectorAll("[data-wk-ax]").forEach(function(e){var on=e.getAttribute("data-wk-ax")==i;e.style.fontWeight=on?"700":"";e.style.color=on?"#111":"";});'
          'var R=r.getBoundingClientRect(),a=bar.getBoundingClientRect(),top=Infinity;r.querySelectorAll("[data-wk-bar],[data-wk-lab]").forEach(function(e){var t=e.getBoundingClientRect().top;if(t<top)top=t;});'
          'bb.style.left="0px";var P=r.parentElement.getBoundingClientRect(),h=r;while(h&&h.tagName!=="H2")h=h.previousElementSibling;var ic=h&&h.querySelector("span"),L0=(ic?ic.getBoundingClientRect().left:P.left+6)-R.left,R0=P.right-R.left;'
          'var cx=a.left+a.width/2-R.left,w=bb.offsetWidth,x=Math.round(Math.max(L0,Math.min(R0-w,cx-w/2)));'
          'bb.style.left=x+"px";bb.style.top=Math.round(top-R.top-bb.offsetHeight-9)+"px";tail.style.left=Math.round(Math.max(8,Math.min(w-18,cx-x-5)))+"px";}'
          'r.addEventListener("click",function(ev){var t=ev.target.closest("[data-wk],[data-wk-ax]");if(t)sel(t.getAttribute("data-wk")||t.getAttribute("data-wk-ax"));});'
          'window.addEventListener("resize",function(){sel(cur);});sel("0");setTimeout(function(){sel(cur);},300);window.addEventListener("load",function(){sel(cur);});})();</script>')
    return (f'<style>#wk-days [data-wk-ax]{{cursor:pointer;}}</style><div id="wk-days" style="position:relative;padding-top:39px;margin:0 -8px;">' + chart + bubble + notes_html + '</div>'), js   # 카드 폭 = 본문보다 넓게(390 폭에서 화면 끝 1px 안쪽)


def index_tag(name):
    """지수 변화 분석 제목 줄 오른쪽 — `코스피 하루 등락률` (안내 14 · 회색)."""
    return (f'<span style="margin-left:auto;font-size:14px;line-height:20px;font-weight:400;color:{dk.NOTE};white-space:nowrap;">'
            f'{dk.esc(name.replace(" 종합", ""))} 하루 등락률</span>')


def next_link(href=None):
    """돌아보기 끝 한 줄 — 다음 주 볼 것은 다음 날 아침 `주간 미리 보기`(한국 = 토 → 일, 미국 = 일 → 월). 목록을 싣지 않아 두 편이 겹치지 않는다."""
    nb, nd = dk.CARD_DIR["neutral"]
    return (f'<a href="{dk.esc(href or "#")}" style="display:flex;align-items:center;gap:8px;text-decoration:none;background:{nb};border:1px solid {nd};border-radius:10px;padding:14px 16px;margin:{TITLE_TOP // 2}px 0 0;">'
            f'<span style="flex:none;display:flex;">{dk.soft_icon("target")}</span>'
            f'<span style="flex:1 1 auto;min-width:0;font-size:16px;line-height:24px;color:#333;{SR.BODY_WRAP}">다음 주에 볼 것은 내일 아침 <b style="color:#111;">주간 미리 보기</b>에서 이어집니다.</span>'
            '<span style="flex:none;font-size:20px;line-height:24px;color:#9CA3AF;">›</span></a>')


def carry_card(thoughts, checks, color=None):
    """지난주에서 넘어온 질문 — 돌아보기에서 `지켜볼 일`로 판정된 전문가 의견을 이어받는다(when 으로 짝).
    줄 = `지난주 전문가 의견` · 오른쪽 날짜 → 의견 → 이름표 `지켜볼 일` + 지난주 한 줄 결론 → `이번 주 확인할 것`."""
    ink, bg = VERDICT["지켜볼 일"]
    tag = f"font-size:{dk.TINY};line-height:{dk.LH_TINY};"
    txt = f"display:block;margin-top:4px;font-size:17px;line-height:28px;color:#333;{SR.BODY_WRAP}"
    out = []
    for x in thoughts or []:
        if x.get("verdict") != "지켜볼 일" or x.get("when") not in checks:
            continue
        out.append(f'<div style="background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:18px 16px;margin:0 0 8px;">'
                   f'<span style="display:flex;align-items:center;gap:8px;{tag}"><b style="flex:1 1 auto;color:#111;">지난주 전문가 의견</b><span style="color:#6B7280;">{dk.esc(x["when"])}</span></span>'
                   f'<span style="{txt}">{rich(x["said"])}</span>'
                   f'<span style="display:block;margin-top:14px;padding-top:14px;border-top:1px solid #E2E8F0;">{chip("지켜볼 일", ink, bg, True)}'
                   f'<span style="display:block;margin-top:8px;font-size:17px;line-height:26px;font-weight:700;color:#111;{SR.BODY_WRAP}">{dk.esc(x["line"])}</span>'
                   f'<span style="display:block;margin-top:12px;{tag}font-weight:700;color:#111;">이번 주 확인할 것</span>'
                   f'<span style="{txt}">{rich(checks[x["when"]])}</span></span></div>')
    return "".join(out)


def watch_row(name, right, text, first):
    return (f'<span style="display:block;padding:14px 14px;{"" if first else "border-top:1px solid #E2E8F0;"}">'
            f'<span style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px 10px;">'
            f'<b style="flex:0 1 auto;font-size:17px;line-height:24px;color:#111;">{dk.esc(name)}</b>'
            f'<span style="flex:none;margin-left:auto;font-size:16px;line-height:24px;">{right}</span></span>'
            f'<span style="display:block;margin-top:4px;font-size:15px;line-height:24px;color:#4B5563;{SR.BODY_WRAP}">{dk.esc(text)}</span></span>')


def plain_chg(v):
    """문장 속 업종 등락 — `5.56% 상승했습니다.` (값이 없으면 빈 말)."""
    return "" if v is None else f'{abs(v):.2f}% {"상승" if v >= 0 else "하락"}했습니다.'


def watch_section(events, sectors):
    """이번 주 일정과 닿는 업종 — events = [(업종 이름, 일정 이름표, 까닭 한 문장)] + 지난주 등락(블로그가 붙임).
    지난주 크게 움직인 업종 · 종목 줄은 싣지 않는다(사용자 12-09: 이번 주에 대한 뜻이 없고 전날 돌아보기와 겹친다)."""
    sec = {x["name"]: x.get("chg_pct") for x in sectors or []}
    ev = "".join(watch_row(n, chip(when, "#111", "#F3F4F6", True), (f'{why} 지난주 {plain_chg(sec.get(n))}' if sec.get(n) is not None else why), i == 0)
                 for i, (n, when, why) in enumerate(events))
    return SR.white_card(ev) if ev else ""


def views_card(items, color=None):
    """전문가들이 본 이번 주 — 줄 = `전문가 의견` · 오른쪽 날짜 → 의견 → `이번 주 확인할 것`. 넘어온 질문 카드와 같은 꼴(판정 이름표만 없음)."""
    tag = f"font-size:{dk.TINY};line-height:{dk.LH_TINY};"
    txt = f"display:block;margin-top:4px;font-size:17px;line-height:28px;color:#333;{SR.BODY_WRAP}"
    return "".join(
        f'<div style="background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:18px 16px;margin:0 0 8px;">'
        f'<span style="display:flex;align-items:center;gap:8px;{tag}"><b style="flex:1 1 auto;color:#111;">전문가 의견</b><span style="color:#6B7280;">{dk.esc(x["when"])}</span></span>'
        f'<span style="{txt}">{rich(x["said"])}</span>'
        f'<span style="display:block;margin-top:14px;padding-top:14px;border-top:1px solid #E2E8F0;{tag}font-weight:700;color:#111;">이번 주 확인할 것</span>'
        f'<span style="{txt}">{rich(x["check"])}</span></div>' for x in items)


def earnings_card(lines):
    """실적 발표 예정 — 줄마다 문장(이번 주 대형주 실적, 없는 주는 다음 첫 순서 한 줄)."""
    body = "".join(f'<p style="margin:0;{SR.BODY_WRAP}font-size:17px;line-height:28px;color:#333;">{rich(t)}</p>' for t in lines)
    return SR.white_card(f'<span style="display:block;padding:16px 14px;">{body}</span>')


def tail_section(t, us_last):
    idx = SR.index_row(us_last["indices"])
    body = SR.para(SR.who(SR.emph(SR.directional(dk.tint(dk.esc(t["body"]))), True, EMPH_INK)))
    sec = gsection(t.get("heading") or "금요일 밤 미국장", idx + body, "clock")
    k = sec.find("</h2>")   # 제목 줄 오른쪽 = `11.27 미국 종가`
    return sec[:k] + (f'<span style="margin-left:auto;font-size:{dk.TINY};line-height:{dk.LH_TINY};font-weight:400;color:#6B7280;white-space:nowrap;">'
                      f'{md(us_last["trade_date"])} 미국 종가</span>') + sec[k:]


def week_label(monday):
    """`11월 넷째 주` — 그 주 목요일이 든 달 · 그 달의 몇째 목요일인가(달을 걸친 주는 날이 더 많은 달로)."""
    th = datetime.date.fromisoformat(monday) + datetime.timedelta(days=3)
    return f'{th.month}월 {["첫째", "둘째", "셋째", "넷째", "다섯째"][(th.day - 1) // 7]} 주'


def icon_heads(html, col, first_gap=False):
    """소제목 = 칼럼 소제목 아이콘 꼴(기본형 원 30, 둘째 줄은 아래로 흐르고 아이콘은 첫 줄 가운데). 돌아보기 `한 주 분석` · 미리 보기 `이번 주 볼 것` 같이.
    first_gap = 소제목 위 여백 = TITLE_TOP (구획 제목을 뺀 돌아보기)."""
    KEEP = "word-break:keep-all !important;"   # 테마의 글자 단위 줄바꿈을 덮음 = 띄어쓰기에서 줄바꿈
    for x in col.get("drivers") or []:
        if not x.get("icon"):
            continue
        for i in range(1, 6):
            # 소제목 안 숫자에 방향 색(▲17%)이 입혀져도 찾도록 — 글자만 비교하고, 바꿀 때는 색 없는 소제목으로
            pat = re.compile(r'<span style="display:flex;align-items:center;gap:7px;"><span>' + f"{i}. " + r'((?:(?!</?span[ >]).|<span[^>]*>(?:[^<]|<span[^>]*>[^<]*</span>)*</span>)*?)</span>')
            hits = [m.group(0) for m in pat.finditer(html) if re.sub(r"<[^>]+>|[▲▼]", "", m.group(1)) == re.sub(r"[▲▼]", "", dk.esc(x["heading"]))]
            if not hits:
                continue
            old = hits[0]
            while old in html:   # 같은 글이 화면에 두 번 그려지는 자리까지 모두
                k = html.find(old)
                if first_gap:   # 한 주 분석 소제목 위 여백 = 구획 제목과 같은 TITLE_TOP — 그 소제목 칸(data-sub)의 여백만 바꿈
                    d = html.rfind("<div data-sub", 0, k)
                    tag = re.sub(r"margin:\d+px 0 10px;", f"margin:{TITLE_TOP}px 0 10px;", html[d:k], count=1)
                    html = html[:d] + tag + html[k:]
                    k = html.find(old)
                html = (html[:k] + '<span style="display:flex;align-items:flex-start;gap:7px;">'
                        f'<span style="flex:none;display:flex;align-items:center;height:29px;height:1lh;">{dk.soft_icon(x["icon"], 30)}</span>'
                        f'<span style="{KEEP}">{dk.esc(x["heading"])}</span>' + html[k + len(old):])
            break
    return html


def put_chart(html, token, chart):
    """본문에 넣어 둔 표시(@@CHARTn@@) 자리에서 문단을 끊고 그래프를 끼운 뒤 같은 모양의 문단으로 잇는다. 표시가 문단 맨 끝이면 빈 문단을 남기지 않는다."""
    k = html.find(token)
    if k < 0:
        return html
    if not chart:
        return html.replace(token, "", 1)
    p0 = html.rfind("<p ", 0, k)
    p_open = html[p0:html.find(">", p0) + 1]
    rest = html[k + len(token):]
    head = html[:k].rstrip()
    if head.endswith(p_open):   # 문단 맨 앞(after = 0) — 빈 문단을 만들지 않고 그래프를 문단 앞에
        return head[:-len(p_open)] + chart + '<div style="height:12px;"></div>' + p_open + rest.lstrip()
    if rest.lstrip().startswith("</p>"):   # 문단 맨 끝
        return head + "</p>" + chart + rest.lstrip()[len("</p>"):]
    return head + "</p>" + chart + '<div style="height:12px;"></div>' + p_open + rest.lstrip()   # 그래프 ~ 이어지는 문단 12


# ── 수집기 칸(69절) → 화면 재료 ────────────────────────────────────────

ICON_WORDS = [   # 소제목 아이콘 — 수집기 글에는 아이콘 칸이 없어 소제목 낱말로 고른다(없으면 구획 기본)
    ("t_chip", r"반도체|칩|엔비디아|하이닉스|삼성전자|브로드컴|AI"),
    ("t_ship", r"수출|수입|무역|관세"),
    ("person", r"외국인|기관|개인|고용|일자리|실업"),
    ("scale", r"금리|FOMC|연준|금통위|한국은행|물가|CPI|PCE"),
    ("t_car", r"자동차|현대차|기아|테슬라"),
    ("s_health", r"바이오|헬스케어|제약"),
    ("t_oil", r"유가|원유|에너지"),
    ("calendar", r"만기|일정|실적"),
]


def pick_icon(heading, default):
    for icon, pat in ICON_WORDS:
        if re.search(pat, heading or ""):
            return icon
    return default


SENT_END = re.compile(r"다(?:\*\*|==)?\.(?=\s|$)")   # `올랐습니다**.` 처럼 강조 표시가 마침표 앞에서 닫혀도 문장 끝


def insert_at(body, after, token):
    """`after` = 몇째 문장 뒤(0 = 본문 앞, 넘치면 마지막 뒤). 문장은 `다.` 뒤가 공백이거나 글 끝인 곳에서 나눈다(수집기 70절 Q68 과 같은 법)."""
    try:
        n = int(after)
    except (TypeError, ValueError):
        n = 10 ** 6
    if n <= 0:
        return token + body
    ends = [m.end() for m in SENT_END.finditer(body)]
    if not ends or n > len(ends):
        return body.rstrip() + token
    k = ends[n - 1]
    return body[:k] + token + body[k:].lstrip()


def _find_index(names, want):
    """묶음 지수 이름 찾기 — 그대로 · 앞이 같은 이름(`나스닥` ↔ `나스닥 종합`)."""
    if want in names:
        return want
    return next((n for n in names if n.startswith(want) or want.startswith(n)), None)


def chart_html(spec, b):
    """drivers[].chart → 그래프 HTML(재료가 모자라면 빈 글 — 그래프 없이 글만)."""
    if not isinstance(spec, dict):
        return ""
    w = b["week"]
    days = w.get("days") or []
    kind = spec.get("kind")
    if kind == "cum":
        movers = {str(x.get("ticker")): x for x in w.get("movers") or []}
        series = []
        for t in (spec.get("tickers") or [])[:2]:
            m = movers.get(str(t))
            if not m:
                continue
            daily = {x["date"]: x.get("chg_pct") or 0.0 for x in m.get("daily") or []}
            series.append((m["name"], [daily.get(d["date"], 0.0) for d in days]))
        if not series:
            return ""
        base = w["indices"][0]["name"]
        series.append((base, [next((i.get("chg_pct") or 0.0 for i in d["indices"] if i["name"] == base), 0.0) for d in days]))
        return cum_chart(series, ["전주"] + [d["weekday"] for d in days])
    if kind == "foreign":
        rows = [(x["weekday"], x["kospi"]) for x in w.get("foreign_days") or [] if x.get("kospi") is not None]
        pend = [WD[datetime.date.fromisoformat(d).weekday()] for d in w.get("foreign_pending") or []]
        return foreign_chart(rows, pend) if rows else ""
    if kind == "idx":
        if not days:
            return ""
        have = [i["name"] for i in days[0]["indices"]]
        names = [_find_index(have, n) for n in (spec.get("names") or [])[:2]]
        if len(names) < 2 or None in names:
            return ""
        rows = [(d["weekday"], [next(i["chg_pct"] for i in d["indices"] if i["name"] == n) for n in names]) for d in days
                if all(any(i["name"] == n and i.get("chg_pct") is not None for i in d["indices"]) for n in names)]
        short = [n.replace(" 종합", "") for n in names]
        return idx_day_chart({"names": tuple(short), "rows": rows}) if rows else ""
    return ""


def record_rows(b, notes, preview):
    """Newfact 기록 줄 — 묶음 records.forecasts + 수집기 records_notes{url: 풀이}. 풀이가 없는 줄은 싣지 않는다(국면 값이 빈 줄).
    돌아보기 = 지난주 국면 → 주말 국면(주 안에 판정 났으면 판정), 미리 보기 = 다음 주로 넘어가는 줄의 지금 국면만."""
    rows = []
    for f in (b.get("records") or {}).get("forecasts") or []:
        text = (notes or {}).get(f.get("url") or "")
        if not str(text or "").strip():
            continue
        end = f.get("end") or {}
        closed = f.get("closed") or None
        if preview:
            if not f.get("open") or not end.get("state"):
                continue
            rows.append((f["label"], None, end["state"], text, f.get("url")))
            continue
        now = (closed or {}).get("result") or end.get("state")
        if not now:
            continue
        was = ((f.get("start") or {}).get("state")) or ("개시" if f.get("opened") else None)   # 그 주에 새로 연 전망 = `개시`(확정 목업 말)
        rows.append((f["label"], was, now, text, f.get("url")))
    return rows


def earnings_lines(b, note):
    """실적 발표 예정 — 묶음 earnings.items 를 줄로(요일 날짜 시각 · 이름), 없는 주는 수집기 earnings_note 한 문장."""
    items = (b.get("earnings") or {}).get("items") or []
    if not items:
        return [note] if str(note or "").strip() else []
    return [f'{x.get("weekday", "")} {md(x["day"])} {x.get("time") or ""} · **{x.get("name") or x.get("symbol")}**'.replace("  ", " ") for x in items]


# ── 한 편 그리기 ────────────────────────────────────────────────────

def stored_title(col, monday=None):
    """돌아보기 = `12.19 주간 시황 : 제목` · 미리 보기 = `12월 넷째 주 주간 미리 보기 : 제목`(12-20 사용자: 제목 줄 = 몇째 주 + 편 이름, 오른쪽 작은 글씨 없음)."""
    if col["kind"] == "week-preview" and monday:
        return f"{week_label(monday)} {EDITION[col['kind']]} : {str(col['title']).strip()}"
    m, d = SR.md(col["date"])
    return f"{m}.{d:02d} {EDITION[col['kind']]} : {str(col['title']).strip()}"


def render(col, b, review_col=None, bars=None, banner_url=None, banner_alt="", mood_base=SR.MOOD_BASE):
    """→ (저장 제목, 본문 HTML, meta). col = 수집기 주간 글(69절 칸), b = 주간 묶음 v2.
    review_col = 미리 보기의 `지난주에서 넘어온 질문` 출처(같은 시장 돌아보기 글 — 한국 = 토 pm, 미국 = 일 am). 없으면 그 구획 없이.
    bars = 지수 1년 일봉 {이름: [[날짜, 시, 고, 저, 종, 거래량]]} — 돌아보기 머리 봉차트. 없으면 봉차트 없이."""
    review = col["kind"] == "week-review"
    market = "us" if col["slot"] == "am" else "kr"
    w = b["week"]
    br = week_brief(b)
    br["close"]["sectors"] = []   # 업종은 주간 업종 흐름 구획이 따로 그림(평일 업종 표 X)
    drivers = []
    for i, x in enumerate(col.get("drivers") or []):
        if not (x.get("heading") and x.get("body")):
            continue
        body = x["body"]
        if review and x.get("chart"):
            body = insert_at(body, (x["chart"] or {}).get("after"), f"@@CHART{i}@@")
        drivers.append(dict(x, body=body, icon=x.get("icon") or pick_icon(x["heading"], "bars" if review else "target")))
    col2 = dict(col, drivers=drivers, sectors=[], points=[], takeaway="", indexLine="")
    _, html, meta0 = SR.render(col2, br, lists_live=False, mood_base=mood_base, banner_url=banner_url, banner_alt=banner_alt or "AI 생성 이미지")
    basis_old = f'{md(w["to"])} {"미국" if col["slot"] == "am" else "한국"} 종가'
    monday = w["from"] if review else (datetime.date.fromisoformat(w["to"]) + datetime.timedelta(days=3)).isoformat()   # 미리 보기 = 다가오는 주
    # 제목 줄 오른쪽 작은 글씨 = 돌아보기만 몇째 주. 미리 보기는 몇째 주가 제목 줄에 들어가 비운다(줄은 남김 — data-commentary 로 이미 나간 편을 찾는다)
    html = html.replace(f">{basis_old}<", f'>{week_label(monday) if review else ""}<', 1)
    th = SR.MOOD_THEME[SR.mood_of(br["close"]["indices"]) or "flat"]
    h0 = html.find('<h2 data-headline="1"')   # 머리글 위 여백 +5
    if h0 >= 0:
        e0 = html.find(">", h0)
        html = html[:h0] + html[h0:e0].replace("margin:0 0 22px;", "margin:5px 0 22px;", 1) + html[e0:]
    if not review:   # 미리 보기에는 만화 일지(떠 있는 원)를 붙이지 않는다(12-09) — 테마가 편 이름으로 일지를 찾지 않게
        html = re.sub(r' data-edition="[^"]*"', "", html, count=1)
    html = html.replace(f'<span style="color:{th["ink"]};">', f'<span style="color:{EMPH_INK};">')   # 한눈에 보기 · 분석 글의 색 글씨 강조도 검정 굵게
    i = html.find("data-idx-cell")   # 지수 칸 뺌 — 머리글 바로 아래 첫 지수 칸 ~ 한눈에 보기 카드 앞
    if i > 0:
        a = html.rfind('<div data-cards="1"', 0, i)
        html = html[:a] + html[html.find('<div style="background:', i):]
    if review:
        html = html.replace(">장을 움직인 변수<", ">한 주 분석<", 1)
        html = icon_heads(html, col2, first_gap=True)
        h0 = html.find(">한 주 분석<")   # 구획 제목 없이 소제목부터
        if h0 > 0:
            a0 = html.rfind("<h2", 0, h0)
            html = html[:a0] + html[html.find("</h2>", h0) + len("</h2>"):]
        k = html.find("</h2>", html.find("data-headline")) + len("</h2>")   # 머리글 아래 = 대표 지수 1년 봉차트 한 칸(두 번째 지수로 바꿔 보기)
        prev_fri = (datetime.date.fromisoformat(w["from"]) - datetime.timedelta(days=3)).isoformat()
        html = html[:k] + index_charts(w["to"], prev_fri, INDEX_PAIR[market], bars) + html[k:]
        for j, x in enumerate(drivers):
            html = put_chart(html, f"@@CHART{j}@@", chart_html(x.get("chart"), b))
        body, js = days_chart(b, col.get("day_notes") or {})
        days = gsection("지수 변화 분석", body, "calendar")
        days = days.replace("지수 변화 분석</h2>", "지수 변화 분석" + index_tag(b["week"]["indices"][0]["name"]) + "</h2>", 1)   # 어느 지수 막대인지 — 제목 줄 오른쪽 작은 회색(그래프 위는 말풍선 자리라 비움, 12-12)
        k = html.find('</p></div>', html.find('data-lead="1"')) + len('</p></div>')   # 순서 = 한눈에 보기 → 지수 변화 분석 → 한 주 분석 → …
        html = html[:k] + dk.fix_colons(days) + html[k:]
        k = html.find('<div data-related')
        if k < 0:
            k = len(html)
        extra = sector_section(col.get("takeaway"), b)
        th_items = [x for x in col.get("thoughts") or [] if x.get("verdict") in VERDICTS and x.get("said") and x.get("line")]
        if th_items:
            extra += gsection("이번 주 전문가 의견, 맞았을까", thoughts_card(th_items), "scale")
        rows = record_rows(b, col.get("records_notes"), preview=False)
        if rows:
            extra += gsection("Newfact 기록으로 본 한 주", records_card(rows), "news")
        if market == "kr" and col.get("tail") and (col["tail"] or {}).get("body") and b.get("us_last"):
            extra += tail_section({"heading": "금요일 밤 미국장", "body": col["tail"]["body"]}, b["us_last"])   # 소제목 = 고정 문구(59절)
        extra += next_link(WEEKLY_LABEL_URL)
        html = html[:k] + dk.fix_colons(extra) + js + html[k:]
    else:
        html = html.replace(">장을 움직인 변수<", f">{week_label(monday)} 볼 것<", 1)   # 12-20 사용자: `이번 주 볼 것` → `12월 넷째 주 볼 것`
        html = html.replace(">한눈에 보기<", f">{PREVIEW_LEAD}<", 1)
        html = icon_heads(html, col2)
        extra = ""
        # 순서 = 이번 주 볼 것 → 일정과 닿는 업종 → 전문가들이 본 이번 주 → 넘어온 질문 → Newfact 기록 → (미국) 실적 발표 예정
        events = [(x["sector"], x["event"], x["why"]) for x in col.get("watch") or [] if x.get("sector") and x.get("event") and x.get("why")]
        if events:
            extra += gsection("이번 주 일정과 닿는 업종", watch_section(events, w.get("sectors")), "target")
        views = [x for x in col.get("views") or [] if x.get("said") and x.get("check")]
        if views:
            extra += gsection("전문가들이 본 이번 주", views_card(views), "person")
        if col.get("carry") and review_col:
            c = carry_card(review_col.get("thoughts"), col["carry"])
            extra += gsection("지난주에서 넘어온 질문", c, "scale") if c else ""
        rows = record_rows(b, col.get("records_notes"), preview=True)
        if rows:
            extra += gsection("이번 주 Newfact 기록", records_card(rows), "news")
        if market == "us":
            lines = earnings_lines(b, col.get("earnings_note"))
            if lines:
                extra += gsection("실적 발표 예정", earnings_card(lines), "bars")
        k = html.find('<div data-related')   # 소제목 아이콘을 넣은 뒤 다시 찾는다(글 길이가 바뀜)
        if k < 0:
            k = len(html)
        html = html[:k] + dk.fix_colons(extra) + html[k:]
    return stored_title(col, monday), html, {"labels": LABELS[col["slot"]], "basis": week_label(monday), "linked": meta0.get("linked") or []}


def leftover_tokens(html):
    """그리고 남은 표시(@@CHART…@@) — 있으면 검사에 걸린다(독자에게 표시 글자가 보이지 않게)."""
    return re.findall(r"@@CHART\d+@@", html)
