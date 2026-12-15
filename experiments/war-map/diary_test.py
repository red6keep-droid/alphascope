"""전장 일지 자동화 시험 — 무료 모델이 목표 글(3안)을 얼마나 따라 쓰나.

    python experiments/war-map/diary_test.py            # 모델 호출 → diary-test/results.json
    python experiments/war-map/diary_test.py --page     # 결과만 다시 그려 output/mock_diary_test.html

- 재료 = 그날 시황 글(diary-test/src/*.txt) + 코드가 정할 값(세기 말 · 연속 · 고지 · 주인공 · 그림 수 · 앞 편 끝 물음).
  운영에서는 코드가 숫자로 정할 값인데, 이 시험에서는 날마다 손으로 적었다(FACTS).
- 본보기 = 목표 글 한 편(build_plans.DAYS 의 3안). 쓰는 날의 목표 글은 주지 않는다(다른 날 것 하나).
- 검사 = 코드(숫자 수 · 제목의 지수 이름 · 시황 글에 없는 종목 이름 · 금지 낱말 · 시점 · 주인공 · 끝 물음 · 길이 · 그림 수).
- 키는 .env 의 GROQ_API_KEY · NVIDIA_API_KEY 만 읽는다(다른 값은 환경에 올리지 않는다).
"""
import html
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
T = os.path.join(HERE, "diary-test")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "experiments"))
sys.stdout.reconfigure(encoding="utf-8")


def load_keys():
    for line in open(os.path.join(ROOT, ".env"), encoding="utf-8"):
        k, _, v = line.strip().partition("=")
        if k.strip() in ("GROQ_API_KEY", "NVIDIA_API_KEY") and v.strip():
            os.environ[k.strip()] = v.strip().strip('"').strip("'")


MODELS = ["groq", "groq-qwen", "groq-oss20", "nvidia-nemotron"]
NAMES = {"groq": "gpt-oss-120b", "groq-qwen": "Qwen 3.8 27B", "groq-oss20": "gpt-oss-20b", "nvidia-nemotron": "Nemotron 3 Ultra"}

# 운영에서 코드가 정할 값 (이 시험에서는 손으로)
FACTS = {
    "1123": dict(src="kr-1123", market="kr", date="2026년 11월 23일 월요일", strength="크게 진 하루 (급락)", words=["크게", "패배", "진 하루", "후퇴"],
                 streak="이틀째 패배", hill=None, hero="하락이", scene="급락 — 충격이 주인공 바로 옆에 떨어지는 장면, 주인공이 몸을 던짐",
                 cuts=2, prev=None, example="1130"),
    "1130": dict(src="kr-1130", market="kr", date="2026년 11월 30일 월요일", strength="대승 (급등)", words=["대승", "승리", "전진"],
                 streak="사흘째 승리", hill="지난주에 내준 5,000 고지를 되찾음", hero="상승이", scene="연속 승리 — 고지 위 환호 · 헹가래 장면",
                 cuts=3, prev=None, example="1123"),
    "1201": dict(src="us-1201", market="us", date="2026년 11월 30일 월요일(미국 현지)", strength="승리 (상승)", words=["승리", "전진"],
                 streak="이틀째 승리", hill=None, hero="상승이", scene="상승 — 함성 지르며 달려 나가는 장면",
                 cuts=2, prev=None, example="1130"),
    "1201kr": dict(src="kr-1201", market="kr", date="2026년 12월 1일 화요일", strength="승리 (상승)", words=["승리", "전진"],
                   streak="나흘째 승리", hill="장중 5,300 고지에 올랐다가 한 발 아래로 내려옴", hero="상승이", scene="연속 승리 — 어깨동무 장면",
                   cuts=2, prev="바다 건너 하늘은 오늘 밤 맑을까.", example="1130"),
}

VIEW = {
    "kr": "한국 증시 이야기다. 한국 사람이 쓴다. 한국 = '우리 전선', 미국 = '바다 건너'(밤사이 바다 건너에서 온 소식).",
    "us": "미국 증시 이야기다. 미국 전선 안에 있는 사람이 쓴다. '우리 전선' · '바다 건너'라는 말을 쓰지 않고, 한국 이야기를 넣지 않는다.",
}

