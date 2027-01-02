-- Newfact 토론 — D1 표 (2026-11-22, 기획 alphascope-docs doc/기획/댓글-토론방-기획.md 3-4절)
-- 적용:  npx wrangler d1 execute newfact-board --remote --file schema.sql   (로컬 시험은 --local)
-- 색인이 붙은 칸을 쓰면 D1 쓰기 줄이 하나씩 더 세어진다 → 색인은 읽기에 꼭 필요한 것만.

-- 글 · 답글. 별명은 여기 두지 않고 파일 만들 때 users 와 맞춰 붙인다(별명을 바꾸면 지난 글도 새 별명)
CREATE TABLE IF NOT EXISTS items (
  id        TEXT PRIMARY KEY,
  key       TEXT NOT NULL,              -- 자리 열쇠(stock-NVDA · p-… · post-… · market-kr · market-us · kr-report)
  kind      TEXT NOT NULL,              -- post | reply
  parent    TEXT,                       -- 답글이면 글 id
  seq       INTEGER,                    -- 글만: 그 자리 안 번호(1, 2, 3…) — 50개 묶음 파일 번호 = (seq-1)/50
  uid       TEXT NOT NULL,
  title     TEXT,                       -- 글만
  text      TEXT NOT NULL,
  sym       TEXT,                       -- 붙인 종목 코드
  where_url TEXT,                       -- 쓴 날 글 주소(자리 댓글 꼬리표 · 그 날 글로 가기)
  where_label TEXT,                     -- 꼬리표 글자 `11.18 증시 시황`
  created   INTEGER NOT NULL,           -- ms
  up        INTEGER NOT NULL DEFAULT 0,
  down      INTEGER NOT NULL DEFAULT 0,
  replies   INTEGER NOT NULL DEFAULT 0,
  hidden    INTEGER NOT NULL DEFAULT 0, -- 신고 3명 · 운영자
  deleted   INTEGER NOT NULL DEFAULT 0,
  edited    INTEGER,                    -- 마지막으로 고친 때(ms) — 화면 `수정됨`
  guard     INTEGER NOT NULL DEFAULT 0  -- 운영자가 되살린 글(11-30) = 다시 자동으로 가리지 않음, 신고는 확인 목록만
);
CREATE INDEX IF NOT EXISTS items_key_seq ON items (key, seq) WHERE kind = 'post';
CREATE INDEX IF NOT EXISTS items_parent ON items (parent) WHERE kind = 'reply';
CREATE INDEX IF NOT EXISTS items_uid ON items (uid, created);
CREATE INDEX IF NOT EXISTS items_created ON items (created);   -- 댓글 봇 `새 글` 질의

