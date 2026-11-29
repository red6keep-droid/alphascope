"""시장 상태판 — 목업. 계산 · 카드는 발행과 같은 experiments/market_state.py, 자료만 검증 저장소(data/store)에서 읽는다.

    .venv/bin/python experiments/market-state/mock_state.py
→ output/mock_state_detail.html (미국 · 한국 증시 리포트 오늘 탭 끝 `큰 흐름` 구획)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "output")
sys.path.insert(0, os.path.join(ROOT, "experiments"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "issue_store"))
import design_kit as dk  # noqa: E402
import market_state as MS  # noqa: E402
from normal_range import load_close  # noqa: E402


def market(mk):
    c = load_close(MS.SYM[mk])
    asia = None
    if mk == "kr":
        asia = {}
        for s, nm in MS.ASIA.items():
            f = load_close(s)
            asia[nm] = f[f.index < c.index[-1]] if f is not None else None
    return MS.compute(mk, c, load_close("^VIX"), asia)


def guide_box(title, html):
    return (f'<div style="margin:0 0 20px;padding:6px 14px 10px;border:1px dashed #94A3B8;border-radius:8px;background:#fff;">'
            f'<div style="padding:6px 0 8px;font-size:14px;line-height:20px;font-weight:700;color:#334155;">목업 안내 — {MS.esc(title)}</div>'
            f'<div style="font-size:14px;line-height:20px;color:{dk.SUB};">{html}</div></div>')


def main():
    os.makedirs(OUT, exist_ok=True)
    us, kr = market("us"), market("kr")
    place = guide_box("놓일 자리", "미국 · 한국 증시 리포트 오늘 탭 맨 끝 `큰 흐름` 구획. 홈에는 범위가 바뀐 날에만 `오늘 달라진 것` 한 줄(그 기능 확정 때).")
    body = ('<div data-head-title="시장 상태판">'
            + dk.muted(f"숫자는 {MS.md(us['asof'])} 종가로 계산했습니다. 점선 상자는 목업에서만 보입니다.")
            + '<a id="us"></a>' + dk.section(f"{MS.SECTION} — 미국 증시", MS.C.cards_grid(MS.card(us)), line=False)
            + '<a id="kr"></a>' + dk.section(f"{MS.SECTION} — 한국 증시", MS.C.cards_grid(MS.card(kr)), line=False)
            + place + '</div>')
    print(dk.write_mock(body, os.path.join(OUT, "mock_state_detail.html"), "시장 상태판 — 고점에서 얼마나 내려왔나?"))


if __name__ == "__main__":
    main()
