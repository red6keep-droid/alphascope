"""Newfact 칼럼 발행 — 문서 저장소 초안(doc/기획/미래-일기/*-초안.md) → Blogger 글.

    .venv/bin/python experiments/future-diary/publish_column.py --dry                  # 검사 + 제목 · 주소 · 크기만
    .venv/bin/python experiments/future-diary/publish_column.py 산타-랠리-2026-초안.md   # 그 편 게시(있으면 고쳐 씀)

- 순서: 발행용 본문 그리기(mock_future_diary.py --publish, 그림 = img.newfact.app) → 규칙 검사(column_check.py, 하나라도 걸리면 멈춤)
  → 이미 나간 편이면 같은 글을 고쳐 쓰고(주소 · 게시 시각 그대로), 없으면 영문 주소(SLUGS)로 먼저 올린 뒤 한글 제목으로.
- 새 편은 파일 이름을 꼭 적어야 올린다(초안 폴더에 다른 편 원고가 있어도 같이 나가지 않게).
- 그림은 먼저 img_store.py 로 그림 서버에 올린다(새 그림이 없으면 할 일 없음).
- 발행한 편 = published.json(파일 이름 → 주소 · 글 id · 홈 카드 칸 q · bold · img{kr, us}). 새 편은 게시 전에 홈 카드 칸(CARD)을 적는다.
- 홈 카드 자료 = gh-pages `columns.json`(published.json 에서 만듦, 최신 편 먼저). 게시 뒤 저절로 올리고, `--home` 은 그것만(바뀐 것 없으면 커밋 안 함).
  테마(index.html) renderColumns 가 읽는다. 그림 = img.newfact.app/study/(그 홈 시장 결론 캐릭터).
- 게시 뒤 칼럼 목록 페이지(render_column_list.py --publish)도 고친다.
- 라벨 `Newfact 칼럼` 하나. AI · 수집 0. Blogger 쓰기 = 손으로 실행할 때 편당 1 ~ 2번.
"""
import json
import os
import subprocess
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "experiments")]
sys.path.insert(0, os.path.join(ROOT, "experiments", "daily-report"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "nvda-report"))

import column_check as CC  # noqa: E402

LABELS = ["Newfact 칼럼"]
SLUGS = {   # 초안 파일 이름 → 영문 주소 이름 (한 번 정하면 바꾸지 않는다 — 검색 · 공유 링크가 끊긴다)
    "산타-랠리-2026-초안.md": "santa rally 2026",
    "양자-컴퓨터-2026-초안.md": "quantum computer bitcoin 2026",
    "테슬라-스페이스X-2026-초안.md": "tesla spacex merger 2026",
    "테슬라-스페이스X-시장-2026-초안.md": "tesla spacex merger stock market 2026",
    "테슬라-스페이스X-무산-2026-초안.md": "tesla spacex merger off 2026",
    "증권사-리포트-시범-2026-초안.md": "kospi drop cosmetics ramen 2026",
}
CARD = {   # 새 편 홈 카드 칸 — 게시 때 published.json 으로 옮긴다. q = 글 제목(홈 카드 문장), bold = 굵게 할 말, img = 시장별 결론 캐릭터(course/chars)
    "양자-컴퓨터-2026-초안.md": {"q": "양자 컴퓨터 공포, 비트코인 급락은 계속될까?", "bold": "양자 컴퓨터 공포", "img": {"kr": "column_quantum_coin.webp", "us": "column_quantum_coin.webp"}, "size": 88},
    "테슬라-스페이스X-2026-초안.md": {"q": "테슬라 · 스페이스X 합병, 테슬라 주주에게 득이 될까?", "bold": "테슬라 · 스페이스X 합병", "img": {"kr": "column_merger_gift.webp", "us": "column_merger_gift.webp"}},
    "테슬라-스페이스X-시장-2026-초안.md": {"q": "테슬라 · 스페이스X 합병, 주식시장에서는 무엇이 달라질까?", "bold": "주식시장", "img": {"kr": "column_merger_look.webp", "us": "column_merger_look.webp"}},
    "테슬라-스페이스X-무산-2026-초안.md": {"q": "테슬라 · 스페이스X 합병 무산, 득을 본 쪽은 누구일까?", "bold": "합병 무산", "img": {"kr": "column_merger_keep.webp", "us": "column_merger_keep.webp"}},
    "증권사-리포트-시범-2026-초안.md": {"q": "KOSPI가 44% 하락하는 동안, 화장품과 라면은 왜 상승했을까?", "bold": "화장품과 라면", "img": {"kr": "column_down_talk.webp", "us": "column_down_talk.webp"}},
}
PJ = os.path.join(HERE, "published.json")
IMG = "https://img.newfact.app/study/"
GH_BRANCH = "gh-pages"
OUT = os.path.join(HERE, "output")