RULES = """너는 증권 뉴스 사이트의 '전장 일지' 칸을 쓴다. 그날 증시 시황 글을 읽은 독자가 이어서 보는, 신문 만평 같은 짧은 글이다. 증시를 전장에 빗대지만 재미가 목적이다.

규칙:
1. 독자가 시황 글에서 이미 읽은 사실만 쓴다. 시황 글에 없는 사실 · 숫자 · 종목을 지어내지 않는다.
2. 다루는 순서: 지수의 하루 → 대표 종목 → 그날 가장 큰 소식 하나. 나머지 소식은 버린다.
3. 이름은 실제 이름 그대로 쓴다(정부 · 외국인 · 증안펀드 · 엔비디아 · 삼성전자 …). 다른 말로 바꿔 부르지 않는다.
4. 전장 말은 움직임과 분위기에만 쓴다: 전진 · 후퇴 · 승리 · 패배 · 고지 · 깃발 · 진지 · 참호 · 비 · 구름 · 바람. 적은 없다(적군 · 상대편 군대를 쓰지 않는다). 죽음 · 피 · 부상 묘사를 쓰지 않는다.
5. 숫자는 글 전체에 0 ~ 1개. 등락률(%)은 쓰지 않는다 — 글 아래 전황판이 따로 보여 준다. 오르내림의 세기는 아래 '세기 말'로 나타낸다.
6. 시점: {view}
7. 그림이 {cuts}장이다. 그림마다 글 한 덩이(2 ~ 4문장, 80 ~ 130자). 첫 덩이 = 그날의 전투(지수 · 대표 종목), 작은 제목 없음. 다음 덩이마다 작은 제목(15자 안) + 그날 큰 소식이나 다음에 볼 것.
8. 첫 덩이에 그림의 주인공 '{hero}'가 한 번 나와 그림 장면대로 움직인다. 그림 장면: {scene}. (캐릭터: 상승이 = 불꽃 머리 병사, 하락이 = 파란 큰 귀 병사, 분석이 = 작전 천막의 노란 새 참모)
9. 마지막 덩이의 마지막 문장은 다음에 볼 것을 묻는 물음 하나로 끝낸다. 결과를 맞히지 않는다.
10. {prev}
11. 제목: 지수 이름(코스피 · 코스닥 · 나스닥 · S&P · 다우)을 넣지 않는다. 메타포로, 호기심이 가게, 20자 안. 다른 제목 시안 2개도.
12. 캐릭터 한마디: 그날 기분을 담은 짧은 대사 한 줄(숫자 없음, 25자 안). 말하는 캐릭터는 상승이 · 하락이 · 분석이 중 하나.
13. 사라 · 팔라는 권유를 하지 않는다.

오늘 정해진 값(코드가 숫자로 정함 — 그대로 따른다):
- 날짜: {date}
- 세기 말: {strength}
- 연속: {streak}
- 고지: {hill}

본보기(다른 날 글 — 짜임과 말투만 참고, 내용은 베끼지 않는다):
{example}

오늘의 시황 글:
<<<
{src}
>>>

JSON 하나만 답한다:
{{"title": "...", "alts": ["...", "..."], "cuts": [{{"subtitle": null, "text": "..."}}, {{"subtitle": "...", "text": "..."}}], "say": {{"who": "...", "line": "..."}}}}"""


def target(key):
    import build_plans as BP
    d = next(x for x in BP.DAYS if x["key"] == key)
    c = d["c"]
    return {"title": c["title"], "alts": c["alts"],
            "cuts": [{"subtitle": t, "text": x} for t, _, x in c["cuts"]],
            "say": {"who": c["say"][0], "line": c["say"][1]}}


def prompt(key):
    f = FACTS[key]
    src = open(os.path.join(T, "src", f["src"] + ".txt"), encoding="utf-8").read()
    prev = (f"앞 편(같은 시장)의 끝 물음은 \"{f['prev']}\" 이다. 오늘 첫 문장은 그 물음에 답하듯 시작한다."
            if f["prev"] else "앞 편과 잇지 않는다(첫 편).")
    return RULES.format(view=VIEW[f["market"]], cuts=f["cuts"], hero=f["hero"], scene=f["scene"], prev=prev,
                        date=f["date"], strength=f["strength"], streak=f["streak"], hill=f["hill"] or "없음",
                        example=json.dumps(target(f["example"]), ensure_ascii=False, indent=1), src=src)


def unit_names():
    p = os.path.join(ROOT, "data", "store", "war-map", "units.json")
    names = {x["name"] for x in json.load(open(p, encoding="utf-8"))}
    return names | {"엔비디아", "알파벳", "애플", "마이크론", "브로드컴", "테슬라", "삼성생명", "한화오션", "SK스퀘어"}


VERB_JOSA = {"번지": "는"}   # 이름이 움직임 말 줄기와 같은 종목 — 그 뒤 글자는 조사로 치지 않음(`노을빛이 번지는`)


def name_in(n, text):
    """종목 이름이 낱말로 나왔나 — 앞이 비고, 뒤는 비거나 조사(diary_test4.names_in 과 같은 경계).
    `번지며`의 번지(미국 Bunge) · `실효성`의 효성을 종목으로 잡지 않게(12-10 저녁 편이 이것으로 안 나감)."""
    josa = "".join(c for c in "와과가이는은을를의도만에로" if c not in VERB_JOSA.get(n, ""))
    return bool(re.search(r"(?<![가-힣A-Za-z])" + re.escape(n) + r"(?=$|[^가-힣A-Za-z]|[" + josa + "])", text))


