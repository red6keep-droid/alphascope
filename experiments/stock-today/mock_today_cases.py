"""`오늘의 특별한 변화` — 상황별 글 모아 보기(목업). 종목 페이지 없이 캐릭터가 하는 말만 상황별로 늘어놓아 서로 견준다.

    python experiments/stock-today/mock_today_cases.py   → output/mock_today_cases.html   (먼저 mock_stock_today.py fetch)

상황 다섯 = 평소 날 · 특별한 날 · 금요일(주 결산) · 달이 바뀐 날 · 실적이 나온 날(분기).
`실제 기록` = 그날의 일봉 · 판정 기록으로 mock_stock_today.talk 가 만든 글 그대로. `꾸민 상황` = 아직 기록에 없는 일을 꾸며 쓴 글(숫자도 꾸민 것).
말풍선 밑 회색 글 = 그 줄이 얼마나 자주 나오는지 · 어디서 온 줄인지(이 화면에서만 보이는 설명).
"""
import datetime as dt
import functools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mock_stock_today as M  # noqa: E402

CT, dk = M.CT, M.dk
M.records = functools.lru_cache(maxsize=None)(M.records)
HALF = 125   # 6개월 = 125거래일


def L(text, note="", cut=None, fake=False):
    return {"text": text, "pic": None, "cut": cut, "note": note, "fake": fake}


def body_for(sym):
    mk, _, name, slug = next(p for p in M.PAGES if p[1] == sym)
    return mk, name, M.body_of(open(os.path.join(M.RISK, "pages", slug + ".html"), encoding="utf-8").read())


def real(sym, day):
    mk, name, body = body_for(sym)
    t = M.talk(mk, sym, name, body, day)
    t["name"] = name
    return t


def month_lines(sym, t):
    """지난달 결산 — 실제 일봉 · 기록. t = 달 첫 거래일의 talk."""
    mk = next(p[0] for p in M.PAGES if p[1] == sym)
    first = t["day"].replace(day=1)
    prev_last = first - dt.timedelta(days=1)
    bars = [x for x in t["bars"] if x[0] < first.isoformat()]
    mon = [x for x in bars if x[0][:7] == prev_last.isoformat()[:7]]
    base = bars[-len(mon) - 1][4]
    c = [x[4] for x in bars]
    zs = M.zscores(c)[-len(mon):]
    out = [L(f"달이 바뀌어서 **{prev_last.month}월 결산**도 알려 드릴게요. 한 달 동안 {M.chg((mon[-1][4] / base - 1) * 100)}였어요. 종가는 **{M.money(mk, min(x[4] for x in mon))}**에서 "
             f"**{M.money(mk, max(x[4] for x in mon))}** 사이였고, 평소 범위를 벗어난 날은 {len(mon)}거래일 중 **{sum(1 for x in zs if abs(x) >= 2)}일**이에요.", "달 결산 — 한 달 등락", "mid")]
    ks = [k for k in t["rec"] if k[:7] == prev_last.isoformat()[:7]]
    if len(ks) >= 2:
        ch = M.moved(t["rec"][ks[0]], t["rec"][ks[-1]])
        for label, s0, s1 in ch:
            out.append(L(f"한 달 사이 **{M.iga(label)}** 달라졌어요. {prev_last.month}월 첫 거래일은 {M.ans(*s0)}, 마지막 거래일은 {M.ans(*s1)}.", "달 결산 — 달 첫날과 끝날을 견줌"))
        if not ch:
            out.append(L(f"{prev_last.month}월 첫 거래일과 마지막 거래일을 견주면 카드 답은 모두 그대로예요.", "달 결산 — 달 첫날과 끝날을 견줌"))
    return out


def splice(t, extra):
    """끝인사 앞에 줄을 끼운다."""
    t["lines"] = t["lines"][:-1] + extra + t["lines"][-1:]
    return t


def made(mood, name, day, lines):
    return {"mood": mood, "name": name, "day": day,
            "lines": [L(M.HELLO[mood].format(day=day, name=name), "", "hello")] + lines + [L(M.BYE, "", "bye")]}


def half_year(sym):
    """6개월(125거래일) 동안 일봉만으로 셀 수 있는 것 — 날마다 talk 를 다시 돌려 센다. 카드 답은 기록이 있는 날만."""
    mk, name, body = body_for(sym)
    last = M.talk(mk, sym, name, body)
    days = [x[0] for x in last["bars"]][-HALF:]
    quiet = bar = card = both = rec_days = 0
    for d in days:
        t = M.talk(mk, sym, name, body, d)
        notes = [x["note"] for x in t["lines"]]
        b = any(n and not n.startswith(("기록", "맺는", "아무", "주 결산")) for n in notes)
        c = any(n.startswith("기록") for n in notes)
        bar += b
        if d in t["rec"] and d != list(t["rec"])[0]:
            rec_days += 1
            card += c
            both += b or c
            quiet += not (b or c)
    fri = sum(1 for d in days if dt.date.fromisoformat(d).weekday() == 4)
    return {"name": name, "bar": bar, "rec_days": rec_days, "card": card, "any": both, "quiet": quiet, "fri": fri, "months": len({d[:7] for d in days}) - 1}


