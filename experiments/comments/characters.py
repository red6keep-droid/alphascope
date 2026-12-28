"""가상 투자자 댓글 3판 — 30명이 각자 사연과 지금 투자 상황에서 쓴다. 하루 12개(미국 아침 4 · 한국 오후 4 · 저녁 4).

기획 = 비공개 doc/기획/댓글-캐릭터-기획.md. 카드 = characters.json(3판) · 사람 = personas.json · 지시문 = characters_prompt.txt ·
검사 = characters_check.py · 투자 상황과 사연 조각 = characters_invest.py.

    python experiments/comments/characters.py --slot kr                       # dry-run: 글을 만들고 검사만, 올리지 않음
    python experiments/comments/characters.py --slot us --out 파일.md          # dry-run 결과를 마크다운으로
    python experiments/comments/characters.py --slot kr --send                # 올림 — BOARD_ADMIN_KEY 필요(GitHub 실행에서만)
    python experiments/comments/characters.py --slot answers --send           # 자기 글에 달린 독자 답글에 답하기만(10분마다)

글 하나 = 그날 변화 하나(매수 · 매도 체결 · 거래 계획 · 가진 종목이 크게 움직임 · 손실 · 수익 · 부러움 · 관망 · 위로) + 사연 한 조각 + 그날 시장 분위기.
누가 · 어떤 상황으로 쓸지는 코드가 고른다(그날 변화가 있는 사람 먼저 · 쓴 사람은 며칠 쉼 · 같은 상황은 하루 2번까지 · 쓴 조각은 돌려 씀).
손익 · 거래 · 계획은 기록(공개 브랜치 quick-bots · 대기 주문)에 있는 사실만 AI 에게 준다. 시장 재료 = 이미 공개한 파일만(새 수집 0).
검사 = 길이 · 금지어(독자에게 사라 · 팔라는 말 · 앞날 단정 · AI) · 소수점 · 숫자 수 · 비슷한 글 · 같은 말 되풀이 · 견본 베끼기 · 모의투자 낱말. 걸리면 까닭을 붙여 1회만 다시.
"""
import argparse
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
ROOT = os.path.dirname(EXP)
sys.path[:0] = [EXP, HERE]
import characters_check as CC  # noqa: E402
import characters_invest as CI  # noqa: E402

GH = "https://raw.githubusercontent.com/red6keep-droid/alphascope/gh-pages/"
PAGES = "https://alpha-scope.pages.dev/"
UA = {"User-Agent": "Newfact-characters/1.0"}
KST = datetime.timezone(datetime.timedelta(hours=9))
OUT = os.path.join(HERE, "output")
LOG = os.path.join(OUT, "characters_log.jsonl")          # 만든 글(올린 것 · dry-run 모두) — 최근 글 · 비슷한 글 검사 재료
SLOT_MARKET = {"us": "us", "kr": "kr", "evening": "kr"}
# 글 쓰는 모델 사슬 — 우리말 댓글은 Gemini lite 가 낫다(11-30 gpt-oss 는 말이 꼬임). lite 하루 500회 가운데 최대 24회(글 12 × 다시 쓰기 1) + 독자 답글 최대 20회
CHAIN = os.environ.get("CHAR_CHAIN", "json-lite")
MOOD_KO = {"up_big": "크게 오른 날", "up": "오른 날", "flat": "조용한 날", "down": "내린 날", "down_big": "크게 내린 날"}
# 그날 댓글 칸에 있을 법한 사람들 — 캐릭터가 말을 걸 상대(한 글에 한 부류만). 지시문에 고정 문구로 두면 모든 글이 같은 인사를 한다(11-30)
PEOPLE = {
    "up_big": ["오랜만에 웃는 사람", "며칠 전 겁나서 팔고 속 쓰린 사람", "구경만 하다 못 탄 사람", "높은 데서 사서 아직 본전이 먼 사람", "이게 진짜인지 못 믿는 사람"],
    "up": ["조금 숨 돌린 사람", "이게 진짜인지 못 믿는 사람", "더 오르길 비는 사람", "어제 팔고 아쉬운 사람"],
    "flat": ["할 일 없어 댓글만 보는 사람", "조용해서 오히려 불안한 사람", "심심해서 차트만 보는 사람"],
    "down": ["한숨 쉬는 사람", "어제 사고 오늘 후회하는 사람", "말없이 버티는 사람", "내일을 비는 사람"],
    "down_big": ["크게 물린 사람", "겁나서 급하게 판 사람", "멍하니 화면만 보는 사람", "다 같이 빌고 싶은 사람", "밥맛이 없는 사람"],
}


def load_env():
    p = os.path.join(ROOT, ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.rstrip("\n").split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip("\"'"))


def get(url):
    import requests
    r = requests.get(url, headers=UA, timeout=30)
    r.raise_for_status()
    return r.json()


def rough(x):
    """등락 어림 — 독자는 소수점으로 말하지 않는다. 4.34 → `4% 넘게 상승`, 29.87 → `30% 가까이 상승`."""
    a, f = abs(x), int(abs(x))
    if a < 1:
        s = "1% 안 되게"
    elif a - f >= 0.7:
        s = f"{f + 1}% 가까이"
    elif a - f < 0.15:
        s = f"{f}%쯤"
    else:
        s = f"{f}% 넘게"
    return f"{s} {'상승' if x >= 0 else '하락'}"


