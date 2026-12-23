"""새 댓글 운영 — 글 · 답글 목록 보기 / 고른 것 지우기 (손으로 돌리는 GitHub 실행 board-admin.yml, 2026-11-30)

    python experiments/comments/board_admin.py list                 # 지우지 않음 — 지금 서버에 있는 글 · 답글 표
    python experiments/comments/board_admin.py remove ID1,ID2,...   # 고른 것만 지움(운영자 지우기 = 작성자 지우기와 같음, 이전 판도 같이)
    python experiments/comments/board_admin.py feed                 # 토론방 모음 파일(v1/feed/{방}.json) 전부 다시 — 처음 한 번 · 어긋났을 때

운영 키(BOARD_ADMIN_KEY)는 GitHub 시크릿에만 — 이 PC 에서는 돌지 않는다. 목록은 화면에 공개된 것(별명 · 제목 · 내용)만 찍고 계정 번호는 찍지 않는다.
누가 = 별명 · `운영자` · `캐릭터 ○○` · `옮긴 글`(옛 댓글에서 옮겨 온 독자 글 — 별명 없는 계정).
"""
import datetime
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "comment-reply"))
from board_client import BoardClient  # noqa: E402

KST = datetime.timezone(datetime.timedelta(hours=9))


def who(it):
    if it.get("owner") or it.get("nick") == "Newfact":
        return "운영자"
    if it.get("char"):
        return f"캐릭터 {it.get('nick') or ''}".strip()
    if it.get("hidden"):
        return "(가려진 글)"
    n = it.get("nick")
    return "옮긴 글(별명 없음)" if not n or n == "회원" else n   # 서버 view: 별명 없는 계정 = `회원`


def cut(t, n=40):
    t = " ".join(str(t or "").split())
    return t if len(t) <= n else t[:n] + "…"


def listing(c):
    items = c.list_new(0)
    live = [i for i in items if not i.get("deleted")]
    rows = ["| # | 아이디 | 자리 | 종류 | 누가 | 쓴 때(한국) | 제목 · 내용 |", "|---|---|---|---|---|---|---|"]
    for n, i in enumerate(live, 1):
        at = datetime.datetime.fromtimestamp((i.get("created") or 0) / 1000, KST).strftime("%m-%d %H:%M")
        body = (f"**{cut(i.get('title'), 20)}** " if i.get("title") else "") + cut(i.get("text"))
        rows.append(f"| {n} | `{i['id']}` | {i.get('key', '')} | {'글' if i.get('kind') == 'post' else '답글'} | {who(i)} | {at} | {body.replace('|', '/')} |")
    head = f"전체 {len(items)}건 · 지워지지 않은 것 {len(live)}건 (지운 것 {len(items) - len(live)}건은 표에서 뺌)\n"
    out = head + "\n".join(rows)
    print(out)
    summ = os.environ.get("GITHUB_STEP_SUMMARY")
    if summ:
        open(summ, "a", encoding="utf-8").write("## 새 댓글 글 · 답글\n\n" + out + "\n")


def remove(c, ids):
    ok = 0
    for i in [x.strip() for x in ids.split(",") if x.strip()]:
        try:
            c._call("POST", "/v1/admin/remove", {"item": i})
            ok += 1
            print(f"지움 {i}")
        except RuntimeError as e:
            print(f"::warning::{i} 못 지움 — {e}")
    print(f"지움 {ok}건")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    mode = sys.argv[1] if len(sys.argv) > 1 else "list"
    c = BoardClient()
    if mode == "remove":
        remove(c, sys.argv[2] if len(sys.argv) > 2 else "")
    elif mode == "feed":
        print("토론방 모음 다시 만듦 — 방마다 글 수", c._call("POST", "/v1/admin/feed", {}).get("counts"))
        sys.exit(0)
    else:
        listing(c)
