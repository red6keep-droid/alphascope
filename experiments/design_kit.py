"""디자인 가이드라인(디자인-가이드라인.md) 공통 조각 — 데일리 리포트·트럼프 트렌드 렌더러가 같이 쓴다 (2026-10-11).

엔비디아 리포트(experiments/nvda-report/render_html.py)에서 굳은 규칙을 그대로 옮겼다: 18px 본문, 21px 구획 제목, 카드 A·C·D·E·F,
안내 글은 ⓘ + 14px 회색, 라벨은 외곽선 알약 16px, 링크는 아이콘, 날짜는 점 표기. 숫자는 파이썬이 그린다.
의존성 없음 — 각 파이프라인은 sys.path 에 experiments/ 를 넣고 `import design_kit as dk` 로 쓴다.
"""

import html as html_mod
import json
import math
import os
import re

UP, DOWN, MUTED, WARN = "#d93025", "#1a73e8", "#9CA3AF", "#e8710a"   # MUTED = 흐림(상태 색, 글자 세 톤 밖, P496 — 옛 #999)
SUB = "#6B7280"   # 글자 세 톤의 회색 (P496, 2026-11-11 — 옛 #7A7A7A)
_SUB_OLD = "#7A7A7A"   # 카드 보조 글(보조 줄·· 현재가·/ 100·날짜) — #999 보다 20% 진하게. "—" 자리 표시는 MUTED 그대로
NOTE = "#6B7280"          # 안내 글 회색
BODY, SMALL, TINY, MICRO = "19px", "19px", "14px", "14px"   # 본문 18 → 19   # 안내 글(14px)을 빼고 모두 18px
NAME = "16px"   # 가로 구분선이 있는 카드의 왼쪽 정보(구분명)
EMPH_NAME = "19px"   # 본문과 같이 19 (2026-10-13)   # 강조 카드(색 배경: 상태·결론·흐름·강조 C 카드)의 왼쪽 정보는 18px
EMPH_Q, LH_EMPH_Q = "18px", "30px"   # 강조(상태) 카드 머리 줄 질문 · 대답 — 19 → 18, 행간도 같은 비율 32 → 30. 행간 반쪽은 그대로 6 이라 위아래 보이는 여백은 같다
PILL_SIZE = "14px"   # 라벨(알약)은 어디서나 14px
# 카드 위아래 여백은 "보이는 여백"으로 정한다.
# 보이는 여백 = padding + 행간 반쪽(18px 글자 · 행간 24 → 약 2px). 그래서 위아래 padding = 목표 − VP. 카드 안 첫·끝 목록의 margin 은 ul 의 음수 margin 으로 지운다.
VP = 2
SEP_GAP = 22   # 줄 padding = 22 − VP − 1(보조 줄 · 괄호 글자 상자, 잰 값에 맞춤). 가로 구분선이 있는 콘텐츠 카드(C · E · G · 막대 줄 · H · 글 항목 카드)의 구분선 위아래 · 카드 가장자리 보이는 22px — 강조 카드 · 버튼 제외
# 강조 카드(색 배경: 상태 · 결론 · 흐름 · 데일리 머리 · 강조 글머리표): 18px 글 행간 32, 카드 위 · 아래 보이는 여백 24.
# 행간 32 · 18px 글자의 반쪽 ≈ 6px = VP_EMPH → padding = 24 − 6 (끝 줄이 14px 글이면 − 2). 가로 구분선이 여러 개인 강조 C 카드만 위아래 14 그대로("구분선이 여러 개 있는 건 기존 유지")
LH_EMPH, VP_EMPH, EMPH_PAD = "32px", 6, 24
H2_SIZE = "22px"   # 구획 제목 21 → 22
LH_BODY, LH_CARD, LH_TINY, LH_H2 = "35px", "24px", "20px", "28px"   # 구획 제목 22px → 행간 28 (2026-10-13)   # 행간은 px 정수만. 본문(카드 밖 문단·글머리표)·툴팁 34 · 카드 안 18·16px 24 · 16px 카드 이름도 24 · 14px 안내 20 · 21px 구획 제목 27. 행간 숫자를 직접 적지 말고 이 상수만
H2 = f"position:relative;color:#111;font-size:{H2_SIZE};font-weight:700;line-height:{LH_H2};margin:28px 0 11px;padding:0;display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 10px;"
H2_LINE = "border-bottom:2px solid #eee;padding-bottom:6px;"
_NO_LINE_START = re.compile(r'^\s*(<(?:div|ul) style="(?:overflow-x:auto;|background:)|<div style="[^"]*border:1px solid[^"]*border-radius|<div data-cards|<div data-lead|<img\b|<details\b)')   # 외곽선 + 둥근 모서리 카드로 시작해도 선 없음(11-28, 모의투자 순위 · 계정)
CARD = f"background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:{14 - VP}px 14px;line-height:{LH_CARD};"   # 보이는 위아래 14px
CARD_DIR = {"positive": ("#FFF7EE", "#FEE6CA"), "negative": ("#EFF6FF", "#D6E8FE"), "neutral": ("#F8FAFC", "#E2E8F0"), "uncertain": ("#F5F3FF", "#E8E4FE")}   # 테두리 positive · negative 10% · uncertain 15% 밝게
PILL = {"area": ("#CBD5E1", "#334155"), "positive": ("#FCA5A5", "#B91C1C"), "negative": ("#93C5FD", "#1D4ED8"),
        "uncertain": ("#FDBA74", "#C2410C"), "neutral": ("#CBD5E1", "#64748B"),
        "good": ("#86EFAC", "#15803D")}   # 신호등 🟢 정상·양호
PILL_BG = {"positive": "#FEF2F2", "negative": "#EFF6FF", "good": "#F0FDF4"}
BAR_PASTEL = {"positive": ("#F8C4BF", "#7F1D1D"), "negative": ("#BCD3F5", "#1E3A8A"), "uncertain": ("#FADDB0", "#7C2D12"), "neutral": ("#E2E8F0", "#475569")}
COL_L = "flex:0 0 65%;max-width:65%;min-width:0;white-space:normal;"
COL_L75 = "flex:0 0 80%;max-width:80%;min-width:0;white-space:normal;"   # 이름은 그대로, 값은 80%   # 값이 짧은 카드 (오른쪽 값 모두 5자 미만)   # 카드 왼쪽 65%
COL_R = "flex:1 1 0;min-width:0;text-align:right;white-space:normal;word-break:keep-all;"   # 카드 오른쪽 35%
ROW = (f"display:flex;justify-content:space-between;align-items:center;gap:12px;margin:0 0 6px;padding:{10 - VP}px 12px;"   # A 기준 카드 보이는 10px
       f"background:#fff;border:1px solid #E2E8F0;border-radius:8px;white-space:nowrap;line-height:{LH_CARD};")
ROW_UP, ROW_DOWN = "background:#FFF7EE;border-color:#FEE6CA;", "background:#EFF6FF;border-color:#D6E8FE;"
MULTI = f"display:block;margin:0 0 6px;background:#fff;border:1px solid #E2E8F0;border-radius:8px;font-size:{SMALL};line-height:{LH_CARD};"
MULTI_ROW = f"display:flex;justify-content:space-between;align-items:center;gap:12px;padding:{SEP_GAP - VP - 1}px 12px;white-space:nowrap;line-height:{LH_CARD};"   # 가로 구분선 기준 위아래 14px, 카드 가장자리도 같게
MULTI_SEP = "border-top:1px solid #E2E8F0;"
INFO_ICON = ('<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" style="vertical-align:-2px;margin-right:4px;" fill="none" stroke="currentColor" stroke-width="1.6">'
             '<circle cx="8" cy="8" r="6.5"/><path d="M8 7.2v4" stroke-linecap="round"/><circle cx="8" cy="5" r=".9" fill="currentColor" stroke="none"/></svg>')
QUESTION_ICON = ('<svg viewBox="0 0 16 16" width="20" height="20" aria-hidden="true" style="display:block;" fill="none">'   # 원 선 1.2 × 20/16 = 보이는 1.5px (2026-10-13)
                 '<circle cx="8" cy="8" r="6.5" stroke="currentColor" stroke-width="1.2"/>'
                 '<text x="8" y="11.6" text-anchor="middle" fill="currentColor" stroke="none" font-family="Arial, Helvetica, sans-serif" font-size="11" font-weight="700">?</text></svg>')   # ? 는 또렷한 글꼴의 글자
LINK_ICON = ('<svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true" style="vertical-align:-1px;" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round">'
             '<path d="M4.5 11.5 11.5 4.5"/><path d="M6 4.5h5.5V10"/></svg>')
NEW_PILL = ('<span style="display:inline-block;background:#B91C1C;color:#fff;border-radius:3px;padding:1px 4px;font-size:10px;font-weight:700;'
            'line-height:12px;vertical-align:middle;margin-left:4px;">N</span>')   # 10/12 홀짝 · 위아래 1 (2026-11-07, 옛 10/13 · 1 0)
WRAP_OPEN = ('<div data-design="2" style="font-family:\'AS Num\',-apple-system,\'Apple SD Gothic Neo\',\'Malgun Gothic\',sans-serif;'
             f'font-size:{BODY};line-height:{LH_BODY};color:#333;">')   # 본문 행간 34px — 카드는 각자 LH_CARD 24px 를 단다
WRAP_CLOSE = "</div>"
SEO_LEAD = f"font-size:{BODY};line-height:{LH_BODY};color:#333;margin:0 0 12px;word-break:keep-all;"   # 글 맨 앞 요약 p[data-seo-lead] — 본문과 같은 19px · 행간 34. 모든 리포트 · 종목 페이지 공통
_ISO_DAY = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
_PAREN = re.compile(r"\s*(\([^()]*\))")


def esc(t):
    """값을 문자열로 바꾼 뒤 HTML 특수 기호를 이스케이프한다(따옴표는 그대로)."""
    return html_mod.escape(str(t), quote=False)


def day(t):
    """2026-10-09 → 2026.10.9 (가이드라인 3-3). 문자열 안의 날짜를 모두 바꾼다."""
    return _ISO_DAY.sub(lambda m: f"{int(m.group(1))}.{int(m.group(2))}.{int(m.group(3))}", str(t)) if t else t


def paren(name_html):
    """카드 구분명의 (…) 부분을 한 단계 작게·보통 굵기로 (이미 이스케이프된 HTML)."""
    return _PAREN.sub(lambda m: f' <span style="display:inline-block;font-size:{MICRO};line-height:20px;font-weight:400;">{m.group(1)}</span>', name_html)   # 행간 20 = 14px 짝 (2026-11-07, 19/29 제목 안에서 14/29 가 됐다)   # inline-block: 한 줄에 못 들면 괄호째 다음 줄로


def arrow(v, digits=2, unit="%"):
    """증감 ▲ 빨강 · ▼ 파랑 · 0 회색, 숫자는 절댓값."""
    if v is None:
        return f'<span style="color:{MUTED};">—</span>'
    col = UP if v > 0 else DOWN if v < 0 else MUTED
    tri = "▲" if v > 0 else "▼" if v < 0 else "–"
    return f'<span style="color:{col};font-weight:700;white-space:nowrap;">{tri}&nbsp;{abs(v):.{digits}f}{unit}</span>'


# 삼각형 크기 = 눈으로 옆 숫자 높이의 80%. ▲ 글리프 높이는 글자 크기의 0.82, 숫자는 0.73 이라 글자 크기의 80% 로 만들면 눈으로 91% 였다(실측)
# → 글자 크기 × 0.714 (= 0.8 × 0.727 ÷ 0.815). 16 → 11 · 18 → 13 · 19 → 14 · 22 → 16.
TRI_RATIO = 0.714


def tri_px(px):
    """글자 크기 px 에 TRI_RATIO 를 곱해 반올림한 삼각형 크기를 돌려준다."""
    return round(px * TRI_RATIO)


EMPH_TRI = tri_px(18)   # 강조 카드 답 앞 ▲ · ▼ — 답 글자 18 → 13
_EMPH_TRI_RE = re.compile(r"(^|>)([▲▼])( ?)")   # 뒤 띄어쓰기 = 줄바꿈 없는 칸


PRICE_TRI = tri_px(19)   # 가격 카드 머리 줄 등락 `▲ 2.36%` 의 ▲ · ▼ — 가격 글자 19 → 14


def emph_tri(html, px=None, every=False):
    """강조 카드 답(오른쪽) 앞 ▲ · ▼ 만 px(기본 EMPH_TRI)로. 이미 줄인 답(data-tri)은 그대로.
    every=True = 문단 안 모든 ▲ · ▼."""
    px = px or EMPH_TRI
    s = str(html or "")
    if "data-tri" in s:
        return s
    out = _EMPH_TRI_RE.sub(lambda m: f'{m.group(1)}<span data-tri="1" style="font-size:{px}px;vertical-align:1px;">{m.group(2)}</span>{chr(160) if m.group(3) else ""}', s, count=0 if every else 1)
    return f"<span>{out}</span>" if out != s else s   # 답 칸이 inline-flex 라 통째로 감싼다 — 안 감싸면 ▲ 뒤 공백이 flex 항목 사이에서 사라짐


def dash():
    """흐린 색(MUTED)으로 칠한 엠대시 span html 을 돌려준다."""
    return f'<span style="color:{MUTED};">—</span>'


# 차트 제목 — 앞에 ※ · 한 단계 작게(19 → 16px) · 굵게 (). 뒤에 제목 글 + </span>
CHART_MARK = '<span style="font-weight:400;font-size:14px;position:relative;top:-2px;">※</span> '   # 정수 px (2026-11-06 0-9: 옛 .85em = 13.6px · top −.05em−1 = −1.8px) — 16px 제목 기준 14 · −2.   # ※ 는 보통 굵기 · 조금 작게 · 위로 보정 — 폰 글꼴에서 굵은 ※ 가 무겁고 가운데가 안 맞았다
_CHART_TITLE_STYLE = f"display:block;font-weight:700;color:#111;font-size:{NAME};line-height:{LH_CARD};"
CHART_TITLE = f'<span style="{_CHART_TITLE_STYLE}">' + CHART_MARK
CHART_TITLE_GAP = 4   # 강조 카드 안 그래프 제목 칸 ~ 그래프(흰 카드) — 모든 그래프 같게 (P176). 눈에 보이는 간격(굵은 글자 아래 → 테두리) = 이 값 + 행간 여유 3 = 7
CHART_STACK_GAP = 10   # 상태 카드에서 그래프 바로 아래 또 그래프 — 아래 그래프 제목 위를 이만큼 더 (P176 5 → P179 10). 보이는 간격(위 흰 카드 아래 → 아래 제목 글자 위) = 24, 가격 카드 안 구분선 없는 영역 사이와 같다 (구분선 있으면 +1 = 25)
CHART_TITLE_M = f'<span style="{_CHART_TITLE_STYLE}margin:0 0 {CHART_TITLE_GAP}px;">' + CHART_MARK   # 아래 6px 를 두던 질문 카드 안 차트 제목


def h2(t, line=True, summary="", tab=None, aside="", one_line=False):
    """구획 제목. tab = 이 구획이 들어갈 탭 이름 (가이드라인 11절) — 테마 JS가 h2[data-tab]을 읽어 탭을 만든다."""
    sm = (f' <span data-summary="1" style="font-size:{TINY};line-height:{LH_TINY};font-weight:400;color:{NOTE};white-space:normal;flex:1 1 220px;">{INFO_ICON}{summary}</span>'
          if summary else "")
    tb = f' data-tab="{esc(tab)}"' if tab else ""
    st = H2.replace("flex-wrap:wrap;", "flex-wrap:nowrap;") if one_line else H2   # one_line: 제목과 aside 를 폰에서도 한 줄로
    return f'<h2{tb} style="{st}{H2_LINE if line else ""}">{esc(t)}{sm}{aside}</h2>'   # aside = 제목 줄 오른쪽 요소 (캡슐 줄 등)


def section(title, html, summary="", line=None, tab=None, aside="", one_line=False):
    """제목(+옆 요약) + 내용. 바로 아래가 카드·표·그림이면 구분선을 긋지 않는다 (가이드라인 2절)."""
    if line is None:
        line = not _NO_LINE_START.match(html or "")
    return h2(title, line=line, summary=summary, tab=tab, aside=aside, one_line=one_line) + (html or "")


ALIGN_PX = 6   # 좌측 기준선 — 카드 밖 구획 제목 · 글의 왼쪽 시작선 = 홈 실시간 뉴스 글자. 옛 13(카드 안 글자, 2026-10-23)을 대체
TAB_LEAD_GAP = f"margin:20px 0 27px;padding:0 0 0 {ALIGN_PX}px;"   # 탭 맨 위 문장(매수의견 요약 · 기업 소개) — 탭 바 아래 위 여백 20(+10 → +5 → +5 더, 사용자 "탭 밑에 문장이 있을 때는 이 정도 여백이 디자인 규칙"), 아래 카드까지 27(옛 12 + 15), 좌우 = 맨 앞 요약(data-seo-lead)과 같게 왼쪽 6 · 오른쪽 0. 문장 아래 카드가 오면 늘 이 간격


def align_titles(html, px=ALIGN_PX):
    """카드 밖 구획 제목(h2) · 소제목(data-sub) · 카드 제목 · 맨 앞 요약(data-seo-lead)을 기준선까지 들여쓴다. 이미 padding-left 가 있으면 건드리지 않는다 (탭 막대 · 카드 안 글은 이 함수 대상이 아니다)."""
    def add(mo):
        st = mo.group(2)
        return mo.group(0) if "padding-left" in st else f'{mo.group(1)}{st}padding-left:{px}px;"'
    return re.sub(r'(<h2[^>]*? style="|<div data-sub="1" style="|<p data-seo-lead="1"[^>]*? style="|<div style="(?=font-size:19px;line-height:29px;font-weight:700;color:#111;margin:24px 0 10px;))([^"]*)"', add, html)   # 마지막 = 카드 제목(기간별 수익률 · 1년 가격 범위 …)   # 맨 앞 요약(data-seo-lead)도 같은 선


def ko(text, table):
    """영어 용어 → 한국어 (가이드라인 3-4). table 의 키를 긴 것부터 단어 경계로 바꾼다. 없는 말은 그대로."""
    if not text:
        return text
    out = str(text)
    for en in sorted(table, key=len, reverse=True):
        out = re.sub(r"(?<![A-Za-z])" + re.escape(en) + r"(?![A-Za-z])", table[en], out)
    return out


def note(t):
    """구획 안내 줄 — 내용 아래, ⓘ, 14px 회색, 윗선."""
    return f'<div style="margin:8px 0 4px;padding-top:6px;border-top:1px solid #f3f3f3;font-size:{TINY};line-height:{LH_TINY};color:{NOTE};">{INFO_ICON}{esc(t)}</div>'


_UNITS = r"(%p|%|bp|p(?![A-Za-z])|원|억|조)"   # 원 · 억 · 조 · p(VIX 포인트) 추가, 쉼표 숫자도
_SIGNED = re.compile(r"(?<![\w.~])(?<!~ )([+\-−])(\d[\d,]*(?:\.\d+)?)" + _UNITS + r"(?!\s*~)")   # 범위(-0.63 ~ +0.63%)는 칠하지 않는다
_LABEL = re.compile(r"^([^:：]{1,24}?)\s*:\s+(.+)$", re.S)


# 증감 값 앞의 종목 이름 — "산업재(XLI)", "나스닥 100(QQQ)", "1위 기술"
_NAMED = re.compile(r"((?:\d+위 )?(?:[A-Za-z][A-Za-z&;]* |[가-힣A-Za-z]+ (?=\d))?[가-힣A-Za-z0-9&;]+(?:\([A-Z0-9^.&;\s]{1,12}\))|\d+위 [가-힣A-Za-z&;·]+)\s"
                    r"(?<![\w.~])([+\-−])(\d[\d,]*(?:\.\d+)?)" + _UNITS + r"(?!\s*~)")


_DIR_WORD = re.compile(r"(상승|하락)\s?\d+(?:건|개|일)?$")   # "상승 9" · "하락 11" (끝에 올 때만 — "상승 52% (…)" 같은 확률은 아님)
CHUNK_TINT = 32   # 이보다 짧은 덩어리는 이름·구분명까지 통째로 칠한다
CHUNK_NOWRAP = 18   # 보조 줄에서 이보다 짧은 덩어리는 가운데서 줄을 바꾸지 않는다 (· 에서만 바뀜)


def _chunk_dir(plain):
    """덩어리 하나의 증감 방향: '+' · '-' · None(없음 또는 섞임·범위)."""
    if "~" in plain:
        return None
    dirs = {"+" if m.group(1) == "+" else "-" for m in _SIGNED.finditer(plain)}
    dirs |= {"+" if t == "▲" else "-" for t in re.findall("[▲▼]", plain)}
    m = _DIR_WORD.search(plain.strip())
    if m:
        dirs.add("+" if m.group(1) == "상승" else "-")
    if plain.rstrip().endswith(("순매수", "순매도")):   # `9,778억 순매도` — 부호 대신 말로 적은 수급 값
        dirs.add("+" if plain.rstrip().endswith("순매수") else "-")
    return dirs.pop() if len(dirs) == 1 else None


def tint(html_text):
    """증감 색. " · " 로 나눈 덩어리마다:
    짧은 덩어리(CHUNK_TINT 자 미만)에 증감이 한 방향뿐이면 통째로 — `SPY 20일 +2.12%` 전체 빨강, `20일 고점 대비 -0.07%` 전체 파랑,
    `5일 순위 대비 ▲6` 빨강, `하락 11` 파랑. 긴 문장·섞인 덩어리는 아래 _tint_inline(숫자, 앞 종목 이름까지). 이미 태그가 든 덩어리는 그대로."""
    out = []
    for c in str(html_text).split(" · "):
        if "<" not in c:
            plain = html_mod.unescape(c).strip()
            d = _chunk_dir(plain)
            if d and len(plain) < CHUNK_TINT and not re.search(r",(?!\d)", plain) and not plain.rstrip(".").endswith("다"):   # 천 단위 쉼표(1,300억 순매도)는 문장 쉼표가 아니다   # 문장(쉼표 · `다.` 끝)은 통째로 칠하지 않는다 — 숫자만
                out.append(f'<span style="color:{UP if d == "+" else DOWN};">{c}</span>')
                continue
            out.append(_tint_inline(c))
        else:
            out.append(c)
    return " · ".join(out)


DOT_W = 10   # 가운뎃점 칸 폭 (dot_chunks) — 점 앞 4px, 뒤는 남은 폭 + 덩어리 사이 공백이라 앞뒤가 비슷하다


def dot_chunks(parts_html):
    """덩어리 목록 → 가운뎃점으로 이은 한 줄 (**오른쪽 정렬 줄 전용**). 줄바꿈은 점 사이에서만 (점은 앞 덩어리 끝에 붙는다), 한 줄보다 긴 덩어리만 안에서 바뀐다.
    줄 끝에 남는 점은 보이지 않는다 — 모든 덩어리 끝에 같은 폭(DOT_W)의 점 칸을 붙이고,
    안쪽 상자를 오른쪽으로 DOT_W 만큼 넓혀 overflow 로 자른다. 오른쪽 정렬이라 줄마다 마지막 점 칸이 잘린 자리에 떨어진다."""
    dot = f'<span style="display:inline-block;width:{DOT_W}px;padding-left:4px;box-sizing:border-box;text-align:left;">·</span>'
    inner = " ".join(f'<span style="display:inline-block;max-width:100%;vertical-align:top;">{x}{dot}</span>' for x in parts_html)
    return f'<span style="display:block;overflow:hidden;"><span style="display:block;margin-right:-{DOT_W}px;">{inner}</span></span>'


# ── 세로 막대 그래프 — 숫자 겹침 금지 · 모자라면 가로 스크롤 ──
CHART_PHONE_W = 290   # 폰에서 그래프가 쓰는 폭 (본문 320 − 카드 안 여백)
CHART_PAD_PX = 2      # 막대 묶음 양옆 최소 틈 (가로 스크롤로 넘어갈 때) — 4 → 2


def text_px(text, fs):
    """글자 폭 어림 (px) — 굵은 숫자 기준, 한글은 1em. 겹침 판정용이라 넉넉하게 잡는다."""
    w = 0.0
    for c in re.sub(r"<[^>]+>", "", html_mod.unescape(str(text))):
        w += 1.0 if ord(c) >= 0x1100 else 0.3 if c in ".,:" else 0.9 if c == "%" else 0.62
    return w * fs


BAR_W = 14     # 28 → 14   # 막대 기준 폭 px — 엔비디아 · 한국 `최근 12개월 풋/콜 거래량 비율` 막대(숫자 세 자리 0.86 폭)
BAR_MAX = 20   # 36 → 20 (P181)   # 숫자가 길면(+2.72 · −4.12 같은 네 자리) 이만큼까지만 넓힌다 — 막대가 적어도 화면을 채우려 늘리지 않는다
GROUP_PAD_MULTI = 1.5   # 1.8 → 1.5 (P181)   # 시리즈가 둘 이상인 묶음의 양옆 틈 배수 (묶음 사이 8 → 약 14px)
BAR_NUM_PX = 13   # 막대 위 숫자 글자 — 모든 세로 막대 하나로, 가로축 이름(AXIS_FS)과 같은 크기 · 굵게
BAR_RATIO = 0.45   # 0.8 → 0.45 (P181)   # 막대 폭 = 숫자 폭 × 0.8, 최소 BAR_W · 최대 BAR_MAX
COL_GAP = 1    # 2 → 1 (P181)   # 한 묶음 안 시리즈 막대 사이 (BAR_GAP 은 가로 막대 줄 간격으로 따로 있다)
COL_TIGHT = 0.7   # 막대와 막대 사이 빈 폭 배수 — 숫자 · 가로축 이름 폭 아래로는 줄이지 않는다
LBL_LIFT, LBL_LIFT_DN = 3, 4   # 막대 끝 ~ 막대 숫자 사이에 더 띄울 px — 오름 막대 위 · 내림 막대 아래
COL_SPREAD = 6   # 묶음마다 최소 폭에 더해 줄 수 있는 최대 px — 막대가 적어도 칸을 꽉 채워 벌리지 않고 가운데로 모은다


LEGEND_SIGN = ("#ED8E87", "#82B1F0")   # 이 종목(대상) 오름 · 내림 막대 색 — 범례에 쓰지 않는다
LEGEND_GRAY = "#CBD5E1"   # 비교 막대(회색)


def legend_items(items):
    """그래프 범례 정리.
    오름 · 내림 색 칩은 뺀다(빨강 · 파랑 뜻은 블로그 공통), 회색 칩은 `비교 대상 : 이름` — 이름 끝 `(중앙값)` · `중앙값` 은 뗀다. 다른 색(주황 · 올해/작년 등)은 그대로."""
    out = []
    for nm, c in items:
        if str(c).upper() in LEGEND_SIGN:
            continue
        if str(c).upper() == LEGEND_GRAY and not nm.startswith("비교 대상"):
            nm = "비교 대상 : " + re.sub(r"\s*\(?중앙값\)?$", "", nm).strip()
        out.append((nm, c))
    return out


def col_layout(n, ns, label_px, axis_px):
    """막대 묶음 n개 × 시리즈 ns개 — (막대 폭 px, 숫자 칸 폭 px, 그래프 최소 폭 px).
    막대 폭은 어디서나 BAR_W(숫자가 길면 BAR_MAX 까지) — 막대가 적어도 넓히지 않고 묶음 사이만 벌어진다.
    숫자 칸은 숫자 폭 이상이라 막대보다 넓을 수 있다(숫자는 절대 겹치지 않게, 가이드라인 8절). 묶음 폭은 가로축 이름 폭 이상, 모자라면 가로 스크롤."""
    w = max(BAR_W, min(round(label_px * BAR_RATIO), BAR_MAX))   # 숫자 폭의 80% — 막대가 숫자보다 한 단계 가늘게
    lw = max(w, label_px)
    group = max(ns * lw + (ns - 1) * COL_GAP + 2 * CHART_PAD_PX * (GROUP_PAD_MULTI if ns > 1 else 1), axis_px)   # 여러 막대 묶음은 묶음 사이를 80% 넓게
    if COL_TIGHT != 1.0:   # 막대 사이 빈 폭만 줄인다 — 여유(COL_SPREAD)까지 합친 간격 기준, 숫자 · 이름 실제 폭(어림의 여백 뺀 값) 아래로는 안 줄인다
        floor = max(ns * lw + (ns - 1) * COL_GAP + 6 if ns > 1 else lw - 4, axis_px - 8)   # 여러 막대 묶음은 옆 묶음 숫자와 붙지 않게 숫자 칸 여백(4) + 6
        group = max(w + (group + (COL_SPREAD or 0) - w) * COL_TIGHT, floor) - (COL_SPREAD or 0) * COL_TIGHT
    if ns > 1:   # 여러 막대 묶음은 묶음과 묶음 사이 빈 폭을 2배로 — 막대 하나짜리는 그대로
        group += group + (COL_SPREAD or 0) * COL_TIGHT - (ns - 1) * (lw + COL_GAP) - w
    return w, lw, int(n * group + 0.999)


def bar_x(i, k, n, ns, w, lw, label=False):
    """묶음 i 의 시리즈 k 막대(label=True 면 그 위 숫자 칸)의 `left:…;width:…;` — 묶음 가운데에 고정 폭으로 놓는다."""
    step = lw + COL_GAP
    off = (k - (ns - 1) / 2) * step - (lw if label else w) / 2
    return f"left:calc({(i + 0.5) * 100 / n:.3f}% + {off:.1f}px);width:{lw if label else w}px;"


GRID_LINE = "#ECF0F5"   # 막대 그래프 가로 눈금선 — 0 기준선(#CBD5E1)보다 연하게. #EEF2F7 에서 1% 진하게
GRID_FS = 10            # 왼쪽 세로축 숫자 글자


def _nice_step(span):
    """눈금 간격 — 범위를 4칸 안팎으로 나누는 1 · 2 · 5 × 10ⁿ (3칸이면 눈금이 0 하나뿐인 그래프가 생겼다)."""
    raw = span / 4 if span > 0 else 1
    e = 10 ** math.floor(math.log10(raw))
    return next(m * e for m in (1, 2, 5, 10) if raw <= m * e)


CHART_CARD_X = -5   # 그래프 흰 카드를 양쪽 5px 씩 넓게 — 제목은 카드 밖이라 그대로
CHART_CARD_PAD = 10   # 그래프 흰 카드 안 위 여백 = 아래 여백 — 아래(가로축 이름 줄 6 + 빈 줄 4 = 10)가 기준
AXIS_MAX = 84   # 가로축 이름이 이보다 길면 묶음을 넓히지 않고 이름을 두 줄로 꺾는다
AXIS_FS = "13px"   # 가로축 이름 — 안내 14px 보다 1px 작게
AXIS_PAD = 16   # 맨 아래 눈금선 ~ 가로축 이름 위


