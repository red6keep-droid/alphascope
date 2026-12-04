"""전장 일지 자동화 6차 시험 — 5차 위에 5차 글을 읽고 찾은 것 넷 + 헛걸림 하나를 고침, Nemotron 만.

    python experiments/war-map/diary_test6.py            # 호출 → diary-test/results6.json → 목업
    python experiments/war-map/diary_test6.py --page     # 목업만 다시
    python experiments/war-map/diary_test6.py --recheck  # 5차 답을 6차 검사로 다시 재 봄(호출 없음)

5차 13편을 읽고 고친 것(기획 문서 0절 `12-04 밤 집: 5차 13편을 Claude 가 읽음`):
  ① 안쪽 카드(잠수함 안 · 공장 안 · 오락실 · 치킨집 …)는 날씨 = `없음` 하나. 글에 날씨 말이 나오면 걸림.
  ② 관전 포인트 일(청문회 · 고용 보고서 · 회의 …)을 넘겼다 · 걷혔다 · 끝났다로 쓰면 걸림(제목 · 다른 제목 포함).
  ③ 한국 편 — 재료의 지난 일(머리 제목 · 한눈에 보기)에 간밤 · 밤사이 · 뉴욕이 없으면 바다 건너 바람을 까닭으로 쓰면 걸림.
  ④ 고지가 장중이면 고지 숫자 든 문장에 장중 · 내려옴 쪽 말이 있어야 함.
  헛걸림: 절정 카드(X)는 무너짐 · 섬광 장면이라 글의 먼지 · 연기를 날씨로 치지 않음.
쓰는 모델 = Nemotron 하나 × 네 편 × 두 번.
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import diary_test as D1  # noqa: E402
import diary_test2 as D2  # noqa: E402
import diary_test3 as D3  # noqa: E402
import diary_test4 as D4  # noqa: E402
import diary_test5 as D5  # noqa: E402

T = D1.T
ORDER = D5.ORDER
CARDS = D5.CARDS
WEATHER, SAME, TIMES = D5.WEATHER, D5.SAME, D5.TIMES
INDOOR = {c for c in CARDS if CARDS[c][4] == "안쪽"}
NO_WEATHER = "없음"
WRITERS = ["nvidia-nemotron"]
RUNS = 2


# ① 안쪽 카드는 날씨 없음 ─────────────────────────────
_weathers5 = D5.weathers_for


def weathers_for(cid):
    return [NO_WEATHER] if cid in INDOOR else _weathers5(cid)


D5.weathers_for = weathers_for  # 5차 prompt() 의 카드별 날씨 목록도 이것을 씀


def weather_checks(key, raw, v, info, record):
    """5차 날씨 · 밤낮 검사 + ① 안쪽 날씨 없음 + 절정 카드 먼지 · 연기 헛걸림 고침."""
    out = []
    for i, c in enumerate(v["cuts"]):
        rc = raw.get(f"cut{i + 1}") if isinstance(raw.get(f"cut{i + 1}"), dict) else {}
        cid = (rc.get("card") or "").strip().upper()[:3]
        if cid not in CARDS:
            continue
        text = c.get("text") or ""
        for a in info["added"]:
            text = text.replace(a, "")
        for word in re.findall(r"흙먼지|먼지|연기|물보라", CARDS[cid][2]):
            text = text.replace(word, "")
        if cid.startswith("X"):  # 무너짐 · 섬광 · 물기둥 장면 — 먼지 · 연기는 장면의 일부
            text = re.sub(r"흙먼지|먼지|연기|매캐", "", text)
        w, t = (rc.get("weather") or "").strip(), (rc.get("time") or "").strip()
        n = i + 1
        bad_w = [x for x, rx in WEATHER.items() if x != w and x not in SAME.get(w, ()) and re.search(rx, text)]
        if cid in INDOOR:
            out.append((n, "안쪽 카드 = 날씨 없음 · 글에 날씨 말 없음", w == NO_WEATHER and not bad_w,
                        f"고름 {w or '빈칸'}" + (f" · 글에 {', '.join(bad_w)}" if bad_w else "")))
        else:
            out.append((n, "날씨가 목록 안 · 글과 같음", w in weathers_for(cid) and not bad_w,
                        f"고름 {w or '없음'}" + (" (목록 밖)" if w not in weathers_for(cid) else "") + (f" · 글에 {', '.join(bad_w)}" if bad_w else "")))
        ok_t = t in D5.NIGHT_ONLY.get(cid, TIMES)
        bad_t = [x for x, rx in TIMES.items() if x != t and re.search(rx, text)]
        out.append((n, "밤낮이 목록 안 · 글과 같음", ok_t and not bad_t,
                    f"고름 {t or '없음'}" + ("" if ok_t else " (목록 밖)") + (f" · 글에 {', '.join(bad_t)}" if bad_t else "")))
        if D5.DAYS[key][0] in D5.DOWN:
            out.append((n, "크게 진 날 맑음 + 한낮 아님", not (w == "맑음" and t == "한낮"), f"{w} + {t}"))
        last = record.get(cid)
        if last:
            out.append((n, "그 카드 지난번과 다른 조합", (w, t) != (last["w"], last["t"]), f"지난번 {last['w']} + {last['t']}"))
    return out


# ② ~ ④ 재료와 어긋남 ─────────────────────────────
EVENTS = ["청문회", "증언", "고용 보고서", "고용 지표", "통화정책 회의", "금리 회의", "회의", "발표"]
DONE = r"넘긴|넘은|넘었|넘기고|넘겨|걷고|걷힌|걷혔|걷어|끝난|끝났|끝내|마친|마쳤|통과한|통과했|무사히 지나"
OVERSEA = r"바다 건너|밤사이|간밤|미국|뉴욕"
CAUSE = r"훈풍|순풍|바람|힘입|덕에|덕분|타고|불어"
FUTURE = r"오늘 밤|청문회|회의|금리|고용|증언|발표|\?"
INTRADAY = r"장중|내려|물러|한 발|아래로|미끄|고지 앞"


def sentences(s):
    return [x.strip() for x in re.split(r"(?<=[.!?。])\s+|\n", s or "") if x.strip()]


def fact_checks(key, raw, v):
    out = []
    m = D3.material(key)
    mat = D3.material_text(m)
    f = D1.FACTS[key]
    body = D2.diary_text(v) + "\n" + "\n".join(raw.get("alts") or [])
    # ② 아직 안 일어난 일을 끝난 일로
    ev = [e for e in EVENTS if e in mat]
    hit = []
    for e in ev:
        for s in sentences(body):
            if re.search(re.escape(e) + r"[^.!?\n]{0,12}?(" + DONE + ")", s):
                hit.append(s[:40])
    out.append((0, "관전 포인트 일을 끝난 일로 쓰지 않음", not hit, " / ".join(dict.fromkeys(hit)) or "없음"))
    # ③ 한국 편: 재료에 없는 바다 건너 까닭
    if f["market"] == "kr":
        past = str(m.get("head") or "") + " " + str(m.get("glance") or "")
        if not re.search(r"간밤|밤사이|뉴욕", past):
            bad = [s[:40] for s in sentences(body) if re.search(OVERSEA, s) and re.search(CAUSE, s) and not re.search(FUTURE, s)]
            out.append((0, "재료에 없는 바다 건너 까닭 없음", not bad, " / ".join(bad) or "없음"))
    # ④ 장중 고지
    hill = f.get("hill") or ""
    if "장중" in hill:
        num = re.search(r"\d[\d,]*", hill).group(0)
        bad = [s[:40] for s in sentences(body) if num in s and not re.search(INTRADAY, s)]
        out.append((0, "장중 고지를 마감처럼 쓰지 않음", not bad, " / ".join(bad) or "없음"))
    return out


_REC = D5._REC


def all_checks(key, raw):
    v, info, r = D5._all_checks4(key, raw)
    r = [x for x in r if x[1] not in ("날씨 말이 고른 날씨와 같음", "밤낮 말이 고른 밤낮과 같음")]
    return v, info, r + weather_checks(key, raw, v, info, _REC) + fact_checks(key, raw, v)


# 프롬프트 ─────────────────────────────
ADD_RULES = """덧붙임 규칙:
- 안쪽 카드({indoor})는 weather 를 "없음" 으로 하고, 글에 날씨(비 · 흐림 · 바람 · 맑음 …)를 쓰지 않는다.
- 관전 포인트에 있는 일(청문회 · 고용 보고서 · 회의 · 발표)은 아직 안 일어났다. 넘겼다 · 걷혔다 · 끝났다 · 통과했다고 쓰지 않는다(제목도).
- 그날 오르고 내린 까닭은 재료의 머리 제목 · 한눈에 보기에 적힌 것만 쓴다. 거기에 없는 까닭(예: 밤사이 바다 건너 바람)을 지어내지 않는다.
- 고지가 장중의 일이면 '장중'이라고 쓰고, 고지에 깃발을 꽂아 지켰다고 쓰지 않는다.

