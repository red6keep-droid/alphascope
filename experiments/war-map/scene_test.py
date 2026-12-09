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
sys.path.insert(0, os.path.dirname(HERE))
import cf_usage as CU  # noqa: E402  Workers AI 뉴런 사용량 확인(넘칠 것 같으면 시험을 멈춤)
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


# 2차 시험(12-02 사용자 결정): 한 장에 주인공 하나(+ 보조 하나까지), 첨부 = 캐릭터 기준 그림 둘까지 + 화풍 그림 하나.
# 생김새는 글로 적지 않는다 — 그림만 보고 그리는지 본다. 화풍 = 반격 2번 그림(빛 · 입체).
STYLE = "../output/scene-test/klein-4b/counterattack-2.webp"
V2 = [   # (이름, 첨부 그림, 장면 글) — 첨부 순서 = image 0, 1, 2
    ("down-dusk", ["src/ref_down.png", STYLE],   # 내린 날 = 하락이 주인공 (11-23)
     "The character from image 0 sits alone on a wooden crate at dusk, calmly holding a warm mug of tea with both hands, "
     "looking at a flattened green tent lying on the ground in front of it. Far behind, a brick factory with two chimneys "
     "still sends up a thin line of smoke into an orange evening sky. Warm low sunlight from the left, long soft shadows."),
    ("up-dawn", ["src/ref_up.png", STYLE],   # 오른 날 = 상승이 주인공 (11-18)
     "The character from image 0 runs joyfully up a grassy hill at sunrise holding a small red flag high above its head. "
     "In the valley behind, a brick factory with two chimneys puffs thick white smoke into a bright golden morning sky. "
     "Low camera angle, strong backlight with glowing rim light on the character."),
    ("mid-lamp", ["src/ref_mid.png", STYLE],   # 보합 = 분석이 주인공
     "The character from image 0 stands at a wooden table inside a canvas tent at night, studying a large paper map "
     "spread on the table, a small oil lamp glowing warmly beside it. Through the open tent flap, blue moonlight and a "
     "quiet field. Cozy warm light against cool night shadows."),
    ("down-up-road", ["src/ref_down.png", "src/ref_up.png", STYLE],   # 내린 날, 보조 = 상승이 (11-20)
     "The character from image 0 walks calmly toward the viewer along a long dirt road at dusk carrying a large rolled "
     "blanket under one arm. A few steps behind it, the character from image 1 trudges tiredly with drooping shoulders and "
     "a white bandage on one arm. They do not touch. Heavy purple clouds, last orange light on the horizon."),
]
V2_TAIL = (" Use the character exactly as drawn in its reference image, same shape, colors, face and outfit. "
           "Paint in the same illustration style, lighting and depth as the last reference image. "
           "Cinematic composition, wide 16:9. No text, no letters, no numbers, no speech bubbles.")

# 3차 시험(12-02): 화풍 그림 = 사용자가 뽑은 환경별 풍경(캐릭터 · 건물 없음) — 장면 환경에 맞는 것을 붙인다.
# 2차와 같은 장면 셋을 맞는 화풍으로 + 보조 캐릭터 장면은 다친 · 지친 말을 빼고 다시.
V3 = [
    ("down-dusk", ["src/ref_down.png", "src/sty_sunset.png"], V2[0][2]),
    ("up-dawn", ["src/ref_up.png", "src/sty_day.png"], V2[1][2]),
    ("mid-moon", ["src/ref_mid.png", "src/sty_moon.png"],
     "The character from image 0 walks slowly along a winding path on a moonlit hill at night, holding a small glowing "
     "oil lantern, looking thoughtfully at the far horizon. Bright full moon, soft blue moonlight, warm lantern glow on "
     "the character."),
    ("down-up-river", ["src/ref_down.png", "src/ref_up.png", "src/sty_river.png"],
     "By a river at sunset, the character from image 0 sits calmly on the grassy bank, looking at the water. "
     "A little behind, the character from image 1 stands quietly with its hands in its lap, gazing at the orange sky. "
     "Golden reflections on the river, reeds swaying."),
]
V3_TAIL = (" Use each character exactly as drawn in its reference image, same shape, colors, face and outfit. "
           "Paint the whole scene in the same 2D painted storybook illustration style, colors and light as the last "
           "reference image, not 3D render. Cinematic composition, wide 16:9. No text, no letters, no numbers, no speech bubbles.")


