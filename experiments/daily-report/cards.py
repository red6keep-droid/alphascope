"""질문 카드 · 세로 막대 그래프 — 엔비디아 리포트(experiments/nvda-report/render_html.py _state_card · _col_chart · _chart_card)와
같은 모양을 데일리에 옮긴 것 (2026-10-18 재설계, 가이드라인 2-7 질문 카드 · 1-4-1 그래프에는 비교 대상).

엔비디아 쪽은 그대로 둔다(같은 이름의 모듈 config · report_title 이 겹쳐 그쪽을 직접 import 할 수 없다).
모양을 바꿀 때는 두 곳을 같이 본다.
"""

import html as html_mod
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import design_kit as dk  # noqa: E402

UP, DOWN = "#d93025", "#1a73e8"
NOTE = dk.NOTE
SOON = "#6D28D9"
CARD_DIR = dict(dk.CARD_DIR, soon=("#F5F3FF", "#E8E4FE"))   # 보라 테두리 10% · 20% 밝게 (P127, 불확실 카드와 같은 보라)
FOLD_LEFT = dk.FOLD_LEFT + 8
INLINE_W = 316
CHART_H, CHART_LBL = 150, 16
LEGEND_CHIP, LEGEND_INDENT = 9, 10
PASTEL_UP, PASTEL_DN, GRAY_BAR, AMBER = "#ED8E87", "#82B1F0", "#CBD5E1", dk.CHART_MAIN   # 주황 = 그래프 색 표 (2026-11-14 진하게)


def esc(t):
    return html_mod.escape(str(t), quote=False)


def _est_w(text, px):
    return sum(px if ord(ch) > 0x2E80 else px * 0.55 for ch in str(text))


def _fold_btn(bg="#fff", bd="#E2E8F0"):
    return dk.emph_fold_btn(bg, bd, FOLD_LEFT)   # 화살표 = 검정에 카드 테마 색 20% — 종목 페이지와 같은 공용 함수 (P187, 2026-11-07)


def _title_with_icon(title, tail_html):
    t = esc(title)
    head, sep, last = t.rpartition(" ")
    if not sep:
        return f'<span style="white-space:nowrap;">{dk.paren(t)}{tail_html}</span>'
    return f'{dk.paren(head)} <span style="white-space:nowrap;">{dk.paren(last)}{tail_html}</span>'


