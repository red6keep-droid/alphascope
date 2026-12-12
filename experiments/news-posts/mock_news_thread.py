"""이어진 사실 목업 — 발행된 Newfact 기사 한 편에 Timeline(이어진 사실) · 같은 기간 주가 선 그래프를 끼워 본다.

화면이 답하는 질문 = "이 일은 어디서 시작해 지금 어디까지 왔고, 그 사이 주가는 어떻게 움직였나".
바탕 = 발행된 기사 본문 그대로(samples/thread_post_lges.html — 블로그 글의 본문 칸을 받아 둔 것, git 제외). 머리 줄 · 제목 · 사진 · 요약 · 본문 · 관련 정보 · 함께 보는 페이지는 손대지 않는다.
더한 것 = ① 맨 위 작은 줄에 재료 종류 라벨 ② 본문 아래 `Timeline`(증시 전망 타임라인과 같은 제목 · 레일 · 마디, 최근 날이 맨 위 — 접힌 채로는 최근 날 하나, 제목 줄 오른쪽 접기 버튼으로 전부)
  ③ 그 아래 선 그래프(dk.trend_card — 종목 · 같은 업종 종목 + 코스피 비교 대상).
값은 손으로 넣은 표본(THREAD) — 틀 확인용. AI 0 · 블로그 쓰기 0, 로컬 HTML 만.

    python experiments/news-posts/mock_news_thread.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "market-commentary"))
import design_kit as dk  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "issue_store"))
import hypo_pages as HP  # noqa: E402  Timeline 제목 · 레일 값 = 증시 전망 타임라인

OUT = os.path.join(HERE, "output")

THREAD = {
    "kind": "사고 · 해킹 · 생산 중단",
    "days": [   # (날짜, [(사실, 낸 곳, 방향)]) — 방향 = 줄마다(손으로 매긴 값. 수집기 direction 은 사건 단위라 줄마다 없다)
        ("12.06", [("새벽 외부 사이버 공격으로 전 세계 생산시설 15곳 가동 중단", "공시", "negative"),
                   ("LG CNS, 일부 계열사 클라우드 PC 침해 의심 접속 차단", "LG CNS", "neutral")]),
        ("12.07", [("15곳 가운데 10곳 가동 재개", "LG에너지솔루션", "positive"),
                   ("경찰 내사 착수", "", "negative"),
                   ("과학기술정보통신부 현장 조사", "", "neutral"),
                   ("개인정보 유출 신고", "", "negative")]),
        ("12.08", [("49시간 만에 13곳 가동, 재개 대부분 완료", "정정 공시", "positive"),
                   ("경찰 정식 수사 전환", "", "negative")]),
        ("12.09", [("87시간 만에 15곳 모두 정상 가동", "LG에너지솔루션", "positive")]),
    ],
    "chart": {   # 종가 — 첫 날 = 사건 앞 마지막 거래일(0 기준), 네이버 일봉
        "title": "12월 4일 종가 대비 등락 (12월 4일 종가 = 0)",
        "labels": ["4일", "7일", "8일", "9일", "10일", "11일"],
        "series": [("LG에너지솔루션", [313000, 304500, 324500, 331500, 338000, 335000]),
                   ("삼성SDI", [455000, 444000, 472500, 461000, 473000, 460000]),
                   ("포스코퓨처엠", [180400, 174500, 187500, 184400, 188500, 183900])],
        "base": ("코스피", [5241.55, 5223.94, 5328.41, 5260.88, 5351.09, 5064.32]),
    },
}

FACT = "color:#333;font-size:16px;line-height:26px;font-weight:400;word-break:normal;overflow-wrap:break-word;"


def tail(by):
    return f' <span style="color:{dk.SUB};font-size:{dk.TINY};white-space:nowrap;">- {dk.esc(by)}</span>' if by else ""


def fact_row(text, by, d):
    label = (" " + dk.dir_box(d, dk.DIR_FACT)) if d else ""
    return f'<span style="display:block;{FACT}margin:0 0 4px;">{dk.esc(text)}{tail(by)}{label}</span>'


DOT = f'<span style="display:block;width:{HP.TL_DOT}px;height:{HP.TL_DOT}px;box-sizing:border-box;border:2px solid {HP.TL_LINE};border-radius:50%;background:#fff;"></span>'
LH = int(dk.LH_CARD.rstrip("px"))
TL_CSS = ('<style>.nf-tl>summary{list-style:none;cursor:pointer;display:block;}.nf-tl>summary::-webkit-details-marker{display:none;}'
          '.nf-tl:not([open]) .nf-tl-seg{border-left-color:transparent !important;}.nf-tl:not([open]) .nf-tl-gap{padding-bottom:0 !important;}</style>')   # 접힌 채 = 최근 날 아래 점선 숨김


def day_block(day, facts, last):
    """타임라인 한 날 = 왼쪽 레일(마디 · 아래 점선) + 오른쪽 날짜 줄 · 사실 줄 — 증시 전망 타임라인(hypo_pages._tl_row)과 같은 레일 폭 · 점 · 점선."""
    rows = "".join(fact_row(*f) for f in facts)
    body = (f'<span style="display:block;font-size:{dk.NAME};line-height:{dk.LH_CARD};color:#111;font-weight:700;">{dk.esc(day)}</span>'
            f'<span class="nf-tl-gap" style="display:block;padding:4px 0 {0 if last else HP.TL_DAY_GAP + 6}px;">{rows}</span>')
    seg = "width:0;" if last else f"width:0;border-left:1px dashed {HP.TL_LINE};"
    rail = (f'<span aria-hidden="true" style="display:flex;flex-direction:column;align-items:center;flex:none;width:{HP.TL_RAIL}px;">'
            f'<span style="display:flex;align-items:center;justify-content:center;height:{LH}px;flex:none;">{DOT}</span>'
            f'<span class="nf-tl-seg" style="{seg}flex:1;min-height:0;"></span></span>')
    return f'<div style="display:flex;align-items:stretch;gap:8px;">{rail}<div style="flex:1;min-width:0;">{body}</div></div>'


TL_FS = 15   # 카드 안 `Newfact Timeline` 제목 = 전망 Timeline 18 보다 작게


def timeline(t, card=False):
    """`Timeline` 제목(오른쪽 접기 버튼) + 최근 날 하나 = 늘 보임, 나머지 날 = 펼치면. 사실이 두 날 넘게 이어질 때만 그린다(하루뿐이면 "").
    card=True = 회색 강조 카드(dk.CARD_DIR neutral) 안에, 접기 버튼 = 카드 바탕을 밝힌 색 · 카드 테두리(dk.fold_btn 규칙)."""
    if len(t["days"]) < 2:
        return ""
    days = [(d, fs[::-1]) for d, fs in t["days"][::-1]]   # 최근 날이 맨 위 · 날 안에서도 최근 사실이 위
    bg, bd = dk.CARD_DIR["neutral"]
    btn = dk.fold_btn(dk.lighten(bg, 0.2), bd) if card else dk.fold_btn()
    title = (HP.timeline_title().replace("Timeline</h2>", f'<span style="font-size:{TL_FS}px;line-height:{dk.LH_CARD};">Newfact Timeline</span></h2>', 1)   # 폰 테마 h2 20px !important 를 피해 안쪽 span 이 크기를 갖는다(관련 정보 제목과 같은 방식)
             if card else HP.timeline_title())
    title = title.replace("</h2>", f'<span style="margin-left:auto;display:inline-flex;">{btn}</span></h2>', 1)
    rows = [day_block(d, fs, i == len(days) - 1) for i, (d, fs) in enumerate(days)]
    if card:
        title = title.replace(f"font-size:{HP.TL_TITLE_FS}px;", f"font-size:{TL_FS}px;", 1).replace(f'width="{HP.TL_TITLE_ICON}" height="{HP.TL_TITLE_ICON}"', 'width="18" height="18"', 1)   # 카드 제목 = 전망 Timeline 18 보다 작게 15
        title = re.sub(r"margin:\d+px 0 \d+px;", "margin:0 0 8px;", title.replace(f"padding-top:{HP.TL_TITLE_GAP}px;", "padding-top:0;", 1), count=1)   # 카드 안 = 구획 제목 위 여백 없이
        return (TL_CSS + f'<div style="background:{bg};border:1px solid {bd};border-radius:10px;padding:14px 14px 16px 8px;margin:26px 0 26px;">'
                f'<details data-acc="1" class="nf-tl" style="margin:0;"><summary>{title}'
                f'<div style="padding:6px {dk.ALIGN_PX}px 0;">{rows[0]}</div></summary>'
                f'<div style="padding:0 {dk.ALIGN_PX}px;">{"".join(rows[1:])}</div></details></div>')
    return (TL_CSS + f'<details data-acc="1" class="nf-tl" style="margin:20px 0 24px;"><summary>{title}'
            f'<div style="padding:6px {dk.ALIGN_PX}px 0;">{rows[0]}</div></summary>'
            f'<div style="padding:0 {dk.ALIGN_PX}px;">{"".join(rows[1:])}</div></details>')


def pct(xs):
    return [round((x / xs[0] - 1) * 100, 2) for x in xs]


def price_chart(c):
    """같은 기간 선 그래프(dk.trend_card) — 종목 · 같은 업종 종목 = 색 선, 지수 = 비교 대상(회색). 주간 시황 누적 등락 그래프와 같은 꼴."""
    ss = [(n, pct(xs), dk.CHART_SERIES[i], "solid") for i, (n, xs) in enumerate(c["series"])]
    ss.append((c["base"][0], pct(c["base"][1]), dk.CHART_CMP, "dash"))
    html = dk.trend_card(c["title"], c["labels"], ss, lambda v: f"{v:+.1f}%".replace("-", "−"), ends_only=True)
    html = html.replace(f"margin:0 {dk.CHART_CARD_X}px;", "margin:0;", 1)   # 기사 안 = 관련 정보 · Timeline 카드와 같은 폭(공용 그래프는 양쪽 5 넓게)
    t = '<span style="display:block;font-weight:700;color:#111;font-size:16px;line-height:24px;margin:0 0 4px;">'
    assert html.count(t) == 1
    html = html.replace(t, t.replace("font-weight:700;", "font-weight:400;text-align:right;"), 1)   # 기사 안 그래프 제목 = 굵기 없이 오른쪽 정렬(공통 규칙)
    return re.sub(r'color:#111;">([+−])', lambda m: f'color:{dk.UP if m.group(1) == "+" else dk.DOWN};">{m.group(1)}', html)   # 끝 값 숫자 = 상승 빨강 · 하락 파랑(공용은 검정)


TITLE_MARK = '<span style="display:block;font-size:26px;line-height:38px;">'
POST = os.path.join(HERE, "samples", "thread_post_lges.html")   # 발행된 기사 본문 칸(www.newfact.app/2026/12/lg-energy-solution-resumes-global-plants.html)


REL_INK = "#7C3AED"   # 발행 기사 관련 정보 제목 색(보라) — 기사 다시 짜기에서는 기본 색으로


def plain_related(post):
    """관련 정보 제목 = 기본 색 — 글자 #111, 아이콘 네모 = Timeline 제목 아이콘과 같은 회색(#6B7280). 보라 쓰지 않음(사용자 12-12)."""
    i = post.index("관련 정보</span>")
    j = post.rindex("<h2", 0, i)
    h = post[j:i].replace(f"color:{REL_INK};", "color:#111;", 1).replace(f"background:{REL_INK};", "background:#6B7280;", 1)
    return post[:j] + h + post[i:]


