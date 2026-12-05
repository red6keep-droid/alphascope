"""Newfact 칼럼 발행 — 문서 저장소 초안(doc/기획/미래-일기/*-초안.md) → Blogger 글.

    .venv/bin/python experiments/future-diary/publish_column.py --dry                  # 검사 + 제목 · 주소 · 크기만
    .venv/bin/python experiments/future-diary/publish_column.py 산타-랠리-2026-초안.md   # 그 편 게시(있으면 고쳐 씀)

- 순서: 발행용 본문 그리기(mock_future_diary.py --publish, 그림 = img.newfact.app) → 규칙 검사(column_check.py, 하나라도 걸리면 멈춤)
  → 이미 나간 편이면 같은 글을 고쳐 쓰고(주소 · 게시 시각 그대로), 없으면 영문 주소(SLUGS)로 먼저 올린 뒤 한글 제목으로.
- 새 편은 파일 이름을 꼭 적어야 올린다(초안 폴더에 다른 편 원고가 있어도 같이 나가지 않게).
- 그림은 먼저 img_store.py 로 그림 서버에 올린다(새 그림이 없으면 할 일 없음).
- 발행한 편 = published.json(파일 이름 → 주소 · 글 id). 홈 칼럼 카드 · 판정 기록이 읽는다.
- 라벨 `Newfact 칼럼` 하나. AI · 수집 0. Blogger 쓰기 = 손으로 실행할 때 편당 1 ~ 2번.
"""
import json
import os
import subprocess
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "experiments", "daily-report"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "nvda-report"))

import column_check as CC  # noqa: E402

LABELS = ["Newfact 칼럼"]
SLUGS = {   # 초안 파일 이름 → 영문 주소 이름 (한 번 정하면 바꾸지 않는다 — 검색 · 공유 링크가 끊긴다)
    "산타-랠리-2026-초안.md": "santa rally 2026",
}
PJ = os.path.join(HERE, "published.json")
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
        md, body = open(src, encoding="utf-8").read(), open(out, encoding="utf-8").read()
        errs, notes = CC.check_draft(md)
        errs += CC.check_html(body)
        print(f"[검사] {name} — 문제 {len(errs)}개")
        for e in errs:
            print("  ✗", e)
        for x in notes:
            print("  ·", x)
        bad |= bool(errs)
        jobs.append((name, _title(md), body))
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
            done[name] = {"url": url, "title": t, "slug": SLUGS[name]}
        json.dump(done, open(PJ, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args, "--dry" in sys.argv)
