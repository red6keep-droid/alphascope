"""모의투자 순위(Newfact 가상 투자자 30명) + 가상 투자자 한 명의 모의투자 화면 목업 — 실제 공개 파일로 그린다.

    python experiments/mock-invest/bots_public.py --state DIR --data DIR --out PUB --rules FILE   (먼저 공개 파일)
    python experiments/my-stocks/mock_invest_open.py --pub PUB --data DIR [--out DIR]
      → mock_invest-open-rank.html · mock_invest-open-who.html(주소 끝 ?n=char-01 로 누구인지)

순위 = 체결이 1건이라도 있는 사람만 등수, 아직 거래가 없는 사람은 목록 끝에 등수 없이. 지수 줄은 수익률 자리에 끼움. 5명 + 10명씩 더 보기.
기간 단추는 시작일이 그 기간보다 앞설 때만 나온다(시작한 지 한 달이 안 되면 모두 같은 값이라 단추 없음).
"""
import argparse
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mock_my_page as MP  # noqa: E402  — 순위 줄 꼴 · 페이지 쓰기
from mock_my_page import MS, dk, esc  # noqa: E402
sys.path.insert(0, os.path.join(MP.EXP, "comments"))
from char_intro import CROWN_BIG  # noqa: E402

RANK_PAGE, WHO_PAGE = "mock_invest-open-rank.html", "mock_invest-open-who.html"
LABEL = {"1m": "1개월", "3m": "3개월", "ytd": "올해", "all": "처음부터"}
BENCH = (("KOSPI", "코스피"), ("US", "S&P 500"))
UNIT = [("일 평균 대비", "%"), ("거래일 지수 대비", "%p"), ("이익 전망 한 달 변화", "%"), ("분기 영업이익 증감", "%"), ("분기 순이익 증감", "%"), ("매출총이익 ÷ 자산", "%"),
        ("최고가 대비", "%"), ("최저가 대비", "%"), ("거래량 배수", "배"), ("그날 등락", "%"), ("자사주 매입 비율", "%"), ("흑자 분기", "번"), ("영업이익률", "%"), ("평소 하루 움직임", "%"),
        ("배당이 늘어난 햇수", "년"), ("배당수익률", "%"), ("순이익 성장률", "%"), ("주가수익비율", "배"), ("주가순자산비율", "배"), ("새 실적 나온 지", "거래일"), ("평균선 엇갈린 지", "거래일")]
WHO_TIP = "· Newfact 가상 투자자 : 가상의 인물입니다. 정해 둔 투자법대로 가상의 10억원으로 매매하며, 실제 계좌나 거래가 아닙니다."
RANK_TIP = (WHO_TIP + "\n· 순위 : 처음 10억원에서 늘거나 줄어든 비율 순서입니다. 매일 장 마감 뒤 다시 매깁니다.\n· 최대 손실 : 그 기간 가장 높았던 날에서 가장 크게 하락한 폭입니다.\n"
            "· 한 종목 : 가장 큰 종목이 자산에서 차지한 비중입니다.")
PCT = lambda v: MS.updown(round(v * 100, 1), f"{abs(v) * 100:.1f}%", 16)  # noqa: E731


def why_text(t):
    """기록의 이유 줄에 단위를 붙인다. `순위 합` 은 고르는 계산 값이라 뺀다."""
    out = []
    for part in (t or "").split(" · "):
        m = re.fullmatch(r"(.*?) (-?[\d,.]+)", part)
        if part.startswith("순위 합"):
            continue
        u = next((u for k, u in UNIT if m and m.group(1).endswith(k)), None)
        if u:
            n = m.group(2)[:-2] if m.group(2).endswith(".0") else m.group(2)
            part = f"{m.group(1)} {n}{u}"
        out.append(part.replace("-", "−") if m else part)
    return " · ".join(out)


