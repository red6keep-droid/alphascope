-- 11-30: 캐릭터 10명 표시 칸(읽기 파일 char:true → 화면 왕관)
--   npx wrangler d1 execute newfact-board --remote --file migrations/2026-11-30-char.sql
ALTER TABLE users ADD COLUMN role TEXT;
