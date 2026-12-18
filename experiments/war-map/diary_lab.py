"""전장 일지 시험실 — 프롬프트 · 검사를 고칠 때 지난 편으로 먼저 돌려 본다.

순서 (먼저 가벼운 모델로, 되면 마지막에 운영 모델로):
  1. prep   : 상태 폴더(war-diary-state 받은 것)의 지난 편 재료 → 운영과 같은 프롬프트 파일
              {out}/{model}/{편}/r1.txt
  2. 답 받기 : r{n}.txt 를 모델에 주고 답 JSON 을 a{n}.json 으로 둔다.
              - 가벼운 모델 = 사람이 · 다른 도구가 넣는다(파일만 놓으면 됨)
              - 운영 모델   = gen (llm_chain 의 운영 글쓴이 gemini-lite31, .env 키)
  3. score  : 운영 검사(diary_test8.all_checks) · 운영 내기 판정(diary_daily.assemble_out)으로 채점.
              걸린 편은 운영 one_run 과 같은 꼴로 다음 판 r{n+1}.txt(앞 글 + 걸린 것)를 만든다(최대 3판).
              결과 = {out}/{model}/report.md
  4. replay : 지난 편에 실제로 나간 글(편 기록 raw)을 지금 검사로 다시 채점 — 검사를 고친 뒤 새로 걸리는 편이 있는지.
  5. script : **대본 길**(pick_script + script_write)로 그 편을 다시 짠다 — 코드 조립판 → AI 한 번 → 검사 → 걸리면 조립판.
              AI 없이 조립판만 보려면 --no-ai. 결과 = {out}/script/{key}/result.json · report.md

재료 · 지수 일봉은 {out}/_cache 에 두고 다시 받지 않는다(같은 편 = 같은 프롬프트).
결과물(그날 글)은 공개 저장소에 두지 않는다 — out 은 저장소 밖 폴더로.

  python diary_lab.py prep   --state D:/tmp/wds --out D:/tmp/lab --model haiku [--keys 2026-12-15-am,...]
  python diary_lab.py score  --state D:/tmp/wds --out D:/tmp/lab --model haiku
  python diary_lab.py gen    --state D:/tmp/wds --out D:/tmp/lab --model gemini
  python diary_lab.py replay --state D:/tmp/wds --out D:/tmp/lab
  python diary_lab.py script --state D:/tmp/wds --out D:/tmp/lab [--no-ai] [--keys 2026-12-16-pm]
"""
import argparse
import contextlib
import io
import json
import os
import pickle
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import diary_daily as DD  # noqa: E402

D1, D3, D4, D7, D8 = DD.D1, DD.D3, DD.D4, DD.D7, DD.D8
ROUNDS = DD.MAX_WRITES


def _setup(out):
    DD.OUTDIR = os.path.abspath(os.path.join(out, "_cache"))
    os.makedirs(DD.OUTDIR, exist_ok=True)
    D8.use()
    D7.prompt = D8.prompt
    D4.MAX_WRITES = DD.MAX_WRITES


_ED = {}   # 지금 다시 세우는 편의 기록 — 그때 코드 값 · 카드 후보를 그대로 쓰게
_cards0 = DD.cards_for
WORDS = {"제자리 대치 (보합)": ["대치", "제자리"], "대승 (급등)": ["대승", "승리", "전진"], "승리 (상승)": ["승리", "전진"],
         "크게 진 하루 (급락)": ["크게", "패배", "진 하루", "후퇴"], "크게 진 한 주 (급락)": ["크게", "패배", "후퇴"],
         "패배 (하락)": ["패배", "후퇴"]}   # diary_daily.code_values · week_code_values 와 같은 표


