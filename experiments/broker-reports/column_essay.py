"""리포트 칼럼 새 방식 — 재료를 번호 붙은 사실로 만들고, 고급 모델 하나가 질문을 골라 이어 쓰고, 파이썬 · lite 가 문단과 근거를 맞댄다.

    python experiments/broker-reports/column_essay.py prompt --material material.json --flows flows.json --out DIR [--group 반도체]
    python experiments/broker-reports/column_essay.py check  --out DIR --answer answer.json      # AI 0 — 받은 답을 검사만
    python experiments/broker-reports/column_essay.py write  --out DIR                            # 고급 모델 1 ~ 3회 + lite 1 ~ 3회
    python experiments/broker-reports/column_essay.py gather --state broker-column --reports … --claims … --flows …   # 예약 화 · 금 07시 — 재료 · 사실, AI 0
    python experiments/broker-reports/column_essay.py slot   --state broker-column                # 예약 시도 칸 — 대기가 있으면 쓰고 검사

- 발행 기준 = 검사에 걸린 곳이 하나도 없을 때만(12-27). 남으면 그 업종을 빼고 다음 칸에서 다른 업종으로. 고급 요청은 하루 column_draft.CAP_DAY 회까지.

- 비공개 기획: alphascope-docs doc/기획/시장-전망-리포트-기획.md 16-0-1.
- 사실 번호 = P 주가 · I 우리 지표 · C 증권사가 든 원인 · T 목표가 · N 기사 사실 · B 방송 의견. 문단마다 쓴 번호(refs)를 달고, 숫자는 그 번호의 사실에 있는 것만 통과한다.
- 증권사 리포트 속 숫자는 넘기지 않는다(목표가 빼고). 주가는 리포트가 나온 회사만이 아니라 업종 대표 회사 · 기사에 나온 회사까지 받아 같은 업종끼리 견줄 수 있게 한다.
- 질문에 답할 재료가 없으면 모델이 write=false 를 낸다 — 그 회차는 내지 않는다.
- DIR 에 dossier.json(사실) · prompt.txt · answer.json · result.json(검사 결과) · draft.md. 비공개 자료라 공개 저장소에 두지 않는다. 로그는 개수 · 모델만.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "future-diary")]
import column_draft as CD  # noqa: E402
import column_material as CM  # noqa: E402
import number_style  # noqa: E402

U = CM.U
N_GROUPS = 3   # 모델에 넘기는 업종 수 — 한 번에 읽을 양 때문. 넘기지 않은 업종은 dossier.json `left` 에 남는다
ICONS = ["bars", "trend", "trend_down", "pie", "scale", "clock", "news", "building", "gift", "t_chip", "t_phone", "t_car"]


# ── 사실 만들기 ───────────────────────────────────────────

def kind_count(g):
    """재료 갈래 수 — 증권사 · 우리 지표 · 주가 · 기사 · 방송(칼럼 규칙: 한 갈래로는 쓰지 않는다)."""
    return sum(bool(g.get(k)) for k in ("claims", "indicators", "moves", "news", "broadcast"))


def companies(g):
    """주가를 볼 회사 {심볼: 이름} — 리포트가 나온 회사 + 그 업종 대표 회사 + 기사 · 방송이 그 업종 이야기로 다룬 회사."""
    out = {}
    if g["market"] == "us":
        return {r["stock_code"]: r["stock_name"] for r in g["reports"] if r.get("stock_code")}
    for r in g["reports"]:
        c = str(r.get("stock_code") or "")[:6]
        if c.isdigit() and r.get("stock_name"):
            out[c + ".KS"] = r["stock_name"]
    for c in U.CANDIDATES:
        if (U.BIZ_OF.get(c[0][:6]) or CM.CARD.get(c[0][:6])) == g["group"]:
            out.setdefault(c[0], c[1])
    said = json.dumps([g.get("news"), g.get("broadcast")], ensure_ascii=False)
    for code, v in CM.FIX.get("card", {}).items():
        if v["group"] == g["group"] and v["name"] in said and not any(s[:6] == code for s in out):
            out[code + ".KS"] = v["name"]
    return out


def closes(syms, until):
    """1년 종가 {심볼: Series} — 한 번에 받는다. 코스닥은 .KQ 로 다시."""
    import yfinance as yf
    end = (dt.date.fromisoformat(until) + dt.timedelta(days=1)).isoformat()
    start = (dt.date.fromisoformat(until) - dt.timedelta(days=370)).isoformat()

    def get(xs):
        if not xs:
            return {}
        d = yf.download(xs, start=start, end=end, interval="1d", auto_adjust=False, progress=False, threads=True)["Close"]
        d = d.to_frame(xs[0]) if d.ndim == 1 else d
        return {s: d[s].dropna() for s in d.columns if len(d[s].dropna()) >= 30}
    got = get(sorted(syms))
    miss = [s for s in syms if s not in got and s.endswith(".KS")]
    for s, c in get([s[:-3] + ".KQ" for s in miss]).items():
        got[s[:-3] + ".KS"] = c
    return got


def signed(v):
    return f"{abs(v):.0f}% {'상승' if v > 0 else '하락'}" if round(v) else "거의 제자리"


def price_facts(names, px, idx):
    """회사마다 한 줄 — 한 달 · 석 달 등락(지수와 같은 날짜) + 1년 고점 날과 고점 대비."""
    rows = {}
    if idx not in px:
        return rows
    last = min(c.index[-1] for s, c in px.items() if s in names or s == idx)
    for s, nm in {**names, idx: CD.sym_names([]).get(idx, "KOSPI" if idx == "^KS11" else "S&P 500")}.items():
        if s not in px:
            continue
        c = px[s][:last]
        at = lambda n: c[:last - dt.timedelta(days=n)]   # noqa: E731
        if len(c) < 30 or not len(at(30)):
            continue
        m1, m3 = (float(c.iloc[-1]) / float(at(n).iloc[-1]) * 100 - 100 if len(at(n)) else None for n in (30, 91))
        top = c.idxmax()
        d = lambda t: CD.md(str(t.date()))   # noqa: E731
        txt = f"{nm} 주가: {d(at(30).index[-1])}부터 {d(last)}까지 {signed(m1)}"
        if m3 is not None:
            txt += f" · {d(at(91).index[-1])}부터 {signed(m3)}"
        txt += f" · 최근 1년 종가 고점 {top.year}년 {d(top)}, 고점 대비 {signed(float(c.iloc[-1] / c.max() * 100 - 100))}"
        w = [c[:last - dt.timedelta(days=7 * k)] for k in range(4, -1, -1)]   # 주마다 등락 — 원인으로 든 일의 날짜와 주가가 움직인 때를 맞대려고
        if all(len(x) for x in w):
            txt += " · 주별: " + ", ".join(f"{d(a.index[-1])}~{d(b.index[-1])} {signed(float(b.iloc[-1] / a.iloc[-1] * 100 - 100))}" for a, b in zip(w, w[1:]))
        rows[nm] = {"text": txt, "m1": round(m1), "from": d(at(30).index[-1]), "to": d(last), "index": s == idx, "code": s.split(".")[0]}
    return rows


def ind_facts(g, flows):
    """우리 지표 — 월별 값(1년 전 = 100)과 어디가 고비였는지. 작년 대비만 주면 비교 달이 높아진 것을 식은 것으로 잘못 읽는다."""
    out = []
    for i in g["indicators"]:
        rows = [r for r in flows.get("industry", {}).get(i["key"]) or [] if r.get("v") is not None and r["month"] <= i["last_month"]]
        if len(rows) < 13 or not rows[-13]["v"]:
            continue
        w, name = rows[-13:], CD.strip_paren(i["name"])
        if (U.INDICATORS.get(i["key"]) or ("",) * 4)[3] == "pct":   # 금리 · 연체율처럼 값이 이미 % 인 지표 — 비율로 다시 바꾸지 않고 값 그대로
            v = [round(r["v"], 1) for r in w]
            txt = f"{name}: {CD.ym(w[0]['month'])} {v[0]}% → {CD.ym(w[-7]['month'])} {v[6]}% → {CD.ym(w[-1]['month'])} {v[12]}% · 월별: " + ", ".join(f"{int(r['month'][5:])}월 {x}%" for r, x in zip(w, v))
            out.append({"text": txt, "name": name, "labels": [f"{int(r['month'][5:])}월" for r in w], "values": v, "base": "", "source": CD.source_of(i["key"]), "month": w[-1]["month"], "yoy": f"{v[0]}% → {v[12]}%"})
            continue
        lv = [round(r["v"] / w[0]["v"] * 100) for r in w]
        ch = lambda a, b: signed((b / a - 1) * 100).replace("상승", "높음").replace("하락", "낮음").replace("거의 제자리", "거의 같음")   # noqa: E731
        txt = (f"{name}: {CD.ym(w[-1]['month'])}은 작년 같은 달보다 {ch(w[0]['v'], w[-1]['v'])} · 6개월 전보다 {ch(w[-7]['v'], w[-1]['v'])} · 앞 6개월에는 {ch(w[0]['v'], w[-7]['v'])}"
               f" · 월별({CD.ym(w[0]['month'])} = 100): " + ", ".join(f"{int(r['month'][5:])}월 {v}" for r, v in zip(w, lv)))
        if rows[-1]["v"] >= max(r["v"] for r in rows):
            txt += f" · {CD.ym(rows[0]['month'])} 이후 가장 높음"
        elif rows[-1]["v"] <= min(r["v"] for r in rows):
            txt += f" · {CD.ym(rows[0]['month'])} 이후 가장 낮음"
        out.append({"text": txt, "name": name, "labels": [f"{int(r['month'][5:])}월" for r in w], "values": lv, "base": CD.ym(w[0]["month"]), "source": CD.source_of(i["key"]), "month": w[-1]["month"], "yoy": f"{lv[-1] - 100:+d}%"})
    return out


def dossier(mat, flows, group=None):
    used = CD.recent_groups(mat["until"]) if not group else set()
    pool = [g for g in mat["groups"] if g["candidate"] and not g["group"].startswith("주제:") and (g["group"] == group if group else g["group"] not in used)]
    ok = [g for g in pool if group or kind_count(g) >= 4]   # 칼럼 규칙 2절 4번 — 재료 4갈래
    ok.sort(key=lambda g: (-kind_count(g), -g["score"]))
    pick, facts, meta = ok[:N_GROUPS], {}, []
    comp = {g["group"]: companies(g) for g in pick}
    idx = {g["group"]: CM.INDEX[g["market"]] for g in pick}
    px = closes({s for c in comp.values() for s in c} | set(idx.values()), mat["until"]) if pick else {}
    n = {k: 0 for k in "PICTNB"}

    def add(kind, gname, text, **kw):
        n[kind] += 1
        facts[f"{kind}{n[kind]}"] = {"group": gname, "text": re.sub(r"\s+", " ", text).strip(), **kw}
    for g in pick:
        nm = g["group"]
        for who, r in price_facts(comp[nm], px, idx[nm]).items():
            add("P", nm, r.pop("text"), name=who, **r)
        for r in ind_facts(g, flows):
            add("I", nm, r.pop("text"), **r)
        b = CD.block(g, {}, CD.sym_names(mat["groups"]))
        for w in b["증권사 까닭 풀이"]:
            add("C", nm, f"{w['증권사']} {w['날짜']} 리포트 · {w['대상']} · {w['주가 쪽']} 원인: {w['까닭']}", broker=w["증권사"])
        for t in b["증권사 목표가"]:
            add("T", nm, f"{t['증권사']} {t['날짜']} {t['회사']} 목표가 {t['목표가']}" + (f" (이전 {t['이전 목표가']})" if t["이전 목표가"] else ""), broker=t["증권사"])
        for e in b["뉴스"]:
            for f in e["사실"]:
                add("N", nm, f"{e['날짜']} · {f['글']}" + (f" (낸 곳 {f['낸 곳']})" if f["낸 곳"] else "") + (f" ({e['출처']})" if e["출처"] else ""))
        for e in b["방송"]:
            for o in e["의견"]:
                if o.get("org"):   # 회사 · 기관 이름이 있는 의견만
                    add("B", nm, f"{e['날짜']} 방송 · {o['who']}의 의견: {re.sub(r'[0-9][0-9,.]*( ?(%p|%|조|억|만|원|달러|배))+', '', o['text'])}")
        meta.append({"group": nm, "kinds": kind_count(g), "score": g["score"]})
    return {"since": mat["since"], "until": mat["until"], "groups": meta, "facts": facts,
            "left": [{"group": g["group"], "kinds": kind_count(g), "score": g["score"]} for g in pool if g not in pick]}


# ── 쓰기 ─────────────────────────────────────────────────

PROMPT = """너는 한국 개인 투자자가 읽는 경제 칼럼의 필자다. 독자는 금융 지식이 많지 않고, 5분 안에 읽는다.
아래 [사실]만으로 칼럼 한 편을 쓴다. 사실마다 번호가 있다: P 주가 · I 경제 지표 · C 증권사가 든 원인 · T 목표가 · N 기사 사실 · B 방송 의견.