MONEY = re.compile(r"\d[\d,.]*\s?(?:조|억|만)(?:\s?\d[\d,.]*\s?(?:억|만))*\s?원")


def money_title(t):
    """제목 속 금액 = `3조 2,222억 원` 처럼 숫자와 단위를 띄어 쓰고, 금액 가운데서 줄을 바꾸지 않는다(공통 규칙)."""
    def one(m):
        x = re.sub(r"(조|억|만)\s?(?=\d)", r"\1 ", m.group(0))
        x = re.sub(r"\s?원$", " 원", x)
        return f'<span style="white-space:nowrap;">{x}</span>'
    return MONEY.sub(one, t)


def keep_title(post):
    """기사 제목(26px) = 단어로 줄바꿈 — 테마 규칙보다 앞서게 !important. 금액은 한 덩어리(money_title)."""
    i = post.index(TITLE_MARK) + len(TITLE_MARK)
    j = post.index("</span>", i)
    post = post[:i] + money_title(post[i:j]) + post[j:]
    return post.replace("word-break:keep-all;\">", "word-break:keep-all !important;\">").replace(TITLE_MARK, TITLE_MARK.replace('line-height:38px;"', 'line-height:38px;word-break:keep-all !important;"'), 1)


def build(t, card=False, label=True):
    post = open(POST, encoding="utf-8").read()
    mark = '<span style="display:block;font-size:26px;line-height:38px;">'   # 제목 바로 위에 재료 종류 라벨(맨 위 작은 줄은 테마가 머리 줄로 옮겨 가 자리가 없다)
    assert post.count(mark) == 1
    if label:
        post = post.replace(mark, f'<span style="display:block;margin:0 0 8px;line-height:1;font-weight:400;">{dk.pill(t["kind"], bare=True)}</span>' + mark, 1)
    i = post.index("관련 정보</span>")
    i = post.rindex("<h2", 0, i)   # 본문 끝 ~ `관련 정보` 사이에 끼운다
    chart = f'<div style="margin:0 0 8px;">{price_chart(t["chart"])}</div>'
    return plain_related(keep_title(post[:i] + timeline(t, card) + chart + post[i:]))


