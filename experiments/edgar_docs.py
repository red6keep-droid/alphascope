"""미국 8-K 원문 읽기 — 항목 이름만으로는 모르는 칸(계약 종류 · 상대 · 인수인지 처분인지 · 누가 물러났나)을 원문에서 뽑아 기록. AI 없음.

    python experiments/edgar_docs.py --rec DIR     (quick-data `Disclosure records` 단계 — 사슬 기록 앞 · 연락처 = EDGAR_USER_AGENT)

읽는 항목(재료 지도 8절 · 가격 원인 판정 기준 11-7):
- 1.01 중요 계약 = 첫 문장에서 무엇을 맺었나 → 합병 · 인수(K1 — 상대 · 하는 쪽 / 당하는 쪽) · 빚(K14 — 신용 · 대출 · 사채) · 주식 발행(K3) · 그 밖 계약(K4).
  본문에 다른 합병이 언급만 되는 계약(신용 계약 고침 등)이 있어 낱말 전체가 아니라 `entered into` 뒤의 계약 이름으로 가른다.
- 2.01 인수 · 처분 완료 = 인수인지 처분인지 · 상대
- 5.02 임원 = 누가(대표 · 재무 책임자 · 이사) · 떠남 / 선임
- 3.02 비등록 주식 발행 = 주식 수 · 쓰임(인수 대가 · 사모 · 전환)
7.01 · 8.01(자유 문장)은 읽지 않는다 — AI 읽기 시험 순서를 따로 밟는다.
→ records/disclosure_docs/us (사실 칸 · 방향 · 어떻게 — 원문은 남기지 않음). 접수 번호마다 한 번만(이미 적은 id 는 건너뜀 · 실패는 다음 회차에 다시).
하루 약 10건 · 요청 사이 0.15초(SEC 초당 10회 안).
"""

import argparse
import html
import os
import re
import sys
import time

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import day_records as DR  # noqa: E402

READ = ("1.01", "2.01", "5.02", "3.02")
UP, DOWN = "▲", "▼"
ITEM = re.compile(r"I\s?t\s?e\s?m\s*(\d)\s?\.\s?(\d\d)", re.I)   # `ITEM 2.01` 대문자 원문도(12-19 — STE 2.01 을 못 찾던 것)
SUFFIX = re.compile(r"\b(?:Inc|Incorporated|Corp|Corporation|Co|Company|Holdings?|Group|Ltd|Limited|LLC|L\.P|LP|plc|PLC|N\.V|S\.A|AG|SE|Trust|the)\b\.?", re.I)


def ua():
    """SEC 는 연락처가 있는 접속 이름만 받는다 — 우리를 밝히는 이름(kr_filing_times.ua 와 같음)."""
    import kr_filing_times as K
    return K.ua()


def text_of(url):
    """URL 의 원문을 받아 HTML 태그를 지우고 공백을 한 칸으로 줄인 글자를 돌려준다. 요청 뒤 0.15초 쉰다."""
    r = requests.get(url, headers={"User-Agent": ua()}, timeout=60)
    time.sleep(0.15)
    r.raise_for_status()
    t = html.unescape(re.sub(r"<[^>]+>", " ", r.text))
    return re.sub(r"\s+", " ", t.replace("​", " "))


def sections(t):
    """원문 → {항목: 그 항목 본문}. 표지의 항목 목록(체크 칸)을 피하려고 같은 항목은 가장 긴 조각을 쓴다."""
    ms = list(ITEM.finditer(t))
    out = {}
    for i, m in enumerate(ms):
        k = f"{m.group(1)}.{m.group(2)}"
        seg = t[m.start(): ms[i + 1].start() if i + 1 < len(ms) else len(t)]
        if len(seg) > len(out.get(k, "")):
            out[k] = seg
    return out


SUB = re.compile(r"Merger Sub|Purchaser Sub|Acquisition (?:Corp|Sub|Co)|Merger Corp|Bidco|Holdco|\bSub\b|the Company|the Lenders|Administrative Agent", re.I)
MERGER = re.compile(r"Plan of Merger|Merger Agreement|Business Combination Agreement|Arrangement Agreement|Transaction Agreement|Separation Agreement"
                    r"|(?:Stock|Share|Equity|Asset|Membership Interests?|Unit) Purchase Agreement|Purchase and Sale Agreement")
