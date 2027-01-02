"""재료 장부 읽기 — 대상(종목) · 날짜로 우리 기록에서 재료 줄을 꺼낸다. 읽기만 · AI 0 · 새 수집 0.

    python experiments/cause_ledger.py NVDA 2026-12-16 2026-12-24     # 종목
    python experiments/cause_ledger.py SMH 2026-12-16 2026-12-24      # 업종(분류표의 업종 · 세부 업종 코드)
    python experiments/cause_ledger.py us 2026-12-16 2026-12-24       # 미국 시장
    python experiments/cause_ledger.py us 2026-12-16 2026-12-24 --check   # 줄 꼴 약속 검사(row_shape · row_check)

읽는 기록(상태 저장소 브랜치, state_git 으로 체크아웃 없이):
  판정   cause-records  records/cause/us            — 가격 원인 판정 기록부 줄(판정 · 원인 · 재료 방향 · 떨어진 후보)
  공시   quick-records  records/disclosures/us      — 접수 줄 + 원문 읽기(disclosure_docs) · 자유 문장(free_text) · 사슬(chains)을 접수 번호로 이음
  증권사 nvda-state     radar/records/broker        — 등급 · 목표가 변경
  발언   radar-state    people-radar records/issues — 인물 발언(종목이 붙은 것)
  뉴스   kr-facts       kr/raw/headlines            — 수집기 기사 제목(모든 회차) 가운데 그 종목에 방향이 붙은 것 · 같은 일은 한 줄
  방송   media-state    media-daily records/issues  — 방송 주제 가운데 그 종목이 붙은 것 · 같은 주제는 한 줄
줄 꼴 = {kind, sym, at(UTC), day(그 재료를 받는 거래일), text, dir(▲ · ▼ · None), how, id, …}.
day = 뉴욕 정규장 마감(16:00) 뒤 · 휴장일에 나온 것은 다음 거래일.
방향 · 재료 지도 줄은 대응표(material_map)가 붙인다 — 여기서 새로 정하지 않는다. 독자 문장은 만들지 않는다(text = 기록의 제목 그대로 · 뉴스는 수집기가 붙인 일 이름 · 방송은 우리 분류의 주제 이름).
뉴스 · 방송은 고르지 않고 전부 낸다 — 보도한 곳 수(outlets · channels)는 사실로만 붙이고 그것으로 빼지 않는다.
"""
import datetime as dt
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import market_calendar as mc  # noqa: E402
import material_map as mm  # noqa: E402
import state_git  # noqa: E402

ET = ZoneInfo("America/New_York")
KST = ZoneInfo("Asia/Seoul")
KR_RECORDS = "state/kr-state:experiments/kr-stocks/data/records/"
KR_FILINGS = "state/quick-records:records/{name}/kr/{ym}.jsonl"
CAUSE = "state/cause-records:records/cause/us/{ym}.jsonl"
QUICK = "state/quick-records:records/{name}/us/{ym}.jsonl"
BROKER = "state/nvda-state:experiments/nvda-report/output/state/radar/records/broker/{ym}.jsonl"
PEOPLE = "state/radar-state:experiments/people-radar/output/state/records/issues/{y}.jsonl"
MEDIA = "state/media-state:experiments/media-daily/output/state/records/issues/{y}.jsonl"
HEADLINES = ("state/kr-facts", "kr/raw/headlines")
RADAR = "state/nvda-state:experiments/nvda-report/output/state/radar/records/"
VALUES = "state/report-state:experiments/daily-report/output/state/records/values/daily/{ym}.jsonl"
US_NEWS = ("state/news-records", "records/{kind}/{y}")
KR_BROKER = "state/broker-reports:claims/{ym}.jsonl"
DIR = {"positive": "▲", "negative": "▼", "neutral": None, "up": "▲", "down": "▼", "bullish": "▲", "bearish": "▼"}
_HL = {}   # {저장소: 기사 제목 목록} — 회차 파일이 백 개가 넘어 한 실행에 한 번만 읽는다


def months(d0, d1):
    """d0 ~ d1 에 걸친 `2026-12` 꼴 달 목록 — 접수는 앞날 저녁일 수 있어 d0 앞 7일부터."""
    a = dt.date.fromisoformat(d0) - dt.timedelta(days=7)
    b, out = dt.date.fromisoformat(d1), []
    while (a.year, a.month) <= (b.year, b.month):
        out.append(f"{a.year}-{a.month:02d}")
        a = dt.date(a.year + (a.month == 12), a.month % 12 + 1, 1)
    return out


def market_of(key):   # 공용과 다른 일: 장부의 대상 열쇠(`kr` · `KR:업종 코드` · 종목)의 시장 — 공용은 시세 심볼만 보고 환율 · 선물은 None 을 준다
    """대상 열쇠 → 시장. `kr` · `KR:업종 코드` · `005930.KS` 꼴이면 한국, 그 밖은 미국."""
    return "kr" if key == "kr" or key.startswith("KR:") or key.endswith((".KS", ".KQ")) else "us"


def trade_day(at, market="us"):
    """나온 때(UTC ISO 또는 날짜만) → 그 재료를 받는 거래일. 정규장 마감 뒤 · 휴장일이면 다음 거래일. 날짜만이면 그날(휴장이면 다음 거래일)."""
    if not at:
        return None
    if len(at) <= 10:
        return mc.on_or_after(market, at[:10])
    tz = ET if market == "us" else KST
    t = dt.datetime.fromisoformat(at.replace("Z", "+00:00"))
    t = (t if t.tzinfo else t.replace(tzinfo=tz)).astimezone(tz)
    d = t.date().isoformat()
    ses = mc.session(market, d)
    if ses is None:
        return mc.on_or_after(market, d)
    return d if t < ses.close.astimezone(tz) else mc.add_sessions(market, d, 1)