P = '<p style="margin:0 0 14px;padding:0 0 0 6px;word-break:normal;">'   # 기사 본문 문단과 같은 꼴
B = '<b style="font-weight:700;color:#111;">'

LEAD_SLACK = (int(dk.LH_BODY.rstrip("px")) - int(dk.BODY.rstrip("px"))) // 2   # 본문 행간 35 · 글자 19 → 글줄 위아래 빈 곳 8
HEAD_TOP = 30   # 소제목 위 = 보이는 여백 30. 앞 문단 아래 여백(18)과 margin 이 겹쳐 큰 쪽만 남는다 — 더하지 않고 이 값이 곧 보이는 여백
HEAD = f"display:block;color:#111;font-size:{dk.BODY};line-height:{dk.LH_BODY};font-weight:700;word-break:keep-all !important;"   # 본문 문단과 같은 글자 크기 · 행간, 단어로 줄바꿈(테마 규칙보다 앞서게 !important)
PURPLE = "#5012BB"   # 기사 본문 강조 글씨와 같은 보라
TRI = dk.tri_px(19)   # 본문 19px 옆 ▲ · ▼


def _col(word, num=""):
    up = word == "상승"
    return (f'<span style="color:{dk.UP if up else dk.DOWN};white-space:nowrap;"><span style="font-size:{TRI}px;vertical-align:1px;">{"▲" if up else "▼"}</span>'
            f'&nbsp;{num}{word}</span>')


def mv(x):
    """본문 문장 꾸밈 — `==말==` = 보라 강조(기사 본문과 같음), `n% 상승 · 하락` 과 맨 `상승 · 하락` = ▲ 빨강 · ▼ 파랑."""
    x = re.sub(r"==(.+?)==", lambda m: f'<span style="color:{PURPLE};">{m.group(1)}</span>', x)
    parts = re.split(r"(\d[\d,.]*% (?:상승|하락))", x)   # 숫자 붙은 것 먼저, 남은 맨 낱말은 그 밖에서만
    out = []
    for i, part in enumerate(parts):
        if i % 2:
            num, word = part.rsplit(" ", 1)
            out.append(_col(word, num + " "))
        else:
            out.append(re.sub(r"(?<![팩덜더])(상승|하락)(?=[했한하])", lambda m: _col(m.group(1)), part))
    return "".join(out)


def ipara(icon, x, chart="", first=False):
    """그 기사에만 있는 문단 = 굵은 첫 문장 한 줄(아이콘 없음), 줄을 바꿔 나머지 문장. icon 은 쓰지 않는다(사용자 12-12 — 회색 원 아이콘 뺌).
    chart = 그 문장이 설명하는 그래프(제목 있음) — 첫 문장과 나머지 문장 사이에.
    first = Timeline 카드 바로 아래 — 카드는 테두리에서 끝나고 문단은 글줄 아래 행간 여백(8)이 있으니 8 더해 눈에 같은 간격으로."""
    head, body = x.split("</b> ", 1)
    h = (f'<div style="margin:{HEAD_TOP + (LEAD_SLACK if first else 0)}px 0 0;padding:0 0 0 6px;">'
         f'<span style="{HEAD}">{mv(head[len(B):])}</span></div>')
    pp = P.replace("0 0 14px", "0 0 18px")
    if not chart:
        return h + pp + mv(body) + "</p>"
    one, rest = split_first(body)   # 공통 규칙 — 첫 문장 → 그래프 → 나머지 문장
    return h + pp + mv(one) + "</p>" + f'<div style="margin:0 0 14px;">{chart}</div>' + (pp + mv(rest) + "</p>" if rest else "")




COL_HEAD = ('<h2 data-col-head="1" style="scroll-margin-top:72px;display:flex;align-items:flex-start;gap:10px;margin:55px 0 16px;font-size:22px;line-height:32px;font-weight:700;color:#111;word-break:keep-all !important;padding-left:6px;">'
            '<span style="flex:none;display:flex;align-items:center;height:26px;height:1lh;margin:2px 0;">{icon}</span>'
            '<span style="word-break:keep-all !important;margin:2px 0;">{text}</span></h2>')   # = 칼럼 소제목(future-diary 칼럼 h2 · 회색 원 30 아이콘) 그대로
COL_P = '<p style="font-size:19px;line-height:35px;color:#333;margin:0 0 16px;word-break:keep-all;padding-left:6px;">'   # = 칼럼 본문 문단