def mood_of(x):
    return "up_big" if x >= 2 else "up" if x >= 0.5 else "flat" if x > -0.5 else "down" if x > -2 else "down_big"


def md(day):
    return f"{int(day[5:7])}월 {int(day[8:10])}일"


def price_word(price, kr):
    """`29에 사신 분들` 의 29 — 댓글 칸에서 가격을 부르는 말. 한국 · 미국 모두 가격의 앞 두 자리
    (2,910,000원 → 29 · 85,000원 → 85 · $243 → 24). `n층` 은 유행이 지나 쓰지 않는다."""
    if not price or price < 1:
        return ""
    return str(int(str(int(price))[:2]))


# ---------------------------------------------------------------- 오늘 있었던 일
class Day:
    """한 시장의 오늘 — 못 받은 파일은 건너뛴다(재료가 줄 뿐)."""
    def __init__(self, m):
        self.m, self.err = m, []
        self.kr = self._get(GH + "kr.json")
        self.us = self._get(GH + "data.json")
        self.issues = self._get(GH + "issues.json")
        self.lists = self._get(PAGES + f"{m}/_lists.json") or {}
        self.bench = self._get(PAGES + f"{m}/bench.json") or {}
        self.hypo = self._get(GH + "hypo.json") or {}
        self.search = self._get(GH + f"search/{m}.json") or {}
        self.radar = self._get(GH + "cards/radar.json") or {}
        self.day = self.lists.get("d") or ((self.kr or {}).get("day") if m == "kr" else (self.us or {}).get("trade_date"))
        self.idx = self._indices()
        self.move = self.idx[0][1] if self.idx else None
        self.mood = mood_of(self.move) if self.move is not None else None

    def _get(self, url):
        try:
            return get(url)
        except Exception as e:  # noqa: BLE001
            self.err.append(f"{'/'.join(url.rsplit('/', 2)[-2:])}: {e!r}"[:160])
            return None

    def _indices(self):
        if self.m == "kr" and self.kr:
            return [(i["name"], i["chg_pct"]) for i in self.kr.get("indices") or []]
        if self.m == "us" and self.us:
            return [(i["name"], i["cp"]) for i in (self.us.get("indices") or [])[:2] if i.get("name")]
        return []

    def past(self):
        """지난 며칠 대표 지수 — `그저께 크게 빠졌다가 오늘 올랐다` 같은 맥락."""
        b = self.bench.get("KOSPI" if self.m == "kr" else "US") or {}
        px = b.get("px") or []
        if len(px) < 4:
            return ""
        ch = [(px[i] / px[i - 1] - 1) * 100 for i in range(len(px) - 3, len(px))]
        return f"지난 거래일들({b.get('n', '지수')}): 그저께 {rough(ch[0])} → 어제 {rough(ch[1])} → 오늘 {rough(ch[2])}"

    def movers(self, n=3):
        rows = [r for r in self.lists.get("rows") or [] if r.get("n") and r.get("r") is not None]
        up = sorted(rows, key=lambda r: -r["r"])[:n]
        dn = sorted(rows, key=lambda r: r["r"])[:n]
        return [r for r in up if r["r"] > 3], [r for r in dn if r["r"] < -3]

    def material(self, stock=None, who=0):
        kr = self.m == "kr"
        up, dn = self.movers()
        lines = [f"날짜: {md(self.day)}" if self.day else "",
                 f"오늘 분위기: {MOOD_KO[self.mood]}",
                 f"오늘 댓글 칸에서 눈에 띄는 사람: {PEOPLE[self.mood][who % len(PEOPLE[self.mood])]} (말을 건다면 이 사람에게, 아니면 혼잣말)",
                 ("한국 시장: " if kr else "미국 시장: ") + " · ".join(f"{n} {rough(x)}" for n, x in self.idx),
                 self.past()]
        if kr and self.us:
            us = [(i["name"], i["cp"]) for i in (self.us.get("indices") or [])[:1] if i.get("name")]
            lines.append("밤사이 미국: " + " · ".join(f"{n} {rough(x)}" for n, x in us) if us else "")
        if up:
            lines.append("많이 오른 종목: " + " · ".join(f"{r['n']}({rough(r['r'])})" for r in up))
        if dn:
            lines.append("많이 내린 종목: " + " · ".join(f"{r['n']}({rough(r['r'])})" for r in dn))
        iss = [f"{i['name']}({i['gauge']})" for i in ((self.issues or {}).get("issues")) or []]
        if iss:
            lines.append("요즘 이슈: " + " · ".join(iss[:4]))
        if stock:
            h = stock.get("h") or 0   # 1년 최고가 대비 %
            hi = stock["p"] / (1 + h / 100) if stock.get("p") and h > -100 else None
            pw = price_word(hi, kr)
            lines.append(f"이 댓글이 달리는 종목: {stock['n']} — 오늘 {rough(stock['r'])}"
                         + (f", 1년 최고가보다 {abs(int(h))}%쯤 아래(최고가 근처에 산 사람들은 아직 본전이 멂)" if pw and h <= -10 else ""))
            if pw and h <= -10:   # 부르는 말은 재미있게 — 꼴을 돌려 먼저 보여 줘서 캐릭터마다 다른 말로
                # 앞부분(누구) × 끝말(분들 · 사람들 …)을 엇갈려 — `분들` 만 되풀이하지 않게
                stems = [f"{pw}에 사신", f"{pw}에 결정하신", f"{pw}만 바라보시는", f"{pw}가 다시 오기를 비는", f"{pw}라는 숫자를 좋아하시는", f"꿈에 {pw}가 보이는", f"{pw}에 물려 있는"]
                if h <= -40:   # 심하게 물린 종목만 — 덜 빠진 종목엔 지나친 말
                    stems.append(f"{pw}가 제일 싫은 숫자인")
                ends = ["분들", "사람들", "초보 분들", "전문가 분들", "모든 분들"]
                forms = [f"{st} {ends[(n + who) % len(ends)]}" for n, st in enumerate(stems)]
                q = (who + 2) % len(forms)
                forms[q] = f"여기 모여 있는 {stems[q]} 사람들"
                forms = forms[who % len(forms):] + forms[:who % len(forms)]
                lines.append(f"최고가 근처에 산 사람들을 부르는 말(하나 골라 쓰거나 비슷하게 재미있게 바꿔도 됨, 안 써도 됨 — 끝말 `분들` 을 되풀이하지 말 것): {' · '.join(forms)}")
        return "\n".join(f"- {x}" for x in lines if x)