# 4차 시험(12-02 밤): 장면 글을 원하는 모습으로 고침 — 붓 칠 2D 화풍, 두 다리 두 발, 소품은 하나(개수 · 손 위치),
# 다친 · 지친 말 없음. 같은 장면 넷을 첨부만 바꿔 비교한다.
#   v4a = 옛 기준 그림(ref_*_v1) · v4b = 사용자가 뽑은 2D 기준 그림(ref_*) · v4c = 큰 모델(klein-9b) 한 장, v4b 첫 장면
V4 = [   # (이름, 캐릭터 첨부, 화풍 그림, 장면 글)
    ("down-dusk", ["down"], "sty_sunset",
     "The character from image 0 sits on a wooden crate at dusk with both feet resting on the ground, holding one warm "
     "mug of tea in both hands in front of its chest, looking calmly at a flat green tent lying on the grass in front of it. "
     "Far behind, a brick factory with two chimneys sends a thin line of smoke into an orange evening sky. "
     "Warm low sunlight from the left, long soft shadows."),
    ("up-dawn", ["up"], "sty_day",
     "The character from image 0 runs joyfully up a grassy hill at sunrise on its two legs, holding one small red flag "
     "high in its right hand while its left arm swings at its side. In the valley behind, a brick factory with two "
     "chimneys puffs white smoke into a bright golden morning sky. Low camera angle, warm backlight."),
    ("mid-moon", ["mid"], "sty_moon",
     "The character from image 0 walks slowly on its two orange feet along a winding path on a moonlit hill at night, "
     "holding one small glowing oil lantern in its right wing, looking thoughtfully at the far horizon. Bright full moon, "
     "soft blue moonlight, warm lantern glow on the character."),
    ("down-up-river", ["down", "up"], "sty_river",
     "By a river at sunset, the character from image 0 sits calmly on the grassy bank with both feet on the grass, looking "
     "at the water. A little behind, the character from image 1 stands on its two legs with its arms relaxed at its sides, "
     "smiling softly at the orange sky. Neither holds anything. Golden reflections on the river, reeds swaying."),
]
V4_TAIL = (" Each character keeps exactly the shape, colors, face and outfit of its reference image. "
           "The whole picture is a 2D watercolor and gouache storybook painting in the colors and light of the last "
           "reference image: shapes are separated only by color and soft shading, every surface is painted with flat "
           "areas and visible brush strokes, matte like paper. Cinematic composition, wide 16:9. "
           "No text, no letters, no numbers, no speech bubbles.")


# 5차 시험(12-02 밤): 기준 그림 = 상승이 불꽃 머리(모자 · 목수건 없음, 허리띠) · 분석이 별 없는 풀색 모자 · 하락이 그대로.
# 장면 = 전장의 장소 · 소품(모래주머니 진지 · 참호 · 작전 천막 · 끊어진 다리). 무기 · 폭발 · 부상 · 실제 나라 표지 없음.
#   v5 = klein-4b 장면 넷 × 씨앗 둘(약 600) · v5c = klein-9b 첫 장면 한 장(약 1,500)
V5 = [
    ("up-hill", ["up"], "sty_day",
     "On top of a grassy hill, the character from image 0 stands on its two legs behind a low wall of stacked sandbags, "
     "cheering with its mouth wide open and raising one small red flag high in its right hand. Below the hill spreads a "
     "wide battlefield plain: rows of small canvas tents, a long line of wooden supply carts climbing a dirt road, and "
     "distant clouds of dust. Bright morning sun."),
    ("down-trench", ["down"], "sty_rain",
     "In a muddy trench lined with wooden planks under steady rain, the character from image 0 stands on its two feet "
     "and calmly lifts one sandbag with both hands to rebuild a low, slumped wall of sandbags. Puddles on the trench "
     "floor, a grey rainy sky, a few empty wooden crates stacked in the corner."),
    ("mid-tent", ["mid"], "sty_night",
     "Inside a canvas command tent at night, the character from image 0 stands on its two orange feet on a wooden stool "
     "beside a large table covered by a paper map of hills and rivers, pushing one small wooden marker block across "
     "the map with its right wing. One oil lamp hangs above the table and lights the map warmly. Through the open tent "
     "flap, a searchlight beam sweeps the dark sky."),
    ("down-up-bridge", ["down", "up"], "sty_wind",
     "On a windy day at a river crossing, a narrow wooden bridge is broken in the middle. On the near bank the character "
     "from image 0 stands on its two feet studying the gap with a calm face, and beside it the character from image 1 "
     "stands on its two legs pointing eagerly across the water with one arm. A few wooden supply crates are stacked "
     "on the bank. Grass and reeds bend in the wind."),
]


