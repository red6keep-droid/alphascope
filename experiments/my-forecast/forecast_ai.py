"""가상 투자자 전망 — AI 판단 부르기와 서버에 올리기 (forecast_run 갈래 2 의 judge · post, 기획 4-1a절).

    judge_forecast(f)   전망 후보(forecast_run.forecast(both=True) + mats) → {ok, dir, conf, conf_ai, support, against, note, title, text, model, tries, why}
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

CHAIN = os.environ.get("FC_CHAIN", "json-lite")
PROMPT_V = 4        # 지시문(forecast_judge_prompt.txt)이 바뀌면 올린다 — 전망 줄에 적힌다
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


def mend_record(fj, got):
    """고른 방향의 [지난 기록] 문장을 거의 같게(숫자 하나 · 글자 몇 개) 잘못 옮긴 글은 코드가 센 원래 문장으로 바로잡는다 — 바로잡았으면 True.
    기록 문장은 AI 가 정하는 것이 아니라 코드가 센 값이라 고쳐도 판단이 바뀌지 않는다. 많이 다르면(풀어 쓰기 · 빠뜨림) 손대지 않고 검사에 걸리게 둔다."""
    import difflib
    rec = ((fj["rec"].get(str(got.get("dir"))) or {}).get("sent")) or ""
    text = got.get("text")
    if not rec or not isinstance(text, str) or rec in text:
        return False
    best = (0.0, 0, 0)
    for i in [0] + [m + 1 for m in range(len(text)) if text[m] in "\n "]:      # 문단 · 낱말이 시작하는 자리에서만
        for n in range(len(rec) - 6, len(rec) + 7):
            if 0 < n and i + n <= len(text):
                r = difflib.SequenceMatcher(None, rec, text[i:i + n], autojunk=False).ratio()
                if r > best[0]:
                    best = (r, i, n)
    if best[0] < 0.97:
        return False
    got["text"] = text[:best[1]] + rec + text[best[1] + best[2]:]
    return True


def ask(fj, generate):
    """generate(지시문) → AI 답(dict). 1회 + 걸리면 까닭을 붙여 1회 → {ok, …}."""
    base, why, got, fixed = J.prompt(fj), [], {}, None
    for attempt in range(2):
        p = base if not why else base + "\n\n[앞서 쓴 글이 검사에 걸린 까닭 — 고쳐서 다시 쓰세요]\n" + "\n".join(f"- {w}" for w in why)
        try:
            got = generate(p)
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "why": [f"AI 실패: {str(e)[:120]}"], "tries": attempt + 1}
        mended = isinstance(got, dict) and mend_record(fj, got)
        why, fixed = J.check(fj, got)
        if not why:
            return {"ok": True, **fixed, **({"rec_mended": True} if mended else {}), "title": str(got["title"]).strip(), "text": str(got["text"]).strip(), "tries": attempt + 1, "prompt_v": PROMPT_V}
    return {"ok": False, "why": why, "tries": 2}


def judge_forecast(f):
    from llm_chain import LLMPool
    pool = LLMPool(CHAIN, label=f"forecast-{f['id']}")
    need = lambda v: None if isinstance(v, dict) and v.get("dir") and v.get("title") and v.get("text") else "dir · title · text 없음"  # noqa: E731
    out = ask(judge_input(f), lambda p: pool.generate_json(p, temperature=0.6, validate=need))
    return {**out, "model": pool.last_model}


def body(f):
    """서버(POST /v1/admin/forecast)에 보내는 꼴."""
    kind = "index" if f["code"].startswith("^") else "stock"
    return {"as": f["id"], "kind": kind, "mkt": f["mkt"], "code": f["code"], "way": WAY[f["dir"]], "pct": f["pct"], "days": f["days"], "conf": f["conf"], "title": f["title"], "text": f["text"]}


def evidence(f):
    """전망 화면의 `시나리오 근거` 칸에 싣는 줄 — 전망과 같은 쪽만: 계기(투자법 신호가 같은 쪽일 때) · 글이 댄 받침 줄 · 같은 신호의 지난 기록.
    반대쪽 재료는 글 셋째 문단에 있다. 줄 = {d 날짜, t 내용, k 출처 라벨}."""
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
    if rec.get("n") and rec.get("hit") is not None:
        out["rec"] = f"같은 신호 {rec['n']}번 중 {rec['hit']}번 {f['pct']}% 이상 {f['dir']}"
        out["rec_y"] = {"lead": rec["sent"], "src": "지난 10년 일봉 기준"}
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
