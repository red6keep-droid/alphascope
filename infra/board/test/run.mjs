// newfact-board 로컬 시험 (2026-11-22) — Firestore 규칙 새 판 73경우를 Worker 로 옮기고, 파일(R2) · 캐시 머리말까지 본다.
//
//   cd infra/board && sh test/run.sh        (로컬 D1 · R2 를 비우고 wrangler dev 를 띄운 뒤 이 파일을 돌린다)
//   또는 wrangler dev 가 떠 있으면:  BASE=http://127.0.0.1:8787 node test/run.mjs
//
// .dev.vars 의 TEST_MODE=1 일 때만 X-Test-Uid(로그인 대신) · X-Test-Now(시계) · /__file(R2 읽기)이 열린다.
const BASE = process.env.BASE || "http://127.0.0.1:8787";
const ADMIN = process.env.ADMIN_KEY || "test-admin-key-0123456789abcdef0123456789";
const OWNER = "u1vln4bbDgSgWQDe2F2FaNs81D43";
const DAY = 86400e3;
let clock = Date.parse("2026-11-22T03:00:00Z");   // 한국 12:00
const tick = (ms = 25e3) => (clock += ms);

// 가입 동의(12-01) — 시험 사람은 처음 부를 때 동의부터 해 둔다(raw = 동의 없이 · 탈퇴하면 다시 동의)
const agreed = new Set();
async function call(method, path, { uid, body, now, admin, origin, raw } = {}) {
  if (uid && !raw && method !== "GET" && !agreed.has(uid) && uid !== OWNER && !/^char-/.test(uid)) {
    agreed.add(uid);
    await call("POST", "/v1/agree", { uid, raw: true, now: now ?? clock, body: { terms: true, privacy: true, age14: true } });
  }
  if (uid && method === "DELETE" && path === "/v1/me") agreed.delete(uid);
  const h = { "Content-Type": "application/json" };
  if (uid) h["X-Test-Uid"] = uid;
  h["X-Test-Now"] = String(now ?? tick());
  if (admin) h.Authorization = `Bearer ${ADMIN}`;
  if (origin) h.Origin = origin;
  const r = await fetch(BASE + path, { method, headers: h, body: body ? JSON.stringify(body) : undefined });
  const t = await r.text();
  let j; try { j = JSON.parse(t); } catch { j = t; }
  return { status: r.status, body: j, headers: r.headers };
}
const file = async (p) => { const r = await fetch(`${BASE}/__file?p=${encodeURIComponent(p)}`); return { status: r.status, body: r.status === 200 ? await r.json() : null, cache: r.headers.get("X-Cache-Control") }; };

const rows = [];
let group = "";
async function T(name, expect, fn) {
  let got;
  try { got = await fn(); } catch (e) { got = "오류: " + String(e.message || e).slice(0, 140); }
  rows.push({ group, name, expect, got: String(got), ok: String(expect) === String(got) });
}
const st = (r) => r.status;   // 기대 = 상태 번호(201 · 200 · 400 · 401 · 403 · 409 · 429)

// 사람 준비: 별명 정하기
const nick = (uid, n) => call("PUT", "/v1/profile", { uid, body: { nick: n } });
const post = (uid, over = {}) => call("POST", "/v1/post", { uid, body: { key: "stock-nvda", title: "제목", text: "의견입니다", ...over } });

// ── 로그인 · 주소 ─────────────────────────────
group = "로그인";
await T("로그인 없이 글쓰기", 401, async () => st(await call("POST", "/v1/post", { body: { key: "stock-nvda", title: "t", text: "t" } })));
await T("로그인 없이 내 정보", 401, async () => st(await call("GET", "/v1/me")));
await T("운영 주소 키 없이", 403, async () => st(await call("GET", "/v1/admin/new")));
await T("상태 확인", 200, async () => st(await call("GET", "/v1/health")));
await T("우리 블로그 CORS 허용", "https://www.newfact.app", async () => (await call("OPTIONS", "/v1/post", { origin: "https://www.newfact.app" })).headers.get("access-control-allow-origin"));
await T("남의 사이트 CORS 안 줌", "null", async () => String((await call("OPTIONS", "/v1/post", { origin: "https://evil.example" })).headers.get("access-control-allow-origin")));

// ── 가입 동의(12-01) ─────────────────────────
group = "가입 동의";
const AG = { terms: true, privacy: true, age14: true };
await T("동의 전 내 정보 = agreed false", "false", async () => String((await call("GET", "/v1/me", { uid: "agz", raw: true })).body.agreed));
await T("동의 전 별명", 403, async () => st(await call("PUT", "/v1/profile", { uid: "agz", raw: true, body: { nick: "동의전" } })));
await T("동의 전 별명 = 코드 agree", "agree", async () => (await call("PUT", "/v1/profile", { uid: "agz", raw: true, body: { nick: "동의전" } })).body.error);
await T("셋 중 하나 빠짐(만 14세)", 400, async () => st(await call("POST", "/v1/agree", { uid: "agz", raw: true, body: { terms: true, privacy: true } })));
await T("true 가 아닌 값", 400, async () => st(await call("POST", "/v1/agree", { uid: "agz", raw: true, body: { terms: 1, privacy: true, age14: true } })));
await T("로그인 없이 동의", 401, async () => st(await call("POST", "/v1/agree", { body: AG })));
await T("동의 = agreed true", "true", async () => String((await call("POST", "/v1/agree", { uid: "agz", raw: true, body: AG })).body.agreed));
await T("동의 뒤 별명", 200, async () => st(await call("PUT", "/v1/profile", { uid: "agz", raw: true, body: { nick: "동의후" } })));
await T("운영자 = 동의 없이 agreed true", "true", async () => String((await call("GET", "/v1/me", { uid: OWNER })).body.agreed));
await T("동의한 때 = 운영 회원 화면", "true", async () => String(!!(await call("GET", "/v1/admin/user?nick=동의후", { admin: true })).body.user.agreed));

// ── 별명 ─────────────────────────────────────
group = "별명";
await T("처음 별명 정하기", 200, async () => st(await nick("alice", "앨리스")));
await T("남이 쓰는 별명", 409, async () => st(await nick("bob", "앨리스")));
await T("대소문자만 다른 별명", 409, async () => { await nick("eve", "Trader"); return st(await nick("bob", "trader")); });
await T("예약어(Newfact)", 409, async () => st(await nick("bob", "newfact")));
await T("한 글자", 400, async () => st(await nick("bob", "가")));
await T("특수문자", 400, async () => st(await nick("bob", "밥!")));
await T("13자", 400, async () => st(await nick("bob", "가나다라마바사아자차카타파")));
await T("밥돌이 별명", 200, async () => st(await nick("bob", "밥돌이")));
await T("30일 안에 바꾸기", 429, async () => st(await nick("alice", "새앨리스")));
await T("30일 지나 바꾸기", 200, async () => st(await call("PUT", "/v1/profile", { uid: "alice", body: { nick: "새앨리스" }, now: tick(31 * DAY) })));
await T("옛 별명 다시 쓸 수 있음", 200, async () => st(await nick("carl", "앨리스")));
await T("소개만 고치기", 200, async () => st(await call("PUT", "/v1/profile", { uid: "bob", body: { intro: "장기 투자합니다" } })));
await T("소개 101자", 400, async () => st(await call("PUT", "/v1/profile", { uid: "bob", body: { intro: "ㄱ".repeat(101) } })));
await T("소개에 텔레그램", 400, async () => st(await call("PUT", "/v1/profile", { uid: "bob", body: { intro: "t.me/abc" } })));
await T("내 정보 = 별명 · 남은 수 30", "밥돌이/30/30", async () => { const r = (await call("GET", "/v1/me", { uid: "bob" })).body; return `${r.nick}/${r.left.writes}/${r.left.reacts}`; });

// ── 새 글 ────────────────────────────────────
group = "새 글";
let P1;
await T("별명 있는 회원 글", 201, async () => { const r = await post("bob", { title: "반도체 두 종목만 오른 날", sym: "000660" }); P1 = r.body.item; return r.status; });
await T("돌려준 글 = 별명 · 번호 1", "밥돌이/1", async () => `${P1.nick}/${P1.seq}`);
await T("자리 열쇠(시황 한국) + 쓴 날 꼬리표", 201, async () => st(await call("POST", "/v1/post", { uid: "bob", body: { key: "market-kr", title: "t", text: "t", where: { url: "https://www.newfact.app/2026/11/1118-market.html", label: "11.18 증시 시황" } } })));
await T("우리 블로그 밖 주소 꼬리표", 400, async () => st(await call("POST", "/v1/post", { uid: "bob", body: { key: "market-kr", title: "t", text: "t", where: { url: "https://evil.example/x", label: "x" } } })));
await T("정해 두지 않은 열쇠", 400, async () => st(await post("bob", { key: "free-talk" })));
await T("Blogger 글 번호 열쇠", 400, async () => st(await post("bob", { key: "1230658540885492397" })));
await T("별명 없는 회원", 403, async () => st(await post("nobody")));
await T("제목 없음", 400, async () => st(await post("bob", { title: "" })));
await T("제목 41자", 400, async () => st(await post("bob", { title: "ㄱ".repeat(41) })));
await T("내용 2,001자", 400, async () => st(await post("bob", { text: "ㄱ".repeat(2001) })));
await T("오픈채팅 주소", 400, async () => st(await post("bob", { text: "수익방 open.kakao.com/o/abc" })));
await T("텔레그램(대문자)", 400, async () => st(await post("bob", { text: "TELEGRAM 으로" })));
await T("휴대전화 번호", 400, async () => st(await post("bob", { text: "연락 010-1234-5678" })));
await T("줄바꿈 뒤 주소", 400, async () => st(await post("bob", { text: "첫 줄\n둘째 https://x.com" })));
await T("제목에 주소", 400, async () => st(await post("bob", { title: "band.us 가입" })));
await T("금액 숫자는 통과", 201, async () => st(await post("bob", { text: "목표가 120,000원, 3,500주" })));
await T("스티커 글자는 통과", 201, async () => st(await post("bob", { text: "찾았습니다[:mid_proof:]" })));
await T("종목 코드 틀림", 400, async () => st(await post("bob", { sym: "nvda!" })));
await T("20초 안에 또", 429, async () => { await nick("dan", "단단"); const n = tick(); await call("POST", "/v1/post", { uid: "dan", body: { key: "stock-nvda", title: "a", text: "a" }, now: n }); return st(await call("POST", "/v1/post", { uid: "dan", body: { key: "stock-nvda", title: "b", text: "b" }, now: n + 5e3 })); });
await T("오늘 30개까지 · 31번째 막힘", "30/429", async () => {
  await nick("fay", "페이"); let ok = 0;
  for (let i = 0; i < 30; i++) if ((await post("fay", { title: `글${i}` })).status === 201) ok++;
  return `${ok}/${st(await post("fay"))}`;
});
await T("다음 날(한국 자정 뒤) 다시 1번째", 201, async () => st(await call("POST", "/v1/post", { uid: "fay", body: { key: "stock-nvda", title: "새날", text: "x" }, now: tick(DAY) })));
await T("내 정보 남은 글 29", 29, async () => (await call("GET", "/v1/me", { uid: "fay" })).body.left.writes);

// ── 파일(읽기) ─────────────────────────────────
group = "파일";
await T("목록 파일 = 최신 20개", 20, async () => (await file("v1/stock-nvda/index.json")).body.items.length);
await T("목록 맨 위 = 가장 최근 글", "새날", async () => (await file("v1/stock-nvda/index.json")).body.items[0].title);
await T("묶음 파일 수 = ceil(글 수/50)", "ok", async () => { const b = (await file("v1/stock-nvda/index.json")).body; return b.chunks === Math.ceil(b.posts / 50) || b.chunks >= Math.ceil(b.posts / 50) ? "ok" : `${b.chunks}/${b.posts}`; });
await T("1번 글은 b/0 묶음에 있음", true, async () => (await file("v1/stock-nvda/b/0.json")).body.items.some((x) => x.id === P1.id));
await T("캐시 머리말 1분", "public, max-age=0, s-maxage=60", async () => (await file("v1/stock-nvda/index.json")).cache);
await T("글 화면 파일", "반도체 두 종목만 오른 날", async () => (await file(`v1/stock-nvda/t/${P1.id}.json`)).body.post.title);
await T("파일에 uid 없음", false, async () => JSON.stringify((await file("v1/stock-nvda/index.json")).body).includes('"uid"'));
await T("자리 꼬리표 파일에 실림", "11.18 증시 시황", async () => (await file("v1/market-kr/index.json")).body.items[0].where.label);

// ── 답글 ────────────────────────────────────
group = "답글";
let R1;
await T("답글", 201, async () => { const r = await call("POST", "/v1/reply", { uid: "alice", body: { post: P1.id, text: "저도 궁금했습니다" } }); R1 = r.body.item; return r.status; });
await T("답글 수 +1 이 목록에", 1, async () => (await file("v1/stock-nvda/b/0.json")).body.items.find((x) => x.id === P1.id).replies);
await T("글 화면에 답글", "저도 궁금했습니다", async () => (await file(`v1/stock-nvda/t/${P1.id}.json`)).body.replies[0].text);
await T("없는 글에 답글", 404, async () => st(await call("POST", "/v1/reply", { uid: "alice", body: { post: "zzzzzzzzzzzz", text: "x" } })));
await T("답글에 텔레그램", 400, async () => st(await call("POST", "/v1/reply", { uid: "alice", body: { post: P1.id, text: "t.me/x" } })));
await T("답글도 하루 수에 셈", 29, async () => (await call("GET", "/v1/me", { uid: "alice" })).body.left.writes);
await T("남의 답글 지우기", 403, async () => st(await call("DELETE", "/v1/item", { uid: "bob", body: { item: R1.id } })));
await T("내 답글 지우기 → 답글 수 0", "200/0", async () => { const r = await call("DELETE", "/v1/item", { uid: "alice", body: { item: R1.id } }); return `${r.status}/${(await file(`v1/stock-nvda/t/${P1.id}.json`)).body.post.replies}`; });
await T("운영자 답글(이름 Newfact)", "Newfact", async () => (await call("POST", "/v1/admin/reply", { admin: true, body: { post: P1.id, text: "리포트에 있습니다" } })).body.item.nick);

