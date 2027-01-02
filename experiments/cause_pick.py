"""고르기 — 재료 장부의 줄 가운데 카드 · 전망 재료에 실을 줄을 정한다. 그리지 않는다(HTML 0) · AI 0 · 새 수집 0 · 가격은 보지 않는다.

기록은 고치지 않고 실을 줄만 고른다. 애매하면 남긴다. 뺀 줄 · 방향을 바로잡은 줄은 실행 로그에 모두 찍는다.
  주가 말 거르기    talk_only_row                      — 가격 그 자체 · 장 모습을 적은 뉴스 · 방송 줄
  시장 카드의 글 줄  pick(fit_row · us_row · both_sides) — 이름이 원래 기사와 같은 일인지 · 방향이 그 일의 뜻과 맞는지 · 증시 이야기인지
  같은 일 한 줄      merge_rows                         — 같은 쪽 글 줄을 낱말 겹침으로 합치고 차례를 매긴다
  펼칠 줄 차례       by_label · us_core                 — 데이터 줄 · 글 줄의 앞뒤, 앞 OPEN_N 줄
  종목 카드의 칸     part_rows(skip_why · is_core)      — 재료 · 회사 소식 · 업종과 시장
  발언 줄 거르기     speech_out                         — 헤드라인 없음 · 주가 말 · 같은 사람의 같은 쪽 둘째 줄 · 그 종목 이야기가 아님
  글 AI용 차림       not_material · other_board · other_lead · rated_other · last_value · merge_days — 재료가 아닌 글 · 다른 시장 · 다른 회사의 일 · 같은 값의 마지막 · 여러 날의 같은 일
쓰는 곳 = cause_market(증시 리포트 카드 · 요인 줄) · cause_stock(종목 카드) · cause_serve(글 AI용 재료 차림) · my-forecast/why_rows(전망을 적는 화면의 이유 찾기 — 재료가 아닌 글 낱말).
"""
import re

import cause_ledger as LG

# ---------------------------------------------------------------- 주가 말 거르기
PRICE_TALK = re.compile(r"급락|급등|폭락|폭등|약세|강세|특징주|종목NOW|신저가|신고가|붕괴|주가.{0,12}(하락|상승|반토막)|%대\s?[↓↑]|(하락|상승) (마감|출발)")   # 가격 그 자체를 말하는 글 — 원인이 아니라 결과라 뺀다
STOCK_TALK = re.compile(r"핫스탁|프리마켓|장 초반|코스피|코스닥|상승 출발|시총|(하락|상승)$")   # 업종 · 종목 카드에서 빼는 장 모습 · 지수 이야기
PRICE_DONE = re.compile(r"(약보합|강보합) (출발|개장|마감)|마감 주가|(?<!목표)주가 (엇갈림|방어)|불기둥|(?<!금리 )(?<!환율 )(?<!유가 )(?<!가치 )(?<!%로 )연중 (최저|최고)|시가총액 급감|반등 성공|상승분 반납|(상승|하락|보합) 거래 시작|오르락내리락|맷집|(코스피|코스닥|증시|지수|주가) (상승세|하락세) 속|"
                        r"\d\s?포인트.{0,24}(마감|돌파)|[\d,.]+로 마감|조정 후 .{0,10}반등|^(증시|주식 ?시장) (랠리|하락|반등)|랠리 기록|랠리.{0,8}(시장 상승세|증시 반등)|중심 (미|미국) 증시 반등|"
                        r"데드 ?크로스|데스 ?크로스|과매도|과매수|오실레이터")   # 주가가 움직인 결과를 적은 글(지수 마감 · 개장 모습 · 반등 성공)과 주가로 셈한 값(이동평균 교차 · 과매수 · 과매도) — 원인이 아니다
KR_MARKET_TALK = re.compile(r"핫스탁|프리마켓|장 초반|상승 출발|하락 출발|시총|마감|개장|\d+선|시황|(하락|상승|반등|약세|강세|강보합|약보합)$")   # 한국 시장 카드 — 지수 이름은 대상 그 자체라 빼지 않고, 장 모습을 적은 줄만 뺀다


