"""사이트 기본 페이지 — 소개(/p/about.html) · 개인정보처리방침(/p/privacy.html) · 문의(/p/contact.html) · 토론 운영 원칙(/p/board-rules.html, 11-29) · Newfact 캐릭터(/p/characters.html).
애드센스 신청 전 필수 페이지.

    .venv/bin/python experiments/site-pages/render_site_pages.py            # output/mock_about.html · mock_privacy.html · mock_contact.html
    .venv/bin/python experiments/site-pages/render_site_pages.py --dry      # 발행 미리 보기(쓰기 없음)
    .venv/bin/python experiments/site-pages/render_site_pages.py --publish  # Blogger 고정 페이지 만들기 · 고치기 (사용자 승인 뒤에만)

- 개인정보처리방침 내용은 코드에서 확인한 실제 동작대로(firestore.rules · comment-reply · 테마 localStorage). 동작이 바뀌면 여기도 고친다.
- 문의 이메일(CONTACT_EMAIL)은 사용자가 정할 때까지 빈칸 — 비어 있으면 발행하지 않는다.
- 광고 문단(ADS_ON)은 애드센스 승인 · 광고 게재와 같은 날 켠다.
"""
import html
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import design_kit as dk  # noqa: E402

OUT = os.path.join(HERE, "output")
CONTACT_EMAIL = "contact@newfact.app"   # 2026-11-21 도메인 구입 뒤 — Cloudflare 이메일 라우팅으로 운영자 네이버 메일함에 전달
ADS_ON = False              # 광고를 실제로 붙이는 날 True
EFFECTIVE = "2026년 11월 30일"   # 시행일 — 내용을 바꾸면 날짜도 바꾸고 아래 '바뀐 내용' 줄에 남긴다

ABOUT_PICS = True      # 소개 삽화 · 아이콘 = 고정 그림 저장소(img.newfact.app/about), 원본 = src/
ABOUT_IMG = "https://img.newfact.app/about"   # 목업은 output/about/ 사본 — img_store.py SOURCES 가 이 폴더를 올림
B_ICON, B_INDENT = 28, 8   # 강좌 느낌 시안 — 항목 아이콘 22 → 32 → 28(사용자) · 작은 아이콘 줄 8 들여쓰기(사용자)
SAY = {"up": "say_up", "down": "say_down"}   # 강조 줄 캐릭터 — 받은 그림, 없으면 기준 그림(ref_c_*)   # 발행 주소 · 목업은 output/about/ 사본
ABOUT_PX = 17         # 소개 · 개인정보처리방침 · 문의 본문 글자 — 세 페이지 같은 크기
ABOUT_LH = 31         # 본문 행간 — 19 · 35 를 글자 비율대로 줄임(35 × 17 / 19 ≈ 31)

P = f"font-size:{ABOUT_PX}px;line-height:{ABOUT_LH}px;color:#333;margin:0 0 16px;word-break:keep-all;padding-left:{dk.ALIGN_PX}px;"
UL = f"font-size:{ABOUT_PX}px;line-height:{ABOUT_LH}px;color:#333;margin:0 0 16px;padding-left:{dk.ALIGN_PX + 22}px;word-break:keep-all;"
TH = "text-align:left;padding:10px 12px;border-bottom:1px solid #E2E8F0;font-weight:700;color:#111;white-space:nowrap;vertical-align:top;"
TD = "padding:10px 12px;border-bottom:1px solid #E2E8F0;color:#333;vertical-align:top;word-break:keep-all;"


def p(t):
    return f'<p style="{P}">{t}</p>'


def ul(items):
    return f'<ul style="{UL}">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def table(head, rows, px=None, lh=None):
    h = "".join(f'<th style="{TH}">{c}</th>' for c in head)
    b = "".join("<tr>" + "".join(f'<td style="{TD}">{c}</td>' for c in r) + "</tr>" for r in rows)
    fs, fl = (f"{px}px", f"{lh}px") if px else (dk.NAME, dk.LH_CARD)
    return (f'<div style="overflow-x:auto;margin:0 0 16px;"><table style="border-collapse:collapse;width:100%;font-size:{fs};line-height:{fl};'
            f'background:#fff;border:1px solid #E2E8F0;border-radius:8px;"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>')


def brand(size=None):
    """문장 속 `Newfact` = 로고 + 로고 글꼴(Noto Sans KR 900) — 리포트 문장과 같은 render_html.brand_mark."""
    sys.path.insert(0, os.path.join(HERE, "..", "nvda-report"))
    import render_html as R  # noqa: E402
    return R.brand_mark(size or ABOUT_PX)


def lead(t, px=ABOUT_PX, lh=ABOUT_LH):
    st = dk.SEO_LEAD.replace(f"font-size:{dk.BODY};line-height:{dk.LH_BODY};", f"font-size:{px}px;line-height:{lh}px;", 1)
    return f'<p data-seo-lead="1" style="{st}padding-left:{dk.ALIGN_PX}px;">{t}</p>'


def mail(icon=False):
    if CONTACT_EMAIL:
        e = html.escape(CONTACT_EMAIL)
        if icon:   # 문의 페이지 이메일 줄 — 앞에 선 봉투 아이콘(메뉴 아이콘과 같은 선 1.8 · 20 칸 · 글자와 가운데 맞춤)
            env = ('<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" '
                   'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="display:block;flex:none;">'
                   '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 6.5L12 13l8.5-6.5"/></svg>')
            return (f'<a href="mailto:{e}" style="display:inline-flex;align-items:center;gap:8px;vertical-align:top;">'
                    f'<span style="display:flex;color:#333;">{env}</span>{e}</a>')
        return f'<a href="mailto:{e}">{e}</a>'
    return '<b style="color:#B91C1C;">[문의용 이메일 — 정해지면 채움]</b>'


def wrap(body):
    return dk.WRAP_OPEN + body + dk.WRAP_CLOSE


# ── 소개 ─────────────────────────────────────────────────────────────
def _label(name):
    """메뉴와 같은 라벨 주소(home-split/mock_menu.L) — 화면 이름은 메뉴에 보이는 말 그대로(헌법 제10조)."""
    from urllib.parse import quote
    return "/search/label/" + quote(name)


def _icons():
    """전체 메뉴 줄과 같은 선 아이콘(home-split/mock_menu.IC) — 색 없이 글자색(currentColor)."""
    sys.path.insert(0, os.path.join(HERE, "..", "home-split"))
    import mock_menu as M  # noqa: E402
    return {k: v.replace('class="mi"', 'width="22" height="22" style="display:block;"') for k, v in M.IC.items()}


TITLE_PX = 26         # 큰 제목 글자
ITEM_LH = ABOUT_LH - 2   # 아이콘 단락(무엇을 하나요 · 어떻게 만드나요)만 본문보다 2 좁게 (사용자 2차)
ITEM_GAP = 22         # 아이콘 단락 사이 · 제목 아래 — 행간 여백(29 − 17 = 12)보다 크게
SECTION_GAP = 48      # 구획 사이(큰 구분) — 구획 안 여백(22 · 16 · 10)보다 크게
RULE_PX, RULE_LH, RULE_GAP = 16, 26, 10   # 지키는 원칙 = 16 회색, 점 줄 사이 10 = 행간 여백보다 넓게
# 여백 원칙: 영역은 여백으로 가른다 — 영역 사이 여백은 그 안 문장의 행간 여백과 같으면 안 되고,
# 작은 구분(단락 · 점 줄) < 큰 구분(구획). 작은 여백을 큰 구분에 쓰지 않는다.


def _how_icons():
    """어떻게 만드나요 단락 아이콘 — 메뉴 아이콘과 같은 선 굵기 1.8 · 24 칸."""
    sys.path.insert(0, os.path.join(HERE, "..", "home-split"))
    import mock_menu as M  # noqa: E402
    d = {
        "data": "<ellipse cx='12' cy='6' rx='7' ry='2.5'/><path d='M5 6v12c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5V6'/><path d='M5 12c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5'/>",
        "compare": "<path d='M4 20h16'/><path d='M8 17V9M16 17V5'/><path d='M5 9h6M13 5h6'/>",
        "fact": "<circle cx='12' cy='12' r='8.5'/><path d='M8.2 12.3l2.6 2.6 5-5.4'/>",
        "rule": "<rect x='5' y='3' width='14' height='18' rx='2'/><path d='M8.5 7h7'/><path d='M8.5 11.5h1M11.5 11.5h1M14.5 11.5h1M8.5 15h1M11.5 15h1M14.5 15h1M8.5 18h1M11.5 18h1M14.5 18h1'/>",
        "study": "<path d='M2.5 9.5L12 5l9.5 4.5L12 14z'/><path d='M6.5 11.5v4.5c0 1.3 2.5 2.5 5.5 2.5s5.5-1.2 5.5-2.5v-4.5'/><path d='M21.5 9.5v5'/>",
        "record": "<path d='M12 3.5l8.5 4.5L12 12.5 3.5 8z'/><path d='M3.5 12L12 16.5 20.5 12'/><path d='M3.5 16L12 20.5 20.5 16'/>",
    }
    return {k: M.svg(v).replace('class="mi"', 'width="22" height="22" style="display:block;"') for k, v in d.items()}