## 먼저 질문 하나를 고른다
- 업종 하나를 골라 독자가 정말 궁금해할 질문 하나를 세운다. 가장 좋은 질문은 사실끼리 어긋나는 곳에서 나온다:
  같은 업종인데 회사끼리 반대로 갔다 / 지표는 좋은데 주가는 하락했다(그 반대도) / 같은 사실을 증권사끼리 다르게 풀었다 / 한 회사에 상승 원인과 하락 원인이 부딪친다.
- 이유가 그냥 `지수가 상승해서`인 질문, 사실 한두 개를 옮기면 끝나는 질문은 고르지 않는다.
- 질문에 답할 사실이 모자라면 쓰지 않는다: write=false 와 why_not 만 답한다. 억지로 쓰는 것보다 안 쓰는 것이 낫다.

## 글을 잇는 법
- 첫 문단: 어긋난 사실을 바로 보여 준다. 지수 등락으로 시작하지 않는다.
- verdict: 제목의 질문에 대한 답 한두 문장. `증권사가 ~를 원인으로 들었다`는 답이 아니다. 무엇이 어떻게 이어져 그렇게 됐는지 답한다.
  `기대가 걱정보다 컸다` · `시장이 먼저 셈했다` · `수급이 끌었다`처럼 주가를 보고 되짚은 말도 답이 아니다. 그 회사가 무엇을 팔고 어디서 벌며 무슨 일이 있었는지(C · I · N)로 답한다. 방송 의견(B)만으로 답을 세우지 않는다.
