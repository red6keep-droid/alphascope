"""Newfact 칼럼 발행 전 규칙 검사 — 초안 마크다운(독자 부분) + 발행용 본문 HTML.

    .venv/bin/python experiments/future-diary/column_check.py            # 문서 저장소의 *-초안.md 전부
    .venv/bin/python experiments/future-diary/column_check.py <초안.md>

막는 것(하나라도 있으면 발행 안 함):
  1. 쓰지 않는 표현 — 비공개 문서 `doc/운영/문장-고침-기록.md` 1절 표의 왼쪽 칸(백틱 안 말, `○` = 아무 말)
  2. 숫자 표기 — number_style.problems (`세 번` → `3번`)
  3. 용어 — `오름` · `내림` 단독 낱말(상승 · 하락으로)
  4. 짜임 — 제목 줄 · 결론(첫 소제목 앞에 `[대결]` 또는 `쪽` · `엇갈림`) · `## 만약 결론이 다르다면` · `## 📌 자료 및 한계`
  5. 내부 말 — A안 · B안 · 가설 번호(EH-) · 재료표 · 목업 · 초안
  6. 발행용 본문 — 그래프 자리(`[차트:`)가 남음 · 목업 그림(data URI)이 남음
  7. 유명 인물 직함 꼴 — famous_names.plain 이 바꿀 곳(`트럼프 미국 대통령` → `트럼프 대통령`, 수집기 글과 같은 꼴, 12-06)
알리는 것(막지 않음): 소수점이 붙은 숫자 — 칼럼은 `130조원` · `42%` 처럼 소수점 없이 쓴다(이미 나간 편은 그대로 두므로 알림만).
글자 수 기준은 없다.
AI 0 · 수집 0.
"""
import glob
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, ".."))
import number_style  # noqa: E402
import famous_names as FN  # noqa: E402

DOC = os.path.normpath(os.path.join(BASE, "..", "..", "..", "alphascope-docs", "doc"))
DRAFTS = os.path.join(DOC, "기획", "미래-일기")
FIX_LOG = os.path.join(DOC, "운영", "문장-고침-기록.md")
if not os.path.exists(FIX_LOG) and os.environ.get("COLUMN_AVOID"):   # GitHub 실행(비공개 문서 없음) = 상태 저장소에 둔 사본
    FIX_LOG = os.environ["COLUMN_AVOID"]

INTERNAL = re.compile(r"(?<![가-힣A-Za-z])(A안|B안|C안|EH-\d|재료표|목업|초안)")
DECIMAL = re.compile(r"(?<![\d.])\d[\d,]*\.\d+")
TERM = re.compile(r"(?<![가-힣])(오름|내림)(?![가-힣])")


def reader_part(md):
    """독자에게 보이는 부분 = 제목 ~ `### 발행 전 확인` 앞. 메모 인용줄(`> 초안 …`)은 뺀다."""
    md = md.split("\n### 발행 전 확인", 1)[0]
    return "\n".join(ln for ln in md.splitlines() if not re.match(r">\s*초안", ln))


def banned_phrases(path=FIX_LOG):
    """문장 고침 기록 1절 표 → [(정규식, 원래 말, 번호)]. 왼쪽 칸이 백틱으로 시작하지 않는 줄(맥락 설명)은 건너뛴다."""
    if not os.path.exists(path):
        return None
    sec = open(path, encoding="utf-8").read().split("## 1.", 1)[-1].split("\n## ", 1)[0]
    out = []
    for ln in sec.splitlines():
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) < 3 or not cells[0].isdigit() or not cells[1].startswith("`"):
            continue
        for p in re.findall(r"`([^`]+)`", cells[1]):
            if "(" in p and ")" in p and re.search(r"\(`", cells[1]):   # `앞장` (`앞장은 반도체다`) — 보기 문장은 바깥 낱말로 이미 잡힘
                continue
            rx = re.escape(p).replace(re.escape("○○"), ".{1,12}?").replace(re.escape("○"), ".{1,12}?")
            out.append((re.compile(rx), p, cells[0]))
    return out


def check_draft(md):
    """→ (막는 문제 목록, 알림 목록)"""
    errs, notes = [], []
    text = reader_part(md)
    prose = "\n".join(ln for ln in text.splitlines() if not ln.startswith(("#", "|", "[", "- {")))   # 문장만(표 · 그래프 자리 · 말풍선 줄 빼고)
    banned = banned_phrases()
    if banned is None:
        errs.append(f"문장 고침 기록이 없다: {FIX_LOG} (alphascope-docs 를 pull 했는지)")
    else:
        for rx, p, n in banned:
            m = rx.search(text)
            if m:
                errs.append(f"쓰지 않는 표현 {n}번 `{p}` — `{m.group(0)}`")
    for w in number_style.problems(text):
        errs.append(f"숫자 표기 — {w}")
    for ln in text.splitlines():
        if FN.plain(ln) != ln:
            errs.append(f"유명 인물 직함 꼴 — `{ln.strip()[:60]}` → `{FN.plain(ln).strip()[:60]}`")
    for m in TERM.finditer(text):
        errs.append(f"용어 — `{m.group(0)}` → 상승 · 하락")
    for m in INTERNAL.finditer(text):
        errs.append(f"내부 말 — `{m.group(0)}`")
    dec = DECIMAL.findall(text)
    if dec:
        notes.append(f"소수점 숫자 {len(dec)}곳 — " + " · ".join(dec[:8]) + (" …" if len(dec) > 8 else ""))
    if not re.match(r"#\s+\S", text.lstrip()):
        errs.append("짜임 — 맨 위 제목 줄(`# …`)이 없다")
    lead = text.split("\n## ", 1)[0]
    if "[대결]" not in lead and not re.search(r"쪽|엇갈림", lead.split("\n", 1)[-1]):
        errs.append("짜임 — 첫 소제목 앞에 결론이 없다(`[대결]` 말풍선 또는 `온다 쪽` · `엇갈림` 같은 답)")
    for h in ("## 만약 결론이 다르다면", "## 📌 자료 및 한계"):
        if h not in text:
            errs.append(f"짜임 — `{h}` 구획이 없다")
    return errs, notes


def check_html(body):
    errs = []
    if "[차트:" in body:
        errs.append("발행용 본문 — 그래프로 바뀌지 않은 `[차트:` 자리가 남았다(그래프 json 이름 확인)")
    if "data:image" in body:
        errs.append("발행용 본문 — 목업 그림(data URI)이 남았다(--publish 로 다시 그리기)")
    return errs


def main(paths):
    bad = False
    for p in paths:
        errs, notes = check_draft(open(p, encoding="utf-8").read())
        print(f"[검사] {os.path.basename(p)} — 문제 {len(errs)}개")
        for e in errs:
            print("  ✗", e)
        for x in notes:
            print("  ·", x)
        bad |= bool(errs)
    return not bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(DRAFTS, "*-초안.md")))
    sys.exit(0 if main(files) else 1)
