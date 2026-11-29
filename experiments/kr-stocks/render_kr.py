"""한국 종목 페이지 · 목록 페이지 HTML (기획 11-4). 미국 간단형 상세(stock-radar/render_pages.py)의 틀을 따르되
원화 · KOSPI 비교 · 미국 연결 짝 카드(맨 위) · 자금 흐름(목록 페이지) 로 바꾸고, 옵션 · 공시 · 애널리스트 · 뉴스 · 실적 칸은 두지 않는다.
카드 조각(_row_html · _col_chart · _state_card …)은 엔비디아 리포트 렌더러(R)를 그대로 쓴다. 툴팁은 뜻 · 오늘 두 줄 — 검증 결과(doc/검증/한국-*.md)는
독자에게 쓰지 않는다(`기록상` 줄 · "관계 없음" 폐지, 2026-11-01 가이드라인 1절 4-2). 2026-10-25 밤: 기획 11-8 후보(K1~K30 중 자료 있는 것)를 전부 넣은 상태 — 사용자가 보고 뺀다.
"""
import datetime
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, os.path.join(_HERE, "..", "nvda-report"))
import design_kit as _dk  # noqa: E402
import candle_chart as CDL  # noqa: E402 — 페이지 안 봉차트 (2026-11-14 일괄 적용)
import chart_price as CP  # noqa: E402
import render_html as R  # noqa: E402
import universe_kr as U  # noqa: E402
sys.path.insert(0, os.path.join(_HERE, "..", "stock-radar"))
import universe as USU  # noqa: E402 — 미국 종목 주소(함께 보는 페이지의 연결 짝 링크)
import media_feed  # noqa: E402 — 방송 뉴스 (`오늘` 탭)
import signal_groups as SG  # noqa: E402 — 판정 묶음 분류표 (함께 보기 · 기록, A5)
import op_change as OC  # noqa: E402 — 의견 탭 요약 문단의 하루 변화 재료 (지난 기록일 값 읽기 · 오늘 값 기록)
OP_STATE = os.path.join(_HERE, "data")   # kr-state 가 보존하는 data/records
import collect_kr_earn_dart  # noqa: E402 — 실적 발표일(DART 잠정실적, 2026-10-31)
import re  # noqa: E402
from collections import Counter  # noqa: E402
from html import unescape as html_unescape  # noqa: E402
sys.path.insert(0, os.path.join(_HERE, "..", "broker-research"))
import collect_tg as TG  # noqa: E402 — 증권사 목표가(증권사 공식 텔레그램 리서치 채널, 2026-11-14)
import analyze_tabs as AT  # noqa: E402 — 미국 종목 `실적과 기대` 판정(card_revenue · card_eps · card_capex)을 그대로 — stock-radar
import render_pages as RP  # noqa: E402 — 미국 종목 카드 그리기(이익 줄 · 이익률 그래프 · 돈을 어디에 쓰나, 2026-11-04) — 통화 · 출처 글만 KR_MONEY 로

UP, DOWN, NOTE, TINY = _dk.UP, _dk.DOWN, _dk.NOTE, _dk.TINY
PAD = _dk.SEP_GAP - _dk.VP - 1
IMAGE_BRANCH = "kr-images"   # 한국 종목 그래프 전용 휘발성 브랜치 — 미국(radar-images)과 따로. 두 워크플로가 각자 그날 그림만으로 force push 하므로 같은 브랜치를 쓰면 서로 지운다
SRC = "한국은행 ECOS (자료: 한국거래소 · 금융투자협회)"


def _row_html(left_html, right_html, note="", **kw):
    """R._row_html 과 같고 보조 줄(note)의 증감에 색 — 이미 태그가 든 보조 줄은 그대로."""
    return R._row_html(left_html, right_html, _dk.tint(note) if note and "<" not in note else note, **kw)


def _esc(t):
    return _dk.esc(t)


def _md(d):
    d = datetime.date.fromisoformat(str(d)[:10])
    return f"{d.month}월 {d.day}일"


def _sgn(v, digits=1):
    if round(v, digits) == 0:   # 0 은 부호 없이 — `−0.0%p` 가 증감 색으로 칠해지지 않게 (2026-10-26 리포트 M9)
        return f"{0:.{digits}f}"
    return f"{v:+.{digits}f}".replace("-", "−")


def won(v, digits=0):
    """원화 — 천 단위 쉼표, 소수 없음. 예 215,500원."""
    return f"{v:,.{digits}f}원"


def cap_text(c):
    """시가총액 → `1,403조 원` · `9,800억 원`."""
    if not c:
        return "—"
    if c >= 1e12:
        return f"{c / 1e12:,.0f}조 원" if c >= 1e13 else f"{c / 1e12:.1f}조 원"
    return f"{c / 1e8:,.0f}억 원"


def eok(v):
    """억원 값(ECOS 일별) → `9,778억 원` · `27.2조 원`."""
    a = abs(v)
    return f"{a / 1e4:.1f}조 원" if a >= 1e4 else f"{a:,.0f}억 원"


def badge(sym, size=20):
    """종목 이름 앞 둥근 로고 — 우리 gh-pages 사본(ref/ticker_logos.json 의 005930.KS 등, 운영지침 4-6)이 있으면 로고,
    없으면 한글 첫 글자 배지."""
    if sym in _dk._logo_files():
        return _dk.ticker_logo(sym, size)
    ch = U.name(sym)[:1]
    fs = max(8, int(size * 0.5))
    return (f'<span aria-hidden="true" style="display:inline-block;width:{size}px;height:{size}px;line-height:{size}px;border-radius:50%;'
            f'vertical-align:-4px;margin-right:6px;background:#E2E8F0;color:#334155;font-size:{fs}px;font-weight:700;text-align:center;'
            f'white-space:nowrap;overflow:hidden;">{_esc(ch)}</span>')


def wrap(body):
    html = _dk.align_titles(_dk.WRAP_OPEN + body + _dk.WRAP_CLOSE)
    return _dk.formal(_dk.fix_colons(html))


def list_marker(url):
    return f'<span data-list-url="{_esc(url)}" data-nav="back" hidden></span>'   # data-nav=back : 홈에서 왔으면 `홈으로`, 아니면 `목록으로`


def home_marker():
    """글 아래 버튼을 늘 `홈으로`. 화면에는 안 보인다."""
    return '<span data-nav="home" hidden></span>'


# ---------------------------------------------------------------- 그래프

def chart_ref(sym):
    return f"radar-{U.BY_SYM[sym][2]}-price.webp"


def chart_url(sym, day=""):
    """고정 이름 그림 + `?v=봉 날짜` — 독자 브라우저 7일 캐시 무효화 (2026-11-10, 미국 render_pages.chart_url 과 같은 이유)."""
    return RP.with_ver(f"https://cdn.jsdelivr.net/gh/{CP._repo_slug()}@{IMAGE_BRANCH}/images/{chart_ref(sym)}", day)


def sec_chart(s):
    """가격 그래프 — 페이지 안 실제 봉차트. 일봉이 없을 때만 옛 그림(PNG)."""
    block = CDL.page_block(s["name"], BARS.get(s["sym"]) or [], 0, kr_code=s.get("code")) if BARS.get(s["sym"]) else ""   # 장중 네이버 링크
    if block:
        return block
    if not s.get("chart"):
        return ""
    url = chart_url(s["sym"], s.get("day", ""))
    zoom = ('<svg viewBox="0 0 16 16" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">'
            '<circle cx="7" cy="7" r="4.5"/><path d="M10.5 10.5 14 14M7 5v4M5 7h4"/></svg>')
    return (f'<a href="{_esc(url)}" data-zoom="1" target="_blank" rel="noopener" title="그래프 확대 보기" aria-label="그래프 확대 보기" '
            f'style="position:relative;display:block;margin:0 0 16px;max-width:1024px;">'
            f'<img src="{_esc(url)}" alt="{_esc(s["name"])} {CP.WINDOW}거래일 봉차트" style="width:100%;display:block;border:1px solid #eee;border-radius:8px;"/>'
            f'<span style="position:absolute;right:8px;bottom:8px;display:flex;align-items:center;justify-content:center;width:32px;height:32px;'
            f'background:rgba(255,255,255,.92);border:1px solid #E2E8F0;border-radius:8px;color:#111;">{zoom}</span></a>')   # 장중 차트 접힘 줄 삭제


def draw_charts(snap, stocks, out_dir):
    for s in stocks:
        bars = [dict(b, open=b["open"] if b.get("open") else b["close"]) for b in (snap["bars"].get(s["sym"]) or [])][-(CP.WINDOW + CP.LOOKBACK):]
        if len(bars) < 2:
            continue
        CP.draw(bars, os.path.join(out_dir, "images", chart_ref(s["sym"])), s["code"])
        s["chart"] = True
    kb = [dict(b, open=b["open"] if b.get("open") else b["close"]) for b in (snap["bars"].get(U.BENCH) or [])][-(CP.WINDOW + CP.LOOKBACK):]
    if len(kb) >= 2:   # 한국 증시 분위기 카드 펼침의 KOSPI 그래프 (P215) — 종목 그래프와 같은 그림 · 고정 이름(radar-*.png 라 kr-images 배포 · 캐시 비우기에 함께 들어간다)
        CP.draw(kb, os.path.join(out_dir, "images", KOSPI_REF), "KOSPI")


KOSPI_REF = "radar-kospi-price.webp"


# ---------------------------------------------------------------- 상세

def lead(s):
    """맨 위 요약 (p[data-seo-lead]) — 날짜 · 종가 · 전일 대비 · 평소 범위만. 파이썬 값만.
"""
    r = s["ret_1d"]
    move = f"전날보다 {abs(r):.2f}% {'올랐다' if r > 0 else '내렸다'}" if abs(r) >= 0.005 else "전날과 같았다"
    text = f"{_md(s['day'])} {s['name']} 종가는 {won(s['close'])}으로 {move}."
    nr = s.get("normal_range")
    if nr:
        text += " 평소 하루 움직임 안의 변화였다." if abs(nr["z"]) < 2 else f" 평소 하루 움직임의 {abs(nr['z']):.1f}배였다."
    text += R.gap_sentence((s.get("tech") or {}).get("gap"))   # 시가 갭 상승 · 하락
    fact, _ = lead_fact(s)   # 둘째 문장 — 그날 이 종목에서 가장 눈에 띄는 사실 하나
    if fact:
        text += " " + fact
    return f'<p data-seo-lead="1" style="{_dk.SEO_LEAD}">{_dk.tint(_esc(text))}</p>' + RP.lead_note(U.ABOUT.get(s["code"]))   # 요약 아래 10px ※ 회사 소개 줄 (미국과 같게)


def lead_fact(s):
    """한국 종목 요약 둘째 문장 — 미국 render_pages.lead_fact 와 같은 점수 방식. 공통 후보(실적 · 1년 고점 · 한 달 · 거래량 · 연속) +
    한국만: 밤사이 미국 연결 종목 · 코스피 급락일에 버팀. 파이썬 값만 · 평가 · 예측 · 매수 · 매도 말 없음."""
    cands = []
    e = (s.get("calendar_cards") or {}).get("earnings")
    if e and not e.get("deadline"):   # 법정 기한은 발표일이 아니다 — 요약 문장에 쓰지 않는다
        cands += RP.fact_earnings(e["left"], _md(e["day"]) + (" 무렵" if e.get("est") else ""))
    cands += RP.fact_year(s, won) + RP.fact_month(s, "코스피")
    mv = [m for m in (s.get("pairs") or {}).get("moves") or [] if m.get("ret") is not None and abs(m["ret"]) >= 1]
    if mv and max(abs(m["ret"]) for m in mv) >= 2:
        top = sorted(mv, key=lambda m: -abs(m["ret"]))[:3]
        cands.append((4.5 + min(max(abs(m["ret"]) for m in top), 10) / 4, "pairs",
                      "밤사이 미국 연관 종목은 " + " · ".join(f"{_us_name(m['sym'])} {_sgn(m['ret'])}%" for m in top) + "였다."))
    c = s.get("crash") or {}
    if c.get("recent") and c.get("held") and c.get("index_ret") is not None and c.get("ret") is not None:
        cands.append((5, "crash", f"{c.get('index', '코스피')}가 {_sgn(c['index_ret'])}% 내린 {_md(c['day'])}에도 {_sgn(c['ret'])}%로 버텼다."))
    cands += RP.fact_volume(s) + RP.fact_streak(s, [b["close"] for b in s.get("_bars") or [] if b.get("close")])
    return RP.pick_fact(cands)


def _small(t):
    return f'<span style="font-size:{_dk.MICRO};font-weight:400;color:{NOTE};">{t}</span>'


def pair_tip(s):
    p = s["pairs"]
    why = p.get("why") or ""
    lines = ["이 종목과 같은 재료로 움직이는 미국 종목(과 같은 회사의 미국 상장 ADR). 미국 종가는 한국 장이 열리기 전(한국 시간 새벽)에 나오므로 '밤사이' 미국 움직임 뒤 오늘 한국장의 반응을 나란히 둔다"]
    if why and p.get("moves"):
        lines.append(f"· 연관 이유 : {why}")
    return "\n".join(lines)   # `기록상` 연결 · ADR · SOX 줄은 뺐다 (2026-11-01 가이드라인 1절 4-2)


def _us_name(sym):
    return USU.name(sym) if sym in USU.BY_SYM else sym


def _mates(s, n=6):
    """같은 테마(없으면 같은 업종)의 한국 종목 — 기업 탭 `같은 묶음` 과 같은 규칙 (P153: 오늘 탭 함께 움직이는 종목 카드로)."""
    mates = [x for x in U.CANDIDATES if x[0] != s["sym"] and set(x[4]) & set(U.groups(s["sym"]))] or [x for x in U.CANDIDATES if x[0] != s["sym"] and x[3] == U.sector(s["sym"])]
    return mates[:n]


def pairs_state(s):
    """밤사이 미국과 연결 종목 판정 말 — 자료 없으면 None (P172)."""
    p = s.get("pairs") or {}
    moves, adr = p.get("moves") or [], p.get("adr")
    if not moves and not adr and not p.get("sox"):
        return None
    rets = [m["ret"] for m in moves] + ([adr["ret"]] if adr else [])
    ups, downs = sum(1 for x in rets if x >= 0.5), sum(1 for x in rets if x <= -0.5)
    return "엇갈림" if ups and downs else "올랐음" if ups else "내렸음" if downs else "비슷함"


def sec_pairs(s, a=None):
    """`미국과 연결` 펼침 카드. 접힌 머리 = 밤사이 연결 종목이 어땠나(올랐음 · 내렸음 · 엇갈림),
    펼치면 연결 종목 · ADR(K24) · SOX(K25) 줄과 오늘 이 종목 · KOSPI 대비, 한국 장 뒤 나온 미국 종가. """
    p = s.get("pairs") or {}
    moves = p.get("moves") or []
    adr, sox = p.get("adr"), p.get("sox")
    if not moves and not adr and not sox:
        return ""
    state = pairs_state(s)
    theme, col = {"엇갈림": ("uncertain", R.SOON), "올랐음": ("positive", UP), "내렸음": ("negative", DOWN)}.get(state, ("neutral", R.MUTED))
    day = (moves or [adr or sox])[0]["day"]
    us_kst = _dk.kst_close_day(day, "US") + " 새벽"   # 독자 = 한국 시간 (2026-11-14 날짜 규칙) — 미국 종가 = 다음 날 새벽, 간단 카드와 같은 말
    lines = []
    if s["sym"] in U.SAME_CO_US:   # 같은 회사 미국 상장 주식 바로 가기 — 카드 첫 줄
        t, label = U.SAME_CO_US[s["sym"]]
        url = USU.any_page_url(t)
        if url:
            lines.append((f'<a href="{url}" style="display:flex;justify-content:space-between;align-items:center;gap:8px;text-decoration:none;color:#111;font-weight:700;">'
                          f'<span>{label} <span style="color:{NOTE};font-weight:400;">{t}</span></span><span aria-hidden="true">›</span></a>', "html"))
    lines += [(f"밤사이({us_kst} 마감) 연관 종목은 " + ", ".join(f"{_us_name(m['sym'])} {_sgn(m['ret'])}%" for m in moves)   # 쉼표 — ` · ` 로 이으면 짧은 덩어리를 이름까지 통째로 칠한다(_dk.tint), 미국 페이지와 같게
              + f"였고, 오늘 {_dk.josa(s['name'], '은')} {_sgn(s['ret_1d'])}%였다.", "plain")]
    # 숫자 줄 목록 → 가운데 0 가로 막대 두 묶음
    why = [w.strip() for w in (p.get("why") or "").split("·")]
    role = dict(zip([m["sym"] for m in moves], why)) if len(why) == len(moves) else {}   # 이유가 종목 수와 맞을 때만 나눠 붙인다 — `마이크론 · 메모리`
    us = [(_us_name(m["sym"]), role.get(m["sym"], ""), m["ret"], "us") for m in moves]
    if adr:
        us.append((adr["sym"], "같은 회사 ADR", adr["ret"], "us"))
    if sox:
        us.append(("SOX", "반도체지수", sox["ret"], "us"))
    kr = [(s["name"], "", s["ret_1d"], "me")]
    vb = s["tech"].get("vs_bench")
    if vb is not None:
        kr.append(("KOSPI", "", s["ret_1d"] - vb, "bench"))
    # `그 뒤 미국 종가 … 다음 한국장 전 참고` 줄은 뺐다 — 정기 실행(16:10 KST)엔 그 미국장이 아직 안 끝나 늦게 돌 때만 나오고, 무슨 값인지 읽히지 않았다
    lines.append((R.pair_bars([(f"밤사이 미국 ({us_kst})", us), (f"오늘 한국 ({_md(s['day'])})", kr)]), "html"))
    # 같은 묶음 한국 종목의 오늘 등락 — 미국 부분과 같은 막대
    by = {x["sym"]: x for x in (a or {}).get("stocks") or []}
    group = [(x[1], "", by[x[0]]["ret_1d"], "us") for x in _mates(s) if x[0] in by and by[x[0]].get("ret_1d") is not None]
    if group:
        lines.append((R.pair_bars([(f"같은 묶음 한국 종목 ({_md(s['day'])})", group)]), "html"))
    rec = U.PAIR_RECORD.get(s["sym"])
    if rec and rec[2] and moves:   # 연관 종목 기록(고정값, 검증 통과만) = 미국 페이지와 같은 작은 표 — 짝 묶음 평균 기록이라 한 줄
        syms = [m["sym"] for m in moves]
        lines.append((RP.link_record_table("미국 연관 종목 기록", [(syms[0] if len(syms) == 1 else None, " · ".join(_us_name(x) for x in syms), RP.rec_years(rec[1]), rec[0])], theme), "html"))
    return R._state_card("함께 움직이는 종목은?", state, theme, col, lines, "", tip=pair_tip(s), fold=True)   # 답은 밤사이 미국 기준 그대로(검증 통과한 신호)


IND_SRC = {"derived": "한국은행 금리 통계", "121Y006": "한국은행 대출금리", "121Y002": "한국은행 수신금리", "151Y002": "한국은행 가계대출", "901Y054": "은행연합회 연체율", "402Y016": "한국은행 수출물가지수", "901Y039": "국가데이터처 광공업 생산", "901Y019": "한국전력공사", "901Y073": "한국석유공사", "901Y072": "에너지경제연구원",
           "901Y020": "국가데이터처 건설수주", "901Y105": "국가데이터처 주택건설인허가", "901Y074": "국가데이터처 미분양주택", "901Y149": "한국부동산원", "601Y003": "한국은행 신용카드", "tourism": "한국문화관광연구원", "daily": "한국은행 ECOS"}


def _ind_value(r):
    v, kind = r["v"], r["kind"]
    if kind == "idx":
        return f"{v:.1f}"
    if kind == "cnt":
        return f"{v:,.0f}호"
    if kind == "won_m":
        return f"{v / 1e6:,.1f}조 원" if abs(v) >= 1e6 else f"{v / 1e2:,.0f}억 원"   # 1조 아래는 억 원 (발전설비 수주, 2026-10-31)
    if kind == "usd":
        return f"{v / 1e8:,.1f}억 달러" if abs(v) >= 1e8 else f"{v / 1e4:,.0f}만 달러"   # 관세청 수출금액 (방산, 2026-10-31) · 1억 달러 아래는 만 달러 (로봇, 2026-11-25)
    if kind == "won_b":
        return f"{v / 1e3:,.0f}조 원"
    if kind == "won_k":   # 천원 (증시 거래대금, 2026-11-25)
        return f"{v / 1e9:,.1f}조 원" if abs(v) >= 1e9 else f"{v / 1e5:,.0f}억 원"
    if kind == "ppl":   # 명 (출입국 관광, 2026-11-25)
        return f"{v / 1e4:,.1f}만 명"
    if kind == "krw":   # 환율 원 (함께 볼 지표, 2026-11-25)
        return f"{v:,.1f}원"
    if kind == "won":   # 원 (투자자 예탁금 · 신용융자, 2026-11-25)
        return f"{v / 1e12:,.1f}조 원" if abs(v) >= 1e12 else f"{v / 1e8:,.0f}억 원"
    if kind == "pct":
        return f"{v:.2f}%"
    if kind == "mwh":
        return f"{v / 1e4:,.0f}만 MWh"
    if kind == "kbbl":
        return f"{v / 1e3:,.1f}백만 배럴"
    if kind == "ktoe":
        return f"{v / 1e3:,.1f}백만 TOE"
    if kind == "ton":
        return f"{v / 1e4:,.1f}만 톤"
    return f"{v:,.0f}"