def talk_only_row(r, key):
    """카드에 싣지 않는 뉴스 · 방송 줄인가 — 가격 그 자체 · 장 모습 · 주가가 움직인 결과 · 주가로 셈한 값을 적은 글, 재료가 아닌 줄."""
    return bool(r.get("line") in ("B1", "N6", "재료 아님") or PRICE_TALK.search(r["text"]) or PRICE_DONE.search(r["text"]) or (KR_MARKET_TALK if key == "kr" else STOCK_TALK).search(r["text"]))


# ---------------------------------------------------------------- 시장 카드의 뉴스 · 방송 줄
PLAIN = re.compile(r"코스피|코스닥|나스닥|한국|국내|미국|증시|시장|전망|내년|올해")   # 어느 제목에나 나와 같은 일인지 견줄 때 세지 않는 말
ALIAS = (("外人", "외국인"), ("외인", "외국인"), ("韓", "한국"), ("美", "미국"), ("日", "일본"), ("中", "중국"), ("英", "영국"), ("證", "증권"), ("銀", "은행"), ("삼전", "삼성전자"), ("닉스", "하이닉스"),
         ("투심", "투자심리"), ("팔자", "매도"), ("사자", "매수"), ("팔아", "매도"), ("연준", "Fed"), ("한은", "한국은행"), ("환시", "외환시장"))   # 제목의 줄임말 → 이름에 쓰는 말
INDEX = re.compile(r"코스피|코스닥|나스닥|증시|S&P|뉴욕")
WHO = r"(외국인|외인|外人|기관|개인)"
SELL, BUY = re.compile(WHO + r".{0,8}(순매도|매도|팔자|이탈)"), re.compile(WHO + r".{0,8}(순매수|매수|사자)")
EASE = re.compile(r"(매도|매수|팔자|사자)\S*\s?(강도|규모)?\s?(약화|둔화|축소|진정|완화|멈)")   # 파는 · 사는 힘이 약해졌다는 말 — 뜻이 반대가 된다
OTHER = {"▼": re.compile(r"위축|하락|우려|악재|공포|부진|불안"), "▲": re.compile(r"상승(?!폭)|반등|회복|호재|기대|훈풍")}   # 지금 방향을 받치는 다른 말 — 이름에 함께 있으면 방향을 그대로 둔다
PRICE_UP = re.compile(r"물가.{0,8}(상방|상승|압력|상회)|긴축")   # 물가가 오르는 쪽이라는 말 — 상승 쪽에 있으면 증시가 아니라 물가의 방향
MARKET = re.compile(r"셧다운|데이터센터|유가|유류비|기름값|반도체|정책금융|부실|내수|증시|주식|자본시장|외국인|환율|금리|통화정책|성장률|국민소득|경기|물가|무역|관세|수출 ?(?:통제|제한|규제|금지)|FOMC|연준|Fed|국채|코스피|코스닥|나스닥|S&P|뉴욕|월가")
MARKET_A = re.compile(r"증시|주식시장|자본시장|무역(?!기반)|관세|수출 ?(?:통제|제한|규제|금지)|환율")   # 회사 소식(재료 줄 A)은 `코스닥 상장` 처럼 지수 이름이 회사를 꾸미므로 지수 이름은 세지 않는다
WIDE_OK = re.compile(r"^(B1|B2|B8-1|B9|B10|C)")   # 그 자체가 시장 전체 이야기인 재료 줄
BIG = re.compile(r"삼성전자|SK하이닉스|엔비디아|애플|마이크로소프트|알파벳|아마존|메타|테슬라|브로드컴")   # 지수를 함께 움직이는 큰 회사의 소식은 남긴다