def _utc(at):
    """나온 때를 UTC 로 맞춘 글 — 기록마다 시간대 표기가 달라(UTC `Z` · 한국 `+09:00` · 날짜만) 그대로는 차례를 못 견준다."""
    if not at or len(at) <= 10:
        return at or ""
    t = dt.datetime.fromisoformat(at.replace("Z", "+00:00"))
    return (t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def _rows(tpl, d0, d1, root=None, **kw):
    out = []
    for ym in months(d0, d1):
        out += state_git.jsonl(tpl.format(ym=ym, **kw), root)
    return out


def verdicts(sym, d0, d1, root=None):
    """판정 기록부의 그 대상 판정 줄 — 뒤에 덧붙은 줄(late)도 같이."""
    out = []
    for r in _rows(CAUSE, d0, d1, root):
        if r.get("type") != "verdict" or r.get("sym") != sym or not (d0 <= r["day"] <= d1):
            continue
        out.append({"kind": "판정", "sym": sym, "at": None, "day": r["day"], "text": f"{r.get('verdict')}" + (f" · {r['cause']}" if r.get("cause") else ""),
                    "dir": (r.get("mat") or {}).get("dir"), "how": (r.get("mat") or {}).get("how"), "id": f"cause/{r['day']}/{sym}",
                    "verdict": r.get("verdict"), "cause": r.get("cause"), "move": r.get("move"), "agree": r.get("agree"),
                    "dropped": r.get("dropped") or [], "side": r.get("side") or [], "late": r.get("late")})
    return out


def disclosures(sym, d0, d1, root=None):
    """공시 줄 — 접수 번호로 원문 읽기 · 자유 문장 · 사슬을 붙인다. 방향은 원문(항목) → 자유 문장 → 대응표(서식 · 우리 방향) 차례로 있는 것."""
    docs = {r["id"]: r for r in _rows(QUICK, d0, d1, root, name="disclosure_docs")}
    free = {r["id"]: r for r in _rows(QUICK, d0, d1, root, name="free_text")}
    chain = {}
    for r in _rows(QUICK, d0, d1, root, name="chains"):
        chain.setdefault(r["id"], []).append(r)
    out = []
    for r in _rows(QUICK, d0, d1, root, name="disclosures"):
        if r.get("sym") != sym:
            continue
        day = trade_day(r.get("at") or r["date"])
        if not (d0 <= day <= d1):
            continue
        lab = mm.disclosure_label(r)
        dirs = [{"item": it, "dir": dr, "how": how} for it, dr, how in lab["dirs"]]
        for it, v in ((docs.get(r["id"]) or {}).get("items") or {}).items():
            dirs = [x for x in dirs if x["item"] != it] + [{"item": it, "dir": v.get("dir"), "how": v.get("how") or v.get("kind"), "by": "원문", "doc": v}]
        f = free.get(r["id"])
        if f and f.get("line") not in (None, "other"):
            dirs.append({"item": "자유 문장", "dir": f.get("dir"), "how": f.get("why"), "by": f.get("by"), "line": f.get("line")})
        got = [x["dir"] for x in dirs if x["dir"]]
        out.append({"kind": "공시", "sym": sym, "at": r.get("at"), "day": day, "text": r["title"], "dir": got[0] if len(set(got)) == 1 else ("갈림" if got else None),
                    "how": " / ".join(str(x["how"]) for x in dirs if x.get("how")), "id": r["id"], "form": r.get("form"), "lines": list(lab["lines"] or ()),
                    "dirs": dirs, "chain": [{k: c.get(k) for k in ("chain", "cid", "stage", "link", "prev", "key")} for c in chain.get(r["id"], [])]})
    return out


def brokers(sym, d0, d1, root=None):
    """증권사 등급 · 목표가 변경 줄 — 방향은 목표가 · 등급이 올랐나 내렸나(기록의 낱말 그대로)."""
    out = []
    for r in _rows(BROKER, d0, d1, root):
        if r.get("sym") != sym:
            continue
        day = trade_day(r.get("at") or r["date"])
        if not (d0 <= day <= d1):
            continue
        pa, act = r.get("pt_action") or "", r.get("action") or ""
        dr = "▲" if pa == "Raises" or act == "up" else "▼" if pa == "Lowers" or act == "down" else None
        out.append({"kind": "증권사", "sym": sym, "at": r.get("at"), "day": day, "dir": dr, "how": f"{act} · {pa}".strip(" ·"), "id": r["id"],
                    "text": f"{r.get('firm')} · {r.get('from') or ''} → {r.get('to') or ''} · 목표가 {r.get('pt_prior')} → {r.get('pt')}",
                    "firm": r.get("firm"), "pt": r.get("pt"), "pt_prior": r.get("pt_prior"), "to": r.get("to"), "grade_from": r.get("from")})   # 앞 투자의견 — `from` 은 layered 가 가져온 대상을 적는 칸이라 쓰지 않는다
    return out


def people(sym, d0, d1, root=None):
    """인물 발언 기록 가운데 그 대상의 줄 — 종목 = 종목 칸에 있음 · 업종 = 업종 칸에 그 업종 · 시장(미국) = 종목도 업종도 붙지 않은 줄.
    나온 때 = 기사가 나온 시각(published), 없으면 기록 날짜. n_sym = 그 글에 붙은 종목 수. mline = 말한 사람으로 붙인 지도 줄(material_map.people_line)."""
    tg = target(sym)
    hit = {"종목": lambda r: sym in (r.get("symbols") or []),
           "업종": lambda r: any(x in (r.get("sectors") or []) for x in PEOPLE_SECTOR.get(sym, ())),
           "시장": lambda r: tg["key"] == "us" and not r.get("symbols") and not [x for x in r.get("sectors") or [] if x != "Broad Market"]}[tg["kind"]]
    out = []
    for y in sorted({d0[:4], d1[:4]}):
        for r in state_git.jsonl(PEOPLE.format(y=y), root):
            if not r.get("date") or not hit(r):
                continue
            at = r.get("published") or r["date"]
            day = trade_day(at)
            if d0 <= day <= d1:
                out.append({"kind": "발언", "sym": sym, "at": at, "day": day, "text": f"{r.get('speaker_ko')} · {r.get('title')}", "dir": DIR.get(r.get("direction")),
                            "how": r.get("subtopic") or r.get("topic"), "id": f"people/{r['date']}/{r.get('id')}", "mline": mm.people_line(r.get("speaker")), "speaker": r.get("speaker_ko"), "n_sym": len(r.get("symbols") or []), "url": r.get("url"), "headline_ko": r.get("headline_ko")})
    return out


# 대상 열쇠 표 — 기록마다 대상을 적는 꼴이 다르다(기사 제목 = 자유 글 `who` · 방송 = 범위 + 종목 + 주제 이름 · 발언 = 범위 + 업종 이름 + 종목).
MARKET_WHO = {"kr": ("코스피", "코스닥", "국내 증시", "한국 증시", "국내 주식시장", "한국 주식시장", "한국 경제", "국내 경제"), "us": ("미국 증시", "뉴욕증시", "뉴욕 증시", "미국 경제", "미국 시장", "월가", "나스닥", "S&P500", "S&P 500", "다우", "미국 국채")}   # 이 이름이면 그 시장
WIDE_WHO = ("시장", "증시", "금융시장", "무역", "경제", "글로벌 증시", "세계 경제", "투자자")   # 어느 나라인지 이름만으로는 모르는 넓은 대상 — 제목에 그 나라 말이 있을 때만
MARKET_HINT = {"kr": re.compile(r"코스피|코스닥|국내|한국|한은|원화|원·달러|원/달러|외국인|개인 투자자|금융위|금감원|밸류업"), "us": re.compile(r"美|미국|트럼프|연준|Fed|FOMC|뉴욕|월가|미·중|미중|백악관|나스닥|S&P")}
SECTOR_KR = r"코스피|코스닥|국내|한국|韓|K-|K[가-힣]|원화|한은|금융위|금감원|산업부|국회|삼성|SK|하이닉스|삼전|현대|LG|한화|포스코|KB|신한|우리은행|농협|카카오|네이버|증권\b"   # 업종 기사가 한국 이야기임을 알리는 말(+ 이름표의 한국 종목 이름)
SECTOR_US = r"美|미국|미중|미·중|뉴욕|월가|나스닥|S&P|다우|필라델피아|트럼프|백악관|연준|빅테크|M7"   # 미국 이야기임을 알리는 말(+ 이름표의 미국 종목 이름)
SECTOR_ELSE = re.compile(r"中|중국|日|일본|대만|유럽|EU|ECB|BOJ|독일|英|영국|인도|베트남|러시아|이란")   # 다른 나라
SECTOR_WORLD = re.compile(r"국제\s?(유가|금값|원자재)|유가|WTI|브렌트|OPEC|IEA")   # 나라를 가리지 않는 값(국제유가 · 금값)
US_STOCK_TAG = re.compile(r"美\s?특징주")
_NATION = {}


def sector_nation(text, who=""):
    """업종 대상의 기사 한 줄이 어느 나라 장부의 것인가 → `us` · `kr` · `both` · None(나라 모름 — 어느 장부에도 넣지 않는다). text = 제목 + 일 이름, who = 기록이 적은 주체(map_who: 회사 · 시장 · 정부 …).
    기사 제목 기록은 한국 언론의 것이라 나라 말이 없으면 한국. 한국 말이 있으면 한국. 미국 말만 있으면 미국 — 다만 주체가 회사인 줄은 `美` 가 있어도 한국 회사의 미국 사업 이야기가 대부분이라 한국(`美특징주` 꼬리표는 미국).
    나라를 가리지 않는 값(국제유가)은 두 장부 모두. 미국 · 한국 말 없이 다른 나라 말만 있으면 나라 모름(주체가 회사면 한국)."""
    if not _NATION:
        name = lambda mk, n: "|".join(map(re.escape, sorted({v["ko"] for v in _ref(mk).values() if v.get("ko") and len(v["ko"]) > n}, key=len, reverse=True)))   # noqa: E731
        _NATION.update(kr=re.compile(SECTOR_KR + "|" + name("kr", 1)), us=re.compile(SECTOR_US + "|" + name("us", 2)))
    kr, us = bool(_NATION["kr"].search(text)), bool(_NATION["us"].search(text))
    if US_STOCK_TAG.search(text):
        return "us"
    if kr:
        return "kr"
    if SECTOR_WORLD.search(text):
        return "both"
    if us:
        return "kr" if who == "회사" else "us"
    return None if SECTOR_ELSE.search(text) and who != "회사" else "kr"      # 다른 나라 말만 있어도 주체가 회사면 한국 회사의 해외 사업 이야기가 대부분


PEOPLE_SECTOR = {"SMH": ("Semiconductor",)}   # 인물 발언 기록의 업종 이름(영어) → 우리 업종


def target(key, names=None):
    """대상 열쇠 → 읽는 표 {kind: 시장 · 업종 · 종목, key, names, words}. `us` · `kr` = 시장 · 분류표(taxonomy)의 업종 · 세부 업종 코드(한국은 앞에 `KR:`) = 업종 · 그 밖 = 종목(한국은 `005930.KS` 꼴).
    names = 기록이 그 종목을 부르는 이름들(없으면 이름표의 한글 이름) · words = 업종을 가리키는 낱말(분류표 이름 + 방송 업종 낱말표에서 같은 이름으로 가는 낱말)."""
    import taxonomy
    mk = market_of(key)
    if key in MARKET_WHO:
        return {"kind": "시장", "key": key, "market": mk, "names": MARKET_WHO[key], "words": ()}
    sub = {**{k: v for k, v in taxonomy.SECTORS.items()}, **{k: v[0] for k, v in taxonomy.RECORD_SUBS.items()}}
    code = key[3:] if key.startswith("KR:") else key
    if code in sub:
        import media_feed
        name = sub[code]
        return {"kind": "업종", "key": key, "market": mk, "names": (name,), "words": tuple(dict.fromkeys([name] + [w for w, g in media_feed.SECTOR_WORDS if g == name]))}
    if names is None and mk == "kr":
        names = [n for n in [(_ref("kr").get(key) or {}).get("ko")] if n]
    if names is None:
        import design_kit
        names = [n for n in [design_kit.names_label(key)] if n]
    return {"kind": "종목", "key": key, "market": mk, "names": tuple(names), "words": ()}


def _ref(market):
    """종목 이름표(ref/quick_ref.json)의 그 시장 칸 — {기호: {ko, sector, sub, …}}."""
    return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ref", "quick_ref.json"), encoding="utf-8"))[market]


def _stock_names():
    """이름표의 모든 종목 이름 — 업종 낱말이 든 회사 이름(한미반도체)을 업종 대상으로 읽지 않으려고."""
    import design_kit
    return {design_kit.names_label(k) for k in design_kit.names_keys()} - {None}


def who_hits(tg, who, title="", stocks=()):
    """기사 제목의 대상 글(who)이 그 대상을 가리키는가. 종목 = 이름이 같음 · 업종 = 업종 낱말이 들었고 회사 이름이 아님 · 시장 = 그 시장 이름이거나, 넓은 대상이면서 제목에 그 나라 말이 있음."""
    who = (who or "").strip()
    if tg["kind"] == "종목":
        return who in tg["names"]
    if tg["kind"] == "업종":
        return any(w in who for w in tg["words"]) and who not in stocks
    return who in tg["names"] or (who in WIDE_WHO and bool(MARKET_HINT[tg["key"]].search(title or "")))


def headlines(root=None):
    """수집기 원본 기사 제목(kr/raw/headlines 모든 회차) — 같은 주소는 처음 잡힌 줄(제목 글은 잡힌 때의 것), 재료 줄(map_line)은 뒤 회차에 붙거나 바뀌므로 마지막 값. 발행 시각순."""
    if root not in _HL:
        files = state_git.ls(HEADLINES[0], HEADLINES[1], root)
        state_git.show_many([f"{HEADLINES[0]}:{f}" for f in files], root)
        hl, line = {}, {}
        for f in files:
            for h in (state_git.json_of(f"{HEADLINES[0]}:{f}", root) or {}).get("items") or []:
                if h.get("url") and h.get("publishedAt"): hl.setdefault(h["url"], h)
                if h.get("url") and h.get("map_line"): line[h["url"]] = h["map_line"]
        for u, h in hl.items():
            if u in line: h["map_line"] = line[u]
        _HL[root] = sorted(hl.values(), key=lambda h: h["publishedAt"])
    return _HL[root]


def words(text, skip=()):
    """이름 한 줄의 낱말 묶음(두 글자 이상) — skip 의 말이 든 낱말은 뺀다. 같은 일인지 견줄 때 쓴다."""
    return {w for w in re.findall(r"[0-9A-Za-z가-힣]+", text or "") if len(w) > 1 and not any(a in w for a in skip)}


def _merge(items, skip=()):
    """같은 거래일 · 같은 쪽에서 이름의 낱말이 둘 이상 겹치는 것끼리 한 묶음(시간순, 묶음 첫 이름의 낱말과 견줌). items = [{day, dir, name, at, …}] → [[item, …]]."""
    groups = []
    for it in sorted(items, key=lambda x: x["at"] or ""):
        w = words(it["name"], skip)
        g = next((g for g in groups if g["key"] == (it["day"], it["dir"]) and len(w & g["words"]) >= 2), None)
        if g is None:
            groups.append(g := {"key": (it["day"], it["dir"]), "words": w, "items": []})
        g["items"].append(it)
    return [g["items"] for g in groups]


def articles(sym, d0, d1, root=None, names=None):
    """기사 제목 가운데 그 대상(종목 · 업종 코드 · `us`)에 방향이 붙은 것 — 일 이름(event)마다 한 줄, 낱말이 둘 이상 겹치는 일은 합친다. 대상을 가리는 법 = who_hits.
    text = 가장 먼저 나온 일 이름, dir = 제목들의 쪽이 갈리면 None(how 에 `갈림`). 고르지 않는다 — outlets(보도한 곳) · titles(제목 수) · line(재료 줄)은 사실로 붙인다."""
    tg = target(sym, names)
    names, stocks = tg["names"] + tg["words"], _stock_names() if tg["kind"] == "업종" else ()
    ev = {}
    for h in headlines(root):
        ds = {q.get("dir") for q in h.get("dirs") or [] if who_hits(tg, q.get("who"), h.get("title"), stocks)}
        if not ds:
            continue
        if tg["kind"] == "업종":      # 업종 줄은 그 나라의 것으로 확인된 줄만 — 같은 기사가 미국 · 한국 업종에 같이 들어가지 않게. 미국에서 나온 일은 한국 업종이 가져온 줄(origin)로 함께 읽는다(반대쪽은 가져오지 않는다)
            nation = sector_nation(f'{h.get("title") or ""} {h.get("event") or ""}', h.get("map_who") or "")
            if nation not in (tg["market"], "both") and not (nation == "us" and tg["market"] == "kr"):
                continue
            h = {**h, "_origin": sym[3:]} if nation == "us" and tg["market"] == "kr" else h
        at = h["publishedAt"]
        day = trade_day(at[:10] if at[11:19] == "00:00:00" else at, tg["market"])   # 0시 값은 날짜만 아는 것
        if d0 <= day <= d1:
            ev.setdefault((day, h.get("event") or h["title"]), []).append((at, ds, h))
    items = []
    for (day, name), v in ev.items():
        sides = {DIR.get(x) for _, ds, _ in v for x in ds}
        items.append({"day": day, "name": name, "at": min(a for a, _, _ in v), "dir": next(iter(sides)) if len(sides) == 1 else None, "rows": v, "split": len(sides) > 1})
    out = []
    for g in _merge(items, names):
        hs = sorted((x for it in g for x in it["rows"]), key=lambda x: x[0])
        first = g[0]
        out.append({"kind": "뉴스", "sym": sym, "at": first["at"], "day": first["day"], "text": first["name"], "dir": first["dir"], "how": "갈림" if first["split"] else hs[0][2].get("map_line"),
                    "id": hs[0][2]["url"], "line": hs[0][2].get("map_line"), "title": hs[0][2]["title"], "events": [it["name"] for it in g],
                    "outlets": sorted({h.get("outlet") for _, _, h in hs if h.get("outlet")}), "titles": len(hs), "ats": [a for a, _, _ in hs], "parts": [{"at": a, "text": h["title"], "url": h["url"]} for a, _, h in hs],
                    **({"origin": hs[0][2]["_origin"]} if hs[0][2].get("_origin") else {})})      # origin = 그 줄이 나온 시장의 업종 열쇠(미국 장부에 적히는 줄을 한국 업종이 가져온 것)
    return out


_FACTS = {}   # {저장소: 사건 목록} — 회차 파일이 백 개가 넘어 한 실행에 한 번만 읽는다


def fact_events(root=None):
    """기사 사건 기록(kr/raw/facts 모든 회차) — 독자에게 싣는 규칙(kr_facts_store.clean_event: 두 곳 이상 보도 · 1차 자료, 이름과 사실이 맞는 것)을 넘은 사건만. 같은 이름의 사건은 하나로 —
    at = 가장 먼저 나온 때(기사 시각 first_at, 없으면 처음 잡힌 회차), 사실 문장 · 방향은 가장 늦은 회차의 것. → [{event, at, us, facts: [{line, by, outlets}], map_dirs, stocks, …}]"""
    if root not in _FACTS:
        import sys
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "news-posts")
        if p not in sys.path:
            sys.path.append(p)
        import kr_facts_store as FS
        files = state_git.ls(HEADLINES[0], "kr/raw/facts", root)
        state_git.show_many([f"{HEADLINES[0]}:{f}" for f in files], root)
        docs = sorted((d for d in (state_git.json_of(f"{HEADLINES[0]}:{f}", root) for f in files) if d and d.get("createdAt")), key=lambda d: d["createdAt"])
        got = {}
        for d in docs:
            for e in d.get("events") or []:
                c = FS.clean_event(e, d["createdAt"])
                if not c:
                    continue
                old = got.get(c["event"])
                at = min((x for x in (e.get("first_at"), d["createdAt"], old and old["at"]) if x), key=_utc)
                got[c["event"]] = {**c, "at": at, "us": d.get("market") == "us", "outlets": sorted({o for f in e.get("facts") or [] for o in f.get("outlets") or []})}
        _FACTS[root] = sorted(got.values(), key=lambda e: _utc(e["at"]))
    return _FACTS[root]


