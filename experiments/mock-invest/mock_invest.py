"""모의투자 목업.

    python experiments/mock-invest/mock_invest.py   → output/mock_invest-*.html (목업 서버 `mock-invest` 묶음)

화면:
  mock_invest-start.html    설정 — 모의투자 소개 · 규칙 요약 · `10억원 받고 시작하기` (아직 안 켠 회원)
  mock_invest-nvda.html     엔비디아 종목 페이지 + 아래 `모의투자` 줄 → 매수 창 열림
  mock_invest-005930.html   삼성전자 종목 페이지 + 매도 창 열림 (증권거래세 · 매수할 때 적은 이유)
  mock_invest-wallet.html   지갑 — 탭 자산 · 세금 · 기록 · 순위(잠김) · 설정
  mock_invest-ranking.html  순위가 열린 뒤 (참가자 100명 넘음)
값은 전부 예시: 가격 = 검색 색인 종가, 환율 = 11-06 KRW=X, 보유 · 거래 · 별명 = 지어낸 값. 인터넷 · AI 0.
글씨 · 색 · 종목 줄 · 버튼 꼴은 회원 `보유 종목` 목업(my-stocks/mock_my_stocks.py) 것을 그대로 쓴다.
"""
import html
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.path.insert(0, os.path.join(EXP, "my-stocks"))
import design_kit as dk  # noqa: E402
import mock_my_stocks as MS  # noqa: E402
sys.path.insert(0, os.path.join(EXP, "home-split"))
import mock_menu as MM  # noqa: E402  — 국기 = 전체 메뉴 미국 · 한국 증시 줄과 같은 둥근 국기

OUT = os.path.join(HERE, "output")
esc = lambda t: html.escape(str(t), quote=False)
FX = 1356.34          # 원 · 달러 (예시, 11-06 KRW=X)
START = 1_000_000_000  # 처음 10억원
FEE = {"us": 0.0025, "kr": 0.00015}   # 매매 수수료 = 키움증권 영웅문S# 기본(이벤트 없음): 국내 0.015%(KRX, 유관기관 포함) · 미국 온라인 0.25% (2026-11-21 키움 공식 페이지 확인, 기획 2-2)
TAX_KR_SELL = 0.002   # 증권거래세 2026 = 0.20%
FX_COST = 0.01        # 환전 비용 = 키움 환율 우대 없을 때 매매기준율 ± 1%
LOCK = {"us": 1.1, "kr": 1.3}   # 주문 가능 금액 묶기 = 마지막 종가 × (미국 +10% · 한국 상한가 +30%)
FILL = {"us": "11월 24일(화) 아침 6시, 미국 장 마감 종가로 체결됩니다.",
        "kr": "11월 23일(월) 오후 3시 30분, 장 마감 종가로 체결됩니다."}
FILL_SHORT = {"us": "11월 24일(화) 아침 체결", "kr": "11월 23일(월) 오후 체결"}
DISCLAIM = "가상의 금액입니다. 실제 거래 · 현금 바꾸기 · 상금은 없으며, 세금은 실제 신고와 다를 수 있습니다."

# 예시 지갑 (수량, 평균 매수가, 산 날, 살 때 적은 이유)
HOLD = {"NVDA": (1000, 182.40, "3월 5일", "데이터센터 매출이 두 분기 연속 예상을 넘었고, 다음 분기 안내도 올렸다."),
        "MSFT": (200, 0.93, "4월 22일", "클라우드 성장률이 다시 빨라지는지 보려고 일부만 샀다."),
        "005930.KS": (800, 168000, "3월 11일", "메모리 가격이 바닥을 지났다는 증권사 보고서가 이어졌다."),
        "000660.KS": (120, 1.08, "9월 2일", "HBM 공급 계약 뉴스 뒤 조정 받을 때 나눠 사기로 했다.")}   # 1 미만 · 1.x 값 = 지금 종가 × 배수(예시 손익을 만들려고)
CASH_KRW, CASH_USD = 0, 161_250.00   # 원화 = load() 가 모의투자 금액이 처음 대비 −2.4%(자산 흐름 그래프 마지막 값)가 되게 채운다
PENDING = [("NVDA", "매수", 500), ("005930.KS", "매도", 300)]
PENDING_FX = 10_000.00   # 미체결 예시 — 달러 → 원화 바꾸기 대기(다음 정산 환율로 바뀜)


def load():
    st = MS.load()
    held = []
    for k, (q, a, day, why) in HOLD.items():
        s = st[k]
        if a < 5:
            a = round(s["p"]["c"] * a, 2 if s["m"] == "us" else -2)
        held.append((s, q, a, day, why))
    global CASH_KRW
    stock = sum(krw(s, q * s["p"]["c"]) for s, q, *_ in held)
    CASH_KRW = round(START * (1 - 0.024) - stock - CASH_USD * FX, -4)
    return st, held


def krw(s, v):
    return v * FX if s["m"] == "us" else v


def usd(v):
    return f"${abs(v):,.2f}"


def pctv(v):
    return f"{abs(v):.1f}%"


def day_label(s):
    """종가 날짜 = 한국 시간 하나 (미국 종가 = 다음 날 새벽, 운영 규칙 · 종목 페이지 머리와 같게)."""
    import datetime as _dt
    d = _dt.date.fromisoformat(s["p"]["d"])
    if s["m"] == "us":
        d += _dt.timedelta(days=1)
        return f"{d.month}.{d.day:02d} 새벽 종가"
    return f"{d.month}.{d.day:02d} 종가"


# ─────────────────────────── 지갑 ───────────────────────────

def totals(held):
    stock = sum(krw(s, q * s["p"]["c"]) for s, q, *_ in held)
    total = stock + CASH_KRW + CASH_USD * FX
    return stock, total


def wallet_head(held):
    """맨 위 = 모의투자 금액 · 처음 10억 대비 수익 — 보유 종목 `총 평가 금액` 카드와 같은 꼴(오른쪽 접기 버튼 · 미국 · 한국 줄, 12-17 사용자)."""
    stock, total = totals(held)
    gain = total - START
    kind = "positive" if gain > 0 else "negative" if gain < 0 else "neutral"
    rows = [("수익 금액", gain, START, False)]
    for m, head in (("us", "미국"), ("kr", "한국")):   # 나라별 = 그 나라 종목의 매수 금액 대비(현금은 전체에만 들어간다)
        part = [h for h in held if h[0]["m"] == m]
        if not part:
            continue
        c = sum(krw(s, q * a) for s, q, a, *_ in part)
        v = sum(krw(s, q * s["p"]["c"]) for s, q, *_ in part)
        rows.append((f"{head} {len(part)}종목", v - c, c, m == "us"))
    col = dk.UP if gain > 0 else dk.DOWN if gain < 0 else "#111"   # 금액 색 = 보유 종목 `총 평가 금액`과 같은 규칙(12-22 사용자)
    return MS.big_card("모의투자 금액", total, START, rows, kind, total_color=col, tag=' data-grand="1"')


def wallet_weight(held):
    """모의투자 금액 카드 아래 보유 비중 막대 — 보유 종목과 같은 부품(MS.weight_card), 현금 = 주문 가능 원화 + 달러."""
    us = sum(krw(s, q * s["p"]["c"]) for s, q, *_ in held if s["m"] == "us")
    kr = sum(krw(s, q * s["p"]["c"]) for s, q, *_ in held if s["m"] == "kr")
    return MS.weight_card(us, kr, CASH_KRW + CASH_USD * FX)


def cash_card():
    lock = 500 * 154.83 * LOCK["us"]
    rows = [("원화", MS.won_html(CASH_KRW, 16), esc("주문 가능")),
            ("달러", f'{usd(CASH_USD)}', f"원화로 약 {MS.won_html(CASH_USD * FX, 14, 1)}"),
            ("주문에 필요한 금액", f'{usd(lock)}', esc("체결 대기 주문 · 체결 뒤 남는 금액은 풀림"))]
    out = "".join(dk.crow(esc(n), v, sub, first=(i == 0), nowrap=True, sub_block=True, left=55) for i, (n, v, sub) in enumerate(rows))   # 왼쪽 55% — 원화 금액이 카드 밖으로 나가지 않게 · 보조 줄 = 이름 아래(원화 `주문 가능`도 달러처럼, 12-16 사용자)
    btn = (f'<span style="display:block;padding:0 12px 14px;"><a role="button" data-mi-fx-open="1" style="{MS.WHITE_BTN}width:100%;">{fx_label(18)}</a></span>')
    return f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{out}{btn}</span></div>'


def hold_rows(held):
    out = []
    for i, (s, q, a, *_) in enumerate(held):
        c, m = s["p"]["c"], s["m"]
        gain = (c - a) * q
        sub = esc(f"{q:,}주 · 평균 ") + (esc(usd(a)) if m == "us" else MS.won_html(a, 14))
        rule = '<span aria-hidden="true" style="flex:none;width:1px;height:10px;margin:0 8px;background:#CBD5E1;"></span>'
        chg = s["p"]["chg"] or 0
        right = (f'<span style="flex:none;display:flex;flex-direction:column;align-items:flex-end;white-space:nowrap;">'
                 f'<span style="display:flex;align-items:center;font-size:15px;line-height:22px;"><b style="font-weight:700;">{MS.updown(chg, pctv(chg), 15)}</b>{rule}'
                 f'{MS.updown(gain, pctv((c - a) / a * 100), 15)}</span>'
                 f'<span style="font-size:16px;line-height:24px;">{MS.updown(gain, MS.won_html(krw(s, gain), 16), 16, tri=False)}</span></span>')
        out.append(f'<span data-row-link="1" data-href="{esc(s["u"])}" style="{dk.MULTI_ROW}{"" if i == 0 else dk.MULTI_SEP}">{MS.stock_left(s, sub)}{right}</span>')
    return f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{"".join(out)}</span></div>'


def pending_card(st):
    rows = []
    for i, (k, side, q) in enumerate(PENDING):
        s = st[k]
        col = dk.UP if side == "매수" else dk.DOWN
        lab = f'<span style="display:inline-block;margin-right:6px;padding:0 6px;border:1px solid {col};border-radius:4px;color:{col};font-size:13px;line-height:20px;font-weight:700;">{side}</span>'
        # 12-16 사용자: 윗줄 = `매수` 라벨 + `500주 · 체결 시각`(가운데 정렬) · 아랫줄 = 로고 + 종목명(종목 줄과 같은 간격)
        lab = lab.replace("display:inline-block;margin-right:6px;", "display:inline-block;flex:none;")
        sub = esc(f"{q:,}주 · {FILL_SHORT[s['m']]}")
        top = (f'<span style="display:flex;align-items:center;gap:6px;margin-bottom:11px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};white-space:nowrap;">{lab}{sub}</span>')
        name = re.sub(r'<span style="display:block;margin-top:3px;[^"]*"></span>', "", MS.stock_left(s, ""))   # 보조 줄 없는 종목 줄 왼쪽(로고 · 이름)
        left = f'<span style="display:block;min-width:0;flex:1 1 auto;">{top}{name}</span>'
        rows.append(f'<span data-mi-pend style="{dk.MULTI_ROW}{"" if i == 0 else dk.MULTI_SEP}">{left}'
                    f'<a role="button" data-mi-cancel="{esc(s["n"])} {side}" style="{MS.WHITE_BTN}font-size:14px;padding:6px 12px;">취소</a></span>')
    # 환전 대기 줄 = 매수 · 매도 줄과 같은 꼴, 라벨 `환전`(회색) · 아랫줄 = 바꿀 달러 → 받을 원화(어림)
    lab = f'<span style="display:inline-block;flex:none;padding:0 6px;border:1px solid {dk.NOTE};border-radius:4px;color:{dk.NOTE};font-size:13px;line-height:20px;font-weight:700;">환전</span>'
    top = (f'<span style="display:flex;align-items:center;gap:6px;margin-bottom:11px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};white-space:nowrap;">{lab}다음 정산 환율로 바뀜</span>')
    name = (f'<span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;white-space:nowrap;">{usd(PENDING_FX)} → 약 {MS.won_html(PENDING_FX * FX * (1 - FX_COST), 16)}</span>')
    rows.append(f'<span data-mi-pend style="{dk.MULTI_ROW}{dk.MULTI_SEP}"><span style="display:block;min-width:0;flex:1 1 auto;">{top}{name}</span>'
                f'<a role="button" data-mi-cancel="달러 → 원화 환전" style="{MS.WHITE_BTN}font-size:14px;padding:6px 12px;">취소</a></span>')
    return f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{"".join(rows)}</span></div>'


