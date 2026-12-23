"""전장 일지 운영 — 시황 글이 나간 뒤 그날 재료로 일지 한 편(기획 2-8절, 12-06 확정).

    python experiments/war-map/diary_daily.py --date 2026-12-04 --slot pm --state DIR      # 한 편(시황 수집기 글 → 일지)
    python experiments/war-map/diary_daily.py --backtest 2026-11-30-pm,2026-12-01-am,... --state DIR   # 지난 편을 발행 순서대로
    python experiments/war-map/diary_daily.py --date ... --slot ... --src-text FILE --dry  # 재료 · 코드 값 · 카드 후보만(호출 없음)

짜임 = 8차 시험 그대로(diary_test ~ diary_test8 의 덧씌우기를 불러 씀 — 지시문 · 검사 · 다시 쓰기 · 제목 고르기 · 한마디는 사실 검사 밖).
이 모듈이 새로 하는 것 넷:
  ① 재료 = 수집기 글 columns/{날짜}-{am|pm}(Firestore 1건) + 묶음 briefing → 발행 화면과 같은 렌더러(story_render)로 그려 글자만 → 시험 재료 꼴
  ② 코드 값 = 지수 일봉(야후 ^GSPC · ^KS11) → pick_scene.pick_b 장면 · 주인공 · 세기 말 · 연속 · 고지(재료에 나온 `N선`) · 그림 수
  ③ 카드 후보 = pick_cards.candidates(bases.json valid 바탕만, 이웃 묶음 빌리기 · 모자라면 그림 수 줄임)
  ④ 상태 = 같은 시장 앞 편 끝 물음 · 소재 · 제목 · 카드 사용 기록 · 고지 선 → --state 폴더(운영 = 비공개 alphascope-state 의 war-diary-state 가지)
글쓴이 = Gemini 3.1 Flash Lite → Nemotron(예비 맨 뒤). 쓰기 최대 3번 + 그래도 칸 검사에 걸린 칸이 있으면 그 칸만 한 번 더(fix_cuts, 12-09).
끝내 걸린 편: 첫 칸 · 편 전체 검사(물음 · 제목 · 일수 …)에 걸리면 내지 않음(held). 둘째 · 셋째 칸만 걸리면 그 칸을 빼고 냄(끝 물음은 남은 마지막 칸 끝으로).
그림(1단계) = 바탕 그림 그대로(Workers AI 0). 날씨 · 밤낮 고치기는 2단계(삽화 창).
"""
import argparse
import datetime as dt
import html as H
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "experiments"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "market-commentary"))
import diary_test as D1  # noqa: E402
import diary_test3 as D3  # noqa: E402
import diary_test4 as D4  # noqa: E402
import diary_test5 as D5  # noqa: E402
import diary_test6 as D6  # noqa: E402
import diary_test7 as D7  # noqa: E402
import diary_test8 as D8  # noqa: E402  (CI 길 · 한마디 다시 쓰기 · 작은 제목 · 문체 검사)
import diary_rules as DR  # noqa: E402  (낱말 규칙 · 지수 대조 — 예문 포함)
import pick_cards as PK  # noqa: E402
import pick_scene as PS  # noqa: E402
import ops_log  # noqa: E402,F401  — 운영 기록(KV): `값 다름` 으로 안 낸 편을 운영 현황 발행 탭에

KST = dt.timezone(dt.timedelta(hours=9))
WRITERS = ["gemini-lite31", "nvidia-nemotron"]
MAX_WRITES = 3
INDEX = {"us": "^GSPC", "kr": "^KS11"}
WEEK = "월화수목금토일"
LETTER = {"축제": "F", "기쁨": "J", "치열": "C", "절정": "X", "역전": "V", "되밀림": "B", "대치": "M"}
DOWN_GROUPS = {"치열", "절정", "되밀림"}
KEEP_TITLES = 5     # 앞 편 제목은 같은 시장 마지막 다섯 편만(겹침 검사)
DONE = ("ok", "cut", "held", "none")   # 다시 쓰지 않는 편(휴장 · 이른 글 · 묶음 없음 · AI 실패는 다음 부름에 다시 봄)
MISMATCH = "값 다름"   # 코드 등락과 시황 글 지수 등락이 다름 — 끝난 편으로 치지 않음(다음 부름에 일봉이 들어오면 씀)
BUSY = "AI 실패"   # 글쓴이 사슬 전부 실패(Gemini 과부하 503 · 형식 깨짐 · Nemotron 도 실패) — 끝난 편으로 치지 않고 다시 씀
MAX_TRIES = 12   # 한 편을 AI 실패로 다시 부르는 상한(실행 안 30분 간격 + 다음 시황 실행의 메우기 합) — 넘으면 none(안 냄)
EXIT_BUSY = 75   # 이번 실행의 편이 AI 실패로 남음 → 워크플로가 30분 뒤 다시 부름(시황의 Blogger 429 와 같은 코드)
ALERT_DAYS = 3      # 사흘 연속 못 내면 Slack 한 줄(2-8절)
DUE = {"am": (9, 0), "pm": (19, 10)}   # 제때 = 이 시각까지 냄(아침 = 시황 08:40 안전망 뒤 · 저녁 = 19:00 안전망 뒤). 넘기면 까닭을 Slack 으로
RECENT = 14   # 되풀이 검사 = 최근 이만큼 편의 판마다 걸린 기록(rounds)에서 센다


# ── ① 재료 ──────────────────────────────────────────────

def page_text(html):
    """발행 화면 HTML → 시험 재료(src/*.txt)와 같은 줄글. 로고 글자 배지(aria-hidden)는 뺀다 — 종목 이름 앞에 붙어 이름 찾기를 막음."""
    x = re.sub(r"(?is)<(script|style)\b.*?</\1>", "", html)
    x = re.sub(r'(?is)<span[^>]*aria-hidden="true"[^>]*>.*?</span>', "", x)
    x = re.sub(r"(?i)</?(div|p|h[1-6]|li|ul|ol|br|tr|table|section|summary|details|header|footer)\b[^>]*>", "\n", x)
    x = H.unescape(re.sub(r"<[^>]+>", "", x))
    return "\n".join(l.strip() for l in x.split("\n") if l.strip())


PM_FINAL = (19, 0)    # 저녁 편 2차가 늦어도 1차가 그대로 남는 시각(시황 Worker 19:00 안전망 — 2차 18:30, 시황 67절)
AM_SAFETY = (8, 40)   # 아침 편 1차가 그대로 나가는 시각(시황 Worker 안전망) — 그 전엔 1차로 쓰지 않음