def facts(sym, d0, d1, root=None):
    """기사 사건 가운데 그 대상에 방향이 붙은 것 — 대상별 방향 칸(map_dirs: 종목 · 업종 · 시장)에 그 대상이 상승 · 하락으로 적힌 줄. 칸이 없는 옛 회차는 종목만 사건 방향으로.
    text = 사건 이름, facts = 사실 문장 [(글, 출처)] — 카드에서 누르면 뜨는 설명 글. 같은 거래일 · 같은 쪽에서 이름의 낱말이 둘 이상 겹치면 한 줄."""
    tg = target(sym)
    code = sym.split(".")[0]
    def side(e):
        ds = set()
        for o in e.get("map_dirs") or []:
            hit = (o.get("code") == code or o.get("target") in tg["names"]) if tg["kind"] == "종목" else any(w in (o.get("target") or "") for w in tg["words"]) if tg["kind"] == "업종" else bool(MARKET_HINT[tg["market"]].search(e["event"] + " " + " ".join(f["line"] for f in e["facts"])))   # 시장 = 글에 그 나라 말이 있을 때만(유럽 · 일본 소식이 한국 카드에 들지 않게)
            if o.get("kind") == tg["kind"] and hit and (tg["kind"] == "종목" or e["us"] == (tg["market"] == "us")):
                ds.add(DIR.get(o.get("dir")))
        if "map_dirs" not in e and tg["kind"] == "종목" and any(s.get("code") == code for s in e.get("stocks") or []):
            ds.add(DIR.get(e.get("direction")))
        ds -= {None}
        return next(iter(ds)) if len(ds) == 1 else None
    items = []
    for e in fact_events(root):
        dr = side(e)
        day = trade_day(e["at"], tg["market"]) if dr else None
        if dr and d0 <= day <= d1:
            items.append({"day": day, "name": e["event"].rstrip("."), "at": e["at"], "dir": dr, "e": e})
    out = []
    for g in _merge(items, tg["names"]):
        first = g[0]
        out.append({"kind": "뉴스", "sym": sym, "at": first["at"], "day": first["day"], "text": first["name"], "dir": first["dir"], "how": first["e"].get("map_line"), "id": f"facts/{first['name']}", "line": first["e"].get("map_line"),
                    "rec": "기사 사건", "outlets": sorted({o for it in g for o in it["e"]["outlets"]}), "titles": len(g), "ats": [it["at"] for it in g], "parts": [],
                    "facts": list(dict.fromkeys((f["line"], f.get("by") or "") for it in g for f in it["e"]["facts"]))})
    return out


def with_facts(rs, root=None):
    """뉴스 · 방송 줄에 사실 문장을 붙인다 — 기사 제목 기록과 사건 기록은 같은 사건 이름을 쓰므로 이름이 같은 사건(띄어쓰기 · 기호만 다른 것 포함)의 문장. 못 찾으면 그대로.
    낱말이 비슷한 사건까지 이으면 다른 일의 문장이 붙어(12-28 눈으로 본 표본의 절반 가까이) 쓰지 않는다."""
    key = lambda n: re.sub(r"[^0-9A-Za-z가-힣]", "", n or "")   # noqa: E731
    by = {key(e["event"]): e for e in fact_events(root)}
    out = []
    for r in rs:
        if r["kind"] in ("뉴스", "방송") and not r.get("facts"):
            es = [by[k] for k in dict.fromkeys(map(key, [r["text"]] + (r.get("events") or r.get("topics") or []))) if k in by]
            if es:
                r = {**r, "facts": list(dict.fromkeys((f["line"], f.get("by") or "") for e in es for f in e["facts"]))}
        out.append(r)
    return out


def broadcasts(sym, d0, d1, root=None):
    """방송 주제 기록 가운데 그 대상의 줄 — 종목 = 종목 칸에 있음 · 업종 = 범위가 업종이고 주제 이름에 업종 낱말이 있음 · 시장 = 범위가 시장이고 그 나라.
    같은 거래일 · 같은 쪽에서 주제 이름의 낱말이 둘 이상 겹치면 한 줄. text = 우리 분류가 붙인 주제 이름(subtopic), 나온 때 = 영상이 올라온 시각.
    종목 = 범위가 시장 · 업종인 주제는 그 종목이 칸에 있어도 종목의 일이 아니다 — 주제 이름에 그 종목 이름이 없으면 layer(`시장` · `업종`)를 붙이고, 자기 일과 한 줄로 합치지 않는다."""
    tg = target(sym)
    kr = tg["market"] == "kr"
    hit = {"종목": lambda r: sym.split(".")[0] in (r.get("symbols") or []) if kr else sym in (r.get("symbols") or []),
           "업종": lambda r: r.get("scope") == "sector" and any(w in (r.get("subtopic") or "") for w in tg["words"]) and (r.get("country") or "").lower() == tg["market"],   # 업종 줄은 그 나라의 것만(나라 칸이 비었거나 다른 나라면 넣지 않는다)
           "시장": lambda r: r.get("scope") == "market" and (r.get("country") or "").lower() == tg["key"]}[tg["kind"]]
    wide = lambda r: {"market": "시장", "sector": "업종"}.get(r.get("scope")) if tg["kind"] == "종목" and not any(n in (r.get("subtopic") or "") for n in tg["names"]) else None   # noqa: E731
    items = []
    for y in sorted({d0[:4], d1[:4]}):
        for r in state_git.jsonl(MEDIA.format(y=y), root):
            if not r.get("published") or not hit(r):
                continue
            day = trade_day(r["published"], tg["market"])
            if d0 <= day <= d1:
                items.append({"day": day, "name": r.get("subtopic") or r.get("title") or "", "at": r["published"], "dir": DIR.get(r.get("stance")), "r": r, "layer": wide(r)})
    out = []
    for g in sorted((g for layer in (None, "업종", "시장") for g in _merge([it for it in items if it["layer"] == layer])), key=lambda g: g[0]["at"]):
        first = g[0]
        out.append({"kind": "방송", "sym": sym, **({"layer": first["layer"]} if first["layer"] else {}), "at": first["at"], "day": first["day"], "text": first["name"], "dir": first["dir"], "how": first["r"].get("map_line"),
                    "id": f"media/{first['r'].get('id')}", "line": first["r"].get("map_line"), "scope": first["r"].get("scope"), "topics": [it["name"] for it in g],
                    "channels": sorted({it["r"].get("channel") for it in g if it["r"].get("channel")}), "videos": len({str(it["r"].get("id")).split("/")[0] for it in g}), "ats": [it["at"] for it in g], "parts": [{"at": it["at"], "text": it["name"], "url": it["r"].get("url")} for it in g]})
    return out


