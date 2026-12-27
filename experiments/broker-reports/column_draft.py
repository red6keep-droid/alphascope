"""리포트 칼럼 — ② 후보 고르기 · ④ 초안 쓰기 (AI 각 1회).

    python experiments/broker-reports/column_draft.py candidates --material material.json --out candidates.json
    python experiments/broker-reports/column_draft.py draft --material material.json --candidates candidates.json --pick 1 \
        --out draft.md [--char 상승이|하락이]

- 비공개 기획: alphascope-docs doc/기획/시장-전망-리포트-기획.md 15절. 재료 = column_material.py 결과(작업 파일).
- 사실(숫자)은 파이썬이 만든다: 우리 업종 지표(작년 같은 달 대비) · 야후 종가 등락 — 모두 소수점 없이 반올림해서 넘긴다(칼럼 규칙 2절 11번).
  증권사에서 가져오는 것은 누구 것인지 밝힌 원인 풀이 · 목표가 변경뿐(2절 13번). 리포트 속 숫자는 넘기지 않는다.
- 쓰지 않는 표현 = 비공개 `doc/운영/문장-고침-기록.md` 1절 표를 읽어 프롬프트에 넣는다(표가 늘면 저절로 는다).
- 초안 끝 `### 발행 전 확인` = 자동 검사 기록(독자 화면에는 안 나감). 초안 · 후보는 공개 저장소에 두지 않는다.
- 사람 손질 없음(12-12 사용자): 고쳐 쓴 뒤에도 걸린 문장은 빼고, 제목 · 결론 · 소제목이 걸리거나 짜임이 깨지면 그 회차는 내지 않는다(gate).
  발행 = future-diary/publish_auto.py.
- 로그에는 개수 · 모델만(공개 Actions 로그).
사슬 = broker 와 같은 Gemini 3.1 lite → 3.5 lite (Groq 는 입력 · 출력 길이 때문에 못 받음, flash X).
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "kr-stocks"))
import design_kit as dk  # noqa: E402
import universe_kr as U  # noqa: E402

DOC = os.path.normpath(os.path.join(HERE, "..", "..", "..", "alphascope-docs", "doc"))
FIX_LOG = os.path.join(DOC, "운영", "문장-고침-기록.md")
CHAIN = ["gemini-lite31", "gemini-lite"]
N_GROUPS = 6   # 후보 프롬프트에 넘기는 묶음 수(점수 위에서) — 입력 토큰 상한(요청당 약 1만) 때문. 나머지 묶음은 material.json 에 그대로 남는다
SRC = {"kosis": "통계청", "tourism": "한국문화관광연구원"}


def _load_env(path):
    if os.path.exists(path):
        for ln in open(path, encoding="utf-8"):
            if "=" in ln and not ln.lstrip().startswith("#"):
                k, v = ln.strip().split("=", 1)
                os.environ.setdefault(k, v.strip().strip('"'))


def md(d):
    """2026-12-11 → 12월 11일"""
    y, m, dd = d[:10].split("-")
    return f"{int(m)}월 {int(dd)}일"


def ym(s):
    """2026-10 → 2026년 10월"""
    return f"{s[:4]}년 {int(s[5:7])}월"


def pct(v):
    return f"{'+' if round(v) > 0 else ''}{round(v)}%"


def source_of(key):
    t = (U.INDICATORS.get(key) or ("",))[0]
    return SRC.get(t) or ("한국은행" if re.fullmatch(r"\d{3}Y\d{3}", t) else "한국은행 자료로 계산")


def sym_names(groups):
    names = {s: n for s, n in U.SECTOR_ETF_LABEL.items()}
    for g in groups:
        for r in g["reports"]:
            c = str(r.get("stock_code") or "")
            if c[:6].isdigit() and r.get("stock_name"):
                names[f"{c[:6]}.KS"] = r["stock_name"]
            elif c and r.get("stock_name"):
                names[c] = r["stock_name"]
    names.update({"^KS11": "KOSPI", "^GSPC": "S&P 500"})
    return names


def avoid_list():
    """문장 고침 기록 1절 표 → `쓰지 않는 말 → 쓰는 말` 줄."""
    out = []
    try:
        for ln in open(FIX_LOG if os.path.exists(FIX_LOG) else os.environ.get("COLUMN_AVOID", FIX_LOG), encoding="utf-8"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) >= 3 and cells[0].isdigit():
                out.append(f"- {cells[1]} → {cells[2]}")
    except FileNotFoundError:
        pass
    return "\n".join(out)


# ── 사실 묶음 (파이썬이 반올림) ─────────────────────────────

def block(g, by, names, tag=None):
    """업종 묶음 하나 → 프롬프트용 사실. tag 가 있으면 그 쟁점의 원인만."""
    cs = [c for c in g["claims"] if (tag is None or c.get("tag") == tag) and c.get("tag") != "기타"]
    keys = {c["key"] for c in cs} if tag else {r["key"] for r in g["reports"]}
    rs = [r for r in g["reports"] if r["key"] in keys]
    ind = [{"이름": i["name"], "출처": source_of(i["key"]), "마지막 달": ym(i["last_month"]),
            "작년 같은 달 대비": [f"{int(m[5:7])}월 {pct(v)}" for m, v in i["yoy"]]} for i in g["indicators"][:3]]
    mv = [{"이름": names.get(s, s), "한 달 등락": pct(m["m1"]), "3개월 등락": pct(m["m3"]),
           "기간": f"한 달 = {md(m['d1'])} ~ {md(m['date'])} · 3개월 = {md(m['d3'])} ~ {md(m['date'])}" if m.get("d1") else ""}
          for s, m in g["moves"].items()]
    why = [{"증권사": c["broker"], "날짜": md(c["date"]), "대상": c.get("stock_name") or "업종", "주가 쪽": c.get("dir"), "갈래": c.get("tag"),
            "까닭": re.sub(r"\s*\d[\d,.]*\s*(%p|%|조|억|만|원|달러|배)", "", c.get("point") or "").strip(), "확인할 지표": c.get("check")} for c in cs]
    tgt = [{"증권사": r["broker"], "날짜": md(r["date"]), "회사": r.get("stock_name"), "의견": r.get("rating"),
            "목표가": f"{int(r['target']):,}원" if r.get("target") else None,
            "이전 목표가": f"{int(r['target_prev']):,}원" if r.get("target_prev") else None, "변경": r.get("target_dir")}
           for r in rs if r.get("target")]
    subj = sorted({w["대상"] for w in why})
    scope = "업종" if (not subj or "업종" in subj) else f"회사 {len(subj)}곳({' · '.join(subj)})"
    if scope != "업종":   # 회사 리포트의 원인은 그 회사 것 — 업종 ETF · 다른 회사 주가와 짝짓지 않게 그 회사 주가만 남긴다
        mv = [m for m in mv if m["이름"] in subj]
    tgt += [{"증권사": t["firm"], "날짜": md(t["day"]), "회사": t.get("name"), "의견": t.get("rating"),
             "목표가": money(t["pt"], g["market"]), "이전 목표가": money(t.get("pt_prior"), g["market"]), "변경": t.get("change")}
            for t in g.get("targets_more") or []]
    return {"묶음": g["group"], "까닭의 범위": scope, "우리 지표": ind, "주가 등락": mv, "증권사 까닭 풀이": why, "증권사 목표가": tgt,
            "리포트": len(rs), "증권사": sorted({r["broker"] for r in rs}), "분석가 수": len({r.get("analyst") for r in rs}),
            "뉴스": news_of(g), "방송": broadcast_of(g)}


# ── 뉴스 · 방송 재료 (column_context.py 가 묶음에 붙인 것) ─────────────
# 헌법 제13조: 한국 기사 = 수집기 eligible 을 넘은 사실 문장(낸 곳이 문장 안에) · 미국 기사 = 매체 이름 · 방송 = 한국 채널은 이름 없이, 의견은 말한 곳과 함께.

def money(v, market):
    if not v:
        return None
    return f"{int(v):,}원" if market == "kr" else f"${v:,.0f}" if v >= 100 else f"${v:,.2f}"


def news_of(g):
    out = []
    for e in g.get("news") or []:
        if "facts" in e:   # 한국 사건
            out.append({"날짜": md(e["day"]), "day": e["day"], "사건": e["event"], "보도": e.get("sources") or 0, "단계": e.get("stage") or "",
                        "회사": e.get("about") or [], "사실": [{"글": f["what"], "낸 곳": f.get("by") or ""} for f in e["facts"]], "출처": ""})
        else:              # 미국 기사
            out.append({"날짜": md(e["day"]), "day": e["day"], "사건": "", "보도": 0, "단계": e.get("stage") or "",
                        "회사": e.get("about") or [], "사실": [{"글": e["fact"], "낸 곳": ""}], "출처": e.get("source") or ""})
    return out


def broadcast_of(g):
    return [{"날짜": md(b["day"]), "day": b["day"], "주제": b.get("topic") or "", "채널": b.get("channel") or "", "회사": b.get("about") or [],
             "사실": b.get("facts") or [], "의견": b.get("opinions") or []} for b in g.get("broadcast") or []]


def facts_of(mat, names_of, sectors=None):
    """후보가 고른 묶음 이름들 → 사실 묶음 목록 + 지수 + 자료 줄."""
    by = {g["group"]: g for g in mat["groups"]}
    names = sym_names(mat["groups"])
    blocks = []
    for n in names_of:
        g = by.get(n)
        if not g:
            continue
        if n.startswith("주제:"):
            for s in g.get("sectors", []):
                if s in by and (not sectors or s in sectors) and s not in {b["묶음"] for b in blocks}:
                    b = block(by[s], by, names, tag=n[3:])
                    b["주제"] = n[3:]
                    blocks.append(b)
        elif n not in {b["묶음"] for b in blocks}:
            blocks.append(block(g, by, names))
    picked = [by[n] for n in names_of if n in by]   # 비교 지수 = 고른 묶음의 시장(미국 묶음이면 S&P 500) — 재료 전체 첫 묶음의 지수가 아니라
    idx = next((g["index"] for g in picked + mat["groups"] if g.get("index")), {})
    index = [{"이름": names.get(s, s), "한 달 등락": pct(m["m1"]), "3개월 등락": pct(m["m3"]),
              "기간": f"한 달 = {md(m['d1'])} ~ {md(m['date'])} · 3개월 = {md(m['d3'])} ~ {md(m['date'])}" if m.get("d1") else ""} for s, m in idx.items()]
    return {"지수": index, "묶음": blocks, "리포트 기간": f"{md(mat['since'])} ~ {md(mat['until'])}",
            "한국 채널": (mat.get("context") or {}).get("kr_channels") or []}


def charts_of(facts):
    """[차트:] 자리 — moves(한 달 등락 세로 막대, 비교 대상 = 지수) · ind_N(우리 지표 작년 같은 달 대비 선)."""
    ch = {"moves": {"kind": "bar", "title": "한 달 주가 등락", "rows": []}}
    seen = set()
    for b in facts["묶음"]:
        for m in b["주가 등락"]:
            if m["이름"] not in seen:
                seen.add(m["이름"])
                ch["moves"]["rows"].append([m["이름"], int(m["한 달 등락"].rstrip("%"))])
    for i in facts["지수"]:
        ch["moves"]["rows"].append([i["이름"], int(i["한 달 등락"].rstrip("%")), "비교 대상"])
    n = 0
    for b in facts["묶음"]:
        for i in b["우리 지표"]:
            if i["이름"] in seen:
                continue
            seen.add(i["이름"])
            n += 1
            ch[f"ind{n}"] = {"kind": "line", "title": f"{i['이름']}, 작년 같은 달 대비", "rows": i["작년 같은 달 대비"], "base": "작년과 같음"}
    return ch


def _published():
    """손으로 낸 편 + 자동으로 낸 리포트 칼럼(future-diary/column_index)."""
    sys.path.insert(0, os.path.join(HERE, "..", "future-diary"))
    import column_index
    return column_index.all_published()


def published_titles():
    try:
        return [v["title"] for v in _published().values()]
    except (FileNotFoundError, ValueError):
        return []


# ── ② 후보 ───────────────────────────────────────────────

CAND_PROMPT = """너는 한국 주식 칼럼의 기획자다. 아래는 지난 며칠 동안 증권사 리포트가 다룬 업종 · 주제 묶음이다.
묶음마다 증권사가 든 원인(누가 · 어느 쪽), 우리 업종 지표(작년 같은 달 대비), 주가 등락(지수와 견줌), 같은 기간 뉴스 사건 · 방송 주제가 있다.

칼럼 후보를 2개 또는 3개 골라라. 좋은 후보:
- 독자가 궁금해할 질문 하나로 묶인다(예: 지수와 반대로 간 업종은 왜 그랬나 · 같은 원인이 여러 업종에 같이 나왔나).
- 우리 지표와 주가가 증권사 원인을 받치거나 반대로 간다 — 둘 다 칼럼거리다.
- 반대 방향인 묶음 둘을 한 후보로 엮어도 된다(예: 국내 수요 하락 쪽 ↔ 해외 수요 상승 쪽).
- 증권사가 여럿이거나, 같은 대상에서 증권사끼리 방향이 갈렸으면 더 좋다.
- 같은 기간 뉴스 · 방송이 같은 일을 다뤘으면 더 좋다(뉴스 사건은 증권사 원인과 같은 업종 · 같은 회사의 것만 엮는다).

각 후보:
- title: 칼럼 제목 = 독자에게 묻는 질문 꼴 한 문장. 숫자를 넣는다면 아래 사실에 있는 값만, 소수점 없이.
- issue: 쟁점 한 줄(어느 증권사가 무엇을 원인으로 들었나).
- ours: 우리 지표 · 주가 한 줄(값은 아래 사실 그대로).
- groups: 쓰는 묶음 이름(아래 `묶음` 값 그대로) 1 ~ 2개.
- sectors: 그 묶음 안에서 쓰는 업종(`업종별`의 `업종` 값 그대로) 1 ~ 4개 — 질문과 관계없는 업종은 넣지 않는다.
- answer: 지금 사실로 본 결론 방향 한 줄.
- slug: 영문 주소에 쓸 영어 낱말 3 ~ 6개(소문자, 띄어쓰기로 구분). 업종 · 주제를 검색어 꼴로. 숫자 · 회사 이름 X.

