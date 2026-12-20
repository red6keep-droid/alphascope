"""자유 문장 공시(투자판단 관련 주요경영사항 · 소송 등의 판결 · 결정) 읽기 — 원문 내용으로 회사 쪽 방향을 정해 기록한다.

순서: ① 파이썬이 먼저 끝내는 것(본문이 빈 정정 공시 = 없음) ② Gemini 가 읽음(사슬 `disclosure-read`, 프롬프트 = disclosure_ai/*.md)
③ 파이썬이 답을 검사 — 방향은 정하지 않고 검사만:
   - 형식(성격 · 방향 값)
   - 근거 구절이 제목 · 본문에 글자 그대로 있나(공백 · HTML 글자는 풀고 대조)
   - 판결 돈(가) 사건: 주문의 소송비용 부담에서 회사 몫(%)을 파이썬이 셈해 프롬프트에 넣어 주고, 답이 그 몫의 방향(30% 밑 ▲ · 30 ~ 50% 없음 · 50% 넘음 ▼)과 다르면 갈림
   - 투자판단 임상 · 허가(나): 서식 `승인일` 칸이 비었는데(신청 단계) ▲ 이거나, 날짜가 있는데(승인) ▲ 가 아니면 갈림(정정 공시는 건너뜀)
결과 check = 통과(방향 그대로 기록) · 버림 · 갈림(방향 칸 비움, 모델 답은 ai_dir 에 남김 — 주마다 점검).

    read(title, text, corp, pool) -> dict   # dart_docs.py 가 부른다
"""

import html
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT_VER = {"j": "3", "i": "4"}   # 판결 3판 · 투자판단 · 기타경영사항 4판(12-15 Haiku → Gemini 시험 뒤)
FREE = re.compile(r"투자판단관련주요경영사항|소송등의판결|기타경영사항")   # 기타경영사항 = 4판 표(12-15 Haiku 2024 138건 → Gemini 시험 뒤)
UP, DOWN, NONE = "▲", "▼", "없음"
DIRS = {UP, DOWN, NONE, "모름"}

_n = lambda s: re.sub(r"\s+", "", s or "").replace("&amp;", "&")
_sq = lambda s: re.sub(r"\s+", "", html.unescape(s or ""))


def is_free(title):
    """공시 제목을 정규화한 뒤 FREE 패턴(투자판단관련주요경영사항 · 소송등의판결 · 기타경영사항) 중 하나가 들었는지 본다."""
    return bool(FREE.search(_n(title)))


def is_judgment(title):
    """정규화한 공시 제목에 「판결」 글자가 있으면 True."""
    return "판결" in _n(title)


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


_PROMPTS = {}


def _prompt(judgment):
    k = "judgment" if judgment else "invest"
    if k not in _PROMPTS:
        with open(os.path.join(HERE, "disclosure_ai", f"{k}.md"), encoding="utf-8") as f:
            _PROMPTS[k] = f.read()
    return _PROMPTS[k]


def case_no(body):
    """본문에서 「사건번호」 뒤의 값을 찾아 돌려준다. 없으면 None."""
    m = re.search(r"사건번호\s*([^\s]+)", body)
    return m.group(1) if m else None


def read(title, text, corp, pool):
    """원문 전체 글 -> 기록 칸(dict). pool = llm_chain.LLMPool('disclosure-read')."""
    body = body_of(text)
    j = is_judgment(title)
    row = {"reader": "gemini", "prompt": ("j" + PROMPT_VER["j"]) if j else ("i" + PROMPT_VER["i"]), "case_no": case_no(body) if j else None}
    p = pre(title, body)
    if p:
        return {**row, "reader": "python", "dir": p[0], "how": p[1], "check": "통과", "check_why": ""}
    share = company_cost_share(body, corp) if j else None
    extra = f"\n파이썬이 셈한 회사 소송비용 몫: {'셀 수 없음' if share is None else f'{share}%'}\n" if j else ""
    prompt = (_prompt(j) + "\n\n## 이번 공시 (한 건) — 답은 JSON 하나만\n"
              f"회사(corp): {corp}\n공시 이름: {title}\n본문:\n{html.unescape(body)}\n{extra}")
    try:
        ans = pool.generate_json(prompt, temperature=0.0)
        model = pool.last_model
    except Exception as e:  # noqa: BLE001
        return {**row, "dir": None, "how": "AI 읽기 실패", "check": "읽지 못함", "check_why": str(e)[:160]}
    res, d, why = check(ans, title, body, j, share)
    ans = ans if isinstance(ans, dict) else {}
    return {**row, "model": model, "dir": d, "how": "AI 읽기", "check": res, "check_why": why, "share": share,
            "kind": ans.get("kind"), "ai_dir": ans.get("dir"), "evidence": str(ans.get("evidence") or "")[:200],
            "why": str(ans.get("why") or "")[:200]}
