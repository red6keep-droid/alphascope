"""기사 고르기 기준 비교 목업 — 한국 · 미국 같은 날 아침 회차 하나씩에 지금 기준 · 새 기준을 적용해 표로.

지금 기준(수집기 News-text worker/write.py): 독립 출처 두 곳 이상인 사건만 → 출처 수 순.
새 기준(12-13): ① 우리 종목(블로그 종목 목록 kr 351 · us 518)이 붙은 사건 → ② 그 종목의 공시(회차 앞 3일 안) → ③ 보도 곳 수
              (미국은 + 방송 채널 수). 문턱 = 우리 종목 + (두 곳 이상 보도 · 공시 · 방송 중 하나) — 공시 · 방송도 독립 출처로 센다.

재료(읽기만):
- 사건 = 상태 저장소 kr-facts 브랜치 kr/raw/facts/{실행}-1.json.gz (수집기 facts 원본, 미국 문서는 market "us")
- 종목 목록 = alpha-scope.pages.dev/{kr,us}/_lists.json
- 공시 = OpenDART 목록(news_material.year_list) · SEC EDGAR 제출 목록(news_material_us.filings)
- 방송(미국) = 상태 저장소 media-state 의 issues/2026.jsonl — 회차 앞 36시간, 종목 기호가 겹치는 채널 수(종목 없는 사건은 같은 분류 채널 수)
AI 0 · 블로그 쓰기 0, 로컬 HTML 만.

    .venv/bin/python experiments/news-posts/mock_pick_compare.py
"""
import datetime
import gzip
import html as H
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE)
import news_material as NK  # noqa: E402
import news_material_us as NU  # noqa: E402

RUNS = {"kr": "49031732215", "us": "49025691051"}   # 12-13 07:00 한국 회차 · 12-13 06:00 미국 회차(같은 날 아침)
WRITTEN_KR = {"hanjin-kal-largest-shareholder-return", "us-fed-rate-hike-outlook"}   # 12-13 09:50 발행 회차에 실제로 나간 두 편
DISC_BACK = 3
US_FORMS = re.compile(r"^(8-K|NT 10-[QK]|10-[QK]|S-3|424B\d)$")
KST = datetime.timezone(datetime.timedelta(hours=9))
OUT = os.path.join(HERE, "output", "mock_pick_compare.html")


def _env():
    p = os.path.join(ROOT, ".env")
    if os.path.exists(p):
        for ln in open(p, encoding="utf-8"):
            m = re.match(r"\s*([A-Z_]+)\s*=\s*(.*)\s*$", ln)
            if m and m.group(1) not in os.environ:
                os.environ[m.group(1)] = m.group(2).strip().strip('"').strip("'")


def git_show(ref):
    return subprocess.run(["git", "-C", ROOT, "show", ref], capture_output=True, check=True).stdout


def run_doc(run):
    d = json.loads(gzip.decompress(git_show(f"state/kr-facts:kr/raw/facts/{run}-1.json.gz")))
    return d[0] if isinstance(d, list) else d


def lists(mk):
    import requests
    return {r["t"]: r for r in requests.get(f"https://alpha-scope.pages.dev/{mk}/_lists.json", timeout=30).json()["rows"]}


def media(at):
    rows = [json.loads(ln) for ln in git_show("state/media-state:experiments/media-daily/output/state/records/issues/2026.jsonl").decode().splitlines() if ln.strip()]
    lo = at - datetime.timedelta(hours=36)
    out = []
    for r in rows:
        t = datetime.datetime.fromisoformat(r["published"].replace("Z", "+00:00"))
        if lo <= t <= at:
            out.append(r)
    return out


def disc_kr(code, day):
    corp = NK.corp_code(code)
    if not corp:
        return []
    since = (datetime.date.fromisoformat(day) - datetime.timedelta(days=DISC_BACK)).isoformat()
    return [r for r in NK.year_list(corp, day[:4], day) if r["d"] >= since and NK.TL_RE.search(r["t"]) and not r["t"].startswith("[기재정정")]


_CIK = {}


def disc_us(sym, day):
    if sym not in _CIK:
        _CIK[sym] = NU.cik(sym)
    if not _CIK[sym]:
        return []
    since = (datetime.date.fromisoformat(day) - datetime.timedelta(days=DISC_BACK)).isoformat()
    out = []
    for r in NU.filings(_CIK[sym], since):
        if not US_FORMS.match(r["form"]):
            continue
        items = [i for i in r["items"] if i != "9.01"]
        if r["form"] == "8-K" and not items:
            continue
        out.append({"d": r["d"], "t": r["form"] + (" " + " · ".join(items) if items else "")})
    return out


