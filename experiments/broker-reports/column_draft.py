"""리포트 칼럼 — ② 후보 고르기 · ④ 초안 쓰기 (AI 각 1회).

    python experiments/broker-reports/column_draft.py candidates --material material.json --out candidates.json
    python experiments/broker-reports/column_draft.py draft --material material.json --candidates candidates.json --pick 1 \
        --out draft.md [--char 상승이|하락이]

- 비공개 기획: alphascope-docs doc/기획/시장-전망-리포트-기획.md 15절. 재료 = column_material.py 결과(작업 파일).
- 사실(숫자)은 파이썬이 만든다: 우리 업종 지표(작년 같은 달 대비) · 야후 종가 등락 — 모두 소수점 없이 반올림해서 넘긴다(칼럼 규칙 2절 11번).
  증권사에서 가져오는 것은 누구 것인지 밝힌 까닭 풀이 · 목표가 변경뿐(2절 13번). 리포트 속 숫자는 넘기지 않는다.
- 쓰지 않는 표현 = 비공개 `doc/운영/문장-고침-기록.md` 1절 표를 읽어 프롬프트에 넣는다(표가 늘면 저절로 는다).
- 초안 끝 `### 발행 전 확인` = 사실에 없는 숫자 · 재료 리포트 목록(원문 겹침 검사용) · 모델. 초안 · 후보는 공개 저장소에 두지 않는다.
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
        for ln in open(FIX_LOG, encoding="utf-8"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) >= 3 and cells[0].isdigit():
                out.append(f"- {cells[1]} → {cells[2]}")
    except FileNotFoundError:
        pass
    return "\n".join(out)


# ── 사실 묶음 (파이썬이 반올림) ─────────────────────────────

def block(g, by, names, tag=None):
    """업종 묶음 하나 → 프롬프트용 사실. tag 가 있으면 그 쟁점의 까닭만."""
    cs = [c for c in g["claims"] if (tag is None or c.get("tag") == tag) and c.get("tag") != "기타"]
    keys = {c["key"] for c in cs} if tag else {r["key"] for r in g["reports"]}
    rs = [r for r in g["reports"] if r["key"] in keys]
    ind = [{"이름": i["name"], "출처": source_of(i["key"]), "마지막 달": ym(i["last_month"]),
            "작년 같은 달 대비": [f"{int(m[5:7])}월 {pct(v)}" for m, v in i["yoy"]]} for i in g["indicators"][:3]]
    mv = [{"이름": names.get(s, s), "한 달 등락": pct(m["m1"]), "3개월 등락": pct(m["m3"]),
           "기간": f"한 달 = {md(m['d1'])} ~ {md(m['date'])} · 3개월 = {md(m['d3'])} ~ {md(m['date'])}" if m.get("d1") else ""}
          for s, m in g["moves"].items()]
    why = [{"증권사": c["broker"], "날짜": md(c["date"]), "대상": c.get("stock_name") or "업종", "주가 쪽": c.get("dir"),
            "까닭": re.sub(r"\s*\d[\d,.]*\s*(%p|%|조|억|만|원|달러|배)", "", c.get("point") or "").strip(), "확인할 지표": c.get("check")} for c in cs]
    tgt = [{"증권사": r["broker"], "날짜": md(r["date"]), "회사": r.get("stock_name"), "의견": r.get("rating"),
            "목표가": f"{int(r['target']):,}원" if r.get("target") else None,
            "이전 목표가": f"{int(r['target_prev']):,}원" if r.get("target_prev") else None, "변경": r.get("target_dir")}
           for r in rs if r.get("target")]
    subj = sorted({w["대상"] for w in why})
    scope = "업종" if (not subj or "업종" in subj) else f"회사 {len(subj)}곳({' · '.join(subj)})"
    if scope != "업종":   # 회사 리포트의 까닭은 그 회사 것 — 업종 ETF · 다른 회사 주가와 짝짓지 않게 그 회사 주가만 남긴다
        mv = [m for m in mv if m["이름"] in subj]
    return {"묶음": g["group"], "까닭의 범위": scope, "우리 지표": ind, "주가 등락": mv, "증권사 까닭 풀이": why, "증권사 목표가": tgt,
            "리포트": len(rs), "증권사": sorted({r["broker"] for r in rs}), "분석가 수": len({r.get("analyst") for r in rs})}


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
    idx = next((g["index"] for g in mat["groups"] if g.get("index")), {})
    index = [{"이름": names.get(s, s), "한 달 등락": pct(m["m1"]), "3개월 등락": pct(m["m3"]),
              "기간": f"한 달 = {md(m['d1'])} ~ {md(m['date'])} · 3개월 = {md(m['d3'])} ~ {md(m['date'])}" if m.get("d1") else ""} for s, m in idx.items()]
    return {"지수": index, "묶음": blocks, "리포트 기간": f"{md(mat['since'])} ~ {md(mat['until'])}"}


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


def published_titles():
    try:
        return [v["title"] for v in json.load(open(os.path.join(HERE, "..", "future-diary", "published.json"), encoding="utf-8")).values()]
    except (FileNotFoundError, ValueError):
        return []


# ── ② 후보 ───────────────────────────────────────────────

CAND_PROMPT = """너는 한국 주식 칼럼의 기획자다. 아래는 지난 며칠 동안 증권사 리포트가 다룬 업종 · 주제 묶음이다.
묶음마다 증권사가 든 까닭(누가 · 어느 쪽), 우리 업종 지표(작년 같은 달 대비), 주가 등락(지수와 견줌)이 있다.