def col_para(icon, x, chart=""):
    """칼럼 꼴 문단 — 굵은 첫 문장을 칼럼 소제목(회색 원 아이콘)으로, 나머지 = 칼럼 본문 문단."""
    head, body = x.split("</b> ", 1)
    h = COL_HEAD.format(icon=dk.soft_icon(icon, 30), text=mv(head[len(B):]))
    if not chart:
        return h + COL_P + mv(body) + "</p>"
    first, rest = split_first(body)   # 공통 규칙 — 그래프가 있는 문단 = 소제목 → 첫 문장 → 그래프 → 나머지 문장
    return h + COL_P + mv(first) + "</p>" + f'<div style="margin:0 0 16px;">{chart}</div>' + (COL_P + mv(rest) + "</p>" if rest else "")


def split_first(body):
    """본문 첫 문장과 나머지 — 문장 끝 = `다.` 뒤 빈칸."""
    m = re.search(r"다\. ", body)
    return (body[:m.end() - 1], body[m.end():]) if m else (body, "")


# 칼럼과 같은 페이지 규칙 — 제목 = 칼럼 맨 위 제목(26 · 행간 36 · 굵기 800), 머리 줄 아래 구분선 = 맨 위에선 없고 스크롤하면 나옴
COL_TITLE = ('<style>body:has([data-headline]) .pr-sticky{border-bottom:1px solid transparent !important;}'
             'body.col-scrolled:has([data-headline]) .pr-sticky{border-bottom-color:#E2E8F0 !important;}'
             '@media (max-width:680px){.post-body h2[data-col-head][data-h2-loose]{line-height:28px !important;}}</style>'
             "<script>(function(){function f(){document.body.classList.toggle('col-scrolled',(window.scrollY||document.documentElement.scrollTop||0)>0);}"
             "window.addEventListener('scroll',f,{passive:true});f();"
             # 칼럼과 같음 — 폰에서 두 줄 넘게 감기는 소제목 = 행간 26 → 28(한 줄 소제목은 26). 칼럼 꼴 소제목에만
             "function lo(){var hs=document.querySelectorAll('h2[data-col-head]');for(var i=0;i<hs.length;i++){var h=hs[i],t=h.lastElementChild;if(!t)continue;"
             "var lh=parseFloat(getComputedStyle(t).lineHeight)||26;h.toggleAttribute('data-h2-loose',t.getBoundingClientRect().height>lh*1.5);}}"
             "document.addEventListener('DOMContentLoaded',lo);window.addEventListener('load',lo);window.addEventListener('resize',lo);"
             "if(document.fonts&&document.fonts.ready)document.fonts.ready.then(lo);})();</script>")


def col_title(post):
    assert post.count('<span style="display:block;font-size:26px;line-height:38px;') == 1   # 기사 제목 칸(keep_title 뒤 꼴)
    return COL_TITLE + post.replace('<span style="display:block;font-size:26px;line-height:38px;', '<span style="display:block;font-size:26px;line-height:36px;font-weight:800;font-family:\'AS Num\',\'Noto Sans KR\',\'Noto Sans\',system-ui,-apple-system,\'Segoe UI\',sans-serif;', 1)   # 글꼴까지 칼럼 제목과 같게


def with_dir(post, d):
    """제목 위에 기사 방향 라벨(상승팩트 · 하락팩트 · 중립 — 오늘의 Newfact 와 같은 상자). 값 = 사실 파일의 그 사건 direction."""
    assert post.count(TITLE_MARK) == 1
    return post.replace(TITLE_MARK, f'<span style="display:block;margin:0 0 8px;line-height:1;font-weight:400;">{dk.dir_box(d, dk.DIR_FACT)}</span>' + TITLE_MARK, 1)


ALL = [   # 전부 쏟아낸 판 — 이 기사에서 답이 나온 것을 문단으로. ("chart" = 그 자리에 선 그래프)
    f"{B}가동은 사흘에 걸쳐 돌아왔습니다.</b> 7일 15곳 가운데 10곳이 다시 가동했고, 8일에는 49시간 만에 13곳, 9일에는 87시간 만에 15곳 모두 가동했습니다. "
    "경찰은 7일 내사에 착수해 8일 정식 수사로 바꿨습니다. 과학기술정보통신부는 현장 조사를 했고, 개인정보 유출 신고도 접수됐습니다.",
    f"{B}피해 금액은 아직 나오지 않았습니다.</b> LG에너지솔루션은 공시에서 경영실적에 미치는 영향을 확인 중이라고 밝혔습니다. "
    "여러 기사에 나온 매출 대비 32.4%는 전 세계 매출이 아니라 국내 법인 매출을 기준으로 한 값입니다.",
    f"{B}주가는 첫 거래일에 하락한 뒤 가동 중단 전 가격을 넘었습니다.</b> 가동 중단 뒤 첫 거래일인 7일 LG에너지솔루션은 2.72% 하락했습니다. "
    "같은 날 삼성SDI는 2.42%, 포스코퓨처엠은 3.27%, 코스피는 0.34% 하락했습니다. 8일 종가는 가동 중단 전 마지막 종가(4일)를 넘었고, 11일 종가는 4일보다 7.03% 높습니다. "
    "같은 기간 삼성SDI는 1.10%, 포스코퓨처엠은 1.94%, LG화학은 11.83% 상승했고 코스피는 3.38% 하락했습니다.",
    "chart",
    f"{B}거래량은 평소와 비슷했습니다.</b> LG에너지솔루션의 거래량은 7일에 평소의 1.0배, 8일에 1.2배였습니다. 같은 이틀 LG화학의 거래량은 평소의 1.5배, 1.7배였습니다.",
    f"{B}가동 중단 전 일주일은 코스피보다 덜 상승했습니다.</b> 11월 26일부터 12월 4일까지 LG에너지솔루션은 2.96% 상승했고 코스피는 11.26% 상승했습니다.",
    f"{B}11일 종가 33만 5,000원은 최근 1년 범위의 아래쪽입니다.</b> 최근 1년 가장 낮은 가격은 29만 3,000원, 가장 높은 가격은 48만 4,500원입니다.",
    f"{B}증권사 목표가 평균은 47만 5,000원입니다.</b> 11일 종가의 1.42배입니다. 최근 30일 동안 이익 예상을 내린 것은 16건, 올린 것은 3건이고, 내린 것은 가동 중단 전부터 이어졌습니다. "
    "S&P 는 9일 신용도에 불확실성이 생겼다고 경고했습니다.",
    f"{B}생산 중단 공시는 최근 1년 100건의 공시 가운데 처음입니다.</b> 앞서 10월 14일 횡령 · 배임 혐의가 발생했고, 한국거래소의 조회공시 요구를 거쳐 11월 2일 불성실공시법인으로 지정됐습니다. "
    "12월 3일에는 미국 2조 원 투자 연기와 중국 새 법인 설립 보도가 있었습니다.",
    f"{B}11월 24일부터 LG에너지솔루션에 나온 하락팩트는 2건입니다.</b> 사이버 공격 가동 중단과 S&P 의 신용도 경고입니다. 같은 기간 회사 자신의 상승팩트는 없습니다.",
    f"{B}같은 그룹 회사도 점검에 들어갔습니다.</b> LG CNS 는 6일 일부 계열사의 클라우드 PC 에서 침해가 의심되는 접속을 차단했고, LG전자는 긴급 보안 점검을 했습니다.",
    f"{B}LG에너지솔루션은 2차전지 ETF 2개에 21%, 15% 들어 있습니다.</b> 코스피200 ETF 에는 0.56% 들어 있습니다.",
    f"{B}보도는 날마다 줄었습니다.</b> 관련 기사는 7일 40건, 8일 18건, 9일 12건, 10일 4건이었습니다.",
]


