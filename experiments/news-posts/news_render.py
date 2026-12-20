"""Newfact 주요 기사 — 뉴스 수집기(News-text) 글을 블로그 글 화면으로 그리기.

재료 = 수집기 블로그 저장소 `news-text-blog` posts/{postId} (version 2 칸: title · summary · body · date · cat · direction · stage · stocks · sector · slug)
      + 블로그가 붙이는 `같은 날 시장 움직임` 숫자(market, 아래 same_day 꼴).
모양 = 요청 문서(News-text-doc/요청-알파스코프-뉴스-글-발행.md) 12 · 14절 — 시황 해설과 같은 꾸밈, 그림 없음:
    제목 줄 `Newfact 주요 기사` → 큰 머리글(기사 제목) → 라벨(분류 · 방향 · 단계) → 맨 앞 요약 → 본문(**결과** 굵게 · ==이유== 색 글씨)
    → 같은 날 시장 움직임(지수 칸 + 관련 종목, 코스피 · 평소 움직임과 견줌) → 함께 보는 페이지 → 공통 푸터.
참고 기사(언론사 · 기사 제목 · 링크)는 싣지 않는다(요청 7절 Q5). AI 0.

    from news_render import render
    title, html, meta = render(post, market, lists=…)
"""
import datetime
import json
import os
import re
import statistics
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, ".."))
sys.path.insert(0, os.path.join(BASE, "..", "market-commentary"))
sys.path.insert(0, os.path.join(BASE, "..", "kr-stocks"))
import design_kit as dk  # noqa: E402
import famous_names as FN  # noqa: E402  누구나 아는 인물은 이름 + 짧은 직함
import story_render as SR  # noqa: E402  시황 해설과 같은 꾸밈(강조 · 증감 색 · 종목 줄 · 지수 칸)
import universe_kr as UKR  # noqa: E402
import news_material as NM  # noqa: E402  재료 묶음 문단 · Timeline(DART 공시)
import opinion_pair as OP  # noqa: E402  Timeline 견해 줄 — 사건과 짝이 확인된 증권사 리포트 요지 · 방송 의견만
import fact_rule as FR  # noqa: E402  싣는 규칙 = 수집기 eligible(67 · 68절)
sys.path.insert(0, os.path.join(BASE, "..", "issue_store"))
import hypo_pages as HP  # noqa: E402  Timeline 제목 · 레일 값 = 증시 전망 타임라인

BLOG = SR.BLOG
NAME = "Newfact 주요 기사"   # 글 이름 = 제목 줄 (요청 12 · 14절)
LABEL = "Newfact 뉴스"   # 연재 라벨 = 지난 글 목록
LABEL_Q = "Newfact%20%EB%89%B4%EC%8A%A4"
KR_REPORT = f"{BLOG}search/label/%ED%95%9C%EA%B5%AD%20%EC%A6%9D%EC%8B%9C%20%EB%A6%AC%ED%8F%AC%ED%8A%B8"
DIR_KIND = {"up": "positive", "down": "negative", "neutral": "neutral"}
STAGE_KO = {"confirmed": "확정", "discussing": "논의 중"}   # 화면에 싣지 않는다 — 단계 라벨 뺌. 라벨 = 분야 · 방향 둘
USUAL_N = 60   # 평소 움직임 = 직전 60거래일 하루 등락 폭(절댓값)의 중앙값
INDEX = [("^KS11", "코스피"), ("^KQ11", "코스닥")]
US_INDEX = [("^GSPC", "S&P 500"), ("^IXIC", "나스닥")]   # 미국 종목이 있을 때만 — 미국 종목의 비교 대상 = S&P 500


# ── 같은 날 시장 움직임 숫자 (블로그 데이터 — 지금은 yfinance 일봉) ──
def _ret(closes):
    return [(closes[i][0], closes[i][1] / closes[i - 1][1] * 100 - 100) for i in range(1, len(closes))]


def _move(closes, day):
    """closes = [(날짜 'YYYY-MM-DD', 종가)] 오래된 날부터 → day 이하 마지막 거래일의 {day, chg, usual, close}."""
    rets = [r for r in _ret(closes) if r[0] <= day]
    if not rets:
        return None
    d, chg = rets[-1]
    prev = [abs(v) for _, v in rets[-1 - USUAL_N:-1]]
    return {"day": d, "chg": round(chg, 2), "usual": round(statistics.median(prev), 2) if len(prev) >= 20 else None,
            "close": dict(closes).get(d)}


_CLS = None


def kr_symbol(code):
    """종목 코드 → 야후 심볼. 정식 종목은 universe_kr, 그 밖(간단 종목)은 ref/kr_market_cls.json(DART corp_cls: K = 코스닥) — 코스닥을 .KS 로 찾으면 일봉이 빠진다."""
    global _CLS
    sym = next((s for s in UKR.BY_SYM if s.split(".")[0] == code), None)
    if sym:
        return sym
    if _CLS is None:
        try:
            _CLS = json.load(open(os.path.join(BASE, "..", "ref", "kr_market_cls.json"), encoding="utf-8"))
        except (OSError, ValueError):
            _CLS = {}
    return f"{code}.KQ" if _CLS.get(code) == "K" else f"{code}.KS"


NAME_ALIAS = {   # 블로그 목록 이름 → 기사 · 수집기가 흔히 쓰는 다른 이름(코드는 맞는데 이름이 달라 빠지던 것 — 12-12 한국투자금융지주 인수 기사에 신한지주만 붙음)
    "한국금융지주": ("한국투자금융지주",),
}


def match_stocks(post, lists):
    """수집기 stocks → [(ticker, name, "kr" | "us")]. 한국 = 코드 · 이름이 블로그 한국 목록과 모두 맞을 때(요청 8절 Q9).
    미국 = 수집기가 코드를 비워 보내므로(6자리만 받음) 이름이 블로그 미국 목록의 한글 이름과 똑같을 때만. 목록에 없는 종목은 싣지 않는다."""
    by_name = {r["n"]: t for t, r in lists.items() if r.get("mk") == "us"}
    out, seen = [], set()
    for st in post.get("stocks") or []:
        code, name = str(st.get("code") or ""), (st.get("name") or "").strip()
        row = lists.get(code)
        if re.fullmatch(r"\d{6}", code) and row and (row.get("n") == name or name in NAME_ALIAS.get(row.get("n"), ())):
            hit = (code, name, "kr")
        elif name in by_name:
            hit = (by_name[name], name, "us")
        else:
            continue
        if hit[0] not in seen:
            seen.add(hit[0])
            out.append(hit)
    return out


THEME_PAT = {   # 테마 이름(블로그 _lists.json themes) → 글 낱말 (기획 3-3 ②, 2026-11-23 다시 살림 — 11-22 목업의 관련 종목 25개)
    "kr": {"반도체": r"반도체|메모리|HBM|D램|디램|낸드|파운드리",
           "2차전지": r"2차 ?전지|이차 ?전지|배터리|양극재|음극재|전기차",
           "바이오": r"바이오|제약|신약|임상",
           "방산·조선·원전": r"방산|방위 ?산업|조선|선박|원전|원자력|SMR"},
    "us": {"AI 칩": r"AI ?(칩|반도체)|GPU|엔비디아|가속기",
           "메모리": r"메모리|HBM|D램|디램|낸드",
           "칩 생산": r"파운드리|TSMC|위탁 ?생산",
           "반도체 장비": r"반도체 ?장비|노광|ASML",
           "데이터 센터": r"데이터 ?센터",
           "AI 모델": r"앤트로픽|클로드|AI ?모델",
           "우주항공": r"우주|위성|발사체|항공우주",
           "가상자산": r"비트코인|가상 ?자산|암호 ?화폐|코인",
           "에너지": r"유가|원유|천연가스|정유",
           "양자 컴퓨터": r"양자",
           "하이퍼스케일러": r"클라우드|하이퍼스케일러|빅테크|오픈AI|앤트로픽|구글|마이크로소프트|아마존|메타"},
}


def _text(post):
    return " ".join(str(post.get(k) or "") for k in ("title", "summary", "sector")) + " " + " ".join(_text_paras(post.get("body")))


NAME_STOP = {"나스닥", "코스피", "코스닥", "다우존스"}   # 지수 · 시장 이름과 같은 종목(나스닥 Inc. NDAQ) — 글의 `나스닥 시장` 에 걸리던 것


def related_stocks(post, lists, themes=None):
    """→ [(ticker, name, mk, why)] 관련 종목 전부(자르지 않음 — 화면은 5개 + 더 보기). why = "기사" | 테마 이름.
    ① 수집기 stocks(match_stocks) ② 글에 이름이 그대로 나온 블로그 종목(한글 이름 3글자 이상 — `기아` 같은 두 글자는 낱말 속에서 잘못 걸려 뺀다)
    ③ 글 낱말이 테마에 걸리면 그 테마 구성 종목(한국 · 미국). 블로그 목록에 있는 종목만."""
    text = _text(post)
    out, seen = [], set()

    def add(t, why):
        r = lists.get(t)
        if r and t not in seen:
            seen.add(t)
            out.append((t, r["n"], r.get("mk") or ("kr" if re.fullmatch(r"\d{6}", t) else "us"), why))
    for t, _, _ in match_stocks(post, lists):
        add(t, "기사")
    for t, r in sorted(lists.items(), key=lambda kv: -(kv[1].get("c") or 0)):
        n = r.get("n") or ""
        if any(len(x) >= 3 and x not in NAME_STOP and x in text for x in (n,) + NAME_ALIAS.get(n, ())):
            add(t, "기사")
    for mk, pats in THEME_PAT.items():
        for name, members in (themes or {}).get(mk, []):
            pat = pats.get(name)
            if pat and re.search(pat, text, re.I):
                for t in members:
                    add(t, name)
    return out


def us_day(post_date, now_kst):
    """미국 종목 기준일 = 한국 날짜로 글 날짜까지 마감한 마지막 미국 거래일. 미국 D일 종가는 한국 D+1일 아침(06:30 뒤 확정으로 본다)에 나온다(날짜 = 한국 시간 하나로)."""
    ready = now_kst.date() if now_kst.hour * 60 + now_kst.minute >= 6 * 60 + 30 else now_kst.date() - datetime.timedelta(days=1)
    last = min(datetime.date.fromisoformat(post_date), ready)
    return str(last - datetime.timedelta(days=1))