def sec_industry(s):
    """업종 재료는? — 이 종목의 테마 · 업종에 닿는 월별 실물 지표 (ECOS). 재료가 쌓이는지 보는 칸이지 전망이 아니다."""
    rows_data = s.get("industry") or []
    if not rows_data:
        return ""
    rows = ""
    for i, r in enumerate(rows_data):
        mo = f"{r['month'][:4]}년 {int(r['month'][5:])}월"
        cmp_txt = "전년 같은 달보다" if r["cmp"] == "yoy" else "전달보다"
        unit = "%p" if r["kind"] == "pct" else "%"
        chg = f'<br><span style="font-size:{TINY};font-weight:400;color:{UP if r["chg"] > 0 else DOWN if r["chg"] < 0 else NOTE};">{_sgn(r["chg"], 2 if unit == "%p" else 1)}{unit}</span>' if r.get("chg") is not None else ""
        note = f"{mo} · {cmp_txt} {_sgn(r['chg'], 2 if unit == '%p' else 1)}{unit} · 12개월 범위의 {r['pos12']:.0f}% 지점" if r.get("chg") is not None else f"{mo} · 12개월 범위의 {r['pos12']:.0f}% 지점"
        if r.get("note"):
            note += f" · {r['note']}"
        rows += _row_html(r["name"], f'<span style="color:#111;">{_ind_value(r)}</span>{chg}', note, first=i == 0)
    # K14 환율 (수출형 · 수입 원료형 · 일본 경쟁 업종) · K21 WTI (한국전력) — 값만. 검증에서 이후 주가와 관계 없음 / WTI 는 다음날 한전과 관계 있음(시가 반영)
    fx = s.get("fx") or {}
    fx_keys = []
    if s.get("trade_tag") in ("수출형", "수입 원료형"):
        fx_keys.append(("usdkrw", "원/달러", "오르면 원화 약세 · 수출 대금은 늘고 수입 원가는 오른다"))
    if s["sym"] in U.JPY_COMPETE:
        fx_keys.append(("jpykrw100", "원/100엔", "일본 경쟁 업종 — 오르면 엔 대비 원화 약세"))
    for k, n, note in fx_keys:
        x = fx.get(k)
        if not x:
            continue
        d1 = x.get("chg_1d")
        right = f'<span style="color:#111;">{x["v"]:,.1f}원</span>' + (f'<br><span style="font-size:{TINY};font-weight:400;color:{UP if d1 > 0 else DOWN if d1 < 0 else NOTE};">{_sgn(d1, 1)}원</span>' if d1 is not None else "")
        rows += _row_html(n, right, f"{_md(x['day'])} · {note} · 1년 {x['lo_1y']:,.0f}~{x['hi_1y']:,.0f}원")
    w = s.get("wti")
    if w:
        d1 = w.get("chg_1d")
        right = f'<span style="color:#111;">{w["v"]:.1f}달러</span>' + (f'<br><span style="font-size:{TINY};font-weight:400;color:{UP if d1 > 0 else DOWN if d1 < 0 else NOTE};">{_sgn(d1, 1)}%</span>' if d1 is not None else "")
        rows += _row_html("WTI 유가", right, f"{_md(w['day'])} · 20일 {_sgn(w['chg_n'], 1)}% · 1년 {w['lo_1y']:.0f}~{w['hi_1y']:.0f}달러")
    srcs = sorted({IND_SRC.get(r["src_stat"], "한국은행 ECOS") for r in rows_data})
    first = rows_data[0]
    tag = s.get("trade_tag")
    tip = ("이 종목이 속한 업종의 실물 숫자 — 단가 · 수요 · 물량이 쌓이는지 본다. 월별 자료라 1~2달 늦게 나온다\n"
           f"· {first['name']} {_ind_value(first)} : " + (f"{'전년 같은 달' if first['cmp'] == 'yoy' else '전달'}보다 {_sgn(first['chg'], 2 if first['kind'] == 'pct' else 1)}{'%p' if first['kind'] == 'pct' else '%'}" if first.get("chg") is not None else "비교값 없음")
           )   # `기록상` 줄은 뺐다 (2026-11-01 가이드라인 1절 4-2)
    return R._card_title("업계 재료는?", _dk.with_src(tip, "한국은행 ECOS (자료: " + " · ".join(srcs) + ")" + (" · FRED" if w else ""))) + f'<div data-cards="1" style="margin:0 0 8px;"><span style="{R.MULTI}">{rows}</span></div>'


def sec_bsi(s):
    """K1~K6 업종 체감 경기 — 업종별 BSI 실적(값) · 전망(작은 글씨), 역대 백분위. 툴팁 = 뜻 · 오늘(검증 줄은 2026-11-01 폐지)."""
    b = s.get("bsi")
    if not b or not b.get("rows"):
        return ""
    rows = ""
    for i, r in enumerate(b["rows"]):
        mo = f"{r['month'][:4]}년 {int(r['month'][5:])}월"
        fc = f'<br><span style="font-size:{TINY};line-height:20px;font-weight:400;color:{NOTE};">다음 달 전망 {r["forecast"]:.0f}</span>' if r.get("forecast") is not None else ""
        col = UP if r["v"] >= 100 else "#111"
        note = f"{mo} 실적 · 전달보다 {_sgn(r['chg'], 0)}p · 12개월 범위의 {r['pos12']:.0f}% 지점 · 2009년 이후 아래에서 {r['pct_all']:.0f}% 지점"
        rows += _row_html(f"{r['name']} BSI", f'<span style="color:{col};">{r["v"]:.0f}</span>{fc}', note, first=i == 0)
    f0 = b["rows"][0]   # 검증 줄(시차 · 약한 후보 · 바닥권 사후 검증 · 관계 없음)은 뺐다 (2026-11-01 가이드라인 1절 4-2)
    tip = ("한국은행이 매달 기업에 업황 · 매출 · 신규수주 · 채산성이 좋은지 나쁜지 물어 만든 지수(100 기준, 보통 100 아래). 실적은 이달 답, 전망은 다음 달 답. 실물 지표보다 1~2달 빠르다\n"
           f"· {b['industry_name']} {f0['name']} {f0['v']:.0f} : 전달보다 {_sgn(f0['chg'], 0)}p, 2009년 이후 아래에서 {f0['pct_all']:.0f}% 지점")
    return R._card_title("업종 체감 경기는? (BSI)", _dk.with_src(tip, "한국은행 ECOS 기업경기조사")) + f'<div data-cards="1" style="margin:0 0 8px;"><span style="{R.MULTI}">{rows}</span></div>'


def sec_fin(s):
    """K10 업종 분기 기업경영분석 · K15 산업별 대출 — 값만. 미검증(분기 46개 · 대출은 후행)."""
    xs = s.get("fin") or []
    if not xs:
        return ""
    rows = ""
    for i, r in enumerate(xs):
        if r["unit"] == "조 원":
            val = f"{r['v'] / 1e3:,.0f}조 원"
        else:
            val = f"{r['v']:.1f}%"
        chg = f'<br><span style="font-size:{TINY};font-weight:400;color:{UP if r["chg"] > 0 else DOWN if r["chg"] < 0 else NOTE};">{_sgn(r["chg"], 1)}{r["chg_unit"]}</span>' if r.get("chg") is not None else ""
        rng = (f"{r['lo4'] / 1e3:,.0f}~{r['hi4'] / 1e3:,.0f}조" if r["unit"] == "조 원" else f"{r['lo4']:.1f}~{r['hi4']:.1f}%").replace("-", "−")
        note = f"{_qlabel(r['q'])}" + (f" · 전년 같은 분기보다 {_sgn(r['chg'], 1)}{r['chg_unit']}" if r.get("chg") is not None else "") + f" · 최근 4분기 {rng} · {r['note']}"
        rows += _row_html(r["name"], f'<span style="color:#111;">{val}</span>{chg}', note, first=i == 0)
    f0 = xs[0]
    tip = ("업종 전체 회사들의 재무(한국은행 기업경영분석 — 설문이 아니라 실제 집계)와 그 업종이 은행에서 빌린 돈. 분기 끝 2~3달 뒤에 나와 종목 실적보다 늦다\n"
           f"· {f0['name']} {f0['v']:.1f}{'%' if f0['unit'] != '조 원' else ''} : {_qlabel(f0['q'])}" + (f", 전년 같은 분기보다 {_sgn(f0['chg'], 1)}{f0['chg_unit']}" if f0.get("chg") is not None else ""))   # `기록상 : 미검증 …` 줄은 뺐다 (batch 7 e)
    return R._card_title("업종 재무 · 대출은? (분기)", _dk.with_src(tip, "한국은행 ECOS (기업경영분석 · 예금은행 산업별 대출)")) + f'<div data-cards="1" style="margin:0 0 8px;"><span style="{R.MULTI}">{rows}</span></div>'


# ---------------------------------------------------------------- `업종` 탭 = 독자 질문 카드 셋
# 접힌 머리 = 질문 + 한 단어 답(지난 값과 비교한 사실, 앞날 아님), 펼치면 한 문장 · 그래프(작년 같은 때와 나란히 — 가이드라인 1-4-1 비교 대상) · 수치 줄.
# 뜻 · 출처는 질문 옆 ? 툴팁 — 옛 sec_industry · sec_bsi · sec_fin 의 툴팁 그대로.

_THIS, _LAST = "#9CC0F2", R._GRAY_BAR   # 올해 막대 · 작년 같은 때 막대


def _yoy_groups(series, key, label, n=6):
    """마지막 n 개 시점마다 (이름, [올해 값, 작년 같은 때 값]) — 작년 값이 없는 시점은 뺀다."""
    by = {x[key]: x["v"] for x in series}
    out = []
    for x in series[-n:]:
        prev = by.get(f"{int(x[key][:4]) - 1}{x[key][4:]}")
        if prev is not None:
            out.append((label(x[key]), [x["v"], prev]))
    return out   # 오래된 것 → 최신 (2026-10-31 최신 오른쪽, 옛 P79 최신 왼쪽)


LINE_THIS = R.LINE_THIS   # 선 그래프 이 종목(올해) 선 (P161, 공용 상수)


def _yoy_chart(title, groups, fmt, unit="", now="올해", then="작년 같은 때"):
    """올해 vs 작년 같은 때 — 선 그래프. groups = _yoy_groups(최신이 앞) 그대로 받아 뒤집는다."""
    if not groups:
        return []
    gs = groups   # 오래된 것 → 최신 (_yoy_groups)
    chart = R.line_chart([g for g, _ in gs], [(now, [v[0] for _, v in gs], LINE_THIS, False), (then, [v[1] for _, v in gs], R.LINE_GRAY, True)], fmt, unit)
    return [(f'{_dk.CHART_TITLE_M}{_esc(title)}</span>{chart}', "html")]


def _tip_of(html):
    """옛 칸(sec_industry · sec_bsi · sec_fin)의 ? 툴팁 글과 출처를 그대로 가져온다 — 뜻 · 출처 글을 한 곳에서만 쓰게."""
    t, src = re.search(r'data-tip="([^"]*)"', html), re.search(r'data-src="([^"]*)"', html)
    return _dk.with_src(html_unescape(t.group(1)), html_unescape(src.group(1))) if t and src else (html_unescape(t.group(1)) if t else "")


def _mo(m):
    return f"{int(m[5:])}월"


def _chart_unit(kind):
    """그래프 숫자는 짧게 — 단위는 그래프 제목에."""
    return {"won_m": (1e6, "조 원"), "won_b": (1e3, "조 원"), "won_k": (1e9, "조 원"), "won": (1e12, "조 원"), "ppl": (1e4, "만 명"), "krw": (1, "원"), "mwh": (1e4, "만 MWh"), "kbbl": (1e3, "백만 배럴"), "ktoe": (1e3, "백만 TOE"), "ton": (1e4, "만 톤"),
            "cnt": (1, "호"), "pct": (1, "%"), "idx": (1, ""), "usd": (1e8, "억 달러")}.get(kind, (1, ""))


def _fin_short(s, name):
    """`기계 · 전기 · 전자 매출액 영업이익률` → `매출액 영업이익률` — 기업경영분석 업종 이름만 뗀다(다른 분류인 대출 잔액 이름은 그대로, P68)."""
    ind = U.fin_industry(s["sym"])[1]
    return name[len(ind) + 1:] if ind and name.startswith(ind + " ") else name


def bsi_state(s):
    """업계 경기(BSI) 판정 — (석 달 전 대비 p, 말). 카드와 함께 보기(signal_groups)가 같은 값을 읽는다 (P172)."""
    b = s.get("bsi")
    if not b or not b.get("rows"):
        return None, None
    f0 = b["rows"][0]
    ser = f0.get("series") or []
    d3 = f0["v"] - ser[-4]["v"] if len(ser) >= 4 else f0.get("chg") or 0
    return d3, ("좋아지는 중" if d3 >= 3 else "나빠지는 중" if d3 <= -3 else "비슷함")


def card_industry_mood(s):
    """이 업종 경기는 좋아지고 있나? — 한국은행 기업경기조사(BSI) 업황 실적. 답 = 석 달 전보다 3p 넘게 오르면 좋아지는 중, 내리면 나빠지는 중."""
    b = s.get("bsi")
    if not b or not b.get("rows"):
        return ""
    f0 = b["rows"][0]
    ser = f0.get("series") or []
    d3, state = bsi_state(s)
    theme, col = {"좋아지는 중": ("positive", UP), "나빠지는 중": ("negative", DOWN)}.get(state, ("neutral", R.MUTED))
    v0 = f"{f0['v']:.0f}"
    mix = U.biz_mix_note(s["sym"], 0)
    tip = _dk.with_src("한국은행이 매달 기업에 경기가 좋은지 나쁜지 물어 만든 지수(BSI). 100보다 낮으면 나쁘다고 답한 회사가 더 많다는 뜻\n"
                       "· 좋아지는 중 · 나빠지는 중 : 한 달씩 오르내림이 잦아 석 달 전과 견줘 3p 넘게 바뀔 때", "한국은행 ECOS 기업경기조사")
    lines = [(f"{b['industry_name']} 회사들이 느끼는 {f0['name']} 경기(BSI)는 {_mo_txt(f0['month'])} {_dk.josa(v0, '로')} 전달보다 {_sgn(f0['chg'], 0)}p, 석 달 전보다 {_sgn(d3, 0)}p, "
              f"2009년 이후 아래에서 {f0['pct_all']:.0f}% 지점입니다."   # 합니다체 · 최근 한 달 먼저 — 판정은 석 달 전 기준 그대로(한 달은 1년에 5번 되돌림, doc/검증/업계카드-판정-기간.md)
              + (R.small_note(mix.strip()) if mix else ""), "plain")]   # 늘 같은 안내(100 의 뜻 · 판정 기준)는 툴팁으로 — 카드에는 이 종목에만 붙는 안내만
    lines += _yoy_chart(f"{f0['name']} 경기(BSI), 올해와 작년 같은 달", _yoy_groups(ser, "month", _mo, n=12), lambda v: f"{v:.0f}")   # `업황 BSI` → `업황 경기(BSI)` (P66) · 선 그래프 12개월 (P161)
    for r in b["rows"]:
        lines.append(R.chg_row(f"{r['name']} 경기(BSI)", f"{r['v']:.0f} · 기준 100", r["chg"], f"{_sgn(r['chg'], 0)}p",
                              f"{r['month'][:4]}년 {int(r['month'][5:])}월 실적", "전달",
                              f" · 2009년 이후 아래에서 {r['pct_all']:.0f}% 지점" + (f" · 다음 달 전망 {r['forecast']:.0f}" if r.get("forecast") is not None else "")))
    return R._state_card(f"{U.biz_name(s['sym'])} 업계 경기는?", state,   # `[업계] 업계 경기는?` — 한 회사 얘기로 읽히지 않게
                          theme, col, lines, "", tip=tip, fold=True)


# 답 낱말 — 사업 묶음 질문에 맞춘다
UP_PAST = {"price": "올랐지만", "qty": "늘었지만", "margin": "넓어졌지만", "size": "커졌지만"}   # 엇갈림 툴팁 (1-3)
BIZ_WORDS = {"price": ("오르는 중", "내리는 중"), "qty": ("늘고 있음", "줄고 있음"), "margin": ("넓어지는 중", "좁아지는 중"), "size": ("커지는 중", "줄어드는 중")}


def _window_change(r0, months):
    """(바뀐 정도, 문장 앞부분) — months = 1 이면 1년 전 같은 달, 3 이면 최근 3개월 합 vs 1년 전 같은 3개월 합 (수주 · 방산 인도처럼 달마다 출렁이는 것)."""
    by = {x["month"]: x["v"] for x in r0.get("series") or []}
    last = r0["month"]

    def back(m, n):   # 'YYYY-MM' 에서 n 달 전
        y, mo = int(m[:4]), int(m[5:]) - n
        while mo <= 0:
            y, mo = y - 1, mo + 12
        return f"{y}-{mo:02d}"
    span = [back(last, i) for i in range(months)]
    prev = [f"{int(m[:4]) - 1}{m[4:]}" for m in span]
    if any(m not in by for m in span + prev):
        return None, ""
    now, old = sum(by[m] for m in span), sum(by[m] for m in prev)
    if r0["kind"] == "pct":
        return (now - old) / months, ""
    if not old:
        return None, ""
    return (now / old - 1) * 100, (f"{int(span[-1][5:])}~{int(last[5:])}월" if months > 1 else "")


def _mo_txt(m):
    """'2026-10' → '2026년 10월'."""
    return f"{m[:4]}년 {int(m[5:])}월"


def _name_josa(name, j):
    """이름 뒤 조사 — 끝의 괄호(`(전차 · 무기 · 탄약)`)는 보지 않고 앞말로 정한다 (2026-10-31: `수출액 (…)는` → `수출액 (…)은`)."""
    base = re.sub(r"\s*\([^)]*\)\s*$", "", name)
    return name + _dk.josa(base, j)[len(base):]


def biz_work_state(s):
    """업계 일감 · 값 카드 판정 — (말, 질문 꼬리 `메모리 값은?`). 자료 없으면 (None, None). 카드와 함께 보기가 같은 값을 읽는다 (P172)."""
    rows_data = s.get("industry") or []
    if not rows_data:
        return None, None
    b = U.biz(s["sym"]) or {"q": "이 업종에 일감이 늘고 있나?", "mode": "qty", "months": 1}
    r0 = rows_data[0]
    chg, _ = _window_change(r0, b["months"])
    lim = 0.5 if r0["kind"] == "pct" else 5
    up_w, dn_w = BIZ_WORDS[b["mode"]]
    state = "판단 유보" if chg is None else up_w if chg >= lim else dn_w if chg <= -lim else "비슷함"
    if b["months"] == 1 and peak_split(r0, state, b["mode"]):   # 1년 전보다 늘었지만 최근 고점에서 석 달 넘게 줄어 → 갈림 (헌법 제1조, 1-3 11-27)
        state = "엇갈림"
    return state, (U.BIZ_Q[b["group"]] if b.get("group") else None)


def _release_txt(r):
    """줄 끝 ` · 다음 발표 11월 30일` — 국가데이터처 보도계획에 있는 지표만 (2026-11-25)."""
    n = r.get("next_release")
    return f" · 다음 발표 {int(n['day'][5:7])}월 {int(n['day'][8:])}일" if n else ""


def peak_split(r0, state, mode):
    """1년 전 대비 판정과 최근 고점이 갈리나 — (고점 달, 고점 값, 지금 ÷ 고점, 줄어든 달 수) 또는 None.
    갈림 = 판정이 `늘고 있음` 류인데 지금이 최근 12개월 고점의 70% 이하이고 3개월 넘게 연달아 줄어듦. 한 달 기준(months=1) · 금액 · 물량 지표만."""
    xs = r0.get("series") or []
    if r0["kind"] == "pct" or len(xs) < 12 or state != BIZ_WORDS[mode][0]:
        return None
    last12 = xs[-12:]
    top = max(last12, key=lambda x: x["v"])
    ratio = xs[-1]["v"] / top["v"] if top["v"] else 1
    if ratio > 0.7:
        return None
    n = 0
    for a, b in zip(xs[::-1], xs[-2::-1]):
        if a["v"] < b["v"]:
            n += 1
        else:
            break
    if n < 3:   # 계절 지표(보험 생산지수 = 12월에 튐)가 고점 한 달 때문에 걸리지 않게 — 석 달 넘게 연달아 줄 때만
        return None
    return top["month"], top["v"], ratio, n


def card_industry_work(s):
    """업종 실물 지표 카드 — 2026-10-31 부터 사업 묶음(U.BIZ)마다 질문 · 지표 · 답 낱말 · 비교 기간 (doc/검증/한국-업종지표-재선정.md).
    옛 제목 `이 업종에 일감이 늘고 있나?` 는 묶음이 없는 종목에만. 답 = 1년 전보다 5% 넘게(금리는 0.5%p) 늘면 늘고 있음 · 줄면 줄고 있음."""
    rows_data = s.get("industry") or []
    if not rows_data:
        return ""
    b = U.biz(s["sym"]) or {"q": "이 업종에 일감이 늘고 있나?", "mode": "qty", "months": 1}
    r0 = rows_data[0]
    months = b["months"]
    chg, span_txt = _window_change(r0, months)
    state = biz_work_state(s)[0]
    theme, col = ("neutral", R.MUTED) if state in ("판단 유보", "비슷함", "엇갈림") else ("positive", UP) if state == BIZ_WORDS[b["mode"]][0] else ("negative", DOWN)
    unit = "%p" if r0["kind"] == "pct" else "%"
    v0 = _ind_value(r0)
    if months > 1 and chg is not None:
        by = {x["month"]: x["v"] for x in r0.get("series") or []}
        idx = r0["kind"] == "idx"   # 지수는 더한 값이 뜻이 없어 3개월 평균으로 적는다 — 바뀐 정도(%)는 합과 같다 (2026-11-25 전력기기 묶음, 옛 묶음은 모두 금액)
        tot = dict(r0, v=sum(v for m, v in sorted(by.items())[-months:]) / (months if idx else 1))
        c1 = r0.get("chg") if r0.get("cmp") == "yoy" else _window_change(r0, 1)[0]
        head = ((f"{_name_josa(r0['name'], '은')} {_mo_txt(r0['month'])} {_dk.josa(v0, '로')} 작년 같은 달보다 {_sgn(c1, 1)}{unit}입니다. " if c1 is not None else "")   # 최근 한 달 먼저
                + f"최근 3개월({r0['month'][:4]}년 {span_txt})로 묶으면 {'평균' if idx else '합'} {_ind_value(tot)}, 작년 같은 3개월보다 {_sgn(chg, 1)}{unit}입니다.")
        why = f"\n· 3개월로 묶는 까닭 : {b.get('note3') or '큰 계약이 들어온 달에 크게 튀어서'}"   # 큰 계약 사업이 아닌 묶음은 BIZ note3 (콘덴서, 2026-11-25)
    else:
        head = (f"{_name_josa(r0['name'], '은')} {r0['month'][:4]}년 {int(r0['month'][5:])}월 "
                + (f"{_dk.josa(v0, '로')} 작년 같은 달보다 {_sgn(chg, 1)}{unit}입니다." if chg is not None else f"{v0}입니다."))
        why = ""
    if state == "엇갈림":   # 갈림 문장 — 고점 · 줄어든 달 수 (biz_work_state 와 같은 peak_split)
        pm, pv, ratio, n = peak_split(r0, BIZ_WORDS[b["mode"]][0], b["mode"])
        head += f" 다만 최근 고점({int(pm[5:])}월 {_ind_value(dict(r0, v=pv))})의 {ratio * 100:.0f}% 수준으로 {n}개월째 줄었습니다. 작년보다는 {'많고' if b['mode'] == 'qty' else '높고'} 고점보다는 {'적어' if b['mode'] == 'qty' else '낮아'} 둘이 갈립니다."
    up_w, dn_w = BIZ_WORDS[b["mode"]]
    lim = "0.5%p" if r0["kind"] == "pct" else "5%"
    base = "작년 같은 3개월" if months > 1 and chg is not None else "작년 같은 달"
    srcs = sorted({IND_SRC.get(r["src_stat"], "한국은행 ECOS") for r in rows_data if r.get("src_stat")})
    tip = _dk.with_src(f"이 업계의 실물 통계. 월별 자료라 1~2달 늦게 나와 주가가 먼저 움직이곤 한다\n· {up_w} · {dn_w} : {base}보다 {lim} 넘게 바뀔 때" + why
                       + (f"\n· 엇갈림 : {base}보다 {lim} 넘게 {UP_PAST[b['mode']]} 최근 12개월 고점의 70% 아래로 3개월 넘게 연달아 줄었을 때" if months == 1 else ""),
                       " · ".join(srcs) or "한국은행 ECOS")   # 늘 같은 안내(늦게 나옴 · 3개월 까닭 · 판정 기준)는 툴팁으로
    part = getattr(U, "BIZ_PART_NOTE", {}).get(s["sym"].split(".")[0])   # 지표가 회사 사업 일부만 볼 때 (삼성전기 = 콘덴서만, 2026-11-25)
    lines = [(head + (R.small_note(part) if part else ""), "plain")]   # 카드에는 이 종목에만 붙는 안내만
    div, u = _chart_unit(r0["kind"])
    scaled = [dict(x, v=x["v"] / div) for x in r0.get("series") or []]   # 단위를 먼저 나눠 그린다 — 막대 숫자만 나누면 세로 눈금이 5000000 처럼 원래 숫자로 나왔다 (2026-10-31)
    chart_name = r0["name"].replace(" (전차 · 무기 · 탄약)", "")   # 그래프 제목엔 품목 괄호를 빼고 — 근거 줄 · 툴팁에는 그대로
    lines += _yoy_chart(f"{chart_name}, 올해와 작년 같은 달", _yoy_groups(scaled, "month", _mo, n=12),
                        lambda v: f"{v:,.1f}" if abs(v) < 100 else f"{v:,.0f}", unit=u)   # 단위는 그래프 오른쪽 위 (P161)
    for r in rows_data:
        cmp_txt = "작년 같은 달" if r["cmp"] == "yoy" else "전달"
        u2 = "%p" if r["kind"] == "pct" else "%"
        c, lv, when = r.get("chg"), _ind_value(r), f"{r['month'][:4]}년 {int(r['month'][5:])}월"
        if r["kind"] == "idx":
            lv = "지수 " + lv
        lines.append(R.chg_row(r["name"], lv, c, f"{_sgn(c, 2 if u2 == '%p' else 1)}{u2}" if c is not None else "", when, cmp_txt,
                              (f" · {r['note']}" if r.get("note") else "") + _release_txt(r)))
    title = f"{U.biz_name(s['sym'])} 업계 {U.BIZ_Q[b['group']]}" if b.get("group") else b["q"]   # `가전 업계 수출은?` (P151)
    return R._state_card(title, state, theme, col, lines, "", tip=tip, fold=True)   # 툴팁 = 뜻 · 판정 기준만(카드 값과 겹치지 않게, 가이드라인 11절)