def load(pub, data):
    J = lambda p: json.load(open(p, encoding="utf-8"))  # noqa: E731
    top = J(os.path.join(pub, "bots.json"))
    who = {r["id"]: J(os.path.join(pub, "bots", r["id"] + ".json")) for r in top["rows"]}
    ppl = {p["id"]: p for p in J(os.path.join(MP.EXP, "comments", "personas.json"))["people"]}
    doc = J(os.path.join(MP.EXP, "comments", "methods.json"))
    names = {}
    for f in glob.glob(os.path.join(data, "*", "*.json")):
        j = J(f)
        if isinstance(j, dict) and j.get("n") and j.get("s"):
            names[j["s"].split(".")[0]] = (j["s"], j["n"])
    return top, who, ppl, {m["id"]: m for m in doc["methods"]}, doc["spec_heads"], names


def face(p, px):
    return f'<img src="{MP.CM}avatars/{p["avatar"]}.webp" alt="" width="{px}" height="{px}" style="flex:none;display:block;width:{px}px;height:{px}px;border-radius:50%;">'


def rank_list(top, who, ppl, methods, key):
    traded = lambda r: bool(who[r["id"]]["trades"])  # noqa: E731
    line = [(r[key]["ret"], 0, r) for r in top["rows"] if traded(r)]
    line += [(top["bench"][key][k], 1, n) for k, n in BENCH if top["bench"][key].get(k) is not None]
    line.sort(key=lambda x: -x[0])
    grp = lambda k: 0 if k <= MP.RANK_FIRST else (k - MP.RANK_FIRST - 1) // MP.RANK_STEP + 1  # noqa: E731
    rows, rank = [], 0
    def person(r, num, right, sub, g):  # noqa: E306
        p = ppl[r["id"]]
        sep = dk.MULTI_SEP if rows else ""
        return (f'<span data-rk-g="{g}"{" hidden" if g else ""} style="{dk.MULTI_ROW}{sep}">'
                f'<a href="{WHO_PAGE}?n={r["id"]}" style="display:flex;align-items:flex-start;gap:10px;min-width:0;text-decoration:none;color:inherit;">{num}{face(p, 32)}'
                f'<span style="min-width:0;"><span style="display:flex;align-items:center;gap:4px;font-size:16px;line-height:24px;font-weight:700;color:#111;">{esc(p["name"])}{CROWN_BIG}</span>'
                f'<span style="display:block;font-size:15px;line-height:22px;color:#333;white-space:normal;">{esc(methods[r["id"]]["name"])}</span>{sub}</span></a>'
                f'<span style="flex:none;font-size:16px;line-height:24px;font-weight:700;">{right}</span></span>')
    note = lambda t: f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};white-space:normal;">{t}</span>'  # noqa: E731
    for ret, market, r in line:
        if market:
            g = grp(max(rank, 1))
            rows.append(f'<span data-rk-g="{g}" data-rk-mk{" hidden" if g else ""} style="{dk.MULTI_ROW}{dk.MULTI_SEP if rows else ""}background:#F8FAFC;">'
                        f'<span style="padding-left:80px;font-size:15px;line-height:22px;font-weight:700;color:{dk.NOTE};">시장 · {esc(r)}</span><span style="font-size:15px;line-height:22px;">{MS.updown(round(ret * 100, 1), f"{abs(ret) * 100:.1f}%", 15)}</span></span>')
            continue
        rank += 1
        size = f"font-size:24px;color:{dk.UP};" if rank == 1 else "font-size:17px;color:#111;"
        num = f'<span style="flex:none;width:28px;{size}line-height:24px;font-weight:800;text-align:center;padding-top:4px;">{rank}</span>'
        s = r[key]
        warn = f"color:{dk.UP};font-weight:700;" if s["top_w"] >= .8 else ""
        sub = f'최대 손실 {abs(s["worst"]) * 100:.1f}% · <span style="{warn}">한 종목 {s["top_w"] * 100:.0f}%</span>' + (f' · 빌린 돈 {s["lev"] * 100:.0f}%' if s["lev"] else "")
        rows.append(person(r, num, PCT(s["ret"]), note(sub), grp(rank)))
    for r in top["rows"]:
        if not traded(r):
            rank += 1
            rows.append(person(r, '<span style="flex:none;width:28px;"></span>', f'<span style="font-size:15px;font-weight:400;color:{dk.NOTE};">첫 거래 전</span>', "", grp(rank)))
    btn = (f'<button type="button" data-rk-more style="{dk.FOLD_IN_CARD}width:100%;border:0;border-top:1px solid #E2E8F0;background:none;font-family:inherit;">'
           f'<span>{MP.RANK_STEP}명 더 보기</span> {dk.ACC_CHEV}</button>')
    return f'<div data-cards="1" style="margin:0 0 8px;"><span data-rk-list style="{dk.MULTI}"><span data-grid="2" style="display:block;">{"".join(rows)}</span>{btn}</span></div>'


