"""목업 — 검색 고침 확인(개선 6-50 ~ 6-54 · 검색 날짜, 비공개 기획/사이트-개선-방안.md 6-15).

블로그 테마(main index.html, 검색 창 고친 판)를 그대로 쓰고, 아직 블로그에 안 올라간 새 목록 · 색인을 페이지에 넣어 둔다:
  미리보기 목록 = build_names.build(ETF 37 · 고정 페이지 · 강좌 포함) / 즉답 색인 = 블로그 us.json · kr.json + 한국 `왜` · 소식(kr-facts · 증권사 목표가).
예시 검색어 줄을 누르면 같은 페이지가 그 질문으로 검색 창을 연다(?ask=). → output/mock_search_check.html. 읽기만 · AI 0.
    python experiments/site-search/mock_search_check.py --broker <kr-state broker_tg.json>
"""
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [EXP, HERE, os.path.join(EXP, "broker-research")]
import design_kit as dk  # noqa: E402
import build_names as BN  # noqa: E402
import build_search_index as BSI  # noqa: E402

GH = "https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/search/"
EXAMPLES = [   # (검색어, 무엇을 보나)
    ("SPY 주가", "ETF 를 찾아 ETF 페이지로 (6-50)"), ("코덱스200", "한국 ETF 별명 (6-50)"),
    ("관세", "Hot Issue 고정 페이지 (6-52)"), ("분할 매수", "주식 공부 강좌 글 (6-52 · 6-48)"), ("증시 전망", "고정 페이지 · 미리보기 회색 원 아이콘 (6-52)"),
    ("코스피", "지수 즉답 카드 · 한국 시간 날짜 (6-51)"), ("나스닥 환율", "질문에 나온 것만 (6-51)"), ("증시", "이름 없이 물으면 주요 다섯 (6-51)"),
    ("엔비디아 왜 떨어졌어", "미국 종목 날짜 = 다음 날 새벽 (검색 날짜)"), ("카카오 왜 올랐어", "한국 종목 `왜` 재료 (6-53)"),
    ("삼성전자", "함께 보는 페이지 `한국 종목 모아보기` (6-54)"), ("파월", "못 찾았을 때 안내 문장 (6-54)"),
]


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--broker", default="")
    a = ap.parse_args()
    ref = BN._load(os.path.join(EXP, "ref", "quick_ref.json"), {})
    logos = (BN._load(os.path.join(EXP, "ref", "ticker_logos.json"), {}) or {}).get("logos") or {}
    names = {"built": "목업", "stocks": BN.build(ref, {}, {}, logos)}
    us, kr = get(GH + "us.json"), get(GH + "kr.json")
    tg = json.load(open(a.broker, encoding="utf-8")) if a.broker and os.path.exists(a.broker) else {}
    import collect_tg as TG
    for s in kr["stocks"]:   # 한국 `왜` · 소식 — build_search_index.kr_why 와 같은 함수 (일봉 대신 마지막 날만 → 평소 움직임 칸 없음)
        code = s["s"].split(".")[0]
        broker = TG.for_code(code, (s.get("p") or {}).get("c"), days=BSI.WHY_DAYS, data=tg) if tg else []
        s["why"], s["news"] = BSI.kr_why(code, [{"day": s["p"]["d"], "close": s["p"]["c"]}], broker)
    idx = {"built": max(us.get("built", ""), kr.get("built", "")), "stocks": us["stocks"] + kr["stocks"]}
    rows = "".join(f'<a href="?ask={urllib.parse.quote(q)}" data-row-link="1" style="display:flex;justify-content:space-between;gap:12px;padding:12px 6px;border-bottom:1px solid #E2E8F0;'
                   f'color:#111;text-decoration:none;font-size:16px;line-height:24px;"><b>{dk.esc(q)}</b><span style="color:#6B7280;font-size:14px;text-align:right;">{dk.esc(w)}</span></a>'
                   for q, w in EXAMPLES)
    body = ('<div style="margin:0 0 16px;padding:14px 16px;border:2px solid #7C3AED;border-radius:10px;font-size:15px;line-height:23px;">'
            '<b style="color:#7C3AED;">목업에서만 — 검색 고침 확인</b><br>줄을 누르면 그 검색어로 검색 창이 열립니다. 헤더 돋보기로 직접 쳐 봐도 됩니다. '
            '블로그에 아직 안 올라간 새 목록(ETF · 페이지 · 강좌) · 한국 `왜` 재료를 이 페이지에 넣어 두었습니다.</div>'
            + rows
            + f"<script>window.AS_SEARCH_NAMES={json.dumps(names, ensure_ascii=False)};window.AS_SEARCH_INDEX={json.dumps(idx, ensure_ascii=False)};window.AS_SEARCH_OPTS={{chat:false}};</script>"
            # 목업 틀(write_mock)은 테마 첫 스크립트만 가져와 검색이 없다 → 테마에 그대로 들어가는 search.css · search.js 를 붙인다
            + "<style>" + open(os.path.join(HERE, "search.css"), encoding="utf-8").read() + "</style>"
            + "<script>" + open(os.path.join(HERE, "search.js"), encoding="utf-8").read() + "</script>")
    out = os.path.join(HERE, "output", "mock_search_check.html")
    print(dk.write_mock(body, out, "검색 고침 확인"), f"· 목록 {len(names['stocks'])} · 색인 {len(idx['stocks'])}")


if __name__ == "__main__":
    main()
