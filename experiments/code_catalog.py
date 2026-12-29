"""공용 기능 대장 — 여러 폴더가 불러 쓰는 파이썬 모듈과 그 함수를 한 표로 모은다.

    python experiments/code_catalog.py            # 비공개 문서 저장소의 표(doc/운영/공용-기능-대장.md)를 다시 만든다
    python experiments/code_catalog.py --check    # 표가 지금 코드와 같은지만 본다(다르면 1 · 커밋 훅 .githooks/check_code.py 도 이것을 본다)
    python experiments/code_catalog.py 일봉 종가   # 낱말이 모두 든 줄만 찾아 보여 준다(표를 만들지 않음)

- 왜: 이미 있는 기능을 못 찾고 한 벌 더 만드는 일을 막는다. 새 함수 · 새 파일을 만들기 전에 이 표에서 먼저 찾는다.
- 공용 = experiments 바로 아래 모듈 중 다른 파일이 부르는 것 + 기능 폴더 속에 있어도 다른 폴더 셋 이상이 부르는 것.
- 표는 코드를 훑어 만든다. 설명은 모듈 · 함수의 첫 설명 줄을 그대로 쓴다 — 설명이 비어 있으면 그 코드에 한 줄 적는다.
- 묶음은 아래 GROUPS 에서 정한다. 새 공용 모듈이 `묶음 없음` 으로 나오면 한 줄 더한다.
"""
import ast
import collections
import glob
import os
import re
import sys
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MD = os.path.normpath(os.path.join(ROOT, "..", "alphascope-docs", "doc", "운영", "공용-기능-대장.md"))
SKIP = ("_quarantine", "__pycache__", "/output/", ".venv", "node_modules")

GROUPS = [   # (묶음 이름, 무엇, 모듈들) — 찾는 순서대로
    ("장 달력 · 시장 상태", "거래일 · 휴장 · 장 시각 · 지금 시장 상태", "market_calendar market_state crash_watch"),
    ("AI 부르기 · 글 검사", "모델 사슬 · 요약 · 말투 · 사실 검사", "llm_chain news_summary fact_check hedge_check alert_ko"),
    ("시세 · 지표", "일봉 · 현재가 · 기술 지표 · 추정치", "price_source tech_signals yahoo_asia est_history"),
    ("공시", "DART · SEC 원문과 분류", "dart_docs edgar_docs edgar_free_text disclosure_read disclosure_records kr_filing_times collect_kr_dart"),
    ("기록", "날마다 쌓는 기록 · 실행 기록 · 캐시", "record_store day_records stock_records chain_records feed_records feed_log ops_log detail_cache "
                                      "data_guard etf_flows kr_short_records us_short_records state_git cause_ledger cause_market"),
    ("분류 · 명단", "종목 명단 · 업종 · 이슈 코드 · 재료 지도", "universe universe_kr etf_universe kr_etf_list issue_codes taxonomy signal_groups "
                                            "material_map famous_names broker_names op_change"),
    ("발행 · 알림 · 바깥 연결", "Blogger 발행 · Slack 알림 · 수집기 자료 · 집 IP", "publish_blogger notify media_feed news_store news_stories home_ip cf_usage"),
    ("검증 계산", "4분위 차이 · 플라시보 p · 여러 번 시험 보정", "placebo_stats"),
    ("화면 그리기", "색 · 글자 · 카드 · 봉차트 · 숫자 꼴", "design_kit number_style candle_chart chart_talk people_section article_lead"),
]


def _files():
    out = []
    for f in glob.glob(os.path.join(HERE, "**", "*.py"), recursive=True):
        rel = os.path.relpath(f, ROOT).replace(os.sep, "/")
        if not any(s in "/" + rel for s in SKIP):
            out.append(rel)
    return sorted(out)


def _first(doc):
    """설명 글의 첫 줄(표 한 칸에 들어가게)."""
    line = (doc or "").strip().split("\n")[0].strip()
    return line.replace("|", "/")[:140]


