"""쩐의 전쟁 머리 배너 합치기 — 글자 · 상승이 · 하락이를 따로 놓고 가장자리를 다듬어 목업용 그림을 만든다.

    .venv/bin/python experiments/war-map/banner_jjeon.py

- 재료: cells/src/jj_banner.png(합친 첫 판 — 글자 · 상승이를 여기서 떼어 씀) · cells/src/jj_down.png(늘어진 귀 하락이).
- 자리: 상승이 · 하락이 크기는 그대로, 글자만 TEXT_SCALE 배로 키워 가운데에. 캐릭터와 글자 사이 틈은 첫 판 그대로.
- 가장자리: 알파를 살짝 흐린 뒤 부드러운 문턱(옅은 빛 번짐 지움) + 가장자리 색을 안쪽 색으로(흰 번짐 색 빼기).
- 출력: cells/src/jj_banner2.png(원본 크기) · output/img/banner_jjeon.webp(가로 1086).
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "cells", "src")
TEXT_SCALE = 1.3738   # 12-06 최종판에서 하락이 오른쪽 15 → 다시 하락이 오른쪽 10 · 상승이 왼쪽 10, 그만큼(화면 15 + 20px) 글자만 키움 — 글자 왼쪽 · 캐릭터 크기 · 틈은 그대로
TEXT_X = (526, 1611)   # 첫 판에서 글자 가로 범위
DOWN_GAP = 10   # 글자 ↔ 하락이 틈(첫 판 그대로)
DOWN_H, FLOOR = 590, 658   # 하락이 키 · 바닥선(첫 판 하락이와 같게)


def mask(a, th, seed):
    m = Image.fromarray(((a[..., 3] > th) * 255).astype("uint8")).copy()   # copy = numpy 버퍼와 떼야 floodfill 이 먹음
    ImageDraw.floodfill(m, seed, 128)
    return np.array(m) == 128


def layer(a, keep):
    out = a.copy(); out[~keep] = 0
    im = Image.fromarray(out, "RGBA"); bb = im.getbbox()
    return im.crop(bb), bb


def clean(can):
    A = np.asarray(can).astype(np.float32); al = A[..., 3]
    m = np.asarray(Image.fromarray(al.astype("uint8")).filter(ImageFilter.GaussianBlur(1.6))).astype(np.float32)
    t = np.clip((m - 70) / (200 - 70), 0, 1); t = t * t * (3 - 2 * t)
    known = (al >= 245).astype(np.float32); rgb = A[..., :3] * known[..., None]
    for _ in range(40):
        if not ((t > 0) & (known == 0)).any():
            break
        s = np.zeros_like(rgb); c = np.zeros_like(known)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            s += np.roll(rgb, (dy, dx), (0, 1)); c += np.roll(known, (dy, dx), (0, 1))
        new = (known == 0) & (c > 0); rgb[new] = s[new] / c[new][:, None]; known[new] = 1
    o = Image.fromarray(np.dstack([rgb, t * 255]).astype("uint8"), "RGBA")
    return o.crop(o.getbbox())


def main():
    a = np.array(Image.open(os.path.join(SRC, "jj_banner.png")).convert("RGBA"))
    up40, down40 = mask(a, 40, (300, 450)), mask(a, 20, (1800, 450))
    solid = a[..., 3] > 40
    text40 = solid & ~up40 & ~down40
    text40[:, TEXT_X[1] + 1:] = False; text40[600:, 1560:] = False   # 옛 하락이 발끝 조각
    grow = lambda m: np.array(Image.fromarray((m * 255).astype("uint8")).filter(ImageFilter.MaxFilter(9))) > 0
    up, ub = layer(a, grow(up40) & ~text40)
    tm = grow(text40) & ~grow(up40); tm[:, :TEXT_X[0] - 8] = False; tm[:, TEXT_X[1] + 5:] = False
    text, tb = layer(a, tm)
    text = text.convert("RGBa").resize((round(text.width * TEXT_SCALE), round(text.height * TEXT_SCALE)), Image.LANCZOS).convert("RGBA")
    D = Image.open(os.path.join(SRC, "jj_down.png")).convert("RGBA")
    al = np.array(D)[..., 3]; ys, xs = np.where(al > 120); D = D.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    D = D.convert("RGBa").resize((round(D.width * DOWN_H / D.height), DOWN_H), Image.LANCZOS).convert("RGBA")
    P = 40
    x_up = P
    x_text = x_up + (tb[0] - ub[0])   # 상승이 왼쪽 → 글자 왼쪽 거리는 첫 판 그대로
    x_down = x_text + text.width - (tb[2] - TEXT_X[1]) + DOWN_GAP   # 글자 오른쪽 끝 → 하락이 틈도 첫 판 그대로
    W = x_down + D.width + P
    can = Image.new("RGBA", (W, 724 + 2 * P), (0, 0, 0, 0))
    can.alpha_composite(up, (x_up, ub[1] + P))
    cy = (tb[1] + tb[3]) / 2   # 글자 세로 가운데는 첫 판 그대로
    can.alpha_composite(text, (x_text, round(cy - text.height / 2) + P))
    can.alpha_composite(D, (x_down, FLOOR - DOWN_H + P))
    print("상승이", ub, "글자", tb, "글자 폭", text.width)
    o = clean(can)
    o.save(os.path.join(SRC, "jj_banner2.png"))
    w = round(o.width * 1086 / 2355)   # 캐릭터 화면 크기 그대로 = 원본 2355 → 1086 비율 유지
    o.convert("RGBa").resize((w, round(o.height * w / o.width)), Image.LANCZOS).convert("RGBA").save(
        os.path.join(BASE, "output", "img", "banner_jjeon.webp"), quality=90, method=6)
    print("원본", o.size, "→ 목업", (w, round(o.height * w / o.width)))


if __name__ == "__main__":
    main()
