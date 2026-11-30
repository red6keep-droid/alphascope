"""댓글 읽기 화면(board.js) 시험 페이지 · 시험 자료 만들기 (2026-11-29).

    python experiments/comments/board/test/build_test.py   → experiments/comments-board/output/

- 목업 서버(localhost:8800)는 `<폴더>/output/` 만 열어 주므로 시험 페이지는 experiments/comments-board/output/ 에 둔다.
  board.js · board.css · board-extra.css 는 그 폴더의 심볼릭 링크(고치면 새로고침만).
- 틀 = 목업과 같은 시황 글(market-commentary/output/mock_story.html). 그림 = comments/output 의 사본.
- 자료 = 실제 board.newfact.app(기본) 또는 ?fixture=1 이면 이 스크립트가 만든 fixtures/(목업 mock_comments.py 의 예시 글 · 숫자 그대로).
- ?mocknow=1 = 지금 시각을 목업과 같은 11.27 15:40 으로(NEW 표시 비교용). 시험 페이지에서만.
"""
import hashlib
import json
import os
import re
import sys
import warnings
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.dirname(HERE)
CMT = os.path.dirname(BOARD)
EXP = os.path.dirname(CMT)
OUT = os.path.join(EXP, "comments-board", "output")
FX = os.path.join(OUT, "fixtures")
KST = timezone(timedelta(hours=9))

warnings.filterwarnings("ignore")
sys.path[:0] = [CMT, EXP]
import mock_comments as M  # noqa: E402 — 예시 글 · 좋아요 수 · 답글 수를 목업과 같게


def ms(when, year=2026):
    md, hm = when.split()
    mo, d = map(int, md.split("."))
    h, mi = map(int, hm.split(":"))
    return int(datetime(year, mo, d, h, mi, tzinfo=KST).timestamp() * 1000)


def iid(*parts):
    return hashlib.md5("|".join(parts).encode()).hexdigest()[:12]


def who(name):
    if name == "owner":
        return {"nick": "Newfact", "owner": True}
    v = {"nick": name}
    if name in M.CHAR:
        v["ava"] = M.CHAR[name][1]   # 캐릭터 = 자기 그림 + char 표시(11-30 서버 칸) → 화면 왕관 · 소개 페이지 링크
        v["char"] = True
    if name == M.ME:
        v["ava"] = M.ME_AVA
    return v


def post(c, key, seq):
    name, when, title, text, state, replies = c
    pid = iid(key, str(seq), title)
    if state == "hidden":
        return {"id": pid, "hidden": True, "replies": 0, "created": ms(when), "seq": seq}, []
    up, down = M.counts(name + title)
    p = {"id": pid, **who(name), "text": text, "created": ms(when), "up": up, "down": down, "seq": seq, "title": title, "replies": M.rcount(name + title)}
    if "sym" in M.EXTRA.get(title, {}):
        p["sym"] = M.EXTRA[title]["sym"]
    reps = []
    for k, (rw, rwhen, rtext) in enumerate(replies):
        rid = iid(pid, str(k))
        if not rw:
            reps.append({"id": rid, "hidden": True, "replies": 0, "created": ms(rwhen)})
            continue
        u, d = M.counts(rw + rtext)
        r = {"id": rid, **who(rw), "text": rtext, "created": ms(rwhen), "up": u, "down": d}
        if rw == M.ME:
            r["edited"] = ms(rwhen) + 60000
        reps.append(r)
    return p, reps


def dump(path, data):
    fp = os.path.join(FX, path)
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    json.dump(data, open(fp, "w", encoding="utf-8"), ensure_ascii=False)


