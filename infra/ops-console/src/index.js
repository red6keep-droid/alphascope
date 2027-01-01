// 관리자 전용 운영 페이지.
//
// 보여 주는 것 — 날짜(KST) 하나에 대해:
//   1) 리포트별 발행 현황: 발행 · 갱신 · 이미 있음 · 미발행(이유) · 에러 중단 · 실행 없음(예약 누락)
//   2) AI 모델 사슬: 단계별 성공/시도, 예비 · 대체 전환, 한도, 검사 탈락, 전부 실패
//   3) 정보 수집 오류: 소스별 실패 줄 · 운영 알림(notify)
//   4) 그 밖의 워크플로 실패 (뉴스 · 시세 · 댓글)
// 자료: Cloudflare KV(OPS_KV) 의 운영 기록(experiments/ops_log.py 가 실행마다 씀) + GitHub Actions 실행 목록(API).
//
// 접근: GitHub OAuth 로그인 → ADMIN_GITHUB_LOGINS 의 계정만 통과.
//       또는 블로그 구글 로그인(Firebase) — 블로그 메뉴 `운영 현황` 이 ID 토큰을 POST /fb-login 으로 보낸다. 서명(구글 공개 키) · 프로젝트 ·
//       만료를 확인하고 ADMIN_FIREBASE_UIDS 의 UID 만 통과.
// 첫 화면(/) = 운영 대시보드 — experiments/ops-dashboard/build_ops.py 가 한 시간마다 만들어 KV dash:html 에 올린 페이지를 그대로 보낸다.
// 날짜별 실행 화면은 /runs.
// GITHUB_CLIENT_ID · GITHUB_CLIENT_SECRET · SESSION_SECRET · ADMIN_GITHUB_LOGINS 중 하나라도 없으면 아무것도 보여 주지 않는다.

const REPO = "red6keep-droid/alphascope";

// days: KST 요일(0=일) 가운데 실행이 예정된 날. 데일리는 뉴욕 월~금 장 마감 뒤 → KST 화~토 아침.
const REPORTS = [
  { key: "daily", name: "미국 증시 데일리", file: "test-daily-report.yml", wf: "Test Daily Report", at: "06:00", days: [2, 3, 4, 5, 6] },
  { key: "nvda", name: "NVDA 리포트", file: "nvda-report.yml", wf: "NVDA Report", at: "06:30", days: [0, 1, 2, 3, 4, 5, 6] },
  { key: "radar", name: "인물 발언 레이더", file: "people-radar.yml", wf: "People Radar", at: "07:00", days: [0, 1, 2, 3, 4, 5, 6] },
  { key: "media", name: "미디어 데일리", file: "media-daily.yml", wf: "Media Daily", at: "08:00 · 10:15", days: [1, 2, 3, 4, 5] },
];

// ---------------------------------------------------------------- 접근 (GitHub 로그인)
// /login → GitHub 인증 → /callback 에서 계정 이름을 ADMIN_GITHUB_LOGINS 와 대조 → HMAC 서명 세션 쿠키(12시간).
// GitHub 액세스 토큰은 계정 이름 확인에만 쓰고 저장하지 않는다. 범위(scope) 없이 요청 — 공개 프로필만 읽힌다.
const SESSION_COOKIE = "__Host-ops_s";
const STATE_COOKIE = "__Host-ops_state";
const SESSION_SECONDS = 12 * 3600;
const enc = new TextEncoder();
const b64url = (bytes) => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const b64urlDecode = (s) => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), (c) => c.charCodeAt(0)));

function config(env) {
  const c = {
    clientId: (env.GITHUB_CLIENT_ID || "").trim(),
    clientSecret: (env.GITHUB_CLIENT_SECRET || "").trim(),
    sessionSecret: (env.SESSION_SECRET || "").trim(),
    admins: (env.ADMIN_GITHUB_LOGINS || "").split(",").map((x) => x.trim().toLowerCase()).filter(Boolean),
    fbProject: (env.FIREBASE_PROJECT_ID || "").trim(),
    fbUids: (env.ADMIN_FIREBASE_UIDS || "").split(",").map((x) => x.trim()).filter(Boolean),
    blogOrigins: (env.BLOG_ORIGIN || "").split(",").map((x) => x.trim()).filter(Boolean),   // 쉼표로 여러 주소 (2026-11-21 www.newfact.app 연결, 옛 blogspot 도 둠)
  };
  const missing = [!c.clientId && "GITHUB_CLIENT_ID", !c.clientSecret && "GITHUB_CLIENT_SECRET", !c.sessionSecret && "SESSION_SECRET", !c.admins.length && "ADMIN_GITHUB_LOGINS"].filter(Boolean);
  return { c, missing };
}

async function hmac(secret, data) {
  const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64url(new Uint8Array(await crypto.subtle.sign("HMAC", key, enc.encode(data))));
}

function safeEqual(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}

function cookie(req, name) {
  const m = (req.headers.get("Cookie") || "").match(new RegExp(`(?:^|;\\s*)${name.replace(/[-$]/g, "\\$&")}=([^;]+)`));
  return m ? m[1] : "";
}

const setCookie = (name, value, maxAge) => `${name}=${value}; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=${maxAge}`;

async function makeSession(c, login) {
  const payload = b64url(enc.encode(JSON.stringify({ login, exp: Math.floor(Date.now() / 1000) + SESSION_SECONDS })));
  return `${payload}.${await hmac(c.sessionSecret, payload)}`;
}

async function readSession(req, c) {
  const raw = cookie(req, SESSION_COOKIE);
  const [payload, sig] = raw.split(".");
  if (!payload || !sig || !safeEqual(sig, await hmac(c.sessionSecret, payload))) return null;
  try {
    const s = JSON.parse(b64urlDecode(payload));
    const login = String(s.login);
    const okUser = login.startsWith("google:") ? c.fbUids.includes(login.slice(7)) : c.admins.includes(login.toLowerCase());
    if (!(s.exp > Date.now() / 1000) || !okUser) return null;
    return s;
  } catch {
    return null;
  }
}

const redirect = (to, cookies = []) => {
  const h = new Headers({ Location: to, "Cache-Control": "no-store", "Referrer-Policy": "no-referrer" });
  for (const x of cookies) h.append("Set-Cookie", x);
  return new Response(null, { status: 302, headers: h });
};

function startLogin(url, c) {
  const state = b64url(crypto.getRandomValues(new Uint8Array(24)));
  const q = new URLSearchParams({ client_id: c.clientId, redirect_uri: `${url.origin}/callback`, state, scope: "", allow_signup: "false" });
  return redirect(`https://github.com/login/oauth/authorize?${q}`, [setCookie(STATE_COOKIE, state, 600)]);
}

async function finishLogin(req, url, c) {
  const state = url.searchParams.get("state") || "";
  const code = url.searchParams.get("code") || "";
  if (!code || !safeEqual(state, cookie(req, STATE_COOKIE))) return deny("로그인 요청이 맞지 않습니다. 다시 시도하세요.", 400);
  const tok = await fetch("https://github.com/login/oauth/access_token", {
    method: "POST",
    headers: { Accept: "application/json", "Content-Type": "application/json", "User-Agent": "alphascope-ops-console" },
    body: JSON.stringify({ client_id: c.clientId, client_secret: c.clientSecret, code, redirect_uri: `${url.origin}/callback` }),
  }).then((r) => r.json()).catch(() => ({}));
  if (!tok.access_token) return deny("GitHub 인증에 실패했습니다.", 403);
  const user = await fetch("https://api.github.com/user", {
    headers: { Authorization: `Bearer ${tok.access_token}`, Accept: "application/vnd.github+json", "User-Agent": "alphascope-ops-console" },
  }).then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
  const login = String(user.login || "");
  if (!login || !c.admins.includes(login.toLowerCase())) return deny("관리자 계정이 아닙니다.", 403);
  return redirect("/", [setCookie(SESSION_COOKIE, await makeSession(c, login), SESSION_SECONDS), setCookie(STATE_COOKIE, "", 0)]);
}

// ---------------------------------------------------------------- 블로그 구글 로그인 (Firebase ID 토큰)
// 구글 공개 키(JWK)로 RS256 서명 확인 → aud = 프로젝트 · iss = securetoken.google.com/프로젝트 · exp · iat · auth_time → sub(UID) 대조.
// 토큰은 확인에만 쓰고 저장하지 않는다. 블로그 화면에서만 보내도록 Origin 을 BLOG_ORIGIN 과 대조한다.
const FB_JWKS = "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com";
let jwksCache = { at: 0, keys: [] };

async function fbKeys() {
  if (Date.now() - jwksCache.at < 3600e3 && jwksCache.keys.length) return jwksCache.keys;
  const j = await fetch(FB_JWKS).then((r) => (r.ok ? r.json() : { keys: [] }));
  jwksCache = { at: Date.now(), keys: j.keys || [] };
  return jwksCache.keys;
}

async function verifyFirebase(token, c) {
  const [h, p, sig] = String(token || "").split(".");
  if (!h || !p || !sig) return null;
  let head, claims;
  try {
    head = JSON.parse(b64urlDecode(h));
    claims = JSON.parse(b64urlDecode(p));
  } catch {
    return null;
  }
  if (head.alg !== "RS256" || !head.kid) return null;
  const jwk = (await fbKeys()).find((k) => k.kid === head.kid);
  if (!jwk) return null;
  const key = await crypto.subtle.importKey("jwk", jwk, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
  const raw = Uint8Array.from(atob(sig.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((sig.length + 3) % 4)), (x) => x.charCodeAt(0));
  if (!(await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, raw, enc.encode(`${h}.${p}`)))) return null;
  const now = Date.now() / 1000;
  if (claims.aud !== c.fbProject || claims.iss !== `https://securetoken.google.com/${c.fbProject}`) return null;
  if (!(claims.exp > now) || !(claims.iat <= now + 60) || !(claims.auth_time <= now + 60) || !claims.sub) return null;
  return String(claims.sub);
}

