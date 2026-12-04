"""기사 풀이 1번 규칙 점검 — 최근 7일 한국 시장 사건(kr-facts)에 규칙을 그대로 돌린 자동 결과를 news_check.json 으로(12-03 밤 사용자: 손대지 않은 결과를 보고 정함).

    python experiments/my-forecast/build_news_check.py [끝 날짜 YYYY-MM-DD]      (비공개 상태 저장소를 읽는 PC 에서만)

1번 규칙(12-04 고침 다섯 — 기획 0절): 시장 전체 일(MACRO 분야 · 종목 없음) · 언론사 2곳 이상
  ① 시황 결과 기사 뺌 — 분야 수급 · 시장 구조 + 같게 쓴 숫자 이름에 지수 이름이 든 사건(주가 움직임은 A · B 유형이 풀어 줌)
  ② 긍정 · 부정 꼬리표 안 씀 — 카드에 `긍정적으로 · 부정적으로` 두 문장을 다 두고 독자가 고름 · 순위 = 언론사 수(같으면 최신) 위 6건
  ③ 첫 문장 = 실을 숫자가 실제로 들어 있는 사실 문장(끝말만 기계로 합니다체)
  ④ 숫자 = 언론사 두 곳 이상이 같게 쓴 것 중 사실 문장에 값 + 단위가 그대로 있는 것만(쉼표 · 띄어쓰기 빼고 비교) · 하나도 없으면 사건을 뺌
  ⑤ 뺀 사건은 까닭과 함께 남겨 목업에 보임. AI 0."""
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_materials as B  # noqa: E402

DAYS, TOP, WIN = 7, 3, 6
INDEX = re.compile(r"코스피|코스닥|나스닥|다우|S&P|에스앤피")
UNIT = {"%p": ["%p", "%P", "%포인트", "퍼센트포인트"], "%": ["%", "퍼센트"], "포인트": ["포인트", "p"]}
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
    return re.sub(r"[\s,]+", "", str(v)).replace("천", "000").replace("백", "00")


def flat(t):
    return re.sub(r"[\s,]+", "", t or "")


def in_text(x, texts):
    """값 + 단위가 문장에 그대로 있나 — 앞에 숫자가 붙거나(11.2 속 1.2) % 뒤에 p · 포인트가 붙으면(%p) 다른 숫자로 본다."""
    v, u = flat(x["value"]).lstrip("+-−"), x.get("unit") or ""
    tail = {"%": r"(?![pP포])"}.get(u, "")
    for alt in UNIT.get(u, [u]):
        pat = r"(?<![\d.])" + re.escape(v + flat(alt)) + tail
        for t in texts:
            if re.search(pat, flat(t)):
                return t
    return None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    f = B.tip("kr-facts")
    today = datetime.date.fromisoformat(sys.argv[1] if len(sys.argv) > 1 else json.loads(B.show(f, "kr/facts/latest.json"))["day"])
    seen, rows, drop = set(), [], []
    cnt = {"all": 0, "market": 0, "agreed": 0, "num": 0}
    for i in range(DAYS):
        day = (today - datetime.timedelta(days=i)).isoformat()
        raw = B.show(f, f"kr/facts/{day}.json")
        for run in (json.loads(raw)["facts"] if raw else []):
            for e in run["events"]:
                if e.get("stocks") or e.get("cat") not in B.MACRO or (e.get("outletCount") or 0) < 2 or e["event"] in seen:
                    continue
                seen.add(e["event"])
                cnt["all"] += 1
                base = {"day": day, "event": e["event"], "outlets": e.get("outletCount"), "cat": e.get("tag") or e.get("cat")}
                agreed = sorted([x for x in e.get("numbers") or [] if x.get("agreed")], key=lambda x: -(x.get("sources") or 0))
                idx = next((x["name"] for x in agreed if INDEX.search(x["name"])), None)
                if e.get("cat") == "MARKET_STRUCTURE" or idx:
                    drop.append({**base, "why": "시황 결과 기사" + (f" — 숫자 이름에 지수({idx})" if idx and e.get("cat") != "MARKET_STRUCTURE" else " — 분야 수급 · 시장 구조")})
                    continue
                cnt["market"] += 1
                if not agreed:
                    drop.append({**base, "why": "언론사 두 곳 이상이 같게 쓴 숫자 없음"})
                    continue
                cnt["agreed"] += 1
                facts = e.get("facts") or []
                texts = [x.get("what") or "" for x in facts]
                nums, gone, names, vals, hit = [], [], set(), set(), []
                for x in agreed:
                    k, v = re.sub(r"\s+", "", x["name"]), norm(x["value"])
                    if k in names or (v, x.get("unit")) in vals:
                        continue
                    names.add(k)
                    vals.add((v, x.get("unit")))
                    shown = f'{x["value"]}{x.get("unit") or ""}'
                    t = in_text(x, texts)
                    if t is None:
                        gone.append([x["name"], shown])
                        continue
                    nums.append([x["name"], shown])
                    hit.append(t)
                if not nums:
                    drop.append({**base, "why": "같게 쓴 숫자가 사실 문장에 그대로 없음", "gone": gone[:TOP]})
                    continue
                cnt["num"] += 1
                fi = min(texts.index(t) for t in hit)          # 실을 숫자가 든 사실 문장 중 맨 앞
                fact = facts[fi]
                lead, ok = formal(fact["what"])
                rows.append({**base, "lead": lead, "formal": ok, "nums": nums[:TOP], "more": max(0, len(nums) - TOP), "gone": gone,
                             "who": fact.get("who") or "", "origin": fact.get("origin") or "", "post": bool(e.get("post"))})
    rows.sort(key=lambda r: (r["outlets"], r["day"]), reverse=True)
    for j, r in enumerate(rows):
        r["rank"] = j + 1
    drop.sort(key=lambda r: (r["outlets"], r["day"]), reverse=True)
    out = {"today": today.isoformat(), "days": DAYS, "win": WIN, "count": cnt, "rows": rows, "drop": drop}
    json.dump(out, open(os.path.join(B.HERE, "news_check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  시장 사건 {cnt['all']} → 시황 뺌 {cnt['market']} → 같게 쓴 숫자 {cnt['agreed']} → 문장에 숫자 있음 {cnt['num']} (창에 {min(WIN, len(rows))})")


if __name__ == "__main__":
    main()