US_REC = "미국 뉴스 분류"   # 그 줄이 온 기록 이름 — 시장 · 업종 · 종목 범위(scope) 칸이 있다
US_BROAD = re.compile(r"연준|금리|국채|관세|무역|수출 ?(?:통제|제한|규제|금지)|보복 ?조치|희토류|블랙리스트|물가|인플레이션|증시|주식 ?시장|S&P 500 지수|경기 침체|셧다운|공습|타격|전쟁|호르무즈|유가|브렌트|WTI|실업수당|소매 판매|소매 매출|신규 주택|내구재|PCE|GDP|고용")
US_LINE = re.compile(r"^(B2|B4|B7|B8|B9|B10|C⑥|C⑨)")   # 시장 전체를 움직이는 재료 줄
US_PICK = re.compile(r"투자의견|목표 ?주가|유망주|\d+개 (종목|기업|성장주)|종목 (선정|\d+개)|선호주|매수 종목|방어주 \d")   # 종목 고르기 글
US_LOCAL = re.compile(r"캘리포니아|뉴욕시|텍사스주|RV|고속철도")   # 한 주 · 도시 이야기 방송
K_GOODS = re.compile(r"K-?(푸드|뷰티|팝|콘텐츠|방산|패션)")   # 한국 회사의 미국 진출 이야기
US_ELSE = re.compile(LG.SECTOR_ELSE.pattern + r"|프랑스|폴란드|캐나다|멕시코|브라질|호주|아시아|홍콩")   # 다른 나라 — 장부가 업종 줄을 가를 때 쓰는 목록에 미국 매체가 지표를 전하는 나라를 더함
US_HOME = re.compile(r"美|미국|미중|미·중|한미|뉴욕|월가|나스닥|S&P ?500|다우존스|다우 |트럼프|백악관|연준|Fed|FOMC|관세|무역|수출")   # 미국 이야기이거나 미국과 얽힌 일(관세 · 무역 · 수출) — `S&P 글로벌` 은 지표를 내는 회사 이름이라 세지 않는다
ELSE_DATA = re.compile(r"PMI|물가|금리|국채|증시|GDP|성장률|제조업|서비스업|중앙은행|선물|지수|LPR")   # 지표 · 시세를 전하는 말
US_ASSET = re.compile(r"금 ?(현물|선물|가격)|금값|금과 |비트코인|암호화폐|가상자산|스테이블코인|이더리움")   # 주식이 아닌 자산(금 · 암호화폐) — 유가는 US_BROAD 가 시장 재료로 센다


def _plain(t):
    for a, b in ALIAS:
        t = t.replace(a, b)
    return re.findall(r"[0-9A-Za-z가-힣]+", PLAIN.sub(" ", t))


def _bits(t):
    return {w[i:i + 2] for w in _plain(t) for i in range(len(w) - 1)}


def same_story(name, title):
    """일 이름과 기사 제목이 같은 일로 볼 만한가 — 둘 다 지수 이야기 · 낱말 하나가 다른 쪽 낱말에 통째로 들었음 · 두 글자 조각이 둘 이상 겹침."""
    if INDEX.search(name) and INDEX.search(title):
        return True
    a, b = ({w for w in _plain(t) if len(w) > 1} for t in (name, title))
    return any(w in v or v in w for w in a for v in b) or len(_bits(name) & _bits(title)) >= 2


def flow_dir(name):
    """누가 팔았다 · 샀다가 이름에 있으면 그 뜻의 방향(▼ · ▲), 없거나 둘 다 있으면 None."""
    s, b = bool(SELL.search(name)), bool(BUY.search(name))
    if s == b:
        return None
    return "▼" if s != bool(EASE.search(name)) else "▲"


def _far(r, name, titles, whos):
    if not whos or not whos <= set(LG.WIDE_WHO):   # 코스피 · 한국 경제처럼 시장 이름이 적힌 기사는 남긴다
        return False
    line = r.get("line") or ""
    if line.startswith("A"):
        return not (MARKET_A.search(name) or BIG.search(name))
    return not WIDE_OK.match(line) and not MARKET.search(" ".join([name] + titles))