def _close_kst(us_d):
    return str(datetime.date.fromisoformat(us_d) + datetime.timedelta(days=1))


def _indices(pairs, closes_of, day):
    out = []
    for sym, name in pairs:
        cl = closes_of(sym)
        m = _move(cl, day) if cl else None
        if m:
            out.append({"name": name, "day": m["day"], "close": next(v for d, v in cl if d == m["day"]), "chg_pct": m["chg"], "usual": m["usual"]})
    return out


def same_day(post, lists, closes_of, closed_through, now_kst=None, themes=None):
    """→ market = {"basis", "indices", "us_basis", "us_indices", "stocks": [{ticker, name, mk, chg_pct, usual, base, vs}]}.
    closes_of(symbol) → [(날짜, 종가)]. closed_through = 한국 마감이 끝난 마지막 날(장중 값은 쓰지 않는다).
    종목 = match_stocks. 비교 대상(헌법 제1조) = 한국 종목은 코스피, 미국 종목은 S&P 500 — 같은 시장 전체 · 같은 날."""
    now_kst = now_kst or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    day = min(post["date"], closed_through)
    out = {"indices": _indices(INDEX, closes_of, day), "us_indices": [], "stocks": []}
    out["basis"] = out["indices"][0]["day"] if out["indices"] else None
    k = next((x["chg_pct"] for x in out["indices"] if x["name"] == "코스피"), None)
    hits = related_stocks(post, lists, themes)
    if any(h[2] == "us" for h in hits):
        out["us_indices"] = _indices(US_INDEX, closes_of, us_day(post["date"], now_kst))
        out["us_basis"] = out["us_indices"][0]["day"] if out["us_indices"] else None
    spx = next((x["chg_pct"] for x in out["us_indices"] if x["name"] == "S&P 500"), None)
    for t, name, mk, why in hits:
        cl = closes_of(kr_symbol(t) if mk == "kr" else t)
        basis, base, bchg = (out.get("basis"), "코스피", k) if mk == "kr" else (out.get("us_basis"), "S&P 500", spx)
        m = _move(cl, basis) if cl and basis else None
        if not m or m["day"] != basis:
            continue
        out["stocks"].append({"ticker": t, "name": name, "mk": mk, "why": why, "chg_pct": m["chg"], "close": m["close"], "usual": m["usual"], "base": base,
                              "vs": round(m["chg"] - bchg, 2) if bchg is not None else None, "base_chg": bchg})
    out["market_wide"] = post.get("cat") in MARKET_CATS   # 시장 전체 사건(금리 · 환율 · 증시 · 관세) — 종목이 없으면 지수 카드가 곧 관련 정보
    if RELATED_FILTER:
        out["sectors"] = sector_moves(out["stocks"], lists, closes_of, {"kr": out.get("basis"), "us": out.get("us_basis")})
    out["trail"] = price_trail(post, out, lists, closes_of)
    out["material"] = None
    main = lead_stock(post, out)
    if main:
        try:   # 공시를 못 받아도 기사는 나간다(재료 문단 · Timeline 없이)
            out["material"] = NM.material(main["ticker"], thread_day(post), out.get("basis") or post["date"], post.get("_thread_ev"))
        except Exception as e:  # noqa: BLE001
            print(f"[재료] 공시 못 받음 {main['ticker']}: {str(e)[:80]}")
        try:   # 견해 줄 — 짝이 없으면 아무것도 안 더함
            ev = thread_day(post)
            ops = OP.pairs(main["ticker"], main.get("name"), post.get("event") or "", ev, now_kst.date().isoformat(), EVENT_STOP, aliases_of(post, main))
            out["opinions"] = ops
            if ops:
                m = out["material"] or {"kind": None, "items": [], "timeline": []}
                m["timeline"] = OP.merge(m.get("timeline"), ops, ev, (post.get("title") or post.get("event") or "").strip())
                out["material"] = m
        except Exception as e:  # noqa: BLE001
            print(f"[견해] 짝짓기 못 함 {main['ticker']}: {str(e)[:80]}")
    return out


# ── 주가 문단 (칼럼 꼴 — 소제목 → 첫 문장 → 그래프 → 나머지 문장) ──
# 화면이 답하는 질문 = "이 일이 있은 뒤 이 종목 주가는 어떻게 움직였고, 같은 업종 · 시장 전체와 견주면 어떤가".
# 기준(0) = 사건 날 앞 마지막 거래일 종가 · 끝 = 기준일(basis, 마감한 날). 사건 날 = 요약 · 본문 첫 문단에 나온 가장 이른 `n일`(글 날짜 이하),
#   없으면 글 날짜. 수집기 date 는 글 날짜라 공시 다음 날 글이면 공시 날이 빠진다(한화오션 12-09 공시 · 12-10 글).
# 같은 업종 = 업계 카드 사업 묶음(universe_kr.BIZ_OF + ref/kr_industry_fix.json card) 안 시가총액 큰 두 종목. 비교 대상 = 코스피(블로그 한국 종목 규칙).
# 한국 종목만. 사건 날 뒤 마감한 날이 없으면(아침 글 · 주말 글) 문단 없음 — 장 마감 뒤 refresh 가 다시 그리며 붙는다. 새 받기 = 같은 업종 두 종목 일봉, AI 0.
PEER_N = 2
_GROUP = None


def biz_group(code):
    global _GROUP
    if _GROUP is None:
        _GROUP = dict(UKR.BIZ_OF)
        try:
            for c, v in json.load(open(os.path.join(BASE, "..", "ref", "kr_industry_fix.json"), encoding="utf-8")).get("card", {}).items():
                _GROUP.setdefault(c, v.get("group"))
        except (OSError, ValueError):
            pass
    return _GROUP.get(code)


def event_day(post):
    """사건 날 = 요약 · 본문 첫 문단의 가장 이른 `n일`(글 날짜 이하 — 글 날짜보다 큰 날은 지난달). 없으면 글 날짜."""
    pd = datetime.date.fromisoformat(post["date"])
    text = " ".join([post.get("summary") or ""] + _text_paras(post.get("body"))[:1])
    days = []
    # 달이 적힌 날(`11월 22일` · `2027년 3월 17일`) = 그 달 그대로 읽는다 — 달을 버리고 `17일` 만 읽으면 지난달 17일로 잡혔다(12-12 미국 기사 시험)
    for y, mo, n in re.findall(r"(?:(\d{4})년\s*)?(?<!\d)(\d{1,2})월\s*(\d{1,2})일(?![간째])", text):
        try:
            d = datetime.date(int(y) if y else pd.year, int(mo), int(n))
        except ValueError:
            continue
        if 0 <= (pd - d).days <= 14:   # 글 날짜 앞 14일 안만(Timeline 창과 같은 폭) — 앞으로 있을 일 · 오래된 배경 날짜(`지난 10월 14일`)는 사건 날이 아니다
            days.append(d)
    for n in re.findall(r"(?<![\d.,])(?<!월 )(?<!월)(\d{1,2})일(?![간째])", text):
        n = int(n)
        if not 1 <= n <= 31:
            continue
        y, m = (pd.year, pd.month) if n <= pd.day else ((pd.year, pd.month - 1) if pd.month > 1 else (pd.year - 1, 12))
        try:
            days.append(datetime.date(y, m, n))
        except ValueError:
            continue
    return str(min(days)) if days else post["date"]


def aliases_of(post, main):
    """주인공 종목의 다른 이름 — 수집기가 적은 이름 · NAME_ALIAS (견해 짝짓기에서 산업 리포트 요지의 종목 찾기)."""
    names = [str(x.get("name") or "") for x in post.get("stocks") or [] if str(x.get("code") or "") == main["ticker"]]
    return tuple(n for n in dict.fromkeys(names + list(NAME_ALIAS.get(main.get("name"), ()))) if n)


def thread_day(post):
    """줄기의 첫 사건 날 — 이어 쓰는 글이면 앞 글의 사건 날(publish_news 가 _thread_ev 로 넘김)과 이 글 사건 날 중 이른 날."""
    ev = event_day(post)
    return min(ev, post["_thread_ev"]) if post.get("_thread_ev") else ev


def lead_stock(post, market):
    """주가 문단 · 재료 문단의 주인공 = 기사 종목(한국) 가운데 제목에 이름이 나온 첫 종목, 없으면 첫 종목.
    수집기가 거래 상대(파는 쪽 은행 · 지주)를 먼저 적으면 그 종목이 주인공이 되던 것(12-12 인수 기사 → 신한지주)."""
    kr = [x for x in market.get("stocks") or [] if x.get("why") == "기사" and x.get("mk") == "kr"]
    title = post.get("title") or ""
    hit = next((x for x in kr if any(n in title for n in (x["name"],) + NAME_ALIAS.get(x["name"], ()))), None)
    if not hit and market.get("market_wide"):   # 시장 전체 기사(분류 MARKET_CATS)인데 제목에 종목이 없으면 주인공 없음 → 주가 · 재료 문단 없음(12-12 사용자: 코스피 급락 기사에 삼성전자 주가 문단)
        return None
    return hit or (kr[0] if kr else None)


def price_trail(post, market, lists, closes_of):
    """→ {"ev", "d0", "days", "main": (이름, [값]), "peers": [(이름, [값])], "base": ("코스피", [값])} 또는 None. 값 = 종가 그대로(그리는 쪽이 % 로)."""
    basis = market.get("basis")
    main = lead_stock(post, market)
    if not basis or not main:
        return None
    ev = min(thread_day(post), basis)
    cl = closes_of(kr_symbol(main["ticker"]))
    before = [d for d, _ in cl if d < ev]
    if not before:
        return None
    d0 = before[-1]
    days = [d for d, _ in cl if d0 <= d <= basis]
    if len(days) < 2:
        return None

    def line(sym):
        c = dict(closes_of(sym) or [])
        return [c[d] for d in days] if all(d in c for d in days) else None
    own = {x["ticker"] for x in market.get("stocks") or [] if x.get("why") == "기사"}
    g = biz_group(main["ticker"])
    peers = []
    if g:
        cands = sorted((t for t in lists if t != main["ticker"] and (lists[t].get("mk") == "kr") and biz_group(t) == g),
                       key=lambda t: -(lists[t].get("c") or 0))
        for t in cands:
            v = line(kr_symbol(t))
            if v:
                peers.append((lists[t]["n"], v, t))
            if len(peers) == PEER_N:
                break
    base = line("^KS11")
    return {"ev": ev, "d0": d0, "days": days, "main": (main["name"], line(kr_symbol(main["ticker"])), main["ticker"]),
            "peers": peers, "base": ("코스피", base) if base else None, "group": g, "own_peer": [t for _, _, t in peers if t in own]}


