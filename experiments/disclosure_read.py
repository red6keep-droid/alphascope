"""자유 문장 공시(투자판단 관련 주요경영사항 · 기타경영사항 · 소송 등의 판결 · 결정 · 답변 · 계획 5종류) 읽기 — 원문 내용으로 회사 쪽 방향을 정해 기록한다.
답변 · 계획 5종류(풍문 해명 · 조회공시 답변 · 수시공시 · 장래사업 계획 · 기업가치 제고 계획)는 모델이 사실 칸(change = 새로 · 올림 · 내림 · 그대로 ·
prior = 앞 값 구절)을 함께 내고, decide_rest 가 표대로 방향을 정한다(그대로 = 없음 · 처음 내놓은 목표 = 없음 · 앞 값이 원문에 없으면 견주지 않음 ·
미확정 답변에 새 사실(매각 검토 · 계약 · 선정 등) 없이 ▼ 면 없음 · 시설 투자 ▲ = 없음). 풍문 해명 · 조회공시 답변이 부인 · 미확정뿐이면
`유보`(진위 · 결과가 아직 — 재공시 예정일 hold_until 까지 뒤 공시와 이어서 판정, 12-17).

순서: ① 파이썬이 먼저 끝내는 것(본문이 빈 정정 공시 = 없음) ② Gemini 가 읽음(사슬 `disclosure-read`, 프롬프트 = disclosure_ai/*.md)
③ 파이썬이 답을 검사 — 방향은 정하지 않고 검사만:
   - 형식(성격 · 방향 값)
   - 근거 구절이 제목 · 본문에 글자 그대로 있나(공백 · HTML 글자는 풀고 대조)
   - 판결 돈(가) 사건: 주문의 소송비용 부담에서 회사 몫(%)을 파이썬이 셈해 프롬프트에 넣어 주고, 답이 그 몫의 방향(30% 밑 ▲ · 30 ~ 50% 없음 · 50% 넘음 ▼)과 다르면 갈림
   - 투자판단 임상 · 허가(나): 서식 `승인일` 칸이 비었는데(신청 단계) ▲ 이거나, 날짜가 있는데(승인) ▲ 가 아니면 갈림(정정 공시는 건너뜀)
결과 check = 통과(방향 그대로 기록) · 버림 · 갈림(방향 칸 비움, 모델 답은 ai_dir 에 남김 — 주마다 점검).

    read(title, text, corp, pool) -> dict   # dart_docs.py 가 부른다
"""

import difflib
import html
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT_VER = {"j": "3", "i": "4", "r": "6"}   # 판결 3판 · 투자판단 · 기타경영사항 4판 · 답변 · 계획 5종류 6판
# 답변 · 계획 5종류(풍문 해명 · 조회공시 답변 · 수시공시 · 장래사업 계획 · 기업가치 제고 계획) = 6판 표 + 파이썬 판정(decide_rest)
REST = re.compile(r"풍문또는보도에대한해명|조회공시요구.*답변|수시공시의무관련사항|장래사업ㆍ경영계획|기업가치제고계획(?!예고)")
FREE = re.compile(r"투자판단관련주요경영사항|소송등의판결|기타경영사항|" + REST.pattern)
UP, DOWN, NONE = "▲", "▼", "없음"
DIRS = {UP, DOWN, NONE, "모름"}

_n = lambda s: re.sub(r"\s+", "", s or "").replace("&amp;", "&")
_sq = lambda s: re.sub(r"\s+", "", html.unescape(s or ""))


def is_free(title):
    return bool(FREE.search(_n(title)))


def is_judgment(title):
    return "판결" in _n(title)


def is_rest(title):
    return bool(REST.search(_n(title))) and not is_judgment(title)


def body_of(text):
    """원문 전체 글에서 서식 본문(1. 제목 · 사건의 명칭 ~ ※ 관련공시 앞). 자르지 않는다."""
    m = re.search(r"1\.\s*(사건의 명칭|제목|소송)", text)
    t = text[m.start():] if m else text[text.find("}", text.rfind(".xforms_input")) + 1:]
    return re.split(r"※\s*관련공시", t)[0].strip()


