"""Newfact 가상 회원 투자법 30가지 소개 — 목업 (2026-12-24).

    python experiments/comments/mock_methods.py   → output/mock_methods.html

한 파일에 두 화면: 목록(묶음 넷 · 투자법 30줄 — 이름(옆에 작은 회색으로 만든 사람) · 한 줄 규칙 · 꼬리표(매매 횟수 · 손절 기준) · 그 투자법을 쓰는 가상 회원) → 줄을 누르면 투자법 한 페이지(#가상 회원 id).
투자법 한 페이지 = 30개 모두 같은 칸 · 같은 차례: 한눈에 표 여덟 칸(종목 고르기 · 매수 시점 · 한 종목 비중 · 매도 기준 · 손절 기준 · 보유 기간과 매매 횟수 · 자금 넣는 방식 · 하락할 때 하는 일)
→ 무엇인가 → 누가 만들었나 → 근거 → 내세우는 점 → 약한 점 → 안 통했던 시기(확인한 자료가 있을 때만) → 이 투자법을 쓰는 가상 회원(원래 방법과 다른 점) → 더 공부하기 → 접기(출처 자세히 보기).
가상 회원의 성적은 싣지 않는다(성적은 가상 회원 페이지 · 순위표).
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
import method_charts as MCH  # noqa: E402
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
.pc-list .pc-name b{display:block;word-break:keep-all;}
.pm-by{display:inline-block;margin-right:8px;white-space:nowrap;font-size:13px;line-height:18px;font-weight:400;color:#6B7280;}
.pm-one{margin:8px 0 0;font-size:17px;line-height:27px;color:#111;}
.pm-rule{width:100%;border-collapse:collapse;margin:4px 0 0;}
.pm-rule th,.pm-rule td{padding:10px 0;border-bottom:1px solid #E2E8F0;font-size:15px;line-height:23px;text-align:left;vertical-align:top;}
.pm-rule th{width:108px;padding-right:12px !important;font-weight:400;color:#6B7280;word-break:keep-all;}
.pm-rule td{color:#111;}
.pm-note{margin:12px 0 0;font-size:14px;line-height:22px;color:#6B7280;}
.pm-refs{margin:4px 0 0;padding:0;list-style:none;}
.pm-refs li{margin:0 0 10px;font-size:14px;line-height:22px;color:#333;word-break:break-word;}
.pm-study{display:block;padding:14px 0;border-bottom:1px solid #E2E8F0;font-size:16px;line-height:24px;color:#111 !important;text-decoration:none !important;-webkit-tap-highlight-color:transparent;}
.pm-study:first-of-type{border-top:1px solid #E2E8F0;margin-top:10px;}
.pm-tabs{display:flex;gap:8px;margin:14px 0 18px;}
.pm-tabs button{flex:1;min-height:44px;padding:0 6px;border:1px solid #CBD5E1;border-radius:8px;background:#fff;font:inherit;font-size:14px;color:#333;}
.pm-tabs .is-on{background:#111827;border-color:#111827;color:#fff;font-weight:700;}
.pm-card{margin:12px 0 0;padding:18px 16px 6px;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;}
.pm-card.is-orange{background:#FFF7EE;border-color:#FEE6CA;}
.pm-ct{margin:0 0 6px;font-size:18px;line-height:28px;font-weight:700;color:#111;}
.pm-cr{display:flex;gap:10px;padding:12px 0;border-top:1px solid #E2E8F0;}
.is-orange .pm-cr{border-color:#FEE6CA;}
.pm-cr > div{flex:1;min-width:0;}
.pm-cr b{display:block;font-size:14px;line-height:22px;font-weight:400;color:#6B7280;}
.pm-cr p{margin:2px 0 0;font-size:16px;line-height:25px;color:#111;word-break:keep-all;}
.pm-fold{margin:28px 0 0;}
.pm-fold + .pm-fold{margin-top:12px;}
</style>"""

