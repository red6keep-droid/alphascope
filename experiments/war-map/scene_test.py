"""전장 이야기 위 한 장 시험 — 캐릭터 참고 그림을 넣고 Cloudflare Workers AI FLUX.2 로 장면을 그려 본다.

    CF_ACCOUNT_ID=… CF_AI_TOKEN=… python experiments/war-map/scene_test.py [--models klein-4b,klein-9b] [--seeds 2]

- 참고 그림 넷(한 변 500 안쪽, 흰 바탕): 0 = 상승이 · 1 = 하락이 · 2 = 분석이 · 3 = 배경 화풍.
- 장면 = SCENES(그날 상황을 한 장으로). 글자 · 말풍선은 그리지 않게 한다.
- 결과: output/scene-test/{모델}/{장면}-{씨앗}.webp + log.json. 블로그 · gh-pages 에는 아무것도 쓰지 않는다(워크플로 artifact 로만).
- 비밀 값은 출력하지 않는다: 오류는 상태 코드 + 응답 앞 200자만.
- 상한: 모델마다 장면 × 씨앗, klein-9b 는 첫 장면 한 장만(한 장 약 1,500 뉴런).
"""
import argparse
import base64
import io
import json
import os
import sys
import time

import requests
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CELLS = os.path.join(HERE, "cells")
OUT = os.path.join(HERE, "output", "scene-test")
W, H = 1024, 576

MODELS = {   # 짧은 이름 → (모델 id, 추가 칸, 장면 수 상한)
    "klein-4b": ("@cf/black-forest-labs/flux-2-klein-4b", {}, 99),
    "klein-9b": ("@cf/black-forest-labs/flux-2-klein-9b", {}, 1),
    "dev": ("@cf/black-forest-labs/flux-2-dev", {"steps": "20"}, 1),
}
REFS = ["up_go.webp", "down_arms.webp", "mid_pointer.webp", "src/bg_main.png"]

CAST = ("Use the three characters exactly as drawn in the reference images, keeping their shapes, colors and outfits: "
        "the orange flame-haired character with round glasses, green helmet and red neckerchief from image 0; "
        "the blue character with big floppy ears, blue neckerchief and brown backpack from image 1; "
        "the round yellow chick with a green officer cap with a star from image 2. "
        "Paint the whole scene in the soft flat storybook illustration style of image 3. ")
TAIL = (" Cinematic composition with depth, foreground and background, characters interacting with the scene. "
        "Wide 16:9 illustration. No text, no letters, no numbers, no speech bubbles, no weapons.")
SCENES = {
    # 11-23: 다들 공장만 보는데 무너진 곳은 뒤쪽 주력군 진지
    "watch-factory": "Seen from behind and slightly above: the orange character and the yellow chick stand on a small hill, "
                     "staring anxiously through a telescope at a distant brick factory with two chimneys and thin grey smoke. "
                     "Right behind their backs, unnoticed, a row of green army tents is collapsing in a cloud of dust, "
                     "and the blue character taps the orange one on the shoulder, pointing back at the tents with a deadpan face.",
    # 11-20: 350 중 320 후퇴
    "all-retreat": "Low camera angle on a long dirt road at dusk: the blue character calmly walks toward the viewer carrying the tired "
                   "orange character piggyback, with bundles and rolled-up tents tied on top. Far behind them a brick factory with "
                   "two chimneys gives off only a thin line of smoke under a heavy cloudy sky. The yellow chick walks beside them "
                   "writing in a ledger.",
    # 11-18: 반격의 아침
    "counterattack": "Dawn light, three-quarter view from below: the orange character runs up a grassy hill holding a small red flag "
                     "high, full of joy. On the hilltop the yellow chick looks through a telescope. In the valley behind, a brick "
                     "factory with two chimneys puffs thick white smoke into a bright morning sky. The blue character follows "
                     "at an easy walking pace, hands behind its back, smiling slightly.",
}


def ref_bytes(name):
    im = Image.open(os.path.join(CELLS, name)).convert("RGBA")
    im = im.crop(im.getbbox())
    im.thumbnail((500, 500), Image.LANCZOS)
    bg = Image.new("RGB", im.size, "white")
    bg.paste(im, mask=im.split()[3])
    buf = io.BytesIO()
    bg.save(buf, "PNG")
    return buf.getvalue()


def run(model_id, extra, prompt, seed, refs, account, token):
    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{model_id}"
    files = {f"input_image_{i}": (f"ref{i}.png", b, "image/png") for i, b in enumerate(refs)}
    data = {"prompt": prompt, "width": str(W), "height": str(H), "seed": str(seed), **extra}
    r = requests.post(url, headers={"Authorization": f"Bearer {token}"}, data=data, files=files, timeout=300)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
    if r.headers.get("content-type", "").startswith("image/"):
        return r.content
    d = r.json()
    img = (d.get("result") or d).get("image")
    if not img:
        raise RuntimeError(f"그림 없음: {json.dumps(d, ensure_ascii=False)[:200]}")
    return base64.b64decode(img)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="klein-4b,klein-9b")
    ap.add_argument("--seeds", type=int, default=2)
    a = ap.parse_args()
    account, token = os.environ.get("CF_ACCOUNT_ID", "").strip(), os.environ.get("CF_AI_TOKEN", "").strip()
    if not account or not token:
        sys.exit("CF_ACCOUNT_ID · CF_AI_TOKEN 이 없습니다 (GitHub Secrets).")
    refs = [ref_bytes(n) for n in REFS]
    log = []
    for name in [m.strip() for m in a.models.split(",") if m.strip()][:3]:
        if name not in MODELS:
            print(f"[건너뜀] 모르는 모델 {name}")
            continue
        model_id, extra, cap = MODELS[name]
        os.makedirs(os.path.join(OUT, name), exist_ok=True)
        for key, text in list(SCENES.items())[:cap]:
            for seed in range(1, (min(a.seeds, 3) if cap > 1 else 1) + 1):
                t = time.time()
                row = {"model": name, "scene": key, "seed": seed}
                try:
                    raw = run(model_id, extra, CAST + text + TAIL, seed, refs, account, token)
                    im = Image.open(io.BytesIO(raw)).convert("RGB")
                    im.save(os.path.join(OUT, name, f"{key}-{seed}.webp"), quality=88)
                    row.update(ok=True, size=im.size, sec=round(time.time() - t, 1))
                except Exception as e:   # 한 장 실패가 나머지를 막지 않게
                    row.update(ok=False, err=str(e)[:300], sec=round(time.time() - t, 1))
                print(json.dumps(row, ensure_ascii=False))
                log.append(row)
    json.dump(log, open(os.path.join(OUT, "log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