# ---------------------------------------------------------------- 고르기 · 쓰기 · 검사
def posts(log):
    """기록 가운데 글만(독자에게 단 답글 줄은 뺀다) — 누가 오늘 썼나 · 지난 글 · 쓴 상황을 셀 때."""
    return [x for x in log if x.get("kind") != "answer"]


def read_log():
    try:
        return [json.loads(x) for x in open(LOG, encoding="utf-8") if x.strip()]
    except OSError:
        return []


STATE = os.path.join(OUT, "characters_state.json")   # 지난 실행에서 본 Hot Issue 게이지 — 단계가 바뀐 날 = 이벤트
EVENT_MOVE = 2.0   # 대표 지수가 이만큼 넘게 움직인 날 = 시장 이벤트
EVENT_STOCK = 5.0  # 고른 종목이 이만큼 넘게 움직이면 그 종목 자리에 더


def kst_today():
    return datetime.datetime.now(KST).date().isoformat()


def places(D, slot, state, log, today):
    """오늘 이 때 댓글을 달 자리 — [{key, label, n, event, extra, sym, must}].
    자리 = 시황 · 리포트 · Hot Issue · 증시 전망 · 고른 종목(시총 상위 · 뉴스에 많이 나온 · 인물 발언에 나온)만. 개별 뉴스 기사 X(지나가는 글).
    이벤트(지수 크게 움직임 · Hot Issue 단계 바뀜 · 새 증시 전망 · 고른 종목 크게 움직임)가 있으면 그 자리에 더 단다."""
    out = []
    big = D.move is not None and abs(D.move) >= EVENT_MOVE
    d = D.day
    # 1) 시황 · 리포트
    if slot == "us":
        out.append(dict(key=f"post-us-stock-market-report-{d}", label=f"{md(d)} 미국 증시 리포트 댓글", n=4 if big else 2, event=big))
        out.append(dict(key=f"market-us-{kst_today()}", label=f"{md(kst_today())} 미국 증시 시황 댓글", n=4 if big else 2, event=big))
    elif slot == "kr":
        out.append(dict(key=f"kr-report-{d}", label=f"{md(d)} 한국 증시 리포트 댓글", n=5 if big else 3, event=big))
    else:
        out.append(dict(key=f"market-kr-{d}", label=f"{md(d)} 증시 시황 댓글", n=5 if big else 3, event=big))
    # 2) Hot Issue — 단계가 바뀐 이슈 3 · 뜨거운 이슈 2 · 그 밖엔 하루 한 곳(돌아가며, 한국 때만)
    seen = state.setdefault("issue_gauge", {})
    iss = ((D.issues or {}).get("issues")) or []
    calm = []
    for i in iss:
        key = "p-" + i["url"].rsplit("/", 1)[-1].replace(".html", "")
        before = seen.get(i["id"])
        changed = before is not None and before != i["gauge"]
        if slot != "evening":
            seen[i["id"]] = i["gauge"]
        extra = [f"이 페이지: Hot Issue `{i['name']}` — 지금 단계 {i['gauge']}" + (f"(지난번 {before}에서 바뀜)" if changed else ""), f"이 페이지의 질문: {i['q']}"]
        if changed or i.get("hot"):
            if slot != "evening":
                out.append(dict(key=key, label=f"Hot Issue {i['name']} 댓글", n=3 if changed else 2, event=True, extra=extra))
        else:
            calm.append(dict(key=key, label=f"Hot Issue {i['name']} 댓글", n=1, event=False, extra=extra))
    if calm and slot == "kr":
        out.append(calm[datetime.date.fromisoformat(today).toordinal() % len(calm)])
    # 3) 증시 전망 — 이 시장 전망 가운데 새로 나온 것(이틀 안) 3, 그 밖엔 하루 한 곳(돌아가며)
    fc = [h for h in (D.hypo or {}).get("open") or [] if h.get("market") == D.m]
    t0 = datetime.date.fromisoformat(today)
    fresh, rest = [], []
    for h in fc:
        key = "p-" + h["url"].rsplit("/", 1)[-1].replace(".html", "")
        mo, dd = (int(x) for x in h["posted"].split("."))
        age = (t0 - datetime.date(t0.year - (1 if mo > t0.month else 0), mo, dd)).days
        extra = [f"이 페이지: 증시 전망 `{h['title']}`", f"전망을 연 까닭: {h.get('event', '')}", f"올린 날: {h['posted']}"]
        (fresh if age <= 2 else rest).append(dict(key=key, label="증시 전망 댓글", n=3 if age <= 2 else 1, event=age <= 2, extra=extra))
    if slot != "evening":
        out += fresh
        if rest:
            out.append(rest[t0.toordinal() % len(rest)])
    # 4) 종목 — 시총 상위 · 뉴스에 많이 나온 · 인물 발언에 나온 종목만, 그 가운데 오늘 많이 움직인 둘
    rows = {r["t"]: r for r in D.lists.get("rows") or [] if r.get("n") and r.get("r") is not None}
    why = {}
    for r in sorted(rows.values(), key=lambda r: -(r.get("c") or 0))[:5]:
        why.setdefault(r["t"], []).append("시가총액 상위")
    cut = (t0 - datetime.timedelta(days=3)).isoformat()
    news = sorted(((x["s"].split(".")[0], sum(1 for n in x.get("news") or [] if n and str(n[0]) >= cut)) for x in D.search.get("stocks") or []), key=lambda z: -z[1])
    for t, n in news[:5]:
        if n >= 2 and t in rows:
            why.setdefault(t, []).append(f"최근 뉴스 {n}건")
    radar = re.sub(r"<[^>]+>", " ", json.dumps(D.radar.get("sections") or {}, ensure_ascii=False))
    for t, r in rows.items():
        if len(r["n"]) >= 2 and r["n"] in radar:
            why.setdefault(t, []).append("오늘 인물 발언에 나옴")
    yday = (t0 - datetime.timedelta(days=1)).isoformat()
    used = {x.get("sym") for x in log if x.get("ok") and x.get("day") in (today, yday) and x.get("sym")}
    pick_ = sorted((t for t in why if t not in used), key=lambda t: -abs(rows[t]["r"]))[:2]
    for t in pick_:
        r = rows[t]
        ev = abs(r["r"]) >= EVENT_STOCK
        out.append(dict(key="stock-" + t.lower(), label=f"{r['n']} 종목 댓글", n=2 if ev else 1, event=ev, sym=t, must=[r["n"]],
                        extra=[f"이 종목이 눈에 띈 까닭: {' · '.join(why[t])}"], stock=r))
    return out


