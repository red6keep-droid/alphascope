"""Newfact 시장의 투자법들(Newfact 캐릭터 30명이 쓰는 투자법 30가지 소개) — 목업 (2026-12-24).

    python experiments/comments/mock_methods.py   → output/mock_methods.html

한 파일에 두 화면: 목록(묶음 넷 · 투자법 30줄 — 이름(옆에 작은 회색으로 만든 사람) · 한 줄 규칙 · 꼬리표(매매 횟수 · 손절 기준) · 그 투자법을 쓰는 Newfact 캐릭터) → 줄을 누르면 투자법 한 페이지(#Newfact 캐릭터 id).
투자법 한 페이지 = 30개 모두 같은 칸 · 같은 차례: `한눈에 보는 규칙` 카드 아홉 칸(종목 고르기 · 매수 시점 · 한 종목 비중 · 매도 기준 · 손절 기준 · 보유 기간 · 매매 횟수 · 자금 넣는 방식 · 하락할 때 하는 일)
→ 무엇인가 → 누가 만들었나 → 근거 → 내세우는 점 → 약한 점 → 안 통했던 시기(확인한 자료가 있을 때만) → 이 투자법을 쓰는 Newfact 캐릭터(원래 방법과 다른 점) → 더 공부하기 → 자료 및 출처(강좌 `자료 및 한계` 꼴).
Newfact 캐릭터의 성적은 싣지 않는다(성적은 Newfact 캐릭터 페이지 · 순위표).
글 = methods.json 한 곳(바깥 책 · 논문이 적은 사실만), Newfact 캐릭터 이름 · 그림 = personas.json, 공부 편 주소 = course/published.json.
틀 · 줄 모양 = Newfact 캐릭터 인물 목업(mock_personas)과 같은 부품, 본문 = 강좌 글 모양(render_course). 인터넷 · AI 0.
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
TITLE = "시장의 투자법들"
PERSONA_PAGE = "mock_personas.html"

# 목록 묶음 머리 · Newfact 캐릭터 줄 · 접기 안 표 — 나머지(줄 · 그림 · 목록 ↔ 한 페이지 바꾸기)는 mock_personas 의 pc- 부품 그대로
CSS = """<style>
.pm-sum,.pm-sum *,[data-course-char],[data-course-char] *{word-break:keep-all !important;}   /* 강조 카드 = 낱말 단위 줄바꿈 */
.pc-one [data-course-char]{flex-direction:row-reverse;}   /* 캐릭터 = 오른쪽 */
.pc-one [data-course-char] > span:last-child{padding-left:8px;}
.pc-text p,.pm-cr p,.mc-c span,.pm-note span{word-break:normal !important;}   /* 본문 · 규칙 카드 · 그래프 설명 = 글자 단위 줄바꿈 */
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
.pm-title{margin:0 0 18px;padding:24px 0 0;font-size:26px;line-height:36px;font-weight:800;color:#111;word-break:keep-all;}   /* 강좌 글 제목(render_course.title_block)과 같은 값 */
.pc-list .pc-name b{display:block;word-break:keep-all;}
.pm-by{display:inline-block;margin-right:8px;white-space:nowrap;font-size:13px;line-height:18px;font-weight:400;color:#6B7280;}
.pm-sum{margin:20px 0 26px;padding:20px 18px;background:#FFF7EE;border:1px solid #FEE6CA;border-radius:10px;font-size:19px;line-height:34px;font-weight:700;color:#111;word-break:keep-all;}   /* 규칙 카드와 같은 주황 */
.pm-ph{display:inline-block;}   /* 쉼표까지 한 덩이 — 한 줄에 다 들어가면 그대로, 길면 쉼표 뒤에서 줄바꿈 */
.pm-ck{display:flex;align-items:flex-start;gap:8px;padding-left:6px;}
.pm-ck > img{flex:none;margin-top:7px !important;}
.pm-ck > p{flex:1;min-width:0;padding-left:0 !important;}
.pm-note{display:flex;align-items:flex-start;gap:4px;margin:12px 0 0;font-size:14px;line-height:22px;color:#6B7280;word-break:keep-all;}
.pm-note i{flex:none;display:flex;align-items:center;height:22px;}
.pm-h{display:flex;align-items:center;gap:8px;margin:44px 0 0;font-size:18px;line-height:28px;font-weight:700;color:#111;}
.pm-study{display:block;padding:14px 0;border-bottom:1px solid #E2E8F0;font-size:16px;line-height:24px;color:#111 !important;text-decoration:none !important;-webkit-tap-highlight-color:transparent;}
.pm-h + .pm-study{border-top:1px solid #E2E8F0;margin-top:10px;}
.pm-card{margin:12px 0 0;padding:18px 16px 6px;background:#FFF7EE;border:1px solid #FEE6CA;border-radius:10px;}
.pm-ct{margin:0 0 6px;font-size:18px;line-height:28px;font-weight:700;color:#111;}
.pm-cr{display:flex;gap:10px;padding:12px 0;border-top:1px solid #FEE6CA;}
.pm-cr > div{flex:1;min-width:0;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;column-gap:12px;}   /* 값이 짧으면 칸 이름과 한 줄, 길면 아래 줄 */
.pm-cr b{flex:none;font-size:15px;line-height:25px;font-weight:700;color:#111;}
.pm-cr p{margin:0;font-size:16px;line-height:25px;color:#111;word-break:keep-all;}
</style>"""

STOP_TAG = {"있음": "손절 기준 있음", "없음": "손절 기준 없음", "다른 기준": "가격이 아닌 기준으로 매도"}


def load(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return json.load(f)


def phrases(htm):
    """짧은 강조 문장 — 쉼표까지를 한 덩이로 묶는다(`.pm-ph`). 숫자 속 쉼표(1,250)는 그대로."""
    return " ".join(f'<span class="pm-ph">{x}</span>' for x in re.sub(r", ", ",\n", htm).split("\n")) if ", " in htm else htm


def study_urls():
    with open(os.path.join(HERE, "..", "course", "published.json"), encoding="utf-8") as f:
        return json.load(f)


def by_html(m):
    """투자법 이름 옆 작은 회색 글씨 — 만든 사람(처음 내놓았거나 그 이름으로 알려진 사람). 오래된 관행이면 없음."""
    return f'&nbsp; <span class="pm-by">{esc(m["by"])}</span>' if m.get("by") else ""


def row(m, p):
    """목록 한 줄 — Newfact 캐릭터 그림 · 투자법 이름 · 한 줄 규칙 · Newfact 캐릭터 이름. 줄 전체가 그 투자법 한 페이지로."""
    return (f'<a class="pc-row" href="#{esc(m["id"])}">{MP.persona_avatar(p)}<div class="pc-name"><b>{esc(m["name"])}{by_html(m)}</b>'
            f'<em>{phrases(MCH.updown(esc(m["one"]), 15))}</em><small>매매 {esc(m["freq"])} · {STOP_TAG[m["stop"]]} · {esc(p["name"])}</small></div></a>')


def body_md(m):
    """투자법 글 → 강좌 초안 문법."""
    out = [f'# {m["name"]}', "", m["what"], "", "## 🤔 누가 만들었나", "", m["who"], "", "## 📏 근거", ""]
    for src, said in m["basis"]:
        out += [f"**{src}**", "", said, ""]
    out += ['## 💡 내세우는 점', "", m["pro"], "", "## ⚖ 약한 점", "", m["con"]]
    if m["bad"]:
        out += ["", "## ⏳ 안 통했던 시기", "", m["bad"]]
    return "\n".join(out)


def dress_text(htm):
    """`[v] **제목.** 설명` 문단은 체크 아이콘 + 제목 줄 + 설명 줄."""
    icon = RC.icon_html("✅", "check").replace("vertical-align:-5px;margin-right:4px;", "")
    return re.sub(r"(<p [^>]*>)\[v\] (.*?</(?:strong|b)>)\s*(.*?</p>)", lambda m: f'<div class="pm-ck">{icon}{m.group(1)}{m.group(2)}<br>{m.group(3)}</div>', htm)


def draft_html(m, spec, summary):
    """이어 읽는 글(methods_sample/<id>.md) — 있는 투자법만. `[[그림:이름]]` = method_charts 의 그래프, `[[규칙]]` = 여덟 칸 표 카드."""
    path = os.path.join(HERE, "methods_sample", f'{m["id"]}.md')
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        parts = re.split(r"\[\[(.+?)\]\]", f.read().replace("\n## ", "\n[[요약]]\n\n## ", 1))
    out = []
    for i, x in enumerate(parts):
        if i % 2:
            out.append(spec if x == "규칙" else summary if x == "요약" else MCH.SCENES[x.split(":", 1)[1]]())
        elif x.strip():
            out.append(f'<div class="pc-text">{MCH.updown(dress_text(RC.render("# 글" + chr(10) + chr(10) + x.strip(), {})[1]))}</div>')
    return "".join(out)


# 아홉 칸 앞 원형 아이콘(design_kit.ICON_GLYPHS) — 칸 차례대로. 바탕 · 그림 색 = 시황 해설 주황 카드 아이콘과 같은 값
SPEC_ICONS = ("building", "calendar", "pie", "target", "trend_down", "clock", "volume", "won", "pulse")
ICON_BG, ICON_INK = "#FED7AA", "#C2410C"


def study_name(t):
    """`과정 N편 — 제목` → 제목만 굵게."""
    no, dash, name = t.partition(" — ")
    return f"{esc(no)}{dash}<b>{esc(name)}</b>" if dash else esc(t)


def spec_card(m, heads):
    """`한눈에 보는 규칙` 카드 — 주황 강조 카드."""
    split = lambda xs: [y for i, x in enumerate(xs) for y in (x.split(" · ") if i == 5 else [x])]   # noqa: E731  # `보유 기간 · 매매 횟수` 는 두 줄로 나눠 한 줄에 하나씩
    rows = "".join(f'<div class="pm-cr">{dk.soft_icon(ic, bg=ICON_BG, ink=ICON_INK)}<div><b>{esc(h)}</b><p>{MCH.updown(esc(v), 16)}</p></div></div>' for ic, h, v in zip(SPEC_ICONS, split(heads), split(m["spec"])))
    return f'<div class="pm-card"><div class="pm-ct">한눈에 보는 규칙</div>{rows}</div>'


BACK_JS = """<script>
document.addEventListener('click',function(e){   /* 머리 줄 화살표 = 투자법 페이지에서는 목록으로 */
  if(e.target.closest&&e.target.closest('.pr-back')&&document.querySelector('.pc-one.is-on')){e.preventDefault();e.stopImmediatePropagation();location.hash='';}
},true);
</script>"""


def tail_h(icon, text):
    """글 끝 구획 제목 — 주간 시황 회색 구획과 같은 강조형 아이콘(회색 네모 · 흰 그림)."""
    return f'<div class="pm-h">{dk.solid_icon(icon, "#6B7280")}<span>{text}</span></div>'


def note(htm):
    """작은 회색 안내 — 느낌표 아이콘 + 글."""
    return f'<div class="pm-note"><i>{dk.EXCL_ICON}</i><span>{htm}</span></div>'


def one(m, p, doc, urls):
    """투자법 한 페이지."""
    hold = p.get("hold") or {}
    money = " · ".join(x for x in (f'보유 종목은 {hold["start"]}으로 시작' if hold.get("start") else "", hold.get("monthly", "")) if x)
    diff = note(f'원래 방법과 다른 점 : {MCH.updown(esc(m["diff"]), 14)}')
    who = (f'{tail_h("person", "이 투자법을 쓰는 Newfact 캐릭터")}<a class="pm-who" href="{PERSONA_PAGE}#{esc(p["name"])}">{MP.persona_avatar(p)}'
           f'<span><b>{esc(p["name"])}</b><br>{p["age"]}세 · {esc(p["job"])}</span><i>캐릭터 보기 ›</i></a>'
           + (note(esc(money)) if money else "")
           + (diff if m["diff"] else ""))
    _title, text = RC.render(body_md(m), {})
    text = re.sub(r"<h[12][^>]*>.*?</h[12]>", "", text, count=1, flags=re.S) if text.lstrip().startswith("<h") else text   # 제목은 머리 칸이 맡는다
    study = "".join(f'<a class="pm-study" href="{esc(urls.get(doc["study"][k][1], "#"))}">{study_name(doc["study"][k][0])}</a>' for k in m["study"])
    study = f'{tail_h("news", "더 공부하기")}{study}' if study else ""
    refs = f'<div class="pc-text">{RC.render("# 글" + chr(10) + chr(10) + "## 📌 자료 및 출처" + chr(10) + chr(10) + chr(10).join("- " + r for r in m["refs"]), {})[1].replace("border-top:1px dashed #CBD5E1;", "")}</div>'   # 강좌 `자료 및 한계` 와 같은 꼴(점선 없음) — 접지 않음
    spec = spec_card(m, doc["spec_heads"])
    summary = f'<div class="pm-sum">{phrases(MCH.updown(esc(m["one"])))}</div>'   # 한 줄 요약 = 정의 문단 뒤 · 첫 소제목 앞
    main = f'{summary}{spec}<div class="pc-text">{MCH.updown(text)}</div>'
    draft = draft_html(m, spec, summary)
    if draft:
        who = who.replace(diff, "")   # 본문에서 풀어 쓴다
        main = draft
    return (f'<section class="pc-one" data-pc="{esc(m["id"])}"><div class="pm-title">{esc(m["name"])}{by_html(m)}</div>'
            f'{main}{who}{study}'
            f'{refs}</section>')


def body(doc, people, urls):
    by_id = {p["id"]: p for p in people}
    lst = []
    for g in doc["groups"]:
        ms = [m for m in doc["methods"] if m["group"] == g["key"]]   # 묶음 안 = 글 원본에 적은 차례(가까운 투자법끼리 이웃)
        lst.append(f'<div class="pm-g">{esc(g["name"])}</div><p class="pm-gs">{esc(g["say"])}</p>' + "".join(row(m, by_id[m["id"]]) for m in ms))
    ones = "".join(one(m, by_id[m["id"]], doc, urls) for m in doc["methods"])
    return (f'<div class="pc-wrap" data-design="2" style="font-family:var(--report-font);">{MP.CSS}{CSS}<style>{MCH.CSS}</style>'
            f'<p class="pc-top">{esc(doc["top"])}</p><div class="pc-list">{"".join(lst)}</div>{ones}{MP.JS}{BACK_JS}'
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
    page = re.sub(r'(<h3 class="post-title">)[^<]*(</h3>)', lambda m: m.group(1) + TITLE + m.group(2), page, count=1)
    op = '<div class="post-body entry-content">'
    a = page.index(op) + len(op)
    e = page.index('</div><div class="post-share-buttons', a)
    page = page[:a] + MC.CSS + body(doc, people, urls) + page[e:]
    page = re.sub(r"<title>[^<]*</title>", f"<title>{TITLE} — 목업</title>", page, count=1)
    MC.write_out(NAME, page)
    print(f'[methods] {NAME} — 투자법 {len(doc["methods"])} · 묶음 {len(doc["groups"])}')


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