# ── 관련 정보 거르기 — 코스피 · 코스닥은 기본 정보라 모든 기사에 같이 넣지 않는다 ──
# 켜면: 종목 기사 = 지수 카드 빼고 종목 줄 + 업종 줄(비교 지수는 종목 줄 아래 회색 줄에 그대로, 헌법 제1조) ·
#       시장 전체 기사(MARKET_CATS) = 지수 카드 남김 · 둘 다 아니면 칸 생략.
RELATED_FILTER = True
SECTOR_MIN = 5   # 업종 평균에 쓸 다른 종목 최소 수 — 적으면 평균이 한두 종목 값이 된다
SECTOR_FETCH = False   # 목록 기준일(_d)이 기사 기준일과 다를 때 업종 종목 일봉을 하나씩 받을지 — 발행기 = 안 받고 업종 줄만 뺀다(업종 하나에 요청 ~180), 목업만 켬


def sector_moves(stocks, lists, closes_of, bases):
    """기사 종목의 큰 업종(종목 모아보기 `s`)마다 같은 시장 · 같은 업종 다른 종목들의 같은 날 단순 평균 등락 → [{mk, name, chg_pct, n, tickers}].
    bases = {"kr": 한국 기준일, "us": 미국 기준일(미국 날짜)}. 한국 · 미국 같은 규칙(미국도 업종 ETF 대신 목록 종목 평균 — 화면 · 계산을 하나로).
    새 수집 없음: 목록 기준일(_d)이 같은 날이면 목록 등락(r) — 다르면 업종 줄을 뺀다(SECTOR_FETCH 목업만 일봉으로). 세부 업종은 종목이 적어(택배 · 물류 = 1) 큰 업종만."""
    out, done = [], set()
    for x in stocks:
        mk = x.get("mk")
        basis = bases.get(mk)
        if not basis or x.get("why") != "기사":
            continue
        sec = (lists.get(x["ticker"]) or {}).get("s")
        if not sec or (mk, sec) in done:
            continue
        done.add((mk, sec))
        own = {y["ticker"] for y in stocks}
        vals = []
        for t, r in lists.items():
            if r.get("mk") != mk or r.get("s") != sec or t in own:
                continue
            if (r.get("d") or r.get("_d")) == basis and r.get("r") is not None:   # 줄마다 시세 날짜(d), 없으면 목록 기준일
                vals.append(r["r"])
                continue
            if not SECTOR_FETCH:
                continue
            cl = closes_of(kr_symbol(t) if mk == "kr" else t)
            m = _move(cl, basis) if cl else None
            if m and m["day"] == basis:
                vals.append(m["chg"])
        if len(vals) >= SECTOR_MIN:
            out.append({"mk": mk, "name": sec, "chg_pct": round(statistics.mean(vals), 2), "n": len(vals),
                        "tickers": [y["ticker"] for y in stocks if y.get("mk") == mk and (lists.get(y["ticker"]) or {}).get("s") == sec]})
    return out


def sector_row(sec, first, both=False):
    """업종 줄 — 종목 줄과 같은 줄 높이 · 오른쪽 증감. 왼쪽 = 업종 그림(기본형 회색 원, 로고와 같은 크기) · `산업재 업종` 굵게 · 아래 회색 `다른 종목 n개 평균`."""
    v = sec["chg_pct"]
    left = (f'<span style="display:flex;align-items:flex-start;min-width:0;flex:1 1 auto;margin-top:4.5px;">'
            f'<span style="flex:none;display:flex;align-items:center;margin-right:{SR.LOGO_GAP}px;">{dk.soft_icon(dk.sector_icon_name(sec["name"]) or "bars", size=SR.LOGO_Z)}</span>'
            f'<span style="min-width:0;flex:1 1 auto;margin-top:5.5px;"><span style="display:block;font-size:16px;line-height:24px;white-space:nowrap;">'
            f'<span style="font-weight:700;color:#111;">{dk.esc(sec["name"])} 업종</span></span>'
            f'<span style="display:block;margin-top:6px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:#6B7280;">같은 업종 다른 {("미국 " if sec.get("mk") == "us" else "한국 ") if both else ""}종목 {sec["n"]}개 평균</span></span></span>')
    right = (f'<span style="flex:none;display:flex;flex-direction:column;align-items:flex-end;white-space:nowrap;margin-top:10px;">'
             f'<span style="font-size:16px;line-height:24px;">{SR.chg(v)}</span></span>')
    sep = "" if first else "border-top:1px solid #E2E8F0;"
    return (f'<span data-sector-row="1" style="display:flex;justify-content:space-between;gap:12px;padding:{SR.LIST_ROW_PAD}px 12px;white-space:nowrap;line-height:24px;align-items:flex-start;{sep}">'
            f'{left}{right}</span>')


# ── Newfact 글 줄 (다른 화면에 싣는 한 줄) ──
# 홈 `오늘의 Newfact` 글 줄과 같은 꼴:
# 제목 앞 네모 배지(흰 22 · 회색 테두리 · 로고 두 사선) · 제목 한 줄 … · 요약 두 줄 … · 메타 = 시각 · Newfact · 같은 창 상세 글.
# 재료 = gh-pages news-posts.json `recent`(발행기 write_card — 최근 48시간 공개 글 + 관련 정보에 나온 한국 종목 코드). 받는 쪽(종목 페이지 · 한국 리포트)은 빌드 때 한 번 읽는다 — 방문자 요청 0, AI 0.
NF_POSTS_URL = "https://raw.githubusercontent.com/red6keep-droid/alphascope/gh-pages/news-posts.json"
NF_MARK = ('<svg viewBox="0 0 126 116" width="14" height="13" aria-hidden="true" style="display:block;">'
           '<path d="M126 53.9424L66.4091 115.131H14.0898L76.0954 53.9424H126Z" fill="#DD0000"/><path d="M66.228 0H115.534L51.9111 59.1757H0L66.228 0Z" fill="#000"/></svg>')
NF_CLAMP2 = "display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;"
_RECENT = None


def recent_posts(hours=48, now=None):
    """news-posts.json `recent` 중 hours 안 공개 글 [{slug, title, summary, url, published, stocks}]. 목업 · 시험 = NF_POSTS_FILE. 못 받으면 []."""
    global _RECENT
    if _RECENT is None:
        _RECENT = []
        try:
            p = os.environ.get("NF_POSTS_FILE")
            if p:
                d = json.load(open(p, encoding="utf-8"))
            else:
                import urllib.request
                with urllib.request.urlopen(NF_POSTS_URL, timeout=20) as r:
                    d = json.loads(r.read().decode("utf-8"))
            _RECENT = [x for x in d.get("recent") or [] if x.get("url") and x.get("title")]
        except Exception as e:  # noqa: BLE001 — 뉴스의 덤, 페이지를 막지 않는다
            print(f"[news] Newfact 글 목록 못 읽음 — 글 줄 없이: {str(e)[:120]}")
    now = now or datetime.datetime.now(datetime.timezone.utc)
    out = []
    for x in _RECENT:
        try:
            t = datetime.datetime.fromisoformat(x["published"].replace("Z", "+00:00"))
        except (KeyError, ValueError):
            continue
        if now - t <= datetime.timedelta(hours=hours):
            out.append(x)
    return out


def nf_badge():
    return ('<span role="img" aria-label="Newfact" style="flex:none;display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;'
            f'width:22px;height:22px;border-radius:6px;background:#fff;border:1px solid #CBD5E1;margin:4px 6px 0 0;">{NF_MARK}</span>')


def post_row(p):
    """Newfact 글 한 줄(공용 뉴스 카드 자리) — 배지 + 제목 한 줄 … / 요약 두 줄 … / 시각 · Newfact. 누르면 같은 창 상세 글."""
    try:
        t = datetime.datetime.fromisoformat(p["published"].replace("Z", "+00:00")).astimezone(datetime.timezone(datetime.timedelta(hours=9)))
        when = f"{t.month:02d}.{t.day:02d} {t.hour:02d}:{t.minute:02d}"
    except (KeyError, ValueError):
        when = ""
    head = (f'<a href="{dk.esc(p["url"])}" data-nf-post="{dk.esc(p.get("slug") or "")}" style="display:flex;align-items:flex-start;color:#111;font-weight:700;text-decoration:none;'
            f'font-size:{dk.NEWS_TITLE_FS};line-height:{dk.NEWS_TITLE_LH};">{nf_badge()}'
            f'<span style="min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{dk.esc(p["title"])}</span></a>')
    summ = (f'<span style="{dk.NEWS_SUM}{NF_CLAMP2}">{dk.esc(p["summary"])}</span>') if p.get("summary") else ""
    meta = f'<span style="display:flex;align-items:center;margin:8px 0 1px;line-height:1;"><span style="color:{dk.SUB};font-size:{dk.TINY};line-height:{dk.LH_TINY};">{" · ".join(x for x in (when, "Newfact") if x)}</span></span>'
    return dk.keep_tone(head + summ) + meta


# ── 화면 ──
def _paras(body):
    return [p.strip() for p in re.split(r"\n\s*\n|\n", body or "") if p.strip()]


HEAD = re.compile(r"^##\s+(.+)$")   # 본문 작은 제목 줄(수집기 80절 · 12-19) — `## 누구와 맺었나`
# 작은 제목 앞 회색 원 아이콘(12-19 사용자) — 공용 아이콘에 물음표가 없어 물음말로 고른다. 물음말이 둘이면 앞에 나온 것(`누구 지분을 얼마에` = 사람)
HEAD_ICON = [("person", r"누구|누가"), ("building", r"어디|어느 회사"), ("won", r"얼마|금액|규모"), ("calendar", r"언제|기간|까지"), ("clock", r"단계|절차|과정|어떻게")]


def head_icon(text):
    hits = [(m.start(), name) for name, pat in HEAD_ICON for m in [re.search(pat, text)] if m]
    return min(hits)[1] if hits else "news"


