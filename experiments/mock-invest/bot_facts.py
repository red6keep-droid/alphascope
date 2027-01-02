"""투자법이 읽는 바깥 값 — 재무 · 이익 전망 · 새 실적 · 소식 · 업종 자금. 이미 쌓아 둔 저장값을 읽기만 한다(새 수집 0 · AI 0).

재료 폴더 = 비공개 상태 저장소의 브랜치 이름 그대로 <폴더>/<브랜치>/<파일>(fetch_facts.sh 가 받는다).
  quick-state  간단 종목: sec_us · detail_cache · kr/dart_*           kr-state   정식 한국 종목: dart_* · detail_cache
  nvda-state   정식 미국 종목: capex · detail_cache · records/flows   nvda-work  peer_fin(S&P 500 재무 — 자본총계 · 자산총계가 여기에만 있다)
  bots-state   kr_own.json — 거래 대상 한국 종목의 지배주주 몫 · 배당 총액(2026-12-27 한 번 받음). 위 저장값의 보고서가 옛 판이면 이것으로 채운다
  nvda-state   정식 미국 종목 기사 records/issues(news-records 에는 간단 종목 것만 있다)   quick-records  공시 records/disclosures
  news-records 미국 기사 records/quick                                kr-facts   한국 기사 사건 kr/facts
같은 종목이 두 자리에 있으면 정식 종목 것을 쓴다. 분기 줄이 LIMIT 일보다 오래됐으면 없는 것으로 둔다.

값 이름(strategy 의 pick · where · exit 에서 씀) — 4분기 = 가장 최근 네 분기 합, 재료가 모자라면 None:
  per 시가총액 ÷ 4분기 순이익(적자면 없음) · pbr 시가총액 ÷ 자본총계(0 이하면 없음) — 한국은 둘 다 지배주주 몫(자회사 다른 주주 몫을 뺀 것) · opm 4분기 영업이익률 %(100% 를 넘으면 매출이 다 잡히지 않은 것이라 없음)
  black 최근 네 분기 가운데 순이익 흑자인 분기 수 · roc 4분기 영업이익 ÷ (자본총계 + 차입금) % · ey 4분기 영업이익 ÷ (시가총액 + 차입금 − 현금) %
  rev_yoy · op_yoy · ni_yoy 최근 분기가 한 해 전 같은 분기보다 몇 % — op_yoy · ni_yoy 는 한 해 전이 적자여도 늘었으면 + 줄었으면 −
  grow 4분기 순이익(한국은 지배주주 몫)이 그 앞 4분기보다 몇 %(앞이 적자면 없음, GROW_MAX 까지만 — 거의 0 이던 이익에서 뛴 회사가 끝없이 커지지 않게) · peg per ÷ grow(grow 가 0 이하면 없음)
  gpa 4분기 매출총이익 ÷ 자산총계 % — 매출총이익을 따로 적는 회사만(금융 회사 등은 없음)
  score 재무 건전성 여덟 항목 점수(아래 SCORE) · dy 지난 1년 배당 ÷ 시가총액 %(한국 = 그 회사가 자기 주주에게 준 총액, 자회사가 다른 주주에게 준 것은 뺌)
  eps 올해 또는 다음 해 이익 전망 평균이 30일 전보다 몇 %(30일 전이 적자면 없음)
  buy 4분기 자사주 매입 금액 ÷ 시가총액 % · dup 4분기 배당 지급액(한국은 사업보고서의 한 해 총액)이 한 해 전보다 이어서 늘어난 햇수(3년 치 자료라 0 ~ 2)
  newq 영업이익이 든 새 분기 실적을 처음 본 지 며칠(처음 만든 날보다 앞선 실적이면 없음) · good · bad 앞선 정산 뒤 확정된 좋은 · 나쁜 소식의 수
    (미국 = 그 회사가 중심인 기사, 한국 = 사건. 가격 · 수급 이야기와 의견 글은 뺀다. 좋은 것과 나쁜 것이 함께 있으면 둘 다 0)
"""
import datetime as dt
import glob
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.path += [os.path.join(EXP, "kr-stocks"), os.path.join(EXP, "stock-radar")]
import market_calendar as cal  # noqa: E402
import taxonomy  # noqa: E402

