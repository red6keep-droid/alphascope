"""전장 일지 — 대본 길로 다시 돌린 지난 편을 지금 나간 글과 나란히 보는 목업(헌법 제6조 확인용).

    python experiments/war-map/mock_script_replay.py <diary_lab --out 폴더>

재료 = `diary_lab.py script` 가 낸 `{out}/script/report.json`. AI 0 · 네트워크 0.
편마다 ① 지금 나간 글 ② 대본 길 글 ③ 고친 대본 글(시안 — `{out}/script/plus.json` 이 있을 때)을 나란히 두고,
접기 안에 코드 조립판 · 빈칸 값 · 걸린 것을 둔다. 시안 글의 `[[…]]` = AI 가 쓰는 잇는 문장, `**…**` = 빈칸.
출력 = output/mock_script_replay.html (그날 글이 들어가므로 .gitignore 에 둔다).
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

BASE = Path(__file__).parent
OUT = BASE / "output" / "mock_script_replay.html"
IMG = BASE / "output" / "img"

CSS = """
:root{--bg:#fff;--fg:#111827;--dim:#6b7280;--line:#e5e7eb;--card:#fff;
      --old:#6b7280;--new:#1d4ed8;--ok:#047857;--bad:#b91c1c;--soft:#f9fafb}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --bg:#0b0f17;--fg:#e5e7eb;--dim:#9ca3af;--line:#1f2937;--card:#111827;
  --old:#9ca3af;--new:#93c5fd;--ok:#6ee7b7;--bad:#fca5a5;--soft:#0f172a}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.7 -apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif}
.wrap{max-width:1240px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:22px;margin:0 0 4px}
.sub{color:var(--dim);font-size:14px;margin:0 0 24px}
.tot{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 32px}
.tot b{font:600 20px/1 Inter,sans-serif}
.tot div{flex:1 1 120px;border:1px solid var(--line);border-radius:10px;padding:12px 14px;background:var(--card)}
.tot span{display:block;color:var(--dim);font-size:13px;margin-top:4px}
.ed{border:1px solid var(--line);border-radius:14px;background:var(--card);padding:18px 16px;margin:0 0 20px}
.ed>h2{font-size:17px;margin:0 0 2px}
.meta{color:var(--dim);font-size:13px;margin:0 0 18px}
.tag{display:inline-block;border-radius:999px;padding:2px 9px;font-size:12px;border:1px solid var(--line)}
.tag.ok{color:var(--ok)}.tag.bad{color:var(--bad)}
.cols{display:grid;grid-template-columns:1fr;gap:18px}
@media (min-width:1000px){.cols{grid-template-columns:repeat(var(--n,2),1fr);gap:20px}
  .cols .col+.col{border-left:1px solid var(--line);padding-left:20px}.cut img{width:64px;height:64px}}
.col{margin:0;min-width:0}
.col.plus>h3{color:var(--ok)}
.len{display:block;font:600 13px/1.4 Inter,sans-serif;color:var(--dim);margin:0 0 8px}
.t u{text-decoration:underline;text-decoration-color:var(--ok);text-decoration-thickness:2px;text-underline-offset:4px}
.key{font-size:13px;color:var(--dim);margin:0 0 24px}
.col>h3{font-size:13px;color:var(--dim);margin:0 0 8px;font-weight:600;letter-spacing:.02em}
.col.now>h3{color:var(--new)}
.cut{display:flex;gap:12px;margin:0 0 12px;align-items:flex-start}
.cut img{width:88px;height:88px;object-fit:cover;border-radius:8px;flex:none;background:var(--soft)}
.cut .t{font-size:15px}
.cut .st{display:block;font-size:13px;color:var(--dim);margin-bottom:2px}
.ti{font-size:17px;font-weight:600;margin:0 0 10px}
.say{font-size:14px;color:var(--dim);margin:8px 0 0}
.q{font-size:14px;color:var(--dim);margin:6px 0 0}
details{margin:12px 0 0;border-top:1px solid var(--line);padding-top:12px}
summary{cursor:pointer;font-size:13px;color:var(--dim)}
pre{white-space:pre-wrap;font:13px/1.65 ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--soft);
    border-radius:8px;padding:12px;margin:10px 0 0;overflow-x:auto}
