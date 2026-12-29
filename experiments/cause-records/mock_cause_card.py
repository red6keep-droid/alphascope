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
import html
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
from cause_card import NAME, SIDES, card_answer, factor, factor_groups, kst, row, steps_line  # noqa: E402 — 발행 카드와 같은 부품
import design_kit as dk  # noqa: E402
import hypo_pages as H  # noqa: E402
import market_calendar as MC  # noqa: E402
import price_source as PS  # noqa: E402
import state_git  # noqa: E402

sys.path.insert(0, os.path.join(EXP, "nvda-report"))
import render_html as R  # noqa: E402 — 증권사 등급 세 가지(_grade_ko)

SEP = H.POP_SEP.replace(f"margin:{H.POP_SEP_GAP}px 0 {H.POP_SEP_BELOW}px", f"margin:{H.POP_SEP_BELOW}px 0")   # 두 묶음 사이 점선 — 위아래 여백 같게(증시 전망 팝업의 공용 값은 그대로)


GO = f'<span aria-hidden="true" style="flex:none;display:inline-flex;transform:rotate(-90deg);color:{dk.SUB};">{H.CHEV14}</span>'   # 누르면 설명 팝업이 뜨는 줄의 끝 화살표


def item(when, text, ext):
    """재료 한 줄 — 문장 + 나온 때 + 출처 라벨(뉴스 · 방송 · 발언 · 증권사 · 공시 · 경제 지표 · 수급 · 증시 데이터), 단계가 있으면 아래 한 줄."""
    tags = dk.pill_row("".join(dk.pill(x, "neutral", bare=True) for x in ext["src"]))
    tail = f'<span style="display:inline-block;white-space:nowrap;font-size:{dk.TINY};color:{dk.SUB};">{when.replace("-", ".")} {tags}</span>'
    li = H._pop_li(dk.esc(text) + '\u2060<span style="display:inline-block;width:8px;"></span><wbr>' + tail + (steps_line(ext["steps"]) if ext.get("steps") else ""), html=True)
    return f'<div data-news-pop="{dk.esc(ext["pid"])}" role="button" tabindex="0" style="display:flex;align-items:center;gap:8px;cursor:pointer;"><div style="flex:1;min-width:0;">{li}</div>{GO}</div>' if ext.get("pid") else li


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
    """증권사 변경 한 줄 → `웰스파고, 목표가 250달러 → 200달러로 하향` · 등급이 바뀌면 `투자의견 보유 → 매수로 상향`. 증권사 이름 = 한글 이름표(broker_names)."""
    num = lambda v: f"{v:,.2f}".rstrip("0").rstrip(".")   # noqa: E731
    word = "상향" if r["dir"] == "▲" else "하향"
    g0, g1 = R._grade_ko(r.get("grade_from")), R._grade_ko(r.get("to"))
    parts = []
    if g0 and g1 and g0 != g1:
        parts.append(f"투자의견 {g0} → {g1}로 {'상향' if GRADE[g1] > GRADE[g0] else '하향'}")
    if r.get("pt") and r.get("pt_prior") and r["pt"] != r["pt_prior"]:
        parts.append(f"목표가 {num(r['pt_prior'])}달러 → {num(r['pt'])}달러로 {'상향' if r['pt'] > r['pt_prior'] else '하향'}")
    return f"{BN.ko(r['firm'])}, " + (" · ".join(parts) if parts else f"투자의견 {word}")


NEW_NOTES = re.compile(r"indenture|\bnotes\b|debt securities|public offering|underwriting agreement|underwritten offering|Officers’ Certificate|Junior", re.I)
NEW_LOAN = re.compile(r"credit agreement|loan agreement|facilit(?:y|ies)|commercial paper", re.I)
NOT_NEW = re.compile(r"\bAmend|\bExten|Commitment Increase|Increase Agreement|Assumption|guarantee agreement|Consent Solicitation", re.I)
CORP_TAIL = re.compile(r",? (?:Inc|Incorporated|Corp|Corporation|LLC|Ltd|Limited|LP|L\.P|plc|S\.A|N\.V|Holdings)\b\.?")


def filing_text(items):
    """8-K 원문 읽기 항목들(한 공시) → [(방향, 문장)]. 문장은 고정 틀 — 읽은 칸(종류 · 상대 · 쪽)만 쓴다.
    빚 계약은 새로 빌리거나 회사채를 낸 것만(만기 연장 · 조건 변경 · 보증 · 넘겨받은 빚은 새 빚이 아니라 싣지 않음). 전환사채가 있으면 같은 공시의 빚 · 주식 발행 줄은 같은 일이라 뺀다."""
    out, conv = [], any(x["doc"].get("use") == "전환사채" for x in items)
    for x in items:
        v, dr = x["doc"], x["dir"]
        if dr not in ("▲", "▼"):
            continue
        kind, agr = v.get("kind"), v.get("agreement") or ""
        who = CORP_TAIL.sub("", v.get("party") or "").strip()
        if v.get("use") == "전환사채":
            t = "전환사채(주식으로 바꿀 수 있는 회사채) 발행"
        elif kind == "합병 · 인수" and v.get("side") == "당하는 쪽":
            t = f"{who}에 인수되는 계약 체결" if who else "다른 회사에 인수되는 계약 체결"
        elif kind == "합병 · 인수":
            t = f"{who} 인수 " .lstrip() + ("추진 계약 체결" if "proposed acquisition" in agr else "계약 체결")
        elif kind == "자사주":
            t = "자사주 매입 계약 체결"
        elif conv:
            continue
        elif kind == "주식 발행":
            t = "새 주식 발행 계약 체결"
        elif kind == "빚" and not NOT_NEW.search(agr) and (NEW_NOTES.search(agr) or NEW_LOAN.search(agr)):
            t = "회사채 발행" if NEW_NOTES.search(agr) else "새 대출 계약 체결"
        elif v.get("ceo_leave"):
            t = "최고경영자 물러남"
        else:
            continue
        out.append((dr, t))
    return out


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


def people_rows(rs, name, en, ko):
    """발언 줄 → 요인 줄. 싣는 것 = 방향이 있고 · 한국어 헤드라인이 있고 · 그 종목 이야기인 것(헤드라인에 회사 이름, 또는 붙은 종목이 하나이고 영어 제목에 회사 이름) · 주가를 말하는 글이 아닌 것.
    같은 사람 · 같은 날 · 같은 쪽은 가장 먼저 나온 한 줄."""
    out, seen = [], set()
    for r in sorted((r for r in rs if r["kind"] == "발언" and r["dir"]), key=lambda r: r["at"]):
        h = (r.get("headline_ko") or ko.get(r["url"], "")).replace("Nvidia", "엔비디아")
        if not h or "주가" in h or not (name in h or (r["n_sym"] == 1 and en.lower() in r["text"].lower())) or (r["speaker"], r["dir"]) in seen:
            continue
        seen.add((r["speaker"], r["dir"]))
        out.append(["up" if r["dir"] == "▲" else "down", kst(r["at"]), h, {"src": ["발언"]}])
    return out


EPS = re.compile(r"주당순이익 ([\d.\-]+) · 예상 ([\d.\-]+)")


