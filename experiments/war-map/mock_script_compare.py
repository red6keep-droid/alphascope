"""전장 일지 대본 — 모델 비교 목업(같은 지시 · 같은 카드로 Opus 와 Fable 이 따로 쓴 대본).

    python experiments/war-map/mock_script_compare.py <opus.md> <fable.md>

- 재료 = 두 모델이 대본 문서 꼴로 쓴 마크다운(`### Xnn · 장소` 카드 · `| 항목 | 가 | 나 | 다 |` 표).
- 카드마다 그림(web/{id}.webp) → 머리 줄(갈래 · 국면) → 항목마다 두 모델 칸을 위아래로(폰 폭).
- 출력: output/mock_script_compare.html. AI 0 · 네트워크 0.
"""
import html
import re
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).parent
OUT = BASE / "output" / "mock_script_compare.html"
IMG = BASE / "output" / "img"   # 그림은 목업 옆 img/ 에 복사(목업 서버가 web/ 을 내주지 않음)
MODELS = (("Opus", "#2563EB"), ("Fable", "#C2410C"))


def parse(md):
    head, *blocks = re.split(r"\n### ", "\n" + md)
    cards, notes = {}, ""
    for b in blocks:
        title, _, body = b.partition("\n")
        m = re.match(r"(X\d\d)", title.strip())
        if not m:
            notes += f"<h4>{html.escape(title.strip())}</h4>" + lines_html(body)
            continue
        pic = re.search(r"^그림:\s*(.+)$", body, re.M)
        rows = [r for r in body.splitlines() if r.startswith("|") and not re.match(r"^\|[\s\-|]+\|$", r)]
        table = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
        extra = "\n".join(l for l in body.splitlines() if l and not l.startswith("|") and not l.startswith("그림:"))
        cards[m.group(1)] = {"title": title.strip(), "pic": pic.group(1) if pic else "", "table": table, "extra": extra}
    intro = head.split("\n", 2)[-1] if head.strip() else ""
    return cards, intro, notes