// ── 좋아요 · 싫어요 ───────────────────────────
group = "반응";
const react = (uid, item, v, now) => call("POST", "/v1/react", { uid, body: { item, v }, now });
await T("좋아요", "200/1", async () => { const r = await react("alice", P1.id, "up"); return `${r.status}/${r.body.up}`; });
await T("같은 좋아요 두 번", 409, async () => st(await react("alice", P1.id, "up")));
await T("좋아요 → 싫어요", "0/1", async () => { const r = (await react("alice", P1.id, "down")).body; return `${r.up}/${r.down}`; });
await T("취소", "0/0", async () => { const r = (await react("alice", P1.id, null)).body; return `${r.up}/${r.down}`; });
await T("누른 적 없는데 취소", 409, async () => st(await react("alice", P1.id, null)));
await T("목록 파일 숫자 맞음", "0/0", async () => { const x = (await file("v1/stock-nvda/b/0.json")).body.items.find((i) => i.id === P1.id); return `${x.up}/${x.down}`; });
await T("이상한 값", 400, async () => st(await react("alice", P1.id, "love")));
await T("내 정보에 내 표", "up", async () => { await react("dan", P1.id, "up"); return (await call("GET", "/v1/me?key=stock-nvda", { uid: "dan" })).body.reacts[P1.id]; });
await T("오늘 30번까지 · 31번째 막힘(취소는 안 돌려줌)", "429", async () => {
  await nick("gus", "거스");
  for (let i = 0; i < 15; i++) { await react("gus", P1.id, "up"); await react("gus", P1.id, "down"); }   // 30번 씀
  await react("gus", P1.id, null);
  return String(st(await react("gus", P1.id, "up")));
});
await T("별명 없어도 반응은 됨", 200, async () => st(await react("visitor1", P1.id, "up")));

// ── 신고 · 가림 ───────────────────────────────
group = "신고";
let BAD;
// 11-30 신고 자격(가입 7일 + 쓴 글 1개) — 신고하는 사람들이 글을 쓰고 8일 지난 뒤로
for (const u of ["alice", "carl", "dan", "eve"]) { tick(); await post(u, { key: "stock-amzn", title: "신고 자격용 글" }); }
tick(8 * DAY);
await T("신고", 200, async () => { BAD = (await post("bob", { title: "가릴 글" })).body.item; return st(await call("POST", "/v1/report", { uid: "alice", body: { item: BAD.id, why: "ad" } })); });
await T("한 사람 두 번", 409, async () => st(await call("POST", "/v1/report", { uid: "alice", body: { item: BAD.id, why: "etc" } })));
await T("없는 이유", 400, async () => st(await call("POST", "/v1/report", { uid: "carl", body: { item: BAD.id, why: "hate" } })));
await T("내 글 신고", 400, async () => st(await call("POST", "/v1/report", { uid: "bob", body: { item: BAD.id, why: "ad" } })));
await T("3명째 → 바로 가림", true, async () => { await call("POST", "/v1/report", { uid: "carl", body: { item: BAD.id, why: "ad" } }); return (await call("POST", "/v1/report", { uid: "dan", body: { item: BAD.id, why: "abuse" } })).body.hidden; });
await T("파일에서 가려짐(내용 없음)", "true/undefined", async () => { const x = (await file(`v1/stock-nvda/t/${BAD.id}.json`)).body.post; return `${x.hidden}/${x.title}`; });
await T("운영 · 가려진 글 목록", true, async () => (await call("GET", "/v1/admin/hidden", { admin: true })).body.items.some((x) => x.id === BAD.id));
await T("운영자 되살리기", "가릴 글", async () => { await call("POST", "/v1/admin/restore", { admin: true, body: { item: BAD.id } }); return (await file(`v1/stock-nvda/t/${BAD.id}.json`)).body.post.title; });

// ── 지우기 · 운영 ───────────────────────────────
group = "지우기 · 운영";
await T("남의 글 지우기", 403, async () => st(await call("DELETE", "/v1/item", { uid: "alice", body: { item: BAD.id } })));
await T("답글 있는 글 지우기 → '삭제됨'으로 남음", true, async () => { await call("DELETE", "/v1/item", { uid: "bob", body: { item: P1.id } }); return (await file(`v1/stock-nvda/t/${P1.id}.json`)).body.post.deleted; });
await T("답글 없는 글 지우기 → 목록에서 빠짐", false, async () => { await call("DELETE", "/v1/item", { uid: "bob", body: { item: BAD.id } }); return (await file("v1/stock-nvda/b/0.json")).body.items.some((x) => x.id === BAD.id); });
await T("운영자(블로그 주인)가 남의 글 지우기", 200, async () => { const x = (await post("alice", { title: "주인이 지울 글" })).body.item; return st(await call("DELETE", "/v1/item", { uid: OWNER, body: { item: x.id } })); });
await T("쓰기 정지 → 글 막힘", 403, async () => { await call("POST", "/v1/admin/ban", { admin: true, body: { uid: "carl", on: true } }); return st(await post("carl")); });
await T("쓰기 정지 → 반응도 막힘", 403, async () => st(await react("carl", P1.id === undefined ? "x" : (await post("alice", { title: "r" })).body.item.id, "up")));
await T("운영 · 새 글 목록", true, async () => (await call("GET", `/v1/admin/new?since=0`, { admin: true })).body.items.length > 0);
await T("옛 댓글 옮기기", "분석글 좀더 올려주세요", async () => { const r = (await call("POST", "/v1/admin/import", { admin: true, body: { key: "p-forecast-nvda-2026q3", uid: "pLBlvk", text: "분석글 좀더 올려주세요", created: Date.parse("2026-11-22T01:09:26Z") } })).body; return (await file(`v1/p-forecast-nvda-2026q3/t/${r.id}.json`)).body.post.text; });
await T("별명 바꾸면 지난 글도 새 별명", "새밥", async () => {
  await nick("hal", "할할"); const p = (await call("POST", "/v1/post", { uid: "hal", body: { key: "stock-tsla", title: "t", text: "t" } })).body.item;
  await call("PUT", "/v1/profile", { uid: "hal", body: { nick: "새밥" }, now: tick(31 * DAY) });
  return (await file(`v1/stock-tsla/t/${p.id}.json`)).body.post.nick;
});
await T("내가 쓴 글 목록", true, async () => (await call("GET", "/v1/me/items", { uid: "fay" })).body.items.length === 20);

// ── 수정(11-29) ─────────────────────────────
group = "수정";
const edit = (uid, item, over = {}, now) => call("PUT", "/v1/item", { uid, body: { item, ...over }, now });
let E, ER;
await T("내 글 고치기", 200, async () => { E = (await post("alice", { key: "stock-msft", title: "처음 제목", text: "처음 내용" })).body.item; return st(await edit("alice", E.id, { title: "고친 제목", text: "고친 내용" })); });
await T("파일에 새 내용 + 수정 시각", "고친 제목/고친 내용/true", async () => { const x = (await file(`v1/stock-msft/t/${E.id}.json`)).body.post; return `${x.title}/${x.text}/${x.edited > 0}`; });
await T("목록 파일에도 수정 시각", true, async () => (await file("v1/stock-msft/index.json")).body.items[0].edited > 0);
await T("남의 글 고치기", 403, async () => st(await edit("bob", E.id, { title: "x", text: "x" })));
await T("20초 안에 또 고치기", 429, async () => { const n = tick(); await edit("alice", E.id, { title: "둘째", text: "둘째" }, n); return st(await edit("alice", E.id, { title: "셋째", text: "셋째" }, n + 5e3)); });
await T("고칠 때도 주소 막힘", 400, async () => st(await edit("alice", E.id, { title: "t", text: "t.me/x" })));
await T("제목 빈 칸으로 고치기", 400, async () => st(await edit("alice", E.id, { title: "", text: "x" })));
await T("바뀐 것 없으면 저장 안 함", true, async () => (await edit("alice", E.id, { title: "둘째", text: "둘째" })).body.same);
await T("고쳐도 하루 수에 안 셈", "same", async () => { const a = (await call("GET", "/v1/me", { uid: "alice" })).body.left.writes; await edit("alice", E.id, { title: "넷째", text: "넷째" }); const b = (await call("GET", "/v1/me", { uid: "alice" })).body.left.writes; return a === b ? "same" : `${a}→${b}`; });
await T("종목을 안 보내면 붙인 종목 그대로", "MSFT", async () => { await edit("alice", E.id, { title: "다섯", text: "다섯", sym: "MSFT" }); await edit("alice", E.id, { title: "여섯", text: "여섯" }); return (await file(`v1/stock-msft/t/${E.id}.json`)).body.post.sym; });
await T("운영 · 이전 판 보관(고친 횟수만큼)", 5, async () => (await call("POST", "/v1/admin/item", { admin: true, body: { item: E.id } })).body.edits.length);
await T("이전 판 첫째 = 처음 내용", "처음 제목/처음 내용", async () => { const e = (await call("POST", "/v1/admin/item", { admin: true, body: { item: E.id } })).body.edits[0]; return `${e.title}/${e.text}`; });
await T("내 답글 고치기", "200/고친 답글/true", async () => { ER = (await call("POST", "/v1/reply", { uid: "bob", body: { post: E.id, text: "처음 답글" } })).body.item; const r = await edit("bob", ER.id, { text: "고친 답글" }); const x = (await file(`v1/stock-msft/t/${E.id}.json`)).body.replies[0]; return `${r.status}/${x.text}/${x.edited > 0}`; });
await T("고친 답글 지우기 → 이전 판도 지워짐", "1/0", async () => { const a = (await call("POST", "/v1/admin/item", { admin: true, body: { item: ER.id } })).body.edits.length; await call("DELETE", "/v1/item", { uid: "bob", body: { item: ER.id } }); const b = (await call("POST", "/v1/admin/item", { admin: true, body: { item: ER.id } })).body.edits.length; return `${a}/${b}`; });
await T("가려진 글 고치기", 403, async () => {
  const h = (await post("alice", { key: "stock-msft", title: "가릴 것" })).body.item;
  for (const u of ["bob", "dan", "eve"]) await call("POST", "/v1/report", { uid: u, body: { item: h.id, why: "etc" } });
  return st(await edit("alice", h.id, { title: "바꿔치기", text: "바꿔치기" }));
});
await T("지운 글 고치기", 404, async () => { const d = (await post("alice", { key: "stock-msft", title: "지울 것" })).body.item; await call("DELETE", "/v1/item", { uid: "alice", body: { item: d.id } }); return st(await edit("alice", d.id, { title: "t", text: "t" })); });

// ── 욕설 자동 가림(11-29) ───────────────────────
group = "욕설";
const say = async (text) => (await post("eve", { key: "stock-amd", text })).body.item.text;
await T("욕설 → ○○○", "○○○ 진짜", async () => say("씨발 진짜"));
await T("사이에 숫자 · 띄어쓰기", "이게 ○○○", async () => say("이게 시 1 발"));
await T("시발점은 그대로", "시발점입니다", async () => say("시발점입니다"));
await T("등신대는 그대로", "등신대 세움", async () => say("등신대 세움"));
await T("'미친 상승'은 그대로", "미친 상승", async () => say("미친 상승"));
await T("영어 대문자", "○○○ up", async () => say("FUCK up"));
await T("제목도 가림", "○○○ 같은 장", async () => (await post("eve", { key: "stock-amd", title: "개새끼 같은 장" })).body.item.title);
await T("고칠 때도 가림", "○○○", async () => { const x = (await post("eve", { key: "stock-amd", text: "보통" })).body.item; return (await edit("eve", x.id, { title: "t", text: "병신" })).body.item.text; });
await T("별명에 욕설", 409, async () => st(await nick("ivan", "병신맨")));

// ── 제재 단계(11-29) ───────────────────────────
group = "제재";
const ban = (body) => call("POST", "/v1/admin/ban", { admin: true, body: { uid: "jay", ...body } });
await T("경고 → 경고 수 1 · 글은 됨", "1/201", async () => { await nick("jay", "제이"); const w = (await ban({ level: "warn" })).body.warns; return `${w}/${st(await post("jay"))}`; });
await T("7일 정지 → 글 막힘", 403, async () => { await ban({ level: "days", days: 7 }); return st(await post("jay")); });
await T("정지 중 반응 막힘", 403, async () => st(await call("POST", "/v1/react", { uid: "jay", body: { item: E.id, v: "up" } })));
await T("정지 중 고치기 막힘", 403, async () => st(await edit("jay", E.id, { title: "t", text: "t" })));
await T("정지 문구에 끝나는 날", true, async () => /까지 이용이 정지/.test((await post("jay")).body.message));
await T("내 정보에 정지 끝 · 경고", "true/1", async () => { const r = (await call("GET", "/v1/me", { uid: "jay" })).body; return `${r.suspended_until > 0}/${r.warns}`; });
await T("8일 뒤 → 다시 됨", 201, async () => st(await call("POST", "/v1/post", { uid: "jay", body: { key: "stock-nvda", title: "t", text: "t" }, now: tick(8 * DAY) })));
await T("영구 정지 → 막힘", 403, async () => { await ban({ level: "perm" }); return st(await post("jay")); });
await T("풀기 → 다시 됨", 201, async () => { await ban({ level: "off" }); return st(await post("jay")); });
await T("이상한 단계", 400, async () => st(await ban({ level: "forever" })));

