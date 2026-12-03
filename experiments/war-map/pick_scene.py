"""전장 일지 삽화 — 그날 장면 번호 고르기 (12-03).

    python experiments/war-map/pick_scene.py --mkt kr [--date 2026-11-20] [--json]
    python experiments/war-map/pick_scene.py --mkt us --tally 250

규칙 = 비공개 기획 `가상-전장-지도로-보기.md` 2-7절 표. 고르는 순서 = 반전 R > 연속 S(긴 쪽 먼저) > 새 고점 H > 그날 세기.
자료 = data/store/character/bars_{mkt}.pkl 의 지수(^GSPC · ^KS11) 시가 · 고가 · 저가 · 종가. AI 호출 없음.
바탕 목록 = cells/bases.json (장면 번호 → 바탕 파일). 번호에 맞는 바탕이 없으면 bases 가 빈 목록.
"""
import argparse
import json
import os
import pickle
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
INDEX = {"us": "^GSPC", "kr": "^KS11"}

# 번호 → (주인공, 조연, 강도)
SCENES = {
    "R1": ("up", "down", 3), "R2": ("down", "up", 2), "R3": ("up", None, 2), "R4": ("mid", "down", 2),
    "S2": ("up", "mid", 3), "S1": ("up", "down", 3), "S4": ("down", "mid", 3), "S3": ("down", None, 2),
    "H1": ("up", None, 3),
    "U3": ("up", None, 3), "U2": ("up", None, 2), "U1": ("up", None, 2),
    "D3": ("down", None, 3), "D2": ("down", None, 2), "D1": ("down", None, 2),
    "M1": ("mid", None, 1),
}
NAME = {"up": "상승이", "down": "하락이", "mid": "분석이"}


def load(mkt):
    bars = pickle.load(open(os.path.join(ROOT, "data", "store", "character", f"bars_{mkt}.pkl"), "rb"))
    d = bars[INDEX[mkt]]
    df = pd.DataFrame({k: d[k] for k in ("open", "high", "low", "close")}).dropna().sort_index()
    df = df[df.close > 0]
    df["ret"] = df.close.pct_change() * 100
    df["prev"] = df.ret.shift(1)
    sign = (df.ret > 0).astype(int)
    grp = (sign != sign.shift()).cumsum()
    run = sign.groupby(grp).cumcount() + 1
    df["up_run"] = run.where(df.ret > 0, 0)
    df["down_run"] = run.where(df.ret < 0, 0)
    df["hi250"] = df.close.rolling(250, min_periods=120).max()
    span = (df.high - df.low).replace(0, float("nan"))
    df["rng"] = span / df.close.shift(1) * 100
    df["close_pos"] = (df.close - df.low) / span       # 0 = 저가에 마감, 1 = 고가에 마감
    df["open_pos"] = (df.open - df.low) / span
    pc = df.close.shift(1)
    df["dipped"] = df.low < pc      # 장중 한때 전날 종가 아래로 밀림
    df["popped"] = df.high > pc     # 장중 한때 전날 종가 위로 오름
    return df


RULE = "b"   # 12-03 사용자 확정 = b(급락 · 급등 먼저). a = 2-7절 옛 순서(R > S > H > 세기), 비교용 --rule a


def pick(row):
    r, p = row.ret, row.prev
    if pd.isna(r):
        return None
    if RULE == "b":
        return pick_b(row)
    if not pd.isna(p):
        if p < -1 and r > 1:
            return "R1"
        if p > 1 and r < -1:
            return "R2"
    if row.rng >= 1.5 and not pd.isna(row.close_pos):
        if row.close_pos > 0.8 and row.open_pos < 0.5:
            return "R3"
        if row.close_pos < 0.2 and row.open_pos > 0.5:
            return "R4"
    if row.up_run >= 5:
        return "S2"
    if row.up_run >= 3:
        return "S1"
    if row.down_run >= 5:
        return "S4"
    if row.down_run >= 3:
        return "S3"
    if not pd.isna(row.hi250) and row.close >= row.hi250:
        return "H1"
    if r >= 3:
        return "U3"
    if r >= 1.5:
        return "U2"
    if r >= 0.5:
        return "U1"
    if r <= -3:
        return "D3"
    if r <= -1.5:
        return "D2"
    if r <= -0.5:
        return "D1"
    return "M1"


def pick_b(row):
    """b 안: ① 급등 · 급락(±3%) ② 큰 하락 뒤 반등 · 큰 상승 뒤 되밀림 ③ 연속 닷새째 ④ 장중 반전(폭 2.5% 위)
    ⑤ 연속 사흘 ~ 나흘째 ⑥ 새 고점 ⑦ 그날 세기."""
    r, p = row.ret, row.prev
    if r >= 3:
        return "U3"
    if r <= -3:
        return "D3"
    if not pd.isna(p):
        if p < -1 and r > 1:
            return "R1"
        if p > 1 and r < -1:
            return "R2"
    if row.up_run >= 5:
        return "S2"
    if row.down_run >= 5:
        return "S4"
    if row.rng >= 2.5 and not pd.isna(row.close_pos):   # 12-03 일지 창 요청: 밀린 적 없이 오른 날은 R3 아님
        if row.close_pos > 0.8 and row.open_pos < 0.5 and row.dipped and r > 0:
            return "R3"
        if row.close_pos < 0.2 and row.open_pos > 0.5 and row.popped and r < 0:
            return "R4"
    if row.up_run >= 3:
        return "S1"
    if row.down_run >= 3:
        return "S3"
    if not pd.isna(row.hi250) and row.close >= row.hi250:
        return "H1"
    if r >= 1.5:
        return "U2"
    if r >= 0.5:
        return "U1"
    if r <= -1.5:
        return "D2"
    if r <= -0.5:
        return "D1"
    return "M1"