def biz_money_state(s):
    """업계 수익성 판정 말 — 자료 없으면 None (P172)."""
    xs = [r for r in s.get("fin") or [] if r["unit"] != "조 원"]
    if not xs:
        return None
    d = next((r for r in xs if "이익률" in r["name"]), xs[0]).get("chg")
    return "판단 유보" if d is None else "나아짐" if d >= 0.5 else "나빠짐" if d <= -0.5 else "비슷함"


def card_industry_money(s):
    """업종 회사들의 돈 버는 힘은? — 한국은행 기업경영분석(업종 전체 집계) 이익률. 답 = 1년 전 같은 분기보다 0.5%p 넘게 오르면 나아짐."""
    xs = [r for r in s.get("fin") or [] if r["unit"] != "조 원"]
    if not xs:
        return ""
    r0 = next((r for r in xs if "이익률" in r["name"]), xs[0])
    d = r0.get("chg")
    state = biz_money_state(s)
    theme, col = {"나아짐": ("positive", UP), "나빠짐": ("negative", DOWN)}.get(state, ("neutral", R.MUTED))
    mix = U.biz_mix_note(s["sym"], 1)
    tip = _dk.with_src("설문이 아니라 업종 전체 회사를 모은 실제 집계. 분기 끝 2~3달 뒤에 나온다\n· 나아짐 · 나빠짐 : 작년 같은 분기보다 0.5%p 넘게 바뀔 때", "한국은행 ECOS 기업경영분석")
    lines = [(f"{_dk.josa(r0['name'], '은')} {_qlabel(r0['q'])} {r0['v']:.1f}%" + (f"로 작년 같은 분기보다 {_sgn(d, 1)}%p입니다." if d is not None else "입니다.")
              + (R.small_note(mix.strip()) if mix else ""), "plain")]   # 늘 같은 안내는 툴팁으로
    # 업종 이름은 위 문장에서 한 번만 — 그래프 제목 · 근거 줄은 `매출액 영업이익률` 처럼
    lines += _yoy_chart(f"{_fin_short(s, r0['name'])}, 올해와 작년 같은 분기 (%)", _yoy_groups(r0.get("series") or [], "q", _dk.q_axis, n=8), lambda v: f"{v:.1f}", now="이번 분기", then="작년 같은 분기")
    for r in s.get("fin") or []:   # 산업별 대출(늦게 따라오는 지표)도 여기 — 질문 카드로 따로 두지 않는다
        val = f"{r['v'] / 1e3:,.0f}조 원" if r["unit"] == "조 원" else f"{r['v']:.1f}%"
        lines.append(R.chg_row(_fin_short(s, r["name"]), val, r.get("chg"), f"{_sgn(r['chg'], 1)}{r['chg_unit']}" if r.get("chg") is not None else "",
                              _qlabel(r["q"]), "작년 같은 분기", f" · {r['note']}"))
    return R._state_card(f"{U.biz_name(s['sym'])} 업계 수익성은?",   # `[업계] 업계 수익성은?` (P151, 옛 회사들의 돈 버는 힘은?)
                          state, theme, col, lines, "", tip=tip, fold=True)   # 툴팁 = 뜻 · 판정 기준만


def card_sector_flow(s):
    """업종 자금 — 미국과 같은 규칙 · 한국 업종 ETF."""
    sf = s.get("sector_flow")
    if not sf:
        return ""
    th, col = R.FLOW_THEME.get(sf["state"], ("neutral", R.MUTED))
    return R._state_card(f"{sf['name']} 업계 자금 흐름은?", sf["state"], th, col, _kospi(R.sector_lines(sf, "KOSPI")), "", tip=R.sector_tip("KOSPI"), fold=True, opened=True)   # 탭 첫 강조 카드는 펼침 (P216)


def card_related(s):
    """함께 볼 지표 — 업계 통계는 아니지만 회사의 원가 · 손님 수와 상식적으로 이어지는 지표. 판정 없이 참고, 업계 카드 아래.
    줄마다 1년 전 같은 달과 견준 값(계절 착시를 빼려고). 주가와의 관계는 확인한 것이 아니라고 작은 글씨로."""
    rows = s.get("related") or []
    if not rows:
        return ""
    lines = [("업계 통계는 아니지만 이 회사의 원가나 손님 수와 이어지는 지표입니다.", "plain")]   # 옛 괄호 `주가를 설명한다고 확인한 지표는 아닙니다` 뺌 — 다른 카드는 확인된 것처럼 읽혔다(업계 카드도 주가 검증 지표 아님)
    for r in rows:
        u = "%p" if r["kind"] == "pct" else "%"
        lines.append(R.chg_row(r["name"], ("지수 " if r["kind"] == "idx" else "") + _ind_value(r), r.get("chg"),
                              f"{_sgn(r['chg'], 2 if u == '%p' else 1)}{u}" if r.get("chg") is not None else "",
                              f"{r['month'][:4]}년 {int(r['month'][5:])}월", "작년 같은 달", f" · {r['note']}" + _release_txt(r)))
    return R._state_card("함께 볼 지표", "참고", "neutral", R.MUTED, lines, "", fold=True)


def sec_industry_tab(s):
    out = card_sector_flow(s) + card_industry_mood(s) + card_industry_work(s) + card_industry_money(s) + card_related(s)
    return f'<div data-cards="1" data-grid="cards" style="margin:0 0 8px;">{out}</div>' if out else _dk.muted("이 종목은 업계 자료를 아직 연결하지 않았습니다.")


def range_tip(s):
    nr = s["normal_range"]
    k = abs(nr["z"])
    now = f"· 오늘 {_sgn(s['ret_1d'], 2)}% : 평소 하루 움직임(±{nr['sigma_pct']:.1f}%)의 {k:.1f}배" + (", 평소 범위 안" if k < 2 else ", 평소 범위 밖")
    return "최근 움직임으로 잰 이 종목의 보통 하루 등락 폭. 그 2배를 넘으면 평소 범위 밖으로 본다\n" + now


def _glance(s):
    tc = s.get("tech") or {}
    return {"headline": {"close": s["close"], "ret_1d": s["ret_1d"], "vol_ratio_20d": s.get("vol_ratio"), "range_pct": tc.get("range_pct"), "ret_vs_spy": tc.get("vs_bench")},
            "normal_range": s.get("normal_range")}


LONG_NAME_W = 109   # 가격 줄 이름 칸 = 360px 폰 카드 안쪽의 36% (nvda-report PRICE_ROW_L)
PRICE_INNER_W = 302   # 360px 폰 가격 카드 안쪽 폭 (332 − 테두리 2 − 좌우 14 × 2, P137)
PRICE_BTN_GAP = 12   # 가격 · % 오른쪽 끝 ~ 접기 버튼 = 상태 카드 답 ~ 버튼 (P137)


def price_card(s):
    """가격 카드 — 미국 종목 · 엔비디아와 같은 틀. 머리 = 가격 줄 + 작은 글씨, 펼치면 기간별 수익률 · 1년 범위 · 고점 회복 · 차트 지표."""
    r = s["ret_1d"]
    g = _glance(s)
    pcol = UP if r > 0 else DOWN if r < 0 else "#111"
    tone = R.ROW_UP if r > 0 else R.ROW_DOWN if r < 0 else ""
    bg, bd = ("#FFF7EE", "#FEE6CA") if r > 0 else ("#EFF6FF", "#D6E8FE") if r < 0 else ("#fff", "#E2E8F0")
    # 이름은 늘 같은 크기(19, 미국 · 엔비디아와 같게) — 넘치면 이름 대신 가격 글자를 1px 줄인다 (: "이름이 19 → 17 로 두 단계 줄어든다,
    # 가격은 100만 원대까지 여덟 자리라 가격을 1포인트 줄이면 된다"). 18px 은 행간 32 로 홀짝 맞춤(가격 줄 19/33, 0절).
    price_fs = 19
    for fs in (19, 18):
        price_fs = fs
        if 26 + R._est_w(s["name"], 19) + 8 + R._est_w(won(s["close"]), fs) + 12 + 31 <= PRICE_INNER_W:
            break
    small = "" if price_fs == 19 else f"font-size:{price_fs}px;line-height:32px;"
    close_html = f'<span style="color:{pcol};font-weight:700;white-space:nowrap;{small}">{won(s["close"])}</span>'
    btn = R._fold_btn(_dk.lighten(bg), bd) if r else R.ACC_BTN
    # 한 줄에 들어가면 `가격 ▲ %` 한 줄, 넘치면 가격 위 · 증감 아래 두 줄 — 판단은 브라우저가 한다(그 폰의 글꼴 · 폭 · 그날 값으로).
    # 가격 · 증감 묶음 = 오른쪽 맞춤 flex-wrap: 두 줄이 되면 줄마다 오른쪽 끝이 같다(P135 끝선), 접기 버튼은 묶음 오른쪽(P137 288 · 300~331).
    #
    price = (f'<span style="display:flex;justify-content:flex-end;align-items:center;column-gap:{PRICE_BTN_GAP}px;">'   # 가격 · % 오른쪽 끝 ~ 버튼 12 = 상태 카드 답 ~ 버튼
             f'<span style="display:flex;flex:0 1 auto;min-width:0;flex-wrap:wrap;justify-content:flex-end;align-items:baseline;column-gap:6px;">{close_html} '
             f'<span style="white-space:nowrap;margin-top:{-2 if r else 6}px;">{_dk.emph_tri(R._arrow(r), _dk.PRICE_TRI)}</span></span>{btn}</span>')   # 두 줄일 때 가격 ~ 증감 7px (P136) — 등락 0 인 날은 흰 카드 · 줄 높이 24 라 +6 (P137). 한 줄일 땐 기준선 맞춤이라 영향 없음
    head = R.price_row(R._row("@@", price, tone)).replace("margin:0 0 6px;", "margin:0;", 1)
    head = head.replace(R.PRICE_ROW_L, "flex:0 0 auto;min-width:0;white-space:nowrap;", 1)
    head = head.replace("align-items:center;", "align-items:flex-start;", 1)   # 이름 = 가격과 같은 줄 (P135 — 가운데 맞춤이면 두 줄 사이에 떴다)
    head = head.replace("gap:12px;", "gap:8px;", 1)   # 이름 ~ 가격 8 (P137)   # "@@" 는 ticker_logo 가 배지를 만들지 않는 자리표시 — 한글 이름도 isalnum 이라 "SK" 배지가 붙는다
    head = head.replace("@@", badge(s["sym"]) + _esc(s["name"]), 1)   # 한글 첫 글자 배지 + 종목 이름
    sub = R.glance_sub(g)
    if sub:
        head = head.replace("display:flex;", "display:flex;flex-wrap:wrap;", 1).replace("gap:12px;", "column-gap:12px;row-gap:2px;", 1).replace("gap:8px;", "column-gap:8px;row-gap:2px;", 1)
        k = head.rstrip().rfind("</span>")
        sub_html = sub.replace("S&P 500", "KOSPI")
        # 증감 줄 아래 ~ 작은 글씨 8px (P135). 작은 글씨는 스스로 % 끝선(288)에 맞춰져 있다 — 오른쪽 여백을 더하면 이중으로 들어간다 (P137)
        sub_html = f'<span style="display:block;flex-basis:100%;margin-top:2px;">{sub_html}</span>'
        head = head[:k] + sub_html + head[k:]
    rows = ""   # 가격 범위 (1년) · 기간별 수익률 · 고점 회복 · 차트 정보 보기는 모두 강조 카드 안
    return (f'<div data-cards="1" style="margin:0 0 8px;"><details data-acc="1"><summary style="list-style:none;cursor:pointer;display:block;">{head}</summary>'
            f'{R.price_in(bg, bd, [sec_year_range(s), R.in_card(sec_drawdown(s), join=True), sec_month_range(s), R.in_card(sec_periods(s), white=True), sec_momentum(s), sec_chart_indicators(s)])}{R.rows_after(rows)}</details></div>')


def sec_periods(s):
    ps = s.get("periods") or []
    if not ps:
        return ""
    chart = R._col_chart([(p["label"], [p["stock"], p.get("spy")]) for p in ps[::-1]], [R._sign_bg, lambda v: R._GRAY_BAR], [R._sign_fg, lambda v: NOTE], right=True)   # 1년 → 1주 (P165)
    legend = R._legend_chips([(f"{s['name']} 상승", R._PASTEL_UP), (f"{s['name']} 하락", R._PASTEL_DN), ("KOSPI", R._GRAY_BAR)])
    card = f'<div data-cards="1" style="margin:0 0 8px;"><span style="{R.MULTI}"><span style="display:block;padding:{_dk.CHART_CARD_PAD}px 12px 0;">{_dk.legend_top(chart, legend)}</span></span></div>'
    return R._card_title("기간별 수익률 (%, 배당 포함)") + card   # 툴팁 없음 — 미국 종목과 같게


def year_tip(y):
    pct = y["pct_from_high"]
    where = "1년 최고가 근처" if pct > -0.5 else f"1년 최고가보다 {abs(pct):.1f}% 아래"
    return ("지난 1년 동안 가장 쌌던 값과 가장 비쌌던 값 사이에서 지금 어디쯤인지\n"
            f"· 오늘 {won(y['close'])} : {where}, 범위의 {max(0.0, min(100.0, y['pos_pct'])):.0f}% 지점")


def sec_year_range(s):
    """가격 범위 (1년) — 가격 정보 강조 카드 안, 원화."""
    y = s.get("year_range")
    if not y:
        return ""
    return R.year_range_in(y, won, year_tip(y), (s.get("drawdown") or {}).get("days_since_high"))


def sec_month_range(s):
    """한 달간 변화 범위 — 고점 회복 문장 아래, 옛 오늘 탭 상태 카드 (P150)."""
    bb = s.get("bollinger")
    if not bb or bb.get("lower") is None:
        return ""
    th, col = R.BOLL_THEME.get(bb["state"], ("neutral", R.MUTED))
    return ("white", R.month_range_in(bb, won, "", R.BOLL_STATE_KO.get(bb["state"], "범위 안"), col, top=0))


def sec_drawdown(s):
    """고점 하락 후 가격 회복 — 이 종목과 KOSPI 같은 기간."""
    d = s.get("drawdown")
    if not d:
        return ""
    st, bn = d["stock"]["dd"], d["stock"].get("bench_dd") or {}
    span = R._span_label(d["stock"])
    cols = R.dd_ratio_cols(st, bn)   # 둘 다 회복 기록이 넉넉한 구간만 (R.DD_MIN_REC)
    tail = ""
    if cols:
        vb = "border-left:1px solid #E2E8F0;"
        cell = lambda txt, first=False: (f'<span style="flex:1 1 0;min-width:0;box-sizing:border-box;padding:0 8px;text-align:{"left" if first else "center"};{"" if first else vb}">{txt}</span>')   # noqa: E731
        th = cell(f'<span style="color:{DOWN};font-weight:700;">하락비율</span>', True) + "".join(cell(f'<span style="color:{DOWN};font-weight:700;">−{lv}%</span>') for lv, _, _ in cols)
        r1 = cell(_esc(s["name"]), True) + "".join(cell(f"{a:.0f}%") for _, a, _ in cols)
        r2 = cell("KOSPI", True) + "".join(cell(f"{b:.0f}%") for _, _, b in cols)
        tbl = "".join(f'<span style="display:flex;align-items:stretch;line-height:24px;">{r}</span>' for r in (th, r1, r2))
        title = (f'<span style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin:0 0 4px;">'
                 f'<span style="color:#111;font-weight:700;white-space:nowrap;">회복에 1년 넘게 걸린 비율</span></span>')   # `(약 30년 기간 중)` 은 뺐다 — 기간은 머리 작은 줄에 (2026-10-27 P17 · P24)
        tail = f'<span style="display:block;{R.MULTI_SEP}padding:{PAD}px 12px;font-size:{TINY};color:{NOTE};">{title}{tbl}</span>'
    return R.dd_block(s["name"], st, bn, "KOSPI", span, d["pct_from_high"], "", tail)   # 툴팁 없음 — 머리 문장과 겹침   # 영역 제목 없이 한 덩이 · 구간 막대 (2026-10-27 P24 · P28)


def sec_chart_indicators(s):
    """`지금 가격이 평균보다` 그래프 — `차트 정보 보기` 접기는 없앴다 (P139: 일중 변동폭 · 단기 과열 온도 · 평균선 교차는 `기술지표의 방향은?` 의
    ATR · RSI · 이동평균 크로스와 겹쳐 빼고, 남은 12개월 모멘텀은 기간별 수익률 아래로)."""
    tc = s["tech"]
    # 평균선 대비 = 세로 막대 + KOSPI 같은 값. `KOSPI 대비` 줄은 뺐다 — 밤사이 미국과 연결 그래프의 이 종목 · KOSPI 막대와 같은 값
    return R.ma_chart(tc["ma_rel"], tc.get("bench_ma_rel"), s["name"], "KOSPI", last=True)   # 가격 카드 끝 — 흰 카드 아래 = 좌우 8px (P140)


MOM_GAP = 3   # 모멘텀 순위 카드와 비교 막대 카드 사이 — 한 제목의 그래프 둘로 읽히게


def sec_momentum(s):
    """12개월 모멘텀 — 기간별 수익률 아래 (P139). 그래프 둘: 순위 위치 막대(왼쪽 하위 25% · 오른쪽 상위 25%, 점 = 이 종목, 말풍선 = 값)
    + 세로 막대 셋(이 종목 · 35종목 중앙값 · KOSPI) — 순위와 크기 비교는 뜻이 달라 둘 다. 1년 흐름 · 우리 종목 안 순위라 기술지표 카드(ROC 12일)와 다르다."""
    mom, mr = s.get("mom_12_1"), s.get("mom_rank")
    if mom is None or not mr:   # K18 — 우리 검증에서 유일하게 '다음 달' 과 이어진 가격 신호 (좁은 표본)
        return ""
    rank, total = mr
    tip = ("12개월 전 가격 대비 1개월 전 가격의 변화. 최근 1개월은 단기 되돌림이 섞여 빼는 것이 표준(12-1 모멘텀)\n"
           f"· 오늘 {_sgn(mom, 1)}% : 우리 {total}종목 가운데 {rank}위")   # `기록상` 줄은 뺐다 (2026-11-01 가이드라인 1절 4-2)
    return ("white", R.momentum_in(s["name"], mom, rank, total, s.get("mom_peers_median"), s.get("mom_bench"), "KOSPI", tip))


def _boll_lines(bb):
    """한 달 범위 카드 글 — 엔비디아 bollinger_lines 와 같은 구성, 원화. 검증 통계 줄은 없다."""
    lo, hi, c = bb["lower"], bb["upper"], bb["close"]
    inside = bb["state"] not in R.BOLL_THEME
    x, zone = R._gauge_x(c, lo, hi, max(hi - lo, 1e-9) / 2)
    names = [("하락 범위", R.RANGE_SIDE), (f"한 달 범위 {won(lo)}~{won(hi)}", 100 - 2 * R.RANGE_SIDE), ("상승 범위", R.RANGE_SIDE)]
    gauge = R._zone_gauge(x, zone, names, won(c), f"오늘 종가 {won(c)}, 한 달 범위 {won(lo)}~{won(hi)}", last=inside or bb.get("days", 0) <= 1)   # 아래 `연속` 줄이 없을 때만 카드 끝
    if inside:
        plain = f"최근 한 달 평소 {won(lo)}~{won(hi)}에서 움직였고, 오늘 {won(c)}으로 그 범위 안에 있다."
        where = "범위 안"
    else:
        low = bb["state"] == "하단 도달"
        zone_ko, days = ("하락" if low else "상승"), bb.get("days", 0)
        reach = "도달했다" if days <= 1 else f"{days}일째 머물러 있다"   # `닿` 표현 정리 (2026-11-07)
        plain = f"최근 한 달 평소 {won(lo)}~{won(hi)}에서 움직였는데 오늘 {won(c)}으로 {zone_ko} 범위에 {reach}."
        where = f"{zone_ko} 범위"
    lines = [(plain, "plain"), (gauge, "html")]   # 범위 · 종가 줄은 막대가 보여 주니 뺀다
    if not inside and bb.get("days", 0) > 1:
        lines.append(("row", "연속", f"{bb['days']}일째", f"{where}에 머문 날"))
    return lines


def sec_tech(s):
    """기술지표의 방향은? (옛 제목 기술 지표는 어느 쪽을 가리키나?, P121) — experiments/tech_signals."""
    sig = (s.get("tech") or {}).get("signals")
    if not sig:
        return ""
    import tech_signals
    lines, tip = tech_signals.card(sig, s["name"], UP, DOWN, R.MUTED)
    th, col = tech_signals.theme(sig["net"], UP, DOWN, R.MUTED)   # 상승 빨강 · 하락 파랑의 연한 카드 (P99)
    card = R._state_card("기술지표의 방향은?", sig["word"], th, col, lines, "", tip=tip, fold=True)
    return f'<div data-cards="1" data-grid="cards" style="margin:0 0 8px;">{card}</div>'


