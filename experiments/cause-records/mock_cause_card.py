"""`왜 이런 움직임일까?` 질문 카드 목업 — 발행 중인 페이지의 첫 질문 카드 앞에 끼운다: 미국 증시 리포트 · 엔비디아 · 반도체 ETF(SMH) + 원인이 명확한 날의 예 둘(레너 · 자빌).

    python experiments/cause-records/mock_cause_card.py            # → output/mock_cause_{us,nvda,smh,len,jbl}.html
답 = 원인이 명확한 날(`clear`)은 그 원인(카드 색 = 방향), 아니면 `상승 n · 하락 n`(회색 카드). 명확 여부는 판정 기록부(records/cause/us)와 기사를 맞대어 손으로 적는다.
재료 = 쌓인 기록(뉴스 · 방송 · 발언 · 증권사 · 공시 · 지표)에서 상승 · 하락 방향이 붙은 것을 손으로 고름(mock_cause_card.json) — 줄 = [방향, 가장 먼저 나온 때, 문장, {출처, 단계}].
그날 미국 장 마감 전에 알려진 것만, 시간순. 같은 사건은 한 줄로 합치고 출처만 나란히.
카드 틀 = cards.question_card(안쪽은 연한 실선 줄), 팝업 = 증시 전망(issue_store/hypo_pages) 부품. 등락 = 야후 일봉. 결과 파일은 커밋하지 않는다(발행 페이지 사본).
"""
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [EXP, os.path.join(EXP, "issue_store"), os.path.join(EXP, "daily-report")]
import cards as CD  # noqa: E402
import design_kit as dk  # noqa: E402
import hypo_pages as H  # noqa: E402

NAME = "왜 이런 움직임일까?"
SIDES = (("up", "상승 요인"), ("down", "하락 요인"))
STATE = "당시 상황"   # 기록 말 `놓인 자리` — 독자 화면 이름(확정 전)
SEP = H.POP_SEP.replace(f"margin:{H.POP_SEP_GAP}px 0 {H.POP_SEP_BELOW}px", f"margin:{H.POP_SEP_BELOW}px 0")   # 두 묶음 사이 점선 — 위아래 여백 같게(증시 전망 팝업의 공용 값은 그대로)


def steps_line(steps):
    """이어지는 단계 한 줄 — 지난 단계(날짜) → 이번 단계(진하게) → 아직 안 온 절차(날짜 없음 · 연하게 `다음 절차`). 단계 이름은 가운데서 줄을 바꾸지 않는다."""
    out, nxt = [], False
    for name, day, on in steps:
        word = dk.esc(f"{name} {day}".strip())
        if not day and not nxt:
            word, nxt = "다음 절차: " + word, True
        out.append(f'<span style="white-space:nowrap;{"color:#111;font-weight:700;" if on else ""}">{word}</span>')
    return f'<span style="display:block;margin:4px 0 0;font-size:14px;line-height:20px;color:{dk.SUB};">{" → ".join(out)}</span>'


def item(when, text, ext):
    """재료 한 줄 — 문장 + 나온 때 + 출처 라벨(뉴스 · 방송 · 발언 · 증권사 · 공시 · 지표), 단계가 있으면 아래 한 줄."""
    tags = dk.pill_row("".join(dk.pill(x, "neutral", bare=True) for x in ext["src"]))
    tail = f'<span style="display:inline-block;white-space:nowrap;font-size:{dk.TINY};color:{dk.SUB};">{when.replace("-", ".")} {tags}</span>'
    return H._pop_li(dk.esc(text) + '\u2060<span style="display:inline-block;width:8px;"></span><wbr>' + tail + (steps_line(ext["steps"]) if ext.get("steps") else ""), html=True)


def side_groups(rows, first_top=False):
    """상승 재료 · 하락 재료 두 묶음 — 증시 전망 팝업과 같은 소제목 · 줄 · 점선."""
    out = ""
    for k, name in SIDES:
        rs = sorted((r for r in rows if r[0] == k), key=lambda r: r[1])
        out += H.pop_group_head(name, k, first=not out).replace(H.POP_SEP, SEP)
        out += "".join(H.art_gap(item(when, t, ext), i) for i, (_, when, t, ext) in enumerate(rs)) if rs else (
            f'<span style="display:block;margin:{dk.POP_ITEM_GAP}px 0;font-size:{dk.NAME};line-height:{dk.LH_CARD};color:{dk.SUB};">찾은 요인 없음</span>')
    return out


def state_rows(d):
    """놓인 자리 — 그날 장 시작 전에 이미 이어지던 상태(내부 판정 기록의 방향)를 방향마다 한 줄로. 요인 수에는 더하지 않는다."""
    out = ""
    for k, name in SIDES:
        ws = [w for s, w in d.get("state") or [] if s == k]
        if ws:
            body = " · ".join(f'<span style="white-space:nowrap;">{dk.esc(w)}</span>' for w in ws)
            out += (f'<span style="display:flex;align-items:flex-start;margin-top:{8 if out else 0}px;"><span style="flex:none;display:inline-flex;align-items:center;height:{dk.LH_CARD};">{H._side_pill(name[:2], k)}</span>'
                    f'<span style="min-width:0;font-size:{dk.NAME};line-height:{dk.LH_CARD};color:#111;word-break:keep-all;">{body}</span></span>')
    return out


def state_pop(d):
    """팝업의 놓인 자리 묶음 — 요인 묶음과 같은 점선 · 소제목."""
    rows = state_rows(d)
    return (H.pop_group_head(STATE, "flat", first=False).replace(H.POP_SEP, SEP) + f'<span style="display:block;margin:{dk.POP_ITEM_GAP}px 0;">{rows}</span>') if rows else ""


