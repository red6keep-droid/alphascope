"""운영 현황 `회원` 탭 — 회원 찾기 · 조치가 필요한 회원 · 회원 한 명 · 전체 회원 목록 (목업, 예시 회원 · 숫자는 지어낸 것).

    python experiments/ops-dashboard/mock_ops_members.py             → output/mock_ops_members.html (회원 탭만)
    python experiments/ops-dashboard/mock_ops_members.py --preview   → output/mock_ops_preview.html
        = output/ops.html(먼저 `GITHUB_TOKEN=$(gh auth token) python experiments/ops-dashboard/build_ops.py` — 업로드 없이)
          의 탭 줄 `댓글` 다음에 회원 탭을 끼우고, Worker 가 채우는 댓글 탭 자리는 목업 예시로. 실제 운영 내용이 들어가므로 git 에 올리지 않는다(.gitignore).

실제로 만들 때 = 댓글 탭처럼 운영 현황 Worker(infra/ops-console)가 페이지를 열 때마다 댓글 서버(infra/board D1 users · items · reports)를
운영 키로 읽어 채운다. 새 수집 · AI · 알림 0. 이메일 · 로그인 계정 정보는 서버에 없고 화면에도 싣지 않는다.
제재 단계 · 툴팁은 댓글 탭(mock_ops_board.py)과 같은 것을 쓴다 — 서버 동작이 바뀌면 그 파일 하나만 고친다.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import design_kit as dk  # noqa: E402
import mock_ops as M  # noqa: E402
import mock_ops_board as MB  # noqa: E402

OUT = os.path.join(HERE, "output")
NAME = "운영 현황 회원 탭"
esc = dk.esc

LEAD = ("가입한 회원을 모두 보고, 별명으로 찾고, 경고 · 정지를 걸거나 풉니다. 버튼은 바로 반영됩니다. "
        "이름 · 이메일 같은 구글 계정 정보는 서버에 두지 않아 여기에도 없습니다.")
NEED_TIP = ("이 목록에 오르는 회원 — 지금 정지 중 · 경고 2회 이상 · 최근 7일에 쓴 글이 2개 이상 가려짐 · 허위 신고 2회 이상. "
            "조치를 하거나 풀면 조건이 사라질 때 목록에서 빠집니다.")
FIND_IN = ("font:inherit;font-size:16px;line-height:24px;padding:8px 12px;border:1px solid #CBD5E1;border-radius:8px;"
           "background:#fff;color:#111;flex:1;min-width:0;margin:0 8px 0 0;")

# 전체 회원 한 줄 — 누르면 그 회원 화면. 목업과 Worker 가 같은 조각을 쓴다(첫 줄은 위 선 없음)
MEM_LINE = "border-top:1px solid #E2E8F0;"
MEM_ROW = (f'<a href="__HREF__" style="display:block;padding:12px 0;__LINE__text-decoration:none;color:inherit;">'
           f'<span style="display:flex;justify-content:space-between;align-items:center;gap:8px;">'
           f'<span style="min-width:0;overflow-wrap:anywhere;"><b style="font-size:16px;line-height:24px;color:#111;">__NICK__</b> __STATE__</span>'
           f'<span style="{MB.SMALL}white-space:nowrap;">__JOINED__</span></span>'
           f'<span style="{MB.SMALL}display:block;margin:2px 0 0;">__SUB__</span></a>')

def head(title, tip=None):
    """회원 탭 소제목 — data-sub 를 달지 않아 테마가 작은 탭으로 바꾸지 않는다(세로로 이어 보임). tip = 오른쪽 `기준 ?`."""
    return (f'<div style="position:relative;font-size:{dk.SMALL};line-height:29px;color:#111;font-weight:700;margin:24px 0 10px;padding-left:{dk.ALIGN_PX}px;">'
            f'<span style="display:flex;align-items:center;gap:7px;"><span>{esc(title)}</span>{dk.tips_right([("기준", tip)]) if tip else ""}</span></div>')


ONE_ROWS = 7   # 회원 한 명 카드 줄 수(상태 · 가입 · 쓴 글 · 가려진 글 · 받은 신고 · 한 신고 · 별명 바꾼 날) — Worker 가 __N0__ ~ __S6__ 를 채운다


def find_form(value=""):
    """별명 찾기 — GET /?member=별명#tab-회원 (Worker 가 그 회원을 읽어 회원 보기 칸을 채운다)."""
    return (f'<form method="get" action="/#tab-%ED%9A%8C%EC%9B%90" style="display:flex;align-items:center;margin:0 0 6px;">'
            f'<input type="text" name="member" value="{esc(value)}" placeholder="별명으로 찾기" aria-label="별명으로 찾기" maxlength="40" style="{FIND_IN}">'
            f'<button type="submit" style="{MB.BTN_DARK}margin:0;">찾기</button></form>')


