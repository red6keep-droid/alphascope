"""가상 투자자 보유 종목 지갑의 입금 · 출금 달력을 미리 만든다 → hold_flows.json (실행 때는 이 파일만 읽는다 — hold_run.py).

    python experiments/mock-invest/hold_calendar.py            다시 만들어 고쳐 씀
    python experiments/mock-invest/hold_calendar.py --check    지금 파일과 같은지 확인(다르면 1)

인물의 형편(experiments/comments/personas.json 의 hold · 살림 글)을 날짜와 금액으로 옮긴 것. 금액이 범위이거나 날짜가 정해지지 않은 일
(수업 수 · 원고료 · 병원비가 드는 달 · 농사가 나쁜 해 …)은 씨앗 값을 고정한 난수로 여기서 한 번만 뽑는다. 금액 = 만 원으로 적고 파일에는 원.
달마다 넣는 날 = 20일(주마다 넣는 인물은 월요일), 쉬는 날이면 다음 한국 거래일에 들어간다. 2027년 1월 ~ 2031년 12월.
"pct" = 그날 내 돈의 몇 %(목표한 날에 꺼내는 금액), "max" = 그 금액까지.
"""
import datetime as dt
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "hold_flows.json")
SEED = "newfact-hold-2027"
YEARS = range(2027, 2032)
SEOL = {2027: 2, 2028: 1, 2029: 2, 2030: 2, 2031: 1}        # 설날이 있는 달
CHUSEOK = {2027: 9, 2028: 10, 2029: 9, 2030: 9, 2031: 10}   # 추석이 있는 달
MAN = 10000


def monthly(base, memo, change=None, until=None):
    """달마다 20일에 base 만 원. change(해, 달, 난수) → 그 달 금액(만 원 · 0 이면 넣지 않음) 또는 None(그대로)."""
    def make(rng):
        out = []
        for y in YEARS:
            picked = change(y, None, rng) if change else None       # 해마다 한 번 뽑는 것(달 = None)
            for m in range(1, 13):
                if until and (y, m) > until:
                    break
                amt = base
                if change:
                    v = change(y, m, picked if picked is not None else rng)
                    amt = amt if v is None else v
                if amt > 0:
                    out.append({"day": f"{y}-{m:02d}-20", "kind": "입금", "amt": amt * MAN, "memo": memo})
        return out
    return make


def by_month(table):
    """{달: 금액} 또는 {달: 함수(해)} — 그 달만 금액을 바꾼다."""
    return lambda y, m, r: None if m is None else table.get(m)


def some_months(n, amount, skip=()):
    """해마다 달 n개를 뽑아 그 달은 amount 만 원."""
    def change(y, m, r):
        if m is None:
            return set(r.sample([x for x in range(1, 13) if x not in skip], n))
        return amount if m in r else None
    return change


def holidays(amount, extra=None):
    """설 · 추석이 있는 달은 amount 만 원(extra = 그 밖에 바꾸는 달)."""
    return lambda y, m, r: None if m is None else amount if m in (SEOL[y], CHUSEOK[y]) else (extra or {}).get(m)


def out(day, memo, amt=None, pct=None, top=None):
    f = {"day": day, "kind": "출금", "memo": memo}
    f.update({"amt": amt * MAN} if amt else {"pct": pct})
    if top:
        f["max"] = top * MAN
    return lambda rng: [f]


def yearly_out(month, amt, memo):
    return lambda rng: [{"day": f"{y}-{month:02d}-20", "kind": "출금", "amt": amt * MAN, "memo": memo} for y in YEARS]


def every_week(amounts, weights, memo):
    def make(rng):
        d, res = dt.date(YEARS[0], 1, 4), []
        while d.year <= YEARS[-1]:
            res.append({"day": d.isoformat(), "kind": "입금", "amt": rng.choices(amounts, weights)[0] * MAN, "memo": memo})
            d += dt.timedelta(days=7)
        return res
    return make


def translator(rng):
    """원고료를 받은 달에만 넣는다."""
    res = []
    for y in YEARS:
        for m in range(1, 13):
            if rng.random() < 0.72:
                res.append({"day": f"{y}-{m:02d}-20", "kind": "입금", "memo": "원고료에서",
                            "amt": rng.choices([30, 50, 70, 100, 150], [30, 25, 15, 15, 15])[0] * MAN})
    return res


def firm_quarters(rng):
    """분기 끝 달에 모아서 넣는다. 거래처 결제가 밀린 분기에는 넣지 않고 급여를 미뤄 생활비를 꺼낸다."""
    res = []
    for y in YEARS:
        for m in (3, 6, 9, 12):
            if rng.random() < 0.12:
                res.append({"day": f"{y}-{m:02d}-20", "kind": "출금", "amt": 2000 * MAN, "memo": "급여를 미룬 분기의 생활비"})
                continue
            amt = rng.choices([0, 1000, 1500, 2000, 3000], [15, 25, 25, 20, 15])[0]
            if amt:
                res.append({"day": f"{y}-{m:02d}-20", "kind": "입금", "amt": amt * MAN, "memo": "분기 배당에서"})
    return res