def fit_row(r, key, by_url):
    """장부 줄 하나 → (실을까, 방향, 까닭). 까닭이 빈 글이면 그대로. by_url = {기사 주소: 기사 제목 기록}."""
    name, hs = r["text"], [by_url[p["url"]] for p in r.get("parts") or [] if p.get("url") in by_url]
    titles, tg = [h["title"] for h in hs], LG.target(key)
    whos = {q.get("who") for h in hs for q in h.get("dirs") or [] if LG.who_hits(tg, q.get("who"), h["title"])}
    if titles and _bits(name) and not any(same_story(name, t) for t in titles):
        return False, r["dir"], "기사와 이름이 다름"
    if _far(r, name, titles, whos):
        return False, r["dir"], "증시와 먼 소식"
    f = flow_dir(name)
    if f and r["dir"] and f != r["dir"] and not OTHER[r["dir"]].search(name):
        return True, f, "방향 바로잡음"
    if key == "kr" and r["dir"] == "▲" and PRICE_UP.search(name):
        return False, r["dir"], "물가의 방향"
    return True, r["dir"], ""


def us_row(r):
    """미국 시장 카드에 실을 뉴스 · 방송 줄인가 — 다른 나라의 지표 · 시세, 금 · 암호화폐 글은 뺀다. 업종 · 종목 범위의 글은 시장 낱말이나 지수를 움직이는 큰 회사가 있을 때만."""
    t = r["text"]
    if K_GOODS.search(t) or US_ASSET.search(t) or (US_ELSE.search(t) and ELSE_DATA.search(t) and not US_HOME.search(t)):   # 다른 나라의 지표 · 시세(전쟁 · 무역 협상처럼 지표 말이 없는 소식은 남긴다)
        return False
    if r["kind"] == "방송":
        return not US_LOCAL.search(t)
    if r.get("rec") != US_REC:
        return True
    return not US_PICK.search(t) and (r.get("scope") == "market" or bool(US_BROAD.search(t) or BIG.search(t)))


def us_core(r):
    """미국 시장 카드에서 앞에 세울 줄인가 — 시장 전체의 재료이거나 지수를 움직이는 큰 회사."""
    return bool(US_LINE.match(r.get("line") or "") or US_BROAD.search(r["text"]) or BIG.search(r["text"]))


def _marks(t):
    return {w for w in re.findall(r"[0-9][0-9.,]*%?|[A-Za-z가-힣]{2,}", t) if w not in LG.WIDE_WHO and not re.fullmatch(r"20\d\d", w)}   # 연도만 겹치는 것은 같은 일이 아니다


def both_sides(rs, unseen):
    """같은 거래일의 같은 일(숫자까지 든 낱말 셋 이상이 겹침)이 상승 · 하락 양쪽에 있으면 둘 다 갈림으로 — 어느 쪽으로도 세지 않는다."""
    news, bad = [r for r in rs if r["kind"] == "뉴스" and r["dir"] and not unseen(r)], set()
    for a in (r for r in news if r["dir"] == "▲"):
        for b in (r for r in news if r["dir"] == "▼" and r["day"] == a["day"]):
            w = _marks(a["text"]) & _marks(b["text"])
            if len(w) >= 3 and any(re.search(r"\d", x) for x in w):
                bad |= {id(a), id(b)}
                print(f"[cause_pick] us {a['day']} 양쪽에 있어 갈림 — {a['text']} / {b['text']}")
    return [{**r, "dir": None, "how": "갈림"} if id(r) in bad else r for r in rs]


def pick(rs, key, unseen=lambda r: False):
    """시장 카드의 장부 줄에서 실을 줄만 — 뉴스 · 방송이 아닌 줄, 카드가 어차피 싣지 않는 줄(unseen)은 그대로. 바뀐 줄은 모두 로그에."""
    by_url, out = {h["url"]: h for h in LG.headlines()}, []
    for r in rs:
        ok, d, why = fit_row(r, key, by_url) if r["kind"] in ("뉴스", "방송") and not unseen(r) else (True, r["dir"], "")
        if why:
            print(f"[cause_pick] {key} {r['day']} {why} — {r['text']}" + (f" ({r['dir']} → {d})" if ok else ""))
        if ok:
            if key == "us" and r["kind"] in ("뉴스", "방송") and not unseen(r) and not us_row(r):
                print(f"[cause_pick] us {r['day']} 시장 이야기가 아님 — {r['text']}")
                continue
            out.append(r if d == r["dir"] else {**r, "dir": d})
    return both_sides(out, unseen) if key == "us" else out