- 이미 낸 칼럼과 같은 구도(같은 업종을 같은 원인으로 견줌)는 고르지 않는다.
- 원인과 숫자는 **같은 업종끼리만** 엮는다. 한 업종의 지표 · 주가를 다른 업종 리포트의 원인으로 풀지 않는다.
  `까닭의 범위`가 `회사`이면 그 원인은 그 회사 것이다 — 업종 전체 · 업종 지표 · 업종 주가의 원인으로 쓰지 않는다.
- 주가가 회사 하나뿐이면 그 회사 이름으로 쓴다(`관련주` · `업종 주가`로 넓히지 않는다).
- 아래 사실에 없는 원인 · 해석(예: 고점 논란 · 선반영)을 만들지 않는다.

말: 오른 것은 `상승`, 내린 것은 `하락`(오름 · 내림 · 폭등 · 급락 · 날아오르다 X — 크기는 숫자로). 업계 말(선반영 · 업황 · 외형 · 역성장) 대신 쉬운 말. 종목 등급 · 매수 · 매도 말 X.
JSON 만 답한다: {{"candidates": [{{"title": "", "issue": "", "ours": "", "groups": [""], "sectors": [""], "answer": "", "slug": ""}}]}}

이미 낸 칼럼 제목: {published}

지수: {index}

묶음:
{groups}
"""


def recent_groups(until, days=28):
    """지난 4주 안에 낸 리포트 칼럼이 쓴 묶음 — 같은 구도를 다시 고르지 않게 후보에서 뺀다(published.json `broker_groups`)."""
    try:
        pub = _published()
    except (FileNotFoundError, ValueError):
        return set()
    lim = (dt.date.fromisoformat(until) - dt.timedelta(days=days)).isoformat()
    return {g for v in pub.values() if v.get("published", "") >= lim for g in v.get("broker_groups", [])}


def cand_input(mat):
    """점수 위에서 N_GROUPS 묶음. 주제 묶음은 업종별로 쪼개 원인 · 지표 · 주가를 같은 업종끼리 붙여 넘긴다."""
    names = sym_names(mat["groups"])
    by = {g["group"]: g for g in mat["groups"]}
    used = recent_groups(mat["until"])
    top = [g for g in mat["groups"] if g["candidate"] and g["group"] not in used][:N_GROUPS]
    out = []
    for g in top:
        if g["group"].startswith("주제:"):
            bs = [block(by[s], by, names, tag=g["group"][3:]) for s in g.get("sectors", []) if s in by and s not in used]
        else:
            bs = [block(g, by, names)]
        out.append({"묶음": g["group"], "리포트": g["n_reports"], "증권사": g["brokers"], "분석가 수": g["n_analysts"],
                    "증권사끼리 갈린 쟁점": g.get("split_tags", []),
                    "업종별": [{"업종": b["묶음"], "까닭의 범위": b["까닭의 범위"], "리포트": b["리포트"],
                              "까닭": [f"{w['증권사']} · {w['대상']} · {w['주가 쪽']} · {w['까닭']}" for w in b["증권사 까닭 풀이"]],
                              "우리 지표": [f"{i['이름']} {i['마지막 달']} 작년 같은 달 대비 {(i['작년 같은 달 대비'] or [''])[-1]}" for i in b["우리 지표"]],
                              "주가 한 달": [f"{m['이름']} {m['한 달 등락']}" for m in b["주가 등락"]],
                              "뉴스": [f"{n['사건'] or n['사실'][0]['글']}" + (f" (보도 {n['보도']}곳)" if n["보도"] else "") for n in sorted(b.get("뉴스") or [], key=lambda x: -x["보도"])[:3]],
                              "방송": list(dict.fromkeys(x["주제"] for x in b.get("방송") or []))[:3]} for b in bs]})
    return out, names, used


def run_candidates(mat, pool):
    groups, names, used = cand_input(mat)
    idx = [f"{names.get(s, s)} 한 달 {pct(m['m1'])} · 3개월 {pct(m['m3'])}" for s, m in next((g["index"] for g in mat["groups"] if g.get("index")), {}).items()]
    prompt = CAND_PROMPT.format(published=" / ".join(published_titles()), index=" / ".join(idx), groups=json.dumps(groups, ensure_ascii=False, indent=1))
    valid = {g["묶음"] for g in groups}

    def check(v):
        cs = v.get("candidates") if isinstance(v, dict) else None
        if not cs or not 2 <= len(cs) <= 3:
            raise ValueError("후보 2 ~ 3개 아님")
        for c in cs:
            c["groups"] = [x for x in c.get("groups", []) if x in valid]
            if not c["groups"] or not c.get("title"):
                raise ValueError("묶음 이름 · 제목 빠짐")
        return v

    v = pool.generate_json(prompt, temperature=0.4, validate=check, max_tokens=3000)
    return {"made": dt.datetime.now().isoformat(timespec="seconds"), "model": pool.last_model, "since": mat["since"], "until": mat["until"],
            "groups_in": [g["묶음"] for g in groups], "groups_skipped": sorted(used), "candidates": v["candidates"], "picked": None, "prompt_chars": len(prompt)}


def strip_paren(s):
    return re.sub(r"\s*\([^)]*\)", "", s).strip()


# ── ④ 초안 — 파이썬 뼈대 · 고정 문장, AI 는 이음 문장만 ──────────────
# 숫자가 든 문장 · 표 · 자료 및 한계는 파이썬이 쓰고, AI 는 ⟦F1⟧ 표시로 고정 문장을 끼워 넣기만 한다(바꿀 수 없음).
# 고급 모델(column 사슬) = 초안 1회 + 걸린 문장 고쳐 쓰기 0 ~ 1회. 검사 = 파이썬 + lite 1회(문장 ↔ 증권사 원인).

STYLE_AVOID = ["면치 못", "심화", "시사", "지배적", "보증수표", "환호", "점쳤", "견조", "견고", "선반영", "업황", "외형", "역성장",
               "모멘텀", "차별화", "하방", "상방", "폭등", "폭락", "급등", "급락", "날아", "판이", "귀추", "따로 놀", "조정을 받",
               "올랐", "내렸", "오른 ", "내린 ", "오름세", "내림세"]   # 주가는 상승 · 하락, 목표가는 높임 · 낮춤
TERMS = {"상승", "하락", "긍정", "부정"}   # 문장 고침 기록의 화면 이름표 줄(24 · 25번)에서 온 말 — 글 속 문장에서는 쓴다   # 12-12 시험 초안에서 나온 업계 말 · 과장
ADVICE = re.compile(r"((아|어|여|해)야 한다|할 필요가 있다|눈여겨|주목해야)")
UPDOWN = re.compile(r"(오르|오를|올라|올려|밀어 ?올|끌어 ?올|내려가|내려갈|떨어지|떨어진|떨어졌)")   # 주가 · 값 = 상승 · 하락으로
GOOD = re.compile(r"(강세|호조|선전|좋은 흐름|탄탄)")
BAD = re.compile(r"(약세|부진|나쁜 흐름|힘을 잃)")
TOKEN = re.compile(r"⟦(F\d+)⟧")


def _num(s):
    return int(str(s).rstrip("%").replace("+", ""))


def _period(m):
    p = (m.get("기간") or "").split("·")[0].replace("한 달 =", "").strip()
    return p.split(" ~ ") if " ~ " in p else ("", "")


def move_sentence(m):
    v, (a, b) = _num(m["한 달 등락"]), _period(m)
    span = f"{a}부터 {b}까지 " if a else "한 달 동안 "
    name = m["이름"]
    if v == 0:
        return f"{name}{dk.josa_tail(name, '은')} {span}거의 그대로였다."
    return f"{name}{dk.josa_tail(name, '은')} {span}{abs(v)}% {'상승' if v > 0 else '하락'}했다."


def ind_sentences(i):
    """지표 하나 → 마지막 달 값 문장(숫자 1개) + 몇 달 연속이면 숫자 없는 문장 하나."""
    name = re.sub(r"\s*\([^)]*\)", "", i["이름"]).strip()
    vals = [(int(x.split("월")[0]), _num(x.split()[-1])) for x in i["작년 같은 달 대비"]]
    if not vals:
        return []
    up, down = ("높았다", "낮았다") if ("물가" in name or "지수" in name) else ("많았다", "적었다")
    mo, v = vals[-1]
    year = i["마지막 달"].split("년")[0]
    out = [f"{name}{dk.josa_tail(name, '은')} {year}년 {mo}월에 작년 같은 달보다 {abs(v)}% {up if v > 0 else down}." if v
           else f"{name}{dk.josa_tail(name, '은')} {year}년 {mo}월에 작년 같은 달과 같았다."]
    run = 0
    for _, x in reversed(vals):
        if v and (x > 0) == (v > 0) and x:
            run += 1
        else:
            break
    if run >= 3:
        out.append(f"{name}{dk.josa_tail(name, '은')} {vals[-run][0]}월부터 매달 작년보다 {up if v > 0 else down}.")
    return out


def plan_of(facts, charts):
    """구획 나누기 · 고정 문장 · 표. 업종 범위 묶음 = 구획 하나, 회사 범위 묶음은 주가가 상승한 회사 / 하락한 회사로 나눔."""
    fixed = {}

    def add(s):
        k = f"F{len(fixed) + 1}"
        fixed[k] = s
        return k

    ind_chart = {v["title"].split(",")[0]: k for k, v in charts.items() if k.startswith("ind")}
    lead = [add(move_sentence(i)) for i in facts["지수"]]
    sections = []
    for b in facts["묶음"]:
        moves = {m["이름"]: m for m in b["주가 등락"]}
        views = b["증권사 까닭 풀이"]
        subj = sorted({w["대상"] for w in views})
        if b["까닭의 범위"] == "업종" or len(subj) <= 2:
            units = [(b["묶음"], subj)]
        else:
            def side(c):
                if c in moves:
                    return _num(moves[c]["한 달 등락"]) >= 0
                ds = [w["주가 쪽"] for w in views if w["대상"] == c]
                return ds.count("상승 쪽") >= ds.count("하락 쪽")
            ups, downs = [c for c in subj if side(c)], [c for c in subj if not side(c)]
            units = [(f"{b['묶음']} · 주가 상승", ups), (f"{b['묶음']} · 주가 하락", downs)]
            units = [u for u in units if u[1]]
        for n, (label, comps) in enumerate(units):
            mv = [m for name, m in moves.items() if name in comps or b["까닭의 범위"] == "업종"]
            toks = [add(move_sentence(m)) for m in mv]   # 번호는 받은 순서대로, 본문에는 가장 크게 움직인 회사 하나만
            top = max(range(len(mv)), key=lambda n: abs(_num(mv[n]["한 달 등락"])), default=None)
            sec = {"id": f"S{len(sections) + 1}", "업종": label, "회사": [c for c in comps if c != "업종"],
                   "고정": [toks[top]] if top is not None else [], "표만": [t for n, t in enumerate(toks) if n != top], "지표": [],
                   "까닭": [w for w in views if w["대상"] in comps],
                   "목표가": [t for t in b["증권사 목표가"] if t["회사"] in comps],
                   "주가": mv, "차트": []}
            if n == 0:   # 업종 지표는 그 묶음 첫 구획에만
                for j, i in enumerate(b["우리 지표"][:2]):
                    ts = [add(s) for s in ind_sentences(i)]
                    (sec["고정"] if j == 0 else sec["표만"]).extend(ts)
                    sec["지표"].append(i)
                    key = ind_chart.get(i["이름"])
                    if key:
                        sec["차트"].append(key)
            sections.append(sec)
        # 뉴스 · 방송 = 회사 이름이 맞는 구획, 없으면(업종 이야기) 그 묶음 첫 구획
        mine = sections[-len(units):] if units else []
        for kind in ("뉴스", "방송"):
            for item in b.get(kind) or []:
                to = next((x for x in mine if set(item["회사"]) & set(x["회사"])), mine[0] if mine else None)
                if to is not None:
                    to.setdefault(kind, []).append(item)
    return {"fixed": fixed, "lead": lead, "sections": sections}


DRAFT_PROMPT = """너는 Newfact 의 칼럼 필자다. 파이썬이 숫자 문장 · 표를 이미 만들었다. 너는 그 사이를 잇는 문장을 쓴다.
독자 = 금융 지식이 없는 개인 투자자. 5분에 읽는 글.

제목(질문): {title}
쟁점: {issue}
기획자가 본 결론 방향: {answer} (아래 사실과 맞지 않으면 사실 쪽을 따른다)

[고정 문장] — 본문에는 ⟦F1⟧ 같은 표시로만 넣는다. 문장을 다시 쓰지 않는다. 표시마다 정확히 한 번, 정해진 자리에.
{fixed}

[첫 문단 고정 문장] {lead}

[구획] — 구획마다 넣을 고정 문장 표시 · 증권사 원인 풀이 · 반드시 이름을 쓸 회사
{sections}

[쓸 것]
- lead: 첫 문단 2 ~ 4문장. 첫 문단 고정 문장을 넣고, 이 글이 무엇을 묻는지 이어 주는 문장으로 끝낸다.
- verdict: 제목 질문에 대한 답 한 문장. 숫자 없이. 단서 없이 분명하게 쓰되, 주가가 움직인 원인을 우리 말로 단정하지 않는다 —
  원인은 누구 말인지 밝히거나(`증권사들은 ○○를 원인으로 든다`) 사실끼리 맞대어 쓴다(`수출은 늘었지만 주가는 하락했다`).
  `○○가 주가를 이끌었다` · `○○ 덕분에 상승했다` · `○○가 방향을 결정했다` 같은 인과 단정 X.
- highlight: 결론을 받치는 한 문장. 숫자 없이. 같은 규칙(인과 단정 X).
- sections: 구획마다 heading · body. heading = 그 구획의 주장 한 문장(명사 덩어리 X, 질문 X, 숫자 없이, 인과 단정 X — 사실 대조나 증권사 말로).
  body = 두세 문단(문단마다 2 ~ 4문장, 문단 사이는 빈 줄). 그 구획의 고정 문장 표시를 모두 넣는다. 증권사 원인은 누가 한 말인지 밝혀(`현대차증권은 ○○를 원인으로 들었다`)
  그 회사 이야기로만 쓴다. `반드시 이름을 쓸 회사`는 모두 한 번은 이름으로 쓴다. 결론과 반대 쪽 사실이 있으면 같이 둔다.
  구획마다 **굵게** 1곳, ==형광펜== 또는 !!강조색!! 1곳.
