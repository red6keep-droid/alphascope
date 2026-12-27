"""실적 판정의 주당순이익을 회사 보도자료(8-K 2.02 의 첨부 EX-99)와 맞춰 본다 — 같은 숫자가 원문에 있나 · 일회성 손익을 뺀 조정 값인가. AI 없음.

    eps_doc.read(8-K 후보들, 실제값) → {"at": 접수 시각(UTC), "kind": "조정" | "발표" | "섞임" | None, "n": 원문에 나온 곳 수, "id": 접수 번호}

야후 실적 표의 실제값은 회사마다 조정 값이기도 하고 아니기도 하다(레너 12-16 = 조정 0.79 · 조정 전 0.06). 카드가 이름을 바르게 붙이려고 원문의 앞뒤 말로 가른다.
kind = 숫자가 나온 자리마다 앞 130자 · 뒤 60자에 조정을 뜻하는 말이 있나 — 모두 있음 = 조정 · 모두 없음 = 발표 · 갈림 = 섞임 · 숫자가 원문에 없음 = None. 카드는 조정 · 발표만 쓴다.
SEC 요청 = 실적 판정 한 줄에 2 ~ 3번(목록 · 첨부).
"""
import os
import re
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import edgar_docs as ED  # noqa: E402

ADJ = re.compile(r"non-?\s?gaap|adjusted|\bcore\b|excluding|before (?:special|one-time)", re.I)
PER = re.compile(r"per (?:diluted |common |basic )*share|\bEPS\b|per share", re.I)


def exhibits(url):
    """8-K 본문 주소 → 같은 접수의 EX-99 첨부 주소들(앞 3개)."""
    base, no = url.rsplit("/", 1)[0], url.rsplit("/", 2)[1]
    acc = f"{no[:10]}-{no[10:12]}-{no[12:]}"
    r = requests.get(f"{base}/{acc}-index.htm", headers={"User-Agent": ED.ua()}, timeout=60)
    time.sleep(0.15)
    r.raise_for_status()
    out = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", r.text, re.S):
        m = re.search(r'href="(/Archives/[^"]+\.html?)"', tr)
        if m and re.search(r">\s*EX-99", tr):
            out.append("https://www.sec.gov" + m.group(1))
    return acc, out[:3]


def kind_of(text, eps):
    """원문 글자 · 실제값 → (조정 · 발표 · 섞임 · None, 나온 곳 수). 주당 이익을 말하는 자리의 숫자만 센다(지난해 값 · 다른 금액과 우연히 같은 것은 뺌)."""
    num = re.escape(f"{abs(eps):.2f}")
    pat = r"(?<![\d.,])\(\s?\$?\s?" + num + r"\s?\)|-\s?\$?\s?" + num + r"(?!\d)" if eps < 0 else r"(?<![\d.,(])" + num + r"(?!\d)"
    got = []
    for m in re.finditer(pat, text):
        near = text[max(0, m.start() - 130):m.end() + 60]
        if PER.search(near):
            got.append(bool(ADJ.search(near)))
    return ("조정" if all(got) else "섞임" if any(got) else "발표") if got else None, len(got)


def read(cands, eps):
    """8-K 후보(sec_candidates 꼴 — items · url · t 동부 시각) 가운데 실적 공시(2.02)를 읽는다. 실적 공시가 없으면 None."""
    import pandas as pd
    for c in sorted((c for c in cands if "2.02" in (c.get("items") or []) and c.get("url")), key=lambda c: c["t"]):
        at = pd.Timestamp(c["t"]).tz_localize("America/New_York").tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
        acc, urls = exhibits(c["url"])
        for u in urls:
            kind, n = kind_of(ED.text_of(u), eps)
            if kind:
                return {"at": at, "kind": kind, "n": n, "id": acc}
        return {"at": at, "kind": None, "n": 0, "id": acc}
    return None