- 구획 3 ~ 5개. 구획마다 주장 하나, 앞 구획이 남긴 물음을 다음 구획이 받는다. 글 꼴은 재료에 맞춘다 — 회사 비교면 회사마다, 의견이 갈리면 의견마다, 흐름이면 시간 순서로.
- 문단마다 `그래서 무엇이 달라지나`까지 간다. 원인에서 결과로 가는 중간 고리를 쉬운 말로 설명한다(예: 재고가 쌓이면 제조사는 새 주문부터 줄인다). 이런 상식 수준의 설명은 사실 번호가 없어도 되지만 특정 회사의 일로 지어내면 안 된다.
- 답을 약하게 만드는 사실도 숨기지 않고 한 구획이나 문단에서 다룬다(다른 설명, 반대 의견).
- 리포트가 나온 날보다 주가가 먼저 움직였으면 리포트를 주가의 원인으로 쓰지 않는다. 증권사 말은 누구 말인지 밝힌다.
- 질문과 상관없는 사실은 버린다. 한 번 쓴 숫자와 말은 다시 쓰지 않는다 — 첫 문단의 숫자를 1구획에서 되풀이하지 않는다. 목표가 목록 · 등락률 목록으로 구획을 채우지 않는다.
- `그래서` · `때문에`는 앞 문장이 정말 뒤 문장의 원인일 때만 쓴다. 한 달 상승과 고점 대비 하락처럼 기간이 다른 값은 기간을 밝혀 견준다.
- 주가가 움직인 원인으로 드는 일은 날짜를 먼저 맞댄다. P 의 주별 등락에서 주가가 움직인 때보다 뒤에 나온 소식은 원인이 될 수 없다. 앞뒤가 불분명하면 그렇다고 적는다.
- 증권사 · 기관 · 사람이 했다고 적는 말은 사실에 적힌 만큼만. 그 사람이 하지 않은 비교 · 평가를 보태지 않는다. 필자의 추론은 누구 말로 돌리지 말고 필자 문장으로 쓴다.
- `2023년 11월 이후 가장 높음`은 그대로 기간을 붙인다. 역대 · 사상 최고라고 하지 않는다.
- 다 쓴 뒤 스스로 묻는다: 뉴스를 보는 독자가 이미 아는 말뿐인가? 그렇다면 다른 질문을 고르거나 write=false.
- flip: 이 답이 틀렸다면 앞으로 무엇이 보일지 2 ~ 3개. `어떤 수치나 일이 이렇게 되면 → 무엇이 틀린 것이다` 꼴.

## 말
- `~다` 로 끝나는 칼럼 글. 쉬운 말, 짧은 문장. 전문 용어는 처음 나올 때 한마디로 푼다.
- 주가 · 가격은 `상승 · 하락`(오르다 · 내리다 · 떨어지다 · 급등 · 급락 X). 나쁨은 `약세 · 부진` 대신 사실로.
- 횟수 · 배수는 숫자로(2배 · 3곳). `두 회사`는 회사 이름이나 `둘`로. 숫자는 사실에 있는 것만, 소수점 없이(금리 · 연체율만 소수점 한 자리), 한 문장에 1 ~ 2개까지. 나머지는 말로.
- 쓰지 않는 말: 다만 · 까닭 · 매매 · 업황 · 모멘텀 · 선반영 · 견조 · 치솟다 · 역대급 · 제동 · 돈(→ 금액 · 자금) · 부진 · 심화 · 시사 · 하방 · 상방 · 강세 · 호조 · 주목해야 · ~할 필요가 있다. 따옴표 인용 X. 사고팔라는 말, 등급 · 투자의견 X.
- 굳은 비유도 쓰지 않는다: 발목을 잡다 · 직격탄 · 짓누르다 · 버팀목 · 역부족 · 뒷걸음질 · 갉아먹다. 무엇이 얼마나 줄고 늘었는지 그대로 쓴다.
- 증권사 문장을 그대로 옮기지 않는다. 뜻을 풀어 쓴다.
- 강조: 구획마다 **굵게** 1곳, 글 전체에서 ==형광펜== 2곳까지.

## 답 (JSON 만)
{{"write": true, "why_not": "", "group": "업종 이름 그대로", "title": "질문 꼴 제목, 40자 안팎", "slug": "영어 낱말 3 ~ 6개 소문자",
 "lead": {{"text": "", "refs": ["P1"]}}, "bar": ["첫 그래프에 견줄 회사 이름 2 ~ 5개, P 의 이름 그대로"],
 "verdict": {{"text": "", "refs": []}}, "highlight": {{"text": "핵심 한 문장", "refs": []}},
 "sections": [{{"heading": "주장 문장, 30자 안팎", "icon": "{icons} 중 하나", "paras": [{{"text": "", "refs": []}}], "chart": "I 번호 하나 또는 빈칸"}}],
 "flip": [{{"text": "", "refs": []}}],
 "causes": [{{"ref": "주가가 움직인 원인으로 든 N · B · C 번호", "price": "그 주가 P 번호", "week": "P 의 주별 구간 글자 그대로(예: 12월 3일~12월 10일)", "side": "상승 또는 하락"}}]}}
causes 는 회사마다 되풀이하지 않고 소식마다 대표 회사 하나로 한 줄. 글에서 주가의 원인 · 부담 · 힘으로 적은 소식을 빠짐없이 적는다. 소식 날짜가 그 주의 끝 날보다 늦거나 그 주 주가가 반대로 움직였으면 원인으로 쓰지 말고, 글에서도 `주가가 움직인 뒤에 나온 소식`으로만 다룬다.

