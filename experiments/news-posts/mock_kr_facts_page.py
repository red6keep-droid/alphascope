"""한국 사실 날짜별 페이지 목업 — gh-pages kr-facts.json(그날 사건별 사실) 하나로 그린다.

화면이 답하는 질문 = "오늘 한국 시장 소식 가운데 여러 곳이 같이 보도한 일은 무엇이고, 확인된 사실은 무엇인가".
모양 = 가이드라인 10절 뉴스 목록(dk.news_item: 제목 17/31 · 줄 16/26 · 맨 아래 메타 14/20, 구분선 목록 dk.more_list · item_rules) — 리포트 `한국 주요 뉴스` 와 같은 꼴.
  목록 = 사건 이름(길어도 그대로) + 첫 사실 줄 한 줄(넘치면 …). 줄을 누르면 팝업(dk.news_pop_body)에 사실 줄 전부(줄 끝 출처 기관 · 지난 날 날짜) ·\n  관련 종목 그날 등락과 코스피 대비 · Newfact 기사 연결 · 메타(분야 · 보도 n곳). 사실 줄이 하나여도 팝업.
사건 목록 위 = 머리 없는 강조 카드 하나(dk.emph_list): 가장 많이 보도된 사건 · 같은 종류 사건 묶음(어제 건수와 견줌 — --past 폴더에 어제 파일이 있을 때).
  머리 문장 · 따로 떼어 낸 구획(가장 많이 전한 사실 · 분야별 막대 · 앞날 일정)은 사건 목록과 겹쳐 두지 않는다.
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
sys.path.insert(0, HERE)
import design_kit as dk  # noqa: E402
import news_render as NR  # noqa: E402  사건 고르기 · 사실 줄 글 = 리포트와 같은 함수
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "daily-report"))
import news_pick as NP  # noqa: E402  분야 탭 = 한국 증시 리포트 뉴스 탭과 같은 묶음(NP.tab_of · TAB_GROUP)

OUT = os.path.join(HERE, "output")
WRAP = "word-break:normal;overflow-wrap:break-word;"   # 본문 줄바꿈 = 글자 단위 (뉴스 · 시황 본문과 같게)


def _git(ref):
    r = subprocess.run(["git", "show", ref], cwd=HERE, capture_output=True)
    return json.loads(r.stdout.decode("utf-8")) if r.returncode == 0 and r.stdout else None


def load(path=None):
    if path:
        return json.load(open(path, encoding="utf-8"))
    return _git("origin/gh-pages:kr-facts.json")


SYMS = {}   # 종목 코드 → 야후 꼴 기호(005930.KS) — 로고 찾기용, prices() 가 채운다
NOW = {}    # 종목 코드 → (현재 가격, 등락 %, 기준일) — 블로그 검색 목록 search/kr.json → 없으면 간단 종목 quick-kr 최신 값, 팝업 관련 종목 (사용자 12-10)
CAPS = {}   # 종목 코드 → 시가총액 — `중요 이슈` 묶음 대표 고르기용, prices() 가 채운다


def prices(day, codes):
    """그날 종가 등락 {코드: (등락 %, 종목 페이지 주소)} · 코스피 등락. 기준일이 그날과 다른 값은 쓰지 않는다."""
    out, kospi = {}, None
    SYMS.clear()
    CAPS.clear()
    NOW.clear()
    kr = _git("origin/gh-pages:kr.json") or {}
    for i in kr.get("indices") or []:
        if i.get("name") == "코스피" and i.get("day") == day:
            kospi = i.get("chg_pct")
    for st in (_git("origin/gh-pages:search/kr.json") or {}).get("stocks") or []:
        c, p = st["s"].split(".")[0], st.get("p") or {}
        out[c] = (p.get("chg") if p.get("d") == day else None, st.get("u"))
        SYMS[c] = st["s"]
        CAPS[c] = st.get("cap") or 0
        if p.get("c") is not None:
            NOW[c] = (p["c"], p.get("chg"), p.get("d"))
    for c in codes:
        if (out.get(c) or (None,))[0] is None:
            q = _git(f"origin/quick-kr:kr/{c}.json") or {}
            v = (q.get("chg") or {}).get("1d") if q.get("d") == day else past_chg(q, day)
            out[c] = (v, (out.get(c) or (None, None))[1])
            if c not in NOW and q.get("c") is not None:   # 검색 목록(35종목) 밖 = 간단 종목 파일의 최신 값
                NOW[c] = (float(q["c"]), (q.get("chg") or {}).get("1d"), q.get("d"))
    return out, kospi


def past_chg(q, day):
    """지난 날 등락(목업용) — quick-kr 일봉 종가 px(끝 = q["d"])에서 평일 수만큼 거슬러 그날 · 전날 종가로. 휴장일이 끼면 하루 어긋날 수 있다."""
    import datetime
    px, d = q.get("px") or [], q.get("d")
    if not d or day > d:
        return None
    a, b = datetime.date.fromisoformat(day), datetime.date.fromisoformat(d)
    k = sum(1 for i in range((b - a).days) if (a + datetime.timedelta(days=i + 1)).weekday() < 5)   # 그날 뒤 ~ d 까지 평일 수
    if len(px) < k + 2 or not px[-2 - k]:
        return None
    return round((px[-1 - k] / px[-2 - k] - 1) * 100, 2)


def post_urls():
    return {p.get("slug"): p.get("url") for p in (_git("origin/gh-pages:news-posts.json") or {}).get("recent") or []}


def events(d):
    """화면에 나가는 사건 = 2곳 이상 보도 · 2곳 이상이 전한 사실 줄이 있는 사건, 보도 많은 순 (리포트 NR.fact_events 와 같은 고르기)."""
    return [e for e in NR.fact_events(d.get("facts") or []) if lines_of(e)]


def lines_of(e):
    return [f for f in e.get("facts") or [] if (f.get("sources") or 0) >= NR.FACTS_MIN_SOURCES]


def past_day(when, day):
    """사실이 그날보다 앞선 날의 일이면 짧은 날짜(`12.07` · `10월` · `2025.09`), 아니면 ""."""
    m = re.fullmatch(r"(\d{4})-(\d{2})(?:-(\d{2}))?", when or "")
    if not m:
        return ""
    y, mo, dd = m.groups()
    if dd:
        return "" if when >= day else (f"{mo}.{dd}" if y == day[:4] else f"{y}.{mo}.{dd}")
    return "" if when >= day[:7] else (f"{int(mo)}월" if y == day[:4] else f"{y}.{mo}")


SUM = dk.NEWS_SUM + WRAP                      # 사실 줄 = 뉴스 요약 줄 16/26 #333
META = f"color:{dk.SUB};font-size:{dk.TINY};line-height:{dk.LH_TINY};"   # 메타 · 꼬리 14/20 회색


def tail(by, extra=""):
    t = " · ".join(x for x in (by, extra) if x)
    return f' <span style="color:{dk.SUB};font-size:{dk.TINY};white-space:nowrap;">- {dk.esc(t)}</span>' if t else ""


def dot_line(html):
    """사실 한 줄 — 3px 점 + 16/26."""
    return (f'<span style="display:flex;align-items:flex-start;gap:8px;margin:4px 0 0;">'
            f'<span style="flex:none;width:3px;height:3px;margin-top:12px;border-radius:50%;background:#111;"></span>'
            f'<span style="{SUM}margin-top:0;min-width:0;">{html}</span></span>')


def fact_html(f, day):
    line, by = NR.fact_parts(f)
    return dk.esc(line) + tail(by, past_day(f.get("when"), day))


def stock_line(e, px, kospi):
    """팝업 관련 종목 = 리포트 뉴스 탭 팝업과 같은 꼴(연한 바탕) · 종목마다 한 줄: 로고 · 이름(종목 페이지 링크) 왼쪽, 현재 가격 + 등락 오른쪽 (사용자 12-10).
    한국 코드가 있고 블로그 검색 목록에 시세가 있는 종목만."""
    cells = []
    for st in e.get("stocks") or []:
        c = st.get("code")
        if not c or c not in NOW:
            continue
        price, chg, _ = NOW[c]
        url = (px.get(c) or (None, None))[1]
        logo = dk.name_logo(SYMS.get(c) or f"{c}.KS", st["name"], size=20).replace("margin-right:8px;", "margin-right:6px;", 1)
        nm = f'<a href="{dk.esc(url)}" style="color:#111;text-decoration:none;min-width:0;overflow:hidden;text-overflow:ellipsis;">{dk.esc(st["name"])}</a>' if url else f'<span style="min-width:0;overflow:hidden;text-overflow:ellipsis;">{dk.esc(st["name"])}</span>'
        val = f'<span style="color:#111;">{price:,.0f}원</span> ' + dk.emph_tri(dk.arrow(chg), px=dk.tri_px(14))   # 현재 가격 + 등락, 삼각형 = 글자 15 의 tri_px(디자인 규칙 80%) (사용자 12-10)
        cells.append(f'<span style="display:flex;align-items:center;justify-content:space-between;gap:12px;min-width:0;padding:6px 0;">'
                     f'<span style="display:flex;align-items:center;min-width:0;color:#111;white-space:nowrap;">{logo}{nm}</span>'
                     f'<span style="flex:none;white-space:nowrap;font-size:{dk.TINY};">{val}</span></span>')   # 가격 · 등락 = 한 단계 작게 15 → 14 (사용자 12-10)   # 종목마다 한 줄: 왼쪽 로고 · 이름, 오른쪽 가격 · 등락 (사용자 12-10)
    if not cells:
        return ""
    return (f'<div data-no-tri="1" style="margin:34px 0 0 10px;padding:8px 12px;background:#F8FAFC;border-radius:8px;font-size:15px;line-height:23px;">{"".join(cells[:6])}</div>')   # 두 열 → 한 열 (사용자 12-10)


ONE_LINE = "display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;"   # 목록의 사실 줄 = 한 줄, 넘치면 …




UPDOWN_KO = {"positive": "상승 의견", "negative": "하락 의견", "uncertain": "판단 유보", "neutral": "중립"}   # 인물 발언 레이더와 같은 말(people_section · trump_bridge.DIR_KO) — 방향 라벨 시안 (사용자 12-10)
UPDOWN = False   # True = 방향 라벨을 인물 레이더 상자(▲ 상승 의견 · ▼ 하락 의견 · — 중립)로 — 목업만, 확정되면 기본값으로


def use_updown():
    """목업에서만 방향 라벨 · 방향 막대 범례를 인물 레이더 말로 — 확정되면 기본값으로 옮기고 이 함수를 지운다(발행기는 부르지 않음)."""
    global UPDOWN
    UPDOWN = True
    dk.DIR_KO = UPDOWN_KO


def dir_label(d):
    if not UPDOWN:
        return dk.pill(dk.DIR_KO[d], d, bare=True)
    import people_section as PS   # 인물 발언 레이더 쪽 라벨 상자 = tech_signals.box 작은 꼴(분야 라벨과 같은 크기)
    kind, word = {"positive": ("up", "상승 의견"), "negative": ("down", "하락 의견"), "uncertain": ("flat", "판단 유보")}.get(d, ("flat", "중립"))
    return PS._box(kind, word, small=True)


def labels_html(tab, d):
    """줄 라벨 = 분야 탭 이름 · 방향(긍정 · 부정 · 불확실 · 중립) — 한국 증시 리포트 뉴스 줄과 같은 알약 (사용자 12-10)."""
    return dk.pill(tab, bare=True) + " " + dir_label(d)


def fact_tab(e):
    return NP.tab_of(dk.ISSUE_KO.get(e.get("cat"), "그 밖"))


def fact_dir(e):
    return NR.DIR_KIND.get(e.get("direction"), "neutral")


def media_dir(it):
    return it.get("dir") if it.get("dir") in ("positive", "negative", "uncertain") else "neutral"


def hm(t):
    """줄 시각 = `12.10 14:05` (한국 시각) — 홈 `오늘의 Newfact` 줄 메타와 같은 꼴, 라벨 옆 (사용자 12-10)."""
    return t.strftime("%m.%d %H:%M") if t else ""


def post_tab_dir(p, e=None):
    """Newfact 글 줄 라벨 = 글의 분야 · 방향(news-posts.json cat · direction) — 없으면(옛 글) 같은 사건 사실의 값, 그것도 없으면 None (사용자 12-10)."""
    cat = p.get("cat") or (e or {}).get("cat")
    if not cat:
        return None, None
    return NP.tab_of(dk.ISSUE_KO.get(cat, "그 밖")), NR.DIR_KIND.get(p.get("direction") or (e or {}).get("direction"), "neutral")


POP_LH = dk.POP_LH + 3   # 팝업 글머리 줄 행간 28 → 31 (사용자 12-10)


def pop_lines(body):
    """팝업 글머리 줄 행간 +3 · 점은 늘어난 반행간만큼 아래로."""
    return (body.replace(f"line-height:{dk.POP_LH}px;color:#333;", f"line-height:{POP_LH}px;color:#333;")
            .replace("margin-top:12px;border-radius:50%", "margin-top:13px;border-radius:50%"))


def event_item(e, day, px, kospi, urls, post=None, when=None):
    """목록 한 줄 = 제목(길어도 그대로) + 첫 사실 줄 한 줄(넘치면 …). 줄 전체를 누르면 팝업에 사실 줄 전부 · 관련 종목 · 기사 연결 · 메타."""
    facts = lines_of(e)
    title = NR.FN.plain(e["event"])
    first = NR.fact_parts(facts[0])[0]
    if post:   # 같은 사건으로 쓴 그날 Newfact 글이 있으면 줄 = 글 제목 · 글 요약(홈 `오늘의 Newfact` 와 같은 규칙: 같은 사건은 글 줄만), 누르면 사건 팝업
        title, first = post["title"], NR._first_sentence(post.get("summary"))
    row = f'<span style="{SUM}{ONE_LINE}margin:1px 0 0;min-width:0;">{dk.esc(first)}</span>'   # 글머리표 없음 · 제목과 보이는 사이 16 → 13(20% 좁게, 위 여백 4 → 1) (사용자 12-09)
    item = dk.news_item(nf_title(title) if post else dk.esc(title), None, "", [row], dk.pill_row(labels_html(fact_tab(e), fact_dir(e))), [hm(when)])   # 라벨 옆 시각 (사용자 12-10)
    pid = dk.news_pop_id("krf", e["event"])
    body = dk.news_pop_body(pid, title, [(NR.fact_parts(f)[0], " · ".join(x for x in (NR.fact_parts(f)[1], past_day(f.get("when"), day)) if x)) for f in facts])
    extra = stock_line(e, px, kospi)
    url = urls.get(e.get("post") or "")
    meta = f'{fact_tab(e)} · 보도 {e.get("sourceCount")}곳'   # 분야 = 목록 라벨과 같은 분야 탭 이름 (사용자 12-10, 옛 AI 업종 sector)
    link = (f'<a href="{dk.esc(url)}" style="flex:none;display:inline-flex;align-items:center;gap:5px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:#111;font-weight:700;text-decoration:none;">'
            f'{NR.NF_MARK.replace("display:block;", "display:block;position:relative;top:1px;", 1)}Newfact 기사 보기 ›</a>' if url else "")   # 표시 1px 아래 = 글자와 세로 가운데 (사용자 12-10)   # 앞에 Newfact 표시(기사 글 · 홈 배지와 같은 NF_MARK 14×13) (사용자 12-10)
    extra += (f'<span style="display:flex;justify-content:space-between;align-items:center;gap:12px;margin:{14 if extra else 34}px 0 0 10px;padding:12px 0 0;{'' if extra else 'border-top:1px solid #E2E8F0;'}">'   # 관련 종목 있으면 구분선 없음 (사용자 12-10)
              f'<span style="{META}min-width:0;">{dk.esc(meta)}</span>{link}</span>')   # 관련 종목 아래 가로 구분선 → 한 줄: 왼쪽 분야 · 보도 n곳, 오른쪽 기사 보기 (사용자 12-10)
    body = pop_lines(body.replace(f"padding-left:{dk.POP_LI_PAD}px;", f"padding-left:{dk.POP_LI_PAD + 5}px;"))   # 글머리표 왼쪽 +5 (사용자 12-10)
    body = body[:-len("</div>")] + extra + "</div>"   # 팝업 사실 줄 = 글머리표 있음 · 관련 종목 위 +20 · 관련 종목 · 구분선 · 맨 아래 줄 왼쪽 +10 (사용자 12-10)
    return dk.news_pop_wrap(item, pid) + body


def nf_title(title):
    """Newfact 글 줄 제목 = 앞에 Newfact 네모 배지(홈 `오늘의 Newfact` 글 줄과 같은 news_render.nf_badge)."""
    return f'<span style="display:flex;align-items:flex-start;">{NR.nf_badge()}<span style="min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{dk.esc(title)}</span></span>'   # 한 줄, 넘치면 … (사용자 12-10)


def kst(at):
    """시각 글자 → 한국 시각 datetime. 끝에 시간대가 없으면 UTC(kr-news.json at)."""
    import datetime
    t = datetime.datetime.fromisoformat(str(at).replace("Z", "+00:00"))
    if t.tzinfo is None:
        t = t.replace(tzinfo=datetime.timezone.utc)
    return t.astimezone(datetime.timezone(datetime.timedelta(hours=9)))


MEDIA_TAB = "시장 · 기타"   # 홈 방송 파일(kr-news.json)엔 분야 값이 없어 모두 이 탭 — 리포트는 방송 원본(분야 있음)을 읽는다


def media_of(day, days=1):
    """그날(한국 날짜) 한국 증시 방송 이슈 — gh-pages kr-news.json(홈 `오늘의 Newfact` 재료 ①)."""
    import datetime
    lo = (datetime.date.fromisoformat(day) - datetime.timedelta(days=days - 1)).isoformat()
    return [i for i in (_git("origin/gh-pages:kr-news.json") or {}).get("items") or [] if i.get("title") and lo <= kst(i["at"]).date().isoformat() <= day]


def posts_of(day):
    """그날(한국 날짜) 공개된 Newfact 글 — gh-pages news-posts.json recent(홈 재료 ③)."""
    return [p for p in (_git("origin/gh-pages:news-posts.json") or {}).get("recent") or [] if p.get("title") and kst(p["published"]).date().isoformat() == day]


def media_item(it):
    """방송 줄 = 제목 + 첫 줄 한 줄, 누르면 팝업(줄 전부 · 맨 아래 `방송`). 방송 이름 · 영상 링크는 싣지 않는다(11-26 한국 화면 결정 · 헌법 제13조 ③)."""
    lines = [l for l in it.get("lines") or [] if l]
    row = f'<span style="{SUM}{ONE_LINE}margin:1px 0 0;min-width:0;">{dk.esc(lines[0])}</span>' if lines else ""
    item = dk.news_item(dk.esc(it["title"]), None, "", [row] if row else [], dk.pill_row(labels_html(MEDIA_TAB, media_dir(it))), [hm(kst(it["at"]))])
    pid = dk.news_pop_id("krm", it["title"] + it["at"])
    body = dk.news_pop_body(pid, it["title"], lines)
    body = pop_lines(body.replace(f"padding-left:{dk.POP_LI_PAD}px;", f"padding-left:{dk.POP_LI_PAD + 5}px;"))
    body = body[:-len("</div>")] + f'<span style="display:block;margin:34px 0 0 10px;padding:12px 0 0;border-top:1px solid #E2E8F0;{META}">방송</span></div>'
    return dk.news_pop_wrap(item, pid) + body


def post_item(p, e=None):
    """Newfact 글 줄 = 배지 + 제목 + 요약 첫 줄 + 라벨(분야 · 방향) · 시각, 누르면 글로 바로(홈과 같음). e = 같은 사건 사실(라벨 대신 쓰기)."""
    row = f'<span style="{SUM}{ONE_LINE}margin:1px 0 0;min-width:0;">{dk.esc(p.get("summary") or "")}</span>'
    tab, d = post_tab_dir(p, e)
    labels = dk.pill_row(labels_html(tab, d)) if tab else ""
    return dk.news_item(nf_title(p["title"]), None, "", [row], labels, [hm(kst(p["published"]))])


KINDS = (("해킹", ("해킹", "사이버 공격", "개인정보 유출", "정보 유출", "랜섬웨어")),
         ("수주", ("수주", "공급 계약", "공급계약", "건조 계약")),
         ("허가", ("품목허가", "품목 허가")))   # topic 값이 오면 이 표를 지운다 · 묶음 이름 = 괄호에 들어가는 짧은 말 (사용자 12-10)


def kind_of(e, words):
    text = e["event"] + " " + " ".join(f.get("what") or "" for f in lines_of(e))
    return any(w in text for w in words)


def kind_groups(evs, prev):
    """같은 종류 사건이 그날 둘 이상인 묶음 [(이름, 사건들, 어제 건수 또는 None)] — 건수 많은 순. prev = 어제 사건(없으면 None)."""
    out = []
    for name, words in KINDS:
        hit = [e for e in evs if kind_of(e, words)]
        if len(hit) >= 2:
            out.append((name, hit, sum(1 for e in prev if kind_of(e, words)) if prev is not None else None))
    return sorted(out, key=lambda g: -len(g[1]))


def group_rep(hit, skip=None):
    """묶음 대표 사건 = 시간순(먼저 나온 것) → 같으면 관련 종목 시가총액 큰 순 (사용자 12-10).
    skip = 카드 첫 줄(가장 많이 보도된 사건) — 대표 후보에서 뺀다(같은 사건 두 줄 방지, 사용자 12-10). 건수는 그대로."""
    hit = [e for e in hit if e is not skip] or hit
    cap = lambda e: max([CAPS.get(st.get("code"), 0) for st in e.get("stocks") or []] or [0])
    return sorted(hit, key=lambda e: (e.get("at") or "", -cap(e)))[0]


ISSUE_BG, ISSUE_BD = dk.CARD_DIR["uncertain"]   # 기사 글 보라 테마(news_render th["card"] #F5F3FF · 강조 카드 보라 테두리 #E8E4FE) (사용자 12-10)
ISSUE_INK = "#111"   # 카드 이름 `중요 이슈` = 검정 (사용자 12-10)


def issue_card(evs, groups):
    """`중요 이슈` 강조 카드 — 글머리표 줄: 가장 많이 보도된 사건 `- 보도 n곳` · 같은 종류 묶음마다 대표 사건 제목 (묶음 이름) `- n건`.
    작은 글자 = 회색 14. 줄을 누르면 그 사건 팝업(아래 목록과 같은 팝업). 코드로 만든 줄(AI 0)."""
    small = lambda t: f' <span style="color:{dk.SUB};font-size:{dk.TINY};white-space:nowrap;">- {dk.esc(t)}</span>'
    rows = []
    if evs:
        e = evs[0]
        rows.append((e, dk.esc(NR.FN.plain(e["event"])) + small(f'보도 {e.get("sourceCount")}곳')))
    for name, hit, _ in groups:
        e = group_rep(hit, evs[0] if evs else None)
        rows.append((e, dk.esc(NR.FN.plain(e["event"])) + f' <span style="font-size:{int(dk.SMALL[:-2]) - 2}px;">({dk.esc(name)})</span>' + small(f"{len(hit)}건")))
    if not rows:
        return ""
    lis = "".join(dk.dot_li(dk.news_pop_wrap(h, dk.news_pop_id("krf", e["event"])), size=3, lh=dk.LH_EMPH) for e, h in rows)
    return (f'<div style="background:{ISSUE_BG};border:1px solid {ISSUE_BD};border-radius:10px;padding:{dk.EMPH_PAD - dk.VP_EMPH}px 14px;margin:0 0 8px;line-height:{dk.LH_EMPH};">'
            f'<span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:{ISSUE_INK};margin:0 0 6px;">중요 이슈</span>'
            f"<ul style='margin:0 0 -9px;padding:0;list-style:none;font-size:{dk.SMALL};color:#111;'>{lis}</ul></div>")


def prev_events(past, day):
    import datetime
    p = os.path.join(past, f"{datetime.date.fromisoformat(day) - datetime.timedelta(days=1)}.json") if past else ""
    return events(json.load(open(p, encoding="utf-8"))) if p and os.path.exists(p) else None


GAP_TOP = dk.RULE_GAP - dk.NEWS_VP   # 구분선 ~ 글 보이는 사이 = 뉴스 목록(dk.more_list)과 같은 26: 위 = 19 + 제목 반행간 7
GAP_BOT = GAP_TOP + 2                # 아래 = 21 + 사실 줄 반행간 5 — 뉴스 목록 메타 줄 대신 사실 줄(16/26)로 끝나서 (사용자 12-10)
EMPTY_META = '<span style="display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:8px 0 1px;line-height:1;"></span>'   # 메타 없는 news_item 끝 빈 줄(아래 여백 9 만 더함)


CHIP_MIN, CHIPS = 3, 3   # 분야 탭 = 3건 넘는 분야만 · 많은 순 3개까지 (리포트 render_html.KR_CHIP_MIN · KR_CHIPS 와 같음)


def news_list(rows):
    """리포트 뉴스 탭 꼴: 분야 탭(첫 탭 `Newfact` = 전체) → (막대는 main 이 끼움) → 목록. 테마 JS = [data-news-chips] · [data-news-list] · [data-news-more].
    rows = [(줄 HTML, 분야 탭 또는 None(Newfact 탭에만), 팝업 id 또는 None, 글 주소 또는 None)]."""
    counts = {}
    for _, tab, _, _ in rows:
        if tab:
            counts[tab] = counts.get(tab, 0) + 1
    chips = [("Newfact", len(rows))] + sorted([c for c in counts.items() if c[1] >= CHIP_MIN], key=lambda c: -c[1])[:CHIPS]
    last = len(chips) - 1
    css = lambda i: (f"flex:1 0 auto;padding:6px 14px;margin:0;background:#fff;color:#333;font:inherit;font-size:{dk.TINY};line-height:{dk.LH_TINY};cursor:pointer;white-space:nowrap;"  # noqa: E731
                     f"border:1px solid #E2E8F0;{'border-left:0;' if i else ''}border-radius:{'7px' if i == 0 else '0'} {'7px' if i == last else '0'} {'7px' if i == last else '0'} {'7px' if i == 0 else '0'};")
    chip_html = (f'<div data-news-chips="1" style="display:flex;overflow-x:auto;margin:0 0 12px;padding:0;-webkit-overflow-scrolling:touch;scrollbar-width:none;">'
                 + "".join(f'<button type="button" data-chip="{dk.esc("주요 뉴스" if i == 0 else k)}" aria-pressed="{"true" if i == 0 else "false"}" style="{css(i)}">{dk.esc(k)} <span style="color:{dk.SUB};">{n}</span></button>'
                           for i, (k, n) in enumerate(chips)) + "</div>")
    lis = []
    for h, tab, pid, href in rows:
        attr = f' data-news-pop="{dk.esc(pid)}"' if pid else f' data-row-link="1" data-href="{dk.esc(href or "#")}"'
        lis.append(f'<li data-theme="{dk.esc(tab or "Newfact")}" data-pick="1"{attr} style="margin:0;padding:{GAP_TOP}px {dk.ALIGN_PX}px {GAP_TOP}px;line-height:{dk.LH_BODY};box-shadow:inset 0 1px 0 #E2E8F0;">{h}</li>')
    ul = (f'<ul data-news-list="1" data-shown="5" data-step="10" data-more-label="Newfact" data-more-fmt="of-total" style="margin:0 0 8px;padding:0;list-style:none;font-size:{dk.SMALL};">{"".join(lis)}</ul>'
          f'<button type="button" data-news-more="1" style="{dk.FOLD_BTN}width:100%;margin:0 0 8px;display:none;"><span>Newfact 더 보기</span> {dk.ACC_CHEV}</button>')   # 글자 = 테마 JS `10/59 건 더보기`
    return chip_html, ul


def week_dirs(past, day, media7):
    """최근 7일 방향 건수 = 그 이레의 사실 사건(상태 저장소 날짜 파일) + 방송(홈 방송 파일에 남은 날만)."""
    import datetime
    out = {}
    for i in range(7):
        f = os.path.join(past or "", f"{datetime.date.fromisoformat(day) - datetime.timedelta(days=i)}.json")
        if past and os.path.exists(f):
            for e in events(json.load(open(f, encoding="utf-8"))):
                out[fact_dir(e)] = out.get(fact_dir(e), 0) + 1
    for it in media7:
        out[media_dir(it)] = out.get(media_dir(it), 0) + 1
    return out


POP_CSS = ('body:has([data-krfacts]) .pr-sticky{border-bottom:0;}'
           'body:has([data-krfacts]) .news-pop .rt-pop-head{padding:30px 95px 9px 30px;}body:has([data-krfacts]) .news-pop .rt-pop-head::after{left:30px;}'
           'body:has([data-krfacts]) .news-pop .rt-pop-title{word-break:keep-all !important;font-size:21px;line-height:31px;}'   # 팝업 제목 행간 27 → 31 (사용자 12-10)
           'body:has([data-krfacts]) .news-pop .rt-pop-body{padding-right:30px;}'   # 제목 한 단계 크게(19 → 21) · 오른쪽 내용 여백 = 왼쪽(30)과 같게, 닫기 버튼 자리는 그대로 (사용자 12-10)   # 제목 왼쪽 +10 · 제목 줄바꿈 = 낱말 단위(테마 전체 규칙 body * 글자 단위의 예외, 사용자 12-10)
           'body:has([data-krfacts]) .news-pop .rt-pop-body{padding-top:0;}'
           'body:has([data-krfacts]) .news-pop .rt-pop-head::after{display:none;}')   # 이 페이지(data-krfacts) 머리 줄 · 사건 팝업 꼴 — 한국 홈 `오늘의 Newfact` 카드도 같은 팝업


def build(d, past=None):
    """그날 페이지 본문(dk.WRAP 안) · 센 값. 목업(main)과 발행기(publish_kr_facts_page.py)가 같이 쓴다."""
    day = d["day"]
    y, m, dd = (int(x) for x in day.split("-"))
    import datetime
    evs = events(d)
    px, kospi = prices(day, {st["code"] for e in evs for st in e.get("stocks") or [] if st.get("code")})
    urls = post_urls()
    posts = posts_of(day)
    by_slug = {p.get("slug"): p for p in posts}
    rows = []   # (보도 · 방송 곳 수, 한국 시각, 줄 HTML) — 많은 순 → 같으면 최근 순. 방송 · 사건 없는 글 = 1곳
    used = set()
    for e in evs:
        p = by_slug.get(e.get("post"))
        if p:
            used.add(p["slug"])
        rows.append((e.get("sourceCount") or 0, kst(p["published"] if p else e.get("at") or day + "T00:00:00Z"),
                     (event_item(e, day, px, kospi, urls, p, kst(p["published"] if p else e.get("at") or day + "T00:00:00Z")), fact_tab(e), dk.news_pop_id("krf", e["event"]), None)))
    media = media_of(day)
    rows += [(1, kst(it["at"]), (media_item(it), MEDIA_TAB, dk.news_pop_id("krm", it["title"] + it["at"]), None)) for it in media]
    rows += [(1, kst(p["published"]), (post_item(p), post_tab_dir(p)[0], None, p["url"])) for p in posts if p["slug"] not in used]
    rows.sort(key=lambda r: (-r[0], -r[1].timestamp()))
    items = [r[2] for r in rows]
    today = {}
    for e in evs:
        today[fact_dir(e)] = today.get(fact_dir(e), 0) + 1
    for it in media:
        today[media_dir(it)] = today.get(media_dir(it), 0) + 1
    chip_html, list_html = news_list(items)
    bars = dk.direction_bars(today, week_dirs(past, day, media_of(day, 7)))   # 방향 막대 오늘 · 최근 7일 = 리포트 뉴스 탭과 같은 dk.direction_bars, 분야 탭 아래 (사용자 12-10)
    groups = kind_groups(evs, prev_events(past, day))
    title = "오늘의 Newfact"   # 화면 머리 줄 이름 (사용자 12-10) — 날짜는 공유 버튼 앞 작은 글자(data-head-date)
    css = POP_CSS
    no_title_rule = f'<style>{css}</style>'   # 페이지 제목 줄 아래 구분선 없음 (사용자 12-09) · 사건 팝업 = 제목 위 +10 · 제목 아래 구분선 없음 · 제목 ~ 닫기 사이 +35(오른쪽 60 → 95) · 제목 ~ 첫 사실 줄 −15(제목 아래 12 → 9 · 본문 위 12 → 0) (사용자 12-10)
    page = f'<span data-krfacts="1" data-head-title="{title}" data-head-date="{m}.{dd}" hidden></span>' + no_title_rule + issue_card(evs, groups) + chip_html + bars + list_html   # 사건 수 줄 · 그 아래 구분선 없음 (사용자 12-10) — data-krfacts 는 이 페이지 CSS 표지 · data-head-date = 테마가 공유 버튼 앞에 회색 날짜(.post-title-asof 14/20, Hot Issue · 증시 전망과 같은 자리 · 크기) (사용자 12-10)
    body = dk.WRAP_OPEN + page + dk.WRAP_CLOSE
    return body, {"day": day, "title": title, "rows": len(items), "events": len(evs), "media": len(media), "posts": len(posts), "matched": len(used), "groups": len(groups), "kospi": kospi}


def main():
    use_updown()   # 시안 — 발행 전 사용자 확인
    args = sys.argv[1:]
    past = args.pop(args.index("--past") + 1) if "--past" in args else None
    want = args.pop(args.index("--day") + 1) if "--day" in args else None
    args = [x for x in args if x not in ("--past", "--day")]
    d = load(os.path.join(past, f"{want}.json") if want and past else (args[0] if args else None))
    body, n = build(d, past)
    out = os.path.join(OUT, "mock_kr_facts_day.html")
    print(dk.write_mock(body, out, n["title"]), "· 줄", n["rows"], "(사건", n["events"], "· 방송", n["media"], "· 글", n["posts"], f"중 사건과 맞음 {n['matched']})", "· 묶음", n["groups"], "· 코스피", n["kospi"])


if __name__ == "__main__":
    main()
