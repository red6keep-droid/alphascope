"""토론 아바타 60종 자르기 — 사용자 그림(4 × 3 원) → 원 하나씩 96px 정사각 webp(원 밖 투명).

  avatars_src/sheet_animal.webp  → output/avatars/a01~a12.webp  (동물)
  avatars_src/sheet_people.webp  → output/avatars/p01~p12.webp  (히어로)
  avatars_src/hero_p03_p11.png   → p03 닌자 · p11 해적으로 덮어씀(왕관 있는 공주 · 왕 대신, 11-29)
  avatars_src/sheet_food.webp    → output/avatars/f01~f12.webp  (음식 — 주먹밥 · 식빵 · 만두 · 아보카도 · 딸기 · 포도 · 푸딩 · 도넛 · 고구마 · 버섯 · 브로콜리 · 우유, 11-29)
  avatars_src/sheet_plant.webp   → output/avatars/g01~g12.webp  (식물 — 해바라기 · 튤립 · 선인장 · 네잎클로버 · 벚꽃 · 다육이 · 단풍잎 · 도토리 · 솔방울 · 연꽃 · 장미 · 새싹 화분, 11-29)
  avatars_src/sheet_job.webp     → output/avatars/j01~j12.webp  (직업 — 군인 · 농부 · 의사 · 투자자 · 기사 · 요리사 · 소방관 · 경찰 · 조종사 · 과학자 · 건설 노동자 · 화가, 12-24)
  avatars_src/sheet_member1.webp → output/avatars/m01~m12.webp  (Newfact 가상 투자자 — 번호 = personas.json 의 char 번호, 회원이 고르는 그림이 아님, 12-26)
  avatars_src/sheet_member2.webp → output/avatars/m13~m24.webp
  avatars_src/sheet_member3.webp → output/avatars/m25~m30.webp  (가로 3 × 세로 2)
  avatars_src/sheet_member4.webp → output/avatars/m31.webp  (1칸)

순서 = 왼쪽 위부터 줄마다 왼쪽 → 오른쪽. 원 지름은 가로 폭으로 잡는다(귀 · 뿔 · 왕관이 원 위로 나온 그림이 있어 세로 폭은 믿지 않음).
(수정 모음 P631).
"""
import os
from collections import deque

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "avatars_src")
OUT = os.path.join(HERE, "output", "avatars")
SIZE = 96
SCALE = 4   # 연결 덩어리 찾기는 1/4 크기로


