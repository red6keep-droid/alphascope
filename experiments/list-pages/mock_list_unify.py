"""전체 메뉴 목록 페이지 통일 목업 — 목록 하나를 고르면 `지금`(블로그 화면) · `A안` · `B안` 을 나란히.

    python experiments/list-pages/mock_list_unify.py    # output/mock_list_unify.html + 목록마다 A · B 페이지(unify_<목록>_a|b.html)

지금 = 실제 블로그 페이지를 그대로 띄움(iframe). A안 · B안 = 블로그 테마(index.html)로 감싼 글 보기 화면 — 머리 줄 · 아래 메뉴 · 푸터까지 실제와 같다.

대상 = 전체 메뉴에서 글 목록으로 가는 곳: 미국 · 한국 증시 리포트 · 증시 시황 · 증시 전망 · Newfact 뉴스 · Newfact 칼럼 · 주요 인물 발언.
(종목 목록 = 표, 주식 공부 = 강좌 목차라 뺌)
같은 틀:
- 머리 줄 = `‹ 뒤로 · 메뉴 이름 그대로 · 공유 · 메뉴` (칼럼 · 증시 전망 · 주식 공부와 같은 고정 줄).
- 한 줄 = 날짜(14 Inter 회색) · 제목(18 굵게, 두 줄까지) · 요약(16 회색, 두 줄까지). 제목에 날짜가 들어간 목록(리포트 · 인물 발언)은 날짜 줄 없음.
- 요약이 없던 인물 발언 = 그날 첫 이슈 답 한 문장.
- 증시 전망 = 미국 · 한국 탭 · 상태(지켜보는 중) · 성적표 · 끝난 전망 접기는 그대로, 틀만 같게.
A안 = 흰 상자 하나 안에 줄을 구분선으로(지금 칼럼 목록 꼴). B안 = 줄마다 테두리 상자(지금 라벨 목록 꼴).
재료 = 블로그 피드 요약(만들 때 몇 번 받기). AI 0 · 블로그 쓰기 0, 로컬 HTML 만. A · B 페이지는 테마를 통째로 품어 커밋하지 않는다(.gitignore).
"""
import html
import json
import os
import re
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
sys.path.insert(0, HERE)
import mock_list_pages as MLP  # noqa: E402

BLOG = MLP.BLOG
# (키, 메뉴 이름, 피드 라벨, 블로그 주소, 제목에 날짜가 있나)
LISTS = [
    ("us-report", "미국 증시 리포트", "데일리 브리핑", "/search/label/" + urllib.parse.quote("데일리 브리핑"), True),
    ("kr-report", "한국 증시 리포트", "한국 증시 리포트", "/search/label/" + urllib.parse.quote("한국 증시 리포트"), True),
    ("commentary", "증시 시황", "증시 시황", "/search/label/" + urllib.parse.quote("증시 시황"), False),
    ("forecast", "증시 전망", None, "/p/forecast-list.html", False),
    ("newfact-news", "Newfact 뉴스", "Newfact 뉴스", "/search/label/" + urllib.parse.quote("Newfact 뉴스"), False),
    ("columns", "Newfact 칼럼", "Newfact 칼럼", "/p/columns.html", False),
    ("people", "주요 인물 발언", "인물 발언", "/search/label/" + urllib.parse.quote("인물 발언"), True),
]
N_ROWS = 6
# 증시 전망 = 블로그 /p/forecast-list.html 의 지금 줄(손으로 옮김 — 피드 없음)
LOGO = "https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/images/logos/"
FORECAST = [("테슬라 급락, 반등할까 더 빠질까?", "12.07 게시 · 내년 02.04까지 봄", "지켜보는 중", "TSLA", ("종목", "반등")),
            ("마이크론 급등, 조정 올까 더 오를까?", "12.09 게시 · 내년 02.08까지 봄", "지켜보는 중", "MU", ("종목", "조정"))]
FORECAST_REL = ("미국 증시 리포트", "한국 증시 리포트", "주요 인물 발언 전체 보기")   # 지금 페이지 아래 `함께 보는 페이지`


