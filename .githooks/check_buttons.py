"""버튼 공통 규칙 검사 — 이번 커밋에 더한 줄에 검은 바탕 버튼이 새로 들어오면 막는다.

가이드라인 10절(2026-12-01): 버튼은 흰 바탕 · 1px #111 테두리 · 굵게(실행) 또는 1px #E2E8F0 · 회색(물러서기).
검은 바탕(#111 · #000)은 화면 아래 `목록` 버튼(.post-nav-list) 하나만. 목업 결과물(output/) · 테마 미리보기는 보지 않는다.
"""
import re
import subprocess
import sys

SKIP = ("/output/", "preview.html")
EXT = (".html", ".py", ".js", ".css")
BTN = re.compile(r"(btn|button|submit|bar-main)", re.I)
BLACK = re.compile(r"background(?:-color)?\s*:\s*#(?:111|000)(?:000)?\b", re.I)
ALLOW = ("post-nav-list",)


def main():
    out = subprocess.run(["git", "diff", "--cached", "-U0", "--no-color"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    path, bad = "", []
    for line in out.split("\n"):
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else ""
            continue
        if not path or not path.endswith(EXT) or any(s in path for s in SKIP) or not line.startswith("+"):
            continue
        t = line[1:]
        if BLACK.search(t) and BTN.search(t) and not any(a in t for a in ALLOW):
            bad.append(f"{path}: {t.strip()[:110]}")
    if bad:
        print("[버튼 검사] 검은 바탕 버튼은 `목록` 버튼만 씁니다(가이드라인 10절). 흰 바탕 · 1px #111 테두리로 바꾸세요:")
        for b in bad:
            print("  " + b)
        sys.exit(1)


if __name__ == "__main__":
    main()
