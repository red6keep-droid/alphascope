"""가상 투자자 전망의 재료 차림 — 재료 장부(cause_ledger)의 줄을 글 AI 에게 줄 꼴로 차리고, AI 가 고른 자신감을 근거 줄로 확인한다 (AI 0 · 새 수집 0).

    python experiments/my-forecast/forecast_mats.py 207940.KS 2026-12-29 삼성바이오로직스      # 차린 재료를 보여 준다

차리는 법(기획 0절 `가상 투자자 전망을 다시 짬`)
  읽기   대상의 최근 DAYS 거래일 줄을 시장 카드와 같은 공용 틀(cause_market.record_days)로 독자 말로 바꾼다. 가격만 말한 글 · 재료가 아닌 줄은 그 틀이 뺀다.
  층     종목 = 자기 줄 전부 + 업종 · 시장 층의 값 줄(수급 · 경제 지표 · 증시 데이터) 전부 + 시장 층의 글 줄 가운데 고른 것. 업종 = 자기 줄 + 시장 층의 값 줄 · 고른 글 줄. 시장 = 자기 줄.
  층 글  시장 층의 글 줄(뉴스 · 방송 · 발언) = 그 시장을 대상으로 차린 줄(시장 카드와 같은 걸러 내기 — 증시와 먼 소식 · 방향 바로잡음)에서 쪽마다 FAR_N 줄만:
         단계(이어진 과정)가 붙은 일 먼저(같은 다음 일정이 붙은 줄은 하나만) → 여러 번 다뤄진 일(합쳐진 줄 수) → 늦게 나온 일. 한국 종목에는 자기 시장의 소식만. 고르지 않은 줄은 수만 남긴다(far_cut — cut 에 싣지 않는다).
         업종 층의 글 줄은 싣지 않는다(대부분 같은 업종의 다른 회사 이야기이고 회사 이름을 가릴 표가 없다). 글에서는 `시장 상황` 묶음으로 가고, 자신감의 `종류가 다른 재료`로 세지 않는다.
  합치기 같은 쪽의 글 줄(뉴스 · 방송 · 발언)끼리 낱말이 둘 이상 겹치면 날이 달라도 한 줄(처음 날 ~ 마지막 날).
  값 줄   같은 값이 여러 번 바뀌었으면 마지막 것만 싣는다.
  가름   굳은 사실(공시 · 실적 · 경제 지표 · 수급 · 증시 데이터) / 소식(뉴스) / 의견(방송 · 인물 발언 · 증권사 · 전망 기사 — 누구 말인지는 문장에 있다).
  쪽     상승 쪽 · 하락 쪽 = 기록에 붙은 방향 그대로. 방향이 없는 줄 = 알아 둘 일.
  싣기   그 대상 자신의 방향 붙은 재료가 하나도 없으면 싣지 않는다(own = 0). 수상 · 인증 · 평가 등급 줄(WEAK)은 여기에 세지 않는다 — 그것뿐인 대상은 전망을 싣지 않는다.
  시장   한국 종목에는 자기 시장(코스피 · 코스닥)의 값만 — 다른 시장의 수급 줄은 싣지 않는다.
  이름   종목 대상의 글 줄 가운데 일 이름이 다른 회사 이름으로 시작하고 대상 이름이 없는 것은 싣지 않고 cut 에 남긴다.
         목표가 · 투자의견 줄에 대상 이름이 없고 다른 회사 이름이 있으면(`CNBC, 애플의 목표 주가 400달러 제시`) 그 회사의 일이라 같은 자리로 보낸다 — 쉼표 앞(말한 곳)과 증권사 이름은 세지 않는다.
         이렇게 뺀 줄(cut 의 why)은 기록에만 남고 화면의 `글에 담지 않은 소식`에는 싣지 않는다(forecast_ai.evidence).
  공시   한국 공시는 공시 이름 대신 풀어 쓴 문장(cause_market.kr_filing_text — 계약금액 · 매출 대비 · 매수 · 매도 건수 …).
  앞 단계 법안 절차는 기간(DAYS)보다 STEP_BACK 거래일 앞의 미국 글 줄까지 세어, 기간 전에 지난 단계도 `이어진 과정`에 싣는다. 재료 줄 자체는 기간 안의 것만.
  사슬   공시 줄이 앞 공시에 이어진 것이면(공시 사슬 기록 chains 의 link = 이음) 문장 끝에 `(10월 2일 공시에서 이어진 일)` — 그 일을 처음 공시한 날. 종목 대상만.
  단계   줄에 붙은 단계(cause_ledger.with_steps — 법안 절차 · 다음 일정)와 값 줄의 뜻 풀이(cause_market.value_note)를 함께 싣는다. 지시문에는 줄 끝 `[이어진 과정: …]` · `[뜻: …]`. `평소 하루 변화의 몇 배`는 싣지 않는다.
  줄 수  지시문 길이 때문에 쪽마다 굳은 사실은 전부, 글 줄은 늦게 나온 것부터 TALK_N 줄 · 알아 둘 일 FLAT_N 줄. 못 실은 줄은 cut 에 남긴다(기록용).
자신감(1 살짝이요 · 2 꽤 자신 있어요 · 3 확신해요!) = AI 가 고르고 받침 줄 번호를 대면 confidence() 가 확인해 못 미치면 내린다.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import cause_ledger as LG  # noqa: E402
import cause_market as CM  # noqa: E402
import cause_pick as PK  # noqa: E402
import market_calendar as cal  # noqa: E402
import why_rows as WR  # noqa: E402

DAYS, TALK_N, FLAT_N, FAR_N, STEP_BACK = 10, 12, 5, 2, 40
HARD = ("공시", "실적", "경제 지표", "수급", "증시 데이터")
SAID = ("방송", "발언", "증권사")
SAID_LINES = ("C②", "C③", "C④", "C⑦", "C⑪-2", "B2-5", "N9", "A22", "B8-1", "B8-2", "B8-3", "INVESTOR_CALLS")   # 재료 지도에서 누군가의 견해 · 말인 줄
WEAK = ("A18",)      # 재료 지도에서 대상의 사업 · 실적 · 계약 · 수급과 이어지지 않는 줄(수상 · 인증 · 평가 등급 · 순위) — 싣기는 하되 `자기 재료`로도 자신감의 종류로도 세지 않는다
CLS = {"hard": "확인된 사실", "news": "소식", "said": "의견"}
SIDE = {"up": "상승", "down": "하락"}
CONF = {1: "살짝이요", 2: "꽤 자신 있어요", 3: "확신해요!"}
RATED = re.compile(r"목표\s?주?가|투자의견")      # 누구의 값인지가 문장에 있어야 하는 줄
HOLD = re.compile(r"(.+ 주식 (?:매수|매도)) (\d+)건$")     # cause_market.kr_filing_text 의 지분 공시 문장


def kind_of(info, labels):
    """재료의 종류 — 재료 지도 줄 번호(없으면 옛 분류 · 기록 이름). 자신감에서 `종류가 다른 재료`를 셀 때 쓴다."""
    r = info[0] if info else {}
    return r.get("line") or r.get("mline") or r.get("how") or r.get("rec") or labels[0]


def subject(info, labels):
    """값 줄(수급 · 경제 지표 · 증시 데이터)이 무엇의 값인가 — 기록 번호에서 날짜를 뗀 것. 공시 · 글 줄은 None."""
    if not info or "공시" in labels or not any(x in HARD for x in labels):
        return None
    return re.sub(r"/\d{4}-\d{2}-\d{2}$", "", info[0].get("id") or "") or None


def cls_of(labels, kind):
    if any(x in HARD for x in labels) or kind == "A1-1":
        return "hard"
    return "said" if all(x in SAID for x in labels) or kind in SAID_LINES else "news"


def meaning(note):
    """값 줄의 풀이(cause_market.value_note)에서 뜻만 — `평소 하루 변화의 몇 배`는 뺀다(재료 지도 전제: 평소라는 기준을 쓰지 않는다)."""
    return " · ".join(x for x in (note or "").split(" · ") if x and not x.startswith("평소 "))


def steps_text(steps):
    """단계 [[이름, `12.21`, 0 · 1(그날까지 온 단계) · 2(다음 일정)], …] → `상원 통과 12월 21일 → 하원 통과 12월 22일(지금 단계) → 다음 절차: 대통령 서명`. 카드의 단계 줄(cause_card.steps_line)과 같은 차례 · 같은 말."""
    out, nxt = [], False
    for name, day, on in steps:
        m, _, d = day.partition(".")
        word = f"{name} {int(m)}월 {int(d)}일" if d else name
        if (not day or on == 2) and not nxt:
            word, nxt = ("다음 일정: " if day else "다음 절차: ") + word, True
        out.append(word + ("(지금 단계)" if on == 1 else ""))
    return " → ".join(out)


def ahead(steps, day):
    """단계에서 기준일까지 이미 지난 `다음 일정`을 뺀다 — 재료 줄이 나온 날에는 앞일이었어도 전망을 쓰는 날에는 지난 일정(12월 23일 발표를 12월 30일 글이 `다음 일정`이라 하지 않게)."""
    y, out = int(day[:4]), []
    for name, md, on in steps or []:
        if on == 2 and "." in md:
            m, d = map(int, md.split("."))
            when = f"{y + (m < int(day[5:7]) - 6):04d}-{m:02d}-{d:02d}"      # 여섯 달 넘게 앞선 달은 다음 해의 일정
            if when <= day:
                continue
        out.append([name, md, on])
    return out


def chain_start(key, d0, day):
    """공시 사슬 기록(같은 일이 단계를 밟는 공시끼리의 짝 — quick-records chains)에서 {공시 번호: 그 일을 처음 공시한 날} — 앞 공시에 이어진 줄(link = 이음)만."""
    mk, out = LG.market_of(key), {}
    for r in LG._rows(LG.KR_FILINGS if mk == "kr" else LG.QUICK, d0, day, None, name="chains"):
        m = re.match(r"K\d+-.+?-(\d{4}-\d{2}-\d{2})-", r.get("cid") or "")
        if r.get("link") == "이음" and m and m.group(1) < (r.get("date") or ""):
            out[r["id"]] = m.group(1)
    return out


def rated_other(text, others, mine):
    """목표가 · 투자의견 줄이 다른 회사의 것인가 — 대상 이름이 없고, 쉼표 앞(말한 곳)을 뗀 글에 다른 회사 이름으로 시작하는 낱말(조사 두 글자까지)이 있음. 증권사 이름(`현대차증권`)은 말한 곳이라 세지 않는다."""
    if not RATED.search(text) or any(n and n in text for n in mine):
        return False
    body = text.split(",", 1)[-1]
    return any(w == o or w.startswith(o) and len(w) - len(o) <= 2 for w in re.findall(r"[0-9A-Za-z가-힣&]+", body) if "증권" not in w for o in others if len(o) > 1)


MARKET_NAME = {"kr": "코스피", "us": "S&P 500"}
_FAR = {}


def market_talk(mk, day):
    """그 시장을 대상으로 차린 글 줄(합친 뒤 · 상한 전) — 종목 · 업종 전망의 `시장 상황`에 보탤 후보. 같은 날 여러 대상이 쓰므로 한 번만 차린다."""
    if (mk, day) not in _FAR:
        _FAR[(mk, day)] = [{**g, "layer": "시장"} for g in serve(mk, day, MARKET_NAME[mk], raw=True) if g["cls"] != "hard" and g["side"] in SIDE]
    return _FAR[(mk, day)]


def serve(key, day, name, en="", raw=False):
    """대상 · 기준일 → {"items": [{n, side, cls, kind, layer, d0, d1, text}], "cut": [못 실은 줄], "own": 그 대상 자신의 방향 붙은 재료 수} — n 은 지시문에 적는 번호.
    own 이 0 이면(업종 · 시장 층의 값만 있음) 그 대상의 이야기가 없는 것이라 전망을 싣지 않는다."""
    mk, kind = LG.market_of(key), LG.target(key)["kind"]
    d0 = cal.add_sessions(mk, day, -(DAYS - 1))
    days = CM.record_days(key, key, d0, day, name, en, closes={d0: 1.0, day: 1.0}, steps_from=cal.add_sessions(mk, d0, -STEP_BACK))     # 등락은 쓰지 않는다 — 종가를 받지 않게 빈 값을 준다
    rows, others, mine, cut0 = [], set(), LG.target(key)["names"] + tuple(name.split()), []
    began = chain_start(key, d0, day) if kind == "종목" else {}
    if kind == "종목":
        others = {v.get("ko") for k, v in LG._ref(mk).items() if k != key and v.get("ko")}
    for d in reversed(days):
        for side, when, text, ext in d["rows"]:
            labels = [x for x in ext["src"] if x not in CM.LAYER_PILL.values()]
            if not ext["own"] and (kind == "시장" or not any(x in HARD for x in labels)):
                continue        # 다른 층의 글 줄은 여기서 싣지 않는다 — 시장 층의 글 줄은 아래에서 시장을 대상으로 차린 줄에서 고른다
            if not ext["own"] and (key.endswith(".KS") and "코스닥" in text and "코스피" not in text or key.endswith(".KQ") and "코스피" in text and "코스닥" not in text):
                continue        # 시장 층의 값 가운데 그 종목이 속하지 않은 시장의 것(코스피 종목에 코스닥 외국인 수급)
            first = ext["info"][0] if ext["info"] else {}
            if first.get("kind") == "공시" and first.get("rec") == "kr":
                text = CM.kr_filing_text(first)      # 한국 공시 = 풀어 쓴 이름 + 원문 값(계약금액 · 매수 · 매도 건수 …)
            if first.get("kind") == "공시" and first.get("id") in began:
                text += f" ({_md(began[first['id']])} 공시에서 이어진 일)"      # 공시 사슬 — 이 공시가 앞서 공시한 일의 다음 단계임을 문장에 싣는다
            if first.get("mline") == "B1":
                continue        # 미국 뉴스 분류의 세부 주제가 주가 그 자체(주가 흐름 · 가격 수준)인 글
            lead = re.sub(r"[^0-9A-Za-z가-힣].*", "", text.strip())
            if others and not any(x in HARD for x in labels) and lead in others and not any(n and n in text for n in mine):
                cut0.append({"side": side, "d0": d["day"], "d1": d["day"], "text": text, "why": "다른 회사 이름으로 시작하는 일"})
                continue        # 일 이름이 다른 회사로 시작하고 대상 이름이 없다 — 여러 회사를 한 일로 묶은 기사에서 온 줄(그 대상의 일로 읽히지 않는다)
            if others and not any(x in HARD for x in labels) and rated_other(text, others, mine):
                cut0.append({"side": side, "d0": d["day"], "d1": d["day"], "text": text, "why": "다른 회사의 목표가 · 투자의견"})
                continue
            if not any(x in HARD for x in labels) and (WR.PRICE_TALK.search(text) or WR.ASKING.search(text) or WR.PICKING.search(text)):
                continue        # 가격 그 자체 · 묻는 글 · 종목을 고르는 글은 재료가 아니다(전망을 적는 화면의 이유 찾기와 같은 규칙)
            k = kind_of(ext["info"], labels)
            rows.append({"side": side, "cls": cls_of(labels, k), "kind": k, "sub": subject(ext["info"], labels), "layer": None if ext["own"] else next((x for x in ext["src"] if x in CM.LAYER_PILL.values()), "시장"),
                         "d0": d["day"], "d1": d["day"], "when": when, "text": text, "core": bool(ext.get("core")), "src": labels,
                         **({"steps": st} if (st := ahead(ext.get("steps"), day)) else {}), **({"note": note} if (note := meaning(ext.get("note"))) else {})})
    trades = {}      # 같은 날 · 같은 쪽 · 같은 사람들의 지분 공시 여러 건은 한 줄(건수를 더한다)
    for r in rows:
        m = HOLD.match(r["text"]) if r["cls"] == "hard" and not r["layer"] else None
        if m and (r["d1"], r["side"], m.group(1)) in trades:
            t = trades[(r["d1"], r["side"], m.group(1))]
            t["text"] = f"{m.group(1)} {int(HOLD.match(t['text']).group(2)) + int(m.group(2))}건"
            r["text"] = None
        elif m:
            trades[(r["d1"], r["side"], m.group(1))] = r
    rows = [r for r in rows if r["text"]]
    last = {r["sub"]: i for i, r in enumerate(rows) if r["sub"]}       # 같은 값이 여러 번 바뀌었으면 마지막 것만(앞의 전환은 지나간 상태)
    rows = [r for i, r in enumerate(rows) if not r["sub"] or last[r["sub"]] == i]
    groups, skip = [], tuple(name.split())
    for r in rows:      # 날이 달라도 같은 쪽 · 같은 일의 글 줄은 하나로
        w = LG.words(r["text"], skip) - PK.GENERIC
        g = next((g for g in groups if r["cls"] != "hard" and g["cls"] != "hard" and g["side"] == r["side"] and len(w & g["w"]) >= 2), None)
        if g is None:
            groups.append({**r, "w": w, "cnt": 1})
        else:
            g.update(cnt=g["cnt"] + 1, d1=r["d1"], when=r["when"], text=r["text"], core=g["core"] or r["core"], cls="news" if "news" in (g["cls"], r["cls"]) else g["cls"],
                     **({"steps": r["steps"]} if len(r.get("steps") or []) >= len(g.get("steps") or [1]) else {}))      # 합친 줄의 단계 = 가장 멀리 간 것(늦은 날 것이 먼저 온다)
    late = sorted(groups, key=lambda g: (g["d1"], g["core"], g["when"]), reverse=True)
    if raw:
        return late
    far_all, seen = [], set()
    for g in sorted(market_talk(mk, day) if kind != "시장" and mk in MARKET_NAME else [], key=lambda g: (bool(g.get("steps")), g["cnt"]), reverse=True):     # 정렬이 차례를 지키므로 같으면 늦게 나온 일 먼저
        t, step = g["text"], steps_text(g.get("steps") or [])
        if key.endswith(".KS") and "코스닥" in t and "코스피" not in t or key.endswith(".KQ") and "코스피" in t and "코스닥" not in t or (g["side"], step) in seen:
            continue        # 그 종목이 속하지 않은 시장의 소식 · 같은 다음 일정이 붙은 줄은 쪽마다 하나만
        if step:
            seen.add((g["side"], step))
        far_all.append(dict(g))
    keep, cut, far_cut = [], [], 0
    for side in ("up", "down", "flat"):
        mine = [g for g in late if g["side"] == side and (g["cls"] == "hard" or not g["layer"])]
        far = [g for g in far_all if g["side"] == side]
        hard, talk = [g for g in mine if g["cls"] == "hard"], [g for g in mine if g["cls"] != "hard"]
        keep_far, far_cut = far[:FAR_N], far_cut + len(far[FAR_N:])
        n = FLAT_N if side == "flat" else TALK_N
        keep += (hard + talk[:n] + keep_far) if side != "flat" else mine[:n]
        cut += talk[n:] if side != "flat" else mine[n:]
    drop = ("w", "when", "core", "sub", "cnt")
    items = [{"n": i + 1, **{k: v for k, v in g.items() if k not in drop}} for i, g in enumerate(keep)]
    own = sum(1 for g in items if not g["layer"] and g["side"] in SIDE and g["kind"] not in WEAK)     # 그 대상 자신의, 방향이 붙은 재료 — 0 이면 전망을 싣지 않는다(기록만)
    return {"key": key, "day": day, "from": d0, "own": own, "items": items, "cut": [{k: v for k, v in g.items() if k not in drop} for g in cut] + cut0, "far_cut": far_cut}


def _md(d):
    return f"{int(d[5:7])}월 {int(d[8:])}일"


def lines(items, side):
    """지시문에 넣는 줄 — `3. (확인된 사실 · 업종) 12월 24일: 문장 [뜻: …] [이어진 과정: …]`."""
    out = []
    for g in (g for g in items if g["side"] == side):
        tag = CLS[g["cls"]] + (f" · {g['layer']}" if g["layer"] else "")
        when = _md(g["d1"]) + ("" if g["d0"] == g["d1"] else f"({_md(g['d0'])}부터 여러 날 이어진 소식)")
        more = (f" [뜻: {g['note']}]" if g.get("note") else "") + (f" [이어진 과정: {steps_text(g['steps'])}]" if g.get("steps") else "")
        out.append(f"{g['n']}. ({tag}) {when}: {g['text']}{more}")
    return "\n".join(out) or "(없음)"


def confidence(items, way, support, claimed):
    """AI 가 고른 자신감을 받침 줄로 확인 → (자신감, 까닭). way = 상승 · 하락, support = AI 가 댄 줄 번호.
    3 = 같은 쪽 굳은 사실 1 + 종류가 다른 재료 1 + 굳은 사실로 된 반대쪽 없음 / 2 = 같은 쪽 굳은 사실 1 또는 종류가 다른 재료 2 / 1 = 그 밖."""
    by = {g["n"]: g for g in items}
    mine = [by[n] for n in dict.fromkeys(support) if n in by and SIDE.get(by[n]["side"]) == way]
    hard = any(g["cls"] == "hard" and not g["layer"] for g in mine)      # 확신 · 꽤 자신의 굳은 사실 = 그 대상 자신의 것(업종 · 시장 층의 값은 종류로만 센다)
    kinds = len({g["kind"] for g in mine if (g["cls"] == "hard" or not g["layer"]) and g["kind"] not in WEAK})      # 업종 · 시장 층의 글 줄은 종류로 세지 않는다(그 대상의 일이 아니다)
    against = any(g["cls"] == "hard" and not g["layer"] and g["side"] in SIDE and SIDE[g["side"]] != way for g in items)
    level = 3 if hard and kinds >= 2 and not against else 2 if hard or kinds >= 2 else 1
    got = max(1, min(int(claimed or 1), level))
    why = [] if got == claimed else [f"자신감 {claimed} → {got}: 같은 쪽 굳은 사실 {'있음' if hard else '없음'} · 종류 {kinds} · 굳은 사실로 된 반대쪽 {'있음' if against else '없음'}"]
    if len(mine) < len(set(support)):
        why.append("받침 줄에 다른 쪽 · 없는 번호가 섞임")
    return got, why


def main():
    key, day, name = sys.argv[1:4]
    got = serve(key, day, name, *sys.argv[4:5])
    for side, head in (("up", "상승 쪽"), ("down", "하락 쪽"), ("flat", "알아 둘 일")):
        print(f"[{head}]\n{lines(got['items'], side)}")
    print(f"못 실은 줄 {len(got['cut'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