def ledger_rows(sym, day, name, en, ko, rs=None):
    """재료 장부(cause_ledger)의 그 종목 · 그 거래일 줄 가운데 방향이 붙은 공시 · 증권사 · 발언 줄 → 카드 요인 줄 [방향, 나온 때, 문장, {src}].
    실적 = 판정 기록부의 예상 대비(나온 때는 그날 실적 공시 접수 시각) · 임원 거래 = 같은 쪽을 한 줄로 · 자유 문장 공시 = 기록의 한 줄 까닭 · 8-K 원문 읽기 항목 = filing_text ·
    증권사 = 목표가 · 등급 변경 · 발언 = people_rows."""
    rs = LG.rows(sym, day, day) if rs is None else rs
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
            out += [[side[dr], kst(r["at"]), t, {"src": ["공시"]}] for dr, t in filing_text([x for x in r["dirs"] if x.get("doc")])]
        if r["kind"] == "증권사" and r["dir"] in side and not r.get("rec"):   # 등급 · 목표가 변경 줄만 — 이익 예상 · 한국 증권사 리포트 줄(rec)은 record_rows 가 만든다
            out.append([side[r["dir"]], kst(r["at"]), broker_text(r), {"src": ["증권사"]}])
    return out + people_rows(rs, name, en, ko)


def _pt_only(r):
    """투자의견은 그대로 두고 목표가만 바꾼 증권사 줄인가 — 여러 종목 · 여러 증권사로 묶을 수 있는 것."""
    g0, g1 = R._grade_ko(r.get("grade_from")), R._grade_ko(r.get("to"))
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


NAME_MORE = {"TSM": "TSMC", "ASML": "ASML"}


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


# ---------------------------------------------------------------- 기록에서만 만드는 세 장(시장 · 업종 · 종목) — 재료 장부의 층 합친 줄(cause_ledger.layered)
VALUE_NAME = {"fred/hy_spread": "고수익 회사채와 국채의 금리 차이", "fred/ig_spread": "투자등급 회사채와 국채의 금리 차이", "fred/baa_10y": "Baa 등급 회사채와 10년 국채의 금리 차이",
              "fred/philly_mfg": "필라델피아 제조업지수", "fred/ny_mfg": "뉴욕 제조업지수", "fred/dallas_mfg": "댈러스 제조업지수", "fred/dallas_svc": "댈러스 서비스업지수",
              "fred/cfnai": "시카고 연준 전미활동지수", "macro/claims": "신규 실업수당 청구", "macro/claims_cont": "계속 실업수당 청구", "macro/cpi": "소비자물가지수", "macro/unemployment_rate": "실업률",
              "macro/us10y": "미국 10년 국채 금리", "macro/us2y": "미국 2년 국채 금리", "macro/fed_funds": "미국 기준금리",
              **{rec: name for rec, _, name in LG.KR_PRICE.values()}}
UNIT = {"fred/hy_spread": "%p", "fred/ig_spread": "%p", "fred/baa_10y": "%p", "macro/us10y": "%", "macro/us2y": "%", "macro/fed_funds": "%", "macro/unemployment_rate": "%", "macro/claims": "건", "macro/claims_cont": "건",
        "kr/usdkrw": "원", "kr/ktb3": "%", "kr/ktb10": "%"}
VAL_HEAD = "함께 바뀐 값"   # 시장 카드에서 상승 · 하락 어느 쪽으로도 정하지 못하는 값(금리 · 환율 · 실업수당 …)의 묶음 — 숫자만
BROKER_WORDS = tuple(sorted(set(BN.KO.values()) | {"JP모건", "시티", "씨티", "모건스탠리", "골드만삭스", "시포트", "웰스파고", "뱅크오브아메리카", "UBS", "바클레이즈", "도이체방크", "제프리스", "에버코어", "번스타인"}, key=len, reverse=True))
LABELS = ["공시", "뉴스", "방송", "발언", "증권사", "수급", "경제 지표", "증시 데이터", "실적"]
OPEN_N = 5
DATA_N = 2   # 펼친 OPEN_N 줄 가운데 데이터 줄(글 줄이 아닌 것) 몫 — 한 곳에서만 나오는 값 줄이 뉴스 줄에 밀려 `모두 보기` 안에만 남지 않게
LABEL_RANK = ["실적", "공시", "경제 지표", "수급", "증권사", "증시 데이터", "뉴스", "방송", "발언"]   # 라벨의 앞뒤(시안 · 상식 기준 — 가격으로 잰 힘이 아니다): 회사 · 나라가 낸 숫자와 문서 → 돈의 움직임 → 전문가 의견 → 시장 값 → 보도 · 말(뉴스 · 방송은 붙여 둔다). 데이터 줄의 차례 · 팝업 탭의 차례
TALK_KINDS = ("뉴스", "방송", "발언")   # 서로 다른 기록의 줄을 한 줄로 합치는 것은 글 줄끼리만 — 값 · 공시 · 증권사 줄은 합치지 않는다
GENERIC = {"AI", "반도체", "미국", "중국", "한국", "전망", "발표", "시장", "증시", "투자", "기업", "우려", "확대", "상승", "하락", "관련", "영향", "가능성", "분석", "글로벌", "경제", "성장", "실적", "주식", "업계", "기대", "강화", "지속", "내년", "올해", "정부", "트럼프"}   # 어느 일에나 나오는 낱말 — 같은 일인지 견줄 때 세지 않는다
LAYER_PILL = {"시장": "시장", "업종": "업종"}
KR_MARKET_TALK = re.compile(r"핫스탁|프리마켓|장 초반|상승 출발|하락 출발|시총|마감|개장|\d+선|시황|(하락|상승|반등|약세|강세|강보합|약보합)$")   # 한국 시장 카드 — 지수 이름은 대상 그 자체라 빼지 않고, 장 모습을 적은 줄만 뺀다


def _num(v):
    return f"{v:,.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else f"{v:,}"


