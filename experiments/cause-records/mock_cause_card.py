"""`왜 이런 움직임일까?` 질문 카드 목업 — 발행 중인 페이지의 첫 질문 카드 앞에 끼운다: 미국 증시 리포트 · 엔비디아 · 반도체 ETF(SMH) + 원인이 명확한 날의 예 둘(레너 · 자빌).

    python experiments/cause-records/mock_cause_card.py [카드 이름 …]   # → output/mock_cause_{us,nvda,smh,len,jbl,mu,jbl7,nvda7,crwd7,smh7,samsung7,hyundai7}.html
답 = 원인이 명확한 날은 그 원인(카드 색 = 방향), 아니면 `상승 n · 하락 n`(회색 카드). 명확 여부는 판정 기록부(records/cause/us)에서 읽는다(ledger_clear — 재료 장부 읽기 cause_ledger).
지금 읽는 꼴 = 종목 줄의 `명확 · 실적` + 예상 대비 방향. 지수의 발표 일정 `명확`은 기사 확인이 붙기 전이라 답으로 쓰지 않는다.
`ledger: [첫날, 끝날]` 이 있는 카드(마이크론 · 자빌 · 엔비디아 · 크라우드스트라이크 7일)는 요인 줄도 장부에서만 만든다(ledger_rows — 공시 · 증권사 · 발언 줄의 문장 틀 시안).
`records: [첫날, 끝날]` · `key` 가 있는 카드(미국 증시 · 반도체 · 엔비디아 · 코스피 · 한국 반도체 · 삼성전자 `기록에서만`)는 층 합친 장부 줄(cause_ledger.layered)에서 요인 줄을 만든다(record_rows — 쪽마다 5줄만 펼치고 나머지는 팝업). 단계 줄 = cause_ledger.with_steps(법안 절차 · 뒤에 오는 가장 가까운 일정).
`members` 가 있는 카드(반도체 7일)는 소속 종목들의 공시 · 증권사 줄을 모은다(member_rows). `kr` 이 있는 카드(삼성전자 · 현대차 7일)는 한국 기사 제목 기록에서 읽는다(kr_card_rows). 나머지 카드의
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
import broker_names as BN  # noqa: E402
import cause_ledger as LG  # noqa: E402
import cause_market as CM  # noqa: E402 — 발행 카드와 같은 부품
from cause_card import GRID, NAME, card_answer, factor_groups, kst, row  # noqa: E402
from cause_market import NAME_MORE, broker_text, day_row, ledger_rows  # noqa: E402
import design_kit as dk  # noqa: E402
import market_calendar as MC  # noqa: E402
import state_git  # noqa: E402


def ledger_clear(sym, day):
    """판정 기록부의 그 종목 · 그날 줄이 `명확 · 실적`이고 예상 대비 방향이 그날 가격 쪽과 맞으면(`agree` 맞음) (답 낱말, up · down), 아니면 None.
    예상을 넘었는데 하락한 날(어긋남 — 마이크론 12-18)은 답으로 쓰지 않고 요인 줄에만 남긴다."""
    for r in LG.verdicts(sym, day, day):
        if r["verdict"] == "명확" and r["cause"] == "실적" and r["dir"] in ("▲", "▼") and r["agree"] == "맞음":
            return ("실적 호조", "up") if r["dir"] == "▲" else ("실적 부진", "down")
    return None


PEOPLE_DIR = "experiments/people-radar/output/state/"


def headlines_ko(since):
    """{기사 주소: 한국어 헤드라인} — 인물 발언 실행이 만든 헤드라인(narrative.json)은 실행마다 덮어쓴다. 기록 줄에 headline_ko 칸이 생기기 전(2026-12-27 앞) 줄은 상태 브랜치의 지난 커밋에서 꺼낸다."""
    import subprocess
    ref = "state/radar-state"
    hs = subprocess.run(["git", "-C", os.path.dirname(EXP), "log", f"--since={since}", "--format=%H", ref, "--", PEOPLE_DIR + "narrative.json"], capture_output=True, text=True).stdout.split()
    state_git.show_many([f"{h}:{PEOPLE_DIR}{f}.json" for h in hs for f in ("narrative", "radar")])
    out = {}

    def walk(o, cards):
        if isinstance(o, dict):
            if o.get("url") and o.get("id") in cards:
                out.setdefault(o["url"], cards[o["id"]]["headline"])
            for v in o.values():
                walk(v, cards)
        elif isinstance(o, list):
            for v in o:
                walk(v, cards)
    for h in hs:
        n, r = (state_git.json_of(f"{h}:{PEOPLE_DIR}{f}.json") for f in ("narrative", "radar"))
        if n and r:
            walk(r, n.get("cards") or {})
    return out


def _pt_only(r):
    """투자의견은 그대로 두고 목표가만 바꾼 증권사 줄인가 — 여러 종목 · 여러 증권사로 묶을 수 있는 것."""
    g0, g1 = BN.grade_ko(r.get("grade_from")), BN.grade_ko(r.get("to"))
    return bool(r.get("pt") and r.get("pt_prior") and r["pt"] != r["pt_prior"]) and (not g0 or not g1 or g0 == g1)


def group_broker_rows(rs, names):
    """소속 종목들의 하루 치 증권사 줄 → 요인 줄. 한 증권사가 같은 쪽으로 여러 종목 목표가를 바꾸면 한 줄, 남은 것 가운데 한 종목을 여러 증권사가 바꾸면 한 줄, 그 밖 · 투자의견 변경은 종목 이름을 붙여 한 줄씩.
    나온 때 = 묶은 것 가운데 가장 이른 때."""
    side, out, left = {"▲": "up", "▼": "down"}, [], [r for r in rs if r["dir"] in ("▲", "▼")]
    word = {"▲": "상향", "▼": "하향"}
    for by in ("firm", "sym"):
        groups = {}
        for r in left:
            if _pt_only(r):
                groups.setdefault((r[by], r["dir"]), []).append(r)
        for (key, dr), g in groups.items():
            other = list(dict.fromkeys(r["sym" if by == "firm" else "firm"] for r in g))
            if len(other) < 2:
                continue
            if by == "firm":
                who = " · ".join(names[x] for x in other[:2]) + (f" 등 {len(other)}종목" if len(other) > 2 else "")
                text = f"{BN.ko(key)}, {who} 목표가 {word[dr]}"
            else:
                text = f"증권사 {len(other)}곳, {names[key]} 목표가 {word[dr]}"
            out.append([side[dr], kst(min(r["at"] for r in g)), text, {"src": ["증권사"]}])
            left = [r for r in left if r not in g]
    return out + [[side[r["dir"]], kst(r["at"]), f"{names[r['sym']]} · {broker_text(r)}", {"src": ["증권사"]}] for r in left]


def member_rows(names, day):
    """업종 카드의 하루 치 요인 줄 — 소속 종목(names = {기호: 이름})의 공시 · 실적 줄(종목 이름을 앞에)과 증권사 줄(묶음). 금액이 0 으로 적힌 아주 작은 임원 거래는 뺀다."""
    out, br = [], []
    for sym, name in names.items():
        out += [[k, when, f"{name} · {t}", ext] for k, when, t, ext in ledger_rows(sym, day, name, name, {}) if ext["src"] == ["공시"] and "(약 0만 달러)" not in t]
        br += LG.brokers(sym, day, day)   # 등급 · 목표가 변경만
    return out + group_broker_rows(br, names)


def member_names(syms):
    """기호 목록 → {기호: 한글 이름} — 종목 이름표(ref/quick_ref.json), 표에 없는 해외 회사는 NAME_MORE."""
    us = json.load(open(os.path.join(EXP, "ref", "quick_ref.json"), encoding="utf-8"))["us"]
    return {s: (us.get(s) or {}).get("ko") or NAME_MORE[s] for s in syms}


def ledger_days(sym, d0, d1, name, en, members=None):
    """장부에서만 만드는 카드의 날 목록(최신 먼저) — 거래일마다 등락(야후 일봉 종가) · 장부 요인 줄. 라벨 = 한국 시간 마감일(다음 날). members = 업종 카드의 소속 종목 기호."""
    import yfinance as yf
    px = yf.download(sym, start=MC.add_sessions("us", d0, -3), end=(dt.date.fromisoformat(d1) + dt.timedelta(days=3)).isoformat(), progress=False, auto_adjust=False)["Close"].squeeze()
    ret = (px.pct_change() * 100).round(2)
    names = member_names(members) if members else None
    ko = {} if members else headlines_ko((dt.date.fromisoformat(d0) - dt.timedelta(days=2)).isoformat())
    days, d = [], MC.on_or_before("us", d1)
    while d >= d0:
        lab = dt.date.fromisoformat(d) + dt.timedelta(days=1)
        days.append({"day": d, "label": f"{lab.month}.{lab.day:02d}", "ret": float(ret.loc[d]), "rows": member_rows(names, d) if names else ledger_rows(sym, d, name, en, ko)})
        d = MC.prev_session("us", d)
    return days


def threads(key):
    """며칠 잇기 시험 답(output/threads_{key}.json — AI 가 줄마다 붙인 일 번호 · 거름을 지난 단계). 없으면 빈 것. 시험 파일이라 커밋하지 않는다."""
    out = {}
    for k in dict.fromkeys(("us", key.lower())):   # 시장 층 줄은 시장 카드의 답을 함께 쓴다
        p = os.path.join(HERE, "output", f"threads_{k}.json")
        if os.path.exists(p):
            out.update(json.load(open(p, encoding="utf-8")))
    return out


def kr_days(sym, d0, d1, who, alias):
    """한국 종목 카드의 날 목록(최신 먼저) — 등락 = 야후 일봉 종가, 요인 줄 = kr_card_rows(기사 제목 기록)."""
    import cause_kr_daily as K
    import kr_card_rows as KR
    import yfinance as yf
    px = yf.download(sym, start=MC.add_sessions("kr", d0, -3), end=(dt.date.fromisoformat(d1) + dt.timedelta(days=3)).isoformat(), progress=False, auto_adjust=False)["Close"].squeeze()
    ret = (px.pct_change() * 100).round(2)
    got = KR.rows(K.Book(sorted({d0[:7], d1[:7]})).hl, who, alias, d0, d1)
    days, d = [], MC.on_or_before("kr", d1)
    while d >= d0:
        days.append({"day": d, "label": f"{int(d[5:7])}.{d[8:]}", "ret": float(ret.loc[d]), "rows": got.get(d, [])})
        d = MC.prev_session("kr", d)
    return days


def card(key, c):
    t, past = c["days"][0], c["days"][1:]
    if t.get("fold"):
        return CM.market_card(key, c["days"])
    ans, theme, col = card_answer(t)
    line = CD.line_col(theme)
    body = factor_groups(t, line)
    if c.get("note"):   # 무엇을 모은 줄인지 — 업종 카드
        body = row(f'<span style="display:block;font-size:{dk.STATE_SENT_FS};line-height:{dk.LH_EMPH};color:#111;word-break:keep-all;">{dk.esc(c["note"])}</span>', "") + body
    if past:
        more = CD.more_details(f"지난 {len(past)}거래일 보기", f'<div><div style="margin-top:{CD.ROW_GROUP_GAP}px;padding:{CD.FLAT_PAD}px 0;font-size:{dk.EMPH_Q};line-height:{dk.LH_EMPH_Q};font-weight:700;color:#111;">지난 {len(past)}거래일</div>' + "".join(day_row(key, d, line) for d in past) + "</div>", theme)   # 테마 JS 가 묶음 하나를 버튼 위로 옮긴다
        body = f'<span data-qmore-end="1" style="display:block;">{body}{more}</span>'
    out = CD.question_card(NAME, ans, theme, col, [(body, "html")])
    return CD.end_fix(out).replace('<div style="', '<div data-cause-card="1" style="', 1)


QUICK = '<div id="as-quick"'


def put(page, html):
    """발행 페이지의 첫 질문 카드 앞에 카드를 끼운다. 간단 종목(내용을 화면에서 불러옴)은 본문 맨 앞."""
    if GRID in page:
        return page.replace(GRID, GRID + html, 1)
    if QUICK in page:
        return page.replace(QUICK, html + QUICK, 1)
    sys.exit("카드 자리를 못 찾음 — 페이지 꼴이 바뀜")


OPEN_JS = "<script>addEventListener('load',function(){setTimeout(function(){var c=document.querySelector('[data-cause-card]');if(c)scrollTo(0,c.getBoundingClientRect().top+scrollY-80);},600);});</script>"


def main():
    data = json.load(open(os.path.join(HERE, "mock_cause_card.json"), encoding="utf-8"))
    os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
    for key in sys.argv[1:] or data:   # 카드 이름을 주면 그것만 — 나눠서 동시에 돌릴 수 있게
        c = data[key]
        if c.get("ledger"):   # 요인 줄까지 장부에서만 — 손으로 적은 줄 없음
            c["days"] = ledger_days(c["sym"], *c["ledger"], c["name"], c["en"], c.get("members"))
        if c.get("records"):   # 요인 줄을 층 합친 장부에서만 — 시장 · 업종 · 종목 세 장
            d0, d1 = c["records"]
            if c["key"] in CM.MARKETS:   # 증시 리포트 두 장 = 발행 코드 그대로 — 지난 거래일은 날마다의 파일에서
                html, files = CM.build(c["key"], d1)
                os.makedirs(os.path.join(HERE, "output", c["key"]), exist_ok=True)
                for d, t in files.items():
                    open(os.path.join(HERE, "output", c["key"], f"{d}.json"), "w", encoding="utf-8").write(t)
            else:
                c["days"] = CM.record_days(c["key"], c["sym"], d0, d1, c["name"], c.get("en", ""), c.get("down", False),
                                           headlines_ko((dt.date.fromisoformat(d0) - dt.timedelta(days=2)).isoformat()), threads(c["key"]))
        if c.get("kr"):
            c["days"] = kr_days(c["sym"], *c["kr"], c["who"], c["alias"])
        for d in c["days"]:
            d["clear"] = None if c.get("kr") else ledger_clear(c.get("key", c["sym"]), d["day"])
        req = urllib.request.Request(c["url"], headers={"User-Agent": "Mozilla/5.0"})
        page = urllib.request.urlopen(req, timeout=40).read().decode("utf-8")
        html = html if c.get("records") and c["key"] in CM.MARKETS else card(key, c)
        if c.get("open"):   # 목업에서만 — 펼친 채로, 화면이 카드 자리에서 시작
            html = html.replace('<details data-acc="1">', '<details data-acc="1" open>', 1) + OPEN_JS
        if c.get("records"):
            html += "<script>window.NF_CAUSE_BASE='/cause-records/output/';</script><script>" + open(os.path.join(HERE, "cause_card.js"), encoding="utf-8").read() + "</script>"
        page = put(page, html)
        page = re.sub(r"AIza[0-9A-Za-z_\-]{35}", "__NF_FIREBASE_KEY__", page)   # 목업 서버가 보낼 때 다시 끼운다(dk.write_mock 과 같음)
        page = re.sub(r"<title>.*?</title>", f'<title>{NAME} · {dk.esc(c["title"])} — 목업</title>', page, count=1, flags=re.S)
        path = os.path.join(HERE, "output", f"mock_cause_{key}.html")
        open(path, "w", encoding="utf-8").write(page)
        print(path, len(page) // 1024, "KB")


if __name__ == "__main__":
    main()