def col_axis(vals, height, lbl):
    """세로축 — (눈금 목록, 0 의 y, 1 단위 px). 범위는 막대보다 **한 칸 바깥 눈금까지**.
    위 여백 = 막대 위 숫자 자리(lbl), 아래 여백 = AXIS_PAD — 음수 막대 아래 숫자가 가로축 이름에 닿을 때만 늘린다."""
    mp, mn = max(0.0, max(vals)), max(0.0, -min(vals))
    step = _nice_step(mp + mn)
    hi = (math.floor(mp / step + 1e-9) + 1) * step if mp > 0 else 0.0
    lo = -(math.floor(mn / step + 1e-9) + 1) * step if mn > 0 else 0.0
    bottom = AXIS_PAD
    for _ in range(2):
        scale = (height - lbl - bottom) / ((hi - lo) or 1)
        need = lbl - (min(vals) - lo) * scale + 8 if mn > 0 else 0   # 가장 낮은 막대 아래 숫자가 눈금선 밑으로 나가는 만큼 + 강조점 자리 8(axis_dot 이 이름을 5 올린다 — 숫자 ~ 점이 숫자 ~ 막대만큼, P181)
        if need <= bottom:
            break
        bottom = need
    ticks = [round(lo + k * step, 10) for k in range(int(round((hi - lo) / step)) + 1)]
    return ticks, lbl + hi * scale, scale


def col_top_cut(vals, ticks, scale, lbl):
    """맨 위 눈금선 위에 비워 둔 막대 숫자 자리(lbl) 가운데 쓰지 않는 만큼 (정수 px) — 가장 높은 막대의 숫자가 맨 위 눈금 아래에 들어가면
    그만큼 그래프 위를 잘라 세로를 줄인다. 눈금 숫자(14px 상자의 위 절반 7)는 남긴다."""
    hi, mp = ticks[-1], max(0.0, max(vals))
    need = max(7.0, lbl - (hi - mp) * scale) if mp > 0 else 7.0
    return max(0, int(lbl - need))


def col_frame(bars_html, axis_names, height, top, scale, ticks, min_w, right=True):   # 모든 세로 막대 = 축 오른쪽 · 넘겨 보기 왼쪽
    """세로 막대 그래프 틀 — 왼쪽 세로축 숫자 + 연한 가로 눈금선 + 0 기준선, 막대 · 가로축 이름은 그 오른쪽.
    bars_html 은 막대 칸(0~100%) 기준으로 놓인 막대 · 숫자. 눈금 · top · scale 은 col_axis 가 정한다."""
    step = (ticks[1] - ticks[0]) if len(ticks) > 1 else 1
    dec = max(0, -math.floor(math.log10(step) + 1e-9)) if step < 1 else 0
    fmt = lambda v: f"{abs(v):.{dec}f}" if abs(v) < 10 ** -(dec + 1) else f"{v:.{dec}f}".replace("-", "−")   # noqa: E731
    gut = int(max(text_px(fmt(v), GRID_FS) for v in ticks) + 6)
    return _col_frame_right(bars_html, axis_names, height, top, scale, ticks, min_w, fmt, gut)   # 옛 왼쪽 세로축 · 오른쪽 `넘겨 보기 ›` 경로는 지웠다 (2026-11-07, P166 통일 뒤 쓰는 곳 없음)


def _col_frame_right(bars_html, axis_names, height, top, scale, ticks, min_w, fmt, gut):
    """시간 순서 막대 — 최신 = 오른쪽.
    세로축 숫자 = 오른쪽(넘겨도 그대로) · 처음엔 오른쪽 끝(최신) · `‹ 넘겨 보기` 왼쪽(넘칠 때만) · 왼쪽 그림자(넘길 것이 남았을 때, 테마 JS data-lscroll).
    화면이 넓어 안 넘치면 그래프 칸을 꽉 채운다(min-width 블록)."""
    lines, labels = [], []
    for v in ticks:
        y = top - v * scale
        if abs(v) > 1e-12:
            lines.append(f'<span style="position:absolute;left:0;right:0;top:{y:.1f}px;height:1px;background:{GRID_LINE};"></span>')
        labels.append(f'<span style="position:absolute;right:0;width:{gut - 6}px;top:{y - 7:.1f}px;height:14px;line-height:14px;text-align:right;white-space:nowrap;font-size:{GRID_FS}px;color:{NOTE};">{fmt(v)}</span>')   # nowrap = 어림 폭(text_px)보다 실제 두 자리 숫자가 넓어 `30` 이 두 줄로 깨지던 것 (12-19)
    plot = (f'<span style="display:block;position:relative;height:{height}px;">{"".join(lines)}'
            f'<span style="position:absolute;left:0;right:0;top:{top:.1f}px;height:1px;background:#CBD5E1;"></span>{bars_html}</span>')
    xl = "".join(f'<span style="flex:1 1 0;min-width:0;text-align:center;white-space:normal;word-break:keep-all;overflow-wrap:anywhere;">{"<br>".join(esc(x) for x in g.split(chr(10)))}</span>' for g in axis_names)
    xm = "2px 0 6px"
    if COL_SPREAD is not None:   # 묶음을 가운데로 모은다 — 눈금선은 그대로 꽉 차게
        cap = min_w + len(axis_names) * COL_SPREAD * COL_TIGHT
        plot = plot.replace(bars_html, f'<span style="position:absolute;top:0;bottom:0;left:0;right:0;margin:0 auto;max-width:{cap}px;">{bars_html}</span>', 1)
        xm = f"2px auto 6px;max-width:{cap}px"
    inner = f'{plot}<span style="display:flex;font-size:{AXIS_FS};line-height:21px;color:{NOTE};margin:{xm};">{xl}</span>'
    hint = (f'<span data-scroll-hint="1" data-lhint="1" style="display:block;text-align:left;font-size:{LEGEND_FS};line-height:{LH_TINY};color:{FAINT};margin:{LEGEND_TOP}px 0 4px;">‹ {SCROLL_HINT}</span>'
            if min_w > CHART_PHONE_W else "")
    shade = ('<span data-sh="l" aria-hidden="true" style="position:absolute;top:0;bottom:0;left:0;width:14px;pointer-events:none;transition:opacity .15s;'
             'background:radial-gradient(farthest-side at 0 50%,rgba(15,23,42,.18),rgba(15,23,42,0));opacity:1;"></span>') if hint else ""
    scroll = (f'<span data-lscroll="1" style="display:block;overflow-x:auto;direction:rtl;scrollbar-width:none;-webkit-overflow-scrolling:touch;margin-right:{gut}px;">'
              f'<span style="display:block;direction:ltr;min-width:{min_w}px;">{inner}</span></span>')
    axis = f'<span style="position:absolute;top:0;right:0;width:{gut}px;height:{height}px;">{"".join(labels)}</span>'
    return f'{hint}<span style="display:block;position:relative;">{scroll}{shade}{axis}</span>'


_HINT_RE = re.compile(r'^(<span data-scroll-hint="1"[^>]*>.*?</span>)', re.S)
_LEGEND_RE = re.compile(r'^<span style="[^"]*">(.*)</span>$', re.S)
_CHIP_RE = re.compile(r'<span style="display:inline-flex[^"]*"><span [^>]*></span>[^<]*(?:<span data-unit="1"[^>]*>[^<]*</span>)?</span>')   # 범례 칩 하나 (색 네모 + 이름 [+ 단위])
LEGEND_LEFT = 5   # 범례 왼쪽 여백


LEGEND_TOP = 5   # 그래프 카드 첫 줄(범례 또는 `밀어서 보기`) 위 +5px — 카드 위 테두리 ~ 첫 줄 = 10 + 5


_JOSA = {"은": ("은", "는"), "는": ("은", "는"), "이": ("이", "가"), "가": ("이", "가"), "을": ("을", "를"), "를": ("을", "를"),
         "과": ("과", "와"), "와": ("과", "와"), "으로": ("으로", "로"), "로": ("으로", "로")}
_DIGIT_TAIL = {"0": 21, "1": 8, "2": 0, "3": 16, "4": 0, "5": 0, "6": 1, "7": 8, "8": 8, "9": 0}   # 숫자 읽는 소리의 받침 (0 은 아래에서 자리로)
_ZERO_TAIL = {1: 17, 2: 1, 3: 4, 4: 4}   # 끝 0 개수 → 십(ㅂ) · 백(ㄱ) · 천(ㄴ) · 만(ㄴ)
_CAPS_TAIL = {"L": 8, "M": 16, "N": 4, "R": 8}   # 대문자 약어 끝 글자 이름의 받침 — 엘 · 엠 · 엔 · 알


def _tail(word):
    """마지막 글자 소리의 받침 번호 (0 = 받침 없음, 8 = ㄹ) — 한글은 글자, 숫자는 읽는 소리(96 → 육, 10 → 십), % 는 퍼센트."""
    w = re.sub(r"<[^>]+>", "", str(word)).rstrip()
    w = re.sub(r"\([^()]*\)$", "", w).rstrip() or w   # 끝 괄호는 읽지 않는다 — `애플(11월 2일)` 은 `애플` 로 (2026-10-31 P163)
    if not w:
        return 0
    c = w[-1]
    if "가" <= c <= "힣":
        return (ord(c) - 0xAC00) % 28
    if c.isdigit():
        digits = re.sub(r"[^\d.]", "", w).split(".")
        tail = digits[-1] if len(digits) > 1 else digits[0]
        if len(digits) > 1 or tail[-1] != "0":
            return _DIGIT_TAIL[tail[-1]]
        z = len(tail) - len(tail.rstrip("0"))
        return 21 if z == len(tail) else _ZERO_TAIL.get(min(z, 4), 4)
    caps = re.search(r"[A-Za-z]+$", w)
    if caps and caps.group().isupper():   # 대문자 약어는 글자 이름으로 읽는다 — ASML(엘) · IBM(엠) · ETN(엔) · ADR(알). R 은 세 글자까지만(NAVER = 네이버)
        t = _CAPS_TAIL.get(c, 0)
        return 0 if c == "R" and len(caps.group()) > 3 else t
    return 0   # % (퍼센트) · p (포인트) · 소문자가 섞인 영문 등 — 받침 없음으로 본다


def josa_tail(word, p):
    """word 뒤에 붙을 조사만 — josa_tail("삼성전자", "은") → "는". 조사를 붙일 자리가 그 말 바로 뒤가 아닐 때(`A, B, C` 뒤에 C 로 고른 조사)."""
    yes, no = _JOSA[p]
    t = _tail(word)
    if yes == "으로":
        return "로" if t in (0, 8) else "으로"
    return yes if t else no


def josa(word, p):
    """word 뒤에 맞는 조사 — josa("삼성전자", "은") → "삼성전자는", josa("96", "로") → "96으로", josa("ASML", "가") → "ASML이"."""
    return f"{word}{josa_tail(word, p)}"


def q_axis(q):
    """분기 가로축 이름 `2025Q3` · `2025-Q3` → `25년\n3분기`."""
    q = str(q)
    return f"{q[2:4]}년\n{q[-1]}분기"


def legend_unit(legend_html, unit):
    """범례 `비교 대상 : …` 바로 오른쪽에 단위. 비교 칩이 없으면 마지막 칩 뒤."""
    i = legend_html.rfind("비교 대상")
    j = legend_html.find("</span>", i if i >= 0 else 0) if i >= 0 else legend_html.rfind("</span>", 0, legend_html.rfind("</span>"))
    if j < 0:
        return legend_html
    return legend_html[:j] + f'<span data-unit="1" style="margin-left:7px;">단위 : {unit}</span>' + legend_html[j:]


def legend_top(chart_html, legend_html):
    """그래프 위 한 줄 — 왼쪽 범례 · 오른쪽 `넘겨 보기 ›`(넘칠 때만).
    legend_html = 범례 칩 줄(_legend_chips · legend_chips). 좁으면 `넘겨 보기` 가 다음 줄 오른쪽으로 내려간다. 그래프 아래에는 범례가 없으니 빈 4px 로 아래 여백을 맞춘다."""
    hint = ""
    m = _HINT_RE.match(chart_html or "")
    if m:
        hint, chart_html = m.group(1).replace(f"margin:{LEGEND_TOP}px 0 4px;", "margin:0 0 0 auto;", 1), chart_html[m.end():]   # 위 5px 는 범례 줄이 갖는다 · 오른쪽 끝
        chart_html = chart_html.replace(f'data-shade-up="{SCROLL_SHADE_UP}"', 'data-shade-up="0"', 1).replace(f"padding-top:{SCROLL_SHADE_UP}px;margin-top:-{SCROLL_SHADE_UP}px;", "padding-top:0px;margin-top:-0px;", 1)
    if 'data-lhint="1"' in hint or 'data-lscroll="1"' in (chart_html or ""):   # 최신 오른쪽 그래프(안 넘쳐 안내가 없어도) — `‹ 넘겨 보기` 왼쪽 · 범례 오른쪽 (선 그래프와 같게, 2026-10-31)
        hint = hint.replace("margin:0 0 0 auto;", "margin:0;", 1)
        lm = _LEGEND_RE.match(legend_html or "")
        chips = (lm.group(1) if lm else legend_html or "").replace("margin:0 0 0 12px;", "margin:0;").replace("margin:0 12px 0 0;", "margin:0;")
        top = (f'<span data-chart-top="1" style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;column-gap:12px;'
               f'font-size:{LEGEND_FS};line-height:{LH_CARD};color:{NOTE};margin:{LEGEND_TOP}px 0 4px;padding-left:{LEGEND_LEFT}px;">'
               f'{hint}<span style="display:flex;flex-wrap:wrap;justify-content:flex-end;column-gap:12px;margin-left:auto;">{chips}</span></span>')
        return top + chart_html + '<span style="display:block;height:4px;"></span>'
    lm = _LEGEND_RE.match(legend_html or "")
    chips = (lm.group(1) if lm else legend_html or "").replace("margin:0 0 0 12px;", "margin:0;").replace("margin:0 12px 0 0;", "margin:0;")   # 칩 사이는 줄의 column-gap 12px
    # 칩마다 따로 줄바꿈 — 길면 `비교 대상 : …` 이 아랫줄로 내려가고 `넘겨 보기` 는 그 같은 줄 오른쪽. 범례 왼쪽 5px (P50)
    items = _CHIP_RE.findall(chips)
    if items and "".join(items) == chips:
        cmp_ = [c for c in items if "비교 대상" in c][-1:]
        rest = "".join(c for c in items if c not in cmp_)
        tail = (f'<span style="flex:1 1 auto;display:flex;justify-content:space-between;align-items:center;column-gap:12px;">{cmp_[0]}{hint}</span>'
                if cmp_ else hint)
        # 비교 대상 · 넘겨 보기가 없으면 바깥 space-between 이 칩들을 줄 전체에 벌려 놓는다(시가 갭 · 장중 · 하루) → 칩 묶음은 왼쪽에 모아 둔다
        body = (f'<span style="display:flex;flex-wrap:wrap;align-items:center;column-gap:12px;">{rest}</span>' if rest else "") + tail
    else:
        body = f'<span style="text-align:left;">{chips}</span>{hint}'
    top = (f'<span data-chart-top="1" style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;column-gap:12px;'
           f'font-size:{LEGEND_FS};line-height:{LH_CARD};color:{NOTE};margin:{LEGEND_TOP}px 0 4px;padding-left:{LEGEND_LEFT}px;">{body}</span>')
    return top + chart_html + '<span style="display:block;height:4px;"></span>'


SCROLL_SHADE_UP = 8   # 그림자를 그래프 위로 더 (안내 줄 쪽)
SCROLL_HINT = "넘겨 보기"   # 옛 `밀어서 보기`
LEGEND_FS = "13px"   # 그래프 범례 · `넘겨 보기` · 범례 단위 — 안내 14 보다 1 작게
FAINT = "#9CA3AF"   # 블로그 푸터 설명글의 흐린 글씨(테마 --gray-350) — `넘겨 보기`


def sub_line(sub_html, lead=""):
    """C 카드 보조 줄 내용 — 증감 색(tint) + 모든 덩어리는 통째로 (줄바꿈은 가운뎃점 `·` 사이에서만).
    lead(세로 구분선)는 첫 덩어리에 붙여 줄 끝에 홀로 남지 않게 한다."""
    chunks = tint(sub_html).split(" · ")
    chunks[0] = lead + chunks[0]
    parts = []
    for i, c in enumerate(chunks):
        sep = f'<span style="color:{SUB};">&nbsp;·</span>' if i < len(chunks) - 1 else ""   # 가운뎃점은 앞 덩어리에 붙여 줄 첫머리에 오지 않게
        plain = html_mod.unescape(re.sub(r"<[^>]+>", "", c))
        if i == 0 and lead:
            plain = plain.strip()
        parts.append(f'<span style="display:inline-block;max-width:100%;vertical-align:top;word-break:keep-all;">{c}{sep}</span>')   # 덩어리 안에서도 띄어쓰기에서만 줄바꿈   # 덩어리마다 통째로 — 줄바꿈은 가운뎃점 사이에서만, 한 줄보다 긴 덩어리만 안에서 줄이 바뀐다
    return paren(" ".join(parts))


def _tint_inline(html_text):
    """이스케이프된 글 안의 증감에 색 — 증가 빨강 · 감소 파랑.
    앞에 종목 이름(이름(티커) 또는 'n위 이름')이 붙어 있으면 이름까지 한 덩어리로 칠한다: 산업재(XLI) -0.25% 전체 파랑. 범위(-0.63 ~ +0.63%)는 칠하지 않는다."""
    def named(m):
        col = UP if m.group(2) == "+" else DOWN
        return f'<span style="color:{col};">{m.group(1)} <span style="white-space:nowrap;">{m.group(2)}{m.group(3)}{m.group(4)}</span></span>'
    out = _NAMED.sub(named, html_text)
    parts = re.split(r"(<span[^>]*>.*?</span></span>)", out)   # 이미 칠한 덩어리는 건너뛰고 나머지의 맨 숫자만
    return "".join(p if p.startswith("<span") else _SIGNED.sub(lambda m: f'<span style="color:{UP if m.group(1) == "+" else DOWN};white-space:nowrap;">{m.group(0)}</span>', p) for p in parts)


def label_text(text):
    """"라벨: 내용" 글 → **라벨** : 내용(증감 색). 라벨이 없으면 내용만 (가이드라인 3-3)."""
    m = _LABEL.match(str(text))
    if m:
        return f"<b>{esc(m.group(1))}</b> : {tint(esc(m.group(2)))}"
    return tint(esc(text))


def dot_li(inner_html, size=3, color="#111", lh=None, margin="9px 0"):   # 사이 3 → 9
    """점 글머리표 한 줄 — 점은 두 가지뿐: 18px 글 3px · 14px 안내 글 2px. 점은 첫 줄 가운데 (행간 lh 에서 계산)."""
    lh = int(str(lh or (LH_TINY if size == 2 else LH_CARD)).replace("px", ""))
    fs = "font-size:18px;" if lh == 32 else ""   # 강조 카드 글머리표 = 18px 글 · 행간 32 — 크기를 안 정해 19 를 물려받아 19/32 홀짝 어긋남 (2026-11-07 0-2)
    return (f'<li style="display:flex;align-items:flex-start;gap:7px;margin:{margin};color:{color};{fs}line-height:{lh}px;">'
            f'<span style="flex:none;width:{size}px;height:{size}px;border-radius:50%;background:{color};margin-top:{(lh - size) // 2}px;"></span><span>{inner_html}</span></li>')


GRID_ATTR = ' data-guide-grid="1"'   # f-string 안에 \" 를 쓰면 파이썬 3.10(CI)에서 문법 오류
GUIDE_SHORT = 70   # 이보다 짧은 한 문장은 한 줄 "제목: 내용"


GUIDE_IND = "padding-left:12px;"   # 카드 밖 안내 줄은 왼쪽 12px 들여쓰기, 카드 안 안내는 제외


def guide(title, body, line=True, grid=False, in_card=False):
    """제목이 있는 안내 글. 14px 안내 회색 + ⓘ.
    - 짧으면 한 줄: ⓘ **주의**: 내용
    - 길거나 항목이 여럿이면: ⓘ **읽는 법** 다음 줄부터 글머리표 "막대 = 내용", "회색 띠 = 내용"
    body: 문자열 또는 [(이름, 내용) | 문자열, ...]. line=True 면 위에 얇은 선(구획 안내 줄), 카드 안에서는 False."""
    if in_card:
        top = "margin:8px 0 4px;padding-top:6px;border-top:1px solid #f3f3f3;" if line else "margin:4px 0 0;"
    else:   # 카드 밖: 위아래 여백 40% 줄임 + 20px 들여쓰기
        top = ("margin:3px 0 1px;padding-top:2px;border-top:1px solid #f3f3f3;" if line else "margin:1px 0 0;") + GUIDE_IND   # 여백은 정수 px만
    head = f'{INFO_ICON}<b style="color:#333;">{esc(title)}</b>'
    if isinstance(body, str) and len(body) <= GUIDE_SHORT:
        return f'<div data-guide="1" style="{top}font-size:{TINY};line-height:{LH_TINY};color:{NOTE};">{head} : {esc(body)}</div>'   # data-guide: 홈 카드가 건너뛴다
    items = [body] if isinstance(body, str) else body
    lis = "".join(dot_li(tint(esc(it[0]) + ' = ' + esc(it[1])) if isinstance(it, tuple) else tint(esc(it)), size=2, color=NOTE, margin="8px 0") for it in items)   # 14px 안내 → 2px 점
    return (f'<div data-guide="1" style="{top}font-size:{TINY};line-height:{LH_TINY};color:{NOTE};">{head}'
            f"<ul{GRID_ATTR if grid else ''} style='margin:-4px 0 -6px 2px;padding:0;list-style:none;'>{lis}</ul></div>")   # grid: 데스크톱 2열 (테마 CSS)



TIP_GAP = 3   # 툴팁 아이콘 좌우 바깥 여백 — 항상


# 툴팁 데이터 근거.
# 리포트마다 기본 출처를 TIP_SRC 에 정하고, 다른 데이터를 쓰는 툴팁만 with_src() 로 바꾼다. 출처는 data-src 속성으로 나가고
# 테마 팝업이 맨 아래에 `출처 : X 데이터로 계산한 내용입니다.` 한 줄로 그린다. 출처 줄은 글 끝 줄로 실어 나르므로 툴팁 글을 고치는 함수(replace · split)를 거쳐도 남는다.
TIP_SRC = ""
SRC_MARK = "출처 : "


def with_src(text, src):
    """이 툴팁만 기본(TIP_SRC)과 다른 데이터 출처 — 예: with_src(tip, "CNN")."""
    return f"{text}\n{SRC_MARK}{src}" if text and src else text


def src_sentence(src):
    """「출처 : 출처명 데이터로 계산한 내용입니다.」 문장을 만든다."""
    return f"출처 : {src} 데이터로 계산한 내용입니다."


def _split_src(text):
    lines = str(text).split("\n")
    found = [x[len(SRC_MARK):].strip() for x in lines if x.startswith(SRC_MARK)]
    return "\n".join(x for x in lines if not x.startswith(SRC_MARK)), (found[-1] if found else TIP_SRC)


def tip(text):
    """ⓘ 툴팁 아이콘 — 글은 data-tip 속성, 모양은 테마 CSS(build_theme.py `[data-tip]::after`). 줄바꿈(\n)은 툴팁 안에서 줄을 바꾼다.
    상자는 position:relative 인 가장 가까운 줄 기준으로 놓인다 — 아이콘은 그런 줄 안에 둔다. 데이터 출처는 data-src (위 TIP_SRC).
    글이 비면 아이콘도 없다 — 카드가 뜻 · 기준을 다 말하는 툴팁은 "" 로 지운다."""
    if not str(text or "").strip():
        return ""
    text, src = _split_src(text)
    q = lambda x: esc(x).replace(chr(34), "&quot;").replace("\n", "&#10;")   # noqa: E731
    t = q(text)
    s = f' data-src="{q(src)}"' if src else ""
    label = q(text + ("\n" + src_sentence(src) if src else ""))
    return (f'<span data-tip="{t}"{s} tabindex="0" role="button" aria-label="{label}" '
            f'style="display:inline-flex;align-items:center;color:{NOTE};cursor:help;vertical-align:middle;position:relative;top:-1px;margin:0 {TIP_GAP}px;">{QUESTION_ICON}</span>')   # 좌우 3px 항상   # 글자와 세로 가운데


def read_text(items, notes=()):
    """읽는 법 툴팁 글 — 항목은 `· 이름 = 내용` 줄(팝업이 글머리표로 그린다), notes 는 `제목 : 내용` 줄. 읽는 법 카드를 대신한다."""
    lines = [f"· {k} = {v}" if isinstance(k, str) and v is not None else f"· {k}" for k, v in ((it if isinstance(it, tuple) else (it, None)) for it in items)]
    return "\n".join(lines + [f"{t} : {x}" for t, x in notes])


def tip_label(label, text):
    """`읽는 법 ?` 같은 라벨 + ? 툴팁 — 14px 안내 회색, 팝업 제목은 이 라벨. 툴팁 아이콘은 늘 라벨과 짝 — 읽는 법 · 용어 · 주의 · 처음 등장, 그 밖은 `안내`."""
    return f'<span style="font-size:{TINY};line-height:{LH_TINY};font-weight:400;color:{NOTE};white-space:nowrap;margin-left:6px;">{esc(label)}{tip(text)}</span>'


def tip_icon(text):
    """상태 카드 제목 옆 툴팁 — `안내` 글자 없이 아이콘만."""
    return tip(text)   # 감싸지 않는다 — inline-flex 로 감싸면 아이콘이 글자 위로 뜬다. 좌우 3px 는 tip 이 갖는다


def tip_anno(text):
    """이름 옆 `안내 ?` — 라벨이 따로 없는 툴팁 (카드 구분명 · 상태 카드 제목 옆)."""
    return tip_icon(text)   # `안내` 글자는 모두 삭제 — 아이콘만


TIP_RIGHT = 10   # 줄 오른쪽 끝 툴팁 묶음의 오른쪽 여백


def tips_right(pairs):
    """제목 줄 오른쪽 끝에 툴팁 묶음 `읽는 법 ? · 주의 ?` — 모든 리포트의 툴팁 배치. pairs = [(라벨, 글)]."""
    inner = ' <span style="color:#CBD5E1;">·</span> '.join(f'<span style="white-space:nowrap;">{esc(k)}{tip(v)}</span>' for k, v in pairs if v)
    return f'<span style="font-size:{TINY};line-height:{LH_TINY};font-weight:400;color:{NOTE};margin-left:auto;margin-right:{TIP_RIGHT}px;align-self:center;white-space:nowrap;flex:none;">{inner}</span>' if inner else ""   # 오른쪽 10px 안쪽


_COLON = re.compile(r"[ \t]*:[ \t]*")
_TAG = re.compile(r"(<[^>]+>)")
_TIP_ATTR = re.compile(r'((?:data-tip|title|aria-label)=")([^"]*)(")')


def _space_colons(t):
    def fix(m):
        s, e = m.start(), m.end()
        before, after = t[s - 1:s], t[e:e + 1]
        if (before.isdigit() and after.isdigit()) or t[e:e + 2] == "//" or t[s:e].startswith("://"):
            return m.group(0)   # 시각 09:30 · 비율 35:2 · 주소 https:// 는 그대로
        return " : "
    return _COLON.sub(fix, t)


_DOT = re.compile(r"[ \t]*·[ \t]*")


def _space_dots(t):
    """글자 "·" 앞뒤 한 칸. 글자 노드 맨 앞 · 맨 끝, 줄 첫머리 글머리표(`· `), &nbsp; 옆은 그대로 둔다."""
    def fix(m):
        s, e = m.start(), m.end()
        before, after = t[s - 1:s], t[e:e + 1]
        m0 = m.group(0)
        lead = (" " if m0[:1] in " \t" else "") if s == 0 else ("" if before in "\n;" else " ")   # ; = &nbsp; · &#10; 같은 문자 참조 끝. 글자 노드 맨 앞은 원래 공백만
        tail = (" " if m0[-1:] in " \t" else "") if e == len(t) else ("" if after in "\n&" else " ")
        return f"{lead}·{tail}"
    return _DOT.sub(fix, t)


_DASH = re.compile(r"[ \t]+—[ \t]+")


def _no_dash(t):
    """줄표 ` — ` 는 쓰지 않는다. 손으로 고친 고정 글 뒤의 안전망 — LLM 서술 · 기사 제목에 남은 것은 쉼표로.
    빈 값 자리 표시 `—`(앞뒤 공백 없음)는 그대로."""
    return _DASH.sub(", ", t)


# 변화 숫자 앞 부호
_NUM = r"(?<![+\-−±~\d.,])(\d[\d,]*(?:\.\d+)?)(%p|%)"
_UP_V = r"(?:더 )?(?:올랐|올라|오른|오르고|올렸|올린|늘었|늘어|늘고|늘린|늘며|증가|상승|앞섰|앞선|앞서|많았|많고|뛰었)"
_DN_V = r"(?:더 )?(?:내렸|내려|내린|내리고|떨어졌|떨어진|줄었|줄어|줄고|줄인|줄며|감소|하락|뒤처졌|뒤처진|뒤처져|적었|적고|빠졌|빠진)"
_CHANGE = re.compile(_NUM + r"(\s*)(?=(" + _UP_V + r")|(" + _DN_V + r"))")   # "덜 올랐다" 는 방향이 반대라 잡지 않는다 (코드에서 앞섰다 · 뒤처졌다로)
_WHERE = re.compile(r"보다 " + _NUM + r" ?(위|아래)(?=로|에|인|이고|이다|였|,|\.|\s|\)|$)")   # "고점보다 2.0% 아래" → "고점 대비 −2.0%"


def _sign_text(t, color, bold=False):
    """변화를 말하는 숫자에 + · − 를 붙이고(이미 있으면 그대로), 글자 노드면 증감 색. 크기(±) · 수준(공매도 비율 1.35%) · 범위(3~10%)는 건드리지 않는다.
    위치를 말하는 `보다 n% 위 · 아래` 는 이중 부정이 되지 않게 `대비 +n% · −n%` 로 바꾼다."""
    def paint(sign, num, unit):
        s = f"{sign}{num}{unit}"
        return f'<span style="color:{UP if sign == "+" else DOWN};{"font-weight:700;" if bold else ""}white-space:nowrap;">{s}</span>' if color else s   # bold = 강조 카드 문장 (P279)
    t = _WHERE.sub(lambda m: " 대비 " + paint("+" if m.group(3) == "위" else "−", m.group(1), m.group(2)), t)
    return _CHANGE.sub(lambda m: paint("+" if m.group(4) else "−", m.group(1), m.group(2)) + m.group(3), t)


# ---------------------------------------------------------------- 합니다체
# 문장 끝 "…다" 만 바꾼다 — 끝 = 마침표 · 줄바꿈 · 글 끝 앞(괄호 덧붙임은 건너뜀). "S&P 500보다 " 같은 문장 중간 "다" 는 그대로.
_FINAL_DA = re.compile(r"([가-힣]+)다(?=(?:\([^()<>]*\))?(?:\.|\n|$|<))")
_IRREG = {"아니": "아닙니다", "다르": "다릅니다", "크": "큽니다", "빠르": "빠릅니다", "느리": "느립니다", "이르": "이릅니다", "모르": "모릅니다", "보": None, "마": None}


def _jong(ch):
    return (ord(ch) - 0xAC00) % 28 if "가" <= ch <= "힣" else -1