RADAR = "experiments/nvda-report/output/state/radar"
KR = "experiments/kr-stocks/data"
LIMIT = {"us": 170, "kr": 190}      # 가장 최근 분기 끝이 이보다 오래되면 쓰지 않는다(다음 분기 보고서가 나오는 데 걸리는 날수 + 여유)
EPS_DAYS = 14                       # 이익 전망을 받은 지 이보다 오래되면 쓰지 않는다
GROW_MAX = 100                      # 순이익 성장률은 여기까지만 인정(%)
ENOUGH = 0.5                        # 거래 대상 가운데 이 비율 넘게 재료가 있어야 고른다(재료가 통째로 빠진 날 목록이 흔들리지 않게)
FIN = {"per": "주가수익비율", "pbr": "주가순자산비율", "opm": "영업이익률", "black": "흑자 분기", "roc": "자본수익률", "ey": "이익수익률",
       "rev_yoy": "분기 매출 증감", "op_yoy": "분기 영업이익 증감", "ni_yoy": "분기 순이익 증감", "grow": "순이익 성장률",
       "peg": "주가수익비율 ÷ 성장률", "score": "재무 건전성 점수", "dy": "배당수익률", "newq": "새 실적 나온 지", "buy": "자사주 매입 비율", "dup": "배당이 늘어난 햇수", "gpa": "매출총이익 ÷ 자산"}
WORDS = {**FIN, "eps": "이익 전망 한 달 변화", "good": "확정된 좋은 소식", "bad": "확정된 나쁜 소식"}
ABOUT = 3                           # 기사 관련도 — 3 = 그 회사가 기사의 중심
PRICE_NEWS = ("MARKET_STRUCTURE",)  # 가격 · 수급 이야기 — 사건이 아니다
KR_EARN = ("영업(잠정)실적", "매출액또는손익구조")       # 한국 실적 발표 공시의 제목
SCORE = ("4분기 순이익 흑자", "4분기 영업현금흐름이 +", "자산 대비 순이익 늘어남", "영업현금흐름이 순이익보다 많음",
         "자산 대비 부채 줄어듦", "증자 금액이 자사주 매입 금액을 넘지 않음", "영업이익률 높아짐", "자산 대비 매출 늘어남")


