"""전망 시나리오 등급 아이콘 8개 — 별명 옆 · 내 기록 · 등급 설명에 쓴다. 높은 단계일수록 눈에 띄고, 흥행 감독부터 움직인다.

왕관 · 금색은 쓰지 않는다 — Newfact 캐릭터 표시(금색 왕관)와 헷갈리지 않게.
아래 넷(연필 · 원고 · 캠코더 · 캠코더+별)은 멈춰 있고 색이 점점 진해진다. 위 넷은 움직인다:
흥행 감독 = 슬레이트가 탁 닫힘 · 백만 감독 = 필름 릴이 돎 · 천만 감독 = 릴 + 반짝이는 별 · 거장 = 빛이 흐르는 감독 의자 + 둘레 빛.
움직임 줄이기 설정(prefers-reduced-motion)이면 모두 멈춘다.
"""

_S = 'xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="{w}" height="{w}" aria-hidden="true"'

GRADE_ICONS = [
    # 1 작가 지망생 — 회색 연필(선)
    '<svg {s} fill="none" stroke="#94A3B8" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M15.5 4.5l4 4L9 19H5v-4z"/><path d="M13.5 6.5l4 4"/></svg>',
    # 2 신인 작가 — 원고(종이 + 줄), 회청
    '<svg {s} fill="none" stroke="#64748B" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M6 3.5h8l4 4V20.5H6z" fill="#F1F5F9"/><path d="M14 3.5v4h4"/><path d="M8.8 11h6.4M8.8 14h6.4M8.8 17h3.6"/></svg>',
    # 3 초보 다큐 감독 — 캠코더(연한 파랑)
    '<svg {s}><rect x="2.5" y="7" width="13" height="10" rx="2.2" fill="#93C5FD"/><path d="M15.5 10.5l6-3v9l-6-3z" fill="#60A5FA"/>'
    '<circle cx="6.5" cy="10.5" r="1.4" fill="#fff"/></svg>',
    # 4 전문 다큐 감독 — 진한 파랑 캠코더 + 별
    '<svg {s}><rect x="2.5" y="8" width="13" height="10" rx="2.2" fill="#2563EB"/><path d="M15.5 11.5l6-3v9l-6-3z" fill="#1D4ED8"/>'
    '<path d="M7 2.6l1.1 2.2 2.4.35-1.75 1.7.42 2.4L7 8.1l-2.17 1.15.42-2.4L3.5 5.15l2.4-.35z" fill="#60A5FA" stroke="#fff" stroke-width=".8" stroke-linejoin="round"/></svg>',
    # 5 흥행 감독 — 보라 슬레이트, 윗판이 열렸다 탁 닫힘
    '<svg {s} class="gi-anim"><rect x="3" y="10" width="18" height="11" rx="1.6" fill="#7C3AED"/><path d="M3 13.5h18" stroke="#C4B5FD" stroke-width="1.2"/>'
    '<g class="gi-clap"><rect x="3" y="6.2" width="18" height="3.6" rx="1" fill="#5B21B6"/>'
    '<path d="M6.5 6.2l-2 3.6M10.5 6.2l-2 3.6M14.5 6.2l-2 3.6M18.5 6.2l-2 3.6" stroke="#EDE9FE" stroke-width="1.4"/></g></svg>',
    # 6 백만 감독 — 진분홍 필름 릴, 천천히 돎
    '<svg {s} class="gi-anim"><g class="gi-spin"><circle cx="12" cy="12" r="9.2" fill="#DB2777"/><circle cx="12" cy="12" r="2" fill="#FCE7F3"/>'
    '<circle cx="12" cy="6.6" r="2.1" fill="#FCE7F3"/><circle cx="12" cy="17.4" r="2.1" fill="#FCE7F3"/>'
    '<circle cx="6.6" cy="12" r="2.1" fill="#FCE7F3"/><circle cx="17.4" cy="12" r="2.1" fill="#FCE7F3"/></g></svg>',
    # 7 천만 감독 — 붉은 필름 릴(돎) + 반짝이는 별 둘
    '<svg {s} class="gi-anim"><g class="gi-spin"><circle cx="11" cy="13" r="8.4" fill="#E11D48"/><circle cx="11" cy="13" r="1.8" fill="#FFE4E6"/>'
    '<circle cx="11" cy="8.1" r="1.9" fill="#FFE4E6"/><circle cx="11" cy="17.9" r="1.9" fill="#FFE4E6"/>'
    '<circle cx="6.1" cy="13" r="1.9" fill="#FFE4E6"/><circle cx="15.9" cy="13" r="1.9" fill="#FFE4E6"/></g>'
    '<path class="gi-tw" d="M20 1.5l.8 1.9 1.9.8-1.9.8-.8 1.9-.8-1.9-1.9-.8 1.9-.8z" fill="#FB7185"/>'
    '<path class="gi-tw gi-tw2" d="M21.2 9l.5 1.2 1.2.5-1.2.5-.5 1.2-.5-1.2-1.2-.5 1.2-.5z" fill="#FDA4AF"/></svg>',
    # 8 거장 — 빛이 흐르는 둥근 배지(보라 → 분홍 → 청록) 안에 흰 감독 의자 + 바깥 빛 숨쉬기
    '<svg {s} class="gi-anim gi-master"><defs><linearGradient id="gi-mg{w}" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#7C3AED"><animate attributeName="stop-color" values="#7C3AED;#DB2777;#0EA5E9;#7C3AED" dur="4s" repeatCount="indefinite"/></stop>'
    '<stop offset="1" stop-color="#0EA5E9"><animate attributeName="stop-color" values="#0EA5E9;#7C3AED;#DB2777;#0EA5E9" dur="4s" repeatCount="indefinite"/></stop>'
    '</linearGradient></defs>'
    '<circle class="gi-glow" cx="12" cy="12" r="11.6" fill="none" stroke="url(#gi-mg{w})" stroke-width="1.2"/>'
    '<circle cx="12" cy="12" r="9.6" fill="url(#gi-mg{w})"/>'
    '<path d="M8 6.8h8v3.6H8z" fill="#fff"/><path d="M7.2 11.6h9.6v1.8H7.2z" fill="#fff"/>'
    '<path d="M8.8 13.4l-1.5 4M15.2 13.4l1.5 4M8.8 13.4l6.4 4M15.2 13.4l-6.4 4M8 10.4v1.2M16 10.4v1.2" stroke="#fff" stroke-width="1.4" stroke-linecap="round"/></svg>',
]

