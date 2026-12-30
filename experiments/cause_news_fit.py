"""증시 리포트 원인 카드의 뉴스 · 방송 줄 고르기 — 이름이 원래 기사와 같은 일인지 · 방향이 그 일의 뜻과 맞는지 · 증시 이야기인지 본다. AI 0 · 새 수집 0 · 가격은 보지 않는다.

기록은 고치지 않고 카드에 실을 줄만 고른다. 애매하면 남긴다. 뺀 줄 · 방향을 바로잡은 줄은 실행 로그에 `[cause_news_fit]` 로 모두 찍는다. 쓰는 곳 = cause_market.record_days(시장 카드).
"""
import re

import cause_ledger as LG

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
    """미국 시장 카드에 실을 뉴스 · 방송 줄인가 — 업종 · 종목 범위의 글은 시장 낱말이나 지수를 움직이는 큰 회사가 있을 때만."""
    t = r["text"]
    if K_GOODS.search(t):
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
                print(f"[cause_news_fit] us {a['day']} 양쪽에 있어 갈림 — {a['text']} / {b['text']}")
    return [{**r, "dir": None, "how": "갈림"} if id(r) in bad else r for r in rs]


def pick(rs, key, unseen=lambda r: False):
    """시장 카드의 장부 줄에서 실을 줄만 — 뉴스 · 방송이 아닌 줄, 카드가 어차피 싣지 않는 줄(unseen)은 그대로. 바뀐 줄은 모두 로그에."""
    by_url, out = {h["url"]: h for h in LG.headlines()}, []
    for r in rs:
        ok, d, why = fit_row(r, key, by_url) if r["kind"] in ("뉴스", "방송") and not unseen(r) else (True, r["dir"], "")
        if why:
            print(f"[cause_news_fit] {key} {r['day']} {why} — {r['text']}" + (f" ({r['dir']} → {d})" if ok else ""))
        if ok:
            if key == "us" and r["kind"] in ("뉴스", "방송") and not unseen(r) and not us_row(r):
                print(f"[cause_news_fit] us {r['day']} 시장 이야기가 아님 — {r['text']}")
                continue
            out.append(r if d == r["dir"] else {**r, "dir": d})
    return both_sides(out, unseen) if key == "us" else out
