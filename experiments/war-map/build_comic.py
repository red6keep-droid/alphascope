"""전장 이야기 네 칸 만화 목업 — 층(배경 · 투명 캐릭터 · 말풍선 · 글자)을 화면에서 겹친다.

    python experiments/war-map/build_comic.py

- 그림: cells/src/bg_*.png → output/img/bg_*.webp (가로 1280), cells/<포즈>.webp → output/img/ (필요한 것만)
- 칸 = 배경 하나 + 캐릭터 둘까지 + 말풍선 + 해설 상자. 숫자는 해설 상자에만, 대사에는 숫자 없음.
- 캐릭터 자리 = 배경마다 적은 서는 자리(STAND) 중 하나, 키는 캐릭터마다 비율(KEY)을 곱함.
- 출력: output/mock_comic_1123.html + 확인용 그림(깃 밖 scratch 가 아니라 output/_preview_1123.png — 목록에는 안 뜸)
"""
import html
import os

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
CELLS = os.path.join(HERE, "cells")
OUT = os.path.join(HERE, "output")
IMG = os.path.join(OUT, "img")

# 배경마다 서는 자리: 이름 → (가운데 x %, 발 y %, 기본 키 % — 칸 높이 대비)
STAND = {
    "bg_factory_down": {"L": (26, 93, 44), "R": (74, 93, 44)},
    "bg_main": {"L": (30, 92, 46), "R": (72, 92, 46)},
    "bg_assault": {"L": (40, 93, 44), "R": (76, 93, 44)},
    "bg_board": {"L": (23, 85, 44), "R": (82, 95, 44)},   # L = 판 앞(분필 끝이 판에 닿는 자리)
}
KEY = {"up": 1.0, "down": 0.97, "mid": 0.9, "duo": 1.05}   # 캐릭터마다 키 비율 (하락이는 귀가 커 조금 작게)

# 11-23 한국 전선 (숫자 = bars_kr · units.json 에서 뽑은 어림, 기획 문서 2-5절)
PANELS = [
    {"bg": "bg_factory_down", "note": ("공장 도시", "공장 −3% · 삼성전자 −3% · SK하이닉스 −2%"),
     "cast": [("up_tiptoe", "L", False, ("말", "오늘도 공장 쪽이겠지?")),
              ("down_arms", "R", True, ("말", "연기는 가늘어도 안 꺼졌어."))]},
    {"bg": "bg_main", "note": ("주력군 진지", "주력군 −9% · NHN −18% · 삼성에스디에스 −15%"),
     "cast": [("up_jump", "L", False, ("외침", "어, 우리 쪽이야!")),
              ("down_wide", "R", True, ("말", "공장이 아니었어…"))]},
    {"bg": "bg_assault", "note": ("돌격부대 언덕", "휴림로봇 +30% · 350명 중 앞으로 간 건 60명이 안 됨"),
     "cast": [("down_point", "L", False, ("말", "다들 물러나는데 혼자 올라가네.")),
              ("mid_scope", "R", False, ("말", "돌격부대 하나다. 까닭은 아직 몰라."))]},
    {"bg": "bg_board", "note": ("전황판 막사", "코스피 −3.3% · 2연패 · 최근 12번 중 4승 8패"),
     "cast": [("mid_chalk", "L", False, ("말", "2연패. 내일은 굴뚝만 보지 말자.")),
              ("up_sit", "R", True, ("생각", "또 졌어…"))]},
]

DIARY = """오늘 아침에도 다들 공장 쪽만 봤다. 나도 그랬다. 금요일에 삼성전자가 하루에 7%를 내주는 걸 봤으니, 월요일에 무슨 일이 나도 거기서 날 줄 알았다.
공장은 버텼다. 삼성전자가 3%쯤, SK하이닉스가 2% 남짓 밀렸다. 공장 전체로도 3%가 안 된다. 금요일에 비하면 숨을 고른 셈이다. 굴뚝 연기는 가늘어도 끊기지 않았다.
무너진 건 우리였다.
맨 먼저 NHN이 쓰러졌다. 하루에 18%다. 지난 목요일에도 11%를 다쳐서 붕대를 감고 있던 친구다. 그 붕대 위를 또 맞았다. 옆에 있던 삼성에스디에스가 15%, LG씨엔에스가 14%. 셋이 한 줄로 서 있다가 한 줄로 넘어갔다. 우리 주력군 전체가 9% 가까이 밀렸다. 오늘 열세 부대 가운데 우리가 제일 깊다.
솔직히 억울하다. 석 달 내내 맞은 건 공장이었다. 9월에 가장 멀리 나갔던 깃발이 지금 3분의 1이나 뒤로 와 있는데, 그 길을 끌고 온 것도 공장이고 얻어맞은 것도 공장이었다. 우리는 그 옆에서 조용히 자리를 지켰다. 그런데 공장이 겨우 숨을 돌린 날, 매는 우리한테 왔다.
우리만 맞은 것도 아니다. 수송대가 5%, 통신 · 정찰대도 5% 가까이, 연료 보급이 4% 넘게 밀렸다. 오늘은 열세 부대가 하나도 빠짐없이 뒤로 갔다. 350명 가운데 290명 가까이가 물러섰고, 앞으로 간 사람은 60명이 안 된다.
그 60명 가운데 한 명이 눈에 띄었다. 돌격부대의 휴림로봇이다. 다들 뒤로 걷는 길을 혼자 거슬러 30%를 치고 나갔다. 왜 나갔는지는 나도 모른다.
저녁에 반장님이 전황판에 줄을 하나 그었다. 2연패. 최근 열두 번을 세어 보니 네 번 이기고 여덟 번 졌다.
자기 전에 굴뚝을 한 번 더 봤다. 연기는 아직 오른다. 그런데 오늘부터는 굴뚝만 보고 있으면 안 될 것 같다."""

