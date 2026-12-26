"""`왜 이런 움직임일까?` 질문 카드 목업 — 발행 중인 페이지의 첫 질문 카드 앞에 끼운다: 미국 증시 리포트 · 엔비디아 · 반도체 ETF(SMH) + 원인이 명확한 날의 예 둘(레너 · 자빌).

    python experiments/cause-records/mock_cause_card.py            # → output/mock_cause_{us,nvda,smh,len,jbl}.html
답 = 원인이 명확한 날은 그 원인(카드 색 = 방향), 아니면 `상승 n · 하락 n`(회색 카드). 명확 여부는 판정 기록부(records/cause/us)에서 읽는다(ledger_clear — 재료 장부 읽기 cause_ledger).
지금 읽는 꼴 = 종목 줄의 `명확 · 실적` + 예상 대비 방향. 지수의 발표 일정 `명확`은 기사 확인이 붙기 전이라 답으로 쓰지 않는다.
`ledger: [첫날, 끝날]` 이 있는 카드(마이크론 · 자빌 7일)는 요인 줄도 장부에서만 만든다(ledger_rows — 공시 · 증권사 줄의 문장 틀 시안). 나머지 카드의
재료 = 쌓인 기록(뉴스 · 방송 · 발언 · 증권사 · 공시 · 경제 지표 · 수급 · 증시 데이터)에서 상승 · 하락 방향이 붙은 것을 손으로 고름(mock_cause_card.json) — 줄 = [방향, 가장 먼저 나온 때, 문장, {출처, 단계}].
그날 미국 장 마감 전에 알려진 것만, 시간순. 같은 사건은 한 줄로 합치고 출처만 나란히.
카드 틀 = cards.question_card(안쪽은 연한 실선 줄), 팝업 = 증시 전망(issue_store/hypo_pages) 부품. 등락 = 야후 일봉. 결과 파일은 커밋하지 않는다(발행 페이지 사본).
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [EXP, os.path.join(EXP, "issue_store"), os.path.join(EXP, "daily-report")]
import cards as CD  # noqa: E402
import cause_ledger as LG  # noqa: E402
import design_kit as dk  # noqa: E402
import hypo_pages as H  # noqa: E402
import market_calendar as MC  # noqa: E402

sys.path.insert(0, os.path.join(EXP, "nvda-report"))
import render_html as R  # noqa: E402 — 증권사 등급 세 가지(_grade_ko)

KST = dt.timezone(dt.timedelta(hours=9))

NAME = "왜 이런 움직임일까?"
SIDES = (("up", "상승 요인"), ("down", "하락 요인"))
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
    """재료 한 줄 — 문장 + 나온 때 + 출처 라벨(뉴스 · 방송 · 발언 · 증권사 · 공시 · 경제 지표 · 수급 · 증시 데이터), 단계가 있으면 아래 한 줄."""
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


def chg(v):
    return f'<span style="color:{dk.UP if v > 0 else dk.DOWN};font-weight:400;white-space:nowrap;">{dk.tri_span(v > 0, 16)}{abs(v):.2f}%</span>'


def ledger_clear(sym, day):
    """판정 기록부의 그 종목 · 그날 줄이 `명확 · 실적`이고 예상 대비 방향이 그날 가격 쪽과 맞으면(`agree` 맞음) (답 낱말, up · down), 아니면 None.
    예상을 넘었는데 하락한 날(어긋남 — 마이크론 12-18)은 답으로 쓰지 않고 요인 줄에만 남긴다."""
    for r in LG.verdicts(sym, day, day):
        if r["verdict"] == "명확" and r["cause"] == "실적" and r["dir"] in ("▲", "▼") and r["agree"] == "맞음":
            return ("실적 호조", "up") if r["dir"] == "▲" else ("실적 부진", "down")
    return None


def kst(at):
    """기록의 나온 때(UTC) → 카드의 `12-17 06:34`(한국 시간). 날짜만이면 `12-17`."""
    if len(at) <= 10:
        return at[5:10]
    return dt.datetime.fromisoformat(at.replace("Z", "+00:00")).astimezone(KST).strftime("%m-%d %H:%M")


def usd(v):
    """달러 금액 → `630만 달러` · `1.2억 달러` · `50.5억 달러`."""
    if v >= 1e8:
        return f"{v / 1e8:,.1f}".rstrip("0").rstrip(".") + "억 달러"
    return f"{round(v / 1e4):,}만 달러"


def role_ko(role):
    """임원 거래 공시의 직함 → 최고경영자 · 최고재무책임자 · 이사 · 대주주 · 임원(그 밖)."""
    r = role.upper()
    for keys, word in ((("CEO", "CHIEF EXECUTIVE"), "최고경영자"), (("CFO", "CHIEF FINANCIAL"), "최고재무책임자"), (("이사",), "이사"), (("10% 보유자",), "대주주")):
        if any(k in r for k in keys):
            return word
    return "임원"


FORM4 = re.compile(r"^임원 거래 공시 · .+? \((.+?)\): (매수|매도) ([\d,]+)주 · 약 \$([\d.,]+)([KMB])")
ROLE_ORDER = ["최고경영자", "최고재무책임자", "대주주", "이사", "임원"]
GRADE = {"매수": 2, "보유": 1, "매도": 0}


def insider_text(rs):
    """같은 날 · 같은 쪽 임원 거래 공시들 → 한 문장(사람 수 · 주식 수 · 금액을 더함). 방향이 붙은 것 = 사전 계획에 없던 거래."""
    ms = [FORM4.match(r["text"]) for r in rs]
    ms = [m for m in ms if m]
    if not ms:
        return None
    side = ms[0].group(2)
    n = sum(int(m.group(3).replace(",", "")) for m in ms)
    amt = sum(float(m.group(4).replace(",", "")) * {"K": 1e3, "M": 1e6, "B": 1e9}[m.group(5)] for m in ms)
    roles = sorted({role_ko(m.group(1)) for m in ms}, key=ROLE_ORDER.index)
    who = roles[0] if len(ms) == 1 else f"{roles[0]} 등 {len(ms)}명" if len(roles) > 1 else f"{roles[0]} {len(ms)}명"
    return f"{who}, 사전 계획 없이 회사 주식 {n:,}주 {side} (약 {usd(amt)})"


def broker_text(r):
    """증권사 변경 한 줄 → `웰스파고, 목표가 250달러 → 200달러로 하향` · 등급이 바뀌면 `투자의견 보유 → 매수로 상향`. 증권사 이름은 기록 그대로."""
    num = lambda v: f"{v:,.2f}".rstrip("0").rstrip(".")   # noqa: E731
    word = "상향" if r["dir"] == "▲" else "하향"
    g0, g1 = R._grade_ko(r.get("from")), R._grade_ko(r.get("to"))
    parts = []
    if g0 and g1 and g0 != g1:
        parts.append(f"투자의견 {g0} → {g1}로 {'상향' if GRADE[g1] > GRADE[g0] else '하향'}")
    if r.get("pt") and r.get("pt_prior") and r["pt"] != r["pt_prior"]:
        parts.append(f"목표가 {num(r['pt_prior'])}달러 → {num(r['pt'])}달러로 {'상향' if r['pt'] > r['pt_prior'] else '하향'}")
    return f"{r['firm']}, " + (" · ".join(parts) if parts else f"투자의견 {word}")


EPS = re.compile(r"주당순이익 ([\d.\-]+) · 예상 ([\d.\-]+)")


def ledger_rows(sym, day):
    """재료 장부(cause_ledger)의 그 종목 · 그 거래일 줄 가운데 방향이 붙은 공시 · 증권사 줄 → 카드 요인 줄 [방향, 나온 때, 문장, {src}].
    실적 = 판정 기록부의 예상 대비(나온 때는 그날 실적 공시 접수 시각) · 임원 거래 = 같은 쪽을 한 줄로 · 자유 문장 공시 = 기록의 한 줄 까닭 · 증권사 = 목표가 · 등급 변경.
    틀이 없는 줄(원문 읽기 항목 · 발언)은 싣지 않는다."""
    rs = LG.rows(sym, day, day)
    side = {"▲": "up", "▼": "down"}
    out = []
    filed = min((r["at"] for r in rs if r["kind"] == "공시" and r.get("form") == "8-K" and "2.02" in r["text"]), default=None)
    for r in rs:
        if r["kind"] == "판정" and r["cause"] == "실적" and r["dir"] in side and EPS.search(r["how"] or ""):
            act, est = EPS.search(r["how"]).groups()
            tail = "를 넘음" if r["dir"] == "▲" else "에 못 미침"
            out.append([side[r["dir"]], kst(filed) if filed else day[5:], f"주당순이익 {act}달러, 시장 예상 {est}달러{tail}", {"src": ["공시"]}])
    for k in side:
        f4 = [r for r in rs if r["kind"] == "공시" and r.get("form") == "4" and r["dir"] == k]
        text = insider_text(f4)
        if text:
            out.append([side[k], kst(max(r["at"] for r in f4)), text, {"src": ["공시"]}])
    for r in rs:
        if r["kind"] == "공시" and r.get("form") != "4":
            out += [[side[x["dir"]], kst(r["at"]), x["how"], {"src": ["공시"]}] for x in r["dirs"] if x["item"] == "자유 문장" and x["dir"] in side]
        if r["kind"] == "증권사" and r["dir"] in side:
            out.append([side[r["dir"]], kst(r["at"]), broker_text(r), {"src": ["증권사"]}])
    return out


def ledger_days(sym, d0, d1):
    """장부에서만 만드는 카드의 날 목록(최신 먼저) — 거래일마다 등락(야후 일봉 종가) · 장부 요인 줄. 라벨 = 한국 시간 마감일(다음 날)."""
    import yfinance as yf
    px = yf.download(sym, start=MC.add_sessions("us", d0, -3), end=(dt.date.fromisoformat(d1) + dt.timedelta(days=3)).isoformat(), progress=False, auto_adjust=False)["Close"].squeeze()
    ret = (px.pct_change() * 100).round(2)
    days, d = [], MC.on_or_before("us", d1)
    while d >= d0:
        lab = dt.date.fromisoformat(d) + dt.timedelta(days=1)
        days.append({"day": d, "label": f"{lab.month}.{lab.day:02d}", "ret": float(ret.loc[d]), "rows": ledger_rows(sym, d)})
        d = MC.prev_session("us", d)
    return days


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
    body = f'<div data-news-pop-body="{dk.esc(pid)}" data-news-pop-title="{dk.esc(d["label"])} 상승 · 하락 요인" hidden>{side_groups(d["rows"])}</div>'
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
        if c.get("ledger"):   # 요인 줄까지 장부에서만 — 손으로 적은 줄 없음
            c["days"] = ledger_days(c["sym"], *c["ledger"])
        for d in c["days"]:
            d["clear"] = ledger_clear(c["sym"], d["day"])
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
