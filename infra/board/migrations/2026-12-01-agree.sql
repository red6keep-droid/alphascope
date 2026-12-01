-- 가입 동의(12-01) — users 에 동의한 때 · 약관 판. 옛 회원은 비어 있어 다음 회원 일(글 · 표 · 신고 · 별명) 때 동의 창이 뜬다
-- 적용:  npx wrangler d1 execute newfact-board --remote --file migrations/2026-12-01-agree.sql
ALTER TABLE users ADD COLUMN agreed INTEGER;
ALTER TABLE users ADD COLUMN agree_v TEXT;
