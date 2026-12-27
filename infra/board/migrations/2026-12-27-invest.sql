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
  agreed INTEGER NOT NULL               -- 안내에 동의한 때(ms)
);
-- 아직 정산하지 않은 주문. 가격 · 이유 · 메모는 받지 않는다. 정산이 끝난 주문은 지운다(체결 기록은 book 에)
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
