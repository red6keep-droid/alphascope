"""Newfact 칼럼 목록 페이지(/p/columns.html) — 전체 메뉴 `Newfact 칼럼` 이 여는 곳. 주식 공부 목록(course/render_list.py)과 같은 줄 꼴.

    .venv/bin/python experiments/future-diary/render_column_list.py              # output/mock_column_list.html (+ _pages 시연판)
    .venv/bin/python experiments/future-diary/render_column_list.py --publish    # Blogger 고정 페이지 만들기 · 고치기 (publish_column.py 가 발행 뒤 부름)

- 머리 줄 = 칼럼 글 화면과 같은 `로고 | 칼럼`. 줄 = 날짜 · 제목 · 첫 문단 2줄 + 오른쪽에 그 편의 홈 배너 캐릭터, 최신 편 먼저. 첫 문단 = 초안(비공개 문서 저장소). 자료 = published.json(발행기가 씀) — 편이 나올 때만 갱신.
- 10편이 넘으면 아래에 페이지 번호. 모든 줄은 HTML 에 다 있고(검색엔진이 읽음) 글 안 스크립트가 10줄씩 보여 준다.
- AI · 수집 0. Blogger 쓰기 = 편 하나 발행 때 1번(내용이 같으면 건너뜀).
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "course"))
import render_course as RC  # noqa: E402

dk = RC.dk
PJ = os.path.join(HERE, "published.json")
OUT = os.path.join(HERE, "output", "mock_column_list.html")
KEY, TITLE = "columns", "Newfact 칼럼"   # 주소 /p/columns.html (처음 만들 때 정해짐 — 바꾸지 않음)
PER_PAGE = 10
ART = 72   # 줄 오른쪽 캐릭터 한 변 — 날짜 · 제목 · 본문 2줄 높이에 맞춤
# 페이지 넘김 — 번호 단추(정사각 40, 지금 쪽 = 검정 바탕). 스크립트가 없으면 모든 줄이 보인다
PAGER_JS = ("<script>(function(){var box=document.querySelector('[data-col-list]');if(!box)return;var rows=box.querySelectorAll('[data-col-row]'),per=%d,n=Math.ceil(rows.length/per);"
            "if(n<2)return;var nav=document.querySelector('[data-col-pager]');function go(p){for(var i=0;i<rows.length;i++)rows[i].style.display=(Math.floor(i/per)===p)?'flex':'none';"
            "var b=nav.querySelectorAll('button');for(var k=0;k<b.length;k++){var on=k===p;b[k].style.background=on?'#111':'#fff';b[k].style.color=on?'#fff':'#111';b[k].setAttribute('aria-current',on?'page':'false');}}"
            "for(var p=0;p<n;p++){var b=document.createElement('button');b.type='button';b.textContent=p+1;"
            "b.style.cssText='width:40px;height:40px;border:1px solid #E2E8F0;border-radius:8px;font-size:15px;font-weight:700;cursor:pointer;';"
            "(function(q){b.addEventListener('click',function(){go(q);box.scrollIntoView({block:'start'});});})(p);nav.appendChild(b);}nav.hidden=false;go(0);})();</script>") % PER_PAGE


def lead(name):
    """초안 첫 문단(제목 · `>` 메모 다음 첫 글 줄) — 강조 표시를 지운 글자만. 화면은 2줄에서 자른다(…)."""
    sys.path.insert(0, HERE)
    import column_check as CC
    f = os.path.join(CC.DRAFTS, name)
    if not os.path.exists(f):
        return ""
    for ln in open(f, encoding="utf-8").read().splitlines():
        t = ln.strip()
        if t and not t.startswith(("#", ">", "[", "-", "|", "==")):
            return re.sub(r"\*\*|==|!!|\+\+", "", t)
    return ""


def rows_of(done):
    """published.json → 최신 편 먼저 [(제목, 주소, 그림 파일, 날짜 2026.12.06, 첫 문단)]. 같은 날 나온 편은 나중에 적힌 편이 위."""
    keys = list(done)
    order = sorted(range(len(keys)), key=lambda k: (done[keys[k]].get("published", ""), k), reverse=True)
    out = []
    for k in order:
        c = done[keys[k]]
        img = c.get("img", {})
        out.append((c.get("title", ""), c.get("url", "#"), img.get("kr") if isinstance(img, dict) else img,
                    c.get("published", "").replace("-", "."), lead(keys[k])))
    return out


def page(rows):
    lines = []
    for t, url, img, day, txt in rows:
        art = (f'<img src="{RC.img_src(RC.CHAR_DIR, os.path.splitext(img)[0])}" alt="" width="{ART}" height="{ART}" '
               f'style="flex:none;display:block;width:{ART}px;height:{ART}px;margin:0 0 0 12px;max-width:none;border-radius:0;">') if img else ""
        # 글 목록 화면(테마 .post-card)과 같은 글자: 날짜 14 Inter 회색 · 제목 17 굵게 · 본문 16 회색 2줄(넘치면 …)
        lines.append(f'<a data-col-row="1" href="{html.escape(url)}" style="display:flex;align-items:center;padding:18px {dk.ALIGN_PX}px;border-top:1px solid #E2E8F0;text-decoration:none;color:inherit;">'
                     '<span style="flex:1 1 auto;min-width:0;display:flex;flex-direction:column;gap:8px;">'
                     f'<span style="font-family:Inter,sans-serif;font-size:14px;line-height:20px;color:#94A3B8;">{html.escape(day)}</span>'
                     f'<span style="font-size:17px;line-height:25px;font-weight:700;letter-spacing:-.3px;color:#111;word-break:keep-all;">{html.escape(t)}</span>'
                     f'<span style="display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;font-size:16px;line-height:27px;color:#6B7280;">{html.escape(txt)}</span>'
                     f'</span>{art}</a>')
    body = (f'<div data-col-list="1" style="margin:12px 0 0;background:#fff;border:1px solid #E2E8F0;border-radius:12px;overflow:hidden;padding:0 10px;">'
            + "".join(lines).replace("border-top:1px solid #E2E8F0;", "border-top:0;", 1) + '</div>'
            '<div data-col-pager="1" hidden style="display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin:20px 0 0;"></div>')
    # 머리 줄 = 칼럼 글 화면과 같은 `로고 | 칼럼`(테마 data-head-logo) — 큰 제목 없음
    return ('<span data-head-label="칼럼" data-head-logo="칼럼" hidden></span>'
            + dk.WRAP_OPEN + body + dk.WRAP_CLOSE + PAGER_JS)


def publish(dry=False):
    """고정 페이지 게시 — 주식 공부 목록과 같은 게시기(stock-radar/publish_pages, 429 백오프 · 해시가 같으면 건너뜀)."""
    sys.path[:0] = [os.path.join(ROOT, "experiments", "stock-radar"), os.path.join(ROOT, "experiments", "daily-report"), os.path.join(ROOT, "experiments", "course")]
    import publish_course as PC
    import publish_pages as PP
    import universe as U
    RC.IMG_BASE = "https://img.newfact.app/study/"
    PC._env()
    out = os.path.join(HERE, "output")
    os.makedirs(out, exist_ok=True)
    body = os.path.join(out, "column_list_page.html")
    open(body, "w", encoding="utf-8").write(page(rows_of(json.load(open(PJ, encoding="utf-8")))))
    PP.targets = lambda only=None: [(KEY, TITLE, KEY, f"{U.BLOG}/p/{KEY}.html", body)]
    PP.HASHES = os.path.join(out, "page_hashes.json")
    PP.PAGES_LIVE = os.path.join(out, "pages_live.json")
    PP._body = lambda path: open(path, encoding="utf-8").read()
    return PP.publish(dry=dry)


def main():
    if "--publish" in sys.argv or "--dry" in sys.argv:
        sys.exit(0 if publish(dry="--dry" in sys.argv) else 1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sys.path.insert(0, HERE)
    import mock_future_diary as MFD   # 목업 머리 줄 로고(LOGO_TPL · HEAD_LOGO_JS) — 칼럼 글 목업과 같은 것
    done = json.load(open(PJ, encoding="utf-8"))
    mock = {"산타-랠리-2026-초안.md": "mock_future_santa.html", "양자-컴퓨터-2026-초안.md": "mock_future_quantum.html",
            "테슬라-스페이스X-2026-초안.md": "mock_future_tesla_spacex.html", "테슬라-스페이스X-시장-2026-초안.md": "mock_future_tesla_spacex_market.html"}
    done = {k: {**v, "url": mock.get(k, v.get("url"))} for k, v in done.items()}
    rows = rows_of(done)
    for path, rs, note in ((OUT, rows, "지금 4편"), (OUT.replace(".html", "_pages.html"), rows * 3, "페이지 넘김 시연 — 같은 4편을 3번 되풀이한 12줄")):
        p = dk.write_mock(MFD.LOGO_TPL + page(rs), path, TITLE + " — " + note)
        if p:
            pg = open(p, encoding="utf-8").read().replace("</body>", RC.MOCK_HEAD_JS + MFD.HEAD_LOGO_JS + "</body>", 1)
            open(p, "w", encoding="utf-8").write(pg)
        print(f"[칼럼 목록] {note} → {p}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
