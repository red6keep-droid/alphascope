"""구글이 보는 홈 첫 화면 목업 — 자료가 오기 전(스크립트 없이) 홈이 어떻게 찍히나, 지금 ↔ 바꾼 뒤.

    python experiments/home-split/mock_crawl_view.py [출력 폴더]   # 기본 output/mock_crawl_view.html

지금 = origin/main 의 alphaflow-home.html · 바꾼 뒤 = 이 폴더의 alphaflow-home.html.
두 쪽 다 CSS + 첫 화면 마크업만 쓰고 스크립트는 넣지 않는다 — 구글 수집기가 스크립트를 다 돌리기 전에 찍는 화면과 같다.
아래 칸 = 그 화면에서 글자만 뽑은 것(구글 AI 가 읽는 글자) 중 '불러오' 가 든 줄.
"""
import html
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments"))
import state_git  # noqa: E402
from build_theme import extract  # noqa: E402


def page(src):
    p = extract(src)
    body = re.sub(r"<script\b.*?</script>", "", p["dashboard"], flags=re.S)
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<style>{p["css"]}</style></head><body data-home-mkt="us">{p["navbar"]}<main class="main-content">{body}</main>{p["footer"]}</body></html>'), body


def texts(body):
    """글자로 남는 '불러오' 줄 — data-nosnippet 이 붙은 것은 검색 요약에서 빠진다"""
    t = re.sub(r"<[^>]+>", "\n", body)
    return [x.strip() for x in html.unescape(t).split("\n") if "불러오" in x]


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "output")
    before = state_git.text("origin/main:alphaflow-home.html")
    if before is None:
        sys.exit("origin/main 의 alphaflow-home.html 을 읽지 못했다")
    after = io.open(os.path.join(ROOT, "alphaflow-home.html"), encoding="utf-8").read()
    (pb, bb), (pa, ba) = page(before), page(after)

    def side(key, title, doc, lines):
        found = "".join(f"<li>{html.escape(x)}</li>" for x in lines) or "<li class='none'>없음</li>"
        return (f'<section class="side" data-k="{key}" {"hidden" if key == "after" else ""}>'
                f'<div class="cap"><b>{title}</b> 구글 AI 가 읽는 글자 중 \'불러오\' 가 든 줄 <ul>{found}</ul></div>'
                f'<iframe srcdoc="{html.escape(doc, quote=True)}"></iframe></section>')

    out = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>구글이 보는 홈 첫 화면 · 불러오는 중 글자 빼기</title>
<style>
body{{margin:0;font:15px/1.5 -apple-system,"Apple SD Gothic Neo",sans-serif;background:#f6f7f9;color:#1d2127}}
.bar{{position:sticky;top:0;z-index:2;display:flex;gap:8px;padding:12px 16px;background:#fff;border-bottom:1px solid #e3e6eb}}
.bar button{{flex:1;height:44px;border:1px solid #e3e6eb;border-radius:10px;background:#fff;font:600 15px/1 inherit;color:#5b6370}}
.bar button[aria-pressed=true]{{background:#1d2127;border-color:#1d2127;color:#fff}}
.cap{{padding:12px 16px;color:#5b6370;font-size:13px}} .cap b{{display:block;color:#1d2127;font-size:15px;margin-bottom:4px}}
.cap ul{{margin:6px 0 0;padding-left:18px}} .cap li{{color:#B91C1C}} .cap li.none{{color:#166534}}
iframe{{display:block;width:100%;height:2400px;border:0;background:#fff}}
</style></head><body>
<div class="bar"><button type="button" data-k="before" aria-pressed="true">지금</button><button type="button" data-k="after" aria-pressed="false">바꾼 뒤</button></div>
{side("before", "지금 — 자료가 오기 전 홈(스크립트 없이)", pb, texts(bb))}
{side("after", "바꾼 뒤 — 같은 순간, 글자 없는 회색 막대", pa, texts(ba))}
<script>
document.querySelectorAll('.bar button').forEach(function (b) {{ b.onclick = function () {{
  document.querySelectorAll('.bar button').forEach(function (x) {{ x.setAttribute('aria-pressed', x === b); }});
  document.querySelectorAll('.side').forEach(function (s) {{ s.hidden = s.dataset.k !== b.dataset.k; }}); }}; }});
</script></body></html>"""
    os.makedirs(out_dir, exist_ok=True)
    fp = os.path.join(out_dir, "mock_crawl_view.html")
    io.open(fp, "w", encoding="utf-8", newline="\n").write(out)
    print(fp, "· 지금 줄", len(texts(bb)), "· 바꾼 뒤 줄", len(texts(ba)))


if __name__ == "__main__":
    main()
