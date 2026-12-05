"""홈 카드 머리 날짜 — 한 화면 한 날짜 규칙 확인 목업.
    python experiments/home-split/mock_card_dates.py   # output/mock_card_dates.html

테마(index.html)의 날짜 코드(CARD_DATES · paintDates · cardDate · cardGen · cardClose)를 그대로 떼어 와
상황별 카드 자료 시각을 넣고 돌린다 — 화면에 보이는 날짜 = 블로그에서 나올 날짜. 옆 칸 = 지금 규칙(카드마다 따로).
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments"))
import design_kit as dk  # noqa: E402

CARDS = [("report-card", "미국 증시"), ("kr-report-card", "한국 증시"), ("issue-card", "Hot Issue"),
         ("hypo-card", "증시 전망"), ("radar-card", "주요 인물 발언"), ("notable-card", "주목할 종목")]

# 상황 = (제목, 설명, 홈, 카드 자료 [(id, 함수, 인자…)]) — 자료 시각은 실제 실행 시각 관례대로
SCENES = [
    ("토요일 11시 (지금)", "한국 장은 금요일 오후에 끝남 · 미국은 금요일 뉴욕 마감 = 토요일 아침", [
        ("kr", [("report-card", "cardDate", "2026-12-05", "아침", "us"), ("kr-report-card", "cardDate", "2026-12-04", "오후", "kr"),
                ("issue-card", "cardGen", "2026-12-05T01:49:00Z"), ("hypo-card", "cardGen", "2026-12-05T01:45:00Z"),
                ("radar-card", "cardDate", "2026-12-05", "아침", ""), ("notable-card", "cardClose", "2026-12-04", "kr")]),
        ("us", [("report-card", "cardDate", "2026-12-05", "아침", "us"), ("kr-report-card", "cardDate", "2026-12-04", "오후", "kr"),
                ("issue-card", "cardGen", "2026-12-05T01:49:00Z"), ("hypo-card", "cardGen", "2026-12-05T01:45:00Z"),
                ("radar-card", "cardDate", "2026-12-05", "아침", ""), ("notable-card", "cardClose", "2026-12-04", "us")])]),
    ("일요일 01시", "아침 실행 전 — 카드 자료가 모두 토요일 것", [
        ("kr", [("report-card", "cardDate", "2026-12-05", "아침", "us"), ("kr-report-card", "cardDate", "2026-12-04", "오후", "kr"),
                ("issue-card", "cardGen", "2026-12-05T01:49:00Z"), ("hypo-card", "cardGen", "2026-12-05T01:45:00Z"),
                ("radar-card", "cardDate", "2026-12-05", "아침", ""), ("notable-card", "cardClose", "2026-12-04", "kr")])]),
    ("월요일 10시", "미국은 주말이라 밤사이 장 없음 · 한국은 장 열린 날, 새 종가는 오후", [
        ("kr", [("report-card", "cardDate", "2026-12-05", "아침", "us"), ("kr-report-card", "cardDate", "2026-12-04", "오후", "kr"),
                ("issue-card", "cardGen", "2026-12-06T22:50:00Z"), ("hypo-card", "cardGen", "2026-12-06T22:45:00Z"),
                ("radar-card", "cardDate", "2026-12-07", "아침", ""), ("notable-card", "cardClose", "2026-12-04", "kr")]),
        ("us", [("report-card", "cardDate", "2026-12-05", "아침", "us"), ("kr-report-card", "cardDate", "2026-12-04", "오후", "kr"),
                ("issue-card", "cardGen", "2026-12-06T22:50:00Z"), ("hypo-card", "cardGen", "2026-12-06T22:45:00Z"),
                ("radar-card", "cardDate", "2026-12-07", "아침", ""), ("notable-card", "cardClose", "2026-12-04", "us")])]),
    ("화요일 10시", "평일 오전 — 미국 월요일 종가는 아침에, 한국 새 종가는 아직", [
        ("kr", [("report-card", "cardDate", "2026-12-08", "아침", "us"), ("kr-report-card", "cardDate", "2026-12-07", "오후", "kr"),
                ("issue-card", "cardGen", "2026-12-07T22:50:00Z"), ("hypo-card", "cardGen", "2026-12-07T22:45:00Z"),
                ("radar-card", "cardDate", "2026-12-08", "아침", ""), ("notable-card", "cardClose", "2026-12-07", "kr")])]),
    ("화요일 16시 30분", "한국 장 마감 뒤 리포트 · 주목할 종목 · 한국 전망 갱신", [
        ("kr", [("report-card", "cardDate", "2026-12-08", "아침", "us"), ("kr-report-card", "cardDate", "2026-12-08", "오후", "kr"),
                ("issue-card", "cardGen", "2026-12-07T22:50:00Z"), ("hypo-card", "cardGen", "2026-12-08T07:09:00Z"),
                ("radar-card", "cardDate", "2026-12-08", "아침", ""), ("notable-card", "cardClose", "2026-12-08", "kr")])]),
    ("성탄절(금) 10시", "한국 · 미국 모두 휴장 — 미국 목요일(단축 장) 종가는 아침에", [
        ("kr", [("report-card", "cardDate", "2026-12-25", "아침", "us"), ("kr-report-card", "cardDate", "2026-12-24", "오후", "kr"),
                ("issue-card", "cardGen", "2026-12-24T22:50:00Z"), ("hypo-card", "cardGen", "2026-12-24T22:45:00Z"),
                ("radar-card", "cardDate", "2026-12-25", "아침", ""), ("notable-card", "cardClose", "2026-12-24", "kr")])]),
]


def theme_date_js():
    s = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    a = s.index("var KR_HOL")
    b = s.index("\n", s.index("function cardClose(", a))
    day_ko = re.search(r"function dayKo\(day, part\)[^\n]*", s).group(0)
    return day_ko + "\n" + s[a:b]


def main():
    sec = []
    for title, note, homes in SCENES:
        blocks = []
        for mkt, calls in homes:
            rows = "".join(
                f'<div style="display:flex;align-items:center;gap:8px;padding:10px {dk.ALIGN_PX}px;border-top:1px solid #E2E8F0;">'
                f'<span style="flex:1 1 auto;font-size:16px;line-height:24px;color:#111;">{name}</span>'
                f'<span data-old="{cid}" style="width:96px;text-align:right;font-size:13px;line-height:19px;color:#9CA3AF;"></span>'
                f'<span data-new="{cid}" style="width:96px;text-align:right;font-size:13px;line-height:19px;color:#111;font-weight:700;"></span></div>'
                for cid, name in CARDS)
            head = (f'<div style="display:flex;gap:8px;padding:0 {dk.ALIGN_PX}px 6px;font-size:13px;line-height:19px;color:#6B7280;">'
                    f'<span style="flex:1 1 auto;">{"한국 홈" if mkt == "kr" else "미국 홈"}</span>'
                    f'<span style="width:96px;text-align:right;">지금</span><span style="width:96px;text-align:right;">바뀐 뒤</span></div>')
            blocks.append(f'<div class="cd-scene" data-calls=\'{json.dumps(calls, ensure_ascii=False)}\' style="margin:0 0 20px;">{head}{rows}</div>')
        sec.append(dk.section(title, f'<p style="margin:0 0 12px;padding:0 {dk.ALIGN_PX}px;font-size:14px;line-height:22px;color:#6B7280;">{note}</p>' + "".join(blocks)))
    js = theme_date_js()
    script = """<script>