def _load(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {} if default is None else default


def _days(a, b):
    return (dt.date.fromisoformat(b[:10]) - dt.date.fromisoformat(a[:10])).days


def _pct(new, old):
    """old 대비 % — old 가 적자여도 늘었으면 +. 0 이면 None."""
    return None if new is None or not old else (new - old) / abs(old) * 100


def etf_files(root, market, day, codes):
    """상장지수펀드 종가 — 날마다 쌓는 일봉 기록(정식 종목 실행)에서 day 까지 {코드: 종목 파일 꼴}. 한국 코드는 뒤의 .KS 를 뗀다."""
    base = ("nvda-state", RADAR) if market == "us" else ("kr-state", KR)
    got = {c: {} for c in codes}
    for path in sorted(glob.glob(os.path.join(root, *base, "records", "bars", "*.jsonl"))):
        with open(path, encoding="utf-8") as f:
            for x in map(json.loads, f):
                c = x["id"].split(".")[0] if market == "kr" else x["id"]
                if c in got and x["date"] <= day and x.get("close"):
                    got[c][x["date"]] = x["close"]
    out = {}
    for c, by in got.items():
        if by:
            ds = sorted(by)
            out[c] = {"d": ds[-1], "c": by[ds[-1]], "px": [by[d] for d in ds], "d0": ds[0], "dd": [_days(ds[0], d) for d in ds], "mk": "ETF"}
    return out


class Facts:
    """한 시장의 바깥 값. board = 그날 재료(strategy.Board) · asof = 지난날을 다시 돌릴 때 그날까지 나온 것만 읽게 하는 날짜."""

    def __init__(self, root, board, asof=None):
        self.root, self.board, self.m, self.day, self.asof = root, board, board.m, board.day, asof
        self.rows, self.seen, self._memo = {}, {}, {}
        self.prelim, self._eps, self._info, self._near = {}, {}, {}, None
        if self.day:
            (self._read_us if self.m == "us" else self._read_kr)()
        self.news = self._read_news() if self.day else None

    def _p(self, *parts):
        return os.path.join(self.root, *parts)

    # ---------------------------------------------------------------- 읽기

    def _read_us(self):
        sec = _load(self._p("quick-state", "sec_us.json"))
        cash = {**(sec.get("cash") or {}), **(_load(self._p("nvda-state", RADAR, "capex.json")).get("series") or {})}
        fin = _load(self._p("nvda-work", RADAR, "peer_fin.json"))
        peer, self._info = fin.get("rows") or {}, fin.get("info") or {}
        earn = {c: [e["day"] for e in v] for c, v in (_load(self._p("quick-state", "earn_us.json")).get("rows") or {}).items()} if self.asof else {}
        for code in set(cash) | set(peer):
            by = {}
            for part in (peer.get(code), cash.get(code), sec.get("rev", {}).get(code)):    # 뒤의 것이 이긴다 — peer 의 매출은 임대료 · 이자가 빠진 회사가 있다
                for r in part or []:
                    by.setdefault(r["end"], {"end": r["end"]}).update({k: v for k, v in r.items() if v is not None and not (k == "rev" and v <= 0)})
            rows = [by[e] for e in sorted(by)]
            if self.asof:   # 그 분기의 실적 발표일(모르면 분기 끝 45일 뒤)이 지난 것만
                rows = [r for r in rows if next((d for d in sorted(earn.get(code) or []) if 0 < _days(r["end"], d) < 80),
                                                (dt.date.fromisoformat(r["end"]) + dt.timedelta(days=45)).isoformat()) <= self.asof]
            self.rows[code] = rows
        self._read_eps(("quick-state", "detail_cache.json"), ("nvda-state", RADAR, "detail_cache.json"))

    def _read_kr(self):
        import collect_kr_fin as F      # 보고서별 저장값 → 분기 줄(4분기 = 1년치 − 3분기 누적)은 종목 페이지와 같은 함수
        today = dt.date.fromisoformat(self.day)
        extra = _load(self._p("bots-state", "kr_own.json"))
        for where in (("quick-state", "kr"), ("kr-state", KR)):
            fin = _load(self._p(*where, "dart_fin_all.json"))
            for code, corp in (_load(self._p(*where, "dart_corp.json")).get("map") or {}).items():
                mine = {k: self._fill(r, (extra.get(corp) or {}).get(k)) for k, r in (fin.get(corp) or {}).items()}
                if self.asof:
                    mine = {k: v for k, v in mine.items() if (v.get("rcept") or "9")[:8] <= self.asof.replace("-", "")}
                rows = F._rows(mine, today) if mine else []
                if rows:
                    self.rows[code] = rows
            self.prelim.update({c: p for c, p in _load(self._p(*where, "dart_prelim.json")).items()
                                if isinstance(p, dict) and p.get("rows") and p.get("period") and not (self.asof and p["day"] > self.asof)})
        for rows in self.rows.values():
            for r in rows:
                r["debt"] = r.get("borrow")
                r["assets"] = r["liab"] + r["equity"] if r.get("liab") is not None and r.get("equity") is not None else None
        self._read_eps(("quick-state", "kr", "detail_cache.json"), ("kr-state", KR, "detail_cache.json"))

    @staticmethod
    def _fill(rep, more):
        """옛 판 보고서에 미리 받아 둔 지배주주 몫 · 배당 총액을 더한다. 새 판은 그대로."""
        if not more or "v" not in rep or rep.get("ver", 1) >= 4:
            return rep
        return {**rep, "v": {**rep["v"], **more["v"]}, "dv": more["dv"], "ver": 4}

    def _read_eps(self, *paths):
        for p in paths:
            for sym, v in (_load(self._p(*p)).get("stocks") or {}).items():
                e = v.get("eps") or {}
                if e.get("v") and (self.asof or _days(e["day"], self.day) <= EPS_DAYS):
                    self._eps[sym.split(".")[0] if self.m == "kr" else sym] = e["v"]

    def _us_news(self, a, b):
        """a 뒤 ~ b 까지 나온 미국 기사 가운데 사건 기사(의견 · 가격 · 수급 이야기는 뺌)를 하나씩 — 간단 종목과 정식 종목 기록을 함께. 파일이 하나도 없으면 None."""
        d, paths = a.date(), []
        while d <= b.date():
            paths.append(self._p("news-records", "records", "quick", str(d.year), f"{d:%m-%d}.jsonl.gz"))
            d += dt.timedelta(days=1)
        paths += [self._p("nvda-state", RADAR, "records", "issues", f"{m}.jsonl") for m in sorted({f"{x:%Y-%m}" for x in (a, b)} | {f"{b + dt.timedelta(days=1):%Y-%m}"})]
        paths, out, seen = [p for p in paths if os.path.exists(p)], [], set()
        for path in paths:
            with (gzip.open if path.endswith(".gz") else open)(path, "rt", encoding="utf-8") as f:
                for x in map(json.loads, f):
                    if x.get("stage", "done") != "done" or x.get("opinion") or x.get("area") == "Flows" or x.get("issue") in PRICE_NEWS:
                        continue
                    if x.get("url") not in seen and a < dt.datetime.fromisoformat(x["published_at"].replace("Z", "+00:00")) <= b:
                        seen.add(x.get("url"))
                        out.append(x)
        return out if paths else None

    def _kr_events(self, start, end):
        """start ~ end 전날 사건 파일의 확정된 한국 사건(가격 · 수급 이야기는 뺌). 파일이 하나도 없으면 None."""
        out, found, d = [], False, dt.date.fromisoformat(start)
        while d.isoformat() < end:
            path = self._p("kr-facts", "kr", "facts", f"{d}.json")
            d += dt.timedelta(days=1)
            if os.path.exists(path):
                found = True
                out += [e for run in _load(path).get("facts") or [] for e in run.get("events") or []
                        if e.get("stage") == "confirmed" and e.get("cat") not in PRICE_NEWS and e.get("direction") in ("up", "down")]
        return out if found else None

    def around(self, code, days=5):
        """그 종목에 오늘 포함 days 거래일 안에 있던 일 {"earn": 실적 발표 공시 수, "filing": 그 밖의 공시 수, "bad": {갈래: 나쁜 소식 수}} — 재료를 못 읽은 칸은 None(없음이 아니라 모름). 기록에만 쓴다."""
        if self._near is None:
            first = cal.add_sessions(self.m, self.day, -days) if days else self.day     # 이날 마감 뒤부터
            a, b = (cal.session(self.m, d).close.astimezone(dt.timezone.utc) for d in (first, self.day))
            bad, filed = {}, {}
            if self.m == "us":
                news = self._us_news(a, b)
                pairs = [(s["ticker"], x.get("issue")) for x in news or [] for s in x.get("scores") or [] if (s.get("relevance") or 0) >= ABOUT and s.get("direction") == "negative"]
            else:
                news = self._kr_events(first, self.day)
                pairs = [(s["code"], e.get("cat")) for e in news or [] if e["direction"] == "down" for s in e.get("stocks") or [] if s.get("code")]
            for c, k in pairs:
                n = bad.setdefault(c, {})
                n[k or ""] = n.get(k or "", 0) + 1
            paths = [p for p in (self._p("quick-records", "records", "disclosures", self.m, f"{m}.jsonl") for m in sorted({first[:7], self.day[:7]})) if os.path.exists(p)]
            seen = set()
            for path in paths:
                with open(path, encoding="utf-8") as f:
                    for x in map(json.loads, f):
                        us, title = self.m == "us", x.get("title") or ""
                        if x["id"] in seen or (x.get("form") != "8-K" if us else not first < x["date"] <= self.day):
                            continue
                        if us and not (x.get("at") and a < dt.datetime.fromisoformat(x["at"].replace("Z", "+00:00")) <= b):
                            continue
                        seen.add(x["id"])
                        n = filed.setdefault(x.get("sym") if us else x.get("code"), {"earn": 0, "filing": 0})
                        n["earn" if ("2.02" in title if us else any(w in title for w in KR_EARN)) else "filing"] += 1
            self._near = (filed if paths else None, bad if news is not None else None)
        filed, bad = self._near
        return {**({"earn": None, "filing": None} if filed is None else filed.get(code) or {"earn": 0, "filing": 0}), "bad": None if bad is None else bad.get(code) or {}}

    def _read_news(self):
        """앞선 정산 뒤 이번 정산까지 확정된 소식 {코드: {"good": 수, "bad": 수}} — 기사 파일이 하나도 없으면 None."""
        out, prev = {}, cal.prev_session(self.m, self.day)

        def add(code, up):
            n = out.setdefault(code, {"good": 0, "bad": 0})
            n["good" if up else "bad"] += 1
        if self.m == "us":              # 앞 거래일 마감 ~ 오늘 마감에 나온 기사
            got = self._us_news(*(cal.session("us", d).close.astimezone(dt.timezone.utc) for d in (prev, self.day)))
            for x in got or []:
                for s in x.get("scores") or []:
                    if (s.get("relevance") or 0) >= ABOUT and s.get("direction") in ("positive", "negative"):
                        add(s["ticker"], s["direction"] == "positive")
        else:                           # 그날 사건 파일은 정산이 끝난 저녁에 나온다 → 앞 거래일 ~ 어제 파일
            got = self._kr_events(prev, self.day)
            for e in got or []:
                for s in e.get("stocks") or []:
                    if s.get("code"):
                        add(s["code"], e["direction"] == "up")
        return out if got is not None else None

    def sectors(self, by):
        """미국 업종 상장지수펀드 [(업종 이름, 값)] 큰 순 — by = flow20(20거래일에 들어온 자금, 달러) · day_pct(그날 등락 %).
        기록의 기준일이 오늘(등락) · 닷새 안(자금)이 아니면 None."""
        last = {}
        for path in sorted(glob.glob(self._p("nvda-state", RADAR, "records", "flows", "*.jsonl")))[-2:]:
            with open(path, encoding="utf-8") as f:
                for x in map(json.loads, f):
                    if x.get("target") in taxonomy.SECTORS and x.get("as_of", "") <= self.day:
                        if x["target"] not in last or x["as_of"] >= last[x["target"]]["as_of"]:
                            last[x["target"]] = x
        part, key = ("price", "day_pct") if by == "day_pct" else ("fund", "flow20")
        far = 0 if by == "day_pct" else 5
        got = [(taxonomy.SECTORS[t], (x.get(part) or {}).get(key)) for t, x in last.items() if _days(x["as_of"], self.day) <= far]
        got = [g for g in got if g[1] is not None]
        return sorted(got, key=lambda g: -g[1]) if len(got) == len(taxonomy.SECTORS) else None

    # ---------------------------------------------------------------- 셈

    def _series(self, code, k):
        rows = [(r["end"], r[k]) for r in self.rows.get(code) or [] if r.get(k) is not None]
        return rows if rows and _days(rows[-1][0], self.day) <= LIMIT[self.m] else []

    def cap(self, code):
        """회사 전체 시가총액. 미국은 주식이 두 종류인 회사(알파벳 · 뉴스 코프)가 있어 저장된 회사 시가총액을 오늘 종가로 고쳐 쓴다 — 없으면 종목 목록의 값."""
        row, i = self.board.rows.get(code) or {}, self._info.get(code) or {}
        return i["marketCap"] * row["p"] / i["px"] if row.get("p") and i.get("marketCap") and i.get("px") else row.get("c")

    def _sum4(self, code, k, back=0, zero=False):
        """가장 최근 네 분기 합(back=4 면 그 앞 네 분기). 이어진 네 분기가 아니면 None. zero = 빈 칸을 0 으로(배당 · 증자 · 자사주)."""
        if zero:
            rows = [(r["end"], r.get(k) or 0) for r in self.rows.get(code) or []]
        else:
            rows = self._series(code, k)
        rows = rows[-4 - back:len(rows) - back]
        return sum(v for _, v in rows) if len(rows) == 4 and _days(rows[0][0], rows[-1][0]) <= 300 else None

    def _at(self, code, k, back=0):
        """잔액 — 가장 최근 분기 끝(back=1 이면 한 해 전)."""
        rows = self._series(code, k)
        if not back:
            return rows[-1][1] if rows else None
        return next((v for e, v in rows if abs(_days(e, rows[-1][0]) - 364) <= 20), None)

    def _paid(self, code):
        """한국 회사가 자기 주주에게 준 배당 총액 — (지난 1년, [가장 최근 1년치, 그 앞 해, 그 앞 해]). 지난 1년 = 올해 누적 + 지난해 1년 − 지난해 같은 때까지 누적.
        올해나 지난해 같은 때의 칸이 비어 셈할 수 없으면 가장 최근 사업보고서의 1년치. 사업보고서도 없으면 None."""
        rows = self.rows.get(code) or []
        if not rows or _days(rows[-1]["end"], self.day) > LIMIT["kr"]:
            return None, None
        by = {r["cq"]: r.get("dv") for r in rows}
        full = next((by[q] for q in sorted(by, reverse=True) if q.endswith("Q4") and by[q]), None)
        q = rows[-1]["cq"]
        now, before = by[q], by.get(f"{int(q[:4]) - 1}{q[4:]}")
        if not q.endswith("Q4") and now and before:
            return now[0] + now[1] - before[0], full
        return full[0] if full else None, full

    def _quarter(self, code, k):
        """(분기 끝, 그 분기 값, 한 해 전 값) — 한국은 보고서보다 먼저 나온 잠정실적이 있으면 그것."""
        rows = self._series(code, k)
        out = (rows[-1][0], rows[-1][1], next((v for e, v in rows if abs(_days(e, rows[-1][0]) - 364) <= 20), None)) if rows else None
        p = self.prelim.get(code)
        x = ((p or {}).get("rows") or {}).get(k) or {}
        if x.get("q") is not None and _days(p["period"][1], self.day) <= LIMIT["kr"] and (not out or p["period"][1] > out[0]):
            return p["period"][1], x["q"], x.get("yoy_v")
        return out

    def _score(self, code):
        s4, at = self._sum4, self._at
        ni, ni0, ocf = s4(code, "ni"), s4(code, "ni", 4), s4(code, "ocf")
        op, op0, rev, rev0 = s4(code, "opinc"), s4(code, "opinc", 4), s4(code, "rev"), s4(code, "rev", 4)
        a, a0, l, l0 = at(code, "assets"), at(code, "assets", 1), at(code, "liab"), at(code, "liab", 1)
        new, back = s4(code, "stock_in", zero=True), s4(code, "buyback", zero=True)
        if None in (ni, ni0, ocf, op, op0, rev, rev0, a, a0, l, l0, new, back) or min(rev, rev0, a, a0) <= 0 or op > rev or op0 > rev0:
            return None
        return sum((ni > 0, ocf > 0, ni / a > ni0 / a0, ocf > ni, l / a < l0 / a0, new <= back, op / rev > op0 / rev0, rev / a > rev0 / a0))

    def value(self, code, name):
        if (code, name) not in self._memo:
            self._memo[code, name] = self._value(code, name)
        return self._memo[code, name]

    def _value(self, code, name):
        if name in ("good", "bad"):
            n = (self.news or {}).get(code) or {"good": 0, "bad": 0}
            return None if self.news is None else 0 if n["good"] and n["bad"] else n[name]
        if name == "eps":
            e = self._eps.get(code) or {}
            return _pct(e.get("current"), e["30daysAgo"]) if (e.get("30daysAgo") or 0) > 0 else None
        if name in ("rev_yoy", "op_yoy", "ni_yoy"):
            q = self._quarter(code, {"rev_yoy": "rev", "op_yoy": "opinc", "ni_yoy": "ni"}[name])
            return _pct(q[1], q[2]) if q and (name != "rev_yoy" or (q[2] or 0) > 0) else None
        if name == "newq":
            d = self.seen.get(code, ["", ""])[1]
            return _days(d, self.day) if d else None
        cap = self.cap(code)
        s4, at = self._sum4, self._at
        if name == "score":
            return self._score(code)
        if name == "black":
            r = self._series(code, "ni")[-4:]
            return sum(v > 0 for _, v in r) if len(r) == 4 and _days(r[0][0], r[-1][0]) <= 300 else None
        if name == "opm":
            op, rev = s4(code, "opinc"), s4(code, "rev")
            return op / rev * 100 if op is not None and rev and rev > 0 and op <= rev else None
        if name == "roc":
            op, eq, debt = s4(code, "opinc"), at(code, "equity"), at(code, "debt")
            return op / (eq + debt) * 100 if None not in (op, eq, debt) and eq + debt > 0 else None
        if name == "gpa":
            gp, a = s4(code, "gp"), at(code, "assets")
            return gp / a * 100 if gp is not None and a and a > 0 else None
        own, book = ("ni_own", "eq_own") if self.m == "kr" else ("ni", "equity")   # 주주 한 사람이 견주는 이익 · 자본
        if name == "grow":
            a, b = s4(code, own), s4(code, own, 4)
            return min((a / b - 1) * 100, GROW_MAX) if a is not None and b and b > 0 else None
        if name == "peg":
            per, g = self.value(code, "per"), self.value(code, "grow")
            return per / g if per and g and g > 0 else None
        if name == "dup":
            d = (self._paid(code)[1] or [None]) if self.m == "kr" else [s4(code, "div", back, zero=True) for back in (0, 4, 8)]
            if None in d or not all(d):
                return 0
            return int(d[0] > d[1]) + int(d[0] > d[1] > d[2])
        if not cap:
            return None
        if name == "buy":
            v = s4(code, "buyback", zero=True)
            return v / cap * 100 if v is not None else None
        if name == "per":
            ni = s4(code, own)
            return cap / ni if ni and ni > 0 else None
        if name == "pbr":
            eq = at(code, book)
            return cap / eq if eq and eq > 0 else None
        if name == "ey":
            op, debt, cash = s4(code, "opinc"), at(code, "debt"), at(code, "cash")
            return op / (cap + debt - cash) * 100 if None not in (op, debt, cash) and cap + debt - cash > 0 else None
        if name == "dy":
            if self.m == "us":          # 종목 파일의 1주당 배당 — 지난 1년 합 ÷ 종가
                f = self.board.file(code) or {}
                got = [per for ex, per in f.get("dv") or [] if 0 <= _days(ex, self.day) < 365]
                return sum(got) / f["c"] * 100 if f.get("c") else None
            div = self._paid(code)[0]
            return div / cap * 100 if div is not None else None
        raise ValueError(f"모르는 값 이름: {name}")

    # ---------------------------------------------------------------- 상태

    def track(self, seen):
        """종목마다 본 가장 최근 실적 분기 {코드: [분기 끝, 처음 본 날]} 를 오늘 것으로 고친다. 처음 만드는 날은 모두 지난 실적으로 둔다."""
        first = not seen
        for code in set(self.rows) | set(self.prelim):
            q = self._quarter(code, "opinc")
            if q and (code not in seen or q[0] > seen[code][0]):
                seen[code] = [q[0], "" if first or code not in seen else self.day]
        self.seen = seen
        return seen

    def lacks(self, names, codes):
        """이 값들로 고를 재료가 오늘 있나 — 없으면 까닭 한 줄, 있으면 None."""
        for n in names:
            if n in ("good", "bad"):
                if self.news is None:
                    return "기사 재료 없음"
            elif n in WORDS:
                got = sum(bool(self._eps.get(c)) if n == "eps" else bool(self._series(c, "ni")) for c in codes)
                if got <= len(codes) * ENOUGH:
                    return f"{WORDS[n]} 재료가 {got}/{len(codes)}종목뿐"
        return None