def check(key, out):
    """코드 검사 — [(이름, 통과?, 설명)]"""
    f = FACTS[key]
    src = open(os.path.join(T, "src", f["src"] + ".txt"), encoding="utf-8").read()
    cuts = out.get("cuts") or []
    body = " ".join(c.get("text") or "" for c in cuts)
    allt = body + " " + (out.get("title") or "") + " " + " ".join(out.get("alts") or []) + " " + (out.get("say") or {}).get("line", "")
    nums = re.findall(r"\d[\d,.]*", body)
    bad_names = sorted(n for n in unit_names() if len(n) >= 2 and name_in(n, allt) and n not in src)
    forbid = [w for w in ["적군", "적의", "적진", "사망", "전사", "죽", " 피를", " 피가", "테러", "사세요", "파세요", "팔아라", "사라 "] if w in allt]
    last = (cuts[-1].get("text") or "").strip() if cuts else ""
    r = [
        ("그림 수", len(cuts) == f["cuts"], f"{len(cuts)}장 / 정한 수 {f['cuts']}"),
        ("숫자 0 ~ 1개", len(nums) <= 1 and "%" not in body, f"{len(nums)}개" + (" · % 있음" if "%" in body else "")),
        ("제목에 지수 이름 없음", not re.search(r"코스피|코스닥|나스닥|S&P|다우", (out.get("title") or "")), out.get("title") or ""),
        ("시황 글에 없는 종목 없음", not bad_names, ", ".join(bad_names) or "없음"),
        ("금지 낱말 없음", not forbid, ", ".join(forbid) or "없음"),
        ("세기 말", any(w in body for w in f["words"]), "/".join(f["words"])),
        ("주인공 등장", f["hero"] in (cuts[0].get("text") or "") if cuts else False, f["hero"]),
        ("끝이 물음", bool(re.search(r"(까|나|가|지)[.?]?$|\?$", last)), last[-20:]),
        ("길이", all(len(c.get("text") or "") <= 160 for c in cuts), " · ".join(str(len(c.get("text") or "")) for c in cuts) + "자"),
    ]
    if f["market"] == "us":
        hit = [w for w in ["우리 전선", "바다 건너", "한국", "코스피"] if w in allt]
        r.append(("미국 편 시점", not hit, ", ".join(hit) or "없음"))
    return r


