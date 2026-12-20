"""미국 8-K 7.01 · 8.01 자유 문장 — 파이썬이 먼저 가르고(AI 0) 못 정한 것만 Gemini 가 읽은 뒤 파이썬이 검사. 가격 없음.

순서(앞에서 정해지면 멈춤):
  other  같은 8-K 에 다른 재료 항목(1.01 · 2.01 · 2.02 · 5.02 …)이 있으면 7.01 · 8.01 은 그 일의 보도자료 · 첨부 — 그 항목이 맡음
  none   재료 아님: 투자자 회의 · 자료 게시 · 통화 일정 · 호주 거래소 자사주 날마다 보고 · 우선주 정기 배당 · 신고서 첨부만
  줄     꼴이 정해진 글: 사채 · 전환사채 · 주식 공모 · 우선주 상환 · 정기 배당 · 실적 전망 · 매각 · 인수 계약 · 인수 완료
  ai     위에서 못 정함 → AI 몫(③ Haiku 시험)

AI 답 검사(check) — 운영 AI(Gemini flash-lite) 답을 본문 낱말로 검사: 인수 · 피인수 · 매각 쪽(본문에 근거 없으면 `유보` · 열린 사슬로 채움) ·
정기 배당 ▲ → 없음 · ▲ 인데 본문에 반대쪽 사실(신주인수권 · 비용 불인정 · 충당금) → 갈림 · 이미 알린 일의 경과 → 없음.

운영(run — quick-data `Disclosure records` 단계, 8-K 원문 읽기 뒤 · 사슬 기록 앞):
  공시 기록(records/disclosures/us)의 7.01 · 8.01 8-K 중 아직 안 읽은 것 → 원문 → classify → line `ai` 만 Gemini(`disclosure-read` 사슬, 한 건에 한 번,
  지시문 = disclosure_ai/us_8k_free.md — Haiku · Gemini 시험과 같은 정의) → check(합병 쪽 근거가 본문에 없으면 같은 회사 열린 합병 사슬 쪽) →
  records/free_text/us 에 줄 · 방향 · 검사(verdict · fix). 원문 · AI 가 실패하면 적지 않고 다음 회차에 다시.

    python experiments/edgar_free_text.py --rec DIR [--limit N]          운영
    python experiments/edgar_free_text.py --trial docs.json --gold rows2   정답지(material-map/gold/us_8k_free_gold.json)와 견줌
"""

import argparse
import json
import os
import re

import edgar_docs as ED

# 일을 담는 항목(원문 읽기 · 이름으로 줄이 정해짐). 3.03 권리 변경 · 5.03 정관 · 5.07 주총 결과는 서류 항목이라 넣지 않음 —
# 우선주 발행이 3.03 · 5.03 과 같이 와도 일은 8.01 에 있다.
OTHER_ITEMS = {"1.01", "1.02", "1.03", "2.01", "2.02", "2.03", "2.04", "2.05", "2.06", "3.01", "3.02",
               "4.01", "4.02", "5.01", "5.02"}
BOILER = re.compile(r"shall not be deemed|is being furnished, not|furnished pursuant to|General Instruction B\.2|"
                    r"Forward[- ]Looking Statements|incorporated by reference into", re.I)


def body(segs):
    """같은 항목 조각들 가운데 정해진 문구가 아닌 것만 이음(머리에 `filed 로 보지 않는다`가 오는 조각은 뺌)."""
    out = []
    for s in segs:
        head = s[:220]
        if BOILER.search(head) and not re.search(r"\bOn [A-Z][a-z]+ \d", head):
            continue
        out.append(s)
    return " ".join(out)


