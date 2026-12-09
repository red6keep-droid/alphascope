"""한국 사실 날짜별 페이지 목업 — gh-pages kr-facts.json(그날 사건별 사실) 하나로 그린다.

화면이 답하는 질문 = "오늘 한국 시장 소식 가운데 여러 곳이 같이 보도한 일은 무엇이고, 확인된 사실은 무엇인가".
A 등급만: 사건 이름 · 보도 n곳 · 사실 줄(2곳 이상이 전한 줄, 받은 순서 그대로). 나머지(종목 등락 · 분야 · 날짜 줄 · 글 연결)는 확인 뒤.
AI 0 · 블로그 쓰기 0 — 로컬 HTML 만.

    python experiments/news-posts/mock_kr_facts_page.py [kr-facts.json]
파일을 주지 않으면 gh-pages 의 kr-facts.json 을 git show 로 읽는다.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import design_kit as dk  # noqa: E402

OUT = os.path.join(HERE, "output")
WEEK = "월화수목금토일"
WRAP = "word-break:normal;overflow-wrap:break-word;"   # 본문 줄바꿈 = 글자 단위 (뉴스 · 시황 본문과 같게)


def load(path=None):
    if path:
        return json.load(open(path, encoding="utf-8"))
    raw = subprocess.run(["git", "show", "origin/gh-pages:kr-facts.json"], cwd=HERE, capture_output=True, check=True).stdout
    return json.loads(raw.decode("utf-8"))


def events(d):
    evs = [e for doc in d.get("facts") or [] for e in doc.get("events") or []]
    return sorted(evs, key=lambda e: -(e.get("sourceCount") or 0))   # 보도 많은 순 (홈 · 리포트와 같은 순서)


def fact_line(f):
    by = (f.get("origin") or "").strip()
    tail = f' <span style="color:{dk.SUB};font-size:{dk.TINY};white-space:nowrap;">- {dk.esc(by)}</span>' if by else ""
    return (f'<span style="display:flex;align-items:flex-start;gap:9px;margin:6px 0 0;">'
            f'<span style="flex:none;width:4px;height:4px;margin-top:15px;border-radius:50%;background:#111;"></span>'
            f'<span style="min-width:0;font-size:{dk.BODY};line-height:34px;color:#333;{WRAP}">{dk.esc(f.get("what") or "")}{tail}</span></span>')


def event_item(e):
    facts = [f for f in e.get("facts") or [] if (f.get("sources") or 0) >= 2]
    if not facts:
        return ""
    head = (f'<div style="display:flex;align-items:baseline;gap:10px;">'
            f'<span style="flex:1;min-width:0;font-size:20px;line-height:30px;font-weight:700;color:#111;{WRAP}">{dk.esc(e["event"])}</span>'
            f'<span style="flex:none;font-size:{dk.TINY};color:{dk.SUB};">보도 {e.get("sourceCount")}곳</span></div>')
    return head + "".join(fact_line(f) for f in facts)


def main():
    d = load(sys.argv[1] if len(sys.argv) > 1 else None)
    day = d["day"]
    y, m, dd = (int(x) for x in day.split("-"))
    import datetime
    wd = WEEK[datetime.date(y, m, dd).weekday()]
    items = [x for x in (event_item(e) for e in events(d)) if x]
    lead = (f'<p data-seo-lead="1" style="{dk.SEO_LEAD}{WRAP}">{m}월 {dd}일({wd}) 한국 시장 소식 가운데 두 곳 이상이 보도한 사건 '
            f'{len(items)}건과, 그 안에서 여러 곳이 같이 전한 사실입니다.</p>')
    body = dk.WRAP_OPEN + lead + dk.section(f"{m}월 {dd}일 사건 {len(items)}건", dk.more_list(items, noun="사건")) + dk.WRAP_CLOSE
    out = os.path.join(OUT, "mock_kr_facts_day.html")
    print(dk.write_mock(body, out, f"{m}월 {dd}일 한국 시장 사실 정리"), "· 사건", len(items))


if __name__ == "__main__":
    main()