def flag(m, px, down=0):
    """둥근 국기(전체 메뉴 FLAG_US · FLAG_KR 그대로) — 글자 앞, 글자와 세로 가운데.
    down = 글자와 눈으로 맞추려고 내리는 px (창 제목 줄 = 1, 12-19 사용자)."""
    svg = (MM.FLAG_US if m == "us" else MM.FLAG_KR).replace("mf-us", "fx-us")
    drop = f"position:relative;top:{down}px;" if down else ""
    return svg.replace('class="mf"', f'width="{px}" height="{px}" style="flex:none;display:inline-block;vertical-align:middle;margin-right:4px;{drop}"', 1)


def fx_label(px, down=0):
    """`🇺🇸 달러 → 🇰🇷 원화 바꾸기` (12-17 사용자: 달러 · 원화에 각각 국기)."""
    return (f'<span style="display:inline-flex;align-items:center;white-space:nowrap;">{flag("us", px, down)}달러<span style="margin:0 6px;">→</span>'
            f'{flag("kr", px, down)}원화 바꾸기</span>')


def fx_free():
    """바꿀 수 있는 달러 = 가진 달러 − 체결 대기 매수 몫 − 이미 걸어 둔 환전."""
    return max(CASH_USD - 500 * 154.83 * LOCK["us"] - PENDING_FX, 0)


INP_PX = 18   # 환전 창 입력 · 결과 글자 (.mi-inp)
LAB_PX = 14   # 그 위 라벨 (.mi-lab) — 입력 칸 안 단위 `원` 도 같은 크기 · 같은 회색


def fx_pair(key, lab_in, lab_out, value, unit="", mode="numeric"):
    """환전 창 가운데 = 넣는 값(입력) → 받는 값(예상)을 한 줄에 좌우로 (12-18 사용자, 12-19 두 방향 모두 같은 꼴).
    숫자는 둘 다 오른쪽 끝에 맞춘다. 입력 칸 단위 `원` = 위 라벨(.mi-lab)과 같은 글자 크기 · 같은 회색 (12-19 사용자).
    받는 값 상자 = flex 가 아니라 글줄(block + text-align:right · line-height 50 = 높이 52 - 테두리 2).
    flex 로 두면 `원` 조각이 따로 선 칸이 되어 앞 한 칸이 지워졌다 — 금액 `원` 은 앞에 한 칸 (12-19 사용자)."""
    unit_px = LAB_PX
    tail = (f'<span aria-hidden="true" style="position:absolute;right:12px;top:0;height:52px;display:flex;align-items:center;'
            f'font-size:{unit_px}px;font-weight:400;color:{dk.NOTE};pointer-events:none;">{unit}</span>' if unit else "")
    pad = f"padding:0 {12 + unit_px + 1}px 0 12px;" if unit else "padding:0 12px;"   # 숫자와 `원` 사이 = 한 칸(계산값 3.9px, 글 속 한 칸 3.7) — `원` 글자 폭이 14px 글자에서 12.1 이라 옛 +4 는 두 칸(6.9)처럼 보였다 (12-19 사용자)
    return (f'<div style="display:grid;grid-template-columns:minmax(0,1fr) 18px minmax(0,1fr);column-gap:6px;align-items:end;">'
            f'<span style="min-width:0;"><label class="mi-lab">{lab_in}</label><span style="position:relative;display:block;">'
            f'<input class="mi-inp" data-{key}-q inputmode="{mode}" value="{value}" style="{pad}text-align:right;">{tail}</span></span>'
            f'<span aria-hidden="true" style="height:52px;display:flex;align-items:center;justify-content:center;font-size:16px;color:#6B7280;">→</span>'
            f'<span style="min-width:0;"><span class="mi-lab">{lab_out}</span>'
            f'<span data-{key}-out style="display:block;text-align:right;height:52px;box-sizing:border-box;padding:0 12px;'
            f'border:1px solid #E2E8F0;border-radius:8px;background:#F8FAFC;'
            f'font-size:{INP_PX}px;line-height:50px;font-weight:700;color:#111;white-space:nowrap;overflow:hidden;">—</span></span></div>')


def fx_sheet():
    """`달러 → 원화 바꾸기` 창 (12-17 사용자) — 주문 창(mi-sheet)과 같은 꼴로 아래에서 올라온다.
    답하는 질문 = 달러를 원화로 바꾸면 얼마 받나. 크게 = 바꿀 달러 · 받을 원화(어림) · 바꾸기, 작게 = 바뀌는 때 · 바꿀 수 있는 달러.
    환전 비용 = 1%(FX_COST, 주문 창 자동 환전과 같음). 바꾸기 → 미체결에 대기 줄, 다음 정산 환율로 바뀜. 확인용: 주소 끝 ?fx=1."""
    free = fx_free()
    chips = "".join(f'<a data-fx-chip="{p}">{t}</a>' for p, t in ((0.1, "10%"), (0.25, "25%"), (0.5, "50%"), (1, "최대")))
    held_back = CASH_USD - free
    head = (f'<div class="mi-rows"><div class="mi-row"><span>가진 달러</span><span>{usd(CASH_USD)}</span></div>'
            f'<div class="mi-row"><span>매수 대기 · 환전 대기 몫</span><span>− {usd(held_back)}</span></div>'
            f'<div class="mi-row sum"><span>바꿀 수 있는 달러</span><span>{usd(free)}</span></div></div>')
    when = (f'<div class="mi-when">{CLOCK}<span>다음 정산(장 마감 뒤) 환율로 바뀝니다. 그 전까지 거래 → 미체결에서 취소할 수 있습니다.</span></div>')
    pair = fx_pair("fx", "바꿀 달러 ($)", "받을 원화 (예상)", "10,000", mode="decimal")
    body = (f'{head}{pair}'
            f'<div class="mi-chips">{chips}</div>'
            f'<div class="mi-rows mi-calc"><div data-fx-calc></div>{when}</div>')
    return (f'<div class="mi-sheet" data-fx-sheet data-fx="{FX}" data-cost="{FX_COST}" data-free="{free:.2f}" hidden><div>'
            f'<div class="mi-top"><b>{fx_label(20, 1)}</b><a class="mi-x" data-fx-x aria-label="닫기">{X_SVG}</a></div>'
            f'<div class="mi-body">{body}</div>'
            f'<div class="mi-foot"><button class="mi-go" type="button" data-fx-go style="background:#fff;border:1px solid #111;color:#111;">바꾸기</button></div></div></div>')


LOCK_JS = """<script>(function(){if(window.nfSheetLock)return;var y=0,n=0,b=document.body,h=document.documentElement;
/* 뒤 화면 멈추기 — 폰 브라우저는 실제로 html 을 굴리므로 body 에만 overflow:hidden 을 걸면 손가락 스크롤이 뒤로 넘어간다.
   열 때 지금 자리를 기억해 body 를 그 자리에 고정하고, 닫을 때 그 자리로 되돌린다. 창이 겹쳐 열려도 세어서 한 번만 풀린다. */
window.nfSheetLock=function(on){
 if(on){if(n++)return;y=window.scrollY||h.scrollTop||0;b.style.position='fixed';b.style.top=(-y)+'px';b.style.left='0';b.style.right='0';b.style.width='100%';h.style.overflow='hidden';}
 else{if(n&&--n)return;n=0;b.style.position='';b.style.top='';b.style.left='';b.style.right='';b.style.width='';h.style.overflow='';window.scrollTo(0,y);}};})();</script>"""


FX_JS = LOCK_JS + """<script>(function(){
var sh=document.querySelector('[data-fx-sheet]');if(!sh)return;
var fx=+sh.dataset.fx,cost=+sh.dataset.cost,free=+sh.dataset.free,inp=sh.querySelector('[data-fx-q]'),box=sh.querySelector('[data-fx-calc]'),out=sh.querySelector('[data-fx-out]');
function usd(v){return '$'+Math.abs(v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});}
function wonU(v,px){return Math.round(Math.abs(v)).toLocaleString('ko-KR')+'<span style="font-weight:400;font-size:'+(px-1)+'px;"> \uc6d0</span>';}
function won(v){return wonU(v,15);}
function row(a,b,cls){return '<div class="mi-row'+(cls?' '+cls:'')+'"><span>'+a+'</span><span>'+b+'</span></div>';}
function calc(){var q=+String(inp.value).replace(/[,$\\s]/g,'')||0;
 if(q>free){out.innerHTML='—';box.innerHTML=row('바꿀 수 있는 달러보다 많습니다','최대 '+usd(free));return;}
 var g=q*fx,c=g*cost;out.innerHTML=q?wonU(g-c,18):'—';
 box.innerHTML=row('1달러 (마지막 환율)',wonU(fx,15))+row('바꾼 금액',won(g))+row('환전 비용 '+Math.round(cost*100)+'%','− '+won(c));}
function open(){if(sh.parentNode!==document.body)document.body.appendChild(sh);sh.hidden=false;window.nfSheetLock(true);calc();}
function close(){sh.hidden=true;window.nfSheetLock(false);}
inp.addEventListener('input',calc);
sh.querySelectorAll('[data-fx-chip]').forEach(function(ch){ch.addEventListener('click',function(){inp.value=(Math.floor(free*(+ch.dataset.fxChip)*100)/100).toLocaleString('en-US',{maximumFractionDigits:2});calc();});});
document.addEventListener('click',function(e){if(e.target.closest('[data-fx-open]')||e.target.closest('[data-mi-fx-open]'))open();});
sh.querySelector('[data-fx-x]').addEventListener('click',close);
sh.addEventListener('click',function(e){if(e.target===sh)close();});
sh.querySelector('[data-fx-go]').addEventListener('click',function(){close();
 if(!document.querySelector('[data-mi-page]')){alert('목업: 접수되면 미체결에 대기 줄이 생기고, 다음 정산 환율로 바뀝니다.');return;}
 var t=document.createElement('div');t.className='cv-toast is-in ta-c is-multi';t.innerHTML='<span class="tc"><img src="'+(sh.dataset.stk||'')+'" alt="" width="80" height="80" style="width:80px;height:80px;"></span><span class="tt">달러 → 원화 바꾸기를<br>접수했습니다.</span>';
 document.body.appendChild(t);setTimeout(function(){t.classList.add('is-out');setTimeout(function(){t.remove();},250);},1800);});
if(/[?&]fx=1/.test(location.search))window.addEventListener('load',function(){setTimeout(open,300);});
})();</script>"""



def kx_label(px, down=0):
    """`🇰🇷 원화 → 🇺🇸 달러 환전` — fx_label 의 거꾸로 (12-18 사용자: `바꾸기 · 바꿀 수 있는` 대신 `환전`)."""
    return (f'<span style="display:inline-flex;align-items:center;white-space:nowrap;">{flag("kr", px, down)}원화<span style="margin:0 6px;">→</span>'
            f'{flag("us", px, down)}달러 환전</span>')


def kx_sheet(free_krw):
    """`원화 → 달러 바꾸기` 창 (12-18 사용자: 실전처럼 달러를 미리 사 둘 수 있게) — fx_sheet 와 같은 꼴, 방향만 거꾸로.
    답하는 질문 = 원화를 달러로 바꾸면 몇 달러 받나. 환전 비용 1%(FX_COST) · 다음 정산 환율 · 미체결에 대기 줄(취소 가능).
    자동 환전(미국 주식 매수 때 모자란 달러만큼)은 그대로 — 이 창은 미리 바꿔 두고 싶은 사람용. 확인용: 주소 끝 ?kx=1."""
    chips = "".join(f'<a data-kx-chip="{p}">{t}</a>' for p, t in ((0.1, "10%"), (0.25, "25%"), (0.5, "50%"), (1, "최대")))
    head = (f'<div class="mi-rows"><div class="mi-row sum"><span>환전 가능 원화</span><span>{MS.won_html(free_krw, 15, 1)}</span></div></div>')
    when = (f'<div class="mi-when">{CLOCK}<span>다음 정산(장 마감 뒤) 환율로 환전됩니다. 그 전까지 거래 → 미체결에서 취소할 수 있습니다.</span></div>')
    pair = fx_pair("kx", "환전할 원화", "받을 달러 (예상)", "10,000,000", unit="원", mode="numeric")
    body = (f'{head}{pair}'
            f'<div class="mi-chips">{chips}</div>'
            f'<div class="mi-rows mi-calc"><div data-kx-calc></div>{when}</div>')
    return (f'<div class="mi-sheet" data-kx-sheet data-fx="{FX}" data-cost="{FX_COST}" data-free="{free_krw:.0f}" hidden><div>'
            f'<div class="mi-top"><b>{kx_label(20, 1)}</b><a class="mi-x" data-kx-x aria-label="닫기">{X_SVG}</a></div>'
            f'<div class="mi-body">{body}</div>'
            f'<div class="mi-foot"><button class="mi-go" type="button" data-kx-go style="background:#fff;border:1px solid #111;color:#111;">환전하기</button></div></div></div>')