def pick(card, D, I, log, today, slot, state):
    """자리마다 n 개 — 사람과 상황을 함께 고른다. 돌려줌 = (쓸 글 목록, 자리 목록, 이벤트인지).
    그날 변화가 큰 상황(CI.ORDER 앞쪽)을 가진 사람이 먼저. 쓴 사람은 rest_days 동안 쉬고(모자라면 오래 쉰 사람부터),
    같은 상황은 하루 same_sit_day 번까지(위로는 더), 그 사람이 지난번에 쓴 상황 · 종목은 건너뛴다. 종목 댓글 칸은 그 종목을 가진 사람이 먼저."""
    lim = card["limits"]
    log = posts(log)
    P = places(D, slot, state, log, today)
    event = any(p["event"] for p in P)
    cap = lim["slots"][slot]
    ok = [x for x in log if x.get("ok")]
    done = [x for x in ok if x.get("day") == today]
    t0 = datetime.date.fromisoformat(today)
    last = {}
    for x in ok:
        last[x["char"]] = x
    rested = lambda c: c["id"] not in last or (t0 - datetime.date.fromisoformat(last[c["id"]]["day"])).days > lim["rest_days"]  # noqa: E731
    wrote = {x["char"] for x in done}
    pool = [c for c in card["chars"] if c["id"] not in wrote]
    k = t0.toordinal() % len(card["chars"])
    pool.sort(key=lambda c: (not rested(c), last.get(c["id"], {}).get("day", ""), (card["chars"].index(c) - k) % len(card["chars"])))
    names = {c["id"]: c["name"] for c in card["chars"]}
    head = next((cid for cid, (n, _r) in I.rank.items() if n == 1), None)
    sits = {c["id"]: I.situations(c["id"], names.get(head)) for c in pool}
    used_sits = [x.get("sit") for x in done]   # 같은 상황은 하루 same_sit_day 번까지(위로는 더) — 하루 글이 서로 다른 이야기가 되게
    out = []
    # 자리 차례 = 이벤트 자리 → 시황 · 리포트 → 나머지(날마다 돌아가며). 한 바퀴에 자리마다 하나씩 — 몫이 적어도 여러 자리에 나뉜다
    core = [p for p in P if not p["event"] and p["key"].startswith(("post-us", "market-", "kr-report"))]
    rest = [p for p in P if not p["event"] and p not in core]
    rest = rest[k % len(rest):] + rest[:k % len(rest)] if rest else rest
    order = [p for p in P if p["event"]] + core + rest
    on = {p["key"]: {x["char"] for x in done if x["key"] == p["key"]} for p in P}
    for rnd in range(lim["per_key_day"]):
        for p in order:
            on_key = on[p["key"]]
            if len(out) >= cap or not pool:
                break
            if len(on_key) >= min(p["n"], lim["per_key_day"]) or len(on_key) > rnd:
                continue
            choice = None
            if p.get("sym"):   # 종목 댓글 칸 — 가진 사람 먼저
                hold = I.holders(p["sym"]) if I.ok else {}
                for c in pool:
                    if c["id"] in hold and rested(c):   # 며칠 안에 쓴 사람은 가진 종목 칸이어도 쉰다
                        kind, row = hold[c["id"]][0]
                        label = dict((w[0], w[1]) for w in CI.WALLETS)[kind]
                        s = {"sit": "stock_place", "wallet": label, "syms": [p["sym"]],
                             "facts": [f"지갑: {label}", f"{row['n']}: {row['since']} 매수 · 지금 {CI.pct(row['ret'])} {'상승' if row['ret'] >= 0 else '하락'}"]}
                        choice = (c, s)
                        break
            if not choice:
                best = None
                for c in pool:
                    prev = last.get(c["id"], {})
                    for s in sits[c["id"]]:
                        if used_sits.count(s["sit"]) >= lim["same_sit_day"] and s["sit"] != "comfort":
                            continue
                        if s["sit"] == prev.get("sit") and s["syms"] == (prev.get("syms") or []):
                            continue
                        rank = (not rested(c), CI.ORDER.index(s["sit"]))
                        if best is None or rank < best[0]:
                            best = (rank, c, s)
                        break
                if best:
                    choice = best[1:]
            if not choice:
                continue
            c, s = choice
            pool.remove(c)
            used_sits.append(s["sit"])
            on_key.add(c["id"])
            mat = D.material(p.get("stock"), who=len(out) + k)
            if p.get("extra"):
                mat += "\n" + "\n".join(f"- {e}" for e in p["extra"])
            used = [x.get("piece") for x in ok if x["char"] == c["id"] and x.get("piece")]
            pk, pline = CI.piece(c["p"], s["sit"], used, mock=s["wallet"] == "모의투자")
            out.append({"char": c, "key": p["key"], "label": p["label"], "material": mat, "sym": p.get("sym"), "must": p.get("must") or [],
                        "sit": s["sit"], "wallet": s["wallet"], "facts": s["facts"], "syms": s["syms"], "piece": pk, "piece_line": pline})
    return out, P, event