def about(style="b"):
    # b = 강좌 글 느낌(짧은 문장 · 물음 · 형광펜 · 캐릭터 강조 줄 · 체크 목록 · 강좌 그림체 아이콘) = 발행본 · a = 옛 문장(비교용으로 남김)
    # — 헌법 전문(가 이름의 뜻 · 나 독자 · 라 기록) · 제1 · 2 · 5 · 6 · 7조와
    # 지금 메뉴(리포트 둘 · 증시 시황 · 증시 전망 · Hot Issue · 종목 목록 · Newfact 뉴스 · 주요 인물 발언 · 주식 공부)에 맞춤.
    # 고침: 독자 = 개인 투자자 · 페이지 전체 글자 단위 줄바꿈 · 로고는 첫 문장만 · 본문 17 · 행간 비율대로 ·
    # 제목 = 구분선 없이 본문 선 · 물음표 · 무엇을 하나요 · 어떻게 만드나요 = 아이콘 + 이름 줄 / 설명 줄(아이콘 칸 침범 없음, 링크 색 없음) ·
    # 지키는 원칙 = 16 회색 · 2px 점 · '누가 계산해도 같은 숫자' 문장 · 앞으로 · 연락 구획 뺌.
    ic = {**_icons(), **_how_icons()}
    if style == "b" and ABOUT_PICS:   # 강좌 느낌 시안 = 강좌 아이콘 그림체 13개(소개 페이지용, output/about/ic_*.webp)
        ic = {k: f'<img src="{ABOUT_IMG}/ic_{k}.webp" alt="" width="{B_ICON}" height="{B_ICON}" style="display:block;width:{B_ICON}px;height:{B_ICON}px;">' for k in ic}
    icw, ind = (B_ICON, B_INDENT) if style == "b" else (22, 0)
    al = dk.ALIGN_PX

    def h(title, gap=11, big=False):
        # big = 큰 제목(Newfact 란 · 무엇을 하나요? · 어떻게 만드나요?) — TITLE_PX · 행간 +8
        if big:
            return h(title, gap).replace(f"font-size:{dk.H2_SIZE};", f"font-size:{TITLE_PX}px !important;", 1).replace(f"line-height:{dk.LH_H2};", f"line-height:{TITLE_PX + 8}px !important;", 1)   # !important = 테마가 폰에서 구획 제목을 20 으로 덮는 것을 이김
        return dk.h2(title, line=False).replace("margin:28px 0 11px;padding:0;", f"margin:{SECTION_GAP}px 0 {gap}px;padding:0 0 0 {al}px;", 1)

    def para(t):
        return f'<p style="font-size:{ABOUT_PX}px;line-height:{ABOUT_LH}px;color:#333;margin:0 0 16px;padding-left:{al}px;">{t}</p>'

    def item(key, name, text, href=None):
        inner = (f'<span style="flex:none;width:{icw}px;height:{ITEM_LH}px;display:flex;align-items:center;color:#333;">{ic[key]}</span>'
                 f'<span style="flex:1;min-width:0;"><span style="display:block;font-weight:700;color:#111;">{name}</span>'
                 f'<span style="display:block;">{text}</span></span>')
        box = (f"display:flex;gap:12px;align-items:flex-start;margin:0 0 {ITEM_GAP}px;padding-left:{al + ind}px;"
               f"font-size:{ABOUT_PX}px;line-height:{ITEM_LH}px;color:#333;text-decoration:none;")
        return f'<a href="{href}" style="{box}">{inner}</a>' if href else f'<div style="{box}">{inner}</div>'

    def pic(name, alt):
        if not ABOUT_PICS:
            return ""
        return (f'<p style="margin:4px 0 20px;padding-left:{al}px;"><img src="{ABOUT_IMG}/about_{name}.webp" alt="{alt}" width="1280" height="720" loading="lazy" '
                f'style="display:block;width:100%;height:auto;border-radius:12px;"></p>')

    def pic2(a, b, alt_a, alt_b):   # 두 장 나란히 — 아침 미국 · 저녁 한국
        if not ABOUT_PICS:
            return ""
        one = lambda n, alt, r: (f'<img src="{ABOUT_IMG}/about_{n}.webp" alt="{alt}" width="1280" height="720" loading="lazy" '
                                 f'style="display:block;flex:1 1 0;min-width:0;height:auto;margin:0 !important;border-radius:{r} !important;">')
        # 두 장 사이는 붙이고 각지게 · 바깥 네 모서리만 둥글게(사용자) — 테마가 본문 그림에 둥근 모서리를 주므로 !important
        return f'<div style="display:flex;gap:0;margin:4px 0 24px;padding-left:{al}px;">{one(a, alt_a, "12px 0 0 12px")}{one(b, alt_b, "0 12px 12px 0")}</div>'

    def rule(t):
        dot = f'<span style="flex:none;width:2px;height:{RULE_LH}px;display:flex;align-items:center;"><span style="width:2px;height:2px;border-radius:1px;background:#6B7280;"></span></span>'
        return f'<li style="display:flex;gap:8px;margin:0 0 {RULE_GAP}px;">{dot}<span style="flex:1;min-width:0;">{t}</span></li>'

    rules = (f'<ul style="list-style:none;margin:0;padding:0 0 0 {al}px;font-size:{RULE_PX}px;line-height:{RULE_LH}px;color:#6B7280;">'
             + "".join(rule(t) for t in [
                 "확인된 변화와 그날 있었던 소식을 나눠 적습니다. 소식 하나를 주가가 움직인 원인으로 단정하지 않습니다.",
                 "전망은 결과가 나오기 전에 적고, 판정 기준도 미리 정합니다. 맞은 전망과 틀린 전망을 모두 그대로 남깁니다.",
                 "과거 기록은 조건과 표본 수를 함께 적고, 앞으로도 같다고 말하지 않습니다.",
                 "외부 의견(애널리스트 의견 · 목표가 · 인물 발언)은 누구의 말인지 밝혀 옮깁니다.",
                 "모든 독자에게 같은 글을 보여 줍니다. 유료 회원 · 유료 정보가 없습니다.",
             ]) + "</ul>")
    # 6차: 제목 줄 = `Newfact 소개`(로고는 제목 줄에만 — 뉴스 글 제목과 같은 테마 장치: 본문 [data-headline] + [data-news-post] 표식 →
    # 저장 제목의 `Newfact ` 를 머리 줄 로고로 바꿈, 테마 붙여넣기 없음) · 문장 속 Newfact 는 로고 없이 글자만 · '짧게' 뺌 ·
    # 설명글이 아니라 소개글 — 독자에게 주는 가치 · 하려는 일 · 계속 노력한다는 뜻을 문장에 녹임(과장 · 적중 자랑 없이, 헌법 제5 · 6 · 7조 안에서) ·
    # 주식 공부 = 주식 공부 페이지 소개 문장에 맞춤 · 아이콘 학사모.
    # 7차: 제목 줄 `소개`(폰 18 · PC 23 — 11-27 1 줄임) = 작은 회색 글씨 · 사이 막대 없이 로고 글자와 비슷하게(Noto Sans KR 900 · 검정) — 이 페이지 안 style 로만 덮음 ·
    # `Newfact` 굵게 = 맨 위 문장 + `Newfact 란` 구획만(확인된 사실만 · 앞으로의 Newfact 는 보통 굵기)
    B = lambda t: f'<b style="font-weight:700;color:#111;">{t}</b>'
    NF = B("Newfact")
    mark = ('<style>.nf-title .nf-title-sub{font-family:\'Noto Sans KR\',sans-serif;font-weight:900;font-size:18px;line-height:22px;color:#000;letter-spacing:-0.3px;}'
            '.nf-title .nf-title-sub::before{display:none;}.nf-title{gap:6px;}'
            '@media (min-width:681px){.nf-title .nf-title-sub{font-size:23px;line-height:28px;}}</style>'
            '<span data-headline="1" data-news-post="about" hidden></span>')
    lead_p = lead(NF + " 는 미국 · 한국 주식시장에서 오늘 무엇이 달라졌는지를 데이터로 찾아 알리고, 그 변화가 어떻게 이어졌는지를 기록하는 주식 데이터 리포트입니다.")
    body = (
        mark + lead_p + pic("hero_v2", "큰 나무 아래 탁자에 둘러앉아 종이를 들여다보는 상승이 · 분석이 · 하락이")
        + h("Newfact 란", big=True)
        + para("Newfact = " + B("New") + " + " + B("Fact") + ".<br>새로 생긴 변화 가운데 확인할 수 있는 사실이라는 뜻입니다. "
               "뉴스가 무슨 일이 일어났는지를 말한다면, " + NF + " 는 무엇이 평소와 달라졌는지를 말합니다.")
        + para("주식 정보는 넘쳐 나지만, 그 안에서 내 판단에 정말 필요한 사실을 골라내기는 갈수록 어렵습니다. "
               + NF + " 는 매일 시장을 확인하면서도 자료를 하나하나 분석할 시간은 없는 개인 투자자를 대신해, 수많은 자료를 먼저 읽고 견주어 봅니다. "
               "오늘 정말 달라진 것이 무엇인지, 평소와 얼마나 다른지, 무엇과 이어지는지를 한눈에 확인하실 수 있습니다.")
        + pic("pick", "종이 더미 맨 위에서 빛나는 한 장을 바라보는 상승이")
        + para("아침에는 밤사이 미국 시장을, 저녁에는 그날 한국 시장을 전합니다. "
               "바쁜 하루에도 시장의 중요한 변화를 놓치지 않도록, 믿고 볼 수 있는 기록을 날마다 쌓아 갑니다.")
        + para("투자에서는 아는 것이 늘어도 망설임이 남습니다. 무엇을 고르든 다른 가능성 하나를 내려놓아야 하기 때문입니다. "
               + NF + " 는 그 망설임의 시간을 독자의 것으로 여깁니다. "
               "시장마다 장이 끝난 뒤 한 번, 달라진 것과 평소와의 차이를 차분히 전하고, 판단은 독자께 맡깁니다.")
        + pic("wait", "노을 지는 갈림길 앞에 선 상승이와 하락이, 가운데 놓인 등불")
    )
    what = (
        h("무엇을 하나요?", gap=ITEM_GAP, big=True)
        + pic2("daily", "daily_night", "아침, 우편함에서 소식을 꺼내는 상승이", "저녁, 우편함 옆에 선 상승이")
        + item("report", "증시 리포트", "장이 끝나면 지수 · 금리 · 환율 · 업종 움직임과 주요 뉴스를 한 편에 모읍니다. "
               "미국 장은 한국 아침에, 한국 장은 그날 저녁에 나와 하루 시장을 한 번에 살필 수 있습니다.")
        + item("story", "증시 시황", "숫자만으로는 보이지 않는 그날 시장의 흐름과 눈에 띈 종목을, 글 한 편으로 읽기 쉽게 풀어 씁니다.", _label("증시 시황"))
        + item("news", "Newfact 뉴스", "국내 여러 보도에서 확인된 사실만 추리고, 관련 종목이 시장과 견줘 얼마나 움직였는지를 함께 보여 줍니다.", _label("Newfact 뉴스"))
        + item("stock", "종목 페이지", "미국 · 한국 주요 종목과 상장지수펀드(ETF)의 가격 흐름, 평소 움직임과의 비교, 실적 · 공시, 함께 움직이는 종목을 한 화면에 모았습니다. "
               "여러 곳을 찾아다니지 않아도 됩니다.", "/p/stock-lists.html")
        + item("forecast", "증시 전망", "시장이 갈 수 있는 갈래와 그 근거를 미리 적어 두고, 정한 날에 실제로 어떻게 됐는지 다시 확인합니다.", "/p/forecast-list.html")
        + item("issue", "Hot Issue", "시장을 흔드는 큰 사건이 생기면 뉴스 흐름과 시장 반응을 처음부터 이어서 기록합니다. 사건의 전체 흐름을 한 자리에서 따라갈 수 있습니다.")
        + item("people", "주요 인물 발언", "시장에 영향을 주는 인물이 무엇을 말했는지 모아, 말의 방향이 어떻게 바뀌어 가는지 볼 수 있게 정리합니다.", _label("인물 발언"))
        + item("study", "주식 공부", "처음 배우는 기본부터 흔히 듣는 말을 데이터로 확인하기까지, 주식을 제대로 알아 가는 강좌입니다.", "/p/study.html")
        + h("어떻게 만드나요?", gap=ITEM_GAP, big=True)
        + pic("rule", "키 재는 나무 기둥에 분필로 새 금을 긋는 상승이")
        + item("data", "공개 자료 · 종가 기준", "공개된 시세 · 미국 증권거래위원회(SEC)와 금융감독원 전자공시(DART) 공시 · 미국 연방준비은행(FRED)과 한국은행(ECOS) 경제 지표 · 뉴스를 모아, "
               "미리 정한 계산 규칙으로 숫자를 만듭니다. 가격은 종가 기준입니다.")
        + item("compare", "비교 대상과 함께", "숫자는 견줄 대상이 있어야 뜻이 생깁니다. 종목은 시장 · 업종과, 지표는 그 지표의 평소와 견준 값을 함께 싣습니다.")
        #: 수집기 글 = 같은 사건 보도 여러 건에서 사실만 뽑아 씀. '새로 쓴 글' · 부정문(단독 안 씀 등) 쓰지 않기
        + item("fact", "확인된 사실만", "Newfact 의 국내 기사는 같은 사건을 다룬 여러 보도에서 확인된 사실만 모아 전달합니다.")
        + item("rule", "숫자는 규칙이, 글은 AI 가 돕습니다", "뉴스 분류 · 번역 · 해설 문장 일부는 AI 가 쓰며, 숫자 계산은 AI 가 하지 않습니다. 검색창의 답도 AI 없이 정리된 숫자로 보여 줍니다.")
        + item("record", "같은 기준으로 쌓는 기록", "기록은 날마다 같은 기준으로 쌓습니다. 하루치 기록은 작지만, 쌓일수록 지난 비슷한 때에 어떻게 됐는지를 더 깊이 보여 드릴 수 있습니다.")
    )
    tail = (
        h("지키는 원칙", gap=ITEM_GAP)
        + rules
        + pic("record", "공책이 가지런히 꽂힌 책장을 올려다보는 하락이와 상승이")
        + h("앞으로의 Newfact")
        + para("Newfact 는 아직 자라는 중입니다. 다루는 종목과 자료를 꾸준히 넓히고, 더 쉽게 읽히도록 화면을 계속 고쳐 가고 있습니다. "
               "화려한 예측보다 확인할 수 있는 사실을, 한 번의 적중보다 날마다 같은 기준으로 쌓은 기록을 더 값지게 여깁니다.")
        + para("개인 투자자가 스스로 판단하는 데 꼭 필요한 자료가 되도록 노력하겠습니다. Newfact 가 성장해 가는 모습을 지켜봐 주세요.")
    )
    body = body + what + tail
    if style == "b":
        from course.render_course import DECO   # 강좌 글 꾸밈(형광펜 · 캐릭터 강조 줄) 그대로
        T_ICON = 36   # 제목 아이콘 — 30 에서 20% 크게(사용자)
        ico = lambda name, px=T_ICON, gap=3: f'<img src="{ABOUT_IMG + "/ic_" + name[3:] if name.startswith("ic_") else "https://img.newfact.app/study/" + name}.webp" alt="" width="{px}" height="{px}" style="flex:none;display:block;width:{px}px;height:{px}px;margin-right:{gap}px;">'   # 글자와 사이 = 제목 gap 10 + 3 (8 → -2 → 사용자 +5)
        hi_of = lambda h2, name: h2.replace("align-items:baseline", "align-items:center", 1).replace('">', '">' + ico(name), 1)   # dk.h2 의 baseline 이 뒤에서 덮어 아이콘이 위로 떴음   # 아이콘 = 제목 글자 세로 가운데
        hi = lambda name, title, **kw: hi_of(h(title, **kw), name)
        M = lambda t: f'<mark style="{DECO["mark"]}">{t}</mark>'
        chk = lambda rows: "".join(
            f'<div style="display:flex;gap:13px;align-items:flex-start;margin:0 0 8px;padding-left:{al + ind}px;font-size:{ABOUT_PX}px;line-height:{ABOUT_LH}px;color:#333;">'
            f'<span style="flex:none;width:22px;height:{ABOUT_LH}px;display:flex;align-items:center;">{ico("check", 22, gap=0)}</span><span style="flex:1;min-width:0;">{t}</span></div>' for t in rows) + '<div style="height:12px;"></div>'
        say = lambda who, t: (
            f'<div style="{DECO["char"]}margin:24px 0 24px {al}px;">'
            + (f'<img src="{ABOUT_IMG}/{SAY.get(who, "ref_c_" + who)}.webp" alt="" width="72" height="72" style="flex:none;width:72px;height:72px;object-fit:contain;">' if ABOUT_PICS else "")
            + f'<span style="{DECO["char_text"]}">{t}</span></div>')
        body = (
            mark + lead_p + pic("hero_v2", "큰 나무 아래 탁자에 둘러앉아 종이를 들여다보는 상승이 · 분석이 · 하락이")
            + hi("bulb", "Newfact 란", big=True)
            + para("Newfact = " + B("New") + " + " + B("Fact") + ".<br>" + M("새로 생긴 변화 가운데 확인할 수 있는 사실") + "이라는 뜻입니다.")
            + para("뉴스는 무슨 일이 일어났는지를 말합니다. " + NF + " 는 " + B("무엇이 평소와 달라졌는지") + "를 말합니다.")
            + say("up", "오늘, 무엇이 평소와 달라졌을까요?")
            + para("주식 정보는 넘쳐 납니다. 그런데 그 안에서 " + M("내 판단에 정말 필요한 사실") + "을 골라내기는 갈수록 어렵습니다.")
            + para("그래서 " + NF + " 가 먼저 읽고 견주어 봅니다. 매일 시장을 확인하면서도 자료를 하나하나 분석할 시간은 없는 개인 투자자를 대신해서입니다.")
            + chk(["오늘 정말 " + B("달라진 것") + "이 무엇인지", B("평소와 얼마나") + " 다른지", B("무엇과 이어지는지")])
            + pic("pick", "종이 더미 맨 위에서 빛나는 한 장을 바라보는 상승이")
            + para(B("아침에는 밤사이 미국 시장") + "을, " + B("저녁에는 그날 한국 시장") + "을 전합니다. "
                   "바쁜 하루에도 시장의 중요한 변화를 놓치지 않도록, 믿고 볼 수 있는 기록을 날마다 쌓아 갑니다.")
            + para("투자에서는 아는 것이 늘어도 망설임이 남습니다. 왜 그럴까요? 무엇을 고르든 다른 가능성 하나를 내려놓아야 하기 때문입니다.")
            + say("down", "망설이는 시간은 독자의 것입니다.")
            + para(NF + " 는 " + M("그 망설임의 시간을 독자의 것") + "으로 여깁니다. "
                   "시장마다 장이 끝난 뒤 한 번, 달라진 것과 평소와의 차이를 차분히 전하고, " + B("판단은 독자께 맡깁니다."))
            + pic("wait", "노을 지는 갈림길 앞에 선 상승이와 하락이, 가운데 놓인 등불")
            + what.replace(h("무엇을 하나요?", gap=ITEM_GAP, big=True), hi("magnifier", "무엇을 하나요?", gap=ITEM_GAP, big=True), 1).replace(h("어떻게 만드나요?", gap=ITEM_GAP, big=True), hi("ic_tools", "어떻게 만드나요?", gap=ITEM_GAP, big=True), 1)
            + hi("ic_shield", "지키는 원칙", gap=ITEM_GAP, big=True)   # 체크는 목록 점에 쓰므로 제목은 따로 — 방패(소개 페이지용 새 아이콘)
            + chk([
                B("변화와 소식을 나눠 적습니다.") + " 소식 하나를 주가가 움직인 원인으로 단정하지 않습니다.",
                B("전망은 결과가 나오기 전에 적습니다.") + " 판정 기준도 미리 정하고, 맞은 전망과 틀린 전망을 모두 그대로 남깁니다.",
                B("과거 기록은 조건과 표본 수를 함께 적습니다.") + " 앞으로도 같다고 말하지 않습니다.",
                B("외부 의견은 누구의 말인지 밝혀 옮깁니다.") + " 애널리스트 의견 · 목표가 · 인물 발언이 그렇습니다.",
                B("모든 독자에게 같은 글을 보여 줍니다.") + " 유료 회원 · 유료 정보가 없습니다.",
            ])
            + pic("record", "공책이 가지런히 꽂힌 책장을 올려다보는 하락이와 상승이")
            + hi("ic_sprout", "앞으로의 Newfact", big=True)
            + para("Newfact 는 아직 자라는 중입니다. 다루는 종목과 자료를 꾸준히 넓히고, 더 쉽게 읽히도록 화면을 계속 고쳐 가고 있습니다.")
            + para(M("화려한 예측보다 확인할 수 있는 사실을, 한 번의 적중보다 날마다 같은 기준으로 쌓은 기록을") + " 더 값지게 여깁니다.")
            + para("개인 투자자가 스스로 판단하는 데 꼭 필요한 자료가 되도록 노력하겠습니다. Newfact 가 성장해 가는 모습을 지켜봐 주세요.")
        )
    # 글자 단위 줄바꿈 = 페이지 전체(사용자 3차) — 감싸는 div 한 번 + 첫 문장 keep-all 바꿈
    return wrap('<div style="word-break:break-all;">' + body.replace("word-break:keep-all", "word-break:break-all") + "</div>")


