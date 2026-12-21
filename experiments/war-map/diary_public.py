"""만화로 보는 증시시황(전장 일지) 공개 파일 — 시황 글의 떠 있는 원이 읽는 편 파일을 만든다.

    python experiments/war-map/diary_public.py --state <상태 폴더> --out <배포 폴더>   # 편 파일 모으기
    python experiments/war-map/diary_public.py --web                                   # 바탕 그림 화면용(폭 1000 webp) 다시 만들기

- 원본 = 비공개 상태(war-diary-state)의 editions/{편}.json 중 낸 편(ok · cut). 독자 화면에 쓰는 칸만 옮긴다
  (제목 · 칸 그림 · 칸 제목 · 칸 글 · 끝 물음 · 한마디 · 주인공). 쓰기 기록 · 검사 · 모델 이름 · 원문 재료는 싣지 않는다.
- 배포 = Cloudflare Pages 프로젝트 `newfact-diary`(새 공개 데이터 = Pages, 11-17 결정). 배포는 전체 교체라 낸 편 전부를 매번 싣는다.
  주소 = https://newfact-diary.pages.dev/e/{YYYY-MM-DD-am|pm}.json · 없는 편 404(원을 띄우지 않음).
- 그림 = 고정 그림 저장소 https://img.newfact.app/diary/ (img_store.py SOURCES `diary`) — 1단계는 바탕 그림 그대로(기획 2-8절 7).
- 굵게 = 칸마다 하나 이상: 첫 칸은 시황 글의 종목 이름이 든 문장(편 기록 names, 없으면 가장 긴 문장), 다른 칸은 마지막 문장. 끝 물음은 칸 글에서 떼어 따로.
- 낱말 고침 = fix_words(오픈에이아이 → 오픈AI · 십이월 중순 → 12월 중순), 이미 쓴 편에도 공개 때 적용.
- 고쳐 쓴 편(편 기록 fixed) = 마지막 칸 글 끝에 정정 한 줄(`12-15 고침: …`).
- AI 0 · 네트워크 0.
"""
import argparse
import glob
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = "https://img.newfact.app/diary/"


def img_url(card):
    """같은 번호로 바탕 그림을 갈아 끼운 카드는 bases.json `img_v` 를 주소 뒤에 붙인다(그림 저장소 중간 캐시가 옛 그림을 일주일까지 줌)."""
    global _IMG_V
    if _IMG_V is None:
        try:
            _IMG_V = {b["id"]: b["img_v"] for b in json.load(open(os.path.join(HERE, "cells", "bases.json"), encoding="utf-8"))["bases"] if b.get("id") and b.get("img_v")}
        except Exception:
            _IMG_V = {}
    v = _IMG_V.get(card)
    return IMG + card + ".webp" + (f"?v={v}" if v else "")


_IMG_V = None
MOOD = {"하락이": "down", "상승이": "up", "분석이": "mid"}
SHOW = ("ok", "cut")
HEADERS = """/e/*
  Access-Control-Allow-Origin: *
  Cache-Control: public, max-age=300
  X-Robots-Tag: noindex
/*
  X-Robots-Tag: noindex
"""


def sentences(t):
    return [x for x in re.split(r"(?<=[.!?])\s+", (t or "").strip()) if x]


# 독자 문장 고침 — 회사 이름은 시황과 같은 꼴(한글 + 영어), 날짜는 숫자. 이미 쓴 편에도 공개 때 같이 적용된다.
NAME_FIX = {"오픈에이아이": "오픈AI"}
MONTH_KO = {"시": 10, "십일": 11, "십이": 12, "일": 1, "이": 2, "삼": 3, "사": 4, "오": 5, "유": 6, "육": 6, "칠": 7, "팔": 8, "구": 9}
MONTH_RE = re.compile(r"(?<![가-힣])(십이|십일|시|구|팔|칠|육|유|오|사|삼|이|일)월(?=\s?(?:초|상순|중순|하순|말|첫|둘째|셋째|넷째|마지막|[0-9]))")


def fix_words(t):
    if not t:
        return t
    for a, b in NAME_FIX.items():
        t = t.replace(a, b)
    return MONTH_RE.sub(lambda m: f"{MONTH_KO[m.group(1)]}월", t)