def periods(top):
    """서로 다른 구간만 — 시작일이 같아 값이 같은 기간은 하나로(긴 쪽 이름을 남긴다)."""
    out = {}
    for k in ("1m", "3m", "ytd", "all"):
        out[tuple(r[k]["from"] for r in top["rows"])] = k
    return list(out.values())


def rank_page(D):
    top, who, ppl, methods, _, _ = D
    ks = periods(top)
    panes = [(LABEL[k], rank_list(top, who, ppl, methods, k)) for k in ks]
    start, last = min(r["start"] for r in top["rows"]), top["last"]
    md = lambda d: f"{int(d[5:7])}.{int(d[8:]):02d}"  # noqa: E731
    title = (f'<div style="display:flex;align-items:center;justify-content:space-between;margin:20px 0 8px;padding:0 {dk.ALIGN_PX}px;">{dk.CHART_TITLE}Newfact 가상 투자자 순위</span>'
             f'<span style="font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">{start[:4]}.{md(start)} ~ {md(last)}</span></div>')
    return ('<span data-lead="1" hidden></span><style>[data-rk-g][hidden]{display:none !important;}</style>' + MP.RANK_JS + title
            + (panes[0][1] if len(panes) == 1 else MP.subtabs("rk", panes, switch=True)) + MP.foot_tip("매일 장 마감 뒤 갱신", RANK_TIP))


def idx_line(data, days):
    """지수의 날마다 값(첫날 = 0%) — 휴장일은 앞 값 그대로."""
    sys.path.insert(0, os.path.join(MP.EXP, "mock-invest"))
    import datetime as dt
    import strategy as T
    out = []
    for m, (key, name) in zip(("kr", "us"), BENCH):
        b = T.Board(data, m).bench[key]
        d0 = dt.date.fromisoformat(b["d0"])
        px = {(d0 + dt.timedelta(days=x)).isoformat(): p for x, p in zip(b["dd"], b["px"])}
        at = lambda d: px[max(k for k in px if k <= d)]  # noqa: E731,B023
        out.append((name, [round((at(d) / at(days[0]) - 1) * 100, 2) for d in days]))
    return out