def _cards_then(key, cv, day, mkt, n, usage):
    """카드 후보 · 장면 · 주인공은 그 편 기록 값으로(지금 다시 뽑으면 사용 기록 · 바탕 목록 · 일봉 고침으로 달라짐)."""
    ed = _ED.get(key) or {}
    for k in ("hero", "scene", "strength", "streak", "hill"):
        if k in ed:
            cv[k] = ed[k]
            D1.FACTS[key][k] = ed[k]
    if ed.get("strength") in WORDS:
        cv["words"] = D1.FACTS[key]["words"] = WORDS[ed["strength"]]
    out = _cards0(key, cv, day, mkt, n, usage)
    slots = (ed.get("cands") or {}).get("slots") or []
    if slots and all(x in D4.CARDS for sl in slots for x in sl):   # 12-11 바탕 교체 앞 편은 지금 없는 카드 — 지금 후보로
        D4.CANDS[key] = ed["cands"]
    used = [c.get("card") for c in ed.get("cuts") or []]
    if "card" in GUARD and used and all(x in D4.CARDS for x in used) and key in D4.CANDS:
        D4.CANDS[key] = dict(D4.CANDS[key], slots=[[x] for x in used])
    return out


DD.cards_for = _cards_then

# ── 막는 장치 시험(--guard) — 글쓴이 · 프롬프트는 운영 그대로 두고 둘만 바꾼다 ──────────
#  ① 카드는 코드가 정한다: 칸마다 후보를 한 장만 준다(다시 돌려 보는 편은 그때 나간 카드 — 그림이 같아야 글을 견줄 수 있다)
#  ② 종목 방향: 종목 표에 없는 종목은 변수 본문에서 오름 · 내림을 읽어 `그날의 종목` 줄과 방향 검사에 준다
GUARD = set()   # card = 카드 한 장 고정 · moves = 종목 방향 · loose = 코드 검사가 이미 잡는 금지 줄을 지시문에서 뺌 · trim = 금지 줄 줄이기
_moves0 = DD.D6.stock_moves


def _moves_guard(key):
    out = _moves0(key)
    if "moves" not in GUARD:
        return out
    import script_write as SW
    f = D1.FACTS[key]
    src = open(os.path.join(DD.D6.T, "src", f["src"] + ".txt"), encoding="utf-8").read()
    return SW.moves_in_text(D4.names_in(key), " ".join(SW.var_bodies(src, f["market"])), out)


DD.D6.stock_moves = _moves_guard


def _df(out, mkt):
    p = os.path.join(out, "_cache", f"ohlc_{mkt}.pkl")
    if not os.path.exists(p):
        pickle.dump(DD.ohlc(mkt), open(p, "wb"))
    return pickle.load(open(p, "rb"))


def _keys(state, arg):
    have = sorted(f[:-4] for f in os.listdir(os.path.join(state, "src")) if f.endswith(".txt"))
    return [k for k in have if not arg or k in arg.split(",")]