def value_text(r, name):
    """값 줄(그날 값 · 돈의 흐름 · 종목 값 · 종목 판정) → 문장. 고정 틀 — 기록의 값만 끼운다. name = 그 줄의 대상 이름(다른 대상의 줄이면 앞에 붙인다)."""
    rec, now, prev = r.get("rec", ""), r.get("now"), r.get("prev")
    if rec.startswith("cftc/"):
        idx = {"cftc/sp500": "S&P 500", "cftc/nasdaq": "나스닥100"}[rec]
        if (now > 0) != (prev > 0):
            return f"헤지펀드, {idx} 선물을 {'순매도에서 순매수로' if now > 0 else '순매수에서 순매도로'} 전환"
        word, pct = ("순매수" if now > 0 else "순매도"), abs(now) / abs(prev) * 100 - 100
        return f"헤지펀드, {idx} 선물 {word}를 {abs(pct):.1f}% {'늘림' if pct > 0 else '줄임'}"
    if rec.startswith("flow/"):
        return f"{name} ETF({rec[5:]}), 최근 5거래일 자금이 {'순유출에서 순유입으로' if now > 0 else '순유입에서 순유출로'} 전환"
    if rec == "short" and "of" in r:
        return f"공매도 잔고, 값이 새로 나온 {name} {r['of']}종목 가운데 {now}종목에서 증가"
    if rec == "short":
        pct = now / prev * 100 - 100
        return f"{name} 공매도 잔고, 한 달 새 {abs(pct):.1f}% {'증가' if pct > 0 else '감소'}"
    if rec == "eps" and not isinstance(now, str):   # 한국 종목 판정의 이익 예상은 낱말 — 아래 판정 틀로
        pct = now / prev * 100 - 100
        return f"{name} 이익 예상 {abs(pct):.1f}% {'상향' if pct > 0 else '하향'}" if f"{abs(pct):.1f}" != "0.0" else None   # 0.0% 로 보이는 변화는 카드에 안 싣는다(기록에는 남음)
    if rec == "kr/foreign":
        return f"외국인, {r['where']}에서 {'순매도에서 순매수로' if now > 0 else '순매수에서 순매도로'} 전환"
    if rec == "kr/base_rate":
        return f"한국 기준금리 {_num(prev)}% → {_num(now)}%로 {'인상' if now > prev else '인하'}"
    if rec in LG.STATE_KEYS or rec in LG.KR_STATE_MORE:
        return f"{(r.get('card') or '').rstrip('?')}: {prev} → {now}"
    u = UNIT.get(rec, "")
    num = (lambda v: f"{v:.3f}") if rec.startswith("kr/ktb") else _num   # 국고채 금리는 소수 셋째 자리까지 — 두 자리면 달라진 날도 같아 보인다
    line = f"{VALUE_NAME.get(rec, rec)} {num(prev)}{u} → {num(now)}{u}"
    return line + (f"{'으로' if u in ('원', '건') else '로'} {'상승' if now > prev else '하락'}" if r.get("dir") else "")


def threads(key):
    """며칠 잇기 시험 답(output/threads_{key}.json — AI 가 줄마다 붙인 일 번호 · 거름을 지난 단계). 없으면 빈 것. 시험 파일이라 커밋하지 않는다."""
    out = {}
    for k in dict.fromkeys(("us", key.lower())):   # 시장 층 줄은 시장 카드의 답을 함께 쓴다
        p = os.path.join(HERE, "output", f"threads_{k}.json")
        if os.path.exists(p):
            out.update(json.load(open(p, encoding="utf-8")))
    return out


def record_rows(rs, key, name, en, ko, names, th=None):
    """한 거래일의 층 합친 장부 줄 → 카드 요인 줄 [방향(up · down · flat), 나온 때, 문장, {src, layer, n}].
    문장 = 기록의 일 이름 · 주제 이름 · 사실 줄 · 헤드라인 그대로, 값 줄은 고정 틀(value_text), 공시 · 증권사 변경은 ledger_rows 의 틀. 주가 이야기(가격 그 자체 줄 · 주가 낱말)는 뺀다.
    같은 쪽의 글 줄(뉴스 · 방송 · 발언)끼리 문장의 낱말이 둘 이상 겹치면(흔한 낱말 GENERIC 은 세지 않음) 한 줄로 합치고 출처 라벨을 나란히(가장 먼저 나온 것의 문장 · 때). flat = 제목들의 쪽이 갈린 뉴스 · 방향 규칙이 없는 값.
    차례 = 자기 층 먼저 → (며칠 잇기 답이 있으면) 여러 날 이어진 일 → 출처 라벨이 많은 것 → 보도한 곳이 많은 것 → 늦게 나온 것. 앞 OPEN_N 줄만 카드에 펼친다.
    th = 며칠 잇기 답(threads) — 같은 날 · 같은 쪽 · 같은 일의 글 줄을 한 줄로 합치고, 절차표 · 일정 단계가 없는 줄에 그 일의 단계를 붙인다."""
    import cause_kr_daily as K
    import kr_card_rows as KR
    side, cands, said = {"▲": "up", "▼": "down"}, [], set()
    own = lambda r: not r.get("layer")   # noqa: E731
    market = LG.target(key)["kind"] == "시장"
    who = lambda r: names.get(r.get("from") or r["sym"], r.get("from") or r["sym"])   # noqa: E731
    for r in rs:
        k, kind, lab = side.get(r["dir"]), r["kind"], [r["kind"]]
        text = None
        if kind in ("뉴스", "방송"):
            if not k and r.get("how") == "갈림":
                k = "flat"
            if r.get("line") in ("B1", "N6", "재료 아님") or K.PRICE.search(r["text"]) or (KR_MARKET_TALK if key == "kr" else KR.TALK).search(r["text"]):
                continue
            text, n = r["text"], len(r.get("outlets") or r.get("channels") or [])
            if kind == "방송" and any(w in text for w in BROKER_WORDS):
                lab = ["방송", "증권사"]
        elif kind == "발언":
            h = (r.get("headline_ko") or ko.get(r.get("url"), "")).replace("Nvidia", "엔비디아")
            if not h or "주가" in h or (r["speaker"], k) in said or (own(r) and LG.target(key)["kind"] == "종목" and not (name in h or (r["n_sym"] == 1 and en.lower() in r["text"].lower()))):
                continue
            said.add((r["speaker"], k))
            text, n = h, 1
        elif kind == "공시" and r.get("rec") == "kr":   # 한국 공시 = 공시 이름 그대로, 방향이 붙은 것만
            text, n = (r["text"] if own(r) else f"{who(r)} · {r['text']}") if k else None, 1
        elif kind == "증권사" and r.get("rec") in LG.KR_STATE_MORE:
            k, text, n = k or "flat", value_text(r, who(r)), 1
        elif kind == "증권사" and r.get("rec") == "eps":
            text, n = value_text(r, who(r)), 1
        elif kind == "증권사" and r.get("rec"):
            text, n = r["text"].replace(" · ", ", ", 1), 1
        elif kind == "증권사":
            text, n = (broker_text(r) if own(r) else f"{who(r)} · {broker_text(r)}"), 1
        elif kind in ("수급", "경제 지표", "증시 데이터", "실적"):
            k, text, n = k or "flat", value_text(r, who(r) if r.get("rec") in ("short", "eps") else {"us": "S&P 500"}.get(r.get("from") or r["sym"], who(r))), 1
        if k and text:
            t = (th or {}).get(f'{r["day"]}|{text}') or {}   # AI 가 이은 일 — 같은 날 · 같은 쪽 · 같은 일은 한 줄로, 단계는 절차표 · 일정이 없을 때만
            cands.append({"k": k, "at": LG._utc(r["at"]), "when": kst(r["at"]), "text": text, "lab": lab, "own": own(r), "layer": r.get("layer"), "n": n, "val": k == "flat" and own(r) and market and kind in ("경제 지표", "증시 데이터"), "info": [r], "talk": kind in TALK_KINDS, "steps": r.get("steps") or t.get("steps"), "story": t.get("story"), "span": t.get("span") or 0})
    us_rs = [r for r in rs if r["kind"] in ("공시", "판정") and r.get("rec") != "kr"]
    for sym in dict.fromkeys(r.get("from") or r["sym"] for r in us_rs):   # 미국 공시 · 실적 = 종목마다 ledger_rows 의 틀
        mine = [r for r in us_rs if (r.get("from") or r["sym"]) == sym]
        layer = next((r.get("layer") for r in mine), None)
        for k, when, t, ext in ledger_rows(sym, None, names.get(sym, sym), "", {}, rs=mine):
            if "(약 0만 달러)" not in t:
                cands.append({"k": k, "at": when, "when": when, "text": t if not layer else f"{names.get(sym, sym)} · {t}", "lab": ext["src"], "own": not layer, "layer": layer, "n": 1, "talk": False, "info": []})
    groups = []
    for c in sorted(cands, key=lambda c: c["when"]):
        w = LG.words(c["text"], (name,)) - GENERIC
        g = next((g for g in groups if c["talk"] and g["talk"] and g["k"] == c["k"] and (len(w & g["w"]) >= 2 or (c.get("story") and c["story"] in g["stories"]))), None)
        if g is None:
            groups.append(g := {**c, "w": w, "lab": [], "stories": set(), "info": []})
        if any(x.get("facts") for x in c["info"]) and not any(x.get("facts") for x in g["info"]):
            g["text"] = c["text"]   # 사실 문장이 있는 사건의 이름을 앞세운다 — 누르면 뜨는 설명 글의 제목이 된다
        g["info"] = g["info"] + c["info"]
        g["stories"].add(c.get("story"))
        g["span"] = max(g.get("span") or 0, c.get("span") or 0)
        g["lab"] = [x for x in LABELS if x in g["lab"] + c["lab"]]
        g["own"], g["n"] = g["own"] or c["own"], g["n"] + (c["n"] if g is not c else 0)
        if c.get("steps") and len(c["steps"]) >= len(g.get("steps") or []):   # 합친 줄의 단계 = 가장 멀리 간 것
            g["steps"] = c["steps"]
    groups.sort(key=lambda g: (not g["own"], -(g.get("span") or 0) if th and (g.get("span") or 0) > 1 else 0, -len(g["lab"]), -g["n"], g["when"]), reverse=False)
    return [[g["k"], g["when"], g["text"], {"src": g["lab"] + ([LAYER_PILL[g["layer"]]] if not g["own"] and g["layer"] in LAYER_PILL else []), "n": g["n"], "own": g["own"], "val": bool(g.get("val")), "info": g["info"], **({"steps": g["steps"]} if g.get("steps") else {})}] for g in groups]


