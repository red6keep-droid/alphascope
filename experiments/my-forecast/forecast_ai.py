"""가상 투자자 전망 — AI 판단 부르기와 서버에 올리기 (forecast_run 갈래 2 의 judge · post, 기획 4-1a절).

    judge_forecast(f)   전망 후보(forecast_run.forecast(both=True) + mats) → {ok, dir, conf, conf_ai, support, against, note, title, text, pieces, model, tries, why}
                        text = 칸을 이어 붙인 글(서버에 올림) · pieces = AI 가 쓴 칸(open · good · view · other · weigh — 화면 조각 forecast_parts.build 의 재료)
    poster()   서버에 올리는 함수(전망 줄 → 전망 번호) — BOARD_ADMIN_KEY 가 있어야 한다

AI 1회 + 검사(forecast_judge.check)에 걸리면 까닭을 붙여 1회 더. 두 번 다 걸리거나 AI 가 실패하면 ok = False — 그 전망은 싣지 않고 기록에만 남는다.
모델 사슬 = 댓글과 같은 json-lite(FC_CHAIN 으로 바꿈). 글은 지시문의 재료 밖 사실 · 수치를 쓰지 못한다(검사).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [HERE, EXP]
import forecast_judge as J  # noqa: E402
import forecast_parts as P  # noqa: E402

CHAIN = os.environ.get("FC_CHAIN", "json-lite")
PROMPT_V = 8        # 지시문(forecast_judge_prompt.txt)이 바뀌면 올린다 — 전망 줄에 적힌다
WAY = {"상승": "up", "하락": "down"}
_PEOPLE = {}


def person(rid):
    if not _PEOPLE:
        with open(os.path.join(EXP, "comments", "personas.json"), encoding="utf-8") as fp:
            _PEOPLE.update({p["id"]: p for p in json.load(fp)["people"]})
    return _PEOPLE.get(rid) or {}


def _md(d):
    return f"{int(d[5:7])}월 {int(d[8:])}일"


def judge_input(f):
    """전망 후보 → 지시문에 채울 값(forecast_judge.prompt · check 가 읽는 꼴)."""
    p = person(f["id"])
    now = " / ".join(f.get("now") or []) or "(값 없음)"
    if f.get("trig") == "check":
        trigger = f"{_md(f['day'])}은 제가 한 달에 한 번 정해 둔 점검일. 점검하는 조건: {f['cond']}. 그날 값: {now}"
    else:
        trigger = f"제가 쓰는 투자법 `{f['way']}`의 조건이 {_md(f['day'])}에 새로 맞음. 조건: {f['cond']}. 그날 값: {now}"
    return {"no": f["no"], "who": f["name"], "tone": p.get("tone"), "invest": p.get("invest"), "nm": f["nm"], "price": f["price"], "day": f["day"], "trigger": trigger,
            "view": f"{f['why']} — 이 조건은 {f['sig']} 쪽 신호", "items": f["mats"]["items"], "rec": f["recs"]}


SWAP = ((r"올랐", "상승했"), (r"내렸", "하락했"), (r"팔았", "매도했"), (r"(?<![가-힣])샀", "매수했"), (r"확실", "뚜렷"), (r"(?:앞으로|향후)\s?\d+\s?거래일\s?(?:동안|간|안에|내에)?\s*", ""))      # 뜻이 같은 낱말 꼴만 — 판단은 바뀌지 않는다


def mend_words(got, nm=""):
    """글의 `앞으로 20거래일 동안`(기간은 글 위에 따로 보인다)을 떼고, `확실`을 `뚜렷`으로 · `대상 자신`을 대상 이름으로, `올랐 · 내렸 · 팔았 · 샀`을 `상승했 · 하락했 · 매도했 · 매수했`으로 바꾼다 → 바꿨으면 True. 낱말 꼴만 고치는 것이라 AI 의 방향 · 이유는 그대로다(다시 쓰기 1번을 이 낱말에 쓰지 않게)."""
    import re
    done = False

    def fix(t):
        nonlocal done
        for a, b in SWAP + (((r"대상 (?=자신)", nm + " "),) if nm else ()):      # 지시문 말 `대상 자신` → 대상 이름
            t, n = re.subn(a, b, t)
            done = done or n > 0
        return t
    for k in ("title", "open", "view", "weigh"):
        if isinstance(got.get(k), str):
            got[k] = fix(got[k])
    for k in ("good", "other"):
        for x in got.get(k) or []:
            if isinstance(x, dict) and isinstance(x.get("t"), str):
                x["t"] = fix(x["t"])
    return done


def ask(fj, generate):
    """generate(지시문) → AI 답(dict). 1회 + 걸리면 까닭을 붙여 1회 → {ok, …}."""
    base, why, got, fixed = J.prompt(fj), [], {}, None
    for attempt in range(2):
        p = base if not why else base + "\n\n[앞서 쓴 글이 검사에 걸린 까닭 — 고쳐서 다시 쓰세요]\n" + "\n".join(f"- {w}" for w in why)
        try:
            got = generate(p)
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "why": [f"AI 실패: {str(e)[:120]}"], "tries": attempt + 1}
        mended = isinstance(got, dict) and mend_words(got, fj.get("nm") or "")
        why, fixed = J.check(fj, got) if isinstance(got, dict) else (["답이 JSON 꼴이 아님"], None)
        if not why:
            return {"ok": True, **fixed, **({"mended": True} if mended else {}), "title": str(got["title"]).strip(), "pieces": {k: got.get(k) for k in ("open", "good", "view", "other", "weigh")}, "tries": attempt + 1, "prompt_v": PROMPT_V}
    return {"ok": False, "why": why, "tries": 2}


def judge_forecast(f):
    from llm_chain import LLMPool
    pool = LLMPool(CHAIN, label=f"forecast-{f['id']}")
    need = lambda v: None if isinstance(v, dict) and v.get("dir") and v.get("title") and v.get("open") and v.get("view") else "dir · title · open · view 없음"  # noqa: E731
    out = ask(judge_input(f), lambda p: pool.generate_json(p, temperature=0.6, validate=need))
    return {**out, "model": pool.last_model}


def body(f):
    """서버(POST /v1/admin/forecast)에 보내는 꼴."""
    kind = "index" if f["code"].startswith("^") else "stock"
    return {"as": f["id"], "kind": kind, "mkt": f["mkt"], "code": f["code"], "way": WAY[f["dir"]], "pct": f["pct"], "days": f["days"], "conf": f["conf"], "title": f["title"], "text": f["text"]}


MORE = (("up", "호재 소식"), ("down", "악재 소식"), ("mkt", "시장 상황"), ("flat", "알아 둘 일"))      # 근거 칸의 `글에 담지 않은 소식` 묶음 — 앞 셋은 글 묶음 제목(forecast_parts.HEAD)과 같은 말


def evidence(f):
    """전망 화면의 `시나리오 근거` 칸에 싣는 줄 — 전망과 같은 쪽만: 계기(투자법 신호가 같은 쪽일 때) · 글이 댄 받침 줄 · 같은 신호의 지난 기록.
    반대쪽 재료는 글에 있다. 줄 = {d 날짜, t 내용, k 출처 라벨}. parts = 화면 조각(문단 · 묶음 제목 · 그래프 — forecast_parts.build), 있으면 화면이 글 대신 그린다.
    more = 글이 쓰지 않은 줄 전부(차렸지만 AI 가 고르지 않은 줄 + 줄 수 상한으로 못 실은 줄) — 화면은 접어 둔다. 묶음 [{i, h 제목, rows}] = 글 묶음과 같은 가름(대상 자신의 상승 쪽 · 하락 쪽 · 업종 · 시장 층) + 방향 없는 줄."""
    by = {g["n"]: g for g in f["mats"]["items"]}
    side = WAY[f["dir"]]
    md = lambda d: f"{int(d[5:7])}.{d[8:]}"  # noqa: E731

    def line(g):
        k = " · ".join(g.get("src") or [])
        lead = g["text"].rstrip(".") + "." + (f" {md(g['d0'])}부터 여러 날 다뤄진 소식입니다." if g.get("d0") and g["d0"] != g["d1"] else "")
        return {"d": g["d1"], "t": g["text"], "k": k, "y": {"lead": lead, "src": f"{md(g['d1'])} {k} 기준".replace("  ", " ")}}
    same = [by[n] for n in dict.fromkeys(f.get("support") or []) if n in by and by[n]["side"] == side]
    out = {"v": 1, "same": [line(g) for g in same]}
    if f.get("sig") == f["dir"]:      # 줄마다 y = 누르면 뜨는 풀이(글 · 값 줄 · 기준)
        out["trig"] = {"d": f["day"], "t": "한 달에 한 번 정해 둔 점검일" if f.get("trig") == "check" else f"{f['way']} 조건이 새로 맞음",
                       "y": {"lead": f["cond"].rstrip(".") + ".", "rows": [["그날 값", v] for v in f.get("now") or []], "src": f"{md(f['day'])} 종가 기준"}}
    rec = f.get("rec") or {}
    if f.get("sig") == f["dir"] and rec.get("n") and rec.get("hit") is not None:      # 지난 기록 = 그 투자법 신호의 기록 — 글이 신호와 같은 방향일 때만(계기 줄과 같은 규칙)
        out["rec"] = f"같은 신호 {rec['n']}번 중 {rec['hit']}번 {f['pct']}% 이상 {f['dir']}"
        out["rec_y"] = {"lead": rec["sent"], "src": "지난 10년 일봉 기준"}
    if f.get("pieces"):
        out["parts"] = P.build(f, f["pieces"])
    used = {x.get("n") for k in ("good", "other") for x in (f.get("pieces") or {}).get(k) or [] if isinstance(x, dict)} | set(f.get("support") or []) | set(f.get("against") or [])
    rest = [g for g in f["mats"]["items"] if g["n"] not in used] + list(f["mats"].get("cut_rows") or [])
    part = lambda g: "mkt" if g.get("layer") else g["side"]  # noqa: E731
    more = [{"i": i, "h": h, "rows": [line(g) for g in sorted((g for g in rest if part(g) == i), key=lambda g: g["d1"], reverse=True)]} for i, h in MORE]
    if any(m["rows"] for m in more):
        out["more"] = [m for m in more if m["rows"]]
    return out


def poster():
    from readers_fc import Api
    api = Api(os.environ.get("BOARD_API") or "https://api.newfact.app", os.environ["BOARD_ADMIN_KEY"])
    # 업종 펀드 전망은 화면에서 확인하기 전이라 올리지 않는다(기록만)
    def post(f):
        if f.get("etf"):
            return None
        no = ((api.call("POST", "/v1/admin/forecast", body(f)) or {}).get("item") or {}).get("id")
        if no:      # 근거 칸은 전망 줄과 따로 읽는 파일 — 못 올려도 전망은 올라간 것으로 둔다(화면은 근거 칸만 비운다)
            try:
                api.call("PUT", f"/v1/admin/forecast/file?p=v1/fc/e/{no}.json", evidence(f))
            except Exception as e:  # noqa: BLE001
                print(f"::warning::[forecast] {no} 근거 파일을 올리지 못함 — {str(e)[:160]}")
        return no
    return post


def backfill(state, data):
    """이미 올린 전망(기록 줄에 `posted`)의 근거 파일을 다시 올린다 → 올린 수. 재료 줄에 출처 라벨이 없는 옛 줄은 그날 재료를 다시 차려 같은 문장의 라벨을 붙인다.
    python forecast_ai.py --evidence <forecast30 폴더> --data <종목 자료 폴더> (재료 장부 = 원격 state, BOARD_ADMIN_KEY)"""
    import glob
    import tempfile
    import cause_market
    import forecast_mats
    import state_git
    from readers_fc import Api
    tmp = tempfile.mkdtemp(prefix="fc-ledger-")
    cause_market.fetch_records(tmp)
    state_git.ROOT = tmp
    api, n = Api(os.environ.get("BOARD_API") or "https://api.newfact.app", os.environ["BOARD_ADMIN_KEY"]), 0
    for path in sorted(glob.glob(os.path.join(state, "records", "*.jsonl"))):
        for line in open(path, encoding="utf-8"):
            f = json.loads(line)
            if f.get("kind") != "전망" or not f.get("posted") or not f.get("mats"):
                continue
            if any("src" not in g for g in f["mats"]["items"]):
                key = "kr" if f["code"] == "^KS11" else "us" if f["code"].startswith("^") else f["code"]
                if f["mkt"] == "kr" and not f["code"].startswith("^"):
                    with open(os.path.join(data, "kr", f["code"] + ".json"), encoding="utf-8") as fp:
                        key = f["code"] + (".KQ" if json.load(fp).get("mk") == "KOSDAQ" else ".KS")
                src = {g["text"]: g["src"] for g in forecast_mats.serve(key, f["day"], f["nm"], f.get("en") or "")["items"]}
                for g in f["mats"]["items"]:
                    g["src"] = src.get(g["text"]) or []
            api.call("PUT", f"/v1/admin/forecast/file?p=v1/fc/e/{f['posted']}.json", evidence(f))
            n += 1
            print(f"[forecast] 근거 파일 {f['posted']} · {f['nm']}")
    return n


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", required=True)
    ap.add_argument("--data", required=True)
    a = ap.parse_args()
    print("[forecast] 근거 파일", backfill(a.evidence, a.data), "개")
