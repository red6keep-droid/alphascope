-- 11-30: 운영 현황 `회원` 탭 — 열 때마다 회원 표 전체를 훑지 않게(10만 명 때 열 때마다 약 20만 줄 → 수천 줄)
--   npx wrangler d1 execute newfact-board --remote --file migrations/2026-11-30-member-stats.sql
-- 색인 셋: 가입일(오늘 가입 = 오늘 줄만) · 문제 있는 회원만(정지 · 경고 2 · 허위 신고 2) · 가려진 글만(최근 7일 가려진 글 2개).
-- 부분 색인은 조건에 드는 줄만 담아 쓰기 줄이 거의 늘지 않는다(가입 1건당 1줄 · 제재 · 가림 때만).
CREATE INDEX IF NOT EXISTS users_joined ON users (joined);
CREATE INDEX IF NOT EXISTS users_flag ON users (uid) WHERE banned = 1 OR ban_until > 0 OR warns >= 2 OR false_n >= 2;
CREATE INDEX IF NOT EXISTS items_hidden ON items (uid, created) WHERE hidden = 1 AND deleted = 0;
-- 하루 한 번 세어 둔 숫자(전체 회원 — 한국 0시 10분 예약 작업 · 없으면 처음 열 때 한 번 셈)
CREATE TABLE IF NOT EXISTS stats (k TEXT PRIMARY KEY, v INTEGER NOT NULL, at INTEGER NOT NULL);