REGULAR_DIV = (r"declar\w+ (?:of |the payment of )?(?:its |a |an )?(?:regular )?(?:quarterly |semi-annual |annual )?(?:cash )?dividend|Regular Quarterly (?:Cash )?Dividend|"
               r"declared? (?:a )?(?:regular )?quarterly cash dividend|(?:first|second|third|fourth) quarter (?:cash )?dividend of \$|"
               r"announc\w* (?:a |an |the )?(?:regular )?(?:semi-annual|interim|quarterly|annual) (?:cash )?dividend|payment of an? interim dividend")   # EXPD · NXPI(12-19 마지막 24건)   # 마지막 = MPWR `the fourth quarter cash dividend of $2.00`(12-19 Gemini 시험)
RULES = [   # (낱말, 줄, 방향, 사슬, 까닭) — 순서가 뜻
    (r"Australian Securities Exchange|ASX", "none", None, None, "호주 거래소 자사주 날마다 보고"),
    (r"(?:redeem|redemption).{0,200}Preferred|Preferred.{0,200}(?:redeem|redemption)", "A9-2", "없음", None, "우선주 상환"),
    (r"[Cc]onvertible (?:Senior )?(?:Notes|Debentures)", "A9-1", "▼", "K3 진행", "전환사채"),
    (r"underwriting agreement.{0,300}[Cc]ommon (?:[Ss]tock|[Ss]hares)|public offering.{0,120}shares of (?:the Company.s )?common stock",
     "A9-1", "▼", "K3 진행", "보통주 공모"),
    (r"equity distribution agreement|at[- ]the[- ]market|[Ff]orward [Ss]ale [Aa]greement", "A9-1", "▼", "K3 진행", "주식 수시 · 선도 매도 계약"),
    (r"(?:principal amount|Notes [Oo]ffering|offering of [^.]{0,80}[Nn]otes)[^.]{0,120}Notes due|[Nn]otes [Oo]ffering|"
     r"tender offers?[^.]{0,120}(?:[Nn]otes|debt securities)|[Ee]xchange [Oo]ffers?\b", "A9-2", "없음", "K14 진행", "사채 · 사채 공개매수"),
    (r"(?:Senior|Floating Rate|Fixed-to-Floating Rate)[^.]{0,40}Notes due|aggregate principal amount of [\d.,]+% Notes",
     "A9-2", "없음", "K14 진행", "사채"),
    (r"sole purpose of this (?:Current Report on )?Form 8-K|solely for the purpose of filing|legal opinion|incorporating such exhibits|for the purpose of incorporating",   # VST(12-19)
     "none", None, None, "신고서 첨부만"),
    (r"Preferred Stock.{0,200}dividend|dividend.{0,200}Preferred Stock", "none", None, None, "우선주 정기 배당"),
    (r"(?:share )?repurchase authorization|(?:authoriz|approv|adopt)\w*.{0,200}(?:share )?repurchase program|authorized (?:the )?repurchase of|repurchase program.{0,120}authoriz\w*.{0,60}up to \$[\d.,]+ (?:billion|million)",
     "A9-3", "▲", "K8 시작", "자사주 매입 승인"),
    (r"increased (?:its )?(?:regular )?quarterly (?:cash )?dividend|raised its regular (?:annual |quarterly )?(?:cash )?dividend|(?:raise|increase)[sd]? (?:its|the) (?:regular )?(?:quarterly )?dividend",
     "A9-3", "▲", None, "배당 올림"),
    (r"(?:sale|issu\w+|offering) of [\d,]+ depositary shares[^.]{0,200}Preferred Stock", "A9-2", "없음", None, "우선주 발행"),
    (REGULAR_DIV, "A9-3", "없음", None, "정기 배당"),
    (r"(?:rais|increas)\w* (?:its )?[^.]{0,80}(?:guidance|outlook)", "A1-2", "▲", None, "전망 올림"),
    (r"(?:reduc|lower)\w* [^.]{0,120}(?:guidance|earnings per share)|updating its full year [^.]{0,40}guidance", "A1-2", "▼", None, "전망 내림"),
    (r"(?:[Ee]arnings|[Ff]inancial|EPS|[Ff]iscal|[Qq]uarter|[Yy]ear|[Rr]evenue) (?:[Gg]uidance|[Oo]utlook)|[Gg]uidance (?:for|update)",
     "A1-2", "첨부", None, "전망 — 숫자는 첨부"),
    (r"(?:agreed|agreements?) to sell|definitive agreements?[^.]{0,80}to sell|to sell (?:its|100%|an? \d+%)", "A8-3", "갈림", "K19 시작", "매각 계약"),
    (r"definitive agreement[^.]{0,120}to acquire|agreement to acquire|definitive agreement[^.]{0,120}(?:the Company|we) will acquire", "A8-2", "없음", "K16 시작", "인수 계약"),   # CRM(12-19)
    (r"complet\w+ (?:of )?(?:its )?(?:previously announced )?acquisition", "A8-2", "없음", "K1 끝", "인수 완료"),
    (r"(?:FTC|Federal Trade Commission|Department of Justice|SEC|attorneys? general)[^.]{0,120}filed (?:a |an )?(?:lawsuit|complaint)|"
     r"filed (?:a |an )?(?:lawsuit|complaint)[^.]{0,80}against the Company", "A15-2", "▼", "K6 시작", "당국 · 상대가 소송 제기"),
    (r"(?:appoint|name|elect|succeed)\w*[^.]{0,150}(?:Chief Executive Officer|Chief Financial Officer|Chair(?:man)? of the Board)",
     "A11-1", "없음", None, "대표 · 재무 책임자 · 의장 선임"),
    (r"appoint\w*|promotions?\b|Leadership", "none", None, None, "그 밖 인사(5.02 와 같은 기준)"),
    (r"moved its headquarters|Annual Meeting|[Bb]ylaws|Advance Notice|financial statements of [^.]{0,60} are incorporated by reference|pro forma",
     "none", None, None, "본사 이전 · 주총 일정 · 재무 서류"),
    (r"\b[Nn]otes due\b|\b[Ss]enior [Nn]otes\b|[Ss]ubordinated [Nn]otes|\bDebentures\b|First Mortgage Bonds", "A9-2", "없음", "K14 진행", "사채"),   # ED · NEE(12-19)
    (r"\bpresentation|investor (?:meetings|conference|day)|meetings with investors|conference call|webcast|"
     r"investor materials|comply with its disclosure obligations", "none", None, None, "투자자 자료 · 회의 · 통화"),
    (r"[Dd]elinquency|[Ww]rite-off|[Cc]harge-[Oo]ff", "A1-4", "없음", None, "정기 신용 통계"),
    (r"assets under management", "A2-1", "없음", None, "운용 자산 정기 발표"),
    (r"for the month (?:and year-to-date periods )?ended|monthly release|month and year-to-date", "A1-4", "첨부", None, "월 실적 · 월 통계"),
    (r"resale by the selling (?:security|stock|share)holders", "none", None, None, "기존 주주 재매도 설명서"),
    (r"\brecast\b|supplemental segment", "none", None, None, "부문 바꿈에 따른 지난 숫자 다시 씀"),
]