# ---------------------------------------------------------------- 같은 일 한 줄 · 차례
LABELS = ["공시", "뉴스", "방송", "발언", "증권사", "수급", "경제 지표", "증시 데이터", "실적"]
OPEN_N = 5
DATA_N = 2   # 펼친 OPEN_N 줄 가운데 데이터 줄(글 줄이 아닌 것) 몫 — 한 곳에서만 나오는 값 줄이 뉴스 줄에 밀려 `모두 보기` 안에만 남지 않게
LABEL_RANK = ["실적", "공시", "경제 지표", "수급", "증권사", "증시 데이터", "뉴스", "방송", "발언"]   # 라벨의 앞뒤(시안 · 상식 기준 — 가격으로 잰 힘이 아니다): 회사 · 나라가 낸 숫자와 문서 → 돈의 움직임 → 전문가 의견 → 시장 값 → 보도 · 말(뉴스 · 방송은 붙여 둔다). 데이터 줄의 차례 · 팝업 탭의 차례
TALK_KINDS = ("뉴스", "방송", "발언")   # 서로 다른 기록의 줄을 한 줄로 합치는 것은 글 줄끼리만 — 값 · 공시 · 증권사 줄은 합치지 않는다
GENERIC = {"AI", "반도체", "미국", "중국", "한국", "전망", "발표", "시장", "증시", "투자", "기업", "우려", "확대", "상승", "하락", "관련", "영향", "가능성", "분석", "글로벌", "경제", "성장", "실적", "주식", "업계", "기대", "강화", "지속", "내년", "올해", "정부", "트럼프"}   # 어느 일에나 나오는 낱말 — 같은 일인지 견줄 때 세지 않는다


def merge_rows(cands, name, th=None):
    """요인 줄 후보 [{k 쪽, when, text, lab, own, layer, n, talk, info, steps, story, span}] → 실을 줄 묶음(차례대로). name = 대상 이름(같은 일인지 견줄 때 세지 않는다).
    같은 쪽의 글 줄(뉴스 · 방송 · 발언)끼리 문장의 낱말이 둘 이상 겹치면(흔한 낱말 GENERIC 은 세지 않음) 한 줄로 합치고 출처 라벨을 나란히(가장 먼저 나온 것의 문장 · 때).
    차례 = 자기 층 먼저 → (며칠 잇기 답 th 가 있으면) 여러 날 이어진 일 → 출처 라벨이 많은 것 → 보도한 곳이 많은 것 → 먼저 나온 것."""
    groups = []
    for c in sorted(cands, key=lambda c: c["when"]):
        w = LG.words(c["text"], (name,)) - GENERIC
        g = next((g for g in groups if c["talk"] and g["talk"] and g["k"] == c["k"] and (len(w & g["w"]) >= 2 or (c.get("story") and c["story"] in g["stories"]))), None)
        if g is None:
            groups.append(g := {**c, "w": w, "lab": [], "stories": set(), "info": []})
        if c["own"] and not g["own"]:
            g["text"], g["when"] = c["text"], c["when"]   # 자기 층 줄이 위층 줄과 합쳐지면 자기 줄의 문장 · 때를 앞세운다 — 시장 · 업종 이야기의 문장이 그 대상의 재료로 읽히지 않게
        elif any(x.get("facts") for x in c["info"]) and not any(x.get("facts") for x in g["info"]) and (c["own"] or not g["own"]):
            g["text"] = c["text"]   # 사실 문장이 있는 사건의 이름을 앞세운다 — 누르면 뜨는 설명 글의 제목이 된다
        g["info"] = g["info"] + c["info"]
        g["stories"].add(c.get("story"))
        g["span"] = max(g.get("span") or 0, c.get("span") or 0)
        g["lab"] = [x for x in LABELS if x in g["lab"] + c["lab"]]
        g["own"], g["n"] = g["own"] or c["own"], g["n"] + (c["n"] if g is not c else 0)
        if c.get("steps") and len(c["steps"]) >= len(g.get("steps") or []):   # 합친 줄의 단계 = 가장 멀리 간 것
            g["steps"] = c["steps"]
    groups.sort(key=lambda g: (not g["own"], -(g.get("span") or 0) if th and (g.get("span") or 0) > 1 else 0, -len(g["lab"]), -g["n"], g["when"]), reverse=False)
    return groups