def run():
    load_keys()
    import llm_chain as LC
    LC.CHAINS["diary-test"] = MODELS
    pool = LC.LLMPool("diary-test", label="diary-test", quiet=True)
    res = {"models": [m for m in MODELS if m in pool.chain], "days": {}}
    for key in FACTS:
        p = prompt(key)
        res["days"][key] = {"prompt_chars": len(p), "out": {}}
        for m in res["models"]:
            t0 = time.time()
            try:
                v = pool.generate_json(p, temperature=0.7, steps=[m], quiet=True)
                err = None
            except Exception as e:  # noqa: BLE001
                v, err = None, str(e)[:300]
            res["days"][key]["out"][m] = {"value": v, "error": err, "sec": round(time.time() - t0, 1)}
            print(key, m, "ok" if v else "실패", round(time.time() - t0, 1), "초", flush=True)
    json.dump(res, open(os.path.join(T, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(LC.usage_line())


CSS = """
:root{--ink:#222;--paper:#fffdf6;--line:rgba(0,0,0,.14);--sub:#6b6b6b;--page:#f4f1ea;--chip:#ece7da;--ok:#1f7a3a;--no:#b3261e;--on:#2b2b2b;--onink:#fff}
@media (prefers-color-scheme:dark){:root{--ink:#eee;--paper:#1f1f1f;--line:rgba(255,255,255,.16);--sub:#aaa;--page:#141414;--chip:#2a2a2a;--ok:#6fcf8a;--no:#ff8a80;--on:#eee;--onink:#141414}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font-family:system-ui,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;line-height:1.7}
.wrap{max-width:1700px;margin:0 auto;padding:18px 16px 60px}
h1{font-size:1.2rem;margin:.1em 0 .4em}
.sum{font-size:.9rem;color:var(--sub);margin:0 0 12px}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px}
.tabs button{font:inherit;font-size:.92rem;border:1px solid var(--line);background:var(--paper);color:var(--ink);border-radius:999px;padding:.3em .9em;cursor:pointer}
.tabs button.on{background:var(--on);color:var(--onink);border-color:var(--on);font-weight:700}
.day{display:none}.day.on{display:block}
.cols{display:grid;grid-template-columns:repeat(5,minmax(260px,1fr));gap:12px;overflow-x:auto;align-items:start}
.col{background:var(--paper);border:1px solid var(--line);border-radius:10px;padding:12px;min-width:0}
.col.goal{outline:2px solid var(--on)}
.tag{font-size:.78rem;font-weight:700;background:var(--chip);border-radius:4px;padding:.1em .5em}
.score{float:right;font-size:.8rem;font-weight:700}
.col h2{font-size:1.05rem;line-height:1.4;margin:.6em 0 .3em}
.alts{font-size:.8rem;color:var(--sub);margin:0 0 .5em}
.col h4{font-size:.92rem;margin:.8em 0 .1em}
.col p{margin:.3em 0;font-size:.92rem}
.say{margin:.6em 0;padding:6px 10px;border-radius:10px;background:var(--chip);font-size:.88rem;font-weight:600}
.chk{list-style:none;padding:0;margin:.6em 0 0;font-size:.78rem;border-top:1px dashed var(--line);padding-top:.5em}
.chk li{margin:.1em 0}.chk .y{color:var(--ok)}.chk .n{color:var(--no);font-weight:700}
.err{color:var(--no);font-size:.85rem}
.cap{color:var(--sub);font-size:.8rem;margin:20px 0 0}
"""


def piece(v):
    if not v:
        return ""
    cuts = "".join((f"<h4>{html.escape(c['subtitle'])}</h4>" if c.get("subtitle") else "") + f"<p>{html.escape(c.get('text') or '')}</p>"
                   for c in v.get("cuts") or [])
    say = v.get("say") or {}
    return (f"<h2>{html.escape(v.get('title') or '')}</h2><div class='alts'>{' / '.join(html.escape(a) for a in v.get('alts') or [])}</div>"
            f"{cuts}<div class='say'>{html.escape(say.get('who', ''))} “{html.escape(say.get('line', ''))}”</div>")


def page():
    res = json.load(open(os.path.join(T, "results.json"), encoding="utf-8"))
    import build_plans as BP
    tabs, days, total = [], [], {m: [0, 0] for m in res["models"]}
    for d in BP.DAYS:
        k = d["key"]
        if k not in res["days"]:
            continue
        tabs.append(f'<button data-day="{k}">{d["tab"]}</button>')
        cols = [f'<div class="col goal"><span class="tag">목표 글(Claude)</span>{piece(target(k))}</div>']
        for m in res["models"]:
            o = res["days"][k]["out"].get(m) or {}
            v = o.get("value")
            if not v:
                cols.append(f'<div class="col"><span class="tag">{NAMES[m]}</span><p class="err">실패 — {html.escape(o.get("error") or "")}</p></div>')
                total[m][1] += 1
                continue
            ch = check(k, v)
            ok = sum(1 for _, y, _ in ch if y)
            total[m][0] += ok == len(ch)
            total[m][1] += 1
            li = "".join(f'<li class="{"y" if y else "n"}">{"✓" if y else "✗"} {html.escape(n)} — {html.escape(str(x))}</li>' for n, y, x in ch)
            cols.append(f'<div class="col"><span class="tag">{NAMES[m]}</span><span class="score">검사 {ok}/{len(ch)} · {o.get("sec")}초</span>'
                        f'{piece(v)}<ul class="chk">{li}</ul></div>')
        days.append(f'<div class="day" id="d{k}"><div class="cols">{"".join(cols)}</div></div>')
    sm = " · ".join(f"{NAMES[m]} 검사 전부 통과 {a}/{b}편" for m, (a, b) in total.items())
    first = BP.DAYS[0]["key"]
    js = ("function show(k){document.querySelectorAll('.day').forEach(function(d){d.classList.toggle('on',d.id==='d'+k)});"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.classList.toggle('on',b.dataset.day===k)})}"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.onclick=function(){show(b.dataset.day)}});"
          f"show('{first}');")
    out = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>전장 일지 자동화 시험</title><style>{CSS}</style></head><body><div class="wrap">
<h1>전장 일지 자동화 시험 — 목표 글 vs 무료 모델</h1>
<p class="sum">{html.escape(sm)}</p>
<div class="tabs">{"".join(tabs)}</div>{"".join(days)}
<p class="cap">목업 — 모델마다 한 번씩 쓴 글(온도 0.7). 아래 ✓ · ✗ 는 코드 검사. 재미 · 말맛은 눈으로 판단.</p>
</div><script>{js}</script></body></html>"""
    open(os.path.join(HERE, "output", "mock_diary_test.html"), "w", encoding="utf-8").write(out)
    print(sm)


if __name__ == "__main__":
    if "--page" not in sys.argv:
        run()
    page()