def build_all(t):
    """새 시안 = 전부 쏟아낸 판. 기사 본문 · Timeline 은 그대로, 그 아래 답이 나온 것 전부를 문단으로(그래프는 주가 문단 바로 아래)."""
    post = build(t)
    c = dict(t["chart"], title="가동 중단 전 마지막 종가(12월 4일) 대비 등락")
    chart = f'<div style="margin:6px 0 20px;">{price_chart(c)}</div>'
    old = f'<div style="margin:0 0 8px;">{price_chart(t["chart"])}</div>'
    assert post.count(old) == 1
    return post.replace(old, "".join(chart if x == "chart" else P + x + "</p>" for x in ALL), 1)


CUT_PARAS = [   # 나눠 그린 판 — 이 기사에만 있는 것 = 본문 문단
    f"{B}피해 금액은 아직 나오지 않았습니다.</b> LG에너지솔루션은 공시에서 경영실적에 미치는 영향을 확인 중이라고 밝혔습니다. "
    "여러 기사에 나온 매출 대비 32.4%는 전 세계 매출이 아니라 ==국내 법인 매출을 기준으로 한 값==입니다.",
    f"{B}생산 중단 공시는 최근 1년 100건의 공시 가운데 처음입니다.</b> 앞서 10월 14일 횡령 · 배임 혐의가 발생했고, 한국거래소의 조회공시 요구를 거쳐 ==11월 2일 불성실공시법인으로 지정==됐습니다. "
    "12월 3일에는 미국 2조 원 투자 연기와 중국 새 법인 설립 보도가 있었습니다.",
    f"{B}같은 그룹 회사도 점검에 들어갔습니다.</b> LG CNS 는 6일 일부 계열사의 클라우드 PC 에서 침해가 의심되는 접속을 차단했고, LG전자는 ==긴급 보안 점검==을 했습니다.",
]
CUT_ICONS = ["news", "calendar", "building"]
CUT_ROWS = [   # 그래프 아래 카드 줄 (이름, 값, 보조 줄) — 종목 페이지에 있는 값(1년 범위 · 목표가 · 이익 예상 · ETF 비중 · 기사 수 · 하락팩트 수)은 싣지 않는다
    ("가동 중단 뒤 첫 거래일", dk.arrow(-2.72), "12.07 · 코스피 ▼0.34%"),
    ("가동 중단 전 일주일", dk.arrow(2.96), "11.26 ~ 12.04 · 코스피 ▲11.26%"),
]


def build_cut(t):
    """시안 3 = 나눠 그린 판. 이 기사에만 있는 것 = 본문 문단 셋, 사건 앞뒤 주가 = 그래프 하나 + 카드 줄 둘, Timeline = 회색 강조 카드 안, 겹치는 것(가동 단계 문단 · 평소와 같은 거래량)은 뺌.
    S&P 신용도 경고는 Timeline 12.09 칸에."""
    import copy
    t = copy.deepcopy(t)
    t["days"][-1][1].append(("S&P, 신용도 불확실성 경고", "S&P", "negative"))
    post = build(t, card=True, label=False)   # 제목 위 재료 종류 라벨 없음 — 종류 값은 기록에만
    old = f'<div style="margin:0 0 8px;">{price_chart(t["chart"])}</div>'
    assert post.count(old) == 1
    c = {"title": "12월 4일 종가 기준 주가 변화", "labels": t["chart"]["labels"][:-1],   # 기사 발행 = 11일 10:01 → 10일 종가까지
         "series": [(n, xs[:-1]) for n, xs in t["chart"]["series"]], "base": (t["chart"]["base"][0], t["chart"]["base"][1][:-1])}
    rows = dk.ccard([(dk.esc(n), v if v.startswith("<") else dk.esc(v), dk.esc(sub), 45, True, True) for n, v, sub in CUT_ROWS])
    new = ("".join(ipara(i, x, first=n == 0) for n, (i, x) in enumerate(zip(CUT_ICONS, CUT_PARAS))) + f'<div style="margin:6px 0 8px;">{price_chart(c)}</div>' + rows)
    return post.replace(old, new, 1)


