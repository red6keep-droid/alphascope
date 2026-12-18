"""전장 일지 — 나간 편을 막는 장치(카드 고정 · 종목 방향)를 붙여 같은 글쓴이로 다시 쓴 글과 나란히 보는 목업.

    python experiments/war-map/diary_lab.py gen|score --guard --model guard …   (먼저 — report.json 을 만든다)
    python experiments/war-map/mock_guard_replay.py <상태 폴더> <report.json>

그림은 두 글 모두 그때 나간 카드. AI 0 · 네트워크 0. 출력 = output/mock_script_day_guard.html (그날 글이 들어가므로 .gitignore).
"""
import json
import os
import sys

import mock_script_day as MD
import mock_script_scene as MS

FILE, TITLE = "mock_script_day_guard.html", "전장 일지 · 나간 글과 막는 장치를 붙인 뒤 글(5편)"
WHEN = {"am": "아침 편(미국)", "pm": "저녁 편(한국)", "wk": "주간 편"}


def name(key):
    y, m, d, w = key.split("-")
    return f"{int(m)}월 {int(d)}일 {WHEN.get(w, w)}"


def notes(r, ed):
    out = [f"쓴 횟수 {r['rounds']}판", {"ok": "검사 통과", "held": "검사에 걸려 내지 않음(운영이면 그 편은 쉼)"}.get(r["status"], r["status"])]
    for k, t in (("dropped", "뺀 칸"), ("trimmed", "뺀 문장"), ("say_dropped", "한마디 뺌"), ("q_dropped", "끝 물음 뺌")):
        if r.get(k):
            out.append(f"{t}: {r[k] if not isinstance(r[k], bool) else '예'}")
    for g in r.get("log") or []:
        if g["fails"]:
            out.append(f"{g['round']}판에 걸린 검사: " + " / ".join(f"{a}({b})" for _, a, b in g["fails"]))
    if ed.get("fixed"):
        out.append("나간 글은 " + ed["fixed"]["note"])
    return out


def build(state, report):
    secs = []
    for r in json.load(open(report, encoding="utf-8")):
        ed = json.load(open(os.path.join(state, "editions", r["key"] + ".json"), encoding="utf-8"))
        v = r.get("v") or {}
        cuts = [dict(c, card=ed["cuts"][i]["card"]) for i, c in enumerate(v.get("cuts") or []) if i < len(ed["cuts"])]
        secs.append(f"<section class='card'><h2>{name(r['key'])}</h2><div class='cols'>"
                    + MD.col("지금 나간 글", "old", ed.get("title") or "", ed["cuts"], ed.get("say"), None)
                    + MD.col("막는 장치를 붙인 뒤 글", "new", v.get("title") or "", cuts, v.get("say"), None)
                    + "</div><details><summary>다시 쓸 때 있었던 일</summary><pre>"
                    + MS.esc("\n".join("· " + str(x) for x in notes(r, ed))) + "</pre></details></section>")
    doc = ("<!doctype html><html lang='ko'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
           f"<title>{TITLE}</title><style>" + MD.CSS + "</style><div class='wrap'>"
           f"<h1>{TITLE}</h1>"
           "<p class='sub'>글쓴이 · 지시문은 지금 운영과 같다. 바꾼 것은 둘 — 그림 카드를 코드가 정해 한 장만 줌(여기서는 그때 나간 카드), "
           "종목마다 그날 오름 · 내림을 재료에 적어 줌. 끝 물음은 칸 글 끝에 붙어 있다.</p>"
           + "".join(secs) + "</div></html>")
    out = MS.OUT.with_name(FILE)
    out.write_text(doc, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
