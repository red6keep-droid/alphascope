"""글자가 도형으로 그려진 PDF(글꼴 0개 — pypdf 로 글자가 안 나옴)를 Gemini 에 쪽째 넘겨 읽히는지 보는 시험.

    python experiments/broker-reports/read_test.py [--n 2] [--days 60] [--only mirae]

- 한 건마다 PDF 첫 두 쪽을 잘라 모델 둘(3.1 lite · 3.5 lite)에 따로 읽힌다 → AI 호출 = 건수 × 2.
- 맞게 읽었는지 보는 법(원문 글자가 없어 정답지가 없다):
  ① 게시판 목록에 적힌 종목 표시 · 분석가 이름이 읽은 글자 안에 있는가
  ② 두 모델이 읽은 숫자가 서로 같은가(같은 숫자 수 ÷ 더 많이 읽은 쪽 숫자 수)
- 읽은 글자는 어디에도 남기지 않는다. 로그 = 제목 · 글자 수 · 숫자 수 · 비율만.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import io
import os
import re
import sys
import time
from collections import Counter

import pypdf
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import fetch_reports as FR  # noqa: E402
import llm_chain  # noqa: E402

MODELS = ["gemini-3.1-flash-lite", llm_chain.GEMINI_LITE_MODEL]
PAGES = 2
PROMPT = ("이 PDF 쪽에 보이는 글자를 빠짐없이 그대로 옮겨 적어라. 표는 줄마다 칸을 ` | ` 로 나눠 적는다. "
          "숫자는 보이는 그대로(쉼표 · 소수점 · 부호 포함). 그래프 안의 눈금 숫자는 적지 않는다. 설명 · 머리말 없이 옮긴 글자만.")
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
STATUS = re.compile(r'"status":\s*"([A-Z_]+)"')


def head_pages(pdf: bytes, n: int = PAGES) -> tuple[bytes, int, int]:
    r = pypdf.PdfReader(io.BytesIO(pdf))
    w = pypdf.PdfWriter()
    for p in r.pages[:n]:
        w.add_page(p)
    buf = io.BytesIO()
    w.write(buf)
    plain = sum(len((p.extract_text() or "").strip()) for p in r.pages[:n])
    return buf.getvalue(), len(r.pages), plain


def read(model: str, pdf: bytes) -> tuple[str, int, str]:
    """→ (읽은 글자, 쓴 토큰, 오류). 503 · 429 는 세 번까지 다시."""
    keys = llm_chain.gemini_keys()
    if not keys:
        return "", 0, "GEMINI_API_KEY 없음"
    body = {"contents": [{"role": "user", "parts": [
        {"inline_data": {"mime_type": "application/pdf", "data": base64.b64encode(pdf).decode()}}, {"text": PROMPT}]}],
        "generationConfig": {"temperature": 0, "maxOutputTokens": 8000}}
    last = ""
    for i in range(3):
        try:
            r = requests.post(llm_chain.GEMINI_URL.format(model=model), params={"key": keys[0]}, json=body, timeout=300)
        except requests.RequestException as e:
            last = f"네트워크 {type(e).__name__}"
            time.sleep(20 * (i + 1))
            continue
        if r.status_code == 200:
            d = r.json()
            try:
                text = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"] if not p.get("thought"))
            except Exception:  # noqa: BLE001
                return "", 0, f"빈 응답 {str(d.get('promptFeedback') or '')[:80]}"
            return text, int((d.get("usageMetadata") or {}).get("totalTokenCount") or 0), ""
        last = f"{r.status_code} " + (STATUS.findall(r.text) or [""])[0]
        if r.status_code not in (429, 500, 502, 503, 504):
            break
        time.sleep(20 * (i + 1))
    return "", 0, last


def nums(text: str) -> Counter:
    return Counter(x.replace(",", "") for x in NUM.findall(text))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2)
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--only", default="mirae")
    a = ap.parse_args()
    since = dt.datetime.now(FR.KST).date() - dt.timedelta(days=a.days)
    items = sorted(FR.LISTERS[a.only](since), key=lambda x: x["date"], reverse=True)[:a.n]
    print(f"[read-test] {FR.BROKERS[a.only]} 목록에서 {len(items)}건")
    bad = 0
    for it in items:
        r = FR._get("GET", it["pdf_url"], headers={"Referer": it.get("page_url") or ""})
        if not r.content.startswith(b"%PDF"):
            print(f"::warning::[read-test] PDF 아님 — {it['title'][:50]}")
            bad += 1
            continue
        part, total, plain = head_pages(r.content)
        print(f"[read-test] {it['date']} {it['title'][:60]} · 전체 {total}쪽 · 보낸 크기 {len(part) // 1024}KB · pypdf 로 나온 글자 {plain}자")
        got = {}
        for m in MODELS:
            text, tok, err = read(m, part)
            if err:
                print(f"::warning::[read-test]   {m}: 실패 — {err}")
                bad += 1
                continue
            got[m] = nums(text)
            sq = re.sub(r"\s", "", text)
            tick = [t for t in FR._tickers(it["title"]) if t in text]
            who = re.sub(r"\s", "", it.get("analyst") or "")
            print(f"[read-test]   {m}: 글자 {len(sq)}자(한글 {len(re.findall('[가-힣]', sq))}) · 숫자 {sum(got[m].values())}개 · 토큰 {tok} · "
                  f"종목 표시 {'있음' if tick else '없음'} · 분석가 이름 {'있음' if who and who in sq else '없음'}")
        if len(got) == 2:
            x, y = got[MODELS[0]], got[MODELS[1]]
            same, most = sum((x & y).values()), max(sum(x.values()), sum(y.values()), 1)
            print(f"[read-test]   두 모델이 같이 읽은 숫자 {same}/{most} = {same * 100 // most}% · 한쪽만 읽은 숫자 {sum((x - y).values())} · {sum((y - x).values())}개")
    return 1 if bad and not items else 0


if __name__ == "__main__":
    raise SystemExit(main())