def material_from_column(key, col_json=None, briefing_json=None, strict=False):
    """수집기 글 + 묶음 → (상태, 재료 글, 묶음). 상태 = ready 아니면 그 값(내지 않음).
    strict(정시 실행) = 시황이 실제로 낼 판만: 저녁 편은 16:30 KST 뒤 저장된 글, 아침 편 1차는 08:40 안전망 뒤에만 —
    시황 워크플로가 1차를 거르고 `성공`으로 끝나도 일지가 덜 된 글로 먼저 쓰지 않게(그 편은 `이른 글`로 남고 다음 부름에 씀)."""
    import publish_commentary as PC
    from story_render import render
    col = json.load(open(col_json, encoding="utf-8")) if col_json else PC.read_column(key)
    hand = False
    if not col_json and (not col or col.get("status") != "ready"):
        # 손으로 낸 편(수집기 글이 skip 이라 시황을 손으로 써서 냄, 12-18 저녁) — 발행기가 gh-pages 에 올린 그 글로 씀
        hc = PC._get_json(f"{PC.RAW}/{PC.HAND_COLUMNS_DIR}/{key}.json")
        if hc and hc.get("status") == "ready":
            col, hand = hc, True
            print(f"{key} 손으로 낸 시황 글로 씀 — {PC.HAND_COLUMNS_DIR}/{key}.json")
    if not col:
        return "없음", None, None
    col = PC.FN.clean_obj(col)
    status = col.get("status") or ("ready" if col_json else "")
    if status != "ready":
        return status or "없음", None, None
    ca = col.get("createdAt")   # 시황 글이 들어온 때(Firestore = UTC) — 늦게 낸 까닭 가르기
    if isinstance(ca, dt.datetime):
        COL_AT[key] = (ca if ca.tzinfo else ca.replace(tzinfo=dt.timezone.utc)).astimezone(KST).isoformat(timespec="seconds")
    if col.get("kind") == "week-review":   # 주간 돌아보기(토 pm 한국 · 일 am 미국) = 한 주 일지(12-11 사용자: 주간 시황과 같이 냄). 미리 보기는 일지 없음(12-09)
        WEEKLY.add(key)
        return "ready", weekly_material(col), None
    if col.get("kind") not in (None, "", "평일", "daily", "weekday"):
        return "주간 편", None, None
    if strict and not hand:   # 손으로 낸 글 = 이미 나간 마지막 판
        day, slot = key[:10], key[11:]
        now = dt.datetime.now(KST)
        if slot == "am" and str(col.get("round")) == "1" and now < dt.datetime.fromisoformat(day).replace(hour=AM_SAFETY[0], minute=AM_SAFETY[1], tzinfo=KST):
            return "이른 글(아침 1차)", None, None
        w = col.get("createdAt")
        if isinstance(w, dt.datetime) and w.tzinfo is None:
            w = w.replace(tzinfo=dt.timezone.utc)
        if slot == "pm" and str(col.get("round")) == "1" and now < dt.datetime.fromisoformat(day).replace(hour=PM_FINAL[0], minute=PM_FINAL[1], tzinfo=KST):
            return "이른 글(저녁 1차)", None, None   # 17:00 1차가 먼저 나가고 18:30 에 저녁 방송을 더한 2차로 고쳐 씀 — 일지는 2차(또는 19:00 안전망 뒤 1차)로
        if slot == "pm" and (not isinstance(w, dt.datetime) or w < dt.datetime.fromisoformat(day).replace(hour=PC.PM_MIN_WRITTEN[0], minute=PC.PM_MIN_WRITTEN[1], tzinfo=KST)):
            return "이른 글(저녁 마감 전)", None, None
    briefing = json.load(open(briefing_json, encoding="utf-8")) if briefing_json else PC._get_json(f"{PC.RAW}/briefing/{key}.json")
    if not briefing:   # 묶음이 없으면 시황이 안 나간 편(12-05 저녁: 시황 세 번 실패 · 묶음 없음) — 손 실행도 쓰지 않음
        return "시황 묶음 없음", None, None
    title, html, _ = render(col, briefing)
    return "ready", title + "\n" + page_text(html), briefing   # 첫 줄 = 글 제목(`12.04 증시 시황 : 머리 제목`) — 시험 재료와 같은 꼴, 재료의 머리 제목이 여기서 나옴


WEEKLY = set()   # 이번 실행에서 주간 돌아보기로 읽은 편
COL_AT = {}   # 편 → 시황 글 createdAt


def _plain(t):
    return re.sub(r"==|\*\*", "", str(t or "")).strip()


def weekly_material(col):
    """주간 돌아보기 글 → 평일 시험 재료와 같은 꼴(D3.material 이 읽는 칸 이름). 변수 = 한 주 분석 + 요일별 한 줄."""
    vars_ = [f"{_plain(x.get('heading'))} — {_plain(x.get('body'))}" for x in col.get("drivers") or [] if isinstance(x, dict) and x.get("heading")]
    for d, note in sorted((col.get("day_notes") or {}).items()):
        try:
            wd = WEEK[dt.date.fromisoformat(d).weekday()]
        except ValueError:
            continue
        vars_.append(f"{wd}요일 — {_plain(note)}")
    glance = " ".join(x for x in (_plain(col.get("overview")), _plain(col.get("takeaway"))) if x)
    lines = [f"주간 시황 : 한 주 돌아보기 — {_plain(col.get('title'))}", "한눈에 보기", glance, "장을 움직인 변수"]
    lines += [f"{i}. {v}" for i, v in enumerate(vars_, 1)]
    lines += ["업종과 주요 종목", "다음 주 관전 포인트", "함께 보는 페이지"]
    return "\n".join(lines)


# ── ② 코드 값 ───────────────────────────────────────────

def ohlc(mkt, period="2y"):
    """야후 지수 일봉(시가 · 고가 · 저가 · 종가)."""
    import pandas as pd
    import yfinance as yf
    df = yf.Ticker(INDEX[mkt]).history(period=period, interval="1d", auto_adjust=False)
    df = df.rename(columns=str.lower)[["open", "high", "low", "close"]].dropna()
    df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df = df[df.close > 0]
    df = with_records(df, mkt)
    return fill_gaps(df, mkt)


RECORDS_DIR = {"kr": os.environ.get("DIARY_BARS_KR", "")}   # 그날 일봉 기록 폴더(records/bars) — 워크플로가 kr-state 에서 받아 둠. 미국 기록엔 S&P 500 이 없음


