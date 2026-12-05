"""댓글 캐릭터 글 2판 — 목적 = 읽는 재미 · 위로(정보 전달 아님). 그날 분위기에 맞는 캐릭터가 하나씩 쓴다.

기획 = 비공개 doc/기획/댓글-캐릭터-기획.md. 카드 = characters.json(2판), 지시문 = characters_prompt.txt, 말투 검사 = characters_check.py.

    python experiments/comments/characters.py --slot kr                       # dry-run: 글을 만들고 검사만, 올리지 않음
    python experiments/comments/characters.py --slot us --out 파일.md          # dry-run 결과를 마크다운으로(사용자 확인용 — 비공개 문서에)
    python experiments/comments/characters.py --slot kr --send                # 올림 — BOARD_ADMIN_KEY 필요(GitHub 실행에서만), 하루 공개 상한

재료 = 이미 공개한 파일만(새 수집 0): gh-pages data.json · kr.json · issues.json, Cloudflare Pages {us,kr}/_lists.json · bench.json.
재료는 `오늘 있었던 일` 참고용 — 분위기(크게 오른 · 오른 · 조용한 · 내린 · 크게 내린 날) · 지수 어림 · 지난 며칠 · 많이 움직인 종목 · 이슈.
숫자는 코드가 어림(소수점 없음)으로 바꿔 준다. 쓸지 말지 = 카드의 moods(그날 분위기)로 코드가 정한다.
검사 = 말투 · 길이 · 금지어(사고팔라는 말 · 앞날 단정 · 자기 매매 · AI · 캐릭터 설정) · 소수점 · 비슷한 글 · 같은 말 되풀이 · 예시 베끼기. 걸리면 까닭을 붙여 1회만 다시.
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

GH = "https://raw.githubusercontent.com/red6keep-droid/alphascope/gh-pages/"
PAGES = "https://alpha-scope.pages.dev/"
UA = {"User-Agent": "Newfact-characters/1.0"}
KST = datetime.timezone(datetime.timedelta(hours=9))
OUT = os.path.join(HERE, "output")
LOG = os.path.join(OUT, "characters_log.jsonl")          # 만든 글(올린 것 · dry-run 모두) — 최근 글 · 비슷한 글 검사 재료
SLOT_MARKET = {"us": "us", "kr": "kr", "evening": "kr"}
# 글 쓰는 모델 사슬 — 우리말 농담 · 위로는 Gemini lite 가 낫다(11-30 gpt-oss 는 말이 꼬임). lite 하루 500회 가운데 최대 40회(글 20 × 다시 쓰기 1)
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
                 "화면 색: 오르면 빨간불, 내리면 파란불" + (" — 오늘은 빨간불" if self.move >= 0.5 else " — 오늘은 파란불" if self.move <= -0.5 else ""),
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


def pick(card, D, log, today, slot, state):
    """자리마다 n 개 — 그날 분위기가 맞는 캐릭터를 돌아가며 붙인다(한 자리에 같은 캐릭터 둘 X).
    평소 = 때 상한(6 · 7 · 7) · 캐릭터 하루 3개. 이벤트가 있는 날 = 상한 1.5배 · 캐릭터 하루 5개."""
    lim = card["limits"]
    P = places(D, slot, state, log, today)
    event = any(p["event"] for p in P)
    cap = int(lim["slots"][slot] * (1.5 if event else 1))
    per_char = lim["per_char_day"] + (2 if event else 0)
    done = [x for x in log if x.get("day") == today and x.get("ok")]
    chars = [c for c in card["chars"] if slot in c["slots"] and D.mood in c["when"].get("moods", [])]
    if not chars:
        return [], P, event
    k = datetime.date.fromisoformat(today).toordinal() % len(chars)
    chars = chars[k:] + chars[:k]
    used = {c["id"]: sum(1 for x in done if x["char"] == c["id"]) for c in chars}
    out, ci = [], 0
    P.sort(key=lambda p: -int(p["event"]))   # 이벤트 자리 먼저
    for p in P:
        on_key = {x["char"] for x in done if x["key"] == p["key"]}
        for _ in range(p["n"] - len(on_key)):
            if len(out) >= cap:
                break
            for _try in range(len(chars)):
                c = chars[ci % len(chars)]
                ci += 1
                if used[c["id"]] < per_char and c["id"] not in on_key:
                    used[c["id"]] += 1
                    on_key.add(c["id"])
                    mat = D.material(p.get("stock"), who=len(out) + k)
                    if p.get("extra"):
                        mat += "\n" + "\n".join(f"- {e}" for e in p["extra"])
                    out.append({"char": c, "key": p["key"], "label": p["label"], "material": mat, "sym": p.get("sym"), "must": p.get("must") or []})
                    break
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


def copied(text, c):
    """말투 예시의 문장 하나를 통째로(숫자 · 띄어쓰기 빼고 같게) 옮겼나. 맺음말 꼴과 같은 문장 · 20글자 아래 짧은 문장은 빼고 본다(말버릇)."""
    norm = lambda x: re.sub(r"[\s.!?,…]+", "", CC.NUM.sub("#", x))  # noqa: E731
    pats = []
    for x in c["openers"] + c["closers"]:
        parts = [norm(part) for part in re.split(r"\{[^}]*\}|~", x)]
        if sum(len(q) for q in parts) >= 4:
            pats.append(re.compile("^" + ".*".join(re.escape(q) for q in parts) + ".{0,6}$"))
    style = lambda k: any(pt.match(k) for pt in pats)  # noqa: E731
    mine = {norm(x) for x in CC.sentences(text)}
    for e in c["examples"]:
        for sent in CC.sentences(e):
            k = norm(sent)
            if len(k) >= 20 and k in mine and not style(k):
                return True
    return False


def write(card, x, log, today_texts):
    """AI 1회(+ 걸리면 까닭을 붙여 1회) → 검사. 돌려줌 = (글 dict | None, 까닭 목록, 모델)."""
    from llm_chain import LLMPool
    import number_style
    c = x["char"]
    mine = [y["text"] for y in log if y.get("char") == c["id"] and y.get("ok")]
    base = CC.prompt(card, c, x["label"], x["material"], mine[-card["similarity"]["recent_posts_in_prompt"]:])
    if x.get("must"):
        base += f"\n\n이 댓글은 종목 댓글 칸에 달립니다. 종목 이름 `{x['must'][0]}` 을 한 번은 부르세요."
    base += "\n\n" + number_style.RULE_KO
    if today_texts:
        base += "\n\n[오늘 다른 단골들이 이미 쓴 댓글 — 같은 소재 · 같은 농담은 피하고 다른 얘기를 하세요]\n" + "\n".join(f"- {t}" for t in today_texts[-6:])
    pool = LLMPool(CHAIN, label=f"characters-{c['id']}")
    post, why = None, []
    for attempt in range(2):
        p = base if not why else base + "\n\n[앞서 쓴 글이 검사에 걸린 까닭 — 고쳐서 다시 쓰세요]\n" + "\n".join(f"- {w}" for w in why)
        try:
            v = pool.generate_json(p, temperature=0.9, validate=lambda v: None if isinstance(v, dict) and v.get("title") and v.get("text") else "title · text 없음")
        except Exception as e:  # noqa: BLE001
            return post, [f"AI 실패: {str(e)[:80]}"], pool.last_model
        title, text = str(v["title"]).strip(), str(v["text"]).strip()
        why = CC.problems(card, c, title, text)   # 숫자 대조는 안 한다(2판 — 어림 · 농담). 소수점만 막는다
        both = title + " " + text
        if re.search(r"\d\.\d", both):
            why.append("소수점 — 숫자는 어림으로(4% 넘게), 아니면 빼세요")
        if len(CC.NUM.findall(re.sub(r"\d+월\s*\d+일", "", text))) > 3:   # 날짜(11월 30일)는 세지 않는다 — 기록이는 날짜부터 꺼낸다
            why.append("숫자가 너무 많음 — 한두 개만, 없어도 됩니다")
        if re.search(r"~[가-힣A-Za-z0-9]", both) or re.search(r"[{}]", both):   # 꼴의 빈칸 표시(~날이군 · {종목})만 — 말끝 `가즈아~~` 는 둔다
            why.append("꼴 표시(~ · { })가 남음 — 채워서 쓰세요")
        if len(CC.sentences(text)) > (6 if c["style"].get("max_sentence_chars", 99) <= 30 else 4):   # 메모 꼴(채점이)은 짧은 문장 여럿
            why.append("너무 김 — 얘기 하나만, 2 ~ 4문장")
        if CC.too_similar(card, text, mine + today_texts):
            why.append("비슷한 글 — 소재 · 첫마디 · 짜임을 바꾸세요")
        if repeated(text):
            why.append("같은 말 되풀이")
        for nm in x.get("must") or []:
            if nm not in both:
                why.append(f"종목 이름 `{nm}` 이 없음")
        if copied(text, c):
            why.append("말투 예시 문장을 그대로 씀 — 분위기만 참고하세요")
        title, text = number_style.fix(title)[0], number_style.fix(text)[0]   # 수를 세는 말 = 숫자 + 단위 (검사 뒤 — 숫자 개수 검사에 걸리지 않게)
        post = {"title": title, "text": text, "tries": attempt + 1}
        if not why:
            break
    return post, why, pool.last_model


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--slot", choices=("us", "kr", "evening"), required=True)
    ap.add_argument("--send", action="store_true", help="통과한 글을 올림(BOARD_ADMIN_KEY) — 없으면 dry-run")
    ap.add_argument("--out", default="", help="dry-run 결과 마크다운 파일")
    ap.add_argument("--max", type=int, default=0, help="이번에 쓸 글 수 상한(0 = 자리 상한)")
    a = ap.parse_args()
    load_env()
    card = CC.load()
    os.makedirs(OUT, exist_ok=True)
    D = Day(SLOT_MARKET[a.slot])
    for e in D.err:
        print(f"::warning::[characters] 재료 못 받음 {e}")
    if not D.mood or not D.day:
        print("[characters] 오늘 시장 값을 못 읽음 — 쉼")
        return
    today = datetime.datetime.now(KST).date().isoformat()
    log = read_log()
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    chosen, P, event = pick(card, D, log, today, a.slot, state)
    json.dump(state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if a.max:
        chosen = chosen[:a.max]
    if a.send:
        sent_today = sum(1 for x in log if x.get("day") == today and x.get("sent"))
        cap = card["limits"]["per_day_public_start"]   # 공개 시작 = 하루 5개(기획 4절)
        share = {"us": 2, "kr": 2, "evening": cap}.get(a.slot, cap)   # 아침 미국 2 · 오후 한국 2 · 저녁 = 남은 것 전부 — 첫 때가 하루 몫을 다 쓰지 않게
        chosen = chosen[:max(0, min(share, cap - sent_today))]
    print(f"[characters] {a.slot} · {md(D.day)} {MOOD_KO[D.mood]}{' · 이벤트' if event else ''} · 자리 {len(P)} · 쓸 글 {len(chosen)}")
    for p in P:
        print(f"    자리 {p['key']} · {p['n']}개{' (이벤트)' if p['event'] else ''}")
    results, today_texts = [], [x["text"] for x in log if x.get("day") == today and x.get("ok")]
    for x in chosen:
        post, why, model = write(card, x, log, today_texts)
        ok = post is not None and not why
        rec = {"day": today, "slot": a.slot, "char": x["char"]["id"], "name": x["char"]["name"], "key": x["key"], "sym": x["sym"],
               "title": (post or {}).get("title"), "text": (post or {}).get("text"), "tries": (post or {}).get("tries"),
               "ok": ok, "why": why, "model": model, "material": x["material"], "sent": False}
        if ok and a.send:
            try:
                from board_post import post_as   # 올리기는 운영 키가 있는 실행에서만
                post_as(x["char"]["id"], x["key"], post["title"], post["text"], x["sym"])
                rec["sent"] = True
            except Exception as e:  # noqa: BLE001
                rec["why"] = [f"올리기 실패: {str(e)[:80]}"]
        if ok:
            today_texts.append(post["text"])
        results.append(rec)
        print(f"  {'통과' if ok else '버림'} {x['char']['name']} · {x['key']} · {(post or {}).get('title') or ''}" + (f" — {' · '.join(why)}" if why else ""))
    with open(LOG, "a", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    if a.out:
        write_md(a.out, a.slot, D, results)


def write_md(path, slot, D, results):
    now = datetime.datetime.now(KST)
    lines = [f"## {now:%m-%d %H:%M} · {slot} 때 · {md(D.day)} {MOOD_KO[D.mood]} — 쓴 글 {len(results)} · 통과 {sum(r['ok'] for r in results)}", "",
             "<details><summary>오늘 있었던 일(재료)</summary>", "", D.material(), "", "</details>"]
    for r in results:
        lines += ["", f"### {'✅' if r['ok'] else '❌'} {r['name']} · `{r['key']}`" + (f" · 버린 까닭: {' · '.join(r['why'])}" if r["why"] else ""),
                  f"**{r['title'] or '(없음)'}**", "", r["text"] or ""]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n\n")
    print(f"[characters] 결과 → {path}")


if __name__ == "__main__":
    main()