def classify(items, segs):
    """items = 8-K 항목 번호 목록 · segs = {항목: [조각]} → {line, dir, chain, why, by}."""
    its = set(items) - {"9.01"}
    other = its & OTHER_ITEMS
    other_res = {"line": "other", "why": "같은 8-K 의 " + " · ".join(sorted(other)) + " 이 맡음", "by": "code"}
    # 다른 일 항목과 같이 오면 7.01 은 그 일의 보도자료 — 읽지 않음. 8.01 은 따로 읽되 못 정하면 그 항목에 맡김
    keys = ("8.01",) if other else ("7.01", "8.01")
    t = " ".join(body(segs.get(k, [])) for k in keys)
    if len(t) < 40:
        return other_res if other else {"line": "ai", "why": "본문을 못 읽음", "by": "code"}
    for pat, line, d, chain, why in RULES:
        if re.search(pat, t):
            if other and line == "none":
                return other_res
            return {"line": line, "dir": d, "chain": chain, "why": why, "by": "code"}
    if other:
        return other_res
    if re.search(r"issued a press release\.?\s+A copy", t):
        return {"line": "exhibit", "dir": "첨부", "why": "보도자료라고만 적힘", "by": "code"}
    return {"line": "ai", "why": "규칙 밖", "by": "code"}


