"""회원 `내 종목` 목업 — 비공개 기획 `doc/기획/회원-내-종목-기획.md` 3절 기본값 그대로.

    python experiments/my-stocks/mock_my_stocks.py   → output/mock_my-stocks-*.html (목업 서버 `my-stocks` 묶음)

2026-12-14 바꿈: 보유 종목은 회원 브라우저에만 저장 → 누구나 · 인원 제한 없음 · 로그인 없이 쓴다.
구글 로그인은 `다른 기기로 옮기기` 때만 — 서버(Firestore)에 사본 1개를 10일만 두고, 받으면 바로 지운다. 선착순 10명 · 남은 자리 · 자리 회수는 없앴다.

화면 (12-14 밤: 보유 종목 화면은 MY 페이지 `보유 종목` 탭으로 옮김 — mock_my_page.py. 이 파일은 부품 · 옮기기 두 화면만):
  mock_my-page-move.html     다른 기기로 옮기기 한 화면 — 이 기기의 내용 · 보내기 · 받아 오기 · 자세히 보기 (MY 설정 → 다른 기기로 옮기기, 12-18)
  mock_my-page-send.html · -receive.html  옛 두 화면(휴지통 — 한 화면으로 합침)
기본값(열린 질문): 운영자는 보지 않는다 · 알림 없음.
가격 = 검색 색인(site-search/output/search_index.json, 블로그가 이미 올리는 것) 종가. 보유 수량 · 평균 매수가는 예시 값이다. 인터넷 · AI 0.
"""
import html
import re
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import design_kit as dk  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "stock-lists"))
import mock_stock_lists as SL  # noqa: E402  — `종목 추가` 버튼 모양(PLUS_ICON) 재사용

OUT = os.path.join(HERE, "output")
INDEX = os.path.join(HERE, "..", "site-search", "output", "search_index.json")
KEEP_DAYS, SENT_ON, KEEP_UNTIL = 10, "12월 14일", "12월 24일"   # 옮기기 보관 10일 — 예시: 12-14 보냄 → 12-24 까지
FX, FX_DAY = 1356.34, "2026-11-06"   # 원 · 달러 환율(daily-report prices.json KRW=X 마지막 값). 실제는 검색 색인에 환율 한 칸을 더해 같이 읽는다
NAME = "보유 종목"   # 메뉴 · 머리 줄 이름
WATCH = ["엔비디아", "브로드컴", "TSMC", "애플", "삼성전자", "SK하이닉스", "한화에어로스페이스", "HD현대중공업"]   # 예시 관심 종목 — 옮기기에 함께 실림(MY 페이지와 같은 예시)

# 예시 보유 (수량, 평균 매수가) — 이익 · 손실이 섞이게
HOLD = {"NVDA": (30, 152.40), "MSFT": (10, 545.00), "TSLA": (12, 260.00), "AAPL": (15, 300.00), "GOOGL": (8, 310.00), "AMZN": (20, 215.00),
        "005930.KS": (50, 168000), "000660.KS": (5, 1420000), "005380.KS": (10, 245000), "035420.KS": (12, 190000), "012450.KS": (3, 520000),
        "373220.KS": (4, 380000), "035720.KS": (40, 42000), "207940.KS": (1, 1100000), "068270.KS": (7, 185000)}   # 15종목(미국 6 · 한국 9) — 많이 담았을 때 화면 (12-14 밤 사용자)

esc = lambda t: html.escape(str(t), quote=False)
P = f"font-size:{dk.BODY};line-height:{dk.LH_BODY};color:#333;margin:0 0 12px;padding-left:{dk.ALIGN_PX}px;"
SMALL = f"font-size:{dk.TINY};line-height:22px;color:{dk.NOTE};margin:0 0 6px;padding-left:{dk.ALIGN_PX}px;"
BTN = ("display:flex;align-items:center;justify-content:center;gap:10px;width:100%;box-sizing:border-box;height:52px;border-radius:10px;"
       "font-size:17px;line-height:24px;font-weight:700;text-decoration:none;cursor:pointer;")
G_LOGO = ('<svg viewBox="0 0 18 18" width="18" height="18" aria-hidden="true"><path fill="#4285F4" d="M17.6 9.2c0-.6-.1-1.2-.2-1.8H9v3.4h4.8a4.1 4.1 0 0 1-1.8 2.7v2.2h2.9c1.7-1.6 2.7-3.9 2.7-6.5z"/>'
          '<path fill="#34A853" d="M9 18c2.4 0 4.5-.8 6-2.2l-2.9-2.2c-.8.5-1.8.9-3.1.9-2.4 0-4.4-1.6-5.1-3.8H.9v2.3A9 9 0 0 0 9 18z"/>'
          '<path fill="#FBBC05" d="M3.9 10.7a5.4 5.4 0 0 1 0-3.4V5H.9a9 9 0 0 0 0 8l3-2.3z"/>'
          '<path fill="#EA4335" d="M9 3.6c1.3 0 2.5.5 3.5 1.4l2.6-2.6A9 9 0 0 0 .9 5l3 2.3C4.6 5.2 6.6 3.6 9 3.6z"/></svg>')


def load():
    d = json.load(open(INDEX, encoding="utf-8"))
    return {s["s"]: s for s in d["stocks"]}


def money(v, m, sign=False):
    s = "+" if sign and v > 0 else ("−" if v < 0 else "")
    a = abs(v)
    return f"{s}${a:,.2f}" if m == "us" else f"{s}{a:,.0f}원"


def pct(v):
    return f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):.1f}%"


def updown(v, text, px, tri=True):
    """증감 = ▲ 빨강 · ▼ 파랑 · 0 회색 + 절댓값 글자.
    삼각형 = 숫자 글자의 80% · 위로 1 (가이드라인 1절 크기표 `dk.emph_tri` 와 같은 규칙). text 는 부호 없는 절댓값 글자."""
    col = dk.UP if v > 0 else dk.DOWN if v < 0 else dk.MUTED
    tri = ("▲" if v > 0 else "▼" if v < 0 else "") if tri else ""   # tri=False = 금액(원) — 삼각형 없이 색만
    t = f'<span data-tri="1" style="font-size:{dk.tri_px(px)}px;vertical-align:1px;margin-right:2px;">{tri}</span>' if tri else ""
    return f'<span style="color:{col};white-space:nowrap;">{t}{text if "<" in text else esc(text)}</span>'


def won_html(v, px, small=2):
    """화면 금액 `5,322,651 원` — `원` 은 보통 굵기 · 숫자보다 small px 작게 · 앞에 한 칸 (12-19 사용자).
    small = 2 가 기본, 글자가 작은 줄(환전 창 계산 줄 등)은 1. 글 · 문장 안 금액은 그대로 붙여 쓴다."""
    return f'{abs(v):,.0f}{won_unit(px, small)}'


def unit(word, px, small=2):
    """숫자 뒤 단위 조각(`원` · `위` …) — 보통 굵기 · 숫자보다 small px 작게 · 앞에 한 칸 (12-19 사용자)."""
    return f'<span style="font-weight:400;font-size:{px - small}px;"> {word}</span>'


def won_unit(px, small=2):
    """숫자를 이미 만들어 둔 자리에 붙이는 `원` 조각 — won_html 과 같은 꼴."""
    return unit("원", px, small)


def won(v):
    return f"{abs(v):,.0f}원"


def code(s):
    return s["s"].split(".")[0]


CASH = (3_200_000, 1850.00)   # 보유 현금(원화 원 · 달러 $) — 편집 화면 `현금` 탭에 적은 값(목업 예시). 수익률 계산에는 넣지 않고 비중에만 쓴다 (12-19 사용자)


def big_card(title, total, base, rows, kind, extra=(), total_color="#111", tag=""):
    """맨 위 큰 카드 — 보유 종목 `총 평가 금액` · 모의투자 `모의투자 금액` 이 같이 쓴다 (12-17 사용자: 모의투자도 같은 꼴).
      총 평가 금액                   38,647,671원 [접기]   ← 이름 굵게 · 금액 21px 굵게 · 오른쪽 끝 접기 버튼
        (접히는 안)        33,325,020원   ← 기준 금액(매수 금액 · 처음 금액) = 회색 작은 글씨, 오른쪽
      수익 금액                ▲ 16.0%  5,322,651원
      ───────────────────────────────
      미국 3종목               ▲ 23.2%  4,137,651원
      한국 2종목                ▲ 7.6%  1,185,000원
    rows = [(이름, 수익 금액, 기준 금액, 위에 선)] — 금액은 모두 원화, 삼각형 없이 증감 색만. 수익률은 ▲▼ + 증감 색.
    extra = [(이름, 가운데 글, 금액 HTML)] — 맨 아래 선 긋고 덧붙이는 줄(보유 종목 `현금`), 증감 색 없음.
    total_color = 큰 금액 글자 색(보유 종목 = 수익 금액과 같은 증감 색, 12-22 사용자). tag = 접기 칸(details)에 붙일 속성."""
    ROW = "display:flex;justify-content:space-between;align-items:baseline;gap:12px;"
    FS = 15   # 아래 줄 금액 · 수익률 = 종목 줄 등락 숫자와 같은 15px
    # 아래 줄 = 네 칸 격자: 이름 | 빈 칸 | 수익률 | 금액(맨 오른쪽). 모두 보통 굵기
    GRID = f"display:grid;grid-template-columns:auto 1fr auto auto;column-gap:10px;align-items:baseline;font-size:{FS}px;line-height:22px;color:#333;font-weight:400;"
    bg, bd = dk.CARD_DIR[kind]
    RULE = f'<span aria-hidden="true" style="grid-column:1/-1;height:1px;background:{bd};margin:8px 0;"></span>'   # 가운데 선 = 카드 테두리 색(바탕보다 진한 같은 색 — 주황 · 파랑 · 회색 카드마다)

    def cells(label, amount_html, rate_html=""):
        return (f'<span style="white-space:nowrap;font-size:{dk.TINY};color:{dk.NOTE};padding-left:3px;">{label}</span><span></span>'   # 이름 칸 = 3px 들여쓰기 (12-22 사용자)
                f'<span style="white-space:nowrap;text-align:right;">{rate_html}</span><span style="white-space:nowrap;text-align:right;">{amount_html}</span>')

    # 금액 오른쪽 접기 버튼 = 강조 카드 접기 버튼(dk.emph_fold_btn) — 바탕은 카드 색을 20% 밝게 해 카드 색이 비친다(이익 주황 · 손실 파랑 · 0 회색) (12-17 사용자)
    top = (f'<div style="{ROW}"><span style="font-size:17px;line-height:24px;font-weight:700;color:#111;white-space:nowrap;padding-left:3px;">{esc(title)}</span>'   # 제목 = 3px 들여쓰기 (12-22 사용자)
           f'<span style="display:inline-flex;align-items:center;white-space:nowrap;">'
           f'<span style="font-size:21px;line-height:28px;font-weight:800;color:{total_color};">{won_html(total, 21, 4)}</span>'
           f'{dk.emph_fold_btn(dk.lighten(bg), bd)}</span></div>')   # 30 → 28 → 26 → 23 → 21
    grid = [f'<span style="grid-column:1/-1;text-align:right;white-space:nowrap;font-size:{dk.TINY};color:{dk.NOTE};">{won_html(base, 14)}</span>']   # 기준 금액 = 수익 금액 위 · 금액만 오른쪽 정렬, 회색 작은 글씨
    for name, gain, cost, rule in rows:
        if rule:
            grid.append(RULE)
        grid.append(cells(name, updown(gain, won_html(gain, FS), FS, tri=False), updown(gain, f"{abs(gain / cost * 100):.1f}%", FS)))
    for n, (name, mid, amount) in enumerate(extra):
        grid.append((RULE if n == 0 else "") + cells(name, amount, f'<span style="font-size:{dk.TINY};color:{dk.NOTE};">{mid}</span>'))
    # 아래 줄(기준 금액 · 수익 금액 · 미국 · 한국)은 접힌다 — 처음엔 펼친 채 (12-17 사용자)
    body = (f'<details data-acc="1"{tag} open><summary style="list-style:none;cursor:pointer;display:block;">{top}</summary>'
            f'<div style="{GRID}margin:6px 0 0;">{"".join(grid)}</div></details>')
    return dk.dcard(body, kind)


