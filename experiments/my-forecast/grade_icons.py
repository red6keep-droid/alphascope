"""전망 시나리오 등급 아이콘 8개 — 별명 옆 · 내 기록 · 등급 설명에 쓴다. 높은 단계일수록 눈에 띄고, 흥행 감독부터 움직인다.

그림 = 그림 판(ref/grade_icons_sheet.webp, 4 × 2) → cut_grade_icons.py 가 자른 output/grade/g1 ~ g8.png.
  1 구겨진 원고 · 2 첫 책 · 3 돋보기 캠코더 · 4 붐 마이크 — 멈춤
  5 팝콘 통(튀는 팝콘이 따로 g5_fx — 위로 튀어 오름) · 6 영화표 띠(살랑임) · 7 시사회 서치라이트(빛이 숨쉼)
  8 메가폰(쏟아지는 별이 따로 g8_fx — 뿜어져 나오며 색이 흐름)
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
.gi-8 .gi-base{transform-origin:30% 70%;animation:giHorn 1.8s ease-in-out infinite;}
@keyframes giHorn{0%,100%{transform:rotate(0)}50%{transform:rotate(-6deg) scale(1.04)}}
.gi-8 .gi-fx{transform-origin:35% 65%;animation:giBurst 1.8s ease-out infinite,giHue 4s linear infinite;}
@keyframes giBurst{0%{transform:scale(.55);opacity:0}30%{opacity:1}100%{transform:scale(1.12) translate(4%,-4%);opacity:.15}}
@keyframes giHue{to{filter:hue-rotate(360deg)}}
@media (prefers-reduced-motion:reduce){.gi img{animation:none !important;}}
.mf-gi{display:inline-flex;align-items:center;margin-left:3px;}
.mf-gi .gi-name{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;}
.mf-gi [data-tip]{display:inline-flex;align-items:center;cursor:pointer;}
"""


def icon(i, w=18):
    """등급 i(0 ~ 7)의 아이콘 — 크기 w px. 5 · 8 은 몸통 + 움직이는 조각 두 겹."""
    n = i + 1
    box = f'style="width:{w}px;height:{w}px;"'
    if n in (5, 8):
        return (f'<span class="gi gi-{n}" {box}><img class="gi-base" src="{SRC}g{n}_base.png" alt="">'
                f'<img class="gi-fx" src="{SRC}g{n}_fx.png" alt=""></span>')
    return f'<span class="gi gi-{n}" {box}><img src="{SRC}g{n}.png" alt=""></span>'
