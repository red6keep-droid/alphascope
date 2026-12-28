"""댓글 블로그 파일 만들기 — 목업(mock_comments.py)의 CSS 를 그대로 뽑아 board/board.css 로 (2026-11-29).

    python experiments/comments/build_board.py

- 목업 = 실제 화면이 같은 값을 쓰게 하려고 CSS 는 손으로 옮기지 않는다. 목업 CSS 를 고치면 이 스크립트를 다시 돌린다.
- board.js 는 손으로 쓴 파일(같은 폴더). `--deploy` = 둘 다 R2 `newfact-board` 의 ui/ 로 올림 → https://board.newfact.app/ui/board.js
  (브라우저 5분 · Cloudflare 캐시 규칙 `board 캐시` 가 원본 머리말을 따름. img.newfact.app 는 도메인 브라우저 캐시 4시간이 덮어써서 안 씀)
- 스티커 · 프로필 그림 = img.newfact.app/board/stickers · avatars (experiments/img_store.py).
- 테마는 다 만든 뒤 마지막에 이 두 파일을 불러오는 줄만 넣는다(기획 댓글-토론방-기획.md 8절 5번).
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "board")


def load_mock():
    warnings.filterwarnings("ignore", category=SyntaxWarning)
    spec = importlib.util.spec_from_file_location("mock_comments", os.path.join(HERE, "mock_comments.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def load_board_mock():
    """토론방 목업(mock_board.py) — 탭 · 라벨 · 카드 줄 CSS 와 탭 아이콘을 그대로 가져온다."""
    warnings.filterwarnings("ignore", category=SyntaxWarning)
    spec = importlib.util.spec_from_file_location("mock_board", os.path.join(HERE, "mock_board.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def room_icons(b):
    """board.js `var ROOM_ICO = {…};` 줄 = 목업 mock_board.ROOMS 의 아이콘(국기 · 색 면 상자)."""
    import json
    js = json.dumps({k: ico for k, _, ico in b.ROOMS if ico}, ensure_ascii=False)
    f = os.path.join(OUT, "board.js")
    s = open(f, encoding="utf-8").read()
    s2 = re.sub(r"var ROOM_ICO = \{.*?\};(?=   // @ROOM_ICO)", lambda _: "var ROOM_ICO = " + js + ";", s, count=1, flags=re.S)
    if s2 == s and "var ROOM_ICO = " + js + ";" not in s:
        raise SystemExit("[board] board.js 의 ROOM_ICO 자리를 못 찾음")
    open(f, "w", encoding="utf-8").write(s2)


def css(m, b=None):
    raw = m.CSS + m.CC_CSS + m.PAGE_CSS + (b.CSS + b.PICK_CSS if b else "")   # PICK_CSS = 글쓰기 쓸 곳 칸 · 고르기 창(12-23)   # stk_css() 는 CSS 안에 이미 들어 있다 · b = 토론방 목업
    raw = re.sub(r"</?style>", "", raw)
    extra = os.path.join(OUT, "board-extra.css")   # 목업이 페이지 안 <style> 로 둔 두 줄(board.js 쪽에서 씀)
    if os.path.exists(extra):
        raw += "\n" + open(extra, encoding="utf-8").read()
    return "/* Newfact 댓글 — experiments/comments/build_board.py 가 목업 CSS 에서 뽑은 파일. 손으로 고치지 말 것 */\n" + raw.strip() + "\n"


def main():
    m = load_mock()
    b = load_board_mock()
    os.makedirs(OUT, exist_ok=True)
    room_icons(b)
    c = css(m, b)
    open(os.path.join(OUT, "board.css"), "w", encoding="utf-8").write(c)
    print(f"[board] board.css {len(c.encode()) // 1024}KB")
    if "--deploy" in sys.argv:
        deploy()


def put(f, name, ctype):
    """파일 하나를 board.newfact.app/ui/<name> 으로 올린다(브라우저 캐시 5분) — 댓글 코드 · 종목 페이지의 모의투자 주문 창이 함께 씀."""
    infra = os.path.join(HERE, "..", "..", "infra", "board")   # wrangler.toml(red6 계정) 자리에서 돌린다
    cmd = [shutil.which("npx") or "npx", "wrangler", "r2", "object", "put", f"newfact-board/ui/{name}", "--remote", "--file", os.path.abspath(f),
           "--content-type", ctype, "--cache-control", "public, max-age=300"]
    r = subprocess.run(cmd, cwd=infra, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit(f"[board] {name} 올리기 실패\n{r.stderr[-800:]}")
    print(f"[board] 올림 → https://board.newfact.app/ui/{name}")


def deploy():
    for name, ctype in (("board.css", "text/css; charset=utf-8"), ("board.js", "application/javascript; charset=utf-8")):
        f = os.path.join(OUT, name)
        if not os.path.exists(f):
            print(f"[board] {name} 없음 — 건너뜀")
            continue
        put(f, name, ctype)


if __name__ == "__main__":
    main()