- slug: 이 글의 영문 주소에 쓸 영어 낱말 3 ~ 6개(소문자, 띄어쓰기로 구분). 업종 · 주제를 검색어 꼴로(예: `korea shipbuilding robot stocks`). 숫자 · 회사 이름 X.
- flip: `만약 결론이 다르다면` 아래 문단(이 말로 시작하지 않는다). 두세 문장. 결론이 뒤집히는 다음 통계 · 실적 발표 · 임상 결과 같은 일을 구체적으로. 숫자 없이.

[규칙]
- 숫자는 고정 문장에만 있다. 네가 쓰는 문장에는 숫자를 쓰지 않는다(`12월` 같은 달 이름 · `3곳` 같은 수는 된다).
- 고정 문장과 증권사 원인에 없는 사실 · 해석을 만들지 않는다. 주가가 하락한 회사를 좋은 흐름으로, 상승한 회사를 나쁜 흐름으로 쓰지 않는다.
- 모든 문장 칼럼 글 `~다` 체(`~습니다` X — 고정 문장과 같은 체). 짧은 문장. 쉬운 말.
- 증권사 원인은 위 목록의 말을 그대로 붙여 넣지 말고 문장으로 풀어 쓴다(굵게 강조로 원인 덩어리를 감싸지 않는다). 같은 원인을 두 번 쓰지 않는다. 오른 것은 상승 · 내린 것은 하락(`오름` · `내림` X).
- 증권사 문장을 옮기지 않는다. 따옴표 X. 종목 등급 · 매수 · 매도 · 추천 X. 독자에게 하라고 권하는 말 X.
  우리가 글을 어떻게 쓰는지 설명 X. `다만`으로 결론에 단서를 붙이지 않는다.
- 쓰지 않는 말(→ 쓰는 말):
{avoid}

JSON 만 답한다: {{"title": "", "slug": "", "lead": "", "verdict": "", "highlight": "", "sections": [{{"id": "S1", "heading": "", "body": ""}}], "flip": ""}}
"""

FIX_PROMPT = """너는 Newfact 칼럼의 고침 담당이다. 아래 문장들이 검사에 걸렸다. 걸린 원인을 고친 새 문장만 답한다.
- replace: 문장 번호(`title` = 제목 — 질문 꼴 유지) → 새 문장 하나(⟦F1⟧ 같은 표시가 있었으면 그대로 둔다). 지울 문장이면 빈 글자.
- add: 구획 번호 → 그 구획 끝에 더할 문장 하나(빠진 회사 이야기). 그 구획 증권사 원인 · 고정 문장에 있는 것만.
규칙은 처음 쓸 때와 같다: 숫자는 쓰지 않음, 없는 사실 · 해석 X, 쉬운 말, `~다` 체, 증권사 말은 누구 것인지 밝힘, 독자에게 권하는 말 X.

걸린 문장:
{items}

구획 재료:
{sections}

JSON 만: {{"replace": {{"번호": "새 문장"}}, "add": {{"S1": "문장"}}}}
"""

CHECK_PROMPT = """아래 [문장]마다 [재료]와 맞는지 본다. [재료] = 숫자 문장 · 증권사 원인 풀이.
틀린 것 = 재료에 없는 사실 · 원인 · 인과(예: `기대가 주가를 밀어올렸다` · `신중한 평가가 이어진다`처럼 재료가 말하지 않은 시장 해석)를 만든 것,
다른 회사 · 다른 증권사의 원인을 붙인 것, 주가 쪽(상승 쪽 · 하락 쪽)을 거꾸로 쓴 것.
결론(verdict) · 강조(highlight) · 소제목(-h)은 숫자 문장 전체와 맞는지 본다 — 지표와 주가가 반대로 움직였는데 지표가 주가를 정했다고 하면 틀린 것.
용어 풀이 · 이어 주는 말 · 질문을 던지는 말은 틀린 것이 아니다.
맞는 문장은 답하지 않는다. JSON 만: {{"wrong": [{{"id": "문장 번호", "why": "짧게"}}]}}

[재료]
{views}

