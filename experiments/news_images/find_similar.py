"""여유 사진 후보 찾기 — 무료 사진(상업 이용 · 변경 가능)을 모아 '장면 문장' + '완료 폴더 정답'과 닮은 순서로 줄 세운다. 집 Mac mini 전용.

    <clip venv>/bin/python experiments/news_images/find_similar.py            # 모으기 + 점수 + 검수표
    <clip venv>/bin/python experiments/news_images/find_similar.py --score    # 모은 것 그대로 점수 · 검수표만 다시
    <clip venv>/bin/python experiments/news_images/find_similar.py --group 부족   # 사진이 0~2장인 분류(12-05) → 부족-검수표.html
    <clip venv>/bin/python experiments/news_images/find_similar.py --group 부족2  # 그래도 모자란 넷(파업 · 유통 · 전자 부품 · 선거) 다른 장면으로
    (clip venv: python3 -m venv <경로> && <경로>/bin/pip install torch open_clip_torch pillow certifi)

- 왜(12-05): 기사가 몰리는 분류(기업 건물 30% · 도시 전경 11% · 인수합병 1.7%)는 한국 기사에 쓸 사진이 14 · 2~5 · 1장이라 같은 사진이 2주 안에 다시 나온다.
- 후보 = Openverse(플리커 · 위키미디어 · rawpixel 등 CC 사진 모음) 중 license_type=commercial,modification — CC0 · 퍼블릭 도메인 · CC BY · CC BY-SA 만.
- 점수 = CLIP(ViT-B-32, 맥에서 돌림 · AI 호출 0): 장면 문장과 닮음 − 피할 장면(간판 · 글자 · 밤 · 얼굴 크게) + 정답 샘플(~/Desktop/Newfact-그림-검수/정답-샘플/정답/<분류>) 중 가장 닮은 3장 평균.
- 결과: ~/Desktop/Newfact-그림-검수/<묶음>-후보/<분류>/*.jpg · 후보.json · 바탕화면 검수 폴더의 <묶음>-검수표.html → 고른 것 ~/Downloads/<묶음>-결정.json
- 부족 묶음 = 한국 글에 쓸 사진이 0~2장인 분류(관세 · 전자 부품 0장 등, 12-05). 정답 샘플 폴더가 없으면 완료 폴더의 그 분류 사진(나라 상관없이 · 뺀 것 제외)을 기준으로 쓴다.
- 바깥 요청: Openverse 검색 3초 간격(익명 한도 안) + 미리 보기 1초 간격.
"""
import argparse
import html
import json
import os
import re
import ssl
import time
import urllib.parse
import urllib.request

import certifi

ROOT = os.path.expanduser("~/Desktop/Newfact-그림-검수")
OUT = os.path.join(ROOT, "여유-후보")   # --group 으로 바뀜
GROUP = "여유"
PAGES = 2
ANSWER = os.path.join(ROOT, "정답-샘플", "정답")
UA = {"User-Agent": "newfact-photo-review/0.1 (photo licensing research)"}
CTX = ssl.create_default_context(cafile=certifi.where())