이미 낸 칼럼(같은 질문 X): {published}

[사실] 기간 {since} ~ {until}
{facts}
"""


def prompt_of(ds):
    rows = []
    for g in ds["groups"]:
        rows.append(f"\n### 업종: {g['group']}")
        rows += [f"{k}. {f['text']}" for k, f in ds["facts"].items() if f["group"] == g["group"]]
    return PROMPT.format(icons=" · ".join(ICONS), published=" / ".join(CD.published_titles()), since=ds["since"], until=ds["until"], facts="\n".join(rows))


# ── 검사 ─────────────────────────────────────────────────

def essay_parts(d):
    """답의 글 조각 → [(번호, 글, refs)]."""
    out = [("title", d["title"], None)]
    out += [(k, d[k]["text"], d[k].get("refs") or []) for k in ("lead", "verdict", "highlight")]
    for i, s in enumerate(d["sections"], 1):
        out.append((f"S{i}-h", s["heading"], None))
        out += [(f"S{i}-{j}", p["text"], p.get("refs") or []) for j, p in enumerate(s["paras"], 1)]
    return out + [(f"F{i}", p["text"], p.get("refs") or []) for i, p in enumerate(d["flip"], 1)]


def shape(v):
    """답 꼴 — 어긋나면 ValueError(사슬의 다음 모델로)."""
    if v.get("write") is False:
        return v
    for k in ("lead", "verdict", "highlight"):
        if not (v.get(k) or {}).get("text"):
            raise ValueError(f"{k} 빠짐")
    if not v.get("title") or not v.get("group") or not 2 <= len(v.get("sections") or []) <= 6 or not v.get("flip"):
        raise ValueError("제목 · 업종 · 구획 · flip 꼴이 아님")
    if any(not s.get("heading") or not s.get("paras") or any(not p.get("text") for p in s["paras"]) for s in v["sections"]):
        raise ValueError("구획 꼴이 아님")
    return v


NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def nums(t):
    return {x.replace(",", "") for x in NUM.findall(re.sub(r"\d{1,2}번째", "", t))}   # `12월 3번째 주` 같은 차례는 사실의 숫자가 아니다


CLICHE = re.compile(r"(발목을? ?잡|직격탄|짓누|짓눌|억누|억눌|주가를 (?:누르|눌)|버팀목|역부족|뒷걸음|갉아먹|치솟|역대급|제동이|제동을|찬물)")
CAUSAL = re.compile(r"(악재|호재|우려|걱정|불안|부담|겹쳤|겹치|때문|영향|압력|덜어|심리)")
AFTER = re.compile(r"(뒤에 (?:나온|나왔|나와|발표|전해)|(?:하락|상승|움직)[가-힣]* 뒤|이후에 나온|나중에 나온|원인(?:이|은|으로)[^.]{0,12}(?:아니|될 수 없|보기 어렵))")
DAY = re.compile(r"(\d{1,2})월 (\d{1,2})일")


def day_of(m, d, until):
    """`12월 11일` → 날짜. 자료 기간이 해를 넘기면 앞 해로."""
    u = dt.date.fromisoformat(until)
    x = dt.date(u.year, int(m), int(d))
    return x if x <= u + dt.timedelta(days=1) else dt.date(u.year - 1, int(m), int(d))


def timing(d, ds):
    """원인으로 든 소식의 날짜 ↔ 주가가 움직인 주 → [(문단, 문제)]. 증권사 원인(C)은 리포트 날짜가 아니라 그 안의 일이 원인이라 방향만 본다."""
    F, out, ok = ds["facts"], [], set()
    where = lambda r: next((i for i, _, refs in essay_parts(d) if i[0] == "S" and r in (refs or [])), "verdict")   # noqa: E731
    for c in d.get("causes") or []:
        ref, p = str(c.get("ref")), F.get(str(c.get("price")), {})
        f, m = F.get(ref), re.search(re.escape(str(c.get("week"))) + r" (\d+% (?:상승|하락)|거의 제자리)", p.get("text", ""))
        if not f or not m or "~" not in str(c.get("week")):
            out.append((where(ref), f"원인으로 든 {ref} 의 주별 구간이 사실에 없음"))
            continue
        if not m.group(1).endswith(str(c.get("side"))):
            out.append((where(ref), f"{ref} 를 {c.get('side')} 원인으로 들었지만 {p['name']} 주가는 {c['week']} {m.group(1)}"))
            continue
        day, end = DAY.search(f["text"]), DAY.findall(c["week"])[-1]
        if ref[0] != "C" and day and day_of(*day.groups(), ds["until"]) > day_of(*end, ds["until"]):
            out.append((where(ref), f"{ref} 소식({day.group(0)})이 주가가 움직인 {c['week']} 보다 뒤 — 원인이 될 수 없음. 뒤에 나온 소식으로만 다룰 것"))
            continue
        ok.add(ref)
    late = [r for r in d["verdict"].get("refs") or [] if r[0] in "NB" and r in F and r not in ok]
    if late:
        out.append(("verdict", f"답의 근거 {late} 가 주가가 움직인 때와 맞대어지지 않음 — 답에서 빼거나 시점이 맞는 근거로 바꿀 것"))
    if not ok:
        out.append(("verdict", "시점이 맞는 원인이 하나도 없음"))
    # causes 에 적지 않고 원인처럼 돌려 쓴 소식 — 주가가 움직인 주가 끝난 뒤의 기사 · 의견을 우려 · 악재로 이어 쓴 문단
    good = [c for c in d.get("causes") or [] if str(c.get("ref")) in ok]
    sides = [c["side"] for c in good]
    ends = [day_of(*DAY.findall(c["week"])[-1], ds["until"]) for c in good if c["side"] == max(set(sides), key=sides.count)]   # 글이 설명하는 방향의 주만
    for i, t, refs in essay_parts(d):
        if i[0] != "S" or not refs or not ends or not CAUSAL.search(t) or AFTER.search(t):
            continue
        for x in refs:
            m = DAY.search(F[x]["text"]) if x[0] in "NB" and x in F and x not in ok else None
            if m and day_of(*m.groups(), ds["until"]) > max(ends):
                out.append((i, f"{x} 소식({m.group(0)})은 주가가 움직인 뒤에 나왔는데 원인처럼 읽힘 — 빼거나 `주가가 움직인 뒤에 나온 소식`이라고 밝힐 것"))
    return out


def py_check(d, ds):
    """파이썬 검사 → [{id, why}]."""
    import column_check as CC
    F, bad = ds["facts"], []
    say = lambda i, w: bad.append({"id": i, "why": w})   # noqa: E731
    banned = CC.banned_phrases() or []
    everything = set().union(*[nums(f["text"]) for f in F.values() if f["group"] == d["group"]] or [set()])
    if d["group"] not in {g["group"] for g in ds["groups"]}:
        say("title", f"업종 이름이 사실 목록에 없음: {d['group']}")
    if not d["title"].strip().endswith("?"):
        say("title", "제목이 질문 꼴이 아님")
    for i, t, refs in essay_parts(d):
        gone = [r for r in refs or [] if r not in F]
        if gone:
            say(i, f"없는 사실 번호 {gone}")
        have = everything if refs is None else set().union(*[nums(F[r]["text"]) for r in refs if r in F] or [set()])
        miss = sorted(nums(t) - have)
        if miss:
            say(i, f"단 번호의 사실에 없는 숫자 {miss}")
        hit = [w for w in CD.STYLE_AVOID + ["다만"] if w in t] + [m.group(0) for m in (CD.UPDOWN.search(t), CD.ADVICE.search(t), CD.GOOD.search(t), CD.BAD.search(t)) if m]
        hit += [p for rx, p, _ in banned if p not in CD.TERMS and rx.search(t)]
        if hit:
            say(i, f"쓰지 않는 말 {sorted(set(hit))}")
        if CLICHE.search(t):
            say(i, f"굳은 비유 `{CLICHE.search(t).group(0)}` — 무엇이 줄고 늘었는지 그대로")
        for w in number_style.problems(t):
            say(i, f"숫자 표기 {w}")
        src = " ".join(F[r]["text"] for r in refs or [] if r in F)
        if re.search(r"\d+년 만에", t) and not re.search(r"\d+년 만에", src):   # `2023년 11월 이후 가장 낮음` 은 자료가 그때부터라는 뜻 — 그 앞은 모른다
            say(i, "`n년 만에` — 사실에 없는 기간. `2023년 11월 이후`처럼 사실의 기간 그대로")
        flow = re.search(r"(매도세|매수세|숏커버링|투자자[가-힣]*[^.]{0,20}(?:돌아섰|팔았|팔아|사들였|몰렸))", t)
        if refs is not None and flow and flow.group(0)[:3] not in src:
            say(i, f"누가 사고팔았는지는 사실에 없음 `{flow.group(0)}`")
        top = [w for w in re.findall(r"역대|사상 최|최대 실적", t) if refs is not None and w not in src]
        if top or (refs is None and re.search(r"역대|사상 최", t)):
            say(i, "사실에 없는 최고 · 최대 표현(기간을 밝힐 것)")
        if re.search(r"[\"“”]", t):
            say(i, "따옴표 인용")
        if re.search(r"\b[PICTNB]\d+\b", t):
            say(i, "사실 번호가 글에 드러남")
        used = {F[r]["broker"] for r in refs or [] if r in F and F[r].get("broker")}
        if used and i[0] == "S" and not any(b in t for b in used):
            say(i, f"증권사 말인데 누구 말인지 없음 {sorted(used)}")
    bad += [{"id": i, "why": w} for i, w in timing(d, ds)]
    seen = []
    for i, t, _ in essay_parts(d):
        for s in CD.split_sents(t):
            k = CD._key(s)
            if len(k) >= 6 and any(len(k & o) / min(len(k), len(o)) >= 0.8 for o in seen):
                say(i, f"앞에서 한 말을 되풀이: {s[:40]}")
            if len(k) >= 6:
                seen.append(k)
    kinds = {r[0] for _, _, refs in essay_parts(d) for r in refs or []}
    if len(kinds & set("PICTNB")) < 3:
        say("title", f"재료가 {len(kinds)}갈래뿐")
    return bad


CONFIRM = """칼럼 검사에서 아래 문단이 걸렸다. 걸린 이유가 정말 맞는지 [근거]만 보고 다시 판정한다.
real = true 는 독자가 사실을 잘못 알게 될 때만이다: 근거에 없는 일 · 숫자를 사실처럼 적음, 회사 · 사람 · 방향 · 날짜가 뒤바뀜, 그 사람이 하지 않은 평가 · 비교를 그 사람 말로 적음.
real = false: 숫자들을 범위로 묶거나 일부만 적음, 다른 기간의 값을 기간을 밝혀 나란히 적음, 표현을 풀어 씀, 상식 설명, 여러 근거를 이은 필자의 결론, 걸린 이유 자체가 근거를 잘못 읽음.
JSON 만: {{"items": [{{"n": 1, "real": true, "fact": "판정의 바탕이 된 근거 구절"}}]}}

