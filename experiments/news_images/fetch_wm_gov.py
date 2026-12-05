"""자료 사진 후보 받기 — 위키미디어 공용 중 '한국 정부 · 기관이 보도용으로 찍어 올린 사진'만. 집 Mac mini 에서 돌린다.

    .venv/bin/python experiments/news_images/fetch_wm_gov.py --count          # 분류 · 출처별 몇 장인지만 센다(받지 않음)
    .venv/bin/python experiments/news_images/fetch_wm_gov.py                  # 후보 미리 보기 받기 + 검수표
    .venv/bin/python experiments/news_images/fetch_wm_gov.py --only 철도

- 왜(12-05 사용자): 뉴스에 실제로 쓰인 정부 사진 = 믿을 만해서 검수를 훑어보기로 줄인다. 한국 언론사 · 정책브리핑 사진은 이용 허락이 없어
  (정책브리핑 공공누리 = 텍스트에만) 그 대신 같은 성격의 사진을 이용 조건이 분명한 위키미디어 공용에서 찾는다.
- 출처 두 갈래: ① 공공누리 1유형(국회 · 대통령실 · 부처 · 지자체가 올린 것) ② Korea.net(해외문화홍보원) 보도사진(CC BY-SA).
- 사진 파일만(filetype:bitmap), 로고 · 지도 · 문서 스캔 · 옛 사진은 제목 낱말로 뺀다. 1건당 3초 간격 · 429 면 기다렸다 다시.
- 결과: ~/Desktop/Newfact-그림-검수/정부사진-후보/<분류>/<파일>.jpg · 후보.csv · 정부사진-검수표.html → 고른 것 ~/Downloads/정부사진-결정.json
"""
import argparse
import csv
import html
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.expanduser("~/Desktop/Newfact-그림-검수")
OUT = os.path.join(ROOT, "정부사진-후보")
API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "newfact-photo-review/0.1 (photo licensing research)"}
try:   # 표시 붙이기(--flag)는 Vision 전용 venv 에서 돈다 — 그쪽엔 certifi 가 없어도 된다(바깥 요청 없음)
    import certifi
    CTX = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    CTX = None
GAP = 3.0