def _seen(date):
    """우리 실행이 그 값을 적은 날(한국 날짜) → 나온 때. 값 기록은 한국 아침 실행이 적는다 — 미국으로는 앞날 장 마감 뒤라 그날(한국 날짜와 같은 날) 거래일이 받는다."""
    return f"{date}T07:00:00+09:00"


NOT_MEMBER = {"SMH": ("FSLR",)}   # 분류는 그 업종이지만 하는 일이 달라 빼는 종목(퍼스트솔라 = 태양광)
MORE_MEMBER = {"SMH": {"subs": ("반도체 소재",), "syms": ("TSM", "ASML")}}   # 그 업종 ETF 가 함께 담는 세부 업종 · 이름표에 없는 해외 회사


def members(key):
    """업종 열쇠 → 소속 종목 기호들(종목 이름표 ref/quick_ref.json 의 업종 · 세부 업종 이름이 같은 것). 업종이 아니면 빈 목록."""
    tg = target(key)
    if tg["kind"] != "업종":
        return []
    us = _ref(tg["market"])
    more = MORE_MEMBER.get(key, {})
    names = (tg["names"][0],) + tuple(more.get("subs", ()))
    return sorted({s for s, v in us.items() if (v.get("sub") in names or v.get("sector") in names) and s not in NOT_MEMBER.get(key, ())} | set(more.get("syms", ())))


def sector_of(sym):
    """종목 → 그 종목이 든 업종 열쇠들(세부 업종 먼저). 분류표에 열쇠가 있는 것만."""
    import taxonomy
    mk = market_of(sym)
    v = _ref(mk).get(sym) or {}
    sub = {name[0]: k for k, name in taxonomy.RECORD_SUBS.items()}
    sec = {name: k for k, name in taxonomy.SECTORS.items()}
    return [("KR:" if mk == "kr" else "") + k for k in (sub.get(v.get("sub")), sec.get(v.get("sector"))) if k]


# 그날 값(시장) — 기록 이름 → (카드 라벨, 재료 줄, 값이 오르면 어느 쪽, 받는 날 읽는 법). 방향 = 재료 지도 8절의 상식 규칙. 없는 이름(지수 · 변동성 = 가격 그 자체, 분기 자금 순환)은 읽지 않는다.
#   받는 날: seen = 우리가 적은 날 · before = 적은 날의 앞날(미국 아침에 발표되는 달 지표) · own = 값이 가리키는 날(날마다 나오는 시세)
VALUE_RULE = {
    "cftc/sp500": ("수급", "C⑨-1", "▲", "seen"), "cftc/nasdaq": ("수급", "C⑨-1", "▲", "seen"),
    "fred/hy_spread": ("증시 데이터", "C⑫", "▼", "own"), "fred/ig_spread": ("증시 데이터", "C⑫", "▼", "own"), "fred/baa_10y": ("증시 데이터", "C⑫", "▼", "own"),
    "fred/philly_mfg": ("경제 지표", "B3-2a", "▲", "before"), "fred/ny_mfg": ("경제 지표", "B3-2a", "▲", "before"),
    "fred/dallas_mfg": ("경제 지표", "B3-2a", "▲", "before"), "fred/dallas_svc": ("경제 지표", "B3-2a", "▲", "before"),
    "fred/cfnai": ("경제 지표", "B2-1", None, "before"), "macro/claims": ("경제 지표", "B2-1", None, "before"), "macro/claims_cont": ("경제 지표", "B2-1", None, "before"),
    "macro/cpi": ("경제 지표", "B2-1", None, "before"), "macro/unemployment_rate": ("경제 지표", "B2-1", None, "before"),
    "macro/us10y": ("증시 데이터", "B2-4", None, "own"), "macro/us2y": ("증시 데이터", "B2-4", None, "own"), "macro/fed_funds": ("증시 데이터", "B2-2", None, "own"),
}
# 시장 전체로는 방향이 없는 금리 · 환율이 오를 때 그 업종에는 어느 쪽인가(지도 B2-4 — 금리 오름 = 금리에 민감한 업종 ▼ · 환율 오름 = 수출 업종 ▲ · 달러로 사 오는 업종 ▼). 표에 없는 업종은 방향 없음.
#   금융 · 은행은 뺀다 — 이자 이익은 늘고 가진 채권 값은 내려 한쪽으로 못 정한다. 환율의 까닭 = kr-stocks/universe_kr.RELATED(반도체 수출 대금 · 항공 연료와 항공기 값 · 발전 연료 수입)
SECTOR_RULE = {"rate": {"XLRE": "▼", "XLU": "▼", "ITB": "▼", "KR:XLRE": "▼", "KR:XLU": "▼"}, "fx": {"KR:SMH": "▲", "KR:JETS": "▼", "KR:XLU": "▼"}}
RATE_IDS = ("macro/us10y", "macro/us2y")
RATE_HISTORY = {"macro/us10y": "us10y_fred", "macro/us2y": "us2y"}   # 미국 국채 금리의 지난 값 = 매일 리포트 그날 기록(history)의 rates 칸
SPREAD_IDS = ("fred/hy_spread", "fred/ig_spread", "fred/baa_10y")
BIG_MOVE, MOVE_DAYS, MOVE_MIN = 2, 60, 3   # 앞 변화가 MOVE_MIN 날이 안 되면 평소를 셈하지 않는다. 환율 · 국채 금리 · 회사채 금리 차이는 바뀐 폭이 앞 60거래일 하루 평균 변화의 2배 이상인 날만 싣는다 — 날마다 있는 작은 변화는 요인이 아니다
VALUE_WHY = {"B2-1": "함께 정함(시장의 걱정 기록 없음)", "B2-4": "대상마다 반대", "B2-2": "예상 대비 기록 없음"}


def big_move(vals, now, prev):
    """평소보다 크게 바뀌었나 — vals = 그날 앞 날들의 값(오래된 것부터). 크면 평소 하루 변화(평균), 아니면 None. 견줄 앞 변화가 MOVE_MIN 날이 안 되면 None."""
    vals = vals[-(MOVE_DAYS + 1):]
    past = [abs(b - a) for a, b in zip(vals, vals[1:])]
    usual = sum(past) / len(past) if len(past) >= MOVE_MIN else 0
    return usual if usual and abs(now - prev) >= BIG_MOVE * usual - 1e-9 else None


def us_rate_past(rid, day, root=None):
    """미국 국채 금리의 day 앞 값들(오래된 것부터) — 매일 리포트 그날 기록에서. 기준일(as_of)이 같은 기록은 가장 늦은 것 하나."""
    ref, path = "state/report-state", "experiments/daily-report/output/state/history"
    names = [n for n in sorted(state_git.ls(ref, path, root, names=True)) if n.endswith(".json") and n[:10] <= day][-(MOVE_DAYS * 2):]
    refs = [f"{ref}:{path}/{n}" for n in names]
    state_git.show_many(refs, root)
    by = {}
    for f in refs:
        h = state_git.json_of(f, root, {}) or {}
        v = (h.get("rates") or {}).get(RATE_HISTORY[rid])
        if v is not None and h.get("as_of"):
            by[h["as_of"]] = v
    return [by[k] for k in sorted(by) if k <= day]


