"""Workers AI 뉴런 사용량 — 시험 전에 읽고, 넘칠 것 같으면 멈춘다.

무료 계정은 하루(00:00 UTC 리셋) 1만 뉴런이 한 통이다(배너 · 시험 공용). 앞 UTC 날에 1만을 넘기면
그 초과가 다음 날 늦게 얹혀 막히는 일이 있었다(그림-생성-모델-기준표 맨 위 경고). 그래서 시험은
  ① 어제 합이 1만을 넘었으면 멈춤
  ② 오늘 쓴 양 + 이번 어림이 시험 몫(TEST_BUDGET)을 넘으면 멈춤
  ③ 사용량을 못 읽으면 멈춤(모르면 돌리지 않는다)

    python experiments/cf_usage.py --probe      # GraphQL 스키마에서 AI 사용량 자리 찾기(뉴런 안 씀)
    python experiments/cf_usage.py              # 오늘 · 어제 뉴런 합 보기
환경 = CF_ACCOUNT_ID · CF_ANALYTICS_TOKEN(Account Analytics 읽기 전용 토큰, 없으면 CF_AI_TOKEN)
12-08 확인: 스키마 = account.aiInferenceAdaptiveGroups · sum.totalNeurons. CF_AI_TOKEN 은 분석 읽기 권한이 없어 `not authorized`.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

API = "https://api.cloudflare.com/client/v4/graphql"
DAILY = 10_000
TEST_BUDGET = 5_000          # 배너 몫(하루 약 5,200)을 남긴 시험 몫
SMALL_MAX = 8                # 사용량을 못 읽어도 돌려도 되는 장 수(12-09 사용자: 시험 몫의 절반씩 이틀로 나눠 돌림)
DATASET = "aiInferenceAdaptiveGroups"
PER_IMAGE = {"klein-4b": 91, "klein-9b": 1_400, "dev": 4_500}   # 한 장 어림(그림-생성-모델-기준표 2절 · 12-03 실측)
NEURON_FIELD = "totalNeurons"


def _post(query, variables, token):
    req = urllib.request.Request(API, data=json.dumps({"query": query, "variables": variables}).encode(),
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def probe(account, token):
    """account 아래 AI 관련 노드와 그 sum · dimensions 칸 이름을 찍는다(값은 안 찍음)."""
    q = '{ __type(name: "account") { fields { name type { name ofType { name ofType { name ofType { name } } } } } } }'
    d = _post(q, {}, token)
    if d.get("errors"):
        print("스키마 오류:", json.dumps(d["errors"], ensure_ascii=False)[:500])
        return
    fields = d["data"]["__type"]["fields"]
    hits = [f for f in fields if "ai" in f["name"].lower() or "inference" in f["name"].lower()]
    print("AI 관련 노드:", [f["name"] for f in hits])

    def leaf(t):
        while t and not t.get("name"):
            t = t.get("ofType")
        return t and t["name"]
    for f in hits:
        tname = leaf(f["type"])
        t = _post('query($n: String!) { __type(name: $n) { fields { name type { name ofType { name ofType { name } } } } } }',
                  {"n": tname}, token)["data"]["__type"]
        print(f"- {f['name']} ({tname}):", [x["name"] for x in t["fields"]])
        for x in t["fields"]:
            if x["name"] in ("sum", "dimensions"):
                sub = _post('query($n: String!) { __type(name: $n) { fields { name } } }', {"n": leaf(x["type"])}, token)
                print(f"    {x['name']}:", [y["name"] for y in sub["data"]["__type"]["fields"]])
    # 필터 칸 이름
    t = _post('{ __type(name: "AccountAiInferenceAdaptiveGroupsFilter_InputObject") { inputFields { name } } }', {}, token)
    if t.get("data") and t["data"].get("__type"):
        print("    filter:", [x["name"] for x in t["data"]["__type"]["inputFields"]])


def neurons(account, token, day):
    """그 UTC 날의 뉴런 합. 못 읽으면 예외."""
    q = ("query($a: String!, $s: Time!, $e: Time!) { viewer { accounts(filter: {accountTag: $a}) { "
         f"{DATASET}(limit: 10000, filter: {{datetime_geq: $s, datetime_lt: $e}}) {{ sum {{ {NEURON_FIELD} }} }} }} }} }}")
    s = dt.datetime.combine(day, dt.time(), dt.timezone.utc)
    d = _post(q, {"a": account, "s": s.isoformat().replace("+00:00", "Z"),
                  "e": (s + dt.timedelta(days=1)).isoformat().replace("+00:00", "Z")}, token)
    if d.get("errors"):
        raise RuntimeError(json.dumps(d["errors"], ensure_ascii=False)[:300])
    rows = d["data"]["viewer"]["accounts"][0][DATASET]
    return round(sum(r["sum"][NEURON_FIELD] or 0 for r in rows))


def _token():
    return (os.environ.get("CF_ANALYTICS_TOKEN") or os.environ.get("CF_AI_TOKEN") or "").strip()


def check(plan, account=None, token=None, small=0):
    """이번 시험 어림(plan 뉴런)을 돌려도 되는지. 안 되면 까닭을 찍고 SystemExit.
    small = 장 수(작게 돌리기를 켰을 때만): SMALL_MAX 장 이하면 사용량을 못 읽어도 돌린다(읽히면 평소대로 판단)."""
    account = account or os.environ.get("CF_ACCOUNT_ID", "").strip()
    token = token or _token()
    today = dt.datetime.now(dt.timezone.utc).date()
    if small > SMALL_MAX:
        sys.exit(f"[뉴런 확인] 작게 돌리기는 {SMALL_MAX}장까지입니다(이번 {small}장) → 멈춤")
    try:
        used, prev = neurons(account, token, today), neurons(account, token, today - dt.timedelta(days=1))
    except Exception as e:
        if small:
            print(f"[뉴런 확인] 사용량을 못 읽음 — 작게 돌리기 {small}장(≤ {SMALL_MAX})라 그대로 돌림: {str(e)[:200]}")
            return
        sys.exit(f"[뉴런 확인] 사용량을 못 읽어 시험을 멈춥니다(모르면 돌리지 않음): {str(e)[:300]}")
    line = f"[뉴런 확인] 오늘(UTC {today}) {used:,} · 어제 {prev:,} · 이번 어림 {plan:,} · 시험 몫 {TEST_BUDGET:,}"
    if prev > DAILY:
        sys.exit(line + f" → 멈춤: 어제 합이 {DAILY:,} 를 넘어 오늘 늦게 막힐 수 있음")
    if used + plan > TEST_BUDGET:
        sys.exit(line + " → 멈춤: 오늘 쓴 양 + 이번 어림이 시험 몫을 넘음(카드를 줄이거나 내일 09:00 KST 뒤)")
    print(line + " → 돌림")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    acc, tok = os.environ.get("CF_ACCOUNT_ID", "").strip(), _token()
    if not acc or not tok:
        sys.exit("CF_ACCOUNT_ID · CF_AI_TOKEN 이 없습니다.")
    if "--probe" in sys.argv:
        probe(acc, tok)
    else:
        t = dt.datetime.now(dt.timezone.utc).date()
        for k in range(3):
            d = t - dt.timedelta(days=k)
            print(d, neurons(acc, tok, d))
