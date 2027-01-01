"""운영 현황 `댓글` 탭 — 가려진 글 · 확인할 신고 (2026-11-30, 기획 비공개 댓글-토론방-기획.md 3-6절 · 0-0절).

    python experiments/ops-dashboard/mock_ops_board.py   → output/mock_ops_board.html (목업, 예시 글은 지어낸 것)

실제 화면 = build_ops.py 가 이 파일의 board_tab() · board_tpl() 로 탭 틀과 카드 조각을 넣고,
운영 현황 Worker(infra/ops-console)가 페이지를 보낼 때마다 새 댓글 서버(/v1/admin/hidden · reports)를 바로 읽어 카드를 채운다
(메모 탭과 같은 방식 — 한 시간 묵은 목록이 아니라 지금 목록). 버튼 = Worker 가 운영 키로 대신 부른다.
모양 · 문구의 원본은 이 파일 하나 — Worker 는 조각(BOARD_TPL)만 받아 같은 모양으로 그린다.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import design_kit as dk  # noqa: E402
import mock_ops as M  # noqa: E402

OUT = os.path.join(HERE, "output")
NAME = "운영 현황 댓글 탭"
esc = dk.esc

SMALL = "font-size:14px;line-height:20px;color:#6B7280;"
TITLE = "font-size:16px;line-height:24px;font-weight:700;color:#111;margin:4px 0 0;"
BODY = "font-size:16px;line-height:24px;color:#374151;margin:4px 0 0;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;"
ROW = "position:relative;display:flex;flex-wrap:wrap;align-items:center;row-gap:8px;"
BTN = "display:inline-block;box-sizing:border-box;border-radius:8px;font-size:16px;line-height:24px;padding:8px 24px;cursor:pointer;margin:0 8px 0 0;font-family:inherit;"   # 보통 버튼 16/24 · 안쪽 8 24 (가이드라인 10절 버튼)
BTN_DARK = BTN + "background:#fff;border:1px solid #111;color:#111;font-weight:700;"   # 실행 버튼 — 흰 바탕 · 1px #111 · 굵게 (이름은 Worker 조각 키 `dark` 와 맞춰 그대로)
BTN_LINE = BTN + "background:#fff;border:1px solid #E2E8F0;color:#6B7280;font-weight:400;"   # 물러서기 버튼
BTN_DEL = BTN + "background:#fff;border:1px solid #d93025;color:#d93025;font-weight:700;"   # 되돌릴 수 없는 실행(지우기) — 실행 버튼 꼴에 상승색
BTN_AUX = ("display:inline-block;box-sizing:border-box;border-radius:8px;background:#fff;border:1px solid #CBD5E1;color:#333;font-size:14px;line-height:20px;"
           "font-weight:400;padding:5px 11px;cursor:pointer;font-family:inherit;white-space:nowrap;")   # 줄마다 붙는 작은 보조 동작(회원 보기 · 다음 50명)
SEL = "font:inherit;font-size:15px;line-height:22px;padding:8px 10px;border:1px solid #CBD5E1;border-radius:8px;background:#fff;color:#111;margin:0 8px 0 0;"

# 제재 툴팁 — 서버(infra/board) 지금 동작 그대로. 서버가 바뀌면 같이 고친다
BAN_TIP = "\n".join([
    "제재는 쓴 사람의 구글 계정 하나에 겁니다.",
    "· 경고 1회 — 서버 기록에 경고 수만 쌓입니다. 쓰기는 막지 않고, 회원 화면에도 아직 보이지 않습니다.",
    "· 7일 · 30일 정지 — 그날까지 글 · 답글 쓰기, 글 고치기, 좋아요 · 싫어요, 신고가 막힙니다. "
    "쓰려고 하면 \"운영원칙 위반으로 ○월 ○일까지 이용이 정지되었습니다.\" 가 뜹니다. 날짜가 지나면 저절로 풀립니다.",
    "· 영구 정지 — 같은 막힘이 끝없이 이어집니다. 문구는 \"운영원칙 위반으로 이용이 정지된 계정입니다.\"",
    "· 정지 풀기 — 기간 · 영구 정지를 바로 풉니다. 경고 수는 남습니다.",
    "정지돼도 읽기 · 내 글 지우기 · 탈퇴는 됩니다.",
    "이미 쓴 글은 그대로 남습니다 — 지우거나 가리려면 글마다 버튼을 누릅니다.",
    "탈퇴하면 정지 · 경고 기록까지 모두 지워집니다(보관 없음) — 같은 구글 계정으로 다시 가입하면 새 회원으로 시작합니다.",
    "다른 구글 계정을 새로 만들면 막지 못합니다. 이메일 · 기기 · 인터넷 주소로 같은 사람을 알아보는 장치는 없습니다(개인정보를 더 모아야 해서 넣지 않음).",
    "새 계정에도 지금 걸려 있는 것: 가입 7일 안 신고는 셈에 안 넣음 · 링크 · 연락처 금지 · 하루 30개 · 20초 간격. "
    "같은 글을 또 올리면 신고 3명에 다시 가려지고, 여기서 다시 정지할 수 있습니다.",
])
HIDDEN_TIP = ("신고 3명째에 저절로 가려진 글 · 운영자가 가린 글. "
              "되살리기 = 다시 보이고, 그 글은 다시 저절로 가려지지 않음(보호). 그 글을 신고했던 회원은 허위 신고 1회. "
              "지우기 = `삭제된 글입니다`. 제재 = 쓴 사람 경고 · 정지.")
REPORT_TIP = ("신고는 받았지만 셈에 넣지 않은 글 — 가입 7일 안 · 쓴 글 없음 · 하루 6번째부터 · "
              "허위 신고 3회 넘은 회원 · 되살린 글. 가리기 = 운영자가 가림, 문제없음 = 이 목록에서 뺌(신고 기록은 남음, 그 뒤 새 신고는 다시 목록에).")
LEAD = ("신고가 3명 쌓여 저절로 가려진 글과, 신고는 받았지만 셈에 넣지 않은 글입니다. "
        "버튼은 바로 반영되고 독자 화면은 1분 안에 바뀝니다. 지운 글 · 신고 기록은 서버에 남습니다.")
BAN_OPTIONS = [("", "쓴 사람 제재 —"), ("warn", "경고 1회"), ("d7", "7일 정지"), ("d30", "30일 정지"), ("perm", "영구 정지"), ("off", "정지 풀기")]
VERDICT = {"new": "가입 7일 안", "no-post": "쓴 글 없는 회원", "daily": "하루 6번째 신고", "false3": "허위 신고 3회 넘은 회원", "guarded": "되살린 글"}


def board_tab(hidden_html, reports_html, n_hidden, n_reports):
    """탭 틀 — 실제 화면은 n = __BH_N__ · __BR_N__, 목록 = <!--BOARD_HIDDEN--> · <!--BOARD_REPORTS--> 자리(Worker 가 채움)."""
    return (dk.h2("댓글", tab="댓글")
            + M.note(LEAD + " 화면을 열 때마다 새로 읽습니다.")
            + dk.sub_label(f"가려진 글 {n_hidden}개", HIDDEN_TIP) + hidden_html
            + dk.sub_label(f"확인할 신고 {n_reports}개", REPORT_TIP) + reports_html)


def board_tpl():
    """Worker 가 카드를 그릴 조각 — 디자인 규칙 원본(design_kit)에서 만든 것을 그대로 넘긴다."""
    card = dk.dcard("__BODY__")
    i = card.index("__BODY__")
    t = {"open": card[:i], "close": card[i + len("__BODY__"):], "small": SMALL, "title": TITLE, "body": BODY, "row": ROW,
         "dark": BTN_DARK, "line": BTN_LINE, "del": BTN_DEL, "sel": SEL, "tip": dk.tip_label("제재", BAN_TIP),
         "warn": M.warn("__T__"), "ok": M.ok("__T__"), "ban": BAN_OPTIONS, "verdict": VERDICT}
    return "<!--BOARD_TPL " + json.dumps(t, ensure_ascii=False) + " BOARD_TPL-->"


# ---------------------------------------------------------------- 목업 (예시 글은 지어낸 것)
def item_card(it, buttons, note):
    where = f'<a href="#" style="color:#6B7280;">{esc(it["where"])} 댓글 보기 ↗</a>'
    title = f'<div style="{TITLE}">{esc(it["title"])}</div>' if it.get("title") else ""
    kind = "" if it.get("title") else '<span style="color:#6B7280;">답글 · </span>'
    return dk.dcard(f'<div style="{SMALL}"><b style="color:#111;">{esc(it["nick"])}</b> · {it["when"]} · {where}</div>'
                    + title + f'<div style="{BODY}">{kind}{esc(it["text"])}</div>'
                    + f'<div style="{SMALL}margin:8px 0 12px;">{note}</div>'
                    + f'<div style="{ROW}">{buttons}</div>')


def hidden_buttons():
    opts = "".join(f"<option>{esc(t)}</option>" for _, t in BAN_OPTIONS)
    return (f'<button type="button" style="{BTN_DARK}">되살리기</button>'
            f'<button type="button" style="{BTN_DEL}">지우기</button>'
            f'<select aria-label="쓴 사람 제재" style="{SEL}">{opts}</select>'
            f'{dk.tip_label("제재", BAN_TIP)}')


def report_buttons():
    return (f'<button type="button" style="{BTN_DARK}">가리기</button>'
            f'<button type="button" style="{BTN_LINE}">문제없음</button>')


HIDDEN = [
    {"nick": "수익보장맨", "when": "11.30 14:05", "where": "엔비디아", "title": "무료 종목 받으실 분",
     "text": "매일 아침 급등주 3개 무료로 드립니다. 프로필 보시고 연락 주세요. 수익 인증 다 있습니다.", "note": "신고 3명 · 저절로 가림"},
    {"nick": "반도체곰", "when": "11.29 21:40", "where": "11.29 증시 시황", "title": "",
     "text": "이런 글 쓰는 사람들 다 개미 털어먹으려는 거 아님? 운영자는 뭐 하나", "note": "신고 4명 · 저절로 가림 · 쓴 사람 경고 1회"},
]
REPORTS = [
    {"nick": "조심조심", "when": "11.30 10:12", "where": "SK하이닉스", "title": "외국인 매도는 일시적일까요",
     "text": "사흘째 외국인 순매도인데 같은 기간 코스피도 같이 빠졌으니 업종 전체를 같이 봐야 할 것 같아요.", "why": "가입 7일 안 2명"},
    {"nick": "데이터센터", "when": "11.30 09:03", "where": "증시 전망", "title": "",
     "text": "판정 기준이 종가라면 장중 급락은 반영이 안 되는 거죠?", "why": "쓴 글 없는 회원 1명 · 하루 6번째 신고 1명"},
    {"nick": "새내기", "when": "11.29 16:20", "where": "11.29 한국 증시 리포트", "title": "용어 풀이 좋네요",
     "text": "어려운 말마다 괄호로 풀어 줘서 읽기 쉬웠습니다.", "why": "허위 신고 3회 넘은 회원 1명"},
]


def main():
    os.makedirs(OUT, exist_ok=True)
    hidden = "".join(item_card(it, hidden_buttons(), it["note"]) for it in HIDDEN)
    reports = "".join(item_card(it, report_buttons(), f'셈에 넣지 않은 신고 — {esc(it["why"])}') for it in REPORTS)
    summary = M.white_card([("댓글", M.warn(f"가려진 글 {len(HIDDEN)}개"), f"확인할 신고 {len(REPORTS)}개 · 댓글 탭")])
    body = dk.sub_label("요약 탭에 더해지는 줄") + summary + board_tab(hidden, reports, len(HIDDEN), len(REPORTS))
    body = dk.align_titles(dk.WRAP_OPEN + body + dk.WRAP_CLOSE)
    path = dk.write_mock(body, os.path.join(OUT, "mock_ops_board.html"), NAME)
    print(f"[{NAME}] {path}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