def _with_jong(ch, j):
    return chr(ord(ch) - _jong(ch) + j)


def _formal_word(w):
    """`…다` 앞 낱말 w → 합니다체 꼬리. None 이면 바꾸지 않는다."""
    if w.endswith("니") and len(w) >= 2 and _jong(w[-2]) == 17 or w.endswith("습니"):   # 이미 합니다체 (없습니다 · 합니다 · 입니다)
        return None
    for k, v in _IRREG.items():
        if w.endswith(k) and (len(w) == len(k) or k not in ("크", "보", "마")):
            return None if v is None else w[: -len(k)] + v
    x = w[-1]
    if w.endswith("는"):                       # 받는다 · 않는다 → 받습니다 · 않습니다
        return w[:-1] + "습니다"
    if x == "이":                              # …이다 → …입니다
        return w[:-1] + "입니다"
    j = _jong(x)
    if j == 4:                                 # ㄴ받침 현재형 : 한다 · 된다 · 만든다 → 합니다 · 됩니다 · 만듭니다
        return w[:-1] + _with_jong(x, 17) + "니다"
    if j > 0:                                  # 했다 · 있다 · 같다 · 없다 → …습니다
        return w + "습니다"
    if x == "하":                              # 비슷하다 → 비슷합니다
        return w[:-1] + "합니다"
    return w + "입니다"                        # 받침 없는 이름씨 + 다 : 회사다 · 날짜다 → 회사입니다 · 날짜입니다


_FINAL_DA_SYM = re.compile(r"(?<=[0-9%)A-Za-z])다(?=(?:\.|\n|$|<))")   # 숫자 · % · 괄호 · 영문 바로 뒤 서술격 `다` — `5%다.` · `6위(점유율 6.4%)다.` → `…입니다.` (2026-10-31 P146: 기업 소개에서 바뀌지 않던 것)


def _formal_text(s):
    s = _FINAL_DA.sub(lambda m: (_formal_word(m.group(1)) or m.group(1) + "다"), s)
    return _FINAL_DA_SYM.sub("입니다", s)


# ---------------------------------------------------------------- 뉴스 · 중요 이슈 = 명사형 헤드라인체
# 분류 프롬프트가 헤드라인체로 쓰게 했고, 이미 저장된 "-했다." 사실 문장은 화면에 낼 때 여기서 바꾼다(안전망). 모르는 끝말은 마침표만 뺀다.
_HEAD_WORD = {"말했다": "발언", "밝혔다": "발표", "늘었다": "증가", "줄었다": "감소", "올랐다": "상승", "내렸다": "하락", "떨어졌다": "하락",
              "넘었다": "돌파", "밑돌았다": "하회", "웃돌았다": "상회", "알려졌다": "알려짐", "밝혀졌다": "밝혀짐", "나왔다": "나옴", "받았다": "받음",
              "보였다": "보임", "있다": "있음", "없다": "없음", "않았다": "않음", "않는다": "않음", "같다": "같음", "높였다": "상향", "낮췄다": "하향",
              "올렸다": "상향", "내놓았다": "공개", "내놨다": "공개", "세웠다": "수립", "맺었다": "체결", "잡았다": "확보", "얻었다": "확보", "섰다": "진입"}
_HEAD_RULES = [(re.compile(r"할 예정이다$"), " 예정"), (re.compile(r"(?:되고|하고) 있다$"), " 중"), (re.compile(r"(?:하였|했|되었|됐|한|된)다$"), ""),
               (re.compile(r"(?:이었|였|이)다$"), ""), (re.compile(r"(?<=[가-힣])다$"), "")]


def headline(text):
    """사실 문장 → 명사형 헤드라인 (`…를 공식 출시했다.` → `…를 공식 출시`). 이미 헤드라인이면 그대로."""
    if not text:
        return text
    s = text.strip().rstrip(".").rstrip()
    for rx, rep in _HEAD_RULES[:2]:   # `할 예정이다` · `-고 있다` 가 낱말 표(있다 → 있음)보다 먼저
        if rx.search(s):
            return rx.sub(rep, s)
    last = s.rsplit(" ", 1)[-1]
    if last in _HEAD_WORD:
        return s[: len(s) - len(last)] + _HEAD_WORD[last]
    for rx, rep in _HEAD_RULES:
        if rx.search(s):
            out = rx.sub(rep, s)
            if rx.pattern == r"(?<=[가-힣])다$" and not re.search(r"[가-힣]{2,}$", out):
                break
            return out
    return s


TONE_OFF, TONE_ON = "<!--tone:off-->", "<!--tone:on-->"   # 이 사이는 문체를 바꾸지 않는다 — 뉴스 · 중요 이슈


def keep_tone(html):
    """뉴스 · 중요 이슈처럼 원래 문체(사실 문장 · 요약 헤드라인)를 그대로 두는 구획을 감싼다."""
    return TONE_OFF + html + TONE_ON if html else html


_CODE_BLOCK = re.compile(r"(<script\b[\s\S]*?</script\s*>|<style\b[\s\S]*?</style\s*>)", re.I)


def formal(html):
    """보이는 글과 툴팁 속성의 반말 문장 끝을 합니다체로 (엔비디아 리포트 · 종목 페이지 build 마지막에 한 번). style · script 안 · keep_tone 구획은 건드리지 않는다."""
    out, off = [], False
    for block in _CODE_BLOCK.split(html):   # script · style 덩어리는 통째로 건너뛴다 — 태그 단위로 보면 스크립트 속 `a < b` 가 `</script>` 를 삼켜
        if _CODE_BLOCK.fullmatch(block):    # 그 뒤 본문 전체를 스크립트로 알고 반말이 그대로 나갔다(봉차트 스크립트 뒤 카드 전부, 2026-11-26 블로그 전체 점검)
            out.append(block)
            continue
        for part in _TAG.split(block):
            if part == TONE_OFF or part == TONE_ON:
                off = part == TONE_OFF
                continue   # 표시는 결과에 남기지 않는다
            if off:
                out.append(part)
                continue
            if part.startswith("<") and part.endswith(">"):
                out.append(_TIP_ATTR.sub(lambda m: m.group(1) + _formal_text(m.group(2).replace("&#10;", "\n")).replace("\n", "&#10;") + m.group(3)
                                     if "&#10;" in m.group(2) else m.group(1) + _formal_text(m.group(2)) + m.group(3), part))
            else:
                out.append(_formal_text(part))
    return "".join(out)


MINUS_W, MINUS_H = 0.38, 0.11   # 숫자 앞 빼기 — 글꼴의 굵은 − 는 길고 무거워 보여 줄을 직접 그린다: 폭 0.38 · 두께 0.11 글자 (비교 E4-c)
MINUS_BAR = (f'<span style="display:inline-block;width:{MINUS_W}em;height:{MINUS_H}em;background:currentColor;vertical-align:{0.36 - MINUS_H / 2:.3f}em;'
             'margin-right:.04em;border-radius:.03em;overflow:hidden;text-indent:2em;line-height:0;white-space:nowrap;">−</span>')   # 안의 − 는 밀어내 안 보이게 — 복사 · 화면 읽기에는 남는다
_MINUS_NUM = re.compile(r"−(?=\d)")
_ASCII_MINUS = re.compile(r"(?<![\w.%)\]\-−])-(?=\d)")   # 숫자 앞 하이픈 `-3.2%` → 빼기 기호(아래 막대로 그린다) — 날짜 · 범위(`2026-11-06` · `3-5`)처럼 글자 · 숫자 뒤 하이픈은 그대로 (2026-11-06 0-9: 시장 분위기 근거 값이 빠졌다)


def _minus_bar(t):
    return _MINUS_NUM.sub(MINUS_BAR, t)


SENT_ATTR = 'data-emph-sent="1"'   # 강조 카드 문장 줄 표시 (render_html _state_card) — 문장 안 증감 숫자 굵게 (P279)


# ---------------------------------------------------------------- 증감 = 삼각형
# 증감 색(빨강 · 파랑)으로 칠한 부호 숫자 `+1.23%` · `−0.5%p` · `+5bp` · `+1,300억` → `▲ 1.23%` · `▼ 0.5%p`. 삼각형 = 눈으로 그 자리 숫자 높이의 80%(tri_px = 글자 × 0.714) · 위로 1 (회원 목업 updown · emph_tri 와 같은 꼴).
# 그래프(세로 막대 · 선 · 가로 막대 말풍선 · SVG)는 그대로 + · −. 범위(`−0.6 ~ +0.6%`) · 기준(`+3%p 넘으면`)은 증감이 아니라 그대로. 0 은 부호 없이.
_UP_COLS = {"#d93025", "#f44336"}
_DN_COLS = {"#1a73e8", "#2196f3"}
_TRI_SIGNED = re.compile(r"(?<![\w.~])(?<!~ )([+\-−])(\d[\d,]*(?:\.\d+)?)" + _UNITS + r"(?![A-Za-z])(?!\s*~)(?!\s*(?:넘|아래|이상|이하|미만|초과|안팎|안쪽|밖|까지|부터))")
_PAINTED = re.compile(r'(<span style="color:(#[0-9A-Fa-f]{6});[^"]*">)([^<]*)(</span>)')
_CHART_MARKS = ("data-lscroll", "data-range-gauge", "data-chart-top", "data-ichart", "data-no-tri")
SAID_MARK = "data-said"   # 남이 한 말(인물 발언 헤드라인 · 요약) — 안의 `60% 상승` 은 그 사람의 말이라 우리 등락 색 · ▲ 를 붙이지 않는다
_VOID = {"br", "img", "hr", "input", "meta", "link", "wbr", "source", "col", "area"}
_COLOR_RE = re.compile(r"(?:^|[;\s\"])color:\s*(#[0-9A-Fa-f]{6})")
_FS_RE = re.compile(r"font-size:\s*(\d+)px")
BODY_PX = 19   # 테마 본문 글자 (dk.BODY) — 글자 크기를 안 정한 자리의 기준


def tri_span(up, px):
    """up 이면 ▲, 아니면 ▼ 를 tri_px(px) 크기로 감싼 span html 을 돌려준다."""
    return f'<span data-tri="1" style="font-size:{tri_px(px)}px;vertical-align:1px;margin-right:2px;">{"▲" if up else "▼"}</span>'


def _tri_sub(text, px, paint=False, bold=False):
    """paint = 바깥에 증감 색이 없다 — 숫자째 증감 색으로 감싼다(`삼성전자 +3.57%` · `목표가 (지금보다 +13.0%)` 처럼 칠하지 않고 남은 증감)."""
    def rep(m):
        num = m.group(2)
        if float(num.replace(",", "")) == 0:
            return num + m.group(3)
        up = m.group(1) == "+"
        out = tri_span(up, px) + num + m.group(3)
        return f'<span style="color:{UP if up else DOWN};{"font-weight:700;" if bold else ""}white-space:nowrap;">{out}</span>' if paint else out   # bold = 강조 카드 문장 (P279)
    return _TRI_SIGNED.sub(rep, text)


def _tri_plain(text):
    """툴팁 글(HTML 못 넣음) — `▲ 1.2%` 글자."""
    def rep(m):
        num = m.group(2)
        if float(num.replace(",", "")) == 0:
            return num + m.group(3)
        return ("▲ " if m.group(1) == "+" else "▼ ") + num + m.group(3)
    return _TRI_SIGNED.sub(rep, text)


def _tri_in_text(t, px, colored, bold=False):
    """글자 노드 하나(_sign_text 가 칠한 span 이 들어 있을 수 있음). colored = 바깥이 이미 증감 색."""
    def painted(m):
        col = m.group(2).lower()
        if col in _UP_COLS or col in _DN_COLS:
            return m.group(1) + _tri_sub(m.group(3), px) + m.group(4)
        return m.group(0)
    t = _PAINTED.sub(painted, t)
    return "".join(p if p.startswith("<") else _tri_sub(p, px, paint=not colored, bold=bold) for p in _TAG.split(t))


# 이미 글자로 쓴 삼각형(`▲&nbsp;0.86%` · 원문 `▼2.21%`) = 위와 같은 삼각형(옆 숫자의 0.714 · 증감 색)으로 (2026-12-23)
_RAW_TRI = re.compile(r"([▲▼])(?:\s|\u00a0|&nbsp;)*(\d[\d,]*(?:\.\d+)?" + _UNITS + r"?)")
_TRI_BEFORE_SIGNED = re.compile(r"[▲▼](?:\s|\u00a0|&nbsp;)*(?=<span style=\"color:#(?:d93025|f44336|1a73e8|2196f3);[^\"]*\">[+\-−]?\d)", re.I)   # 원문 ▼ + 붙인 부호 숫자 = 삼각형 둘 → 하나


def _tri_raw(t, px, colored):
    """글자 속 ▲ · ▼ + 숫자 → tri_span + 숫자. 바깥이 증감 색이 아니면 숫자째 증감 색으로 감싼다."""
    def rep(m):
        up = m.group(1) == "▲"
        out = tri_span(up, px) + m.group(2)
        return out if colored else f'<span style="color:{UP if up else DOWN};white-space:nowrap;">{out}</span>'
    return "".join(p if p.startswith("<") else _RAW_TRI.sub(rep, p) for p in _TAG.split(t))


_TRI_GAP = re.compile(r"([▲▼](?:</span>|</b>)*) (?=\S)")   # 삼각형(과 그것을 감싼 닫는 태그) 뒤 띄어쓰기
_TRI_END = re.compile(r"[▲▼](?:</span>|</b>)*$")


def fix_colons(html):
    """보이는 글의 ":" · "·" 는 앞뒤를 한 칸씩 띄운다 — "라벨 : 값".
    글자 노드와 툴팁·제목 속성(data-tip · title · aria-label)만 고친다. style · script 안, 시각·비율(숫자:숫자), 주소(://)는 건드리지 않는다.
    각 리포트의 build_body 마지막에 한 번 건다 — LLM 서술도 같이 고쳐진다. 줄표 ` — ` 도 여기서 쉼표로 (_no_dash).
    숫자 앞 빼기(−3)는 그린 줄(MINUS_BAR)로, 툴팁 속 빼기는 엔 대시(–)로."""
    html = _TRI_BEFORE_SIGNED.sub("", html)
    out, skip, svg, sent = [], False, False, False
    tri_end = False   # 앞 글자 노드가 ▲ · ▼ 로 끝났나 — 다음 노드 첫 띄어쓰기도 붙인다(`<span>▲</span> 올랐습니다`)
    stack = []   # (태그 이름, 증감 색 여부, 글자 px, 그래프 안, 남이 한 말 안) — 삼각형 크기 · 그래프 건너뛰기용
    for part in _TAG.split(html):
        if part.startswith("<") and part.endswith(">"):
            low = part[:8].lower()
            m_name = re.match(r"<\s*(/?)\s*([A-Za-z0-9:-]+)", part)
            if m_name:
                close, name = m_name.group(1) == "/", m_name.group(2).lower()
                if close:
                    for k in range(len(stack) - 1, -1, -1):
                        if stack[k][0] == name:
                            del stack[k:]
                            break
                elif name not in _VOID and not part.endswith("/>") and not name.startswith("!"):
                    par = stack[-1] if stack else ("", None, BODY_PX, False, False)
                    mc, mf = _COLOR_RE.search(part), _FS_RE.search(part)
                    col = mc.group(1).lower() if mc else None
                    colored = (col in _UP_COLS or col in _DN_COLS) if col else par[1]
                    stack.append((name, colored, int(mf.group(1)) if mf else par[2],
                                  par[3] or name == "svg" or any(k in part for k in _CHART_MARKS), par[4] or SAID_MARK in part))
            if low.startswith("<li") and SENT_ATTR in part:
                sent = True   # 강조 카드 문장 — 여기서 붙이는 증감 숫자는 굵게
            elif low.startswith("</li"):
                sent = False
            if low.startswith(("<script", "<style")):
                skip = True
            elif low.startswith(("</script", "</style")):
                skip = False
            elif low.startswith("<svg"):
                svg = True
            elif low.startswith("</svg"):
                svg = False
            said = SAID_MARK in part or bool(stack and stack[-1][4])   # 남이 한 말 안의 툴팁 · 제목 속성도 증감 부호를 붙이지 않는다

            def _attr(m, said=said):
                v = _space_dots(_space_colons(_no_dash(m.group(2))))
                if not said:
                    v = _sign_text(v, False)
                    v = _tri_plain(v) if m.group(1).startswith("data-tip") else v
                return m.group(1) + _MINUS_NUM.sub("–", v).replace("▲ ", "▲\u00a0").replace("▼ ", "▼\u00a0") + m.group(3)
            out.append(_TIP_ATTR.sub(_attr, part))   # 툴팁 글은 HTML 을 못 넣어 엔 대시로 · 툴팁 증감 = `▲ 1.2%` 글자 (2026-11-12)
        elif skip:
            out.append(part)
        else:
            top = stack[-1] if stack else ("", None, BODY_PX, False, False)
            t = _space_dots(_space_colons(_no_dash(_ASCII_MINUS.sub("−", part) if not svg else part)))
            if not top[4]:   # 남이 한 말 안은 증감 부호 · 색을 붙이지 않는다
                t = _sign_text(t, not svg, sent)
            if not svg and not top[3] and not top[4]:
                t = _tri_raw(t, top[2], bool(top[1]))
                t = _tri_in_text(t, top[2], bool(top[1]), sent)   # 증감 색 숫자 → 삼각형, 그래프 안은 그대로
            if not svg:   # ▲ · ▼ 와 뒤 말은 한 덩어리로 줄바꿈 — 삼각형 뒤 띄어쓰기 = 줄바꿈 없는 칸
                t = _TRI_GAP.sub(lambda m: m.group(1) + "\u00a0", t)
                if tri_end and t.startswith(" ") and t.strip():   # 뒤에 글이 있을 때만 — 빈칸뿐인 글자 노드(카드 머리 끝 띄어쓰기)를 붙는 칸으로 바꾸면 빈 줄이 하나 생긴다(경제 지표 카드 아래가 벌어짐)
                    t = "\u00a0" + t[1:]
                if t.strip():
                    tri_end = bool(_TRI_END.search(t))
            out.append(t if svg else _minus_bar(t))   # 숫자 앞 − 는 그린 줄로 (MINUS_BAR) — SVG <text> 안은 HTML 을 못 넣어 글자 그대로 (2026-11-01: 매출 선 그래프 음수 값이 그림을 깼다, P233)
    return "".join(out)


def capsules(items, size=None, in_title=False):
    """캡슐 줄 — 알약 모양 칸을 한 줄에 이어 놓고, 넘치면 다음 줄로.
    items = [(라벨, 값HTML)]. 라벨 16px 안내 회색 · 값 16px 검정 굵게, "라벨 : 값". 흰 바탕, 테두리 #E2E8F0, 모서리 끝까지 둥글게."""
    pill = (f"display:inline-flex;align-items:center;gap:4px;padding:{6 - VP}px 12px;background:#fff;border:1px solid #E2E8F0;border-radius:999px;"
            f"font-size:{size or SMALL};font-weight:400;line-height:{LH_TINY if (size or SMALL) == TINY else LH_CARD};white-space:nowrap;")
    inner = "".join(f'<span style="{pill}"><span style="color:{NOTE};">{esc(k)} : </span><b style="color:#111;">{v}</b></span>' for k, v in items)
    if in_title:   # 구획 제목 줄 오른쪽 — 좁으면 제목 아래로 내려간다
        return f'<span data-capsules="1" style="display:flex;flex-wrap:wrap;gap:6px;margin-left:auto;align-self:center;">{inner}</span>'
    return f'<div data-capsules="1" style="display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 10px;">{inner}</div>'



_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def write_mock(body, path, title):
    """목업 화면 — 저장소의 index.html(블로그 테마) CSS·JS로 본문을 감싸 글 보기 화면처럼 보이게 한다.
    탭·툴팁·2열·읽는 법 2열이 블로그와 같게 그려진다. 그림은 gh-pages 주소 대신 로컬 output/images 를 쓴다.
    index.html 이 없으면 만들지 않는다 (CI 등)."""
    theme = os.path.join(_ROOT, "index.html")
    if not os.path.exists(theme):
        return None
    idx = open(theme, encoding="utf-8").read()
    css = re.search(r"<b:skin version='1.0'><!\[CDATA\[(.*?)\]\]></b:skin>", idx, re.S)
    js = re.search(r"//<!\[CDATA\[(.*?)//\]\]>", idx, re.S)
    if not (css and js):
        return None
    _here = os.path.dirname(os.path.abspath(path))
    body = re.sub(r"https://cdn\.jsdelivr\.net/gh/[^\"]+?@(?:gh-pages|kr-images)/(images/(?!logos/|people/)[^\"?]+)(?:\?v=\d+)?",
                  lambda m: m.group(1) if os.path.exists(os.path.join(_here, m.group(1))) else m.group(0), body)   # 로컬 사본이 있을 때만 로컬 — 없으면 gh-pages 주소 그대로   # 로고 · 인물 사진은 로컬 사본이 없다 — gh-pages 주소 그대로 (2026-10-25 · 11-07)
    # 글 아래 [목록] · TOP 줄 — 블로그 테마의 글 보기와 같은 마크업. 목록 주소는 본문 [data-list-url] 이 있으면 그것
    lu = re.search(r'data-list-url="([^"]+)"', body)
    nav = (f'<p class="post-nav"><a class="post-nav-list" href="{lu.group(1) if lu else "#"}">목록</a>'
           '<button aria-label="맨 위로" class="post-nav-top" type="button">TOP<svg aria-hidden="true" fill="none" height="22" stroke="currentColor" stroke-linecap="round" '
           'stroke-linejoin="round" stroke-width="1.6" viewBox="0 0 22 22" width="22"><circle cx="11" cy="11" r="10"/><path d="M11 15.5V7M7.5 10.5 11 7l3.5 3.5"/></svg></button></p>')
    # 블로거 공유 위젯 흉내 — 실제 블로그 목록(링크 · Facebook · X · Pinterest · 이메일 · 다른 앱)을 그대로 두고 테마 JS 가 정리하는지 본다 (2026-10-23)
    share = ('<div class="post-share-buttons post-share-buttons-bottom"><div class="byline post-share-buttons goog-inline-block"><div class="sharing">'
             '<button class="sharing-button touch-icon-button"></button><div class="share-buttons-container"><ul class="share-buttons hidden">'
             + "".join(f'<li><span class="sharing-platform-button"><span class="platform-sharing-text">{n}</span></span></li>'
                       for n in ("링크 가져오기", "Facebook", "X", "Pinterest", "이메일", "다른 앱")) + '</ul></div></div></div></div>')
    # 테마가 불러오는 웹 글꼴(Google Fonts — Noto Sans KR 400 · 700 · 900 = 로고 글꼴)도 같이 — 빠져 있어 목업만 시스템 글꼴로 그려졌다 (2026-11-15 브랜드 표기 확인)
    fonts = "".join(re.findall(r"<link[^>]+fonts\.googleapis\.com/css2[^>]+>", idx)).replace("&amp;", "&")
    page = ('<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{esc(title)} — 목업</title>{fonts}<style>{css.group(1)}</style></head>'
            '<body class="item-view no-dashboard"><main class="main-content"><div class="post-shell"><article class="post-outer-container"><div class="post">'
            f'<h3 class="post-title">{esc(title)}</h3><div class="post-body entry-content">{body}</div>{share}</div></article>{nav}</div></main>'
            f'<script>{js.group(1)}</script></body></html>')
    # 테마의 Firebase 웹 키는 목업 파일에 넣지 않는다(공개 저장소 커밋 검사 제11조) — 목업 서버가 보낼 때 index.html 의 값으로 다시 끼운다 (12-03)
    page = re.sub(r"AIza[0-9A-Za-z_\-]{35}", "__NF_FIREBASE_KEY__", page)
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)
    return path


EXCL_ICON = ('<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true" style="flex:none;display:block;" fill="none" stroke="currentColor" stroke-width="1.6">'
             '<circle cx="8" cy="8" r="6.5"/><path d="M8 4.6v4.4" stroke-linecap="round"/><circle cx="8" cy="11.2" r=".9" fill="currentColor" stroke="none"/></svg>')   # 느낌표 = INFO_ICON(i) 뒤집은 모양 (가이드라인 8절 안내형, 원본 hypo_pages)


def excl_note(t, margin="10px 0 0"):
    """주의 · 한계 안내 한 줄 — 느낌표 13 + 13/19 회색, 사이 4, 아이콘 = 첫 줄 가운데."""
    return (f'<div style="display:flex;align-items:flex-start;gap:4px;margin:{margin};font-size:13px;line-height:19px;color:{NOTE};word-break:keep-all;">'
            f'<span style="flex:none;display:flex;align-items:center;height:19px;">{EXCL_ICON}</span><span>{esc(t)}</span></div>')


def muted(t):
    """짧은 안내 글 (빈 구획 안내 등) — ⓘ 필수."""
    return f'<div style="color:{NOTE};font-size:{TINY};line-height:{LH_TINY};margin:2px 0;{GUIDE_IND}">{INFO_ICON}{esc(t)}</div>'   # 여백 40% 줄임, 정수 px (2026-10-12)


def notice(parts):
    """안내 상자 (노랑) — 14px."""
    parts = [p for p in parts if p]
    if not parts:
        return ""
    return (f'<div style="background:#fff8e1;border:1px solid #f4d37a;border-radius:6px;padding:{12 - VP}px 14px;font-size:{TINY};line-height:{LH_TINY};margin:0 0 12px;">'
            + "<br>".join(INFO_ICON + p for p in parts) + "</div>")


PILL_GAP = 5   # 라벨 좌우 바깥 여백 — 모든 라벨
PILL_MID = "position:relative;top:-1px;"   # vertical-align:middle 은 한글 가운데보다 약 1px 낮다 (잰 값) — 이어지는 글자와 가운데


def pill(text, kind="area", lead=False, bare=False):
    """라벨(알약). 이어지는 글자와 세로 가운데, 좌우 5px. bare=True: 바깥 여백 없음 — 줄에 홀로 놓인 라벨 (lead 는 옛 인자, 무시)."""
    bd, fg = PILL.get(kind, PILL["neutral"])
    bg = PILL_BG.get(kind, "#fff")
    return (f'<span style="display:inline-block;background:{bg};color:{fg};border:1px solid {bd};border-radius:4px;padding:3px 5px 2px;margin:0 {0 if bare else PILL_GAP}px;{PILL_MID}'
            f'font-size:{PILL_SIZE};font-weight:400;line-height:1;white-space:nowrap;vertical-align:middle;">{esc(text)}</span>')   # 라벨 14px, 어디서나


PILL_PAIR_GAP = 2   # 라벨끼리 사이 — 어디서나 2px. 옛: 엔비디아 3 · 공용 카드 띄어쓰기(약 5) · 트럼프 약 14
_PILL_MARGIN = re.compile(r"margin:0(?: [\d.]+(?:px)?){1,3};")   # 끝의 0 은 px 없이 오기도 한다 (엔비디아 margin:0 3px 0 0)
_PILL_SPACE = re.compile(r">\s+<")


def pill_row(labels_html, outer=0):
    """라벨 여럿을 한 묶음으로 — 라벨끼리 PILL_PAIR_GAP, 묶음 바깥 좌우 outer px(글자 사이에 놓이면 PILL_GAP).
    라벨마다 붙은 바깥 여백 · 사이 띄어쓰기는 지운다(pill · 엔비디아 _pill · 링크 라벨 모두).
    세로 보정(PILL_MID)은 라벨이 아니라 묶음에 한 번 — 보정이 있는 pill 과 없는 방향 라벨(dir_box)이 섞여도 높이가 같다."""
    inner = _PILL_SPACE.sub("><", _PILL_MARGIN.sub("margin:0;", labels_html or "")).replace(PILL_MID, "")
    return (f'<span style="display:inline-flex;align-items:center;gap:{PILL_PAIR_GAP}px;margin:0 {outer}px;{PILL_MID}vertical-align:middle;white-space:nowrap;">{inner}</span>'
            if inner else "")


LOGO_BASE = "https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/images/logos/"   # 우리 gh-pages 사본 (핫링크 아님)
_LOGO_META = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ref", "ticker_logos.json")   # fetch_ticker_logos.py 가 만든다
_logos = None


def _logo_files():
    global _logos
    if _logos is None:
        try:
            import json
            with open(_LOGO_META, encoding="utf-8") as f:
                _logos = json.load(f).get("logos") or {}
        except (OSError, ValueError):
            _logos = {}
    return _logos


LOGO_VER = "2"   # 로고 파일을 바꾸면 올린다 — 브라우저가 옛 로고를 7일 간 들고 있다 (2026-11-15: 바탕 네모 흰색으로 바꿈)


# 로고 없는 종목 배지 바탕 = 차분한 진한 세 가지를 돌려 쓴다. (바탕, 글자)
# 증감(빨강 · 파랑) · 주인공(주황) · 일정(보라)과 겹치지 않는 색. 같은 종목 = 늘 같은 색(티커 · 코드 글자 코드 합 % 3) — 테마 JS(제목 배지)도 같은 셈
BADGE_COLORS = (("#2F6F68", "#FFFFFF"), ("#5B6B3A", "#FFFFFF"), ("#86683A", "#FFFFFF"))   # 진한 청록 · 올리브 · 모래 + 흰 글자 — 흰 글자 대비 5.8 · 5.8 · 5.2


def badge_color(key):
    """key 의 글자 코드 합을 색 목록 길이로 나눈 나머지로 BADGE_COLORS 에서 색 하나를 고른다. 같은 key 는 늘 같은 색."""
    return BADGE_COLORS[sum(ord(c) for c in str(key or "")) % len(BADGE_COLORS)]


def ticker_logo(sym, size=20):
    """종목 이름 앞 둥근 로고.
    2026-10-21: 제3자 핫링크(financialmodelingprep)를 빼고 티커 두 글자 배지로 바꿨다 (D4-6).
: 로고는 신뢰도 — 우리 gh-pages 에 복사한 로고(ref/ticker_logos.json 에 있는 종목)만 쓴다. 식별 용도로
    원래 모양 그대로 작게. 목록에 없는 종목(ETF · 삭제 요청)은 예전처럼 두 글자 배지 (운영지침 4-6)."""
    sym = str(sym or "").strip().upper()
    if not sym or not sym.replace("-", "").replace(".", "").isalnum():
        return ""
    rec = _logo_files().get(sym)
    if rec:
        return (f'<img src="{LOGO_BASE}{esc(rec["file"])}?v={LOGO_VER}" alt="" width="{size}" height="{size}" loading="lazy" '
                f'style="display:inline-block;width:{size}px;height:{size}px;border-radius:50%;vertical-align:-4px;margin-right:6px;'
                f'background:#fff;object-fit:cover;outline:1px solid #E2E8F0;outline-offset:-1px;">')   # 모든 로고 = 흰 바탕 + 회색 외곽선 — 바탕 없는 로고를 회색으로 채우니 크기가 제각각으로 보였다
    txt = sym.replace("-", "").replace(".", "")[:2]
    fs = max(8, int(size * 0.42))
    bg, fg = badge_color(sym.split(".")[0])
    return (f'<span aria-hidden="true" style="display:inline-block;width:{size}px;height:{size}px;line-height:{size}px;border-radius:50%;'
            f'vertical-align:-4px;margin-right:6px;background:{bg};color:{fg};font-size:{fs}px;font-weight:700;text-align:center;'
            f'letter-spacing:0;white-space:nowrap;overflow:hidden;">{txt}</span>')


