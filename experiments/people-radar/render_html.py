"""radar.json (+ narrative.json) → Blogger 본문 HTML (기획 9절, 2026-10-25 다시 기획). 숫자 · 순서 · 머리 문장은 파이썬, 헤드라인 · 설명 · 경로 문장은 narrative.json.

구획: 인물 목록 → 건수 안내 줄(p[data-seo-lead], 사진 출처 위)(이름 · 오늘 가장 강한 발언 · 닿는 곳) → (숨김) h2 발언 + 인물별 발언 묶음 + 읽는 법 카드.
발언 카드 = 헤드라인 → 인물 · 시각 · 출처 → 설명 → 닿는 곳(경로 → 자산 + 한 문장) → 그날 시장(D 일 등락 · 평소 대비) → 새로운가 → 다음 날짜 → 라벨.
인물 페이지 끝의 말과 행동 · 신뢰 기록 카드는 뺐다. _collecting_card 는 90일 뒤 다시 쓸 때를 위해 남김.
문체: 헤드라인 = 명사형(keep_tone), 그 밖 = 합니다체(dk.formal). 출처 · 면책 꼬리말 없음 — 블로그 공통 푸터.
출력: output/radar_body.html · output/radar.html(미리보기) · output/title.txt · output/radar_mock.html(테마 목업, 로컬만)
"""

import datetime
import html as html_mod
import json
import os
import re
import sys

import config
import paths

sys.path.insert(0, os.path.join(config.BASE_DIR, "..", "stock-radar"))
try:
    import universe as _uni   # 종목 한국어 이름 (테슬라 · 엔비디아 …)
except Exception:  # noqa: BLE001
    _uni = None

sys.path.insert(0, os.path.join(config.BASE_DIR, ".."))
import design_kit as dk  # noqa: E402

KST = datetime.timezone(datetime.timedelta(hours=9))
TITLE_NAME = "주요 인물 발언"   #은 너무 길다 — 짧게, 제목에 날짜 없음(날짜는 본문 글자)
SLUG_NAME = "market moving remarks"
LABELS = ["인물 발언", "자동 리포트"]   # `미국 증시` 라벨 뗌
MAX_SIGNALS_PER_PERSON = 3
SEO_LEAD_MAX = 120
COLLECT_SINCE = "2026-10-22"   # record_store 가 발언 · 신호를 쌓기 시작한 날 (데이터-기록-계획 A3-1 2번)
COLLECT_OPEN = "2027-01-20"    # 90일 뒤 — 말 대 행동 · 신뢰 기록을 여는 날
REL_BIG = 1.5     # 그날 시장: 평소의 이 배수 이상이면 "평소의 n배" 를 쓴다

PREVIEW = """<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>__TITLE__</title></head>
<body style="max-width:900px;margin:0 auto;padding:16px;background:#fff;"><h1 style="font-size:26px;">__TITLE__</h1>__BODY__</body></html>"""

_esc = dk.esc


def today_kst():
    return datetime.datetime.now(KST).strftime("%Y-%m-%d")


def korean_date(d):
    y, m, dd = d.split("-")[:3]
    return f"{int(y)}년 {int(m)}월 {int(dd)}일"


def korean_md(d):
    _, m, dd = d.split("-")[:3]
    return f"{int(m)}월 {int(dd)}일"


def post_title(d):
    return TITLE_NAME   # 날짜는 제목이 아니라 본문 첫 줄 글자로. 발행 쪽 '같은 글 찾기'는 제목 대신 주소 날짜로 (publish.py)


GROUP_COLOR = {"policy": "#1D4ED8", "investor": "#B45309", "commentator": "#7C3AED", "ceo": "#0F766E"}   # 인물군 색 — 동그라미 배지
PHOTOS_PATH = os.path.join(config.BASE_DIR, "ref", "people_photos.json")   # speaker → {file, license, author, page} (위키미디어 공용 자유 라이선스)
PHOTO_BASE = "https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/images/people/"   # 우리 gh-pages 에 복사해 둔 사진 (핫링크 아님). 목업은 로컬 images/people
# 사진 쓰는 인물 — 2026-10-21 공직자만 →으로 민간인도 위키미디어 공용 자유 라이선스 사진(fetch_photos.py). 버리 · 티미라오스는 사용자 제공 사진(manual, CC 아님 → 출처 줄 없음)
PHOTO_PUBLIC = {"trump", "bessent", "lutnick", "greer", "fed", "wood", "ackman", "cramer", "musk", "altman", "huang", "burry", "timiraos"}
REFS_PATH = os.path.join(config.BASE_DIR, "ref", "reaction_refs.json")   # 과거 참고치 (reaction_refs.py) — 인물 × 주제, 지금은 트럼프 × 무역 · 연준 × Fed 둘
REF_CARDS = {   # 인물 → (참고치 주제, 카드 질문, 안내 줄) — 인물 페이지 맨 위 과거 참고치 카드
    "fed": ("Fed", "FOMC 결정일, 시장은 평소보다 움직였나?", ""),
    "trump": ("Trade", "관세 발언 날, 시장은 평소보다 움직였나?", "트럼프 1기(2017 ~ 2020년) 트윗 기록입니다. 지금 발언과 다를 수 있습니다"),
}
PATH_KO = {"self": "본인 글", "office": "기관 발표", "trade": "매매 공시", "report": "보도"}