GRADE_ICON_CSS = """
.gi{display:inline-flex;align-items:center;flex:none;}
.gi svg{display:block;overflow:visible;}
.gi-clap{transform-box:fill-box;transform-origin:0% 100%;animation:giClap 1.8s ease-in-out infinite;}
@keyframes giClap{0%,55%{transform:rotate(-22deg)}70%{transform:rotate(0)}74%{transform:rotate(-5deg)}80%,100%{transform:rotate(0)}}
.gi-spin{transform-box:fill-box;transform-origin:50% 50%;animation:giSpin 4s linear infinite;}
@keyframes giSpin{to{transform:rotate(360deg)}}
.gi-tw{transform-box:fill-box;transform-origin:50% 50%;animation:giTw 1.6s ease-in-out infinite;}
.gi-tw2{animation-delay:.8s;}
@keyframes giTw{0%,100%{opacity:.25;transform:scale(.6)}50%{opacity:1;transform:scale(1.15)}}
.gi-glow{transform-box:fill-box;transform-origin:50% 50%;animation:giGlow 2.4s ease-in-out infinite;}
@keyframes giGlow{0%,100%{opacity:.35;transform:scale(.92)}50%{opacity:1;transform:scale(1.04)}}
@media (prefers-reduced-motion:reduce){.gi-clap,.gi-spin,.gi-tw,.gi-glow{animation:none;}}
.mf-gi{display:inline-flex;align-items:center;margin-left:3px;}
.mf-gi .gi-name{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;}
.mf-gi [data-tip]{display:inline-flex;align-items:center;cursor:pointer;}
"""


def icon(i, w=18):
    """등급 i(0 ~ 7)의 아이콘 SVG — 크기 w px. 거장 그라데이션 id 는 크기마다 달리 해 한 화면에 여러 개여도 겹치지 않게."""
    return GRADE_ICONS[i].replace("{s}", _S.replace("{w}", str(w))).replace("{w}", str(w))