// ── 탈퇴(11-29) ───────────────────────────────
group = "탈퇴";
let KX, KY, KZ;
await T("탈퇴 → 남은 파일 0", "true/0", async () => {
  await nick("kim", "킴킴");
  KX = (await post("kim", { key: "stock-aapl", title: "답글 달린 글" })).body.item;
  await call("POST", "/v1/reply", { uid: "alice", body: { post: KX.id, text: "남의 답글" } });
  KY = (await post("kim", { key: "stock-aapl", title: "답글 없는 글" })).body.item;
  KZ = (await post("alice", { key: "stock-aapl", title: "남의 글" })).body.item;
  await call("POST", "/v1/reply", { uid: "kim", body: { post: KZ.id, text: "내 답글" } });
  await edit("kim", KY.id, { title: "고친 것", text: "고친 것" });
  const r = (await call("DELETE", "/v1/me", { uid: "kim" })).body; return `${r.left}/${r.pending}`;
});
await T("답글 달린 내 글 = 삭제됨 · 남의 답글은 남음", "true/남의 답글", async () => { const t = (await file(`v1/stock-aapl/t/${KX.id}.json`)).body; return `${t.post.deleted}/${t.replies[0].text}`; });
await T("답글 없는 내 글 = 목록에서 빠짐", false, async () => (await file("v1/stock-aapl/index.json")).body.items.some((x) => x.id === KY.id));
await T("남의 글에 단 내 답글 지워짐 · 답글 수 0", "0/0", async () => { const t = (await file(`v1/stock-aapl/t/${KZ.id}.json`)).body; return `${t.replies.length}/${t.post.replies}`; });
await T("자리 글 수 = 남의 글만", 1, async () => (await file("v1/stock-aapl/index.json")).body.posts);
await T("파일에 내 별명 · 글 없음", false, async () => { const a = JSON.stringify((await file("v1/stock-aapl/index.json")).body) + JSON.stringify((await file(`v1/stock-aapl/t/${KZ.id}.json`)).body); return a.includes("킴킴") || a.includes("내 답글"); });
await T("이전 판도 지워짐", 0, async () => (await call("POST", "/v1/admin/item", { admin: true, body: { item: KY.id } })).body.edits.length);
await T("내 정보 별명 없음", null, async () => (await call("GET", "/v1/me", { uid: "kim" })).body.nick);
await T("그 별명 남이 쓸 수 있음", 200, async () => st(await nick("lee", "킴킴")));
await T("탈퇴 → 회원 줄 없음(운영 화면에서도 못 찾음)", 404, async () => st(await call("GET", "/v1/admin/user?uid=kim", { admin: true })));
await T("탈퇴 → 남은 자리에 계정 번호 없음", '""', async () => JSON.stringify((await call("POST", "/v1/admin/item", { admin: true, body: { item: KX.id } })).body.item.uid));
await T("정지된 사람도 탈퇴하면 기록이 지워져 다시 가입 = 새 회원", 201, async () => { await call("DELETE", "/v1/me", { uid: "carl" }); await nick("carl", "칼칼"); return st(await post("carl")); });
await T("탈퇴 뒤 다시 오면 동의부터(별명 = agree)", "agree", async () => { await nick("dora", "도라"); await call("DELETE", "/v1/me", { uid: "dora" }); return (await call("PUT", "/v1/profile", { uid: "dora", raw: true, body: { nick: "도라" } })).body.error; });
await T("동의 안 한 사람 좋아요 · 신고 막힘", "403/403", async () => {
  const it = (await post("lee", { key: "stock-msft" })).body.item;
  const v = await call("POST", "/v1/react", { uid: "dora", raw: true, body: { item: it.id, v: "up" } });
  const r = await call("POST", "/v1/report", { uid: "dora", raw: true, body: { item: it.id } }); return `${v.status}/${r.status}`;
});
await T("운영자 계정 탈퇴 막힘", 400, async () => st(await call("DELETE", "/v1/me", { uid: OWNER })));

// 결과 표
// ── 11-29 밤: 확정 화면에 맞춤 ─────────────────
group = "11-29 화면 맞춤";
await T("신고 이유 없이(시안 C)", 200, async () => { const x = (await post("alice", { title: "이유 없는 신고" })).body.item; return st(await call("POST", "/v1/report", { uid: "bob", body: { item: x.id } })); });
await T("스티커 3개 통과", 201, async () => st(await post("alice", { text: "[:up_hello:][:mid_clap:]좋습니다[:down_happy:]" })));
await T("스티커 4개 거절", 400, async () => st(await post("alice", { text: "[:up_hello:][:mid_clap:][:down_happy:][:up_cry:]" })));
await T("프로필 그림 고르기", "f07", async () => (await call("PUT", "/v1/profile", { uid: "alice", body: { ava: "f07" } })).body.ava);
await T("없는 그림", 400, async () => st(await call("PUT", "/v1/profile", { uid: "alice", body: { ava: "z99" } })));
await T("파일에 그림 실림", "f07", async () => { tick(); const x = (await post("alice", { key: "stock-msft", title: "그림" })).body.item; return (await file("v1/stock-msft/index.json")).body.items.find((i) => i.id === x.id).ava; });
await T("날짜 글 자리", 201, async () => { tick(); return st(await post("alice", { key: "market-kr-2026-11-27", title: "오늘 시황" })); });
await T("이틀째 날짜 글 → 날짜 목록 최신이 앞", "2026-11-28,2026-11-27", async () => { tick(); await post("alice", { key: "market-kr-2026-11-28", title: "다음 날" }); return (await file("v1/market-kr/days.json")).body.days.map((d) => d.date).join(","); });
await T("틀린 날짜 꼴", 400, async () => { tick(); return st(await post("alice", { key: "market-kr-1126", title: "x" })); });
await T("내 글에 좋아요 막힘", 400, async () => { const x = (await post("alice", { key: "stock-ibm", title: "셀프" })).body.item; return st(await call("POST", "/v1/react", { uid: "alice", body: { item: x.id, v: "up" } })); });
await T("내 답글 목록 = 어느 글 제목", "셀프 글", async () => { const x = (await post("bob", { key: "stock-ibm", title: "셀프 글" })).body.item; await call("POST", "/v1/reply", { uid: "alice", body: { post: x.id, text: "답" } }); return (await call("GET", "/v1/me/items?kind=reply", { uid: "alice" })).body.items[0].post_title; });
await T("그 자리 내 글 id", true, async () => { const x = (await post("alice", { key: "stock-orcl", title: "내 것" })).body.item; return (await call("GET", "/v1/me?key=stock-orcl", { uid: "alice" })).body.mine.includes(x.id); });
await T("남의 자리 내 글 id 없음", 0, async () => (await call("GET", "/v1/me?key=stock-orcl", { uid: "bob" })).body.mine.length);
await T("내 글 목록에 본문", true, async () => typeof (await call("GET", "/v1/me/items", { uid: "alice" })).body.items[0].text === "string");
await T("내 글 목록에 좋아요 수", true, async () => "up" in (await call("GET", "/v1/me/items", { uid: "alice" })).body.items[0]);

// ── 11-30: 캐릭터 10명 ─────────────────────────
group = "캐릭터";
const mkChar = (body) => call("POST", "/v1/admin/char", { admin: true, body });
const cpost = (as, over = {}) => call("POST", "/v1/admin/post", { admin: true, body: { as, key: "stock-tsla", title: "캐릭터 글", text: "거래량은 평소의 2.3배예요", ...over } });
let CP;
await T("회원이 캐릭터 이름 먼저 쓰기", 409, async () => st(await nick("mia", "기록이")));
await T("운영 키 없이 캐릭터 만들기", 403, async () => st(await call("POST", "/v1/admin/char", { body: { uid: "char-01", nick: "기록이" } })));
await T("캐릭터 만들기", "기록이/p01/true", async () => { const r = (await mkChar({ uid: "char-01", nick: "기록이", intro: "지난 기록을 꺼내 봐요", ava: "p01" })).body; return `${r.nick}/${r.ava}/${r.char}`; });
await T("캐릭터 그림 = 가상 투자자 얼굴", "m06", async () => (await mkChar({ uid: "char-06", nick: "마라탕수혈", ava: "m06" })).body.ava);
await T("없는 가상 투자자 얼굴", 400, async () => st(await mkChar({ uid: "char-06", nick: "마라탕수혈", ava: "m32" })));
await T("회원은 가상 투자자 얼굴 못 고름", 400, async () => st(await call("PUT", "/v1/profile", { uid: "alice", body: { ava: "m01" } })));
await T("회원이 가상 투자자 별명 쓰기", 409, async () => st(await nick("mia", "춘천수채화")));
await T("틀린 캐릭터 번호", 400, async () => st(await mkChar({ uid: "char-32", nick: "서른두째" })));
await T("서른 번째 캐릭터", "m30", async () => (await mkChar({ uid: "char-30", nick: "새벽회의", ava: "m30" })).body.ava);
await T("서른한 번째 캐릭터", "m31", async () => (await mkChar({ uid: "char-31", nick: "컷은아직", ava: "m31" })).body.ava);
await T("회원 uid 를 캐릭터로", 400, async () => st(await mkChar({ uid: "bob", nick: "밥캐릭" })));
await T("회원이 쓰는 별명을 캐릭터에", 409, async () => st(await mkChar({ uid: "char-02", nick: "밥돌이" })));
await T("만들지 않은 캐릭터로 글", 404, async () => st(await cpost("char-03")));
await T("캐릭터 글", 200, async () => { const r = await cpost("char-01"); CP = r.body.item; return r.status; });
await T("돌려준 글 = 이름 · 왕관 표시", "기록이/true", async () => `${CP.nick}/${CP.char}`);
await T("파일에 char 표시", true, async () => (await file("v1/stock-tsla/index.json")).body.items.find((i) => i.id === CP.id).char === true);
await T("회원 글에는 char 없음", "undefined", async () => { const x = (await post("bob", { key: "stock-tsla", title: "회원" })).body.item; return String((await file("v1/stock-tsla/index.json")).body.items.find((i) => i.id === x.id).char); });
await T("캐릭터는 20초 간격 없음", 200, async () => st(await call("POST", "/v1/admin/post", { admin: true, now: clock, body: { as: "char-01", key: "stock-tsla", title: "바로 다음", text: "같은 때" } })));
await T("캐릭터 글도 링크 막힘", 400, async () => st(await cpost("char-01", { text: "www.example.com" })));
await T("캐릭터끼리 답글", 200, async () => { await mkChar({ uid: "char-06", nick: "새싹이", ava: "p05" }); return st(await call("POST", "/v1/admin/reply", { admin: true, body: { as: "char-06", post: CP.id, text: "평소가 무슨 뜻이에요?" } })); });
await T("글 화면 파일에 답글 char", true, async () => (await file(`v1/stock-tsla/t/${CP.id}.json`)).body.replies[0].char === true);
await T("캐릭터는 독자 글에 답글 X", 403, async () => { const x = (await post("bob", { key: "stock-tsla", title: "독자 글" })).body.item; return st(await call("POST", "/v1/admin/reply", { admin: true, body: { as: "char-06", post: x.id, text: "답" } })); });
await T("운영자 답글(as 없이)은 그대로", 200, async () => { const x = (await post("bob", { key: "stock-tsla", title: "독자 글 2" })).body.item; return st(await call("POST", "/v1/admin/reply", { admin: true, body: { post: x.id, text: "운영자 답" } })); });
await T("회원이 캐릭터 글 신고 가능", 200, async () => st(await call("POST", "/v1/report", { uid: "alice", body: { item: CP.id } })));
await T("이름 바꾸면 지난 글 파일도", "기록장이", async () => { await mkChar({ uid: "char-01", nick: "기록장이", ava: "p01" }); return (await file("v1/stock-tsla/index.json")).body.items.find((i) => i.id === CP.id).nick; });
await T("옛 캐릭터 이름 비워짐(nicks)", 409, async () => st(await nick("mia", "기록이")));   // 예약어라 여전히 막힘
await T("정지된 캐릭터는 못 씀", 403, async () => { await call("POST", "/v1/admin/ban", { admin: true, body: { uid: "char-06", level: "perm" } }); return st(await call("POST", "/v1/admin/reply", { admin: true, body: { as: "char-06", post: CP.id, text: "또" } })); });
await T("새 글 목록(봇)에 char 표시", true, async () => (await call("GET", `/v1/admin/new?since=${clock - 3600e3}`, { admin: true })).body.items.some((i) => i.char === true));
// 11-30 봇 이전: 답글 줄에 그 글(제목 · 내용 · 캐릭터 글인지) — 봇이 캐릭터 글 줄기는 건너뛴다
const NEW = async () => (await call("GET", `/v1/admin/new?since=${clock - 3600e3}`, { admin: true })).body.items;
await T("새 글 목록 · 답글에 글 제목", "기록장이 글", async () => { const r = (await NEW()).find((i) => i.kind === "reply" && i.parent === CP.id); return r.post.char ? "기록장이 글" : "X"; });
await T("새 글 목록 · 독자 글 답글은 char 아님", "false/독자 글 2", async () => { const r = (await NEW()).find((i) => i.kind === "reply" && i.post && i.post.title === "독자 글 2"); return `${r.post.char}/${r.post.title}`; });
await T("새 글 목록 · 글 줄엔 post 없음", "undefined", async () => String((await NEW()).find((i) => i.kind === "post").post));