# ── 개인정보처리방침 ─────────────────────────────────────────────────
# 바뀐 내용 — 발행된 방침을 고치면 (시행일, 한 줄) 을 더하고 EFFECTIVE 도 바꾼다. 8절에 보인다
CHANGES = [("2026년 11월 30일", "1절 · 3절 문구를 쉽게 고쳤습니다. 받는 정보와 맡기는 곳은 그대로입니다."),
           ("2026년 11월 30일", "4절 브라우저에 저장하는 것을 실제대로 고쳤습니다. 관심 종목 · 최근 본 종목 · 앱 추가 안내를 닫은 때를 더하고, 쓰지 않는 장중 시세 설정은 뺐습니다.")]


PRIV_GAP = 48     # 번호 구획 사이 여백 — 기본 28 + 20
DOT_PX, DOT_GAP = 3, 15   # 점 3px · 점과 글자 사이 15
# 개인정보처리방침 1 · 2절(11-30 사용자): 본문보다 1 작게 — 문단 17/31 → 16/29 · 표 16/24 → 15/23(행간도 글자 비율대로)
# 2절 점 줄: 점과 글자 사이 15 → 7 · 점 줄 사이 0 → 5
# 11-30 밤(사용자): 페이지 본문 전체 1 더 작게(행간 비율대로) — 3절부터 17/31 → 16/29 · 1 · 2절 16/29 → 15/27, 구획 제목 22/28 → 16/20, 표 넘겨 보기
PRIV_PX, PRIV_LH = ABOUT_PX - 1, 29
PRIV_SM_PX, PRIV_SM_LH = PRIV_PX, PRIV_LH   # 1 · 2절도 본문과 같은 16/29(11-30 밤)
PRIV_TB_PX, PRIV_TB_LH = 15, 22   # 표 15 · 행간 23 → 22(11-30 밤 1 좁게)
PRIV_TB_PAD = 5   # 표 칸 위아래 여백 10 → 5 = 줄마다 10 좁게(11-30 밤)
PRIV_H2 = ("font-size:22px;font-weight:700;line-height:28px;", "font-size:16px !important;font-weight:700;line-height:20px !important;")   # !important = 테마 폰 규칙 `.post-body h2 { 20/26 !important }` 를 이 제목만 이김(인라인 important > 시트 important)   # 구획 제목 16(행간 28 × 16/22 ≈ 20, 11-30 밤 20 → 16) — 개인정보처리방침 · 문의
PRIV_TB_MIN = 560   # 표 최소 폭 — 폰(본문 약 340)에서는 옆으로 넘겨 본다
PRIV2_DOT_GAP, PRIV2_ITEM_GAP = DOT_GAP - 8, 8   # 점 줄 사이 5 → 8(11-30 밤)
PRIV_DOT_IN = 10   # 글머리표 들여쓰기 — 본문 기준선보다 10 안쪽(11-30 밤)
PRIV_DOT_LH = PRIV_LH - 1   # 글머리표 줄만 행간 29 → 28(11-30 밤) — 문단은 29


def _dots(items, px=ABOUT_PX, lh=ABOUT_LH, gap=DOT_GAP, item_gap=0):
    """개인정보처리방침 글머리표 — 3px 점 · 글자와 gap 띄움(점은 첫 줄 가운데) · 점 줄 사이 item_gap."""
    dot = (f'<span style="flex:none;width:{DOT_PX}px;height:{lh}px;display:flex;align-items:center;">'
           f'<span style="width:{DOT_PX}px;height:{DOT_PX}px;border-radius:50%;background:#333;"></span></span>')
    n = len(items)
    return (f'<ul style="list-style:none;margin:0 0 16px;padding:0 0 0 {dk.ALIGN_PX}px;font-size:{px}px;line-height:{lh}px;color:#333;word-break:keep-all;">'
            + "".join(f'<li style="display:flex;align-items:flex-start;gap:{gap}px;margin:0 0 {item_gap if k < n - 1 else 0}px;padding:0;list-style:none;">{dot}<span style="flex:1;min-width:0;">{i}</span></li>' for k, i in enumerate(items))
            + "</ul>")


def _p_sm(t):
    return f'<p style="{P}">{t}</p>'.replace(f"font-size:{ABOUT_PX}px;line-height:{ABOUT_LH}px;", f"font-size:{PRIV_SM_PX}px;line-height:{PRIV_SM_LH}px;", 1)


def _p_priv(t):
    return f'<p style="{P}">{t}</p>'.replace(f"font-size:{ABOUT_PX}px;line-height:{ABOUT_LH}px;", f"font-size:{PRIV_PX}px;line-height:{PRIV_LH}px;", 1)


PRIV_HINT = (f'<span data-pv-hint="1" style="margin-left:auto;flex:none;font-size:{dk.LEGEND_FS};line-height:{dk.LH_TINY};font-weight:400;color:{dk.FAINT};white-space:nowrap;">'
             f'{dk.SCROLL_HINT} ›</span>')   # 1절 제목 줄 오른쪽 — 표가 넘칠 폭(아래 PRIV_CSS)에서만