{rows}
"""


LITE = """아래 문단마다 달린 [근거]와 [문단]을 견줘 틀린 문단만 골라라. 틀린 것:
- 근거에 없는 회사의 일 · 숫자 · 날짜를 사실처럼 적음
- 근거와 방향이 반대(상승 원인을 하락 원인으로 등)이거나 다른 회사의 일을 옮겨 적음
- 어느 증권사 · 누구의 말인지 바꿔 적음, 전망을 이미 일어난 일로 적음
일반 상식 수준의 설명(재고가 쌓이면 주문이 준다 등)과, 여러 근거를 이은 필자의 결론은 틀린 것이 아니다. 근거의 일부만 적은 것, 이름을 조금 다르게 적은 것(법 이름 · 띄어쓰기), 반올림도 틀린 것이 아니다.
그리고 증권사 · 기관 · 사람이 말했다(봤다 · 짚었다 · 분석했다 등)고 적은 문장은 빠짐없이 said 에 하나씩 적는다. quotes = 그 말을 받쳐 주는 근거 속 구절을 글자 그대로, 근거마다 하나씩(이어 붙이지 않는다). 문장의 뜻 가운데 근거에 없는 비교 · 평가 · 결론이 하나라도 있으면 extra 에 그 부분을 적고, 없으면 빈칸.
JSON 만: {{"wrong": [{{"id": "", "why": "어느 말이 근거와 어떻게 다른지"}}], "said": [{{"id": "", "sentence": "", "quotes": [""], "extra": ""}}]}}

