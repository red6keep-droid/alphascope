"""리포트 칼럼 재료 묶기 — 논리 표(claims)를 업종(미국은 종목) × 쟁점으로 묶고 우리 지표 · 종가를 붙여 후보 점수를 매긴다.

    python experiments/broker-reports/column_material.py --reports R1.jsonl [R2 …] --claims C1.jsonl [C2 …] \
        --flows flows.json --since 2026-11-27 [--until 2026-12-10] --out material.json [--no-price]

- 비공개 기획: alphascope-docs doc/기획/시장-전망-리포트-기획.md 15절(① 재료 묶기 · ② 후보 점수).
- 입력 = 상태 저장소 `broker-reports` 의 reports/ · claims/ 월별 jsonl + `kr-state` 의 flows.json. 결과 파일은 작업 파일(공개 저장소 · gh-pages 에 두지 않음).
- 묶음 이름: 한국 = 사업 묶음(universe_kr.BIZ, 종목은 kr_industry_fix card · BIZ_OF), 못 찾으면 업종 · 제목 낱말(KEYWORDS). 미국 = 종목 하나가 한 묶음.
- 점수(후보는 위에서 2 ~ 3개): 증권사 2곳 이상 +2 · 같은 쟁점에서 방향이 갈림 +2 · 사람 리포트 수(AI 리포트는 반) · 묶음 주가와 지수의 1개월 차이(10%p 마다 +1, 최대 +2).
  **우리 숫자가 없으면 후보 X** — 한국 = 우리 업종 지표 1개 이상, 미국 = 종가(칼럼-규칙 2절 13번: 숫자는 우리 지표).
- 로그에는 개수만 찍는다(공개 Actions 로그 — 리포트 논리 · 제목을 찍지 않음).
AI 0.
"""
import argparse
import collections
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "kr-stocks"))
import universe_kr as U  # noqa: E402

FIX = json.load(open(os.path.join(HERE, "..", "ref", "kr_industry_fix.json"), encoding="utf-8"))
CARD = {c: v["group"] for c, v in FIX.get("card", {}).items()}

# 사업 묶음(BIZ)에 없는 묶음 — 관광 · 카지노는 방한 외국인 · 면세점으로 본다
EXTRA = {"카지노": ["tour_in", "tour_in_cn", "tour_in_jp"], "호텔 · 관광": ["tour_in", "dutyfree_sales", "tour_in_cn"]}
# 업종 칸 · 제목 낱말 → 묶음. 앞에 있는 낱말이 먼저(백화점이 유통보다 먼저)
KEYWORDS = [("백화점", "백화점"), ("할인점", "대형마트"), ("대형마트", "대형마트"), ("편의점", "편의점"), ("면세", "면세점"),
            ("카지노", "카지노"), ("레저", "카지노"), ("호텔", "호텔 · 관광"), ("화장품", "화장품"), ("라면", "라면"), ("음식료", "가공식품"),
            ("증권", "증권"), ("은행", "은행"), ("보험", "보험"), ("조선", "조선"), ("건설", "건설"), ("부동산", "건설"), ("철강", "철강"),
            ("정유", "정유"), ("Chemical", "석유화학"), ("화학", "석유화학"), ("반도체", "반도체"), ("2차전지", "2차전지"), ("배터리", "2차전지"),
            ("자동차", "자동차"), ("로봇", "로봇"), ("게임", "게임"), ("인터넷", "플랫폼"), ("엔터", "엔터"), ("의료기기", "의료기기"),
            ("제약", "바이오"), ("바이오", "바이오"), ("전력기기", "전력기기"), ("변압기", "전력기기"), ("해저케이블", "전선"), ("전선", "전선"),
            ("유틸리티", "전력"), ("방산", "방산"), ("항공", "항공"), ("해운", "해운"), ("통신", "통신")]
GROUP_ETF = {g: s for s, g in U.SECTOR_ETF_LIST.items()}
INDEX = {"kr": "^KS11", "us": "^GSPC"}