def record_days(key, sym, d0, d1, name, en, down=False):
    """기록에서만 만드는 카드의 날 목록(최신 먼저) — key = 장부의 대상 열쇠(us · 업종 코드 · 종목), sym = 등락을 읽는 야후 기호."""
    import pandas as pd
    import yfinance as yf
    mk = LG.market_of(key)
    px = yf.download(sym, start=MC.add_sessions(mk, d0, -3), end=(dt.date.fromisoformat(d1) + dt.timedelta(days=3)).isoformat(), progress=False, auto_adjust=False)["Close"].squeeze()
    d, first = MC.on_or_before(mk, d1), px.index[0].strftime("%Y-%m-%d")
    while d > first:   # 야후 일봉에 빠진 장날은 예비 출처 종가로 — 비워 두면 그날과 다음 날 등락이 틀어진다
        if (pd.Timestamp(d) not in px.index or pd.isna(px.loc[pd.Timestamp(d)])) and (v := PS.close_on(sym, d)):
            px.loc[pd.Timestamp(d)] = v
        d = MC.prev_session(mk, d)
    ret = (px.sort_index().pct_change() * 100).round(2)
    us = json.load(open(os.path.join(EXP, "ref", "quick_ref.json"), encoding="utf-8"))[mk]
    names = {**{s: v.get("ko") or s for s, v in us.items()}, **NAME_MORE, "us": "S&P 500", "kr": "코스피", **{k: LG.target(k)["names"][0] for k in LG.sector_of(key)[:1]}, key: name}
    ko = headlines_ko((dt.date.fromisoformat(d0) - dt.timedelta(days=2)).isoformat())
    rs, th = LG.with_facts(LG.with_steps(LG.layered(key, d0, d1, down=down))), threads(key)
    days, d = [], MC.on_or_before(mk, d1)
    while d >= d0:
        lab = dt.date.fromisoformat(d) + dt.timedelta(days=1 if mk == "us" else 0)   # 미국 거래일은 한국 날짜로 다음 날 새벽 마감
        days.append({"day": d, "label": f"{lab.month}.{lab.day:02d}", "ret": float(ret.loc[d]), "rows": record_rows([r for r in rs if r["day"] == d], key, name, en, ko, names, th), "fold": True})
        d = MC.prev_session(mk, d)
    return days


def _labs(r):
    return [x for x in LABEL_RANK if x in r[3]["src"]]


def by_label(rs):
    """한 쪽의 줄 차례 — 데이터 줄(글 라벨 뉴스 · 방송 · 발언이 없는 줄)은 자기 층 먼저 → LABEL_RANK 차례, 글 줄은 사실 문장이 있는 것 먼저 → record_rows 의 차례.
    앞 OPEN_N 줄 = 데이터 줄 DATA_N + 글 줄(한쪽이 모자라면 다른 쪽으로 채움), 데이터 줄이 앞. 나머지도 데이터 줄 → 글 줄."""
    data = sorted((r for r in rs if not set(r[3]["src"]) & set(TALK_KINDS)), key=lambda r: (not r[3].get("own", True), LABEL_RANK.index(_labs(r)[0]) if _labs(r) else 99))
    talk = sorted((r for r in rs if set(r[3]["src"]) & set(TALK_KINDS)), key=lambda r: not said_of(r))   # 사실 문장이 있는 줄(누르면 설명 글) 먼저, 그 안은 record_rows 차례
    nd = min(len(data), max(DATA_N, OPEN_N - len(talk)))
    nt = min(len(talk), OPEN_N - nd)
    return data[:nd] + talk[:nt] + data[nd:] + talk[nt:]


POP_BODY_TOP = 12   # 테마 팝업 본문(.rt-pop-body)의 위 안쪽 여백 — 탭 줄 흰 바탕이 이 여백까지 덮어야 스크롤한 글이 탭 위로 비치지 않는다


