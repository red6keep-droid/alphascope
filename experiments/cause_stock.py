"""종목 페이지의 `왜 이런 움직임일까?` 카드 — 쌓인 기록에서 그 종목의 그날 상승팩트 · 하락팩트를 모아 첫 질문 카드 앞에 끼운다. AI 0 · 새 수집 0 · 가격으로 고르지 않는다.

    python experiments/cause_stock.py --market us --out deploy-home   # 미국 종목 실행(nvda-report.yml)의 종목 페이지 게시 바로 앞
    --renew-report = 이미 게시된 미국 증시 리포트의 카드도 다시 만든다(cause_market.renew_report) — 리포트가 밤사이 뉴스 분류보다 먼저 나가서
    한국 종목은 증시 리포트 카드 단계(cause_market.main)가 같은 기록으로 put_pages 를 부른다 — 기록을 두 번 받지 않는다

켜는 곳 = 저장소 변수 CAUSE_MARKET=true(증시 리포트 카드와 같음). 카드를 싣는 종목 = STOCKS. 재료가 없는 날 · 오류 = 그 종목만 카드 없이 그대로.
재료(실적 · 계약 · 투자 · 주주환원 · 소송 · 규제 · 업황 · 경쟁 · 목표가 · 수급)만 상승 · 하락으로 세고, 신제품 · 제휴 · 행사 · 발언 · 매수 조언은 `회사 소식`, 업종 · 시장 줄은 `업종 · 시장 팩트` 버튼의 팝업에.
지난 거래일은 날마다 파일 하나로 gh-pages `cause/{야후 기호}/{날짜}.json`(증시 리포트와 같은 꼴, 여는 곳 = cause-records/cause_card.js).
"""
import argparse
import json
import os
import sys
import tempfile

import cause_market as M
import cause_pick as PK

LG, CD, H, dk = M.LG, M.CD, M.H, M.dk
STOCKS = {   # 시장 → [(야후 기호, 이름, 영문 이름, 본문 파일)]
    "us": [("NVDA", "엔비디아", "Nvidia", "stock-radar/output/NVDA.html"), ("TSLA", "테슬라", "Tesla", "stock-radar/output/TSLA.html")],
    "kr": [("005930.KS", "삼성전자", "", "kr-stocks/output/005930.html"), ("000660.KS", "SK하이닉스", "", "kr-stocks/output/000660.html"), ("005380.KS", "현대차", "", "kr-stocks/output/005380.html")],
}
SNAPSHOT = {"us": "stock-radar/data/snapshot.json", "kr": "kr-stocks/data/snapshot.json"}   # 페이지를 만든 일봉 — 마지막 봉의 날 = 카드의 거래일
OWN_RECORDS = ("nvda-state", ("experiments/nvda-report/output/state",))   # 미국 종목 실행이 방금 쓴 기록
INSIDER = "임원ㆍ주요주주특정증권등소유상황보고서"


def side_pop(key, d, k, title, rs):
    """카드 아래 버튼 하나 — `{title} n건 보기`, 누르면 상승 · 하락 탭 팝업."""
    pid = dk.news_pop_id("cause", f'{key}-{d["day"]}-{k}')
    n = {s: sum(r[0] == s for r in rs) for s in ("up", "down")}
    lis = {s: "".join(H.art_gap(M.item(r[1], r[2], r[3]), i) for i, r in enumerate(PK.by_label([r for r in rs if r[0] == s]))) or M.none_row() for s in n}
    body = (f'<div data-news-pop-body="{dk.esc(pid)}" data-news-pop-title="{dk.esc(title)}" data-pop-date="{dk.esc(d["label"])}" hidden>'
            f'{M.side_tabs(lis["up"], lis["down"], n["up"], n["down"])}</div>')
    chev = f'<span aria-hidden="true" style="flex:none;display:inline-flex;transform:rotate(-90deg);">{H.CHEV14}</span>'
    return (f'<div data-news-pop="{dk.esc(pid)}" role="button" tabindex="0" style="cursor:pointer;padding-top:{CD.MORE_GAP_TOP}px;">'
            f'<span style="{dk.emph_more_style("neutral")}"><span>{dk.esc(title)} {len(rs)}건 보기</span>{chev}</span>{body}</div>')


