-- 11-30: 운영 현황 `확인할 신고` 의 `문제없음` — 확인한 신고는 목록에서 빼고 기록은 남긴다
--   npx wrangler d1 execute newfact-board --remote --file migrations/2026-11-30-report-seen.sql
ALTER TABLE reports ADD COLUMN seen INTEGER NOT NULL DEFAULT 0;
