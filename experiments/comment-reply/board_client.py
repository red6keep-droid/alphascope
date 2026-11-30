"""새 댓글(Cloudflare Worker newfact-board) 운영 클라이언트 — 댓글 봇이 Firestore 대신 쓰는 길 (2026-11-30)

    GET  /v1/admin/new?since=ms   새 글 · 답글(만든 시각 순, 한 번에 200까지). 답글엔 그 글(post: 제목 · 내용 · 캐릭터 글인지)
    POST /v1/admin/reply {post, text}   운영자(Newfact) 답글 — 독자 글 · 답글 줄기 모두 그 글 아래
    POST /v1/admin/hide  {item}         가리기(스팸) — 지우지 않아 운영 현황 `가려진 글` 에서 되살릴 수 있다

환경변수:
    BOARD_ADMIN_KEY   운영 키 (Worker 비밀값 ADMIN_KEY 와 같은 값 — GitHub 시크릿)
    BOARD_API         (선택) 기본 https://api.newfact.app
"""

import os

import requests

DEFAULT_API = "https://api.newfact.app"
UA = {"User-Agent": "Newfact-comment-bot/1.0"}


class BoardClient:
    def __init__(self, key=None, api=None):
        self.key = key or os.environ.get("BOARD_ADMIN_KEY", "").strip()
        if not self.key:
            raise RuntimeError("BOARD_ADMIN_KEY 가 없습니다.")
        self.api = (api or os.environ.get("BOARD_API") or DEFAULT_API).rstrip("/")

    def _call(self, method, path, body=None):
        r = requests.request(method, self.api + path, json=body, timeout=30,
                             headers={**UA, "Authorization": f"Bearer {self.key}"})
        if r.status_code >= 400:
            try:
                msg = r.json().get("error") or r.text[:120]
            except ValueError:
                msg = r.text[:120]
            raise RuntimeError(f"{method} {path} → {r.status_code} {msg}")
        return r.json()

    def list_new(self, since_ms):
        """since_ms 보다 뒤에 만든 글 · 답글 전부(200개씩 이어 받음)."""
        out, since = [], int(since_ms or 0)
        for _ in range(50):   # 한 번에 1만 개까지 — 그 너머는 다음 실행이 이어 읽는다
            items = self._call("GET", f"/v1/admin/new?since={since}").get("items") or []
            out += items
            if len(items) < 200:
                break
            since = items[-1]["created"]
        return out

    def reply(self, post_id, text):
        return self._call("POST", "/v1/admin/reply", {"post": post_id, "text": text})

    def hide(self, item_id):
        return self._call("POST", "/v1/admin/hide", {"item": item_id})
