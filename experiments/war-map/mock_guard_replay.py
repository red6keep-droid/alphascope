"""전장 일지 — 나간 편을 시험 장치(diary_lab.py --guard)를 붙여 같은 글쓴이로 다시 쓴 글과 나란히 보는 목업.

    python experiments/war-map/diary_lab.py prep|gen|score --guard moves,loose --model loose …   (먼저 — report.json 을 만든다)
    python experiments/war-map/mock_guard_replay.py <상태 폴더> <report.json> <출력 파일 이름> <목업 제목> <오른쪽 칸 이름> <머리 설명>

오른쪽 그림은 글쓴이가 다시 고른 카드(a{n}.json). AI 0 · 네트워크 0. 출력 = output/mock_script_day_*.html (그날 글이 들어가므로 .gitignore).
"""
import json
import os
import re
import sys

import mock_script_day as MD
import mock_script_scene as MS

WHEN = {"am": "아침 편(미국)", "pm": "저녁 편(한국)", "wk": "주간 편"}


def name(key):
    y, m, d, w = key.split("-")
    return f"{int(m)}월 {int(d)}일 {WHEN.get(w, w)}"


def gone(raw, cuts):
    """글쓴이 원답에는 있고 낸 글에는 없는 문장 — 코드가 지운 것(숫자 · 승패 말이 든 문장 · 검사에 걸려 뺀 문장)."""
    out = []
    for i, c in enumerate(cuts):
        src = ((raw or {}).get(f"cut{i + 1}") or {}).get("text") or ""
        out += [f"{i + 1}칸 「{t}」" for t in re.split(r"(?<=[.!?])\s+", src) if t and t not in c.get("text", "")]
    return out


def notes(r, ed, ans):
    out = [f"나간 글: 쓴 횟수 {ed.get('writes')}판 · 글쓴이 {' → '.join(ed.get('models') or [])}"]
    out += ["나간 글에서 코드가 지운 문장: " + x for x in gone(ed.get("raw"), ed.get("cuts") or [])]
    out += [f"다시 쓴 글: 쓴 횟수 {r['rounds']}판 · 글쓴이 {ans.get('_model', '')}",
            "다시 쓴 글: " + {"ok": "검사 통과", "held": "검사에 걸려 내지 않음(운영이면 그 편은 쉼)"}.get(r["status"], r["status"])]
    out += ["다시 쓴 글에서 코드가 지운 문장: " + x for x in gone(ans, (r.get("v") or {}).get("cuts") or [])]
    for k, t in (("dropped", "뺀 칸"), ("trimmed", "뺀 문장"), ("say_dropped", "한마디 뺌"), ("q_dropped", "끝 물음 뺌")):
        if r.get(k):
            out.append(f"{t}: {r[k] if not isinstance(r[k], bool) else '예'}")
    for g in r.get("log") or []:
        if g["fails"]:
            out.append(f"{g['round']}판에 걸린 검사: " + " / ".join(f"{a}({b})" for _, a, b in g["fails"]))
    if ed.get("fixed"):
        out.append("나간 글은 " + ed["fixed"]["note"])
    return out


def build(state, report, FILE, TITLE, tag, sub):
    secs = []
    for r in json.load(open(report, encoding="utf-8")):
        ed = json.load(open(os.path.join(state, "editions", r["key"] + ".json"), encoding="utf-8"))
        v = r.get("v") or {}
        d = os.path.join(os.path.dirname(report), r["key"])
        ans = json.load(open(os.path.join(d, f"a{r['rounds']}.json"), encoding="utf-8"))
        cuts = [dict(c, card=(ans.get(f"cut{i + 1}") or {}).get("card") or "") for i, c in enumerate(v.get("cuts") or [])]
        secs.append(f"<section class='card'><h2>{name(r['key'])}</h2><div class='cols'>"
                    + MD.col("지금 나간 글", "old", ed.get("title") or "", ed["cuts"], ed.get("say"), None)
                    + MD.col(tag, "new", v.get("title") or "", cuts, v.get("say"), None)
                    + "</div><details><summary>다시 쓸 때 있었던 일</summary><pre>"
                    + MS.esc("\n".join("· " + str(x) for x in notes(r, ed, ans))) + "</pre></details></section>")
    doc = ("<!doctype html><html lang='ko'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
           f"<title>{TITLE}</title><style>" + MD.CSS + "</style><div class='wrap'>"
           f"<h1>{TITLE}</h1>"
           f"<p class='sub'>{MS.esc(sub)}</p>"
           + "".join(secs) + "</div></html>")
    out = MS.OUT.with_name(FILE)
    out.write_text(doc, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    build(*sys.argv[1:7])