def pre(title, body):
    """AI 를 부르기 전에 끝내는 것 — (방향, 까닭) 또는 None."""
    if "정정" in (title or "") and len(_sq(body)) < 60:
        return NONE, "본문이 빈 정정 공시 — 바뀐 곳이 안 보임(새 재료 아님)"
    t = _n(title)
    if "조회공시요구" in t and "답변" not in t:
        return NONE, "거래소 물음 — 재료는 답변 공시"
    if "기업가치제고계획예고" in t:
        return NONE, "계획 발표 예고 — 재료는 계획 공시"
    if re.search(r"배당\s*기준일", title or "") or re.search(r"제목[^.]{0,40}배당\s*기준일", body or ""):
        return NONE, "배당기준일 안내 — 일정 안내(배당 여부 · 금액은 뒤 공시가 재료)"
    return None


# ---------------------------------------------------------------- 판결: 회사 소송비용 몫
ROLE = r"(반소피고\(본소원고\)|본소원고\(반소피고\)|반소원고\(본소피고\)|본소피고\(반소원고\)|원고|피고|신청인|피신청인|채권자|채무자)"


def _role(x):
    x = x or ""
    if re.match(r"원고|신청인|채권자|반소피고\(본소원고\)|본소원고", x):
        return "원고"
    if re.match(r"피고|피신청인|채무자|반소원고\(본소피고\)|본소피고", x):
        return "피고"
    return None


def _corp_key(corp):
    return re.sub(r"\(주\)|주식회사|㈜|\s", "", corp or "")


def _side(body, corp):
    """회사 자리(원고 · 피고) — 서식 `2. 원고` 칸 → `자리 : 회사` 꼴 → 못 읽으면 None."""
    key = _corp_key(corp)[:4]
    m = re.search(r"2\.\s*원고\s*(?:ㆍ\s*신청인|\(\s*신청인\s*\))?\s*(.{1,80}?)\s*3\.", body)
    if m and key:
        return "원고" if key in re.sub(r"\s", "", m.group(1)) else "피고"
    m = re.search(ROLE + r"(들)?[:：]?(\(주\)|주식회사|㈜)?" + re.escape(_corp_key(corp)[:8]), _n(body)[:2500])
    return _role(m.group(1)) if m else None


def _order(body):
    m = re.search(r"3\.\s*(?:결정ㆍ판결내용|판결ㆍ결정내용|결정|판결|주요내용)(.*?)[45]\.\s*(?:결정|판결|사실발생)", body)
    sec = m.group(1) if m else body[:900]
    return _n(re.split(r"청구취지|신청취지", sec)[0])


def _plaintiff_cost(o):
    if re.search(r"(소송|항소|상고|중재|신청)?비용(은|중[^.]*?)각자부담", o) and not re.search(r"\d+%", o):
        return None
    m = re.search(r"(\d+)/(\d+)는원고", o) or re.search(r"(\d+)분의(\d+)는원고", o)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        num, den = (a, b) if "/" in m.group(0) else (b, a)
        return round(100 * num / den)
    m = re.search(r"(\d+)%?[^.]{0,6}?는원고", o) or re.search(r"원고가(\d+)%", o)
    if m:
        return int(m.group(1))
    m = re.search(r"(\d+)%는피고", o)
    if m:
        return 100 - int(m.group(1))
    m = re.search(r"비용은(모두)?" + ROLE + r"[^이가.]{0,14}?(들)?(이|가)(모두)?부담", o)
    if m:
        return 100 if _role(m.group(2)) == "원고" else 0
    return None


def company_cost_share(body, corp):
    """회사 소송비용 몫(%) — 주문에서 셀 수 있고 회사 자리를 읽었을 때만, 아니면 None."""
    pc = _plaintiff_cost(_order(body))
    me = _side(body, corp)
    if pc is None or me is None:
        return None
    return pc if me == "원고" else 100 - pc


