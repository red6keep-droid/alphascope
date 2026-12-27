"""Newfact 시장의 투자법들(Newfact 가상 투자자 30명이 쓰는 투자법 30가지 소개) — 목업 (2026-12-24).

    python experiments/comments/mock_methods.py   → output/mock_methods.html

한 파일에 두 화면: 목록(맨 위 그림 · 머리 글 · 묶음 셋 · 투자법 30개 — 시안 A = 투자법 그림 두 칸씩 · B = 네모 그림 한 줄씩 · 지금 = 가상 투자자 얼굴) → 줄을 누르면 투자법 한 페이지(#Newfact 가상 투자자 id).
투자법 한 페이지 = 30개 모두 이어 읽는 글: 정의 문단 → 한 줄 요약 → 어떻게 시작됐을까 → (재는 법) → 어떻게 매수하고 매도할까 → 왜 → 캐릭터 한마디 → 견주어 볼 질문 → 언제, 왜 힘들어질까 → 모의투자에는 이렇게 적용합니다
→ `한눈에 보는 모의투자 규칙` 카드 아홉 칸 → 이 투자법을 쓰는 Newfact 가상 투자자 → 더 공부하기 → 자료 및 출처(강좌 `자료 및 한계` 꼴).
Newfact 가상 투자자의 성적은 싣지 않는다(성적은 Newfact 가상 투자자 페이지 · 순위표).
글 = methods_sample/<id>.md, 이름 · 한 줄 요약 · 규칙 칸 · 출처 = methods.json, 그래프 = method_charts · method_scenes, Newfact 가상 투자자 이름 · 그림 = personas.json, 공부 편 주소 = course/published.json.
틀 · 줄 모양 = Newfact 가상 투자자 인물 목업(mock_personas)과 같은 부품, 본문 = 강좌 글 모양(render_course). 인터넷 · AI 0.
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
import method_scenes  # noqa: E402,F401  (그래프 자료를 MCH.SCENES 에 더한다)
RC = MP.RC

esc = MC.esc
NAME = "mock_methods.html"
TITLE = "시장의 투자법들"
PERSONA_PAGE = "mock_personas_intro.html"   # 자기소개 글 페이지

# 목록 묶음 머리 · Newfact 가상 투자자 줄 · 접기 안 표 — 나머지(줄 · 그림 · 목록 ↔ 한 페이지 바꾸기)는 mock_personas 의 pc- 부품 그대로
CSS = """<style>
.pm-sum,.pm-sum *,[data-course-char],[data-course-char] *{word-break:keep-all !important;}   /* 강조 카드 = 낱말 단위 줄바꿈 */
.pc-text h2,.pc-text h2 span{word-break:keep-all !important;}   /* 소제목도 낱말 단위 */
.pc-text h2 img[width="43"]{position:relative;top:-3px;}   /* 막대 그래프 소제목 아이콘(43px)만 3px 위로 — 글자보다 내려가 보임 */
.pc-one [data-course-char]{flex-direction:row-reverse;}   /* 캐릭터 = 오른쪽 */
.pc-one [data-course-char] > span:last-child{padding-left:8px;}
.pc-text p,.pm-cr p,.mc-c span{word-break:normal !important;}   /* 본문 · 규칙 카드 · 그래프 설명 = 글자 단위 줄바꿈 */
.pm-g{margin:36px 0 0;font-size:19px;line-height:28px;font-weight:700;color:#111;}
.pm-g:first-of-type{margin-top:24px;}
.pm-gs{margin:4px 0 0;font-size:15px;line-height:22px;color:#6B7280;}
.pm-g + .pm-gs + .pc-row{border-top:1px solid #E2E8F0;margin-top:12px;}
.pm-who{display:block;margin:16px 0 0;padding:0 14px;border:1px solid #E2E8F0;border-radius:10px;color:inherit !important;text-decoration:none !important;-webkit-tap-highlight-color:transparent;}
.pm-wt{display:flex;align-items:center;gap:10px;padding:12px 0;}
.pm-who .pc-av{width:44px;height:44px;font-size:18px;}
.pm-who .pc-av img{width:44px;height:44px;}
.pm-who span{flex:1;min-width:0;font-size:15px;line-height:22px;color:#333;}
.pm-who b{color:#111;}
.pm-wr{display:flex;justify-content:space-between;align-items:center;column-gap:12px;padding:11px 0;border-top:1px solid #E2E8F0;font-size:15px;line-height:22px;}   /* 계좌 정보 — 칸 이름 왼쪽 · 값 오른쪽 한 줄 */
.pm-wr em{flex:none;font-style:normal;color:#6B7280;}
.pm-wr b{text-align:right;font-weight:700;}
.pm-who i{flex:none;font-style:normal;font-size:14px;line-height:20px;color:#6B7280;}
.pm-title{margin:0 0 18px;padding:24px 0 0;font-family:var(--sans);font-size:32px;line-height:42px;font-weight:800;color:#111;word-break:keep-all;}   /* 강좌 글 제목(render_course.title_block)과 같은 글꼴 · 굵기 — 크기만 26 → 32(리포트 글꼴은 800 이 덜 굵게 나온다) */
.pc-list .pc-name b{display:block;word-break:keep-all;}
.pm-hero{display:flex;gap:2px;height:240px;margin:0 -14px 20px;}   /* 목록 맨 위 — 묶음 셋의 그림을 나란히(좌우 화면 끝까지) */
.pm-hero span{flex:1;min-width:0;background-size:cover;background-repeat:no-repeat;}
.pc-top p{margin:0 0 12px;}
.pm-th{flex:none;display:block;width:88px;height:88px;border-radius:10px;background-color:#F1F5F9;background-size:cover;background-repeat:no-repeat;}   /* 투자법 그림에서 잘라 낸 자리 */
.pm-grid{display:grid;grid-template-columns:1fr 1fr;gap:24px 12px;margin:16px 0 0;}
.pm-cell{display:block;min-width:0;color:inherit !important;text-decoration:none !important;-webkit-tap-highlight-color:transparent;}
.pm-cell .pm-th{width:100%;height:auto;aspect-ratio:16/9;background-position:50% 50% !important;}
.pm-cell b{display:block;margin:10px 0 0;font-size:17px;line-height:24px;color:#111;word-break:keep-all;}
.pm-cell em{display:block;margin:4px 0 0;font-style:normal;font-size:15px;line-height:22px;color:#333;}
.pm-view{display:none;}
.pc-list[data-v="a"] .pm-va,.pc-list[data-v="b"] .pm-vb,.pc-list[data-v="now"] .pm-vn{display:block;}
.pm-try{display:flex;gap:8px;margin:0 0 16px;}   /* 시안 고르기 단추 — 목업 전용 */
.pm-try button{flex:1;min-height:44px;padding:0 8px;border:1px solid #CBD5E1;border-radius:8px;background:#fff;font:inherit;font-size:14px;line-height:20px;color:#111;cursor:pointer;}
.pm-try button.is-on{border-color:#111;font-weight:700;}
.pm-by{display:inline-block;margin-right:8px;white-space:nowrap;font-size:13px;line-height:18px;font-weight:400;color:#6B7280;}
.pm-ph{display:inline-block;}   /* 쉼표까지 한 덩이 — 한 줄에 다 들어가면 그대로, 길면 쉼표 뒤에서 줄바꿈 */
.pm-ck{display:flex;align-items:flex-start;gap:8px;padding-left:6px;}
.pm-ck > img{flex:none;margin-top:7px !important;}
.pm-ck > p{flex:1;min-width:0;padding-left:0 !important;}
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
    """목록 한 줄 — Newfact 가상 투자자 그림 · 투자법 이름 · 한 줄 규칙 · Newfact 가상 투자자 이름. 줄 전체가 그 투자법 한 페이지로."""
    return (f'<a class="pc-row" href="#{esc(m["id"])}">{MP.persona_avatar(p)}<div class="pc-name"><b>{esc(m["name"])}{by_html(m)}</b>'
            f'<em>{phrases(MCH.updown(esc(m["one"]), 15))}</em><small>매매 {esc(m["freq"])} · {STOP_TAG[m["stop"]]} · {esc(p["name"])}</small></div></a>')


# 투자법 그림에서 주인공 물건이 있는 가로 자리(%) — thumb = 목록의 네모 그림, hero = 목록 맨 위의 세로로 긴 칸
FOCUS = {"char-25": {"thumb": 79, "hero": 82}, "char-29": {"thumb": 100, "hero": 71}, "char-23": {"thumb": 41, "hero": 50}}


def thumb(m, kind="thumb", cls="pm-th"):
    """투자법 상단 그림(output/methods/<id>.webp)을 잘라 쓴 칸. 그림이 아직 없으면 빈 회색 칸."""
    if not scene_html(m):
        return f'<span class="{cls}"></span>'
    return f'<span class="{cls}" style="background-image:url(methods/{esc(m["id"])}.webp);background-position:{FOCUS.get(m["id"], {}).get(kind, 50)}% 50%;"></span>'


def row_pic(m):
    """B안 한 줄 — 투자법 그림(네모) · 이름 · 한 줄 규칙 · 꼬리표. 가상 투자자 얼굴과 별명은 넣지 않는다."""
    return (f'<a class="pc-row" href="#{esc(m["id"])}">{thumb(m)}<div class="pc-name"><b>{esc(m["name"])}{by_html(m)}</b>'
            f'<em>{MCH.updown(esc(m["one"]), 15)}</em><small>매매 {esc(m["freq"])} · {STOP_TAG[m["stop"]]}</small></div></a>')


def cell_pic(m):
    """A안 한 칸(두 줄로 나란히) — 투자법 그림 전체(16:9) · 이름 · 한 줄 규칙."""
    return f'<a class="pm-cell" href="#{esc(m["id"])}">{thumb(m)}<b>{esc(m["name"])}</b><em>{MCH.updown(esc(m["one"]), 15)}</em></a>'


def top_html(text):
    """머리 글 — 문장은 그대로 두고 세 문단으로 나눈다."""
    for cut in ("투자법마다 같은", "늘 통하는"):
        text = text.replace(" " + cut, "\n" + cut, 1)
    return "".join(f"<p>{esc(x)}</p>" for x in text.split("\n"))


def dress_text(htm):
    """`[v] **제목.** 설명` 문단은 체크 아이콘 + 제목 줄 + 설명 줄."""
    icon = RC.icon_html("✅", "check").replace("vertical-align:-5px;margin-right:4px;", "")
    return re.sub(r"(<p [^>]*>)\[v\] (.*?</(?:strong|b)>)\s*(.*?</p>)", lambda m: f'<div class="pm-ck">{icon}{m.group(1)}{m.group(2)}<br>{m.group(3)}</div>', htm)


SUM_CHAR = {"하락이": "상승이", "상승이": "분석이", "분석이": "하락이"}   # 글 안 캐릭터 카드가 하락이면 요약 카드는 상승이 — 한 페이지에 같은 캐릭터가 두 번 나오지 않게 번갈아
# 요약 카드 포즈 = 묶음이 하는 일: 회사를 견줘 고름 = 견주기 · 상자 · 공책 / 가격 흐름을 따름 = 달려감 · 멈춤 · 깃발 / 나누고 맞춤 = 물 주기 · 방패 · 블록. 돋보기 포즈는 쓰지 않는다(눈이 어긋나 보임)
SUM_POSE = {"value": {"상승이": "견주기", "하락이": "상자", "분석이": "공책"}, "price": {"상승이": "달려감", "하락이": "멈춤", "분석이": "깃발"},
            "alloc": {"상승이": "물주기", "하락이": "방패", "분석이": "블록"}}
# 글 안 한마디 카드 포즈 — 30편이 모두 같지 않게 투자법 차례대로 돌려 쓴다(글 파일은 안 고침)
BODY_POSE = {"상승이": ("말하기", "달력", "올려다봄", "지시봉"), "하락이": ("말하기", "팔짱", "기다림", "지시봉"), "분석이": ("설명", "책", "퍼즐")}
CHAR_FIT = {"상승이": 0.85, "하락이": 0.95}   # 카드 속 캐릭터 크기 — 상승이 15% · 하락이 5% 작게(강좌 기본 113 → 96 · 107)
# 요약 문장에서 색을 넣는 곳(진한 주황 `!!`) — 무엇을 고르는지. 문장은 methods.json `one` 그대로
SUM_KEY = {
    "char-25": "주가가 낮은 회사 열 곳", "char-11": "이익을 많이 남기는 회사", "char-13": "자본을 잘 굴리면서 가격이 낮은 회사 열 곳", "char-04": "매출총이익이 큰 회사",
    "char-27": "매출이 가장 빠르게 느는 회사", "char-19": "이익이 느는 속도에 견줘 주가가 낮은 회사 열 곳", "char-18": "점수를 매겨 높은 회사 열 곳", "char-22": "배당을 많이 주는 회사 열 곳",
    "char-17": "배당을 2년 이어서 늘린 회사", "char-09": "자기 회사 주식을 많이 매수한 회사 열 곳", "char-03": "영업이익이 한 해 전보다 늘어난 회사", "char-12": "5% 넘게 올라간 종목",
    "char-16": "미국 기술 업종의 큰 회사 다섯 곳만", "char-02": "지수보다 가장 많이 앞선 한국 · 미국 다섯 종목씩", "char-08": "200일 평균 위면 주식을 보유", "char-29": "더 많이 상승한 나라의 지수",
    "char-26": "20일 평균이 60일 평균 위로 가면 매수", "char-24": "1년 최고가 바로 아래", "char-28": "다섯 칸을 모두 통과한 종목만", "char-06": "최고가 근처에서 거래량이 붙은 종목",
    "char-07": "자금이 가장 많이 들어온 두 업종", "char-05": "과매도인 종목", "char-15": "주식은 자산의 30%", "char-23": "펀드 둘에 절반",
    "char-30": "한국과 미국의 지수를 절반씩", "char-10": "70%는 지수에", "char-01": "같은 금액을 매수", "char-20": "모자라면 매수하고 넘치면 매도",
    "char-14": "하루 움직임이 가장 작은 열 종목", "char-21": "크게 흔들릴 때는 절반만",
}


def fit_char(htm, name):
    """캐릭터 카드 그림을 CHAR_FIT 만큼 줄인다(정수 px). name = `상승이-말하기` 꼴."""
    base, px = RC.CHAR_PX["line"], round(RC.CHAR_PX["line"] * CHAR_FIT.get(name.split("-")[0], 1))
    return htm.replace(f'width="{base}" height="{base}" style="display:block;width:{base}px;height:{base}px;', f'width="{px}" height="{px}" style="display:block;width:{px}px;height:{px}px;')


def body_char(m):
    """글 안 캐릭터 카드의 캐릭터 이름(상승이 · 하락이 · 분석이). 없으면 빈 글."""
    with open(os.path.join(HERE, "methods_sample", f'{m["id"]}.md'), encoding="utf-8") as f:
        used = re.search(r"^> \{(상승이|하락이|분석이)", f.read(), re.M)
    return used.group(1) if used else ""


def sum_card(m):
    """한 줄 요약 카드 — 글 안 캐릭터 카드(`> {캐릭터}`)와 같은 꼴. 캐릭터는 그 글의 카드와 다른 것(SUM_CHAR) · 포즈는 묶음대로(SUM_POSE) · 색 넣는 곳 = SUM_KEY."""
    who = SUM_CHAR.get(body_char(m), "상승이")
    key = SUM_KEY[m["id"]]
    text = m["one"].replace(key, f"!!{key}!!", 1)
    name = who + "-" + SUM_POSE[m["group"]][who]
    return f'<div class="pc-text pm-sum">{fit_char(MCH.updown(RC.render("# 글" + chr(10) + chr(10) + "> {" + name + "} " + text, {})[1]), name)}</div>'


def draft_html(m, spec, summary, turn=0):
    """이어 읽는 글(methods_sample/<id>.md) — 30개 모두. `[[그림:이름]]` = method_charts 의 그래프, `[[규칙]]` = 여덟 칸 표 카드."""
    path = os.path.join(HERE, "methods_sample", f'{m["id"]}.md')
    with open(path, encoding="utf-8") as f:
        parts = re.split(r"\[\[(.+?)\]\]", f.read().replace("\n## ", "\n[[요약]]\n\n## ", 1))
    out = []
    for i, x in enumerate(parts):
        if i % 2:
            out.append(spec if x == "규칙" else summary if x == "요약" else MCH.SCENES[x.split(":", 1)[1]]())
        elif x.strip():
            who = body_char(m)
            name = who + "-" + BODY_POSE[who][turn % len(BODY_POSE[who])] if who else ""
            x = re.sub(r"^> \{(상승이|하락이|분석이)-[^}]+\}", "> {" + name + "}", x, flags=re.M)   # 한마디 카드 포즈를 차례대로 돌려 씀
            out.append(f'<div class="pc-text">{fit_char(MCH.updown(dress_text(RC.render("# 글" + chr(10) + chr(10) + x.strip(), {})[1])), name)}</div>')
    return "".join(out)


# 아홉 칸 앞 원형 아이콘(design_kit.ICON_GLYPHS) — 칸 차례대로. 바탕 · 그림 색 = 시황 해설 주황 카드 아이콘과 같은 값
SPEC_ICONS = ("building", "calendar", "pie", "target", "trend_down", "clock", "volume", "won", "pulse")
ICON_BG, ICON_INK = "#FED7AA", "#C2410C"


def study_name(t):
    """`과정 N편 — 제목` → 제목만 굵게."""
    no, dash, name = t.partition(" — ")
    return f"{esc(no)}{dash}<b>{esc(name)}</b>" if dash else esc(t)


def spec_card(m, heads):
    """`한눈에 보는 모의투자 규칙` 카드 — 주황 강조 카드."""
    split = lambda xs: [y for i, x in enumerate(xs) for y in (x.split(" · ") if i == 5 else [x])]   # noqa: E731  # `보유 기간 · 매매 횟수` 는 두 줄로 나눠 한 줄에 하나씩
    rows = "".join(f'<div class="pm-cr">{dk.soft_icon(ic, bg=ICON_BG, ink=ICON_INK)}<div><b>{esc(h)}</b><p>{MCH.updown(esc(v), 16)}</p></div></div>' for ic, h, v in zip(SPEC_ICONS, split(heads), split(m["spec"])))
    return f'<div class="pm-card"><div class="pm-ct">한눈에 보는 모의투자 규칙</div>{rows}</div>'


BACK_JS = """<script>
document.addEventListener('click',function(e){   /* 머리 줄 화살표 = 투자법 페이지에서는 목록으로 */
  if(e.target.closest&&e.target.closest('.pr-back')&&document.querySelector('.pc-one.is-on')){e.preventDefault();e.stopImmediatePropagation();location.hash='';}
},true);
(function(){   /* 목록도 그림이 맨 위 — 머리 줄 구분선 없음 */
  function hero(){if(!document.querySelector('.pc-one.is-on'))document.body.classList.add('pc-hero');}
  window.addEventListener('hashchange',hero);hero();
  document.addEventListener('click',function(e){   /* 시안 고르기 — 목업 전용 */
    var b=e.target.closest&&e.target.closest('.pm-try button');if(!b)return;
    document.querySelector('.pc-list').setAttribute('data-v',b.getAttribute('data-v'));
    var bs=document.querySelectorAll('.pm-try button');for(var i=0;i<bs.length;i++)bs[i].classList.toggle('is-on',bs[i]===b);
  });
})();
</script>"""


def tail_h(icon, text):
    """글 끝 구획 제목 — 주간 시황 회색 구획과 같은 강조형 아이콘(회색 네모 · 흰 그림)."""
    return f'<div class="pm-h">{dk.solid_icon(icon, "#6B7280")}<span>{text}</span></div>'


def scene_html(m):
    """투자법 페이지 맨 위 그림(좌우 화면 끝까지 · 인물 페이지 장면 그림과 같은 틀) — output/methods/<id>.webp 가 있는 투자법만."""
    if not os.path.exists(os.path.join(HERE, "output", "methods", f'{m["id"]}.webp')):
        return ""
    return f'<div class="pc-scene"><img src="methods/{esc(m["id"])}.webp" alt="" class="is-on"></div>'


def one(m, p, doc, urls, turn=0):
    """투자법 한 페이지. turn = 같은 캐릭터의 한마디 카드 가운데 몇 번째인지(BODY_POSE 를 돌려 쓰는 차례)."""
    hold = p["hold"]
    won = lambda t: t.replace("만 원", "만원").replace("억 원", "억원")   # noqa: E731
    rows = "".join(f'<div class="pm-wr"><em>{k}</em><b>{esc(won(v))}</b></div>' for k, v in (("개인 계좌 시작 금액", hold["start"]), ("추가로 넣는 금액", hold["monthly"])))
    who = (f'{tail_h("person", "이 투자법을 쓰는 Newfact 가상 투자자")}<a class="pm-who" href="{PERSONA_PAGE}#{esc(p["name"])}"><div class="pm-wt">{MP.persona_avatar(p)}'
           f'<span><b>{esc(p["name"])}</b><br>{p["age"]}세 · {esc(p["job"])}</span><i>투자자 보기 ›</i></div>{rows}</a>')
    study = "".join(f'<a class="pm-study" href="{esc(urls.get(doc["study"][k][1], "#"))}">{study_name(doc["study"][k][0])}</a>' for k in m["study"])
    study = f'{tail_h("news", "더 공부하기")}{study}' if study else ""
    refs = f'<div class="pc-text">{RC.render("# 글" + chr(10) + chr(10) + "## 📌 자료 및 출처" + chr(10) + chr(10) + chr(10).join("- " + r for r in m["refs"]), {})[1].replace("border-top:1px dashed #CBD5E1;", "")}</div>'   # 강좌 `자료 및 한계` 와 같은 꼴(점선 없음) — 접지 않음
    spec = spec_card(m, doc["spec_heads"])
    summary = sum_card(m)   # 한 줄 요약 = 정의 문단 뒤 · 첫 소제목 앞
    return (f'<section class="pc-one" data-pc="{esc(m["id"])}">{scene_html(m)}<div class="pm-title">{esc(m["name"])}{by_html(m)}</div>'
            f'{draft_html(m, spec, summary, turn)}{who}{study}'
            f'{refs}</section>')


def body(doc, people, urls):
    by_id = {p["id"]: p for p in people}
    views = {"va": "", "vb": "", "vn": ""}
    for g in doc["groups"]:
        ms = [m for m in doc["methods"] if m["group"] == g["key"]]   # 묶음 안 = 글 원본에 적은 차례(가까운 투자법끼리 이웃)
        head = f'<div class="pm-g">{esc(g["name"])}</div><p class="pm-gs">{esc(g["say"])}</p>'
        views["vb"] += head + "".join(row_pic(m) for m in ms)
        views["va"] += head + f'<div class="pm-grid">{"".join(cell_pic(m) for m in ms)}</div>'
        views["vn"] += head + "".join(row(m, by_id[m["id"]]) for m in ms)
    hero = "".join(thumb(m, "hero", "") for k in ("char-25", "char-29", "char-23") for m in doc["methods"] if m["id"] == k)   # 묶음마다 하나
    pick = "".join(f'<button type="button" data-v="{k}"{" class=is-on" if k == "a" else ""}>{t}</button>' for k, t in (("a", "A안 (추천)"), ("b", "B안"), ("now", "지금")))
    lst = (f'<div class="pm-hero" aria-hidden="true">{hero}</div><div class="pm-try">{pick}</div><div class="pc-top">{top_html(doc["top"])}</div>'
           + "".join(f'<div class="pm-view pm-{k}">{v}</div>' for k, v in views.items()))
    seen, ones = {}, []
    for m in doc["methods"]:
        who = body_char(m)
        ones.append(one(m, by_id[m["id"]], doc, urls, seen.get(who, 0)))
        seen[who] = seen.get(who, 0) + 1
    ones = "".join(ones)
    return (f'<div class="pc-wrap" data-design="2" style="font-family:var(--report-font);">{MP.CSS}{CSS}<style>{MCH.CSS}</style>'
            f'<div class="pc-list" data-v="a">{lst}</div>{ones}{MP.JS}{BACK_JS}'
            '<style>.post-shell .post-nav,.post-shell.ends-text .post-nav{border-bottom:0 !important;}</style></div>')


def check_pairs(doc, people):
    """인물 30명과 투자법이 하나씩 짝인지 · 칸이 비지 않았는지. 어긋난 줄 목록(비면 통과)."""
    ids, bad = {p["id"] for p in people}, []
    got = [m["id"] for m in doc["methods"]]
    if sorted(got) != sorted(ids):
        bad.append(f"짝이 안 맞음: 투자법 {len(got)} · 인물 {len(ids)} · 다른 것 {sorted(set(got) ^ ids)}")
    for m in doc["methods"]:
        for k in ("name", "one"):
            if not m.get(k):
                bad.append(f'{m["id"]}: {k} 빔')
        if not os.path.exists(os.path.join(HERE, "methods_sample", f'{m["id"]}.md')) or not m["refs"] or len(m["spec"]) != len(doc["spec_heads"]) or not all(m["spec"]):
            bad.append(f'{m["id"]}: 글 · 출처 · 규칙 칸')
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
