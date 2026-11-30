"""전망 시나리오 등급 아이콘 8개 — 별명 옆 · 내 기록 · 등급 설명에 쓴다. 높은 단계일수록 눈에 띄고, 흥행 감독부터 움직인다.

그림 = 그림 판(ref/grade_icons_sheet.webp, 4 × 2) → cut_grade_icons.py 가 자른 output/grade/g1 ~ g8.png.
  1 구겨진 원고 · 2 첫 책 · 3 돋보기 캠코더 · 4 붐 마이크 — 멈춤
  5 팝콘 통(튀는 팝콘이 따로 g5_fx — 위로 튀어 오름) · 6 영화표 띠(살랑임) · 7 시사회 서치라이트(빛이 숨쉼)
  8 거장 = 따로 만든 한 장(ref/grade_master.webp) — 메가폰 · 슬레이트 문장 + 필름 은하 + 큰 별. 다른 등급보다 1.35배 크고,
    뒤에서 빛무리가 돌고 · 빛줄기가 몇 초마다 쓸고 지나가고 · 둘레 별(g8_fx)이 반짝인다
움직임 줄이기 설정(prefers-reduced-motion)이면 모두 멈춘다. 왕관 · 금색 없음(캐릭터 표시와 안 겹치게).
"""

SRC = "grade/"   # 목업 페이지(output/) 기준 — 블로그에 붙일 땐 고정 그림 저장소 주소로

GRADE_ICON_CSS = """
.gi{display:inline-flex;align-items:center;justify-content:center;flex:none;position:relative;}
.gi img{display:block;width:100%;height:100%;}
.gi .gi-fx{position:absolute;inset:0;}
.gi-6 img{transform-origin:50% 60%;animation:giWave 2.2s ease-in-out infinite;}
@keyframes giWave{0%,100%{transform:rotate(-6deg) skewX(0)}50%{transform:rotate(6deg) skewX(-6deg)}}
.gi-5 .gi-fx{animation:giPop 1.6s ease-out infinite;}
@keyframes giPop{0%{transform:translateY(35%) scale(.6);opacity:0}25%{opacity:1}60%{transform:translateY(-12%) scale(1);opacity:1}100%{transform:translateY(-22%) scale(1);opacity:0}}
.gi-7 img{animation:giGlow 2s ease-in-out infinite;}
@keyframes giGlow{0%,100%{filter:drop-shadow(0 0 0 rgba(244,114,182,0)) brightness(1)}50%{filter:drop-shadow(0 0 3px rgba(244,114,182,.9)) brightness(1.12)}}
.gi-8{overflow:visible;}
.gi-8 .gi-aura{position:absolute;inset:-14%;border-radius:50%;background:conic-gradient(from 0deg,#7C3AED,#DB2777,#06B6D4,#7C3AED);filter:blur(4px);opacity:.55;animation:giSpin 6s linear infinite;}
@keyframes giSpin{to{transform:rotate(360deg)}}
.gi-8 .gi-base{position:relative;border-radius:50%;}
.gi-8 .gi-sheen{position:absolute;inset:0;border-radius:50%;background:linear-gradient(115deg,transparent 35%,rgba(255,255,255,.85) 50%,transparent 65%);background-size:250% 100%;
  -webkit-mask:var(--gm) center/contain no-repeat;mask:var(--gm) center/contain no-repeat;animation:giSheen 3.6s ease-in-out infinite;}
@keyframes giSheen{0%,55%{background-position:120% 0}100%{background-position:-120% 0}}
.gi-8 .gi-fx{animation:giTw 1.8s ease-in-out infinite;}
@keyframes giTw{0%,100%{opacity:.35;transform:scale(.96)}50%{opacity:1;transform:scale(1.04)}}
@media (prefers-reduced-motion:reduce){.gi img,.gi-aura,.gi-sheen{animation:none !important;}}
.mf-gi{display:inline-flex;align-items:center;margin-left:3px;}
.mf-gi .gi-name{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;}
.mf-gi [data-tip]{display:inline-flex;align-items:center;cursor:pointer;}
"""


def icon(i, w=18):
    """등급 i(0 ~ 7)의 아이콘 — 크기 w px. 5 · 8 은 몸통 + 움직이는 조각 두 겹."""
    n = i + 1
    box = f'style="width:{w}px;height:{w}px;"'
    if n == 8:   # 거장 — 크게(1.35배) · 빛무리 · 빛줄기 · 반짝이는 둘레 별
        w8 = round(w * 1.35)
        return (f'<span class="gi gi-8" style="width:{w8}px;height:{w8}px;--gm:url({SRC}g8_base.png);"><span class="gi-aura"></span>'
                f'<img class="gi-base" src="{SRC}g8_base.png" alt=""><span class="gi-sheen"></span><img class="gi-fx" src="{SRC}g8_fx.png" alt=""></span>')
    if n == 5:
        return (f'<span class="gi gi-{n}" {box}><img class="gi-base" src="{SRC}g{n}_base.png" alt="">'
                f'<img class="gi-fx" src="{SRC}g{n}_fx.png" alt=""></span>')
    return f'<span class="gi gi-{n}" {box}><img src="{SRC}g{n}.png" alt=""></span>'