-- 자리마다 글 수 · 마지막 번호 — 쓸 때마다 세면(COUNT) 글이 쌓일수록 읽기 줄이 늘어서 칸으로 둔다
CREATE TABLE IF NOT EXISTS places (
  key      TEXT PRIMARY KEY,
  posts    INTEGER NOT NULL DEFAULT 0,
  last_seq INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS reacts (
  item    TEXT NOT NULL,
  uid     TEXT NOT NULL,
  v       TEXT NOT NULL,                -- up | down
  created INTEGER NOT NULL,
  PRIMARY KEY (item, uid)
);
CREATE INDEX IF NOT EXISTS reacts_uid ON reacts (uid);

CREATE TABLE IF NOT EXISTS reports (
  item    TEXT NOT NULL,
  uid     TEXT NOT NULL,
  why     TEXT NOT NULL,
  created INTEGER NOT NULL,
  counted INTEGER NOT NULL DEFAULT 1,  -- 3명 자동 가림 셈에 넣었나(11-30 허위 신고 거르기, 기획 3-6절)
  verdict TEXT,                        -- ok · guarded · false3 · new · no-post · daily
  seen    INTEGER NOT NULL DEFAULT 0,  -- 운영자가 `문제없음` 으로 확인한 신고(확인할 신고 목록에서 뺌, 기록은 남김 — 11-30)
  PRIMARY KEY (item, uid)
);

CREATE TABLE IF NOT EXISTS users (
  uid     TEXT PRIMARY KEY,
  nick    TEXT,
  intro   TEXT NOT NULL DEFAULT '',
  nick_at INTEGER,                      -- 별명 바꾼 때(30일에 한 번)
  day     INTEGER NOT NULL DEFAULT 0,   -- 한국 날짜 번호
  n       INTEGER NOT NULL DEFAULT 0,   -- 그날 글 · 답글 수(30)
  rday    INTEGER NOT NULL DEFAULT 0,
  rn      INTEGER NOT NULL DEFAULT 0,   -- 그날 좋아요 · 싫어요 수(30)
  last    INTEGER NOT NULL DEFAULT 0,   -- 마지막 글 ms(20초 간격)
  banned  INTEGER NOT NULL DEFAULT 0,   -- 영구 정지
  ban_until INTEGER NOT NULL DEFAULT 0, -- 기간 정지 끝(ms)
  warns   INTEGER NOT NULL DEFAULT 0,   -- 경고 수
  ava     TEXT,                         -- 프로필 그림(a01~a12 · p · f · g, 11-29)
  role    TEXT,                         -- 'char' = 캐릭터 10명(uid char-01~10, 11-30) · 그 밖 = 회원
  joined  INTEGER,                      -- 처음 온 때(ms, 11-30) — 신고 자격 7일. 비면 옛 회원 = 자격 있음
  pday    INTEGER NOT NULL DEFAULT 0,
  pn      INTEGER NOT NULL DEFAULT 0,   -- 그날 신고 수(5번까지 셈에 넣음)
  false_n INTEGER NOT NULL DEFAULT 0,   -- 허위 신고 기록(운영자가 되살린 글의 신고, 3회면 셈에서 뺌)
  agreed  INTEGER,                      -- 가입 동의한 때(ms, 12-01) — 이용약관 · 개인정보 수집 · 이용 · 만 14세 이상. 비면 회원 일을 못 함
  agree_v TEXT                          -- 동의한 이용약관 판(시행일 2026-12-01)
);

-- 11-30 운영 현황 `회원` 탭 (migrations/2026-11-30-member-stats.sql 과 같음)
-- 색인 셋: 가입일(오늘 가입 = 오늘 줄만) · 문제 있는 회원만(정지 · 경고 2 · 허위 신고 2) · 가려진 글만(최근 7일 가려진 글 2개).
-- 부분 색인은 조건에 드는 줄만 담아 쓰기 줄이 거의 늘지 않는다(가입 1건당 1줄 · 제재 · 가림 때만).
CREATE INDEX IF NOT EXISTS users_joined ON users (joined);
CREATE INDEX IF NOT EXISTS users_flag ON users (uid) WHERE banned = 1 OR ban_until > 0 OR warns >= 2 OR false_n >= 2;
CREATE INDEX IF NOT EXISTS items_hidden ON items (uid, created) WHERE hidden = 1 AND deleted = 0;
-- 하루 한 번 세어 둔 숫자(전체 회원 — 한국 0시 10분 예약 작업 · 없으면 처음 열 때 한 번 셈)
CREATE TABLE IF NOT EXISTS stats (k TEXT PRIMARY KEY, v INTEGER NOT NULL, at INTEGER NOT NULL);

CREATE TABLE IF NOT EXISTS nicks (
  nick TEXT PRIMARY KEY,                -- 대소문자 구분 없이 겹침 금지 → 소문자로 저장
  uid  TEXT NOT NULL
);

-- 고치기 전 판(2026-11-29) — 운영자만 본다. 신고 · 임시조치 확인은 신고 때 판으로. 탈퇴하면 지운다
CREATE TABLE IF NOT EXISTS post_edits (
  item  TEXT NOT NULL,
  title TEXT,
  text  TEXT NOT NULL,
  sym   TEXT,
  at    INTEGER NOT NULL,               -- 이 판이 바뀐 때(ms) = 이 판은 그 전까지 보였음
  PRIMARY KEY (item, at)
);

-- 다시 만들 글 파일(탈퇴로 여러 글이 한꺼번에 바뀔 때) — 나눠서 비운다
CREATE TABLE IF NOT EXISTS stale (
  post TEXT PRIMARY KEY,
  key  TEXT NOT NULL,
  seq  INTEGER
);

-- 다른 기기로 옮기기(MY 페이지) 사본 — 회원마다 하나. 받으면 바로 지우고, 10일이 지난 것은 하루 한 번 실행이 지운다.
-- 내용(data)은 보유 종목 · 관심 종목 · 설정을 묶은 글. 운영 주소(/v1/admin/)로는 볼 수 없다.
CREATE TABLE IF NOT EXISTS transfers (
  uid  TEXT PRIMARY KEY,
  data TEXT NOT NULL,
  sent INTEGER NOT NULL                 -- 보낸 때(ms)
);
CREATE INDEX IF NOT EXISTS transfers_sent ON transfers (sent);

-- 모의투자 순위 참가(2026-12-27) — 참가(내 수익 공개)를 켠 회원만. 끄면 주문 · 지갑 · 성적을 지우고 회차 · 다시 시작한 수만 남긴다. 탈퇴하면 줄까지 지운다.
CREATE TABLE IF NOT EXISTS invest (
  uid    TEXT PRIMARY KEY,
  pid    TEXT NOT NULL UNIQUE,          -- 순위 파일에 싣는 무작위 번호
  on_    INTEGER NOT NULL DEFAULT 1,
  run    INTEGER NOT NULL DEFAULT 1,    -- 회차
  start  TEXT NOT NULL,                 -- 이 회차를 시작한 날(한국)
  y      TEXT NOT NULL,                 -- 다시 시작을 센 해
  yn     INTEGER NOT NULL DEFAULT 0,    -- 그해 다시 시작한 수(2번까지)
  rev    INTEGER NOT NULL DEFAULT 1,    -- 주문 · 취소 · 정산마다 1
  day    INTEGER NOT NULL DEFAULT 0,    -- 한국 날짜 번호
  n      INTEGER NOT NULL DEFAULT 0,    -- 그날 주문 수(20)
  last   INTEGER NOT NULL DEFAULT 0,    -- 마지막 주문 ms(20초 간격)
  book   TEXT,                          -- 정산한 지갑 · 기록(JSON, mock-invest/readers.js 가 씀)
  stat   TEXT,                          -- 순위에 쓰는 성적(JSON)
  agreed INTEGER NOT NULL,              -- 안내에 동의한 때(ms)
  open   INTEGER NOT NULL DEFAULT 0,    -- 성적표 공개(2027-01-02) — 켠 회원만 매수 · 매도한 종목이 공개 파일에 별명과 함께 실린다
  why    INTEGER NOT NULL DEFAULT 0     -- 이유 공개 — 켠 뒤 주문에 고른 이유 갈래 번호를 받는다(invest_why)
);
-- 아직 정산하지 않은 주문. 가격 · 메모는 받지 않는다(이유 갈래 번호는 invest_why 에 따로). 정산이 끝난 주문은 지운다(체결 기록은 book 에)
CREATE TABLE IF NOT EXISTS invest_orders (
  id   INTEGER PRIMARY KEY AUTOINCREMENT,
  uid  TEXT NOT NULL,
  side TEXT NOT NULL,                   -- buy | sell | fx
  mkt  TEXT NOT NULL,                   -- kr | us
  code TEXT,
  qty  INTEGER,
  amt  REAL,                            -- 환전 금액
  frm  TEXT,                            -- 환전 krw | usd
  lk   REAL,                            -- 매수 대기로 묶는 금액(화면 표시용)
  at   INTEGER NOT NULL,                -- 받은 때(서버 시각 ms) — 어느 종가로 체결되는지가 이것으로 정해진다
  off  INTEGER                          -- 취소한 때(ms)
);
CREATE INDEX IF NOT EXISTS invest_orders_uid ON invest_orders (uid);
-- 이유 공개를 켠 회원이 주문에 고른 이유 갈래 번호(글이 아님). id = 주문 번호 — 정산한 기록 줄의 메모 자리(#번호)와 맞춘다. 끄기 · 다시 시작 · 탈퇴 때 지운다
CREATE TABLE IF NOT EXISTS invest_why (
  id  INTEGER PRIMARY KEY,
  uid TEXT NOT NULL,
  why INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS invest_why_uid ON invest_why (uid);
