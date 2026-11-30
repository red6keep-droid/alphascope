"""푸터 링크 줄 목업 — 소개 · 개인정보처리방침 · 문의.

    python experiments/site-pages/mock_footer_links.py   # → experiments/site-pages/output/mock_footer_links.html

푸터 CSS 는 테마(index.html)의 `6. footer` 구획을 그대로 읽어 쓴다 — 목업과 블로그가 어긋나지 않게.
링크 줄 CSS 도 2026-11-21 부터 테마에 있다(NEW_CSS 는 기록용, 그리지 않음).
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "output", "mock_footer_links.html")

# 링크 줄 — 13/19(가장 작은 글씨), 회색 #6B7280, 개인정보처리방침만 굵게 · 검정(개인정보위 작성지침: 다른 고지와 구분되게).
# 글자는 작아도 누르는 칸은 위아래 6 · 좌우 6 을 더해 높이 31(다른 작은 버튼과 같은 높이).
NEW_CSS = """
.footer-links { margin: 0 0 6px; font-size: 13px; line-height: 19px; text-align: center; color: #CBD5E1; }
.footer-links a { display: inline-block; padding: 6px 6px; color: #6B7280; text-decoration: none; -webkit-tap-highlight-color: transparent; }
.footer-links a:active { opacity: .55; }
.footer-links a.fl-privacy { color: #111; font-weight: 700; }
body.item-view .footer-links { margin: 5px 0 -6px; }   /* 상세 = 면책 줄 아래 11(5 + 글자 칸 6), 아래는 푸터 여백 19 그대로 */
"""

# 11-30: 실제 테마 꼴로 다시 그림 — 홈 · 목록 푸터 = 저작권 줄 오른쪽에 링크(footer-row), 글 · 고정 페이지 = 그 줄 없음, 전체 메뉴(서랍) 맨 아래 = 소개 · 개인정보처리방침 · 문의.
# 시안 = 이용약관 링크 추가(이용약관 · 개인정보처리방침 순). 테마(index.html · alphaflow-home.html · preview.html)에는 /p/terms.html 을 발행하는 날 같이 넣는다 — 그 전엔 죽은 링크.
PRIV = "<a class='fl-privacy' href='/p/privacy.html'>개인정보처리방침</a>"
TERMS = "<a href='/p/terms.html'>이용약관</a>"
LEAD = ("Newfact 리포트는 공개된 시세 · SEC 공시 · FRED 경제 지표 · 뉴스를 정해진 규칙으로 정리한 기록이며, 투자를 권유하지 않습니다.")
CHEV = ("<span class='footer-more' role='img' aria-label='더 보기'><svg viewBox='0 0 16 16' width='14' height='14' fill='none' stroke='currentColor' "
        "stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M4 6l4 4 4-4'/></svg></span>")


def theme_css():
    s = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    a = s.index("6. footer")
    b = s.index("/* ====", a + 200)   # 다음 큰 구획 머리
    css = s[s.rfind("/*", 0, a):b]
    root = re.search(r":root\s*\{.*?\n\}", s, re.S).group(0)
    menu = "\n".join(l for l in s.split("\n") if l.startswith(".menu-items .menu-site"))
    return root + "\n" + css + "\n" + menu


def footer(links):
    return ("<footer class='site-footer'><details class='footer-disclaimer'><summary><span class='footer-title'>"
            "<span class='footer-name'><span class='brand-word'>Newfact</span> 주식 리포트</span>" + CHEV + "</span>"
            "<span class='footer-lead'>" + LEAD + "</span></summary></details>"
            "<div class='footer-row'><p class='footer-copy'>© 2026 <span class='brand-word'>Newfact</span>. All rights reserved.</p>"
            f"<nav aria-label='사이트 안내' class='footer-links'>{links}</nav></div></footer>")


def drawer(links):
    return f"<nav class='menu-items' style='display:flex;flex-direction:column;'><div class='menu-site'>{links}</div></nav>"


def phone(title, inner, w, h):
    doc = (f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}"
           "body{margin:0;font-family:'Noto Sans KR',-apple-system,sans-serif;background:#fff;--gutter:14px;}"
           f"</style></head><body class='home-view'>{inner}</body></html>").replace("&", "&amp;").replace('"', "&quot;")
    return f"<div class='col' style='width:{w}px;'><h2>{title}</h2><iframe style='width:{w}px;height:{h}px;' srcdoc=\"{doc}\"></iframe></div>"


CSS = ""


def main():
    global CSS
    CSS = theme_css()
    sep = "<i>·</i>"
    d_now = "<a href='/p/about.html'>소개</a>" + sep + PRIV + sep + "<a href='/p/contact.html'>문의</a>"
    d_new = "<a href='/p/about.html'>소개</a>" + sep + TERMS + sep + PRIV + sep + "<a href='/p/contact.html'>문의</a>"
    html = ("<!doctype html><html lang='ko'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>푸터 · 전체 메뉴 링크 — 이용약관 추가</title><style>"
            "body{margin:0;padding:20px;font-family:-apple-system,'Noto Sans KR',sans-serif;background:#F3F4F6;color:#111;}"
            "h1{font-size:20px;margin:0 0 6px;} .lead{font-size:14px;color:#6B7280;margin:0 0 20px;line-height:1.6;}"
            ".wrap{display:flex;gap:24px;flex-wrap:wrap;margin:0 0 28px;} .col{max-width:100%;}"
            "h2{font-size:16px;margin:0 0 8px;} h3{font-size:17px;margin:0 0 10px;}"
            "iframe{max-width:100%;border:1px solid #CBD5E1;border-radius:12px;background:#fff;}"
            "</style></head><body>"
            "<h1>푸터 · 전체 메뉴 링크 — 이용약관 추가</h1>"
            "<p class='lead'>홈 · 목록 화면 푸터의 저작권 줄 오른쪽, 전체 메뉴 맨 아래 줄. 글 · 고정 페이지 푸터에는 이 줄이 없습니다(지금과 같음). "
            "이용약관 페이지를 발행하는 날 테마에 같이 넣습니다.</p>"
            "<h3>홈 · 목록 푸터</h3><div class='wrap'>"
            + phone("지금", footer(PRIV), 390, 150) + phone("이용약관 추가 (390)", footer(TERMS + "·" + PRIV), 390, 150)
            + phone("이용약관 추가 (320)", footer(TERMS + "·" + PRIV), 320, 170)
            + "</div><h3>전체 메뉴 맨 아래</h3><div class='wrap'>"
            + phone("지금", drawer(d_now), 300, 70) + phone("이용약관 추가", drawer(d_new), 300, 70)
            + "</div></body></html>")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(html)
    print(OUT)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
