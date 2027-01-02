#!/usr/bin/env bash
# 투자법이 읽는 바깥 값(bot_facts.py)의 재료를 비공개 상태 저장소에서 필요한 파일만 받는다 — 읽기만, 새 수집 0.
#   bash experiments/mock-invest/fetch_facts.sh <저장소 주소> <받을 폴더>      → <폴더>/<브랜치>/<파일>
# 한 브랜치를 못 받으면 경고만 하고 넘어간다 — 그 재료를 쓰는 투자법은 그날 `재료 없음` 으로 새로 고르지 않는다.
set -u
REPO="$1"; OUT="$2"
N=experiments/nvda-report/output/state/radar
K=experiments/kr-stocks/data
M1="$(date -u -d '40 days ago' +%Y-%m 2>/dev/null || date -u -v-40d +%Y-%m)"; M2="$(date -u -d '10 days ago' +%Y-%m 2>/dev/null || date -u -v-10d +%Y-%m)"; M3="$(date -u +%Y-%m)"
Y1="$(date -u -d '10 days ago' +%Y 2>/dev/null || date -u -v-10d +%Y)"; Y2="$(date -u +%Y)"
get() {
  local b="$1"; shift
  rm -rf "${OUT:?}/$b"
  if git clone -q --depth 1 --filter=blob:none --no-checkout --branch "$b" "$REPO" "$OUT/$b" \
     && git -C "$OUT/$b" sparse-checkout set --no-cone "$@" && git -C "$OUT/$b" checkout -q; then
    echo "$b $(find "$OUT/$b" -type f -not -path '*/.git/*' | wc -l | tr -d ' ')개"
  else echo "::warning::[facts] $b 못 받음"; fi
}
mkdir -p "$OUT"
get quick-state /sec_us.json /detail_cache.json /earn_us.json /kr/dart_corp.json /kr/dart_fin_all.json /kr/dart_prelim.json /kr/detail_cache.json &
get kr-state "/$K/dart_corp.json" "/$K/dart_fin_all.json" "/$K/dart_prelim.json" "/$K/detail_cache.json" "/$K/records/bars/$M1.jsonl" "/$K/records/bars/$M2.jsonl" "/$K/records/bars/$M3.jsonl" &
get nvda-state "/$N/capex.json" "/$N/detail_cache.json" "/$N/records/flows/$Y1.jsonl" "/$N/records/flows/$Y2.jsonl" "/$N/records/bars/$M1.jsonl" "/$N/records/bars/$M2.jsonl" "/$N/records/bars/$M3.jsonl" "/$N/records/issues/$M2.jsonl" "/$N/records/issues/$M3.jsonl" &
get nvda-work "/$N/peer_fin.json" &
get news-records "/records/quick/$Y1/" "/records/quick/$Y2/" &
get kr-facts /kr/facts/ &
get quick-records "/records/disclosures/kr/$M2.jsonl" "/records/disclosures/kr/$M3.jsonl" "/records/disclosures/us/$M2.jsonl" "/records/disclosures/us/$M3.jsonl" &
get bots-state /kr_own.json &
wait
