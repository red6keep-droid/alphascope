"""전장 일지 — 발행된 한 편을 대본 시안 방향으로 다시 쓴 글과 나란히 보는 목업(그림은 같은 카드).

    python experiments/war-map/mock_script_day.py <편 시안 JSON>

편 시안 JSON = old(지금 나간 글) · new(칸마다 대본 줄 lines) · values(그날 빈칸 값) · mock(file · title).
새 글은 대본 줄에 values 를 끼워 만든다(조사 맞춤 · 원인 · 소식 첫머리 검사는 mock_script_scene 과 같은 것).
AI 0 · 네트워크 0. 출력 = output/{mock.file} (그날 글이 들어가므로 .gitignore 에 둔다).
"""
import json
import re
import sys

import mock_script_scene as MS

CSS = MS.CSS + """
.cols{display:grid;grid-template-columns:1fr;gap:18px}
@media (min-width:860px){.cols{grid-template-columns:1fr 1fr;gap:22px}.cols .col+.col{border-left:1px solid var(--line);padding-left:22px}}
.col{min-width:0}
.col>h3{font-size:13px;color:var(--dim);margin:0 0 4px;font-weight:600}
.col.new>h3{color:var(--mark)}
.ti{font-size:17px;font-weight:600;margin:0 0 12px}
.cut{margin:0 0 16px}
.cut img{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:10px;display:block;margin:0 0 8px;background:var(--soft)}
.cut .st{display:block;font-size:13px;color:var(--dim);margin-bottom:2px}
.cut p{margin:0;font-size:15px}
.cut b{color:var(--mark)}
.say,.q{font-size:14px;color:var(--dim);margin:6px 0 0}
"""


def new_text(lines, values):
    out = []
    for l in lines:
        if l in ("{세기}", "{고지}"):
            l = values.get(l.strip("{}"), "")
        for k, v in values.items():
            l = MS.put(l, k, v)
        if l:
            out.append(l)
    return " ".join(out)


def col(tag, cls, title, cuts, say, q):
    n = [len(c["text"].replace("**", "")) for c in cuts]
    body = "".join(
        f"<div class='cut'>{MS.pic(c['card'])}" + (f"<span class='st'>{MS.esc(c['subtitle'])}</span>" if c.get("subtitle") else "")
        + "<p>" + re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", MS.esc(c["text"])) + "</p></div>" for c in cuts)
    return (f"<div class='col {cls}'><h3>{MS.esc(tag)}</h3><p class='len'>글자 수 {sum(n)} (칸마다 {' · '.join(map(str, n))})</p>"
            f"<p class='ti'>{MS.esc(title)}</p>{body}"
            + (f"<p class='q'>끝 물음: {MS.esc(q)}</p>" if q else "")
            + (f"<p class='say'>{MS.esc(say['who'])} 「{MS.esc(say['line'])}」</p>" if say else "") + "</div>")


def build(path):
    d = json.load(open(path, encoding="utf-8"))
    bad = [l for c in d["new"]["cuts"] for l in c["lines"]
           if any(t.strip().startswith(("{원인}", "{소식}")) for t in re.split(r"(?<=[.!?])\s+", l))]
    bad += [f"{k} {len(d['values'].get(k, ''))}자 > {n}자" for k, n in (("원인", 10), ("소식", 15)) if len(d["values"].get(k, "")) > n]
    if bad:
        sys.exit("\n".join(bad))
    new = d["new"]
    cuts = [dict(c, text=new_text(c["lines"], d["values"])) for c in new["cuts"]]
    raw = "\n\n".join(f"{c['card']}\n" + "\n".join("  " + l for l in c["lines"]) for c in new["cuts"])
    vals = "\n".join(f"  {{{k}}} = {v}" for k, v in d["values"].items())
    mk = d["mock"]
    doc = ("<!doctype html><html lang='ko'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
           f"<title>{MS.esc(mk['title'])}</title><style>" + CSS + "</style><div class='wrap'>"
           f"<h1>{MS.esc(mk['title'])}</h1>"
           f"<p class='sub'>{MS.esc(d['key'])} · {MS.esc(d.get('facts'))} · 그림은 두 글 모두 발행 편과 같은 카드 · "
           "<b style='color:var(--mark)'>파란 굵은 글씨</b> = 그날 값이 들어온 빈칸 · 오른쪽 글은 손으로 쓴 시안(AI 0)</p>"
           "<section class='card'><div class='cols'>"
           + col("지금 나간 글", "old", d["old"]["title"], d["old"]["cuts"], d["old"].get("say"), d["old"].get("question"))
           + col("시안 2 방향 글 — 장면 한 토막 + 정보 2개", "new", new["title"], cuts, new.get("say"), new.get("question"))
           + "</div><details><summary>오른쪽 글의 대본 원문 · 그날 빈칸 값</summary>"
           f"<pre>{MS.esc(raw)}</pre><pre>{MS.esc(vals)}</pre></details></section></div></html>")
    out = MS.OUT.with_name(mk["file"])
    out.write_text(doc, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    build(sys.argv[1])