def v4_jobs(which):
    if which.startswith("v5"):
        rows, suffix = (V5[:1] if which == "v5c" else V5), ""
    else:
        rows, suffix = (V4[:1] if which == "v4c" else V4), ("_v1" if which == "v4a" else "")
    return [(key, [f"src/ref_{c}{suffix}.png" for c in chars] + [f"src/{sty}.png"], text)
            for key, chars, sty, text in rows]


# 6차 시험(12-03 사용자): 사용자가 좋은 모델로 뽑은 바탕 그림(cells/src/base_*.png)을 디테일만 고친다.
# 지시 12개(바탕 셋 × 강도 넷) × 첨부 두 방식(A = 바탕만 · B = 바탕 + 캐릭터 기준 그림). 문서 = 비공개 전장-첨부-그림-프롬프트.md 4절.
LOOK = {
    "up": "the orange flame-haired character with round yellow glasses and a short navy vest",
    "down": "the blue character with big floppy ears, a blue neckerchief and a small brown backpack",
    "mid": "the round yellow chick with a green cap and an orange feather tuft",
}
V6 = [   # (번호, 바탕, 주인공, 강도, 더하는 캐릭터, 바꿀 것)
    ("U1", "up", "up", 1, None, "turn the midday light into sunset: the sky glows from orange to purple, the sun is low and long shadows lie across the grass"),
    ("U2", "up", "up", 2, None, "replace the red flag stuck in the ground with one plain wooden crate standing in the same spot, so there is no flag anymore"),
    ("U3", "up", "up", 3, None, "the character raises both arms high above its head and cheers with its mouth wide open, still standing on its two feet"),
    ("U4", "up", "up", 4, "down", "add {who}, small in the distance on the right, walking up the hill from below"),
    ("D1", "down", "down", 1, None, "make it rain: steady rain streaks, puddles on the trench floor and a darker grey sky"),
    ("D2", "down", "down", 2, None, "replace the unlit lantern on top of the sandbags with one steaming mug in the same spot, so there is no lantern anymore"),
    ("D3", "down", "down", 3, None, "the character steps away from the wall and stretches both arms up over its head, eyes open and smiling, standing on its two feet"),
    ("D4", "down", "down", 4, None, "move the scene from the trench to a windy riverbank in front of a broken wooden bridge, with reeds bending in the wind"),
    ("M1", "mid", "mid", 1, None, "make it late night: stars and a dark sky through the open tent flap, and one lit candle on the table casting warm light on the map"),
    ("M2", "mid", "mid", 2, None, "place exactly three small red pin flags on the map"),
    ("M3", "mid", "mid", 3, None, "the chick raises its right wing to point at one spot on the map and tilts its head; it has wings, not hands, and stands on its two orange feet"),
    ("M4", "mid", "mid", 4, "up", "add {who}, stepping into the tent through the open flap on the right"),
]
V6_STYLE = ("Keep the soft 2D watercolor and gouache storybook painting style of image 0: flat brushed color areas, "
            "no black outlines, no 3D gloss. No text, no letters, no numbers.")


def v6_jobs(only=None):
    """(이름, 첨부 파일들, 프롬프트) — A · B 두 방식. only = 번호 목록(올려 시험할 것만)."""
    jobs = []
    for key, base, hero, lv, extra_char, change in V6:
        if only and key not in only:
            continue
        for mode in ("A", "B"):
            files = [f"src/base_{base}.png"]
            who = LOOK.get(extra_char or "", "")
            if mode == "B":
                files.append(f"src/ref_{hero}.png")
                if extra_char:
                    files.append(f"src/ref_{extra_char}.png")
                    who += " from image 2"
            text = change.format(who=who)
            if lv <= 2:
                head = "Keep image 0 exactly as it is and change only one thing: "
                keep = " Everything else stays the same: the character's look, pose, position and size, and the composition."
            elif lv == 3:
                head = "Keep image 0 as it is and change only the character's pose and expression: "
                keep = " The character's look, position and size, the background and the composition stay the same."
            else:
                head = "Use image 0 as the base and change only this: "
                keep = (" Keep " + LOOK[hero] + " exactly as in image 0: same look, pose, position and size.")
            if mode == "B":
                keep += f" Image 1 shows exactly how {LOOK[hero]} looks; keep the character matching image 1."
            jobs.append((f"{key}{mode}", files, head + text + "." + keep + " " + V6_STYLE))
    return jobs


