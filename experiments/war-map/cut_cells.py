"""전장 삽화 캐릭터 시트 → 포즈마다 투명 그림 한 장.

    python experiments/war-map/cut_cells.py

- 원본: cells/src/sheet_<캐릭터>.png (사용자가 뽑은 시트, 배경은 이미 투명)
- 시트를 줄 → 칸으로 나눔(빈 열 · 빈 행 기준). 칸 순서 = 프롬프트 표 순서(비공개 전장-삽화-프롬프트.md)
- 몸통 알파가 253 근처로 살짝 비쳐서 245 이상은 255로 올림
- 배경 제거 때 남은 흐린 잡티(알파 40 미만 · 5px 안 되는 점)를 지움 — 효과선 · 땀방울은 남음
- 출력: cells/<이름>.webp (무손실, 그림만 남게 잘라 정사각 캔버스 가운데 · 아래 맞춤) + cells/_check_<캐릭터>.png(이름 붙여 한눈에 보기)
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "cells", "src")
OUT = os.path.join(HERE, "cells")
SIZE = 360
GAP = {"up": 12, "down": 40, "mid": 40, "duo": 60}   # 칸 사이 빈 열 — 상승이는 붙은 칸이 있고, 하락이는 효과선이 몸에서 떨어져 있음
WIDE = {"duo": 2}   # 둘이 함께는 폭이 넓어 캔버스를 가로로 두 배

SHEETS = {
    "up": ["up_flag", "up_hurray", "up_go", "up_tiptoe", "up_jump",
           "up_sweat", "up_sit", "up_head", "up_pant", "up_listen",
           "up_tilt", "up_bandage", "up_doze", "up_lookback"],
    "down": ["down_arms", "down_walk", "down_pack", "down_nod", "down_shrug",
             "down_tea", "down_point", "down_stop", "down_grumpy", "down_smile",
             "down_wide", "down_box", "down_wave", "down_sky"],
    "mid": ["mid_pointer", "mid_scope", "mid_ledger", "mid_think",
            "mid_chalk", "mid_radio", "mid_map", "mid_nod",
            "mid_sigh", "mid_clap", "mid_halt", "mid_lamp"],
    "duo": ["duo_carry", "duo_five", "duo_rest"],
}


def runs(v, gap):
    out, s, last = [], None, -999
    for i, x in enumerate(v):
        if x:
            if s is None or i - last > gap:
                if s is not None:
                    out.append((s, last))
                s = i
            last = i
    if s is not None:
        out.append((s, last))
    return out


def cut(key, names):
    im = Image.open(os.path.join(SRC, f"sheet_{key}.png")).convert("RGBA")
    a = np.array(im)
    a[..., 3] = np.where(a[..., 3] >= 245, 255, a[..., 3])
    m = Image.fromarray(((a[..., 3] >= 40) * 255).astype(np.uint8))
    keep = m.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MaxFilter(5))
    a[..., 3] = np.where(np.array(keep) > 0, a[..., 3], 0)
    on = a[..., 3] > 40
    boxes = []
    for r0, r1 in runs(on.any(1), 15):
        for c0, c1 in runs(on[r0:r1 + 1].any(0), GAP.get(key, 12)):
            boxes.append((c0, r0, c1 + 1, r1 + 1))
    if len(boxes) != len(names):
        raise SystemExit(f"{key}: 칸 {len(boxes)}개 · 이름 {len(names)}개 — 시트를 확인")
    src = Image.fromarray(a)
    tiles = []
    for name, box in zip(names, boxes):
        t = src.crop(box)
        t = t.crop(t.getbbox())
        w = SIZE * WIDE.get(key, 1)
        scale = min(1.0, (w - 16) / t.width, (SIZE - 16) / t.height)
        if scale < 1:
            t = t.resize((round(t.width * scale), round(t.height * scale)), Image.LANCZOS)
        canvas = Image.new("RGBA", (w, SIZE), (0, 0, 0, 0))
        canvas.alpha_composite(t, ((w - t.width) // 2, SIZE - t.height - 4))
        canvas.save(os.path.join(OUT, f"{name}.webp"), lossless=True)
        tiles.append((name, canvas))
    cols = 4 if key == "mid" else 3 if key == "duo" else 5
    cw = SIZE * WIDE.get(key, 1)
    sheet = Image.new("RGBA", (cols * cw, -(-len(tiles) // cols) * (SIZE + 24)), (235, 228, 205, 255))
    d = ImageDraw.Draw(sheet)
    for i, (name, t) in enumerate(tiles):
        x, y = i % cols * cw, i // cols * (SIZE + 24)
        sheet.alpha_composite(t, (x, y))
        d.text((x + 8, y + SIZE + 4), name, fill=(60, 60, 60, 255))
    sheet.convert("RGB").save(os.path.join(OUT, f"_check_{key}.png"))
    print(f"{key}: {len(tiles)}장")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for k, n in SHEETS.items():
        if os.path.exists(os.path.join(SRC, f"sheet_{k}.png")):
            cut(k, n)
