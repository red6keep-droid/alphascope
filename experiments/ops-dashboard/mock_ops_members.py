"""운영 현황 `회원` 탭 — 회원 찾기 · 조치가 필요한 회원 · 회원 한 명 · 전체 회원 목록 (목업, 예시 회원 · 숫자는 지어낸 것).

    python experiments/ops-dashboard/mock_ops_members.py             → output/mock_ops_members.html (회원 탭 — 기간 고르기 · 회원 한 명 · 목록으로가 실제처럼 눌림)
    python experiments/ops-dashboard/mock_ops_members.py --live <받은 운영 화면> [결과 폴더]   → mock_ops_members.html
        = 회원이 많을 때의 시안을 지금 운영 화면(새 탭 구조)의 회원 칸에 끼운 것. 받은 화면 = KV dash:html
    python experiments/ops-dashboard/mock_ops_members.py --preview   → output/mock_ops_preview.html
        = output/ops.html(먼저 `GITHUB_TOKEN=$(gh auth token) python experiments/ops-dashboard/build_ops.py` — 업로드 없이)
          의 탭 줄 `댓글` 다음에 회원 탭을 끼우고, Worker 가 채우는 댓글 탭 자리는 목업 예시로. 실제 운영 내용이 들어가므로 git 에 올리지 않는다(.gitignore).

실제 화면 = 운영 현황 Worker(infra/ops-console)가 페이지를 열 때마다 댓글 서버(infra/board D1 users · items · reports)를
운영 키로 읽어 채운다. 새 수집 · AI · 알림 0.
회원이 많을 때(2027-01-01): 전체를 넘겨 보는 목록은 없다 — 찾기 · 숫자 · 조치 필요 · 새 가입(날짜별 가입 수 · 가입한 기간으로 보기 = 오늘 · 7일 · 30일 · 직접 입력) · 활동(최근 7일).
구글 이메일 = 댓글 서버에 없다. 회원 한 명을 열 때만 Worker 가 Firebase 에서 읽어 그 화면에 보여 주고 저장하지 않는다(개인정보처리방침 시행일부터).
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

def head(title, tip=None, cap=False):
    """회원 탭 소제목 — data-sub 를 달지 않아 테마가 작은 탭으로 바꾸지 않는다(세로로 이어 보임). tip = 오른쪽 `기준 ?`.
    cap = 운영 화면 스크립트가 캡슐 줄(3단, data-sub3)로 만드는 소제목."""
    sub3 = ' data-sub3="1"' if cap else ""
    return (f'<div{sub3} style="position:relative;font-size:{dk.SMALL};line-height:29px;color:#111;font-weight:700;margin:24px 0 10px;padding-left:{dk.ALIGN_PX}px;">'
            f'<span style="display:flex;align-items:center;gap:7px;"><span>{esc(title)}</span>{dk.tips_right([("기준", tip)]) if tip else ""}</span></div>')


ONE_ROWS = 7   # 회원 한 명 카드 줄 수(상태 · 가입 · 쓴 글 · 가려진 글 · 받은 신고 · 한 신고 · 별명 바꾼 날) — Worker 가 __N0__ ~ __S6__ 를 채운다


def find_form(value=""):
    """별명 찾기 — GET /?member=별명#tab-회원 (Worker 가 그 회원을 읽어 회원 보기 칸을 채운다)."""
    return (f'<form method="get" action="/#tab-%ED%9A%8C%EC%9B%90" style="display:flex;align-items:center;margin:0 0 6px;">'
            f'<input type="text" name="member" value="{esc(value)}" placeholder="별명으로 찾기" aria-label="별명으로 찾기" maxlength="40" style="{FIND_IN}">'
            f'<button type="submit" style="{MB.BTN_DARK}margin:0;">찾기</button></form>')


JOIN_N = 14   # 하루 가입 수 막대 수(댓글 서버 /v1/admin/users 의 days 와 같게)
PLOT_BASE, PLOT_FULL = 120.0, 113.0   # 공용 막대 그래프의 바닥 선 위치 · 눈금 끝까지의 높이(px) — 아래 join_chart_tpl 이 실제 조각에서 다시 확인한다