# 7차 시험(12-03): 두 캐릭터 바탕(주인공 앞 크게 · 조연 뒤 작게) — B 방식만(바탕 + 주인공 기준 그림 + 조연 기준 그림).
V7 = [   # (번호, 바탕, 주인공, 조연, 종류, 바꿀 것)
    ("UD1", "up_down", "up", "down", "light", "turn the midday light into sunset: the sky glows from orange to purple and long shadows lie across the grass"),
    ("UD2", "up_down", "up", "down", "hero", "it raises both arms high above its head and cheers with its mouth wide open"),
    ("UD3", "up_down", "up", "down", "support", "it claps its two hands together in front of its chest and smiles"),
    ("UD4", "up_down", "up", "down", "both", "the orange character turns toward the blue character and waves one arm at it, and the blue character waves one arm back"),
    ("DM1", "down_mid", "down", "mid", "light", "make it rain: steady rain streaks, puddles on the trench floor and a darker grey sky"),
    ("DM2", "down_mid", "down", "mid", "hero", "it steps away from the wall and stretches both arms up over its head, eyes open and smiling"),
    ("DM3", "down_mid", "down", "mid", "support", "it raises one wing and waves it in greeting"),
    ("DM4", "down_mid", "down", "mid", "both", "the blue character turns its head to look at the chick and smiles, and the chick spreads both wings wide as if explaining something"),
    ("MU1", "mid_up", "mid", "up", "light", "make it late night: stars and a dark sky through the open tent flap, and one lit candle on the table casting warm light on the map"),
    ("MU2", "mid_up", "mid", "up", "hero", "it spreads both wings wide open upward"),
    ("MU3", "mid_up", "mid", "up", "support", "it raises both arms high above its head and cheers with its mouth wide open"),
    ("MU4", "mid_up", "mid", "up", "both", "the chick turns its head to look at the orange character, and the orange character waves one arm at the chick"),
]


def v7_jobs():
    jobs = []
    for key, base, hero, sup, kind, change in V7:
        H, S = LOOK[hero], LOOK[sup]
        if kind == "light":
            head = f"Keep image 0 exactly as it is and change only one thing: {change}."
            keep = " Everything else stays the same: both characters' look, pose, position and size, and the composition."
        elif kind == "hero":
            head = f"Keep image 0 as it is and change only the pose of {H} in the front: {change}."
            keep = f" {S[0].upper() + S[1:]} in the back stays exactly the same: same look, pose, position and size. The background and composition stay the same."
        elif kind == "support":
            head = f"Keep image 0 as it is and change only the pose of {S} in the back: {change}."
            keep = f" {H[0].upper() + H[1:]} in the front stays exactly the same: same look, pose, position and size. The background and composition stay the same."
        else:
            head = f"Keep image 0 as it is and change only the two characters' poses: {change}."
            keep = " Both characters keep their look, position and size; the background and composition stay the same."
        keep += (f" Image 1 shows exactly how {H} looks and image 2 shows exactly how {S} looks;"
                 " keep each character matching its own image and do not mix their colors or outfits.")
        jobs.append((key, [f"src/base2_{base}.png", f"src/ref_{hero}.png", f"src/ref_{sup}.png"], head + keep + " " + V6_STYLE))
    jobs += [j for j in v6_jobs(["M4"]) if j[0] == "M4B"]   # 6차 서버 오류 한 장 다시
    return jobs


