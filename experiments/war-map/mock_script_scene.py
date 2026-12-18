"""전장 일지 — 대본 새 꼴 시안 목업: 카드마다 장면 한 토막 + 정보 자리 둘에 그날 값을 끼운 글.

    python experiments/war-map/mock_script_scene.py <시안 JSON> [앞 시안 JSON]

시안 JSON = 카드마다 고정 문장(lines) · 정보 자리 A · B 의 종류별 문장 · 보일 조합(show) · 보기 값(days).
카드마다 짧은 말이 들어온 날과 한도(원인 10자 · 소식 30자)를 꽉 채운 말이 들어온 날을 나란히 둔다.
원인이 문장 첫머리에 오는 문장 · 한도를 넘는 보기 값이 있으면 그리지 않고 알린다(lint).
AI 0 · 네트워크 0. 출력 = output/mock_script_scene.html (그날 글이 들어가므로 .gitignore 에 둔다).
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

BASE = Path(__file__).parent
OUT = BASE / "output" / "mock_script_scene.html"   # 시안 JSON 의 mock.file 이 있으면 그 이름 — 시안마다 새 파일(앞 시안을 덮어쓰지 않는다)
IMG = BASE / "output" / "img"
JOSA = (("이라는", "라는"), ("이었다", "였다"), ("이다", "다"), ("이", "가"), ("은", "는"), ("을", "를"), ("과", "와"), ("으로", "로"))

CSS = """
:root{--bg:#fff;--fg:#111827;--dim:#6b7280;--line:#e5e7eb;--card:#fff;--soft:#f9fafb;--mark:#1d4ed8;--warn:#b45309}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --bg:#0b0f17;--fg:#e5e7eb;--dim:#9ca3af;--line:#1f2937;--card:#111827;--soft:#0f172a;--mark:#93c5fd;--warn:#fbbf24}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.75 -apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif}
.wrap{max-width:1100px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:22px;margin:0 0 4px}
.sub{color:var(--dim);font-size:14px;margin:0 0 28px}
.card{border:1px solid var(--line);border-radius:14px;background:var(--card);padding:18px 16px;margin:0 0 22px}
.head{display:flex;gap:14px;align-items:center;margin:0 0 16px}
.head img{width:168px;height:94px;object-fit:cover;border-radius:10px;flex:none;background:var(--soft)}
.head h2{font-size:18px;margin:0 0 2px}
.head p{margin:0;color:var(--dim);font-size:13px}
.vs{display:grid;grid-template-columns:1fr;gap:16px}
@media (min-width:860px){.vs{grid-template-columns:repeat(var(--n,2),1fr)}}
.v{border:1px solid var(--line);border-radius:10px;padding:14px;background:var(--soft);min-width:0}
.v h3{font-size:13px;margin:0 0 2px;color:var(--dim);font-weight:600}
.v h3.long{color:var(--warn)}
.len{font:600 13px/1.4 Inter,sans-serif;color:var(--dim);margin:0 0 8px}
.v p.t{margin:0;font-size:15px}
.v b{color:var(--mark)}
details{margin:14px 0 0;border-top:1px solid var(--line);padding-top:12px}
summary{cursor:pointer;font-size:13px;color:var(--dim)}
pre{white-space:pre-wrap;font:13px/1.65 ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--soft);border-radius:8px;padding:12px;margin:10px 0 0}
"""


def esc(s):
    return html.escape(str(s or ""))


def batchim(word):
    c = re.sub(r"[^가-힣]+$", "", word or "")[-1:]
    return bool(c) and (ord(c) - 0xAC00) % 28 != 0


def put(line, key, value):
    """빈칸에 값을 끼우고 바로 뒤 조사를 값 받침에 맞춘다. 값은 굵게 표시(`**…**`)."""
    mark = "{" + key + "}"
    if mark not in line:
        return line
    v = "**" + value.rstrip(".") + "**"
    for a, b in JOSA:
        if mark + a in line:
            return line.replace(mark + a, v + (a if batchim(value) else b))
        if mark + b in line and len(b) > 1:
            return line.replace(mark + b, v + (a if batchim(value) else b))
    return line.replace(mark, v)


def text_of(card, day, size, ka, ia, kb, ib):
    vals = dict(day[size])
    out = []
    for l in card["lines"]:
        if l == "@A":
            l = card["A"][ka][ia] if ka in card["A"] else ""
        elif l == "@B":
            l = card["B"][kb][ib]
        elif l in ("{세기}", "{고지}"):
            l = day.get(l.strip("{}"), "")
        for k, v in vals.items():
            l = put(l, k, v)
        if l:
            out.append(l)
    return " ".join(out)


def pic(cid):
    src = BASE / "web" / f"{cid}.webp"
    if src.exists():
        IMG.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, IMG / f"{cid}.webp")
        return f"<img src='img/{cid}.webp' alt=''>"
    return "<img alt=''>"


def card_html(card, days, before=None):
    day = days[card["day"]]
    vs = []
    if before:   # 앞 시안의 한도를 꽉 채운 보기 하나 — 고친 것과 견줘 보게
        sh = next((x for x in before["show"] if x[0] == "long"), before["show"][0])
        t = text_of(before, day, *sh)
        body = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc(t))
        vs.append(f"<div class='v'><h3>앞 시안 — 정보 문장이 따로 섬</h3><p class='len'>글자 수 {len(t.replace('**', ''))}</p><p class='t'>{body}</p></div>")
    for size, ka, ia, kb, ib in card["show"]:
        t = text_of(card, day, size, ka, ia, kb, ib)
        n = len(t.replace("**", ""))
        body = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc(t))
        tag = "한도를 꽉 채운 말이 들어온 날" if size == "long" else "짧은 말이 들어온 날"
        ka = "원인" if ka == "-" else ka
        vs.append(f"<div class='v'><h3 class='{size}'>{tag} — 정보 = {esc(ka)} · {esc(kb)}</h3>"
                  f"<p class='len'>글자 수 {n}</p><p class='t'>{body}</p></div>")
    raw = ["고정 문장 · 정보 자리"] + ["  " + l for l in card["lines"]]
    for s in ("A", "B"):
        raw.append(f"\n정보 자리 {s} — 그날 있는 종류에서 하나")
        for k, ls in card[s].items():
            raw += [f"  {k}: {x}" for x in ls]
    return (f"<section class='card'><div class='head'>{pic(card['id'])}<div><h2>{esc(card['id'])} · {esc(card['name'])}</h2>"
            f"<p>{esc(card['role'])} 칸 · {esc(day['name'])} · 한마디 {esc(card['say'])}</p></div></div>"
            f"<div class='vs' style='--n:{len(vs)}'>{''.join(vs)}</div>"
            f"<details><summary>대본 원문(미리 써 두는 것)</summary><pre>{esc(chr(10).join(raw))}</pre></details></section>")


LIMIT = {"원인": 10, "소식": 30}   # 빈칸 값 길이 한도(띄어쓰기 포함) — 시안 JSON 의 mock.limit 이 있으면 그 값


def lint(d):
    """한도를 넘는 보기 값 · 원인이 문장 첫머리에 오는 문장을 찾는다 — 있으면 그리지 않는다."""
    bad = []
    limit = (d.get("mock") or {}).get("limit") or LIMIT
    for day in d["days"].values():
        for size in ("short", "long"):
            for k, n in limit.items():
                v = day[size].get(k, "")
                if len(v.rstrip(".")) > n:
                    bad.append(f"{k} {len(v.rstrip('.'))}자 > {n}자: {v}")
    for c in d["cards"]:
        every = list(c["lines"]) + [x for s in ("A", "B") for xs in c[s].values() for x in xs]
        for x in every:
            if any(t.strip().startswith(("{원인}", "{소식}")) for t in re.split(r"(?<=[.!?])\s+", x)):
                bad.append(f"{c['id']} 원인 · 소식이 문장 첫머리: {x}")
    return bad


def build(path, before_path=None):
    d = json.load(open(path, encoding="utf-8"))
    old = {c["id"]: c for c in json.load(open(before_path, encoding="utf-8"))["cards"]} if before_path else {}
    bad = lint(d)
    if bad:
        sys.exit("\n".join(bad))
    mk = d.get("mock") or {}
    lim = mk.get("limit") or LIMIT
    title = mk.get("title") or "전장 일지 대본 새 꼴 시안 — 장면 한 토막 + 정보 2개"
    out = OUT.with_name(mk["file"]) if mk.get("file") else OUT
    doc = ("<!doctype html><html lang='ko'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
           f"<title>{esc(title)}</title><style>" + CSS + "</style><div class='wrap'>"
           f"<h1>{esc(title)}</h1>"
           "<p class='sub'>카드마다 그림 속 상황을 한 토막으로 미리 쓰고, 그날 값을 사건 문장 안에 끼운 글 · <b style='color:var(--mark)'>파란 굵은 글씨</b> = 그날 값이 들어온 빈칸 · "
           f"그 밖 = 미리 써 둔 문장 · 빈칸 한도 = {' · '.join(f'{k} {n}자' for k, n in lim.items())} · 원인 · 소식은 문장 첫머리에 두지 않음 · 칸마다 정보 2개 · 손으로 쓴 시안(AI 0)</p>"
           + "".join(card_html(c, d["days"], old.get(c["id"])) for c in d["cards"]) + "</div></html>")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
