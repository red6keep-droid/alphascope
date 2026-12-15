"""Newfact 기사 재료 — 금융감독원 OpenDART 공시로 기사에 우리 데이터를 붙인다(뼈대 = 공시).

① 재료 묶음 문단 — 수주(단일판매 · 공급계약체결 원문: 계약 금액 · 최근 매출 · 매출액 대비 · 대금 조건 · 취소 조건 · 올해 n번째)
                    증자(주요사항보고서 유상증자결정 API: 새 주식 · 발행 전 주식 · 방식 · 금액 · 올해 n번째 · 앞선 증자)
② Timeline 줄 — 그 종목의 사건 날 앞 14일 ~ 기준일 공시 중 주가 재료 종류만(정정 · 지분 보고 · 안내 공시 뺌)
   줄 방향 = 재료 지도 방향 규칙(material_map.kr_title_dir) 중 이름만으로 정해지는 것 + 증자 배정 방식 · 제3자 배정 대상자. 그 밖은 라벨 없음
③ 같은 일 판정 열쇠 — (종목, 재료 종류) : 수주 · 증자만

받기 = 기사 한 편에 그 종목의 올해 공시 목록(1 ~ 2쪽) + 창 안 수주 원문 · 증자 API 한 번씩. 한 실행 안에서는 다시 받지 않는다. AI 0.
키(DART_API_KEY)가 없거나 받기가 실패하면 None — 기사는 재료 문단 · Timeline 없이 나간다(빠진 자료는 빼고 발행).
"""
import datetime
import html as H
import io
import json
import os
import re
import sys
import zipfile

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, ".."))
import material_map as MM  # noqa: E402  재료 지도 줄 · 방향 규칙
API = "https://opendart.fss.or.kr/api"
TL_BACK = 14   # Timeline = 사건 날 앞 14일부터

KIND_RE = {"수주": re.compile(r"^단일판매ㆍ공급계약체결"), "증자": re.compile(r"유상증자결정")}
TL_RE = re.compile(r"단일판매|공급계약|유상증자|무상증자|전환사채|교환사채|신주인수권|투자판단관련|임상|영업\(잠정\)실적|자기주식(?:취득|처분)결정"
                   r"|소송|합병|분할|최대주주(?:의)?변경|타법인주식|시설투자|유형자산|품목허가|영업정지|생산중단|재해발생|횡령|배임|감자|상장폐지|거래정지")
DIR_NAME = {MM.UP: "positive", MM.DOWN: "negative"}

_cache = {}


def _key():
    return os.environ.get("DART_API_KEY", "").strip()


def _get(path, **params):
    import requests
    r = requests.get(f"{API}/{path}", params={"crtfc_key": _key(), **params}, timeout=30)
    r.raise_for_status()
    return r


_CORP = None


def corp_code(ticker):
    """종목 코드 → DART 회사 번호. 정식 종목 = kr-stocks/data/dart_corp.json, 간단 종목 = ref/quick_ref.json corp."""
    global _CORP
    if _CORP is None:
        _CORP = {}
        try:
            _CORP.update(json.load(open(os.path.join(BASE, "..", "kr-stocks", "data", "dart_corp.json"), encoding="utf-8")).get("map", {}))
        except (OSError, ValueError):
            pass
        try:
            for sym, r in json.load(open(os.path.join(BASE, "..", "ref", "quick_ref.json"), encoding="utf-8")).get("kr", {}).items():
                if r.get("corp"):
                    _CORP.setdefault(sym.split(".")[0], r["corp"])
        except (OSError, ValueError):
            pass
    return _CORP.get(ticker)


def year_list(corp, year, upto):
    """그 회사의 올해 1월 1일 ~ upto 공시 → [{d: YYYY-MM-DD, t: 보고서 이름, no: 접수 번호}] 오래된 것부터."""
    k = ("list", corp, year, upto)
    if k not in _cache:
        rows, page = [], 1
        while True:
            j = _get("list.json", corp_code=corp, bgn_de=f"{year}0101", end_de=upto.replace("-", ""), page_no=page, page_count=100).json()
            if j.get("status") == "013":
                break
            if j.get("status") != "000":
                raise RuntimeError(f"DART 목록 {j.get('status')} {j.get('message')}")
            for it in j.get("list") or []:
                d = it["rcept_dt"]
                rows.append({"d": f"{d[:4]}-{d[4:6]}-{d[6:]}", "t": re.sub(r"\s+", " ", it["report_nm"]).strip(), "no": it["rcept_no"]})
            if page >= int(j.get("total_page") or 1):
                break
            page += 1
        _cache[k] = sorted(rows, key=lambda r: r["no"])
    return _cache[k]