CSS = """<style>
.tc-sec{margin:34px 0 8px;font-size:19px;line-height:27px;font-weight:700;color:#111;}
.tc-when{margin:0 0 12px;font-size:14px;line-height:22px;color:#4B5563;}
.tc-case{margin:0 0 22px;}
.tc-head{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:0 0 4px;font-size:15px;line-height:22px;font-weight:700;color:#111;}
.tc-tag{padding:1px 7px;border-radius:999px;font-size:12px;line-height:18px;font-weight:700;}
.tc-real{background:#ECFDF5;color:#047857;}
.tc-fake{background:#FEF3C7;color:#92400E;}
.tc-note{margin:2px 4px 0;font-size:12px;line-height:18px;color:#6B7280;}
.tc-note b{color:#92400E;font-weight:700;}
.tc-box .ct-row{opacity:1;transform:none;}
.tc-tb{width:100%;border-collapse:collapse;margin:8px 0 4px;font-size:14px;line-height:21px;}
.tc-tb th,.tc-tb td{padding:7px 8px;border-bottom:1px solid #E5E7EB;text-align:left;vertical-align:top;}
.tc-tb th{font-weight:700;color:#374151;background:#F9FAFB;white-space:nowrap;}
.tc-tb td.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums;}
.tc-p{margin:6px 0;font-size:15px;line-height:24px;color:#111;}
</style>"""


def box(t, title, tag_real, mixed=False):
    (bg, bd), cuts = CT.TONE[t["mood"]], dict(zip(("hello", "mid", "bye"), CT.FACE[t["mood"]]))
    rows = ""
    for x in t["lines"]:
        rows += CT.said(x, t["mood"], cuts.get(x["cut"]), x["cut"] == "mid")
        note = ("<b>꾸민 줄</b> · " if x.get("fake") and tag_real else "") + M.H.escape(x.get("note") or "")
        if note:
            rows += f'<div class="tc-note">{note}</div>'
    n = sum(1 for x in t["lines"] if x["cut"] != "hello" and x["cut"] != "bye")
    tag = ('<span class="tc-tag tc-real">실제 기록</span>' + ('<span class="tc-tag tc-fake">꾸민 줄 섞임</span>' if mixed else "")) if tag_real else '<span class="tc-tag tc-fake">꾸민 상황</span>'
    return (f'<div class="tc-case"><div class="tc-head">{M.H.escape(title)} {tag}<span style="font-weight:400;color:#6B7280;">말풍선 {n}줄</span></div>'
            f'<div class="ct-box tc-box" style="margin:0;--bd:{bd};background:{bg};border:1px solid {bd};">{rows}</div></div>')