def name_logo(sym, name="", size=24):
    """이름 앞 로고 — 이슈 페이지 수혜주 줄(mock_issue_watch._logo)과 같은 꼴: 우리 gh-pages 로고, 없으면 미국은 티커 두 글자 · 한국은 이름 첫 글자 원(숫자 코드 배지 X).
    flex 줄 안에 넣는다(세로 가운데는 줄이 맞춤).: 한국 연결 종목 줄도 수혜주처럼."""
    s = str(sym or "").strip().upper()
    kr = s.endswith((".KS", ".KQ"))
    if s in _logo_files() or (s and not kr):
        return ticker_logo(s, size).replace("display:inline-block;", "display:inline-block;flex:none;", 1).replace("vertical-align:-4px;", "").replace("margin-right:6px;", "margin-right:8px;")
    if not name:
        return ""
    bg, fg = badge_color(s.split(".")[0] if s else name)
    return (f'<span aria-hidden="true" style="display:inline-block;flex:none;width:{size}px;height:{size}px;line-height:{size}px;border-radius:50%;margin-right:8px;'
            f'background:{bg};color:{fg};font-size:{max(8, size // 2)}px;font-weight:700;text-align:center;">{esc(str(name)[:1])}</span>')


NEWS_VP = 8   # 19px 글 · 행간 35 의 반쪽 (2026-11-06 34 → 35, 옛 7)


def item_cards(items_html, sub=False):   # sub=True: 카드 끝 줄이 14px 보조 줄
    """기사 카드 — 뉴스 기사 하나가 카드 하나. 흰 바탕, 테두리, 모서리 8px,
    위아래 14px · 좌우 12px, 카드 사이 8px. 18px · 행간 27. 항목은 li — 홈 카드가 글머리표로 읽는다."""
    # 뉴스 제목은 본문 행간 34 — 행간 반쪽 7 만큼 padding 을 덜어 보이는 위아래 22
    lis = "".join(f'<li style="margin:0 0 8px;padding:{SEP_GAP - NEWS_VP}px 12px {SEP_GAP - (VP if sub else NEWS_VP)}px;background:#fff;border:1px solid #E2E8F0;border-radius:8px;line-height:{LH_BODY};">{h}</li>'
                  for h in items_html)
    return f'<ul style="margin:0 0 8px;padding:0;list-style:none;font-size:{SMALL};">{lis}</ul>' if lis else ""


def list_card(items_html):
    """글 항목 카드 — 뉴스처럼 문장 항목을 한 카드 안에 가로 구분선으로. 18px, 행간 27.
    항목은 li 로 둔다 — 홈 카드가 글머리표로 읽는다. 구분선은 border-top 대신 box-shadow (홈 카드는 border-top 요소를 건너뛴다)."""
    lis = "".join(f'<li style="margin:0;padding:{SEP_GAP - VP - 1}px 12px;line-height:{LH_CARD};{"" if i == 0 else "box-shadow:inset 0 1px 0 #E2E8F0;"}">{h}</li>'
                  for i, h in enumerate(items_html))
    return (f'<ul style="background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:0;margin:0 0 8px;list-style:none;'
            f'font-size:{SMALL};">{lis}</ul>') if lis else ""


def stat_line(items):
    """한 줄 수치 카드 — 카드 하나에 `이름 값`을 세로 구분선으로 나란히.
    이름 16px(왼쪽 정보) · 값 18px 굵게. items = [(이름, 값HTML)]. 칸은 글자 폭만큼, 남는 폭은 고르게."""
    cells = "".join(f'<span style="flex:1 1 auto;text-align:center;white-space:nowrap;padding:0 8px;{"border-left:1px solid #E2E8F0;" if i else ""}">'
                    f'<span style="font-size:{NAME};font-weight:400;color:#111;">{esc(k)}</span> : <b style="color:#111;font-size:18px;">{v}</b></span>'   # 이름 보통 굵기 · 숫자 18px (2026-10-14 사用자)   # `기사 : 29`
                    for i, (k, v) in enumerate(items))
    return (f'<div style="display:flex;align-items:center;background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:{10 - VP}px 4px;'
            f'margin:0 0 8px;font-size:{SMALL};line-height:{LH_CARD};">{cells}</div>')


def bullets(texts):
    """18px 글 목록 — 3px 점, 행간 33. 서술 문장의 증감도 같은 색 규칙."""
    return dot_ul(dot_li(tint(esc(t)), size=3, lh=LH_BODY, margin=LI_MARGIN) for t in texts)


LI_MARGIN = "12px 0"   # 본문 글머리표 사이 6 → 12


def dot_ul(items_html):
    """점 글머리표 목록 (dot_li 묶음) — 기본 원형 글머리표는 쓰지 않는다."""
    return "<ul style='margin:0 0 8px;padding:0 0 0 14px;list-style:none;'>" + "".join(items_html) + "</ul>"   # 카드 밖 글머리표는 왼쪽 14px 들여쓰기


ROW_L = "flex:0 0 40%;max-width:40%;min-width:0;white-space:normal;"   # A 카드 이름 40% — 값 `$229.28 ▼ 0.52%` 한 줄
ROW_R = "flex:1 1 0;min-width:0;text-align:right;white-space:nowrap;"


def row(name, value_html, tone=""):
    """A타입 한 줄 카드: 이름 좌 · 값 우 한 줄 (18px, 구분선 없는 카드라 이름도 18px)."""
    return f'<span style="{ROW}{tone}"><span style="{ROW_L}font-weight:700;color:#111;">{esc(name)}</span> <span style="{ROW_R}">{value_html}</span></span> '


def multi(rows):
    """C타입: (이름, 값HTML) 여러 줄을 한 카드에. data-grid=2: 데스크톱에서 2열 (테마 CSS)."""
    out = ""
    for i, (name, value_html) in enumerate(rows):
        out += (f'<span style="{MULTI_ROW}{MULTI_SEP if i else ""}"><span style="{COL_L}font-weight:700;color:#111;font-size:{NAME};">{paren(esc(name))}</span> '
                f'<span style="{COL_R}font-weight:700;font-size:{CHG_SIZE};line-height:25px;">{value_html}</span></span> ')   # 17/25 (0-2)
    return f'<span data-grid="2" style="{MULTI}">{out}</span> '


E_CELL = f"display:flex;flex:1;min-width:0;flex-wrap:wrap;justify-content:space-between;align-items:center;column-gap:8px;padding:{SEP_GAP - VP - 1}px 12px;white-space:nowrap;line-height:{LH_CARD};"
E_NAME = "flex:0 1 auto;min-width:0;white-space:nowrap;font-weight:700;color:#111;font-size:16px;"
E_VALUE = "flex:none;margin-left:auto;white-space:nowrap;font-weight:700;"


def multi2(items):
    """E타입 2열 멀티 카드: 한 줄에 둘, 세로 구분선 — 폰에서도 2열.
    칸 안은 65/35 대신 이름 왼쪽 · 값 오른쪽, 한 줄에 안 들어가면 값이 칸 안 다음 줄 오른쪽으로 내려간다."""
    out = ""
    for i in range(0, len(items), 2):
        pair = items[i:i + 2]
        r = ""
        for j, it in enumerate(pair):
            name, value_html = it[0], it[1]
            logo = ticker_logo(it[2]) if len(it) > 2 and it[2] else ""   # 3번째 값 = 티커 로고
            r += (f'<span style="{E_CELL}{"border-left:1px solid #E2E8F0;" if j else ""}">'
                  f'<span style="{E_NAME}">{logo}{paren(esc(name))}</span> <span style="{E_VALUE}">{value_html}</span></span> ')
        if len(pair) == 1:
            r += f'<span style="{E_CELL}border-left:1px solid #E2E8F0;"></span>'
        out += f'<span data-pair="1" style="display:flex;{MULTI_SEP if i else ""}">{r}</span> '
    return f'<span style="{MULTI}">{out}</span> '


SHORT_VALUE = 5   # 오른쪽 값이 모두 이 글자 수 미만인 카드는 왼쪽 80%


def value_len(value_html):
    """값의 보이는 글자 수 (태그·공백 빼고)."""
    t = html_mod.unescape(re.sub(r"<[^>]+>", "", value_html or ""))
    return len(re.sub(r"\s+", "", t))


def short_values(rows):
    """카드의 오른쪽 값이 모두 SHORT_VALUE 자 미만인가 — 카드 단위로 정해 줄마다 칸이 같게."""
    return bool(rows) and all(value_len(r[1]) < SHORT_VALUE for r in rows)


def _px(html_text, size):
    """글자 폭 어림(px) — 한글 0.95em · 영문 대문자 0.68 · 소문자 0.52 · 숫자 0.58 · 공백 0.28 · 문장부호 0.32 (320px 화면에서 잰 값에 맞춤).
    한 줄에 들어가는지 고르는 데만 쓴다."""
    t = html_mod.unescape(re.sub(r"<[^>]+>", "", html_text or ""))

    def w(ch):
        if "\uac00" <= ch <= "\ud7a3":
            return 0.95
        if ch.isdigit():
            return 0.58
        if ch.isupper():
            return 0.68
        if ch.isalpha():
            return 0.52
        return 0.28 if ch == " " else 0.32
    return sum(w(ch) for ch in t) * size


INLINE_ROOM = 294   # 폰(본문 320px)에서 C 카드 줄 안쪽 폭 — 왼쪽 칸 = 이 폭 × 65%(짧은 값 카드 80%)


def fits_inline(name_html, sub, left_pct=65, name_px=16):
    """구분명 │ 보조 줄 첫 덩어리(뒤 가운뎃점 포함)가 폰 한 줄에 들어가는가. 안 들어가면 보조 줄은 이름 아래(구분선 없이) —
    구분선이 둘째 줄 첫머리로 밀리지 않게 (2026-10-12, 트럼프 급상승 주제에서 발견)."""
    chunks = str(sub).split(" · ")
    pill = 18 if ">N</span>" in name_html else 0
    need = _px(name_html.replace(">N</span>", "></span>"), name_px) * 1.04 + pill + 17 + _px(chunks[0], 14) + (10 if len(chunks) > 1 else 0)
    return need <= INLINE_ROOM * left_pct / 100 - 4


def crow_left(name_html, sub="", left_pct=65, block=False, name_size=None, tip_text=None):
    """C 카드 왼쪽 칸 안: 구분명(굵게) │ 보조 줄(14px #7A7A7A) 한 줄로.
    넘치면 · 에서 다음 줄로 이어진다. 엔비디아 렌더러도 이것을 쓴다."""
    ns = name_size or NAME
    t = tip_anno(tip_text) if tip_text else ""   # 구분명 옆 `안내 ?` — 그 줄의 읽는 법
    if t:
        return _crow_left_tip(name_html, sub, left_pct, block, ns, t)
    if not sub:
        return f'<span style="font-weight:700;color:#111;font-size:{ns};">{paren(name_html)}</span>'
    if block or not fits_inline(name_html, sub, left_pct, int(ns[:-2])):   # 한 줄에 못 들어가면(또는 block) 이름 아래 블록
        return (f'<span style="font-weight:700;color:#111;font-size:{ns};">{paren(name_html)}</span>'
                f'<span style="display:block;color:{SUB};font-weight:400;font-size:{TINY};line-height:{LH_TINY};">{sub_line(sub)}</span>')
    return (f'<span style="font-weight:700;color:#111;font-size:{ns};">{paren(name_html)}</span>'
            f'<span style="color:{SUB};font-weight:400;font-size:{TINY};line-height:{LH_TINY};">{sub_line(sub, lead=VSEP)}</span>')


def _crow_left_tip(name_html, sub, left_pct, block, ns, t):
    core, sep, par = name_html.partition(" (")   # `안내 ?` 는 이름 바로 뒤, 괄호는 그 뒤에(괄호째 줄바꿈) — 2026-10-13
    name = (f'<span><span style="font-weight:700;color:#111;font-size:{ns};">{core}</span>{t}'
            + (f'<span style="font-weight:700;color:#111;font-size:{ns};">{paren(sep + par)}</span>' if sep else "") + "</span>")   # 한 span 으로 묶어 팝업 제목 = 구분명
    if not sub:
        return name
    if block or not fits_inline(name_html + "??", sub, left_pct, int(ns[:-2])):
        return name + f'<span style="display:block;color:{SUB};font-weight:400;font-size:{TINY};line-height:{LH_TINY};">{sub_line(sub)}</span>'
    return name + f'<span style="color:{SUB};font-weight:400;font-size:{TINY};line-height:{LH_TINY};">{sub_line(sub, lead=VSEP)}</span>'


VSEP = '<span style="display:inline-block;width:1px;height:14px;background:#E2E8F0;margin:0 8px;vertical-align:-1px;"></span>'


CHG_SIZE = "17px"   # 흰 카드 오른쪽 증감 숫자 19 → 18 → 17
_ARROW_SPAN = re.compile(r'(<span style="color:#[0-9A-Fa-f]{3,6};font-weight:700;white-space:nowrap;)(">[▲▼–])')


def small_chg(value_html):
    """값 칸의 증감(arrow) 글자만 CHG_SIZE 로."""
    return _ARROW_SPAN.sub(lambda m: f"{m.group(1)}font-size:{CHG_SIZE};line-height:25px;{m.group(2)}", value_html)


def crow(name_html, value_html, sub="", first=False, left=None, short=False, nowrap=False, sub_below=False, sub_block=False, name_size=None, tip_text=None):
    """C 카드 한 줄: 왼쪽 구분명 │ 보조 줄, 오른쪽 값. name_html 은 이스케이프된 HTML.
    left = 왼쪽 칸 %. nowrap = 값을 한 줄로.
    sub_below = 보조 줄을 구분명 옆이 아니라 줄 아래 카드 폭 전체 한 줄로.
    sub_block = 보조 줄을 구분명 아래 줄로 (왼쪽 칸 안) — 종목 아래 거래량."""
    if isinstance(left, str):   # 호출부가 left="65%" 로 넘기는 곳이 있다 — 숫자로 (2026-10-14: 트럼프 발언 카드에서 fits_inline 이 '65%' / 100 으로 죽던 것)
        left = int(left.rstrip("%"))
    if name_size != EMPH_NAME:   # 흰 카드만 증감 18px — 강조 카드 제외
        value_html = small_chg(value_html)
    col_l = f"flex:0 0 {left}%;max-width:{left}%;min-width:0;white-space:normal;" if left else COL_L75 if short else COL_L
    col_r = COL_R.replace("white-space:normal;", "white-space:nowrap;") if nowrap else COL_R
    below = (f'<span style="flex:0 0 100%;color:{SUB};font-weight:400;font-size:{TINY};line-height:{LH_TINY};white-space:nowrap;">{sub_line(sub)}</span>'
             if sub and sub_below else "")
    row_st = MULTI_ROW + ("flex-wrap:wrap;row-gap:0;" if below else "")
    return (f'<span style="{row_st}{"" if first else MULTI_SEP}">'
            f'<span style="display:block;line-height:{LH_CARD};{col_l}">{crow_left(name_html, "" if below else sub, left or (80 if short else 65), block=sub_block, name_size=name_size, tip_text=tip_text)}</span> '
            f'<span style="{col_r}font-weight:700;font-size:{CHG_SIZE};line-height:25px;">{value_html}</span>{below}</span> ')   # 흰 카드 값 = 종목 페이지 VAL 17/25 (2026-11-07 0-2, 옛 19/24 물려받음)   # 왼쪽 65% · 오른쪽 35%, 값이 모두 짧으면 80 · 20, left 가 있으면 그 값


EMPH_BG, EMPH_BD = "#FFF7EE", "#FEE6CA"   # 강조 카드 배경·테두리 (오렌지)


def ccard(rows, left=None, attrs="", emph=False, pad=None, fold_at=None, noun=""):
    """C 카드 묶음: rows = [(name_html, value_html, sub_html[, left_pct[, nowrap[, sub_below]]])]. left = 카드 전체 왼쪽 %. emph=True 면 강조 카드 배경(오렌지, 줄 구분선도 오렌지): 급상승 주제."""
    short = short_values(rows)   # 값이 모두 5자 미만 → 왼쪽 80%
    # 줄 튜플 4번째 값 = 그 줄의 왼쪽 % (예: 시장 상태 막대 줄 30), 없으면 카드의 left
    parts = [crow(r[0], r[1], r[2], first=(i == 0 or i == fold_at), short=short, left=(r[3] if len(r) > 3 else left), nowrap=bool(len(r) > 4 and r[4]),
                         sub_below=bool(len(r) > 5 and r[5]), name_size=EMPH_NAME if emph else None,
                         tip_text=(r[6] if len(r) > 6 else None))   # 7번째 값 = 구분명 옆 ? 툴팁   # 강조 카드는 왼쪽 18px
             for i, r in enumerate(rows)]
    if pad is not None:
        parts = [x.replace(f"padding:{SEP_GAP - VP - 1}px 12px;", f"padding:{pad - VP}px 12px;") for x in parts]
    if fold_at is not None and len(parts) > fold_at:   # 펼침은 같은 카드 안
        return fold_card("".join(parts[:fold_at]), "".join(parts[fold_at:]), f"{noun} {len(parts) - fold_at}개 더 보기", attrs=attrs)
    inner = "".join(parts)
    box = MULTI
    if emph:   # 강조 C 카드: 행간 32, 구분선 위아래 14 그대로, 구분선이 여러 개라 카드 위 · 아래도 14 그대로
        inner = inner.replace(MULTI_SEP, f"border-top:1px solid {EMPH_BD};").replace(f"line-height:{LH_CARD};", f"line-height:{LH_EMPH};")
        inner = inner.replace(f"padding:{SEP_GAP - VP - 1}px 12px;", f"padding:{14 - VP_EMPH}px 12px {14 - VP}px;")   # 줄 위는 18px 이름(반쪽 6), 줄 아래는 14px 보조 줄(반쪽 2)
        box = MULTI.replace("background:#fff;border:1px solid #E2E8F0;", f"background:{EMPH_BG};border:1px solid {EMPH_BD};--grid-line:{EMPH_BD};").replace(
            f"line-height:{LH_CARD};", f"line-height:{LH_EMPH};")   # 구분선이 여러 개인 강조 카드 — 위아래 14 그대로(줄이 갖는다)
    return f'<div data-cards="1" {attrs} style="margin:0 0 8px;"><span data-grid="2" style="{box}">{inner}</span></div>'


def cards(html):
    """글 머리 카드 묶음 — data-lead: 홈 카드가 제목 없는 머리 구획으로 읽는다 (data-cards 는 엔비디아 탭 JS 가 보므로 여기선 쓰지 않는다)."""
    return f'<div data-lead="1" style="margin:0 0 8px;">{html}</div>'


def dcard(html, theme="neutral"):
    """D 본문 카드 (문장·목록). 배경은 방향 테마."""
    bg, bd = CARD_DIR.get(theme, CARD_DIR["neutral"])
    if theme == "neutral":   # 기본 카드 — 보이는 위아래 14
        return f'<div style="background:{bg};border:1px solid {bd};border-radius:10px;padding:{14 - VP}px 14px;margin:0 0 8px;line-height:{LH_CARD};">{html}</div>'
    return f'<div style="background:{bg};border:1px solid {bd};border-radius:10px;padding:{EMPH_PAD - VP_EMPH}px 14px;margin:0 0 8px;line-height:{LH_EMPH};">{html}</div>'   # 강조 카드: 위아래 24 · 행간 32


STATE_CARD = {"good": ("#F0FDF4", "#BBF7D0"), "uncertain": ("#F5F3FF", "#E8E4FE"), "negative": ("#EFF6FF", "#D6E8FE"), "neutral": ("#F8FAFC", "#E2E8F0")}   # 신호 라벨 색의 카드판 — 중립 테두리 = 종목 페이지 회색 강조 카드 #E2E8F0 (2026-11-07 0절, 옛 #CBD5E1)


def state_card(head_html, kind="neutral", right_html="", sub_html="", items=(), chev=False, center=False):
    """상태 카드. 첫 줄 왼쪽 결론(굵게 검정 16px) · 오른쪽 값,
    둘째 줄 sub_html(14px 한 줄 설명), items = [(라벨, 내용)] 은 얇은 선 아래 3px 점 글머리표 14px."""
    bg, bd = STATE_CARD.get(kind, STATE_CARD["neutral"])
    head = (f'<span style="display:flex;justify-content:{"center" if center else "space-between"};align-items:center;gap:12px;{"text-align:center;" if center else ""}">'
            f'<span style="font-weight:{STATE_TITLE_W};color:#111;font-size:{EMPH_Q};line-height:{LH_EMPH_Q};">{head_html}</span>'   # 굵기 = 종목 페이지 질문 500 (P131, 2026-11-07)
            + (f'<span style="display:inline-flex;align-items:center;font-weight:{STATE_ANS_W};white-space:nowrap;font-size:{EMPH_Q};line-height:{LH_EMPH_Q};{"margin-left:auto;" if chev else ""}">{emph_tri(right_html)}</span>' if right_html else "")   # 라벨 · 숫자 세로 가운데
            + ((("" if right_html else '<span style="margin-left:auto;"></span>') + emph_fold_btn(lighten(bg), bd)) if chev else "") + "</span>")   # 접기 버튼 = 종목 페이지와 같은 함수(왼쪽 12 · 화살표 색, 2026-11-07)   # chev: 맨 오른쪽 공식 접기 버튼, 바탕은 카드 색 20% 밝게
    sub = f'<div style="font-size:{TINY};line-height:{LH_TINY};color:#333;margin-top:2px;{"text-align:center;" if center else ""}">{sub_html}</div>' if sub_html else ""   # center: 종합 상태 카드 가운데
    lis = "".join(dot_li((f"<b>{esc(k)}</b> : " if k else "") + esc(v), size=2, color="#333", margin="8px 0") for k, v in items)
    body = (f'<div style="margin-top:{14 - VP_EMPH + 3}px;padding-top:{14 - VP}px;border-top:1px solid {bd};font-size:{TINY};line-height:{LH_TINY};">'   # 제목 ~ 구분선 14 · 구분선 ~ 글 14
            f"<ul style='margin:-8px 0;padding:0;list-style:none;'>{lis}</ul></div>") if lis else ""   # 음수 margin = 첫·끝 li 의 8px 지우기
    # 위아래 24 — 끝 줄이 14px 글(행간 20)이면 반쪽 2, 18px 제목이면 6
    bottom = EMPH_PAD - (VP if (lis or sub_html) else VP_EMPH)
    return f'<div style="background:{bg};border:1px solid {bd};border-radius:10px;padding:{EMPH_PAD - VP_EMPH}px 14px {bottom}px;margin:0 0 8px;line-height:{LH_EMPH};">{head}{sub}{body}</div>'


def emph_list(lines):
    """강조 카드 + 3px 점 글머리표 16px. lines = 이스케이프 전 문장들. 증감은 색."""
    lis = "".join(dot_li(tint(esc(t)), size=3, lh=LH_EMPH) for t in lines if str(t).strip())   # 강조 카드 18px 글 → 행간 32
    if not lis:
        return ""
    return (f'<div style="background:{EMPH_BG};border:1px solid {EMPH_BD};border-radius:10px;padding:{EMPH_PAD - VP_EMPH}px 14px;margin:0 0 8px;line-height:{LH_EMPH};">'   # 강조 카드: 위아래 24 · 행간 32
            f"<ul style='margin:-9px 0;padding:0;list-style:none;font-size:{SMALL};color:#111;'>{lis}</ul></div>")   # 음수 margin = 첫·끝 li 의 9px 지우기


ACC_CHEV = ('<svg class="acc-chev" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round" style="flex:none;transition:transform .15s;"><path d="M4 6l4 4 4-4"/></svg>')


def lighten(hex_color, amt=0.2):
    """흰색 쪽으로 amt 만큼 섞은 색 — 공식 접기 버튼 바탕."""
    h = hex_color.lstrip("#")
    h = "".join(c * 2 for c in h) if len(h) == 3 else h   # #fff 같은 3자리도 (등락 0% 종목의 바탕 #fff 에서 죽던 것, 2026-10-26)
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#" + "".join(f"{round(c + (255 - c) * amt):02X}" for c in (r, g, b))