칼럼 후보를 2개 또는 3개 골라라. 좋은 후보:
- 독자가 궁금해할 질문 하나로 묶인다(예: 지수와 반대로 간 업종은 왜 그랬나 · 같은 까닭이 여러 업종에 같이 나왔나).
- 우리 지표와 주가가 증권사 까닭을 받치거나 반대로 간다 — 둘 다 칼럼거리다.
- 반대 방향인 묶음 둘을 한 후보로 엮어도 된다(예: 국내 수요 하락 쪽 ↔ 해외 수요 상승 쪽).
- 증권사가 여럿이거나, 같은 대상에서 증권사끼리 방향이 갈렸으면 더 좋다.

각 후보:
- title: 칼럼 제목 = 독자에게 묻는 질문 꼴 한 문장. 숫자를 넣는다면 아래 사실에 있는 값만, 소수점 없이.
- issue: 쟁점 한 줄(어느 증권사가 무엇을 까닭으로 들었나).
- ours: 우리 지표 · 주가 한 줄(값은 아래 사실 그대로).
- groups: 쓰는 묶음 이름(아래 `묶음` 값 그대로) 1 ~ 2개.
- sectors: 그 묶음 안에서 쓰는 업종(`업종별`의 `업종` 값 그대로) 1 ~ 4개 — 질문과 관계없는 업종은 넣지 않는다.
- answer: 지금 사실로 본 결론 방향 한 줄.

- 이미 낸 칼럼과 같은 구도(같은 업종을 같은 까닭으로 견줌)는 고르지 않는다.
- 까닭과 숫자는 **같은 업종끼리만** 엮는다. 한 업종의 지표 · 주가를 다른 업종 리포트의 까닭으로 풀지 않는다.
  `까닭의 범위`가 `회사`이면 그 까닭은 그 회사 것이다 — 업종 전체 · 업종 지표 · 업종 주가의 까닭으로 쓰지 않는다.
- 주가가 회사 하나뿐이면 그 회사 이름으로 쓴다(`관련주` · `업종 주가`로 넓히지 않는다).
- 아래 사실에 없는 까닭 · 해석(예: 고점 논란 · 선반영)을 만들지 않는다.

말: 오른 것은 `상승`, 내린 것은 `하락`(오름 · 내림 · 폭등 · 급락 · 날아오르다 X — 크기는 숫자로). 업계 말(선반영 · 업황 · 외형 · 역성장) 대신 쉬운 말. 종목 등급 · 매수 · 매도 말 X.
JSON 만 답한다: {{"candidates": [{{"title": "", "issue": "", "ours": "", "groups": [""], "sectors": [""], "answer": ""}}]}}

이미 낸 칼럼 제목: {published}

지수: {index}

묶음:
{groups}
"""


def recent_groups(until, days=28):
    """지난 4주 안에 낸 리포트 칼럼이 쓴 묶음 — 같은 구도를 다시 고르지 않게 후보에서 뺀다(published.json `broker_groups`)."""
    try:
        pub = json.load(open(os.path.join(HERE, "..", "future-diary", "published.json"), encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return set()
    lim = (dt.date.fromisoformat(until) - dt.timedelta(days=days)).isoformat()
    return {g for v in pub.values() if v.get("published", "") >= lim for g in v.get("broker_groups", [])}


def cand_input(mat):
    """점수 위에서 N_GROUPS 묶음. 주제 묶음은 업종별로 쪼개 까닭 · 지표 · 주가를 같은 업종끼리 붙여 넘긴다."""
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
                              "주가 한 달": [f"{m['이름']} {m['한 달 등락']}" for m in b["주가 등락"]]} for b in bs]})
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


# ── ④ 초안 ───────────────────────────────────────────────

DRAFT_PROMPT = """너는 Newfact 의 칼럼 필자다. 아래 [사실]만으로 칼럼 한 편을 마크다운으로 쓴다.
독자 = 금융 지식이 없는 개인 투자자. 5분에 읽는 글.