# 넘겨 보기 그림자 — 테마 JS 없이 CSS 만: 오른쪽 끝에 그림자(scroll = 틀에 붙음), 표 끝에 흰 덮개(local = 표와 같이 움직임) → 끝까지 넘기면 그림자가 덮여 사라진다. 왼쪽도 같은 짝
PRIV_SHADOW = ("background:"
               "linear-gradient(to right,#fff 40%,rgba(255,255,255,0)) left center/24px 100% no-repeat local,"
               "linear-gradient(to left,#fff 40%,rgba(255,255,255,0)) right center/24px 100% no-repeat local,"
               "radial-gradient(farthest-side at 0 50%,rgba(0,0,0,.2),rgba(0,0,0,0)) left center/12px 100% no-repeat scroll,"
               "radial-gradient(farthest-side at 100% 50%,rgba(0,0,0,.2),rgba(0,0,0,0)) right center/12px 100% no-repeat scroll;"
               "background-color:#fff;")
PRIV_CSS = f"<style>@media (min-width:{PRIV_TB_MIN + 41}px){{[data-pv-hint]{{display:none !important;}}}}</style>"   # 표가 다 들어가는 폭(본문 = 화면 − 좌우 여백)에선 안내 숨김


def _table_scroll(head, rows):
    """개인정보처리방침 1절 표 — 넘겨 보기(표 최소 폭 PRIV_TB_MIN · 안내는 제목 줄 · 넘길 것이 남은 쪽 그림자)."""
    t = table(head, rows, PRIV_TB_PX, PRIV_TB_LH)
    t = t.replace('<div style="overflow-x:auto;margin:0 0 16px;">',
                  f'<div style="display:grid;grid-template-columns:minmax(0,1fr);margin:0 0 16px;"><div style="overflow-x:auto;-webkit-overflow-scrolling:touch;{PRIV_SHADOW}">', 1)
    t = t.replace("border-collapse:collapse;width:100%;", f"border-collapse:collapse;width:100%;min-width:{PRIV_TB_MIN}px;", 1)
    t = t.replace("background:#fff;border:1px solid #E2E8F0;", "background:transparent;border:1px solid #E2E8F0;", 1)
    t = t.replace("padding:10px 12px;", f"padding:{PRIV_TB_PAD}px 12px;")
    return PRIV_CSS + t + "</div>"   # 바깥 grid 한 칸(minmax 0) — 표 최소 폭이 페이지를 밀지 않고 이 안에서만 넘어가게


def _ul2(items):
    return _dots(items, PRIV_SM_PX, PRIV_DOT_LH, PRIV2_DOT_GAP, PRIV2_ITEM_GAP).replace(
        f"padding:0 0 0 {dk.ALIGN_PX}px;", f"padding:0 0 0 {dk.ALIGN_PX + PRIV_DOT_IN}px;", 1)


def _sections():
    """개인정보처리방침 · 문의 구획 — 제목 아래 구분선 없음 · 둘째 구획부터 위 여백 +20."""
    n = [0]

    def sec(title, body, aside=""):
        n[0] += 1
        s = dk.section(title, body, line=False, aside=aside, one_line=bool(aside))
        return s.replace("margin:28px 0 11px;", f"margin:{PRIV_GAP}px 0 11px;", 1) if n[0] > 1 else s
    return sec


NO_TOP_LINE = '<style>.post-shell .post-nav,.post-shell.ends-text .post-nav{border-bottom:0 !important;}</style>'   # TOP 줄 아래 구분선 없음(테마 기본값 덮음)
PRIVACY_BOARD = False   # 새 댓글(Cloudflare)을 모두에게 여는 날(테마 BOARD_ALL) True + EFFECTIVE · CHANGES 함께 — 그 전엔 목업(mock_privacy-board)만


def privacy(board=None):
    board = PRIVACY_BOARD if board is None else board
    sec0 = _sections()

    def sec(title, body, aside=""):
        return sec0(title, body, aside).replace(*PRIV_H2, 1).replace(f"margin:{PRIV_GAP}px 0 11px;", f"margin:{PRIV_GAP - 15}px 0 11px;", 1) \
            .replace("line-height:20px !important;margin:", "line-height:20px !important;padding-left:%dpx !important;margin:" % dk.ALIGN_PX, 1)   # 구획 사이 48 → 33 · 번호 제목 = 본문 세로 기준선(11-30 밤, 이 페이지만)
    p = _p_priv   # 본문 = 16/29 (소개 · 문의는 17/31 그대로)

    ul = _ul2   # 8절 바뀐 내용 줄도 2절과 같은 점 모양(점 · 글자 7 · 줄 사이 8 · 행간 28)
    ads = []
    if ADS_ON:
        ads = [sec("광고와 쿠키", p(
            "이 블로그는 Google 애드센스 광고를 싣습니다. Google 을 포함한 제3자 광고 업체는 쿠키를 사용해, 이용자가 이 블로그나 다른 웹사이트를 방문한 기록을 바탕으로 광고를 보여 줄 수 있습니다. "
            "Google 의 광고 쿠키 사용으로 Google 과 파트너는 이용자의 방문 기록에 따라 광고를 게재할 수 있습니다.")
            + p('맞춤 광고는 <a href="https://adssettings.google.com" rel="nofollow noopener" target="_blank">Google 광고 설정</a>에서 끌 수 있고, '
                '<a href="https://www.aboutads.info" rel="nofollow noopener" target="_blank">www.aboutads.info</a> 에서 다른 제3자 업체의 맞춤 광고 쿠키도 거부할 수 있습니다. '
                'Google 이 정보를 쓰는 방식은 <a href="https://policies.google.com/technologies/partner-sites" rel="nofollow noopener" target="_blank">Google 파트너 사이트 정책</a>에 있습니다.'))]
    # 1절 = 표(11-30 A안). 항목은 법이 적으라는 것(처리 항목 · 목적)이라 빼지 않고 말만 독자 말로
    sec1 = _table_scroll(
        ["언제", "받는 정보", "쓰는 곳"],
        [["글만 읽을 때", "받는 정보 없음", "—"],
         ["Google 로그인(댓글을 쓸 때)", "Google 계정의 이름 · 프로필 사진 · 이메일 주소 · 계정 구분 번호", "댓글에 이름 · 사진 표시, 본인 댓글 지우기"],
         ["댓글을 쓸 때", "댓글 내용 · 쓴 시각", "댓글 표시 · 답글, 짧은 시간에 반복해 올리는 것 막기"],
         ["이메일로 문의할 때", "보낸 사람 메일 주소 · 메일 내용", "답장, 요청 처리"]],
    ) + _p_sm("이메일 주소는 Google 로그인에만 쓰고, 화면에 보이지 않으며 댓글과 함께 저장하지 않습니다. "
          "댓글 작성자 이름 · 프로필 사진 · 댓글 내용은 <b>누구나 볼 수 있게 공개</b>됩니다.")
    # 3절 = 문장(11-30 확정). 맡기는 회사 이름 · 나라는 법이 적으라는 것 — AI 답글 사슬(llm_chain "comment")이 바뀌면 이름도 고친다
    sec3 = (p("댓글과 로그인 정보는 Google 에 저장합니다. 댓글에 답글을 만들 때는 댓글 내용과 글 제목만 AI 서비스에 보내고, 이름 · 사진 · 이메일은 보내지 않습니다. "
              "새 댓글 알림은 댓글 내용과 작성자 이름을 Slack 으로 받습니다. 문의 메일은 Cloudflare 를 거쳐 운영자 메일함으로 전달됩니다.")
            + p("맡기는 곳은 Google(저장), Groq · NVIDIA · Google(AI 답글), Slack(알림), Cloudflare(메일 전달)이고, 정보는 모두 미국에 있는 서버로 갑니다. "
                "정보는 댓글을 쓰거나 메일을 보내는 순간 인터넷으로 옮겨지고, 보관 기간은 2절과 같습니다.")
            + p("댓글을 쓰지 않으면 국외로 옮겨지는 정보가 없고, 글을 읽는 데는 제한이 없습니다. "
                "문의 메일에 개인정보를 적고 싶지 않으면 댓글로 남겨도 됩니다."))
    sec2 = _ul2([
            "댓글과 작성자 이름 · 사진은 작성자가 지울 때까지 보관합니다. 댓글 옆 삭제 버튼으로 언제든 직접 지울 수 있습니다.",
            "로그인 정보를 지우고 싶으면 아래 연락처로 요청해 주세요. 확인 뒤 지체 없이 지웁니다.",
            "문의 메일은 답장과 요청 처리가 끝난 날부터 1년 동안 보관한 뒤 지웁니다. 같은 요청이 다시 올 때 확인하기 위해서입니다.",
            "법령에 따라 보관해야 하는 경우는 그 기간 동안만 보관합니다.",
        ])
    # 4절 = 테마 localStorage 실제(11-30 대조: 홈 시장 · 로그인 표시 · as-watch · as-recent · 앱 추가 안내 닫은 때, 꺼진 as_live_kr 뺌)
    keep = ("홈에서 미국 · 한국 중 무엇을 볼지와 로그인 여부 표시, 관심 종목 목록, 검색에서 최근 본 종목(10개까지), "
            "홈 화면에 앱 추가 안내를 닫은 때(14일 동안 다시 띄우지 않으려고)")
    sec4 = p(f"{keep}를 이용자의 브라우저에 남깁니다(localStorage). "
             "이 값은 블로그 서버로 보내지 않으며, 브라우저의 사이트 데이터 삭제로 지울 수 있습니다.")
    if board:   # 새 댓글(infra/board — D1 표 users · items · reacts · reports · post_edits, 11-30 코드 확인)
        sec1 = _table_scroll(
            ["언제", "받는 정보", "쓰는 곳"],
            [["글만 읽을 때", "받는 정보 없음", "—"],
             ["Google 로그인(댓글을 쓸 때)", "Google 계정의 이메일 주소 · 이름 · 프로필 사진 · 계정 구분 번호", "로그인 확인(댓글 서버에는 계정 구분 번호만 저장)"],
             ["별명을 정할 때", "별명 · 소개 · 고른 프로필 그림", "댓글에 작성자로 표시"],
             ["댓글을 쓸 때", "글 · 답글 내용 · 붙인 종목 · 쓴 시각 · 고치기 전 내용", "댓글 표시 · 답글, 짧은 시간에 반복해 올리는 것 막기, 신고 확인"],
             ["좋아요 · 싫어요 · 신고를 누를 때", "누른 글 · 누른 시각", "한 사람 한 번만 세기, 신고 처리"],
             ["토론 운영 원칙을 어겼을 때", "경고 · 정지 기록", "운영 원칙 적용"],
             ["이메일로 문의할 때", "보낸 사람 메일 주소 · 메일 내용", "답장, 요청 처리"]],
        ) + _p_sm("Google 계정의 이름 · 프로필 사진은 화면에 쓰지 않고 댓글 서버에 저장하지 않습니다. 이메일 주소는 로그인에만 쓰고 화면에 보이지 않습니다. "
              "별명 · 소개 · 프로필 그림 · 댓글 내용은 <b>누구나 볼 수 있게 공개</b>됩니다. 누가 좋아요 · 싫어요 · 신고를 눌렀는지는 공개하지 않습니다.")
        sec2 = _ul2([
            "글과 답글은 작성자가 지울 때까지 보관합니다. 지우면 내용과 고치기 전 내용을 함께 지웁니다. 답글이 달린 글은 다른 사람의 답글을 지키려고 ‘삭제된 글입니다’ 자리만 남습니다.",
            "탈퇴하면 글 · 답글 · 별명 · 소개 · 프로필 그림 · 좋아요 · 싫어요 · 신고 기록과 경고 · 정지 기록, 계정 구분 번호까지 바로 모두 지우고, 탈퇴한 뒤에는 보관하지 않습니다.",
            "Google 로그인 정보를 지우고 싶으면 아래 연락처로 요청해 주세요. 확인 뒤 지체 없이 지웁니다.",
            "문의 메일은 답장과 요청 처리가 끝난 날부터 1년 동안 보관한 뒤 지웁니다. 같은 요청이 다시 올 때 확인하기 위해서입니다.",
            "법령에 따라 보관해야 하는 경우는 그 기간 동안만 보관합니다.",
        ])
        sec3 = (p("로그인은 Google(Firebase 인증)이 처리하고, 댓글과 회원 정보(별명 · 소개 · 프로필 그림 · 기록)는 Cloudflare 에 저장합니다. "
                  "댓글에 답글을 만들 때는 댓글 내용과 글 제목만 AI 서비스에 보내고, 별명 · 이메일은 보내지 않습니다. "
                  "새 댓글 알림은 댓글 내용과 별명을 Slack 으로 받습니다. 문의 메일은 Cloudflare 를 거쳐 운영자 메일함으로 전달됩니다.")
                + p("맡기는 곳은 Google(로그인), Cloudflare(댓글 저장 · 메일 전달), Groq · NVIDIA · Google(AI 답글), Slack(알림)입니다. "
                    "댓글 저장 서버는 Cloudflare 의 아시아 · 태평양 지역에 있고, 나머지는 미국에 있는 서버입니다. "
                    "정보는 로그인하거나 댓글을 쓰거나 메일을 보내는 순간 인터넷으로 옮겨지고, 보관 기간은 2절과 같습니다.")
                + p("댓글을 쓰지 않으면 국외로 옮겨지는 정보가 없고, 글을 읽는 데는 제한이 없습니다. "
                    "문의 메일에 개인정보를 적고 싶지 않으면 댓글로 남겨도 됩니다."))
        sec4 = p(f"{keep}를 이용자의 브라우저에 남깁니다(localStorage). "
                 "댓글 화면은 방금 쓴 글 · 보던 자리를 그 탭이 열려 있는 동안만 기억합니다(sessionStorage). "
                 "이 값은 블로그 서버로 보내지 않으며, 브라우저의 사이트 데이터 삭제로 지울 수 있습니다.")
    changes = ul([f"{d}: {t}" for d, t in CHANGES]) if CHANGES else ""
    return wrap(
        lead('<b style="font-weight:700;">Newfact</b>' + f"는 이용자의 개인정보를 필요한 만큼만 받고, 받은 목적에만 씁니다. 이 방침은 {EFFECTIVE}부터 적용합니다.", PRIV_PX, PRIV_LH)
        + sec("1. 받는 정보와 쓰는 곳", sec1, PRIV_HINT)
        + sec("2. 보관 기간과 지우기", sec2)
        + sec("3. 처리를 맡기는 곳 · 국외 이전", sec3)
        + sec("4. 브라우저에 저장하는 것", sec4)
        + "".join(ads)
        + sec("5. 제3자 제공", p("법령에 따른 요청이 있는 경우를 빼고, 이용자의 개인정보를 제3자에게 팔거나 넘기지 않습니다."))
        + sec("6. 이용자의 권리", p(
            "이용자는 자기 개인정보를 보거나 고치거나 지우거나 처리를 멈춰 달라고 요청할 수 있습니다. 아래 연락처로 요청하면 지체 없이 처리합니다. "
            "만 14세 미만은 댓글을 쓰지 않도록 부탁드립니다."))
        + sec("7. 개인정보 보호 연락처", p(f"개인정보 관련 문의 · 요청: {mail()}")
            + p('개인정보 침해 상담은 개인정보침해신고센터(국번 없이 118, <a href="https://privacy.kisa.or.kr" rel="nofollow noopener" target="_blank">privacy.kisa.or.kr</a>), '
                '개인정보분쟁조정위원회(1833-6972, <a href="https://www.kopico.go.kr" rel="nofollow noopener" target="_blank">www.kopico.go.kr</a>)에서도 받을 수 있습니다.'))
        + sec("8. 방침이 바뀌면", p(f"내용이 바뀌면 이 페이지에 시행일과 함께 알립니다. 현재 시행일: {EFFECTIVE}.") + changes)
        + NO_TOP_LINE
    )


