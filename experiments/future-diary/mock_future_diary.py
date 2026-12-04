"""칼럼(가칭 미래 일기) — 글 목업. 비공개 문서 저장소의 초안(마크다운)을 강좌 글과 같은 렌더러로 그린다.

    python experiments/future-diary/mock_future_diary.py

- 원본 = ../alphascope-docs/doc/기획/미래-일기/*-초안.md (강좌 초안과 같은 표시 문법: ==형광펜== · !!강조색!! · ++밑줄++ ·
  `> {캐릭터} 문장` 강조 줄 · `> 💬{캐릭터} 문장` 말풍선 · [대결] · [그래프] · `- [v]` 체크 목록 · `## 📌` 자료 및 한계).
- 그리기 = course/render_course.render 그대로(캐릭터 · 소품 아이콘 · 색을 강좌와 한 곳에서 관리). `### 발행 전 확인` 아래는 뺀다.
- 결과 = output/mock_future_*.html (커밋하지 않음 — 발행 전 글). AI 0.
"""
import glob
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.normpath(os.path.join(BASE, "..", "..", "..", "alphascope-docs", "doc", "기획", "미래-일기"))
sys.argv = sys.argv[:1]   # render_course 가 첫 인자를 초안 폴더로 읽지 않게
sys.path.insert(0, os.path.join(BASE, ".."))
sys.path.insert(0, os.path.join(BASE, "..", "course"))
import design_kit as dk  # noqa: E402
import render_course as RC  # noqa: E402

OUT = os.path.join(BASE, "output")
NAMES = {"산타-랠리-2026-초안.md": "mock_future_santa.html"}


def main():
    os.makedirs(OUT, exist_ok=True)
    files = sorted(glob.glob(os.path.join(DOCS, "*-초안.md")))
    if not files:
        sys.exit(f"초안이 없다: {DOCS} (alphascope-docs 를 pull 했는지)")
    for f in files:
        RC.CUR_FILE = os.path.basename(f)
        title, body = RC.render(open(f, encoding="utf-8").read(), {}, "#")
        body = ('<span data-head-label="칼럼" hidden></span>' + RC.title_block(title) + body)
        dst = NAMES.get(os.path.basename(f), "mock_future_" + os.path.splitext(os.path.basename(f))[0] + ".html")
        path = dk.write_mock(body, os.path.join(OUT, dst), title)
        if path:
            pg = open(path, encoding="utf-8").read().replace("</body>", RC.MOCK_HEAD_JS + "</body>", 1)
            open(path, "w", encoding="utf-8").write(pg)
        print(f"[칼럼] {title} → {path}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