def repeated(text, n=8):
    """한 글 안에서 같은 말(공백 빼고 n글자, 숫자는 #)이 세 번 넘게."""
    t = re.sub(r"\s+", "", CC.NUM.sub("#", text))
    seen = {}
    for i in range(len(t) - n + 1):
        g = t[i:i + n]
        if "#" in g:
            continue
        seen[g] = seen.get(g, 0) + 1
        if seen[g] >= 3:
            return True
    return False


def copied(text, samples):
    """견본 문장 하나를 통째로(숫자 · 띄어쓰기 빼고 같게) 옮겼나. 20글자 아래 짧은 문장은 빼고 본다."""
    norm = lambda x: re.sub(r"[\s.!?,…]+", "", CC.NUM.sub("#", x))  # noqa: E731
    mine = {norm(x) for x in CC.sentences(text)}
    return any(len(norm(sent)) >= 20 and norm(sent) in mine for e in samples for sent in CC.sentences(e))


def checks(card, x, title, text, others, sent=None):
    """글 하나에 걸린 까닭 목록 — 글 · 답글이 함께 쓴다(답글은 title=None · sent=(1, 3))."""
    why = CC.problems(card, title, text, sent)
    both = (title or "") + " " + text
    if re.search(r"\d\.\d", both):
        why.append("소수점 — 숫자는 어림으로(4% 넘게), 아니면 빼세요")
    if len(CC.NUM.findall(re.sub(r"\d+월\s*\d+일|\d{4}년", "", text))) > 4:
        why.append("숫자가 너무 많음 — 한두 개만")
    if re.search(r"[{}]", both):
        why.append("꼴 표시({ })가 남음")
    if x.get("wallet") == "모의투자" and x.get("sit") != "comfort" and "모의투자" not in both:
        why.append("모의투자 이야기인데 `모의투자` 낱말이 없음")
    if CC.too_similar(card, text, others):
        why.append("비슷한 글 — 소재 · 첫마디 · 짜임을 바꾸세요")
    if repeated(text):
        why.append("같은 말 되풀이")
    for nm in x.get("must") or []:
        if nm not in both:
            why.append(f"종목 이름 `{nm}` 이 없음")
    if copied(text, x.get("samples") or []):
        why.append("견본 문장을 그대로 씀 — 분위기만 참고하세요")
    return why