# 8차 시험(12-03): 극적인 바탕(강도 3) 고치기 — B 방식. 보는 것 = 안전 필터 · 공중 자세 · 기울어진 화면 · 섬광이 살아남나 · 랜드마크 더하기 · 기준 그림 좌우 뒤집기 영향.
V8 = [   # (번호, 바탕 파일, 주인공, 조연, 종류, 바꿀 것)
    ("D3a", "base_D3_1", "down", None, "light", "make it pour with rain: heavy rain streaks across the whole scene and the sky even darker grey"),
    ("D3b", "base_D3_1", "down", None, "light", "make the dust cloud and smoke much thicker and darker, filling more of the sky"),
    ("D3c", "base_D3_1", "down", None, "add", "add, far away on the horizon behind the dust, the small dark silhouette of a factory with two tall chimneys"),
    ("D3d", "base_D3_1", "down", None, "light", "make it late evening twilight: deep blue dusk sky, the white flash now the only bright light"),
    ("U3a", "base_U3_1", "up", None, "light", "turn it into sunset: the sky glows deep orange and purple, the sun low on the horizon"),
    ("U3b", "base_U3_1", "up", None, "light", "make it night: dark blue starry sky, the fireworks now the brightest light in the scene"),
    ("U3c", "base_U3_1", "up", None, "add", "add, far below on the ground near the river, the small silhouette of a factory with two tall chimneys"),
    ("U3d", "base_U3_1", "up", None, "prop", "replace the fireworks with one big red signal flare rising on a smoke trail, so there are no fireworks anymore"),
    ("S1a", "base_S1_1", "up", "down", "light", "make it night: dark blue starry sky with golden fireworks bursting above the hill"),
    ("S1b", "base_S1_1", "up", "down", "prop", "replace the flower petals in the air with white and gold paper confetti"),
    ("S1c", "base_S1_1", "up", "down", "add", "add, far away on the horizon behind the hill, the small silhouette of a factory with two tall chimneys"),
    ("S1m", "base_S1_1", "up", "down", "light", "make it night: dark blue starry sky with golden fireworks bursting above the hill"),   # = S1a, 기준 그림 좌우 뒤집어 첨부
]


def v8_jobs():
    jobs = []
    for key, base, hero, sup, kind, change in V8:
        H = LOOK[hero]
        files = [f"src/{base}.png", f"src/ref_{hero}.png"] + ([f"src/ref_{sup}.png"] if sup else [])
        if kind == "light":
            head = f"Keep image 0 exactly as it is and change only the light and weather: {change}."
        elif kind == "prop":
            head = f"Keep image 0 exactly as it is and change only one thing: {change}."
        else:
            head = f"Keep image 0 exactly as it is and add only one thing: {change}."
        keep = " Everything else stays the same: the characters' look, pose, position and size, the camera angle and the composition."
        keep += f" Image 1 shows exactly how {H} looks; keep the character matching image 1."
        if sup:
            keep += f" Image 2 shows exactly how {LOOK[sup]} looks; keep that character matching image 2 and do not mix the two characters' colors or outfits."
        jobs.append((key, files, head + keep + " " + V6_STYLE, key.endswith("m")))
    return jobs


# 9차(12-07): 새 바탕 카드 44장 안전 필터 확인 — 바탕마다 빛만 바꾸는 고치기 한 번(klein-4b, 약 3,300 뉴런).
# 위험 카드만 = 탈것 · 무기 · 물놀이 · 찡그림 · 재난. 걸리면 그 카드는 valid 로 넣지 않는다.
V9 = ("F02 F04 F06 F14 F16 F17 F18 J02 J03 J04 J10 J13 J17 J18 J19 J21 J23 J26 "
      "C02 C04 C06 C07 C08 C12 C13 C16 C19 C21 X02 X03 X04 X05 X06 X07 X08 X09 X10 X11 X12 "
      "V02 V03 V05 V07 B01").split()
V9_CAST = {"F": ("up", None), "J": ("up", None), "C": ("down", None), "X": ("down", None),
           "V": ("up", "down"), "B": ("down", "up"), "M": ("mid", None)}


def v9_jobs(cards=None):
    """cards = 확인할 카드(없으면 V9 46장). V9 밖 카드도 바탕 파일만 있으면 확인한다(12-08 나머지 68장)."""
    jobs = []
    for card in cards or V9:
        hero, sup = V9_CAST[card[0]]
        files = [f"src/base_{card}.webp", f"src/ref_{hero}.png"] + ([f"src/ref_{sup}.png"] if sup else [])
        text = ("Keep image 0 exactly as it is and change only the light: make it warm late-afternoon golden light."
                " Everything else stays the same: the characters' look, pose, position and size, the camera angle and the composition."
                f" Image 1 shows exactly how {LOOK[hero]} looks; keep the character matching image 1.")
        if sup:
            text += f" Image 2 shows exactly how {LOOK[sup]} looks; keep that character matching image 2 and do not mix the two characters' colors or outfits."
        jobs.append((card, files, text + " " + V6_STYLE, False))
    return jobs