def sub_head(text):
    """본문 작은 제목 = 공용 소제목(dk.sub_label) + 앞 회색 원 아이콘(30 = 주가 · 재료 문단 소제목과 같은 크기, 12-19 사용자 · 글자와 6) · 글자 시작선 · 위 34."""
    return (dk.sub_label(text)
            .replace("font-weight:700;margin:24px 0 10px;", f"font-weight:700;padding-left:{dk.ALIGN_PX}px;margin:{24 + SR.GROUP_GAP}px 0 10px;", 1)
            .replace('<span style="display:flex;align-items:center;gap:7px;">', '<span style="display:flex;align-items:center;gap:6px;">' + dk.soft_icon(head_icon(text), 30), 1))


def _text_paras(body):
    """글자로 쓰는 본문(요약 대신 첫 문장 · 사건 날 · 종목 찾기) = 작은 제목 줄을 뺀 문단만(80절 R118)."""
    return [p for p in _paras(body) if not HEAD.match(p)]


def _first_sentence(body):
    t = SR.emph(" ".join(_text_paras(body))[:400], False)
    m = re.match(r"(.+?다\.)", t)
    return m.group(1) if m else t


# ── 되풀이 문단 빼기 — 요약 상자 · 앞 문단이 이미 말한 문장만으로 된 문단은 그리지 않는다 ──
REPEAT = 0.8   # 문장의 두 글자 조각 중 앞 문장 하나에 이미 있는 몫. 이 값 이상이고 새 숫자가 없으면 되풀이
_SENT = re.compile(r"(?<=다\.)\s+")


def _sents(text):
    return [s.strip() for s in _SENT.split(text or "") if s.strip()]


def _nums(text):
    return set(re.findall(r"\d+(?:\.\d+)?", SR.emph(text or "", False).replace(",", "")))


def _grams(text):
    s = re.sub(r"[^가-힣A-Za-z0-9]", "", SR.emph(text or "", False))
    return {s[i:i + 2] for i in range(len(s) - 1)}


def fresh_paras(summary, body, derived=False):
    """본문 문단(작은 제목 줄 포함) 중 그릴 것만. → (문단 목록, 뺀 문단 목록)
    - 문단의 모든 문장이 요약 상자 · 앞 문단의 한 문장과 REPEAT 이상 겹치고 새 숫자가 없으면 그 문단을 뺀다. 작은 제목도 같이.
      한 문장이라도 새 내용이면 문단을 그대로 둔다(문장을 골라 지우지 않는다 — 글 흐름이 끊긴다).
    - derived = 요약 칸이 비어 본문 첫 문장을 요약 상자에 올린 글: 그 첫 문장은 본문에서 뺀다(같은 문장이 위아래로 두 번 나오던 것).
    - 답 문단이 빠졌거나 없는 작은 제목은 그리지 않는다."""
    seen = _sents(SR.emph(summary or "", False))
    seen_g, seen_n = [_grams(s) for s in seen], _nums(" ".join(seen))
    out, cut, head, first = [], [], None, True
    for p in _paras(body):
        if HEAD.match(p):
            head = p
            continue
        ss = _sents(p)
        if first and derived and ss and seen and SR.emph(ss[0], False) == seen[0]:
            ss = ss[1:]
            p = " ".join(ss)
        first = False

        def repeat(s):
            g = _grams(s)
            return bool(g) and not (_nums(s) - seen_n) and max((len(g & t) / len(g) for t in seen_g), default=0) >= REPEAT
        if not ss or all(repeat(s) for s in ss):
            if p:
                cut.append(p)
        else:
            out += ([head] if head else []) + [p]
            seen_g += [_grams(s) for s in ss]
            seen_n |= _nums(p)
        head = None
    return out, cut


def _pct(v, unit="%"):
    return f"{abs(v):.2f}{unit}".replace(".00", "") if v is not None else ""


def _cmp_line(x):
    """종목 줄 아래 회색 비교 줄 — 시황과 같은 함수(story_render.cmp_bits). 인과 말은 넣지 않는다 (요청 Q10)."""
    return SR.cmp_bits(x["chg_pct"], x.get("base") or "코스피", x.get("base_chg"), x.get("usual"))


def _md(d):
    return f"{int(d[5:7])}.{d[8:10]}"


IDX_NAME, IDX_CHG = 15, 16   # 이름 · 숫자 사이 위 4 → 1 · 지수 칸 이름 · 종가 16 → 15, 증감(굵은 색) 17 → 16
SEC_TITLE = 15               # 칸 제목 `관련 정보` = 지수 칸 이름(코스피)과 같은 크기 — 폰 테마 h2 20px !important 를 피해 안쪽 span 이 크기를 갖는다
SEC_ICON = 18                # 제목 앞 아이콘 20 → 18


def _idx_card(cells_src):
    """지수 칸 = 카드 하나를 넷(2 × 2)으로 — 코스피 · 코스닥 / S&P 500 · 나스닥. 한국만이면 한 줄 둘.
    칸 꼴 = 시황 해설 지수 칸(SR.index_row)과 같은 이름 · 종가 · 증감."""
    cells = []
    for x in cells_src:
        if x.get("close") is None or x.get("chg_pct") is None:
            continue
        ink = dk.UP if x["chg_pct"] > 0 else dk.DOWN if x["chg_pct"] < 0 else "#111"
        cells.append(f'<span style="font-weight:700;color:#111;font-size:{IDX_NAME}px;line-height:{dk.LH_CARD};white-space:nowrap;display:block;">{dk.paren(dk.esc(SR.INDEX_NAMES.get(x["name"], x["name"])))}</span>'
                     f'<span style="display:block;margin-top:1px;line-height:25px;white-space:nowrap;"><span style="font-size:{IDX_NAME}px;color:{ink};">{x["close"]:,.2f}</span> '
                     f'<span style="font-size:{IDX_CHG}px;">{SR.chg(x["chg_pct"])}</span></span>')
    if not cells:
        return ""
    line = dk.card_line("neutral")
    pad = f"padding:{14 - dk.VP}px 12px;"
    inner = "".join(f'<span data-idx-cell="1" style="display:block;min-width:0;box-sizing:border-box;background:#fff;{pad}'
                    f'{"" if k % 2 == 0 else f"border-left:1px solid {line};"}{"" if k < 2 else f"border-top:1px solid {line};"}">{c}</span>' for k, c in enumerate(cells))
    return (f'<div data-cards="1" style="margin:0 0 8px;"><span style="display:grid;grid-template-columns:1fr 1fr;border:1px solid {dk.CARD_DIR["neutral"][1]};'
            f'border-radius:8px;overflow:hidden;">{inner}</span></div>')


STOCKS_SHOWN = 2   # 관련 종목 = 2개 펼침 + 카드 안 더 보기
WHITE_BOX = "display:block;background:#fff;border:1px solid #E2E8F0;border-radius:8px;overflow:hidden;"


REL_ICON = "#6B7280"          # `관련 정보` 아이콘 네모 = 회색(보라 쓰지 않음)
MONEY = re.compile(r"−?\d[\d,.]*\s?(?:조|억|만)(?:\s?\d[\d,.]*\s?(?:억|만))*\s?원")


def money_title(t):
    """제목 속 금액 = `3조 2,222억원` 처럼 조 · 억 · 만 뒤는 띄우고 `원`은 붙여 쓰고(12-18 사용자), 금액 가운데서 줄을 바꾸지 않는다."""
    def one(m):
        x = re.sub(r"(조|억|만)\s?(?=\d)", r"\1 ", m.group(0))
        x = re.sub(r"\s?원$", "원", x)
        return f'<span style="white-space:nowrap;">{x}</span>'
    return MONEY.sub(one, t)


# 칼럼과 같은 페이지 규칙 — 머리 줄 아래 구분선 = 맨 위에선 없고 스크롤하면 나옴 · 폰에서 두 줄 넘게 감기는 소제목(h2[data-col-head]) 행간 28
COL_PAGE = ('<style>body:has([data-headline]) .pr-sticky{border-bottom:1px solid transparent !important;}'
            'body.col-scrolled:has([data-headline]) .pr-sticky{border-bottom-color:#E2E8F0 !important;}'
            '@media (max-width:680px){.post-body h2[data-col-head][data-h2-loose]{line-height:28px !important;}}</style>'
            "<script>(function(){function f(){document.body.classList.toggle('col-scrolled',(window.scrollY||document.documentElement.scrollTop||0)>0);}"
            "window.addEventListener('scroll',f,{passive:true});f();"
            "function lo(){var hs=document.querySelectorAll('h2[data-col-head]');for(var i=0;i<hs.length;i++){var h=hs[i],t=h.lastElementChild;if(!t)continue;"
            "var lh=parseFloat(getComputedStyle(t).lineHeight)||26;h.toggleAttribute('data-h2-loose',t.getBoundingClientRect().height>lh*1.5);}}"
            "document.addEventListener('DOMContentLoaded',lo);window.addEventListener('load',lo);window.addEventListener('resize',lo);"
            "if(document.fonts&&document.fonts.ready)document.fonts.ready.then(lo);})();</script>")
COL_FONT = "'AS Num','Noto Sans KR','Noto Sans',system-ui,-apple-system,'Segoe UI',sans-serif"   # 칼럼 제목과 같은 글꼴


# ── 주가 문단 그리기 — 확정 목업(mock_news_thread.py col_para · price_chart · mv)과 같은 꼴 ──
COL_HEAD = ('<h2 data-col-head="1" style="scroll-margin-top:72px;display:flex;align-items:flex-start;gap:10px;margin:55px 0 16px;font-size:22px;line-height:32px;font-weight:700;color:#111;word-break:keep-all !important;padding-left:6px;">'
            '<span style="flex:none;display:flex;align-items:center;height:26px;height:1lh;margin:2px 0;">{icon}</span>'
            '<span style="word-break:keep-all !important;margin:2px 0;">{text}</span></h2>')   # = 칼럼 소제목(회색 원 30 아이콘)
COL_P = '<p style="font-size:19px;line-height:35px;color:#333;margin:0 0 16px;word-break:keep-all;padding-left:6px;">'   # = 칼럼 본문 문단
PURPLE = "#5012BB"   # 기사 본문 강조 글씨와 같은 보라
TRI = dk.tri_px(19)   # 본문 19px 옆 ▲ · ▼


def _col(word, num=""):
    up = word == "상승"
    return (f'<span style="color:{dk.UP if up else dk.DOWN};white-space:nowrap;"><span style="font-size:{TRI}px;vertical-align:1px;">{"▲" if up else "▼"}</span>'
            f'&nbsp;{num}{word}</span>')


