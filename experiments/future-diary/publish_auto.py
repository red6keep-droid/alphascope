"""리포트 칼럼 자동 발행 — 상태 저장소 broker-column/<날짜>/draft.md → Blogger 글. 사람 손질 없음(12-12 사용자).

    .venv/bin/python experiments/future-diary/publish_auto.py --state /tmp/columns-state/broker-column [--dry]

- 대상 = state.json runs 가운데 초안이 gate 를 통과했고(ready) 아직 안 낸 회차. 막힌 회차는 까닭만 남기고 내지 않는다.
- 그리기 = mock_future_diary 와 같은 함수(결론 말풍선 · 접기 · 소제목 아이콘 · 종목 링크 · 칼럼 화면 규칙). 그래프 = draft-facts.json charts.
- 검사 = column_check(초안 · 본문). 걸리면 그 회차는 내지 않고 까닭을 state 에 적는다(publish_block).
- 낸 뒤: broker-column/published.json(자동 편 목록 — 공개 저장소에 두지 않음) · records/future/<주소>.json(판정 기록)
  · 홈 카드 columns.json(gh-pages, 손 편과 합쳐) · 칼럼 목록 페이지(/p/columns.html).
- 영문 주소 = column_draft.slug_of(AI 낱말 + 날짜). 결론 말풍선 옆 = 결론 캐릭터 말하기 컷(column_draft.CUT, 그림 서버에 있는 것만 고름).
- 홈 카드 그림 = 미리 만든 소품 아이콘(column_icons.pick — 묶음 · 제목 · 결론 낱말, 64px) · 맞는 아이콘이 없으면 결론 캐릭터 컷(80px).
AI 0. Blogger 쓰기 = 편당 2번(만들기 · 제목 바꾸기) + 목록 페이지 1번.
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
KST = dt.timezone(dt.timedelta(hours=9))
IMG = "https://img.newfact.app/study/"
LABELS = ["Newfact 칼럼"]
ICON = {"주가 상승": "trend", "주가 하락": "trend_down"}   # 구획 범위 끝말 → 소제목 아이콘(공용 dk.ICON_GLYPHS), 그 밖(업종 구획) = bars


def pct0(v):
    return f"{v:+.0f}%".replace("-", "−")   # 칼럼은 소수점 없이(칼럼-규칙 2절 11번)


def charts_html(MFD, fx):
    """draft-facts.json charts → {이름: 그래프 HTML}. 막대 = 한 달 등락(비교 대상 = 지수), 선 = 우리 지표 작년 같은 달 대비(기준선 0)."""
    C, dk = MFD.C, MFD.dk
    idx = fx["facts"].get("지수") or []
    m = re.search(r"한 달 = (.+?) ~ (.+?)(?: ·|$)", idx[0]["기간"]) if idx else None
    out = {}
    for k, c in fx["charts"].items():
        if c["kind"] == "bar":
            cmp_ = [r[0] for r in c["rows"] if len(r) > 2]
            title = f"{c['title']} ({m.group(1)} ~ {m.group(2)}, %)" if m else f"{c['title']} (%)"
            if cmp_:
                title += " · 비교 대상 : " + " · ".join(cmp_)
            out[k] = C.chart_card(title, [(r[0], [r[1]]) for r in c["rows"]], [C.sign_bg], [C.sign_fg], [], fmt=pct0)
        elif c["kind"] == "line":
            labels = [x.split()[0] for x in c["rows"]]
            vals = [int(x.split()[-1].rstrip("%")) for x in c["rows"]]
            name = re.sub(r"\s*\([^)]*\)", "", c["title"].split(",")[0])
            out[k] = dk.trend_card(f"{re.sub(r'[(][^)]*[)]', '', c['title']).strip()} (%)", labels,
                                   [(name, vals, dk.CHART_MAIN, "solid"), (c.get("base") or "작년과 같음", [0] * len(vals), dk.CHART_CMP, "guide")], pct0)
        elif c["kind"] == "level":   # 새 방식(column_essay) — 월별 값 그대로(1년 전 = 100, 또는 %)
            one = any(isinstance(v, float) for v in c["values"])
            out[k] = dk.trend_card(c["title"], c["labels"], [(c["name"], c["values"], dk.CHART_MAIN, "solid")], (lambda v: f"{v:.1f}") if one else (lambda v: f"{v:,.0f}"))
    return {k: v.replace("text-align:right;font-size:10px;", "text-align:right;white-space:nowrap;font-size:10px;") for k, v in out.items()}


def links_of(mat, md, codes=None):
    """종목 이름 링크 — 재료 리포트의 회사 가운데 글에 실제로 나온 것만(종목 페이지가 없으면 link_names 가 건너뜀)."""
    out = {}
    for g in mat.get("groups", []):
        for r in g.get("reports", []):
            code, nm = str(r.get("stock_code") or "")[:6], r.get("stock_name")
            if code.isdigit() and nm and nm in md:
                out.setdefault(code, [nm])
    for code, nm in (codes or {}).items():   # 새 방식 — 리포트가 없는 업종 대표 회사
        if nm in md:
            out.setdefault(code, [nm])
    return out


def render(MFD, md, fx, mat):
    RC, dk = MFD.RC, MFD.dk
    RC.CUR_FILE = "broker-auto"
    md, slots = MFD.solo_verdict(md)
    title, body = RC.render(md, {}, "#", prev_href="#", next_art="", prev_art="")
    body = re.sub(r'<span aria-hidden="true"[^>]*>📖</span>', "", body)
    cs = charts_html(MFD, fx)
    body = re.sub(r"<p[^>]*>\s*\[차트:(\w+)\]\s*</p>", lambda m: f'<div data-col-chart="{m.group(1)}" style="margin:24px 0;">{cs.get(m.group(1), "")}</div>', body)
    body = MFD.put_folds(body)
    scope = {s["id"]: s["업종"] for s in fx["plan"]["sections"]}
    heads = [(sec.get("heading", "").strip().rstrip("."), sec.get("icon") or next((v for e, v in ICON.items() if scope.get(sec.get("id"), "").endswith(e)), "bars"))
             for sec in fx["ai"].get("sections", [])] + [("만약 결론이 다르다면", "range")]
    for text, icon in heads:
        for t in dict.fromkeys([text, html.escape(text, quote=False)]):
            body = body.replace(f"<span>{t}</span></h2>", f"{dk.soft_icon(icon, 30)}<span>{t}</span></h2>", 1)
    body = MFD.soft_links(dk.link_names(MFD.column_polish(body, slots), links_of(mat, md, fx.get("codes"))))
    body = re.sub(r'<span style="flex:none;width:10px;height:10px;border-radius:5px;background:[^"]*;"></span>', "", body)
    body = ('<span data-head-label="칼럼" data-head-logo="칼럼" hidden></span>' + MFD.COL_PAGE + MFD.title_with_art(title, "broker-auto") + body)
    assert "data:image" not in body, "목업 그림(data URI)이 남았다"
    return title, body


def bold_of(title, groups, names=()):
    """홈 카드 굵게 = 제목에 나온 묶음 이름(`주제:` 떼고) 가운데 가장 긴 것,
    없으면 제목에 나온 회사 이름(`과` · `·` 로 바로 이어지면 한 구간, 예: `SK텔레콤과 KT`), 그것도 없으면 쉼표 앞."""
    words = []
    for g in groups:
        w = g.split(":", 1)[-1].split("(")[0].strip()
        words += [w] + [x.strip() for x in w.split("·")]
    hit = [w for w in dict.fromkeys(words) if len(w) >= 2 and w in title]
    if hit:
        return max(hit, key=len)
    spans = sorted({(title.find(n), title.find(n) + len(n)) for n in names if n and n in title})
    if spans:
        a, b = spans[0]
        for s, e in spans[1:]:   # 이름 사이가 `과 ` · `와 ` · `·` · `, ` 처럼 짧게 이어질 때만 한 구간으로
            if s < b:
                b = max(b, e)
            elif title[b:s] in ("과 ", "와 ", "·", ", ", " · ", "과", "와"):
                b = e
            else:
                break
        return title[a:b]
    return title.split(",")[0] if "," in title else ""


def record(run, url, fx, mat, today):
    """판정 기록 — 결론 문장 · 쓴 재료(주가 · 지수 · 지표) · 재료 리포트. 판정 날 = 3개월 뒤(채점 코드는 따로)."""
    f = fx["facts"]
    return {"slug": run["slug"].replace(" ", "-"), "title": run["title"], "kind": "증권사 리포트 칼럼", "condition": run.get("verdict", ""),
            "written": run["done"][:10], "published": today, "judge_on": (dt.date.fromisoformat(today) + dt.timedelta(days=91)).isoformat(),
            "url": url, "char": run["char"], "groups": run["groups"],
            "materials": {"주가": [m for b in f["묶음"] for m in b["주가 등락"]], "지수": f.get("지수", []),
                          "지표": [{k: i[k] for k in ("이름", "마지막 달", "작년 같은 달 대비")} for b in f["묶음"] for i in b["우리 지표"]]},
            "reports": sorted({r["key"] for g in mat["groups"] for r in g["reports"] if r.get("key")}), "since": mat["since"], "until": mat["until"],
            **({"method": "essay", "causes": fx["causes"], "flip": fx["flip"]} if fx.get("method") == "essay" else {})}


def push_state(state_root, msg):
    """상태 저장소에 바로 올린다(Blogger 쓰기 앞 — 실행이 중간에 끊겨도 같은 글을 두 번 내지 않게). git 저장소가 아니면(로컬 시험) 건너뜀."""
    if not os.path.isdir(os.path.join(state_root, ".git")):
        return
    g = ["git", "-C", state_root]
    subprocess.run(g + ["add", "--sparse", "-A", "broker-column", "records"], check=True)
    if subprocess.run(g + ["diff", "--cached", "--quiet"]).returncode == 0:
        return
    subprocess.run(g + ["commit", "-q", "-m", f"{msg} [skip ci]"], check=True)
    for _ in range(3):
        if subprocess.run(g + ["pull", "-q", "--rebase", "origin", "columns-state"]).returncode == 0 and \
                subprocess.run(g + ["push", "-q", "origin", "HEAD:columns-state"]).returncode == 0:
            return
    raise RuntimeError("상태 저장소 올리기 실패 — 발행하지 않음")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True, help="상태 저장소 columns-state 의 broker-column 폴더")
    ap.add_argument("--dry", action="store_true", help="그리기 · 검사만(Blogger · 상태 그대로)")
    ap.add_argument("--date", help="이 회차만(시험 — ready 아니어도 그린다, --dry 와 같이)")
    a = ap.parse_args()
    sys.path[:0] = [HERE, os.path.join(ROOT, "experiments"), os.path.join(ROOT, "experiments", "broker-reports"), os.path.join(ROOT, "experiments", "daily-report")]
    os.environ.setdefault("COLUMN_AUTO_PJ", os.path.join(a.state, "published.json"))
    import mock_future_diary as MFD   # sys.argv 를 줄이므로 인자를 먼저 읽은 뒤에
    import column_check as CC
    import column_index
    import column_icons as CI
    import publish_column as PCOL
    MFD.PUBLISH = True
    MFD.RC.IMG_BASE = IMG
    sp = os.path.join(a.state, "state.json")
    st = json.load(open(sp, encoding="utf-8"))
    if a.date:
        runs = [r for r in st.get("runs", []) if r.get("date") == a.date]
    else:
        runs = [r for r in st.get("runs", []) if r.get("ready") and not r.get("url") and not r.get("publish_block")]
    if not runs:
        print("[auto] 낼 회차 없음")
        return
    apj = os.environ["COLUMN_AUTO_PJ"]
    auto = json.load(open(apj, encoding="utf-8")) if os.path.exists(apj) else {}
    today = dt.datetime.now(KST).date().isoformat()
    done = 0
    for run in runs:
        folder = os.path.join(a.state, run["date"])
        md = open(os.path.join(folder, "draft.md"), encoding="utf-8").read()
        fx = json.load(open(os.path.join(folder, "draft-facts.json"), encoding="utf-8"))
        mat = json.load(open(os.path.join(folder, "material.json"), encoding="utf-8"))
        _t, body = render(MFD, md, fx, mat)
        title = PCOL._title(md)
        errs, notes = CC.check_draft(md)
        errs += CC.check_html(body)
        print(f"[auto] {run['date']} 후보 {run['pick']}번 — 검사 문제 {len(errs)}개" + (f" · {' · '.join(notes)}" if notes else ""))
        for e in errs:
            print("  ✗", e)
        if a.dry:
            os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
            out = os.path.join(HERE, "output", f"publish_auto_{run['date']}.html")
            open(out, "w", encoding="utf-8").write(body)
            print(f"[dry] `{title}` · 주소 이름 `{run.get('slug')}` · 캐릭터 {run.get('char')} · {len(body) // 1024}KB → {out}")
            continue
        if errs:
            run["publish_block"] = errs
            continue
        if run.get("publish_try"):   # 앞 실행이 Blogger 쓰기 중에 끊김 — 글이 이미 있을 수 있어 다시 내지 않는다
            run["publish_block"] = [f"앞 발행 시도({run['publish_try']})가 끝을 못 봄 — 블로그에 글이 있는지 확인"]
            continue
        run["publish_try"] = dt.datetime.now(KST).isoformat(timespec="minutes")
        json.dump(st, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        push_state(os.path.dirname(a.state), f"broker column publish try {run['date']}")
        PCOL._env()
        import publish_blogger as PB
        import share_img
        body = share_img.with_card(body, run["slug"].replace(" ", "-"), title, "column", char=run.get("char"))   # 공유 썸네일
        url = PB.publish(title, body, labels=LABELS, slug_title=run["slug"])
        print(f"[auto] 새 글 → {url}")
        run["url"], run["published"] = url, today
        icon = CI.pick(run["groups"], title + " " + run.get("verdict", ""))   # 홈 카드 그림 = 소품 아이콘(64), 맞는 아이콘이 없으면 결론 캐릭터 컷(80)
        cut = f"col_{icon}.webp" if icon else __import__("column_draft").CUT[run["char"]] + ".webp"
        run["icon"] = icon or ""
        auto[f"auto-{run['date']}-{run['pick']}"] = {"url": url, "title": title, "slug": run["slug"], "published": today, "q": title,
                                                     "bold": bold_of(title, run["groups"], [m["이름"] for b in fx["facts"]["묶음"] for m in b["주가 등락"]]), "img": {"kr": cut, "us": cut}, "char": run["char"],
                                                     **({"size": CI.SIZE} if icon else {}),
                                                     "broker_groups": run["groups"], "lead": run.get("lead", "")}
        rec_dir = os.path.join(os.path.dirname(a.state), "records", "future")
        os.makedirs(rec_dir, exist_ok=True)
        rec = record(run, url, fx, mat, today)
        json.dump(rec, open(os.path.join(rec_dir, rec["slug"] + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump(auto, open(apj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump(st, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        done += 1
    json.dump(st, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if done:
        PCOL.push_home(column_index.all_published())
        subprocess.run([sys.executable, os.path.join(HERE, "render_column_list.py"), "--publish"], env=os.environ)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