def _by_share(s):
    return DOWN if s > 50 else UP if s < 30 else NONE


# ---------------------------------------------------------------- 검사
def check(ans, title, body, judgment, share=None):
    """-> (check, 방향 또는 None, 까닭)"""
    kinds = set("가나다라마바사") if judgment else set("가나다라마바사아자")   # 자 = 회사 운영 · 안내(4판)
    if not isinstance(ans, dict) or ans.get("kind") not in kinds or ans.get("dir") not in DIRS:
        return "버림", None, "형식"
    ev = _sq(ans.get("evidence"))
    if not ev or ev not in _sq((title or "") + body):
        return "버림", None, "근거가 원문에 없음"
    if ans["dir"] == "모름":
        return "버림", None, "모델이 모름"
    if judgment and ans["kind"] == "가" and share is not None and _by_share(share) != ans["dir"]:
        return "갈림", None, f"회사 비용 몫 {share}% → {_by_share(share)}"
    if not judgment and ans["kind"] == "나" and "정정" not in (title or "") and not re.search(r"결과|CSR|톱라인|Topline", _sq(body)[:300]):
        nb = _sq(body)
        if re.search(r"승인일(\(결정일\))?-", nb) and ans["dir"] == UP:
            return "갈림", None, "승인일 칸이 빔(신청 단계)인데 ▲"
        if re.search(r"승인일(\(결정일\))?\d{4}-\d{2}-\d{2}", nb) and ans["dir"] != UP and not re.search(r"취하|철회|반려|중단", nb[:400]):
            return "갈림", None, f"승인일 칸에 날짜(승인)인데 {ans['dir']}"
    return "통과", ans["dir"], ""


# ---------------------------------------------------------------- 답변 · 계획 5종류(6판): 모델의 사실 칸(change · prior)을 표에 대어 파이썬이 방향을 정함
CHANGES = {"새로", "올림", "내림", "그대로", "해당없음"}
_strip = lambda s: re.sub(r"[\s\"'“”‘’`·,.()\[\]<>「」『』:;~\-–—/]", "", html.unescape(s or ""))
CONCRETE = r"체결|계약|양해각서|MOU|SPA|우선협상|선정|청산|조달(을|이)?\s*(완료|마쳤|결정)|구매의향|입찰|제안|인수의향|제출|상장예비심사|제소|피소|소송|가처분|고소|고발"   # 12-17 `조달 목적` 은 새 사실 아님 · 소송 당함 · 낸 것은 새 사실


def in_text(ev, src):
    """근거가 원문에 있나 — 글자 그대로(공백 · 문장 부호 무시). 줄임표로 나뉜 조각은 순서대로 모두 있어야 함."""
    if not ev or not _strip(ev):
        return False
    s, pos = _strip(src), 0
    parts = [p for p in (_strip(x) for x in re.split(r"\.{2,}|…", ev)) if p]
    for p in parts:
        if len(p) < 4 and len(parts) > 1:
            continue
        k = s.find(p, pos)
        if k < 0:
            return False
        pos = k + len(p)
    return True


def _answer_part(body):
    """풍문 해명 · 조회공시 답변에서 회사가 쓴 답만 — 보도 제목 · 인용(따옴표 안)은 뺀다."""
    m = re.search(r"해명\s*내용|2\.\s*내용", body or "")
    t = (body or "")[m.end():] if m else (body or "")
    return re.sub(r"'[^']*'|\"[^\"]*\"|‘[^’]*’|“[^”]*”", "", t)


def _no_new_fact(body):
    """미확정 답에 새 사실이 없음 — 매각 · 매도를 검토 · 추진한다고 직접 적지 않고, 구체적인 일(계약 · MOU · 선정 등)도 없음."""
    a = _answer_part(body)
    return not re.search(r"(매각|매도)[^.。]{0,40}?(검토|추진\s*중|진행\s*중)", a) and not re.search(CONCRETE, a)