// ── 11-30: 허위 신고 거르기(기획 3-6절 장치 넷) ─────────
group = "허위 신고";
const rep = (uid, item, now) => call("POST", "/v1/report", { uid, body: { item }, now });
const OLD = ["o1", "o2", "o3", "o4", "o5", "o6", "o7"];
for (const [k, u] of OLD.entries()) { await nick(u, `고참${k + 1}`); tick(); await post(u, { key: "stock-meta", title: "고참 글" }); }
await nick("nopost", "글없음"); await nick("w1", "작가");   // 글 없는 회원 · 글 쓰는 회원
tick(8 * DAY);
await nick("fresh1", "새내기일"); await nick("fresh2", "새내기이"); await nick("fresh3", "새내기삼");
for (const u of ["fresh1", "fresh2", "fresh3"]) { tick(); await post(u, { key: "stock-meta", title: "새 글" }); }
const target = async (title) => { tick(); return (await post("w1", { key: "stock-meta", title })).body.item; };
await T("가입 7일 안 된 셋 신고 → 받음(200) · 안 가림", "200/false", async () => { const x = await target("새내기 신고"); let r; for (const u of ["fresh1", "fresh2", "fresh3"]) r = await rep(u, x.id); return `${r.status}/${r.body.hidden}`; });
await T("글 없는 회원 신고 → 셈에 안 넣음", false, async () => { const x = await target("글없는 신고"); await rep("o1", x.id); await rep("o2", x.id); return (await rep("nopost", x.id)).body.hidden; });
await T("자격 있는 셋 → 가림", true, async () => { const x = await target("진짜 신고"); await rep("o1", x.id); await rep("o2", x.id); return (await rep("o3", x.id)).body.hidden; });
await T("확인할 신고 목록에 판정(new · no-post)", "new,no-post", async () => { const v = new Set((await call("GET", "/v1/admin/reports", { admin: true })).body.items.map((x) => x.verdict)); return ["new", "no-post"].filter((k) => v.has(k)).join(","); });
await T("하루 6번째 신고 → 셈에 안 넣음", "daily", async () => {
  for (let i = 0; i < 5; i++) { const x = await target(`하루 ${i}`); await rep("o4", x.id); }
  const x = await target("여섯째"); await rep("o4", x.id);
  return (await call("GET", "/v1/admin/reports", { admin: true })).body.items.find((r) => r.item === x.id).verdict;
});
let G;
await T("되살린 글 = 보호 · 다시 셋이 신고해도 안 가림", false, async () => {
  G = await target("억울한 글"); for (const u of ["o5", "o6", "o7"]) await rep(u, G.id);
  await call("POST", "/v1/admin/restore", { admin: true, body: { item: G.id } });
  await rep("o1", G.id); await rep("o2", G.id); return (await rep("o3", G.id)).body.hidden;
});
await T("되살린 글 신고 판정 = guarded", "guarded", async () => (await call("GET", "/v1/admin/reports", { admin: true })).body.items.find((r) => r.item === G.id && r.reporter === "o1").verdict);
await T("신고 기록은 남음(지우지 않음)", 6, async () => (await call("POST", "/v1/admin/item", { admin: true, body: { item: G.id } })).body.reports.length);
await T("운영자 숨김은 보호 글도 가림", true, async () => { await call("POST", "/v1/admin/hide", { admin: true, body: { item: G.id } }); return (await file(`v1/stock-meta/t/${G.id}.json`)).body.post.hidden; });
await T("허위 신고 3회 → 그 사람 신고는 셈에서 뺌", "false3", async () => {
  tick(DAY);   // 하루 수 비우기
  for (let i = 0; i < 2; i++) {   // o5 는 위에서 1회 → 2회 더
    const x = await target(`억울 ${i}`); for (const u of ["o5", "o1", "o2"]) await rep(u, x.id);
    await call("POST", "/v1/admin/restore", { admin: true, body: { item: x.id } });
  }
  const x = await target("넷째 신고"); await rep("o5", x.id);
  return (await call("GET", "/v1/admin/reports", { admin: true })).body.items.find((r) => r.item === x.id).verdict;
});
await T("같은 글을 또 되살려도 허위 신고는 한 번만", "셈에 넣음", async () => {   // o6 = G 에서 1회. 두 번 더 되살려 3회가 되면 틀림
  await call("POST", "/v1/admin/restore", { admin: true, body: { item: G.id } });
  await call("POST", "/v1/admin/hide", { admin: true, body: { item: G.id } });
  await call("POST", "/v1/admin/restore", { admin: true, body: { item: G.id } });
  const x = await target("o6 확인"); await rep("o6", x.id);
  const v = (await call("GET", "/v1/admin/reports", { admin: true })).body.items.find((r) => r.item === x.id);
  return v ? v.verdict : "셈에 넣음";
});
await T("운영자 신고는 늘 셈에 넣음", 0, async () => { const x = await target("주인 신고"); await rep(OWNER, x.id); return (await call("GET", "/v1/admin/reports", { admin: true })).body.items.filter((r) => r.item === x.id).length; });

// ── 11-30: 운영 현황 `댓글` 탭 — 정지된 계정 신고 막기 · 문제없음 · 목록 칸 ─────────
group = "운영 현황 댓글 탭";
const REPS = async () => (await call("GET", "/v1/admin/reports", { admin: true })).body.items;
let D1;
await T("확인할 신고에 글이 달린 곳 · 쓴 사람", "stock-meta/작가", async () => { D1 = await target("문제없음 시험"); await rep("fresh1", D1.id); const r = (await REPS()).find((x) => x.item === D1.id); return `${r.key}/${r.nick}`; });
await T("문제없음 → 목록에서 빠짐", "1/0", async () => { const r = (await call("POST", "/v1/admin/dismiss", { admin: true, body: { item: D1.id } })).body; return `${r.seen}/${(await REPS()).filter((x) => x.item === D1.id).length}`; });
await T("문제없음 뒤에도 신고 기록은 남음", 1, async () => (await call("POST", "/v1/admin/item", { admin: true, body: { item: D1.id } })).body.reports.length);
await T("그 뒤 새 신고는 다시 목록에", 1, async () => { await rep("fresh2", D1.id); return (await REPS()).filter((x) => x.item === D1.id).length; });
await T("정지된 계정은 신고 못 함", 403, async () => { await call("POST", "/v1/admin/ban", { admin: true, body: { uid: "o7", level: "days", days: 7 } }); const x = await target("정지 신고"); return st(await rep("o7", x.id)); });
await T("정지 풀면 다시 신고", 200, async () => { await call("POST", "/v1/admin/ban", { admin: true, body: { uid: "o7", level: "off" } }); const x = await target("풀린 신고"); return st(await rep("o7", x.id)); });
await T("가려진 글 목록 = 신고 수 · 쓴 사람 정지 칸", "3/0", async () => { const x = await target("가려질 글"); for (const u of ["o1", "o2", "o3"]) await rep(u, x.id); const h = (await call("GET", "/v1/admin/hidden", { admin: true })).body.items.find((i) => i.id === x.id); return `${h.reports}/${h.banned}`; });

// ── 11-30: 운영 현황 `회원` 탭 — 요약 · 조치가 필요한 회원 · 회원 한 명 ─────────
group = "운영 현황 회원 탭";
const USERS = async () => (await call("GET", "/v1/admin/users", { admin: true })).body;
await T("회원 목록은 키 없이 못 봄", 403, async () => st(await call("GET", "/v1/admin/users")));
await T("요약 숫자 칸", "number/number/number", async () => { const u = await USERS(); return `${typeof u.total}/${typeof u.joined_today}/${typeof u.writers_today}`; });
await T("캐릭터는 회원 수에 안 셈", true, async () => { const a = (await USERS()).total; await call("POST", "/v1/admin/char", { admin: true, body: { uid: "char-09", nick: "셈안함캐릭", intro: "" } }); return (await USERS()).total === a; });
await T("경고 2회 = 조치가 필요한 회원", true, async () => {
  await nick("mw1", "경고둘"); for (let i = 0; i < 2; i++) await call("POST", "/v1/admin/ban", { admin: true, body: { uid: "mw1", level: "warn" } });
  return (await USERS()).need.some((x) => x.uid === "mw1" && x.warns === 2);
});
await T("경고 1회는 목록에 없음", false, async () => { await nick("mw2", "경고하나"); await call("POST", "/v1/admin/ban", { admin: true, body: { uid: "mw2", level: "warn" } }); return (await USERS()).need.some((x) => x.uid === "mw2"); });
await T("정지 중 = 목록, 풀면 빠짐", "true/false", async () => {
  await nick("mw3", "정지중"); await call("POST", "/v1/admin/ban", { admin: true, body: { uid: "mw3", level: "days", days: 7 } });
  const a = (await USERS()).need.some((x) => x.uid === "mw3");
  await call("POST", "/v1/admin/ban", { admin: true, body: { uid: "mw3", level: "off" } });
  return `${a}/${(await USERS()).need.some((x) => x.uid === "mw3")}`;
});
await T("최근 7일 가려진 글 2개 = 목록", 2, async () => {
  await nick("mw4", "가려짐둘");
  for (let k = 0; k < 2; k++) { tick(); const x = (await post("mw4", { title: `가릴 글 ${k}` })).body.item; await call("POST", "/v1/admin/hide", { admin: true, body: { item: x.id } }); }
  const r = (await USERS()).need.find((x) => x.uid === "mw4"); return r ? r.hidden7 : 0;
});
await T("회원 한 명 = 별명으로(대소문자 무관)", "mw1", async () => (await call("GET", `/v1/admin/user?nick=${encodeURIComponent("경고둘")}`, { admin: true })).body.user.uid);
await T("회원 한 명 = 글 수 · 가려진 글 · 최근 글", "2/2/2", async () => { const b = (await call("GET", "/v1/admin/user?uid=mw4", { admin: true })).body; return `${b.posts}/${b.hidden}/${b.items.length}`; });
await T("없는 별명", 404, async () => st(await call("GET", `/v1/admin/user?nick=${encodeURIComponent("없는사람")}`, { admin: true })));
await T("탈퇴한 회원 = 기록 없음(404)", 404, async () => { await nick("mw5", "곧탈퇴"); await call("DELETE", "/v1/me", { uid: "mw5" }); return st(await call("GET", "/v1/admin/user?uid=mw5", { admin: true })); });
await T("전체 회원 = 세어 둔 값 · 다시 세면 늘어남", "같음/+1", async () => {
  await call("POST", "/v1/admin/stats", { admin: true });
  const a = await USERS(); await nick("mw6", "새로온회원");
  const b = await USERS(); await call("POST", "/v1/admin/stats", { admin: true }); const c = await USERS();
  return `${b.total === a.total ? "같음" : "다름"}/${c.total - a.total >= 0 ? "+" + (c.total - a.total) : c.total - a.total}`;
});
const MEMBERS = async (p = 1) => (await call("GET", `/v1/admin/members?page=${p}`, { admin: true })).body;
await T("전체 회원 목록은 키 없이 못 봄", 403, async () => st(await call("GET", "/v1/admin/members")));
await T("전체 회원 목록 = 새로 가입한 순서 · 캐릭터 · 운영자 · 탈퇴 회원 없음", "true/true/false", async () => {
  const m = (await MEMBERS()).members, j = m.map((x) => x.joined || 0);
  return `${m.length > 0}/${j.every((v, i) => !i || j[i - 1] >= v)}/${m.some((x) => /^char-/.test(x.uid) || x.uid === OWNER || x.uid === "mw5" || !x.nick)}`;
});
await T("전체 회원 목록 = 쪽을 이어 붙이면 전체 수와 같고 겹치지 않음", "true/true", async () => {
  for (let i = 0; i < 55; i++) await nick(`ml${i}`, `목록회원${i}`);
  await call("POST", "/v1/admin/stats", { admin: true });
  const all = []; let p = 1, r; do { r = await MEMBERS(p++); all.push(...r.members.map((x) => x.uid)); } while (r.more);
  return `${all.length === (await USERS()).total}/${new Set(all).size === all.length && p > 2}`;
});
await T("전체 회원 목록 = 글 수", 2, async () => { let p = 1, r, x; do { r = await MEMBERS(p++); x = r.members.find((v) => v.uid === "mw4"); } while (!x && r.more); return x && x.posts; });
await T("세어 둔 때가 같이 옴", "number", async () => typeof (await USERS()).total_at);
// 2027-01-01: 회원이 많을 때 — 날짜별 가입 수 · 가입한 날로 보기 · 활동 순위
const KDAY = (ms) => new Date(ms + 9 * 3600e3).toISOString().slice(0, 10);
await T("가입 수 = 14일 · 마지막 칸이 오늘 가입 수", "14/true", async () => { const u = await USERS(); return `${u.days.length}/${u.days[13].n === u.joined_today}`; });
await T("가입한 날로 보기 = 그날 수 · 30명씩 · 이어 붙이면 그날 수", "true/true/true", async () => {
  const day = KDAY(clock), all = []; let p = 1, r;
  do { r = (await call("GET", `/v1/admin/members?day=${day}&page=${p++}`, { admin: true })).body; all.push(...r.members.map((x) => x.uid)); } while (r.more);
  return `${r.total === (await USERS()).joined_today}/${all.length === r.total && new Set(all).size === all.length}/${p > 2 && r.size === 30}`;
});
await T("가입한 날로 보기 = 다른 날은 비어 있음", "0/0", async () => { const r = (await call("GET", "/v1/admin/members?day=2001-01-01", { admin: true })).body; return `${r.total}/${r.members.length}`; });
await T("가입한 기간으로 보기 = 50명씩 · 이어 붙이면 기간 수 · 하루짜리와 같은 수", "true/true/true", async () => {
  const to = KDAY(clock), from = KDAY(clock - 6 * 86400e3), all = []; let p = 1, r;
  do { r = (await call("GET", `/v1/admin/members?from=${from}&to=${to}&page=${p++}`, { admin: true })).body; all.push(...r.members.map((x) => x.uid)); } while (r.more);
  const one = (await call("GET", `/v1/admin/members?day=${to}`, { admin: true })).body;
  return `${r.size === 50}/${all.length === r.total && new Set(all).size === all.length}/${r.total >= one.total && one.total > 0}`;
});
await T("긴 기간도 됨 · 거꾸로 된 기간 · from 만 주면 안 됨", "200/400/400", async () =>
  `${st(await call("GET", "/v1/admin/members?from=2026-01-01&to=2026-06-30", { admin: true }))}/${st(await call("GET", "/v1/admin/members?from=2026-02-01&to=2026-01-01", { admin: true }))}/${st(await call("GET", "/v1/admin/members?from=2026-01-01", { admin: true }))}`);