# ---------------------------------------------------------------- AI 답 검사(④ 운영 몫)
# AI(운영 = Gemini flash-lite) 답을 본문 낱말로 검사한다. 12-19 Gemini 30건 시험에서 틀린 꼴만 — 인수 · 피인수 뒤집힘 · 매각 낱말 없는 매각 ·
# 정기 배당 ▲ · 본문 속 반대쪽 사실을 놓친 ▲ · 이미 알린 일의 경과 보고에 방향. 본문에 쪽 근거가 없으면 추측하지 않고 `유보`(헌법 제4조 10항 — 나중에 갱신).
LINES = {"A1-2", "A1-3", "A1-4", "A2-1", "A4", "A5", "A7-3", "A8-1", "A8-2", "A8-3", "A9-1", "A9-2", "A9-3",
         "A11-1", "A12", "A13", "A14", "A15-1", "A15-2", "A20", "none", "exhibit"}
DIRS = {"▲", "▼", "없음", "갈림", "첨부"}
ACQ_WORDS = re.compile(r"(?:agreements?|agreed|definitive agreement)[^.]{0,60}to acquire|(?:the Company|we|its [\w,\- ]{0,40}subsidiar\w+) (?:will|would|agreed to|to) acquire|"
                       r"(?:announc\w* the (?:closing|completion)|ha(?:s|ve) (?:completed|closed)|completed (?:its|the)|closing, [^,]{0,60}, of)[^.]{0,40}?(?:the |its )?(?:previously announced )?acquisition of (?!the Company)|Merger Sub(?:[^.]|\b(?:Inc|Corp|Co|Ltd|L\.?P)\.){0,200}?subsidiary of the Company|"   # 12-19 처음 보는 20건: CRM · VRT · VRSK
                       r"portfolio acquisition|Merger Sub[^.]{0,120}merger? with and into (?!the Company)|surviving[^.]{0,80}wholly[- ]owned subsidiary of the Company|"
                       r"wholly[- ]owned subsidiary of the Company \(“Merger Sub", re.I)   # 끝 = AWK `Merger Sub, a wholly owned subsidiary of the Company`
TARGET_WORDS = re.compile(r"(?:to be|will be|being) acquired by|merge with and into the Company\b[^.]{0,200}wholly[- ]owned subsidiary of (?!the Company)|"
                          r"the Company (?:will|would) (?:become|continue as|survive as) a (?:direct |indirect )?wholly[- ]owned subsidiary of", re.I)
STEP_DONE = re.compile(r"(?:announc\w* the (?:closing|completion)|ha(?:s|ve) (?:completed|closed)|completed (?:its|the)|closing, [^,]{0,60}, of)[^.]{0,40}?(?:acquisition|transaction|merger)", re.I)   # 끝난 합병 · 인수(VRT) → 방향 없음. `Completion … remains subject to`(CTAS) · `expected to close` 는 아님
NEW_SALE = re.compile(r"(?:agreed|agreements?|purchase agreement[^.]{0,80}?) to sell|definitive agreements?[^.]{0,80}to sell", re.I)   # 새 매각 계약 → 갈림(UHS · 파이썬 RULES 와 같은 기준)
SALE_WORDS = re.compile(r"\b(?:sell|sale of|sold|divest\w*|dispos\w+|spin-?off|separat\w+(?! existence)|split|distribution (?:in specie )?of (?:[^.]|\.\d){0,80}shares)\b", re.I)
AGAINST_UP = re.compile(r"\bwarrants?\b|disallow\w*|impairment|\breserve of|\bcharge of|penalt\w+|\bfines?\b|dilut\w+", re.I)   # ▲ 답인데 본문에 반대쪽 사실
RATE_ASK = re.compile(r"filed (?:a |an )?(?:multi-year )?(?:rate plan|rate case|application|request)[^.]{0,120}|requested an? (?:overall )?increase", re.I)   # 요금 신청 단계(DUK) — 결정 전
RATE_DONE = re.compile(r"\bapproved\b|\bapproving\b|issued (?:a |its )?(?:final |written )?orders?|\bdecision\b|\bruling\b", re.I)   # `approve the requested`(DUK 신청)은 아님
STEP_ONLY = re.compile(r"(?:update on|remediation of)[^.]{0,60}previously disclosed", re.I)