def members_tab_tpl():
    """실제 운영 현황(build_ops.py) 탭 틀 — Worker(infra/ops-console fillMembers)가 페이지를 보낼 때마다 채운다.
    자리: __MEM_FIND__ · __MEM_STATS__ · __MN_N__ · <!--MEMBERS_NEED--> · <!--MEMBERS_ONE--> · <!--MEMBERS_ALL-->, 요약 줄 __MEM_V__ · __MEM_S__."""
    return (dk.h2("회원", tab="회원") + M.note(LEAD + " 화면을 열 때마다 새로 읽습니다.") + "<div>__MEM_FIND__</div>"   # div 로 감싼다 — 찾기 칸(display:flex)이 서브탭의 hidden 을 이겨 다른 서브탭에도 보이지 않게
            + f'<div style="{MB.SMALL}margin:0 0 18px;">__MEM_STATS__</div>'
            + "<!--MEMBERS_ONE-->" + head("조치가 필요한 회원 __MN_N__명", NEED_TIP) + "<!--MEMBERS_NEED-->"
            + head("전체 회원 — 새로 가입한 순서") + "<!--MEMBERS_ALL-->")


def members_tpl():
    """Worker 가 카드를 그릴 조각 — 디자인 원본(design_kit · 이 파일)에서 만든 것을 그대로 넘긴다."""
    import json
    card = dk.dcard("__BODY__")
    i = card.index("__BODY__")
    rows = M.white_card([(f"__N{k}__", f"__V{k}__", f"__S{k}__") for k in range(ONE_ROWS)], left=40)
    t = {"open": card[:i], "close": card[i + len("__BODY__"):], "small": MB.SMALL, "dark": MB.BTN_DARK, "line": MB.BTN_LINE, "aux": MB.BTN_AUX, "sel": MB.SEL,
         "row": MB.ROW, "tip": dk.tip_label("제재", MB.BAN_TIP), "warn": M.warn("__T__"), "ok": M.ok("__T__"), "ban": MB.BAN_OPTIONS,
         "head": head("__NICK__ 회원 정보"), "rows": rows, "fold": dk.fold("최근 쓴 글 보기", "__POSTS__"),
         "find": find_form("__Q__"), "mrow": MEM_ROW, "mline": MEM_LINE}
    return "<!--MEMBERS_TPL " + json.dumps(t, ensure_ascii=False) + " MEMBERS_TPL-->"


# 예시 회원 — (별명, 상태 라벨 HTML, 왜 목록에 올랐나)
NEED = [
    ("수익보장맨", M.warn("30일 정지 · 12.30까지"), "가려진 글 3개(최근 7일) · 경고 1회"),
    ("반도체곰", M.warn("경고 2회"), "가려진 글 2개(최근 7일)"),
    ("신고왕123", M.warn("허위 신고 2회"), "되살린 글을 신고한 기록 2번 · 쓴 글 0개"),
]

ONE = {
    "nick": "반도체곰",
    "rows": [
        ("상태", M.warn("경고 2회"), "정지 없음"),
        ("가입", "11.03", "27일째"),
        ("쓴 글 · 답글", "글 41 · 답글 88", "오늘 3개"),
        ("가려진 글", "2개", "11.29 · 11.27, 신고 3명씩"),
        ("받은 신고", "9건", "셈에 넣은 신고 7건"),
        ("한 신고", "4건", "허위 신고 0회"),
        ("별명 바꾼 날", "11.10", "다음 변경 가능 12.10"),
    ],
    "posts": [
        ("11.30 13:20", "11.30 증시 시황", "[:up_hello:]반도체 두 종목만 오른 날, 나머지는 조용"),
        ("11.29 21:40", "11.29 증시 시황", "이런 글 쓰는 사람들 다 개미 털어먹으려는 거 아님? …", "가려짐"),
        ("11.29 10:05", "SK하이닉스", "외국인 매도 사흘째, 업종 전체도 같이 빠짐"),
        ("11.27 16:10", "11.27 증시 시황", "오늘은 반도체 두 종목만 오른 날", "가려짐"),
    ],
}

# (별명, 상태, 가입, 보조 줄)
ALL = [
    ("새벽개미", "", "2026.11.30 가입", "글 0 · 답글 0"),
    ("배당모으기", "", "2026.11.29 가입", "글 2 · 답글 5 · 마지막 글 2026.11.30"),
    ("수익보장맨", M.warn("12.30까지 정지"), "2026.11.21 가입", "글 6 · 답글 1 · 마지막 글 2026.11.29"),
    ("반도체곰", M.warn("경고 2회"), "2026.11.3 가입", "글 41 · 답글 88 · 마지막 글 2026.11.30"),
    ("처음온회원", "", "가입일 기록 없음", "글 1 · 답글 0 · 마지막 글 2026.10.28"),
]


def all_members():
    rows = ""
    for i, (nick, state, joined, sub) in enumerate(ALL):
        r = MEM_ROW
        for k, v in [("LINE", MEM_LINE if i else ""), ("HREF", "#one"), ("NICK", esc(nick)), ("STATE", state), ("JOINED", joined), ("SUB", sub)]:
            r = r.replace(f"__{k}__", v)
        rows += r
    return (head("전체 회원 — 새로 가입한 순서") + dk.dcard(rows)
            + f'<div style="{MB.ROW}margin:12px 0 0;"><a href="#" style="{MB.BTN_AUX}text-decoration:none;">다음 50명</a></div>')


