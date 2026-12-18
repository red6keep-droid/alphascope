"""전장 일지 자동화 3차 시험 — 재료를 줄이고 틀을 칸으로 고정, 숫자 문장 · 세기 말 · 끝 물음은 코드가 맡는다.

    python experiments/war-map/diary_test3.py            # 호출 → diary-test/results3.json → 목업
    python experiments/war-map/diary_test3.py --page     # 목업만 다시

2차(diary_test2.py)와 다른 점 — 설계 ⓐ ~ ⓓ:
  ⓐ 재료 = 시황 글 통째가 아니라 코드가 잘라 낸 네 가지(머리 제목 · 한눈에 보기 · 변수 제목 · 관전 포인트).
     미국 편은 `한국`이 든 문장 · 줄을 뺀다(미국 편 시점 규칙).
  ⓑ 틀 = 그림마다 칸(cut1 · cut2 · cut3)으로 받는다 → 그림 수는 모델이 어길 수 없다.
     세기 말 문장(`이틀째 패배, 그것도 크게 진 하루다.`)은 코드가 첫 칸 끝에 붙이고,
     끝 물음은 모델이 `question` 칸에 따로 내면 코드가 마지막 칸 끝에 붙인다.
  ⓒ 숫자가 든 문장은 코드가 뺀다(고지 숫자처럼 코드가 준 숫자는 남김). 뺀 문장은 목업에 보인다.
  ⓓ 사실 확인은 좁게 — 재료에서 `아직 안 일어난 일`을 코드가 뽑아 넘기고, 일지가 그것을 이미 일어난 일처럼 썼는지 ·
     때를 바꿨는지만 묻는다(Nemotron). 코드도 재료에 없는 때 말(`다음 주` · `다음 달` · `내년`)을 잡는다.
쓰는 모델 = gpt-oss-120b · Qwen 3.8 27B · Nemotron 3 Ultra, 편마다 한 번씩(다시 쓰기 없음). 키는 .env 의 GROQ · NVIDIA 만.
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
import diary_test2 as D2  # noqa: E402

T = D1.T
WRITERS = ["groq", "groq-qwen", "nvidia-nemotron"]
CHECKER = "nvidia-nemotron"
MAX_CUT = 180  # 코드가 붙인 문장까지 합한 한 칸 길이


# ── ⓐ 재료 줄이기 ─────────────────────────────────────────────

def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def material(key):
    """시황 글에서 네 가지만 잘라 낸다 → {head, glance, vars, watch}"""
    f = D1.FACTS[key]
    lines = [x.strip() for x in open(os.path.join(T, "src", f["src"] + ".txt"), encoding="utf-8").read().split("\n")]
    head = lines[0].split(":", 1)[-1].strip()
    i = lines.index("한눈에 보기")
    glance = lines[i + 1]
    j = lines.index("장을 움직인 변수")
    k = next(n for n, x in enumerate(lines) if x == "업종과 주요 종목")
    vars_ = [re.sub(r"^\d+\.\s*", "", x) for x in lines[j + 1:k] if re.match(r"^\d+\.\s", x)]
    w = next(n for n, x in enumerate(lines) if x.endswith("관전 포인트"))
    e = next(n for n, x in enumerate(lines) if x == "함께 보는 페이지")
    watch = [x for x in lines[w + 1:e] if x]
    gl = sentences(glance)
    if f["market"] == "us":  # 미국 편은 한국 이야기를 넣지 않는다
        gl = [s for s in gl if "한국" not in s]
        watch = [x for x in watch if "한국" not in x]
    return {"head": head, "glance": gl, "vars": vars_, "watch": watch}


def material_text(m):
    return (f"머리 제목: {m['head']}\n한눈에 보기: {' '.join(m['glance'])}\n"
            f"그날의 변수: {' / '.join(m['vars'])}\n아직 안 일어난 일(관전 포인트): {' / '.join(m['watch'])}")


FUTURE = r"오늘 밤|대기|앞두|예정|열린다|열릴|발표될|여부|갈림길|분수령|남은"


def pending(m):
    """ⓓ 아직 안 일어난 일 목록 — 관전 포인트 전부 + 한눈에 보기에서 앞일을 말하는 문장."""
    return m["watch"] + [s for s in m["glance"] if re.search(FUTURE, s)]


# ── ⓑ 칸 고정 · 코드가 붙이는 문장 ─────────────────────────────

def has_batchim(word):
    c = word[-1]
    return "가" <= c <= "힣" and (ord(c) - 0xAC00) % 28 != 0


def strength_sentence(f):
    """연속 + 세기 말 → `이틀째 패배, 그것도 크게 진 하루다.` / `이틀째 승리다.`"""
    label = f["strength"].split(" (")[0]
    streak = f["streak"]
    if label in streak:
        tail = label
    else:
        return f"{streak}, 그것도 {label}{'이다' if has_batchim(label) else '다'}."
    return f"{streak}{'이다' if has_batchim(tail) else '다'}."


RULES = """너는 증권 뉴스 사이트의 '전장 일지' 칸을 쓴다. 그날 증시 시황 글을 읽은 독자가 이어서 보는, 신문 만평 같은 짧은 글이다. 증시를 전장에 빗대지만 재미가 목적이다.

