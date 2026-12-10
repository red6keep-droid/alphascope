"""증권사 리포트 첫 장 → 논리 표(②) 줄: 주장 하나 = 한 줄. AI 가 우리 말로 짧게 적고, 원문과 겹치는 줄은 버린다.

    python experiments/broker-reports/analyze_claims.py --broker kiwoom PDF [PDF ...] [--steps nvidia-nemotron] [--out FILE]

한 줄 칸
  tag        쟁점 꼬리표 — TAGS 중 하나(없으면 "기타" + tag_free)
  dir        이 주장이 주가에 어느 쪽인지(리포트가 그렇게 본 것) — 상승 쪽 · 하락 쪽 · 둘 다
  point      요지 — 우리 말 명사구, 40자 안
  numbers    근거 숫자 [{what, value, unit, period}] — 리포트에 적힌 숫자 그대로
  when       일어남(이미 나온 실적 · 사건) · 예상(앞으로)
  check      우리 데이터로 확인할 수 있는 지표(예 "원/달러 환율", "라면 수출액") — 없으면 ""
  check_when 그 지표를 언제 보면 되는지(예 "4분기 실적 발표", "2027-01 법 시행")

원문 겹침 검사: point · check 에서 빈칸을 뺀 글자가 원문(빈칸 뺀 글자)과 OVERLAP 자 넘게 그대로 이어지면 한 번 고쳐 쓰게 하고,
그래도 겹치면 버리고 개수(`dropped_copied`)만 남긴다. 근거 숫자가 원문에 없으면 그 숫자를 빼고 개수(`dropped_numbers`)를 남긴다.
리포트 문장 · 원문 글자는 결과에 넣지 않는다.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from extract_facts import page_text  # noqa: E402

TAGS = ["환율", "금리", "원자재", "원가", "수요(국내)", "수요(해외)", "가격 인상", "수주", "신제품", "경쟁",
        "규제 · 법 · 정책", "자산효과(증시)", "재고", "설비 · 증설", "주주환원", "지배구조", "일회성 비용",
        "밸류에이션", "실적(지난 분기)", "실적(추정 변경)", "기타"]
DIRS = ["상승 쪽", "하락 쪽", "둘 다"]
WHENS = ["일어남", "예상"]
OVERLAP = 14      # 빈칸 뺀 글자로 이만큼 넘게 원문과 같으면 옮긴 것으로 봄
MAX_CHARS = 7000  # 첫 두 쪽 글자 — 모델 입력 한도 안(약 4천 토큰)

PROMPT = """너는 증권사 리포트를 읽고 '주장'을 표의 줄로 나누는 사람이다. 아래 리포트 글자(PDF 첫 두 쪽)를 읽고,
리포트가 주가 · 실적에 대해 내세운 주장을 하나씩 줄로 나눠 JSON 으로만 답하라.

규칙
- 리포트가 든 주장을 빠짐없이. 같은 주장을 두 줄로 나누지 않는다.
- point 는 우리 말로 새로 쓴 40자 안의 명사구다. 리포트 문장을 그대로 옮기지 않는다(이어지는 10글자 넘게 같으면 안 됨).
- 숫자는 리포트에 적힌 값만 numbers 에 넣는다. 계산하거나 지어내지 않는다.
- dir 은 리포트가 그 주장을 주가에 어느 쪽으로 보았는지다: "상승 쪽" · "하락 쪽" · "둘 다".
- tag 는 아래 목록 중 하나. 맞는 것이 없으면 "기타" 로 하고 tag_free 에 두세 단어.
  {tags}
- when: 이미 일어난 실적 · 사건이면 "일어남", 앞으로의 예상이면 "예상".
- check: 이 주장이 맞는지 리포트 밖의 공개 자료로 확인할 수 있는 지표 이름(예 "원/달러 환율", "라면 수출액", "백화점 매출 증가율"). 없으면 "".
- check_when: 그 지표를 언제 보면 되는지 짧게(예 "4분기 실적 발표", "2027년 1월 법 시행"). 모르면 "".
- 면책 · 컴플라이언스 · 주주 구성 · 주가 표는 주장이 아니다.
- 투자의견 · 목표주가 · 배당수익률 숫자 자체는 다른 표에 따로 적으니 주장으로 넣지 않는다. 목표가 · 추정을 바꾼 '까닭'은 주장이다.
- kind: 종목 하나를 다루면 "기업", 업종이면 "산업", 사건 · 주제 하나를 풀면 "이슈".

답 꼴
{{"kind": "기업", "claims": [{{"tag": "...", "tag_free": "", "dir": "...", "point": "...",
  "numbers": [{{"what": "...", "value": "...", "unit": "...", "period": "..."}}], "when": "...", "check": "...", "check_when": "..."}}]}}

