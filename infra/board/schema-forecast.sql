-- 내가 생각한 전망 시나리오 — 전망 전용 D1 표 (2026-12-29). 댓글(schema.sql)과 다른 데이터베이스 `newfact-forecast`, Worker 에서는 env.FC.
-- 적용:  npx wrangler d1 execute newfact-forecast --remote --file schema-forecast.sql   (로컬 시험은 --local)
-- 쓰기 줄을 줄이려고 전망 표에는 보조 색인을 두지 않는다 → 등록 1건 = fc 1줄 + fc_users 1줄.
-- 판정(맞음 · 틀림 · 점수)은 여기에 쓰지 않는다 — 하루 한 번 실행이 받아 가 읽기 파일과 기록에만 쓴다.

-- 전망을 적은 회원. uid 는 이 표 · 누름 표(fc_reacts) · 동의 표(fc_agree)에만 있다 — 전망 줄 · 읽기 파일 · 받아 가는 목록에는 무작위 번호 pid 만 나간다.
-- uid 의 겹침 금지 색인은 회원이 처음 전망을 적을 때 한 번만 쓰인다(day · n · last 를 고칠 때는 안 쓰임).
CREATE TABLE IF NOT EXISTS fc_users (
  pid  TEXT PRIMARY KEY,                -- 전망 번호(무작위 12자)
  uid  TEXT NOT NULL UNIQUE,
  day  INTEGER NOT NULL DEFAULT 0,      -- 한국 날짜 번호
  n    INTEGER NOT NULL DEFAULT 0,      -- 그날 올린 전망 수(3)
  last INTEGER NOT NULL DEFAULT 0       -- 마지막으로 올린 때(ms, 20초 간격 · 받아 가기의 `그 뒤에 적은 사람`)
) WITHOUT ROWID;

-- 전망. 고치기 · 지우기 없음(탈퇴하면 그 회원 줄을 모두 지운다). 전망 id = pid-받은 시각(36진수).
CREATE TABLE IF NOT EXISTS fc (
  pid    TEXT NOT NULL,
  at     INTEGER NOT NULL,              -- 받은 때(서버 시각 ms) — 어느 종가부터 재는지가 이것으로 정해진다
  kind   TEXT NOT NULL,                 -- index | sector | stock
  mkt    TEXT NOT NULL,                 -- kr | us
  code   TEXT NOT NULL,                 -- 지수 ^KS11 · 종목 · ETF 코드 · ETF 가 없는 업종 묶음 g-…
  way    TEXT NOT NULL,                 -- up | down
  pct    INTEGER NOT NULL,              -- 폭(%) — 3 · 5 · 7 · 10 · 15 · 20 · 30 · 50
  days   INTEGER NOT NULL,              -- 기간(거래일) — 20 · 40 · 60
  conf   INTEGER,                       -- 자신감 1 ~ 3(표시만 · 점수와 판정에 쓰지 않음)
  title  TEXT,                          -- 가상 투자자 글만
  text   TEXT NOT NULL,                 -- 이야기(근거 글)
  hidden INTEGER NOT NULL DEFAULT 0,    -- 가린 글 — 이야기만 가리고 방향 · 판정은 남는다
  rule   INTEGER NOT NULL,              -- 받을 때의 규칙 판
  guard  INTEGER NOT NULL DEFAULT 0,    -- 운영자가 되살린 전망 = 다시 자동으로 가리지 않음
  why    TEXT,                          -- 고른 이유 [{c 분류, s up|dn, t 문장, d 날짜}] JSON — 글은 이유 파일의 것(회원이 지은 글이 아님)
  su     INTEGER NOT NULL DEFAULT 0,    -- 상승이라고 생각해요 수
  sd     INTEGER NOT NULL DEFAULT 0,    -- 하락이라고 생각해요 수
  lk     INTEGER NOT NULL DEFAULT 0,    -- 좋아요 수
  dk     INTEGER NOT NULL DEFAULT 0,    -- 싫어요 수
  PRIMARY KEY (pid, at)
) WITHOUT ROWID;
-- 가려진 전망만 드는 부분 색인(운영 현황 목록) — 등록할 때는 쓰이지 않는다
CREATE INDEX IF NOT EXISTS fc_hidden ON fc (at) WHERE hidden = 1;

-- 생각 버튼 · 좋아요 · 싫어요 — 한 사람 · 전망 하나 = 한 줄(둘 다 취소하면 지운다). 보조 색인 없음 → 한 번 누름 = 이 표 1줄 + fc 1줄.
CREATE TABLE IF NOT EXISTS fc_reacts (
  uid  TEXT NOT NULL,
  pid  TEXT NOT NULL,                   -- 전망 번호 앞쪽(글쓴이)
  at   INTEGER NOT NULL,                -- 전망 번호 뒤쪽(받은 때)
  side TEXT,                            -- up | down (상승 · 하락이라고 생각해요)
  v    TEXT,                            -- up | down (좋아요 · 싫어요)
  PRIMARY KEY (uid, pid, at)
) WITHOUT ROWID;

-- 옛 동의 창(2026-12-30 하루)에서 받은 동의 기록 — 지금은 가입 동의 하나로 받아 새로 쌓지 않는다. 탈퇴하면 지운다
CREATE TABLE IF NOT EXISTS fc_agree (
  uid   TEXT PRIMARY KEY,
  send  INTEGER,                        -- 전망 등록 안내에 동의한 때(ms)
  react INTEGER                         -- 생각 버튼 · 좋아요 · 싫어요 안내에 동의한 때(ms)
) WITHOUT ROWID;

-- 탈퇴한 회원의 전망이 남아 있는 읽기 파일(대상 파일 · 모아 보기) — 나눠서 고친다. k = `시장/대상` 또는 `new`
CREATE TABLE IF NOT EXISTS fc_stale (
  k   TEXT NOT NULL,
  pid TEXT NOT NULL,
  PRIMARY KEY (k, pid)
) WITHOUT ROWID;

-- 탈퇴한 회원의 번호 — 하루 한 번 실행이 그 번호의 기록 · 파일을 지운 뒤 이 줄을 지운다(계정과 이어지는 값은 없다)
CREATE TABLE IF NOT EXISTS fc_gone (
  pid TEXT PRIMARY KEY,
  at  INTEGER NOT NULL
) WITHOUT ROWID;