OTHER_NONE = re.compile(r"Voting Agreement|Time Sharing Agreement|Tax Benefits Preservation Plan|Rights Agreement|Cooperation Agreement|"
                        r"[Ee]mployment [Aa]greement|[Ss]eparation [Aa]nd [Rr]elease|[Cc]onsulting [Aa]greement")
def _S(n):
    """한 문장 안 n 자 — 이름 속 약어(Inc., N.A.) · 숫자(5.99) 의 점은 문장 끝으로 보지 않음."""
    return r"(?:[^.]|\.(?=[,\d)]|\s\(|\s[a-z]|[A-Z]\.)){0,%d}" % n


TRUST = re.compile(r"contribut\w+[^.]{0,120}(?:Trust|pension|retirement plan)", re.I)
BUYBACK = re.compile(r"accelerated share repurchase|share repurchase agreement|stock repurchase agreement", re.I)
CONVERT = re.compile(r"[Cc]onvertible (?:Senior )?(?:Notes|Debentures|Preferred)")
PUBLIC_EQ = re.compile(r"equity distribution agreement|at[- ]the[- ]market|[Ff]orward [Ss]ale [Aa]greement|[Dd]istribution [Aa]greement" + _S(400) + r"[Ss]ales [Aa]gents?|"
                       r"[Uu]nderwriting [Aa]greement" + _S(300) + r"(?:[Cc]ommon [Ss]t|[Dd]epositary [Ss]hares)")
SALE_AGR = re.compile(r"(?:(?:agreed|agreements?|Agreement[^.]{0,200}?) to (?:cause [^.]{0,80}?)?|definitive agreements?[^.]{0,80}to )(?<!issue and )sell\b"
                      r"(?!(?:[^.]|\.\d){0,160}\b(?:[Nn]otes|[Ss]hares|[Ss]tock|[Ss]ecurities|[Bb]onds|[Dd]ebentures)\b)", re.I)   # 사채 · 주식을 `발행해 파는` 계약(CNP)은 빼고
DEBT_MORE = re.compile(r"[Gg]uarant(?:y|ee)|[Ss]upplemental (?:Trust Deed|[Ii]ndenture)|[Cc]redit [Aa]greement")


def _refers(sec):
    """본문 없이 다른 항목을 끌어 쓴다고만 적힌 항목(머리 빼고 200자 안팎)."""
    b = re.sub(r"\s+", " ", re.sub(r"^\s*I\s?t\s?e\s?m\s*\d\s?\.\s?\d\d\.?[^.]{0,120}?\.", "", sec))
    return len(b) < 260 or bool(re.match(r"\s*(?:The information (?:set forth|included|contained|provided) (?:in|under)|.{0,40}is incorporated (?:herein )?by reference)", b))


DEBT = re.compile(r"credit agreement|loan agreement|term loan|credit facility|revolving|indenture|\bnotes?\b|debentures|commercial paper|bridge|receivables|guarantee", re.I)
EQUITY = re.compile(r"equity distribution|at[- ]the[- ]market|sales agreement|securities purchase agreement|subscription agreement|depositary shares|common stock|preferred stock", re.I)
BAD = re.compile(r"^(?:Inc|LLC|Ltd|L\.?P|N\.A)\b|Agreement|Advisors|Representative|\bPlan\b|Merger\b|Purchaser|Buyer|Seller|Parent|Lenders?|Agent|Bank|Trustee|^(?:certain|other|its|the|each|a|an)\b|Delaware|Israel")
NAME = r"([A-Z][\w.&'’\- ]{1,80}?)(?:,? an? (?:[A-Z][a-z]+ )+(?:corporation|company|limited|partnership|plc)|\s?\(|,| and | pursuant)"