def mv(x):
    """문장 꾸밈 — `n% 상승 · 하락` 과 맨 `상승 · 하락` = ▲ 빨강 · ▼ 파랑(확정 목업과 같음)."""
    x = re.sub(r"==(.+?)==", lambda m: f'<span style="color:{PURPLE};">{m.group(1)}</span>', x)   # 보라 강조(기사 본문과 같음)
    parts = re.split(r"(\d[\d,.]*% (?:상승|하락))", x)
    out = []
    for i, part in enumerate(parts):
        if i % 2:
            num, word = part.rsplit(" ", 1)
            out.append(_col(word, num + " "))
        else:
            out.append(re.sub(r"(?<![팩덜더])(상승|하락)(?=[했한하])", lambda m: _col(m.group(1)), part))
    return "".join(out)


def _rel(xs):
    return [(x / xs[0] - 1) * 100 for x in xs]


def _p2(v):
    return f"{abs(v):.2f}%"


def _dd(d):
    return f"{int(d[8:10])}일"


def _word(v):
    return "상승" if v > 0 else "하락" if v < 0 else ""


def _did(v, end):
    """`1.16% 하락했고` · `그대로였습니다` — end = 고 | 습니다."""
    w = _word(v)
    return (f"{_p2(v)} {w}했{end}" if w else f"그대로였{end}")


def trail_texts(t):
    """→ (소제목, 첫 문장, 나머지 문장). 인과 말 없이 견준 값만(헌법 제1조 비교 대상 = 같은 업종 두 종목 · 코스피)."""
    name, vals = t["main"][0], _rel(t["main"][1])
    after = t["days"][1:]
    one = len(after) == 1
    last = vals[-1]
    period = _dd(after[0]) if one else f"{_dd(after[0])}부터 {_dd(after[-1])}까지"
    pw = [(n, _rel(v)[-1]) for n, v, _ in t["peers"]]
    bw = _rel(t["base"][1])[-1] if t.get("base") else None
    w = _word(last)
    if not w:
        head = f"{period} {dk.josa(name, '은')} {int(t['d0'][5:7])}월 {_dd(t['d0'])} 종가와 같았습니다."
    elif len(pw) == 2:
        a, b = _word(pw[0][1]), _word(pw[1][1])
        tail = (f"같은 업종 두 종목{'도' if a == w else '은'} {a}했습니다." if a and a == b else "같은 업종 두 종목은 엇갈렸습니다.")
        head = f"{period} {dk.josa(name, '은')} {w}했고 {tail}"
    elif len(pw) == 1:
        a = _word(pw[0][1])
        head = f"{period} {dk.josa(name, '은')} {w}했고 같은 업종 {pw[0][0] + '도' if a and a == w else dk.josa(pw[0][0], '은')} {a + '했습니다.' if a else '그대로였습니다.'}"
    elif bw is not None:
        a = _word(bw)
        head = f"{period} {dk.josa(name, '은')} {w}했고 {t['base'][0] + '도' if a == w else dk.josa(t['base'][0], '은')} {a + '했습니다.' if a else '그대로였습니다.'}"   # 비교 지수 이름 = base(한국 코스피 · 미국 S&P 500)
    else:
        head = f"{period} {dk.josa(name, '은')} {w}했습니다."
    # 첫 문장 — 기준일 종가와 견준 날마다 값(넷 이상이면 마지막 날만, 그래프에 전부 있음)
    shown = list(zip(after, vals[1:]))
    if len(shown) > 3:
        shown = shown[-1:]
    hl = lambda v: "높았" if v > 0 else "낮았" if v < 0 else "같았"   # noqa: E731
    if len({hl(v) for _, v in shown}) == 1:
        body = ", ".join(f"{_dd(d)} {_p2(v)}" if v else _dd(d) for d, v in shown) + f" {hl(shown[0][1])}습니다."
    else:
        body = "고, ".join(f"{_dd(d)} {_p2(v)} {hl(v)}" for d, v in shown) + "습니다."
    first = f"{int(t['d0'][5:7])}월 {_dd(t['d0'])} 종가와 견주면 {dk.josa(name, '은')} {body}"
    # 나머지 — 같은 날(까지) 같은 업종 두 종목 · 코스피
    items = list(pw) + ([(t["base"][0], bw)] if bw is not None else [])
    rest = ""
    if items:
        lead = "같은 날" if one else f"{_dd(after[-1])}까지"
        if len(items) == 1:
            rest = f"{lead} {dk.josa(items[0][0], '은')} {_did(items[0][1], '습니다')}."
        else:
            mid = ", ".join(f"{dk.josa(n, '은')} {_p2(v)} {_word(v)}" if _word(v) else f"{dk.josa(n, '은')} 그대로" for n, v in items[:-2])
            pen = f"{dk.josa(items[-2][0], '은')} {_did(items[-2][1], '고')}"
            rest = f"{lead} " + (mid + ", " if mid else "") + f"{pen} {dk.josa(items[-1][0], '은')} {_did(items[-1][1], '습니다')}."
    return head, first, rest


def trail_chart(t):
    """같은 기간 선 그래프(dk.trend_card) — 종목 · 같은 업종 종목 = 색 선, 코스피 = 비교 대상(회색 점선). 확정 목업 price_chart 와 같음."""
    ss = [(n, [round(x, 2) for x in _rel(v)], dk.CHART_SERIES[i], "solid") for i, (n, v) in enumerate([t["main"][:2]] + [p[:2] for p in t["peers"]])]
    if t.get("base"):
        ss.append((t["base"][0], [round(x, 2) for x in _rel(t["base"][1])], dk.CHART_CMP, "dash"))
    title = f"{int(t['d0'][5:7])}월 {_dd(t['d0'])} 종가 기준 주가 변화"
    html = dk.trend_card(title, [_dd(d) for d in t["days"]], ss, lambda v: f"{v:+.1f}%".replace("-", "−"), ends_only=True)
    html = html.replace(f"margin:0 {dk.CHART_CARD_X}px;", "margin:0;", 1)   # 기사 안 = 관련 정보 카드와 같은 폭
    tt = '<span style="display:block;font-weight:700;color:#111;font-size:16px;line-height:24px;margin:0 0 4px;">'
    if html.count(tt) == 1:
        html = html.replace(tt, tt.replace("font-weight:700;", "font-weight:400;"), 1)   # 기사 안 그래프 제목 = 굵기 없이 왼쪽 정렬(공통 규칙)
    return re.sub(r'color:#111;">([+−])', lambda m: f'color:{dk.UP if m.group(1) == "+" else dk.DOWN};">{m.group(1)}', html)   # 끝 값 = 상승 빨강 · 하락 파랑


def trail_section(t):
    """주가 문단 = 소제목(칼럼 꼴) → 첫 문장 → 그래프 → 나머지 문장(공통 규칙). 재료가 없으면 빈 문자열."""
    if not t or not t.get("main") or not t["main"][1]:
        return ""
    head, first, rest = trail_texts(t)
    icon = dk.soft_icon("trend_down" if _rel(t["main"][1])[-1] < 0 else "trend", 30)
    return (f'<div data-trail="{dk.esc(t["d0"])}" data-trail-ev="{dk.esc(t["ev"])}">' + COL_HEAD.format(icon=icon, text=mv(dk.esc(head)))
            + COL_P + mv(dk.esc(first)) + "</p>" + (f'<div style="margin:0 0 16px;">{trail_chart(t)}</div>' if len(t["days"]) >= 3 else "")   # 점 둘(기준일 · 하루)이면 그래프 없이 문장만(12-12 사용자)
            + (COL_P + mv(dk.esc(rest)) + "</p>" if rest else "") + "</div>")


# ── Timeline 카드 · 재료 문단 — 확정 목업(mock_news_thread.py timeline(card=True) · col_para)과 같은 꼴 ──
TL_DOT = f'<span style="display:block;width:{HP.TL_DOT}px;height:{HP.TL_DOT}px;box-sizing:border-box;border:2px solid {HP.TL_LINE};border-radius:50%;background:#fff;"></span>'
TL_LH = int(dk.LH_CARD.rstrip("px"))
TL_CSS = ('<style>.nf-tl>summary{list-style:none;cursor:pointer;display:block;}.nf-tl>summary::-webkit-details-marker{display:none;}'
          '.nf-tl:not([open]) .nf-tl-seg{border-left-color:transparent !important;}.nf-tl:not([open]) .nf-tl-gap{padding-bottom:0 !important;}</style>')   # 접힌 채 = 최근 날 아래 점선 숨김
TL_FS = 15   # 카드 안 `Newfact Timeline` 제목
TL_FACT = "color:#333;font-size:16px;line-height:26px;font-weight:400;word-break:normal;overflow-wrap:break-word;"


TL_NOTE = f"color:{dk.SUB};font-size:14px;line-height:22px;font-weight:400;word-break:normal;overflow-wrap:break-word;"


def _tl_fact(text, by, d, notes=()):
    tail = f' <span style="color:{dk.SUB};font-size:{dk.TINY};white-space:nowrap;">- {dk.esc(by)}</span>' if by else ""
    label = (" " + dk.dir_box(d, dk.DIR_FACT)) if d else ""   # 방향 = news_material.tl_dir(상승팩트 · 하락팩트 · 중립)
    sub = "".join(f'<span style="display:block;{TL_NOTE}">{money_title(dk.esc(n))}</span>' for n in notes)   # 인수 · 지분 취득 = 크기 밖 사실 셋(news_material._acq_note), 방향은 정하지 않음
    return f'<span style="display:block;{TL_FACT}margin:0 0 4px;">{money_title(dk.esc(text))}{tail}{label}{sub}</span>'


def _tl_day(day, facts, last):
    rows = "".join(_tl_fact(*f) for f in facts)
    body = (f'<span style="display:block;font-size:{dk.NAME};line-height:{dk.LH_CARD};color:#111;font-weight:700;">{dk.esc(day)}</span>'
            f'<span class="nf-tl-gap" style="display:block;padding:4px 0 {0 if last else HP.TL_DAY_GAP + 6}px;">{rows}</span>')
    seg = "width:0;" if last else f"width:0;border-left:1px dashed {HP.TL_LINE};"
    rail = (f'<span aria-hidden="true" style="display:flex;flex-direction:column;align-items:center;flex:none;width:{HP.TL_RAIL}px;">'
            f'<span style="display:flex;align-items:center;justify-content:center;height:{TL_LH}px;flex:none;">{TL_DOT}</span>'
            f'<span class="nf-tl-seg" style="{seg}flex:1;min-height:0;"></span></span>')
    return f'<div style="display:flex;align-items:stretch;gap:8px;">{rail}<div style="flex:1;min-width:0;">{body}</div></div>'