CATS = {
    "기업 건물": {
        "q": ["office building glass facade", "modern office tower exterior", "business district skyscrapers", "corporate headquarters building",
              "office buildings looking up", "Seoul office building", "Gangnam office towers", "glass skyscraper blue sky"],
        "pos": ["a photo of a modern glass office building exterior with no signs", "a photo of office skyscrapers in a business district"],
    },
    "도시 전경": {
        "q": ["Seoul skyline", "Seoul cityscape", "Seoul downtown", "Han River Seoul city", "Korea city skyline", "city skyline daytime",
              "urban skyline aerial", "Busan skyline"],
        "pos": ["a daytime photo of a city skyline seen from a distance", "a wide photo of a dense city with high-rise buildings under the sky"],
    },
    "인수합병": {
        "q": ["business handshake", "businessmen shaking hands", "handshake suits", "handshake office", "business agreement handshake",
              "signing contract", "contract signing business"],
        "pos": ["a photo of two business people in suits shaking hands in an office, upper bodies visible", "a photo of business people signing a contract at a table"],
        "neg": ["a close-up photo of only two hands shaking"],   # 12-01 규칙: 손 클로즈업 악수 X(핸드폰 200 띠에 손만 크게)
    },
}
SHORT = {   # 부족 묶음(12-05): 사진이 0~2장인 분류. 장면 = 지금 완료 폴더 사진 · photo_pick 쓰임새 기준
    "파업": {"q": ["labor union rally Seoul", "Korean workers protest", "KCTU rally", "labor strike rally crowd", "union demonstration flags",
                 "workers march protest", "strike protest crowd"],
           "pos": ["a photo of a large crowd at a labor union rally with flags, seen from behind or from a distance", "a photo of workers marching in a street protest"]},
    "관세": {"q": ["container terminal cranes", "shipping containers port", "Busan port container", "customs inspection cargo", "cargo containers stacked",
                 "container ship loading", "Incheon port containers"],
           "pos": ["a photo of stacked shipping containers at a port terminal", "a photo of gantry cranes loading containers onto a cargo ship"]},
    "병원": {"q": ["hospital corridor", "hospital ward beds", "hospital building Korea", "emergency room hospital", "hospital hallway", "Seoul hospital",
                 "medical staff hospital"],
           "pos": ["a photo of a clean hospital corridor or ward", "a photo of a hospital building exterior"]},
    "의료기기": {"q": ["MRI scanner", "CT scanner hospital", "medical equipment", "surgical robot", "ultrasound machine", "operating room equipment"],
             "pos": ["a photo of medical imaging equipment such as an MRI or CT scanner in a hospital room", "a photo of medical devices in an operating room"]},
    "정치": {"q": ["National Assembly Korea", "Korean National Assembly building", "parliament plenary session", "parliament chamber",
                 "Yeouido National Assembly", "US Capitol building"],
           "pos": ["a photo of a parliament building exterior", "a photo of a parliament plenary chamber seen from above"]},
    "선거": {"q": ["polling station", "ballot box voting", "voters polling place", "election voting booth", "US election polling place",
                 "election day voters line", "Korea election vote"],
           "pos": ["a photo of people voting at a polling station with voting booths", "a photo of a ballot box at a polling place"]},
    "전자 부품": {"q": ["circuit board macro", "printed circuit board", "semiconductor wafer", "electronic components", "microchip close up",
                    "PCB assembly", "silicon wafer"],
              "pos": ["a close-up photo of a green printed circuit board with electronic components", "a photo of a silicon wafer"],
              "neg": ["a photo with printed part numbers, letters or brand names"]},   # 지금 2장 모두 부품 번호 글자 → 한국 기사 0장
    "2차전지": {"q": ["lithium ion battery cells", "battery factory", "EV battery pack", "battery cell production", "electric vehicle battery",
                  "battery module"],
             "pos": ["a photo of lithium-ion battery cells or an electric vehicle battery pack", "a photo of a battery production line in a factory"]},
    "조선": {"q": ["shipyard", "ship under construction", "shipbuilding dock", "Ulsan shipyard", "dry dock ship", "LNG carrier", "shipyard crane"],
           "pos": ["a photo of a large ship under construction in a shipyard dock with cranes"]},
    "유통": {"q": ["shopping mall interior", "department store interior", "supermarket aisle", "Seoul shopping street", "retail store shoppers",
                 "shopping center Korea"],
           "pos": ["a photo of shoppers inside a shopping mall or department store", "a photo of a supermarket aisle"]},
    "물가": {"q": ["American supermarket aisle", "grocery store produce", "supermarket shopping cart", "grocery shopping USA",
                 "farmers market vegetables", "grocery store shelves"],   # 미국 물가 글 = 채소 노점 1장뿐
           "pos": ["a photo of a supermarket aisle with groceries on shelves", "a photo of fresh produce at a grocery store"]},
}
SHORT2 = {   # 부족 2차(12-05 사용자): 파업 = 멀리서 · 뒷모습 · 유통 = 마트 아니어도 상품 · 쌓인 짐 · 전자 부품 = 조립 공장 · 선거 = 정부 건물도
    "파업": {"q": ["protest crowd from behind", "rally crowd seen from above", "demonstration crowd distance", "Gwanghwamun rally",
                 "Seoul protest crowd", "labor rally Korea", "crowd marching street flags", "protesters backs"],
           "pos": ["a photo of a protest crowd seen from behind or from far away with flags, no faces visible", "a wide aerial photo of a large rally in a city square"],
           "neg": ["a close-up photo of people's faces"]},
    "유통": {"q": ["warehouse shelves boxes", "distribution center pallets", "stacked cardboard boxes", "logistics warehouse interior",
                 "parcel sorting center", "goods on pallets", "store shelves products blurred", "shopping mall interior wide", "traditional market Seoul",
                 "department store escalator"],
           "pos": ["a photo of a large warehouse with tall shelves of boxed goods", "a photo of stacked boxes and pallets in a distribution center",
                   "a wide photo of a shopping mall or market with goods seen from a distance"],
           "neg": ["a close-up photo of product packaging with brand names"]},
    "전자 부품": {"q": ["electronics assembly line", "SMT production line", "electronics factory workers", "clean room factory",
                    "circuit board assembly factory", "electronics manufacturing", "factory production line Korea"],
              "pos": ["a photo of workers on an electronics assembly line in a factory", "a photo of an automated circuit board production line"],
              "neg": ["a photo with printed part numbers, letters or brand names"]},
    "선거": {"q": ["Cheong Wa Dae", "Blue House Seoul", "Government Complex Seoul", "Government Complex Sejong", "Korea polling station",
                 "early voting Korea", "ballot counting", "voters line polling place"],
           "pos": ["a photo of a government building exterior in Korea", "a photo of voters at a polling station", "a photo of a ballot box"]},
}
GROUPS = {"여유": CATS, "부족": SHORT, "부족2": SHORT2}
NEG = ["a photo with large text, signs or a company logo", "a photo at night", "a close-up portrait of a face", "an illustration or drawing",
       "a black and white photo", "a screenshot or chart"]