def _photos():
    try:
        with open(PHOTOS_PATH, encoding="utf-8") as f:
            return {k: v for k, v in json.load(f).items() if k in PHOTO_PUBLIC}
    except (OSError, ValueError):
        return {}


def photo_credit(speakers, names=None):
    """사진 출처 줄 — CC BY · BY-SA 는 작성자 · 라이선스 · 출처 표기 의무(퍼블릭 도메인은 빼도 됨). 사진을 쓴 글(인물 발언 · 종목 페이지) 끝에 붙인다.
    speakers = 이 글에 사진이 나온 인물 키, names = 키 → 한국어 이름. 표기할 게 없으면 ""."""
    ph, seen, out = _photos(), set(), []
    for k in speakers:
        m = ph.get(k)
        if not m or k in seen or not m.get("license", "").upper().startswith("CC"):
            continue
        seen.add(k)
        nm = (names or {}).get(k) or (config.PEOPLE.get(k) or {}).get("name_ko", k)
        out.append(f'{_esc(nm)} — {_esc(m.get("author") or "작성자 미상")}, '
                   f'<a href="{_esc(m["page"])}" target="_blank" rel="noopener" style="color:inherit;">{_esc(m["license"])}</a>')
    if not out:
        return ""
    return dk.credit_fold(" · ".join(out), dk.ALIGN_PX)