SOURCES = {   # 검색 앞머리 — 이용 조건이 분명한 정부 사진만
    "공공누리 1유형": 'hastemplate:"KOGL_Type_1" filetype:bitmap',
    "Korea.net": 'insource:"Korea.net" filetype:bitmap',
}
TOPICS = {   # 분류 → 검색 낱말(한글 · 영어 둘 다 — 공용 파일 제목이 영어인 경우가 많다)
    "철도": ["KTX", "고속철도", "SRT", "열차", "train station Korea", "EMU-320"],
    "파업": ["파업", "strike Korea", "노동조합", "집회", "rally Seoul", "노동자대회"],   # 12-05 사용자: 멀리서 · 뒷모습
    "조선": ["조선소", "shipyard", "선박 진수"],
    "해운": ["컨테이너선", "container terminal", "부산항"],
    "2차전지": ["배터리", "battery factory", "이차전지"],
    "반도체 · 전자 부품": ["반도체", "semiconductor", "wafer", "전자부품", "생산라인", "factory Korea", "조립"],   # 12-05 사용자: 조립 공장도 됨
    "선거": ["투표", "election", "polling station", "사전투표", "개표", "선거관리위원회", "ballot"],
    "정부 건물": ["청와대", "Cheong Wa Dae", "Blue House", "정부서울청사", "Government Complex Seoul", "정부세종청사", "Government Complex Sejong", "대통령실"],   # 12-05 사용자: 선거 사진이 모자라면 정부 건물
    "국회 · 정치": ["국회 본회의", "National Assembly plenary", "국회의사당"],
    "한국은행 · 금융": ["한국은행", "Bank of Korea", "한국거래소"],
    "관세 · 무역": ["수출", "export port", "관세청"],
    "공항": ["인천국제공항", "Incheon Airport"],
    "병원 · 의료": ["병원", "hospital Korea", "의료진"],
    "유통": ["전통시장", "traditional market", "대형마트", "물류센터", "logistics center", "택배", "쇼핑", "shopping mall"],   # 12-05 사용자: 마트 아니어도 상품 · 쌓인 짐
    "자동차": ["자동차 공장", "car factory Korea", "전기차"],
}
MUST = {   # 제목에 이 낱말이 있어야 후보(12-05 세어 보니 '선박 진수' → 로켓 발사 · '투표' → 경주 APEC 행사가 걸림)
    "철도": r"(?i)KTX|SRT|EMU|GTX|train|열차|철도|railway|station|역사|전철|Korail|코레일",
    "파업": r"(?i)파업|strike|노동|노조|trade union|rally|집회",
    "조선": r"(?i)조선소|shipyard|선박|ship|진수식",
    "해운": r"(?i)항만|port|container|컨테이너|부산항",
    "2차전지": r"(?i)배터리|battery|이차전지|2차전지",
    "반도체 · 전자 부품": r"(?i)반도체|semiconductor|wafer|chip|전자|electronic|생산 ?라인|production line|factory|공장|조립",
    "선거": r"(?i)투표|선거|election|vote|polling|ballot",
    "정부 건물": r"(?i)청와대|Cheong ?Wa ?Dae|Blue House|청사|Government Complex|대통령실",
    "국회 · 정치": r"(?i)국회|National Assembly",
    "한국은행 · 금융": r"(?i)한국은행|Bank of Korea|거래소|Exchange",
    "관세 · 무역": r"(?i)수출|export|관세|customs|trade|무역",
    "공항": r"(?i)공항|airport",
    "병원 · 의료": r"(?i)병원|hospital|의료|medical",
    "유통": r"(?i)시장|market|마트|mart|물류|logistics|택배|parcel|쇼핑|shopping|백화점|department store",
    "자동차": r"(?i)자동차|car|vehicle|전기차|EV",
}
SERIES_MAX = 3
SKIP_TITLE = r"(?i)카드뉴스|card news|logo|로고|map|지도|\.pdf|\.svg|scan|포스터|poster|1[89]\d\d|signature|서명|flag|국기|emblem|seal|portrait|초상"


def api(**p):
    p.update(format="json", action="query")
    url = API + "?" + urllib.parse.urlencode(p)
    for wait in (0, 30, 90):
        time.sleep(GAP + wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30, context=CTX) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            print(f"   (429 — {30 if not wait else 90}초 쉬고 다시)")
    raise SystemExit("[정부 사진] 429 가 계속됨 — 나중에 다시")


def search(prefix, word, limit=50):
    r = api(list="search", srnamespace=6, srsearch=f"{prefix} {word}", srlimit=limit, srinfo="totalhits")
    hits = [x["title"] for x in r["query"]["search"] if not re.search(SKIP_TITLE, x["title"])]
    return r["query"]["searchinfo"]["totalhits"], hits


def info(titles):
    r = api(titles="|".join(titles), prop="imageinfo", iiprop="url|extmetadata|size", iiurlwidth=520)
    out = {}
    for pg in r["query"]["pages"].values():
        ii = (pg.get("imageinfo") or [{}])[0]
        m = ii.get("extmetadata", {})
        v = lambda k: re.sub(r"<[^>]+>", "", (m.get(k) or {}).get("value", "")).strip()
        out[pg["title"]] = {"thumb": ii.get("thumburl", ""), "w": ii.get("width", 0), "h": ii.get("height", 0),
                            "license": v("LicenseShortName"), "license_url": v("LicenseUrl"), "artist": v("Artist")[:80],
                            "source": ii.get("descriptionurl", ""), "date": v("DateTimeOriginal")[:10]}
    return out