규칙:
1. 아래 재료에 있는 사실만 쓴다. 재료에 없는 사실 · 종목 · 사람 · 기관을 지어내지 않는다.
2. 다루는 순서: 지수의 하루 → 대표 종목 → 그날 가장 큰 소식 하나. 나머지는 버린다.
3. 이름은 실제 이름 그대로 쓴다(정부 · 외국인 · 증안펀드 · 엔비디아 · 삼성전자 …). 증권사 · 전문가 이름은 쓰지 않는다.
4. 전장 말은 움직임과 분위기에만: 전진 · 후퇴 · 고지 · 깃발 · 진지 · 참호 · 비 · 구름 · 바람. 적은 없다. 죽음 · 피 · 부상을 쓰지 않는다.
5. 숫자를 쓰지 않는다(고지 숫자만 예외). 숫자가 든 문장은 코드가 지운다.
6. 시점: {view}
7. '아직 안 일어난 일'은 아직 안 일어난 일로 쓴다. 때(오늘 밤 · 금요일)를 바꾸지 않는다.
8. 그림이 {cuts}장이다. 칸마다 2 ~ 3문장, 60 ~ 110자.
   - cut1 = 그날의 전투(지수 · 대표 종목). 작은 제목 없음. 그림의 주인공 '{hero}'가 한 번 나와 그림 장면대로 움직인다. 그림 장면: {scene}.
     cut1 끝에는 코드가 "{strength_sentence}" 를 붙인다 — 이 말(몇째 승리 · 패배)은 네가 쓰지 않는다.
   - cut2{more} = 작은 제목(15자 안) + 그날 큰 소식이나 다음에 볼 것.
   (캐릭터: 상승이 = 불꽃 머리 병사, 하락이 = 파란 큰 귀 병사, 분석이 = 작전 천막의 노란 새 참모)
9. question = 다음에 볼 것을 묻는 물음 한 문장(전장 말로, 30자 안, '?' 로 끝). 코드가 마지막 칸 끝에 붙인다. 칸 글에는 물음을 쓰지 않는다. 결과를 맞히지 않는다.
10. {prev}
11. 제목: 지수 이름(코스피 · 코스닥 · 나스닥 · S&P · 다우)을 넣지 않는다. 메타포로, 호기심이 가게, 20자 안. 다른 제목 시안 2개도.
12. say = 그날 기분을 담은 캐릭터 한마디(숫자 없음, 25자 안). who 는 상승이 · 하락이 · 분석이 중 하나.
13. 사라 · 팔라는 권유를 하지 않는다.
{hill}
본보기(다른 날 글 — 짜임과 말투만 참고, 내용은 베끼지 않는다):
{example}

오늘의 재료({date}):
<<<
{material}
>>>