.fail{color:var(--bad);font-size:13px;margin:8px 0 0}
.fail li{margin:2px 0}
"""


def esc(s):
    return html.escape(str(s or ""))


def pic(cid):
    src = BASE / "web" / f"{cid}.webp"
    if src.exists():
        IMG.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, IMG / f"{cid}.webp")
        return f"<img src='img/{cid}.webp' alt=''>"
    return "<img alt=''>"


def plain(text):
    return re.sub(r"\[\[|\]\]|\*\*", "", text or "")


def marked(text):
    """시안 글의 표시를 그림으로 — `[[…]]` 밑줄(잇는 문장) · `**…**` 굵게(빈칸)."""
    t = esc(text)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return t.replace("[[", "<u>").replace("]]", "</u>")


def length(cuts):
    n = [len(plain(c.get("text"))) for c in cuts]
    return f"<span class='len'>글자 수 {sum(n)} (칸마다 {' · '.join(map(str, n))})</span>"


def cuts_html(cuts, card_key="card", text_key="text", sub_key="subtitle"):
    out = []
    for c in cuts:
        sub = f"<span class='st'>{esc(c.get(sub_key))}</span>" if c.get(sub_key) else ""
        out.append(f"<div class='cut'>{pic(c.get(card_key))}<div class='t'>{sub}{marked(c.get(text_key))}</div></div>")
    return "".join(out)


def assembly_text(asm):
    out = []
    for c in asm["cuts"]:
        out.append(f"cut{c['slot']} ({c.get('role')}) · {c['card']} · {c.get('branch')} · 틀 {c.get('frame')}"
                   f" · {c.get('weather')} · {c.get('time')}")
        out += ["  " + l for l in c.get("lines", [])]
        out.append("")
    return "\n".join(out).rstrip()


def edition_html(r, plus=None):
    asm, old, new = r["assembly"], r.get("old") or {}, r.get("new") or {}
    done = r.get("status") == "ok"
    tag = f"<span class='tag {'ok' if done else 'bad'}'>{esc(r.get('status'))}</span>"
    head = (f"<h2>{esc(r['key'])} · {esc(r.get('group'))} {esc(r.get('scene'))} {tag}</h2>"
            f"<p class='meta'>{esc(r.get('strength'))} · {esc(r.get('streak'))}"
            + (f" · {esc(r.get('hill'))}" if r.get("hill") else "")
            + (f" · 종목 {esc(' · '.join(r.get('stocks') or []))}" if r.get("stocks") else " · 코드가 쓸 종목 없음")
            + (f" · {esc(r.get('model'))}" if r.get("model") else "") + "</p>")

    now = ""
    if old.get("cuts"):
        now = (f"<div class='col'><h3>지금 나간 글 — {esc(old.get('status'))}"
               + (f" · {esc(' · '.join(old.get('models') or []))}" if old.get("models") else "")
               + (f" · {old.get('writes')}번 씀" if old.get("writes") else "") + "</h3>" + length(old["cuts"])
               + f"<p class='ti'>{esc(old.get('title'))}</p>" + cuts_html(old["cuts"])
               + (f"<p class='q'>끝 물음: {esc(old.get('question'))}</p>" if old.get("question") else "")
               + (f"<p class='say'>{esc((old.get('say') or {}).get('who'))} 「{esc((old.get('say') or {}).get('line'))}」</p>"
                  if old.get("say") else "") + "</div>")

    body = ""
    if new.get("cuts"):
        by = "AI 가 빈칸을 채움" if new.get("by") == "ai" else "검사에 걸려 코드 조립판으로"
        body = (f"<div class='col now'><h3>대본 글 — {esc(by)}</h3>" + length(new["cuts"])
                + f"<p class='ti'>{esc(new.get('title'))}</p>" + cuts_html(new["cuts"])
                + (f"<p class='q'>끝 물음: {esc(new.get('question'))}</p>" if new.get("question") else "")
                + (f"<p class='say'>{esc((new.get('say') or {}).get('who'))} 「{esc((new.get('say') or {}).get('line'))}」</p>"
                   if new.get("say") else "") + "</div>")
    else:
        body = f"<div class='col now'><h3>대본 길 글 — {esc(r.get('status'))}</h3></div>"

    fails = ""
    if r.get("fails"):
        fails = "<ul class='fail'>" + "".join(
            f"<li>{'cut' + str(c) if c else '편'} · {esc(n)} — {esc(x)[:200]}</li>" for c, n, x in r["fails"]) + "</ul>"
    blanks = (new.get("blanks") or (r.get("answer") or {}).get("blanks") or {})
    more = ("<details><summary>코드 조립판 · 빈칸 · 걸린 것</summary>"
            + f"<pre>{esc(assembly_text(asm))}</pre>"
            + (f"<pre>빈칸\n" + esc("\n".join(f"  {{{k}}} = {v}" for k, v in blanks.items())) + "</pre>" if blanks else "")
            + fails + "</details>")
    third = ""
    if plus:
        third = (f"<div class='col plus'><h3>고친 대본 글 (추천) — 잇는 문장 + 사실 빈칸 늘림 · {esc(plus.get('label') or '손으로 짠 시안')}</h3>" + length(plus["cuts"])
                 + f"<p class='ti'>{esc(plus.get('title'))}</p>" + cuts_html(plus["cuts"])
                 + (f"<p class='q'>끝 물음: {esc(plus.get('question'))}</p>" if plus.get("question") else "")
                 + (f"<p class='say'>{esc((plus.get('say') or {}).get('who'))} 「{esc((plus.get('say') or {}).get('line'))}」</p>"
                    if plus.get("say") else "")
                 + ("<ul class='fail'>" + "".join(f"<li>검사가 뺀 문장 · {esc(x)}</li>" for x in plus["dropped"]) + "</ul>"
                    if plus.get("dropped") else "") + "</div>")
    n = sum(1 for x in (now, body, third) if x)
    return f"<section class='ed'>{head}<div class='cols' style='--n:{n}'>{now}{body}{third}</div>{more}</section>"


def build(out_dir):
    rows = json.load(open(Path(out_dir) / "script" / "report.json", encoding="utf-8"))
    rows = [r for r in rows if r.get("assembly")]
    pf = Path(out_dir) / "script" / "plus.json"
    plus = json.load(open(pf, encoding="utf-8")) if pf.exists() else {}
    ok = sum(1 for r in rows if r.get("status") == "ok")
    back = sum(1 for r in rows if r.get("status") == "조립판으로")
    models = sorted({r.get("model") for r in rows if r.get("model")})
    tot = (f"<div class='tot'><div><b>{len(rows)}</b><span>다시 돌린 편</span></div>"
           f"<div><b>{ok}</b><span>검사 통과</span></div>"
           f"<div><b>{back}</b><span>조립판으로</span></div>"
           f"<div><b>{sum(len(r['assembly']['cuts']) for r in rows)}</b><span>칸</span></div></div>")
    html_doc = ("<!doctype html><html lang='ko'><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                "<title>전장 일지 글 세 가지 대조 — 지금 나간 글 · 대본 글 · 고친 대본 글</title><style>" + CSS + "</style>"
                "<div class='wrap'><h1>전장 일지 — 대본 길로 다시 돌린 지난 편</h1>"
                f"<p class='sub'>지난 편 재료 · 그때 코드 값으로 대본 길(코드 조립판 → AI 한 번 → 검사)을 다시 돌려 "
                f"지금 나간 글과 나란히 둔 것{(' · 글쓴이 ' + ' · '.join(models)) if models else ''}</p>"
                + tot + ("<p class='key'>고친 대본 글에서 <u style='text-decoration-color:var(--ok);text-decoration-thickness:2px;text-underline-offset:4px'>밑줄</u> = "
                   "AI 가 쓰는 잇는 문장 · <b>굵게</b> = 그날 재료로 채우는 빈칸 · 그 밖 = 대본 · 칸 틀 · 코드 문장</p>" if plus else "")
                + "".join(edition_html(r, plus.get(r["key"])) for r in rows) + "</div></html>")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html_doc, encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else ".")