def check(ans, text, known_side=None):
    """AI 답 {line, dir, why} + 본문 → {verdict, line, dir, why, fix}. verdict = 통과 · 고침(파이썬 값으로) · 유보(쪽 근거 없음) · 버림(형식).
    known_side = 같은 회사 열린 합병 사슬에서 아는 쪽(A8-1 · A8-2) — 본문에 근거가 없을 때만 쓴다."""
    if not isinstance(ans, dict) or ans.get("line") not in LINES:
        return {"verdict": "버림", "fix": "형식(줄)"}
    line, d = ans["line"], ans.get("dir")
    if line in ("none", "exhibit"):
        return {"verdict": "통과", "line": line, "dir": None, "why": ans.get("why")}
    if d not in DIRS:
        return {"verdict": "버림", "fix": "형식(방향)"}
    out = {"verdict": "통과", "line": line, "dir": d, "why": ans.get("why")}
    fix = []
    if line in ("A8-1", "A8-2", "A8-3"):
        target = TARGET_WORDS.search(text) or ED.target_side(text, None)   # 주식이 돈 · 상대 주식으로 바뀌는 쪽(1.01 원문 읽기와 같은 함수)
        me = ED.self_names(text)
        acq = ACQ_WORDS.search(text) or any(ED.short_name(m).lower() in me for m in re.findall(r"wholly[- ]owned subsidiary of ([A-Z][\w.&’'\- ]{1,40}?)(?:[ ,.(]|$)", text))   # CTAS `… subsidiary of Cintas`
        sale = SALE_WORDS.search(text)
        ev = {k for k, hit in (("A8-1", target), ("A8-2", acq), ("A8-3", sale)) if hit}
        # AI 가 고른 쪽에 본문 근거가 있으면 그대로(BSX = 매각 + 다른 인수가 한 글에). 근거가 한 쪽만 가리킬 때만 고침 · 여럿인데 AI 쪽이 없으면 유보
        side = line if line in ev else next(iter(ev)) if len(ev) == 1 else None
        if side is None and known_side:
            side, src = known_side, "열린 사슬"
        else:
            src = "본문"
        if side is None:
            out.update(verdict="유보", line="A8", fix="합병 · 인수 쪽 근거가 본문에 없음")
            return out
        if side != line:
            out["line"] = side
            fix.append(f"{src}: {line} → {side}")
        if out["line"] in ("A8-1", "A8-2") and d in ("▲", "▼") and STEP_DONE.search(text):
            out["dir"] = "없음"
            fix.append("이미 알린 합병 · 인수의 마무리 단계 → 없음")
        if out["line"] == "A8-3" and d == "없음" and NEW_SALE.search(text) and not re.search(r"previously announced", text, re.I):
            out["dir"] = "갈림"
            fix.append("새 매각 계약 → 갈림")
    if line == "A9-3" and d in ("▲", "▼") and re.search(REGULAR_DIV, text) and not re.search(r"increas|rais|repurchase", text, re.I):   # 자사주 승인이 같이 오면(RJF) ▲ 그대로
        out["dir"] = "없음"
        fix.append("정기 배당 → 없음")
    if out["dir"] == "▲" and AGAINST_UP.search(text):
        out["dir"] = "갈림"
        fix.append(f"반대쪽 사실 `{AGAINST_UP.search(text).group(0)}` → 갈림")
    if line == "A7-3" and out["dir"] in ("▲", "▼") and RATE_ASK.search(text) and not RATE_DONE.search(text):
        out["dir"] = "없음"
        fix.append("요금 신청 단계(결정 전) → 없음")
    if out["dir"] in ("▲", "▼") and STEP_ONLY.search(text):
        out["dir"] = "없음"
        fix.append("이미 알린 일의 경과 → 없음")
    if fix:
        out.update(verdict="고침", fix=" · ".join(fix))
    return out


