#!/usr/bin/env bash
# 전장 일지 상태(이어 쓰기 · 카드 사용 · 편 기록)를 비공개 상태 저장소 war-diary-state 가지에서 받고 올린다 (2026-12-06, experiments/war-map/diary_daily.py).
#
#   war_diary_state.sh load <상태 폴더>   # 가지가 있으면 받아 폴더에 풂, 없으면 첫 실행
#   war_diary_state.sh save <상태 폴더>   # 받아서 그 위에 폴더를 얹고 일반 push(부모 커밋을 이음)
#
# 환경: STATE_DEPLOY_KEY (없으면 멈춤 — 상태 없이 쓰면 앞 편 잇기 · 카드 돌려쓰기가 끊김)
# 규칙(운영 지침 6절): 누적 기록은 부모 커밋을 잇는 일반 push 로만. 가지가 있는데 못 받으면 멈춘다(빈 폴더로 덮지 않게).
set -eu
MODE="$1"; DIR="$2"
if [ -z "${STATE_DEPLOY_KEY:-}" ]; then echo "::error::STATE_DEPLOY_KEY 없음 — 전장 일지 상태를 못 다룸"; exit 1; fi
mkdir -p ~/.ssh && printf '%s\n' "$STATE_DEPLOY_KEY" > ~/.ssh/war_diary_key && chmod 600 ~/.ssh/war_diary_key
ssh-keyscan -t ed25519 github.com >> ~/.ssh/known_hosts 2>/dev/null
export GIT_SSH_COMMAND="ssh -i $HOME/.ssh/war_diary_key -o IdentitiesOnly=yes"
REPO=git@github.com:red6keep-droid/alphascope-state.git
BR=war-diary-state
TMP=/tmp/war-diary-state
mkdir -p "$DIR"
DIR_ABS="$(cd "$DIR" && pwd)"

fetch() {   # 0 = 받음 · 2 = 가지 없음(처음) · 그 밖 = 멈춤
  rm -rf "$TMP"
  set +e; git ls-remote --exit-code --heads "$REPO" "$BR" >/dev/null; rc=$?; set -e
  if [ "$rc" = 0 ]; then
    git clone -q --depth 1 -b "$BR" "$REPO" "$TMP"; return 0
  elif [ "$rc" = 2 ]; then
    mkdir -p "$TMP" && git -C "$TMP" init -q && git -C "$TMP" checkout -q --orphan "$BR" && git -C "$TMP" remote add origin "$REPO"; return 2
  fi
  echo "::error::상태 저장소 확인 실패 ($rc)"; exit 1
}

if [ "$MODE" = load ]; then
  rc=0; fetch || rc=$?   # `||` 안이라 반환 2(처음)가 set -e 에 걸리지 않음 — 확인 실패는 fetch 안에서 exit 1
  if [ "$rc" = 0 ]; then
    (cd "$TMP" && tar --exclude=.git -cf - .) | tar -xf - -C "$DIR_ABS"
    echo "상태 불러옴 — 편 $(ls "$DIR_ABS/editions" 2>/dev/null | wc -l)개"
  else
    echo "war-diary-state 가지 없음 — 첫 실행"
  fi
  exit 0
fi

[ -f "$DIR_ABS/state.json" ] || { echo "state.json 없음 — 올릴 것 없음"; exit 0; }
for try in 1 2 3; do
  fetch || true
  (cd "$DIR_ABS" && tar -cf - .) | tar -xf - -C "$TMP"
  cd "$TMP"
  git config user.name "github-actions[bot]" && git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
  git add -A
  if git diff --cached --quiet; then echo "상태 바뀐 것 없음"; exit 0; fi
  git commit -q -m "war diary $(date -u +%FT%H:%MZ) [skip ci]"
  if git push -q origin "HEAD:$BR"; then echo "상태 올림 — 편 $(ls editions 2>/dev/null | wc -l)개"; exit 0; fi
  echo "push 거부 — 다시 받아서 ($try)"; cd /; sleep $((try * 10))
done
echo "::error::war-diary-state push 3번 실패"; exit 1