TOP = {   # 시안 4 = 우리만의 것을 위로 — 제목 · 요약 · 본문 순서를 다시 짠 판
    "title": "LG에너지솔루션 사이버 공격 87시간 만에 정상화, 주가는 가동 중단 전보다 7% 상승",
    "lead": "LG에너지솔루션은 사이버 공격으로 멈춘 생산시설 15곳을 87시간 만에 모두 다시 가동했습니다. 피해 금액은 아직 공개되지 않았고, 11일 종가는 가동 중단 전보다 7.03% 높습니다.",
    "before": [   # Timeline 위 문단 ("chart" = 그 자리에 선 그래프)
        CUT_PARAS[0],
        f"{B}주가는 첫 거래일에 하락한 뒤 가동 중단 전 가격을 넘었습니다.</b> 가동 중단 뒤 첫 거래일인 7일 LG에너지솔루션은 2.72% 하락했습니다. "
        "같은 날 삼성SDI는 2.42%, 포스코퓨처엠은 3.27%, 코스피는 0.34% 하락했습니다. 8일 종가는 가동 중단 전 마지막 종가(4일)를 넘었고, 11일 종가는 4일보다 7.03% 높습니다. "
        "같은 기간 삼성SDI는 1.10%, 포스코퓨처엠은 1.94% 상승했고 코스피는 3.38% 하락했습니다.",
        "chart",
    ],
    "after": [CUT_PARAS[1], CUT_PARAS[2]],   # Timeline 아래 문단
}


def build_top(t):
    """시안 4 — 다른 기사에 없는 것(피해 금액과 숫자 바로잡기 · 같은 업종과 견준 주가)을 제목 · 요약 · 본문 맨 앞에, 여러 곳이 같이 쓴 사실은 Timeline 에.
    기사의 원래 본문 두 문단(정상화 · 6일 새벽 공격)은 빼고 그 사실을 Timeline 줄로 옮긴다."""
    import copy
    t = copy.deepcopy(t)
    t["days"][-1][1].append(("S&P, 신용도 불확실성 경고", "S&P", "negative"))
    t["days"][0][1][0] = ("새벽 랜섬웨어로 추정되는 외부 공격으로 6개 나라 생산시설 15곳 가동 중단", "공시", "negative")
    post = open(POST, encoding="utf-8").read()
    mark = '<span style="display:block;font-size:26px;line-height:38px;">'
    i = post.index(mark) + len(mark)
    post = post[:i] + dk.esc(TOP["title"]) + post[post.index("</span></h2>", i):]
    i = post.index(">", post.index('data-seo-lead="1"')) + 1
    post = post[:i] + dk.esc(TOP["lead"]) + post[post.index("</p>", i):]
    i = post.index(P, i)   # 원래 본문 첫 문단 ~ `관련 정보` 앞까지를 새 본문으로
    j = post.rindex("<h2", 0, post.index("관련 정보</span>"))
    c = dict(t["chart"], title="가동 중단 전 마지막 종가(12월 4일) 대비 등락")
    para = lambda x: f'<div style="margin:6px 0 20px;">{price_chart(c)}</div>' if x == "chart" else P + x + "</p>"   # noqa: E731
    body = "".join(para(x) for x in TOP["before"]) + timeline(t, card=True) + "".join(para(x) for x in TOP["after"])
    return post[:i] + body + post[j:]