{rows}
"""


def lite_check(d, ds, pool):
    rows = []
    for i, t, refs in essay_parts(d):
        if refs is not None and i[0] != "F":   # F = 앞으로의 가정 — 근거와 다른 것이 당연
            rows.append(f"## {i}\n[근거] " + " / ".join(ds["facts"][r]["text"] for r in refs if r in ds["facts"]) + f"\n[문단] {t}")
    P = {i: refs for i, _, refs in essay_parts(d) if refs is not None}
    v = pool.generate_json(LITE.format(rows="\n\n".join(rows)), temperature=0.0, max_tokens=8000)
    bad = [{"id": w["id"], "why": "근거와 다름 — " + str(w.get("why", ""))} for w in v.get("wrong") or [] if isinstance(w, dict) and w.get("id") in P]
    flat = lambda t: re.sub(r"\W", "", t)   # noqa: E731
    for w in v.get("said") or []:   # 누가 한 말 — 근거 구절이 정말 사실에 있는지는 파이썬이 본다
        if not isinstance(w, dict) or w.get("id") not in P:
            continue
        q, src = [flat(str(x)) for x in w.get("quotes") or [] if x], flat(" ".join(ds["facts"][r]["text"] for r in P[w["id"]] if r in ds["facts"]))
        if w.get("extra"):
            bad.append({"id": w["id"], "why": f"그 사람이 하지 않은 말을 보탬 — {w['extra']}"})
        elif not q or not all(x in src for x in q):
            bad.append({"id": w["id"], "why": f"누가 한 말인데 받쳐 주는 사실이 없음 — {str(w.get('sentence'))[:80]}"})
    return confirm(bad, d, ds, pool)


def confirm(bad, d, ds, pool):
    """걸린 것을 다른 lite 모델이 한 번 더 — 둘 다 틀렸다고 한 것만 남긴다(12-27: `1 ~ 8% 하락` 같은 맞는 말을 한 모델이 틀렸다고 해 글이 막힘). 답이 빠진 줄은 걸린 채로."""
    if not bad:
        return bad
    T = {i: (t, refs) for i, t, refs in essay_parts(d)}
    rows = "\n\n".join(f"## {n}\n[근거] " + " / ".join(ds["facts"][r]["text"] for r in T[b["id"]][1] if r in ds["facts"]) + f"\n[문단] {T[b['id']][0]}\n[걸린 이유] {b['why']}"
                       for n, b in enumerate(bad, 1))
    chain = pool.chain
    try:
        pool.chain = chain[::-1]   # 첫 검사와 다른 모델 먼저
        v = pool.generate_json(CONFIRM.format(rows=rows), temperature=0.0, max_tokens=4000)
    finally:
        pool.chain = chain
    no = {x.get("n") for x in v.get("items") or [] if isinstance(x, dict) and x.get("real") is False}
    d.setdefault("_overruled", []).extend(b for n, b in enumerate(bad, 1) if n in no)   # 풀어 준 것도 기록에 남긴다
    return [b for n, b in enumerate(bad, 1) if n not in no]


FIX = """아래 칼럼의 몇 곳이 검사에 걸렸다. 걸린 곳만 고쳐 쓴다. 앞뒤 흐름이 이어지게, 규칙은 처음과 같다. 근거로 받칠 수 없는 말은 뺀다.
JSON 만: {{"fix": [{{"id": "걸린 곳 id", "text": "고친 글", "refs": ["사실 번호"]}}], "causes": [고친 글에 맞춘 causes 전체]}}

[걸린 곳]
{bad}

[칼럼]
{essay}