def grand_card(held):
    """보유 종목 맨 위 = 총 평가 금액 카드. 미국 종목은 환율로 원화 환산해 더한다."""
    krw = lambda s, v: v * FX if s["m"] == "us" else v   # noqa: E731
    cost = sum(krw(s, q * a) for s, q, a in held)
    val = sum(krw(s, q * s["p"]["c"]) for s, q, a in held)
    gain = val - cost
    kind = "positive" if gain > 0 else "negative" if gain < 0 else "neutral"   # 카드 색 = 답 방향 (가이드라인 7-1)
    rows = [("수익 금액", gain, cost, False)]
    for m, head in (("us", "미국"), ("kr", "한국")):   # `미국 3종목`
        part = [h for h in held if h[0]["m"] == m]
        if not part:
            continue
        c = sum(krw(s, q * a) for s, q, a in part)
        v = sum(krw(s, q * s["p"]["c"]) for s, q, _ in part)
        rows.append((f"{head} {len(part)}종목", v - c, c, m == "us"))
    cash = CASH[0] + CASH[1] * FX   # 현금 = 총 평가 금액 · 수익률에 넣지 않는다(넣고 뺀 금액을 가르지 못함). 비중 = 현금 ÷ (총 평가 금액 + 현금)
    col = dk.UP if gain > 0 else dk.DOWN if gain < 0 else "#111"   # 총 평가 금액 = 산 금액보다 늘면 빨강 · 줄면 파랑(수익 금액과 같은 색, 12-22 사용자)
    return big_card("총 평가 금액", val, cost, rows, kind, extra=[("현금", f"비중 {cash / (val + cash) * 100:.1f}%", won_html(cash, 15))],
                    total_color=col, tag=' data-grand="1"')


# 보유 비중 — 맨 위 큰 카드(보유 종목 `총 평가 금액` · 모의투자 `모의투자 금액`) 바로 아래 흰 카드 (12-22 사용자).
# 막대 하나 = 미국 주식 · 한국 주식 · 현금(모두 합쳐 100%) — 꼴 = 뉴스 방향 막대(dk.legend_bar, 상승팩트 · 하락팩트 막대와 같은 부품).
# 제목 줄 = 왼쪽 `주식 비중 92%`(막대 제목 글자 14 굵게) 하나. 수익 금액은 넣지 않는다 — 지금 가진 금액의 나눔만, 비중을 고칠 때 보는 칸.
# 큰 카드를 접으면 이 카드도 같이 접힌다(높이 · 흐림 0.25초 애니메이션).
WEIGHT_COL = {"us": ("#BFE3DC", "#134E4A"), "kr": ("#DDD6FE", "#3B0764"), "cash": ("#E2E8F0", "#475569")}
WEIGHT_CSS = ("<style>.ms-wt{display:grid;grid-template-rows:1fr;opacity:1;transition:grid-template-rows .25s ease,opacity .25s ease;}"
              ".ms-wt.off{grid-template-rows:0fr;opacity:0;}.ms-wt>div{overflow:hidden;min-height:0;}</style>")
WEIGHT_JS = ("<script>if(!window.__mswt){window.__mswt=1;document.addEventListener('toggle',function(e){var d=e.target;if(!d.matches||!d.matches('[data-grand]'))return;"
             "var w=d.closest('[data-lead]');while(w&&!w.classList.contains('ms-wt'))w=w.nextElementSibling;if(w)w.classList.toggle('off',!d.open);},true);}</script>")   # toggle 은 위로 번지지 않아 잡기 단계에서 받는다 · 큰 카드 바로 뒤 칸만


def weight_card(us, kr, cash):
    """보유 비중 카드 — us · kr · cash = 원화 금액(미국 종목 · 달러 현금은 환율로 바꿔 넣는다)."""
    total = us + kr + cash
    if not total:
        return ""
    bar = dk.legend_bar("", [(nm, v, *WEIGHT_COL[k]) for nm, v, k in (("미국 주식", us, "us"), ("한국 주식", kr, "kr"), ("현금", cash, "cash"))])
    head = (f'<span style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:{dk.TINY};line-height:{dk.LH_TINY};">'
            f'<span style="color:#111;font-weight:700;white-space:nowrap;">주식 비중 <span style="font-family:var(--num);">{(us + kr) / total * 100:.0f}%</span></span></span>')   # 제목 = `주식 비중 92%` 왼쪽 하나 (12-22 사용자: `보유 비중` 뺌)
    box = (f'<div style="margin:0 0 8px;background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:12px 12px {dk.SEP_GAP - 3 - 10}px;">{head}{bar}</div>')
    return WEIGHT_CSS + f'<div class="ms-wt"><div>{box}</div></div>' + WEIGHT_JS


def hold_weight(held):
    """MY 보유 종목 = 평가 금액(원화) + 보유 현금."""
    us = sum(q * s["p"]["c"] * FX for s, q, _ in held if s["m"] == "us")
    kr = sum(q * s["p"]["c"] for s, q, _ in held if s["m"] == "kr")
    return weight_card(us, kr, CASH[0] + CASH[1] * FX)


# 알림 — 보유 종목 `가격` 종목 칸 안 둥근 회색 면(공개 페이지에도 있는 사실 + 내가 적은 목표가 · 손절가). 묶음 이름 = `알림`(12-20 사용자, 칸 안에는 이름 글자 없음).
# 알림 갈래는 넷뿐 = 손절가 아래 · 목표가 위 · 하락팩트 · 실적 발표 (12-20 사용자). 처음엔 접혀 있고 `가격 | 차트` 옆 종 버튼(알림 있는 종목 수)을 누르면 펼친다.
# 추세는 줄 오른쪽에 이미 있어 넣지 않는다. 목업 예시 값 — 네 갈래가 미국 · 한국 탭마다 다 나오게, 한 종목에 셋이 겹친 칸(애플)도 하나.
ALERTS = {"MSFT": ["stop", "neg"], "TSLA": ["goal"], "AAPL": ["goal", "neg", "earn"], "GOOGL": ["earn"],
          "005930.KS": ["goal"], "000660.KS": ["stop", "earn"], "035720.KS": ["neg"]}
GOALS = {"NVDA": (180.00, 135.00), "MSFT": (600.00, 515.00), "TSLA": (350.00, 230.00), "AAPL": (350.00, 300.00),
         "005930.KS": (175_000, 150_000), "000660.KS": (1_700_000, 1_250_000)}   # 종목마다 (목표가, 예상 손절가) — 목업 예시
NEG_FACTS = {   # 하락팩트 뉴스 — 실제 = 종목 페이지 뉴스 구획에서 방향이 하락팩트인 기사(새 수집 없음). 목업 예시
    "MSFT": [("EU 집행위원회, 팀즈 끼워 팔기 과징금 부과 검토", "12.18 21:40 · 로이터"),
             ("애저 클라우드 다음 분기 매출 증가율 전망 낮춰", "12.17 06:10 · 블룸버그")],
    "AAPL": [("중국 스마트폰 출하량 11월 전년 대비 감소", "12.18 09:00 · 중국정보통신연구원")],
    "035720.KS": [("카카오 경영진 재판 선고 기일 내년 2월로 연기", "12.18 15:20 · 법원 공고")]}
ALERT_BG, ALERT_BD = dk.CARD_DIR["neutral"]   # 알림 면 = 회색 테마(중립 카드 바탕 · 테두리, 12-20 사용자: 노란빛 → 회색) · 기사 사이 선도 테두리 색
ALERT_IN = 10   # 면 안쪽 왼쪽 여백 — 면을 이만큼 왼쪽으로 내밀어 라벨이 종목 이름 글자 선에 선다
ALERT_EXTRA = 5   # 알림 면이 있는 칸 = 아래 구분선까지 이만큼 더 띄움 (12-20 사용자)
WEEK = "월화수목금토일"


def alert_count(rows):
    """종 버튼 숫자 = 알림이 있는 종목 수(그 탭 안)."""
    return sum(1 for s, _, _ in rows if alert_items(s, s["m"]))


def alert_key(rows):
    """지금 알림 묶음의 표식(종목:갈래) — 종 버튼을 눌러 본 뒤 같은 표식이면 숫자를 숨기고, 새 알림이 생겨 표식이 바뀌면 다시 띄운다."""
    return ",".join(f'{s["s"]}:{"+".join(ALERTS[s["s"]])}' for s, _, _ in rows if alert_items(s, s["m"]))


def alert_items(s, m):
    """알림 줄들 — 손절가 · 목표가 = 라벨 아래 줄에 값, 실적 발표 = 라벨 옆에 날짜, 하락Fact = 라벨 + 접기(펼치면 기사)."""
    import datetime as D
    c, (goal, stop) = s["p"]["c"], GOALS.get(s["s"], (None, None))
    f = (lambda v: money(v, "us")) if m == "us" else won
    TXT = f"font-size:{dk.TINY};line-height:{dk.LH_TINY};color:#333;white-space:normal;word-break:keep-all;min-width:0;"
    ROW = "display:flex;align-items:center;gap:8px;min-height:31px;"
    out = []
    for k in ALERTS.get(s["s"], []):
        if k in ("stop", "goal") and (stop if k == "stop" else goal):
            name, kind, v = ("손절가 아래", "negative", stop) if k == "stop" else ("목표가 위", "positive", goal)
            out.append(f'<span style="display:block;">{dk.pill(name, kind, bare=True)}'
                       f'<span style="display:block;margin-top:4px;{TXT}">종가 {f(c)} · 적어 둔 {name[:3]} {f(v)}</span></span>')
        elif k == "earn" and s.get("ne"):
            d = D.date.fromisoformat(s["ne"])
            out.append(f'<span style="{ROW}">{dk.pill("실적 발표", "area", bare=True)}<span style="{TXT}">{d.month}.{d.day:02d}({WEEK[d.weekday()]})</span></span>')   # 날짜 꼴 = `2.03` (MY 날짜 규칙 md)
        elif k == "neg" and NEG_FACTS.get(s["s"]):
            news = NEG_FACTS[s["s"]]
            li = "".join(f'<span style="display:block;padding:8px 0;{"" if i == 0 else f"border-top:1px solid {ALERT_BD};"}">'
                         f'<span style="display:block;font-size:15px;line-height:22px;color:#111;white-space:normal;word-break:keep-all;">{esc(t)}</span>'
                         f'<span style="display:block;margin-top:2px;font-size:13px;line-height:19px;color:{dk.NOTE};">{esc(w)}</span></span>' for i, (t, w) in enumerate(news))
            out.append(f'<details data-acc="1"><summary style="{ROW}list-style:none;cursor:pointer;">'
                       f'<span style="display:flex;align-items:center;gap:8px;min-width:0;">{dk.pill(f"하락 요인 {len(news)}건", "negative", bare=True)}<span style="{TXT}">최근 7일 뉴스</span></span>'
                       f'{dk.plus_btn()}</summary><span style="display:block;margin:2px 0 0;">{li}</span></details>')
    return out


def alert_box(s, m):
    """종목 칸 안, 줄 아래 둥근 회색 면 — 처음엔 숨김(data-alert hidden), 종 버튼이 펼친다. 이름 글자(`알림`) 없음.
    면 왼쪽 = 로고 왼쪽 끝 선 · 오른쪽 = 줄 오른쪽 끝(넘겨보기 = 밀어야 보이는 오른쪽 끝까지, 밀면 같이 움직임). 뉴스 줄 = 글자 끝 + 버튼(dk.plus_btn). 없으면 빈칸."""
    items = alert_items(s, m)
    if not items:
        return ""
    name_x = LOGO_BIG + 11
    return (f'<span data-alert="1" hidden style="display:block;margin:12px 0 {ALERT_EXTRA}px 0;padding:9px 9px 9px {ALERT_IN - 1}px;'
            f'background:{ALERT_BG};border:1px solid {ALERT_BD};border-radius:8px;white-space:normal;">'
            f'<span style="display:flex;flex-direction:column;gap:10px;">{"".join(items)}</span></span>')


