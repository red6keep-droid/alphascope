"""종목 페이지의 `왜 이런 움직임일까?` 카드 — 미국 종목이 실적 때문에 움직인 날에만 보인다. AI 0 · 새 수집 0.

    cause_card.put(html, "JBL", "2026-12-16")   # 카드를 보일 날이면 첫 질문 카드 앞에 끼운 html, 아니면 받은 html 그대로

읽는 것 = 가격 원인 판정 기록부(상태 저장소 cause-records, records/cause/us)의 그 종목 · 그 거래일 줄 하나.
보이는 조건(하나라도 아니면 카드 없음) — 판정 `명확` · 원인 `실적` · 예상 대비 방향이 그날 가격 쪽과 맞음 · 주당순이익이 회사 보도자료에 있음(`eps` 칸, cause-records/eps_doc.py) · 조정 값인지 가려짐 · 적자인데 예상보다 손실이 작은 날이 아님(`실적 호조`라 부르면 오해).
켜는 곳 = 환경 변수 CAUSE_CARD=true(저장소 변수). 꺼져 있으면 기록부를 읽지도 않는다. 기록부를 못 받거나 그날 판정이 아직이면 카드 없이 나간다 — 페이지는 그대로.
부르는 곳 = stock-radar/render_pages.detail_body(정식) · stock-quick/full_us.body(간단). 목업 = cause-records/mock_cause_card.py(같은 부품).
"""
import datetime as dt
import os
import re
import subprocess
import sys

EXP = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(EXP, "daily-report"), os.path.join(EXP, "issue_store"), EXP):
    if _p not in sys.path:
        sys.path.append(_p)
import cards as CD  # noqa: E402
import design_kit as dk  # noqa: E402
import hypo_pages as H  # noqa: E402
import state_git  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
NAME = "왜 이런 움직임일까?"
SIDES = (("up", "상승 요인"), ("down", "하락 요인"))
GRID = '<div data-cards="1" data-grid="cards" style="margin:0 0 8px;">'
BOOK = "state/cause-records:records/cause/us/{ym}.jsonl"
EPS = re.compile(r"주당순이익 (-?[\d.]+) · 예상 (-?[\d.]+)")
ADJ_NOTE = "조정 주당순이익은 회사가 일부 비용과 이익을 빼고 계산한 값입니다."
_FETCHED = []


def steps_line(steps):
    """이어지는 단계 한 줄 — 지난 단계(날짜) → 이번 단계(진하게) → 아직 안 온 절차(날짜 없음 · 연하게 `다음 절차`) 또는 날짜가 잡힌 일정(세 번째 값 2 · `다음 일정`). 단계 이름은 가운데서 줄을 바꾸지 않는다."""
    out, nxt = [], False
    for name, day, on in steps:
        word = dk.esc(f"{name} {day}".strip())
        if (not day or on == 2) and not nxt:
            word, nxt = ("다음 일정: " if day else "다음 절차: ") + word, True
        out.append(f'<span style="white-space:nowrap;{"color:#111;font-weight:700;" if on == 1 else ""}">{word}</span>')
    return f'<span style="display:block;margin:4px 0 0;font-size:14px;line-height:20px;color:{dk.SUB};">{" → ".join(out)}</span>'


def kst(at):
    """기록의 나온 때(UTC) → 카드의 `12-17 06:34`(한국 시간). 날짜만이면 `12-17`."""
    if len(at) <= 10:
        return at[5:10]
    return dt.datetime.fromisoformat(at.replace("Z", "+00:00")).astimezone(KST).strftime("%m-%d %H:%M")


def card_answer(d):
    """우측 답 — (글, 카드 테마, 글자 색). 원인이 명확하면 그 원인, 아니면 방향마다 건수."""
    if d.get("clear"):
        word, k = d["clear"]
        up = k == "up"
        return f'{"▲" if up else "▼"} {word}', "positive" if up else "negative", dk.UP if up else dk.DOWN
    n = {k: sum(r[0] == k for r in d["rows"]) for k, _ in SIDES}
    num = lambda word, v, col, ml: f'<span style="margin-left:{ml}px;color:{col};">{word}<span style="margin-left:2px;">{v}</span></span>'  # noqa: E731
    return f'<span>{num("상승", n["up"], dk.UP, 0)}{num("하락", n["down"], dk.DOWN, 6)}</span>', "neutral", "#111"   # 360 폭에서 질문과 한 줄에 놓이는 폭


def row(inner, line):
    return f'<span style="display:block;padding:{CD.FLAT_PAD}px 0;{f"border-top:1px solid {line};" if line else ""}">{inner}</span>'


def factor(r, line, end=""):
    """카드 안 요인 한 줄 — 문장 = 다른 질문 카드의 본문 크기(18/32), 아래 나온 때 + 출처 라벨 14/20, 단계가 있으면 한 줄 더. end = 줄 오른쪽 끝에 붙일 것(누르는 줄의 화살표)."""
    _, when, text, ext = r
    tags = dk.pill_row("".join(dk.pill(x, "neutral", bare=True) for x in ext["src"]))
    body = (f'<span style="display:block;font-size:{dk.STATE_SENT_FS};line-height:{dk.LH_EMPH};color:#111;word-break:keep-all;">{dk.esc(text)}</span>'
               f'<span style="display:block;margin-top:4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.SUB};">{when.replace("-", ".")} {tags}</span>'
               + (f'<span style="display:block;margin-top:4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.SUB};word-break:keep-all;">{dk.esc(ext["note"])}</span>' if ext.get("note") else "")
            + (steps_line(ext["steps"]) if ext.get("steps") else ""))
    return row(f'<span style="display:flex;align-items:center;gap:8px;"><span style="flex:1;min-width:0;">{body}</span>{end}</span>' if end else body, line)


