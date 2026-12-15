"""리포트 칼럼 파이썬 틀 초안 목업 — 상태 저장소의 재료 · 후보로 AI 없이 조립해 칼럼 화면으로 그린다.

    python experiments/broker-reports/mock_column_py_frame.py --state <columns-state>/broker-column 2026-12-15:1 2026-12-12:1

- 답 파일을 주면 원인 문장만 그 답으로 바꾼다(파이썬 검사를 통과한 문장만).
- 제목 · 첫 문단 · 결론 · 강조 · 소제목 · 본문 · 만약 칸 = column_draft.py_draft(사실 묶음에서 조립). 그리기 = 자동 발행과 같은 함수(publish_auto.render).
- 결과 = experiments/future-diary/output/mock_column_py_<n>.html
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FD = os.path.join(ROOT, "experiments", "future-diary")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("picks", nargs="+", help="날짜:후보 번호 또는 날짜:후보 번호:원인 문장 답 파일(json — 시험으로 받은 번호 → 문장)")
    a = ap.parse_args()
    sys.path[:0] = [FD, HERE, os.path.join(ROOT, "experiments", "daily-report")]
    os.environ.setdefault("COLUMN_AUTO_PJ", os.path.join(a.state, "published.json"))
    import column_draft as CD
    import publish_auto as PA
    import mock_future_diary as MFD
    import column_check as CC
    MFD.PUBLISH = True
    MFD.RC.IMG_BASE = PA.IMG
    chars = CD.ORDER
    for n, pick in enumerate(a.picks, 1):
        date, k, *ans = pick.split(":", 2)
        answers = json.load(open(ans[0], encoding="utf-8")) if ans else None
        folder = os.path.join(a.state, date)
        mat = json.load(open(os.path.join(folder, "material.json"), encoding="utf-8"))
        cand = json.load(open(os.path.join(folder, "candidates.json"), encoding="utf-8"))["candidates"][int(k) - 1]
        char = chars[(n - 1) % len(chars)]
        d, plan, facts, charts, log, first, last = CD.py_flow(mat, cand, answers=answers)
        md, _ = CD.render_md(d, plan, facts, charts, log, first, last, mat, cand, int(k), char)
        block = CD.gate(d, last, CD.assemble(d, plan, facts, mat, char), facts)
        title, body = PA.render(MFD, md, {"facts": facts, "charts": charts, "plan": plan, "ai": d}, mat)
        errs = CC.check_draft(md)[0] + CC.check_html(body)
        note = (f'<div style="margin:12px {MFD.dk.ALIGN_PX}px 0;padding:6px 10px;border-radius:8px;background:#FEF3C7;color:#92400E;font-size:13px;line-height:19px;font-weight:700;">'
                f'시안 — 파이썬 틀 · {"원인 문장만 풀어 씀(" + log["calls"][-1][1].split(" ·")[0] + " 채택)" if answers else "AI 0"} · 재료 {date} 후보 {k}번 · 검사 {len(block) + len(errs)}개</div>')
        out = os.path.join(FD, "output", f"mock_column_py_{n}.html")
        path = MFD.dk.write_mock(MFD.LOGO_TPL + note + body, out, d["title"])
        if path:
            pg = open(path, encoding="utf-8").read().replace("</body>", MFD.RC.MOCK_HEAD_JS + MFD.HEAD_LOGO_JS + "</body>", 1)
            open(path, "w", encoding="utf-8").write(pg)
        print(f"[파이썬 틀] {d['title']} · 막힘 {block + errs} → {out}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