MY_ON, MOVE_ON = True, False   # MY 페이지를 여는 날 · 다른 기기로 옮기기를 여는 날 True + 공고일자 · 시행일자 함께(9절: 보통 7일 전, 받는 항목이 늘면 30일 전 공지)

RANK_ON = True   # 모의투자 순위 참가(12-27 연 날 = 공고 · 시행) — 화면 스위치는 mock_invest.RANK_OPEN


# 구글 이메일의 이용 목적 더하기 — 운영자가 이용제한 · 문의 처리 때 회원의 이메일 주소를 확인한다(운영 현황 회원 화면, 저장 X).
# 이용 목적의 변경 = 9절대로 30일 전 공지. 공고 = MAIL_NOTICE, 시행 = MAIL_DAY. 시행하는 날 MAIL_ON = True 로 바꿔 다시 발행(운영 Worker MEMBER_EMAIL_FROM 과 같은 날).
MAIL_NOTICE, MAIL_DAY, MAIL_ON = "2027년 1월 1일", "2027년 1월 31일", False
MAIL_USE = "로그인 처리, 이용제한 및 문의 처리 시 본인 확인"


FC_DAY = "2026년 12월 30일"   # 전망 시나리오를 연 날(= 공고 · 시행)


def privacy_v2(forecast=True, my=None, move=None, rank=None):
    my, move, rank = MY_ON if my is None else my, MOVE_ON if move is None else move, RANK_ON if rank is None else rank
    """개인정보처리방침 다시 쓴 초안(11-30 밤) — 사용자가 붙여 준 네이버파이낸셜 개인정보 처리방침(2026-08-28 판)의 구성 · 말투를 따름. 발행 전: 목업(mock_privacy-v2.html)만.
    사실(받는 정보 · 보관 · 맡기는 곳 · 브라우저 저장)은 위 privacy(board=True)(= 새 댓글 판, infra/board 코드 대조)에서 그대로 가져오고 말투와 구성만 바꿈 — 동작이 바뀌면 두 곳을 같이 고친다.
    더한 것 = 수집 방법 · 이용 목적 · 수탁업체 표 · 파기 방법 · 법정대리인 · 보호 노력 · 관계 기관 넷 · 고지 기간(7일 / 30일) · 가입 동의(만 14세) · 전망 시나리오 줄(forecast — 전망 기능을 여는 날 켬).
    네이버에만 있는 것(결제 · 금융 · 신용정보 · 위치정보 · 가명정보 · 마케팅 동의 · 휴면 분리 보관)은 우리에게 없어 넣지 않음. 법률 자문을 받은 글이 아님 — 공개 전 검토."""
    sec0 = _sections()

    def sec(title, body, aside=""):
        return sec0(title, body, aside).replace(*PRIV_H2, 1).replace(f"margin:{PRIV_GAP}px 0 11px;", f"margin:{PRIV_GAP - 15}px 0 11px;", 1) \
            .replace("line-height:20px !important;margin:", "line-height:20px !important;padding-left:%dpx !important;margin:" % dk.ALIGN_PX, 1)
    p = _p_priv
    # 번호 모양 = 이용약관과 같게(11-30 사용자): 구획 안 갈래 (1) (2) → ① ②(19px, 칸 17 · 사이 5), 점 목록 → 1. 2.(14px, 칸 13 · 사이 4). 크기 · 칸은 terms() 와 같은 값
    MK = {"circ": f"font-size:19px;line-height:{PRIV_LH}px;", "num": f"font-size:14px;line-height:{PRIV_LH - 1}px;padding-top:1px;"}

    def _row(mark, text, w, gap, kind, mb=6):
        return (f'<div style="display:flex;align-items:flex-start;gap:{gap}px;margin:0 0 {mb}px;">'
                f'<span style="flex:0 0 {w}px;{MK[kind]}">{mark}</span><span style="flex:1;min-width:0;">{text}</span></div>')
    _BOX = f"font-size:{PRIV_PX}px;line-height:{PRIV_LH}px;color:#333;word-break:keep-all;"

    def ul(items):   # 1. 2. 번호 목록(본문 기준선에서)
        return (f'<div style="{_BOX}margin:0 0 16px;padding-left:{dk.ALIGN_PX}px;">'
                + "".join(_row(f"{n}.", t, 18 if len(items) >= 10 else 13, 4, "num") for n, t in enumerate(items, 1)) + "</div>")
    _n = [0]

    def sub(t):   # 갈래 머리 ① ② — 구획마다 처음부터 셈(구획 함수 sec 가 _n 을 0 으로)
        _n[0] += 1
        return (f'<div style="{_BOX}margin:0 0 8px;padding-left:{dk.ALIGN_PX}px;font-weight:700;color:#111;">'
                + _row("①②③④⑤"[_n[0] - 1], t, 17, 5, "circ", 0) + "</div>")
    FC_ITEMS = ("전망 대상 · 방향 · 폭 · 기간 · 자신감 · 선택한 이유 · 근거 글 · 등록 일시 · 판정 결과 · 점수 · 라벨", "전망의 게시 및 적중 여부 판정, 점수 · 라벨 부여")   # infra/board schema-forecast.sql 의 칸과 같게
    rows = [["서비스를 열람만 하는 경우", "수집하는 개인정보 없음", "—"],
            ["회원가입(Google 로그인) 시", "Google 계정의 이메일 주소 · 이름 · 프로필 사진 · 계정 식별번호", ("본인 확인 및 로그인 처리, 이용제한 및 문의 처리 시 본인 확인" if MAIL_ON else "본인 확인 및 로그인 처리") + "(댓글 서버에는 계정 식별번호만 저장)"],
            ["프로필 설정 시", "별명 · 소개 글 · 선택한 프로필 그림", "게시물의 작성자 표시"],
            ["댓글 · 답글 작성 시", "게시물의 내용 · 연결한 종목 · 작성 일시 · 수정 전 내용", "게시물 표시, 반복 게시 방지, 신고 내용 확인"],
            ["좋아요 · 싫어요 · 신고 시", "대상 게시물 · 일시", "1명당 1번 반영, 신고 처리"]]
    if forecast:
        rows.append(["전망 시나리오 등록 시", *FC_ITEMS])
        rows.append(["전망 시나리오에 의견 표시 시", "대상 전망 · 상승 또는 하락이라고 생각한 쪽 · 좋아요 및 싫어요", "1명당 1번 반영, 합계 표시"])
    if move:
        rows.append(["다른 기기로 옮기기 이용 시", "계정 식별번호 · 이용자가 적은 보유 종목(종목 · 수량 · 가격 · 매수 · 매도 기록 · 메모 · 현금) · 관심 종목 · 홈 화면 설정 · 보낸 일시", "이용자가 다른 기기에서 받아 볼 때까지 임시 보관"])
    RANK = ("별명 · 프로필 그림 · 주문 내용(종목 · 매수 및 매도 · 수량 · 환전 금액 · 주문 및 취소 일시) · 체결 기록 · 수익률 · 회차", "모의투자 순위의 계산 및 게시")
    if rank:
        rows.append(["모의투자 순위 참가 시", *RANK])
    rows += [["운영정책 위반 시", "경고 · 이용정지 이력", "이용제한 조치"],
             ["전자우편 문의 시", "발신인의 전자우편 주소 · 문의 내용", "문의 회신 및 요청 처리"]]
    _n[0] = 0
    s1 = (sub("수집하는 개인정보의 항목")
          + p("운영자는 서비스 제공에 필요한 최소한의 개인정보만을 수집하며, 주민등록번호 등 고유식별정보, 휴대전화번호, 결제정보 및 위치정보는 수집하지 않습니다.")
          + _table_scroll(["구분", "수집하는 개인정보 항목", "이용 목적"], rows)
          + _p_sm("Google 계정의 이름 · 프로필 사진은 화면에 표시하지 않으며 댓글 서버에 저장하지 않습니다. " + ("이메일 주소는 로그인 처리와 이용제한 · 문의 처리 시 본인 확인에만 이용되며, 다른 이용자에게는 표시되지 않습니다. " if MAIL_ON else "이메일 주소는 로그인 처리에만 이용되며 화면에 표시되지 않습니다. ")
                  + "별명 · 소개 글 · 프로필 그림 및 게시물의 내용은 <b>누구나 열람할 수 있도록 공개</b>됩니다. "
                  + ("전망 시나리오의 내용과 판정 결과 · 점수 · 라벨도 별명과 함께 공개됩니다. 전망 시나리오에 생각을 표시하거나 " if forecast else "") + "좋아요 · 싫어요 · 신고를 한 회원이 누구인지는 공개하지 않습니다.")
          + sub("개인정보 수집 방법")
          + ul(["회원가입 및 서비스 이용 과정에서 이용자가 개인정보 수집 · 이용에 동의하고 직접 정보를 입력하는 경우 해당 개인정보를 수집합니다.",
                "Google 로그인 시 이용자의 동의에 따라 Google 로부터 계정 정보를 제공받습니다.",
                "이용자가 전자우편으로 문의하는 과정에서 개인정보가 수집될 수 있습니다."]))
    s2 = (p("운영자는 수집한 개인정보를 다음의 목적으로만 이용하며, 목적이 변경되는 경우에는 사전에 이용자의 동의를 받습니다.")
          + ul(["회원가입, 본인 확인, 회원 식별 및 탈퇴 처리 등 회원관리",
                "댓글" + (" · 전망 시나리오" if forecast else "") + " 등 서비스의 제공과 게시물의 작성자 표시",
                "법령 및 이용약관 · 운영정책을 위반하는 회원에 대한 이용제한 조치, 부정 이용 행위의 방지 및 제재",
                "약관 개정 등 고지사항의 전달, 문의 및 민원의 처리, 분쟁 조정을 위한 기록 보존"]))
    _n[0] = 0
    s3 = (sub("개인정보의 제3자 제공")
          + p("운영자는 원칙적으로 이용자의 동의 없이 개인정보를 외부에 제공하거나 판매하지 않습니다. 다만, 법령에 특별한 규정이 있거나 법령상 의무를 준수하기 위하여 불가피한 경우에는 그러하지 아니합니다.")
          + sub("개인정보의 처리 위탁 및 국외 이전")
          + p("운영자는 서비스 제공을 위하여 필요한 업무 중 일부를 아래와 같이 외부 업체에 위탁하고 있으며, 이에 따라 개인정보가 국외로 이전됩니다.")
          + _table_scroll(["수탁업체", "위탁업무 내용 · 이전 항목", "이전 국가"],
                          [["Google LLC", "로그인 처리(Firebase 인증) — 계정 정보", "미국"],
                           ["Cloudflare, Inc.", "댓글 · 회원 정보" + (" · 전망 시나리오와 그 판정 기록" if forecast else "") + (" · 다른 기기로 옮기는 내용" if move else "") + (" · 모의투자 순위 참가 기록" if rank else "") + "의 저장, 문의 전자우편의 전달", "아시아 · 태평양 지역(저장), 미국(전자우편 전달)"],
                           ["Groq, Inc. · NVIDIA Corporation · Google LLC", "AI 답글 생성 — 댓글 내용 · 글 제목(별명 · 이메일 주소 제외)", "미국"],
                           ["Slack Technologies, LLC", "새 댓글 알림 수신 — 댓글 내용 · 별명", "미국"]])
          + _p_sm("개인정보는 이용자가 로그인하거나 게시물을 작성하거나 전자우편을 발송하는 시점에 정보통신망을 통하여 이전되며, 보유 및 이용 기간은 ‘4. 개인정보의 파기’에서 정한 바와 같습니다. "
                  "이용자는 회원가입 또는 게시물 작성을 하지 않음으로써 국외 이전을 거부할 수 있으며, 이 경우에도 서비스의 열람에는 제한이 없습니다."))
    _n[0] = 0
    s4 = (p("이용자의 개인정보는 원칙적으로 수집 및 이용 목적이 달성되면 지체 없이 파기합니다. 다만, 아래의 정보에 대하여는 명시한 기간 동안 보관합니다.")
          + sub("보유 기간")
          + ul(["댓글 · 답글: 작성자가 삭제할 때까지 보관하며, 삭제 시 내용과 수정 전 내용을 함께 파기합니다. 다만, 답글이 달린 게시물은 타인의 답글을 보호하기 위하여 ‘삭제된 글입니다’ 표시만 남습니다."]
               + ["회원 탈퇴 시: 게시물, 별명, 소개 글, 프로필 그림, 좋아요 · 싫어요 · 신고 기록"
                  + (", 전망 시나리오와 그 판정 기록 · 점수 · 라벨" if forecast else "") + ", 경고 · 이용정지 이력 등 회원의 모든 정보를 탈퇴 즉시 파기하며, 탈퇴 후에는 보관하지 않습니다."
                  + (" 다른 회원의 게시물에 표시한 의견은 누가 표시했는지 알 수 없는 합계로만 남습니다." if forecast else ""),
                  *(["다른 기기로 옮기기: 보낸 내용은 이용자가 다른 기기에서 받으면 즉시 파기합니다. 받지 않은 내용은 10일이 지나면 열람할 수 없으며, 1일 이내에 파기합니다. 회원 탈퇴 시에도 함께 파기합니다."] if move else []),
                  *(["모의투자 순위: 이용자가 참가를 끄거나 회원에서 탈퇴하면 주문 내용 · 체결 기록 · 성적을 즉시 파기합니다. 참가를 끈 경우에는 회차와 그해 다시 시작한 횟수만 탈퇴할 때까지 보관합니다."] if rank else []),
                  "문의 전자우편: 회신 및 요청 처리가 완료된 날부터 1년간 보관한 후 파기합니다.",
                  "관련 법령에서 일정 기간 정보의 보관을 규정하는 경우에는 해당 기간 동안 보관하며, 그 정보를 다른 목적으로 이용하지 않습니다."])
          + sub("파기 방법")
          + p("전자적 파일 형태의 개인정보는 복구 및 재생이 되지 않도록 기술적인 방법을 이용하여 삭제합니다. Google 로그인 정보의 삭제를 원하는 경우 ‘8. 개인정보 보호책임자 안내’의 연락처로 요청하면 확인 후 지체 없이 삭제합니다."))
    s5 = ul(["이용자는 언제든지 프로필 설정 화면에서 자신의 별명 · 소개 글 · 프로필 그림을 조회하거나 수정할 수 있습니다.",
             "이용자는 언제든지 서비스 내 회원 탈퇴 화면을 통하여 개인정보의 수집 및 이용 동의를 철회할 수 있으며, 탈퇴 즉시 모든 정보가 파기됩니다.",
             "이용자는 운영자에게 자신의 개인정보에 대한 열람, 정정 · 삭제, 처리정지를 요구할 수 있으며, ‘8. 개인정보 보호책임자 안내’의 연락처로 요청하면 운영자는 지체 없이 조치합니다.",
             "운영자는 만 14세 미만 아동의 회원가입을 받지 않습니다. 만 14세 미만 아동의 개인정보가 수집된 사실을 알게 된 경우 지체 없이 파기하며, 법정대리인은 해당 아동의 개인정보에 대한 열람, 정정 · 삭제를 요구할 수 있습니다."])
    keep = ("홈 화면에서 선택한 시장(미국 · 한국), 로그인 여부 표시, 관심 종목 목록, 검색에서 최근 조회한 종목(10개 이내), "
            "홈 화면에 앱 추가 안내를 닫은 일시(14일간 다시 표시하지 않기 위함)")
    s6 = (p(f"운영자는 이용자의 이용 환경을 유지하기 위하여 {keep}를 이용자의 브라우저 저장소(localStorage)에 저장합니다. "
            "댓글 화면은 작성 중인 내용과 보던 위치를" + (", 전망 시나리오 화면은 방금 등록한 전망을" if forecast else "") + " 해당 탭이 열려 있는 동안에만 저장합니다(sessionStorage).")
          + (p("MY 화면에 적은 보유 종목 · 수량 · 매수 가격 · 매수 및 매도 기록 · 메모 · 현금과 알림을 본 표시는 이용자의 브라우저 저장소에만 저장하며, 운영자는 이를 볼 수 없습니다. MY 화면의 설정에서 한꺼번에 지울 수 있습니다.") if my else "")
          + p(("위 정보는 이용자가 ‘다른 기기로 옮기기’에서 직접 보내는 경우를 제외하고 운영자의 서버로 전송되지 않으며, 이용자는 브라우저의" if move else "위 정보는 운영자의 서버로 전송되지 않으며, 이용자는 브라우저의") + " 사이트 데이터 삭제 기능을 통하여 언제든지 삭제할 수 있습니다.")
          + (p("서비스에는 Google 애드센스 광고가 게재되며, Google 을 포함한 제3자 광고 사업자는 쿠키를 이용하여 이용자의 방문 기록에 기반한 광고를 제공할 수 있습니다. "
               '이용자는 <a href="https://adssettings.google.com" rel="nofollow noopener" target="_blank">Google 광고 설정</a>에서 맞춤 광고를 해제할 수 있습니다.') if ADS_ON else ""))
    s7 = ul(["암호화 통신: 서비스와 이용자 사이의 모든 통신은 암호화 통신(HTTPS)을 통하여 이루어집니다.",
             "수집의 최소화: 서비스 제공에 필요하지 않은 개인정보는 수집하지 않으며, 이메일 주소 등 Google 계정 정보는 댓글 서버에 저장하지 않습니다.",
             "접근의 제한: 개인정보에 접근할 수 있는 사람은 운영자로 한정합니다."])
    s8 = (p(f"운영자는 이용자의 개인정보 관련 문의사항 및 불만 처리 등을 위하여 아래와 같이 개인정보 보호책임자를 지정하고 있습니다.")
          + ul(["개인정보 보호책임자: Newfact 운영자", f"연락처: {mail()}"])
          + p("기타 개인정보 침해에 대한 신고나 상담이 필요한 경우에는 아래 기관에 문의할 수 있습니다.")
          + ul(['개인정보침해신고센터 (<a href="https://privacy.kisa.or.kr" rel="nofollow noopener" target="_blank">privacy.kisa.or.kr</a> / 국번 없이 118)',
                '개인정보분쟁조정위원회 (<a href="https://www.kopico.go.kr" rel="nofollow noopener" target="_blank">kopico.go.kr</a> / 국번 없이 1833-6972)',
                '대검찰청 사이버수사과 (<a href="https://www.spo.go.kr" rel="nofollow noopener" target="_blank">spo.go.kr</a> / 국번 없이 1301)',
                '경찰청 사이버수사국 (<a href="https://ecrm.police.go.kr" rel="nofollow noopener" target="_blank">ecrm.police.go.kr</a> / 국번 없이 182)']))
    s9 = (p("이 개인정보처리방침의 내용 추가, 삭제 및 수정이 있을 경우 시행일 최소 7일 전에 서비스를 통하여 공지합니다. "
            "다만, 수집하는 개인정보의 항목, 이용 목적의 변경 등 이용자 권리의 중대한 변경이 발생할 때에는 최소 30일 전에 공지하며, 필요한 경우 이용자의 동의를 다시 받습니다. "
            "이용자가 동의하고 직접 켤 때에만 개인정보를 수집하는 새 기능은 시행하는 날 공지합니다.")
          + ul(["공고일자: 2026년 12월 26일", "시행일자: 2027년 1월 2일",
                "변경 내용: 6. 에 MY 화면이 이용자의 브라우저에 저장하는 내용을 추가했습니다. 운영자가 수집하는 개인정보 항목은 그대로입니다."])
          + ("" if move else p("2027년 1월 25일부터 다음 내용을 추가로 시행할 예정입니다.")
             + ul(["추가되는 기능: MY 화면의 ‘다른 기기로 옮기기’",
                   "수집 항목: 계정 식별번호 · 이용자가 적은 보유 종목(종목 · 수량 · 가격 · 매수 및 매도 기록 · 메모 · 현금) · 관심 종목 · 홈 화면 설정 · 보낸 일시. 이용자가 동의하고 직접 보낼 때에만 수집합니다.",
                   "이용 목적: 이용자가 다른 기기에서 받아 볼 때까지 임시 보관",
                   "보유 기간: 다른 기기에서 받으면 즉시 파기하며, 받지 않은 내용은 10일이 지나면 열람할 수 없고 1일 이내에 파기합니다.",
                   "처리 위탁: Cloudflare, Inc.(아시아 · 태평양 지역에 저장)"]))
          + (p(f"{MAIL_DAY}부터 Google 계정 이메일 주소의 이용 목적을 다음과 같이 변경합니다.")
             + ul([f"공고일자: {MAIL_NOTICE}",
                   "변경 전: 로그인 처리",
                   f"변경 후: {MAIL_USE}. 운영자가 이용제한 조치를 하거나 문의를 처리할 때 해당 회원의 이메일 주소를 확인합니다.",
                   "수집 항목과 보관은 그대로입니다. 이메일 주소는 댓글 서버에 저장하지 않으며, 다른 이용자에게 표시되지 않습니다."]) if not MAIL_ON else "")
          + (p("2026년 12월 27일부터 새 기능 ‘모의투자 순위 참가’를 시행합니다.")
             + ul([f"수집 항목: {RANK[0]}. 이용자가 직접 참가를 켤 때에만 수집합니다. 별명 · 프로필 그림 · 수익률 · 최대 손실 · 가장 큰 종목의 비중 · 회차는 누구나 볼 수 있도록 공개됩니다.",
                   f"이용 목적: {RANK[1]}",
                   "보유 기간: 참가를 끄거나 탈퇴하면 즉시 파기합니다. 참가를 끈 경우 회차와 그해 다시 시작한 횟수는 탈퇴할 때까지 보관합니다.",
                   "처리 위탁: Cloudflare, Inc.(아시아 · 태평양 지역에 저장)"]) if rank else "")
          + (p(f"{FC_DAY or '여는 날'}부터 새 기능 ‘내가 생각한 전망 시나리오’를 시행합니다.")
             + ul([f"수집 항목: {FC_ITEMS[0]}. 다른 회원의 전망에 표시한 생각 · 좋아요 · 싫어요. 이용자가 직접 등록하거나 표시할 때에만 수집합니다. 전망의 내용과 판정 결과 · 점수 · 라벨은 별명 · 프로필 그림과 함께 누구나 볼 수 있도록 공개됩니다.",
                   f"이용 목적: {FC_ITEMS[1]}",
                   "보유 기간: 등록한 전망은 수정하거나 삭제할 수 없으며, 탈퇴하면 즉시 파기합니다.",
                   "처리 위탁: Cloudflare, Inc.(아시아 · 태평양 지역에 저장)"]) if forecast else ""))
    out = wrap(
        lead('<b style="font-weight:700;">Newfact</b>' + "(이하 “운영자”)는 개인정보 보호법 등 관련 법령을 준수하며, 관련 법령에 따라 개인정보처리방침을 정하여 이용자의 권익 보호에 최선을 다하고 있습니다. "
             "이 개인정보처리방침은 운영자가 제공하는 Newfact 서비스(newfact.app)에 적용됩니다.", PRIV_PX, PRIV_LH)
        + sec("1. 수집하는 개인정보의 항목 및 수집 방법", s1, PRIV_HINT)
        + sec("2. 수집한 개인정보의 이용", s2)
        + sec("3. 개인정보의 제공 및 위탁", s3)
        + sec("4. 개인정보의 파기", s4)
        + sec("5. 이용자 및 법정대리인의 권리와 행사 방법", s5)
        + sec("6. 개인정보 자동 수집 장치의 설치 · 운영 및 거부에 관한 사항", s6)
        + sec("7. 개인정보 보호를 위한 노력", s7)
        + sec("8. 개인정보 보호책임자 안내", s8)
        + sec("9. 고지의 의무", s9)
        + PRIV_CSS + NO_TOP_LINE
    )
    # 본문 행간 29 → 28(12-01 사용자 `1 ~ 2px 좁게` — 16px 글자와 홀짝이 맞는 28). 이 초안만: 발행본 privacy() · 이용약관은 29 그대로
    #   호 번호 칸(14px)은 28 + 위 1 → 27 + 위 1, 점 줄 행간 28(PRIV_DOT_LH)은 이 초안에 없음(번호 목록으로 바뀜)
    out = out.replace(f"line-height:{PRIV_LH - 1}px;padding-top:1px;", f"line-height:{PRIV_LH - 2}px;padding-top:1px;")
    return out.replace(f"line-height:{PRIV_LH}px;", f"line-height:{PRIV_LH - 1}px;")