def clean(raw, title, dated, people):
    """피드 요약 → 화면 요약 — 테마(라벨 목록 다시 그리기)와 같은 거르기 + 인물 발언은 첫 이슈 답 한 문장."""
    st = re.sub(r"\(function\s*\(\)[\s\S]*$", " ", raw or "")
    css = r'(^|[\s가-힣])[^{}가-힣\s"](?:[^{}가-힣"]|"[^"]*")*\{[^{}]*'   # CSS 조각 = 한글 없는 선택자(따옴표 안은 한글 가능) + { … — 앞 문장은 남긴다(테마와 같음)
    st = re.sub(css + r"\}", r"\1 ", st)
    st = re.sub(css + r"\}", r"\1 ", st)
    st = re.sub(css + r"$", r"\1 ", st)
    st = re.sub(r"\s+", " ", html.unescape(st)).strip()
    if people:
        q = st[st.find("?") + 1:] if "?" in st else ""
        k = q.find("오늘 ")
        q = q[k:] if 0 <= k < 20 else q.split(" ", 1)[-1]   # 앞의 이슈 · 종목 이름 빼고 답 문장부터
        m = re.match(r"(.+?다\.)", q)
        return m.group(1) if m else ""
    st = re.sub(r"^\d{2}\.\d{2}\s*(기사|종가|미국 종가|한국 종가)\s*", "", st)
    if dated:
        st = re.sub(r"^\d{1,2}월 \d{1,2}일[^.]*?발행되는 리포트입니다\.\s*(\([^)]*\))?\s*", "", st)
        st = re.sub(r"^\d{1,2}월 \d{1,2}일\s*(새벽\s*|기준\s*)?", "", st).strip()
    tt = re.sub(r"^Newfact 주요 기사\s*:\s*", "", title)
    tail = tt.split(" : ")[-1]
    def cut(t):   # 테마와 같게 — 띄어쓰기 차이는 무시하고 제목만큼 뺀다
        k, i, n = re.sub(r"\s+", "", t), 0, 0
        while i < len(st) and n < len(k):
            if st[i].isspace():
                i += 1
                continue
            if st[i] != k[n]:
                return 0
            i, n = i + 1, n + 1
        return i if n == len(k) else 0
    ct = cut(tt) or cut(tail)
    st = st[ct:].strip()
    if "한눈에 보기" in st:
        st = st[st.index("한눈에 보기") + 6:].strip()
    return re.sub(r"^[^·.]{0,30}?자료 사진(\s*·\s*[^·가-힣]+){0,2}\s*", "", st)


def rows_of(key, label, dated):
    if not label:
        return []
    if key == "columns":   # 칼럼 = 피드 요약이 페이지 규칙 글자뿐 → 지금 칼럼 목록(/p/columns.html)과 같은 자료(발행 기록 · 첫 문단)
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "future-diary"))
        import render_column_list as RCL
        return [(day, t, txt) for t, _, _, day, txt in RCL.rows_of(json.load(open(RCL.PJ, encoding="utf-8")))][:N_ROWS]
    got, start = [], 1
    while len(got) < N_ROWS:   # 피드가 한 번에 몇 편만 줄 때가 있어 start-index 로 이어 받는다(mock_list_pages 와 같음)
        es = json.loads(MLP.get(f"{BLOG}/feeds/posts/summary/-/{urllib.parse.quote(label)}?alt=json&start-index={start}&max-results={N_ROWS}"))["feed"].get("entry") or []
        if not es:
            break
        got += es
        start += len(es)
    out = []
    for e in got[:N_ROWS]:
        t = e["title"]["$t"]
        day = e["published"]["$t"][:10]
        if dated:   # 테마와 같게 = 제목 맨 앞이 날짜
            y, m, d = day.split("-")
            t = f"{int(y)}년 {int(m)}월 {int(d)}일 " + re.sub(r"\s*\d{4}년\s*\d{1,2}월\s*\d{1,2}일\s*", " ", t).strip()
        out.append((day.replace("-", "."), re.sub(r"^Newfact 주요 기사\s*:\s*", "", t),
                    clean((e.get("summary") or {}).get("$t", ""), e["title"]["$t"], dated, key == "people")))
    return out


ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "course"), os.path.join(os.path.dirname(HERE), "future-diary")]
import design_kit as dk  # noqa: E402
import render_course as RC  # noqa: E402
import mock_future_diary as MFD  # noqa: E402

