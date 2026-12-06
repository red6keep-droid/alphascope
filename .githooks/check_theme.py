"""테마 원본 대조 — 커밋에 테마 파일이 들어가면, 커밋할 내용 그대로 build_theme.py --check 를 돌린다.

index.html 은 원본(alphaflow-home.html · build_theme.py · 검색 CSS/JS · index.indie-backup.html)으로 만든 결과물이다.
index.html 만 고쳤거나, 원본만 고치고 index.html 을 다시 만들지 않았으면 커밋을 멈춘다.
"""
import difflib
import os
import subprocess
import sys
import tempfile

FILES = ["index.html", "alphaflow-home.html", "build_theme.py", "index.indie-backup.html",
         "experiments/site-search/search.css", "experiments/site-search/search.js"]


def git(*a):
    return subprocess.run(["git", *a], capture_output=True)


def main():
    staged = git("diff", "--cached", "--name-only").stdout.decode("utf-8", "replace").split("\n")
    if not set(staged) & set(FILES):
        return
    with tempfile.TemporaryDirectory() as d:
        for f in FILES:
            r = git("show", ":" + f)   # 커밋될 내용(스테이징 판)
            if r.returncode:
                print(f"[테마 검사] {f} 를 읽지 못했습니다 — 건너뜀")
                return
            os.makedirs(os.path.dirname(os.path.join(d, f)) or d, exist_ok=True)
            with open(os.path.join(d, f), "wb") as fh:
                fh.write(r.stdout)
        idx = os.path.join(d, "index.html")
        with open(idx, encoding="utf-8") as fh:
            want = fh.read()   # 커밋될 index.html
        r = subprocess.run([sys.executable, "build_theme.py"], cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            print("[테마 검사] 커밋을 멈춥니다 — build_theme.py 가 테마를 만들지 못했습니다.")
            print((r.stdout + r.stderr).rstrip())
            sys.exit(1)
        with open(idx, encoding="utf-8") as fh:
            got = fh.read()    # 원본으로 다시 만든 것
    if got != want:
        a, b = want.split("\n"), got.split("\n")
        hunks = [o for o in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o[0] != "equal"]
        print(f"[테마 검사] 커밋을 멈춥니다 — 커밋할 index.html 이 원본으로 다시 만든 것과 {len(hunks)}군데 다릅니다 (< index.html · > 원본으로 만든 것)")
        for tag, i1, i2, j1, j2 in hunks[:6]:
            print(f"  --- index.html {i1 + 1}줄")
            for x in a[i1:i2][:3]:
                print("  < " + x.strip()[:110])
            for x in b[j1:j2][:3]:
                print("  > " + x.strip()[:110])
        print("  index.html 만 고쳤으면 → 그 수정을 원본(alphaflow-home.html · build_theme.py · experiments/site-search/)에 옮기고 python build_theme.py")
        print("  원본만 고쳤으면 → python build_theme.py 로 index.html 을 다시 만들어 같이 git add")
        sys.exit(1)


if __name__ == "__main__":
    main()