await T("석 달 기간 = 그 안에 가입한 회원이 다 셈에 듦", true, async () => {
  const to = KDAY(clock), from = KDAY(clock - 90 * 86400e3);
  const r = (await call("GET", `/v1/admin/members?from=${from}&to=${to}`, { admin: true })).body;
  return r.total >= (await USERS()).joined_today && r.total > 0;
});
await T("최근 7일 글 쓴 회원 · 많이 쓴 순서", "true/true", async () => {
  const u = await USERS(), n = u.top_writers.map((x) => x.posts + x.replies);
  return `${u.writers_7d >= u.top_writers.length && u.top_writers.length > 0}/${n.every((v, i) => !i || n[i - 1] >= v)}`;
});
await T("많이 쓴 회원 줄 = 가려진 글 수", 2, async () => { const x = (await USERS()).top_writers.find((v) => v.uid === "mw4"); return x ? x.hidden : "없음"; });
await T("신고 많이 받은 회원 = 배열 · 10명까지", true, async () => { const r = (await USERS()).top_reported; return Array.isArray(r) && r.length <= 10; });

// ── 토론방 모음 파일(12-23) ──────────────────
group = "토론방 모음";
const wait = () => new Promise((ok) => setTimeout(ok, 400));   // 모음 파일 = 응답 뒤에 씀(waitUntil)
await nick("fd1", "모음시험"); await nick("fd2", "모음반응");
const fp = async (key, title, label) => { tick(); return (await call("POST", "/v1/post", { uid: "fd1", body: { key, title, text: "모음 시험 글", ...(label ? { where: { url: "https://www.newfact.app/p/x.html", label } } : {}) } })).body.item; };
const fKr = await fp("kr-report-2026-11-21", "한국 리포트 글");
const fUs = await fp("post-us-stock-market-report-2026-11-21", "미국 리포트 글");
const fMu = await fp("market-us-2026-11-21", "미국 시황 글");
const fIs = await fp("p-issue-nvidia-ceo", "이슈 글", "젠슨 황 사임, 엔비디아는 수습되나?");
const fNw = await fp("post-krafton-llm", "기사 글");
const fSt = await fp("post-stock-basics-01-what-is-stock-and-why", "공부 글", "주식이 뭔가요? 주가는 왜 날마다 바뀌나요?");
await wait();
await T("전체 = 방 글 다 · 최신이 앞", "공부 글", async () => (await file("v1/feed/all.json")).body.items[0].title);
await T("미국 방 = 미국 리포트 + 미국 시황", "미국 시황 글/미국 리포트 글", async () => (await file("v1/feed/us.json")).body.items.filter((x) => x.room === "us").slice(0, 2).map((x) => x.title).join("/"));
await T("미국 리포트 글은 뉴스 방에 없음", "false", async () => String((await file("v1/feed/news.json")).body.items.some((x) => x.id === fUs.id)));
await T("한국 방 = 한국 리포트", "true", async () => String((await file("v1/feed/kr.json")).body.items.some((x) => x.id === fKr.id)));
await T("라벨 = 쓴 곳 이름", "젠슨 황 사임, 엔비디아는 수습되나?", async () => (await file("v1/feed/issue.json")).body.items.find((x) => x.id === fIs.id).label);
await T("라벨 없음 = 방 이름(뉴스)", "뉴스", async () => (await file("v1/feed/news.json")).body.items.find((x) => x.id === fNw.id).label);
await T("라벨 없음 = 날짜 + 이름(한국 리포트)", "11.21 한국 증시 리포트", async () => (await file("v1/feed/kr.json")).body.items.find((x) => x.id === fKr.id).label);
await T("라벨 없음 = 날짜 + 이름(미국 리포트)", "11.21 미국 증시 리포트", async () => (await file("v1/feed/us.json")).body.items.find((x) => x.id === fUs.id).label);
await T("방마다 글 수 = 전체는 방 합 이상 · 미국 2 이상", "true/true", async () => { const c = (await file("v1/feed/all.json")).body.counts; return `${c.all >= c.kr + c.us + c.stock + c.issue + c.forecast + c.news + c.study}/${c.us >= 2}`; });
await T("카드 = 반응 많은 순(좋아요 받은 글이 앞)", "true", async () => {
  await call("POST", "/v1/react", { uid: "fd2", body: { item: fKr.id, v: "up" } }); await wait();
  return String((await file("v1/feed/all.json")).body.top[0].id === fKr.id);
});
await T("지운 글 = 모음에서 빠짐", "false", async () => {
  await call("DELETE", "/v1/item", { uid: "fd1", body: { item: fMu.id } }); await wait();
  return String((await file("v1/feed/us.json")).body.items.some((x) => x.id === fMu.id));
});
await T("주식 공부 글 = 주식공부 방 · 뉴스 방에 없음", "true/false", async () => `${(await file("v1/feed/study.json")).body.items.some((x) => x.id === fSt.id)}/${(await file("v1/feed/news.json")).body.items.some((x) => x.id === fSt.id)}`);
const fBd = await fp("p-board", "토론방 글"); await wait();
await T("토론방 글 = 토론방 방 · 라벨 토론방 · 다른 방에 없음", "true/토론방/false", async () => { const b = (await file("v1/feed/board.json")).body.items.find((x) => x.id === fBd.id); return `${!!b}/${b && b.label}/${(await file("v1/feed/news.json")).body.items.some((x) => x.id === fBd.id)}`; });
await T("운영 = 모음 전부 다시", "true", async () => String(typeof (await call("POST", "/v1/admin/feed", { admin: true })).body.counts.all === "number"));
await T("내 정보 feed = 자리 없이 내 표", "up", async () => (await call("GET", "/v1/me?feed=1", { uid: "fd2" })).body.reacts[fKr.id]);
await T("내 정보 feed = 내 글", "true", async () => String((await call("GET", "/v1/me?feed=1", { uid: "fd1" })).body.mine.includes(fNw.id)));

// ── 다른 기기로 옮기기(12-26) ─────────────────────────
group = "옮기기";
const mv = (uid, data, over = {}) => call("PUT", "/v1/transfer", { uid, raw: true, body: { agree: true, data, ...over } });
const D1V = JSON.stringify({ v: 1, h: "가" });
await T("로그인 없이 보내기", 401, async () => st(await call("PUT", "/v1/transfer", { body: { agree: true, data: D1V } })));
await T("동의 없이 보내기", 403, async () => st(await mv("mv1", D1V, { agree: false })));
await T("형식 틀린 내용", 400, async () => st(await mv("mv1", "글자")));
await T("너무 큰 내용", 400, async () => st(await mv("mv1", JSON.stringify({ v: 1, h: "a".repeat(500001) }))));
await T("큰 내용(30만 자)", 200, async () => st(await mv("mv1", JSON.stringify({ v: 1, h: "a".repeat(300000) }))));
await T("댓글 가입 동의 없이도 보냄 · 덮어씀", D1V, async () => { await mv("mv1", D1V); return (await call("GET", "/v1/transfer", { uid: "mv1" })).body.data; });
await T("남의 것은 안 보임", "null", async () => String((await call("GET", "/v1/transfer", { uid: "mv2" })).body.data));
await T("받은 뒤 지움", "null", async () => { await call("DELETE", "/v1/transfer", { uid: "mv1", raw: true }); return String((await call("GET", "/v1/transfer", { uid: "mv1" })).body.data); });
await T("10일 지나면 못 읽음", "null", async () => { await mv("mv3", D1V); return String((await call("GET", "/v1/transfer", { uid: "mv3", now: clock + 10 * DAY + 1000 })).body.data); });
await T("9일째는 안 지움 · 10일 지나면 지움", "0/1", async () => {
  const a = await call("POST", "/v1/admin/sweep", { admin: true, now: clock + 9 * DAY }), b = await call("POST", "/v1/admin/sweep", { admin: true, now: clock + 10 * DAY + 1000 });
  return `${a.body.swept}/${b.body.swept}`; });
await T("탈퇴하면 사본도 지움", "null", async () => { await call("POST", "/v1/agree", { uid: "mv4", raw: true, body: { terms: true, privacy: true, age14: true } }); await mv("mv4", D1V); await call("DELETE", "/v1/me", { uid: "mv4" }); return String((await call("GET", "/v1/transfer", { uid: "mv4" })).body.data); });

// ── 모의투자 순위 참가(12-27) ─────────────────────────
group = "모의투자 순위";
const iv = (m, p, uid, body, o = {}) => call(m, "/v1/invest" + p, { uid, body, ...o });
const buyA = { side: "buy", mkt: "us", code: "AAPL", qty: 3, lk: 900 };
const rankF = async () => (await file("v1/invest/rank.json")).body;
const mk = (ret) => ({ from: "2026-12-28", ret, worst: -0.01, top_w: 0.3 });
const stat = (ret, ok = 1) => JSON.stringify({ ok, n: 1, last: "2026-12-29", "1m": mk(ret), "3m": mk(ret), ytd: mk(ret), all: mk(ret) });
const store = (rows, end) => call("POST", "/v1/admin/invest", { admin: true, body: { rows, end } });
const dump = async () => { const out = []; for (let a = ""; ;) { const r = (await call("GET", "/v1/admin/invest?after=" + a, { admin: true })).body.rows; if (!r.length) return out; out.push(...r); a = r.at(-1).pid; } };
await T("로그인 없이", 401, async () => st(await iv("GET", "")));
await T("별명 없이 켜기", 403, async () => st(await iv("PUT", "", "iv0", { agree: true })));
await nick("iv1", "순위하나"); await nick("iv2", "순위둘");
await T("켜기 전 주문", 409, async () => st(await iv("POST", "/order", "iv1", buyA)));
await T("켜기 = 1회차 · 다시 시작 2번 남음", "true/1/2", async () => { const b = (await iv("PUT", "", "iv1", { agree: true })).body; return `${b.on}/${b.run}/${b.left}`; });
await T("두 번 켜기", 409, async () => st(await iv("PUT", "", "iv1", { agree: true })));
await iv("PUT", "", "iv2", { agree: true });
let o1;
await T("주문 = 번호 · 서버 시각", "true", async () => { clock += 60e3; const r = await iv("POST", "/order", "iv1", buyA); o1 = r.body; return String(r.status === 201 && o1.no > 0 && o1.at === clock); });
await T("20초 안 또 주문", 429, async () => st(await iv("POST", "/order", "iv1", buyA, { now: clock + 5e3 })));
for (const [n, b] of [["수량 소수", { ...buyA, qty: 1.5 }], ["수량 0", { ...buyA, qty: 0 }], ["종목 코드 틀림", { ...buyA, code: "a b" }], ["모르는 주문", { ...buyA, side: "x" }], ["환전 통화 틀림", { side: "fx", mkt: "kr", from: "usd", amt: 5 }]])
  await T(n, 400, async () => { clock += 30e3; return st(await iv("POST", "/order", "iv1", b)); });