def kind_of(name):
    if name.startswith("[") and "정정" in name.split("]")[0]:
        return None   # 정정 공시는 새 일이 아니다
    return next((k for k, rx in KIND_RE.items() if rx.search(name)), None)


def _num(v):
    v = re.sub(r"[^\d.\-]", "", str(v or ""))
    try:
        return float(v) if v not in ("", "-", ".") else None
    except ValueError:
        return None


def contract(no):
    """수주 원문(document.xml) → {amount, sales, ratio, party, name, kind, pay, cancel, last_year}."""
    k = ("doc", no)
    if k not in _cache:
        z = zipfile.ZipFile(io.BytesIO(_get("document.xml", rcept_no=no).content))
        t = z.read(z.namelist()[0]).decode("utf-8", "ignore")
        t = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", t)))
        g = lambda pat: (re.search(pat, t) or [None, None])[1]   # noqa: E731
        etc = (t.split("기타 투자판단과 관련한 중요사항", 1) + [""])[1]
        _cache[k] = {
            "amount": _num(g(r"계약금액\(원\)\s*([\d,]+)")), "sales": _num(g(r"최근\s*매출액\(원\)\s*([\d,]+)")),
            "ratio": _num(g(r"매출액\s*대비\(%\)\s*([\d.,]+)")), "party": (g(r"계약상대\s+(.+?)\s+-?\s*회사와의 관계") or "").strip(" -"),
            "name": (g(r"체결계약명\s+(.+?)\s+2\. 계약내역") or "").strip(), "kind": (g(r"계약\s*구분\s+(\S+)") or ""),
            "pay": (g(r"대금지급 조건 등\s+(.+?)\s+7\.") or "").strip(),
            "cancel": [s.strip() for s in re.split(r"\d\.\s", etc) if "취소" in s],
            "last_year": bool(re.search(r"(\d{4})년\s*말", etc)) and str(int((re.search(r"(\d{4})년\s*말", etc)).group(1))) == str(int(no[:4]) - 1),
        }
    return _cache[k]


def rights(corp, year):
    """그 회사의 올해 유상증자결정(piicDecsn) → {접수 번호: {new, before, way, money}}."""
    k = ("piic", corp, year)
    if k not in _cache:
        j = _get("piicDecsn.json", corp_code=corp, bgn_de=f"{year}0101", end_de=f"{year}1231").json()
        out = {}
        for it in j.get("list") or [] if j.get("status") == "000" else []:
            money = sum(_num(it.get(f)) or 0 for f in ("fdpp_fclt", "fdpp_bsninh", "fdpp_op", "fdpp_dtrp", "fdpp_ocsa", "fdpp_etc"))
            out[it["rcept_no"]] = {"new": _num(it.get("nstk_ostk_cnt")), "before": _num(it.get("bfic_tisstk_ostk")),
                                   "way": WAY.get((it.get("ic_mthn") or "").replace(" ", ""), it.get("ic_mthn") or ""), "money": money or None}
        _cache[k] = out
    return _cache[k]


WAY = {"제3자배정증자": "제3자 배정", "주주배정증자": "주주 배정", "일반공모증자": "일반 공모", "주주배정후실권주일반공모": "주주 배정 뒤 실권주 일반 공모"}


def won(v):
    """원 → `3조 2,222억 원` · `600억 원` · `4,724억 원`(억 아래 반올림). 1억 미만은 `n만 원`."""
    v = int(round(v))
    if v >= 10 ** 8:
        eok = int(round(v / 10 ** 8))
        jo, rest = divmod(eok, 10 ** 4)
        return (f"{jo}조 {rest:,}억 원" if rest else f"{jo}조 원") if jo else f"{rest:,}억 원"
    return f"{int(round(v / 10 ** 4)):,}만 원"


def shares(v):
    """주 → `229만 688주` · `1,699만 4,032주`."""
    v = int(round(v))
    man, rest = divmod(v, 10 ** 4)
    return (f"{man:,}만 {rest:,}주" if rest else f"{man:,}만 주") if man else f"{rest:,}주"