KX_JS = LOCK_JS + """<script>(function(){
var sh=document.querySelector('[data-kx-sheet]');if(!sh)return;
var fx=+sh.dataset.fx,cost=+sh.dataset.cost,free=+sh.dataset.free,inp=sh.querySelector('[data-kx-q]'),box=sh.querySelector('[data-kx-calc]'),out=sh.querySelector('[data-kx-out]');
function usd(v){return '$'+Math.abs(v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});}
function wonU(v,px){return Math.round(Math.abs(v)).toLocaleString('ko-KR')+'<span style="font-weight:400;font-size:'+(px-1)+'px;"> \uc6d0</span>';}
function won(v){return wonU(v,15);}
function row(a,b,cls){return '<div class="mi-row'+(cls?' '+cls:'')+'"><span>'+a+'</span><span>'+b+'</span></div>';}
function calc(){var q=+String(inp.value).replace(/[,원\\s]/g,'')||0;
 if(q>free){out.textContent='—';box.innerHTML=row('환전 가능 원화보다 많습니다','최대 '+won(free));return;}
 var c=q*cost,g=(q-c)/fx;out.textContent=q?usd(g):'—';
 box.innerHTML=row('1달러 (마지막 환율)',wonU(fx,15))+row('환전 비용 '+Math.round(cost*100)+'%','− '+won(c));}
function open(){if(sh.parentNode!==document.body)document.body.appendChild(sh);sh.hidden=false;window.nfSheetLock(true);calc();}
function close(){sh.hidden=true;window.nfSheetLock(false);}
inp.addEventListener('input',calc);
sh.querySelectorAll('[data-kx-chip]').forEach(function(ch){ch.addEventListener('click',function(){inp.value=Math.floor(free*(+ch.dataset.kxChip)).toLocaleString('ko-KR');calc();});});
document.addEventListener('click',function(e){if(e.target.closest('[data-kx-open]'))open();});
sh.querySelector('[data-kx-x]').addEventListener('click',close);
sh.addEventListener('click',function(e){if(e.target===sh)close();});
sh.querySelector('[data-kx-go]').addEventListener('click',function(){close();
 var t=document.createElement('div');t.className='cv-toast is-in ta-c is-multi';t.innerHTML='<span class="tc"><img src="'+(sh.dataset.stk||'')+'" alt="" width="80" height="80" style="width:80px;height:80px;"></span><span class="tt">원화 → 달러 환전을<br>접수했습니다.</span>';
 document.body.appendChild(t);setTimeout(function(){t.classList.add('is-out');setTimeout(function(){t.remove();},250);},1800);});
if(/[?&]kx=1/.test(location.search))window.addEventListener('load',function(){setTimeout(open,300);});
})();</script>"""

def flow_chart():
    """자산 흐름 — 처음 10억 대비 % (월말, 예시) · 비교 = 같은 날 시장(코스피 · S&P 500 반반)."""
    days = ["2026-03-31", "2026-04-30", "2026-05-29", "2026-06-30", "2026-07-31", "2026-08-31", "2026-09-30", "2026-10-30", "2026-11-20"]
    me = [2.1, 5.8, 9.4, 7.2, 12.6, 15.3, 10.8, 4.1, -2.4]
    mk = [1.4, 3.9, 6.1, 5.0, 8.2, 9.7, 6.3, 0.9, -6.8]
    pct = lambda v: f"{v:+.1f}%".replace("-", "−")
    labels = [f"{int(d[5:7])}월" for d in days]
    return dk.trend_card("처음 10억 대비 (%)", labels, [("내 자산", me, dk.CHART_MAIN, "solid"), ("시장 (코스피 · S&P 500 반반)", mk, dk.CHART_CMP, "dash")], pct)


def small_head(text, tip, fold=None, opened=False):
    """작은 제목 = 종목 페이지 그래프 제목 꼴(dk.CHART_TITLE — 앞 ※ · 16 굵게) + ? 툴팁은 글자 끝 (12-16 사용자:
    `올해 낸 수수료 · 세금은?` · `받은 배당은?` · `해마다 성적은?` · 12-17 세금 탭 `올해 낸 비용은?`). 설명은 모두 이 ? 하나에.
    ? 는 MY 의 tips_to_front 가 앞으로 옮기지 않게 주석으로 띄움.
    fold = 제목 오른쪽 끝에 공식 접기 버튼(dk.fold_btn — 증시 전망 `현재 증시는?` 줄과 같은 꼴)을 두고 그 안을 접는다,
    opened = 처음부터 펼친 채 (12-17 사용자 `올해 낸 수수료 · 세금은?`)."""
    head = (f'{dk.CHART_TITLE.replace("display:block;", "display:inline;")}{esc(text.rstrip("?"))}</span><!---->{dk.tip(tip).replace("top:-1px;", "top:0;")}')   # 글자 끝 ? 뺌(툴팁 ? 와 두 개) · 툴팁 1 내림 (12-16 사용자)
    row = f'display:flex;align-items:center;position:relative;margin:24px 0 8px;padding:0 {dk.ALIGN_PX}px;'
    if fold is None:
        return f'<div style="{row}">{head}</div>'
    # 접은 자리 아래 가로 구분선 — 증시 전망 `현재 증시는?` 접는 줄과 같은 꼴 (12-17 사용자)
    return (f'<details data-acc="1"{" open" if opened else ""} style="margin:0 0 8px;border-bottom:1px solid #E2E8F0;">'
            f'<summary style="list-style:none;cursor:pointer;{row}">{head}'
            f'<span style="flex:1 1 auto;"></span>{dk.fold_btn()}</summary>{fold}</details>')


def dot_rows(rows):
    """이름 · 금액 한 줄씩 — 앞 작은 점 · 이름 15 · 금액 16, 줄 사이 구분선 없음(사이 8) · 굵게 없음 (12-16 사용자, `올해 낸 수수료 · 세금은?`).
    rows = [(이름, 원)]. 보조 글은 제목 ? 툴팁에."""
    n_ = len(rows)
    return "".join(f'<span style="{dk.MULTI_ROW}{"" if n_ == 1 else "padding-bottom:4px;" if i == 0 else "padding-top:4px;" if i == n_ - 1 else "padding-top:4px;padding-bottom:4px;"}">'
                   f'<span style="display:flex;align-items:center;gap:7px;min-width:0;font-size:15px;line-height:22px;color:#111;"><span aria-hidden="true" style="flex:none;width:3px;height:3px;border-radius:50%;background:#111;"></span>{esc(n)}</span>'
                   f'<span style="font-size:16px;line-height:24px;white-space:nowrap;">{MS.won_html(round(v), 16)}</span></span>'
                   for i, (n, v) in enumerate(rows))


def tax_tab():
    """세금 탭 — 미국 주식 양도세 계산 줄 (예시: 테슬라 이익 · 애플 손실, 환율 차이가 들어감)."""
    sells = [("테슬라 500주", "매수일 1달러 1,380원 · 매도일 1,340원", 48_620_000),
             ("애플 300주", "매수일 1,372원 · 매도일 1,351원", -12_410_000)]
    net = sum(v for *_, v in sells)
    base = max(net - 2_500_000, 0)
    tax = round(base * 0.22, -3)
    # 12-15 사용자: 머리 카드 글자 굵게 뺌 · 신고 · 정산 줄은 회색 상자 밖 아래 안내 줄(ⓘ) · 아래 설명도 안내 줄
    head = dk.dcard(
        f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;"><span style="font-size:17px;line-height:24px;font-weight:400;color:#111;">올해 예상 양도세</span>'
        f'<span style="font-size:16px;line-height:24px;font-weight:400;color:#111;white-space:nowrap;"><b style="font-weight:700;">{tax:,.0f}</b><span style="font-size:14px;font-weight:400;"> 원</span></span></div>', "neutral")   # 숫자 16 = 세금 탭 기준 (12-17 사용자)
    when = f'<p style="{MS.SMALL}">{dk.INFO_ICON}미국 주식 · 2027년 5월 신고 · 6월 1일 정산 때 지갑에서 빠집니다</p>'
    rows = [(n, sub, f'<span style="font-size:15px;">{MS.updown(v, MS.won_html(v, 15), 15, tri=False)}</span>') for n, sub, v in sells]   # 테슬라 · 애플 줄 금액 = 15 (12-17 사용자)
    f15 = lambda h: f'<span style="font-size:15px;">{h}</span>'   # noqa: E731 — 계산 카드 오른쪽 금액 = 모두 15 (12-17 사용자)
    rows += [("판 이익 · 손실 합계", "올해 1월 ~ 12월에 판 미국 주식", f15(MS.won_html(net, 15))),
             ("기본 공제", "1년 1회", f15("− " + MS.won_html(2_500_000, 15))),
             ("세금 매기는 금액", "", f15(MS.won_html(base, 15))),
             ("세율 22%", "양도소득세 20% + 지방소득세 2%", f15(MS.won_html(tax, 15)))]
    thin = lambda v: f'<span style="font-weight:400;">{v}</span>'   # noqa: E731 — 세금 탭 오른쪽 금액 = 굵게 없음 (12-16 사용자)
    calc = "".join(dk.crow(esc(n), thin(v), esc(sub), first=(i == 0), nowrap=True) for i, (n, sub, v) in enumerate(rows))
    calc = calc.replace("vertical-align:top;", "vertical-align:middle;")   # 이름 옆 보조 글(`기본 공제 | 1년 1회`) = 이름과 세로 가운데 (12-17 사용자)
    calc = calc.replace(f'<span style="display:block;color:{dk.SUB};', f'<span style="display:block;margin-top:3px;color:{dk.SUB};')   # 이름 아래로 내려간 보조 줄(`세율 22%` 아래) = 이름과 3 띄움 (12-17 사용자)
    calc_card = f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{calc}</span></div>'
    note = (f'<p style="{MS.SMALL}">{dk.INFO_ICON}수수료 · 환전 비용은 키움증권 영웅문S# 기본 요율(이벤트 우대 없음) 그대로입니다. 아직 매도하지 않은 종목의 이익 · 손실은 올해 세금에 들어가지 않습니다. 매도 금액과 매수 금액은 각각 그날 환율로 원화로 바꿔 계산합니다.</p>')
    # 올해 낸 비용 = MY 수익 탭 `올해 낸 수수료 · 세금은?` 과 같은 꼴(※ 제목 + 끝 ? · 점 줄 · 이름 15 · 금액 16), 보조 글은 ? 툴팁으로 (12-17 사용자)
    paid = [("매매 수수료", "미국 0.25% · 한국 0.015%", 2_467_000), ("환전 비용", "1달러마다 매매기준율의 1%", 5_210_000),
            ("배당 세금", "미국 15% · 한국 15.4%", 165_000), ("증권거래세", "한국 주식 매도 금액의 0.20% · 올해 매도 없음", 0)]   # 예시 거래 기록(record_tab)으로 계산한 값
    paid_tip = "\n".join(f"· {n} : {sub}" for n, sub, _ in paid)
    paid_card = f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{dot_rows([(n, v) for n, _, v in paid])}</span></div>'
    return dk.section("세금", head + when + calc_card + note + small_head("올해 낸 비용은?", paid_tip, fold=paid_card), one_line=True, tab="세금")


def record_tab(st):
    trades = [("11월 14일", "매도", "애플", "300주 × $231.40", "실적 발표 뒤 아이폰 판매 안내가 낮아져서 정리했다."),
              ("10월 2일", "매수", "SK하이닉스", "50주 × 1,382,000원", "나눠 사기 두 번째."),
              ("9월 2일", "매수", "SK하이닉스", "70주 × 1,418,000원", "HBM 공급 계약 뉴스 뒤 조정 받을 때 나눠 사기로 했다."),
              ("8월 19일", "매도", "테슬라", "500주 × $331.20", "목표로 적어 둔 값에 왔다."),
              ("5월 14일", "배당", "마이크로소프트", "200주 × $0.91 = $182.00 − 세금 15%", ""),
              ("4월 22일", "매수", "마이크로소프트", "200주 × $455.10", "클라우드 성장률이 다시 빨라지는지 보려고 일부만 샀다."),
              ("3월 11일", "매수", "삼성전자", "800주 × 168,000원", "메모리 가격이 바닥을 지났다는 증권사 보고서가 이어졌다."),
              ("3월 5일", "매수", "엔비디아", "1,000주 × $182.40", "데이터센터 매출이 두 분기 연속 예상을 넘었고, 다음 분기 안내도 올렸다.")]
    COL = {"매수": dk.UP, "매도": dk.DOWN, "배당": "#6B7280"}

    def row(i, t):
        d, side, n, amt, why = t
        col = COL[side]
        lab = f'<span style="display:inline-block;margin-right:6px;padding:0 6px;border:1px solid {col};border-radius:4px;color:{col};font-size:13px;line-height:20px;font-weight:700;">{side}</span>'
        why_html = (f'<span style="display:block;margin:4px 0 0;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};white-space:normal;word-break:keep-all;">“{esc(why)}”</span>') if why else ""
        return (f'<span style="display:block;padding:{dk.SEP_GAP - dk.VP - 1}px 12px;{"" if i == 0 else dk.MULTI_SEP}">'
                f'<span style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;"><span style="font-size:16px;line-height:24px;font-weight:700;color:#111;">{lab}{esc(n)}</span>'
                f'<span style="font-size:{dk.TINY};color:{dk.NOTE};white-space:nowrap;">{d}</span></span>'
                f'<span style="display:block;font-size:15px;line-height:22px;color:#333;">{esc(amt)}</span>{why_html}</span>')
    items = [row(i, t) for i, t in enumerate(trades)]
    shown, more = "".join(items[:5]), "".join(items[5:])
    log = dk.fold_card(shown, more, f"거래 {len(trades) - 5}건 더 보기") if more else ""
    years = [("2026년 · 1회차", "3월 2일 ~ 진행 중", -2.4, "시장 −6.8%")]
    yrows = "".join(dk.crow(esc(n), MS.updown(v, pctv(v), 16), esc(f"{sub} · {m}"), first=(i == 0), nowrap=True) for i, (n, sub, v, m) in enumerate(years))
    ycard = f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{yrows}</span></div>'
    return (dk.section("거래 기록은?", log, one_line=True, tab="기록")
            + dk.section("해마다 성적은?", ycard + f'<p style="{MS.SMALL}">12월 31일 정산 때 한 해 수익률 · 낸 세금 · 받은 배당을 한 줄로 남깁니다. 다시 시작한 회차도 지우지 않습니다.</p>', one_line=True, tab="기록"))