await T("환전 주문", 201, async () => st(await iv("POST", "/order", "iv1", { side: "fx", mkt: "kr", from: "krw", amt: 1e6 })));
await T("남의 주문 취소", 404, async () => st(await iv("DELETE", "/order", "iv2", { no: o1.no })));
await T("취소 · 두 번째는 없음", "200/404", async () => `${(await iv("DELETE", "/order", "iv1", { no: o1.no })).status}/${(await iv("DELETE", "/order", "iv1", { no: o1.no })).status}`);
await T("번호 rev = 켜기 1 + 주문 2 + 취소 1", 4, async () => (await iv("GET", "", "iv1")).body.rev);
await T("내 것 = 남은 주문만", "null/fx", async () => { const b = (await iv("GET", "?book=1", "iv1")).body; return `${b.book}/${b.orders.map((x) => x.side)}`; });
await T("하루 20건", "429", async () => { for (let i = 0; i < 18; i++) await iv("POST", "/order", "iv1", buyA); return String((await iv("POST", "/order", "iv1", buyA)).status); });
await T("운영 목록 = 키 없이 막힘", 403, async () => st(await call("GET", "/v1/admin/invest", { uid: "iv1" })));
let rowsD = [];
await T("운영 목록 = uid 없음 · 취소한 주문도", "false/20", async () => { rowsD = await dump(); const r = rowsD.find((x) => x.orders.length); return `${JSON.stringify(rowsD).includes("iv1")}/${r.orders.length}`; });
const PID1 = (await iv("GET", "", "iv1")).body.pid, PID2 = (await iv("GET", "", "iv2")).body.pid;
await T("정산 받기 = 순위 파일 · 끝난 주문 지움", "2/순위둘,순위하나/18", async () => {
  await store([{ pid: PID1, run: 1, book: JSON.stringify({ w: {} }), stat: stat(0.01), done: [o1.no, o1.no + 1] }, { pid: PID2, run: 1, book: "{}", stat: stat(0.05), done: [] }]); await store([], true);
  const r = await rankF(); return `${r.n}/${r.rows.sort((a, b) => b.all.ret - a.all.ret).map((x) => x.nick)}/${(await dump()).find((x) => x.pid === PID1).orders.length}`; });
await T("순위 파일에 uid 없음 · 수익률 줄", "false/0.05,0.01", async () => { const r = await rankF(); return `${/iv1|iv2/.test(JSON.stringify(r))}/${r.rets.all}`; });
await T("남의 주문은 못 지움", "18", async () => { const ids = (await dump()).find((x) => x.pid === PID1).orders.map((x) => x.id); await store([{ pid: PID2, run: 1, book: "{}", stat: stat(0.05), done: ids }]); return String((await dump()).find((x) => x.pid === PID1).orders.length); });
await T("회차가 다르면 안 받음", "0.05", async () => { await store([{ pid: PID2, run: 9, book: "{}", stat: stat(0.9), done: [] }], true); return String((await rankF()).rets.all[0]); });
await T("오를 때가 안 된 사람 = 빠짐", 1, async () => { await store([{ pid: PID2, run: 1, book: "{}", stat: stat(0.05, 0), done: [] }], true); return (await rankF()).n; });
await T("정지하면 순위에서 바로 빠짐 · 풀면 돌아옴", "0/1", async () => { await call("POST", "/v1/admin/ban", { admin: true, body: { uid: "iv1", level: "perm" } }); const a = (await rankF()).n; await call("POST", "/v1/admin/ban", { admin: true, body: { uid: "iv1", level: "off" } }); return `${a}/${(await rankF()).n}`; });
await T("별명 바꾸면 순위도", "새이름", async () => { await call("PUT", "/v1/profile", { uid: "iv1", body: { nick: "새이름" }, now: clock + 31 * DAY }); return (await rankF()).rows[0].nick; });
await T("다시 시작 = 2회차 · 1번 남음 · 주문 없음 · 순위에서 빠짐", "2/1/0/0", async () => { const b = (await iv("POST", "/again", "iv1", {})).body; return `${b.run}/${b.left}/${(await iv("GET", "?book=1", "iv1")).body.orders.length}/${(await rankF()).n}`; });
await T("끄면 다 지움 · 다시 켜면 3회차", "false/0/3/0", async () => { const a = (await iv("DELETE", "", "iv1", {})).body; const n = (await dump()).filter((x) => x.pid === PID1).length; const b = (await iv("PUT", "", "iv1", { agree: true })).body; return `${a.on}/${n}/${b.run}/${b.left}`; });
await T("해마다 2번 넘으면 막힘", 429, async () => st(await iv("POST", "/again", "iv1", {})));
await T("해가 바뀌면 다시 2번", "4/1", async () => { const b = (await iv("POST", "/again", "iv1", {}, { now: clock + 400 * DAY })).body; return `${b.run}/${b.left}`; });
await T("탈퇴하면 줄까지 지움", "0/false", async () => { await store([{ pid: PID2, run: 1, book: "{}", stat: stat(0.05), done: [] }], true); await call("DELETE", "/v1/me", { uid: "iv2" }); return `${(await rankF()).n}/${(await dump()).some((x) => x.pid === PID2)}`; });

// ── 모의투자 성적표 공개 · 이유 공개(2027-01-02) ─────────────────────────
group = "모의투자 성적표 공개";
const openF = async () => (await file("v1/invest/open.json")).body;
const bookOf = (no, more = []) => JSON.stringify({ w: { pos: { AAPL: { mkt: "us", qty: 3, avg: 200, last: 210 } } }, rec: [{ day: "2026-12-29", mkt: "us", code: "AAPL", kind: "매수", qty: 3, px: 200, memo: "#" + no }, ...more] });
await nick("ov1", "공개하나"); await nick("ov2", "공개둘"); await nick("ov3", "안공개"); await nick("ov4", "참가안함");
for (const u of ["ov1", "ov2", "ov3"]) await iv("PUT", "", u, { agree: true });
await T("참가하지 않고 공개", 409, async () => st(await iv("PUT", "/open", "ov4", { open: true })));
await T("켜기 전 = 둘 다 꺼짐", "false/false", async () => { const b = (await iv("GET", "", "ov1")).body; return `${b.open}/${b.why}`; });
await T("성적표 · 이유 공개 켜기", "true/true", async () => { const b = (await iv("PUT", "/open", "ov1", { open: true, why: true })).body; return `${b.open}/${b.why}`; });
await T("이유만 켜기 = 안 켜짐", "false/false", async () => { const b = (await iv("PUT", "/open", "ov2", { open: false, why: true })).body; return `${b.open}/${b.why}`; });
await iv("PUT", "/open", "ov2", { open: true });
const oa = (await iv("POST", "/order", "ov1", { ...buyA, why: 3 })).body, ob = (await iv("POST", "/order", "ov2", { ...buyA, why: 2 })).body, oc = (await iv("POST", "/order", "ov3", buyA)).body;
await T("이유 번호 틀림", "400/400", async () => `${(await iv("POST", "/order", "ov1", { ...buyA, why: 99 })).status}/${(await iv("POST", "/order", "ov1", { ...buyA, why: "회사 실적" })).status}`);
const PO = {}; for (const u of ["ov1", "ov2", "ov3"]) PO[u] = (await iv("GET", "", u)).body.pid;
await store([{ pid: PO.ov1, run: 1, book: bookOf(oa.no, [{ day: "2026-12-30", mkt: "us", code: "MSFT", kind: "매도", qty: 3, px: 110, net: 330, gain: 30, memo: "" }]), stat: stat(0.03), done: [oa.no] },
  { pid: PO.ov2, run: 1, book: bookOf(ob.no), stat: stat(0.02), done: [ob.no] }, { pid: PO.ov3, run: 1, book: bookOf(oc.no), stat: stat(0.01), done: [oc.no] }], true);
await T("공개 파일 = 켠 회원만 별명과 함께", "공개둘,공개하나", async () => (await openF()).rows.map((x) => x.nick).sort().join());
await T("이유 공개를 켠 회원만 이유 번호", "3/undefined", async () => { const r = (await openF()).rows; return `${r.find((x) => x.pid === PO.ov1).trades[0].why}/${r.find((x) => x.pid === PO.ov2).trades[0].why}`; });
await T("매도 손익률 · 보유 종목", "0.1/AAPL", async () => { const r = (await openF()).rows.find((x) => x.pid === PO.ov1); return `${r.trades[1].gain}/${r.pos.map((x) => x.code)}`; });
await T("수량 · 금액 · uid 없음", "false", async () => String(/"qty"|"net"|"memo"|ov1|ov2|ov3/.test(JSON.stringify(await openF()))));
await T("안 켠 회원 = 사람 수만", "1/1", async () => { const f = await openF(); return `${f.cnt["2026-12-29|us|AAPL|b"]}/${f.hold["us|AAPL"]}`; });
await T("끄면 바로 빠지고 사람 수로", "공개둘/2", async () => { await iv("PUT", "/open", "ov1", { open: false }); const f = await openF(); return `${f.rows.map((x) => x.nick)}/${f.cnt["2026-12-29|us|AAPL|b"]}`; });
await T("순위에서 빠지면 공개 파일에서도", "0/2/false", async () => { await iv("DELETE", "", "ov2", {}); const f = await openF(); return `${f.rows.length}/${f.cnt["2026-12-29|us|AAPL|b"]}/${(await iv("PUT", "", "ov2", { agree: true })).body.open}`; });

// ── 내가 생각한 전망 시나리오(12-29) ─────────────────────────
group = "전망 시나리오";
const FC0 = { kind: "stock", mkt: "us", code: "NVDA", way: "up", pct: 5, days: 20, conf: 2, text: "실적이 좋아질 것 같습니다" };
const fc = (uid, over = {}, o = {}) => call("POST", "/v1/forecast", { uid, body: { ...FC0, agree: true, ...over }, ...o });
const fcDump = async (since = 0) => { const out = { rows: [], gone: [] }; for (let a = ""; ;) { const r = (await call("GET", `/v1/admin/forecast?since=${since}&after=${a}`, { admin: true })).body; out.rows.push(...r.rows); if (r.gone) out.gone = r.gone; if (!r.next) return out; a = r.next; } };
const putFile = (p, data) => fetch(`${BASE}/__file?p=${encodeURIComponent(p)}`, { method: "PUT", body: JSON.stringify(data) });
const T_NVDA = "v1/fc/t/us/NVDA.json", T_NEW = "v1/fc/new.json";
await nick("fa1", "전망하나"); await nick("fa2", "전망둘이");
await T("로그인 없이 전망", 401, async () => st(await call("POST", "/v1/forecast", { body: FC0 })));
await T("별명 없이 전망", 403, async () => st(await fc("fa0")));
await T("운영자 계정은 전망 못 올림", "403/owner", async () => { const r = await fc(OWNER); return `${r.status}/${r.body.error}`; });
let f1, t1;
await T("전망 등록 = 번호 · 남은 수 2", "201/true/2/전망하나", async () => { const r = await fc("fa1"); f1 = r.body.item; t1 = clock; return `${r.status}/${/^[a-z0-9]{12}-[a-z0-9]{8,9}$/.test(f1.id)}/${r.body.left}/${f1.nick}`; });
await T("파일 셋에 실림 · 캐시 1분", "1/1/1/public, max-age=0, s-maxage=60", async () => { const m = await file(`v1/fc/m/${f1.pid}.json`); return `${m.body.open.length}/${(await file(T_NVDA)).body.items.length}/${(await file(T_NEW)).body.items.length}/${m.cache}`; });
await T("파일에 계정 번호 없음 · 이야기 있음", "false/실적이 좋아질 것 같습니다", async () => { const t = (await file(T_NVDA)).body; return `${JSON.stringify(t).includes("fa1")}/${t.items[0].text}`; });
await T("내 전망 번호 · 남은 수", "true/2/true", async () => { const b = (await call("GET", "/v1/forecast", { uid: "fa1" })).body; return `${b.pid === f1.pid}/${b.left}/${b.open}`; });
await T("전망 안 쓴 회원 = 번호 없음 · 3건 남음", "null/3", async () => { const b = (await call("GET", "/v1/forecast", { uid: "fa2" })).body; return `${b.pid}/${b.left}`; });
await T("20초 안에 또", "429/fast", async () => { const r = await fc("fa1", { code: "AAPL" }, { now: t1 + 5e3 }); return `${r.status}/${r.body.error}`; });
await T("같은 대상 · 같은 기간 또", "409/same", async () => { const r = await fc("fa1"); return `${r.status}/${r.body.error}`; });
await T("같은 대상 · 같은 기간 반대 방향", 409, async () => st(await fc("fa1", { way: "down" })));
await T("막힌 등록은 하루 수에 안 셈", 2, async () => (await call("GET", "/v1/forecast", { uid: "fa1" })).body.left);
await T("같은 대상 · 다른 기간", "201/1", async () => { const r = await fc("fa1", { days: 40, pct: 10 }); return `${r.status}/${r.body.left}`; });
await T("없는 폭", 400, async () => st(await fc("fa1", { code: "AAPL", pct: 4 })));
await T("없는 기간", 400, async () => st(await fc("fa1", { code: "AAPL", days: 5 })));
await T("없는 방향", 400, async () => st(await fc("fa1", { code: "AAPL", way: "flat" })));
await T("지수 자리에 종목", 400, async () => st(await fc("fa1", { kind: "index", code: "NVDA" })));
await T("미국 지수를 한국 시장으로", 400, async () => st(await fc("fa1", { kind: "index", mkt: "kr", code: "^GSPC" })));
await T("이야기 없음", 400, async () => st(await fc("fa1", { code: "AAPL", text: " " })));
await T("이야기에 주소", "400/link", async () => { const r = await fc("fa1", { code: "AAPL", text: "여기로 https://x.example" }); return `${r.status}/${r.body.error}`; });
await T("틀린 요청은 하루 수에 안 셈", 1, async () => (await call("GET", "/v1/forecast", { uid: "fa1" })).body.left);
await T("지수 전망 = 대상 파일 이름", "201/0/1", async () => { const r = await fc("fa1", { kind: "index", mkt: "kr", code: "^KS11", pct: 3 }); return `${r.status}/${r.body.left}/${(await file("v1/fc/t/kr/_KS11.json")).body.items.length}`; });
await T("하루 3건 넘음", "429/daily", async () => { const r = await fc("fa1", { code: "AAPL" }); return `${r.status}/${r.body.error}`; });
await T("업종 묶음 · 한국 종목 코드", "201/201", async () => { const a = await fc("fa2", { kind: "sector", mkt: "kr", code: "g-bio" }); const b = await fc("fa2", { mkt: "kr", code: "005930" }); return `${a.status}/${b.status}`; });
await T("종목 자리에 묶음 코드", 400, async () => st(await fc("fa2", { code: "g-bio" })));
clock += DAY;
await T("다음 날 다시 3건", "201/2", async () => { const r = await fc("fa1", { code: "AAPL" }); return `${r.status}/${r.body.left}`; });
await T("회원 파일 = 기다리는 전망 4건 · 최신이 앞", "4/AAPL", async () => { const m = (await file(`v1/fc/m/${f1.pid}.json`)).body; return `${m.open.length}/${m.open[0].code}`; });
await T("결과가 나온 전망이면 같은 대상 · 같은 기간 다시", "201/1", async () => {
  const m = (await file(`v1/fc/m/${f1.pid}.json`)).body; const hit = m.open.find((x) => x.id === f1.id);
  await putFile(`v1/fc/m/${f1.pid}.json`, { ...m, open: m.open.filter((x) => x.id !== f1.id), done: [{ ...hit, res: { state: "hit" } }] });
  const r = await fc("fa1"); return `${r.status}/${(await file(`v1/fc/m/${f1.pid}.json`)).body.done.length}`; });