STOP_TAG = {"있음": "손절 기준 있음", "없음": "손절 기준 없음", "다른 기준": "가격이 아닌 기준으로 매도"}


def load(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return json.load(f)


def study_urls():
    with open(os.path.join(HERE, "..", "course", "published.json"), encoding="utf-8") as f:
        return json.load(f)


def by_html(m):
    """투자법 이름 옆 작은 회색 글씨 — 만든 사람(처음 내놓았거나 그 이름으로 알려진 사람). 오래된 관행이면 없음."""
    return f'&nbsp; <span class="pm-by">{esc(m["by"])}</span>' if m.get("by") else ""


def row(m, p):
    """목록 한 줄 — 가상 회원 그림 · 투자법 이름 · 한 줄 규칙 · 가상 회원 이름. 줄 전체가 그 투자법 한 페이지로."""
    return (f'<a class="pc-row" href="#{esc(m["id"])}">{MP.persona_avatar(p)}<div class="pc-name"><b>{esc(m["name"])}{by_html(m)}</b>'
            f'<em>{esc(m["one"])}</em><small>매매 {esc(m["freq"])} · {STOP_TAG[m["stop"]]} · {esc(p["name"])}</small></div></a>')


def body_md(m):
    """투자법 글 → 강좌 초안 문법."""
    out = [f'# {m["name"]}', "", m["what"], "", "## 🤔 누가 만들었나", "", m["who"], "", "## 📏 근거", ""]
    for src, said in m["basis"]:
        out += [f"**{src}**", "", said, ""]
    out += ['## 💡 내세우는 점', "", m["pro"], "", "## ⚖ 약한 점", "", m["con"]]
    if m["bad"]:
        out += ["", "## ⏳ 안 통했던 시기", "", m["bad"]]
    return "\n".join(out)


def draft_html(m, spec):
    """이어 읽는 글(methods_sample/<id>.md) — 있는 투자법만. `[[그림:이름]]` = method_charts 의 예시 그래프, `[[규칙]]` = 여덟 칸 표 카드."""
    path = os.path.join(HERE, "methods_sample", f'{m["id"]}.md')
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        parts = re.split(r"\[\[(.+?)\]\]", f.read())
    out = []
    for i, x in enumerate(parts):
        if i % 2:
            out.append(spec if x == "규칙" else MCH.SCENES[x.split(":", 1)[1]]())
        elif x.strip():
            out.append(f'<div class="pc-text">{RC.render("# 글" + chr(10) + chr(10) + x.strip(), {})[1]}</div>')
    return "".join(out)


# 여덟 칸 앞 회색 원형 아이콘(design_kit.ICON_GLYPHS) — 칸 차례대로
SPEC_ICONS = ("building", "calendar", "pie", "target", "trend_down", "clock", "won", "pulse")


def spec_card(m, heads):
    """`한눈에 보는 규칙` 카드 — 기본 회색 강조 카드, .is-orange 면 주황."""
    rows = "".join(f'<div class="pm-cr">{dk.soft_icon(ic)}<div><b>{esc(h)}</b><p>{esc(v)}</p></div></div>' for ic, h, v in zip(SPEC_ICONS, heads, m["spec"]))
    return f'<div class="pm-card"><div class="pm-ct">한눈에 보는 규칙</div>{rows}</div>'


DRAFT_JS = """<script>
document.querySelectorAll('.pm-tabs').forEach(function(t){t.addEventListener('click',function(e){var k=e.target.getAttribute('data-k');if(!k)return;
  t.querySelectorAll('button').forEach(function(b){b.classList.toggle('is-on',b===e.target);});
  t.parentNode.querySelector('.pm-card').classList.toggle('is-orange',k==='orange');});});
</script>"""


def spec_html(m, heads):
    """한눈에 표 — 30개 모두 같은 여덟 칸 · 같은 차례."""
    return '<table class="pm-rule">' + "".join(f"<tr><th>{esc(h)}</th><td>{esc(v)}</td></tr>" for h, v in zip(heads, m["spec"])) + "</table>"


def one(m, p, group, doc, urls):
    """투자법 한 페이지."""
    hold = p.get("hold") or {}
    money = " · ".join(x for x in (f'보유 종목은 {hold["start"]}으로 시작' if hold.get("start") else "", hold.get("monthly", "")) if x)
    who = (f'<div class="pc-h">이 투자법을 쓰는 가상 회원</div><a class="pm-who" href="{PERSONA_PAGE}#{esc(p["name"])}">{MP.persona_avatar(p)}'
           f'<span><b>{esc(p["name"])}</b><br>{p["age"]}세 · {esc(p["job"])}</span><i>가상 회원 보기 ›</i></a>'
           + (f'<p class="pm-note">{esc(money)}</p>' if money else "")
           + (f'<p class="pm-note">원래 방법과 다른 점 : {esc(m["diff"])}</p>' if m["diff"] else ""))
    _title, text = RC.render(body_md(m), {})
    text = re.sub(r"<h[12][^>]*>.*?</h[12]>", "", text, count=1, flags=re.S) if text.lstrip().startswith("<h") else text   # 제목은 머리 칸이 맡는다
    study = "".join(f'<a class="pm-study" href="{esc(urls.get(doc["study"][k][1], "#"))}">{esc(doc["study"][k][0])}</a>' for k in m["study"])
    study = f'<div class="pc-h">더 공부하기</div>{study}' if study else ""
    refs = '<ul class="pm-refs">' + "".join(f"<li>{esc(r)}</li>" for r in m["refs"]) + "</ul>"
    spec = spec_html(m, doc["spec_heads"])
    main = f'<div class="pc-h">한눈에 보기</div>{spec}<div class="pc-text">{text}</div>'
    draft = draft_html(m, spec_card(m, doc["spec_heads"]))
    if draft:
        who = who.replace(f'<p class="pm-note">원래 방법과 다른 점 : {esc(m["diff"])}</p>', "")   # 본문에서 풀어 쓴다
        main = draft.replace('<div class="pm-card">', '<div class="pm-tabs"><button type="button" class="is-on" data-k="gray">회색 카드 (추천)</button><button type="button" data-k="orange">주황 카드</button></div><div class="pm-card">')
    return (f'<section class="pc-one" data-pc="{esc(m["id"])}"><a class="pc-back" href="#">‹ 투자법 목록</a>'
            f'<span class="pm-kind">{esc(group["name"])}</span><div class="pm-title">{esc(m["name"])}{by_html(m)}</div><p class="pm-one">{esc(m["one"])}</p>'
            f'{main}{who}{study}'
            f'<div class="pm-fold">{dk.fold("출처 자세히 보기", refs)}</div></section>')


def body(doc, people, urls):
    by_id = {p["id"]: p for p in people}
    groups = {g["key"]: g for g in doc["groups"]}
    lst = []
    for g in doc["groups"]:
        ms = [m for m in doc["methods"] if m["group"] == g["key"]]   # 묶음 안 = 글 원본에 적은 차례(가까운 투자법끼리 이웃)
        lst.append(f'<div class="pm-g">{esc(g["name"])}</div><p class="pm-gs">{esc(g["say"])}</p>' + "".join(row(m, by_id[m["id"]]) for m in ms))
    ones = "".join(one(m, by_id[m["id"]], groups[m["group"]], doc, urls) for m in doc["methods"])
    return (f'<div class="pc-wrap" data-design="2" style="font-family:var(--report-font);">{MP.CSS}{CSS}<style>{MCH.CSS}</style>'
            f'<p class="pc-top">{esc(doc["top"])}</p><div class="pc-list">{"".join(lst)}</div>{ones}{MP.JS}{DRAFT_JS}'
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
        if not m["basis"] or not m["refs"] or len(m["spec"]) != len(doc["spec_heads"]) or not all(m["spec"]):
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
