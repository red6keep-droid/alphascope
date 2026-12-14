"""`MY` 페이지 목업 — 하단 고정 메뉴 다섯째 칸(인물 발언 자리) `MY`.

    python experiments/my-stocks/mock_my_page.py   → output/mock_my-page.html · mock_my-page-empty.html (목업 서버 `my-stocks` 묶음)

사용자가 MY 를 열며 묻는 것(자주 묻는 순서) — 비공개 기획 `doc/기획/MY-페이지-기획.md` 1 · 2절:
  ① 내 종목, 전날보다 얼마나 상승 · 하락했나?   → 맨 위 큰 숫자 = 하루 변동(원 · %), 작게 총 평가 금액 · 총 수익률
  ② 그중 어느 종목이 움직였나?                 → 종목마다 한 줄 = 이름 · 하루 등락(5줄 펼침 + 나머지 접기)
  ③ 관심 종목은?                               → 같은 꼴 한 줄씩(5줄 펼침 + 나머지 접기)
  ④ 내가 적은 전망은 어떻게 됐나?              → 내 전망 카드(회원) · 권유 말풍선(로그인 안 함)
  ⑤ 설정 · 옮기기 · 로그아웃                    → 가끔 = 맨 아래 작은 회색 글자 목록. 큰 버튼 · 구획 제목 없음
  누구로 로그인했나 = 맨 위 작은 한 줄(회원만).
저장은 전부 이 브라우저 — 로그인 없이 누구나. 가격 = 검색 색인 종가(하루 등락 chg), 보유 · 관심 종목은 예시 값. 인터넷 · AI 0.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.path.insert(0, HERE)
import design_kit as dk  # noqa: E402
import mock_my_stocks as MS  # noqa: E402  — 예시 보유 · 금액 꼴 · 증감 색 · 빈 카드 · 구글 로고 재사용
sys.path.insert(0, os.path.join(EXP, "home-split"))
import mock_menu as MM  # noqa: E402  — 헤더 · 전체 메뉴(서랍) 마크업 = 확정된 전체 메뉴 목업과 같은 것

OUT = os.path.join(HERE, "output")
LABEL = "MY"
HOLD_PAGE = "mock_my-stocks.html"   # 보유 종목 페이지
HOLD_EMPTY = "mock_my-stocks-empty.html"
WATCH_PAGE = "../../stock-lists/output/mock_stock-lists-live-us.html"   # 종목 탭 (관심 탭)
FC = "../../my-forecast/output/"   # 전망 시나리오 목업 — 내 기록 화면 · 등급 아이콘 · 하락이 그림
SHOW = 5   # 목록은 전부 싣고 5줄 펼침 + 나머지 접기(상한으로 버리지 않기)

ICON_MY = "<circle cx='12' cy='8.5' r='3.5'/><path d='M5 19.5c.9-3.3 3.6-5 7-5s6.1 1.7 7 5'/>"   # 하단 메뉴 MY = 사람 모양
CHEV = ('<svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="#9CA3AF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none;">'
        '<path d="M6 3.5l4.5 4.5L6 12.5"/></svg>')
esc = MS.esc
GRAY = dk.NOTE


def tabbar():
    """테마(index.html) 하단 고정 메뉴를 가져와 다섯째 칸 `인물 발언` → `MY`(지금 칸). 링크는 같은 화면의 목업으로."""
    t = open(os.path.join(EXP, "..", "index.html"), encoding="utf-8").read()
    i = t.index("<nav aria-label='주요 페이지' class='as-tabbar'>")
    nav = t[i:t.index("</nav>", i) + 6]
    for k, h in (("home", "../../home-split/output/mock_menu_home_us.html"), ("report", "../../kr-market-report/output/kr_report_mock.html"),
                 ("stock", WATCH_PAGE), ("forecast", "../../issue_store/output/mock_forecast-list-eh.html")):
        nav = re.sub(rf"(<a data-tab='{k}' href=')[^']*'", rf"\g<1>{h}'", nav)
    my = ("<a data-tab='my' href='mock_my-page.html' class='on' aria-current='page'><svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' "
          f"stroke-linecap='round' stroke-linejoin='round' aria-hidden='true' stroke-width='2.2'>{ICON_MY}</svg><span>MY</span></a>")
    return re.sub(r"<a data-tab='people'.*?</a>", my, nav, flags=re.S)


def krw(s, v):
    return v * MS.FX if s["m"] == "us" else v


def day_label(held):
    d = max(s["p"]["d"] for s, _, _ in held)
    return f'{d[5:7].lstrip("0")}월 {d[8:].lstrip("0")}일 종가'


def head_line(title, href, right=""):
    """구획 머리 줄 = 굵은 이름 왼쪽 · 회색 보조 + › 오른쪽, 줄 전체가 링크."""
    return (f'<a href="{href}" style="display:flex;justify-content:space-between;align-items:center;gap:12px;margin:28px 0 8px;padding-left:{dk.ALIGN_PX}px;color:inherit;text-decoration:none;">'
            f'<span style="font-size:18px;line-height:28px;font-weight:700;color:#111;">{title}</span>'
            f'<span style="display:flex;align-items:center;gap:4px;font-size:{dk.TINY};color:{GRAY};white-space:nowrap;">{right}{CHEV}</span></a>')


def summary(held):
    """① 맨 위 = 보유 종목 하루 변동. 큰 숫자 = 전날 종가 대비 원 · %, 아래 작게 총 평가 금액 · 총 수익률. 카드 색 = 하루 방향."""
    val = sum(krw(s, q * s["p"]["c"]) for s, q, a in held)
    prev = sum(krw(s, q * s["p"]["c"] / (1 + (s["p"]["chg"] or 0) / 100)) for s, q, a in held)
    cost = sum(krw(s, q * a) for s, q, a in held)
    day, gain = val - prev, val - cost
    kind = "positive" if day > 0 else "negative" if day < 0 else "neutral"
    body = (f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;">'
            f'<span style="font-size:16px;line-height:24px;color:#333;">전날보다</span>'
            f'<span style="font-size:{dk.TINY};color:{GRAY};">{day_label(held)}</span></div>'
            f'<div style="margin:2px 0 0;font-size:26px;line-height:34px;font-weight:800;">{MS.updown(day, MS.won_html(day, 26), 26, tri=False)}'
            f'<span style="margin-left:10px;font-size:20px;">{MS.updown(day, f"{abs(day / prev * 100):.1f}%", 20)}</span></div>'
            f'<div style="margin:8px 0 0;font-size:15px;line-height:22px;color:#333;">평가 금액 {MS.won_html(val, 15)}'
            f'<span style="color:#CBD5E1;margin:0 6px;">|</span>총 수익률 {MS.updown(gain, f"{abs(gain / cost * 100):.1f}%", 15)}</div>')
    return f'<a href="{HOLD_PAGE}" style="display:block;color:inherit;text-decoration:none;">{dk.cards(dk.dcard(body, kind))}</a>'


def rows(stocks, href_of):
    """② ③ 종목 한 줄 = 로고 · 이름 · 하루 등락. 5줄 펼침, 나머지는 `n개 더 보기`로 접힘."""
    def one(i, s):
        chg = s["p"]["chg"] or 0
        return (f'<a href="{href_of(s)}" style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 12px;'
                f'{"" if i == 0 else "border-top:1px solid #F1F5F9;"}color:inherit;text-decoration:none;">'
                f'<span style="display:flex;align-items:center;min-width:0;">{dk.ticker_logo(s["s"], 22).replace("vertical-align:-4px;", "vertical-align:0;")}'
                f'<span style="font-size:16px;line-height:24px;font-weight:700;color:#111;white-space:nowrap;">{esc(s["n"])}</span></span>'
                f'<span style="font-size:16px;line-height:24px;">{MS.updown(chg, f"{abs(chg):.1f}%", 16)}</span></a>')
    head = "".join(one(i, s) for i, s in enumerate(stocks[:SHOW]))
    rest = stocks[SHOW:]
    more = ""
    if rest:
        more = (f'<details style="border-top:1px solid #F1F5F9;"><summary style="list-style:none;cursor:pointer;padding:10px 12px;text-align:center;font-size:{dk.TINY};color:{GRAY};">'
                f'{len(rest)}개 더 보기</summary>' + "".join(one(1, s) for s in rest) + '</details>')
    return f'<div style="background:#fff;border:1px solid #E2E8F0;border-radius:8px;overflow:hidden;">{head}{more}</div>'


def fc_card():
    """④ 회원 = 내 전망: 등급 · 올린 수 · 결과 기다리는 수 → 내 기록 · 성적표. 자료 = 회원 기록 파일(캐시)."""
    grade = (f'<span style="display:inline-flex;align-items:center;gap:4px;font-size:15px;color:#111;font-weight:700;">신인 작가'
             f'<img src="{FC}grade/g2.png" alt="" width="20" height="20" style="display:block;width:20px;height:20px;"></span>')
    return (head_line("내 전망", FC + "mock_myfc_mine.html", grade)
            + f'<p style="margin:0;padding-left:{dk.ALIGN_PX}px;font-size:15px;line-height:22px;color:#333;">올린 시나리오 12편 · 결과를 기다리는 시나리오 3편</p>')


def fc_invite():
    """④ 로그인 안 함 = 전망 시나리오 기획에서 정한 하락이 권유 말풍선. 누르면 로그인 → 가입 동의."""
    return (f'<a data-mock="1" style="display:flex;align-items:center;gap:10px;margin:28px 0 0;color:inherit;text-decoration:none;cursor:pointer;">'
            f'<img src="{FC}grade/down_thumb.webp" alt="하락이" width="56" height="56" style="flex:none;display:block;width:56px;height:56px;">'
            f'<span style="position:relative;flex:1;min-width:0;padding:10px 14px;border-radius:12px;background:#F1F5F9;color:#111;font-size:16px;line-height:24px;">'
            f'<span style="position:absolute;left:-6px;top:50%;margin-top:-6px;width:12px;height:12px;background:#F1F5F9;transform:rotate(45deg);"></span>'
            f'<span style="position:relative;display:block;">아직 올린 시나리오가 없습니다.</span>'
            f'<span style="position:relative;display:block;font-weight:700;">가볍게 한 편 써 보세요. 처음엔 안 맞는 게 당연합니다.</span></span></a>')


def me_line():
    """누구로 로그인했나 — 맨 위 작은 한 줄(회원만). 누르면 프로필 설정."""
    return (f'<a href="../../comments/output/mock_comments_profile.html" style="display:flex;align-items:center;gap:8px;margin:0 0 12px;padding-left:{dk.ALIGN_PX}px;color:inherit;text-decoration:none;">'
            f'<span style="flex:none;display:flex;align-items:center;justify-content:center;width:28px;height:28px;border-radius:14px;background:#94A3B8;color:#fff;font-size:13px;font-weight:700;">공</span>'
            f'<span style="font-size:16px;line-height:24px;color:#111;">공부하는개미</span>{CHEV}</a>')


def foot(signed):
    """⑤ 가끔 쓰는 것 = 맨 아래 회색 작은 글자 목록. 구획 제목 · 큰 버튼 없음."""
    items = [("홈 첫 화면", '<span data-my-home="1">미국</span>', 'data-my-toggle="1"'),
             ("다른 기기로 옮기기", "", 'href="mock_my-stocks-send.html"')]
    if signed:
        items += [("프로필 설정", "", 'href="../../comments/output/mock_comments_profile.html"'), ("로그아웃", "", 'data-mock="1"')]
    else:
        items += [("로그인", "댓글 · 전망 시나리오 · 옮기기", 'data-mock="1"')]
    items += [("이 브라우저에서 모두 지우기", "", 'data-mock="1"')]
    li = "".join(f'<a {attr} style="display:flex;justify-content:space-between;align-items:center;gap:12px;padding:10px 0 10px {dk.ALIGN_PX}px;'
                 f'{"" if i == 0 else "border-top:1px solid #F1F5F9;"}color:{GRAY};text-decoration:none;cursor:pointer;font-size:{dk.TINY};line-height:{dk.LH_TINY};">'
                 f'<span>{n}</span><span style="display:flex;align-items:center;gap:4px;">{v}{CHEV}</span></a>'
                 for i, (n, v, attr) in enumerate(items))
    return f'<div style="margin:40px 0 0;border-top:1px solid #E2E8F0;">{li}</div>'


def page(held, watch, signed):
    if held:
        top = (summary(held)
               + head_line(f"보유 종목 {len(held)}개", HOLD_PAGE, "수량 · 수익")
               + rows([s for s, _, _ in held], lambda s: s["u"]))
    else:
        top = f'<a href="{HOLD_EMPTY}" style="display:block;color:inherit;text-decoration:none;">' + MS.empty_card(
            "아직 적어 둔 보유 종목이 없습니다", "종목 · 수량 · 평균 매수가를 적으면 전날보다 얼마나 상승 · 하락했는지 매일 종가로 보여 드립니다") + '</a>'
        top += f'<a href="{HOLD_EMPTY}" style="{MS.WHITE_BTN}width:100%;margin:8px 0 0;border-color:#111;">보유 종목 적기</a>'
    w = (head_line(f"관심 종목 {len(watch)}개", WATCH_PAGE, "편집") + rows(watch, lambda s: s["u"])) if watch else head_line("관심 종목", WATCH_PAGE, "없음")
    return (me_line() if signed else "") + top + w + (fc_card() if signed else fc_invite()) + foot(signed)


def header(signed):
    """헤더 + 전체 메뉴 — 목업 틀(write_mock)에는 없어서 끼운다. 실제 블로그와 같이 테마 JS 가
    폰(680 이하)에서 메뉴 버튼을 제목 줄 오른쪽(공유 자리)으로 옮기고, 제목 줄은 스크롤해도 맨 위에 붙어 있다 → 메뉴가 늘 보인다.
    서랍 맨 위 프로필 줄 = MY 로 가는 링크(위쪽 로그인 버튼 → MY 결정과 같게)."""
    home = {"us": "../../home-split/output/mock_menu_home_us.html", "kr": "../../home-split/output/mock_menu_home_kr.html"}
    h = MM.parts("us", home)[4]
    h = re.sub(r'<span class="mk-new">[^<]*</span>', "", h)
    me = (f'<div class="menu-me"><a class="menu-me-btn" href="mock_my-page.html" aria-label="MY" style="text-decoration:none;">'
          + ('<span class="menu-me-pic" style="background:#94A3B8;color:#fff;font-size:13px;font-weight:700;">공</span><span class="menu-me-n">공부하는개미</span>' if signed else
             f'<span class="menu-me-pic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICON_MY}</svg></span><span class="menu-me-n">MY</span>')
          + '</a></div>')
    h = re.sub(r'<div class="menu-me">.*?</div>', lambda m: me, h, count=1, flags=re.S)
    return f"<style>{MM.CSS}</style>" + h


TOGGLE_JS = ("<script>document.querySelectorAll('[data-my-toggle]').forEach(function(a){a.addEventListener('click',function(){"
             "var s=a.querySelector('[data-my-home]');s.textContent=s.textContent==='미국'?'한국':'미국';});});</script>")


def write(body, name, signed):
    path = dk.write_mock(MS.head_label(LABEL) + '<span data-no-share="1" hidden></span>' + dk.align_titles(dk.WRAP_OPEN + body + dk.WRAP_CLOSE),
                         os.path.join(OUT, name), LABEL)
    if path:
        pg = open(path, encoding="utf-8").read()
        pg = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + header(signed), pg, count=1)
        pg = pg.replace("</body>", MS.MOCK_JS + TOGGLE_JS + tabbar() + "</body>", 1)
        open(path, "w", encoding="utf-8").write(pg)
    print(f"[MY] {name}")


def main():
    os.makedirs(OUT, exist_ok=True)
    st = MS.load()
    by_name = {s["n"]: s for s in st.values()}
    held = [(st[k], q, a) for k, (q, a) in MS.HOLD.items() if k in st]
    watch = [by_name[n] for n in MS.WATCH if n in by_name]
    write(page(held, watch, True), "mock_my-page.html", True)       # 적어 둔 뒤 · 로그인함
    write(page([], [], False), "mock_my-page-empty.html", False)     # 처음 온 사람 · 로그인 안 함


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