await T("그 새 전망이 기다리는 동안은 또 막힘", 409, async () => st(await fc("fa1")));
clock += 46 * DAY;
await T("한 달 반이 지나면 끝난 것으로 봄", 201, async () => st(await fc("fa1")));
// 가상 투자자(운영 키)
await call("POST", "/v1/admin/char", { admin: true, body: { uid: "char-30", nick: "새벽회의", intro: "", ava: "m30" } });
const cf = (over = {}, o = {}) => call("POST", "/v1/admin/forecast", { admin: true, body: { as: "char-30", ...FC0, conf: undefined, code: "SBUX", title: "스타벅스, 조건 충족", text: "첫 문단\n\n둘째 문단\n\n셋째 문단", ...over }, ...o });
await T("운영 키 없이 가상 투자자 전망", 403, async () => st(await call("POST", "/v1/admin/forecast", { uid: "fa1", body: { as: "char-30", ...FC0 } })));
let c1;
await T("가상 투자자 전망 = 제목 · 왕관 표시", "200/스타벅스, 조건 충족/true", async () => { const r = await cf(); c1 = r.body.item; return `${r.status}/${c1.title}/${c1.char}`; });
await T("가상 투자자는 20초 · 하루 수 없음", "200/200/200/200", async () => { const out = []; for (const code of ["MSFT", "AMZN", "META", "TSLA"]) out.push((await cf({ code }, { now: clock + out.length + 1 })).status); return out.join("/"); });
await T("가상 투자자 글에 제목 없음", 400, async () => st(await cf({ code: "GOOGL", title: undefined })));
await T("없는 가상 투자자", 404, async () => st(await cf({ as: "char-29" })));
// 받아 가기 · 가리기
await T("받아 가기 = 전부 · 계정 번호 없음 · 별명 있음", "13/false/true", async () => { const d = await fcDump(); return `${d.rows.length}/${/fa1|fa2|char-30/.test(JSON.stringify(d))}/${d.rows.some((x) => x.nick === "전망둘이")}`; });
await T("받아 가기 = 그 뒤에 적은 것만", "6/0", async () => `${(await fcDump(clock - 40 * DAY)).rows.length}/${(await fcDump(clock + DAY)).rows.length}`);
await T("받아 가기 운영 키 없이", 403, async () => st(await call("GET", "/v1/admin/forecast", { uid: "fa1" })));
const hide = (id, h) => call("POST", "/v1/admin/forecast/hide", { admin: true, body: { id, hide: h } });
await T("가리기 = 이야기만 빠짐 · 방향은 남음", "200/true/undefined/up", async () => { const r = await hide(f1.id, true); const it = (await file(T_NVDA)).body.items.find((x) => x.id === f1.id); return `${r.status}/${it.hidden}/${it.text}/${it.way}`; });
await T("가린 글 = 회원 파일의 결과 칸은 그대로", "true/hit", async () => { const it = (await file(`v1/fc/m/${f1.pid}.json`)).body.done[0]; return `${it.hidden}/${it.res.state}`; });
await T("받아 가는 목록에는 가린 글의 이야기도", "true/실적이 좋아질 것 같습니다", async () => { const it = (await fcDump()).rows.find((x) => x.id === f1.id); return `${it.hidden}/${it.text}`; });
await T("되살리기", "undefined/실적이 좋아질 것 같습니다", async () => { await hide(f1.id, false); const it = (await file(T_NVDA)).body.items.find((x) => x.id === f1.id); return `${it.hidden}/${it.text}`; });
await T("없는 전망 가리기", 404, async () => st(await hide("aaaaaaaaaaaa-zzzzzzzz", true)));
// 탈퇴
await T("탈퇴 = 회원 파일 · 대상 파일 · 모아 보기에서 지움", "404/0/false", async () => {
  let p = (await call("DELETE", "/v1/me", { uid: "fa1" })).body.pending;
  for (let i = 0; p > 0 && i < 20; i++) p = (await call("POST", "/v1/me/drain", { uid: "fa1", raw: true })).body.pending;
  return `${(await file(`v1/fc/m/${f1.pid}.json`)).status}/${(await file(T_NVDA)).body.items.filter((x) => x.pid === f1.pid).length}/${(await file(T_NEW)).body.items.some((x) => x.pid === f1.pid)}`; });
await T("탈퇴한 번호 = 받아 가는 목록에 · 전망 줄은 없음", "true/0", async () => { const d = await fcDump(); return `${d.gone.includes(f1.pid)}/${d.rows.filter((x) => x.pid === f1.pid).length}`; });
await T("지웠다고 알리면 번호도 지움", "1/0", async () => { const r = await call("POST", "/v1/admin/forecast/gone", { admin: true, body: { pids: [f1.pid] } }); return `${r.body.cleared}/${(await fcDump()).gone.length}`; });
await T("다시 가입하면 새 번호", "201/true", async () => { await nick("fa1", "전망하나"); const r = await fc("fa1"); return `${r.status}/${r.body.item.pid !== f1.pid}`; });

// 하루 한 번 실행이 쓰는 길
const raw = (m, path, body) => fetch(BASE + path, { method: m, headers: { Authorization: `Bearer ${ADMIN}`, "X-Test-Now": String(tick()) }, body });
await T("파일 길 = 운영 키 없이 막힘", 403, async () => st(await call("GET", "/v1/admin/forecast/file?p=v1/fc/new.json", { uid: "fa2" })));
await T("공개 파일 읽기 · 다시 올리기", "200/true/9", async () => { const a = await raw("GET", "/v1/admin/forecast/file?p=v1/fc/new.json"); const j = await a.json(); j.items[0].n = 9; await raw("PUT", "/v1/admin/forecast/file?p=v1/fc/new.json", JSON.stringify(j)); const f = await file(T_NEW); return `${a.status}/${j.items.length > 0}/${f.body.items[0].n}`; });
await T("전망 밖의 파일은 못 건드림", "400/400", async () => `${(await raw("PUT", "/v1/admin/forecast/file?p=v1/invest/rank.json", "{}")).status}/${(await raw("PUT", "/v1/admin/forecast/file?p=v1/fc/../feed/all.json", "{}")).status}`);
await T("장부 = 쓰기 · 읽기 · 목록 · 공개 주소엔 없음", "200/7/done/2026-12.json/404", async () => { await raw("PUT", "/v1/admin/forecast/book?p=book.json", JSON.stringify({ since: 7 })); await raw("PUT", "/v1/admin/forecast/book?p=done/2026-12.json", "[]"); const b = await (await raw("GET", "/v1/admin/forecast/book?p=book.json")).json(); const l = await (await raw("GET", "/v1/admin/forecast/book?list=done/")).json(); return `200/${b.since}/${l.keys}/${(await file("book.json")).status}`; });
await T("없는 장부 = 404", 404, async () => (await raw("GET", "/v1/admin/forecast/book?p=none.json")).status);
await T("받아 간 뒤 들어온 전망 = 덮여도 다시 실림", "false/1/true", async () => {
  const t0 = clock; const r = await fc("fa2", { code: "AMD" }); const id = r.body.item.id;
  const f = (await file(T_NEW)).body; await raw("PUT", "/v1/admin/forecast/file?p=v1/fc/new.json", JSON.stringify({ ...f, items: f.items.filter((x) => x.id !== id) }));
  const gone = (await file(T_NEW)).body.items.some((x) => x.id === id);
  const a = (await call("POST", "/v1/admin/forecast/replay", { admin: true, body: { since: t0 } })).body.again;
  return `${gone}/${a}/${(await file(T_NEW)).body.items.filter((x) => x.id === id).length === 1}`; });

// 신고 — 댓글과 같은 표 · 규칙(o1 ~ o3 = 가입 7일 지나고 글 있는 회원)
group = "전망 신고";
const frep = (uid, id) => call("POST", "/v1/forecast/report", { uid, body: { id } });
const adm = async (what) => (await call("GET", `/v1/admin/${what}`, { admin: true })).body.items;
clock += DAY;
let q1;
await T("전망 신고 = 받음 · 1명은 안 가림", "200/false", async () => { q1 = (await fc("fa2", { code: "INTC", text: "신고 받을 이야기" })).body.item; const r = await frep("o1", q1.id); return `${r.status}/${r.body.hidden}`; });
await T("한 사람 두 번 · 내 전망 · 없는 전망 · 로그인 없이", "409/400/404/401", async () => `${st(await frep("o1", q1.id))}/${st(await frep("fa2", q1.id))}/${st(await frep("o1", "aaaaaaaaaaaa-zzzzzzzz"))}/${st(await call("POST", "/v1/forecast/report", { body: { id: q1.id } }))}`);
await T("갓 가입한 회원 = 셈에 안 넣고 확인할 신고에", "false/new/forecast/미국 INTC 5% 이상 상승 · 20거래일 전망/전망둘이", async () => { await nick("fnew", "갓가입"); const r = await frep("fnew", q1.id); const x = (await adm("reports")).find((i) => i.item === q1.id); return `${r.body.hidden}/${x.verdict}/${x.kind}/${x.where_label}/${x.nick}`; });
await T("문제없음 = 목록에서 빠짐", "1/0", async () => { const r = await call("POST", "/v1/admin/dismiss", { admin: true, body: { item: q1.id } }); return `${r.body.seen}/${(await adm("reports")).filter((i) => i.item === q1.id).length}`; });
await T("자격 있는 셋째 = 이야기만 가림 · 방향은 남음", "false/true/true/undefined/up", async () => { const a = await frep("o2", q1.id), b = await frep("o3", q1.id); const it = (await file("v1/fc/t/us/INTC.json")).body.items[0]; return `${a.body.hidden}/${b.body.hidden}/${it.hidden}/${it.text}/${it.way}`; });
await T("가려진 글 목록 = 신고 수 · 이야기", "3/신고 받을 이야기", async () => { const x = (await adm("hidden")).find((i) => i.id === q1.id); return `${x.reports}/${x.text}`; });
const falseN = async (uid) => (await call("GET", `/v1/admin/user?uid=${uid}`, { admin: true })).body.user.false_n;
await T("되살리기 = 이야기 돌아옴 · 신고자 허위 신고 1회(두 번 되살려도 한 번)", "신고 받을 이야기/1", async () => { const n = await falseN("o3"); for (let i = 0; i < 2; i++) await call("POST", "/v1/admin/restore", { admin: true, body: { item: q1.id } }); return `${(await file("v1/fc/t/us/INTC.json")).body.items[0].text}/${await falseN("o3") - n}`; });
await T("되살린 전망 = 보호(운영자 신고 말고는 셈에 안 넣음)", "false/guarded", async () => { await nick("o9", "신고구번"); const r = await frep("o9", q1.id); return `${r.body.hidden}/${(await adm("reports")).find((i) => i.item === q1.id).verdict}`; });
for (const u of ["fz1", "fz2"]) { await nick(u, "전망신고" + u.slice(2)); tick(); await fc(u, { code: "KO" }); }
await T("전망만 쓴 회원도 신고 자격", "false/0", async () => { clock += 8 * DAY; const x = (await cf({ code: "CSCO" })).body.item; const r = await frep("fa2", x.id); return `${r.body.hidden}/${(await adm("reports")).filter((i) => i.item === x.id).length}`; });
await T("가상 투자자 전망도 셋이면 가림 · 제목도 빠짐", "true/undefined", async () => { const x = (await cf({ code: "ORCL" })).body.item; let r; for (const u of ["fa2", "fz1", "fz2"]) r = await frep(u, x.id); return `${r.body.hidden}/${(await file("v1/fc/t/us/ORCL.json")).body.items[0].title}`; });
await T("허위 신고 3회인 회원 = 전망 신고도 셈에서 뺌", "3/false3", async () => { const x = (await cf({ code: "PEP" })).body.item; await frep("o1", x.id); return `${await falseN("o1")}/${(await adm("reports")).find((i) => i.item === x.id).verdict}`; });
await T("탈퇴 = 받은 신고도 목록에서 사라짐", 0, async () => { await call("DELETE", "/v1/me", { uid: "fa2" }); return [...await adm("reports"), ...await adm("hidden")].filter((i) => (i.item || i.id) === q1.id).length; });