[문장]
{sents}
"""


def split_sents(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text or "") if s.strip()]


def sentences(d):
    """AI 가 쓴 칸 → [(번호, 문장)]. 번호 = lead-1 · S1-h · S1-2 · flip-1 …"""
    out = [("title", (d.get("title") or "").strip())]
    out += [(f"lead-{n}", s) for n, s in enumerate(split_sents(d.get("lead")), 1)]
    out += [("verdict", (d.get("verdict") or "").strip()), ("highlight", (d.get("highlight") or "").strip("= ").strip())]
    for sec in d.get("sections", []):
        out.append((f"{sec['id']}-h", (sec.get("heading") or "").strip()))
        out += [(f"{sec['id']}-{n}", s) for n, s in enumerate(split_sents(sec.get("body")), 1)]
    out += [(f"flip-{n}", s) for n, s in enumerate(split_sents(d.get("flip")), 1)]
    return [(k, s) for k, s in out if s]


def py_checks(sents, plan, facts):
    """파이썬 검사 → 걸린 것 [{id, why}] + 빠진 회사 [{sec, company}] + 표시 문제(빠짐 · 겹침)."""
    avoid = [w for w in re.findall(r"`([^`]+)`", avoid_list().split("→")[0]) if "○" not in w]
    words = STYLE_AVOID + [w for ln in avoid_list().splitlines() for w in re.findall(r"`([^`○]+)`", ln.split("→")[0]) if w not in TERMS]
    moves = {m["이름"]: _num(m["한 달 등락"]) for b in facts["묶음"] for m in b["주가 등락"]}
    ind_names = sorted({strip_paren(i["이름"]) for b in facts["묶음"] for i in b["우리 지표"]} | {i["이름"] for b in facts["묶음"] for i in b["우리 지표"]}, key=len, reverse=True)
    bad, seen = [], {}
    for k, s in sents:
        plain = TOKEN.sub("", s)
        for t in TOKEN.findall(s):
            seen[t] = seen.get(t, 0) + 1
        bare = plain
        for nm in ind_names:   # 지표 이름 속 숫자(`방산 3품목 수출`)는 쓴 숫자가 아니다
            bare = bare.replace(nm, "")
        nums = [n for n in re.findall(r"\d[\d,]*", re.sub(r"\d{4}년|\d+월|\d+일|\d+곳|\d+개|\d+명|\d+분기", "", bare))]
        if k == "title":   # 제목은 재료에 있는 숫자면 된다(시범 편 `KOSPI가 44% 하락하는 동안` — 후보 제목에서 온 숫자)
            have = set(re.findall(r"\d[\d,]*", json.dumps(facts, ensure_ascii=False) + " ".join(plan["fixed"].values())))
            nums = [n for n in nums if n not in have]
        if nums:
            bad.append({"id": k, "why": f"숫자를 직접 씀({', '.join(nums)}) — 숫자는 고정 문장에만"})
        hit = [w for w in words if w and w in plain]
        if hit:
            bad.append({"id": k, "why": f"쓰지 않는 말: {', '.join(hit)}"})
        if re.search(r"(니다|세요)[.!?]?$", plain.strip()):
            bad.append({"id": k, "why": "`~습니다` 체 — 칼럼은 `~다` 체"})
        if UPDOWN.search(plain):
            bad.append({"id": k, "why": f"`{UPDOWN.search(plain).group(1)}` — 상승 · 하락으로"})
        if re.search(r"(^|\s)다만", plain):
            bad.append({"id": k, "why": "`다만` 으로 단서를 붙임"})
        if k.endswith("-h") and len(plain) > 40:
            bad.append({"id": k, "why": f"소제목이 김({len(plain)}자) — 주장 한 문장을 짧게"})
        if ADVICE.search(plain):
            bad.append({"id": k, "why": "독자에게 권하는 말"})
        for c, v in moves.items():
            if c in plain and ((v < 0 and GOOD.search(plain)) or (v > 0 and BAD.search(plain))):
                bad.append({"id": k, "why": f"{c} 주가 방향과 반대로 씀(한 달 {v}%)"})
    _ = avoid
    missing = []
    for sec in plan["sections"]:
        body = " ".join(s for k, s in sents if k.startswith(sec["id"] + "-"))
        missing += [{"sec": sec["id"], "company": c} for c in sec["회사"] if c not in body]
    body = set(plan["lead"]) | {t for s in plan["sections"] for t in s["고정"]}
    tok = {"없음": [t for t in plan["fixed"] if t in body and t not in seen], "겹침": [t for t, n in seen.items() if n > 1]}
    return bad, missing, tok


def section_text(plan, facts):
    out = []
    for sec in plan["sections"]:
        out.append(f"{sec['id']} ({sec['업종']}) — 고정 문장: {' '.join('⟦' + t + '⟧' for t in sec['고정']) or '없음'}"
                   f" · 반드시 이름을 쓸 회사: {' · '.join(sec['회사']) or '없음'}")
        for w in sec["까닭"]:
            out.append(f"  - {w['증권사']}({w['날짜']}) · {w['대상']} · {w['주가 쪽']} · {w['까닭']}")
        for t in sec["목표가"]:
            out.append(f"  - {t['증권사']}({t['날짜']}) · {t['회사']} 목표가 {({'상향': '높임', '하향': '낮춤', '유지': '그대로'}).get(t['변경'], t['변경'] or '')}")
    return "\n".join(out)


def tables(sec, facts):
    rows = []
    if sec["목표가"]:
        rows += ["**증권사 목표가**", "", "| 회사 | 증권사 | 날짜 | 목표가 | 이전 목표가 | 변경 |", "|---|---|---|---|---|---|"]
        rows += [f"| {t['회사']} | {t['증권사']} | {t['날짜']} | {t['목표가']} | {t['이전 목표가'] or '—'} | "
                 f"{({'상향': '높임', '하향': '낮춤', '유지': '그대로'}).get(t['변경'], t['변경'] or '—')} |" for t in sec["목표가"]]
        rows.append("")
    if sec.get("까닭 표") and sec["까닭"]:
        rows += ["**증권사가 든 원인**", "", "| 대상 | 증권사 | 날짜 | 주가 방향 | 원인 |", "|---|---|---|---|---|"]
        rows += [f"| {w['대상']} | {w['증권사']} | {w['날짜']} | {(w['주가 쪽'] or '').replace(' 쪽', '').replace('둘 다', '상승과 하락')} | {clean_cause(w) or tag_word(w.get('갈래'))} |" for w in sec["까닭"]]
        rows.append("")
    cell = lambda t: str(t or "—").replace("|", "/").replace("\n", " ")   # noqa: E731
    nr = []
    for n in sorted(sec.get("뉴스") or [], key=lambda x: x["day"]):   # 사건마다 한 줄(같은 사건의 비슷한 사실 여러 줄은 겹침)
        f = next((f for f in n["사실"] if table_ok(f["글"])), None)
        if f:
            nr.append(f"| {n['날짜']} | {cell(soften(f['글']))} | {cell(f['낸 곳'] or n['출처'])} | {str(n['보도']) + '곳' if n['보도'] else '—'} |")
    if nr:   # 거른 뒤 줄이 없으면 표 머리도 쓰지 않는다
        rows += ["**기사에서 나온 사실**", "", "| 날짜 | 사실 | 근거 | 보도 |", "|---|---|---|---|"] + nr + [""]
    br = []
    for b in sorted(sec.get("방송") or [], key=lambda x: x["day"]):
        br += [f"| {b['날짜']} | {cell(soften(t))} | 사실 | {cell(b['채널'] or '방송')} |" for t in b["사실"] if table_ok(t)]
        br += [f"| {b['날짜']} | {cell(soften(o['text']))} | 의견 | {cell(o['who'])} |" for o in b["의견"] if table_ok(o["text"])]
    if br:
        rows += ["**방송에서 나온 이야기**", "", "| 날짜 | 내용 | 구분 | 말한 곳 |", "|---|---|---|---|"] + br + [""]
    sec["_실은 표"] = {"뉴스": bool(nr), "방송": bool(br)}
    if sec.get("지표"):
        rows += ["**우리 지표, 작년 같은 달 대비**", "", "| 지표 | 달 | 작년 같은 달 대비 |", "|---|---|---|"]
        rows += [f"| {strip_paren(i['이름'])} | {x.split()[0]} | {x.split()[-1].replace('-', '−')} |" for i in sec["지표"] for x in i["작년 같은 달 대비"][-3:]]
        rows.append("")
    if sec["주가"]:
        rows += ["**주가 등락**", "", "| 회사 | 3개월 | 한 달 |", "|---|---|---|"]
        rows += [f"| {m['이름']} | {m['3개월 등락'].replace('-', '−')} | {m['한 달 등락'].replace('-', '−')} |" for m in sec["주가"]]
        rows += [f"| {i['이름']} | {i['3개월 등락'].replace('-', '−')} | {i['한 달 등락'].replace('-', '−')} |" for i in facts["지수"]]
        rows.append("")
    return rows


def sources(facts, mat, plan=None):
    out = []
    idx = facts["지수"][0] if facts["지수"] else None
    if idx:
        a, b = _period(idx)
        out.append(f"- 주가 · 지수 = 야후 파이낸스 종가, {b}까지. 한 달 등락 = {a} 종가와 {b} 종가를 견준 값.")
    seen = set()
    for blk in facts["묶음"]:
        for i in blk["우리 지표"][:2]:
            if i["이름"] not in seen:
                seen.add(i["이름"])
                out.append(f"- {strip_paren(i['이름'])} = {i['출처']}, {i['마지막 달']}까지. 작년 같은 달 대비.")
    brokers = sorted({b for blk in facts["묶음"] for b in blk["증권사"]})
    out.append(f"- 증권사 리포트 = {' · '.join(brokers)}이 {md(mat['since'])} ~ {md(mat['until'])}에 낸 리포트. 목표가 · 전망 · 원인 풀이는 각 증권사의 것이다.")
    secs = [b for b in facts["묶음"]]
    shown = [s.get("_실은 표") or {} for s in (plan or {}).get("sections", [])]   # 거른 뒤 실제로 실린 표만(빈 표의 자료 줄은 쓰지 않음)
    news_on = any(x.get("뉴스") for x in shown) if plan else True
    if news_on and any(n["사건"] for b in secs for n in b.get("뉴스") or []):
        out.append("- 한국 기사 사실 = 같은 기간 기사에서 뽑은 사실. 2곳 이상 보도했거나 1급 매체 · 정부 발표가 낸 것만 싣는다.")
    if news_on and any(not n["사건"] for b in secs for n in b.get("뉴스") or []):
        out.append("- 미국 기사 사실 = 같은 기간 보도 매체 기사에서 뽑은 사실. 매체 이름을 함께 적는다.")
    if (any(x.get("방송") for x in shown) if plan else True) and any(b.get("방송") for b in secs):
        out.append("- 방송 = 같은 기간 증시 방송 요약. 의견은 말한 곳을 함께 적고, 한국 방송의 숫자는 싣지 않는다.")
    if any(b["증권사 목표가"] for b in secs):
        out.append("- 목표가 = 증권사 리포트와 증권사 리서치 공식 채널. 목표가는 각 증권사의 것이다.")
    return out


def assemble(d, plan, facts, mat, char):
    fx = plan["fixed"]
    body_toks = set(plan["lead"]) | {t for s in plan["sections"] for t in s["고정"]}
    put = lambda s: re.sub(r"  +", " ", TOKEN.sub(lambda m: fx.get(m.group(1), "") if m.group(1) in body_toks else "", s))   # noqa: E731
    secs = {s["id"]: s for s in plan["sections"]}
    lines = [put(d.get("lead", "")).strip(), "", "[차트:moves]", "", "[대결]", f"- {{{char}-말하기}} | {d.get('verdict', '').strip()}", "",
             f"=={d.get('highlight', '').strip('= ').strip()}==", ""]
    for sec in d.get("sections", []):
        p = secs.get(sec.get("id"))
        if not p:
            continue
        lines += [f"## {sec.get('heading', '').strip().rstrip('.')}", "", put(sec.get("body", "")).strip(), ""]
        for k in p["차트"]:   # 그래프마다 빈 줄 — 붙으면 한 문단으로 읽혀 그래프로 바뀌지 않는다
            lines += [f"[차트:{k}]", ""]
        t = tables(p, facts)
        if t:
            fold = ("주가가 상승한 회사" if p["업종"].endswith("주가 상승") else "주가가 하락한 회사" if p["업종"].endswith("주가 하락") else p["업종"].removeprefix("us:"))
            lines += [f"[접기:{fold} 자세히 보기]", ""] + t + ["[/접기]", ""]
    flip = re.sub(r"^만약 결론이 다르다면[,은는]?\s*", "", put(d.get("flip", "")).strip())
    if flip:
        lines += ["## 만약 결론이 다르다면", "", flip, ""]
    lines += ["## 📌 자료 및 한계", ""] + sources(facts, mat, plan) + [f"- {x}" for x in d.get("fixed_note", [])]
    return "\n".join(lines)


PLACEHOLDER = {"문장", "새 문장", "번호", "문장 번호"}   # 고쳐 쓰기 AI 가 답 틀의 글자를 그대로 돌려준 것(12-12 첫 자동 초안 `… 문장`)
WORD_FIX = [("따로 놀까", "엇갈릴까"), ("따로 노는", "엇갈리는"), ("따로 놀았", "엇갈렸"), ("내렸을까", "하락했을까"), ("올랐을까", "상승했을까"), ("내렸는데", "하락했는데"), ("올랐는데", "상승했는데"),
            ("내렸다", "하락했다"), ("올랐다", "상승했다"), ("내린 ", "하락한 "), ("오른 ", "상승한 ")]   # 파이썬이 바로 바꾸는 낱말(후보 제목에서 온 것 포함)
CONJ = re.compile(r"^(하지만|그러나|반면|또한|그런데|그래서|이처럼)\s+")   # 칸 첫머리 접속어 — 앞 문장을 뺀 뒤 남으면 앞뒤가 안 맞는다
STRUCT = ("title", "verdict", "highlight")


def apply_fix(d, fix):
    """replace(문장 번호 → 새 문장) · add(구획 → 문장)를 AI 칸에 되돌려 넣는다. 답 틀 글자(`문장`)는 버린다."""
    rep = {k: v for k, v in (fix.get("replace") or {}).items() if isinstance(v, str) and v.strip() not in PLACEHOLDER}
    add = {k: v for k, v in (fix.get("add") or {}).items() if isinstance(v, str) and v.strip() not in PLACEHOLDER and len(v.strip()) >= 10}

    def redo(key, text):
        n, paras = 0, []
        for para in re.split(r"\n\s*\n", text or ""):
            out = []
            for s in split_sents(para):
                n += 1
                new = rep.get(f"{key}-{n}", s)
                if new:
                    out.append(new)
            if out:
                paras.append(" ".join(out))
        return "\n\n".join(paras)
    d["lead"] = redo("lead", d.get("lead"))
    d["flip"] = redo("flip", d.get("flip"))
    for k in STRUCT:
        d[k] = rep.get(k) or d.get(k)
    for sec in d.get("sections", []):
        sec["heading"] = rep.get(f"{sec['id']}-h") or sec.get("heading")
        sec["body"] = redo(sec["id"], sec.get("body")) + ((" " + add[sec["id"]]) if add.get(sec["id"]) else "")
    return d


def tidy(d):
    """파이썬이 바로잡는 것(AI 0): 정해진 낱말 바꾸기 · 칸 첫머리 접속어 떼기."""
    def fx(t):
        for a, b in WORD_FIX:
            t = (t or "").replace(a, b)
        return t

    def head(t):
        t = fx(t).strip()
        return CONJ.sub("", t)
    for k in STRUCT:
        d[k] = fx(d.get(k))
    d["lead"], d["flip"] = head(d.get("lead")), head(d.get("flip"))
    for sec in d.get("sections", []):
        sec["heading"], sec["body"] = fx(sec.get("heading")), head(sec.get("body"))
    return d


def lite_check(sents, plan, facts, check_pool, log, tag):
    """AI 가 쓴 문장 전부 ↔ 재료(숫자 문장 · 증권사 원인) — lite 1회. 실패하면 빈 목록(초안은 이어 감)."""
    bsents = [(k, TOKEN.sub("", s).strip()) for k, s in sents if TOKEN.sub("", s).strip()]
    if not bsents or not check_pool:
        return []
    views = section_text(plan, facts) + "\n숫자 문장:\n" + "\n".join(plan["fixed"].values())
    try:
        v = check_pool.generate_json(CHECK_PROMPT.format(views=views, sents="\n".join(f"{k}: {s}" for k, s in bsents)), temperature=0.0, max_tokens=2000)
        log["calls"].append((tag, check_pool.last_model))
        ids = dict(bsents)
        out = [{"id": w["id"], "why": "재료와 다름 — " + w.get("why", "")} for w in (v.get("wrong") or []) if isinstance(w, dict) and w.get("id") in ids]
    except Exception as e:  # noqa: BLE001
        log["calls"].append((tag + " 실패", str(e)[:80]))
        return []
    # 제목 · 결론 · 강조 · 소제목은 빼지 못해 걸리면 회차를 막는다 — lite 하나의 판정은 흔들리므로(12-12 맞는 결론을 틀렸다고 함) 다른 lite 모델도 틀렸다고 할 때만
    st = [b for b in out if b["id"] in STRUCT or b["id"].endswith("-h")]
    if st:
        import llm_chain
        p2 = llm_chain.LLMPool("column-check", label="broker-column-check2")
        p2.chain = [x for x in reversed(p2.chain) if llm_chain.STEPS[x]["model"] != check_pool.last_model] or p2.chain
        try:
            v2 = p2.generate_json(CHECK_PROMPT.format(views=views, sents="\n".join(f"{b['id']}: {ids[b['id']]}" for b in st)), temperature=0.0, max_tokens=1000)
            log["calls"].append((tag + " 재확인", p2.last_model))
            yes = {w.get("id") for w in (v2.get("wrong") or []) if isinstance(w, dict)}
        except Exception as e:  # noqa: BLE001
            log["calls"].append((tag + " 재확인 실패", str(e)[:80]))
            yes = set()
        out = [b for b in out if b not in st or b["id"] in yes]
    return out


def settle(d, plan, facts, check_pool, log, lite=True):
    """고쳐 쓴 뒤 마무리(사람 손질 없음, 12-12): 낱말 바로잡기 → 파이썬 + lite 다시 검사 → 걸린 문장 빼기(고정 문장 표시는 남김)
    → 빠진 고정 문장 붙이기. 제목 · 결론 · 강조 · 소제목은 뺄 수 없어 걸린 채 남긴다 → gate 가 그 회차를 막는다."""
    d = tidy(d)
    sents = sentences(d)
    bad, missing, tok = py_checks(sents, plan, facts)
    lite_bad = lite_check(sents, plan, facts, check_pool, log, "다시 검사") if lite else []
    lite_bad += [{"id": i, "why": f"{j} 와 같은 말을 되풀이"} for i, j in repeats(d, [c for x in plan["sections"] for c in x["회사"]])]
    keep = lambda i: i in STRUCT or i.endswith("-h")   # noqa: E731
    struct_lite = [b for b in lite_bad if keep(b["id"])]
    bad += lite_bad
    dropped = []
    for _ in range(3):
        drop = {b["id"] for b in bad if not keep(b["id"])}
        if not drop:
            break
        sd = dict(sents)
        dropped += [{"id": i, "text": sd.get(i, ""), "why": next(b["why"] for b in bad if b["id"] == i)} for i in sorted(drop)]
        d = apply_fix(d, {"replace": {i: " ".join(f"⟦{t}⟧" for t in TOKEN.findall(sd.get(i, ""))) for i in drop}})
        d = tidy(d)
        sents = sentences(d)
        bad, missing, tok = py_checks(sents, plan, facts)
        bad += [b for b in struct_lite if b not in bad]
    if dropped:
        log["calls"].append(("문장 뺌", f"{len(dropped)}개"))
    # 빠진 고정 문장은 그 구획 끝에 붙인다(버리지 않음)
    for t in tok["없음"]:
        for sec in d.get("sections", []):
            p = next((x for x in plan["sections"] if x["id"] == sec["id"]), None)
            if p and t in p["고정"]:
                sec["body"] = (sec.get("body") or "") + f" ⟦{t}⟧"
                break
        else:
            if t in plan["lead"]:
                d["lead"] = (d.get("lead") or "") + f" ⟦{t}⟧"
    return d, {"bad": bad, "missing": missing, "tok": tok, "dropped": dropped}


def draft(mat, cand, pool, check_pool, char, budget=lambda: 9):
    """budget() = 오늘 남은 고급 모델 요청 수(하루 상한 CAP_DAY) — 사슬 길이를 그만큼으로 줄여 부른다."""
    facts = facts_of(mat, cand["groups"], cand.get("sectors"))
    charts = charts_of(facts)
    plan = plan_of(facts, charts)
    fixed_text = "\n".join(f"⟦{k}⟧ {v}" for k, v in plan["fixed"].items())
    words = avoid_list() + "\n" + "\n".join(f"- `{w}` → 쉬운 말" for w in STYLE_AVOID)
    prompt = DRAFT_PROMPT.format(title=cand["title"], issue=cand.get("issue", ""), answer=cand.get("answer", ""), fixed=fixed_text,
                                 lead=" ".join(f"⟦{t}⟧" for t in plan["lead"]), sections=section_text(plan, facts), avoid=words)

    def shape(v):
        if not isinstance(v, dict) or not v.get("sections") or not v.get("verdict"):
            raise ValueError("칸 빠짐")
        return v

    log = {"prompt_chars": len(prompt), "calls": []}
    chain = list(pool.chain)
    pool.chain = chain[:max(0, budget())]
    if not pool.chain:
        raise RuntimeError("하루 상한 — 고급 모델 요청을 오늘 다 씀")
    d = tidy(pool.generate_json(prompt, temperature=0.5, validate=shape, max_tokens=16000))
    log["calls"].append(("초안", pool.last_model))
    # 검사 1 — 파이썬, 검사 2 — lite(AI 문장 전부 ↔ 재료)
    sents = sentences(d)
    bad, missing, tok = py_checks(sents, plan, facts)
    bad += lite_check(sents, plan, facts, check_pool, log, "검사")
    first = {"bad": bad, "missing": missing, "tok": tok}
    # 고쳐 쓰기 — 걸린 문장만, 고급 모델 1회
    fixed = False
    pool.chain = chain[:max(0, budget())]
    if (bad or missing) and not pool.chain:
        log["calls"].append(("고쳐 쓰기 건너뜀", "하루 상한"))
    elif bad or missing:
        sd = dict(sents)
        items = [f"{b['id']}: {sd.get(b['id'], '')} ← {b['why']}" for b in bad]
        items += [f"{m['sec']} 끝에 더하기: {m['company']} 이야기가 빠짐" for m in missing]
        try:
            fix = pool.generate_json(FIX_PROMPT.format(items="\n".join(items), sections=section_text(plan, facts)),
                                     temperature=0.3, max_tokens=16000)   # 생각 토큰이 출력 한도를 같이 써서 6000 이면 JSON 이 잘렸다(12-12)
            d = apply_fix(d, fix if isinstance(fix, dict) else {})
            log["calls"].append(("고쳐 쓰기", pool.last_model))
            fixed = True
        except Exception as e:  # noqa: BLE001
            log["calls"].append(("고쳐 쓰기 실패", str(e)[:80]))
    d, last = settle(d, plan, facts, check_pool, log, lite=fixed)   # 고쳐 쓴 문장은 lite 로 한 번 더 본다
    pool.chain = chain[:max(0, budget())]
    d, last = fix_struct(d, last, plan, facts, pool, check_pool, log)
    return d, plan, facts, charts, log, first, last


def fix_struct(d, last, plan, facts, pool, check_pool, log):
    """제목 · 결론 · 강조 · 소제목이 걸린 채 남으면(빼면 글이 안 됨) 그것만 고급 모델로 한 번 더 고쳐 쓴다 — 아니면 초안 전체를 버리게 된다.
    pool.chain 이 비면(하루 상한) 건너뜀 → gate 가 막는다."""
    sb = [b for b in last["bad"] if b["id"] in STRUCT or b["id"].endswith("-h")]
    if not sb or not pool.chain:
        return d, last
    sd = dict(sentences(d))
    items = [f"{b['id']}: {sd.get(b['id'], '')} ← {b['why']}" for b in sb]
    try:
        fix = pool.generate_json(FIX_PROMPT.format(items="\n".join(items), sections=section_text(plan, facts) + "\n숫자 문장:\n" + "\n".join(plan["fixed"].values())),
                                 temperature=0.3, max_tokens=16000)
        d = apply_fix(d, fix if isinstance(fix, dict) else {})
        log["calls"].append(("제목 · 결론 고쳐 쓰기", pool.last_model))
    except Exception as e:  # noqa: BLE001
        log["calls"].append(("제목 · 결론 고쳐 쓰기 실패", str(e)[:80]))
        return d, last
    d, again = settle(d, plan, facts, check_pool, log)
    again["dropped"] = last["dropped"] + again["dropped"]
    return d, again


# ── ④-2 파이썬 틀 — 제목 · 첫 문단 · 결론 · 강조 · 소제목 · 본문 · 만약 칸을 모두 사실 묶음에서 조립(AI 0) ──────────────
# AI 가 자유롭게 쓰던 칸에서 사실과 어긋난 글이 나와(12-15 둘째 자동 편) 문장 틀을 파이썬에 둔다. 낱말은 사실 묶음의 것만 쓴다.

FRAME = os.environ.get("COLUMN_FRAME", "ai")   # ai = AI 가 칸을 씀(지금 운영) · py = 파이썬 틀
TAG_WORD = {"수요(해외)": "해외 수요", "수요(국내)": "국내 수요", "실적(지난 분기)": "지난 분기 실적", "실적(추정 변경)": "실적 추정 변경",
            "설비 · 증설": "설비 증설", "규제 · 법 · 정책": "규제와 정책", "밸류에이션": "주가 수준", "자산효과(증시)": "증시 자산효과"}


def tag_word(t):
    return TAG_WORD.get(t, strip_paren(t or "")) or "실적"


def avoid_words():
    return STYLE_AVOID + [w for ln in avoid_list().splitlines() for w in re.findall(r"`([^`○]+)`", ln.split("→")[0]) if w not in TERMS]


def clean_cause(w):
    """증권사 원인 한 줄을 문장에 그대로 끼워도 되나 — 숫자 · 쓰지 않는 말 · 좋다 나쁘다 말이 있으면 None(갈래 이름으로 대신 쓴다)."""
    t = (w.get("까닭") or "").strip().rstrip(".")
    if not t or len(t) > 40 or re.search(r"\d", t) or any(x and x in t for x in avoid_words()) \
            or UPDOWN.search(t) or ADVICE.search(t) or GOOD.search(t) or BAD.search(t) or re.search(r"[|\[\]⟦⟧`*=!]", t):
        return None
    return t


def join_names(xs):
    xs = list(dict.fromkeys(xs))
    if len(xs) == 2:
        return f"{xs[0]}{dk.josa_tail(xs[0], '과')} {xs[1]}"
    return " · ".join(xs)


def _ind_word(i):
    """지표 하나 → (이름, 지금 말, 반대로 바뀌는 말) — `높았다` · `낮아지면`. 값이 0 이면 None."""
    name = strip_paren(i["이름"])
    vals = [_num(x.split()[-1]) for x in i["작년 같은 달 대비"]]
    if not vals or not vals[-1]:
        return None
    price = "물가" in name or "지수" in name
    up = vals[-1] > 0
    now = ("높았다" if up else "낮았다") if price else ("많았다" if up else "적었다")
    turn = ("낮아지" if up else "높아지") if price else ("적어지" if up else "많아지")
    return name, now, turn, up


def _top_tags(cs, n=2):
    cnt = {}
    for w in cs:
        t = tag_word(w.get("갈래"))
        cnt[t] = cnt.get(t, 0) + 1
    return [t for t, _ in sorted(cnt.items(), key=lambda kv: -kv[1])][:n]


def py_draft(facts, plan, cand=None):
    """사실 묶음 · 구획 계획 → AI 답과 같은 꼴(title · lead · verdict · highlight · sections · flip)."""
    W = {True: "상승", False: "하락"}
    movers = {}
    for sec in plan["sections"]:
        for m in sec["주가"]:
            movers.setdefault(m["이름"], _num(m["한 달 등락"]))
    ups, downs = [n for n, v in movers.items() if v > 0], [n for n, v in movers.items() if v < 0]
    sectors = list(dict.fromkeys(b["묶음"] for b in facts["묶음"]))

    def subj(names):
        return join_names(names) if len(names) <= 3 else f"{'와 '.join(sectors) if len(sectors) == 2 else ', '.join(sectors)} {len(names)}곳"
    idx = facts["지수"][0] if facts["지수"] else None
    iv = _num(idx["한 달 등락"]) if idx else 0
    claims = [w for sec in plan["sections"] for w in sec["까닭"]]
    inds = [x for x in (_ind_word(b["우리 지표"][0]) for b in facts["묶음"] if b["우리 지표"]) if x]
    # 제목
    if ups and downs:
        title = f"{subj(ups)}{dk.josa_tail(subj(ups), '은')} 상승하고 {subj(downs)}{dk.josa_tail(subj(downs), '은')} 하락했는데, 무엇이 달랐을까?"
        mv_line = f"{subj(ups)}{dk.josa_tail(subj(ups), '은')} 상승했고 {subj(downs)}{dk.josa_tail(subj(downs), '은')} 하락했다."
    elif ups or downs:
        who, d = subj(ups or downs), W[bool(ups)]
        vs = [abs(v) for v in movers.values() if v]
        if idx and iv and (iv > 0) != bool(ups):
            how = f"왜 {d}했을까"
        elif idx and iv:
            how = f"왜 더 크게 {d}했을까" if min(vs) > abs(iv) else f"왜 덜 {d}했을까" if max(vs) < abs(iv) else f"왜 함께 {d}했을까"
        else:
            how = f"왜 {d}했을까"
        head = f"{idx['이름']}{dk.josa_tail(idx['이름'], '이')} {abs(iv)}% {W[iv > 0]}하는 동안, " if idx and iv else ""
        title = f"{head}{who}의 주가는 {how}?"
        mv_line = f"{who}의 주가는 {d}했다."
    else:
        title = f"증권사는 {join_names(sectors)}에서 무엇을 원인으로 들었을까?"
        mv_line = ""
    # 첫 문단 = 지수 고정 문장 + 주가 방향 + 지표 방향(숫자 없이 — 숫자는 구획의 고정 문장에)
    ind_line = ""
    if inds:
        parts = [f"{n}{dk.josa_tail(n, '은')} 작년보다 {now}" for n, now, _, _ in inds]
        ind_line = " ".join(x[:-1] + "고" for x in parts[:-1]) + (" " if len(parts) > 1 else "") + parts[-1] + "."
    lead = " ".join(x for x in [" ".join(f"⟦{t}⟧" for t in plan["lead"]), ("같은 기간 " + mv_line) if mv_line and plan["lead"] else mv_line, ind_line] if x)

    # 결론 = 증권사가 가장 많이 든 원인 갈래
    def side(d):
        return [w for w in claims if w["주가 쪽"] == f"{d} 쪽"] or claims

    def of(names, d):   # 그 회사들에 나온 원인 가운데 주가가 실제로 간 방향으로 든 것만(상승한 회사의 하락 원인을 섞지 않는다)
        return [w for w in claims if w["대상"] in names and w["주가 쪽"] == f"{d} 쪽"]

    def tags_obj(ts):
        t = join_names(ts)
        return t + dk.josa_tail(ts[-1], "을")
    if ups and downs:
        tu, td = _top_tags(of(ups, "상승"), 1), _top_tags(of(downs, "하락"), 1)
        if tu and td and tu == td:
            verdict = f"주가가 상승한 곳과 하락한 곳 모두 증권사 원인으로 {tu[0]}{dk.josa_tail(tu[0], '이')} 가장 많이 나왔다."
        elif tu and td:
            verdict = f"주가가 상승한 곳에서는 {tu[0]}{dk.josa_tail(tu[0], '이')}, 하락한 곳에서는 {td[0]}{dk.josa_tail(td[0], '이')} 증권사 원인으로 가장 많이 나왔다."
        else:
            t = _top_tags(claims, 1)
            verdict = f"증권사 원인으로 {t[0]}{dk.josa_tail(t[0], '이')} 가장 많이 나왔다." if t else ""
    else:
        d = W[bool(ups)] if (ups or downs) else "상승"
        cs = side(d)
        brokers = list(dict.fromkeys(w["증권사"] for w in cs))
        if not cs:
            verdict = ""
        elif len(brokers) <= 2:
            per = [(b, _top_tags([w for w in cs if w["증권사"] == b], 1)[0]) for b in brokers]
            if len({t for _, t in per}) == 1:
                verdict = f"{join_names(brokers)}{dk.josa_tail(brokers[-1], '은')} {tags_obj([per[0][1]])} 주가 {d}의 원인으로 든다."
            else:
                verdict = ", ".join(f"{b}{dk.josa_tail(b, '은')} {tags_obj([t])}" for b, t in per) + f" 주가 {d}의 원인으로 든다."
        else:
            verdict = f"증권사 {len(brokers)}곳은 {tags_obj(_top_tags(cs))} 주가 {d}의 원인으로 가장 많이 든다."
    # 강조 = 지표와 주가를 맞댄 한 문장(엇갈린 묶음을 먼저)
    pairs = []
    for b in facts["묶음"]:
        iw = _ind_word(b["우리 지표"][0]) if b["우리 지표"] else None
        mv = [(m["이름"], _num(m["한 달 등락"])) for m in b["주가 등락"] if _num(m["한 달 등락"])]
        if iw and mv:
            same = {v > 0 for _, v in mv}
            who = join_names([n for n, _ in mv]) if len(same) == 1 and len(mv) <= 3 else max(mv, key=lambda x: abs(x[1]))[0]
            up = (max(mv, key=lambda x: abs(x[1]))[1] > 0) if len(same) > 1 else same.pop()
            pairs.append((iw[3] != up, f"{iw[0]}{dk.josa_tail(iw[0], '은')} 작년보다 {iw[1][:-1]}{'는데' if iw[3] != up else '고'} {who} 주가는 {W[up]}했다."))
    highlight = sorted(pairs, key=lambda x: not x[0])[0][1] if pairs else (f"{idx['이름']}{dk.josa_tail(idx['이름'], '이')} {W[iv > 0]}하는 동안 {mv_line}" if idx and iv and mv_line else mv_line)
    # 구획
    secs, d_causes = [], []
    for sec in plan["sections"]:
        sec["까닭 표"] = True
        cs, comps = sec["까닭"], sec["회사"]
        mv_tok = sec["고정"][0] if sec["주가"] and sec["고정"] else None
        ind_toks = sec["고정"][1:] if mv_tok else sec["고정"]
        label = sec["업종"]
        where = (f"주가가 상승한 {label.split(' · ')[0]} {len(comps)}곳" if label.endswith("주가 상승") else
                 f"주가가 하락한 {label.split(' · ')[0]} {len(comps)}곳" if label.endswith("주가 하락") else label)
        if len(comps) == 1 and cs:
            w = cs[0]
            t = tag_word(w.get("갈래"))
            heading = f"{w['증권사']}{dk.josa_tail(w['증권사'], '은')} {comps[0]}의 {t}{dk.josa_tail(t, '을')} 원인으로 들었다"
            if len(heading) > 40:
                heading = f"{comps[0]}의 원인은 {t}{dk.josa_tail(t, '이')} 꼽혔다"
        elif cs:
            t = _top_tags(cs, 1)[0]
            heading = f"증권사는 {where}에서 {t}{dk.josa_tail(t, '을')} 가장 많이 들었다"
            if len(heading) > 40:
                heading = f"{where}의 원인은 {t}{dk.josa_tail(t, '이')} 가장 많았다"
        else:
            heading = f"{where}의 지표와 주가"
        said, bold = [], False
        causes = d_causes
        for who in (comps or ["업종"]):
            mine = [w for w in cs if w["대상"] == who] or ([] if comps else cs)
            if not mine:
                continue
            w = mine[0]
            c = clean_cause(w) or tag_word(w.get("갈래"))
            c_txt = c if bold else f"**{c}**"
            bold = True
            way = {"상승 쪽": "주가 상승의 원인으로", "하락 쪽": "주가 하락의 원인으로"}.get(w["주가 쪽"], "주가를 가를 원인으로")
            name = who if who != "업종" else label
            said.append(f"{w['증권사']}{dk.josa_tail(w['증권사'], '은')} {w['날짜']} {name}에서 {c_txt}{dk.josa_tail(c, '을')} {way} 들었다.")
            if clean_cause(w):   # 원인 글을 그대로 끼운 문장만 AI 가 풀어 쓸 수 있다(갈래 이름으로 대신 쓴 문장은 그대로)
                causes.append({"id": f"C{len(causes) + 1}", "py": said[-1], "증권사": w["증권사"], "날짜": w["날짜"], "대상": name, "주가 쪽": w["주가 쪽"], "까닭": c})
            other = next((x for x in mine[1:] if x["주가 쪽"] in ("상승 쪽", "하락 쪽") and w["주가 쪽"] in ("상승 쪽", "하락 쪽") and x["주가 쪽"] != w["주가 쪽"]), None)
            if other:   # 양쪽 근거를 나란히(칼럼 규칙 2절 5번) — 같은 대상에 반대 방향으로 든 원인 하나
                c2 = clean_cause(other) or tag_word(other.get("갈래"))
                way2 = "주가 상승의 원인으로" if other["주가 쪽"] == "상승 쪽" else "주가 하락의 원인으로"
                said.append(f"{other['증권사']}{dk.josa_tail(other['증권사'], '은')} {other['날짜']} {name}에서 {c2}{dk.josa_tail(c2, '을')} {way2} 들었다.")
                if clean_cause(other):
                    causes.append({"id": f"C{len(causes) + 1}", "py": said[-1], "증권사": other["증권사"], "날짜": other["날짜"], "대상": name, "주가 쪽": other["주가 쪽"], "까닭": c2})
        paras = []
        if ind_toks:
            paras.append(" ".join(f"⟦{t}⟧" for t in ind_toks))
        first = ([f"⟦{mv_tok}⟧"] if mv_tok else []) + said[:3]
        if first:
            paras.append(" ".join(first))
        paras += [" ".join(said[k:k + 3]) for k in range(3, len(said), 3)]
        paras += context_paras(sec, plan)
        secs.append({"id": sec["id"], "heading": heading, "body": "\n\n".join(paras)})
    # 만약 결론이 다르다면 = 증권사가 적은 `확인할 지표` + 지표가 반대로 바뀌는 경우 + 목표가 · 의견 변경
    checks = [c for c in dict.fromkeys((w.get("확인할 지표") or "").strip() for w in claims) if c and not re.search(r"\d", c) and not any(x and x in c for x in avoid_words())]
    flip = []
    if checks:
        flip.append(f"증권사가 든 원인은 {', '.join(checks)}에서 확인된다.")
    if inds:
        conds = [f"{n}{dk.josa_tail(n, '이')} 작년보다 {turn}" for n, _, turn, _ in inds]
        flip.append(("거나 ".join(conds)) + "면 지표 쪽 사실이 달라진다.")
    flip.append("증권사가 목표가나 의견을 바꾸면 원인 쪽 사실이 달라진다.")
    return {"title": title, "slug": (cand or {}).get("slug", ""), "lead": lead, "verdict": verdict, "highlight": highlight, "sections": secs, "flip": " ".join(flip), "causes": d_causes}


N_NEWS, N_BC_FACT, N_BC_OP, N_US = 2, 2, 3, 3   # 본문에 넣는 줄 수 — 나머지는 접기 표에 모두 싣는다(버리지 않음)
NO_LABEL = re.compile(r"(매수|매도|목표주가|투자의견|투자 ?등급|비중 ?확대|비중 ?축소|선호(함|한다|종목|주))")   # 종목 등급 · 매수 · 매도 말 — 본문 · 접기 표 모두 싣지 않음(목표가는 목표가 표로)
SOFT = [("급락", "큰 폭으로 하락"), ("폭락", "큰 폭으로 하락"), ("급등", "큰 폭으로 상승"), ("폭등", "큰 폭으로 상승")]
CUTOFF = re.compile(r"(으로|하며|하고|되며|되고|및|를|을|면서)$")


def soften(t):
    """바깥 글의 과장 말을 우리 말로(뜻은 같게) — 본문 · 접기 표 모두. 오르다 · 내리다 꼴은 바꾸지 않는다(`결정을 내린` 이 깨짐) — 본문에는 outside_ok 가 막는다."""
    t = (t or "").strip()
    for a, b in SOFT:
        t = t.replace(a, b)
    return t


def table_ok(t):
    """접기 표에 실어도 되나 — 끊긴 줄 · 종목 등급 말만 뺀다(그 밖은 사실 그대로 싣는다)."""
    t = (t or "").strip()
    return bool(t) and not CUTOFF.search(t.rstrip(".")) and not NO_LABEL.search(t)


def outside_ok(t, sentence=True):
    """바깥 글(기사 사실 · 방송 줄)을 본문에 그대로 넣어도 되나. sentence = `~다.` 로 끝나는 문장이어야 하나."""
    t = (t or "").strip()
    if not t or len(t) > 140 or (sentence and not t.endswith("다.")):
        return False
    if CUTOFF.search(t.rstrip(".")):   # 요약 줄이 중간에 끊긴 것(`…분기가 될 것으로`)
        return False
    if any(w and w in t for w in avoid_words()) or UPDOWN.search(t) or ADVICE.search(t) or NO_LABEL.search(t):
        return False
    return not re.search(r"[\"'“”‘’`|\[\]⟦⟧*=!]", t)


def _fix(plan, sec, text):
    k = f"F{len(plan['fixed']) + 1}"
    plan["fixed"][k] = text
    sec["고정"].append(k)
    return f"⟦{k}⟧"


def context_paras(sec, plan):
    """구획 끝 — ① 기사 사실(고정 문장) ② 방송에서 나온 사실 · 의견(목록, 말한 곳) ③ 목표가를 바꾼 증권사 수. 숫자가 든 글은 모두 고정 문장 표시로 넣어 AI 가 손대지 않는다."""
    paras = []
    news = sorted(sec.get("뉴스") or [], key=lambda x: (-x["보도"], x["day"]))
    kr = [n for n in news if n["사건"]]
    us = [n for n in news if not n["사건"]]
    lines = []
    for n in kr:
        f = next(({**f, "글": soften(f["글"])} for f in n["사실"] if outside_ok(soften(f["글"]))), None)
        if f:
            dated = re.search(r"\d+일|\d+월|오늘|어제|내일|지난주|이번 주", f["글"])   # 문장에 날짜가 있으면 기사 날(다를 수 있음)을 앞에 붙이지 않는다
            lines.append(_fix(plan, sec, f["글"] if dated else f"{n['날짜']}, {f['글']}"))
        if len(lines) >= N_NEWS:
            break
    if lines:
        paras.append(" ".join(lines))
    rows = [f"- {_fix(plan, sec, soften(n['사실'][0]['글']))} — {n['출처']}, {n['날짜']}" for n in us if outside_ok(soften(n["사실"][0]["글"]), sentence=False) and n["출처"]][:N_US]
    if rows:
        paras.append("**기사에서 나온 사실**\n\n" + "\n".join(rows))
    bc = sorted(sec.get("방송") or [], key=lambda b: (not b["회사"], b["day"] and -int(b["day"].replace("-", ""))))   # 회사 이름이 맞는 줄 먼저, 그 안에서 최근 것
    facts = [(b, soften(t)) for b in bc for t in b["사실"] if outside_ok(soften(t), sentence=False)][:N_BC_FACT]
    ops = [(b, {**o, "text": soften(o["text"])}) for b in bc for o in b["의견"] if outside_ok(soften(o["text"]), sentence=False) and o["who"]]
    ops = (sorted(ops, key=lambda x: not x[1].get("org")))[:N_BC_OP]   # 회사 · 기관이 말한 의견 먼저
    rows = [f"- {_fix(plan, sec, t)} — " + (f"{b['채널']}, {b['날짜']}" if b["채널"] else f"{b['날짜']} 방송") for b, t in facts]
    rows += [f"- {_fix(plan, sec, o['text'])} — {o['who']}의 의견, {b['날짜']}" + (f" {b['채널']}" if b["채널"] and b["채널"] != o["who"] else "") for b, o in ops]
    if rows:
        paras.append("**방송에서 나온 이야기**\n\n" + "\n".join(rows))
    ch = [t["변경"] for t in sec["목표가"]]
    up, down = ch.count("상향"), ch.count("하향")
    if up or down:
        paras.append(_fix(plan, sec, "같은 기간 목표가를 " + ", ".join(x for x in [f"높인 증권사는 {up}곳" if up else "", f"낮춘 증권사는 {down}곳" if down else ""] if x) + "이었다."))
    return paras


POLISH_PROMPT = """아래는 증권사 리포트가 든 원인을 틀에 끼워 만든 문장이다. `원인` 이 명사 덩어리라 읽기 딱딱하다. 번호마다 **한 문장**으로 쉽게 풀어 써라.
- 증권사 이름 · 날짜 · 대상 이름은 그대로 넣는다. `~다` 체. 따옴표 X.
- 원인의 뜻을 바꾸지 않는다. 원인에 없는 사실 · 숫자 · 평가를 더하지 않는다. 원인의 낱말은 되도록 그대로 쓰고 순서와 조사만 고친다.
- 주가 방향 말은 그대로: 상승 쪽이면 `주가 상승의 원인으로`, 하락 쪽이면 `주가 하락의 원인으로` 가 문장에 들어간다.
- 누가 한 말인지 분명하게(`○○증권은 … 원인으로 들었다` · `○○증권은 … 점을 … 원인으로 꼽았다`). 우리 말로 단정하지 않는다.
- 독자에게 권하는 말 · 종목 등급 · 매수 · 매도 X. `오르다 · 내리다` 대신 상승 · 하락.