제목(질문): {title}
쟁점: {issue}
결론 방향(기획자): {answer}

[짜임 — 이 순서 그대로]
1. 첫 문단(2 ~ 4문장): 무슨 일이 있었나를 사실로. 기간(날짜)을 적는다. 마지막에 다음으로 이어 주는 문장 하나.
2. `[차트:moves]` 한 줄.
3. `[대결]` 줄 다음 줄에 `- {{말하기}} | 결론 한 문장` — 제목 질문에 대한 답을 확실하게(단서 · 유보 없이).
4. 결론을 받치는 `==형광펜==` 한 문장.
5. 소제목(`## `) 2 ~ 4개. 소제목 = 그 구획의 주장 문장(명사 덩어리 X, 질문 X). 구획마다:
   - 우리 지표 · 주가로 사실을 말하고, 증권사 풀이는 누구 것인지 밝혀(`키움증권은 ○○를 까닭으로 들었다`) 붙인다.
   - 결론과 반대 쪽 근거도 한 구획 안에 나란히 둔다.
   - **굵게** 1 ~ 2곳, `==형광펜==` 또는 `!!강조색!!` 1곳.
   - 자세한 재료(목표가 표 · 달마다 값 표)는 `[접기:○○ 자세히 보기]` ~ `[/접기]` 안에. 표 = 마크다운 표, 회사마다 한 줄, 날짜 칸은 오래된 것이 왼쪽.
   - 그래프가 맞는 곳에 `[차트:이름]` 한 줄(이름은 [그래프] 목록에 있는 것만).
6. `## 만약 결론이 다르다면` — 결론이 뒤집히는 지표 · 일정을 구체적으로(다음 달 통계 · 실적 발표 등).
7. `## 📌 자료 및 한계` — 자료 출처 · 기간 · 셈 정의만 목록으로. 증권사 리포트는 증권사 이름과 기간, `목표가 · 전망 · 까닭 풀이는 각 증권사의 것이다` 한 줄.

[숫자 규칙]
- 숫자는 [사실]에 있는 값만 그대로 쓴다. 새로 계산하지 않는다(더하기 · 빼기 · 평균 X). 소수점 없이.
- 정확한 값은 결론 · 구획마다 핵심 한두 개만. 나머지는 말로(`절반 넘게` · `지수보다 더` · `작년보다 적게` · `올해 들어 처음` · `몇 달 연속`).
- 한 문장에 숫자를 둘 이상 넣지 않는다 — 둘 이상이면 표나 접기로.
- 묶음마다 `까닭의 범위`를 지킨다: `회사`이면 그 회사 이야기로만 쓴다(업종 전체 · 업종 지표의 까닭으로 넓히지 않는다). 주가가 회사 하나뿐이면 그 회사 이름으로 쓴다.
- 증권사 까닭 풀이에서 숫자를 가져오지 않는다. 증권사 목표가는 접기 안 표에만.

[문장 규칙]
- 칼럼 글 `~다` 체. 짧은 문장. 쉬운 말(업계 말 · 영어 약어 X).
- 오른 것은 `상승`, 내린 것은 `하락`(`오름` · `내림` X, `상승 쪽` · `하락 쪽` 같은 라벨 X).
- 증권사 문장을 옮기지 않는다. 따옴표 인용 X. 우리 말로 다시 쓴다.
- 종목 등급 · 순위 · 매수 · 매도 · 추천 말 X. 독자에게 권하거나 재촉하는 말 X.
- 우리가 글을 어떻게 쓰는지(채점 · 기록 · 나중에 덧붙임) 설명하지 않는다. `다만` 으로 결론에 단서를 붙이지 않는다.
- 회사 · 증권사 이름은 [사실]에 쓰인 그대로.
- 아래 왼쪽 말은 쓰지 않는다(→ 오른쪽으로):
{avoid}

[그래프] (본문에 넣을 수 있는 이름)
{charts}

[사실]
{facts}