[처음 지시와 사실]
{prompt}
"""


def fix_prompt(d, bad, prompt):
    return FIX.format(bad="\n".join(f"- {b['id']}: {b['why']}" for b in bad), essay="\n".join(f"{i} {refs or ''}: {t}" for i, t, refs in essay_parts(d)), prompt=prompt)


def apply_fix(d, fixes):
    for f in fixes or []:
        i, t = f.get("id") or "", (f.get("text") or "").strip()
        if not t:
            continue
        refs = f.get("refs") or []
        m = re.fullmatch(r"S(\d+)-(h|\d+)", i)
        try:
            if i == "title":
                d["title"] = t
            elif i in ("lead", "verdict", "highlight"):
                d[i] = {"text": t, "refs": refs or d[i].get("refs")}
            elif m and m.group(2) == "h":
                d["sections"][int(m.group(1)) - 1]["heading"] = t
            elif m:
                p = d["sections"][int(m.group(1)) - 1]["paras"][int(m.group(2)) - 1]
                p.update(text=t, refs=refs or p.get("refs"))
            elif re.fullmatch(r"F\d+", i):
                p = d["flip"][int(i[1:]) - 1]
                p.update(text=t, refs=refs or p.get("refs"))
        except IndexError:
            pass
    return d


MAX_FIX = 2


def write(ds, pool, check_pool, budget=lambda: 9, wip=None):
    """→ (답, 남은 문제, 호출 기록). 고급 모델 = 쓰기 1회 + 걸린 곳 고쳐 쓰기 0 ~ MAX_FIX 회(budget() 이 남은 요청 수).
    wip = 쓰다 만 글 파일 — 고쳐 쓰기에서 서버가 막히면 다음 칸이 쓰기를 다시 부르지 않고 이어서 고친다."""
    prompt, calls = prompt_of(ds), []
    if wip and os.path.exists(wip):
        d = json.load(open(wip, encoding="utf-8"))
        calls.append(["이어 쓰기", "앞 칸 글"])
    else:
        d = pool.generate_json(prompt, temperature=0.6, validate=shape, max_tokens=48000)   # 생각 토큰이 같은 한도를 쓴다 — 16000 이면 생각만 하다 답 0(12-27)
        calls.append(["쓰기", pool.last_model])
    if d.get("write") is False:
        return d, [], calls

    def look():
        bad = py_check(d, ds) + lite_check(d, ds, check_pool)
        calls.append(["검사", check_pool.last_model])
        return bad
    rounds = d.setdefault("_rounds", [])
    save = lambda: wip and json.dump(d, open(wip, "w", encoding="utf-8"), ensure_ascii=False, indent=1)   # noqa: E731
    save()
    bad = look()
    while bad and len(rounds) < MAX_FIX and budget() > 0:
        v = pool.generate_json(fix_prompt(d, bad, prompt), temperature=0.3, max_tokens=32000)
        calls.append([f"고쳐 쓰기 {len(bad)}곳", pool.last_model])
        rounds.append({"bad": bad, "before": [[i, t, refs] for i, t, refs in essay_parts(d)]})
        apply_fix(d, v.get("fix"))
        d["causes"] = v.get("causes") or d.get("causes")
        save()
        bad = look()
    return d, bad, calls


# ── 글로 짓기 ─────────────────────────────────────────────

def charts(d, ds):
    F = ds["facts"]
    P = {f["name"]: f for k, f in F.items() if k[0] == "P" and f["group"] == d["group"]}
    names = [n for n in d.get("bar") or [] if n in P and not P[n]["index"]] or [n for n in P if n in d["lead"]["text"]]
    base = next((n for n, f in P.items() if f["index"]), None)
    out, one = {}, P.get(base) or {}
    if names and base:
        out["moves"] = {"kind": "bar", "title": "한 달 등락", "rows": [[n, P[n]["m1"]] for n in names] + [[base, one["m1"], True]]}
    for s in d["sections"]:
        f = F.get(s.get("chart") or "")
        if f and f.get("values") and not (not f["base"] and max(f["values"]) - min(f["values"]) < 0.3):   # % 지표가 거의 안 움직였으면 반올림이 톱니로 보여 그리지 않는다
            out[s["chart"]] = {"kind": "level", "title": f"{f['name']} ({f['base']} = 100)" if f["base"] else f"{f['name']} (%)", "name": f["name"], "labels": f["labels"], "values": f["values"]}
    return out


def to_md(d, ds, char="하락이"):
    F, ch = ds["facts"], charts(d, ds)
    used = [r for _, _, refs in essay_parts(d) for r in refs or [] if r in F]
    out = [f"# Newfact 칼럼 — {d['title'].strip()}", "", d["lead"]["text"], ""]
    if "moves" in ch:
        out += ["[차트:moves]", ""]
    out += ["[대결]", f"- {{{char}-말하기}} | {d['verdict']['text']}", "", "==" + d["highlight"]["text"].replace("==", "").replace("**", "") + "==", ""]
    for s in d["sections"]:
        out += [f"## {s['heading'].strip().rstrip('.')}", ""]
        for j, p in enumerate(s["paras"]):
            out += [p["text"], ""]
            if j == 0 and s.get("chart") in ch:
                out += [f"[차트:{s['chart']}]", ""]
    out += ["## 만약 결론이 다르다면", ""] + [f"- {p['text']}" for p in d["flip"]] + ["", "## 📌 자료 및 한계", ""]
    one = next((f for k, f in F.items() if k[0] == "P" and f["group"] == d["group"]), None)
    if one:
        out.append(f"- 주가 · 지수 = 야후 파이낸스 종가, {one['to']}까지. 한 달 등락 = {one['from']} 종가와 {one['to']} 종가를 견준 값.")
    out.append("- 주가가 움직인 원인 = 소식이 나온 날과 주가가 움직인 주를 맞대어 본 Newfact의 풀이. 증권사 · 기사가 원인이라고 말한 것은 글에 누구 말인지 적음.")
    for k in dict.fromkeys(r for r in used + [s.get("chart") for s in d["sections"]] if r and r[0] == "I" and r in F):
        out.append(f"- {F[k]['name']} = {F[k]['source']}" + (f", {F[k]['base']}을 100으로 놓은 값." if F[k]["base"] else "."))
    br = sorted({F[r]["broker"] for r in used if F[r].get("broker")})
    if br:
        out.append(f"- 증권사 리포트 = {' · '.join(br)}, {CD.md(ds['since'])} ~ {CD.md(ds['until'])}. 목표가 · 전망 · 원인 풀이는 각 증권사의 것이다.")
    if any(r[0] == "N" for r in used):
        out.append("- 기사 사실 = 같은 기간 기사에서 뽑은 사실. 2곳 이상 보도했거나 1급 매체 · 정부 발표가 낸 것만 싣는다.")
    if any(r[0] == "B" for r in used):
        out.append("- 방송 의견 = 같은 기간 증시 방송에서 말한 것. 의견은 말한 곳의 것이다.")
    return "\n".join(out) + "\n"


# ── 예약 ─────────────────────────────────────────────────

def fx_of(d, ds):
    """발행 코드(future-diary/publish_auto)가 읽는 draft-facts.json 꼴."""
    F = {k: f for k, f in ds["facts"].items() if f["group"] == d["group"]}
    P = [f for k, f in F.items() if k[0] == "P"]
    idx = [f for f in P if f["index"]]
    heads = [(str(i), s["heading"].strip().rstrip("."), s.get("icon") if s.get("icon") in ICONS else "bars") for i, s in enumerate(d["sections"], 1)]
    return {"method": "essay", "charts": charts(d, ds),
            "facts": {"묶음": [{"묶음": d["group"], "주가 등락": [{"이름": f["name"], "사실": f["text"]} for f in P if not f["index"]],
                              "우리 지표": [{"이름": f["name"], "마지막 달": f["month"], "작년 같은 달 대비": f["yoy"]} for k, f in F.items() if k[0] == "I"]}],
                      "지수": [{"이름": f["name"], "기간": f"한 달 = {f['from']} ~ {f['to']}", "사실": f["text"]} for f in idx]},
            "plan": {"sections": [{"id": i, "업종": h} for i, h, _ in heads]}, "ai": {"sections": [{"id": i, "heading": h, "icon": c} for i, h, c in heads]},
            "codes": {f["code"]: f["name"] for f in P if f["code"].isdigit()},
            "causes": [{**c, "소식": F.get(str(c.get("ref")), {}).get("text", "")} for c in d.get("causes") or []], "flip": d["flip"]}


def cmd_gather(a):
    """화 · 금 07시 — 재료 묶기 + 뉴스 · 방송 · 목표가 + 주가 · 사실 번호(AI 0) → 대기."""
    import column_context as CC
    now = dt.datetime.now(CD.KST)
    until, since = now.date().isoformat(), (now.date() - dt.timedelta(days=a.days)).isoformat()
    flows = json.load(open(a.flows, encoding="utf-8"))
    mat = CM.build(CM.load_jsonl(a.reports), CM.load_jsonl(a.claims), flows, since, until)
    CC.attach(mat, CC.build_ctx(since, until, a.kr_facts, a.us_news, a.broker_tg, a.us_broker, a.media))
    print(CC.log_line(mat))
    ds = dossier(mat, flows)
    folder = os.path.join(a.state, *(["test"] if a.test else []), until)
    os.makedirs(folder, exist_ok=True)
    for n, v in (("material.json", mat), ("dossier.json", ds)):
        json.dump(v, open(os.path.join(folder, n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if ds["groups"] and not any(f.get("index") for f in ds["facts"].values()):
        sys.exit("[essay] 지수 종가를 받지 못함 — 대기에 넣지 않음")
    if a.test:
        print(f"[essay] 시험 — 업종 {len(ds['groups'])}개 · 사실 {len(ds['facts'])}개 · 대기 안 바꿈")
        return
    st = CD.load_state(a.state)
    st["last_candidates"] = until
    st["pending"] = {"date": until, "at": now.isoformat(timespec="minutes"), "method": "essay", "tried": []} if ds["groups"] else None
    CD.save_state(a.state, st)
    print(f"[essay] 업종 {len(ds['groups'])}개 · 사실 {len(ds['facts'])}개 · 넘기지 않은 업종 {len(ds['left'])}개 · " + ("대기" if ds["groups"] else "쓸 업종 없음 — 이번 회차 쉼"))


def cmd_slot(a):
    """시도 칸 — 대기가 있으면 쓰고 검사. 과부하 = 다음 칸에서 다시, 검사에 걸림 = 그 업종을 빼고 다음 칸, 답할 재료 없음 = 회차 끝."""
    import llm_chain as L
    st = CD.load_state(a.state)
    p = st.get("pending")
    if not p or p.get("method") != "essay":
        print("[essay] 대기 없음")
        return
    now = dt.datetime.now(CD.KST)
    day = st["days"].setdefault(now.date().isoformat(), {"premium_req": 0, "day_out": [], "tries": []})
    pool, check_pool = L.LLMPool("column-essay", label="broker-essay"), L.LLMPool("column-check", label="broker-essay-check")
    steps = list(pool.chain)
    pool.chain = [x for x in steps if x not in day["day_out"]]
    before = day["premium_req"]
    used = lambda: sum(L.USAGE[x]["req"] for x in steps)   # noqa: E731
    left = lambda: CD.CAP_DAY - before - used()   # noqa: E731

    def note(res):
        day["premium_req"] = before + used()
        day["tries"].append({"at": f"{now:%H:%M}", "result": res})
        CD.save_state(a.state, st)
        print(f"[essay] {res} · 오늘 고급 요청 {day['premium_req']}/{CD.CAP_DAY}")
    if left() <= 0 or not pool.chain:
        return note("건너뜀 — " + ("하루 상한" if left() <= 0 else "두 모델 모두 하루 한도"))
    folder = os.path.join(a.state, p["date"])
    P = lambda n: os.path.join(folder, n)   # noqa: E731
    ds = json.load(open(P("dossier.json"), encoding="utf-8"))
    ds["groups"] = [g for g in ds["groups"] if g["group"] not in p["tried"]]
    keep = {g["group"] for g in ds["groups"]}
    ds["facts"] = {k: f for k, f in ds["facts"].items() if f["group"] in keep}
    try:
        d, bad, calls = write(ds, pool, check_pool, budget=left, wip=P("essay-wip.json"))
    except RuntimeError as e:
        out = [x for x in steps if re.search(rf"{x}: [^/]*하루 한도", str(e))]
        day["day_out"] = sorted(set(day["day_out"]) | set(out))
        return note("서버 과부하 · 한도 — 다음 칸에서 다시" if out or re.search(r"503|과부하|네트워크|한도", str(e)) else "답 꼴이 틀림 — 다음 칸에서 다시")
    if os.path.exists(P("essay-wip.json")):
        os.remove(P("essay-wip.json"))
    n = len(p["tried"]) + 1
    json.dump({"answer": d, "bad": bad, "calls": calls}, open(P(f"essay-{n}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if d.get("write") is False:   # 남은 업종을 모두 본 판단이라 회차를 끝낸다
        st["runs"].append({"date": p["date"], "pick": n, "title": "", "done": now.isoformat(timespec="minutes"), "method": "essay", "calls": calls, "groups": sorted(keep),
                           "ready": False, "block": ["답할 재료가 없어 쓰지 않음: " + str(d.get("why_not"))]})
        st["pending"] = None
        return note("쓰지 않음 — 답할 재료가 없음")
    char = CD.next_char()
    md = to_md(d, ds, char)
    open(P("draft.md"), "w", encoding="utf-8").write(md)
    json.dump(fx_of(d, ds), open(P("draft-facts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    plain = lambda t: t.replace("**", "").replace("==", "").strip()   # noqa: E731
    st["runs"].append({"date": p["date"], "pick": n, "title": plain(d["title"]), "done": now.isoformat(timespec="minutes"), "method": "essay", "calls": calls,
                       "left_issues": len(bad), "char": char, "slug": CD.slug_of(d, ds["until"]), "lead": CD.split_sents(plain(d["lead"]["text"]))[0],
                       "groups": [d["group"]], "verdict": plain(d["verdict"]["text"]), "ready": not bad, "block": [f"{b['id']}: {b['why']}" for b in bad]})
    if bad and d["group"] in keep and len(keep) > 1:
        p["tried"].append(d["group"])
    else:
        st["pending"] = None
    note("발행 대기" if not bad else f"발행 막음 {len(bad)}곳" + (" — 다음 칸은 다른 업종" if st["pending"] else " — 회차 끝"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prompt", "check", "write", "gather", "slot"])
    ap.add_argument("--material")
    ap.add_argument("--flows")
    ap.add_argument("--group")
    ap.add_argument("--answer")
    ap.add_argument("--out")
    ap.add_argument("--state", help="상태 저장소 broker-column 폴더(gather · slot)")
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--reports", nargs="*")
    ap.add_argument("--claims", nargs="*")
    ap.add_argument("--us-broker", nargs="*")
    for x in ("--kr-facts", "--us-news", "--broker-tg"):
        ap.add_argument(x)
    ap.add_argument("--media", action="store_true")
    ap.add_argument("--test", action="store_true", help="gather — broker-column/test/{날짜}/ 에만 쓰고 대기는 그대로")
    a = ap.parse_args()
    if a.cmd in ("gather", "slot"):
        CD._load_env(os.path.join(HERE, "..", "..", ".env"))
        return cmd_gather(a) if a.cmd == "gather" else cmd_slot(a)
    os.makedirs(a.out, exist_ok=True)
    P = lambda n: os.path.join(a.out, n)   # noqa: E731
    dump = lambda v, n: json.dump(v, open(P(n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)   # noqa: E731
    if a.cmd == "prompt":
        ds = dossier(json.load(open(a.material, encoding="utf-8")), json.load(open(a.flows, encoding="utf-8")), a.group)
        dump(ds, "dossier.json")
        open(P("prompt.txt"), "w", encoding="utf-8").write(prompt_of(ds))
        print(f"[essay] 업종 {len(ds['groups'])}개 · 사실 {len(ds['facts'])}개 · 넘기지 않은 업종 {len(ds['left'])}개 · {os.path.getsize(P('prompt.txt')) // 1024}KB")
        return
    ds = json.load(open(P("dossier.json"), encoding="utf-8"))
    if a.cmd == "check":
        d, calls = shape(json.load(open(a.answer, encoding="utf-8"))), []
        bad = [] if d.get("write") is False else py_check(d, ds)
    else:
        from llm_chain import LLMPool
        CD._load_env(os.path.join(HERE, "..", "..", ".env"))
        d, bad, calls = write(ds, LLMPool("column-essay", label="broker-essay"), LLMPool("column-check", label="broker-essay-check"))
        dump(d, "answer.json")
    dump({"bad": bad, "calls": calls, "write": d.get("write", True)}, "result.json")
    if d.get("write") is not False:
        open(P("draft.md"), "w", encoding="utf-8").write(to_md(d, ds))
    print(f"[essay] {'쓰지 않음' if d.get('write') is False else '씀'} · 남은 문제 {len(bad)}개 · 호출 {' · '.join(f'{k} {m}' for k, m in calls) or '없음'}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