# 9차 b(12-07): v9 에서 걸린 12장 — 바탕 한 장만, 가장 짧은 문장, 같은 씨앗(1). 단어 탓인지 그림 탓인지 가린다(약 900 뉴런).
V9B = "J03 C04 C07 C21 X03 X04 X06 X08 X09 X12 V03 V05".split()


def v9b_jobs():
    text = "Keep this image exactly as it is and make it very slightly brighter."
    return [(card, [f"src/base_{card}.webp"], text, False) for card in V9B]


def ref_bytes(name, mirror=False):
    im = Image.open(os.path.join(CELLS, name)).convert("RGBA")
    if mirror and name.startswith("src/ref_"):
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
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


# NVIDIA Build 무료 그림 모델(12-04) — Workers AI 뉴런을 쓰지 않는 시험 몫. 약관상 시험 전용(운영 배너 · 일지에 쓰지 않음).
# 문서상 미리 보기 API 는 예시 그림(example_id)만 받는다고 적혀 있어, 우리 그림(base64)이 들어가는지가 첫 확인 거리.
# qwen 주소는 문서에서 못 찾아 추정 — 404 면 로그에 남고 다음 모델로 넘어간다.
NV_BASE = "https://ai.api.nvidia.com/v1/genai/"
NV_MODELS = {   # 짧은 이름 → (주소 끝, 첨부 방식) — list = 그림 여러 장 목록, one = 바탕 한 장만
    "klein3": ("black-forest-labs/flux-3-image-klein", "list"),
    "kontext": ("black-forest-labs/flux.1-kontext-dev", "one"),
    "qwen": ("qwen/qwen-image-edit", "one"),   # 12-04 404 — 주소 모름
}