HISTORY = "훗날 역사는 이날을 이렇게 적는다. 2026년 11월 23일, 한국 전선은 3%쯤 물러났다. 사람들은 공장을 지켜봤으나 공장은 버텼고, 가장 깊은 상처는 주력군에서 났다. 석 달의 후퇴가 처음으로 공장 담장 밖에서 더 깊었던 날이다."


def prep():
    os.makedirs(IMG, exist_ok=True)
    sizes = {}
    for p in PANELS:
        dst = os.path.join(IMG, p["bg"] + ".webp")
        if not os.path.exists(dst):
            im = Image.open(os.path.join(CELLS, "src", p["bg"] + ".png")).convert("RGB")
            im.resize((1280, round(im.height * 1280 / im.width)), Image.LANCZOS).save(dst, quality=82)
        for name, *_ in p["cast"]:
            t = Image.open(os.path.join(CELLS, name + ".webp"))
            t = t.crop(t.getbbox())
            t.save(os.path.join(IMG, name + ".webp"), lossless=True)
            sizes[name] = t.size
    return sizes


def place(p, sizes, w=1280, h=720):
    """칸 안 캐릭터 상자(px, 1280×720 기준) — HTML 은 이 값을 % 로 바꿔 쓴다."""
    out = []
    for name, spot, flip, bubble in p["cast"]:
        cx, foot, kh = STAND[p["bg"]][spot]
        hh = h * kh / 100 * KEY[name.split("_")[0]]
        tw, th = sizes[name]
        ww = hh * tw / th
        out.append((name, cx / 100 * w - ww / 2, foot / 100 * h - hh, ww, hh, flip, bubble, spot))
    return out


