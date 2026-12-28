"""캐릭터로 글 · 답글 올리기 — 새 댓글 서버 운영 주소 POST /v1/admin/post {as, key, title, text, sym} · /v1/admin/reply {as, post, text}.

운영 키 = BOARD_ADMIN_KEY(GitHub 시크릿 · 댓글 서버 ADMIN_KEY 와 같은 값). 이 PC 에는 없다 — GitHub 실행에서만 올린다.
"""
import os

import requests

API = os.environ.get("BOARD_API", "https://api.newfact.app").rstrip("/")


def _post(path, body):
    k = os.environ.get("BOARD_ADMIN_KEY", "").strip()
    if not k:
        raise RuntimeError("BOARD_ADMIN_KEY 없음")
    r = requests.post(API + path, json=body, timeout=60,
                      headers={"Authorization": f"Bearer {k}", "User-Agent": "Newfact-characters/1.0"})
    if r.status_code >= 400:
        raise RuntimeError(f"{r.status_code} {(r.json() if r.headers.get('content-type', '').startswith('application/json') else {}).get('error', '')}")
    return r.json()


def post_as(char_id, key, title, text, sym=None):
    body = {"as": char_id, "key": key, "title": title, "text": text}
    if sym:
        body["sym"] = sym.upper()
    return _post("/v1/admin/post", body)


def reply_as(char_id, post_id, text):
    """가상 투자자가 가상 투자자 글 아래에 답글 — 자기 글에 달린 독자 답글에 답할 때."""
    return _post("/v1/admin/reply", {"as": char_id, "post": post_id, "text": text})


def _flush():
    """이름이 바뀐 지난 댓글 파일을 15개씩 다시 만든다 — 남은 목록은 서버 stale 표에 있어 끊겨도 다시 돌리면 이어 간다."""
    n = None
    for _ in range(200):
        n = _post("/v1/admin/flush", {"max": 15})["pending"]
        if not n:
            return
    raise RuntimeError(f"지난 댓글 파일 {n}개 남음")


def sync_profiles(chars):
    """캐릭터 카드의 이름 · 그림 · 소개를 서버 프로필에 맞춘다 — 서버가 지난 댓글 파일도 새 이름 · 그림으로 다시 만든다."""
    for c in chars:
        r = _post("/v1/admin/char", {"uid": c["id"], "nick": c["name"], "ava": c["avatar"], "intro": c["intro"]})
        print(f"  {r['uid']} = {r['nick']} · {r['ava']} · 남은 파일 {r.get('pending', 0)}", flush=True)
    _flush()
    _post("/v1/admin/feed", {})   # 토론방 모음 파일도 새 이름으로
    print("  지난 댓글 파일 · 모음 파일 끝")


if __name__ == "__main__":   # python board_post.py = 프로필 맞추기(characters.yml 의 profiles)
    import characters_check as CC
    sync_profiles(CC.load()["chars"])
