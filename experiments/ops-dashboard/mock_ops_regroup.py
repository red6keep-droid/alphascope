"""운영 현황 새 탭 구조 목업 — 오늘 · 발행 · 시스템 · 회원 · 관리.

    python experiments/ops-dashboard/mock_ops_regroup.py <지금 운영 화면 HTML> [<목업을 쓸 output 폴더>] [<늦은 원인 기록 JSON>]

지금 운영 화면(KV dash:html — `npx wrangler kv key get dash:html --binding OPS_KV --remote` 로 받은 파일)을 옛 탭 조각으로 잘라
build_ops.regroup · today_tab 에 그대로 넣는다 — 실제 화면과 같은 코드로 묶는다. Worker 가 열 때 채우는 자리(신고 · 가린 글 · 회원 · 메모)는
댓글 · 회원 목업의 예시(지어낸 것)로 채운다. 실제 운영 내용이 들어가므로 결과물은 git 에 올리지 않는다.
GITHUB_TOKEN 이 있으면 `발행 시간` 조각(미국 · 한국 · 누적)은 받은 화면에서 자르지 않고 지금 코드(ontime.build)로 다시 만든다 — 표 · 버튼 · 안내 글을 고친 것이 목업에 보이게.
늦은 원인 기록(KV dash:ontime-why)을 셋째 값으로 주면 지난 날 원인을 GitHub 에 다시 묻지 않는다.
"""
import json
import html as H
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_ops as B  # noqa: E402

dk, M, MB, MM = B.dk, B.M, B.MB, B.MM
NAME = "운영 현황 새 탭 구조"
GO = [("독자 화면", ("시스템", "화면"), True), ("페이지 지난 값", ("시스템", "화면"), False), ("실행", ("발행", "오늘"), True), ("주기 자료", ("시스템", "수집"), True),
      ("수집 실패 줄", ("시스템", "수집"), False), ("AI 한도", ("시스템", "AI"), False), ("AI 사슬", ("시스템", "AI"), True), ("기록 브랜치", ("시스템", "기록"), True),
      ("판정 멈춤", ("발행", "전망"), True), ("되풀이 실패", ("시스템", "한도"), False), ("기준 시각", ("발행", ""), True)]


def rows_of(card):
    out = []
    for r in card.split('<span style="display:flex;justify-content:space-between')[1:]:
        name = re.search(r'font-size:16px;">(.*?)</span>', r, re.S)
        i = r.find('text-align:right;')
        if not name or i < 0:
            continue
        val = r[r.index(">", i) + 1:]
        val = val[:val.rfind("</span></span>")]
        sub = re.sub(r"<[^>]+>", "", r[name.end():r.rfind("<span", 0, i)])
        out.append((H.unescape(re.sub(r"<[^>]+>", "", name.group(1))), val.strip(), re.sub(r"\s+", " ", H.unescape(sub)).replace("\xa0", " ").strip()))
    return out


