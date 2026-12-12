"""전체 메뉴 목록 페이지 통일 목업 — 목록 하나를 고르면 `지금`(블로그 화면) · `A안` · `B안` 을 나란히.

    python experiments/list-pages/mock_list_unify.py            # output/mock_list_unify.html
    python experiments/list-pages/mock_list_unify.py --shoot    # 지금 화면 그림을 다시 찍고(Chrome · ffmpeg) 만든다

대상 = 전체 메뉴에서 글 목록으로 가는 곳: 미국 · 한국 증시 리포트 · 증시 시황 · 증시 전망 · Newfact 뉴스 · Newfact 칼럼 · 주요 인물 발언.
(종목 목록 = 표, 주식 공부 = 강좌 목차라 뺌)
같은 틀:
- 머리 줄 = `‹ 뒤로 · 메뉴 이름 그대로 · 공유 · 메뉴` (칼럼 · 증시 전망 · 주식 공부와 같은 고정 줄).
- 한 줄 = 날짜(14 Inter 회색) · 제목(18 굵게, 두 줄까지) · 요약(16 회색, 두 줄까지). 제목에 날짜가 들어간 목록(리포트 · 인물 발언)은 날짜 줄 없음.
- 요약이 없던 인물 발언 = 그날 첫 이슈 답 한 문장.
- 증시 전망 = 미국 · 한국 탭 · 상태(지켜보는 중) · 성적표 · 끝난 전망 접기는 그대로, 틀만 같게.
A안 = 흰 상자 하나 안에 줄을 구분선으로(지금 칼럼 목록 꼴). B안 = 줄마다 테두리 상자(지금 라벨 목록 꼴).
재료 = 블로그 피드 요약(만들 때 6번 받기) · 지금 화면 그림. AI 0 · 블로그 쓰기 0, 로컬 HTML 만.
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
sys.path.insert(0, HERE)
import mock_list_pages as MLP  # noqa: E402

BLOG = MLP.BLOG
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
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


def shoot(key, path):
    """지금 화면 = 블로그를 500 폭으로 찍어 위 1000 만 jpg (헤드리스 Chrome 최소 창 폭이 500)."""
    png = os.path.join(OUT, f"now_{key}.png")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-prefers-reduced-motion",
                    "--window-size=500,1000", "--virtual-time-budget=20000", f"--screenshot={png}", f"{BLOG}{path}?m=1"],
                   capture_output=True, timeout=120)
    if os.path.exists(png) and shutil.which("ffmpeg"):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", png, "-q:v", "4", os.path.join(OUT, f"now_{key}.jpg")])
        os.remove(png)


ICON_BACK = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#111" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>'
ICON_SHARE = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#111" stroke-width="1.8" stroke-linecap="round"><circle cx="18" cy="5" r="2.5"/><circle cx="6" cy="12" r="2.5"/>'
              '<circle cx="18" cy="19" r="2.5"/><path d="M8.2 10.8l7.6-4.4M8.2 13.2l7.6 4.4"/></svg>')
ICON_MENU = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#111" stroke-width="1.8" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>'


def name_html(name):
    return name.replace("Newfact", '<span class="brand">Newfact</span>')


def frame(name, rows, dated, boxed, key):
    head = (f'<div class="hd"><span class="sq">{ICON_BACK}</span><b class="nm">{name_html(html.escape(name))}</b>'
            f'<span class="sq">{ICON_SHARE}</span><span class="sq">{ICON_MENU}</span></div>')
    items = []
    if key == "forecast":
        for t, meta, state, tk, chips in FORECAST:
            ch = "".join(f'<span class="chip">{c}</span>' for c in chips)
            items.append(f'<div class="row"><span class="dt"><span>{ch}{html.escape(meta)}</span><span class="st">{state}</span></span>'
                         f'<span class="tt"><img class="lg" alt="" src="{LOGO}{tk}.svg">{html.escape(t)}</span></div>')
    for day, t, s in rows:
        items.append('<div class="row">' + ("" if dated else f'<span class="dt">{day}</span>') + f'<span class="tt">{html.escape(t)}</span>'
                     + (f'<span class="sm">{html.escape(s)}</span>' if s else "") + "</div>")
    body = f'<div class="{"boxes" if boxed else "box"}">{"".join(items)}</div>'
    if key == "forecast":
        tabs = '<div class="tabs"><span class="on">미국</span><span>한국</span></div>'
        folds = '<div class="fold">우리 전망 성적표<span>6개 ⌄</span></div><div class="fold">끝난 전망<span>12개 ⌄</span></div>'
        rel = '<div class="rel"><p>함께 보는 페이지</p>' + "".join(f'<span>· {t}</span>' for t in FORECAST_REL) + '</div>'
        body = tabs + body + folds + rel
    return f'<div class="ph">{head}<div class="pg">{body}</div></div>'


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
.now{width:390px;height:780px;overflow:auto;border-radius:16px;border:1px solid #CBD5E1;background:#fff;}
.now img{display:block;width:390px;}
.ph{width:390px;height:780px;overflow:auto;border-radius:16px;border:1px solid #CBD5E1;background:#F8FAFC;}
.hd{position:sticky;top:0;display:flex;align-items:center;gap:8px;height:60px;padding:0 16px;background:#fff;border-bottom:1px solid #E2E8F0;}
.sq{flex:none;display:inline-flex;align-items:center;justify-content:center;width:36px;height:36px;border:1px solid #E2E8F0;border-radius:8px;background:#fff;}
.nm{flex:1;min-width:0;font-size:20px;line-height:28px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.brand{font-family:Inter,sans-serif;font-weight:800;letter-spacing:-.4px;}
.pg{padding:12px 16px 24px;}
.box{background:#fff;border:1px solid #E2E8F0;border-radius:12px;padding:0 10px;}
.box .row{border-top:1px solid #E2E8F0;}
.box .row:first-child{border-top:0;}
.boxes .row{background:#fff;border:1px solid #E2E8F0;border-radius:12px;margin:0 0 12px;}
.row{display:flex;flex-direction:column;gap:8px;padding:18px 10px;}
.dt{display:flex;justify-content:space-between;font-family:Inter,'Noto Sans KR',sans-serif;font-size:14px;line-height:20px;color:#94A3B8;}
.dt>span:first-child{min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.st{flex:none;margin-left:10px;white-space:nowrap;font-family:'Noto Sans KR',sans-serif;color:#111;}
.tt{font-size:18px;line-height:26px;font-weight:700;letter-spacing:-.3px;word-break:keep-all;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;}
.sm{font-size:16px;line-height:27px;color:#6B7280;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;}
.tabs{display:flex;gap:24px;margin:4px 4px 12px;font-size:18px;font-weight:700;color:#94A3B8;}
.tabs .on{color:#DC2626;border-bottom:3px solid #DC2626;padding-bottom:6px;}
.fold{display:flex;justify-content:space-between;align-items:center;margin:12px 0 0;padding:18px 20px;background:#fff;border:1px solid #E2E8F0;border-radius:12px;font-size:17px;font-weight:700;}
.fold span{font-weight:400;font-size:15px;}
.chip{display:inline-block;margin:0 4px 0 0;padding:0 5px;border:1px solid #CBD5E1;border-radius:4px;font-family:'Noto Sans KR',sans-serif;font-size:12px;line-height:18px;color:#475569;}
.lg{width:20px;height:20px;border-radius:50%;vertical-align:-3px;margin:0 6px 0 0;outline:1px solid #E2E8F0;outline-offset:-1px;}
.rel{margin:28px 4px 0;font-size:15px;line-height:22px;color:#111;}
.rel p{margin:0 0 8px;font-size:14px;font-weight:700;color:#475569;}
.rel span{display:block;padding:10px 0;border-top:1px solid #E2E8F0;}
.sec{display:none;}.sec.on{display:block;}
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(OUT, exist_ok=True)
    secs, chips = [], []
    for i, (key, name, label, path, dated) in enumerate(LISTS):
        if "--shoot" in sys.argv or not os.path.exists(os.path.join(OUT, f"now_{key}.jpg")):
            shoot(key, path)
        rows = rows_of(key, label, dated)
        now = f'<div class="now"><img alt="" src="now_{key}.jpg"></div>'
        cols = (f'<div class="col"><p class="lab">지금<small>블로그 화면 (500 폭을 줄임)</small></p>{now}</div>'
                f'<div class="col"><p class="lab">A안 (추천)<small>상자 하나 + 구분선</small></p>{frame(name, rows, dated, False, key)}</div>'
                f'<div class="col"><p class="lab">B안<small>줄마다 상자</small></p>{frame(name, rows, dated, True, key)}</div>')
        secs.append(f'<section class="sec{" on" if i == 0 else ""}" data-k="{key}"><div class="cols">{cols}</div></section>')
        chips.append(f'<button type="button" data-k="{key}" aria-pressed="{"true" if i == 0 else "false"}">{html.escape(name)}</button>')
        print(f"[목록 통일] {name} — 줄 {len(rows)}")
    js = ("<script>document.querySelectorAll('.chips button').forEach(function(b){b.onclick=function(){var k=b.getAttribute('data-k');"
          "document.querySelectorAll('.chips button').forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false');});"
          "document.querySelectorAll('.sec').forEach(function(s){s.classList.toggle('on',s.getAttribute('data-k')===k);});};});"
          "var h=location.hash.slice(1),b=h&&document.querySelector('.chips button[data-k=\"'+h+'\"]');if(b)b.click();</script>")
    page = ('<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>목록 페이지 통일 — 목업</title>'
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;700;800&family=Noto+Sans+KR:wght@400;700;800&display=swap">'
            f'<style>{CSS}</style></head><body><div class="top"><h1>전체 메뉴 목록 페이지 통일</h1><div class="chips">{"".join(chips)}</div></div>'
            + "".join(secs) + js + "</body></html>")
    out = os.path.join(OUT, "mock_list_unify.html")
    open(out, "w", encoding="utf-8").write(page)
    print(out)


if __name__ == "__main__":
    main()