def _wa(w):
    """`미주 지역 선주와` · `삼성물산과` — 끝 글자 받침으로."""
    ch = w[-1]
    has = "가" <= ch <= "힣" and (ord(ch) - 0xAC00) % 28 != 0
    return w + ("과" if has else "와")


def _md(d):
    return f"{int(d[5:7])}월 {int(d[8:10])}일"


def _tl_text(row, corp):
    """Timeline 줄 글 — 수주 · 증자는 원문 값으로, 나머지는 보고서 이름에서 꾸밈 낱말을 뺀 것."""
    kind = kind_of(row["t"])
    try:
        if kind == "수주":
            c = contract(row["no"])
            if c.get("amount"):
                who = f"{_wa(c['party'])} " if c.get("party") and c["party"] not in ("-", "") else ""
                return f"{who}{won(c['amount'])} 규모 {'공사 계약' if '수주' in c.get('kind', '') else '공급 계약'}"
        if kind == "증자":
            r = rights(corp, row["d"][:4]).get(row["no"])
            if r and r.get("money"):
                return f"{won(r['money'])} {r['way']} 유상증자 결정".replace("  ", " ")
        got = _tl_doc_text(row)
        if got:
            return got
    except Exception:   # noqa: BLE001 — 원문을 못 받으면 보고서 이름으로
        pass
    t = re.sub(r"^\[[^\]]*\]", "", row["t"])
    m = re.match(r"(?:주요사항보고서|투자판단관련주요경영사항)\s*(?:\(([^)]*)\))?\s*(.*)", t)
    if m:
        if not m.group(1):
            return None   # 이름뿐인 `투자판단관련주요경영사항` — 무슨 일인지 이름에 없어 싣지 않는다
        t, more = m.group(1), m.group(2).strip().strip("()").strip()
    else:
        t, more = re.sub(r"\(공정공시\)|\(자율공시\)", "", t), ""
    t = re.sub(r"영업\(잠정\)실적", "잠정 실적", t)
    t = re.sub(r"(?<=[가-힣])(결과|결정|체결|취득|처분|변경|발행)", r" \1", t).replace("ㆍ", " · ")
    return f"{t} 공시" + (f" ({more})" if more else "")


def _units(v, unit):
    """대 · 주 같은 개수 → `33만 1,494대`."""
    v = int(round(v))
    man, rest = divmod(v, 10 ** 4)
    return (f"{man:,}만 {rest:,}{unit}" if rest else f"{man:,}만 {unit}") if man else f"{rest:,}{unit}"


SUB_RE = re.compile(r"종속회사|자회사의\s*주요")   # 자회사가 한 일을 이 회사가 대신 낸 공시 — `(종속회사의주요경영사항)` · `(자회사의 주요경영사항)`
UNIT = {"원": 1, "천원": 10 ** 3, "백만원": 10 ** 6, "억원": 10 ** 8}


def _acq_note(x):
    """타법인 주식 취득 원문 → 무리한 인수인지 독자가 가늠할 사실(사용자 12-14) — 방향은 정하지 않는다.
    ① 사는 회사의 최근 3년 순이익(발행회사 요약 재무상황) ② 무엇으로 사나(취득방법) ③ 회사가 밝힌 목적(취득목적). 크기 = 줄 글의 자기자본 대비."""
    out = []
    m = re.search(r"\[발행회사의 요약 재무상황\] \(단위 : ?([천백만억]*원)\)", x)
    if m:
        seg = x[m.end():m.end() + 900]
        rows = re.findall(r"(당해 ?연?년?도|전년도|전전년도) ([-\d,]+) ([-\d,]+) ([-\d,]+) ([-\d,]+) ([-\d,]+) ([-\d,]+)", seg)
        ni = [_num(r[6]) for r in rows if _num(r[6]) is not None]
        if ni:
            k = UNIT.get(m.group(1).replace(" ", ""), 1)
            last = ni[0] * k
            loss = sum(1 for v in ni if v < 0)
            cnt = (f"{len(ni)}년 모두 흑자" if not loss else f"{len(ni)}년 모두 적자" if loss == len(ni) else f"{len(ni)}년 중 적자 {loss}번")
            if len(ni) == 1:
                cnt = "흑자" if not loss else "적자"
            out.append(f"사는 회사 순이익: {cnt} (가장 최근 {'−' if last < 0 else ''}{won(abs(last))})")
    how = re.search(r"취득방법 (.+?) \d+\. 취득목적 (.+?) \d+\. ", x)
    if how:
        w = re.sub(r"\s+", " ", how.group(1)).strip()
        out.append("자금: " + ("현금" if w.replace(" ", "") in ("현금취득", "현금출자", "현금") else w))
        out.append("회사가 밝힌 목적: " + how.group(2).strip())
    return out