def short_name(s):
    """`Lumentum Holdings Inc.` → `Lumentum` · `New Titan Holdings` → `NewTitan` — 같은 상대를 1.01 · 2.01 · 425 사이에서 맞대는 열쇠."""
    s = re.sub(r"[“”\"'’()]", " ", str(s or ""))
    s = SUFFIX.sub(" ", s)
    return re.sub(r"[\s,.]+", "", s)


OWN_SUB = re.compile(r"^[^“”]{0,120}wholly[- ]owned subsidiary of", re.I)
BUYER_IS_OTHER = re.compile(r"\bwith [^“”]{3,200}\(\s*(?:the )?“\s*(?:Buyer|Purchaser)\s*”")   # 계약 상대가 사는 쪽 = 우리 회사는 파는 쪽(DTE 11-05)


def party_of(text, commas=False):
    """`with X` · `and X`(commas = 계약 당사자 나열의 `, X` 도) 꼴 이름 중 합병용 자회사 · 회사 자신 · 대주단이 아닌 첫 이름.
    이름 바로 뒤가 `… wholly owned subsidiary of` 면 합병하려고 세운 자회사라 상대로 보지 않는다(TPL 11-23)."""
    pat = r"(?:\b(?:with|and) (?:(?:each of|among) )?" + (r"|, " if commas else "") + r")" + NAME
    for m in re.finditer(pat, text):
        n = m.group(1).strip(" ,")
        role = text[m.end(1): m.end(1) + 60]
        if not SUB.search(n) and not BAD.search(n) and len(short_name(n)) > 2 and not re.search(r"“\s*(?:Purchaser|Buyer|Parent|Seller)", role) \
                and not OWN_SUB.search(text[m.end(1): m.end(1) + 200]):
            return n
    return None


def self_names(body):
    """회사 자신을 가리키는 이름 — 첫 문장에서 공시 회사가 먼저 나오며 붙는 정의(`(“Lumentum” or the “Company”)` · `(“Parent”)`).
    인수하는 쪽 공시는 상대를 `the Company` 로 부르기도 해(CRWD 12-11) 첫 정의만 회사 자신으로 본다."""
    m = re.search(r"\(\s*(?:the )?“\s*([^”]{1,40}?)\s*”\s*(?:,? or (?:the )?“\s*([^”]{1,40}?)\s*”)?\s*\)", body[:1200])
    if not m or re.match(r"\s*(?:Merger|Purchase|Credit|Agreement)", m.group(1)) or m.group(1).strip() in ("Purchaser", "Buyer"):
        return {"company"}
    return {short_name(x).lower() for x in m.groups() if x} - {""}


def is_self(party, body):
    """찾은 상대 이름이 공시를 낸 회사 자신인가 — 이름 바로 뒤 정의(`Texas Pacific Land Corporation … (“TPL”)`)가 회사 자신을 가리키는 이름이면 참."""
    m = re.search(re.escape(party) + r"[^“”]{0,60}\(\s*(?:the )?“\s*([^”]{1,40}?)\s*”", body[:600])
    return bool(m) and short_name(m.group(1)).lower() in self_names(body)


def target_side(body, key):
    """우리 회사가 합병 당하는 쪽인가 — 주식 · 지분이 돈이나 상대 주식으로 바뀌는 쪽이 당하는 쪽.
    `each share of X … Stock … converted into the right to receive` 의 X 가 회사 자신이면 당하는 쪽 · 상대면 하는 쪽."""
    me = self_names(body)
    for m in re.finditer(r"(?:each|Each) (?:issued and outstanding )?(?:share|unit|RSU|option)s? (?:of )?([\w’'&.\- ]{1,50}?)(?: (?:Class [A-Z] )?(?:[Cc]ommon|[Pp]referred) [Ss]tock| RSU| held)"
                         r"[^.]{0,300}?(?:converted into|right to receive)", body):
        who = short_name(re.sub(r"\b(?:Company|the)\b(?=.)", lambda x: x.group(0), m.group(1))).lower()
        who = re.sub(r"(?:rsu|option|unit|share)s?$", "", who)
        if not who:
            continue
        if who in me or any(who.startswith(x) for x in me if len(x) > 3):
            return True
        if key and (key.lower()[:5] in who or who[:5] in key.lower()):
            return False
    return bool(re.search(r"(?:merge|merged) with and into the Company\b.{0,200}?(?:surviving|survive).{0,120}?wholly[- ]owned subsidiary of (?!the Company)"
                          r"|the Company (?:will|would) (?:become|continue as|survive as) a (?:direct |indirect )?wholly[- ]owned subsidiary of", body))