MARKET_CATS = {"MARKET_STRUCTURE", "RATES_FED", "FX_GLOBAL", "INFLATION", "GROWTH_JOBS", "FISCAL_POLITICS", "CREDIT_BANKS", "TARIFF_TRADE", "GEOPOLITICS"}   # news_render.MARKET_CATS 와 같음

# 관련 공시 = 사건 이름 낱말과 공시 종류가 같은 묶음일 때만. (묶음, 사건 이름 낱말, 한국 공시 이름, 미국 8-K 항목 · 서식)
GROUPS = [
    ("보상 · 임원", r"보상|보수|연봉|임원|경영진|CEO|CFO|사임|선임|복귀|퇴임|대표", r"임원|대표이사", {"5.02"}),
    ("인수 · 지분", r"인수|합병|매각|경영권|지분|최대주주|분할", r"합병|분할|최대주주|타법인주식|주식등의대량보유|양수|양도", {"1.01", "2.01", "5.01"}),
    ("수주 · 계약", r"수주|계약|공급|납품", r"단일판매|공급계약", {"1.01", "1.02"}),
    ("증자 · 발행", r"증자|발행|전환사채|교환사채|신주", r"증자|전환사채|교환사채|신주인수권", {"S-3", "424B"}),
    ("자사주", r"자사주|자기주식|매입|소각", r"자기주식", set()),
    ("실적", r"실적|매출|영업이익|순이익|분기|가이던스", r"영업\(잠정\)실적", {"2.02", "10-Q", "10-K"}),
    ("조사 · 소송", r"조사|소송|기소|소환|제재|규제|과징금|밀수|수사", r"소송|횡령|배임|영업정지", {"NT 10-Q", "NT 10-K", "1.05", "4.02"}),
    ("투자 · 설비", r"투자|공장|설비|증설|데이터센터|생산", r"시설투자|유형자산|투자판단|생산중단", {"8.01"}),
]


def disc_groups(mk, t):
    """공시 한 줄 → 묶음 이름들. 한국 = 보고서 이름, 미국 = `8-K 5.02 · 9.01` / `NT 10-Q` / `424B5`."""
    out = set()
    if mk == "kr":
        for g, _, kr, _ in GROUPS:
            if re.search(kr, t):
                out.add(g)
        return out
    form, *items = t.split(" ", 1)
    keys = set(re.findall(r"\d\.\d\d", items[0])) if items and form == "8-K" else {t if t.startswith("NT") else re.sub(r"\d+$", "", form) if form.startswith("424B") else form}
    for g, _, _, us in GROUPS:
        if keys & us:
            out.add(g)
    return out


def event_groups(name):
    return {g for g, ev, _, _ in GROUPS if re.search(ev, name)}


