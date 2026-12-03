"""전장 일지 자동화 2차 시험 — 검사에 걸리면 다시 쓰게(최대 2번) + 사실 확인 한 겹 + 모델마다 두 번.

    python experiments/war-map/diary_test2.py            # 호출 → diary-test/results2.json → 목업
    python experiments/war-map/diary_test2.py --page     # 목업만 다시

- 쓰는 모델 = gpt-oss-120b · Qwen 3.8 27B · Nemotron 3 Ultra (1차에서 약했던 gpt-oss-20b 는 뺌).
- 사실 확인 = Nemotron 이 시황 글과 일지를 대조해 맞지 않는 문장만 낸다(비유 자체는 틀림이 아님).
  gpt-oss-20b 는 뉴스 방향 검사가 날마다 쓰는 모델이라 한도를 나누지 않으려고 쓰지 않는다.
- 한 번 쓰기 = 쓰기 → 코드 검사 → (통과하면) 사실 확인 → 걸린 것이 있으면 그 목록을 붙여 다시 쓰기. 쓰기는 최대 3번.
- 재료 · 규칙 · 코드 검사는 1차(diary_test.py)와 같고, 코드 검사에 `전문가 · 기관 이름 없음` 한 칸을 더했다.
"""
import html
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import diary_test as D1  # noqa: E402

T = D1.T
WRITERS = ["groq", "groq-qwen", "nvidia-nemotron"]
CHECKER = "nvidia-nemotron"
RUNS = 2
MAX_WRITES = 3

EXPERT = r"증권|골드만|모건스탠리|리서치|연구원|연구소 대표|본부장|전략가|진행자|F4|PB|이코노|매일경제|TV"

FACT = """아래는 그날 증시 시황 글(원문)과, 그 글을 읽은 독자를 위해 쓴 짧은 '전장 일지'다.
일지는 증시를 전장에 빗댄다 — 전진 · 승리 = 상승, 후퇴 · 패배 = 하락, 고지 = 지수의 큰 숫자 선, 바다 건너 = 다른 나라 시장, 날씨 · 구름 · 비 = 분위기. 비유 자체는 틀림이 아니다.
아래 값은 코드가 숫자로 정한 것이라 맞는 것으로 본다: 연속 = {streak} · 고지 = {hill}.

원문과 맞지 않는 사실만 찾아라: 날짜 · 요일 · 때(이미 일어난 일인가, 아직 안 일어난 일인가) · 오르내림 방향 · 종목 · 기관 · 사람 · 숫자. 원문에 없는 사실을 지어낸 것도 틀림이다.
문장이 모호할 뿐 틀리지 않았으면 내지 않는다.

원문:
<<<
{src}
>>>

일지:
<<<
{diary}
>>>

JSON 하나만 답한다: {{"errors": [{{"sentence": "틀린 문장 그대로", "why": "원문과 어떻게 다른가"}}]}} — 틀린 것이 없으면 {{"errors": []}}"""

FIX = """

---
네가 앞서 쓴 글:
{prev}

이 글은 아래에 걸렸다. 걸린 것만 고치고 나머지 좋은 부분은 살려, 같은 JSON 형식으로 다시 써라:
{issues}"""


def check(key, v):
    r = D1.check(key, v)
    body = " ".join(c.get("text") or "" for c in v.get("cuts") or [])
    hit = sorted(set(re.findall(EXPERT, body)))
    r.append(("전문가 · 기관 이름 없음", not hit, ", ".join(hit) or "없음"))
    return r


def diary_text(v):
    out = [v.get("title") or ""]
    for c in v.get("cuts") or []:
        if c.get("subtitle"):
            out.append(c["subtitle"])
        out.append(c.get("text") or "")
    say = v.get("say") or {}
    out.append(f"{say.get('who', '')}: {say.get('line', '')}")
    return "\n".join(out)


def fact_check(pool, key, v):
    f = D1.FACTS[key]
    src = open(os.path.join(T, "src", f["src"] + ".txt"), encoding="utf-8").read()
    p = FACT.format(streak=f["streak"], hill=f["hill"] or "없음", src=src, diary=diary_text(v))
    try:
        r = pool.generate_json(p, temperature=0.0, steps=[CHECKER], quiet=True)
        return [e for e in (r.get("errors") or []) if isinstance(e, dict)], None
    except Exception as e:  # noqa: BLE001
        return [], str(e)[:200]


def one_run(pool, key, writer):
    base = D1.prompt(key)
    tries, p = [], base
    for n in range(MAX_WRITES):
        t0 = time.time()
        try:
            v = pool.generate_json(p, temperature=0.7, steps=[writer], quiet=True)
        except Exception as e:  # noqa: BLE001
            tries.append({"value": None, "error": str(e)[:200], "sec": round(time.time() - t0, 1)})
            continue
        ch = check(key, v)
        fails = [(a, x) for a, y, x in ch if not y]
        facts, ferr = ([], None) if fails else fact_check(pool, key, v)
        tries.append({"value": v, "fails": fails, "facts": facts, "fact_error": ferr, "sec": round(time.time() - t0, 1)})
        print(f"  {key} {writer} 쓰기 {n + 1}: 검사 걸림 {len(fails)} · 사실 틀림 {len(facts)}", flush=True)
        if not fails and not facts:
            break
        issues = [f"- {a}: {x}" for a, x in fails] + [f"- 사실 틀림: \"{e.get('sentence', '')}\" — {e.get('why', '')}" for e in facts]
        p = base + FIX.format(prev=json.dumps(v, ensure_ascii=False), issues="\n".join(issues))
    last = next((t for t in reversed(tries) if t.get("value")), None)
    ok = bool(last and not last["fails"] and not last["facts"])
    return {"tries": tries, "pass": ok, "writes": len(tries)}