def pop_tabs(rs):
    """팝업 맨 위 라벨 탭 — 그 쪽 줄에 있는 라벨(LABEL_RANK 차례 · 건수), `전체` 탭은 없고 처음엔 첫 라벨이 골라져 있다. 뉴스 탭 분야 칩과 같은 꼴(하나로 이은 둥근 박스 · 선택 = 굵은 검정 + 1px 검정 외곽선). 라벨이 하나뿐이면 탭 없음.
    여러 라벨이 붙은 줄은 그 라벨 탭마다 나온다. 누르기 = POP_JS."""
    tabs = [(x, n) for x in LABEL_RANK if (n := sum(x in r[3]["src"] for r in rs))]
    if len(tabs) < 2:
        return ""
    last = len(tabs) - 1
    css = lambda i: (f"flex:1 0 auto;padding:6px 14px;margin:0;background:#fff;font:inherit;font-size:{dk.TINY};line-height:{dk.LH_TINY};cursor:pointer;white-space:nowrap;"   # noqa: E731
                     f"border:1px solid #E2E8F0;{'border-left:0;' if i else ''}border-radius:{'7px' if i == 0 else '0'} {'7px' if i == last else '0'} {'7px' if i == last else '0'} {'7px' if i == 0 else '0'};"
                     + ("color:#111;font-weight:700;box-shadow:inset 0 0 0 1px #111;" if i == 0 else "color:#333;font-weight:400;"))
    return (f'<div data-cause-tabs="1" style="position:sticky;top:-{POP_BODY_TOP}px;z-index:1;display:flex;overflow-x:auto;margin:-{POP_BODY_TOP}px 0 0;padding:{POP_BODY_TOP}px 0 {dk.POP_ITEM_GAP}px;background:#fff;-webkit-overflow-scrolling:touch;scrollbar-width:none;">'
            + "".join(f'<button type="button" data-cause-tab="{dk.esc(x)}" aria-pressed="{"true" if i == 0 else "false"}" style="{css(i)}">{dk.esc(x)} <span style="color:{dk.SUB};font-weight:400;">{n}</span></button>' for i, (x, n) in enumerate(tabs)) + "</div>")


def more_pop(key, d, k, rs, title, theme):
    """접어 둔 요인 줄 — `상승 요인 n건 모두 보기` 버튼(카드 안 접기 버튼과 같은 꼴 · 오른쪽 화살표), 누르면 팝업에 그 쪽 요인 전부.
    팝업 제목 = 방향 아이콘 + 그 쪽 색 글씨(`상승 요인` · `하락 요인`), 날짜는 닫기 버튼 앞 작은 글씨 — 제목 꼴 · 날짜는 POP_JS 가 얹는다(테마 팝업은 제목을 글자로만 받는다)."""
    pid = dk.news_pop_id("cause", f'{key}-{d["day"]}-{k}')
    chev = f'<span aria-hidden="true" style="flex:none;display:inline-flex;transform:rotate(-90deg);">{H.CHEV14}</span>'
    head = f'<span style="display:inline-flex;align-items:center;gap:6px;color:{dk.UP if k == "up" else dk.DOWN};">{H.pop_icon(k)}{dk.esc(title)}</span>'
    tabs = pop_tabs(rs)
    first = next(x for x in LABEL_RANK if any(x in r[3]["src"] for r in rs)) if tabs else None
    lis = "".join(f'<div data-labs="|{"|".join(_labs(r))}|"{" hidden" if first and first not in r[3]["src"] else ""}>{H.art_gap(item(r[1], r[2], r[3]), 1)}</div>' for r in rs)
    body = f'<div data-news-pop-body="{dk.esc(pid)}" data-news-pop-title="{dk.esc(title)}" data-pop-head="{html.escape(head, quote=True)}" data-pop-date="{dk.esc(d["label"])}" hidden>{tabs}{lis}</div>'
    return (f'<div data-news-pop="{dk.esc(pid)}" role="button" tabindex="0" style="cursor:pointer;padding-top:{CD.MORE_GAP_TOP}px;">'
            f'<span style="{dk.emph_more_style(theme)}border-color:{(col := dk.UP if k == "up" else dk.DOWN)};color:{col};"><span>{dk.esc(title)} {len(rs)}건 모두 보기</span>{chev}</span>{body}</div>')   # 외곽선 · 글자 · 화살표 = 그 쪽 색


def side_tabs(up, down, n_up, n_down):
    """상승 요인 · 하락 요인을 나란한 두 탭으로 — 콘텐츠 탭 꼴(높이 44 · 글자 15 · 테두리 1.5), 고른 탭 = 그 쪽 색 굵은 글자 + 그 쪽 색 외곽선. 처음엔 상승 요인. 누르기 = POP_JS."""
    def btn(k, name, n, i):
        col, on = dk.UP if k == "up" else dk.DOWN, i == 0
        return (f'<button type="button" data-cause-side="{k}" data-col="{col}" aria-pressed="{"true" if on else "false"}" style="flex:1 1 0;display:flex;align-items:center;justify-content:center;gap:6px;height:44px;margin:0;padding:0 8px;box-sizing:border-box;'
                f'background:#fff;border:1.5px solid {col if on else "#E2E8F0"};border-radius:{"8px 0 0 8px" if i == 0 else "0 8px 8px 0"};font:inherit;font-size:15px;line-height:22px;font-weight:{700 if on else 400};color:{col if on else "#333"};cursor:pointer;white-space:nowrap;">'
                f'{H.pop_icon(k)}{name} {n}</button>')
    return (f'<div data-cause-sides="1"><div style="display:flex;margin:12px 0;">{btn("up", "상승 요인", n_up, 0)}{btn("down", "하락 요인", n_down, 1)}</div>'
            f'<div data-side="up">{up}</div><div data-side="down" hidden>{down}</div></div>')


def none_row():
    return row(f'<span style="display:block;font-size:{dk.STATE_SENT_FS};line-height:{dk.LH_EMPH};color:{dk.SUB};">찾은 요인 없음</span>', "")


def factor_go(r, line):
    """카드 안 요인 줄 — 설명 팝업이 있으면 줄 전체가 눌리고 끝에 화살표."""
    pid = r[3].get("pid")
    return f'<div data-news-pop="{dk.esc(pid)}" role="button" tabindex="0" style="cursor:pointer;">{factor(r, line, GO)}</div>' if pid else factor(r, line)


def factor_fold(key, d, line, theme):
    """기록에서 만든 날의 요인 묶음 — 상승 · 하락 두 탭, 쪽마다 앞 OPEN_N 줄만 펼치고 나머지는 팝업(more_pop). 방향이 갈린 글 줄은 싣지 않고, 시장 카드의 방향 없는 값은 탭 아래 VAL_HEAD 묶음에 숫자만."""
    side, n = {}, {}
    for k, name in SIDES:
        rs = by_label([r for r in d["rows"] if r[0] == k])
        n[k] = len(rs)
        side[k] = "".join(factor_go(r, line if i else "") for i, r in enumerate(rs[:OPEN_N])) or none_row()
        if len(rs) > OPEN_N:
            side[k] += more_pop(key, d, k, rs, name, theme)
    out = side_tabs(side["up"], side["down"], n["up"], n["down"])
    vals = [r for r in d["rows"] if r[3].get("val")]
    if vals:
        out += (f'<span style="display:block;padding:{CD.FLAT_PAD}px 0;margin-top:{CD.ROW_GROUP_GAP}px;font-size:{dk.EMPH_Q};line-height:{dk.LH_EMPH_Q};font-weight:700;color:#111;">{VAL_HEAD}</span>'
                + "".join(factor_go(r, line) for r in vals))
    return out