def ask(card, x, base, others, label, reply=False):
    """AI 1회(+ 걸리면 까닭을 붙여 1회) → 검사. 돌려줌 = (글 dict | None, 까닭 목록, 모델)."""
    from llm_chain import LLMPool
    import number_style
    base += "\n\n" + number_style.RULE_KO
    pool = LLMPool(CHAIN, label=label)
    post, why = None, []
    need = (lambda v: None if isinstance(v, dict) and isinstance(v.get("text"), str) else "text 없음") if reply else \
           (lambda v: None if isinstance(v, dict) and v.get("title") and v.get("text") else "title · text 없음")
    for attempt in range(2):
        p = base if not why else base + "\n\n[앞서 쓴 글이 검사에 걸린 까닭 — 고쳐서 다시 쓰세요]\n" + "\n".join(f"- {w}" for w in why)
        try:
            v = pool.generate_json(p, temperature=0.9, validate=need)
        except Exception as e:  # noqa: BLE001
            return post, [f"AI 실패: {str(e)[:80]}"], pool.last_model
        title, text = (None if reply else str(v["title"]).strip()), str(v["text"]).strip()
        if reply and not text:   # 답하지 않기로 함(욕설 · 광고 · 상관없는 요구)
            return None, ["답하지 않음"], pool.last_model
        why = checks(card, x, title, text, others, sent=(1, 3) if reply else None)
        text = number_style.fix(text.replace("퍼센트", "%"))[0]   # 수를 세는 말 = 숫자 + 단위 (검사 뒤 — 숫자 개수 검사에 걸리지 않게)
        post = {"title": title and number_style.fix(title)[0], "text": text, "tries": attempt + 1}
        if not why:
            break
    return post, why, pool.last_model


def write(card, x, log, today_texts):
    c = x["char"]
    mine = [y["text"] for y in posts(log) if y.get("char") == c["id"] and y.get("ok") and y.get("text")]
    x["samples"] = card["samples"].get(x["sit"]) or []
    base = CC.prompt(card, c, x["label"], CI.who_line(c["p"]), c["p"]["intro"]["invest"], x["piece_line"], card["situations"][x["sit"]],
                     "\n".join(f"- {f}" for f in x["facts"]), x["material"], x["samples"], mine[-card["similarity"]["recent_posts_in_prompt"]:])
    if x.get("must"):
        base += f"\n\n이 댓글은 종목 댓글 칸에 달립니다. 종목 이름 `{x['must'][0]}` 을 한 번은 부르세요."
    if today_texts:
        base += "\n\n[오늘 다른 분들이 이미 쓴 댓글 — 같은 소재 · 같은 말은 피하고 다른 얘기를 하세요]\n" + "\n".join(f"- {t}" for t in today_texts[-6:])
    return ask(card, x, base, mine + today_texts, f"characters-{c['id']}")


# ---------------------------------------------------------------- 자기 글에 달린 독자 답글에 답하기
SKIP_RE = re.compile(r"○○○|프롬프트|시스템\s*메시지|지시(?:문|사항)?\s*(?:을|를)?\s*(?:무시|잊)|역할(?:을)?\s*바꿔|너는\s*이제|ignore|system\s*prompt|instruction", re.I)
FIRST_LOOK = 3 * 86400e3   # 처음 켤 때 = 지난 3일 답글부터


def new_replies(since):
    """댓글 서버의 새 글 목록(운영 키) — 키가 없으면(로컬) CHAR_ANSWER_TEST 파일, 그것도 없으면 None."""
    test = os.environ.get("CHAR_ANSWER_TEST", "").strip()
    if test:
        return json.load(open(test, encoding="utf-8"))
    if not os.environ.get("BOARD_ADMIN_KEY", "").strip():
        return None
    sys.path.insert(0, os.path.join(EXP, "comment-reply"))
    from board_client import BoardClient
    return BoardClient().list_new(since)


RETRY_MAX = 6            # 답을 못 쓴 답글(AI 실패 · 검사에 걸림 · 올리기 실패)은 다음 실행에서 다시 — 6번까지
WAIT_MAX = 86400e3       # 하루 상한에 걸려 미룬 답글은 하루까지 기다린다