# 목록 본문 꼴 — 글 보기 화면(테마) 안에 넣는다. A안 = 흰 상자 하나 + 구분선(지금 칼럼 목록), B안 = 줄마다 상자(지금 라벨 목록)
LU_CSS = """<style>
.lu{margin:12px 0 0;}
.lu-box{background:#fff;border:1px solid #E2E8F0;border-radius:12px;overflow:hidden;padding:0 10px;}
.lu-box .lu-row{border-top:1px solid #E2E8F0;}
.lu-box .lu-row:first-child{border-top:0;}
.lu-boxes .lu-row{background:#fff;border:1px solid #E2E8F0;border-radius:12px;margin:0 0 12px;padding:18px 20px;}
.lu-row{display:flex;flex-direction:column;gap:8px;padding:18px 10px;text-decoration:none;color:inherit;}
.lu-dt{display:flex;justify-content:space-between;font-family:Inter,sans-serif;font-size:14px;line-height:20px;color:#94A3B8;}
.lu-dt>span:first-child{min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.lu-st{flex:none;margin-left:10px;white-space:nowrap;font-family:'Noto Sans KR',sans-serif;color:#111;}
.lu-tt{font-size:18px;line-height:26px;font-weight:700;letter-spacing:-.3px;color:#111;word-break:keep-all;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;}
.lu-sm{font-size:16px;line-height:27px;color:#6B7280;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;}
.lu-tabs{display:flex;gap:24px;margin:4px 4px 12px;font-size:18px;line-height:26px;font-weight:700;color:#94A3B8;}
.lu-tabs .on{color:#DC2626;border-bottom:3px solid #DC2626;padding-bottom:6px;}
.lu-fold{display:flex;justify-content:space-between;align-items:center;margin:12px 0 0;padding:18px 20px;background:#fff;border:1px solid #E2E8F0;border-radius:12px;font-size:17px;line-height:24px;font-weight:700;color:#111;}
.lu-fold span{font-weight:400;font-size:15px;}
.lu-chip{display:inline-block;margin:0 4px 0 0;padding:0 5px;border:1px solid #CBD5E1;border-radius:4px;font-family:'Noto Sans KR',sans-serif;font-size:12px;line-height:18px;color:#475569;}
.lu-lg{width:20px;height:20px;border-radius:50%;vertical-align:-3px;margin:0 6px 0 0;outline:1px solid #E2E8F0;outline-offset:-1px;}
</style>"""


def body_of(key, name, rows, dated, boxed):
    """목록 페이지 본문 — 머리 줄은 테마(data-head-label = 메뉴 이름, Newfact 목록은 로고 + 작은 글씨)."""
    head = (f'<span data-head-logo="{name.split()[-1]}" data-nf-board-off="1" hidden></span>' if name.startswith("Newfact")
            else f'<span data-head-label="{html.escape(name)}" data-nf-board-off="1" hidden></span>')
    items = []
    if key == "forecast":
        for t, meta, state, tk, chips in FORECAST:
            ch = "".join(f'<span class="lu-chip">{c}</span>' for c in chips)
            items.append(f'<a class="lu-row" href="#"><span class="lu-dt"><span>{ch}{html.escape(meta)}</span><span class="lu-st">{state}</span></span>'
                         f'<span class="lu-tt"><img class="lu-lg" alt="" src="{LOGO}{tk}.svg">{html.escape(t)}</span></a>')
    for day, t, sm in rows:
        items.append('<a class="lu-row" href="#">' + ("" if dated else f'<span class="lu-dt"><span>{day}</span></span>') + f'<span class="lu-tt">{html.escape(t)}</span>'
                     + (f'<span class="lu-sm">{html.escape(sm)}</span>' if sm else "") + "</a>")
    body = f'<div class="{"lu-boxes" if boxed else "lu-box"}">{"".join(items)}</div>'
    if key == "forecast":
        body = ('<div class="lu-tabs"><span class="on">미국</span><span>한국</span></div>' + body
                + '<div class="lu-fold">우리 전망 성적표<span>6개 ⌄</span></div><div class="lu-fold">끝난 전망<span>12개 ⌄</span></div>'
                + f'<div data-related="1" style="margin-top:40px;">{dk.related_title("함께 보는 페이지")}{dk.related_rows([(t, "#") for t in FORECAST_REL])}</div>')
    return head + LU_CSS + dk.WRAP_OPEN + f'<div class="lu">{body}</div>' + dk.WRAP_CLOSE