JSON 만 답한다: {{"title": "제목", "body": "첫 문단부터 자료 및 한계까지 마크다운"}}
"""


def draft(mat, cand, pool):
    facts = facts_of(mat, cand["groups"], cand.get("sectors"))
    charts = charts_of(facts)
    chart_list = "\n".join(f"- {k}: {v['title']}" for k, v in charts.items())
    prompt = DRAFT_PROMPT.format(title=cand["title"], issue=cand.get("issue", ""), answer=cand.get("answer", ""), avoid=avoid_list(),
                                 charts=chart_list, facts=json.dumps(facts, ensure_ascii=False, indent=1))

    def check(v):
        if not isinstance(v, dict) or not v.get("body") or "## 만약 결론이 다르다면" not in v["body"]:
            raise ValueError("본문 · 짜임 빠짐")
        return v

    v = pool.generate_json(prompt, temperature=0.5, validate=check, max_tokens=8000)
    return v, facts, charts, len(prompt)


def fix_verdict(body, char):
    """`[대결]` 다음 줄을 `- {캐릭터-말하기} | 결론` 꼴로 — AI 가 자리 글자를 빼고 문장 둘을 넣는 일이 있다(뒤 문장 = 결론)."""
    out, after = [], False
    for ln in body.splitlines():
        if after and ln.strip().startswith("- "):
            ln = f"- {{{char}-말하기}} | {ln.split('|')[-1].strip().lstrip('- ').strip()}"
            after = False
        elif ln.strip() == "[대결]":
            after = True
        out.append(ln)
    return "\n".join(out)


NUM = re.compile(r"\d[\d,]*")


def stray_numbers(body, facts):
    """사실 묶음에 없는 숫자(날짜 · 12 이하 수 · 연도는 뺌) — 발행 전 확인에 적는다."""
    allowed = set(NUM.findall(json.dumps(facts, ensure_ascii=False)))
    out = []
    for ln in body.splitlines():
        if ln.startswith("## 📌"):
            break
        for n in NUM.findall(re.sub(r"\d+월 \d+일|\d{4}년|\[차트:[^\]]*\]", "", ln)):
            if n not in allowed and int(n.replace(",", "") or 0) > 12:
                out.append((n, ln.strip()[:60]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["candidates", "draft"])
    ap.add_argument("--material", required=True)
    ap.add_argument("--candidates")
    ap.add_argument("--pick", type=int, default=1)
    ap.add_argument("--char", default="하락이", choices=["상승이", "하락이"])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    _load_env(os.path.join(HERE, "..", "..", ".env"))
    from llm_chain import LLMPool  # noqa: E402
    import llm_chain
    pool = LLMPool("broker", label="broker-column")
    pool.chain = [s for s in pool.chain if s in CHAIN] or CHAIN
    mat = json.load(open(a.material, encoding="utf-8"))
    if a.cmd == "candidates":
        res = run_candidates(mat, pool)
        json.dump(res, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"[column] 후보 {len(res['candidates'])}개 · 모델 {res['model']}")
        return
    cj = json.load(open(a.candidates, encoding="utf-8"))
    cand = cj["candidates"][a.pick - 1]
    v, facts, charts, plen = draft(mat, cand, pool)
    body = fix_verdict(v["body"], a.char)
    stray = stray_numbers(body, facts)
    keys = sorted({r["key"] for g in mat["groups"] if g["group"] in cand["groups"] or g["group"] in
                   {s for x in cand["groups"] for s in ({gg["group"]: gg for gg in mat["groups"]}.get(x, {}).get("sectors") or [])}
                   for r in g["reports"]})
    lines = [f"# Newfact 칼럼 — {v.get('title') or cand['title']}", "",
             f"> 초안 자동 시험 {dt.date.today()} · 후보 {a.pick}번 · 모델 {pool.last_model} · 리포트 {mat['since']} ~ {mat['until']}", "",
             body.strip(), "", "### 발행 전 확인", "",
             "1. 사실에 없는 숫자: " + ("없음" if not stray else ""), *[f"   - `{n}` — {ln}" for n, ln in stray],
             f"2. 원문 겹침 검사 대상 리포트 {len(keys)}건: " + " · ".join(keys),
             f"3. 프롬프트 {plen:,}자 · 사용량 {llm_chain.usage_line()}"]
    open(a.out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    json.dump({"facts": facts, "charts": charts}, open(a.out.rsplit(".", 1)[0] + "-facts.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"[column] 초안 {len(body)}자 · 사실에 없는 숫자 {len(stray)}개 · 모델 {pool.last_model}")


if __name__ == "__main__":
    main()