def get(url, gap):
    time.sleep(gap)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30, context=CTX) as r:
        return r.read()


def gather(known):
    os.makedirs(OUT, exist_ok=True)
    jp = os.path.join(OUT, "후보.json")
    rows = {r["id"]: r for r in json.load(open(jp))} if os.path.exists(jp) else {}
    for cat, c in CATS.items():
        got = 0
        for q in c["q"]:
            for page in range(1, PAGES + 1):
                qs = urllib.parse.urlencode({"q": q, "license_type": "commercial,modification", "page_size": 20, "page": page,
                                             "mature": "false"})
                try:
                    d = json.loads(get(f"https://api.openverse.org/v1/images/?{qs}", 3.0))
                except Exception as e:
                    print(f"[{GROUP}] {cat} · {q} {page}쪽 실패 — {e}")
                    break
                for r in d.get("results", []):
                    if r["id"] in rows or r.get("foreign_landing_url") in known or (r.get("width") or 0) < 1000:
                        continue   # 이미 있음 · 우리 완료 폴더에 있는 사진 · 가로 1000 못 됨
                    folder = os.path.join(OUT, cat)
                    os.makedirs(folder, exist_ok=True)
                    f = os.path.join(folder, r["id"] + ".jpg")
                    try:
                        open(f, "wb").write(get(r["thumbnail"], 1.0))
                    except Exception:
                        continue
                    rows[r["id"]] = {"id": r["id"], "cat": cat, "q": q, "file": f, "title": r.get("title") or "", "creator": r.get("creator") or "",
                                     "license": f'CC {r["license"].upper()} {r.get("license_version") or ""}'.strip() if r["license"] not in ("cc0", "pdm") else
                                     ("CC0" if r["license"] == "cc0" else "퍼블릭 도메인"),
                                     "license_url": r.get("license_url") or "", "source": r.get("foreign_landing_url") or "", "site": r.get("source") or "",
                                     "url": r.get("url") or "", "w": r.get("width"), "h": r.get("height")}
                    got += 1
                if not d.get("results"):
                    break
        print(f"[{GROUP}] {cat} 새 후보 {got}장", flush=True)
    json.dump(list(rows.values()), open(jp, "w"), ensure_ascii=False, indent=1)
    return list(rows.values())


