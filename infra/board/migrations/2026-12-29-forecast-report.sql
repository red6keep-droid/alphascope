-- 전망 신고(2026-12-29) — 전망 전용 D1. 신고 줄은 댓글과 같은 표(newfact-board 의 reports, item = 전망 번호)에 쌓인다.
-- 적용:  npx wrangler d1 execute newfact-forecast --remote --file migrations/2026-12-29-forecast-report.sql   (새 Worker 를 올리기 전에)
ALTER TABLE fc ADD COLUMN guard INTEGER NOT NULL DEFAULT 0;
CREATE INDEX IF NOT EXISTS fc_hidden ON fc (at) WHERE hidden = 1;