def said_of(r):
    """요인 줄의 사실 문장 [(글, 출처)] — 기사 사건 기록의 문장(cause_ledger.with_facts), 없으면 미국 기사 분류가 적은 사실 줄 · 자세한 줄. 없으면 빈 것."""
    info = r[3].get("info") or []
    said = list(dict.fromkeys(tuple(f) for x in info for f in x.get("facts") or []))
    return said or [(t, "") for t in dict.fromkeys(t for x in info for q in x.get("parts") or [] if q.get("more") for t in (q["text"], q["more"])) if t != r[2]]


def _labs(r):
    return [x for x in LABEL_RANK if x in r[3]["src"]]


def by_label(rs):
    """한 쪽의 줄 차례 — 데이터 줄(글 라벨 뉴스 · 방송 · 발언이 없는 줄)은 자기 층 먼저 → LABEL_RANK 차례, 글 줄은 사실 문장이 있는 것 먼저 → record_rows 의 차례.
    앞 OPEN_N 줄 = 데이터 줄 DATA_N + 글 줄(한쪽이 모자라면 다른 쪽으로 채움), 데이터 줄이 앞. 나머지도 데이터 줄 → 글 줄."""
    data = sorted((r for r in rs if not set(r[3]["src"]) & set(TALK_KINDS)), key=lambda r: (not r[3].get("own", True), LABEL_RANK.index(_labs(r)[0]) if _labs(r) else 99))
    talk = sorted((r for r in rs if set(r[3]["src"]) & set(TALK_KINDS)), key=lambda r: (not r[3].get("core"), not said_of(r)))   # 미국 시장 카드는 시장 전체의 재료(core) 먼저, 사실 문장이 있는 줄(누르면 설명 글) 먼저, 그 안은 record_rows 차례
    nd = min(len(data), max(DATA_N, OPEN_N - len(talk)))
    nt = min(len(talk), OPEN_N - nd)
    return data[:nd] + talk[:nt] + data[nd:] + talk[nt:]


# ---------------------------------------------------------------- 종목 카드의 칸 — 재료 · 회사 소식 · 업종과 시장
CORE = re.compile(r"^(A1|A2|A3|A5|A7|A8|A9|A10|A12|A14|A15|A16|A21|B2|B3|B4|B5|B6|B8|C③|C④|C⑤|C⑥)(-|$|[a-z])")   # 재료로 세는 뉴스 분류(재료 지도의 줄 번호)
KOREAN = re.compile(r"코스피|코스닥|삼성|SK|하이닉스|한미|국내|한국|K-|삼전")
AMERICAN = re.compile(r"美|미국|엔비디아|뉴욕|월가|오픈AI|앤트로픽|빅테크|마이크론|브로드컴|TSMC|트럼프")


def is_core(info):
    """한 줄에 모인 기록 가운데 하나라도 재료인가 — 뉴스 · 방송은 분류가 재료일 때만, 발언은 재료가 아니다, 나머지(공시 · 증권사 · 수급 · 지표)는 재료."""
    for x in info:
        if x["kind"] not in ("뉴스", "방송", "발언"):
            return True
        if x["kind"] != "발언" and (x.get("rec") == US_REC or CORE.match(x.get("line") or "")):
            return True
    return False