def _strip_head(sec, pat):
    return re.sub(r"^I\s?t\s?e\s?m\s*\d\s?\.\s?\d\d\.?\s*" + pat + r"\.?", "", sec.strip(), flags=re.I)


def item_101(sec):
    """8-K Item 1.01(중요 계약) 본문을 읽어 종류 · 방향 · 근거 문장 · 근거 항목을 돌려준다."""
    body = _strip_head(sec, r"Entry into a Material Definitive Agreement")
    i = body.find("entered into")
    agr = body[i:i + 300] if 0 <= i < 900 else body[:500]
    hits = []
    for kind, pat in (("합병 · 인수", MERGER), ("빚", DEBT), ("주식 발행", EQUITY)):
        m = pat.search(agr)
        if m:
            hits.append((m.start(), kind))
    if re.search(r"Underwriting Agreement", agr) and not hits:
        hits.append((0, "빚" if DEBT.search(body[:1500]) else "주식 발행"))
    kind = min(hits)[1] if hits else "그 밖 계약"
    f = {"kind": kind, "agreement": agr[:160]}
    if kind == "합병 · 인수":
        f["party"] = party_of(agr) or party_of(agr, commas=True) or party_of(body[:1500])
        if f["party"] and is_self(f["party"], body):
            f["party"] = None
        f["key"] = short_name(f["party"]) or None
        sale = re.search(r"\b(?:sell|sale of|divest\w*|dispose)\b", agr + body[:1200], re.I) and not re.search(r"\b(?:acquire|acquisition of|purchase from)\b", agr, re.I)
        target = target_side(body[:6000], f["key"])
        if (sale or BUYER_IS_OTHER.search(agr)) and not target:
            f["kind"] = "매각"
            return f, None, "원문:매각 대가 · 쓰임", ("A8-3 자산 매각",)
        f["side"] = "당하는 쪽" if target else "하는 쪽"
        return f, UP, "원문:합병 · 인수 당하는 쪽(웃돈)" if target else "본값:합병 · 인수 하는 쪽", ("A8-1",) if target else ("A8-2",)
    if kind == "빚":
        return f, DOWN, "본값:빚 계약", ("A9-2",)
    # 12-19 유보 갱신(가격 원인 판정 0-3 의 16): 아래는 예전에 `배정 방식` · `계약 내용` 유보로 끝나던 갈래에만 더한 규칙
    head = body[:1500]
    if kind == "그 밖 계약" and OTHER_NONE.search(head):
        return f, None, "재료에서 뺌:그 밖 계약(의결권 · 협력 · 세금 보호 · 임원 계약)", ("A3",)
    if TRUST.search(head):
        return f, None, "재료에서 뺌:연금 신탁에 주식 출연(빚을 주식으로 · 라벨 없음)", ("A9-1",)
    if BUYBACK.search(head):
        f["kind"] = "자사주"
        return f, UP, "원문:자사주 매입 계약", ("A9-3",)
    atm = re.search(r"[Ss]ales [Aa]gents?\b", head) and re.search(r"[Dd]istribution [Aa]greement|[Ss]ales [Aa]greement", head) and re.search(r"[Cc]ommon [Ss]tock|shares", head)   # HST
    if kind in ("주식 발행", "그 밖 계약") and (CONVERT.search(head) or PUBLIC_EQ.search(head) or atm):
        f["kind"] = "주식 발행"
        return f, DOWN, "원문:공모 · 수시 매도 · 전환사채(일반공모 = ▼)", ("A9-1",)
    if kind == "주식 발행":
        return f, None, "원문:배정 방식", ("A9-1",)
    if SALE_AGR.search(head):
        f["kind"] = "매각"
        return f, None, "원문:매각 대가 · 쓰임", ("A8-3 자산 매각",)
    if DEBT.search(head) or DEBT_MORE.search(head):
        f["kind"] = "빚"
        return f, DOWN, "본값:빚 계약", ("A9-2",)
    return f, None, "방향 모름:계약 내용", ("A3",)