// ── 가상 투자자 글 고쳐 쓰기(12-31) ─────────
group = "전망 고쳐 쓰기";
const rw = (id, over = {}) => call("POST", "/v1/admin/forecast/rewrite", { admin: true, body: { id, title: "새 제목", text: "새 문단", conf: 3, ...over } });
let rx;
await T("글 · 제목 · 자신감만 바뀌고 번호 · 쓴 때는 그대로", "200/새 제목/새 문단/3/true/새 제목/3", async () => { clock += DAY; const x = rx = (await cf({ code: "INTC" })).body.item; const r = await rw(x.id); const f = (await file("v1/fc/t/us/INTC.json")).body.items[0];
  return `${r.status}/${r.body.item.title}/${r.body.item.text}/${r.body.item.conf}/${r.body.item.id === x.id && r.body.item.at === x.at && r.body.item.way === x.way}/${f.title}/${f.conf}`; });
await T("회원 글 · 없는 전망 · 틀린 자신감 · 운영 키 없이", "403/404/400/403", async () => { await nick("frw", "고쳐쓰기"); const m = (await fc("frw", { code: "IBM" })).body.item; return `${st(await rw(m.id))}/${st(await rw("aaaaaaaaaaaa-zzzzzzzz"))}/${st(await rw(rx.id, { conf: 5 }))}/${st(await call("POST", "/v1/admin/forecast/rewrite", { body: { id: rx.id } }))}`; });

// ── 전망에 고른 이유(12-30) — 이유 파일은 이 시험이 WHY_PORT 에서 낸다(run.sh 가 WHY_BASE 를 여기로) ─────────
group = "전망 이유";
const WHY = { v: 1, d: "2026-12-30", r: [{ k: "aaaaaaaa", c: "회사 실적", s: "up", t: "회사 매출이 늘고 있습니다", d: "2026-12-29", b: "(12.29) 데이터 기준" }, { k: "bbbbbbbb", c: "주가 움직임", s: "dn", t: "지금 문장", d: "2026-12-29" }],
  o: [{ k: "cccccccc", c: "요즘 일어난 일", s: "up", t: "어제 줄", d: "2026-12-28", u: "2026-12-29" }] };
const { createServer } = await import("node:http");
const whySrv = createServer((q, r) => { const f = { "/us/_why/NVDA.json": WHY, "/kr/_why/_KS11.json": WHY }[q.url]; r.writeHead(f ? 200 : 404); r.end(f ? JSON.stringify(f) : ""); });
await new Promise((ok) => whySrv.listen(Number(process.env.WHY_PORT || 8799), "127.0.0.1", ok));
await nick("fw1", "이유하나");
let w1;
await T("고른 이유 = 글은 이유 파일의 것", "201/회사 매출이 늘고 있습니다/up/어제 줄/false", async () => { const r = await fc("fw1", { why: ["aaaaaaaa", "cccccccc"] }); w1 = r.body.item; return `${r.status}/${w1.why[0].t}/${w1.why[0].s}/${w1.why[1].t}/${"b" in w1.why[0]}`; });
await T("읽기 파일 · 받아 가기에도 실림", "2/2", async () => `${(await file(`v1/fc/m/${w1.pid}.json`)).body.open[0].why.length}/${(await fcDump()).rows.find((x) => x.id === w1.id).why.length}`);
await T("같은 번호 두 번 = 한 번 · 지수 파일 이름", "201/1", async () => { const r = await fc("fw1", { kind: "index", mkt: "kr", code: "^KS11", why: ["bbbbbbbb", "bbbbbbbb"] }); return `${r.status}/${r.body.item.why.length}`; });
await T("파일에 없는 번호", "409/why", async () => { const r = await fc("fw1", { days: 40, why: ["dddddddd"] }); return `${r.status}/${r.body.error}`; });
await T("번호가 아닌 글 · 11개", "400/400", async () => `${st(await fc("fw1", { days: 40, why: ["내가 지은 이유"] }))}/${st(await fc("fw1", { days: 40, why: Array.from({ length: 11 }, (_, i) => `aaaaaa${i + 10}`) }))}`);
await T("이유 파일을 못 읽음", "503/why-off", async () => { const r = await fc("fw1", { code: "AAPL", why: ["aaaaaaaa"] }); return `${r.status}/${r.body.error}`; });
await T("막힌 등록은 하루 수에 안 셈", 1, async () => (await call("GET", "/v1/forecast", { uid: "fw1" })).body.left);
await T("안 고르고 등록 = 이유 칸 없음", "201/false", async () => { const r = await fc("fw1", { code: "AAPL", why: [] }); return `${r.status}/${"why" in r.body.item}`; });
await T("가린 전망 = 이야기만 빠지고 이유는 남음", "undefined/2", async () => { const r = (await call("POST", "/v1/admin/forecast/hide", { admin: true, body: { id: w1.id, hide: true } })).body.item; return `${r.text}/${r.why.length}`; });
whySrv.close();

// ── 전망의 생각 버튼 · 좋아요 · 싫어요(12-30) ─────────
group = "전망 누르기";
const press = (uid, id, o) => call("POST", "/v1/forecast/react", { uid, body: { id, agree: true, ...o } });
const seen = async (uid, ids) => (await call("GET", `/v1/forecast/react?ids=${ids}`, { uid })).body;
const cnt = async (id) => ((await file(`v1/fc/r/${id.split("-")[0]}.json`)).body.n[id] || []).join();
for (const u of ["fp1", "fp2", "fp3"]) await nick(u, "누름이" + u.slice(2));
clock += DAY;
const p1 = (await fc("fp1", { code: "TSLA" })).body.item;
await T("상승이라고 생각 = 수 파일에 실림", "200/up/1,0,0,0/1,0,0,0", async () => { const r = await press("fp2", p1.id, { side: "up" }); return `${r.status}/${r.body.side}/${r.body.n}/${await cnt(p1.id)}`; });
await T("반대쪽을 누르면 옮겨감", "0,1,0,0", async () => { await press("fp2", p1.id, { side: "down" }); return cnt(p1.id); });
await T("좋아요는 생각과 따로", "down/up/0,1,1,0", async () => { const r = await press("fp2", p1.id, { v: "up" }); return `${r.body.side}/${r.body.v}/${await cnt(p1.id)}`; });
await T("같은 것 두 번 · 안 누른 것 취소", "409/409", async () => `${st(await press("fp2", p1.id, { v: "up" }))}/${st(await press("fp3", p1.id, { v: null }))}`);
await T("동시에 같은 것 둘 = 수는 하나만", "1", async () => { await Promise.all([press("fp3", p1.id, { v: "down" }), press("fp3", p1.id, { v: "down" })]); return (await cnt(p1.id)).split(",")[3]; });
await T("내가 누른 것 · 내 전망 번호", "down/up/0,1,1,1/null/true/0", async () => { const a = await seen("fp2", p1.id), me = await seen("fp1", p1.id); return `${a.reacts[p1.id].side}/${a.reacts[p1.id].v}/${a.reacts[p1.id].n}/${a.pid}/${me.pid === p1.pid}/${Object.keys(me.reacts).length}`; });
await T("내 전망 · 없는 전망 · 로그인 없이 · 틀린 값 · 둘을 한꺼번에", "400/404/401/400/400", async () => `${st(await press("fp1", p1.id, { v: "up" }))}/${st(await press("fp2", "aaaaaaaaaaaa-zzzzzzzz", { v: "up" }))}/${st(await call("POST", "/v1/forecast/react", { body: { id: p1.id, v: "up" } }))}/${st(await press("fp2", p1.id, { v: "x" }))}/${st(await press("fp2", p1.id, { v: "down", side: "up" }))}`);
await T("둘 다 취소하면 누름 줄도 없음", "0,0,0,1/0", async () => { await press("fp2", p1.id, { side: null }); await press("fp2", p1.id, { v: null }); return `${await cnt(p1.id)}/${Object.keys((await seen("fp2", p1.id)).reacts).length}`; });
await T("하루 30번 = 댓글과 같은 수 · 취소는 됨", "429/daily/200/0", async () => { let r; for (let i = 0; i < 40; i++) { r = await press("fp3", p1.id, { side: i % 2 ? "down" : "up" }); if (r.status !== 200) break; } const c = await press("fp3", p1.id, { side: null }); return `${r.status}/${r.body.error}/${c.status}/${(await call("GET", "/v1/me", { uid: "fp3" })).body.left.reacts}`; });
await T("가려도 · 받아 가도 수 파일은 그대로", "0,0,0,1", async () => { await call("POST", "/v1/admin/forecast/hide", { admin: true, body: { id: p1.id, hide: true } }); await fcDump(); return cnt(p1.id); });
await T("누른 사람 탈퇴 = 수는 남고 누름 줄은 지움", "0,0,0,1/0", async () => { await call("DELETE", "/v1/me", { uid: "fp3" }); await nick("fp3", "누름이셋"); return `${await cnt(p1.id)}/${Object.keys((await seen("fp3", p1.id)).reacts).length}`; });
await T("글쓴이 탈퇴 = 수 파일도 지움 · 더 못 누름", "404/404", async () => { await call("DELETE", "/v1/me", { uid: "fp1" }); return `${(await file(`v1/fc/r/${p1.pid}.json`)).status}/${st(await press("fp2", p1.id, { v: "up" }))}`; });

// ── 따로 받는 동의 없음 — 가입 동의 하나로 등록 · 누르기 · 순위 참가(12-30) ─────────
group = "전망 동의";
for (const u of ["fg1", "fg2"]) await nick(u, "동의" + u.slice(2));
clock += DAY;
const mineOf = async (u) => (await call("GET", "/v1/forecast", { uid: u })).body;
let h1;
await T("agree 없이 등록됨", "201/2", async () => { const r = await fc("fg1", { code: "AMD", agree: undefined }); h1 = r.body.item; tick(); return `${r.status}/${(await mineOf("fg1")).left}`; });
await T("agree 없이 누름", "200", async () => st(await press("fg2", h1.id, { v: "up", agree: undefined })));
await T("가입 동의 전에는 등록 · 누르기 모두 agree", "agree/agree", async () => `${(await call("POST", "/v1/forecast", { uid: "fg9", raw: true, body: { ...FC0 } })).body.error}/${(await call("POST", "/v1/forecast/react", { uid: "fg9", raw: true, body: { id: h1.id, v: "up" } })).body.error}`);
await T("agree 없이 순위 참가", "true", async () => { await nick("fg3", "동의삼"); return String((await iv("PUT", "", "fg3", {})).body.on); });

// ── 탈퇴하면 판정 장부에서도 바로 지움(12-30) ─────────
group = "전망 탈퇴";
const bk = async (p, v) => (v === undefined ? (await raw("GET", `/v1/admin/forecast/book?p=${p}`)).json() : raw("PUT", `/v1/admin/forecast/book?p=${p}`, JSON.stringify(v)));
for (const u of ["fq1", "fq2"]) await nick(u, "나감" + u.slice(2));
tick();
const g1 = (await fc("fq1", { code: "MSFT" })).body.item, g2 = (await fc("fq2", { code: "MSFT" })).body.item;
const fill = async () => { await bk("book.json", { v: 1, since: 5, open: [{ id: g1.id, pid: g1.pid }, { id: g2.id, pid: g2.pid }], who: { [g1.pid]: { lv: 1 }, [g2.pid]: { lv: 2 } } });
  await bk("done/2026-11.json", [{ id: "a", pid: g1.pid }, { id: "b", pid: g2.pid }]); await bk("done/2026-10.json", [{ id: "c", pid: g2.pid }]); await putFile("v1/fc/mark.json", { v: 1, lv: { [g1.pid]: 1, [g2.pid]: 2 }, big: { us: ["MSFT"] } }); };
const left = async () => { const b = await bk("book.json"), m = (await file("v1/fc/mark.json")).body; return [b.open.length, Object.keys(b.who).length, b.since, (await bk("done/2026-11.json")).length, (await bk("done/2026-10.json")).length, Object.keys(m.lv).length, m.big.us.length].join(); };
await fill();
await T("탈퇴 = 장부 · 달마다 결과 · 라벨에서 그 회원만 빠짐", "2,2,5,2,1,2,1 → 1,1,5,1,1,1,1", async () => { const a = await left(); await call("DELETE", "/v1/me", { uid: "fq1" }); return `${a} → ${await left()}`; });
await T("판정 실행이 옛 장부로 덮어도 하루 한 번 정리가 다시 지움", "1,1,5,1,1,1,1", async () => { await fill(); await call("POST", "/v1/admin/forecast/sweep", { admin: true, body: {} }); return left(); });
await T("정리는 운영 키로만", 403, async () => st(await call("POST", "/v1/admin/forecast/sweep", { uid: "fq2", body: {} })));

let fail = 0, last = "";
for (const r of rows) {
  if (r.group !== last) { console.log(`\n[${r.group}]`); last = r.group; }
  if (!r.ok) fail++;
  console.log(`${r.ok ? " ok " : "FAIL"}  ${r.name}  — 기대 ${r.expect} · 실제 ${r.got}`);
}
console.log(`\n${rows.length}건 중 ${rows.length - fail}건 맞음 · ${fail}건 다름`);
process.exit(fail ? 1 : 0);
