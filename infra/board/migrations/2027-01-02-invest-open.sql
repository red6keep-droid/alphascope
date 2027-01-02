-- 모의투자 성적표 공개 · 이유 공개(2027-01-02). 있던 줄은 둘 다 꺼짐.
-- 적용:  npx wrangler d1 execute newfact-board --remote --file migrations/2027-01-02-invest-open.sql   (새 Worker 를 올리기 전에)
ALTER TABLE invest ADD COLUMN open INTEGER NOT NULL DEFAULT 0;
ALTER TABLE invest ADD COLUMN why INTEGER NOT NULL DEFAULT 0;
CREATE TABLE IF NOT EXISTS invest_why (
  id  INTEGER PRIMARY KEY,
  uid TEXT NOT NULL,
  why INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS invest_why_uid ON invest_why (uid);