def inds_of(group):
    return EXTRA.get(group) or U.BIZ.get(group, {}).get("inds", [])


def group_of(rep):
    """리포트 한 건의 묶음 이름. 못 찾으면 None."""
    code = str(rep.get("stock_code") or "")
    if rep.get("market") == "us":
        return f"us:{rep.get('stock_name') or code}" if (code or rep.get("stock_name")) else None
    if code[:6] in U.BIZ_OF:
        return U.BIZ_OF[code[:6]]
    if code[:6] in CARD:
        return CARD[code[:6]]
    text = f"{rep.get('sector') or ''} {rep.get('title') or ''}"
    for w, g in KEYWORDS:
        if w in text:
            return g
    return None


def _series(r):
    """되풀이 노트를 하나로 — 증권사 + 날짜 · 숫자를 뺀 제목."""
    import re
    return (r.get("broker_name") or r.get("broker"), re.sub(r"[\d/().\s]", "", str(r.get("title") or "")))


THEME_SKIP = {"기타", "실적(지난 분기)", "실적(추정 변경)", "밸류에이션", "신제품"}   # 회사마다 따로인 쟁점 — 업종을 꿰는 주제가 아니다
THEME_MIN = 3   # 쟁점 하나가 이만큼 넘는 업종(한국)에 나오면 업종을 꿰는 주제 묶음