def run():
    D1.load_keys()
    import llm_chain as LC
    LC.CHAINS["diary-test2"] = WRITERS
    pool = LC.LLMPool("diary-test2", label="diary-test2", quiet=True)
    res = {"writers": WRITERS, "runs": RUNS, "days": {}}
    for r in range(RUNS):
        for key in D1.FACTS:
            for w in WRITERS:
                res["days"].setdefault(key, {}).setdefault(w, []).append(one_run(pool, key, w))
                json.dump(res, open(os.path.join(T, "results2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(LC.usage_line())


CSS = D1.CSS + """
.run{border-top:2px solid var(--line);margin-top:10px;padding-top:6px}
.run>b{font-size:.82rem}
.pass{color:var(--ok);font-weight:700}.fail{color:var(--no);font-weight:700}
.tries{font-size:.78rem;color:var(--sub);margin:.3em 0}
.facts{font-size:.78rem;color:var(--no);margin:.2em 0 .2em 1em}
table.sumt{border-collapse:collapse;font-size:.88rem;margin:0 0 14px}
.sumt th,.sumt td{border:1px solid var(--line);padding:4px 10px;text-align:left}
.cols{grid-template-columns:repeat(4,minmax(260px,1fr))}
"""


def page():
    import build_plans as BP
    res = json.load(open(os.path.join(T, "results2.json"), encoding="utf-8"))
    tabs, days = [], []
    stat = {w: {"pass": 0, "n": 0, "first": 0, "writes": 0} for w in res["writers"]}
    for d in BP.DAYS:
        k = d["key"]
        if k not in res["days"]:
            continue
        tabs.append(f'<button data-day="{k}">{d["tab"]}</button>')
        cols = [f'<div class="col goal"><span class="tag">목표 글(Claude)</span>{D1.piece(D1.target(k))}</div>']
        for w in res["writers"]:
            runs = res["days"][k].get(w) or []
            blocks = []
            for i, run in enumerate(runs):
                s = stat[w]
                s["n"] += 1
                s["pass"] += run["pass"]
                s["writes"] += run["writes"]
                s["first"] += bool(run["tries"] and run["tries"][0].get("value") and not run["tries"][0]["fails"] and not run["tries"][0]["facts"])
                hist = " → ".join(
                    ("빈 응답" if not t.get("value") else
                     ("통과" if not t["fails"] and not t["facts"] else
                      f"검사 {len(t['fails'])} · 사실 {len(t['facts'])}")) for t in run["tries"])
                last = next((t for t in reversed(run["tries"]) if t.get("value")), None)
                facts = "".join(f"<div class='facts'>사실 확인: “{html.escape(e.get('sentence', ''))}” — {html.escape(e.get('why', ''))}</div>"
                                for t in run["tries"] for e in t.get("facts") or [])
                fails = ""
                if last and last["fails"]:
                    fails = "<ul class='chk'>" + "".join(f"<li class='n'>✗ {html.escape(a)} — {html.escape(str(x))}</li>" for a, x in last["fails"]) + "</ul>"
                blocks.append(f'<div class="run"><b>{i + 1}번째 · <span class="{"pass" if run["pass"] else "fail"}">'
                              f'{"최종 통과" if run["pass"] else "끝내 못 통과"}</span></b>'
                              f'<div class="tries">쓰기 {run["writes"]}번: {html.escape(hist)}</div>{facts}'
                              f'{D1.piece(last["value"]) if last else ""}{fails}</div>')
            cols.append(f'<div class="col"><span class="tag">{D1.NAMES[w]}</span>{"".join(blocks)}</div>')
        days.append(f'<div class="day" id="d{k}"><div class="cols">{"".join(cols)}</div></div>')
    rows = "".join(f"<tr><td>{D1.NAMES[w]}</td><td>{s['first']}/{s['n']}</td><td>{s['pass']}/{s['n']}</td>"
                   f"<td>{s['writes'] / max(s['n'], 1):.1f}번</td></tr>" for w, s in stat.items())
    first = BP.DAYS[0]["key"]
    js = ("function show(k){document.querySelectorAll('.day').forEach(function(d){d.classList.toggle('on',d.id==='d'+k)});"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.classList.toggle('on',b.dataset.day===k)})}"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.onclick=function(){show(b.dataset.day)}});"
          f"show('{first}');")
    out = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>전장 일지 자동화 2차 시험</title><style>{CSS}</style></head><body><div class="wrap">
<h1>전장 일지 자동화 2차 시험 — 다시 쓰기 · 사실 확인</h1>
<table class="sumt"><tr><th>쓰는 모델</th><th>첫 번에 통과</th><th>다시 써서 최종 통과</th><th>평균 쓰기 횟수</th></tr>{rows}</table>
<div class="tabs">{"".join(tabs)}</div>{"".join(days)}
<p class="cap">목업 — 편마다 모델마다 두 번 돌림(온도 0.7). 통과 = 코드 검사 전부 + 사실 확인(Nemotron)에서 틀림 없음. 쓰기는 최대 3번.</p>
</div><script>{js}</script></body></html>"""
    open(os.path.join(HERE, "output", "mock_diary_test2.html"), "w", encoding="utf-8").write(out)
    print(re.sub(r"<[^>]+>", " ", rows))


if __name__ == "__main__":
    if "--page" not in sys.argv:
        run()
    page()
