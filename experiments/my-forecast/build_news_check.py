"""기사 풀이 1번 규칙 점검 — 최근 7일 한국 시장 사건(kr-facts)에 규칙을 그대로 돌린 자동 결과를 news_check.json 으로(12-03 밤 사용자: 손대지 않은 결과를 보고 정함).

    python experiments/my-forecast/build_news_check.py      (비공개 상태 저장소를 읽는 PC 에서만)

1번 규칙: 시장 전체 일(MACRO 분야 · 종목 없음) · 언론사 2곳 이상 · 긍정/부정 꼬리표 · 언론사 두 곳 이상이 같게 쓴 숫자가 있음.
순위 = 다룬 언론사 수(같으면 최신) · 쪽마다 위 3건만 근거 찾기 창에 오른다.
풀이 = 사실 문장 첫 줄(끝말만 기계로 합니다체) + 같게 쓴 숫자 최대 3개(이름 중복 · 같은 값 다른 표기는 하나, 같게 쓴 곳 많은 순) + 발표한 곳 · 언론사 수. AI 0."""
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_materials as B  # noqa: E402

DAYS, TOP = 7, 3
END = [(r"했다\.$", "했습니다."), (r"됐다\.$", "됐습니다."), (r"였다\.$", "였습니다."), (r"이다\.$", "입니다."), (r"한다\.$", "합니다."),
       (r"된다\.$", "됩니다."), (r"있다\.$", "있습니다."), (r"없다\.$", "없습니다."), (r"밝혔다\.$", "밝혔습니다."), (r"났다\.$", "났습니다."),
       (r"었다\.$", "었습니다."), (r"았다\.$", "았습니다."), (r"했다고 밝혔다\.$", "했다고 밝혔습니다.")]


def formal(t):
    """끝말만 바꾼다 — 표에 없는 꼴은 그대로(바뀌지 않은 줄 = 화면에 표시)."""
    for a, b in sorted(END, key=lambda x: -len(x[0])):
        if re.search(a, t):
            return re.sub(a, b, t), True
    return t, False


def norm(v):
    return re.sub(r"\s+", "", str(v)).replace("천", "000").replace("백", "00")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    f = B.tip("kr-facts")
    today = datetime.date.fromisoformat(json.loads(B.show(f, "kr/facts/latest.json"))["day"])
    seen, rows, cnt = set(), [], {"all": 0, "dir": 0, "num": 0}
    for i in range(DAYS):
        day = (today - datetime.timedelta(days=i)).isoformat()
        raw = B.show(f, f"kr/facts/{day}.json")
        for run in (json.loads(raw)["facts"] if raw else []):
            for e in run["events"]:
                if e.get("stocks") or e.get("cat") not in B.MACRO or (e.get("outletCount") or 0) < 2 or e["event"] in seen:
                    continue
                seen.add(e["event"])
                cnt["all"] += 1
                side = {"positive": "up", "negative": "dn"}.get(e.get("dir"))
                if not side:
                    continue
                cnt["dir"] += 1
                nums, names, vals = [], set(), set()
                for x in sorted([x for x in e.get("numbers") or [] if x.get("agreed")], key=lambda x: -(x.get("sources") or 0)):
                    k, v = re.sub(r"\s+", "", x["name"]), norm(x["value"])
                    if k in names or (v, x.get("unit")) in vals:
                        continue
                    names.add(k)
                    vals.add((v, x.get("unit")))
                    nums.append([x["name"], f'{x["value"]}{x.get("unit") or ""}' if x.get("unit") not in ("%",) else f'{x["value"]}%'])
                if not nums:
                    continue
                cnt["num"] += 1
                fact = (e.get("facts") or [{}])[0]
                lead, ok = formal(fact.get("what") or e["event"])
                rows.append({"side": side, "day": day, "event": e["event"], "outlets": e.get("outletCount"), "lead": lead, "formal": ok,
                             "nums": nums[:TOP], "more": max(0, len(nums) - TOP), "who": fact.get("who") or "", "origin": fact.get("origin") or "",
                             "cat": e.get("tag") or e.get("cat"), "post": bool(e.get("post"))})
    rows.sort(key=lambda r: (-r["outlets"], r["day"]), reverse=False)
    rows.sort(key=lambda r: (r["outlets"], r["day"]), reverse=True)
    for s in ("up", "dn"):
        for j, r in enumerate(x for x in rows if x["side"] == s):
            r["rank"] = j + 1
    out = {"today": today.isoformat(), "days": DAYS, "count": cnt, "rows": rows}
    json.dump(out, open(os.path.join(B.HERE, "news_check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  시장 사건 {cnt['all']} → 긍정 · 부정 {cnt['dir']} → 숫자 있음 {cnt['num']} (긍정 {sum(r['side'] == 'up' for r in rows)} · 부정 {sum(r['side'] == 'dn' for r in rows)})")


if __name__ == "__main__":
    main()
