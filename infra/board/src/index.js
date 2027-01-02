// Newfact 토론 — 쓰기 API Worker (2026-11-22)
// 기획: alphascope-docs doc/기획/댓글-토론방-기획.md · 앱 대비: doc/운영/앱-대비-설계-원칙.md
//
// 읽기는 여기를 거치지 않는다. 쓰기가 들어오면 D1(원본)을 고치고, 그 자리 JSON 파일을 R2 에 다시 올린다.
// 방문자(블로그 · 앱)는 board.newfact.app/v1/… 파일을 Cloudflare 캐시(1분)로 읽는다 → 하루 방문객 10만이어도 한도에 안 묶인다.
//
// 로그인 = Firebase ID 토큰(Authorization: Bearer). 쿠키를 쓰지 않아 앱에서도 같다.
// 규칙(Firestore 새 판 73경우를 옮김): 별명 · 제목 40 · 내용 2,000 · 20초 · 하루 글 30 · 반응 30(한국 자정) · 링크 · 연락처 막기 ·
//   한 사람 한 표 · 신고 한 번(3명이면 바로 가림) · 쓰기 정지.
// 11-29 더함(운영원칙): 글 · 답글 수정(이전 판 보관 · 가려진 글은 못 고침) · 욕설 ○○○ · 제재 단계(경고 · 기간 정지 · 영구) ·
//   탈퇴 = 내 글 · 답글 · 회원 줄까지 모두 지움 · 보관 없음(파일은 stale 표로 나눠 다시 만듦, 11-30).

import { mask, hasBad } from "./words.js";

const enc = new TextEncoder();
const DAY = 86400e3;
const KST = 9 * 3600e3;
const PAGE = 20;      // index.json 의 최신 글 수
const CHUNK = 50;     // 묶음 파일 하나의 글 수(지난 글 전부 — 버리지 않는다)
const LIMIT_WRITES = 30;
const LIMIT_REACTS = 30;
const GAP_MS = 20e3;
const NICK_DAYS = 30;
const REPORT_HIDE = 3;
const REPORT_AGE = 7 * DAY;   // 신고 자격 = 가입 7일 + 쓴 글 · 답글 1개 이상
const REPORT_DAILY = 5;       // 하루 신고 5번까지 셈에 넣음
const FALSE_MAX = 3;          // 허위 신고 기록 3회 = 그 뒤 신고는 셈에서 뺌
const REASONS = ["ad", "abuse", "privacy", "false", "etc"];
const OWNER_NICK = "Newfact";
// 가입 동의(12-01) — 이용약관 · 개인정보 수집 · 이용 · 만 14세 이상, 셋 다 받아야 회원 일(별명 · 글 · 표 · 신고)을 한다.
// 판 = 이용약관 시행일. 약관을 바꾸면 이 값을 바꾼다(옛 판 동의자는 users.agree_v 로 가린다 — 다시 받을지는 그때 정함)
const TERMS_V = "2026-12-01";
const RESERVED = ["newfact", "뉴팩트", "운영자", "관리자", "admin", "owner", "운영진",
  // 캐릭터 10명 이름(11-30) — 캐릭터를 만들기 전에도 회원이 먼저 쓰지 못하게. 캐릭터 자신은 /v1/admin/char 로 이 검사를 거치지 않는다
  "기록이", "견줌이", "실적이", "물결이", "엇박이", "새싹이", "돈길이", "채점이", "소식이", "이음이",
  // Newfact 가상 투자자 31명 별명(12-27 · 31번째 01-02, experiments/comments/personas.json) — 회원이 같은 이름을 못 쓰게. 모두 댓글을 쓴다(char-01 ~ char-31)
  "둘레길가계부", "암벽타는집사", "창원낚시꾼", "해운대파도", "애월헌책방", "마라탕수혈", "새벽택시", "연필깎는쌤", "나이트근무끝", "송도아빠",
  "편지쓰는하사", "일요일수영", "새벽수산시장", "보리차한잔", "춘천수채화", "새벽코딩", "밤배달라이더", "청송사과밭", "페달밟는고2", "일정표장인",
  "동탄영업맨", "부천분식집", "붓글씨아저씨", "가위손원장", "텃밭상추", "도서관4층", "낮잠시간", "픽셀한칸", "삼대오백", "새벽회의", "컷은아직"];

// 열쇠 = Blogger 글 번호가 아닌, 블로그 · 앱 어디서나 통하는 영문 이름
// 11-29: 시황 · 코스피 리포트 = 글마다 따로(`market-kr-2026-11-27`) — 날짜 목록 v1/{종류}/days.json 으로 지난날을 이어 본다
const KEY_RE = /^(stock-[a-z0-9.-]{1,20}|p-[a-z0-9-]{1,70}|post-[a-z0-9-]{1,70}|(market-kr|market-us|kr-report)(-20[0-9]{2}-[01][0-9]-[0-3][0-9])?)$/;
const DAY_KEY_RE = /^(market-kr|market-us|kr-report)-(20[0-9]{2}-[01][0-9]-[0-3][0-9])$/;
const AVA_RE = /^[apfgj](0[1-9]|1[0-2])$/;   // 프로필 그림 60종 = 동물 a · 히어로 p · 음식 f · 식물 g · 직업 j × 01~12
const CHAR_AVA_RE = /^m(0[1-9]|[12]\d|3[01])$/;   // Newfact 가상 투자자 얼굴 — 캐릭터 프로필(setChar)만, 회원은 못 고른다
const STK_MAX = 3;                          // 글 · 답글 하나에 스티커 3개까지(문장 속 [:키:])
const STK_RE = /\[:[a-z]+_[a-z]+:\]/g;
const NICK_RE = /^[가-힣A-Za-z0-9]{2,12}$/;
const SYM_RE = /^[A-Z0-9][A-Z0-9.-]{0,11}$/;
const ID_RE = /^[a-z0-9]{8,24}$/;
// 가상 투자자 31명(기획 댓글-캐릭터-기획.md) — Firebase 로그인이 아닌 운영 키로만 쓴다. Firebase uid 는 이 꼴이 될 수 없다
const CHAR_RE = /^char-(0[1-9]|[12][0-9]|3[01])$/;
// 오픈채팅 · 텔레그램 · 밴드 · 주소 · 휴대전화 번호(대소문자 · 줄바꿈 무관)
const BLOCK_RE = /(open\.kakao|kakao\.com\/o\/|t\.me\/|telegram|band\.us|https?:\/\/|www\.|01[016789][-. ]?[0-9]{3,4}[-. ]?[0-9]{4})/i;

// ---------------------------------------------------------------- 응답
class Fail extends Error {
  constructor(status, code, msg) { super(msg); this.status = status; this.code = code; }
}
const fail = (status, code, msg) => { throw new Fail(status, code, msg); };

function cors(req, env) {
  const origin = req.headers.get("Origin") || "";
  const ok = String(env.ALLOWED_ORIGINS || "").split(",").map((s) => s.trim()).includes(origin);
  return ok ? {
    "Access-Control-Allow-Origin": origin,
    "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
    "Access-Control-Allow-Headers": "Authorization, Content-Type",
    "Access-Control-Max-Age": "86400",
    Vary: "Origin",
  } : { Vary: "Origin" };
}
function json(data, status, extra) {
  return new Response(JSON.stringify(data), { status: status || 200, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", ...extra } });
}

// ---------------------------------------------------------------- 로그인 (Firebase ID 토큰 — 운영 콘솔 Worker 와 같은 확인)
const FB_JWKS = "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com";
let jwksCache = { at: 0, keys: [] };
const b64urlDecode = (s) => atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4));

async function fbKeys() {
  if (Date.now() - jwksCache.at < 3600e3 && jwksCache.keys.length) return jwksCache.keys;
  const j = await fetch(FB_JWKS).then((r) => (r.ok ? r.json() : { keys: [] }));
  jwksCache = { at: Date.now(), keys: j.keys || [] };
  return jwksCache.keys;
}
async function verifyFirebase(token, project) {
  const [h, p, sig] = String(token || "").split(".");
  if (!h || !p || !sig) return null;
  let head, claims;
  try { head = JSON.parse(b64urlDecode(h)); claims = JSON.parse(b64urlDecode(p)); } catch { return null; }
  if (head.alg !== "RS256" || !head.kid) return null;
  const jwk = (await fbKeys()).find((k) => k.kid === head.kid);
  if (!jwk) return null;
  const key = await crypto.subtle.importKey("jwk", jwk, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
  const raw = Uint8Array.from(b64urlDecode(sig), (x) => x.charCodeAt(0));
  if (!(await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, raw, enc.encode(`${h}.${p}`)))) return null;
  const now = Date.now() / 1000;
  if (claims.aud !== project || claims.iss !== `https://securetoken.google.com/${project}`) return null;
  if (!(claims.exp > now) || !(claims.iat <= now + 60) || !(claims.auth_time <= now + 60) || !claims.sub) return null;
  return String(claims.sub);
}

async function whoami(req, env) {
  if (env.TEST_MODE === "1" && req.headers.get("X-Test-Uid")) return req.headers.get("X-Test-Uid");   // 로컬 시험만
  const m = /^Bearer (.+)$/.exec(req.headers.get("Authorization") || "");
  const uid = m ? await verifyFirebase(m[1], env.FIREBASE_PROJECT_ID).catch(() => null) : null;
  return uid || fail(401, "login", "로그인이 필요합니다.");
}
function isAdmin(req, env) {
  const m = /^Bearer (.+)$/.exec(req.headers.get("Authorization") || "");
  return !!(env.ADMIN_KEY && m && m[1].length >= 32 && m[1] === env.ADMIN_KEY);
}

// ---------------------------------------------------------------- 검사
const kstDay = (ms) => Math.floor((ms + KST) / DAY);
const newId = () => [...crypto.getRandomValues(new Uint8Array(12))].map((b) => (b % 36).toString(36)).join("");
function str(v, name, min, max) {
  if (typeof v !== "string") fail(400, "bad", `${name} 이(가) 없습니다.`);
  const s = v.trim();
  if (s.length < min || s.length > max) fail(400, "length", `${name} 은(는) ${min}~${max}자입니다.`);
  return s;
}
function clean(s) {
  if ((s.match(STK_RE) || []).length > STK_MAX) fail(400, "stickers", `스티커는 ${STK_MAX}개까지 넣을 수 있습니다.`);
  if (BLOCK_RE.test(s)) fail(400, "link", "오픈채팅 · 텔레그램 주소와 연락처, 인터넷 주소는 올릴 수 없습니다.");
  return mask(s);   // 욕설은 막지 않고 ○○○ 로 바꿔 싣는다
}
const keyOk = (k) => (typeof k === "string" && KEY_RE.test(k) ? k : fail(400, "key", "쓸 수 없는 자리입니다."));
const idOk = (v) => (typeof v === "string" && ID_RE.test(v) ? v : fail(400, "id", "없는 글입니다."));

async function body(req, max = 20000) {
  const t = await req.text();
  if (t.length > max) fail(413, "big", "너무 깁니다.");
  try { return t ? JSON.parse(t) : {}; } catch { return fail(400, "json", "형식이 틀렸습니다."); }
}