def answer_sig(body):
    """회사 답의 알맹이 — 날짜 · 기간 · 시각 · 공시책임자 · ※ 덧붙임 · 재공시 예정일을 뺀 글자만(되풀이 견주기용, 기록 칸 sig)."""
    a = re.split(r"\(?\s*공시\s*책임자|※|재공시\s*예정일", _answer_part(body))[0]
    a = re.sub(r"본\s*공시는[^.]{0,120}?(입니다|사항임|공시임)\.?", "", a)   # 머리말(재공시 · 해명공시 안내)
    a = re.sub(r"(향후|추후)[^.]{0,60}?재공시[^.]{0,20}", "", a)   # 상투 문장 — 대상만 다른 답이 같아 보이지 않게
    a = re.sub(r"현재까지[^.]{0,40}?(없습니다|않았습니다|없음)", "", a)
    a = re.sub(r"다양한\s*(전략적\s*)?(방안|방법)[^.]{0,15}?(검토|진행)\s*(중|하고)[^.]{0,10}", "", a)
    a = re.sub(r"\d{4}\s*[.년-]\s*\d{1,2}\s*[.월-]\s*\d{1,2}\s*일?|\d+\s*개월|\d{1,2}:\d{2}", "", a)
    return re.sub(r"[\W_]+", "", a)[:600]


def is_repeat(body, priors):
    """같은 회사 앞 공시(priors = answer_sig 목록) 가운데 답이 거의 같은(0.9 이상) 것이 있나 — 있으면 새 사실 없는 되풀이."""
    s = answer_sig(body)
    return len(s) >= 20 and any(difflib.SequenceMatcher(None, s, p).ratio() >= 0.9 for p in priors if p)


def _old_return_policy(body):
    """이미 정한 주주환원 정책의 실행 — `기 발표한 정책에 따른 실행`을 직접 적음(기간으로 가리기는 시험에서 맞던 것을 깨 뺌, 12-17)."""
    return bool(re.search(r"기\s*발표한?[^.]{0,30}정책[^.]{0,20}따른\s*실행", re.sub(r"\s+", " ", body or "")))


def decide_rest(ans, title, body, priors=()):
    """-> (check, 방향 또는 None, 까닭). check = 통과 · 파이썬(파이썬이 표대로 방향을 고침) · 버림 · 갈림."""
    if not isinstance(ans, dict) or ans.get("kind") not in set("가나다라마바사아자") or ans.get("dir") not in DIRS:
        return "버림", None, "형식"
    ch = ans.get("change")
    if ch not in CHANGES:
        return "버림", None, "형식(change)"
    src = (title or "") + (body or "")
    if not in_text(ans.get("evidence"), src):
        return "버림", None, "근거가 원문에 없음"
    k, d = ans["kind"], ans["dir"]
    if "[첨부추가]" in (title or ""):   # 12-17 — 본문은 원공시 그대로 · 첨부 서류만 더함(방향은 원공시 줄에 이미 있음)
        return ("통과" if d == NONE else "파이썬"), NONE, "첨부만 더한 공시 — 본문은 앞 공시와 같음"
    if d == "모름":
        return "버림", None, "모델이 모름"
    if ch == "그대로":
        return ("통과" if d == NONE else "파이썬"), NONE, "그대로(재확인 · 이행 · 새 사실 없음) = 없음"
    if d in (UP, DOWN) and HOLD_T.search(_n(title)) and is_repeat(body, priors):   # 12-17 — 앞 공시 답을 되풀이한 재공시
        return "파이썬", NONE, "앞 공시와 같은 답의 되풀이 — 새 사실 없음"
    if k == "자":
        return ("통과" if d == NONE else "파이썬"), NONE, "회사 운영 · 안내 = 없음"
    if k == "라" and d == UP:
        return "파이썬", NONE, "시설 투자 · 출자 · 연구는 늘려도 없음"
    if ch in ("올림", "내림") and not in_text(ans.get("prior"), src):
        ch = "새로"   # 앞 값이 원문에 없으면 견줄 수 없음
    if ch == "새로" and d == UP and k in "라아" and re.search(r"장래사업|경영계획|영업실적등에대한전망", _n(title)):
        return "파이썬", NONE, "처음 내놓은 목표 — 견줄 앞 값 없음"
    if d == DOWN and "미확정" in _n(title) and _no_new_fact(body):   # 12-17 넓힘(성격 줄 상관없이) — read() 의 hold 가 유보로
        return "파이썬", NONE, "미확정 답변 — 매각 검토 · 구체적인 일을 직접 적지 않음(새 사실 없음)"
    if k == "바" and d == UP and ch != "올림" and _old_return_policy(body):   # 12-17
        return "파이썬", NONE, "이미 정한 주주환원 정책의 실행(기 발표 정책에 따른 실행이라고 적음)"
    if k == "아" and ((ch == "올림" and d != UP) or (ch == "내림" and d != DOWN)):
        return "갈림", None, f"앞 값 {ch} 인데 {d}"
    if k == "바" and d == UP and ch not in ("새로", "올림"):
        return "갈림", None, f"주주환원 ▲ 인데 change {ch}"
    return "통과", d, ""


