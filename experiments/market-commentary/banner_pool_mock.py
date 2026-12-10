"""시황 배너 — 미리 만든 그림 묶음 시안 (12-10).

    python experiments/market-commentary/banner_pool_mock.py [--src <사진 폴더>]

- 사용자가 만든 샘플 사진 5장(output/banner-pool/src/1~5.png)에 운영 배너와 같은 글자 얹기(banner.compose)를 그대로 씌운다.
- 그림 하나 = 분류 하나(시장 × 분위기 5단계). 그 분류의 문구만 얹고, 분위기별로 묶어 보인다(샘플 없는 분위기 = `아직 샘플 없음`).
- 글 = 보기용으로 손으로 쓴 제목 · 시장 요약(숫자 없음, 특정 종목 없음). AI 0.
- 출력 = output/banner-pool/*.webp · output/mock_banner_pool.html
"""
import argparse
import html
import os
import shutil
import sys

from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import banner as B  # noqa: E402

OUT = os.path.join(BASE, "output")
POOL = os.path.join(OUT, "banner-pool")
SRC = os.path.join(POOL, "src")

PHOTOS = [   # (파일, 시장, 분위기, 빛, 장면) — 그림 하나 = 분류 하나(시장 × 분위기 5단계), 글은 그 분류 문구만
    ("1.png", "미국", "up", "dusk", "금융가 거리"),
    ("2.png", "한국", "strong_up", "bright", "반도체 클린룸"),
    ("3.png", "미국", "plunge", "night", "저녁 거래실"),
    ("4.png", "한국", "down", "overcast", "컨테이너 항구"),
    ("5.png", "한국", "up", "dusk", "쇼핑 거리"),
    ("6.png", "미국", "flat", "overcast", "강 건너 도시 전경 · 16:9"),
    ("7.png", "한국", "flat", "overcast", "안개 낀 교차로 · 내려다보기 · 2.4 : 1"),
    ("8.png", "미국", "down", "overcast", "빌딩 숲 · 올려다보기 · 2.4 : 1"),
    ("9.png", "한국", "down", "overcast", "물류창고 · 실내 · 2.4 : 1"),
    ("10.png", "한국", "down", "overcast", "공장 단지 · 바로 위 · 2.4 : 1"),
]
# 빛 → 왼쪽 어둡게(SHADE). 12-10 사용자: 맑은 아침만 필요, 저녁(급락) · 흐림 · 해 질 녘은 없어도 된다
LIGHT = {"bright": ("맑은 아침", True), "dusk": ("해 질 녘", False),
         "overcast": ("흐림", False), "night": ("저녁", False)}
MOODS = ["strong_up", "up", "flat", "down", "plunge"]
TEXTS = {   # 분위기 → (이름, 배너 글) — 보기용, 숫자 · 특정 종목 없음
    "strong_up": ("큰 오름", {"titles": [["반도체가 끌어올린", "강한 반등"]],
                            "keys": ["반도체 실적 기대", "금리 인하 기대", "외국인 매수"]}),
    "up": ("오름", {"titles": [["실적 기대 속", "완만한 상승"]],
                   "keys": ["기술주 강세", "소비 지표 개선", "거래 늘어남"]}),
    "flat": ("보합", {"titles": [["방향 찾는 증시", "관망 속 보합"]],
                     "keys": ["고용 지표 대기", "업종 엇갈림", "거래 줄어듦"]}),
    "down": ("내림", {"titles": [["금리 부담에", "기술주 약세"]],
                     "keys": ["국채 금리 상승", "차익 실현", "환율 부담"]}),
    "plunge": ("급락", {"titles": [["공포 번진 증시", "큰 폭 급락"]],
                       "keys": ["경기 둔화 우려", "기술주 매도", "변동성 급등"]}),
}