def chg(v):
    return f'<span style="color:{dk.UP if v > 0 else dk.DOWN};font-weight:400;white-space:nowrap;">{dk.tri_span(v > 0, 16)}{abs(v):.2f}%</span>'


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


def factor(r, line):
    """카드 안 요인 한 줄 — 문장 = 다른 질문 카드의 본문 크기(18/32), 아래 나온 때 + 출처 라벨 14/20, 단계가 있으면 한 줄 더."""
    _, when, text, ext = r
    tags = dk.pill_row("".join(dk.pill(x, "neutral", bare=True) for x in ext["src"]))
    return row(f'<span style="display:block;font-size:{dk.STATE_SENT_FS};line-height:{dk.LH_EMPH};color:#111;word-break:keep-all;">{dk.esc(text)}</span>'
               f'<span style="display:block;margin-top:4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.SUB};">{when.replace("-", ".")} {tags}</span>'
               + (steps_line(ext["steps"]) if ext.get("steps") else ""), line)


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
        out += "".join(factor(r, line) for r in rs)
    st = state_rows(d)
    if st:
        out += (f'<span style="display:flex;align-items:center;gap:6px;padding:{CD.FLAT_PAD}px 0;margin-top:{CD.ROW_GROUP_GAP}px;'
                f'font-size:{dk.EMPH_Q};line-height:{dk.LH_EMPH_Q};font-weight:700;color:#111;">{H.pop_icon("flat")}{STATE}</span>') + row(st, line)
    return out


def day_row(key, d, line):
    """지난 날 한 줄 — 날짜 · 등락, 아래 방향마다 가장 늦게 나온 요인 한 줄. 누르면 그날 요인 팝업."""
    pid = dk.news_pop_id("cause", f'{key}-{d["day"]}')
    lines = ""
    for k, name in SIDES:
        rs = sorted((r for r in d["rows"] if r[0] == k), key=lambda r: r[1])
        if rs:
            lines += f'<span style="display:flex;align-items:center;min-width:0;margin-top:4px;">{H._side_pill(name[:2], k)}{H._one_line(dk.esc(rs[-1][2]), grow=False, color=H.TL_WHY_INK)}</span>'
    chev = f'<span aria-hidden="true" style="flex:none;display:inline-flex;margin-left:4px;transform:rotate(-90deg);color:#333;">{H.CHEV14}</span>'
    head = (f'<span style="display:flex;justify-content:space-between;align-items:center;gap:12px;font-size:{CD.FLAT_FS}px;line-height:{CD.FLAT_LH}px;color:#111;">'
            f'<span style="white-space:nowrap;">{dk.esc(d["label"])} {chg(d["ret"])}</span>'
            f'{chev}</span>')
    body = f'<div data-news-pop-body="{dk.esc(pid)}" data-news-pop-title="{dk.esc(d["label"])} 상승 · 하락 요인" hidden>{side_groups(d["rows"])}{state_pop(d)}</div>'
    return f'<div data-news-pop="{dk.esc(pid)}" role="button" tabindex="0" style="cursor:pointer;padding:{CD.FLAT_PAD}px 0;border-top:1px solid {line};">{head}{lines}{body}</div>'


def card(key, c):
    t, past = c["days"][0], c["days"][1:]
    ans, theme, col = card_answer(t)
    line = CD.line_col(theme)
    body = factor_groups(t, line)
    if past:
        more = CD.more_details(f"지난 {len(past)}거래일 보기", f'<div><div style="margin-top:{CD.ROW_GROUP_GAP}px;padding:{CD.FLAT_PAD}px 0;font-size:{dk.EMPH_Q};line-height:{dk.LH_EMPH_Q};font-weight:700;color:#111;">지난 {len(past)}거래일</div>' + "".join(day_row(key, d, line) for d in past) + "</div>", theme)   # 테마 JS 가 묶음 하나를 버튼 위로 옮긴다
        body = f'<span data-qmore-end="1" style="display:block;">{body}{more}</span>'
    html = CD.question_card(NAME, ans, theme, col, [(body, "html")])
    return CD.end_fix(html).replace('<div style="', '<div data-cause-card="1" style="', 1)


GRID = '<div data-cards="1" data-grid="cards" style="margin:0 0 8px;">'
QUICK = '<div id="as-quick"'


def put(page, html):
    """발행 페이지의 첫 질문 카드 앞에 카드를 끼운다. 간단 종목(내용을 화면에서 불러옴)은 본문 맨 앞."""
    if GRID in page:
        return page.replace(GRID, GRID + html, 1)
    if QUICK in page:
        return page.replace(QUICK, html + QUICK, 1)
    sys.exit("카드 자리를 못 찾음 — 페이지 꼴이 바뀜")


def main():
    data = json.load(open(os.path.join(HERE, "mock_cause_card.json"), encoding="utf-8"))
    os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
    for key, c in data.items():
        req = urllib.request.Request(c["url"], headers={"User-Agent": "Mozilla/5.0"})
        page = urllib.request.urlopen(req, timeout=40).read().decode("utf-8")
        page = put(page, card(key, c))
        page = re.sub(r"AIza[0-9A-Za-z_\-]{35}", "__NF_FIREBASE_KEY__", page)   # 목업 서버가 보낼 때 다시 끼운다(dk.write_mock 과 같음)
        page = re.sub(r"<title>.*?</title>", f'<title>{NAME} · {dk.esc(c["title"])} — 목업</title>', page, count=1, flags=re.S)
        path = os.path.join(HERE, "output", f"mock_cause_{key}.html")
        open(path, "w", encoding="utf-8").write(page)
        print(path, len(page) // 1024, "KB")


if __name__ == "__main__":
    main()