def main():
    src = sys.argv[1]
    out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "output")
    s = open(src, encoding="utf-8").read()
    b = s[s.index('<div class="post-body entry-content">'):s.rindex('<p style="margin:24px 0 0;')]
    marks = [(m.start(), m.group(1)) for m in re.finditer(r'<h2 data-tab="([^"]*)"', b)]
    parts = {n: b[p:(marks[k + 1][0] if k + 1 < len(marks) else len(b))] for k, (p, n) in enumerate(marks)}
    parts["메모"] = B.memo_tab(None)[0]
    parts["댓글"] = MB.board_tab("<!--BOARD_HIDDEN-->", "<!--BOARD_REPORTS-->", "__BH_N__", "__BR_N__")   # 틀 셋은 자료가 없는 틀이라 지금 코드로 다시 만든다
    parts["회원"] = MM.members_tab_tpl()
    made = re.search(r"(\d+)월 (\d+)일 (\d\d):(\d\d) 기준", b)
    now = B.now_kst().replace(month=int(made.group(1)), day=int(made.group(2)), hour=int(made.group(3)), minute=int(made.group(4)))
    if os.environ.get("GITHUB_TOKEN", "").strip():
        why = json.load(open(sys.argv[3], encoding="utf-8")) if len(sys.argv) > 3 else {}
        parts["발행 시간"] = B.ontime.build(now, why, None)[1]
    else:   # 받은 화면의 조각 그대로 — 옛 화면의 작은 제목에 3단 표시만 단다
        parts["발행 시간"] = parts["발행 시간"].replace('<div style="font-size:17px;line-height:25px;color:#111;font-weight:700;margin:20px 0 8px;">', '<div data-sub3="1" style="font-size:17px;line-height:25px;color:#111;font-weight:700;margin:20px 0 8px;">')
    head = b[:marks[0][0]]
    area = {("화면" if n == "독자 화면" else n): (v, sub.replace(" · `발행 시간` 탭", "").replace("메모 탭, ", "")) for n, v, sub in rows_of(head)}
    todo = []
    for n, v, sub in rows_of(parts["요약"]):
        if n == "할 일":
            continue
        go, need = next(((g, nd) for key, g, nd in GO if key in n), (None, True))
        todo.append((n, v, sub, need, go))
    body = B.regroup(now, B.today_tab(now, todo, area), parts)

    hidden = "".join(MB.item_card(it, MB.hidden_buttons(), it["note"]) for it in MB.HIDDEN)
    reports = "".join(MB.item_card(it, MB.report_buttons(), f'셈에 넣지 않은 신고 — {dk.esc(it["why"])}') for it in MB.REPORTS)
    stats = "전체 회원 1,284명 · 오늘 가입 12명 · 오늘 글 쓴 회원 96명"
    memo = M.white_card([("#3 문제 · 12.31 09:12", M.warn("열림"), "예시 — 한국 홈 시세가 아침에 어제 값으로 보였다"),
                         ("#2 리스크 · 12.20 18:40", M.ok("해결"), "예시 — 예비 모델 하나가 목록에서 내려감 · 12.21 사슬에서 뺌")])
    for a, c in [("__BOARD_V__", M.warn(f"확인할 신고 {len(MB.REPORTS)}개")), ("__BOARD_S__", f"가려진 글 {len(MB.HIDDEN)}개 · 확인할 신고 {len(MB.REPORTS)}개"),
                 ("__BH_N__", str(len(MB.HIDDEN))), ("__BR_N__", str(len(MB.REPORTS))), ("<!--BOARD_HIDDEN-->", hidden), ("<!--BOARD_REPORTS-->", reports),
                 ("__MEM_V__", M.warn(f"조치 {len(MM.NEED)}명")), ("__MEM_S__", "전체 1,284명 · 오늘 가입 12명"),
                 ("__MEM_FIND__", MM.find_form("")), ("__MEM_STATS__", stats), ("__MN_N__", str(len(MM.NEED))),
                 ("<!--MEMBERS_NEED-->", "".join(MM.need_card(*n) for n in MM.NEED)),
                 ("<!--MEMBERS_ALL-->", MM.all_members().replace(MM.head("전체 회원 — 새로 가입한 순서"), "", 1)),   # 예시 회원 줄 + `다음 50명`
                 ("<!--MEMO_LIST-->", memo), ("<!--RISK_MEMOS-->", M.white_card([("적어 둔 리스크", M.ok("없음"), "")])),
                 ("<!--MEMO_OPTIONS-->", "<option>#3 문제 · 열림</option>")]:
        body = body.replace(a, c)
    body = re.sub(r"<!--[A-Z_]+ \{.*?[A-Z_]+-->", "", body, flags=re.S)   # Worker 용 카드 조각
    body = '<span data-no-share hidden></span>' + body   # 운영자만 보는 화면 — 공유 버튼 없음(실제 화면은 build_ops.shell 이 숨긴다)
    body = dk.align_titles(dk.WRAP_OPEN + body + f"<style>{B.OPS_CSS}</style><script>{B.OPS_JS}</script>" + dk.WRAP_CLOSE)
    os.makedirs(out_dir, exist_ok=True)
    path = dk.write_mock(body, os.path.join(out_dir, "mock_ops_regroup.html"), "운영 현황")
    page = open(path, encoding="utf-8").read()
    open(path, "w", encoding="utf-8").write(re.sub(r"(apiKey:\s*')[^']*(')", r"\1\2", page))
    print(f"[{NAME}] {path} · 손볼 것 {sum(t[3] for t in todo)} · 지켜볼 것 {sum(not t[3] for t in todo)} · 영역 {len(area)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
