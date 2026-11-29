"""댓글 블로그 파일 만들기 — 목업(mock_comments.py)의 CSS 를 그대로 뽑아 board/board.css 로 (2026-11-29).

    python experiments/comments/build_board.py

- 목업 = 실제 화면이 같은 값을 쓰게 하려고 CSS 는 손으로 옮기지 않는다. 목업 CSS 를 고치면 이 스크립트를 다시 돌린다.
- board.js 는 손으로 쓴 파일(같은 폴더). 둘 다 img.newfact.app/board/ 로 올린다(experiments/img_store.py SOURCES).
- 테마는 다 만든 뒤 마지막에 이 두 파일을 불러오는 줄만 넣는다(기획 댓글-토론방-기획.md 8절 5번).
"""
import importlib.util
import os
import re
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "board")


def load_mock():
    warnings.filterwarnings("ignore", category=SyntaxWarning)
    spec = importlib.util.spec_from_file_location("mock_comments", os.path.join(HERE, "mock_comments.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def css(m):
    raw = m.CSS + m.CC_CSS + m.PAGE_CSS   # stk_css() 는 CSS 안에 이미 들어 있다
    raw = re.sub(r"</?style>", "", raw)
    return "/* Newfact 댓글 — experiments/comments/build_board.py 가 목업 CSS 에서 뽑은 파일. 손으로 고치지 말 것 */\n" + raw.strip() + "\n"


def main():
    m = load_mock()
    os.makedirs(OUT, exist_ok=True)
    c = css(m)
    open(os.path.join(OUT, "board.css"), "w", encoding="utf-8").write(c)
    print(f"[board] board.css {len(c.encode()) // 1024}KB")


if __name__ == "__main__":
    main()
