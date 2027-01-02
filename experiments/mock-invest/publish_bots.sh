#!/usr/bin/env bash
# 가상 투자자 공개 파일 → 공개 브랜치 quick-bots (이력 없이 통째로 바꿈 — 기록 원본은 비공개 bots-state).
#   bash experiments/mock-invest/publish_bots.sh <지갑 폴더> <종목 재료 폴더> <규칙 파일> <저장소 주소> <지갑 표식> [한국 배당 공시 폴더] [보유 종목 지갑 폴더]
# 함께 만드는 것: rank-why.json = 순위 분석 카드 자료(rank_why_data.py — 투자법 설명은 저장소의 comments/methods.json 한 파일만 꺼내 씀).
# 커밋 둘: ① 파일 ② version.json 에 ①의 커밋 번호 — 브라우저는 @quick-bots/version.json → @<커밋>/bots.json 으로 읽는다(quick-kr · quick-us 와 같은 방식).
set -euo pipefail
STATE=$1 DATA=$2 RULES=$3 REMOTE=$4 MARK=$5
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
python3 "$HERE/bots_public.py" --state "$STATE" --data "$DATA" --out "$OUT" --rules "$RULES" --divs "${6:-}" --hold "${7:-}"
# 30명이 다 있고 날짜가 있을 때만 올린다 — 아니면 앞 파일을 그대로 둔다
python3 - "$OUT" "$RULES" <<'PY'
import json, os, sys
out, rules = sys.argv[1:]
top = json.load(open(os.path.join(out, "bots.json"), encoding="utf-8"))
want = {r["id"] for r in json.load(open(rules, encoding="utf-8"))["rules"]}
have = {r["id"] for r in top["rows"]}
files = {f[:-5] for f in os.listdir(os.path.join(out, "bots"))}
hold = {f[:-5] for f in os.listdir(os.path.join(out, "hold"))}
if hold and hold != want:
    sys.exit(f"보유 종목 지갑 파일이 모자람 — 올리지 않음 (규칙 {len(want)} · 파일 {len(hold)})")
if not top["last"] or want != have or want != files or not top["idx"].get("KOSPI") or not top["idx"].get("US"):
    sys.exit(f"공개 파일이 모자람 — 올리지 않음 (규칙 {len(want)} · 순위 {len(have)} · 파일 {len(files)} · 기준 {top['last']})")
PY
# 순위 분석 카드 자료(화면 /p/invest.html?v=why 가 그리기만 한다) — 만들지 못해도 나머지 공개 파일은 올린다
# 회원 줄 = 서버의 공개 파일 둘(성적표를 공개한 회원의 거래 · 회원 순위)과 이유 갈래 이름 — 못 받으면 빈 파일이라 가상 투자자만 그린다
METHODS=$(mktemp) MOPEN=$(mktemp) MRANK=$(mktemp) WHYS=$(mktemp)
curl -sf -m 20 https://board.newfact.app/v1/invest/open.json -o "$MOPEN" || : > "$MOPEN"
curl -sf -m 20 https://board.newfact.app/v1/invest/rank.json -o "$MRANK" || : > "$MRANK"
git -C "$HERE" show HEAD:experiments/my-stocks/why_names.json > "$WHYS" || : > "$WHYS"
if git -C "$HERE" show HEAD:experiments/comments/methods.json > "$METHODS" \
  && python3 "$HERE/rank_why_data.py" --pub "$OUT" --data "$DATA" --methods "$METHODS" --out "$OUT/rank-why.json" --open "$MOPEN" --rank "$MRANK" --whys "$WHYS"; then :
else echo "::error::순위 분석 카드 자료를 만들지 못함 — 순위 분석 화면이 비어 보임"; fi
cd "$OUT"
git init -q && git checkout -q --orphan quick-bots
git config user.name "github-actions[bot]" && git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add -A && git commit -q -m "quick bots $(date -u +%F)"
SHA=$(git rev-parse HEAD)
python3 -c "import json,sys;json.dump({'day':json.load(open('bots.json',encoding='utf-8'))['last'],'mark':sys.argv[2],'commit':sys.argv[1]},open('version.json','w'))" "$SHA" "$MARK"
git add version.json && git commit -q -m "version $SHA"
git push -q -f "$REMOTE" HEAD:quick-bots
echo "올림: quick-bots 데이터 $SHA · $(du -sh --exclude=.git . 2>/dev/null | cut -f1)"
bash "$HERE/../../.github/scripts/jsd_purge.sh" version.json "$OUT/version.json" quick-bots || echo "::warning::배달망이 옛 자료를 들고 있음 — 최대 12시간 뒤 갱신"
bash "$HERE/../../.github/scripts/jsd_purge.sh" home.json "$OUT/home.json" quick-bots || echo "::warning::홈 카드가 옛 순위를 들고 있음 — 최대 12시간 뒤 갱신"
