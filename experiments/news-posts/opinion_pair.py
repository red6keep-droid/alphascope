"""Newfact 기사 Timeline 견해 줄 — 그 사건을 두고 나온 바깥 견해를 짝이 확인될 때만 싣는다.

짝 = ① 같은 종목(증권사 리포트 종목 코드 · 방송 의견 종목, 산업 리포트는 요지에 종목 이름이 있을 때)
     ② 사건 날 ~ OP_DAYS 일 뒤(오늘까지) 나온 견해
     ③ 사건 이름 낱말(종목 이름 · 흔한 동작 낱말 EVENT_STOP · 숫자만인 낱말 뺌)이 견해 글에 들어 있음
        — 네 글자 넘는 낱말은 한 글자 다른 꼴도 같은 낱말로 본다(방송 자막 `모렉서스` ↔ `모덱서스`).
텔레그램 목표가 = 수집기가 따로 남긴 확인용 글(그 종목 부분 · 리포트 제목 · 요지)로 짝을 확인한다 — 글이 없는 줄은 싣지 않는다.

자료(워크플로가 상태 저장소에서 받아 OPINION_DIR 에 둔다 — 없으면 견해 없이 지나감):
- claims/YYYY-MM.jsonl = 증권사 리포트 논리 표(broker-reports 브랜치) — 줄 = 주장 하나, 글 = point(우리 말 요지)
- verdicts.jsonl = 종목 카드 기록(kr-state 브랜치 records/verdicts) 중 `방송 의견은?` — 글 = reason
- broker_tg.json · broker_tg_text/YYYY-MM.jsonl = 텔레그램 목표가 줄(kr-state) · 확인용 글(url + 종목 코드로 잇는다) — 화면에는 목표가 · 증권사만
AI 0 · 받기 0(파일만 읽음).
"""
import datetime
import hashlib
import json
import os
import re

OP_DAYS = 7   # 사건 날 뒤 며칠 안의 견해까지 — 12-15 시험에서 짝 4건이 다음 날 ~ 5일 뒤
_DATA = None


def _dir():
    return os.environ.get("OPINION_DIR", "").strip()


def _load():
    global _DATA
    if _DATA is not None:
        return _DATA
    _DATA = {"claims": [], "picks": [], "tg": [], "tg_text": {}}
    base = _dir()
    if not base or not os.path.isdir(base):
        return _DATA
    cdir = os.path.join(base, "claims")
    for f in sorted(os.listdir(cdir)) if os.path.isdir(cdir) else []:
        if f.endswith(".jsonl"):
            for ln in open(os.path.join(cdir, f), encoding="utf-8"):
                try:
                    c = json.loads(ln)
                except ValueError:
                    continue
                if c.get("market") == "kr" and c.get("point"):
                    _DATA["claims"].append(c)
    vf = os.path.join(base, "verdicts.jsonl")
    if os.path.exists(vf):
        for ln in open(vf, encoding="utf-8"):
            if "방송 의견은?" not in ln:
                continue
            try:
                p = json.loads(ln)
            except ValueError:
                continue
            if p.get("card") == "방송 의견은?" and p.get("reason"):
                _DATA["picks"].append(p)
    tf = os.path.join(base, "broker_tg.json")
    if os.path.exists(tf):
        try:
            _DATA["tg"] = json.load(open(tf, encoding="utf-8")).get("rows") or []
        except ValueError:
            pass
    tdir = os.path.join(base, "broker_tg_text")
    for f in sorted(os.listdir(tdir)) if os.path.isdir(tdir) else []:
        for ln in open(os.path.join(tdir, f), encoding="utf-8"):
            try:
                r = json.loads(ln)
                _DATA["tg_text"][(r["url"], r["code"])] = r.get("text") or ""
            except (ValueError, KeyError):
                continue
    return _DATA


def loaded():
    d = _load()
    return len(d["claims"]), len(d["picks"]), len(d["tg_text"])


TG_MOVE = {"Raises": "으로 상향", "Lowers": "으로 하향", "Maintains": " 유지"}


def _kst_day(at):
    try:
        return (datetime.datetime.fromisoformat(at.replace("Z", "+00:00")) + datetime.timedelta(hours=9)).date().isoformat()
    except ValueError:
        return at[:10]


def _near(w, text_words):
    """같은 낱말 — 글 안에 그대로 있거나, 네 글자 넘는 낱말은 한 글자만 다른 꼴."""
    if len(w) < 4:
        return False
    for t in text_words:
        for i in range(len(t) - len(w) + 1):
            seg = t[i:i + len(w)]
            if sum(a != b for a, b in zip(seg, w)) == 1:
                return True
    return False


def hit(words, text):
    tw = re.findall(r"[0-9A-Za-z가-힣]+", text)
    return [w for w in words if w in text or _near(w, tw)]


def keywords(event, name, stop):
    return [w for w in dict.fromkeys(re.findall(r"[0-9A-Za-z가-힣]+", event or ""))
            if len(w) >= 2 and not w.isdigit() and w not in stop and not (name and (w == name or w in name))]


