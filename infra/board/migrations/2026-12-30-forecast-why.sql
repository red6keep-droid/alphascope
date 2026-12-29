-- 전망에 고른 이유 칸(2026-12-30) — 전망 전용 D1. 있던 줄은 빈 칸(고른 이유 없음).
-- 적용:  npx wrangler d1 execute newfact-forecast --remote --file migrations/2026-12-30-forecast-why.sql   (새 Worker 를 올리기 전에)
ALTER TABLE fc ADD COLUMN why TEXT;