def join_chart_tpl():
    """하루 가입 수 막대 그래프 틀 — 공용 그래프 조각(chart_card)을 그대로 쓰되 값 자리만 비운다.
    자리: __BT{k}__ · __BH{k}__(막대 위치 · 높이 px) · __LT{k}__ · __LV{k}__(값 글자 위치 · 값) · __LX{k}__(날짜) · __TK0__ ~ __TK4__(눈금 0 ~ 끝).
    Worker(joinChart) · 아래 join_chart 가 같은 셈으로 채운다: 눈금 끝 = 값을 다 담는 보기 좋은 수, 높이 = 값 / 눈금 끝 × PLOT_FULL."""
    # 값 310 = 눈금 0 ~ 400 다섯 줄이 나오는 값(눈금 글자 자리도 세 자리 수 폭)
    h = M.QC.chart_card(f"하루 가입 수 (명, 최근 {JOIN_N}일)", [(f"00.{k:02d}", [310]) for k in range(JOIN_N)], [M.QC.amber],
                        [lambda v: "#111"], [], fmt=lambda v: f"{v:.0f}")
    n = [0]

    def bar(m):
        assert abs(float(m.group(1)) + float(m.group(2)) - PLOT_BASE) < 0.2 and abs(float(m.group(2)) - 310 / 400 * PLOT_FULL) < 0.2, "공용 그래프 치수가 바뀜 — PLOT_BASE · PLOT_FULL 을 맞춘다"
        k = n[0]
        n[0] += 1
        return f"top:__BT{k}__px;height:__BH{k}__px;background:"
    h = re.sub(r"top:([\d.]+)px;height:([\d.]+)px;background:(?=#F59E0B)", bar, h)
    assert n[0] == JOIN_N
    n[0] = 0

    def lab(m):
        k = n[0]
        n[0] += 1
        return f"left:calc({m.group(1)}% + -16px);width:32px;top:__LT{k}__px;height:15px;{m.group(2)}>__LV{k}__<"
    h = re.sub(r"left:calc\(([\d.]+)% \+ -[\d.]+px\);width:[\d.]+px;top:[\d.]+px;height:15px;([^>]*)>310<", lab, h)
    assert n[0] == JOIN_N
    for k in range(JOIN_N):
        assert f">00.{k:02d}<" in h
        h = h.replace(f">00.{k:02d}<", f">__LX{k}__<")   # 틀을 만들 때의 이름 = 날짜와 같은 다섯 글자(칸 폭이 이름 길이로 정해진다)
    n[0] = 0

    def tick(m):
        k = n[0]
        n[0] += 1
        return f'{m.group(1)}>__TK{k}__<'
    h = re.sub(r'(font-size:10px;color:#6B7280;")>\d+<', tick, h)
    assert n[0] == 5
    return h