def day_tabs(rows):
    """지난 날 팝업 글 — 카드와 같은 두 탭 + 방향 없는 값."""
    lis = lambda rs: "".join(H.art_gap(item(r[1], r[2], r[3]), i) for i, r in enumerate(rs))   # noqa: E731
    by = {k: by_label([r for r in rows if r[0] == k]) for k, _ in SIDES}
    out = side_tabs(lis(by["up"]) or none_row(), lis(by["down"]) or none_row(), len(by["up"]), len(by["down"]))
    vals = [r for r in rows if r[3].get("val")]
    return out + (SEP + f'<span style="display:block;font-size:{dk.BODY};line-height:{dk.POP_LH}px;font-weight:700;color:#111;">{VAL_HEAD}</span>' + lis(vals) if vals else "")


# 값 줄의 설명 — (무엇을 잰 값인가, 어느 쪽 요인으로 나누는 규칙). 규칙 = 재료 지도 8절(cause_ledger.VALUE_RULE · SECTOR_RULE) 그대로, 가격으로 잰 힘이 아니다.
SPREAD = ("회사채 금리에서 국채 금리를 뺀 값입니다. 회사에 돈을 빌려줄 때 더 받는 이자입니다.", "차이가 줄면 상승 요인, 벌어지면 하락 요인으로 나눕니다.")
SURVEY = ("그 지역 기업에 경기를 물어 만든 지수입니다. 0보다 크면 좋아졌다는 답이 더 많습니다.", "지수가 오르면 상승 요인, 내리면 하락 요인으로 나눕니다.")
JOBLESS = "실업수당을 받겠다고 {}한 건수입니다."
NO_SIDE = "시장 전체로는 상승 · 하락 어느 쪽인지 정해지지 않아 숫자만 싣습니다."
VALUE_NOTE = {
    "cftc": ("헤지펀드가 산 선물에서 판 선물을 뺀 계약 수입니다. 0보다 작으면 판 쪽이 더 많습니다.", "산 쪽으로 움직이면 상승 요인, 판 쪽으로 움직이면 하락 요인으로 나눕니다."),
    "flow": ("최근 5거래일 동안 ETF로 들어온 금액에서 나간 금액을 뺀 값입니다. ETF 크기와 견준 비율입니다.", "들어오는 쪽으로 바뀌면 상승 요인, 나가는 쪽으로 바뀌면 하락 요인으로 나눕니다."),
    "short": ("주식을 빌려서 판 뒤 아직 갚지 않은 수량입니다.", "늘면 하락 요인, 줄면 상승 요인으로 나눕니다."),
    "eps": ("증권사들이 예상한 올해 주당순이익의 평균입니다.", "올라가면 상승 요인, 내려가면 하락 요인으로 나눕니다."),
    "kr/foreign": ("외국인이 하루 동안 산 금액에서 판 금액을 뺀 값입니다.", "순매수로 바뀌면 상승 요인, 순매도로 바뀌면 하락 요인으로 나눕니다."),
    "kr/usdkrw": ("1달러를 사는 데 드는 원화입니다. 그날 아침에 나온 매매기준율입니다.", "환율이 오르면 수출 대금을 원화로 바꾼 금액이 늘어 반도체에는 상승 요인으로 나눕니다."),
    "kr/ktb3": ("한국 정부가 3년 동안 빌리는 돈의 금리입니다.", ""), "kr/ktb10": ("한국 정부가 10년 동안 빌리는 돈의 금리입니다.", ""),
    "macro/us10y": ("미국 정부가 10년 동안 빌리는 돈의 금리입니다.", ""), "macro/us2y": ("미국 정부가 2년 동안 빌리는 돈의 금리입니다.", ""),
    "macro/claims": (JOBLESS.format("새로 신청"), ""), "macro/claims_cont": (JOBLESS.format("이어서 신청"), ""),
    "fred/hy_spread": SPREAD, "fred/ig_spread": SPREAD, "fred/baa_10y": SPREAD,
    "fred/philly_mfg": SURVEY, "fred/ny_mfg": SURVEY, "fred/dallas_mfg": SURVEY, "fred/dallas_svc": SURVEY,
}


def value_rows(r):
    """값 줄의 앞 값 → 이번 값 표 줄 [(이름, 값)] — 기록에 날짜가 있으면 함께."""
    rec = r.get("rec") or ""
    if "of" in r or not isinstance(r.get("now"), (int, float)) or not isinstance(r.get("prev"), (int, float)):
        return []
    unit = "계약" if rec.startswith("cftc/") else "%" if rec.startswith("flow/") else "주" if rec == "short" else "억원" if rec == "kr/foreign" else "달러" if rec == "eps" and LG.market_of(r["sym"]) == "us" else UNIT.get(rec, "")
    num = (lambda v: f"{v:.3f}") if rec.startswith("kr/ktb") else (lambda v: f"{v:,.4f}".rstrip("0").rstrip(".")) if rec == "eps" else (lambda v: _num(int(v) if isinstance(v, float) and v.is_integer() else v))
    n, gap = 1 if rec == "kr/usdkrw" else 3 if rec.startswith("kr/ktb") else 2, "%p" if unit == "%" else unit   # 바뀐 폭의 소수 자리 · 단위(금리의 차이 = %p)
    day = lambda x: f" ({int(x[5:7])}.{x[8:10]})" if x else ""   # noqa: E731
    return [(f"이전{day(r.get('prev_asof'))}", num(r["prev"]) + unit), (f"이번{day(r.get('asof'))}", num(r["now"]) + unit)] + ([("바뀐 폭", f"{r['now'] - r['prev']:+.{n}f}{gap}"), ("평소 하루 변화", f"{r['usual']:.{n}f}{gap}")] if r.get("usual") else [])


def said_of(r):
    """요인 줄의 사실 문장 [(글, 출처)] — 기사 사건 기록의 문장(cause_ledger.with_facts), 없으면 미국 기사 분류가 적은 사실 줄 · 자세한 줄. 없으면 빈 것."""
    info = r[3].get("info") or []
    said = list(dict.fromkeys(tuple(f) for x in info for f in x.get("facts") or []))
    return said or [(t, "") for t in dict.fromkeys(t for x in info for q in x.get("parts") or [] if q.get("more") for t in (q["text"], q["more"])) if t != r[2]]


