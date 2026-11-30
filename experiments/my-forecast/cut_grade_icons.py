"""등급 아이콘 판(4 × 2, 흰 바탕) → 8개 투명 PNG.

    python experiments/my-forecast/cut_grade_icons.py <판 이미지.png>   → output/grade/g1.png ~ g8.png (+ g5_base · g5_fx · g8_base · g8_fx)
    python experiments/my-forecast/cut_grade_icons.py <그림 한 장> --one 8   → 그 번호 하나만(판이 아닌 한 장 — 거장처럼 따로 만든 그림)
    python experiments/my-forecast/cut_grade_icons.py <한 줄 판> --row 4,5,6  → 가로로 고르게 나눈 칸을 그 번호들로(다시 만든 몇 개만 바꿀 때)

- 칸 = 판을 가로 4 · 세로 2 로 고르게 나눈다.
- 흰 바탕 = 칸 가장자리에서 이어진 밝은 점만 지운다(아이콘 안 흰 줄무늬 · 반짝이는 남김). 가장자리 점은 흰색과 섞인 만큼만 투명하게.
- 움직일 조각 = 5(팝콘) · 8(메가폰)은 가장 큰 덩어리를 몸통(_base), 떨어져 있는 나머지(튀는 팝콘 · 별)를 조각(_fx)으로 같은 크기 판에.
- 크기 = 모든 아이콘을 같은 정사각형(OUT px)에, 테두리 여백 6%.
"""
import os
import sys
from collections import deque

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "output", "grade")
OUT = 96          # 화면에서 최대 32px · 3배 화면까지
OUT_ONE = 144     # 따로 만든 한 장(거장) — 화면에서 더 크게 쓴다
SPLIT = {5, 8}    # 몸통 + 움직일 조각으로 나눌 아이콘(1부터) — 5 = 박수(효과선) · 8 = 거장(둘레 별)


def unwhite(cell):
    """가장자리에서 이어진 밝은 점 → 투명. 반환 = RGBA."""
    w, h = cell.size
    px = cell.load()
    lo = 200   # 이 밝기(가장 어두운 채널) 위는 바탕 후보
    seen = bytearray(w * h)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            q.append((x, y))
    bg = bytearray(w * h)
    while q:
        x, y = q.popleft()
        i = y * w + x
        if seen[i]:
            continue
        seen[i] = 1
        if min(px[x, y]) < lo:
            continue
        bg[i] = 1
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and not seen[ny * w + nx]:
                q.append((nx, ny))
    out = Image.new("RGBA", (w, h))
    op = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if bg[y * w + x]:
                m = min(r, g, b)
                a = max(0.0, min(1.0, (255 - m) / (255 - lo)))
                if a < 0.04:
                    op[x, y] = (0, 0, 0, 0)
                    continue
                # 흰색과 섞인 것을 되돌림(가장자리 흰 테 없애기)
                un = lambda c: max(0, min(255, int(round((c - 255 * (1 - a)) / a))))  # noqa: E731
                op[x, y] = (un(r), un(g), un(b), int(a * 255))
            else:
                op[x, y] = (r, g, b, 255)
    return out


def parts(img):
    """불투명 점의 덩어리(8방향) — [(점 수, 점 목록)] 큰 것부터."""
    w, h = img.size
    a = img.getchannel("A").load()
    lab = [0] * (w * h)
    groups = []
    for y in range(h):
        for x in range(w):
            if a[x, y] < 128 or lab[y * w + x]:
                continue
            g = []
            q = deque([(x, y)])
            lab[y * w + x] = 1
            while q:
                cx, cy = q.popleft()
                g.append((cx, cy))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and 0 <= ny < h and not lab[ny * w + nx] and a[nx, ny] >= 128:
                            lab[ny * w + nx] = 1
                            q.append((nx, ny))
            groups.append(g)
    groups.sort(key=len, reverse=True)
    return groups


