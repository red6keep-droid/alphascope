"""집 IP(VPN)로만 받는 곳을 받아 experiments/home-ip/data/ 에 둔다 — `.github/workflows/home-ip.yml` 이 하루 한 번 14:30 KST.

    HOME_SOURCE_ADDRESS=<ppp0 주소> python experiments/home-ip/fetch_home_ip.py
    python experiments/home-ip/fetch_home_ip.py --skip "유튜브 수집과 겹쳐 건너뜀"   # VPN 을 안 열었을 때 대시보드 기록만

받는 것(home_ip.py 머리말):
  - 미래에셋 TIGER 구성 · 보수: 받은 지 7일 지난 것만(kr_holdings 주 1회 규칙과 같음) — 보통 주 1번 7종목 × 2요청
  - 미래에셋 TIGER 상품 목록(순자산): 매번 1요청 → mirae_list.json (업종 · 테마 ETF 순자산 기록, 2026-12-01)
  - PLUS · RISE 상품 목록(순자산): 매번 약 27요청 → kr_etf_lists.json (같은 기록, GitHub 주소로 연결 시간 초과, 2026-12-03)
  - 마이클 버리 substack RSS: 매번 1요청
실패하면 그 파일은 지난 것 그대로 둔다. 결과는 운영 대시보드 `주기 자료는 제때 받았나?` 의 `집 IP 받기 (VPN)` 줄.
AI 0 · Blogger · gh-pages 쓰기 0.
"""

import argparse
import datetime
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.path.insert(0, os.path.join(EXP, "stock-etf"))

import feed_log  # noqa: E402
import home_ip  # noqa: E402

FEED = "집 IP 받기 (VPN)"
MAX_AGE = 7


def tiger_syms():
    import etf_universe as E
    import kr_holdings as KH
    out = []
    for sym in E.KR_SYMS:
        try:
            if KH.brand(E.BY_SYM[sym][1]) == "TIGER":
                out.append(sym)
        except ValueError:
            pass
    return out


def fetch_mirae(today):
    import kr_holdings as KH
    p = home_ip.path(home_ip.MIRAE_FILE)
    try:
        with open(p, encoding="utf-8") as f:
            cache = json.load(f)
    except (OSError, ValueError):
        cache = {}
    KH._s = home_ip.session(dict(KH._s.headers))   # 미래에셋 요청만 집 IP 로
    syms = tiger_syms()
    got, fails = 0, []
    for sym in syms:
        old = cache.get(sym) or {}
        if old.get("got") and (today - datetime.date.fromisoformat(old["got"])).days < MAX_AGE:
            continue
        try:
            new = KH._mirae(sym)
            new["got"] = today.isoformat()
            cache[sym] = new
            got += 1
            print(f"[home-ip] 미래에셋 {sym} 구성 {new.get('n') or len(new.get('top') or [])}줄")
        except Exception as e:  # noqa: BLE001
            fails.append(f"{sym.split('.')[0]} {str(e)[:60]}")
            print(f"::warning::[home-ip] 미래에셋 {sym} 실패 (지난 값 유지): {str(e)[:100]}")
    if got:
        os.makedirs(home_ip.DIR, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False)
    have = len([s for s in syms if s in cache])
    return f"미래에셋 {have}/{len(syms)}개(이번 {got})", fails


def fetch_mirae_list(today):
    """미래에셋 TIGER 상품 목록 1요청 — 업종 · 테마 ETF 순자산 하루 기록(kr_flow_records.py)이 16시대 한국 종목 실행에서 읽는다."""
    import kr_etf_list as KL
    try:
        rows = KL.mirae(home_ip.session(dict(KL.K._s.headers)))
        if len(rows) < 100:
            raise ValueError(f"목록이 {len(rows)}개뿐")
        os.makedirs(home_ip.DIR, exist_ok=True)
        got = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec="minutes")
        with open(home_ip.path(home_ip.MIRAE_LIST_FILE), "w", encoding="utf-8") as f:
            json.dump({"got": got, "rows": rows}, f, ensure_ascii=False)
        print(f"[home-ip] 미래에셋 상품 목록 {len(rows)}개")
        return f"미래에셋 목록 {len(rows)}개", []
    except Exception as e:  # noqa: BLE001
        print(f"::warning::[home-ip] 미래에셋 상품 목록 실패: {str(e)[:100]}")
        return "미래에셋 목록 실패", [f"미래에셋 목록 {str(e)[:60]}"]