def inline(s):
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`([^`]+)`", r"<q>\1</q>", s)
    return s.replace(" / ", "<br>")


def lines_html(t):
    out = []
    for l in t.splitlines():
        l = l.strip()
        if not l:
            continue
        out.append(f"<li>{inline(l[2:])}</li>" if l.startswith("- ") else f"<p>{inline(l)}</p>")
    return "".join(out).replace("</p><li>", "</p><ul><li>")


def card_html(cid, a, b):
    t = (a or b)["title"]
    parts = [f'<section class="card"><h2>{inline(t)}</h2><img src="img/{cid}.webp" alt="">']
    for name, color, c in ((MODELS[0][0], MODELS[0][1], a), (MODELS[1][0], MODELS[1][1], b)):
        if c and c["pic"]:
            parts.append(f'<p class="pic"><span class="tag" style="background:{color}">{name}</span> 그림 읽기: {inline(c["pic"])}</p>')
    ta, tb = (a or {}).get("table", []), (b or {}).get("table", [])
    # 머리 줄 = 갈래 이름. 항목 이름으로 짝지음
    labels = []
    for tab in (ta, tb):
        for r in tab[1:]:
            if r[0] not in labels:
                labels.append(r[0])
    da = {r[0]: r[1:] for r in ta[1:]}
    db = {r[0]: r[1:] for r in tb[1:]}
    ha, hb = (ta[0][1:] if ta else []), (tb[0][1:] if tb else [])
    for lab in labels:
        parts.append(f'<div class="row"><h3>{inline(lab)}</h3>')
        for (name, color), head, vals in ((MODELS[0], ha, da.get(lab)), (MODELS[1], hb, db.get(lab))):
            parts.append(f'<div class="m" style="border-color:{color}"><span class="tag" style="background:{color}">{name}</span>')
            if vals is None:
                parts.append('<p class="none">이 항목 없음</p>')
            else:
                for h, v in zip(head, vals):
                    parts.append(f'<div class="cell"><span class="k">{inline(h)}</span><div class="v">{inline(v)}</div></div>')
            parts.append("</div>")
        parts.append("</div>")
    for (name, color), c in zip(MODELS, (a, b)):
        if c and c["extra"].strip():
            parts.append(f'<div class="m extra" style="border-color:{color}"><span class="tag" style="background:{color}">{name}</span> {lines_html(c["extra"])}</div>')
    parts.append("</section>")
    return "".join(parts)


def main():
    pa, pb = Path(sys.argv[1]), Path(sys.argv[2])
    ca, ia, na = parse(pa.read_text(encoding="utf-8"))
    cb, ib, nb = parse(pb.read_text(encoding="utf-8"))
    res = {}   # 점검 = 결과 파일 옆 check.py(대본_점검.py 를 그 파일에 대 봄)
    for name, p in (("Opus", pa), ("Fable", pb)):
        r = subprocess.run([sys.executable, str(p.parent / "check.py"), str(p)], capture_output=True, text=True)
        res[name] = (r.stdout.strip().splitlines() or ["?"])[-1]
    ids = sorted(set(ca) | set(cb))
    top = "".join(
        f'<div class="m" style="border-color:{c}"><span class="tag" style="background:{c}">{n}</span>'
        f'<p class="chk">점검 스크립트: {html.escape(res[n])}</p>{lines_html(i)}</div>'
        for (n, c), i in zip(MODELS, (ia, ib)))
    bottom = "".join(
        f'<div class="m" style="border-color:{c}"><span class="tag" style="background:{c}">{n}</span>{t}</div>'
        for (n, c), t in zip(MODELS, (na, nb)))
    import shutil
    for i in ids:
        shutil.copyfile(BASE / "web" / f"{i}.webp", IMG / f"{i}.webp")
    body = "".join(card_html(i, ca.get(i), cb.get(i)) for i in ids)
    OUT.write_text(f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>[대본 비교] 절정 3장 — Opus · Fable</title>
<style>
body{{margin:0;background:#F4F4F5;color:#18181B;font:16px/26px -apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif}}
*{{box-sizing:border-box}}
main{{max-width:720px;overflow-wrap:anywhere;word-break:keep-all;margin:0 auto;padding:16px}}
h1{{font-size:22px;line-height:32px;margin:8px 0 4px}}
.lead{{color:#52525B;font-size:14px;line-height:22px;margin:0 0 16px}}
.card{{background:#fff;border-radius:12px;padding:16px;margin:0 0 24px}}
.card h2{{font-size:19px;line-height:28px;margin:0 0 12px}}
.card img{{width:100%;border-radius:8px;display:block;margin:0 0 12px}}
.pic{{font-size:14px;line-height:22px;color:#3F3F46;margin:0 0 8px}}
.row{{border-top:1px solid #E4E4E7;padding:12px 0 4px}}
.row h3{{font-size:15px;line-height:22px;margin:0 0 8px;color:#71717A}}
.m{{border-left:4px solid;padding:4px 0 4px 12px;margin:0 0 12px}}
.tag{{display:inline-block;color:#fff;font-size:12px;line-height:20px;font-weight:700;padding:0 8px;border-radius:4px;margin:0 0 4px}}
.cell{{margin:4px 0 8px}}
.k{{font-size:12px;line-height:18px;color:#A1A1AA}}
.v{{font-size:15px;line-height:24px}}
q{{quotes:none;background:#F4F4F5;border-radius:4px;padding:1px 4px}}
q::before,q::after{{content:none}}
.none{{color:#A1A1AA;font-size:14px;margin:0}}
.chk{{font-weight:700;margin:0 0 4px}}
.m p,.m li{{font-size:14px;line-height:22px;margin:0 0 4px}}
.m ul{{margin:0;padding-left:18px}}
.m h4{{font-size:14px;margin:8px 0 4px}}
section.notes{{background:#fff;border-radius:12px;padding:16px;margin:0 0 24px}}
</style></head><body><main>
<h1>절정 3장 대본 — Opus · Fable 비교</h1>
<p class="lead">같은 지시문 · 같은 설계 문서 · 같은 그림으로 두 모델이 따로 썼습니다. 항목마다 위 = Opus, 아래 = Fable.</p>
<section class="notes">{top}</section>
{body}
<section class="notes">{bottom}</section>
</main></body></html>""", encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
