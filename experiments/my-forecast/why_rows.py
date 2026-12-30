"""전망을 적는 화면이 읽는 `오를 만한 · 내릴 만한 이유` 파일 — 대상(종목 · 지수 · 업종)마다 하나 (AI 0 · 새 수집 0).

    python experiments/my-forecast/why_rows.py --data DIR --prev DIR --market kr|us|all [--quick quick_last.json]

--data = 간단 종목 파일 폴더(<DIR>/kr · <DIR>/us — <DIR>/<시장>/_why/<코드>.json 에 쓴다. 지수 ^KS11 → _KS11) · --prev = 지난번 올린 폴더
--quick = 간단 종목 지금 판정(이 실행이 방금 적은 것). 없으면 상태 저장소의 것.
재료(모두 이미 날마다 쌓는 기록)
  종목  카드 판정(정식 = kr-state · nvda-state verdicts, 간단 = quick_last) + 종목 파일의 좋은 소식 · 나쁜 소식 제목 + 큰 흐름 자리 · 일정 + 한국 = 외국인 · 투자자 예탁금 · 지난 분기 실적
  지수  시장 판정 + 큰 흐름 자리 · 일정 · 이슈 단계 + 증시 리포트 `왜 이런 움직임일까?` 카드의 상승팩트 · 하락팩트(cause_market.day_file 의 f 칸)
  업종  그 업계 이름이 붙은 카드 판정 + 시장 판정 · 일정 + 업종에서 시가총액이 가장 큰 종목의 소식 제목
줄 = {k 번호, c 분류, s up|dn, t 고르는 문장, d 날짜, a 위 작은 줄?, b 아래 작은 줄?}. 어느 쪽으로도 볼 수 있는 사실(일정 · 이슈 · 큰 흐름)은 쪽마다 생각 문장으로 한 줄씩 싣는다.
번호 k 는 쪽 · 분류 · 문장으로 정해져 날짜가 바뀌어도 같다. 등록 서버(infra/board fcWhy)는 이 파일에 있는 번호만 받고 글은 이 파일의 것을 적는다 —
고르는 사이에 파일이 바뀌어도 받게 지난번 줄을 o 칸에 KEEP_DAYS 일 둔다.
방향이 없고 생각 문장도 정하지 않은 사실(주주 소송 · 증권사 의견 분포 · 유명 인물 발언)은 싣지 않는다.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import build_materials as B  # noqa: E402
import sectors as S  # noqa: E402

INDEX = {"kr": {"^KS11": "코스피", "^KQ11": "코스닥"}, "us": {"^GSPC": "S&P 500", "^IXIC": "나스닥"}}
NEWS_N, FACT_N, KEEP_DAYS = 3, 5, 2       # 쪽마다 소식 제목 · 시장 카드의 팩트 수 · 지난 줄을 두는 날
PRICE_TALK = re.compile(r"급락|급등|폭락|폭등|약세|강세|반등|특징주|신저가|신고가|최고가|최저가|52주|붕괴|거래 시작|\d+(\.\d+)?%\s?(하락|상승|↓|↑)|주가.{0,12}(하락|상승|반토막)|(하락|상승) (마감|출발)|(하락|상승)$")   # 가격 그 자체를 말하는 제목은 이유가 아니라 결과
ASKING = re.compile(r"\?|까요?$|[는은]가$|(인|한|을|할|된|던|른|운)가$|[가-힣]나$|(이유|전망|투자처|선택|주식|종목|것|점|의미|유통주|배당주|방산주|리티주)[은는]$")      # 묻는 제목은 사실이 아니다
PICKING = re.compile(r"\bvs\b|또는 .+:|더 나은|단 하나의|\d+\s?(선|가지|개 종목)|TOP\s?\d|최고의 .{0,14}주(식)?|(매수|매도|보유|투자|추천|추가)할 |추천|유망주|알아야 할|기억해야 할|주목(받는|할|해야)|매수 적기|매도하라|매수하라|팔지 (않|말)|저평가|고평가|적정 가치|\d+년간 [\d,]+달러|규모 성장 전망|쏠린 관심|관심 집중|투자 전|일정 안내|지지선|저항선", re.I)   # 종목을 고르거나 견주거나 권하는 글 · 값이 싸다 비싸다는 글 · 시장 규모 광고는 일어난 일이 아니다
MARKET_TALK = re.compile(r"코스피|코스닥|증시|주식시장|S&P|나스닥|뉴욕|월가|외국인|기관|개인 투자|수급|금리|연준|FOMC|한국은행|기준금리|국채|환율|원화|달러|물가|CPI|PCE|고용|실업|GDP|경기|성장률|수출|수입|관세|반도체|유가|원유|OPEC|전쟁|휴전|제재|셧다운|예탁금|신용융자|공매도|배당락|밸류업|상법|금투세|거래세")   # 시장 카드의 글 줄 가운데 시장 전체 이야기만
FACT_CAT = {"수급": "큰손 움직임", "경제 지표": "시장 분위기", "증시 데이터": "시장 분위기", "증권사": "전문가 의견"}
ALIAS = {"2차전지": ("2차전지", "배터리"), "원전 · 발전설비": ("발전", "원전"), "인쇄회로기판": ("기판",), "소재": ("소재",)}   # 업종 이름 → 카드의 업계 이름(다를 때만)


def key(s, c, t):
    return hashlib.sha1(f"{s}|{c}|{t}".encode()).hexdigest()[:8]


class Rows:
    """대상 하나의 줄 모음 — 같은 쪽 · 분류 · 문장은 한 번만."""

    def __init__(self):
        self.r = []

    def add(self, s, c, t, d, a="", b=""):
        k = key(s, c, t)
        if t and not any(x["k"] == k for x in self.r):
            self.r.append({"k": k, "c": c, "s": s, "t": t, "d": d, **({"a": a} if a else {}), **({"b": b} if b else {})})

    def verdict(self, c, side, t, d):
        self.add(side, c, t, d, b=f"({B.md(d)}) 데이터 기준")

    def view(self, c, item, d, v):
        """방향 없는 사실 v = (사실, 오를 쪽 생각, 내릴 쪽 생각)."""
        cal = item == "일정"
        for s, t in (("up", v[1]), ("dn", v[2])):
            self.add(s, c, t, d, a=item if cal else f"{item} ({B.md(d)})", b="" if cal else v[0])

    def news(self, s, t, d, src):
        self.add(s, "요즘 일어난 일", t, d, a=f"뉴스 ({B.md(d)})", b=src)

    def out(self):
        return sorted(self.r, key=lambda x: B.CATS.index(x["c"]))


def isolate():
    """상태 저장소는 임시 저장소에 받는다 — 이 실행의 저장소에 `내용 없이 받은` 표시가 남지 않게. 주소 · 열쇠는 이 실행의 것 그대로."""
    get = lambda *a: subprocess.run(["git", "-C", HERE, *a], capture_output=True, text=True).stdout  # noqa: E731
    url, tmp = get("remote", "get-url", "state").strip(), tempfile.mkdtemp(prefix="why-")
    subprocess.run(["git", "init", "-q", tmp], check=True)
    for x in get("config", "--local", "-z", "--get-regexp", r"^(core\.sshcommand|credential\.)").split("\0"):
        if x:
            subprocess.run(["git", "-C", tmp, "config", "--add", *(x.split("\n", 1) + [""])[:2]], check=True)
    B.STATE = url or B.STATE
    B.git = lambda *a: subprocess.run(["git", "-C", tmp, *a], capture_output=True, text=True, encoding="utf-8").stdout


def load(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def lines(text):
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def judged_by_code(m, quick):
    """그 시장의 카드 판정 {코드: [줄]} — 정식 기록의 종목마다 마지막 날, 없는 종목은 간단 종목 지금 판정."""
    path = B.KR_REC if m == "kr" else B.US + "records/verdicts/2026.jsonl"
    year = str(dt.date.today().year)
    h = B.tip("kr-state" if m == "kr" else "nvda-state")
    text = (B.show(h, path.replace("2026", year)) if year != "2026" else "") or B.show(h, path)
    if not text:
        raise RuntimeError(f"{m} 정식 종목 판정을 못 읽음")
    formal, last = {}, {}
    for r in lines(text):
        c = (r.get("sym") or "").split(".")[0]
        if not c or not r.get("label"):
            continue
        if r["date"] > last.get(c, ""):
            last[c], formal[c] = r["date"], []
        if r["date"] == last[c]:
            formal[c].append(r)
    newest = max(last.values())
    by = {c: rs for c, rs in formal.items() if last[c] >= (dt.date.fromisoformat(newest) - dt.timedelta(days=B.NEWS_DAYS)).isoformat()}   # 정식에서 빠진 종목의 옛 줄은 쓰지 않는다
    for r in quick:
        c = (r.get("sym") or r["id"].split("/")[0]).split(".")[0]
        if r["source"] == f"quick-{m}" and r.get("label") and (c not in by or by[c][0].get("source") == r["source"]):
            by.setdefault(c, []).append(r)
    return h, by


def judged(rs):
    """판정 줄 → [(분류, 쪽, 문장, 날짜, 판정 줄)] — 방향이 있고 독자 말로 옮긴 것만."""
    out = []
    for r in rs:
        if r.get("direction") in (1, -1):
            c, t = B.where(r)[0], B.say(r)
            if c and t:
                out.append((c, "up" if r["direction"] == 1 else "dn", t, r["date"], r))
    return out


def news_titles(f, today):
    """종목 파일의 좋은 소식 · 나쁜 소식 → [(쪽, 제목, 날짜, 출처)] — 최근 NEWS_DAYS 일, 쪽마다 NEWS_N. 두 쪽에 다 있는 제목은 방향이 갈린 것이라 뺀다."""
    got = {s: [x for x in ((f or {}).get(k) or {}).get("i") or [] if x.get("t") and x.get("tm")] for s, k in (("up", "good"), ("dn", "bad"))}
    both, out = {x["t"] for x in got["up"]} & {x["t"] for x in got["dn"]}, []
    for s, xs in got.items():
        n = 0
        for x in xs:
            mo, d = map(int, x["tm"].split()[0].split("."))
            day = dt.date(today.year - ((mo, d) > (today.month, today.day)), mo, d)
            if n < NEWS_N and x["t"] not in both and (today - day).days <= B.NEWS_DAYS and not PRICE_TALK.search(x["t"]) and not B.RECAP.search(x["t"]) and not ASKING.search(x["t"]) and not PICKING.search(x["t"]):
                out.append((s, x["t"], day.isoformat(), x["w"].split(" · ", 1)[1] if " · " in x.get("w", "") else ""))
                n += 1
    return out


def market_facts(m, today):
    """증시 리포트 `왜 이런 움직임일까?` 카드의 가장 최근 파일 → [(쪽, 라벨, 글, 날짜)]. 글 줄(뉴스 · 방송 · 발언)은 시장 전체 이야기만."""
    sh = lambda *a: subprocess.run(["git", "-C", HERE, *a], capture_output=True, text=True, encoding="utf-8").stdout  # noqa: E731
    sh("fetch", "-q", "--depth", "1", "origin", "gh-pages")
    h = sh("rev-parse", "FETCH_HEAD").strip()
    names = sorted(x for x in sh("ls-tree", "-r", "--full-tree", "--name-only", h, f"cause/{m}/").splitlines() if x.endswith(".json")) if h else []
    if not names or (today - dt.date.fromisoformat(names[-1][-15:-5])).days > B.NEWS_DAYS:
        return []
    return pick_facts(json.loads(sh("show", f"{h}:{names[-1]}")).get("f") or [], names[-1][-15:-5])


def pick_facts(rows, day):
    """카드의 [up|down, 나온 때(`12-29 09:51`), 글, 라벨] → [(쪽, 라벨, 글, 날짜)] — 쪽마다 늦게 나온 것부터 FACT_N."""
    out = []
    for s in ("up", "down"):
        rs = [r for r in rows if r[0] == s and not PRICE_TALK.search(r[2]) and not ASKING.search(r[2]) and (r[3] in FACT_CAT or MARKET_TALK.search(r[2]))]
        for _, when, t, lab in sorted(rs, key=lambda r: r[1], reverse=True)[:FACT_N]:
            mo, d = map(int, re.findall(r"\d+", when)[:2])
            out.append(("up" if s == "up" else "dn", lab, t, f"{int(day[:4]) - (mo > int(day[5:7]))}-{mo:02d}-{d:02d}"))
    return out


def market_common(m, kr, nv):
    """시장 대상이 같이 쓰는 줄 → (큰 흐름 · 예탁금 · 외국인 [add 인자], 일정, 이슈). 하나를 못 읽으면 그 줄만 빈다."""
    flow, cal, hot = [], [], []
    names = sorted(x for x in B.git("ls-tree", "-r", "--full-tree", "--name-only", kr).splitlines() if "records/market/" in x)
    rec = json.loads(B.show(kr, names[-1]) or "{}") if names else {}
    day = rec.get("day")
    for c in (rec.get("cal") or {}).get("upcoming") or []:
        nm = {"FOMC": "미국 금리 결정", "CPI": "미국 물가 발표", "NFP": "미국 고용 발표", "KR_OPEX": "국내 옵션 만기"}.get(c.get("kind"))
        if nm and (m == "kr" or c["kind"] != "KR_OPEX"):
            cal.append(("요즘 일어난 일", "일정", c["day"], B.cal_view(c["day"], nm)))
    if m == "kr" and day:
        st, money = rec.get("market_state") or {}, (rec.get("market") or {}).get("money") or {}
        if st.get("from_peak") is not None:
            flow.append(("view", "시장 분위기", "큰 흐름", day, B.peak_view("코스피", st["peak_day"], abs(round(st["from_peak"])))))
        dep, fo = money.get("deposits") or {}, money.get("foreign") or {}
        if dep.get("pct") is not None and abs(dep["pct"]) >= 10:
            up = dep["pct"] > 0
            flow.append(("verdict", "시장 분위기", "up" if up else "dn", f'투자자 예탁금(대기 자금)이 가장 많았던 때보다 {abs(round(dep["pct"]))}% {"늘었습니다" if up else "줄었습니다"}', day))
        if (fo.get("months") or 0) >= 3:
            up = fo["sign"] > 0
            flow.append(("verdict", "큰손 움직임", "up" if up else "dn", f'외국인이 {fo["months"]}달째 한국 주식을 {"사고" if up else "팔고"} 있습니다', day))
    if m == "us":
        rs = B.show(B.tip("report-state"), "experiments/daily-report/output/state/records/verdicts/2026.jsonl")
        ms = next((r for r in reversed(lines(rs)) if r.get("id") == "market_state:us"), None)
        if ms and ms.get("from_peak") is not None:
            flow.append(("view", "시장 분위기", "큰 흐름", ms["as_of"], B.peak_view("S&P 500", ms["peak_day"], abs(round(ms["from_peak"])))))
    for k, nm in B.HOT.items():
        rows = B.show(nv, f"{B.NV}records/issues/{k}.jsonl").splitlines()
        r = json.loads(rows[-1]) if rows else {}
        if r.get("state"):
            hot.append(("요즘 일어난 일", f"{nm} 이슈", r["day"], B.hot_view(nm, r)))
    return flow, cal, hot


def build(m, data, quick, today):
    """그 시장의 {코드: Rows}."""
    lists = load(os.path.join(data, m, "_lists.json"))
    if not lists:
        raise RuntimeError(f"{m} 종목 목록 없음")
    h, by = judged_by_code(m, quick)
    kr, nv = (h, B.tip("nvda-state")) if m == "kr" else (B.tip("kr-state"), h)
    flow, cal, hot = market_common(m, kr, nv)
    J = {c: judged(rs) for c, rs in by.items()}
    market, biz = {}, {}      # 시장 판정(가장 최근 한 벌) · 업계 이름 → 판정
    for c, js in J.items():
        for x in js:
            if x[0] == "시장 분위기" and not x[4]["id"].endswith("/pairs"):
                old = market.get(x[4]["label"])
                if not old or x[3] > old[3]:
                    market[x[4]["label"]] = x
            if " 업계 " in x[4]["label"]:
                biz.setdefault(x[4]["label"].split(" 업계 ")[0], {})[x[4]["label"]] = x
    prelim = json.loads(B.show(kr, "experiments/kr-stocks/data/dart_prelim.json") or "{}") if m == "kr" else {}

    def common(o, index=False):
        for f in flow:
            getattr(o, f[0])(*f[1:])
        for x in market.values():
            o.verdict(*x[:4])
        for x in (hot if index else []) + cal:
            o.view(*x)

    out, news = {}, {}
    for r in lists["rows"]:
        c, o = r["t"], Rows()
        for x in J.get(c, []):
            o.verdict(*x[:4])
        op = ((prelim.get(c) or {}).get("rows") or {}).get("opinc") or {}
        if op.get("yoy") is not None:
            q, up = prelim[c]["period"], op["yoy"] > 0
            o.verdict("회사 실적", "up" if up else "dn", f'지난 분기({int(q[0][5:7])} ~ {int(q[1][5:7])}월) 영업이익이 1년 전보다 {abs(round(op["yoy"]))}% {"늘었습니다" if up else "줄었습니다"}', q[1])
        news[c] = news_titles(load(os.path.join(data, m, c + ".json")), today)
        for x in news[c]:
            o.news(*x)
        common(o)
        out[c] = o
    facts = market_facts(m, today)
    for c, name in INDEX[m].items():
        o = out[c] = Rows()
        for s, lab, t, d in facts:
            if not (c == "^KS11" and "코스닥" in t and "코스피" not in t) and not (c == "^KQ11" and "코스피" in t and "코스닥" not in t):
                o.add(s, FACT_CAT.get(lab, "요즘 일어난 일"), t, d, a=f"{lab} ({B.md(d)})")
        common(o, True)
    cap = {r["t"]: r.get("c") or 0 for r in lists["rows"]}
    sec = {r["t"]: r.get("s") for r in lists["rows"]}
    for c, x in S.sector_table(m, set(cap)).items():
        o, words = out.setdefault(c, Rows()), ALIAS.get(x["name"], (x["name"],))
        for w in words:
            for j in biz.get(w, {}).values():
                o.verdict(*j[:4])
        mem = x.get("mem") or [t for t in cap if (sec[t] == x["name"] if m == "us" else any(j[4]["label"].startswith(w + " 업계 ") for w in words for j in J.get(t, [])))]
        for n in news.get(max(mem, key=cap.get), []) if mem else []:
            o.news(*n)
        common(o)
    return out


def write(m, data, prev, got, today):
    folder = os.path.join(data, m, "_why")
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):
        os.remove(os.path.join(folder, f))
    n = {"대상": 0, "없음": 0, "두 쪽": 0, "줄": 0}
    for c, o in got.items():
        rs, p = o.out(), load(os.path.join(prev, m, "_why", c.replace("^", "_") + ".json")) if prev else None
        have, old = {x["k"] for x in rs}, []
        for x in [{**r, "u": p["d"]} for r in p["r"]] + (p.get("o") or []) if p else []:
            if x["k"] not in have and (today - dt.date.fromisoformat(x["u"])).days <= KEEP_DAYS:
                have.add(x["k"])
                old.append(x)
        n["대상"] += 1
        n["없음"] += not rs
        n["두 쪽"] += len({x["s"] for x in rs}) == 2
        n["줄"] += len(rs)
        if rs or old:
            with open(os.path.join(folder, c.replace("^", "_") + ".json"), "w", encoding="utf-8") as f:
                json.dump({"v": 1, "d": today.isoformat(), "r": rs, **({"o": old} if old else {})}, f, ensure_ascii=False, separators=(",", ":"))
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--prev", default="")
    ap.add_argument("--market", default="all", choices=["kr", "us", "all"])
    ap.add_argument("--quick", default="")
    a = ap.parse_args()
    isolate()
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    if a.quick:
        q = load(a.quick) or {}
        show, tip = B.show, B.tip
        B.show, B.tip = lambda h, p: json.dumps(q), lambda b: "local"      # quick_now 가 이 파일을 읽게
        quick = B.quick_now()
        B.show, B.tip = show, tip
    else:
        quick = B.quick_now()
    if not quick:
        sys.exit("[why] 간단 종목 판정을 못 읽음 — 이유 파일을 만들지 않는다")
    bad = 0
    for m in ("us", "kr") if a.market == "all" else (a.market,):
        try:
            print(f"[why] {m} " + json.dumps(write(m, a.data, a.prev, build(m, a.data, quick, today), today), ensure_ascii=False))
        except (RuntimeError, ValueError, KeyError) as e:      # 못 만든 시장은 지난번 파일을 그대로 옮긴다
            import shutil
            bad, src = 1, os.path.join(a.prev, m, "_why")
            if a.prev and os.path.isdir(src):
                shutil.copytree(src, os.path.join(a.data, m, "_why"), dirs_exist_ok=True)
            print(f"::warning::[why] {m} 이유 파일 실패 — 지난번 것 그대로: {type(e).__name__} {e}")
    sys.exit(bad)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