def fetch_etf_lists():
    """PLUS · RISE 상품 목록 — kr_flow_records.py 가 15:50 한국 종목 실행에서 읽는다. 받은 운용사만 덮어쓴다(못 받은 쪽은 지난 것 —
    읽는 쪽이 받은 날짜를 보고 오늘 것이 아니면 쓰지 않는다)."""
    import kr_etf_list as KL
    KL.K._s = home_ip.session(dict(KL.K._s.headers))   # kr_holdings._get · plus · rise 가 이 세션으로 나간다
    mp, lp = home_ip.path(home_ip.ETF_META_FILE), home_ip.path(home_ip.ETF_LISTS_FILE)
    meta, lists = {}, {}
    for p, seed in ((mp, os.path.join(EXP, "kr_etf_meta.json")), (lp, None)):
        for q in (p, seed):
            try:
                with open(q, encoding="utf-8") as f:
                    d = json.load(f)
                break
            except (OSError, ValueError, TypeError):
                d = {}
        if p == mp:
            meta = {k: d.get(k) or {} for k in ("plus_since", "rise")}
        else:
            lists = d
    labels, fails = [], []
    for name, fn in (("PLUS", lambda: KL.plus(meta)), ("RISE", lambda: KL.rise(meta))):
        try:
            rows = fn()
            if not rows:
                raise ValueError("0개")
            lists[name] = {"got": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec="minutes"),
                           "rows": rows}
            labels.append(f"{name} {len(rows)}개")
            print(f"[home-ip] {name} 상품 목록 {len(rows)}개")
        except Exception as e:  # noqa: BLE001
            labels.append(f"{name} 실패")
            fails.append(f"{name} 목록 {type(e).__name__} {str(e)[-50:]}")
            print(f"::warning::[home-ip] {name} 상품 목록 실패: {type(e).__name__} {str(e)[-120:]}")
    os.makedirs(home_ip.DIR, exist_ok=True)
    with open(mp, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False)
    with open(lp, "w", encoding="utf-8") as f:
        json.dump(lists, f, ensure_ascii=False)
    return " · ".join(labels), fails


def fetch_feeds():
    s = home_ip.session({"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"})
    ok, fails = 0, []
    for url, name in home_ip.FEEDS.items():
        try:
            r = s.get(url, timeout=30)
            r.raise_for_status()
            if b"<rss" not in r.content[:2000] and b"<feed" not in r.content[:2000]:
                raise ValueError("RSS 아님")
            os.makedirs(home_ip.DIR, exist_ok=True)
            with open(home_ip.path(name), "wb") as f:
                f.write(r.content)
            ok += 1
            print(f"[home-ip] {url} {len(r.content):,}B")
        except Exception as e:  # noqa: BLE001
            fails.append(f"{name} {str(e)[:60]}")
            print(f"::warning::[home-ip] {url} 실패 (지난 파일 유지): {str(e)[:100]}")
        time.sleep(2)
    return f"RSS {ok}/{len(home_ip.FEEDS)}", fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip", default="", help="VPN 을 열지 못했거나 건너뛴 이유 — 대시보드에 실패로만 남긴다")
    a = ap.parse_args()
    if a.skip or not os.environ.get("HOME_SOURCE_ADDRESS", "").strip():
        why = a.skip or "집 IP(VPN) 연결 실패"
        print(f"::warning::[home-ip] {why} — 지난 값 그대로")
        feed_log.feed(FEED, ok=False, error=why, every_days=1, detail="미래에셋 TIGER · PLUS · RISE · 버리 RSS 는 지난 값으로")
        return
    today = datetime.date.today()
    m_label, m_fails = fetch_mirae(today)
    l_label, l_fails = fetch_mirae_list(today)
    e_label, e_fails = fetch_etf_lists()
    f_label, f_fails = fetch_feeds()
    fails = m_fails + l_fails + e_fails + f_fails
    feed_log.feed(FEED, ok=not fails, label=f"{m_label} · {l_label} · {e_label} · {f_label}", data_date=today.isoformat(), got_new=True,
                  error=" / ".join(fails)[:200], every_days=1, detail="14:30 KST 하루 한 번 · 유튜브 수집과 겹치면 기다림")


if __name__ == "__main__":
    main()