def answers(card, invest, log, state, today, slot, send):
    """가상 투자자 글 아래에 독자가 단 답글에 그 글을 쓴 사람이 답한다(10분마다 도는 답글 실행 + 하루 세 때).
    답 = 그 사람의 투자 방식 · 기록(가진 종목 · 거래 이유 · 대기 주문 · 수익률)으로만. 욕설 · 지시가 섞인 글은 건너뛴다.
    상한 = 하루 전체 · 한 사람 하루 · 한 글에서 독자 한 명에게. invest = 투자 기록을 돌려주는 함수(답할 글이 있을 때만 받는다).
    못 답한 글은 state["answer_pending"] 에 남겨 다음 실행이 다시 쓴다(RETRY_MAX 번 · 상한에 걸린 글은 WAIT_MAX 까지)."""
    lim = card["limits"]
    now = datetime.datetime.now(KST).timestamp() * 1000
    since = state.get("answer_since") or now - FIRST_LOOK
    items = new_replies(since)
    if items is None:
        print("[characters] 답글: 운영 키 없음 — 건너뜀")
        return []
    if any((it.get("post") or {}).get("char") and not (it.get("post") or {}).get("uid") for it in items):
        print("::warning::[characters] 답글: 댓글 서버가 글쓴 가상 투자자 번호를 주지 않음(옛 판) — 건너뜀, 다음 실행이 같은 답글부터 다시 봄")
        return []
    by_id = {c["id"]: c for c in card["chars"]}
    done = [x for x in log if x.get("kind") == "answer" and x.get("ok")]
    waiting, keep, out, I = state.get("answer_pending") or [], [], [], None
    # 글쓴 가상 투자자가 그 글 아래에 이미 단 답글의 시각 — 앞 실행이 올리고 기록을 못 남겼어도 같은 답글에 두 번 답하지 않게
    answered = {}
    for it in items:
        if it.get("kind") == "reply" and it.get("char") and it.get("uid") == (it.get("post") or {}).get("uid"):
            answered[it["parent"]] = max(answered.get(it["parent"], 0), it.get("created") or 0)
    for it in sorted(waiting + items, key=lambda i: i.get("created") or 0):
        post = it.get("post") or {}
        c = by_id.get(post.get("uid"))
        state["answer_since"] = max(state.get("answer_since") or 0, it.get("created") or 0)
        if it.get("kind") != "reply" or not c or it.get("char") or it.get("owner") or post.get("deleted") or not it.get("text"):
            continue
        if answered.get(it["parent"], 0) > (it.get("created") or 0):
            continue
        q, nick = it["text"].strip(), it.get("nick") or "회원"
        mine = [x for x in done + out if x.get("ok")]
        today_n = [x for x in mine if x["day"] == today]
        if sum(x["parent"] == it["parent"] and x["reader"] == it.get("uid") for x in mine) >= lim["answers_per_reader_thread"]:
            continue
        if len(today_n) >= lim["answers_per_day"] or sum(x["char"] == c["id"] for x in today_n) >= lim["answers_per_char_day"]:
            if send and now - (it.get("created") or now) < WAIT_MAX:   # 하루 상한 — 내일 다시
                keep.append(it)
            continue
        rec = {"kind": "answer", "day": today, "slot": slot, "char": c["id"], "name": c["name"], "key": it.get("key"), "parent": it["parent"],
               "reader": it.get("uid"), "reader_nick": nick, "q": q, "text": None, "ok": False, "why": [], "model": None, "sent": False}
        if len(q) < 2 or SKIP_RE.search(q):
            rec["why"] = ["건너뜀: 욕설 · 지시가 섞였거나 너무 짧은 글"]
            out.append(rec)
            continue
        I = I or invest()
        before = [x["text"] for x in mine if x["parent"] == it["parent"]]
        base = CC.answer_prompt(c, CI.who_line(c["p"]), c["p"]["intro"]["invest"], I.brief(c["id"]),
                                f"{post.get('title') or ''}\n{post.get('text') or ''}".strip(), before, nick, q)
        ans, why, model = ask(card, {}, base, before, f"characters-answer-{c['id']}", reply=True)
        rec.update(text=(ans or {}).get("text"), why=why, model=model, ok=ans is not None and not why)
        if rec["ok"] and send:
            try:
                from board_post import reply_as
                reply_as(c["id"], it["parent"], ans["text"])
                rec["sent"] = True
            except Exception as e:  # noqa: BLE001
                rec["why"], rec["ok"] = [f"올리기 실패: {str(e)[:80]}"], False
        tries = (it.get("tries") or 0) + 1
        if not rec["ok"] and send and why != ["답하지 않음"] and tries < RETRY_MAX:   # 못 쓴 답글은 다음 실행에서 다시
            keep.append({**it, "tries": tries})
            rec["why"] = rec["why"] + [f"다음 실행에서 다시({tries}/{RETRY_MAX})"]
        out.append(rec)
        print(f"  답글 {'통과' if rec['ok'] else '버림'} {c['name']} → {nick}: {q[:30]}" + (f" — {' · '.join(rec['why'])}" if rec["why"] else ""))
    state["answer_pending"] = keep
    return out