def skip_why(r, us, by_url):
    """실은 자리가 없는 줄의 까닭 — 기사와 이름이 다름 · 다른 나라 기사 · 증시와 먼 소식. 실을 줄이면 빈 글."""
    info, src = r[3]["info"], set(r[3]["src"])
    titles = [by_url[p["url"]]["title"] for x in info for p in x.get("parts") or [] if p.get("url") in by_url]
    if titles and _bits(r[2]) and not any(same_story(r[2], t) for t in titles):
        return "기사와 이름이 다름"
    if r[3].get("own") or not us:
        return ""
    if src & {"뉴스", "방송"} and not any(x.get("rec") == US_REC for x in info) and KOREAN.search(" ".join([r[2]] + titles)) and not AMERICAN.search(r[2]):
        return "다른 나라 기사"
    if info and all(x.get("layer") == "시장" and x["kind"] in ("뉴스", "방송") and not us_row(x) for x in info):
        return "증시와 먼 소식"
    return ""


def part_rows(key, d):
    """종목 하루의 줄 → (재료, 회사 소식, 업종 · 시장). 뺀 줄은 로그에."""
    us, by_url, core, news, wide = LG.market_of(key) == "us", {h["url"]: h for h in LG.headlines()}, [], [], []
    for r in d["rows"]:
        if r[0] not in ("up", "down"):
            continue
        if why := skip_why(r, us, by_url):
            print(f"[cause_stock] {key} {d['day']} {why} — {r[2]}")
        elif not r[3].get("own"):
            wide.append(r)
        else:
            (core if is_core(r[3]["info"]) else news).append(r)
    return core, news, wide


# ---------------------------------------------------------------- 요인 줄 후보를 만들 때의 거르기(cause_market.record_rows · people_rows)
TINY = "(약 0만 달러)"   # 금액이 0 으로 보이는 미국 공시 문장 — 싣지 않는다


def speech_out(r, h, k, said, need_name, name, en):
    """발언 줄을 빼는가 — 한국어 헤드라인(h)이 없음 · 주가를 말하는 글 · 같은 사람의 같은 쪽(k) 둘째 줄(said = 이미 실은 (사람, 쪽)) ·
    need_name(그 종목 자신의 줄)인데 그 종목 이야기가 아님(헤드라인에 회사 이름이 없고, 붙은 종목이 하나이면서 영어 제목에 회사 이름이 있는 것도 아님)."""
    return not h or "주가" in h or (r["speaker"], k) in said or (need_name and not (name in h or (r["n_sym"] == 1 and en.lower() in r["text"].lower())))


# ---------------------------------------------------------------- 글 AI용 차림(cause_serve)의 고르기
WHY_PRICE = re.compile(r"급락|급등|폭락|폭등|약세|강세|반등|특징주|신저가|신고가|최고가|최저가|52주|붕괴|거래 시작|\d+(\.\d+)?%\s?(하락|상승|↓|↑)|주가.{0,12}(하락|상승|반토막)|(하락|상승) (마감|출발)|(하락|상승)$")   # 가격 그 자체를 말하는 제목은 이유가 아니라 결과
ASKING = re.compile(r"\?|까요?$|[는은]가$|(인|한|을|할|된|던|른|운)가$|[가-힣]나$|(이유|전망|투자처|선택|주식|종목|것|점|의미|유통주|배당주|방산주|리티주)[은는]$")      # 묻는 제목은 사실이 아니다
PICKING = re.compile(r"\bvs\b|또는 .+:|더 나은|단 하나의|\d+\s?(선|가지|개 종목)|TOP\s?\d|최고의 .{0,14}주(식)?|(매수|매도|보유|투자|추천|추가)할 |추천|유망주|알아야 할|기억해야 할|주목(받는|할|해야)|매수 적기|매도하라|매수하라|팔지 (않|말)|저평가|고평가|적정 가치|\d+년간 [\d,]+달러|규모 성장 전망|쏠린 관심|관심 집중|투자 전|일정 안내|지지선|저항선", re.I)   # 종목을 고르거나 견주거나 권하는 글 · 값이 싸다 비싸다는 글 · 시장 규모 광고는 일어난 일이 아니다
RATED = re.compile(r"목표\s?주?가|투자의견")      # 누구의 값인지가 문장에 있어야 하는 줄


