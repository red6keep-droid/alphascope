"""목업 — 엔비디아 리포트 근거 줄 대조군 이름 `일반적인 날` → 이름 · 기간 · 날 수 (개선 6-49, 헌법 제1조 6항).

발행 코드(render_html.overheat_lines · bollinger_lines · _state_card)로 `과열 신호는?` · `한 달간 변화 범위는?` 두 카드를 그리고,
근거 줄 대조군 말만 `지금` · `A안` · `B안` 으로 바꿔 세로로 놓는다 → output/mock_control_name.html.
통계 = static/history_stats.json(엔비디아 전체 기간, 실제 값). 카드 값(RSI · 범위)은 예시. 읽기만 · AI 0.
    python experiments/nvda-report/mock_control_name.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [EXP, os.path.join(EXP, "stock-radar"), HERE]
import design_kit as dk  # noqa: E402
import render_pages as RP  # noqa: E402

R = RP.R
ST = json.load(open(os.path.join(HERE, "static", "history_stats.json"), encoding="utf-8"))
Y0, DAYS = ST["from"][:4], ST["days"]


def variants(card):
    """근거 줄 `일반적인 날 59%` → A · B."""
    a = re.sub(r"일반적인 날 (\d+%)", rf"전체 거래일 \1 · {Y0}년부터 {DAYS:,}일", card)
    b = re.sub(r"일반적인 날 (\d+%)", r"같은 기간 엔비디아 전체 거래일 \1", card)
    return card, a, b


def _label(name, what):
    return (f'<div style="margin:26px 0 8px;font-size:16px;line-height:24px;color:#111;"><b style="color:#7C3AED;">{name}</b>'
            f'<span style="color:#6B7280;"> — {what}</span></div>')


def _head(t):
    return f'<div style="margin:40px 0 0;font-size:20px;line-height:28px;font-weight:700;color:#111;">{t}</div>'


def main():
    wrap = '<div data-cards="1" data-grid="cards" style="margin:0 0 8px;">{}</div>'
    oh = {"active": ["rsi80"], "values": {"rsi80": 82.6, "ma200_40": 31.0, "ret20_25": 18.0}, "stats": ST}
    heat = R._state_card("과열 신호는?", "1개 조건 해당", "neutral", R.MUTED, R.overheat_lines(oh), "", tip=R.overheat_rule(oh), below_notes=True)   # 근거 뜻 = 이름 아래 작은 회색 줄(업계상황 카드와 같게)
    bb = {"pctb": 1.08, "lower": 171.0, "upper": 196.0, "ma20": 183.5, "close": 198.4, "state": "상단 도달", "days": 1, "stats": ST}
    boll = R._state_card("한 달간 변화 범위는?", R.BOLL_STATE_KO.get(bb["state"], "범위 안"), "neutral", R.MUTED, R.bollinger_lines(bb), "", tip=R.bollinger_rule(bb), fold=False, below_notes=True)
    h0, ha, hb = variants(heat)
    b0, ba, bbb = variants(boll)
    body = (dk.muted(f"엔비디아 리포트 두 카드의 근거 줄 `20일 뒤 오른 비율` · `60일 뒤 오른 비율` 오른쪽 비교 말입니다. 비교 대상은 엔비디아 {Y0}년 ~ {ST['to'][:4]}년 전체 거래일 {DAYS:,}일입니다. "
                     "같은 통계를 쓰는 판정 줄은 11-28 에 `같은 기간 엔비디아 전체 거래일` 로 이미 바뀌었고, 이 근거 줄만 남았습니다. 카드 값(RSI 82.6 · 범위)은 예시, 통계는 실제 값입니다.")
            + _head("1. 과열 신호는?")
            + _label("지금", "`일반적인 날`") + wrap.format(h0)
            + _label("A안 (추천)", f"`전체 거래일 59% · {Y0}년부터 {DAYS:,}일` — 이름 · 기간 · 날 수(헌법 제1조 6항 · 증시 전망 카드와 같은 꼴)") + wrap.format(ha)
            + _label("B안", "`같은 기간 엔비디아 전체 거래일 59%` — 판정 줄과 같은 말, 날 수 없음") + wrap.format(hb)
            + _head("2. 한 달간 변화 범위는? (상단 · 하단에 도달한 날만 근거 줄)")
            + _label("지금", "`일반적인 날`") + wrap.format(b0)
            + _label("A안 (추천)", "1 과 같은 말") + wrap.format(ba)
            + _label("B안", "1 과 같은 말") + wrap.format(bbb))
    out = os.path.join(HERE, "output", "mock_control_name.html")
    print(dk.write_mock(body, out, "엔비디아 리포트 대조군 이름 시안"))


if __name__ == "__main__":
    main()