# ---------------------------------------------------------------- 유보: 부인 · 미확정 답변 (12-17 사용자 결정)
HOLD = "유보"   # 재료일 수 있으나 진위 · 결과가 아직 — 뒤 공시 · 사건과 이어서 판정, 그때까지 통계에서 뺌
HOLD_T = re.compile(r"풍문또는보도에대한해명|조회공시요구.*답변")
# 부인 · 미확정 낱말 — 수집기 material-direction/dir_v2.py DENY · UNDEC 와 같은 목록(12-17 맞춤, 고칠 땐 두 곳 같이)
DENY = (r"\(부인\)|해명\s*\(?부인|부인(했|하|한)|부정했|사실\s*무근|사실이\s*아[니님]|사실과\s*다르|가짜\s*뉴스|허위\s*보도|오보|근거\s*없는|전혀\s*없다고"
        r"|(검토|추진|논의)(하고|한)?\s*(있지|바)\s*(않|없)|(추진|검토|진행|고려)하지\s*않|계획이?\s*없|(전달|통보|제안|요청)(받은|된)\s*바\s*(가\s*)?없"
        r"|(확정|결정|정해진|확인된|구체화된)\s*된?\s*(바|사항)\s*(가|는|은)?\s*없|(확정|결정)되지\s*않았|정해지지\s*않았|아직\s*정해진\s*(것|게)\s*없")

FINAL = r"최종\s*답변|합의에\s*이르지\s*못"


def hold(title, body, d):
    """풍문 해명 · 조회공시 답변이 부인 · 미확정뿐(파이썬 · 모델 판정이 없음)이면 유보. 새 사실로 ▲ · ▼ 가 난 것은 그대로."""
    t = _n(title)
    if d != NONE or not HOLD_T.search(t) or "중요정보없음" in t:
        return d
    if re.search(FINAL, _answer_part(body)):   # 결론이 난 최종 답(협상 결렬 등)은 기다릴 일이 아님 — 12-17 Opus 검수
        return d
    if "미확정" in t or re.search(DENY, _answer_part(body)):
        return HOLD
    return d


