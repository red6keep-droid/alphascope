"""주식 원인 분석 카드(가칭) 목업 셋 — 발행 중인 페이지에 카드 한 칸을 끼운다: 미국 증시 리포트 · 엔비디아 · 반도체 ETF(SMH).

    python experiments/cause-records/mock_cause_card.py            # → output/mock_cause_us.html · _nvda.html · _smh.html
재료 = 손으로 고른 사실(mock_cause_card.json) — 그날 미국 장 마감 전에 알려진 것만, 시간순. 순위 · 크기 · 원인 한 줄은 적지 않는다.
팝업 · 타임라인 모양 = 증시 전망(issue_store/hypo_pages)의 부품 그대로. 등락 = 야후 일봉. 결과 파일은 커밋하지 않는다(발행 페이지 사본).
"""
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [EXP, os.path.join(EXP, "issue_store")]
import design_kit as dk  # noqa: E402
import hypo_pages as H  # noqa: E402

NAME = "주식 원인 분석"
SIDES = (("up", "상승 재료"), ("down", "하락 재료"))
LH = int(dk.LH_CARD.rstrip("px"))


def side_groups(rows, first_top=False):
    """상승 재료 · 하락 재료 두 묶음 — 증시 전망 팝업과 같은 소제목 · 줄 · 점선."""
    out = ""
    for k, name in SIDES:
        rs = sorted((r for r in rows if r[0] == k), key=lambda r: r[1])
        out += H.pop_group_head(name, k, first=not out)
        out += "".join(H.art_gap(H._pop_li(t, when.replace("-", ".")), i) for i, (_, when, t) in enumerate(rs)) if rs else (
            f'<span style="display:block;margin:{dk.POP_ITEM_GAP}px 0;font-size:{dk.NAME};line-height:{dk.LH_CARD};color:{dk.SUB};">찾은 재료 없음</span>')
    return out


def chg(v):
    return f'<span style="color:{dk.UP if v > 0 else dk.DOWN};font-weight:400;white-space:nowrap;">{dk.tri_span(v > 0, 16)}{abs(v):.2f}%</span>'


def day_row(key, d, last):
    """지난 날 한 줄 — 날짜 · 등락 + 방향마다 가장 늦게 나온 재료 한 줄. 누르면 그날 재료 팝업."""
    pid = dk.news_pop_id("cause", f'{key}-{d["day"]}')
    lines = ""
    for k, name in SIDES:
        rs = sorted((r for r in d["rows"] if r[0] == k), key=lambda r: r[1])
        if rs:
            lines += f'<span style="display:flex;align-items:center;min-width:0;margin-top:4px;">{H._side_pill(name[:2], k)}{H._one_line(dk.esc(rs[-1][2]), grow=False, color=H.TL_WHY_INK)}</span>'
    chev = f'<span aria-hidden="true" style="flex:none;display:inline-flex;transform:rotate(-90deg);color:#333;">{H.CHEV14}</span>'
    body = (f'<div data-news-pop-body="{dk.esc(pid)}" data-news-pop-title="{dk.esc(d["label"])} {NAME}" hidden>{side_groups(d["rows"])}</div>')
    html = (f'<div data-news-pop="{dk.esc(pid)}" role="button" tabindex="0" style="display:flex;align-items:center;gap:4px;cursor:pointer;padding:0 0 {0 if last else 25}px;">'
            f'<span style="flex:1 1 auto;min-width:0;"><span style="display:flex;gap:8px;font-size:{dk.NAME};line-height:{dk.LH_CARD};color:#111;">{dk.esc(d["label"])} {chg(d["ret"])}</span>{lines}</span>{chev}{body}</div>')
    dot = f'<span style="display:block;width:{H.TL_DOT}px;height:{H.TL_DOT}px;box-sizing:border-box;border:2px solid {H.TL_LINE};border-radius:50%;background:#fff;"></span>'
    return dot, html


def card(key, c):
    days = c["days"]
    t, past = days[0], days[1:]
    rows = [day_row(key, d, i == len(past) - 1) for i, d in enumerate(past)]
    tl = "".join(H._tl_row(dot, LH, 0, h, i == 0, i == len(rows) - 1) for i, (dot, h) in enumerate(rows))
    btn = dk.emph_more_style("neutral") if hasattr(dk, "emph_more_style") else dk.FOLD_BTN
    fold = (f'<details class="cause-tl" style="margin:20px 0 0;"><summary style="list-style:none;cursor:pointer;{btn}">지난 {len(past)}거래일 타임라인</summary>'
            f'<div style="padding:20px 0 0;">{tl}</div></details>')
    head = (f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:18px;line-height:28px;color:#111;">'
            f'<span style="font-weight:700;">{dk.esc(c["name"])} {chg(t["ret"])}</span><span style="font-size:14px;color:{dk.SUB};white-space:nowrap;">{dk.esc(t["label"])} 마감</span></div>')
    return (dk.h2(NAME, tab="오늘") + '<style>.cause-tl>summary::-webkit-details-marker{display:none;}</style>'
            f'<div data-cause-card="1" style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:18px 14px;margin:0 0 24px;">{head}{side_groups(t["rows"])}{fold}</div>')


def put(page, before, html):
    """발행 페이지에서 `before` 제목 구획 앞에 카드를 끼운다."""
    for m in re.finditer(r"<h2\b[^>]*>(.*?)</h2>", page, re.S):
        if re.sub(r"<[^>]+>", "", m[1]).strip() == before:
            return page[:m.start()] + html + page[m.start():]
    sys.exit(f"구획 `{before}` 를 못 찾음 — 페이지 꼴이 바뀜")


def main():
    data = json.load(open(os.path.join(HERE, "mock_cause_card.json"), encoding="utf-8"))
    os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
    for key, c in data.items():
        req = urllib.request.Request(c["url"], headers={"User-Agent": "Mozilla/5.0"})
        page = urllib.request.urlopen(req, timeout=40).read().decode("utf-8")
        page = put(page, c["before"], card(key, c))
        page = re.sub(r"AIza[0-9A-Za-z_\-]{35}", "__NF_FIREBASE_KEY__", page)   # 목업 서버가 보낼 때 다시 끼운다(dk.write_mock 과 같음)
        page = re.sub(r"<title>.*?</title>", f'<title>{NAME} · {dk.esc(c["title"])} — 목업</title>', page, count=1, flags=re.S)
        path = os.path.join(HERE, "output", f"mock_cause_{key}.html")
        open(path, "w", encoding="utf-8").write(page)
        print(path, len(page) // 1024, "KB")


if __name__ == "__main__":
    main()