def preview(sizes):
    """말풍선 자리까지 대강 그린 확인 그림 — 겹침 · 크기 · 서는 자리를 눈으로 본다."""
    W, H = 1280, 720
    sheet = Image.new("RGB", (W, H * len(PANELS) + 20 * (len(PANELS) - 1)), "white")
    for i, p in enumerate(PANELS):
        bg = Image.open(os.path.join(IMG, p["bg"] + ".webp")).convert("RGBA").resize((W, H))
        for name, x, y, ww, hh, flip, bubble, spot in place(p, sizes):
            t = Image.open(os.path.join(IMG, name + ".webp")).resize((round(ww), round(hh)), Image.LANCZOS)
            if flip:
                t = t.transpose(Image.FLIP_LEFT_RIGHT)
            sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse((x + ww * .2, y + hh - 12, x + ww * .8, y + hh + 10), fill=(50, 30, 10, 80))
            bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
            bg.alpha_composite(t, (round(x), round(y)))
            d = ImageDraw.Draw(bg)
            bx = x + ww / 2 - 170
            d.rounded_rectangle((bx, y - 110, bx + 340, y - 30), 30, fill=(255, 255, 255, 235), outline=(40, 40, 40), width=3)
        ImageDraw.Draw(bg).rectangle((16, 16, 560, 76), fill=(255, 248, 225), outline=(40, 40, 40), width=3)
        sheet.paste(bg.convert("RGB"), (0, i * (H + 20)))
    sheet.resize((W // 2, sheet.height // 2)).save(os.path.join(HERE, "cells", "_preview_1123.png"))


CSS = """
:root{--ink:#222;--paper:#fffdf6;--line:#2b2b2b;--box:#fff6d8;--sub:#6b6b6b;--page:#f4f1ea}
@media (prefers-color-scheme:dark){:root{--ink:#eee;--paper:#1f1f1f;--sub:#aaa;--page:#141414}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font-family:system-ui,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;line-height:1.75}
.wrap{max-width:720px;margin:0 auto;padding:20px 16px 60px}
h1{font-size:1.35rem;margin:.2em 0 .1em}
.date{color:var(--sub);font-size:.9rem;margin-bottom:16px}
.panel{position:relative;aspect-ratio:16/9;margin:0 0 10px;border:3px solid var(--line);border-radius:6px;overflow:hidden;background:#cfe3f5}
.panel>img.bg{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.who{position:absolute;filter:drop-shadow(0 4px 3px rgba(60,35,10,.25))}
.who.flip{transform:scaleX(-1)}
.note{position:absolute;left:2%;top:3%;max-width:62%;background:var(--box);color:#222;border:2px solid #2b2b2b;border-radius:3px;padding:.25em .55em;font-size:clamp(10px,2.3vw,15px);line-height:1.35;box-shadow:2px 2px 0 rgba(0,0,0,.25)}
.note b{display:block;font-size:.85em;color:#7a5a12}
.bub{position:absolute;transform:translateX(-50%);background:#fff;color:#222;border:2px solid #2b2b2b;border-radius:1.2em;padding:.3em .7em;font-size:clamp(11px,2.5vw,17px);line-height:1.35;max-width:40%;width:max-content;text-align:center;font-weight:600}
.bub::after{content:"";position:absolute;left:50%;bottom:-9px;margin-left:-8px;border:8px solid transparent;border-top-color:#2b2b2b;border-bottom:0}
.bub.shout{border-radius:.3em;border-width:3px;background:#fff7c2;transform:translateX(-50%) rotate(-2deg);font-weight:800}
.bub.think{border-style:dashed;border-radius:2em;font-weight:500;font-style:italic}
.bub.think::after{border:2px solid #2b2b2b;border-radius:50%;width:8px;height:8px;bottom:-14px;margin-left:-4px;background:#fff}
.diary{background:var(--paper);border:1px solid rgba(0,0,0,.12);border-radius:8px;padding:18px 18px 8px;margin-top:22px}
.diary h2{font-size:1.05rem;margin:0 0 .6em}
.diary p{margin:0 0 .9em}
.history{margin-top:18px;padding:14px 16px;border-left:4px solid #b08a2e;background:var(--paper);font-family:"Nanum Myeongjo",serif}
.history b{display:block;font-family:system-ui,sans-serif;font-size:.85rem;color:var(--sub);margin-bottom:.3em}
.cap{color:var(--sub);font-size:.8rem;margin:22px 0 0}
"""


def page(sizes):
    rows = []
    for p in PANELS:
        el = [f'<img class="bg" src="img/{p["bg"]}.webp" alt="">']
        for name, x, y, ww, hh, flip, (kind, text), spot in place(p, sizes):
            el.append(f'<img class="who{" flip" if flip else ""}" src="img/{name}.webp" alt="" '
                      f'style="left:{x / 12.8:.2f}%;top:{y / 7.2:.2f}%;width:{ww / 12.8:.2f}%">')
            cls = {"말": "bub", "외침": "bub shout", "생각": "bub think"}[kind]
            bx = (x + ww / 2) / 12.8
            by = max(2.0, (y - 6) / 7.2)
            el.append(f'<div class="{cls}" style="left:{bx:.1f}%;bottom:{100 - by:.1f}%">{html.escape(text)}</div>')
        t, n = p["note"]
        el.append(f'<div class="note"><b>{html.escape(t)}</b>{html.escape(n)}</div>')
        rows.append('<div class="panel">' + "".join(el) + "</div>")
    diary = "".join(f"<p>{html.escape(x)}</p>" for x in DIARY.split("\n"))
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>전장 이야기 11-23</title><style>{CSS}</style></head>
<body><div class="wrap">
<h1>공장은 버텼다, 금은 다른 데서 갔다</h1>
<div class="date">한국 전선 · 2026년 11월 23일 월요일</div>
{"".join(rows)}
<div class="diary"><h2>주력군 통신병의 일지</h2>{diary}</div>
<div class="history"><b>역사의 기록</b>{html.escape(HISTORY)}</div>
<p class="cap">목업 — 그림 층(배경 · 캐릭터 · 말풍선 · 글자)을 화면에서 겹친 시안. 숫자는 11-23 종가 기준 어림.</p>
</div></body></html>"""


if __name__ == "__main__":
    s = prep()
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "mock_comic_1123.html"), "w", encoding="utf-8").write(page(s))
    preview(s)
    print("ok")