def mix(a, b, amt):
    """a 에 b 를 amt 만큼 섞은 색 (#RRGGBB)."""
    ha, hb = (h.lstrip("#") for h in (a, b))
    ca, cb = ([int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in (ha, hb))
    return "#" + "".join(f"{round(x + (y - x) * amt):02X}" for x, y in zip(ca, cb))


def darken(hex_color, amt=0.05):
    """검정 쪽으로 amt 만큼 섞은 색."""
    h = hex_color.lstrip("#")
    h = "".join(c * 2 for c in h) if len(h) == 3 else h   # #fff 같은 3자리도 (등락 0% 종목의 바탕 #fff 에서 죽던 것, 2026-10-26)
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#" + "".join(f"{round(c * (1 - amt)):02X}" for c in (r, g, b))


def card_line(theme):
    """강조 카드 안 연한 구분선 색 — 근거 줄 사이 선(cards.question_card bd_row · cards.line_col)과 같다."""
    return darken(lighten(lighten(CARD_DIR[theme][1]), 0.3), 0.02)


def dir_theme(v, d=2):
    """등락 값 → 카드 방향(positive · negative · neutral). 반올림해 0 이면 보합 = neutral."""
    return "neutral" if v is None or round(v, d) == 0 else "positive" if v > 0 else "negative"


def dir_cells(cells, themes, radius=8):
    """지수 가로 카드 칸들 — 칸마다 그날 방향의 강조 카드 모양.
    칸 html 은 `<span data-idx-cell="1" style="` 로 시작하고 배경은 칸이 갖는다. 바깥 테두리 = 그 칸 방향의 카드 테두리(CARD_DIR 둘째 값),
    칸 사이 세로선 = 오른쪽 칸 방향의 연한 구분선(card_line). 방향이 다른 칸이 이웃하면 바깥선 색이 칸 경계에서 바뀐다."""
    out, n = [], len(cells)
    for i, (c, th) in enumerate(zip(cells, themes)):
        bd = CARD_DIR[th][1]
        st = f"border-top:1px solid {bd};border-bottom:1px solid {bd};"
        st += f"border-left:1px solid {bd};" if i == 0 else f"border-left:1px solid {card_line(th)};"
        if i == n - 1:
            st += f"border-right:1px solid {bd};"
        r_l, r_r = (radius if i == 0 else 0), (radius if i == n - 1 else 0)
        st += f"border-radius:{r_l}px {r_r}px {r_r}px {r_l}px;"
        out.append(c.replace('data-idx-cell="1" style="', f'data-idx-cell="1" style="{st}', 1))
    return "".join(out)



FOLD_BOX, FOLD_RADIUS, FOLD_ICON, FOLD_LEFT = 31, 7, 14, 4   # 화살표 18 → 14   # 공식 접기 버튼: 엔비디아 평균 등급 네모 28 → 10% 크게 31, 화살표 16 → 18, 왼쪽 여백 4


PLUS_BOX, PLUS_RADIUS, PLUS_ICON, PLUS_BD = 22, 6, 10, "#E2E8F0"   # 펼침 + · − = 외곽선 상자 22 · 모서리 6 · 테두리 #E2E8F0 + 그림 10 · 선 1.5px(viewBox 12 의 1.8)


def plus_btn():
    """펼침 + 버튼(증시 전망 지난 날 줄 · MY 알림 칸 뉴스 줄). 펼치면 세로획(.fc-plus-v)을 CSS 로 숨겨 − 로 — 숨기는 규칙은 쓰는 쪽 CSS(`[open]>summary .fc-plus-v{display:none}`). 누르는 곳 = summary 줄."""
    return (f'<span aria-hidden="true" style="display:inline-flex;flex:none;align-items:center;justify-content:center;width:{PLUS_BOX}px;height:{PLUS_BOX}px;'
            f'box-sizing:border-box;border:1px solid {PLUS_BD};border-radius:{PLUS_RADIUS}px;background:#fff;color:#111;align-self:center;">'
            f'<svg viewBox="0 0 12 12" width="{PLUS_ICON}" height="{PLUS_ICON}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">'
            f'<path d="M2 6h8"/><path class="fc-plus-v" d="M6 2v8"/></svg></span>')


def fold_btn(bg="#fff", bd="#E2E8F0", ink="#111"):
    """공식 접기 버튼 — 줄 오른쪽 끝 네모 안 화살표 (가이드라인 10-6). 흰 카드 위에선 흰 바탕, 색 배경 카드 위에선 bg = 그 배경을 20% 밝게(lighten), bd = 카드 테두리.
    바깥 details[data-acc][open] 이면 테마 CSS가 화살표를 위로 돌린다."""
    chev = ACC_CHEV.replace('width="16" height="16"', f'width="{FOLD_ICON}" height="{FOLD_ICON}"')
    return (f'<span style="display:inline-flex;flex:none;align-items:center;justify-content:center;width:{FOLD_BOX}px;height:{FOLD_BOX}px;box-sizing:border-box;'
            f'border:1px solid {bd};border-radius:{FOLD_RADIUS}px;background:{bg};color:{ink};margin-left:{FOLD_LEFT}px;vertical-align:middle;">{chev}</span>')


# 펼침 · 접기 카드 버튼 (`○○ n개 더 보기` · `그 외 n건` · `표 보기`) — 글자 14px
# 공통 버튼(가이드라인 10절, 2026-12-01) — 실행 = 흰 바탕 · 1px #111 · 굵게, 물러서기 = 1px #E2E8F0 · 회색 · 보통. 검은 바탕은 `목록` 버튼만
BTN_GO = "box-sizing:border-box;border:1px solid #111;border-radius:8px;background:#fff;color:#111;font:inherit;font-weight:700;cursor:pointer;"
BTN_BACK = "box-sizing:border-box;border:1px solid #E2E8F0;border-radius:8px;background:#fff;color:#6B7280;font:inherit;font-weight:400;cursor:pointer;"
BTN_DANGER = f"box-sizing:border-box;border:1px solid {UP};border-radius:8px;background:#fff;color:{UP};font:inherit;font-weight:700;cursor:pointer;"   # 되돌릴 수 없는 실행(다시 시작 · 지우기 · 탈퇴 · 삭제) = 상승색 테두리 · 글자 — 매수 칸 고름(보유 종목 편집 · 모의투자 주문)과 같은 색 (가이드라인 10절)
FOLD_BTN = ("cursor:pointer;list-style:none;display:flex;justify-content:center;align-items:center;gap:6px;"
            f"padding:{10 - VP}px 12px;background:#fff;border:1px solid #E2E8F0;border-radius:8px;color:#111;font-size:{TINY};line-height:{LH_TINY};font-weight:700;")


def fold(label, inner_html):
    """펼침 버튼 (가이드라인 2-1 H 카드 버튼) — 눌러야 inner_html 이 보인다. details data-acc: 테마 CSS가 화살표를 돌리고 홈 카드는 건너뛴다.
    data-fold · data-label: 테마 JS(details[data-fold])가 펼친 내용을 버튼 위로 옮기고 글자를 `접기`로 바꾼다 — 펼친 뒤에도 버튼이 맨 아래 (:
    "더 보기를 누르면 펼쳐진 것 아래에 버튼이 있어야 한다"). fold_card 와 같은 동작. JS 없으면 그냥 details."""
    return (f'<details data-acc="1" data-fold="1" data-label="{esc(label)}" style="margin:0 0 8px;"><summary style="{FOLD_BTN}"><span>{esc(label)}</span> {ACC_CHEV}</summary>'
            f'<div style="margin-top:8px;margin-bottom:8px;">{inner_html}</div></details>')


def state_fold(card_html, inner_html):
    """상태 카드를 버튼으로 — 누르면 아래 inner_html(카드)이 펼쳐진다, 기본 닫힘.
    card_html 은 state_card(..., chev=True). details data-acc: 테마 CSS가 열리면 화살표를 위로 돌리고 홈 카드는 건너뛴다."""
    card = card_html.replace("margin:0 0 8px;", "margin:0;", 1)   # 카드 아래 8px 은 details 가 갖는다
    return (f'<details data-acc="1" style="margin:0 0 8px;"><summary style="list-style:none;cursor:pointer;display:block;">{card}</summary>'
            f'<div style="margin-top:8px;">{inner_html}</div></details>')


SUB_DOT = 4   # 소제목 앞 점
SUB_TOP_EXTRA = 15   # 소제목 위 여백 +15 → 29


RULE_GAP = SEP_GAP + 5   # 카드 없이 가로 구분선만 둔 목록 — 선 위아래 보이는 27


def item_rules(items_html, sub=False, indent=0, first_top=2):
    """기사 목록 — 카드 없이 기사 사이 가로 구분선.
    18px · 행간 34. 첫 기사 위는 구획 제목 밑줄이 대신한다. 항목은 li — 홈 카드가 글머리표로 읽는다. 구분선은 box-shadow (홈 카드는 border-top 요소를 건너뛴다)."""
    bottom = RULE_GAP - (VP if sub else NEWS_VP)
    lis = "".join(f'<li style="margin:0;padding:{(RULE_GAP - NEWS_VP) if i else first_top}px {indent}px {bottom}px;line-height:{LH_BODY};{"box-shadow:inset 0 1px 0 #E2E8F0;" if i else ""}">{h}</li>'
                  for i, h in enumerate(items_html))
    return f'<ul style="margin:0 0 8px;padding:0;list-style:none;font-size:{SMALL};">{lis}</ul>' if lis else ""


def rule_rows(rows):
    """C 카드 줄을 카드 없이 가로 구분선으로만 — 선 위아래 27, 좌우 여백 없음.
    rows 는 ccard 와 같은 튜플."""
    html = ccard(rows, pad=RULE_GAP - 1)
    html = html.replace(MULTI, f"display:block;margin:0 0 6px;font-size:{SMALL};line-height:{LH_CARD};border-bottom:1px solid #E2E8F0;", 1)   # 맨 위 선은 없음, 아래 끝만
    html = html.replace(f"padding:{RULE_GAP - 1 - VP}px 12px;", f"padding:{RULE_GAP - 1 - VP + 5}px 0 {RULE_GAP - 1 - VP}px;", 1)   # 첫 줄 위 여백 +5
    return html.replace(f"padding:{RULE_GAP - 1 - VP}px 12px;", f"padding:{RULE_GAP - 1 - VP}px 0;")


def sub_label(t, tip_text=None):
    """소제목 = 종목 페이지 묶음 제목(render_html.group_title)과 같은 모양 — 19/29 굵게 · 위 24 · 아래 10 · 점 없음 (2026-11-07 0절: 옛 19/24 · 점 · 29/6 은 홀짝 어긋남).
    tip_text 가 있으면 줄 오른쪽 끝 `읽는 법` ? 툴팁. 바깥 div 에 display 를 주지 않는다 — 테마가 서브탭을 만들 때 hidden 을 건다 (2026-10-13)."""
    t_html = f"<span>{paren(esc(t))}</span>" + (tips_right([("읽는 법", tip_text)]) if tip_text else "")
    return f'<div data-sub="1" style="position:relative;font-size:{SMALL};line-height:29px;color:#111;font-weight:700;margin:24px 0 10px;"><span style="display:flex;align-items:center;gap:7px;">{t_html}</span></div>'


BAR_LABEL = "16px"   # F 막대 라벨 — `오늘 15건 … 긍정 67% · 부정 20% · 중립 13%` 가 폰 한 줄에 들도록 (2026-10-12)


def bar_label(label, pcts, split="right"):
    """F 막대 위 라벨: split="right" — 왼쪽 `오늘 15건` · 비율은 오른쪽 정렬, 모자라면 비율이 다음 줄 오른쪽으로.
    split="break" — 라벨 다음 줄에 비율 (`애널리스트 61명` / `강매수 16% · 매수 79% …`)."""
    return f'<span style="display:block;font-size:{BAR_LABEL};line-height:{LH_CARD};color:#111;font-weight:700;margin:0 0 3px;">{esc(label)}</span>'   # 막대 위 라벨은 검정 굵게, 비율은 막대 아래


def bar_pcts(pcts):
    """막대 아래 비율 줄 `긍정 68% · 부정 16% …` (14px 안내 회색)."""
    return f'<span style="display:block;font-size:{BAR_LABEL};line-height:{LH_CARD};color:{NOTE};margin:0 0 10px;">{esc(pcts)}</span>'


def bar(label, segs, split="right"):
    """F 비율 막대: segs = [(이름, 개수, 배경, 글자)]."""
    total = sum(n for _, n, _, _ in segs)
    if not total:
        return ""
    pcts = " · ".join(f"{nm} {n / total * 100:.0f}%" for nm, n, _, _ in segs if n)
    body = "".join(f'<span style="display:block;width:{n / total * 100:.1f}%;background:{bg};color:{fg};font-size:{SMALL};font-weight:700;'
                   f'text-align:center;line-height:24px;overflow:hidden;white-space:nowrap;">{f"{n / total * 100:.0f}%" if n / total >= 0.08 else ""}</span>' for _, n, bg, fg in segs if n)
    return (bar_label(label, pcts, split) +
            f'<span style="display:flex;width:100%;height:24px;border-radius:6px;overflow:hidden;background:#F1F5F9;margin:0 0 3px;">{body}</span>' + bar_pcts(pcts))


def hbar(value, max_value, color, width="80px"):
    """가로 막대 하나 (섹터 등락 등) — 카드 값 칸 안에 작게. width 는 CSS 폭 (값 칸을 채우려면 calc(100% - n px))."""
    pct = 0 if not max_value else min(100, abs(value) / max_value * 100)
    return (f'<span style="display:inline-block;vertical-align:middle;width:{width};height:10px;background:#F1F5F9;border-radius:3px;overflow:hidden;margin-right:8px;">'
            f'<span style="display:block;height:100%;width:{pct:.0f}%;background:{color};"></span></span>')


BAR_GAP = "14px"   # 가장 긴 이름과 막대 사이


def bar_widths(names, values):
    """막대 카드 한 묶음의 이름·값 목록 (HTML, 중복 제거). 칸마다 모두를 보이지 않게 겹쳐 두어 칸 폭 = 가장 넓은 글자 폭 (글꼴과 상관없이 정확).
    접힌 부분까지 같은 목록을 써서 막대 길이가 모두 같다."""
    return list(dict.fromkeys(names)), list(dict.fromkeys(values))


def _sized(html, others, align="left"):
    """html 을 칸에 두되, 칸 폭은 others 가운데 가장 넓은 것 — 같은 칸에 보이지 않게 겹침 (CSS grid 한 칸)."""
    ghost = "".join(f'<span aria-hidden="true" style="grid-area:1/1;visibility:hidden;">{o}</span>' for o in others if o != html)
    return f'<span style="display:grid;flex:none;text-align:{align};"><span style="grid-area:1/1;">{html}</span>{ghost}</span>'


def bar_row(name_html, frac, color, value_html, widths, sub="", first=False, sep=True, bar_h=10, val_px=None, pad=None, lh=None, name_w=700, bar_frac=1.0, val_gap=10, name_px=None, side=12):
    """막대 줄.
    이름 칸(고정 폭) · 14px · 막대(남은 폭) · 값 칸(고정 폭, 오른쪽 정렬). sub 는 줄 아래 전체 폭 14px 보조 줄.
    widths = bar_widths(...) 목록(줄마다 숨겨 겹쳐 폭을 맞춘다) 또는 (이름 px, 값 px) 숫자 — 줄이 수백 개인 카드(ETF 구성 503종목)는
    숨긴 글자가 줄 수의 제곱으로 불어나 숫자 폭을 쓴다(넘치면 이름 끝 말줄임, 2026-11-16).
    sep=False · bar_h · val_px · pad · lh = 구분선 없는 막대 카드.
    name_w = 이름 굵기(ETF 구성 = 400), bar_frac = 막대 칸 중 막대가 차지하는 몫 — 막대는 칸의 오른쪽(값 쪽)에 붙는다,
    val_gap = 막대 ~ 값 사이, name_px = 이름 글자 크기(숫자 폭일 때, ETF 구성 = 15), side = 줄 왼쪽 · 오른쪽 여백."""
    ln, lv = widths
    value_html = small_chg(value_html)   # 증감 18px
    pct = max(0.0, min(1.0, frac)) * 100
    sub_html = f'<span style="display:block;color:{SUB};font-weight:400;font-size:{TINY};line-height:{LH_TINY};white-space:normal;">{sub_line(sub)}</span>' if sub else ""
    if isinstance(ln, int):
        name_cell = f'<span style="flex:0 0 {ln}px;min-width:0;display:flex;align-items:center;overflow:hidden;text-overflow:ellipsis;font-weight:{name_w};color:#111;font-size:{f"{name_px}px" if name_px else NAME};">{paren(name_html)}</span>'
        val_cell = f'<span style="flex:0 0 {lv}px;margin-left:{val_gap}px;text-align:right;font-weight:700;{f"font-size:{val_px}px;" if val_px else ""}">{value_html}</span>'
    else:
        lv = [small_chg(x) for x in lv]
        name_cell = f'<span style="font-weight:700;color:#111;font-size:{NAME};display:flex;">{_sized(paren(name_html), [paren(x) for x in ln])}</span>'
        val_cell = f'<span style="margin-left:{val_gap}px;font-weight:700;{f"font-size:{val_px}px;" if val_px else ""}display:flex;">{_sized(value_html, lv, "right")}</span>'
    cell = f"flex:1 1 0;min-width:24px;margin-left:{BAR_GAP};"   # 막대 칸 = 이름 · 값 사이 남은 폭
    if bar_frac < 1:   # 막대는 칸의 뒤(값 쪽) 몫만 — 앞(이름 쪽)은 빈 칸
        track_open, track, track_close = f'<span style="{cell}display:flex;justify-content:flex-end;">', f"display:block;width:{bar_frac * 100:.0f}%;", "</span>"
    else:
        track_open, track, track_close = "", cell, ""
    return (f'<span style="display:block;padding:{SEP_GAP - VP - 1 if pad is None else pad}px {side}px;line-height:{lh or LH_CARD};{"" if first or not sep else MULTI_SEP}">'
            f'<span style="display:flex;align-items:center;white-space:nowrap;">{name_cell}'
            f'{track_open}<span style="{track}height:{bar_h}px;background:#F1F5F9;border-radius:3px;overflow:hidden;">'
            f'<span style="display:block;height:100%;width:{pct:.0f}%;background:{color};"></span></span>{track_close}'
            f'{val_cell}</span>{sub_html}</span> ')


def card_of(rows_html, attrs="", fold_at=None, noun=""):
    """미리 만든 줄(crow·bar_row)을 C 카드 하나로. fold_at 이 있으면 그 줄부터는 **같은 카드 안** 펼침 버튼 아래.
    줄은 첫 줄만 first=True 로 만든다 — 펼친 줄도 같은 카드의 이어지는 줄이라 구분선이 있다."""
    rows_html = list(rows_html)
    if fold_at is None or len(rows_html) <= fold_at:
        return f'<div data-cards="1" {attrs} style="margin:0 0 8px;"><span data-grid="2" style="{MULTI}">{"".join(rows_html)}</span></div>'
    return fold_card("".join(rows_html[:fold_at]), "".join(rows_html[fold_at:]), f"{noun} {len(rows_html) - fold_at}개 더 보기", attrs=attrs)


FOLD_IN_CARD = ("cursor:pointer;list-style:none;display:flex;justify-content:center;align-items:center;gap:6px;"
                f"padding:{10 - VP}px 12px;border-top:1px solid #E2E8F0;color:#111;font-size:{TINY};line-height:{LH_TINY};font-weight:700;")


def fold_card(shown_html, more_html, label, attrs="", box=None):
    """카드 안 펼침 — 보이는 줄 · (펼친 줄) · 맨 아래 카드 폭 버튼 줄 `○○ n개 더 보기 ⌄` / 펼치면 `접기 ⌃`.
    JS 없이도 details 로 열리고(버튼이 펼친 줄 위), 테마 JS(details[data-fold])가 펼친 줄을 버튼 위로 옮기고 글자를 `접기`로 바꾼다. data-acc: 홈 카드가 건너뛴다."""
    box = box or MULTI
    return (f'<div data-cards="1" {attrs} style="margin:0 0 8px;"><span style="{box}">'
            f'<span data-grid="2" style="display:block;">{shown_html}</span>'
            f'<details data-acc="1" data-fold="1" data-label="{esc(label)}"><summary style="{FOLD_IN_CARD}"><span>{esc(label)}</span> {ACC_CHEV}</summary>'
            f'<span data-grid="2" style="display:block;border-top:1px solid #E2E8F0;">{more_html}</span></details></span></div>')


def table(headers, rows, note_text=""):
    """표 — 카드로 못 푸는 통계 행렬에만. 16px, 칸은 어절 단위로만 줄바꿈, 좁은 화면은 표만 가로 스크롤."""
    th = "".join(f'<th style="border:1px solid #ddd;padding:6px 8px;background:#f5f5f5;text-align:left;white-space:nowrap;font-size:{TINY};line-height:{LH_TINY};color:{NOTE};font-weight:400;">{esc(h)}</th>' for h in headers)
    body = "".join("<tr>" + "".join(f'<td style="border:1px solid #ddd;padding:6px 8px;white-space:nowrap;">{c}</td>' for c in r) + "</tr>" for r in rows)
    return (f'<div style="overflow-x:auto;"><table style="border-collapse:collapse;width:100%;margin:0 0 8px;font-size:{SMALL};line-height:{LH_CARD};">'
            f"<tr>{th}</tr>{body}</table></div>") + (note(note_text) if note_text else "")


NEWS_TITLE_FS, NEWS_TITLE_LH = "17px", "31px"   # 뉴스 기사 제목 — 본문 19 보다 한 단계 작게 (P159)
NEWS_SUM = "display:block;color:#333;font-size:16px;line-height:26px;font-weight:400;margin-top:4px;word-break:keep-all;"   # 뉴스 요약 줄 = 홈 주요 뉴스 기사 소개(.news-sum)와 같게


def news_item(headline_html, url=None, detail="", subs=(), labels="", meta=(), link_attrs="", count_html=""):
    """공용 뉴스 카드 한 줄.
        헤드라인(굵게, 원문 링크) / 요약 한 줄(16px #333 = 홈 기사 소개, 없으면 생략) / 보조 줄들(subs) / [라벨] [라벨]  회색 메타(시각 · 매체)
    headline_html = 이스케이프한 헤드라인(명사형). detail = 요약 글(이스케이프 전 — 뉴스 문체로 바꾼다). labels = 알약 HTML 묶음. meta = 글자 목록.
    link_attrs = a 태그에 더할 속성(title · data-trhelp 등). 헤드라인 · 요약은 합니다체로 바꾸지 않는다(keep_tone)."""
    head = (f'<a href="{esc(url)}" target="_blank" rel="noopener"{link_attrs} style="color:#111;font-weight:700;text-decoration:none;font-size:{NEWS_TITLE_FS};line-height:{NEWS_TITLE_LH};display:block;">{headline_html}</a>'
            if url else f'<span style="color:#111;font-weight:700;font-size:{NEWS_TITLE_FS};line-height:{NEWS_TITLE_LH};display:block;">{headline_html}</span>')   # 제목 줄 = 블록 — 바깥 행간 34 가 끼어 위 여백만 3px 더 컸다   # 기사 제목 19 → 17 · 행간 34 → 30, 굵게 유지
    out = keep_tone(head)
    if detail:
        out += keep_tone(f'<span style="{NEWS_SUM}">{speaker_html(detail, tail=False)}</span>')   # 목록 줄은 발언자 없이 — 발언자는 팝업에서만 (P353 → P364)
    out += "".join(subs)
    meta = [m for m in meta if m]
    meta_html = f'<span style="color:{SUB};font-size:{TINY};line-height:{LH_TINY};">{esc(" · ".join(meta))}</span>' if meta else ""
    if count_html:   # 곳 수 막대가 있으면 라벨 줄 다음 줄에 `■■■□ 7곳 / 10곳  시각 · 매체`
        return (out + f'<span style="display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:8px 0 0;line-height:1;">{pill_row(labels)}</span>'
                + f'<span style="display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:8px 0 1px;line-height:1;">{count_html}{meta_html}</span>')
    return (out + f'<span style="display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:8px 0 1px;line-height:1;">'   # 아래 +1 — 구분선 ~ 제목 26 · 메타 ~ 구분선 26 (P187)
            + pill_row(labels)   # 라벨끼리 2px (PILL_PAIR_GAP)
            + meta_html + "</span>")


PC_CHEV_BOX = ('<span style="display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;margin-left:6px;border:1px solid #E2E8F0;'
               'border-radius:6px;background:#fff;color:#111;box-sizing:border-box;"><svg class="pc-chev" viewBox="0 0 16 16" width="12" height="12" aria-hidden="true" '
               'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="transition:transform .15s;"><path d="M4 6l4 4 4-4"/></svg></span>')


def credit_fold(items_html, indent_px=0):
    """사진 출처 — 접힌 채로 오른쪽 정렬 `사진 출처 [⌄]`, 누르면 아래에 출처 목록.
    화살표 = 블로그 공통 푸터(.footer-more)와 같은 20px 외곽선 상자 · 12px 화살표, 펼치면 뒤집힌다."""
    return ('<style>details[data-photo-credit][open] .pc-chev{transform:rotate(180deg);}details[data-photo-credit]>summary::-webkit-details-marker{display:none;}</style>'
            f'<details data-photo-credit="1" style="margin:4px 0 8px;padding:0 {indent_px}px;">'
            f'<summary style="list-style:none;cursor:pointer;display:flex;justify-content:flex-end;align-items:center;font-size:12px;line-height:20px;color:{NOTE};">사진 출처{PC_CHEV_BOX}</summary>'
            f'<p style="margin:6px 0 0;font-size:12px;line-height:18px;color:{NOTE};word-break:keep-all;">위키미디어 공용 : {items_html}</p></details>')


def footer(data_line, disclaimer_line, indent=True):
    """출처 · 면책 줄. indent=False: 들여쓰기 없이 위 목록과 같은 왼쪽 선."""
    return (f'<div data-footer="1" style="margin-top:3px;padding-top:2px;border-top:1px solid #f3f3f3;font-size:{TINY};line-height:{LH_TINY};color:{NOTE};{GUIDE_IND if indent else ""}">'
            f"{INFO_ICON}{data_line}<br>{INFO_ICON}{disclaimer_line}</div>")


# ── 종목 링크 ──
# 상세 페이지 목록 = 홈 종목 카드가 쓰는 gh-pages stocks.json 의 page 플래그 (stock-radar/home_feed.py · publish_pages 의 pages_live.json).
# 없는 페이지로는 링크하지 않는다. 목록을 못 읽으면 링크 없이(안전).
STOCK_LINK = "#7C3AED"   # 옛 기사 속 종목 링크 색 — 문장 속 종목은 이제 STOCK_LINK_STYLE
# 문장 속 종목 이름 = 검은 굵게 + 아주 연한 회색 점선(점 2px · 간격 5px · 글자 아래 2px). 보라는 색 강조와 겹쳐 쓰지 않는다 (2026-11-27 확정, 목업 `문장 속 종목 이름 링크`)
STOCK_LINK_STYLE = ("color:#111;font-weight:700;text-decoration:none;padding-bottom:2px;"
                    "background-image:linear-gradient(90deg,#D1D5DB 2px,transparent 2px);background-size:7px 1.5px;"
                    "background-repeat:repeat-x;background-position:0 100%;")
STOCK_BLOG = "https://www.newfact.app"
_STOCKS_URL = "https://raw.githubusercontent.com/red6keep-droid/alphascope/gh-pages/stocks.json"
_stock_pages = None


def stock_pages():
    """{티커: 상세 페이지 주소} — 페이지가 발행된 종목만. 환경변수 STOCK_PAGES_JSON(파일)이 있으면 그것, 없으면 gh-pages 의 stocks.json."""
    global _stock_pages
    if _stock_pages is not None:
        return _stock_pages
    data = None
    try:
        path = os.environ.get("STOCK_PAGES_JSON")
        if path and os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        else:
            import urllib.request
            with urllib.request.urlopen(urllib.request.Request(_STOCKS_URL, headers={"User-Agent": "alphascope"}), timeout=15) as r:
                data = json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"[design_kit] 종목 페이지 목록 없음 — 링크 없이: {str(e)[:80]}")
    _stock_pages = {x["s"]: f'{STOCK_BLOG}/p/{x["slug"]}.html' for x in ((data or {}).get("stocks") or []) if x.get("page") and x.get("slug")}
    return _stock_pages


def stock_href(sym):
    """종목 → 상세 페이지 주소. 우리 종목(정식 · 간단 전부)이면 주소, 아니면 None — stock_url 과 같다."""
    return stock_url(sym)


_NAMES_URL = "https://alpha-scope.pages.dev/names.json"   # 정식 · 간단 종목 전부의 이름 · 코드 · 주소 — quick-data 가 매일 올린다(site-search/build_names.py)
_names_pages = None
_names_label = {}   # {열쇠: 한글 이름} — 이름표의 n


def names_label(sym):
    """이름표(names.json)의 종목 이름 — 없으면 None."""
    names_pages()
    return _names_label.get(_sym_key(sym))


def names_keys():
    """이름표에 있는 모든 종목 열쇠(미국 티커 · 한국 6자리)."""
    return set(names_pages())


def _sym_key(sym):
    """주소표 열쇠 — 한국 005930.KS → 005930, 미국은 티커 그대로(BRK-B 의 `-` 는 남긴다)."""
    s = str(sym or "").strip().upper()
    return s.rsplit(".", 1)[0] if s.endswith((".KS", ".KQ")) else s


def names_pages():
    """{열쇠: 주소} — names.json 의 모든 종목. 환경변수 NAMES_JSON(파일)이 있으면 그것. 못 읽으면 {}(→ stock_url 이 옛 순서로)."""
    global _names_pages
    if _names_pages is None:
        _names_pages = {}
        try:
            path = os.environ.get("NAMES_JSON")
            if path and os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
            else:
                import urllib.request
                with urllib.request.urlopen(urllib.request.Request(_NAMES_URL, headers={"User-Agent": "alphascope"}), timeout=15) as r:
                    data = json.loads(r.read().decode("utf-8"))
            for x in (data or {}).get("stocks") or []:
                u = x.get("u")
                if x.get("t") and isinstance(u, str) and u.startswith(STOCK_BLOG + "/p/"):
                    _names_pages[str(x["t"]).upper()] = u
                    if x.get("n"):
                        _names_label[str(x["t"]).upper()] = x["n"]
        except Exception as e:  # noqa: BLE001
            print(f"[design_kit] 종목 이름표 없음 — 아는 주소만: {str(e)[:80]}")
    return _names_pages


def stock_url(sym):
    """종목 → 상세 페이지 주소 — 모든 화면이 이 함수 하나로 찾는다.
    순서: ① 미국 정식(stocks.json, 발행된 것) ② 이름표(names.json — 한국 정식 · 간단 전용 페이지 · 아직 발행 전이면 /p/stock.html?s=코드)
    ③ 간단 주소표(shells.json) ④ ETF 페이지(etf_universe 37개, 전부 발행). 우리 종목이 아니면(지수 · 목록 밖 회사) None — 링크 없이."""
    s = str(sym or "").strip().upper()
    if not s:
        return None
    return stock_pages().get(s) or names_pages().get(_sym_key(s)) or quick_href(s) or _etf_url(s)


_etf_pages = None


def _etf_url(sym):
    global _etf_pages
    if _etf_pages is None:
        try:
            import etf_universe as _E
            _etf_pages = {_sym_key(k): _E.page_url(k) for k in _E.BY_SYM}
        except Exception:  # noqa: BLE001 — 명단을 못 읽어도 종목 링크는 그대로
            _etf_pages = {}
    return _etf_pages.get(_sym_key(sym))


_QUICK_URL = "https://alpha-scope.pages.dev/shells.json"   # 간단 종목 전용 페이지 주소표 {UBER · 259960: 주소} — quick-data 가 발행 뒤 올린다
_quick_pages = None


def quick_href(sym):
    """간단 종목 전용 페이지 주소 — 발행된 쪽만(주소표에 있는 것). 환경변수 QUICK_SHELLS_JSON(파일)이 있으면 그것. 못 읽으면 None(링크 없이, 안전).
: 연관 종목 기록 표의 간단 종목 줄도 링크. 주소표는 그날 발행 뒤 올라가므로 새 쪽은 다음 실행부터 링크."""
    global _quick_pages
    if _quick_pages is None:
        _quick_pages = {}
        try:
            path = os.environ.get("QUICK_SHELLS_JSON")
            if path and os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    _quick_pages = json.load(f)
            else:
                import urllib.request
                with urllib.request.urlopen(urllib.request.Request(_QUICK_URL, headers={"User-Agent": "alphascope"}), timeout=15) as r:
                    _quick_pages = json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            print(f"[design_kit] 간단 종목 주소표 없음 — 링크 없이: {str(e)[:80]}")
    u = _quick_pages.get(str(sym or "").strip().upper().split(".")[0])
    return u if isinstance(u, str) and u.startswith(STOCK_BLOG + "/p/") else None


def stock_link(sym, text_html, color=True):
    """종목 글자 → 상세 페이지 링크. color=True: 문장 속 종목(검은 굵게 · 아주 연한 회색 점선 = STOCK_LINK_STYLE), False: 글자 색 그대로(카드 · 목록 줄).
    우리 종목이 아니면 text_html 그대로."""
    href = stock_href(sym)
    if not href:
        return text_html
    style = STOCK_LINK_STYLE if color else "color:inherit;text-decoration:none;"
    return f'<a href="{esc(href)}" data-stock="{esc(sym)}" style="{style}">{text_html}</a>'


NAME_LINK_NEVER = {"나스닥"}   # 종목 이름이지만 글에서는 거의 지수 뜻 — 링크하지 않는다
_NAME_JOSA = ("으로", "에서", "보다", "처럼", "까지", "부터", "이나", "이랑", "이며", "이었", "이다", "에는", "와의", "과의", "로는",
         "에게", "께서", "한테", "만큼", "마저", "조차", "이라", "라는", "이란", "였다", "였고", "이고", "에도", "와도", "과도", "지만", "는데",
         "다", "고", "던",
         "은", "는", "이", "가", "을", "를", "의", "도", "와", "과", "로", "에", "만", "나", "랑", "며", "였", "엔", "께")
_SKIP_TAGS = {"a", "script", "style", "title", "h1", "h2", "h3", "h4", "h5", "h6", "summary", "button", "svg", "textarea", "select", "option"}
_VOID_TAGS = {"br", "img", "input", "meta", "link", "hr", "source", "wbr", "col", "area", "base", "embed", "param", "track"}
_SKIP_ATTRS = ("data-row-link", "data-href", "data-goto", 'role="link"', "onclick", "data-sub", " hidden")   # 이미 눌러서 어딘가로 가는 줄 · 소제목 · 숨김 — 그 안에 링크를 두지 않는다
_TINTS = {"#d93025", "#1a73e8"}   # 증감 색 — 그 안의 이름은 색을 물려받는다
_HTML_TOKENS = re.compile(r"(<script\b.*?</script\s*>|<style\b.*?</style\s*>|<!--.*?-->|<[!/]?[a-zA-Z][^>]*>)", re.S | re.I)


def _name_end_ok(name, after):
    """이름 바로 뒤가 낱말의 이어짐이 아닌가 — 뒤가 한글이면 조사일 때만(`SK케미칼` 안의 `SK` X), 영문 · 숫자로 끝나면 영문 · 숫자가 아닐 때만."""
    if not after:
        return True
    if re.match(r"[가-힣]", after[0]):   # 조사를 차례로 떼고(최대 3개) 남은 첫 글자가 한글이 아니어야 — `SK이노베이션` 의 `이` 는 조사가 아니다
        rest = after
        for _ in range(3):
            j = next((x for x in _NAME_JOSA if rest.startswith(x)), None)
            if not j:
                break
            rest = rest[len(j):]
        return rest != after and not re.match(r"[가-힣]", rest[:1])
    if re.match(r"[가-힣]", name[-1]):
        return True
    return not re.match(r"[0-9A-Za-z&]", after[0])


def page_stock_names(data, extra=(), name_of=None):
    """페이지 데이터(종목 dict 등)에 나온 우리 종목 → {종목: [이름, …]} — link_names 의 재료.
    데이터 안 글자 값 · 키 가운데 종목 열쇠와 똑같은 것만(한 글자 티커는 extra 로만). name_of(sym) = 그 화면이 쓰는 이름, 모르면 None(티커로 대신 돌려주지 않는다)."""
    keys = names_keys()
    try:
        import etf_universe as _E
        keys |= {_sym_key(k) for k in _E.BY_SYM}
        etf_names = {_sym_key(k): v[1] for k, v in _E.BY_SYM.items()}
    except Exception:  # noqa: BLE001
        etf_names = {}
    found = set(x for x in extra if x)

    def walk(v, depth):
        if depth > 8:
            return
        if isinstance(v, str):
            if 2 <= len(v) <= 12 and v == v.upper() and _sym_key(v) in keys:   # 대문자 티커 · 숫자 코드만 — 소문자 `ma`(이동평균)가 마스터카드로 읽히지 않게
                found.add(v)
        elif isinstance(v, dict):
            for k, x in v.items():
                walk(k, depth + 1)
                walk(x, depth + 1)
        elif isinstance(v, (list, tuple, set)):
            for x in v:
                walk(x, depth + 1)
    walk(data, 0)
    out = {}
    for sym in found:
        names = [names_label(sym), etf_names.get(_sym_key(sym))]
        if name_of:
            try:
                names.append(name_of(sym))   # name_of 는 모르면 None — 티커로 대신 돌려주면 `정보기술(IT)` 이 가트너(IT)로 걸린다
            except Exception:  # noqa: BLE001
                pass
        names = [n for n in names if n]
        if names:
            out[sym] = names
    return out