"""


def prompt(key, record):
    p = D5.prompt(key, record)
    indoor = " · ".join(sorted({CARDS[c][1] for s in D4.CANDS[key]["slots"] for c in s if c in INDOOR})) or "없음"
    marker = "본보기(다른 날 글"
    assert marker in p
    return p.replace(marker, ADD_RULES.format(indoor=indoor) + marker, 1)


def use():
    D5.use(D4)
    D4.all_checks = all_checks
    D5.all_checks = all_checks


# 실행 ─────────────────────────────
def run():
    D1.load_keys()
    import llm_chain as LC
    LC.CHAINS["diary-test6"] = WRITERS
    pool = LC.LLMPool("diary-test6", label="diary-test6", quiet=True)
    use()
    res = {"writers": WRITERS, "runs": RUNS, "days": {}}
    for r in range(RUNS):
        for w in WRITERS:
            record = {}
            for i, key in enumerate(ORDER):
                D4.CANDS[key] = D5.candidates(key, record)
                _REC.clear()
                _REC.update(record)
                p = prompt(key, record)
                orig = D4.prompt
                D4.prompt = lambda k, _p=p: _p
                try:
                    out = D4.one_run(pool, key, w)
                finally:
                    D4.prompt = orig
                out["cands"] = D4.CANDS[key]
                out["record_before"] = dict(record)
                last = next((t for t in reversed(out["tries"]) if t.get("raw")), None)
                for n in range(1, D5.DAYS[key][1] + 1):
                    rc = (last or {}).get("raw", {}).get(f"cut{n}") if last else None
                    if isinstance(rc, dict) and (rc.get("card") or "")[:3].upper() in CARDS:
                        record[rc["card"][:3].upper()] = {"i": i * 10 + n, "w": rc.get("weather"), "t": rc.get("time"), "day": key}
                d = res["days"].setdefault(key, {"names": D4.names_in(key), "out": {}})
                d["out"].setdefault(w, []).append(out)
                json.dump(res, open(os.path.join(T, "results6.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(LC.usage_line())


def recheck():
    """5차 답(마지막 판)을 6차 검사로 — 새 검사가 5차에서 찾은 것을 잡는지."""
    use()
    res = json.load(open(os.path.join(T, "results5.json"), encoding="utf-8"))
    for k in ORDER:
        for w, runs in res["days"].get(k, {}).get("out", {}).items():
            for i, run in enumerate(runs):
                D4.CANDS[k] = run["cands"]
                _REC.clear()
                _REC.update(run["record_before"])
                last = next((t for t in reversed(run["tries"]) if t.get("raw")), None)
                if not last:
                    continue
                _, _, ch = all_checks(k, last["raw"])
                fails = [f"{('cut' + str(c) + ' ') if c else ''}{a}: {x}" for c, a, y, x in ch if not y]
                print(f"{k} {w} {i + 1}번째 —", "통과" if not fails else "\n    " + "\n    ".join(fails))


def page():
    import build_plans as BP
    use()
    res = json.load(open(os.path.join(T, "results6.json"), encoding="utf-8"))
    tabs, days = [], []
    stat = {w: {"pass": 0, "first": 0, "n": 0, "writes": 0} for w in res["writers"]}
    for d in BP.DAYS:
        k = d["key"]
        if k not in res["days"]:
            continue
        day = res["days"][k]
        tabs.append(f'<button data-day="{k}">{d["tab"]}</button>')
        cols = [f'<div class="col goal"><span class="tag">목표 글(Claude · 카드 쓰기 전 글)</span>{D1.piece(D1.target(k))}</div>']
        for w in res["writers"]:
            for i, run in enumerate(day["out"].get(w) or []):
                D4.CANDS[k] = run["cands"]
                _REC.clear()
                _REC.update(run["record_before"])
                s = stat[w]
                s["n"] += 1
                s["writes"] += run["writes"]
                tries = run["tries"]
                last = next((t for t in reversed(tries) if t.get("raw")), None)
                if not last:
                    cols.append(f"<div class='col'><span class='tag'>{D1.NAMES[w]} · {i + 1}번째</span><b class='fail'>빈 응답</b></div>")
                    continue
                v, info, ch = all_checks(k, last["raw"])
                fails = [(cc, a, x) for cc, a, y, x in ch if not y]
                ok = not fails
                s["pass"] += ok
                s["first"] += bool(tries[0].get("raw") and not [1 for _, _, y, _ in all_checks(k, tries[0]["raw"])[2] if not y])
                hist = " → ".join("빈 응답" if not t.get("raw") else ("통과" if not t["fails"] else f"걸림 {len(t['fails'])}") for t in tries)
                cand = " / ".join(f"칸{n + 1}: " + " · ".join(f"{x} {html.escape(CARDS[x][1])}" for x in sl) for n, sl in enumerate(run["cands"]["slots"]))
                used = ", ".join(f"{c}({r['day']})" for c, r in run["record_before"].items()) or "없음"
                fl = "".join(f"<li class='n'>✗ {('cut' + str(cc) + ' ') if cc else ''}{html.escape(a)} — {html.escape(str(x))}</li>" for cc, a, x in fails)
                earlier = "".join(f"<li class='n'>{j + 1}번째 쓰기 걸림: " + html.escape(" · ".join(f"{('cut' + str(c) + ' ') if c else ''}{a}" for c, a, _ in t["fails"])) + "</li>"
                                  for j, t in enumerate(tries[:-1]) if t.get("raw") and t["fails"])
                cols.append(f'<div class="col"><span class="tag">{D1.NAMES[w]} · {i + 1}번째</span><div class="run">'
                            f'<b><span class="{"pass" if ok else "fail"}">{"통과" if ok else "끝내 못 통과"}</span></b>'
                            f'<div class="tries">쓰기 {run["writes"]}번: {html.escape(hist)}</div>'
                            f'<details class="mat"><summary>후보 · 앞서 쓴 카드 · 앞선 걸림</summary><p>{cand}</p><p>앞서 쓴 카드: {html.escape(used)}</p><ul class="chk">{earlier}</ul></details>'
                            f'{D4.piece4(k, last["raw"], v, info)}<ul class="chk">{fl or "<li class=y>✓ 검사 전부 통과</li>"}</ul></div></div>')
        mat = (f"<details class='mat'><summary>재료 · 그날의 종목</summary><p>그날의 종목: {html.escape(' · '.join(day['names']))}</p>"
               f"<p>{html.escape(D3.material_text(D3.material(k))).replace(chr(10), '<br>')}</p></details>")
        days.append(f'<div class="day" id="d{k}">{mat}<div class="cols">{"".join(cols)}</div></div>')
    rows = "".join(f"<tr><td>{D1.NAMES[w]}</td><td>{s['first']}/{s['n']}</td><td>{s['pass']}/{s['n']}</td><td>{s['writes'] / max(s['n'], 1):.1f}번</td></tr>"
                   for w, s in stat.items())
    first = BP.DAYS[0]["key"]
    js = ("function show(k){document.querySelectorAll('.day').forEach(function(d){d.classList.toggle('on',d.id==='d'+k)});"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.classList.toggle('on',b.dataset.day===k)})}"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.onclick=function(){show(b.dataset.day)}});"
          f"show('{first}');")
    out = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>전장 일지 자동화 6차 시험</title><style>{D4.CSS}</style></head><body><div class="wrap">
<h1>전장 일지 자동화 6차 시험 — Nemotron 하나, 5차 글에서 찾은 넷을 검사에</h1>
<table class="sumt"><tr><th>쓰는 모델</th><th>첫 번에 통과</th><th>걸린 칸 다시 써서 통과</th><th>평균 쓰기 횟수</th></tr>{rows}</table>
<div class="tabs">{"".join(tabs)}</div>{"".join(days)}
<p class="cap">목업 — 편마다 두 번, 날짜 순으로 사용 기록을 이어 씀. 5차에서 더한 것: 안쪽 카드는 날씨 없음 · 관전 포인트 일을 끝난 일로 쓰지 않음 ·
재료에 없는 바다 건너 까닭 없음 · 장중 고지를 마감처럼 쓰지 않음. 점선 상자 = 고른 카드 · 날씨 · 밤낮(그림은 안 그림). <span class="add">노란 바탕</span> = 코드가 붙인 문장.</p>
</div><script>{js}</script></body></html>"""
    open(os.path.join(HERE, "output", "mock_diary_test6.html"), "w", encoding="utf-8").write(out)
    print(re.sub(r"<[^>]+>", " ", rows))


if __name__ == "__main__":
    if "--recheck" in sys.argv:
        recheck()
        sys.exit()
    if "--page" not in sys.argv:
        run()
    page()
