"""간단 종목 봉차트 자료를 종목 파일(us/<코드>.json)의 `cb` 칸 하나로 — 화면 조각(us/<코드>.html)에는 자료 대신 표시만 (2026-12-02).

왜: 같은 종목의 봉 자료가 두 벌이었다 — 조각 안 data-candle(2년, 글자 그대로라 &quot; 로 부푼다) · 종목 파일(1년, 관심 탭 차트 보기).
quick-us 브랜치 한 묶음이 jsDelivr 150MB 안에 들게, 종목 파일 하나에만 정확한 값으로 적고 종목 화면 · 관심 탭이 둘 다 그것을 읽는다.

cb = {"d0": 첫 날, "dd": [첫 날부터 날 수], "u": 소수 자리, "c": [첫 종가, 그 뒤 전날과의 차이 …], "o": [시가 − 종가], "h": [고가 − max(시, 종)],
      "l": [min(시, 종) − 저가], "vk": 거래량 자리 줄임(10^vk), "v": [거래량 / 10^vk]}
값은 모두 10^-u 단위 정수 — 되읽으면 candle_chart.rows 의 값과 똑같다(정수 ÷ 10^u 는 같은 소수를 글자로 읽은 값과 같은 부동소수).
읽는 쪽: quick_page.js unpackCb(종목 화면) · candle_chart.js NFCandle.unpack(관심 탭 · MY 보유 종목이 함께 씀). 같은 규칙 — 한쪽을 고치면 둘 다.
"""

import datetime
import html as _html
import json
import re

MARK = "data-candle-file"
_ATTR = re.compile(r'\sdata-candle="([^"]*)"')


def _unit(rows, dec):
    """모든 값이 10^-u 단위 정수가 되는 가장 작은 u (dec ~ dec+2)."""
    for u in range(dec, dec + 3):
        k = 10 ** u
        if all(abs(v * k - round(v * k)) < 1e-6 for r in rows for v in r[1:5]):
            return u
    return dec + 2


def pack(rows, dec):
    """candle_chart.rows 결과 → cb. 자료가 모자라면 None (차트를 그리지 않는 종목 = card 와 같은 기준)."""
    if len(rows) < 20:
        return None
    u = _unit(rows, dec)
    k = 10 ** u
    n = lambda v: int(round(v * k))  # noqa: E731
    d0 = datetime.date.fromisoformat(rows[0][0])
    c = [n(r[4]) for r in rows]
    vols = [int(r[5]) for r in rows]
    vk = 0
    while vk < 4 and all(v % (10 ** (vk + 1)) == 0 for v in vols):
        vk += 1
    return {"d0": rows[0][0], "dd": [(datetime.date.fromisoformat(r[0]) - d0).days for r in rows], "u": u,
            "c": [c[0]] + [c[i] - c[i - 1] for i in range(1, len(c))],
            "o": [n(r[1]) - x for r, x in zip(rows, c)],
            "h": [n(r[2]) - max(n(r[1]), x) for r, x in zip(rows, c)],
            "l": [min(n(r[1]), x) - n(r[3]) for r, x in zip(rows, c)],
            "vk": vk, "v": [v // (10 ** vk) for v in vols]}


def unpack(cb):
    """cb → [[날짜, 시, 고, 저, 종, 거래량]] — 브라우저 쪽(unpackCb)과 같은 계산."""
    k = 10 ** cb["u"]
    d0 = datetime.date.fromisoformat(cb["d0"])
    out, c = [], 0
    for i, dd in enumerate(cb["dd"]):
        c += cb["c"][i]
        o = c + cb["o"][i]
        out.append([str(d0 + datetime.timedelta(days=dd)), o / k, (max(o, c) + cb["h"][i]) / k, (min(o, c) - cb["l"][i]) / k, c / k,
                    cb["v"][i] * (10 ** cb["vk"])])
    return out


def detach(frag, cb):
    """조각의 data-candle 자료를 빼고 표시(data-candle-file = 이름 · 소수 자리)만 남긴다.
    cb 를 되읽은 값이 조각 자료와 한 글자도 다르지 않을 때만 — 다르면 조각 그대로(차트가 바뀌지 않게)."""
    if not cb or not frag:
        return frag
    hits = _ATTR.findall(frag)
    if len(hits) != 1:
        return frag
    try:
        d = json.loads(_html.unescape(hits[0]))
    except ValueError:
        return frag
    if set(d) != {"name", "dec", "bars"} or unpack(cb) != d["bars"]:
        return frag
    keep = _html.escape(json.dumps({"name": d["name"], "dec": d["dec"]}, ensure_ascii=False, separators=(",", ":")), quote=True)
    return _ATTR.sub(lambda m: f' {MARK}="{keep}"', frag, count=1)