def nv_uri(b):
    """PNG 바이트 → JPEG data URI (요청 크기를 줄인다)."""
    buf = io.BytesIO()
    Image.open(io.BytesIO(b)).convert("RGB").save(buf, "JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def run_nv(name, prompt, seed, refs, key):
    path, how = NV_MODELS[name]
    uris = [nv_uri(b) for b in refs]
    if how == "list":
        body = {"prompt": prompt[:2000], "mode": "i2i", "image": uris,   # 서버 답(12-04): mode = t2i · i2i, seed 칸 없음
                "width": W, "height": H, "steps": 16}
    else:   # 바탕 한 장 — 캐릭터 기준 그림은 못 붙인다(글로만 유지)
        body = {"prompt": prompt, "image": uris[0], "aspect_ratio": "match_input_image",
                "steps": 30, "cfg_scale": 3.5}   # seed 칸 없음(12-04 서버 답)
    r = requests.post(NV_BASE + path, headers={"Authorization": f"Bearer {key}", "Accept": "application/json"},
                      json=body, timeout=300)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
    art = (r.json().get("artifacts") or [{}])[0]
    if art.get("finishReason") not in (None, "SUCCESS") or not art.get("base64"):
        raise RuntimeError(f"그림 없음: {art.get('finishReason')}")
    return base64.b64decode(art["base64"])


def main_nv(a):
    """8차 장면(v8)을 NVIDIA 모델로 — 결과는 output/scene-test/v8-nv/{모델}/{번호}.webp + log.json.
    --probe = 모델마다 첫 장(D3a) 한 장만: 우리 그림을 받는지부터 본다."""
    key = os.environ.get("NVIDIA_API_KEY", "").strip()
    if not key:
        sys.exit("NVIDIA_API_KEY 가 없습니다 (GitHub Secrets).")
    names = [m.strip() for m in a.nv_models.split(",") if m.strip() in NV_MODELS]
    jobs = v8_jobs()[:1] if a.probe else v8_jobs()
    log = []
    for name in names:
        out = os.path.join(OUT, "v8-nv", name)
        os.makedirs(out, exist_ok=True)
        fails = 0
        for key_, files, text, mirror in jobs:
            refs = [ref_bytes(n, mirror) for n in files]
            t = time.time()
            row = {"set": "v8-nv", "model": name, "scene": key_, "refs": files if NV_MODELS[name][1] == "list" else files[:1], "mirror": mirror}
            try:
                raw = run_nv(name, text, 1, refs, key)
                Image.open(io.BytesIO(raw)).convert("RGB").save(os.path.join(out, f"{key_}.webp"), quality=88)
                row.update(ok=True, sec=round(time.time() - t, 1))
                fails = 0
            except Exception as e:
                row.update(ok=False, err=str(e)[:300], sec=round(time.time() - t, 1))
                fails += 1
            print(json.dumps(row, ensure_ascii=False))
            log.append(row)
            if fails >= 2 and not any(r["ok"] for r in log if r["model"] == name):   # 처음부터 두 번 연달아 실패 = 이 모델은 그만
                print(f"[그만] {name}: 처음 두 장 실패")
                break
    os.makedirs(os.path.join(OUT, "v8-nv"), exist_ok=True)
    json.dump(log, open(os.path.join(OUT, "v8-nv", "log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="klein-4b,klein-9b")
    ap.add_argument("--seeds", type=int, default=2)
    ap.add_argument("--set", default="v1", choices=["v1", "v2", "v3", "v4a", "v4b", "v4c", "v5", "v5c", "v6", "v6-9b", "v6-dev", "v7", "v8", "v8-nv", "v9", "v9b"])
    ap.add_argument("--only", default="", help="(v6) 번호만, 쉼표 — 예: U3,M4")
    ap.add_argument("--nv-models", default="klein3,qwen,kontext", help="(v8-nv) " + ", ".join(NV_MODELS))
    ap.add_argument("--probe", action="store_true", help="(v8-nv) 모델마다 한 장만")
    ap.add_argument("--seed-list", default="1", help="(v9) 씨앗들, 쉼표 — 예: 2,3,4 (필터가 씨앗 따라 막는지 볼 때)")
    ap.add_argument("--small", action="store_true", help="(v8 · v9 · v9b) 작게 돌리기 — 8장 이하면 사용량을 못 읽어도 돌림")
    a = ap.parse_args()
    if a.set == "v8-nv":
        return main_nv(a)
    account, token = os.environ.get("CF_ACCOUNT_ID", "").strip(), os.environ.get("CF_AI_TOKEN", "").strip()
    if not account or not token:
        sys.exit("CF_ACCOUNT_ID · CF_AI_TOKEN 이 없습니다 (GitHub Secrets).")
    if a.set not in ("v8", "v9", "v9b"):   # 그 밖의 세트도 어제 넘침 · 오늘 몫 넘김이면 멈춤(이번 어림은 0 으로 셈)
        CU.check(0)
    log = []
    if a.set in ("v8", "v9", "v9b"):   # 8차: 극적인 바탕 고치기 klein-4b 12장(약 1,100) · 9차: 새 바탕 44장 안전 필터 확인(약 3,300) · 9b: 걸린 12장 짧은 문장(약 900)
        model_id, extra, _ = MODELS["klein-4b"]
        out = os.path.join(OUT, a.set)
        os.makedirs(out, exist_ok=True)
        only = [k.strip().upper() for k in a.only.split(",") if k.strip()]   # (v9) 다시 뽑은 카드만 다시 확인할 때
        seeds = [int(x) for x in a.seed_list.split(",") if x.strip()] if a.set == "v9" else [1]
        jobs = v9_jobs(only or None) if a.set == "v9" else {"v8": v8_jobs, "v9b": v9b_jobs}[a.set]()
        n = sum(1 for j in jobs if not only or j[0] in only) * len(seeds)
        CU.check(n * CU.PER_IMAGE["klein-4b"], small=n if a.small else 0)   # 넘칠 것 같거나 사용량을 못 읽으면 여기서 멈춤(작게 돌리기 = 8장 이하면 못 읽어도 돌림)
        for (key, files, text, mirror), seed in [(j, sd) for j in jobs for sd in seeds]:
            if only and key not in only:
                continue
            refs = [ref_bytes(n, mirror) for n in files]
            t = time.time()
            row = {"set": a.set, "scene": key, "seed": seed, "refs": files, "mirror": mirror}
            try:
                raw = run(model_id, extra, text, seed, refs, account, token)
                Image.open(io.BytesIO(raw)).convert("RGB").save(os.path.join(out, f"{key}.webp" if seed == 1 else f"{key}-{seed}.webp"), quality=88)
                row.update(ok=True, sec=round(time.time() - t, 1))
            except Exception as e:
                row.update(ok=False, err=str(e)[:300], sec=round(time.time() - t, 1))
            print(json.dumps(row, ensure_ascii=False))
            log.append(row)
        json.dump(log, open(os.path.join(out, "log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return
    if a.set == "v7":   # 7차: 두 캐릭터 바탕 고치기 klein-4b 12장 + M4B 다시(약 1,400)
        model_id, extra, _ = MODELS["klein-4b"]
        out = os.path.join(OUT, "v7")
        os.makedirs(out, exist_ok=True)
        for key, files, text in v7_jobs():
            refs = [ref_bytes(n) for n in files]
            t = time.time()
            row = {"set": "v7", "scene": key, "refs": files}
            try:
                raw = run(model_id, extra, text, 1, refs, account, token)
                Image.open(io.BytesIO(raw)).convert("RGB").save(os.path.join(out, f"{key}.webp"), quality=88)
                row.update(ok=True, sec=round(time.time() - t, 1))
            except Exception as e:
                row.update(ok=False, err=str(e)[:300], sec=round(time.time() - t, 1))
            print(json.dumps(row, ensure_ascii=False))
            log.append(row)
        json.dump(log, open(os.path.join(out, "log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return
    if a.set.startswith("v6"):   # 6차: 바탕 고치기 — v6 = klein-4b 24장(약 2,000) · v6-9b · v6-dev = --only 번호만(A · B 두 장씩)
        name = {"v6": "klein-4b", "v6-9b": "klein-9b", "v6-dev": "dev"}[a.set]
        model_id, extra, _ = MODELS[name]
        only = [k.strip().upper() for k in a.only.split(",") if k.strip()]
        if a.set != "v6" and not (1 <= len(only) <= 2):
            sys.exit("v6-9b · v6-dev 는 --only 로 번호 하나 · 둘만 (한 장 1,400 ~ 4,500 뉴런)")
        out = os.path.join(OUT, a.set)
        os.makedirs(out, exist_ok=True)
        for key, files, text in v6_jobs(only or None):
            refs = [ref_bytes(n) for n in files]
            t = time.time()
            row = {"set": a.set, "scene": key, "refs": files}
            try:
                raw = run(model_id, extra, text, 1, refs, account, token)
                Image.open(io.BytesIO(raw)).convert("RGB").save(os.path.join(out, f"{key}.webp"), quality=88)
                row.update(ok=True, sec=round(time.time() - t, 1))
            except Exception as e:
                row.update(ok=False, err=str(e)[:300], sec=round(time.time() - t, 1))
            print(json.dumps(row, ensure_ascii=False))
            log.append(row)
        json.dump(log, open(os.path.join(out, "log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return
    if a.set != "v1":   # v2 · v3 = klein-4b 장면 넷 × 씨앗 셋(약 900) · v4a · v4b = 넷 × 둘(약 600) · v4c = klein-9b 한 장(약 1,500)
        model_id, extra, _ = MODELS["klein-9b" if a.set in ("v4c", "v5c") else "klein-4b"]
        if a.set[:2] in ("v4", "v5"):
            scenes, tail, seeds = v4_jobs(a.set), V4_TAIL, (1 if a.set in ("v4c", "v5c") else min(a.seeds, 2))
        else:
            scenes, tail = (V2, V2_TAIL) if a.set == "v2" else (V3, V3_TAIL)
            seeds = min(a.seeds, 3)
        out = os.path.join(OUT, a.set)
        os.makedirs(out, exist_ok=True)
        for key, files, text in scenes:
            refs = [ref_bytes(n) for n in files]
            for seed in range(1, seeds + 1):
                t = time.time()
                row = {"set": a.set, "scene": key, "seed": seed}
                try:
                    raw = run(model_id, extra, text + tail, seed, refs, account, token)
                    Image.open(io.BytesIO(raw)).convert("RGB").save(os.path.join(out, f"{key}-{seed}.webp"), quality=88)
                    row.update(ok=True, sec=round(time.time() - t, 1))
                except Exception as e:
                    row.update(ok=False, err=str(e)[:300], sec=round(time.time() - t, 1))
                print(json.dumps(row, ensure_ascii=False))
                log.append(row)
        json.dump(log, open(os.path.join(out, "log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return
    refs = [ref_bytes(n) for n in REFS]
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