def link_names(html_text, names_by_sym, own=None):
    """다 그린 HTML 의 글자 마디에서 종목 이름 → 상세 페이지 링크.
    names_by_sym = {종목: [이름, …]} — 그 페이지 데이터에 실제로 나온 종목만(사전 전체로 찾지 않는다 — `볼` · `블록` 같은 낱말 겹침).
    문장(<p> · 강조 카드 문장 줄) 안 = STOCK_LINK_STYLE(검은 굵게 · 연한 회색 점선, 증감 색 안이면 색은 물려받음),
    그 밖(그래프 이름 · 표 줄 · 칩) = 글자 색 그대로 링크. 링크 · 제목 · 접기 머리(summary) · 줄 전체 링크 · 스크립트 안은 건드리지 않는다.
    own = 이 페이지 종목(자기 이름은 링크 없음)."""
    own_key = _sym_key(own) if own else None
    pairs = []
    for sym, names in (names_by_sym or {}).items():
        if not sym or (own_key and _sym_key(sym) == own_key):
            continue
        href = stock_url(sym)
        if not href:
            continue
        for n in dict.fromkeys(names or []):
            if n and len(n) >= 2 and n not in NAME_LINK_NEVER:
                pairs.append((esc(n), sym, href))
    if not pairs:
        return html_text
    pairs.sort(key=lambda x: -len(x[0]))   # 긴 이름 먼저 — `SK하이닉스` 안의 `SK`
    by_name = {}
    for n, sym, href in pairs:
        by_name.setdefault(n, (sym, href))
    rx = re.compile(r"(?<![0-9A-Za-z가-힣&])(" + "|".join(re.escape(n) for n in by_name) + ")")

    def sub_text(text, sent, tinted):
        def one(m):
            if not _name_end_ok(html_mod.unescape(m.group(1)), html_mod.unescape(text[m.end():m.end() + 12])):
                return m.group(0)
            sym, href = by_name[m.group(1)]
            st = (STOCK_LINK_STYLE.replace("color:#111;", "color:inherit;") if tinted else STOCK_LINK_STYLE) if sent else "color:inherit;text-decoration:none;"
            return f'<a href="{esc(href)}" data-stock="{esc(sym)}" style="{st}">{m.group(1)}</a>'
        return rx.sub(one, text)

    out, stack = [], []   # stack = [(태그, 건너뜀, 문장, 색)]
    for part in _HTML_TOKENS.split(html_text):
        if not part:
            continue
        if part.startswith("<") and _HTML_TOKENS.fullmatch(part):
            out.append(part)
            if part[:7].lower() in ("<script", "<style>", "<style ") or part.startswith("<!--"):
                continue   # 스크립트 · 스타일 · 주석 = 통째로 지나간다(안의 `<` 비교식을 태그로 읽지 않게)
            m = re.match(r"<\s*(/)?\s*([a-zA-Z0-9]+)", part)
            if not m:
                continue
            tag = m.group(2).lower()
            if m.group(1):   # 닫는 태그 — 같은 이름까지 꺼낸다
                for i in range(len(stack) - 1, -1, -1):
                    if stack[i][0] == tag:
                        del stack[i:]
                        break
                continue
            if tag in _VOID_TAGS or part.rstrip().endswith("/>"):
                continue
            low = part.lower()
            cm = re.search(r"(?<![-\w])color\s*:\s*(#[0-9a-f]{3,6}|inherit)", low)
            stack.append((tag, tag in _SKIP_TAGS or any(k in low for k in _SKIP_ATTRS),
                          tag == "p" or "data-emph-sent" in low or 'data-seo-lead="1"' in low, cm.group(1) if cm else None))
            continue
        if any(x[1] for x in stack) or not part.strip():
            out.append(part)
            continue
        color = next((x[3] for x in reversed(stack) if x[3] and x[3] != "inherit"), None)
        out.append(sub_text(part, any(x[2] for x in stack), color in _TINTS))
    return "".join(out)


def link_page(html_text, data, own=None, extra=(), name_of=None, where=""):
    """다 그린 페이지 · 글 → 그 데이터(data)에 나온 우리 종목 이름만 링크(page_stock_names + link_names).
    실패하면 본문 그대로 — 링크 때문에 발행이 멈추지 않게."""
    try:
        return link_names(html_text, page_stock_names(data, extra, name_of), own=own)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::[link] {where or own or ''} 종목 이름 링크 실패: {e!r}")
        return html_text


def stock_row_link(row_html, sym):
    """카드 한 줄(crow 등) 전체를 그 종목 상세 페이지로 — 색은 그대로, 테마의 줄 링크([data-row-link] + data-href, 가이드라인 10-9)."""
    href = stock_href(sym)
    if not href or not row_html.lstrip().startswith("<span "):
        return row_html
    return row_html.replace("<span ", f'<span data-row-link="1" data-href="{esc(href)}" ', 1)


# ---------------------------------------------------------------- 막대 + 범례 (애널리스트 등급 · 뉴스 방향 공통)
# 엔비디아 리포트(render_html)에서 옮겨 왔다 — 데일리 · 한국 증시 리포트도 같은 막대를 쓰도록. 엔비디아 render_html 은 이 함수를 가리킨다.
BAR_PASTEL = {"positive": ("#F8C4BF", "#7F1D1D"), "negative": ("#BCD3F5", "#1E3A8A"),
              "uncertain": ("#FADDB0", "#7C2D12"), "neutral": ("#E2E8F0", "#475569")}
BAR_H, BAR_NUM, BAR_PAD = 24, "14px", 5   # 높이 27 → 24 · 안 숫자 16 → 14 보통 굵기 = 범례 숫자   # 막대 안 숫자 18 → 17   # 높이 26 → 30 · 막대 위아래 +5   # 막대 높이 24 → 26 (+10%, 정수) · 막대 안 숫자 19 → 18
LEGEND_CHIP = 9      # 범례 색 사각형 11 → 9px
LEGEND_INDENT = 10   # 범례 왼쪽 들여쓰기
BAR_GROUP_GAP = 24   # 뉴스 막대 묶음(오늘 · 최근 7일) 사이 보이는 여백
DIR_KO = {"positive": "긍정", "negative": "부정", "uncertain": "불확실", "neutral": "중립"}
DIR_UD = {"positive": "상승", "negative": "하락", "uncertain": "판단 유보", "neutral": "중립"}
DIR_FACT = {"positive": "상승팩트", "negative": "하락팩트", "uncertain": "판단 유보", "neutral": "중립"}   # `오늘의 Newfact`(날짜별 페이지 · 홈 카드) 방향 라벨 · 막대 범례   # 한국 뉴스 방향(수집기 direction = 가격에 주는 방향) — 날짜별 페이지 · 홈 · 한국 리포트 뉴스 탭. 인물 레이더 상자와 같은 꼴 (사용자 12-10)


def dir_box(d, names=None):
    """한국 뉴스 방향 라벨 = 인물 발언 레이더 상자(tech_signals.box 작은 꼴: ▲ 상승 · ▼ 하락 · — 중립), 분야 라벨(pill)과 같은 크기."""
    import tech_signals as TS
    kind = {"positive": "up", "negative": "down"}.get(d, "flat")
    return TS.box(kind, (names or DIR_UD).get(d, "중립"), esc, fit=True, small=True)
MICRO = "14px"


def legend_bar(title, segs):
    """막대 + 색 범례 — 제목(왼쪽, 검정 굵게) · 막대 · 막대 색과 같은 범례 칩.
    segs = [(이름, 개수, 배경, 글자)], 0건은 뺀다. 범례는 왼쪽에서 10px 들여쓴다."""
    segs = [x for x in segs if x[1]]
    total = sum(x[1] for x in segs)
    if not total:
        return ""
    head = f'<span style="display:block;font-size:{TINY};line-height:{LH_TINY};margin:0 0 3px;color:#111;font-weight:700;">{esc(title)}</span>' if title else ""   # 제목 없음 = 바깥 그래프 제목이 대신 (P194) · 제목 16 → 14 굵게 = 한 달 범위 막대의 작은 굵은 글씨
    body = "".join(f'<span style="display:block;width:{c / total * 100:.1f}%;background:{bg};color:{fg};font-size:{BAR_NUM};font-weight:700;'
                   f'text-align:center;line-height:{BAR_H}px;overflow:hidden;white-space:nowrap;">{f"{c / total * 100:.0f}%" if c / total >= 0.08 else ""}</span>' for _, c, bg, fg in segs)   # 막대 안 숫자 굵게 (P163 — P159 보통 굵기를 되돌림, 크기 14 · 높이 24 그대로)
    bar_html = f'<span style="display:flex;width:100%;height:{BAR_H}px;border-radius:6px;overflow:hidden;background:#F1F5F9;margin:{BAR_PAD}px 0 {3 + BAR_PAD}px;">{body}</span>'
    legend = "".join(f'<span style="display:inline-flex;align-items:center;gap:5px;margin:0 12px 0 0;white-space:nowrap;">'
                     f'<span style="display:inline-block;width:{LEGEND_CHIP}px;height:{LEGEND_CHIP}px;border-radius:2px;background:{bg};"></span>{nm} {c / total * 100:.0f}%</span>' for nm, c, bg, _ in segs)
    return head + bar_html + (f'<span style="display:block;box-sizing:border-box;padding-left:{LEGEND_INDENT}px;font-size:{MICRO};line-height:{LH_CARD};color:{NOTE};margin:0 0 5px;">{legend}</span>')   # 범례 아래 10 → 5


BARS_EMPTY_PAD = 12 - (SEP_GAP - 3 - 10)   # 오늘 0건 카드: 버튼 아래 보이는 여백 = 위 12 (카드 아래 안쪽 여백을 채운다)


def direction_bars(today, week, empty_text="", names=None, today_label="오늘", week_label="최근 7일", zero=False):
    """뉴스 방향 막대 두 개 (오늘 · 최근 7일) 를 흰 카드 하나에 — today · week = {positive · negative · uncertain · neutral: 건수}. 둘 다 0건이면 빈 문자열.
    zero=True 면 0건도 같은 카드 꼴로 남긴다 — `오늘 0건` 줄 + empty_text 한 줄(보유 종목 뉴스처럼 종목이 목록에 그대로 있어야 하는 곳)."""
    none = not sum((today or {}).values()) and not sum((week or {}).values())
    if none and not zero:
        return ""
    names = names or DIR_KO   # 한국 뉴스 = DIR_UD (상승 · 하락)
    bar = lambda label, c: legend_bar(f"{label} {sum(c.values())}건", [(names[d], c.get(d, 0), *BAR_PASTEL[d]) for d in ("positive", "negative", "uncertain", "neutral")])   # noqa: E731
    # 두 막대 묶음 사이 보이는 24px — 앞 묶음 비율 글자 → 다음 라벨 글자, 행간 반쪽 3 + 3 을 뺀 값
    gap = f'<span style="display:block;height:{BAR_GROUP_GAP - 5}px;"></span>' if sum((today or {}).values()) and sum((week or {}).values()) else ""   # 한쪽이 비면 그 막대 · 사이 여백 없이 (데일리 = 오늘만)
    box = f'<div data-cards="1" style="margin:0 0 8px;background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:{SEP_GAP - 3}px 12px {SEP_GAP - 3 - 10}px;">'   # 두 막대를 카드 하나에
    if none:   # 0건 = 막대 없이 `오늘 0건` 줄 + 한 줄 — 펼칠 최근 7일이 없어 접기 버튼도 없다
        head = f'<span style="display:block;font-size:{TINY};line-height:{LH_TINY};margin:0 0 3px;color:#111;font-weight:700;">{esc(today_label)} 0건</span>'
        note = f'<span style="display:block;margin:4px 0 0;font-size:{TINY};line-height:{LH_TINY};color:{NOTE};">{esc(empty_text)}</span>' if empty_text else ""
        return (box.replace(f"padding:{SEP_GAP - 3}px 12px", "padding:12px 12px", 1)
                + head + note + f'<span style="display:block;height:{BARS_EMPTY_PAD}px;"></span></div>')
    if sum((week or {}).values()):   # 오늘이 0건이어도 같은 꼴 — `오늘 0건` + 안내 한 줄, 펼치면 최근 7일
        # 처음엔 `오늘` 막대만 — 제목 줄 오른쪽 작은 접기 버튼(공식 화살표, 같은 크기)을 누르면 `최근 7일` 막대가 펼쳐진다
        n_today = sum((today or {}).values())
        title = f"{today_label} {n_today}건"
        plain = f'<span style="display:block;font-size:{TINY};line-height:{LH_TINY};margin:0 0 3px;color:#111;font-weight:700;">{esc(title)}</span>'
        # 오늘 0건 = 제목 줄(`오늘 0건` · 최근 7일 버튼)만 — `오늘은 새 뉴스가 없습니다` 는 아래 목록 자리가 이미 말한다. 아래 여백 = 위 12 (BARS_EMPTY_PAD)
        # empty_text = 오늘 0건일 때 막대 자리에 쓰는 한 줄
        empty = (f'<span style="display:block;margin:4px 0 0;font-size:{TINY};line-height:{LH_TINY};color:{NOTE};">{esc(empty_text)}</span>' if empty_text else "")
        t = bar(today_label, today) if n_today else plain + empty + f'<span style="display:block;height:{BARS_EMPTY_PAD}px;"></span>'
        gap = gap if n_today else ""
        # 제목 줄 높이 = 버튼 높이(31), 카드 위 안쪽 여백 = 오른쪽 여백 12 — 버튼 위 · 오른쪽 간격이 같다
        # 버튼 왼쪽 `최근 7일` 글자 = 분야 탭 비활성 글자(14px · #4B5563 · 보통 굵기), 글자 · 버튼 한 덩어리를 눌러도 펼침 (P363)
        head = (f'<span style="display:flex;justify-content:space-between;align-items:center;height:{FOLD_BOX}px;margin:0;">'
                f'<span style="font-size:{TINY};line-height:{LH_TINY};color:#111;font-weight:700;">{esc(title)}</span>'
                f'<span style="display:inline-flex;align-items:center;"><span style="font-size:{TINY};line-height:{LH_TINY};color:#333;font-weight:400;">최근 7일</span>{fold_btn()}</span></span>')
        t = t.replace(plain, head, 1)
        box = box.replace(f"padding:{SEP_GAP - 3}px 12px", "padding:12px 12px", 1)
        return (box + f'<details data-acc="1" data-bars="1"><summary style="list-style:none;cursor:pointer;display:block;" aria-label="최근 7일 막대 보기">{t}</summary>'
                f'{gap}{bar(week_label, week)}</details></div>')
    return box + f'{bar(today_label, today or {})}{gap}{bar(week_label, week or {})}</div>'


def kst_close_day(day, market):
    """시장 종가일 → 독자가 보는 한국 날짜 `11월 14일`.
    미국 장은 한국 시간 다음 날 새벽(5 · 6시)에 끝나므로 미국 = 종가일 + 1일."""
    import datetime as _dt
    d = _dt.date.fromisoformat(str(day)[:10]) + _dt.timedelta(days=1 if market == "US" else 0)
    return f"{d.month}월 {d.day}일"


def price_stamp(day, market, late=False):
    """가격 페이지(종목 · ETF · 간단 정보 · 목록 · 증시 리포트) 맨 위 안내 상자 — 실시간 가격이 아니라 종가로 만든 리포트라는 것.
    한국 = `11월 13일 종가 기준 · … (오후 4시 30분 무렵)`, 미국 = `11월 14일 새벽 마감 기준 · … (아침 8시 무렵)` — 날짜 · 시각 모두 한국 시간."""
    if market == "US":
        return report_stamp(kst_close_day(day, "US"), "아침 8시 무렵", close="새벽 마감", late=late)   # 옛 7시 30분 — 미국 종목 페이지가 07:55~08:12 에 끝나
    return report_stamp(kst_close_day(day, "KR"), "오후 4시 30분 무렵", late=late)   # 옛 4시 10분 — 실제 게시가 16:17~16:29 라 약속을 지킬 수 있는 시각으로


LATE_STAMP = "오늘 자료가 늦어 지난 값을 보여 드립니다. 들어오는 대로 바뀝니다."   # 늦은 날 안내 상자 문구


def report_stamp(day_text, when_text, close="종가", late=False):
    """종목 페이지 제목 바로 아래 안내 — 어느 날 종가 기준인지 · 매 거래일 장 마감 뒤 발행된다는 것.
    연한 회색 박스 안 · 장중 차트 안내 문구는 뺐다. 제목 글자(검색어)는 건드리지 않고 본문 첫 줄에 둔다. 날짜는 `어제` 같은 상대어 대신 실제 날짜."""
    ico = ('<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" '
           'style="flex:none;margin-top:2px;"><circle cx="8" cy="8" r="6.2"/><path d="M8 4.5V8l2.4 1.6"/></svg>')
    if late:   # 늦은 날 = 노랑 상자 — 테두리 1 만큼 안쪽을 줄여 상자 높이는 평소와 같게
        ico_late = ico.replace("<svg ", '<svg color="#E8710A" ', 1)   # f-string 밖에서 — 3.10(test-daily-report · news · update · comment-reply)은 f-string 안 역슬래시를 못 읽는다 (2026-11-24 미국 증시 리포트 실패)
        return (f'<p data-report-stamp="1" data-stamp-late="1" style="display:flex;gap:6px;align-items:flex-start;margin:0 0 14px;padding:9px 11px;background:#FFF8E1;'
                f'border:1px solid #F9E6B5;border-radius:8px;font-size:13px;line-height:19px;color:#333;word-break:keep-all;">{ico_late}'
                f'<span>{day_text} {close} 기준 · {LATE_STAMP}</span></p>')
    return (f'<p data-report-stamp="1" style="display:flex;gap:6px;align-items:flex-start;margin:0 0 14px;padding:10px 12px;background:#F3F4F6;border-radius:8px;'
            f'font-size:13px;line-height:19px;color:#6B7280;word-break:keep-all;">{ico}'
            f'<span>{day_text} {close} 기준 · 매 거래일 장을 마감한 뒤 발행되는 리포트입니다. ({when_text})</span></p>')


_STAMP_RE = re.compile(r'<p data-report-stamp="1"(?![^>]*data-stamp-late).*?</p>', re.S)
_STAMP_DAY = re.compile(r"<span>(\d+월 \d+일) (종가|새벽 마감) 기준")


def mark_stamp_late(html, fresh_day_text):
    """이미 만든 화면의 안내 상자를 늦음 모양으로 — 상자 날짜가 오늘 다른 종목의 날짜(fresh_day_text, `11월 14일`)와 다를 때만.
    전날 조각을 그대로 다시 올릴 때 쓴다. 상자가 없거나 이미 늦음이거나 날짜가 같으면 그대로 돌려준다."""
    m = _STAMP_RE.search(html)
    d = _STAMP_DAY.search(m.group(0)) if m else None
    if not d or d.group(1) == fresh_day_text:
        return html
    return html[:m.start()] + report_stamp(d.group(1), "", close=d.group(2), late=True) + html[m.end():]


# 한국 휴장 표 — hypo_pages 가 dk.KR_HOLIDAYS 로 읽는다. 원본 = market_calendar 하나
import sys as _sys  # noqa: E402
if os.path.dirname(os.path.abspath(__file__)) not in _sys.path:   # 파일 경로로 불러도 옆 파일 market_calendar 를 찾게
    _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from market_calendar import KR_HOLIDAYS  # noqa: E402,F401


# 미국 정규장(뉴욕 평일 09:30~16:00, 단축일 13:00) 판정 — 미국 `실시간 가격은 네이버 증권에서 보기`(candle_chart.us_live, data-us-live="1")를 그 시간에만 보인다.
# 페이지는 하루 한 번 만들어지므로 보는 사람 브라우저에서 1분마다 다시 판정한다. 휴장일 · 단축일 = market_calendar 표(NYSE 공지, 해마다 그 파일에 더한다).
# 옛 쓰임 = TradingView `장중 차트 보기 (15분봉)` 접힘 줄(tv_chart_fold, 12-12 지움 — 사용자: TradingView 는 쓰지 않는다).
from market_calendar import US_HOLIDAYS, US_HALF_DAYS  # noqa: E402  휴장 · 단축 장 표 원본 = market_calendar 하나
US_LIVE_SCRIPT = ('<script>(function(){if(window.__usLive)return;window.__usLive=1;'
                  'function o(){var p={};try{new Intl.DateTimeFormat("en-US",{timeZone:"America/New_York",year:"numeric",month:"2-digit",day:"2-digit",'
                  'weekday:"short",hour:"2-digit",minute:"2-digit",hourCycle:"h23"}).formatToParts(new Date()).forEach(function(x){p[x.type]=x.value;});}catch(e){return false;}'
                  'var k=p.year+"-"+p.month+"-"+p.day;if(p.weekday=="Sat"||p.weekday=="Sun"||' + json.dumps(US_HOLIDAYS) + '.indexOf(k)>=0)return false;'
                  'var m=+p.hour*60+ +p.minute;return m>=570&&m<(' + json.dumps(US_HALF_DAYS) + '.indexOf(k)>=0?780:960);}'
                  'function u(){var on=o();document.querySelectorAll("[data-us-live=\'1\']").forEach(function(e){e.style.display=on?"flex":"none";});}'
                  'if(document.readyState=="loading")document.addEventListener("DOMContentLoaded",u);else u();setInterval(u,60000);})();</script>')


# ── 그래프 색 ──
CHART_UP, CHART_DN = "#ED8E87", "#82B1F0"   # ① 증감 값(부호가 뜻: 등락률 · 순매수 · 전달 대비 증감) — 오름 빨강 · 내림 파랑
CHART_MAIN = "#F59E0B"   # (옛 #F5B971). 5% 더(#E9960A)는 취소 ② 주인공 수준 값(부호 없는 크기: PER · 금리 · 환율 · 거래대금 · 비중) — 주황
CHART_CMP = "#CBD5E1"   # ③ 비교 대상 · ④ 기준선 — 회색 (선이면 점선)
LEAD_CARD_GAP = 24   # 증시 리포트 맨 위 요약 문단 아래 margin — 문단 글자 ~ 첫 카드 테두리 보이는 30 (Chrome 실측, 가이드라인 6절)
GAUGE_BLACK = "#505358"   # 가로 막대의 검정 칸(지금 칸) · 말풍선 — 목업 목록 버튼 색(#3D4045)을 10% 더 밝게. 점 테두리는 검정 그대로
CHART_CMP_LINE = "#94A3B8"   # 선 그래프의 비교선 · 기준선 — 막대 · 칸의 비교 회색(CHART_CMP)보다 진하게. trend_card · R.line_chart 가 CHART_CMP 를 받으면 이 색으로 바꿔 긋는다
CHART_SERIES = (CHART_MAIN, "#14B8A6", "#A78BFA")   #: 주황을 진하게 했으니 청록 · 보라도 같이 진하게 (옛 #5FBFAF · #BFA2E8). 5% 더는 취소   # ⑤ 여러 계열(외국인 · 기관 · 개인처럼 나란히) — 주황 · 청록 · 연보라. 회색 · 빨강 · 파랑과 헷갈리지 않게
CHART_MAIN_TEXT = "#D97706"   # 주황 글자(최신 가로축 이름 등) — 선 · 면 주황보다 한 단계 진하게, 흰 바탕에서 읽히게


def tone_text(col):
    """그래프 색을 글자에 쓸 때 — 주황만 진한 글자 주황으로 바꾼다."""
    return CHART_MAIN_TEXT if str(col).upper() == CHART_MAIN else col


TREND_H = 150   # 선 그래프 그림 높이 (막대 그래프 CHART_H 와 같게)


def _trend_ticks(lo, hi, n=4):
    if hi <= lo:
        lo, hi = lo - 1, hi + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if raw <= m * mag)
    t, out = math.floor(lo / step) * step, []
    while t <= hi + step * 0.999:
        out.append(round(t, 10))
        t += step
    if out[-1] < hi:
        out.append(round(out[-1] + step, 10))
    return out


# 선 그래프 말풍선 — 점 칸(rect[data-tcpop])을 누르면 그 점 위에 한 줄(넘치면 칸 안으로 당김) + 누른 날 세로 가이드선(#111 점선 2 · 3)
# + 가로축 날짜 칸 자리에 검은 날짜 꼬리표(data-d) — 봉차트(candle_chart.js) 십자선과 같은 꼴. 다른 곳을 누르면 셋 다 닫힘. 페이지에 한 번만 건다
TC_POP_JS = ("<script>(function(){if(window.__tcpop)return;window.__tcpop=1;var S=[];function hide(){S.forEach(function(b){b.remove();});S=[];}"
             "function mk(box,css,txt){var b=document.createElement('span');b.style.cssText='position:absolute;pointer-events:none;'+css;if(txt)b.textContent=txt;box.appendChild(b);S.push(b);return b;}"
             "document.addEventListener('click',function(e){var r=e.target.closest&&e.target.closest('[data-tcpop]');hide();if(!r)return;"
             "var box=r.ownerSVGElement.parentNode,W=box.offsetWidth,x=+r.getAttribute('data-x'),y=+r.getAttribute('data-y'),h=+r.getAttribute('data-h'),d=r.getAttribute('data-d');"
             "mk(box,'z-index:3;top:0;height:'+h+'px;left:'+(Math.round(x)-0.5)+'px;width:1px;background:repeating-linear-gradient(#111 0 2px,transparent 2px 5px);');"
             "if(d){var t=mk(box,'z-index:4;top:'+(h+4)+'px;height:22px;line-height:22px;padding:0 7px;background:#111;color:#fff;font-size:12px;white-space:nowrap;',d);t.style.left=Math.max(0,Math.min(W-t.offsetWidth,x-t.offsetWidth/2))+'px';}"
             "var B=mk(box,'z-index:5;box-sizing:border-box;line-height:24px;padding:5px 13px;border:1px solid #E2E8F0;border-radius:8px;background:#fff;box-shadow:0 2px 8px rgba(0,0,0,.10);color:#111;font-size:14px;white-space:nowrap;');"
             # 값(± %)만 굵게 + 증감 색(오름 빨강 · 내림 파랑 · 0 검정), 이름은 보통 굵기
             "r.getAttribute('data-tcpop').split(/([+\u2212-]?\\d[\\d,.]*%p?)/).forEach(function(p,i){if(!p)return;var e=document.createElement(i%2?'b':'span');e.textContent=p;if(i%2)e.style.color=/^\\+/.test(p)?'{UP}':/^[\u2212-]/.test(p)?'{DOWN}':'#111';B.appendChild(e);});"
             "var w=B.offsetWidth,bh=B.offsetHeight;B.style.left=Math.max(0,Math.min(W-w,x-w/2))+'px';B.style.top=(y-bh-10<0?y+12:y-bh-10)+'px';});})();</script>").replace('{UP}', UP).replace('{DOWN}', DOWN)


# fit 그래프 — 그림(data-w0)이 카드보다 좁으면 카드 폭으로 넓혀 점 간격을 다시 잰다. 끝 점 오른쪽 숫자 칸(pad)은 그대로.
# 숨은 칸(스위치로 고르기 전)은 폭이 0 이라 건너뛰고, 누를 때마다 다시 잰다. 넓은 그림은 손대지 않음(넘겨 보기 그대로)
TC_FIT_JS = ("<script>(function(){if(window.__tcfit)return;window.__tcfit=1;"
             "function fit(){[].forEach.call(document.querySelectorAll('svg[data-fit]'),function(s){var sc=s.closest('[data-lscroll]'),av=sc?sc.clientWidth:0;if(!av)return;"
             "var n=+s.getAttribute('data-n'),st=+s.getAttribute('data-st'),W0=+s.getAttribute('data-w0'),pad=W0-n*st,W=Math.max(W0,av),S=(W-pad)/n;"
             "function X(i){return (S/2+i*S).toFixed(1);}"
             "s.setAttribute('width',W);var vb=s.getAttribute('viewBox').split(' ');vb[2]=W;s.setAttribute('viewBox',vb.join(' '));"
             "[].forEach.call(s.querySelectorAll('[data-xi]'),function(e){var i=+e.getAttribute('data-xi'),x=+X(i)+(+e.getAttribute('data-dx')||0);"
             "if(e.tagName==='circle')e.setAttribute('cx',x.toFixed(1));else if(e.tagName==='rect'){e.setAttribute('x',(x-S/2).toFixed(1));e.setAttribute('width',S.toFixed(1));e.setAttribute('data-x',x.toFixed(1));}else e.setAttribute('x',x.toFixed(1));});"
             "[].forEach.call(s.querySelectorAll('line[data-gl]'),function(l){l.setAttribute('x2',W);});"
             "[].forEach.call(s.querySelectorAll('path[data-flat]'),function(p){p.setAttribute('d','M0,'+p.getAttribute('data-flat')+'H'+W);});"
             "[].forEach.call(s.querySelectorAll('path[data-p]'),function(p){var q=p.getAttribute('data-p').split(';').map(function(a){return a.split(',');}),stp=p.getAttribute('data-k')==='step',d='M'+X(+q[0][0])+','+q[0][1];"
             "for(var k=1;k<q.length;k++)d+=stp?'H'+X(+q[k][0])+'V'+q[k][1]:'L'+X(+q[k][0])+','+q[k][1];p.setAttribute('d',d);});});}"
             "window.addEventListener('load',fit);window.addEventListener('resize',fit);document.addEventListener('click',function(){setTimeout(fit,0);});"
             "if(document.readyState!=='loading')setTimeout(fit,0);else document.addEventListener('DOMContentLoaded',fit);})();</script>")