def spread_past(rid, day, root=None):
    """회사채 금리 차이의 day 앞 값들(오래된 것부터) — 그날 값 기록(2026-12-10 부터)에서."""
    by = {}
    for r in _rows(VALUES, (dt.date.fromisoformat(day) - dt.timedelta(days=MOVE_DAYS * 3 // 2)).isoformat(), day, root):
        v = r.get("v") or {}
        if r.get("id") == rid and v.get("value") is not None and v.get("date"):
            by.setdefault(v.get("prev_date") or "", v.get("prev"))
            by[v["date"]] = v["value"]
    return [by[k] for k in sorted(by) if k and k < day and by[k] is not None]


def us_rate_fill(d0, d1, have, root=None):
    """미국 10년 금리 기록이 아직 없는 거래일(have 밖)의 줄 — 매일 리포트 그날 기록의 마감 값과 전일 대비로. 기록(FRED)은 이틀쯤 늦게 온다.
    앞날 값도 같은 출처의 전일 대비로 되돌린다 — 출처가 다른 두 값을 빼면 없는 변화가 생긴다. 기록이 오면 그 줄이 대신한다. 꼴 = 그날 값 기록 줄."""
    ref, path = "state/report-state", "experiments/daily-report/output/state/history"
    names = [n for n in sorted(state_git.ls(ref, path, root, names=True)) if n.endswith(".json") and n[:10] > d0]
    refs = [f"{ref}:{path}/{n}" for n in names]
    state_git.show_many(refs, root)
    by = {}
    for f in refs:
        h = state_git.json_of(f, root, {}) or {}
        t, day = h.get("rates") or {}, h.get("as_of")
        if day and d0 <= day <= d1 and day not in have and day not in by and t.get("us10y") is not None and t.get("us10y_change_1d_bp") is not None:
            now, prev_day = t["us10y"], mc.prev_session("us", day)
            by[day] = {"date": day, "id": "macro/us10y", "v": {"value": now, "date": day, "prev": round(now - t["us10y_change_1d_bp"] / 100, 2), "prev_date": prev_day}}
    return [by[d] for d in sorted(by)]


def values(key, d0, d1, root=None):
    """미국 시장의 그날 값 기록(선물 잔고 · 가산금리 · 지역 제조업 조사 · 달 지표 · 금리) 가운데 값이 바뀐 줄 — 기록이 바뀐 것만 적으므로 줄 하나가 바뀜 하나.
    kind = 카드 라벨(수급 · 경제 지표 · 증시 데이터) · rec = 기록 이름 · now · prev = 값. 방향은 VALUE_RULE(지도 8절) — 규칙이 없는 줄은 dir None, how 에 까닭.
    업종은 금리에 민감한 업종(SECTOR_RULE)의 국채 금리 줄만. 국채 금리 · 회사채 금리 차이는 평소보다 크게 바뀐 날만(big_move) — 평소 변화는 usual 칸. 10년 금리 기록이 아직 없는 날은 us_rate_fill."""
    sector = SECTOR_RULE["rate"].get(key)
    if target(key)["kind"] != "시장" and not sector:
        return []
    out, seen = [], set()
    recs = list(_rows(VALUES, d0, d1, root))
    recs += us_rate_fill(d0, d1, {(r.get("v") or {}).get("date") for r in recs if r.get("id") == "macro/us10y"}, root)
    for r in recs:
        rule, v = VALUE_RULE.get(r.get("id")), r.get("v") or {}
        now, prev = (v.get("net"), v.get("prev")) if "net" in v else (v.get("value"), v.get("prev"))
        if not rule or (sector and r["id"] not in RATE_IDS) or now is None or prev is None or now == prev or (r["id"], v.get("date")) in seen:
            continue
        seen.add((r["id"], v.get("date")))
        label, line, up, when = rule
        up = sector or up
        at = _seen(r["date"]) if when == "seen" else (dt.date.fromisoformat(r["date"]) - dt.timedelta(days=1)).isoformat() if when == "before" else v.get("date")
        day = trade_day(at)
        if not (d0 <= day <= d1):
            continue
        more = {}
        if r["id"] in RATE_IDS + SPREAD_IDS:
            usual = big_move((us_rate_past if r["id"] in RATE_IDS else spread_past)(r["id"], v["date"], root), now, prev)
            if usual is None:
                continue
            more = {"usual": usual}
        dr = None if up is None else up if now > prev else ("▼" if up == "▲" else "▲")
        out.append({"kind": label, "sym": key, "at": at, "day": day, "text": f"{v.get('name') or r['id']} {prev} → {now}", "dir": dr, "how": "값 변화" if dr else VALUE_WHY.get(line),
                    "id": f"{r['id']}/{v.get('date')}", "line": line, "rec": r["id"], "now": now, "prev": prev, "asof": v.get("date"), "prev_asof": v.get("prev_date"), **more})
    return out


def flows(key, d0, d1, root=None):   # 공용과 다른 일: 우리 기록(돈의 흐름)에서 ETF 순유입 부호가 바뀐 날만 읽는다 — 공용은 한국 투자자 매매를 새로 받아 계산한다
    """돈의 흐름 기록(ETF 순유입) 가운데 5거래일 순유입의 부호가 바뀐 날 — 시장 = SPY · 업종 = 그 업종 ETF(발행 좌수를 받는 것만). 들어옴 ▲ · 빠짐 ▼(지도 C⑩-2)."""
    tg = target(key)
    etf = {"시장": "SPY" if key == "us" else None, "업종": key}.get(tg["kind"])
    if not etf:
        return []
    out, last = [], None
    for y in sorted({d0[:4], d1[:4]}):
        for r in state_git.jsonl(RADAR + f"flows/{y}.jsonl", root):
            f = r.get("fund") or {}
            if r.get("target") != etf or f.get("flow5_pct") is None or (last and f.get("as_of") == last[0]):
                continue
            prev, last = last, (f.get("as_of"), f["flow5_pct"])
            day = trade_day(_seen(r["date"]))
            if prev and (prev[1] > 0) != (f["flow5_pct"] > 0) and d0 <= day <= d1:
                out.append({"kind": "수급", "sym": key, "at": _seen(r["date"]), "day": day, "text": f"{etf} 5거래일 순유입 {prev[1]}% → {f['flow5_pct']}%", "dir": "▲" if f["flow5_pct"] > 0 else "▼",
                            "how": "순유입 부호 바뀜", "id": f"flow/{etf}/{f.get('as_of')}", "line": "C⑩-2", "rec": f"flow/{etf}", "now": f["flow5_pct"], "prev": prev[1], "asof": f.get("as_of")})
    return out


def _stock_value_rows(sym, d0, d1, root=None):
    """종목 값 기록의 공매도 잔고 · 이익 예상 줄 가운데 값이 바뀐 것(앞 달 d0 앞 줄과도 견준다)."""
    out, eps, shorts = [], None, set()
    for r in _rows(RADAR + "values/radar/{ym}.jsonl", (dt.date.fromisoformat(d0) - dt.timedelta(days=25)).isoformat(), d1, root):
        if r.get("id") not in (f"detail/{sym}/short", f"detail/{sym}/eps"):
            continue
        v = (r.get("v") or {}).get("v") or {}
        day = trade_day(_seen(r["date"]))
        if r["id"].endswith("/short"):
            if v.get("asof") in shorts or not v.get("shares") or not v.get("prior"):
                continue
            shorts.add(v["asof"])
            if d0 <= day <= d1 and v["shares"] != v["prior"]:
                out.append({"kind": "수급", "sym": sym, "at": _seen(r["date"]), "day": day, "text": f"공매도 잔고 {v['prior']:,}주 → {v['shares']:,}주", "dir": "▼" if v["shares"] > v["prior"] else "▲", "how": "값 변화",
                            "id": f"short/{sym}/{v['asof']}", "line": "C⑨", "rec": "short", "now": v["shares"], "prev": v["prior"], "asof": v["asof"], "prev_asof": v.get("prior_asof")})
        elif v.get("current") is not None:
            if eps is not None and v["current"] != eps and d0 <= day <= d1:
                out.append({"kind": "증권사", "sym": sym, "at": _seen(r["date"]), "day": day, "text": f"올해 주당순이익 예상 평균 {eps} → {v['current']}", "dir": "▲" if v["current"] > eps else "▼", "how": "값 변화",
                            "id": f"eps/{sym}/{r['date']}", "line": "A1-2", "rec": "eps", "now": v["current"], "prev": eps})
            eps = v["current"]
    return out


STATE_KEYS = {"sector_flow": ("수급", "C⑩-2", "업종"), "biz_work": ("경제 지표", "B3-2b", "업종"), "biz_work2": ("경제 지표", "B3-2b", "업종"), "biz_money": ("경제 지표", "B3-2c", "업종"),
              "revenue": ("실적", "A1-4", "종목")}   # 종목 카드 판정 가운데 일어난 일로 읽을 것 — (카드 라벨, 재료 줄, 어느 층의 값인가). 공매도 · 이익 예상은 값 기록에서 읽는다


KR_STATE_MORE = {"bsi": ("경제 지표", "B3-2a", "업종"), "eps": ("증권사", "C④", "종목")}   # 한국 종목 판정에서 더 읽는 줄(업계 경기 · 이익 예상 변화) — 미국은 이익 예상을 값 기록에서 읽는다


def states(key, d0, d1, root=None):
    """종목 카드 판정 기록에서 판정 낱말이 바뀐 날 — 종목 = 그 종목의 줄(업계 줄은 layer `업종`) · 업종 = 소속 종목 하나의 업계 줄(소속 종목의 업계 카드가 모두 같은 판정 키만 — 넓은 업종은 싣지 않는다). 방향 = 판정 방향(지도 8절 다섯째 갈래)."""
    tg = target(key)
    kr = tg["market"] == "kr"
    keys = {**STATE_KEYS, **KR_STATE_MORE} if kr else STATE_KEYS
    recs = [r for y in sorted({d0[:4], d1[:4]}) for r in state_git.jsonl((KR_RECORDS if kr else RADAR) + f"verdicts/{y}.jsonl", root)]
    have = {r.get("sym") for r in recs}
    mem = members(key) if tg["kind"] == "업종" else []
    sym = key if tg["kind"] == "종목" else next((m for m in mem if m in have), None) if tg["kind"] == "업종" else None
    if not sym:
        return []
    cards = {}   # 업종 = 판정 키마다 소속 종목들의 카드 이름 — 넓은 업종(산업재 · 기술)은 소속 종목의 업계가 서로 달라(조선 · 배터리 · 건설) 한 종목의 줄을 업종의 줄로 쓰지 못한다
    for r in recs if mem else ():
        if r.get("sym") in mem and str(r.get("id")).count("/") == 1:
            cards.setdefault(str(r["id"]).split("/")[-1], set()).add(r.get("card"))
    out, last, basis = [], {}, None
    for _ in (1,):
        for r in recs:
            k = str(r.get("id", "")).split("/")[-1]
            if r.get("sym") != sym or k not in keys or str(r.get("id")).count("/") != 1:
                continue
            label, line, layer = keys[k]
            if k == "revenue" and k in last and r.get("label") != basis:   # 매출 → 순이익처럼 재는 값이 바뀐 날은 판정이 바뀐 것이 아니다
                last.pop(k)
            basis = r.get("label") if k == "revenue" else basis
            prev, last[k] = last.get(k), r.get("state")
            if tg["kind"] == "업종" and (layer != "업종" or len(cards.get(k, ())) != 1):
                continue
            at = (r.get("as_of") or r["date"]) if kr else _seen(r["date"])   # 한국 판정 = 장 마감 뒤 그날 값으로 적는다(as_of) · 미국 = 우리가 적은 아침
            day = trade_day(at, tg["market"])
            if prev is not None and prev != r.get("state") and d0 <= day <= d1:
                dr, how = mm.verdict_dir(r)
                out.append({"kind": label, "sym": key, "at": at, "day": day, "text": f"{r.get('card')} {prev} → {r.get('state')}", "dir": dr, "how": "판정 방향", "id": f"state/{sym}/{k}/{r['date']}",
                            "line": line, "rec": k, "card": r.get("card"), "now": r.get("state"), "prev": prev, "layer": layer if layer != tg["kind"] else None, "value": r.get("value")})
    return out


def stock_values(key, d0, d1, root=None):
    """공매도 잔고 · 이익 예상이 바뀐 줄 — 종목 = 그 종목 · 업종 = 소속 종목들의 공매도 잔고를 발표일마다 한 줄로 센다(늘어난 종목 수 / 새 값이 나온 종목 수)."""
    tg = target(key)
    if tg["kind"] == "종목":
        return _stock_value_rows(key, d0, d1, root)
    if tg["kind"] != "업종":
        return []
    by = {}
    for m in members(key):
        for r in _stock_value_rows(m, d0, d1, root):
            if r["rec"] == "short":
                by.setdefault((r["day"], r["at"]), []).append(r)
    out = []
    for (day, at), rs in sorted(by.items()):
        up = sum(r["dir"] == "▼" for r in rs)
        out.append({"kind": "수급", "sym": key, "at": at, "day": day, "text": f"공매도 잔고 — 소속 {len(rs)}종목 가운데 {up}종목 늘어남", "dir": "▼" if up * 2 > len(rs) else "▲" if up * 2 < len(rs) else None,
                    "how": "소속 종목 셈", "id": f"short/{key}/{day}", "line": "C⑨", "rec": "short", "now": up, "of": len(rs), "syms": sorted(r["sym"] for r in rs if r["dir"] == "▼")})
    return out


def us_news(key, d0, d1, root=None):
    """미국 뉴스 분류 기록(빠른 분류 · 홈) 가운데 그 대상의 줄 — 종목 = 그 종목에 방향이 붙은 글 · 업종 = 범위가 업종이고 소속 종목에 방향이 붙은 글 · 시장 = 시장 방향이 붙은 글(범위가 종목 · 업종이어도).
    지도 줄(mline · mlines) = 이슈 코드 + 세부 주제 대응표(material_map.us_news_lines).
    같은 거래일 · 같은 쪽에서 사실 줄의 낱말이 둘 이상 겹치면 한 줄. text = 우리 분류가 적은 사실 줄(fact)."""
    tg = target(key)
    mem = set(members(key)) if tg["kind"] == "업종" else set()
    def side(r):
        sc = [x for x in r.get("scores") or [] if DIR.get(x.get("direction"))]
        if tg["kind"] == "종목":
            return next((DIR[x["direction"]] for x in sc if x.get("ticker") == key), None)
        if tg["kind"] == "업종":
            ds = {DIR[x["direction"]] for x in sc if x.get("ticker") in mem}
            return next(iter(ds)) if r.get("scope") == "sector" and len(ds) == 1 else None
        return DIR.get(r.get("market_dir"))
    items, seen = [], set()
    a, b = dt.date.fromisoformat(d0) - dt.timedelta(days=4), dt.date.fromisoformat(d1) + dt.timedelta(days=1)
    for kind in ("quick", "home"):
        for y in sorted({d0[:4], d1[:4]}):
            files = [f for f in state_git.ls(US_NEWS[0], US_NEWS[1].format(kind=kind, y=y), root) if a.isoformat() <= f"{y}-{f.split('/')[-1][:5]}" <= b.isoformat()]
            state_git.show_many([f"{US_NEWS[0]}:{f}" for f in files], root)
            for f in files:
                for r in state_git.jsonl(f"{US_NEWS[0]}:{f}", root):
                    dr = side(r)
                    if not dr or not r.get("fact") or not r.get("published_at") or r.get("url") in seen:
                        continue
                    seen.add(r.get("url"))
                    day = trade_day(r["published_at"])
                    if d0 <= day <= d1:
                        items.append({"day": day, "name": r["fact"], "at": r["published_at"], "dir": dr, "r": r})
    out = []
    for g in _merge(items, tg["names"]):
        first = g[0]
        ls = mm.us_news_lines(first["r"].get("issue"), first["r"].get("subtopic"))   # 지도 줄 — 세부 주제가 하나를 가리키면 mline, 아니면 후보만(mlines). 수집기가 붙인 줄(line)과 칸을 가른다 — 원인 카드의 고르기(cause_pick)는 line 만 본다
        out.append({"kind": "뉴스", "sym": key, "at": first["at"], "day": first["day"], "text": first["name"], "dir": first["dir"], "how": first["r"].get("issue"), "id": first["r"].get("url"), "rec": "미국 뉴스 분류", "mline": ls[0] if len(ls) == 1 else None, "mlines": list(ls),
                    "scope": first["r"].get("scope"), "outlets": sorted({it["r"].get("source") for it in g if it["r"].get("source")}), "titles": len(g), "tickers": sorted({x.get("ticker") for it in g for x in it["r"].get("scores") or [] if x.get("ticker")}), "ats": [it["at"] for it in g],
                    "parts": [{"at": it["at"], "text": it["name"], "more": it["r"].get("detail"), "url": it["r"].get("url")} for it in g]})
    return out


KR_DIR = {"상승 쪽": "▲", "하락 쪽": "▼"}


def kr_brokers(key, d0, d1, root=None):
    """한국 증권사 리포트의 주장 기록 가운데 그 종목을 짚은 줄(종목 칸이 그 종목 — 미국 · 한국) · 한국 업종은 종목 칸이 없는 산업 리포트 가운데 업종 칸에 업종 낱말이 든 줄. 리포트 날짜만 안다. 시장 · 미국 업종은 못 가린다."""
    tg = target(key)
    mk, code = tg["market"], key.split(".")[0]
    if tg["kind"] == "시장" or (tg["kind"] == "업종" and mk == "us"):
        return []
    mine = (lambda r: r.get("stock_code") == code) if tg["kind"] == "종목" else (lambda r: not r.get("stock_code") and any(w in (r.get("sector") or "") for w in tg["words"]))
    out = []
    for i, r in enumerate(_rows(KR_BROKER, d0, d1, root)):
        day = trade_day(r.get("date"), mk)
        if r.get("market") == mk and mine(r) and day and d0 <= day <= d1 and r.get("point"):
            out.append({"kind": "증권사", "sym": key, "at": r["date"], "day": day, "text": f"{r.get('broker')} · {r['point']}", "dir": KR_DIR.get(r.get("dir")), "how": r.get("tag"), "id": f"claim/{r.get('key')}/{i}",
                        "rec": "한국 증권사 리포트", "firm": r.get("broker")})
    return out



def kr_disclosures(key, d0, d1, root=None):
    """한국 공시(접수 줄 + 원문 읽기) 가운데 그 종목의 줄 — 방향 = 원문 읽기의 방향, 없으면 공시 이름 대응표(material_map.kr_title_dir). 접수 날짜만 안다.
    doc = 원문 읽기 기록 줄(읽은 칸 — 사고판 건수 · 배정 방식 · 정정 앞뒤 금액 · AI 가 읽은 근거 문장 …) · deal = 공급계약 기록 줄(상대 · 금액 · 매출 대비). 독자 문장은 cause_market.kr_filing_text 가 만든다."""
    tg = target(key)
    if tg["kind"] != "종목" or tg["market"] != "kr":
        return []
    code, docs, out, seen = key.split(".")[0], {}, [], set()
    facts, deals = {}, {}
    for r in _rows(KR_FILINGS, d0, d1, root, name="disclosure_docs"):
        if r.get("code") == code:
            facts[r["id"]] = r
            if r.get("dir") in ("▲", "▼"):
                docs[r["id"]] = r["dir"]
    for r in _rows(KR_FILINGS, d0, d1, root, name="contracts"):
        if r.get("code") == code:
            deals[r["id"]] = r
    for r in _rows(KR_FILINGS, d0, d1, root, name="disclosures"):
        day = trade_day(r.get("date"), "kr")
        if r.get("code") != code or r["id"] in seen or not day or not (d0 <= day <= d1):
            continue
        seen.add(r["id"])
        dr, how = (docs[r["id"]], "원문 읽기") if r["id"] in docs else mm.kr_title_dir(r.get("title") or "")
        out.append({"kind": "공시", "sym": key, "at": r["date"], "day": day, "text": r.get("title") or "", "dir": dr if dr in ("▲", "▼") else None, "how": how, "id": r["id"], "rec": "kr", "filer": r.get("filer"),
                    "line": (ls[0] if len(ls := mm.kr_title_lines(r.get("title") or "")) == 1 and ls != mm.NOT_MATERIAL else None), "doc": facts.get(r["id"]), "deal": deals.get(r["id"])})
    return out


KR_FLOW = {"flows/daily/foreign_kospi": "코스피", "flows/daily/foreign_kosdaq": "코스닥"}
KR_PRICE = {"flows/more_d/usdkrw": ("kr/usdkrw", "fx", "원/달러 환율"), "flows/more_d/ktb3": ("kr/ktb3", "rate", "국고채 3년 금리"), "flows/more_d/ktb10": ("kr/ktb10", "rate", "국고채 10년 금리")}   # 날마다 나오는 시세 → (값 이름, SECTOR_RULE 갈래, 이름)


def kr_values(key, d0, d1, root=None):
    """한국 시장의 그날 값 기록 — 외국인 순매수(코스피 · 코스닥)의 부호가 바뀐 날 · 기준금리가 바뀐 날. 날마다의 값 목록을 통째로 적는 기록이라 가장 늦게 적은 줄 하나를 읽는다.
    방향 = 외국인이 순매수로 돌면 ▲ · 순매도로 돌면 ▼(시안 — 지도의 순유입 규칙 C⑩-2 를 빌림). 기준금리는 예상 대비 기록이 없어 방향 없음.
    원/달러 환율 · 국고채 3년 · 10년 금리 = 평소보다 크게 바뀐 날만(big_move) — 평소 변화는 usual 칸. 시장은 방향 없음, 업종은 SECTOR_RULE 에 있는 것만 방향을 붙여 낸다. 환율은 매매기준율이라 그날 아침에 나온 값(앞날 거래의 평균)이다."""
    whole = target(key) == target("kr")
    if not whole and not any(key in x for x in SECTOR_RULE.values()):
        return []
    last = {}
    for r in _rows(KR_RECORDS + "values/kr/{ym}.jsonl", d0, d1, root):
        if r.get("id") in KR_PRICE or (whole and (r.get("id") in KR_FLOW or r.get("id") == "flows/more_d/base_rate")):
            last[r["id"]] = r
    out = []
    for rid, r in last.items():
        vs = [x for x in r.get("v") or [] if x.get("v") is not None]
        if rid in KR_PRICE:
            rec, group, name = KR_PRICE[rid]
            up = SECTOR_RULE[group].get(key)
            vs = [x for x in vs if x["day"] >= mc.add_sessions("kr", d0, -3 - MOVE_DAYS) and mc.session("kr", x["day"])] if whole or up else []
            for i, (a, b) in enumerate(zip(vs, vs[1:])):
                if d0 <= b["day"] <= d1 and a["v"] != b["v"]:
                    usual = big_move([x["v"] for x in vs[:i + 1]], b["v"], a["v"])
                    if usual is None:
                        continue
                    dr = None if not up else up if b["v"] > a["v"] else ("▼" if up == "▲" else "▲")
                    out.append({"kind": "증시 데이터", "sym": key, "at": b["day"], "day": b["day"], "text": f'{name} {a["v"]} → {b["v"]}', "dir": dr, "how": "값 변화" if dr else VALUE_WHY["B2-4"],
                                "id": f'{rid}/{b["day"]}', "line": "B2-4", "rec": rec, "now": b["v"], "prev": a["v"], "usual": usual})
            continue
        for a, b in zip(vs, vs[1:]):
            if not (d0 <= b["day"] <= d1) or mc.session("kr", b["day"]) is None:
                continue
            if rid in KR_FLOW and (a["v"] > 0) != (b["v"] > 0):
                out.append({"kind": "수급", "sym": key, "at": b["day"], "day": b["day"], "text": f'외국인 {KR_FLOW[rid]} 순매수 {a["v"]} → {b["v"]}', "dir": "▲" if b["v"] > 0 else "▼", "how": "값 변화", "id": f'{rid}/{b["day"]}',
                            "line": "C⑧", "rec": "kr/foreign", "where": KR_FLOW[rid], "now": b["v"], "prev": a["v"]})
            elif rid not in KR_FLOW and a["v"] != b["v"]:
                out.append({"kind": "증시 데이터", "sym": key, "at": b["day"], "day": b["day"], "text": f'한국 기준금리 {a["v"]} → {b["v"]}', "dir": None, "how": VALUE_WHY["B2-2"], "id": f'{rid}/{b["day"]}',
                            "line": "B2-2", "rec": "kr/base_rate", "now": b["v"], "prev": a["v"]})
    return out


KR_READERS = ("facts", "articles", "broadcasts", "kr_brokers", "kr_disclosures", "kr_values", "states")
READERS = ("verdicts", "disclosures", "brokers", "people", "facts", "articles", "broadcasts", "us_news", "values", "flows", "stock_values", "states", "kr_brokers")


def rows(sym, d0, d1, root=None):
    """그 대상 · 기간의 재료 줄 전부(판정 · 공시 · 증권사 · 발언 · 뉴스 · 방송 · 미국 뉴스 분류 · 그날 값 · 돈의 흐름 · 종목 값 · 종목 판정 · 한국 증권사 리포트) — 거래일 · 나온 때 순."""
    out = []
    for name in (KR_READERS if market_of(sym) == "kr" else READERS):
        out += globals()[name](sym, d0, d1, root)
    return sorted(out, key=lambda r: (r["day"], _utc(r["at"])))


LAYER_KINDS = {"시장": None, "업종": None, "소속 종목": ("공시", "증권사", "뉴스", "방송", "발언"), "대형주": ("공시", "증권사")}   # 다른 층에서 가져오는 줄의 종류(None = 전부). 소속 종목의 값 줄 · 판정 줄은 업종 줄이 이미 센다


def big(d1, root=None):
    """시가총액 상위 종목 — 종목 값 기록의 `rank/top`(d1 까지 가장 늦은 줄). 시장 카드가 싣는 대형주."""
    top = []
    for r in _rows(RADAR + "values/radar/{ym}.jsonl", (dt.date.fromisoformat(d1) - dt.timedelta(days=40)).isoformat(), d1, root):
        if r.get("id") == "rank/top" and r["date"] <= d1:
            top = r.get("v") or top
    return list(top)


def layered(key, d0, d1, root=None, down=False):
    """카드 한 장에 실을 줄 — 자기 층 줄 + 위층 줄(종목 = 업종 · 시장 / 업종 = 시장). 가져온 줄에는 layer(업종 · 시장)와 from(어느 대상의 줄인가)을 붙인다.
    down = 아래층 줄도: 업종 카드에 소속 종목의 줄(layer `소속 종목`) · 시장 카드에 시가총액 상위 종목의 공시 · 증권사 줄(layer `대형주`). 자기 층 줄 가운데 이미 layer 가 붙은 것(종목 판정의 업계 줄)은 그대로."""
    tg = target(key)
    out = rows(key, d0, d1, root)
    mk = tg["market"]
    ups = [(k, "업종") for k in sector_of(key)[:1]] + [(mk, "시장")] if tg["kind"] == "종목" else [(mk, "시장")] if tg["kind"] == "업종" else []
    if down and tg["kind"] == "업종":
        ups += [(m, "소속 종목") for m in members(key)]
    if down and tg["kind"] == "시장" and mk == "us":   # 한국은 시가총액 상위 기록을 아직 읽지 않는다
        ups += [(m, "대형주") for m in big(d1, root)]
    have = {r["id"] for r in out}
    mine = {(r.get("rec"), r["day"]) for r in out if r.get("layer") and r.get("rec")}   # 자기 줄에 이미 실린 업계 판정(종목 판정의 업계 줄) — 업종 층에서 같은 것을 또 싣지 않는다
    for k, layer in ups:
        for r in rows(k, d0, d1, root):
            if r["kind"] == "판정" or r["id"] in have or (r.get("rec"), r["day"]) in mine or (LAYER_KINDS[layer] and r["kind"] not in LAYER_KINDS[layer]):
                continue
            have.add(r["id"])
            out.append({**r, "layer": r.get("layer") or layer, "from": k})
    return sorted(out, key=lambda r: (r["day"], _utc(r["at"])))


CALENDAR = "state/nvda-state:experiments/nvda-report/output/state/calendar.jsonl"
PLAN = {   # 일정 기록의 종류 → (독자 이름, 같은 일을 말하는 낱말, 뉴욕 발표 시각)
    "CPI": ("미국 소비자물가 발표", r"소비자물가|CPI", (8, 30)),
    "PCE": ("미국 개인소비지출 물가 발표", r"PCE|개인소비지출", (8, 30)),
    "NFP": ("미국 고용 보고서 발표", r"고용 ?보고서|비농업|고용 지표|일자리 수", (8, 30)),
    "GDP": ("미국 국내총생산 발표", r"GDP|국내총생산", (8, 30)),
    "FOMC": ("연준 기준금리 결정", r"연준|FOMC|기준금리|금리 ?(?:인하|인상|동결)", (14, 0)),
    "OPEX": ("월간 옵션 만기", r"옵션 ?만기", (16, 0)),
}
PLAN_ELSE = re.compile(r"한국|국내|한은|중국|일본|BOJ|유럽|ECB|유로|영국|독일|인도|정부")   # 다른 나라 · 우리 정부 이야기면 미국 일정을 붙이지 않는다
EARN_WORDS = re.compile(r"실적|가이던스|주당순이익")
COURT_WORDS = re.compile(r"소송|법원|재판|심리")
PLAN_NAME_MORE = {"TSM": "TSMC"}   # 이름표에 없는 해외 회사
COURT_SYM = "NVDA"   # 일정 기록의 소송 줄은 엔비디아 리포트가 쌓는 것뿐
BILL = {   # 절차표 — 미국 법안. 단계 이름 · 그 단계가 일어났다는 말
    "is": re.compile(r"법안|통제법|규제법|보안법|수출 ?통제 ?패키지"),
    "not": re.compile(r"함구|거부|보류|여부|촉구|검토|저지|반대|요청|전망|가능성|앞두|예정|추진|발의|예고"),   # 일어난 것이 아니라 일어날지를 말하는 줄
    "stages": (("상원 통과", re.compile(r"상원.{0,30}(?:통과|승인|가결)")), ("하원 통과", re.compile(r"하원.{0,30}(?:통과|승인|가결)")), ("의회 통과", re.compile(r"의회.{0,30}(?:통과|가결)")),
               ("대통령 서명", re.compile(r"서명")), ("시행", re.compile(r"시행|발효"))),
    "unsigned": re.compile(r"서명.{0,6}(?:안 ?함|안 ?해|안 ?하|않|없이)"),   # 서명하지 않는다는 줄 — 같은 법안을 서명했다고 전한 줄이 있어도 서명 단계를 세지 않는다(서명 없이도 시행될 수 있음)
    "passed": re.compile(r"통과|가결"),
    "skip": {"상원", "하원", "의회", "통과", "승인", "가결", "법안", "서명", "시행", "발효", "미국", "중국", "대통령", "트럼프", "강화", "패키지", "초당적", "규제", "금지"},   # 어느 법안에나 나오는 말 — 같은 법안인지 견줄 때 세지 않는다
}


def _when(at):
    """나온 때 → 시간대가 붙은 시각(날짜만이면 그날 낮 12시 UTC)."""
    if len(at) <= 10:
        return dt.datetime.fromisoformat(at[:10] + "T12:00:00+00:00")
    t = dt.datetime.fromisoformat(at.replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def _md(t):
    """시각 → 한국 날짜 `12.21`."""
    k = t.astimezone(KST)
    return f"{k.month}.{k.day:02d}"


def plans(root=None):
    """일정 기록(엔비디아 리포트가 쌓는 calendar) → [{kind, sym, at(뉴욕 발표 시각), name}] 시간순. 지표 · 연준 · 옵션 만기 = PLAN 의 이름, 실적 = 종목 기호, 소송 = 사건 이름 뒤의 절차 이름.
    실적 · 소송은 시각 기록이 없어 그 날짜 뉴욕 09:00 로 둔다(한국 날짜가 같은 날로 나온다)."""
    out = []
    for r in state_git.jsonl(CALENDAR, root):
        kind, d = r.get("kind"), dt.date.fromisoformat(r["day"])
        at = lambda h, m: dt.datetime(d.year, d.month, d.day, h, m, tzinfo=ET)   # noqa: E731
        if kind in PLAN:
            out.append({"kind": kind, "sym": None, "at": at(*PLAN[kind][2]), "name": PLAN[kind][0]})
        elif kind in ("EARNINGS", "EARNINGS_PEER") and r.get("symbol"):
            out.append({"kind": "EARNINGS", "sym": r["symbol"], "at": at(9, 0), "name": "실적 발표"})
        elif kind == "COURT":
            head, _, step = r["label"].partition(" · ")
            head = re.sub(r"\s*\(.*?\)", "", head)
            out.append({"kind": "COURT", "sym": COURT_SYM, "at": at(9, 0), "name": f'{head if re.search("[가-힣]", head) else "소송"} {step}'.strip()})
    return sorted(out, key=lambda p: p["at"])


def next_plan(r, cal, names):
    """재료 줄 하나 뒤에 오는 가장 가까운 일정 → [이름, 한국 날짜, 2] 또는 None. names = {종목 기호: 한국어 이름}.
    지표 · 연준 = 글 줄(뉴스 · 방송 · 발언)이 그 낱말을 말하고 다른 나라 이야기가 아닐 때. 실적 = 실적 낱말이 있을 때 문장에 이름이 나온 종목(없으면 줄의 종목). 소송 = 엔비디아 줄에 소송 낱말이 있을 때."""
    text, t = r["text"], _when(r["at"] or r["day"])
    sym, want = r.get("from") or r["sym"], []
    if r["kind"] in ("뉴스", "방송", "발언") and not PLAN_ELSE.search(text):
        want += [(k, None) for k, (_, pat, _) in PLAN.items() if re.search(pat, text)]
    if EARN_WORDS.search(text):
        named = [s for s, n in names.items() if len(n) > 1 and n in text]   # 문장이 다른 회사를 말하면 그 회사의 일정
        want += [("EARNINGS", s) for s in named or [sym]]
    if sym == COURT_SYM and COURT_WORDS.search(text):
        want.append(("COURT", COURT_SYM))
    hit = next((p for p in cal if p["at"] > t and (p["kind"], p["sym"]) in want), None)
    if not hit:
        return None
    return [f'{names.get(hit["sym"], hit["sym"])} {hit["name"]}' if hit["kind"] == "EARNINGS" else hit["name"], _md(hit["at"]), 2]


def bill_steps(rs, more=()):
    """미국 법안 절차 — 기간 안 글 줄(뉴스 · 방송) 가운데 법안이 통과 · 서명 · 시행됐다는 줄을 같은 법안끼리(낱말 둘 이상 겹침) 잇고, 줄마다 그날까지의 단계 [[이름, 한국 날짜, 0 · 1(그날까지 가장 늦은 단계)], …, [다음 절차, "", 0]] 를 돌려준다 → {줄 id: 단계}.
    다음 절차 = 한 원만 통과면 다른 원 통과 · 두 원 통과면 대통령 서명 · 서명 뒤면 시행. 서명하지 않는다는 줄이 있는 법안은 서명 단계를 빼고 다음 절차 = 시행. 단계가 하나뿐이고 다음 절차도 모르면 붙이지 않는다. 기간 앞에 지난 단계는 모른다.
    more = 단계를 세는 데만 쓰는 다른 대상의 줄(한국 카드가 미국 법안의 뒤 단계를 놓치지 않게) — 답은 rs 의 줄에만 붙인다."""
    threads = []
    mine = {r["id"] for r in rs}
    for r in sorted((r for r in list(rs) + list(more) if r["kind"] in ("뉴스", "방송")), key=lambda r: _utc(r["at"])):
        text = r["text"]
        if not BILL["is"].search(text) or BILL["not"].search(text):
            continue
        no_sign = bool(BILL["unsigned"].search(text))
        stage = None if no_sign else next((n for n, pat in BILL["stages"] if pat.search(text)), None)
        if not no_sign and not stage and not BILL["passed"].search(text):
            continue
        w = words(text) - BILL["skip"]
        th = next((th for th in threads if len(w & th["w"]) >= 2), None)
        if th is None:
            threads.append(th := {"w": set(), "rows": [], "unsigned": ""})
        if no_sign:
            th["unsigned"] = th["unsigned"] or r["at"]
        th["w"] |= w
        th["rows"].append((r, stage))
    out = {}
    for th in threads:
        first = {}
        for r, stage in th["rows"]:
            if stage and stage not in first and not (stage == "대통령 서명" and th["unsigned"]):
                first[stage] = r
        if not first:
            continue
        for r, stage in th["rows"]:
            if r["id"] not in mine:
                continue
            seen = sorted((n for n, f in first.items() if _utc(f["at"]) <= _utc(r["at"]) or f["day"] <= r["day"]), key=lambda n: _utc(first[n]["at"]))
            if not seen:
                continue
            both = {"상원 통과", "하원 통과"} <= set(seen)   # `의회 통과`만으로는 어느 원인지 몰라 다음 절차를 붙이지 않는다
            nxt = "시행" if "대통령 서명" in seen or both and th["unsigned"] and (stage == "대통령 서명" or _utc(r["at"]) >= _utc(th["unsigned"])) else "대통령 서명" if both else "하원 통과" if "상원 통과" in seen else "상원 통과" if "하원 통과" in seen else None
            steps = [[n, _md(_when(first[n]["at"])), int(n == seen[-1])] for n in seen] + ([[nxt, "", 0]] if nxt and nxt not in seen else [])
            if len(steps) > 1:
                out[r["id"]] = steps
    return out


def with_steps(rs, root=None, back=None):
    """줄마다 단계(steps)를 붙인다 — 법안 절차(bill_steps)가 있으면 그것, 없으면 뒤에 오는 가장 가까운 일정 하나(next_plan). 카드의 단계 줄과 같은 꼴 [[이름, 날짜, 0 · 1 · 2(다음 일정)], …].
    back = 날짜(rs 의 첫날보다 앞) — 주면 그날부터 rs 첫날 전까지의 미국 글 줄도 단계를 세는 데 쓴다(기간보다 먼저 시작한 법안의 앞 단계). 답은 rs 의 줄에만 붙인다."""
    cal = plans(root)
    us = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ref", "quick_ref.json"), encoding="utf-8"))["us"]
    names = {p["sym"]: (us.get(p["sym"]) or {}).get("ko") or PLAN_NAME_MORE.get(p["sym"], p["sym"]) for p in cal if p["kind"] == "EARNINGS"}
    keys = {market_of(r.get("from") or r["sym"]) for r in rs}
    more = [r for k in ("us", "SMH") for f in (articles, broadcasts, us_news) for r in f(k, min(r["day"] for r in rs), max(r["day"] for r in rs), root)] if rs and "kr" in keys else []   # 미국 법안의 단계는 미국 줄에서 센다
    if rs and back and back < (first := min(r["day"] for r in rs)):
        end = (dt.date.fromisoformat(first) - dt.timedelta(days=1)).isoformat()
        more += [r for k in ("us", "SMH") for f in (articles, broadcasts, us_news) for r in f(k, back, end, root)]
    bills = bill_steps(rs, more)
    for r in rs:
        st = bills.get(r["id"]) or [p for p in [next_plan(r, cal, names)] if p]
        if st:
            r["steps"] = st
    return rs


# ---------------------------------------------------------------- 줄 꼴 약속 — 장부에 적는 한 줄의 칸과 검사
KINDS = ("판정", "공시", "증권사", "발언", "뉴스", "방송", "수급", "경제 지표", "증시 데이터")
ROW = ("market", "key", "layer", "kind", "lines", "at", "day", "text", "dir", "how", "from", "steps", "id", "rec", "verdict", "q", "qs", "rank")
LINE_FORM = re.compile(r"[ABCN][0-9①-⑫]+(-[0-9]+)?[a-c]?( .+)?")   # 지도 줄 번호 — `A9-1` · `C⑩-2` · `B3-2b` · `A8-3 자산 매각`
LINE_ELSE = ("여럿", "갈림", "재료 아님")


def known_key(key):
    """장부의 대상 열쇠인가 — 시장(`us` · `kr`) · 분류표의 업종 열쇠(한국은 앞에 `KR:`) · 이름표의 종목 열쇠(한국은 `005930.KS` 꼴)."""
    import taxonomy
    code = key[3:] if key.startswith("KR:") else key
    return key in MARKET_WHO or code in taxonomy.SECTORS or code in taxonomy.RECORD_SUBS or key in _ref(market_of(key))


def row_lines(r):
    """그 줄의 지도 줄 번호들 — 하나로 정해졌으면 하나, 미국 뉴스 분류처럼 후보만 있으면 후보 전부, 없으면 빈 것."""
    if r.get("line") or r.get("mline"):
        return (r.get("line") or r.get("mline"),)
    if r.get("mlines") or r.get("lines"):
        return tuple(r.get("mlines") or r.get("lines"))
    if r["kind"] == "증권사" and r.get("firm"):
        return ("C③" if r.get("pt") != r.get("pt_prior") else "C②",)
    return ()


def row_shape(r):
    """읽은 줄 → 약속한 꼴(ROW 의 칸만). layer = 그 재료의 층(대상의 종류 · 종목 판정의 업계 줄은 업종) · q = 이유 질문 번호(하나로 정해질 때) · qs = 후보 · rank = 질문의 순위."""
    key = r.get("from") or r["sym"]
    lines = row_lines(r)
    qs = () if r["kind"] == "판정" else mm.line_questions(lines, (r.get("text") or "") + (r.get("title") or ""), r.get("rec"), r.get("how"))
    q = qs[0] if len(qs) == 1 else None
    return {"market": market_of(key), "key": key, "layer": r.get("layer") or target(key)["kind"], "kind": r["kind"], "lines": list(lines), "at": r.get("at"), "day": r["day"],
            "text": r.get("text"), "dir": r.get("dir"), "how": r.get("how"), "from": r.get("from") or r.get("origin"), "steps": r.get("steps") or [], "id": r["id"], "rec": r.get("rec"),
            "verdict": r.get("verdict"), "q": q, "qs": list(qs), "rank": mm.QUESTIONS[q][1] if q else None}


def row_check(rs):
    """약속한 꼴의 줄들 → 어긋난 곳 [(id, 무엇이 어긋났나)]. 빈 목록이면 통과."""
    bad, seen = [], set()
    for r in rs:
        why = []
        if tuple(r) != ROW:
            why.append("칸이 약속과 다름")
        if not known_key(r["key"]) or r["market"] != market_of(r["key"]):
            why.append(f"대상 열쇠 · 시장({r['key']} · {r['market']})")
        if r["layer"] not in ("시장", "업종", "종목"):
            why.append(f"층({r['layer']})")
        if r["kind"] not in KINDS:
            why.append(f"종류({r['kind']})")
        if any(not (LINE_FORM.fullmatch(x) or x in LINE_ELSE) for x in r["lines"]):
            why.append(f"지도 줄({r['lines']})")
        if mc.session(r["market"], r["day"]) is None:
            why.append(f"받는 거래일이 휴장({r['day']})")
        if r["kind"] != "판정" and (not r["at"] or trade_day(r["at"], r["market"]) > r["day"]):
            why.append(f"나온 때가 받는 거래일보다 뒤({r['at']} · {r['day']})")
        if not r["text"] or not r["id"]:
            why.append("글 · 열쇠가 빔")
        if r["dir"] not in ("▲", "▼", None):
            why.append(f"방향({r['dir']})")
        if any(len(s) != 3 or s[2] not in (0, 1, 2) for s in r["steps"]):
            why.append("단계 꼴")
        if (r["kind"] == "판정") != bool(r["verdict"]):
            why.append("판정 칸")
        if any(x not in mm.QUESTIONS for x in r["qs"]) or r["q"] != (r["qs"][0] if len(r["qs"]) == 1 else None) or r["rank"] != (mm.QUESTIONS[r["q"]][1] if r["q"] else None):
            why.append("질문 칸")
        if (r["key"], r["id"]) in seen:
            why.append("같은 대상에 같은 열쇠가 두 번")
        seen.add((r["key"], r["id"]))
        bad += [(r["id"], w) for w in why]
    return bad


def main():
    """종목 · 기간을 받아 재료 줄을 한 줄씩 보여 준다(--json 이면 JSON 줄)."""
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sym, d0, d1 = args[0], args[1], args[2] if len(args) > 2 else args[1]
    if "--check" in sys.argv:   # 줄 꼴 약속 검사 — 어긋난 곳을 한 줄씩 · 끝에 셈
        if not known_key(sym):
            sys.exit(f"{sym}: 장부의 대상 열쇠가 아님")
        rs = [row_shape(r) for r in with_steps(rows(sym, d0, d1))]
        bad = row_check(rs)
        for i, why in bad:
            print(i, "|", why)
        print(f"{sym} {d0} ~ {d1}: {len(rs)}줄 · 어긋난 곳 {len(bad)}")
        sys.exit(1 if bad else 0)
    for r in with_steps(layered(sym, d0, d1, down="--down" in sys.argv) if "--layers" in sys.argv else rows(sym, d0, d1)):
        if "--json" in sys.argv:
            print(json.dumps(r, ensure_ascii=False))
        else:
            print(r["day"], (r.get("layer") or "") + r["kind"], r["dir"] or "·", (r["at"] or "")[:16], r["text"][:90], "|", (r.get("how") or "")[:60], *([" → ".join(f"{n} {d}".strip() for n, d, _ in r["steps"])] if r.get("steps") else []))


if __name__ == "__main__":
    main()
