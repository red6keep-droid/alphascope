"""푸시 때 불러오기 검사 — 우리 파일을 못 찾는 import 를 정기 실행 전에 잡는다 (2026-11-30).

    python .github/scripts/import_check.py          # 저장소 맨 위에서. 실패하면 종료 코드 1 · ::error:: 줄

왜: 11-30 공용 장 달력(experiments/market_calendar.py)을 새로 만들고 불러오는 곳을 늘렸는데
  ① kr-stocks 첫 단계는 파일 몇 개만 받아 와서(sparse-checkout) `No module named 'market_calendar'` 로 한국 발행이 통째로 멈췄고
  ② 시황 해설(build_briefing.py)은 경로를 잡기 전에 불러와 같은 오류 — `실패해도 넘어감` 단계라 조용히 빠졌다.
  문법 검사(py_compile)는 둘 다 못 잡는다. 실제로 불러와 봐야 안다.

검사 두 가지
  A. 파일 몇 개만 받는 잡(워크플로의 sparse-checkout 목록): 그 파일들만 빈 폴더에 두고 목록 속 .py 를 하나씩 실행해 본다.
     폴더로 받는 잡(cone — `sparse-checkout-cone-mode: false` 가 없음)은 깃처럼 위 폴더들의 바로 아래 파일도 함께 두고,
     그 잡이 부르는 .py(워크플로 · 받은 .sh 에 이름이 나오는 것)만 연다 — 폴더에 딸려 온 안 쓰는 파일은 거짓 경보.
  B. 저장소 전체: 모든 .py 를 `python 그파일.py` 와 같은 경로로 열되 `__main__` 이 아닌 이름으로 연다(본 작업 안 돎).
판정: `No module named X` · `cannot import name … from X` 에서 X 가 **우리 저장소 파일**일 때만 실패.
  외부 라이브러리 없음(이 검사엔 설치 안 함) · 자료 파일 없음 · 비밀값 없음 같은 다른 오류는 무시한다 — 거짓 경보를 막으려고.
안전: 네트워크를 막고(소켓 연결 = 오류), 파일 하나당 20초 · 표준 입력 없음. 실행기는 매번 새로 받은 사본이라 써도 남지 않는다.
"""

import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.getcwd()
SKIP_PARTS = {"output", "__pycache__", "node_modules", ".git", "_quarantine"}   # _quarantine = 지우기 전 떼어 둔 파일(안 돌림)
TIMEOUT = 20

# 파일 하나를 `python 그파일.py` 처럼(첫 경로 = 그 파일 폴더) 열되 본 작업(__main__)은 돌리지 않는다. 네트워크는 막는다.
RUNNER = r"""
import os, runpy, socket, sys, traceback
def _no_net(*a, **k):
    raise OSError("import_check: 네트워크 막음")
socket.socket.connect = _no_net
socket.create_connection = _no_net
socket.getaddrinfo = _no_net
path = sys.argv[1]
sys.argv = [path]
sys.path[0] = os.path.dirname(os.path.abspath(path))
try:
    runpy.run_path(path, run_name="__import_check__")
except ImportError as e:
    print("IMPORT_ERROR\t" + type(e).__name__ + "\t" + str(getattr(e, "name", "") or "") + "\t" + str(e).replace("\n", " "))
except BaseException:
    pass
"""


def py_files(base="."):
    out = []
    for p in glob.glob(os.path.join(base, "**", "*.py"), recursive=True):
        if not SKIP_PARTS & set(os.path.normpath(p).split(os.sep)):
            out.append(os.path.normpath(p))
    return sorted(out)


def local_names(files):
    """우리 저장소에 있는 모듈 이름 — 파일 이름 · 파이썬 파일이 든 폴더 이름."""
    names = set()
    for f in files:
        names.add(os.path.splitext(os.path.basename(f))[0])
        names.update(os.path.normpath(os.path.dirname(f)).split(os.sep))
    names.discard(".")
    names.discard("")
    return names


