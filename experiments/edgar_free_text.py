"""미국 8-K 7.01 · 8.01 자유 문장 — 파이썬이 먼저 가르는 규칙(AI 시험 순서 ②). 가격 없음 · AI 0.

순서(앞에서 정해지면 멈춤):
  other  같은 8-K 에 다른 재료 항목(1.01 · 2.01 · 2.02 · 5.02 …)이 있으면 7.01 · 8.01 은 그 일의 보도자료 · 첨부 — 그 항목이 맡음
  none   재료 아님: 투자자 회의 · 자료 게시 · 통화 일정 · 호주 거래소 자사주 날마다 보고 · 우선주 정기 배당 · 신고서 첨부만
  줄     꼴이 정해진 글: 사채 · 전환사채 · 주식 공모 · 우선주 상환 · 정기 배당 · 실적 전망 · 매각 · 인수 계약 · 인수 완료
  ai     위에서 못 정함 → AI 몫(③ Haiku 시험)

AI 답 검사(check) — 운영 AI(Gemini flash-lite) 답을 본문 낱말로 검사: 인수 · 피인수 · 매각 쪽(본문에 근거 없으면 `유보` · 열린 사슬로 채움) ·
정기 배당 ▲ → 없음 · ▲ 인데 본문에 반대쪽 사실(신주인수권 · 비용 불인정 · 충당금) → 갈림 · 이미 알린 일의 경과 → 없음.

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
    (r"[Cc]onvertible (?:Senior )?Notes", "A9-1", "▼", "K3 진행", "전환사채"),
    (r"underwriting agreement.{0,300}[Cc]ommon (?:[Ss]tock|[Ss]hares)|public offering.{0,120}shares of (?:the Company.s )?common stock",
     "A9-1", "▼", "K3 진행", "보통주 공모"),
    (r"equity distribution agreement|at[- ]the[- ]market|[Ff]orward [Ss]ale [Aa]greement", "A9-1", "▼", "K3 진행", "주식 수시 · 선도 매도 계약"),
    (r"(?:principal amount|Notes [Oo]ffering|offering of [^.]{0,80}[Nn]otes)[^.]{0,120}Notes due|[Nn]otes [Oo]ffering|"
     r"tender offers?[^.]{0,120}(?:[Nn]otes|debt securities)|[Ee]xchange [Oo]ffers?\b", "A9-2", "없음", "K14 진행", "사채 · 사채 공개매수"),
    (r"(?:Senior|Floating Rate|Fixed-to-Floating Rate)[^.]{0,40}Notes due|aggregate principal amount of [\d.,]+% Notes",
     "A9-2", "없음", "K14 진행", "사채"),
    (r"sole purpose of this (?:Current Report on )?Form 8-K|legal opinion|incorporating such exhibits|for the purpose of incorporating",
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
    (r"definitive agreement[^.]{0,120}to acquire|agreement to acquire", "A8-2", "없음", "K16 시작", "인수 계약"),
    (r"complet\w+ (?:of )?(?:its )?(?:previously announced )?acquisition", "A8-2", "없음", "K1 끝", "인수 완료"),
    (r"(?:FTC|Federal Trade Commission|Department of Justice|SEC|attorneys? general)[^.]{0,120}filed (?:a |an )?(?:lawsuit|complaint)|"
     r"filed (?:a |an )?(?:lawsuit|complaint)[^.]{0,80}against the Company", "A15-2", "▼", "K6 시작", "당국 · 상대가 소송 제기"),
    (r"(?:appoint|name|elect|succeed)\w*[^.]{0,150}(?:Chief Executive Officer|Chief Financial Officer|Chair(?:man)? of the Board)",
     "A11-1", "없음", None, "대표 · 재무 책임자 · 의장 선임"),
    (r"appoint\w*|promotions?\b|Leadership", "none", None, None, "그 밖 인사(5.02 와 같은 기준)"),
    (r"moved its headquarters|Annual Meeting|[Bb]ylaws|Advance Notice|financial statements of [^.]{0,60} are incorporated by reference|pro forma",
     "none", None, None, "본사 이전 · 주총 일정 · 재무 서류"),
    (r"\b[Nn]otes due\b|\b[Ss]enior [Nn]otes\b|[Ss]ubordinated [Nn]otes", "A9-2", "없음", "K14 진행", "사채"),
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


def trial(path, key):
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
    ap.add_argument("--trial", required=True, help="원문 조각 파일(docs.json — n · title · segs)")
    ap.add_argument("--gold", default="rows", help="정답지 묶음 — rows(첫 40) · rows2(처음 보는 40) · rows3(전체를 돌린 뒤 처음 보는 50)")
    a = ap.parse_args()
    trial(a.trial, a.gold)
