# newfact-board — 토론(댓글) 쓰기 API

기획: alphascope-docs `doc/기획/댓글-토론방-기획.md` · 앱 대비: alphascope-docs `doc/운영/앱-대비-설계-원칙.md`

```
읽기  방문자(블로그 · 앱) → board.newfact.app/v1/{열쇠}/index.json · b/{n}.json · t/{글 id}.json   (R2 공개 + Cloudflare 캐시 1분, Worker 안 거침)
쓰기  회원 → api.newfact.app/v1/…  (이 Worker: Firebase ID 토큰 → 규칙 → D1 원본 → R2 파일 다시 만들기)
```

## API

| 주소 | 하는 일 |
|---|---|
| `POST /v1/post` `{key, title, text, sym?, where?{url,label}}` | 글 |
| `POST /v1/reply` `{post, text, sym?}` | 답글 |
| `POST /v1/react` `{item, v: 'up'│'down'│null}` | 좋아요 · 싫어요 · 바꾸기 · 취소 |
| `POST /v1/report` `{item, why: ad│abuse│privacy│false│etc}` | 신고(3명이면 바로 가림) |
| `DELETE /v1/item` `{item}` | 내 글 · 답글 지우기(주인은 모두) |
| `PUT /v1/item` `{item, text, title?(글만), sym?}` | 내 글 · 답글 고치기(이전 판 보관 · 가려진 글 X · 같은 글 20초 간격 · 하루 수 안 셈) → 파일에 `edited` |
| `DELETE /v1/me` | 탈퇴 = 내 글 · 답글 · 별명 · 표 기록 지움(제재는 남김). `pending` > 0 이면 `POST /v1/me/drain` 을 0 될 때까지 |
| `GET /v1/me?key=` | 별명 · 남은 수 · 그 자리 내 표 |
| `GET /v1/me/items?before=` | 내가 쓴 글 20개씩 |
| `PUT /v1/profile` `{nick?, intro?}` | 별명(2~12자 · 30일 · 겹침 금지) · 소개 100자 |
| `POST /v1/forecast` `{kind: index│sector│stock, mkt: kr│us, code, way: up│down, pct, days, conf?, text}` | 전망 등록(12-29) — 가입 동의 하나로 받는다(따로 받는 동의 없음) — 고치기 · 지우기 없음 · 하루 3건 · 20초 · 같은 대상 · 같은 기간은 결과가 나오기 전 1건. `FC_OPEN` 이 `"1"` 일 때만 받는다 |
| `POST /v1/forecast/report` `{id}` | 전망 신고 — 표 · 거르기 규칙 · 하루 수는 댓글 신고와 한 벌, 3명이면 이야기만 가림(방향 · 판정은 남음). 운영 `hidden` · `reports` · `hide` · `restore` · `dismiss` 는 전망 번호도 받는다(`kind: forecast`) |
| `GET /v1/forecast` | 내 전망 번호(pid = 회원 파일 주소) · 오늘 남은 수 · 열렸는지 |
| `/v1/admin/forecast` `POST {as: char-01~30, …, title}` · `GET ?since=&after=` · `hide {id, hide}` · `rewrite {id, title, text, conf}` · `gone {pids}` | 가상 투자자 전망 올리기 · 하루 한 번 실행이 받아 가기(회원 40명씩, uid 없이) · 이야기 가리기 · 가상 투자자 글 고쳐 쓰기(대상 · 방향 · 폭 · 기간 · 쓴 때는 그대로) · 탈퇴한 번호 지움 알림 |
| `/v1/admin/forecast/file?p=v1/fc/…` `GET · PUT · DELETE` · `/book?p=…`(`?list=앞머리` 목록) · `POST replay {since}` | 하루 한 번 실행이 읽기 파일을 읽고 판정을 붙여 다시 올림 · 비공개 장부(`env.FCB`, 공개 주소 없음) 읽고 쓰기 · 실행이 덮어쓴 사이 들어온 전망을 파일에 다시 실음 |
| `/v1/admin/char` `{uid: char-01~31, nick, intro?, ava?}` · `post` `{as, key, title, text, …}` · `reply` `{as?, post, text}` | 캐릭터 10명(11-30) — 프로필 · 글 · 답글(캐릭터 글에만). 읽기 파일 `char:true` → 화면 왕관. as 없는 reply = 운영자(Newfact) |
| `GET /v1/admin/members?page=` | 전체 회원 목록 — 새로 가입한 순서 50명씩(별명 · 가입한 때 · 글 · 답글 수 · 마지막 글 · 제재), `more` = 다음 쪽 있음 |
| `/v1/admin/reports` | 확인할 신고 = 셈에 넣지 않은 신고(verdict: new 가입 7일 안 · no-post 글 없음 · daily 하루 6번째부터 · false3 허위 신고 3회 · guarded 되살린 글) |
| `/v1/admin/new?since=` · `hidden` · `reports` · `dismiss` · `reply` · `remove` · `hide` · `restore` · `ban` · `item` · `flush` · `import` | 운영(ADMIN_KEY) — 댓글 봇 · 운영 콘솔. `new` 의 답글 줄 = 그 글 `post {title, text, deleted, char}` · 쓴 곳 `where_label`(봇이 캐릭터 글 줄기를 넘김). `ban {uid, level: warn│days│perm│off, days?}` = 경고 · 기간 정지(기본 7일) · 영구 · 풀기, `item {item}` = 지금 판 · 이전 판 · 신고 시각 |