def _edition(state, key):
    p = os.path.join(state, "editions", f"{key}.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def context(state, out, key):
    """그 편의 운영 전역 값(FACTS · CANDS · LINK)을 다시 세우고 첫 프롬프트를 돌려줌. 앞 편 물음 = 그 편 기록의 link(그때 값)."""
    _setup(out)
    st = DD.load_state(state)
    ed = _edition(state, key)
    mkt = "us" if key.endswith("-am") else "kr"
    lk = ed.get("link") or {}
    st["chain"][mkt] = {"q": lk.get("prev_q"), "topic": lk.get("prev_topic"), "titles": lk.get("prev_titles") or []}
    st["usage"] = [u for u in st["usage"] if u["date"] < key[:10]]   # 그 편 뒤에 쓴 카드는 그때 몰랐던 것
    _ED[key] = ed
    if ed.get("weekly"):
        DD.WEEKLY.add(key)
    text = open(os.path.join(state, "src", f"{key}.txt"), encoding="utf-8").read()
    raw, _ = DD.with_briefing(_df(out, mkt), None, mkt)
    with contextlib.redirect_stdout(io.StringIO()):
        e = DD.one_edition(key, text, DD.derive(raw), st, dry=True)
    if e.get("status") != "dry":
        return None, e.get("status")
    return e["prompt"], None


def checks(key, raw):
    _, _, ch = D4.all_checks(key, raw)
    return [(c, a, x) for c, a, y, x in ch if not y]


def _dir(out, model, key):
    d = os.path.join(out, model, key)
    os.makedirs(d, exist_ok=True)
    return d


# 지시문에서 빼는 줄(첫머리) — 모두 코드 검사가 따로 잡는 것이라 글쓴이에게 미리 금지하지 않아도 틀린 글은 나가지 않는다
LOOSE = ("- 안쪽 카드(", "- 관전 포인트에 있는 일(", "- 재료에 없는 일정(", "- 그날 오르고 내린 까닭은", "- 일정의 때(", "- 연속 일수(",
         "- 날씨 · 밤낮 값 이름(", "- (오르내림 모름) 종목엔", "- 칸 글(text) · subtitle 은", "- 둘째 · 셋째 칸 subtitle 은",
         "   - 날씨 · 밤낮을 글에 쓸 때는", "   - 한 편 안에서 같은 카드")


def loosen(p):
    keep = [l for l in p.split("\n") if not l.startswith(LOOSE)]
    return "\n".join(keep)


# 금지 줄 줄이기(trim) — 같은 문구 반복(카드 줄마다 붙은 캐릭터 금지)은 한 줄로 모으고, 코드 검사 · 코드 처리가 따로 있는 금지 말만 뺀다.
#  (찾을 말, 바꿀 말, 꼭 있어야 하나) — 꼭 있어야 하는 말이 지시문에 없으면 멈춘다(운영 지시문이 바뀐 것).
TRIM_ONE = "   - 칸 글에는 그 칸 카드의 `그림 속 캐릭터` 이름만 쓴다(다른 캐릭터 이름은 쓰지 않는다)."
TRIM = (("(다른 캐릭터 이름은 이 칸에 쓰지 않는다)", "", True),
        (" — `십이월`처럼 한글로 풀어 쓰지 않는다). 그 밖의 숫자는 쓰지 않는다(고지 숫자만 예외). 숫자가 든 문장은 코드가 지운다.",
         "). 그 밖의 숫자가 든 문장은 코드가 지운다(고지 숫자만 예외).", True),
        (" 를 붙인다 — 몇째 승리 · 패배는 네가 쓰지 않는다.", " 를 붙인다.", True),
        ("11. 앞 편과 잇지 않는다. 앞 편 · 어제 물음 이야기를 꺼내지 않는다.\n", "", False),   # 앞 편 물음을 받는 날에는 이 줄이 없다
        ("제목: 지수 이름(코스피 · 코스닥 · 나스닥 · S&P · 다우)을 넣지 않는다. 메타포로", "제목: 메타포로", True),
        ("글자 그대로 넣는다. 다른 말로 풀거나 줄이지 않는다(topic", "글자 그대로 넣는다(topic", True),
        ("- 연속 일수(이틀째 · 닷새 연속 …)는 쓰지 않는다. 코드가 cut1 끝에 붙인다.\n", "", True),
        ("`~다` 로 맺는다. `~습니다 · ~합니다` 를 섞지 않는다(한마디는", "`~다` 로 맺는다(한마디는", True))
TRIM_LINE = "- 주인공이 나오는 문장에는 숫자와 승리 · 패배 말을 넣지 않는다("   # 이 말로 시작하는 줄을 통째로
TRIM_AFTER = "   - 칸마다 카드는 그 칸 후보("                                    # 모은 한 줄을 이 줄 바로 아래에


def trim(p):
    for a, b, must in TRIM:
        if must and a not in p:
            raise SystemExit(f"trim: 지시문에 없는 말 — {a[:30]}")
        p = p.replace(a, b)
    out, hit = [], [0, 0]
    for l in p.split("\n"):
        if l.startswith(TRIM_LINE):
            hit[0] += 1
            continue
        out.append(l)
        if l.startswith(TRIM_AFTER):
            hit[1] += 1
            out.append(TRIM_ONE)
    if hit != [1, 1]:
        raise SystemExit(f"trim: 줄 자리 못 찾음 {hit}")
    return "\n".join(out)


def guarded(p):
    """시험 장치가 지시문에 하는 일 — 첫 판과 다시 쓰기 판이 같은 지시문을 받게 한 곳에서."""
    if "loose" in GUARD:
        p = loosen(p)
    if "trim" in GUARD:
        p = trim(p)
    return p


def prep(a):
    for key in _keys(a.state, a.keys):
        p, why = context(a.state, a.out, key)
        if p is None:
            print(f"{key} 건너뜀 — {why}")
            continue
        p = guarded(p)
        open(os.path.join(_dir(a.out, a.model, key), "r1.txt"), "w", encoding="utf-8").write(p)
        print(f"{key} r1.txt {len(p)}자")


def _answers(d):
    out = []
    n = 1
    while os.path.exists(os.path.join(d, f"a{n}.json")):
        try:
            out.append(json.load(open(os.path.join(d, f"a{n}.json"), encoding="utf-8")))
        except ValueError as e:
            out.append({"_bad_json": str(e)})
        n += 1
    return out


def score_key(a, key):
    """운영 one_run 과 같은 길: 판마다 앞 글에 걸린 칸만 바꿔 넣고(merge) 다시 검사."""
    d = os.path.join(a.out, a.model, key)
    base, why = context(a.state, a.out, key)
    if base is None:
        return None
    base = guarded(base)
    ans = _answers(d)
    if not ans:
        return {"key": key, "rounds": 0, "status": "답 없음", "log": []}
    raw, scope, log = None, [], []
    for n, new in enumerate(ans, 1):
        if "_bad_json" in new:
            log.append({"round": n, "fails": [[0, "JSON 깨짐", new["_bad_json"][:80]]]})
            continue
        raw = D4.merge(raw, new, scope) if raw is not None else new
        fails = checks(key, raw)
        log.append({"round": n, "fails": [[c, x1, str(x2)] for c, x1, x2 in fails]})
        if not fails:
            break
        scope = sorted({c for c, _, _ in fails if c}) if all(c for c, _, _ in fails) else []
        if n == len(ans) and n < ROUNDS:   # 다음 판 프롬프트
            sc = (f"걸린 칸({', '.join(f'cut{c}' for c in scope)})만 고치고," if scope else "걸린 것만 고치고 나머지 좋은 부분은 살려,")
            issues = "\n".join(D4.issue_line(key, c, x1, x2) for c, x1, x2 in fails)
            nxt = base + D4.FIX.format(prev=json.dumps({k: x for k, x in raw.items() if not k.startswith("_")}, ensure_ascii=False),
                                       scope=sc, issues=issues)
            open(os.path.join(d, f"r{n + 1}.txt"), "w", encoding="utf-8").write(nxt)
    if raw is None:
        return {"key": key, "rounds": len(ans), "status": "답 없음", "log": log}
    fails = checks(key, raw)
    done = not fails or len(ans) >= ROUNDS
    trimmed = []
    if done:
        raw, fails, trimmed = DD.trim_fix(key, raw, fails)
        raw, fails, sd = DD.drop_say(key, raw, fails)
    else:
        sd = False
    status, v, info, drop = DD.assemble_out(key, raw, fails)
    info = dict(info, say_dropped=sd)
    return {"key": key, "rounds": len(ans), "status": status if done else f"{len(ans) + 1}판 대기",
            "dropped": drop, "trimmed": trimmed, "say_dropped": bool(info.get("say_dropped")), "q_dropped": bool(info.get("q_dropped")),
            "log": log, "title": v.get("title"), "v": v}


def score(a):
    rows = []
    for key in sorted(os.listdir(os.path.join(a.out, a.model))):
        if key.startswith("_") or not os.path.isdir(os.path.join(a.out, a.model, key)):
            continue
        r = score_key(a, key)
        if r:
            rows.append(r)
    lines = [f"# 전장 일지 시험 — {a.model}", "", "| 편 | 판 | 결과 | 판마다 걸린 것 |", "|---|---|---|---|"]
    for r in rows:
        tag = r["status"] + (" · 한마디 뺌" if r.get("say_dropped") else "") + (" · 물음 뺌" if r.get("q_dropped") else "") + (f" · 문장 {len(r['trimmed'])} 뺌" if r.get("trimmed") else "") \
            + (f" · 칸 {r['dropped']} 뺌" if r.get("dropped") else "")
        fl = " / ".join(f"{x['round']}판: " + ("; ".join(f"{'cut' + str(c) if c else '편'} {n} ({v[:40]})" for c, n, v in x["fails"]) or "없음")
                        for x in r["log"])
        lines.append(f"| {r['key']} | {r['rounds']} | {tag} | {fl} |")
    cnt = {}
    for r in rows:
        k = r["status"].split(" ")[0] if "대기" not in r["status"] else "대기"
        cnt[k] = cnt.get(k, 0) + 1
    first = sum(1 for r in rows if r["log"] and not r["log"][0]["fails"])
    lines += ["", f"합계 {len(rows)}편 · " + " · ".join(f"{k} {v}" for k, v in sorted(cnt.items())) + f" · 첫 판 통과 {first}"]
    rep = os.path.join(a.out, a.model, "report.md")
    open(rep, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    json.dump(rows, open(os.path.join(a.out, a.model, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n".join(lines[-1:]))
    print(rep)


def gen(a):
    """운영 글쓴이(첫 단계만)로 r{n}.txt 중 답이 없는 마지막 판에 답한다 — score 와 번갈아 돌린다."""
    for line in open(os.path.join(DD.ROOT, ".env"), encoding="utf-8-sig"):   # 첫 줄 BOM 이 키 이름에 붙지 않게
        k, _, v = line.strip().partition("=")
        if k.strip().endswith("_API_KEY") and v.strip():
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    pool = DD.pool()
    root = os.path.join(a.out, a.model)
    for key in sorted(os.listdir(root)):
        d = os.path.join(root, key)
        if key.startswith("_") or not os.path.isdir(d) or (a.keys and key not in a.keys.split(",")):
            continue
        n = len(_answers(d)) + 1
        rp = os.path.join(d, f"r{n}.txt")
        if not os.path.exists(rp):
            continue
        try:
            new = pool.generate_json(open(rp, encoding="utf-8").read(), temperature=0.7, steps=[DD.WRITERS[0]], quiet=True)
        except Exception as e:  # noqa: BLE001
            print(f"{key} r{n} 실패 — {type(e).__name__}")
            continue
        used = (pool.models or [""])[-1]
        if a.model == "gemini" and "gemini" not in used:   # 예비(Nemotron)로 떨어진 답은 Gemini 시험에 섞지 않음
            print(f"{key} r{n} 예비 모델 답({used}) — 버림")
            continue
        json.dump(dict(new, _model=used), open(os.path.join(d, f"a{n}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{key} a{n}.json ({used})")


def replay(a):
    """지난 편 기록의 raw(그때 낸 · 막힌 글)를 지금 검사로 다시 — 그때 걸림과 다른 편만 보임."""
    diff = 0
    for key in _keys(a.state, a.keys):
        ed = _edition(a.state, key)
        if not isinstance(ed.get("raw"), dict):
            continue
        if context(a.state, a.out, key)[0] is None:
            continue
        slots = (ed.get("cands") or {}).get("slots") or []
        if slots and not all(x in D4.CARDS for sl in slots for x in sl):
            print(f"{key} 건너뜀 — 12-11 바탕 교체 앞 카드라 카드 검사를 그때와 같게 못 함")
            continue
        now = checks(key, ed["raw"])
        old = {(c, n) for c, n, _ in ed.get("fails") or []}
        new = {(c, n) for c, n, _ in now}
        st, _, _, _ = DD.assemble_out(key, ed["raw"], now)
        mark = "같음" if old == new else "다름"
        diff += old != new
        print(f"{key} 그때 {ed.get('status')} → 지금 {st} · {mark}")
        for c, n, x in now:
            if (c, n) not in old:
                print(f"   + 새로 걸림 {'cut' + str(c) if c else '편'} {n}: {str(x)[:80]}")
        for c, n in old - new:
            print(f"   - 이제 통과 {'cut' + str(c) if c else '편'} {n}")
    print(f"다른 편 {diff}")


# ── 대본 길(설계 ㉣) ────────────────────────────────────

def script_one(a, key, pool=None, usage=None, quiet=False):
    """그 편 재료 · 코드 값으로 대본 길을 다시 돌린다 → 결과 dict(조립판 · AI 답 · 걸린 것 · 글).

    usage = 앞 편까지의 카드 사용 기록. 편을 이어 돌릴 때는 **새 길이 고른 카드**를 쌓아 넘긴다
    (운영과 같은 길 — 그래야 카드 · 갈래 · 칸 틀 · 한마디 돌려쓰기가 지난 편을 피한다).
    """
    import pick_script as PS2
    import script_write as SW
    p, why = context(a.state, a.out, key)   # D1.FACTS · D4.CANDS 를 그 편 값으로 세움(프롬프트는 안 씀)
    if p is None:
        return {"key": key, "status": why}
    ed = _edition(a.state, key)
    st = DD.load_state(a.state)
    mkt = ed.get("market") or ("us" if key.endswith("-am") else "kr")
    day = ed.get("session") or key[:10]
    if usage is None:
        usage = [u for u in st["usage"] if u["date"] < key[:10]]
    values = {k: ed.get(k) for k in ("strength", "streak", "hill", "scene")}
    n = len((ed.get("cands") or {}).get("slots") or [[], []])

    mat = DD.D3.material(key)
    names = D4.names_in(key)
    src = open(os.path.join(a.state, "src", f"{key}.txt"), encoding="utf-8").read()
    bodies = SW.var_bodies(src, mkt)          # 변수 본문 — 제목만으로는 사실이 모자란다
    full = DD.D3.material_text(mat) + ("\n변수 본문: " + " ".join(bodies) if bodies else "")
    moves = SW.moves_in_text(names, full, DD.D6.stock_moves(key))
    mat_text = full + "\n" + SW.names_line(names, moves)
    down = ed.get("group") in DD.DOWN_GROUPS
    known = SW.stocks_for(names, moves, down)   # 그날 방향을 아는 종목만 글에 쓴다 — 없으면 종목 없는 틀로
    have = {"원인": bool(mat["vars"]), "소식": len(mat["vars"]) > 1, "다음": bool(mat["watch"]),
            "종목들": bool(known), "종목": bool(known)}
    asm = PS2.match(ed["scene"], day, mkt, n=n, usage=usage, values=values, have=have)
    picked = SW.fill_code(asm, names, moves, down)
    SW.enrich(asm, facts=bool(mat["vars"]))

    date_word = DD.D1.FACTS[key]["date"]
    prev_titles = (ed.get("link") or {}).get("prev_titles") or []
    prompt = SW.build(asm, mat_text, date_word, prev_titles)
    d = _dir(a.out, "script", key)
    if quiet:   # 고른 편이 아니면 카드 · 틀 돌려쓰기를 잇기 위해 조립만 하고 파일은 건드리지 않는다
        return {"key": key, "status": "건너뜀", "assembly": asm}
    open(os.path.join(d, "r1.txt"), "w", encoding="utf-8").write(prompt)
    row = {"key": key, "market": mkt, "scene": ed["scene"], "group": ed.get("group"), "strength": ed.get("strength"),
           "streak": ed.get("streak"), "hill": ed.get("hill"), "stocks": picked, "have": have,
           "assembly": asm, "prompt_chars": len(prompt), "material": mat, "old": _old_edition(ed)}
    if pool is None and not getattr(a, "reuse", False):
        row["status"] = "조립판"
        json.dump(row, open(os.path.join(d, "result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return row

    kept = os.path.join(d, "a1.json")
    if getattr(a, "reuse", False):   # 이미 받아 둔 답으로 검사만 다시 — AI 를 부르지 않는다
        if not os.path.exists(kept):
            row["status"] = "답 없음(안 부름)"
            json.dump(row, open(os.path.join(d, "result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            return row
        ans = json.load(open(kept, encoding="utf-8"))
        used = ans.pop("_model", "")
    else:
        try:
            ans = pool.generate_json(prompt, temperature=0.7, steps=[DD.WRITERS[0]], quiet=True)
        except Exception as e:  # noqa: BLE001
            ans = None
            row["error"] = f"{type(e).__name__}"
        used = (pool.models or [""])[-1] if ans else ""
    if ans is not None:
        json.dump(dict(ans, _model=used), open(os.path.join(d, "a1.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        fails = SW.checks(asm, ans, mat, mat_text, prev_titles, names, moves, down)
        row.update(model=used, answer=ans, fails=[[c, nm, x] for c, nm, x in fails])
        if SW.hard(fails):
            row.update(status="조립판으로", new=SW.code_only(asm, mat, names, moves, down))
        else:
            soft = SW.soft_checks(asm, ans, mat_text, names, moves, DD.D1.unit_names())
            row.update(status="ok", new=SW.assemble(asm, ans, soft, SW.code_words(mat, names, moves, down), fails))
    else:
        row.update(status="AI 실패", fails=[], new=SW.code_only(asm, mat, names, moves, down))
    json.dump(row, open(os.path.join(d, "result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return row


def _old_edition(ed):
    """지금 나간 글 — 대조용(글 · 제목 · 한마디 · 카드)."""
    return {"title": ed.get("title"), "cuts": ed.get("cuts") or [], "say": ed.get("say"),
            "question": ed.get("question"), "status": ed.get("status"), "models": ed.get("models"),
            "writes": ed.get("writes"), "fails": ed.get("fails") or []}


def script(a):
    pool = None
    if not a.no_ai and not a.reuse:
        for line in open(os.path.join(DD.ROOT, ".env"), encoding="utf-8-sig"):
            k, _, v = line.strip().partition("=")
            if k.strip().endswith("_API_KEY") and v.strip():
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
        pool = DD.pool()
    import pick_script as PS2
    all_keys = _keys(a.state, "")      # 카드 · 틀 · 한마디 돌려쓰기가 이어지려면 늘 첫 편부터 조립한다
    want = set(_keys(a.state, a.keys))
    st = DD.load_state(a.state)
    usage = [u for u in st["usage"] if u["date"] < all_keys[0][:10]] if all_keys else []
    rows = []
    for key in all_keys:
        pick = key in want
        r = script_one(a, key, pool if pick else None, usage, quiet=not pick)
        if pick:
            rows.append(r)
        if r.get("assembly"):
            usage += PS2.usage_rows(r["assembly"])
        if not pick:
            continue
        print(f"{key} {r.get('status')}" + (f" · 걸림 {len(r.get('fails') or [])}" if r.get("fails") else "")
              + (f" · {r['model']}" if r.get("model") else ""), flush=True)
    root = os.path.join(a.out, "script")
    json.dump(rows, open(os.path.join(root, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    lines = ["# 전장 일지 — 대본 길로 다시 돌린 지난 편", "", "| 편 | 장면 · 묶음 | 결과 | 걸린 것 |", "|---|---|---|---|"]
    for r in rows:
        fl = " · ".join(f"{'cut' + str(c) if c else '편'} {n}" for c, n, _ in (r.get("fails") or [])) or "없음"
        lines.append(f"| {r['key']} | {r.get('scene')} {r.get('group')} | {r.get('status')} | {fl} |")
    ok = sum(1 for r in rows if r.get("status") == "ok")
    lines += ["", f"합계 {len(rows)}편 · 검사 통과 {ok} · 조립판으로 {sum(1 for r in rows if r.get('status') == '조립판으로')}"]
    open(os.path.join(root, "report.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines[-1:]))
    print(os.path.join(root, "report.md"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prep", "score", "gen", "replay", "script"])
    ap.add_argument("--no-ai", action="store_true", help="script — AI 를 부르지 않고 코드 조립판까지만")
    ap.add_argument("--reuse", action="store_true", help="script — 이미 받아 둔 a1.json 으로 검사만 다시(AI 호출 0)")
    ap.add_argument("--state", required=True, help="war-diary-state 가지를 받은 폴더(src · editions · state.json)")
    ap.add_argument("--out", required=True, help="시험 결과 폴더 — 저장소 밖")
    ap.add_argument("--model", default="haiku", help="답을 낸 모델 이름표(폴더 이름)")
    ap.add_argument("--keys", default="", help="쉼표로 편 이름 — 비우면 전부")
    ap.add_argument("--guard", default="", help="시험 장치(쉼표로) — card(카드 한 장 고정) · moves(종목 방향을 변수 본문에서 읽음) · loose(코드 검사가 잡는 금지 줄을 지시문에서 뺌) · trim(반복되는 금지 말은 한 줄로 · 코드가 따로 처리하는 금지 말을 뺌)")
    a = ap.parse_args()
    a.state, a.out = os.path.abspath(a.state), os.path.abspath(a.out)
    global GUARD
    GUARD = set(filter(None, a.guard.split(",")))
    {"prep": prep, "score": score, "gen": gen, "replay": replay, "script": script}[a.cmd](a)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