def _kospi(x):
    """미국용 문구(S&P 500 · VIX)를 한국 카드에 — 시장 분위기 · 업종 자금 (2026-10-31)."""
    if isinstance(x, str):
        x = x.replace("미국 시장 전체(S&P 500)", "한국 시장 전체(KOSPI)").replace("S&P 500", "KOSPI")
        for a_, b_ in (("KOSPI이", "KOSPI가"), ("KOSPI은", "KOSPI는"), ("KOSPI과", "KOSPI와"), ("KOSPI을", "KOSPI를")):   # 조사 — `S&P 500이` 를 바꾼 자리
            x = x.replace(a_, b_)
        return re.sub(r", VIX가 \d+ 이상이면 불안 국면", "", x)
    if isinstance(x, (list, tuple)):
        return type(x)(_kospi(v) for v in x)
    return x


def sec_regime(s):
    """`한국 증시 분위기는?` — 미국과 같은 규칙 · KOSPI.
    펼치면 첫 문장 아래 KOSPI 봉차트(P215) → 고점 대비 · 200일 평균선 줄."""
    mr = s.get("market_regime")
    if not mr:
        return ""
    th, col = R.REGIME_THEME.get(mr["regime"], ("neutral", R.MUTED))
    lines = _kospi(R.regime_lines(mr))
    if s.get("chart"):
        lines.insert(1, R.index_chart_line(RP.with_ver(f"https://cdn.jsdelivr.net/gh/{CP._repo_slug()}@{IMAGE_BRANCH}/images/{KOSPI_REF}", s.get("day", "")), f"images/{KOSPI_REF}", "KOSPI"))
    card = R._state_card("한국 증시 분위기는?", mr["regime"], th, col, lines, "", fold=True)   # 툴팁 없음 — 근거 줄마다 나누는 법이 있다
    return f'<div data-cards="1" data-grid="cards" style="margin:0 0 8px;">{card}</div>'


def sec_states(s):
    """상태 카드 — 시장 분위기(KOSPI) · 업종 자금(한국 업종 ETF) · 애널리스트 · 방송 의견 · 과열(해당하는 날만). 시장 충격은 VIX 기준이라 두지 않는다."""
    out = ""   # `한국 증시 분위기는?` 은 기술지표 카드 위로 옮겼다
    # `한 달간 변화 범위는?` 상태 카드는 가격 카드 펼침(가격 범위 (1년) 아래)으로 옮겼다
    # `애널리스트 · 방송 의견은?` 은 `의견` 탭으로 옮겼다
    oh = s.get("overheat")
    if oh and oh["active"]:
        out += R._state_card("과열 신호는?", f"{len(oh['active'])}개 조건 해당", "neutral", R.MUTED, R.overheat_lines(oh), "", tip=R.overheat_rule(oh))
    return f'<div data-cards="1" data-grid="cards" style="margin:0 0 8px;">{out}</div>' if out else ""


def related(s=None, links=None):
    """함께 보는 페이지 — links 를 주면 그 목록으로 (한국 증시 리포트가 자기 자신을 빼고 쓴다)."""
    links = list(links) if links else [("한국 증시 리포트", U.REPORT_URL), ("한국 시가총액 상위 10개 종목 주가", U.STOCKS_URL), ("미국 시가총액 상위 10개 종목 주가", U.US_LIST_URL)]
    if s and s["sym"] in U.SAME_CO_US:   # 같은 회사 미국 상장 주식 — 맨 앞
        t, label = U.SAME_CO_US[s["sym"]]
        url = USU.any_page_url(t)
        if url:
            links.insert(0, (f"{label} {t} 주가", url))
    if s:
        for m in (s.get("pairs") or {}).get("moves") or []:
            if m["sym"] in USU.BY_SYM:
                url = USU.NVDA_REPORTS_URL if m["sym"] in USU.REPORT_TYPE else USU.page_url(m["sym"])
                links.append((f"{USU.name(m['sym'])} {m['sym']} 주가 (미국 연관 종목)", url))
    return R.related_buttons(links)   # 전부 나가는 버튼


MAX_NEWS = 8        # `오늘` 탭에 펼쳐 두는 방송 줄, 나머지는 `그 외 n건`
TODAY_HOURS = 24    # 오늘자만 — 미국 종목 페이지와 같다
MOCK_ONLY_OPEN, MOCK_ONLY_CLOSE = "<!--mock-only-->", "<!--/mock-only-->"   # 이 사이는 목업에만 (발행 본문에서 지운다, P155 · P158)
REAL_ONLY_OPEN, REAL_ONLY_CLOSE = "<!--real-only-->", "<!--/real-only-->"   # 이 사이는 발행 본문에만 (목업에서 지운다)
MOCK_NEWS = "<!--mock-news-->"   # 목업 전용 자리 — 발행 본문에서는 지운다 (2026-10-27 P26)
PICKS = []          # 방송에서 나온 종목 의견 (media_feed.picks, 최근 5거래일 PICK_SINCE) — 의견 탭 `방송 의견은?` 카드 (P85 · 11-04 P290)
PICK_DAYS = R.PICK_DAYS
BARS = {}           # 종목별 일봉 (snap["bars"]) — 의견 탭 맨 위 `최근 5거래일 의견과 주가` 종가 선 · 의견 창 (P290). write_all 이 채운다
PICK_SINCE = ""     # 방송 의견 컷 (ISO UTC) = 코스피 일봉 기준 최근 5거래일의 첫날 0시 KST (R.pick_window, P290)
NOW = None          # 페이지를 만드는 시각 (UTC) — write_all 이 정한다. 목업은 RADAR_NOW(ISO)
MEDIA = []          # 방송 이슈 (media_feed.issues — 같은 이슈는 이미 한 줄로) — write_all 이 한 번 읽는다
US_NAMES = {}       # 정식 명단 밖 미국 종목 한글 이름 — 간단 실행(full_kr)이 채운다
CAP_RANK = {}       # {sym: {"cap", "rank"}} — 간단 실행이 남긴 cap_rank.json(정식 실행은 quick-state 에서 읽기만, 2026-11-16). 없으면 순위 없이 금액만
PRELIM = {}         # {종목 코드: 잠정실적} — dart_prelim
BIZ = {}            # {접수번호: 사업 부문 · 수주잔고} — dart_biz, 정식만
DISC = {}           # {종목 코드: [{t, d, u}]} — 최근 7일 DART 공시
MEDIA_WEEK = []     # 최근 7일 방송 이슈 — 뉴스 방향 막대 `최근 7일` (P143)


# ── 한국 기사 공용 저장소 → 종목 페이지 ──
# 뉴스 수집기 사건별 사실(보도 2곳 이상)을 사건의 종목 코드로 그 종목 `오늘` 뉴스에 방송 이슈와 시각 순으로 섞는다.
# 한 줄 = 공용 뉴스 카드(사건 이름 / 첫 사실 / [분야] [방향]  시각 · 보도 n곳), 누르면 사실 줄 팝업(한국 증시 리포트 뉴스 탭과 같은 bundle 팝업).
# 재료 = gh-pages kr-facts.json(kr-facts.yml 09:20 · 18:20) 한 번 받기 — 방문자 요청 0, AI 0. 사흘보다 오래됐거나 못 받으면 방송 이슈만(지금과 같음).
KR_FACTS_URL = "https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/kr-facts.json"
KR_FACTS_STALE_DAYS = 3
KR_FACTS_HOURS = 48   # 종목 상세 페이지엔 48시간 안 사건만
_KR_FACTS = None    # {종목 코드: [사건]} — 처음 쓸 때 한 번 읽는다. 목업 · 시험은 KR_FACTS_FILE(로컬 latest.json 꼴)로


def _kr_facts_by_code():
    global _KR_FACTS
    if _KR_FACTS is not None:
        return _KR_FACTS
    _KR_FACTS = {}
    import json
    try:
        p = os.environ.get("KR_FACTS_FILE")
        if p:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        else:
            import urllib.request
            with urllib.request.urlopen(KR_FACTS_URL, timeout=20) as r:
                d = json.loads(r.read().decode("utf-8"))
        now = (NOW or datetime.datetime.now(datetime.timezone.utc)).astimezone(media_feed.KST).date()
        if not p and (now - datetime.date.fromisoformat(d["day"])).days > KR_FACTS_STALE_DAYS:
            print(f"[kr] 한국 사건별 사실이 오래됨 ({d['day']}) — 종목 페이지에 싣지 않음")
            return _KR_FACTS
        heads = {}
        for h in (it for doc in d.get("headlines") or [] for it in (doc.get("items") or [doc])):   # 문서 → items 두 겹 (news_render.headline_bundles 와 같음)
            if h.get("event") and h.get("url"):
                heads.setdefault(h["event"], []).append(h)
        n = 0
        cut = (NOW or datetime.datetime.now(datetime.timezone.utc)) - datetime.timedelta(hours=KR_FACTS_HOURS)
        for doc in d.get("facts") or []:
            for e in doc.get("events") or []:
                try:
                    at = datetime.datetime.fromisoformat(str(e.get("at") or "").replace("Z", "+00:00"))
                    at = at if at.tzinfo else at.replace(tzinfo=datetime.timezone.utc)
                except ValueError:
                    at = None
                if not p and at and at < cut:
                    continue
                codes = {str(x.get("code") or "") for x in e.get("stocks") or []} - {""}
                for c in codes:
                    _KR_FACTS.setdefault(c, []).append(dict(e, _heads=heads.get(e.get("event"), [])))
                n += 1 if codes else 0
        print(f"[kr] 한국 사건별 사실 {d['day']} — 종목 붙은 사건 {n} · 종목 {len(_KR_FACTS)}")
    except Exception as e:  # noqa: BLE001 — 뉴스의 덤, 페이지를 막지 않는다
        print(f"[kr] 한국 사건별 사실 못 읽음 — 방송 이슈만: {str(e)[:120]}")
    return _KR_FACTS


def _fact_event(e):
    """사건 하나 → 공용 뉴스 카드 한 줄(R._event_html 꼴). 팝업 = 사실 줄(끝에 작은 회색 `- 출처`) + 원문 보기(매체 한 번씩)."""
    facts = e.get("facts") or []
    rows = [{"line": e["event"]}] + [{"line": f.get("line") or f.get("what") or "", "by": f.get("by") or ""} for f in facts]
    # `원문 보기` 없음 — 이어지는 기사가 일부 언론사뿐이라 그곳이 출처처럼 보였다. 근거 = 카드 메타 `보도 n곳`
    at = str(e.get("at") or "")
    return {"area": "Other", "kind": "news", "title": e["event"], "headline": e["event"], "fact": e["event"],
            "detail": (facts[0].get("what") if facts else "") or "", "url": None, "direction": e.get("dir") or "neutral", "emphasis": False,
            "published_at": at if not at or at.endswith("Z") or "+" in at[10:] else at + "Z",
            "source": f'보도 {e.get("sourceCount")}곳', "n_all": 0, "speaker": None, "media": False, "has_fact": False, "rel": 0, "prio": False,
            "issue": e.get("cat"), "related": [], "pop_lines": [], "bundle": rows, "pop_key": "kf:" + e["event"], "fact_post": e.get("post") or ""}   # fact_post = 수집기 facts.post(같은 사건의 Newfact 글 slug)


def sec_facts_only(s):
    """방송 자료를 못 읽은 실행(간단 종목 MEDIA_OK 거짓)용 — 기사 사건만, 방송 방향 막대 · `방송이 없습니다` 안내 없이. 사건이 없으면 "" (구획 숨김)."""
    ev = sorted(_news_mix(s["code"], [_fact_event(e) for e in _kr_facts_by_code().get(str(s["code"]), [])]), key=_when_key, reverse=True)
    return R.sec_events({"events": ev[:MAX_NEWS], "events_overflow": ev[MAX_NEWS:MAX_NEWS + 12]}) if ev else ""


def _nf_post_events(code):
    """이 종목이 관련 정보에 나온 Newfact 글(최근 48시간) → 뉴스 줄.
    줄 모양 = 홈 `오늘의 Newfact` 글 줄(news_render.post_row). 재료 = gh-pages news-posts.json recent — 빌드 때 한 번, 방문자 요청 0."""
    try:
        sys.path.insert(0, os.path.join(_HERE, "..", "news-posts"))
        import news_render as NR
        return [{"published_at": p["published"], "nf_post": p, "nf_html": NR.post_row(p)} for p in NR.recent_posts(KR_FACTS_HOURS, NOW) if str(code) in (p.get("stocks") or [])]
    except Exception as e:  # noqa: BLE001 — 뉴스의 덤
        print(f"[kr] Newfact 글 줄 못 만듦: {str(e)[:120]}")
        return []


def _news_mix(code, ev):
    """Newfact 글 줄 + 나머지 줄. 같은 사건의 사실 줄(수집기 facts.post = 글 slug)은 글 줄만 남긴다 — post 가 없거나 안 맞으면 둘 다(잘못 지우는 것보다 겹쳐 보이는 게 낫다)."""
    posts = _nf_post_events(code)
    slugs = {p["nf_post"].get("slug") for p in posts}
    return posts + [e for e in ev if not (e.get("fact_post") and e["fact_post"] in slugs)]


def _kr_media(e):
    """한국 종목 페이지 방송 줄 = 한국 증시 리포트와 같은 규칙:
    영상 링크(`영상 보기`) · 채널 이름 없이 — 메타 = 시각만, 출처는 팝업 줄 끝 발언자. 방송 곳 수 막대는 그대로."""
    return dict(e, url=None, source="", channel="")


def _no_generic_by(html):
    """진행자 · 앵커 줄에 붙던 `- 방송 의견` 을 뺀다 — 사실 줄은 출처 없이 (리포트와 같은 규칙, 2026-11-25)."""
    return re.sub(r' <span style="[^"]*">- 방송 의견</span>', "", html)


def _when_key(r):
    try:
        t = datetime.datetime.fromisoformat(str(r.get("published_at") or "").replace("Z", "+00:00"))
        return (t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)).timestamp()
    except ValueError:
        return 0.0


def sec_today(s):
    """`오늘` 탭 — 방송 뉴스. 이 종목이 중심인 이슈 + 이 종목 묶음(반도체 · 2차전지 …)의 업종 이슈,
    한국 증시 채널 · 미국 채널 모두. 공용 뉴스 카드(엔비디아 · 미국 종목 페이지와 같은 _event_html): 주제 / 방송 주장 / [영역] [방향] [방송]  시각 · 채널."""
    ev = [_kr_media(media_feed.event(r, _dk.n_channels_of(MEDIA), KR_PRICES)) for r in media_feed.for_kr_page(MEDIA, s["code"])]
    ev += [_fact_event(e) for e in _kr_facts_by_code().get(str(s["code"]), [])]   # 기사 사건
    ev = _news_mix(s["code"], ev)   # Newfact 글 줄 (2026-11-26)
    ev.sort(key=_when_key, reverse=True)   # 방송 · 기사 시각 표기가 달라도(+09:00 · Z) 실제 시각 순
    bars = R.sec_direction_bars({"direction_counts": {"today": media_feed.direction_counts(media_feed.for_kr_page(MEDIA, s["code"])),
                                                      "week": media_feed.direction_counts(media_feed.for_kr_page(MEDIA_WEEK, s["code"]))},
                                 "empty_text": "오늘은 이 종목을 다룬 방송이 없습니다."})   # 엔비디아처럼 오늘 · 최근 7일 방향 막대
    if not ev:
        # 최근 7일 방송이 아예 없으면 뉴스 구획을 숨긴다 · 오늘 0건 안내는 카드의 막대 자리(아이콘 없음)
        return (bars + MOCK_NEWS) if bars else ""   # 목업에서만 샘플 카드로 바뀐다 (P26)
    return _no_generic_by(bars + R.sec_events({"events": ev[:MAX_NEWS], "events_overflow": ev[MAX_NEWS:MAX_NEWS + 12], "brief_events": ev, "brief_key": s["code"], "brief_name": s["name"]}))   # 한 줄 소식 키워드 (2026-11-15)


def mock_news():
    """목업 전용 뉴스 샘플 — 이 종목 방송이 없을 때 최근 한국 채널 방송 4건을 공용 카드로.
    발행 본문에는 들어가지 않는다 (write_all 이 MOCK_NEWS 를 지운다)."""
    ev = [media_feed.event(r, _dk.n_channels_of(MEDIA), KR_PRICES) for r in media_feed.korea(MEDIA, 4)]
    if not ev:
        return ""
    return (f'<div style="margin:12px 0 6px;padding:6px 10px;border:1px dashed #F59E0B;border-radius:6px;font-size:{TINY};line-height:20px;color:#92400E;">'
            f'목업 샘플 — 이 종목 방송이 없어 최근 한국 채널 방송으로 카드 모양만 보여 줍니다 (발행 글에는 없음)</div>'
            + R.sec_events({"events": ev, "events_overflow": []}))


KR_PEER_LABEL = "한국 시총 상위 20개"


def _krw(x):
    """미국 카드 글의 달러 표기를 원화로 — `1,714,995억 달러` → `171.5조 원`, `$72,281.41` → `72,281원`. 카드 판정 · 모양은 그대로."""
    if isinstance(x, str):
        x = re.sub(r"([\d,]+)억 달러", lambda m: eok(float(m.group(1).replace(",", ""))), x)
        x = re.sub(r"\$([\d,]+(?:\.\d+)?)", lambda m: won(float(m.group(1).replace(",", ""))), x)
        return _JOSA_AFTER_WON.sub(lambda m: _dk.josa(m.group(1), m.group(2)), x)   # `달러로` 를 옮긴 `원로` → `원으로` (P69)
    if isinstance(x, (list, tuple)):
        return type(x)(_krw(v) for v in x)
    return x


_JOSA_AFTER_WON = re.compile(r"(\d[\d,.]*(?:조 원|억 원|원))(으로|로|은|는|이|가|을|를)(?=[\s,.]|$)")
_JOSA_NAME = re.compile(r"엔비디아(은|는|이|가|을|를|과|와|으로|로)(?=[\s,.·)]|$)")


def _rename(x, name):
    if isinstance(x, str):
        x = _JOSA_NAME.sub(lambda m: _dk.josa(name, m.group(1)), x)   # `엔비디아는` → `LG화학은` (P69)
        return _krw(x.replace("엔비디아", name).replace("기술주 15개", KR_PEER_LABEL))
    if isinstance(x, (list, tuple)):
        return type(x)(_rename(v, name) for v in x)
    return x


def build_expect(s, extra, group):
    """`실적과 기대` 재료 — 미국 종목과 같은 판정(stock-radar analyze_tabs). 비교 묶음 = 한국 시총 상위 20개."""
    s["expect"] = {}
    s["_fin_rows"] = (extra.get("capex") or {}).get(s["sym"]) or []   # DART 분기 줄(재무상태표 포함) — 잠정실적 · 살림 카드 (2026-11-16)
    s["analysts"] = AT.analysts(s["sym"], extra)   # 애널리스트 등급 · 목표가 — 미국과 같은 칸
    s["_beat"] = (extra.get("beat") or {}).get(s["sym"])   # 발표 때 예상 · 실제 1주당 이익 (collect_kr_extra._beat, 개선 1-14)
    # 돈을 어디에 쓰나 = OpenDART 손익 · 현금흐름 표(collect_kr_fin → extra["capex"], 2026-11-04) — 매출 카드의 이익 줄 · 이익률 그래프도 같은 표에서
    for k, f in (("revenue", AT.card_revenue), ("eps", AT.card_eps), ("capex", lambda sym, extra, group: AT.card_capex(sym, extra))):
        try:
            s["expect"][k] = f(s["sym"], extra, group)
        except Exception as e:  # noqa: BLE001
            print(f"[kr] {s['sym']} {k} 실패: {e}")
            s["expect"][k] = None


def _won(v):
    """원 → `12.3조 원` · 1조 아래는 `1,234억 원` (음수는 −). None 이면 `미수집` — 미국 _bil 과 같은 규칙."""
    if v is None:
        return "미수집"
    s = f"{v / 1e12:,.1f}조 원" if abs(v) >= 1e12 else f"{v / 1e8:,.0f}억 원"
    return s.replace("-", "−")


def _won_chart(vals):
    """돈 카드 선 그래프 눈금 — 값이 2조 넘으면 조 원(소수 한 자리), 아니면 억 원 (삼성전자 영업현금흐름 85조 · 작은 회사 수천억이 한 자로 안 맞는다)."""
    big = max((abs(v) for v in vals), default=0) >= 2e12
    return (1e12, lambda v: f"{v:,.1f}".replace("-", "−"), "조 원") if big else (1e8, lambda v: f"{v:,.0f}".replace("-", "−"), "억 원")


KR_MONEY = {**RP.US_MONEY, "money": _won, "unit": "억 원", "chart": _won_chart, "src": "DART", "form": "분기보고서", "src_note": "회사가 금융감독원 전자공시(DART)에 낸 분기 · 반기 · 사업보고서",
            "stmt": "금융감독원 전자공시(DART)에 낸 현금흐름표", "data": "금융감독원 전자공시(OpenDART)", "partial": "최근 분기 DART 보고서가 아직 없다", "rnd": False}   # 연구개발비는 주요 재무제표 줄이 아니다


def sec_expect(s, open_first=True):
    """`실적과 기대` 탭 — 미국 종목과 같은 질문 카드: 돈을 더 버나(이익 줄 · 이익률 그래프 포함) · 이익 예상 · 돈을 어디에 쓰나(2026-11-04, OpenDART).
    `시장 예상 흔들림은?`(옵션) · `하락에 거는 돈은?`(공매도)은 한국 자료가 없어 뺐다 — 개별 종목 옵션이 없고, 공매도는 Yahoo 에 없으며 한국거래소 자료는 약관 확인 전."""
    ex = s.get("expect") or {}
    out = ""
    spec = (("회사는 돈을 더 벌고 있나?", "revenue", RP.card_revenue), (R.EPS_TITLE, "eps", R.card_eps), ("돈을 어디에 쓰나?", "capex", lambda c: RP.card_capex(c, KR_MONEY)))
    for i, (title, key, fn) in enumerate(spec):
        c = ex.get(key)
        if key == "capex" and not c:   # 은행 · 보험(영업현금흐름만) 도 카드는 두되, 표 자체가 없는 회사는 미국처럼 카드를 안 둔다
            continue
        if c:
            lines, tip = _rename(fn(c), s["name"])
            dart = any(r.get("src") == "dart" for r in s.get("_revenue_rows") or [])
            tip = tip.replace("SEC EDGAR", "금융감독원 전자공시(OpenDART)" if dart else "Yahoo Finance").replace("(억 달러)", "(억 원)")   # 미국 카드의 출처 · 통화 글 → 한국
            state = c["state"]
        else:
            lines, tip, state = [("이번 실행에서 재료를 받지 못했다. 다음 실행에서 다시 받는다.", "plain")], "", "판단 유보"
        theme, col = R.EXPECT_THEME.get(state, ("neutral", R.MUTED))
        lines = list(lines)
        if key == "revenue":
            lines = report_head(s, lines)
        out += R._state_card(title, state, theme, col, lines, "", tip=tip, fold=True, opened=open_first and i == 0)
        if key == "revenue":
            out += report_biz_cards(s) + card_beat(s)   # 미국 순서 = 돈을 더 버나 → 발표 때 예상을 넘었나 → 이익 예상
    out += report_balance_card(s) + card_value(s)   # 주가 수준 = 실적 카드 끝 (미국과 같은 자리)
    return f'<div data-cards="1" data-grid="cards" style="margin:0 0 8px;">{out}</div>'