def not_material(text):
    """글 줄이 재료가 아닌가 — 가격 그 자체 · 묻는 글 · 종목을 고르는 글(전망을 적는 화면의 이유 찾기 why_rows 와 같은 규칙)."""
    return bool(WHY_PRICE.search(text) or ASKING.search(text) or PICKING.search(text))


def other_board(key, text):
    """한국 종목에 그 종목이 속하지 않은 시장의 줄인가(코스피 종목에 코스닥 외국인 수급 · 코스닥 소식)."""
    return key.endswith(".KS") and "코스닥" in text and "코스피" not in text or key.endswith(".KQ") and "코스피" in text and "코스닥" not in text


def other_lead(text, others, mine):
    """일 이름이 다른 회사 이름(others)으로 시작하고 대상 이름(mine)이 없는가 — 여러 회사를 한 일로 묶은 기사에서 온 줄(그 대상의 일로 읽히지 않는다)."""
    return re.sub(r"[^0-9A-Za-z가-힣].*", "", text.strip()) in others and not any(n and n in text for n in mine)


def rated_other(text, others, mine):
    """목표가 · 투자의견 줄이 다른 회사의 것인가 — 대상 이름이 없고, 쉼표 앞(말한 곳)을 뗀 글에 다른 회사 이름으로 시작하는 낱말(조사 두 글자까지)이 있음. 증권사 이름(`현대차증권`)은 말한 곳이라 세지 않는다."""
    if not RATED.search(text) or any(n and n in text for n in mine):
        return False
    body = text.split(",", 1)[-1]
    return any(w == o or w.startswith(o) and len(w) - len(o) <= 2 for w in re.findall(r"[0-9A-Za-z가-힣&]+", body) if "증권" not in w for o in others if len(o) > 1)


def last_value(rows):
    """값 줄(sub = 무엇의 값인가)이 같은 값을 여러 번 적었으면 마지막 것만 — 앞의 전환은 지나간 상태. 줄 차례는 그대로."""
    last = {r["sub"]: i for i, r in enumerate(rows) if r["sub"]}
    return [r for i, r in enumerate(rows) if not r["sub"] or last[r["sub"]] == i]


def merge_days(rows, name):
    """여러 날의 차린 줄 [{side, cls, text, d0, d1, when, core, steps}](늦은 날 먼저) → 같은 쪽 · 같은 일의 글 줄(cls 가 hard 아닌 것)은 날이 달라도 한 줄. 낱말 둘 이상 겹침(흔한 낱말 GENERIC · 대상 이름은 세지 않음).
    합친 줄 = 처음 날(d1 을 늦춰 감 — 부르는 쪽이 늦은 날부터 준다) · cnt 합친 수 · 소식이 하나라도 있으면 소식 · 단계는 가장 멀리 간 것."""
    groups, skip = [], tuple(name.split())
    for r in rows:
        w = LG.words(r["text"], skip) - GENERIC
        g = next((g for g in groups if r["cls"] != "hard" and g["cls"] != "hard" and g["side"] == r["side"] and len(w & g["w"]) >= 2), None)
        if g is None:
            groups.append({**r, "w": w, "cnt": 1})
        else:
            g.update(cnt=g["cnt"] + 1, d1=r["d1"], when=r["when"], text=r["text"], core=g["core"] or r["core"], cls="news" if "news" in (g["cls"], r["cls"]) else g["cls"],
                     **({"steps": r["steps"]} if len(r.get("steps") or []) >= len(g.get("steps") or [1]) else {}))      # 합친 줄의 단계 = 가장 멀리 간 것(늦은 날 것이 먼저 온다)
    return groups