# ── 문의 ─────────────────────────────────────────────────────────────
def contact():
    sec0 = _sections()   # 구획 모양 = 개인정보처리방침과 같게(구분선 없음 · 3px 점 · 구획 사이 +20 · 제목 16/20, 11-30 밤)

    def sec(title, body):
        return sec0(title, body).replace(*PRIV_H2, 1).replace(
            "line-height:20px !important;margin:", "line-height:20px !important;padding-left:%dpx !important;margin:" % dk.ALIGN_PX, 1)   # 제목 = 본문 세로 기준선(11-30 밤)
    p = _p_priv   # 본문 16/29 = 개인정보처리방침과 같게(11-30 밤)
    ul = _ul2   # 글머리표 = 개인정보처리방침과 같은 모양(10 들임 · 점 · 글자 7 · 줄 사이 8 · 16/28, 11-30 밤)
    return wrap(
        #: 이메일은 누구나(비회원 포함) 보낼 수 있는 세 주제만 — 개인정보 · 권리 · 오류 정정.
        # 일반 의견 · 제안은 댓글, 개별 투자 상담은 회원이어도 받지 않음(유사투자자문 위험).
        lead('<b style="font-weight:700;">Newfact</b>' + "는 개인정보 요청 · 권리 침해 · 내용 오류를 이메일로 받습니다. 회원이 아니어도 보낼 수 있습니다.", PRIV_PX, PRIV_LH)
        + sec("이메일", p(mail(icon=True)) + p("보통 영업일 기준 3일 안에 답장합니다."))
        + sec("이메일로 받는 것", ul([
            "<b>개인정보</b> — 내 댓글 · 로그인 정보를 보거나 지워 달라는 요청 (<a href=\"/p/privacy.html\">개인정보처리방침</a>)",
            "<b>저작권 · 상표 · 권리 침해</b> — 권리자의 요청은 확인 뒤 바로 반영합니다.",
            "<b>사실 오류 · 정정 요청</b> — 페이지 주소와 틀린 부분을 함께 적어 주시면 빨리 고칠 수 있습니다.",
        ]))
        + sec("의견 · 제안은 댓글로", p(
            "보고 싶은 데이터, 불편한 화면, 글 내용에 대한 질문은 각 글 아래 댓글로 남겨 주세요. 다른 독자와 함께 보고 답합니다."))
        + NO_TOP_LINE   # 글 끝 버튼 줄 아래 구분선 없음(개인정보처리방침과 같게)
    )