def report_head(s, lines):
    """`회사는 돈을 더 벌고 있나?` 맨 위 — 분기보고서보다 먼저 나온 잠정실적 숫자, 보고서가 나왔으면 작은 글씨 한 줄."""
    import report_cards as RC
    head, note = RC.prelim_lines(PRELIM.get(s["code"]), s.get("_fin_rows") or [])
    lines = head + lines
    if note:
        R.add_small_note(lines, note)
    return lines


def report_biz_cards(s):
    """정식만 — 어디서 돈을 버나? · 일감은 얼마나 쌓였나? (분기보고서 `매출 및 수주상황`, dart_biz). 읽은 보고서가 없으면 ""."""
    if not BIZ:
        return ""
    import dart_biz
    import report_cards as RC
    biz = dart_biz.series(BIZ, s["code"])
    return RC.segment_card(s["name"], biz) + RC.backlog_card(s["name"], biz, s.get("_fin_rows") or [])


def report_balance_card(s):
    import report_cards as RC
    return RC.balance_card(s["name"], s.get("_fin_rows") or [])


KOSPI_PER = None   # {"month", "v", "series"} — 한국 증시 분위기 재료의 KOSPI PER(한국거래소 월). write_all 이 a["market"]["valuation"]["per"] 로 채운다

BEAT_TIP = ("실적 발표 때 실제 1주당 이익(EPS)이 애널리스트 예상 평균보다 높았는지 낮았는지. 1주당 이익은 회사 순이익을 주식 수로 나눈 값\n"
            "· 나누는 법 : 마지막 발표의 1주당 이익이 예상보다 높으면 예상 넘음, 낮으면 예상 밑돎. 예상과 0.5% 안이면 같음\n"
            "· 예상 : 발표 직전 애널리스트 평균(Yahoo Finance 집계). 한국은 매출 예상을 받을 수 있는 무료 자료가 없어 1주당 이익만 견준다\n"
            "· 참고 : 잠정실적(공시)이 먼저 나와도 1주당 이익은 분기보고서 기준 값으로 견준다")


def card_beat(s):
    """`발표 때 예상을 넘었나?` — 미국 카드(peer_cards.beat_card) 그대로, 원 · 한국 안내 (개선 1-14). 재료가 없으면 카드 없이."""
    b = s.get("_beat")
    if not b:
        return ""
    PC = RP.PC
    PC.init_theme()
    e = {"dates": b.get("dates") or [], "hist": b.get("hist") or [], "finnhub": []}
    log = {s["day"]: {"eps0q": b["est0q"]}} if b.get("est0q") else None
    nxt = ((s.get("calendar_cards") or {}).get("earnings") or {}).get("day")   # 다음 발표일 = `다음 실적 발표는?` 과 같은 일정 (개선 1-17)
    try:
        got = PC.beat_card(s["name"], e, [], s["day"], log, nxt, money=lambda v: won(v), unit="원", bil=_won, rev_note="", tip=BEAT_TIP)
    except Exception as ex:  # noqa: BLE001 — 이 카드만 빠진다
        print(f"[kr] {s['sym']} 발표 때 예상 카드 실패: {ex!r}")
        return ""
    if not got:
        return ""
    state, lines, tip = got
    theme, col = R.EXPECT_THEME.get(state, ("neutral", R.MUTED))
    return R._state_card("발표 때 예상을 넘었나?", state, theme, col, lines, "", tip=tip, fold=True)


VALUE_HI, VALUE_LO = 1.25, 0.8   # KOSPI 전체 PER 의 몇 배를 넘으면 시장보다 높음 · 아래면 낮음 (11-27 A안)


def _ttm(rows, k, upto=None):
    rs = [r for r in rows if upto is None or r["end"] <= upto]
    v = [r.get(k) for r in rs[-4:]]
    return sum(v) if len(v) == 4 and None not in v else None


def value_lines(name, rows, cap, close, bars, kper):
    """`이익에 비해 주가 수준은?` A안 — (state, lines, tip) 또는 None. 비교 = KOSPI 전체 PER(한국거래소 월) · 이 종목 분기 말 PER.
    rows = DART 분기 줄(ni · equity), bars = 일봉(분기 말 종가), kper = {"month", "v", "series"}."""
    if not rows or not cap or not close or not kper:
        return None
    ni, eq = _ttm(rows, "ni"), rows[-1].get("equity")
    kmo = f"{int(kper['month'][5:])}월"
    if not ni or ni <= 0:
        if not eq or eq <= 0:
            return None
        return ("판단 유보", [(f"{_dk.josa(name, '는')} 지난 1년 순이익이 적자라 주가수익비율을 계산하지 않습니다. "
                             f"주가순자산비율(시가총액 ÷ 자본)은 {cap / eq:.1f}배입니다.", "plain"),
                            ("row", "주가순자산비율", f"{cap / eq:.1f}배", "시가총액 ÷ 자본")], "")
    pe = cap / ni
    state = "시장보다 높음" if pe > kper["v"] * VALUE_HI else "시장보다 낮음" if pe < kper["v"] * VALUE_LO else "시장 수준"
    shares = cap / close
    mc = {}
    for b in bars or []:
        if b.get("close"):
            mc[b["day"][:7]] = b["close"]   # 그달 마지막 종가
    kby = {x["month"]: x["v"] for x in kper.get("series") or []}
    hist = []
    for r in rows:
        t = _ttm(rows, "ni", r["end"])
        m = r["end"][:7]
        if t and t > 0 and m in mc and r["end"] < s_day_month(bars):
            hist.append((r["cq"], mc[m] * shares / t, kby.get(m)))
    lines = [(f"{name}의 주가수익비율(시가총액 ÷ 지난 1년 순이익)은 {pe:.1f}배로, {kmo} KOSPI 전체 {kper['v']:.1f}배보다 {'높습니다' if pe > kper['v'] else '낮습니다'}. "
              "높을수록 이익에 비해 주가가 높게 매겨져 있다는 뜻입니다.", "plain")]
    if len(hist) >= 4:
        chart = R.line_chart([_dk.q_axis(q) for q, _, _ in hist], [(name, [v for _, v, _ in hist], R.LINE_THIS, False), ("KOSPI 전체", [k for _, _, k in hist], R.LINE_GRAY, True)],
                             lambda v: f"{v:,.1f}", "배")
        lines.append((f"{_dk.CHART_TITLE_M}분기 말 주가수익비율, {_esc(_dk.josa(name, '와'))} KOSPI 전체</span>{chart}", "html"))
    lines.append(("row", "주가수익비율 (지난 1년)", f"{pe:.1f}배", f"시가총액 {_won(cap)} ÷ 순이익 {_won(ni)}"))
    ks = [x["v"] for x in (kper.get("series") or [])[-12:]]
    lines.append(("row", "KOSPI 전체 주가수익비율", f"{kper['v']:.1f}배", f"{kmo} · 한국거래소 월 자료" + (f" · 12개월 {min(ks):.1f} ~ {max(ks):.1f}배" if ks else "")))
    if eq and eq > 0:
        lines.append(("row", "주가순자산비율", f"{cap / eq:.1f}배", "시가총액 ÷ 자본"))
    if len(hist) >= 8:
        yrs = len(hist) // 4
        below = sum(1 for _, v, _ in hist if v < pe)
        where = f"{yrs}년 중 가장 낮음" if below == 0 else f"{yrs}년 중 가장 높음" if below == len(hist) else f"분기 말 {len(hist)}번 중 지금보다 낮았던 때 {below}번"
        lines.append(("row", f"주가수익비율 {yrs}년 범위", f"{min(v for _, v, _ in hist):.0f} ~ {max(v for _, v, _ in hist):.0f}배", f"지금 {pe:.1f}배 · {where}"))
    tip = ("이익에 비해 주가가 얼마나 높게 매겨져 있는지를 KOSPI 전체와 견준 것. 싸다 · 비싸다를 판정하지 않는다\n"
           f"· 나누는 법 : 이 종목 주가수익비율이 KOSPI 전체의 {VALUE_HI}배를 넘으면 시장보다 높음, {VALUE_LO}배 아래면 시장보다 낮음, 그 사이는 시장 수준\n"
           "· 순이익 : 금융감독원 전자공시(OpenDART) 분기 · 사업보고서, 최근 4분기 합(연결)\n"
           "· 분기 말 값 : 그달 마지막 종가 × 지금 주식 수 ÷ 그때까지 1년 순이익 — 그 사이 주식 수가 바뀌었으면 조금 다르다\n"
           "· 참고 : 이익이 크게 오르내리는 업종은 이익이 꼭대기일 때 배수가 낮게 보인다")
    return state, lines, tip


def s_day_month(bars):
    """분기 말 값은 그달이 다 끝난 분기만 — 마지막 봉의 달(아직 덜 찬 달)은 뺀다."""
    return (bars[-1]["day"][:7] + "-01") if bars else "9999"


def card_value(s):
    """`이익에 비해 주가 수준은?` (개선 1-12, A안)."""
    try:
        got = value_lines(s["name"], s.get("_fin_rows") or [], s.get("cap"), s.get("close"), s.get("_bars") or BARS.get(s["sym"]) or [], KOSPI_PER)
    except Exception as ex:  # noqa: BLE001
        print(f"[kr] {s['sym']} 주가 수준 카드 실패: {ex!r}")
        return ""
    if not got:
        return ""
    state, lines, tip = got
    theme, col = {"시장보다 낮음": ("positive", R.UP), "시장보다 높음": ("negative", R.DOWN)}.get(state, ("neutral", "#111"))   # 숫자와 반대 색 — 미국 카드와 같게
    return R._state_card("이익에 비해 주가 수준은?", state, theme, col, lines, "", tip=tip, fold=True)


def sec_earnings_tab(s):
    """`실적` 탭 — 다음 실적 발표는?(펼침) → 돈을 더 버나 · 이익 예상
    → `주요 일정` 제목 → 미국 연결 종목 일정 · 시장 전체를 흔들 일정 (P197: 실적과 일정을 제목으로 나누고, 카드 밖 전체 일정 목록은 연결 종목 카드 안으로)."""
    # `다음 실적 발표는?` 도 `주요 일정` 제목 아래 첫 카드로 — 탭 첫 카드 = 돈을 더 버나(펼침, P216)
    return (sec_expect(s) + R.group_title("주요 일정") + sec_calendar(s, ("earnings", "peers", "macro"), open_first=False))


def sec_opinions(s):
    """`의견` 탭 — `애널리스트 의견은?` · `방송 의견은?` 강조 카드 둘(접힌 채) + 함께 보기 흰 카드."""
    card = card_picks(s)
    return card or _dk.muted("애널리스트 · 방송 의견이 아직 없습니다.")   # 두 카드 격자 + 함께 보기는 R.opinions_cards 가 감싼다


def man_won(v):
    """목표가 표기 — `48만 원` (원 단위 여섯 자리는 360px 한 줄에 `목표가 평균 · 현재가 대비 ▲ n%` 와 함께 안 들어간다, 2026-10-31)."""
    return f"{v / 1e4:,.0f}만 원"


def _picks(s):
    return [p for p in PICKS if p["market"] == "KR" and p["ticker"].split(".")[0] == s["code"]]


def attach_broker(stocks, path=None):
    """`증권사 목표가 변경은?` 재료 — 증권사 공식 텔레그램 리서치 채널에서 모은 목표가.
    기록 파일이 없으면(수집 전) s["broker"] = None → 카드 없음(예전과 같음). 파일이 있으면 최근 30일 목록(없으면 `없음` 카드, 미국과 같게)."""
    p = path or TG.OUT
    if not os.path.exists(p):
        return
    data = TG.load(p)
    for s in stocks:
        s["broker"] = TG.for_code(s["code"], s.get("close"), data=data)


def card_picks(s):
    """`애널리스트 의견은?` · `방송 의견은?` · 함께 보기 — 미국과 같은 공용 R.opinions_cards. 원화 · 지금 가격 대비."""
    ps = [p for p in PICKS if p["market"] == "KR" and p["ticker"].split(".")[0] == s["code"]]
    closes = [b["close"] for b in (BARS.get(s["sym"]) or [])[-R.PICK_SHOW_DAYS:]]   # 요약 문단 주가 배경 (P296)
    ch = OC.for_stock(OP_STATE, s["sym"], s.get("day"))   # 요약 문단 = 지난 기록일과 달라진 것 (2026-11-27)
    OC.note(OP_STATE, "kr", s["sym"], s["name"], s.get("day"), OC.signal_of(together_items(s)["items"]),
            next((c.get("value") for c in s.get("analysts") or [] if c.get("key") == "pt_mean"), None), ps)   # 오늘 보여 준 값 — main_kr 가 화면 뒤에 저장
    card = lambda ps_: R.opinions_cards(s["name"], s.get("analysts") or [], s.get("close"), ps_, won, lambda: together_items(s), m0=man_won, m2=won, closes=closes,
                                        broker=s.get("broker"), change=ch)   # noqa: E731 — 증권사 목표가(텔레그램, 2026-11-14) — None 이면 카드 없음 — 애널리스트 · 방송 두 카드 + 함께 보기 (P197) · 맨 위 요약 문단 (P295 · P296)
    real = card(ps)
    if s["code"] != MOCK_PICKS_CODE or len(ps) >= 5:
        return real
    # 목업 샘플 — 다른 종목의 최근 의견을 빌려 5건. 발행 본문엔 real 만
    extra = [dict(p, ticker=s["sym"]) for p in sorted((p for p in PICKS if p["market"] == "KR" and p["ticker"].split(".")[0] != s["code"]), key=lambda p: str(p["published_at"]), reverse=True)]
    sample = card((ps + extra)[:5])
    note = (f'<div style="margin:12px 0 6px;padding:6px 10px;border:1px dashed #F59E0B;border-radius:6px;font-size:{TINY};line-height:20px;color:#92400E;">'
            f'목업 샘플 — 다른 종목 의견을 빌려 5건으로 채움 (발행 글에는 실제 {len(ps)}건)</div>')
    return MOCK_ONLY_OPEN + note + sample + MOCK_ONLY_CLOSE + REAL_ONLY_OPEN + real + REAL_ONLY_CLOSE


MOCK_PICKS_CODE = "247540"   # 에코프로비엠 — 방송 의견 5건 샘플 (P158)


EPS_DIR = {"높아지는 중": 1, "낮아지는 중": -1, "그대로": 0}


def together_items(s):
    """`Alpha Scope 데이터로 함께 보기` 줄 — verdict_items 를 SG.ORDER(주가에 가까운 것부터) 순서로."""
    got = verdict_items(s)
    return {"items": [got[k] for k in SG.ORDER if got.get(k)], "news": _week_news(s), "sched": _sched(s)}   # 호재 · 리스크 · 앞둔 일정 (P218)


def _week_news(s):
    """최근 7일 이 종목 방송 이슈 → 전망 카드 재료 (뉴스 · 방송 분위기 줄 · 호재 · 리스크). 한국 종목 뉴스는 방송뿐."""
    import issue_codes   # 방송 분류(RATES_CB · ENERGY_COMMODITY …) → 공용 이슈 코드 (기사와 같은 키워드 이름)
    return [{"issue": issue_codes.FROM_YTB_CATEGORY.get(r.get("category"), r.get("category")), "direction": "uncertain" if r.get("split") else r.get("direction"), "title": r.get("topic"), "url": r.get("url"),
             "published_at": r.get("published_at")} for r in media_feed.for_kr_page(MEDIA_WEEK, s["code"])]


SCHED_DAYS = 30   # 앞둔 일정 = 30일 안 (P218)


def _sched(s):
    """앞둔 일정 — 이 종목 실적 · 가장 가까운 미국 연결 종목 실적 · 가장 가까운 시장 일정, 30일 안만. 줄 = (글, `n일 뒤`, 탭, 카드)."""
    cc, d0 = s.get("calendar_cards") or {}, datetime.date.fromisoformat(s["day"])
    left = lambda d: (datetime.date.fromisoformat(d) - d0).days   # noqa: E731
    out = []
    e = cc.get("earnings")
    if e and not e.get("deadline") and 0 <= e["left"] <= SCHED_DAYS:
        out.append((f"실적 발표 ({R._md_short(e['day'])}{' 무렵' if e.get('est') else ''})", f"{e['left']}일 뒤", "실적", "다음 실적 발표는?", "earn"))   # 다섯째 = 관련 기사 종류 (P265)
    usn = lambda x: USU.name(x) if x in USU.BY_SYM else US_NAMES.get(x, x)   # noqa: E731 — 간단 종목의 연관 미국 종목은 정식 명단 밖일 수 있다(full_kr 가 채움)
    up = [u for u in (cc.get("peers") or {}).get("upcoming_all") or [] if left(u["day"]) <= SCHED_DAYS]
    if up:
        out.append((f"{usn(up[0]['symbol'])} 실적 발표 ({R._md_short(up[0]['day'])})", f"{left(up[0]['day'])}일 뒤", "실적", "미국 연관 종목 일정은?"))
    mu = (cc.get("macro") or {}).get("upcoming") or []
    if mu:
        out.append((f"{_macro_name(mu[0]['kind'], mu[0].get('label', ''))} ({R._md_short(mu[0]['day'])})", f"{left(mu[0]['day'])}일 뒤", "실적", "시장 전체를 흔들 일정은?", mu[0]["kind"]))
    return out


def verdict_items(s):
    """`Alpha Scope 데이터로 함께 보기` 줄 (P142 → P172: 손으로 고른 셋 대신 분류표 signal_groups 로 페이지의 모든 방향 판정).
    순서 = SG.ORDER(주가에 가까운 것부터). 방향 · 기간 꼬리표는 표에서, 판정 말은 각 카드와 같은 helper 에서."""
    ex, tc = s.get("expect") or {}, s.get("tech") or {}
    bn = U.biz_name(s["sym"])
    mr = s.get("mom_rank") or (None, None)
    sig = tc.get("signals")
    work, q = biz_work_state(s)
    got = {
        "momentum": SG.momentum_item(mr[0], mr[1], s["name"]) if s.get("mom_12_1") is not None else None,
        "ma": SG.ma_item(tc.get("ma_rel"), s["name"]),
        "tech": SG.item("tech", sig["word"]) if sig else None,
        "pairs": SG.item("pairs", pairs_state(s)),
        "revenue": SG.item("revenue", (ex.get("revenue") or {}).get("state")),
        "eps": SG.item("eps", (ex.get("eps") or {}).get("state")),
        "bsi": SG.item("bsi", bsi_state(s)[1], biz=bn),
        "biz_work": SG.item("biz_work", work, biz=bn, q=q[:-2]) if work and q else None,   # `메모리 값은?` → 이름 `반도체 업계 메모리 값` · 카드 `반도체 업계 메모리 값은?`
        "biz_money": SG.item("biz_money", biz_money_state(s), biz=bn),
        "sector_flow": SG.item("sector_flow", s["sector_flow"]["state"], sector=s["sector_flow"]["name"]) if s.get("sector_flow") else None,   # 2026-10-31
        "regime": SG.item("regime", s["market_regime"]["regime"], mkt="한국") if s.get("market_regime") else None,
        "news": SG.news_item(_week_news(s)),   # 뉴스 · 방송 분위기 (P218)
        "analysts": SG.item("analysts", (R.analysts_verdict({"status": {"analysts": s.get("analysts") or []}, "headline": {"close": s.get("close")}}) or (None,))[0]),
        "picks": SG.item("picks", R.picks_word(_picks(s))) if _picks(s) else None,
        "broker": SG.item("broker", R.broker_word(s.get("broker") or [])),   # 증권사 목표가 변경 — 미국과 같은 줄 (2026-11-14)
    }
    return got


# ---------------------------------------------------------------- `캘린더` 탭 — 미국 종목 캘린더 탭과 같은 질문 카드 셋.
# 한국 실적일 · 미국과 연결 종목 실적일 = collect_kr_extra(Yahoo), 시장 일정 = 미국 FOMC · 물가 · 고용(엔비디아 리포트 calendar — state/nvda-state) + 국내 옵션 만기(둘째 목요일, 계산).
# 그날 움직임은 이 종목 · KOSPI 의 최근 2년 일봉으로 — 미국 일정은 한국 시간 다음 날 장에 반영되므로 그 다음 거래일.

import statistics  # noqa: E402
import subprocess  # noqa: E402
import cal_cards as CC  # noqa: E402 — 미국 종목과 같은 창(30일) · 다가옴(7일) · 일정 이름

US_MACRO = ("FOMC", "CPI", "NFP", "PCE", "GDP")
KR_OPEX_LABEL = "국내 옵션 만기"


def _abs_rets(bars):
    return {bars[i]["day"]: abs(bars[i]["close"] / bars[i - 1]["close"] - 1) * 100 for i in range(1, len(bars)) if bars[i - 1]["close"]}


def _signed_ret(bars, day):
    i = next((k for k, b in enumerate(bars) if b["day"] == day), None)
    return (bars[i]["close"] / bars[i - 1]["close"] - 1) * 100 if i and bars[i - 1]["close"] else None


def us_calendar():
    """미국 경제 일정 — 엔비디아 리포트가 쌓는 calendar(state/nvda-state JSONL). 없으면 로컬 nvda.db. 둘 다 없으면 []."""
    root = os.path.join(_HERE, "..", "..")
    try:
        out = subprocess.run(["git", "show", "state/nvda-state:experiments/nvda-report/output/state/calendar.jsonl"], capture_output=True, text=True, timeout=30, cwd=root)
        if out.returncode == 0 and out.stdout.strip():
            import json
            return [r for r in (json.loads(x) for x in out.stdout.splitlines() if x.strip()) if r.get("kind") in US_MACRO]
    except Exception as e:  # noqa: BLE001
        print(f"[kr] 미국 일정 git 읽기 실패: {str(e)[:80]}")
    db = os.path.join(_HERE, "..", "nvda-report", "data", "nvda.db")
    if os.path.exists(db):
        import sqlite3
        conn = sqlite3.connect(db)
        try:
            q = f"SELECT day, kind, label FROM calendar WHERE kind IN ({','.join('?' * len(US_MACRO))})"
            return [{"day": r[0], "kind": r[1], "label": r[2]} for r in conn.execute(q, US_MACRO)]
        finally:
            conn.close()
    return []


