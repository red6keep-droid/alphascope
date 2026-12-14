"""`MY` 페이지 목업 — 하단 고정 메뉴 다섯째 칸(인물 발언 자리)을 `MY` 로 바꾸고, 보유 종목 · 관심 종목 · 개인 설정을 한 화면에 모은다.

    python experiments/my-stocks/mock_my_page.py   → output/mock_my-page.html · mock_my-page-empty.html (목업 서버 `my-stocks` 묶음)

화면이 답하는 질문 = "이 사이트에 내가 넣어 둔 것(보유 종목 · 관심 종목 · 설정)을 어디서 보고 바꾸나?"
선별표 = 비공개 기획 `doc/기획/MY-페이지-기획.md` 2절. 요지:
  A  보유 종목 요약(총 평가 금액 · 수익 금액 · 수익률 → 보유 종목 페이지) · 관심 종목(종목 수 → 종목 탭 관심)
     · 내 전망(회원 = 등급 · 올린 수 · 결과 기다리는 수 → 내 기록 / 로그인 안 함 = 하락이 권유 말풍선 → 로그인)
  B  홈 첫 화면(미국 · 한국) · 다른 기기로 옮기기(줄 하나 → 보내기 화면) · 계정(로그인 / 별명 · 프로필 설정 · 로그아웃) · 모두 지우기
  C  최근 본 종목(관심 탭이 이미 보여 줌) · 차트 지표 설정(차트에서) · 홈 화면 추가 안내 · 약관 · 문의(푸터)
  단계 = 블로그에 있는 기능만 보인다 — 내가 쓴 글(댓글 공개 뒤) · 내 전망(전망 공개 뒤) · 지갑 · 알림 · 순위(모의투자 뒤)
저장은 전부 이 브라우저(localStorage) — 로그인 없이 누구나. 인물 발언은 전체 메뉴(서랍)에 그대로 남는다.
가격 = 보유 종목 목업과 같은 검색 색인 종가 · 같은 예시 보유. 인터넷 · AI 0.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.path.insert(0, HERE)
import design_kit as dk  # noqa: E402
import mock_my_stocks as MS  # noqa: E402  — 예시 보유 · 금액 꼴 · 흰 버튼 · 빈 카드 · 구글 로고 재사용

OUT = os.path.join(HERE, "output")
LABEL = "MY"
HOLD_PAGE = "mock_my-stocks.html"   # 보유 종목 페이지 (같은 폴더 목업)
HOLD_EMPTY = "mock_my-stocks-empty.html"
WATCH_PAGE = "../../stock-lists/output/mock_stock-lists-live-us.html"   # 종목 탭 (관심 탭)
WATCH = ["엔비디아", "브로드컴", "TSMC", "애플", "삼성전자", "SK하이닉스", "한화에어로스페이스", "HD현대일렉트릭"]   # 예시 관심 종목

# 하단 메뉴 MY 아이콘 = 사람 모양(모의투자 `내 정보` 목업과 같은 그림)
ICON_MY = "<circle cx='12' cy='8.5' r='3.5'/><path d='M5 19.5c.9-3.3 3.6-5 7-5s6.1 1.7 7 5'/>"
CHEV = ('<svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="#9CA3AF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none;">'
        '<path d="M6 3.5l4.5 4.5L6 12.5"/></svg>')
esc = MS.esc
SMALL = MS.SMALL


def tabbar():
    """테마(index.html)의 하단 고정 메뉴를 그대로 가져와 다섯째 칸 `인물 발언` → `MY`. 링크는 같은 화면의 목업으로, MY 칸이 지금 칸."""
    t = open(os.path.join(EXP, "..", "index.html"), encoding="utf-8").read()
    i = t.index("<nav aria-label='주요 페이지' class='as-tabbar'>")
    nav = t[i:t.index("</nav>", i) + 6]
    for k, h in (("home", "../../home-split/output/mock_menu_home_us.html"), ("report", "../../kr-market-report/output/kr_report_mock.html"),
                 ("stock", WATCH_PAGE), ("forecast", "../../issue_store/output/mock_forecast-list-eh.html")):
        nav = re.sub(rf"(<a data-tab='{k}' href=')[^']*'", rf"\g<1>{h}'", nav)
    my = ("<a data-tab='my' href='mock_my-page.html' class='on' aria-current='page'><svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' "
          f"stroke-linecap='round' stroke-linejoin='round' aria-hidden='true' stroke-width='2.2'>{ICON_MY}</svg><span>MY</span></a>")
    return re.sub(r"<a data-tab='people'.*?</a>", my, nav, flags=re.S)


def card_link(inner, href, kind="neutral"):
    """카드 전체가 링크 — 오른쪽 위 ›."""
    return (f'<a href="{href}" style="display:block;color:inherit;text-decoration:none;">'
            + dk.dcard(inner, kind) + '</a>')


def title_row(name, right=""):
    return (f'<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;">'
            f'<span style="font-size:17px;line-height:24px;font-weight:700;color:#111;">{name}</span>'
            f'<span style="display:flex;align-items:center;gap:6px;font-size:{dk.TINY};line-height:{dk.LH_TINY};color:{dk.NOTE};white-space:nowrap;">{right}{CHEV}</span></div>')


def hold_card(held):
    """보유 종목 요약 = 보유 종목 페이지 맨 위 카드와 같은 계산(미국 종목은 환율로 원화). 카드 색 = 수익 방향."""
    krw = lambda s, v: v * MS.FX if s["m"] == "us" else v
    cost = sum(krw(s, q * a) for s, q, a in held)
    val = sum(krw(s, q * s["p"]["c"]) for s, q, a in held)
    gain = val - cost
    day = max(s["p"]["d"] for s, _, _ in held)
    kind = "positive" if gain > 0 else "negative" if gain < 0 else "neutral"
    body = (title_row(f"보유 종목 {len(held)}개", f'{day[5:7].lstrip("0")}월 {day[8:].lstrip("0")}일 종가')
            + f'<div style="margin:8px 0 0;display:flex;justify-content:space-between;align-items:baseline;gap:12px;">'
              f'<span style="font-size:{dk.TINY};color:{dk.NOTE};">총 평가 금액</span>'
              f'<span style="font-size:21px;line-height:28px;font-weight:800;color:#111;white-space:nowrap;">{MS.won_html(val, 21)}</span></div>'
            + f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;font-size:15px;line-height:22px;">'
              f'<span style="font-size:{dk.TINY};color:{dk.NOTE};">수익 금액</span>'
              f'<span style="white-space:nowrap;">{MS.updown(gain, f"{abs(gain / cost * 100):.1f}%", 15)}'
              f'<span style="margin-left:10px;">{MS.updown(gain, MS.won_html(gain, 15), 15, tri=False)}</span></span></div>')
    return card_link(body, HOLD_PAGE, kind)


def hold_empty():
    return (f'<a href="{HOLD_EMPTY}" style="display:block;margin:0 0 8px;color:inherit;text-decoration:none;">'
            + MS.empty_card("아직 적어 둔 보유 종목이 없습니다", "종목 · 수량 · 평균 매수가를 적으면 수익률을 매일 종가로 계산합니다") + '</a>')


def watch_card(names):
    if not names:
        body = title_row("관심 종목", "없음")
    else:
        show = " · ".join(names[:5]) + (f" 외 {len(names) - 5}개" if len(names) > 5 else "")
        body = (title_row(f"관심 종목 {len(names)}개")
                + f'<div style="margin:6px 0 0;font-size:15px;line-height:22px;color:#333;">{esc(show)}</div>')
    return card_link(body, WATCH_PAGE)


FC = "../../my-forecast/output/"   # 전망 시나리오 목업 폴더 — 내 기록 화면 · 등급 아이콘 · 하락이 그림


def fc_card():
    """회원 = `내 전망` 줄: 지금 등급(이름 + 아이콘, 전망 시나리오 등급 8단계) · 올린 수 · 판정 기다리는 수 → 내 기록 화면."""
    grade = (f'<span style="display:inline-flex;align-items:center;gap:4px;color:#111;font-weight:700;">신인 작가'
             f'<img src="{FC}grade/g2.png" alt="" width="20" height="20" style="display:block;width:20px;height:20px;"></span>')
    body = (title_row("내 전망", grade)
            + f'<div style="margin:6px 0 0;font-size:15px;line-height:22px;color:#333;">올린 시나리오 12편 · 결과를 기다리는 시나리오 3편</div>')
    return card_link(body, FC + "mock_myfc_mine.html")


def fc_invite():
    """로그인 안 한 방문자 = 전망 시나리오 라벨 설명 화면과 같은 하락이 말풍선(11-30 정한 문장). 누르면 로그인 → 가입 동의."""
    return (f'<a data-mock="1" style="display:flex;align-items:center;gap:10px;margin:0 0 8px;color:inherit;text-decoration:none;cursor:pointer;">'
            f'<img src="{FC}grade/down_thumb.webp" alt="하락이" width="56" height="56" style="flex:none;display:block;width:56px;height:56px;">'
            f'<span style="position:relative;flex:1;min-width:0;padding:10px 14px;border-radius:12px;background:#F1F5F9;color:#111;font-size:16px;line-height:24px;">'
            f'<span style="position:absolute;left:-6px;top:50%;margin-top:-6px;width:12px;height:12px;background:#F1F5F9;transform:rotate(45deg);"></span>'
            f'<span style="position:relative;display:block;">아직 올린 시나리오가 없습니다.</span>'
            f'<span style="position:relative;display:block;font-weight:700;">가볍게 한 편 써 보세요. 처음엔 안 맞는 게 당연합니다.</span></span></a>')


def seg(on):
    """홈 첫 화면 = 미국 · 한국 두 칸. 고른 칸 = 테두리 #111 굵게(검은 바탕 X, 가이드라인 10절)."""
    def b(k, t):
        sel = k == on
        return (f'<a data-mock="1" data-my-seg="{k}" aria-pressed="{"true" if sel else "false"}" style="{MS.WHITE_BTN}'
                + (f'border:2px solid #111;font-weight:700;color:#111;' if sel else f'color:#6B7280;font-weight:400;') + f'">{t}</a>')
    return f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:0 0 6px;">{b("us", "미국")}{b("kr", "한국")}</div>'


