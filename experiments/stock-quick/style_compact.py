"""간단 종목 화면 조각 줄이기 — 조각 안에서 되풀이되는 인라인 style 을 짧은 class 로 바꾸고 조각 맨 앞 <style> 에 한 번만 적는다.

왜: 조각(us/*.html) 크기의 절반쯤이 같은 style="…" 의 되풀이다. jsDelivr 한 묶음 한도(150MB) 안에 quick-us 를 두려고.
화면 만드는 코드(render_quick · design_kit)는 그대로 두고, 조각을 파일로 쓰기 직전 여기서만 바꾼다.

규칙:
- 테마(index.html)에 `.post-body [style*="font-size:22px"]` 처럼 인라인 style 글자를 보고 고르는 규칙이 있다 —
  그 글자가 든 선언은 인라인에 남기고 나머지만 class 로 옮긴다. 남길 것과 옮길 것이 같은 속성 집안(padding · padding-left)이면 통째로 인라인.
- `display:none` · visibility 선언은 인라인에 남긴다 — 테마 스크립트가 `el.style.display = ''` 로 숨김을 풀고
  `style.display === 'none'` 으로 숨은 칸을 찾는다. display:flex 같은 다른 값은 옮겨도 된다('' 로 되돌리면 class 값이 다시 선다).
- class 이름 = 옮길 글자의 crc32 36진수 (같은 글자 = 언제나 같은 이름). 한 조각에서 이름이 겹치면 그 style 은 바꾸지 않는다.
- 선택자는 `.qX.qX` (같은 class 두 번 = 특이도 0,2,0) — 테마의 `.post-body li` 같은 규칙에 지지 않게. !important 는 쓰지 않는다
  (스크립트가 el.style.display 로 숨기고 보이는 칸이 그대로 움직이게).
- 이미 줄인 조각(<style data-qs>)은 다시 손대지 않는다 — 전날 조각을 그대로 올릴 때.
- 두 번 넘게 나오는 style 만. 테마를 못 읽으면 줄이지 않는다.
- 확인: 50종목 × 폭 4가지에서 Chrome 계산 모양 · 위치가 전후 같음(2026-12-02).
"""

import html as _html
import os
import re
import zlib

MARK = "<style data-qs>"
_TAG = re.compile(r"<[a-zA-Z][^<>]*?\sstyle=\"[^\"]*\"[^<>]*>")
_STYLE = re.compile(r"\sstyle=\"([^\"]*)\"")
_CLASS = re.compile(r"\sclass=\"([^\"]*)\"")
MIN_COUNT, MIN_LEN = 2, 6
KEEP_PROPS = {"visibility"}   # 늘 인라인 — 아래 _hold 의 display:none 과 같은 까닭
_B36 = "0123456789abcdefghijklmnopqrstuvwxyz"
THEME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "index.html")
_theme_pats = None


def theme_patterns():
    """테마(index.html)의 `[style*="…"]` 글자들. 못 읽거나 *= 말고 다른 꼴이 있으면 None → 조각을 줄이지 않는다."""
    global _theme_pats
    if _theme_pats is None:
        try:
            t = open(THEME, encoding="utf-8").read()
            _theme_pats = sorted({_html.unescape(x) for x in re.findall(r'\[style\*=(?:&quot;|")(.*?)(?:&quot;|")\]', t)})
            if re.search(r"\[style\s*[\^$~|]?=", t) or any(";" in p for p in _theme_pats):
                _theme_pats = []
        except OSError:
            _theme_pats = []
    return _theme_pats or None


def _name(text):
    n, s = zlib.crc32(text.encode("utf-8")), ""
    while n:
        n, r = divmod(n, 36)
        s = _B36[r] + s
    return "q" + (s or "0")


def _prop(decl):
    return decl.split(":", 1)[0].strip().lower()


def _hold(decl):
    """인라인에 남길 선언인가 — display:none(스크립트가 style.display 로 숨김을 읽고 푼다) · visibility."""
    p = _prop(decl)
    return p in KEEP_PROPS or (p == "display" and decl.split(":", 1)[1].strip().lower().startswith("none"))


def split(style, pats):
    """style 속성 글자 → (인라인에 남길 글자, class 로 옮길 CSS 글자). 옮길 것이 없으면 (style, "")."""
    raw = _html.unescape(style)
    if any(c in raw for c in "{}<()\\") or "/*" in raw:   # url( · calc( · 주석 — 나누지 않음
        hold = any(p in raw for p in pats) or any(_hold(d) for d in raw.split(";") if ":" in d)
        return (style, "") if hold else ("", raw)
    decls = [d.strip() for d in raw.split(";") if d.strip()]
    keep = [d for d in decls if any(p in d for p in pats) or (":" in d and _hold(d))]
    move = [d for d in decls if d not in keep]
    if not move:
        return style, ""
    kp, mp = {_prop(d) for d in keep}, {_prop(d) for d in move}
    if any(a == b or a.startswith(b + "-") or b.startswith(a + "-") for a in kp for b in mp):
        return style, ""
    kept = ";".join(keep) + ";" if keep else ""
    if any(p in raw and p not in kept for p in pats if any(p in d for d in keep)):
        return style, ""
    return _html.escape(kept, quote=True), ";".join(move) + ";"


def compact(html):
    """조각 HTML → 줄인 HTML. 바꿀 것이 없으면 그대로."""
    pats = theme_patterns()
    if not html or MARK in html or not pats:
        return html
    counts = {}
    for tag in _TAG.findall(html):
        s = _STYLE.search(tag).group(1)
        counts[s] = counts.get(s, 0) + 1
    plan, owner = {}, {}
    for s, n in counts.items():
        if n < MIN_COUNT or len(s) < MIN_LEN:
            continue
        inl, css = split(s, pats)
        if not css:
            continue
        k = _name(css)
        if k in owner and owner[k] != css:   # 다른 글자가 같은 이름 — 둘 다 그대로
            for s2, (_i, _c, k2) in list(plan.items()):
                if k2 == k:
                    plan.pop(s2)
            continue
        owner[k] = css
        plan[s] = (inl, css, k)
    if not plan:
        return html

    def fix(m):
        tag = m.group(0)
        st = _STYLE.search(tag)
        p = plan.get(st.group(1))
        if not p or len(_STYLE.findall(tag)) != 1 or len(_CLASS.findall(tag)) > 1:
            return tag
        inl, _css, k = p
        tag = tag[:st.start()] + (' style="' + inl + '"' if inl else "") + tag[st.end():]
        c = _CLASS.search(tag)
        if c:
            return tag[:c.start(1)] + c.group(1) + " " + k + tag[c.end(1):]
        cut = len(tag) - (2 if tag.endswith("/>") else 1)
        return tag[:cut].rstrip() + ' class="' + k + '"' + tag[cut:]

    body = _TAG.sub(fix, html)
    used = {k: css for _s, (_i, css, k) in plan.items()}
    return MARK + "".join(f".{k}.{k}{{{css}}}" for k, css in used.items()) + "</style>" + body