def themes(groups):
    """여러 업종 리포트에 같이 나온 쟁점 → 주제 묶음(시범 2판 `돈을 버는 곳` 꼴). 업종 묶음의 리포트 · 지표 · 주가를 모은다."""
    by = collections.defaultdict(list)
    for g in groups:
        if g["market"] != "kr":
            continue
        for t in g["tags"]:
            if t not in THEME_SKIP:
                by[t].append(g)
    out = []
    for t, gs in by.items():
        if len(gs) < THEME_MIN:
            continue
        cs = [c for g in gs for c in g["claims"] if c.get("tag") == t]
        keys = {c["key"] for c in cs}
        rs = [r for g in gs for r in g["reports"] if r["key"] in keys]
        brokers = sorted({r["broker"] for r in rs if r.get("broker")})
        dirs = collections.Counter(c.get("dir") for c in cs)
        ind = [i for g in gs for i in g["indicators"][:1]]   # 업종마다 맨 앞 지표 하나
        moves = {s: m for g in gs for s, m in list(g["moves"].items())[:1]}
        idx = next((g["index"] for g in gs if g["index"]), {})
        gap = 0
        if idx:
            ms = [m["m1"] for m in moves.values()]
            gap = (max(ms) - min(ms)) if len(ms) >= 2 else 0   # 주제 묶음 = 업종끼리 벌어진 폭
        score = min(5, len(gs)) + (2 if len(brokers) >= 2 else 0) + (2 if dirs.get("상승 쪽") and dirs.get("하락 쪽") else 0) + min(2, int(gap // 10))
        out.append({"group": f"주제:{t}", "market": "kr", "score": round(score, 1) if ind else 0, "candidate": bool(ind),
                    "why_not": "" if ind else "우리 업종 지표 없음", "n_reports": len(rs), "n_human": sum(1 for r in rs if not r.get("ai")), "n_repeat": 0,
                    "brokers": brokers, "n_analysts": len({r.get("analyst") for r in rs}), "tags": {t: {d: [] for d in dirs}}, "split_tags": [],
                    "sectors": [g["group"] for g in gs], "dirs": dict(dirs), "indicators": ind, "moves": moves, "index": idx,
                    "reports": rs, "claims": cs})
    return out


def load_jsonl(paths):
    out = []
    for p in paths:
        with open(p, encoding="utf-8") as f:
            out += [json.loads(ln) for ln in f if ln.strip()]
    return out


def indicator_facts(flows, keys):
    """우리 업종 지표 — 지표마다 마지막 달 · 작년 같은 달 대비(%) 최근 6달. 값 없으면 뺌."""
    ind, out = flows.get("industry", {}), []
    for k in keys:
        rows = ind.get(k)
        if not isinstance(rows, list) or not rows:
            continue
        m = {r["month"]: r["v"] for r in rows if r.get("v") is not None}
        last = max(m)
        yoy = []
        for mo in sorted(m)[-6:]:
            prev = f"{int(mo[:4]) - 1}{mo[4:]}"
            if prev in m and m[prev]:
                yoy.append([mo, round((m[mo] / m[prev] - 1) * 100, 1)])
        name = (U.INDICATORS.get(k) or (None, None, k))[2]
        out.append({"key": k, "name": name, "last_month": last, "yoy": yoy})
    return out


def price_moves(syms, until):
    """1개월 · 3개월 등락(%) — 야후 종가. 받지 못하면 빈 dict."""
    try:
        import yfinance as yf
    except ImportError:
        return {}
    end = (dt.date.fromisoformat(until) + dt.timedelta(days=1)).isoformat()
    start = (dt.date.fromisoformat(until) - dt.timedelta(days=110)).isoformat()
    out = {}
    def get(sym):
        try:
            return yf.download(sym, start=start, end=end, interval="1d", auto_adjust=True, progress=False)["Close"].squeeze().dropna()
        except Exception:
            return []

    got = {}
    for s in sorted(set(syms)):
        c = get(s)
        if len(c) < 30 and s.endswith(".KS"):   # 코스닥 종목은 .KQ — 한국 종목은 모두 .KS 로 묶어 두고 여기서 다시 찾는다
            c = get(s[:-3] + ".KQ")
        if len(c) >= 30:
            got[s] = c
    if not got:
        return out
    end_all = min(c.index[-1] for c in got.values())   # 지수 · 종목의 마지막 날이 다르면(야후가 늦게 주는 것이 있음) 모두 있는 날까지만 — 기간이 같아야 견줄 수 있다
    for s, c in got.items():
        c = c[:end_all]
        if len(c) < 30:
            continue
        last = float(c.iloc[-1])
        base = lambda days: c[:(c.index[-1] - dt.timedelta(days=days))]   # noqa: E731
        b1, b3 = base(30), base(91)
        out[s] = {"m1": round((last / float(b1.iloc[-1]) - 1) * 100, 1), "m3": round((last / float(b3.iloc[-1]) - 1) * 100, 1),
                  "date": str(c.index[-1].date()), "d1": str(b1.index[-1].date()), "d3": str(b3.index[-1].date())}
    return out


def build(reports, claims, flows, since, until, with_price=True):
    reps = {r["key"]: r for r in reports if since <= r.get("date", "") <= until}
    groups = collections.defaultdict(lambda: {"reports": [], "claims": []})
    for r in reps.values():
        g = group_of(r)
        if g:
            groups[g]["reports"].append(r)
    for c in claims:
        r = reps.get(c.get("key"))
        g = group_of(r) if r else None
        if g:
            groups[g]["claims"].append(c)
    syms = list(INDEX.values())
    for g, v in groups.items():
        v["market"] = "us" if g.startswith("us:") else "kr"
        if v["market"] == "us":
            v["price_syms"] = [r["stock_code"] for r in v["reports"] if r.get("stock_code")][:1]
        else:
            codes = sorted({str(r["stock_code"])[:6] for r in v["reports"] if str(r.get("stock_code") or "")[:6].isdigit()})
            v["price_syms"] = ([GROUP_ETF[g]] if g in GROUP_ETF else []) + [f"{c}.KS" for c in codes]
        syms += v["price_syms"]
    px = price_moves(syms, until) if with_price else {}
    out = []
    for g, v in groups.items():
        rs, cs = v["reports"], v["claims"]
        brokers = sorted({(r.get("broker_name") or r.get("broker") or "").split(":")[0] for r in rs})
        analysts = sorted({a.strip() for r in rs for a in str(r.get("analyst") or "").replace("외1명", "").split(",") if a.strip()})
        human = [r for r in rs if not r.get("ai")]
        series = len(rs) - len({_series(r) for r in rs})   # 같은 제목이 되풀이되는 일일 · 주간 노트는 한 건으로 센다
        tags = collections.defaultdict(lambda: collections.defaultdict(set))   # 쟁점 → 방향 → 증권사
        subj = collections.defaultdict(lambda: collections.defaultdict(set))   # (쟁점, 종목) → 방향 → 증권사
        for c in cs:
            tags[c.get("tag") or "기타"][c.get("dir") or ""].add(c.get("broker") or "")
            subj[(c.get("tag") or "기타", c.get("stock_name") or "")][c.get("dir") or ""].add(c.get("broker") or "")
        # 다른 증권사끼리 같은 종목(산업 리포트는 업종)의 같은 쟁점에서 갈린 것만 — 다른 회사 실적이 좋고 나쁜 것은 갈림이 아니다
        split = sorted({t for (t, _n), d in subj.items() if t != "기타" and any(a != b for a in d.get("상승 쪽", ()) for b in d.get("하락 쪽", ()))})
        ind = indicator_facts(flows, inds_of(g)) if v["market"] == "kr" else []
        idx = px.get(INDEX[v["market"]], {})
        moves = {s: px[s] for s in v["price_syms"] if s in px}
        gap = max((abs(m["m1"] - idx["m1"]) for m in moves.values()), default=0) if idx else 0
        ours = bool(ind) if v["market"] == "kr" else bool(moves)
        score = (2 if len(brokers) >= 2 else 0) + (2 if split else 0) + len(human) + 0.5 * (len(rs) - len(human)) - series + min(2, int(gap // 10))
        out.append({"group": g, "market": v["market"], "score": round(score, 1) if ours else 0, "candidate": ours,
                    "why_not": "" if ours else ("우리 업종 지표 없음" if v["market"] == "kr" else "종가 없음"),
                    "n_reports": len(rs), "n_human": len(human), "n_repeat": series, "brokers": brokers, "n_analysts": len(analysts),
                    "tags": {t: {d: sorted(b) for d, b in dd.items()} for t, dd in sorted(tags.items(), key=lambda kv: -sum(len(b) for b in kv[1].values()))},
                    "split_tags": split, "indicators": ind, "moves": moves, "index": {INDEX[v["market"]]: idx} if idx else {},
                    "reports": [{"broker": (r.get("broker_name") or r.get("broker") or "").split(":")[0]} | {k: r.get(k) for k in ("key", "date", "title", "analyst", "stock_code", "stock_name", "ai", "pdf_url")} |
                                {"rating": (r.get("facts") or {}).get("rating"), "target": (r.get("facts") or {}).get("target"),
                                 "target_prev": (r.get("facts") or {}).get("target_prev"), "target_dir": (r.get("facts") or {}).get("target_dir")} for r in rs],
                    "claims": [{k: c.get(k) for k in ("key", "broker", "date", "ai", "stock_name", "tag", "dir", "point", "numbers", "when", "check")} for c in cs]})
    out += themes(out)
    out.sort(key=lambda x: -x["score"])
    left = sum(1 for r in reps.values() if not group_of(r))
    return {"since": since, "until": until, "made": dt.datetime.now().isoformat(timespec="seconds"),
            "n_reports": len(reps), "n_unassigned": left, "groups": out}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reports", nargs="+", required=True)
    ap.add_argument("--claims", nargs="+", required=True)
    ap.add_argument("--flows", required=True)
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", default=dt.date.today().isoformat())
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-price", action="store_true")
    a = ap.parse_args()
    flows = json.load(open(a.flows, encoding="utf-8"))
    res = build(load_jsonl(a.reports), load_jsonl(a.claims), flows, a.since, a.until, not a.no_price)
    json.dump(res, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    cand = [g for g in res["groups"] if g["candidate"]]
    print(f"[material] 리포트 {res['n_reports']}건 · 묶음 {len(res['groups'])}개(후보 될 수 있는 것 {len(cand)}) · 묶음 못 찾음 {res['n_unassigned']}건")


if __name__ == "__main__":
    main()