def who_parts(i, D, data):
    top, who, ppl, methods, heads, names = D
    w, p, m = who[i], ppl[i], methods[i]
    now, s = w["now"], w["periods"]["all"]
    note = f"font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};"
    head = (f'<div style="display:flex;align-items:center;gap:12px;padding:0 {dk.ALIGN_PX}px;margin:16px 0 14px;">{face(p, 48)}<span style="min-width:0;">'
            f'<span style="display:flex;align-items:center;gap:4px;font-size:17px;line-height:24px;font-weight:700;color:#111;">{esc(p["name"])}{CROWN_BIG}</span>'
            f'<span style="display:block;font-size:15px;line-height:22px;color:#333;">Newfact 가상 투자자 · {esc(m["name"])}</span></span></div>')
    row = lambda k, v: f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;font-size:16px;line-height:28px;color:#333;"><span>{k}</span><span>{v}</span></div>'  # noqa: E731
    gain = now["equity"] - w["seed"]
    card = ('<div data-cards="1" style="margin:0 0 14px;"><div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:16px 14px;">'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;"><span style="font-size:17px;line-height:24px;font-weight:700;color:#111;">모의투자 금액</span>'
            f'<span style="font-size:23px;line-height:32px;font-weight:800;color:#111;white-space:nowrap;">{MS.won_html(now["equity"], 23, 7)}</span></div>'
            f'<span aria-hidden="true" style="display:block;height:1px;background:#E2E8F0;margin:12px 0 8px;"></span>'
            + row("수익률", f'<b>{PCT(s["ret"])}</b>') + row("수익금", MS.updown(gain, MS.won_html(gain, 16), 16, tri=False))
            + "".join(row(f"같은 기간 {n}", PCT(top["bench"]["all"][k])) for k, n in BENCH) + "</div></div>")
    money = lambda mk, v: f"${v:,.2f}" if mk == "us" else f"{v:,.0f}원"  # noqa: E731
    stock = lambda c, mk: dict(s=names.get(c, (c, c))[0], n=names.get(c, (c, c))[1], m=mk)  # noqa: E731
    lis = []
    for x in w["pos"]:
        g = (x["last"] - x["avg"]) * x["qty"] * (w["fx"] if x["m"] == "us" else 1)
        lis.append(f'<span style="{dk.MULTI_ROW}{dk.MULTI_SEP if lis else ""}">{MS.stock_left(stock(x["t"], x["m"]), esc(f"""{x["qty"]:,}주 · {money(x["m"], x["avg"])}"""), logo=MS.LOGO_BIG)}'
                   f'<span style="flex:none;display:flex;flex-direction:column;align-items:flex-end;"><span style="font-size:15px;line-height:22px;">{MS.updown(x["ret"], f"""{abs(x["ret"]) * 100:.1f}%""", 15)}</span>'
                   f'<span style="font-size:16px;line-height:24px;">{MS.updown(g, MS.won_html(g, 16), 16, tri=False)}</span></span></span>')
    cash = now["krw"] + now["usd"] * w["fx"]
    lis.append(f'<span style="{dk.MULTI_ROW}{dk.MULTI_SEP if lis else ""}"><span style="font-size:16px;line-height:24px;font-weight:700;color:#111;">현금</span><span style="font-size:16px;line-height:24px;">{MS.won_html(cash, 16)}</span></span>')
    title = lambda t: f'<div style="margin:24px 0 8px;padding:0 {dk.ALIGN_PX}px;">{dk.CHART_TITLE}{t}</span></div>'  # noqa: E731
    box = lambda h: f'<div data-cards="1" style="margin:0 0 8px;"><span style="{dk.MULTI}">{h}</span></div>'  # noqa: E731
    days = [d for d, _ in w["equity"]]
    flow = ""
    if w["trades"]:
        me = [round((e / w["seed"] - 1) * 100, 2) for _, e in w["equity"]]
        (k1, a), (k2, b) = idx_line(data, days)
        labs = [f"{int(d[5:7])}.{int(d[8:])}" if j in (0, len(days) // 2, len(days) - 1) else "" for j, d in enumerate(days)]
        flow = title("처음 10억원 대비 수익률 (%)") + dk.trend_card("", labs, [(p["name"], me, dk.CHART_MAIN, "solid"), (k1, a, dk.CHART_CMP, "dash"), (k2, b, "#94A3B8", "dash")],
                                                       lambda v: f"{v:+.1f}%".replace("-", "−"), ends_only=True)
    asset = head + card + title("보유 종목") + box("".join(lis)) + flow + MP.foot_tip("매일 장 마감 뒤 갱신", WHO_TIP)
    tr = []
    for x in reversed(w["trades"]):
        st, buy = stock(x["code"], x["mkt"]), x["kind"] == "매수"
        gone = x["kind"] not in ("매수", "매도", "강제 매도")
        why = "거래가 멈춰 마지막 종가로 정리" if gone else why_text(x.get("why"))
        tr.append(f'<span style="display:block;padding:{dk.SEP_GAP - dk.VP - 1}px 12px;{dk.MULTI_SEP if tr else ""}"><span style="display:flex;justify-content:space-between;gap:12px;">'
                  f'<span style="display:flex;align-items:center;font-size:16px;line-height:24px;font-weight:700;color:#111;">{MP.rec_tag("매수" if buy else "매도")}{esc(st["n"])}</span>'
                  f'<span style="{note}white-space:nowrap;">{int(x["day"][5:7])}.{x["day"][8:]}</span></span>'
                  f'<span style="display:block;font-size:15px;line-height:22px;color:#333;margin-top:6px;">{x["qty"]:,}주 × {money(x["mkt"], x["px"])}</span>'
                  f'<span style="display:block;margin-top:4px;{note}white-space:normal;word-break:keep-all;">{esc(why)}</span></span>')
    trade = box("".join(tr)) if tr else MS.empty_card("아직 거래가 없습니다", "")
    spec = "".join(f'<span style="display:block;padding:12px;{dk.MULTI_SEP if j else ""}"><span style="display:block;{note}">{esc(h)}</span>'
                   f'<span style="display:block;font-size:16px;line-height:24px;color:#111;white-space:normal;word-break:keep-all;">{esc(v)}</span></span>' for j, (h, v) in enumerate(zip(heads, m["spec"])))
    how = f'<p style="margin:20px 0 12px;padding:0 {dk.ALIGN_PX}px;font-size:17px;line-height:28px;color:#111;word-break:keep-all;">{esc(m["one"])}</p>' + box(spec)
    return asset, trade, how


def who_page(D, data):
    ids = [r["id"] for r in D[0]["rows"]]
    parts = {i: who_parts(i, D, data) for i in ids}
    pick = "".join(dk.section(t, "".join(f'<div data-p="{i}">{parts[i][k]}</div>' for i in ids), tab=t, one_line=True) for k, t in enumerate(("자산", "거래", "투자법")))
    nm = {i: D[2][i]["name"] for i in ids}
    # 목업은 한 파일에 30명 — 고른 사람만 남기고 지운다(실제 페이지는 그 사람 공개 파일 하나만 읽어 그린다)
    js = ("<script>(function(){var N=" + json.dumps(nm, ensure_ascii=False) + ",m=/[?&]n=([\\w-]+)/.exec(location.search),n=m&&N[m[1]]?m[1]:'" + ids[0] + "';"
          "document.querySelectorAll('[data-p]').forEach(function(x){if(x.getAttribute('data-p')!==n)x.remove();});"
          "window.addEventListener('load',function(){setTimeout(function(){var h=document.querySelector('.pr-sticky');var l=h&&(h.querySelector('.post-title-label')||h.querySelector('.post-title'));"
          "if(l)l.textContent=N[n];},120);});})();</script>")
    return '<span data-lead="1" hidden></span>' + pick + js


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pub", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", default=MP.OUT)
    a = ap.parse_args()
    MP.OUT = a.out
    D = load(a.pub, a.data)
    MP.write(rank_page(D), RANK_PAGE, True, edit=True, title="모의투자 순위", back="mock_my-page.html", here="invest", doc="모의투자 순위 — 가상 투자자 30명(실제 기록)")
    MP.write(who_page(D, a.data), WHO_PAGE, True, edit=True, title="모의투자", back=RANK_PAGE, here="invest", doc="가상 투자자 한 명의 모의투자(실제 기록)")


if __name__ == "__main__":
    main()