(function () {
  %s
  function oldText(c) {   /* 지금 규칙 = 카드마다 제 자료 날짜 */
    if (c[1] === 'cardGen') { var t = Date.parse(c[2]), k = new Date(t + 9 * 3600000); return dayKo(k.toISOString().slice(0, 10), k.getUTCHours() < 12 ? '아침' : '오후'); }
    if (c[1] === 'cardClose') { if (c[3] !== 'us') return dayKo(c[2], '오후'); var d = new Date(c[2] + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + 1); return dayKo(d.toISOString().slice(0, 10), '아침'); }
    return dayKo(c[2], c[3]);
  }
  [].forEach.call(document.querySelectorAll('.cd-scene'), function (box) {
    var calls = JSON.parse(box.getAttribute('data-calls'));
    CARD_DATES = {};
    setDate = function (id, t) { var e = box.querySelector('[data-new="' + id + '"]'); if (e) e.textContent = t || '(비움)'; };
    calls.forEach(function (c) {
      box.querySelector('[data-old="' + c[0] + '"]').textContent = oldText(c);
      if (c[1] === 'cardDate') cardDate(c[0], c[2], c[3], c[4]); else if (c[1] === 'cardGen') cardGen(c[0], c[2], c[3]); else cardClose(c[0], c[2], c[3]);
    });
  });
})();
</script>""" % ("var setDate;\n" + js)
    out = os.path.join(HERE, "output", "mock_card_dates.html")
    dk.write_mock("".join(sec) + script, out, "홈 나누기 — 카드 날짜(한 화면 한 날짜)")
    print(out)


if __name__ == "__main__":
    main()