def timeline_card(m):
    """회색 강조 카드 안 `Newfact Timeline` — 최근 날 하나 늘 보임, 나머지는 펼치면. 사실이 두 날 넘게 이어질 때만(하루뿐이면 "")."""
    days = (m or {}).get("timeline") or []
    if len(days) < 2:
        return ""
    days = [(d, fs[::-1]) for d, fs in days]   # 최근 날이 맨 위 · 날 안에서도 최근 공시가 위
    bg, bd = dk.CARD_DIR["neutral"]
    btn = dk.fold_btn(dk.lighten(bg, 0.2), bd)
    title = HP.timeline_title().replace("Timeline</h2>", f'<span style="font-size:{TL_FS}px;line-height:{dk.LH_CARD};">Newfact Timeline</span></h2>', 1)
    title = title.replace("</h2>", f'<span style="margin-left:auto;display:inline-flex;">{btn}</span></h2>', 1)
    title = title.replace(f"font-size:{HP.TL_TITLE_FS}px;", f"font-size:{TL_FS}px;", 1).replace(f'width="{HP.TL_TITLE_ICON}" height="{HP.TL_TITLE_ICON}"', 'width="18" height="18"', 1)
    title = re.sub(r"margin:\d+px 0 \d+px;", "margin:0 0 8px;", title.replace(f"padding-top:{HP.TL_TITLE_GAP}px;", "padding-top:0;", 1), count=1)
    rows = [_tl_day(d, fs, i == len(days) - 1) for i, (d, fs) in enumerate(days)]
    return (TL_CSS + f'<div data-timeline="1" style="background:{bg};border:1px solid {bd};border-radius:10px;padding:14px 14px 16px 8px;margin:26px 0 26px;">'
            f'<details data-acc="1" class="nf-tl" style="margin:0;"><summary>{title}'
            f'<div style="padding:6px {dk.ALIGN_PX}px 0;">{rows[0]}</div></summary>'
            f'<div style="padding:0 {dk.ALIGN_PX}px;">{"".join(rows[1:])}</div></details></div>')


MAT_ICON = {"수주": "bars", "증자": "bars"}


def material_section(m):
    """재료 묶음 문단 — 칼럼 소제목 + 본문(소제목 규칙: 받쳐 줄 문장이 있는 문단만, news_material.paragraphs 가 그렇게 짠다)."""
    out = []
    for i, (head, body) in enumerate(NM.paragraphs(m)):
        icon = dk.soft_icon("calendar" if i else MAT_ICON.get(m.get("kind"), "bars"), 30)
        out.append(COL_HEAD.format(icon=icon, text=mv(dk.esc(head))) + COL_P + mv(dk.esc(body)) + "</p>")
    return f'<div data-material="{dk.esc(m.get("kind") or "")}">' + "".join(out) + "</div>" if out else ""


KIND_LINE = {"수주": "A3", "증자": "A9-1"}   # 기사 창 공시로 찾은 재료 → 재료 지도 줄(material_map.KR_RULES 와 같음)
LINE_SKIP = {"", "재료 아님", "여럿", "모름", "C①"}   # 같은 일 열쇠로 쓰지 않는 수집기 줄 값


def thread_key(market, post=None):
    """같은 일 판정 열쇠 = (기사 첫 한국 종목, 재료 지도 줄 번호). 줄 = 기사 창 안 공시로 찾은 재료(수주 A3 · 증자 A9-1)가 먼저,
    없으면 수집기가 그 사건에 붙인 줄(post `map_line`). 종목이나 줄을 못 정하면 ("", "") — 이어 쓰지 않는다."""
    main = next((x for x in market.get("stocks") or [] if x.get("why") == "기사" and x.get("mk") == "kr"), None)
    kind = KIND_LINE.get((market.get("material") or {}).get("kind") or "", "")
    if not kind:
        line = str((post or {}).get("map_line") or "")
        kind = "" if line in LINE_SKIP else line
    return (main["ticker"], kind) if main and kind else ("", "")


def thread_by(market):
    """열쇠의 줄을 어디서 정했나 — `공시`(기사 창 공시) · `뉴스`(수집기 사건 줄). 뉴스 줄이면 사건 이름 낱말이 겹쳐야 같은 일."""
    return "공시" if KIND_LINE.get((market.get("material") or {}).get("kind") or "") else "뉴스"


EVENT_STOP = set("공개 발표 추진 결정 체결 계약 확정 검토 출시 개최 선정 진행 계획 예정 관련 논란 인상 인하 확대 축소 강화 투자 협약 협력 "
                 "규모 상승 하락 급등 급락 주가 전망 기록 돌파 달성 신규 사업 제품 시장 국내 해외 글로벌 미국 중국 한국 일본 정부 회사 기업 "
                 "그룹 계열사 수주 공급 증자 유상증자 발행 매각 인수 합병 지분 실적 영업이익 매출 분기 올해 내년 대규모 조원 억원 개최 참여 "
                 "시작 종료 완료 중단 재개 가동 착공 준공 승인 허가 신청 제기 소송 조사 의혹 경고 우려 기대 가능성 효과 영향 이후 위해".split())


def event_words(post, market):
    """사건 이름에서 종목 이름 · 흔한 동작 낱말(EVENT_STOP)을 뺀 낱말(두 글자 넘는 것) — 같은 줄 번호의 다른 일을 가르는 데 쓴다."""
    names = {str(x.get("name") or "") for x in market.get("stocks") or []}
    return sorted({w for w in re.findall(r"[0-9A-Za-z가-힣]+", str(post.get("event") or ""))
                   if len(w) >= 2 and w not in names and w not in EVENT_STOP})


def our_lead(market):
    """맨 위 요약 상자에 덧붙이는 우리 내용(다른 기사에 없는 것) — 재료 문단 · 주가 문단 소제목 문장. 없으면 ""."""
    heads = [h for h, _ in NM.paragraphs(market.get("material"))][:1]
    t = market.get("trail")
    if t and t.get("main") and t["main"][1]:
        heads.append(trail_texts(t)[0])
    return " ".join(re.sub(r"==(.+?)==", r"\1", h) for h in heads)


def market_section(market, lists, ink):
    idx, us_idx = market.get("indices") or [], market.get("us_indices") or []
    if not idx and not us_idx:
        return ""
    stocks = market.get("stocks") or []
    if RELATED_FILTER:   # 종목 기사 = 지수 카드 없이 · 시장 전체 기사 = 지수 카드만 · 둘 다 아니면 칸 없음
        if not stocks and not market.get("market_wide"):
            return ""
        inner = _idx_card(idx + us_idx) if market.get("market_wide") else ""
    else:
        inner = _idx_card(idx + us_idx)   # 비교 기준 지수 — 미국 두 칸은 미국 종목이 있을 때만
    secs = {(s.get("mk", "kr"), s["name"]): s for s in market.get("sectors") or []} if RELATED_FILTER else {}
    both = len({x.get("mk") for x in stocks}) > 1   # 한국 · 미국 종목이 같이 나오면 업종 줄 작은 글씨에 시장 이름(`같은 업종 다른 미국 종목`)
    if stocks:
        rows = []
        for i, x in enumerate(stocks):
            line = _cmp_line(x)   # 비교 줄 = 이름 바로 아래(왼쪽 칸 안), 이름과 간격 6 고정
            sec = secs.get((x.get("mk"), (lists.get(x["ticker"]) or {}).get("s"))) if x.get("why") == "기사" else None
            if sec and line:   # 업종 비교를 코스피 비교 바로 아래 줄로
                line = line[:1] + [SR.cmp_bits(x["chg_pct"], f'{sec["name"]} 업종', sec["chg_pct"])[0]] + line[1:]
            # 가격 = 등락률과 같은 기준일 종가(목록의 p 는 발행 시각 값이라 장중 값이 `종가 기준` 줄에 섞였다). 없으면 가격 없이
            r = SR.stock_row(x, dict(lists.get(x["ticker"]) or {}, p=x.get("close")), "am" if x.get("mk") == "us" else "pm", i in (0, STOCKS_SHOWN), inline_sub=True, small=True,
                             below="<br>".join(dk.esc(y) for y in line) if line else "")   # 미국 = 달러 · 티커 · 업종
            rows.append(r)
        if secs:   # 업종 줄 = 그 업종 기사 종목 바로 아래. 펼친 종목(STOCKS_SHOWN) 안이면 펼친 칸에(접히지 않음), 셋째 종목부터면 접힌 칸 그 종목 아래
            def _pos(s_):   # 펼친 종목 안에 그 업종 기사 종목이 있으면 그 안 마지막 종목 아래, 없으면 마지막 종목 아래
                hit = [i for i, x in enumerate(stocks) if x["ticker"] in s_["tickers"] and x.get("why") == "기사"]
                return max([i for i in hit if i < STOCKS_SHOWN] or hit) + 1
            pos = {id(s_): _pos(s_) for s_ in secs.values()}
            top = [s_ for s_ in secs.values() if pos[id(s_)] <= STOCKS_SHOWN]
            for s_ in sorted(secs.values(), key=lambda z: -pos[id(z)]):   # 뒤에서부터 끼워 앞 자리가 밀리지 않게
                rows.insert(pos[id(s_)], sector_row(s_, False, both))
            shown_n = min(len(stocks), STOCKS_SHOWN) + len(top)
        else:
            shown_n = STOCKS_SHOWN
        if len(rows) > shown_n:   # 전부 싣고 접기 — 버튼은 카드 안 맨 아래 줄(dk.fold_card, `관련 종목 n개 더 보기 ⌄`)
            more = sum(1 for r in rows[shown_n:] if "data-sector-row" not in r)
            inner += dk.fold_card("".join(rows[:shown_n]), "".join(rows[shown_n:]), f"관련 종목 {more}개 더 보기", box=WHITE_BOX)
        else:
            inner += SR.white_card("".join(rows))
    # 기준일 = 제목 줄 오른쪽 작은 회색 — 아침 글은 전 거래일, 장 마감 뒤 발행기(publish_news refresh)가 그날 값으로 고친다
    b, ub = market.get("basis") or "", market.get("us_basis") or ""
    if b and ub:
        note = f"한국 {_md(b)} · 미국 {_md(_close_kst(ub))} 아침 종가 기준"
    elif b:
        note = f"{_md(b)} 종가 기준"
    elif ub:
        note = f"미국 {_md(_close_kst(ub))} 아침 종가 기준"
    else:
        note = ""
    aside = (f'<span data-basis="{dk.esc(b)}" style="margin-left:auto;font-size:13px;line-height:19px;font-weight:400;color:#6B7280;white-space:nowrap;">'
             f'{dk.esc(note)}</span>') if note else ""
    name = "관련 정보" if stocks else "같은 날 지수"   # 관련 종목 → 관련 정보
    sec = dk.section(name, inner, line=False, aside=aside).replace(name, f'<span style="font-size:{SEC_TITLE}px;line-height:{dk.LH_CARD};font-weight:700;">{name}</span>', 1)   # dk.h2 가 제목을 이스케이프 — span 을 넘기면 태그가 글자로 보였다. 이름만 넘기고 첫 자리(제목)에 끼움
    # 제목 글자 = 기본 #111(보라로 물들이지 않음) · 아이콘 네모 = 회색
    sec = SR.iconed(sec, dk.solid_icon("bars", REL_ICON, size=SEC_ICON)).replace(f"margin:{SR.H2_TOP}px 0 11px;", f"margin:{SR.BIG_TOP}px 0 11px;", 1)
    sec = sec.replace("align-self:center;margin-right:1px;", "align-self:center;margin-right:-2px;", 1)   # 아이콘 ~ 관련 정보 글자 11 → 8 — 뉴스 글만
    sec = sec.replace('word-break:keep-all;">', 'word-break:keep-all !important;">')   # 종목 아래 작은 줄 = 단어로 줄바꿈(테마 규칙보다 앞서게)
    return sec.replace("font-size:22px;font-weight:700;line-height:28px;", f"font-size:{SEC_TITLE}px;font-weight:700;line-height:{dk.LH_CARD};", 1)   # 제목 = 지수 칸 이름(코스피) 크기