def item_201(sec, whole=""):
    """8-K Item 2.01(자산 인수 · 처분 완료) 본문을 읽어 구분 · 상대방을 찾고, 당하는 쪽 · 하는 쪽 판정을 돌려준다."""
    body = _strip_head(sec, r"Completion of (?:Material )?Acquisition or Disposition of Assets")[:2500]
    head = re.sub(r"Purchase and Sale Agreement|Sale and Purchase Agreement", "", body[:800])
    dispose = re.search(r"\b(?:sale|sold|disposition|divest\w*|spin[- ]off|separation)\b", head, re.I)
    acq = re.search(r"\b(?:acquisition|acquired|acquire|purchase[ds]?|merger|Mergers)\b", head, re.I)
    kind = "처분" if dispose and not (acq and acq.start() < dispose.start()) else "인수"
    m = re.search(r"completed (?:its |the )?(?:previously announced )?(?:acquisition|purchase|sale|disposition|separation|spin-off|divestiture)"
                  r"(?: \(the “?[\w ]+”?\))? of (?:all of the (?:issued and )?outstanding [\w ]{0,40}? of )?" + NAME, body)
    party = m.group(1).strip() if m and not SUB.search(m.group(1)) else None
    if not party:   # 소개 글(Introductory · Explanatory Note)의 `previously announced acquisition of X`
        for m in re.finditer(r"(?:previously announced|completion of (?:the|its)) (?:acquisition|purchase|sale|disposition|merger with) (?:by \w+ )?of " + NAME,
                             whole[:30000]):
            if not SUB.search(m.group(1)) and not BAD.search(m.group(1)):
                party = m.group(1).strip()
                break
    if not party:
        m = re.search(r"Plan of Merger.{0,200}?", body + " " + whole[:20000])
        party = party_of(m.group(0) + body[m.end():m.end() + 300]) if m else None
    key = short_name(party) or None
    target = target_side(body, key) or re.search(r"each share of (?:Class [AB] )?[Cc]ommon [Ss]tock[^.]{0,400}?converted into the right to receive", body)
    f = {"kind": kind, "party": party, "key": key, "side": "당하는 쪽" if target else "하는 쪽"}
    return f, None, "결과:앞 결정을 따름", ("A8-1",) if target else ("A8-2",) if kind == "인수" else ("A8-3 자산 매각",)


CO = r"(?:the Company[’']s|its|our|[A-Z][\w&.]+[’']s) (?:President(?: and|,) )?(?:Chief Executive Officer|CEO)|(?:Chief Executive Officer|CEO) of the Company|as (?:the )?(?:Company[’']s )?(?:President(?: and|,) )?(?:Chief Executive Officer|CEO)(?! (?:at|of) (?!the Company))"   # `President, Chief Executive Officer`(NVDA 12-19)
LEAVE = re.compile(r"\b(?:resign\w*|retire\w*|depart\w*|step(?:s|ping)? down|terminat\w*|pass(?:ed)? away|death|will not stand)", re.I)
JOIN = re.compile(r"\b(?:appoint\w*|elect\w*|named|promot\w*|hired|succeed\w*|reinstat\w*)", re.I)   # reinstat = 대표 복귀(NVDA 12-19)
CFO = re.compile(r"Chief Financial Officer|\bCFO\b")


SEGMENT = re.compile(r"(?:Chief Executive Officer|CEO)\s?(?:[—–-]|, (?!effective|and|who|age|the|as|of)[A-Z])")
PAST = re.compile(r"\b(?:from (?:\w+ )?(?:19|20)\d\d (?:to|until|through)|until (?:his|her|their) retirement in|previously served|served as|formerly|prior to)\b", re.I)


