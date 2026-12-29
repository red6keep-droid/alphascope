-- 전망 시나리오에 처음 한 번 받는 동의(2026-12-30) — 전망 전용 D1. 표 하나를 더할 뿐 있던 표는 그대로.
-- 적용:  npx wrangler d1 execute newfact-forecast --remote --file migrations/2026-12-30-forecast-agree.sql   (새 Worker 를 올리기 전에)
CREATE TABLE IF NOT EXISTS fc_agree (
  uid   TEXT PRIMARY KEY,
  send  INTEGER,                        -- 전망 등록 안내에 동의한 때(ms)
  react INTEGER                         -- 생각 버튼 · 좋아요 · 싫어요 안내에 동의한 때(ms)
) WITHOUT ROWID;