def _tl_doc_text(row):
    """보고서 이름이 내용을 가리는 공시 → 원문 값으로 줄 글. 못 읽으면 None(보고서 이름으로).
    · 타법인 주식 취득 · 처분 = 상대 회사 · 지분 · 금액 · 자기자본 대비
    · 영업(잠정)실적 중 월 판매 대수 표(자동차 회사) = 그달 판매 · 지난해 같은 달 대비
    같은 날 같은 금액의 줄(자회사를 거친 같은 거래)을 한 줄로 묶도록 금액을 _cache 에 둔다."""
    t, no = row["t"], row["no"]
    if "타법인주식" in t.replace(" ", ""):
        x = MM._clean(_doc_text(no))
        who = re.search(r"발행회사 회사명 (.+?) 국적", x)
        amt = re.search(r"(?:취득|처분)금액\(원\) ([\d,]+)", x)
        if not (who and amt):
            return None
        _cache[("tlamt", no)] = _num(amt.group(1))
        if re.search(r"회사와 관계 자회사", x) and "현금출자" in x:
            _cache[("tlfund", no)] = True   # 자회사에 넣는 돈(다른 거래의 자금) — 같은 날 같은 금액 줄이 있으면 그 줄을 남긴다
        pct = re.search(r"지분비율\(%\) ([\d.]+)", x)
        eq = re.search(r"자기자본대비\(%\) ([\d.]+)", x)
        act = "처분" if "처분" in t else "취득"
        if eq:
            _cache[("tleq", no)] = eq.group(1)
        if act == "취득":
            _cache[("tlnote", no)] = _acq_note(x)
        sub = "자회사를 거쳐 " if SUB_RE.search(t) else ""
        return (f"{sub}{who.group(1).strip()} {'지분 ' + pct.group(1) + '% ' if pct and act == '취득' else '주식 '}{act} 결정 · "
                f"{won(_num(amt.group(1)))}" + (f"(자기자본의 {eq.group(1)}%)" if eq else ""))
    if SUB_RE.search(t) and kind_of(t) == "증자":
        x = MM._clean(_doc_text(no))
        amt = re.search(r"타법인 증권 취득자금\(원\) ([\d,]+)", x)
        if amt:
            _cache[("tlamt", no)] = _num(amt.group(1))
        return "자회사 유상증자 결정" + (f" · 다른 회사 지분을 살 자금 {won(_num(amt.group(1)))}" if amt else "")
    if "잠정" in t and "실적" in t:
        x = MM._clean(_doc_text(no))
        m = re.search(r"당기실적 \(\S*?(\d{1,2})월\).*?계 ([\d,]+) [\d,]+ [-+\d.]+ \S+ ([\d,]+) ([-+\d.]+)", x)   # `(2026년11월)` · `('26.11월)`
        if m and "단위:대" in x.replace(" ", ""):
            mon, n, y = int(m.group(1)), _num(m.group(2)), _num(m.group(4))
            tail = "" if y is None else f" · 지난해 {mon}월보다 {abs(y)}% {'적음' if y < 0 else '많음' if y > 0 else '같음'}"
            if y:
                _cache[("tlsdir", no)] = "positive" if y > 0 else "negative"   # 지난해 같은 달보다 늘면 상승팩트 · 줄면 하락팩트
            return f"{mon}월 판매 {_units(n, '대')}{tail}"
    return None


def _doc_text(no):
    k = ("doctext", no)
    if k not in _cache:
        z = zipfile.ZipFile(io.BytesIO(_get("document.xml", rcept_no=no).content))
        t = z.read(z.namelist()[0]).decode("utf-8", "ignore")
        _cache[k] = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", t)))
    return _cache[k]


def _listed():
    """DART 회사 목록(corpCode.xml) 중 종목 코드가 있는 회사 이름 — 한 실행에 한 번."""
    k = ("listed",)
    if k not in _cache:
        z = zipfile.ZipFile(io.BytesIO(_get("corpCode.xml").content))
        x = z.read(z.namelist()[0]).decode("utf-8", "ignore")
        _cache[k] = {m.group(1).strip() for m in re.finditer(r"<corp_name>([^<]+)</corp_name>\s*<corp_eng_name>[^<]*</corp_eng_name>\s*<stock_code>\s*\w{6}\s*</stock_code>", x)}
    return _cache[k]