def factor_groups(d, line):
    """묶음 제목 줄(방향 아이콘 + 굵게, 증시 분위기 카드의 `오늘 움직임`과 같은 크기) + 요인 줄. 명확한 날은 요인이 있는 쪽만."""
    out = ""
    for k, name in SIDES:
        rs = sorted((r for r in d["rows"] if r[0] == k), key=lambda r: r[1])
        if not rs and d.get("clear"):
            continue
        col = dk.UP if k == "up" else dk.DOWN
        out += (f'<span style="display:flex;align-items:center;gap:6px;padding:{CD.FLAT_PAD}px 0;margin-top:{CD.ROW_GROUP_GAP if out else 0}px;'
                f'font-size:{dk.EMPH_Q};line-height:{dk.LH_EMPH_Q};font-weight:700;color:{col};">{H.pop_icon(k)}{name}</span>')
        out += "".join(factor(r, line) for r in rs) or row(f'<span style="display:block;font-size:{dk.STATE_SENT_FS};line-height:{dk.LH_EMPH};color:{dk.SUB};">찾은 요인 없음</span>', line)
    return out


def on():
    return os.environ.get("CAUSE_CARD") == "true"


def fetch():
    """기록부 브랜치를 실행마다 한 번 새로 받는다(GitHub 실행에서만) — 판정이 이 실행이 시작된 뒤에 끝났을 수 있어 화면을 만들기 바로 앞에 받는다."""
    if _FETCHED or not os.environ.get("GITHUB_ACTIONS"):
        return
    _FETCHED.append(1)
    try:
        r = subprocess.run(["git", "-C", os.path.dirname(EXP), "fetch", "-q", "--no-tags", "--depth", "1", "state", "+cause-records:refs/remotes/state/cause-records"],
                           capture_output=True, text=True, timeout=90)
        if r.returncode:
            print(f"::warning::[cause_card] 판정 기록부 못 받음 — 카드 없이: {r.stderr.strip()[:160]}")
    except (OSError, subprocess.SubprocessError) as e:
        print(f"::warning::[cause_card] 판정 기록부 못 받음 — 카드 없이: {type(e).__name__}")


def earnings_verdict(sym, day):
    """그 종목 · 그 거래일의 카드로 쓸 판정 줄 — 보이는 조건을 모두 채운 것만, 아니면 None."""
    sym = sym.replace(".", "-")
    for r in state_git.jsonl(BOOK.format(ym=day[:7])):
        if r.get("type") != "verdict" or r.get("day") != day or str(r.get("sym")).replace(".", "-") != sym:
            continue
        mat, eps = r.get("mat") or {}, r.get("eps") or {}
        if (r.get("verdict") == "명확" and r.get("cause") == "실적" and r.get("agree") == "맞음" and mat.get("dir") in ("▲", "▼")
                and EPS.search(mat.get("how") or "") and not (mat["dir"] == "▲" and float(EPS.search(mat["how"]).group(1)) < 0) and eps.get("kind") in ("조정", "발표") and eps.get("at")):
            return r
    return None


def eps_text(act, est, adj=False):
    """실제 · 예상 주당순이익 → 한 문장. 손실이면 `주당순손실`(보이는 것은 예상보다 나쁜 날만 — earnings_verdict)."""
    pre, usd = "조정 " if adj else "", lambda v: f"{abs(v):.2f}달러"   # noqa: E731
    if act >= 0 and est >= 0:
        return f"{pre}주당순이익 {usd(act)}, 시장 예상 {usd(est)}" + ("를 넘음" if act > est else "에 못 미침")
    if act < 0 and est < 0:
        return f"{pre}주당순손실 {usd(act)}, 시장이 예상한 손실 {usd(est)}보다 큼"
    if act >= 0:
        return f"{pre}주당순이익 {usd(act)}, 시장은 {usd(est)} 손실을 예상"
    return f"{pre}주당순손실 {usd(act)}, 시장은 {usd(est)} 이익을 예상"


def card(r):
    """판정 줄 → 카드 html. 답 = ▲ 실적 호조 · ▼ 실적 부진."""
    k = "up" if r["mat"]["dir"] == "▲" else "down"
    act, est = map(float, EPS.search(r["mat"]["how"]).groups())
    adj = r["eps"]["kind"] == "조정"
    d = {"clear": ("실적 호조" if k == "up" else "실적 부진", k),
         "rows": [[k, kst(r["eps"]["at"]), eps_text(act, est, adj), {"src": ["공시"], **({"note": ADJ_NOTE} if adj else {})}]]}
    ans, theme, col = card_answer(d)
    html = CD.question_card(NAME, ans, theme, col, [(factor_groups(d, CD.line_col(theme)), "html")])
    return CD.end_fix(html).replace('<div style="', '<div data-cause-card="1" style="', 1)


def put(html, sym, day):
    """종목 화면 html 의 첫 질문 카드 앞에 카드를 끼운다. 꺼짐 · 보일 날 아님 · 오류 = 받은 html 그대로."""
    if not on():
        return html
    try:
        fetch()
        r = earnings_verdict(sym, str(day)[:10])
        if not r:
            return html
        if GRID not in html:
            print(f"::warning::[cause_card] {sym} 카드 자리를 못 찾음 — 카드 없이")
            return html
        print(f"[cause_card] {sym} {r['day']} {r['mat']['dir']} {r['mat']['how']}")
        return html.replace(GRID, GRID + card(r), 1)
    except Exception as e:  # noqa: BLE001 — 카드 하나 때문에 종목 페이지가 빠지지 않게
        print(f"::warning::[cause_card] {sym} 카드 실패 — 카드 없이: {e!r}"[:300])
        return html