# ---------------------------------------------------------------- 운영
PROMPT_VER = "u1"   # disclosure_ai/us_8k_free.md — 12-19 Haiku · Gemini 시험 지시문 그대로
CUT = 1800          # AI · 검사에 넘기는 본문 길이(시험과 같음)
AI_FROM = "2026-10-19"   # AI 로 읽는 것은 이날(미국 공시 기록 시작)부터 — 그 전은 지난 공시 채우기(04-19 ~ 10-18, AI 0 · 12-20): 파이썬이 못 가른 글은 `pending: AI 안 읽음`
FETCH_MAX = 150     # 한 회차에 원문을 받는 8-K 수(SEC 요청 사이 0.15초) — 남은 것은 다음 회차(첫 회차 = 10-18 ~ 기록 채우기)
SIDE = {"하는 쪽": "A8-2", "당하는 쪽": "A8-1"}


def segments(t):
    """원문 → {항목: [조각]} — 같은 항목이 여러 번 나오면 모두(머리 문구는 body 가 거름)."""
    ms = list(ED.ITEM.finditer(t))
    out = {}
    for i, m in enumerate(ms):
        out.setdefault(f"{m.group(1)}.{m.group(2)}", []).append(t[m.start(): ms[i + 1].start() if i + 1 < len(ms) else len(t)])
    return out


def text_for(items, segs):
    """8-K 항목 종류에 맞는 본문(7.01 · 8.01)을 이어 붙여 글 길이 한도까지 잘라 돌려준다."""
    keys = ("8.01",) if set(items) & OTHER_ITEMS else ("7.01", "8.01")
    return " ".join(body(segs.get(k, [])) for k in keys)[:CUT]


def _jsonl(rec, kind):
    import glob
    out = []
    for p in sorted(glob.glob(os.path.join(rec, "records", kind, "*.jsonl"))):
        with open(p, encoding="utf-8") as f:
            for x in f:
                try:
                    out.append(json.loads(x))
                except ValueError:
                    pass
    return out


def side_book(rec, free_rows, until=None):
    """회사 → 열린 합병 사슬(K1)에서 아는 쪽(A8-1 · A8-2). 근거 = 그 사슬 공시의 8-K 원문 읽기(1.01 · 2.01 side) ·
    앞서 본문 근거로 정한 자유 문장 줄. 쪽이 둘로 갈리면 비워 둠(추측하지 않음).
    until = 이 날까지 나온 공시만 근거로(그날 알 수 있던 것 — 헌법 제4조 10항)."""
    ok = (lambda r: str(r.get("date") or "") <= until) if until else (lambda r: True)
    try:
        with open(os.path.join(rec, "records", "chains", "open.json"), encoding="utf-8") as f:
            opened = [c for c in (json.load(f).get("us") or []) if c.get("chain") == "K1"]
    except (OSError, ValueError):
        return {}
    cids = {c["cid"]: c["code"] for c in opened}
    ids = {}
    for r in _jsonl(rec, "chains/us"):
        if r.get("cid") in cids and ok(r):
            ids[r["id"]] = cids[r["cid"]]
    found = {}
    for r in _jsonl(rec, "disclosure_docs/us"):
        if r.get("id") in ids and ok(r):
            for it in ("1.01", "2.01"):
                s = SIDE.get((r.get("items") or {}).get(it, {}).get("side"))
                if s:
                    found.setdefault(ids[r["id"]], set()).add(s)
    for r in free_rows:
        if r.get("id") in ids and ok(r) and r.get("line") in ("A8-1", "A8-2") and r.get("side_from") in (None, "본문"):
            found.setdefault(ids[r["id"]], set()).add(r["line"])
    return {k: next(iter(v)) for k, v in found.items() if len(v) == 1}


