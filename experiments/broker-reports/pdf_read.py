"""글자가 도형으로 그려진 PDF(글꼴 0개 — pypdf 로 글자가 안 나옴)를 Gemini 에 쪽째 넘겨 글자로 읽는다.

    text, model, err = read_text(pdf_bytes)

- 첫 두 쪽만 잘라 PDF 그대로 보낸다(약 800KB). 호출당 약 5천 토큰(입력 쪽 그림 + 옮겨 적은 글자).
- 모델 = 3.5 lite 먼저, 막히면 3.1 lite. 두 건 시험에서 3.5 lite 가 더 빠짐없이 읽었다(3.1 lite 는 분석가 이름 · 표 일부를 놓침).
- 읽은 글자는 호출한 쪽이 숫자 · 논리를 뽑는 데만 쓰고 버린다(저장 · 로그 X). 원문 겹침 검사 · 없는 숫자 거르기도 이 글자에 대고 한다.
"""
from __future__ import annotations

import base64
import io
import re
import time

import pypdf
import requests

import llm_chain

STEPS = ["gemini-lite", "gemini-lite31"]   # llm_chain.STEPS 이름 — 사용량(USAGE)도 이 이름에 적는다
PAGES = 2
PROMPT = ("이 PDF 쪽에 보이는 글자를 빠짐없이 그대로 옮겨 적어라. 표는 줄마다 칸을 ` | ` 로 나눠 적는다. "
          "숫자는 보이는 그대로(쉼표 · 소수점 · 부호 포함). 그래프 안의 눈금 숫자는 적지 않는다. 설명 · 머리말 없이 옮긴 글자만.")
_STATUS = re.compile(r'"status":\s*"([A-Z_]+)"')


def head_pages(pdf: bytes, n: int = PAGES) -> bytes:
    r = pypdf.PdfReader(io.BytesIO(pdf))
    w = pypdf.PdfWriter()
    for p in r.pages[:n]:
        w.add_page(p)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def _call(step: str, part: bytes) -> tuple[str, str]:
    """→ (읽은 글자, 오류). 503 · 분당 429 는 세 번까지 다시, 하루 한도는 바로 다음 모델로."""
    model = llm_chain.STEPS[step]["model"]
    keys = llm_chain.gemini_keys()
    if not keys:
        return "", "GEMINI_API_KEY 없음"
    body = {"contents": [{"role": "user", "parts": [
        {"inline_data": {"mime_type": "application/pdf", "data": base64.b64encode(part).decode()}}, {"text": PROMPT}]}],
        "generationConfig": {"temperature": 0, "maxOutputTokens": 8000}}
    use, last = llm_chain.USAGE[step], ""
    for i in range(3):
        try:
            r = requests.post(llm_chain.GEMINI_URL.format(model=model), params={"key": keys[0]}, json=body, timeout=300)
            use["req"] += 1
        except requests.RequestException as e:
            last = f"네트워크 {type(e).__name__}"
            time.sleep(20 * (i + 1))
            continue
        if r.status_code == 200:
            d = r.json()
            use["tok"] += int((d.get("usageMetadata") or {}).get("totalTokenCount") or 0)
            try:
                return "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"] if not p.get("thought")), ""
            except Exception:  # noqa: BLE001 — 안전 차단 등으로 본문이 없는 응답
                return "", "빈 응답"
        last = f"{r.status_code} " + (_STATUS.findall(r.text) or [""])[0]
        if r.status_code == 503:
            use["busy"] += 1
        if r.status_code not in (429, 500, 502, 503, 504) or "PerDay" in r.text:
            break
        time.sleep(20 * (i + 1))
    return "", last


def read_text(pdf: bytes, steps: list[str] | None = None) -> tuple[str, str, str]:
    """→ (읽은 글자, 읽은 모델, 오류). 모든 모델이 실패하면 글자 "" 와 마지막 오류."""
    part, err = head_pages(pdf), ""
    for step in steps or STEPS:
        text, err = _call(step, part)
        llm_chain.USAGE[step]["fail" if err else "ok"] += 1
        if not err:
            return text, llm_chain.STEPS[step]["model"], ""
        print(f"[pdf-read] {step} 실패 — {err}")
    return "", "", err
