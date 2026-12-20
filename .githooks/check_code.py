"""같은 기능을 한 벌 더 만드는 커밋을 막는다 — 이번 커밋에 새로 생긴 함수만 본다.

멈추는 경우
  1. 복사: 새 함수의 몸통이 다른 파일에 있는 함수와 같다 → 그 함수를 부르거나 공용 모듈로 옮겨 함께 쓴다.
  2. 공용과 같은 이름: 새 함수 이름이 공용 모듈(공용 기능 대장에 실리는 모듈)의 함수 이름과 같다 → 공용 함수를 부른다.
     하는 일이 정말 다르면 def 줄 끝에 `# 공용과 다른 일: 까닭` 을 적는다.
  3. 대장이 옛것: 공용 모듈을 바꿨는데 공용 기능 대장(비공개 문서 저장소)이 지금 코드와 다르다
     → python experiments/code_catalog.py 로 다시 만들어 같이 올린다. 문서 저장소가 옆에 없는 PC 에서는 건너뛴다.
알리기만 하는 경우: 이름이 같은 함수가 다른 파일에 있다(몸통은 다름).

찾기: python experiments/code_catalog.py <낱말 …>
"""
import ast
import os
import subprocess
import sys
import warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "experiments"))
import code_catalog  # noqa: E402

GENERIC = {"main", "run", "load", "save", "render", "build", "parse", "fetch", "collect", "esc", "get", "post", "now", "today",
           "log", "path", "read", "write", "line", "compute", "session", "page", "card", "row", "rows", "fmt", "pct", "num"}
ALLOW_MARK = "# 공용과 다른 일:"


def _git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT)


def _funcs(src):
    """{이름: (몸통 지문, def 줄 글)} — 파일 맨 바깥 함수만. 지문 = 설명 글을 뺀 몸통(짧은 것은 None)."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(src)
    except SyntaxError:
        return {}
    lines, out = src.split("\n"), {}
    for n in tree.body:
        if not isinstance(n, ast.FunctionDef):
            continue
        body = n.body[1:] if (n.body and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], "value", None), ast.Constant)
                              and isinstance(n.body[0].value.value, str)) else n.body
        sig = "".join(ast.dump(b) for b in body)
        out[n.name] = (sig if len(body) >= 3 and len(sig) >= 200 else None, lines[n.lineno - 1])
    return out


def main():
    staged = [p for p in _git("diff", "--cached", "--name-only", "--diff-filter=AM").stdout.split("\n")
              if p.endswith(".py") and not any(s in "/" + p for s in code_catalog.SKIP) and not p.startswith(".githooks/")]
    if not staged:
        return 0
    new = {}   # 파일 → {이름: (지문, def 줄)} 이번 커밋에 새로 생긴 함수
    for p in staged:
        now = _funcs(_git("show", f":{p}").stdout)
        old = _git("show", f"HEAD:{p}")
        before = _funcs(old.stdout) if old.returncode == 0 else {}
        add = {k: v for k, v in now.items() if k not in before}
        if add:
            new[p] = add

    bad, note = [], []
    if new:
        common = {m["path"]: {f[0] for f in m["funcs"]} for m in code_catalog.scan()}
        everywhere = {}   # 파일 → 함수들(지금 작업 폴더 — 커밋에 든 파일은 올릴 내용으로)
        for f in code_catalog._files():
            src = _git("show", f":{f}").stdout if f in staged else open(os.path.join(ROOT, f), encoding="utf-8", errors="ignore").read()
            everywhere[f] = _funcs(src)
        for p, add in new.items():
            for name, (sig, defline) in add.items():
                copies = [f for f, fs in everywhere.items() if f != p and sig and any(s == sig for s, _ in fs.values())]
                if copies:
                    bad.append(f"복사: {p} `{name}` 의 몸통이 {copies[0]} 에 이미 있습니다" + (f" (그 밖 {len(copies) - 1}곳)" if len(copies) > 1 else ""))
                    continue
                if name.startswith("_") or name in GENERIC or len(name) < 5:
                    continue
                inc = [f for f, names in common.items() if f != p and name in names]
                if inc and ALLOW_MARK not in defline:
                    bad.append(f"공용과 같은 이름: {p} `{name}` — 공용 {inc[0]} 에 `{name}` 이 있습니다. 그것을 부르거나, 하는 일이 다르면 def 줄 끝에 `{ALLOW_MARK} 까닭`")
                    continue
                same = [f for f, fs in everywhere.items() if f != p and name in fs]
                if same and not inc:
                    note.append(f"{p} `{name}` — 같은 이름이 {same[0]}" + (f" 등 {len(same)}곳" if len(same) > 1 else "") + " 에 있습니다")

    mods = {m["path"] for m in code_catalog.scan()}
    if any(p in mods for p in staged) and os.path.exists(code_catalog.MD) and not code_catalog.same_as_doc():
        bad.append("대장이 옛것: 공용 모듈을 바꿨습니다 → python experiments/code_catalog.py 로 공용 기능 대장을 다시 만들어 문서 저장소에 같이 올리세요")

    if note:
        print("[코드 검사] 알림 — 같은 일을 하는 함수인지 확인하세요:\n  " + "\n  ".join(note))
    if bad:
        print("[코드 검사] 같은 기능을 한 벌 더 만들지 않습니다(세션 지침 `코드도 고쳐 쓴다`). 찾기 = python experiments/code_catalog.py <낱말>\n  " + "\n  ".join(bad))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
