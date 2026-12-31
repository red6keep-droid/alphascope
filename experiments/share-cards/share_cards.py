"""공유 썸네일 카드(1200×600 JPG) — 큰 그림이 없는 페이지용. AI 0.

    python experiments/share-cards/share_cards.py   # output/cards/*.jpg + 목업 output/mock_share_cards.html

- 공용(COMMON) = 종류마다 한 장, 글자는 페이지 이름만(날짜 없음). 글마다(ARTICLES) = 글 제목 + 캐릭터 · 회사 로고.
- 그림 = 이미 있는 캐릭터(course/chars) · 소품 아이콘(course/icons) · 회사 로고(발행된 것). 크롬으로 그려 한 장씩 자른다.
- 개별(crops) = 가상 투자자 30명 · 투자법 30가지 · 입문 강좌 12편은 그 화면의 장면 그림을 1200×600 JPG 로 자른 것(글자 없음).
- 발행 주소 = BASE + 파일 이름(img_store.py 가 output/cards 를 올림). 쓰는 곳 = publish_investors_page · publish_methods_page · publish_course.
"""
import base64
import concurrent.futures as cf
import html
import io
import os
import shutil
import subprocess
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
OUT = os.path.join(HERE, "output")
CHROME = shutil.which("google-chrome") or shutil.which("chromium") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
BASE = "https://img.newfact.app/board/share/"
LOGOS = "https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/images/logos/"
WARM, COOL, SUN, MINT, LILAC, GRAY = "#FFE9DC", "#DDF1FF", "#FFF1C9", "#DDF3E8", "#EAE6FB", "#E9EDF2"

