"""자료 사진 후보 받기 — 공공누리(kogl.or.kr) 이미지 중 제0 · 1유형만. 집 Mac mini 에서 돌린다(자료 사진 작업 = 그 PC 에서만).

    .venv/bin/python experiments/news_images/fetch_kogl.py              # 분류 전부 → 후보 · 검수표
    .venv/bin/python experiments/news_images/fetch_kogl.py --only 철도   # 분류 하나만

- 지금까지 방식과 같다: 우리 분류 낱말로 공공 사진 사이트를 검색 → 후보를 모아 → 사용자가 눈으로 고른다. 뉴스 · 보도자료 사진은 받지 않는다(12-05 조사: 정책브리핑 공공누리는 텍스트에만).
- 받는 것 = 목록 화면의 미리 보기 그림(가로 520 안팎) + 제목 · 유형 · 상세 주소. 원본은 받지 않는다 —
  공공누리 원본 내려받기는 이용 조건 동의 · 활용 용도 선택이 필요해서 사용자가 상세 페이지에서 직접 받는다.
- 결과: ~/Desktop/Newfact-그림-검수/공공누리-후보/<분류>/<번호>.jpg · 후보.csv · 검수표.html
  검수표에서 고른 것 → ~/Downloads/공공누리-결정.json (고른 번호 · 상세 주소). 그 뒤 원본 받기 · 기관 이름(출처 줄) · 등록은 Claude 가 이어서.
- 바깥 요청 = 검색 목록 1.5초 간격(분류 낱말마다 2쪽 · 쪽당 20장) + 미리 보기 그림. AI 0 · 우리 저장소 쓰기 0.
- 같은 번호는 다시 받지 않는다(이미 받은 그림 · 사용안함 목록 건너뜀).
"""
import argparse
import csv
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request

ROOT = os.path.expanduser("~/Desktop/Newfact-그림-검수")
OUT = os.path.join(ROOT, "공공누리-후보")
BASE = "https://www.kogl.or.kr"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh) newfact-photo-review"}
GAP = 1.5
PAGES = 2

# 분류 → 검색 낱말. 한국 표지 사진이 모자란 분류부터(예정 작업 1-1 빈칸 · 12-05)
TOPICS = {
    "철도": ["KTX", "고속철도", "전철", "철도역"],   # 12-05 시험: KTX · 고속철도 0건 — 공공누리엔 열차 사진이 적다
    "파업": ["파업", "노동자 집회", "집회", "노동자대회"],
    "조선": ["조선소", "선박 건조"],
    "해운": ["컨테이너선", "부산항", "항만 크레인"],
    "2차전지": ["이차전지", "배터리 공장"],
    "관세 · 무역": ["수출 컨테이너", "부산신항"],
    "선거": ["투표소", "선거 투표", "선거", "투표", "사전투표", "개표"],
    "정부 건물": ["청와대", "정부서울청사", "정부세종청사", "대통령실"],   # 12-05 사용자: 선거 사진이 모자라면 정부 건물
    "정치": ["국회의사당"],
    "한국거래소": ["한국거래소"],
    "전자 부품": ["반도체", "전자부품", "생산라인", "조립 공장", "공장 내부"],
    "병원 · 의료기기": ["병원", "의료기기"],
    "유통": ["전통시장", "대형마트", "마트", "물류센터", "택배", "상품 진열", "쇼핑몰"],
    "공항": ["인천공항", "공항 활주로"],
}
SKIP_KIND = r"캐릭터|로고|일러스트|디자인|서체|만화|회화|포스터"   # 사진이 아닌 대분류
NIGHT = r"야경|야간|밤"   # 판정 기준: 야간 사진 X(파업 · 시위만 예외)
SERIES_MAX = 3   # 같은 연작(제목 끝 번호만 다름)은 3장까지 — 잠실철교 야경 23장 같은 것
TYPE = {"제0유형": "공공누리 0유형", "제1유형": "공공누리 1유형"}


def get(url):
    time.sleep(GAP)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def search(word, page):
    q = urllib.parse.urlencode([("division", "img"), ("searchStr", word), ("atcTypeCode", "9"), ("atcTypeCode", "1"),
                                ("searchGubun", "K"), ("cPage", str(page)), ("searchSort", "ddate")])
    s = get(f"{BASE}/recommend/recommendDivList.do?{q}").decode("utf-8", "ignore")
    out = []
    for m in re.finditer(r'alt="(제\d유형) 마크".*?recommendIdx=(\d+)&(?:amp;)?division=img.*?url\(\'([^\']+)\'\).*?photo-list__title">([^<]*)<', s, re.S):
        ty, idx, thumb, title = m.groups()
        kind = (thumb.split("/이미지/")[1].split("/")[0] if "/이미지/" in thumb else "")
        if ty not in TYPE or re.search(SKIP_KIND, kind) or re.search(NIGHT, title):
            continue
        out.append({"idx": idx, "type": TYPE[ty], "thumb": thumb, "title": html.unescape(title).strip(), "kind": kind,
                    "page": f"{BASE}/recommend/recommendDivView.do?recommendIdx={idx}&division=img"})
    return out


