"""git 브랜치 속 파일 읽기 — 체크아웃 없이 원격 참조(`state/kr-state` · `origin/gh-pages` 등)에서 파일을 꺼낸다.

    import state_git
    state_git.show("state/kr-facts:kr/facts/2026-12-15.json")        # bytes · 없으면 None
    state_git.json_of("state/kr-state:…/records/market/2026/2026-12-15.json")
    state_git.jsonl("state/quick-records:records/bars/kr/2026-12.jsonl")
    state_git.ls("state/quick-records", "records/filing_times/kr")   # 그 폴더 바로 아래 경로들
    with state_git.folder("state/quick-records", "records/filing_times/kr") as d: …   # 폴더를 받는 공용 함수에 넘길 때

- 왜: 상태 저장소(원격 `state` = alphascope-state) · gh-pages 의 기록을 읽는 코드가 파일마다 `git show` 를 따로 불렀다. 읽기는 여기 한 벌만 둔다.
- 한 번 읽은 파일은 실행이 끝날 때까지 담아 둔다 — 같은 실행 안에서 받기(`git fetch`)를 한 뒤 읽을 때는 fresh=True.
- 받기(`git fetch`)는 하지 않는다 — 부르는 쪽이 미리 받아 둔 참조를 읽기만 한다. 쓰기도 없다.
- `.gz` 로 끝나는 경로는 text · json_of · jsonl 이 풀어서 읽는다. show 는 늘 원본 바이트.
"""
import contextlib
import gzip
import io
import json
import os
import subprocess
import tarfile
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SHOWN = {}   # {(저장소, ref): bytes | None} — 한 번 꺼낸 파일은 다시 git 을 부르지 않는다


def _git(args, root, **kw):
    return subprocess.run(["git", "-C", root or ROOT, "-c", "core.quotepath=false", *args], capture_output=True, **kw)


_MISSING = ("does not exist", "exists on disk, but not in")   # git 이 `그 브랜치에 그 파일이 없다`고 할 때의 말


def show(ref, root=None, timeout=None, fresh=False, strict=False):
    """`브랜치:경로` 파일의 원본 바이트 — 없거나 git 이 실패하면 None.
    fresh = 담아 둔 것을 쓰지 않고 다시 읽는다(같은 실행 안에서 방금 `git fetch` 한 뒤). strict = 파일이 없을 때만 None, 그 밖의 실패(브랜치를 못 받음 등)는 RuntimeError."""
    k = (root or ROOT, ref)
    if fresh or strict or k not in _SHOWN:
        r = _git(["show", ref], root, timeout=timeout)
        if r.returncode and strict and not any(m in r.stderr.decode("utf-8", "replace") for m in _MISSING):
            raise RuntimeError(f"git show {ref}: {r.stderr.decode('utf-8', 'replace').strip()[:200]}")
        _SHOWN[k] = r.stdout if r.returncode == 0 else None
    return _SHOWN[k]


def show_many(refs, root=None):
    """여러 파일을 git 한 번으로 꺼낸다(`git cat-file --batch`) — {ref: bytes, 없으면 None}. 꺼낸 것은 show 가 다시 쓴다."""
    base = root or ROOT
    want = [x for x in dict.fromkeys(refs) if (base, x) not in _SHOWN]
    if want:
        out, i = _git(["cat-file", "--batch"], root, input="\n".join(want).encode("utf-8") + b"\n").stdout, 0
        for ref in want:
            j = out.find(b"\n", i)
            head = out[i:j].split() if j >= 0 else []
            if len(head) == 3 and head[1] in (b"blob", b"tree", b"commit", b"tag"):
                size = int(head[2])
                _SHOWN[(base, ref)] = out[j + 1:j + 1 + size] if head[1] == b"blob" else None
                i = j + 1 + size + 1
            else:   # `<ref> missing` · `ambiguous` — 그 줄만
                _SHOWN[(base, ref)] = None
                i = j + 1 if j >= 0 else len(out)
    return {x: _SHOWN.get((base, x)) for x in refs}


def text(ref, root=None, timeout=None, fresh=False, strict=False):
    """파일 글자(UTF-8, `.gz` 는 풀어서) — 없으면 None. fresh · strict 는 show 와 같다."""
    raw = show(ref, root, timeout, fresh, strict)
    if raw is None:
        return None
    return (gzip.decompress(raw) if ref.endswith(".gz") else raw).decode("utf-8")


def json_of(ref, root=None, default=None, timeout=None, fresh=False, strict=False):
    """JSON 파일 하나 — 없거나 비었으면 default. fresh · strict 는 show 와 같다."""
    t = text(ref, root, timeout, fresh, strict)
    return json.loads(t) if t and t.strip() else default


def jsonl(ref, root=None):
    """줄마다 JSON 인 파일의 줄 목록 — 없으면 빈 목록."""
    return [json.loads(ln) for ln in (text(ref, root) or "").splitlines() if ln.strip()]


def ls(ref, path="", root=None, names=False):
    """브랜치의 폴더 바로 아래 항목 — 저장소 맨 위부터의 경로(names=True 면 이름만). 폴더가 없으면 빈 목록."""
    r = _git(["ls-tree", "--name-only", f"{ref}:{path.strip('/')}"], root)
    if r.returncode != 0:
        return []
    got = [x for x in r.stdout.decode("utf-8").splitlines() if x]
    return got if names or not path.strip("/") else [f"{path.strip('/')}/{x}" for x in got]


@contextlib.contextmanager
def folder(ref, path, root=None):
    """브랜치의 폴더 하나를 임시 폴더에 꺼내 그 자리(저장소 맨 위에 해당)를 준다 — 기록 폴더 경로를 받는 공용 함수(`kr_filing_times.times_of` 등)에 넘길 때. 끝나면 지운다."""
    with tempfile.TemporaryDirectory() as tmp:
        r = _git(["archive", "--format=tar", ref, path.strip("/")], root)
        if r.returncode == 0:
            with tarfile.open(fileobj=io.BytesIO(r.stdout)) as t:
                t.extractall(tmp, filter="data")
        yield tmp