def run(rec, limit=None):
    """8-K 자유 문장 공시를 파이썬 규칙이나 AI 로 읽어 free_text/us 에 덧붙인다. 새로 적은 줄 수를 돌려준다."""
    if not (os.environ.get("EDGAR_USER_AGENT") or os.environ.get("CONTACT_USER_AGENT")):
        print("::warning::[8-K 자유 문장] 연락처(EDGAR_USER_AGENT) 없음 — 건너뜀")
        return 0
    import day_records as DR
    own = _jsonl(rec, "free_text/us")
    have = {r["id"] for r in own}
    todo = []
    for r in _jsonl(rec, "disclosures/us"):
        items = re.findall(r"Item (\d\.\d\d)", str(r.get("title") or ""))
        if str(r.get("form")) == "8-K" and r.get("url") and r["id"] not in have and {"7.01", "8.01"} & set(items):
            todo.append((r, items))
    todo.sort(key=lambda x: (x[0]["date"], x[0]["id"]))
    wait = max(0, len(todo) - (limit or FETCH_MAX))
    todo = todo[: limit or FETCH_MAX]
    pool = None
    rows, c = [], {"code": 0, "ai": 0, "고침": 0, "유보": 0, "fail": 0, "fail_ai": 0, "no_key": 0, "other": 0, "none": 0}
    prompt_head = None
    for r, items in todo:
        try:
            t = ED.text_of(r["url"])
        except Exception:  # noqa: BLE001 — 다음 회차에 다시
            c["fail"] += 1
            continue
        segs = segments(t)
        got = classify(items, segs)
        row = {"date": r["date"], "source": "edgar", "id": r["id"], "sym": r.get("sym"), "items": items}
        if got["line"] != "ai":
            c["code"] += 1
            c["other"] += got["line"] == "other"
            c["none"] += got["line"] == "none"
            rows.append({**row, **{k: got.get(k) for k in ("line", "dir", "chain", "why")}, "by": "python"})
            continue
        if r["date"] < AI_FROM:
            rows.append({**row, "line": "ai", "dir": None, "chain": None, "why": "지난 공시 채우기 — AI 안 읽음", "by": "python", "pending": "AI 안 읽음"})
            c["old"] = c.get("old", 0) + 1
            continue
        text = text_for(items, segs)
        if not os.environ.get("GEMINI_API_KEY"):
            c["no_key"] += 1
            continue
        if pool is None:
            from llm_chain import LLMPool
            pool = LLMPool("disclosure-read", label="us-8k-free", quiet=True)
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "disclosure_ai", "us_8k_free.md"), encoding="utf-8") as f:
                prompt_head = f.read()
        filing = {"company": r.get("sym"), "date": r["date"], "items": items, "text": text}
        try:
            ans = pool.generate_json(prompt_head + "\nFiling:\n" + json.dumps(filing, ensure_ascii=False), temperature=0.0)
            if isinstance(ans, list):
                ans = ans[0] if ans else {}
        except Exception:  # noqa: BLE001 — 적지 않음 → 다음 회차에 다시
            c["fail_ai"] += 1
            continue
        c["ai"] += 1
        ans = ans if isinstance(ans, dict) else {}
        known = side_book(rec, own + rows, until=r["date"]).get(r.get("sym"))
        chk = check(ans, text, known_side=known)
        out = {**row, "line": chk.get("line"), "dir": chk.get("dir"), "why": str(ans.get("why") or "")[:60], "by": "gemini",
               "model": pool.last_model, "prompt": PROMPT_VER, "verdict": chk["verdict"], "fix": chk.get("fix"),
               "ai_line": ans.get("line"), "ai_dir": ans.get("dir")}
        if "열린 사슬" in str(chk.get("fix") or ""):
            out["side_from"] = "열린 사슬"
        if chk["verdict"] == "유보":
            out["pending"] = "합병 쪽"   # 헌법 제4조 10항 — 쪽이 밝혀지면 갱신할 줄
            c["유보"] += 1
        elif chk["verdict"] == "고침":
            c["고침"] += 1
        rows.append(out)
    n = DR.append_new(rec, "free_text/us", rows)
    bad = sum(1 for x in rows if x.get("verdict") == "버림")
    print(f"[8-K 자유 문장] 파이썬 {c['code']} · AI {c['ai']} · 고침 {c['고침']} · 유보 {c['유보']} · 실패 {c['fail'] + c['fail_ai']}"
          f" (다른 항목에 맡김 {c['other']} · 재료 아님 {c['none']} · 버림 {bad} · 원문 실패 {c['fail']} · AI 실패 {c['fail_ai']}"
          + (f" · 키 없어 미룸 {c['no_key']}" if c["no_key"] else "") + (f" · 지난 공시 AI 안 읽음 {c['old']}" if c.get("old") else "") + (f" · 다음 회차로 {wait}" if wait else "") + f") · 새로 적음 {n}")
    if c["유보"] or bad or c["fail_ai"]:
        print(f"::warning::[8-K 자유 문장] 점검 대기 — 유보 {c['유보']} · 버림 {bad} · AI 실패 {c['fail_ai']}")
    return n


