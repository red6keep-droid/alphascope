"""전장 일지 자동화 8차 시험 — 운영 글쓴이 고르기(기획 2-8절). 7차 짜임 · 검사 그대로, 글쓴이만 바꿈.

    python experiments/war-map/diary_test8.py --writer gemma-31b       # 호출 → diary-test/results8_gemma-31b.json
    python experiments/war-map/diary_test8.py --writer gemini-lite31   # 호출 → diary-test/results8_gemini-lite31.json
    python experiments/war-map/diary_test8.py --page                   # 둘 + 7차 Nemotron 을 한 목업으로(호출 없음)

Nemotron(NVIDIA 무료 길)은 운영 첫 자리 금지(10-26 사용자 결정 · 약관 개발 · 시험 전용) → 하루 몫이 거의 빈 둘을 견줌:
  Gemma 4 31B(하루 14,400 · 분당 토큰 1만 6천, 생각 단계 최소 필수) · Gemini 3.1 Flash Lite(하루 500).
Gemini 키는 GitHub 시크릿에만 있어 워크플로 `war-diary-test.yml`(손 실행)에서 돈다. Groq · Gemini flash · NVIDIA 0.
7차에서 남은 것 둘:
  ① 걸린 칸만 다시 쓰면 한마디가 옛 칸을 가리킴(7차 미국 12.02 — 칸은 시장 산책, 한마디 `이 인형, 내 방에 둘 거다`)
     → 칸을 다시 쓰면 한마디도 새 글에서 가져오고, 다시 쓰기 지시에 한마디도 맞추라고 적음
  ② 둘째 칸 작은 제목이 장면과 어긋남(쇼핑 · 길거리 음식에 `승전 회식을 열었다`) → 지시 + 검사(회식 · 잔치 말은 먹고 마시는 카드만)
  ③ (8차 첫 회 뒤) Gemini 3.1 lite 가 분석이 편에서 `~습니다` 를 섞음(2 / 20) → 지시 + 검사(칸 글 · 작은 제목만, 한마디 뺌)
비교: 7차 Nemotron 결과(results7.json)도 같은 검사로 다시 재서 한 표에.
"""
import argparse
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import diary_test as D1  # noqa: E402
import diary_test4 as D4  # noqa: E402
import diary_test7 as D7  # noqa: E402

T = D1.T
D1.NAMES.update({"gemma-31b": "Gemma 4 31B", "gemini-lite31": "Gemini 3.1 Flash Lite"})

# ── CI: .env 없음 · units.json 없음 ────────────────────────
_load_keys = D1.load_keys


def load_keys():
    if os.path.exists(os.path.join(D1.ROOT, ".env")):
        _load_keys()


NAMES_FILE = os.path.join(T, "unit_names.json")   # data/store/war-map/units.json 의 종목 이름만(공개 회사 이름 853개) — CI 에 units.json 이 없어서
_unit_names = D1.unit_names


def unit_names():
    if os.path.exists(os.path.join(D1.ROOT, "data", "store", "war-map", "units.json")):
        return _unit_names()
    return set(json.load(open(NAMES_FILE, encoding="utf-8"))) | {"엔비디아", "알파벳", "애플", "마이크론", "브로드컴", "테슬라", "삼성생명", "한화오션", "SK스퀘어"}


D1.load_keys = load_keys
D1.unit_names = unit_names

# ── ① 다시 쓸 때 한마디도 ──────────────────────────────
_merge = D4.merge


def merge(old, new, cuts):
    out = _merge(old, new, cuts)
    if cuts and isinstance(new.get("say"), dict) and (new["say"].get("line") or "").strip():
        out["say"] = new["say"]
    return out


D4.merge = merge
D4.FIX = D4.FIX + "\n- 칸을 고쳤으면 say(한마디)도 고친 칸의 장면 · 행동에 맞춰 다시 쓴다(옛 칸의 소품 · 장소를 말하지 않는다)."

# ── ② 작은 제목 = 장면 ─────────────────────────────────
PARTY = r"회식|잔치|잔칫|만찬|건배|파티|연회"
EAT = r"잔칫상|잔치|케이크|치킨|음료|식탁|만찬|술|잔을|건배|회식|먹|떡볶이|어묵|마시멜로|굽"
SUB_RULE = "- 회사 · 기관 이름은 재료에 쓰인 그대로 쓴다(재료의 `오픈AI` 를 `오픈에이아이` 로 바꾸지 않는다).\n" \
    "- 주인공이 나오는 문장에는 숫자와 승리 · 패배 말을 넣지 않는다(그런 문장은 코드가 통째로 지워 주인공이 사라진다). 숫자 · 고지는 다른 문장에 쓴다.\n" \
    "- 칸 글(text) · subtitle 은 `~다` 로 맺는다. `~습니다 · ~합니다` 를 섞지 않는다(한마디는 캐릭터 말투 그대로).\n" \
    "- 둘째 · 셋째 칸 subtitle 은 그 칸 카드의 장소 · 행동에 맞는 말로 짓는다. 먹고 마시는 카드가 아니면 회식 · 잔치 · 만찬이라 하지 않는다(쇼핑 · 산책 · 스키 = 그 일 그대로).\n"