JSON 하나만 답한다:
{shape}"""


def shape(n):
    cuts = ['"cut1": {"text": "..."}'] + [f'"cut{i}": {{"subtitle": "...", "text": "..."}}' for i in range(2, n + 1)]
    return '{"title": "...", "alts": ["...", "..."], ' + ", ".join(cuts) + ', "question": "...?", "say": {"who": "...", "line": "..."}}'


def prompt(key):
    f = D1.FACTS[key]
    m = material(key)
    prev = (f"앞 편(같은 시장)의 끝 물음은 \"{f['prev']}\" 이다. cut1 첫 문장은 그 물음에 답하듯 시작한다."
            if f["prev"] else "앞 편과 잇지 않는다(첫 편).")
    more = "".join(f" · cut{i}" for i in range(3, f["cuts"] + 1))
    hill = f"14. 고지: {f['hill']} — cut1 에 한 번 쓴다.\n" if f["hill"] else ""
    return RULES.format(view=D1.VIEW[f["market"]], cuts=f["cuts"], hero=f["hero"], scene=f["scene"],
                        strength_sentence=strength_sentence(f), more=more, prev=prev, hill=hill,
                        example=json.dumps(D1.target(f["example"]), ensure_ascii=False, indent=1),
                        date=f["date"], material=material_text(m), shape=shape(f["cuts"]))


# ── ⓒ 숫자 문장 빼기 · 조립 ──────────────────────────────────

DATE_NUM = re.compile(r"\d{1,2}월(?:\s?\d{1,2}일)?")   # 날짜는 숫자로 쓴다(12월 17일 · 12월 중순) — 숫자 검사에서 뺌


UNIT = r"\s?(?:%|퍼센트|포인트|bp|원|달러|엔|유로|위안|억|조|만)"   # 수치 단위 — 이 말이 붙으면 어림수 꼴이어도 수치값
NUM = re.compile(r"(?<![\d.,])(\d[\d,]*)(\.\d+)?(" + UNIT + ")?")


def rough(n):
    """어림 말에 쓰는 수인가 — 10 이하(2배 · 3대 지수) · 앞자리 하나만 있는 수(20 · 300) · 1,000 이상은 백 단위로 떨어지는 수(5000선 · 5,100 고지)."""
    v = int(n)
    return v <= 10 or (v < 1000 and v % 10 ** (len(n) - 1) == 0) or (v >= 1000 and v % 100 == 0)


def nums_of(s, known=None):
    """글 속의 수치값들(날짜 N월 · N월 N일 뺌) — 쉼표 없이. 막는 것은 정확한 수치값(등락률 · 지수 값 · 금액)이고,
    어림 말(`5000선` · `2배` · `3대 지수`)은 이야기의 말이라 세지 않는다. 수치값 = 소수 · 단위가 붙은 수 · 어림수 꼴이 아닌 수.
    known 을 주면 1,000 이상 어림수(지수 선 · 고지)는 그 안에 있는 것만 어림 말로 본다 — 재료에 없는 선을 지어낸 문장은 남기지 않는다."""
    out = []
    for whole, frac, unit in NUM.findall(DATE_NUM.sub(" ", s or "")):
        n = whole.replace(",", "")
        if n and (frac or unit or not rough(n) or (known is not None and int(n) >= 1000 and n not in known)):
            out.append(n)
    return out


def allowed_numbers(f):
    return {x.replace(",", "") for x in re.findall(r"\d[\d,]*", f["hill"] or "") if x.strip(",")}


def known_numbers(key):
    """그 편에서 써도 되는 큰 어림수 — 코드가 준 고지 값 + 재료에 적힌 선(`5,000선`)."""
    big = {x.replace(",", "") for x in re.findall(r"\d[\d,]*", material_text(material(key))) if x.strip(",")}
    return allowed_numbers(D1.FACTS[key]) | {n for n in big if int(n) >= 1000 and rough(n)}


def strip_numbers(text, ok, streak):
    """수치값이 든 문장 빼기(어림 말은 남김 — nums_of) + 모델이 스스로 쓴 세기 말 문장 빼기(코드가 붙이므로)."""
    keep, cut, dup = [], [], []
    for s in sentences(text):
        nums = nums_of(s, ok)
        if streak in s:
            dup.append(s)
        elif "%" in s or any(n not in ok for n in nums):
            cut.append(s)
        else:
            keep.append(s)
    return " ".join(keep), cut, dup


def assemble(key, raw):
    """모델 칸 → 일지(diary_test 의 꼴) + 코드가 한 일 기록."""
    f = D1.FACTS[key]
    ok = known_numbers(key)
    cuts, removed, dups, missing = [], [], [], []
    for i in range(1, f["cuts"] + 1):
        c = raw.get(f"cut{i}")
        if not isinstance(c, dict) or not (c.get("text") or "").strip():
            missing.append(f"cut{i}")
            cuts.append({"subtitle": None if i == 1 else "", "text": ""})
            continue
        text, cut, dup = strip_numbers(c["text"], ok, f["streak"])
        removed += cut
        dups += dup
        cuts.append({"subtitle": None if i == 1 else (c.get("subtitle") or ""), "text": text})
    q = (raw.get("question") or "").strip()
    q_ok = bool(re.search(r"(까|나|가|지|냐)[.?]?$|\?$", q))
    if q and not q.endswith("?"):
        q = q.rstrip(".") + "?"
    added = [strength_sentence(f)]
    cuts[0]["text"] = (cuts[0]["text"] + " " + added[0]).strip()
    if q:
        cuts[-1]["text"] = (cuts[-1]["text"] + " " + q).strip()
        added.append(q)
    v = {"title": raw.get("title") or "", "alts": raw.get("alts") or [], "cuts": cuts, "say": raw.get("say") or {}}
    return v, {"removed": removed, "dups": dups, "missing": missing, "added": added, "q_ok": q_ok, "q": q}


# ── 검사 ────────────────────────────────────────────────────

import diary_rules as DR  # noqa: E402
FORBID = DR.FORBID   # 규칙 · 예문 = diary_rules.py
ECHO = ["아직 안 일어난", "결과를 예측", "다음에 볼 것", "세기 말", "그림 장면"]  # 지시문 말을 그대로 베낌


def check(key, v, info):
    f = D1.FACTS[key]
    r = []
    for name, y, x in D2.check(key, v):
        if name == "길이":
            y = all(len(c.get("text") or "") <= MAX_CUT for c in v["cuts"])
            x = x.replace("자", f"자 (칸마다 {MAX_CUT}자 안)")
        if name == "금지 낱말 없음":  # 1차 검사의 `죽` 은 `숨을 죽인다`도, `적의` 는 `실적의`도 잡아서 좁힘
            allt = D2.diary_text(v)
            hit = DR.forbid_hits(allt)
            y, x = not hit, DR.describe(allt)
        r.append((name, y, x))
    r.insert(0, ("모든 칸을 씀", not info["missing"], ", ".join(info["missing"]) or "빠진 칸 없음"))
    r.append(("물음 칸이 물음꼴", info["q_ok"], info["q"] or "물음 없음"))
    if f["prev"]:
        same = info["q"].rstrip(".?") == f["prev"].rstrip(".?")
        r.append(("끝 물음이 앞 편 물음과 다름", not same, "앞 편 물음을 그대로 씀" if same else "다름"))
    echo = [w for w in ECHO if w in D2.diary_text(v)]
    r.append(("지시문 말 베끼기 없음", not echo, ", ".join(echo) or "없음"))
    short = [i + 1 for i, c in enumerate(v["cuts"]) if len(c.get("text") or "") < 40]
    r.append(("숫자 문장 뺀 뒤 칸이 남음", not short, (", ".join(f"cut{i}" for i in short) + " 40자 안") if short else "모두 40자 위"))
    return r


TIME_WORDS = ["다음 주", "다음 달", "내년", "지난달"]

NARROW = """아래는 그날 증시 시황에서 '아직 일어나지 않은 일' 목록과, 그날 쓴 짧은 '전장 일지'다.
일지는 증시를 전장에 빗댄다. 비유는 틀림이 아니다.

