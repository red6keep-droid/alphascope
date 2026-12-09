"""한국 사실 날짜별 페이지 목업 — gh-pages kr-facts.json(그날 사건별 사실) 하나로 그린다.

화면이 답하는 질문 = "오늘 한국 시장 소식 가운데 여러 곳이 같이 보도한 일은 무엇이고, 확인된 사실은 무엇인가".
사건 이름 · 보도 n곳 · 사실 줄(2곳 이상이 전한 줄, 받은 순서 그대로)에 작은 글자 넷을 더한다:
  분야(`보도 n곳` 앞) · 지난 날 사실의 날짜(줄 끝) · 관련 종목 그날 등락과 코스피 대비(같은 날 종가가 있는 종목만 숫자) · 같은 사건 Newfact 기사 연결.
사건 목록 위에 그날 자료를 모아 봐야 보이는 것 둘:
  같은 종류 사건이 여럿(어제 건수와 견줌 — --past 폴더에 어제 파일이 있을 때) · 앞으로 날짜가 정해진 일(사실의 날짜가 그날 뒤).
  같은 종류 묶음은 수집기 `topic` 값이 오기 전이라 아래 KINDS 낱말로 묶는다(목업용 — 놓치는 사건이 있을 수 있다).
AI 0 · 블로그 쓰기 0 — 로컬 HTML 만. 시세 = gh-pages kr.json(코스피) · search/kr.json · quick-kr 브랜치(있으면).

    python experiments/news-posts/mock_kr_facts_page.py [kr-facts.json] [--past <날짜 파일 폴더>]
파일을 주지 않으면 gh-pages 의 kr-facts.json 을 git show 로 읽는다. --past = 상태 저장소 kr-facts 브랜치의 kr/facts 폴더({날짜}.json).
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
    tail += ((" · " if by else "") + past) if past else ""
    tail = f' <span style="color:{dk.SUB};font-size:{dk.TINY};white-space:nowrap;">{tail}</span>' if tail else ""
    return (f'<span style="display:flex;align-items:flex-start;gap:9px;margin:6px 0 0;">'
            f'<span style="flex:none;width:4px;height:4px;margin-top:15px;border-radius:50%;background:#111;"></span>'
            f'<span style="min-width:0;font-size:{dk.BODY};line-height:34px;color:#333;{WRAP}">{dk.esc(f.get("what") or "")}{tail}</span></span>')


def stock_line(e, px, kospi):
    """관련 종목(한국 코드가 있는 것) 그날 등락 · 코스피 대비. 그날 종가가 아직 없으면 이름만."""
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


def event_item(e, day, px, kospi, urls):
    facts = [f for f in e.get("facts") or [] if (f.get("sources") or 0) >= 2]
    if not facts:
        return ""
    sector = (dk.esc(e["sector"]) + " · ") if (e.get("sector") or "").strip() else ""
    head = (f'<div style="display:flex;align-items:baseline;gap:10px;">'
            f'<span style="flex:1;min-width:0;font-size:20px;line-height:30px;font-weight:700;color:#111;{WRAP}">{dk.esc(e["event"])}</span>'
            f'<span style="flex:none;font-size:{dk.TINY};color:{dk.SUB};">{sector}보도 {e.get("sourceCount")}곳</span></div>')
    url = urls.get(e.get("post") or "")
    more = (f'<a href="{dk.esc(url)}" style="display:block;margin:8px 0 0 13px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:#111;font-weight:700;text-decoration:none;">'
            f'Newfact 기사 보기 ›</a>') if url else ""
    return head + "".join(fact_line(f, day) for f in facts) + stock_line(e, px, kospi) + more


KINDS = (("해킹 · 개인정보 유출", ("해킹", "사이버 공격", "개인정보 유출", "정보 유출", "랜섬웨어")),
         ("수주 · 공급 계약", ("수주", "공급 계약", "공급계약", "건조 계약")),
         ("품목 허가", ("품목허가", "품목 허가")))   # topic 값이 오면 이 표를 지운다


def shown(d):
    """화면에 나가는 사건 = 2곳 이상이 전한 사실 줄이 있는 사건."""
    return [e for e in events(d) if any((f.get("sources") or 0) >= 2 for f in e.get("facts") or [])]


def kind_of(e, words):
    text = e["event"] + " " + " ".join(f.get("what") or "" for f in e.get("facts") or [] if (f.get("sources") or 0) >= 2)
    return any(w in text for w in words)


def same_kind(evs, prev):
    """같은 종류 사건이 그날 둘 이상인 묶음 — 건수 많은 순. prev = 어제 사건(없으면 None → 견줌 없이)."""
    items = []
    for name, words in KINDS:
        hit = [e for e in evs if kind_of(e, words)]
        if len(hit) < 2:
            continue
        was = f'어제 {sum(1 for e in prev if kind_of(e, words))}건' if prev is not None else ""
        head = (f'<div style="display:flex;align-items:baseline;gap:10px;">'
                f'<span style="flex:1;min-width:0;font-size:20px;line-height:30px;font-weight:700;color:#111;{WRAP}">{dk.esc(name)} {len(hit)}건</span>'
                f'<span style="flex:none;font-size:{dk.TINY};color:{dk.SUB};">{was}</span></div>')
        rows = "".join(f'<span style="display:flex;align-items:flex-start;gap:9px;margin:6px 0 0;">'
                       f'<span style="flex:none;width:4px;height:4px;margin-top:15px;border-radius:50%;background:#111;"></span>'
                       f'<span style="min-width:0;font-size:{dk.BODY};line-height:34px;color:#333;{WRAP}">{dk.esc(e["event"])}'
                       f' <span style="color:{dk.SUB};font-size:{dk.TINY};white-space:nowrap;">보도 {e.get("sourceCount")}곳</span></span></span>' for e in hit)
        items.append((len(hit), head + rows))
    return [h for _, h in sorted(items, key=lambda x: -x[0])]


def ahead(evs, day):
    """앞으로 날짜가 정해진 일 — 사실의 날짜가 그날 뒤인 줄, 가까운 날부터."""
    rows = []
    for e in evs:
        for f in e.get("facts") or []:
            w = f.get("when") or ""
            if (f.get("sources") or 0) < 2 or not re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", w) or w[:len(day)] <= day[:len(w)]:
                continue
            y, mo, dd = (w.split("-") + ["", ""])[:3]
            label = (f"{int(mo)}월 {int(dd)}일" if dd else f"{int(mo)}월" if mo else "") if y == day[:4] else (f"{y}년" + (f" {int(mo)}월" if mo else "") + (f" {int(dd)}일" if dd else ""))
            by = (f.get("origin") or "").strip()
            tail = f' <span style="color:{dk.SUB};font-size:{dk.TINY};white-space:nowrap;">- {dk.esc(by)}</span>' if by else ""
            rows.append((w, f'<span style="display:block;font-size:20px;line-height:30px;font-weight:700;color:#111;">{label}</span>'
                            f'<span style="display:block;margin:6px 0 0;font-size:{dk.BODY};line-height:34px;color:#333;{WRAP}">{dk.esc(f.get("what") or "")}{tail}</span>'))
    return [h for _, h in sorted(rows, key=lambda x: x[0])]


def prev_events(past, day):
    import datetime
    p = os.path.join(past, f"{datetime.date.fromisoformat(day) - datetime.timedelta(days=1)}.json") if past else ""
    return shown(json.load(open(p, encoding="utf-8"))) if p and os.path.exists(p) else None


def main():
    args = sys.argv[1:]
    past = args.pop(args.index("--past") + 1) if "--past" in args else None
    args = [x for x in args if x != "--past"]
    d = load(args[0] if args else None)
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
    kinds, soon = same_kind(shown(d), prev_events(past, day)), ahead(evs, day)
    page = lead + (dk.section("오늘 같은 종류 사건이 여럿", dk.item_rules(kinds)) if kinds else "") + (dk.section("앞으로 날짜가 정해진 일", dk.item_rules(soon)) if soon else "") + dk.section(f"{m}월 {dd}일 사건 {len(items)}건", dk.more_list(items, noun="사건"))
    body = dk.WRAP_OPEN + page + dk.WRAP_CLOSE
    out = os.path.join(OUT, "mock_kr_facts_day.html")
    print(dk.write_mock(body, out, f"{m}월 {dd}일 한국 시장 사실 정리"), "· 사건", len(items), "· 같은 종류 묶음", len(kinds), "· 앞날 줄", len(soon), "· 코스피", kospi,
          "· 그날 등락 있는 종목", sum(1 for v in px.values() if v[0] is not None))


if __name__ == "__main__":
    main()