def _env():
    from dotenv import load_dotenv
    load_dotenv(os.path.join(ROOT, ".env"))


def _title(md):
    """글 제목 = 초안 맨 위 줄에서 코너 이름(`Newfact 칼럼 — `)을 뺀 것. 머리 줄 라벨은 테마가 붙인다."""
    first = md.lstrip().splitlines()[0].lstrip("# ").strip()
    return first.split(" — ", 1)[1].strip() if first.startswith("Newfact 칼럼 — ") else first


def _find(NP, rec):
    if not rec or not rec.get("url"):
        return None
    requests, base, headers = NP._api()
    r = requests.get(f"{base}/posts/bypath", params={"path": urllib.parse.urlparse(rec["url"]).path, "fetchBodies": "false"}, headers=headers, timeout=30)
    return {"id": r.json()["id"], "url": r.json().get("url")} if r.ok else None


HOME_MAX = 4   # 홈 카드에 싣는 편 수(최신부터) — 나머지는 칼럼 목록 페이지에서


def columns_json(done):
    """published.json → 홈 카드 자료. 최신 편 먼저. `home: false` 인 편은 홈 카드에 싣지 않는다(글 · 칼럼 목록 페이지에는 그대로)."""
    order = list(done.values())   # 같은 날 낸 편은 나중에 적힌(나중에 낸) 편이 먼저
    rows = sorted(order, key=lambda r: (r.get("published", ""), order.index(r)), reverse=True)
    cols = [{"q": r.get("q") or r.get("title"), "bold": r.get("bold", ""), "url": r["url"], "date": r.get("published", ""),
             "img": {k: IMG + v for k, v in (r.get("img") or {}).items()}, **({"size": r["size"]} if r.get("size") else {})} for r in rows if r.get("url") and r.get("home", True)][:HOME_MAX]   # size = 홈 카드 그림 한 변(px, 없으면 80)
    return {"generated": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "columns": cols}


def purge():
    """홈은 jsDelivr(@gh-pages)로 읽는다 — 그쪽 사본이 12시간 남아 새 편이 안 보이므로 올린 뒤 바로 지운다."""
    import urllib.request
    try:
        urllib.request.urlopen("https://purge.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/columns.json", timeout=30).read()
        print("[홈 카드] jsDelivr 사본 지움")
    except Exception as e:
        print(f"[홈 카드] jsDelivr 사본 지우기 실패 — 12시간 안에 저절로 바뀜: {e}")