def score(rows):
    import open_clip
    import torch
    from PIL import Image
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    model, _, prep = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k", device=dev)
    tok = open_clip.get_tokenizer("ViT-B-32")
    model.eval()

    @torch.no_grad()
    def img_emb(files):
        out = []
        for i in range(0, len(files), 32):
            ims = []
            for f in files[i:i + 32]:
                try:
                    ims.append(prep(Image.open(f).convert("RGB")))
                except Exception:
                    ims.append(torch.zeros(3, 224, 224))
            e = model.encode_image(torch.stack(ims).to(dev))
            out.append(e / e.norm(dim=-1, keepdim=True))
        return torch.cat(out) if out else torch.zeros(0, 512, device=dev)

    @torch.no_grad()
    def txt_emb(t):
        e = model.encode_text(tok(t).to(dev))
        return e / e.norm(dim=-1, keepdim=True)

    neg = txt_emb(NEG)
    for cat, c in CATS.items():
        rs = [r for r in rows if r["cat"] == cat and os.path.exists(r["file"])]
        if not rs:
            continue
        ie = img_emb([r["file"] for r in rs])
        pos = txt_emb(c["pos"])
        af = answers(cat)
        ae = img_emb(af) if af else None
        sp = (ie @ pos.T).max(dim=1).values
        n2 = torch.cat([neg, txt_emb(c["neg"])]) if c.get("neg") else neg
        sn = (ie @ n2.T).max(dim=1).values
        sa = (ie @ ae.T).topk(min(3, len(af)), dim=1).values.mean(dim=1) if ae is not None else torch.zeros_like(sp)
        total = sp - 0.5 * sn + sa
        order = total.argsort(descending=True).tolist()
        kept = []
        for i in order:   # 같은 촬영의 거의 같은 사진(닮음 0.93 넘음) = 점수 높은 1장만
            dup = next((j for j in kept if float(ie[i] @ ie[j]) > 0.93), None)
            rs[i].update(score=round(total[i].item(), 4), s_text=round(sp[i].item(), 3), s_neg=round(sn[i].item(), 3), s_answer=round(sa[i].item(), 3),
                         dup_of=rs[dup]["id"] if dup is not None else "")
            if dup is None:
                kept.append(i)
    json.dump(rows, open(os.path.join(OUT, "후보.json"), "w"), ensure_ascii=False, indent=1)
    return rows