async function userRow(env, uid) {
  return (await env.DB.prepare("SELECT * FROM users WHERE uid = ?").bind(uid).first()) || null;
}
const kstDate = (ms) => { const d = new Date(ms + KST); return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일`; };
// 제재: banned = 영구 정지 · ban_until = 기간 정지 끝(ms) · warns = 경고 수(셈만, 막지 않음)
// 동의 안 한 회원(옛 회원 · 동의 창을 닫은 사람) = 403 agree → 화면이 동의 창을 띄운다. 운영자 · 캐릭터는 받지 않음
function needAgree(env, uid, u) {
  if (uid === env.OWNER_UID || (u && u.role === "char")) return;
  if (!u || !u.agreed) fail(403, "agree", "이용약관 등에 먼저 동의해 주세요.");
}
async function agree(env, uid, now, b) {
  if (b.terms !== true || b.privacy !== true || b.age14 !== true) fail(400, "agree", "필수 항목에 모두 동의해 주세요.");
  await env.DB.prepare(`INSERT INTO users (uid, joined, agreed, agree_v) VALUES (?1, ?2, ?2, ?3)
    ON CONFLICT(uid) DO UPDATE SET agreed = ?2, agree_v = ?3`).bind(uid, now, TERMS_V).run();
  return me(env, uid, now, null);
}
function notStopped(u, now) {
  if (!u) return;
  if (u.banned) fail(403, "banned", "운영원칙 위반으로 이용이 정지된 계정입니다.");
  if (u.ban_until > now) fail(403, "suspended", `운영원칙 위반으로 ${kstDate(u.ban_until)}까지 이용이 정지되었습니다.`);
}
// gap = 20초 간격(캐릭터는 운영 키로 한 번에 몰아 올리므로 면제 — 하루 30개는 같음)
async function needWriter(env, uid, now, owner, gap = GAP_MS) {
  const u = await userRow(env, uid);
  if (owner) return u;
  needAgree(env, uid, u);
  if (!u.nick) fail(403, "nick", "별명을 먼저 정해 주세요.");
  notStopped(u, now);
  if (u.last && now - u.last < gap) fail(429, "fast", "20초 뒤에 다시 써 주세요.");
  if (u.day === kstDay(now) && u.n >= LIMIT_WRITES) fail(429, "daily", `하루 ${LIMIT_WRITES}개까지 쓸 수 있습니다.`);
  return u;
}
// 하루 수 · 20초를 한 문장으로 올린다 — 동시에 두 번 들어와도 조건이 다시 걸린다(changes = 0 이면 거절)
async function bumpWrites(env, uid, now, owner, gap = GAP_MS) {
  if (owner) return;
  const d = kstDay(now);
  const r = await env.DB.prepare(
    `UPDATE users SET n = CASE WHEN day = ?1 THEN n + 1 ELSE 1 END, day = ?1, last = ?2
     WHERE uid = ?3 AND banned = 0 AND ban_until <= ?2 AND nick IS NOT NULL AND (agreed IS NOT NULL OR role = 'char') AND last <= ?4 AND (day <> ?1 OR n < ?5)`
  ).bind(d, now, uid, now - gap, LIMIT_WRITES).run();
  if (!r.meta.changes) fail(429, "daily", "잠시 뒤에 다시 써 주세요.");
}

// ---------------------------------------------------------------- 파일 (R2 · 공개 · 1분 캐시)
const FILE_HEAD = { contentType: "application/json; charset=utf-8", cacheControl: "public, max-age=0, s-maxage=60" };

function view(row, owner) {
  if (row.deleted) return { id: row.id, deleted: true, replies: row.replies || 0, created: row.created, seq: row.seq ?? undefined };
  if (row.hidden) return { id: row.id, hidden: true, replies: row.replies || 0, created: row.created, seq: row.seq ?? undefined };
  const v = {
    id: row.id, nick: row.uid === owner ? OWNER_NICK : (row.nick || "회원"), owner: row.uid === owner || undefined,
    ava: row.uid === owner ? undefined : (row.ava || undefined),   // 프로필 그림(없으면 화면이 별명으로 정함)
    text: row.text, created: row.created, up: row.up, down: row.down,
  };
  if (row.role === "char") v.char = true;   // 화면 = 이름 옆 왕관 + 캐릭터 소개 페이지 링크(회원 별명에는 절대 안 붙음)
  if (row.edited) v.edited = row.edited;   // 화면 = 날짜 옆 작은 회색 `수정됨`
  if (row.kind === "post") Object.assign(v, { seq: row.seq, title: row.title, replies: row.replies });
  if (row.sym) v.sym = row.sym;
  if (row.where_url) v.where = { url: row.where_url, label: row.where_label || "" };
  return v;
}
const SEL = "SELECT i.*, u.nick, u.ava, u.role FROM items i LEFT JOIN users u ON u.uid = i.uid";

async function put(env, path, data) {
  await env.FILES.put(path, JSON.stringify(data), { httpMetadata: FILE_HEAD });
}
// 글 목록에서 뺄 것 = 지운 글 중 답글이 없는 것(답글이 있으면 "삭제된 글입니다" 로 남겨 답글을 지킨다)
const LISTED = "kind = 'post' AND NOT (deleted = 1 AND replies = 0)";

async function writeIndex(env, key) {
  const place = (await env.DB.prepare("SELECT posts, last_seq FROM places WHERE key = ?").bind(key).first()) || { posts: 0, last_seq: 0 };
  const rows = (await env.DB.prepare(`${SEL} WHERE i.key = ? AND ${LISTED} ORDER BY i.seq DESC LIMIT ${PAGE}`).bind(key).all()).results;
  const chunks = Math.ceil(place.last_seq / CHUNK);
  await put(env, `v1/${key}/index.json`, {
    v: 1, key, posts: place.posts, chunk_size: CHUNK, chunks,   // 묶음 파일 = b/0.json(1~50번) … b/{chunks-1}.json
    items: rows.map((r) => view(r, env.OWNER_UID)), updated: Date.now(),
  });
}
async function writeChunk(env, key, seq) {
  const n = Math.floor((seq - 1) / CHUNK);
  const rows = (await env.DB.prepare(`${SEL} WHERE i.key = ? AND i.kind = 'post' AND i.seq BETWEEN ? AND ? AND NOT (i.deleted = 1 AND i.replies = 0) ORDER BY i.seq DESC`)
    .bind(key, n * CHUNK + 1, (n + 1) * CHUNK).all()).results;
  await put(env, `v1/${key}/b/${n}.json`, { v: 1, key, chunk: n, items: rows.map((r) => view(r, env.OWNER_UID)), updated: Date.now() });
}
async function writeThread(env, key, postId) {
  const post = await env.DB.prepare(`${SEL} WHERE i.id = ?`).bind(postId).first();
  if (!post) return;
  const reps = (await env.DB.prepare(`${SEL} WHERE i.parent = ? AND i.kind = 'reply' AND i.deleted = 0 ORDER BY i.created`).bind(postId).all()).results;
  await put(env, `v1/${key}/t/${postId}.json`, { v: 1, key, post: view(post, env.OWNER_UID), replies: reps.map((r) => view(r, env.OWNER_UID)), updated: Date.now() });
}
// 날마다 새 글(시황 · 리포트) = 같은 종류의 글이 있는 날짜 목록(최신이 앞) — 오늘 글 댓글 끝에서 `11.26 증시 시황 댓글 보기` 로 이어 볼 때 쓴다
async function writeDays(env, key) {
  const m = DAY_KEY_RE.exec(key);
  if (!m) return;
  const rows = (await env.DB.prepare("SELECT key, posts FROM places WHERE key LIKE ? AND posts > 0 ORDER BY key DESC LIMIT 400").bind(`${m[1]}-%`).all()).results;
  await put(env, `v1/${m[1]}/days.json`, { v: 1, kind: m[1], days: rows.filter((r) => DAY_KEY_RE.test(r.key)).map((r) => ({ date: r.key.slice(m[1].length + 1), posts: r.posts })), updated: Date.now() });
}
// 글 하나가 바뀌면: 목록 · 그 글의 묶음 · 그 글 화면 (+ 날짜 목록). 토론방 모음 파일은 요청이 끝난 뒤 한 번에(flushFeeds)
async function refresh(env, post) {
  await Promise.all([writeIndex(env, post.key), writeChunk(env, post.key, post.seq), writeThread(env, post.key, post.id), writeDays(env, post.key)]);
  FEED_DIRTY.add("all");
  const r = roomOf(post.key);
  if (r) FEED_DIRTY.add(r);
}

// ---------------------------------------------------------------- 토론방 모음 파일 (12-23, 기획 댓글-토론방-기획.md `토론 모아보기`)
// v1/feed/{방}.json = 그 방 모든 자리의 글을 쓴 시각 최신순으로 FEED_N 개 + 카드 3개(반응 많은 순) + 방마다 글 수(화면이 글 없는 방 탭을 뺀다).
// 블로그 /p/board.html · 앱이 같이 읽는다. 더 지난 글은 그 자리 댓글 보기(v1/{열쇠}/…)에 전부 있다.
const FEED_N = 100;
const FEED_TOP = 3;
const ROOMS = {   // 방 → 열쇠 조건. 토론방 = 토론방 화면에서 바로 쓴 글(p-board, 12-23) · 한국 · 미국 증시 = 리포트 + 시황 · 주식 공부 = 강좌 글
  board: "i.key = 'p-board'",
  kr: "(i.key LIKE 'kr-report%' OR i.key LIKE 'market-kr%')",
  us: "(i.key LIKE 'market-us%' OR i.key LIKE 'post-us-stock-market-report-%')",
  stock: "i.key LIKE 'stock-%'",
  issue: "i.key LIKE 'p-issue-%'",
  forecast: "i.key LIKE 'p-forecast-%'",
  news: "(i.key LIKE 'post-%' AND i.key NOT LIKE 'post-us-stock-market-report-%' AND i.key NOT LIKE 'post-stock-basics-%' AND i.key NOT LIKE 'post-stock-myths-%')",
  study: "(i.key LIKE 'post-stock-basics-%' OR i.key LIKE 'post-stock-myths-%')",   // 주식 공부 글(주소 stock-basics- · stock-myths-, experiments/course)
};
function roomOf(key) {
  if (key === "p-board") return "board";
  if (/^(kr-report|market-kr)/.test(key)) return "kr";
  if (/^(market-us|post-us-stock-market-report-)/.test(key)) return "us";
  if (/^stock-/.test(key)) return "stock";
  if (/^p-issue-/.test(key)) return "issue";
  if (/^p-forecast-/.test(key)) return "forecast";
  if (/^post-stock-(basics|myths)-/.test(key)) return "study";
  if (/^post-/.test(key)) return "news";
  return null;   // 그 밖의 고정 페이지 = 전체 방에만
}
// 라벨 글자 = 쓴 곳 이름(where_label, 글을 쓴 페이지가 보냄). 없으면(캐릭터 글 · 옮긴 글) 이미 공개한 파일에서 찾는다:
// 핫이슈 = gh-pages issues.json 질문 제목(q) · 증시 전망 = hypo.json 제목 · 종목 = Cloudflare Pages names.json 이름 · 시황 · 리포트 = 날짜 + 이름.
// 세 파일은 이 Worker 안에 10분 기억(쓰기마다 받지 않게) — 못 받으면 방 이름으로.
const GHP = "https://cdn.jsdelivr.net/gh/red6keep-droid/alphascope@gh-pages/";
let titlesMemo = { at: 0, v: null };
async function getJson(u) {
  try { const r = await fetch(u, { cf: { cacheTtl: 600 } }); return r.ok ? await r.json() : null; } catch { return null; }
}
async function feedTitles(now) {
  if (titlesMemo.v && now - titlesMemo.at < 600e3) return titlesMemo.v;
  const [iss, hypo, names] = await Promise.all([getJson(GHP + "issues.json"), getJson(GHP + "hypo.json"), getJson("https://alpha-scope.pages.dev/names.json")]);
  const page = {}, stock = {};
  const slug = (u) => ((/\/p\/([a-z0-9-]+)\.html$/.exec(u || "") || [])[1] || "");
  for (const i of (iss && iss.issues) || []) if (slug(i.url)) page["p-" + slug(i.url)] = i.q || i.name || "";
  for (const k of ["open", "closed", "done"]) for (const h of (hypo && Array.isArray(hypo[k]) ? hypo[k] : [])) if (slug(h.url) && h.title) page["p-" + slug(h.url)] = h.title;
  for (const r of (names && names.stocks) || []) if (r.t && r.n) stock[String(r.t).toUpperCase()] = r.n;
  const v = { page, stock };
  if (iss || hypo || names) titlesMemo = { at: now, v };
  return v;
}
const DAY_NAME = { "kr-report": "한국 증시 리포트", "market-kr": "한국 증시 시황", "market-us": "미국 증시 시황" };
function feedLabel(row, room, T) {
  if (row.where_label) return row.where_label;
  let m;
  if ((m = DAY_KEY_RE.exec(row.key))) return `${m[2].slice(5, 7)}.${m[2].slice(8, 10)} ${DAY_NAME[m[1]]}`;
  if ((m = /^post-us-stock-market-report-\d{4}-(\d{2})-(\d{2})$/.exec(row.key))) return `${m[1]}.${m[2]} 미국 증시 리포트`;
  if (room === "stock") { const t = row.key.slice(6).toUpperCase(); return T.stock[t] || t; }
  if (T.page[row.key]) return T.page[row.key];
  return { board: "토론방", issue: "Hot Issue", forecast: "증시 전망", news: "뉴스", study: "주식 공부" }[room] || "";
}
const FEED_DIRTY = new Set();
async function writeFeed(env, room, counts, T) {
  const cond = room === "all" ? "1 = 1" : ROOMS[room];
  const rows = (await env.DB.prepare(`${SEL} WHERE i.kind = 'post' AND i.deleted = 0 AND i.hidden = 0 AND ${cond} ORDER BY i.created DESC LIMIT ${FEED_N}`).all()).results;
  const items = rows.map((r) => { const rm = roomOf(r.key); return Object.assign(view(r, env.OWNER_UID), { key: r.key, room: rm || "", label: feedLabel(r, rm, T) }); });
  const top = items.slice().sort((a, b) => ((b.up || 0) + (b.replies || 0)) - ((a.up || 0) + (a.replies || 0)) || b.created - a.created).slice(0, FEED_TOP);
  await put(env, `v1/feed/${room}.json`, { v: 1, room, counts, items, top, updated: Date.now() });
}
async function feedCounts(env) {
  const rows = (await env.DB.prepare("SELECT key, posts FROM places WHERE posts > 0").all()).results;
  const c = { all: 0, board: 0, kr: 0, us: 0, stock: 0, issue: 0, forecast: 0, news: 0, study: 0 };
  for (const r of rows) { c.all += r.posts; const rm = roomOf(r.key); if (rm) c[rm] += r.posts; }
  return c;
}
async function flushFeeds(env, all) {
  const rooms = all ? ["all", ...Object.keys(ROOMS)] : [...FEED_DIRTY];
  FEED_DIRTY.clear();
  if (!rooms.length) return null;
  const [counts, T] = await Promise.all([feedCounts(env), feedTitles(Date.now())]);
  for (const r of rooms) await writeFeed(env, r, counts, T);
  return counts;
}
async function postOf(env, item) {
  return item.kind === "post" ? item : await env.DB.prepare("SELECT * FROM items WHERE id = ?").bind(item.parent).first();
}

// ---------------------------------------------------------------- 쓰기
async function createPost(env, uid, now, b, gap) {
  const owner = uid === env.OWNER_UID;
  const key = keyOk(b.key);
  const title = clean(str(b.title, "제목", 1, 40));
  const text = clean(str(b.text, "내용", 1, 2000));
  const sym = b.sym == null || b.sym === "" ? null : (SYM_RE.test(b.sym) ? b.sym : fail(400, "sym", "종목 코드가 틀렸습니다."));
  let wurl = null, wlabel = null;
  if (b.where) {
    wurl = str(b.where.url, "글 주소", 1, 300);
    if (!/^https:\/\/(www\.)?newfact\.app\//.test(wurl)) fail(400, "where", "우리 블로그 글 주소만 됩니다.");
    wlabel = str(b.where.label || "", "꼬리표", 0, 40);
  }
  await needWriter(env, uid, now, owner, gap);
  await bumpWrites(env, uid, now, owner, gap);
  const id = newId();
  // 번호는 자리 칸(places)에서 한 문장으로 올려 받는다 — D1 은 쓰기를 하나씩 처리하므로 겹치지 않는다
  const [, placeRow] = await env.DB.batch([
    env.DB.prepare("INSERT INTO places (key, posts, last_seq) VALUES (?1, 1, 1) ON CONFLICT(key) DO UPDATE SET posts = posts + 1, last_seq = last_seq + 1").bind(key),
    env.DB.prepare("SELECT last_seq FROM places WHERE key = ?").bind(key),
  ]);
  const seq = placeRow.results[0].last_seq;
  await env.DB.prepare(`INSERT INTO items (id, key, kind, seq, uid, title, text, sym, where_url, where_label, created) VALUES (?, ?, 'post', ?, ?, ?, ?, ?, ?, ?, ?)`)
    .bind(id, key, seq, uid, title, text, sym, wurl, wlabel, now).run();
  const row = { id, key, kind: "post", seq };
  await refresh(env, row);
  return { item: view(await env.DB.prepare(`${SEL} WHERE i.id = ?`).bind(id).first(), env.OWNER_UID) };
}

async function createReply(env, uid, now, b, gap) {
  const owner = uid === env.OWNER_UID;
  const post = await env.DB.prepare("SELECT i.*, u.role FROM items i LEFT JOIN users u ON u.uid = i.uid WHERE i.id = ? AND i.kind = 'post'").bind(idOk(b.post)).first();
  if (!post || post.deleted) fail(404, "gone", "없는 글입니다.");
  // 캐릭터는 캐릭터 글 아래에만 답글을 단다 — 독자가 따로 쓴 글에는 안 단다. 자기 글에 달린 독자 답글에는 그 글 아래에서 답한다(12-28)
  if (CHAR_RE.test(uid) && post.role !== "char") fail(403, "char-reply", "캐릭터는 캐릭터 글에만 답글을 답니다.");
  const text = clean(str(b.text, "답글", 1, 2000));
  const sym = b.sym == null || b.sym === "" ? null : (SYM_RE.test(b.sym) ? b.sym : fail(400, "sym", "종목 코드가 틀렸습니다."));
  await needWriter(env, uid, now, owner, gap);
  await bumpWrites(env, uid, now, owner, gap);
  const id = newId();
  await env.DB.batch([
    env.DB.prepare("INSERT INTO items (id, key, kind, parent, uid, text, sym, created) VALUES (?, ?, 'reply', ?, ?, ?, ?, ?)").bind(id, post.key, post.id, uid, text, sym, now),
    env.DB.prepare("UPDATE items SET replies = replies + 1 WHERE id = ?").bind(post.id),
  ]);
  await refresh(env, post);
  return { item: view(await env.DB.prepare(`${SEL} WHERE i.id = ?`).bind(id).first(), env.OWNER_UID) };
}

// 하루 30번을 하나 쓴다 — 댓글과 전망이 같이 쓰는 수
async function takeReact(env, uid, now, what) {
  await env.DB.prepare("INSERT INTO users (uid, joined) VALUES (?, ?) ON CONFLICT(uid) DO NOTHING").bind(uid, now).run();
  const r = await env.DB.prepare(
    "UPDATE users SET rn = CASE WHEN rday = ?1 THEN rn + 1 ELSE 1 END, rday = ?1 WHERE uid = ?2 AND banned = 0 AND ban_until <= ?4 AND (rday <> ?1 OR rn < ?3)"
  ).bind(kstDay(now), uid, LIMIT_REACTS, now).run();
  if (!r.meta.changes) fail(429, "daily", `${what} 하루 ${LIMIT_REACTS}번까지입니다.`);
}
// v = 'up' | 'down' | null(취소). 바꾸기 · 새 표는 하루 30번을 쓰고, 취소는 돌려주지 않는다(11-21 확정)
async function react(env, uid, now, b) {
  const item = await env.DB.prepare("SELECT * FROM items WHERE id = ?").bind(idOk(b.item)).first();
  if (!item || item.deleted) fail(404, "gone", "없는 글입니다.");
  const v = b.v === null ? null : (b.v === "up" || b.v === "down" ? b.v : fail(400, "v", "좋아요 · 싫어요만 됩니다."));
  if (v && item.uid === uid) fail(400, "self", "내 글에는 좋아요 · 싫어요를 누를 수 없습니다.");   // 11-29 사용자
  const ru = await userRow(env, uid);
  needAgree(env, uid, ru);
  notStopped(ru, now);
  const old = await env.DB.prepare("SELECT v FROM reacts WHERE item = ? AND uid = ?").bind(item.id, uid).first();
  const was = old ? old.v : null;
  if (was === v) fail(409, "same", v ? "이미 눌렀습니다." : "누른 적이 없습니다.");
  if (v) await takeReact(env, uid, now, "좋아요 · 싫어요는");
  const du = (v === "up" ? 1 : 0) - (was === "up" ? 1 : 0);
  const dd = (v === "down" ? 1 : 0) - (was === "down" ? 1 : 0);
  await env.DB.batch([
    v ? env.DB.prepare("INSERT INTO reacts (item, uid, v, created) VALUES (?1, ?2, ?3, ?4) ON CONFLICT(item, uid) DO UPDATE SET v = ?3, created = ?4").bind(item.id, uid, v, now)
      : env.DB.prepare("DELETE FROM reacts WHERE item = ? AND uid = ?").bind(item.id, uid),
    env.DB.prepare("UPDATE items SET up = MAX(0, up + ?), down = MAX(0, down + ?) WHERE id = ?").bind(du, dd, item.id),
  ]);
  await refresh(env, await postOf(env, item));
  const after = await env.DB.prepare("SELECT up, down FROM items WHERE id = ?").bind(item.id).first();
  return { item: item.id, v, up: after.up, down: after.down };
}

// 허위 신고 거르기(기획 3-6절 · 11-27 장치 넷 확정 · 11-30 넣음): 신고는 늘 받고 늘 `신고를 받았습니다`.
// 서버는 3명 자동 가림 셈에 넣을지만 가른다 — 안 넣은 신고는 운영자 `확인할 신고`(/v1/admin/reports)에만. 판정은 신고 줄 verdict 에 남긴다.
//   ok = 셈에 넣음 · guarded = 운영자가 되살린 글 · false3 = 허위 신고 3회 · new = 가입 7일 안 · no-post = 쓴 글 · 답글 없음 · daily = 그날 6번째부터
async function reportVerdict(env, uid, now, item, wrote) {
  if (uid === env.OWNER_UID) return "ok";
  const u = await userRow(env, uid);
  if (item.guard) return "guarded";
  if ((u.false_n || 0) >= FALSE_MAX) return "false3";
  if (!(u.joined <= now - REPORT_AGE)) return "new";
  if (!wrote && !(await env.DB.prepare("SELECT 1 FROM items WHERE uid = ? AND deleted = 0 LIMIT 1").bind(uid).first())) return "no-post";
  if (u.pn > REPORT_DAILY) return "daily";
  return "ok";
}
async function report(env, uid, now, b) {
  const item = await env.DB.prepare("SELECT * FROM items WHERE id = ?").bind(idOk(b.item)).first();
  if (!item || item.deleted) fail(404, "gone", "없는 글입니다.");
  const why = b.why == null ? "etc" : (REASONS.includes(b.why) ? b.why : fail(400, "why", "신고 이유가 틀렸습니다."));   // 11-28 시안 C = 이유 고르기 없음
  if (item.uid === uid) fail(400, "self", "내 글은 신고할 수 없습니다.");
  let hidden = !!item.hidden;
  if (await takeReport(env, uid, now, item, why) && !hidden) {   // 3명째 = 그 자리에서 바로 가린다(봇을 기다리지 않음)
    await env.DB.prepare("UPDATE items SET hidden = 1 WHERE id = ?").bind(item.id).run();
    await refresh(env, await postOf(env, item));
    hidden = true;
  }
  return { item: item.id, reported: true, hidden };
}
// 신고 한 줄 받기(댓글 · 전망 공용) — 자격 확인 · 하루 수 · 판정을 남기고, 셈에 든 신고가 3명째면 true. item = {id, guard} · wrote = 댓글 말고 다른 글(전망)을 쓴 회원
async function takeReport(env, uid, now, item, why, wrote) {
  if (uid !== env.OWNER_UID) { const pu = await userRow(env, uid); needAgree(env, uid, pu); notStopped(pu, now); }   // 정지된 계정은 신고도 못 함(11-30 사용자 — 정지 뒤 남의 글 가리기 막기)
  if (await env.DB.prepare("SELECT 1 FROM reports WHERE item = ? AND uid = ?").bind(item.id, uid).first()) fail(409, "same", "이미 신고했습니다.");
  const d = kstDay(now);
  await env.DB.batch([
    env.DB.prepare("INSERT INTO users (uid, joined) VALUES (?, ?) ON CONFLICT(uid) DO NOTHING").bind(uid, now),
    env.DB.prepare("UPDATE users SET pn = CASE WHEN pday = ?1 THEN pn + 1 ELSE 1 END, pday = ?1 WHERE uid = ?2").bind(d, uid),
  ]);
  const verdict = await reportVerdict(env, uid, now, item, wrote);
  const counted = verdict === "ok" ? 1 : 0;
  const r = await env.DB.prepare("INSERT INTO reports (item, uid, why, created, counted, verdict) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING")
    .bind(item.id, uid, why, now, counted, verdict).run();
  if (!r.meta.changes) fail(409, "same", "이미 신고했습니다.");
  const n = (await env.DB.prepare("SELECT COUNT(*) AS n FROM reports WHERE item = ? AND counted = 1").bind(item.id).first()).n;
  return !!counted && n >= REPORT_HIDE;
}

// 수정(11-29): 내 글 · 답글만. 고치기 전 판은 post_edits 에 남긴다(운영자만 봄) —
// 신고 · 임시조치 · 시세조종 확인은 신고 때 판으로 본다. 가려진 글은 운영자 확인이 끝날 때까지 못 고친다.
// 횟수 · 기간 제한 없음 · 하루 30개 셈에 안 넣음. 같은 글을 20초 안에 또 고치는 것만 막는다(파일 다시 만들기 몰림 방지).
async function editItem(env, uid, now, b) {
  const item = await env.DB.prepare("SELECT * FROM items WHERE id = ?").bind(idOk(b.item)).first();
  if (!item || item.deleted) fail(404, "gone", "없는 글입니다.");
  if (item.uid !== uid) fail(403, "not-mine", "내 글만 고칠 수 있습니다.");
  if (item.hidden) fail(403, "hidden", "가려진 글은 운영자 확인이 끝난 뒤 고칠 수 있습니다.");
  if (uid !== env.OWNER_UID) { const eu = await userRow(env, uid); needAgree(env, uid, eu); notStopped(eu, now); }
  if (item.edited && now - item.edited < GAP_MS) fail(429, "fast", "20초 뒤에 다시 고쳐 주세요.");
  const isPost = item.kind === "post";
  const text = clean(str(b.text, isPost ? "내용" : "답글", 1, 2000));
  const title = isPost ? clean(str(b.title, "제목", 1, 40)) : null;
  const sym = b.sym === undefined ? item.sym : (b.sym == null || b.sym === "" ? null : (SYM_RE.test(b.sym) ? b.sym : fail(400, "sym", "종목 코드가 틀렸습니다.")));
  if (text === item.text && title === item.title && sym === item.sym) {
    return { item: view(await env.DB.prepare(`${SEL} WHERE i.id = ?`).bind(item.id).first(), env.OWNER_UID), same: true };
  }
  const [, r] = await env.DB.batch([
    env.DB.prepare("INSERT INTO post_edits (item, title, text, sym, at) VALUES (?, ?, ?, ?, ?)").bind(item.id, item.title, item.text, item.sym, now),
    env.DB.prepare("UPDATE items SET title = ?, text = ?, sym = ?, edited = ? WHERE id = ? AND deleted = 0 AND hidden = 0").bind(title, text, sym, now, item.id),
  ]);
  if (!r.meta.changes) fail(409, "changed", "그사이 글이 가려지거나 지워졌습니다.");
  await refresh(env, await postOf(env, item));
  return { item: view(await env.DB.prepare(`${SEL} WHERE i.id = ?`).bind(item.id).first(), env.OWNER_UID) };
}

// 탈퇴(운영원칙 1-4, 11-29): 내 글 · 답글을 모두 지운다(답글 달린 글은 '삭제된 글입니다' 로 남아 남의 답글을 지킨다).
// 별명 · 소개 · 이전 판 · 내 표 · 내가 한 신고 · 내 글이 받은 신고 · 회원 줄(제재 · 하루 수 포함)까지 모두 지운다 — 보관 없음(11-30 밤 사용자 결정,
// 다시 가입하면 새 회원 · 정지도 풀림). '삭제된 글입니다' 로 남는 자리의 계정 번호도 비운다(uid = '').
// 고칠 파일이 많으면 stale 표에 적고 DRAIN 개씩 — 남은 수를 돌려주면 앱 · 테마가 0 이 될 때까지 다시 부른다.
const DRAIN = 60;
async function leave(env, uid, now) {
  if (uid === env.OWNER_UID) fail(400, "owner", "운영자 계정은 탈퇴할 수 없습니다.");
  const inv = await investRow(env, uid);
  await env.DB.batch([
    env.DB.prepare(`INSERT OR IGNORE INTO stale (post, key, seq)
      SELECT DISTINCT p.id, p.key, p.seq FROM items i JOIN items p ON p.id = CASE WHEN i.kind = 'post' THEN i.id ELSE i.parent END
      WHERE i.uid = ?1 AND i.deleted = 0`).bind(uid),
    env.DB.prepare(`UPDATE items SET replies = MAX(0, replies - (SELECT COUNT(*) FROM items r WHERE r.parent = items.id AND r.kind = 'reply' AND r.uid = ?1 AND r.deleted = 0))
      WHERE id IN (SELECT parent FROM items WHERE uid = ?1 AND kind = 'reply' AND deleted = 0)`).bind(uid),
    env.DB.prepare(`UPDATE places SET posts = MAX(0, posts - (SELECT COUNT(*) FROM items WHERE items.key = places.key AND uid = ?1 AND kind = 'post' AND deleted = 0))
      WHERE key IN (SELECT key FROM items WHERE uid = ?1 AND kind = 'post' AND deleted = 0)`).bind(uid),
    env.DB.prepare("DELETE FROM post_edits WHERE item IN (SELECT id FROM items WHERE uid = ?)").bind(uid),
    env.DB.prepare("UPDATE items SET deleted = 1, text = '', title = NULL, sym = NULL WHERE uid = ? AND deleted = 0").bind(uid),
    env.DB.prepare("DELETE FROM reacts WHERE uid = ?").bind(uid),
    env.DB.prepare("DELETE FROM nicks WHERE uid = ?").bind(uid),
    env.DB.prepare("DELETE FROM reports WHERE uid = ?1 OR item IN (SELECT id FROM items WHERE uid = ?1)").bind(uid),
    env.DB.prepare("UPDATE items SET uid = '' WHERE uid = ?").bind(uid),
    env.DB.prepare("DELETE FROM users WHERE uid = ?").bind(uid),
    env.DB.prepare("DELETE FROM transfers WHERE uid = ?").bind(uid),
    env.DB.prepare("DELETE FROM invest_orders WHERE uid = ?").bind(uid),
    env.DB.prepare("DELETE FROM invest_why WHERE uid = ?").bind(uid),
    env.DB.prepare("DELETE FROM invest WHERE uid = ?").bind(uid),
  ]);
  if (inv && inv.stat) await writeRank(env, now);
  await fcLeave(env, uid, now);
  return { left: true, pending: await drainAll(env) };
}
// ---------------------------------------------------------------- 다른 기기로 옮기기 (MY 페이지, 2026-12-26)
// 회원마다 사본 하나 — 다시 보내면 덮어쓰고, 받으면 화면이 DELETE 로 지운다. 10일이 지나면 읽기를 막고 하루 한 번 실행이 지운다.
// 댓글 회원이 아니어도 쓴다(보내기 전에 옮기기 동의를 따로 받는다). 내용은 풀어 보지 않고 크기만 잰다 · 운영 주소로 보는 길 없음.
const KEEP_MOVE = 10 * 86400e3, MOVE_MAX = 500000;
async function moveSend(env, uid, now, b) {
  if (b.agree !== true) fail(403, "agree", "옮기기 동의가 필요합니다.");
  if (typeof b.data !== "string" || !b.data || b.data.length > MOVE_MAX) fail(400, "data", "보낼 내용이 없거나 너무 큽니다.");
  try { if (!JSON.parse(b.data).v) throw 0; } catch { fail(400, "data", "보낼 내용의 형식이 틀렸습니다."); }
  await env.DB.prepare("INSERT INTO transfers (uid, data, sent) VALUES (?1, ?2, ?3) ON CONFLICT(uid) DO UPDATE SET data = ?2, sent = ?3").bind(uid, b.data, now).run();
  return { sent: now, until: now + KEEP_MOVE };
}
async function moveGet(env, uid, now) {
  const r = await env.DB.prepare("SELECT data, sent FROM transfers WHERE uid = ? AND sent > ?").bind(uid, now - KEEP_MOVE).first();
  return r ? { data: r.data, sent: r.sent, until: r.sent + KEEP_MOVE } : { data: null };
}
const moveDrop = (env, uid) => env.DB.prepare("DELETE FROM transfers WHERE uid = ?").bind(uid).run().then(() => ({ gone: true }));
const moveSweep = (env, now) => env.DB.prepare("DELETE FROM transfers WHERE sent <= ?").bind(now - KEEP_MOVE).run().then((r) => ({ swept: r.meta.changes }));

// ---------------------------------------------------------------- 모의투자 순위 참가 (2026-12-27, 화면 = experiments/my-stocks/invest_me.js)
// 참가(내 수익 공개)를 켠 회원의 주문만 받는다. 체결 · 평가는 여기서 하지 않는다 — 하루 한 번 실행(experiments/mock-invest/readers.js)이
// 주문의 서버 시각과 종가로 셈해 지갑(book) · 성적(stat)을 돌려주고, 여기는 순위 파일(v1/invest/rank.json)만 만든다.
// pid = 순위 파일에 싣는 무작위 번호(uid 는 어디에도 내보내지 않음) · rev = 주문 · 취소 · 정산마다 1 — 화면이 자기 사본이 낡았는지 본다.
// 성적표 공개(open, 2027-01-02) = 켠 회원만 매수 · 매도한 종목 · 날이 공개 파일(v1/invest/open.json)에 별명과 함께 실린다. 이유 공개(why) = 그 회원이 켠 뒤 주문에 고른
// 이유 갈래 번호(글이 아니라 목록의 차례 — 매수 · 매도 목록은 화면에 있고 뒤에만 붙인다)만 받는다. 메모는 어느 때도 받지 않는다.
const INVEST_WHY = 9;
const INVEST_DAILY = 20, INVEST_AGAIN = 2, RANK_MAX = 50, RANK_KEYS = ["1m", "3m", "ytd", "all"];
const kstIso = (ms) => new Date(ms + KST).toISOString().slice(0, 10);
const investRow = (env, uid) => env.DB.prepare("SELECT uid, pid, on_, run, start, y, yn, rev, stat, open, why FROM invest WHERE uid = ?").bind(uid).first();
const investLeft = (r, now) => (r && r.y === kstIso(now).slice(0, 4) ? Math.max(0, INVEST_AGAIN - r.yn) : INVEST_AGAIN);
const investOut = (r, now) => (r && r.on_ ? { on: true, pid: r.pid, run: r.run, start: r.start, rev: r.rev, left: investLeft(r, now), stat: r.stat ? JSON.parse(r.stat) : null, open: !!r.open, why: !!r.why } : { on: false, left: investLeft(r, now), before: !!r });
// 회원 일(모의투자 · 전망)을 할 수 있나 — 가입 동의 · 별명 · 정지 아님. 회원 줄을 돌려준다
async function needMember(env, uid, now) {
  const u = await userRow(env, uid);
  needAgree(env, uid, u);
  if (!u || !u.nick) fail(403, "nick", "별명을 먼저 정해 주세요.");
  notStopped(u, now);
  return u;
}
async function investGet(env, uid, now, book) {
  const r = await investRow(env, uid), out = investOut(r, now);
  if (book && out.on) {
    const [b, o] = await env.DB.batch([env.DB.prepare("SELECT book FROM invest WHERE uid = ?").bind(uid),
      env.DB.prepare("SELECT id, side, mkt, code, qty, amt, frm, lk, at FROM invest_orders WHERE uid = ? AND off IS NULL ORDER BY id").bind(uid)]);
    out.book = b.results[0].book ? JSON.parse(b.results[0].book) : null;
    out.orders = o.results;
  }
  return out;
}
// 켜기(again 없음) · 다시 시작(again) — 둘 다 10억원으로 시작하는 새 지갑. 처음 켜는 것만 다시 시작 수를 쓰지 않는다
async function investStart(env, uid, now, b, again) {
  await needMember(env, uid, now);
  const r = await investRow(env, uid);
  if (again ? !(r && r.on_) : r && r.on_) fail(409, "state", again ? "순위에 참가하고 있지 않습니다." : "이미 순위에 참가하고 있습니다.");
  const start = kstIso(now), y = start.slice(0, 4);
  if (r && investLeft(r, now) < 1) fail(429, "again", `다시 시작은 해마다 ${INVEST_AGAIN}번입니다.`);
  await env.DB.batch([
    env.DB.prepare("DELETE FROM invest_orders WHERE uid = ?").bind(uid),
    env.DB.prepare("DELETE FROM invest_why WHERE uid = ?").bind(uid),
    r ? env.DB.prepare("UPDATE invest SET on_ = 1, run = run + 1, start = ?2, y = ?3, yn = ?4, rev = rev + 1, book = NULL, stat = NULL, agreed = ?5 WHERE uid = ?1")
      .bind(uid, start, y, r.y === y ? r.yn + 1 : 1, now)
      : env.DB.prepare("INSERT INTO invest (uid, pid, on_, run, start, y, yn, rev, agreed) VALUES (?1, ?2, 1, 1, ?3, ?4, 0, 1, ?5)").bind(uid, newId(), start, y, now),
  ]);
  if (r && r.stat) await writeRank(env, now);
  return investOut(await investRow(env, uid), now);
}
// 끄기 = 주문 · 지갑 · 성적을 지운다. 회차와 올해 다시 시작한 수만 남는다(껐다 켜서 순위를 씻지 못하게)
async function investOff(env, uid, now) {
  const r = await investRow(env, uid);
  if (r && r.on_) {
    await env.DB.batch([env.DB.prepare("DELETE FROM invest_orders WHERE uid = ?").bind(uid),
      env.DB.prepare("DELETE FROM invest_why WHERE uid = ?").bind(uid),
      env.DB.prepare("UPDATE invest SET on_ = 0, open = 0, why = 0, book = NULL, stat = NULL, rev = rev + 1 WHERE uid = ?").bind(uid)]);
    if (r.stat) await writeRank(env, now);
  }
  return investOut(await investRow(env, uid), now);
}
// 성적표 공개 · 이유 공개 스위치 — 참가 중인 회원만. 이유 공개는 성적표 공개가 켜져 있을 때만 켜진다. 끄면 공개 파일에서 바로 빠진다
async function investOpen(env, uid, now, b) {
  await needMember(env, uid, now);
  const open = b.open ? 1 : 0, why = open && b.why ? 1 : 0;
  const r = await env.DB.prepare("UPDATE invest SET open = ?2, why = ?3 WHERE uid = ?1 AND on_ = 1 RETURNING stat").bind(uid, open, why).first();
  if (!r) fail(409, "state", "순위에 참가하고 있지 않습니다.");
  if (r.stat) await writeRank(env, now);
  return investOut(await investRow(env, uid), now);
}
async function investOrder(env, uid, now, b) {
  await needMember(env, uid, now);
  const num = (v, max) => (typeof v === "number" && v > 0 && v <= max ? v : fail(400, "amount", "수량 · 금액이 틀렸습니다."));
  if (!["buy", "sell", "fx"].includes(b.side) || !["kr", "us"].includes(b.mkt)) fail(400, "side", "주문 내용이 틀렸습니다.");
  const fx = b.side === "fx";
  if (fx ? b.from !== (b.mkt === "kr" ? "krw" : "usd") : !SYM_RE.test(b.code || "")) fail(400, "sym", "종목 코드가 틀렸습니다.");
  const qty = fx ? null : num(b.qty, 1e12), amt = fx ? num(b.amt, 1e15) : null, lk = b.side === "buy" ? num(b.lk, 1e15) : null;
  if (qty !== null && !Number.isInteger(qty)) fail(400, "amount", "수량은 1주 단위입니다.");
  const why = fx || b.why == null ? 0 : (Number.isInteger(b.why) && b.why >= 1 && b.why <= INVEST_WHY ? b.why : fail(400, "why", "고른 이유가 틀렸습니다."));
  const d = kstDay(now);   // 하루 수 · 20초를 한 문장으로(bumpWrites 와 같은 방식)
  const up = await env.DB.prepare(`UPDATE invest SET n = CASE WHEN day = ?2 THEN n + 1 ELSE 1 END, day = ?2, last = ?3, rev = rev + 1
    WHERE uid = ?1 AND on_ = 1 AND last <= ?4 AND (day <> ?2 OR n < ?5) RETURNING rev, why`).bind(uid, d, now, now - GAP_MS, INVEST_DAILY).first();
  if (!up) {
    const r = await env.DB.prepare("SELECT on_, last FROM invest WHERE uid = ?").bind(uid).first();
    if (!r || !r.on_) fail(409, "state", "순위에 참가하고 있지 않습니다.");
    if (now - r.last < GAP_MS) fail(429, "fast", "20초 뒤에 다시 주문해 주세요.");
    fail(429, "daily", `주문은 하루 ${INVEST_DAILY}건까지 할 수 있습니다.`);
  }
  const o = await env.DB.prepare("INSERT INTO invest_orders (uid, side, mkt, code, qty, amt, frm, lk, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id")
    .bind(uid, b.side, b.mkt, fx ? null : b.code, qty, amt, fx ? b.from : null, lk, now).first();
  if (why && up.why) await env.DB.prepare("INSERT INTO invest_why (id, uid, why) VALUES (?, ?, ?)").bind(o.id, uid, why).run();   // 이유 공개를 켠 회원의 주문만
  return { no: o.id, at: now, rev: up.rev };
}
// 취소 = 취소한 때만 적는다. 장 마감 뒤에 온 취소는 정산이 받아들이지 않는다(readers.js — 달력은 거기에만 있음)
async function investCancel(env, uid, now, b) {
  const [c, r] = await env.DB.batch([
    env.DB.prepare("UPDATE invest_orders SET off = ?3 WHERE id = ?1 AND uid = ?2 AND off IS NULL").bind(Number(b.no) || 0, uid, now),
    env.DB.prepare("UPDATE invest SET rev = rev + 1 WHERE uid = ?1 AND changes() > 0 RETURNING rev").bind(uid),
  ]);
  if (!c.meta.changes) fail(404, "gone", "이미 체결됐거나 없는 주문입니다.");
  return { no: Number(b.no), at: now, rev: r.results[0].rev };
}
// 순위 파일 — 기간마다 50위까지의 줄 + 참가자 모두의 수익률(이름 없이, 화면이 자기 순위를 셈). 정지된 회원은 뺀다
async function writeRank(env, now) {
  const rows = (await env.DB.prepare(`SELECT i.pid, i.run, i.start, i.stat, u.nick, u.ava FROM invest i JOIN users u ON u.uid = i.uid
    WHERE i.on_ = 1 AND i.stat IS NOT NULL AND u.nick IS NOT NULL AND u.banned = 0 AND u.ban_until <= ?`).bind(now).all()).results
    .map(({ stat, ...r }) => ({ ...r, ...JSON.parse(stat) })).filter((r) => r.ok);
  const top = new Set(), rets = {};
  for (const k of RANK_KEYS) {
    const by = rows.slice().sort((a, b) => b[k].ret - a[k].ret);
    rets[k] = by.map((r) => r[k].ret);
    by.slice(0, RANK_MAX).forEach((r) => top.add(r.pid));
  }
  await put(env, "v1/invest/rank.json", { v: 1, n: rows.length, rets, rows: rows.filter((r) => top.has(r.pid)).map(({ ok, last, ...r }) => ({ ...r, ava: r.ava || undefined })), updated: now });
  await writeOpen(env, now, rows, top);
  return { listed: rows.length };
}
// 공개 파일 — 순위에 오른 회원 가운데 ① 성적표 공개를 켠 회원(순위 줄에 실린 사람만) = 별명 · 보유 종목 · 매수 · 매도 줄(날 · 종목 · 체결 가격 · 매도 손익률 · 이유 갈래 번호)
// ② 나머지 = 종목 · 날마다 사람 수만(이름 · 번호 없음). 수량 · 금액은 싣지 않는다. 사람 수에 드는 회원 = 성적표 공개를 켰거나, 사람 수 세기를 적은 안내에 동의한 회원
// (INVEST_COUNT_FROM = 그 안내를 올린 때 ms — 값이 없으면 아무도 세지 않는다).
async function writeOpen(env, now, ranked, top) {
  const ok = new Map(ranked.map((r) => [r.pid, r])), from = Number(env.INVEST_COUNT_FROM) || 9e15;
  const bs = ok.size ? (await env.DB.prepare("SELECT uid, pid, open, why, book FROM invest WHERE on_ = 1 AND book IS NOT NULL AND (open = 1 OR agreed >= ?)").bind(from).all()).results.filter((b) => ok.has(b.pid)) : [];
  const whys = new Map(bs.some((b) => b.open && b.why) ? (await env.DB.prepare("SELECT w.id, w.why FROM invest_why w JOIN invest i ON i.uid = w.uid WHERE i.on_ = 1 AND i.open = 1 AND i.why = 1").all()).results.map((w) => [w.id, w.why]) : []);
  const rows = [], cnt = {}, hold = {};
  for (const b of bs) {
    const k = JSON.parse(b.book), pos = Object.entries((k.w || {}).pos || {}), rec = (k.rec || []).filter((x) => x.code && x.px > 0 && (x.kind === "매수" || x.gain != null));
    if (b.open && top.has(b.pid)) {
      const r = ok.get(b.pid);
      rows.push({ pid: b.pid, nick: r.nick, ava: r.ava || undefined, pos: pos.map(([code, p]) => ({ mkt: p.mkt, code, avg: p.avg })),
        trades: rec.map((x) => {
          const t = { day: x.day, mkt: x.mkt, code: x.code, kind: x.kind, px: x.px }, id = /^#(\d+)$/.exec(x.memo || ""), w = b.why && id ? whys.get(Number(id[1])) : 0;
          if (x.kind !== "매수" && x.net > x.gain) t.gain = Math.round((x.gain / (x.net - x.gain)) * 1e4) / 1e4;
          if (w) t.why = w;
          return t;
        }) });
      continue;
    }
    new Set(rec.map((x) => [x.day, x.mkt, x.code, x.kind === "매수" ? "b" : "s"].join("|"))).forEach((key) => { cnt[key] = (cnt[key] || 0) + 1; });
    pos.forEach(([code, p]) => { const key = p.mkt + "|" + code; hold[key] = (hold[key] || 0) + 1; });
  }
  await put(env, "v1/invest/open.json", { v: 1, rows, cnt, hold, updated: now });
}
// 정산 실행이 부르는 둘(운영 키) — 참가자 20명씩 지갑 · 주문 주기 / 셈한 지갑 · 성적 받기. 그사이 끄거나 다시 시작한 사람(run 이 다름)은 건너뛴다
async function investDump(env, after) {
  const rows = (await env.DB.prepare("SELECT uid, pid, run, start, book FROM invest WHERE on_ = 1 AND pid > ? ORDER BY pid LIMIT 20").bind(after).all()).results;
  if (!rows.length) return { rows: [] };
  const os = (await env.DB.prepare(`SELECT id, uid, side, mkt, code, qty, amt, frm, lk, at, off FROM invest_orders WHERE uid IN (${rows.map(() => "?").join(",")}) ORDER BY id`).bind(...rows.map((r) => r.uid)).all()).results;
  return { rows: rows.map(({ uid, ...r }) => ({ ...r, orders: os.filter((o) => o.uid === uid).map(({ uid: _, ...o }) => o) })) };
}
async function investStore(env, now, b) {
  const st = [];
  for (const r of b.rows || []) {
    st.push(env.DB.prepare("UPDATE invest SET book = ?3, stat = ?4, rev = rev + 1 WHERE pid = ?1 AND run = ?2 AND on_ = 1").bind(r.pid, r.run, r.book, r.stat));
    if (r.done.length) st.push(env.DB.prepare("DELETE FROM invest_orders WHERE id IN (SELECT value FROM json_each(?3)) AND uid = (SELECT uid FROM invest WHERE pid = ?1 AND run = ?2)").bind(r.pid, r.run, JSON.stringify(r.done)));
  }
  if (st.length) await env.DB.batch(st);
  return b.end ? writeRank(env, now) : { stored: (b.rows || []).length };
}

// ---------------------------------------------------------------- 내가 생각한 전망 시나리오 (2026-12-29)
// 회원이 적은 전망(대상 · 방향 · 폭 · 기간 · 고른 이유 · 이야기)을 받는다. 고치기 · 지우기 없음. 원본 = 전망 전용 D1(env.FC — 댓글과 다른 데이터베이스, schema-forecast.sql).
// 전망 표의 열쇠 = 전망 번호 pid + 받은 시각(보조 색인 없음 → 등록 1건 = 2줄). uid 는 fc_users 에만 있고 파일 · 받아 가는 목록에는 pid 만 나간다.
// 판정은 여기서 하지 않고 D1 에도 쓰지 않는다 — 하루 한 번 실행이 /v1/admin/forecast 로 받아 가 종가 · 과거 기록으로 셈하고 읽기 파일을 다시 만든다.
// 여기서 쓰는 파일 셋은 등록 바로 뒤에 보이게 하는 사본이다(그 실행이 다시 만들면 어긋난 것이 맞춰진다):
//   (누른 수는 넷째 파일 v1/fc/r/{pid}.json 에 따로 — 그 실행은 건드리지 않는다)
//   v1/fc/m/{pid}.json 회원(open 기다리는 전망 · done 결과가 나온 전망) · v1/fc/t/{시장}/{대상}.json 같은 대상의 전망 · v1/fc/new.json 모아 보기 최신
// env.FC_OPEN 이 "1" 이 아니면 회원 등록을 받지 않는다(가상 투자자 글은 운영 키로만).
const FC_RULE = 1;                                  // 받는 규칙이 바뀌면 올린다(전망 줄마다 적힘)
const FC_DAILY = 3, FC_TEXT = 2000, FC_TITLE = 60;
const FC_STEPS = [3, 5, 7, 10, 15, 20, 30, 50], FC_DAYS = [20, 40, 60];
const FC_INDEX = { kr: ["^KS11", "^KQ11"], us: ["^GSPC", "^IXIC"] };
const FC_GROUP_RE = /^g-[a-z0-9-]{1,30}$/;          // ETF 가 없는 업종 = 우리 묶음
const FC_ID_RE = /^([a-z0-9]{12})-([a-z0-9]{8,9})$/;
// 같은 대상 · 같은 기간은 결과가 나오기 전 1건. 결과가 나왔는지는 회원 파일(done)로 가리고, 이만큼(달력 날 = 1 · 2 · 3개월 + 늦은 판정 여유) 지난 것은 끝난 것으로 본다
const FC_SPAN = { 20: 45 * DAY, 40: 76 * DAY, 60: 107 * DAY };
const FC_NEW = 100, FC_TARGET = 200;                // 파일 하나에 싣는 최신 전망 수 — 넘은 것은 하루 한 번 실행이 만드는 지난 묶음에(more: true)
const FC_DRAIN = 15, FC_PAGE = 40;
const FC_WHY = 10, FC_WHY_RE = /^[0-9a-f]{8}$/;     // 고른 이유 수
const FC_WHY_BASE = (mkt) => ["https://alpha-scope.pages.dev/", `https://raw.githubusercontent.com/red6keep-droid/alphascope/quick-${mkt}/`];   // 날마다 만드는 이유 파일(my-forecast/why_rows.py)
const fcId = (pid, at) => `${pid}-${at.toString(36)}`;
const fcTarget = (mkt, code) => `v1/fc/t/${mkt}/${code.replace("^", "_")}.json`;
const fcMember = (pid) => `v1/fc/m/${pid}.json`;
const fcCount = (pid) => `v1/fc/r/${pid}.json`;
const FC_FEED = "v1/fc/new.json";

// 전망 한 줄(파일 · 응답). 가린 글은 이야기만 빠진다
function fcView(r, u) {
  const v = { id: fcId(r.pid, r.at), pid: r.pid, nick: (u && u.nick) || "회원", ava: (u && u.ava) || undefined,
    kind: r.kind, mkt: r.mkt, code: r.code, way: r.way, pct: r.pct, days: r.days, at: r.at, rule: r.rule };
  if (u && u.role === "char") v.char = true;
  if (r.conf) v.conf = r.conf;
  if (r.why) v.why = JSON.parse(r.why);
  if (r.hidden) v.hidden = true;
  else { if (r.title) v.title = r.title; v.text = r.text; }
  return v;
}
// 파일 하나를 읽어 고쳐 다시 올린다 — 그사이 다른 등록이 먼저 올렸으면(etag 가 다름) 다시 읽어 3번까지. make 가 undefined 를 주면 그대로 둔다
async function fcEdit(env, path, make, book) {   // book = 비공개 장부 버킷의 파일
  const box = book ? env.FCB : env.FILES, httpMetadata = book ? { contentType: "application/json; charset=utf-8" } : FILE_HEAD;
  for (let i = 0; i < 3; i++) {
    const o = await box.get(path);
    const data = await make(o ? await o.json() : null);
    if (data === undefined) return true;
    if (await box.put(path, JSON.stringify(data), { httpMetadata, ...(o ? { onlyIf: { etagMatches: o.etag } } : {}) })) return true;
  }
  console.error("fc file", path);
  return false;
}
const fcTop = (it, list, max) => { const items = [it, ...(list || []).filter((x) => x.id !== it.id)]; return { items: items.slice(0, max), more: items.length > max || undefined }; };
async function fcAdd(env, it, now) {
  await Promise.all([
    fcEdit(env, fcMember(it.pid), (f) => ({ v: 1, pid: it.pid, done: [], ...f, nick: it.nick, ava: it.ava, char: it.char, open: fcTop(it, f && f.open, 1e9).items, updated: now })),
    fcEdit(env, fcTarget(it.mkt, it.code), (f) => ({ v: 1, mkt: it.mkt, code: it.code, kind: it.kind, ...f, ...fcTop(it, f && f.items, FC_TARGET), updated: now })),
    fcEdit(env, FC_FEED, (f) => ({ v: 1, ...f, ...fcTop(it, f && f.items, FC_NEW), updated: now })),
  ]);
}
// 이미 실린 전망 한 줄을 바꿔 싣는다(가리기 · 되살리기 · 고쳐 쓰기). 결과 칸(하루 한 번 실행이 붙인 것)은 그대로 둔다
async function fcSwap(env, it, now) {
  const swap = (list) => (list || []).map((x) => (x.id === it.id ? { ...x, text: it.text, title: it.title, conf: it.conf, hidden: it.hidden } : x));
  const items = (f) => (f ? { ...f, items: swap(f.items), updated: now } : undefined);
  await Promise.all([
    fcEdit(env, fcMember(it.pid), (f) => (f ? { ...f, open: swap(f.open), done: swap(f.done), updated: now } : undefined)),
    fcEdit(env, fcTarget(it.mkt, it.code), items),
    fcEdit(env, FC_FEED, items),
  ]);
}

// 고른 이유 — 화면은 번호만 보내고, 글은 우리 이유 파일의 것을 적는다(회원이 지은 글이 기록에서 나온 이유처럼 보이지 않게). o = 지난번 줄(고르는 사이에 파일이 바뀐 때)
async function fcWhy(env, mkt, code, keys) {
  if (keys == null) return null;
  if (!Array.isArray(keys) || keys.length > FC_WHY || keys.some((k) => typeof k !== "string" || !FC_WHY_RE.test(k))) fail(400, "bad", "고른 이유 이(가) 틀렸습니다.");
  if (!keys.length) return null;
  let f = null;
  for (const base of env.WHY_BASE ? [env.WHY_BASE] : FC_WHY_BASE(mkt)) {
    try {
      const r = await fetch(`${base}${mkt}/_why/${encodeURIComponent(code.replace("^", "_"))}.json`, { signal: AbortSignal.timeout(5000) });
      if (r.ok) { f = await r.json(); break; }
    } catch (e) { console.error("fc why", base, String(e)); }
  }
  if (!f) fail(503, "why-off", "고른 이유를 확인하지 못했습니다. 잠시 뒤 다시 시도해 주세요.");
  const by = new Map([...(f.o || []), ...(f.r || [])].map((x) => [x.k, x]));
  return JSON.stringify([...new Set(keys)].map((k) => {
    const x = by.get(k);
    if (!x) fail(409, "why", "고른 이유가 새로 바뀌었습니다. 이유를 다시 골라 주세요.");
    return { c: x.c, s: x.s, t: x.t, d: x.d };
  }));
}
async function fcCreate(env, uid, now, b, char) {
  if (uid === env.OWNER_UID) fail(403, "owner", "운영자 계정으로는 전망을 올릴 수 없습니다.");
  if (!char && env.FC_OPEN !== "1") fail(403, "closed", "아직 전망을 올릴 수 없습니다.");
  const u = char ? await userRow(env, uid) : await needMember(env, uid, now);
  if (char) notStopped(u, now);
  const pick = (v, list, name) => (list.includes(v) ? v : fail(400, "bad", `${name} 이(가) 틀렸습니다.`));
  const kind = pick(b.kind, ["index", "sector", "stock"], "종류"), mkt = pick(b.mkt, ["kr", "us"], "시장");
  const codeOk = typeof b.code === "string" && (kind === "index" ? FC_INDEX[mkt].includes(b.code) : SYM_RE.test(b.code) || (kind === "sector" && FC_GROUP_RE.test(b.code)));
  if (!codeOk) fail(400, "sym", "전망할 대상이 틀렸습니다.");
  const way = pick(b.way, ["up", "down"], "방향"), pct = pick(b.pct, FC_STEPS, "폭"), days = pick(b.days, FC_DAYS, "기간");
  const conf = b.conf == null ? null : pick(b.conf, [1, 2, 3], "자신감");
  const title = char ? clean(str(b.title, "제목", 1, FC_TITLE)) : null;   // 제목은 가상 투자자 글만
  const text = clean(str(b.text, "이야기", 1, FC_TEXT));
  const why = await fcWhy(env, mkt, b.code, b.why);

  const me = await env.FC.prepare("SELECT pid, last FROM fc_users WHERE uid = ?").bind(uid).first();
  const pid = me ? me.pid : newId();
  if (me && !char) {
    const same = (await env.FC.prepare("SELECT at FROM fc WHERE pid = ?1 AND at > ?2 AND mkt = ?3 AND code = ?4 AND days = ?5").bind(pid, now - FC_SPAN[days], mkt, b.code, days).all()).results;
    if (same.length) {
      const f = await env.FILES.get(fcMember(pid));
      const done = new Set((((f && (await f.json()).done) || [])).map((x) => x.id));
      if (same.some((r) => !done.has(fcId(pid, r.at)))) fail(409, "same", "같은 대상 · 같은 기간의 전망이 아직 결과를 기다리고 있습니다.");
    }
  }
  // 하루 수 · 20초와 전망 줄을 한 묶음으로 — 동시에 두 번 들어와도 조건이 다시 걸리고, 조건에 걸리면 전망 줄도 안 들어간다
  const row = { pid, at: now, kind, mkt, code: b.code, way, pct, days, conf, title, text, why, hidden: 0, rule: FC_RULE };
  const [up] = await env.FC.batch([
    env.FC.prepare(`INSERT INTO fc_users (pid, uid, day, n, last) VALUES (?1, ?2, ?3, 1, ?4)
      ON CONFLICT(uid) DO UPDATE SET n = CASE WHEN day = ?3 THEN n + 1 ELSE 1 END, day = ?3, last = ?4
      WHERE last <= ?5 AND (day <> ?3 OR n < ?6) RETURNING n`).bind(pid, uid, kstDay(now), now, char ? now : now - GAP_MS, char ? 1e9 : FC_DAILY),
    env.FC.prepare(`INSERT INTO fc (pid, at, kind, mkt, code, way, pct, days, conf, title, text, rule, why)
      SELECT ?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12, ?13 WHERE changes() > 0`).bind(pid, now, kind, mkt, b.code, way, pct, days, conf, title, text, FC_RULE, why),
  ]);
  if (!up.results.length) {
    if (me && now - me.last < GAP_MS) fail(429, "fast", "20초 뒤에 다시 올려 주세요.");
    fail(429, "daily", `전망은 하루 ${FC_DAILY}건까지 올릴 수 있습니다.`);
  }
  const item = fcView(row, u);
  await fcAdd(env, item, now);
  return { item, left: char ? undefined : Math.max(0, FC_DAILY - up.results[0].n) };
}
// 내 전망 번호(회원 파일 주소) · 오늘 남은 수. 전망 목록은 주지 않는다 — 화면은 회원 파일을 읽는다
async function fcMine(env, uid, now) {
  const r = await env.FC.prepare("SELECT pid, day, n FROM fc_users WHERE uid = ?").bind(uid).first();
  return { open: env.FC_OPEN === "1", pid: r ? r.pid : null, left: r && r.day === kstDay(now) ? Math.max(0, FC_DAILY - r.n) : FC_DAILY };
}
// 탈퇴 = 전망 줄 · 회원 줄 · 회원 파일을 지운다(보관 없음). 대상 파일 · 모아 보기에 남은 줄은 fc_stale 에 적어 나눠 지우고,
// 번호만 fc_gone 에 남겨 하루 한 번 실행이 그 번호의 기록 · 파일을 지우게 한다
async function fcLeave(env, uid, now) {
  await env.FC.batch([env.FC.prepare("DELETE FROM fc_reacts WHERE uid = ?").bind(uid), env.FC.prepare("DELETE FROM fc_agree WHERE uid = ?").bind(uid)]);   // 누가 눌렀는지만 지운다 — 수는 댓글처럼 남는다. fc_agree = 옛 동의 창(2026-12-30 하루)에서 받은 줄, 새로 쌓지 않는다
  const r = await env.FC.prepare("SELECT pid FROM fc_users WHERE uid = ?").bind(uid).first();
  if (!r) return;
  await env.FC.batch([
    env.FC.prepare("INSERT OR IGNORE INTO fc_stale (k, pid) SELECT DISTINCT mkt || '/' || code, ?1 FROM fc WHERE pid = ?1").bind(r.pid),
    env.FC.prepare("INSERT OR IGNORE INTO fc_stale (k, pid) SELECT 'new', ?1 WHERE EXISTS (SELECT 1 FROM fc WHERE pid = ?1)").bind(r.pid),
    env.FC.prepare("INSERT OR REPLACE INTO fc_gone (pid, at) VALUES (?, ?)").bind(r.pid, now),
    env.FC.prepare("DELETE FROM fc WHERE pid = ?").bind(r.pid),
    env.FC.prepare("DELETE FROM fc_users WHERE pid = ?").bind(r.pid),
  ]);
  await env.DB.prepare("DELETE FROM reports WHERE item >= ?1 || '-' AND item < ?1 || '.'").bind(r.pid).run();   // 그 회원의 전망이 받은 신고
  await env.FILES.delete([fcMember(r.pid), fcCount(r.pid)]);
  await fcSweep(env).catch((e) => console.error("fc sweep", e && e.stack || e));   // 못 지우면 날마다 하는 정리가 다시
}
// 탈퇴한 번호(fc_gone)의 줄을 판정 장부(진행 중 · 달마다 결과) · 라벨 단계 파일 · 남은 누름에서 지운다 — 탈퇴할 때 바로 + 하루 한 번 다시.
// 번호는 판정 실행이 받아 간 뒤 지운다(fcGoneAck) — 그 실행이 옛 장부로 덮어도 다음 정리가 또 지운다
async function fcSweep(env) {
  const pids = (await env.FC.prepare("SELECT pid FROM fc_gone").all()).results.map((x) => x.pid);
  if (!pids.length) return { gone: 0 };
  const out = new Set(pids), rest = (o) => Object.fromEntries(Object.entries(o || {}).filter(([p]) => !out.has(p))), has = (o) => pids.some((p) => o && p in o), mine = (x) => out.has(x.pid);
  await fcEdit(env, "book.json", (f) => (f && ((f.open || []).some(mine) || has(f.who)) ? { ...f, open: (f.open || []).filter((x) => !mine(x)), who: rest(f.who) } : undefined), true);
  for (const o of (await env.FCB.list({ prefix: "done/", limit: 1000 })).objects) await fcEdit(env, o.key, (f) => (f && f.some(mine) ? f.filter((x) => !mine(x)) : undefined), true);
  await fcEdit(env, "v1/fc/mark.json", (f) => (f && has(f.lv) ? { ...f, lv: rest(f.lv) } : undefined));
  await env.FC.prepare("DELETE FROM fc_reacts WHERE pid IN (SELECT value FROM json_each(?))").bind(JSON.stringify(pids)).run();
  return { gone: pids.length };
}
async function fcDrain(env, max) {
  const rows = (await env.FC.prepare("SELECT k, pid FROM fc_stale LIMIT ?").bind(max).all()).results;
  if (!rows.length) return 0;
  for (const r of rows) {
    const i = r.k.indexOf("/");
    await fcEdit(env, i < 0 ? FC_FEED : fcTarget(r.k.slice(0, i), r.k.slice(i + 1)), (f) => (f && f.items.some((x) => x.pid === r.pid) ? { ...f, items: f.items.filter((x) => x.pid !== r.pid), updated: Date.now() } : undefined));
  }
  await env.FC.batch(rows.map((r) => env.FC.prepare("DELETE FROM fc_stale WHERE k = ? AND pid = ?").bind(r.k, r.pid)));
  return (await env.FC.prepare("SELECT COUNT(*) AS n FROM fc_stale").first()).n;
}
const fcPending = async (env) => (await env.FC.prepare("SELECT COUNT(*) AS n FROM fc_stale").first()).n;
// 하루 한 번 실행이 받아 가는 목록(운영 키) — since 뒤에 전망을 적은 회원 FC_PAGE 명씩, 그 회원의 since 뒤 전망 전부(가린 글의 이야기도 — 기록용, hidden 표시).
// 첫 장에는 탈퇴한 번호(gone)를 같이 준다. uid 는 주지 않는다
async function fcDump(env, since, after) {
  const us = (await env.FC.prepare("SELECT pid, uid FROM fc_users WHERE pid > ?1 AND last > ?2 ORDER BY pid LIMIT ?3").bind(after, since, FC_PAGE).all()).results;
  const gone = after ? undefined : (await env.FC.prepare("SELECT pid FROM fc_gone").all()).results.map((r) => r.pid);
  if (!us.length) return { rows: [], next: null, gone };
  const ph = us.map(() => "?").join(",");
  const [fs, who] = await Promise.all([
    env.FC.prepare(`SELECT * FROM fc WHERE pid IN (${ph}) AND at > ? ORDER BY at`).bind(...us.map((x) => x.pid), since).all(),
    env.DB.prepare(`SELECT uid, nick, ava, role FROM users WHERE uid IN (${ph})`).bind(...us.map((x) => x.uid)).all(),
  ]);
  const U = new Map(who.results.map((x) => [x.uid, x])), P = new Map(us.map((x) => [x.pid, U.get(x.uid)]));
  return { rows: fs.results.map((r) => ({ ...fcView({ ...r, hidden: 0 }, P.get(r.pid)), hidden: r.hidden ? true : undefined })), next: us.length === FC_PAGE ? us[us.length - 1].pid : null, gone };
}
// 전망 번호들 → 줄(쓴 회원 uid 를 붙여서 — 서버 안 · 운영자만)
async function fcRows(env, ids) {
  const k = [...new Set(ids)].map((id) => FC_ID_RE.exec(typeof id === "string" ? id : "")).filter(Boolean).map((m) => [m[1], parseInt(m[2], 36)]);
  if (!k.length) return [];
  return (await env.FC.prepare(`SELECT f.*, m.uid FROM json_each(?1) j JOIN fc f ON f.pid = json_extract(j.value, '$[0]') AND f.at = json_extract(j.value, '$[1]')
    JOIN fc_users m ON m.pid = f.pid`).bind(JSON.stringify(k)).all()).results;
}
// 가리기 · 되살리기(운영자 · 신고 3명째) — 이야기만 가린다. 방향 · 폭 · 기간과 판정은 남는다.
// 되살리기는 댓글과 같다: 그 전망은 보호(guard — 다시 자동으로 가리지 않음) + 셈에 든 신고자마다 허위 신고 1회(처음 되살릴 때만)
async function fcHide(env, now, id, hide) {
  const [old] = await fcRows(env, [id]);
  if (!old) fail(404, "gone", "없는 전망입니다.");
  const r = await env.FC.prepare("UPDATE fc SET hidden = ?3, guard = CASE WHEN ?3 = 0 THEN 1 ELSE guard END WHERE pid = ?1 AND at = ?2 RETURNING *").bind(old.pid, old.at, hide ? 1 : 0).first();
  if (!r) fail(404, "gone", "없는 전망입니다.");
  if (!hide && !old.guard) await env.DB.prepare("UPDATE users SET false_n = false_n + 1 WHERE uid IN (SELECT uid FROM reports WHERE item = ? AND counted = 1)").bind(id).run();
  const item = fcView(r, await userRow(env, old.uid));
  await fcSwap(env, item, now);
  return { item };
}
// 가상 투자자 글 고쳐 쓰기 {id, title, text, conf} — 글의 틀이 바뀌어 다시 쓴 글로 바꿀 때(운영 키로만). 대상 · 방향 · 폭 · 기간 · 쓴 때는 그대로다
async function fcRewrite(env, now, b) {
  const [old] = await fcRows(env, [b.id]);
  if (!old) fail(404, "gone", "없는 전망입니다.");
  if ((await userRow(env, old.uid)).role !== "char") fail(403, "member", "가상 투자자 글만 고칠 수 있습니다.");
  const conf = [1, 2, 3].includes(b.conf) ? b.conf : fail(400, "bad", "자신감 이(가) 틀렸습니다.");
  const title = clean(str(b.title, "제목", 1, FC_TITLE)), text = clean(str(b.text, "이야기", 1, FC_TEXT));
  const r = await env.FC.prepare("UPDATE fc SET title = ?3, text = ?4, conf = ?5 WHERE pid = ?1 AND at = ?2 RETURNING *").bind(old.pid, old.at, title, text, conf).first();
  const item = fcView(r, await userRow(env, old.uid));
  await fcSwap(env, item, now);
  return { item };
}
// 회원 신고 {id} — 표(reports) · 거르기 규칙 · 하루 5번은 댓글 신고와 한 벌. 전망만 쓴 회원도 `쓴 글 1개` 자격이 된다
async function fcReport(env, uid, now, b) {
  const [r] = await fcRows(env, [b.id]);
  if (!r) fail(404, "gone", "없는 전망입니다.");
  if (r.uid === uid) fail(400, "self", "내 전망은 신고할 수 없습니다.");
  const wrote = !!(await env.FC.prepare("SELECT 1 FROM fc_users WHERE uid = ?").bind(uid).first());
  let hidden = !!r.hidden;
  if (await takeReport(env, uid, now, { id: b.id, guard: r.guard }, "etc", wrote) && !hidden) { await fcHide(env, now, b.id, true); hidden = true; }
  return { id: b.id, reported: true, hidden };
}
// 생각 버튼(side) · 좋아요 · 싫어요(v) — {id, side} 또는 {id, v}, 값은 up | down | null(취소). 하루 수 · 내 것은 못 누름은 댓글과 같다.
// 한 사람 · 전망 하나 = 한 줄(fc_reacts), 수는 전망 줄에(su · sd = 상승 · 하락이라고 생각, lk · dk = 좋아요 · 싫어요). 화면은 글쓴이마다 하나인 수 파일을 읽는다
const FC_IDS = 200;
async function fcReact(env, uid, now, b) {
  const k = b.side !== undefined ? "side" : "v", to = b[k];
  if ((b.side !== undefined && b.v !== undefined) || !(to === null || to === "up" || to === "down")) fail(400, "v", "누른 값이 틀렸습니다.");
  const [f] = await fcRows(env, [b.id]);
  if (!f) fail(404, "gone", "없는 전망입니다.");
  if (f.uid === uid) fail(400, "self", "내 전망에는 누를 수 없습니다.");
  const u = await userRow(env, uid);
  needAgree(env, uid, u);
  notStopped(u, now);
  const old = (await env.FC.prepare("SELECT side, v FROM fc_reacts WHERE uid = ? AND pid = ? AND at = ?").bind(uid, f.pid, f.at).first()) || { side: null, v: null };
  const same = () => fail(409, "same", to ? "이미 눌렀습니다." : "누른 적이 없습니다.");
  if (old[k] === to) same();
  if (to) await takeReact(env, uid, now, "생각 버튼 · 좋아요 · 싫어요는");
  const d = (x) => (to === x ? 1 : 0) - (old[k] === x ? 1 : 0), [a, z] = k === "side" ? ["su", "sd"] : ["lk", "dk"], next = { ...old, [k]: to };
  // 수와 누름 줄을 한 묶음으로 — 동시에 두 번 들어오면 앞에서 읽은 줄과 달라져 둘 다 안 바뀐다
  const [n] = await env.FC.batch([
    env.FC.prepare(`UPDATE fc SET ${a} = MAX(0, ${a} + ?4), ${z} = MAX(0, ${z} + ?5) WHERE pid = ?2 AND at = ?3
      AND (SELECT side FROM fc_reacts WHERE uid = ?1 AND pid = ?2 AND at = ?3) IS ?6 AND (SELECT v FROM fc_reacts WHERE uid = ?1 AND pid = ?2 AND at = ?3) IS ?7 RETURNING su, sd, lk, dk`)
      .bind(uid, f.pid, f.at, d("up"), d("down"), old.side, old.v),
    next.side || next.v
      ? env.FC.prepare("INSERT INTO fc_reacts (uid, pid, at, side, v) SELECT ?1, ?2, ?3, ?4, ?5 WHERE changes() > 0 ON CONFLICT(uid, pid, at) DO UPDATE SET side = excluded.side, v = excluded.v").bind(uid, f.pid, f.at, next.side, next.v)
      : env.FC.prepare("DELETE FROM fc_reacts WHERE uid = ? AND pid = ? AND at = ? AND changes() > 0").bind(uid, f.pid, f.at),
  ]);
  if (!n.results.length) same();
  // 수는 파일을 읽은 뒤에 다시 꺼낸다 — 둘이 함께 눌러도 늦게 올린 쪽이 옛 수로 덮지 않는다
  await fcEdit(env, fcCount(f.pid), async (o) => {
    const c = await env.FC.prepare("SELECT su, sd, lk, dk FROM fc WHERE pid = ? AND at = ?").bind(f.pid, f.at).first();
    return c ? { v: 1, n: { ...(o && o.n), [b.id]: [c.su, c.sd, c.lk, c.dk] } } : undefined;
  });
  const c = n.results[0];
  return { id: b.id, side: next.side, v: next.v, n: [c.su, c.sd, c.lk, c.dk] };
}
// 화면에 있는 전망 중 내가 누른 것(?ids=번호,번호) + 내 전망 번호(내 것은 화면이 막는다)
async function fcReacts(env, uid, ids) {
  const k = ids.split(",").slice(0, FC_IDS).map((id) => FC_ID_RE.exec(id)).filter(Boolean).map((m) => [m[1], parseInt(m[2], 36)]);
  const [me, rows] = await env.FC.batch([
    env.FC.prepare("SELECT pid FROM fc_users WHERE uid = ?").bind(uid),
    env.FC.prepare(`SELECT r.pid, r.at, r.side, r.v, f.su, f.sd, f.lk, f.dk FROM json_each(?2) j JOIN fc_reacts r ON r.uid = ?1 AND r.pid = json_extract(j.value, '$[0]') AND r.at = json_extract(j.value, '$[1]')
      JOIN fc f ON f.pid = r.pid AND f.at = r.at`).bind(uid, JSON.stringify(k)),
  ]);
  return { pid: me.results.length ? me.results[0].pid : null, reacts: Object.fromEntries(rows.results.map((r) => [fcId(r.pid, r.at), { side: r.side, v: r.v, n: [r.su, r.sd, r.lk, r.dk] }])) };
}
// 운영 현황 `가려진 글` · `확인할 신고`에 댓글과 나란히 실을 줄(kind = forecast). 확인할 신고는 신고 줄마다 하나
async function fcForAdmin(env, rows, reps) {
  if (!rows.length) return [];
  const us = new Map((await env.DB.prepare("SELECT uid, nick, banned, ban_until, warns FROM users WHERE uid IN (SELECT value FROM json_each(?))").bind(JSON.stringify([...new Set(rows.map((r) => r.uid))])).all()).results.map((u) => [u.uid, u]));
  const by = new Map(rows.map((r) => [fcId(r.pid, r.at), { ...us.get(r.uid), uid: r.uid, id: fcId(r.pid, r.at), key: "", kind: "forecast", parent: null, title: r.title, text: r.text, created: r.at, hidden: r.hidden,
    where_label: `${r.mkt === "kr" ? "한국" : "미국"} ${r.code} ${r.pct}% 이상 ${r.way === "up" ? "상승" : "하락"} · ${r.days}거래일 전망` }]));
  return reps.filter((x) => by.has(x.item)).map((x) => ({ ...by.get(x.item), ...x }));
}
async function fcHiddenList(env) {
  const rows = (await env.FC.prepare("SELECT f.*, m.uid FROM fc f JOIN fc_users m ON m.pid = f.pid WHERE f.hidden = 1 ORDER BY f.at DESC LIMIT 200").all()).results;
  if (!rows.length) return [];
  const ids = rows.map((r) => fcId(r.pid, r.at));
  const n = new Map((await env.DB.prepare("SELECT item, COUNT(*) AS n FROM reports WHERE counted = 1 AND item IN (SELECT value FROM json_each(?)) GROUP BY item").bind(JSON.stringify(ids)).all()).results.map((x) => [x.item, x.n]));
  return fcForAdmin(env, rows, ids.map((item) => ({ item, reports: n.get(item) || 0 })));
}
async function fcReportList(env) {
  const reps = (await env.DB.prepare("SELECT item, uid AS reporter, verdict, created AS reported FROM reports WHERE counted = 0 AND seen = 0 AND instr(item, '-') > 0 ORDER BY created DESC LIMIT 200").all()).results;
  return fcForAdmin(env, (await fcRows(env, reps.map((x) => x.item))).filter((r) => !r.hidden), reps);
}
// 하루 한 번 실행이 파일을 읽고 쓰는 길(운영 키) — 내용은 풀어 보지 않고 그대로 옮긴다.
//   file = 공개 읽기 파일(v1/fc/ 아래만 · 캐시를 거치지 않은 지금 것) · book = 그 실행의 장부(비공개 버킷 env.FCB — 진행 중인 전망 · 달마다 결과. git 에 두지 않아 탈퇴하면 지울 수 있다)
const FC_PATH_RE = /^v1\/fc\/[A-Za-z0-9_.\/-]{1,120}\.json$/, FC_BOOK_RE = /^[a-z0-9\/-]{1,60}\.json$/, FC_FILE_MAX = 2e7;
async function fcFile(env, req, url, book) {
  const p = url.searchParams.get("p") || "", box = book ? env.FCB : env.FILES;
  if (book && req.method === "GET" && url.searchParams.has("list")) return { keys: (await box.list({ prefix: url.searchParams.get("list") || "", limit: 1000 })).objects.map((o) => o.key) };
  if (!(book ? FC_BOOK_RE : FC_PATH_RE).test(p) || p.includes("..")) fail(400, "path", "쓸 수 없는 파일 이름입니다.");
  if (req.method === "GET") {
    const o = await box.get(p);
    return o ? new Response(o.body, { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" } }) : fail(404, "none", "없는 파일입니다.");
  }
  if (req.method === "DELETE") { await box.delete(p); return { gone: true }; }
  const buf = await req.arrayBuffer();
  if (!buf.byteLength || buf.byteLength > FC_FILE_MAX) fail(413, "big", "비었거나 너무 큽니다.");
  await box.put(p, buf, book ? { httpMetadata: { contentType: "application/json; charset=utf-8" } } : { httpMetadata: FILE_HEAD });
  return { put: p, bytes: buf.byteLength };
}
// 그 실행이 파일을 다시 올린 뒤 부른다 {since} — 받아 간 뒤에 들어온 전망을 파일에 다시 싣는다(올리는 사이에 등록된 줄이 덮여 빠지지 않게). 같은 줄은 한 번만 실린다
async function fcReplay(env, now, b) {
  const since = Number(b.since) || 0;
  if (!since) fail(400, "since", "since 가 없습니다.");
  const us = (await env.FC.prepare("SELECT pid, uid FROM fc_users WHERE last > ? LIMIT 200").bind(since).all()).results;
  let n = 0;
  for (const x of us.slice(0, 12)) {   // 한 번에 하는 일 수 안에서 — 넘치면 left 로 알리고 다음 실행이 원본으로 다시 만든다
    const u = await userRow(env, x.uid);
    for (const r of (await env.FC.prepare("SELECT * FROM fc WHERE pid = ? AND at > ? ORDER BY at").bind(x.pid, since).all()).results.slice(0, 3)) { await fcAdd(env, fcView(r, u), now); n++; }
  }
  return { again: n, left: Math.max(0, us.length - 12) };
}
// 그 실행이 탈퇴한 번호의 기록 · 파일을 지운 뒤 알린다 {pids}
async function fcGoneAck(env, b) {
  const pids = (Array.isArray(b.pids) ? b.pids : []).filter((p) => typeof p === "string").slice(0, 90);
  if (pids.length) await env.FC.batch([
    env.FC.prepare("DELETE FROM fc_reacts WHERE pid IN (SELECT value FROM json_each(?))").bind(JSON.stringify(pids)),   // 지워진 전망에 남은 누름 줄 — 표를 훑으므로 하루 한 번 여기서
    ...pids.map((p) => env.FC.prepare("DELETE FROM fc_gone WHERE pid = ?").bind(p)),
  ]);
  return { cleared: pids.length };
}

// 탈퇴 뒤 남은 파일 비우기 — 댓글 파일을 먼저 다 비우고 나서 전망 파일(한 요청이 하는 일 수를 넘지 않게). 남은 수를 돌려준다
async function drainAll(env) {
  const n = await drain(env, DRAIN);
  return n + (n ? await fcPending(env) : await fcDrain(env, FC_DRAIN));
}
// stale 표의 글 파일을 다시 만든다 — 같은 자리 목록 · 같은 묶음은 한 번만
async function drain(env, max) {
  const rows = (await env.DB.prepare("SELECT post, key, seq FROM stale LIMIT ?").bind(max).all()).results;
  if (!rows.length) return 0;
  const keys = new Set(), chunks = new Map();
  for (const r of rows) {
    keys.add(r.key);
    chunks.set(`${r.key}|${Math.floor((r.seq - 1) / CHUNK)}`, r);
    await writeThread(env, r.key, r.post);
  }
  for (const k of keys) await writeIndex(env, k);
  for (const r of chunks.values()) await writeChunk(env, r.key, r.seq);
  await env.DB.batch(rows.map((r) => env.DB.prepare("DELETE FROM stale WHERE post = ?").bind(r.post)));
  return (await env.DB.prepare("SELECT COUNT(*) AS n FROM stale").first()).n;
}

async function removeItem(env, uid, b, admin) {
  const item = await env.DB.prepare("SELECT * FROM items WHERE id = ?").bind(idOk(b.item)).first();
  if (!item || item.deleted) fail(404, "gone", "없는 글입니다.");
  if (!admin && item.uid !== uid && uid !== env.OWNER_UID) fail(403, "not-mine", "내 글만 지울 수 있습니다.");
  // 지우면 고치기 전 판(post_edits)도 같이 지운다(11-30 개인정보처리방침 2절 — 지운 글이 서버에 남지 않게)
  const st = [env.DB.prepare("UPDATE items SET deleted = 1, text = '', title = NULL, sym = NULL WHERE id = ?").bind(item.id),
    env.DB.prepare("DELETE FROM post_edits WHERE item = ?").bind(item.id)];
  if (item.kind === "reply") st.push(env.DB.prepare("UPDATE items SET replies = MAX(0, replies - 1) WHERE id = ?").bind(item.parent));
  else st.push(env.DB.prepare("UPDATE places SET posts = MAX(0, posts - 1) WHERE key = ?").bind(item.key));
  await env.DB.batch(st);
  await refresh(env, await postOf(env, item));
  return { item: item.id, deleted: true };
}

async function setProfile(env, uid, now, b) {
  const u0 = await userRow(env, uid);
  needAgree(env, uid, u0);
  const u = u0 || {};
  const st = [env.DB.prepare("INSERT INTO users (uid, joined) VALUES (?, ?) ON CONFLICT(uid) DO NOTHING").bind(uid, now)];
  let nick = u.nick || null;
  if (b.nick !== undefined && b.nick !== u.nick) {
    nick = typeof b.nick === "string" ? b.nick.trim() : "";
    if (!NICK_RE.test(nick)) fail(400, "nick", "별명은 한글 · 영문 · 숫자 2~12자입니다.");
    if (RESERVED.includes(nick.toLowerCase()) || hasBad(nick)) fail(409, "taken", "쓸 수 없는 별명입니다.");
    if (u.nick_at && now - u.nick_at < NICK_DAYS * DAY) fail(429, "nick-wait", `별명은 ${NICK_DAYS}일에 한 번 바꿀 수 있습니다.`);
    const taken = await env.DB.prepare("SELECT uid FROM nicks WHERE nick = ?").bind(nick.toLowerCase()).first();
    if (taken && taken.uid !== uid) fail(409, "taken", "이미 쓰는 분이 있는 별명입니다.");
    if (u.nick) st.push(env.DB.prepare("DELETE FROM nicks WHERE nick = ? AND uid = ?").bind(u.nick.toLowerCase(), uid));
    st.push(env.DB.prepare("INSERT INTO nicks (nick, uid) VALUES (?, ?)").bind(nick.toLowerCase(), uid));
    st.push(env.DB.prepare("UPDATE users SET nick = ?, nick_at = ? WHERE uid = ?").bind(nick, now, uid));
  }
  const avaChanged = b.ava !== undefined && b.ava !== (u.ava || null);
  if (avaChanged) st.push(env.DB.prepare("UPDATE users SET ava = ? WHERE uid = ?").bind(b.ava === null ? null : (AVA_RE.test(b.ava) ? b.ava : fail(400, "ava", "고를 수 없는 그림입니다.")), uid));
  if (b.intro !== undefined) st.push(env.DB.prepare("UPDATE users SET intro = ? WHERE uid = ?").bind(clean(str(b.intro, "소개", 0, 100)), uid));
  try { await env.DB.batch(st); } catch (e) {
    if (/UNIQUE/i.test(String(e))) fail(409, "taken", "이미 쓰는 분이 있는 별명입니다.");
    throw e;
  }
  // 별명이 바뀌면 그 사람이 글을 쓴 자리 목록 · 글 화면에 새 별명이 보이게 다시 만든다
  if ((nick !== u.nick && u.nick) || avaChanged) {
    const posts = (await env.DB.prepare(
      "SELECT DISTINCT p.id, p.key, p.seq, p.kind FROM items i JOIN items p ON p.id = CASE WHEN i.kind = 'post' THEN i.id ELSE i.parent END WHERE i.uid = ? AND i.deleted = 0 ORDER BY i.created DESC LIMIT 200"
    ).bind(uid).all()).results;
    for (const p of posts) await refresh(env, p);
    if (((await investRow(env, uid)) || {}).stat) await writeRank(env, now);
  }
  return me(env, uid, now, null);
}

async function me(env, uid, now, key, feed) {
  const u = (await userRow(env, uid)) || {};
  const d = kstDay(now);
  const out = {
    uid, nick: uid === env.OWNER_UID ? OWNER_NICK : (u.nick || null), intro: u.intro || "", ava: u.ava || null, owner: uid === env.OWNER_UID || undefined,
    agreed: uid === env.OWNER_UID || !!u.agreed,
    banned: !!u.banned, suspended_until: u.ban_until > now ? u.ban_until : null, warns: u.warns || 0, nick_change_at: u.nick_at ? u.nick_at + NICK_DAYS * DAY : null,
    left: { writes: u.day === d ? Math.max(0, LIMIT_WRITES - u.n) : LIMIT_WRITES, reacts: u.rday === d ? Math.max(0, LIMIT_REACTS - u.rn) : LIMIT_REACTS },
  };
  if (key) {
    keyOk(key);
    const rows = (await env.DB.prepare("SELECT r.item, r.v FROM reacts r JOIN items i ON i.id = r.item WHERE r.uid = ? AND i.key = ?").bind(uid, key).all()).results;
    out.reacts = Object.fromEntries(rows.map((r) => [r.item, r.v]));
    // 그 자리의 내 글 · 답글 id — 화면이 `수정 · 삭제` 메뉴를 별명이 아닌 id 로 고른다(별명을 바꿔도 맞음)
    out.mine = (await env.DB.prepare("SELECT id FROM items WHERE uid = ? AND key = ? AND deleted = 0 ORDER BY created DESC LIMIT 500").bind(uid, key).all()).results.map((r) => r.id);
  } else if (feed) {   // 토론방(여러 자리가 섞인 화면) = 자리 없이 최근 표 · 내 글
    out.reacts = Object.fromEntries((await env.DB.prepare("SELECT item, v FROM reacts WHERE uid = ? ORDER BY created DESC LIMIT 1000").bind(uid).all()).results.map((r) => [r.item, r.v]));
    out.mine = (await env.DB.prepare("SELECT id FROM items WHERE uid = ? AND deleted = 0 ORDER BY created DESC LIMIT 500").bind(uid).all()).results.map((r) => r.id);
  }
  return out;
}
// 내 프로필: kind = post(내가 쓴 글) · reply(내가 단 답글 — 어느 글에 달았는지 제목 · 그 글 id 같이, 11-29 사용자)
async function myItems(env, uid, before, kind) {
  if (kind === "reply") {
    const rows = (await env.DB.prepare(
      `SELECT i.id, i.key, i.parent, i.text, i.up, i.down, i.edited, i.created, p.title AS post_title, p.where_label, p.deleted AS post_deleted
       FROM items i JOIN items p ON p.id = i.parent WHERE i.uid = ? AND i.kind = 'reply' AND i.deleted = 0 AND i.created < ? ORDER BY i.created DESC LIMIT 20`
    ).bind(uid, before || 9e15).all()).results;
    return { items: rows.map((r) => (r.post_deleted ? { ...r, post_title: null } : r)) };
  }
  const rows = (await env.DB.prepare(
    "SELECT id, key, title, text, replies, up, down, edited, created, where_label FROM items WHERE uid = ? AND kind = 'post' AND deleted = 0 AND created < ? ORDER BY created DESC LIMIT 20"
  ).bind(uid, before || 9e15).all()).results;
  return { items: rows };
}

// ---------------------------------------------------------------- 캐릭터 (운영 키만)
async function charOf(env, as) {
  if (typeof as !== "string" || !CHAR_RE.test(as)) fail(400, "as", "as = char-01 ~ char-31");
  const u = await userRow(env, as);
  if (!u || u.role !== "char") fail(404, "char", "먼저 /v1/admin/char 로 캐릭터를 만들어 주세요.");
  return as;
}
// 캐릭터 프로필 만들기 · 고치기 {uid: char-01, nick, intro?, ava?} — 별명 30일 · 예약어 규칙 없이, 겹침만 막는다.
// 별명은 nicks 표에 들어가 회원이 같은 이름을 못 쓴다. 정지는 /v1/admin/ban 그대로(banned = 바로 멈춤).
async function setChar(env, now, b) {
  if (typeof b.uid !== "string" || !CHAR_RE.test(b.uid)) fail(400, "uid", "uid = char-01 ~ char-31");
  const nick = typeof b.nick === "string" ? b.nick.trim() : "";
  if (!NICK_RE.test(nick)) fail(400, "nick", "별명은 한글 · 영문 · 숫자 2~12자입니다.");
  const ava = b.ava == null ? null : (AVA_RE.test(b.ava) || CHAR_AVA_RE.test(b.ava) ? b.ava : fail(400, "ava", "고를 수 없는 그림입니다."));
  const intro = b.intro == null ? "" : str(b.intro, "소개", 0, 100);
  const taken = await env.DB.prepare("SELECT uid FROM nicks WHERE nick = ?").bind(nick.toLowerCase()).first();
  if (taken && taken.uid !== b.uid) fail(409, "taken", "이미 쓰는 분이 있는 별명입니다.");
  const u = (await userRow(env, b.uid)) || {};
  await env.DB.batch([
    env.DB.prepare("INSERT INTO users (uid) VALUES (?) ON CONFLICT(uid) DO NOTHING").bind(b.uid),
    env.DB.prepare("DELETE FROM nicks WHERE uid = ?").bind(b.uid),
    env.DB.prepare("INSERT INTO nicks (nick, uid) VALUES (?, ?)").bind(nick.toLowerCase(), b.uid),
    env.DB.prepare("UPDATE users SET role = 'char', nick = ?, nick_at = ?, intro = ?, ava = ? WHERE uid = ?").bind(nick, now, intro, ava, b.uid),
  ]);
  let pending = 0;
  if (u.nick && (u.nick !== nick || (u.ava || null) !== ava)) {   // 이미 쓴 글이 있으면 새 이름 · 그림으로 파일 다시
    // 캐릭터는 글이 많아 stale 표에 적고 DRAIN 개씩 — 남은 수(pending)가 0 이 될 때까지 /v1/admin/flush, 끝에 /v1/admin/feed(토론방 모음 파일)
    await env.DB.prepare("INSERT OR REPLACE INTO stale (post, key, seq) SELECT DISTINCT p.id, p.key, p.seq FROM items i JOIN items p ON p.id = CASE WHEN i.kind = 'post' THEN i.id ELSE i.parent END WHERE i.uid = ? AND i.deleted = 0").bind(b.uid).run();
    pending = await drain(env, 15);   // 60개는 한 요청이 60초를 넘겼다(12-27)
  }
  const r = await userRow(env, b.uid);
  return { uid: r.uid, nick: r.nick, intro: r.intro, ava: r.ava, char: true, banned: !!r.banned, pending };
}

// 회원으로 세는 줄 = 별명 있음(탈퇴 · 옮긴 글 빼고) · 캐릭터 아님 · 운영자 아님(?1 = OWNER_UID)
const MEMBER = "u.nick IS NOT NULL AND (u.role IS NULL OR u.role != 'char') AND u.uid != ?1";
// 전체 회원 = 회원 표를 한 번 훑는다 → 하루 한 번(한국 0시 10분 예약 작업)만. 값은 stats 표에
async function countMembers(env, now) {
  const n = ((await env.DB.prepare(`SELECT COUNT(*) AS n FROM users u WHERE ${MEMBER}`).bind(env.OWNER_UID).first()) || {}).n || 0;
  await env.DB.prepare("INSERT INTO stats (k, v, at) VALUES ('members', ?1, ?2) ON CONFLICT(k) DO UPDATE SET v = ?1, at = ?2").bind(n, now).run();
  return { v: n, at: now };
}

// ---------------------------------------------------------------- 운영 (댓글 봇 · 운영 콘솔 — ADMIN_KEY)
async function admin(env, req, path, now) {
  const url = new URL(req.url);
  if (req.method === "GET" && path === "/v1/admin/new") {
    const since = Number(url.searchParams.get("since") || 0);
    // 답글이면 그 글(제목 · 내용 · 쓴 곳 · 캐릭터 글인지 · 캐릭터 글이면 누구 글인지)도 같이 — 봇이 글을 따로 부르지 않고 답을 쓰고, 캐릭터 글 줄기는 건너뛴다(그 줄기의 독자 답글에는 글쓴 캐릭터가 답한다)
    const rows = (await env.DB.prepare(
      `SELECT i.*, u.nick, u.ava, u.role, p.title AS p_title, p.text AS p_text, p.where_label AS p_where, p.deleted AS p_deleted, p.uid AS p_uid, pu.role AS p_role
       FROM items i LEFT JOIN users u ON u.uid = i.uid LEFT JOIN items p ON p.id = i.parent LEFT JOIN users pu ON pu.uid = p.uid
       WHERE i.created > ? ORDER BY i.created LIMIT 200`
    ).bind(since).all()).results;
    return { items: rows.map((r) => ({
      ...view(r, env.OWNER_UID), key: r.key, kind: r.kind, parent: r.parent, uid: r.uid, title: r.title, text: r.text,
      where_label: r.where_label || r.p_where || "",
      post: r.parent ? { title: r.p_title || "", text: r.p_text || "", deleted: !!r.p_deleted, char: r.p_role === "char", uid: r.p_role === "char" ? r.p_uid : undefined } : undefined,
    })) };
  }
  // 가려진 글(운영 현황 `댓글` 탭) — 글이 달린 곳 · 답글이면 그 글 · 셈에 넣은 신고 수
  if (req.method === "GET" && path === "/v1/admin/hidden") {
    const rows = (await env.DB.prepare(
      `SELECT i.id, i.key, i.kind, i.parent, i.uid, i.title, i.text, i.created, u.nick, u.banned, u.ban_until, u.warns,
         COALESCE(i.where_label, p.where_label, '') AS where_label, p.title AS post_title,
         (SELECT COUNT(*) FROM reports r WHERE r.item = i.id AND r.counted = 1) AS reports
       FROM items i LEFT JOIN users u ON u.uid = i.uid LEFT JOIN items p ON p.id = i.parent
       WHERE i.hidden = 1 AND i.deleted = 0 ORDER BY i.created DESC LIMIT 200`
    ).all()).results;
    return { items: [...rows, ...await fcHiddenList(env)].sort((a, b) => b.created - a.created) };
  }
  // 회원(운영 현황 `회원` 탭, 11-30) — 요약 숫자 + 조치가 필요한 회원. 캐릭터 · 운영자 · 별명 없는 옛 줄(탈퇴 · 옮긴 글)은 셈에서 뺀다.
  // 열 때마다 회원 표 전체를 훑지 않는다: 전체 회원 = 하루 한 번 세어 둔 값(stats) · 오늘 가입 = 가입일 색인 · 조치 목록 = 부분 색인 둘
  if (req.method === "GET" && path === "/v1/admin/users") {
    const today = Math.floor((now + 9 * 3600e3) / DAY), t0 = today * DAY - 9 * 3600e3, w7 = now - 7 * DAY;
    const [joined, writers, need, st, days, active, w7n, reported] = await env.DB.batch([
      env.DB.prepare(`SELECT COUNT(*) AS n FROM users u INDEXED BY users_joined WHERE u.joined >= ?2 AND ${MEMBER}`).bind(env.OWNER_UID, t0),
      env.DB.prepare(`SELECT COUNT(DISTINCT i.uid) AS n FROM items i JOIN users u ON u.uid = i.uid WHERE i.created >= ?2 AND ${MEMBER}`).bind(env.OWNER_UID, t0),
      // 조치가 필요한 회원 = 지금 정지 중 · 경고 2회 이상 · 허위 신고 2회 이상 · 최근 7일에 쓴 글이 2개 이상 가려짐
      env.DB.prepare(`WITH h7 AS (SELECT uid, COUNT(*) AS n FROM items INDEXED BY items_hidden WHERE hidden = 1 AND deleted = 0 AND created >= ?3 GROUP BY uid),
          cand AS (SELECT uid FROM users INDEXED BY users_flag WHERE banned = 1 OR ban_until > 0 OR warns >= 2 OR false_n >= 2
                   UNION SELECT uid FROM h7 WHERE n >= 2)
        SELECT u.uid, u.nick, u.banned, u.ban_until, u.warns, u.false_n, COALESCE(h7.n, 0) AS hidden7
        FROM cand JOIN users u ON u.uid = cand.uid LEFT JOIN h7 ON h7.uid = u.uid
        WHERE (u.role IS NULL OR u.role != 'char') AND u.uid != ?1
          AND (u.banned = 1 OR u.ban_until > ?2 OR u.warns >= 2 OR u.false_n >= 2 OR COALESCE(h7.n, 0) >= 2)
        ORDER BY u.banned DESC, u.ban_until DESC, u.warns DESC LIMIT 100`).bind(env.OWNER_UID, now, w7),
      env.DB.prepare("SELECT v, at FROM stats WHERE k = 'members'"),
      // 회원이 많을 때(2027-01-01): 전체를 넘겨 보는 대신 날짜별 가입 수(14일) · 최근 7일에 쓴 회원 · 활동 순위 — 모두 날짜 색인을 따라 읽는다
      env.DB.prepare(`SELECT CAST((u.joined + 32400000) / 86400000 AS INTEGER) AS d, COUNT(*) AS n FROM users u INDEXED BY users_joined
        WHERE u.joined >= ?2 AND ${MEMBER} GROUP BY d ORDER BY d`).bind(env.OWNER_UID, (today - 13) * DAY - 9 * 3600e3),
      env.DB.prepare(`SELECT i.uid, u.nick, u.banned, u.ban_until, u.warns, u.false_n,
          SUM(CASE WHEN i.kind = 'post' THEN 1 ELSE 0 END) AS posts, SUM(CASE WHEN i.kind = 'reply' THEN 1 ELSE 0 END) AS replies, SUM(i.hidden) AS hidden
        FROM items i INDEXED BY items_created JOIN users u ON u.uid = i.uid WHERE i.created >= ?2 AND i.deleted = 0 AND ${MEMBER}
        GROUP BY i.uid ORDER BY COUNT(*) DESC, MAX(i.created) DESC LIMIT 10`).bind(env.OWNER_UID, w7),
      env.DB.prepare(`SELECT COUNT(DISTINCT i.uid) AS n FROM items i INDEXED BY items_created JOIN users u ON u.uid = i.uid WHERE i.created >= ?2 AND i.deleted = 0 AND ${MEMBER}`).bind(env.OWNER_UID, w7),
      env.DB.prepare(`SELECT i.uid, u.nick, u.banned, u.ban_until, u.warns, u.false_n, COUNT(*) AS reports, SUM(r.counted) AS counted
        FROM reports r JOIN items i ON i.id = r.item JOIN users u ON u.uid = i.uid WHERE r.created >= ?2 AND ${MEMBER}
        GROUP BY i.uid ORDER BY reports DESC, MAX(r.created) DESC LIMIT 10`).bind(env.OWNER_UID, w7),
    ]);
    const total = st.results[0] || await countMembers(env, now);   // 예약 작업이 아직 한 번도 안 돌았으면 지금 한 번 세어 둔다
    const byDay = new Map(days.results.map((x) => [x.d, x.n]));
    return { total: total.v, total_at: total.at, joined_today: (joined.results[0] || {}).n || 0, writers_today: (writers.results[0] || {}).n || 0, need: need.results,
      days: Array.from({ length: 14 }, (_, k) => ({ day: (today - 13 + k) * DAY, n: byDay.get(today - 13 + k) || 0 })),   // day = 그 한국 날짜의 UTC 0시(ms)
      writers_7d: (w7n.results[0] || {}).n || 0, top_writers: active.results, top_reported: reported.results };
  }
  // 전체 회원 목록(운영 현황 `회원` 탭) — 새로 가입한 순서로 한 쪽 50명(?page=1~). 가입일 색인을 따라 읽고, 가입 기록이 없는 옛 회원은 맨 뒤.
  // 싣는 것 = 서버에 있는 값만(별명 · 가입한 때 · 글 수 · 마지막 글 · 제재). 이름 · 이메일은 서버에 없다
  if (req.method === "GET" && path === "/v1/admin/members") {
    // 가입한 기간으로(2027-01-01, 전체를 넘겨 보지 않게) — ?from=&to= 한국 날짜(둘 다 그날 포함) 또는 ?day= 하루. 그 기간 회원만 50명씩 + 기간 전체 수
    const DRE = /^(\d{4})-(\d{2})-(\d{2})$/, kst0 = (m) => Date.UTC(+m[1], +m[2] - 1, +m[3]) - 9 * 3600e3;
    const dm = DRE.exec(url.searchParams.get("day") || ""), fm = DRE.exec(url.searchParams.get("from") || ""), tm = DRE.exec(url.searchParams.get("to") || "");
    if (dm || fm || tm) {
      if (!dm && !(fm && tm)) fail(400, "range", "from 과 to 를 함께 주세요.");
      const t0 = kst0(dm || fm), t1 = kst0(dm || tm) + DAY;
      if (!(t1 > t0) || t1 - t0 > 3660 * DAY) fail(400, "range", "기간을 다시 확인해 주세요.");   // 길이는 막지 않는다 — 한 번에 읽는 것은 50명씩이라 기간이 길어도 같다
      const page = Math.min(1e4, Math.max(1, Math.floor(Number(url.searchParams.get("page"))) || 1)), size = dm ? 30 : 50;
      const [cnt, list] = await env.DB.batch([
        env.DB.prepare(`SELECT COUNT(*) AS n FROM users u INDEXED BY users_joined WHERE u.joined >= ?2 AND u.joined < ?3 AND ${MEMBER}`).bind(env.OWNER_UID, t0, t1),
        env.DB.prepare(`SELECT u.uid, u.nick, u.joined, u.last, u.banned, u.ban_until, u.warns, u.false_n,
            (SELECT COUNT(*) FROM items i WHERE i.uid = u.uid AND i.kind = 'post' AND i.deleted = 0) AS posts,
            (SELECT COUNT(*) FROM items i WHERE i.uid = u.uid AND i.kind = 'reply' AND i.deleted = 0) AS replies
          FROM users u INDEXED BY users_joined WHERE u.joined >= ?2 AND u.joined < ?3 AND ${MEMBER}
          ORDER BY u.joined DESC, u.rowid DESC LIMIT ?4 OFFSET ?5`).bind(env.OWNER_UID, t0, t1, size + 1, (page - 1) * size),
      ]);
      const rows = list.results;
      return { day: dm ? dm[0] : null, from: (dm || fm)[0], to: (dm || tm)[0], page, size, total: (cnt.results[0] || {}).n || 0, more: rows.length > size, members: rows.slice(0, size) };
    }
    const page = Math.min(1e5, Math.max(1, Math.floor(Number(url.searchParams.get("page"))) || 1)), size = 50;
    const rows = (await env.DB.prepare(
      `SELECT u.uid, u.nick, u.joined, u.last, u.banned, u.ban_until, u.warns, u.false_n,
         (SELECT COUNT(*) FROM items i WHERE i.uid = u.uid AND i.kind = 'post' AND i.deleted = 0) AS posts,
         (SELECT COUNT(*) FROM items i WHERE i.uid = u.uid AND i.kind = 'reply' AND i.deleted = 0) AS replies
       FROM users u INDEXED BY users_joined WHERE ${MEMBER} ORDER BY u.joined DESC, u.rowid DESC LIMIT ?2 OFFSET ?3`
    ).bind(env.OWNER_UID, size + 1, (page - 1) * size).all()).results;
    return { page, size, more: rows.length > size, members: rows.slice(0, size) };
  }
  // 전체 회원 다시 세기(시험 · 손으로) — 평소엔 예약 작업(scheduled)이 하루 한 번
  if (path === "/v1/admin/stats" && req.method === "POST") return countMembers(env, now);
  // 회원 한 명(운영 현황 `회원` 탭) — 별명(대소문자 무관) 또는 uid. 탈퇴한 회원은 별명이 없어 uid 로만
  if (req.method === "GET" && path === "/v1/admin/user") {
    const nick = (url.searchParams.get("nick") || "").trim(), want = (url.searchParams.get("uid") || "").trim();
    let uid = want;
    if (!uid && nick) uid = ((await env.DB.prepare("SELECT uid FROM nicks WHERE nick = ?").bind(nick.toLowerCase()).first()) || {}).uid || "";
    if (!uid || uid.length > 128) fail(404, "gone", "그런 회원이 없습니다.");
    const u = await userRow(env, uid) || fail(404, "gone", "그런 회원이 없습니다.");
    const today = Math.floor((now + 9 * 3600e3) / DAY);
    const [cnt, got, made, items] = await env.DB.batch([
      env.DB.prepare(`SELECT SUM(CASE WHEN kind = 'post' AND deleted = 0 THEN 1 ELSE 0 END) AS posts, SUM(CASE WHEN kind = 'reply' AND deleted = 0 THEN 1 ELSE 0 END) AS replies,
          SUM(CASE WHEN hidden = 1 AND deleted = 0 THEN 1 ELSE 0 END) AS hidden FROM items WHERE uid = ?`).bind(uid),
      env.DB.prepare("SELECT COUNT(*) AS n, SUM(r.counted) AS counted FROM reports r JOIN items i ON i.id = r.item WHERE i.uid = ?").bind(uid),
      env.DB.prepare("SELECT COUNT(*) AS n FROM reports WHERE uid = ?").bind(uid),
      env.DB.prepare(`SELECT i.id, i.key, i.kind, i.parent, i.title, i.text, i.created, i.hidden, i.deleted,
          COALESCE(i.where_label, p.where_label, '') AS where_label, p.title AS post_title
        FROM items i LEFT JOIN items p ON p.id = i.parent WHERE i.uid = ? ORDER BY i.created DESC LIMIT 10`).bind(uid),
    ]);
    const c = cnt.results[0] || {}, g = got.results[0] || {};
    return {
      user: { uid: u.uid, nick: u.nick, char: u.role === "char", left: !u.nick, joined: u.joined || null, agreed: u.agreed || null, nick_at: u.nick_at || null,
        banned: !!u.banned, ban_until: u.ban_until > now ? u.ban_until : null, warns: u.warns, false_n: u.false_n, today: u.day === today ? u.n : 0 },
      posts: c.posts || 0, replies: c.replies || 0, hidden: c.hidden || 0,
      reports_got: g.n || 0, reports_counted: g.counted || 0, reports_made: (made.results[0] || {}).n || 0,
      items: items.results,
    };
  }
  if (path === "/v1/admin/invest") return req.method === "GET" ? investDump(env, url.searchParams.get("after") || "") : investStore(env, now, await body(req, 2e7));
  if (path === "/v1/admin/forecast/file" || path === "/v1/admin/forecast/book") return fcFile(env, req, url, path.endsWith("book"));
  if (req.method === "GET" && path === "/v1/admin/forecast") return fcDump(env, Number(url.searchParams.get("since")) || 0, url.searchParams.get("after") || "");
  const b = await body(req);
  // 전망(12-29): 가상 투자자 글 올리기(as = char-01 ~ 30 · 하루 수 · 20초 없음) · 가리기 · 탈퇴한 번호 지움 알림
  if (path === "/v1/admin/forecast") return fcCreate(env, await charOf(env, b.as), now, b, true);
  if (path === "/v1/admin/forecast/hide") return fcHide(env, now, b.id, b.hide !== false);
  if (path === "/v1/admin/forecast/rewrite") return fcRewrite(env, now, b);
  if (path === "/v1/admin/forecast/sweep") return fcSweep(env);
  if (path === "/v1/admin/forecast/gone") return fcGoneAck(env, b);
  if (path === "/v1/admin/forecast/replay") return fcReplay(env, now, b);
  // 캐릭터로 쓰기(11-30): as = char-01~10. 운영자(Newfact) 답글은 as 없이 그대로
  if (path === "/v1/admin/post") return createPost(env, await charOf(env, b.as), now, b, 0);
  if (path === "/v1/admin/reply") return b.as ? createReply(env, await charOf(env, b.as), now, b, 0) : createReply(env, env.OWNER_UID, now, b);
  if (path === "/v1/admin/char") return setChar(env, now, b);
  if (path === "/v1/admin/remove") return removeItem(env, env.OWNER_UID, b, true);
  if (path === "/v1/admin/restore" || path === "/v1/admin/hide") {
    if (FC_ID_RE.test(b.item)) { const hide = path === "/v1/admin/hide"; await fcHide(env, now, b.item, hide); return { item: b.item, hidden: hide }; }   // 전망 번호면 전망
    const item = await env.DB.prepare("SELECT * FROM items WHERE id = ?").bind(idOk(b.item)).first() || fail(404, "gone", "없는 글입니다.");
    const h = path === "/v1/admin/hide" ? 1 : 0;
    // 되살리기(3-6절 ③ · ④) = 그 글은 보호(guard — 다시 자동으로 가리지 않음, 신고는 확인 목록만) +
    // 셈에 들어갔던 신고자마다 허위 신고 1회(처음 되살릴 때만). 신고 기록은 지우지 않는다(헌법 제4조)
    const st = [env.DB.prepare(h ? "UPDATE items SET hidden = 1 WHERE id = ?" : "UPDATE items SET hidden = 0, guard = 1 WHERE id = ?").bind(item.id)];
    if (!h && !item.guard) st.push(env.DB.prepare("UPDATE users SET false_n = false_n + 1 WHERE uid IN (SELECT uid FROM reports WHERE item = ? AND counted = 1)").bind(item.id));
    await env.DB.batch(st);
    await refresh(env, await postOf(env, item));
    return { item: item.id, hidden: !!h };
  }
  // 확인할 신고 = 셈에 넣지 않은 신고(아직 보이는 글만 · `문제없음` 으로 확인한 것 빼고) — 운영 현황 `가려진 글` 옆
  if (path === "/v1/admin/reports") {
    const rows = (await env.DB.prepare(
      `SELECT r.item, r.uid AS reporter, r.verdict, r.created AS reported, i.key, i.kind, i.parent, i.uid, i.title, i.text, i.created, u.nick,
         COALESCE(i.where_label, p.where_label, '') AS where_label, p.title AS post_title
       FROM reports r JOIN items i ON i.id = r.item LEFT JOIN users u ON u.uid = i.uid LEFT JOIN items p ON p.id = i.parent
       WHERE r.counted = 0 AND r.seen = 0 AND i.deleted = 0 AND i.hidden = 0 ORDER BY r.created DESC LIMIT 200`
    ).all()).results;
    return { items: [...rows, ...await fcReportList(env)].sort((a, b) => b.reported - a.reported) };
  }
  // 문제없음 = 그 글의 셈에 넣지 않은 신고를 확인함으로(목록에서 빠짐, 신고 기록은 그대로). 그 뒤 새 신고는 다시 목록에
  if (path === "/v1/admin/dismiss") {
    const id = FC_ID_RE.test(b.item) ? b.item : idOk(b.item);
    const r = await env.DB.prepare("UPDATE reports SET seen = 1 WHERE item = ? AND counted = 0 AND seen = 0").bind(id).run();
    return { item: id, seen: r.meta.changes };
  }
  // 제재 단계(운영원칙 3-2): warn = 경고 1회 · days = 기간 정지(기본 7일) · perm = 영구 정지 · off = 풀기. 옛 {on} 도 받는다
  if (path === "/v1/admin/ban") {
    if (typeof b.uid !== "string" || !b.uid) fail(400, "uid", "uid 가 없습니다.");
    const level = b.level || (b.on ? "perm" : b.on === false ? "off" : "");
    const days = Math.max(1, Math.min(365, Number(b.days) || 7));
    const sets = { warn: "warns = warns + 1", days: `ban_until = ${now + days * DAY}`, perm: "banned = 1", off: "banned = 0, ban_until = 0" }[level];
    if (!sets) fail(400, "level", "level = warn · days · perm · off");
    await env.DB.batch([
      env.DB.prepare("INSERT INTO users (uid) VALUES (?) ON CONFLICT(uid) DO NOTHING").bind(b.uid),
      env.DB.prepare(`UPDATE users SET ${sets} WHERE uid = ?`).bind(b.uid),
    ]);
    if (((await investRow(env, b.uid)) || {}).stat) await writeRank(env, now);
    const u = await userRow(env, b.uid);
    return { uid: b.uid, banned: !!u.banned, suspended_until: u.ban_until > now ? u.ban_until : null, warns: u.warns };
  }
  // 글 하나 자세히(운영 콘솔): 지금 판 · 이전 판들 · 신고(시각) — 신고 때 판 = 신고 시각 뒤 첫 이전 판, 없으면 지금 판
  if (path === "/v1/admin/item") {
    const id = idOk(b.item);
    const item = await env.DB.prepare(`${SEL} WHERE i.id = ?`).bind(id).first() || fail(404, "gone", "없는 글입니다.");
    const edits = (await env.DB.prepare("SELECT title, text, sym, at FROM post_edits WHERE item = ? ORDER BY at").bind(id).all()).results;
    const reports = (await env.DB.prepare("SELECT uid, why, created FROM reports WHERE item = ? ORDER BY created").bind(id).all()).results;
    return { item, edits, reports };
  }
  if (path === "/v1/admin/sweep" && req.method === "POST") return moveSweep(env, now);   // 옮기기 사본 가운데 10일 지난 것 지우기(시험 · 손으로) — 내용은 돌려주지 않는다
  if (path === "/v1/admin/flush") return { pending: await drain(env, Math.min(DRAIN, Math.max(1, Math.floor(Number(b.max)) || DRAIN))) };
  if (path === "/v1/admin/feed") return { counts: await flushFeeds(env, true) };   // 토론방 모음 파일 전부 다시(처음 한 번 · 손으로)
  // 옛 댓글 옮기기(Firestore → D1) — 제목이 없던 옛 글은 내용 앞 40자를 제목으로
  if (path === "/v1/admin/import") {
    const key = keyOk(b.key);
    const text = str(b.text, "내용", 1, 2000);
    const created = Number(b.created) || now;
    await env.DB.prepare("INSERT INTO users (uid, nick) VALUES (?, ?) ON CONFLICT(uid) DO NOTHING").bind(String(b.uid), null).run();
    const [, placeRow] = await env.DB.batch([
      env.DB.prepare("INSERT INTO places (key, posts, last_seq) VALUES (?1, 1, 1) ON CONFLICT(key) DO UPDATE SET posts = posts + 1, last_seq = last_seq + 1").bind(key),
      env.DB.prepare("SELECT last_seq FROM places WHERE key = ?").bind(key),
    ]);
    const id = newId(), seq = placeRow.results[0].last_seq;
    await env.DB.prepare("INSERT INTO items (id, key, kind, seq, uid, title, text, created) VALUES (?, ?, 'post', ?, ?, ?, ?, ?)")
      .bind(id, key, seq, String(b.uid), (b.title || text.replace(/\s+/g, " ")).slice(0, 40), text, created).run();
    await refresh(env, { id, key, seq, kind: "post" });
    return { id, key, seq };
  }
  return fail(404, "none", "없는 주소입니다.");
}

// ---------------------------------------------------------------- 길 찾기
async function route(req, env) {
  const url = new URL(req.url);
  const path = url.pathname.replace(/\/+$/, "");
  const now = env.TEST_MODE === "1" && req.headers.get("X-Test-Now") ? Number(req.headers.get("X-Test-Now")) : Date.now();

  if (env.TEST_MODE === "1" && path === "/__file") {   // 로컬 시험만 — 배포에선 board.newfact.app 이 이 일을 한다
    if (req.method === "PUT") { await env.FILES.put(url.searchParams.get("p") || "", await req.text(), { httpMetadata: FILE_HEAD }); return json({ ok: true }); }   // 하루 한 번 실행이 올린 파일 흉내
    const o = await env.FILES.get(url.searchParams.get("p") || "");
    return o ? new Response(o.body, { headers: { "Content-Type": "application/json; charset=utf-8", "X-Cache-Control": o.httpMetadata?.cacheControl || "" } }) : json({ error: "none" }, 404);
  }
  if (path.startsWith("/v1/admin/")) {
    if (!isAdmin(req, env)) fail(403, "admin", "운영 키가 없습니다.");
    const out = await admin(env, req, path, now);
    return out instanceof Response ? out : json(out);
  }
  if (path === "/v1/health") return json({ ok: true });

  const uid = await whoami(req, env);
  if (req.method === "GET" && path === "/v1/me") return json(await me(env, uid, now, url.searchParams.get("key"), url.searchParams.get("feed") === "1"));
  if (req.method === "GET" && path === "/v1/me/items") return json(await myItems(env, uid, Number(url.searchParams.get("before")) || 0, url.searchParams.get("kind")));
  if (path === "/v1/transfer") {
    if (req.method === "PUT") return json(await moveSend(env, uid, now, await body(req, MOVE_MAX * 2)));
    if (req.method === "GET") return json(await moveGet(env, uid, now));
    if (req.method === "DELETE") return json(await moveDrop(env, uid));
  }
  if (path === "/v1/invest") {
    if (req.method === "GET") return json(await investGet(env, uid, now, url.searchParams.get("book") === "1"));
    if (req.method === "PUT") return json(await investStart(env, uid, now, await body(req)));
    if (req.method === "DELETE") return json(await investOff(env, uid, now));
  }
  if (req.method === "PUT" && path === "/v1/invest/open") return json(await investOpen(env, uid, now, await body(req)));
  if (req.method === "POST" && path === "/v1/invest/again") return json(await investStart(env, uid, now, {}, true));
  if (path === "/v1/invest/order") {
    if (req.method === "POST") return json(await investOrder(env, uid, now, await body(req)), 201);
    if (req.method === "DELETE") return json(await investCancel(env, uid, now, await body(req)));
  }
  if (path === "/v1/forecast") {
    if (req.method === "GET") return json(await fcMine(env, uid, now));
    if (req.method === "POST") return json(await fcCreate(env, uid, now, await body(req)), 201);
  }
  if (req.method === "POST" && path === "/v1/agree") return json(await agree(env, uid, now, await body(req)));
  if (req.method === "PUT" && path === "/v1/profile") return json(await setProfile(env, uid, now, await body(req)));
  if (req.method === "POST" && path === "/v1/post") return json(await createPost(env, uid, now, await body(req)), 201);
  if (req.method === "POST" && path === "/v1/reply") return json(await createReply(env, uid, now, await body(req)), 201);
  if (req.method === "POST" && path === "/v1/react") return json(await react(env, uid, now, await body(req)));
  if (path === "/v1/forecast/react") {
    if (req.method === "GET") return json(await fcReacts(env, uid, url.searchParams.get("ids") || ""));
    if (req.method === "POST") return json(await fcReact(env, uid, now, await body(req)));
  }
  if (req.method === "POST" && path === "/v1/forecast/report") return json(await fcReport(env, uid, now, await body(req)));
  if (req.method === "POST" && path === "/v1/report") return json(await report(env, uid, now, await body(req)));
  if (req.method === "DELETE" && path === "/v1/item") return json(await removeItem(env, uid, await body(req), false));
  if (req.method === "PUT" && path === "/v1/item") return json(await editItem(env, uid, now, await body(req)));
  if (req.method === "DELETE" && path === "/v1/me") return json(await leave(env, uid, now));
  if (req.method === "POST" && path === "/v1/me/drain") return json({ pending: await drainAll(env) });
  return fail(404, "none", "없는 주소입니다.");
}

export default {
  async scheduled(event, env, ctx) {   // wrangler.toml [triggers] — 한국 0시 10분, 전체 회원 세기 · 토론방 모음 파일 전부 다시(NEW 표시 · 빠진 것 맞춤)
    ctx.waitUntil(moveSweep(env, Date.now()).catch((e) => console.error("sweep", e && e.stack || e)));   // 옮기기 사본 10일 지난 것 지우기
    ctx.waitUntil(fcSweep(env).then(() => fcDrain(env, FC_DRAIN)).catch((e) => console.error("fc sweep", e && e.stack || e)));   // 탈퇴한 회원의 전망 기록 남은 것 지우기
    ctx.waitUntil(countMembers(env, Date.now()).then(() => flushFeeds(env, true)));
  },
  async fetch(req, env, ctx) {
    const h = cors(req, env);
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: h });
    try {
      const res = await route(req, env);
      if (FEED_DIRTY.size) { const p = flushFeeds(env).catch((e) => console.error("feed", e && e.stack || e)); if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p; }   // 응답은 먼저 — 모음 파일은 뒤에서
      for (const [k, v] of Object.entries(h)) res.headers.set(k, v);
      return res;
    } catch (e) {
      if (e instanceof Fail) return json({ error: e.code, message: e.message }, e.status, h);
      console.error(e && e.stack || e);
      return json({ error: "server", message: "잠시 뒤 다시 시도해 주세요." }, 500, h);
    }
  },
};