def scan():
    """공용 모듈 목록 — [{name, path, callers, doc, funcs: [(이름, 인자, 설명)]}]."""
    files = _files()
    by_name = collections.defaultdict(list)
    for f in files:
        by_name[os.path.basename(f)[:-3]].append(f)
    src = {f: open(os.path.join(ROOT, f), encoding="utf-8", errors="ignore").read() for f in files}
    callers = collections.defaultdict(set)
    for f, s in src.items():
        d = os.path.dirname(f)
        for m in set(re.findall(r"^\s*(?:from|import)\s+([A-Za-z_]\w*)", s, re.M)):
            if len(by_name.get(m, [])) != 1:
                continue   # 이름이 여러 폴더에 있는 것(config · render_html 등)은 폴더마다 제 것 — 공용이 아니다
            t = by_name[m][0]
            if t != f:
                callers[t].add(f)
    mods = []
    for f, who in callers.items():
        top = os.path.dirname(f) == "experiments"
        dirs = {os.path.dirname(w) for w in who} - {os.path.dirname(f)}
        if not (top or len(dirs) >= 3):
            continue
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                tree = ast.parse(src[f])
        except SyntaxError:
            continue
        funcs = []
        for n in tree.body:
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and not n.name.startswith("_"):
                args = ", ".join(a.arg for a in n.args.args) if isinstance(n, ast.FunctionDef) else "class"
                funcs.append((n.name, args, _first(ast.get_docstring(n))))
        mods.append({"name": os.path.basename(f)[:-3], "path": f, "callers": len(who),
                     "doc": _first(ast.get_docstring(tree)), "funcs": funcs})
    return mods


def scan_js():
    """화면용 자바스크립트 공용(experiments 바로 아래 .js) — [{path, callers, doc, funcs}]. 함수 = `X.이름 = function (인자) {` 줄, 설명 = 그 줄이나 바로 위 줄의 주석."""
    src = "\n".join(f"@@{f}\n" + open(os.path.join(ROOT, f), encoding="utf-8", errors="ignore").read() for f in _files() if f != "experiments/code_catalog.py").split("@@experiments/")
    out = []
    for f in sorted(glob.glob(os.path.join(HERE, "*.js"))):
        s, name = open(f, encoding="utf-8").read(), os.path.basename(f)
        found = re.findall(r"(?:^  /\* (.+?) \*/\n)?^  X\.(\w+) = function \(([^)]*)\) \{(?: +(?://|/\*) (.+?)(?: \*/.*)?)?$", s, re.M) if "X.esc" in s else []
        out.append({"path": f"experiments/{name}", "callers": sum(name in x for x in src), "doc": _first(s.lstrip("/* ")), "funcs": [(n, a, _first(d or up)) for up, n, a, d in found]})
    return out


def elsewhere(words):
    """모든 파일의 함수(밑줄로 시작하는 것 포함) 중 이름 · 설명에 낱말이 모두 든 줄 — 대장에 없는 같은 기능을 찾는다."""
    out, common = [], {m["path"] for m in scan()}
    for f in _files():
        if f in common:
            continue   # 공용 모듈의 함수는 위 칸에 이미 나온다
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                tree = ast.parse(open(os.path.join(ROOT, f), encoding="utf-8", errors="ignore").read())
        except SyntaxError:
            continue
        for n in ast.walk(tree):
            if isinstance(n, ast.FunctionDef):
                line = f"- `{f}:{n.lineno}` `{n.name}` — {_first(ast.get_docstring(n))}"
                if all(w.lower() in line.lower() for w in words):
                    out.append(line)
    return out