ISSUE_PAT = {"IRAN": r"이란|호르무즈", "TARIFF": r"관세(?!청)|무역 ?전쟁", "EXPORT": r"수출 ?통제|거래 제한 명단",
             "NVDA_CEO": r"젠슨 ?황|엔비디아 (CEO|최고경영자)"}   # Hot Issue 열쇠(이슈 페이지 mock_issue_watch.ISSUES pat 의 한국어 쪽)
MARKET_CATS = {"MARKET_STRUCTURE", "RATES_FED", "FX_GLOBAL", "INFLATION", "GROWTH_JOBS", "FISCAL_POLITICS", "CREDIT_BANKS", "TARIFF_TRADE", "GEOPOLITICS"}   # 시장 전체 사건 → 한국 증시 전망


def follow_links(post, market, lists, issues=(), forecasts=()):
    """함께 보는 페이지에 싣는 연결 — 기사에 이어지는 우리 서비스 전부, 맞는 것만(빈 칸 금지). 링크는 발행 때 박는다(방문자 요청 0).
    종목 페이지(기사에 나온 종목) · Hot Issue(낱말) · 증시 전망(기사 종목 이름이 걸린 전망, 시장 전체 사건이면 한국 전망) · 테마(종목 모아보기) · 지난 기사."""
    text = _text(post)
    out = []
    shown = bool(market.get("stocks")) if RELATED_FILTER else bool(market.get("indices") or market.get("us_indices"))   # 관련 정보 칸이 그려지면 종목 줄을 누르면 종목 페이지 — 여기 또 싣지 않는다
    for x in ([] if shown else market.get("stocks") or []):
        r = lists.get(x["ticker"]) or {}
        if x.get("why") == "기사" and r.get("u"):
            out.append((f'{x["name"]} 종목 페이지', BLOG.rstrip("/") + r["u"]))
    for it in issues:
        pat = ISSUE_PAT.get(it.get("id"))
        if pat and re.search(pat, text, re.I):
            out.append((f'Hot Issue · {it.get("q") or it.get("name")}', BLOG.rstrip("/") + it["url"] if it["url"].startswith("/") else it["url"]))
    names = [x["name"] for x in market.get("stocks") or [] if x.get("why") == "기사"]
    for f in forecasts:
        hit = any(n and n in (f.get("event") or "") + (f.get("title") or "") for n in names)
        if hit or (post.get("cat") in MARKET_CATS and f.get("market") == "kr" and "종목" not in " ".join(f.get("tags") or [])):
            out.append((f'증시 전망 · {f["title"]}', f["url"]))
    if post.get("cat") in MARKET_CATS:
        out.append(("증시 전망 · 지금 지켜보는 전망 전부", f"{BLOG}p/forecast-list.html"))
    for th in dict.fromkeys(x["why"] for x in market.get("stocks") or [] if x.get("why") not in (None, "기사")):
        out.append((f"테마 · {th} 종목 모아보기", f"{BLOG}p/stock-lists.html"))
    seen, uniq = set(), []
    for t, u in out:
        if u not in seen or t.startswith("테마"):
            seen.add(u)
            uniq.append((t, u))
    return uniq


def titles(post):
    """(제목 줄, 저장 제목) — 테마가 저장 제목의 ` : ` 앞만 제목 줄에 보여 준다(시황 해설과 같은 장치, 본문에 [data-headline] 이 있을 때)."""
    return NAME, f"{NAME} : {post['title'].strip()}"


def render(post, market, lists=None, issues=(), forecasts=(), photo_html=""):
    """lists = 한국 · 미국 목록을 합친 {티커: 행(mk = kr | us)}. → (저장 제목, 본문 HTML, meta). summary 가 비면 본문 첫 문장(요청 12절 대체 규칙). 종목이 안 맞으면 지수만."""
    lists = lists or {}
    post = FN.clean_obj(post)   # 누구나 아는 인물은 이름 + 짧은 직함 — 직함 앞 나라 · 회사 이름 뺌
    th = SR.MOOD_THEME["flat"]   # 글 전체 = 보라 테마 하나 — 기사 방향으로 색을 바꾸지 않는다(방향은 라벨이 말한다)
    ink = th["ink"]
    col = {"tickers": [x["ticker"] for x in market.get("stocks") or [] if x.get("why") == "기사"]}
    link = SR.Linker(col, {"close": {"movers": [{"name": lists[c]["n"], "ticker": c} for c in col["tickers"]]}}, ink)

    def prose(text, strong=True):
        return SR.who(SR.emph(link(SR.directional(dk.tint(dk.esc(dk.formal(text or ""))))), strong, ink))

    _, stored = titles(post)
    y, m, d = post["date"].split("-")
    style = COL_PAGE + '<style>body:has([data-headline]) .pr-sticky{border-bottom:0;margin-bottom:0;}</style>'
    body = [f'<p data-title-basis="1" data-news-post="{dk.esc(post.get("slug") or "")}" data-news-date="{dk.esc(post["date"])}" data-news-stocks="{dk.esc(",".join(x["ticker"] for x in market.get("stocks") or [] if x.get("mk") == "kr"))}" data-post-id="{dk.esc(post.get("id") or "")}" data-news-cat="{dk.esc(post.get("cat") or "")}" data-news-mk="{dk.esc("us" if post.get("market") == "us" else "kr")}" data-news-dir="{dk.esc(post.get("direction") or "")}" data-news-main="{dk.esc(thread_key(market, post)[0])}" data-news-kind="{dk.esc(thread_key(market, post)[1])}" data-news-by="{dk.esc(thread_by(market))}" data-news-event="{dk.esc(" ".join(event_words(post, market)))}" data-news-ev="{dk.esc(thread_day(post))}" data-news-also="{dk.esc(",".join(post.get("_also") or []))}" data-news-thread="{dk.esc(str(post.get("thread") or ""))}" data-news-ops="{dk.esc(",".join(o["key"] for o in market.get("opinions") or []))}" style="margin:0 0 14px;font-size:13px;line-height:19px;color:#6B7280;">{int(m)}.{d} 기사</p>']
    body.append(f'<h2 data-headline="1" style="margin:0 0 18px;padding:25px 0 0 {dk.ALIGN_PX}px;font-size:26px;line-height:38px;font-weight:700;color:#111;word-break:keep-all !important;">'
                f'<span style="display:block;font-size:26px;line-height:36px;font-weight:800;font-family:{COL_FONT};word-break:keep-all !important;">{money_title(SR.emph(dk.esc(post["title"]), False))}</span></h2>')   # 제목 = 칼럼 제목(26 · 36 · 800 · 글꼴), 단어로 줄바꿈 · 금액 한 덩어리   # 폰 테마가 h2 에 20/26 !important — 크기는 안쪽 span 이 갖는다
    # 제목 아래 라벨(분야 `기업 사건` · 방향 `긍정적`) 뺌. 제목 아래 = 18 로 요약 상자와 띄움
    if photo_html:   # 자료 사진(운영지침 4-6) — 제목 바로 아래 · 요약 상자와 8 (news_images/photo_pick.figure)
        body.append(photo_html)
    own = (post.get("summary") or "").strip()
    summary = own or _first_sentence(post.get("body"))
    shown, cut = fresh_paras(summary, post.get("body"), derived=not own)   # 요약 상자 · 앞 문단과 같은 말만 하는 문단은 그리지 않는다
    if cut:
        print(f"[되풀이 문단 뺌] {post.get('slug')}: {len(cut)}문단")
    ours = our_lead(market)   # 요약 상자에 우리 내용도(매출 대비 · 몇 번째 · 주가 — 다른 기사에 없는 것)
    if ours:
        summary = f"{summary} {ours}"
    body.append(f'<div style="background:{th["card"]};border-radius:10px;padding:{23 - dk.VP}px 19px;margin:0 0 26px;">'
                f'<p data-seo-lead="1" data-lead="1" style="margin:0;{SR.BODY_WRAP}font-weight:700;color:#111;">{prose(SR.emph(summary, False), False)}</p></div>')
    for p in shown:
        h = HEAD.match(p)
        if h:   # 작은 제목(80절 R117) = 시황 해설 소제목과 같은 공용 부품 + 회색 원 아이콘(sub_head)
            body.append(sub_head(h.group(1).strip()))
        else:
            body.append(SR.para(prose(p)))
    trail = timeline_card(market.get("material")) + material_section(market.get("material")) + trail_section(market.get("trail"))   # Timeline(두 날 넘게) → 재료 문단 → 주가 문단
    body.append("<!--nf-trail-->" if trail else "")   # fix_colons 뒤에 끼운다 — 이미 ▲ · ▼ · 색을 붙인 문단에 공용 꾸밈이 한 번 더 붙지 않게
    body.append(market_section(market, lists, th["solid"]))
    rel = follow_links(post, market, lists, issues, forecasts)   # 이어서 보기 칸을 따로 두지 않고 함께 보는 페이지에 합친다
    rel += [("한국 증시 리포트", KR_REPORT), (f"지난 {LABEL}", f"{BLOG}search/label/{LABEL_Q}")]
    body.append(f'<div data-related="1" data-related-all="1" style="margin-top:49px;">{dk.related_title("함께 보는 페이지")}{dk.related_rows(rel)}</div>')   # 이 글만 3줄 상한 없이(테마도 data-related-all 은 안 자름) — 연결되는 서비스 전부
    html = dk.WRAP_OPEN + dk.fix_colons("".join(body)).replace("<!--nf-trail-->", trail, 1) + style + dk.WRAP_CLOSE   # 페이지 규칙(style · script) = 글 맨 끝 — 피드 요약(글 앞 400자)이 코드가 아닌 기사 글로 시작하게
    return stored, html, {"labels": [LABEL], "slug": post.get("slug"), "basis": market.get("basis"), "linked": sorted(link.seen)}


