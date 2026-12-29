"""`왜 이런 움직임일까?` 설명 팝업의 `이어진 과정` 단계 디자인 시안 모음 — 같은 실제 예 셋을 시안마다 그려 견준다.

    python experiments/cause-records/mock_cause_steps.py   # → output/mock_cause_steps.html
1안 = 지금 발행 코드(cause_market.step_cards) 그대로. 고른 시안은 step_cards 로 옮긴다. 결과 파일은 커밋하지 않는다.
단계 = [이름, 한국 날짜, 0 지난 단계 · 1 가장 최근 단계 · 2 날짜가 잡힌 다음 일정], 날짜가 없으면 다음 절차 (cause_ledger.with_steps 와 같은 꼴).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import cause_market as CM  # noqa: E402
import design_kit as dk  # noqa: E402

EX = [("미중 무역휴전 6개월 연장", [["연장 기대 표명", "12.16", 0], ["연장 조건 제시", "12.18", 0], ["6개월 연장 발표", "12.24", 1]]),
      ("미 상원, 중국 AI 반도체 수출 통제 법안 통과", [["상원 통과", "12.21", 0], ["하원 통과", "12.22", 1], ["대통령 서명", "", 0]]),
      ("연준 1월 및 3월 추가 금리 인상 전망", [["연준 기준금리 결정", "1.28", 2, "solo"]])]
INK, LINE, SOFT, MID = "#111", "#E2E8F0", "#F8FAFC", "#94A3B8"
T14 = f"font-size:{dk.TINY};line-height:{dk.LH_TINY};"
ahead = lambda s: s[2] == 2 or not s[1]   # noqa: E731
word = lambda s: "다음 일정" if s[1] else "다음 절차"   # noqa: E731


def svg(path, w=16, h=16, color=MID, sw=2):
    return (f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" aria-hidden="true" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round" style="display:block;flex:none;">{path}</svg>')


RIGHT = svg('<path d="M2 8h12M9 3l5 5-5 5"/>')


def head(t):
    return f'<span style="display:block;font-size:15px;line-height:22px;font-weight:700;color:#111;">{t}</span>'


def date_or(s):
    """날짜 자리 — 다음 단계는 `다음 일정 1.28` · `다음 절차`. 단계가 그것 하나면(소제목이 이미 `다음 일정`) 날짜만."""
    if len(s) > 3:
        return s[1]
    return f"{word(s)} {s[1]}".strip() if ahead(s) else s[1]


def words_in(t):
    """좁은 가로 칸의 단계 이름 — 낱말 가운데에서 줄을 바꾸지 않는다."""
    return " ".join(f'<span style="white-space:nowrap;">{dk.esc(w)}</span>' for w in t.split())


def now(s):
    return s[2] == 1


def d_now(steps):
    return CM.step_cards([s[:3] for s in steps], lambda t: "")


def d_across(steps):
    """가로 카드 + 오른쪽 화살표."""
    out = []
    for s in steps:
        box = f"border:1px dashed {MID};background:#fff;" if ahead(s) else "border:1px solid #475569;background:#fff;" if now(s) else f"border:1px solid {LINE};background:{SOFT};"
        out.append(f'<div style="flex:1 1 0;min-width:0;padding:10px 6px;border-radius:10px;text-align:center;word-break:normal;{box}">'
                   f'<div style="{T14}color:{dk.SUB};">{date_or(s)}</div><div style="margin-top:4px;font-size:17px;line-height:24px;color:{INK if now(s) else "#333"};{"font-weight:700;" if now(s) else ""}">{words_in(s[0])}</div></div>')
    return '<div style="display:flex;align-items:stretch;gap:4px;">' + f'<div style="display:flex;align-items:center;">{RIGHT}</div>'.join(out) + "</div>"


def d_band(steps):
    """화살표 모양 띠가 맞물림."""
    out, n = [], len(steps)
    for i, s in enumerate(steps):
        left = "0 0" if i == 0 else "0 0,12px 50%,0 100%"
        shape = f"polygon({left},calc(100% - 12px) 0,100% 50%,calc(100% - 12px) 100%{',0 100%' if i == 0 else ''})"
        if i:
            shape = "polygon(0 0,calc(100% - 12px) 0,100% 50%,calc(100% - 12px) 100%,0 100%,12px 50%)"
        bg, ink, sub = ("#334155", "#fff", "#E2E8F0") if now(s) else ("#F1F5F9", dk.SUB, dk.SUB) if ahead(s) else ("#DCE3EC", "#333", "#4B5563")
        out.append(f'<div style="flex:1 1 0;min-width:0;margin-left:{-8 if i else 0}px;padding:10px 14px 10px {20 if i else 12}px;background:{bg};clip-path:{shape};word-break:normal;">'
                   f'<div style="{T14}color:{sub};">{date_or(s)}</div><div style="margin-top:2px;font-size:17px;line-height:23px;color:{ink};{"font-weight:700;" if now(s) else ""}">{words_in(s[0])}</div></div>')
    return f'<div style="display:flex;align-items:stretch;{"max-width:60%;" if n == 1 else ""}">' + "".join(out) + "</div>"


def d_line(steps):
    """세로 선 + 점, 선 끝에 화살촉."""
    out = ""
    for i, s in enumerate(steps):
        dot = (f"border:2px dashed {MID};background:#fff;" if ahead(s) else "background:#111;border:2px solid #111;" if now(s) else f"background:{MID};border:2px solid {MID};")
        last = i == len(steps) - 1
        rail = "" if last else (f'<span style="flex:1 1 auto;width:0;margin-top:4px;border-left:2px {"dashed" if ahead(steps[i + 1]) else "solid"} #CBD5E1;"></span>'
                                f'<span style="margin:-7px 0 3px;">{svg("<path d=&quot;M2 2l5 5 5-5&quot;/>".replace("&quot;", chr(34)), 14, 9)}</span>')
        out += (f'<div style="display:flex;gap:12px;"><div style="flex:none;width:14px;display:flex;flex-direction:column;align-items:center;"><span style="flex:none;box-sizing:border-box;width:12px;height:12px;margin-top:8px;border-radius:50%;{dot}"></span>{rail}</div>'
                f'<div style="flex:1 1 auto;min-width:0;padding-bottom:{0 if last else 18}px;"><div style="font-size:19px;line-height:28px;color:{INK if now(s) else "#333"};{"font-weight:700;" if now(s) else ""}">{dk.esc(s[0])}</div>'
                f'<div style="{T14}color:{dk.SUB};">{date_or(s)}</div></div></div>')
    return out


def d_number(steps):
    """번호 원 + 카드 한 장 안의 줄."""
    out = ""
    for i, s in enumerate(steps):
        c = f"background:#fff;border:1px dashed {MID};color:{dk.SUB};" if ahead(s) else "background:#334155;border:1px solid #334155;color:#fff;" if now(s) else f"background:#fff;border:1px solid {MID};color:#333;"
        out += (f'<div style="display:flex;align-items:center;gap:12px;padding:11px 0;{"border-top:1px solid " + LINE + ";" if i else ""}">'
                f'<span style="flex:none;box-sizing:border-box;width:26px;height:26px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:14px;line-height:1;{c}">{i + 1}</span>'
                f'<span style="flex:1 1 auto;min-width:0;font-size:19px;line-height:28px;color:{INK if now(s) else "#333"};{"font-weight:700;" if now(s) else ""}">{dk.esc(s[0])}</span><span style="flex:none;{T14}color:{dk.SUB};">{date_or(s)}</span></div>')
    return f'<div style="padding:3px 14px;border:1px solid {LINE};border-radius:10px;background:{SOFT};">{out}</div>'


def d_stairs(steps):
    """한 칸씩 들어가며 내려가는 카드 + 꺾인 화살표."""
    out = ""
    for i, s in enumerate(steps):
        box = f"border:1px dashed {MID};background:#fff;" if ahead(s) else "border:1px solid #475569;background:#fff;" if now(s) else f"border:1px solid {LINE};background:{SOFT};"
        turn = f'<span style="flex:none;width:24px;margin-top:-4px;">{svg("<path d=" + chr(34) + "M7 0v14a4 4 0 0 0 4 4h9M16 13.5l4.5 4.5-4.5 4.5" + chr(34) + "/>", 24, 26)}</span>' if i else ""
        out += (f'<div style="display:flex;align-items:center;gap:4px;margin:{8 if i else 0}px 0 0 {max(0, i - 1) * 24}px;">{turn}<div style="flex:1 1 auto;min-width:0;display:flex;align-items:center;justify-content:space-between;gap:10px;padding:9px 12px;border-radius:10px;{box}">'
                f'<span style="font-size:19px;line-height:28px;color:{INK if now(s) else "#333"};{"font-weight:700;" if now(s) else ""}">{dk.esc(s[0])}</span><span style="flex:none;{T14}text-align:right;color:{dk.SUB};">{date_or(s)}</span></div></div>')
    return out


def d_pills(steps):
    """알약과 화살표가 글처럼 이어지고 자리가 모자라면 다음 줄로."""
    out = []
    for i, s in enumerate(steps):
        c = f"border:1px dashed {MID};background:#fff;color:{dk.SUB};" if ahead(s) else "border:1px solid #334155;background:#334155;color:#fff;" if now(s) else f"border:1px solid #CBD5E1;background:{SOFT};color:#333;"
        chip = f'<span style="display:inline-flex;align-items:baseline;gap:6px;padding:6px 13px;border-radius:999px;white-space:nowrap;font-size:17px;line-height:24px;{c}">{dk.esc(s[0])}<span style="font-size:14px;opacity:.85;">{date_or(s)}</span></span>'
        out.append(f'<span style="display:inline-flex;align-items:center;gap:6px;">{RIGHT if i else ""}{chip}</span>')
    return '<div style="display:flex;flex-wrap:wrap;align-items:center;gap:10px 6px;">' + "".join(out) + "</div>"


def d_focus(steps):
    """가장 최근 단계만 크게 — 지난 단계는 위에 한 줄, 다음 단계는 아래에."""
    past, cur, nxt = [s for s in steps if not ahead(s) and not now(s)], next((s for s in steps if now(s)), None), [s for s in steps if ahead(s)]
    arrow = f' <span style="display:inline-block;vertical-align:-3px;margin:0 3px;">{RIGHT}</span> '
    out = f'<div style="padding:9px 14px;font-size:16px;line-height:24px;color:{dk.SUB};">' + arrow.join(f'<span style="white-space:nowrap;">{dk.esc(s[0])} {s[1]}</span>' for s in past) + arrow + "</div>" if past else ""
    if cur:
        out += f'<div style="padding:13px 14px;background:#fff;border-top:1px solid {LINE};border-bottom:1px solid {LINE};"><div style="{T14}color:{dk.SUB};">{cur[1]}</div><div style="font-size:22px;line-height:30px;font-weight:700;color:{INK};">{dk.esc(cur[0])}</div></div>'
    out += "".join(f'<div style="display:flex;align-items:center;gap:8px;padding:9px 14px;font-size:17px;line-height:26px;color:#333;">{RIGHT}<span style="{T14}color:{dk.SUB};">{word(s)}</span><span>{dk.esc(s[0])}</span><span style="margin-left:auto;{T14}color:{dk.SUB};">{s[1]}</span></div>' for s in nxt)
    return f'<div style="overflow:hidden;border:1px solid {LINE};border-radius:10px;background:{SOFT};">{out}</div>'


PLANS = [("1안", "세로 카드 + 아래 화살표 (지금 모양)", d_now), ("2안", "가로 카드 + 오른쪽 화살표", d_across), ("3안", "맞물린 화살표 띠", d_band), ("4안", "세로 선 + 점", d_line),
         ("5안", "번호 줄", d_number), ("6안", "계단 카드 + 꺾인 화살표", d_stairs), ("7안", "알약 + 화살표", d_pills), ("8안", "최근 단계 크게", d_focus)]


def main():
    body = ""
    for no, name, draw in PLANS:
        pops = "".join(f'<div style="box-sizing:border-box;width:100%;max-width:400px;margin:0 0 16px;padding:18px 20px 20px;border:1px solid #CBD5E1;border-radius:12px;background:#fff;">'
                       f'<div style="margin:0 0 14px;font-size:19px;line-height:28px;font-weight:700;color:#111;">{dk.esc(t)}</div>{head(word(st[0]) if ahead(st[0]) else "이어진 과정")}<div style="margin-top:14px;">{draw(st)}</div></div>' for t, st in EX)
        body += f'<section data-step-plan="{no}" style="margin:0 0 44px;"><h2 style="margin:0 0 14px;font-size:22px;line-height:30px;font-weight:700;color:#111;">{no} · {name}</h2><div style="display:flex;flex-wrap:wrap;gap:0 20px;">{pops}</div></section>'
    print(dk.write_mock(f'<div style="padding:16px 0;">{body}</div>', os.path.join(HERE, "output", "mock_cause_steps.html"), "이어진 과정 단계 디자인 시안 8개"))


if __name__ == "__main__":
    main()
