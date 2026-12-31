"""Newfact 가상 투자자 소개 — 가상의 인물 목업 (2026-12-24, 인물 한 페이지 = 기획 6-1a절 정보 유형).

    python experiments/comments/mock_personas.py   → output/mock_personas.html · output/mock_personas_intro.html

자기소개 글 시험(mock_personas_intro.html): personas.json 에 `intro` 칸이 있는 인물만 — 본인이 격식 있는 자리에서 쓰는 소개 글(합니다체).
기록 칸을 빠짐없이 묶음 글 넷(인사 · 지내는 모습 · 살림 · 투자)에 녹인다. 묶음 제목은 인물마다 다르고(intro.titles), 인생의 고비 · 즐거웠던 순간은 따로 묶지 않고 인사 · 지내는 모습 글 안에 넣는다.

한 파일에 두 화면: 목록(그림 · 별명 · 나이 · 직업 · 사는 곳 · 성격 한 줄 · 투자법 한 줄) → 줄을 누르면 그 인물 한 페이지(#별명).
인물 한 페이지 = 낱낱 칸(나이 · 소득 · 생활비 항목 · 고비 … )은 personas.json 에 기록으로만 두고, 화면은 묶음 글 넷으로 —
이런 사람(story) · 살아온 길(path_story) · 살림(money 숫자 한 문장 + money_story) · 투자(line + invest + invest_more). 댓글의 이름 · 왕관이 #별명 으로 오는 지금 주소 꼴 그대로.
글 = personas.json 한 곳. 돈 살림은 만들 때 검사한다(check): 소득 − 생활비 − 저축 = 투자에 넣는 돈.
틀 · 그림 · 왕관 = 캐릭터 소개 목업(mock_comments)과 같은 부품. 그림이 아직 없는 인물은 이름 첫 글자 원. 인터넷 · AI 0.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mock_comments as MC  # noqa: E402
from char_intro import CROWN_BIG  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "course"))
import render_course as RC  # noqa: E402  자기소개 글 = 강좌 · 칼럼 글 모양(소제목 아이콘 · 본문 글자)

esc = MC.esc
NAME = "mock_personas.html"
NAME_INTRO = "mock_personas_intro.html"   # 자기소개 글 시험 — intro 칸이 있는 인물만

# 줄바꿈 = 한글은 글자 단위 · 숫자 · 영문은 통째(word-break:normal). 문단 글자 = 지금 소개 페이지(16 / 26)
CSS = """<style>
.pc-wrap,.pc-wrap *{word-break:normal;}
.pc-top{margin:0 0 6px;font-size:16px;line-height:26px;color:#333;}
.pc-row{display:flex;align-items:flex-start;gap:12px;padding:14px 0;border-bottom:1px solid #E2E8F0;color:inherit !important;text-decoration:none !important;-webkit-tap-highlight-color:transparent;}
.pc-list .pc-row:first-child{border-top:1px solid #E2E8F0;margin-top:14px;}
.pc-av{flex:none;width:56px;height:56px;border-radius:50%;overflow:hidden;background:#E8EDF3;display:flex;align-items:center;justify-content:center;font-size:22px;font-weight:700;color:#475569;}
.pc-av img{width:56px;height:56px;transform:scale(1.06);}
.pc-name{flex:1;min-width:0;}
.pc-name b{display:inline-flex;align-items:center;gap:4px;font-size:19px;line-height:28px;color:#111;}
.pc-name small{display:block;font-size:14px;line-height:20px;color:#6B7280;}
.pc-name em{display:block;margin:4px 0 0;font-style:normal;font-size:15px;line-height:22px;color:#333;}
.pc-chip{display:inline-block;margin:6px 0 0;padding:3px 10px;border-radius:6px;background:#F1F5F9;font-size:14px;line-height:20px;font-weight:700;color:#111;}
.pc-one{display:none;}
.pc-one.is-on{display:block;}
.pc-list.is-off,.pc-top.is-off{display:none;}
.pc-back{display:inline-block;margin:0 0 14px;padding:6px 12px;border:1px solid #CBD5E1;border-radius:8px;background:#fff;font:inherit;font-size:14px;line-height:20px;color:#111 !important;text-decoration:none !important;}
.pc-head{display:flex;align-items:center;gap:17px;}
.pc-head-in{padding:10px 0 20px;}   /* 자기소개 글 — 얼굴 위 10 · 아래 20 더함 */
.pc-head .pc-av{width:72px;height:72px;font-size:28px;}
.pc-head .pc-av img{width:72px;height:72px;}
.pc-fic{display:inline-block;margin:0 0 2px;padding:1px 8px;border:1px solid #CBD5E1;border-radius:10px;font-size:12px;line-height:18px;color:#475569;}
.pc-trait{margin:16px 0 0;font-size:18px;line-height:28px;font-weight:700;color:#111;}
.pc-one p.pc-story{margin:12px 0 0;font-size:16px;line-height:26px;color:#333;}
.pc-text{margin:14px 0 0 -6px;}
.pc-scene{margin:0 -14px 16px;}   /* 맨 위 · 좌우 화면 끝까지(시황 글 배너와 같은 꼴) */
.pc-scene img{display:none;width:100%;height:auto;border-radius:0 !important;}
.pc-scene .pc-pick{padding:0 14px;}
body.pc-hero .pr-sticky,body.pc-hero .post-title{border-bottom:0 !important;box-shadow:none !important;}
body.pc-hero .pr-sticky{margin-left:-14px;margin-right:-14px;padding-left:14px;padding-right:14px;}   /* 스크롤할 때 고정 머리 줄의 흰 바탕이 장면 그림 너비(.pc-scene)까지 덮게 */
.pc-scene img.is-on{display:block;}
@media (min-width:901px){.pc-scene{margin-left:0;margin-right:0;}.pc-scene img{border-radius:10px !important;}.pc-scene .pc-pick{padding:0;}body.pc-hero .pr-sticky{margin-left:0;margin-right:0;padding-left:0;padding-right:0;}}   /* PC = 본문 폭 안 · 둥근 모서리 10(시황 배너와 같은 꼴) */
.pc-pick{display:flex;gap:8px;margin:8px 0 0;}
.pc-pick button{min-height:44px;padding:0 16px;border:1px solid #CBD5E1;border-radius:8px;background:#fff;font:inherit;font-size:14px;line-height:20px;color:#111;cursor:pointer;}
.pc-pick button.is-on{border-color:#111;font-weight:700;}
.pc-h{margin:28px 0 0;font-size:16px;line-height:24px;font-weight:700;color:#111;}
.pc-slot{margin:8px 0 0;padding:14px;border:1px dashed #94A3B8;border-radius:10px;font-size:14px;line-height:20px;color:#6B7280;}
</style>"""

JS = """<script>
(function(){
  function show(){
    var id=decodeURIComponent((location.hash||'').slice(1));
    var ones=document.querySelectorAll('.pc-one'),one=null;   /* id 대신 data-pc — 브라우저가 #별명 자리로 스스로 내려가 고정 머리 줄에 맨 위가 가리지 않게 */
    for(var i=0;i<ones.length;i++){if(id&&ones[i].getAttribute('data-pc')===id)one=ones[i];}
    for(i=0;i<ones.length;i++)ones[i].classList.toggle('is-on',ones[i]===one);
    var on=!!(one&&one.classList.contains('pc-one'));
    document.querySelector('.pc-list').classList.toggle('is-off',on);
    document.querySelector('.pc-top').classList.toggle('is-off',on);
    document.body.classList.toggle('pc-hero',!!(on&&one.querySelector('.pc-scene')));   /* 장면 그림이 맨 위에 오는 인물 페이지 = 머리 줄 구분선 없음 */
    if(on||!id)window.scrollTo(0,0);
  }
  window.addEventListener('hashchange',show);show();
  document.addEventListener('click',function(e){
    var b=e.target.closest&&e.target.closest('.pc-pick button');if(!b)return;
    var box=b.closest('.pc-scene'),k=+b.getAttribute('data-i');
    var im=box.querySelectorAll('img'),bt=box.querySelectorAll('.pc-pick button');
    for(var i=0;i<im.length;i++){im[i].classList.toggle('is-on',i===k);bt[i].classList.toggle('is-on',i===k);}
  });
})();
</script>"""


def load():
    with open(os.path.join(HERE, "personas.json"), encoding="utf-8") as f:
        return json.load(f)


def man(v):
    """만 원 단위 수 → `480만원` · `1억 2,000만원` · `0원` (금액은 `원` 을 붙여 쓴다)."""
    v = int(v)
    if v == 0:
        return "0원"
    eok, rest = divmod(v, 10000)
    return (f"{eok}억 " if eok else "") + (f"{rest:,}만원" if rest else "원")


def check_money(doc):
    """돈 살림 셈 — 소득 − 생활비 − 저축 = 투자에 넣는 돈. 어긋난 인물 이름 목록(비면 통과)."""
    bad = []
    for p in doc["people"]:
        m = p["money"]
        living = sum(a for _, a in m["living"])
        saving = sum(a for _, a in m["saving"])
        if m["income"] - living - saving != m["invest"] or min(living, saving, m["invest"]) < 0:
            bad.append(f'{p["name"]}: {m["income"]} − {living} − {saving} ≠ {m["invest"]}')
    return bad


KNOW = {1: "왕초보", 2: "초보", 3: "중간", 4: "잘 앎", 5: "아주 잘 앎"}   # 투자 지식(personas.json know) — 주식 경험 햇수와 따로 간다(오래 했어도 초보인 인물이 있다)


def level(p):
    """`주식 경험 2년 · 투자 지식 왕초보` — 머리 줄 둘째 줄."""
    y = p["exp_years"]
    return f'주식 경험 {f"{y}년" if y else "1년이 안 됨"} · 투자 지식 {KNOW[p["know"]]}'


def persona_avatar(p):
    """그림이 있으면 캐릭터 그림, 아직 없으면 이름 첫 글자 원."""
    if p.get("avatar"):
        return f'<div class="pc-av"><img src="{MC.ava_src(p["avatar"])}" alt="" width="56" height="56"></div>'
    return f'<div class="pc-av" aria-hidden="true">{esc(p["name"][0])}</div>'


def money_line(m):
    """돈 살림 숫자 한 문단 — 소득(학생은 label = 용돈) · 생활비 · 저축 · 투자에 넣는 돈(기록 칸 money 에서 만든다, 셈은 check_money 가 본다)."""
    per = "한 해" if m["unit"] == "연" else "한 달"
    living, saving = sum(a for _, a in m["living"]), sum(a for _, a in m["saving"])
    tail = f'남는 {man(m["invest"])}을 투자에 넣어요.' if m["invest"] else "투자에 새로 넣는 돈은 없어요."
    save = f"{man(living)}을 쓰고 {man(saving)}을 저축해요." if saving else f"{man(living)}을 쓰고 저축은 하지 않아요."
    return f'{per} {m.get("label", "소득")}은 {man(m["income"])}이에요. {save} {tail}'


def row(p):
    """목록 한 줄 — 누르면 그 인물 한 페이지."""
    return (f'<a class="pc-row" href="#{esc(p["name"])}">{persona_avatar(p)}<div class="pc-name"><b>{esc(p["name"])}{CROWN_BIG}</b>'
            f'<small>{p["age"]}세 · {esc(p["job"])} · {esc(p["home"])}</small><small>{level(p)}</small><em>{esc(p["trait"])}</em>'
            f'<span class="pc-chip">{esc(p["line"])}</span></div></a>')


def one(p):
    """인물 한 페이지 — 낱낱 칸은 기록으로만 두고, 화면은 묶음 글 넷(이런 사람 · 살아온 길 · 살림 · 투자) + 성적 자리."""
    head = (f'<div class="pc-head">{persona_avatar(p)}<div class="pc-name"><span class="pc-fic">가상의 인물</span><br><b>{esc(p["name"])}{CROWN_BIG}</b>'
            f'<small>{p["age"]}세 · {esc(p["job"])} · {esc(p["home"])}</small><small>{level(p)}</small></div></div>')
    slot = '<div class="pc-slot">모의투자 수익률 · 같은 기간 지수 · 보유 종목 · 최근 거래 — 정산 코드를 만든 뒤 이 자리에 (목업 자리 표시)</div>'
    return (f'<section class="pc-one" data-pc="{esc(p["name"])}"><a class="pc-back" href="#">‹ 가상 투자자 목록</a>{head}'
            f'<div class="pc-trait">{esc(p["trait"])}</div><p class="pc-story">{esc(p["story"])}</p>'
            f'<div class="pc-h">살아온 길</div><p class="pc-story">{esc(p["path_story"])}</p>'
            f'<div class="pc-h">살림</div><p class="pc-story">{esc(money_line(p["money"]))} {esc(p["money_story"])}</p>'
            f'<div class="pc-h">투자</div><div class="pc-chip">{esc(p["line"])}</div>'
            f'<p class="pc-story">{esc(p["invest"])} {esc(p["invest_more"])}</p>'
            f'<div class="pc-h">모의투자 성적</div>{slot}</section>')


def level_intro(p):
    """자기소개 글 머리 둘째 줄 — 경험이 없으면 `주식은 이번이 처음`."""
    y = p["exp_years"]
    return f'{f"주식 경험 {y}년" if y else "주식은 이번이 처음"} · 투자 지식 {KNOW[p["know"]]}'


def money_line_intro(m):
    """자기소개 글의 살림 숫자 문장 — 소득 · 생활비 항목마다 · 저축 항목마다 · 투자에 넣는 금액(기록 칸 money 에서 만든다)."""
    per = "한 해" if m["unit"] == "연" else "한 달"
    living = ", ".join(f"{k}에 {man(a)}" for k, a in m["living"])
    saving = ", ".join(f"{k}에 {man(a)}" for k, a in m["saving"])
    save = f"{saving}을 저축하고" if saving else "저축은 따로 하지 않고"
    tail = f'남는 {man(m["invest"])}을 투자에 넣습니다.' if m["invest"] else "투자에 새로 넣는 금액은 없습니다."
    return f'{per} {m.get("label", "소득")}은 {man(m["income"])}입니다. {living}을 씁니다. {save}, {tail}'


def head_intro(p):
    """자기소개 글 머리 — 나이 · 성별 · 직업 · 사는 곳 / 주식 경험 · 투자 지식 (목록 줄 · 인물 페이지가 같이 쓴다)."""
    return (f'<small>{p["age"]}세 · {esc(p["sex"])} · {esc(p["job"])} · {esc(p["home"])}</small>'
            f'<small>{level_intro(p)}</small>')


def row_intro(p):
    """자기소개 글 목록 한 줄."""
    t = p["intro"]
    chip = f'<span class="pc-chip">{esc(t["line"])}</span>' if t.get("line") else ""   # 투자법 한 줄 — 투자법이 정해진 인물만
    return (f'<a class="pc-row" href="#{esc(p["name"])}">{persona_avatar(p)}<div class="pc-name"><b>{esc(p["name"])}{CROWN_BIG}</b>'
            f'{head_intro(p)}<em>{esc(t["trait"])}</em>{chip}</div></a>')


INTRO_PARTS = [("life", "🧭", "이렇게 지냅니다"), ("money", "💰", "한 달은 이렇게 씁니다"), ("invest", "📈", "투자는 이렇게 합니다")]   # 묶음 · 기본 아이콘 · 기본 제목


INVEST_LATER = "(목업 안내) 투자 묶음은 투자법 30가지가 정해진 뒤에 씁니다."   # intro.invest 가 없는 인물


def intro_md(p):
    """자기소개 글 → 강좌 초안 문법(## 아이콘 제목 · 문단 · 중요한 문장 굵게 intro.bold, 형광펜은 쓰지 않는다). 제목 · 아이콘은 인물마다(intro.titles · intro.icons), 투자 묶음 제목만 모두 같다.
    글 안 빈 줄(\n\n) = 문단 나눔. 살림 숫자 문장은 money 기록에서 만들어 살림 묶음 첫 문단으로."""
    t = p["intro"]
    ti, ic = t.get("titles", {}), t.get("icons", {})
    out = [f'# {p["name"]}', "", t["hello"]]
    for key, icon, title in INTRO_PARTS:
        out += ["", f"## {ic.get(key, icon)} {ti.get(key, title)}", ""]
        if key == "money":
            out += [money_line_intro(p["money"]), ""]
        out.append(t.get(key) or INVEST_LATER)
    text = "\n".join(out)
    for x in t.get("bold", []):   # 중요한 문장 = 굵게
        if text.count(x) != 1:
            sys.exit(f'[personas] {p["name"]} 굵게 할 문장이 글에 {text.count(x)}번: {x}')
        text = text.replace(x, f"**{x}**")
    return text


def scene_html(p):
    """인물 페이지 맨 위 장면 그림(좌우 화면 끝까지) — intro.scenes(output/personas/ 아래 파일). 둘 이상이면 시안 고르기 단추(A안 · B안 — 목업 전용)."""
    sc = p["intro"].get("scenes") or []
    if not sc:
        return ""
    imgs = "".join(f'<img src="personas/{esc(x)}" alt="" class="{"is-on" if i == 0 else ""}">' for i, x in enumerate(sc))
    pick = ('<div class="pc-pick">' + "".join(f'<button type="button" class="{"is-on" if i == 0 else ""}" data-i="{i}">{chr(65 + i)}안</button>' for i in range(len(sc))) + "</div>") if len(sc) > 1 else ""
    return f'<div class="pc-scene">{imgs}{pick}</div>'


def one_intro(p):
    """자기소개 글 한 페이지 — 맨 위 장면 그림 + 머리(그림 · 이름 · 나이 · 성별 · 직업 · 사는 곳) + 강좌 글 모양 본문(기록 칸 전부를 묶음 글 넷에) + 성적 자리."""
    head = (f'<div class="pc-head pc-head-in">{persona_avatar(p)}<div class="pc-name">'
            f'<b>{esc(p["name"])}{CROWN_BIG}</b>{head_intro(p)}</div></div>')
    slot = '<div class="pc-slot">모의투자 수익률 · 같은 기간 지수 · 보유 종목 · 최근 거래 — 정산 코드를 만든 뒤 이 자리에 (목업 자리 표시)</div>'
    _title, text = RC.render(intro_md(p), {})
    return (f'<section class="pc-one" data-pc="{esc(p["name"])}">{scene_html(p)}{head}'
            f'<div class="pc-text">{text}</div>'
            f'<div class="pc-h">모의투자 성적</div>{slot}</section>')


def body(doc, intro=False):
    ppl = sorted(doc["people"], key=lambda p: p["age"])   # 목록 = 나이 순(어린 사람부터)
    if intro:
        ppl = [p for p in ppl if p.get("intro")]
    top, row_f, one_f = (doc["intro_top"], row_intro, one_intro) if intro else (doc["top"], row, one)
    return (f'<div class="pc-wrap" data-design="2" style="font-family:var(--report-font);">{CSS}'
            f'<p class="pc-top">{esc(top)}</p><div class="pc-list">' + "".join(row_f(p) for p in ppl) + "</div>"
            + "".join(one_f(p) for p in ppl) + JS
            + '<style>.post-shell .post-nav,.post-shell.ends-text .post-nav{border-bottom:0 !important;}</style></div>')


def build(doc, name, title, intro=False):
    page = open(MC.BASE, encoding="utf-8").read()
    page = re.sub(r'(<h3 class="post-title">)[^<]*(</h3>)', lambda m: m.group(1) + "Newfact 가상 투자자" + m.group(2), page, count=1)
    op = '<div class="post-body entry-content">'
    a = page.index(op) + len(op)
    e = page.index('</div><div class="post-share-buttons', a)
    page = page[:a] + MC.CSS + body(doc, intro) + page[e:]
    page = re.sub(r"<title>[^<]*</title>", f"<title>{title}</title>", page, count=1)
    MC.write_out(name, page)


def main():
    doc = load()
    bad = check_money(doc)
    if bad:
        print("[personas] 돈 살림 셈이 안 맞음:\n  " + "\n  ".join(bad))
        sys.exit(1)
    build(doc, NAME, "Newfact 가상 투자자 인물 카드 — 목업")
    build(doc, NAME_INTRO, "Newfact 가상 투자자 자기소개 글 시험 — 목업", intro=True)
    ppl = doc["people"]
    print(f"[personas] {NAME} — {len(ppl)}명 · 남 {sum(p['sex'] == '남' for p in ppl)} 여 {sum(p['sex'] == '여' for p in ppl)}"
          f" · 그림 없음 {sum(not p.get('avatar') for p in ppl)}명 · 돈 살림 셈 {len(ppl)}명 통과"
          f" · 자기소개 글 {sum(bool(p.get('intro')) for p in ppl)}명")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