def kr_opex(start, end):
    """국내 주식 옵션 · 선물 만기 — 매달 둘째 목요일, 휴장이면 그 앞 거래일(공용 장 달력)."""
    import market_calendar as MC   # universe_kr 가 experiments/ 를 sys.path 에 넣는다
    d0, d1 = datetime.date.fromisoformat(start), datetime.date.fromisoformat(end)
    out, y, m = [], d0.year, d0.month
    while (y, m) <= (d1.year, d1.month):
        first = datetime.date(y, m, 1)
        thu = first + datetime.timedelta(days=(3 - first.weekday()) % 7 + 7)
        thu = datetime.date.fromisoformat(MC.on_or_before("kr", thu))
        if d0 <= thu <= d1:
            out.append({"day": thu.isoformat(), "kind": "KR_OPEX", "label": KR_OPEX_LABEL})
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def build_calendar(s, snap, extra, macro_rows):
    """s["calendar_cards"] — earnings · peers(미국과 연결 종목) · macro. 미국 종목 analyze_tabs 와 같은 칸."""
    bars = snap["bars"][s["sym"]]
    days = [b["day"] for b in bars]
    two_y = (datetime.date.fromisoformat(s["day"]) - datetime.timedelta(days=730)).isoformat()
    rets = _abs_rets(bars)
    normal = statistics.median(list(rets.values())[-252:]) if rets else None
    day = s["day"]
    end = (datetime.date.fromisoformat(day) + datetime.timedelta(days=CC.WINDOW)).isoformat()
    end_all = (datetime.date.fromisoformat(day) + datetime.timedelta(days=CC.LIST_DAYS)).isoformat()
    cards = {}
    ev = (extra.get("earnings") or {}).get(s["sym"]) or []
    ynext = next((x["day"] for x in ev if x["day"] > day), None)   # 야후 다음 발표 = 대개 확정실적 · 컨퍼런스콜 날
    nxt, est = collect_kr_earn_dart.next_date(s["code"], ynext, day)   # 잠정실적 공시 = 주가가 움직이는 날 (2026-10-31)
    nxt_day = s["code"] in U.EARN_NEXT_DAY   # 장 마감 뒤 공시 회사 → 다음 거래일에 반영
    past = [d for d in collect_kr_earn_dart.past(s["code"]) if two_y <= d <= day]
    moves = [{"day": d, "ret": _signed_ret(bars, collect_kr_earn_dart.reaction_day(s["code"], days, d))} for d in past]
    moves = [m for m in moves if m["ret"] is not None][-8:]
    dl = False
    if not nxt and past:   # 잠정실적을 안 낸 분기 + 야후 날짜도 없음 → 법정 제출 기한 (2026-11-17, 홈 · 증시 리포트 일정 목록엔 안 넣는다 — next_date 가 None)
        nxt, dl = collect_kr_earn_dart.deadline(day), True
    if nxt:
        cards["earnings"] = {"day": nxt, "est": est, "deadline": dl, "left": (datetime.date.fromisoformat(nxt) - datetime.date.fromisoformat(day)).days, "bars": moves,
                             "next_day": bool(nxt_day), "median": statistics.median(abs(m["ret"]) for m in moves) if moves else None, "normal": normal}
    pairs = (U.PAIRS.get(s["sym"]) or ([], ""))[0]
    if pairs:
        up, up_all, effect = [], [], {}
        for p in pairs:
            evs = ((extra.get("pair_earnings") or {}).get(p)) or []
            up += [{"symbol": p, "day": x["day"]} for x in evs if day < x["day"] <= end]
            up_all += [{"symbol": p, "day": x["day"]} for x in evs if day < x["day"] <= end_all]
            hits = [rets.get(CC._next_trading(days, x["day"])) for x in evs if two_y <= x["day"] < day]   # 미국 장 마감 뒤 발표 → 한국 다음 거래일
            hits = [h for h in hits if h is not None]
            effect[p] = {"median": statistics.median(hits) if hits else None, "n": len(hits)}
        cards["peers"] = {"upcoming": sorted(up, key=lambda x: x["day"]), "upcoming_all": sorted(up_all, key=lambda x: x["day"]), "effect": effect, "normal": normal}
    kb = snap["bars"].get(U.BENCH) or []
    kdays = [b["day"] for b in kb]
    krets = _abs_rets(kb)
    rows = [r for r in macro_rows if two_y <= r["day"] <= end_all] + kr_opex(two_y, end_all)
    meff = {}
    for kind in US_MACRO + ("KR_OPEX",):
        hits = [krets.get(CC._next_trading(kdays, r["day"], same_day=kind == "KR_OPEX")) for r in rows if r["kind"] == kind and r["day"] < day]
        hits = [h for h in hits if h is not None]
        if hits:
            meff[kind] = {"median": statistics.median(hits), "n": len(hits)}
    cards["macro"] = {"upcoming": sorted((r for r in rows if day < r["day"] <= end), key=lambda r: r["day"]), "effect": meff,
                      "normal": statistics.median(list(krets.values())[-252:]) if krets else None,
                      "rows": sorted((r for r in rows if r["day"] > day), key=lambda r: r["day"])}
    s["calendar_cards"] = cards


def _macro_name(k, label=""):
    return KR_OPEX_LABEL if k == "KR_OPEX" else CC.MACRO_KO.get(k, label)


def cal_earn_card(s, c):
    """다음 실적 발표 — 날짜 = DART 잠정실적 공시(지난 것) · 야후 또는 1년 전 같은 분기 + 52주(다음 것, earn_next). 움직임 = 실적이 반영된 날:
    장 마감 뒤 공시 회사(U.EARN_NEXT_DAY)는 다음 거래일, 장 전 · 장중이면 그날."""
    nm = s["name"]
    r = c["median"] / c["normal"] if c.get("median") and c.get("normal") else None
    when = f"{R._md_short(c['day'])} 무렵" if c.get("est") else R._md_short(c["day"])
    if c.get("deadline"):   # 지난해 이 분기엔 잠정실적이 없었다 — 날짜를 지어내지 않고 법정 제출 기한
        first = f"{nm}의 다음 실적은 법정 제출 기한인 {R._md_short(c['day'])}까지 나온다. 지난해 같은 분기에는 잠정실적을 따로 내지 않았다."
    else:
        first = f"{nm}의 다음 실적 발표는 {_dk.josa(when, '로')} {c['left']}일 남았다."
    if r:
        first += f" 지난 {len(c['bars'])}번 실적이 반영된 날 주가는 보통 ±{c['median']:.1f}% 움직여 평소 하루(±{c['normal']:.1f}%)의 약 {r:.1f}배였다."
    lines = [(first + ("" if c.get("deadline") else R.small_note("일정이 변동될 수 있습니다.")), "plain")]   # 법정 기한은 바뀌는 날이 아니다   # 옛 `(Yahoo Finance 일정이라 바뀔 수 있음)` (P70)
    if c["bars"]:
        chart = R._col_chart([(f"{b['day'][2:4]}.{b['day'][5:7]}", [b["ret"]]) for b in c["bars"]], [R._sign_bg], [R._sign_fg], height=130, right=True)   # 최신이 왼쪽
        lines.append((f'{_dk.CHART_TITLE_M}최근 {len(c["bars"])}번 실적이 반영된 날 (%)</span>'   # 옛 `실적 발표 날` — 미국과 같은 이름 (2026-10-31)
                      f'<span style="{R.MULTI}margin:0 {_dk.CHART_CARD_X}px;"><span style="display:block;padding:{_dk.CHART_CARD_PAD}px 12px 4px;">{chart}</span></span>', "html"))
    lines.append(("row", "제출 기한", R._md_short(c["day"]), "정기보고서 법정 기한") if c.get("deadline")
                 else ("row", "발표일", when, "작년 같은 분기 공시일로 어림" if c.get("est") else "회사 발표 일정"))
    if c.get("median"):
        lines.append(("row", "반영된 날 보통", f"±{c['median']:.1f}%", f"지난 {len(c['bars'])}번 중앙값"))
    if c.get("normal"):
        lines.append(("row", "평소 하루", f"±{c['normal']:.1f}%", "최근 1년 중앙값"))
    return lines, "", f"{c['left']}일 남음", c["left"]   # 툴팁 없음 — 문장 `실적이 반영된 날` 과 겹침(보라 카드 규칙은 독자 몫이 아님)


def cal_pair_card(s, c):
    """미국 연결 종목 일정 — 옛 카드 밖 `전체 일정 보기` 범위(LIST_DAYS 60일)까지 카드 안에."""
    nm, up = s["name"], c.get("upcoming_all") or c["upcoming"]
    days = CC.LIST_DAYS
    usn = lambda x: USU.name(x) if x in USU.BY_SYM else US_NAMES.get(x, x)   # noqa: E731 — 간단 종목의 연관 미국 종목은 정식 명단 밖일 수 있다(full_kr 가 채움)
    if not up:
        return [(f"앞으로 {days}일 안에 실적을 발표하는 {nm}의 미국 연관 종목이 없다.", "plain")], "", "없음", None
    syms = [x for x in dict.fromkeys(u["symbol"] for u in up) if c["effect"].get(x, {}).get("median")]
    names = " · ".join(usn(u["symbol"]) + "(" + R._md_short(u["day"]) + ")" for u in up)
    first = f"앞으로 {days}일 안에 {_dk.josa(names, '가')} 실적을 발표한다. {_dk.josa(nm, '와')} 같은 재료로 움직이는 미국 종목이다."
    if syms and c.get("normal"):
        eff = [c["effect"][x]["median"] for x in syms]
        span = f"±{min(eff):.1f}%" if f"{min(eff):.1f}" == f"{max(eff):.1f}" else f"±{min(eff):.1f}~{max(eff):.1f}%"   # 한 곳이면 `±4.2~4.2%` 가 되던 것
        first += f" 최근 2년 이 회사들의 발표 다음 날 {nm} 주가는 보통 {span} 움직였다({nm} 보통 날 ±{c['normal']:.1f}%)."
    lines = [(first, "plain")]
    if syms and c.get("normal"):
        chart = R._chart_card([(usn(x), [c["effect"][x]["median"], c["normal"]]) for x in syms], [lambda v: R._AMBER, R._gray], [R._note_fg, R._note_fg],
                              [(f"미국 연관 회사 발표 다음 날 {nm}", R._AMBER), (f"{nm} 보통 날", R._GRAY_BAR)], fmt=lambda v: f"±{v:.1f}")
        lines.append((f'{_dk.CHART_TITLE_M}발표 다음 날 {_esc(nm)} 움직임 (%)</span>{chart}', "html"))
    for u in up:
        e = c["effect"].get(u["symbol"]) or {}
        lines.append(("row", f"{usn(u['symbol'])} ({u['symbol']})", R._md_short(u["day"]), "미국 연관" + (f" · 다음 날 {nm} 보통 ±{e['median']:.1f}% ({e['n']}번)" if e.get("median") else "")))
    left = (datetime.date.fromisoformat(up[0]["day"]) - datetime.date.fromisoformat(s["day"])).days
    return lines, "", f"{len(up)}곳", left   # 툴팁 없음


def cal_macro_card(s, c):   # 답 `5건` — 옛 `5건 · 30일 안` 이 제목을 두 줄로 밀었다(30일은 문장 · 툴팁에, P163)
    """시장 전체 일정 — 가장 가까운 1~2개만 한 줄로 요약하고, 전체는 한국 증시 리포트 `일정` 탭으로 ( P144: 모든 종목에 같은 공통 정보는
    공통 정보 보는 곳으로). 옛 그래프 · 일정별 줄은 리포트 쪽에 있다."""
    up = c["upcoming"]
    link = R.out_btn("한국 증시 리포트 일정에서 전체 보기", f"{U.latest_report_url()}#tab-{CAL_TAB}")   # 나가는 버튼 (P148)
    if not up:
        return [("앞으로 30일 안에 잡힌 큰 일정이 없다.", "plain"), (link, "html")], "", "없음", None
    near = " · ".join(_macro_name(u["kind"], u.get("label", "")) + "(" + R._md_short(u["day"]) + ")" for u in up[:2])
    first = f"가장 가까운 큰 일정은 {near}이다." + (f" 30일 안에 모두 {len(up)}건이 있다." if len(up) > 2 else "")
    return [(first, "plain"), (link, "html")], "", f"{len(up)}건", None   # 툴팁 없음


CAL_TAB = "일정"   # 한국 증시 리포트 일정 탭 이름 (kr-market-report TAB_CAL) — 테마가 #tab-일정 으로 연다


def sec_calendar(s, keys=("earnings", "peers", "macro"), open_first=True):
    """일정 카드 — 다음 실적 발표는? · 미국 연결 종목 일정은? · 시장 전체를 흔들 일정은?(요약 + 리포트 링크).
    옛 `일정` 탭, 지금은 `실적` 탭 안(sec_earnings_tab, P196) — keys 로 고른 카드만. 카드 밖 `전체 일정 보기` 는 없앴다(P197, 연결 종목 카드 안으로)."""
    cc = s.get("calendar_cards") or {}
    out, first = "", open_first
    for title, key, fn in (("다음 실적 발표는?", "earnings", cal_earn_card), ("미국 연관 종목 일정은?", "peers", cal_pair_card), ("시장 전체를 흔들 일정은?", "macro", cal_macro_card)):   # 일정 탭 질문엔 `일정` (P156)
        c = cc.get(key)
        if key not in keys or not c:
            continue
        lines, tip, state, left = fn(s, c)
        theme, col = R._soon_theme(left)
        out += R._state_card(title, state, theme, col, lines, "", tip=tip, fold=True, opened=first)
        first = False
    return f'<div data-cards="1" data-grid="cards" style="margin:0 0 8px;">{out}</div>' if out else ""


def _ymd(d):
    return f"{d[:4]}년 {int(d[4:6])}월 {int(d[6:8])}일" if len(d or "") == 8 and d.isdigit() else ""


def _info_rows(rows, px=None, lh=22, name_w=68):
    """이름 · 값 줄 묶음(흰 카드) — 구분선 없이, 이름 · 값 모두 14px. 값이 길어(주소 · 영문 이름) 이름 칸은 좁게.
    px · lh = 글자 크기 · 행간 (`함께 움직이는 종목` 은 한 단계 작게 13 · 20, 같은 날 P96)."""
    out = "".join(f'<span style="display:flex;gap:12px;padding:3px 12px;font-size:{px or TINY};line-height:{lh}px;">'
                  f'<span style="flex:0 0 {name_w}px;color:{NOTE};white-space:nowrap;">{_esc(k)}</span>'
                  f'<span style="flex:1 1 auto;min-width:0;color:#111;word-break:keep-all;overflow-wrap:anywhere;">{v}</span></span>' for k, v in rows)
    return f'<div data-cards="1" style="margin:0 0 8px;"><span style="{R.MULTI}padding:{PAD - 3}px 0;display:block;">{out}</span></div>'


_NPS = None


def _nps_row(code):
    """국민연금 지분율 줄 — nps/ 파일을 한 번만 읽는다. 실패해도 기업 탭은 나간다."""
    global _NPS
    try:
        if _NPS is None:
            import nps_holdings
            _NPS = nps_holdings.load(U.CANDIDATES)
        import nps_holdings
        return nps_holdings.row(_NPS.get(code))
    except Exception as e:  # noqa: BLE001
        print(f"[kr] 국민연금 지분율 건너뜀: {e!r}")
        _NPS = {}
        return None


def sec_company(s):
    """`기업 정보` 탭 — 한 줄 소개(직접 쓴 고정 문구, universe_kr.ABOUT) · 기본 정보(OpenDART 기업개황) · 같은 묶음 종목.
    평가 · 전망 · 추천은 없다. DART 칸이 없으면 그 줄만 뺀다."""
    c = s.get("company") or {}
    about = U.ABOUT.get(s["code"], "")
    out = f'<p style="{_dk.TAB_LEAD_GAP}color:#111;line-height:33px;word-break:keep-all;">{_esc(about)}</p>' if about else ""
    url = c.get("hm_url") or ""
    href = url if url.startswith("http") else f"https://{url}" if url else ""
    rows = [("정식 이름", _esc(c.get("corp_name", ""))), ("영문 이름", _esc(c.get("corp_name_eng", ""))), ("대표", _esc(c.get("ceo_nm", ""))),
            ("설립", _esc(_ymd(c.get("est_dt", "")))), ("본사", _esc(re.sub(r"\s+", " ", c.get("adres", "")))),
            ("홈페이지", f'<a href="{_esc(href)}" style="color:inherit;text-decoration:none;" target="_blank" rel="nofollow noopener">{_esc(url)}</a>' if url else ""),
            ("결산", f"{int(c['acc_mt'])}월" if (c.get("acc_mt") or "").isdigit() else ""),
            ("상장", f"{U.market(s['sym'])} · 종목 코드 {s['code']}"),
            ("업종", _esc(" · ".join([U.sector(s["sym"])] + list(U.groups(s["sym"])))))]
    cr = s["cap_rank"] if "cap_rank" in s else CAP_RANK.get(s["sym"], {}).get("rank")   # 순위 = 정식 · 간단 350종목 보통주 안 — 옛 정식 34종목 안 순위는 명단 밖 큰 회사를 빼고 셌다
    if s.get("cap"):
        rows.append(("시가총액", f"한국 {cr}위 ({cap_text(s['cap'])})" if cr else cap_text(s["cap"])))
    nps = _nps_row(s["code"])
    if nps:   # 국민연금 지분율 — 공공데이터 국민연금공단, 이용허락 제한 없음
        val, sub = nps
        rows.append(("국민연금", _esc(val) + (f'<span style="display:block;color:{NOTE};">{_esc(sub)}</span>' if sub else "")))
    out += _info_rows([(k, v) for k, v in rows if v])   # 흰 카드 하나, 제목 · 접기 없이 (P154 — P146 의 접기를 되돌림). 출처(OpenDART)는 공통 푸터
    # `함께 움직이는 종목` 은 오늘 탭 `함께 움직이는 종목은?` 카드로 옮겼다 (P153)
    return out


def _load_disc_caps():
    """정식 실행 — 최근 공시(data/dart_list.json, collect_kr_dart.filings) · 시가총액 순위(data/cap_rank.json, 간단 실행이 quick-state 에 남긴 것). 없으면 그 줄만 빠진다."""
    import collect_kr_dart as KD
    d = os.path.join(_HERE, "data")
    DISC.clear()
    DISC.update(KD.filings_by_code(KD._load(os.path.join(d, "dart_list.json"))))
    CAP_RANK.clear()
    CAP_RANK.update((KD._load(os.path.join(d, "cap_rank.json")) or {}).get("caps") or {})
    PRELIM.clear()
    PRELIM.update(KD._load(os.path.join(d, "dart_prelim.json")) or {})
    BIZ.clear()
    BIZ.update(KD._load(os.path.join(d, "dart_biz.json")) or {})
    print(f"[kr] 최근 공시 {sum(len(v) for v in DISC.values())}건 · 시가총액 순위 {sum(1 for v in CAP_RANK.values() if v.get('rank'))}종목")


def sec_disc(s):
    """`최근 공시는?` — 간단 종목과 같은 카드(daily-report/cards.disclosure_card), 최근 7일 전부 · 5건 펼침. 없으면 ""."""
    if os.path.join(_HERE, "..", "daily-report") not in sys.path:
        sys.path.append(os.path.join(_HERE, "..", "daily-report"))
    import cards as _C
    c = _C.disclosure_card(DISC.get(s["code"]))
    return _C.cards_grid(c) if c else ""


def detail_body(s, a):
    """탭 위 = 요약 · 그래프. `오늘` 탭 = 가격 카드 · 미국과 연결(펼침) · 상태 카드 · 방송 뉴스 (미국 종목 페이지처럼 테마가 첫 카드부터 오늘 탭으로 옮긴다).
    `업종` 탭 = 업종 재료 · 체감 경기 · 경영 분석
."""
    body = (f'<span data-kr-code="{s["code"]}" hidden></span>'   # 제목에 종목 코드를 쓰지 않으므로 테마가 로고(KR_<코드>)를 이 표시로 찾는다 (2026-10-25)
            + _dk.price_stamp(s["day"], "KR") + lead(s) + sec_chart(s)
            + R._section("오늘", R.day_path_chart(s["tech"].get("path"), s["tech"].get("bench_path"), s["name"], "KOSPI") + price_card(s) + sec_regime(s) + sec_tech(s) + sec_pairs(s, a) + sec_states(s), line=False, tab="오늘")   # 기술 지표 카드는 가격 카드 바로 아래 (2026-10-30) · `오늘` 탭 표시를 직접 단다 — 뉴스 구획(최근 7일 0건이면 숨김)에만 기대면 오늘 탭이 사라졌다(2026-11-15 삼성바이오로직스, 간단 종목 full_kr 와 같은 방식)
            + RP.sec_crash(s, media_feed.direction_counts(media_feed.for_kr_page(MEDIA, s["code"])) if MEDIA else None)   # 급락장에서 어땠나? — 코스피가 2% 넘게 내린 날 버틴 종목 (2026-11-04)
            + ((lambda n: _dk.keep_tone(R._section("뉴스", n, tab="오늘")) if n else "")(sec_today(s)))   # 뉴스는 헤드라인체 그대로 · 최근 7일 0건이면 구획 숨김 (2026-11-08)
            + R._section("매수의견", sec_opinions(s), tab="매수의견")   # 애널리스트 · 방송 의견 — 오늘 탭에서 옮김 · 탭 이름 붙여 쓴 `매수의견` (P203)
            + R._section("실적", sec_earnings_tab(s), tab="실적")   # 옛 `일정` 탭을 합침 (P196)
            + R._section("업계상황", sec_industry_tab(s), tab="업계상황")   # 업종 → 업계 상황 (P151) → 붙여 쓴 업계상황
            + R._section("기업", sec_company(s), tab="기업")   # `최근 공시는?` 뺐다 · 기업정보 → 기업 (2026-10-31 P145: 탭은 짧게 — 360px 폰에서 다섯째 탭이 잘렸다)
            + related(s) + list_marker(U.STOCKS_URL))
    html = wrap(body)
    try:   # 페이지 안 비교 종목 이름 → 그 종목 페이지 — 이 종목 데이터 · 연결 짝에 나온 종목만
        extra = list((U.PAIRS.get(s["sym"]) or ([], ""))[0])
        return _dk.link_names(html, _dk.page_stock_names(s, extra, lambda x: U.name(x) if x in U.BY_SYM else USU.name(x) if x in USU.BY_SYM else USU.PEER_KO.get(x)), own=s["sym"])
    except Exception as e:  # noqa: BLE001 — 링크를 못 걸어도 페이지는 그대로
        print(f"::warning::[link] {s.get('sym')} 종목 이름 링크 실패: {e!r}")
        return html


# ---------------------------------------------------------------- 자금 흐름 (목록 페이지 · 홈 한국 시장 흐름 탭의 재료)

def foreign_tip(f):
    k = abs(f["z"]) if f.get("z") is not None else None
    now = f"· 오늘 {_sgn(f['today'], 0)}억 원 : " + (f"평소 하루 순매수 크기의 {k:.1f}배" if k is not None else "") + f", 20일 누적 {_sgn(f['cum20'] / 1e4, 1)}조 원"
    return ("외국인 투자자가 유가증권시장에서 하루에 산 금액에서 판 금액을 뺀 것. 양수면 사는 쪽, 음수면 파는 쪽\n" + now +
            (f"\n· 참고 : 20일 누적은 과거 모든 20일 구간과 견줘 아래에서 {f['cum20_pct_rank']:.0f}% 지점" if f.get("cum20_pct_rank") is not None else ""))