def stickers(t):
    """글 속 스티커 코드 [:키:] → 그림 (Worker richText 와 같은 모양)."""
    return re.sub(r"\[:([a-z]+_[a-z]+):\]", r'<img src="https://img.newfact.app/board/stickers/c_\1.webp" alt="스티커" width="40" height="40" style="display:inline-block;width:40px;height:40px;margin:0 6px 0 0;vertical-align:middle;">', esc(t))


def need_card(nick, state, why):
    return dk.dcard(f'<div style="{MB.ROW}justify-content:space-between;">'
                    f'<span><b style="font-size:16px;line-height:24px;color:#111;">{esc(nick)}</b> {state}</span>'
                    f'<a href="#one" style="{MB.BTN_AUX}text-decoration:none;">회원 보기</a></div>'
                    f'<div style="{MB.SMALL}margin:6px 0 0;">{esc(why)}</div>')


def ban_row():
    opts = "".join(f"<option>{esc('제재 고르기 —' if not k else t)}</option>" for k, t in MB.BAN_OPTIONS)
    return (f'<div style="{MB.ROW}margin:4px 0 0;"><select aria-label="제재" style="{MB.SEL}">{opts}</select>'
            f'<button type="button" style="{MB.BTN_DARK}">적용</button>{dk.tip_label("제재", MB.BAN_TIP)}</div>')


def one_member():
    posts = "".join(
        f'<div style="padding:10px 0;border-top:1px solid #E2E8F0;">'
        f'<div style="{MB.SMALL}">{w} · <a href="#" style="color:#6B7280;">{esc(where)} 댓글 보기 ↗</a>'
        + (f' {M.warn(p[3])}' if len(p) > 3 else "") + '</div>'
        f'<div style="font-size:15px;line-height:22px;color:#374151;margin:2px 0 0;">{stickers(t)}</div></div>'
        for p in ONE["posts"] for w, where, t in [p[:3]])
    return ('<div id="one"></div>'
            + head(f'{ONE["nick"]} 회원 정보')
            + M.white_card(ONE["rows"], left=40)
            + ban_row()
            + '<div style="height:12px;"></div>'
            + dk.fold("최근 쓴 글 보기", f'<div style="padding:0 2px;">{posts}</div>'))


def members_tab():
    find = find_form("반도체곰")
    stats = f'<div style="{MB.SMALL}margin:0 0 18px;">전체 회원 1,284명 · 오늘 가입 12명 · 오늘 글 쓴 회원 96명</div>'
    return (dk.h2("회원", tab="회원") + M.note(LEAD) + find + stats
            + one_member()
            + head(f"조치가 필요한 회원 {len(NEED)}명", NEED_TIP)
            + "".join(need_card(*n) for n in NEED)
            + all_members())


def main():
    os.makedirs(OUT, exist_ok=True)
    summary = M.white_card([("회원", M.warn(f"조치가 필요한 회원 {len(NEED)}명"), "전체 1,284명 · 오늘 가입 12명 · 회원 탭")])
    body = dk.sub_label("요약 탭에 더해지는 줄") + summary + members_tab()
    body = dk.align_titles(dk.WRAP_OPEN + body + dk.WRAP_CLOSE)
    path = dk.write_mock(body, os.path.join(OUT, "mock_ops_members.html"), NAME)
    page = open(path, encoding="utf-8").read()   # 목업은 로그인을 안 쓴다 — 테마에 든 Firebase 웹 키 값은 비운다(댓글 목업 KEY_RE 와 같이)
    open(path, "w", encoding="utf-8").write(re.sub(r"(apiKey:\s*')[^']*(')", r"\1\2", page))
    print(f"[{NAME}] {path}")


def preview():
    s = open(os.path.join(OUT, "ops.html"), encoding="utf-8").read()
    i = s.find('<h2 data-tab="메모"')
    s = s[:i] + dk.align_titles(members_tab()) + s[i:]
    hidden = "".join(MB.item_card(it, MB.hidden_buttons(), it["note"]) for it in MB.HIDDEN)
    reports = "".join(MB.item_card(it, MB.report_buttons(), f'셈에 넣지 않은 신고 — {esc(it["why"])}') for it in MB.REPORTS)
    for a, b in [("__BOARD_V__", M.warn(f"가려진 글 {len(MB.HIDDEN)}개")), ("__BOARD_S__", f"확인할 신고 {len(MB.REPORTS)}개 · 댓글 탭"),
                 ("__BH_N__", str(len(MB.HIDDEN))), ("__BR_N__", str(len(MB.REPORTS))), ("<!--BOARD_HIDDEN-->", hidden), ("<!--BOARD_REPORTS-->", reports)]:
        s = s.replace(a, b)
    s = re.sub(r"(apiKey:\s*')[^']*(')", r"\1\2", s).replace("<title>", "<title>미리보기 — ", 1)
    open(os.path.join(OUT, "mock_ops_preview.html"), "w", encoding="utf-8").write(s)
    print(f"[{NAME}] 미리보기 output/mock_ops_preview.html")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    preview() if "--preview" in sys.argv else main()