# ── 종류가 다른 기사 두 편 — 같은 틀(기사 본문 → Timeline → 그 기사에만 있는 문단 → 주가 그래프)에 재료 종류마다 다른 내용 ──
KINDS = {
    "hanwha": {   # 수주 = 회사에 얼마나 큰 돈인가
        "post": "thread_post_hanwha.html",   # www.newfact.app/2026/12/hanwha-ocean-lng-carrier-facility-orders.html
        "dir": "positive", "icons": ["bars", "trend"],
        "head": "한화오션, 미주 · 아시아서 액화천연가스 운반선 · 설비 수주",
        # 칼럼 꼴 = 처음 판과 같은 규칙 — 사실 하나뿐인 몇 번째 수주 · 취소 조건은 계약 금액 문단의 한 문장씩
        "col": {"title": True, "heads": {"두 계약을 합치면 지난해 매출의 28.9%입니다.", "수주 공시 뒤 한화오션은 상승했고 같은 업종 두 종목은 하락했습니다."}},
        "days": [("12.09", [("미주 지역 선주와 LNG 운반선 10척 3조 2,222억 원 계약", "공시", "positive")]),
                 ("12.10", [("아시아 지역 선주와 부유식 LNG 저장 · 재기화 설비 1척 4,724억 원 계약", "공시", "positive")])],
        "paras": [
            f"{B}두 계약을 합치면 지난해 매출의 28.9%입니다.</b> LNG 운반선 10척 3조 2,222억 원은 지난해 매출 12조 7,835억 원의 25.2%, "
            "부유식 저장 · 재기화 설비 1척 4,724억 원은 3.7%입니다. 12월 9일과 10일 공시는 올해 ==19번째, 20번째== 수주 공시입니다. 대금은 ==공사 진척에 따라== 받습니다. "
            "공시에는 LNG 운반선 계약은 ==상대방이 일부를 취소할 수 있고==, 부유식 설비 계약은 ==상대방이 특정 조건에서 취소할 수 있다==고 적혀 있습니다.",
            f"{B}수주 공시 뒤 한화오션은 상승했고 같은 업종 두 종목은 하락했습니다.</b> 공시 전날인 8일 종가와 견주면 한화오션은 9일 1.97%, 10일 2.96% 높았습니다. "
            "10일까지 HD한국조선해양은 2.50% 하락, 삼성중공업은 0.31% 하락했고 코스피는 0.43% 상승했습니다. 10일 거래량은 200만 주로 ==앞선 5거래일 평균의 2.7배==였습니다.",
            "chart",
        ],
        "chart": {"title": "12월 8일 종가 기준 주가 변화", "labels": ["8일", "9일", "10일"],   # 기사 발행 = 11일 09:51 → 10일 종가까지
                  "series": [("한화오션", [50700, 51700, 52200]), ("HD한국조선해양", [259500, 256500, 253000]), ("삼성중공업", [15930, 15770, 15880])],
                  "base": ("코스피", [5328.41, 5260.88, 5351.09])},
    },
    "hanwha_first": {   # 이어 쓰기 비교 — 같은 일의 처음 판(12.10 09:51 발행 글). 이어 쓴 판 = "hanwha"(12.11 09:51 판을 같은 주소에)
        "post": "thread_post_hanwha_first.html",   # www.newfact.app/2026/12/hanwha-ocean-lng-carrier-order.html
        "dir": "positive", "icons": ["bars", "trend"],
        "head": "한화오션, 미주 선주와 3조2,222억원 규모 액화천연가스 운반선 10척 수주",
        # 칼럼 꼴(사용자 12-12 확정) — 소제목 = 받쳐 줄 내용이 있는 문단만. 사실 하나뿐인 19번째 · 취소 조건은 계약 금액 문단의 한 문장씩
        "col": {"title": True, "heads": {"계약 금액은 지난해 매출의 25.2%입니다.", "수주 공시 날 한화오션은 상승했고 같은 업종 두 종목은 하락했습니다."}},
        "days": [("12.09", [("미주 지역 선주와 LNG 운반선 10척 3조 2,222억 원 계약", "공시", "positive")])],
        "paras": [
            f"{B}계약 금액은 지난해 매출의 25.2%입니다.</b> LNG 운반선 10척 3조 2,222억 원은 지난해 매출 12조 7,835억 원의 25.2%입니다. "
            "올해 ==19번째== 수주 공시입니다. 대금은 ==공사 진척에 따라== 받습니다. 공시에는 ==상대방이 일부를 취소할 수 있다==고 적혀 있습니다.",
            f"{B}수주 공시 날 한화오션은 상승했고 같은 업종 두 종목은 하락했습니다.</b> 공시 전날인 8일 종가와 견주면 한화오션은 9일 1.97% 높았습니다. "
            "같은 날 HD한국조선해양은 1.16% 하락, 삼성중공업은 1.00% 하락했고 코스피는 1.27% 하락했습니다.",
            "chart",
        ],
        "chart": {"title": "12월 8일 종가 기준 주가 변화", "labels": ["8일", "9일"],   # 기사 발행 = 10일 09:51 → 9일 종가까지
                  "series": [("한화오션", [50700, 51700]), ("HD한국조선해양", [259500, 256500]), ("삼성중공업", [15930, 15770])],
                  "base": ("코스피", [5328.41, 5260.88])},
    },
    "kolon": {   # 증자 = 내 주식 몫이 달라지나
        "post": "thread_post_kolon.html",   # www.newfact.app/2026/12/kolon-tissuegene-funding-exchangeable.html
        "dir": "neutral", "icons": ["bars", "calendar", "trend_down"],
        "head": "코오롱티슈진 1,000억원 규모 유상증자 결의 및 코오롱 교환사채 발행",
        # 칼럼 꼴 = 한화오션과 같은 규칙 — 세 문단 모두 받쳐 줄 문장이 있어 셋 다 소제목
        "col": {"title": True, "heads": {"새로 발행하는 주식은 지금 주식의 13.5%입니다.", "유상증자는 올해 두 번째입니다.", "9일 종가는 임상 결과 발표 전보다 34.5% 낮습니다."}},
        "days": [("12.07", [("미국 임상 3상(TGC-12301) 공동 1차 평가지표 미충족", "공시", "negative")]),
                 ("12.09", [("코오롱, 코오롱티슈진 주식을 교환 대상으로 1,000억 원 교환사채 발행 결정", "공시", "neutral"),
                            ("1,000억 원 제3자 배정 유상증자 결의, 코오롱 전액 참여", "공시", "neutral")])],
        "paras": [
            f"{B}새로 발행하는 주식은 지금 주식의 13.5%입니다.</b> 유상증자로 229만 688주를 새로 발행하고, 발행 전 주식은 1,699만 4,032주입니다. 새 주식은 제3자 배정으로 ==코오롱이 모두 받습니다==.",
            f"{B}유상증자는 올해 두 번째입니다.</b> 3월 6일에도 제3자 배정으로 ==600억 원을 모았고==, 같은 날 코오롱이 교환사채 발행을 결정했습니다. "
            "임상 3상 결과 공시도 7월 20일에 이어 12월 7일이 올해 두 번째입니다.",
            f"{B}9일 종가는 임상 결과 발표 전보다 34.5% 낮습니다.</b> 코오롱티슈진은 결과 발표를 앞둔 4일 16.2% 하락했고, 3상 1차 평가지표를 충족하지 못했다고 공시한 7일 31.9% 하락했습니다. "
            "유상증자를 공시한 9일에는 16.7% 상승했습니다. 3일부터 9일까지 코오롱은 1.1% 상승했고 코스피는 4.7% 하락했습니다. "
            "9일 거래량은 1,885만 주로 ==12월 첫 사흘 평균의 27배==였습니다.",
            "chart",
        ],
        "chart": {"title": "12월 3일 종가 기준 주가 변화", "labels": ["3일", "4일", "7일", "8일", "9일"],   # 기사 발행 = 9일 19:01 → 9일 종가까지
                  "series": [("코오롱티슈진", [15560, 13040, 8880, 8730, 10190]), ("코오롱", [22000, 19750, 19030, 22450, 22250])],
                  "base": ("코스피", [5518.27, 5241.55, 5223.94, 5328.41, 5260.88])},   # 비교 대상 = 코스피(블로그 한국 종목 규칙 — 코스닥 종목도 같음)
    },
}


CONTINUE = """<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>이어 쓰기 비교 — 한화오션 수주</title>
<style>body{margin:0;background:#F3F4F6;font-family:-apple-system,'Apple SD Gothic Neo',sans-serif;color:#111;}
.wrap{display:flex;gap:24px;padding:16px;overflow-x:auto;}.col{flex:none;width:390px;}
.lab{font-size:15px;line-height:22px;font-weight:700;margin:0 0 4px;}.sub{font-size:13px;line-height:19px;color:#6B7280;margin:0 0 10px;}
iframe{width:390px;height:2400px;border:1px solid #D1D5DB;border-radius:10px;background:#fff;}</style></head><body><div class="wrap">
<div class="col"><p class="lab">처음 판 · 12월 10일 09:51</p><p class="sub">주소 …/hanwha-ocean-lng-carrier-order.html</p><iframe src="mock_news_thread_hanwha_first.html"></iframe></div>
<div class="col"><p class="lab">이어 쓴 판 · 12월 11일 09:51</p><p class="sub">같은 주소 …/hanwha-ocean-lng-carrier-order.html</p><iframe src="mock_news_thread_hanwha.html"></iframe></div>
</div></body></html>"""   # 실제 발행 = 12.10 · 12.11 두 글이 다른 주소. 이어 쓰기라면 왼쪽 화면이 오른쪽 화면으로 바뀌고 주소 하나만 남는다


