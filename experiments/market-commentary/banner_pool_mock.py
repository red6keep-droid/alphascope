"""시황 배너 — 미리 만든 그림 묶음 시안 (12-10).

    python experiments/market-commentary/banner_pool_mock.py

- 운영 묶음(static/pool, pool.json)에 운영 배너와 같은 글자 얹기(banner.compose + pool_style)를 그대로 씌운다.
- 그림 하나 = 분류 하나(시장 × 분위기 5단계). 그 분류의 문구만 얹고, 분위기별로 묶어 보인다.
- 글 = 보기용으로 손으로 쓴 제목 · 시장 요약(숫자 없음, 특정 종목 없음). AI 0.
- 출력 = output/banner-pool/*.webp · output/mock_banner_pool.html
"""
import html
import os
import sys

from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import banner as B  # noqa: E402

OUT = os.path.join(BASE, "output")
POOL = os.path.join(OUT, "banner-pool")
SRC = os.path.join(POOL, "src")

# 빛 → 왼쪽 어둡게(SHADE). 12-10 사용자: 맑은 아침만 필요, 저녁(급락) · 흐림 · 해 질 녘은 없어도 된다
LIGHT = {"bright": ("맑은 아침", True), "dusk": ("해 질 녘", False),
         "overcast": ("흐림", False), "night": ("저녁", False)}
SUBJ_KO = {"finance": "금융", "corporate": "기업", "industry": "산업", "tech": "기술", "consumer": "소비", "logistics": "물류", "city": "도시"}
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


def build(src_dir=None):
    for f in os.listdir(POOL):   # 옛 시안 파일 정리
        if f.endswith(".webp"):
            os.remove(os.path.join(POOL, f))
    groups = {m: [] for m in MOODS}
    for p in B.load_pool():   # 운영과 같은 묶음 · 같은 글자 처리(banner.pool_style)
        mood = p["mood"]
        light_name, shade = LIGHT[p["light"]]
        name = f"{p['scene']} ({light_name}{'' if shade else ' · 왼쪽 어둡게 없음'})"
        im = B.compose(Image.open(os.path.join(B.POOL_DIR, p["file"])).convert("RGB"), {"mood": mood}, TEXTS[mood][1],
                       **B.pool_style(p, mood))
        ref = "banner-pool/" + p["file"]
        im.save(os.path.join(OUT, ref), "WEBP", quality=80, method=6)
        market = "미국" if p["market"] == "us" else "한국"
        groups[mood].append(f'<figure><figcaption>{market} · {html.escape(name)} · {SUBJ_KO[p["subject"]]} '
                            f'<span class="raw">{p["file"]}</span></figcaption><img src="{ref}" alt="AI 생성 이미지"></figure>')
    n = sum(len(v) for v in groups.values())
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
<p class="lead">운영 묶음(static/pool) {n}장에 운영 배너와 같은 글자 얹기를 씌웠습니다. 분위기별로 묶고, 같은 분위기 안에서 미국 → 한국 순서입니다. 왼쪽 어둡게는 맑은 아침 그림에만 씁니다. 제목 · 요약은 보기용 글입니다.</p>
{"".join(rows)}
</body></html>"""
    with open(os.path.join(OUT, "mock_banner_pool.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"[pool] output/mock_banner_pool.html · {n}장")


if __name__ == "__main__":
    build()