# ── 토론 운영 원칙(2026-11-29 확정) ──────────────────────────────────────
# 글 = comments/board_rules.py 한 곳(목업과 같이 씀). 모양 = 확정 목업 `토론 운영 원칙 페이지`(comments/mock_comments_rules.html) 값 그대로 —
# 테마에 목업 CSS(.cv-rules · .rl-h)가 없으므로 글 안 style 로. 제목 = 테마 h2(폰 20/26) · 위 28 아래 8 · 점 줄 16/26 · 점 3px · 목록 왼쪽 5 + 7 ·
# 회색 안내 13/19 왼쪽 12(점 세로선) · 신고처 링크 보라 · TOP 줄 아래 구분선 없음.
def board_rules():
    sys.path.insert(0, os.path.join(HERE, "..", "comments"))
    from board_rules import RULES, RULES_TEL  # noqa: E402
    esc = html.escape
    H2 = "margin:28px 0 8px !important;padding:0 !important;border:0 !important;font-weight:700;color:#111;"   # 글자 = 테마 .post-body h2(폰 20/26) — 확정 목업도 테마 값으로 보였음
    UL_ = "margin:0;padding:0 0 0 5px;list-style:none;"
    LI = "display:flex;align-items:flex-start;gap:7px;margin:0 0 11px;padding-left:7px;font-size:16px;line-height:26px;color:#333;list-style:none;"
    DOT = '<span style="flex:none;width:3px;height:3px;margin-top:11px;border-radius:50%;background:#111;"></span>'
    SUB = "margin:4px 0 0 12px;font-size:13px;line-height:19px;color:#6B7280;"
    li = lambda t: f'<li style="{LI}">{DOT}<span style="flex:1;min-width:0;">{t}</span></li>'
    out = ""
    for h, items, sub in RULES:
        out += (f'<h2 style="{H2}">{esc(h)}</h2><ul style="{UL_}">'
                + "".join(li(esc(t).replace("{mail}", mail())) for t in items) + "</ul>"
                + (f'<p style="{SUB}">{esc(sub)}</p>' if sub else ""))
    tel = "".join(li(f'<a href="{u}" target="_blank" rel="noopener" style="color:#7C3AED;text-decoration:none;margin-right:7px;">{esc(n)}</a>&nbsp;{esc(t)}') for n, u, t in RULES_TEL)
    out += f'<h2 style="{H2}">불공정 거래가 의심될 때</h2><ul style="{UL_}">{tel}</ul>'
    return ('<div data-design="2" style="font-family:var(--report-font);">' + out
            + '<style>.post-shell .post-nav,.post-shell.ends-text .post-nav{border-bottom:0 !important;}</style></div>')


# ── Newfact 캐릭터 소개(2026-11-27 확정 · 문장 11-29) ──────────────────────
# 글 = comments/char_intro.py 한 곳(목업과 같이 씀). 모양 = 확정 목업 `Newfact 캐릭터 소개`(comments/mock_comments_characters.html) 값 그대로 —
# 테마에 목업 CSS(.cv-ch · .cv-prof)가 없으므로 글 안 style 로. 맨 위 문단 16/26 → 캐릭터 사이 30 · 그림 56 · 이름 19/28 + 왕관 18 ·
# 소개 16/26 왼쪽 68(그림 56 + 사이 12) → 구분선 · 회색 문장. 댓글의 이름 · 그림 · 왕관이 #이름 으로 온다(그 자리 옅은 노랑 면 · 고정 제목 줄만큼 띄움).
def characters():
    sys.path.insert(0, os.path.join(HERE, "..", "comments"))
    from char_intro import CHAR_DESC, CHAR_END, CHAR_ORDER, CHAR_TOP, CROWN_BIG, CROWN_IN  # noqa: E402
    esc = html.escape
    P = "font-size:16px;line-height:26px;color:#333;"
    secs = "".join(
        f'<section class="nf-ch" id="{esc(name)}"><div style="display:flex;align-items:center;gap:12px;">'
        f'<span style="flex:none;display:block;width:56px;height:56px;border-radius:50%;overflow:hidden;">'
        f'<img src="https://img.newfact.app/board/avatars/{ava}.webp" alt="" width="56" height="56" style="display:block;width:100%;height:100%;transform:scale(1.06);"></span>'
        f'<b style="display:inline-flex;align-items:center;gap:4px;font-size:19px;line-height:28px;color:#111;">{esc(name)}{CROWN_BIG}</b></div>'
        f'<p style="margin:-3px 0 0 68px;{P}">{esc(CHAR_DESC[name])}</p></section>'
        for name, ava in CHAR_ORDER)
    # data-nf-board-off = 사이트 안내라 댓글 칸 · 글 끝 `댓글` 버튼을 끈다
    return ('<span data-nf-board-off="1" hidden></span><div data-design="2" style="font-family:var(--report-font);">'
            f'<p style="margin:0 0 6px;{P}">{esc(CHAR_TOP[0])}{CROWN_IN}{esc(CHAR_TOP[1])}</p>'
            + secs
            + '<div style="margin:30px 0 0;padding:14px 0 0;border-top:1px solid #E2E8F0;">' + dk.excl_note(CHAR_END, margin="0").replace("word-break:keep-all;", "") + '</div>'
            + '<style>.nf-ch{margin:30px 0 0;scroll-margin-top:70px;}.nf-ch:target{background:#FFFBEA;margin:30px -14px 0;padding:12px 14px;border-radius:12px;}'
              '.post-shell .post-nav,.post-shell.ends-text .post-nav{border-bottom:0 !important;}</style></div>')