def orchard(rng):
    """수확 뒤 한 해에 한 번(11월 첫 거래일 전에 들어오게 10월 28일). 농사가 나쁜 해에는 넣지 않고 대출 이자를 꺼낸다."""
    res = []
    for y in YEARS:
        if rng.random() < 0.2:
            res.append({"day": f"{y}-11-20", "kind": "출금", "amt": 100 * MAN, "memo": "농협 대출 이자"})
        else:
            res.append({"day": f"{y}-10-28", "kind": "입금", "amt": rng.choices([500, 1000, 1500], [25, 50, 25])[0] * MAN, "memo": "사과 수확 대금에서"})
    return res


def rider_repair(rng):
    """보험 갱신 = 해마다 3월, 오토바이 수리 = 해마다 한 달."""
    res = []
    for y in YEARS:
        res.append({"day": f"{y}-03-20", "kind": "출금", "amt": 100 * MAN, "memo": "오토바이 보험 갱신"})
        res.append({"day": f"{y}-{rng.choice([m for m in range(1, 13) if m != 3]):02d}-20", "kind": "출금", "amt": 100 * MAN, "memo": "오토바이 수리"})
    return res


PLAN = {
    "char-01": [monthly(50, "월급에서", by_month({2: 20, 8: 20}))],
    "char-02": [monthly(80, "월급 · 성과급에서", by_month({1: 280, 4: 280, 7: 280, 10: 280})), out("2031-12-20", "집 계약금", pct=100)],
    "char-03": [monthly(40, "월급 · 상여에서", holidays(140)), out("2030-02-20", "집 대출 상환", pct=100)],
    "char-04": [monthly(40, "수업료에서", lambda y, m, r: None if m is None else 0 if m in (1, 8) else r.choice([20, 30, 40, 50, 60])),
                out("2029-12-20", "스튜디오 보증금", pct=100)],
    "char-05": [translator],
    "char-06": [monthly(15, "아르바이트비에서", by_month({4: 5, 6: 5, 10: 5, 12: 5}), until=(2028, 1)), out("2028-01-25", "배낭여행 경비", pct=100, top=300)],
    "char-07": [monthly(30, "택시 수입에서", some_months(2, 0))],
    "char-08": [monthly(70, "월급에서", some_months(3, 30))],
    "char-09": [monthly(50, "월급에서"), out("2028-03-20", "전세 재계약 보증금", pct=50)],
    "char-10": [monthly(60, "월급 · 성과급에서", by_month({1: 30, 8: 30, 12: 360})), out("2030-02-20", "집 대출 상환", pct=100, top=5000)],
    "char-11": [monthly(50, "월급에서", holidays(30)), out("2031-11-20", "전세 보증금", pct=100)],
    "char-12": [monthly(300, "병원 수입에서", by_month({5: 0}))],
    "char-13": [firm_quarters],
    "char-14": [monthly(25, "생활비를 아껴서", holidays(10, {3: 10}))],
    "char-15": [yearly_out(11, 300, "건강검진 · 겨울 난방비")],
    "char-16": [monthly(150, "월급에서"), out("2031-11-20", "전세 보증금", pct=100)],
    "char-17": [every_week([5, 10, 15, 20], [25, 30, 25, 20], "배달 수입에서"), rider_repair, out("2029-12-20", "가게 보증금", pct=100, top=3000)],
    "char-18": [orchard],
    "char-19": [monthly(10, "용돈에서", lambda y, m, r: {SEOL[y]} | set(r.sample([x for x in range(1, 13) if x != SEOL[y]], 2)) if m is None
                        else 40 if m == SEOL[y] else 0 if m in r else None)],
    "char-20": [monthly(100, "월급 · 성과급에서", by_month({3: 600})), out("2030-02-20", "집 대출 상환", pct=100, top=10000)],
    "char-21": [monthly(50, "월급에서"), out("2028-09-20", "신용대출 만기 상환", pct=100, top=5000)],
    "char-22": [monthly(10, "가게 수입에서", by_month({2: 0, 8: 0}))],
    "char-23": [monthly(20, "월급에서", some_months(3, 0))],
    "char-24": [monthly(50, "가게 수입에서", by_month({1: 20, 2: 20}))],
    "char-25": [monthly(15, "월급에서", by_month({10: 0}))],
    "char-26": [monthly(20, "과외 수입에서", until=(2027, 12))],
    "char-27": [monthly(30, "월급에서", by_month({2: 0})), out("2029-12-20", "전세 대출 상환", pct=100, top=3000)],
    "char-28": [monthly(80, "월급 · 성과급에서", by_month({2: 380}))],
    "char-29": [monthly(40, "수업료에서", by_month({7: 0, 8: 0})), out("2031-11-20", "운동 센터 창업", pct=100)],
    "char-30": [monthly(300, "월급 · 성과급에서", by_month({3: 3300})), out("2028-08-20", "아들 유학 비용", amt=5000)],
}


def build():
    flows = {}
    for pid, makers in PLAN.items():
        rng = random.Random(f"{SEED}/{pid}")
        rows = [f for make in makers for f in make(rng)]
        flows[pid] = sorted(rows, key=lambda f: (f["day"], f["kind"] != "입금"))
    return {"note": "보유 종목 지갑의 입금 · 출금 달력 — hold_calendar.py 가 만든다(손으로 고치지 않음). 금액 = 원.", "seed": SEED, "flows": flows}


def main():
    text = json.dumps(build(), ensure_ascii=False, indent=1) + "\n"
    if "--check" in sys.argv:
        same = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == text
        print("[hold_calendar]", "같음" if same else "다름 — 다시 만들어야 함")
        return 0 if same else 1
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