def item_502(sec):
    """대표(회사 전체 대표)가 떠나는가 · 새로 오는가. 사업부 대표 · 경력 소개 · 직함 하나만 내려놓고 대표로 남는 문장은 뺀다.
    떠나며 뒤이을 사람을 함께 정하면 `대표 바뀜`(계획된 승계) · 뒤이을 사람 없이 떠나면 `대표 물러남`."""
    body = _strip_head(sec, r"Departure of Directors.{0,200}?Officers")[:4000]
    sents = re.split(r"(?<=[.;])\s+(?=[A-Z(])", body)
    ceo_leave = ceo_join = cfo_leave = cfo_join = False
    roles = set()
    for x in sents:
        ceo = re.search(CO, x)
        if ceo and not SEGMENT.search(x) and not PAST.search(x):
            roles.add("대표")
            lv, jn = LEAVE.search(x), JOIN.search(x)
            stay = re.search(r"(?:will )?(?:remain|continue to serve) as (?:the Company[’']s )?(?:President and )?(?:Chief Executive Officer|CEO)", x)
            if lv and not stay and not (jn and jn.start() < lv.start() and "succeed" in jn.group(0).lower()):
                ceo_leave = True
            if jn and not stay:
                ceo_join = True
        if CFO.search(x):
            roles.add("재무 책임자")
            if not PAST.search(x) and not re.search(r"(?:will )?(?:remain|continue to serve|continue as)\b", x):   # 재무 책임자도 물러남 · 선임 문장일 때만(12-19 — 이름만 나온 NKE 는 아님)
                cfo_leave = cfo_leave or bool(LEAVE.search(x))
                cfo_join = cfo_join or bool(JOIN.search(x))
        if re.search(r"\bdirector\b|Board of Directors|to the Board", x):
            roles.add("이사")
    f = {"roles": sorted(roles), "leave": bool(LEAVE.search(body)), "join": bool(JOIN.search(body)),
         "ceo_leave": ceo_leave, "ceo_join": ceo_join, "cfo_leave": cfo_leave, "cfo_join": cfo_join}
    if ceo_leave and not ceo_join:
        return f, DOWN, "원문:대표 물러남(뒤이을 사람 없음)", ("A11-1",)
    if ceo_leave or ceo_join:
        return f, None, "견해:대표 바뀜(뒤이을 사람 정함)", ("A11-1",)
    if cfo_leave or cfo_join:   # 재료 지도 A11-1 = 대표 · 재무 책임자 · 의장 — 방향은 대표 바뀜과 같이 견해(12-19)
        return f, None, "견해:재무 책임자 바뀜", ("A11-1",)
    return f, None, "재료에서 뺌:그 밖 인사 · 보수", ("A11-2",)


def item_302(sec):
    """8-K Item 3.02(미등록 주식 판매) 본문을 읽어 주식 수와 쓰임(인수 대가 · 전환 · 사모 등)을 찾아 돌려준다."""
    s = sec[:2000]
    m = re.search(r"([\d,]{4,}) shares", s)
    sh = {"shares": int(m.group(1).replace(",", "")) if m else None}
    # 12-19 유보 갱신: 한국 제3자배정 기준(사용자 12-14 — 대금 상계 · 출자전환 = 라벨 없음, 일반공모 = ▼)을 미국 3.02 에
    if TRUST.search(s):
        return {**sh, "use": "연금 신탁 출연"}, None, "재료에서 뺌:연금 신탁에 주식 출연(빚을 주식으로 · 라벨 없음)", ("A9-1",)
    if re.search(r"\b[Nn]otes\b", s) and re.search(r"[Ii]nitial [Pp]urchasers|Rule 144A", s):
        return {**sh, "use": "전환사채"}, DOWN, "원문:전환사채 기관 매수(일반공모 = ▼)", ("A9-1",)
    if re.search(r"[Ss]tock [Cc]onsideration|[Mm]erger [Cc]onsideration|as (?:partial |part of the )?consideration|Agreement and Plan of Merger|Merger Agreement|Purchase Agreement" + _S(300) + r"acquire", s):
        return {**sh, "use": "인수 대가"}, None, "결과:인수 대가로 준 주식(인수를 따름)", ("A9-1",)
    if re.search(r"upon (?:the )?(?:conversion|exchange|exercise) of|in exchange for (?:outstanding|existing|its)", s, re.I):
        return {**sh, "use": "전환 · 교환"}, None, "결과:전환 · 교환(앞 사채를 따름)", ("A9-1",)
    use = ("인수 대가" if re.search(r"consideration|acqui|merger", s, re.I) else
           "전환 · 교환" if re.search(r"conversion|convert|exchange", s, re.I) else
           "사모" if re.search(r"private placement|Securities Purchase|investor", s, re.I) else None)
    return {"shares": int(m.group(1).replace(",", "")) if m else None, "use": use}, None, "원문:배정 방식", ("A9-1",)