async function firebaseLogin(req, c) {
  if (!c.fbProject || !c.fbUids.length || !c.blogOrigins.length) return deny("블로그 로그인 설정이 없습니다.", 403);
  if (!c.blogOrigins.includes(req.headers.get("Origin"))) return deny("블로그 메뉴에서 들어와 주세요.", 403);
  const form = await req.formData().catch(() => null);
  const uid = await verifyFirebase(form && form.get("id_token"), c).catch(() => null);
  if (!uid || !c.fbUids.includes(uid)) return deny("관리자 계정이 아닙니다.", 403);
  const h = new Headers({ Location: "/", "Cache-Control": "no-store", "Referrer-Policy": "no-referrer" });
  h.append("Set-Cookie", setCookie(SESSION_COOKIE, await makeSession(c, `google:${uid}`), SESSION_SECONDS));
  return new Response(null, { status: 303, headers: h });
}

function deny(why, status = 403) {
  return new Response(simplePage("접근 거부", why, status === 400 || /관리자|인증/.test(why)), { status, headers: HEADERS });
}

// ---------------------------------------------------------------- 자료
const kstToday = () => new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
const shiftDay = (d, n) => new Date(Date.parse(`${d}T00:00:00Z`) + n * 86400e3).toISOString().slice(0, 10);
const kstWeekday = (d) => new Date(`${d}T00:00:00Z`).getUTCDay();
const toKst = (iso) => (iso ? new Date(Date.parse(iso) + 9 * 3600e3).toISOString().slice(11, 16) : "");

async function gh(env, path) {
  const headers = { Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "alphascope-ops-console" };
  if (env.GITHUB_TOKEN) headers.Authorization = `Bearer ${env.GITHUB_TOKEN}`;
  const r = await fetch(`https://api.github.com/repos/${REPO}${path}`, { headers });
  if (!r.ok) throw new Error(`GitHub ${r.status}`);
  return r.json();
}

async function loadRuns(env, day) {
  // KST 하루 = UTC 전날 15:00 ~ 당일 14:59
  const range = `${shiftDay(day, -1)}T15:00:00Z..${day}T14:59:59Z`;
  const q = `created=${encodeURIComponent(range)}&per_page=50`;
  const per = await Promise.all(
    REPORTS.map((r) => gh(env, `/actions/workflows/${r.file}/runs?${q}`).then((j) => j.workflow_runs || []).catch((e) => ({ error: String(e.message || e) }))),
  );
  const failed = await gh(env, `/actions/runs?status=failure&${q}`).then((j) => j.workflow_runs || []).catch(() => []);
  return { per, failed };
}

async function loadParts(env, day) {
  if (!env.OPS_KV) return [];
  const out = [];
  let cursor;
  do {
    const page = await env.OPS_KV.list({ prefix: `ops:${day}:`, cursor });
    out.push(...page.keys.map((k) => k.name));
    cursor = page.list_complete ? null : page.cursor;
  } while (cursor && out.length < 500);
  const vals = await Promise.all(out.map((k) => env.OPS_KV.get(k, "json").catch(() => null)));
  return vals.filter(Boolean);
}

// ---------------------------------------------------------------- 판정
function verdict(rep, runs, parts, day, isToday) {
  const pubs = parts.flatMap((p) => p.publish || []);
  const done = pubs.find((x) => x.status === "published" || x.status === "updated") || pubs.find((x) => x.status === "already");
  const running = runs.find((r) => r.status !== "completed");
  const exc = parts.map((p) => p.exit && p.exit.exception).find(Boolean);
  const skip = pubs.find((x) => x.status === "skipped");
  const dry = pubs.find((x) => x.status === "dry-run");
  const failedRun = runs.find((r) => r.conclusion === "failure");
  const expected = rep.days.includes(kstWeekday(day));

  if (done) {
    const label = { published: "발행", updated: "발행 · 갱신", already: "이미 발행" }[done.status];
    return { tone: "ok", label, url: done.url, why: exc ? `발행 뒤 에러 : ${exc}` : "" };
  }
  if (running) return { tone: "info", label: "진행 중", why: `${toKst(running.created_at)} 시작` };
  if (exc) return { tone: "bad", label: "에러로 중단", why: exc };
  if (skip) return { tone: "warn", label: "미발행", why: skip.reason };
  if (failedRun) return { tone: "bad", label: "워크플로 실패", why: parts.length ? "파이썬 밖 단계에서 실패했습니다. 실행 기록을 확인하세요." : "운영 기록 없이 실패했습니다. 설치 · 체크아웃 단계일 수 있으니 실행 기록을 확인하세요." };
  if (dry) return { tone: "warn", label: "미발행", why: "게시 모드가 꺼진 실행(dry-run)입니다. 저장소 변수 *_PUBLISH 또는 수동 실행의 publish 입력을 확인하세요." };
  if (runs.length) return { tone: "warn", label: "미발행", why: parts.length ? "게시 단계 기록이 없습니다. 실행 기록을 확인하세요." : "운영 기록이 없습니다 (기록 기능 전 실행이거나 전송 실패)." };
  if (!expected) return { tone: "muted", label: "예정 없음", why: "" };
  if (isToday) return { tone: "muted", label: "실행 전", why: `예정 KST ${rep.at}경입니다. 시각이 지났다면 예약 실행이 누락된 것입니다.` };
  return { tone: "bad", label: "실행 없음", why: "예약 실행이 오지 않았습니다 (Cloudflare 트리거 · GitHub 예약 모두 누락)." };
}

function llmSummary(parts) {
  const usage = {};
  const events = {};
  for (const p of parts) {
    for (const [k, v] of Object.entries((p.llm && p.llm.usage) || {})) {
      usage[k] = usage[k] || { ok: 0, fail: 0 };
      usage[k].ok += v.ok || 0;
      usage[k].fail += v.fail || 0;
    }
    for (const [k, n] of Object.entries((p.llm && p.llm.events) || {})) events[k] = (events[k] || 0) + n;
  }
  return { usage, events };
}