def trend_card(title, labels, series, fmt, legend_note="", height=TREND_H, bare=False, ends_only=False, end_right=True, small_end=False, legend_plain=False, scroll_px=0, point_ticks=False, dots_all=False, step=46, label_last=None, pops=None, pop_dates=None, end_updown=False, fit=False, marks=(), marks_below=(), emph=None, spans=(), mark_tone=None, vrange=None):   # point_ticks = 넘겨 보기에서 점(날 · 주)마다 연한 회색 세로 기준선   # 선 굵기 · 점선 · 끝 값 = 종목 페이지 line_chart 와 같게(2 · 1 · 6 5 · 13/17 · 점 3/2 · 최신 점 5/4 — 정수 px, 2026-11-07 0-5)
    """흐름을 보는 선 그래프 흰 카드.
    labels = 가로축 이름(오래된 것 → 최신, 최신 오른쪽 P164). series = [(이름, 값 목록(None 허용), 색, 모양)] 모양 = "solid" · "dash"(비교 대상 · 기준선) · "step" · "stepdash"(계단 점선 — 기준금리).
    첫 계열이 주인공. 점선 계열은 범례에서 `비교 대상 : 이름`.
    · 점이 24개 이하(월별 · 분기) = **점마다 동그라미 · 숫자 · 이름**, 한 칸 46px 로 넓게 그리고 넘치면 넘겨 보기(처음엔 최신 쪽) — 엔비디아 line_chart 와 같은 읽기 (M76: "해당 월에 동그라미 · 12개월이 다 보여야").
    · 그보다 많으면(60거래일 · 1년 일별) 카드 폭에 다 넣고 숫자는 끝 값만, 가로축은 달 바뀌는 자리만.
    · scroll_px = 촘촘한 선을 그 폭(px)으로 그리고 넘치면 넘겨 보기(처음엔 최신 쪽) — 2년 일별처럼 가로축 이름이 겹칠 때 (시장 상태판).
    · dots_all = 점이 24개를 넘어도 점 있는 선(한 칸 step px · 넘겨 보기) — 주별 6개월(26점) · 일별 3개월(63점, step 40) (2026-12-15 MY 자산 흐름).
      label_last = 숫자는 마지막 N 점에만(일별 = 최근 한 달 21점), 그 앞은 점만.
      pops = 점마다 말풍선 글(누르면 그 점 위에 뜸 · 다른 곳 누르면 닫힘). 말풍선 = 흰 바탕 · 외곽선 #E2E8F0 · 옅은 그림자 · 숫자 14 · 높이 26 · 모서리 8(봉차트 정보 창과 같은 꼴, 12-15).
      end_updown = 마지막 값 숫자를 증감 색으로(오름 빨강 · 내림 파랑 · 0 검정, 12-15 MY 자산 흐름).
      pop_dates = 점마다 날짜 글 — 누르면 세로 가이드선 + 가로축 자리에 검은 날짜 꼬리표(봉차트 십자선과 같은 꼴, 12-15).
      marks = 촘촘한 선에서 이 점 번호들에도 작은 점 + 값(12 보통 · 검정) — 위쪽 선은 점 위, 아래쪽 선은 점 아래 (12-19 MY 투자 분석 `1달 뒤 · 2달 뒤`). marks_below = marks 가운데 값을 늘 점 아래에 둘 번호(하락해 내려온 점 — 위에 두면 선과 겹침).
      emph = {이름: 색} — 촘촘한 선의 가로축 이름과 범례 이름 가운데 이 이름만 굵게 그 색으로(매수 빨강 · 손절 파랑 · 기준 가격 검정, 투자법 글).
      spans = [(시작 번호, 끝 번호, 색)] — 촘촘한 선의 주인공 선을 그 구간만 다른 색으로(매수 ~ 매도 보유 구간).
      mark_tone = {점 번호: 색} — 그 점(끝 점 포함)을 끝 점과 같은 크기(지름 14 · 테두리 4)의 그 색으로, 값도 13 굵게 그 색(주황 점은 값 검정).
      vrange = (아래, 위) — 세로축 범위를 값 대신 이것으로(0 ~ 100 처럼 끝이 정해진 지수).
      fit = 점이 적어 그림이 카드보다 좁으면 카드 폭에 꽉 차게 — 화면에 놓인 뒤 TC_FIT_JS 가 점 간격을 넓힌다(점 · 숫자 · 말풍선 · 날짜 함께). 넓으면 그대로 넘겨 보기 (12-16 MY 자산 흐름 월별)."""
    n = len(labels)
    tone = lambda nm: f"font-weight:700;color:{emph[nm]};" if emph and nm in emph else f"color:{NOTE};"   # noqa: E731
    vals = [v for _, xs, _, _ in series for v in xs if v is not None]
    if n < 2 or not vals:
        return ""
    ticks = _trend_ticks(*(vrange or (min(vals), max(vals))))
    t0, t1 = ticks[0], ticks[-1]
    sparse = (n <= 24 or dots_all) and not ends_only   # ends_only = 점이 적어도 카드 폭에 다 넣고 숫자는 계열마다 끝 값만
    top, bot = (26, 8) if sparse else (14, 6)
    H = height + (14 if sparse else 0)   # 그림 칸 = 130 — 촘촘한 선(150 − 20) · R.line_chart 와 같게 (2026-11-14 그래프 통일, 옛 12 = 128)
    y = lambda v: top + (t1 - v) / (t1 - t0) * (H - top - bot)   # noqa: E731
    tf = (lambda t: f"{t:,.0f}") if all(float(t).is_integer() for t in ticks) else (lambda t: fmt(t).lstrip("+"))   # 축 숫자엔 + 부호 없이 (M78)
    axis_w = int(max(text_px(tf(t), 12) for t in ticks) + 10)
    axis = "".join(f'<span style="position:absolute;right:0;top:{y(t) - 9:.0f}px;white-space:nowrap;font-size:12px;line-height:18px;color:{NOTE};">{esc(tf(t))}</span>' for t in ticks)
    dashed = lambda kind: False   # noqa: E731 — 점선 폐지: 비교 대상 · 기준선도 실선 1. kind "dash" 는 이제 '비교 대상' 뜻만
    cmp = lambda kind: kind in ("dash", "stepdash", "thin", "guide")   # noqa: E731 — guide = 기준선(끝 값 없음 · 범례 이름 그대로, 2026-11-15 증시 전망 비교 그래프) — 비교 대상인지(끝 값 · 점 없음 · 범례 `비교 대상 :`). thin = 얇은 실선 비교
    series = [(nm, xs, CHART_CMP_LINE if (cmp(kind) and col == CHART_CMP) else col, kind) for nm, xs, col, kind in series]   # 비교선 · 기준선 = 진한 회색(가이드라인 9절)

    def path_d(pts, X, kind):
        d = f"M{X(pts[0][0]):.1f},{y(pts[0][1]):.1f}"
        for (_, _), (i, v) in zip(pts, pts[1:]):
            d += f"H{X(i):.1f}V{y(v):.1f}" if kind in ("step", "stepdash") else f"L{X(i):.1f},{y(v):.1f}"
        return d

    hint = ""
    if sparse:
        # 마지막 날 값 = 점 오른쪽(점 ~ 숫자 8, 점과 같은 높이) — 선 그래프 규칙
        last_w = max([text_px(fmt(v), 13) for _, xs, _, kind in series if not cmp(kind) for v in xs[-1:] if v is not None] + [0])
        W = int(n * step + max(14, 5 + 8 + last_w - step / 2 + 14))   # 끝 점 숫자 ~ 세로축 숫자 사이 14px
        X = lambda i: step / 2 + i * step   # noqa: E731
        xi = (lambda i, dx=0: f' data-xi="{i}" data-dx="{dx}"') if fit else (lambda i, dx=0: "")   # noqa: E731 — fit: JS 가 점 번호로 다시 놓음
        g = "".join(f'<line{" data-gl" if fit else ""} x1="0" x2="{W}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="{GRID_LINE}" stroke-width="1"/>' for t in ticks)
        lines_, dots, labs = "", "", ""
        cols = {}
        for k, (nm, xs, col, kind) in reversed(list(enumerate(series))):
            pts = [(i, v) for i, v in enumerate(xs) if v is not None]
            if len(pts) < 2:
                continue
            dash = ' stroke-dasharray="6 5"' if dashed(kind) else ""
            flat = cmp(kind) and len({v for _, v in pts}) == 1   # 평평한 비교선 = 그림 끝(세로축 숫자 앞)까지
            d = f"M0,{y(pts[0][1]):.1f}H{W}" if flat else path_d(pts, X, kind)
            fa = "" if not fit else (f' data-flat="{y(pts[0][1]):.1f}"' if flat else f' data-p="{";".join(f"{i},{y(v):.1f}" for i, v in pts)}" data-k="{"step" if kind in ("step", "stepdash") else "line"}"')
            lines_ += f'<path{fa} d="{d}" fill="none" stroke="{col}" stroke-width="{2 if k == 0 or not cmp(kind) else 1}" stroke-linejoin="round" stroke-linecap="round"{dash}/>'
            if cmp(kind):
                continue
            for i, v in pts:
                last = i == n - 1
                dots += f'<circle{xi(i)} cx="{X(i):.1f}" cy="{y(v):.1f}" r="{5 if last else 3}" fill="#fff" stroke="{col}" stroke-width="{4 if last else 2}"/>'
                cols.setdefault(i, []).append((y(v), fmt(v), (UP if v > 0 else DOWN if v < 0 else "#111") if (last and end_updown) else col, k, last))
        for i, items in cols.items():   # 한 칸 안 숫자 — 위에서부터 15px 씩 겹치지 않게, 점 바로 위 (마지막 날은 점 오른쪽)
            used = []
            if i == n - 1:
                for yy, txt, col, k, last in sorted(items):
                    ly = yy + 4.5
                    while any(abs(ly - u) < 15 for u in used):
                        ly += 15
                    used.append(ly)
                    labs += (f'<text{xi(i, 13)} x="{X(i) + 5 + 8:.1f}" y="{ly:.1f}" text-anchor="start" font-size="13" font-weight="700" '
                             f'fill="{col if end_updown else "#111"}">{esc(txt)}</text>')   # 값 글자 = 검정(end_updown 이면 증감 색)
                continue
            if label_last and i < n - label_last:   # 숫자는 마지막 N 점에만 — 그 앞은 점과 말풍선만
                continue
            for yy, txt, col, k, last in sorted(items):
                ly = yy - 8
                while any(abs(ly - u) < 15 for u in used):
                    ly += 15
                used.append(ly)
                labs += (f'<text{xi(i)} x="{X(i):.1f}" y="{ly:.1f}" text-anchor="middle" font-size="{13 if last else 12}" font-weight="{700 if last else 400}" '
                         f'fill="#111">{esc(txt)}</text>')
        nl = max(len(lb.split("\n")) for lb in labels)   # 분기 이름 `25년` / `3분기` 두 줄
        c0 = series[0][2]   # 최신 가로축 이름 = 선 색 + 위 3px 점 — 가이드라인 9절 · R.line_chart 와 같게 (2026-11-14 그래프 통일, 옛 검정 · 점 없음)
        xl = "".join(f'<text{xi(i)} x="{X(i):.1f}" y="{H + 18 + 16 * j}" text-anchor="middle" font-size="12" fill="{tone_text(c0) if i == n - 1 else NOTE}">{esc(t)}</text>'
                     for i, lb in enumerate(labels) if lb for j, t in enumerate(lb.split("\n")))
        xl += f'<circle{xi(n - 1)} cx="{X(n - 1):.1f}" cy="{H + 1}" r="1.5" fill="{c0}"/>'
        SH = H + 10 + 16 * nl
        hits = ""
        if pops:   # 누르는 칸 = 점마다 세로 한 칸(투명) — 말풍선 자리 = 주인공 선 점 위
            ys = {i: y(v) for i, v in enumerate(series[0][1]) if v is not None}
            pd = [(' data-d="' + esc(t) + '"') if t else "" for t in (pop_dates or [""] * n)]   # 누른 날 날짜 꼬리표 글
            hits = "".join(f'<rect{xi(i)} data-tcpop="{esc(t)}" data-x="{X(i):.1f}" data-y="{ys.get(i, top):.1f}" data-h="{H}"{pd[i]} x="{X(i) - step / 2:.1f}" y="0" width="{step}" height="{H}" fill="transparent" style="cursor:pointer;"/>'
                           for i, t in enumerate(pops) if t)
        fa = f' data-fit="1" data-n="{n}" data-st="{step}" data-w0="{W}"' if fit else ""
        svg = f'<svg{fa} width="{W}" height="{SH}" viewBox="0 0 {W} {SH}" style="display:block;direction:ltr;">{g}{lines_}{dots}{labs}{xl}{hits}</svg>'
        scroll = (f'<span data-lscroll="1" style="display:block;overflow-x:auto;direction:rtl;scrollbar-width:none;-webkit-overflow-scrolling:touch;margin-right:{axis_w}px;">'
                  f'<span style="display:inline-block;vertical-align:top;direction:ltr;position:relative;">{svg}</span></span>'
                  + (TC_POP_JS if pops else "") + (TC_FIT_JS if fit else ""))   # 처음엔 오른쪽 끝(최신)
        shade = ('<span data-sh="l" aria-hidden="true" style="position:absolute;top:0;bottom:0;left:0;width:14px;pointer-events:none;transition:opacity .15s;'
                 'background:radial-gradient(farthest-side at 0 50%,rgba(15,23,42,.18),rgba(15,23,42,0));opacity:1;"></span>')
        plot = f'<span style="display:block;position:relative;">{scroll}{shade}{axis}</span>'
        hint = f'<span data-lhint="1" style="white-space:nowrap;margin-right:auto;">‹ {SCROLL_HINT}</span>'
    else:
        X = lambda i: i / (n - 1) * 1000   # noqa: E731
        P = lambda i: i / (n - 1) * 100   # noqa: E731
        grid = "".join(f'<line x1="0" x2="1000" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="{GRID_LINE}" stroke-width="1" vector-effect="non-scaling-stroke"/>' for t in ticks)
        paths, ends, flats = "", [], ""
        for k, (nm, xs, col, kind) in reversed(list(enumerate(series))):   # 주인공 선이 맨 위에
            pts = [(i, v) for i, v in enumerate(xs) if v is not None]
            if len(pts) < 2:
                continue
            if cmp(kind) and len({v for _, v in pts}) == 1 and not ends_only:   # 평평한 비교선(기준선 · 평균) = 눈금선처럼 끝까지
                flats += f'<span aria-hidden="true" style="position:absolute;left:0;right:{axis_w - 4 if end_right else axis_w + 10}px;top:{y(pts[0][1]) - 0.5:.1f}px;height:1px;background:{col};"></span>'
                continue
            dash = ' stroke-dasharray="6 5"' if dashed(kind) else ""
            parts = [(pts, col)]
            if k == 0 and spans:   # 구간마다 따로 긋는다 — 겹쳐 그리면 밑 색이 가장자리로 비친다
                cuts = sorted({pts[0][0], pts[-1][0], *(i for a, b, _ in spans for i in (a, b))})
                parts = [([q for q in pts if a <= q[0] <= b], next((c for s, e, c in spans if s <= a and b <= e), col)) for a, b in zip(cuts, cuts[1:])]
            for seg, c in parts:
                paths += (f'<path d="{path_d(seg, X, kind)}" fill="none" stroke="{c}" stroke-width="{2 if k == 0 or not cmp(kind) else 1}" stroke-linejoin="round" stroke-linecap="round"{dash} '
                          f'vector-effect="non-scaling-stroke"/>')
            if not cmp(kind) or (ends_only and kind != "guide"):   # ends_only = 비교 대상(점선)도 끝 값 (증시 전망 비교 그래프 S&P 500)
                ends.append((k, pts[-1][0], pts[-1][1], col))
        dots, labs, used = "", "", []
        mark_tone = mark_tone or {}
        ink = lambda i: "#111" if mark_tone.get(i, CHART_MAIN) == CHART_MAIN else mark_tone[i]   # noqa: E731
        if ends_only:   # 날마다 작은 동그라미 — 실선 계열만, 끝 점은 아래에서 크게. 점 = 6 · 테두리 2 (sparse 의 r 3 · 선 2 와 같은 크기)
            for k, (nm, xs, col, kind) in enumerate(series):
                if cmp(kind):
                    continue
                pts = [(i, v) for i, v in enumerate(xs) if v is not None]
                for i, v in pts[:-1]:
                    dots += (f'<span style="position:absolute;left:calc({P(i):.2f}% - 3px);top:{y(v) - 3:.1f}px;width:6px;height:6px;box-sizing:border-box;border-radius:50%;'
                             f'background:#fff;border:2px solid {col};"></span>')
        for i in marks:   # 중간 점 값 — 끝 값보다 한 단계 작게(12 보통), 선이 둘이면 위 선은 위 · 아래 선은 아래
            its = sorted((y(xs[i]), xs[i], col) for _, xs, col, kind in series if not cmp(kind) and i < len(xs) and xs[i] is not None)
            for j, (yy, v, col) in enumerate(its):
                if i in mark_tone:
                    dots += (f'<span style="position:absolute;left:calc({P(i):.2f}% - 7px);top:{yy - 7:.1f}px;width:14px;height:14px;box-sizing:border-box;border-radius:50%;'
                             f'background:#fff;border:4px solid {mark_tone[i]};"></span>')
                    labs += (f'<span style="position:absolute;left:calc({P(i):.2f}% - 40px);width:80px;text-align:center;top:{yy - 26 if i not in marks_below else yy + 9:.1f}px;'
                             f'font-size:13px;line-height:17px;font-weight:700;white-space:nowrap;color:{ink(i)};">{esc(fmt(v))}</span>')
                    continue
                dots += (f'<span style="position:absolute;left:calc({P(i):.2f}% - 3px);top:{yy - 3:.1f}px;width:6px;height:6px;box-sizing:border-box;border-radius:50%;'
                         f'background:#fff;border:2px solid {col};"></span>')
                labs += (f'<span style="position:absolute;left:calc({P(i):.2f}% - 40px);width:80px;text-align:center;top:{yy - 22 if j == 0 and i not in marks_below else yy + 5:.1f}px;'
                         f'font-size:12px;line-height:17px;font-weight:400;white-space:nowrap;color:#111;">{esc(fmt(v))}</span>')
        end_w = max([text_px(fmt(e[2]), 13) for e in ends] + [0]) + 13 if end_right else 0   # 큰 끝 점 반지름 5 + 점 ~ 숫자 8   # 끝 점 오른쪽 숫자 칸 (점 ~ 숫자 8)
        for k, i, v, col in sorted(ends, key=lambda e: y(e[2])):   # 끝 값 숫자 — 위에서부터, 겹치면 아래로
            yy = y(v)
            ly = yy - (8.5 if end_right else 22)   # end_right = 점과 같은 높이, 점 오른쪽
            while any(abs(ly - u) < 17 for u in used):
                ly += 17
            used.append(ly)
            er, eb = (4, 2) if small_end else (7, 4)   # small_end = 옛 작은 끝 점(8 · 2) — 지그재그가 심한 1년 그래프(브렌트유)에서 큰 점이 선을 가린다
            dots += (f'<span style="position:absolute;left:calc({P(i):.2f}% - {er}px);top:{yy - er:.1f}px;width:{2 * er}px;height:{2 * er}px;box-sizing:border-box;border-radius:50%;'
                     f'background:#fff;border:{eb}px solid {mark_tone.get(i, col) if k == 0 else col};"></span>')   # 끝 점 = 점 있는 선 최신 점과 같은 크기(r 5 · 테두리 4)
            pos = f"left:calc({P(i):.2f}% + {9 if small_end else 13}px);" if end_right else f"right:calc({100 - P(i):.2f}% + 6px);"
            labs += (f'<span style="position:absolute;{pos}top:{ly:.1f}px;font-size:13px;line-height:17px;font-weight:700;white-space:nowrap;'
                     f'color:{ink(i) if k == 0 else "#111"};">{esc(fmt(v))}</span>')   # 값 글자 = 모두 검정(주인공 선의 mark_tone 만 그 색)
        xl = ""
        for i, lb in enumerate(labels):
            if not lb:
                continue
            tr = "translateX(0)" if P(i) < 6 else "translateX(-100%)" if P(i) > 94 else "translateX(-50%)"
            xl += f'<span style="position:absolute;left:{P(i):.2f}%;top:0;transform:{tr};white-space:nowrap;font-size:{TINY};line-height:20px;{tone(lb)}">{esc(lb)}</span>'
        long_grid = ""
        if end_right:   # 눈금선을 오른쪽 세로축 숫자 앞까지 — 끝 값 숫자 칸 아래로도 이어진다
            grid = ""
            long_grid = "".join(f'<span aria-hidden="true" style="position:absolute;left:0;right:{axis_w - 4}px;top:{y(t) - 0.5:.1f}px;height:1px;background:{GRID_LINE};"></span>' for t in ticks)
        if scroll_px:   # 넘겨 보기 — 세로축 숫자는 오른쪽에 고정, 그림만 가로로 넘긴다(시간 순서 막대 _col_frame_right 와 같은 틀)
            vg = ""
            if point_ticks:   # 점(날짜)마다 세로 기준선 — 가로 눈금선과 같은 연한 회색(GRID_LINE), 맨 위 ~ 맨 아래 눈금선
                vt, vb = y(ticks[-1]), y(ticks[0])
                vg = "".join(f'<span aria-hidden="true" style="position:absolute;left:calc({P(i):.2f}% - 0.5px);top:{vt:.1f}px;width:1px;height:{vb - vt:.1f}px;background:{GRID_LINE};"></span>'
                             for i in range(n))
            g2 ="".join(f'<span aria-hidden="true" style="position:absolute;left:0;right:0;top:{y(t) - 0.5:.1f}px;height:1px;background:{GRID_LINE};"></span>' for t in ticks)
            f2 = re.sub(r"right:\d+px;top:", "right:0;top:", flats)
            inner = (f'<span style="display:block;position:relative;box-sizing:border-box;width:{scroll_px}px;padding-right:{10 + end_w}px;">'
                     f'{g2}{f2}<span style="display:block;position:relative;height:{H}px;">{vg}'
                     f'<svg viewBox="0 0 1000 {H}" preserveAspectRatio="none" width="100%" height="{H}" aria-hidden="true" style="display:block;overflow:visible;">{paths}</svg>'
                     f'{dots}{labs}</span><span style="display:block;position:relative;height:26px;margin-top:2px;">{xl}</span></span>')
            scroll = (f'<span data-lscroll="1" style="display:block;overflow-x:auto;direction:rtl;scrollbar-width:none;-webkit-overflow-scrolling:touch;margin-right:{axis_w}px;">'
                      f'<span style="display:inline-block;vertical-align:top;direction:ltr;">{inner}</span></span>')
            shade = ('<span data-sh="l" aria-hidden="true" style="position:absolute;top:0;bottom:0;left:0;width:14px;pointer-events:none;transition:opacity .15s;'
                     'background:radial-gradient(farthest-side at 0 50%,rgba(15,23,42,.18),rgba(15,23,42,0));opacity:1;"></span>')
            plot = (f'<span style="display:block;position:relative;">{scroll}{shade}'
                    f'<span style="position:absolute;top:0;right:0;width:{axis_w}px;height:{H}px;">{axis}</span></span>')
            hint = f'<span data-lhint="1" style="white-space:nowrap;margin-right:auto;">‹ {SCROLL_HINT}</span>'
        else:
            plot = (f'<span style="display:block;position:relative;padding-right:{axis_w + 10 + end_w}px;">'   # 끝 점 ~ 세로축 숫자 10px (M76: 너무 붙었다) · end_right 면 숫자 칸만큼 더
                    f'{long_grid}{flats}<span style="display:block;position:relative;height:{H}px;">'
                    f'<svg viewBox="0 0 1000 {H}" preserveAspectRatio="none" width="100%" height="{H}" aria-hidden="true" style="display:block;overflow:visible;">{grid}{paths}</svg>'
                    f'{dots}{labs}</span>{axis}'
                    f'<span style="display:block;position:relative;height:26px;margin-top:2px;">{xl}</span></span>')
    chips = ""
    for k, (nm, _, col, kind) in enumerate(series):
        if legend_plain and k == 0:   # 기준선 두 개 선(증시 전망) — 주인공 선 = 그래프 제목과 같은 말이라 칩을 뺀다
            continue
        name = f"비교 대상 : {nm}" if cmp(kind) and not legend_plain and kind != "guide" else nm   # 기준선은 비교 대상이 아니라 기준 — `상승 기준` · `하락 기준` 그대로
        dot = "" if cmp(kind) or not sparse else f'<circle cx="9" cy="5" r="3" fill="#fff" stroke="{col}" stroke-width="2"/>'
        line = (f'<svg width="18" height="10" aria-hidden="true"><line x1="1" x2="17" y1="5" y2="5" stroke="{col}" stroke-width="{1 if cmp(kind) else 2}"'
                + (' stroke-dasharray="4 3"' if dashed(kind) else "") + f' stroke-linecap="round"/>{dot}</svg>')
        st = f' style="{tone(nm)}"' if emph and nm in emph else ""
        chips += f'<span style="display:inline-flex;align-items:center;gap:5px;white-space:nowrap;">{line}<span{st}>{esc(name)}</span></span>'   # 이름은 한 덩어리 — 숫자 앞 − 가 그린 줄(MINUS_BAR)로 바뀌어도 flex 칸 사이 5px 가 끼지 않게'
    if legend_note:
        chips += f'<span style="white-space:nowrap;">{esc(legend_note)}</span>'
    top_row = (f'<span data-chart-top="1" style="display:flex;flex-wrap:{"nowrap" if legend_plain else "wrap"};justify-content:space-between;align-items:center;column-gap:12px;font-size:{LEGEND_FS};line-height:{LH_CARD};color:{NOTE};'
               f'margin:{LEGEND_TOP}px 0 4px;padding-left:{LEGEND_LEFT}px;">{hint}'
               f'<span style="display:flex;flex-wrap:wrap;justify-content:flex-end;column-gap:12px;margin-left:auto;">{chips}</span></span>')   # `‹ 넘겨 보기` 왼쪽 · 범례 오른쪽 (P164)
    if bare:   # 흰 카드 없이 범례 + 그림만 — 다른 카드 안 그래프 덩어리에 넣을 때
        return top_row + plot
    head = f'{CHART_TITLE_M}{esc(title)}</span>' if title else ""
    return head + f'<span style="{MULTI}margin:0 {CHART_CARD_X}px;"><span style="display:block;padding:{CHART_CARD_PAD}px 12px 0;">{top_row}{plot}</span></span>'


def month_ticks(days, every=3):
    """일별 · 월별 날짜 목록 → 가로축 이름. 달이 바뀌는 첫 점에만 `25.11` (every 달마다 하나), 나머지는 빈 글자."""
    out, seen = [], 0
    prev = None
    for d in days:
        ym = d[:7]
        if ym != prev and prev is not None:
            seen += 1
            out.append(f"{ym[2:4]}.{int(ym[5:7])}" if seen % every == 0 else "")
        else:
            out.append("")
        prev = ym
    return out


# ── 강조(질문) 카드 공용 값 · 보조 함수 — 종목 페이지(nvda-report/render_html._state_card)가 기준, 데일리 · 한국 증시 리포트 질문 카드(daily-report/cards.question_card)도 같은 값을 쓴다
#
STATE_SENT_FS = "18px"   # 펼친 설명 문장 19 → 18 (P132), 행간 32
STATE_TITLE_W = 500   # 질문 굵기 700 → 500 (P131)
STATE_ANS_W = 500   # 답 굵기 700 → 500 (P205)
STATE_VAL_W = 600   # 근거 줄 오른쪽 값 굵기 700 → 600 (P260)
SENT_TOP = 14   # 펼친 문장 위 margin — 구분선 ~ 글자 보이는 20 (P284)
EMPH_WHITE_BD = "rgba(226,232,240,0.5)"   # 강조 카드 안 흰 카드 외곽선 = #E2E8F0 의 50% (P188)
_EMPH_WHITE_RE = re.compile(r"((?:margin:0 0 6px;|display:block;)background:#fff;)border:1px solid (?:#[0-9A-Fa-f]{6}|rgb\(226,232,240\));(border-radius:8px;)")
FOLD_HUE = {"#FEE6CA": "#F97316", "#D6E8FE": "#2563EB", "#E8E4FE": "#7C3AED"}   # 강조 카드 테두리 → 테마 색(주황 · 파랑 · 보라). 회색(중립)은 없음 = 검정
_PCT_SPAN = re.compile(r'<span style="color:(%s|%s);([^"]*)">([^<]*%%[^<]*)</span>' % (UP, DOWN))


def emph_white(html):
    """강조 카드(색 바탕) 안 흰 카드의 외곽선을 반투명(50%)으로 (P187 → P188). 흰 버튼(padding 으로 시작)과 바깥 흰 카드는 그대로."""
    return _EMPH_WHITE_RE.sub(rf"\1border:1px solid {EMPH_WHITE_BD};\2", html)


def emph_fold_btn(bg="#fff", bd="#E2E8F0", left=FOLD_LEFT + 8):
    """강조 카드 접기 버튼 — 화살표 = 검정에 카드 테마 색 20% (P187), 왼쪽 여백 12 (2026-10-14). 중립 · 흰 카드는 검정."""
    hue = FOLD_HUE.get(bd.upper())
    return fold_btn(bg, bd, mix("#111111", hue, 0.2) if hue else "#111").replace(f"margin-left:{FOLD_LEFT}px;", f"margin-left:{left}px;")


VIOLET = "#6D28D9"   # 중립 강조(증감 아닌 핵심 숫자 — 순위 · 몇 개 중 몇 개). 다가오는 일정 보라와 같은 값


def violet(html_text):
    """`23위` · `36번` 처럼 방향 없는 핵심 숫자 — 보라 굵게. 앞말(`63종목 중`)은 감싸지 않는다 (가이드라인 0-2 글자 강조 세 단계)."""
    return f'<span style="color:{VIOLET};font-weight:700;">{html_text}</span>'


def bold_pct(html):
    """강조 카드 문장 안 증감 색 `+1.5%` · `−0.5%p` 를 굵게 (P279)."""
    return _PCT_SPAN.sub(lambda m: f'<span style="color:{m.group(1)};font-weight:700;{m.group(2)}">{m.group(3)}</span>', html)


def news_when(iso):
    """뉴스 메타 시각 — 모든 리포트 같은 형식 `11.06 06:18`(KST 월.일 시각), 날짜만이면 `2026.10.17`.
    순서는 `시각 · 매체 · 방송 n곳`(가이드라인 0-6)."""
    import datetime as _dt
    iso = str(iso or "")
    if "T" in iso and iso[11:16] not in ("", "00:00"):
        try:
            t = _dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
            t = t if t.tzinfo else t.replace(tzinfo=_dt.timezone.utc)
            return t.astimezone(_dt.timezone(_dt.timedelta(hours=9))).strftime("%m.%d %H:%M")
        except ValueError:
            return ""
    return iso[:10].replace("-", ".") if iso else ""


# ── 뉴스 요약 팝업 ──
# 줄을 누르면 테마 JS(alphaflow-home.html 뉴스 팝업)가 [data-news-pop-body=id] 숨긴 div 를 화면 가운데 창에 띄운다. 두 줄 이상일 때만 (한 줄 팝업은 의미 없다, batch 9 ④).
# id 는 글 안에서 겹치지 않게 앞머리(prefix)를 붙인다 — 한 글에 목록이 여럿이어도 된다.

def news_pop_id(prefix, key):
    """prefix 와 key 의 md5 앞 10자리를 이어 팝업 id 를 만든다. 같은 key 는 같은 id."""
    import hashlib
    return f"{prefix}-{hashlib.md5(str(key).encode('utf-8')).hexdigest()[:10]}"


POP_LH, POP_ITEM_GAP = 28, 11   # 팝업 요약 줄 행간 · 항목 여백 (P359)
# 팝업 간격 = 이슈 날짜 팝업(이란 전쟁 뉴스) 기준:
#   내용 시작 = 제목 아래 구분선 ~ 첫 줄 26(테마 위 안쪽 여백 12 + 14) · 글머리 줄 사이 21(11 + 10) · 소제목 ~ 첫 줄 11 · 들여쓰기 7
POP_FIRST_GAP, POP_LINE_GAP, POP_LI_PAD = 14, POP_ITEM_GAP + 10, 7


def pop_li_margin(i):
    """i 번째(0부터) 글머리 줄 바깥 여백 — 첫 줄 위 14, 둘째 줄부터 위 21 · 아래 11 (위아래 여백이 겹쳐 줄 사이 21)."""
    return f"{POP_FIRST_GAP if i == 0 else POP_LINE_GAP}px 0 {POP_ITEM_GAP}px"


def _link_src(source, kind):
    if not source:
        return ""
    return f" ({esc(source)}" + (" · 영어" if kind == "기사" else "") + ")"