def count():
    print("분류 · 낱말 · 출처별 사진 수(로고 · 지도 · 옛 사진 뺀 첫 50건 기준 / 전체 검색 수)")
    total = {}
    for t, words in TOPICS.items():
        seen = set()
        for w in words:
            row = []
            for sname, pre in SOURCES.items():
                n, hits = search(pre, w)
                seen.update(hits)
                row.append(f"{sname} {len(hits)}/{n}")
            print(f"  {t} · {w}: " + " · ".join(row))
        total[t] = len(seen)
    print("\n분류별 겹침 뺀 후보 수: " + " · ".join(f"{t} {n}" for t, n in total.items()) + f" · 합 {sum(total.values())}")


def sheet(rows):
    by = {}
    for r in rows:
        by.setdefault(r["topic"], []).append(r)
    parts = []
    for t, rs in by.items():
        rs = sorted(rs, key=lambda r: bool(r.get("flag")))   # 얼굴 크게 · 글자 많음 = 뒤로
        cards = "".join(
            f'<label class=c><input type=checkbox data-title="{html.escape(r["title"])}" data-topic="{html.escape(t)}">'
            f'<img src="{html.escape(os.path.relpath(r["file"], ROOT))}" loading=lazy><span class=t>{html.escape(r["title"][5:])}</span>'
            f'<span class=m>{('<b style="color:#B45309">' + html.escape(r["flag"]) + '</b> · ') if r.get("flag") else ''}{html.escape(r["license"])} · {html.escape(r["artist"][:30])} · <a href="{html.escape(r["source"])}" target=_blank>원본</a></span></label>'
            for r in rs)
        parts.append(f"<h2>{html.escape(t)} <span class=m>{len(rs)}장</span></h2><div class=g>{cards}</div>")
    return f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>정부 사진 후보</title>
