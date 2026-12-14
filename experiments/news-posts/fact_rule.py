"""한국 사실 줄 · 사건을 독자에게 싣는 규칙 — 수집기가 정한 `eligible` 을 그대로 따른다(News-text-doc 67 · 68절, 헌법 제13조 ④ 12-14).

- 수집기 첫 적용 회차부터 사실 줄마다 `eligible`(1급 한 곳 · 두 곳 이상 · K1 ~ K5 를 수집기가 판정)이 온다 → 그 값만 본다.
- 칸이 없는 문서(그 전 회차) = 옛 규칙: 사실은 `sources` 2 이상, 사건은 `sourceCount` 2 이상.
- 사건 = 옛 규칙을 넘거나, 실을 수 있는 사실(`eligible`)이 하나라도 있으면 싣는다(1급 한 곳 사건은 sourceCount 1).
- 순서(많이 보도된 것 먼저)는 부르는 쪽 그대로. 의존 없음 — kr-facts.yml(설치 가벼움)에서도 부른다.
"""
MIN_SOURCES = 2


def fact_ok(f, min_sources=MIN_SOURCES):
    if min_sources > 1 and "eligible" in f:
        return bool(f.get("eligible"))
    return (f.get("sources") or 1) >= min_sources


def event_ok(e, min_sources=MIN_SOURCES):
    if (e.get("sourceCount") or 0) >= min_sources:
        return True
    return min_sources > 1 and any(f.get("eligible") for f in e.get("facts") or [])