def judge(mk, doc, ours, med):
    at = datetime.datetime.fromisoformat(doc["createdAt"].replace("Z", "+00:00"))
    day = at.astimezone(KST).date().isoformat() if mk == "kr" else at.date().isoformat()
    rows = []
    for i, e in enumerate(doc["events"]):
        mine = []
        for s in e.get("stocks") or []:
            c = (s.get("code") or "").upper()
            if c in ours and c not in [m[0] for m in mine]:
                mine.append((c, ours[c]["n"]))
        eg = event_groups(e["event"])
        disc, disc_other = [], []
        for c, n in mine:
            for r in (disc_kr(c, day) if mk == "kr" else disc_us(c, day)):
                g = disc_groups(mk, r["t"]) & eg
                (disc if g else disc_other).append((n, r["d"], r["t"], " · ".join(sorted(g))))
        ch, mch = set(), set()
        if mk == "us":
            syms = {c for c, _ in mine}
            if syms:   # 관련 방송 = 같은 종목 + 같은 분류
                ch = {m["channel"] for m in med if syms & {x.upper() for x in m.get("symbols") or []} and m.get("issue") == e.get("cat")}
            if e.get("cat") in MARKET_CATS:
                mch = {m["channel"] for m in med if m.get("issue") == e.get("cat")}
        src = int(e.get("sourceCount") or 0)
        rows.append({"i": i, "event": e["event"], "cat": e.get("cat"), "src": src, "mine": mine, "disc": disc, "disc_other": disc_other,
                     "ch": sorted(ch), "mch": sorted(mch), "post": e.get("post") or "", "market": e.get("cat") in MARKET_CATS})
    for r in rows:
        r["now_ok"] = r["src"] >= 2
        r["lane"] = ""
        if r["mine"] and (r["src"] >= 2 or r["disc"] or r["ch"]):
            r["lane"] = "종목"
        elif r["market"] and r["src"] >= 2:   # 같은 분류 방송 수는 참고만 — 블룸버그 · CNBC 가 거의 모든 분류를 다뤄 문턱이 되지 못함(12-13 첫 계산)
            r["lane"] = "시장"
        r["new_ok"] = bool(r["lane"])
        r["score"] = r["src"] + len(r["ch"])
    # 같은 일 = 같은 종목 + 같은 관련 공시 묶음(공시 없으면 같은 종목 + 같은 분류) → 하나로, 나머지는 `같은 일 n건`
    keep, seen = [], {}
    for r in sorted([r for r in rows if r["new_ok"]], key=lambda r: (-bool(r["disc"]), -r["score"])):
        if r["lane"] == "종목":
            k = (r["mine"][0][0], r["disc"][0][3] if r["disc"] else r["cat"])
            if k in seen:
                seen[k]["same"].append(r["event"])
                r["merged"] = True
                continue
            r["same"] = []
            seen[k] = r
        else:
            k = ("시장", r["event"])
            if k in seen:
                r["merged"] = True
                continue
            seen[k] = r
            r["same"] = []
        keep.append(r)
    now = sorted([r for r in rows if r["now_ok"]], key=lambda r: -r["src"])
    new = [r for r in keep if r["lane"] == "종목"] + sorted([r for r in keep if r["lane"] == "시장"], key=lambda r: -(r["src"] + len(r["mch"])))
    return day, rows, now, new


# ---------------------------------------------------------------- 그리기

def esc(t):
    return H.escape(str(t))


CSS = """
body{margin:0;background:#fff;color:#111;font-family:-apple-system,'Apple SD Gothic Neo','Malgun Gothic',sans-serif;}
main{max-width:760px;margin:0 auto;padding:24px 16px 80px;}
h1{font-size:24px;line-height:34px;margin:0 0 8px;}
h2{font-size:19px;line-height:28px;margin:40px 0 12px;}
p{font-size:16px;line-height:27px;margin:0 0 12px;word-break:keep-all;}
.note{font-size:14px;line-height:22px;color:#6B7280;}
table{width:100%;border-collapse:collapse;font-size:14px;line-height:21px;margin:0 0 12px;}
th,td{border-bottom:1px solid #E2E8F0;padding:8px 6px;text-align:left;vertical-align:top;word-break:keep-all;}
th{background:#F8FAFC;font-weight:700;}
td.n,th.n{text-align:right;white-space:nowrap;}
.box{background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;padding:16px 18px;margin:0 0 12px;}
.pick{background:#FFF7EE;border-color:#FEE6CA;}
.tag{display:inline-block;font-size:12px;line-height:18px;padding:0 6px;border-radius:4px;background:#E2E8F0;color:#334155;margin:0 4px 0 0;}
.ok{color:#B91C1C;font-weight:700;}
details{margin:0 0 12px;}
summary{cursor:pointer;font-size:16px;line-height:27px;font-weight:700;padding:8px 0;}
.wrap{overflow-x:auto;}
"""