def hold_due(body, date):
    """유보를 다시 볼 날(YYYY-MM-DD) — `재공시예정일` 칸, 없으면 공시일 + `n개월 내 재공시`, 둘 다 없으면 None."""
    b = re.sub(r"\s+", " ", body or "")
    m = re.search(r"재공시\s*예정일\s*:?\s*(\d{4})[-.]\s*(\d{1,2})[-.]\s*(\d{1,2})", b)
    if m:
        return f"{m[1]}-{int(m[2]):02d}-{int(m[3]):02d}"
    m = re.search(r"(\d{1,2})\s*개월\s*(이)?\s*내", b)
    if m and re.match(r"\d{4}-\d{2}-\d{2}$", date or ""):
        y, mo, dd = int(date[:4]), int(date[5:7]) + int(m[1]), int(date[8:])
        y, mo = y + (mo - 1) // 12, (mo - 1) % 12 + 1
        last = [31, 29 if y % 4 == 0 and (y % 100 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mo - 1]
        return f"{y}-{mo:02d}-{min(dd, last):02d}"
    return None


_PROMPTS = {}


def _prompt(judgment, rest=False):
    k = "rest" if rest else "judgment" if judgment else "invest"
    if k not in _PROMPTS:
        with open(os.path.join(HERE, "disclosure_ai", f"{k}.md"), encoding="utf-8") as f:
            _PROMPTS[k] = f.read()
    return _PROMPTS[k]


def case_no(body):
    m = re.search(r"사건번호\s*([^\s]+)", body)
    return m.group(1) if m else None


def read(title, text, corp, pool, priors=()):
    """원문 전체 글 -> 기록 칸(dict). pool = llm_chain.LLMPool('disclosure-read').
    priors = 같은 회사 앞 공시의 답 알맹이(기록 칸 sig) — 답변 · 계획 5종류의 되풀이 재공시를 가림."""
    body = body_of(text)
    j = is_judgment(title)
    r = is_rest(title)
    pv = ("j" + PROMPT_VER["j"]) if j else ("r" + PROMPT_VER["r"]) if r else ("i" + PROMPT_VER["i"])
    row = {"reader": "gemini", "prompt": pv, "case_no": case_no(body) if j else None}
    p = pre(title, body)
    if p:
        return {**row, "reader": "python", "dir": p[0], "how": p[1], "check": "통과", "check_why": ""}
    share = company_cost_share(body, corp) if j else None
    extra = f"\n파이썬이 셈한 회사 소송비용 몫: {'셀 수 없음' if share is None else f'{share}%'}\n" if j else ""
    prompt = (_prompt(j, r) + "\n\n## 이번 공시 (한 건) — 답은 JSON 하나만\n"
              f"회사(corp): {corp}\n공시 이름: {title}\n본문:\n{html.unescape(body)}\n{extra}")
    try:
        ans = pool.generate_json(prompt, temperature=0.0)
        model = pool.last_model
    except Exception as e:  # noqa: BLE001
        return {**row, "dir": None, "how": "AI 읽기 실패", "check": "읽지 못함", "check_why": str(e)[:160]}
    res, d, why = decide_rest(ans, title, body, priors) if r else check(ans, title, body, j, share)
    how = "AI 읽기"
    if res == "파이썬":   # 모델 방향을 표대로 파이썬이 고침 — 기록에는 통과로, 고친 까닭은 how · check_why 에
        res, how = "통과", "AI 읽기 + 파이썬 판정"
    if r and res == "통과" and hold(title, body, d) == HOLD:
        d, how, why = HOLD, "AI 읽기 + 파이썬 유보", (why + " · " if why else "") + "부인 · 미확정 답변 — 뒤 공시와 이어서 판정"
    ans = ans if isinstance(ans, dict) else {}
    extra = {"change": ans.get("change"), "prior": str(ans.get("prior") or "")[:200], **({"sig": answer_sig(body)} if HOLD_T.search(_n(title)) else {})} if r else {}   # sig 는 풍문 · 조회공시 답변 줄만(되풀이 견주기는 이 둘만, 계획 공시는 머리말만 남아 쓸모없음)
    return {**row, "model": model, "dir": d, "how": how, "check": res, "check_why": why, "share": share,
            "kind": ans.get("kind"), "ai_dir": ans.get("dir"), "evidence": str(ans.get("evidence") or "")[:200],
            "why": str(ans.get("why") or "")[:200], **extra}