def sec_foreign(m):
    f = (m or {}).get("foreign")
    if not f:
        return ""
    sign_word = "순매수" if f["today"] > 0 else "순매도"
    streak = f"{f['streak']}일 연속 {'순매수' if f['streak_sign'] > 0 else '순매도'}" if f["streak"] > 1 else sign_word
    rows = _row_html("최근" if (m or {}).get("stale") else "오늘", f'<span style="color:{UP if f["today"] > 0 else DOWN};">{_sgn(f["today"], 0)}억</span>', f"{_md(f['day'])} · {streak}", first=True, inline_note=True)   # 지난 자료로 대신한 날은 `최근` (2026-11-09)
    rows += _row_html("20일 누적", f'<span style="color:{UP if f["cum20"] > 0 else DOWN};">{_sgn(f["cum20"] / 1e4, 1)}조</span>',
                        f"과거 20일 구간 중 아래에서 {f['cum20_pct_rank']:.0f}% 지점" if f.get("cum20_pct_rank") is not None else "", inline_note=False)
    rows += _row_html("올해 누적", f'<span style="color:{UP if f["ytd"] > 0 else DOWN};">{_sgn(f["ytd"] / 1e4, 1)}조</span>', f"{f['day'][:4]}년", inline_note=True)
    if f.get("kosdaq_today") is not None:
        rows += _row_html("코스닥 오늘", f'<span style="color:{UP if f["kosdaq_today"] > 0 else DOWN};">{_sgn(f["kosdaq_today"], 0)}억</span>', "", inline_note=True)
    ser = f["series"][-FLOW_CHART_N:]
    chart = R._col_chart([(str(int(x["day"][8:])), [x["v"] / 1e4]) for x in ser], [R._sign_bg], [R._sign_fg], height=130, fmt=lambda v: f"{v:+.1f}".replace("-", "−"), right=True)   # 라벨 = 일(日)만 — 폰에서 "10.13" 은 두 줄로 끊긴다
    rows += (f'<span style="display:block;{R.MULTI_SEP}padding:{PAD}px 12px 0;">{_dk.CHART_TITLE}최근 {len(ser)}거래일 외국인 순매수 (조 원) <span style="font-size:{_dk.MICRO};font-weight:400;color:{NOTE};">{_month_span(ser)}</span></span>'
             f'<span style="display:block;height:6px;"></span>{chart}</span>')
    return R._card_title("외국인은 사고 있나?", _dk.with_src(foreign_tip(f), SRC)) + f'<div data-cards="1" style="margin:0 0 8px;"><span style="{R.MULTI}">{rows}</span></div>'


def _month_span(ser):
    """막대 라벨이 일(日)만일 때 제목 옆에 `10월 1일~23일` 처럼 기간을 적는다."""
    a, b = ser[0]["day"], ser[-1]["day"]
    return f"{int(a[5:7])}월 {int(a[8:])}일~" + (f"{int(b[8:])}일" if a[:7] == b[:7] else f"{int(b[5:7])}월 {int(b[8:])}일")


FLOW_CHART_N = 15


WHO_NAMES = ("외국인", "기관", "개인")
WHO_COLORS = _dk.CHART_SERIES   # 주황 · 청록 · 연보라 — 여러 계열 색 (2026-11-05 M75, 옛 청회색 · 연회색은 비교 회색과 헷갈림)   # 주황 · 청회색 · 연회색 — 증감 색 · 비교 회색(#CBD5E1)과 다른 고정 색 (M50)


def share_sentence(sh):
    """`9월에 사고판 돈 854조 원 가운데 개인 31% · 외국인 36% · 기관 27%였습니다. 8월보다 개인 · 외국인 · 기관 모두 낮아졌습니다(−1 · −2 · −1%p).`."""
    ser = sh.get("series") or []
    if not ser:
        return ""
    L = ser[-1]
    mo = int(L["month"][5:])
    out = f"{mo}월에 사고판 돈 {sh['last']['total']:,.0f}조 원 가운데 개인 {L['indiv']:.0f}% · 외국인 {L['foreign']:.0f}% · 기관 {L['inst']:.0f}%였습니다."
    if len(ser) >= 2:
        P = ser[-2]
        pm = int(P["month"][5:])
        d = {k: round(L[k]) - round(P[k]) for k in ("indiv", "foreign", "inst")}
        names = {"indiv": "개인", "foreign": "외국인", "inst": "기관"}
        up = [names[k] for k in d if d[k] > 0]
        dn = [names[k] for k in d if d[k] < 0]
        same = [names[k] for k in d if d[k] == 0]
        bits = []
        if up:
            bits.append(" · ".join(up) + "은 높아지고")
        if dn:
            bits.append(" · ".join(dn) + "은 낮아졌")
        if same:
            bits.append(" · ".join(same) + "은 그대로")
        chg = " · ".join(f"{names[k]} {'+' if d[k] > 0 else '−' if d[k] < 0 else ''}{abs(d[k])}%p" for k in ("indiv", "foreign", "inst"))
        out += f" {pm}월보다 " + ", ".join(bits).replace("낮아졌,", "낮아졌고,") + ("습니다" if bits and bits[-1].endswith("낮아졌") else "입니다") + f"({chg})."
    out += f" 개인 비중은 12개월 {sh['indiv_lo12']:.0f}~{sh['indiv_hi12']:.0f}%였고, 높아지면 과열로 읽히곤 합니다."
    return out


def sec_investors(m):
    inv = (m or {}).get("investor_m")
    if not inv or not inv.get("foreign"):
        return ""
    months = [x["month"] for x in inv["foreign"]][-6:]
    def _v(k, mo):
        for x in inv.get(k) or []:
            if x["month"] == mo:
                return x["v"] / 1e6   # 백만원 → 조원
        return None
    # 세 주체는 고정 색
    groups = [(mo[2:].replace("-", "."), [_v("foreign", mo), _v("inst", mo), _v("indiv", mo)]) for mo in months]   # 최신 오른쪽 (2026-10-31, 옛 P79)
    chart = R._col_chart(groups, [lambda v, c=c: c for c in WHO_COLORS], [R._sign_fg, R._sign_fg, R._sign_fg], height=150,   # c=c — 늦은 바인딩으로 세 막대가 모두 마지막 색이던 버그 (2026-11-05 M66)
   # 순매수 숫자는 모두 증감 색 (M6)
                         fmt=lambda v: f"{v:+.0f}".replace("-", "−"), right=True)
    legend = R._legend_chips(list(zip(WHO_NAMES, WHO_COLORS)))
    last = months[-1]
    rows = "".join(_row_html(n, f'<span style="color:{UP if (_v(k, last) or 0) > 0 else DOWN};">{_sgn(_v(k, last) or 0, 1)}조</span>', f"{last[:4]}년 {int(last[5:])}월 순매수", first=i == 0, inline_note=True)
                   for i, (n, k) in enumerate((("외국인", "foreign"), ("기관", "inst"), ("개인", "indiv"))))
    sh = (m or {}).get("investor_share")
    if sh:
        L = sh["last"]
        # 날짜는 위 줄처럼 괄호 안에 짧게, 설명(사고판 돈 · 12개월 범위 · 과열)은 카드 문장으로
        rows += _row_html("거래 비중", f'<span style="color:#111;">개인 {L["indiv"]:.0f}%</span><br><span style="font-size:{TINY};line-height:20px;font-weight:400;color:{NOTE};">외국인 {L["foreign"]:.0f}% · 기관 {L["inst"]:.0f}%</span>',
                            f"{L['month'][:4]}년 {int(L['month'][5:])}월", inline_note=True)
        ser = sh["series"][-12:]   # 선 그래프 12개월 — 비중이 오르내리는 흐름
        tc = _dk.trend_card("", [x["month"][2:].replace("-", ".") for x in ser],   # 달마다 이름 · 점 — 넘겨 보기
                            [(nm, [x[k] for x in ser], c, "solid") for nm, k, c in zip(WHO_NAMES, ("foreign", "inst", "indiv"), WHO_COLORS)], lambda v: f"{v:.0f}%", height=130, bare=True)   # 흰 카드 껍데기는 이 카드의 그래프 덩어리가 대신
        rows += (f'<span style="display:block;{R.MULTI_SEP}padding:{PAD}px 12px 0;">{_dk.CHART_TITLE}최근 {len(ser)}개월 거래 비중 (%) — 그달 사고판 돈 중 각자의 몫</span>'
                 f'{tc}</span>')
    tip = ("한 달 동안 외국인 · 기관 · 개인이 각각 산 금액에서 판 금액을 뺀 것(유가증권 + 코스닥), 그리고 전체 거래에서 각자가 차지한 비중. 월별 자료라 지난달까지\n"
           f"· {last[:4]}년 {int(last[5:])}월 : 외국인 {_sgn(_v('foreign', last) or 0, 1)}조 · 기관 {_sgn(_v('inst', last) or 0, 1)}조 · 개인 {_sgn(_v('indiv', last) or 0, 1)}조")
    card = f'<div data-cards="1" style="margin:0 0 8px;"><span style="{R.MULTI}">{rows}<span style="display:block;{R.MULTI_SEP}padding:{_dk.CHART_CARD_PAD}px 12px 0;">{_dk.CHART_TITLE}최근 {len(months)}개월 순매수 (조 원)</span><span style="display:block;height:6px;"></span>{_dk.legend_top(chart, legend)}</span></span></div>'   # 제목 없던 그래프에 ※ 제목 (2026-10-26)
    return R._card_title("기관 · 개인은?", _dk.with_src(tip, SRC)) + card


def sec_funds(m):
    fm = (m or {}).get("funds_m")
    if not fm:
        return ""
    names = (("credit_loan", "신용융자 잔고", "빚내서 산 주식 — 많을수록 급락 때 반대매매 압력"),
             ("margin_unpaid", "위탁매매 미수금", "결제 못 한 외상 — 이틀 뒤 반대매매 대상"),
             ("deposits", "투자자 예탁금", "증권 계좌에 대기 중인 돈"))
    rows = ""
    for i, (k, n, note) in enumerate(names):
        x = fm.get(k)
        if not x:
            continue
        v, pv = x["last"]["v"], (x["prev"] or {}).get("v")
        chg = f" · 전달 대비 {_sgn((v / pv - 1) * 100, 1)}%" if pv else ""
        pos = (v - x["lo12"]) / (x["hi12"] - x["lo12"]) * 100 if x["hi12"] > x["lo12"] else 50
        rows += _row_html(n, f"{v / 1e12:.1f}조", f"{x['last']['month'][:4]}년 {int(x['last']['month'][5:])}월{chg} · 12개월 범위의 {pos:.0f}% 지점 · {note}", first=i == 0)
    c = fm.get("credit_loan") or {}
    tip = ("빚투 · 대기 자금 — 신용융자가 12개월 범위의 위쪽이면 급락 때 강제 매도가 커질 수 있는 상태, 예탁금이 늘면 살 돈이 쌓인 상태. 월별 자료라 지난달까지\n"
           + (f"· 신용융자 {c['last']['month'][:4]}년 {int(c['last']['month'][5:])}월 : {c['last']['v'] / 1e12:.1f}조 원 (12개월 {c['lo12'] / 1e12:.1f}~{c['hi12'] / 1e12:.1f}조)" if c else ""))
    return R._card_title("빚투 · 대기 자금은?", _dk.with_src(tip, SRC)) + f'<div data-cards="1" style="margin:0 0 8px;"><span style="{R.MULTI}">{rows}</span></div>'




def _rate_row(name, x, note, first=False):
    if not x:
        return ""
    chg = f" · 20일 {_sgn(x['chg_n'] * 100, 0)}bp" if x.get("chg_n") is not None else ""
    d1 = f"{_sgn(x['chg_1d'] * 100, 0)}bp" if x.get("chg_1d") is not None else ""
    right = f'<span style="color:#111;">{x["v"]:.2f}%</span>' + (f'<br><span style="font-size:{TINY};font-weight:400;color:{UP if x["chg_1d"] > 0 else DOWN if x["chg_1d"] < 0 else NOTE};">{d1}</span>' if d1 else "")
    return _row_html(name, right, f"{note}{chg} · 1년 {x['lo_1y']:.2f}~{x['hi_1y']:.2f}%", first=first)


def sec_rates_fx(m):
    """금리 · 환율 — 국고채 3년 · 10년 · 회사채 AA- · BBB- · 기준금리, 원/달러 · 원/엔 · 원/위안 (ECOS 일별)."""
    rt, fx = (m or {}).get("rates") or {}, (m or {}).get("fx") or {}
    if not rt and not fx:
        return ""
    rows = ""
    first = True
    for k, n, note in (("base_rate", "한국은행 기준금리", "정책 금리"), ("ktb3", "국고채 3년", "단기 시장금리의 기준"), ("ktb10", "국고채 10년", "장기 금리 · 성장주 할인율"),
                       ("corp_aa", "회사채 AA−", "우량 기업 조달 금리"), ("corp_bbb", "회사채 BBB−", "낮은 등급 기업 조달 금리")):
        r = _rate_row(n, rt.get(k), note, first=first)
        if r:
            rows += r
            first = False
    for k, n, note in (("usdkrw", "원/달러", "매매기준율 · 오르면 원화 약세"), ("jpykrw100", "원/100엔", "매매기준율"), ("cnykrw", "원/위안", "매매기준율")):
        x = fx.get(k)
        if not x:
            continue
        d1 = x.get("chg_1d")
        right = f'<span style="color:#111;">{x["v"]:,.1f}원</span>' + (f'<br><span style="font-size:{TINY};font-weight:400;color:{UP if d1 > 0 else DOWN if d1 < 0 else NOTE};">{_sgn(d1, 1)}원</span>' if d1 is not None else "")
        chg = f" · 20일 {_sgn(x['chg_n'], 1)}원" if x.get("chg_n") is not None else ""
        rows += _row_html(n, right, f"{note}{chg} · 1년 {x['lo_1y']:,.0f}~{x['hi_1y']:,.0f}원", first=first)
        first = False
    k3, usd = rt.get("ktb3"), fx.get("usdkrw")
    tip = ("금리가 오르면 빚투 비용과 성장주 할인율이 오르고, 원/달러가 오르면(원화 약세) 외국인은 환차손을 피해 팔기 쉽다. 외국인 수급과 같이 보는 배경 숫자\n"
           + (f"· 오늘 국고채 3년 {k3['v']:.2f}% ({_sgn(k3['chg_1d'] * 100, 0)}bp)" if k3 and k3.get("chg_1d") is not None else "")
           + (f" · 원/달러 {usd['v']:,.1f}원 ({_sgn(usd['chg_1d'], 1)}원)" if usd and usd.get("chg_1d") is not None else ""))
    return R._card_title("금리 · 환율은?", _dk.with_src(tip, "한국은행 ECOS (자료: 한국은행 · 서울외국환중개)")) + f'<div data-cards="1" style="margin:0 0 8px;"><span style="{R.MULTI}">{rows}</span></div>'


def sec_heat(m):
    """시장 열기 — 거래대금(오늘 vs 20일 평균) · 거래량 · 뉴스심리지수."""
    h, n = (m or {}).get("heat"), (m or {}).get("news")
    if not h and not n:
        return ""
    rows, first = "", True
    if h:
        tr = h.get("turnover_ratio")
        how = "평소보다 많이" if tr and tr >= 1.5 else "평소보다 적게" if tr and tr < 0.7 else "평소와 비슷하게"
        rows += _row_html("유가증권 거래대금", f'<span style="color:#111;">{eok(h["turnover"])}</span>' + (f'<br><span style="font-size:{TINY};line-height:20px;font-weight:400;color:{NOTE};">20일 평균의 {tr:.1f}배</span>' if tr else ""),
                            f"{_md(h['day'])} · {how} 거래됐다 · 1년 중 아래에서 {h['pct_rank_1y']:.0f}% 지점", first=True)
        first = False
        if h.get("volume"):
            rows += _row_html("유가증권 거래량", f'<span style="color:#111;">{h["volume"] / 1e4:,.1f}억 주</span>', "", inline_note=True)
        if h.get("kosdaq_turnover"):
            rows += _row_html("코스닥 거래대금", f'<span style="color:#111;">{eok(h["kosdaq_turnover"])}</span>',
                                f"거래량 {h['kosdaq_volume'] / 1e4:,.1f}억 주" if h.get("kosdaq_volume") else "", inline_note=True)
        mc = (m or {}).get("mcap")
        if mc:
            d1 = mc.get("chg_1d")
            rows += _row_html("유가증권 시가총액", f'<span style="color:#111;">{mc["v"] / 1e4:,.0f}조 원</span>' + (f'<br><span style="font-size:{TINY};font-weight:400;color:{UP if d1 > 0 else DOWN if d1 < 0 else NOTE};">{_sgn(d1, 2)}%</span>' if d1 is not None else ""),
                                f"시장 전체 크기 · 1년 {mc['lo_1y'] / 1e4:,.0f}~{mc['hi_1y'] / 1e4:,.0f}조의 위에서 {100 - mc['pct_rank_1y']:.0f}% 지점")
        ser = h["series"][-FLOW_CHART_N:]
        chart = R._col_chart([(str(int(x["day"][8:])), [x["v"] / 1e4]) for x in ser], [lambda v: "#CBD5E1"], [lambda v: NOTE], height=120, fmt=lambda v: f"{v:.1f}", right=True)
        rows += (f'<span style="display:block;{R.MULTI_SEP}padding:{PAD}px 12px 0;">{_dk.CHART_TITLE}최근 {len(ser)}거래일 거래대금 (조 원) <span style="font-size:{_dk.MICRO};font-weight:400;color:{NOTE};">{_month_span(ser)}</span></span>'
                 f'<span style="display:block;height:6px;"></span>{chart}</span>')
    if n:
        d = n["v"] - n["avg_1y"]
        rows += _row_html("뉴스심리지수", f'<span style="color:{UP if d > 0 else DOWN};">{n["v"]:.1f}</span>' + f'<br><span style="font-size:{TINY};line-height:20px;font-weight:400;color:{NOTE};">20일 평균 {n["avg20"]:.1f}</span>',
                            f"{_md(n['day'])} · 100 위면 긍정 기사가 많음 · 1년 평균 {n['avg_1y']:.1f} · 1년 중 아래에서 {n['pct_rank_1y']:.0f}% 지점 · 한국은행 실험적 통계, 약 1주 늦게 나옴", first=first)
    tip = ("돈이 얼마나 활발히 오가는지(거래대금)와 경제 뉴스의 분위기(뉴스심리지수 — 한국은행이 경제 기사 문장을 긍정 · 부정으로 나눠 지수화, 100이 기준). 급등 · 급락 날은 거래대금이 평소의 1.5배를 넘곤 한다\n"
           + (f"· 오늘 거래대금 {eok(h['turnover'])} : 20일 평균의 {h['turnover_ratio']:.1f}배" if h and h.get("turnover_ratio") else "")
           + (f"\n· 뉴스심리 {n['v']:.1f} ({_md(n['day'])}) : 1년 평균 {n['avg_1y']:.1f}" if n else ""))
    return R._card_title("시장은 얼마나 뜨겁나?", _dk.with_src(tip, SRC)) + f'<div data-cards="1" style="margin:0 0 8px;"><span style="{R.MULTI}">{rows}</span></div>'


def sec_valuation(m):
    """KOSPI 는 비싼가 — PER · 배당수익률 · 회전율 (월, 한국거래소 자료)."""
    v = (m or {}).get("valuation")
    if not v or not v.get("per"):
        return ""
    def _pos(x):
        return (x["v"] - x["lo12"]) / (x["hi12"] - x["lo12"]) * 100 if x["hi12"] > x["lo12"] else 50
    rows = ""
    per, dy, tr = v["per"], v.get("div_yield"), v.get("turnover_ratio")
    mo = f"{per['month'][:4]}년 {int(per['month'][5:])}월"
    rows += _row_html("KOSPI 주가이익비율 (PER)", f'<span style="color:#111;">{per["v"]:.1f}배</span>', f"{mo} · 12개월 {per['lo12']:.1f}~{per['hi12']:.1f}배의 {_pos(per):.0f}% 지점 · 전체 기간 평균 {per['avg_all']:.1f}배", first=True)
    if dy:
        rows += _row_html("KOSPI 배당수익률", f'<span style="color:#111;">{dy["v"]:.2f}%</span>', f"12개월 {dy['lo12']:.2f}~{dy['hi12']:.2f}% · 전체 기간 평균 {dy['avg_all']:.2f}%")
    if tr:
        rows += _row_html("상장주식 회전율", f'<span style="color:#111;">{tr["v"]:.1f}%</span>', f"한 달 동안 손바뀜 비율 · 12개월 {tr['lo12']:.1f}~{tr['hi12']:.1f}%")
    yg = v.get("yield_gap")
    if yg:   # K29 — 값만
        rows += _row_html("일드갭 (배당수익률 − 국고채 3년)", f'<span style="color:{UP if yg["v"] > 0 else DOWN};">{_sgn(yg["v"], 2)}%p</span>',
                            f"국고채 3년 {yg['ktb3']:.2f}% · 양수면 배당이 채권 이자보다 높다")
    ser = per["series"][-12:]
    chart = R._col_chart([(x["month"][2:].replace("-", "."), [x["v"]]) for x in ser], [lambda v: "#CBD5E1"], [lambda v: NOTE], height=120, fmt=lambda v: f"{v:.1f}", right=True)
    rows += (f'<span style="display:block;{R.MULTI_SEP}padding:{PAD}px 12px 0;">{_dk.CHART_TITLE}최근 12개월 KOSPI PER (배)</span>'
             f'<span style="display:block;height:6px;"></span>{chart}</span>')
    tip = ("시장 전체가 이익에 견줘 얼마나 비싼지(PER, 높을수록 비쌈)와 배당으로 돌려주는 비율. 월별 자료라 지난달까지\n"
           f"· {mo} PER {per['v']:.1f}배 : 12개월 범위의 {_pos(per):.0f}% 지점" + (f" · 배당수익률 {dy['v']:.2f}%" if dy else ""))
    return R._card_title("KOSPI는 비싼가?", _dk.with_src(tip, SRC)) + f'<div data-cards="1" style="margin:0 0 8px;"><span style="{R.MULTI}">{rows}</span></div>'


