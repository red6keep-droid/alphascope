-- 다른 기기로 옮기기(MY 페이지) 사본 — 회원마다 하나. 받으면 바로 지우고, 10일이 지난 것은 하루 한 번 실행이 지운다.
-- 내용(data)은 보유 종목 · 관심 종목 · 설정을 묶은 글. 운영 주소(/v1/admin/)로는 볼 수 없다.
CREATE TABLE IF NOT EXISTS transfers (
  uid  TEXT PRIMARY KEY,
  data TEXT NOT NULL,
  sent INTEGER NOT NULL                 -- 보낸 때(ms)
);
CREATE INDEX IF NOT EXISTS transfers_sent ON transfers (sent);