# ── 한국 기사 제목 묶음 (요청 10 · 11절 headlines) — 미국 뉴스와 같은 묶음 꼴 ──
def _hm(iso):
    return f"{int(iso[5:7])}.{iso[8:10]} {iso[11:16]}" if iso and len(iso) >= 16 else ""


def _title_key(t):
    return re.sub(r"[^가-힣A-Za-z0-9]", "", re.sub(r"\[[^\]]*\]|\([^)]*\)", "", str(t or "")))


def headline_bundles(docs, day):
    """headlines 문서들(그날 실행 여럿) → 묶음 목록. url 로 겹친 것을 빼고(가벼운 회차 · 16:30 회차 겹침, Q12), 같은 event 끼리 한 줄 묶음(10줄 넘으면 나눔).
    한 줄뿐인 사건은 기사 한 줄(원문 링크). 최근 시각부터. 버리는 것 없음 — 화면은 5개 + 더 보기."""
    import difflib
    seen, ev, titles = set(), {}, []
    for doc in docs:
        for it in sorted(doc.get("items") or [], key=lambda x: str(x.get("publishedAt") or x.get("foundAt") or "")):
            u = it.get("url")
            at = it.get("publishedAt") or it.get("foundAt") or ""
            if not u or u in seen or not at.startswith(day):
                continue
            seen.add(u)
            # 같은 제목은 하나만 — 괄호 머리말 · 띄어쓰기 · 문장부호를 빼고 85% 이상 같으면 먼저 나온 것만.
            # 수집기 sourceCount 의 `제목 85% 이상 같은 기사는 한 곳`(요청 16절)과 같은 기준. 주소만 다른 같은 기사(YTN 두 번)가 두 줄로 나오던 것
            t = _title_key(it.get("title"))
            if t and any(t == x or difflib.SequenceMatcher(None, t, x).ratio() >= 0.85 for x in titles):
                continue
            titles.append(t)
            ev.setdefault(it.get("event") or it.get("title"), []).append(dict(it, at=at))
    out = []
    for name, rows in ev.items():
        rows.sort(key=lambda r: r["at"])
        sizes = dk.bundle_sizes(len(rows)) or [1]
        i = 0
        for n in sizes:
            part, i = rows[i:i + n], i + n
            out.append({"event": name, "rows": part, "at": max(r["at"] for r in part), "cat": part[0].get("cat")})
    out.sort(key=lambda b: b["at"], reverse=True)
    return out


def headline_item(b, k):
    rows = b["rows"]
    outlets = list(dict.fromkeys(r.get("outlet") for r in rows if r.get("outlet")))
    src = (outlets[0] + (f" 외 {len(outlets) - 1}곳" if len(outlets) > 1 else "")) if outlets else ""
    labels = dk.pill(dk.ISSUE_KO.get(b.get("cat"), "그 밖"), "area") if b.get("cat") else ""
    head = dk.esc(rows[0]["title"])
    if len(rows) == 1:
        return dk.news_item(head, rows[0]["url"], "", (), labels, [_hm(b["at"]), src], ' data-trhelp="skip"')
    inner = dk.news_item(head, None, rows[1]["title"], (), labels, [_hm(b["at"]), src])
    pid = dk.news_pop_id("kh", f'{b["event"]}:{k}')
    return dk.news_pop_wrap(inner, pid) + dk.bundle_pop_body(pid, rows[0]["title"], [{"line": r["title"], "source": r.get("outlet"), "url": r["url"]} for r in rows])


def headlines_section(docs, day, title="한국 주요 뉴스"):
    bs = headline_bundles(docs, day)
    if not bs:
        return dk.section(title, dk.muted("오늘은 아직 들어온 한국 기사가 없습니다."))
    return dk.section(title, dk.more_list([headline_item(b, k) for k, b in enumerate(bs)], noun="뉴스"))


# ── 사건별 사실 층 ──
# 같은 날 facts 문서 중 가장 늦은 실행의 문서(part 여럿)만 쓴다. 싣는 규칙 = fact_rule(수집기 `eligible` — 1급 한 곳 · 그 밖 두 곳 이상,
# 칸이 없는 옛 문서는 사건 · 사실 모두 2곳 이상. R22 — 수집기 ca7a6b8 전 자료는 사실마다 1이라 사건 기준만 쓴다: fact_min=1).
# 비교 대상(헌법 제1조) = 보도한 곳 수. 발언은 verified · 익명 아님만 인용. 같은 event 제목 묶음은 팝업 `원문 보기` 로.
FACTS_MIN_SOURCES = FR.MIN_SOURCES


def fact_events(fact_docs, min_sources=FACTS_MIN_SOURCES):
    seen, out = set(), []
    last = max((str(d.get("run")) for d in fact_docs), key=lambda r: max(str(d.get("createdAt") or "") for d in fact_docs if str(d.get("run")) == r), default=None)
    for doc in [d for d in fact_docs if str(d.get("run")) == last]:   # 그날 가장 늦은 실행만 — ⑤ 는 지난 36시간을 다시 묶어 앞 실행을 다 담는다(사건 이름이 실행마다 달라 합치면 겹침)
        for e in doc.get("events") or []:
            if e.get("event") in seen or not FR.event_ok(e, min_sources):
                continue
            seen.add(e.get("event"))
            out.append(dict(e, at=str(doc.get("createdAt") or "")))
    out.sort(key=lambda e: e["at"], reverse=True)
    out.sort(key=lambda e: -(e.get("sourceCount") or 0))   # 많이 보도된 순, 같으면 늦은 실행 먼저
    return out


def fact_parts(f):
    """사실 한 줄 = (글, 출처). 글 = what + 확인된 발언(따옴표), 출처 = 말한 사람 직함 · 자리 · 출처 기관(정부 발표 · 공시 …).
    출처는 괄호로 붙이지 않고 팝업이 작은 회색 `- 출처` 로 그린다. kr_facts_store.fact_parts 와 같은 규칙."""
    line = (f.get("what") or "").strip()
    by = []
    q = f.get("quote") or {}
    if q.get("verified") and not q.get("anonymous") and q.get("text"):
        line += f' "{q["text"]}"'
        who = " ".join(x for x in (q.get("speaker"), q.get("title")) if x)
        if who:
            by.append(who + (f", {q['venue']}" if q.get("venue") else ""))
    src = (f.get("origin") or "").strip()
    if src and src not in line and not any(src in b for b in by):
        by.append(src)
    return FN.plain(line), FN.plain(" · ".join(by))


def fact_item(e, k, rows_by_event, fact_min=FACTS_MIN_SOURCES):
    facts = [f for f in e.get("facts") or [] if FR.fact_ok(f, fact_min)]
    if not facts:
        return ""
    d = DIR_KIND.get(e.get("direction"), "neutral")
    labels = dk.pill(dk.ISSUE_KO.get(e.get("cat"), "그 밖"), "area") + dk.pill(dk.DIR_KO.get(d), d)
    meta = [f'보도 {e.get("sourceCount")}곳']   # `사실 n개` 는 뺌
    inner = dk.news_item(dk.esc(FN.plain(e["event"])), None, FN.plain(facts[0]["what"]), (), labels, meta)
    pid = dk.news_pop_id("kf", f'{e["event"]}:{k}')
    rows = [{"line": FN.plain(e["event"])}] + [dict(zip(("line", "by"), fact_parts(f))) for f in facts]
    # `원문 보기` 는 달지 않는다 — 사건 이름이 맞는 기사만 이어져 9곳 보도에 1곳만 출처처럼 보였다. 근거 = `보도 n곳` · 줄 끝 발표 주체(- 정부 발표)
    body = dk.bundle_pop_body(pid, e["event"], [r for r in rows if r.get("line") or r.get("url")])
    return dk.news_pop_wrap(inner, pid) + body


def facts_section(fact_docs, head_docs, day, title="한국 주요 뉴스", fact_min=FACTS_MIN_SOURCES, tab=None):
    """위 = 사실로 정리된 사건(fact_rule 을 넘은 것, 많이 보도된 순) · 아래 = 그 밖의 기사 제목 묶음(사실 층에 들어간 사건 제목은 원문 보기로 옮겨 빼고).
    둘 다 전부 싣고 5개 + 더 보기."""
    evs = fact_events(fact_docs)
    by_ev = {}
    for b in headline_bundles(head_docs, day):
        by_ev.setdefault(b["event"], []).extend(b["rows"])
    items = [x for x in (fact_item(e, k, by_ev, fact_min) for k, e in enumerate(evs)) if x]
    used = {e["event"] for e in evs}
    rest = [b for b in headline_bundles(head_docs, day) if b["event"] not in used]
    top = dk.section(title, dk.more_list(items, noun="사건") if items else dk.muted("오늘은 아직 사실로 정리된 사건이 없습니다."), tab=tab)
    low = dk.section("그 밖의 기사", dk.more_list([headline_item(b, k) for k, b in enumerate(rest)], noun="뉴스"), tab=tab) if rest else ""
    return top + low