def settings_block(home):
    return (f'<div style="font-size:16px;line-height:24px;font-weight:700;color:#111;margin:0 0 8px;padding-left:{dk.ALIGN_PX}px;">홈 첫 화면</div>'
            + seg(home)
            + f'<p style="{SMALL}margin-bottom:12px;">로고 · 홈 칸을 누르면 고른 시장의 홈이 열립니다.</p>'
            + row_link("다른 기기로 옮기기", "mock_my-stocks-send.html", f"보관 {MS.KEEP_DAYS}일"))


def row_link(name, href, right=""):
    """줄 전체가 링크 — 이름 왼쪽, (값) + › 오른쪽. 위 구분선 1px."""
    return (f'<a href="{href}" style="display:flex;justify-content:space-between;align-items:center;gap:12px;padding:12px 0 12px {dk.ALIGN_PX}px;'
            f'border-top:1px solid #E2E8F0;color:inherit;text-decoration:none;">'
            f'<span style="font-size:16px;line-height:24px;font-weight:700;color:#111;">{name}</span>'
            f'<span style="display:flex;align-items:center;gap:6px;font-size:{dk.TINY};color:{dk.NOTE};white-space:nowrap;">{right}{CHEV}</span></a>')


def account_block(signed):
    if signed:
        me = (f'<div style="display:flex;align-items:center;gap:10px;margin:0 0 10px;padding-left:{dk.ALIGN_PX}px;font-size:16px;line-height:24px;color:#111;">'
              f'<span style="flex:none;display:flex;align-items:center;justify-content:center;width:32px;height:32px;border-radius:16px;background:#94A3B8;color:#fff;font-size:14px;font-weight:700;">공</span>'
              f'<span>공부하는개미</span></div>')
        return (me + row_link("프로필 설정", "../../comments/output/mock_comments_profile.html", "별명 · 그림 · 소개")
                + f'<div style="border-top:1px solid #E2E8F0;padding-top:12px;"><a data-mock="1" style="{MS.WHITE_BTN}width:100%;">로그아웃</a></div>')
    return (f'<a data-mock="1" style="{MS.WHITE_BTN}width:100%;gap:8px;">{MS.G_LOGO}<span>Google 계정으로 로그인</span></a>'
            f'<p style="{SMALL}margin-top:8px;">댓글 · 전망 시나리오를 쓰거나 다른 기기로 옮길 때 씁니다.</p>')