_prompt7 = D7.prompt


OPT = re.compile(r"^     · ([A-Z]\d\d): (날씨 = .*)\n", re.M)   # 5차 prompt 가 모든 칸 카드를 한 줄로 늘어놓은 날씨 · 밤낮 조건
SLOT_RULE = "   - 칸마다 카드는 그 칸 후보(cut1 은 `cut1 후보`, cut2 는 `cut2 후보` …)에서만 고른다. 다른 칸 후보에 적힌 카드는 그 칸에 쓰지 않는다. 날씨 · 밤낮 조건은 카드 줄 끝에 있다.\n"


def slot_options(p):
    """카드마다의 날씨 · 밤낮 조건을 칸별 후보 줄 끝으로 옮긴다 — 위에 한 줄로 섞여 있으면 첫 칸 후보를 둘째 칸에 고른다."""
    opts = dict(OPT.findall(p))
    if not opts:
        return p
    p = OPT.sub("", p)
    def who(cid):   # 그림 속 캐릭터 — 첫 칸 주인공만 알려 주면 다른 칸에 그림에 없는 캐릭터를 쓴다
        h = D4.CARD_HERO.get(cid[:1])
        return f" / 그림 속 캐릭터 = {h}(다른 캐릭터 이름은 이 칸에 쓰지 않는다)" if h else ""
    p = re.sub(r"^(     · ([A-Z]\d\d) — 장소: .*)$", lambda m: m.group(1) + who(m.group(2)) + (f" / {opts[m.group(2)]}" if m.group(2) in opts else ""), p, flags=re.M)
    return re.sub(r"^   cut1 후보", lambda m: SLOT_RULE + m.group(0), p, count=1, flags=re.M)


def prompt(key, record):
    p = slot_options(_prompt7(key, record))
    marker = "본보기(다른 날 글"
    return p.replace(marker, SUB_RULE + marker, 1)


def sub_checks(key, raw):
    out = []
    for n in range(2, D1.FACTS[key]["cuts"] + 1):
        c = raw.get(f"cut{n}")
        if not isinstance(c, dict):
            continue
        sub = c.get("subtitle") or ""
        cid = (c.get("card") or "")[:3].upper()
        if cid in D7.CARDS and re.search(PARTY, sub):
            _, place, act, *_ = D7.CARDS[cid]
            if not re.search(EAT, place + " " + act):
                out.append((n, "작은 제목이 장면과 맞음", False, f"{sub} — 카드 {place} · {act}"))
                continue
        out.append((n, "작은 제목이 장면과 맞음", True, sub or "없음"))
    polite = [f"{n}칸" for n in range(1, D1.FACTS[key]["cuts"] + 1)
              if isinstance(raw.get(f"cut{n}"), dict) and re.search(r"[습합]니다|니다[.!]?$", (raw[f"cut{n}"].get("text") or "") + " " + (raw[f"cut{n}"].get("subtitle") or ""))]
    out.append((0, "칸 글 문체 = ~다(습니다 섞지 않음)", not polite, ", ".join(polite) or "없음"))
    return out


_all7 = D7.all_checks


def all_checks(key, raw):
    v, info, r = _all7(key, raw)
    return v, info, r + sub_checks(key, raw)


def use():
    D7.use()
    D7.all_checks = all_checks   # page() 가 부르는 이름
    D4.all_checks = all_checks
    D7.D5.all_checks = all_checks


# ── 글쓴이 ─────────────────────────────────────────────
GAP = {"gemma-31b": 60, "gemini-lite31": 5}   # Gemma 분당 토큰 1만 6천 · 호출 하나 약 7 ~ 8천 → 60초. Gemini 길엔 llm_chain 간격 설정이 없음
_last = {}


def add_steps(LC):
    """Gemma 4 31B 단계 — 공용 llm_chain 은 건드리지 않고 이 시험에서만(26B 와 같은 설정, 모델 이름만)."""
    if "gemma-31b" not in LC.STEPS:
        LC.STEPS["gemma-31b"] = dict(LC.STEPS["gemma-26b"], model=os.environ.get("GEMMA31_MODEL", "gemma-4-31b-it"))