def skipped():
    """사용안함 목록에 이미 있는 공공누리 번호."""
    f = os.path.join(ROOT, "사용안함", "사용안함-목록.csv")
    if not os.path.exists(f):
        return set()
    return set(re.findall(r"공공누리-후보/[^/,]+/(\d+)\.jpg", open(f, encoding="utf-8-sig").read()))


def sheet(rows):
    by = {}
    for r in rows:
        by.setdefault(r["topic"], []).append(r)
    parts = []
    for t, rs in by.items():
        cards = "".join(
            f'<label class=c><input type=checkbox data-idx="{r["idx"]}" data-topic="{html.escape(t)}" data-page="{html.escape(r["page"])}">'
            f'<img src="{html.escape(os.path.relpath(r["file"], ROOT))}" loading=lazy>'
            f'<span class=t>{html.escape(r["title"])}</span><span class=m>{html.escape(r["type"])} · {html.escape(r["kind"])} · '
            f'<a href="{html.escape(r["page"])}" target=_blank>상세</a></span></label>' for r in rs)
        parts.append(f"<h2>{html.escape(t)} <span class=m>{len(rs)}장</span></h2><div class=g>{cards}</div>")
    return f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>공공누리 후보 검수</title>
<style>body{{font-family:-apple-system,sans-serif;margin:16px;background:#fff;color:#111}}h2{{font-size:18px;margin:28px 0 10px}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}}.c{{display:flex;flex-direction:column;gap:4px;border:1px solid #E2E8F0;border-radius:10px;padding:8px;cursor:pointer}}
.c:has(input:checked){{border:2px solid #111;background:#F8FAFC}}.c img{{width:100%;height:150px;object-fit:cover;border-radius:6px}}.t{{font-size:13px;line-height:18px}}
.m{{font-size:12px;color:#64748B}}#save{{position:sticky;top:0;z-index:2;height:40px;padding:0 16px;border:1px solid #111;border-radius:8px;background:#fff;font-weight:700}}</style>
<p class=m>쓸 사진만 누르기 → 맨 위 저장. 기준 = 운영지침 4-6 판정 기준(로고 · 상표 · 외국 글자 X · 흑백 · 야간 X · 얼굴 크게 X · 사고 · 재난 X · 현수막 · 행사판 글자 X).</p>
<button id=save>고른 것 저장(공공누리-결정.json)</button>{"".join(parts)}
<script>document.getElementById('save').onclick=()=>{{const p=[...document.querySelectorAll('input:checked')].map(i=>({{idx:i.dataset.idx,topic:i.dataset.topic,page:i.dataset.page}}));
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(p,null,1)],{{type:'application/json'}}));a.download='공공누리-결정.json';a.click();}}</script>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    csv_path = os.path.join(OUT, "후보.csv")
    old = {r["idx"]: r for r in csv.DictReader(open(csv_path, encoding="utf-8-sig"))} if os.path.exists(csv_path) else {}
    skip = skipped()
    rows = dict(old)
    for topic, words in TOPICS.items():
        if a.only and topic != a.only:
            continue
        got = 0
        series = {}
        for w in words:
            for pg in range(1, PAGES + 1):
                try:
                    items = search(w, pg)
                except Exception as e:   # 한 낱말이 막혀도 나머지는 계속
                    print(f"[공공누리] {topic} · {w} {pg}쪽 실패 — {e}")
                    break
                if not items:
                    break
                for it in items:
                    if it["idx"] in rows or it["idx"] in skip:
                        continue
                    sk = re.sub(r"[_\s(-]*\d+\)?$", "", it["title"]) or it["idx"]   # 연작 이름(빈 제목은 따로)
                    series[sk] = series.get(sk, 0) + 1
                    if series[sk] > SERIES_MAX:
                        continue
                    d = os.path.join(OUT, topic)
                    os.makedirs(d, exist_ok=True)
                    f = os.path.join(d, it["idx"] + ".jpg")
                    try:
                        open(f, "wb").write(get(BASE + urllib.parse.quote(it["thumb"].replace(BASE, ""), safe="/,_.-")))
                    except Exception as e:
                        print(f"[공공누리] 그림 실패 {it['idx']} — {e}")
                        continue
                    rows[it["idx"]] = dict(it, topic=topic, word=w, file=f)
                    got += 1
        print(f"[공공누리] {topic} 새 후보 {got}장")
    keys = ["idx", "topic", "word", "type", "kind", "title", "page", "thumb", "file"]
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows.values():
            w.writerow({k: r.get(k, "") for k in keys})
    live = [r for r in rows.values() if os.path.exists(r["file"])]
    open(os.path.join(ROOT, "공공누리-검수표.html"), "w", encoding="utf-8").write(sheet(live))
    print(f"[공공누리] 후보 {len(live)}장 → {os.path.join(ROOT, '공공누리-검수표.html')}")


if __name__ == "__main__":
    main()
