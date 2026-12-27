#!/usr/bin/env bash
# jsDelivr 캐시를 지우고, CDN 이 내주는 파일이 방금 올린 파일과 같은지 확인한다.
#
#   jsd_purge.sh <브랜치 안 경로> <로컬 파일> [브랜치=gh-pages]
#   예) jsd_purge.sh cards/report.json deploy-cards/cards/report.json
#
# 왜: gh-pages 푸시 직후 바로 퍼지하면 jsDelivr 가 아직 옛 커밋을 보고 옛 파일을 다시 붙잡는다
#     (s-maxage 12시간). 11-05 stocks.json, 11-10 미국 리포트 카드가 11-07 글로 연결된 일,
#     같은 날 07:00 표지 이미지 404 로 게시 실패.
# 어떻게: 기다렸다 퍼지 → 받아서 로컬 파일과 sha256 비교 → 다르면 다시. 최대 5번(약 2분).
# 끝내 다르면 exit 1 — 막을지 경고만 할지는 부르는 쪽이 정한다.
set -u

REPO_PATH="$1"
LOCAL="$2"
BRANCH="${3:-gh-pages}"
CDN="https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@${BRANCH}/${REPO_PATH}"
PURGE="https://purge.jsdelivr.net/gh/red6keep-droid/alphascope@${BRANCH}/${REPO_PATH}"
TRIES=5

if [ ! -f "$LOCAL" ]; then
  echo "::warning::로컬 파일이 없습니다: $LOCAL"; exit 1
fi
WANT="$(sha256sum "$LOCAL" | cut -d' ' -f1)"
TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT

# 12-20: 푸시 20초 뒤 첫 퍼지가 gh-pages 를 아직 옛 커밋으로 다시 붙잡고, 같은 파일 퍼지는 약 20분 막혀(throttled)
#        나머지 4번이 모두 헛돌았다(홈 카드에 내린 글이 2시간 남음). → 첫 퍼지를 60초 뒤로, 막히면 더 두드리지 않는다.
#        놓친 것은 news-publish 확인 회차(Card cache check · 10분마다 원본과 비교)가 막힘이 풀린 뒤 다시 지운다.
sleep 60   # 푸시가 jsDelivr 에 보이기까지
for i in $(seq 1 "$TRIES"); do
  RES="$(curl -sS "$PURGE" 2>/dev/null || true)"
  if echo "$RES" | grep -q '"throttled": *true'; then
    echo "::warning::jsDelivr 퍼지 막힘(throttled, $(echo "$RES" | grep -o '"throttlingReset": *[0-9]*' | grep -o '[0-9]*$')초 뒤 풀림): ${REPO_PATH}"
    exit 1
  fi
  sleep 5
  if curl -sS -f -o "$TMP" "$CDN" 2>/dev/null \
     && [ "$(sha256sum "$TMP" | cut -d' ' -f1)" = "$WANT" ]; then
    echo "jsDelivr 확인 완료 (${i}번째): ${REPO_PATH}"
    exit 0
  fi
  echo "jsDelivr 가 아직 옛 파일 또는 없음 (${i}/${TRIES}): ${REPO_PATH}"
  [ "$i" -lt "$TRIES" ] && sleep 15
done
echo "::warning::jsDelivr 가 ${TRIES}번 안에 새 파일을 내주지 않았습니다: ${REPO_PATH}"
exit 1
