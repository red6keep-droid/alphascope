"""고정 그림 저장소 — Cloudflare Pages 프로젝트 `newfact-img` (주소 https://img.newfact.app, 예비 https://newfact-img.pages.dev).

    python experiments/img_store.py          # 모아서 올리기
    python experiments/img_store.py --dry    # 모으기만 하고 개수 · 크기만 보기

- 무엇: 오래 쓰는 그림(강좌 · 캐릭터 · 소품 아이콘 · 배너). 날짜가 붙은 리포트 그림은 여기가 아니라 gh-pages(30일 정리, image_prune.py).

- 원본은 공개 저장소의 각 폴더 그대로. 이 스크립트가 SOURCES 를 한 폴더로 모아 통째로 올린다.
  **Pages 배포는 전체 교체**라 SOURCES 에 없는 파일은 올리는 순간 사라진다 → 새 그림 묶음은 SOURCES 에 줄을 더할 것.
- 다른 프로젝트(alpha-scope = 종목 주가 조각)와 섞지 않는다 — 같은 프로젝트에 따로 올리면 서로 지운다.
- 로그인: 로컬 = wrangler OAuth(red6keep, 배포 전 whoami), GitHub 실행 = Secret CF_PAGES_API_TOKEN 을 CLOUDFLARE_API_TOKEN 으로.
- 무료 한도: 계정 전체 한 달 배포 500회 · 배포당 파일 2만 · 파일당 25MB · 정적 파일 요청 · 전송량 무제한.
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = "newfact-img"
BASE_URL = "https://img.newfact.app/"
ACCOUNT_ID = "a8718df7edc5f8f6ce88e75b6545e5cb"   # red6keep (블로그 계정)

# (올릴 폴더, 원본 글롭 목록) — 올린 주소 = BASE_URL + 폴더 + "/" + 파일 이름
SOURCES = [
    ("study", ["course/chars/*.webp", "course/icons/*.webp", "course/banner/*.webp", "course/banner/share_*.jpg"]),
    ("chart", ["chart-talk/chars/*.webp"]),
    ("board/stickers", ["comments/output/stickers/c_*.webp"]),   # 댓글 스티커(목업 사본 = 스티커 목록 그대로, 2026-11-29)
    ("about", ["site-pages/output/about/*.webp"]),   # 소개 페이지 삽화 · 캐릭터 · 아이콘(render_site_pages.ABOUT_IMG)
    ("board/avatars", ["comments/output/avatars/*.webp"]),
    ("board/personas", ["comments/output/personas/*.webp"]),   # 가상 투자자 자기소개 페이지 장면 그림(comments/publish_investors_page.py)
    ("board/methods", ["comments/output/methods/*.webp"]),   # 시장의 투자법들 페이지 그림(comments/publish_methods_page.py)
    ("board/share", ["comments/output/share/share_*.jpg", "share-cards/output/cards/share_*.jpg"]),   # 공유 썸네일(1200×600) — share-cards/share_cards.py
    ("diary", ["war-map/web/*.webp", "war-map/output/img/float_*_b.gif", "war-map/output/img/banner_jjeon.webp", "war-map/output/img/idle_*.webp"]),   # 만화로 보는 증시시황(전장 일지): 바탕 그림(cells/bases.json valid, 폭 1000 webp — diary_public.py web) · 떠 있는 원 루프 · 머리 배너 · 한마디 얼굴 원(가끔 행동하는 루프 + 멈춘 그림, mock_diary_motion.build_idle)        # 댓글 프로필 그림 60종(a · p · f · g · j × 01~12)   # 종목 페이지 `차트 읽기` 캐릭터 컷 9장(chars/unused 는 올리지 않음) — chart_talk.IMG_BASE
    ("my", ["my-stocks/output/img/my_hero_farm.webp", "my-stocks/output/img/my_good_*.webp", "my-stocks/output/img/my_empty_*.webp",
            "mock-invest/output/img/p_report.webp", "mock-invest/output/img/scale.webp", "mock-invest/output/img/mi_empty_news.webp",
            *(f"mock-invest/output/img/{n}.webp" for n in ("mi_start_full", "mi_up_phone", "mi_duo_crate_anim", "mi_how_1", "mi_how_2", "mi_how_3", "mi_new_shop", "p_flag", "mi_empty_trade", "mi_empty_profit", "mi_empty_report", "mi_empty_flow")),
            "my-stocks/output/img/my_fc_hero_3.webp", "my-stocks/output/img/my_fc_get_[124].webp", *(f"mock-invest/output/img/{n}.webp" for n in ("p_compass", "memo", "question")),   # 전망 시나리오 내 기록의 처음 화면(my-forecast/publish_forecast_page.py)   # 모의투자 시작 화면(my-stocks/publish_invest_page.py)
            "my-stocks/output/say/c_*_say_*.webp"]),   # MY 페이지(my-stocks/publish_my_page.py) · 말풍선 캐릭터는 투자 분석
    ("fc", [f"my-forecast/output/grade/{n}" for n in (*(f"cast_{i}.webp" for i in range(1, 9)), "cast_1_face.png", "g1.png", "g2.png", "g3.png", "g4.png", "g5_base.png", "g5_fx.png", "g6.png", "g7.png", "g8_base.png", "g8_fx.png",
                                                      "hero_label.webp", "mid_question.webp", "down_thumb.webp", "up_walk.webp")]),   # 내가 생각한 전망 시나리오의 라벨 그림(my-forecast/publish_forecast_page.py 가 쓰는 것만)
]
HEADERS = "/*\n  Cache-Control: public, max-age=604800\n"   # 댓글 코드(board.js · css)는 여기 말고 board.newfact.app/ui/ — 도메인 브라우저 캐시 4시간이 짧은 값을 덮어씀(11-29 실측)   # 일주일 — 같은 이름으로 그림을 바꿔도 길어야 일주일 뒤 반영


def build(out):
    n, size = 0, 0
    for folder, pats in SOURCES:
        dst = os.path.join(out, folder)
        os.makedirs(dst, exist_ok=True)
        for pat in pats:
            for f in sorted(glob.glob(os.path.join(HERE, pat))):
                name = os.path.basename(f)
                if os.path.exists(os.path.join(dst, name)):
                    raise SystemExit(f"[그림 저장소] 이름 겹침: {folder}/{name}")
                shutil.copy2(f, os.path.join(dst, name))
                n += 1
                size += os.path.getsize(f)
                if os.path.getsize(f) > 25 * 1024 * 1024:
                    raise SystemExit(f"[그림 저장소] 25MB 넘음: {f}")
    if n > 20000:
        raise SystemExit(f"[그림 저장소] 파일 {n}개 — 배포당 2만 개 한도. R2 로 옮길 때")
    with open(os.path.join(out, "_headers"), "w", encoding="utf-8") as fh:
        fh.write(HEADERS)
    return n, size


def main():
    dry = "--dry" in sys.argv
    with tempfile.TemporaryDirectory() as out:
        n, size = build(out)
        print(f"[그림 저장소] {n}개 · {size / 1048576:.1f}MB")
        if dry:
            return
        env = dict(os.environ, CLOUDFLARE_ACCOUNT_ID=ACCOUNT_ID)
        if env.get("CF_PAGES_API_TOKEN") and not env.get("CLOUDFLARE_API_TOKEN"):
            env["CLOUDFLARE_API_TOKEN"] = env["CF_PAGES_API_TOKEN"]
        # Windows 는 npx.cmd 라 이름만으로는 못 찾는다 → 경로를 찾아 넣는다
        cmd = [shutil.which("npx") or "npx", "--yes", "wrangler", "pages", "deploy", out, "--project-name", PROJECT, "--branch", "main", "--commit-dirty=true"]
        r = subprocess.run(cmd, env=env, cwd=HERE)
        if r.returncode:
            raise SystemExit(f"[그림 저장소] 배포 실패 {r.returncode}")
        print(f"[그림 저장소] 올림 → {BASE_URL}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