def third_party(no):
    """제3자 배정 증자 원문 → 대상자 갈래 집합(material_map.tp_groups)."""
    return MM.tp_groups(_doc_text(no), _listed())


def tl_dir(row, corp):
    """Timeline 줄 방향 — 재료 지도 규칙 그대로. 이름만으로 정해지는 줄(`이름`) · 유상증자 배정 방식(주주 배정 · 일반 공모 = 하락팩트)
    · 제3자 배정은 대상자(tp_dir)만 상승 · 하락 · 월 판매 대수 = 지난해 같은 달보다 늘면 상승 · 줄면 하락. 그 밖(본값 · 원문 · 견해 · 방향 모름 · 원문을 못 받음) = 중립 —
    Timeline 은 일어난 사건을 알리는 자리라 방향이 확실하지 않은 줄도 싣고 `중립`으로 둔다."""
    if _cache.get(("tlsdir", row["no"])):
        return _cache[("tlsdir", row["no"])]   # 월 판매 대수 — 지난해 같은 달 대비(_tl_doc_text 가 먼저 읽음)
    if SUB_RE.search(row["t"]):
        return "neutral"   # 자회사의 일 — 배정 방식 규칙(주주 배정 = 하락팩트)은 이 회사 주주에게 맞지 않는다
    if kind_of(row["t"]) == "증자":
        try:
            way = (rights(corp, row["d"][:4]).get(row["no"]) or {}).get("way") or ""
            if "제3자" in way:
                return MM.tp_dir(third_party(row["no"])) or "neutral"
        except Exception:   # noqa: BLE001 — 배정 방식 · 원문을 못 받으면 중립
            return "neutral"
        return "negative" if way else "neutral"
    d, how = MM.kr_title_dir(row["t"])
    return (DIR_NAME.get(d) if how == "이름" else None) or "neutral"


def material(ticker, ev, basis, thread_ev=None):
    """→ {"kind", "items": [{d, no, ...}], "nth": [n…], "prev": [증자 앞선 것], "timeline": [(날짜, [(글, 낸 곳, 방향)])], "corp"} 또는 None.
    ev = 사건 날(news_render.event_day) · basis = 마감한 기준일(값은 그날까지) · thread_ev = 이어 쓰는 글의 첫 사건 날(창을 거기서부터)."""
    corp = corp_code(ticker)
    if not corp or not _key():
        return None
    start = min(ev, thread_ev) if thread_ev else ev
    end = max(basis or ev, ev)
    year = start[:4]
    rows = year_list(corp, year, end)
    if end[:4] != year:
        rows = rows + year_list(corp, end[:4], end)
    out = {"corp": corp, "kind": None, "items": [], "nth": [], "prev": []}
    win = [r for r in rows if start <= r["d"] <= end]
    for kind in ("수주", "증자"):
        hits = [r for r in win if kind_of(r["t"]) == kind]
        if not hits:
            continue
        same = [r for r in rows if kind_of(r["t"]) == kind and r["d"][:4] == hits[-1]["d"][:4]]
        out["kind"] = kind
        out["nth"] = [same.index(r) + 1 for r in hits]
        if kind == "수주":
            out["items"] = [dict(contract(r["no"]), d=r["d"], no=r["no"]) for r in hits]
        else:
            rr = rights(corp, hits[-1]["d"][:4])
            out["items"] = [dict(rr.get(r["no"]) or {}, d=r["d"], no=r["no"]) for r in hits]
            out["prev"] = [dict(rr.get(r["no"]) or {}, d=r["d"]) for r in same if r["no"] < hits[0]["no"]]
        break
    tl_from = (datetime.date.fromisoformat(start) - datetime.timedelta(days=TL_BACK)).isoformat()
    days, seen = {}, {}
    for r in sorted(rows, key=lambda r: (r["d"], r["no"])):   # 같은 날은 접수 순 — 회사 공시가 자회사 공시보다 먼저
        if tl_from <= r["d"] <= end and TL_RE.search(r["t"]) and not r["t"].startswith("["):
            txt = _tl_text(r, corp)
            amt = _cache.get(("tlamt", r["no"]))
            if amt and (r["d"], amt) in seen:   # 같은 날 같은 금액 = 자회사를 거친 같은 거래(취득 · 그 자금 증자) — 한 줄로
                i, fund = seen[(r["d"], amt)]
                if fund and txt and "자회사 유상증자" not in txt:   # 앞 줄이 자회사에 넣는 돈이면 실제 대상 회사 줄로 바꾼다
                    eq = _cache.get(("tleq", fund))
                    if eq and "자기자본" not in txt:
                        txt += f"(자기자본의 {eq}%)"   # 크기는 회사 공시의 자기자본 대비 — 자회사 공시에는 그 칸이 없다
                    days[r["d"]][i] = (txt, "공시", tl_dir(r, corp), _cache.get(("tlnote", r["no"])) or [])
                    seen[(r["d"], amt)] = (i, None)
                continue
            if txt:
                days.setdefault(r["d"], []).append((txt, "공시", tl_dir(r, corp), _cache.get(("tlnote", r["no"])) or []))
                if amt:
                    seen[(r["d"], amt)] = (len(days[r["d"]]) - 1, r["no"] if _cache.get(("tlfund", r["no"])) else None)
    out["timeline"] = [(f"{d[5:7]}.{d[8:10]}", days[d]) for d in sorted(days, reverse=True)]   # 최근 날이 맨 위
    return out