def push_home(done):
    """columns.json → gh-pages 맨 위. 내용(generated 빼고)이 같으면 커밋 안 함."""
    import tempfile
    data = columns_json(done)
    subprocess.run(["git", "-C", ROOT, "fetch", "-q", "origin", GH_BRANCH], check=True)
    with tempfile.TemporaryDirectory() as tmp:
        wt = os.path.join(tmp, "ghp")
        subprocess.run(["git", "-C", ROOT, "worktree", "add", "-q", "--detach", wt, f"origin/{GH_BRANCH}"], check=True)
        try:
            dst = os.path.join(wt, "columns.json")
            if os.path.exists(dst):
                old = json.load(open(dst, encoding="utf-8"))
                if old.get("columns") == data["columns"]:
                    print("[홈 카드] columns.json 바뀐 것 없음")
                    return True
            json.dump(data, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            subprocess.run(["git", "-C", wt, "add", "columns.json"], check=True)
            subprocess.run(["git", "-C", wt, "commit", "-q", "-m", f"Newfact 칼럼 홈 카드 {len(data['columns'])}편 (publish_column.py) [skip ci]"], check=True)
            for _ in range(3):
                if subprocess.run(["git", "-C", wt, "push", "-q", "origin", f"HEAD:{GH_BRANCH}"]).returncode == 0:
                    print(f"[홈 카드] gh-pages columns.json 올림 ({len(data['columns'])}편)")
                    purge()
                    return True
                subprocess.run(["git", "-C", wt, "pull", "-q", "--rebase", "origin", GH_BRANCH], check=True)
            return False
        finally:
            subprocess.run(["git", "-C", ROOT, "worktree", "remove", "--force", wt])


def main(names, dry):
    r = subprocess.run([sys.executable, os.path.join(HERE, "mock_future_diary.py"), "--publish"], capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode:
        sys.exit(f"발행용 본문 그리기 실패\n{r.stderr[-2000:]}")
    done = json.load(open(PJ, encoding="utf-8")) if os.path.exists(PJ) else {}
    targets = names or list(done)   # 이름 없으면 = 이미 나간 편만(고쳐 쓰기)
    if not targets:
        sys.exit("올릴 편 이름이 없다 — 새 편은 파일 이름을 적는다")
    jobs, bad = [], False
    for name in targets:
        src = os.path.join(CC.DRAFTS, name)
        out = os.path.join(OUT, "publish_" + os.path.splitext(name)[0] + ".html")
        if not os.path.exists(src) or not os.path.exists(out):
            sys.exit(f"초안 또는 발행용 본문 없음: {name}")
        if name not in SLUGS:
            sys.exit(f"SLUGS 에 영문 주소 이름이 없음: {name}")
        if name not in done and not CARD.get(name, {}).get("img"):
            sys.exit(f"CARD 에 홈 카드 칸(q · bold · img)이 없음: {name}")
        md, body = open(src, encoding="utf-8").read(), open(out, encoding="utf-8").read()
        errs, notes = CC.check_draft(md)
        errs += CC.check_html(body)
        print(f"[검사] {name} — 문제 {len(errs)}개")
        for e in errs:
            print("  ✗", e)
        for x in notes:
            print("  ·", x)
        bad |= bool(errs)
        import share_img
        char = ((done.get(name) or CARD.get(name) or {}).get("img") or {}).get("us", "").removesuffix(".webp")
        jobs.append((name, _title(md), share_img.with_card(body, SLUGS[name].replace(" ", "-"), _title(md), "column", char=char, make=not dry)))   # 공유 썸네일
    if bad:
        sys.exit("규칙 검사에 걸려 발행하지 않음 — 초안을 고친 뒤 다시")
    if dry:
        for name, t, body in jobs:
            state = f"고쳐 씀 {done[name]['url']}" if name in done else f"새 글 · 주소 이름 `{SLUGS[name]}`"
            print(f"[dry] {name} → 제목 `{t}` · {state} · 본문 {len(body) // 1024}KB")
        return
    _env()
    import publish_blogger as PB
    import publish as NP   # nvda-report: update_post · _api
    for name, t, body in jobs:
        found = _find(NP, done.get(name))
        if found:
            url = NP.update_post(found["id"], t, body, LABELS)
            print(f"[갱신] {t} → {url}")
            done[name] = {**done[name], "url": url or found["url"], "id": found["id"]}
        else:
            url = PB.publish(t, body, labels=LABELS, slug_title=SLUGS[name])
            print(f"[새 글] {t} → {url}")
            done[name] = {"url": url, "title": t, "slug": SLUGS[name], "published": __import__("datetime").date.today().isoformat(), **CARD.get(name, {})}
        json.dump(done, open(PJ, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    import column_index
    push_home(column_index.all_published())   # 자동으로 낸 리포트 칼럼도 같이(빠지지 않게)
    # 칼럼 목록 페이지(/p/columns.html, 전체 메뉴 `Newfact 칼럼`) — 새 편이 들어간 판으로 고친다(내용이 같으면 게시기가 건너뜀)
    subprocess.run([sys.executable, os.path.join(HERE, "render_column_list.py"), "--publish"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--home" in sys.argv:
        import column_index
        sys.exit(0 if push_home(column_index.all_published()) else 1)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args, "--dry" in sys.argv)