def progress(n, goal=100):
    w = round(n / goal * 100)
    return (f'<div style="margin:0 0 8px;padding:14px;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;">'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;"><span style="font-size:17px;line-height:24px;font-weight:700;color:#111;">참가자 {n}명</span>'
            f'<span style="font-size:15px;line-height:22px;color:#333;">{goal}명이 되면 순위가 열립니다</span></div>'
            f'<div style="margin:10px 0 0;height:10px;background:#E2E8F0;border-radius:5px;overflow:hidden;"><div style="width:{w}%;height:100%;background:#111;"></div></div></div>')


def rank_locked():
    """순위 잠김 = 참가자 수 진행 막대 + 아래 안내 줄(ⓘ 작은 글씨, 12-15 사용자: 본문 글씨 X)."""
    what = "".join(f'<div style="padding-left:18px;">· {esc(t)}</div>' for t in (
        "별명 · 회차 · 기간(1개월 · 3개월 · 올해) 수익률",
        "가장 크게 잃은 폭 · 가장 큰 종목 비중 (한 종목에 몰아 1등 한 것이 드러나게)",
        "같은 기간 코스피 · S&P 500 줄이 순위 안에 끼어 있어, 시장보다 잘했는지 바로 보입니다"))
    return dk.section("순위", progress(37)
                      + f'<div style="{MS.SMALL}word-break:keep-all;margin:0 0 12px;">{dk.INFO_ICON}참가자 = 체결이 한 번이라도 된 회원입니다. 순위가 열리면 이렇게 보입니다.{what}</div>',
                      one_line=True, tab="순위")


SWITCH = ('<span role="switch" aria-checked="{on}" style="flex:none;position:relative;display:inline-block;width:48px;height:28px;border-radius:14px;background:{bg};">'
          '<span style="position:absolute;top:2px;left:{x}px;width:24px;height:24px;border-radius:12px;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.25);"></span></span>')


def switch(on):
    return SWITCH.format(on="true" if on else "false", bg="#111" if on else "#CBD5E1", x=22 if on else 2)




def disclaim():
    return f'<p style="{MS.SMALL}margin:16px 0 0;">{esc(DISCLAIM)}</p>'


# 다시 시작 확인 창 (팝업 통일 기준: 제목 19/28 · 닫기 테두리 네모 32)
RESET_POP = ("""<style>[data-mi-pop][hidden]{display:none !important;}</style><div data-mi-pop="reset" hidden style="position:fixed;inset:0;z-index:60;background:rgba(15,23,42,.45);display:flex;align-items:center;justify-content:center;padding:16px;overscroll-behavior:contain;touch-action:none;">
<div style="width:100%;max-width:420px;box-sizing:border-box;background:#fff;border-radius:12px;padding:20px;">
<div style="font-size:19px;line-height:28px;font-weight:700;color:#111;">다시 시작할까요?</div>
<div style="font-size:16px;line-height:26px;color:#333;margin:8px 0 36px;word-break:keep-all;">보유 종목 · 현금 · 체결 대기 주문이 지워지고 10억원으로 시작합니다. 지금 회차(1회차 · ▼ 2.4%)는 기록에 남고, 그 회차에 낼 세금은 빠지지 않고 기록으로만 남습니다. 2026년에 남는 다시 시작은 1장입니다.</div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;"><a data-mi-close="1" style="__B1__">취소</a><a data-mi-close="1" style="__B2__">다시 시작</a></div></div></div>""")


def wallet_page(st, held):
    us = [h for h in held if h[0]["m"] == "us"]
    kr = [h for h in held if h[0]["m"] == "kr"]
    body = (dk.cards(wallet_head(held) + hold_rows(us) + hold_rows(kr))
            + f'<div style="display:flex;justify-content:flex-end;margin:-2px 0 12px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">종가 기준 · 1달러 {FX:,.0f}원{dk.tip(DISCLAIM)}</div>'
            + dk.h2("자산", tab="자산")
            + dk.section("체결 대기 주문은?", pending_card(st), one_line=True, tab="자산")
            + dk.section("현금은?", cash_card(), one_line=True, tab="자산")
            + dk.section("자산 흐름은?", flow_chart(), one_line=True, tab="자산")
            + tax_tab() + record_tab(st) + rank_locked()
            + f'<p style="{MS.SMALL}text-align:right;margin:16px 0 0;">모의투자 켜기 · 다시 시작 · 순위 이름은 <a href="mock_invest-mypage.html" style="color:#111;font-weight:700;">내 정보</a>에서 바꿉니다.</p>'
            + disclaim())
    write(body, "mock_invest-wallet.html", nav=("b", "wallet"), share=False, tail=RESET_POP.replace("__B1__", MS.WHITE_BTN).replace("__B2__", MS.WHITE_BTN + f"color:{dk.UP};") + BAR_CSS + fx_sheet() + FX_JS)


# ─────────────────────────── 순위 (열린 뒤) ───────────────────────────

NICKS = ["느긋한고래", "분할매수장인", "종가만본다", "반도체덕후", "배당모으기", "차트보는곰", "새벽미장러", "코스피지킴이", "천천히부자", "실적시즌",
         "장기투자자", "가치사냥꾼", "한종목올인", "달러모으기", "조용한황소", "꾸준한거북", "금리읽는밤", "리포트정독", "현금도비중", "꾸준히가자"]


def ranking_page():
    import random
    rnd = random.Random(7)
    people = []
    for i, n in enumerate(NICKS):
        r = round(rnd.uniform(-18, 26) if i else 41.3, 1)
        dd = round(rnd.uniform(4, 30) if i else 38.2, 1)
        top = rnd.choice([18, 22, 27, 31, 35, 42, 55]) if i else 94
        rnd_ = 2 if i in (5, 11) else 1
        people.append((n, rnd_, r, dd, top))
    people.append(("코스피", 0, -8.9, 0, 0))
    people.append(("S&P 500", 0, -4.7, 0, 0))
    people.sort(key=lambda x: -x[2])

    def row(i, rank, p):
        n, rd, r, dd, top = p
        if rd == 0:   # 시장 기준선 줄
            return (f'<span style="{dk.MULTI_ROW}{"" if i == 0 else dk.MULTI_SEP}background:#F8FAFC;">'
                    f'<span style="font-size:15px;line-height:22px;font-weight:700;color:{dk.NOTE};">— 시장 기준선 · {esc(n)}</span>'
                    f'<span style="font-size:15px;">{MS.updown(r, pctv(r), 15)}</span></span>')
        sub = f'{"2회차 · " if rd == 2 else ""}가장 크게 잃은 폭 {dd:.1f}% · 가장 큰 종목 {top}%'
        warn = f' style="color:{dk.UP};font-weight:700;"' if top >= 80 else ""
        sub_html = esc(sub).replace(f"가장 큰 종목 {top}%", f'<span{warn}>가장 큰 종목 {top}%</span>')
        return (f'<span style="{dk.MULTI_ROW}{"" if i == 0 else dk.MULTI_SEP}">'
                f'<span style="display:flex;align-items:flex-start;gap:10px;min-width:0;"><span style="flex:none;width:28px;font-size:16px;line-height:24px;font-weight:800;color:#111;text-align:right;">{rank}</span>'
                f'<span style="min-width:0;"><span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;">{esc(n)}</span>'
                f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};white-space:normal;">{sub_html}</span></span></span>'
                f'<span style="font-size:16px;line-height:24px;font-weight:700;">{MS.updown(r, pctv(r), 16)}</span></span>')
    rows, rank = [], 0
    for i, p in enumerate(people):
        if p[1]:
            rank += 1
        rows.append(row(i, rank, p))
    shown, more = "".join(rows[:5]), "".join(rows[5:])
    lst = dk.fold_card(shown, more, "3,807명 더 보기")
    TABS = "".join(f'<a data-mock="1" style="display:flex;align-items:center;justify-content:center;height:40px;font-size:15px;font-weight:700;{"color:#111;background:#F1F5F9;" if k == "3개월" else "color:#6B7280;background:#fff;"}{"" if j == 0 else "border-left:1px solid #E2E8F0;"}">{k}</a>'
                   for j, k in enumerate(("1개월", "3개월", "올해")))
    seg = f'<div style="display:grid;grid-template-columns:repeat(3,1fr);border:1px solid #E2E8F0;border-radius:8px;overflow:hidden;margin:0 0 10px;">{TABS}</div>'
    me = dk.dcard(f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;"><span style="font-size:17px;line-height:24px;font-weight:700;color:#111;">내 순위 · 공부하는개미</span>'
                  f'<span style="font-size:21px;line-height:28px;font-weight:800;color:#111;">1,204위</span></div>'
                  f'<div style="font-size:15px;line-height:22px;color:#333;margin:4px 0 0;">참가자 3,812명 중 상위 32% · 3개월 {MS.updown(-2.4, "2.4%", 15)}</div>', "neutral")
    body = (f'<p data-seo-lead="1" style="{dk.SEO_LEAD}">가상의 10억원으로 실전 규칙대로 투자한 참가자들의 성적입니다. 수익률과 함께 가장 크게 잃은 폭 · 가장 큰 종목 비중을 나란히 보여 드립니다.</p>'
            + seg + me + lst
            + f'<p style="{MS.SMALL}">순위 = 기간 수익률 · 회차가 바뀐 지 30일이 안 된 참가자는 빠짐 · 매일 장 마감 뒤 갱신. 가장 큰 종목 비중 80% 이상은 빨간 글씨.</p>'
            + disclaim())
    write(body, "mock_invest-ranking.html", label="모의투자 순위", nav=("b", "rank"))


# ─────────────────────────── 시작 (설정) ───────────────────────────

