-- 11-30: 허위 신고 거르기(기획 3-6절 장치 넷) — 신고 자격 7일 · 하루 5번 · 허위 신고 3회 · 되살린 글 보호
--   npx wrangler d1 execute newfact-board --remote --file migrations/2026-11-30-report-filter.sql
ALTER TABLE items ADD COLUMN guard INTEGER NOT NULL DEFAULT 0;
ALTER TABLE reports ADD COLUMN counted INTEGER NOT NULL DEFAULT 1;
ALTER TABLE reports ADD COLUMN verdict TEXT;
ALTER TABLE users ADD COLUMN joined INTEGER;
ALTER TABLE users ADD COLUMN pday INTEGER NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN pn INTEGER NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN false_n INTEGER NOT NULL DEFAULT 0;
-- 이미 있는 회원 = 처음 쓴 글 때 또는 별명 정한 때(둘 다 없으면 빈 칸 = 자격 있음)
UPDATE users SET joined = COALESCE((SELECT MIN(created) FROM items WHERE items.uid = users.uid), nick_at) WHERE joined IS NULL;