def nice_top(mx):
    """눈금 끝 — 네 칸으로 나눠 값을 다 담는 가장 작은 보기 좋은 수(칸 = 1 · 2 · 5 × 10ⁿ)."""
    step, k = 1, 0
    while step * 4 * 0.89 < mx:   # 막대 위 값 글자 자리(19px)를 남긴다
        k += 1
        step = (1, 2, 5)[k % 3] * 10 ** (k // 3)
    return step * 4


def join_chart(days):
    """days = [(날짜 글자, 가입 수)] JOIN_N 개 — 틀을 채운다(Worker joinChart 와 같은 셈)."""
    h, top = join_chart_tpl(), nice_top(max(n for _, n in days))
    for k, (d, n) in enumerate(days):
        bh = round(n / top * PLOT_FULL, 1)
        for a, v in ((f"__BT{k}__", f"{PLOT_BASE - bh:.1f}"), (f"__BH{k}__", f"{bh:.1f}"), (f"__LT{k}__", f"{PLOT_BASE - bh - 19:.1f}"), (f"__LV{k}__", str(n)), (f"__LX{k}__", d)):
            h = h.replace(a, v)
    for k in range(5):
        h = h.replace(f"__TK{k}__", str(top // 4 * k))
    return h


def list_title(t):
    """캡슐 안 목록 제목 — 카드 밖 작은 제목."""
    return f'<div style="font-size:16px;line-height:24px;color:#111;font-weight:700;margin:20px 0 8px;padding-left:{dk.ALIGN_PX}px;">{t}</div>'


# 가입한 기간 고르기 — MY 보유 종목 · 모의투자의 수익률 기간과 같은 꼴(my-stocks/mock_my_page.period_bar):
# 캡슐 스위치 `오늘 · 7일 · 30일 · 직접 입력` + 오른쪽에 달력 아이콘과 고른 기간, `직접 입력` 을 고르면 아래에 날짜 두 칸.
# 다른 점 = 이 화면은 Worker 가 그려 보내므로 캡슐이 주소(?mr=)로 가는 버튼이고, 직접 입력은 날짜 두 칸 아래 `조회` 버튼으로 보낸다(날짜를 치는 도중에 보내지지 않게).
PERIODS = [("today", "오늘"), ("7", "7일"), ("30", "30일")]   # ?mr= 값. 직접 입력 = custom(+ mf · mt)
PERIOD_IN = "height:41px;box-sizing:border-box;padding:0 8px;border:1px solid #E2E8F0;border-radius:8px;background:#fff;font:inherit;font-size:15px;color:#111;min-width:0;flex:1 1 0;"   # = mock_my_page.PERIOD_IN
CAL_ICON = ('<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none;display:block;">'
            f'{dk.ICON_GLYPHS["calendar"]}</svg>')
PERIOD_CSS = ("<style>[data-rcustom][hidden]{display:none !important;}[data-rd]{position:relative;overflow:hidden;line-height:39px;}"
              "[data-rd]::-webkit-date-and-time-value{text-align:left;min-width:0;margin:0;line-height:39px;}[data-rd]::-webkit-datetime-edit{padding:0;line-height:39px;}"
              "[data-rd]::-webkit-datetime-edit-fields-wrapper{padding:0;}[data-rd]::-webkit-calendar-picker-indicator{position:absolute;inset:0;width:auto;height:auto;margin:0;padding:0;opacity:0;cursor:pointer;}</style>")
ACT = 'action="/#tab-%ED%9A%8C%EC%9B%90"'


def period_bar(on="__TPL__", rng="__RANGE__", mf="__MF__", mt="__MT__"):
    """on = today · 7 · 30 · custom. 틀(on="__TPL__")의 자리 = __SEL_키__(true/false) · __CHID__(직접 입력 칸 숨김) · __RANGE__ · __MF__ · __MT__ — Worker 가 채운다."""
    tpl = on == "__TPL__"
    sel = lambda k: f"__SEL_{k}__" if tpl else ("true" if on == k else "false")   # noqa: E731
    seg = "".join(f'<button class="seg" type="submit" name="mr" value="{k}" role="tab" aria-selected="{sel(k)}">{esc(n)}</button>' for k, n in PERIODS)
    seg += (f'<button class="seg" type="button" role="tab" aria-selected="{sel("custom")}" '
            "onclick=\"var g=this.closest('[data-mperiod]'),c=g.querySelector('[data-rcustom]');c.hidden=false;"
            "[].forEach.call(g.querySelectorAll('.seg'),function(b){b.setAttribute('aria-selected','false');});this.setAttribute('aria-selected','true');"
            "g.querySelector('[data-rtext]').parentNode.style.display='none';\">직접 입력</button>")
    box = lambda k, lab, v: (f'<span style="position:relative;display:block;flex:1 1 0;min-width:130px;">'   # noqa: E731 — 130 = 날짜가 안 잘리는 폭(폰 360 에서 두 칸이 한 줄, 조회 버튼은 아랫줄 오른쪽)
                             f'<span style="position:absolute;left:10px;top:0;bottom:0;display:flex;align-items:center;color:{dk.NOTE};pointer-events:none;z-index:1;">{CAL_ICON}</span>'
                             f'<input type="date" name="{k}" value="{v}" data-rd="{k}" aria-label="{lab}" required style="{PERIOD_IN}display:block;width:100%;min-width:0;max-width:100%;padding-left:30px;border-color:#6B7280;-webkit-appearance:none;appearance:none;"></span>')
    hid = "__CHID__" if tpl else ("" if on == "custom" else " hidden")
    rshow = "__RSHOW__" if tpl else ("none" if on == "custom" else "inline-flex")
    return (PERIOD_CSS + f'<div data-mperiod="1" style="margin:0 0 10px;">'
            f'<form method="get" {ACT} style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin:0 0 8px;">'
            f'<div class="mkt-tabs seg-row" role="tablist" aria-label="가입한 기간" style="margin:0;">{seg}</div>'
            f'<span style="margin-left:auto;display:{rshow};align-items:center;gap:4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};white-space:nowrap;">{CAL_ICON}<span data-rtext>{rng}</span></span></form>'
            f'<form method="get" {ACT} data-rcustom{hid} style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;"><input type="hidden" name="mr" value="custom">{box("mf", "시작 날짜", mf)}'
            f'<span style="color:{dk.NOTE};">~</span>{box("mt", "끝 날짜", mt)}<button type="submit" style="{MB.BTN_DARK}margin:0 0 0 auto;flex:none;">조회</button></form></div>')


def mail_line(mail="__MAIL__"):
    """회원 한 명 제목 아래 — 구글 이메일(그 회원을 열 때만 Firebase 에서 읽음 · 저장 X)."""
    return f'<div style="{MB.SMALL}margin:-4px 0 10px;padding-left:{dk.ALIGN_PX}px;overflow-wrap:anywhere;">{mail}</div>'


LIST_A, LIST_B = "<!--MEM_LIST-->", "<!--/MEM_LIST-->"
NUMS = 3   # 숫자 카드 줄 수(전체 회원 · 오늘 가입 · 최근 7일 글 쓴 회원)


def members_tab_tpl():
    """실제 운영 현황(build_ops.py) 탭 틀 — Worker(infra/ops-console fillMembers)가 페이지를 보낼 때마다 채운다.
    자리: __MEM_FIND__ · __MEM_STATS__ · __MN_N__ · <!--MEMBERS_ONE--> · <!--MEMBERS_NEED--> · <!--MEMBERS_JOIN--> · <!--MEMBERS_ACT-->, 요약 줄 __MEM_V__ · __MEM_S__.
    <!--MEM_LIST--> ~ <!--/MEM_LIST--> = 회원 한 명을 열었을 때 Worker 가 빼는 부분(안내 · 캡슐 셋) — 그 화면에는 찾기와 그 회원만 남는다."""
    return (dk.h2("회원", tab="회원") + LIST_A + M.note(LEAD2 + " 화면을 열 때마다 새로 읽습니다.") + LIST_B + "<div>__MEM_FIND__</div>"   # div 로 감싼다 — 찾기 칸(display:flex)이 서브탭의 hidden 을 이겨 다른 서브탭에도 보이지 않게
            + "__MEM_STATS__"
            + "<!--MEMBERS_ONE-->" + LIST_A + head("새 가입", cap=True) + "<!--MEMBERS_JOIN-->"
            + head("조치 필요 __MN_N__명", NEED_TIP, cap=True) + "<!--MEMBERS_NEED-->"
            + head("활동", cap=True) + "<!--MEMBERS_ACT-->" + LIST_B)


def members_tpl():
    """Worker 가 카드를 그릴 조각 — 디자인 원본(design_kit · 이 파일)에서 만든 것을 그대로 넘긴다."""
    import json
    card = dk.dcard("__BODY__")
    i = card.index("__BODY__")
    rows = M.white_card([(f"__N{k}__", f"__V{k}__", f"__S{k}__") for k in range(ONE_ROWS)], left=40)
    nums = M.white_card([(f"__N{k}__", f"__V{k}__", f"__S{k}__") for k in range(NUMS)], left=60)
    t = {"open": card[:i], "close": card[i + len("__BODY__"):], "small": MB.SMALL, "dark": MB.BTN_DARK, "line": MB.BTN_LINE, "aux": MB.BTN_AUX, "sel": MB.SEL,
         "row": MB.ROW, "tip": dk.tip_label("제재", MB.BAN_TIP), "warn": M.warn("__T__"), "ok": M.ok("__T__"), "ban": MB.BAN_OPTIONS,
         "head": head("__NICK__ 회원 정보"), "rows": rows, "fold": dk.fold("최근 쓴 글 보기", "__POSTS__"),
         "find": find_form("__Q__"), "mrow": MEM_ROW, "mline": MEM_LINE,
         "nums": nums, "chart": M.chart_top(join_chart_tpl(), top=0), "base": PLOT_BASE, "full": PLOT_FULL,
         "ltitle": list_title("__T__"), "period": period_bar(), "note": M.note("__T__", margin="8px 0 0"), "mail": mail_line(), "back": back_row()}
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


def members_tab_old():
    find = find_form("반도체곰")
    stats = f'<div style="{MB.SMALL}margin:0 0 18px;">전체 회원 1,284명 · 오늘 가입 12명 · 오늘 글 쓴 회원 96명</div>'
    return (dk.h2("회원", tab="회원") + M.note(LEAD) + find + stats
            + one_member()
            + head(f"조치가 필요한 회원 {len(NEED)}명", NEED_TIP)
            + "".join(need_card(*n) for n in NEED)
            + all_members())


# ── 회원이 많을 때의 화면(2027-01-01 시안) ─────────────────────────────────────────────
# 전체 회원을 넘겨 보는 목록은 두지 않는다. 목록은 물음의 답으로만 나온다 — 조치가 필요한가 · 새로 누가 가입했나 · 누가 쓰고 있나.
# 한 사람은 찾기(별명 · 이메일)로 간다. 이메일은 회원 한 명 화면에만 보인다(목록 줄에는 싣지 않음).
LEAD2 = "회원 한 명은 찾기로 엽니다. 아래 목록은 새로 가입한 회원, 조치가 필요한 회원, 요즘 글을 쓰는 회원만 보여 줍니다."
ONE_MAIL = "semibear.kr@example.com"
JOIN_DAYS = [("12.19", 7), ("12.20", 5), ("12.21", 9), ("12.22", 11), ("12.23", 8), ("12.24", 6), ("12.25", 4),
             ("12.26", 10), ("12.27", 31), ("12.28", 12), ("12.29", 9), ("12.30", 8), ("12.31", 14), ("1.01", 12)]
# (별명, 상태, 오른쪽 글, 보조 줄)
JOINED = [
    ("새벽개미", "", "1.1 11:42", "글 0 · 답글 0"),
    ("배당모으기", "", "1.1 10:05", "글 2 · 답글 5"),
    ("미장직장인", "", "12.31 08:51", "글 1 · 답글 0"),
    ("코스피관찰", "", "12.30 07:30", "글 0 · 답글 0"),
    ("첫월급투자", "", "12.29 01:14", "글 0 · 답글 2"),
]
WRITERS = [
    ("반도체곰", M.warn("경고 2회"), "글 41 · 답글 88", "가려진 글 2개"),
    ("배당모으기", "", "글 18 · 답글 40", "가려진 글 없음"),
    ("환율보는사람", "", "글 15 · 답글 22", "가려진 글 없음"),
    ("장마감일기", "", "글 12 · 답글 9", "가려진 글 없음"),
    ("이차전지홀더", "", "글 9 · 답글 31", "가려진 글 1개"),
]
REPORTED = [
    ("수익보장맨", M.warn("12.30까지 정지"), "신고 14건", "셈에 넣은 신고 11건"),
    ("반도체곰", M.warn("경고 2회"), "신고 9건", "셈에 넣은 신고 7건"),
    ("이차전지홀더", "", "신고 3건", "셈에 넣은 신고 1건"),
]


def rows_card(rows):
    out = ""
    for i, (nick, state, right, sub) in enumerate(rows):
        r = MEM_ROW
        for k, v in [("LINE", MEM_LINE if i else ""), ("HREF", "#one"), ("NICK", esc(nick)), ("STATE", state), ("JOINED", right), ("SUB", sub)]:
            r = r.replace(f"__{k}__", v)
        out += r
    return dk.dcard(out)


def find_form2(value=""):
    return find_form(value).replace("별명으로 찾기", "별명 · 이메일로 찾기")


def one_member2():
    h = head(f'{ONE["nick"]} 회원 정보')
    return one_member().replace(h, h + mail_line(f'구글 이메일 <b style="color:#111;font-weight:700;">{esc(ONE_MAIL)}</b>'), 1)


def back_row(href="__BACK__"):
    """회원 한 명 화면 — 찾기 칸 아래 `회원 목록으로`(보던 기간 · 쪽으로 돌아간다)."""
    return f'<div style="{MB.ROW}margin:12px 0 0;"><a href="{href}" data-mem-back="1" style="{MB.BTN_AUX}text-decoration:none;">회원 목록으로</a></div>'


def members_tab(one=False, period="today"):
    nums = M.white_card([("전체 회원", "10,284명", "오늘 0시 10분에 센 값"),
                         ("오늘 가입", "12명", "지난 7일 하루 평균 13명"),
                         ("최근 7일 글 쓴 회원", "412명", "전체 회원 100명 중 4명")], left=60)
    chart = M.chart_top(join_chart(JOIN_DAYS), top=0)
    if one:   # 회원 한 명 화면 = 찾기 + 목록으로 + 그 회원만
        return dk.h2("회원", tab="회원") + "<div>" + find_form2() + "</div>" + back_row() + one_member2()
    rng, mf, n = {"today": ("1.01 ~ 1.01", "2027-01-01", 2), "7": ("12.26 ~ 1.01", "2026-12-26", 5),
                  "30": ("12.03 ~ 1.01", "2026-12-03", 5), "custom": ("", "", 5)}[period]
    return (dk.h2("회원", tab="회원") + M.note(LEAD2) + "<div>" + find_form2() + "</div>" + nums
            + head("새 가입", cap=True)
            + chart
            + list_title("가입한 기간으로 보기")
            + period_bar(period, rng, mf, "2027-01-01")
            + rows_card(JOINED[:n])
            + M.note("예시 회원입니다. 줄을 누르면 그 회원 정보를 엽니다.", margin="8px 0 0")
            + head(f"조치 필요 {len(NEED)}명", NEED_TIP, cap=True)
            + "".join(need_card(*n) for n in NEED)
            + head("활동", cap=True)
            + list_title("최근 7일 글을 많이 쓴 회원")
            + rows_card(WRITERS)
            + list_title("최근 7일 신고를 많이 받은 회원")
            + rows_card(REPORTED)
            + M.note("회원마다 최근 7일 값입니다. 10명까지 보여 줍니다.", margin="8px 0 0"))


# 목업 한 파일이 실제 화면처럼 주소(?mr= · ?u= · ?member= · #tab-회원)를 따라 바뀐다 — 화면마다 <template> 하나, 테마 스크립트보다 먼저 골라 끼운다
PICK_JS = """(function(){var q=new URLSearchParams(location.search),r=q.get('mr')||'today',k=(q.has('u')||q.has('member'))?'one':r,t=document.getElementById('mem-'+k)||document.getElementById('mem-today');
var f=document.importNode(t.content,true),keep='';['mr','mf','mt'].forEach(function(n){if(q.get(n))keep+='&'+n+'='+encodeURIComponent(q.get(n));});
['mf','mt'].forEach(function(n){var i=f.querySelector('input[name='+n+']');if(i&&k==='custom')i.value=q.get(n)||'';});
[].forEach.call(f.querySelectorAll('a[href="#one"]'),function(a){a.href='?u=1'+keep+'#tab-회원';});
var b=f.querySelector('[data-mem-back]');if(b)b.href='?sub=회원'+keep+'#tab-회원';
document.currentScript.replaceWith(f);if(!location.hash)history.replaceState(null,'',location.search+'#tab-회원');})();"""


def main():
    import build_ops as B   # 탭 세 층 · 화면 스크립트를 실제 운영 화면과 같은 것으로
    import datetime as dt
    os.makedirs(OUT, exist_ok=True)
    only = M.note("이 목업은 회원 칸만 봅니다.")

    def view(tab):
        people = (dk.h2("회원", tab="회원", line=False) + dk.sub_label("회원") + B._cut_h2(tab).replace(' data-sub="1"', "")
                  + dk.sub_label("신고") + only + dk.sub_label("가린 글") + only)
        tabs = "".join(dk.h2(n, tab=n, line=False) + only for n in ("오늘", "발행", "시스템")) + people + dk.h2("관리", tab="관리", line=False) + only
        return dk.align_titles(dk.WRAP_OPEN + tabs + dk.WRAP_CLOSE).replace('action="/#', 'action="#')
    views = {k: view(members_tab(period=k)) for k in ("today", "7", "30", "custom")}
    views["one"] = view(members_tab(one=True))
    body = "".join(f'<template id="mem-{k}">{h}</template>' for k, h in views.items()) + f"<script>{PICK_JS}</script>"
    page = B.shell(body, dt.datetime(2027, 1, 1, 17, 0))
    page = re.sub(r'<p style="margin:24px 0 0;[^>]*>1\.1 17:00 만듦.*?</p>', "", page, flags=re.S)
    page = page.replace("<title>운영 현황</title>", f"<title>{NAME}</title>", 1)
    page = re.sub(r"(apiKey:\s*')[^']*(')", r"\1\2", page)   # 목업은 로그인을 안 쓴다 — 테마에 든 Firebase 웹 키 값은 비운다
    path = os.path.join(OUT, "mock_ops_members.html")
    open(path, "w", encoding="utf-8").write(page)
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


def live(src, out_dir=OUT):
    """받은 운영 화면(KV dash:html, 새 탭 구조)의 회원 칸만 시안으로 바꿔 output/mock_ops_members.html 로.
    Worker 가 채우는 다른 자리(신고 · 가린 글 · 메모)는 예시로 채운다. 실제 운영 내용이 들어가므로 git 에 올리지 않는다."""
    s = open(src, encoding="utf-8").read()
    i = s.index("<p", s.rindex("</div>", 0, s.index("가입한 회원을 모두 보고")))
    j = s.index("<!--MEMBERS_ALL-->") + len("<!--MEMBERS_ALL-->")
    frag = dk.align_titles(members_tab())
    frag = frag[frag.index("</h2>") + 5:]
    s = s[:i] + frag + s[j:]
    hidden = "".join(MB.item_card(it, MB.hidden_buttons(), it["note"]) for it in MB.HIDDEN)
    reports = "".join(MB.item_card(it, MB.report_buttons(), f'셈에 넣지 않은 신고 — {esc(it["why"])}') for it in MB.REPORTS)
    memo = M.white_card([("#3 문제 · 12.31 09:12", M.warn("열림"), "예시 — 한국 홈 시세가 아침에 어제 값으로 보였다")])
    for a, c in [("__BOARD_V__", M.warn(f"확인할 신고 {len(MB.REPORTS)}개")), ("__BOARD_S__", f"가려진 글 {len(MB.HIDDEN)}개 · 확인할 신고 {len(MB.REPORTS)}개"),
                 ("__BH_N__", str(len(MB.HIDDEN))), ("__BR_N__", str(len(MB.REPORTS))), ("<!--BOARD_HIDDEN-->", hidden), ("<!--BOARD_REPORTS-->", reports),
                 ("__MEM_V__", M.warn(f"조치 {len(NEED)}명")), ("__MEM_S__", "전체 10,284명 · 오늘 가입 12명"),
                 ("<!--MEMO_LIST-->", memo), ("<!--RISK_MEMOS-->", M.white_card([("적어 둔 리스크", M.ok("없음"), "")])),
                 ("<!--MEMO_OPTIONS-->", "<option>#3 문제 · 열림</option>")]:
        s = s.replace(a, c)
    s = re.sub(r"<!--[A-Z_]+ \{.*?[A-Z_]+-->", "", s, flags=re.S)   # Worker 용 카드 조각
    s = re.sub(r"(apiKey:\s*')[^']*(')", r"\1\2", s)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "mock_ops_members.html")
    open(path, "w", encoding="utf-8").write(s)
    print(f"[{NAME}] {path}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--live" in sys.argv:   # --live <받은 화면> [결과 폴더]
        k = sys.argv.index("--live")
        live(*sys.argv[k + 1:k + 3])
    else:
        preview() if "--preview" in sys.argv else main()
