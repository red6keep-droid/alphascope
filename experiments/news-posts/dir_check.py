"""뉴스 글 방향 검사 — 기록만 (2026-11-30).

수집기가 붙인 방향 칸(up · down · neutral)을 다른 회사 작은 모델(Groq GPT-OSS 20B)에 한 번 더 묻고, 답이 칸과 같은지만 남긴다.
- 글을 막지 않는다. 고치지도 않는다. 답은 로그 한 줄과 records.jsonl 의 `dir_check` 칸으로만 간다.
- 글쓰기 · 사실 확인이 모두 Gemini 라, 같은 회사 모델이 같이 놓치는 것을 보려고 다른 회사 모델을 쓴다.
- 키가 없거나 호출이 실패하면 조용히 건너뛴다(알림 없음). 예비 모델로 넘기지 않는다 — 시험한 모델의 답만 모은다.
- 시험(11-23 ~ 29 글 23편, 두 번씩): 칸과 같은 답 17 · 18편, 두 번 답이 같은 글 22편, 글 한 편 약 520토큰 · 0.6초.
  다른 6편 가운데 4편은 칸 쪽이 `숫자가 올랐다`를 up 으로 적은 글(세금 · 관세율)이거나 오름 · 내림이 섞인 글이었다.
"""
import llm_chain

DIRS = ("up", "down", "neutral")
PROMPT = """너는 주식 뉴스 글의 방향을 판정한다. 글이 다루는 종목 · 업종 · 시장의 주가에 오름 쪽 소식이면 up, 내림 쪽 소식이면 down, 어느 쪽도 아니거나 양쪽이 섞여 가릴 수 없으면 neutral. 글에 적힌 사실만 보고 판정한다.
JSON 한 개만 답한다: {{"direction": "up" | "down" | "neutral", "reason": "한 문장"}}

제목: {title}
업종: {sector}
종목: {stocks}

{body}"""
_pool = None


def _valid(v):
    if not isinstance(v, dict) or v.get("direction") not in DIRS:
        raise ValueError("direction 칸이 up · down · neutral 이 아님")


def ask(post, log=print):
    """→ {"got", "same", "reason", "model"} 또는 None(건너뜀). 예외를 밖으로 내지 않는다."""
    global _pool
    try:
        if _pool is None:
            _pool = llm_chain.LLMPool("check-small", label="뉴스 방향 검사", quiet=True)
        v = _pool.generate_json(PROMPT.format(
            title=post.get("title") or "", sector=post.get("sector") or "-",
            stocks=", ".join(s.get("name") or "" for s in post.get("stocks") or []) or "-", body=post.get("body") or ""),
            temperature=0.0, validate=_valid, max_tokens=600)
    except Exception as e:  # noqa: BLE001 — 기록용 검사라 발행을 멈추지 않는다
        log(f"방향 검사 건너뜀 — {str(e)[:120]}")
        return None
    out = {"got": v["direction"], "same": v["direction"] == post.get("direction"),
           "reason": str(v.get("reason") or "")[:200], "model": _pool.last_model}
    log(f"방향 검사 {'같음' if out['same'] else '다름'} — 칸 {post.get('direction')} · 모델 {out['got']} · {post.get('slug')}"
        + ("" if out["same"] else f" · {out['reason']}"))
    return out