def _firm(speaker):
    m = re.search(r"\(([^)]+)\)", speaker or "")
    return (m.group(1).split()[0] if m else (speaker or "").strip()) or "방송"


def _plain(reason):
    """방송 의견 까닭(`~했기 때문이다`) → 사실 줄 꼴(`~했다`)."""
    r = (reason or "").strip()
    s = re.sub(r"기 ?때문(?:이다|입니다|임)?\.?$", "다", r).strip()
    return s.rstrip(".") or r


def pairs(ticker, name, event, ev_day, upto, stop=(), aliases=()):
    """aliases = 같은 종목의 다른 이름(수집기 표기 `네이버` ↔ 목록 `NAVER`) — 산업 리포트 요지에서 종목을 찾고, 사건 낱말에서 뺀다.
    → [{"d": YYYY-MM-DD, "text", "by", "key", "src", "hit"}] — 짝이 확인된 견해만, 날짜 순. 자료가 없으면 []."""
    if not ticker or not ev_day:
        return []
    names = [n for n in dict.fromkeys((name,) + tuple(aliases)) if n]
    words = [w for w in keywords(event, name, set(stop)) if not any(w == n or w in n for n in names)]
    if not words:
        return []
    hi = min(upto, (datetime.date.fromisoformat(ev_day) + datetime.timedelta(days=OP_DAYS)).isoformat())
    d = _load()
    out, seen = [], set()
    for c in d["claims"]:
        day = c.get("date") or ""
        if not (ev_day <= day <= hi):
            continue
        own = (c.get("stock_code") or "")[:6] == ticker
        ind = c.get("board") == "산업" and any(n in (c.get("point") or "") for n in names)
        if not (own or ind):
            continue
        text = f"{c.get('point') or ''} {c.get('check') or ''}"
        h = hit(words, text)
        if not h:
            continue
        key = "r" + hashlib.md5(f"{c.get('key')}|{c.get('point')}".encode()).hexdigest()[:10]
        if key in seen:
            continue
        seen.add(key)
        out.append({"d": day, "text": c["point"].strip(), "by": c.get("broker") or "", "key": key, "src": "리포트", "hit": h, "dir": c.get("dir")})
    for p in d["picks"]:
        day = p.get("date") or ""
        if (p.get("sym") or "")[:6] != ticker or not (ev_day <= day <= hi):
            continue
        h = hit(words, p.get("reason") or "")
        if not h:
            continue
        key = "b" + hashlib.md5(str(p.get("id")).encode()).hexdigest()[:10]
        if key in seen:
            continue
        seen.add(key)
        out.append({"d": day, "text": _plain(p.get("reason")), "by": f"{_firm(p.get('speaker'))} · 방송", "key": key, "src": "방송", "hit": h, "dir": None})
    for r in d["tg"]:
        if r.get("code") != ticker or not r.get("pt"):
            continue
        day = _kst_day(r.get("at") or "")
        if not (ev_day <= day <= hi):
            continue
        h = hit(words, d["tg_text"].get((r.get("url"), ticker)) or "")
        if not h:
            continue
        key = "t" + hashlib.md5(f"{r.get('url')}|{ticker}".encode()).hexdigest()[:10]
        if key in seen:
            continue
        seen.add(key)
        text = f"목표가 {int(r['pt']):,}원{TG_MOVE.get(r.get('pt_action'), '')}"
        out.append({"d": day, "text": text, "by": r.get("firm") or "", "key": key, "src": "목표가", "hit": h, "dir": None})
    out.sort(key=lambda x: (x["d"], x["key"]))
    return out


def merge(timeline, ops, ev_day, self_line=None):
    """Timeline [(\"MM.DD\", [줄])] (최근 날 위) 에 견해 줄을 그날 아래 더한다. 줄 = (글, 낸 곳, `neutral`, []) — 견해는 늘 중립(12-14 규칙)."""
    if not ops:
        return timeline
    ev = datetime.date.fromisoformat(ev_day)
    days = {}
    for md, rows in timeline or []:   # 줄 날짜엔 해가 없다 — 사건 날에 가장 가까운 해(12월 사건의 1월 줄 = 다음 해)
        mm, dd = int(md[:2]), int(md[3:5])
        y = min((ev.year - 1, ev.year, ev.year + 1), key=lambda y: abs((datetime.date(y, mm, dd) - ev).days))
        days[f"{y}-{mm:02d}-{dd:02d}"] = list(rows)
    if self_line and ev_day not in days:   # 사건 날에 공시 줄이 없으면 이 기사 줄 — 견해가 무엇을 두고 나왔는지 앞에 보이게(라벨 없음)
        days[ev_day] = [(self_line, "이 기사", None, [])]
    for o in ops:
        days.setdefault(o["d"], []).append((o["text"], o["by"], "neutral", []))
    return [(f"{d[5:7]}.{d[8:10]}", days[d]) for d in sorted(days, reverse=True)]