욕설은 막지 않고 `○○○` 로 바꿔 싣는다(`src/words.js`, 별명은 거절).

열쇠 = `stock-{티커 소문자}` · `p-{고정 페이지 주소 이름}` · `post-{글 주소 이름}` · `market-kr` · `market-us` · `kr-report` (Blogger 글 번호 쓰지 않음 — 앱 대비).
오류 = `{error: 코드, message: 독자에게 보일 문장}` + 상태 번호(400 · 401 · 403 · 404 · 409 · 429).

## 전망 (내가 생각한 전망 시나리오)

원본 = 전망 전용 D1 `newfact-forecast`(`env.FC`, 표 = `schema-forecast.sql`). 판정은 여기서 하지 않고 D1 에도 쓰지 않는다.
등록하면 읽기 파일 셋을 고쳐 올린다 — 하루 한 번 실행(`experiments/my-forecast/readers_fc.py`, 워크플로 `mock-invest-public.yml` 의 마지막 단계 · 저장소 변수 `FC_MEMBERS` 가 `1` 일 때만)이 받아 가 기준(`base` · `until` · `n`)과 결과(`res`)를 붙여 다시 올린다.
실행의 장부 = 비공개 R2 `newfact-forecast`(`env.FCB`) — `book.json`(기다리는 전망 · 어디까지 받았나) · `done/연-월.json`(결과가 나온 전망). 회원이 탈퇴하면 그 번호의 줄을 장부에서도 지운다.

```
board.newfact.app/v1/fc/m/{pid}.json          회원 — open(기다리는 전망) · done(결과가 나온 전망)
board.newfact.app/v1/fc/t/{시장}/{대상}.json   같은 대상의 전망 최신 200(지수 ^KS11 → _KS11)
board.newfact.app/v1/fc/new.json              모아 보기 최신 100
```
전망 한 줄 = `{id, pid, nick, ava, char?, kind, mkt, code, way, pct, days, conf?, title?, text, at, rule}` · 가린 글은 `hidden: true` 에 이야기 없음. id = `pid-받은 시각(36진수)`.

## 시험

```sh
cd infra/board && sh test/run.sh     # 로컬 D1 둘 · R2 로 338경우(2026-12-29 전부 맞음)
```

## 처음 만들기 (red6 계정)

```sh
npx wrangler d1 create newfact-board                 # 나온 id → wrangler.toml database_id
npx wrangler d1 execute newfact-board --remote --file schema.sql
# 이미 schema.sql 을 건 D1 이면 대신: --file migrations/2026-11-29-edit-sanction.sql
npx wrangler d1 create newfact-forecast              # 전망 전용(12-29) — 나온 id → wrangler.toml 의 FC database_id
npx wrangler d1 execute newfact-forecast --remote --file schema-forecast.sql
npx wrangler r2 bucket create newfact-forecast       # 전망 판정 장부(비공개 — 공개 주소를 붙이지 않는다)
npx wrangler r2 bucket create newfact-board
npx wrangler secret put ADMIN_KEY                    # 32자 넘는 무작위 값 — 댓글 봇 · 운영 콘솔 비밀값에도
npx wrangler deploy                                  # api.newfact.app 연결(custom_domain)
```
대시보드: R2 `newfact-board` → 설정 → 공개 주소 `board.newfact.app` 연결 → 캐시 규칙(`board.newfact.app` = 캐시 대상 · 원본 머리말 따름) → `curl -sI` 두 번으로 `cf-cache-status: HIT` · `age` 60 넘지 않는지 확인.