class Paced:
    """pool.generate_json 앞에 글쓴이별 최소 간격."""

    def __init__(self, pool):
        self.pool = pool

    def generate_json(self, p, steps=None, **kw):
        w = (steps or [""])[0]
        wait = _last.get(w, 0) + GAP.get(w, 0) - time.time()
        if wait > 0:
            time.sleep(wait)
        try:
            return self.pool.generate_json(p, steps=steps, **kw)
        finally:
            _last[w] = time.time()


def run(writer, runs=2):
    D1.load_keys()
    import llm_chain as LC
    add_steps(LC)
    LC.CHAINS["diary-test8"] = [writer]
    pool = Paced(LC.LLMPool("diary-test8", label="diary-test8", quiet=True))
    use()
    D7.prompt = prompt
    path = os.path.join(T, f"results8_{writer}.json")
    res = {"writers": [writer], "runs": runs, "days": {}, "model": LC.STEPS[writer]["model"]}
    for r in range(runs):
        record, prev, ptitles = {}, {"us": (None, None), "kr": (None, None)}, {"us": [], "kr": []}
        for i, key in enumerate(D7.ORDER):
            f = D1.FACTS[key]
            pq, pt = prev[f["market"]]
            D7.LINK[key] = {"prev_q": pq, "prev_topic": pt, "tok": D7.link_token(key, pt) if pt else None,
                            "prev_titles": list(ptitles[f["market"]])}
            f["prev"] = pq
            D4.CANDS[key] = D7.D5.candidates(key, record)
            D7._REC.clear()
            D7._REC.update(record)
            p = prompt(key, record)
            orig = D4.prompt
            D4.prompt = lambda k, _p=p: _p
            try:
                out = D4.one_run(pool, key, writer)
            finally:
                D4.prompt = orig
            out["cands"] = D4.CANDS[key]
            out["record_before"] = dict(record)
            out["link"] = dict(D7.LINK[key])
            last = next((t for t in reversed(out["tries"]) if t.get("raw")), None)
            for n in range(1, D7.D5.DAYS[key][1] + 1):
                rc = (last or {}).get("raw", {}).get(f"cut{n}") if last else None
                if isinstance(rc, dict) and (rc.get("card") or "")[:3].upper() in D7.CARDS:
                    record[rc["card"][:3].upper()] = {"i": i * 10 + n, "w": rc.get("weather"), "t": rc.get("time"), "day": key}
            q, tp = D7.final(out, key)
            prev[f["market"]] = (q, tp) if (q and out["pass"]) else (None, None)
            if last and (last["raw"].get("title") or "").strip():
                ptitles[f["market"]].append(last["raw"]["title"].strip())
            print(f"    {r + 1}번째 사슬 {key} → {'통과' if out['pass'] else '걸림'} · 쓰기 {out['writes']} · 이음 {D7.LINK[key]['tok'] or '없음'}", flush=True)
            res["days"].setdefault(key, {"names": D4.names_in(key), "out": {}})["out"].setdefault(writer, []).append(out)
            json.dump(res, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(LC.usage_line())


def page():
    """7차 Nemotron + 8차 두 글쓴이를 한 파일로 모아 7차 목업 꼴로(검사는 8차 검사로 다시 잼)."""
    merged = {"writers": [], "runs": 2, "days": {}}
    for src, w in [("results7.json", "nvidia-nemotron"), ("results8_gemma-31b.json", "gemma-31b"), ("results8_gemini-lite31.json", "gemini-lite31")]:
        p = os.path.join(T, src)
        if not os.path.exists(p):
            continue
        res = json.load(open(p, encoding="utf-8"))
        merged["writers"].append(w)
        for k, d in res["days"].items():
            merged["days"].setdefault(k, {"names": d["names"], "out": {}})["out"][w] = d["out"].get(w) or []
    json.dump(merged, open(os.path.join(T, "results8.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    use()
    D7.prompt = prompt
    D7.page("results8.json", "mock_diary_test8.html", "전장 일지 자동화 8차 시험",
            "전장 일지 자동화 8차 시험 — 운영 글쓴이 고르기(7차 Nemotron 과 같은 검사로 견줌)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--writer", choices=["gemma-31b", "gemini-lite31"])
    ap.add_argument("--page", action="store_true")
    ap.add_argument("--runs", type=int, default=2)
    a = ap.parse_args()
    if a.writer:
        run(a.writer, a.runs)
    if a.page or not a.writer:
        page()