리포트 글자
---
{text}
---"""


def _squash(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


def copied(piece: str, source_sq: str, n: int = OVERLAP) -> str | None:
    """piece 안에 원문과 n 자 넘게 같은 이음이 있으면 그 이음을 돌려준다."""
    p = _squash(piece)
    for i in range(0, max(0, len(p) - n)):
        if p[i:i + n + 1] in source_sq:
            return p[i:i + n + 1]
    return None


def validate(v: dict) -> dict:
    if isinstance(v, list) and len(v) == 1 and isinstance(v[0], dict):
        v = v[0]   # Gemini 3.1 lite 는 답 객체를 목록 한 겹으로 싸서 돌려주는 때가 있다 — 내용은 같으니 벗긴다
    if not isinstance(v, dict) or not isinstance(v.get("claims"), list):
        raise ValueError("claims 목록 없음")
    bad = [c for c in v["claims"] if not isinstance(c, dict) or not c.get("point") or c.get("dir") not in DIRS]
    v["claims"] = [c for c in v["claims"] if c not in bad]   # 빈 줄 · 방향 없는 줄만 빼고 나머지는 살린다(개수는 남김)
    v["invalid"] = v.get("invalid", 0) + len(bad)
    if not v["claims"]:
        raise ValueError("쓸 줄 없음")
    for c in v["claims"]:
        if c.get("tag") not in TAGS:
            c["tag_free"] = c.get("tag_free") or str(c.get("tag") or "")
            c["tag"] = "기타"
        if c.get("when") not in WHENS:
            c["when"] = ""
    return v


REWRITE = """아래 JSON 줄들의 point · check 가 리포트 문장을 그대로 옮겨 쓴 부분이 있다(copied 칸이 옮긴 글자).
뜻은 그대로 두고 point(40자 안 명사구) · check 를 다른 낱말 · 다른 순서로 새로 써라. 다른 칸은 바꾸지 않는다.
답 꼴: {{"claims": [ ...같은 순서, 같은 칸... ]}}
{rows}"""


def _fix_tag(c: dict) -> None:
    """모델이 목록에 있는 쟁점을 '기타'로 적은 경우 — tag_free 낱말이 목록 꼬리표 안에 있으면 그 꼬리표로."""
    if c["tag"] != "기타" or not c.get("tag_free"):
        return
    for t in TAGS[:-1]:
        parts = [p for p in re.split(r"[ ·()]+", t) if len(p) >= 2]
        if any(p in c["tag_free"] for p in parts):
            c["tag"], c["tag_free"] = t, ""
            return


def _check_numbers(c: dict, src_digits: str) -> int:
    """근거 숫자가 원문에 있는지 — 숫자 글자(쉼표 · 빈칸 뺌)가 원문에 없으면 그 숫자를 뺀다. 뺀 개수를 돌려준다."""
    keep, gone = [], 0
    for n in c.get("numbers") or []:
        d = re.sub(r"[,\s]", "", str(n.get("value", "")))
        d = re.sub(r"[^\d.\-~]", "", d)
        if d and re.sub(r"[^\d.]", "", d) and all(x in src_digits for x in re.split(r"[~\-]", d) if x):
            keep.append(n)
        else:
            gone += 1
    c["numbers"] = keep
    return gone


def analyze(pdf, pool, steps=None, facts: dict | None = None, text: str | None = None) -> dict:
    text = text if text is not None else page_text(pdf)   # text = pdf_read 로 읽은 글자(글자 없는 PDF)
    src = text[:MAX_CHARS]
    v = pool.generate_json(PROMPT.format(tags=" · ".join(TAGS), text=src), validate=validate, steps=steps)
    model, rewrite_model = pool.last_model, None   # 논리를 뽑은 모델 — 고쳐 쓰기 호출이 last_model 을 바꾸기 전에 잡는다
    src_sq = _squash(text)
    src_digits = re.sub(r"[,\s]", "", text)

    def split(claims):
        keep, bad = [], []
        for c in claims:
            hit = copied(c.get("point", ""), src_sq) or copied(c.get("check", ""), src_sq)
            (bad if hit else keep).append({**c, **({"copied": hit} if hit else {})})
        return keep, bad

    keep, bad = split(v["claims"])
    if bad:  # 옮긴 줄은 한 번 고쳐 쓰게 — 그래도 겹치면 버리고 개수만 남김
        try:
            w = pool.generate_json(REWRITE.format(rows=json.dumps({"claims": bad}, ensure_ascii=False)), validate=validate, steps=steps)
            rewrite_model = pool.last_model
            k2, bad = split([{k: x for k, x in c.items() if k != "copied"} for c in w["claims"]])
            keep += k2
        except Exception as e:  # noqa: BLE001
            print(f"[broker-claims] 고쳐 쓰기 실패 — {str(e)[:120]}")
    gone = 0
    for c in keep:
        _fix_tag(c)
        gone += _check_numbers(c, src_digits)
    kind = v.get("kind") or ""
    if facts is not None and facts.get("text_ok") and not facts.get("rating") and not facts.get("target") and kind == "기업":
        kind = "이슈"  # 의견 · 목표가 없는 종목 글 = 이슈 노트
    return {"kind": kind, "claims": keep, "dropped_copied": len(bad), "dropped_numbers": gone, "dropped_invalid": v.get("invalid", 0), "model": model,
            **({"rewrite_model": rewrite_model} if rewrite_model else {})}


def _load_env(path: str) -> None:
    """로컬 시험용 — .env 의 값을 환경에 넣는다(값은 찍지 않는다)."""
    if not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$", line)
        if m and m.group(2) and m.group(1) not in os.environ:
            os.environ[m.group(1)] = m.group(2).strip().strip('"').strip("'")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("pdfs", nargs="+")
    ap.add_argument("--broker", required=True)
    ap.add_argument("--chain", default="json-lite")
    ap.add_argument("--steps", default="", help="사슬 가운데 이 단계만(쉼표)")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    _load_env(os.path.join(os.path.dirname(os.path.dirname(HERE)), ".env"))
    from llm_chain import LLMPool  # noqa: E402
    from extract_facts import extract  # noqa: E402
    pool = LLMPool(a.chain, label="broker-claims")
    steps = [s for s in a.steps.split(",") if s] or None
    res = []
    for p in a.pdfs:
        b = a.broker if a.broker != "auto" else ("kiwoom" if os.path.basename(p).startswith("kw_") else "hmsec")
        r = {"file": os.path.basename(p), "facts": extract(b, p)}
        try:
            r.update(analyze(p, pool, steps, r["facts"]))
        except Exception as e:  # noqa: BLE001
            r["error"] = str(e)[:200]
        print(json.dumps(r, ensure_ascii=False))
        res.append(r)
    if a.out:
        json.dump(res, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
