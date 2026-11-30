"""댓글 캐릭터 글 — 그날 재료에서 쓸 조건이 맞는 캐릭터만, 캐릭터마다 AI 1회 → 검사 → (--send 때만) 운영 주소로 올림.

기획 = 비공개 doc/기획/댓글-캐릭터-기획.md (4절 하루 세 때 · 5절 만드는 법 · 10절 5). 카드 = characters.json, 지시문 · 검사 = characters_check.py.

    python experiments/comments/characters.py --slot kr                       # dry-run: 글을 만들고 검사만, 올리지 않음 → 표준 출력
    python experiments/comments/characters.py --slot us --out 파일.md          # dry-run 결과를 마크다운으로(사용자 확인용 — 비공개 문서에)
    python experiments/comments/characters.py --slot kr --send                # 올림 — BOARD_ADMIN_KEY 필요(GitHub 실행에서만), 하루 공개 상한 지킴

재료 = 이미 공개한 파일만(새 수집 0): gh-pages data.json · kr.json · issues.json · search/{us,kr}.json,
         Cloudflare Pages {us,kr}/_lists.json(간단 종목 목록 — 등락 r · 거래량 평소 대비 v · 평소 하루 움직임 w · 업종 s).
쓸 조건 = 코드(AI 에게 쓸지 묻지 않음, 제6조). 숫자 = 재료에 적힌 값만(검사 ①). 하나라도 걸리면 그 글만 버리고 까닭을 남긴다.

지금 조건을 코드로 낸 캐릭터(2026-11-30 1판): 견줌이 · 실적이 · 물결이 · 엇박이 · 돈길이(한국 외국인) · 소식이 · 이음이.
아직: 기록이(비슷한 날 분포 재료) · 채점이(판정일 재료) · 새싹이(캐릭터 글 답글) — 재료가 정해지면 rule 함수 하나씩.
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
STATE = os.path.join(OUT, "characters_state.json")       # 지난 실행에서 본 값(이슈 단계) — 바뀌었나를 알려고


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


def fmt(x, dec=2):
    """재료에 적는 숫자 — 화면과 같은 모양(소수 둘째 자리까지, 뒤 0 지움)."""
    s = f"{x:,.{dec}f}".rstrip("0").rstrip(".")
    return s


def pct(x):
    return f"{fmt(abs(x))}% {'상승' if x >= 0 else '하락'}"


def md(day):
    return f"{int(day[5:7])}월 {int(day[8:10])}일"


# ---------------------------------------------------------------- 재료 모으기
class Mats:
    """한 실행에서 쓸 공개 파일 묶음 — 못 받은 파일은 None(그 파일을 쓰는 캐릭터만 쉰다)."""
    def __init__(self):
        self.err = []
        self.us = self._get(GH + "data.json")
        self.kr = self._get(GH + "kr.json")
        self.issues = self._get(GH + "issues.json")
        self.search = {m: self._get(GH + f"search/{m}.json") for m in ("us", "kr")}
        self.lists = {m: self._get(PAGES + f"{m}/_lists.json") for m in ("us", "kr")}

    def _get(self, url):
        try:
            return get(url)
        except Exception as e:  # noqa: BLE001
            self.err.append(f"{url.rsplit('/', 2)[-2:]}: {e!r}"[:160])
            return None

    def rows(self, m):
        return ((self.lists.get(m) or {}).get("rows")) or []

    def index_line(self, m):
        if m == "kr" and self.kr:
            return " · ".join(f"{i['name']} {pct(i['chg_pct'])}" for i in self.kr.get("indices") or [])
        if m == "us" and self.us:
            return " · ".join(f"{i['name']} {pct(i['cp'])}" for i in (self.us.get("indices") or [])[:2] if i.get("name"))   # S&P 500 · 나스닥만 — 넷 다 주면 글이 지수 나열이 된다
        return ""

    def day(self, m):
        return (self.lists.get(m) or {}).get("d") or (self.kr or {}).get("day" if m == "kr" else "") or (self.us or {}).get("trade_date")


def cand(char, key, label, lines, score, sym=None, must=(), forbid=(), closer=None):
    """must = 본문 · 제목에 그대로 있어야 할 재료의 이름(종목 · 업종 — 빠지면 뜻이 바뀐다, 11-30 `밤새 미국이 1.66%`),
    forbid = 그날 사실과 어긋나는 말(시장도 같은 쪽인데 `이 종목만`), closer = 사실로 고른 맺음말 꼴."""
    return {"char": char, "key": key, "label": label, "material": "\n".join(f"- {x}" for x in lines if x), "score": score, "sym": sym,
            "must": [m for m in must if m], "forbid": list(forbid), "closer": closer}


def market_move(M, m):
    """그 시장 대표 지수 등락(코스피 · S&P 500)."""
    if m == "kr" and M.kr and M.kr.get("indices"):
        i = M.kr["indices"][0]
        return i["name"], i["chg_pct"]
    if m == "us" and M.us and M.us.get("indices"):
        i = M.us["indices"][0]
        return i.get("name") or "S&P 500", i["cp"]
    return None, None


def vol_median(M, m):
    vs = sorted(r["v"] for r in M.rows(m) if r.get("v") is not None)
    return vs[len(vs) // 2] if vs else 1.0


def stock_key(t):
    return "stock-" + t.lower()


# ---------------------------------------------------------------- 쓸 조건 (characters.json `when`)
def r_volume(c, M, m):
    """물결이 — 거래량이 평소(20일 평균)의 2배 넘게 · 0.5배 아래, 또는 가격 3% 넘게인데 거래량 0.8배 아래."""
    w, out = c["when"], []
    day = M.day(m)
    med = vol_median(M, m)
    quiet = med < 0.7   # 시장 전체 거래량이 평소의 0.7배 아래 = 반장 · 연휴 앞뒤(11-27 미국 반장에 0.5배 아래가 수백 종목) → 적은 쪽 조건은 끔
    iname, imove = market_move(M, m)
    for r in M.rows(m):
        v, x = r.get("v"), r.get("r")
        if v is None or x is None or not r.get("n"):
            continue
        high = v >= w["vol_ratio_high"]
        low = not quiet and v <= w["vol_ratio_low"]
        split = not quiet and abs(x) >= w["move_abs_pct"] and v < w["divergence_vol_ratio_below"]
        if not (high or low or split):
            continue
        same = imove is not None and abs(imove) >= 1 and (imove > 0) == (x > 0)
        closer = "가격과 거래량이 따로 움직인 날이에요." if split else ("시장이 다 같이 움직인 날이에요!" if same else "이 종목만 크게 움직였어요!" if abs(x) >= 3 else None)
        score = max(v, 1 / max(v, 0.01)) + abs(x) / 3
        out.append(cand(c, stock_key(r["t"]), f"{r['n']} 종목 댓글", [
            f"날짜: {md(day)}", f"종목: {r['n']}", f"오늘 등락: {pct(x)}", f"거래량: 평소(20일 평균)의 {fmt(v)}배",
            f"평소 하루 움직임(최근 평균): {fmt(r['w'])}%" if r.get("w") else "",
            f"시장: {M.index_line(m)}",
            (f"시장과 비교: {iname}도 같은 쪽으로 {pct(imove)} — 시장이 다 같이 움직인 날" if same else
             f"시장과 비교: {iname} {pct(imove)} — 이 종목과 시장은 같은 쪽이 아니거나 시장 움직임이 1% 아래") if imove is not None else ""],
            score, r["t"], must=[r["n"]], forbid=["이 종목만", "혼자"] if same else [], closer=closer))
    return out


def r_size(c, M, m):
    """견줌이 — 커 보이는데 평소 움직임 안(오늘 3% 넘게인데 평소 하루 움직임의 0.8 ~ 1.25배) · 작아 보이는데 평소 밖(1.5% 아래인데 평소의 2배 넘게)."""
    w, out = c["when"], []
    lo, hi = w["big_but_ratio_within"]
    day = M.day(m)
    for r in M.rows(m):
        x, u = r.get("r"), r.get("w")
        if x is None or not u or not r.get("n"):
            continue
        ratio = abs(x) / u
        big_normal = abs(x) >= 3 and lo <= ratio <= hi
        small_out = w.get("small_but_outside_range") and abs(x) < 1.5 and ratio >= 2
        if not (big_normal or small_out):
            continue
        out.append(cand(c, stock_key(r["t"]), f"{r['n']} 종목 댓글", [
            f"날짜: {md(day)}", f"종목: {r['n']}", f"오늘 등락: {pct(x)}", f"평소 하루 움직임(최근 평균): {fmt(u)}%",
            f"오늘 움직임 ÷ 평소 움직임: {fmt(ratio, 1)}배", f"거래량: 평소(20일 평균)의 {fmt(r['v'])}배" if r.get("v") is not None else ""],
            (abs(x) if big_normal else ratio), r["t"], must=[r["n"]],
            closer="평소 움직임 안의 날이군." if big_normal else "평소 움직임 밖의 날이군."))
    return out


def r_earnings(c, M, m):
    """실적이 — 다음 실적 발표가 3일 안(정식 종목 검색 색인 ne). 이익 예상 변화 칸은 공개 파일에 없어 아직 안 봄."""
    w, out = c["when"], []
    day = M.day(m)
    if not day:
        return out
    d0 = datetime.date.fromisoformat(day)
    for s in ((M.search.get(m) or {}).get("stocks")) or []:
        ne = s.get("ne")
        if not ne:
            continue
        gap = (datetime.date.fromisoformat(ne) - d0).days
        if not 0 <= gap <= w["earnings_within_days"]:
            continue
        p = s.get("p") or {}
        t = s["s"].split(".")[0]
        out.append(cand(c, stock_key(t), f"{s['n']} 종목 댓글", [
            f"날짜: {md(day)}", f"종목: {s['n']}", f"다음 실적 발표: {md(ne)} ({gap}일 뒤)" if gap else f"다음 실적 발표: {md(ne)} (오늘)",
            f"오늘 등락: {pct(p['chg'])}" if p.get("chg") is not None else "",
            f"최근 1주 · 1달 등락: {pct(p['r']['1w'])} · {pct(p['r']['1m'])}" if (p.get("r") or {}).get("1m") is not None else ""],
            10 - gap, t, must=[s["n"]]))
    return out


def r_split(c, M, m):
    """엇박이 — 한 종목 기술 지표 둘(RSI · MACD)이 서로 다른 쪽일 때(정식 종목 검색 색인 t)."""
    out = []
    day = M.day(m)
    for s in ((M.search.get(m) or {}).get("stocks")) or []:
        t = s.get("t") or {}
        rsi, macd = t.get("rsi"), t.get("macd")
        if not rsi or not macd or rsi[2] == macd[2] or {rsi[2], macd[2]} - {"상승", "하락"}:
            continue
        p = s.get("p") or {}
        tk = s["s"].split(".")[0]
        ma20 = next((x for x in t.get("ma") or [] if x[0] == 20), None)
        out.append(cand(c, stock_key(tk), f"{s['n']} 종목 댓글", [
            f"날짜: {md(day)}", f"종목: {s['n']}", f"오늘 등락: {pct(p['chg'])}" if p.get("chg") is not None else "",
            f"{rsi[0]}: 방향 {rsi[2]} 쪽 (값 {rsi[1]})", f"{macd[0]}: 방향 {macd[2]} 쪽 (값 {macd[1]} — 값의 부호가 아니라 최근 방향)",
            (f"20일선: 주가가 20일선 {'위' if ma20[2] else '아래'}") if ma20 else ""], abs(p.get("chg") or 0), tk, must=[s["n"]]))
    return out


def r_flow(c, M, m):
    """돈길이 — 외국인 코스피 순매수 · 순매도가 3거래일 넘게 이어지거나 방향이 바뀐 날(kr.json figures). 미국 ETF 돈의 흐름은 아직."""
    if m != "kr" or not M.kr:
        return []
    fig = {f["name"]: f for f in M.kr.get("figures") or []}
    streak = next((f for n, f in fig.items() if n.startswith("외국인 코스피 연속")), None)
    if not streak:
        return []
    n, w = int(streak["v"]), c["when"]
    if not (n >= w["streak_days"] or (w.get("flip") and n == 1)):
        return []
    side = "순매도" if "순매도" in streak["name"] else "순매수"
    day1 = fig.get("외국인 순매수 코스피") or {}
    acc = fig.get("외국인 순매수 코스피 20거래일 누적") or {}
    return [cand(c, f"kr-report-{M.kr['day']}", f"{md(M.kr['day'])} 한국 증시 리포트 댓글", [
        f"날짜: {md(streak['day'])}", f"외국인 코스피: {n}거래일 연속 {side}" + (" (방향이 바뀐 첫날)" if n == 1 else ""),
        f"그날 외국인 코스피 순매수: {fmt(day1['v'], 0)}억 원" if day1 else "",
        f"20거래일 누적: {fmt(acc['v'], 0)}억 원" if acc else "", f"시장: {M.index_line('kr')}"], n)]


def r_issue(c, M, m, state):
    """소식이 — Hot Issue 게이지(단계 말)가 지난 실행과 달라진 이슈. 처음 본 이슈는 기록만."""
    out, seen = [], state.setdefault("issue_gauge", {})
    for i in ((M.issues or {}).get("issues")) or []:
        before = seen.get(i["id"])
        seen[i["id"]] = i["gauge"]
        if before is None or before == i["gauge"]:
            continue
        day = (M.kr or {}).get("day") or M.day("kr")
        out.append(cand(c, f"kr-report-{day}", f"{md(day)} 한국 증시 리포트 댓글", [
            f"이슈: {i['name']}", f"단계: {before} → {i['gauge']}", f"이 이슈의 질문: {i['q']}"], 5))
    return out


def r_bridge(c, M, m):
    """이음이 — 밤사이 미국 같은 업종 1.5% 넘게 · 오늘 한국 같은 업종 1% 넘게 움직인 날(한국 실행에서만 — 한국 장이 끝나야 둘 다 있다)."""
    if m != "kr" or not M.us:
        return []
    w, out = c["when"], []
    kr = {}
    for r in M.rows("kr"):
        if r.get("s") and r.get("r") is not None and r.get("c"):
            kr.setdefault(r["s"], []).append(r)
    for s in M.us.get("sectors") or []:
        rows = kr.get(s["name"]) or []
        if len(rows) < 3 or abs(s["cp"]) < w["us_move_abs_pct"]:
            continue
        cap = sum(r["c"] for r in rows)
        k = sum(r["r"] * r["c"] for r in rows) / cap   # 시가총액 무게 평균
        if abs(k) < w["kr_move_abs_pct"]:
            continue
        day = M.day("kr")
        out.append(cand(c, f"kr-report-{day}", f"{md(day)} 한국 증시 리포트 댓글", [
            f"밤사이 미국 {s['name']} 업종(ETF {s['s'] if s.get('s') else ''}): {pct(s['cp'])}".replace("(ETF )", ""),
            f"오늘({md(day)}) 한국 {s['name']} 업종 {len(rows)}종목 시가총액 무게 평균: {pct(k)}",
            f"같은 쪽인가: {'같은 쪽' if (k > 0) == (s['cp'] > 0) else '반대쪽'}", f"한국 시장: {M.index_line('kr')}"], abs(s["cp"]) + abs(k),
            must=[f"미국 {s['name']}", f"한국 {s['name']}"]))
    return out


RULES = {"size_vs_ratio_gap": r_size, "estimate_or_earnings": r_earnings, "volume_or_divergence": r_volume,
         "indicators_split": r_split, "flow_streak_or_flip": r_flow, "us_kr_same_sector": r_bridge}
STATEFUL = {"issue_stage_changed": r_issue}
SLOT_MARKET = {"us": "us", "kr": "kr", "evening": "kr"}


# ---------------------------------------------------------------- 고르기 · 쓰기 · 검사
def read_log():
    try:
        return [json.loads(x) for x in open(LOG, encoding="utf-8") if x.strip()]
    except OSError:
        return []


def pick(card, cands, log, today, slot):
    """자리 상한 · 캐릭터 하루 상한 · 자리(열쇠) 하루 상한 · 같은 종목 이틀 연속 X. 캐릭터마다 점수 높은 것부터 한 개씩 돌아가며."""
    lim = card["limits"]
    done_today = [x for x in log if x.get("day") == today and x.get("ok")]
    by_char = {}
    for x in sorted(cands, key=lambda x: -x["score"]):
        by_char.setdefault(x["char"]["id"], []).append(x)
    yday = (datetime.date.fromisoformat(today) - datetime.timedelta(days=1)).isoformat()
    recent_syms = {x.get("sym") for x in log if x.get("ok") and x.get("day") in (today, yday) and x.get("sym")}
    n_char = {cid: sum(1 for x in done_today if x["char"] == cid) for cid in by_char}
    n_key = {}
    for x in done_today:
        n_key[x["key"]] = n_key.get(x["key"], 0) + 1
    out, cap = [], lim["slots"][slot]
    while len(out) < cap and any(by_char.values()):
        for cid in list(by_char):
            if len(out) >= cap:
                break
            while by_char[cid]:
                x = by_char[cid].pop(0)
                if n_char[cid] >= lim["per_char_day"]:
                    by_char[cid] = []
                    break
                if n_key.get(x["key"], 0) >= lim["per_key_day"] or (x["sym"] and x["sym"] in recent_syms):
                    continue
                out.append(x)
                by_char[cid] = []   # 한 때에 캐릭터 하나는 글 하나 — 같은 캐릭터 두 글이 같은 짜임이 된다(11-30 dry-run). 하루 세 때라 하루 3개까지는 그대로
                n_char[cid] += 1
                n_key[x["key"]] = n_key.get(x["key"], 0) + 1
                if x["sym"]:
                    recent_syms.add(x["sym"])
                break
            if not by_char[cid]:
                del by_char[cid]
    return out


def repeated(text, n=8):
    """한 글 안에서 같은 말(공백 빼고 n글자, 숫자는 #)이 세 번 넘게 — `비교 대상은 없다고 더라고요` 를 네 번 쓴 글(11-30 dry-run)."""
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
    """말투 예시의 문장 하나를 통째로(숫자 · 띄어쓰기 빼고 같게) 옮겼나 — 11-30 물결이가 본보기 문장을 그대로 씀.
    첫마디 · 맺음말 꼴과 같은 문장 · 20글자 아래 짧은 문장은 빼고 본다(말버릇은 일부러 되풀이하는 것)."""
    norm = lambda x: re.sub(r"[\s.!?,…]+", "", CC.NUM.sub("#", x))  # noqa: E731
    # 첫마디 · 맺음말 꼴 = 틀({한쪽} · ~ 자리는 아무 글자)로 — 그 꼴에 뒤 6글자까지 붙은 문장은 말버릇으로 본다
    pats = []
    for x in c["openers"] + c["closers"]:
        parts = [norm(part) for part in re.split(r"\{[^}]*\}|~", x)]
        if sum(len(q) for q in parts) >= 4:   # `{등락}! ` 처럼 거의 빈 꼴은 모든 문장에 맞아 버린다 — 뺀다
            pats.append(re.compile("^" + ".*".join(re.escape(q) for q in parts) + ".{0,6}$"))
    style = lambda k: any(pt.match(k) for pt in pats)  # noqa: E731
    mine = {norm(x) for x in CC.sentences(text)}
    for e in c["examples"]:
        for sent in CC.sentences(e):
            k = norm(sent)
            if len(k) >= 20 and k in mine and not style(k):   # 20글자 아래 = 재료를 옮긴 짧은 문장(거래량은 평소의 n배)
                return True
    return False


def write(card, x, log, today_texts):
    """AI 1회 → 검사. 돌려줌 = (글 dict | None, 까닭 목록)."""
    from llm_chain import LLMPool
    c = x["char"]
    mine = [y["text"] for y in log if y.get("char") == c["id"] and y.get("ok")][-card["similarity"]["recent_posts_in_prompt"]:]
    n_prev = sum(1 for y in log if y.get("char") == c["id"])
    opener = c["openers"][n_prev % len(c["openers"])]   # 돌려 쓰기 — 모델에 맡기면 날마다 같은 첫마디(11-30)
    closer = x.get("closer") or c["closers"][n_prev % len(c["closers"])]
    base = CC.prompt(card, c, x["label"], x["material"], mine) + (
        f"\n\n[이번 글]\n첫마디 꼴: {opener.strip()} · 맺음말 꼴: {closer.strip()} — 꼴만 따르고 {{ }} 자리는 재료 값으로 채웁니다."
        + (f"\n반드시 그대로 쓸 이름: {' · '.join(x['must'])}" if x.get("must") else "")
        + (f"\n이 글에서 쓰면 사실과 어긋나는 말: {' · '.join(x['forbid'])}" if x.get("forbid") else ""))
    pool = LLMPool("comment", label=f"characters-{c['id']}")
    allowed = set(CC.NUM.findall(x["material"] + " " + x["label"]))
    old = [y["text"] for y in log if y.get("char") == c["id"] and y.get("ok")] + today_texts
    post, why = None, []
    for attempt in range(2):   # 검사에 걸리면 까닭을 붙여 한 번만 다시 — 그래도 걸리면 버림(11-30)
        p = base if not why else base + "\n\n[앞서 쓴 글이 검사에 걸린 까닭 — 고쳐서 다시 쓰세요]\n" + "\n".join(f"- {w}" for w in why)
        try:
            v = pool.generate_json(p, temperature=0.6, validate=lambda v: None if isinstance(v, dict) and v.get("title") and v.get("text") else "title · text 없음")
        except Exception as e:  # noqa: BLE001
            return post, [f"AI 실패: {str(e)[:80]}"], pool.last_model
        title, text = str(v["title"]).strip(), str(v["text"]).strip()
        why = CC.problems(card, c, title, text, allowed=allowed)
        if CC.too_similar(card, CC.NUM.sub("#", text), [CC.NUM.sub("#", o) for o in old]):   # 숫자만 다른 같은 문장은 같은 글
            why.append("비슷한 글 — 첫마디 · 짜임을 바꾸세요")
        if repeated(text):
            why.append("같은 말 되풀이")
        if re.search(r"[~{}]", title + text):
            why.append("꼴 표시(~ · { })가 그대로 남음 — 재료 값으로 채우세요")
        for nm in x.get("must") or []:
            if nm not in title + " " + text:
                why.append(f"재료의 이름 `{nm}` 이 빠짐")
        for bad in x.get("forbid") or []:
            if bad in title + " " + text:
                why.append(f"그날 사실과 어긋남 `{bad}`")
        if copied(text, c):
            why.append("말투 예시 문장을 그대로 씀 — 짜임만 따르세요")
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
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    M = Mats()
    m = SLOT_MARKET[a.slot]
    today = datetime.datetime.now(KST).date().isoformat()
    cands, skipped = [], []
    for c in card["chars"]:
        if a.slot not in c["slots"]:
            continue
        rule = c["when"]["rule"]
        if rule in RULES:
            cands += RULES[rule](c, M, m)
        elif rule in STATEFUL:
            cands += STATEFUL[rule](c, M, m, state)
        else:
            skipped.append(c["name"])
    log = read_log()
    chosen = pick(card, cands, log, today, a.slot)
    if a.max:
        chosen = chosen[:a.max]
    if a.send:
        sent_today = sum(1 for x in log if x.get("day") == today and x.get("sent"))
        room = max(0, card["limits"]["per_day_public_start"] - sent_today)   # 공개 시작 = 하루 5개(기획 4절) — 품질 보며 올린다
        chosen = chosen[:room]
    print(f"[characters] {a.slot} · 재료 오류 {len(M.err)} · 후보 {len(cands)} · 고름 {len(chosen)} · 조건 코드 없음: {', '.join(skipped) or '없음'}")
    for e in M.err:
        print(f"::warning::[characters] 재료 못 받음 {e}")
    results, today_texts = [], []
    for x in chosen:
        post, why, model = write(card, x, log, today_texts)
        ok = post is not None and not why
        rec = {"day": today, "slot": a.slot, "char": x["char"]["id"], "name": x["char"]["name"], "key": x["key"], "sym": x["sym"],
               "title": (post or {}).get("title"), "text": (post or {}).get("text"), "ok": ok, "why": why, "model": model,
               "material": x["material"], "sent": False}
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
    json.dump(state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if a.out:
        write_md(a.out, a.slot, results, skipped, M.err, len(cands))


def write_md(path, slot, results, skipped, errs, n_cand):
    now = datetime.datetime.now(KST)
    lines = [f"## {now:%m-%d %H:%M} · {slot} 때 — 후보 {n_cand} · 고름 {len(results)} · 통과 {sum(r['ok'] for r in results)}", ""]
    if skipped:
        lines.append(f"조건 코드가 아직 없는 캐릭터: {', '.join(skipped)}")
    for e in errs:
        lines.append(f"재료 못 받음: {e}")
    for r in results:
        lines += ["", f"### {'✅' if r['ok'] else '❌'} {r['name']} · `{r['key']}`" + (f" · 버린 까닭: {' · '.join(r['why'])}" if r["why"] else ""),
                  f"**{r['title'] or '(없음)'}**", "", r["text"] or "", "", "<details><summary>재료</summary>", "", r["material"], "", "</details>"]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n\n")
    print(f"[characters] 결과 → {path}")


if __name__ == "__main__":
    main()