def explain_pop(d, k, r):
    """요인 한 줄의 설명 팝업 글 — 기록에 있는 것만(AI 0): 요인 문장 → 값의 뜻 · 앞뒤 값 → 이어진 과정 → 같은 일을 다룬 기사 · 방송 줄(누르면 원문). 더 보여 줄 것이 없으면 ""."""
    _, when, text, ext = r
    p = lambda t, c="#333": f'<span style="display:block;margin:{dk.POP_ITEM_GAP}px 0;font-size:{dk.BODY};line-height:{dk.POP_LH}px;color:{c};word-break:keep-all;">{t}</span>'   # noqa: E731
    head = lambda t: SEP + f'<span style="display:block;font-size:15px;line-height:22px;font-weight:700;color:#111;">{t}</span>'   # noqa: E731
    pair = lambda a, b: f'<span style="display:flex;justify-content:space-between;gap:12px;margin:{dk.POP_ITEM_GAP}px 0;font-size:{dk.BODY};line-height:{dk.POP_LH}px;color:#333;"><span style="color:{dk.SUB};">{dk.esc(a)}</span><span style="text-align:right;">{dk.esc(b)}</span></span>'   # noqa: E731
    out, seen = "", {text}
    said = said_of(r)
    for x in ext["info"]:
        rec = x.get("rec") or ""
        note = VALUE_NOTE.get(rec) or VALUE_NOTE.get(rec.split("/")[0])
        rows = value_rows(x) if x["kind"] not in TALK_KINDS else []
        if note and x["kind"] not in TALK_KINDS and not isinstance(x.get("now"), str):
            out += head("어떤 값인가") + p(note[0]) + "".join(pair(*v) for v in rows) + p(NO_SIDE if r[0] == "flat" else note[1])
        elif x["kind"] == "증권사" and x.get("firm") and x.get("pt") and x.get("pt_prior") and x["pt"] != x["pt_prior"]:
            out += head("목표가") + pair("이전", f"{x['pt_prior']:,.0f}달러") + pair("이번", f"{x['pt']:,.0f}달러") + pair("바뀐 폭", f"{(x['pt'] / x['pt_prior'] - 1) * 100:+.1f}%")
    if ext.get("steps"):
        out += head("이어진 과정") + "".join(pair(name, day or "아직") for name, day, _ in ext["steps"])
    lis = ""
    for x in [] if said else sorted((dict(q, kind=x["kind"]) for x in ext["info"] for q in x.get("parts") or [{"at": x["at"], "text": x.get("headline_ko") or "", "url": x.get("url")}] if x["kind"] in TALK_KINDS), key=lambda q: LG._utc(q["at"])):
        t, more = x["text"], x.get("more") or ""
        if not re.search("[가-힣]", t) or (t in seen and not more and not x.get("url")) or (t, x.get("url")) in seen:
            continue
        seen.add((t, x.get("url")))
        tag = f'<a href="{dk.esc(x["url"])}" target="_blank" rel="noopener" data-trhelp="skip" style="color:{dk.SUB};text-decoration:underline;text-underline-offset:3px;">원문</a>' if x.get("url") else ""
        lis += H.art_gap(H._pop_li(dk.esc(t) + (f'<span style="display:block;color:{dk.SUB};">{dk.esc(more)}</span>' if more and more != t else "")
                                   + f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.SUB};">{kst(x["at"]).replace("-", ".")} {dk.pill(x["kind"], "neutral", bare=True)} {tag}</span>', html=True), 1 if lis else 0)
    if lis:
        out += head("이 일을 다룬 소식") + lis
    if said:   # 사실 문장이 있는 사건 — 종목 페이지 뉴스 팝업과 같은 글(문장 + 작은 회색 출처)
        body = dk.formal(dk.news_pop_body("x", text, said))   # 문장 끝 = 합니다체(종목 페이지와 같은 공용 바꾸기)
        out = body[body.index(">") + 1:-len("</div>")] + out
    if not out:
        return ""
    tags = dk.pill_row("".join(dk.pill(x, "neutral", bare=True) for x in ext["src"]))
    mark = "" if r[0] == "flat" else f'<span style="display:inline-flex;align-items:center;gap:4px;margin-right:6px;font-weight:700;color:{dk.UP if r[0] == "up" else dk.DOWN};">{H.pop_icon(r[0])}{dict(SIDES)[r[0]]}</span>'
    return f'<span style="display:flex;flex-wrap:wrap;align-items:center;margin:4px 0 12px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.SUB};">{mark}<span>{when.replace("-", ".")} {tags}</span></span>' + out


def explain_bodies(key, days):
    """날마다 요인 줄의 설명 팝업을 만들고 줄에 팝업 번호(pid)를 단다 → 숨긴 글 모음(카드 뒤에 한 번만). 목록 팝업 · 지난 날 팝업의 줄도 같은 글을 연다."""
    out = ""
    for d in days:
        for i, r in enumerate(d["rows"]):
            if (r[0] == "flat" and not r[3].get("val")) or not (body := explain_pop(d, r[0], r)):
                continue
            r[3]["pid"] = pid = dk.news_pop_id("cause-why", f'{key}-{d["day"]}-{i}')
            out += f'<div data-news-pop-body="{dk.esc(pid)}" data-news-pop-title="{dk.esc(r[2])}" hidden>{body}</div>'   # 팝업 제목 = 요인 문장(뉴스 팝업과 같은 꼴)
    return out


WEEK_N = 5   # 지난 기간 버튼이 한 번에 여는 거래일 수
PAST_H = 40   # 지난 기간 버튼 높이


def past_fold(key, past, line, theme):
    """지난 거래일 — 버튼 하나가 누를 때마다 한 주(WEEK_N 거래일)씩 더 연다: `지난 1주일 전 거래일 보기` → `지난 2주일 전 거래일 보기` → `접기`. 앞 아이콘 = 공용 시계(타임라인과 같은 그림). 누르기 = POP_JS."""
    weeks = [past[i:i + WEEK_N] for i in range(0, len(past), WEEK_N)]
    out = "".join(f'<div data-past="{i}" hidden><div style="margin-top:{CD.ROW_GROUP_GAP}px;padding:{CD.FLAT_PAD}px 0;font-size:{dk.EMPH_Q};line-height:{dk.LH_EMPH_Q};font-weight:700;color:#111;">지난 {i}주일</div>'
                  + "".join(day_row(key, d, line) for d in w) + "</div>" for i, w in enumerate(weeks, 1))
    icon = f'<svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none;margin-right:2px;">{dk.ICON_GLYPHS["clock"]}</svg>'
    style = dk.emph_more_style(theme).replace(f"height:{dk.FOLD_BOX}px", f"height:{PAST_H}px")
    return (f'<div data-cause-weeks="{len(weeks)}">{out}<div style="padding-top:{CD.MORE_GAP_TOP}px;"><button type="button" data-cause-past="0" style="{style}font-family:inherit;margin:0;padding:0;cursor:pointer;">'
            f'{icon}<span data-past-label="1">지난 1주일 전 거래일 보기</span><span data-past-chev="1" aria-hidden="true" style="display:inline-flex;">{H.CHEV14}</span></button></div></div>')


# 팝업 머리 얹기 — 여는 줄의 내용 상자에 data-pop-head(제목 html) · data-pop-date(날짜)가 있으면 제목을 그 꼴로 바꾸고 날짜를 닫기 버튼 앞 작은 글씨로. 없는 팝업은 테마 그대로(앞 팝업의 날짜를 지운다).
POP_JS = ("<style>.rt-pop-head.cause-nohr::after,.news-pop.is-scrolled .rt-pop-head.cause-nohr::after{display:none !important;}</style>"   # 요인 팝업은 제목 아래 가로선 없음 — 테마가 스크롤 때 다시 긋는 선(.is-scrolled)도
          "<script>document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('[data-news-pop]');if(!a)return;"
          "var src=document.querySelector('[data-news-pop-body=\"'+a.getAttribute('data-news-pop')+'\"]');if(!src)return;"
          "setTimeout(function(){var ps=[].slice.call(document.querySelectorAll('.news-pop')).filter(function(p){return !p.hidden;}),p=ps[ps.length-1];if(!p)return;"
          "var h=p.querySelector('.rt-pop-head'),t=p.querySelector('.rt-pop-title'),o=h.querySelector('[data-pop-date-el]');if(o)o.remove();h.style.paddingRight='';h.classList.toggle('cause-nohr',!!src.getAttribute('data-pop-head'));"
          "if(src.getAttribute('data-pop-head'))t.innerHTML=src.getAttribute('data-pop-head');"
          "var d=src.getAttribute('data-pop-date');if(d){var s=document.createElement('span');s.setAttribute('data-pop-date-el','1');s.textContent=d;"
          f"s.style.cssText='position:absolute;top:12px;right:52px;height:32px;line-height:32px;font-size:{dk.TINY};color:{dk.SUB};white-space:nowrap;';"
          "h.appendChild(s);h.style.paddingRight='104px';}},0);},true);"
          # 라벨 탭 — 누른 탭의 라벨이 붙은 줄만 보이고, 선택 꼴(굵은 검정 + 1px 검정 외곽선)을 옮기고 맨 위로 올린다
          "document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-cause-tab]');if(!b)return;e.preventDefault();e.stopPropagation();"
          "var bar=b.parentNode,box=bar.parentNode,x=b.getAttribute('data-cause-tab');"
          "[].slice.call(bar.children).forEach(function(c){var on=c===b;c.setAttribute('aria-pressed',on?'true':'false');c.style.color=on?'#111':'#333';c.style.fontWeight=on?'700':'400';c.style.boxShadow=on?'inset 0 0 0 1px #111':'none';});"
          "[].slice.call(box.querySelectorAll('[data-labs]')).forEach(function(r){r.hidden=r.getAttribute('data-labs').indexOf('|'+x+'|')<0;});box.scrollTop=0;},true);"
          # 상승 · 하락 탭 — 누른 쪽만 보이고 고른 탭을 그 쪽 색으로
          "document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-cause-side]');if(!b)return;e.preventDefault();e.stopPropagation();"
          "var box=b.closest('[data-cause-sides]'),x=b.getAttribute('data-cause-side');"
          "[].slice.call(b.parentNode.children).forEach(function(c){var on=c===b;c.setAttribute('aria-pressed',on?'true':'false');c.style.borderColor=on?c.getAttribute('data-col'):'#E2E8F0';c.style.color=on?c.getAttribute('data-col'):'#333';c.style.fontWeight=on?'700':'400';});"
          "[].slice.call(box.querySelectorAll('[data-side]')).forEach(function(p){p.hidden=p.getAttribute('data-side')!==x;});},true);"
          # 지난 기간 버튼 — 누를 때마다 한 주씩 더, 다 열면 접기
          "document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-cause-past]');if(!b)return;e.preventDefault();e.stopPropagation();"
          "var box=b.closest('[data-cause-weeks]'),max=+box.getAttribute('data-cause-weeks'),n=+b.getAttribute('data-cause-past');n=n>=max?0:n+1;b.setAttribute('data-cause-past',n);"
          "[].slice.call(box.querySelectorAll('[data-past]')).forEach(function(w){w.hidden=+w.getAttribute('data-past')>n;});"
          "b.querySelector('[data-past-label]').textContent=n>=max?'접기':'지난 '+(n+1)+'주일 전 거래일 보기';b.querySelector('[data-past-chev]').style.transform=n>=max?'rotate(180deg)':'';},true);</script>")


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
    body = f'<div data-news-pop-body="{dk.esc(pid)}" data-news-pop-title="{dk.esc(d["label"])} 상승 · 하락 요인" hidden>{day_tabs(d["rows"]) if d.get("fold") else side_groups(d["rows"])}</div>'
    return f'<div data-news-pop="{dk.esc(pid)}" role="button" tabindex="0" style="cursor:pointer;padding:{CD.FLAT_PAD}px 0;border-top:1px solid {line};">{head}{lines}{body}</div>'


def card(key, c):
    t, past = c["days"][0], c["days"][1:]
    ans, theme, col = card_answer(t)
    line = CD.line_col(theme)
    why = explain_bodies(key, c["days"]) if t.get("fold") else ""   # 줄을 그리기 앞에 — 팝업 번호를 줄에 단다
    body = factor_fold(key, t, line, theme) if t.get("fold") else factor_groups(t, line)
    if c.get("note"):   # 무엇을 모은 줄인지 — 업종 카드
        body = row(f'<span style="display:block;font-size:{dk.STATE_SENT_FS};line-height:{dk.LH_EMPH};color:#111;word-break:keep-all;">{dk.esc(c["note"])}</span>', "") + body
    if past and t.get("fold"):
        body = f'<span data-qmore-end="1" style="display:block;">{body}{past_fold(key, past, line, theme)}</span>'
    elif past:
        more = CD.more_details(f"지난 {len(past)}거래일 보기", f'<div><div style="margin-top:{CD.ROW_GROUP_GAP}px;padding:{CD.FLAT_PAD}px 0;font-size:{dk.EMPH_Q};line-height:{dk.LH_EMPH_Q};font-weight:700;color:#111;">지난 {len(past)}거래일</div>' + "".join(day_row(key, d, line) for d in past) + "</div>", theme)   # 테마 JS 가 묶음 하나를 버튼 위로 옮긴다
        body = f'<span data-qmore-end="1" style="display:block;">{body}{more}</span>'
    out = CD.question_card(NAME, ans, theme, col, [(body, "html")])
    return CD.end_fix(out).replace('<div style="', '<div data-cause-card="1" style="', 1) + why


GRID = '<div data-cards="1" data-grid="cards" style="margin:0 0 8px;">'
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
            c["days"] = record_days(c["key"], c["sym"], *c["records"], c["name"], c.get("en", ""), c.get("down", False))
        if c.get("kr"):
            c["days"] = kr_days(c["sym"], *c["kr"], c["who"], c["alias"])
        for d in c["days"]:
            d["clear"] = None if c.get("kr") else ledger_clear(c.get("key", c["sym"]), d["day"])
        req = urllib.request.Request(c["url"], headers={"User-Agent": "Mozilla/5.0"})
        page = urllib.request.urlopen(req, timeout=40).read().decode("utf-8")
        html = card(key, c)
        if c.get("open"):   # 목업에서만 — 펼친 채로, 화면이 카드 자리에서 시작
            html = html.replace('<details data-acc="1">', '<details data-acc="1" open>', 1) + OPEN_JS
        if c.get("records"):
            html += POP_JS
        page = put(page, html)
        page = re.sub(r"AIza[0-9A-Za-z_\-]{35}", "__NF_FIREBASE_KEY__", page)   # 목업 서버가 보낼 때 다시 끼운다(dk.write_mock 과 같음)
        page = re.sub(r"<title>.*?</title>", f'<title>{NAME} · {dk.esc(c["title"])} — 목업</title>', page, count=1, flags=re.S)
        path = os.path.join(HERE, "output", f"mock_cause_{key}.html")
        open(path, "w", encoding="utf-8").write(page)
        print(path, len(page) // 1024, "KB")


if __name__ == "__main__":
    main()
