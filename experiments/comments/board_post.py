"""캐릭터로 글 올리기 — 새 댓글 서버 운영 주소 POST /v1/admin/post {as, key, title, text, sym}.

운영 키 = BOARD_ADMIN_KEY(GitHub 시크릿 · 댓글 서버 ADMIN_KEY 와 같은 값). 이 PC 에는 없다 — GitHub 실행에서만 올린다.
"""
import os

import requests

API = os.environ.get("BOARD_API", "https://api.newfact.app").rstrip("/")


def post_as(char_id, key, title, text, sym=None):
    k = os.environ.get("BOARD_ADMIN_KEY", "").strip()
    if not k:
        raise RuntimeError("BOARD_ADMIN_KEY 없음")
    body = {"as": char_id, "key": key, "title": title, "text": text}
    if sym:
        body["sym"] = sym.upper()
    r = requests.post(API + "/v1/admin/post", json=body, timeout=30,
                      headers={"Authorization": f"Bearer {k}", "User-Agent": "Newfact-characters/1.0"})
    if r.status_code >= 400:
        raise RuntimeError(f"{r.status_code} {(r.json() if r.headers.get('content-type', '').startswith('application/json') else {}).get('error', '')}")
    return r.json()