READERS = {"1.01": item_101, "2.01": item_201, "5.02": item_502, "3.02": item_302}


def read(url, items):
    """공시 원문 URL 을 받아 요청한 항목들을 각각 읽고, 항목 번호별 결과(방향 · 근거 · 근거 항목)를 dict 로 돌려준다."""
    t = text_of(url)
    secs = sections(t)
    out = {}
    for it in items:
        sec = secs.get(it)
        if not sec:
            out[it] = {"how": "원문에서 항목을 못 찾음"}
            continue
        if it in ("1.01", "3.02") and _refers(sec):   # `Item 2.03 의 내용을 여기 옮긴다`만 적힌 항목 — 끌어 쓴 항목 본문을 뒤에 붙여 읽음(12-19)
            sec = sec + " " + " ".join(v for k, v in secs.items() if k not in (it, "9.01"))
        f, d, how, lines = READERS[it](sec, t) if it == "2.01" else READERS[it](sec)
        out[it] = {**f, "dir": d, "how": how, "lines": list(lines)}
    return out


def _rows(rec, kind):
    import glob
    import json
    out = []
    for p in sorted(glob.glob(os.path.join(rec, "records", kind, "*.jsonl"))):
        with open(p, encoding="utf-8") as f:
            out += [json.loads(x) for x in f if x.strip()]
    return out


def run(rec, limit=None):
    """아직 안 읽은 8-K 원문을 읽어 disclosure_docs/us 에 덧붙인다. 연락처 환경변수가 없으면 0을 돌려준다."""
    if not (os.environ.get("EDGAR_USER_AGENT") or os.environ.get("CONTACT_USER_AGENT")):
        print("::warning::[8-K 원문] 연락처(EDGAR_USER_AGENT) 없음 — 건너뜀")
        return 0
    have = {r["id"] for r in _rows(rec, "disclosure_docs/us")}
    todo = []
    for r in _rows(rec, "disclosures/us"):
        if str(r.get("form")) != "8-K" or r["id"] in have or not r.get("url"):
            continue
        items = [i for i in re.findall(r"Item (\d\.\d\d)", str(r.get("title") or "")) if i in READ]
        if items:
            todo.append((r, items))
    todo.sort(key=lambda x: x[0]["date"])
    if limit:
        todo = todo[:limit]
    rows, fail = [], 0
    for r, items in todo:
        try:
            got = read(r["url"], items)
        except Exception:  # noqa: BLE001 — 다음 회차에 다시
            fail += 1
            continue
        rows.append({"date": r["date"], "source": "edgar", "id": r["id"], "sym": r.get("sym"), "items": got})
    n = DR.append_new(rec, "disclosure_docs/us", rows)
    kinds = {}
    for x in rows:
        for it, v in x["items"].items():
            k = f"{it} {v.get('kind') or v.get('how', '')[:12]}"
            kinds[k] = kinds.get(k, 0) + 1
    print(f"[8-K 원문] 읽음 {len(rows)} · 실패 {fail} · 새로 적음 {n} · "
          + " · ".join(f"{k} {v}" for k, v in sorted(kinds.items())))
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", required=True)
    ap.add_argument("--limit", type=int, help="시험용 — 앞에서 n건만")
    a = ap.parse_args()
    try:
        run(a.rec, a.limit)
    except Exception as e:  # noqa: BLE001 — 공시 기록을 막지 않게
        print(f"::warning::8-K 원문 읽기 실패 — {type(e).__name__}: {e}")
