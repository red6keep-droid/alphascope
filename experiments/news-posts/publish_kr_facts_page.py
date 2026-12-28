"""Newfact 브리핑(한국 사실 날짜별 페이지) 발행기 — 하루 한 편, 그날 받기마다 같은 주소에 고쳐 쓴다.

본문 = 목업과 같은 코드(mock_kr_facts_page.build). 재료 = gh-pages kr-facts.json(그날 사건별 사실) · kr-news.json(방송) · news-posts.json(Newfact 글),
지난 날 비교 = 상태 저장소 kr-facts 브랜치 kr/facts 폴더(--past). AI 0.

    python experiments/news-posts/publish_kr_facts_page.py --past <kr/facts 폴더> [--facts <파일>] [--draft | --dry]
    python experiments/news-posts/publish_kr_facts_page.py --facts <파일> --home-out deploy-home/kr-facts-home.json   # 한국 홈 카드 자료

주소 = /YYYY/MM/kr-market-news-YYYY-MM-DD.html (처음 올릴 때 영문 제목으로 주소를 정하고 바로 한국어 제목으로 바꾼다).
제목 = `Newfact 브리핑 — 2026년 12월 10일 한국 증시 주요 뉴스` · 라벨 = `오늘의 Newfact`(Newfact 뉴스 글 라벨과 따로 — 뉴스 글 목록에 섞이지 않게).
Blogger 쓰기 = 그날 첫 실행 새 글 1편(POST + 제목 PUT) · 그 뒤 실행은 본문이 바뀐 때만 PUT 1회.
사건이 하나도 없는 날은 내지 않는다(빈 페이지를 만들지 않음 — 다음 실행이 다시 본다).
"""
import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "daily-report"))
sys.path.append(os.path.join(HERE, ".."))
import mock_kr_facts_page as KP  # noqa: E402

LABEL = "오늘의 Newfact"   # Blogger 라벨 = 그날 페이지를 다시 찾는 열쇠(find) · 지난 페이지도 이 라벨 — 화면 이름(Newfact 브리핑)과 따로 둔다
MARK = "data-krfacts-hash"   # 본문에 넣는 내용 지문 — 같으면 고쳐 쓰지 않는다


def title_of(day):
    y, m, d = (int(x) for x in day.split("-"))
    return f"Newfact 브리핑 — {y}년 {m}월 {d}일 한국 증시 주요 뉴스"


def slug_of(day):
    return f"kr-market-news-{day}"


def find(PB, slug):
    """라벨 글 가운데 주소 끝이 slug.html 인 글(공개 · 초안)."""
    req, base, h = PB._api()
    for status in ("live", "draft"):
        r = req.get(f"{base}/posts", params={"labels": LABEL, "maxResults": 20, "fetchBodies": "true", "fetchImages": "false",
                                               "view": "ADMIN", "status": status}, headers=h, timeout=60)
        r.raise_for_status()
        for p in r.json().get("items") or []:
            if (p.get("url") or "").endswith(f"/{slug}.html") or p.get("title") in (slug.replace("-", " "),):
                return p
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--past", help="상태 저장소 kr-facts 브랜치의 kr/facts 폴더")
    ap.add_argument("--facts", help="그날 사실 파일 (없으면 gh-pages kr-facts.json)")
    ap.add_argument("--draft", action="store_true", help="새 글을 초안으로")
    ap.add_argument("--dry", action="store_true", help="Blogger 없이 output/publish/ 에 본문만")
    ap.add_argument("--home-out", help="한국 홈 `오늘의 Newfact` 자료(kr-facts-home.json)를 여기에 쓰고 끝낸다(Blogger 없음)")
    a = ap.parse_args()

    d = KP.load(a.facts)
    if not d or not d.get("day"):
        print("[Newfact 브리핑] 사실 파일 없음 — 건너뜀")
        return
    if a.home_out:
        import mock_home_newfact_card as HC
        j = HC.home_data(d)
        os.makedirs(os.path.dirname(a.home_out) or ".", exist_ok=True)
        json.dump(j, open(a.home_out, "w", encoding="utf-8"), ensure_ascii=False)
        print(f"[Newfact 브리핑] 홈 자료 {a.home_out} · 줄 {len(j['rows'])} · {os.path.getsize(a.home_out) // 1024}KB")
        return
    body, n = KP.build(d, a.past)
    import share_img
    body = share_img.with_share(body, "briefing")   # 공유 썸네일
    day = n["day"]
    print(f"[Newfact 브리핑] {day} · 줄 {n['rows']} (사건 {n['events']} · 방송 {n['media']} · 글 {n['posts']})")
    if not n["events"]:
        print("[Newfact 브리핑] 사건 0 — 내지 않음")
        return
    h = hashlib.sha1(body.encode("utf-8")).hexdigest()[:12]
    html = f'<span {MARK}="{h}" hidden></span>' + body
    title, slug = title_of(day), slug_of(day)

    if a.dry:
        out = os.path.join(HERE, "output", "publish", f"{slug}.html")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "w", encoding="utf-8").write(html)
        print("[Newfact 브리핑] dry —", out)
        return

    import publish_blogger as PB
    old = find(PB, slug)
    if old:
        m = re.search(MARK + r'="([0-9a-f]+)"', old.get("content") or "")
        if m and m.group(1) == h and old.get("title") == title:
            print("[Newfact 브리핑] 바뀐 것 없음 —", old.get("url"))
            return
        url = PB.update_post(old["id"], title, html, old.get("labels") or [LABEL])
        print("[Newfact 브리핑] 고쳐 씀 —", url)
        return
    if a.draft:
        req, base, hd = PB._api()
        r = PB._write("post", f"{base}/posts/", params={"isDraft": "true"}, headers=hd,
                      json={"kind": "blogger#post", "title": slug.replace("-", " "), "content": html, "labels": [LABEL]}, timeout=60)
        r.raise_for_status()
        print("[Newfact 브리핑] 초안 —", r.json().get("id"))
        return
    url = PB.publish(title, html, labels=[LABEL], slug_title=slug.replace("-", " "))
    print("[Newfact 브리핑] 새 글 —", url)


if __name__ == "__main__":
    main()
