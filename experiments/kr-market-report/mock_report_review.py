"""목업 — 한국 증시 리포트 선별표(A · B · C) 반영안 (비공개 기획/사이트-개선-방안.md 7-1).

바탕 = 블로그에 발행된 최신 한국 증시 리포트 본문(그대로 받음). 그 위에 선별표대로
C 를 빼고 · B 를 작게 · 빠진 A 를 더하고 · 오류를 고친 화면 → output/mock_report_review.html.
맨 위 보라 상자 = 바뀐 것 목록(목업에서만). 읽기만 · 쓰기 · AI 0.
    python experiments/kr-market-report/mock_report_review.py --flows <kr-state flows.json> [--url 발행 주소]
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [EXP, HERE, os.path.join(EXP, "kr-stocks")]
import design_kit as dk  # noqa: E402

BLOG = "https://www.newfact.app"
LABEL = "한국 증시 리포트"
DONE = []   # 바뀐 것 — 맨 위 상자


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def latest_url():
    feed = json.loads(get(f"{BLOG}/feeds/posts/default/-/{urllib.parse.quote(LABEL)}?alt=json&max-results=1"))
    e = feed["feed"]["entry"][0]
    return next(lk["href"] for lk in e["link"] if lk["rel"] == "alternate")


def balanced(t, i, tag):
    d = 0
    for x in re.finditer(rf"<(/?){tag}\b[^>]*>", t[i:]):
        d += -1 if x.group(1) else 1
        if d == 0:
            return i, i + x.end()
    raise SystemExit(f"{tag} 짝 없음")


def chain(t, pos):
    """pos 를 감싼 요소들 [(시작, 끝, 태그, 여는 태그)] — 안쪽부터."""
    stack = []
    for m in re.finditer(r"<(/?)(div|span|li|ul|details|summary|h2|a|p)\b[^>]*>", t[:pos]):
        if m.group(1):
            if stack:
                stack.pop()
        else:
            stack.append((m.start(), m.group(2), m.group(0)))
    out = []
    for st, tag, op in reversed(stack):
        a, b = balanced(t, st, tag)
        out.append((a, b, tag, op))
    return out


def plain(h):
    import html as H
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", "", h))).strip()


def ent(s):
    return s.replace("·", "&#183;").replace("−", "&#8722;").replace("→", "&#8594;")


class Page:
    def __init__(self, t):
        self.t = t

    def find(self, text, start=0):
        for v in (text, ent(text)):   # 발행본은 가운뎃점 · 화살표를 엔티티로 적는다
            i = self.t.find(v, start)
            if i >= 0:
                return i
        raise SystemExit(f"못 찾음: {text}")

    def card(self, title):
        """제목(태그를 걷어 낸 글자)으로 시작하는 카드(바깥 div — 모서리 10 · 안쪽 18 14) 자리. 제목 끝 낱말은 줄바꿈 방지 span 으로 감싸여 있다."""
        for m in re.finditer(r'<div style="background:[^"]*border-radius:10px;padding:18px 14px;', self.t):
            a, b = balanced(self.t, m.start(), "div")
            if plain(self.t[a:a + 4000]).startswith(title):
                return a, b
        raise SystemExit(f"카드 없음: {title}")

    def cut(self, a, b):
        self.t = self.t[:a] + self.t[b:]

    def drop_card(self, title, why):
        self.cut(*self.card(title))
        DONE.append(f"뺌 · {title.rstrip('?')}? — {why}")

    def drop_in(self, text, tag, why=None, start_at=None):
        """text 를 감싼 가장 안쪽 tag 를 뺀다."""
        i = self.find(text, self.find(start_at) if start_at else 0)
        for a, b, tg, _op in chain(self.t, i):
            if tg == tag:
                self.cut(a, b)
                if why:
                    DONE.append(why)
                return
        raise SystemExit(f"{tag} 없음: {text}")

    def drop_rows(self, card_title, starts, why):
        """카드 안 근거 줄(li 또는 줄 span) 가운데 글자가 starts 로 시작하는 것."""
        a, b = self.card(card_title)
        part = self.t[a:b]
        for s in starts:   # s = (줄 첫 낱말, 줄 전체가 시작하는 글자)
            head, full = s if isinstance(s, tuple) else (s, s)
            hit = None
            for mm in re.finditer(re.escape(head) + "|" + re.escape(ent(head)), part):
                for x, y, tg, _op in chain(part, mm.start()):
                    if tg in ("li", "span") and plain(part[x:y]).startswith(full) and y - x < 3000:
                        hit = (x, y)
                        break
                if hit:
                    break
            if not hit:
                raise SystemExit(f"줄 못 찾음: {full}")
            part = part[:hit[0]] + part[hit[1]:]
        self.t = self.t[:a] + part + self.t[b:]
        DONE.append(why)

    def sub(self, old, new, why=None, count=1, within=None):
        a, b = self.card(within) if within else (0, len(self.t))
        part = self.t[a:b]
        if part.count(old) < 1 and part.count(ent(old)) > 0:
            old, new = ent(old), ent(new)
        n = part.count(old)
        if n < 1 or (count and n != count):
            raise SystemExit(f"바꿀 글 {n}곳: {old[:40]}")
        self.t = self.t[:a] + part.replace(old, new) + self.t[b:]
        if why:
            DONE.append(why)


def money_card(flows_path):
    import importlib.util
    import analyze_kr
    spec = importlib.util.spec_from_file_location("kr_report_main", os.path.join(HERE, "main.py"))   # 다른 폴더 main.py 와 섞이지 않게 경로로
    KM = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(KM)
    flows = json.load(open(flows_path, encoding="utf-8"))
    mn = analyze_kr.money_state(flows)
    return KM.money_card({"money": mn}) if mn else ""


def body_of(html):
    i = html.find("class='post-body")
    i = html.rfind("<div", 0, i)
    a, b = balanced(html, i, "div")
    inner = html[a:b]
    return inner[inner.find(">") + 1:-len("</div>")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--flows", required=True)
    ap.add_argument("--url", default="")
    a = ap.parse_args()
    url = a.url or latest_url()
    P = Page(body_of(get(url)))
    t0 = plain(P.t)
    m = re.search(r"1년 최고가보다 ([\d.]+)% 아래", t0)
    regime = re.search(r"한국 증시 분위기는\?\??\s*(\S+)", t0)
    fdate = re.search(r"외국인은 (\d+월 \d+일) 유가증권시장", t0).group(1)

    # ---- 맨 위
    for _ in range(t0.count("최근 5일 ")):
        P.drop_in("최근 5일 <b", "span")
    DONE.append("뺌 · 지수 띠 `최근 5일 ↓↑` 화살표 — 5일 값과 겹침")
    i = P.find("시가 갭</span>")
    for x, y, tg, op in chain(P.t, i):
        if tg == "div" and op.startswith('<div data-cards="1"'):
            P.cut(x, y)
            break
    DONE.append("뺌 · 시가 갭 · 장중 · 종가 막대 — 첫 문장 값을 그래프로 겹침")
    j = P.find("코스피는 ", P.find("data-home-summary"))
    x, y = [(x, y) for x, y, tg, _ in chain(P.t, j) if tg == "div"][0]
    old = P.t[x:y]
    sect = re.search(r"업종 가운데 가장 강한 쪽은.*?였습니다\.", old, re.S).group(0)
    new_txt = (f"코스피는 1년 최고가보다 <b>{m.group(1)}% 아래</b>로, '{regime.group(1)}' 자리입니다. " if m and regime else "") + sect
    P.t = P.t[:x] + re.sub(r">.*</div>$", ">" + new_txt + "</div>", old, flags=re.S) + P.t[y:]
    DONE.append("더함 · 맨 위 문단에 큰 흐름 자리(1년 최고가 대비 · 분위기) — 빠진 A · 지수 값 다시 말하기 · 시총 상위 10 문장은 뺌")
    k = P.find("시가는 ")
    seg = re.search(r"시가는 .*?움직였습니다\.", P.t[k:k + 1500], re.S).group(0)
    small = plain(seg).replace("시가는 ", "시가 ").replace("로 열렸고 장중(시가 → 종가)에는 ", " · 장중 ").replace(" 움직였습니다.", "")
    pa, pb = [(x, y) for x, y, tg, _ in chain(P.t, k) if tg in ("p", "div")][0]   # 첫 문장 문단
    para = P.t[pa:pb].replace(seg, "", 1)
    close = para.rfind("</")
    para = para[:close] + f'<span style="display:block;font-size:13px;line-height:19px;color:#6B7280;margin-top:2px;">{small}</span>' + para[close:]
    P.t = P.t[:pa] + para + P.t[pb:]
    DONE.append("작게 · 첫 문장 안 시가 · 장중 나눔 → 아래 작은 회색 한 줄")

    # ---- 오늘 탭
    P.drop_card("왜 이렇게", "오늘 시가 갭이 흔한 크기(지난 1년 211번) — 시가 갭이 큰 날만")
    P.sub(">오늘<", f">{fdate}<", within="한국 증시 분위기는", count=0)
    P.sub("외국인 유가증권", f"외국인 유가증권 ({fdate})", within="한국 증시 분위기는", count=0)
    P.sub("외국인 코스닥", f"외국인 코스닥 ({fdate})", within="한국 증시 분위기는", count=0)
    DONE.append(f"고침 · 오늘 탭 거래대금 · 외국인 = {fdate} 값인데 `오늘` 로 — 날짜를 붙임(한국은행 일별이 하루 늦음)")
    P.drop_card("지수 기술지표의", "전문가 용어 · 검증 안 됨")

    # ---- 뉴스 탭
    P.drop_in("오늘 76건" if "오늘 76건" in P.t else "최근 7일 ", "details", "뺌 · 뉴스 분류 · 긍정 · 부정 비율 — 독자 질문 아님 · 검증 안 됨")
    for s, why in (("국민은행 여자농구", "제목 ↔ 내용 어긋남(태국 해군)"), ("금통위 금리 인상 및 성장률 상향", "제목 ↔ 내용 어긋남(서울시 재개발)"),
                   ("출생아 수 증가", "오늘 시장과 무관"), ("해외 카드 사용액", "오늘 시장과 무관")):
        if s in P.t:
            P.drop_in(s, "li", f"뺌 · 사실 줄 `{s}` — {why}")
    P.t, n2 = re.subn(r'&#(9650|9660);(\s*<span style="color:#[0-9a-f]+;white-space:nowrap;"><span data-tri="1")', r"\2", P.t)   # 문장 속 ▲ + 색 처리 ▲ = 두 번
    if n2:
        DONE.append(f"고침 · 뉴스 글 줄 `▲▲34.5%` 세모 두 번 ({n2}곳) — 원문 ▲ 에 등락 색 처리가 또 붙음")

    # ---- 종목 탭
    P.drop_card("급락한 날 버틴", "오늘 변화 아님(이틀 전 급락일 기준)")

    # ---- 수급 탭
    mc = money_card(a.flows)
    if mc:
        h = P.find('data-tab="수급"')
        g = P.find('<div data-cards="1" data-grid="cards"', h)
        gi = P.t.find(">", g) + 1
        P.t = P.t[:gi] + mc + P.t[gi:]
        DONE.append("더함 · 수급 탭 맨 위 `증시에서 돈이 빠져나가나?` (11-30 15:50 부터 발행 — 이미 main)")
    P.sub("원어치를 더 팔습니다", "원어치를 팔았습니다", "고침 · `더 팔습니다` 글자")
    P.t = re.sub(r"\s*개인 비중은 12개월 [^<]*?읽히곤 합니다\.", "", P.t, count=1)
    DONE.append("뺌 · `개인 비중이 높아지면 과열로 읽히곤 합니다` — 일반론")
    P.drop_card("빚투 · 대기", "맨 위 `증시에서 돈이 빠져나가나?` 와 재료 겹침")
    P.drop_card("개인은 살 돈이", "가계 분기 통계 — 오늘 변화와 무관")

    # ---- 시장 탭
    P.drop_card("시장은 얼마나 뜨겁나", "오늘 탭 거래대금과 겹침 · 뉴스심리지수 = 실험 통계")
    P.t = P.t.replace(" 금리가 내리면 돈을 빌리는 비용이 줄어드는 쪽입니다.", "", 1)
    P.drop_rows("금리 · 환율은", ["신용이 낮은 기업의 회사채", ("회사채 AA−", "회사채 AA−오늘"), ("회사채 BBB−", "회사채 BBB−오늘"), ("원/100엔", "원/100엔오늘"), ("원/위안", "원/위안오늘")],
                "뺌 · 금리 · 환율 카드 일반론 문장 · BBB 금리 차이 · 회사채 · 엔 · 위안 줄")
    try:
        P.drop_in("회사채 BBB− 와 국고채 3년 금리 차이", "li")
    except SystemExit:
        pass
    P.drop_rows("코스피는 비싼가", ["상장주식 회전율", "일드갭"], "뺌 · 일드갭 · 회전율 줄 — 전문가 용어")
    P.sub("오늘 &#9650;0.33%", f"{fdate} &#9650;0.33%", "고침 · 시가총액 `오늘` → 날짜(하루 늦은 값)", count=0) if "오늘 &#9650;0.33%" in P.t else None
    P.drop_card("파생 시장", "월별 · 전문가 용어")
    P.drop_card("경제 지표는", "개수 세기 · 오늘 변화와 무관")

    # ---- 일정 탭
    P.sub("보통 날", "최근 1년 전체 거래일", "고침 · 일정 카드 대조군 `보통 날` → `최근 1년 전체 거래일`(252거래일 하루 움직임 가운데 값, 헌법 제1조 6항)", count=0, within="다가오는 시장 일정")

    # ---- 봉차트 기호 (main candle_chart.js \u 이스케이프와 같게 — Blogger 가 스크립트 안 − ▲ ▼ 를 &#…; 로 바꿔 `(&#8722;31.46%)` 로 보이던 것)
    n3 = 0
    for o, nw in (("'&#8722;'", "'\\u2212'"), ("'&#9650;'", "'\\u25B2'"), ("'&#9660;'", "'\\u25BC'")):
        n3 += P.t.count(o)
        P.t = P.t.replace(o, nw)
    if n3:
        DONE.append("고침 · 봉차트 최고 · 최저 글자 `(&#8722;31.46%)` 깨짐 → `(−31.46%)` (모든 봉차트 공통)")

    # ---- 함께 보는 페이지 (main 4f20c9c4 와 같게)
    P.t = P.t.replace("한국 시가총액 상위 10개 종목 주가", "한국 종목 모아보기").replace("미국 시가총액 상위 10개 종목 주가", "미국 종목 모아보기")

    box = ('<div style="margin:0 0 20px;padding:14px 16px;border:2px solid #7C3AED;border-radius:10px;font-size:15px;line-height:23px;color:#111;">'
           '<b style="color:#7C3AED;">목업에서만 — 선별표 반영안</b> '
           f'<span style="color:#6B7280;">(바탕 = 발행본 <a href="{url}">{url.rsplit("/", 1)[-1]}</a>)</span>'
           '<ol style="margin:8px 0 0;padding-left:20px;">' + "".join(f"<li>{dk.esc(d)}</li>" for d in DONE) + "</ol></div>")
    out = os.path.join(HERE, "output", "mock_report_review.html")
    print(dk.write_mock(box + P.t, out, "한국 증시 리포트 — 선별표 반영안"), f"· 바뀐 것 {len(DONE)}")


if __name__ == "__main__":
    main()
