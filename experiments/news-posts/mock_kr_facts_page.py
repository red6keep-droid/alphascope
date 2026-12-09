"""한국 사실 날짜별 페이지 목업 — gh-pages kr-facts.json(그날 사건별 사실) 하나로 그린다.

화면이 답하는 질문 = "오늘 한국 시장 소식 가운데 여러 곳이 같이 보도한 일은 무엇이고, 확인된 사실은 무엇인가".
기본 화면 = A 등급만: 사건 이름 · 보도 n곳 · 사실 줄(2곳 이상이 전한 줄, 받은 순서 그대로).
B 등급 후보 여섯은 숨겨 두고, 목업 맨 위 단추(이름표)로 하나씩 켜 본다 — 발행 화면에는 단추가 없다.
  B1 관련 종목 그날 등락 · 코스피 대비(같은 날 종가가 있는 종목만 숫자)  B2 분야  B3 지난 날 사실의 날짜
  B4 같은 사건 Newfact 기사 연결  B5 논의 중 라벨  B6 여러 곳이 같은 값으로 전한 숫자(툴팁)
AI 0 · 블로그 쓰기 0 — 로컬 HTML 만. 시세 = gh-pages kr.json(코스피) · search/kr.json · quick-kr 브랜치(있으면).

    python experiments/news-posts/mock_kr_facts_page.py [kr-facts.json]
파일을 주지 않으면 gh-pages 의 kr-facts.json 을 git show 로 읽는다.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import design_kit as dk  # noqa: E402

OUT = os.path.join(HERE, "output")
WEEK = "월화수목금토일"
WRAP = "word-break:normal;overflow-wrap:break-word;"   # 본문 줄바꿈 = 글자 단위 (뉴스 · 시황 본문과 같게)


def _git(ref):
    r = subprocess.run(["git", "show", ref], cwd=HERE, capture_output=True)
    return json.loads(r.stdout.decode("utf-8")) if r.returncode == 0 and r.stdout else None


def load(path=None):
    if path:
        return json.load(open(path, encoding="utf-8"))
    return _git("origin/gh-pages:kr-facts.json")


def prices(day, codes):
    """그날 종가 등락 {코드: (등락 %, 종목 페이지 주소)} · 코스피 등락. 기준일이 그날과 다른 값은 쓰지 않는다."""
    out, kospi = {}, None
    kr = _git("origin/gh-pages:kr.json") or {}
    for i in kr.get("indices") or []:
        if i.get("name") == "코스피" and i.get("day") == day:
            kospi = i.get("chg_pct")
    for st in (_git("origin/gh-pages:search/kr.json") or {}).get("stocks") or []:
        c, p = st["s"].split(".")[0], st.get("p") or {}
        out[c] = (p.get("chg") if p.get("d") == day else None, st.get("u"))
    for c in codes:
        if (out.get(c) or (None,))[0] is None:
            q = _git(f"origin/quick-kr:kr/{c}.json") or {}
            v = (q.get("chg") or {}).get("1d") if q.get("d") == day else None
            out[c] = (v, (out.get(c) or (None, None))[1])
    return out, kospi


def post_urls():
    return {p.get("slug"): p.get("url") for p in (_git("origin/gh-pages:news-posts.json") or {}).get("recent") or []}


def events(d):
    evs = [e for doc in d.get("facts") or [] for e in doc.get("events") or []]
    return sorted(evs, key=lambda e: -(e.get("sourceCount") or 0))   # 보도 많은 순 (홈 · 리포트와 같은 순서)


def b(n, html, tag="span"):
    """B 등급 후보 — 숨겨 두고 맨 위 단추가 켠다."""
    return f'<{tag} data-b="{n}" hidden>{html}</{tag}>' if html else ""


def past_day(when, day):
    """사실이 그날보다 앞선 날의 일이면 짧은 날짜(`12.07` · `10월` · `2025.09`), 아니면 ""."""
    m = re.fullmatch(r"(\d{4})-(\d{2})(?:-(\d{2}))?", when or "")
    if not m:
        return ""
    y, mo, dd = m.groups()
    if dd:
        return "" if when >= day else (f"{mo}.{dd}" if y == day[:4] else f"{y}.{mo}.{dd}")
    return "" if when >= day[:7] else (f"{int(mo)}월" if y == day[:4] else f"{y}.{mo}")


def fact_line(f, day):
    by = (f.get("origin") or "").strip()
    past = past_day(f.get("when"), day)
    tail = f"- {dk.esc(by)}" if by else ""
    tail += b(3, (" · " if by else "") + past) if past else ""
    tail = f' <span style="color:{dk.SUB};font-size:{dk.TINY};white-space:nowrap;">{tail}</span>' if tail else ""
    return (f'<span style="display:flex;align-items:flex-start;gap:9px;margin:6px 0 0;">'
            f'<span style="flex:none;width:4px;height:4px;margin-top:15px;border-radius:50%;background:#111;"></span>'
            f'<span style="min-width:0;font-size:{dk.BODY};line-height:34px;color:#333;{WRAP}">{dk.esc(f.get("what") or "")}{tail}</span></span>')


def stock_line(e, px, kospi):
    """B1 — 관련 종목(한국 코드가 있는 것) 그날 등락 · 코스피 대비. 그날 종가가 아직 없으면 이름만."""
    parts = []
    for st in e.get("stocks") or []:
        c = st.get("code")
        if not c:
            continue
        chg, url = px.get(c) or (None, None)
        name = f'<a href="{dk.esc(url)}" style="color:#111;text-decoration:none;font-weight:700;">{dk.esc(st["name"])}</a>' if url else f'<b style="color:#111;">{dk.esc(st["name"])}</b>'
        if chg is not None:
            name += " " + dk.arrow(chg)
            if kospi is not None:
                d = chg - kospi
                name += f' <span style="white-space:nowrap;">(코스피 대비 {"+" if d > 0 else "−" if d < 0 else ""}{abs(d):.2f}%p)</span>'
        parts.append(name)
    if not parts:
        return ""
    return f'<span style="display:block;margin:8px 0 0 13px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.SUB};">{" · ".join(parts)}</span>'


def agreed_tip(e):
    """B6 — 여러 곳이 같은 값으로 전한 숫자."""
    ns = [n for n in e.get("numbers") or [] if n.get("agreed")]
    if not ns:
        return ""
    rows = "\n".join(f'{n.get("name")} {n.get("value")}{"" if str(n.get("value") or "").endswith(n.get("unit") or "") else n.get("unit")}' for n in ns)
    return dk.tip(f"여러 곳이 같은 값으로 전한 숫자 {len(ns)}개\n{rows}")


def event_item(e, day, px, kospi, urls):
    facts = [f for f in e.get("facts") or [] if (f.get("sources") or 0) >= 2]
    if not facts:
        return ""
    stage = b(5, dk.pill("논의 중", "uncertain")) if e.get("stage") == "discussing" else ""
    sector = b(2, dk.esc(e["sector"]) + " · ") if (e.get("sector") or "").strip() else ""
    head = (f'<div style="display:flex;align-items:baseline;gap:10px;position:relative;">'
            f'<span style="flex:1;min-width:0;font-size:20px;line-height:30px;font-weight:700;color:#111;{WRAP}">{dk.esc(e["event"])}{stage}</span>'
            f'<span style="flex:none;font-size:{dk.TINY};color:{dk.SUB};">{sector}보도 {e.get("sourceCount")}곳{b(6, agreed_tip(e))}</span></div>')
    url = urls.get(e.get("post") or "")
    more = (f'<a href="{dk.esc(url)}" style="display:block;margin:8px 0 0 13px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:#111;font-weight:700;text-decoration:none;">'
            f'Newfact 기사 보기 ›</a>') if url else ""
    return head + "".join(fact_line(f, day) for f in facts) + b(1, stock_line(e, px, kospi)) + b(4, more)


OPTS = (("1", "관련 종목 그날 등락"), ("2", "분야"), ("3", "지난 날 사실의 날짜"), ("4", "Newfact 기사 연결"), ("5", "논의 중 라벨"), ("6", "같은 값으로 전한 숫자"))
BTN = "font:inherit;font-size:14px;line-height:20px;padding:5px 9px;border-radius:8px;border:1px solid #CBD5E1;background:#fff;color:#111;cursor:pointer;"


def controls(html):
    """목업 조작 줄 — 발행 화면에는 없다. B 후보를 하나씩 켜 본다(켠 것은 검은 단추). 괄호 = 그 후보가 보이는 자리 수."""
    n = {k: len(re.findall(f'data-b="{k}"', html)) for k, _ in OPTS}
    btns = '<button type="button" data-bopt="0" style="' + BTN + '">지금 (A 등급만)</button>' + "".join(
        f'<button type="button" data-bopt="{k}" style="{BTN}">B{k} {dk.esc(t)} ({n[k]}곳)</button>' for k, t in OPTS)
    js = ("<script>(function(){var bar=document.currentScript.parentNode,on={};function paint(){"
          "document.querySelectorAll('[data-b]').forEach(function(x){x.hidden=!on[x.getAttribute('data-b')];});"
          "var any=Object.keys(on).some(function(k){return on[k];});"
          "bar.querySelectorAll('[data-bopt]').forEach(function(x){var k=x.getAttribute('data-bopt'),a=k==='0'?!any:!!on[k];"
          "x.style.background=a?'#111':'#fff';x.style.color=a?'#fff':'#111';});"
          "document.querySelectorAll('[data-more-list] li[hidden]').forEach(function(x){x.hidden=false;});"
          "document.querySelectorAll('[data-more-btn]').forEach(function(x){x.hidden=true;});}"
          "bar.addEventListener('click',function(ev){var t=ev.target.closest('[data-bopt]');if(!t)return;var k=t.getAttribute('data-bopt');"
          "if(k==='0'){on={};document.querySelectorAll('[data-b]').forEach(function(x){x.hidden=true;});"
          "bar.querySelectorAll('[data-bopt]').forEach(function(x){var a=x.getAttribute('data-bopt')==='0';x.style.background=a?'#111':'#fff';x.style.color=a?'#fff':'#111';});return;}"
          "on[k]=!on[k];paint();});"
          "bar.querySelector('[data-bopt=\"0\"]').style.background='#111';bar.querySelector('[data-bopt=\"0\"]').style.color='#fff';})();</script>")
    return (f'<div style="margin:0 0 18px;padding:10px 12px;border:1px dashed #94A3B8;border-radius:10px;background:#F8FAFC;">'
            f'<div style="font-size:14px;line-height:20px;color:{dk.SUB};margin:0 0 8px;">목업 조작 (발행 화면에는 없음) — B 등급 후보를 하나씩 켜 봅니다. 켜면 접힌 사건도 모두 펼칩니다.</div>'
            f'<div style="display:flex;flex-wrap:wrap;gap:6px;">{btns}</div>{js}</div>')


def main():
    d = load(sys.argv[1] if len(sys.argv) > 1 else None)
    day = d["day"]
    y, m, dd = (int(x) for x in day.split("-"))
    import datetime
    wd = WEEK[datetime.date(y, m, dd).weekday()]
    evs = events(d)
    px, kospi = prices(day, {st["code"] for e in evs for st in e.get("stocks") or [] if st.get("code")})
    urls = post_urls()
    items = [x for x in (event_item(e, day, px, kospi, urls) for e in evs) if x]
    lead = (f'<p data-seo-lead="1" style="{dk.SEO_LEAD}{WRAP}">{m}월 {dd}일({wd}) 한국 시장 소식 가운데 두 곳 이상이 보도한 사건 '
            f'{len(items)}건과, 그 안에서 여러 곳이 같이 전한 사실입니다.</p>')
    page = lead + dk.section(f"{m}월 {dd}일 사건 {len(items)}건", dk.more_list(items, noun="사건"))
    body = dk.WRAP_OPEN + controls(page) + page + dk.WRAP_CLOSE
    out = os.path.join(OUT, "mock_kr_facts_day.html")
    print(dk.write_mock(body, out, f"{m}월 {dd}일 한국 시장 사실 정리"), "· 사건", len(items), "· 코스피", kospi,
          "· 그날 등락 있는 종목", sum(1 for v in px.values() if v[0] is not None))


if __name__ == "__main__":
    main()