def cause_of_stock(key, days):
    """날 목록(record_days, 최신 먼저) → (카드 html, {날짜: 지난 거래일 파일 글}). 그날 재료가 없으면 (None, {})."""
    for r in (r for d in days for r in d["rows"] if r[0] in ("up", "down") and r[2].startswith(INSIDER)):
        r[2] = "임원 · 주요 주주의 보유 주식 " + ("증가" if r[0] == "up" else "감소")
    parts = [PK.part_rows(key, d) for d in days]
    if not parts or not parts[0][0]:
        return None, {}
    ds = [{**d, "rows": c + [r for r in d["rows"] if r[3].get("val")]} for d, (c, _, _) in zip(days, parts)]
    files = {d["day"]: M.day_file(key, d) for d in ds}
    ans, theme, col = M.card_answer(ds[0])
    line, why = CD.line_col(theme), M.explain_bodies(key, ds[:1])   # 줄을 그리기 앞에 — 팝업 번호를 줄에 단다
    body = M.factor_fold(key, ds[0], line, theme)
    for k, title, rs in (("news", "회사 소식", parts[0][1]), ("wide", "업종 · 시장 팩트", parts[0][2])):
        if rs:
            body += side_pop(key, days[0], k, title, rs)
    if ds[1:]:
        body = f'<span data-qmore-end="1" style="display:block;">{body}{M.past_fold(key, ds[1:], line, theme, f"{key}/", M.file_ver(files))}</span>'
    return CD.end_fix(CD.question_card(M.NAME, ans, theme, col, [(body, "html")])).replace('<div style="', '<div data-cause-card="1" style="', 1) + why, files


def put_page(market, sym, name, en, path, closes, out):
    """종목 한 장의 본문에 카드를 끼우고 지난 거래일 파일을 out 아래에 쓴다. closes = 페이지를 만든 일봉의 {날짜: 종가} — 마지막 날이 카드의 거래일."""
    day = max(closes)
    body = open(path, encoding="utf-8", newline="").read()
    if "data-cause-card" in body or M.GRID not in body:
        print(f"::warning::[cause_stock] {sym} 카드 자리를 못 찾았거나 이미 있음 — 그대로 둠")
        return
    days = M.record_days(sym, sym, M.MC.add_sessions(market, day, -M.PAST_N), day, name, en, closes=closes)
    if not days or days[0]["day"] != day:
        print(f"::warning::[cause_stock] {sym} {day} 거래일이 안 맞음 — 카드 없이")
        return
    card, files = cause_of_stock(sym, days)
    if not card:
        print(f"[cause_stock] {sym} {day} 재료 없음 — 카드 없이")
        return
    M.write_files(out, sym, files)
    M.write_body(path, body.replace(M.GRID, M.GRID + card, 1))
    print(f"[cause_stock] {sym} {day} · 카드 {len(card.encode()) / 1e3:.0f}KB · 본문 {len(body.encode()) / 1e3:.0f}KB · 지난 날 파일 {len(files)}개 {sum(len(t.encode()) for t in files.values()) / 1e3:.0f}KB")


def put_pages(market, out):
    """그 시장의 STOCKS 를 차례로 — 하나가 실패해도 그 종목만 카드 없이. 기록은 이미 받아 둔 state_git.ROOT 에서 읽는다."""
    bars = json.load(open(os.path.join(M.EXP, SNAPSHOT[market]), encoding="utf-8"))["bars"]
    for sym, name, en, path in STOCKS[market]:
        try:
            put_page(market, sym, name, en, os.path.join(M.EXP, path), {str(b["day"])[:10]: b["close"] for b in bars[sym][-40:] if b.get("close")}, out)
        except Exception as e:  # noqa: BLE001 — 카드 하나 때문에 종목 페이지가 빠지지 않게
            print(f"::warning::[cause_stock] {sym} 카드 실패 — 카드 없이: {e!r}"[:300])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--market", choices=list(STOCKS), required=True)
    ap.add_argument("--out", required=True, help="gh-pages 에 올릴 폴더 — 그 아래 cause/{야후 기호}/{날짜}.json")
    ap.add_argument("--renew-report", action="store_true", help="게시된 미국 증시 리포트의 카드도 지금 기록으로 바꿔 끼운다(하루 첫 실행만)")
    a = ap.parse_args()
    if os.environ.get("CAUSE_MARKET") != "true":
        print("[cause_stock] 꺼짐 — 저장소 변수 CAUSE_MARKET=true 로 켠다")
        return
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        M.fetch_records(tmp)
        M.overlay(tmp, *OWN_RECORDS)
        M.state_git.ROOT = tmp   # 이 뒤의 기록 읽기는 모두 임시 저장소에서
        put_pages(a.market, a.out)
        if a.renew_report:
            try:
                bars = json.load(open(os.path.join(M.EXP, SNAPSHOT["us"]), encoding="utf-8"))["bars"]
                M.renew_report(max(str(b["day"])[:10] for b in bars["NVDA"] if b.get("close")), a.out)
            except Exception as e:  # noqa: BLE001 — 리포트는 이미 나가 있다. 못 바꾸면 처음 카드 그대로
                print(f"::warning::[cause_market] 리포트 카드 다시 만들기 실패 — 처음 카드 그대로: {e!r}"[:300])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