def run_one(path, cwd, local):
    try:
        r = subprocess.run([sys.executable, "-c", RUNNER, path], cwd=cwd, capture_output=True, text=True,
                           timeout=TIMEOUT, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None
    for line in r.stdout.splitlines():
        if not line.startswith("IMPORT_ERROR\t"):
            continue
        _, kind, name, msg = (line.split("\t", 3) + ["", "", ""])[:4]
        if kind == "ModuleNotFoundError":
            top = (name or "").split(".")[0]
        else:   # cannot import name 'x' from 'mod' (...)
            m = re.search(r"from '([^']+)'", msg)
            top = m.group(1).split(".")[0] if m else ""
        if top and top in local:
            return msg
    return None


def sparse_jobs():
    """워크플로마다 sparse-checkout 목록 → [(워크플로, 목록, 폴더로 받는지(cone))]."""
    jobs = []
    for wf in sorted(glob.glob(".github/workflows/*.yml")):
        lines = open(wf, encoding="utf-8").read().splitlines()
        for i, ln in enumerate(lines):
            m = re.match(r"\s*sparse-checkout:\s*(.*)$", ln)
            if not m:
                continue
            one = m.group(1).split("#", 1)[0].strip()
            ind = len(ln) - len(ln.lstrip())
            step = []   # 같은 with: 묶음의 나머지 줄 — cone 여부를 여기서 읽는다
            for nxt in lines[i + 1:]:
                if nxt.strip() and len(nxt) - len(nxt.lstrip()) < ind:
                    break
                step.append(nxt)
            cone = not any(re.match(r"\s*sparse-checkout-cone-mode:\s*['\"]?false", x) for x in step)
            if one and one != "|":   # 한 줄 꼴 `sparse-checkout: 파일`
                jobs.append((wf, [one], cone))
                continue
            items = []
            for nxt in lines[i + 1:]:
                if nxt.strip() and len(nxt) - len(nxt.lstrip()) <= ind:
                    break
                s = nxt.split("#", 1)[0].strip()
                if s:
                    items.append(s)
            jobs.append((wf, items, cone))
    return jobs


def cone_parents(items):
    """폴더로 받을 때 깃이 함께 주는 파일 — 저장소 맨 위와 위 폴더들의 바로 아래 파일."""
    dirs = {"."}
    for it in items:
        d = os.path.dirname(it.strip("/"))
        while d:
            dirs.add(d)
            d = os.path.dirname(d)
    return [os.path.normpath(p) for d in sorted(dirs) for p in glob.glob(os.path.join(d, "*")) if os.path.isfile(p)]


def called(wf, tmp, pys):
    """그 워크플로가 부르는 .py — 워크플로와, 거기서 부르는 .sh 에 파일 이름이 나오는 것."""
    text = open(wf, encoding="utf-8").read()
    for sh in glob.glob(os.path.join(tmp, "**", "*.sh"), recursive=True):
        if os.path.basename(sh) in text:
            text += open(sh, encoding="utf-8", errors="ignore").read()
    return [p for p in pys if re.search(r"(?<![\w-])" + re.escape(os.path.basename(p)), text)]


def check_sparse(local):
    bad = []
    for wf, items, cone in sparse_jobs():
        tmp = tempfile.mkdtemp(prefix="sparse_")
        try:
            got = []
            for it in items + (cone_parents(items) if cone else []):
                for src in glob.glob(it.lstrip("/"), recursive=True) or []:
                    dst = os.path.join(tmp, src)
                    if os.path.isdir(src):
                        shutil.copytree(src, dst, dirs_exist_ok=True)
                    else:
                        os.makedirs(os.path.dirname(dst), exist_ok=True)
                        shutil.copy2(src, dst)
                    got.append(src)
            pys = called(wf, tmp, py_files(tmp)) if cone else py_files(tmp)
            for p in pys:
                msg = run_one(os.path.relpath(p, tmp), tmp, local)
                if msg:
                    bad.append(f"{wf}: 일부만 받는 단계에서 {os.path.relpath(p, tmp)} 가 못 불러옴 — {msg} (sparse-checkout 목록에 그 파일 추가)")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return bad


def entrypoints(files):
    """B 에서 열어 볼 파일 = 직접 실행되는 파일(`__main__` 이 있음) · 아무도 불러오지 않는 파일.
    다른 파일이 불러오기만 하는 모듈(예: news-posts/dir_check.py ← publish_news.py)은 부르는 쪽이 경로를 잡아 주므로
    혼자 열면 거짓 경보 — 부르는 쪽을 열 때 함께 검사된다."""
    imported = {}
    for f in files:
        for m in re.finditer(r"^\s*(?:from|import)\s+([A-Za-z_]\w*)", open(f, encoding="utf-8", errors="ignore").read(), re.M):
            imported.setdefault(m.group(1), set()).add(f)
    out = []
    for f in files:
        stem = os.path.splitext(os.path.basename(f))[0]
        if "__main__" in open(f, encoding="utf-8", errors="ignore").read() or not (imported.get(stem, set()) - {f}):
            out.append(f)
    return out


def check_all(files, local):
    files = entrypoints(files)
    bad = []
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as ex:
        for f, msg in zip(files, ex.map(lambda p: run_one(p, ROOT, local), files)):
            if msg:
                bad.append(f"{f}: 못 불러옴 — {msg}")
    return bad


def main():
    files = py_files()
    local = local_names(files)
    bad = check_sparse(local) + check_all(files, local)
    print(f"불러오기 검사 {len(files)}개 + 일부만 받는 단계 {len(sparse_jobs())}곳 · 오류 {len(bad)}개")
    for b in bad:
        print(f"::error::{b}")
    if bad and os.environ.get("GITHUB_OUTPUT"):   # Slack 알림 한 줄 — 걸린 파일 이름만(영어 원문 X), 셋까지
        names = []
        for b in bad:
            m = re.search(r"(\S+\.py) 가 못 불러옴|^(\S+\.py): 못 불러옴", b)
            n = (m.group(1) or m.group(2)) if m else b.split(":", 1)[0]
            if n not in names:
                names.append(n)
        msg = f"{len(names)}곳: " + " · ".join(os.path.basename(n) for n in names[:3]) + (" 외" if len(names) > 3 else "")
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
            fh.write(f"msg={msg}\n")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