def build(src_dir):
    os.makedirs(SRC, exist_ok=True)
    if src_dir:
        for f, *_ in PHOTOS:
            shutil.copyfile(os.path.join(src_dir, f), os.path.join(SRC, f))
    for f in os.listdir(POOL):   # 옛 시안(사진 × 문구 셋) 파일 정리
        if f.endswith(".webp"):
            os.remove(os.path.join(POOL, f))
    groups = {m: [] for m in MOODS}
    for i, (f, market, mood, light, scene) in enumerate(PHOTOS, 1):
        light_name, shade = LIGHT[light]
        name = f"{scene} ({light_name}{'' if shade else ' · 왼쪽 어둡게 없음'})"
        im = B.compose(Image.open(os.path.join(SRC, f)).convert("RGB"), {"mood": mood}, TEXTS[mood][1],
                       shade_max=B.SHADE_MAX if shade else 0,
                       # 12-10 사용자: 강조 제목 뒤 그림자 50% 투명하게(200 → 100) — 주황(큰 오름 · 오름) · 보라(보합)는 모두,
                       # 파랑(내림 · 급락)은 흐림 그림만
                       # 해 질 녘은 25%만 투명하게(200 → 150) — 밝은 바탕에 주황 글씨가 묻혀서
                       emph_glow=(B.EMPH_GLOW * 3 // 4 if light == "dusk" else
                                  B.EMPH_GLOW // 2 if mood in ("strong_up", "up", "flat") or light == "overcast" else B.EMPH_GLOW))
        ref = f"banner-pool/{i}-{'us' if market == '미국' else 'kr'}-{mood}.webp"
        im.save(os.path.join(OUT, ref), "WEBP", quality=80, method=6)
        groups[mood].append(f'<figure><figcaption>{market} · {html.escape(name)} '
                            f'<a class="raw" href="banner-pool/src/{f}">원본</a></figcaption><img src="{ref}" alt="AI 생성 이미지"></figure>')
    rows = []
    for m in MOODS:
        body = "".join(groups[m]) or '<p class="none">아직 샘플 없음</p>'
        rows.append(f'<section><h2>{TEXTS[m][0]}</h2><div class="grid">{body}</div></section>')
    page = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>시황 배너 — 미리 만든 그림 시안</title>
<style>
body{{margin:0;padding:24px 16px 60px;font-family:'Noto Sans KR',sans-serif;color:#111;background:#fff}}
h1{{font-size:22px;margin:0 0 6px}} .lead{{color:#555;font-size:14px;line-height:1.6;margin:0 0 28px}}
section{{margin:0 0 36px}} h2{{font-size:17px;margin:0 0 4px;display:inline-block}}
.raw{{font-size:13px;color:#2563eb;margin-left:10px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:16px;margin-top:10px}}
figure{{margin:0}} figcaption{{font-size:14px;margin:0 0 6px}}
.none{{color:#888;font-size:14px;margin:6px 0 0}}
img{{width:100%;display:block}}
</style></head><body>
<h1>시황 배너 — 미리 만든 그림 시안</h1>
<p class="lead">샘플 사진 5장에 운영 배너와 같은 글자 얹기를 씌웠습니다. 그림 하나 = 분류 하나(시장 × 분위기 5단계), 그 분류의 문구만 얹습니다. 왼쪽 어둡게는 맑은 아침 그림에만 씁니다. 2.4 : 1 그림은 잘리지 않고 전부 보입니다.<br>
배너는 900 × 374 로 나가며, 사진은 왼쪽 위 기준으로 놓여 아래쪽 약 20%와 오른쪽 끝이 잘립니다. 제목 · 요약은 보기용 글입니다.</p>
{"".join(rows)}
</body></html>"""
    with open(os.path.join(OUT, "mock_banner_pool.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"[pool] output/mock_banner_pool.html · {len(PHOTOS)}장")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", help="샘플 사진 1~10.png 가 든 폴더 (한 번 복사하면 다음부터 생략)")
    build(ap.parse_args().src)
