-- 이미 만든 D1 에 11-29 칸 더하기(수정 · 제재 단계 · 탈퇴). 새로 만드는 D1 은 schema.sql 하나면 된다.
--   npx wrangler d1 execute newfact-board --remote --file migrations/2026-11-29-edit-sanction.sql
ALTER TABLE items ADD COLUMN edited INTEGER;
ALTER TABLE users ADD COLUMN ban_until INTEGER NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN warns INTEGER NOT NULL DEFAULT 0;
CREATE TABLE IF NOT EXISTS post_edits (item TEXT NOT NULL, title TEXT, text TEXT NOT NULL, sym TEXT, at INTEGER NOT NULL, PRIMARY KEY (item, at));
CREATE TABLE IF NOT EXISTS stale (post TEXT PRIMARY KEY, key TEXT NOT NULL, seq INTEGER);