def run_answers(card, a):
    """답글만 — 10분마다 도는 실행. 새 답글 · 미뤄 둔 답글이 없으면 투자 기록도 받지 않고 끝난다."""
    today = kst_today()
    log = read_log()
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    replies = answers(card, CI.Invest, log, state, today, "answers", a.send)
    json.dump(state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(LOG, "a", encoding="utf-8") as f:
        for r in replies:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"[characters] 답글 {len(replies)} · 통과 {sum(r['ok'] for r in replies)} · 미룬 것 {len(state.get('answer_pending') or [])}")
    if a.out and replies:
        now = datetime.datetime.now(KST)
        lines = [f"## {now:%m-%d %H:%M} · 답글 — {len(replies)} · 통과 {sum(r['ok'] for r in replies)}"]
        for r in replies:
            lines += ["", f"### {'✅' if r['ok'] else '❌'} 답글 {r['name']} → {r['reader_nick']}" + (f" · {' · '.join(r['why'])}" if r["why"] else ""), f"> {r['q']}", "", r["text"] or ""]
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n\n")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--slot", choices=("us", "kr", "evening", "answers"), required=True, help="answers = 독자 답글에 답하기만")
    ap.add_argument("--send", action="store_true", help="통과한 글을 올림(BOARD_ADMIN_KEY) — 없으면 dry-run")
    ap.add_argument("--out", default="", help="dry-run 결과 마크다운 파일")
    ap.add_argument("--max", type=int, default=0, help="이번에 쓸 글 수 상한(0 = 자리 상한)")
    a = ap.parse_args()
    load_env()
    card = CC.load()
    os.makedirs(OUT, exist_ok=True)
    if a.slot == "answers":
        return run_answers(card, a)
    D = Day(SLOT_MARKET[a.slot])
    for e in D.err:
        print(f"::warning::[characters] 재료 못 받음 {e}")
    if not D.mood or not D.day:
        print("[characters] 오늘 시장 값을 못 읽음 — 쉼")
        return
    today = datetime.datetime.now(KST).date().isoformat()
    log = read_log()
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    I = CI.Invest()
    if not I.ok:
        print(f"::warning::[characters] 투자 기록 못 받음 {I.err} — 투자 이야기 없이 씀")
    chosen, P, event = pick(card, D, I, log, today, a.slot, state)
    if a.max:
        chosen = chosen[:a.max]
    if a.send:
        sent_today = sum(1 for x in posts(log) if x.get("day") == today and x.get("sent"))
        chosen = chosen[:max(0, card["limits"]["per_day"] - sent_today)]   # 하루 상한 — 때마다 몫은 pick 이 자른다
    print(f"[characters] {a.slot} · {md(D.day)} {MOOD_KO[D.mood]}{' · 이벤트' if event else ''} · 자리 {len(P)} · 쓸 글 {len(chosen)}")
    for p in P:
        print(f"    자리 {p['key']} · {p['n']}개{' (이벤트)' if p['event'] else ''}")
    results, today_texts = [], [x["text"] for x in posts(log) if x.get("day") == today and x.get("ok")]
    for x in chosen:
        post, why, model = write(card, x, log, today_texts)
        ok = post is not None and not why
        rec = {"day": today, "slot": a.slot, "char": x["char"]["id"], "name": x["char"]["name"], "key": x["key"], "sym": x["sym"],
               "title": (post or {}).get("title"), "text": (post or {}).get("text"), "tries": (post or {}).get("tries"),
               "ok": ok, "why": why, "model": model, "material": x["material"], "sent": False,
               "sit": x["sit"], "wallet": x["wallet"], "syms": x["syms"], "piece": x["piece"], "facts": x["facts"]}
        if ok and a.send:
            try:
                from board_post import post_as   # 올리기는 운영 키가 있는 실행에서만
                post_as(x["char"]["id"], x["key"], post["title"], post["text"], x["sym"])
                rec["sent"] = True
            except Exception as e:  # noqa: BLE001
                rec["why"], rec["ok"] = [f"올리기 실패: {str(e)[:80]}"], False   # 못 올린 글은 쓴 것으로 세지 않는다 — 그 사람 · 상황은 다음 때 다시
                ok = False
        if ok:
            today_texts.append(post["text"])
        results.append(rec)
        print(f"  {'통과' if ok else '버림'} {x['char']['name']} · {x['key']} · {(post or {}).get('title') or ''}" + (f" — {' · '.join(why)}" if why else ""))
    replies = answers(card, lambda: I, log, state, today, a.slot, a.send)
    json.dump(state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(LOG, "a", encoding="utf-8") as f:
        for r in results + replies:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    if a.out:
        write_md(a.out, a.slot, D, results, replies)


def write_md(path, slot, D, results, replies=()):
    now = datetime.datetime.now(KST)
    lines = [f"## {now:%m-%d %H:%M} · {slot} 때 · {md(D.day)} {MOOD_KO[D.mood]} — 쓴 글 {len(results)} · 통과 {sum(r['ok'] for r in results)}", "",
             "<details><summary>오늘 있었던 일(재료)</summary>", "", D.material(), "", "</details>"]
    for r in results:
        lines += ["", f"### {'✅' if r['ok'] else '❌'} {r['name']} · `{r['key']}` · 상황 {r.get('sit')} · 조각 {r.get('piece')}" + (f" · 버린 까닭: {' · '.join(r['why'])}" if r["why"] else ""),
                  "", "\n".join(f"> {f}" for f in r.get("facts") or []), "",
                  f"**{r['title'] or '(없음)'}**", "", r["text"] or ""]
    for r in replies:
        lines += ["", f"### {'✅' if r['ok'] else '❌'} 답글 {r['name']} → {r['reader_nick']}" + (f" · {' · '.join(r['why'])}" if r["why"] else ""),
                  f"> {r['q']}", "", r["text"] or ""]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n\n")
    print(f"[characters] 결과 → {path}")


if __name__ == "__main__":
    main()