TERMS_CIRC = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫"


def terms():
    """이용약관 초안(11-30 넷째 판 = 약관 꼴) — 글 = terms_text.TERMS. 글자 크기는 개인정보처리방침과 같게(조 제목 16/20 · 본문 16/29 · 구획 사이 33).
    조 → 항(① ②, 번호 칸 + 글 칸 — 둘째 줄이 번호 아래로 들어가지 않음) → 호(1. 2., 한 단 들여). 항이 하나뿐인 조는 번호 없는 문단.
    발행 전: PAGES 에 넣지 않고 목업(mock_terms.html)만."""
    from terms_text import TERMS, TERMS_EFFECTIVE  # noqa: E402
    sec0 = _sections()

    def sec(title, body):   # privacy() 의 sec 과 같은 고침
        return sec0(title, body).replace(*PRIV_H2, 1).replace(f"margin:{PRIV_GAP}px 0 11px;", f"margin:{PRIV_GAP - 15}px 0 11px;", 1) \
            .replace("line-height:20px !important;margin:", "line-height:20px !important;padding-left:%dpx !important;margin:" % dk.ALIGN_PX, 1)
    fill = lambda t: (html.escape(t, quote=False).replace("{mail}", mail()).replace("{rules}", '<a href="/p/board-rules.html">토론 운영 원칙</a>')
                      .replace("{privacy}", '<a href="/p/privacy.html">개인정보처리방침</a>'))
    BASE = f"font-size:{PRIV_PX}px;line-height:{PRIV_LH}px;color:#333;"

    # 번호 ~ 글 사이(11-30 사용자 −5): 항 칸 21 → 17 · 사이 6 → 5(보이는 10.6 → 5.6) · 호 칸 18 → 13(10번 넘는 목록만 18 — `10.` 이 넘치지 않게) · 사이 4
    # 번호 글자(11-30 사용자): 항 ① = 본문 16 의 120% → 19 · 호 1. = 90% → 14. 번호 칸 높이는 본문 줄 높이(29)와 같게 두고 그 안에서 세로 가운데
    #   — 행간 − 글자 짝수: 19/29(10) · 14 는 28 칸 + 위 1(= 29)
    MARK = {"circ": f"font-size:19px;line-height:{PRIV_LH}px;", "num": f"font-size:14px;line-height:{PRIV_LH - 1}px;padding-top:1px;"}

    def row(mark, text, w, gap=6, kind="circ"):   # 번호 칸 w · 글 칸
        return (f'<div style="display:flex;align-items:flex-start;gap:{gap}px;margin:0 0 6px;">'
                f'<span style="flex:0 0 {w}px;{MARK[kind]}">{mark}</span><span style="flex:1;min-width:0;">{text}</span></div>')

    def article(items):
        one = len(items) == 1
        out = ""
        for k, it in enumerate(items):
            text, hos = (it, []) if isinstance(it, str) else it
            out += f'<p style="margin:0 0 6px;">{fill(text)}</p>' if one else row(TERMS_CIRC[k], fill(text), 17, 5)
            if hos:
                out += (f'<div style="margin:0 0 6px;padding-left:{0 if one else 24}px;">'
                        + "".join(row(f"{n}.", fill(h), 18 if len(hos) >= 10 else 13, 4, "num") for n, h in enumerate(hos, 1)) + "</div>")
        return f'<div style="{BASE}margin:0 0 16px;padding-left:{dk.ALIGN_PX}px;">{out}</div>'
    when = TERMS_EFFECTIVE or "발행하는 날"
    out = wrap(
        "".join(sec(f"제{k}조 ({h})", article(items)).replace("margin:%dpx 0 11px;" % (PRIV_GAP - 15), "margin:0 0 11px;", 1) if k == 1 else sec(f"제{k}조 ({h})", article(items))
                for k, (h, items) in enumerate(TERMS, 1))
        + sec("부칙", f'<div style="{BASE}margin:0 0 16px;padding-left:{dk.ALIGN_PX}px;">이 약관은 {html.escape(when)}부터 적용됩니다.</div>')
        + NO_TOP_LINE)
    # 본문 행간 29 → 28(12-01 사용자 — 개인정보처리방침 초안과 같게, 16px 글자와 홀짝 맞음). 호 번호 칸 14px = 28 + 위 1 → 27 + 위 1
    out = out.replace(f"line-height:{PRIV_LH - 1}px;padding-top:1px;", f"line-height:{PRIV_LH - 2}px;padding-top:1px;")
    # data-nf-board-off = 이용약관은 사이트 안내라 댓글 칸 · 글 끝 `댓글` 버튼을 끈다(테마 푸터 앞 스크립트가 읽음 — 테마 QUIET 목록에 빠져 있던 것)
    return '<span data-nf-board-off="1" hidden></span>' + out.replace(f"line-height:{PRIV_LH}px;", f"line-height:{PRIV_LH - 1}px;")


def comment_page():
    """댓글 보기 · 글 화면(/p/comment.html?k=자리[&c=글]) — 본문은 빈 자리 하나, 그리는 것은 board.js(board.newfact.app/ui).
    자리 없이 열리면(검색 등) board.js 가 홈으로 보낸다. 주소마다 내용이 달라 검색 노출은 테마가 막는다(noindex)."""
    return '<div id="nf-board-page" data-nf-board="page"></div>'


def board_page():
    """토론방(/p/board.html) — 여러 자리(한국 · 미국 증시 · 종목 · 핫이슈 · 증시 전망 · 뉴스)의 댓글을 방(탭)별로 한 화면에. 본문은 빈 자리 하나, 그리는 것은 board.js(v1/feed/{방}.json)."""
    return '<div data-nf-board="feed"></div>'


BOARD_ON = True    # 11-29 밤 만듦 — 테마가 검색 제외(noindex) · 새 댓글은 ?board=1 로 켠 기기만(모두에게 여는 날 = 테마 BOARD_ALL)
PAGES = [("about", "Newfact 소개", about), ("privacy", "개인정보처리방침", privacy_v2),   # 12-01 새 댓글 여는 날 = 다시 쓴 판
         ("contact", "문의", contact),
         ("board-rules", "토론 운영 원칙", board_rules), ("terms", "이용약관", terms)]   # 이용약관 /p/terms.html = 12-01 발행   # 주소 /p/board-rules.html
if BOARD_ON:
    PAGES.append(("comment", "댓글", comment_page))   # 주소 /p/comment.html
    PAGES.append(("board", "토론방", board_page))   # 주소 /p/board.html (12-23)
    # 옛 `Newfact 캐릭터`(/p/characters.html) = 12-28 내림(블로그 초안) — 지금은 Newfact 가상 투자자(/p/investors.html)


SHARE = {"about": "about", "board": "list_board"}   # 공유 썸네일(share_img) — 나머지 안내 페이지는 공통 로고


def publish(dry=False, only=None):
    """고정 페이지 게시 — 주식 공부 목록(course/render_list.publish)과 같은 게시기(429 백오프 · 해시가 같으면 건너뜀)."""
    if not CONTACT_EMAIL:
        print("[사이트 페이지] 문의 이메일이 비어 있어 발행하지 않습니다 (CONTACT_EMAIL)")
        return False
    root = os.path.dirname(os.path.dirname(HERE))
    sys.path[:0] = [os.path.join(root, "experiments", "stock-radar"), os.path.join(root, "experiments", "daily-report"),
                    os.path.join(root, "experiments", "course")]
    import publish_course as PC
    import publish_pages as PP
    import universe as U
    PC._env()
    os.makedirs(OUT, exist_ok=True)
    tg = []
    for key, title, fn in PAGES:
        body = os.path.join(OUT, f"{key}_page.html")
        text = fn()
        if key in SHARE:
            import share_img
            text = share_img.with_share(text, SHARE[key])
        open(body, "w", encoding="utf-8").write(text)
        tg.append((key, title, key, f"{U.BLOG}/p/{key}.html", body))
    PP.targets = lambda only=None: [t for t in tg if not only or t[0] in only]
    PP.HASHES = os.path.join(OUT, "page_hashes.json")
    PP.PAGES_LIVE = os.path.join(OUT, "pages_live.json")
    PP._body = lambda path: open(path, encoding="utf-8").read()
    return PP.publish(only=only, dry=dry)


def main():
    if "--publish" in sys.argv or "--dry" in sys.argv:
        only = {k for k, _, _ in PAGES if k in sys.argv[1:]} or None   # 예: --publish privacy (이름을 안 주면 전부)
        sys.exit(0 if publish(dry="--dry" in sys.argv, only=only) else 1)
    os.makedirs(OUT, exist_ok=True)
    import re
    svg = re.search(r"<svg class='logo-full'.*?</svg>", open(os.path.join(HERE, "..", "..", "index.html"), encoding="utf-8").read(), re.S)
    tpl = f"<template data-nf-logo>{svg.group(0)}</template>" if svg else ""   # 목업엔 머리 줄 로고가 없어 본문 틀로(뉴스 글 목업과 같음)
    if not PRIVACY_BOARD:   # 새 댓글 판 방침 — 여는 날 전 확인용
        print(f"[개인정보처리방침 새 댓글 판] → {dk.write_mock(privacy(board=True), os.path.join(OUT, 'mock_privacy-board.html'), '개인정보처리방침')}")
    print(f"[개인정보처리방침 다시 쓴 초안] → {dk.write_mock(privacy_v2(), os.path.join(OUT, 'mock_privacy-v2.html'), '개인정보처리방침')}")   # 발행 전 — 확인용
    print(f"[이용약관 초안] → {dk.write_mock(terms(), os.path.join(OUT, 'mock_terms.html'), '이용약관')}")   # 발행 전 — 확인용
    for key, title, fn in PAGES:
        path = dk.write_mock((fn().replace(ABOUT_IMG + "/", "about/") if key == "about" else fn()) + (tpl if key == "about" else ""), os.path.join(OUT, f"mock_{key}.html"), title)
        print(f"[{title}] → {path}")
    for f in os.listdir(OUT):
        if f.startswith("mock_") and f.endswith(".html"):
            mask_mock(os.path.join(OUT, f))


def mask_mock(path):
    """목업은 공개 저장소에 올라가므로 이메일 · API 키를 가린다(커밋 검사 제11조) — 발행 본문(*_page.html)은 실제 값 그대로.
    이메일은 @ 를 전각 ＠ 로 바꿔 화면은 거의 같게, 테마의 Firebase 키는 자리표시로(목업 서버가 보낼 때 실제 값으로 끼움)."""
    import re
    s = open(path, encoding="utf-8").read()
    t = re.sub(r"AIza[0-9A-Za-z_\-]{35}", "__NF_FIREBASE_KEY__", s)   # 목업 서버가 보낼 때 실제 값으로 끼운다
    t = re.sub(r"([A-Za-z0-9._%+\-]+)@([A-Za-z0-9.\-]+\.[A-Za-z]{2,})", r"\1＠\2", t)
    if t != s:
        open(path, "w", encoding="utf-8").write(t)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
