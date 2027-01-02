"""기록 현황 — 기록 대장(비공개 doc/기획/기록-대장.md)의 줄마다 '무엇이 얼마나 · 언제부터 언제까지 쌓였나'를 센다.

    python experiments/record_status.py --mirror <alphascope-state 를 --mirror 로 받은 폴더> [--out FILE] [--kv]

- 언제: 밤 기록 사본 실행(state-backup.yml)이 이미 받은 상태 저장소로 센다 — 매시간 도는 운영 대시보드가 91MB 를 받지 않게.
- 결과: {"made", "items": [{name, asset, where, files, bytes, first, last, n}]} → --kv 면 운영 KV `dash:records` (운영 대시보드 기록 탭이 읽는다).
- 알림은 보내지 않는다 — 화면에 날짜만 보인다.
- 줄 = 기록 대장 1절. 대장에 줄을 더하면 여기 REGISTRY 에도 한 줄(경로 정규식). AI 0 · 수집 0.
"""
import argparse
import datetime
import gzip
import json
import os
import re
import subprocess
import sys

# (이름, 자산, 브랜치, 경로 정규식, 날짜 읽는 법) — 날짜 = name: 파일 이름의 날짜 · line: 줄의 date/day/at/published_at 칸 · keys: json 열쇠가 날짜 · rows: json 한 파일의 rows[] 줄 · gzname: {연}/{월-일}.jsonl.gz · none
REGISTRY = [
    ("미국 시장 그날 상태", "시장 상태", "report-state", r"/history/(\d{4}-\d{2}-\d{2})\.json$", "name"),
    ("미국 시장 판정 · 스냅샷 · 고른 뉴스", "시장 상태", "report-state", r"/records/(verdicts|snapshots|issues)/\d{4}(-\d{2})?\.jsonl$", "line"),
    ("한국 시장 그날 상태", "시장 상태", "kr-state", r"/records/market/\d{4}/(\d{4}-\d{2}-\d{2})\.json$", "name"),
    ("테마 상태 (구성 종목 포함)", "테마 상태", "nvda-state", r"/records/themes/\d{4}(-\d{2})?\.jsonl$", "line"),
    ("돈의 흐름 (업종 · 세부 업종 · ETF 순자산)", "테마 상태", "nvda-state", r"/radar/records/flows/\d{4}(-\d{2})?\.jsonl$", "line"),
    ("Hot Issue 단계 이력", "이슈 단계", "nvda-state", r"/output/state/records/issues/[A-Z_]+\.jsonl$", "line"),
    ("증시 전망 — 날마다 확인", "전망 · 결과", "nvda-state", r"/records/forecasts/EH-[\d-]+\.jsonl$", "line"),
    ("증시 전망 — 가설", "전망", "nvda-state", r"/records/hypotheses/", "none"),
    ("미국 종목 카드 판정 · 의견", "종목", "nvda-state", r"/radar/records/verdicts/\d{4}(-\d{2})?\.jsonl$", "line"),
    ("미국 종목 의견 요약 — 그날 보여 준 신호 · 목표가 · 방송 의견", "종목", "nvda-state", r"/radar/records/opinion/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-11-27
    ("미국 종목 뉴스 분류 (정식 종목)", "이슈", "nvda-state", r"/radar/records/issues/\d{4}(-\d{2})?\.jsonl$", "line"),
    ("미국 증권사별 등급 · 목표가 변경", "전망", "nvda-state", r"/radar/records/broker/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-11-25 — 마지막 날 = 마지막 변경일(조용한 주에는 멈춰 보임)
    ("엔비디아 리포트 판정 · 이슈", "종목 · 이슈", "nvda-state", r"/output/state/records/(verdicts|issues)/\d{4}(-\d{2})?\.jsonl$", "line"),
    ("엔비디아 옵션 스냅샷", "종목", "nvda-state", r"/option_snapshots\.jsonl$", "line"),
    ("한국 종목 · 시장 판정", "종목 · 시장 상태", "kr-state", r"/data/records/verdicts/\d{4}(-\d{2})?\.jsonl$", "line"),
    ("한국 종목 의견 요약 — 그날 보여 준 신호 · 목표가 · 방송 의견", "종목", "kr-state", r"/data/records/opinion/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-11-27
    ("한국 이익 예상", "종목", "kr-state", r"/est_history\.json$", "keys"),
    ("한국 증권사 목표가 (텔레그램)", "전망", "kr-state", r"/data/broker_tg\.json$", "rows"),   # 2026-12-13 대장 줄 — 10-17 ~, 지우지 않음
    ("한국 업종 · 테마 ETF 순자산 (110개)", "테마 상태", "kr-state", r"/data/records/kr_flows(_hist)?/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13 대장 줄 — 12-02 ~ · 지난 값 2020-01 ~
    ("미국 이익 예상", "종목", "nvda-state", r"/radar/est_history\.json$", "keys"),   # 2026-12-13 대장 줄 — 10-30 ~
    ("엔비디아 원천 자료 — 공시 · 임원 거래 · 증권사 · 소송 · 분기 표", "종목 · 이슈", "nvda-state", r"/output/state/(items|cases|quarterly)\.jsonl$", "line"),   # 2026-12-13 대장 줄
    ("모의투자 거래 기록부 · 날마다 평가 (31명)", "전망 · 결과", "bots-state", r"^trial30/(records/\d{4}-\d{2}|daily/\d{4})\.jsonl$", "line"),
    ("보유 종목 지갑 거래 기록부 · 날마다 평가 (31명)", "전망 · 결과", "bots-state", r"^hold30/(records/\d{4}-\d{2}|daily/\d{4})\.jsonl$", "line"),
    ("가상 투자자 전망 · 판정 (30명)", "전망 · 결과", "bots-state", r"^forecast30/records/\d{4}-\d{2}\.jsonl$", "line"),
    ("간단 종목 카드 판정 — 바뀐 날만 (한국 · 미국)", "종목", "quick-records", r"^records/verdicts/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-01 — 마지막 날 = 마지막으로 바뀐 날
    ("공시 기록 — 한국 DART 목록 · 미국 8-K · Form 4", "이슈", "quick-records", r"^records/disclosures/(kr|us)/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13 — 8일 창 작업 파일이 지우기 전에 덧붙임
    ("그날 일봉 — 미국 시장 · 원자재 · 지수", "시장 상태", "report-state", r"/records/bars/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13 — 최근 5봉, 처음 본 날만
    ("그날 값 — 거시 · 선물 포지션 · 신용 스프레드 · 지수 · 일정 · 뉴스", "시장 상태", "report-state", r"/records/values/daily/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13 — 바뀐 것만
    ("그날 일봉 — 미국 정식 종목", "종목", "nvda-state", r"/radar/records/bars/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13
    ("그날 값 — 미국 정식 종목 상세 · 재무 · 업계 FRED · 소송 · ETF", "종목", "nvda-state", r"/radar/records/values/radar/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13 — 바뀐 것만
    ("그날 일봉 — 한국 정식 종목 · 비교 미국", "종목", "kr-state", r"/data/records/bars/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13
    ("그날 값 — 한국 정식 종목 상세 · DART · 자금 흐름 · 업황 · ETF", "종목", "kr-state", r"/data/records/values/kr/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13 — 바뀐 것만
    ("그날 일봉 — 간단 종목 (한국 · 미국)", "종목", "quick-records", r"^records/bars/(kr|us)/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13
    ("그날 값 — 간단 종목 상세 · 실적 · 공시 재무 · 시총 순위", "종목", "quick-records", r"^records/values/quick/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13 — 바뀐 것만
    ("한국 종목 공매도 — 거래 · 잔고 (한국거래소)", "종목", "quick-records", r"^records/short/kr/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13 — 거래 = 다음 실행 · 잔고 = 이틀 늦게
    ("공식 발표 목록 — 한국은행 · 재정경제부 · SEC 상장 신고서 · 13F · FDA 허가", "이슈", "report-state", r"/records/feeds/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13 — 새 글만
    ("유명 투자자 13F 보유 내역 (14곳)", "종목", "report-state", r"/records/13f/[a-z_]+/\d{18}\.json\.gz$", "none"),   # 2026-12-13 — 신고마다 한 파일
    ("지수 구성 종목 — S&P 500 (바뀐 날만)", "시장 상태", "report-state", r"/records/index/us/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13
    ("지수 구성 종목 — 코스피 200 · 코스닥 150 (바뀐 날만)", "시장 상태", "quick-records", r"^records/index/kr/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13
    ("미국 종목 하루 공매도 거래량 (FINRA)", "종목", "quick-records", r"^records/short/us/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13
    ("한국 공급계약 원문 — 계약 상대 · 지역 · 금액 (거래처 목록)", "종목", "quick-records", r"^records/contracts/kr/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13
    ("한국 증권신고서 원문 — 보호예수 · 신용등급 문단", "종목", "quick-records", r"^records/offers/kr/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-13
    ("한국 공시 원문 방향 — 서식 칸 · 자유 문장(Gemini 읽기 + 파이썬 검사)", "이슈", "quick-records", r"^records/disclosure_docs/kr/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-14 서식 칸 · 12-15 자유 문장
    ("미국 8-K 원문 — 계약 종류 · 상대 · 인수 · 처분 · 대표 · 주식 쓰임", "이슈", "quick-records", r"^records/disclosure_docs/us/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-18
    ("한국 풍문 · 보도 공시 원문 — 주제 · 매체 · 보도일 · 거래소 요구일 · 다음 공시 기한", "이슈", "quick-records", r"^records/rumors/kr/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-18
    ("한국 증자 · 사채 공시 원문 — 회차 · 이사회 결의일 · 새 주식 수", "이슈", "quick-records", r"^records/series/kr/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-18
    ("공시 사슬 — 같은 일의 단계끼리 짝(시작 · 진행 · 끝 · 끊김, 한국 · 미국)", "이슈", "quick-records", r"^records/chains/(kr|us)/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-18
    ("한국 증자 · 사채 공시 원문 — 자금 목적 여섯 칸", "이슈", "quick-records", r"^records/fund_use/kr/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-18
    ("다른 종류 사슬 — 조달 → 쓰임 · 시설 투자 → 수주 · 구조조정 · 실적 → 증권사 · 매각 → 주주환원 · 거래처(한국 · 미국)", "이슈", "quick-records", r"^records/cross/(kr|us)/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-18
    ("방송 이슈 분류", "이슈", "media-state", r"/records/(issues|verdicts)/\d{4}(-\d{2})?\.jsonl$", "line"),
    ("인물 발언 분류", "이슈", "radar-state", r"/records/(issues|verdicts)/\d{4}(-\d{2})?\.jsonl$", "line"),
    ("한국 기사 사건별 사실 (날짜 파일)", "이슈", "kr-facts", r"^kr/facts/(\d{4}-\d{2}-\d{2})\.json$", "name"),
    ("한국 기사 원본 (실행마다)", "이슈", "kr-facts", r"^kr/raw/", "none"),
    ("미국 뉴스 분류 — 간단 종목 452", "이슈", "news-records", r"^records/quick/(\d{4})/(\d{2}-\d{2})\.jsonl\.gz$", "gzname"),
    ("미국 뉴스 분류 — 홈 CNBC", "이슈", "news-records", r"^records/home/(\d{4})/(\d{2}-\d{2})\.jsonl\.gz$", "gzname"),
    ("가격 원인 판정 기록부 (미국) — 판정 · 뒤 1 · 5 · 10거래일", "결과 · 분포", "cause-records", r"^records/cause/us/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-12 — 판정 0 인 날도 day 줄
    ("가격 원인 판정 기록부 (한국) — 날 가름 · 원인을 적는 줄 · 후보 · 종목 줄", "결과 · 분포", "cause-records", r"^records/cause/kr/\d{4}-\d{2}\.jsonl$", "line"),   # 2026-12-24 — 대상 없는 날도 day 줄
    ("Newfact 칼럼 — 미리 적은 결론 · 판정 이력", "전망 · 결과", "columns-state", r"^records/future/[a-z0-9-]+\.json$", "none"),   # 2026-12-05 — 한 편 한 파일, 판정은 history[] 덧붙임
]


def git(mirror, *a):
    return subprocess.run(["git", "-c", "core.autocrlf=false", "-C", mirror, *a], capture_output=True, check=True).stdout


def _line_dates(raw):
    first = last = None
    n = 0
    for line in raw.splitlines():
        if not line.strip():
            continue
        n += 1
        try:
            d = json.loads(line)
        except ValueError:
            continue
        v = str(d.get("date") or d.get("day") or d.get("at") or d.get("published_at") or "")[:10]
        if re.match(r"\d{4}-\d{2}-\d{2}$", v):
            first = v if first is None or v < first else first
            last = v if last is None or v > last else last
    return first, last, n


def compute(mirror):
    heads = {}
    for b in git(mirror, "for-each-ref", "--format=%(refname:short)", "refs/heads").decode().split():
        heads[b] = git(mirror, "log", "-1", "--format=%cI", b).decode().strip()
    trees = {}
    items = []
    for name, asset, br, pat, how in REGISTRY:
        it = {"name": name, "asset": asset, "where": br, "files": 0, "bytes": 0, "first": None, "last": None, "n": 0, "head": heads.get(br)}
        if br not in heads:
            it["missing"] = True
            items.append(it)
            continue
        if br not in trees:
            trees[br] = [ln.split("\t", 1) for ln in git(mirror, "-c", "core.quotepath=false", "ls-tree", "-r", "-l", br).decode("utf-8").splitlines()]
        rx = re.compile(pat)
        dates = []
        for meta, path in trees[br]:
            m = rx.search(path)
            if not m:
                continue
            it["files"] += 1
            it["bytes"] += int(meta.split()[3])
            if how == "name":
                dates.append(m.group(1))
                it["n"] += 1
            elif how == "gzname":
                dates.append(f"{m.group(1)}-{m.group(2)}")
                raw = gzip.decompress(git(mirror, "cat-file", "blob", meta.split()[2]))
                it["n"] += sum(1 for x in raw.splitlines() if x.strip())
            elif how == "line":
                f, l, n = _line_dates(git(mirror, "cat-file", "blob", meta.split()[2]))
                dates += [x for x in (f, l) if x]
                it["n"] += n
            elif how == "rows":
                rows = json.loads(git(mirror, "cat-file", "blob", meta.split()[2])).get("rows") or []
                f, l, n = _line_dates("\n".join(json.dumps(r) for r in rows))
                dates += [x for x in (f, l) if x]
                it["n"] += n
            elif how == "keys":
                d = json.loads(git(mirror, "cat-file", "blob", meta.split()[2]))
                ks = [k for k in d if re.match(r"\d{4}-\d{2}-\d{2}$", str(k))]
                dates += ks
                it["n"] += len(ks)
            else:
                it["n"] += 1
        if dates:
            it["first"], it["last"] = min(dates), max(dates)
        items.append(it)
    return {"made": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "items": items}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--mirror", required=True)
    ap.add_argument("--out")
    ap.add_argument("--backup-manifest", help="같은 실행이 만든 사본 manifest — 사본 크기 · 시각을 같이 싣는다")
    ap.add_argument("--kv", action="store_true", help="운영 KV dash:records 로 올린다(OPS_CF_* 가 있을 때)")
    a = ap.parse_args()
    st = compute(a.mirror)
    if a.backup_manifest and os.path.exists(a.backup_manifest):
        m = json.load(open(a.backup_manifest, encoding="utf-8"))
        st["backup"] = {"made": m.get("made"), "gz": m.get("total_gz"), "biggest": m.get("biggest"), "where": "red9keep/News-doc state-backup/daily"}
    for it in st["items"]:
        print(f"{it['name'][:24]:24} {it['first'] or '-':10} ~ {it['last'] or '-':10} · {it['n']:>6}줄 · 파일 {it['files']:>3} · {it['bytes'] / 1e6:5.1f}MB")
    text = json.dumps(st, ensure_ascii=False)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
    if a.kv:   # 표준 라이브러리만 — 사본 워크플로는 패키지를 설치하지 않는다 (운영 대시보드 build_ops.kv_put 과 같은 주소)
        import urllib.request
        acc, ns, tok = (os.environ.get(k, "").strip() for k in ("OPS_CF_ACCOUNT_ID", "OPS_CF_KV_NAMESPACE_ID", "OPS_CF_API_TOKEN"))
        if not (acc and ns and tok):
            print("::warning::OPS_CF 설정 없음 — dash:records 안 올림")
            return
        req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{acc}/storage/kv/namespaces/{ns}/values/dash:records",
                                     data=text.encode("utf-8"), method="PUT",
                                     headers={"Authorization": f"Bearer {tok}", "Content-Type": "text/plain; charset=utf-8"})
        with urllib.request.urlopen(req, timeout=60) as r:
            print(f"KV dash:records 올림 ({r.status})")


if __name__ == "__main__":
    main()