def clear_link():
    return (f'<p style="{SMALL}text-align:right;margin:24px 0 0;"><a data-mock="1" style="color:{dk.NOTE};text-decoration:underline;">이 브라우저에서 모두 지우기</a></p>')


def page(top, watch, home, signed):
    return (dk.cards(top + watch + (fc_card() if signed else "")) + ("" if signed else fc_invite())
            + dk.section("설정", settings_block(home), one_line=True)
            + dk.section("계정", account_block(signed), line=False, one_line=True)
            + clear_link())


SEG_JS = ("<script>document.querySelectorAll('[data-my-seg]').forEach(function(b){b.addEventListener('click',function(){"
          "document.querySelectorAll('[data-my-seg]').forEach(function(x){var on=x===b;x.setAttribute('aria-pressed',on);"
          "x.style.border=on?'2px solid #111':'1px solid #B5BAC0';x.style.fontWeight=on?'700':'400';x.style.color=on?'#111':'#6B7280';});});});</script>")


def write(body, name):
    path = dk.write_mock(MS.head_label(LABEL) + '<span data-no-share="1" hidden></span>' + dk.align_titles(dk.WRAP_OPEN + body + dk.WRAP_CLOSE),
                         os.path.join(OUT, name), LABEL)
    if path:
        pg = open(path, encoding="utf-8").read()
        pg = pg.replace("</body>", MS.MOCK_JS + SEG_JS + tabbar() + "</body>", 1)
        open(path, "w", encoding="utf-8").write(pg)
    print(f"[MY] {name}")


def main():
    os.makedirs(OUT, exist_ok=True)
    st = MS.load()
    held = [(st[k], q, a) for k, (q, a) in MS.HOLD.items() if k in st]
    write(page(hold_card(held), watch_card(WATCH), "us", True), "mock_my-page.html")      # 적어 둔 뒤 · 로그인함
    write(page(hold_empty(), watch_card([]), "us", False), "mock_my-page-empty.html")      # 처음 온 사람 · 로그인 안 함


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