def funnel(res):
    def cnt(mk, f):
        return sum(1 for r in res[mk][1] if f(r))
    lines = [
        ("회차 사건 전부", lambda r: True, True),
        ("두 곳 이상 보도 = 지금 기준 통과", lambda r: r["now_ok"], True),
        ("우리 종목이 붙은 사건", lambda r: bool(r["mine"]), True),
        ("　그 가운데 관련 공시 있음", lambda r: bool(r["mine"]) and bool(r["disc"]), True),
        ("　그 가운데 공시는 있으나 사건과 다른 종류", lambda r: bool(r["mine"]) and not r["disc"] and bool(r["disc_other"]), True),
        ("　그 가운데 두 곳 이상 보도", lambda r: bool(r["mine"]) and r["src"] >= 2, True),
        ("　그 가운데 관련 방송 1곳 이상", lambda r: bool(r["mine"]) and bool(r["ch"]), False),
        ("시장 전체 사건 (금리 · 물가 · 증시 · 관세 등)", lambda r: r["market"], True),
        ("새 기준 통과 — 종목 사건", lambda r: r["lane"] == "종목", True),
        ("새 기준 통과 — 시장 사건", lambda r: r["lane"] == "시장", True),
        ("같은 일 묶은 뒤 새 기준 후보", None, True),
    ]
    body = ""
    for t, f, both in lines:
        k = len(res["kr"][3]) if f is None else cnt("kr", f)
        u = len(res["us"][3]) if f is None else cnt("us", f)
        body += f'<tr><td>{esc(t)}</td><td class="n">{k if both else "—"}</td><td class="n">{u}</td></tr>'
    return f'<table><tr><th>단계</th><th class="n">한국</th><th class="n">미국</th></tr>{body}</table>'


def stock_txt(r):
    return " · ".join(n for _, n in r["mine"]) or "—"


def disc_txt(r, other=False):
    rows = r["disc"] or (r["disc_other"] if other else [])
    if not rows:
        return "—"
    tag = "" if r["disc"] else '<span class="note">관련 없음 </span>'
    out = "<br>".join(esc(f"{n} {d[5:].replace('-', '.')} {t}") + (f' <span class="tag">{esc(g)}</span>' if g else "") for n, d, t, g in rows[:2])
    return tag + out + (f"<br>외 {len(rows) - 2}건" if len(rows) > 2 else "")


def ch_txt(r):
    if r["lane"] == "시장" or (r["market"] and not r["mine"]):
        return f'{len(r["mch"])}곳 (분류)' if r["mch"] else "0"
    return f'{len(r["ch"])}곳' if r["ch"] else "0"


def pick_table(mk, rows, mark=None, lane=True):
    if not rows:
        return '<p class="note">고를 사건 없음</p>'
    us = mk == "us"
    head = "<tr>" + ("<th>갈래</th>" if lane else "") + "<th>사건</th><th>우리 종목</th><th>공시</th><th class='n'>보도</th>" + ("<th class='n'>방송</th>" if us else "") + "</tr>"
    body = ""
    for r in rows:
        tag = '<span class="tag">실제 발행</span>' if mark and r["post"] in mark else ""
        same = f'<br><span class="note">같은 일 {len(r["same"])}건 묶음: {esc(" · ".join(x[:18] for x in r["same"][:3]))}{" …" if len(r["same"]) > 3 else ""}</span>' if r.get("same") else ""
        body += ("<tr>" + (f"<td>{r['lane']}</td>" if lane else "") + f"<td>{tag}{esc(r['event'])}{same}</td><td>{esc(stock_txt(r))}</td><td>{disc_txt(r, not lane)}</td><td class='n'>{r['src']}곳</td>"
                 + (f"<td class='n'>{ch_txt(r)}</td>" if us else "") + "</tr>")
    return f'<div class="wrap"><table>{head}{body}</table></div>'


def all_table(mk, rows):
    us = mk == "us"
    rows = sorted(rows, key=lambda r: (-r["new_ok"], -bool(r["mine"]), -r["src"]))
    head = "<tr><th>사건</th><th>우리 종목</th><th>공시</th><th class='n'>보도</th>" + ("<th class='n'>방송</th>" if us else "") + "<th>지금</th><th>새</th></tr>"
    body = "".join(f"<tr><td>{esc(r['event'])}</td><td>{esc(stock_txt(r))}</td><td>{disc_txt(r, True)}</td><td class='n'>{r['src']}곳</td>"
                   + (f"<td class='n'>{ch_txt(r)}</td>" if us else "")
                   + f"<td>{'<span class=ok>○</span>' if r['now_ok'] else ''}</td><td>{('<span class=ok>' + r['lane'] + '</span>' + (' 묶임' if r.get('merged') else '')) if r['new_ok'] else ''}</td></tr>" for r in rows)
    return f'<div class="wrap"><table>{head}{body}</table></div>'