def start_page():
    rules = [("체결", "주문한 뒤 처음 오는 장 마감 종가로 체결됩니다. 장중 체결은 없습니다."),
             ("비용 · 세금", "키움증권 앱 기본 수수료(한국 0.015% · 미국 0.25%) · 환전 비용 1% · 증권거래세 0.20% · 배당 세금 · 미국 주식 양도세(250만원 공제 뒤 22%)를 실전처럼 뗍니다."),
             ("달러", "미국 주식은 달러로 매수하고, 매도 금액은 달러로 남습니다. 환율이 수익과 세금에 들어갑니다."),
             ("다시 시작", "충전은 없습니다. 1년에 2번 10억원으로 다시 시작할 수 있고, 지난 기록은 남습니다."),
             ("순위", "참가자가 100명이 되면 열립니다. 별명과 성적만 보입니다.")]
    out = "".join(dk.crow(esc(n), "", esc(t), first=(i == 0), sub_block=True) for i, (n, t) in enumerate(rules))
    card = f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{out}</span></div>'
    body = (f'<p data-seo-lead="1" style="{dk.SEO_LEAD}">가상의 10억원으로 블로그의 853개 종목을 실전 규칙 그대로 매수 · 매도해 봅니다. 내 생각이 맞았는지, 몇 년 동안 시장보다 잘했는지 기록으로 남습니다.</p>'
            + dk.cards(dk.dcard(f'<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;"><span style="min-width:0;"><span style="display:block;font-size:17px;line-height:24px;font-weight:700;color:#111;">모의투자 켜기</span>'
                                f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">켜면 종목 페이지 아래에 매수 · 매도 줄이 생깁니다</span></span>{switch(False)}</div>', "neutral"))
            + dk.section("어떻게 하나요?", card, one_line=True)
            + f'<a data-mock="1" style="{MS.BTN}margin:16px 0 8px;background:#F97316;border-color:#F97316;color:#fff;">10억원 받고 시작하기</a>'
            + f'<p style="{MS.SMALL}text-align:center;padding-left:0;">댓글과 같은 구글 로그인 · 별명을 씁니다. 매수 이유 한 줄은 본인만 봅니다.</p>'
            + disclaim())
    write(body, "mock_invest-start.html", label="모의투자", nav=("b", "me"))


# ─────────────────────────── 종목 페이지 + 주문 창 ───────────────────────────

BAR_CSS = """<style>
.mi-bar{position:fixed;left:0;right:0;bottom:0;z-index:44;display:flex;justify-content:center;pointer-events:none;}
.mi-bar>div{pointer-events:auto;width:100%;max-width:980px;box-sizing:border-box;background:#fff;border-top:1px solid #E2E8F0;box-shadow:0 -4px 16px rgba(15,23,42,.08);
  display:flex;align-items:center;gap:8px;padding:10px 14px;}
.mi-hold{flex:1 1 auto;min-width:0;}
.mi-hold>b{display:block;font-size:14px;line-height:20px;color:#6B7280;font-weight:700;}
.mi-hold>span{display:block;font-size:15px;line-height:22px;color:#111;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.mi-btn{flex:none;display:inline-flex;align-items:center;justify-content:center;width:84px;height:44px;border-radius:8px;border:0;color:#fff;font:inherit;font-size:16px;line-height:24px;font-weight:700;cursor:pointer;}
.mi-pad{height:72px;}
.mi-sheet{position:fixed;inset:0;z-index:60;background:rgba(15,23,42,.45);display:flex;align-items:flex-end;justify-content:center;overscroll-behavior:contain;touch-action:none;}
.mi-sheet[hidden]{display:none;}
.mi-sheet>div{width:100%;max-width:560px;max-height:88vh;display:flex;flex-direction:column;overflow:hidden;box-sizing:border-box;background:#fff;border-radius:16px 16px 0 0;}
.mi-top{flex:none;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:16px 16px 12px;border-bottom:1px solid #F1F5F9;}
.mi-body{flex:1 1 auto;min-height:0;overflow-y:auto;overscroll-behavior:contain;touch-action:pan-y;-webkit-overflow-scrolling:touch;padding:12px 16px 4px;}
.mi-foot{flex:none;padding:12px 16px calc(12px + env(safe-area-inset-bottom));border-top:1px solid #E2E8F0;background:#fff;}
.mi-row.mi-price{align-items:center;white-space:nowrap;}
.mi-grp>.mi-row:first-child{border-top:1px solid #F1F5F9;}   /* 종목 줄 아래만 선, 묶음 안 줄 사이는 선 없음 */
.mi-grp>.mi-row+.mi-row,.mi-calc .mi-row+.mi-row{border-top:0;padding-top:2px;} .mi-grp>.mi-row:not(:last-child),.mi-calc .mi-row{padding-bottom:2px;}
[data-side=buy] .mi-card{background:#FFF7EE;border-color:#FEE6CA;} [data-side=buy] .mi-card .mi-grp>.mi-row:first-child{border-color:#FEE6CA;}
[data-side=sell] .mi-card{background:#EFF6FF;border-color:#D6E8FE;} [data-side=sell] .mi-card .mi-grp>.mi-row:first-child{border-color:#D6E8FE;}
.mi-rows>.mi-when{margin:8px 0 0;padding:10px 0;background:none;border:0;border-top:1px dashed #CBD5E1;border-radius:0;}   /* 계산 줄과 체결 시각 사이 = 점선 하나 */
.mi-price>.nm{flex:none;} .mi-price>span:last-child{flex:1 1 auto;min-width:0;display:flex;flex-wrap:wrap;justify-content:flex-end;align-items:baseline;}   /* 이름은 자르지 않음 · 자리 모자라면 날짜만 가격 아래 줄로 */
.mi-price .nm span{flex:none;}
.mi-price .nm{display:flex;align-items:center;gap:6px;font-weight:400;min-width:0;color:#111 !important;font-size:16px !important;line-height:24px;}
.mi-price .nm b{overflow:hidden;text-overflow:ellipsis;}
.mi-top b{font-size:19px;line-height:28px;color:#111;flex:1 1 auto;min-width:0;}
.mi-day{flex:none;font-size:14px;line-height:20px;color:#6B7280;white-space:nowrap;}   /* 닫기 버튼 앞 = 가격의 종가 날짜 (12-17 사용자) */
.mi-price .nm [data-mi-side]{font-size:14px !important;}   /* `매수가` · `매도가` = 주문 가능 · 구매 가능 수량 글자 크기 (12-17 사용자) */
.mi-x{flex:none;display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;border:1px solid #E2E8F0;border-radius:8px;background:#fff;color:#111;cursor:pointer;}
.mi-seg{display:grid;grid-template-columns:1fr 1fr;border:1px solid #E2E8F0;border-radius:8px;overflow:hidden;margin:0 0 12px;}
.mi-seg a{display:flex;align-items:center;justify-content:center;height:40px;font-size:15px;line-height:22px;font-weight:700;color:#6B7280;background:#fff;cursor:pointer;}
.mi-seg a+a{border-left:1px solid #E2E8F0;}
.mi-seg a.on-buy{color:#fff;background:%(up)s;} .mi-seg a.on-sell{color:#fff;background:%(down)s;}
.mi-lab{display:block;margin:0 0 4px;padding-left:13px;font-size:14px;line-height:20px;color:#6B7280;}
.mi-inp{display:block;width:100%%;box-sizing:border-box;height:52px;padding:0 12px;border:1px solid #6B7280;border-radius:8px;font-size:18px;line-height:26px;color:#111;background:#fff;}
.mi-chips{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:6px 0 12px;}
.mi-chips a{display:flex;align-items:center;justify-content:center;height:36px;border:1px solid #E2E8F0;border-radius:8px;font-size:14px;line-height:20px;font-weight:700;color:#111;cursor:pointer;}
.mi-rows{border:1px solid #E2E8F0;border-radius:8px;padding:4px 12px;margin:0 0 12px;}
.mi-row{display:flex;justify-content:space-between;align-items:baseline;gap:12px;padding:8px 0;font-size:15px;line-height:22px;color:#333;}
.mi-row+.mi-row{border-top:1px solid #F1F5F9;}
.mi-row span:first-child{color:#6B7280;font-size:14px;}
.mi-row.sum{font-weight:700;color:#111;}
.mi-when{display:flex;gap:6px;align-items:flex-start;margin:0 0 12px;padding:10px 12px;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:8px;font-size:14px;line-height:20px;color:#6B7280;word-break:keep-all;}
.mi-why{margin:0 0 12px;padding:12px;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;font-size:14px;line-height:20px;color:#333;word-break:keep-all;}
.mi-go{display:flex;align-items:center;justify-content:center;width:100%%;height:52px;border:0;border-radius:10px;color:#fff;font:inherit;font-size:17px;line-height:24px;font-weight:700;cursor:pointer;}
[data-mi-side][hidden]{display:none !important;}
@media (max-width:900px){.mi-bar{bottom:calc(71px + env(safe-area-inset-bottom));}}
.mi-fold{flex:none;display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;width:36px;height:36px;margin-left:15px;padding:0;border:1px solid #E2E8F0;border-radius:8px;background:#fff;color:#111;cursor:pointer;}
.mi-hold{text-align:right;}
.mi-mini{position:fixed;right:14px;bottom:14px;z-index:44;display:none;align-items:center;gap:4px;height:40px;padding:0 14px;border:1px solid #E2E8F0;border-radius:20px;background:#fff;
  box-shadow:0 2px 8px rgba(0,0,0,.12);font:inherit;font-size:15px;line-height:22px;font-weight:700;color:#111;cursor:pointer;}
@media (max-width:900px){.mi-mini{bottom:calc(85px + env(safe-area-inset-bottom));}}
body.mi-folded .mi-bar,body.mi-folded .mi-pad{display:none;}body.mi-folded .mi-mini{display:inline-flex;}
</style>""".replace("%(up)s", dk.UP).replace("%(down)s", dk.DOWN).replace("%%", "%").replace("</style>", MS.WHY_RULES + "</style>", 1)

X_SVG = '<svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8"/></svg>'
CLOCK = '<svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true" style="flex:none;margin-top:2px;"><circle cx="8" cy="8" r="6.2"/><path d="M8 4.6V8l2.4 1.6"/></svg>'


# 주문 창에서 고르는 이유 갈래 — 성적표가 갈래마다 센다. 매수 = 전망 시나리오 근거 갈래와 같은 말(헌법 제10조), 하나만 고름 · 안 골라도 주문됨
BUY_WHY, SELL_WHY = MS.BUY_WHY, MS.SELL_WHY   # 목록 원본 = mock_my_stocks(보유 종목 편집 칸과 같은 목록)


def whys(names):
    return "".join(f'<a role="button" aria-pressed="false" data-mi-why="1">{esc(n)}</a>' for n in names)


def order_sheet(s, held_q, avg, bought_day, why):
    m, c = s["m"], s["p"]["c"]
    cur = (lambda v: esc(usd(v))) if m == "us" else (lambda v: MS.won_html(v, 15, 1))   # 줄 값 15 · `원` 14
    pend_sell = 300 if s["s"] == "005930.KS" else 0
    can_sell = held_q - pend_sell
    cash = CASH_USD + CASH_KRW / FX / (1 + FX_COST) if m == "us" else CASH_KRW
    max_buy = int(cash / (c * LOCK[m] * (1 + FEE[m])))
    avail = (f'{esc(usd(CASH_USD))} + 원화 {MS.won_html(CASH_KRW, 15, 1)}' if m == "us" else MS.won_html(CASH_KRW, 15, 1))
    data = (f'data-c="{c}" data-m="{m}" data-fee="{FEE[m]}" data-lock="{LOCK[m]}" data-fx="{FX}" data-usd="{CASH_USD}" '
            f'data-avg="{avg}" data-maxbuy="{max_buy}" data-maxsell="{can_sell}"')
    chips = "".join(f'<a data-mi-chip="{p}">{t}</a>' for p, t in ((0.1, "10%"), (0.25, "25%"), (0.5, "50%"), (1, "최대")))
    when = f'<div class="mi-when">{CLOCK}<span>{FILL[m]} 그 전까지 지갑에서 취소할 수 있습니다.</span></div>'
    # 첫 카드 = 종목 줄(왼쪽 로고 · 종목명 | 매수가, 오른쪽 가격 · 날짜) + 주문 가능 · 구매 가능 수량 (매도 = 보유 · 매도 대기 · 판매 가능 수량)
    # 숫자만 17(목록 15 에서 두 단계 위) · 단위 원 · $ 는 15 그대로
    _n = f"{c:,.2f}" if m == "us" else f"{c:,.0f}"
    price_num = (f'<span style="font-size:15px;color:#111;">$</span><span style="font-size:17px;line-height:24px;color:#111;">{_n}</span>' if m == "us"
                 else f'<span style="font-size:17px;line-height:24px;color:#111;">{_n}</span><span style="font-size:15px;color:#111;"> 원</span>')
    head = (f'<div class="mi-row mi-price">'
            f'<span class="nm">{dk.ticker_logo(s["s"], 22).replace("vertical-align:-4px;", "vertical-align:0;").replace("margin-right:6px;", "flex:none;")}<b>{esc(s["n"])}</b>'
            f'<span data-mi-side="buy">매수가</span><span data-mi-side="sell" hidden>매도가</span></span>'
            f'<span><b style="color:#111;">{price_num}</b></span></div>')
    info = (f'<div class="mi-grp" data-mi-side="buy"><div class="mi-row"><span>주문 가능</span><span>{avail}</span></div>'
            f'<div class="mi-row"><span>구매 가능 수량</span><span>최대 {max_buy:,}주</span></div></div>'
            f'<div class="mi-grp" data-mi-side="sell" hidden><div class="mi-row"><span>보유</span><span>{held_q:,}주 · 평균 {cur(avg)}</span></div>'
            + (f'<div class="mi-row"><span>매도 대기</span><span>{pend_sell:,}주</span></div>' if pend_sell else "")
            + f'<div class="mi-row"><span>판매 가능 수량</span><span>{can_sell:,}주</span></div></div>')
    price = f'<div class="mi-rows mi-card">{head}{info}</div>'   # 매수 = 상승 카드 색 · 매도 = 하락 카드 색 (탭 따라 바뀜)
    # 계산 카드 = 예상 금액 · 수수료(뒤에 ? 툴팁 = 수수료 · 유의 사항) · 필요한 금액 … + 맨 아래 체결 시각 줄
    buy = (f'<div data-mi-side="buy">'
           f'<label class="mi-lab">수량 (주)</label><input class="mi-inp" data-mi-q="buy" inputmode="numeric" value="{500 if m == "us" else 100}">'
           f'<div class="mi-chips" data-mi-for="buy">{chips}</div>'
           f'<div class="mi-rows mi-calc"><div data-mi-calc="buy"></div>{when}</div>'
           f'<label class="mi-lab">매수 이유 (선택)</label><div class="mi-whys" data-mi-whys="buy">{whys(BUY_WHY)}</div>'
           f'<label class="mi-lab">매수 이유 메모 (선택 · 본인만 봄 · 매도할 때 다시 보여 드립니다)</label>'
           f'<input class="mi-inp" style="font-size:16px;margin:0 0 12px;" maxlength="100" placeholder="예: 다음 실적 발표 전까지 들고 간다"></div>')
    why_box = (f'<div class="mi-why"><b>{esc(bought_day)} 매수할 때 적은 이유</b><br>“{esc(why)}”</div>') if why else ""
    sell = (f'<div data-mi-side="sell" hidden>'
            f'<label class="mi-lab">수량 (주)</label><input class="mi-inp" data-mi-q="sell" inputmode="numeric" value="{500 if m == "kr" else 400}">'
            f'<div class="mi-chips" data-mi-for="sell">{chips}</div>'
            f'<div class="mi-rows mi-calc"><div data-mi-calc="sell"></div>{when}</div>'
            f'{why_box}'
            f'<label class="mi-lab">매도 이유 (선택)</label><div class="mi-whys" data-mi-whys="sell">{whys(SELL_WHY)}</div>'
            f'<label class="mi-lab">매도 이유 메모 (선택 · 본인만 봄)</label>'
            f'<input class="mi-inp" style="font-size:16px;margin:0 0 12px;" maxlength="100" placeholder="예: 적어 둔 이유가 더는 맞지 않는다"></div>')
    note = dk.tip("수수료 · 환전 비용 = 키움증권 영웅문S# 기본 요율(이벤트 우대 없음).\n" + DISCLAIM).replace("margin:0 3px", "margin:0 0 0 4px", 1).replace('"', "&quot;")
    foot = (f'<div class="mi-foot">'
            f'<button class="mi-go" type="button" data-mi-side="buy" data-mi-go="buy" style="background:{dk.UP};">매수 주문</button>'
            f'<button class="mi-go" type="button" data-mi-side="sell" data-mi-go="sell" style="background:{dk.DOWN};" hidden>매도 주문</button></div>')
    data += f' data-feetip="{note}"'
    return (f'<div class="mi-sheet" data-mi-sheet {data} hidden><div>'
            f'<div class="mi-top"><b>{esc(s["n"])} · 모의투자</b>'
            f'<span class="mi-day">{day_label(s)}</span><a class="mi-x" data-mi-x aria-label="닫기">{X_SVG}</a></div>'
            f'<div class="mi-body"><div class="mi-seg"><a data-mi-tab="buy">매수</a><a data-mi-tab="sell">매도</a></div>'
            f'{price}{buy}{sell}</div>{foot}</div></div>')


ORDER_JS = LOCK_JS + """<script>(function(){
var sh=document.querySelector('[data-mi-sheet]');if(!sh)return;
var c=+sh.dataset.c,m=sh.dataset.m,fee=+sh.dataset.fee,lock=+sh.dataset.lock,fx=+sh.dataset.fx,usd=+sh.dataset.usd,avg=+sh.dataset.avg;
var MAX={buy:+sh.dataset.maxbuy,sell:+sh.dataset.maxsell};
function wonU(v,px){return Math.round(Math.abs(v)).toLocaleString('ko-KR')+'<span style="font-weight:400;font-size:'+(px-1)+'px;"> \uc6d0</span>';}
function won(v){return wonU(v,15);}
function money(v){return m==='us'?'$'+Math.abs(v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2}):won(v);}
var FT=sh.dataset.feetip||'';
function row(a,b,cls){return '<div class="mi-row'+(cls?' '+cls:'')+'"><span>'+a+'</span><span>'+b+'</span></div>';}
function calc(side){var q=Math.floor(+String(sh.querySelector('[data-mi-q='+side+']').value).replace(/,/g,''))||0;var box=sh.querySelector('[data-mi-calc='+side+']');
 var amt=q*c,f=amt*fee,h='';
 if(q>MAX[side]){box.innerHTML=row('수량이 많습니다','최대 '+MAX[side].toLocaleString('ko-KR')+'주');return;}
 if(side==='buy'){h+=row('예상 금액 (마지막 종가 기준)',money(amt))+row('수수료 '+(fee*100).toFixed(m==='us'?2:3)+'%'+FT,money(f));
   var lk=amt*lock*(1+fee);h+=row('주문에 필요한 금액 (종가 +'+Math.round((lock-1)*100)+'% 여유)',money(lk),'sum');
   if(m==='us'){var need=Math.max(lk-usd,0);h+=row('원화에서 자동 환전',need>0?'약 '+won(need*fx*1.01)+' (1달러 '+wonU(fx,15)+' + 환전 비용 1%)':'없음 (달러로 충분)');}}
 else{var tax=m==='kr'?amt*0.002:0;h+=row('예상 금액 (마지막 종가 기준)',money(amt))+row('수수료 '+(fee*100).toFixed(m==='us'?2:3)+'%'+FT,'− '+money(f));
   if(m==='kr')h+=row('증권거래세 0.20%','− '+money(tax));
   h+=row('받을 금액 (예상)',money(amt-f-tax),'sum');var g=(c-avg)*q-f-tax;
   h+=row('수익 (예상)','<span style="color:'+(g>=0?'#d93025':'#1a73e8')+';">'+(g>=0?'+':'−')+money(g)+'</span>');
   if(m==='us')h+=row('SEC 수수료','없음 (키움 기준)');
   if(m==='us')h+=row('양도세','올해 판 이익 · 손실에 더해져 내년 5월 22%');}   /* 한국 = 양도세 없음 → 줄을 안 보인다 */
 box.innerHTML=h;}
function tab(side){sh.setAttribute('data-side',side);sh.querySelectorAll('[data-mi-tab]').forEach(function(t){t.className=t.dataset.miTab===side?'on-'+side:'';});
 sh.querySelectorAll('[data-mi-side]').forEach(function(x){x.hidden=x.dataset.miSide!==side;});calc(side);}
sh.querySelectorAll('[data-mi-tab]').forEach(function(t){t.addEventListener('click',function(){tab(t.dataset.miTab);});});
sh.addEventListener('click',function(e){var a=e.target.closest('[data-mi-why]');if(!a)return;var on=a.getAttribute('aria-pressed')==='true';
 a.parentNode.querySelectorAll('[data-mi-why]').forEach(function(x){x.setAttribute('aria-pressed','false');});a.setAttribute('aria-pressed',on?'false':'true');});
sh.querySelectorAll('[data-mi-q]').forEach(function(i){i.addEventListener('input',function(){calc(i.dataset.miQ);});});
sh.querySelectorAll('[data-mi-chip]').forEach(function(ch){ch.addEventListener('click',function(){var side=ch.parentNode.dataset.miFor;
 sh.querySelector('[data-mi-q='+side+']').value=Math.max(1,Math.floor(MAX[side]*(+ch.dataset.miChip)));calc(side);});});
/* 뒤 화면 멈추기 = window.nfSheetLock 을 그대로 부른다 — `lock` 이라는 이름은 위에서 종가 여유 배수(dataset.lock)가 이미 쓰고 있어 함수로 감싸면 그 값에 덮여 오류가 난다 */
function close(){sh.hidden=true;window.nfSheetLock(false);}
document.querySelectorAll('[data-mi-open]').forEach(function(b){b.addEventListener('click',function(){sh.hidden=false;window.nfSheetLock(true);tab(b.dataset.miOpen);});});
sh.querySelector('[data-mi-x]').addEventListener('click',close);
sh.addEventListener('click',function(e){if(e.target===sh)close();});
sh.querySelectorAll('[data-mi-go]').forEach(function(b){b.addEventListener('click',function(){alert('목업: 주문이 접수되면 지갑의 체결 대기 주문에 들어갑니다.');});});
sh.addEventListener('click',function(e){var ic=e.target.closest&&e.target.closest('[data-tip]');if(!ic||!sh.contains(ic))return;e.stopPropagation();
 var pop=document.createElement('div');pop.className='rt-pop';
 pop.innerHTML='<div class="rt-pop-box" role="dialog" aria-modal="true"><div class="rt-pop-head"><div class="rt-pop-title"></div><button type="button" class="rt-pop-close" aria-label="닫기">×</button></div><div class="rt-pop-body"></div></div>';
 pop.querySelector('.rt-pop-title').textContent='수수료 · 유의 사항';
 var body=pop.querySelector('.rt-pop-body');ic.getAttribute('data-tip').split(/\\n/).forEach(function(t){var d=document.createElement('div');d.textContent=t;body.appendChild(d);});
 pop.addEventListener('click',function(ev){if(ev.target===pop||ev.target.className==='rt-pop-close')pop.remove();});document.body.appendChild(pop);});
var demo=document.body.getAttribute('data-mi-demo');if(demo){sh.hidden=false;window.nfSheetLock(true);tab(demo);}
})();</script>"""


def stock_page(base, out, s, hold, demo):
    q, avg, day, why = hold
    c = s["p"]["c"]
    g = (c - avg) / avg * 100
    hold_txt = f'보유 {q:,}주 · '   # 평균 매수가는 매도 창에 — 폰 폭에서 수익률이 잘리지 않게   # `보유` = 모의투자 계좌에 든 수량(실제 보유 종목과 다름, 12-15 사용자 `1000주는 뭐지?`)
    down = '<svg viewBox="0 0 16 16" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 6l4 4 4-4"/></svg>'
    up = '<svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 10l4-4 4 4"/></svg>'
    # 접기 = 왼쪽 ⌄ → 줄이 사라지고 오른쪽 아래 작은 `모의투자 ⌃` 단추만 남음 → 누르면 다시 펼침. 이 브라우저가 기억(모든 종목 페이지 같이), 끄기는 모의투자 설정 (12-15 사용자)
    # 줄 순서 = 왼쪽 매수 · 매도 → 오른쪽 보유 글(오른쪽 맞춤) → 맨 오른쪽 접기 (12-15 사용자)
    bar = (f'<div class="mi-pad"></div><div class="mi-bar"><div>'
           f'<button class="mi-btn" type="button" data-mi-open="buy" style="background:{dk.UP};">매수</button>'
           f'<button class="mi-btn" type="button" data-mi-open="sell" style="background:{dk.DOWN};">매도</button>'
           f'<span class="mi-hold"><b>모의투자</b>'
           f'<span>{esc(hold_txt)}{MS.updown(g, pctv(g), 15)}</span></span>'
           f'<button class="mi-fold" type="button" data-mi-fold="1" aria-label="모의투자 줄 접기">{down}</button></div></div>'
           f'<button class="mi-mini" type="button" data-mi-unfold="1" aria-label="모의투자 줄 펼치기">모의투자{up}</button>'
           "<script>(function(){var K='nf-mi-fold',b=document.body;try{if(localStorage.getItem(K)==='1')b.classList.add('mi-folded');}catch(e){}"
           "document.addEventListener('click',function(e){var f=e.target.closest('[data-mi-fold]'),u=e.target.closest('[data-mi-unfold]');if(!f&&!u)return;"
           "b.classList.toggle('mi-folded',!!f);try{localStorage.setItem(K,f?'1':'0');}catch(e){}});})();</script>")
    page = open(base, encoding="utf-8").read()
    page = re.sub(r"<body", f'<body data-mi-demo="{demo}"', page, count=1)
    # `오늘` 탭 끝 = 회원 매수 가격대(가격대별 사람 수 — MY 투자 분석의 같은 칸, 12-19). 누구나 보고, 내 매수가 라벨은 가진 사람에게만
    band = dk.section("회원 매수 가격대", '<div data-cards="1" style="margin:0 0 8px;">' + MS.band_pane(s, avg)[0] + '</div>', tab="오늘", one_line=True)
    cut = page.find('<h2 data-tab="매수의견"') if s["m"] == "us" else -1
    if cut < 0:   # 한국 종목 페이지 = 둘째 탭 머리 앞
        tabs = [m for m in re.finditer(r'<h2 data-tab="([^"]*)"', page)]
        nxt = next((m for m in tabs if m.group(1) != tabs[0].group(1)), None) if tabs else None
        cut = nxt.start() if nxt else -1
    if cut >= 0:
        page = page[:cut] + band + page[cut:]
    page = page.replace("</body>", BAR_CSS + bar + order_sheet(s, q, avg, day, why) + ORDER_JS + nav_html("a", "stock", unread=True) + "</body>", 1)
    open(os.path.join(OUT, out), "w", encoding="utf-8").write(page)
    print(f"[모의투자] {out}")


# ─────────────────────────── 공통 ───────────────────────────

POP_JS = ("<script>(function(){document.querySelectorAll('[data-mock]').forEach(function(e){e.addEventListener('click',function(ev){ev.preventDefault();});});"
          "document.querySelectorAll('[data-mi-open]').forEach(function(b){b.addEventListener('click',function(){var p=document.querySelector('[data-mi-pop='+b.getAttribute('data-mi-open')+']');if(p){p.hidden=false;window.nfSheetLock(true);}});});"
          "document.querySelectorAll('[data-mi-close]').forEach(function(b){b.addEventListener('click',function(){b.closest('[data-mi-pop]').hidden=true;window.nfSheetLock(false);});});})();</script>")   # 팝업이 열린 동안 뒤 화면 멈춤 (테마 nfSheetLock)


# ─────────────────────────── 하단 메뉴 두 줄 + 토글 · 내 사진 → 내 정보 ───────────────────────────
# (키움 영웅문S# 캡처): 하단 메뉴가 많아지니 오른쪽 토글로 5칸씩 바꿔 보기.
#   첫 줄 = 지금 5칸 그대로(홈 · 증시 리포트 · 종목 · 증시 전망 · 인물 발언) · 둘째 줄 = 지갑 · 알림 · 보유 종목 · 순위 · 내 정보
#   토글 = 로그인 뒤에만 보인다(로그인 전 동작 안 되는 버튼은 노출 안 함, 2026-10-13 규칙) · 고른 줄은 이 브라우저에만 기억
#   (12-15 사용자: 빨간 점 폐지 — 알림은 모의투자 알림 탭 안에서만)
ICON = {
    "wallet": "<rect x='3.5' y='6' width='17' height='13' rx='2.5'/><path d='M3.5 9.5h13a4 4 0 0 1 4 4'/><path d='M6 6l9-2.5 1.2 2.5'/><circle cx='16.5' cy='13.5' r='1.1'/>",
    "bell": "<path d='M6.5 16.5V11a5.5 5.5 0 0 1 11 0v5.5l1.5 1.5H5z'/><path d='M10 20.5a2.2 2.2 0 0 0 4 0'/>",
    "hold": "<rect x='3.5' y='7.5' width='17' height='12' rx='2'/><path d='M9 7.5V5.5a1.5 1.5 0 0 1 1.5-1.5h3A1.5 1.5 0 0 1 15 5.5v2'/><path d='M3.5 12.5h17'/>",
    "rank": "<path d='M8.5 20h7'/><path d='M12 16.5V20'/><path d='M7.5 4h9v5a4.5 4.5 0 0 1-9 0z'/><path d='M7.5 6H5a2.5 2.5 0 0 0 2.7 3.5M16.5 6H19a2.5 2.5 0 0 1-2.7 3.5'/>",
    "me": "<circle cx='12' cy='8.5' r='3.5'/><path d='M5 19.5c.9-3.3 3.6-5 7-5s6.1 1.7 7 5'/>",
}
ICON["hot"] = "<path d='M12 21c-3.9 0-6.5-2.6-6.5-6.2 0-3.4 2.4-5.5 3.6-8.3.5 1.7 1.4 2.8 2.6 3.4.3-2.6 1.6-4.9 3.6-6.4-.4 2.6.3 4.4 1.6 6.1 1 1.4 1.6 3 1.6 5.2 0 3.6-2.6 6.2-6.5 6.2z'/>"   # 핫이슈 = 불꽃
ICON["board"] = "<path d='M4 5.5h11a1.5 1.5 0 0 1 1.5 1.5v6A1.5 1.5 0 0 1 15 14.5H9l-3.5 3v-3H4A1.5 1.5 0 0 1 2.5 13V7A1.5 1.5 0 0 1 4 5.5z'/><path d='M19.5 9.5h.5a1.5 1.5 0 0 1 1.5 1.5v6a1.5 1.5 0 0 1-1.5 1.5h-1v2.5L16 18.5h-4.5'/>"   # 토론 = 말풍선 둘
TAB_NEW = [("hot", "핫이슈", "../../issue_store/output/mock_issue_watch.html", 2),
           ("board", "토론", "../../comments/output/mock_board.html", 2)]
SET_B = [("wallet", "지갑", "mock_invest-wallet.html"), ("bell", "알림", "mock_invest-alerts.html"),
         ("hold", "보유 종목", "../../my-stocks/output/mock_my-page.html"), ("rank", "순위", "mock_invest-ranking.html"),
         ("me", "내 정보", "mock_invest-mypage.html")]
NAV_CSS = """<style>
@media (max-width:900px){
 .as-tabbar{grid-template-columns:repeat(6,1fr) !important;}
 .as-tabbar.mi-two[data-set=a]{grid-template-columns:repeat(6,1fr) 52px !important;}
 .as-tabbar.mi-two[data-set=b]{grid-template-columns:repeat(5,1fr) 52px !important;}
 .as-tabbar.mi-two[data-set=a] a[data-set=b],.as-tabbar.mi-two[data-set=b] a[data-set=a]{display:none !important;}
 .as-tabbar a[data-set=b]{position:relative;}
 .mi-dot{position:absolute;top:9px;left:calc(50% + 6px);width:8px;height:8px;border-radius:4px;background:#d93025;box-shadow:0 0 0 2px #fff;}
 .mi-tog{position:relative;display:flex;align-items:center;justify-content:center;margin:12px 0;padding:0;border:0;border-left:1px solid #E2E8F0;background:none;cursor:pointer;-webkit-tap-highlight-color:transparent;}
 .mi-tog i{position:relative;display:block;width:22px;height:38px;box-sizing:border-box;border:2px solid #111;border-radius:11px;}
 .mi-tog i::after{content:'';position:absolute;left:3px;top:3px;width:12px;height:12px;border-radius:6px;background:#111;transition:top .15s;}
 .as-tabbar[data-set=b] .mi-tog i::after{top:19px;}
 .mi-tog .mi-dot{top:-3px;left:auto;right:9px;}
 .as-tabbar[data-set=b] .mi-tog .mi-dot{display:none;}
}
</style>"""


def theme_tabbar():
    """테마(index.html)의 하단 고정 메뉴를 그대로 가져온다 — 목업 틀(write_mock)에는 스타일만 있고 메뉴가 없다. 링크는 같은 화면의 목업으로."""
    t = open(os.path.join(EXP, "..", "index.html"), encoding="utf-8").read()
    i = t.index("<nav aria-label='주요 페이지' class='as-tabbar'>")
    nav = t[i:t.index("</nav>", i) + 6]
    for k, h in (("home", "../../home-split/output/mock_home_kr.html"), ("report", "../../kr-market-report/output/kr_report_mock.html"),
                 ("stock", "../../stock-lists/output/mock_stock-lists-live-kr.html"), ("forecast", "../../issue_store/output/mock_forecast-list-eh.html"),
                 ("people", "../../people-radar/output/radar_mock.html")):
        nav = re.sub(rf"(<a data-tab='{k}' href=')[^']*'", rf"\g<1>{h}'", nav)
    #: 첫 줄 6칸 = 홈 · 리포트 · 종목 · 전망 · 핫이슈 · 토론(인물 발언 뺌 → 전체 메뉴). 6칸 + 토글이면 칸 56(360 폰 51)이라 라벨 줄임
    nav = nav.replace("<span>증시 리포트</span>", "<span>리포트</span>").replace("<span>증시 전망</span>", "<span>전망</span>")
    nav = re.sub(r"\s*<a data-tab='people'.*?</a>", "", nav, flags=re.S)
    extra = "".join(f"<a data-tab='{k}' href='{h}'><svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true' stroke-width='{w}'>{ICON[k]}</svg><span>{t}</span></a>"
                    for k, t, h, w in TAB_NEW)
    return nav.replace("</nav>", extra + "</nav>")


def nav_html(set_, on, unread=True):
    """목업 페이지의 테마 하단 메뉴(.as-tabbar)에 둘째 줄 · 토글을 붙이고, 위쪽 로그인 버튼을 내 사진(→ 내 정보)으로 바꾼다."""
    import json as _j
    b = "".join(f"<a data-set='b' data-tab='{k}' href='{h}'><svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true' stroke-width='2'>{ICON[k]}</svg><span>{t}</span>"
                + ("<b class='mi-dot' aria-label='읽지 않은 알림'></b>" if k == "bell" and unread else "") + "</a>" for k, t, h in SET_B)
    tog = "<button class='mi-tog' type='button' aria-label='하단 메뉴 바꾸기'><i></i>" + ("<b class='mi-dot'></b>" if unread else "") + "</button>"
    js = ("<script>(function(){var nav=document.querySelector('.as-tabbar');if(!nav)return;nav.classList.add('mi-two');"
          "nav.querySelectorAll('a').forEach(function(a){a.setAttribute('data-set','a');});"
          "nav.insertAdjacentHTML('beforeend'," + _j.dumps(b + tog) + ");"
          
          "nav.setAttribute('data-set'," + _j.dumps(set_) + ");"
          "nav.querySelector('.mi-tog').addEventListener('click',function(){var n=nav.getAttribute('data-set')==='a'?'b':'a';nav.setAttribute('data-set',n);try{localStorage.setItem('mi-tabset',n);}catch(e){}});"
          "var on=" + _j.dumps(on) + ";setTimeout(function(){nav.querySelectorAll('a').forEach(function(a){a.classList.toggle('on',a.getAttribute('data-tab')===on);});},0);"
          "var lb=document.querySelector('.as-login-btn');if(lb){var a=document.createElement('a');a.className='as-login-btn';a.href='mock_invest-mypage.html';a.setAttribute('aria-label','내 정보');"
          "a.innerHTML='<span class=\"as-ini\">공</span>';lb.parentNode.replaceChild(a,lb);}"
          "})();</script>")
    return NAV_CSS + theme_tabbar() + js


# ─────────────────────────── 내 정보 (마이 페이지) ───────────────────────────
CHEV = ('<svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="#9CA3AF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none;">'
        '<path d="M6 3.5l4.5 4.5L6 12.5"/></svg>')


def link_rows(rows):
    """줄 전체가 링크(data-row-link) — 이름 · 보조 줄 왼쪽, 값 + › 오른쪽."""
    out = []
    for i, (name, sub, val, href) in enumerate(rows):
        out.append(f'<a href="{href}" style="{dk.MULTI_ROW}{"" if i == 0 else dk.MULTI_SEP}color:inherit;text-decoration:none;white-space:normal;">'
                   f'<span style="min-width:0;"><span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;">{name}</span>'
                   + (f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};word-break:keep-all;">{sub}</span>' if sub else "")
                   + f'</span><span style="flex:none;display:flex;align-items:center;gap:6px;font-size:15px;line-height:22px;color:#333;white-space:nowrap;">{val}{CHEV}</span></a>')
    return f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{"".join(out)}</span></div>'


RANK_OPEN = False   # 회원 순위를 여는 날 True(발행 화면 publish_invest_page.py 의 순위 참가도 이 값) · 순위 공개 전(12-17 사용자) — `내 수익 공개 (순위 참가)` 스위치 · 다시 시작의 순위 문장은 순위가 열리면 보인다
STK = "../../comments/output/stickers/c_{}.webp"   # 캐릭터 컷 = 댓글 스티커 사본(자산 대장)
PROP_ICON = "../../mock-invest/output/img/{}.webp"   # 소품 아이콘 — 원본 = course/icons(자산 대장), 목업 서버는 */output 만 열어 main() 이 여기로 복사 · 그림 저장소에 올린 뒤엔 그 주소


def char_say(key, lines, px=72):
    """캐릭터 + 말풍선 (12-17 사용자: 다시 시작 안내를 캐릭터로) — 왼쪽 캐릭터 · 오른쪽 말풍선(꼬리 = 캐릭터 쪽), 문장은 한 줄씩."""
    body = "".join(f'<span style="display:block;{"" if i == 0 else "margin-top:4px;"}">{esc(t)}</span>' for i, t in enumerate(lines))
    return (f'<div style="display:flex;align-items:flex-end;gap:10px;margin:10px 0 12px;">'
            f'<img src="{STK.format(key)}" alt="" width="{px}" height="{px}" style="flex:none;display:block;width:{px}px;height:{px}px;">'
            f'<div style="position:relative;flex:1 1 auto;min-width:0;background:#fff;border:1px solid #E2E8F0;border-radius:12px;padding:10px 12px;'
            f'font-size:15px;line-height:22px;color:#333;white-space:normal;">'
            f'<span aria-hidden="true" style="position:absolute;left:-6px;bottom:18px;width:10px;height:10px;background:#fff;border-left:1px solid #E2E8F0;border-bottom:1px solid #E2E8F0;transform:rotate(45deg);"></span>'
            f'{body}</div></div>')


def settings_parts():
    """모의투자 설정 — 켜기 스위치 카드(순위가 열리면 `내 수익 공개` 줄도) + 다시 시작 카드. 내 정보 · MY 모의투자 탭이 같이 쓴다."""
    sw = [("모의투자 켜기", "끄면 종목 페이지의 매수 · 매도 줄과 MY 의 모의투자 탭만 숨고, 지갑 · 기록은 남습니다.", switch(True))]
    if RANK_OPEN:
        sw.append(("내 수익 공개 (순위 참가)", "켜면 주문이 서버에 기록되고, 켠 날부터 30일이 지나면 순위에 별명과 성적이 오릅니다. "
                   "끄면 모든 기록이 이 브라우저에만 남고 순위에서 빠집니다.", switch(True)))   # 12-15 사용자: 공개한 회원만 서버 기록(순위 조작 막기) · 안 한 회원은 서버 읽기 · 쓰기 0
    swr = "".join(f'<span style="{dk.MULTI_ROW}{"" if i == 0 else dk.MULTI_SEP}white-space:normal;"><span style="min-width:0;">'
                  f'<span style="display:block;font-size:16px;line-height:24px;font-weight:700;color:#111;">{esc(n)}</span>'
                  f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};word-break:keep-all;">{esc(sub)}</span></span>{x}</span>'
                  for i, (n, sub, x) in enumerate(sw))
    swcard = f'<div data-cards="1" style="margin:0 0 8px;"><span data-grid="2" style="{dk.MULTI}">{swr}</span></div>'
    # 남은 장 = 돈뭉치 그림(12-17 사용자) — 남은 장은 색, 쓴 장은 회색(mi_money_used). 그림 = 자산 대장 `모의투자 아이콘`
    left, total = 2, 2
    money = lambda used: f'<img src="{PROP_ICON.format("mi_money_used" if used else "mi_money")}" alt="" width="40" height="40" style="display:block;width:40px;height:40px;">'   # noqa: E731
    coupon = (f'<span role="img" aria-label="다시 시작 {total}장 중 {left}장 남음" style="display:inline-flex;align-items:center;gap:4px;">'
              + "".join(money(i >= left) for i in range(total)) + '</span>')
    say = ["올해 다시 시작은 2장 남았어요.",
           "해마다 1월 1일에 2장씩 드려요. 남은 장은 다음 해로 넘어가지 않아요.",
           "다시 시작하면 10억원으로 돌아가요. 지금 회차 기록은 1회차로 남아요."]
    if RANK_OPEN:
        say.append("새 회차는 30일이 지나야 순위에 올라요.")
    reset = dk.dcard(
        f'<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;"><span style="font-size:17px;line-height:24px;font-weight:700;color:#111;">다시 시작</span><span>{coupon}</span></div>'
        + char_say("mid_explain", say)
        + f'<a data-mock="1" data-mi-open="reset" style="{MS.WHITE_BTN}width:100%;">10억원으로 다시 시작하기</a>', "neutral")
    return swcard, reset


def mypage(held):
    _, total = totals(held)
    g = (total - START) / START * 100
    prof = dk.cards(dk.dcard(
        '<div style="display:flex;align-items:center;gap:12px;">'
        '<span style="flex:none;display:flex;align-items:center;justify-content:center;width:48px;height:48px;border-radius:24px;background:#94A3B8;color:#fff;font-size:20px;font-weight:700;">공</span>'
        '<span style="min-width:0;flex:1 1 auto;"><span style="display:block;font-size:19px;line-height:28px;font-weight:700;color:#111;">공부하는개미</span>'
        f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">반도체 위주로 천천히 공부하며 투자합니다</span></span>'
        f'<a href="../../comments/output/mock_comments_profile.html" style="{MS.WHITE_BTN}font-size:14px;padding:6px 12px;">프로필</a></div>', "neutral"))
    mine = link_rows([
        ("내 지갑", "모의투자 · 체결 대기 2건", MS.updown(g, pctv(g), 15), "mock_invest-wallet.html"),
        ("알림", "읽지 않은 알림 2개", '<span style="display:inline-flex;align-items:center;justify-content:center;min-width:22px;height:22px;padding:0 6px;box-sizing:border-box;border-radius:11px;background:#d93025;color:#fff;font-size:13px;font-weight:700;">2</span>', "mock_invest-alerts.html"),
        ("보유 종목", "직접 적은 실제 보유 · 5종목", MS.updown(8.4, "8.4%", 15), "../../my-stocks/output/mock_my-page.html"),
        ("모의투자 순위", "참가자 37명 · 100명이 되면 열립니다", "", "mock_invest-ranking.html"),
        ("내가 쓴 댓글", "12개", "", "../../comments/output/mock_comments_profile.html")])
    swcard, reset = settings_parts()
    acct = (f'<a data-mock="1" style="{MS.WHITE_BTN}width:100%;margin:0 0 8px;">로그아웃</a>'
            f'<p style="{MS.SMALL}">구글 계정으로 로그인했습니다. 이름 · 사진은 다른 사람에게 보이지 않고, 별명만 보입니다.</p>'
            f'<p style="{MS.SMALL}text-align:right;margin:12px 0 0;"><a data-mock="1" style="color:{dk.NOTE};text-decoration:underline;">모의투자 그만두고 기록 지우기</a> · '
            f'<a data-mock="1" style="color:{dk.NOTE};text-decoration:underline;">탈퇴하고 모든 내용 지우기</a></p>')
    body = (prof
            + dk.section("내 것", mine, one_line=True)
            + dk.section("모의투자 설정", swcard + reset, one_line=True)
            + dk.section("계정", acct, line=False, one_line=True))   # 바로 아래 버튼 = 구분선 없음(11-28)
    write(body, "mock_invest-mypage.html", label="내 정보", nav=("b", "me"), share=False,
          tail=RESET_POP.replace("__B1__", MS.WHITE_BTN).replace("__B2__", MS.WHITE_BTN + f"color:{dk.UP};"))


# ─────────────────────────── 알림 ───────────────────────────

# 읽지 않은 알림 표시 = 빨간 원 안 흰 N (빨간 점 대신, 12-15 사용자) — 머리 줄 `읽지 않은 알림 n개` 앞과 읽지 않은 줄 앞에 같은 것
NEW_MARK = (f'<span aria-label="읽지 않음" style="flex:none;display:inline-flex;align-items:center;justify-content:center;width:16px;height:16px;border-radius:8px;'
            f'background:{dk.UP};color:#fff;font-size:10px;line-height:16px;font-weight:800;font-family:Inter,Arial,sans-serif;">N</span>')


def alerts_body():
    """알림 = 정산이 회원 지갑 파일에 적는 것(새 요청 0). 읽음 표시는 이 브라우저에만. 보관 = 지갑의 거래 기록에 전부 남고, 알림 목록은 최근 30일."""
    A = [  # (읽음, 날짜 시각, 종류, 제목, 보조)
        (False, "11월 20일 16:05", "배당", "삼성전자 배당이 들어왔습니다", "800주 × 370원 = 296,000원 − 세금 15.4% · 받은 금액 250,416원"),
        (False, "11월 14일 07:05", "체결", "애플 300주 매도가 체결되었습니다", "$231.40 · 정산 금액 $69,246.45 (수수료 0.25%) · 올해 양도세 계산에 들어갑니다"),
        (True, "11월 4일 07:05", "일부 체결", "마이크로소프트 매수가 일부만 체결되었습니다", "100주 중 64주 체결 · 36주는 체결 때 금액이 모자라 취소되었습니다"),
        (True, "10월 2일 16:05", "체결", "SK하이닉스 50주 매수가 체결되었습니다", "1,382,000원 · 수수료 0.015%"),
        (True, "9월 2일 16:05", "체결", "SK하이닉스 70주 매수가 체결되었습니다", "1,418,000원 · 수수료 0.015%"),
        (True, "8월 19일 07:05", "체결", "테슬라 500주 매도가 체결되었습니다", "$331.20 · 정산 금액 $165,186.00"),
        (True, "8월 6일 07:05", "배당", "마이크로소프트 배당이 들어왔습니다", "200주 × $0.91 = $182.00 − 세금 15% · 받은 금액 $154.70"),
    ]
    COL = {"체결": "#111", "일부 체결": dk.WARN, "배당": "#6B7280"}

    def row(i, a):
        read, when, kind, title, sub = a
        dot = ""   # 오른쪽 빨간 점 대신 줄 앞 `N` 표시 (12-15 사용자)
        lab = f'<span style="display:inline-block;margin-right:6px;padding:0 6px;border:1px solid {COL[kind]};border-radius:4px;color:{COL[kind]};font-size:13px;line-height:20px;font-weight:700;">{kind}</span>'
        return (f'<a href="mock_invest-wallet.html" style="display:flex;gap:8px;padding:{dk.SEP_GAP - dk.VP - 1}px 12px;{"" if i == 0 else dk.MULTI_SEP}color:inherit;text-decoration:none;{"" if read else "background:#FFFBF5;"}">'
                f'<span style="min-width:0;flex:1 1 auto;"><span style="display:flex;justify-content:space-between;gap:10px;"><span style="display:inline-flex;align-items:center;gap:6px;">{"" if read else NEW_MARK}{lab}</span>'
                f'<span style="font-size:{dk.TINY};line-height:20px;color:{dk.NOTE};white-space:nowrap;">{when}</span></span>'
                f'<span style="display:block;margin:4px 0 0;font-size:16px;line-height:24px;font-weight:{400 if read else 700};color:#111;word-break:keep-all;">{esc(title)}</span>'
                f'<span style="display:block;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};word-break:keep-all;">{esc(sub)}</span></span>{dot}</a>')
    rows = [row(i, a) for i, a in enumerate(A)]
    lst = dk.fold_card("".join(rows[:5]), "".join(rows[5:]), f"알림 {len(rows) - 5}개 더 보기")
    return (f'<div style="display:flex;justify-content:space-between;align-items:center;margin:0 0 10px;padding-left:{dk.ALIGN_PX}px;">'
            f'<span style="display:inline-flex;align-items:center;gap:6px;font-size:15px;line-height:22px;color:#333;">{NEW_MARK}읽지 않은 알림 2개</span>'
            f'<a data-mock="1" style="{MS.WHITE_BTN}font-size:14px;padding:6px 12px;">모두 읽음</a></div>'
            + lst
            # 알림은 이 탭에서만 — 하단 메뉴 · 탭 빨간 점 없음(체결이 실시간이 아니고 가상의 돈이라 필요 없음 · R2 읽기 0, 12-15 사용자). 설명은 ? 툴팁
            + f'<div style="display:flex;align-items:center;gap:4px;position:relative;padding:6px {dk.ALIGN_PX}px 4px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};">최근 30일 알림'
              + dk.tip("· 체결 · 배당 · 세금 정산 알림은 한국 장 마감 뒤(오후 4시쯤) · 미국 장 마감 뒤(아침 7시쯤) 정산 때 생깁니다.\n"
                       "· 이 화면에서만 보입니다. 휴대전화 알림 · 메뉴의 빨간 점은 없습니다.\n· 모든 기록은 거래 탭에 남습니다.") + '</div>')


def alerts_page():
    body = alerts_body()
    write(body, "mock_invest-alerts.html", label="알림", nav=("b", "bell"), share=False)


NO_SHARE = '<span data-no-share="1" hidden></span>'   # 본인만 보는 화면 = 공유 버튼 없음


def write(body, name, label="모의투자", tail="", nav=("b", ""), share=True):
    path = dk.write_mock(MS.head_label(label) + ("" if share else NO_SHARE) + dk.align_titles(dk.WRAP_OPEN + body + dk.WRAP_CLOSE), os.path.join(OUT, name), label)
    if path:
        pg = open(path, encoding="utf-8").read()
        pg = pg.replace("</body>", MS.MOCK_JS + tail + POP_JS + nav_html(*nav) + "</body>", 1)
        open(path, "w", encoding="utf-8").write(pg)
    print(f"[모의투자] {name}")


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
    for k in ("mi_money", "mi_money_used", "check", "scale", "question", "memo", "p_flag", "p_compass", "p_report"):   # 다시 시작 카드 돈뭉치 · MY 시작 화면 체크 · 저울 · 물음 · 메모 · 깃발 · 나침반 · 꺾은선 문서 아이콘 — 원본에서 목업 출력 폴더로
        shutil.copyfile(os.path.join(EXP, "course", "icons", f"{k}.webp"), os.path.join(OUT, "img", f"{k}.webp"))
    st, held = load()
    hold = {s["s"]: (q, a, d, w) for s, q, a, d, w in held}
    start_page()
    wallet_page(st, held)
    mypage(held)
    alerts_page()
    ranking_page()
    stock_page(os.path.join(EXP, "stock-radar", "output", "mock_NVDA.html"), "mock_invest-nvda.html", st["NVDA"], hold["NVDA"], "buy")
    stock_page(os.path.join(EXP, "kr-stocks", "output", "mock_005930.html"), "mock_invest-005930.html", st["005930.KS"], hold["005930.KS"], "sell")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
