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


def market(mk):
    """발행과 같은 계산 — 야후 일봉 전체(검증 저장소 일봉은 11-27 에서 멈춰 큰 하락 상태가 안 나와 live 를 쓴다)."""
    return MS.live(mk)


def mood_regime(m):
    """카드 답(상승 추세 · 단기 조정 · 조정장 · 불안 국면) — 리포트 analyze.market_mood 와 같은 규칙, 미국만."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("daily_analyze", os.path.join(ROOT, "experiments", "daily-report", "analyze.py"))
    sys.path.insert(0, os.path.join(ROOT, "experiments", "daily-report"))
    A = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(A)
    vix = MS.fetch("^VIX")
    return A.market_mood({"^GSPC": list(m["c"].values), "^VIX": list(vix.values)})


def big_group_card(title, ans, theme, ink, m, first):
    """분위기 카드 안 `큰 흐름` 묶음만 — 리포트 _mood_merged 의 ③ 과 같은 줄 순서(머리 줄 → 첫 문단 → 큰 흐름 문장 → 2년 그래프 → 근거 줄)."""
    g = MS.mood_group(m)
    lines = [g[1][:4] + ("bold",)] + ([(first, "plain")] if first else []) + [(MS.mood_big_sentence(m), "rich"), g[0]] + [x + ("small",) for x in g[2:]]
    return MS.marks(MS.C.question_card(title, ans, theme, ink, lines, opened=True))


def guide_box(title, html):
    return (f'<div style="margin:0 0 20px;padding:6px 14px 10px;border:1px dashed #94A3B8;border-radius:8px;background:#fff;">'
            f'<div style="padding:6px 0 8px;font-size:14px;line-height:20px;font-weight:700;color:#334155;">목업 안내 — {MS.esc(title)}</div>'
            f'<div style="font-size:14px;line-height:20px;color:{dk.SUB};">{html}</div></div>')


def main():
    os.makedirs(OUT, exist_ok=True)
    us, kr = market("us"), market("kr")
    mood = mood_regime(us)
    kind = {"상승 추세": ("positive", dk.UP), "단기 조정": ("neutral", "#111"), "조정장": ("negative", dk.DOWN), "불안 국면": ("uncertain", "#92400E")}
    th, ink = kind.get(mood["regime"], ("neutral", "#111"))
    ph = mood["pct_from_high"]
    where = "1년 최고가 근처" if ph > -0.5 else f"1년 최고가보다 {abs(ph):.1f}% 아래"
    first = f"1년 고점과 200일 평균으로 보면 S&P 500은 {where}이고, 200일 평균 가격보다 {'위' if mood['above_ma200'] else '아래'}에 있습니다."
    what = guide_box("고친 것 — 근거 줄 두 개",
                     "· `지난 큰 하락과 견준 깊이` : 값 한 줄(`34번 중 5번째`) · 뜻은 `1997년부터의 큰 하락` 만<br>"
                     "· `지난 비슷한 하락의 회복` : 값 한 줄(`8개월 ~ 3년 9개월`) · 뜻은 `40% 넘게 빠진 지난 5번` 만<br>"
                     "· `바닥에서 고점 회복까지` · `비교 대상 : … 전체 거래일` 줄 뺌<br>"
                     "· 비교 기간은 미국 1990년 · 한국 1997년부터(고치기 전 미국은 1928년부터 · 더 깊었던 해 31개)")
    place = guide_box("놓일 자리", "미국 · 한국 증시 리포트 오늘 탭 `증시 분위기는?` 카드 안 `큰 흐름` 묶음. 목업은 그 묶음만 그렸고, 카드 위쪽 `오늘` · `최근 흐름` 묶음은 리포트 그대로입니다.")
    body = ('<div data-head-title="증시 분위기 카드 · 지난 큰 하락과 견준 깊이">'
            + dk.muted(f"숫자는 {MS.md(us['asof'])} 종가로 계산했습니다. 점선 상자는 목업에서만 보입니다.")
            + what
            + '<a id="us"></a>' + dk.section("미국 증시 분위기 — 큰 흐름 묶음", MS.C.cards_grid(big_group_card("미국 증시 분위기는?", mood["regime"], th, ink, us, first)), line=False)
            + '<a id="kr"></a>' + dk.section("한국 증시 분위기 — 큰 흐름 묶음", MS.C.cards_grid(big_group_card("한국 증시 분위기는?", "큰 하락" if kr["big"] else "흔한 범위", "negative" if kr["big"] else "neutral", dk.DOWN if kr["big"] else "#111", kr, "")), line=False)
            + place + '</div>')
    print(dk.write_mock(body, os.path.join(OUT, "mock_state_detail.html"), "증시 분위기 카드 — 지난 큰 하락과 견준 깊이"))


if __name__ == "__main__":
    main()
