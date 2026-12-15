"""전장 일지 자동화 5차 시험 — 4차 순서 그대로 + 삽화 창 조건 다섯 + 4차 뒤 더한 검사를 다시 쓰기에.

    python experiments/war-map/diary_test5.py            # 호출 → diary-test/results5.json → 목업
    python experiments/war-map/diary_test5.py --page     # 목업만 다시
    python experiments/war-map/diary_test5.py --cands    # 후보 고르기만 보기(호출 없음, 사용 기록 없이 첫 순서)

삽화 창 조건(기획 문서 2-7절 `12-04 밤 늦게 고침`):
  ① 운영 후보 = bases.json 의 실제 바탕만. 이 시험은 2-6-4절 카드표 전체(CARDS)를 바탕이 있는 것으로 친다.
  ② 계절은 거르지 않고 고르는 순서로(그날 계절 · 안쪽 먼저 → 이웃 계절 → 반대 계절). 안쪽 카드는 늘 후보.
     여름 바탕 + 눈 같은 조합은 그 칸 날씨 목록에서 뺀다.
  ③ 날씨 9 · 밤낮 6(2-6-2절). 하락 쪽 묶음(치열 · 절정)은 맑음 + 한낮을 막는다. 그 바탕 지난번과 같은 날씨 · 밤낮 조합은 막는다.
  ④ 후보 = 그 묶음에서 가장 오래 안 쓴 카드부터. 모델이 고른 카드는 사용 기록에 남긴다
     (시험에서는 쓰는 모델 · 회차마다 기록 하나, 11.23 → 11.30 → 12.01 미국 → 12.01 한국 순으로 이어 씀).
  ⑤ 모자라면 이웃 묶음 빌리기 — 이 네 편은 묶음 카드가 넉넉해 쓰이지 않음(코드는 경고만 남김).
4차와 같은 것 = 재료 · 본보기 · 칸 고정 · 코드 검사 · 걸린 칸만 다시 쓰기, Nemotron · Qwen × 네 편 × 두 번.
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import diary_test as D1  # noqa: E402
import diary_test3 as D3  # noqa: E402
import diary_test4 as D4  # noqa: E402

T = D1.T
ORDER = ["1123", "1130", "1201", "1201kr"]
SEASON_OF = {"1123": "가을", "1130": "가을", "1201": "겨울", "1201kr": "겨울"}
NEAR = {"가을": ["겨울", "여름"], "겨울": ["가을", "봄"], "봄": ["여름", "겨울"], "여름": ["봄", "가을"]}

# 2-6-4절 카드표(축제 F · 기쁨 J · 절정 X) — (장소, 행동, 표정, 계절, 장소 말, 여가?)
_RAW = """F01|함락한 요새 성벽 꼭대기|깃발을 꽂으며 포효|눈 감고 함성|가을|성벽|
F02|항공모함 갑판|막 내린 전투기 조종석에서 일어나 헬멧을 흔듦|활짝 웃음|여름|항공모함|
F03|하늘|붉은 신호탄 속 낙하산 강하하며 환호|활짝 웃음|봄|낙하산|
F04|탱크 포탑 위|꽃가루 맞으며 개선 행진|활짝 웃음|봄|탱크|
F05|점령한 다리|깃발 흔들며 다리 위를 내달림|입 크게 함성|여름|다리 위,다리를|
F06|군함 함교|축포 터지는 하늘로 경례|뿌듯|겨울|군함,함교|
F13|해변 요새|상륙해 모래 언덕 꼭대기에 깃발, 파도가 발밑에|함성|여름|해변,모래 언덕|
F14|떠오른 잠수함 갑판|물보라 속 축포 쏘아 올림|활짝 웃음|여름|잠수함|
F15|성문|성문을 밀어 열자 햇살이 쏟아짐|함성|봄|성문|
F16|비행장 활주로|착륙한 비행기 날개 위에서 춤|신남|가을|활주로,비행장|
F07|강변 불꽃 축제|불꽃 올려다보며 막대 폭죽 흔듦|눈 휘둥그레|여름|불꽃|여가
F08|놀이공원 롤러코스터 맨 앞|두 팔 들고 환호|입 크게|봄|롤러코스터,놀이공원|여가
F09|스키장 슬로프|점프하며 스키 폴 번쩍|활짝 웃음|겨울|스키|여가
F10|잔칫상(치킨 · 케이크)|치킨 두 손에 들고 음료 건배|활짝 웃음|가을|잔칫상,잔치,케이크,치킨|여가
F11|쇼핑 거리|쇼핑백 양손 가득 들고 빙글|활짝 웃음|겨울|쇼핑|여가
F12|관광 명소 위 열기구|바구니에서 손 흔듦|감탄|가을|열기구|여가
F17|호수|여름 휴가 수상스키, 구명조끼 · 물보라|깔깔|여름|수상스키,호수|여가
F18|워터파크|튜브 타고 미끄럼틀 내려오며 환호(옷 입음)|입 크게|여름|워터파크,미끄럼틀|여가
F19|겨울 축제 광장|큰 트리 앞 선물 상자 들고 빙글|활짝 웃음|겨울|트리,축제 광장|여가
F20|노래방|마이크 잡고 열창, 반짝이 조명|눈 감고 열창|안쪽|노래방,마이크|여가
J01|언덕 흙길|함성 지르며 언덕을 달려 오름|입 벌려 함성|봄|언덕|
J02|전투기 조종석|적기를 따돌리고 엄지 척|씩 웃음|여름|전투기,조종석|
J03|해변 상륙|상륙정 문이 열리자 물보라 헤치고 돌진|웃으며 이 악묾|여름|상륙|
J04|잠수함 잠망경 앞|잠망경 보며 주먹 쥠|씩 웃음|안쪽|잠망경,잠수함|
J05|달리는 기차 지붕|깃발 들고 바람 맞음|활짝 웃음|가을|기차|
J06|얕은 강|물보라 튀기며 강을 건너 달림|웃음|봄|강을,강물|
J07|철조망 앞|철조망을 뛰어넘음|결의에 찬 웃음|겨울|철조망|
J08|흙길|사이드카 오토바이 몰고 흙먼지|신남|가을|사이드카,오토바이|
J17|쾌속정|물살 가르며 앞서 나감, 한 손 번쩍|씩 웃음|여름|쾌속정|
J18|헬기 문가|밧줄 잡고 몸 내밀어 손 흔듦|신남|가을|헬기|
J19|대포 옆|명중 확인하고 주먹 불끈|환한 웃음|봄|대포|
J20|공장 안|갓 만든 상자를 번쩍 들어 올림|뿌듯|안쪽|공장|
J21|눈길|탱크 해치 열고 상체 내밀어 진격|신남|겨울|탱크|
J22|갈대 습지|고무보트 노 저어 앞서감|웃음|가을|고무보트,갈대|
J09|치킨집|치킨 다리 한입|행복|겨울|치킨|여가
J10|연못|튜브 타고 물 튀기기(옷 입은 채)|깔깔|여름|연못,튜브|여가
J11|캠핑장|모닥불에 마시멜로 굽기|흐뭇|가을|캠핑,모닥불,마시멜로|여가
J12|벚꽃길|자전거 두 손 놓고 달림|활짝 웃음|봄|벚꽃,자전거|여가
J13|해변 파라솔|선글라스 끼고 음료(옷 입음)|느긋|여름|파라솔,해변|여가
J14|길거리 시장|떡볶이 · 어묵 들고 걸음|신남|겨울|시장,떡볶이,어묵|여가
J15|단풍 산 정상|정상석 옆 만세|활짝 웃음|가을|단풍,정상석|여가
J16|전망대|동전 망원경으로 경치 구경|감탄|봄|전망대|여가
J23|계곡|발 담그고 수박 한입|행복|여름|계곡,수박|여가
J24|눈썰매장|눈썰매 타고 내려옴|깔깔|겨울|눈썰매|여가
J25|오락실|인형 뽑기 성공, 인형 번쩍|환호|안쪽|오락실,인형 뽑기|여가
J26|열대 섬|해먹에 누워 코코넛 음료|느긋|여름|해먹,열대 섬,코코넛|여가
J27|튤립 꽃 축제|꽃밭에서 사진 찍기|활짝 웃음|봄|튤립,꽃밭|여가
J28|하늘(패러글라이딩)|날면서 브이|신남|가을|패러글라이딩|여가
J29|아이스크림 가게 앞|커다란 콘 들고 한입|행복|여름|아이스크림|여가
X01|참호|바로 옆 흰 섬광, 참호로 몸을 던짐 · 배낭 날아감|눈 휘둥그레|가을|참호|
X02|잠수함 안|물 뿜는 격벽 문을 어깨로 막음|이 악묾|안쪽|잠수함,격벽|
X03|추락하는 전투기|낙하산 사출 순간|비명|겨울|전투기,사출|
X04|공장 안|무너지는 철골 아래로 몸을 날림|공포|안쪽|공장,철골|
X05|군함 갑판|거대한 물기둥이 덮침|얼어붙음|여름|군함,물기둥|
X06|고갯길|쏟아지는 흙 · 바위를 배낭으로 막음|눈 꽉 감음|봄|고갯길|
X08|탱크 위|바로 옆 흰 섬광에 해치 밖으로 몸을 날림|공포|겨울|탱크,해치|
X09|끊어진 다리 끝|다리 끝에 매달림|비명|여름|끊어진 다리,다리 끝|
X10|기울어진 군함 갑판|미끄러지며 구명튜브 붙잡음|눈 휘둥그레|겨울|군함,구명튜브|
X11|해안 마을 길|덮쳐 오는 큰 파도 앞에서 돌아서 달림|공포|여름|해안,파도|
X12|숲 비탈|쓸려 내려가는 흙 · 나무에 휩쓸리며 손 뻗음|비명|가을|숲,비탈|"""
CARDS = {}
for _l in _RAW.split("\n"):
    cid, place, act, face, season, keys, lei = _l.split("|")
    grp = {"F": "축제", "J": "기쁨", "X": "절정의 전투"}[cid[0]] + (" · 여가" if lei else "")
    CARDS[cid] = (grp, place, act, face, season, keys.split(","))
LEISURE = {c for c in CARDS if "여가" in CARDS[c][0]}
NIGHT_ONLY = {"F07": ["땅거미", "달밤", "별밤"]}  # 불꽃 축제는 밤 계열만

# 묶음 · 그림 수 · 여가 칸은 숫자로 정해진 값(4차와 같음). 11.23 X07 은 하락 닷새째 몫이라 뺌.
DAYS = {"1123": ("X", 2, []), "1130": ("F", 3, [2]), "1201": ("J", 2, [2]), "1201kr": ("J", 2, [2])}

# ③ 날씨 9 · 밤낮 6 — 글에 나오면 그 값으로 읽히는 말. 같은 갈래(비 · 폭우)는 서로 어긋나지 않음.
WEATHER = {
    "맑음": r"맑|햇살|햇빛|파란 하늘|쨍",
    "흐림": r"흐리|흐린|먹구름|잿빛 하늘",
    "비": r"(?<![가-힣])비[가를에는도]|빗|소나기",
    "폭우": r"폭우|장대비|억수",
    "안개": r"안개",
    "눈": r"눈발|눈보라|눈송이|눈이 내|함박눈|눈 덮인|눈밭",
    "센 바람": r"강풍|거센 바람|센 바람|돌풍|바람이 거세",
    "먼지": r"먼지",
    "연기": r"연기(?!금|됐|되|했|하|할|한)|매캐",   # 연기금 · 연기됐다(미룸)는 날씨가 아님
}
SAME = {"비": {"폭우"}, "폭우": {"비"}}
TIMES = {
    "새벽": r"새벽|동틀|여명",
    "한낮": r"한낮|대낮|정오",
    "노을": r"노을|석양|해 질",
    "땅거미": r"땅거미|어스름|해가 진",
    "달밤": r"달빛|달밤|보름달",
    "별밤": r"별빛|별밤|별이 쏟",
}
DOWN = {"X"}  # 하락 쪽 묶음 — 맑음 + 한낮 막음


def season_rank(cid, season):
    s = CARDS[cid][4]
    if s in ("안쪽", season):
        return 0
    return 1 if s in NEAR[season] else 2


def weathers_for(cid):
    w = list(WEATHER)
    if CARDS[cid][4] == "여름":
        w.remove("눈")
    return w


def candidates(key, record):
    """② ④ — 칸마다 후보 4장. 안쪽 카드는 늘 후보(최대 2), 나머지는 오래 안 쓴 것 → 계절 순."""
    g, n, lei = DAYS[key]
    season = SEASON_OF[key]
    pool = [c for c in CARDS if c[0] == g]
    order = lambda c: (record.get(c, {}).get("i", -1), season_rank(c, season), c)  # noqa: E731
    slots, taken = [], set()
    for i in range(1, n + 1):
        if i in lei:
            base = [c for c in pool if c in LEISURE]
        elif i == 1 or g == "X":
            base = [c for c in pool if c not in LEISURE]
        else:
            base = pool
        base = sorted((c for c in base if c not in taken), key=order)
        inner = [c for c in base if CARDS[c][4] == "안쪽"][:2]
        rest = [c for c in base if c not in inner]
        pick = sorted(inner + rest[:4 - len(inner)], key=order)
        if len(pick) < 3:
            print(f"  ⑤ {key} 칸{i} 후보 {len(pick)}장 — 이웃 묶음 빌리기 필요", flush=True)
        slots.append(pick)
        if g != "X":  # 상승 쪽은 칸마다 다른 카드를 보이게(절정은 카드가 적어 칸끼리 공유)
            taken |= set(pick)
    return {"group": {"X": "절정의 전투(급락)", "F": "축제(급등)", "J": "기쁨(상승)"}[g], "slots": slots, "leisure": lei}


WEATHER_LINE_OLD = "날씨(weather: 맑음 · 흐림 · 비 · 눈 · 안개 중 하나)와 밤낮(time: 낮 · 노을 · 밤 중 하나)을 고른다."


def prompt(key, record):
    p = D4.prompt(key)
    c = D4.CANDS[key]
    rules = [f"날씨(weather)와 밤낮(time)을 고른다. 밤낮 = {' · '.join(TIMES)} 중 하나."]
    for i, s in enumerate(c["slots"]):
        for cid in s:
            extra = []
            w = weathers_for(cid)
            extra.append("날씨 = " + " · ".join(w))
            if cid in NIGHT_ONLY:
                extra.append("밤낮은 " + " · ".join(NIGHT_ONLY[cid]) + "만")
            if cid[:1] in DOWN:   # 12-11: 그날 묶음이 아니라 카드 묶음으로(빌린 치열 카드도 막음 — pick_cards.options 와 같은 기준)
                extra.append("맑음 + 한낮 조합은 쓰지 않음")
            last = record.get(cid)
            if last:
                extra.append(f"지난번 이 카드의 {last['w']} + {last['t']} 조합은 쓰지 않음")
            rules.append(f"     · {cid}: " + " / ".join(extra))
    assert WEATHER_LINE_OLD in p
    return p.replace(WEATHER_LINE_OLD, "\n".join(rules).replace("\n", "\n", 1))


def weather_checks(key, raw, v, info, record):
    """③ — 4차 날씨 · 밤낮 검사를 9 · 6 목록으로 바꾼 것 + 계절 · 세기 · 지난번 조합."""
    out = []
    for i, c in enumerate(v["cuts"]):
        rc = raw.get(f"cut{i + 1}") if isinstance(raw.get(f"cut{i + 1}"), dict) else {}
        cid = (rc.get("card") or "").strip().upper()[:3]
        if cid not in CARDS:
            continue
        text = c.get("text") or ""
        for a in info["added"]:
            text = text.replace(a, "")
        for a in CARDS[cid][2:3]:  # 카드 행동에 든 말(흙먼지 · 물보라)은 날씨로 치지 않음
            for word in re.findall(r"흙먼지|먼지|연기|물보라", a):
                text = text.replace(word, "")
        w, t = (rc.get("weather") or "").strip(), (rc.get("time") or "").strip()
        n = i + 1
        bad_w = [x for x, rx in WEATHER.items() if x != w and x not in SAME.get(w, ()) and re.search(rx, text)]
        out.append((n, "날씨가 목록 안 · 글과 같음", w in weathers_for(cid) and not bad_w,
                    f"고름 {w or '없음'}" + (" (목록 밖)" if w not in weathers_for(cid) else "") + (f" · 글에 {', '.join(bad_w)}" if bad_w else "")))
        ok_t = t in NIGHT_ONLY.get(cid, TIMES)
        bad_t = [x for x, rx in TIMES.items() if x != t and re.search(rx, text)]
        out.append((n, "밤낮이 목록 안 · 글과 같음", ok_t and not bad_t,
                    f"고름 {t or '없음'}" + ("" if ok_t else " (목록 밖)") + (f" · 글에 {', '.join(bad_t)}" if bad_t else "")))
        if cid[:1] in DOWN:
            out.append((n, "하락 쪽 카드 맑음 + 한낮 아님", not (w == "맑음" and t == "한낮"), f"{w} + {t}"))
        last = record.get(cid)
        if last:
            out.append((n, "그 카드 지난번과 다른 조합", (w, t) != (last["w"], last["t"]), f"지난번 {last['w']} + {last['t']}"))
    return out


_REC = {}  # 지금 쓰는 편의 사용 기록(검사가 읽음)


def all_checks(key, raw):
    v, info, r = _all_checks4(key, raw)
    r = [x for x in r if x[1] not in ("날씨 말이 고른 날씨와 같음", "밤낮 말이 고른 밤낮과 같음")]
    return v, info, r + weather_checks(key, raw, v, info, _REC)


_all_checks4 = D4.all_checks


def use(D4mod):
    """4차 모듈이 5차 카드 · 검사를 쓰게."""
    D4mod.CARDS = CARDS
    D4mod.all_checks = all_checks


def run():
    D1.load_keys()
    import llm_chain as LC
    LC.CHAINS["diary-test5"] = D4.WRITERS
    pool = LC.LLMPool("diary-test5", label="diary-test5", quiet=True)
    use(D4)
    res = {"writers": D4.WRITERS, "runs": D4.RUNS, "days": {}}
    for r in range(D4.RUNS):
        for w in D4.WRITERS:
            record = {}  # ④ 쓰는 모델 · 회차마다 사용 기록 하나, 날짜 순으로 이어 씀
            for i, key in enumerate(ORDER):
                D4.CANDS[key] = candidates(key, record)
                _REC.clear()
                _REC.update(record)
                p = prompt(key, record)
                orig = D4.prompt
                D4.prompt = lambda k, _p=p: _p  # one_run 이 이 프롬프트를 쓰게
                try:
                    out = D4.one_run(pool, key, w)
                finally:
                    D4.prompt = orig
                out["cands"] = D4.CANDS[key]
                out["record_before"] = dict(record)
                last = next((t for t in reversed(out["tries"]) if t.get("raw")), None)
                for n in range(1, DAYS[key][1] + 1):
                    rc = (last or {}).get("raw", {}).get(f"cut{n}") if last else None
                    if isinstance(rc, dict) and (rc.get("card") or "")[:3].upper() in CARDS:
                        record[rc["card"][:3].upper()] = {"i": i * 10 + n, "w": rc.get("weather"), "t": rc.get("time"), "day": key}
                d = res["days"].setdefault(key, {"names": D4.names_in(key), "out": {}})
                d["out"].setdefault(w, []).append(out)
                json.dump(res, open(os.path.join(T, "results5.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(LC.usage_line())


def page():
    import build_plans as BP
    use(D4)
    res = json.load(open(os.path.join(T, "results5.json"), encoding="utf-8"))
    tabs, days = [], []
    stat = {w: {"pass": 0, "first": 0, "n": 0, "writes": 0} for w in res["writers"]}
    for d in BP.DAYS:
        k = d["key"]
        if k not in res["days"]:
            continue
        day = res["days"][k]
        tabs.append(f'<button data-day="{k}">{d["tab"]}</button>')
        cols = [f'<div class="col goal"><span class="tag">목표 글(Claude · 카드 쓰기 전 글)</span>{D1.piece(D1.target(k))}</div>']
        for w in res["writers"]:
            blocks = []
            for i, run in enumerate(day["out"].get(w) or []):
                D4.CANDS[k] = run["cands"]
                _REC.clear()
                _REC.update(run["record_before"])
                s = stat[w]
                s["n"] += 1
                s["writes"] += run["writes"]
                tries = run["tries"]
                last = next((t for t in reversed(tries) if t.get("raw")), None)
                if not last:
                    blocks.append(f"<div class='run'><b>{i + 1}번째 · <span class='fail'>빈 응답</span></b></div>")
                    continue
                v, info, ch = all_checks(k, last["raw"])
                fails = [(cc, a, x) for cc, a, y, x in ch if not y]
                ok = not fails
                s["pass"] += ok
                s["first"] += bool(tries[0].get("raw") and not [1 for _, _, y, _ in all_checks(k, tries[0]["raw"])[2] if not y])
                hist = " → ".join("빈 응답" if not t.get("raw") else ("통과" if not t["fails"] else f"걸림 {len(t['fails'])}") for t in tries)
                cand = " / ".join(f"칸{n + 1}: " + " · ".join(f"{x} {html.escape(CARDS[x][1])}" for x in sl) for n, sl in enumerate(run["cands"]["slots"]))
                used = ", ".join(f"{c}({r['day']})" for c, r in run["record_before"].items()) or "없음"
                fl = "".join(f"<li class='n'>✗ {('cut' + str(cc) + ' ') if cc else ''}{html.escape(a)} — {html.escape(str(x))}</li>" for cc, a, x in fails)
                blocks.append(f'<div class="run"><b>{i + 1}번째 · <span class="{"pass" if ok else "fail"}">{"통과" if ok else "끝내 못 통과"}</span></b>'
                              f'<div class="tries">쓰기 {run["writes"]}번: {html.escape(hist)}</div>'
                              f'<details class="mat"><summary>후보 · 앞서 쓴 카드</summary><p>{cand}</p><p>앞서 쓴 카드: {html.escape(used)}</p></details>'
                              f'{D4.piece4(k, last["raw"], v, info)}<ul class="chk">{fl or "<li class=y>✓ 검사 전부 통과</li>"}</ul></div>')
            cols.append(f'<div class="col"><span class="tag">{D1.NAMES[w]}</span>{"".join(blocks)}</div>')
        mat = (f"<details class='mat'><summary>재료 · 그날의 종목</summary><p>그날의 종목: {html.escape(' · '.join(day['names']))}</p>"
               f"<p>{html.escape(D3.material_text(D3.material(k))).replace(chr(10), '<br>')}</p></details>")
        days.append(f'<div class="day" id="d{k}">{mat}<div class="cols">{"".join(cols)}</div></div>')
    rows = "".join(f"<tr><td>{D1.NAMES[w]}</td><td>{s['first']}/{s['n']}</td><td>{s['pass']}/{s['n']}</td><td>{s['writes'] / max(s['n'], 1):.1f}번</td></tr>"
                   for w, s in stat.items())
    first = BP.DAYS[0]["key"]
    js = ("function show(k){document.querySelectorAll('.day').forEach(function(d){d.classList.toggle('on',d.id==='d'+k)});"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.classList.toggle('on',b.dataset.day===k)})}"
          "document.querySelectorAll('.tabs button').forEach(function(b){b.onclick=function(){show(b.dataset.day)}});"
          f"show('{first}');")
    out = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>전장 일지 자동화 5차 시험</title><style>{D4.CSS}</style></head><body><div class="wrap">
<h1>전장 일지 자동화 5차 시험 — 카드 고르며 쓰기 + 삽화 창 조건 다섯</h1>
<table class="sumt"><tr><th>쓰는 모델</th><th>첫 번에 통과</th><th>걸린 칸 다시 써서 통과</th><th>평균 쓰기 횟수</th></tr>{rows}</table>
<div class="tabs">{"".join(tabs)}</div>{"".join(days)}
<p class="cap">목업 — 편마다 모델마다 두 번, 날짜 순으로 사용 기록을 이어 씀(오래 안 쓴 카드부터 후보). 날씨 9 · 밤낮 6, 크게 진 날 맑음 + 한낮 막음, 그 카드 지난번 조합 막음.
점선 상자 = 고른 카드 · 날씨 · 밤낮(그림은 안 그림). <span class="add">노란 바탕</span> = 코드가 붙인 문장.</p>
</div><script>{js}</script></body></html>"""
    open(os.path.join(HERE, "output", "mock_diary_test5.html"), "w", encoding="utf-8").write(out)
    print(re.sub(r"<[^>]+>", " ", rows))


if __name__ == "__main__":
    if "--cands" in sys.argv:
        use(D4)
        rec = {}
        for k in ORDER:
            D4.CANDS[k] = candidates(k, rec)
            print(k, D4.CANDS[k])
        print(prompt("1123", {"X01": {"i": 1, "w": "비", "t": "한낮", "day": "가정"}})[1500:3300])
        sys.exit()
    if "--page" not in sys.argv:
        run()
    page()
