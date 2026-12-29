#!/usr/bin/env bash
# 원인 카드의 지난 거래일 파일(gh-pages cause/)의 jsDelivr 사본을 새것으로 맞춘다.
#
#   cause_purge.sh push    푸시 바로 뒤 — 최근 20분에 바뀐 파일의 사본을 지우고 확인
#   cause_purge.sh check   10분마다(news-publish.yml) — 최근 14시간에 바뀐 파일을 원본과 비교해 다른 것만 다시 지움
#
# 왜 둘: 막 지운 파일도 jsDelivr 가 앞 커밋 것으로 다시 붙잡을 때가 있고, 같은 파일은 약 30분 동안 다시 못 지운다(throttled).
# 비교는 git 지문(blob)으로 — 원본 내용을 받지 않는다. 사본은 12시간 뒤 스스로 풀려 14시간만 본다.
set -u
MODE="$1"
export AT="jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages"
[ "$MODE" = push ] && MIN=20 || MIN=840

git fetch -q --no-tags --filter=blob:none --shallow-since="16 hours ago" origin gh-pages || { echo "[cause_purge] gh-pages 최근 커밋을 못 받음"; exit 0; }
export TIP="$(git rev-parse FETCH_HEAD)"
OLD="$(git rev-list -1 --before="$MIN minutes ago" "$TIP")"
[ -n "$OLD" ] || OLD="$(git rev-list "$TIP" | tail -1)"
LIST="$(git diff --name-only --no-renames --diff-filter=AM "$OLD" "$TIP" -- cause/)"
if [ -z "$LIST" ]; then echo "[cause_purge] 바뀐 파일 없음"; exit 0; fi

purge() { curl -sS -m 20 "https://purge.$AT/$1" 2>/dev/null | grep -q '"throttled": *true' && echo "$1"; return 0; }
check() { [ "$(curl -sS -f -m 20 "https://cdn.$AT/$1" 2>/dev/null | git hash-object --stdin)" = "$(git rev-parse "$TIP:$1")" ] || echo "$1"; }
export -f purge check
each() { grep . | xargs -P 8 -I{} bash -c "$1"' "$1"' _ {}; }
n() { echo "$1" | grep -c .; }

if [ "$MODE" = push ]; then
  sleep 60   # 푸시가 jsDelivr 에 보이기까지(jsd_purge.sh 와 같은 까닭)
  TODO="$LIST"
else
  TODO="$(echo "$LIST" | each check)"
fi
if [ -z "$TODO" ]; then echo "[cause_purge] $MODE · 바뀐 파일 $(n "$LIST")개 · 사본 모두 같음"; exit 0; fi
STUCK="$(echo "$TODO" | each purge)"
sleep 5
BAD="$(echo "$TODO" | each check)"
echo "[cause_purge] $MODE · 바뀐 파일 $(n "$LIST")개 · 지움 $(n "$TODO")개(막힘 $(n "$STUCK")) · 아직 옛 사본 $(n "$BAD")개 $(echo "$BAD" | tr '\n' ' ')"
exit 0