def band_pane(s, avg=None, flat=False):
    """가격대별 매수한 회원 수 — 한 종목 (12-19 사용자). 사람 수만, 별명 · 수량 · 금액 없음.
    재료 = `매수 가격대 공개`를 켠 회원(보유 종목, 하루 한 번 브라우저가 보냄) + 모의투자 수익 공개 회원(서버 주문 기록) — 합치지 않고 따로 센다.
    줄 = 가격대(높은 쪽이 위) · 막대(회원 주황 + 모의투자 청록) · `회원 n명 · 모의투자 n명`. `지금 가격` · `내 매수가`(avg 가 있을 때) 라벨이 그 가격대 줄에 붙는다.
    돌려주는 값 = (칸 HTML, 모두 몇 명, 내 매수가보다 높은 가격대에 산 사람 수). 목업 값 = 예시."""
    import random
    C1, C2 = dk.CHART_MAIN, dk.CHART_SERIES[1]
    us, cur = s["m"] == "us", s["p"]["c"]
    a = cur if avg is None else avg
    steps = (1, 2, 5, 10, 20, 25, 50, 100) if us else (500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000)
    lo, hi = min(cur, a), max(cur, a)
    step = next((x for x in steps if x >= cur * 0.04 and (hi - lo) / x <= 5), steps[-1])
    bands = [(k * step, (k + 1) * step) for k in range(int(lo // step) - 2, int(hi // step) + 3) if k * step >= 0]
    r = random.Random(s["s"])
    mid = cur * r.uniform(0.86, 0.98)
    w = lambda x: 2.718 ** (-((x - mid) / (step * 2.2)) ** 2)   # noqa: E731
    rows = [(l, h, round(w((l + h) / 2) * r.uniform(3, 9)), round(w((l + h) / 2) * r.uniform(12, 30))) for l, h in bands]
    mx = max(m1 + m2 for _, _, m1, m2 in rows) or 1
    fmt = (lambda v: f"${v:,.0f}") if us else (lambda v: f"{v / 10000:,.1f}만원".replace(".0만", "만") if v >= 10000 else f"{v:,.0f}원")
    t1, t2 = sum(x[2] for x in rows), sum(x[3] for x in rows)
    above = sum(m1 + m2 for l, h, m1, m2 in rows if l > a)
    body = ""
    for l, h, m1, m2 in reversed(rows):
        tags = "".join(dk.pill(t, k, bare=True) for t, k, on in (("지금 가격", "area", l <= cur < h), ("내 매수가", "uncertain", avg is not None and l <= a < h)) if on)
        body += (f'<div style="display:flex;align-items:flex-start;gap:10px;padding:8px 0;border-top:1px solid #F1F5F9;">'
                 f'<span style="flex:0 0 136px;min-width:0;"><span style="display:block;font-family:var(--num);font-size:14px;line-height:20px;color:#111;white-space:nowrap;">{fmt(l)} ~ {fmt(h)}</span>'
                 + (f'<span style="display:block;margin-top:3px;">{dk.pill_row(tags)}</span>' if tags else "") + '</span>'
                 f'<span style="flex:1;min-width:0;"><span style="display:flex;height:12px;margin:4px 0 4px;background:#F1F5F9;border-radius:3px;overflow:hidden;">'
                 f'<i style="width:{m1 / mx * 100:.1f}%;background:{C1};"></i><i style="width:{m2 / mx * 100:.1f}%;background:{C2};"></i></span>'
                 f'<span style="display:block;font-family:var(--num);font-size:13px;line-height:19px;color:#6B7280;white-space:nowrap;">회원 {m1}명 · 모의투자 {m2}명</span></span></div>')
    legend = (f'<div style="display:flex;flex-wrap:wrap;gap:4px 14px;margin:0 0 6px;font-size:13px;line-height:19px;color:#6B7280;">'
              f'<span style="display:inline-flex;align-items:center;gap:5px;"><i style="width:9px;height:9px;border-radius:50%;background:{C1};"></i>매수 가격대를 공개한 회원 {t1}명</span>'
              f'<span style="display:inline-flex;align-items:center;gap:5px;"><i style="width:9px;height:9px;border-radius:50%;background:{C2};"></i>모의투자 회원 {t2}명</span></div>')
    box = "padding:6px 0 0;" if flat else "padding:12px 12px 4px;background:#fff;border:1px solid #E2E8F0;border-radius:10px;"   # flat = 편집 칸 안(카드 안에 또 카드 X, 12-22 사용자)
    return f'<div style="{box}">{legend}{body}</div>', t1 + t2, above


def stock_rows(rows, m, trend=False, alerts=False, swipe=False):
    """종목 줄:  [로고] 엔비디아           오늘 ▲ 2.3% | ▲ 35.6%
                                           30주 · $152.40                 | 2,209,071원
    - 이름 = 한글만(티커 · 종목 코드 삭제). 보조 줄은 로고 뒤 이름 글자 왼쪽 선에 맞춤
    - 오늘 등락 = 보조 줄에서 빼서 오른쪽 수익률 앞에, 사이 가운데 점
    - 숫자는 모두 보통 굵기(이름만 굵게). 수익률 ▲▼ + 증감 색, 수익금(원화)은 색만
    - trend=True (MY): 윗줄 맨 앞에 `▲상승추세` · `▼하락추세` 글자 14(200일 평균선 위 · 아래), 정보 사이는 점 없이 띄움 8
    - alerts=True (MY 보유 종목): 줄 아래 알림 칸(alert_box, 처음엔 숨김)
    - swipe=True (시안, 12-22 사용자): 오른쪽 = 넘겨보기 칸 — 두 짝을 옆으로 놓고 왼쪽으로 밀면 다음 짝(swipe_right)"""
    out = []
    LOGO = LOGO_BIG   # 보유 종목 `가격` 줄 로고 = 시총 목록과 같은 크기 (12-17 사용자)
    for i, (s, q, a) in enumerate(rows):
        c = s["p"]["c"]
        gain = (c - a) * q
        chg = s["p"]["chg"] or 0
        gk = gain * FX if m == "us" else gain   # 수익금 = 원화 (미국 종목은 환율로 바꿈, 평균 매수가는 산 통화 그대로)
        left = stock_left(s, esc(f"{q:,}주 · ") + ((usd_small(a, 14, 0.86, 1) if swipe else esc(money(a, m))) if m == "us" else won_html(a, 14)), logo=LOGO)   # 원 = 띄우고 2 작게
        # 오른쪽 = 윗줄 `오늘 등락 · 수익률`(15px, 사이 가운데 점) · 아랫줄 수익금 — 숫자는 모두 보통 굵기, `오늘` 글자 없음 (12-16 사용자: 굵게 뺌 · 구분선 → 가운데 점)
        # 12-16 사용자: 추세를 등락 앞으로 · 사이 가운데 점 뺌(사이 = 띄움 8)
        right = (f'<span style="flex:none;display:flex;flex-direction:column;align-items:flex-end;white-space:nowrap;">'
                 f'<span style="display:flex;align-items:center;gap:8px;font-size:15px;line-height:22px;">{trend_box(s) if trend else ""}{updown(chg, f"{abs(chg):.1f}%", 15)}'
                 f'{updown(gain, f"{abs((c - a) / a * 100):.1f}%", 15)}</span>'
                 f'<span style="font-size:16px;line-height:24px;font-weight:400;">{updown(gain, won_html(gk, 16), 16, tri=False)}</span></span>')
        if swipe:   # 왼쪽 칸 · 알림 내용 = 밀리는 상자 밖(고정) · 오른쪽 두 짝 · 카드 틀 = 밀리는 상자 안 — swipe_card 가 격자로 줄을 맞춘다
            out.append((left, swipe_right(s, m, gain, gk, c, a, chg), alert_items(s, m) if alerts else [], esc(s["u"])))
            continue
        row = (f'<span style="{dk.MULTI_ROW}{"" if i == 0 else dk.MULTI_SEP}">{left}'
               f'{right}</span>')
        box = alert_box(s, m) if alerts else ""
        if box:   # MY 보유 종목 = 같은 칸 안 줄 아래 알림 면 — 칸 여백 · 구분선은 바깥 칸이, 누르면 종목 페이지로 가는 것은 윗줄만
            pad = re.search(r"padding:[^;]+;", dk.MULTI_ROW).group(0)
            row = (f'<span style="display:block;{pad}{"" if i == 0 else dk.MULTI_SEP}">'
                   f'<span style="{dk.MULTI_ROW.replace(pad, "")}">{left}{right}</span>{box}</span>')
            row = row.replace('<span style="display:flex', f'<span data-row-link="1" data-href="{esc(s["u"])}" style="display:flex', 1)
        else:
            row = row.replace("<span ", f'<span data-row-link="1" data-href="{esc(s["u"])}" ', 1)
        out.append(row)
    if swipe:
        return SWIPE_CSS + swipe_card(out) + SWIPE_JS
    return f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{"".join(out)}</span></div>'


LOGO_BIG = 35   # 큰 로고 = 시총 목록(종목 모아보기)과 같은 지름 — 보유 종목 줄 · 모의투자 보유 줄 · 수익 탭 판 종목 줄 (12-17 사용자)


# 넘겨보기 시안 (12-22 사용자) — 강좌 · 칼럼의 넘겨 보기 표와 같은 방식: 종목 카드 하나가 큰 표, 카드째 한 번에 옆으로 민다(줄마다 따로 밀지 않음).
#   왼쪽 칸(로고 · 이름 · 수량 · 매수가) = 고정(sticky, 흰 바탕 — 밀리는 칸이 그 뒤로 사라짐).
#   처음 = 카드가 화면 오른쪽 밖으로 이어짐(오른쪽 끝이 안 보임) → 다 밀면 카드 오른쪽 끝(세로 테두리 · 둥근 모서리)이 화면 안 원래 선에 닫힘.
#   첫 짝(처음 보임) = 지금 가격: 윗줄 `▼하락추세  ▼0.4%`(추세 · 오늘 등락) · 아랫줄 종가 `$154.83`(오늘 등락 색), 앞 띄움 22 — 이 띄움 자리에서 사라짐
#   둘째 짝(밀면 보임) = 내 수익: 윗줄 수익률 `▲1.6%` · 아랫줄 수익금 `98,000원` — 둘 다 오른쪽 정렬
SWIPE_NW, SWIPE_W, SWIPE_GAP = 158, 116, 32   # 첫 짝 칸 폭(앞 띄움 포함) · 둘째 짝 칸 폭(앞 띄움 28 포함) · 첫 짝 앞 띄움 = 사라지는 선(22 → 32, 12-22 사용자: 왼쪽으로 10 더)
SWIPE_PEEK = 64   # 처음 화면 오른쪽 끝에 보이는 둘째 짝 폭 — 수익금 앞 두 자리(`98,877원` 의 98)가 보여 밀 수 있다는 걸 알게 (12-22 사용자)
# 구조 = 그래프 넘겨 보기와 같게 **고정할 것은 밀리는 상자 밖**(12-27 사용자: 끝에서 튕길 때 왼쪽 칸 · 알림 내용이 같이 끌려가던 것):
#   .ms-sw (격자 — 종목마다 두 줄: 종목 줄 · 알림 줄)
#     .ms-swc 밀리는 상자(모든 줄에 걸침, subgrid) > .ms-swk 카드(화면 오른쪽 밖까지) > .ms-swb 틀 · .ms-sws 구분선 · .ms-swg 두 짝 · .ms-swt 알림 바탕 오른쪽 끝 조각
#     .ms-swl 왼쪽 칸(상자 위에 얹음, 흰 바탕) · .ms-swa 알림 내용(상자 위에 얹음)
SWIPE_CSS = ("<style>.ms-sw{display:grid !important;position:relative;font-size:{FS};line-height:{LH};grid-template-columns:calc(100% + var(--gr,0px) - {L}px) minmax(0,1fr);}"
             ".ms-swc{grid-column:1/-1;display:grid;grid-template-rows:subgrid;grid-template-columns:100%;overflow-x:auto;overflow-y:hidden;-webkit-overflow-scrolling:touch;scrollbar-width:none;overscroll-behavior-x:contain;"   # 넘기기 = 표 · 그래프 넘겨 보기와 같은 브라우저 기본 밀기(가속 · 끝 탄력)
             "margin-right:calc(-1 * var(--gr,0px));border-left:1px solid #E2E8F0;border-radius:8px 0 0 8px;}.ms-swc::-webkit-scrollbar{display:none;}"   # 상자 = 화면 오른쪽 끝까지, 왼쪽 테두리는 상자가(밀어도 남음)
             ".ms-swk{grid-row:1/-1;display:grid;grid-template-rows:subgrid;grid-template-columns:minmax(0,1fr) {NW}px calc({W}px + var(--mx,0px)) 12px;box-sizing:border-box;width:calc(100% + {X}px + var(--gr,0px) + var(--mx,0px));padding-right:var(--gr,0px);}"   # 다 밀었을 때 카드 끝 = 원래 오른쪽 선
             ".ms-swb{grid-column:1/-1;grid-row:1/-1;background:#fff;border:1px solid #E2E8F0;border-left:0;border-radius:0 8px 8px 0;}.ms-sws{grid-column:1/-1;align-self:start;height:0;margin-right:1px;border-top:1px solid #E2E8F0;}"
             ".ms-swg{display:flex;flex-direction:column;justify-content:center;align-items:flex-end;white-space:nowrap;box-sizing:border-box;padding-top:{PAD}px;padding-bottom:{PAD}px;}.ms-swg.now{grid-column:2;padding-left:{GAP}px;}.ms-swg.mine{grid-column:3;padding-left:28px;}"
             ".ms-swl{grid-column:1;position:relative;z-index:1;box-sizing:border-box;margin:1px 0 0 1px;padding:{PAD1}px 0 {PAD}px 12px;background:#fff;}"   # 왼쪽 칸 = 흰 바탕으로 밀리는 칸을 가림 — 가로선(카드 위아래 선 · 줄 구분선) 1px 은 비켜서 아래 카드의 선이 보인다
             ".ms-swl.first{border-top-left-radius:7px;}.ms-swl.last{margin-bottom:1px;padding-bottom:{PAD1}px;border-bottom-left-radius:7px;}"
             ".ms-swl::after{content:'';position:absolute;right:0;top:0;bottom:0;width:1px;background:#F3F5F8;box-shadow:3px 0 8px rgba(15,23,42,.08);opacity:0;transition:opacity .15s;}"
             ".ms-swc.is-moved~.ms-swl::after{opacity:1;}"   # 밀기 시작하면 왼쪽 칸 오른쪽에 세로 구분선, 처음 자리로 돌아오면 사라짐 (12-22 사용자)
             # 알림 = 내용(.ms-swa)은 제자리 · 회색 바탕 오른쪽 끝 조각(.ms-swt)만 카드 오른쪽 끝을 따라 줄어든다. 왼쪽 = 로고 왼쪽 끝 선
             ".ms-swa,.ms-swt{box-sizing:border-box;margin:-{UPA}px 0 {DNA}px;background:{BG};border:1px solid {BD};}"
             ".ms-swa{grid-column:1/-1;position:relative;z-index:1;margin-left:13px;margin-right:21px;padding:9px 0 9px 9px;border-right:0;border-radius:8px 0 0 8px;white-space:normal;}"
             ".ms-swt{grid-column:1/4;justify-self:end;width:calc(var(--gr,0px) + var(--mx,0px) + {X} px + 20px);border-left:0;border-radius:0 8px 8px 0;}</style>")
SWIPE_CSS = (SWIPE_CSS.replace("{FS}", dk.SMALL).replace("{LH}", str(dk.LH_CARD)).replace("{L}", str(SWIPE_NW + SWIPE_W + 12 + 1 - (SWIPE_W + 12 - SWIPE_PEEK))).replace("{NW}", str(SWIPE_NW)).replace("{W}", str(SWIPE_W)).replace("{X} px", f"{SWIPE_W + 12 - SWIPE_PEEK}px").replace("{X}", str(SWIPE_W + 12 - SWIPE_PEEK))
             .replace("{PAD1}", str(dk.SEP_GAP - dk.VP - 2)).replace("{PAD}", str(dk.SEP_GAP - dk.VP - 1)).replace("{GAP}", str(SWIPE_GAP)).replace("{UPA}", str(dk.SEP_GAP - dk.VP - 1 - 12)).replace("{DNA}", str(dk.SEP_GAP - dk.VP - 1 + ALERT_EXTRA))
             .replace("{BG}", ALERT_BG).replace("{BD}", ALERT_BD))


def swipe_card(rows):
    """넘겨보기 카드 조립 — rows = [(왼쪽 칸 HTML, 오른쪽 두 짝 HTML, 알림 줄들, 종목 페이지 주소)]. 종목 i = 격자 줄 2i+1(종목 줄) · 2i+2(알림 줄).
    my_page.js rows() 가 같은 꼴을 브라우저에서 만든다 — 고치면 둘 다."""
    inner, over, n = '<span class="ms-swb"></span>', "", len(rows)
    for i, (left, right, items, u) in enumerate(rows):
        r, link = 2 * i + 1, f' data-row-link="1" data-href="{u}"'
        inner += (f'<span class="ms-sws" style="grid-row:{r};"></span>' if i else "") + right.replace('<span class="ms-swg', f'<span{link} style="grid-row:{r};" class="ms-swg')
        cls = "ms-swl" + (" first" if i == 0 else "") + (" last" if i == n - 1 else "")
        over += left.replace('<span style="', f'<span class="{cls}"{link} style="grid-row:{r};', 1)
        if items:
            inner += f'<span data-alert="1" hidden class="ms-swt" style="grid-row:{r + 1};"></span>'
            over += f'<span data-alert="1" hidden class="ms-swa" style="grid-row:{r + 1};"><span style="display:flex;flex-direction:column;gap:10px;">{"".join(items)}</span></span>'
    return (f'<div data-cards="1" class="ms-sw" style="margin:0 0 8px;" aria-label="옆으로 밀면 내 수익">'
            f'<div class="ms-swc" style="grid-row:1/span {2 * n};"><div class="ms-swk">{inner}</div></div>{over}</div>')


SWIPE_JS = ("<script>if(!window.__mssw){window.__mssw=1;"
            "document.addEventListener('scroll',function(e){var c=e.target;if(!c.classList||!c.classList.contains('ms-swc'))return;c.classList.toggle('is-moved',c.scrollLeft>2);},true);"   # 밀었는지 = 구분선 표시

            "var f=function(){var W=document.documentElement.clientWidth;document.querySelectorAll('.ms-sw').forEach(function(c){var p=c.parentElement.getBoundingClientRect();"
            "var g=Math.round(W-p.right);if(p.width)c.style.setProperty('--gr',(g>0&&g<=40?g:0)+'px');"
            f"var mx=0;[].forEach.call(c.querySelectorAll('.ms-swg.mine>*'),function(x){{mx=Math.max(mx,Math.ceil(x.getBoundingClientRect().width)-{SWIPE_W - 28});}});c.style.setProperty('--mx',mx+'px');}});}};window.__msswFit=f;"   # 평가 금액이 길면(억 단위) 둘째 짝 칸을 그만큼 넓힌다 — 밀리는 폭도 같이 늘어남   # 화면 오른쪽 여백을 재서 카드를 화면 끝까지(넓은 화면 = 여백이 커서 그대로 둠). 스크립트로 줄을 다시 그린 뒤에는 __msswFit 을 부른다
            # 처음 자리에서 오른쪽으로 미는 손가락만 받지 않는다(넘길 것이 없는 쪽으로 카드 · 화면이 따라 움직이던 것). 왼쪽으로 넘기는 쪽은 브라우저 기본 그대로
            "var T=null;document.addEventListener('touchstart',function(e){var c=e.target.closest&&e.target.closest('.ms-swc');T=c&&e.touches.length===1?{c:c,x:e.touches[0].clientX,y:e.touches[0].clientY,d:0}:null;},{passive:true});"
            "document.addEventListener('touchmove',function(e){if(!T)return;var dx=e.touches[0].clientX-T.x,dy=e.touches[0].clientY-T.y;if(!T.d){if(Math.abs(dx)<4&&Math.abs(dy)<4)return;T.d=Math.abs(dx)>Math.abs(dy)?1:2;}"
            "if(T.d!==1)return;var c=T.c,mx=c.scrollWidth-c.clientWidth;if(dx>0&&c.scrollLeft<=0&&e.cancelable)e.preventDefault();},{passive:false});"
            "window.addEventListener('load',function(){f();setTimeout(f,300);setTimeout(f,1000);});window.addEventListener('resize',f);document.addEventListener('click',function(){setTimeout(f,0);});}</script>")

def usd_small(v, px, ratio=0.8, up=1):
    """`$` 작게 · 위로 — 넘겨보기 시안 (12-22 사용자). 종가 = 숫자의 80% · 1px 위(3 → 2px 내림), 보조 줄 = 12px(숫자 14의 86% — 90% 는 정수 13 이라 숫자와 거의 같음) · 1px 위."""
    return f'<span style="font-size:{round(px * ratio)}px;vertical-align:{up}px;">$</span>{v:,.2f}'


def swipe_right(s, m, gain, gk, c, a, chg):
    """넘겨보기 칸 — 첫 짝 = 추세 · 오늘 등락 / 종가, 둘째 짝 = 수익률 / 평가 금액(수량 × 종가, 원화)."""
    last = next((x for x in ((s.get("t") or {}).get("ma") or []) if x[0] == 200), None)
    tr = updown(1 if last[2] else -1, "상승추세" if last[2] else "하락추세", 14) if last else ""   # 넘겨보기라 자리가 있어 `상승추세 · 하락추세` 글자까지
    top = "display:flex;align-items:center;gap:8px;font-size:14px;line-height:22px;"
    col = dk.UP if chg > 0 else dk.DOWN if chg < 0 else "#111"   # 종가 = 오늘 등락과 같은 색 (12-22 사용자)
    price = (usd_small(c, 16) if m == "us" else won_html(c, 16))
    now = (f'<span class="ms-swg now"><span style="{top}">{tr}{updown(chg, f"{abs(chg):.1f}%", 14)}</span>'
           f'<span style="font-size:16px;line-height:24px;color:{col};font-family:var(--num);">{price}</span></span>')
    val = gk * c / (c - a) if c != a else 0   # 지금 평가 금액(수량 × 종가, 원화) — 수익금이 아니라 원금에서 수익 · 손실을 더한 금액 (12-27 사용자)
    mine = (f'<span class="ms-swg mine"><span style="{top}">{updown(gain, f"{abs((c - a) / a * 100):.1f}%", 14)}</span>'
            f'<span style="font-size:16px;line-height:24px;">{updown(gain, won_html(val, 16), 16, tri=False)}</span></span>')
    return now + mine


DOT = '<span aria-hidden="true" style="flex:none;margin:0 6px;color:#9CA3AF;">·</span>'   # 정보 사이 = 가운데 점(세로 구분선 대신, 12-16 사용자)


def trend_box(s):
    """200일 평균선 위 = `▲상승추세` · 아래 = `▼하락추세` — 상자 없이 삼각형 + 글자(증감 색). 없으면 빈칸."""
    last = next((x for x in ((s.get("t") or {}).get("ma") or []) if x[0] == 200), None)
    if not last:
        return ""
    up = bool(last[2])
    t = (f'<span role="img" aria-label="{"상승추세" if up else "하락추세"}" title="{"상승추세" if up else "하락추세"}" '
         f'style="color:{dk.UP if up else dk.DOWN};white-space:nowrap;"><span style="font-size:{dk.tri_px(int(dk.TINY[:-2]))}px;vertical-align:1px;margin-right:2px;">{"▲" if up else "▼"}</span>추세</span>')   # `▲추세` · `▼추세` — 상승 · 하락 글자만 뺌, 색으로 가름 (12-22 사용자)
    return f'<span style="font-size:{dk.TINY};line-height:{dk.LH_TINY};">{t}</span>'   # 글자 = 보조 줄(`30주 · 평균 $152.40`)과 같은 크기 · 등락 앞 (12-17 사용자 — 전엔 삼각형만 14 · 글자는 줄 15 물려받음)


WHITE_BTN = ("display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;background:#fff;border:1px solid #B5BAC0;border-radius:8px;"
             "color:#111;font-size:16px;line-height:24px;font-weight:700;padding:11px 12px;white-space:nowrap;cursor:pointer;")   # 흰 버튼 = 가이드라인 10절 `.cm-login` 모양


GO = "border-color:#111;color:#111;"   # 실행 버튼(dk.BTN_GO) = 1px #111 테두리 · #111 굵은 글자 — 흰 버튼 꼴 위에 덮어씀
DEL = "border-color:var(--accent);color:var(--accent);"   # 삭제 = 글자 · 테두리 모두 강조색(1단 탭 `미국 종목` 밑줄과 같은 색, 12-22 사용자)
CANCEL = f"color:{dk.NOTE};font-weight:400;"   # 취소 = 흐린 글자 · 굵게 없음 — 옆 `저장` · `삭제`와 무게를 나눔 (12-18 사용자)




def stock_left(s, sub_html, logo=22):
    """종목 줄 왼쪽 — 로고 · 한글 이름(굵게 16) · 보조 줄(회색 14, 이름 글자 선) — `수익` 탭 종목 줄과 같은 간격 · 배치.
    logo = 로고 지름. 28 이상이면 시총 목록(종목 모아보기 row_html)과 같은 큰 로고 — 이름과 11 띄우고 두 줄의 세로 가운데 (12-17 사용자)."""
    big = logo >= 28
    img = dk.ticker_logo(s["s"], logo).replace("vertical-align:-4px;", "vertical-align:0;")
    img = img.replace("margin-right:6px;", "margin-right:11px;") if big else img
    return (f'<span style="display:flex;align-items:{"center" if big else "flex-start"};min-width:0;flex:1 1 auto;">'
            f'<span style="flex:none;display:flex;{"" if big else "height:24px;"}align-items:center;">{img}</span>'
            f'<span style="min-width:0;padding-right:8px;">'   # 긴 이름(한화에어로스페이스 · 삼성바이오로직스)이 오른쪽 숫자에 겹치지 않게 = 이름만 말줄임(관심 종목 차트 칸 이름과 같음), 보조 줄은 그대로
            f'<span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{esc(s["n"])}</span>'
            f'<span style="display:block;margin-top:3px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};white-space:nowrap;">{sub_html}</span></span></span>')   # 이름과 보조 줄 사이 +3 (12-16 사용자)


# 연필(수정) · 휴지통(삭제) — 아이콘 꼴 규칙(가이드라인 8절: viewBox 16 선 그림 · 끝 둥글게). 실제 적용 때 design_kit.ICON_GLYPHS 로 옮긴다
EDIT_GLYPH = '<path d="M10.5 2.5l3 3L6 13H3v-3l7.5-7.5z"/><path d="M9 4l3 3"/>'
CLOSE_GLYPH = '<path d="M4 4l8 8M12 4l-8 8"/>'
TRASH_GLYPH = '<path d="M2.5 4.5h11M6 4.5V3h4v1.5M4 4.5l.7 9h6.6l.7-9"/><path d="M6.8 7v4.5M9.2 7v4.5"/>'
ICON_BTN = ("display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;width:36px;height:36px;background:#fff;"
            "border:1px solid #E2E8F0;border-radius:8px;color:#111;cursor:pointer;")   # 머리 줄 뒤로 가기 버튼(.pr-back)과 같은 꼴 — 36 · 테두리 #E2E8F0 · 모서리 8


def icon_svg(glyph):
    return (f'<svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{glyph}</svg>')


def icon_btn(glyph, label, attrs=""):
    return f'<a{attrs} role="button" aria-label="{label}" title="{label}" style="{ICON_BTN}">{icon_svg(glyph)}</a>'


# `보유 종목 추가` = 늘 떠 있지 않고, `⊕ 보유 종목 추가`를 누를 때만 화면 아래에서 올라오는 창(뒤는 어둡게). 닫기 = X · 바깥 누르기 (12-14 밤 사용자)
SHEET_CSS = (f"<style>.ms-sheet{{position:fixed;left:0;right:0;top:0;bottom:0;z-index:1000;display:flex;align-items:flex-end;justify-content:center;background:rgba(15,23,42,0);transition:background .25s ease;overscroll-behavior:contain;touch-action:none;}}"
             f".ms-sheet.on{{background:rgba(15,23,42,.45);}}.ms-sheet-box{{transform:translateY(100%);transition:transform .28s cubic-bezier(.2,.8,.2,1);}}.ms-sheet.on .ms-sheet-box{{transform:none;}}"   # 열 때 밑에서 올라옴 · 닫을 때 내려감 (12-14 밤 사용자)
             f"@media (prefers-reduced-motion:reduce){{.ms-sheet,.ms-sheet-box{{transition:none;}}}}"
             f".ms-sheet[hidden]{{display:none;}}"
             f".ms-sheet-box{{width:100%;max-width:980px;box-sizing:border-box;max-height:88vh;overflow-y:auto;touch-action:pan-y;overscroll-behavior:contain;background:#fff;border-radius:16px 16px 0 0;padding:0 14px calc(14px + env(safe-area-inset-bottom));box-shadow:0 -4px 16px rgba(15,23,42,.08);}}"
             f".ms-sheet-head{{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:0 -14px 12px;padding:14px 14px;border-bottom:1px solid #E2E8F0;}}"
             f".ms-sheet-head b{{font-size:17px;line-height:24px;font-weight:700;color:#111;}}"
             f".ms-sheet-x{{flex:none;display:inline-flex;align-items:center;justify-content:center;width:36px;height:36px;padding:0;border:1px solid #E2E8F0;border-radius:8px;background:#fff;color:#111;cursor:pointer;}}"
             f"[data-ms-panel][hidden],[data-ms-sub][hidden],[data-ms-pen][hidden],[data-ms-trash][hidden]{{display:none !important;}}"
             f"[data-ms-row].on{{background:#F8FAFC;}}[data-ms-row].on:first-child{{border-radius:7px 7px 0 0;}}[data-ms-row].on:last-child{{border-radius:0 0 7px 7px;}}[data-ms-row].on:only-child{{border-radius:7px;}}"   # 지금 고치는 줄 = 회색 카드 바탕(#F8FAFC) (12-14 밤 사용자)
             f"[data-ms-row] [data-ms-open]{{cursor:pointer;}}"
             f"[data-ms-seg]{{position:relative;}}"
             f"[data-ms-seg=sell],[data-ms-seg=set]{{border-left:1px solid #E2E8F0 !important;margin-left:-1px;}}"
             f'[data-ms-seg=buy][aria-selected="true"]{{z-index:1;color:{dk.UP} !important;border-color:{dk.UP} !important;box-shadow:none !important;}}'
             f'[data-ms-seg=sell][aria-selected="true"]{{z-index:1;color:{dk.DOWN} !important;border-color:{dk.DOWN} !important;box-shadow:none !important;}}'
             f'[data-ms-seg=set][aria-selected="true"]{{z-index:1;color:#111 !important;border-color:#111 !important;box-shadow:none !important;}}</style>')   # 수정 칸 안 세 가지 = 모의투자 `거래` 탭(매수 · 매도 · 미체결)과 같은 스위치 — 고른 칸만 테두리 · 글자색: 추가 매수 상승색 · 매도 하락색 · 직접 수정 검정 (12-18 사용자)


# 매수 · 매도 메모 + `원인 찾기` (12-15 사용자) — 모의투자 주문 창의 `매수 이유 메모`와 같은 메모 칸.
# `원인 찾기` = 가격 원인 판정 기록(experiments/cause-records)이 운영에 붙으면 그 종목의 최근 원인 재료를 골라 메모에 넣는다. 목업 = 예시 문장
SEARCH_GLYPH = '<circle cx="7" cy="7" r="4.5"/><path d="M10.5 10.5L14 14"/>'
CAUSES = {   # 종목 → [(갈래, 날짜 11.20 꼴, 원인 한 줄)] 최신 먼저 — 목업 예시
    "NVDA": [("시장", "12.11", "반도체 업종 전체가 함께 오름"), ("뉴스", "12.09", "중국 수출용 칩 허가 소식"), ("실적", "11.20", "3분기 데이터센터 매출이 예상보다 높고 다음 분기 안내도 올림")],
    "TSLA": [("뉴스", "12.08", "로보택시 시범 지역을 넓힌다는 발표"), ("실적", "10.22", "3분기 인도 대수가 예상보다 많음")],
    "AAPL": [("실적", "10.30", "아이폰 매출이 예상보다 높음"), ("시장", "12.11", "기술주 전체가 함께 오름")],
    "005930.KS": [("공시", "12.10", "자사주 매입 결정 공시"), ("뉴스", "12.04", "HBM 공급 계약 소식")],
    "000660.KS": [("실적", "10.24", "3분기 영업이익이 역대 최대"), ("뉴스", "12.09", "HBM 추가 공급 소식")],
}
CAUSE_GEN = {"us": [("시장", "12.11", "S&P 500 전체가 함께 움직임")], "kr": [("시장", "12.11", "코스피 전체가 함께 움직임")]}
# 매수 · 매도 이유 갈래 — 보유 종목 편집 칸(추가 매수 · 매도)과 모의투자 주문 창이 같은 목록 · 같은 꼴을 쓴다(헌법 제10조). 투자 분석 · 성적표가 갈래마다 센다.
# 매수 = 전망 시나리오 근거 갈래와 같은 말. 하나만 고름 · 안 골라도 저장 · 주문됨 · 메모는 그대로
# 목록 원본 = why_names.json(차례 = 서버에 보내는 갈래 번호 — 순위 분석 카드 자료 rank_why_data.py 도 이 파일을 읽는다. 가운데에 끼우거나 차례를 바꾸지 않는다)
with open(os.path.join(HERE, "why_names.json"), encoding="utf-8") as _f:
    _WHY = json.load(_f)
BUY_WHY, SELL_WHY = _WHY["buy"], _WHY["sell"]
WHY_RULES = (".mi-whys{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px;}"
             ".mi-whys a{display:flex;align-items:center;justify-content:center;height:36px;padding:0 12px;border:1px solid #E2E8F0;border-radius:8px;font-size:14px;line-height:20px;color:#111;cursor:pointer;}"
             '.mi-whys a[aria-pressed="true"]{border-color:#111;font-weight:700;}')
WHY_JS = ("<script>(function(){if(window.__mswhy)return;window.__mswhy=1;document.addEventListener('click',function(e){var a=e.target.closest('[data-ms-why]');if(!a)return;"
          "var on=a.getAttribute('aria-pressed')==='true';a.parentNode.querySelectorAll('[data-ms-why]').forEach(function(x){x.setAttribute('aria-pressed','false');});"
          "a.setAttribute('aria-pressed',on?'false':'true');});})();</script>")   # 하나만 고름 · 한 번 더 누르면 풀림

CAUSE_CSS = ("<style>" + WHY_RULES + "[data-ms-cause-list][hidden]{display:none !important;}"
             "[data-ms-cause-pick]{display:flex;gap:8px;align-items:flex-start;width:100%;box-sizing:border-box;padding:10px 12px;border:0;border-top:1px solid #E2E8F0;background:none;font:inherit;text-align:left;cursor:pointer;}"
             "[data-ms-cause-pick]:first-of-type{border-top:0;}[data-ms-cause-pick]:hover{background:#F1F5F9;}</style>")


def bullet(text):
    """편집 칸 작은 제목 앞 점 글머리표 (12-22 사용자) — 14px 안내 글 = 점 2px(dk.dot_li 규칙), 글자 색과 같은 색."""
    return (f'<span style="display:inline-flex;align-items:center;gap:7px;"><span aria-hidden="true" style="flex:none;width:2px;height:2px;border-radius:50%;background:currentColor;"></span>{text}</span>')


def why_chips(side):
    """편집 칸 `매수 이유 (선택)` · `매도 이유 (선택)` 갈래 버튼 — 모의투자 주문 창과 같은 꼴(.mi-whys)."""
    lab = f"display:block;margin:10px 0 4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};"
    names = BUY_WHY if side == "buy" else SELL_WHY
    return (f'<span style="{lab}">{bullet(("매수" if side == "buy" else "매도") + " 이유 (선택)")}</span><span class="mi-whys" style="margin:0;">'
            + "".join(f'<a role="button" aria-pressed="false" data-ms-why="1">{esc(n)}</a>' for n in names) + '</span>')
CAUSE_JS = ("<script>(function(){if(window.__mscause)return;window.__mscause=1;document.addEventListener('click',function(e){var b=e.target.closest('[data-ms-cause]');"
            "if(b){var L=b.closest('[data-ms-memo]').querySelector('[data-ms-cause-list]');L.hidden=!L.hidden;b.setAttribute('aria-expanded',!L.hidden);return;}"
            "var p=e.target.closest('[data-ms-cause-pick]');if(p){var M=p.closest('[data-ms-memo]'),t=M.querySelector('textarea'),v=p.getAttribute('data-ms-cause-pick');"
            "t.value=t.value.trim()?t.value.trim()+' / '+v:v;M.querySelector('[data-ms-cause-list]').hidden=true;t.focus();}});})();</script>")   # 고르면 메모에 넣음(이미 적은 글이 있으면 뒤에 덧붙임) · 목록 닫힘


def memo_box(s, side):
    """매수 · 매도 메모 칸 — 위 줄 `매수 이유 메모 (선택)` + 오른쪽 `원인 찾기` 버튼, 아래 두 줄 입력. 버튼 = 그 종목 최근 원인 재료 목록이 열리고 누르면 메모에 들어감."""
    q = "매수 이유 메모" if side == "buy" else "매도 이유 메모"
    ph = "예: 다음 실적 발표 전까지 들고 간다" if side == "buy" else "예: 적어 둔 이유가 더는 맞지 않는다"
    btn = (f'<button type="button" data-ms-cause="1" aria-expanded="false" style="flex:none;display:inline-flex;align-items:center;gap:4px;height:30px;padding:0 10px;border:1px solid #E2E8F0;border-radius:6px;'
           f'background:#fff;font:inherit;font-size:13px;line-height:18px;font-weight:700;color:#111;cursor:pointer;">{icon_svg(SEARCH_GLYPH)}원인 찾기</button>')
    items = CAUSES.get(s["s"], []) + CAUSE_GEN[s["m"]]
    tag = lambda k: (f'<span style="flex:none;display:inline-block;padding:0 6px;border-radius:4px;background:#F1F5F9;font-size:12px;line-height:20px;color:#333;">{esc(k)}</span>')   # noqa: E731
    lst = (f'<span data-ms-cause-list="1" hidden style="display:block;margin:6px 0 0;border:1px solid #E2E8F0;border-radius:8px;background:#fff;overflow:hidden;">'
           f'<span style="display:block;padding:8px 12px;background:#F8FAFC;border-bottom:1px solid #E2E8F0;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">{esc(s["n"])} 최근 원인 · 누르면 메모에 들어갑니다</span>'
           + "".join(f'<button type="button" data-ms-cause-pick="{esc(d)} {esc(t)}">{tag(k)}<span style="min-width:0;"><span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">{esc(d)}</span>'
                     f'<span style="display:block;font-size:15px;line-height:22px;color:#111;">{esc(t)}</span></span></button>' for k, d, t in items)
           + '</span>')
    return (why_chips(side) + f'<span data-ms-memo="1" style="display:block;margin:10px 0 0;">'
            f'<span style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin:0 0 4px;">'
            f'<span style="font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">{bullet(q + " (선택)")}</span>{btn}</span>'
            f'<textarea rows="2" maxlength="200" placeholder="{ph}" style="display:block;width:100%;box-sizing:border-box;padding:10px 12px;border:1px solid #CBD5E1;border-radius:8px;'
            f'font:inherit;font-size:16px;line-height:24px;color:#111;background:#fff;resize:vertical;"></textarea>{lst}</span>')


def add_form(held, key=""):
    """`보유 종목 편집` 화면 부품 (key = 미국 · 한국 칸을 따로 부를 때 칸 이름이 겹치지 않게).
    ① 지금 보유 종목 = 종목 줄 + 오른쪽 연필(수정) — 누르면 그 줄 아래 수정 칸이 열리고 연필 옆에 휴지통(삭제)이 나온다 (12-14 밤 사용자)
    ② `보유 종목 추가` = `⊕ 보유 종목 추가`를 누를 때만 아래에서 올라오는 창. 입력 줄(종목 | 수량 | 평균 매수가) 세 줄 ·
       버튼 두 줄 `종목 추가`(관심 종목과 같은 회색 원 버튼) · `보유 종목 저장`(실행 버튼 dk.BTN_GO) — 10개를 넣어도 저장은 한 번(이 브라우저 localStorage, 서버 0 — 기획 3-2)"""
    sub = lambda s, q, a: esc(f"{q:,}주 · ") + (esc(money(a, s["m"])) if s["m"] == "us" else won_html(a, 14))
    # 연필 = 그 줄 바로 아래에 고치기 칸이 열린다: 수량 · 평균 매수가(지금 값이 들어 있음) + `취소` · `저장`. 종목 이름은 못 바꾼다(다른 종목이면 빼고 새로 넣기)
    # 삭제 = 수정 칸이 열릴 때 연필 옆에 나오는 휴지통 → 그 줄 안에서 확인(`취소` · `삭제`) — 한 번 더 눌러야 지워진다
    einp = ("display:block;width:100%;box-sizing:border-box;height:52px;padding:0 12px;border:1px solid #6B7280;border-radius:8px;"
            "font-size:18px;line-height:26px;color:#111;background:#fff;min-width:0;")   # 적어 넣는 칸이라 테두리 진하게 — 세 칸(추가 매수 · 매도 · 직접 수정) 모두, 주문 창 수량 칸과 같은 색 (12-18 사용자)
    elab = f"display:block;margin:0 0 4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};"

    # 고치기 세 칸 = 모의투자 `거래`(매수 · 매도 · 미체결)와 같은 스위치 부품 — 테마 `.seg-row.sl-joined` · `.seg`(종목 모아보기 CSS), 고른 칸 색은 SHEET_CSS 에서 (12-18 사용자)
    SEG = "display:flex;margin:0 0 10px;"

    def edit_panel(i, s, q, a):
        """연필 = 세 가지 고치기 — 저장하는 값은 늘 `수량 · 평균 매수가` 둘뿐(거래 기록은 남기지 않음).
          추가 매수 = 매수 수량 · 매수 가격 → 새 평균 = (지금 수량 × 평균 + 매수 수량 × 가격) ÷ 합친 수량 (화면에 바로 계산해 보여 줌)
          매도      = 매도 수량 · 매도 가격 → 수량만 줄고 평균은 그대로(매도 가격은 적기만, 실현 손익은 계산 · 저장하지 않음)
          직접 수정 = 수량 · 평균 매수가를 증권사 앱 숫자 그대로 덮어쓰기"""
        cur = "$" if s["m"] == "us" else "원"
        price = f"{a:,.2f}" if s["m"] == "us" else f"{a:,.0f}"
        gfmt = lambda v: "" if v is None else (f"{v:,.2f}" if s["m"] == "us" else f"{v:,.0f}")   # noqa: E731
        tg, st_ = GOALS.get(s["s"], (None, None))
        # 목표가 · 예상 손절가 = 종목마다 하나(선택), 추가 매수 · 직접 수정 칸에서 적고 고친다 (12-19 사용자). 투자 분석 · `확인할 것` 라벨이 읽는다
        goals = lambda: ('<span style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:10px 0 0;">'   # noqa: E731
                         + field(f"목표가 ({cur}) (선택)", gfmt(tg), cur) + field(f"예상 손절가 ({cur}) (선택)", gfmt(st_), cur) + '</span>')
        # 다른 회원은 어느 가격대에 샀나 = 사고팔 때 참고(투자 분석 탭에서 옮김, 12-19 사용자) — 접힌 칸, 열면 이 종목의 가격대별 회원 수(band_pane)
        band = lambda: (f'<details data-acc="1" style="display:block;margin:12px 0 0;">'   # noqa: E731
                        f'<summary style="list-style:none;cursor:pointer;display:flex;justify-content:space-between;align-items:center;gap:8px;padding:11px 0;'
                        f'font-size:15px;line-height:22px;font-weight:700;color:#111;">다른 회원은 어느 가격대에 샀나?{dk.ACC_CHEV}</summary>'
                        f'<span style="display:block;padding:0 0 6px;">{band_pane(s, a, flat=True)[0]}</span></details>')
        seg = (f'<span class="seg-row sl-joined" role="tablist" style="{SEG}">'
               + "".join(f'<button class="seg" type="button" role="tab" data-ms-seg="{k}" aria-selected="{"true" if n == 0 else "false"}">{t}</button>'
                         for n, (k, t) in enumerate((("buy", "추가 매수"), ("sell", "매도"), ("set", "직접 수정"))))
               + '</span>')
        field = lambda lab, val="", ph="", attrs="": (f'<span><span style="{elab}">{lab}</span><input style="{einp}" inputmode="decimal" value="{val}" placeholder="{ph}"{attrs}></span>')
        buy = (f'<span data-ms-sub="buy" style="display:block;"><span style="display:grid;grid-template-columns:1fr 1fr;gap:6px;">'
               + field("매수 수량 (주)", "", "주", ' data-ms-bq="1"') + field(f"매수 가격 ({cur})", "", cur, ' data-ms-bp="1"')
               + f'</span><span data-ms-preview="1" data-q="{q}" data-a="{a}" data-cur="{cur}" style="display:block;margin:8px 0 0;text-align:right;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">'
               f'지금 {q:,}주 · 평균 {price}{"" if cur == "$" else "원"}{" " if cur == "$" else ""}</span>{goals()}{memo_box(s, "buy")}{band()}</span>')
        sell = (f'<span data-ms-sub="sell" hidden style="display:block;"><span style="display:grid;grid-template-columns:1fr 1fr;gap:6px;">'
                + field("매도 수량 (주)", "", "주") + field(f"매도 가격 ({cur})", "", cur) + '</span>'
                f'<span style="display:block;margin:8px 0 0;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">수량만 줄고 평균 매수가는 그대로입니다. 전부 팔았으면 휴지통을 눌러 주세요.</span>{memo_box(s, "sell")}{band()}</span>')
        sets = (f'<span data-ms-sub="set" hidden style="display:block;"><span style="display:grid;grid-template-columns:1fr 1fr;gap:6px;">'
                + field("수량 (주)", f"{q:,}") + field(f"평균 매수가 ({cur})", price) + '</span>' + goals() +
                f'<span style="display:block;margin:8px 0 0;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">증권사 앱에 보이는 숫자를 그대로 적으면 됩니다.</span></span>')
        return (f'<span data-ms-panel="edit-{i}" hidden style="display:block;padding:0 12px 16px;">{seg}{buy}{sell}{sets}'
                f'<span style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:10px 0 0;">'
                f'<a data-mock="1" data-ms-close="1" style="{WHITE_BTN}{CANCEL}">취소</a><a data-mock="1" data-ms-close="1" data-ms-dirty="1" style="{WHITE_BTN}{GO}">저장</a></span></span>')   # 저장 = 실행 버튼(검은 테두리 · 검은 굵은 글자) · 취소 = 흐린 글자(12-18 사용자)

    def del_panel(i, s):
        return (f'<span data-ms-panel="del-{i}" hidden style="display:block;padding:0 12px 16px;">'
                f'<span style="display:block;font-size:15px;line-height:22px;color:#333;margin:0 0 8px;">{esc(s["n"])}을(를) 보유 종목에서 삭제할까요?</span>'
                f'<span style="display:grid;grid-template-columns:1fr 1fr;gap:6px;">'
                f'<a data-mock="1" data-ms-close="1" style="{WHITE_BTN}{CANCEL}">취소</a><a data-mock="1" data-ms-close="1" data-ms-dirty="1" style="{WHITE_BTN}{DEL}">삭제</a></span></span>')

    def row_btns(i):   # 수정 칸이 열리면 연필 대신 휴지통 · 닫기(X) — 닫기 = X 또는 칸 안 `취소` (12-14 밤 사용자)
        return (f'<span data-ms-trash="{i}" hidden style="display:inline-flex;gap:6px;">{icon_btn(TRASH_GLYPH, "삭제", f' data-mock="1" data-ms-open="del-{i}"')}'
                f'{icon_btn(CLOSE_GLYPH, "닫기", f' data-mock="1" data-ms-x="{i}"')}</span>'
                f'<span data-ms-pen="{i}">{icon_btn(EDIT_GLYPH, "수정", f' data-mock="1" data-ms-open="edit-{i}"')}</span>')

    def row_open(left, i):
        """종목 줄 왼쪽 = 연필과 같은 `편집 칸 열기` — 줄의 로고 · 이름 · 보조 줄 · 빈 자리 어디를 눌러도 열린다 (12-18 사용자).
        오른쪽 아이콘 칸(연필 · 휴지통 · 닫기)은 그대로 제 일을 한다."""
        return left.replace("<span ", f'<span data-mock="1" data-ms-open="edit-{i}" ', 1)

    rows = "".join(
        f'<span data-ms-row="{i}" style="display:block;{"" if n == 0 else dk.MULTI_SEP}"><span style="{dk.MULTI_ROW}">'
        f'{row_open(stock_left(s, sub(s, q, a), logo=LOGO_BIG), i)}'
        f'<span style="flex:none;display:flex;gap:6px;">{row_btns(i)}</span></span>'
        f'{edit_panel(i, s, q, a)}{del_panel(i, s)}</span>'
        for n, i, (s, q, a) in ((n, f"{key}{n}", h) for n, h in enumerate(held)))
    held_card = f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{rows}</span></div>'

    inp = ("display:block;width:100%;box-sizing:border-box;height:52px;padding:0 12px;border:1px solid #CBD5E1;border-radius:8px;"
           "font-size:18px;line-height:26px;color:#111;background:#fff;min-width:0;")   # 입력 칸 크게 44 → 52 · 글자 16 → 18
    head = f"font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};"
    COLS = "display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr) minmax(0,1.3fr);gap:6px;"
    lines = "".join(f'<div style="{COLS}margin:0 0 6px;"><span style="position:relative;min-width:0;"><input data-ms-stock="1" autocomplete="off" style="{inp}" placeholder="{ph}"></span>'
                    f'<input data-mock="1" style="{inp}" inputmode="numeric" placeholder="주">'
                    f'<input data-ms-price="1" style="{inp}" inputmode="decimal" placeholder="$ · 원"></div>'
                    for ph in ("엔비디아 · 005930", "", "", "", ""))   # 12-14 사용자: 처음부터 5줄
    chev = dk.ACC_CHEV
    xs = '<svg viewBox="0 0 14 14" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M3 3l8 8M11 3l-8 8"/></svg>'
    sheet = (SHEET_CSS + '<div class="ms-sheet" data-ms-sheet hidden><div class="ms-sheet-box" role="dialog" aria-modal="true" aria-label="보유 종목 추가">'
             f'<div class="ms-sheet-head"><b>보유 종목 추가</b><button type="button" class="ms-sheet-x" data-ms-sheet-x aria-label="닫기">{xs}</button></div>'
             f'<div style="{COLS}margin:0 0 6px;"><span style="{head}text-align:center;">종목</span><span style="{head}text-align:center;">수량</span><span style="{head}text-align:center;">평균 매수가</span></div>'
             f'{lines}'
             # 12-14 사용자: 두 버튼을 줄을 나눠 — ① `종목 추가`(오른쪽 정렬) = 관심 종목의 같은 버튼 그대로(회색 원 + 16/24 굵게, 가이드라인 10절 "같은 동작 = 이미 있는 버튼")
             #   ② `보유 종목 저장` = 실행 버튼(1px #111 테두리 · #111 굵은 글자, dk.BTN_GO) · 폭 전체
             f'<div style="margin:2px 0 0;text-align:right;"><a data-mock="1" style="display:inline-flex;align-items:center;gap:8px;padding:8px 0;font-size:16px;line-height:24px;font-weight:700;color:#111;cursor:pointer;">{SL.PLUS_ICON}종목 추가</a></div>'
             f'<a data-mock="1" style="{dk.BTN_GO}display:flex;align-items:center;justify-content:center;width:100%;margin:8px 0 0;font-size:16px;line-height:24px;padding:11px 12px;">보유 종목 저장</a>'
             '</div></div>')
    return held_card + CAUSE_CSS + CAUSE_JS + WHY_JS, sheet


def basis_text(trend=False):
    """`종가 기준입니다 ?` 글자 · 팝업만 (MY 는 목록 끝 줄 왼쪽에 둔다).
    trend = MY 종목 줄에 추세가 있을 때 — 가격 줄 오른쪽 `추세는 200일 평균선 기준` 을 이 줄과 한 문장으로 합침(12-16 사용자), 추세 설명은 팝업 앞 두 줄로."""
    text = "\n".join((["· 상승추세 : 종가가 200일 평균선보다 위에 있습니다.", "· 하락추세 : 종가가 200일 평균선보다 아래에 있습니다."] if trend else []) + [
        "· 수수료 · 세금 : 반영하지 않습니다.",
        f"· 미국 종목 : 금액은 현재 환율(1달러 {FX:,.0f}원)로 원화로 바꾸고, 수익률은 달러 그대로 계산합니다.",
        "· 저장 위치 : 이 브라우저에만 저장합니다. 방문 기록을 지우면 함께 지워집니다.",
        f"· 다른 기기로 옮기기 : 보낸 내용만 {KEEP_DAYS}일 동안 보관하고, 받으면 바로 지웁니다. 운영자는 열람하지 않습니다.",
        "· 추천 없음 : 공개 페이지의 정보를 보유 종목만 모아 보여 드립니다. 종목 추천이나 매매 판단을 드리지 않습니다."])
    # 길면 낱말 묶음 사이에서만 꺾이게(`평균 / 선` 처럼 낱말 안에서 꺾이던 것) — 묶음마다 한 줄 고정
    words = ("".join(f'<span style="white-space:nowrap;">{w}</span> ' for w in ("종가 기준 ·", "추세 200일 평균선")).strip()
             if trend else "종가 기준입니다")
    if trend:   # ? 는 처음부터 글자 앞(MY 규칙 · 묶음 span 뒤에 두면 tips_to_front 가 마지막 묶음 앞으로 옮김)
        return f'<span style="display:inline;">{dk.tip(text).replace(f"margin:0 {dk.TIP_GAP}px;", "margin:0 4px 0 0;")}{words}</span>'
    return f'<span style="display:inline;">{words}{dk.tip(text)}</span>'   # 줄글 = 길면 낱말 사이에서 꺾임(12-16)   # 문구 = `종가 기준입니다` 만


def fine_print(member=True):
    lines = ["계산 기준: 블로그 종목 페이지와 같은 종가입니다. 수수료 · 세금은 반영하지 않습니다. 미국 종목 금액은 현재 환율로 원화로 바꾸고, 수익률은 달러 그대로 계산합니다.",
             "적어 주신 종목 · 수량 · 평균 매수가는 이 브라우저에만 저장합니다. 우리 서버에는 보관하지 않습니다.",
             f"다른 기기로 옮길 때만 구글 로그인 후 보낸 내용을 {KEEP_DAYS}일 동안 보관하고, 받으면 바로 지웁니다. 운영자는 열람하지 않으며, 장애 대응 때만 최소한으로 확인합니다.",
             "이 화면은 공개 페이지의 정보를 보유 종목만 모아 보여 드리는 것입니다. 종목 추천이나 매매 판단을 드리지 않습니다."]
    out = "".join(f'<p style="{SMALL}">{esc(t)}</p>' for t in lines)
    if member:
        out += f'<p style="{SMALL}"><a data-mock="1" style="color:{dk.NOTE};text-decoration:underline;">이 브라우저에서 모두 지우기</a></p>'
    return f'<div data-related="1" style="margin:32px 0 0;padding:16px 0 0;border-top:1px solid #E2E8F0;">{out}</div>'   # data-related = 테마 탭 밖, 어느 탭에서나 맨 아래 (U5)


EMPTY_STK = "https://img.newfact.app/board/stickers/c_down_happy.webp"   # 손 흔드는 하락이 — 댓글 0 카드(comments/mock_comments.EMPTY_CARD, 11-28 확정)와 같은 그림


def empty_card(title, sub):
    """입력값이 없을 때 = 댓글 0 카드와 같은 꼴(캐릭터 그림을 쓰는 같은 디자인).
    흰 카드 · 1px #E2E8F0 · 모서리 12 · 그림자 · 안쪽 14 16 12 / 캐릭터 56 + 두 줄(16/24 보통 #111 · 14/22 #6B7280)을 한 묶음으로 가운데."""
    return (f'<div style="box-sizing:border-box;padding:14px 16px 12px;border:1px solid #E2E8F0;border-radius:12px;background:#fff;box-shadow:0 1px 6px rgba(15,23,42,.06);">'
            f'<div style="display:flex;align-items:center;justify-content:center;gap:10px;">'
            f'<img src="{EMPTY_STK}" alt="" width="56" height="56" style="flex:none;width:56px;height:56px;object-fit:contain;">'
            f'<div style="flex:0 1 auto;min-width:0;"><div style="font-size:16px;line-height:24px;font-weight:400;color:#111;">{esc(title)}</div>'
            f'<p style="margin:2px 0 0;font-size:14px;line-height:22px;color:#6B7280;">{esc(sub)}</p></div></div></div>')


STK = "../../comments/output/stickers/c_{}.webp"   # 캐릭터 컷 = 댓글 스티커 사본(그림 자산 대장)


def char_say(key, lines, px=72):
    """캐릭터 + 말풍선 — 모의투자 목업 부품(mock_invest.char_say)과 같은 꼴. 이 파일을 mock_invest 가 읽으므로 쓸 때 불러온다."""
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mock-invest"))
    import mock_invest as MI
    return MI.char_say(key, lines, px)


def head_label(label=NAME):
    return f'<span data-head-label="{label}" hidden></span>'


MOCK_JS = ("<script>(function(){function go(){var b=document.querySelector('[data-head-label]');if(b){var l=document.querySelector('.post-title-label')||document.querySelector('.post-title');"
           "if(l)l.textContent=b.getAttribute('data-head-label');}document.querySelectorAll('[data-mock]').forEach(function(e){e.addEventListener('click',function(ev){ev.preventDefault();});});"
           "document.querySelectorAll('[data-ms-open]').forEach(function(btn){btn.addEventListener('click',function(){var k=btn.getAttribute('data-ms-open');"
           "document.querySelectorAll('[data-ms-panel]').forEach(function(p){p.hidden=p.getAttribute('data-ms-panel')!==k||!p.hidden;});trash();});});"
           "function trash(){document.querySelectorAll('[data-ms-trash]').forEach(function(t){var i=t.getAttribute('data-ms-trash'),o=function(k){var p=document.querySelector('[data-ms-panel=\"'+k+'\"]');return p&&!p.hidden;};var on=o('edit-'+i)||o('del-'+i);t.hidden=!on;var pn=document.querySelector('[data-ms-pen=\"'+i+'\"]');if(pn)pn.hidden=on;var rw=document.querySelector('[data-ms-row=\"'+i+'\"]');if(rw)rw.classList.toggle('on',on);});}"
           "document.querySelectorAll('[data-ms-x]').forEach(function(x){x.addEventListener('click',function(){var i=x.getAttribute('data-ms-x');['edit-','del-'].forEach(function(k){var p=document.querySelector('[data-ms-panel=\"'+k+i+'\"]');if(p)p.hidden=true;});trash();});});"
                      "document.querySelectorAll('[data-ms-close]').forEach(function(b){b.addEventListener('click',function(){var p=b.closest('[data-ms-panel]');if(p)p.hidden=true;trash();});});"
           "document.querySelectorAll('[data-ms-panel^=edit]').forEach(function(p){var segs=p.querySelectorAll('[data-ms-seg]');"
           "function pick(k){segs.forEach(function(x){var on=x.getAttribute('data-ms-seg')===k;x.setAttribute('aria-selected',on?'true':'false');});p.querySelectorAll('[data-ms-sub]').forEach(function(x){x.hidden=x.getAttribute('data-ms-sub')!==k;});}"
           "segs.forEach(function(x){x.addEventListener('click',function(){pick(x.getAttribute('data-ms-seg'));});});pick('buy');"
           "var pv=p.querySelector('[data-ms-preview]'),bq=p.querySelector('[data-ms-bq]'),bp=p.querySelector('[data-ms-bp]');"
           "function num(v){return parseFloat(String(v||'').replace(/,/g,''))||0;}"
           "function upd(){var q=num(pv.getAttribute('data-q')),a=num(pv.getAttribute('data-a')),c=pv.getAttribute('data-cur'),nq=num(bq.value),np=num(bp.value);"
           "var f=function(v){return c==='$'?'$'+v.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2}):Math.round(v).toLocaleString('ko-KR')+'원';};"
           "if(nq>0&&np>0){var tq=q+nq;pv.textContent='저장하면 '+tq.toLocaleString('ko-KR')+'주 · 새 평균 '+f((q*a+nq*np)/tq);}"
           "else pv.textContent='지금 '+q.toLocaleString('ko-KR')+'주 · 평균 '+f(a);}"
           "[bq,bp].forEach(function(x){x.addEventListener('input',upd);});upd();});}"
           "if(document.readyState==='complete')go();else window.addEventListener('load',go);})();</script>")


def picker_js(st):
    """종목 칸 찾기. 실제 블로그는 검색 창이 이미 읽는 색인(search/us.json · kr.json, jsDelivr)을 그대로 쓴다 —
    새 파일 · 새 요청 없음. 목업은 같은 색인(이름 · 코드 · 별명 a)을 페이지에 넣어 흉내. 한 글자부터 · 맞는 것 전부 · 입력 칸 위로 펼침(칸이 화면 아래 고정이라).
    실제 블로그에 붙일 때는 search.js 의 ASSearch.attachSuggest(정식 · 간단 종목 전부 names.json)를 쓴다."""
    rows = [{"n": x["n"], "c": x["s"].split(".")[0], "m": x["m"], "a": [str(v).lower() for v in x.get("a", [])],
             "l": dk.ticker_logo(x["s"], 22)} for x in st.values()]
    data = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
    return ("<script>(function(){var S=" + data + ";"
            "function norm(t){return String(t||'').toLowerCase().replace(/\\s+/g,'');}"
            "function find(q){q=norm(q);if(q.length<1)return[];var out=[];S.forEach(function(x){var hit=norm(x.n).indexOf(q)>=0||x.c.toLowerCase().indexOf(q)===0||x.a.some(function(a){return norm(a).indexOf(q)===0;});"
            "if(hit)out.push(x);});out.sort(function(a,b){return (norm(a.n).indexOf(q)===0?0:1)-(norm(b.n).indexOf(q)===0?0:1)||norm(a.n).length-norm(b.n).length;});return out;}"
            "document.querySelectorAll('[data-ms-stock]').forEach(function(inp){var box=document.createElement('div');"
            "box.style.cssText='position:absolute;left:0;bottom:calc(100% + 4px);z-index:5;min-width:240px;max-height:320px;overflow-y:auto;background:#fff;border:1px solid #E2E8F0;border-radius:10px;box-shadow:0 6px 20px rgba(15,23,42,.12);display:none;';"
            "inp.parentNode.appendChild(box);"
            "function close(){box.style.display='none';}"
            "inp.addEventListener('input',function(){var r=find(inp.value);box.innerHTML='';if(!r.length){close();return;}"
            "r.forEach(function(x,i){var b=document.createElement('button');b.type='button';"
            "b.style.cssText='display:flex;align-items:center;width:100%;gap:0;padding:10px 12px;background:#fff;border:0;'+(i?'border-top:1px solid #F1F5F9;':'')+'text-align:left;cursor:pointer;font-size:16px;line-height:24px;color:#111;';"
            "b.innerHTML=x.l+'<span style=\\'font-weight:700;\\'>'+x.n+'</span><span style=\\'margin-left:auto;padding-left:10px;font-size:14px;color:#6B7280;\\'>'+(x.m==='us'?'미국':'한국')+' · '+x.c+'</span>';"
            "b.addEventListener('mousedown',function(e){e.preventDefault();inp.value=x.n;close();"
            "var pr=inp.closest('div').querySelector('[data-ms-price]');if(pr)pr.placeholder=x.m==='us'?'$':'원';});box.appendChild(b);});box.style.display='block';});"
            "inp.addEventListener('blur',close);});})();</script>")


MOVE_PAGE = "mock_my-page-move.html"   # 옮기기 한 화면(보내기 · 받아 오기, 12-18 사용자) — 옛 -send · -receive 두 화면을 합침
ORANGE_BTN = WHITE_BTN + "background:#F97316;border-color:#F97316;color:#fff;"


MV_CSS = ("<style>.mv-lab{font-size:16px;line-height:24px;font-weight:400;color:#333;}"
          "details[open]>summary .mv-lab{font-weight:700;color:#111;}</style>")   # 접기 줄 이름 = 보통 글자, 펼치면 굵게


def move_rows(held, attr=""):
    """옮기는 내용 = 이 브라우저에만 있는 것 전부(보유 종목 · 관심 종목 · 모의투자 · 설정). 줄마다 오른쪽 공식 접기 버튼 → 펼치면 무엇이 들어가는지.
    이름표는 보통 글자, 펼친 줄만 굵게(MV_CSS)."""
    def line(label, value, inner, first=False):
        sep = "" if first else dk.MULTI_SEP
        head = (f'<span class="mv-lab">{label}</span>'
                f'<span style="display:inline-flex;align-items:center;gap:4px;font-size:16px;line-height:24px;font-weight:700;color:#111;">{value}{dk.fold_btn()}</span>')
        return (f'<details data-acc="1" style="display:block;{sep}"><summary style="list-style:none;cursor:pointer;{dk.MULTI_ROW}">{head}</summary>'
                f'<div style="padding:0 12px 12px;font-size:14px;line-height:22px;color:#6B7280;white-space:normal;word-break:keep-all;">{inner}</div></details>')
    return (f'<div data-cards="1" {attr} style="margin:0 0 8px;"><span style="{dk.MULTI}">'
            + line("보유 종목", f"{len(held)}개", esc(" · ".join(s["n"] for s, _, _ in held)) + "<br>수량 · 평균 매수가 · 매수 · 매도 기록 · 메모", True)
            + line("관심 종목", f"{len(WATCH)}개", esc(" · ".join(WATCH)) + "<br>그룹 이름 · 차례")
            + line("모의투자", "1회차", "현금 · 보유 종목 · 거래 기록 · 미체결 주문 · 메모 · 지난 회차 기록")
            + line("설정", "", "홈 첫 화면 · 매수 가격대 공개 · 알림 읽음 표시")
            + '</span></div>' + MV_CSS)


def move_page(held):
    """다른 기기로 옮기기 = 한 화면 (12-18 사용자).
      처음: 한 줄 설명 → `이 기기의 내용` 줄 세 개 → `읽어보세요` 카드(접기 · 보관 · 지움 · 열람 안 함) → 보내기(주황) · 받아 오기(흰).
      보내기 → (구글 로그인) → 같은 자리에 `보냈습니다` 그림 판. 받아 오기 → (구글 로그인) → 보낸 날 · 받은 내용 줄 세 개 → 취소 · 이 내용으로 바꾸기.
      ?r=1 = 받아 오기 상태로 열림(보유 종목 빈 화면의 `받아 오기` 링크). 계산 기준 · 저장 방식 문단 · 지금 지우기 버튼은 뺌."""
    title = lambda t: f'<div style="margin:16px 0 8px;padding:0 {dk.ALIGN_PX}px;font-size:16px;line-height:24px;font-weight:700;color:#111;">{t}</div>'   # noqa: E731
    done = lambda key, head, sub: (   # noqa: E731
        f'<div style="display:flex;flex-direction:column;justify-content:center;align-items:center;min-height:calc(100svh - 240px);text-align:center;"><img src="{STK.format(key)}" alt="" width="96" height="96" style="display:block;margin:0 auto;width:96px;height:96px;object-fit:contain;">'
        f'<div style="margin-top:12px;font-size:18px;line-height:27px;font-weight:700;color:#111;">{head}</div>'
        f'<div style="margin-top:4px;font-size:15px;line-height:23px;color:#6B7280;word-break:keep-all;">{sub}</div></div>')
    # `읽어보세요` = `이 기기의 내용` 과 같은 카드 꼴, 오른쪽 공식 접기 버튼 → 펼치면 점 목록
    lis = "".join(dk.dot_li(esc(t), margin="0 0 8px") for t in (
        f"보낸 내용은 {KEEP_DAYS}일 동안 보관하고, 받으면 지웁니다.",
        "다시 보내면 앞서 보낸 내용은 새 내용으로 바뀝니다.",
        "보내도 이 기기에 적어 둔 내용은 그대로 남습니다.",
        "운영자는 보낸 내용을 열람하지 않습니다."))
    read = (f'<div data-cards="1" style="margin:0 0 8px;"><span style="{dk.MULTI}"><details data-acc="1" style="display:block;">'
            f'<summary style="list-style:none;cursor:pointer;{dk.MULTI_ROW}"><span class="mv-lab">읽어보세요</span>{dk.fold_btn()}</summary>'
            f'<ul style="margin:0;padding:0 12px 6px 20px;list-style:none;font-size:15px;color:#333;white-space:normal;word-break:keep-all;">{lis}</ul></details></span></div>')
    start = (f'<div data-mv="start">'
             + title("이 기기의 내용") + move_rows(held) + read
             + f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:12px 0 16px;">'
               f'<a role="button" data-mv-go="sent" style="{ORANGE_BTN}">보내기</a><a role="button" data-mv-go="recv" style="{WHITE_BTN}">받아 오기</a></div></div>')
    sent = (f'<div data-mv="sent" hidden>'
            + done("up_walk", "보냈습니다", f"다른 기기에서 이 화면을 열고 <b style=\"color:#111;\">받아 오기</b>를 누르세요.<br>{KEEP_UNTIL}까지 보관합니다.")
            + '</div>')
    recv = (f'<div data-mv="recv" hidden>'
            + title(f"{SENT_ON}에 보낸 내용") + move_rows(held)
            + f'<p style="{SMALL}margin:8px 0 0;">받으면 이 기기의 내용이 이 내용으로 바뀝니다.</p>'
            + f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:12px 0 8px;">'
              f'<a role="button" data-mv-go="start" style="{WHITE_BTN}">취소</a><a role="button" data-mv-go="got" style="{ORANGE_BTN}">이 내용으로 바꾸기</a></div></div>')
    got = (f'<div data-mv="got" hidden>'
           + done("down_thumb", "받아 왔습니다", "보유 종목 · 관심 종목 · 모의투자 · 설정을 바꿨습니다.<br>보관한 내용은 지웠습니다.")
           + '</div>')
    js = ("<script>(function(){function show(k){document.querySelectorAll('[data-mv]').forEach(function(e){e.hidden=e.getAttribute('data-mv')!==k;});"
          "var l=document.querySelector('[data-seo-lead]');if(l)l.hidden=k!=='start';window.scrollTo(0,0);}"
          "document.querySelectorAll('[data-mv-go]').forEach(function(b){b.addEventListener('click',function(){show(b.getAttribute('data-mv-go'));});});"
          "if(/[?&]r=1/.test(location.search))show('recv');})();</script>")
    return (f'<p data-seo-lead="1" style="{dk.SEO_LEAD}">폰 · PC 를 바꿀 때 같은 구글 계정으로 옮깁니다.</p>'
            + start + sent + recv + got + js
            + '<style>.post-shell .post-nav,.post-shell.ends-text .post-nav{border-bottom:0 !important;}</style>')   # 목록 줄 아래 구분선 빼기


def write(body, name, title, label=NAME):
    path = dk.write_mock(head_label(label) + '<span data-no-share="1" hidden></span>' + dk.align_titles(dk.WRAP_OPEN + body + dk.WRAP_CLOSE), os.path.join(OUT, name), title)
    if path:
        pg = open(path, encoding="utf-8").read().replace("</body>", MOCK_JS + (PICKER or "") + "</body>", 1)
        open(path, "w", encoding="utf-8").write(pg)
    print(f"[보유 종목] {name}")


PICKER = None


def main():
    global PICKER
    os.makedirs(OUT, exist_ok=True)
    st = load()
    PICKER = picker_js(st)
    held = [(st[k], q, a) for k, (q, a) in HOLD.items() if k in st]

    # 옛 단독 `보유 종목` 화면(mock_my-stocks.html · -empty) = 12-14 밤 MY `보유 종목` 탭으로 옮겨 지움(부품은 이 파일 함수 그대로 씀)

    write(move_page(held), MOVE_PAGE, "다른 기기로 옮기기", "다른 기기로 옮기기")   # 한 화면 (12-18 사용자)

    # 보내기를 누른 뒤 (구글 로그인 끝) — 보관 기한 · 받는 법 · 지금 지우기
    names = " · ".join(s["n"] for s, _, _ in held)
    send = (f'<p data-seo-lead="1" style="{dk.SEO_LEAD}">보유 종목 {len(held)}개 · 관심 종목 {len(WATCH)}개 · 홈 첫 화면을 보냈습니다. 다른 기기에서 받아 오세요.</p>'
            + dk.dcard(f'<div style="font-size:17px;line-height:26px;font-weight:700;color:#111;">{KEEP_UNTIL}까지 보관합니다</div>'
                       f'<div style="font-size:15px;line-height:24px;color:#333;margin:4px 0 0;">보유 종목 · {esc(names)}</div>'
                       f'<div style="font-size:15px;line-height:24px;color:#333;">관심 종목 · {esc(" · ".join(WATCH[:5]))} 외 {len(WATCH) - 5}개</div>'
                       f'<div style="font-size:15px;line-height:24px;color:#333;">홈 첫 화면 · 미국</div>')
            + char_say("up_walk", ["다른 기기에서 이 페이지를 열고, 같은 구글 계정으로 받아 오기를 누르세요.", "받으면 보관한 내용은 바로 지워집니다."])
            + f'<div style="margin:12px 0 8px;"><a data-mock="1" style="{WHITE_BTN}width:100%;">보낸 내용 지금 지우기</a></div>'
            + f'<p style="{SMALL}">{KEEP_DAYS}일 안에 받지 않으면 자동으로 지워집니다. 이 기기에 적어 둔 내용은 그대로 남습니다.</p>'
            + fine_print(member=False))
    write(send, "mock_my-page-send.html", "다른 기기로 옮기기 · 보내기", "다른 기기로 옮기기")

    # 새 기기에서 받아 오기 (구글 로그인 끝) — 보관된 목록 · 받아 오기 · 지우기
    rows = "".join(f'<span style="display:block;{"" if i == 0 else dk.MULTI_SEP}"><span style="{dk.MULTI_ROW}">{stock_left(s, esc(f"{q:,}주 · 평균 ") + (esc(money(a, s["m"])) if s["m"] == "us" else won_html(a, 14)))}</span></span>'
                   for i, (s, q, a) in enumerate(held))
    receive = (f'<p data-seo-lead="1" style="{dk.SEO_LEAD}">{SENT_ON}에 보낸 보유 종목 {len(held)}개 · 관심 종목 {len(WATCH)}개 · 홈 첫 화면이 있습니다.</p>'
               + f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{rows}</span></div>'
               + f'<p style="{SMALL}margin:8px 0 0;">관심 종목 {len(WATCH)}개 · {esc(" · ".join(WATCH[:5]))} 외 {len(WATCH) - 5}개 · 홈 첫 화면 미국</p>'
               + f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:12px 0 8px;">'
                 f'<a data-mock="1" style="{WHITE_BTN}">지우기</a><a data-mock="1" style="{WHITE_BTN}border-color:#111;">받아 오기</a></div>'
               + char_say("down_thumb", ["받으면 이 기기의 보유 종목 · 관심 종목 · 홈 첫 화면이 받은 내용으로 바뀝니다.", "보관한 내용은 바로 지워집니다."])
               + f'<p style="{SMALL}">{KEEP_UNTIL}이 지나면 자동으로 지워집니다.</p>'
               + f'<p style="{SMALL}">보관된 내용이 없으면 "보관된 내용이 없습니다. {KEEP_DAYS}일이 지났거나 이미 받았습니다."만 보입니다.</p>'
               + fine_print(member=False))
    write(receive, "mock_my-page-receive.html", "다른 기기로 옮기기 · 받아 오기", "다른 기기로 옮기기")

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