def bold(t, names=None):
    """칸마다 굵은 문장 하나 이상 — 첫 칸 = 종목 이름 든 문장(없으면 가장 긴 문장), 다른 칸 = 마지막 문장."""
    ss = sentences(t)
    if not ss:
        return ""
    if names is None:
        keep = {len(ss) - 1}
    else:
        keep = {i for i, x in enumerate(ss) if any(n in x for n in names)} or {max(range(len(ss)), key=lambda i: len(ss[i]))}
    return " ".join(f"<b>{html.escape(x)}</b>" if i in keep else html.escape(x) for i, x in enumerate(ss))


def names_of(e, state_dir):
    """시황 글(그 편 재료)의 종목 이름 — diary_test4.names_in 과 같은 셈. 못 구하면 빈 목록."""
    src = os.path.join(state_dir, "src", e["key"])
    if not os.path.exists(src + ".txt"):
        return []
    try:
        sys.path.insert(0, HERE)
        import diary_test as D1
        import diary_test4 as D4
        import diary_test8  # noqa: F401 — units.json 이 없는 GitHub 실행에선 저장소의 unit_names.json 으로 (글쓰기 쪽과 같은 길)
        D1.FACTS[e["key"]] = dict(src=src, market=e.get("market") or ("us" if e["key"].endswith("-am") else "kr"))
        return D4.names_in(e["key"])
    except Exception as x:   # 굵게 못 해도 편은 낸다
        print(f"[일지 공개] {e['key']} 종목 이름 못 구함 — {x}")
        return []


def public_of(e, names):
    q = (e.get("question") or "").strip()
    names = [fix_words(n) for n in (e.get("names") or names or [])]
    cuts = []
    for i, c in enumerate(e.get("cuts") or []):
        t = (c.get("text") or "").strip()
        if q and t.endswith(q):
            t = t[: -len(q)].rstrip()
        cuts.append({"img": img_url(c["card"]), "sub": fix_words((c.get("subtitle") or "").strip()) if i else "",
                     "html": bold(fix_words(t), names if i == 0 else None)})
    note = ((e.get("fixed") or {}).get("note") or "").strip()
    if note and cuts:   # 정정 한 줄 = 마지막 칸 글 끝(화면은 칸 글을 그대로 그림)
        cuts[-1]["html"] += "<br><br>" + html.escape(note)
    say = e.get("say") or {}
    return {"v": 1, "key": e["key"], "market": e.get("market"), "session": e.get("session"),
            "mood": MOOD.get(e.get("hero"), "mid"), "title": fix_words(e["title"]), "cuts": cuts, "question": fix_words(q),
            "say": {"who": say.get("who"), "line": fix_words(say.get("line"))} if say.get("line") else None}


def build(state_dir, out):
    os.makedirs(os.path.join(out, "e"), exist_ok=True)
    n = 0
    for f in sorted(glob.glob(os.path.join(state_dir, "editions", "*.json"))):
        e = json.load(open(f, encoding="utf-8"))
        if e.get("status") not in SHOW or not e.get("cuts"):
            continue
        p = public_of(e, names_of(e, state_dir))
        json.dump(p, open(os.path.join(out, "e", f"{e['key']}.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        n += 1
    open(os.path.join(out, "_headers"), "w", encoding="utf-8").write(HEADERS)
    open(os.path.join(out, "robots.txt"), "w", encoding="utf-8").write("User-agent: *\nDisallow: /\n")
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write("<!doctype html><meta charset=utf-8><title>Newfact</title>")
    open(os.path.join(out, "404.html"), "w", encoding="utf-8").write("not found")   # 없으면 Pages 가 없는 편에도 첫 화면을 200 으로 냄(원이 빈 편을 띄움)
    print(f"[일지 공개] 편 {n}개 → {out}")
    return n


def web():
    """바탕 그림(valid) → web/{id}.webp 폭 1000 · q80 (편당 그림 2 ~ 3장, 장당 30 ~ 70KB)."""
    from PIL import Image
    os.makedirs(os.path.join(HERE, "web"), exist_ok=True)
    for x in json.load(open(os.path.join(HERE, "cells", "bases.json"), encoding="utf-8"))["bases"]:
        if x.get("valid"):
            im = Image.open(os.path.join(HERE, "cells", x["file"])).convert("RGB").resize((1000, 563), Image.LANCZOS)
            im.save(os.path.join(HERE, "web", f"{x['id']}.webp"), "WEBP", quality=80, method=6)
            print(x["id"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--state")
    ap.add_argument("--out")
    ap.add_argument("--web", action="store_true")
    a = ap.parse_args()
    if a.web:
        web()
    else:
        build(os.path.abspath(a.state), a.out)
