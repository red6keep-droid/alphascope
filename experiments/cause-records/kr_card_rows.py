"""한국 종목 `왜 이런 움직임일까?` 카드의 요인 줄 — 쌓인 기사 제목(kr-facts 원본)에서 읽는다. 읽기만 · AI 0 · 새 수집 0. 목업(mock_cause_card.py)이 부른다.

싣는 것 = 제목에 그 회사의 방향(상승 · 하락)이 붙어 있고, 언론사 두 곳 이상이 다룬 일(event)마다 한 줄.
빼는 것 = 주가 · 수급 · 테마 이야기(재료 줄과 제목 낱말로) · 재료가 아닌 줄 · 회사 이름이 제목에도 일 이름에도 없는 것(계열사 · 야구단) · 방향이 갈린 것 ·
같은 쪽 · 같은 재료 줄에서 낱말이 둘 이상 겹치는 뒤의 소식(처음 나온 것만).
날 = 한국 정규장 마감 뒤에 나온 것은 다음 거래일. 문장 = 기록의 일 이름(event) 그대로 — 기사 제목을 옮기지 않는다.
"""
import re

import cause_kr_daily as K
import market_calendar as mc
import material_map as mm

SKIP_LINE = set(mm.NO_LABEL) | {"C⑦", "C⑧", "C⑨", "C⑨-1", "C⑩-1", "C⑩-2", "N6", "A17", "A18", "A24", "여럿", "모름", "재료 아님", "", None}
TALK = re.compile(r"핫스탁|프리마켓|장 초반|코스피|코스닥|상승 출발|시총|(하락|상승)$")
SIDE = {"up": "up", "down": "down"}
MIN_OUTLETS = 2


def trade_day(p):   # 공용과 다른 일: 한국 시각 제목의 거래일 — 0시 값은 날짜만 아는 것으로 본다(공용은 뉴욕 시각으로 날을 가른다)
    """발행 시각(한국) → 그 소식을 받는 거래일. 0시 값은 날짜만 아는 것이라 그날(휴장이면 다음 거래일)."""
    d, hm = p[:10], "" if p[11:19] == "00:00:00" else p[11:16]
    ses = mc.session("kr", d)
    if ses is None:
        return mc.on_or_after("kr", d)
    return mc.add_sessions("kr", d, 1) if hm and hm > ses.close.strftime("%H:%M") else d


def _words(ev, alias):
    return {w for w in re.findall(r"[0-9A-Za-z가-힣]+", ev) if len(w) > 1 and not any(a in w for a in alias)}


def rows(headlines, who, alias, d0, d1):
    """{거래일: [[up · down, `12-17 01:11`, 문장, {src}]]} — who = 기록이 방향을 붙인 이름들(회사 · 그룹), alias = 제목에서 회사를 가리키는 말들.
    차례 = 일 이름마다 묶기 → 거르기 → 같은 쪽 · 같은 재료 줄에서 낱말이 둘 이상 겹치는 일끼리 합치기(시간순, 첫 일의 낱말과 견줌) → 언론사 수. `섞임`으로 적힌 기사는 쪽을 정하는 데 쓰지 않는다."""
    ev = {}
    for h in headlines:
        for q in h.get("dirs") or []:
            if (q.get("who") or "").strip() in who and q.get("dir") in SIDE and h.get("map_line") not in SKIP_LINE:
                ev.setdefault(h.get("event") or h["title"], []).append((h["publishedAt"], q["dir"], h["map_line"], h["title"], h.get("outlet")))
    groups = []
    for v, name in sorted((sorted(v), k) for k, v in ev.items()):
        at, side, line, title, _ = v[0]
        if at[:10] < mc.add_sessions("kr", d0, -3) or len({x[1] for x in v}) > 1 or any(TALK.search(x) or K.PRICE.search(x) for x in (title, name)):
            continue
        if not any(a in name or a in title for a in alias):
            continue
        w = _words(name, alias)
        g = next((g for g in groups if g["key"] == (side, line) and len(w & g["words"]) >= 2), None)
        if g is None:
            groups.append(g := {"key": (side, line), "words": w, "at": at, "name": name, "outlets": set()})
        g["outlets"] |= {x[4] for x in v}
    out = {}
    for g in groups:
        day, at = trade_day(g["at"]), g["at"]
        if len(g["outlets"]) >= MIN_OUTLETS and d0 <= day <= d1:
            when = at[5:10] if at[11:19] == "00:00:00" else at[5:16].replace("T", " ")
            out.setdefault(day, []).append([SIDE[g["key"][0]], when, g["name"], {"src": ["뉴스"]}])
    return out