# (파일 이름, 묶음, 제목 줄들, 캐릭터, 바탕색, 소품/로고)
COMMON = [
    ("remarks", "매일 나가는 글", ["주요 인물 발언"], "c_mid_music", LILAC, None),
    ("briefing", "매일 나가는 글", ["Newfact 브리핑"], "c_up_news", SUN, None),
    ("report_us", "매일 나가는 글", ["미국 증시", "리포트"], "c_up_say_bars", WARM, None),
    ("report_kr", "매일 나가는 글", ["한국 증시", "리포트"], "c_down_say_bars", COOL, None),
    ("theme_insider", "테마 · 시가총액", ["임원 기관", "매매 동향"], "c_mid_note", MINT, None),
    ("theme_fed", "테마 · 시가총액", ["연준 금리", "인하 기대"], "c_mid_balance", GRAY, None),
    ("theme_ai", "테마 · 시가총액", ["AI 투자", "자금 방향"], "column_robot", COOL, None),
    ("cap_kr", "테마 · 시가총액", ["한국 시가총액", "상위 10개 종목"], "c_down_thumb", COOL, None),
    ("cap_us", "테마 · 시가총액", ["미국 시가총액", "상위 10개 종목"], "c_up_lookup", WARM, None),
    ("list_column", "목록 화면", ["Newfact", "칼럼"], "c_pair_study", SUN, None),
    ("list_forecast", "목록 화면", ["증시 전망"], "c_pair_wonder", LILAC, None),
    ("list_stock", "목록 화면", ["종목 주가"], "c_up_laptop", WARM, None),
    ("list_stocks", "목록 화면", ["종목 모아보기"], "c_down_say_clip", COOL, None),
    ("list_board", "목록 화면", ["토론방"], "c_pair_cheer", MINT, None),
    ("list_market", "목록 화면", ["증시 시황"], "c_mid_explain", GRAY, None),
    ("list_news", "목록 화면", ["Newfact 뉴스"], "column_mid_talk", MINT, None),
]
UPS, DOWNS = ("c_up_surprised", "c_up_lookup", "c_up_ponder", "c_up_say_finger"), ("c_down_say_look", "c_down_say_scope", "c_down_thumb")
def cut_of(slug, up):
    """급등 전망의 상승이 = 넷 중, 급락 전망의 하락이 = 셋 중 무작위. 글 이름으로 뽑아 같은 글은 다시 그려도 같은 그림."""
    cuts = UPS if up else DOWNS
    return cuts[zlib.crc32(slug.encode()) // (5 if up else 1) % len(cuts)]   # 5 = 지금 있는 급등 글 여덟 편에 네 컷이 다 나오는 값
def _fc(n, name, up, logo=None, icon=None):
    q = "조정 올까 더 오를까?" if up else "반등할까 더 빠질까?"
    return (n, "증시 전망", [f"{name} {'급등' if up else '급락'},", q], cut_of(n, up), WARM if up else COOL, ("logo", logo) if logo else ("icon", icon))
ARTICLES = [
    ("santa-rally-2026", "칼럼", ["올 연말 산타 랠리,", "정말 올까?"], "column_santa_hat", WARM, None),
    ("quantum-computer-bitcoin-2026", "칼럼", ["양자 컴퓨터 공포,", "비트코인 급락은", "계속될까?"], "column_quantum_coin", COOL, None),
    ("tesla-spacex-merger-2026", "칼럼", ["테슬라 · 스페이스X", "합병, 테슬라 주주에게", "득이 될까?"], "column_merger_gift", SUN, None),
    ("tesla-spacex-merger-stock-market-2026", "칼럼", ["테슬라 · 스페이스X", "합병, 주식시장에서는", "무엇이 달라질까?"], "column_merger_look", LILAC, None),
    ("tesla-spacex-merger-off-2026", "칼럼", ["테슬라 · 스페이스X", "합병 무산, 득을 본 쪽은", "누구일까?"], "column_merger_keep", MINT, None),
    ("kospi-drop-cosmetics-ramen-2026", "칼럼", ["KOSPI가 44%", "하락하는 동안,", "화장품과 라면은", "왜 상승했을까?"], "column_down_talk", COOL, None),
    ("issue-nvidia-ceo", "이슈", ["젠슨 황 복귀,", "엔비디아는 수습되나?"], "c_mid_think", GRAY, ("logo", "NVDA")),
    ("issue-export", "이슈", ["반도체 수출 통제,", "넓어지나?"], "c_down_stop", GRAY, ("icon", "col_chip")),
    ("issue-tariff", "이슈", ["관세, 다시 오르나?"], "column_tariff", GRAY, None),
    ("issue-iran", "이슈", ["이란 전쟁,", "끝나면 시장은?"], "column_peace_oil", GRAY, None),
    _fc("forecast-2026-020", "삼성생명", True, "KR_032830"), _fc("forecast-2026-019", "하나금융지주", False, "KR_086790"), _fc("forecast-2026-018", "마이크론", True, "MU"),
    _fc("forecast-2026-017", "테슬라", False, "TSLA"), _fc("forecast-2026-016", "현대로템", False, "KR_064350"), _fc("forecast-2026-015", "두산에너빌리티", True, "KR_034020"),
    _fc("forecast-2026-014", "에너지 업종", False, icon="col_oil_drum"), _fc("forecast-2026-013", "기술 업종", True, icon="col_server"), _fc("forecast-2026-012", "반도체", True, icon="col_chip"),
    _fc("forecast-2026-011", "브로드컴", False, "AVGO"), _fc("forecast-2026-010", "엔비디아", True, "NVDA"), _fc("forecast-2026-009", "S&P 500", False, icon="col_slide_down"),
    _fc("forecast-2026-008", "한국전력", False, "KR_015760"), _fc("forecast-2026-007", "브로드컴", True, "AVGO"), _fc("forecast-2026-006", "마이크로소프트", False, "MSFT"),
    _fc("forecast-2026-005", "기아", False, "KR_000270"), _fc("forecast-2026-004", "AMD", True, "AMD"), _fc("forecast-2026-003", "엔비디아", False, "NVDA"),
    _fc("forecast-2", "반도체", False, icon="col_chip"),
    ("forecast-nvda-2026q3", "증시 전망", ["엔비디아 실적 뒤", "반도체는?"], "c_mid_think", GRAY, ("logo", "NVDA")),
]
STUDY = [   # 착각 편 = 장면 그림이 없어 제목 카드
    ("study_myths_00", "강좌 · 착각", ["주식 초보들이", "경험하는", "일반적인 착각"], "c_mid_think", LILAC, None),
    ("study_myths_01", "강좌 · 착각", ["실적이 좋다는데", "왜 주가는 하락할까?"], "c_up_surprised", LILAC, None),
    ("study_myths_02", "강좌 · 착각", ["고점에 물리면", "얼마나 오래 가나?"], "c_up_cry", LILAC, None),
    ("study_myths_03", "강좌 · 착각", ["크게 하락한 날", "매도하면, 언제", "특히 비쌌나?"], "c_up_rush", LILAC, None),
    ("study_myths_04", "강좌 · 착각", ["매도한 가격에", "다시 매수하려다 더", "비싸게 매수하는 이유"], "c_up_regret", LILAC, None),
    ("study_myths_05", "강좌 · 착각", ["분할 매수, 하단을", "기다리면 더 싸게", "모일까?"], "c_up_wait", LILAC, None),
    ("study_myths_06", "강좌 · 착각", ["과열이면", "하락한다고요?"], "c_mid_measure", LILAC, None),
    ("study_myths_07", "강좌 · 착각", ["볼린저 하단에서", "매수했는데 왜", "더 하락할까?"], "c_up_buy", LILAC, None),
    ("study_myths_08", "강좌 · 착각", ["골든크로스는", "2010년대엔 틀리고", "2020년대엔 맞았다?"], "c_up_wonder", LILAC, None),
    ("study_myths_09", "강좌 · 착각", ["동전 던지기에도", "파동은 생긴다"], "c_down_coin", LILAC, None),
    ("study_myths_10", "강좌 · 착각", ["마치며 — 지표는", "방향이 아니라", "크기를 잰다"], "c_down_calendar", LILAC, None),
    ("study_myths_basis", "강좌 · 착각", ["이 연재는", "이렇게 확인합니다"], "c_mid_explain", LILAC, None),
]
SCENES = ["숲-전경", "곳간-빌리기", "장터-게시판", "값-판", "창구-품삯", "장터-가게들", "바다-건너", "장부-공개", "곳간", "저울-가게값", "값-기록벽", "소식-네갈래"]   # 입문 1~12편의 첫 장면


def study_share(name):
    """강좌 초안 파일 이름(입문-01-….md · 착각-기준.md) → 그 편 공유 그림 주소."""
    kind, n = name.removesuffix(".md").split("-")[:2]
    return f"{BASE}share_study_{'basics' if kind == '입문' else 'myths'}_{'basis' if n == '기준' else n}.jpg"


def tag_sections(h, kind, titles):
    """목록 페이지의 한 사람 · 한 투자법 구역(.pc-one)에 공유 그림 · 제목을 단다 — 테마 공유 버튼이 켜진 구역 것을 쓴다. titles = {data-pc: 제목}."""
    import re
    def one(m):
        pic = re.search(r"/(char-\d+)\.webp", h[m.end():m.end() + 400]).group(1)
        return f'{m.group(0)[:-1]} data-share-src="{BASE}share_{kind}_{pic}.jpg" data-share-title="{html.escape(titles[html.unescape(m.group(1))])}">'
    h2, n = re.subn(r'<section class="pc-one" data-pc="([^"]+)">', one, h)
    if n != len(titles):
        raise SystemExit(f"[공유 카드] {kind} 구역 {n}개 — {len(titles)}개여야 함")
    return h2


PAGES = [("page_my", "보유 종목", "my-stocks", "my_hero_farm"), ("page_invest", "모의투자", "mock-invest", "mi_start_full"), ("page_scenario", "내 전망", "my-stocks", "my_fc_hero_3")]   # 첫 화면 맨 위 그림을 그대로 쓰는 고정 페이지


def crop_one(n, src):
    """장면 그림 한 장 → share_<n>.jpg(1200×600)."""
    from PIL import Image
    im = Image.open(src).convert("RGB")
    h = im.width // 2
    top = 0 if n.startswith("investor") else (im.height - h) // (2 if n.startswith("page_") else 3)   # 사람 그림 = 머리가 잘리지 않게 아래만 자름
    im.crop((0, top, im.width, top + h)).resize((1200, 600), Image.LANCZOS).save(os.path.join(OUT, "cards", f"share_{n}.jpg"), quality=86)


def page_crops():
    """첫 화면 그림 → (파일 이름, 묶음, 이름, 원본)."""
    return [(n, "첫 화면", t, os.path.join(EXP, d, "output", "img", f + ".webp")) for n, t, d, f in PAGES]


def crops():
    """개별 화면의 장면 그림 → 1200×600 JPG. [(파일 이름, 묶음, 이름)]"""
    import json
    d = lambda f: json.load(open(os.path.join(EXP, "comments", f), encoding="utf-8"))   # noqa: E731
    out = [(f"study_basics_{i:02d}", "강좌 · 입문", f"입문 {i}편", os.path.join(EXP, "course", "chars", f"scene_{s}.webp")) for i, s in enumerate(SCENES, 1)]
    out.append(("about", "소개", "Newfact 소개", os.path.join(EXP, "site-pages", "output", "about", "about_hero_v2.webp")))
    for kind, group, folder, rows in (("investor", "가상 투자자", "personas", d("personas.json")["people"]), ("method", "투자법", "methods", d("methods.json")["methods"])):
        out += [(f"{kind}_{r['id']}", group, r["name"], os.path.join(EXP, "comments", "output", folder, r["id"] + ".webp")) for r in rows]
    out += page_crops()
    for n, _, _, src in out:
        crop_one(n, src)
    return [(a, b, [c]) for a, b, c, _ in out]


CSS = """@import url(https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.css);
*{margin:0;box-sizing:border-box}body{width:1200px;font-family:Pretendard,'Apple SD Gothic Neo',sans-serif;color:#111}
.c{position:relative;width:1200px;height:600px;overflow:hidden}
.t{position:absolute;left:72px;top:0;height:600px;padding-bottom:64px;display:flex;flex-direction:column;justify-content:center;font-weight:800;letter-spacing:-.02em;white-space:nowrap;line-height:1.26}
.l{position:absolute;left:72px;bottom:52px;height:38px}.h{position:absolute;object-fit:contain;object-position:center}
.g{position:absolute;border-radius:50%;background:#fff;display:flex;align-items:center;justify-content:center;overflow:hidden;box-shadow:0 0 0 10px #fff}"""


def uri(path, mime):
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


def card(c):
    _, group, lines, char, bg, extra = c
    long = max(sum(1 if ord(x) > 255 else .56 for x in s) for s in lines)
    size = int(min(116 if len(lines) < 4 else 80, (600 if extra else 640) / (long * .9)))
    t = "".join(f"<div>{html.escape(s)}</div>" for s in lines)
    h = uri(os.path.join(EXP, "course", "chars", char + ".webp"), "image/webp")
    pair = char.startswith("c_pair")
    box = "right:40px;top:90px;width:470px;height:430px" if pair else "right:64px;top:76px;width:410px;height:448px"
    x = ""
    if extra:   # 로고 · 소품 = 캐릭터 왼쪽 아래에 겹친 흰 원. 크기 비중 = 캐릭터 6 : 로고 4 (높이 360 : 240, 흰 테두리 포함)
        box = "right:36px;top:64px;width:360px;height:360px"
        src = LOGOS + extra[1] + ".svg" if extra[0] == "logo" else uri(os.path.join(EXP, "course", "icons", extra[1] + ".webp"), "image/webp")
        fit = "width:100%;height:100%;object-fit:cover" if extra[0] == "logo" else "width:76%;height:76%;object-fit:contain"
        at = "right:282px;top:314px;width:220px;height:220px"
        if group == "증시 전망":   # 15% 작게(306 : 187) · 로고를 캐릭터 쪽으로 더 겹침
            box, at = "right:72px;top:108px;width:306px;height:306px", "right:248px;top:296px;width:187px;height:187px;box-shadow:0 0 0 9px #fff"
        x = f'<div class="g" style="{at}"><img src="{src}" style="{fit}"></div>'
    return (f'<div class="c" style="background:{bg}"><div class="t" style="font-size:{size}px">{t}</div><img class="l" src="{uri(os.path.join(EXP, "..", "pwa", "logo_newfact.svg"), "image/svg+xml")}">'
            f'<img class="h" src="{h}" style="{box}">{x}</div>')


ICONS = [("반도체", "col_chip"), ("에너지", "col_oil_drum"), ("기술", "col_server"), ("금융", "col_bank"), ("헬스케어", "col_pill"), ("유틸리티", "col_bulb_power")]   # 업종 전망 = 로고 대신
CUT = {"up": "column_up_talk", "down": "column_down_talk", "mid": "column_mid_talk"}


def lines_of(title):
    """제목 → 카드 줄(2 ~ 4줄). 쉼표 뒤에서 먼저 끊고, 긴 토막은 낱말 사이에서 고르게."""
    wide = lambda s: sum(1 if ord(x) > 255 else .56 for x in s)   # noqa: E731
    out = []
    for part in title.replace(", ", ",\n").split("\n"):
        n = max(1, -int(-wide(part) // 13))
        goal, cur = wide(part) / n, ""
        for w in part.split(" "):
            if cur and wide(cur) + wide(w) / 2 > goal and w != "·" and not cur.endswith("·"):
                out.append(cur)
                cur = w
            else:
                cur = f"{cur} {w}".strip()
        out.append(cur)
    return out


def auto_card(slug, title, kind, logo=None, char=None):
    """새 글의 카드 재료. 전망 = 급등(상승이 · 주황) / 급락(하락이 · 파랑) / 그 밖(분석이 · 회색) + 로고나 업종 아이콘, 칼럼 = 그 글의 캐릭터 컷."""
    if kind == "column":
        cut = CUT.get(char, char) or CUT["mid"]
        if not os.path.exists(os.path.join(EXP, "course", "chars", cut + ".webp")):
            cut = CUT["mid"]
        return slug, "칼럼", lines_of(title), cut, COOL if "down" in cut else WARM if "up" in cut else SUN, None
    up, fall = "급등" in title, "급락" in title
    icon = next((i for w, i in ICONS if w in title), None)
    extra = ("logo", logo) if logo else ("icon", icon) if icon else None
    return slug, "증시 전망", lines_of(title), cut_of(slug, up) if up or fall else "c_mid_think", WARM if up else COOL if fall else GRAY, extra


def draw_one(c, folder):
    """카드 한 장을 folder 에 그린다. 한글 글꼴이나 로고를 못 받았으면 멈춘다(깨진 카드를 올리지 않게)."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "a.html")
        open(p, "w", encoding="utf-8").write(f"<!doctype html><meta charset=utf-8><style>{CSS}</style>{card(c)}<script>window.onload=function(){{document.fonts.load('800 80px Pretendard','가나 A').then(function(f){{"
                                             "document.body.dataset.ok=(f.length&&[].every.call(document.images,function(i){return i.naturalWidth>0}))?'yes':'no'})}</script>")
        dom = subprocess.run([CHROME, "--headless=new", *NOBOX, f"--user-data-dir={d}/u", "--virtual-time-budget=15000", "--dump-dom", "file://" + p], capture_output=True, text=True, timeout=60).stdout
        if 'data-ok="yes"' not in dom:
            raise RuntimeError("글꼴이나 그림을 못 받음")
    shoot([c], folder)
    return os.path.join(folder, f"share_{c[0]}.jpg")


NOBOX = ["--no-sandbox"] if sys.platform.startswith("linux") else []


def shoot(batch, folder=os.path.join(OUT, "cards"), draw=card, width=1200):
    """카드 묶음을 한 화면에 세워 찍고 한 장씩 자른다. draw = 카드 한 장 그리는 함수(종목 카드 = stock_cards.card), width = 저장할 폭."""
    from PIL import Image
    with tempfile.TemporaryDirectory() as d:
        p, png = os.path.join(d, "a.html"), os.path.join(d, "a.png")
        open(p, "w", encoding="utf-8").write(f"<!doctype html><meta charset=utf-8><style>{CSS}</style>" + "".join(map(draw, batch)))
        subprocess.run([CHROME, "--headless=new", *NOBOX, "--hide-scrollbars", f"--user-data-dir={d}/u", f"--window-size=1200,{600 * len(batch)}", "--virtual-time-budget=8000", f"--screenshot={png}", "file://" + p],
                       check=True, timeout=60, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        im = Image.open(png).convert("RGB")
        for i, c in enumerate(batch):
            one = im.crop((0, 600 * i, 1200, 600 * i + 600))
            (one if width == 1200 else one.resize((width, width // 2), Image.LANCZOS)).save(os.path.join(folder, f"share_{c[0]}.jpg"), quality=88)


def mock(single):
    from PIL import Image
    def small(n):
        b = io.BytesIO(); Image.open(os.path.join(OUT, "cards", f"share_{n}.jpg")).resize((600, 300), Image.LANCZOS).save(b, "JPEG", quality=84)
        return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    out = ""
    for head, group in (("공용 그림 — 종류마다 한 장", COMMON), ("글마다 다른 카드", ARTICLES), ("개별 화면 — 투자자 · 투자법 · 강좌", single)):
        out += f"<h2>{head} ({len(group)})</h2>"
        for g in dict.fromkeys(c[1] for c in group):
            it = [c for c in group if c[1] == g]
            out += f"<h3>{g} {len(it)}</h3><div class=w>" + "".join(f'<figure><img src="{small(c[0])}" alt=""><figcaption>{html.escape(" ".join(c[2]))}</figcaption></figure>' for c in it) + "</div>"
    page = ("<!doctype html><html lang=ko><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>공유 썸네일</title><style>"
            "body{margin:0;padding:24px 16px 60px;max-width:1080px;margin:auto;font-family:-apple-system,'Apple SD Gothic Neo',sans-serif;color:#111;background:#F3F4F6}h1{font-size:24px;margin:0}"
            "h2{font-size:20px;margin:40px 0 0}h3{font-size:16px;margin:24px 0 10px;color:#4B5563}.w{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px}"
            "figure{margin:0;background:#fff;border-radius:14px;overflow:hidden}figure img{display:block;width:100%}figcaption{padding:12px 14px 14px;font-size:15px;font-weight:600;line-height:22px}</style>"
            f"<h1>공유 썸네일</h1>{out}</html>")
    open(os.path.join(OUT, "mock_share_cards.html"), "w", encoding="utf-8").write(page)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(os.path.join(OUT, "cards"), exist_ok=True)
    cards = COMMON + ARTICLES + STUDY
    with cf.ThreadPoolExecutor(3) as ex:
        list(ex.map(shoot, [cards[i:i + 16] for i in range(0, len(cards), 16)]))
    single = crops()
    mock(single[13:] + single[:13] + STUDY)
    print(f"[공유 카드] {len(cards) + len(single)}장")