def sec_derivatives(m):
    """파생 시장 분위기 — 월별 풋/콜 거래량 비율 · 선물 · 옵션 일평균 거래대금 (ECOS 는 월별만. 일별 풋콜비율은 한국거래소 유료)."""
    d = (m or {}).get("derivatives")
    if not d:
        return ""
    mo = f"{d['month'][:4]}년 {int(d['month'][5:])}월"
    pc = d["put_call"]
    rows = _row_html("풋/콜 거래량 비율", f'<span style="color:{UP if pc > 1 else "#111"};">{pc:.2f}</span>', f"{mo} · 1 넘으면 풋(하락 대비)이 더 많이 거래됨 · 12개월 {d['pc_lo12']:.2f}~{d['pc_hi12']:.2f}", first=True)
    fa, oa = d.get("fut_amt_avg"), d.get("opt_amt_avg")
    if fa:
        rows += _row_html("주가지수선물 하루 거래금액", f'<span style="color:#111;">{fa["v"] / 1e6:.1f}조</span>', f"{mo} 일평균 · 12개월 {fa['lo12'] / 1e6:.1f}~{fa['hi12'] / 1e6:.1f}조")
    if oa:
        rows += _row_html("주가지수옵션 하루 거래대금", f'<span style="color:#111;">{oa["v"] / 1e6:.2f}조</span>', f"{mo} 일평균 · 12개월 {oa['lo12'] / 1e6:.2f}~{oa['hi12'] / 1e6:.2f}조")
    ser = d["pc_series"]
    chart = R._col_chart([(x["month"][2:].replace("-", "."), [x["v"]]) for x in ser], [lambda v: "#ED8E87" if v > 1 else "#CBD5E1"], [lambda v: NOTE], height=120, fmt=lambda v: f"{v:.2f}", right=True)
    rows += (f'<span style="display:block;{R.MULTI_SEP}padding:{PAD}px 12px 0;">{_dk.CHART_TITLE}최근 12개월 풋/콜 거래량 비율</span>'
             f'<span style="display:block;height:6px;"></span>{chart}</span>')
    tip = ("선물 · 옵션 시장의 분위기. 풋옵션(내릴 때 이익)이 콜옵션보다 많이 거래되면 하락에 대비하는 투자자가 많다는 뜻. 월별 자료라 지난달까지 — 일별 풋콜비율은 거래소 유료 자료라 두지 않는다\n"
           f"· {mo} 풋/콜 {pc:.2f} : 12개월 {d['pc_lo12']:.2f}~{d['pc_hi12']:.2f}")
    return R._card_title("파생 시장 분위기는?", _dk.with_src(tip, SRC)) + f'<div data-cards="1" style="margin:0 0 8px;"><span style="{R.MULTI}">{rows}</span></div>'


MACRO_ROWS = [   # (키, 이름, 표기, 해석 방향: +1 높을수록 좋음 · −1 낮을수록 좋음 · 0 중립, 한 줄 설명)
    ("cpi", "소비자물가", "yoy", -1, "전년 동월 대비 · 높으면 금리 인하가 늦어진다"),
    ("ppi", "생산자물가", "yoy", -1, "전년 동월 대비 · 기업 원가 압력"),
    ("exports", "수출", "yoy", +1, "전년 동월 대비 · 한국 기업 이익의 바탕 (관세청)"),
    ("ip", "전산업 생산", "yoy", +1, "전년 동월 대비 (농림어업 제외)"),
    ("emp_insured", "고용보험 가입자", "yoy", +1, "전년 동월 대비 · 고용 대리 지표 (미국 고용 지표 자리)"),
    ("lead_cycle", "경기 선행지수 순환변동치", "lvl", +1, "100 위면 경기 흐름이 추세보다 위 (국가데이터처)"),
    ("esi", "경제심리지수", "lvl", +1, "100 기준 · 기업 + 소비자 심리 합성"),
    ("csi", "소비자심리지수", "lvl", +1, "100 위면 낙관이 많음"),
    ("bsi", "기업 업황 BSI (전산업)", "lvl", +1, "100 위면 좋다는 기업이 많음 — 보통 100 아래"),
    ("op_margin", "기업 매출액영업이익률 (전산업 · 분기)", "pct", +1, "한국은행 기업경영분석 · 분기 자료라 한 분기 늦게 · 비교는 전년 같은 분기"),
    ("tot", "순상품 교역조건지수", "lvl", 0, "수출 단가 ÷ 수입 단가 (2020=100)"),
]


def sec_macro(m):
    """경제 바탕 — 물가 · 수출 · 생산 · 고용 · 심리 (월별, ECOS). 코스피가 올라도 바탕이 약하면 반영이 안 될 수 있다는 시각으로,
    지표마다 12개월 범위 위치를 보여 주고 '1년 평균보다 나은 지표 n개' 를 센다. 판정 · 전망은 하지 않는다."""
    mc = (m or {}).get("macro")
    if not mc:
        return ""
    rows, better, n, first = "", 0, 0, True
    for key, name, kind, sign, note in MACRO_ROWS:
        x = mc.get(key)
        if not x:
            continue
        v, avg = x["v"], x["avg12"]
        good = (v - avg) * sign > 0 if sign else False
        if sign:   # 방향 없는 지표(교역조건)는 세지 않는다
            n += 1
            better += 1 if good else 0
        pos = (v - x["lo12"]) / (x["hi12"] - x["lo12"]) * 100 if x["hi12"] > x["lo12"] else 50
        txt = (f"{_sgn(v, 1)}%" if kind == "yoy" else f"{v:.1f}%" if kind == "pct" else f"{v:.1f}")
        col = "#111" if not sign else (UP if good else DOWN)
        chg = ""
        if x.get("prev") is not None:
            d = v - x["prev"]
            chg = (f" · 전년 같은 분기보다 {_sgn(d, 1)}%p" if x.get("quarterly") else f" · 전달보다 {_sgn(d, 1)}{'%p' if kind == 'yoy' else 'p'}")
        mo = f"{x['month'][:4]}년 {x['month'][5:]}분기" if x.get("quarterly") else f"{x['month'][:4]}년 {int(x['month'][5:])}월"
        rng = "최근 4분기 범위" if x.get("quarterly") else "12개월 범위"
        rows += _row_html(name, f'<span style="color:{col};">{txt}</span>', f"{mo}{chg} · {rng}의 {pos:.0f}% 지점 · {note}", first=first)
        first = False
    if not rows:
        return ""
    tip = ("주식 시장의 바탕이 되는 경제 숫자들. 물가는 낮을수록, 수출 · 생산 · 고용 · 심리는 높을수록 시장에 우호적으로 읽는다. 월별 자료라 1~2달 늦게 나온다\n"
           f"· 지금 : {n}개 지표 중 {better}개가 지난 12개월 평균보다 나은 쪽 (전망 아님 — 코스피가 올라도 바탕이 약하면 오래 가지 못했다는 시각의 점검표)")
    head = _dk.muted(f"{n}개 지표 중 {better}개가 지난 12개월 평균보다 나은 쪽 (전망 아님)")
    return R._card_title("경제 바탕은 어떤가?", _dk.with_src(tip, "한국은행 ECOS (자료: 국가데이터처 · 관세청 · 한국고용정보원 · 한국은행)")) + head + f'<div data-cards="1" style="margin:0 0 8px;"><span style="{R.MULTI}">{rows}</span></div>'


def _qlabel(q):
    return f"{q[:4]}년 {q[5:]}분기"


def sec_household(m):
    """개인은 살 돈이 있나 — 가계 흑자(소득에서 쓰고 남은 돈) · 가계가 보유한 주식과 분기 순취득 · 가계신용 (분기, ECOS). 소득 자체보다 '남는 돈' 과 '실제로 주식에 넣은 돈' 이 매수 여력에 가깝다."""
    hh = (m or {}).get("household")
    if not hh:
        return ""
    rows, first = "", True
    def row(name, right, note):
        nonlocal rows, first
        rows += _row_html(name, right, note, first=first)
        first = False
    def yoy_txt(x, unit="%"):
        return f" · 전년 같은 분기보다 {_sgn(x['yoy'], 1)}%" if x and x.get("yoy") is not None else ""
    s, r, d = hh.get("hh_surplus"), hh.get("hh_surplus_rate"), hh.get("hh_disp_income")
    if s:
        rate = f"<br><span style=\"font-size:{TINY};line-height:20px;font-weight:400;color:{NOTE};\">흑자율 {r['v']:.1f}%</span>" if r else ""
        row("가구당 월평균 흑자액", f'<span style="color:#111;">{s["v"] / 1e4:,.0f}만 원</span>{rate}',
            f"{_qlabel(s['q'])} · 소득에서 소비 · 세금을 빼고 남은 돈 = 저축 · 투자 여력{yoy_txt(s)}" + (f" · 흑자율은 전년 같은 분기 {r['same']:.1f}%" if r and r.get("same") is not None else ""))
    if d:
        row("가구당 월평균 처분가능소득", f'<span style="color:#111;">{d["v"] / 1e4:,.0f}만 원</span>', f"{_qlabel(d['q'])} · 전국 1인 이상 가구 · 명목{yoy_txt(d)}")
    st, sh, sb = hh.get("hh_stock"), hh.get("hh_stock_share"), hh.get("hh_stock_buy")
    if st:
        share = f"<br><span style=\"font-size:{TINY};line-height:20px;font-weight:400;color:{NOTE};\">금융자산의 {sh['v']:.1f}%</span>" if sh else ""
        row("가계가 보유한 국내 주식", f'<span style="color:#111;">{st["v"] / 1e3:,.0f}조 원</span>{share}',   # 십억원 → 조원
            f"{_qlabel(st['q'])} · 자금순환표 잔액(시가){yoy_txt(st)}" + (f" · 비중 최근 4분기 {sh['lo4']:.1f}~{sh['hi4']:.1f}%" if sh else ""))
    if sb:
        v = sb["v"] / 1e3   # 십억 → 조
        row("가계의 국내 주식 순취득", f'<span style="color:{UP if v > 0 else DOWN};">{_sgn(v, 1)}조 원</span>', f"{_qlabel(sb['q'])} 한 분기 동안 산 금액 − 판 금액 · 양수면 개인이 주식을 늘림")
        chart = R._col_chart([(_dk.q_axis(x["q"]), [x["v"] / 1e3]) for x in sb["series"]], [R._sign_bg], [R._sign_fg], height=120, fmt=lambda v: f"{v:+.1f}".replace("-", "−"), right=True)
        rows += (f'<span style="display:block;{R.MULTI_SEP}padding:{PAD}px 12px 0;">{_dk.CHART_TITLE}최근 {len(sb["series"])}분기 가계의 국내 주식 순취득 (조 원)</span>'
                 f'<span style="display:block;height:6px;"></span>{chart}</span>')
    c = hh.get("hh_credit")
    if c:
        rows += _row_html("가계신용 잔액", f'<span style="color:#111;">{c["v"] / 1e3:,.0f}조 원</span>', f"{_qlabel(c['q'])} · 가계 빚 전체(대출 + 카드){yoy_txt(c)} · 빠르게 늘면 살 여력이 줄어든다")
    tip = ("개인이 주식을 살 여력이 있나를 소득이 아니라 '남는 돈' 과 '실제로 넣은 돈' 으로 본다. 분기 자료라 한 분기 늦게\n"
           + (f"· 흑자액 {s['v'] / 1e4:,.0f}만 원{yoy_txt(s)}" if s else "")
           + (f" · 가계 주식 순취득 {_sgn(sb['v'] / 1e3, 1)}조 원" if sb else ""))
    return R._card_title("개인은 살 돈이 있나?", _dk.with_src(tip, "한국은행 ECOS (자료: 국가데이터처 가계동향조사 · 한국은행 자금순환 · 가계신용)")) + f'<div data-cards="1" style="margin:0 0 8px;"><span style="{R.MULTI}">{rows}</span></div>'


def sec_overnight(m):
    """K24 · K25 밤사이 미국은? — EWY(한국 ETF) · SOX · VIX · 달러지수 밤사이 움직임 → 오늘 KOSPI. 10-25 검증에서 다음날 KOSPI 를 가장 잘 설명한 변수들 — 효과는 시가에서 끝난다."""
    ov = (m or {}).get("overnight") or []
    if not ov:
        return ""
    rows, first = "", True
    for x in ov:
        b = x["before"]
        val = (f'<span style="color:{UP if b["ret"] > 0 else DOWN if b["ret"] < 0 else "#111"};">{_sgn(b["ret"], 2)}p</span>' if b["points"] else R._arrow(b["ret"]))
        note = f"미국 {_md(b['day'])} 종가"
        rows += _row_html(x["label"], val, note, first=first)
        first = False
    k = (m or {}).get("kospi")
    if k and k.get("ret_1d") is not None:
        rows += _row_html("KOSPI", R._arrow(k["ret_1d"]), f"오늘 {_md(k['day'])} 종가", inline_note=True)
    w = (m or {}).get("wti")
    if w and w.get("chg_1d") is not None:
        rows += _row_html("WTI 유가", f'<span style="color:#111;">{w["v"]:.1f}달러</span><br><span style="font-size:{TINY};font-weight:400;color:{UP if w["chg_1d"] > 0 else DOWN};">{_sgn(w["chg_1d"], 1)}%</span>',
                            f"{_md(w['day'])} · 20일 {_sgn(w['chg_n'], 1)}%")
    latest = [x["latest"] for x in ov if x.get("latest")]
    for l in latest:
        rows += _row_html(f'{_esc(U.US_MARKET.get(l["sym"], l["sym"]))} {_small("그 뒤 미국 종가")}',
                            (f'<span style="color:{UP if l["ret"] > 0 else DOWN};">{_sgn(l["ret"], 2)}p</span>' if l["points"] else R._arrow(l["ret"])), f"미국 {_md(l['day'])} · 다음 한국장 전 참고")
    by = {x["sym"]: x["before"]["ret"] for x in ov}
    tip = ("한국 장이 닫힌 뒤 열리는 미국 장의 결과 — 미국에서 거래되는 한국 ETF(EWY) · 반도체 지수(SOX) · 변동성(VIX) · 달러. 다음날 한국 시가에 가장 먼저 반영되는 정보\n"
           + "· 밤사이 : " + " · ".join(f"{U.US_MARKET[t].split(' ')[0]} {_sgn(by[t], 2)}{'p' if t in U.US_MARKET_POINTS else '%'}" for t in by))
    return R._card_title("밤사이 미국은?", _dk.with_src(tip, "Yahoo Finance · FRED")) + f'<div data-cards="1" style="margin:0 0 8px;"><span style="{R.MULTI}">{rows}</span></div>'


def sec_flows(m):
    """시장 흐름 — 질문 카드: 밤사이 미국(K24 · K25) · 외국인 · 기관/개인 · 빚투 · 금리/환율 · 열기(거래대금 · 뉴스심리) · 비싼가(PER · 일드갭) · 파생(월) · 경제 바탕 · 가계."""
    out = sec_overnight(m) + sec_foreign(m) + sec_investors(m) + sec_funds(m) + sec_rates_fx(m) + sec_heat(m) + sec_valuation(m) + sec_derivatives(m) + sec_macro(m) + sec_household(m)
    h2 = f'<h2 style="color:#111;font-size:22px;font-weight:700;line-height:28px;margin:28px 0 11px;padding:0;">시장 흐름</h2>'
    return h2 + out if out else ""


# ---------------------------------------------------------------- 목록

def list_lead(a):
    top = [s for s in a["stocks"] if s["in_top"]]
    up = sum(1 for s in top if s["ret_1d"] > 0)
    first = top[0]
    text = (f"{_md(a['day'])} 종가 기준 한국 유가증권시장 시가총액 1위는 {first['name']}({first['code']}), {cap_text(first['cap'])}이다. "
            f"상위 10개 중 {up}개가 오르고 {len(top) - up}개가 내렸다.")
    f = (a.get("market") or {}).get("foreign")
    if f:
        text += f" 외국인은 유가증권시장에서 {eok(f['today'])} {'순매수' if f['today'] > 0 else '순매도'}했다."
    return f'<p data-seo-lead="1" style="{_dk.SEO_LEAD}">{_dk.tint(_esc(text))}</p>'


def list_row(s, first):
    r = s["ret_1d"]
    pcol = UP if r > 0 else DOWN if r < 0 else "#111"
    left = (f'<span style="display:inline-block;width:26px;color:{NOTE};font-weight:700;">{s["rank"]}</span>{badge(s["sym"])}'
            f'<a href="{_esc(U.page_url(s["sym"]))}" style="color:#111;text-decoration:none;">{_esc(s["name"])}</a>'
            f'<span style="display:block;padding-left:52px;font-size:{_dk.MICRO};line-height:20px;font-weight:400;color:{NOTE};">{_esc(s["code"])} · {cap_text(s["cap"])}</span>')
    right = f'{R._arrow(r)}<br><span style="color:{pcol};">{won(s["close"])}</span>'   # 증감 위 · 가격 아래
    return _row_html(left, right, first=first).replace("<span", f'<span data-row-link="1" data-ret="{r:.4f}"', 1)


def etf_section():
    """종목 목록 페이지 ETF 구획 — experiments/stock-etf/etf_pages.list_section (미국 목록과 같은 함수). 그날 일봉(BARS)에서."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stock-etf"))
    import etf_pages
    return etf_pages.list_section("kr", BARS)


def list_body(a):
    top = [s for s in a["stocks"] if s["in_top"]]
    rest = [s for s in a["stocks"] if not s["in_top"] and s.get("rank") and s["rank"] <= U.PEER_GROUP_N]
    card = lambda xs, key="": f'<div data-cards="1" style="margin:0 0 8px;"><span{f" data-sort-list={chr(34)}{key}{chr(34)}" if key else ""} style="{R.MULTI}">{"".join(list_row(s, i == 0) for i, s in enumerate(xs))}</span></div>'   # noqa: E731   key = 정렬 버튼이 다시 놓는 목록 (P93)
    tip = ("한국 유가증권시장 보통주 가운데 회사 전체 값(주가 × 주식 수)이 가장 큰 10개. 우선주 · 코스닥은 뺀다\n"
           f"· 오늘 1위 : {top[0]['name']} {cap_text(top[0]['cap'])}\n"
           f"· 나누는 법 : 11위 밖으로 {U.SWAP_DAYS}거래일 연속 밀리면 후보 중 가장 높았던 종목과 바꾼다")
    body = (_dk.price_stamp(a["day"], "KR")   # 맨 위 안내 상자 = 상세 페이지와 같게 (2026-11-07 0-1)
            + list_lead(a) + R.title_with_sort("시가총액 순위", tip, "kr-cap10") + card(top, "kr-cap10")
            + (_dk.fold(f"후보 11~{len(top) + len(rest)}위 보기", card(rest)) if rest else "")
            + etf_section()   # ETF 구획 — 발행된 ETF 페이지만, 목업은 전부
            + _dk.muted("종목 이름을 누르면 상세 페이지로 갑니다.")
            + related())   # 시장 흐름 카드는 한국 증시 리포트로 옮김 — 목록은 미국처럼 순위만
    return wrap(body + home_marker())


KR_PRICES = {}   # {코드: (이름, 그날 등락%)} — 방송 팝업 `관련 종목` (2026-11-07 P355)


def write_all(a, out_dir, snap=None, media=None, extra=None):
    os.makedirs(out_dir, exist_ok=True)
    KR_PRICES.clear()
    KR_PRICES.update({s["code"]: (s["name"], s.get("ret_1d")) for s in a["stocks"] if s.get("ret_1d") is not None})
    global KOSPI_PER
    KOSPI_PER = (((a.get("market") or {}).get("valuation") or {}).get("per"))   # `이익에 비해 주가 수준은?` 비교 대상
    if extra and snap:
        caps = snap.get("caps") or {}
        group = set(sorted((c[0] for c in U.CANDIDATES if caps.get(c[0])), key=lambda x: -caps[x])[:U.PEER_GROUP_N])   # 한국 시총 상위 20개
        for s in a["stocks"]:
            s["company"] = (extra.get("company") or {}).get(s["code"]) or {}   # 기업 정보 탭 — DART 기업개황 (P84)
            build_expect(s, extra, group)
            s["_revenue_rows"] = ((extra.get("revenue") or {}).get("series") or {}).get(s["sym"]) or []   # 매출 출처(DART · Yahoo) 표시용
        attach_broker(a["stocks"])
        macro_rows = us_calendar()
        for s in a["stocks"]:
            try:
                build_calendar(s, snap, extra, macro_rows)
            except Exception as e:  # noqa: BLE001 — 캘린더가 실패해도 페이지는 만든다
                print(f"[kr] {s['sym']} 캘린더 실패: {e}")
    global MEDIA, NOW, BARS, PICK_SINCE
    _load_disc_caps()
    NOW = (datetime.datetime.fromisoformat(os.environ["RADAR_NOW"].replace("Z", "+00:00")) if os.environ.get("RADAR_NOW")
           else datetime.datetime.now(datetime.timezone.utc))   # 목업은 RADAR_NOW(ISO)로 시각을 고정 — 미국 종목 페이지와 같은 변수 (2026-11-01, 방송 의견이 목업에서 사라지지 않게)
    BARS = (snap or {}).get("bars") or {}
    PICK_SINCE = R.pick_window(BARS.get(U.BENCH) or [], media_feed.KST, now=NOW)[1]   # 의견 창 = 코스피 최근 5거래일 (P290)
    if media is None:
        now = NOW
        since = (now - datetime.timedelta(hours=TODAY_HOURS)).strftime("%Y-%m-%dT%H:%M")
        vids = media_feed.load(now.astimezone(media_feed.KST).strftime("%Y-%m-%d"), days=PICK_DAYS - 1)   # Firestore `in` 은 30개까지 — 오늘 포함 30일. 한 번 읽어 뉴스(24시간) · 방송 의견(30일)에 나눠 쓴다
        media = media_feed.issues(media_feed.rows(vids), since)
        global MEDIA_WEEK
        MEDIA_WEEK = media_feed.issues(media_feed.rows(vids), (now - datetime.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M"))   # 뉴스 방향 막대 `최근 7일` (P143)
        media_feed.diag(vids, media)   # 재료 진단 로그 — 채널 묶음 · 범위 · 종목별 배정
        global PICKS
        PICKS = media_feed.picks(vids, PICK_SINCE)   # 최근 5거래일 (2026-11-04 P290, 옛 48시간 10-31)
    MEDIA = media
    moms = sorted(x["mom_12_1"] for x in a["stocks"] if x.get("mom_12_1") is not None)
    kb = [b["close"] for b in (snap or {}).get("bars", {}).get(U.BENCH) or []] if snap else []
    bench_mom = (kb[-21] / kb[-252] - 1) * 100 if len(kb) >= 252 else None   # KOSPI 12-1 모멘텀 (모멘텀 비교 막대)
    for s in a["stocks"]:
        s["mom_peers_median"] = moms[len(moms) // 2] if moms else None
        s["mom_bench"] = bench_mom
    if snap:
        draw_charts(snap, a["stocks"], out_dir)
    pages = {"list": (U.LIST_TITLE, list_body(a))}
    for s in a["stocks"]:
        pages[s["code"]] = (U.page_title(s["sym"]), detail_body(s, a))
    sample = mock_news()
    for key, (title, body) in pages.items():
        real = re.sub(f"{MOCK_ONLY_OPEN}.*?{MOCK_ONLY_CLOSE}", "", body, flags=re.S).replace(REAL_ONLY_OPEN, "").replace(REAL_ONLY_CLOSE, "")
        mock = re.sub(f"{REAL_ONLY_OPEN}.*?{REAL_ONLY_CLOSE}", "", body, flags=re.S).replace(MOCK_ONLY_OPEN, "").replace(MOCK_ONLY_CLOSE, "")
        with open(os.path.join(out_dir, f"{key}.html"), "w", encoding="utf-8") as f:
            f.write(real.replace(MOCK_NEWS, ""))
        _dk.write_mock(mock.replace(MOCK_NEWS, sample), os.path.join(out_dir, f"mock_{key}.html"), title)
    return pages