<style>body{{font-family:-apple-system,sans-serif;margin:16px;background:#fff;color:#111}}h2{{font-size:18px;margin:28px 0 10px}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}}.c{{display:flex;flex-direction:column;gap:4px;border:1px solid #E2E8F0;border-radius:10px;padding:8px;cursor:pointer}}
.c:has(input:checked){{border:2px solid #111;background:#F8FAFC}}.c img{{width:100%;height:150px;object-fit:cover;border-radius:6px}}.t{{font-size:13px;line-height:18px}}
.m{{font-size:12px;color:#64748B}}#save{{position:sticky;top:0;z-index:2;height:40px;padding:0 16px;border:1px solid #111;border-radius:8px;background:#fff;font-weight:700}}</style>
<p class=m>정부가 보도용으로 찍은 사진(공공누리 1유형 · Korea.net). 쓸 것만 누르고 저장 — 얼굴 크게 · 현수막 글자 · 사고 장면만 빼면 된다.</p>
<button id=save>고른 것 저장(정부사진-결정.json)</button>{"".join(parts)}
<script>document.getElementById('save').onclick=()=>{{const p=[...document.querySelectorAll('input:checked')].map(i=>({{title:i.dataset.title,topic:i.dataset.topic}}));
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(p,null,1)],{{type:'application/json'}}));a.download='정부사진-결정.json';a.click();}}</script>"""


def flag():
    """미리 보기마다 얼굴 크기 · 읽히는 글자를 macOS Vision 으로 재서 표시(뒤로 보냄). 지우지 않는다 — 사용자가 보고 고른다.
    Vision 전용 venv 로: <venv>/bin/python fetch_wm_gov.py --flag  (pyobjc-framework-Vision · Quartz)"""
    import Quartz
    import Vision
    from Foundation import NSURL
    cp = os.path.join(OUT, "후보.csv")
    rows = {r["title"]: r for r in csv.DictReader(open(cp, encoding="utf-8-sig"))}
    for r in rows.values():
        if not os.path.exists(r["file"]):
            continue
        src = Quartz.CGImageSourceCreateWithURL(NSURL.fileURLWithPath_(r["file"]), None)
        img = Quartz.CGImageSourceCreateImageAtIndex(src, 0, None) if src else None
        if not img:
            continue
        fr, tr = Vision.VNDetectFaceRectanglesRequest.alloc().init(), Vision.VNRecognizeTextRequest.alloc().init()
        Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(img, None).performRequests_error_([fr, tr], None)
        big = max([f.boundingBox().size.height for f in (fr.results() or [])] or [0])
        words = [o.topCandidates_(1)[0].string() for o in (tr.results() or []) if o.boundingBox().size.height > 0.04]
        out = []
        if big > 0.18:   # 얼굴 높이가 그림의 18% 넘음 = 인물이 주인공(판정 기준 '얼굴 크게 X')
            out.append("얼굴 큼")
        elif len(fr.results() or []) >= 4:
            out.append(f"사람 {len(fr.results())}명")
        if sum(len(w) for w in words) >= 12:   # 현수막 · 행사판처럼 글자가 많음
            out.append("글자 많음")
        r["flag"] = " · ".join(out)
    write(rows)
    live = [r for r in rows.values() if os.path.exists(r["file"])]
    open(os.path.join(ROOT, "정부사진-검수표.html"), "w", encoding="utf-8").write(sheet(live))
    print(f"[정부 사진] 표시 붙임 — 걸린 것 {sum(1 for r in live if r.get('flag'))}/{len(live)}")


def fetch(only):
    os.makedirs(OUT, exist_ok=True)
    cp = os.path.join(OUT, "후보.csv")
    rows = {r["title"]: r for r in csv.DictReader(open(cp, encoding="utf-8-sig"))} if os.path.exists(cp) else {}
    for t, words in TOPICS.items():
        if only and t != only:
            continue
        new, series = [], {}
        for w in words:
            for sname, pre in SOURCES.items():
                for h in search(pre, w)[1]:
                    if h in rows or h in new or not re.search(MUST.get(t, "."), h):
                        continue
                    sk = re.sub(r"[\s_(\-]*\(?\d+\)?(\.\w+)$", "", h)   # 연작 이름
                    series[sk] = series.get(sk, 0) + 1
                    if series[sk] <= SERIES_MAX:
                        new.append(h)
        got = 0
        for i in range(0, len(new), 20):
            for title, d in info(new[i:i + 20]).items():
                if not d["thumb"] or d["w"] < 800:   # 너무 작은 사진 = 가로 1000 으로 못 씀
                    continue
                folder = os.path.join(OUT, t)
                os.makedirs(folder, exist_ok=True)
                f = os.path.join(folder, re.sub(r"[^\w가-힣.-]+", "_", title[5:])[:90] + ".jpg")
                try:
                    time.sleep(1.5)
                    with urllib.request.urlopen(urllib.request.Request(d["thumb"], headers=UA), timeout=30, context=CTX) as r:
                        open(f, "wb").write(r.read())
                except Exception as e:
                    print(f"   그림 실패 {title} — {e}")
                    continue
                rows[title] = dict(d, title=title, topic=t, file=f)
                got += 1
        print(f"[정부 사진] {t} 새 후보 {got}장")
    write(rows)


KEYS = ["title", "topic", "license", "license_url", "artist", "source", "date", "w", "h", "thumb", "file", "flag"]


def write(rows):
    cp = os.path.join(OUT, "후보.csv")
    keys = KEYS
    with open(cp, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows.values():
            w.writerow({k: r.get(k, "") for k in keys})
    live = [r for r in rows.values() if os.path.exists(r["file"])]
    open(os.path.join(ROOT, "정부사진-검수표.html"), "w", encoding="utf-8").write(sheet(live))
    print(f"[정부 사진] 후보 {len(live)}장 → {os.path.join(ROOT, '정부사진-검수표.html')}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--flag", action="store_true")
    a = ap.parse_args()
    count() if a.count else flag() if a.flag else fetch(a.only)