def blobs(im):
    small = im.resize((im.width // SCALE, im.height // SCALE))
    w, h = small.size
    px = small.load()
    ink = [[min(px[x, y]) < 235 for x in range(w)] for y in range(h)]
    seen = [[False] * w for _ in range(h)]
    found = []
    for y in range(h):
        for x in range(w):
            if not ink[y][x] or seen[y][x]:
                continue
            q, box, n = deque([(x, y)]), [x, y, x, y], 0
            seen[y][x] = True
            while q:
                cx, cy = q.popleft()
                n += 1
                box = [min(box[0], cx), min(box[1], cy), max(box[2], cx), max(box[3], cy)]
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < w and 0 <= ny < h and ink[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True
                        q.append((nx, ny))
            if n > 2000:
                found.append([v * SCALE for v in box])
    return found


def cut(sheet, prefix):
    im = Image.open(os.path.join(SRC, sheet)).convert("RGB")
    cells = {}   # 4 × 3 칸마다 덩어리 합치기(원 위로 떨어져 나온 왕관 · 귀 · 흰 옷 조각)
    for b in blobs(im):
        k = (int((b[1] + b[3]) / 2 * 3 // im.height), int((b[0] + b[2]) / 2 * 4 // im.width))
        o = cells.get(k)
        cells[k] = b if o is None else [min(o[0], b[0]), min(o[1], b[1]), max(o[2], b[2]), max(o[3], b[3])]
    assert len(cells) == 12, f"{sheet}: 칸 {len(cells)}개"
    bs = [cells[k] for k in sorted(cells)]
    cys = [b[3] + SCALE - (b[2] - b[0] + SCALE) / 2 for b in bs]
    for i, (x0, y0, x1, y1) in enumerate(bs, 1):
        d = x1 - x0 + SCALE
        row = sorted(cys[(i - 1) // 4 * 4:(i - 1) // 4 * 4 + 4])
        cy = cys[i - 1] if abs(cys[i - 1] - (row[1] + row[2]) / 2) < 12 else (row[1] + row[2]) / 2   # 흰 옷이 원 아래를 끊은 그림(우주인) = 같은 줄 가운데 높이
        cx = (x0 + x1 + SCALE) / 2
        r = d / 2 - 3   # 가장자리 흰 번짐 빼기
        sq = im.crop((round(cx - r), round(cy - r), round(cx + r), round(cy + r))).resize((SIZE * 4, SIZE * 4), Image.LANCZOS)
        mask = Image.new("L", sq.size, 0)
        ImageDraw.Draw(mask).ellipse((0, 0, sq.width - 1, sq.height - 1), fill=255)
        sq.putalpha(mask)
        sq.resize((SIZE, SIZE), Image.LANCZOS).save(os.path.join(OUT, f"{prefix}{i:02d}.webp"), quality=90)


def cut_oval(sheet, prefix, start=1, cols=4, lines=3):
    """Newfact 가상 투자자 판 — 원이 가로로 조금 넓게 그려진 그림. 칸마다 가로 · 세로를 따로 재서 정사각으로 맞춘다. 번호는 start 부터, cols × lines 칸."""
    im = Image.open(os.path.join(SRC, sheet)).convert("RGB")
    rows = {}
    for b in blobs(im):
        row = rows.setdefault(int((b[1] + b[3]) / 2 * lines // im.height), {})
        k = int((b[0] + b[2]) / 2 * cols // im.width)
        o = row.get(k)
        row[k] = b if o is None else [min(o[0], b[0]), min(o[1], b[1]), max(o[2], b[2]), max(o[3], b[3])]
    n = start
    for _, row in sorted(rows.items()):
        y1 = sorted(b[3] for b in row.values())[len(row) // 2] + SCALE   # 흰 옷이 원 아래를 끊은 그림이 있어 아래 끝은 같은 줄 가운데 값
        for _, b in sorted(row.items()):
            sq = im.crop((b[0] + 5, b[1] + 5, b[2] + SCALE - 5, y1 - 5)).resize((SIZE * 4, SIZE * 4), Image.LANCZOS)
            mask = Image.new("L", sq.size, 0)
            ImageDraw.Draw(mask).ellipse((0, 0, sq.width - 1, sq.height - 1), fill=255)
            sq.putalpha(mask)
            sq.resize((SIZE, SIZE), Image.LANCZOS).save(os.path.join(OUT, f"{prefix}{n:02d}.webp"), quality=90)
            n += 1
    return n - start


def cut_by_bg(sheet, items):
    """투명 바탕에 원 여러 개 — 원 배경색 픽셀의 가로 폭 · 맨 위로 원을 찾는다(머리띠 매듭처럼 원 밖으로 나온 것은 잘림)."""
    im = Image.open(os.path.join(SRC, sheet)).convert("RGBA")
    px = im.load()
    for name, color, (xa, xb) in items:
        xs, ys = [], []
        for y in range(0, im.height, 2):
            for x in range(xa, min(xb, im.width), 2):
                p = px[x, y]
                if p[3] > 200 and all(abs(p[i] - color[i]) < 8 for i in range(3)):
                    xs.append(x)
                    ys.append(y)
        d = max(xs) - min(xs) + 2
        cx, cy, r = (min(xs) + max(xs) + 2) / 2, min(ys) + d / 2, d / 2 - 3
        sq = im.crop((round(cx - r), round(cy - r), round(cx + r), round(cy + r))).resize((SIZE * 4, SIZE * 4), Image.LANCZOS)
        mask = Image.new("L", sq.size, 0)
        ImageDraw.Draw(mask).ellipse((0, 0, sq.width - 1, sq.height - 1), fill=255)
        sq.putalpha(mask)
        sq.resize((SIZE, SIZE), Image.LANCZOS).save(os.path.join(OUT, f"{name}.webp"), quality=90)


def main():
    os.makedirs(OUT, exist_ok=True)
    cut("sheet_animal.webp", "a")
    cut("sheet_people.webp", "p")
    cut_by_bg("hero_p03_p11.png", [("p03", (252, 169, 205), (0, 1000)), ("p11", (253, 205, 169), (1000, 99999))])
    cut("sheet_food.webp", "f")
    cut("sheet_plant.webp", "g")
    cut("sheet_job.webp", "j")
    assert cut_oval("sheet_member1.webp", "m") == 12
    assert cut_oval("sheet_member2.webp", "m", 13) == 12
    assert cut_oval("sheet_member3.webp", "m", 25, cols=3, lines=2) == 6
    assert cut_oval("sheet_member4.webp", "m", 31, cols=1, lines=1) == 1
    print("91개 →", OUT)


if __name__ == "__main__":
    main()