def trial(path, key):
    """정답표와 견주어 8-K 자유 문장 분류가 맞았는지 한 건씩 출력하고, 맞음 · 틀림 · AI 넘김 수를 찍는다."""
    gold = json.load(open(os.path.join(os.path.dirname(__file__), "material-map", "gold", "us_8k_free_gold.json"), encoding="utf-8"))
    g = {x["n"]: x for x in gold[key]}
    docs = json.load(open(path, encoding="utf-8"))
    ok = bad = ai = 0
    for x in docs:
        items = re.findall(r"Item (\d\.\d\d)", x["title"])
        got, want = classify(items, x["segs"]), g[x["n"]]
        lines = want["line"].split("|")
        if got["line"] == "ai" and "ai" not in lines:
            ai += 1
            mark = "AI "
        elif got["line"] in lines and (got["line"] in ("none", "other", "exhibit") or "dir" not in want or got.get("dir") == want["dir"]):
            ok += 1
            mark = "맞음"
        else:
            bad += 1
            mark = "틀림"
        print(f"{mark} {x['n']:>2} {x['sym']:<5} 코드 {got['line']} {got.get('dir') or ''} ({got['why']}) · 정답 {want['line']} {want.get('dir') or ''}")
    print(f"\n맞음 {ok} · 틀림 {bad} · AI 로 넘김 {ai} / {len(docs)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", help="기록 폴더(quick-records) — 운영")
    ap.add_argument("--limit", type=int, help="시험용 — 앞에서 n건만")
    ap.add_argument("--trial", help="원문 조각 파일(docs.json — n · title · segs)")
    ap.add_argument("--gold", default="rows", help="정답지 묶음 — rows(첫 40) · rows2(처음 보는 40) · rows3(전체를 돌린 뒤 처음 보는 50)")
    a = ap.parse_args()
    if a.rec:
        try:
            run(a.rec, a.limit)
        except Exception as e:  # noqa: BLE001 — 공시 기록 · 사슬을 막지 않게
            print(f"::warning::8-K 자유 문장 읽기 실패 — {type(e).__name__}: {e}")
    else:
        trial(a.trial, a.gold)
