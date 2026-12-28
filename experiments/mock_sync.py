"""저장소에 안 올라간 목업을 PC 끼리 맞춘다 — 집 · 회사 목업 목록이 같게.

    python experiments/mock_sync.py          # 받고(다른 PC 의 새 목업) 올린다(이 PC 의 새 목업)
    python experiments/mock_sync.py pull     # 받기만
    python experiments/mock_sync.py push     # 올리기만

- 대상 = 목업 목록(진행 중 · 보관 중)에 보이는데 이 저장소 main 에 없는 파일 + 그 목업이 읽는 옆 파일. 휴지통 목업은 옮기지 않는다.
- 자리 = 비공개 저장소 alphascope-docs 의 브랜치 mock-files. 커밋 하나로 덮어써 이력이 쌓이지 않는다. _list.json = {"files": {파일: [고친 시각, 만든 시각]}, "main": {main 에 있는 목업: [blob, 고친 시각]}}.
- 양쪽에 다 있고 내용이 다르면 나중에 고친 것이 이긴다. 받아서 바꾸는 파일의 앞 내용은 experiments/.mock_old/ 에 남긴다.
- git 에 있는 파일(main 에 올라간 목업)의 내용은 건드리지 않는다 — 그쪽은 git pull 이 맡는다. 내용이 같으면 고친 시각만 맞춘다(목록의 자동 보관이 시각을 쓴다).
- 받은 파일은 .git/info/exclude 에 적는다 — 나중에 그 파일이 main 에 올라와도 git pull 이 막히지 않게.
- 만든 시각은 experiments/.mock_times.json 에 적어 두고 목록 순서에 쓴다. 서버(mock_server.py)도 켤 때 · 한 시간마다 부른다."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
DOCS = os.path.join(os.path.dirname(ROOT), "alphascope-docs")
BRANCH, REF, LIST = "mock-files", "refs/mock-sync/remote", "_list.json"
TIMES = os.path.join(BASE, ".mock_times.json")
NOWIN = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
REL = re.compile(r"""(?:src|href|data-href)=["']([^"'#?]+)|url\(["']?([^"')]+)\)|["']((?:\.\.?/)?[\w./-]+\.(?:json|js|html|webp|png|jpg|gif|mp4|svg|css))["']""")


def git(repo, *a, data=None, env=None, check=True):
    r = subprocess.run(["git", "-C", repo, *a], input=data, capture_output=True, env=dict(os.environ, **(env or {})), timeout=600, **NOWIN)
    if check and r.returncode:
        raise RuntimeError(f"git {a[2] if a[0] == '-c' else a[0]}: {r.stderr.decode('utf-8', 'replace').strip()[:300]}")
    return r.stdout


def tracked():
    return set(git(ROOT, "-c", "core.quotepath=false", "ls-files", "-z").decode("utf-8").split("\0"))


def same_as_git():
    """{main 에 있는 목업: blob} — 고치지 않은 것만. 줄바꿈 설정이 다른 윈도우에서도 같게 git 이 아는 값으로."""
    out = git(ROOT, "ls-files", "-s", "-z", "--", "experiments/*/output/*.html").decode("utf-8").split("\0")
    dirty = set(git(ROOT, "diff", "--name-only", "-z", "HEAD", "--", "experiments").decode("utf-8").split("\0"))
    got = {x.split("\t", 1)[1]: x.split()[1] for x in out if x}
    return {p: b for p, b in got.items() if p not in dirty and p.count("/") == 3}


def born(p):
    st = os.stat(os.path.join(ROOT, p))
    return min(getattr(st, "st_birthtime", 0) or st.st_ctime, st.st_mtime)


def keep_times(times):
    tmp = TIMES + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"/".join((p.split("/")[1], p.split("/")[3])): t[1] for p, t in times.items() if p.count("/") == 3 and p.endswith(".html")}, f, ensure_ascii=False, indent=0, sort_keys=True)
    os.replace(tmp, TIMES)


def exclude(paths):
    """받은 파일을 이 PC 의 git 무시 목록에 — 이미 무시되는 것은 뺀다."""
    f = os.path.join(ROOT, git(ROOT, "rev-parse", "--git-path", "info/exclude").decode().strip())
    os.makedirs(os.path.dirname(f), exist_ok=True)
    have = open(f, encoding="utf-8").read() if os.path.exists(f) else ""
    add = [p for p in sorted(paths) if "/" + p not in have.split("\n")]
    if add:
        with open(f, "a", encoding="utf-8", newline="\n") as o:
            o.write(("" if have.endswith("\n") or not have else "\n") + "".join(f"/{p}\n" for p in add))


def blob(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def read(p):
    with open(os.path.join(ROOT, p), "rb") as f:
        return f.read()


def shown():
    """목록(진행 중 · 보관 중)에 보이는 목업과 휴지통 목업 — mock_server 의 규칙 그대로."""
    import mock_server as MS
    prefs, items = MS.load_prefs(), MS.mockups()
    trash = (set(prefs["archive"]) | {f"{d}/{f}" for d, f, _ in items if MS.stage_of(d, f) is None} | MS.stale_keys(items)) - set(MS.PINNED)
    keys = {f"{d}/{f}" for d, f, _ in items}
    path = lambda k: "experiments/{}/output/{}".format(*k.split("/", 1))  # noqa: E731
    return {path(k) for k in keys - trash}, {path(k) for k in trash}


def local_files():
    tr, (show, trash) = tracked(), shown()
    got = {p for p in show if p not in tr and os.path.isfile(os.path.join(ROOT, p))}
    for p in show:
        if not os.path.isfile(os.path.join(ROOT, p)):
            continue
        text, here = read(p).decode("utf-8", "replace"), os.path.dirname(p)
        for m in set(REL.findall(text)):
            u = next(x for x in m if x)
            if re.match(r"([a-z]+:|/|\$|%)", u):
                continue
            q = os.path.normpath(os.path.join(here, unquote(u))).replace(os.sep, "/")
            if re.match(r"experiments/[^/]+/output/", q) and q not in tr and q not in trash and os.path.isfile(os.path.join(ROOT, q)):
                got.add(q)
        for d in os.listdir(os.path.join(ROOT, here)):   # 스크립트가 이름을 이어 붙여 읽는 자료 폴더(invest-pub/bots/… 같은) — 통째로
            full = os.path.join(ROOT, here, d)
            if os.path.isdir(full) and re.search(r"-pub$|-pages$", d) and d + "/" in text:
                for r, _, fs in os.walk(full):
                    got |= {q for q in (os.path.relpath(os.path.join(r, f), ROOT).replace(os.sep, "/") for f in fs if not f.startswith(".")) if q not in tr}
    return got, trash


def remote():
    """(커밋, {파일: blob}, _list.json) — 브랜치가 아직 없으면 빈 것."""
    if not git(DOCS, "ls-remote", "--heads", "origin", BRANCH).strip():
        return "", {}, {"files": {}, "main": {}}
    git(DOCS, "fetch", "-q", "--no-tags", "origin", f"+refs/heads/{BRANCH}:{REF}")
    files = {}
    for line in git(DOCS, "ls-tree", "-r", "-z", REF).decode("utf-8").split("\0"):
        if line:
            meta, p = line.split("\t", 1)
            files[p] = meta.split()[2]
    lst = json.loads(git(DOCS, "cat-file", "blob", files.pop(LIST)))
    return git(DOCS, "rev-parse", REF).decode().strip(), files, lst


def pull():
    _, files, lst = remote()
    times, tr, got = lst["files"], tracked(), []
    for p, sha in files.items():
        full = os.path.join(ROOT, *p.split("/"))
        if p in tr or not re.match(r"experiments/[^/]+/output/", p) or ".." in p.split("/"):
            continue
        if os.path.exists(full):
            if blob(read(p)) == sha or os.path.getmtime(full) >= times[p][0]:
                continue
            old = os.path.join(BASE, ".mock_old", *p.split("/")[1:])
            os.makedirs(os.path.dirname(old), exist_ok=True)
            shutil.copy2(full, old)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(git(DOCS, "cat-file", "blob", sha))
        os.utime(full, (times[p][0], times[p][0]))
        got.append(p)
    ign = set(git(ROOT, "check-ignore", "-z", "--stdin", data="\0".join(got).encode("utf-8"), check=False).decode("utf-8").split("\0")) if got else set()
    exclude(set(got) - ign)
    mine = same_as_git()
    for p, (sha, at) in lst["main"].items():
        full = os.path.join(ROOT, *p.split("/"))
        if mine.get(p) == sha and os.path.exists(full) and abs(os.path.getmtime(full) - at) > 1:
            os.utime(full, (at, at))
    keep_times(times)
    n = len(got)
    print(f"[목업 맞추기] 받음 {n}개 (비공개 저장소에 {len(files)}개)", flush=True)
    return n


def push():
    head, files, lst = remote()
    times = dict(lst["files"])
    mine, trash = local_files()
    tr, new = tracked(), 0
    want = {p: s for p, s in files.items() if p not in tr and p not in trash}   # main 에 올라갔거나 휴지통에 간 것은 뺀다
    for p in mine:
        data, at = read(p), os.path.getmtime(os.path.join(ROOT, p))
        if want.get(p) == blob(data) or (p in want and times[p][0] > at):
            continue
        want[p] = git(DOCS, "hash-object", "-w", "--no-filters", "--stdin", data=data).decode().strip()
        times[p] = [at, times[p][1] if p in times else born(p)]
        new += 1
    main = {}   # 내용이 그대로면 먼저 적힌 시각을 둔다
    for p, sha in same_as_git().items():
        old = lst["main"].get(p)
        if os.path.isfile(os.path.join(ROOT, p)):
            main[p] = old if old and old[0] == sha else [sha, os.path.getmtime(os.path.join(ROOT, p))]
    if want == files and main == lst["main"]:
        print(f"[목업 맞추기] 올릴 것 없음 ({len(files)}개 그대로)", flush=True)
        return 0
    times = {p: times[p] for p in sorted(want)}
    lst = json.dumps({"files": times, "main": main}, ensure_ascii=False, indent=0, sort_keys=True).encode("utf-8")
    want[LIST] = git(DOCS, "hash-object", "-w", "--no-filters", "--stdin", data=lst).decode().strip()
    with tempfile.TemporaryDirectory() as t:   # 작업 폴더 · 스테이지는 건드리지 않는다
        env = {"GIT_INDEX_FILE": os.path.join(t, "index")}
        git(DOCS, "update-index", "-z", "--index-info", data="".join(f"100644 {s}\t{p}\0" for p, s in want.items()).encode("utf-8"), env=env)
        tree = git(DOCS, "write-tree", env=env).decode().strip()
    commit = git(DOCS, "commit-tree", tree, "-m", "목업 파일(이력 없음)").decode().strip()
    git(DOCS, "-c", "http.postBuffer=524288000", "push", "-q", f"--force-with-lease=refs/heads/{BRANCH}:{head}", "origin", f"{commit}:refs/heads/{BRANCH}")   # 그 사이 다른 PC 가 올렸으면 멈춘다 — 다음 번에 다시
    keep_times(times)
    print(f"[목업 맞추기] 올림 — 새로 · 고침 {new}개, 모두 {len(want) - 1}개", flush=True)
    return new


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    what = sys.argv.pop(1) if len(sys.argv) > 1 else "all"
    if what in ("all", "pull"):
        pull()
    if what in ("all", "push"):
        push()