def with_records(df, mkt):
    """그날 일봉 기록(한국 종목 실행이 네이버로 메우고 한국투자증권으로 대조한 뒤 처음 본 날 적은 값)을 먼저 쓴다 — 기록에 있는 날은 기록 값, 없는 오래된 날만 야후.
    12-16: 기록엔 12-15 코스피가 있었는데 야후가 나중에 그 줄을 빼 일지가 12-16 등락을 틀리게 셈. 기록 폴더가 없으면 야후 그대로."""
    import glob
    import pandas as pd
    d = RECORDS_DIR.get(mkt)
    if not d or not os.path.isdir(d):
        return df
    rows = {}
    for f in sorted(glob.glob(os.path.join(d, "*.jsonl"))):
        with open(f, encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("id") == INDEX[mkt] and r.get("close") and all(r.get(k) for k in ("open", "high", "low")):
                    rows[pd.Timestamp(r["date"])] = [float(r[k]) for k in ("open", "high", "low", "close")]
    if not rows:
        return df
    new = [t for t in rows if t not in df.index]
    rec = pd.DataFrame.from_dict(rows, orient="index", columns=["open", "high", "low", "close"])
    df = pd.concat([df[~df.index.isin(rec.index)], rec]).sort_index()
    print(f"[일봉] {mkt} 그날 일봉 기록 {len(rows)}일 씀" + (f" · 야후에 없던 날 {', '.join(f'{t:%m-%d}' for t in sorted(new))}" if new else ""), flush=True)
    return df


def _fallback_rows(mkt, start):
    """예비 출처 일봉 {날: [시, 고, 저, 종]} · 출처 이름. 한국 = 네이버, 미국 = price_source 사슬(FRED → Polygon → Twelve Data → Alpha Vantage)."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import price_source
    if mkt == "kr":
        rows = price_source.naver_bars(INDEX[mkt], start, dt.datetime.now(KST).date())
        return {d: [b["open"], b["high"], b["low"], b["close"]] for d, b in rows.items() if b["close"] > 0}, "네이버"
    why = []
    rows = price_source.daily_bars(INDEX[mkt], start=start.isoformat(), why=why)
    if not rows and why:
        print(f"[일봉] 미국 예비 사슬 못 받음: {' · '.join(why)}", flush=True)
    return {r["day"]: [r["open"], r["high"], r["low"], r["close"]] for r in rows if r.get("close")}, "예비 사슬"


def fill_gaps(df, mkt, days=60):
    """야후 지수 일봉에서 빠진 날을 예비 출처로 메움 — 맨 끝 날(그날 장)뿐 아니라 중간 날도.
    12-16: 야후 코스피에 12-15 가 통째로 없어 12-16 등락을 12-14 종가와 대조 → −1.78%(실제 ▲0.59%) · `값 다름` 으로 저녁 편이 안 나갔다.
    예비 출처가 준 날 중 야후에 없는 날만 끼움(예비 출처에 없는 날 = 휴장). 못 받으면 야후 그대로."""
    import pandas as pd
    start = dt.datetime.now(KST).date() - dt.timedelta(days=days)
    try:
        rows, src = _fallback_rows(mkt, start)
    except Exception as e:  # noqa: BLE001 — 예비 출처
        print(f"[일봉] {mkt} 예비 출처 실패: {e}", flush=True)
        return df
    add = {pd.Timestamp(d): v for d, v in rows.items() if pd.Timestamp(d) not in df.index and pd.Timestamp(d) > df.index[0]}
    if not add:
        return df
    print(f"[일봉] 야후에 없는 {mkt} 날 {src}로 메움: {', '.join(f'{d:%m-%d}' for d in sorted(add))}", flush=True)
    extra = pd.DataFrame.from_dict(add, orient="index", columns=["open", "high", "low", "close"])
    return pd.concat([df, extra]).sort_index()


BRIEF_INDEX = {"us": "S&P 500", "kr": "코스피"}


def with_briefing(raw, briefing, mkt):
    """야후에 그 장 일봉이 아직 없으면(12-06: 12.05 한국 · 미국 둘 다 이틀 뒤에도 없음) 시황 묶음의 종가로 한 줄 메움.
    고가 · 저가는 없어 종가로 둠 → 장중 반전(R3 · R4) · 장중 고지는 그날 못 고름. 메웠으면 (표, True)."""
    import pandas as pd
    td = (briefing or {}).get("trade_date")
    row = next((x for x in ((briefing or {}).get("close") or {}).get("indices") or [] if x.get("name") == BRIEF_INDEX[mkt]), None)
    if not td or not row or row.get("close") is None or pd.Timestamp(td) in raw.index or pd.Timestamp(td) <= raw.index[-1]:
        return raw, False
    c = float(row["close"])
    add = pd.DataFrame({"open": [c], "high": [c], "low": [c], "close": [c]}, index=[pd.Timestamp(td)])
    return pd.concat([raw, add]), True


def bars(mkt, period="2y"):
    return derive(ohlc(mkt, period))


def derive(df):
    """지수 일봉 → pick_scene.load 와 같은 칸(ret · prev · up_run · down_run · hi250 · rng · close_pos · open_pos · dipped · popped)."""
    df = df.copy()
    df["ret"] = df.close.pct_change() * 100
    df["prev"] = df.ret.shift(1)
    sign = (df.ret > 0).astype(int)
    grp = (sign != sign.shift()).cumsum()
    run = sign.groupby(grp).cumcount() + 1
    df["up_run"] = run.where(df.ret > 0, 0)
    df["down_run"] = run.where(df.ret < 0, 0)
    df["hi250"] = df.close.rolling(250, min_periods=120).max()
    span = (df.high - df.low).replace(0, float("nan"))
    df["rng"] = span / df.close.shift(1) * 100
    df["close_pos"] = (df.close - df.low) / span
    df["open_pos"] = (df.open - df.low) / span
    pc = df.close.shift(1)
    df["dipped"] = df.low < pc
    df["popped"] = df.high > pc
    return df


def session_of(df, day, slot):
    """편 → 그 편이 다룬 장. 아침 편(미국) = KST 날짜 앞의 마지막 미국 장, 저녁 편(한국) = 그 날짜 장(없으면 None = 휴장)."""
    import pandas as pd
    d = pd.Timestamp(day)
    idx = df.index[df.index < d] if slot == "am" else df.index[df.index == d]
    return idx[-1] if len(idx) else None


DAYS_KO = {1: "하루", 2: "이틀", 3: "사흘", 4: "나흘", 5: "닷새", 6: "엿새", 7: "이레", 8: "여드레", 9: "아흐레", 10: "열흘"}


def days_ko(n):
    return DAYS_KO.get(int(n), f"{int(n)}일")


def code_values(df, ts, mkt):
    """장면 번호 · 주인공 · 세기 말 · 연속."""
    i = df.index.get_loc(ts)
    row = df.iloc[i]
    scene = PS.pick_b(row)
    # 주인공 = 그림 카드 묶음의 주인공(그림에 없는 캐릭터 검사와 같은 기준). 12-11: R4 는 장면 표에선 분석이인데 되밀림 카드엔 하락이 — 두 검사가 서로 막아 늘 held
    hero = PK.GROUP_HERO[PK.SCENE_GROUP[scene]]
    r = float(row.ret)
    # 세기 말 · 연속은 주인공이 아니라 그날 등락 방향으로(12-11: R4 는 주인공 분석이인데 −2.91% 날에 `제자리 대치`가 붙어 세 번 모두 검사에 걸림)
    if scene == "M1" or r == 0:
        strength, words, streak = "제자리 대치 (보합)", ["대치", "제자리"], "제자리 대치"
    elif r > 0:
        strength, words = (("대승 (급등)", ["대승", "승리", "전진"]) if r >= 3 else ("승리 (상승)", ["승리", "전진"]))
        n, before = int(row.up_run), int(df.down_run.iloc[i - 1])
        streak = f"{days_ko(n)}째 승리" if n >= 2 else f"{days_ko(before)} 만의 승리" if before >= 3 else "승리"
    else:
        strength, words = (("크게 진 하루 (급락)", ["크게", "패배", "진 하루", "후퇴"]) if r <= -3 else ("패배 (하락)", ["패배", "후퇴"]))
        n, before = int(row.down_run), int(df.up_run.iloc[i - 1])
        streak = f"{days_ko(n)}째 패배" if n >= 2 else f"{days_ko(before)} 만의 패배" if before >= 3 else "패배"
    return {"scene": scene, "hero": PS.NAME[hero], "strength": strength, "words": words, "streak": streak,
            "ret": round(r, 2), "session": str(ts)[:10]}


def week_session(df, day, slot):
    """주간 돌아보기가 다룬 주의 마지막 장(한국 토 pm = 그 주 금요일까지 · 미국 일 am = 그 앞 금요일 장)."""
    import pandas as pd
    d = pd.Timestamp(day)
    idx = df.index[df.index < d] if slot == "am" else df.index[df.index <= d]
    return idx[-1] if len(idx) else None


def week_last_briefing(key):
    """주간 편이 다룬 주의 마지막 장 평일 묶음(한국 토 pm → 금 pm · 미국 일 am → 토 am = 금요일 미국 장).
    토요일 아침엔 야후에 금요일 일봉이 아직 없을 수 있어(12-12: 코스피 금요일 −5.36% 가 빠져 한 주를 목요일까지 +2.09% 로 셈)
    평일 편과 같이 묶음 종가로 메운다(with_briefing)."""
    import publish_commentary as PC
    day = dt.date.fromisoformat(key[:10])
    k = f"{(day - dt.timedelta(days=1)).isoformat()}-{'pm' if key.endswith('-pm') else 'am'}"
    try:
        return PC._get_json(f"{PC.RAW}/briefing/{k}.json")
    except Exception as e:  # noqa: BLE001
        print(f"{key} 마지막 장 묶음({k}) 못 받음 — {type(e).__name__}")
        return None


def week_code_values(df, ts):
    """한 주 = 지난주 마지막 종가 → 이번 주 마지막 종가. 장면 = 한 주 방향과 같은 쪽으로 가장 크게 움직인 날의 장면(없으면 보합 M1) —
    주인공은 그 장면 카드 묶음의 주인공(평일과 같은 기준). 연속 일수 말 대신 `한 주 승리 · 패배`."""
    import pandas as pd
    mon = ts - pd.Timedelta(days=ts.weekday())
    wk = df[(df.index >= mon) & (df.index <= ts)]
    before = df[df.index < mon]
    base = float(before.close.iloc[-1]) if len(before) else float(wk.open.iloc[0])
    r = (float(wk.close.iloc[-1]) / base - 1) * 100
    same = wk[wk.ret > 0] if r > 0.5 else wk[wk.ret < 0] if r < -0.5 else wk.iloc[0:0]
    scene = PS.pick_b(same.loc[same.ret.abs().idxmax()]) if len(same) else "M1"
    hero = PK.GROUP_HERO[PK.SCENE_GROUP[scene]]
    if scene == "M1" or abs(r) <= 0.5:
        strength, words, streak = "제자리 대치 (보합)", ["대치", "제자리"], "제자리 대치"
    elif r > 0:
        strength, words = (("대승 (급등)", ["대승", "승리", "전진"]) if r >= 3 else ("승리 (상승)", ["승리", "전진"]))
        streak = "한 주 승리"
    else:
        strength, words = (("크게 진 한 주 (급락)", ["크게", "패배", "후퇴"]) if r <= -3 else ("패배 (하락)", ["패배", "후퇴"]))
        streak = "한 주 패배"
    return {"scene": scene, "hero": PS.NAME[hero], "strength": strength, "words": words, "streak": streak,
            "ret": round(r, 2), "session": "주간 " + str(ts)[:10], "from": str(wk.index[0])[:10]}


def week_label(frm, ts, mkt):
    a, b = dt.date.fromisoformat(frm), ts.to_pydatetime().date()
    s = f"{a.month}월 {a.day}일 ~ {'' if a.month == b.month else f'{b.month}월 '}{b.day}일 한 주"
    return s + ("(미국 현지)" if mkt == "us" else "")


def date_label(ts, mkt):
    d = ts.to_pydatetime()
    s = f"{d.year}년 {d.month}월 {d.day}일 {WEEK[d.weekday()]}요일"
    return s + ("(미국 현지)" if mkt == "us" else "")


# ── ③ 카드 후보 ─────────────────────────────────────────

def alias_map(bases):
    """바탕 id → 시험 검사가 읽는 세 글자 번호(F01 꼴). D1a · M1a 처럼 표 밖 판은 묶음 글자 + 9x."""
    out, k = {}, {}
    for b in bases:
        cid = PK.card_id(b)
        if re.fullmatch(r"[A-Z]\d\d", cid):
            out[cid] = cid
        else:
            L = LETTER.get(b["group"], "M")
            k[L] = k.get(L, 0) + 1
            out[cid] = f"{L}9{k[L]}"
    return out


def register(bases, amap):
    """실제 바탕을 시험 카드 표(CARDS)에 올림 — (묶음, 장소, 행동, 표정, 계절, 장소 말)."""
    for b in bases:
        a = amap[PK.card_id(b)]
        lei = b.get("kind") == "여가"
        D5.CARDS[a] = (b["group"] + (" · 여가" if lei else ""), b.get("place") or "", b.get("action") or b.get("pose") or "",
                       b.get("face") or "", b.get("season") or "", list(b.get("place_words") or [b.get("place") or ""]))
        if lei:
            D5.LEISURE.add(a)
        else:
            D5.LEISURE.discard(a)
        if b.get("season") == "안쪽" or b.get("indoor"):
            D6.INDOOR.add(a)
        if b.get("night_only"):
            D5.NIGHT_ONLY[a] = list(PK.NIGHT)
        if b.get("weathers"):   # 장소가 날씨를 정하는 바탕(눈 덮인 고지 · 눈길 …) — 고를 수 있는 날씨를 좁힘
            D6.FIXED_W[a] = list(b["weathers"])
    if D4.CARDS is not D5.CARDS:
        D4.CARDS = D5.CARDS


def cards_for(key, cv, day, mkt, n, usage):
    """pick_cards 후보 → 시험 꼴 CANDS · DAYS · 사용 기록(_REC)."""
    bases = PK.load_bases()
    amap = alias_map(bases)
    register(bases, amap)
    c = PK.candidates(cv["scene"], day, mkt, bases, usage, n=n, per=4)
    kind = {PK.card_id(b): b.get("kind") for b in bases}
    slots = [[amap[x["id"]] for x in s["cards"]] for s in c["slots"]]
    lei = [s["slot"] for s in c["slots"] if s["kind"] == "여가" and all(kind.get(x["id"]) == "여가" for x in s["cards"])]
    g = LETTER[c["group"]]
    D6.GROUP_NAME.setdefault(g, c["group"])
    D5.DAYS[key] = (g, len(slots), lei)
    D5.SEASON_OF[key] = c["season"]
    D4.CANDS[key] = {"group": c["group"] + (" · 빌림 " + " · ".join(c["borrowed"]) if c["borrowed"] else ""), "slots": slots, "leisure": lei}
    rec = {}
    for i, r in enumerate(usage):
        if r["card"] in amap:
            rec[amap[r["card"]]] = {"i": i, "w": r["weather"], "t": r["time"], "day": f"{r['date']}-{r['mkt']}"}
    back = {v: k for k, v in amap.items()}
    files = {amap[PK.card_id(b)]: b["file"] for b in bases}
    return c, rec, back, files


# ── 숫자 지우기: 날짜 말은 낱말만 ───────────────────────────
_strip3 = D3.strip_numbers
DATE_WORD = re.compile(r"\d{1,2}월(?:\s*\d{1,2}일)?\s*(?:\([월화수목금토일]\)\s*)?|\d{1,2}일\s*(?:\([월화수목금토일]\)\s*)?")


def strip_numbers(text, ok, streak):
    """시험 숫자 지우기는 숫자가 든 문장을 통째로 지움 → `예상 깬 11월 고용 감소가 …` 처럼 날짜만 든 문장이 사라져
    앞 편 물음(고용)을 받은 첫 문장이 없어짐(8차 lite 미국 12.05 두 번 · 12-06 백테스트). 날짜 말(`11월` · `4일`)은 그 낱말만 빼고 문장은 남긴다."""
    return _strip3(DATE_WORD.sub("", text), ok, streak)


D3.strip_numbers = strip_numbers


# ── ④ 상태 ──────────────────────────────────────────────

def load_state(d):
    p = os.path.join(d, "state.json")
    st = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    st.setdefault("chain", {"us": {}, "kr": {}})
    st.setdefault("usage", [])
    st.setdefault("editions", [])
    st.setdefault("alerted", None)
    for e in st["editions"]:   # 12-06 앞 기록엔 장 · 시장 칸이 없음 → 편 파일에서 채움(같은 장 두 번 쓰기 막기용)
        f = os.path.join(d, "editions", f"{e['key']}.json")
        if "session" not in e and os.path.exists(f):
            full = json.load(open(f, encoding="utf-8"))
            e["market"], e["session"] = full.get("market"), full.get("session")
    return st


def save_state(d, st):
    os.makedirs(d, exist_ok=True)
    json.dump(st, open(os.path.join(d, "state.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ── 쓰기 ────────────────────────────────────────────────

class Chain:
    """시험 one_run 은 steps=[글쓴이] 로 부름 → 운영은 사슬 전체(lite → Nemotron)."""

    def __init__(self, pool):
        self.pool, self.models = pool, []

    def generate_json(self, p, steps=None, **kw):
        v = self.pool.generate_json(p, **kw)
        self.models.append(getattr(self.pool, "last_model", None))
        return v


_POOL = None


def pool():
    global _POOL
    if _POOL is None:
        D1.load_keys()
        import llm_chain as LC
        LC.CHAINS["war-diary"] = WRITERS
        _POOL = Chain(LC.LLMPool("war-diary", label="war-diary", quiet=True))
    return _POOL


SOFT = {"그 카드 지난번과 다른 조합"}   # 다시 쓰기 지시엔 넣되 내지 않는 이유로는 안 씀 — 1단계 그림 = 바탕 그대로(날씨 안 바꿈) · 바탕 11장이라 같은 카드가 잦음(12-06 백테스트 12.02 아침)


# 끝 물음(다음 편 예고) 검사 — 여기만 걸리면 편을 막지 않고 물음만 빼고 낸다. 다음 편은 앞 편과 잇지 않고 시작(12-07 사용자:
# "다음 편 때문에 에러가 나면 다음 편 예고를 안 하면 되잖아" · 12.07 저녁 편이 topic FOMC · 물음 증시 반등으로 어긋나 통째로 안 나감)
Q_CHECKS = {"끝 물음 소재(topic)가 재료에 있고 물음과 같음", "물음 칸이 물음꼴", "끝 물음이 앞 편 물음과 다름"}


def assemble_out(key, raw, fails):
    """마지막 판 → 낼 글. 첫 칸 · 편 전체 걸림 = held, 둘째 · 셋째 칸만 = 그 칸 빼고. 끝 물음 검사만 걸리면 물음을 뺌(info q_dropped)."""
    q_dropped = any(a in Q_CHECKS for _, a, _ in fails)
    v, info = D3.assemble(key, dict(raw, question="", topic="") if q_dropped else raw)
    if q_dropped:
        info = dict(info, q_dropped=True)
    bad = {c for c, a, _ in fails if a not in SOFT and a not in Q_CHECKS}
    if bad & {0, 1}:
        return "held", v, info, []
    drop = sorted(bad)
    if not drop:
        return "ok", v, info, []
    q = info["q"]
    keep = [i for i in range(1, len(v["cuts"]) + 1) if i not in drop]
    cuts = []
    for i in keep:
        c = dict(v["cuts"][i - 1])
        if q and c["text"].endswith(q):
            c["text"] = c["text"][: -len(q)].rstrip()
        cuts.append((i, c))
    if q:
        cuts[-1][1]["text"] = (cuts[-1][1]["text"] + " " + q).strip()
    v = dict(v, cuts=[c for _, c in cuts], say={})   # 한마디는 뺀 칸 장면을 가리킬 수 있어 뺌(12-02 아침: 치킨 칸을 뺐는데 한마디 `치킨의 고소함`)
    info = dict(info, kept=keep)
    return "cut", v, info, drop


def drop_say(key, raw, fails):
    """한마디(say)는 없어도 되는 칸 — 편을 막는 걸림이 한마디 때문이면 한마디를 빼고 다시 검사(끝 물음과 같은 길).
    12-15 아침 편: 한마디 `실적의 향방` 이 금지 낱말 검사에 걸려 편 전체가 held. 돌려줌 = (raw, fails, 뺐나)."""
    if not (raw.get("say") or {}).get("line") or not _hard(fails)[0]:
        return raw, fails, False
    raw2 = dict(raw, say={})
    _, _, ch = D4.all_checks(key, raw2)
    f2 = [(c, a, x) for c, a, y, x in ch if not y]
    if _hard(f2) < _hard(fails):
        print(f"  {key} 한마디 빼고 다시 검사: 걸림 {len(fails)} → {len(f2)}", flush=True)
        return raw2, f2, True
    return raw, fails, False


def trim_fix(key, raw, fails, limit=3):
    """걸린 글에서 문장 하나를 빼면 풀리는 걸림(길이 넘김 · 그림에 없는 캐릭터 · 재료에 없는 일정 · 날씨 말 …)은 코드가 뺀다 — 다시 쓰게 해도 같은 문장을 또 쓰는 일이 잦다.
    뺄 문장 = 빼고 전체 검사를 다시 돌렸을 때 걸림이 가장 많이 주는 문장. 칸마다 두 문장은 남긴다. 나아지지 않으면 그대로.
    돌려줌 = (raw, fails, 뺀 문장 [[칸, 문장]])."""
    gone = []
    while fails and len(gone) < limit:
        cuts = sorted({c for c, _, _ in fails if c}) if all(c for c, _, _ in fails) else list(range(1, D1.FACTS[key]["cuts"] + 1))
        best = None
        for n in cuts:
            rc = raw.get(f"cut{n}")
            ss = D6.sentences(rc.get("text") or "") if isinstance(rc, dict) else []
            if len(ss) < 3:
                continue
            for i in range(len(ss)):
                r2 = dict(raw)
                r2[f"cut{n}"] = dict(rc, text=" ".join(ss[:i] + ss[i + 1:]))
                try:
                    _, _, ch = D4.all_checks(key, r2)
                except Exception:  # noqa: BLE001
                    continue
                f2 = [(c, a, x) for c, a, y, x in ch if not y]
                score = (_hard(f2), len(f2))
                if not {(c, a) for c, a, _ in f2} < {(c, a) for c, a, _ in fails}:
                    continue   # 걸림이 줄기만 해야 함 — 새 걸림(주인공 등장 · 카드 장소 말 …)을 만드는 문장은 빼지 않는다
                if best is None or score < best[0]:
                    best = (score, r2, f2, [n, ss[i]])
        if not best:
            break
        _, raw, fails, g = best
        gone.append(g)
    if gone:
        print(f"  {key} 문장 빼고 다시 검사: " + " / ".join(f"cut{n} 「{s[:30]}」" for n, s in gone) + f" → 걸림 {len(fails)}", flush=True)
    return raw, fails, gone


def fresh_write(key, p):
    """세 판 · 고침 뒤에도 안 낼 편(held) = 앞 글을 버리고 처음부터 한 번 더 쓴다 — 고쳐 쓰기는 같은 문장을 되풀이하는 일이 잦고, 새 글은 첫 판 통과가 절반쯤.
    돌려줌 = (raw, fails) · 호출 실패면 None."""
    try:
        new = pool().generate_json(p, temperature=0.7, steps=[WRITERS[0]], quiet=True)
    except Exception as e:  # noqa: BLE001
        print(f"  {key} 새로 쓰기 실패 — {type(e).__name__}", flush=True)
        return None
    _, _, ch = D4.all_checks(key, new)
    return new, [(c, a, x) for c, a, y, x in ch if not y]


def _hard(fails):
    """내지 않거나 칸을 빼게 만드는 걸림 → (첫 칸 · 편 전체 걸림?, 걸린 칸 수). 작을수록 낫다."""
    bad = {c for c, a, _ in fails if a not in SOFT and a not in Q_CHECKS}
    return (bool(bad & {0, 1}), len(bad))


def fix_cuts(key, p, raw, fails):
    """쓰기 MAX_WRITES 번 뒤에도 칸 검사에 걸린 칸이 있으면 그 칸만 한 번 더 고쳐 쓴다(12-09 사용자: 칸을 빼고 내기 전에 한 번 더).
    앞 쓰기는 편 전체 검사(끝 물음 등)가 섞이면 편을 통째로 다시 써서 같은 칸이 또 걸렸다 — 여기서는 걸린 칸의 걸림만 보여 주고 그 칸만 가져온다.
    돌려줌 = (raw, fails, 기록). 고친 판이 낫지 않으면 앞 판 그대로."""
    cuts = sorted({c for c, a, _ in fails if c and a not in SOFT and a not in Q_CHECKS})
    if not cuts:
        return raw, fails, None
    issues = "\n".join(D4.issue_line(key, c, a, x) for c, a, x in fails if c in cuts and a not in SOFT)
    q = p + D4.FIX.format(prev=json.dumps({k: x for k, x in raw.items() if not k.startswith("_")}, ensure_ascii=False),
                          scope=f"걸린 칸({', '.join(f'cut{c}' for c in cuts)})만 고치고,", issues=issues)
    try:
        new = pool().generate_json(q, temperature=0.7, steps=[WRITERS[0]], quiet=True)
    except Exception as e:  # noqa: BLE001
        return raw, fails, {"cuts": cuts, "used": False, "error": str(e)[:200]}
    new = D4.merge(raw, new, cuts)
    _, _, ch = D4.all_checks(key, new)
    nf = [(c, a, x) for c, a, y, x in ch if not y]
    used = _hard(nf) < _hard(fails)
    print(f"  {key} 걸린 칸 {cuts} 한 번 더: 걸림 {len(fails)} → {len(nf)} · {'씀' if used else '앞 판 그대로'}", flush=True)
    rec = {"cuts": cuts, "used": used, "fails": [[c, a, str(x)] for c, a, x in nf]}
    return (new, nf, rec) if used else (raw, fails, rec)


def one_edition(key, text, df, st, dry=False):
    """한 편. 돌려줌 = 편 기록(dict). 상태(st)는 여기서 바꿈."""
    day, slot = key[:10], key[11:]
    mkt = "us" if slot == "am" else "kr"
    weekly = key in WEEKLY
    ts = week_session(df, day, slot) if weekly else session_of(df, day, slot)
    if ts is None:
        return {"key": key, "status": "휴장", "note": "그 편이 다룬 장이 일봉에 없음"}
    same = None if weekly else next((e for e in st["editions"] if e.get("market", "us" if e["key"].endswith("-am") else "kr") == mkt and e.get("session") == str(ts)[:10]
                 and e.get("status") in DONE and e["key"] != key), None)
    if same:   # 월요일 아침 편 = 토요일 아침 편과 같은 금요일 장 — 같은 장을 두 번 쓰지 않음(주간 편은 따로, 기획 2-3절)
        return {"key": key, "status": "같은 장", "session": str(ts)[:10], "note": f"{same['key']} 가 이미 쓴 장"}
    cv = week_code_values(df, ts) if weekly else code_values(df, ts, mkt)
    bad = DR.index_mismatch(text, mkt, cv.get("ret"))
    if bad:   # 일봉이 늦거나 빠지면 승리 · 패배가 거꾸로 나감(12-12 주간 편) — 쓰지 않고 다음 부름에 다시 봄
        return {"key": key, "status": MISMATCH, "market": mkt, "session": cv.get("session"), "note": bad}
    src = os.path.join(OUTDIR, "src", key)
    os.makedirs(os.path.dirname(src), exist_ok=True)
    open(src + ".txt", "w", encoding="utf-8").write(text)
    D1.FACTS[key] = dict(src=src, market=mkt, date=week_label(cv["from"], ts, mkt) if weekly else date_label(ts, mkt), strength=cv["strength"], words=cv["words"],
                         streak=cv["streak"], hill=None, hero=cv["hero"], scene=cv["scene"], cuts=2, prev=None,
                         example="1123" if PK.SCENE_GROUP.get(cv["scene"]) in DOWN_GROUPS else "1130")   # hill = 고지 말을 주지 않음 — 지수가 선을 오가는 날마다 같은 탈환 이야기가 됨
    nvars = len(D3.material(key)["vars"])
    want = 3 if nvars >= 3 else 2
    c, rec, back, files = cards_for(key, cv, day, mkt, want, st["usage"])
    D1.FACTS[key]["cuts"] = len(D4.CANDS[key]["slots"])
    ch = st["chain"][mkt]
    pq, pt = ch.get("q"), ch.get("topic")
    D7.LINK[key] = {"prev_q": pq, "prev_topic": pt, "tok": D7.link_token(key, pt) if pt else None,
                    "prev_titles": list(ch.get("titles") or [])}
    D1.FACTS[key]["prev"] = pq
    D7._REC.clear()
    D7._REC.update(rec)
    p = D8.prompt(key, rec)
    base = {"key": key, "market": mkt, "weekly": weekly, "session": cv["session"], "ret": cv["ret"], "scene": cv["scene"], "group": c["group"],
            "borrowed": c["borrowed"], "hero": cv["hero"], "strength": cv["strength"], "streak": cv["streak"],
            "cands": D4.CANDS[key], "link": dict(D7.LINK[key])}
    try:   # 시황 글의 종목 이름 — 공개 파일이 첫 칸 굵게 고를 때 씀(공개 단계엔 종목 목록 파일이 없음)
        base["names"] = D4.names_in(key)
    except Exception:
        base["names"] = []
    if dry:
        return dict(base, status="dry", prompt_chars=len(p), prompt=p, names=D4.names_in(key))
    orig = D4.prompt
    D4.prompt = lambda k, _p=p: _p
    try:
        out = D4.one_run(pool(), key, WRITERS[0])
    finally:
        D4.prompt = orig
    last = next((t for t in reversed(out["tries"]) if t.get("raw")), None)
    rec_out = dict(base, writes=out["writes"], models=list(pool().models[-out["writes"]:]),
                   rounds=[{"error": t["error"]} if t.get("error") else [[c2, a, str(x)[:120]] for c2, a, x in t.get("fails") or []]
                           for t in out["tries"]])   # 판마다 걸린 검사 — 되풀이되는 검사를 찾아 고치려고(12-23 사용자)
    if not last:
        st["chain"][mkt] = dict(ch, q=None, topic=None)
        return dict(rec_out, status="none", error=(out["tries"][-1] or {}).get("error"))
    raw, fails, trimmed = trim_fix(key, last["raw"], last["fails"])
    raw, fails, extra = fix_cuts(key, p, raw, fails)
    if extra and extra.get("used"):
        raw, fails, t2 = trim_fix(key, raw, fails)
        trimmed += t2
    if trimmed:
        rec_out["trimmed"] = trimmed
    if extra:
        rec_out.update(writes=out["writes"] + 1, models=list(pool().models[-(out["writes"] + 1):]), extra=extra)
    raw, fails, say_dropped = drop_say(key, raw, fails)
    status, v, info, drop = assemble_out(key, raw, fails)
    if status == "held":
        fr = fresh_write(key, p)
        if fr:
            r2, f2, t2 = trim_fix(key, fr[0], fr[1])
            r2, f2, sd2 = drop_say(key, r2, f2)
            s2, v2, i2, d2 = assemble_out(key, r2, f2)
            print(f"  {key} 처음부터 새로 한 번 더: 걸림 {len(fails)} → {len(f2)} · {s2}", flush=True)
            rec_out["writes"] = rec_out["writes"] + 1
            rec_out["models"] = list(pool().models[-rec_out["writes"]:])
            rec_out["fresh"] = {"status": s2, "before_fails": [[c2, a, str(x)] for c2, a, x in fails]}
            if s2 != "held":
                rec_out["fresh"]["before_raw"] = raw
                raw, fails, say_dropped, status, v, info, drop = r2, f2, sd2, s2, v2, i2, d2
                rec_out.pop("trimmed", None)
                if t2:
                    rec_out["trimmed"] = t2
                out["tries"].append({"raw": raw, "fails": fails})   # 끝 물음 · 소재(D7.final)가 새 글에서 나오게
    if say_dropped:
        info = dict(info, say_dropped=True)
        rec_out["say_dropped"] = True
    rec_out.update(status=status, dropped=drop, fails=[[c2, a, str(x)] for c2, a, x in fails], raw=raw)
    if status == "held":
        st["chain"][mkt] = dict(ch, q=None, topic=None)
        return rec_out
    kept = info.get("kept") or list(range(1, len(v["cuts"]) + 1))
    cuts = []
    for (n, c2) in zip(kept, v["cuts"]):
        rc = raw.get(f"cut{n}") if isinstance(raw.get(f"cut{n}"), dict) else {}
        a = (rc.get("card") or "")[:3].upper()
        cuts.append({"n": n, "card": back.get(a, a), "file": files.get(a), "weather": rc.get("weather"), "time": rc.get("time"),
                     "subtitle": c2.get("subtitle"), "text": c2["text"]})
    no_q = info.get("q_dropped")
    rec_out.update(title=v["title"], alts=v["alts"], cuts=cuts, say=v["say"], question=info["q"],
                   topic="" if no_q else (raw.get("topic") or "").strip(), q_dropped=bool(no_q))
    st["usage"] = [r for r in st["usage"] if (r["date"], r["mkt"]) != (day, mkt)] + [
        dict(date=day, mkt=mkt, slot=i + 1, card=x["card"], weather=x["weather"] or PK.KEEP, time=x["time"] or PK.KEEP) for i, x in enumerate(cuts)]
    q, tp = (None, None) if no_q else D7.final(out, key)   # 물음을 뺀 편 다음은 잇지 않음(첫 편과 같은 길)
    st["chain"][mkt] = {"q": q, "topic": tp, "titles": ((ch.get("titles") or []) + [v["title"]])[-KEEP_TITLES:]}
    return rec_out


def alert_if_dry_spell(st, today):
    """사흘 연속 못 냄 → Slack 한 줄(실패마다 X, 한 번만)."""
    ok = [e["key"][:10] for e in st["editions"] if e.get("status") in ("ok", "cut")]
    last = max(ok) if ok else None
    since = st["editions"][0]["key"][:10] if st["editions"] else today
    gap = (dt.date.fromisoformat(today) - dt.date.fromisoformat(last or since)).days
    if gap < ALERT_DAYS or st.get("alerted") == (last or "없음"):
        return
    url = os.environ.get("SLACK_WEBHOOK_URL")
    msg = f"[전장 일지] {gap}일째 못 냄 — 마지막 낸 편 {last or '없음'} · 운영 현황은 상태 저장소 war-diary-state"
    print(msg)
    if url:
        import requests
        requests.post(url, json={"text": msg}, timeout=20)
    st["alerted"] = last or "없음"


def edition_name(key):
    """2026-12-07-pm → 12.07 저녁(한국 장) · -am → 12.07 아침(미국 장)."""
    return f"{key[5:7]}.{key[8:10]} " + ("아침(미국 장)" if key.endswith("-am") else "저녁(한국 장)")


def check_counts(state_dir, upto=None):
    """최근 RECENT 편에서 검사마다 걸린 편 수(한 편 안 여러 판은 한 번) · 센 편 수 — rounds 기록이 있는 편만."""
    d = os.path.join(state_dir, "editions")
    keys = sorted(f[:-5] for f in os.listdir(d) if f.endswith(".json") and (not upto or f[:-5] <= upto)) if os.path.isdir(d) else []
    cnt, seen = {}, 0
    for k in keys[::-1]:
        e = json.load(open(os.path.join(d, f"{k}.json"), encoding="utf-8"))
        if "rounds" not in e:
            continue
        seen += 1
        for name in {f[1] for r in e["rounds"] if isinstance(r, list) for f in r}:
            cnt[name] = cnt.get(name, 0) + 1
        if seen >= RECENT:
            break
    return cnt, seen


def fail_lines(fails, cnt=None, seen=0):
    """걸린 검사 줄 — `cut1 지시문 · 코드 값 말을 그대로 쓰지 않음 「5,200 고지에…」 (최근 9편 중 4편)`."""
    out = []
    for c, a, x in fails:
        rep = f" (최근 {seen}편 중 {cnt.get(a, 0)}편)" if cnt and cnt.get(a, 0) >= 2 else ""
        out.append(f"• {'cut' + str(c) if c else '편'} {a} 「{str(x)[:50]}」{rep}")
    return "\n".join(out)


def slack(msg):
    print(msg)
    url = os.environ.get("SLACK_WEBHOOK_URL")
    if url:
        try:
            import requests
            requests.post(url, json={"text": msg}, timeout=20)
        except Exception as x:   # 알림 실패로 편 기록을 멈추지 않음
            print(f"Slack 실패: {type(x).__name__}")


def due_at(key):
    h, m = DUE[key[11:]]
    return dt.datetime.fromisoformat(key[:10]).replace(hour=h, minute=m, tzinfo=KST)


def late_alert(e, prev):
    """제때(DUE) 넘겨 낸 편 → 까닭을 Slack 한 줄. 까닭 = 시황 글이 늦게 옴 · 검사에 걸려 보류됐다 다시 씀 · AI 실패 · 다시 쓰기 판 수."""
    if e.get("status") not in ("ok", "cut") or e.get("fixed"):
        return
    at = dt.datetime.fromisoformat(e["at"])
    due = due_at(e["key"])
    if at <= due:
        return
    why = []
    m = e.get("material_at") or ""
    if m:
        try:
            mt = dt.datetime.fromisoformat(m)
            mt = (mt if mt.tzinfo else mt.replace(tzinfo=dt.timezone.utc)).astimezone(KST)
            why.append(f"시황 글이 {mt:%H:%M}에 들어옴")
        except ValueError:
            pass
    if prev == "held":
        why.append("앞 실행에서 검사에 걸려 보류 → 다시 씀")
    if e.get("attempts"):
        why.append(f"AI 실패로 {e['attempts']}번째 실행에 냄")
    if (e.get("writes") or 0) >= 2:
        names = sorted({f[1] for r in e.get("rounds") or [] if isinstance(r, list) for f in r})
        why.append(f"검사로 {e['writes']}번 씀" + (f"({' · '.join(names)})" if names else ""))
    slack(f"[전장 일지] {edition_name(e['key'])} 늦게 냄 {at:%H:%M}(제때 {due:%H:%M}) — " + (" / ".join(why) or "까닭 기록 없음"))


def wait_alert(key, status, st):
    """안전망 실행 때까지 시황 글이 없음(수집기 · 시황 늦음) → 한 번만 알림. 평일 편만(주말 · 휴장 = 시황 없음이 정상)."""
    now = dt.datetime.now(KST)
    day = dt.date.fromisoformat(key[:10]).weekday()
    workday = day <= 4 if key.endswith("-pm") else 1 <= day <= 5
    h, m = PM_FINAL if key.endswith("-pm") else AM_SAFETY   # 안전망 실행(저녁 19:00 · 아침 08:40)에도 글이 없으면 제때 못 냄
    if not workday or now < dt.datetime.fromisoformat(key[:10]).replace(hour=h, minute=m, tzinfo=KST) or st.get("wait_alerted") == key \
            or key[:10] != now.date().isoformat():
        return
    st["wait_alerted"] = key
    slack(f"[전장 일지] {edition_name(key)} 아직 못 냄 {now:%H:%M}(제때 {due_at(key):%H:%M}) — 시황 글 {status}(수집기 · 시황 쪽 늦음)")


def edition_alert(e, prev, state_dir=None):
    """편마다 못 낸 일 → Slack 한 줄. 안 냄 · AI 실패 첫 번 · AI 실패 뒤 다시 써서 냄. 같은 편 같은 일은 한 번만(상태가 바뀔 때만)."""
    s, name = e.get("status"), edition_name(e["key"])
    if s == "held":
        cnt, seen = check_counts(state_dir, e["key"]) if state_dir else ({}, 0)
        msg = (f"[전장 일지] {name} 안 냄 — 첫 칸이나 편 전체가 검사에 {MAX_WRITES}번 모두 걸림. 걸린 검사:\n"
               + fail_lines(e.get("fails") or [], cnt, seen) + "\n다시 내기 = 워크플로 war-diary 손 실행 redo")
    elif s == "none":
        msg = f"[전장 일지] {name} 안 냄 — AI 글쓴이(Gemini · NVIDIA)가 {e.get('attempts') or 1}번 모두 실패"
    elif s == BUSY and (e.get("attempts") or 1) == 1:
        msg = f"[전장 일지] {name} AI 실패 — Gemini · NVIDIA 모두 안 됨, 30분마다 다시 씀"
    elif s in ("ok", "cut") and prev == BUSY:
        who = "NVIDIA 예비" if any("nvidia" in (m or "") for m in (e.get("models") or [])[-1:]) else "Gemini"
        msg = f"[전장 일지] {name} 다시 써서 냄({who}, {e.get('attempts') or 2}번째 실행)"
    else:
        return
    slack(msg)


OUTDIR = os.path.join(HERE, "output", "diary-daily")


def fix_note(label, old, new, mkt):
    """정정 한 줄 — 값은 앞 기록 · 새 기록에서 코드가 적는다(`12-15 고침: 코스피 한 주 등락 +2.09% → −3.38%, 한 주 승리 → 한 주 패배`)."""
    def pct(x):
        return f"{x:+.2f}%".replace("-", "−")
    parts = []
    if isinstance(old.get("ret"), (int, float)) and isinstance(new.get("ret"), (int, float)) and old["ret"] != new["ret"]:
        parts.append(f"{'S&P 500' if mkt == 'us' else '코스피'}{' 한 주' if new.get('weekly') else ''} 등락 {pct(old['ret'])} → {pct(new['ret'])}")
    if old.get("streak") and new.get("streak") and old["streak"] != new["streak"]:
        parts.append(f"{old['streak']} → {new['streak']}")
    return f"{label} 고침: " + (", ".join(parts) or "글을 다시 씀")


def run_keys(keys, state_dir, col_dir=None, src_text=None, dry=False, strict=False, redo=False, fix=""):
    global OUTDIR
    OUTDIR = state_dir = os.path.abspath(state_dir)   # 재료 경로는 시험 모듈이 diary-test/src 에 붙여 읽음 — 절대 경로여야 그 자리를 덮음
    D8.use()
    D7.prompt = D8.prompt
    D4.MAX_WRITES = MAX_WRITES
    st = load_state(state_dir)
    dfs = {}
    done = {e["key"] for e in st["editions"] if e.get("status") in DONE + ("같은 장",)}
    if redo and not dry:   # 손 실행 --redo: 안 낸 편(held)만 다시 씀 — 낸 편(ok · cut)은 두 번 내지 않음
        for key in keys:
            if next((x.get("status") for x in st["editions"] if x["key"] == key), None) != "held":
                continue
            done.discard(key)
            p = os.path.join(state_dir, "editions", f"{key}.json")
            lk = (json.load(open(p, encoding="utf-8")).get("link") or {}) if os.path.exists(p) else {}
            mkt = "us" if key.endswith("-am") else "kr"
            if lk.get("prev_q"):   # held 가 끊은 앞 편 물음 사슬을 되살림
                st["chain"][mkt] = dict(st["chain"][mkt], q=lk["prev_q"], topic=lk.get("prev_topic"))
            print(f"{key} 안 낸 편 — 다시 씀(--redo)")
    fixing = {}   # 손 실행 --fix: 이미 낸 편(ok · cut)의 값이 틀렸을 때 다시 써서 바꿈 — 앞 글은 새 기록의 fixed.before 에 남김
    if fix and not dry:
        for key in keys:
            p = os.path.join(state_dir, "editions", f"{key}.json")
            old = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
            if old.get("status") not in ("ok", "cut"):
                print(f"{key} 낸 편이 아님 — --fix 로 다시 쓰지 않음")
                continue
            mkt = "us" if key.endswith("-am") else "kr"
            lk = old.get("link") or {}
            fixing[key] = (old, json.loads(json.dumps(st["chain"][mkt])))
            st["chain"][mkt] = {"q": lk.get("prev_q"), "topic": lk.get("prev_topic"), "titles": lk.get("prev_titles") or []}   # 그 편을 쓸 때의 앞 편 물음 · 제목
            done.discard(key)
            print(f"{key} 낸 편 — 다시 써서 바꿈(--fix)")
    results = []
    for key in keys:
        if key in done and not dry:
            print(f"{key} 이미 씀 — 건너뜀")
            continue
        mkt = "us" if key.endswith("-am") else "kr"
        briefing = None
        if src_text:
            status, text = "ready", open(src_text, encoding="utf-8").read()
        else:
            cj = os.path.join(col_dir, f"{key}.column.json") if col_dir else None
            bj = os.path.join(col_dir, f"{key}.briefing.json") if col_dir else None
            status, text, briefing = material_from_column(key, cj if cj and os.path.exists(cj) else None, bj if bj and os.path.exists(bj) else None, strict=strict)
        if status != "ready":
            print(f"{key} 수집기 글 {status} — 쓰지 않음(시황도 안 나간 편)")
            if not dry:
                wait_alert(key, status, st)
            continue
        if key in WEEKLY and briefing is None:
            briefing = week_last_briefing(key)
        if mkt not in dfs:
            dfs[mkt] = ohlc(mkt)
        raw, filled = with_briefing(dfs[mkt], briefing, mkt)
        chain0 = json.loads(json.dumps(st["chain"][mkt]))
        e = one_edition(key, text, derive(raw), st, dry=dry)
        if key in fixing:
            old, chain_now = fixing[key]
            st["chain"][mkt] = chain_now   # 뒤 편이 이미 이어 쓴 사슬은 그대로
            if e.get("status") not in ("ok", "cut"):
                print(f"{key} 다시 쓴 글이 {e.get('status')} — 앞 글을 그대로 둠" + (f" · {e['note']}" if e.get("note") else ""), flush=True)
                save_state(state_dir, st)
                continue
            e["fixed"] = {"at": dt.datetime.now(KST).isoformat(timespec="seconds"), "note": fix_note(fix, old, e, mkt), "before": old}
            print(f"{key} {e['fixed']['note']}", flush=True)
        prev = next((x for x in st["editions"] if x["key"] == key), {})
        if prev.get("status") == BUSY and not dry:
            e["attempts"] = 1 + (prev.get("attempts") or 1)   # AI 실패 뒤 다시 쓴 편 — 몇 번째 실행에 냈는지 남김
        if e.get("status") == "none" and not dry:
            n = 1 + (prev.get("attempts") or 0)
            e["attempts"] = n
            if n < MAX_TRIES:   # 다시 쓸 편 — 앞 편 물음 사슬을 끊지 않게 되돌림
                e["status"] = BUSY
                st["chain"][mkt] = chain0
        if filled:
            e["bars_note"] = "야후 일봉 없음 → 시황 묶음 종가로 메움(고가 · 저가 없음)"
        e["at"] = dt.datetime.now(KST).isoformat(timespec="seconds")
        if key in COL_AT:
            e["material_at"] = COL_AT[key]
        print(f"{key} → {e['status']} · 장면 {e.get('scene')} · {e.get('streak')} · 카드 {e.get('cands', {}).get('slots')}"
              + (f" · 쓰기 {e.get('writes')} · 걸림 {len(e.get('fails') or [])}" if not dry else "")
              + (f" · {e['note']}" if e.get("note") else ""), flush=True)
        if e["status"] == MISMATCH and not dry:   # 운영 현황 발행 탭 `전장 일지` 줄이 이 줄을 읽는다
            print(f"::warning::전장 일지 {key} {MISMATCH} — {e.get('note')} · 내지 않음(다음 실행이 다시 봄)", flush=True)
        results.append(e)
        if not dry:
            os.makedirs(os.path.join(state_dir, "editions"), exist_ok=True)
            json.dump(e, open(os.path.join(state_dir, "editions", f"{key}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            st["editions"] = [x for x in st["editions"] if x["key"] != key] + [
                {k: e.get(k) for k in ("key", "market", "session", "status", "scene", "streak", "writes", "title", "attempts", "at")}]
            save_state(state_dir, st)
            edition_alert(e, prev.get("status"), state_dir)
            late_alert(e, prev.get("status"))
    if not dry and keys:
        alert_if_dry_spell(st, dt.datetime.now(KST).date().isoformat())
        save_state(state_dir, st)
    if not dry and _POOL is not None:
        import llm_chain as LC
        print(LC.usage_line())
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="")
    ap.add_argument("--slot", choices=["am", "pm"])
    ap.add_argument("--backtest", default="", help="쉼표로 편 이름(2026-11-30-pm,...) — 발행 순서대로")
    ap.add_argument("--state", default=OUTDIR, help="상태 · 편 기록 폴더")
    ap.add_argument("--columns", default="", help="(손 시험) {편}.column.json · {편}.briefing.json 이 있는 폴더 — 없으면 Firestore")
    ap.add_argument("--src-text", default="", help="(손 시험) 재료 글 파일 — 수집기 글 대신")
    ap.add_argument("--dry", action="store_true", help="재료 · 코드 값 · 카드 후보만(호출 없음)")
    ap.add_argument("--strict", action="store_true", help="정시 실행 — 시황이 실제로 낼 판(저녁 16:30 뒤 · 아침 1차는 08:40 뒤)만")
    ap.add_argument("--catchup", type=int, default=0, help="직전 N편 중 못 쓴 편(AI 실패 · 기록 없음)을 이번 편 앞에 먼저 씀 — 시황의 빠진 편 메우기와 같은 일")
    ap.add_argument("--redo", action="store_true", help="(손 실행) 안 낸 편(held)을 다시 씀 — 낸 편은 건드리지 않음")
    ap.add_argument("--fix", default="", help="(손 실행) 낸 편의 값이 틀렸을 때 그 편만 다시 써서 바꿈 — 값 = 고친 날 `12-15`. 글 끝에 정정 한 줄, 앞 글은 기록에 남김")
    ap.add_argument("--checks", action="store_true", help="최근 편들의 판마다 걸린 검사 · 늦게 낸 편 표(호출 없음) — 되풀이되는 검사를 찾아 고칠 때")
    a = ap.parse_args()
    if a.checks:
        return checks_report(os.path.abspath(a.state))
    if a.backtest:
        keys = [k.strip() for k in a.backtest.split(",") if k.strip()]
    else:
        day = a.date or dt.datetime.now(KST).date().isoformat()
        keys = [f"{day}-{a.slot or ('am' if dt.datetime.now(KST).hour < 15 else 'pm')}"]
        if a.catchup and not a.fix:
            keys = catchup_keys(keys[0], a.catchup, load_state(os.path.abspath(a.state))) + keys
    res = run_keys(keys, a.state, a.columns or None, a.src_text or None, a.dry, a.strict, a.redo, a.fix)
    if not a.dry and not a.backtest and any(e.get("status") == BUSY for e in res):
        print(f"AI 실패로 남은 편 — 30분 뒤 다시(종료 코드 {EXIT_BUSY})")
        sys.exit(EXIT_BUSY)


def checks_report(state_dir):
    """검사마다 걸린 편 수(최근 RECENT 편) + 제때 넘겨 낸 편과 그 까닭 기록."""
    cnt, seen = check_counts(state_dir)
    print(f"최근 {seen}편(판마다 기록 있는 편) 검사별 걸린 편 수")
    for a, n in sorted(cnt.items(), key=lambda x: -x[1]):
        print(f"  {n:>2}편  {a}")
    d = os.path.join(state_dir, "editions")
    print("\n제때 넘겨 낸 편")
    for f in sorted(os.listdir(d))[-RECENT * 2:]:
        e = json.load(open(os.path.join(d, f), encoding="utf-8"))
        if e.get("status") in ("ok", "cut") and e.get("at") and dt.datetime.fromisoformat(e["at"]) > due_at(e["key"]):
            print(f"  {e['key']} {e['at'][5:16]} 쓰기 {e.get('writes')} · 시황 글 {e.get('material_at') or '기록 없음'}")


def catchup_keys(key, n, st):
    """key 직전 n편(아침 = 그날 아침 · 저녁 = 그날 저녁, 거꾸로) 중 다시 쓸 편 — 오래된 것부터.
    다시 쓸 편 = AI 실패로 남은 편 · 기록이 아예 없는 편(일지 실행이 통째로 실패). 같은 시장에 더 뒤 편을 이미 냈으면 건너뜀(물음 사슬 순서)."""
    day, slot = dt.date.fromisoformat(key[:10]), key[11:]
    rec = {e["key"]: e for e in st["editions"]}
    first = min(rec) if rec else key   # 운영 시작 전 편은 메우지 않음
    out = []
    for _ in range(n):
        day, slot = (day - dt.timedelta(days=1), "pm") if slot == "am" else (day, "am")
        k = f"{day.isoformat()}-{slot}"
        if k < first:
            break
        e = rec.get(k)
        if e and e.get("status") not in (BUSY, MISMATCH):
            continue
        mkt = "us" if slot == "am" else "kr"
        if any(x["key"] > k and x.get("status") in ("ok", "cut") and (x.get("market") or ("us" if x["key"].endswith("-am") else "kr")) == mkt for x in st["editions"]):
            continue
        out.append(k)
    return out[::-1]


if __name__ == "__main__":
    main()