def place(key, cmts, deleted_at=None):
    """cmts = 최신이 위(목업 꼴). seq = 오래된 것 1번부터. deleted_at = 그 자리 글을 `삭제된 글(답글 있음)` 로."""
    n = len(cmts)
    items = []
    for i, c in enumerate(cmts):
        seq = n - i
        p, reps = post(c, key, seq)
        if deleted_at is not None and i == deleted_at:
            p = {"id": p["id"], "deleted": True, "replies": 2, "created": p["created"], "seq": seq}
        items.append(p)
        dump(f"v1/{key}/t/{p['id']}.json", {"v": 1, "key": key, "post": p, "replies": reps})
    chunks = -(-n // 50)
    dump(f"v1/{key}/index.json", {"v": 1, "key": key, "posts": n, "chunk_size": 50, "chunks": chunks, "items": items[:20]})
    for b in range(chunks):
        dump(f"v1/{key}/b/{b}.json", {"v": 1, "key": key, "chunk": b, "items": [x for x in items if b * 50 < x["seq"] <= (b + 1) * 50]})
    return items


def fixtures():
    many = M.STORY_CMTS + [M.THREAD] + M.ARTICLE_MORE + M.STOCK_CMTS + M.REPORT_CMTS[1:] + M.ISSUE_CMTS[1:] + M.FORECAST_CMTS[1:]
    place("p-fx-many", many, deleted_at=8)                                   # 37개 = 5 → 15 → 25 → 35 → 37 → 접기
    place("p-fx-stock", M.STOCK_CMTS)                                        # 카드 3장 (목업 cards)
    place("p-fx-one", [M.ONE_CMT])                                           # 카드 1장 (목업 card-one)
    place("p-fx-thread", [M.THREAD])                                         # 글 화면 (목업 thread-guest)
    today20 = M.STORY_CMTS + [M.TODAY_MORE[k % len(M.TODAY_MORE)] for k in range(15)]
    place("market-kr-2026-11-27", today20)                                   # 목업 days-many
    place("market-kr-2026-11-26", M.YDAY_CMTS)
    place("market-kr-2026-11-25", M.DAY2_CMTS)
    dump("v1/market-kr/days.json", {"v": 1, "kind": "market-kr", "days": [{"date": "2026-11-27", "posts": 20}, {"date": "2026-11-26", "posts": 12}, {"date": "2026-11-25", "posts": 3}]})


HARNESS = """<script>(function(){
var sp=new URLSearchParams(location.search),keep=[];
if(sp.get('fixture')){window.NF_BOARD_DATA='/comments-board/output/fixtures/';keep.push('fixture=1');}
if(sp.get('mocknow')){var T=Date.UTC(2026,10,27,6,40);Date.now=function(){return T;};keep.push('mocknow=1');}
if(sp.get('fakeapi')){keep.push('fakeapi='+sp.get('fakeapi'));document.write('<script src="fakeapi.js"><\\/script>');}
window.NF_BOARD_IMG='/comments/output/';
window.NF_BOARD_CHAR_PAGE='/comments/output/mock_comments_characters.html';
window.NF_BOARD_PAGE_URL='board_comment.html'+(keep.length?'?'+keep.join('&'):'');
if(sp.get('key'))window.NF_BOARD_KEY=sp.get('key');
})();</script>"""
HEAD = ('<link rel="stylesheet" href="board.css"><link rel="stylesheet" href="board-extra.css">'
        '<script src="board.js" defer></script>')


def page(name, title, body=None, h3="댓글"):
    p = open(M.BASE, encoding="utf-8").read()
    p = M.KEY_RE.sub(r"\1\2", p)
    p = re.sub(r"<title>[^<]*</title>", f"<title>{title} — 댓글 읽기 시험</title>", p, count=1)
    if body is not None:
        p = re.sub(r'(<h3 class="post-title">)[^<]*(</h3>)', lambda m: m.group(1) + h3 + m.group(2), p, count=1)   # 실제 고정 페이지 제목 자리 — board.js 가 바꾼다
        op = '<div class="post-body entry-content">'
        a = p.index(op) + len(op)
        e = p.index('</div><div class="post-share-buttons', a)
        p = p[:a] + body + p[e:]
    h = p.lower().find("</head>")
    p = p[:h] + HARNESS + HEAD + p[h:]
    open(os.path.join(OUT, name), "w", encoding="utf-8").write(p)
    print(f"[board-test] {name}")


BANNER = "https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/images/commentary-2026-11-27-pm-1b6e65f2.webp"
TID = iid("p-fx-thread", "1", M.THREAD[2])
LINKS = [
    ("글 끝 카드 — 실제 자료 (증시 전망 엔비디아, 댓글 1개)", "board_post.html?key=p-forecast-nvda-2026q3"),
    ("글 끝 카드 — 실제 자료 · 댓글 0", "board_post.html?key=p-fx-nothing"),
    ("글 끝 카드 3장 — 시험 자료 (목업 `글 아래 댓글 카드` 와 비교)", "board_post.html?key=p-fx-stock&fixture=1&mocknow=1"),
    ("글 끝 카드 1장 — 시험 자료 (목업 `카드 1개`)", "board_post.html?key=p-fx-one&fixture=1&mocknow=1"),
    ("댓글 보기 — 실제 자료", "board_comment.html?k=p-forecast-nvda-2026q3&t=" + "엔비디아 실적 전망"),
    ("댓글 보기 — 37개 · 5 → 10개씩 더 보기 → 접기 · 가려진 글 · 삭제된 글", "board_comment.html?k=p-fx-many&t=더 보기 시험&fixture=1"),
    ("댓글 보기 — 시황 지난날 이어 보기 (목업 `오늘 20개`)", "board_comment.html?k=market-kr-2026-11-27&fixture=1&i=" + BANNER),
    ("글 화면 — 로그인 전 (목업 `댓글 글 화면 로그인 전`)", "board_comment.html?k=p-fx-thread&c=" + TID + "&t=11.27 증시 시황&fixture=1"),
    ("맨 위 · 실제 자료 — 엔비디아 댓글 보기 (60거래일 종가 그래프)", "board_comment.html?k=stock-nvda&t=엔비디아"),
    ("맨 위 · 실제 자료 — SK하이닉스 댓글 보기", "board_comment.html?k=stock-000660&t=SK하이닉스"),
    ("맨 위 · 실제 자료 — 한국 증시 리포트 11.27 (코스피 한 줄 + 하루 그래프)", "board_comment.html?k=kr-report-2026-11-27"),
    ("맨 위 · 실제 자료 — 한국 증시 리포트 11.20 (지난날 = 코스피 한 줄만)", "board_comment.html?k=kr-report-2026-11-20"),
    ("맨 위 · 실제 자료 — 11.27 증시 시황 (배너)", "board_comment.html?k=market-kr-2026-11-27&i=" + BANNER),
    ("맨 위 · 실제 자료 — 증시 전망 (큰 제목만)", "board_comment.html?k=p-forecast-nvda-2026q3&t=증시 전망&h=엔비디아 실적 뒤 반도체는?"),
    ("쓰기 시험 · 회원 — 댓글 보기 (연필 = 글쓰기 · 점 세 개 · 좋아요 남은 2번)", "board_comment.html?k=market-kr-2026-11-27&fixture=1&fakeapi=member&reset=1&u=/2026/11/1127.html"),
    ("쓰기 시험 · 회원 — 글 화면 (답글 칸 · 내 답글 수정 · 지우기 · 신고)", "board_comment.html?k=p-fx-thread&c=" + TID + "&t=11.27 증시 시황&fixture=1&fakeapi=member&reset=1"),
    ("쓰기 시험 · 처음 쓰는 회원 — 연필 → 프로필 만들기 → 운영 원칙 → 프로필 설정", "board_comment.html?k=market-kr-2026-11-27&fixture=1&fakeapi=first&reset=1"),
    ("쓰기 시험 · 로그인 전 — 연필 · 좋아요 = 로그인 창", "board_comment.html?k=market-kr-2026-11-27&fixture=1&fakeapi=guest&reset=1"),
    ("쓰기 시험 · 정지된 계정 — 쓰면 서버 문장", "board_comment.html?k=p-fx-thread&c=" + TID + "&t=11.27 증시 시황&fixture=1&fakeapi=banned&reset=1"),
    ("내 프로필 (회원)", "board_comment.html?me=1&fakeapi=member&reset=1"),
    ("내 프로필 · 쓴 것 없음 (빈 칸 안내)", "board_comment.html?me=1&fakeapi=empty&reset=1"),
    ("프로필 설정 · 별명 30일 안 (내 프로필 → 프로필 편집 → 별명 바꿔 완료)", "board_comment.html?me=1&fakeapi=locked&reset=1"),
    ("불러오는 중 — 댓글 보기 (모든 자료 3초 늦게)", "board_comment.html?k=market-kr-2026-11-27&fixture=1&fakeapi=member&reset=1&slow=1"),
    ("댓글 0 — 증시 전망 실제 자료(댓글 없는 자리)", "board_comment.html?k=p-forecast-empty-test&t=증시 전망&h=S&P 500 급락, 반등할까 더 빠질까?"),
]


def index_page():
    rows = "".join(f'<li><a href="{u}">{M.esc(n)}</a></li>' for n, u in LINKS)
    body = (f'<div style="font-size:16px;line-height:26px;"><p>댓글 읽기 화면(board.js) 시험. 실제 자료 = board.newfact.app, 시험 자료 = fixtures/.</p>'
            f'<ul>{rows}</ul></div>')
    page("board_test.html", "댓글 읽기 시험 목록", body, h3="댓글 읽기 시험")


def links():
    for f in ("board.js", "board.css", "board-extra.css", "fakeapi.js"):
        dst = os.path.join(OUT, f)
        if os.path.islink(dst) or os.path.exists(dst):
            os.remove(dst)
        os.symlink(os.path.join("..", "..", "comments", "board", *(["test"] if f == "fakeapi.js" else []), f), dst)


def main():
    os.makedirs(OUT, exist_ok=True)
    links()
    fixtures()
    page("board_post.html", "글 끝 카드")
    page("board_comment.html", "댓글 보기", '<div id="nf-board-page" data-nf-board="page"></div>')
    index_page()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