{items}

JSON 만 답한다: {{"C1": "문장", "C2": "문장"}}
"""


def polish_prompt(d):
    return POLISH_PROMPT.format(items="\n".join(
        f"{c['id']}: 증권사 = {c['증권사']} · 날짜 = {c['날짜']} · 대상 = {c['대상']} · 주가 쪽 = {c['주가 쪽']} · 원인 = {c['까닭']}\n    틀 문장: {re.sub(r'[*]', '', c['py'])}"
        for c in d.get("causes", [])))


def polish_ok(c, s):
    """AI 가 풀어 쓴 원인 문장 하나를 파이썬이 본다 → 막는 원인(없으면 None). 통과 못 하면 틀 문장을 그대로 쓴다."""
    s = (s or "").strip()
    if not s or "\n" in s or len(split_sents(s)) != 1 or not s.endswith("다."):
        return "한 문장 `~다.` 가 아님"
    if len(s) > 110:
        return "너무 김"
    for k in ("증권사", "날짜", "대상"):
        if c[k] not in s:
            return f"{k} 빠짐"
    if re.search(r"\d", s.replace(c["날짜"], "")):
        return "숫자를 더함"
    want = {"상승 쪽": "주가 상승의 원인", "하락 쪽": "주가 하락의 원인"}.get(c["주가 쪽"])
    if want and want not in s:
        return "주가 방향 말이 없음"
    if (c["주가 쪽"] == "상승 쪽" and "하락" in s.replace(c["까닭"], "") and "하락" not in c["까닭"]) or (c["주가 쪽"] == "하락 쪽" and "상승" in s.replace("주가 하락", "") and "상승" not in c["까닭"]):
        return "반대 방향 말을 더함"
    if any(x and x in s for x in avoid_words()) or UPDOWN.search(s) or ADVICE.search(s) or re.search(r"(니다|세요)\.$", s) or re.search(r"(^|\s)다만", s) or re.search(r"[\"'“”‘’`*=!|]", s):
        return "쓰지 않는 말 · 표시"
    if (GOOD.search(s) and not GOOD.search(c["까닭"])) or (BAD.search(s) and not BAD.search(c["까닭"])):
        return "좋다 · 나쁘다 말을 더함"
    key = lambda t: {w[:2] for w in re.findall(r"[가-힣A-Za-z&]{2,}", t)}   # noqa: E731
    kc, ks = key(c["까닭"]), key(s)
    if kc and len(kc & ks) / len(kc) < 0.6:
        return "원인의 낱말이 많이 빠짐"
    glue = key("주가 상승 하락 원인으로 들었다 꼽았다 점을 것을 통해 따라 위해 대한 대해 있다고 보았다 봤다 이를 때문 덕분 가능성 것으로 이어 이어진다고 된다는 한다는 했다는 있다는 된다고 한다고 했다고 수 있는 되는 하는 한 된 이 그 및 등 에서 으로") | key(c["증권사"] + " " + c["대상"] + " " + c["날짜"])
    extra = ks - kc - glue
    if len(extra) > 3:
        return f"원인에 없는 낱말이 많음({len(extra)})"
    return None


def polish(d, answers, log):
    """AI 답(번호 → 문장)을 검사해 통과한 것만 본문의 틀 문장과 바꾼다. 채택 수를 돌려준다."""
    took, why = 0, {}
    for c in d.get("causes", []):
        s = answers.get(c["id"]) if isinstance(answers, dict) else None
        bad = polish_ok(c, s) if isinstance(s, str) else "답 없음"
        c["ai"], c["ai_block"] = s if isinstance(s, str) else "", bad or ""
        if bad:
            why[c["id"]] = bad
            continue
        for sec in d["sections"]:
            if c["py"] in sec["body"]:
                sec["body"] = sec["body"].replace(c["py"], s.strip(), 1)
                took += 1
                break
    log["calls"].append(("원인 풀어 쓰기 채택", f"{took}/{len(d.get('causes', []))}" + (f" · 틀 문장으로 둔 것 {why}" if why else "")))
    return took


def unpolish(d):
    for c in d.get("causes", []):
        if c.get("ai") and not c.get("ai_block"):
            for sec in d["sections"]:
                sec["body"] = sec["body"].replace(c["ai"].strip(), c["py"], 1)
            c["ai_block"] = "글 전체 검사에 걸려 되돌림"


def py_flow(mat, cand, pool=None, answers=None):
    """파이썬 틀 초안 — draft() 와 같은 값을 돌려준다(고쳐 쓰기 · 문장 빼기 없음: 걸리면 gate 가 그 회차를 막는다).
    pool(lite) 이 있으면 원인 문장만 AI 가 풀어 쓰고(1회), 파이썬 검사를 통과한 문장만 바꾼다 — 실패 · 탈락은 틀 문장 그대로. answers = 시험용(이미 받은 답)."""
    facts = facts_of(mat, cand["groups"], cand.get("sectors"))
    if any(b["주가 등락"] for b in facts["묶음"]):   # 제목이 주가를 묻는다 — 주가가 없는 묶음은 그 질문에 답하지 못하므로 싣지 않는다
        facts["묶음"] = [b for b in facts["묶음"] if b["주가 등락"]]
    charts = charts_of(facts)
    plan = plan_of(facts, charts)
    d = py_draft(facts, plan, cand)
    log = {"prompt_chars": 0, "calls": [("파이썬 틀", "AI 0")]}
    if d["causes"] and (pool or answers is not None):
        if answers is None:
            prompt = polish_prompt(d)
            log["prompt_chars"] = len(prompt)
            try:
                answers = pool.generate_json(prompt, temperature=0.2, max_tokens=2000)
                log["calls"].append(("원인 풀어 쓰기", pool.last_model))
            except Exception as e:  # noqa: BLE001
                log["calls"].append(("원인 풀어 쓰기 실패", str(e)[:80]))
                answers = {}
        if polish(d, answers, log) and (py_checks(sentences(d), plan, facts)[0] or py_checks(sentences(d), plan, facts)[1]):
            unpolish(d)   # 바꾼 문장 때문에 글 전체 검사에 걸리면 모두 틀 문장으로
            log["calls"].append(("원인 풀어 쓰기 되돌림", "글 전체 검사"))
    bad, missing, tok = py_checks(sentences(d), plan, facts)
    last = {"bad": bad, "missing": missing, "tok": tok, "dropped": []}
    return d, plan, facts, charts, log, {"bad": bad, "missing": missing, "tok": tok}, last


CAP_DAY = 6   # 고급 모델(3.8 Flash · 4 Hydrogen) 하루 요청 합 — 붐비는 날 계속 두드려 하루 20회를 다 쓰지 않게(503 도 횟수에 드는지 확인 전)
PREMIUM = ["gemini-38", "gemini-h4"]
KST = dt.timezone(dt.timedelta(hours=9))


def render_md(d, plan, facts, charts, log, first, last, mat, cand, pick, char):
    import llm_chain
    body = assemble(d, plan, facts, mat, char)
    stray = stray_numbers(body, facts)
    keys = sorted({r["key"] for s in plan["sections"] for g in mat["groups"] for r in g["reports"]
                   if r.get("stock_name") in s["회사"] or g["group"] == s["업종"]})
    note = lambda xs: "없음" if not xs else ""   # noqa: E731
    lines = [f"# Newfact 칼럼 — {d.get('title') or cand['title']}", "",
             f"> 초안 자동 {dt.datetime.now(KST):%Y-%m-%d %H:%M} · 후보 {pick}번 · 호출 {' · '.join(f'{k} {m}' for k, m in log['calls'])} · 리포트 {mat['since']} ~ {mat['until']}", "",
             body.strip(), "", "### 발행 전 확인", "",
             f"1. 첫 검사에서 걸린 것 {len(first['bad'])}개 · 빠진 회사 {len(first['missing'])}곳 → 고쳐 쓰기 뒤 남은 것: {note(last['bad'] + last['missing'])}",
             *[f"   - {b['id']}: {b['why']}" for b in last["bad"]], *[f"   - {m['sec']}: {m['company']} 빠짐" for m in last["missing"]],
             f"2. 고정 문장 표시 — 빠져서 구획 끝에 붙임: {' · '.join(last['tok']['없음']) or '없음'} · 두 번 씀: {' · '.join(last['tok']['겹침']) or '없음'}",
             "3. 사실에 없는 숫자: " + ("없음" if not stray else " · ".join(n for n, _ in stray)),
             f"4. 재료 리포트 {len(keys)}건: " + " · ".join(keys),
             f"5. 프롬프트 {log['prompt_chars']:,}자 · 사용량 {llm_chain.usage_line()}",
             f"6. 결론 캐릭터 = {char}",
             f"7. 빼낸 문장 {len(last.get('dropped', []))}개", *[f"   - {x['id']}: {x['text']} ← {x['why']}" for x in last.get("dropped", [])]]
    return "\n".join(lines) + "\n", len(last["bad"]) + len(last["missing"])


ORDER = ["상승이", "하락이", "분석이"]   # 리포트 칼럼 결론 캐릭터 — 편마다 차례로, 한 편에 하나(칼럼 규칙 3절, 12-12)
CUT = {"상승이": "column_up_talk", "하락이": "column_down_talk", "분석이": "column_mid_talk"}
IMG = "https://img.newfact.app/study/"


def ready_chars():
    """그림 서버에 말하기 컷이 올라간 캐릭터만(없는 그림으로 내지 않게)."""
    import urllib.request
    out = []
    for c in ORDER:
        try:
            with urllib.request.urlopen(urllib.request.Request(IMG + CUT[c] + ".webp", method="HEAD"), timeout=20) as r:
                if r.status == 200:
                    out.append(c)
        except Exception:  # noqa: BLE001
            pass
    return out or ["하락이"]


def next_char():
    """마지막에 낸 리포트 칼럼의 다음 캐릭터(ORDER 차례) — 컷이 아직 없는 캐릭터는 건너뛴다. 처음 = 시범 편(하락이) 다음."""
    ready = ready_chars()
    try:
        rows = [v for v in _published().values() if v.get("char")]
    except Exception:  # noqa: BLE001
        rows = []
    last = max(rows, key=lambda v: v.get("published", ""))["char"] if rows else "하락이"
    i = ORDER.index(last) if last in ORDER else 1
    for k in range(1, len(ORDER) + 1):
        if ORDER[(i + k) % len(ORDER)] in ready:
            return ORDER[(i + k) % len(ORDER)]
    return ready[0]


def slug_of(d, until):
    """영문 주소 이름 = AI 가 준 낱말(소문자 영어만, 6개까지) + 재료 끝 날짜. 못 쓰면 기본 낱말."""
    w = [x for x in re.sub(r"[^a-z ]", " ", str(d.get("slug") or "").lower()).split() if len(x) > 1][:6]
    if len(w) < 2:
        w = ["korea", "stocks", "broker", "reports"]
    return " ".join(w + [until[:4], until[5:7], until[8:10]])


def lead_text(body):
    """칼럼 목록 페이지 첫 문단 — 강조 표시를 지운 글자."""
    first = next((ln for ln in body.splitlines() if ln.strip()), "")
    return re.sub(r"\*\*|==|!!", "", first).strip()


def gate(d, last, body, facts):
    """발행해도 되나 → 막는 원인 목록(비면 발행). 문장 하나는 빼면 되지만 제목 · 결론 · 소제목 · 짜임은 뺄 수 없다."""
    why = [f"{b['id']} — {b['why']}" for b in last["bad"]]
    if not (d.get("title") or "").strip().endswith("?"):
        why.append("제목이 질문 꼴이 아님")
    if not (d.get("verdict") or "").strip():
        why.append("결론 문장이 없음")
    for sec in d.get("sections", []):
        if not (sec.get("body") or "").strip():
            why.append(f"{sec.get('id')} 본문이 비었음(문장을 다 뺌)")
    if not (d.get("flip") or "").strip():
        why.append("`만약 결론이 다르다면` 본문이 비었음(문장을 다 뺌)")
    why += [f"사실에 없는 숫자 {n} — {ln}" for n, ln in stray_numbers(body, facts)]
    why += fact_gate(d, facts)
    return why


def _key(s):
    """문장 → 뜻 낱말 묶음(조사 · 어미를 떼려고 앞 두 글자만) — 같은 말을 되풀이했는지 볼 때."""
    return {w[:2] for w in re.findall(r"[가-힣A-Za-z]{2,}", re.sub(r"\*\*|==|!!", "", TOKEN.sub("", s)))}


def repeats(d, names=()):
    """한 구획 안에서 앞 문장과 낱말이 거의 같은 문장(겹침 0.7 이상) → [(번호, 앞 번호)]. AI 가 같은 원인을 두 번 쓴 것.
    names(회사 이름들) 가운데 서로 다른 회사를 말하는 문장끼리는 되풀이로 보지 않는다."""
    out = []
    for sec in d.get("sections", []):
        seen = []
        for n, s in enumerate(split_sents(sec.get("body")), 1):
            k, who = _key(s), frozenset(c for c in names if c in s)
            if len(k) >= 4:
                hit = next((m for m, k0, w0 in seen if w0 == who and len(k & k0) / min(len(k), len(k0)) >= 0.7), None)
                if hit:
                    out.append((f"{sec['id']}-{n}", f"{sec['id']}-{hit}"))
                    continue
                seen.append((n, k, who))
    return out


def fact_gate(d, facts):
    """파이썬이 사실 묶음과 직접 맞대는 검사(AI 판정 없음) → 막는 원인.
    ① 견주는 주가 · 지수의 기간이 모두 같은가 ② 제목 · 첫 문단 · 결론 · 강조가 업종 이름으로 주가 방향을 말하는데 재료는 회사 몇 곳뿐인가
    ③ 제목 · 첫 문단이 지표가 한쪽으로 갔다고 하는데(`수출 지표 상승` · `수출 호조`) 반대로 간 지표가 있는가."""
    why = []
    spans = {m["기간"] for b in facts["묶음"] for m in b["주가 등락"] if m.get("기간")} | {i["기간"] for i in facts["지수"] if i.get("기간")}
    if len(spans) > 1:
        why.append("주가 · 지수 등락의 기간이 서로 다름 — " + " / ".join(sorted(x.split(" · ")[0] for x in spans)))
    top = {k: TOKEN.sub("", d.get(k) or "") for k in ("title", "lead", "verdict", "highlight")}
    for b in facts["묶음"]:
        if b["까닭의 범위"] == "업종":
            continue
        for k, t in top.items():
            if re.search(rf"{re.escape(b['묶음'])}[^.?]{{0,14}}(주가|상승|하락)", t) and not any(m["이름"] in t for m in b["주가 등락"]):
                why.append(f"{k} — `{b['묶음']}` 업종 이름으로 주가를 말하는데 재료는 {b['원인의 범위']}")
    last = [_num(i["작년 같은 달 대비"][-1].split()[-1]) for b in facts["묶음"] for i in b["우리 지표"][:1] if i["작년 같은 달 대비"]]
    for k in ("title", "lead"):
        t = top[k]
        if re.search(r"(지표|수출|생산|물가)[^.?,]{0,12}(상승|높|늘|호조|올랐)", t) and any(v < 0 for v in last) and not re.search(r"(감소|줄|낮|적|하락|엇갈)", t):
            why.append(f"{k} — 지표가 상승했다고만 하는데 작년보다 낮은 지표가 있음")
        if re.search(r"(지표|수출|생산|물가)[^.?,]{0,12}(하락|낮|줄|감소|부진)", t) and any(v > 0 for v in last) and not re.search(r"(상승|높|늘|많|엇갈)", t):
            why.append(f"{k} — 지표가 하락했다고만 하는데 작년보다 높은 지표가 있음")
    return why


def load_state(sd):
    p = os.path.join(sd, "state.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"pending": None, "last_candidates": None, "days": {}, "runs": []}


def save_state(sd, st):
    os.makedirs(sd, exist_ok=True)
    json.dump(st, open(os.path.join(sd, "state.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def premium_used():
    import llm_chain
    return sum(llm_chain.USAGE[s]["req"] for s in PREMIUM)


def classify(msg):
    """사슬 전부 실패 글 → (하루 한도에 걸린 모델들, 과부하인가). 503 = 과부하, 429 PerDay = 하루 한도(llm_chain 이 `하루 한도` 로 적음)."""
    day = [s for s in PREMIUM if re.search(rf"{s}: [^/]*하루 한도", msg)]
    return day, ("503" in msg or "과부하" in msg)


def cmd_candidates(a):
    """화 · 금 아침 — 지난 14일 리포트로 재료 묶기 → 후보(lite 1회). 결과는 상태 저장소 broker-column/{날짜}/."""
    import column_material as CM
    from llm_chain import LLMPool
    now = dt.datetime.now(KST)
    until, since = now.date().isoformat(), (now.date() - dt.timedelta(days=a.days)).isoformat()
    mat = CM.build(CM.load_jsonl(a.reports), CM.load_jsonl(a.claims), json.load(open(a.flows, encoding="utf-8")), since, until)
    if a.kr_facts or a.us_news or a.broker_tg or a.us_broker or a.media:   # 뉴스 사실 · 방송 · 목표가를 묶음에 붙임(column_context.py)
        import column_context as CC
        CC.attach(mat, CC.build_ctx(since, until, a.kr_facts, a.us_news, a.broker_tg, a.us_broker, a.media))
        print(CC.log_line(mat))
    pool = LLMPool("broker", label="broker-column")
    pool.chain = [s for s in pool.chain if s in CHAIN] or CHAIN
    res = run_candidates(mat, pool)
    folder = os.path.join(a.state, until)
    os.makedirs(folder, exist_ok=True)
    json.dump(mat, open(os.path.join(folder, "material.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(res, open(os.path.join(folder, "candidates.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    st = load_state(a.state)
    st["last_candidates"] = until
    n = auto_pick(mat, res["candidates"])
    st["pending"] = {"date": until, "pick": n, "at": now.isoformat(timespec="minutes"), "auto": True} if n else None
    res["picked"] = n
    json.dump(res, open(os.path.join(folder, "candidates.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    save_state(a.state, st)
    print(f"[column] 후보 {len(res['candidates'])}개 · 리포트 {mat['n_reports']}건 · 모델 {res['model']} · " + (f"자동으로 {n}번 대기" if n else "고를 후보 없음(제목 전제가 주가와 어긋남) — 이번 회차 쉼"))


def cmd_material(a):
    """시험 — 재료 묶기 + 뉴스 · 방송 · 목표가 붙이기만(AI 0). 결과 = broker-column/test/{날짜}/material.json. 대기 · 후보 · 발행은 건드리지 않는다."""
    import column_material as CM
    import column_context as CC
    now = dt.datetime.now(KST)
    until, since = now.date().isoformat(), (now.date() - dt.timedelta(days=a.days)).isoformat()
    mat = CM.build(CM.load_jsonl(a.reports), CM.load_jsonl(a.claims), json.load(open(a.flows, encoding="utf-8")), since, until)
    CC.attach(mat, CC.build_ctx(since, until, a.kr_facts, a.us_news, a.broker_tg, a.us_broker, a.media))
    folder = os.path.join(a.state, "test", until)
    os.makedirs(folder, exist_ok=True)
    json.dump(mat, open(os.path.join(folder, "material.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(CC.log_line(mat))


DOWN_Q = re.compile(r"(하락|내렸|내린|떨어)")
UP_Q = re.compile(r"(상승|올랐|오른|뛰었)")


def premise_ok(mat, c):
    """제목이 한 방향만 전제로 묻는데(`주가는 왜 하락했을까`) 후보가 쓰는 회사 가운데 반대로 간 곳이 있으면 X.
    12-12 첫 자동 회차: 로봇 두 곳이 상승했는데 `왜 하락했을까` — 고쳐 써도 제목 전제가 틀려 막혔다. 기준 = 한 달 등락(본문 그래프와 같음)."""
    t = c.get("title", "")
    mv = [int(m["한 달 등락"].rstrip("%")) for b in facts_of(mat, c["groups"], c.get("sectors"))["묶음"] for m in b["주가 등락"]]
    down, up = DOWN_Q.search(t), UP_Q.search(t)
    if down and not up:
        return not any(v > 0 for v in mv)
    if up and not down:
        return not any(v < 0 for v in mv)
    return True


def auto_pick(mat, cands, skip=()):
    """사람이 고르지 않는다(12-12 사용자) — 초안에 실제로 들어갈 재료가 가장 두꺼운 후보. 제목 전제가 주가와 어긋난 후보 · skip(이미 시도해 막힌 번호)은 뺀다.
    고를 것이 없으면 None.
    점수 = 후보가 쓰는 업종(같은 업종은 한 번)마다 리포트 수 + 증권사 수 × 2 + 주가가 있는 회사 수. 같으면 앞 번호.
    (묶음 점수 합은 묶음을 여럿 쓰는 후보를 부풀려, 회사 1곳 리포트뿐인 반도체 후보가 뽑혔다)"""
    def thick(c):
        bl = facts_of(mat, c["groups"], c.get("sectors"))["묶음"]
        return sum(b["리포트"] + 2 * len(b["증권사"]) + len(b["주가 등락"]) for b in bl)
    ok = [i for i in range(len(cands)) if i + 1 not in skip and (FRAME == "py" or premise_ok(mat, cands[i]))]   # 파이썬 틀은 제목을 사실에서 다시 짜므로 후보 제목의 전제를 보지 않는다
    if not ok:
        return None
    return max(ok, key=lambda i: (thick(cands[i]), -i)) + 1


def cmd_pick(a):
    """자동으로 고른 번호를 사람이 바꿀 때만 — `대기` 를 그 번호로 고쳐 적는다(AI 0). 초안은 다음 시도 칸이 쓴다."""
    st = load_state(a.state)
    date = a.date or st.get("last_candidates")
    cj = os.path.join(a.state, date or "", "candidates.json")
    if not date or not os.path.exists(cj):
        sys.exit(f"[column] 후보 파일 없음 ({date})")
    n = len(json.load(open(cj, encoding="utf-8"))["candidates"])
    if not 1 <= a.pick <= n:
        sys.exit(f"[column] 후보는 1 ~ {n}번")
    st["pending"] = {"date": date, "pick": a.pick, "at": dt.datetime.now(KST).isoformat(timespec="minutes")}
    save_state(a.state, st)
    print(f"[column] {date} 후보 {a.pick}번 대기 — 다음 시도 칸에서 초안")


def cmd_slot(a):
    """시도 칸(09 · 10 · 12 · 14시) — 대기가 있으면 초안. 503 = 다음 칸에서 다시, 하루 한도 = 그 모델은 오늘 쉼, 하루 상한 CAP_DAY."""
    from llm_chain import LLMPool
    st = load_state(a.state)
    p = st.get("pending")
    if not p:
        print("[column] 대기 없음")
        return
    now = dt.datetime.now(KST)
    day = st["days"].setdefault(now.date().isoformat(), {"premium_req": 0, "day_out": [], "tries": []})
    left = CAP_DAY - day["premium_req"]
    avail = [s for s in PREMIUM if s not in day["day_out"]]
    if left <= 0 or not avail:
        why = "하루 상한" if left <= 0 else "두 모델 모두 하루 한도"
        day["tries"].append({"at": f"{now:%H:%M}", "result": f"건너뜀 — {why}, 내일 09시"})
        save_state(a.state, st)
        print(f"[column] 건너뜀 — {why}")
        return
    folder = os.path.join(a.state, p["date"])
    mat = json.load(open(os.path.join(folder, "material.json"), encoding="utf-8"))
    cand = json.load(open(os.path.join(folder, "candidates.json"), encoding="utf-8"))["candidates"][p["pick"] - 1]
    char = a.char or next_char()
    pool = LLMPool("column", label="broker-column")
    pool.chain = [s for s in pool.chain if s in avail]
    check_pool = LLMPool("column-check", label="broker-column-check")
    try:
        given = os.path.join(folder, "polish.json")   # 원인 풀어 쓰기 답을 미리 넣은 회차(손 실행 — 다른 모델이 씀): Gemini 를 부르지 않고 그 답을 같은 검사(polish_ok)에 넣는다
        if FRAME == "py" and os.path.exists(given):
            g = json.load(open(given, encoding="utf-8"))
            d, plan, facts, charts, log, first, last = py_flow(mat, cand, answers=g.get("answers") or {})
            log["calls"].append(("원인 풀어 쓰기 답", g.get("model") or "미리 넣은 답"))
        elif FRAME == "py":
            d, plan, facts, charts, log, first, last = py_flow(mat, cand, pool=check_pool)
        else:
            d, plan, facts, charts, log, first, last = draft(mat, cand, pool, check_pool, char, budget=lambda: left - premium_used())
    except RuntimeError as e:
        dayout, busy = classify(str(e))
        day["day_out"] = sorted(set(day["day_out"]) | set(dayout))
        day["premium_req"] += premium_used()
        res = " · ".join(x for x in [f"하루 한도({', '.join(dayout)} — 오늘 쉼)" if dayout else "", "과부하(503) — 다음 칸에서 다시" if busy else ""] if x) \
            or f"실패 — {str(e)[:100]}"
        day["tries"].append({"at": f"{now:%H:%M}", "result": res})
        save_state(a.state, st)
        print(f"[column] {res} · 오늘 고급 요청 {day['premium_req']}/{CAP_DAY}")
        return
    day["premium_req"] += premium_used()
    md_text, left_issues = render_md(d, plan, facts, charts, log, first, last, mat, cand, p["pick"], char)
    body = assemble(d, plan, facts, mat, char)
    block = gate(d, last, body, facts)
    open(os.path.join(folder, "draft.md"), "w", encoding="utf-8").write(md_text)
    json.dump({"facts": facts, "charts": charts, "plan": plan, "ai": d, "first_check": first, "last_check": last, "calls": log["calls"]},
              open(os.path.join(folder, "draft-facts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    day["tries"].append({"at": f"{now:%H:%M}", "result": "초안 씀" + ("" if not block else " — 발행 막음")})
    st["runs"].append({"date": p["date"], "pick": p["pick"], "title": d.get("title") or cand["title"], "done": now.isoformat(timespec="minutes"),
                       "calls": log["calls"], "left_issues": left_issues, "dropped": len(last.get("dropped", [])),
                       "char": char, "slug": slug_of(d, mat["until"]), "lead": lead_text(body), "groups": cand["groups"],
                       "verdict": (d.get("verdict") or "").strip(), "ready": not block, "block": block})
    st["pending"] = None
    if block:   # 막힌 회차 = 같은 후보로 다시 쓰지 않고 남은 후보 가운데 다음 것을 대기에(하루 상한 안에서 다음 칸이 씀)
        tried = p.get("tried", []) + [p["pick"]]
        cands = json.load(open(os.path.join(folder, "candidates.json"), encoding="utf-8"))["candidates"]
        nxt = auto_pick(mat, cands, skip=tried)
        if nxt:
            st["pending"] = {"date": p["date"], "pick": nxt, "at": now.isoformat(timespec="minutes"), "auto": True, "tried": tried}
    save_state(a.state, st)
    print(f"[column] 초안 씀 · 뺀 문장 {len(last.get('dropped', []))}개 · " + ("발행 대기" if not block else f"발행 막음 {len(block)}개")
          + f" · 오늘 고급 요청 {day['premium_req']}/{CAP_DAY}")


def cmd_regate(a):
    """이미 쓴 회차를 고급 모델 없이 다시 마무리(검사 규칙을 고친 뒤) — 파이썬 바로잡기 + lite 다시 검사 + 문장 빼기 + gate."""
    from llm_chain import LLMPool
    st = load_state(a.state)
    run = next(r for r in reversed(st["runs"]) if r["date"] == a.date)
    if run.get("url"):
        sys.exit("이미 낸 회차")
    folder = os.path.join(a.state, a.date)
    fx = json.load(open(os.path.join(folder, "draft-facts.json"), encoding="utf-8"))
    mat = json.load(open(os.path.join(folder, "material.json"), encoding="utf-8"))
    cand = json.load(open(os.path.join(folder, "candidates.json"), encoding="utf-8"))["candidates"][run["pick"] - 1]
    plan, facts, charts = fx["plan"], fx["facts"], fx["charts"]
    log = {"prompt_chars": 0, "calls": [tuple(c) for c in run["calls"]]}
    check_pool = LLMPool("column-check", label="broker-column-check")
    d, last = settle(fx["ai"], plan, facts, check_pool, log)
    if a.premium:   # 제목 · 결론이 걸렸으면 고급 모델 1회(하루 상한 안에서)
        day = st["days"].setdefault(dt.datetime.now(KST).date().isoformat(), {"premium_req": 0, "day_out": [], "tries": []})
        pool = LLMPool("column", label="broker-column")
        pool.chain = [x for x in pool.chain if x not in day["day_out"]][:max(0, CAP_DAY - day["premium_req"])]
        d, last = fix_struct(d, last, plan, facts, pool, check_pool, log)
        day["premium_req"] += premium_used()
    char = run["char"]
    md_text, left = render_md(d, plan, facts, charts, log, fx.get("first_check", {"bad": [], "missing": []}), last, mat, cand, run["pick"], char)
    body = assemble(d, plan, facts, mat, char)
    block = gate(d, last, body, facts)
    open(os.path.join(folder, "draft.md"), "w", encoding="utf-8").write(md_text)
    fx.update({"ai": d, "last_check": last, "calls": log["calls"]})
    json.dump(fx, open(os.path.join(folder, "draft-facts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    run.update({"title": d.get("title") or run["title"], "calls": log["calls"], "left_issues": left, "dropped": len(last["dropped"]),
                "slug": slug_of(d, mat["until"]), "lead": lead_text(body), "verdict": (d.get("verdict") or "").strip(), "ready": not block, "block": block})
    run.pop("publish_block", None)
    save_state(a.state, st)
    print(f"[column] 다시 마무리 · 뺀 문장 {len(last['dropped'])}개 · " + ("발행 대기" if not block else f"발행 막음 {len(block)}개"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["candidates", "pick", "slot", "draft", "regate", "material"])
    ap.add_argument("--state", help="상태 저장소 columns-state 의 broker-column 폴더(candidates · pick · slot)")
    ap.add_argument("--reports", nargs="*")
    ap.add_argument("--claims", nargs="*")
    ap.add_argument("--flows")
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--kr-facts", help="kr-facts 날짜 파일 폴더(kr/facts)")
    ap.add_argument("--us-news", help="news-records quick 날짜 파일 폴더(*.jsonl.gz)")
    ap.add_argument("--broker-tg", help="kr-state broker_tg.json")
    ap.add_argument("--us-broker", nargs="*", help="nvda-state radar/records/broker/*.jsonl")
    ap.add_argument("--media", action="store_true", help="방송 요약(media_feed) 읽기")
    ap.add_argument("--date")
    ap.add_argument("--material")
    ap.add_argument("--candidates")
    ap.add_argument("--pick", type=int, default=1)
    ap.add_argument("--char", choices=["상승이", "하락이", "분석이"])
    ap.add_argument("--out")
    ap.add_argument("--premium", action="store_true", help="regate — 제목 · 결론이 걸리면 고급 모델 1회")
    ap.add_argument("--reuse", action="store_true", help="AI 를 다시 부르지 않고 지난 -facts.json 의 AI 답으로 다시 조립(파이썬 고침 확인용)")
    a = ap.parse_args()
    _load_env(os.path.join(HERE, "..", "..", ".env"))
    sys.path.insert(0, HERE)
    if a.cmd == "candidates" and a.state:
        return cmd_candidates(a)
    if a.cmd == "material":
        return cmd_material(a)
    if a.cmd == "pick":
        return cmd_pick(a)
    if a.cmd == "slot":
        return cmd_slot(a)
    if a.cmd == "regate":
        return cmd_regate(a)
    from llm_chain import LLMPool  # noqa: E402
    mat = json.load(open(a.material, encoding="utf-8"))
    if a.cmd == "candidates":   # 로컬 시험 — material.json 을 주고 후보만
        pool = LLMPool("broker", label="broker-column")
        pool.chain = [s for s in pool.chain if s in CHAIN] or CHAIN
        res = run_candidates(mat, pool)
        json.dump(res, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"[column] 후보 {len(res['candidates'])}개 · 모델 {res['model']}")
        return
    cand = json.load(open(a.candidates, encoding="utf-8"))["candidates"][a.pick - 1]
    char = a.char or next_char()
    if FRAME == "py":
        d, plan, facts, charts, log, first, last = py_flow(mat, cand)
    elif a.reuse:
        old = json.load(open(a.out.rsplit(".", 1)[0] + "-facts.json", encoding="utf-8"))
        facts = facts_of(mat, cand["groups"], cand.get("sectors"))
        charts = charts_of(facts)
        plan = plan_of(facts, charts)
        d, first = old["ai"], old["first_check"]
        bad, missing, tok = py_checks(sentences(d), plan, facts)
        last, log = {"bad": bad, "missing": missing, "tok": tok}, {"prompt_chars": 0, "calls": [("다시 조립", "AI 0")]}
    else:
        pool = LLMPool("column", label="broker-column")
        check_pool = LLMPool("column-check", label="broker-column-check")
        d, plan, facts, charts, log, first, last = draft(mat, cand, pool, check_pool, char)
    md_text, n = render_md(d, plan, facts, charts, log, first, last, mat, cand, a.pick, char)
    open(a.out, "w", encoding="utf-8").write(md_text)
    json.dump({"facts": facts, "charts": charts, "plan": plan, "ai": d, "first_check": first}, open(a.out.rsplit(".", 1)[0] + "-facts.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"[column] 초안 · 첫 검사 {len(first['bad'])}개 · 남은 것 {n}개 · 호출 {log['calls']}")


NUM = re.compile(r"\d[\d,]*")


def stray_numbers(body, facts):
    """사실 묶음 · 고정 문장에 없는 숫자(날짜 · 12 이하 수 · 연도는 뺌)."""
    allowed = set(NUM.findall(json.dumps(facts, ensure_ascii=False)))
    out = []
    for ln in body.splitlines():
        if ln.startswith("## 📌"):
            break
        for n in NUM.findall(re.sub(r"\d+월 \d+일|\d{4}년|\[차트:[^\]]*\]", "", ln)):
            if n not in allowed and int(n.replace(",", "") or 0) > 12:
                out.append((n, ln.strip()[:60]))
    return out


if __name__ == "__main__":
    main()