def week(df, date):
    """주간 편(12-03 일지 창 요청 1): 날짜가 든 주(월 ~ 금)를 돌아본다.
    W1 = 지난 한 주 돌아보기 — 주인공 = 주간 등락 방향, 그림 셋 = 시작 · 고비(그 주 가장 크게 움직인 날의 장면 번호) · 끝.
    W2 = 다음 한 주 미리 보기 — 주인공 분석이, 강도 1(고정)."""
    d = pd.Timestamp(date)
    mon = d - pd.Timedelta(days=d.weekday())
    wk_ = df[(df.index >= mon) & (df.index < mon + pd.Timedelta(days=7))]
    if wk_.empty:
        return None
    before = df[df.index < mon]
    base = before.close.iloc[-1] if len(before) else wk_.open.iloc[0]
    wret = (wk_.close.iloc[-1] / base - 1) * 100
    peak = wk_.ret.abs().idxmax()
    hero = "up" if wret > 0.5 else "down" if wret < -0.5 else "mid"
    return {
        "W1": {"hero": hero, "hero_name": NAME[hero], "week_ret": round(float(wret), 2),
               "from": str(wk_.index[0])[:10], "to": str(wk_.index[-1])[:10],
               "peak_day": str(peak)[:10], "peak_ret": round(float(wk_.ret[peak]), 2), "peak_scene": pick(wk_.loc[peak]),
               "days": [{"date": str(i)[:10], "ret": round(float(r.ret), 2), "scene": pick(r)} for i, r in wk_.iterrows()]},
        "W2": {"hero": "mid", "hero_name": NAME["mid"], "strength": 1},
    }


def bases_for(scene):
    path = os.path.join(HERE, "cells", "bases.json")
    if not os.path.exists(path):
        return []
    return [b for b in json.load(open(path, encoding="utf-8"))["bases"] if b["scene"] == scene and b.get("valid", True)]


def describe(mkt, df, date):
    row = df.loc[date]
    scene = pick(row)
    hero, sup, strength = SCENES[scene]
    return {
        "market": mkt, "date": str(date)[:10], "scene": scene,
        "hero": hero, "hero_name": NAME[hero], "support": sup, "support_name": NAME.get(sup),
        "strength": strength,
        "ret": round(float(row.ret), 2), "prev": None if pd.isna(row.prev) else round(float(row.prev), 2),
        "up_run": int(row.up_run), "down_run": int(row.down_run),
        "new_high": bool(not pd.isna(row.hi250) and row.close >= row.hi250),
        "bases": [b["file"] for b in bases_for(scene)],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mkt", choices=list(INDEX), required=True)
    ap.add_argument("--date", default="")
    ap.add_argument("--tally", type=int, default=0, help="마지막 N 거래일 장면 번호 분포")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--week", action="store_true", help="주간 편: --date 가 든 주(월 ~ 금) 돌아보기 W1 · 미리 보기 W2")
    ap.add_argument("--rule", choices=["a", "b"], default="b")
    a = ap.parse_args()
    global RULE
    RULE = a.rule
    df = load(a.mkt)
    if a.tally:
        part = df.iloc[-a.tally:]
        counts = part.apply(pick, axis=1).value_counts()
        print(f"{a.mkt} 마지막 {len(part)} 거래일 ({str(part.index[0])[:10]} ~ {str(part.index[-1])[:10]})")
        for k in SCENES:
            n = int(counts.get(k, 0))
            if n:
                print(f"  {k} {NAME[SCENES[k][0]]:4s} 강도 {SCENES[k][2]}  {n:3d}일  {n / len(part) * 100:4.0f}%  {'#' * (n * 40 // len(part))}")
        return
    date = pd.Timestamp(a.date) if a.date else df.index[-1]
    if a.week:
        print(json.dumps(week(df, date), ensure_ascii=False, indent=1))
        return
    if date not in df.index:
        sys.exit(f"{a.date} 자료 없음 (마지막 {str(df.index[-1])[:10]})")
    out = describe(a.mkt, df, date)
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print(f"{out['date']} {a.mkt} {out['ret']:+.2f}% → {out['scene']} · 주인공 {out['hero_name']}"
              + (f" · 조연 {out['support_name']}" if out["support"] else "")
              + f" · 강도 {out['strength']} · 바탕 {out['bases'] or '없음'}")


if __name__ == "__main__":
    main()