def _pop_line(ln):
    """팝업 글머리 줄 — 글자면 발언자 접두를 뒤로(speaker_html), (글, 출처) 짝이면 출처를 발언자와 같은 작은 회색 `- 출처` 로 (: 사실 줄 끝 `(정부 발표)` · `(공시)` 도 이 꼴)."""
    if isinstance(ln, (tuple, list)):
        text, by = ln
        return esc(text) + (f' <span style="color:{SUB};font-size:{TINY};white-space:nowrap;">- {esc(by)}</span>' if by else "")
    return speaker_html(ln, headline_style=False)


def news_pop_body(pid, title, lines, when="", source="", kind="방송", url=None, n_channels=0, related=()):
    """팝업 글 = 요약 줄 → 관련 종목(있으면) → 작은 원문 링크. 머리 줄(시각 · 매체)과 `같은 뉴스` 칸은 없다.
    when · n_channels 는 옛 호출 호환용 — 쓰지 않는다. related = [(이름, 등락%)]."""
    # 줄 안 행간 35 → 28 (20%), 글머리표 사이 보이는 간격은 그대로 — 줄어든 행간 7px 만큼 항목 여백 4 → 11
    li = "".join(f'<span style="display:flex;align-items:flex-start;gap:7px;margin:{pop_li_margin(i)};padding-left:{POP_LI_PAD}px;"><span style="flex:none;width:3px;height:3px;margin-top:12px;border-radius:50%;background:#111;"></span>'
                 f'<span style="min-width:0;font-size:{BODY};line-height:{POP_LH}px;color:#333;word-break:normal;overflow-wrap:break-word;">{_pop_line(ln)}</span></span>' for i, ln in enumerate(lines))
    link = ""
    if url:
        link = (f'<span style="display:block;text-align:right;margin:14px 0 0;"><a href="{esc(url)}" target="_blank" rel="noopener" data-trhelp="skip" '
                f'style="font-size:13px;line-height:19px;color:{SUB};text-decoration:underline;text-underline-offset:3px;">{"영상 보기" if kind == "방송" else "원문 보기"}'
                f'{_link_src(source, kind)} {LINK_ICON}</a></span>')
    return (f'<div data-news-pop-body="{esc(pid)}" data-news-pop-title="{esc(title)}" hidden>{li}{related_box(related)}{link}</div>')


# ── 한 줄짜리 묶음 = 기사 한 줄처럼 ──
# 요약이 두 줄 못 되는 기사는 목록에 싣지 않는다(11-10). 버리는 대신 같은 이슈끼리 한 줄로(2 ~ 10건, BUNDLE_MAX) 묶어 일반 기사 줄과 똑같은 모양으로 목록에 섞는다:
#   굵은 제목 = 첫 줄 · 요약 줄 = 둘째 줄 · 라벨(이슈 · 방향) · 시각 · `매체 외 n곳`. 누르면 일반 뉴스 팝업과 같은 모양(제목 + 나머지 줄 글머리표 + 작은 회색 `원문 보기 : 매체 · 매체`).
# 이유(실측 11-15): 엔비디아는 한 줄짜리가 하루 21건(두 줄 이상 12건), 빼면 뉴스 있는 간단 종목의 절반(120 중 62)이 빈 화면. 새 AI 0 — 이미 만든 한 줄 문장 · 이슈 코드.
#
BUNDLE_MAX = 10       # 묶음 하나의 줄 수 상한 — 같은 분야는 한 줄로, 10건 넘을 때만 나눔(팝업 길이 안전선). 옛 4 (12-01 사용자: 같은 주제를 4건씩 끊지 않기)


def bundle_sizes(n, cap=BUNDLE_MAX):
    """n줄을 cap 이하 · 2 이상인 묶음 크기로 — 9 → [9] · 15 → [8, 7]. n < 2 면 []."""
    if n < 2:
        return []
    k = -(-n // cap)
    return [n // k + (1 if i < n % k else 0) for i in range(k)]


def bundle_pop_body(pid, title, rows):
    """묶음 팝업 글 = 일반 뉴스 팝업(news_pop_body)과 같은 모양 — 제목 + 글머리표 줄 + 오른쪽 작은 회색 원문 링크.
    rows = [{"line", "source", "url"}] — 첫 줄은 제목이라 본문에서 반복하지 않는다. 원문 링크는 묶인 기사 순서대로 매체 이름을 ` · ` 로 이어 붙인다."""
    # 글자 없는 줄(원문 링크만 든 줄)은 글머리표를 그리지 않는다 — 빈 점이 기사 수만큼 찍히던 오류
    body = news_pop_body(pid, title, [(r["line"], r["by"]) if r.get("by") else r["line"] for r in rows[1:] if r.get("line")])
    seen, picks = set(), []
    for r in rows:   # 같은 매체는 이름 한 번 · 첫 기사로
        src = r.get("source") or "원문"
        if r.get("url") and src not in seen:
            seen.add(src)
            picks.append(r)
    links = " · ".join(f'<a href="{esc(r["url"])}" target="_blank" rel="noopener" data-trhelp="skip" '
                       f'style="color:{SUB};text-decoration:underline;text-underline-offset:3px;">{esc(r.get("source") or "원문")}</a>'
                       for r in picks)
    if links:
        link = (f'<span style="display:block;text-align:right;margin:14px 0 0;font-size:13px;line-height:19px;color:{SUB};">'
                f'원문 보기 ({links}) {LINK_ICON}</span>')   # 일반 팝업의 `원문 보기` 와 같은 13/19 · SUB · 밑줄 — 매체가 여럿이라 이름을 순서대로
        body = body[:-len("</div>")] + link + "</div>"
    return body


def news_pop_wrap(item_html, pid):
    """한 줄 전체를 눌러 팝업 (가이드라인 10-9 줄 전체 링크) — 테마 JS 가 closest('[data-news-pop]') 로 잡는다."""
    return f'<div data-news-pop="{esc(pid)}" style="cursor:pointer;">{item_html}</div>'


# ── 곳 수 표시: 방송이 다룬 수 = 칸 막대 + `n곳 / 전체곳`(우리가 보는 채널 수가 분모), 1곳이면 그리지 않는다.
#    기사가 보도된 수 = 회색 메타 `보도 n곳`(전체 매체 수를 몰라 막대로 비교가 안 된다). 옛 `[n곳]` 라벨 · 메타 `방송 n곳` 은 쓰지 않는다.
def channel_meter(n, total):
    """작은 네모 칸 (2026-11-05 batch 8 ③: "13곳 중 8곳"이 한눈에) — 데일리 _meter 를 공용으로."""
    cells = "".join(f'<span style="display:inline-block;width:8px;height:8px;border-radius:2px;background:{CHART_MAIN if i < n else "#E2E8F0"};"></span>' for i in range(max(total, n)))
    return f'<span style="display:inline-flex;gap:2px;vertical-align:middle;position:relative;top:-1px;">{cells}</span>'


def channel_count(n, total):
    """라벨 줄 끝에 붙는 `■■■□□ 3곳 / 10곳` — n < 2 또는 total 모르면 ""."""
    if n < 2 or not total:
        return ""
    return (f'<span style="display:inline-flex;align-items:center;gap:6px;">{channel_meter(n, total)}'
            f'<span style="font-size:{TINY};line-height:{LH_TINY};color:#333;"><b style="color:#111;">{n}곳</b> / {max(total, n)}곳</span></span>')


def n_channels_of(issue_rows):
    """분모 = 그 목록 재료(방송 이슈들)에 나온 채널 수."""
    return len({c for r in issue_rows for c in (r.get("channels") or [r.get("channel")]) if c})


# 분야 라벨 = 기록 이슈 코드 18개 화면 이름
try:
    import issue_codes as _ic
    ISSUE_KO = dict(_ic.ISSUE_KO)
except Exception:  # noqa: BLE001
    ISSUE_KO = {}


# ── 더 보기 기준: 처음 5건, 버튼을 누를 때마다 10건씩 더, 버튼 글자 `○○ n건 더 보기`(n = 다음에 펼칠 수),
#    다 펼치면 `접기`(처음 5건으로). ○○ = `뉴스`(방송만 있는 목록도) · 인물 발언은 `인물 발언`. 데일리 뉴스 탭(분야 칩 목록)은 예외 — 10건.
#    펼치기는 테마 JS(alphaflow-home.html `더 보기 단계`)가 [data-more-list] 의 숨긴 li 를 step 건씩 연다. JS 가 없으면 처음 5건만 보인다.
MORE_SHOWN, MORE_STEP = 5, 10


EMPH_MORE_GAP = 12   # 강조 카드 안 더 보기 버튼 — 마지막 줄 ~ 버튼 (daily-report cards.MORE_GAP_TOP 과 같다)


def emph_more_style(theme="neutral"):
    """강조 카드 **안** 더 보기 버튼 꼴 = 카드 머리 접기 버튼(emph_fold_btn)을 카드 폭으로 늘린 것.
    바탕 = 카드 바탕 20% 밝게 · 외곽선 = 카드 테두리 · 둥글기 7 · 높이 31 · 글자 · 화살표 = 검정에 카드 색 20%.
    규칙 — 강조 카드 안 더 보기는 흰 버튼(FOLD_BTN) 말고 이것."""
    bg, bd = CARD_DIR[theme]
    hue = FOLD_HUE.get(bd.upper())
    ink = mix("#111111", hue, 0.2) if hue else "#111"
    return (f"display:flex;align-items:center;justify-content:center;gap:4px;width:100%;height:{FOLD_BOX}px;box-sizing:border-box;"
            f"background:{lighten(bg)};border:1px solid {bd};border-radius:{FOLD_RADIUS}px;color:{ink};font-size:14px;line-height:20px;font-weight:700;white-space:nowrap;")


def more_list(items_html, noun="뉴스", shown=MORE_SHOWN, step=MORE_STEP, indent=0, first_top=2, sub=False, li_style=None, btn_theme=None):
    """li_style = 줄이 제 여백 · 구분선을 이미 가진 목록(증권사 목표가 변경 줄)이면 li 꼴을 이것으로, 글자 크기도 줄에 맡긴다 (2026-11-16).
    btn_theme = 강조 카드 안 목록이면 그 카드 테마 — 버튼이 emph_more_style 꼴(카드 색), 목록 · 버튼 아래 여백 0(카드 끝 여백은 카드가 맞춘다)."""
    items_html = [h for h in items_html if h]
    if not items_html:
        return ""
    bottom = RULE_GAP - (VP if sub else NEWS_VP)
    lis = "".join(f'<li{" hidden" if i >= shown else ""} style="{li_style}">{h}</li>' if li_style is not None else
                  f'<li{" hidden" if i >= shown else ""} style="margin:0;padding:{(RULE_GAP - NEWS_VP) if i else first_top}px {indent}px {bottom}px;line-height:{LH_BODY};{"box-shadow:inset 0 1px 0 #E2E8F0;" if i else ""}">{h}</li>'
                  for i, h in enumerate(items_html))
    fs = "" if li_style is not None else f"font-size:{SMALL};"
    out = f'<ul data-more-list="1" data-shown="{shown}" data-step="{step}" data-noun="{esc(noun)}" style="margin:0 0 {0 if btn_theme else 8}px;padding:0;list-style:none;{fs}">{lis}</ul>'
    rest = len(items_html) - shown
    if rest > 0 and btn_theme:
        out += (f'<button type="button" data-more-btn="1" data-qmore="1" style="{emph_more_style(btn_theme)}cursor:pointer;padding:0;font-family:inherit;margin:{EMPH_MORE_GAP}px 0 0;">'
                f'<span>{esc(noun)} {min(step, rest)}건 더 보기</span>{ACC_CHEV}</button>')
    elif rest > 0:
        out += (f'<button type="button" data-more-btn="1" style="{FOLD_BTN}width:100%;margin:0 0 8px;">'
                f'<span>{esc(noun)} {min(step, rest)}건 더 보기</span> {ACC_CHEV}</button>')
    return out


# ── 발언자 = 내용 뒤 작은 회색 `- 이름`, 이름 없으면 `- 방송 의견` ──
# 수집기 · 요약이 앞에 붙이는 `제인 프레이저 발언 : …` · `진행자 발언 : …` · `질 슈나이더 진행자 : …` 를 읽어 뒤로 옮긴다. 사실 줄(접두 없음)은 그대로.
_SPEAKER = re.compile(r"^\s*([^:：]{0,30}?)\s*(진행자 발언|기자 보도|발언|진행자|앵커|보도|발표)\s*[:：]\s*(.+)$")   # 지난 8일 실제 접두 꼴 (P377): ○○ 발언 · 기자 보도 · 보도 · 발표 · 진행자 발언 · 진행자
_GENERIC = {"", "진행자", "앵커", "방송", "패널", "출연자", "기자"}


def speaker_split(text):
    """「발언자 : 내용」을 (내용, 발언자) 로 나눈다. 일반 이름(_GENERIC)은 「방송 의견」, 「기자 보도」는 기자를 붙이고, 형식이 없으면 (원문, 빈 문자열)."""
    m = _SPEAKER.match(str(text or ""))
    if not m:
        return str(text or ""), ""
    who = m.group(1).strip()
    if who and m.group(2) == "기자 보도":
        who += " 기자"
    return m.group(3).strip(), ("방송 의견" if who in _GENERIC else who)


def speaker_html(text, headline_style=True, tail=True):
    """tail=False: 목록 줄 — 접두만 떼고 발언자는 붙이지 않는다."""
    body, who = speaker_split(text)
    body = esc(headline(body) if headline_style else body)
    return body + (f' <span style="color:{SUB};font-size:{TINY};white-space:nowrap;">- {esc(who)}</span>' if who and tail else "")


def related_box(related):
    """팝업 관련 종목 칸 — 제목 없음(P367) (P351 · P356 → P360 · P361): 두 열, 칸마다 종목명 · 그 바로 아래 등락(왼쪽 정렬). 테두리 · 가운데 세로선 없음, 연한 배경만."""
    related = [(n, v) for n, v in (related or []) if v is not None][:6]
    if not related:
        return ""
    cells = "".join(f'<span style="display:block;min-width:0;padding:6px 0;">'
                    f'<span style="display:block;color:#111;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{esc(n)}</span>'
                    f'<span style="display:block;font-weight:700;">{arrow(v)}</span></span>' for n, v in related)
    return (f'<div style="margin:12px 0 0;padding:8px 12px;background:#F8FAFC;border-radius:8px;font-size:15px;line-height:23px;">'
            f'<span style="display:grid;grid-template-columns:1fr 1fr;column-gap:16px;">{cells}</span></div>')


OUT_ICON = ('<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" '
            'style="flex:none;"><path d="M6.5 3.5H4a1.5 1.5 0 0 0-1.5 1.5v7A1.5 1.5 0 0 0 4 13.5h7a1.5 1.5 0 0 0 1.5-1.5V9.5"/><path d="M9.5 2.5h4v4"/><path d="M13.5 2.5 8 8"/></svg>')


BLOG_URL = "https://www.newfact.app"
# 리포트 목록 주소 — `함께 보는 페이지` 링크를 리포트마다 같은 이름 · 같은 주소로
REPORT_LINKS = {
    "us": ("미국 증시 리포트", f"{BLOG_URL}/search/label/%EB%8D%B0%EC%9D%BC%EB%A6%AC%20%EB%B8%8C%EB%A6%AC%ED%95%91"),   # 라벨 `데일리 브리핑`
    "kr": ("한국 증시 리포트", f"{BLOG_URL}/search/label/%ED%95%9C%EA%B5%AD%20%EC%A6%9D%EC%8B%9C%20%EB%A6%AC%ED%8F%AC%ED%8A%B8"),   # 라벨 `한국 증시 리포트`
    "people": ("주요 인물 발언 전체 보기", f"{BLOG_URL}/search/label/%EC%9D%B8%EB%AC%BC%20%EB%B0%9C%EC%96%B8"),   # 라벨 `인물 발언` (people_section.ALL_URL 과 같음)
    "forecast": ("증시 전망", f"{BLOG_URL}/p/forecast-list.html"),
    "us_top": ("미국 종목 모아보기", f"{BLOG_URL}/p/stock-lists.html?m=us#tab-%EC%8B%9C%EA%B0%80%EC%B4%9D%EC%95%A1"),
    "kr_top": ("한국 종목 모아보기", f"{BLOG_URL}/p/stock-lists.html?m=kr#tab-%EC%8B%9C%EA%B0%80%EC%B4%9D%EC%95%A1"),
}


def report_links(*keys):
    """키들에 해당하는 REPORT_LINKS 항목을 입력 순서대로 목록으로 돌려준다."""
    return [REPORT_LINKS[k] for k in keys]


RELATED_FS, RELATED_LH, RELATED_PAD = "14px", "20px", 9   # 글 끝 `함께 보는 페이지` = 푸터 제목(`ALPHASCOPE 주식 리포트` 14/20)과 같은 글씨 · 줄 위아래 12 → 9


def related_rows(links):
    """`함께 보는 페이지` · `함께 보는 리포트` 공용 줄 — 3px 점 + 이름 + 오른쪽 나가는 아이콘(회색), 줄 아래 구분선, 줄 전체가 링크."""
    dot = '<span aria-hidden="true" style="flex:none;width:3px;height:3px;border-radius:50%;background:#111;margin-right:8px;"></span>'
    return "".join(f'<a href="{esc(u)}" data-row-link="1" style="display:flex;align-items:center;gap:0;padding:{RELATED_PAD}px {ALIGN_PX}px;border-bottom:1px solid #E2E8F0;'
                   f'font-size:{RELATED_FS};line-height:{RELATED_LH};font-weight:400;color:#111;text-decoration:none;">{dot}<span style="flex:1 1 auto;min-width:0;">{esc(t)}</span>'
                   f'<span style="flex:none;display:inline-flex;margin-left:8px;color:{NOTE};">{OUT_ICON}</span></a>' for t, u in links)


def safe_js(html):
    """<script> 안의 한글 아닌 특수 글자(· − … ▲ 등) → \\uXXXX. Blogger 가 저장할 때 &#183; 꼴로 바꿔 화면에 그대로 보인다."""
    def u(m):
        c = ord(m.group(0))
        return f"\\u{c:04x}" if c < 0x10000 else f"\\u{0xD800 + (c - 0x10000 >> 10):04x}\\u{0xDC00 + (c - 0x10000 & 0x3FF):04x}"
    return re.sub(r"(<script>)(.*?)(</script>)", lambda m: m.group(1) + re.sub(r"[^\x00-\x7f\uac00-\ud7a3\u3131-\u318e]", u, m.group(2)) + m.group(3), html, flags=re.S)


def related_title(text):
    """관련 글 제목 줄 html 을 만든다(굵게 · 본문 글씨 크기 · 아래 선)."""
    # 제목 = 줄 글씨와 같은 크기 · 굵게
    return f'<div style="font-weight:700;color:{SUB};font-size:{RELATED_FS};line-height:{RELATED_LH};padding:0 {ALIGN_PX}px 8px;border-bottom:1px solid #E2E8F0;">{esc(text)}</div>'


def related_buttons(links):
    """글 맨 아래 `함께 보는 페이지` — 버튼 대신 구분선 목록: 제목 아래 · 줄 사이 · 맨 끝에 가로 구분선,
    줄 = 3px 점 + 페이지 이름(16px 보통 = 기사 요약 줄 크기, P185) + 오른쪽 나가는 아이콘(회색). 줄 전체가 링크(data-row-link, 가이드라인 10-9).
    모든 리포트 글 끝에 둔다 — 글 끝 블록은 이것 하나."""
    return f'<div data-related="1" style="margin-top:49px;">{related_title("함께 보는 페이지")}{related_rows(list(links)[:3])}</div>'   # 최대 3줄


# ---------------------------------------------------------------- 아이콘 두 꼴
# 그림은 모두 viewBox 16 선 그림(선 1.6 · 끝 둥글게). 검색 창 JS(site-search/search.js ICONS)는 이 표를 그대로 옮겨 쓴다 — 고치면 둘 다.
ICON_GLYPHS = {
    "calendar": '<rect x="2.5" y="3.5" width="11" height="10" rx="1.5"/><path d="M2.5 7h11M5.5 2v3M10.5 2v3"/>',
    "news": '<path d="M3 3h8v10H4a1 1 0 0 1-1-1V3z"/><path d="M11 6h2v6a1 1 0 0 1-1 1"/><path d="M5 6h4M5 9h4"/>',
    "trend": '<path d="M2 11.5l4-4 3 3 5-6"/><path d="M10.5 4.5H14v3.5"/>',
    "trend_down": '<path d="M2 4.5l4 4 3-3 5 6"/><path d="M10.5 11.5H14V8"/>',   # `trend` 를 위아래로 뒤집은 것 (hypo_pages GLYPH 와 같음, 시황 해설 내린 업종 앞 — 검색 창 JS 는 쓰지 않음)
    "pulse": '<path d="M1.5 8.5h3l1.5-4 3 8 1.5-4h4"/>',
    "bars": '<path d="M2.5 13.5h11M4.5 11V8M8 11V5M11.5 11V3"/>',
    "volume": '<path d="M3 13V10M6 13V7M9 13V9M12 13V5"/>',
    "target": '<circle cx="8" cy="8" r="5.5"/><circle cx="8" cy="8" r="2.5"/>',
    "gauge": '<path d="M2.5 10.7a5.5 5.5 0 1 1 11 0"/><path d="M8 10.7l2-2.3"/>',   # 12-05 위로 1 — 반원이 원 아래로 치우쳤다(위아래 가운데 = 8)
    "range": '<path d="M5 3v10M3 5l2-2 2 2M11 13V3M9 11l2 2 2-2"/>',
    "pie": '<circle cx="8" cy="8" r="5.5"/><path d="M8 2.5V8h5.5"/>',
    "building": '<path d="M3.5 14V3h6v11M9.5 7h3v7M2 14h12M5.5 5.5h2M5.5 8h2M5.5 10.5h2"/>',
    "scale": '<path d="M8 2v12M4.5 14h7"/><path d="M2.5 5h11"/><path d="M4 5 2 9.5h4L4 5zM12 5l-2 4.5h4L12 5z"/>',
    "clock": '<circle cx="8" cy="8" r="6"/><path d="M8 4.8V8l2.2 1.4"/>',
    "person": '<circle cx="8" cy="5.5" r="2.5"/><path d="M3 13.5c.6-2.6 2.6-4 5-4s4.4 1.4 5 4"/>',
    # 수혜 테마
    "t_air": '<path d="M8 1.8c.6 0 .9.6.9 1.3v3.4l4.6 2.7v1.4L8.9 9.3v2.6l1.6 1.3v1.1L8 13.6l-2.5.7v-1.1l1.6-1.3V9.3L2.5 10.6V9.2l4.6-2.7V3.1c0-.7.3-1.3.9-1.3z"/>',
    "t_travel": '<rect x="2.5" y="5" width="11" height="8.5" rx="1.5"/><path d="M6 5V3.3h4V5M5.5 5v8.5M10.5 5v8.5"/>',
    "t_chem": '<path d="M6 2h4M6.6 2v4.4L3 12.6a1.1 1.1 0 0 0 1 1.7h8a1.1 1.1 0 0 0 1-1.7L9.4 6.4V2"/><path d="M4.6 10h6.8"/>',
    "t_build": '<rect x="2" y="3.5" width="12" height="9" rx="1"/><path d="M2 8h12M8 3.5V8M5 8v4.5M11 8v4.5"/>',   # 벽돌 두 줄 (안전모 = 종, 크레인 = 교수대, 세 줄 벽돌 = 자판처럼 보였다)
    "t_defense": '<path d="M8 1.8l5 2v4c0 3.2-2.1 5.3-5 6.4-2.9-1.1-5-3.2-5-6.4v-4z"/><path d="M5.8 8l1.6 1.6L10.4 6.6"/>',
    "t_oil": '<path d="M8 2c2.2 2.9 4 5.2 4 7.5a4 4 0 0 1-8 0C4 7.2 5.8 4.9 8 2z"/>',
    "t_refine": '<path d="M2 14V8.6l3.3-2v2l3.3-2v2l2.4-1.4V2h2.2v12M2 14h12"/>',
    "t_ship": '<path d="M2 10h12l-1.8 3.5H3.8z"/><path d="M4 10V6.5h8V10M7 6.5V4h2v2.5"/>',
    "t_car": '<path d="M2 11.5V8.4L3.8 5h8.4L14 8.4v3.1M2 8.4h12"/><circle cx="5" cy="11.5" r="1.5"/><circle cx="11" cy="11.5" r="1.5"/>',
    "t_phone": '<rect x="4.5" y="1.5" width="7" height="13" rx="1.5"/><path d="M7 12h2"/>',
    "t_shop": '<path d="M3 5.5h10l-.8 8.5H3.8z"/><path d="M5.8 5.5v-1a2.2 2.2 0 0 1 4.4 0v1"/>',
    "t_steel": '<path d="M3 2.5h10v2.2H9.2v6.6H13v2.2H3v-2.2h3.8V4.7H3z"/>',
    "t_solar": '<circle cx="8" cy="8" r="2.8"/><path d="M8 1.5V3M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M3.4 12.6l1.1-1.1M11.5 4.5l1.1-1.1"/>',
    "t_chip": '<rect x="4" y="4" width="8" height="8" rx="1"/><path d="M6.5 2v2M9.5 2v2M6.5 12v2M9.5 12v2M2 6.5h2M2 9.5h2M12 6.5h2M12 9.5h2"/>',
    "t_tool": '<circle cx="8" cy="8" r="2"/><path d="M8 1.8v2M8 12.2v2M1.8 8h2M12.2 8h2M3.6 3.6 5 5M11 11l1.4 1.4M3.6 12.4 5 11M11 5l1.4-1.4"/><circle cx="8" cy="8" r="4.3"/>',
}
# 업종 그림 — 국제 업종 분류 11개. 수혜 테마 그림과 겹치는 것은 그대로 쓰고(기술 칩 · 경기소비재 가방 · 산업재 톱니 · 에너지 기름방울), 없는 7개를 새로 그림
ICON_GLYPHS.update({
    "s_fin": '<path d="M2 6.2 8 2.5l6 3.7"/><path d="M2.5 13.5h11M4 7v4.5M6.7 7v4.5M9.3 7v4.5M12 7v4.5"/>',   # 금융 = 기둥 건물(은행)
    "s_health": '<path d="M6.3 2.5h3.4v3.8h3.8v3.4H9.7v3.8H6.3V9.7H2.5V6.3h3.8z"/>',   # 헬스케어 = 십자
    "s_estate": '<path d="M2.5 7.5 8 3l5.5 4.5"/><path d="M4 6.5v7h8v-7"/><path d="M6.5 13.5V10h3v3.5"/>',   # 부동산 = 집
    "s_comm": '<path d="M3 3.5h10a1 1 0 0 1 1 1v6a1 1 0 0 1-1 1H7l-3 2.5v-2.5H3a1 1 0 0 1-1-1v-6a1 1 0 0 1 1-1z"/>',   # 커뮤니케이션 = 말풍선
    "s_staples": '<path d="M2 6.5h12l-1.4 7H3.4z"/><path d="M5 6.5 7 2.5M11 6.5 9 2.5M6 9v2.5M10 9v2.5"/>',   # 필수소비재 = 장바구니
    "s_util": '<path d="M9 1.8 3.8 9h4l-1 5.2L12.2 7h-4z"/>',   # 유틸리티 = 번개(전기)
    "s_material": '<path d="M8 2 13.5 5v6L8 14 2.5 11V5z"/><path d="M2.5 5 8 8l5.5-3M8 8v6"/>',   # 소재 = 상자(원자재)
})
# 칼럼 소제목 그림 (2026-12-05) — 있는 그림에 없는 것만 새로
ICON_GLYPHS["gift"] = '<rect x="2.5" y="5.5" width="11" height="7" rx="1"/><path d="M1.5 5.5h13M8 5.5v7"/><path d="M8 5.5C6.5 3 3.5 3 4 4.7 4.3 5.5 8 5.5 8 5.5zM8 5.5c1.5-2.5 4.5-2.5 4-.8-.3.8-4 .8-4 .8z"/>'   # 선물 상자(위아래 가운데 = 8)
ICON_GLYPHS["won"] = '<path d="M2.5 4l2.3 8 3.2-7 3.2 7 2.3-8"/><path d="M2 7.5h12"/>'   # 원화 ₩ (모의투자 주문 가능 금액, 12-18)
ICON_GLYPHS["dollar"] = '<path d="M10.8 5.3C10.3 4.4 9.3 4 8 4 6.5 4 5.3 4.8 5.3 6c0 2.7 5.4 1.3 5.4 4 0 1.2-1.2 2-2.7 2-1.4 0-2.4-.5-2.9-1.4"/><path d="M8 2.2v11.6"/>'   # 달러 $ (12-18)
SECTOR_ICON = {"기술": "t_chip", "금융": "s_fin", "헬스케어": "s_health", "부동산": "s_estate", "커뮤니케이션": "s_comm",
               "필수소비재": "s_staples", "경기소비재": "t_shop", "유틸리티": "s_util", "소재": "s_material", "산업재": "t_tool", "에너지": "t_oil"}   # 이름은 띄어쓰기 없이 찾는다 (`경기 소비재` = `경기소비재`)


def sector_icon_name(name):
    """업종 이름에서 공백을 뺀 뒤 SECTOR_ICON 에서 아이콘 이름을 찾는다. 없으면 None."""
    return SECTOR_ICON.get(str(name or "").replace(" ", ""))


SOFT_ICON_BG, SOFT_ICON_INK, SOFT_ICON_SIZE = "#E5E7EB", "#4B5563", 22   # 기본형 = 회색 면 원 + 진회색 그림 (증시 전망 팝업 소제목 P505)


def soft_icon(name, size=SOFT_ICON_SIZE, bg=SOFT_ICON_BG, ink=SOFT_ICON_INK):
    """기본형 아이콘 — 회색 면 원(#E5E7EB) 안 진회색 선 그림(#4B5563), 그림 = 원의 0.55. 소제목 · 구획 제목 앞, 글자와 6.
    bg · ink = 색 바탕 카드 안에서 그 카드 색을 진하게 (증시 전망 팝업 방향 소제목 · 시황 해설 `한눈에 보기`)."""
    g = round(size * 0.55)
    return (f'<span aria-hidden="true" style="flex:none;display:inline-flex;align-items:center;justify-content:center;width:{size}px;height:{size}px;border-radius:50%;background:{bg};color:{ink};">'
            f'<svg viewBox="0 0 16 16" width="{g}" height="{g}" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" style="display:block;">{ICON_GLYPHS[name]}</svg></span>')


def solid_icon(name, bg, size=24):
    """강조형 아이콘 — 색 면 네모(모서리 = 크기/4) 안 흰 선 그림, 그림 = 크기의 2/3. 강조 카드 · 질문 줄 · 홈 카드 제목 앞, 글자와 8. 색 = 그 기능의 색 하나."""
    g = round(size * 2 / 3)
    return (f'<span aria-hidden="true" style="flex:none;display:inline-flex;align-items:center;justify-content:center;width:{size}px;height:{size}px;border-radius:{round(size / 4)}px;background:{bg};color:#fff;">'
            f'<svg viewBox="0 0 16 16" width="{g}" height="{g}" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" style="display:block;">{ICON_GLYPHS[name]}</svg></span>')
