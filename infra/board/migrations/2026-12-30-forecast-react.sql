-- 전망의 생각 버튼 · 좋아요 · 싫어요(2026-12-30) — 전망 전용 D1. 있던 줄은 수 0.
-- 적용:  npx wrangler d1 execute newfact-forecast --remote --file migrations/2026-12-30-forecast-react.sql   (새 Worker 를 올리기 전에)
ALTER TABLE fc ADD COLUMN su INTEGER NOT NULL DEFAULT 0;
ALTER TABLE fc ADD COLUMN sd INTEGER NOT NULL DEFAULT 0;
ALTER TABLE fc ADD COLUMN lk INTEGER NOT NULL DEFAULT 0;
ALTER TABLE fc ADD COLUMN dk INTEGER NOT NULL DEFAULT 0;
-- 생각 버튼 · 좋아요 · 싫어요 — 한 사람 · 전망 하나 = 한 줄(둘 다 취소하면 지운다). 보조 색인 없음 → 한 번 누름 = 이 표 1줄 + fc 1줄.
CREATE TABLE IF NOT EXISTS fc_reacts (
  uid  TEXT NOT NULL,
  pid  TEXT NOT NULL,                   -- 전망 번호 앞쪽(글쓴이)
  at   INTEGER NOT NULL,                -- 전망 번호 뒤쪽(받은 때)
  side TEXT,                            -- up | down (상승 · 하락이라고 생각해요)
  v    TEXT,                            -- up | down (좋아요 · 싫어요)
  PRIMARY KEY (uid, pid, at)
) WITHOUT ROWID;
