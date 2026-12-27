/* 독자 순위 하루 정산 — 참가를 켠 회원의 주문(서버가 받은 시각 · 종목 · 수량)을 종가로 셈해 지갑 · 성적을 서버에 돌려준다.
     BOARD_ADMIN_KEY=… node experiments/mock-invest/readers.js --data DIR --top FILE [--dry]
   --data = 간단 종목 파일 폴더(<DIR>/kr · <DIR>/us) · --top = 가상 투자자 공개 파일 bots.json(날마다 원/달러 · 한국 배당). BOARD_API = 시험할 때 서버 주소.
   계산은 settle.js 하나 — 가상 투자자 · 독자 브라우저와 같은 엔진. 밀린 날이 있으면 차례로 이어서 정산하므로 하루 빠져도 다음 실행이 채운다.
   한 사람이 틀려도 나머지는 끝까지 하고, 틀린 사람 수를 적은 뒤 1 로 끝난다. 별명 · 계정은 받지도 적지도 않는다(순위 번호 pid 만). */
'use strict';
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
require('./settle.js');
const arg = (k) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : ''; };
const API = (process.env.BOARD_API || 'https://api.newfact.app').replace(/\/$/, ''), DATA = arg('data'), DRY = process.argv.includes('--dry');
const WAIT_DAYS = 30;   // 다시 시작한 회차가 순위에 오르기까지
const cal = JSON.parse(execFileSync('python3', ['-c', 'import sys,json;sys.path.insert(0,sys.argv[1]);import market_calendar as m;print(json.dumps({"off":{"kr":m.KR_HOLIDAYS,"us":m.US_HOLIDAYS},"half":m.US_HALF_DAYS,"exam":m.KR_EXAM_DAYS},default=list))', path.join(__dirname, '..')], { encoding: 'utf8' }));
const E = globalThis.NFSettle(cal.off, cal), top = JSON.parse(fs.readFileSync(arg('top'), 'utf8')), FILES = {};

async function api(method, p, body) {
  const r = await fetch(API + p, { method, headers: { Authorization: 'Bearer ' + process.env.BOARD_ADMIN_KEY, 'Content-Type': 'application/json', 'User-Agent': 'Newfact-invest/1.0' }, body: body ? JSON.stringify(body) : undefined });
  if (!r.ok) throw new Error(`${method} ${p} → ${r.status} ${(await r.text()).slice(0, 120)}`);
  return r.json();
}
function load(m, t) {
  const k = m + '/' + t;
  if (!(k in FILES)) { const f = path.join(DATA, m, t + '.json'); FILES[k] = fs.existsSync(f) ? E.bars(JSON.parse(fs.readFileSync(f, 'utf8'))) : null; }
  return FILES[k];
}
/* 한 사람 — 취소가 장 마감 전에 온 주문은 빼고, 나머지를 서버 시각 순서로 */
async function one(r) {
  const b = r.book ? JSON.parse(r.book) : { w: E.newWallet('me', r.start), rec: [], eq: [], daily: [] }, live = [], done = [];
  r.orders.forEach((x) => { const o = E.orderOf(x); if (x.off && E.canCancel(o, new Date(x.off))) done.push(x.id); else live.push(o); });
  b.w.orders = live;
  const s = await E.replay(b, top, load), left = new Set(s.w.orders.map((o) => o.no));
  live.forEach((o) => { if (!left.has(o.no)) done.push(o.no); });
  if (!s.daily.length && !done.length) return null;
  const daily = b.daily.concat(s.daily.map((x) => [x.day, x.equity, x.top_w])), n = s.rec.filter((x) => E.TRADES.includes(x.kind)).length;
  const last = daily.length ? daily[daily.length - 1][0] : '', wait = r.run > 1 && last && E.days(r.start, last) < WAIT_DAYS;
  const stat = last ? { ok: n > 0 && !wait ? 1 : 0, n, last, ...E.stats(daily, s.w.in, r.start, last) } : null;
  return { pid: r.pid, run: r.run, done, book: JSON.stringify({ w: { ...s.w, orders: [] }, rec: s.rec, eq: s.eq, daily }), stat: stat && JSON.stringify(stat) };
}

(async () => {
  let after = '', people = 0, saved = 0, bad = 0;
  for (;;) {
    const rows = (await api('GET', '/v1/admin/invest?after=' + after)).rows; if (!rows.length) break;
    after = rows[rows.length - 1].pid; people += rows.length; const out = [];
    for (const r of rows) try { const x = await one(r); if (x) out.push(x); } catch (e) { bad++; console.error('::error::[독자 순위]', r.pid, e.message); }
    if (out.length && !DRY) await api('POST', '/v1/admin/invest', { rows: out });
    saved += out.length;
  }
  const rank = DRY ? { listed: '-' } : await api('POST', '/v1/admin/invest', { end: true });   // 새 날이 없어도 순위 파일은 다시 — 정지가 풀린 회원 등
  console.log(`[독자 순위] 참가 ${people} · 정산 ${saved} · 순위에 오름 ${rank.listed} · 틀림 ${bad} · 기준 ${top.last}`);
  process.exit(bad ? 1 : 0);
})().catch((e) => { console.error('::error::[독자 순위]', e.message); process.exit(1); });