def write_page(key, name, rows, dated, boxed):
    path = os.path.join(OUT, f"unify_{key}_{'b' if boxed else 'a'}.html")
    if not dk.write_mock(MFD.LOGO_TPL + body_of(key, name, rows, dated, boxed), path, name):
        return None
    pg = open(path, encoding="utf-8").read().replace("</body>", RC.MOCK_HEAD_JS + MFD.HEAD_LOGO_JS + "</body>", 1)
    open(path, "w", encoding="utf-8").write(pg)
    return os.path.basename(path)


CSS = """
body{margin:0;background:#F1F5F9;font-family:'Noto Sans KR',-apple-system,sans-serif;color:#111;}
.top{position:sticky;top:0;z-index:5;background:#F1F5F9;padding:16px 16px 10px;border-bottom:1px solid #E2E8F0;}
.top h1{margin:0 0 10px;font-size:18px;}
.chips{display:flex;flex-wrap:wrap;gap:6px;}
.chips button{font:inherit;font-size:14px;height:32px;padding:0 12px;border:1px solid #CBD5E1;border-radius:16px;background:#fff;cursor:pointer;}
.chips button[aria-pressed=true]{border-color:#111;font-weight:700;}
.cols{display:flex;gap:24px;padding:20px 16px 40px;overflow-x:auto;}
.col{flex:none;width:390px;}
.lab{font-size:15px;font-weight:700;margin:0 0 8px;}
.lab small{font-weight:400;color:#64748B;margin-left:6px;}
.lab a{font-weight:400;font-size:13px;color:#2563EB;margin-left:8px;}
iframe{display:block;width:390px;height:780px;border:1px solid #CBD5E1;border-radius:16px;background:#fff;}
.sec{display:none;}.sec.on{display:block;}
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(OUT, exist_ok=True)
    secs, chips = [], []
    for i, (key, name, label, path, dated) in enumerate(LISTS):
        rows = rows_of(key, label, dated)
        fa, fb = write_page(key, name, rows, dated, False), write_page(key, name, rows, dated, True)
        live = f"{BLOG}{path}?m=1"
        src = (lambda f: f' data-src="{f}"') if i else (lambda f: f' src="{f}"')   # 첫 목록만 바로, 나머지는 칩을 누를 때 불러온다
        cols = (f'<div class="col"><p class="lab">지금<small>실제 블로그 페이지</small><a href="{live}" target="_blank">새 창</a></p><iframe{src(live)} title="지금"></iframe></div>'
                f'<div class="col"><p class="lab">A안 (추천)<small>상자 하나 + 구분선</small><a href="{fa}" target="_blank">새 창</a></p><iframe{src(fa)} title="A안"></iframe></div>'
                f'<div class="col"><p class="lab">B안<small>줄마다 상자</small><a href="{fb}" target="_blank">새 창</a></p><iframe{src(fb)} title="B안"></iframe></div>')
        secs.append(f'<section class="sec{" on" if i == 0 else ""}" data-k="{key}"><div class="cols">{cols}</div></section>')
        chips.append(f'<button type="button" data-k="{key}" aria-pressed="{"true" if i == 0 else "false"}">{html.escape(name)}</button>')
        print(f"[목록 통일] {name} — 줄 {len(rows)} · {fa} · {fb}")
    js = ("<script>document.querySelectorAll('.chips button').forEach(function(b){b.onclick=function(){var k=b.getAttribute('data-k');"
          "document.querySelectorAll('.chips button').forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false');});"
          "document.querySelectorAll('.sec').forEach(function(s){var on=s.getAttribute('data-k')===k;s.classList.toggle('on',on);"
          "if(on)s.querySelectorAll('iframe[data-src]').forEach(function(f){f.src=f.getAttribute('data-src');f.removeAttribute('data-src');});});};});"
          "var h=location.hash.slice(1),b=h&&document.querySelector('.chips button[data-k=\"'+h+'\"]');if(b)b.click();</script>")
    page = ('<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>목록 페이지 통일 — 목업</title>'
            f'<style>{CSS}</style></head><body><div class="top"><h1>전체 메뉴 목록 페이지 통일</h1><div class="chips">{"".join(chips)}</div></div>'
            + "".join(secs) + js + "</body></html>")
    out = os.path.join(OUT, "mock_list_unify.html")
    open(out, "w", encoding="utf-8").write(page)
    print(out)


if __name__ == "__main__":
    main()