// ---------------------------------------------------------------- 화면 — 블로그 디자인 가이드라인(디자인-가이드라인.md) 적용, 10-10절
// 본문 19px · 행간 34, 구획 제목 22px(폰 20), 카드 안 행간 24, 안내 ⓘ 14px #6B7280, 라벨 외곽선 알약 14px,
// 가로 구분선 카드 보이는 위아래 22px · 65/35, 흰 버튼, ":" · "·" 앞뒤 띄움, 줄표 금지, 날짜 점 표기, 여백 정수 px.
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const safeUrl = (u) => (/^https:\/\/[\w.-]+\//.test(String(u || "")) ? String(u) : "");
const runLink = (id) => `https://github.com/${REPO}/actions/runs/${encodeURIComponent(id)}`;

// 보이는 글 다듬기 (가이드라인 1절 5 · 9, 2-6): 줄표 → 쉼표, ":" · "·" 앞뒤 한 칸. 시각 09:30 · 비율 35:2 · 주소 :// 는 그대로
function fixText(s) {
  return String(s ?? "")
    .replace(/[ \t]+—[ \t]+/g, ", ")
    // 붙어 있는 콜론 뒤가 숫자면(시각 · 비율 · 코드 위치 narrate.py:124) 그대로
    .replace(/[ \t]*:[ \t]*/g, (m, i, t) => ((m === ":" && /\d/.test(t[i + 1] || "")) || t.slice(i + m.length, i + m.length + 2) === "//" ? m : " : "))
    .replace(/[ \t]*·[ \t]*/g, " · ");
}
const T = (s) => esc(fixText(s));
const dotDate = (d) => String(d).replace(/^(\d{4})-(\d{2})-(\d{2})$/, (_, y, m, dd) => `${+y}.${+m}.${+dd}`);

const INFO_ICON = '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" class="ic" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="8" cy="8" r="6.5"/><path d="M8 7.2v4" stroke-linecap="round"/><circle cx="8" cy="5" r=".9" fill="currentColor" stroke="none"/></svg>';
const LINK_ICON = '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3h4v4"/><path d="M13 3 7 9"/><path d="M11 9v4H3V5h4"/></svg>';
const CHEV = '<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 6l4 4 4-4"/></svg>';

// 상태 → 라벨 종류 (가이드라인 5절 색): 정상 녹색 · 미발행 주황(불확실) · 문제 빨강 · 진행 중 파랑 · 그 밖 회색
const PILL_KIND = { ok: "good", warn: "uncertain", bad: "positive", info: "negative", muted: "neutral" };
const pill = (text, tone) => `<span class="pill ${PILL_KIND[tone] || "neutral"}">${T(text)}</span>`;
const link = (href, label) => `<a class="lnk" href="${esc(href)}" target="_blank" rel="noopener noreferrer" aria-label="${esc(label)}" title="${esc(label)}">${LINK_ICON}</a>`;
const EVENT_TONE = { "전부 실패": "bad", "예비": "warn", "한도": "warn", "검사 탈락": "warn", "대체": "muted" };
const RUN_EVENT = { schedule: "GitHub 예약", workflow_dispatch: "트리거 · 수동" };
const RUN_STATE = { success: ["성공", "ok"], failure: ["실패", "bad"], cancelled: ["취소", "muted"], skipped: ["건너뜀", "muted"] };

const dotList = (items) => (items.length ? `<ul class="dots">${items.map((x) => `<li><span class="dot"></span><span>${x}</span></li>`).join("")}</ul>` : "");
const muted = (t) => `<p class="muted-line">${INFO_ICON}${T(t)}</p>`;

// H 아코디언 줄 (가이드라인 2-1 H): 접힌 줄 = 구분명 16px 굵게 왼쪽 · 값 오른쪽 굵게 · 31px 화살표 버튼(블로그 접기 버튼과 같게, 2026-11-07)
function accRow(name, valueHtml, inner, open) {
  return `<details class="acc"${open ? " open" : ""}><summary class="row"><span class="row-l name">${T(name)}</span><span class="row-r val">${valueHtml}</span><span class="chev">${CHEV}</span></summary><div class="acc-body">${inner}</div></details>`;
}

function renderReport(rep, runs, parts, day, isToday, runsError) {
  const v = verdict(rep, runs, parts, day, isToday);
  const { usage, events } = llmSummary(parts);
  const collect = parts.flatMap((p) => (p.warnings || []).filter((w) => w.cat === "collect").map((w) => w.text));
  const notes = parts.flatMap((p) => Object.entries(p.notify || {}).map(([k, n]) => (n > 1 ? `${k} ×${n}` : k)));
  const other = parts.flatMap((p) => (p.warnings || []).filter((w) => w.cat !== "collect").map((w) => w.text));
  const url = safeUrl(v.url);

  // 결과 카드 — 발행이면 글 링크, 아니면 이유. 색 배경은 상태(가이드라인 2절 강조 카드 방향 색)
  const head = url || v.why
    ? `<div class="card state-${v.tone}">${url ? `<p class="lead">${T(v.label === "이미 발행" ? "오늘 글이 이미 있습니다" : "오늘 글을 발행했습니다")} ${link(url, "발행된 글 열기")}</p>` : ""}${v.why ? `<p class="lead${url ? " sub" : ""}">${T(v.why)}</p>` : ""}${runsError ? `<p class="lead sub">${T(`GitHub 실행 목록을 읽지 못했습니다 : ${runsError}`)}</p>` : ""}</div>`
    : "";

  // AI 모델 — 단계별 성공/시도 줄 + 예비 · 대체 · 한도 · 검사 탈락 · 전부 실패
  const steps = Object.entries(usage);
  const evs = Object.entries(events).sort((a, b) => b[1] - a[1]);
  const fails = steps.reduce((n, [, u]) => n + u.fail, 0);
  const aiValue = !steps.length ? `<span class="none">없음</span>` : evs.length ? `전환 ${evs.length}` : "정상";
  const aiInner = steps.length
    ? steps.map(([k, u]) => `<div class="sub-row"><span class="row-l">${esc(k)}${u.fail ? `<span class="subline warn-t">실패 ${u.fail}</span>` : ""}</span><span class="row-r val">${u.ok} / ${u.ok + u.fail}</span></div>`).join("") +
      dotList(evs.map(([k, n]) => {
        const kind = (k.match(/^(검사 탈락|전부 실패|예비|대체|한도)/) || [k.split(" ")[0]])[0];
        return `${T(k.slice(kind.length).trim())}${n > 1 ? ` <span class="sub-t">×${n}</span>` : ""}${pill(kind, EVENT_TONE[kind] || "muted")}`;
      }))
    : muted("이 날 AI 호출 기록이 없습니다.");

  // 정보 수집 — 운영 알림(notify) + 수집 실패 줄
  const nCollect = new Set([...notes, ...collect]).size;
  const collectInner = nCollect ? dotList([...new Set([...notes, ...collect])].map(T)) : muted("수집 오류가 없습니다.");
  const otherInner = dotList([...new Set(other)].map(T));

  // 실행 기록 — 시각 · 계기 · 결과 · GitHub 링크
  const runInner = runs.length
    ? runs.map((r) => {
        const [lab, tone] = RUN_STATE[r.conclusion] || ["진행 중", "info"];
        return `<div class="sub-row"><span class="row-l">${toKst(r.created_at)} · ${T(RUN_EVENT[r.event] || r.event)}</span><span class="row-r">${pill(lab, tone)}${link(runLink(r.id), "GitHub 실행 기록 열기")}</span></div>`;
      }).join("")
    : muted("이 날 실행이 없습니다.");

  const rows = [
    accRow("AI 모델", aiValue === "정상" ? "정상" : steps.length ? `<span class="warn-t">${T(aiValue)}</span>` : aiValue, aiInner, fails > 0 && v.tone !== "ok"),
    accRow("정보 수집", nCollect ? `<span class="warn-t">오류 ${nCollect}</span>` : "정상", collectInner, nCollect > 0),
    other.length ? accRow("그 밖의 경고", `${new Set(other).size}`, otherInner, false) : "",
    accRow("실행 기록", `${runs.length}회`, runInner, false),
  ].join("");

  return `<section class="rep">
<h2>${T(rep.name)}<span class="h2-sum">${INFO_ICON}${T(`예정 KST ${rep.at}경`)}</span>${pill(v.label, v.tone)}</h2>
${head}<div class="card multi">${rows}</div></section>`;
}

const CSS = `
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:#fff;color:#333;font-family:'Noto Sans KR',-apple-system,'Apple SD Gothic Neo','Malgun Gothic',sans-serif;font-size:19px;line-height:35px;word-break:keep-all;-webkit-tap-highlight-color:transparent}
main{max-width:860px;margin:0 auto;padding:12px 20px 48px}
a{color:#1a73e8}
.top{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:4px 12px;margin:0 0 14px}
h1{margin:0;color:#111;font-size:35px;line-height:45px;font-weight:700}
.h1-date{font-size:14px;line-height:20px;color:#7A7A7A;font-weight:400;white-space:nowrap}
.nav{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px}
.btn{display:inline-flex;align-items:center;justify-content:center;background:#fff;border:1px solid #B5BAC0;border-radius:8px;color:#111;font:inherit;font-size:16px;font-weight:700;line-height:24px;padding:11px 12px;text-decoration:none;cursor:pointer}
.btn:hover{border-color:#111}.btn:active{opacity:.55}
input.btn{font-weight:400;min-width:0}
.caps{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 10px}
.cap{display:inline-flex;align-items:center;gap:4px;padding:4px 12px;background:#fff;border:1px solid #E2E8F0;border-radius:999px;font-size:14px;line-height:20px;white-space:nowrap}
.cap .k{color:#6B7280}.cap b{color:#111}
h2{position:relative;display:flex;flex-wrap:wrap;align-items:center;gap:2px 10px;margin:28px 0 11px;padding:0;color:#111;font-size:22px;line-height:28px;font-weight:700}
.h2-sum{flex:1 1 160px;font-size:14px;line-height:20px;font-weight:400;color:#6B7280}
.ic{vertical-align:-2px;margin-right:4px}
.pill{display:inline-block;border:1px solid;border-radius:4px;padding:3px 5px 2px;margin:0 5px;font-size:14px;font-weight:400;line-height:1;white-space:nowrap;vertical-align:middle;position:relative;top:-1px}
h2 .pill{order:3;margin:0 0 0 auto;top:0}
.pill.good{border-color:#86EFAC;color:#15803D;background:#F0FDF4}
.pill.positive{border-color:#FCA5A5;color:#B91C1C;background:#FEF2F2}
.pill.negative{border-color:#93C5FD;color:#1D4ED8;background:#EFF6FF}
.pill.uncertain{border-color:#FDBA74;color:#C2410C;background:#fff}
.pill.neutral{border-color:#CBD5E1;color:#64748B;background:#fff}
.card{margin:0 0 8px;border:1px solid #E2E8F0;border-radius:10px;line-height:24px;min-width:0}
.card p.lead{margin:0;padding:12px 14px;overflow-wrap:anywhere}
.card p.lead.sub{padding-top:0;font-size:14px;line-height:20px;color:#7A7A7A}
.state-ok,.state-muted{background:#F8FAFC}
.state-warn{background:#FFFBEB;border-color:#FDE68A}
.state-bad{background:#FFF7ED;border-color:#FED7AA}
.state-info{background:#EFF6FF;border-color:#BFDBFE}
.lnk{display:inline-flex;vertical-align:-1px;margin-left:4px;color:#1a73e8;white-space:nowrap}
.multi{background:#fff;border-radius:8px}
.acc+.acc{border-top:1px solid #E2E8F0}
.row{display:flex;align-items:center;gap:12px;padding:19px 12px;cursor:pointer;list-style:none}
.row::-webkit-details-marker{display:none}
.row:active{background:#EEF2F7}
.row-l{flex:0 0 65%;max-width:65%;min-width:0}
.row-r{flex:1 1 0;min-width:0;text-align:right;word-break:keep-all}
.name{font-size:16px;font-weight:700;color:#111}
.val{font-weight:700;color:#111;white-space:nowrap}
.none{color:#999;font-weight:400}
.warn-t{color:#e8710a}
.chev{flex:none;display:inline-flex;align-items:center;justify-content:center;width:31px;height:31px;border:1px solid #E2E8F0;border-radius:7px;color:#111;margin-right:-4px}
.chev svg{transition:transform .15s}
details[open] .chev svg{transform:rotate(180deg)}
.acc-body{padding:0 12px 19px}
.sub-row{display:flex;align-items:center;gap:12px;padding:10px 0;border-top:1px solid #F1F5F9;font-size:16px}
.sub-row:first-child{border-top:1px solid #E2E8F0}
.sub-row .row-l{font-weight:700;color:#111;overflow-wrap:anywhere}
.subline{display:block;font-size:14px;line-height:20px;font-weight:400}
.sub-t{color:#7A7A7A;font-size:14px}
ul.dots{list-style:none;margin:8px 0 0;padding:0}
ul.dots li{display:flex;align-items:flex-start;gap:7px;margin:8px 0;font-size:14px;line-height:20px;color:#333;overflow-wrap:anywhere;word-break:break-word}
ul.dots .dot{flex:none;width:2px;height:2px;border-radius:50%;background:#333;margin-top:9px}
.muted-line{margin:8px 0 0;font-size:14px;line-height:20px;color:#6B7280}
.foot{margin:28px 0 0;padding:2px 0 0 12px;border-top:1px solid #f3f3f3;font-size:14px;line-height:20px;color:#6B7280}
.foot p{margin:6px 0}
@media (max-width:900px){h1{font-size:27px;line-height:37px}}
@media (max-width:680px){main{padding:5px 14px 40px}h1{font-size:23px;line-height:33px}h2{font-size:20px;line-height:26px}.h2-sum{order:4;flex-basis:100%}}
`;

function capsules(verdicts) {
  const n = (f) => verdicts.filter(f).length;
  const items = [["발행", n((v) => v.tone === "ok")], ["미발행", n((v) => v.tone === "warn")], ["문제", n((v) => v.tone === "bad")], ["진행 중 · 실행 전", n((v) => v.tone === "info" || v.label === "실행 전")]];
  return `<div class="caps">${items.map(([k, x]) => `<span class="cap"><span class="k">${T(k)} : </span><b>${x}</b></span>`).join("")}</div>`;
}

function page(day, body, who) {
  const today = kstToday();
  const nav = `<form class="nav" method="get" action="/runs">
<a class="btn" href="/">대시보드</a><a class="btn" href="?date=${shiftDay(day, -1)}">전날</a>${day < today ? `<a class="btn" href="?date=${shiftDay(day, 1)}">다음 날</a>` : ""}<a class="btn" href="/runs">오늘</a>
<input class="btn" type="date" name="date" value="${esc(day)}" max="${today}" aria-label="날짜 고르기"><button class="btn" type="submit">보기</button></form>`;
  return `<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>운영 현황</title><style>${CSS}</style></head><body><main>
<div class="top"><h1>운영 현황</h1><span class="h1-date">${dotDate(day)} (KST)</span></div>
${nav}${body}
<div class="foot"><p>${INFO_ICON}${T("자료 : 운영 기록 (Cloudflare KV · 180일 보관) · GitHub Actions 실행 목록. 새로고침하면 다시 읽습니다.")}</p>
<p>${INFO_ICON}${T(`관리자 : ${who || ""}`)} · <a href="/logout">로그아웃</a></p></div>
</main></body></html>`;
}

// 로그인 밖 화면(거부 · 로그아웃)도 같은 모양 — 문구 + 검은 테마 버튼(가이드라인 2-3)
function simplePage(title, msg, withLogin) {
  return `<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>${esc(title)}</title><style>${CSS}
.solo{max-width:480px;margin:40px auto}.dark{display:inline-block;background:#111;border:1px solid #111;color:#fff;border-radius:8px;font-size:16px;font-weight:700;line-height:24px;padding:12px 42px;text-decoration:none}.dark:active{opacity:.55}</style></head>
<body><main><div class="solo"><h1>${T(title)}</h1><p>${T(msg)}</p>${withLogin ? `<p><a class="dark" href="/login">GitHub로 로그인</a></p>` : ""}</div></main></body></html>`;
}

// ---------------------------------------------------------------- 메모 (운영자가 찾은 문제 · 리스크 → Claude 가 점검해 답을 단다)
// 저장 = 메모마다 KV 키 하나 memo:item:{id} = { id, kind, text, at, by, status, log: [{ at, by, status, note }] } — 지우지 않는다(만료 없음).
//   한 키에 모으면 KV 가 퍼지는 동안(최대 약 1분) 연달아 쓴 메모가 서로 덮어써 사라진다 → 메모끼리 키를 나눈다.
//   id = 쓴 시각(UTC 숫자) + 무작위 4자 — 시간순으로 정렬되고, 화면 번호(#n)는 그 순서의 자리.
// 화면 = build_ops.py 가 만든 dash:html 의 <!--MEMO_LIST--> · <!--RISK_MEMOS--> · <!--MEMO_OPTIONS--> 자리를 보낼 때 채운다.
// 카드 조각은 같은 페이지의 <!--MEMO_TPL {json} MEMO_TPL--> (디자인 규칙 원본 design_kit 에서 잘라 온 것).
const MEMO_PREFIX = "memo:item:";
const MEMO_MAX = 4000;
const MEMO_STATES = ["열림", "확인 중", "보류", "해결"];
const MEMO_OPEN = new Set(["열림", "확인 중", "보류"]);
const MEMO_TAB = "/#tab-%EA%B4%80%EB%A6%AC";   // #tab-관리 (메모는 관리 탭 안)

const newMemoId = () => new Date().toISOString().replace(/\D/g, "").slice(0, 17) + Math.random().toString(16).slice(2, 6);

async function loadMemos(env) {
  if (!env.OPS_KV) return [];
  const names = [];
  let cursor;
  do {
    const page = await env.OPS_KV.list({ prefix: MEMO_PREFIX, cursor });
    names.push(...page.keys.map((k) => k.name));
    cursor = page.list_complete ? undefined : page.cursor;
  } while (cursor);
  const vals = await Promise.all(names.map((k) => env.OPS_KV.get(k, "json").catch(() => null)));
  return vals.filter((x) => x && x.id).sort((a, b) => (a.id < b.id ? -1 : 1)).map((x, i) => ({ ...x, no: i + 1 }));
}

const kstStamp = (iso) => {
  const d = new Date(Date.parse(iso) + 9 * 3600e3);
  return `${d.getUTCMonth() + 1}.${d.getUTCDate()} ${String(d.getUTCHours()).padStart(2, "0")}:${String(d.getUTCMinutes()).padStart(2, "0")}`;
};
const who = (by) => (by === "Claude" ? "Claude" : "관리자");
const lines = (s) => esc(s).replace(/\r?\n/g, "<br>");

function memoCard(tpl, list, empty) {
  // 바꿀 글은 함수로 넘긴다 — 문자열로 넘기면 메모 속 `$&` · `$'` 가 특수 문자로 읽힌다
  const put = (s, k, v) => s.replace(k, () => v);
  if (!list.length) return tpl.open + put(put(put(tpl.first, "__N__", esc(empty)), "__V__", ""), "__S__", "") + tpl.close;
  const rows = list.map((x, i) => {
    const log = (x.log || []).map((l) => `${kstStamp(l.at)} ${who(l.by)}${l.status ? ` · ${esc(l.status)}` : ""}${l.note ? ` — ${lines(l.note)}` : ""}`);
    const sub = [`#${x.no} · ${esc(x.kind)} · ${kstStamp(x.at)} ${who(x.by)}`, ...log].join("<br>");
    const pill = put(tpl.pill[x.status] || tpl.pill["열림"], "__T__", esc(x.status));
    return put(put(put(i ? tpl.next : tpl.first, "__N__", lines(x.text)), "__V__", pill), "__S__", sub);
  });
  return tpl.open + rows.join(" ") + tpl.close;
}

async function fillMemos(dash, env) {
  const m = dash.match(/<!--MEMO_TPL ([\s\S]*?) MEMO_TPL-->/);
  if (!m) return dash;
  let tpl;
  try { tpl = JSON.parse(m[1]); } catch { return dash; }
  const items = await loadMemos(env);
  const order = (x) => (x.status === "열림" ? 0 : x.status === "확인 중" ? 1 : x.status === "보류" ? 2 : 3);
  const sorted = [...items].sort((a, b) => order(a) - order(b) || b.no - a.no);
  const open = sorted.filter((x) => MEMO_OPEN.has(x.status));
  const done = sorted.filter((x) => !MEMO_OPEN.has(x.status));
  // 해결한 메모 — 5개 펼침 + 나머지 접기(버리지 않음)
  const doneHtml = done.length
    ? memoCard(tpl, done.slice(0, 5), "") + (done.length > 5 ? `<details style="margin:0 0 8px;"><summary style="cursor:pointer;font-size:14px;line-height:20px;color:#6B7280;margin:0 0 8px;">해결한 메모 ${done.length - 5}개 더 보기</summary>${memoCard(tpl, done.slice(5), "")}</details>` : "")
    : "";
  const list = memoCard(tpl, open, "열린 메모가 없습니다") + doneHtml;
  const risks = memoCard(tpl, open.filter((x) => x.kind === "리스크"), "적어 둔 리스크가 없습니다");
  const options = sorted.map((x) => `<option value="${esc(x.id)}">#${x.no} ${esc(x.status)} · ${esc(String(x.text).slice(0, 40))}</option>`).join("");
  return dash.replace(m[0], () => "").replace("<!--MEMO_LIST-->", () => list).replace("<!--RISK_MEMOS-->", () => risks).replace("<!--MEMO_OPTIONS-->", () => options);
}

async function memoPost(req, url, env, session) {
  // 같은 주소에서 온 양식만 — 쿠키는 SameSite=Lax 라 다른 사이트 POST 엔 안 실리지만 한 번 더 막는다
  // 이 화면은 Referrer-Policy: no-referrer 라 브라우저가 Origin 을 `null` 로 보낸다 → Sec-Fetch-Site(항상 옴)로 본다
  const site = req.headers.get("Sec-Fetch-Site");
  const origin = req.headers.get("Origin");
  const sameSite = site ? site === "same-origin" : !origin || origin === "null" || origin === url.origin;
  if (!sameSite) return deny("다른 곳에서 온 요청입니다.", 403);
  if (!env.OPS_KV) return deny("저장소(KV)가 연결되지 않았습니다.", 500);
  const f = await req.formData();
  const text = String(f.get(url.pathname === "/memo" ? "text" : "note") || "").trim();
  if (text.length > MEMO_MAX) return deny(`메모는 ${MEMO_MAX.toLocaleString()}자까지입니다 (지금 ${text.length.toLocaleString()}자). 나눠서 남겨 주세요.`, 400);
  const at = new Date().toISOString();
  const by = String(session.login);
  if (url.pathname === "/memo") {
    if (!text) return deny("메모 내용이 비었습니다.", 400);
    const kind = f.get("kind") === "리스크" ? "리스크" : "문제";
    const id = newMemoId();
    await env.OPS_KV.put(MEMO_PREFIX + id, JSON.stringify({ id, kind, text, at, by, status: "열림", log: [] }));
    return redirect(MEMO_TAB);
  }
  const id = String(f.get("id") || "");
  if (!/^[0-9a-f]{17,24}$/.test(id)) return deny("그 메모를 찾지 못했습니다.", 400);
  const x = await env.OPS_KV.get(MEMO_PREFIX + id, "json");
  if (!x) return deny("그 메모를 찾지 못했습니다. 방금 쓴 메모면 1분쯤 뒤에 다시 해 주세요.", 400);
  const status = MEMO_STATES.includes(String(f.get("status"))) ? String(f.get("status")) : "";
  if (!status && !text) return deny("바꿀 상태나 덧붙일 말을 넣어 주세요.", 400);
  if (status) x.status = status;
  x.log = [...(x.log || []), { at, by, status, note: text }];
  await env.OPS_KV.put(MEMO_PREFIX + id, JSON.stringify(x));
  return redirect(MEMO_TAB);
}

// ---------------------------------------------------------------- 댓글 (가려진 글 · 확인할 신고 — 2026-11-30)
// 화면 = build_ops.py 가 넣은 `댓글` 탭 틀의 <!--BOARD_HIDDEN--> · <!--BOARD_REPORTS--> · __BH_N__ · __BR_N__ · 요약 줄 __BOARD_V__ · __BOARD_S__ 를
//   페이지를 보낼 때마다 새 댓글 서버(newfact-board /v1/admin/hidden · reports)에서 바로 읽어 채운다. 카드 모양 = <!--BOARD_TPL {json} BOARD_TPL-->
//   (원본 = experiments/ops-dashboard/mock_ops_board.py). 운영 키 = 이 Worker 비밀값 BOARD_ADMIN_KEY(댓글 서버 ADMIN_KEY 와 같은 값).
// 버튼 = POST /board — 같은 주소에서 온 양식만, 운영 키로 댓글 서버를 대신 부른 뒤 댓글 탭으로 돌아간다.
const BOARD_API = "https://api.newfact.app";
const BLOG = "https://www.newfact.app";
const BOARD_TAB = "/#tab-%ED%9A%8C%EC%9B%90";   // #tab-회원 (신고 · 가린 글은 회원 탭 안)
const BOARD_ID = /^[a-z0-9]{8,24}(-[a-z0-9]{8,9})?$/;   // 댓글 번호 또는 전망 번호(회원 번호-받은 시각)
const BOARD_DAY = /^(market-kr|market-us|kr-report)-(\d{4})-(\d{2})-(\d{2})$/;   // = board.js DAY_RE

async function boardCall(env, method, path, body) {
  if (!env.BOARD_ADMIN_KEY) throw new Error("운영 키(BOARD_ADMIN_KEY)가 이 Worker 에 없습니다.");
  const init = { method, headers: { Authorization: `Bearer ${env.BOARD_ADMIN_KEY}`, "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined };
  // 같은 계정 Worker 끼리는 서비스 연결(BOARD)로 — 없으면 주소로
  const r = env.BOARD ? await env.BOARD.fetch(BOARD_API + path, init) : await fetch(BOARD_API + path, init);
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.message || `댓글 서버 ${r.status}`);
  return j;
}

const boardStamp = (ms) => {
  const d = new Date(Number(ms) + 9 * 3600e3);
  return `${d.getUTCMonth() + 1}.${d.getUTCDate()} ${String(d.getUTCHours()).padStart(2, "0")}:${String(d.getUTCMinutes()).padStart(2, "0")}`;
};
function boardPlace(x) {   // 글이 달린 곳 이름 — 쓴 곳 꼬리표 → 날짜 열쇠 → 종목 → 열쇠 그대로 (댓글 봇 place_title 과 같게)
  if (x.where_label) return x.where_label;
  const m = BOARD_DAY.exec(x.key || "");
  if (m) return `${m[3]}.${m[4]} ${m[1] === "kr-report" ? "한국 증시 리포트" : "증시 시황"}`;
  if (/^stock-/.test(x.key || "")) return x.key.slice(6).toUpperCase();
  return x.key || "";
}
// 글 속 스티커 코드 [:키:] → 그림(글자는 그대로 이스케이프). max = 글자 수 자르기 — 스티커는 글자로 세지 않아 코드가 중간에 잘리지 않는다
function richText(text, max = Infinity) {
  let left = max;
  return String(text || "").split(/(\[:[a-z]+_[a-z]+:\])/).map((s, i) => {
    if (i % 2) return left > 0 ? `<img src="https://img.newfact.app/board/stickers/c_${s.slice(2, -2)}.webp" alt="스티커" width="40" height="40" style="display:inline-block;width:40px;height:40px;margin:0 6px 0 0;vertical-align:middle;">` : "";
    const cut = s.slice(0, Math.max(0, left));
    left -= s.length;
    return esc(cut);
  }).join("");
}
function boardForm(act, fields, label, style, ask) {
  const hid = Object.entries({ act, ...fields }).map(([k, v]) => `<input type="hidden" name="${k}" value="${esc(v)}">`).join("");
  const conf = ask ? ` onsubmit="return confirm('${esc(ask)}')"` : "";
  return `<form method="post" action="/board" style="display:inline;margin:0;"${conf}>${hid}<button type="submit" style="${style}">${esc(label)}</button></form>`;
}
function boardCard(t, x, note, buttons) {
  const thread = x.kind === "reply" && x.parent ? x.parent : x.item || x.id;
  const link = `${BLOG}/p/comment.html?k=${encodeURIComponent(x.key || "")}&c=${encodeURIComponent(thread)}`;
  const where = x.kind === "forecast" ? esc(boardPlace(x)) : `<a href="${esc(link)}" target="_blank" rel="noopener" style="color:#6B7280;">${esc(boardPlace(x))} 댓글 보기</a>`;
  const title = x.kind !== "reply" && x.title ? `<div style="${t.title}">${esc(x.title)}</div>` : "";
  const kind = x.kind === "reply" ? `<span style="color:#6B7280;">답글${x.post_title ? ` (「${esc(String(x.post_title).slice(0, 30))}」)` : ""} · </span>` : "";
  return t.open + `<div style="${t.small}"><b style="color:#111;">${esc(x.nick || "회원")}</b> · ${boardStamp(x.created)} · ${where}</div>`
    + title + `<div style="${t.body}">${kind}${richText(x.text)}</div>`
    + `<div style="${t.small}margin:8px 0 12px;">${note}</div><div style="${t.row}">${buttons}</div>` + t.close;
}
function personNote(x) {
  const now = Date.now(), bits = [];
  if (x.banned) bits.push("쓴 사람 영구 정지 중");
  else if (Number(x.ban_until) > now) bits.push(`쓴 사람 ${boardStamp(x.ban_until).split(" ")[0]}까지 정지 중`);
  if (x.warns) bits.push(`경고 ${x.warns}회`);
  return bits.length ? " · " + bits.join(" · ") : "";
}

async function fillBoard(dash, env) {
  const m = dash.match(/<!--BOARD_TPL ([\s\S]*?) BOARD_TPL-->/);
  if (!m) return dash;
  let t;
  try { t = JSON.parse(m[1]); } catch { return dash; }
  const pill = (k, s) => t[k].replace("__T__", () => esc(s));
  const put = (html, pairs) => pairs.reduce((h, [k, v]) => h.split(k).join(v), html);
  let hidden, reports;
  try {
    [hidden, reports] = await Promise.all([boardCall(env, "GET", "/v1/admin/hidden"), boardCall(env, "GET", "/v1/admin/reports")]);
  } catch (e) {
    const msg = `<p style="${t.small}">댓글 서버를 읽지 못했습니다 — ${esc(e.message)}</p>`;
    return put(dash.replace(m[0], () => ""), [["<!--BOARD_HIDDEN-->", msg], ["<!--BOARD_REPORTS-->", ""], ["__BH_N__", "?"], ["__BR_N__", "?"],
      ["__BOARD_V__", pill("warn", "읽지 못함")], ["__BOARD_S__", "댓글 서버 · 운영 키 확인"]]);
  }
  const H = hidden.items || [];
  // 확인할 신고 = 신고 줄마다 → 글마다 묶음(셈에 안 넣은 까닭별 사람 수)
  const by = new Map();
  for (const r of reports.items || []) {
    const g = by.get(r.item) || { ...r, why: {} };
    const w = t.verdict[r.verdict] || r.verdict || "기타";
    g.why[w] = (g.why[w] || 0) + 1;
    by.set(r.item, g);
  }
  const R = [...by.values()];
  const banSel = (x) => {
    const opts = t.ban.map(([v, s]) => `<option value="${v}">${esc(s)}</option>`).join("");
    return `<form method="post" action="/board" style="display:inline;margin:0;"><input type="hidden" name="act" value="ban"><input type="hidden" name="uid" value="${esc(x.uid)}">`
      + `<select name="level" aria-label="쓴 사람 제재" style="${t.sel}" onchange="if(this.value&amp;&amp;confirm('이 글을 쓴 회원에게 '+this.options[this.selectedIndex].text+' — 할까요?'))this.form.submit();else this.value='';">${opts}</select></form>`;
  };
  const hiddenHtml = H.length ? H.map((x) => boardCard(t, x, `신고 ${x.reports}명 · ${x.reports >= 3 ? "저절로 가림" : "운영자가 가림"}${personNote(x)}`,
    boardForm("restore", { item: x.id }, "되살리기", t.dark) + (x.kind === "forecast" ? "" : boardForm("remove", { item: x.id }, "지우기", t.del || t.line, "이 글을 지울까요? `삭제된 글입니다` 로 바뀝니다.")) + banSel(x) + t.tip)).join("")
    : `<p style="${t.small}">가려진 글이 없습니다.</p>`;
  const reportHtml = R.length ? R.map((x) => boardCard(t, x, `셈에 넣지 않은 신고 — ${Object.entries(x.why).map(([w, n]) => `${esc(w)} ${n}명`).join(" · ")}`,
    boardForm("hide", { item: x.item }, "가리기", t.dark) + boardForm("dismiss", { item: x.item }, "문제없음", t.line))).join("")
    : `<p style="${t.small}">확인할 신고가 없습니다.</p>`;
  const v = H.length ? pill("warn", `가려진 글 ${H.length}개`) : R.length ? pill("warn", `확인할 신고 ${R.length}개`) : pill("ok", "없음");
  const s = H.length || R.length ? `가려진 글 ${H.length}개 · 확인할 신고 ${R.length}개` : "가려진 글 · 확인할 신고 없음";
  return put(dash.replace(m[0], () => ""), [["<!--BOARD_HIDDEN-->", hiddenHtml], ["<!--BOARD_REPORTS-->", reportHtml],
    ["__BH_N__", String(H.length)], ["__BR_N__", String(R.length)], ["__BOARD_V__", v], ["__BOARD_S__", s]]);
}

// ---------------------------------------------------------------- 회원 (찾기 · 조치가 필요한 회원 · 회원 한 명 — 2026-11-30)
// 화면 = build_ops.py 가 넣은 `회원` 탭 틀의 __MEM_FIND__ · __MEM_STATS__ · __MN_N__ · <!--MEMBERS_NEED--> · <!--MEMBERS_ONE--> · <!--MEMBERS_ALL--> · 요약 줄 __MEM_V__ · __MEM_S__ 를
//   페이지를 보낼 때마다 댓글 서버(/v1/admin/users · user · members)에서 읽어 채운다. 카드 모양 = <!--MEMBERS_TPL {json} MEMBERS_TPL-->
//   (원본 = experiments/ops-dashboard/mock_ops_members.py). 찾기 = GET /?member=별명#tab-회원 · 회원 보기 = /?u=uid#tab-회원 · 가입한 기간 · 쪽 = /?mr=7&mp=2#tab-회원.
//   회원 한 명을 열면 그 화면에는 찾기 · `회원 목록으로` · 그 회원만 — 틀의 <!--MEM_LIST--> ~ <!--/MEM_LIST--> 를 뺀다.
//   제재 = 댓글 탭과 같은 POST /board(act=ban) — back=member 면 그 회원 화면으로 돌아온다.
const MEMBER_TAB = "#tab-%ED%9A%8C%EC%9B%90";   // #tab-회원
const mday = (ms) => { const d = new Date(Number(ms) + 9 * 3600e3); return `${d.getUTCMonth() + 1}.${d.getUTCDate()}`; };
const yday = (ms) => `${new Date(Number(ms) + 9 * 3600e3).getUTCFullYear()}.${mday(ms)}`;

function memberState(x, now) {
  if (x.banned) return "영구 정지";
  if (Number(x.ban_until) > now) return `${mday(x.ban_until)}까지 정지`;
  if (Number(x.warns) >= 2) return `경고 ${x.warns}회`;
  if (Number(x.false_n) >= 2) return `허위 신고 ${x.false_n}회`;
  return "";
}

// ── 구글 이메일(2027-01-01) — 댓글 서버에는 없다. 회원 한 명을 열 때만 Firebase(로그인 정보가 있는 곳)에서 읽어 그 화면에 보여 주고 어디에도 저장하지 않는다.
// 비밀값 FIREBASE_SA = Firebase 서비스 계정 키(JSON 전문). 공개 값 MEMBER_EMAIL_FROM = 개인정보처리방침에 이메일 이용 목적을 더한 시행일(YYYY-MM-DD, 한국 날짜) — 그 전에는 읽지 않는다.
const MAIL_RE = /^[^\s@]{1,64}@[^\s@]{1,190}$/;
function mailState(env, now) {
  const from = String(env.MEMBER_EMAIL_FROM || "").trim();
  if (!/^\d{4}-\d{2}-\d{2}$/.test(from)) return { on: false, why: "" };
  const t0 = Date.parse(from + "T00:00:00+09:00");
  if (now < t0) return { on: false, why: `구글 이메일은 ${yday(t0)}부터 보입니다(개인정보처리방침 시행일).` };
  if (!env.FIREBASE_SA) return { on: false, why: "구글 이메일을 읽을 Firebase 키가 아직 없습니다." };
  return { on: true, why: "" };
}
const b64u = (x) => btoa(typeof x === "string" ? x : String.fromCharCode(...new Uint8Array(x))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
let fbToken = { v: "", until: 0 };   // 접근 토큰은 이 Worker 메모리에만(1시간짜리 · 50분 쓰고 새로)
async function firebaseToken(env) {
  const now = Date.now();
  if (fbToken.v && now < fbToken.until) return fbToken.v;
  const sa = JSON.parse(env.FIREBASE_SA);
  const iat = Math.floor(now / 1000);
  const head = b64u(JSON.stringify({ alg: "RS256", typ: "JWT" }));
  const claim = b64u(JSON.stringify({ iss: sa.client_email, scope: "https://www.googleapis.com/auth/identitytoolkit https://www.googleapis.com/auth/cloud-platform",
    aud: "https://oauth2.googleapis.com/token", iat, exp: iat + 3600 }));
  const der = Uint8Array.from(atob(String(sa.private_key).replace(/-----[A-Z ]+-----/g, "").replace(/\s+/g, "")), (c) => c.charCodeAt(0));
  const key = await crypto.subtle.importKey("pkcs8", der, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("RSASSA-PKCS1-v1_5", key, new TextEncoder().encode(`${head}.${claim}`));
  const r = await fetch("https://oauth2.googleapis.com/token", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: `grant_type=${encodeURIComponent("urn:ietf:params:oauth:grant-type:jwt-bearer")}&assertion=${head}.${claim}.${b64u(sig)}` });
  const d = await r.json().catch(() => ({}));
  if (!r.ok || !d.access_token) throw new Error(`Firebase 키 확인 실패(${r.status})`);
  fbToken = { v: d.access_token, until: now + 50 * 60e3 };
  return fbToken.v;
}
// 한 명 찾기 — by = { localId: [uid] } 또는 { email: [주소] }. 없으면 null
async function firebaseUser(env, by) {
  const project = String(env.FIREBASE_PROJECT_ID || "").trim();
  const r = await fetch(`https://identitytoolkit.googleapis.com/v1/projects/${encodeURIComponent(project)}/accounts:lookup`, {
    method: "POST", headers: { Authorization: `Bearer ${await firebaseToken(env)}`, "Content-Type": "application/json" }, body: JSON.stringify(by) });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(`Firebase 응답 ${r.status}`);
  const u = (d.users || [])[0];
  return u ? { uid: String(u.localId || ""), email: String(u.email || "") } : null;
}

// 하루 가입 수 막대 — 틀(mock_ops_members.join_chart_tpl)의 값 자리를 채운다. 셈은 그 파일 join_chart 와 같게
function joinChart(t, days) {
  const mx = Math.max(0, ...days.map((x) => Number(x.n) || 0));
  let step = 1, k = 0;
  while (step * 4 * 0.89 < mx) { k++; step = [1, 2, 5][k % 3] * 10 ** Math.floor(k / 3); }
  const top = step * 4, base = Number(t.base), full = Number(t.full);
  let h = t.chart;
  days.forEach((x, i) => {
    const n = Number(x.n) || 0, bh = Math.round(n / top * full * 10) / 10;
    [[`__BT${i}__`, (base - bh).toFixed(1)], [`__BH${i}__`, bh.toFixed(1)], [`__LT${i}__`, (base - bh - 19).toFixed(1)], [`__LV${i}__`, String(n)], [`__LX${i}__`, mday(x.day - 9 * 3600e3)]]
      .forEach(([a, v]) => { h = h.split(a).join(v); });
  });
  for (let i = 0; i < 5; i++) h = h.split(`__TK${i}__`).join(String(step * i));
  return h;
}

async function fillMembers(dash, env, url) {
  const m = dash.match(/<!--MEMBERS_TPL ([\s\S]*?) MEMBERS_TPL-->/);
  if (!m) return dash;
  let t;
  try { t = JSON.parse(m[1]); } catch { return dash; }
  const pill = (k, s) => t[k].replace("__T__", () => esc(s));
  const put = (html, pairs) => pairs.reduce((h, [k, v]) => h.split(k).join(v), html);
  const small = (s) => `<p style="${t.small}">${s}</p>`;
  const now = Date.now();
  const mail = mailState(env, now);
  const q = String(url.searchParams.get("member") || "").trim().slice(0, 254);
  const u = String(url.searchParams.get("u") || "").trim().slice(0, 128);
  const today = new Date(now + 9 * 3600e3).toISOString().slice(0, 10);
  // 가입한 기간 ?mr= today(기본) · 7 · 30 · custom(직접 입력 ?mf= ~ ?mt=, 길이 제한 없음 · 목록은 50명씩) → 댓글 서버에 from ~ to(한국 날짜)
  const kd = (ms) => new Date(ms + 9 * 3600e3).toISOString().slice(0, 10);
  const DRE = /^\d{4}-\d{2}-\d{2}$/, ms0 = (d) => Date.parse(d + "T00:00:00+09:00");
  const md2 = (d) => `${d.slice(0, 4) === today.slice(0, 4) ? "" : d.slice(0, 4) + "."}${+d.slice(5, 7)}.${d.slice(8, 10)}`;
  const mrRaw = String(url.searchParams.get("mr") || "");
  let mr = ["7", "30", "custom"].includes(mrRaw) ? mrRaw : "today", from = today, to = today, cut = "";
  if (mr === "7" || mr === "30") from = kd(now - (Number(mr) - 1) * 86400e3);
  else if (mr === "custom") {
    let a = String(url.searchParams.get("mf") || ""), b = String(url.searchParams.get("mt") || "");
    if (!DRE.test(a) || !DRE.test(b) || !Number.isFinite(ms0(a)) || !Number.isFinite(ms0(b))) mr = "today";
    else {
      if (a > b) [a, b] = [b, a];
      from = a; to = b;
    }
  }
  const range = `${md2(from)} ~ ${md2(to)}`, span = mr === "today" ? "오늘" : mr === "custom" ? `${range} 에` : `최근 ${mr}일에`;
  const mp = Math.max(1, Math.floor(Number(url.searchParams.get("mp"))) || 1);
  const find = put(t.find, [["__Q__", esc(q)]]).split("별명으로 찾기").join(mail.on ? "별명 · 이메일로 찾기" : "별명으로 찾기").replace('maxlength="40"', 'maxlength="254"');
  const fail = (e) => put(dash.replace(m[0], () => ""), [["__MEM_FIND__", find], ["__MEM_STATS__", ""], ["__MN_N__", "?"],
    ["<!--MEMBERS_NEED-->", small(`댓글 서버를 읽지 못했습니다 — ${esc(e.message)}`)], ["<!--MEMBERS_ONE-->", ""], ["<!--MEMBERS_JOIN-->", ""], ["<!--MEMBERS_ACT-->", ""],
    ["__MEM_V__", pill("warn", "읽지 못함")], ["__MEM_S__", "댓글 서버 · 운영 키 확인"]]);

  // 찾기 = 별명, `@` 가 있으면 구글 이메일 → Firebase 에서 계정 번호를 찾아 그 회원으로
  let list, joined, one = null, oneErr = "", joinErr = "", byMail = "";
  try {
    let want = u ? `/v1/admin/user?uid=${encodeURIComponent(u)}` : "";
    if (!want && q) {
      if (MAIL_RE.test(q)) {
        if (!mail.on) oneErr = mail.why || "구글 이메일로 찾기는 아직 쓸 수 없습니다.";
        else {
          const f = await firebaseUser(env, { email: [q] }).catch((e) => { oneErr = String(e.message || e); return null; });
          if (f && f.uid) { want = `/v1/admin/user?uid=${encodeURIComponent(f.uid)}`; byMail = f.email; }
        }
      } else want = `/v1/admin/user?nick=${encodeURIComponent(q.slice(0, 40))}`;
    }
    [list, one, joined] = await Promise.all([
      boardCall(env, "GET", "/v1/admin/users"),
      want ? boardCall(env, "GET", want).catch((e) => { oneErr = String(e.message || e); return null; }) : null,
      boardCall(env, "GET", `/v1/admin/members?from=${from}&to=${to}&page=${mp}`).catch((e) => { joinErr = String(e.message || e); return null; }),
    ]);
  } catch (e) { return fail(e); }
  const solo = !!(one && one.user);   // 회원 한 명 화면 — 찾기 · 목록으로 · 그 회원만 보낸다(안내 · 숫자 · 캡슐 셋은 뺀다)

  const mrq = mr === "today" ? "" : mr === "custom" ? `&mr=custom&mf=${from}&mt=${to}` : `&mr=${mr}`;
  const keep = `${mrq}${mp > 1 ? `&mp=${mp}` : ""}`;
  const view = (uid) => `/?u=${encodeURIComponent(uid)}${keep}${MEMBER_TAB}`;
  const line = (x, i, right, sub) => {
    const st = memberState(x, now) || (x.warns ? `경고 ${x.warns}회` : "");
    const val = { LINE: i ? t.mline : "", HREF: esc(view(x.uid)), NICK: esc(x.nick || "탈퇴한 회원"), STATE: st ? pill("warn", st) : "", JOINED: esc(right), SUB: esc(sub) };
    return t.mrow.replace(/__(LINE|HREF|NICK|STATE|JOINED|SUB)__/g, (_, k) => val[k]);
  };
  const title = (s) => put(t.ltitle, [["__T__", esc(s)]]);
  const note = (s) => put(t.note, [["__T__", esc(s)]]);

  const N = list.need || [];
  const needHtml = N.length ? N.map((x) => {
    const why = [];
    if (x.hidden7) why.push(`가려진 글 ${x.hidden7}개(최근 7일)`);
    if (x.warns) why.push(`경고 ${x.warns}회`);
    if (x.false_n) why.push(`허위 신고 ${x.false_n}회`);
    const st = memberState(x, now) || (x.hidden7 ? `가려진 글 ${x.hidden7}개` : "");
    return t.open + `<div style="${t.row}justify-content:space-between;"><span><b style="font-size:16px;line-height:24px;color:#111;">${esc(x.nick || "탈퇴한 회원")}</b> ${st ? pill("warn", st) : ""}</span>`
      + `<a href="${esc(view(x.uid))}" style="${t.aux || t.line}text-decoration:none;">회원 보기</a></div>`
      + `<div style="${t.small}margin:6px 0 0;">${esc(why.join(" · "))}</div>` + t.close;
  }).join("") : small("조치가 필요한 회원이 없습니다.");

  let oneHtml = "", missHtml = "";   // missHtml = 찾지 못함 — 찾기 칸 바로 아래에 적는다
  if (one && one.user) {
    const x = one.user, st = memberState(x, now);
    const joinedAt = x.joined ? mday(x.joined) : "—", days = x.joined ? Math.max(0, Math.floor((now - x.joined) / 86400e3) + 1) : 0;
    const rows = [
      ["상태", st ? pill("warn", st) : pill("ok", "정상"), x.left ? "탈퇴함" : st && !/^경고/.test(st) && x.warns ? `경고 ${x.warns}회` : /정지/.test(st) ? "" : "정지 없음"],
      ["가입", joinedAt, days ? `${days}일째` : x.joined ? "" : "기록 없음(옛 회원)"],
      ["쓴 글 · 답글", `글 ${one.posts} · 답글 ${one.replies}`, `오늘 ${x.today}개`],
      ["가려진 글", `${one.hidden}개`, ""],
      ["받은 신고", `${one.reports_got}건`, `셈에 넣은 신고 ${one.reports_counted}건`],
      ["한 신고", `${one.reports_made}건`, `허위 신고 ${x.false_n}회`],
      ["별명 바꾼 날", x.nick_at ? mday(x.nick_at) : "—", x.nick_at ? `다음 변경 가능 ${mday(x.nick_at + 30 * 86400e3)}` : ""],
    ];
    const noSub = (h, k) => h.replace(new RegExp(`<span style="display:inline-block;width:1px;[^"]*"></span>__S${k}__`), "");   // 보조 글이 없으면 세로줄도 뺀다
    const card = rows.reduce((h, [n, v, s], k) => put(s ? h : noSub(h, k), [[`__N${k}__`, esc(n)], [`__V${k}__`, v], [`__S${k}__`, esc(s)]]), t.rows);
    // 구글 이메일 — 이 회원을 연 지금만 읽는다(캐릭터 · 탈퇴한 회원은 로그인 계정이 없거나 지워짐)
    let mailHtml = "";
    if (!x.char) {
      if (!mail.on) mailHtml = mail.why ? esc(mail.why) : "";
      else {
        const addr = byMail || await firebaseUser(env, { localId: [x.uid] }).then((f) => (f && f.email) || "", (e) => `!${e.message || e}`);
        mailHtml = addr.startsWith("!") ? `구글 이메일을 읽지 못했습니다 — ${esc(addr.slice(1))}` : addr ? `구글 이메일 <b style="color:#111;font-weight:700;">${esc(addr)}</b>` : "구글 이메일 기록 없음";
      }
    }
    const opts = t.ban.map(([v, s]) => `<option value="${v}">${esc(v ? s : "제재 고르기 —")}</option>`).join("");
    const ban = x.char ? small("Newfact 캐릭터 — 제재 대상이 아닙니다.")
      : `<form method="post" action="/board" style="${t.row}margin:4px 0 12px;"><input type="hidden" name="act" value="ban"><input type="hidden" name="back" value="member">`
        + `<input type="hidden" name="uid" value="${esc(x.uid)}"><input type="hidden" name="keep" value="${esc(keep)}"><select name="level" aria-label="제재" style="${t.sel}">${opts}</select>`
        + `<button type="submit" style="${t.dark}" onclick="var s=this.form.level;if(!s.value)return false;return confirm('이 회원에게 '+s.options[s.selectedIndex].text+' — 할까요?');">적용</button>${t.tip}</form>`;
    const posts = (one.items || []).map((p) => {
      const thread = p.kind === "reply" && p.parent ? p.parent : p.id;
      const link = `${BLOG}/p/comment.html?k=${encodeURIComponent(p.key || "")}&c=${encodeURIComponent(thread)}`;
      const mark = p.deleted ? " " + pill("warn", "지운 글") : p.hidden ? " " + pill("warn", "가려짐") : "";
      const text = p.deleted ? "(지운 글)" : (p.kind === "reply" ? "답글 · " : "") + (p.title ? `${p.title} — ` : "") + (p.text || "");
      return `<div style="padding:10px 0;border-top:1px solid #E2E8F0;"><div style="${t.small}">${boardStamp(p.created)} · <a href="${esc(link)}" target="_blank" rel="noopener" style="color:#6B7280;">${esc(boardPlace(p))} 댓글 보기</a>${mark}</div>`
        + `<div style="font-size:15px;line-height:22px;color:#374151;margin:2px 0 0;">${richText(text, 140)}</div></div>`;
    }).join("") || small("쓴 글이 없습니다.");
    oneHtml = (t.back ? put(t.back, [["__BACK__", esc(`/?sub=${encodeURIComponent("회원")}${keep}${MEMBER_TAB}`)]]) : "") + '<div id="member-one"></div>' + t.head.split("__NICK__").join(esc(x.nick || "탈퇴한 회원")) + (mailHtml && t.mail ? put(t.mail, [["__MAIL__", mailHtml]]) : "")
      + card + ban + t.fold.split("__POSTS__").join(`<div style="padding:0 2px;">${posts}</div>`);
  } else if (q || u) {
    const what = q ? `‘${q}’ 회원을 찾지 못했습니다` : "그 회원을 찾지 못했습니다";
    missHtml = `<p style="${t.small}margin:8px 0 12px;">${esc(what)}${oneErr && !/없습니다$/.test(oneErr) ? ` — ${esc(oneErr)}` : ""}${/[.]$/.test(oneErr) ? "" : "."}</p>`;
  }

  // 숫자 셋
  const D = list.days || [], prev7 = D.slice(-8, -1), avg = prev7.length ? Math.round(prev7.reduce((a, x) => a + (Number(x.n) || 0), 0) / prev7.length) : 0;
  const w7 = Number(list.writers_7d) || 0, per = list.total ? Math.round(w7 / list.total * 100) : 0;
  const at = list.total_at ? `${boardStamp(list.total_at)}에 센 값` : "";   // 전체 회원 = 댓글 서버가 하루 한 번(한국 0시 10분) 세어 둔 값
  const nums = t.nums ? [["전체 회원", `${Number(list.total).toLocaleString("en-US")}명`, at],
    ["오늘 가입", `${list.joined_today}명`, prev7.length ? `지난 7일 하루 평균 ${avg}명` : ""],
    ["최근 7일 글 쓴 회원", `${w7.toLocaleString("en-US")}명`, list.total ? `전체 회원 100명 중 ${per}명` : ""],
  ].reduce((h, [n, v, s2], k) => put(h, [[`__N${k}__`, esc(n)], [`__V${k}__`, esc(v)], [`__S${k}__`, esc(s2)]]), t.nums) : "";

  // 새 가입 — 날짜별 가입 수 + 가입한 기간으로 보기(오늘 · 7일 · 30일 · 달, 그 기간 회원만 50명씩)
  let joinList = small(`가입한 회원을 읽지 못했습니다${joinErr ? ` — ${esc(joinErr)}` : ""}.`);
  if (joined) {
    const M = joined.members || [], size = joined.size || 50, start = (mp - 1) * size;
    const stamp = (ms) => (mr === "today" ? boardStamp(ms).split(" ")[1] : boardStamp(ms));
    const go = (p2, s2) => `<a href="/?mp=${p2}${mrq}${MEMBER_TAB}" style="${t.aux || t.line}text-decoration:none;">${s2}</a>`;
    const nav = (mp > 1 ? go(mp - 1, `이전 ${size}명`) : "") + (joined.more ? go(mp + 1, `다음 ${size}명`) : "");
    joinList = (M.length ? t.open + M.map((x, i) => line(x, i, stamp(x.joined), `글 ${x.posts} · 답글 ${x.replies}`)).join("") + t.close
        + note(`${span} 가입한 회원 ${joined.total}명${joined.total > M.length ? ` 가운데 ${start + 1} ~ ${start + M.length}번째` : ""}. 줄을 누르면 그 회원 정보를 엽니다.${cut}`)
      : small(mp > 1 ? "이 쪽에는 회원이 없습니다." : `${esc(span)} 가입한 회원이 없습니다.`))
      + (nav ? `<div style="${t.row}margin:12px 0 0;">${nav}</div>` : "");
  }
  const period = put(t.period || "", [...["today", "7", "30", "custom"].map((k) => [`__SEL_${k}__`, String(mr === k)]),
    ["__CHID__", mr === "custom" ? "" : " hidden"], ["__RSHOW__", mr === "custom" ? "none" : "inline-flex"], ["__RANGE__", esc(range)], ["__MF__", from], ["__MT__", to]]);
  const joinHtml = (D.length === 14 && t.chart ? joinChart(t, D) : "") + title("가입한 기간으로 보기") + period + joinList;

  // 활동 — 최근 7일
  const W = list.top_writers || [], R = list.top_reported || [];
  const actHtml = title("최근 7일 글을 많이 쓴 회원")
    + (W.length ? t.open + W.map((x, i) => line(x, i, `글 ${x.posts} · 답글 ${x.replies}`, x.hidden ? `가려진 글 ${x.hidden}개` : "가려진 글 없음")).join("") + t.close : small("최근 7일에 글을 쓴 회원이 없습니다."))
    + title("최근 7일 신고를 많이 받은 회원")
    + (R.length ? t.open + R.map((x, i) => line(x, i, `신고 ${x.reports}건`, `셈에 넣은 신고 ${x.counted || 0}건`)).join("") + t.close : small("최근 7일에 신고를 받은 회원이 없습니다."))
    + note("회원마다 최근 7일 값입니다. 10명까지 보여 줍니다.");

  const v = N.length ? pill("warn", `조치가 필요한 회원 ${N.length}명`) : pill("ok", "없음");
  const page = solo ? dash.replace(/<!--MEM_LIST-->[\s\S]*?<!--\/MEM_LIST-->/g, "") : dash;
  return put(page.replace(m[0], () => ""), [["__MEM_FIND__", find + missHtml], ["__MEM_STATS__", solo ? "" : nums], ["__MN_N__", String(N.length)],
    ["<!--MEMBERS_NEED-->", needHtml], ["<!--MEMBERS_ONE-->", oneHtml], ["<!--MEMBERS_JOIN-->", joinHtml], ["<!--MEMBERS_ACT-->", actHtml], ["<!--MEMBERS_ALL-->", ""],
    ["__MEM_V__", v], ["__MEM_S__", `전체 ${list.total}명 · 오늘 가입 ${list.joined_today}명`]]);
}

function sameSiteForm(req, url) {
  // 이 화면은 Referrer-Policy: no-referrer 라 브라우저가 Origin 을 `null` 로 보낸다 → Sec-Fetch-Site(항상 옴)로 본다 (메모와 같게)
  const site = req.headers.get("Sec-Fetch-Site");
  const origin = req.headers.get("Origin");
  return site ? site === "same-origin" : !origin || origin === "null" || origin === url.origin;
}

async function boardPost(req, url, env) {
  if (!sameSiteForm(req, url)) return deny("다른 곳에서 온 요청입니다.", 403);
  const f = await req.formData();
  const act = String(f.get("act") || "");
  const item = String(f.get("item") || "");
  const fail = (msg) => new Response(simplePage("댓글 처리 못 함", `${msg} 운영 현황으로 돌아가 다시 해 주세요.`, false), { status: 400, headers: HEADERS });
  try {
    if (["restore", "hide", "remove", "dismiss"].includes(act)) {
      if (!BOARD_ID.test(item)) return fail("글 번호가 틀렸습니다.");
      await boardCall(env, "POST", `/v1/admin/${act}`, { item });
    } else if (act === "ban") {
      const uid = String(f.get("uid") || "");
      const lv = { warn: ["warn"], d7: ["days", 7], d30: ["days", 30], perm: ["perm"], off: ["off"] }[String(f.get("level") || "")];
      if (!uid || uid.length > 128 || !lv) return fail("제재 단계 · 회원이 틀렸습니다.");
      await boardCall(env, "POST", "/v1/admin/ban", { uid, level: lv[0], days: lv[1] });
      const keep = String(f.get("keep") || "");   // 보던 기간 · 쪽(회원 목록으로 돌아갈 자리) — 우리가 만든 꼴일 때만 잇는다
      const kq = /^(&mr=(7|30|custom&mf=\d{4}-\d{2}-\d{2}&mt=\d{4}-\d{2}-\d{2}))?(&mp=\d{1,4})?$/.test(keep) ? keep : "";
      if (String(f.get("back") || "") === "member") return redirect(`/?u=${encodeURIComponent(uid)}${kq}${MEMBER_TAB}`);   // 회원 탭에서 건 제재 = 그 회원 화면으로
    } else return fail("모르는 버튼입니다.");
  } catch (e) {
    return fail(String(e.message || e));
  }
  return redirect(BOARD_TAB);
}

const HEADERS = {
  "Content-Type": "text/html; charset=utf-8",
  "Cache-Control": "no-store",
  "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
  "X-Frame-Options": "DENY",
  "Referrer-Policy": "no-referrer",
  "X-Robots-Tag": "noindex, nofollow",
};

const DASH_HEADERS = {
  ...HEADERS,
  "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com data:; img-src https: data:; connect-src 'none'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
};

export default {
  async fetch(req, env) {
    const { c, missing } = config(env);
    if (missing.length) return deny(`로그인 설정이 없습니다 (${missing.join(" · ")}).`);
    const url = new URL(req.url);
    if (req.method === "POST" && url.pathname === "/fb-login") return firebaseLogin(req, c);
    const memoWrite = req.method === "POST" && (url.pathname === "/memo" || url.pathname === "/memo/note");
    const boardWrite = req.method === "POST" && url.pathname === "/board";   // 댓글 탭 버튼 (2026-11-30)
    if (req.method !== "GET" && !memoWrite && !boardWrite) return deny("허용되지 않는 요청입니다.", 405);
    if (url.pathname === "/login") return startLogin(url, c);
    if (url.pathname === "/callback") return finishLogin(req, url, c);
    if (url.pathname === "/logout") return redirect("/signed-out", [setCookie(SESSION_COOKIE, "", 0)]);
    if (url.pathname === "/signed-out") return new Response(simplePage("로그아웃", "로그아웃했습니다.", true), { headers: HEADERS });
    const session = await readSession(req, c);
    if (!session) return new Response(simplePage("운영 현황", "관리자만 볼 수 있습니다. 블로그 오른쪽 메뉴의 운영 현황으로 들어오면 블로그 구글 로그인으로 열립니다.", true), { status: 401, headers: HEADERS });
    if (memoWrite) return memoPost(req, url, env, session);
    if (boardWrite) return boardPost(req, url, env);
    if (url.pathname === "/") {
      // 운영 대시보드 — 블로그 테마 CSS · JS 로 감싼 한 페이지라 인라인 스크립트를 허용한다(외부 연결 · 다른 곳 전송은 막음)
      const dash = env.OPS_KV ? await env.OPS_KV.get("dash:html") : null;
      if (dash) return new Response(await fillMembers(await fillBoard(await fillMemos(dash, env), env), env, url), { headers: DASH_HEADERS });
      return redirect("/runs");
    }
    if (url.pathname === "/ontime") {
      // 발행 시간 — 독자에게 알린 시각에 글이 나갔나 · 어긴 횟수 누적. build_ops.py 가 한 시간마다 KV dash:ontime 에 올린다
      const page = env.OPS_KV ? await env.OPS_KV.get("dash:ontime") : null;
      if (page) return new Response(page, { headers: DASH_HEADERS });
      return new Response(simplePage("발행 시간", "아직 만들어진 페이지가 없습니다. 운영 대시보드 실행(매시 50분)을 기다리세요.", false), { headers: HEADERS });
    }
    if (url.pathname !== "/runs") return new Response(simplePage("없는 페이지", "주소를 확인하세요.", false), { status: 404, headers: HEADERS });

    const today = kstToday();
    const q = url.searchParams.get("date");
    const day = /^\d{4}-\d{2}-\d{2}$/.test(q || "") && q <= today ? q : today;

    const [{ per, failed }, parts] = await Promise.all([loadRuns(env, day), loadParts(env, day)]);
    const verdicts = [];
    const sections = REPORTS.map((rep, i) => {
      const runs = Array.isArray(per[i]) ? per[i] : [];
      const ids = new Set(runs.map((r) => String(r.id)));
      const mine = parts.filter((p) => ids.has(String(p.run_id)) || (p.workflow === rep.wf && !p.run_id));
      // 목록 밖 실행(전날 밤 시작 등)의 기록은 워크플로 이름으로 붙인다
      for (const p of parts) if (p.workflow === rep.wf && !ids.has(String(p.run_id)) && !mine.includes(p)) mine.push(p);
      verdicts.push(verdict(rep, runs, mine, day, day === today));
      return renderReport(rep, runs, mine, day, day === today, per[i] && per[i].error);
    });

    const reportFiles = new Set(REPORTS.map((r) => r.file));
    const others = failed.filter((r) => !reportFiles.has(String(r.path || "").split("/").pop()));
    const otherSec = `<section class="rep"><h2>그 밖의 작업<span class="h2-sum">${INFO_ICON}${T("뉴스 · 시세 · 댓글 등의 실패")}</span>${pill(others.length ? `실패 ${others.length}` : "정상", others.length ? "bad" : "ok")}</h2>
${others.length ? `<div class="card multi">${others.map((r) => `<div class="row" style="cursor:default"><span class="row-l name">${T(r.name)}</span><span class="row-r">${toKst(r.created_at)}${link(runLink(r.id), "GitHub 실행 기록 열기")}</span></div>`).join('<div style="border-top:1px solid #E2E8F0"></div>')}</div>` : ""}</section>`;

    return new Response(page(day, capsules(verdicts) + sections.join("") + otherSec, session.login), { headers: HEADERS });
  },
};