def rule_box():
    g = "".join(f"<tr><td>{esc(n)}</td><td>{esc(ev.replace('|', ' · '))}</td><td>{esc(kr.replace('|', ' · ').replace(chr(92), ''))}</td><td>{esc(' · '.join(sorted(us)) or '—')}</td></tr>" for n, ev, kr, us in GROUPS)
    return ('<div class="box"><p><b>지금 기준</b> (수집기): 두 곳 이상 보도한 사건만 → 보도 곳 수 순.</p>'
            '<p><b>새 기준</b>: 두 갈래로 고른다.<br>'
            '① <b>종목 사건</b> = 우리 종목이 붙고, 다음 셋 중 하나 — 관련 공시 · 두 곳 이상 보도 · (미국) 관련 방송. 순서 = 관련 공시 있음 → 보도 곳 수 + 방송 수.<br>'
            '② <b>시장 사건</b> = 금리 · 물가 · 증시 · 관세 같은 시장 전체 분류이고 두 곳 이상 보도. 미국 방송 수(분류)는 참고로만 보인다.<br>'
            '같은 종목 · 같은 공시 묶음(공시 없으면 같은 분류)인 사건은 한 줄로 묶는다.</p>'
            '<p class="note">관련 공시 = 사건 이름 낱말과 공시 종류가 같은 묶음일 때만. 관련 방송 = 같은 종목 + 방송 분류가 사건 분류와 같을 때만.</p>'
            f'<details><summary>묶음 표</summary><div class="wrap"><table><tr><th>묶음</th><th>사건 이름 낱말</th><th>한국 공시</th><th>미국 공시</th></tr>{g}</table></div></details></div>')


def build(res):
    us_day = res["us"][0]
    p = []
    p.append("<h1>기사 고르기 기준 비교 — 한국 · 미국</h1>")
    p.append(f'<p class="note">한국 = 12-13 07:00 수집기 회차(사건 {len(res["kr"][1])}개) · 미국 = 12-13 06:00 수집기 회차(미국 {us_day[5:].replace("-", ".")} 기준, 사건 {len(res["us"][1])}개). '
             f'공시 = 회차 앞 {DISC_BACK}일 안 · 한국 DART 주가 재료 종류(정정 뺌) · 미국 SEC 8-K(첨부만인 것 뺌) · NT 10-Q · 10-Q · S-3 · 424B (임원 주식 거래 Form 4 뺌). '
             '방송 = 미국 방송 기록에서 회차 앞 36시간. 한국 방송은 지난 기록이 없어 셈하지 않음.</p>')
    p.append(rule_box())
    p.append("<h2>1. 단계별 사건 수</h2>" + funnel(res))
    p.append("<h2>2. 지금 기준이 고르는 사건</h2>")
    p.append("<p><b>한국</b></p>" + pick_table("kr", res["kr"][2], mark=WRITTEN_KR, lane=False))
    p.append("<p><b>미국</b></p>" + pick_table("us", res["us"][2], lane=False))
    p.append("<h2>3. 새 기준이 고르는 사건</h2>")
    p.append("<p><b>한국</b></p>" + pick_table("kr", res["kr"][3], mark=WRITTEN_KR))
    p.append("<p><b>미국</b></p>" + pick_table("us", res["us"][3]))
    p.append("<h2>4. 사건 전부</h2>")
    p.append(f'<details><summary>한국 사건 {len(res["kr"][1])}개</summary>{all_table("kr", res["kr"][1])}</details>')
    p.append(f'<details><summary>미국 사건 {len(res["us"][1])}개</summary>{all_table("us", res["us"][1])}</details>')
    return ('<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>기사 고르기 기준 비교</title><style>{CSS}</style></head><body><main>{"".join(p)}</main></body></html>')


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    _env()
    res = {}
    for mk, run in RUNS.items():
        doc = run_doc(run)
        at = datetime.datetime.fromisoformat(doc["createdAt"].replace("Z", "+00:00"))
        res[mk] = judge(mk, doc, lists(mk), media(at) if mk == "us" else [])
        day, rows, now, new = res[mk]
        print(f"[{mk}] {day} 사건 {len(rows)} · 지금 {len(now)} · 새 {len(new)} · 우리 종목 {sum(bool(r['mine']) for r in rows)} · 관련 공시 {sum(bool(r['disc']) for r in rows)}")
        for r in new:
            print(f"   {r['lane']} {r['src']}곳 방송{len(r['ch']) or len(r['mch'])} {r['event'][:30]} | {','.join(n for _, n in r['mine'])} | {'; '.join(x[2][:20] + '/' + x[3] for x in r['disc'][:2])} | 묶음 {len(r.get('same') or [])}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(build(res))
    print(OUT)


if __name__ == "__main__":
    main()