def render(mods):
    by = {m["name"]: m for m in mods}
    used, L = set(), [
        "# 공용 기능 대장", "",
        "여러 폴더가 불러 쓰는 파이썬 기능의 목록. **새 함수 · 새 파일을 만들기 전에 여기서 먼저 찾는다.**", "",
        "- 손으로 고치지 않는다 — 공개 저장소 `python experiments/code_catalog.py` 가 코드를 훑어 다시 만든다.",
        "- 낱말로 찾기: `python experiments/code_catalog.py 일봉 종가`(낱말이 모두 든 줄).",
        "- 1절에서 모듈을 고르고, 2절에서 그 모듈의 함수를 본다. 설명이 빈 칸은 그 코드에 설명 한 줄이 없는 것이다.", "",
        "## 1. 모듈 찾기", "",
    ]
    groups = [(g, what, [by[n] for n in names.split() if n in by]) for g, what, names in GROUPS]
    for _, _, ms in groups:
        used |= {m["name"] for m in ms}
    rest = sorted((m for m in mods if m["name"] not in used), key=lambda m: -m["callers"])
    if rest:
        groups.append(("묶음 없음", "code_catalog.py GROUPS 에 아직 없는 모듈", rest))
    for g, what, ms in groups:
        L += [f"### {g} — {what}", "", "| 모듈 | 자리 | 부르는 파일 | 무엇 |", "|---|---|---|---|"]
        L += [f"| `{m['name']}` | `{m['path']}` | {m['callers']} | {m['doc']} |" for m in ms]
        L.append("")
    js = scan_js()
    L += ["### 화면용 자바스크립트 — 브라우저에서 그리는 페이지가 함께 쓰는 것", "", "| 파일 | 자리 | 부르는 파일 | 무엇 |", "|---|---|---|---|"]
    L += [f"| `{os.path.basename(m['path'])}` | `{m['path']}` | {m['callers']} | {m['doc']} |" for m in js] + [""]
    L += ["## 2. 함수", ""]
    for m in js:
        if m["funcs"]:
            L += [f"### `{os.path.basename(m['path'])}` (화면용 자바스크립트)", ""] + [f"- `{os.path.basename(m['path'])} {n}({a})` — {d}" for n, a, d in m["funcs"]] + [""]
    for g, _, ms in groups:
        for m in ms:
            L += [f"### `{m['name']}` ({g})", ""]
            L += [f"- `{m['name']}.{n}({a})` — {d}" if a != "class" else f"- `{m['name']}.{n}` (클래스) — {d}" for n, a, d in m["funcs"]] or ["- (밖에서 부르는 함수 없음)"]
            L.append("")
    return "\n".join(L)


def _no_counts(text):
    """부르는 파일 수 칸을 지운 글 — 그 수는 공용 모듈을 안 건드린 커밋으로도 바뀌므로 대조에서 뺀다."""
    return re.sub(r"^(\| `[^|]*\| `[^|]*\| )\d+( \|)", r"\1\2", text, flags=re.M)


def same_as_doc(text=None):
    """문서 저장소의 대장이 지금 코드와 같은가(부르는 파일 수는 보지 않는다)."""
    text = render(scan()) if text is None else text
    return os.path.exists(MD) and _no_counts(open(MD, encoding="utf-8").read()) == _no_counts(text)


def main():
    args = sys.argv[1:]
    text = render(scan())
    if args and args[0] != "--check":
        hits = [ln for ln in text.split("\n") if ln.startswith(("| `", "- `")) and all(w.lower() in ln.lower() for w in args)]
        print("[공용 기능 대장]\n" + ("\n".join(hits) or "찾은 줄 없음"))
        print("\n[그 밖의 코드 — 공용이 아닌 자리에 있는 함수. 같은 일을 하면 새로 만들지 말고 공용으로 옮겨 함께 쓴다]\n" + ("\n".join(elsewhere(args)) or "찾은 줄 없음"))
        return 0
    if args:
        same = same_as_doc(text)
        print("공용 기능 대장: " + ("지금 코드와 같음" if same else "다름 — python experiments/code_catalog.py 로 다시 만든다"))
        return 0 if same else 1
    with open(MD, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"공용 기능 대장 — 모듈 {text.count(chr(10) + '| `')}개 · 함수 {text.count(chr(10) + '- `')}개 → {MD}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