def square(img, box, out=None):
    """box 영역을 가운데 둔 정사각형 → out(기본 OUT) px."""
    l, t, r, b = box
    side = int(max(r - l, b - t) * 1.12)
    cx, cy = (l + r) // 2, (t + b) // 2
    canvas = Image.new("RGBA", (side, side))
    canvas.paste(img.crop((l, t, r, b)), (side // 2 - (cx - l), side // 2 - (cy - t)))
    return canvas.resize((out or OUT, out or OUT), Image.LANCZOS)


def mask_keep(img, pts, keep):
    """pts(덩어리 점)를 keep 이면 남기고 아니면 지운 사본 — 반투명 가장자리는 가까운 덩어리를 따른다."""
    w, h = img.size
    on = set(pts)
    out = img.copy()
    op = out.load()
    for y in range(h):
        for x in range(w):
            if op[x, y][3] == 0:
                continue
            near = any((x + dx, y + dy) in on for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2))
            if near != keep:
                op[x, y] = (0, 0, 0, 0)
    return out


def one(src, n):
    """그림 한 장 = 등급 n 하나. 가장 큰 덩어리 = 몸통(_base), 둘레에 떨어진 별 · 반짝이 = 조각(_fx)."""
    os.makedirs(OUT_DIR, exist_ok=True)
    cell = unwhite(Image.open(src).convert("RGB"))
    box = cell.getbbox()
    gs = parts(cell)
    # 몸통 = 흰 바탕을 지우지 않고 둥글게 가장자리만 흐리게 — 가운데 흰 별이 바탕과 붙어 있어 지우면 별이 사라진다(블로그 바탕도 흰색)
    src_img = Image.open(src).convert("RGB")
    w, h = src_img.size
    side = min(w, h)
    sq = src_img.crop(((w - side) // 2, (h - side) // 2, (w + side) // 2, (h + side) // 2)).convert("RGBA")
    mask = Image.new("L", (side, side))
    mp = mask.load()
    c = side / 2
    for y in range(side):
        for x in range(side):
            d = ((x - c) ** 2 + (y - c) ** 2) ** 0.5 / side   # 0 = 가운데 · 0.5 = 가장자리
            mp[x, y] = 255 if d <= 0.40 else 0 if d >= 0.49 else int(255 * (0.49 - d) / 0.09)
    sq.putalpha(mask)
    sq.resize((OUT_ONE, OUT_ONE), Image.LANCZOS).save(os.path.join(OUT_DIR, f"g{n}_base.png"))
    sq.resize((OUT_ONE, OUT_ONE), Image.LANCZOS).save(os.path.join(OUT_DIR, f"g{n}.png"))
    box = (0, 0, side, side) if w == h else box
    fx = mask_keep(cell, [pt for g in gs[1:] for pt in g], True)
    fx.crop(((w - side) // 2, (h - side) // 2, (w + side) // 2, (h + side) // 2)).resize((OUT_ONE, OUT_ONE), Image.LANCZOS).save(os.path.join(OUT_DIR, f"g{n}_fx.png"))
    print(f"g{n}: 덩어리 {len(gs)}개 — 몸통 {len(gs[0])}점 · 조각 {sum(len(g) for g in gs[1:])}점 · {box}")


def row(src, nums):
    """한 줄 판 = 가로로 len(nums) 칸. 번호가 SPLIT 이면 몸통 + 떨어진 조각."""
    os.makedirs(OUT_DIR, exist_ok=True)
    sheet = Image.open(src).convert("RGB")
    W, H = sheet.size
    cw = W // len(nums)
    for k, n in enumerate(nums):
        cell = unwhite(sheet.crop((k * cw, 0, (k + 1) * cw, H)))
        box = cell.getbbox()
        square(cell, box).save(os.path.join(OUT_DIR, f"g{n}.png"))
        if n in SPLIT:
            gs = parts(cell)
            square(mask_keep(cell, gs[0], True), box).save(os.path.join(OUT_DIR, f"g{n}_base.png"))
            square(mask_keep(cell, [pt for g in gs[1:] for pt in g], True), box).save(os.path.join(OUT_DIR, f"g{n}_fx.png"))
            print(f"g{n}: 덩어리 {len(gs)}개 — 몸통 {len(gs[0])}점 · 조각 {sum(len(g) for g in gs[1:])}점")
        print(f"g{n}.png  {box}")


def main(src):
    os.makedirs(OUT_DIR, exist_ok=True)
    sheet = Image.open(src).convert("RGB")
    W, H = sheet.size
    cw, ch = W // 4, H // 2
    for k in range(8):
        c, r = k % 4, k // 4
        cell = unwhite(sheet.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch)))
        box = cell.getbbox()
        square(cell, box).save(os.path.join(OUT_DIR, f"g{k + 1}.png"))
        if k + 1 in SPLIT:
            gs = parts(cell)
            base = mask_keep(cell, gs[0], True)
            fx = mask_keep(cell, [pt for g in gs[1:] for pt in g], True)   # 조각 = 떨어진 덩어리 둘레만(몸통 흐린 가장자리가 따라오지 않게)
            square(base, box).save(os.path.join(OUT_DIR, f"g{k + 1}_base.png"))
            square(fx, box).save(os.path.join(OUT_DIR, f"g{k + 1}_fx.png"))
            print(f"g{k + 1}: 덩어리 {len(gs)}개 — 몸통 {len(gs[0])}점 · 조각 {sum(len(g) for g in gs[1:])}점")
        print(f"g{k + 1}.png  {box}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--row" in sys.argv:
        row(sys.argv[1], [int(x) for x in sys.argv[sys.argv.index("--row") + 1].split(",")])
    elif "--one" in sys.argv:
        one(sys.argv[1], int(sys.argv[sys.argv.index("--one") + 1]))
    else:
        main(sys.argv[1])