def main():
    F = lambda text, note="": L(text, note, None, True)   # noqa: E731 — 꾸민 줄
    out = [CT.CSS + CSS]
    out.append('<p class="tc-p">종목 페이지의 <b>오늘의 특별한 변화</b> 단추를 눌렀을 때 캐릭터가 하는 말만 상황별로 모았습니다. '
               '날마다 있는 가격 변화(종가 · 등락)는 말하지 않습니다. <span class="tc-tag tc-real">실제 기록</span> 은 그날의 일봉과 카드 답 기록으로 만든 글 그대로이고, '
               '<span class="tc-tag tc-fake">꾸민 상황</span> 은 아직 기록에 없는 일을 꾸며 쓴 글입니다(숫자도 꾸민 것). 말풍선 밑 회색 글은 그 줄이 얼마나 자주 나오는지를 적은 설명으로, 이 화면에서만 보입니다.</p>')

    # 6개월에 몇 번
    hs = [half_year("005930.KS"), half_year("NVDA")]
    rows = ""
    for name, f in [("주가 · 거래량 쪽 특별한 줄이 나온 날 (평소 범위 밖 · 거래량 2배 · 5일 연속 · 1년 최고가 자리)", lambda h: f"{h['bar']}일 / {HALF}거래일"),
                    ("카드 답이 하나라도 달라진 날 (기록이 있는 날만)", lambda h: f"{h['card']}일 / {h['rec_days']}거래일"),
                    ("둘 다 없는 날 = `특별한 변화가 없어요` (기록이 있는 날만)", lambda h: f"{h['quiet']}일 / {h['rec_days']}거래일"),
                    ("금요일 = 주 결산이 붙는 날", lambda h: f"{h['fri']}번"),
                    ("달이 바뀐 날 = 달 결산이 붙는 날", lambda h: f"{h['months']}번"),
                    ("실적이 나온 날 = 분기 정보가 붙는 날", lambda h: "2번")]:
        rows += f"<tr><td>{name}</td>" + "".join(f'<td class="n">{f(h)}</td>' for h in hs) + "</tr>"
    out.append('<div class="tc-sec">6개월 동안 몇 번 나오나</div><p class="tc-when">최근 6개월(125거래일)을 날마다 다시 돌려 센 값입니다. 카드 답 기록은 11월 초부터라 그 줄은 기록이 있는 날만 셌습니다.</p>'
               '<table class="tc-tb"><tr><th>상황</th>' + "".join(f"<th>{h['name']}</th>" for h in hs) + f"</tr>{rows}</table>")

    def sec(title, when):
        out.append(f'<div class="tc-sec">{title}</div><p class="tc-when">{when}</p>')

    def show(t, what, is_real=True):
        d = t["day"]
        day = f"{d.month}월 {d.day}일" if hasattr(d, "month") else d
        out.append(box(t, f"{t['name']} · {day} · {what}", is_real, is_real and any(x.get("fake") for x in t["lines"])))

    sec("1. 평소 날", "주가 · 거래량 쪽 특별한 줄이 없는 날입니다. 자주 달라지는 카드 답만 나오거나 아무 줄도 없습니다.")
    show(real("NVDA", "2026-12-03"), "아무것도 없는 날")
    show(real("005930.KS", "2026-11-24"), "자주 달라지는 답 하나만 달라진 날")
    show(real("086790.KS", "2026-11-26"), "자주 달라지는 답 하나만 달라진 날")

    sec("2. 특별한 날", "평소 범위를 벗어난 등락 · 몰린 거래량 · 1년 최고가 자리 · 드물게 달라지는 카드 답이 겹친 날입니다.")
    show(real("NVDA", "2026-11-05"), "크게 내린 날")
    show(real("NVDA", "2026-11-23"), "크게 오른 날")
    show(real("CVX", "2026-12-03"), "답이 넷 달라진 날")
    show(made("down", "삼성전자", "○월 ○일", [
        F("오늘은 **평소 범위를 벗어난 날**이에요. 평소 하루 움직임의 **3.2배**만큼 내렸어요({-6.10%}).", "6개월에 서너 번"),
        F("거래량이 평소(20일 평균)의 **3.4배**로 몰렸어요.", "6개월에 서너 번"),
        F("1년 최고가보다 {-20% 넘게 아래}로 내려왔어요(지금 {-21.3%}).", "구간이 바뀐 날만"),
        F("**한국 증시 분위기가** 달라졌어요. 어제는 **단기 조정**, 오늘은 {-조정장}.", "드물게 달라지는 답"),
        F("**12개월 모멘텀이** 달라졌어요. 어제는 {+상위권}, 오늘은 **중간**.", "드물게 달라지는 답"),
        F("오늘 증권사 **3곳**이 목표가를 {-내렸어요}. 올린 곳은 없어요.", "목표가를 바꾼 곳이 있는 날만"),
        F("**삼성전자** 실적 발표가 **3거래일 뒤**(○월 ○일)예요.", "5거래일 안으로 들어온 날"),
        F("나머지 카드 답 **7가지**는 어제와 같아요.", "맺는 줄")]), "나쁜 일이 겹친 날", False)
    show(made("up", "삼성전자", "○월 ○일", [
        F("장중에 {+1년 최고가}를 새로 썼어요.", "새로 쓴 날만"),
        F("**8거래일 연속** {+올랐어요}.", "5거래일부터"),
        F("거래량이 평소(20일 평균)의 **2.3배**로 몰렸어요.", "6개월에 서너 번"),
        F("**이익 예상 변화가** 달라졌어요. 어제는 **큰 변화 없음**, 오늘은 {+높아지는 중}.", "드물게 달라지는 답"),
        F("오늘 증권사 **5곳**이 목표가를 {+올렸어요}. 내린 곳은 없어요.", "목표가를 바꾼 곳이 있는 날만"),
        F("새 공시가 하나 나왔어요. **자기주식 취득 결정**이에요.", "공시가 나온 날만"),
        F("나머지 카드 답 **8가지**는 어제와 같아요.", "맺는 줄")]), "좋은 일이 겹친 날", False)

    sec("3. 금요일 — 이번 주 결산", "한 주의 마지막 거래일에는 그날의 글 뒤에 주 결산이 붙습니다. 한 주 등락과 지난주 금요일과 견줘 달라진 카드 답입니다.")
    show(real("005930.KS", "2026-11-27"), "주 결산")
    show(real("NVDA", "2026-11-20"), "크게 내린 금요일 + 주 결산")

    sec("4. 달이 바뀐 날 — 지난달 결산 · 이달 챙겨 볼 것", "달의 첫 거래일에는 지난달 결산, 달마다 새로 나오는 숫자, 이달 일정이 붙습니다. 결산 줄은 실제 기록이고 새 숫자와 일정 줄은 꾸민 것입니다.")
    t = real("005930.KS", "2026-12-01")
    show(splice(t, month_lines("005930.KS", t) + [
        F("달마다 나오는 숫자가 새로 나왔어요. **11월 반도체 수출**은 1년 전보다 {+18%}였어요. 10월은 {+11%}였어요.", "달마다 한 번 — 수출 통계가 나온 날"),
        F("**반도체 업계 경기가** 달라졌어요. 지난달은 {-나빠지는 중}, 이번 달은 **비슷함**.", "달마다 새 숫자가 나올 때만 달라지는 답"),
        F("**이달 챙겨 볼 일정**이에요. 12월 10일 미국 금리 결정, 12월 11일 선물 · 옵션 만기일, 12월 29일 배당 기준일이에요.", "달마다 한 번 — 이달 일정")]), "달 첫 거래일")
    t = real("NVDA", "2026-12-01")
    show(splice(t, month_lines("NVDA", t) + [
        F("달마다 나오는 숫자가 새로 나왔어요. **공매도 잔고**는 보름 전보다 {-4%} 줄었어요.", "한 달에 두 번 — 공매도 잔고가 나온 날"),
        F("**반도체 업계 생산이** 그대로예요. 지난달도 이번 달도 {+늘고 있음}.", "달마다 새 숫자가 나온 날 — 답이 그대로여도 알림"),
        F("**이달 챙겨 볼 일정**이에요. 12월 10일 미국 금리 결정, 12월 15일 미국 소비자물가 발표, 12월 18일 선물 · 옵션 만기일이에요.", "달마다 한 번 — 이달 일정")]), "달 첫 거래일")

    sec("5. 실적이 나온 날 — 이번 분기에 챙겨 볼 것", "분기에 한 번, 실적이 나온 다음 거래일에 붙습니다. 아직 기록에 이런 날이 없어 모두 꾸민 글입니다.")
    show(made("up", "삼성전자", "○월 ○일", [
        F("어제 **분기 실적**이 나왔어요. 매출은 1년 전보다 {+12%}, 영업이익은 {+35%}였어요.", "분기에 한 번"),
        F("증권사 예상과 견주면 영업이익이 예상보다 {+8%} 많았어요.", "분기에 한 번"),
        F("**회사 매출이** 달라졌어요. 지난 분기는 **비슷함**, 이번 분기는 {+늘고 있음}.", "분기에 한 번 달라질 수 있는 답"),
        F("돈 버는 곳도 달라졌어요. 반도체 부문 매출 비중이 지난 분기 **41%**에서 **46%**로 커졌어요.", "분기에 한 번"),
        F("실적이 나온 뒤 증권사 **7곳**이 목표가를 {+올리고} **1곳**이 {-내렸어요}.", "실적이 나온 주"),
        F("**이번 분기에 챙겨 볼 것**이에요. 다음 실적 발표는 ○월 말, 배당 기준일은 ○월 ○일이에요.", "분기에 한 번")]), "실적이 좋았던 날", False)
    show(made("down", "엔비디아", "○월 ○일", [
        F("어제 장이 끝난 뒤 **분기 실적**이 나왔어요. 매출은 1년 전보다 {+22%}였지만 직전 분기보다는 {-3%}였어요.", "분기에 한 번"),
        F("증권사 예상과 견주면 주당 이익이 예상보다 {-5%} 적었어요.", "분기에 한 번"),
        F("회사가 내놓은 다음 분기 매출 전망은 증권사 예상보다 {-낮았어요}.", "분기에 한 번"),
        F("오늘은 **평소 범위를 벗어난 날**이에요. 평소 하루 움직임의 **3.8배**만큼 내렸어요({-8.40%}).", "6개월에 서너 번"),
        F("**이익 예상 변화가** 달라졌어요. 어제는 {+높아지는 중}, 오늘은 **큰 변화 없음**.", "드물게 달라지는 답"),
        F("실적이 나온 뒤 증권사 **2곳**이 목표가를 {+올리고} **9곳**이 {-내렸어요}.", "실적이 나온 주"),
        F("**이번 분기에 챙겨 볼 것**이에요. 다음 실적 발표는 ○월 하순이에요.", "분기에 한 번")]), "실적이 예상에 못 미친 날", False)

    path = os.path.join(M.OUT, "mock_today_cases.html")
    dk.write_mock("".join(out), path, "오늘의 특별한 변화 — 상황별 글 모아 보기")
    for h in hs:
        print(h)
    print("→", path)


if __name__ == "__main__":
    main()