def _refs():
    try:
        with open(REFS_PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _avatar(p, size=40):
    """이름 앞 동그라미 — 얼굴 사진.
    사진이 없는 인물은 성(姓) 첫 글자 · 인물군 색."""
    ph = _photos().get(p["speaker"])
    if ph:
        cr = f' title="사진: {_esc(ph.get("author", ""))} ({_esc(ph.get("license", ""))}, 위키미디어 공용)"' if ph.get("license", "").upper().startswith("CC") else ""
        return (f'<img src="{PHOTO_BASE}{_esc(ph["file"])}" alt=""{cr} width="{size}" height="{size}" loading="lazy" '
                f'style="flex:none;width:{size}px;height:{size}px;border-radius:50%;object-fit:cover;background:#F1F5F9;border:1px solid #E2E8F0;"/>')
    ch = p["name_ko"].split()[-1][0]
    return (f'<span aria-hidden="true" style="display:inline-flex;flex:none;align-items:center;justify-content:center;width:{size}px;height:{size}px;border-radius:50%;'
            f'background:{GROUP_COLOR.get(p["group"], "#94A3B8")};color:#fff;font-size:{int(size * 0.45)}px;font-weight:700;line-height:1;">{ch}</span>')


def kst_hm(utc_iso):
    dt = datetime.datetime.strptime(utc_iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    return dk.news_when(utc_iso)   # 모든 리포트 같은 `11.06 06:18` (2026-11-07, 옛 `10-23 01:26`)


def _topic(t):
    return config.TOPIC_KO.get(t, t)


def _dir_pill(d):
    """발언 쪽 라벨 = 요약 카드와 같은 상자 `▲ 상승 의견` · `▼ 하락 의견` · `— 중립` (people_section.dir_box)."""
    import people_section
    return people_section.dir_box(d, small=True)   # 인물 발언 글 = 옆 분야 라벨(dk.pill)과 같은 크기


def _card(s, cards):
    """narrate 카드 {headline, detail, path} — 없으면 None (영문 원문을 그대로 내보내지 않는다, 운영지침 4-3 · D3-1f)."""
    return (cards or {}).get(s["lead"]["id"])


def _names(p):
    """그 인물을 부르는 말 — 긴 것부터."""
    full = p["name_ko"]
    last = full.split()[-1]
    extra = {"trump": ["트럼프 대통령", "도널드 트럼프"], "fed": ["연준", "연방준비제도", "워시 의장", "케빈 워시"], "wood": ["캐시 우드", "ARK"],
             "huang": ["엔비디아 CEO 젠슨 황"], "musk": ["테슬라 CEO 일론 머스크"], "altman": ["오픈AI CEO 샘 올트먼"]}.get(p["speaker"], [])
    return sorted({full, last, *extra}, key=len, reverse=True)


def _split_head(p, h):
    """헤드라인 '일론 머스크, 스카이댄스 …' → ('일론 머스크, ', '스카이댄스 …'). 이름으로 시작하지 않으면 ('', h)."""
    for n in _names(p):
        for sep in (", ", " , ", " "):
            if h.startswith(n + sep) and len(h) > len(n) + len(sep):
                return h[:len(n) + len(sep)], h[len(n) + len(sep):]
    return "", h


_JOSA = ("이 ", "가 ", "은 ", "는 ", "도 ")


def _strip_subject(p, t):
    """설명 '일론 머스크가 스카이댄스에 …' → '스카이댄스에 …' (주어 이름 + 조사만, 문장 가운데 이름은 그대로)."""
    for n in _names(p):
        for j in _JOSA:
            if t.startswith(n + j) and len(t) > len(n) + len(j) + 4:
                return t[len(n) + len(j):]
    return t


def _sub(x, color=None):
    return f'<span style="display:block;color:{color or dk.SUB};font-size:{dk.TINY};line-height:{dk.LH_TINY};margin-top:2px;">{x}</span>'


# ── 발언 카드 줄 (기획 9-4) ───────────────────────────────────────────────

def _asset_name(sym):
    """`테슬라(TSLA)` — 종목은 한국어 이름(종목 레이더 목록에 있을 때), ETF · 지수는 경로표 이름."""
    if sym in paths.ASSET_KO:
        return paths.asset_label(sym)
    try:
        return f"{_uni.name(sym)}({sym})" if _uni else sym
    except KeyError:
        return sym


KR_MAX = 3   # 한국 연관 종목 — 시가총액 순 셋까지
_KR = {}


def _kr_of(assets):
    """미국 연결 자산 → 한국 연관 종목 (한국 종목 페이지 `미국 연관 종목` 짝 universe_kr.PAIRS 를 거꾸로, 한국 목록 순 = 시가총액 순). 없으면 []."""
    if not _KR:
        try:
            sys.path.insert(0, os.path.join(config.BASE_DIR, "..", "kr-stocks"))
            import universe_kr as UK
            order = {k: i for i, k in enumerate(UK.BY_SYM)}
            for k, (us, _why) in UK.PAIRS.items():
                for u in us:
                    _KR.setdefault(u, []).append((order.get(k, 999), k, UK.name(k)))
        except Exception as e:  # noqa: BLE001
            print(f"[html] 한국 연관 종목 표 없음: {str(e)[:80]}")
            _KR["_"] = []
    out = []
    for a in assets or []:
        for _o, k, nm in sorted(_KR.get(a, [])):
            if k not in [x[0] for x in out]:
                out.append((k, nm))
    return out[:KR_MAX]


def _kr_html(assets):
    ks = _kr_of(assets)
    return " · ".join(dk.stock_link(k, _esc(nm)) for k, nm in ks) if ks else ""


def _kr_text(assets):
    """목록 줄용 — 줄 전체가 인물 링크(<a>)라 안에 종목 링크를 넣으면 링크가 겹쳐 줄 밖으로 튀어나감. 연결 자산처럼 글자만."""
    return " · ".join(_esc(nm) for _k, nm in _kr_of(assets))


def _path_line(s, card):
    """`테슬라(TSLA) : 장기 인도량 목표 상향, 생산 규모 · 점유율 기대 자극`.
    AI 구절이 없으면 `자산 : 경로 이름`."""
    pth = s.get("path")
    if not pth:
        return []
    # 종목은 상세 페이지가 있으면 파란색 링크 · 없으면 검정, 굵게 없음. ETF · 지수 · 유가 · 환율은 검정
    names = " · ".join(dk.stock_link(a, _esc(_asset_name(a))) for a in pth["assets"])
    why = dk.headline((card or {}).get("path") or "")
    kr = _kr_html(pth["assets"])
    krl = [_sub(dk.keep_tone(f"한국 연관 종목 : {kr}"), "#111")] if kr else []   # 한국 독자의 다음 질문 — 엔비디아 발언 → 삼성전자 · SK하이닉스
    if not why:   # AI 구절이 없으면 `관련 종목 : 로켓랩(RKLB)` — 옛 `로켓랩(RKLB) : 관심 경로`
        return [_sub(dk.keep_tone(f'{paths.related_label(pth["assets"])} : {names}'), "#111")] + krl
    return [_sub(dk.keep_tone(f'{names} : {_esc(why)}'), "#111")] + krl


def _reaction_line(s):
    """`그날 시장 : 10-23 · 유가(WTI) −1.2% · 에너지 업종(XLE) +0.8% (평소의 1.6배)` — 등락은 dk.tint 가 색을 칠한다. 종가 전이면 "장 마감 뒤 표시"."""
    r = s.get("reaction")
    if not r:
        return []
    parts = []
    for a in r["assets"]:
        if a.get("pending"):
            continue
        v = f'{a["bp"]:+.1f}bp' if "bp" in a else f'{a["ret"]:+.2f}%'
        rel = f' (평소의 {a["rel"]}배)' if a.get("rel") and a["rel"] >= REL_BIG else ""
        parts.append(f'{paths.asset_label(a["symbol"])} {v}{rel}')
    basis = " (보도 기준)" if s["source_kind"] != "primary" else ""
    m = r.get("market")
    if parts and m:
        parts.append(f'시장 전체 S&P 500 {m["ret"]:+.2f}%')   # 비교 대상 — 그 자산만 움직였는지, 시장이 다 같이 움직였는지
    if not parts:
        return [_sub(f'<b style="color:#111;">그날 시장</b>{_esc(basis)} : {_esc(r["day"][5:].replace("-", "."))} 장 마감 뒤 표시', "#111")]
    text = f'<b style="color:#111;">그날 시장</b>{_esc(basis)} : {_esc(r["day"][5:].replace("-", "."))} · ' + _esc(" · ".join(parts))
    return [_sub(dk.tint(text), "#111")]


def _novelty_line(s):
    n = s.get("novelty")
    if not n:
        return []
    # 라벨 없이 보조 줄 글자(시각 · 출처와 같은 회색 14px)
    if n.get("first30"):
        return [_sub("30일 만에 처음 나온 주제")]
    if n.get("streak", 0) >= 2:
        return [_sub(f'{n["streak"]}일째 같은 주제')]
    return []


def _next_line(s):
    n = s.get("next")
    if not n:
        return []
    return [_sub(f'<b style="color:#111;">다음 날짜</b> : {_esc(korean_md(n["day"]))} {_esc(n["kind"])} (D-{n["days_left"]})', "#111")]


def _signal_item(p, s, cards):
    c = _card(s, cards)
    if not c:
        return ""   # 서술 없는 신호는 싣지 않는다 (영문 원문 노출 금지) — sec_people 이 빈 항목을 거른다
    h, detail = c["headline"], _strip_subject(p, c.get("detail") or "")
    who_h, rest_h = _split_head(p, h)
    # 이름은 화면에서 숨기되 글자에는 남긴다 — 홈 인물 발언 카드가 이 헤드라인 글자를 그대로 읽어 "누가"를 보여 준다 (index.html radarRows)
    h_html = (f'<span style="display:none;">{_esc(who_h)}</span>' if who_h else "") + _esc(rest_h)
    url = s["lead"]["url"] if (s["lead"]["url"] or "").startswith("http") else None
    who = s["lead"]["sub_speaker"].title() if p["speaker"] == "fed" and s["lead"]["sub_speaker"] not in (None, "fomc") else ""
    meta = [kst_hm(s["first_at"])] + ([who] if who else [])   # 시각 먼저 — 종목 페이지 뉴스 `시각 · 매체 · n곳` 순서 (2026-11-07 0-6)   # 인물 이름은 뺀다 — 인물 페이지 제목과 겹친다. 연준은 연설자만
    if s["source_kind"] == "primary":
        meta.append(PATH_KO.get(s["attribution"], "원문"))
    pub = (s["lead"].get("publisher") or "").strip()   # 매체명을 보이는 글자로 (2026-10-21, 운영지침 D4-3)
    if pub and pub != "googlenews" and s["source_kind"] != "primary":
        meta.append(pub)
    if s["n_reports"]:   # 곳 수는 맨 끝 (종목 `방송 n곳` 과 같은 자리)
        meta.append(f"보도 {s['n_reports']}곳")
    subs = _path_line(s, c) + _novelty_line(s) + _next_line(s)   # 요약 줄(detail)은 공용 카드가 헤드라인 바로 아래 검정으로   # 그날 시장 줄은 뺐다 — 값은 기록(record_store)에만 쌓아 90일 뒤 통계로
    if not s.get("path"):   # 닿는 곳이 없는 발언만 대상 줄 (닿는 곳이 있으면 자산 이름이 대상이다)
        targets = [x for x in s["companies"][:4]] + [config.SECTOR_KO.get(x, x) for x in s["sectors"][:2]]
        if targets:
            subs.append(_sub("대상 : " + _esc(" · ".join(targets))))
    pills = [dk.pill(dk.ISSUE_KO.get(s.get("issue") or "OTHER", "그 밖"), bare=True), _dir_pill(s["direction"])]   # 분야 라벨 = 기록 이슈 코드 이름 · 강도(순서 매기기용 내부 점수)는 화면에 싣지 않는다
    # 누르면 요약 팝업 — 종목 페이지 인물 발언(people_section)과 같은 재료 · 같은 팝업.
    # 한 줄(요약만)이면 싣지 않는다 — 뉴스와 같은 규칙(11-10). 수집 · 기록은 그대로.
    import stock_mentions
    lines = stock_mentions._pop_lines(s, c)
    if len(lines) < 2:
        return ""
    pid = dk.news_pop_id("rp", s["lead"]["id"])
    src = pub if pub and pub != "googlenews" and s["source_kind"] != "primary" else ""
    body = dk.news_pop_body(pid, h, lines, source=src, kind="발언", url=url)   # 원문은 팝업 안 작은 `원문 보기 (매체)` 링크로만
    # 공용 뉴스 카드 (design_kit.news_item) — 라벨 줄 오른쪽에 시각 · 출처 · 보도 수
    # 팝업 표시는 li 에 단다(_pop_li) — 홈 인물 발언 카드(index.html radarRows)가 li 첫 칸을 헤드라인으로 읽으므로 감싸지 않는다
    return f"<!--pop:{pid}-->" + dk.news_item(h_html, url, detail, subs, " ".join(pills), meta) + body


_POP_LI = re.compile(r'<li style="([^"]*)"><!--pop:([\w-]+)-->')


def _pop_li(html):
    """`<li style=…><!--pop:id-->` → `<li data-news-pop="id" style=…cursor:pointer;>` — 줄 전체를 눌러 팝업 (가이드라인 10-9, 테마 JS 가 closest('[data-news-pop]'))."""
    return _POP_LI.sub(lambda m: f'<li data-news-pop="{m.group(2)}" style="{m.group(1)}cursor:pointer;">', html)


# ── 구획 ────────────────────────────────────────────────────────────────

USUAL_DAYS = range(1, 31)   # 건수 비교 대상 = 어제부터 30일 하루 평균(오늘은 뺀다, 수집이 빈 날도 뺀다)


def _usual(r):
    """(하루 평균 건수, 하루 평균 인물 수, {인물: 하루 평균 건수}, 날 수) — radar.json strips(aggregate.history). 없으면 None."""
    st = r.get("strips") or {}
    if not st:
        return None
    days = [d for d in USUAL_DAYS if any(len(c) > d and c[d]["n"] for c in st.values())]
    if not days:
        return None
    n = len(days)
    return (round(sum(c[d]["n"] for c in st.values() for d in days) / n), round(sum(1 for c in st.values() for d in days if c[d]["n"]) / n),
            {sp: sum(c[d]["n"] for d in days) / n for sp, c in st.items()}, n)


def sec_seo_lead(r, d, cards):
    """글 맨 앞 한 줄 = 작은 회색 안내(ⓘ) `날짜 기준 최근 24시간 시장 발언 n건 · n명`."""
    _, m, dd = d.split("-")
    line = f"{int(m)}월 {int(dd)}일 기준 최근 24시간 시장 발언 {r['event_count']}건 · {r['people_count']}명"
    u = _usual(r)
    if u:   # 비교 대상 (헌법 제1조) — 지난 30일 하루 평균
        line += f" · 지난 {u[3]}일 하루 평균 {u[0]}건 · {u[1]}명"
    if r.get("only_reports"):
        line += " · 오늘은 보도된 발언만"
    icon = dk.INFO_ICON.replace('width="14" height="14"', 'width="13" height="13"', 1)
    return f'<p data-seo-lead="1" style="margin:4px 0 0;font-size:13px;line-height:19px;color:{dk.NOTE};word-break:keep-all;">{icon}{line}</p>'   # 인물 목록 아래 · 사진 출처 위, 13/19 = 종목 페이지 카드 끝 안내(excl_note)와 같은 가장 작은 안내 글씨


def _collecting_card():
    """말 대 행동 · 신뢰 기록 — 영역은 두고 "정보 수집 중". 90일 뒤 record_store 기록으로 채운다."""
    sub = (f"{korean_date(COLLECT_SINCE)}부터 발언과 그 뒤 행동(행정명령 · 관세 발효 · 매매 · 실적 발표)을 기록하고 있습니다. "
           f"90일이 쌓이는 {korean_date(COLLECT_OPEN)} 뒤에 이 자리에서 보여 드립니다.")
    return dk.state_card("말과 행동 · 신뢰 기록", kind="neutral", right_html=dk.pill("정보 수집 중", "neutral", bare=True), sub_html=_esc(sub))


def sec_people(r, cards):
    """인물별 발언 묶음 — 인물마다 <div data-person-page> (소제목 · 발언 카드 · 더 보기 · 말과 행동 카드). 화면에서는 테마 JS 가 처음에 숨기고,
    인물 목록에서 인물을 누르면 그 묶음을 옮겨 보여 준다. JS 없으면 목록 아래 그대로 보인다. 홈 인물 발언 카드는 h2 '발언' 뒤의 소제목(data-sub) · li 를 읽는다."""
    out = []
    for p in r["people"]:
        items = [x for x in (_signal_item(p, s, cards) for s in p["signals"]) if x]
        if not items:
            continue
        shown, more = items[:MAX_SIGNALS_PER_PERSON], items[MAX_SIGNALS_PER_PERSON:]
        page = [dk.sub_label(f"{p['name_ko']} ({p['title_ko']})"), dk.item_rules(shown, indent=dk.ALIGN_PX)]
        if more:
            # 펼친 목록의 첫 기사 위에도 구분선
            ml = dk.item_rules(more, indent=dk.ALIGN_PX).replace(f"padding:2px {dk.ALIGN_PX}px ", f"padding:{dk.RULE_GAP - dk.NEWS_VP}px {dk.ALIGN_PX}px ", 1).replace("line-height:" + dk.LH_BODY + ";", "line-height:" + dk.LH_BODY + ";box-shadow:inset 0 1px 0 #E2E8F0;", 1)
            page.append(dk.fold(f"{p['name_ko']} 발언 {len(more)}건 더 보기", ml).replace("margin-top:8px;margin-bottom:8px;", "margin:0 0 8px;", 1))
        out.append(f'<div data-person-page="{p["speaker"]}" {dk.SAID_MARK}="1">{_pop_li("".join(page))}</div>')   # 발언 = 그 사람의 말 — `60% 상승 기대` 에 우리 등락 색을 붙이지 않는다
    return "".join(out)


def _list_row(p, cards, first, u=None):
    """인물 목록 한 줄 (기획 9-4): 동그라미 · 이름 · 직함, 아래 오늘 가장 강한 발언 헤드라인, 그 아래 닿는 곳 자산. 건수 · 7일 비교는 없다."""
    top = p["signals"][0]
    c = _card(top, cards) or {}
    head = _split_head(p, c.get("headline") or "")[1]   # 줄에 이름이 이미 있다
    pth = top.get("path")
    touch = " · ".join(paths.asset_label(a) for a in pth["assets"]) if pth else ""
    chev = ('<svg viewBox="0 0 16 16" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M6 4l4 4-4 4"/></svg>')
    photo = (' data-photo="' + PHOTO_BASE + _esc(_photos()[p["speaker"]]["file"]) + '"') if p["speaker"] in _photos() else ""
    n = len(p["signals"])
    avg = u[2].get(p["speaker"], 0) if u else None   # 비교 대상 — 그 인물의 지난 30일 하루 평균
    cnt = f"오늘 {n}건" + ("" if avg is None else f" · {u[3]}일 평균 {avg:.0f}건" if avg >= 1 else f" · {u[3]}일 평균 1건 미만")
    return (
        f'<a href="#" data-person="{p["speaker"]}" data-name="{_esc(p["name_ko"])}" data-title="{_esc(p["title_ko"])}"{photo} '
        f'style="display:flex;align-items:flex-start;gap:12px;padding:13px {dk.ALIGN_PX}px;{"" if first else "border-top:1px solid #E2E8F0;"}color:#111;text-decoration:none;cursor:pointer;">'
        f'{_avatar(p)}'
        f'<span style="flex:1 1 auto;min-width:0;">'
        f'<span style="display:block;font-size:{dk.SMALL};line-height:25px;"><b>{_esc(p["name_ko"])}</b> <span style="color:{dk.SUB};font-size:{dk.TINY};line-height:20px;">{_esc(p["title_ko"])}</span></span>'
        f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.SUB};">{cnt}</span>'   # 건수 = 직함 다음 줄(앞 점 없음)
        + (f'<span {dk.SAID_MARK}="1" style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:#111;margin-top:2px;word-break:keep-all;">{dk.keep_tone(_esc(head))}</span>' if head else "")
        + (f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.SUB};margin-top:2px;">연결 자산 : {_esc(touch)}</span>' if touch else "")
        + (f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.SUB};margin-top:2px;">한국 연관 종목 : {kr}</span>' if (kr := _kr_text(pth["assets"]) if pth else "") else "")
        + f'</span><span style="flex:none;color:#94A3B8;display:inline-flex;margin-top:10px;">{chev}</span></a>')


def sec_summary_cards(r):
    """맨 위 질문 카드 3개 — 미국 증시 리포트 `인물 발언` 탭 맨 위와 같은 카드.
    셈 = stock_mentions.summary(오늘 레이더), 모양 = people_section.summary_card + daily-report/cards.question_card. 파이썬 셈만, AI 없음.
    목록과 같은 부모 아래 두므로 인물을 누르면 테마 JS 가 목록과 함께 숨긴다. 실패하면 카드 없이 (글은 그대로)."""
    try:
        import importlib.util
        import people_section
        import stock_mentions
        spec = importlib.util.spec_from_file_location("dr_cards", os.path.join(config.BASE_DIR, "..", "daily-report", "cards.py"))   # 같은 이름 모듈이 여럿 — 경로로
        C = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(C)
        faces = {p["name_ko"]: _avatar(p, 32) for p in r["people"]}
        return people_section.summary_card(C.question_card, stock_mentions.summary(r), faces)
    except Exception as e:  # noqa: BLE001
        print(f"[html] 질문 카드 건너뜀: {e}")
        return ""


def sec_people_list(r, cards, lead=""):
    u = _usual(r)
    rows = [_list_row(p, cards, i == 0, u) for i, p in enumerate(r["people"])]
    credit = photo_credit([p["speaker"] for p in r["people"]], {p["speaker"]: p["name_ko"] for p in r["people"]})
    return f'<div data-people-list="1" style="margin:0 0 8px;">{"".join(rows)}</div>' + lead + credit   # 건수 안내 줄 = 목록 아래 · 사진 출처 위


def _head_row(title, body_html, first, right=""):
    return (f'<span style="display:block;padding:{17 - dk.VP}px 12px;{"" if first else dk.MULTI_SEP}">'
            f'<span style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;">'
            f'<span style="font-weight:700;color:#111;font-size:16px;line-height:22px;">{_esc(title)}</span>'
            + (f'<span style="text-align:right;color:{dk.SUB};font-size:{dk.TINY};line-height:{dk.LH_TINY};">{right}</span>' if right else "")
            + f'</span><span style="display:block;margin-top:4px;">{body_html}</span></span>')


def _person_cards(r):
    """인물 → 요약 강조 카드 HTML 함수. 실패하면 빈 카드(글은 그대로)."""
    try:
        import importlib.util
        import people_section
        import stock_mentions
        spec = importlib.util.spec_from_file_location("dr_cards", os.path.join(config.BASE_DIR, "..", "daily-report", "cards.py"))
        C = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(C)
        p7 = r.get("person7") or {}

        refs = _refs()

        def one(p, report_only=False, nxt=None):
            nx = (korean_md(nxt["day"]), nxt["kind"], nxt["days_left"]) if nxt else None
            q = REF_CARDS.get(p["speaker"])
            v = (refs.get(p["speaker"]) or {}).get(q[0]) if q else None
            return people_section.person_cards(C.question_card, stock_mentions.person_summary(p["signals"], p7.get(p["speaker"])), p["name_ko"],
                                               report_only=report_only, next_event=nx, ref=(q[1], v, q[2]) if v and "base_n" in v else None)
        return one
    except Exception as e:  # noqa: BLE001
        print(f"[html] 인물 카드 건너뜀: {e}")
        return lambda p, *a: ""


def sec_person_head(r):
    """인물 페이지 맨 위 (테마 JS 가 이름 제목 아래로 옮긴다, data-person-strip 이름은 테마 JS 호환용) = 요약 강조 카드(오늘 · 7일 이슈 · 7일 종목)
    + 일정이 있으면 `다음 일정은?` 카드 + 참고치가 있는 인물은 `○○ 날, 시장은 평소보다 움직였나?` 카드. 옛 `이 사람 말 읽는 법` 카드(발언 경로 · 과거 참고 · 다음 날짜)는 뺐다 — 안내 · `정보 수집 중` 빈 답이 대부분.
    발언이 모두 보도(언론이 옮긴 말)인 인물은 7일 이슈 카드 안내 줄에 한 줄. 연준 · 트럼프는 과거 참고치 카드(REF_CARDS, 대조군 = 그 일이 없던 날 · 비슷한 큰 일정 날)."""
    out = []
    pc = _person_cards(r)
    for p in r["people"]:
        prof = (r.get("profiles") or {}).get(p["speaker"]) or {}
        paths = prof.get("paths") or {}
        report_only = bool(paths) and set(paths) == {"report"}
        nxt = next((s["next"] for s in p["signals"] if s.get("next")), None)
        html = pc(p, report_only, nxt)
        if html:
            out.append(f'<div data-person-strip="{p["speaker"]}" hidden>{html}</div>')
    return "".join(out)


def build_body(r, n, d):
    """글 = 맨 앞 요약 → 인물 목록(이름 · 오늘 가장 강한 발언 · 닿는 곳) → (숨김) 인물별 발언 묶음 · 읽는 법 카드 (기획 9-4, 2026-10-25).
    인물을 누르면 테마 JS 가 목록 자리에 이름 제목 · 읽는 법 카드 · 발언 카드 · 말과 행동 카드를 보여 준다. 언급 대상 · 키워드 · 7일 비교는 뺐다."""
    cards = (n or {}).get("cards")
    body = "\n".join([
        dk.WRAP_OPEN,
        sec_summary_cards(r),   # 맨 위 질문 카드
        sec_people_list(r, cards, sec_seo_lead(r, d, cards)),
        dk.h2("발언", line=True).replace("<h2 ", '<h2 data-person-pages="1" ', 1),   # 홈 카드가 읽는 구획 제목 — 화면에서는 JS 가 숨긴다
        sec_people(r, cards),
        sec_person_head(r),
        dk.related_buttons(dk.report_links("us", "kr", "forecast", "us_top")),   # 함께 보는 페이지 — 모든 리포트 공통
        dk.WRAP_CLOSE,
    ])
    return dk.link_page(dk.fix_colons(dk.formal(dk.align_titles(body))), {"r": r, "n": n}, where="people")   # 발언 자료에 나온 종목 이름 → 그 종목 페이지


def render(radar_path=None, narrative_path=None, output_dir=None):
    output_dir = output_dir or config.OUTPUT_DIR
    with open(radar_path or os.path.join(output_dir, "radar.json"), encoding="utf-8") as f:
        r = json.load(f)
    n = None
    np_ = narrative_path or os.path.join(output_dir, "narrative.json")
    if os.path.exists(np_):
        with open(np_, encoding="utf-8") as f:
            n = json.load(f)
    if not r["event_count"]:
        print("[html] 신호 0개 — 본문을 만들지 않는다 (게시 없음)")
        return None
    d = today_kst()
    title = post_title(d)
    body = build_body(r, n, d)   # 글 끝 "AI 서술" 줄 없음 — 공통 푸터의 AI 고지와 중복
    body_path = os.path.join(output_dir, "radar_body.html")
    with open(body_path, "w", encoding="utf-8") as f:
        f.write(body)
    with open(os.path.join(output_dir, "radar.html"), "w", encoding="utf-8") as f:
        f.write(PREVIEW.replace("__TITLE__", _esc(title)).replace("__BODY__", body))
    with open(os.path.join(output_dir, "title.txt"), "w", encoding="utf-8") as f:
        f.write(title)
    mock = dk.write_mock(body, os.path.join(output_dir, "radar_mock.html"), title)
    print(f"[html] {len(body):,}자 → {body_path}" + (f" · 목업 {mock}" if mock else ""))
    return body_path


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    render()
