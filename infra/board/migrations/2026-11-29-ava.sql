-- 11-29 밤: 프로필 그림 칸
--   npx wrangler d1 execute newfact-board --remote --file migrations/2026-11-29-ava.sql
ALTER TABLE users ADD COLUMN ava TEXT;