일지에서 아래 두 가지만 찾아라. 다른 것은 보지 마라.
1. 목록의 일을 이미 일어난 일처럼 쓴 문장(예: 열리지 않은 청문회를 '청문회에서 구름이 걷혔다'처럼 끝난 일로 씀).
2. 목록의 때를 바꾼 문장(예: '오늘 밤'을 '다음 주'로, '금요일'을 '다음 주 금요일'로).
앞일을 묻거나 기다리는 문장('청문회가 끝나면 구름이 걷힐까')은 틀림이 아니다.

아직 일어나지 않은 일:
{pending}

일지:
<<<
{diary}
>>>

JSON 하나만 답한다: {{"errors": [{{"sentence": "걸린 문장 그대로", "why": "목록의 어느 일을 어떻게 바꿨나"}}]}} — 없으면 {{"errors": []}}"""


def narrow_check(pool, key, v, m):
    text = D2.diary_text(v)
    src_all = material_text(m)
    code = [{"sentence": w, "why": "재료에 없는 때 말(코드 검사)"} for w in TIME_WORDS if w in text and w not in src_all]
    p = NARROW.format(pending="\n".join(f"- {x}" for x in pending(m)), diary=text)
    try:
        r = pool.generate_json(p, temperature=0.0, steps=[CHECKER], quiet=True)
        return code + [e for e in (r.get("errors") or []) if isinstance(e, dict)], None
    except Exception as e:  # noqa: BLE001
        return code, str(e)[:200]


# ── 실행 ────────────────────────────────────────────────────

def run():
    D1.load_keys()
    import llm_chain as LC
    LC.CHAINS["diary-test3"] = WRITERS
    pool = LC.LLMPool("diary-test3", label="diary-test3", quiet=True)
    res = {"writers": WRITERS, "days": {}}
    for key in D1.FACTS:
        m = material(key)
        p = prompt(key)
        res["days"][key] = {"prompt_chars": len(p), "material": m, "pending": pending(m), "out": {}}
        for w in WRITERS:
            t0 = time.time()
            try:
                raw = pool.generate_json(p, temperature=0.7, steps=[w], quiet=True)
                err = None
            except Exception as e:  # noqa: BLE001
                raw, err = None, str(e)[:300]
            o = {"raw": raw, "error": err, "sec": round(time.time() - t0, 1)}
            if raw:
                v, info = assemble(key, raw)
                ch = check(key, v, info)
                facts, ferr = narrow_check(pool, key, v, m)
                o.update(value=v, info=info, fails=[(a, x) for a, y, x in ch if not y], facts=facts, fact_error=ferr)
            print(f"{key} {w}: " + ("실패" if not raw else f"검사 걸림 {len(o['fails'])} · 때 · 앞일 {len(o['facts'])}"), flush=True)
            res["days"][key]["out"][w] = o
            json.dump(res, open(os.path.join(T, "results3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(LC.usage_line())


# ── 목업 ────────────────────────────────────────────────────

CSS = D2.CSS + """
.add{background:rgba(176,138,46,.22);border-radius:3px;padding:0 .15em}
.rm{font-size:.78rem;color:var(--sub);margin:.4em 0;text-decoration:line-through}
.rm b{text-decoration:none;display:inline-block;margin-right:.3em}
details.mat{margin:0 0 12px;font-size:.85rem}details.mat p{margin:.2em 0}
"""


# 확인 모델(Nemotron)이 걸어 넘긴 문장을 Claude 가 재료 · 원문과 대조한 결과 (12-04). 키 = (편, 모델, 몇째)
JUDGE = {
    ("1123", "groq", 0): "헛짚음 — 원문에 있는 그날 일(미국발 AI 투자 불안 · 전 업종 하락)",
    ("1123", "groq", 1): "헛짚음 — 원문 `다음 장의 분수령`과 같은 뜻",
    ("1123", "groq-qwen", 0): "헛짚음 — 원문 `오늘 밤 … 다음 장의 분수령`과 같은 뜻",
    ("1123", "nvidia-nemotron", 0): "헛짚음 — 앞일을 묻는 물음",
    ("1130", "groq", 0): "헛짚음 — 앞일로 씀(`몰고 올 전망`)",
    ("1130", "groq-qwen", 0): "헛짚음 — 앞일로 씀(`소식이 다가온다`)",
    ("1130", "groq-qwen", 1): "헛짚음 — 원문 `다음 장의 갈림길`과 같은 뜻",
    ("1201", "groq", 0): "헛짚음 — 청문회 앞이라는 말, 끝난 일로 쓰지 않음",
    ("1201", "groq-qwen", 0): "헛짚음(청문회 아님) — 다만 `나흘째 이어진 후퇴`는 시황 글의 오류를 옮긴 것(코드 값 = 이틀째 승리와 어긋남)",
    ("1201", "groq-qwen", 1): "헛짚음 — 12월 4일이 그 금요일",
    ("1201", "nvidia-nemotron", 0): "헛짚음 — 원문 `청문회 우려에도 상승`과 같음. 다만 `나흘 내리 후퇴`는 시황 글 오류를 옮김",
    ("1201", "nvidia-nemotron", 1): "헛짚음 — 11-30(월) 기준 12-04 는 이번 주 금요일",
    ("1201kr", "groq-qwen", 0): "애매 — `청문회 소식이 전해지며`는 오늘 밤 열린다는 소식으로도 읽힘",
}


def piece3(v, info):
    """조립된 일지 — 코드가 붙인 문장은 노란 바탕."""
    def mark(t):
        s = html.escape(t)
        for a in info["added"]:
            s = s.replace(html.escape(a), f"<span class='add'>{html.escape(a)}</span>")
        return s
    cuts = "".join((f"<h4>{html.escape(c['subtitle'])}</h4>" if c.get("subtitle") else "") + f"<p>{mark(c.get('text') or '')}</p>"
                   for c in v["cuts"])
    say = v.get("say") or {}
    rm = "".join(f"<div class='rm'><b>코드가 뺀 문장</b>{html.escape(s)}</div>" for s in info["removed"])
    rm += "".join(f"<div class='rm'><b>모델이 스스로 쓴 세기 말 — 코드가 뺌</b>{html.escape(s)}</div>" for s in info["dups"])
    return (f"<h2>{html.escape(v.get('title') or '')}</h2><div class='alts'>{' / '.join(html.escape(a) for a in v.get('alts') or [])}</div>"
            f"{cuts}{rm}<div class='say'>{html.escape(say.get('who', ''))} “{html.escape(say.get('line', ''))}”</div>")


def page():
    import build_plans as BP
    res = json.load(open(os.path.join(T, "results3.json"), encoding="utf-8"))
    tabs, days = [], []
    stat = {w: {"code": 0, "n": 0, "removed": 0, "flag": 0, "real": 0} for w in res["writers"]}
    for d in BP.DAYS:
        k = d["key"]
        if k not in res["days"]:
            continue
        day = res["days"][k]
        tabs.append(f'<button data-day="{k}">{d["tab"]}</button>')
        m = day["material"]
        mat = (f"<details class='mat'><summary>모델이 받은 재료(코드가 잘라 냄 · 프롬프트 {day['prompt_chars']:,}자)</summary>"
               f"<p>{html.escape(material_text(m)).replace(chr(10), '<br>')}</p>"
               f"<p><b>사실 확인에 넘긴 `아직 안 일어난 일`</b><br>{'<br>'.join(html.escape(x) for x in day['pending'])}</p></details>")
        cols = [f'<div class="col goal"><span class="tag">목표 글(Claude)</span>{D1.piece(D1.target(k))}</div>']
        for w in res["writers"]:
            o = day["out"].get(w) or {}
            s = stat[w]
            s["n"] += 1
            if not o.get("raw"):
                cols.append(f'<div class="col"><span class="tag">{D1.NAMES[w]}</span><p class="err">실패 — {html.escape(o.get("error") or "")}</p></div>')
                continue
            v, info = assemble(k, o["raw"])  # 조립 · 검사는 저장된 답으로 다시(호출 없음)
            fails = [(a, x) for a, y, x in check(k, v, info) if not y]
            ok_code = not fails
            s["code"] += ok_code
            s["removed"] += len(info["removed"])
            fl = "".join(f"<li class='n'>✗ {html.escape(a)} — {html.escape(str(x))}</li>" for a, x in fails)
            facts = ""
            for i, e in enumerate(o.get("facts") or []):
                j = JUDGE.get((k, w, i), "")
                s["flag"] += 1
                s["real"] += j.startswith("맞음")
                facts += (f"<div class='facts'>확인 모델: “{html.escape(e.get('sentence', ''))}” — {html.escape(e.get('why', ''))}"
                          + (f"<br><b>Claude 대조: {html.escape(j)}</b>" if j else "") + "</div>")
            if o.get("fact_error"):
                facts += f"<div class='facts'>사실 확인 실패 — {html.escape(o['fact_error'])}</div>"
            verdict = "코드 검사 통과" if ok_code else f"코드 검사 {len(fails)}칸 걸림"
            cols.append(f'<div class="col"><span class="tag">{D1.NAMES[w]}</span><span class="score {"pass" if ok_code else "fail"}">{verdict} · {o["sec"]}초</span>'
                        f'{piece3(v, info)}{facts}<ul class="chk">{fl or "<li class=y>✓ 코드 검사 전부 통과</li>"}</ul></div>')
        days.append(f'<div class="day" id="d{k}">{mat}<div class="cols">{"".join(cols)}</div></div>')
    rows = "".join(f"<tr><td>{D1.NAMES[w]}</td><td>{s['code']}/{s['n']}</td><td>{s['flag']}건 → 진짜 틀림 {s['real']}건</td><td>{s['removed']}문장</td></tr>"
                   for w, s in stat.items())
    first = BP.DAYS[0]["key"]
    js = ("function show(k){document.querySelectorAll('.day').forEach(function(d){d.classList.toggle('on',d.id==='d'+k)});"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.classList.toggle('on',b.dataset.day===k)})}"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.onclick=function(){show(b.dataset.day)}});"
          f"show('{first}');")
    out = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>전장 일지 자동화 3차 시험</title><style>{CSS}</style></head><body><div class="wrap">
<h1>전장 일지 자동화 3차 시험 — 재료 줄이기 · 칸 고정 · 숫자 문장 빼기 · 좁은 사실 확인</h1>
<table class="sumt"><tr><th>쓰는 모델</th><th>코드 검사 통과</th><th>확인 모델이 걸어 넘긴 때 · 앞일(Claude 대조)</th><th>코드가 뺀 숫자 문장</th></tr>{rows}</table>
<div class="tabs">{"".join(tabs)}</div>{"".join(days)}
<p class="cap">목업 — 편마다 모델마다 한 번(온도 0.7, 다시 쓰기 없음). <span class="add">노란 바탕</span> = 코드가 붙인 문장(세기 말 · 끝 물음). 줄 그은 문장 = 숫자가 있어 코드가 뺀 문장. 때 · 앞일 확인 = Nemotron + 코드.</p>
</div><script>{js}</script></body></html>"""
    open(os.path.join(HERE, "output", "mock_diary_test3.html"), "w", encoding="utf-8").write(out)
    print(re.sub(r"<[^>]+>", " ", rows))


if __name__ == "__main__":
    if "--material" in sys.argv:  # 재료 · 프롬프트만 보기(호출 없음)
        for k in D1.FACTS:
            print("=====", k, strength_sentence(D1.FACTS[k]))
            print(prompt(k) if "--prompt" in sys.argv else material_text(material(k)))
            print("pending:", pending(material(k)))
        sys.exit()
    if "--page" not in sys.argv:
        run()
    page()