def _ends_white(html):
    """html 조각이 흰 카드(dk.MULTI 틀)로 끝나는가 — 끝 여백을 맞출 대상. 흰 카드 뒤에 글(안내 줄 · 칸 이름)이 있으면 아니다."""
    i = html.rfind(f'<span style="{dk.MULTI}')
    if i < 0:
        return False
    depth = 0
    for m in re.finditer(r"<(/?)span\b[^>]*>", html[i:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return not html[i + m.end():].strip()
    return False


ROW_TIGHT_PAD = 4    # 묶음 안 수치 줄 위아래 (선 없음)
ROW_GROUP_GAP = 16   # 묶음 머리 줄 위 여백 — 묶음 사이


SMALL_ROWS = False   # True 동안 만드는 질문 카드 = 근거 줄을 업계상황 탭 글자로(리포트가 구획마다 켜고 끈다)


def question_card(title, state, theme, color, lines, tip="", fold=True, opened=False, row_small=None, val_w=0, sent_bold=True):
    """질문 카드 — 첫 줄 질문 · 오른쪽 답(상태), 펼치면 쉬운 말 · 근거 줄 · 그래프.
    lines 항목: (글, "plain") 쉬운 말 · ("row", 이름, 값, 뜻) 근거 줄 · (html, "html") 그래프 · (글, "note") 안내 · 글 = 점 글머리표.
    row_small = 근거 줄을 업계상황 탭 글자로(이름 · 값 15/23 · 뜻 13/19, 가이드라인 7-1) · val_w = 값 칸 고정 폭(px, 왼쪽 글이 값 칸으로 들어오지 않게)
    · sent_bold = 펼친 문장의 증감 숫자 굵게(끄면 색만 — 시장 상태판)."""
    row_small = SMALL_ROWS if row_small is None else row_small
    r_fs, r_lh, n_fs, n_lh = ("15px", "23px", "13px", "19px") if row_small else (dk.EMPH_Q, dk.LH_EMPH_Q, dk.TINY, "20px")
    v_flex = f"flex:0 0 {val_w}px;" if val_w else "flex:none;"
    bg, bd = CARD_DIR[theme]
    if theme == "neutral" and color in (dk.MUTED, "#999", "#9CA3AF"):   # 회색 카드 답 = 검정
        color = "#111"
    bd_row = dk.darken(dk.lighten(dk.lighten(bd), 0.3), 0.02)   # 줄 구분선 2% 진하게

    def li(item):
        kind = "row" if isinstance(item, tuple) and item[0] == "row" else ("" if isinstance(item, str) else item[1])
        text = item if isinstance(item, str) else item[0]
        if kind == "row":   # 근거 줄 18px · 행간 30 — 질문 · 대답과 같게, 설명 문장은 19 그대로
            _, name, value, note = item[:4]
            flags = set(item[4:])
            r_fs, r_lh, n_fs, n_lh = ("15px", "23px", "13px", "19px") if (row_small or "small" in flags) else (dk.EMPH_Q, dk.LH_EMPH_Q, dk.TINY, "20px")   # small = 이 줄만 업계상황 탭 글자
            nm_w = "font-weight:700;" if "bold" in flags else ""   # bold = 묶음 제목 줄(오늘 움직임 · 최근 흐름 · 큰 흐름)
            bd_line = "transparent" if flags & {"noline", "tight"} else bd_row   # noline = 가로 막대 바로 아래 줄 — 위 구분선 없이 1px 투명 테두리로 여백만 (가이드라인 9절, 2026-11-07 분위기 카드)
            # tight = 묶음 안 수치 줄 — 선 없이 위아래 4
            # gap = 둘째 묶음부터의 머리 줄 — 위 여백 ROW_GROUP_GAP 을 더해 묶음 사이를 벌린다
            pad = f"{ROW_TIGHT_PAD}px 0" if "tight" in flags else "10px 0"
            mt = f"{ROW_GROUP_GAP}px" if "gap" in flags else "0"
            val = value if str(value).startswith("<span") else dk.tint(esc(value))   # 이미 색 · 줄바꿈을 입힌 값(HTML)은 그대로 (2026-11-07 P330)
            nm = name if str(name).startswith("<span") else esc(name)   # 이름도 HTML 이면 그대로 — 라벨을 붙인 이름 (2026-11-08 인물 발언 `반도체 ▼ 부정`)
            fits = _est_w(name, 17) + _est_w(f"({note})", 14) + _est_w(value, 17) <= INLINE_W
            nt = f'<span style="display:block;margin-top:2px;font-size:{n_fs};line-height:{n_lh};color:{NOTE};white-space:normal;">{dk.tint(esc(note))}</span>' if note else ""
            if note and fits:
                return (f'<li style="list-style:none;margin:{mt} 0 0;padding:{pad};border-top:1px solid {bd_line};font-size:{r_fs};line-height:{r_lh};">'
                        f'<span style="display:flex;justify-content:space-between;align-items:center;gap:12px;">'
                        f'<span style="flex:none;white-space:nowrap;color:#111;"><span style="{nm_w}">{nm}</span> <span style="font-size:{n_fs};color:{NOTE};">({dk.tint(esc(note))})</span></span>'
                        f'<span style="{v_flex}text-align:right;font-weight:{dk.STATE_VAL_W};white-space:nowrap;">{val}</span></span></li>')
            return (f'<li style="list-style:none;margin:{mt} 0 0;padding:{pad};border-top:1px solid {bd_line};font-size:{r_fs};line-height:{r_lh};">'
                    f'<span style="display:flex;justify-content:space-between;align-items:center;gap:12px;">'
                    f'<span style="flex:1 1 auto;min-width:0;color:#111;"><span style="white-space:nowrap;{nm_w}">{nm}</span>{nt}</span>'
                    f'<span style="{v_flex}text-align:right;font-weight:{dk.STATE_VAL_W};word-break:keep-all;">{val}</span></span></li>')
        if kind == "html":
            return f'<li style="list-style:none;margin:6px 0 12px;">{text}</li>'
        if kind == "rich":   # plain 과 같은 모양, 글은 이미 만든 HTML (강조 숫자 — 한국 증시 리포트 주식 비중, 2026-11-05 M69)
            return f'<li {dk.SENT_ATTR} style="list-style:none;margin:{dk.SENT_TOP}px 0 17px;font-weight:400;color:#111;font-size:{dk.STATE_SENT_FS};line-height:{dk.LH_EMPH};word-break:keep-all;">{dk.bold_pct(text)}</li>'
        if kind == "plain":   # 펼친 설명 문장 18/32 · 증감 숫자 굵게 — 종목 페이지 _state_card 와 같게 (P132 · P279, 2026-11-07)
            return f'<li {dk.SENT_ATTR} style="list-style:none;margin:{dk.SENT_TOP}px 0 17px;font-weight:400;color:#111;font-size:{dk.STATE_SENT_FS};line-height:{dk.LH_EMPH};word-break:keep-all;">{(dk.bold_pct if sent_bold else str)(dk.tint(esc(text)))}</li>'
        if kind == "note":   # 늘 같은 안내 = 작은 회색 14/20 (P67 · 0절, 옛 19/32 점 줄)
            return f'<li data-note="1" style="list-style:none;margin:0 0 12px;font-size:{dk.TINY};line-height:20px;color:{NOTE};word-break:keep-all;">{dk.tint(esc(text))}</li>'
        col = "#111"
        return dk.dot_li(dk.label_text(text), size=3, color=col, lh=dk.LH_EMPH)

    lis = ""
    for k, t in enumerate(lines):   # 그래프 바로 아래 또 그래프 — 아래 그래프 제목 위 12 + CHART_STACK_GAP(10) = 22, 보이는 간격 24
        h = li(t)
        prev = lines[k - 1] if k else None
        if (isinstance(t, tuple) and len(t) == 2 and t[1] == "html" and dk.CHART_MARK in t[0][:600]
                and isinstance(prev, tuple) and len(prev) == 2 and prev[1] == "html" and dk.CHART_MARK in prev[0][:600]):
            h = h.replace('<li style="list-style:none;margin:6px 0 12px;">', f'<li style="list-style:none;margin:{12 + dk.CHART_STACK_GAP}px 0 12px;">', 1)
        if isinstance(t, tuple) and len(t) == 2 and t[1] == "note" and isinstance(prev, tuple) and prev[0] == "row":
            # 근거 줄 바로 아래 안내 — 위 여백 0 이라 줄에 붙어 보였다(경제 지표 카드, 2026-11-27). 근거 줄처럼 위 구분선 + 위 10
            h = h.replace('<li data-note="1" style="', f'<li data-note="1" style="padding-top:10px;border-top:1px solid {bd_row};', 1)
        if k == len(lines) - 1 and isinstance(t, tuple) and len(t) == 2 and t[1] == "html" and _ends_white(t[0]):
            # 강조 카드가 흰 카드로 끝나면 아래 여백 = 좌우 여백 (가이드라인 7-1 끝 여백, 엔비디아 R._pull_end_chart 와 같은 결과).
            # li 아래 12 를 0 으로 — ul −9 와 겹쳐 보이는 아래 22 → 10 = 좌우 10
            h = re.sub(r'^(<li style="list-style:none;margin:\d+px 0) 12px;">', r'\1 0;">', h, count=1)   # 위 여백은 그대로(연달은 그래프면 22)
        lis += h
    ans = dk.emph_tri(state if str(state).startswith("<span") else dk.tint(esc(state)))   # ▲ · ▼ 답 글자의 80%   # 이미 색을 입힌 답(HTML)은 그대로 — 한국 증시 리포트 결과 단어 색 (2026-10-26)
    state_html = (f'<span style="display:inline-flex;align-items:center;">{ans}{_fold_btn(dk.lighten(bg), bd)}</span>' if fold else ans)   # 답 글자의 증감도 색 (가이드라인 3-3-1)
    head = (f'<span style="display:flex;justify-content:space-between;align-items:center;gap:12px;position:relative;line-height:{dk.LH_EMPH_Q};">'   # 질문 · 대답 18px · 행간 30
            f'<span style="{"flex:1 1 auto;min-width:0;" if fold else dk.COL_L}font-weight:{dk.STATE_TITLE_W};color:#111;font-size:{dk.EMPH_Q};">{_title_with_icon(title, dk.tip_icon(tip) if tip else "")}</span>'
            f'<span style="{"flex:none;white-space:nowrap;" if fold else dk.COL_R}font-weight:{dk.STATE_ANS_W};color:{color};font-size:{dk.EMPH_Q};">{state_html}</span></span> ')
    body = (f'<div style="margin-top:{14 - dk.VP_EMPH + 3}px;padding-top:{14 - dk.VP_EMPH}px;border-top:1px solid {bd};font-size:{dk.SMALL};">'
            f"<ul style='margin:-9px 0;padding:0;list-style:none;'>{lis}</ul></div>")
    inner = (f'<details data-acc="1"{" open" if opened else ""}><summary style="list-style:none;cursor:pointer;display:block;">{head}</summary>{body}</details>' if fold else head + body)
    inner = dk.emph_white(inner)   # 강조 카드 안 흰 카드 외곽선 50% (P188)
    return (f'<div style="background:{bg};border:1px solid {bd};border-radius:10px;padding:{dk.EMPH_PAD - dk.VP_EMPH}px 14px;margin:0 0 8px;line-height:{dk.LH_EMPH};">'
            f'{inner}</div>')


def cards_grid(html):
    """질문 카드 묶음 — 엔비디아 캘린더 탭과 같은 data-cards · data-grid (테마가 PC 에서 두 칸으로 놓는다)."""
    return f'<div data-cards="1" data-grid="cards" style="margin:0 0 8px;">{html}</div>'


def legend_chips(items, keep=False):
    items = items if keep else dk.legend_items(items)   # keep = 막대 색이 '대상 · 비교' 가 아니라 하루를 나눈 조각(시가 갭 · 장중 · 하루)인 그래프   # 오름 · 내림 칩 삭제 · 회색 = `비교 대상 : …`
    chips = "".join(f'<span style="display:inline-flex;align-items:center;gap:5px;margin:0 12px 0 0;white-space:nowrap;">'
                     f'<span style="display:inline-block;width:{LEGEND_CHIP}px;height:{LEGEND_CHIP}px;border-radius:2px;background:{c};"></span>{esc(nm)}</span>' for nm, c in items)
    return f'<span style="display:block;box-sizing:border-box;padding-left:{LEGEND_INDENT}px;font-size:{dk.LEGEND_FS};line-height:{dk.LH_CARD};color:{NOTE};margin:0 0 10px;">{chips}</span>'


def col_chart(groups, colors, label_colors, height=CHART_H, fmt=None, right=True):   # 기본 = 오른쪽 모양 (P166)
    """세로 막대 (0 기준선, 위 = 오름 · 아래 = 내림) — groups = [(가로축 이름, [값, ...])], 시리즈마다 색 함수.
    숫자는 자기 막대 폭 안에만, 화면이 모자라면 가로 스크롤."""
    vals = [v for _, vs in groups for v in vs if v is not None]
    if not vals:
        return ""
    fs = dk.BAR_NUM_PX   # 막대 위 숫자 13px — 모든 그래프 같게
    lbl = max(CHART_LBL, fs + 4)
    ticks, top, scale = dk.col_axis(vals, height, lbl + max(dk.LBL_LIFT, dk.LBL_LIFT_DN))   # 한 칸 바깥 눈금까지 · 아래 여백 통일 · 숫자 띄우기 자리 (P181)
    cut = dk.col_top_cut(vals, ticks, scale, lbl + max(dk.LBL_LIFT, dk.LBL_LIFT_DN))   # 쓰지 않는 위 숫자 자리만큼 세로를 줄인다 (P190)
    top, height = top - cut, height - cut
    n, ns = len(groups), len(groups[0][1])
    txt = lambda v: fmt(v) if fmt else f"{v:+.2f}".replace("-", "−")   # noqa: E731
    label_px = max(dk.text_px(txt(v), fs) for v in vals) + 4
    axis_px = min(max(dk.text_px(x, int(dk.TINY[:-2])) for g, _ in groups for x in g.split("\n")) + 8, dk.AXIS_MAX)   # 긴 이름은 묶음을 넓히는 대신 두 줄로 — 엔비디아 _col_chart · peer_cards 와 같게(가이드라인 9절 84px). 상한이 빠져 가장 긴 이름 폭이 모든 칸 폭이 됐다 (2026-12-05)
    bw, lw, min_w = dk.col_layout(n, ns, label_px, axis_px)   # 막대 고정 폭
    parts = []   # 0 기준선 · 눈금선 · 세로축 숫자는 col_frame 이
    for i, (_, vs) in enumerate(groups):
        for k, v in enumerate(vs):
            if v is None:
                continue
            h = max(1.0, abs(v) * scale)
            y, ly = (top - h, top - h - lbl + 1 - dk.LBL_LIFT) if v >= 0 else (top, top + h + 1 + dk.LBL_LIFT_DN)   # 막대 ~ 숫자 2배 (P181)
            rad = "3px 3px 0 0" if v >= 0 else "0 0 3px 3px"
            parts.append(f'<span style="position:absolute;{dk.bar_x(i, k, n, ns, bw, lw)}top:{y:.1f}px;height:{h:.1f}px;background:{colors[k](v)};border-radius:{rad};"></span>')
            parts.append(f'<span style="position:absolute;{dk.bar_x(i, k, n, ns, bw, lw, label=True)}top:{ly:.1f}px;height:{lbl - 2}px;line-height:{lbl - 2}px;text-align:center;font-size:{fs}px;'
                         f'font-weight:700;white-space:nowrap;color:{label_colors[k](v)};">{txt(v)}</span>')
    return dk.col_frame("".join(parts), [g for g, _ in groups], height, top, scale, ticks, min_w, right=right)


def chart_card(title, groups, colors, label_colors, legend, fmt=None, keep_legend=False, right=True):
    pad = dk.SEP_GAP - dk.VP - 1
    chart = col_chart(groups, colors, label_colors, fmt=fmt, right=right)
    if not chart:
        return ""
    head = f'{dk.CHART_TITLE_M}{esc(title)}</span>' if title else ""   # 제목 없이 그래프만 — 한국 증시 리포트 머리 그래프 (2026-10-26)
    return head + f'<span style="{dk.MULTI}margin:0 {dk.CHART_CARD_X}px;"><span style="display:block;padding:{dk.CHART_CARD_PAD}px 12px 0;">{dk.legend_top(chart, legend_chips(legend, keep_legend))}</span></span>'


sign_bg = lambda v: PASTEL_UP if v > 0 else PASTEL_DN   # noqa: E731
sign_fg = lambda v: UP if v > 0 else DOWN   # noqa: E731
gray = lambda v: GRAY_BAR   # noqa: E731
note_fg = lambda v: NOTE   # noqa: E731
amber = lambda v: AMBER   # noqa: E731


# ── 범위 막대 (1년) — 엔비디아 year_range_in 의 사본 (nvda-report/render_html.py, 2026-11-07 시장 탭 `시장은 얼마나 긴장했나?`) ──
# 엔비디아 렌더러를 통째로 읽으면 수집 모듈(판다스)까지 따라와 데일리 3.10 실행에서 깨진다 — 막대 · 말풍선 값은 저쪽과 같게 둔다 (가이드라인 9절).
GAUGE_INSET = 14   # 점 · 꼬리가 막대 끝 · 말풍선 가장자리에서 떨어지는 최소 px = 말풍선 모서리 8 + 꼬리 반폭 6
BUBBLE_FONT, BUBBLE_H, BUBBLE_W_STRONG, GAUGE_H = 14, 24, 500, 50   # 말풍선 글자 14 · 높이 24 · 굵기 500 · 막대 칸 50 (P183 · P186)


def _bubble_w(text):
    """말풍선 폭 px (글자 폭 어림 + 좌우 8) — 폭을 정해 두어야 CSS 만으로 카드 안에 가둘 수 있다."""
    return round(16 + sum(5 if ch in ",. " else 17 if "가" <= ch <= "힣" else 10 for ch in text) * BUBBLE_FONT / 17) + 2


def _gauge_tip(x, text, col, dot_col, weight=400):
    """말풍선 + 꼬리 + 원형 점. x = 위치 %. 점 · 꼬리는 막대 끝에서 GAUGE_INSET 안쪽까지, 말풍선은 카드 안에 멈추고 꼬리만 그 안에서 움직인다."""
    x = max(0.0, min(100.0, x))
    w = _bubble_w(text)
    at = f"clamp({GAUGE_INSET}px, {x:.1f}%, calc(100% - {GAUGE_INSET}px))"
    return (f'<span style="position:absolute;left:clamp(0px, calc({at} - {w / 2:g}px), calc(100% - {w}px));width:{w}px;bottom:16px;z-index:1;background:{col};color:#fff;font-weight:{weight};'
            f'font-size:{BUBBLE_FONT}px;display:flex;align-items:center;justify-content:center;height:{BUBBLE_H}px;line-height:1;padding:0;box-sizing:border-box;border-radius:8px;white-space:nowrap;"><span>{esc(text)}</span></span>'
            f'<span style="position:absolute;left:{at};bottom:10px;z-index:1;transform:translateX(-50%);width:0;height:0;'
            f'border-left:6px solid transparent;border-right:6px solid transparent;border-top:6px solid {col};"></span>'
            f'<span style="position:absolute;left:{at};bottom:-3px;transform:translateX(-50%);z-index:3;box-sizing:border-box;width:12px;height:12px;border-radius:50%;background:#fff;border:3px solid {dot_col};"></span>')


REF_FS, REF_LH = 13, 19   # 비교 시점 글자 — 기술지표 괄호 글과 같은 13/19
REF_TICK = "#94A3B8"     # 비교 시점 눈금 = 회색(지금 점은 파랑) — 둘이 다른 것으로 읽히게


def _ref_marks(ref, pos):
    """비교 시점 회색 눈금 + 비교 시점 ~ 지금 구간(오르면 연한 빨강, 내리면 연한 파랑). 막대 칸 안 절대 위치."""
    if not ref:
        return ""
    p = max(0.0, min(100.0, ref[1]))
    lo, hi = min(p, pos), max(p, pos)
    seg = dk.lighten(dk.UP, 0.62) if pos >= p else dk.lighten(dk.DOWN, 0.55)
    return (f'<span style="position:absolute;left:{lo:.2f}%;width:{hi - lo:.2f}%;top:0;bottom:0;background:{seg};"></span>'
            f'<span style="position:absolute;left:{p:.2f}%;top:-4px;z-index:1;width:2px;height:14px;margin-left:-1px;background:{REF_TICK};"></span>')


def range_gauge(low, high, pos_pct, pct_from_high, fmt, tip, title, legend, near_text, marks=None, ref=None, ends_text=None):
    """1년 범위 막대 — 얇은 막대(최저~최고, 지금까지 연한 파랑) + 지금 위치 점 · 꼬리 · 말풍선(최고 대비 %). 제목 줄은 카드 밖, 막대는 흰 카드.
    fmt = 값 표기 함수. 질문 카드 lines 의 ("html") 항목으로 넣는다.
    tip 이 비면 ? 없음. 최고가가 며칠 전인지는 싣지 않는다.
    marks = [(글자, 위치 %)] — 막대 위 파란 세로 눈금 + 최저 · 최고 아래 줄 글자.
    ref = (글자, 위치 %) — 비교 시점(5거래일 전) 회색 눈금 + 지금까지 연한 증감 색 구간 + 아래 줄 작은 회색 글자.
    ends_text = (왼쪽 글자, 오른쪽 글자) — 양 끝 글자를 `최저 · 최고` 대신 (시장 상태판 `고점` · `−25%`, 2026-11-29)."""
    pos = max(0.0, min(100.0, pos_pct))
    near = pct_from_high > -0.5
    text = near_text if near else f"{pct_from_high:.1f}%".replace("-", "−")
    col, dot = ("#64748B", "#64748B") if near else (dk.lighten(dk.DOWN, 0.2), dk.DOWN)
    head = (f'<span style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;">'
            f'<span style="font-weight:700;color:#111;font-size:{dk.NAME};">{dk.CHART_MARK}{dk.paren(esc(title))}{dk.tip_icon(tip) if tip else ""}</span>'
            f'<span style="flex:none;font-size:{dk.MICRO};color:{NOTE};white-space:nowrap;">{esc(legend)}</span></span>')
    at = f"clamp({GAUGE_INSET}px, {pos:.1f}%, calc(100% - {GAUGE_INSET}px))"
    bar = (f'<span style="position:absolute;left:0;right:0;bottom:0;height:6px;border-radius:3px;background:#E2E8F0;">'
           f'<span style="position:absolute;left:0;top:0;bottom:0;width:{at};border-radius:3px;background:#BFDBFE;"></span>'
           + "".join(f'<span style="position:absolute;left:{max(0.0, min(100.0, p)):.2f}%;top:-4px;z-index:1;width:2px;height:18px;margin-left:-1px;background:{dk.DOWN};"></span>' for _t, p in (marks or []))
           + _ref_marks(ref, pos) + '</span>')
    aria = esc(f"1년 범위 {fmt(low)}~{fmt(high)}, {text}")
    gauge = (f'<span data-range-gauge="1" aria-label="{aria}" style="position:relative;display:block;height:{GAUGE_H}px;">'
             f'{_gauge_tip(pos, text, col, dot, BUBBLE_W_STRONG)}{bar}</span>')
    ends = (f'<span style="display:flex;justify-content:space-between;gap:12px;margin-top:6px;font-size:{dk.TINY};line-height:20px;color:{NOTE};">'
            f'<span style="white-space:nowrap;">{esc(ends_text[0]) if ends_text else "최저 " + fmt(low)}</span><span style="white-space:nowrap;">{esc(ends_text[1]) if ends_text else "최고 " + fmt(high)}</span></span>')
    # 눈금 글자 = 막대 아래 줄. 가까운 눈금(14% 안)은 한 덩어리 `20일 평균 7,658 · 50일 평균 7,679` (target_gauge 와 같게), 그래도 글자가 겹치면 다음 줄로
    groups = []
    for t, p in sorted(((t, p) for t, p in (marks or []) if t), key=lambda x: x[1]):   # 글자 없는 눈금은 막대 위 선만
        p = max(0.0, min(100.0, p))
        if groups and p - groups[-1][2] < 14:
            groups[-1] = (groups[-1][0] + " · " + t, (groups[-1][1] * groups[-1][3] + p) / (groups[-1][3] + 1), p, groups[-1][3] + 1)
        else:
            groups.append((t, p, p, 1))
    rows, W = [], 300   # 360px 화면의 막대 폭 어림
    for t, p, _last, _n in groups:
        w = round(len(t) * 14 * 0.62) + 2
        x0 = max(0, min(W - w, p / 100 * W - w / 2))
        for r in rows:
            if all(x0 >= e + 8 or x0 + w + 8 <= b for b, e in r["spans"]):
                break
        else:
            r = {"spans": [], "html": ""}
            rows.append(r)
        r["spans"].append((x0, x0 + w))
        r["html"] += (f'<span style="position:absolute;top:0;left:clamp(0px, calc({p:.1f}% - {w / 2:g}px), calc(100% - {w}px));'
                      f'font-size:{dk.TINY};line-height:20px;color:#111;white-space:nowrap;">{esc(t)}</span>')
    for r in rows:
        ends += f'<span style="position:relative;display:block;height:20px;margin-top:2px;">{r["html"]}</span>'
    if ref and ref[0]:   # 비교 시점 글자 = 최저 · 최고 아래 한 줄, 눈금 아래 가운데 (끝에서는 카드 안에 멈춤)
        t, p = ref[0], max(0.0, min(100.0, ref[1]))
        w = round(len(t) * REF_FS * 0.62) + 2
        ends += (f'<span style="position:relative;display:block;height:{REF_LH}px;margin-top:2px;"><span style="position:absolute;top:0;'
                 f'left:clamp(0px, calc({p:.1f}% - {w / 2:g}px), calc(100% - {w}px));font-size:{REF_FS}px;line-height:{REF_LH}px;color:{NOTE};white-space:nowrap;">{esc(t)}</span></span>')
    card = f'<span style="{dk.MULTI}margin:0 {dk.CHART_CARD_X}px;"><span style="display:block;padding:{dk.SEP_GAP - dk.VP - 1}px 12px {12 - 3}px;">{gauge}{ends}</span></span>'
    return f'<span style="display:block;margin:0 0 {dk.CHART_TITLE_GAP}px;">{head}</span>{card}'


RANGE_BASE = [dk.DOWN, "#000000", dk.UP]   # 칸 바탕: 하락 파랑 · 범위 검정 · 상승 빨강 — 엔비디아 RANGE_BASE 와 같다


def zone_gauge(x, zone, names, bubble, aria, title="", ends=None, bases=None, tip_col=None, dot_col=None, weight=400):
    """칸 막대 + 말풍선 — 엔비디아 _zone_gauge 의 사본(가이드라인 9절 `가로 막대 + 말풍선`, 한 달 범위 · 12개월 모멘텀 꼴).
    x = 말풍선 위치 %, zone = 진하게 할 칸 번호, names = [(칸 이름, 폭 %)]. 칸 바탕 = bases(기본 파랑 · 검정 · 빨강) — zone 칸 20% 밝게, 나머지 60%.
    zone 칸 이름만 굵게 그 색. 말풍선 · 점 = zone 칸 색, tip_col 을 주면 그 색(시장 상태판: 내림 값 = 파랑), dot_col 을 주면 점 테두리만 그 색.
    ends = (왼쪽, 오른쪽) 막대 바로 위 양 끝 눈금 — 말풍선이 그쪽 끝이면 숨긴다. title 이 있으면 카드 밖 `※ 제목`."""
    bases = bases or RANGE_BASE[:len(names)]
    colors = [(dk.GAUGE_BLACK if b == "#000000" else dk.lighten(b, 0.2)) if k == zone else dk.lighten(b, 0.6) for k, b in enumerate(bases)]   # 검정 지금 칸 = GAUGE_BLACK
    col, dot = (dk.lighten(tip_col, 0.2), tip_col) if tip_col else (colors[zone], bases[zone])
    dot = dot_col or dot
    x = max(0.0, min(100.0, x))
    segs = "".join(f'<span style="flex:0 0 calc({wd}% - 2px);height:6px;border-radius:3px;background:{colors[i]};"></span>' for i, (_, wd) in enumerate(names))
    end_i = len(names) - 1
    labs = "".join(f'<span style="flex:0 0 {wd}%;text-align:{"left" if i == 0 else "right" if i == end_i else "center"};font-size:{dk.TINY};line-height:20px;white-space:nowrap;'
                   f'color:{colors[i] if i == zone else NOTE};font-weight:{700 if i == zone else 400};">{esc(nm)}</span>' for i, (nm, wd) in enumerate(names))
    end_html = ""
    if ends:
        lt, rt = ("" if x < 20 else ends[0]), ("" if x > 80 else ends[1])
        st = f"position:absolute;bottom:10px;font-size:{dk.TINY};line-height:20px;color:{NOTE};white-space:nowrap;"
        end_html = f'<span style="{st}left:0;">{esc(lt)}</span><span style="{st}right:0;">{esc(rt)}</span>'
    gauge = (f'<span data-range-gauge="1" aria-label="{esc(aria)}" style="display:block;">'
             f'<span style="position:relative;display:block;height:{GAUGE_H}px;">{end_html}{_gauge_tip(x, bubble, col, dot, weight)}'
             f'<span style="position:absolute;left:0;right:0;bottom:0;display:flex;justify-content:space-between;">{segs}</span></span>'
             f'<span style="display:flex;margin-top:6px;">{labs}</span></span>')
    card = f'<span style="{dk.MULTI}margin:0 {dk.CHART_CARD_X}px;"><span style="display:block;padding:{dk.SEP_GAP - dk.VP - 1}px 12px {12 - 3}px;">{gauge}</span></span>'
    head = f'<span style="display:block;margin:0 0 {dk.CHART_TITLE_GAP}px;"><span style="font-weight:700;color:#111;font-size:{dk.NAME};">{dk.CHART_MARK}{esc(title)}</span></span>' if title else ""
    return head + card


# ── 질문 카드 안 줄 목록 · 더 보기 (미국 증시 리포트 P400 · P411 · P417 — 한국 증시 리포트 공용, 2026-11-08) ──

# 종목 · 업종 카드 안 줄 목록 = 흰 상자 없이 구분선만 · 글자 = `지수 기술지표의 방향은?` 표 글자(15/23 · 보조 13/19)
FLAT_FS, FLAT_LH, FLAT_SUB_FS, FLAT_SUB_LH = 15, 23, 13, 19   # tech_signals TABLE_FS · TABLE_LH · WHY_FS 와 같다
FLAT_BAR_H = 9   # 가로 막대 두께 (옛 10, P411)
FLAT_PAD = 10   # 줄 위아래 — 기술지표 표의 머리 줄(9 · 5)보다 넉넉하게: 막대 줄 · 두 줄(이름 + 보조) 줄이라
# 더 보기 버튼 = 카드 머리 접기 버튼(네모 외곽선 화살표, dk.emph_fold_btn)과 같은 모양 · 카드 폭 가득:
#   바탕 = 카드 바탕 20% 밝게 · 외곽선 = 카드 테두리 · 둥글기 7 · 높이 31 · 글자 · 화살표 = 검정에 카드 색 20%. 버튼 아래 ~ 카드 끝 = 카드 좌우 여백 14
MORE_GAP_TOP = 12   # 마지막 줄 ~ 버튼
MORE_END_FIX = 7    # 버튼이 카드 끝일 때 아래 여백 21 → 14


def end_fix(card_html):
    """버튼이 카드 끝이면 그 li 아래 여백 12 → 5 (버튼 아래 ~ 카드 끝 = 좌우 여백 14, Chrome 실측)."""
    return card_html.replace('<li style="list-style:none;margin:6px 0 12px;"><span data-qmore-end="1"',
                             f'<li style="list-style:none;margin:6px 0 {12 - MORE_END_FIX}px;"><span data-qmore-end="1"', 1)


def line_col(theme):
    """질문 카드 근거 줄 구분선과 같은 색 (cards.question_card bd_row)."""
    return dk.darken(dk.lighten(dk.lighten(dk.CARD_DIR[theme][1]), 0.3), 0.02)


def flat_rows(rows_html, line):
    """dk.crow · dk.bar_row 줄(흰 카드용)을 상자 없는 구분선 줄로 — 좌우 여백 0 · 모든 줄 위 구분선 · 글자 15 · 보조 13."""
    out = []
    for r in rows_html:
        r = r.replace(f"padding:{dk.SEP_GAP - dk.VP - 1}px 12px;", f"padding:{FLAT_PAD}px 0;")
        r = r.replace(dk.MULTI_SEP, "")
        head = r.index('style="') + len('style="')
        r = r[:head] + f"border-top:1px solid {line};" + r[head:]   # 첫 줄도 위 선 — 위 문장과 나눈다 (기술지표 표 머리 줄처럼)
        r = (r.replace(f"font-size:{dk.NAME};", f"font-size:{FLAT_FS}px;")
              .replace(f"font-size:{dk.CHG_SIZE};line-height:25px;", f"font-size:{FLAT_FS}px;line-height:{FLAT_LH}px;")
              .replace(f"font-size:{dk.TINY};line-height:{dk.LH_TINY};", f"font-size:{FLAT_SUB_FS}px;line-height:{FLAT_SUB_LH}px;")
              .replace(f"line-height:{dk.LH_CARD};", f"line-height:{FLAT_LH}px;"))
        r = r.replace("height:10px;background:#F1F5F9;", f"height:{FLAT_BAR_H}px;background:#fff;")   # 막대 바탕 흰색 · 두께 10 → 9
        out.append(r)
    return out


def more_details(label, more_html, theme="neutral"):
    """`○○ n개 더 보기` 버튼 + 펼칠 내용 — 테마 JS(details[data-fold])가 내용을 버튼 위로 옮기고 글자를 `접기`로 바꾼다.
    버튼 = 카드 머리 접기 버튼과 같은 모양, 카드 폭 가득 (P417)."""
    btn = dk.emph_more_style(theme)   # 강조 카드 안 더 보기 버튼 꼴 — 종목 페이지 목표가 · 의견 · 기사 더 보기와 한 곳에서 (2026-11-16)
    return (f'<details data-acc="1" data-fold="1" data-label="{esc(label)}"><summary style="cursor:pointer;list-style:none;display:block;padding-top:{MORE_GAP_TOP}px;">'
            f'<span data-qmore="1" style="{btn}"><span data-fold-label="1">{esc(label)}</span>{dk.ACC_CHEV}</span></summary>{more_html}</details>')


def rows_block(rows_html, theme="neutral"):
    """줄 목록을 질문 카드 안 구분선 줄로."""
    return f'<span style="display:block;">{"".join(flat_rows(rows_html, line_col(theme)))}</span>'


def rows_fold(rows_html, n_show, label, theme="neutral"):
    """질문 카드 안 줄 목록 — 앞 n_show 줄만 보이고 나머지는 `○○ n개 더 보기` (면 있는 버튼, P401) 안.
 P381 · P382: 평소 밖 종목 · 맨 위 업종만 보이고 나머지는 접기."""
    rows_html = flat_rows(list(rows_html), line_col(theme))
    if len(rows_html) <= n_show:
        return f'<span style="display:block;">{"".join(rows_html)}</span>'
    # 버튼 아래 ~ 카드 끝 = 좌우 여백 14 — 질문 카드 li 아래 12 · ul −9 · 카드 아래 패딩이 겹쳐 21 이 되던 것을 −7 (Chrome 360px 실측)
    return (f'<span data-qmore-end="1" style="display:block;">{"".join(rows_html[:n_show])}'
            + more_details(label, f'<span style="display:block;">{"".join(rows_html[n_show:])}</span>', theme) + "</span>")


def link_list_card(title, state, items, note, noun, shown=5):
    """원문 링크 목록 질문 카드 — 최근 공시는?(한국 정식 · 간단) · 이름이 나온 기사는?(미국 간단).
    items = [(제목, 주소, 날짜 글, 출처 글)] 전부 싣고 앞 shown 줄만 펼침, 나머지는 `○○ n건 더 보기`."""
    if not items:
        return ""
    def link(it):
        t, u = it[0], it[1]
        if len(it) > 4 and it[4]:   # 같은 글 안 카드로 — (탭, 카드 제목). 실적 공시는 원문 대신 실적 탭 카드로
            tab, card = it[4]
            return f'<span role="link" tabindex="0" data-goto-tab="{esc(tab)}" data-goto-card="{esc(card)}" style="color:#111;cursor:pointer;font-weight:400;">{esc(t)}</span>'
        return f'<a href="{esc(u)}" target="_blank" rel="noopener" style="color:#111;text-decoration:none;font-weight:400;">{esc(t)}</a>'
    rows = [dk.crow(link(it), esc(it[2]), sub=esc(it[3]) if it[3] else "", first=not i) for i, it in enumerate(items)]
    lines = [(rows_fold(rows, shown, f"{noun} {len(items) - shown}건 더 보기"), "html"), (note, "note")]
    return question_card(title, state, "neutral", "#111", lines)


def _kday(iso):
    y, m, d = iso[:10].split("-")
    return f"{int(m)}월 {int(d)}일"


_EARN_FILING = re.compile(r"(분기보고서|반기보고서|사업보고서|영업\(잠정\)실적)")


def disclosure_card(disc):
    """`최근 공시는?` — 한국 정식 · 간단 종목 기업 탭 끝. disc = [{t, d: YYYY-MM-DD, u}] 최근 7일(새것 먼저), 없으면 "".
    실적 공시(분기 · 반기 · 사업보고서 · 잠정실적)는 원문 대신 실적 탭 `회사는 돈을 더 벌고 있나?` 로 — 숫자를 그 카드에 담았다."""
    items = [(x["t"], x["u"], _kday(x["d"]), "실적 탭에 담았습니다" if _EARN_FILING.search(x["t"]) else "",
              ("실적", "회사는 돈을 더 벌고 있나?") if _EARN_FILING.search(x["t"]) else None) for x in disc or []]
    return link_list_card("최근 공시는?", _kday(disc[0]["d"]) if disc else "", items,
                          "금융감독원 전자공시(DART)에 올라온 최근 7일 공시입니다. 실적 공시는 실적 탭으로, 나머지는 원문으로 갑니다.", "공시")
