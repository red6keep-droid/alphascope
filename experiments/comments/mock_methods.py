"""Newfact 가상 회원 투자법 30가지 소개 — 목업 (2026-12-24).

    python experiments/comments/mock_methods.py   → output/mock_methods.html

한 파일에 두 화면: 목록(묶음 일곱 · 투자법 30줄 — 이름 · 한 줄 규칙 · 그 투자법을 쓰는 가상 회원) → 줄을 누르면 투자법 한 페이지(#가상 회원 id).
투자법 한 페이지 = 30개 모두 같은 칸 · 같은 차례: 무엇인가 → 누가 만들었나 → 근거 → 내세우는 점 → 약한 점 → 안 통했던 시기(확인한 자료가 있을 때만)
→ 더 공부하기(주식 공부 편) → 접기 둘(가상 회원은 이렇게 합니다 · 출처 자세히 보기). 가상 회원의 성적은 싣지 않는다(성적은 가상 회원 페이지 · 순위표).
글 = methods.json 한 곳(바깥 책 · 논문이 적은 사실만), 가상 회원 이름 · 그림 = personas.json, 공부 편 주소 = course/published.json.
틀 · 줄 모양 = 가상 회원 인물 목업(mock_personas)과 같은 부품, 본문 = 강좌 글 모양(render_course). 인터넷 · AI 0.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mock_comments as MC  # noqa: E402
import mock_personas as MP  # noqa: E402
sys.path.insert(0, os.path.join(HERE, ".."))
import design_kit as dk  # noqa: E402
RC = MP.RC

esc = MC.esc
NAME = "mock_methods.html"
PERSONA_PAGE = "mock_personas.html"

# 목록 묶음 머리 · 가상 회원 줄 · 접기 안 표 — 나머지(줄 · 그림 · 목록 ↔ 한 페이지 바꾸기)는 mock_personas 의 pc- 부품 그대로
CSS = """<style>
.pm-g{margin:36px 0 0;font-size:19px;line-height:28px;font-weight:700;color:#111;}
.pm-g:first-of-type{margin-top:24px;}
.pm-gs{margin:4px 0 0;font-size:15px;line-height:22px;color:#6B7280;}
.pm-g + .pm-gs + .pc-row{border-top:1px solid #E2E8F0;margin-top:12px;}
.pm-who{display:flex;align-items:center;gap:10px;margin:16px 0 0;padding:10px 12px;border:1px solid #E2E8F0;border-radius:10px;color:inherit !important;text-decoration:none !important;-webkit-tap-highlight-color:transparent;}
.pm-who .pc-av{width:44px;height:44px;font-size:18px;}
.pm-who .pc-av img{width:44px;height:44px;}
.pm-who span{flex:1;min-width:0;font-size:15px;line-height:22px;color:#333;}
.pm-who b{color:#111;}
.pm-who i{flex:none;font-style:normal;font-size:14px;line-height:20px;color:#6B7280;}
.pm-kind{display:block;font-size:14px;line-height:20px;color:#6B7280;}
.pm-title{margin:2px 0 0;font-size:22px;line-height:30px;font-weight:700;color:#111;}
.pm-one{margin:8px 0 0;font-size:17px;line-height:27px;color:#111;}
.pm-rule{width:100%;border-collapse:collapse;margin:4px 0 0;}
.pm-rule th,.pm-rule td{padding:10px 0;border-bottom:1px solid #E2E8F0;font-size:15px;line-height:23px;text-align:left;vertical-align:top;}
.pm-rule th{width:92px;font-weight:400;color:#6B7280;}
.pm-rule td{color:#111;}
.pm-note{margin:12px 0 0;font-size:14px;line-height:22px;color:#6B7280;}
.pm-refs{margin:4px 0 0;padding:0;list-style:none;}
.pm-refs li{margin:0 0 10px;font-size:14px;line-height:22px;color:#333;word-break:break-word;}
.pm-study{display:block;padding:14px 0;border-bottom:1px solid #E2E8F0;font-size:16px;line-height:24px;color:#111 !important;text-decoration:none !important;-webkit-tap-highlight-color:transparent;}
.pm-study:first-of-type{border-top:1px solid #E2E8F0;margin-top:10px;}
.pm-fold{margin:28px 0 0;}
.pm-fold + .pm-fold{margin-top:12px;}
</style>"""

RULE_HEADS = ["언제 보나", "무엇을 고르나", "얼마나 사나", "언제 파나"]


def load(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return json.load(f)


def study_urls():
    with open(os.path.join(HERE, "..", "course", "published.json"), encoding="utf-8") as f:
        return json.load(f)


def row(m, p):
    """목록 한 줄 — 가상 회원 그림 · 투자법 이름 · 한 줄 규칙 · 가상 회원 이름. 줄 전체가 그 투자법 한 페이지로."""
    return (f'<a class="pc-row" href="#{esc(m["id"])}">{MP.persona_avatar(p)}<div class="pc-name"><b>{esc(m["name"])}</b>'
            f'<em>{esc(m["one"])}</em><small>{esc(p["name"])}의 투자법</small></div></a>')


def body_md(m, habit):
    """투자법 글 → 강좌 초안 문법. 버릇 묶음은 `내세우는 점` 자리에 `흔히 드는 이유`."""
    out = [f'# {m["name"]}', "", m["what"], "", "## 🤔 누가 만들었나", "", m["who"], "", "## 📏 근거", ""]
    for src, said in m["basis"]:
        out += [f"**{src}**", "", said, ""]
    out += [f'## 💡 {"흔히 드는 이유" if habit else "내세우는 점"}', "", m["pro"], "", "## ⚖ 약한 점", "", m["con"]]
    if m["bad"]:
        out += ["", "## ⏳ 안 통했던 시기", "", m["bad"]]
    return "\n".join(out)


def rule_html(m, p):
    rows = "".join(f"<tr><th>{h}</th><td>{esc(v)}</td></tr>" for h, v in zip(RULE_HEADS, m["rule"]))
    diff = f'<p class="pm-note">원래 방법과 다른 점 : {esc(m["diff"])}</p>' if m["diff"] else ""
    return f'<table class="pm-rule">{rows}</table>{diff}'


def one(m, p, group, doc, urls):
    """투자법 한 페이지."""
    who = (f'<a class="pm-who" href="{PERSONA_PAGE}#{esc(p["name"])}">{MP.persona_avatar(p)}'
           f'<span><b>{esc(p["name"])}</b>의 투자법입니다<br>{p["age"]}세 · {esc(p["job"])}</span><i>가상 회원 보기 ›</i></a>')
    _title, text = RC.render(body_md(m, group["key"] == "habit"), {})
    text = re.sub(r"<h[12][^>]*>.*?</h[12]>", "", text, count=1, flags=re.S) if text.lstrip().startswith("<h") else text   # 제목은 머리 칸이 맡는다
    study = "".join(f'<a class="pm-study" href="{esc(urls.get(doc["study"][k][1], "#"))}">{esc(doc["study"][k][0])}</a>' for k in m["study"])
    study = f'<div class="pc-h">더 공부하기</div>{study}' if study else ""
    refs = '<ul class="pm-refs">' + "".join(f"<li>{esc(r)}</li>" for r in m["refs"]) + "</ul>"
    return (f'<section class="pc-one" data-pc="{esc(m["id"])}"><a class="pc-back" href="#">‹ 투자법 목록</a>'
            f'<span class="pm-kind">{esc(group["name"])}</span><div class="pm-title">{esc(m["name"])}</div><p class="pm-one">{esc(m["one"])}</p>{who}'
            f'<div class="pc-text">{text}</div>{study}'
            f'<div class="pm-fold">{dk.fold("가상 회원은 이렇게 합니다", rule_html(m, p))}</div>'
            f'<div class="pm-fold">{dk.fold("출처 자세히 보기", refs)}</div></section>')


def body(doc, people, urls):
    by_id = {p["id"]: p for p in people}
    groups = {g["key"]: g for g in doc["groups"]}
    lst = []
    for g in doc["groups"]:
        ms = sorted((m for m in doc["methods"] if m["group"] == g["key"]), key=lambda m: by_id[m["id"]]["age"])   # 묶음 안 = 가상 회원 나이 순
        lst.append(f'<div class="pm-g">{esc(g["name"])}</div><p class="pm-gs">{esc(g["say"])}</p>' + "".join(row(m, by_id[m["id"]]) for m in ms))
    ones = "".join(one(m, by_id[m["id"]], groups[m["group"]], doc, urls) for m in doc["methods"])
    return (f'<div class="pc-wrap" data-design="2" style="font-family:var(--report-font);">{MP.CSS}{CSS}'
            f'<p class="pc-top">{esc(doc["top"])}</p><div class="pc-list">{"".join(lst)}</div>{ones}{MP.JS}'
            '<style>.post-shell .post-nav,.post-shell.ends-text .post-nav{border-bottom:0 !important;}</style></div>')


def check_pairs(doc, people):
    """인물 30명과 투자법이 하나씩 짝인지 · 칸이 비지 않았는지. 어긋난 줄 목록(비면 통과)."""
    ids, bad = {p["id"] for p in people}, []
    got = [m["id"] for m in doc["methods"]]
    if sorted(got) != sorted(ids):
        bad.append(f"짝이 안 맞음: 투자법 {len(got)} · 인물 {len(ids)} · 다른 것 {sorted(set(got) ^ ids)}")
    for m in doc["methods"]:
        for k in ("name", "one", "what", "who", "pro", "con"):
            if not m.get(k):
                bad.append(f'{m["id"]}: {k} 빔')
        if not m["basis"] or not m["refs"] or len(m["rule"]) != len(RULE_HEADS):
            bad.append(f'{m["id"]}: 근거 · 출처 · 규칙 칸')
    return bad


def main():
    doc, people, urls = load("methods.json"), load("personas.json")["people"], study_urls()
    bad = check_pairs(doc, people)
    if bad:
        print("[methods] 칸이 안 맞음:\n  " + "\n  ".join(bad))
        sys.exit(1)
    page = open(MC.BASE, encoding="utf-8").read()
    page = re.sub(r'(<h3 class="post-title">)[^<]*(</h3>)', lambda m: m.group(1) + "가상 회원 투자법 30가지" + m.group(2), page, count=1)
    op = '<div class="post-body entry-content">'
    a = page.index(op) + len(op)
    e = page.index('</div><div class="post-share-buttons', a)
    page = page[:a] + MC.CSS + body(doc, people, urls) + page[e:]
    page = re.sub(r"<title>[^<]*</title>", "<title>가상 회원 투자법 30가지 — 목업</title>", page, count=1)
    MC.write_out(NAME, page)
    print(f'[methods] {NAME} — 투자법 {len(doc["methods"])} · 묶음 {len(doc["groups"])}')


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