def sheet(rows, top=80):
    parts = []
    for cat in CATS:
        rs = sorted([r for r in rows if r["cat"] == cat and "score" in r and not r.get("dup_of")], key=lambda r: -r["score"])[:top]
        ans = "".join(f'<img class=a src="{html.escape(os.path.relpath(f, ROOT))}">' for f in answers(cat))
        cards = "".join(
            f'<label class=c><input type=checkbox data-id="{r["id"]}" data-cat="{cat}"><img src="{html.escape(os.path.relpath(r["file"], ROOT))}" loading=lazy>'
            f'<span class=t>{i + 1}위 · 점수 {r["score"]:.2f} · {html.escape(r["license"])} · {html.escape(r["site"])}</span>'
            f'<span class=t>{html.escape(r["title"][:40])} · <a href="{html.escape(r["source"])}" target=_blank>원본</a></span></label>'
            for i, r in enumerate(rs))
        parts.append(f'<h2>{cat} <small>후보 상위 {len(rs)}장</small></h2><div class=ans><span>정답 샘플</span>{ans}</div><div class=g>{cards}</div>')
    open(os.path.join(ROOT, f"{GROUP}-검수표.html"), "w", encoding="utf-8").write(f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>{GROUP} 사진 후보</title>
<style>body{{font-family:-apple-system,sans-serif;margin:16px;color:#111;background:#fff}}h2{{font-size:18px;margin:32px 0 8px}}small{{font-size:13px;color:#64748B;font-weight:400}}
.ans{{display:flex;gap:6px;overflow-x:auto;padding:8px;background:#F8FAFC;border-radius:10px;margin-bottom:10px;align-items:center}}.ans span{{font-size:12px;color:#64748B;white-space:nowrap}}.a{{height:64px;border-radius:6px}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}}.c{{display:flex;flex-direction:column;gap:4px;border:1px solid #E2E8F0;border-radius:10px;padding:6px;cursor:pointer}}
.c input{{display:none}}.c img{{width:100%;height:150px;object-fit:cover;border-radius:6px}}.t{{font-size:12px;color:#64748B;line-height:16px}}
.c:has(input:checked){{border:2px solid #111;background:#F8FAFC}}#bar{{position:sticky;top:0;z-index:2;display:flex;gap:10px;align-items:center;padding:8px 0;background:#fff}}
#save{{height:40px;padding:0 16px;border:1px solid #111;border-radius:8px;background:#fff;font-weight:700;font-size:14px}}#sum{{font-size:13px;color:#64748B}}</style>
<p style="font-size:13px;color:#64748B;margin:0 0 8px">무료 사진(CC0 · 퍼블릭 도메인 · CC BY · CC BY-SA) 중 정답 샘플 · 장면 문장과 닮은 순서. 쓸 사진을 눌러 고르고 맨 위 저장.</p>
<div id=bar><button id=save>고른 것 저장({GROUP}-결정.json)</button><span id=sum>고른 것 0장</span></div>{"".join(parts)}
<script>document.addEventListener('change',()=>{{document.getElementById('sum').textContent='고른 것 '+document.querySelectorAll('input:checked').length+'장'}});
document.getElementById('save').onclick=()=>{{const p=[...document.querySelectorAll('input:checked')].map(i=>({{id:i.dataset.id,cat:i.dataset.cat}}));
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(p,null,1)],{{type:'application/json'}}));a.download='{GROUP}-결정.json';a.click();}};</script>""")


def answers(cat):
    """정답 샘플 = 정답-샘플/정답/<분류>, 없으면 완료 폴더의 그 분류 사진(뺀 것 제외)."""
    ad = os.path.join(ANSWER, cat)
    if os.path.isdir(ad):
        return [os.path.join(ad, f) for f in sorted(os.listdir(ad)) if f.endswith(".jpg")]
    nat = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "photo_nation.json"), encoding="utf-8"))
    return [os.path.join(ROOT, "완료", k) for k, v in sorted(nat.items())
            if v.get("cat") == cat and not v.get("off") and os.path.exists(os.path.join(ROOT, "완료", k))]


def known_sources():
    import csv
    f = os.path.join(ROOT, "완료", "출처.csv")
    return {r.get("source") for r in csv.DictReader(open(f, encoding="utf-8-sig"))} if os.path.exists(f) else set()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--score", action="store_true", help="모으기 건너뛰고 점수 · 검수표만")
    ap.add_argument("--group", default="여유", choices=list(GROUPS))
    a = ap.parse_args()
    GROUP, CATS = a.group, GROUPS[a.group]
    OUT = os.path.join(ROOT, f"{GROUP}-후보")
    PAGES = 2 if GROUP == "여유" else 1   # 부족 = 분류가 많아 낱말마다 1쪽(20장)
    jp = os.path.join(OUT, "후보.json")
    rows = json.load(open(jp)) if a.score and os.path.exists(jp) else gather(known_sources())
    rows = score(rows)
    sheet(rows)
    print(f"[{GROUP}] 검수표 → {os.path.join(ROOT, GROUP + '-검수표.html')}")