def paragraphs(m):
    """재료 묶음 문단 → [(소제목, 본문)]. `==말==` = 보라 강조(문단마다 핵심 한 구절). 값이 없으면 []."""
    if not m or not m.get("kind") or not m.get("items"):
        return []
    its = m["items"]
    if m["kind"] == "수주":
        its = [c for c in its if c.get("amount") and c.get("ratio") is not None]
        if not its:
            return []
        sales = "지난해 매출" if its[-1].get("last_year") else "최근 매출"
        word = "수주" if all("수주" in (c.get("kind") or "") for c in its) else "공급 계약"
        if len(its) == 1:
            c = its[0]
            head = f"계약 금액은 {sales}의 {c['ratio']:g}%입니다."
            s = [f"계약 금액 {won(c['amount'])}은 {sales} {won(c['sales'])}의 {c['ratio']:g}%입니다." if c.get("sales") else f"계약 금액은 {won(c['amount'])}입니다."]
            s.append(f"올해 =={m['nth'][0]}번째== {word} 공시입니다.")
        else:
            tot = round(sum(c["ratio"] for c in its), 1)
            head = f"계약 {len(its)}건을 합치면 {sales}의 {tot:g}%입니다."
            s = [", ".join(f"{int(c['d'][8:10])}일 계약 {won(c['amount'])}은 {c['ratio']:g}%" for c in its) + "입니다."]
            s.append(f"{'과 '.join(str(int(c['d'][8:10])) + '일' for c in its)} 공시는 올해 =={', '.join(str(n) + '번째' for n in m['nth'])}== {word} 공시입니다.")
        if any("진척" in (c.get("pay") or "") for c in its):
            s.append("대금은 ==공사 진척에 따라== 받습니다.")
        cancels = " ".join(" ".join(c.get("cancel") or []) for c in its)
        if "일부를 취소" in cancels:
            s.append("공시에는 ==상대방이 일부를 취소할 수 있다==고 적혀 있습니다.")
        elif "취소" in cancels:
            s.append("공시에는 ==상대방이 취소할 수 있는 조건==이 적혀 있습니다.")
        return [(head, " ".join(s))]
    # 증자
    c = its[-1]
    if not c.get("new") or not c.get("before"):
        return []
    out = []
    r = c["new"] / c["before"] * 100
    s = f"유상증자로 {shares(c['new'])}를 새로 발행하고, 발행 전 주식은 {shares(c['before'])}입니다."
    if c.get("way"):
        s += f" {won(c['money']) + ' 규모로 ' if c.get('money') else ''}=={c['way']}== 방식입니다."
    out.append((f"새로 발행하는 주식은 지금 주식의 {r:.1f}%입니다.", s))
    if m.get("prev"):
        n = m["nth"][-1]
        ps = " ".join(f"{_md(p['d'])}에도 {p.get('way') or ''} 방식으로 =={won(p['money'])} 규모==의 유상증자를 결정했습니다.".replace("에도  방식으로", "에도") if p.get("money")
                      else f"{_md(p['d'])}에도 유상증자를 결정했습니다." for p in m["prev"])
        out.append((f"유상증자는 올해 {n}번째입니다.", ps))
    return out