ALT_BAR = ('<div style="position:fixed;left:50%;bottom:16px;transform:translateX(-50%);z-index:99;display:flex;gap:6px;padding:6px;background:#111;border-radius:12px;box-shadow:0 4px 16px rgba(0,0,0,.25);">'
           '<button data-alt="now" style="font:700 14px/20px sans-serif;padding:10px 14px;border:0;border-radius:8px;background:#fff;color:#111;">지금</button>'
           '<button data-alt="a" style="font:700 14px/20px sans-serif;padding:10px 14px;border:0;border-radius:8px;background:transparent;color:#fff;">{a}</button></div>'
           "<script>document.addEventListener('click',function(e){{var b=e.target.closest('[data-alt]');if(!b)return;var v=b.getAttribute('data-alt');"
           "document.querySelectorAll('[data-v]').forEach(function(d){{d.style.display=d.getAttribute('data-v')===v?'':'none';}});"
           "document.querySelectorAll('[data-alt]').forEach(function(x){{var on=x===b;x.style.background=on?'#fff':'transparent';x.style.color=on?'#111':'#fff';}});"
           "window.dispatchEvent(new Event('resize'));}});</script>")   # 목업 전용 — 발행 글에는 넣지 않음


def build_kind(k):
    """기사 본문은 그대로, `관련 정보` 앞에 Timeline(회색 카드 · 두 날 넘게 이어질 때만) → 그 기사에만 있는 문단 → 주가 그래프."""
    post = plain_related(keep_title(open(os.path.join(HERE, "samples", k["post"]), encoding="utf-8").read()))   # 방향 라벨은 제목 위가 아니라 Timeline 줄마다
    j = post.rindex("<h2", 0, post.index("관련 정보</span>"))
    xs = k["paras"]
    col = k.get("col") or {}

    def paras(heads, xs=xs, icons=k["icons"]):
        icons, out = iter(icons), []
        for n, x in enumerate(xs):   # "chart" = 바로 앞 문단의 첫 문장이 설명하는 그래프 → 그 문단 안(첫 문장 ~ 나머지 사이), 그래프 제목 있음
            if x != "chart":
                ic, ch = next(icons), price_chart(k["chart"]) if n + 1 < len(xs) and xs[n + 1] == "chart" else ""
                out.append(col_para(ic, x, ch) if x.split("</b> ", 1)[0][len(B):] in heads else ipara(ic, x, ch, first=not out))
        return "".join(out)

    body = paras(col.get("heads", ()))
    if "alt" in col:   # 시안 비교 — 같은 목업 안에서 `지금` · A안 을 버튼으로 바꿔 봄(확정되면 alt 를 heads 로 옮기고 지움)
        body = (f'<div data-v="now">{body}</div><div data-v="a" style="display:none;">{paras(col["alt"], col.get("alt_paras", xs), col.get("alt_icons", k["icons"]))}</div>' + ALT_BAR.format(a=col["alt_label"]))
    post = post[:j] + timeline(k, card=True) + body + post[j:]
    return col_title(post) if col.get("title") else post


def main():
    import re
    svg = re.search(r"<svg class='logo-full'.*?</svg>", open(os.path.join(HERE, "..", "..", "index.html"), encoding="utf-8").read(), re.S)
    body = build(THREAD)
    if svg:   # 목업만: 머리 줄 로고가 없어 테마 JS 가 쓸 로고 원본(mock_news_post 와 같음)
        body = body.replace(dk.WRAP_OPEN, dk.WRAP_OPEN + f"<template data-nf-logo>{svg.group(0)}</template>", 1)
    out = os.path.join(OUT, "mock_news_thread.html")
    print(dk.write_mock(body, out, "Newfact 주요 기사 : LG에너지솔루션, 사이버 공격 87시간 만에 글로벌 공장 가동 재개"))
    body = build_all(THREAD)
    if svg:
        body = body.replace(dk.WRAP_OPEN, dk.WRAP_OPEN + f"<template data-nf-logo>{svg.group(0)}</template>", 1)
    print(dk.write_mock(body, os.path.join(OUT, "mock_news_thread_all.html"), "Newfact 주요 기사 : LG에너지솔루션 — 전부 쏟아낸 판"))
    body = build_cut(THREAD)
    if svg:
        body = body.replace(dk.WRAP_OPEN, dk.WRAP_OPEN + f"<template data-nf-logo>{svg.group(0)}</template>", 1)
    print(dk.write_mock(body, os.path.join(OUT, "mock_news_thread_cut.html"), "Newfact 주요 기사 : LG에너지솔루션 — 나눠 그린 판"))
    for key, k in KINDS.items():
        body = build_kind(k)
        if svg:
            body = body.replace(dk.WRAP_OPEN, dk.WRAP_OPEN + f"<template data-nf-logo>{svg.group(0)}</template>", 1)
        print(dk.write_mock(body, os.path.join(OUT, f"mock_news_thread_{key}.html"), "Newfact 주요 기사 : " + k["head"]))
    open(os.path.join(OUT, "mock_news_thread_continue.html"), "w", encoding="utf-8").write(CONTINUE)
    print(os.path.join(OUT, "mock_news_thread_continue.html"))
    body = build_top(THREAD)
    if svg:
        body = body.replace(dk.WRAP_OPEN, dk.WRAP_OPEN + f"<template data-nf-logo>{svg.group(0)}</template>", 1)
    print(dk.write_mock(body, os.path.join(OUT, "mock_news_thread_top.html"), "Newfact 주요 기사 : " + TOP["title"]))


if __name__ == "__main__":
    main()
