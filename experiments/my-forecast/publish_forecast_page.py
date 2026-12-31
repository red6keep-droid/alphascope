"""내가 생각한 전망 시나리오 고정 페이지 /p/scenario.html 하나 만들기 · 고치기 (화면 나눔 = 주소 끝, forecast_page.js 맨 위 설명).

    python experiments/my-forecast/publish_forecast_page.py --mock   # 로컬 목업 output/mock_myfc-live.html (실제 스크립트 + 예시 전망 + 가짜 로그인)
    python experiments/my-forecast/publish_forecast_page.py --dry    # 본문만 만들어 보기 (output/scenario_page.html)
    python experiments/my-forecast/publish_forecast_page.py          # Blogger 에 올리기 (처음 한 번 + 스크립트 · 디자인 · 글을 고칠 때만)

본문 = page_kit.js + candle_chart.js + settle.js(거래일 셈) + forecast_page.js + 디자인 조각(window.NF_FC_K). 조각은 확정 목업(mock_my_forecast.py · mock_write_alts.py)의 함수로 그린다.
전망 · 결과 · 라벨 단계는 본문에 없다 — 브라우저가 board.newfact.app/v1/fc/ 에서 읽는다.
올리기 전에 라벨 그림(output/grade/)이 img.newfact.app/fc/ 에 있어야 한다(없으면 올리지 않고 멈춘다).
"""
import argparse
import base64
import datetime as dt
import json
import os
import re
import shutil
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path[:0] = [HERE, EXP, os.path.join(EXP, "my-stocks"), os.path.join(EXP, "stock-radar"), os.path.join(EXP, "comments"), os.path.join(EXP, "mock-invest")]
import design_kit as dk  # noqa: E402
import share_img as SI  # noqa: E402  # 카카오톡 · 주소 붙여넣기 그림 = 첫 화면 맨 위 그림(share_cards.PAGES)
import mock_my_forecast as M  # noqa: E402
import mock_write_alts as WR  # noqa: E402
import forecast_parts as FP  # noqa: E402
import market_calendar as MC  # noqa: E402
import publish_my_page as MYP  # noqa: E402  — 실제 스크립트 목업 쓰기
import sectors as S  # noqa: E402

KEY, TITLE = "scenario", "내가 생각한 전망 시나리오"
OUT = os.path.join(HERE, "output")
BODY = os.path.join(OUT, "scenario_page.html")
MOCK, PUB = "mock_myfc-live.html", "fc-pub/"
MOCK_WRITE = "mock_myfc-live-write.html"   # 전망 글쓰기 대화가 바로 열리는 목업
UPS = "../../comments/output/stickers/c_up_{}.webp"
ASKER = {"base": "laptop", "hi": "byebye", "find": "news", "wow": "surprised", "joy": "middle"}   # 대화에서 묻는 상승이 — base = 늘 쓰는 그림, 나머지 = 그 장면에서만(12-30 확정)
MOCK_ONE, MOCK_MANY = "mock_myfc-live-one.html", "mock_myfc-live-many.html"   # 내 전망 — 처음 한 건을 쓴 뒤(분석 탭은 빈 화면) · 여덟 달 동안 29건이 쌓인 뒤
MOCK_EMPTY = "mock_myfc-live-empty.html"   # 내 전망의 처음 화면(쓴 전망 없음)이 바로 열리는 목업
IMG = "https://img.newfact.app/"
INDEX = [("kr", "^KS11", "코스피"), ("kr", "^KQ11", "코스닥"), ("us", "^GSPC", "S&P 500"), ("us", "^IXIC", "나스닥")]
HOT = {"kr": ["091160", "305720", "g-bio", "091180", "g-ship", "g-powergen", "g-construction", "091170"], "us": ["SMH", "XLK", "XLF", "XLE", "XLV", "XLC"]}   # 이름만 들어도 아는 분야만(12-01 확정)
LINE = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{}</svg>'   # 버튼 앞 선 그림 — 보내기 = 종이비행기 · 등록 = 동그라미 밖으로 뻗은 체크
KEEP = "결과를 보고 고치면 전망의 의미가 없어져서, 등록한 뒤에는 고치거나 지울 수 없습니다."
QUICK = [("kr", "005930"), ("kr", "000660"), ("us", "NVDA")]
CSS = """<style>
.fc-none{margin:0;padding:44px 6px;text-align:center;font-size:16px;line-height:24px;color:#6B7280;}
.fc-report{margin:0;padding:0;text-align:right;}   /* 생각 버튼 아래 구분선 없음(12-30 사용자) */
.fc-report button{min-height:32px;margin:0;padding:4px 2px;border:0;background:none;font:inherit;font-size:14px;line-height:20px;color:#6B7280;cursor:pointer;}
html.fc-gone [data-nf-cards],html.fc-gone .post-nav-cm{display:none !important;}
.mf-facts li span{word-break:keep-all;}
.mfx-chat>[hidden]{display:none !important;}
.mfx-row:not(.me) img.av{width:52px;height:52px;margin:-4px 0 0;border:0;border-radius:0;background:none;object-fit:contain;}
.mfx-row.mfx-opts{margin-top:-6px;}
.mfx-in.mfx-left{margin:-6px 0 0 60px;}
.mfx-chat .mf-send{display:flex;align-items:center;justify-content:center;gap:6px;width:max-content;min-width:120px;padding:7px 14px;}
.mfx-chat .mf-send svg{flex:none;display:block;width:18px;height:18px;}
.mfx-chat .mfx-in .mf-send{margin:12px auto 0;}
.mfx-row.mfx-opts img.av{height:1px;visibility:hidden;}
.mfx-opts .mfx-bub{border:1px solid #CBD5E1;border-radius:4px 14px 14px 14px;background:#fff;font:inherit;font-size:16px;line-height:24px;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.mfx-opts .mfx-bub.is-on{border-color:#111;font-weight:700;}
.mfx-opts .mfx-bub.mfx-keep{border-style:dashed;color:#6B7280;}
.mfx-row .col.mfx-two{flex:1 1 0;max-width:none;display:grid;grid-template-columns:1fr 1fr;align-items:stretch;gap:6px;}
.mfx-two .mfx-up,.mfx-two .mfx-dn{white-space:nowrap;}
.mfx-chat .mfx-two .mfx-bub{display:block;align-content:center;width:100%;min-width:0;margin:0;padding:9px 8px;text-align:center;text-wrap:balance;}
.mfx-chat *,.fc-dlg *,.cv-toast .tt{word-break:keep-all !important;overflow-wrap:break-word;}
.mfx-two .mfx-bub small{text-wrap:balance;}
.mfx-two:not(.mfx-three) .mfx-bub:last-child:nth-child(odd),.mfx-three .mfx-keep{grid-column:1/-1;}
.mfx-row .col.mfx-three{grid-template-columns:1fr 1fr 1fr;}
.mfx-row .col.mfx-full{flex:1 1 0;max-width:none;margin-right:14px;align-items:stretch;}
.mfx-full>.mfx-bub{align-self:flex-start;}
.mfx-chat .mfx-card{padding:14px 14px 16px;border-radius:10px;}
.mfx-chat .mfx-card.is-up{background:#FFF7EE;border-color:#FEE6CA;}
.mfx-chat .mfx-card.is-dn{background:#EFF6FF;border-color:#D6E8FE;}
.mfx-chat .mfx-card.is-up ul.mfx-why{border-top-color:#FEE6CA;}
.mfx-chat .mfx-card.is-dn ul.mfx-why{border-top-color:#D6E8FE;}
.mfx-chat .mfx-card .mfx-why li{margin:6px 0 0;padding:0 0 0 9px;line-height:23px;}
.mfx-chat .mfx-card .mfx-why li:first-child{margin-top:0;}
.mfx-chat .mfx-card .mfx-why li::before{left:0;top:10px;}
.mfx-chat .mfx-conf{gap:6px;}
.mfx-chat .mfx-conf .mfx-cd{display:inline-flex;gap:3px;}
.mfx-chat .mfx-conf b{margin:0;}
.is-up .mfx-conf i{background:#FBD5CF;}.is-up .mfx-conf i.on{background:#D93025;}.is-up .mfx-conf b{color:#D93025;}
.is-dn .mfx-conf i{background:#C9DEFB;}.is-dn .mfx-conf i.on{background:#1A73E8;}.is-dn .mfx-conf b{color:#1A73E8;}
.mfx-chat .mfx-reg .mf-send{align-self:center;margin:4px auto 0;}
.fc-dlg{width:326px;max-width:100%;box-sizing:border-box;background:#fff;border:3px solid #111;border-radius:24px;padding:35px 32px;box-shadow:0 8px 24px rgba(0,0,0,.18);word-break:keep-all;}
.fc-dlg-h{position:relative;top:-5px;display:flex;align-items:center;justify-content:center;gap:10px;font-size:19px;line-height:28px;font-weight:700;color:#111;}
.fc-dlg-h img{flex:none;display:block;width:80px;height:80px;margin:0;object-fit:contain;}
.fc-dlg ul{list-style:none;margin:11px 0 0;padding:0;font-size:16px;color:#333;}
.fc-dlg li:last-child{margin-bottom:0 !important;}
.fc-dlg .cv-tbtns{margin:36px 0 0;}
.fc-dlg .cv-tbtns button{padding:11px 8px;border-width:1px;}
.mfx-wait .col>:not(.mfx-dots){display:none !important;}
.mfx-dots{display:inline-flex;align-items:center;gap:5px;box-sizing:border-box;height:42px;padding:0 15px;border-radius:4px 14px 14px 14px;background:#F1F5F9;}
.mfx-dots i{width:7px;height:7px;border-radius:50%;background:#94A3B8;animation:mfxDot 1s ease-in-out infinite;}
.mfx-dots i:nth-child(2){animation-delay:.15s;}
.mfx-dots i:nth-child(3){animation-delay:.3s;}
.mfx-wait img.av{animation:mfxPop .32s cubic-bezier(.3,1.5,.5,1) both;}
.mfx-said .col>*{transform-origin:0 0;animation:mfxPop .32s cubic-bezier(.3,1.4,.5,1) both;}
.mfx-mine img.av,.mfx-mine .col>*{transform-origin:100% 0;animation:mfxMine .34s cubic-bezier(.3,1.4,.5,1) both;}
.mfx-st .mfx-bub,.mfx-st .mf-chip,.mfx-st .mfx-att-btn,.mfx-st .mf-find,.mfx-st textarea,.mfx-st .mf-send{animation:mfxUp .3s ease-out both;}
.mfx-tap>*{pointer-events:none;}
.mfx-chat .mfx-tap>:not(.mfx-hit){animation:mfxOut .2s ease-in forwards;}
.mfx-chat .mfx-tap>.mfx-hit{border-color:#111;background:#F1F5F9;animation:mfxHit .28s ease-out both;}
.mfx-chat button{transition:transform .12s;}
.mfx-chat button:active{transform:scale(.96);}
@keyframes mfxDot{0%,60%,100%{transform:none;opacity:.5;}30%{transform:translateY(-5px);opacity:1;}}
@keyframes mfxPop{from{opacity:0;transform:scale(.7);}to{opacity:1;transform:none;}}
@keyframes mfxMine{from{opacity:0;transform:translateX(24px) scale(.85);}to{opacity:1;transform:none;}}
@keyframes mfxUp{from{opacity:0;transform:translateY(12px);}to{opacity:1;transform:none;}}
@keyframes mfxOut{to{opacity:0;transform:translateX(16px);}}
@keyframes mfxHit{0%{transform:scale(1);}35%{transform:scale(.93);}70%{transform:scale(1.04);}100%{transform:scale(1);}}
@media (prefers-reduced-motion:reduce){.mfx-chat *{animation:none !important;transition:none !important;}}
.fc-go{position:relative;top:-2px;display:inline-flex;align-items:center;flex:none;min-height:32px;margin-left:auto;padding-right:3px;font-size:14px;line-height:20px;color:#6B7280 !important;text-decoration:none;white-space:nowrap;}
.fc-go i{width:6px;height:6px;margin-left:6px;border-top:1.5px solid #94A3B8;border-right:1.5px solid #94A3B8;transform:rotate(45deg);}
.mf-me>b{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.fh{word-break:keep-all;padding:0 0 70px;}
.fh-box{padding:14px;background:#fff;border:1px solid #E2E8F0;border-radius:10px;}
.fh i{font-style:normal;}
.fh-ra+.fh-ra{margin-top:18px;}
.fh-ra-t{font-size:15px;line-height:23px;font-weight:700;color:#111;}
.fh-ra-b{display:flex;gap:2px;height:16px;margin:6px 0;border-radius:4px;overflow:hidden;}
.fh-ra-l,.fh-lg{display:flex;flex-wrap:wrap;gap:2px 14px;font-size:14px;line-height:20px;color:#6B7280;}
.fh-ra-l b{color:#111;font-family:var(--num);}
.fh-ra-l i,.fh-lg i{display:inline-block;width:9px;height:9px;margin-right:5px;border-radius:2px;}
.fh-lg{margin-top:14px;font-size:13px;}
.fh-w+.fh-w{margin-top:14px;}
.fh-w-t,.fh-s-t,.fh-pr-t{display:flex;justify-content:space-between;align-items:baseline;gap:10px;font-size:15px;line-height:23px;color:#111;}
.fh-w-b{display:flex;height:10px;margin:4px 0;border-radius:3px;background:#F1F5F9;overflow:hidden;}
.fh small{font-size:13px;line-height:19px;color:#6B7280;}
.fh-s+.fh-s,.fh-pr+.fh-pr{margin-top:14px;padding-top:14px;border-top:1px solid #E2E8F0;}
.fh-s-t span{font-size:14px;line-height:20px;color:#6B7280;}
.fh-s-d{display:flex;flex-wrap:wrap;gap:8px 6px;margin-top:8px;}
.fh-s-d>span{width:32px;text-align:center;}
.fh-s-d i{display:block;width:26px;height:26px;margin:0 auto 2px;border-radius:50%;color:#fff;font-size:11px;line-height:26px;}
.fh-s-d small{display:block;font-size:12px;line-height:16px;}.fh-s-d small b{color:#15803D;}
.fh-more summary{min-height:44px;margin-top:10px;font-size:15px;line-height:44px;text-align:center;color:#111;cursor:pointer;list-style:none;}
.fh-m{display:flex;justify-content:space-around;align-items:flex-end;border:0;}
.fh-m>div{width:30px;text-align:center;font-family:var(--num);}
.fh-m b{display:block;font-size:13px;line-height:19px;color:#111;}
.fh-m i{display:block;width:20px;margin:0 auto 1px;}
.fh-m span{display:block;margin-top:4px;font-size:13px;line-height:19px;color:#6B7280;}
.fh-pr-r{display:flex;align-items:center;gap:8px;margin-top:4px;font-size:14px;line-height:20px;color:#111;}
.fh-pr-r em{flex:none;width:98px;font-style:normal;color:#6B7280;}
.fh-pr-r b{flex:none;width:36px;text-align:right;font-family:var(--num);}
.fh-pr-r.is-cmp b{font-weight:400;}
.fh-tr{flex:1;height:8px;border-radius:3px;background:#F1F5F9;overflow:hidden;}.fh-tr i{display:block;height:8px;border-radius:3px;}
.post-body .rt-tabs-wrap.fc-top{display:flex;align-items:center;gap:8px;}.fc-top>.rt-tabs{flex:1 1 0;min-width:0;}
.fc-ttl{gap:8px !important;font-size:18px;line-height:26px;}.fc-ttl>img{flex:none;width:32px;height:32px;border-radius:50%;}.fc-ttl>.mf-gr{flex:none;}
@media (max-width:389px){.fc-me .rt-tab{padding-left:6px;padding-right:6px;}}
.is-cards>.mf-row.is-rare{border-color:#FDBA74;background:#FFF7ED;}
.fc-hit>span{background:#15803D !important;border-color:#15803D !important;color:#fff !important;}.is-rare .fc-hit>span{background:#fff !important;color:#C2410C !important;border-color:#FDBA74 !important;}.is-rare .mf-st .mf-pt{color:#C2410C;}
.is-hit .mf-st{gap:4px;}.is-hit .mf-st .mf-pt{margin:0;}.is-hit .mf-st .mf-pt+span,.is-hit .mf-st>span+span{margin-left:0 !important;}.fc-hit svg{width:12px;height:12px;margin-right:2px;vertical-align:-1px;}
.post-body .mf ul.mf-list.is-cards{padding-top:0 !important;}
.is-miss :is(.mf-who,.mf-t,.mf-big),.is-miss :is(.mf-who,.mf-t,.mf-big) :not(.mf-tog,.mf-tog *),.is-miss .mf-why{color:#979CA6 !important;}
.is-miss .mf-conf>span{background:transparent !important;border-color:#CBD5E1 !important;}.is-miss .mf-st>span:first-child{background:#fff !important;border-color:#CBD5E1 !important;color:#979CA6 !important;}
.is-cards>.mf-row{margin:0 0 10px;padding:14px;border:1px solid #E2E8F0;border-radius:10px;background:#fff;}.is-cards>.mf-row.is-miss{border-color:#E5E7EB;background:#F7F8FA;}
[data-me-pane][hidden]{display:none !important;}
[data-mi-pop][hidden],[data-fc-now][hidden]{display:none !important;}
</style>"""


# 확정 목업의 연 화면 꼴(M.OPEN_CSS · M.ONE_CSS)을 실제 화면에 맞추는 줄 — 실제 화면의 누름 값은 `down`, 제목 줄은 h1 .post-title-label
OPEN_FIX = """<style>
.mf-side-b .n{font-family:var(--num);color:#6B7280;}
.fc-wait{display:flex;justify-content:center;padding:72px 0;}
.fc-wait span{position:relative;width:56px;height:56px;border-radius:50%;background:#fff;box-shadow:0 2px 10px rgba(0,0,0,.14),0 0 0 1px rgba(0,0,0,.04);display:flex;align-items:center;justify-content:center;}
.fc-wait span::after{content:"";position:absolute;inset:-4px;border-radius:50%;border:3px solid transparent;border-top-color:#DD0000;border-right-color:#111;animation:fc-spin .9s linear infinite;}
.fc-wait svg{width:30px;height:28px;display:block;}
@keyframes fc-spin{to{transform:rotate(360deg);}}
.mf-evx button.mfx-c{width:100%;font:inherit;text-align:left;color:inherit;-webkit-tap-highlight-color:transparent;}
.mf-st-t{margin-left:auto;flex:none;font-size:14px;line-height:20px;}
.post-title-label .mf-hd{vertical-align:middle;}
.mf-fold.is-ev[hidden]{display:none;}
.mf-more{margin:14px 0 0;}.mf-more summary{padding:8px 0;}.mf-more summary b,.mf-more .mf-ev-h b{font-family:var(--num);color:#6B7280;font-weight:700;}
.mf-fold[open] .mf-more:not([open])>summary svg{transform:none;}.mf-more[open]>summary svg{transform:rotate(180deg);}
.mf-ev-h{margin:14px 0 2px;font-size:16px;line-height:24px;font-weight:700;color:#111;}
.mf-ev-p{margin:0;padding:6px 0;font-size:16px;line-height:24px;color:#111;}
.mf-facts li.mf-past-li{padding-left:0;}
/* 근거 팝업 = 모든 팝업과 같은 글씨 19/28 · 소제목 15/22 · 맨 아래 13/19 (디자인 가이드라인 팝업) */
.fc-y{padding-top:14px;font-size:19px;line-height:28px;color:#333;}
.fc-y .rt-pop-p,.fc-y .rt-pop-li *,body:has(#nf-fc) .news-pop .rt-pop-title{word-break:keep-all !important;}
.fc-y-h{display:flex;align-items:center;gap:6px;margin:31px 0 0;font-size:15px;line-height:22px;font-weight:700;color:#111;}
.fc-y-h + .rt-pop-li{margin-top:11px;}
.fc-y-src{margin-top:26px;font-size:13px;line-height:19px;color:#6B7280;}
/* 상승 · 하락 생각 버튼을 누를 때 = 댓글 좋아요 · 싫어요와 같은 모션(움직임 값은 댓글 board.css 의 cvPop · cvBurst · cvDrop) + 숫자 넘어감 */
.mf-side-b{position:relative;}
.mf-side-b.is-pop > span[aria-hidden]{animation:cvPop .45s cubic-bezier(.3,1.6,.5,1);}
.mf-side-b.is-pop::after{content:"";position:absolute;left:var(--cx,23px);top:50%;width:6px;height:6px;margin:-3px 0 0 -3px;border-radius:50%;box-shadow:0 -21px 0 #F87171,18px -11px 0 #FBBF24,19px 10px 0 #F87171,0 21px 0 #FBBF24,-19px 10px 0 #F87171,-18px -11px 0 #FBBF24;opacity:0;pointer-events:none;animation:cvBurst .5s ease-out;}
.mf-side-b[data-side="down"].is-pop::after{border-radius:0 50% 50% 50%;box-shadow:0 -21px 0 #609CEE,18px -11px 0 #BFDBFE,19px 10px 0 #609CEE,0 21px 0 #BFDBFE,-19px 10px 0 #609CEE,-18px -11px 0 #BFDBFE;animation:cvDrop .55s ease-out;}
.mf-side-b .mf-roll{display:inline-grid;height:22px;margin:0;overflow:hidden;vertical-align:bottom;font:inherit;color:inherit !important;}
.mf-side-b .mf-roll i{grid-area:1/1;font:inherit;line-height:22px;text-align:right;animation:mfIn .5s cubic-bezier(.2,.9,.3,1.2) both;}
.mf-side-b .mf-roll i:first-child{animation-name:mfOut;}
.mf-side-b .mf-roll.is-less i{animation-direction:normal;animation-name:mfInDn;}.mf-side-b .mf-roll.is-less i:first-child{animation-name:mfOutDn;}
@keyframes mfIn{from{transform:translateY(100%);}to{transform:none;}}@keyframes mfOut{from{transform:none;}to{transform:translateY(-110%);}}
@keyframes mfInDn{from{transform:translateY(-100%);}to{transform:none;}}@keyframes mfOutDn{from{transform:none;}to{transform:translateY(110%);}}
@media (prefers-reduced-motion:reduce){.mf-side-b.is-pop > span[aria-hidden],.mf-side-b.is-pop::after{animation:none;}.mf-side-b .mf-roll i{animation-duration:.01s;}}
</style>"""


def strip(css):
    """<style> 안의 설명 주석을 뺀다."""
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def label_body():
    """라벨 설명 화면의 본문 — 내 상태 자리([data-fc-me])와 단계마다의 `현재` 표시([data-fc-now])만 비워 둔다."""
    got, frame, g = [], M.frame, M.GRADE_OF[M.ME]
    M.frame, M.GRADE_OF[M.ME] = lambda title, body, *a, **k: got.append(body), 0
    try:
        M.grade_page(empty=True)
    finally:
        M.frame, M.GRADE_OF[M.ME] = frame, g
    h, n = re.subn(r'<a href="mock_myfc_join\.html".*?</a>', "<div data-fc-me></div>", got[0], count=1, flags=re.S)
    first = re.search(r'<a href="mock_myfc_join\.html".*?</a>', got[0], re.S).group(0)
    k = h.count(M.NOW_PILL)
    h = h.replace(M.NOW_PILL, "")
    for i, name in enumerate(M.GRADES):
        a = f"<span>{name}</span></div>"
        if h.count(a) != 1:
            sys.exit(f"[전망] 라벨 설명에서 {name} 자리를 못 찾음")
        h = h.replace(a, f'<span>{name}<span data-fc-now="{i}" hidden>{M.NOW_PILL}</span></span></div>')
    if n != 1 or k != 1:
        sys.exit("[전망] 라벨 설명 화면의 꼴이 바뀜")
    return h, first


def gauges():
    """다음 라벨까지 막대 두 개(작가 지망생 · 신인 작가) — %P% 자리 · %S% 점수. 그 위 단계는 점수로 오르지 않아 막대가 없다."""
    out = []
    for g, (lo, hi) in enumerate(((0, 10), (10, 30))):
        s = lo + 3
        pct = (s - lo) / (hi - lo) * 100
        h = M.cards.range_gauge(lo, hi, pct, lo, lambda v: f"{v}점", "", f"{M.GRADES[g + 1]}까지", f"현재 {s}점", f"{s}점", ends_text=(f"@@E0@@{M.GRADES[g]} {lo}점", f"{M.GRADES[g + 1]} {hi}점@@E1@@"))
        tag = lambda i, side: f'<span style="display:inline-flex;vertical-align:-4px;margin-{side}:4px;">{M.icon(i, 18)}</span>'  # noqa: E731
        h = M.bare_gauge(h).replace("@@E0@@", tag(g, "right")).replace("@@E1@@", tag(g + 1, "left"))
        h, n = re.subn(rf"(?<!\d){pct:.1f}%", "%P%%", h)
        h, m = re.subn(rf"(?<!\d){s}점", "%S%점", h)
        if n < 3 or m < 1:
            sys.exit("[전망] 라벨 막대의 꼴이 바뀜")
        out.append(h)
    return out


def record_card():
    """내 기록 맨 위 카드 — %N% 결과 수 · %H% 맞힌 수 · %S% 점수 · %G% 라벨 막대."""
    b = lambda t: f'<b style="font-weight:700;color:#111;">{t}</b>'  # noqa: E731
    say = (f'<span style="display:block;">맞힌 전망은 %N%건 중 {b("%H%건")}이에요.</span><span style="display:block;margin-top:4px;">총 점수는 {b("%S%점")}이에요.</span>')
    talk = ('<div style="display:flex;align-items:flex-end;gap:10px;"><img src="../../comments/output/stickers/c_down_thumb.webp" alt="" width="72" height="72" style="flex:none;display:block;width:72px;height:72px;">'
            '<div style="position:relative;flex:1 1 auto;min-width:0;background:#fff;border:1px solid #E2E8F0;border-radius:12px;padding:10px 12px;font-size:16px;line-height:24px;color:#333;">'
            '<span aria-hidden="true" style="position:absolute;left:-6px;bottom:18px;width:10px;height:10px;background:#fff;border-left:1px solid #E2E8F0;border-bottom:1px solid #E2E8F0;transform:rotate(45deg);"></span>'
            f"{say}</div></div>")
    return dk.dcard(talk + '%G%', "neutral")


NONE = {"run": ("아직 기다리는 전망이 없습니다", "전망을 적으면 여기에 모입니다", "my_empty_posts"),
        "done": ("아직 결과가 나온 전망이 없습니다", "판정하는 날이 지나면 여기에 모입니다", "mi_empty_profit"),
        "habit": ("아직 분석할 전망이 없습니다", "첫 결과가 나오면 여기에 정리됩니다", "my_empty_report"),
        "who": ("아직 올린 시나리오가 없습니다", "전망을 올리면 여기에 모입니다", "my_empty_posts")}   # 모아 보기 두 탭 · 다른 회원의 기록 — 빈 화면 공통 꼴(mock_my_page.empty_tab)


def my_assets(h, mock):
    """MY 목업(mock_my_page)의 그림 · 제목 글꼴 주소 → 이 페이지에서 읽는 주소. 발행은 그림 창고와 본문에 넣은 글꼴."""
    if mock:
        return h.replace('"img/', '"../../my-stocks/output/img/').replace("url('fonts/", "url('../../my-stocks/output/fonts/")
    font = base64.b64encode(open(os.path.join(EXP, "my-stocks", "output", "fonts", "my_fc_title.woff"), "rb").read()).decode()
    return h.replace('"img/', f'"{IMG}my/').replace("../../mock-invest/output/img/", IMG + "my/").replace("fonts/my_fc_title.woff", "data:font/woff;base64," + font)


def blank(name, mock):
    t, s, img = NONE[name]
    return my_assets(MYP.MY.empty_tab(t, s, (MYP.MY.MI_IMG if img.startswith("mi_") else MYP.MY.MY_IMG).format(img)), mock)


def fc_pop(key, title, char, lines, ok):
    """확인 창 — 가이드 `버튼 있는 알림창` 값: 폭 화면 − 64 · 안쪽 위아래 35 · 캐릭터 80 · 글자와 10 · 묶음 가운데(5 위로) · 점 목록은 왼쪽 · 버튼 높이 46."""
    lis = "".join(dk.dot_li(t, margin="0 0 8px") for t in lines)
    return (f'<div data-mi-pop="{key}" hidden style="position:fixed;inset:0;z-index:60;background:rgba(15,23,42,.45);display:flex;align-items:center;justify-content:center;padding:16px;overscroll-behavior:contain;touch-action:none;">'
            f'<div class="fc-dlg"><div class="fc-dlg-h"><img src="{MYP.MY.STK.format(char)}" alt="" width="80" height="80"><span>{title}</span></div><ul>{lis}</ul>'
            f'<span class="cv-tbtns"><button class="cv-tno" type="button" data-mi-close="1">취소</button><button class="cv-tyes" type="button" data-mi-close="1">{ok}</button></span></div></div>')


def habit_parts():
    """내 전망 분석(forecast_habit.js)이 쓰는 조각 — 질문 카드 · 그래프 제목 · 분석이 말풍선. %Q% 질문 · %A% 답 · %H% 내용."""
    return {"card": M.cards.question_card("%Q%", "%A%", "neutral", "#111", [("%H%", "html")], opened=True), "title": f"{dk.CHART_TITLE_M}%T%</span>",
            "say": M.says("%S%"), "top": '<div style="margin:16px 0 14px;">' + M.cheer_bubble("%1%", "%2%", img="grade/mid_question.webp", alt="분석이") + "</div>"}


def candle_shell():
    """봉차트 카드의 빈 틀 — 목업 · 종목 페이지와 같은 candle_chart.card 에서 자료만 뺀 것. 자료는 forecast_page.js 의 charts 가 채운다."""
    h = M.candle_chart.card("", [{"day": f"2026-01-{i:02d}", "close": 1} for i in range(1, 21)], title="")
    h, n = re.subn(r'data-candle="[^"]*"', 'data-fc-candle="1"', h)
    if n != 1:
        sys.exit("[전망] 봉차트 카드 틀이 바뀜")
    return h


def kit(mock):
    here = MOCK if mock else f"/p/{KEY}.html"
    label, first = label_body()
    first = first.replace("mock_myfc_join.html", here + "?write=1")
    empty = lambda t: f'<p class="fc-none">{t}</p>'  # noqa: E731
    arrow = lambda path: f'<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="{path}"/></svg>'  # noqa: E731
    pop = fc_pop
    clip = re.search(r"var CLIP='(.*?)';", WR.JS).group(1)
    k = {"habit": habit_parts(), "here": here, "data": PUB if mock else "https://board.newfact.app/", "n10": PUB if mock else "", "why": PUB if mock else "",
         "up": dk.UP, "down": dk.DOWN, "multi": dk.MULTI, "logo": dk.LOGO_BASE, "logoVer": dk.LOGO_VER, "badge": dk.BADGE_COLORS, "tip": dk.tip("%T%"),
         "face": M.AV if mock else IMG + "board/avatars/", "people": M.CHAR_PAGE if mock else "/p/investors.html", "crown": M.mc.CROWN.replace('width="14" height="14"', 'width="18" height="18"'),
         "index": {c: n for _, c, n in INDEX}, "indexOrder": [[m, c] for m, c, _ in INDEX], "sector": {"us": S.ETF["us"], "kr": {**S.ETF["kr"], **S.GROUP}}, "hot": HOT, "quick": QUICK, "pickMax": M.PICK_MAX,
         "pill": {"hit": dk.pill("맞음", "good", bare=True), "miss": dk.pill("틀림", "area", bare=True), "none": dk.pill("판정 못 함", "neutral", bare=True)},
         "conf": {c: dk.pill(M.CONF_NAME[c], M.CONF_KIND[c], bare=True) for c in (1, 2, 3)}, "confName": M.CONF_NAME, "sendIcon": LINE.format('<path d="M14 2 7.2 8.8M14 2 9.7 14 7.2 8.8 2 6.3z"/>'), "regIcon": LINE.format('<path d="M13.9 7.2A6 6 0 1 1 10.6 2.6"/><path d="M5.4 7.6l2.3 2.3 6.3-6.6"/>'), "confIcon": [dk.soft_icon("t_defense", bg="#FEE6CA", ink="#D93025"), dk.soft_icon("t_defense", bg="#D6E8FE", ink="#1A73E8")],
         "star": M.STAR, "fold": dk.fold_btn(), "pen": M.PEN, "candle": candle_shell(), "small": M.SMALL_LINE, "smallWrite": M.SMALL_WRITE, "arrow": [arrow("M10 3 5 8l5 5"), arrow("M6 3l5 5-5 5")],
         "lvIcon": [M.grade_icon(g, 20) for g in range(8)], "lvName": [f'<span style="display:inline-flex;margin-right:4px;">{M.icon(g, 18)}</span>{n}' for g, n in enumerate(M.GRADES)],
         "gauge": gauges(), "card": record_card(), "label": label, "first": first,
         "cheer": [M.cheer_bubble(f'{M.GRADES[g + 1]}까지 <span style="color:#111;font-weight:700;">%L%점</span> 남았습니다.', "신인 작가 데뷔가 코앞입니다!" if g == 0 else "카메라를 들 날이 다가옵니다!") for g in (0, 1)],
         "whyFace": {"up": "../../comments/output/stickers/c_up_tablet.webp", "dn": "../../comments/output/stickers/c_down_middle.webp"}, "clip": clip,
         "thumb": {"up": M.mc.UP_ICON, "down": M.mc.DOWN_ICON},
         # 전망을 연 화면 · 목록의 확정 목업 꼴(12-30) — 큰 방향 삼각형 · 근거 줄 출처 라벨 · 근거 칸 제목 · 생각 버튼 아이콘
         "tri": dk.tri_span(True, 26).replace("▲", "%A%"), "triSmall": dk.tri_span(True, 16).replace("▲", "%A%"),
         "srcPill": re.search(r"^<span[^>]*>(.*)</span>$", dk.pill_row(dk.pill("%T%", "neutral", bare=True))).group(1), "pillRow": dk.pill_row("%P%"),
         "evHead": {"up": M.ev_head("news", "시나리오 근거", "up"), "dn": M.ev_head("news", "시나리오 근거", "dn"), "clock": M.ev_head("clock", "지난 기록", "gray")},   # 근거 칸 제목 = 전망 방향 색(12-31)
         "partHead": {k: FP.head(k, "%T%") for k in FP.HEAD},   # 가상 투자자 글의 묶음 제목(호재 소식 · 악재 소식 · 시장 상황)
         "sideIcon": {"up": dk.soft_icon("trend", bg="#FDE8E8", ink="#B91C1C"), "down": dk.soft_icon("trend_down", bg="#DCE9FC", ink="#1D4ED8")},
         "asker": {k: UPS.format(n) for k, n in ASKER.items()},
         "none": {n: blank(n, mock) for n in NONE}, "intro": my_assets(MYP.MY.fc_empty(here + "?write=1", here), mock), "wait": '<div class="fc-wait" role="status" aria-label="불러오는 중입니다"><span><svg viewBox="0 0 126 116" aria-hidden="true"><path d="M66.228 0H115.534L51.9111 59.1757H0L66.228 0Z" fill="#111"/><path d="M126 53.9424L66.4091 115.131H14.0898L76.0954 53.9424H126Z" fill="#DD0000"/></svg></span></div>',   # 페이지 넘김 로딩 표시와 같은 꼴(흰 원 + 로고, 둘레가 돈다)
         "popi": M.POP_ICO, "popHead": dk.soft_icon("bars"),
         "pops": {"why": M.mc.win("fcwhy", "이유 찾기", '<div class="mfx-pop-host"></div><div class="cv-btns"><button type="button" class="cv-yes" data-win-close>선택</button></div>', cls="mfx-pop"),
                  "send": pop("send", "이 시나리오로<br>등록할까요?", "up_walk", [KEEP, "등록하시면 모두에게 공개됩니다."], "등록"),
                  "report": pop("report", "이 전망을<br>신고할까요?", "mid_explain", ["신고가 3번 쌓이면 자동으로 가려집니다."], "신고")},
         "cal": {"off": {"kr": MC.KR_HOLIDAYS, "us": MC.US_HOLIDAYS}, "half": MC.US_HALF_DAYS, "exam": MC.KR_EXAM_DAYS}}
    if M.GRADES[1] != "신인 작가":
        sys.exit("[전망] 라벨 이름이 바뀜")
    return k


def fix(h):
    """목업 그림 주소 → 실제 주소."""
    h = h.replace("../../comments/output/stickers/", IMG + "board/stickers/")
    return re.sub(r"(?<![\w/])grade/(?=[\w]+\.(?:webp|png))", IMG + "fc/", h)


def body(mock=False):
    js = [open(os.path.join(d, f), encoding="utf-8").read() for f, d in (("page_kit.js", EXP), ("candle_chart.js", EXP), ("settle.js", os.path.join(EXP, "mock-invest")), ("forecast_habit.js", HERE), ("forecast_page.js", HERE))]
    data = json.dumps(kit(mock), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    pops = "".join(l for l in re.findall(r"[^\n]*\n", M.mc.CSS) if re.search(r"cv-tdlg|cv-tbtns|cv-tno|cv-tyes|cv-win|cv-btns|cv-yes", l)).replace("<style>", "")
    joined = "".join(r.strip() for r in re.findall(r"[^{}<>]*\.sl-joined[^{}]*\{[^}]*\}", MYP.SL.CSS))   # 외곽선 하위 탭 꼴 = 종목 모아보기 그대로
    css = strip(M.CSS + WR.CSS) + strip(f"<style>{pops}{joined}</style>") + CSS + strip(M.OPEN_CSS + M.ONE_CSS + WR.CHAR_CSS) + OPEN_FIX
    h = (f'{SI.tag(SI.BASE + "share_page_scenario.jpg")}{css}<div class="mf" data-design="2"><div id="nf-fc"></div></div>\n<script>\nwindow.NF_FC_K={data};\n</script>\n' + "\n".join(f"<script>\n{j}\n</script>" for j in js))
    return h if mock else fix(h)


# ---------------------------------------------------------------- 목업 자료 — 예시 전망을 서버 · 판정 실행이 만드는 파일과 같은 꼴로

def mock_counts(x):
    """목업 수 — [상승이라고 생각, 하락이라고 생각, 좋아요, 싫어요]. 정하는 법은 확정 목업(M.sides · M.mc.counts)과 같다."""
    h = sum(ord(ch) * (i + 1) for i, ch in enumerate(x["id"]))
    same, other = 3 + h % 17, h % 6
    return [*((same, other) if x["way"] == "up" else (other, same)), *M.mc.counts(x["id"])]


def mock_data(dst):
    codes = {n: (m, c, "index") for m, c, n in INDEX}
    codes.update({n: ("kr" if s.endswith((".KS", ".KQ")) else "us", s.split(".")[0], "stock") for n, s in M.SYMS.items()})
    names = {**{("us", n): c for c, n in S.ETF["us"].items()}, **{("kr", n): c for c, n in {**S.ETF["kr"], **S.GROUP}.items()}}
    for x in M.IND:
        c = names.get((x["m"], x["name"].replace(" 업종", "")))
        if c:
            codes[x["full"]] = (x["m"], c, "sector")
    pids, items, evs = {}, [], {}
    b36 = lambda n: "" if not n else b36(n // 36) + "0123456789abcdefghijklmnopqrstuvwxyz"[n % 36]  # noqa: E731
    rows = [(f, None) for f in M.FC] + [((M.ME, t, u, p, d, until, r, "예시로 넣은 지난 전망입니다."), wrote) for t, u, p, d, until, r, wrote in M.MINE_OLD]
    for i, (f, w) in enumerate(rows):
        nick, tgt, up, pct, days, until, state, text = f
        if tgt not in codes:
            continue
        pid = "pidme0000000" if nick == M.ME else pids.setdefault(nick, "pid" + b36(36 ** 8 + len(pids) * 7919)[-9:].rjust(9, "0"))
        mo, d = map(int, (w or M.written(f)).split("."))
        at = dt.datetime(2026, mo, d, 10, i % 60, tzinfo=dt.timezone(dt.timedelta(hours=9)))
        m, code, kind = codes[tgt]
        x = {"id": f"{pid}-{b36(int(at.timestamp() * 1000))}", "pid": pid, "nick": nick, "kind": kind, "mkt": m, "code": code, "way": "up" if up else "down", "pct": pct, "days": days, "at": int(at.timestamp() * 1000), "rule": 1, "text": text}
        if nick in M.INV:
            inv = M.INV[nick]
            x.update(char=True, ava=inv["ava"], title=inv["title"], **({"conf": inv["conf"]} if inv.get("conf") else {}))
            if inv.get("ev"):      # 근거 파일(e/전망번호.json) — forecast_ai.evidence 와 같은 꼴
                iso = lambda d: "2026-{:02d}-{:02d}".format(*map(int, d.split(".")))  # noqa: E731
                rec = M.rec_short(inv)
                y = lambda w: {k: w[k] for k in ("lead", "rows", "src") if w and w.get(k)} or None  # noqa: E731 — 실제 화면의 풀이 = 글 · 값 줄 · 기준(그래프는 목업에만)
                evs[x["id"]] = {"v": 1, "same": [{"d": iso(e["d"]), "t": e["t"], "k": e["k"], **({"y": y(e.get("y"))} if y(e.get("y")) else {})} for e in M.same_side(inv)],
                                **({"trig": {"d": iso(inv["trig_day"]), "t": inv["trig_t"], **({"y": y(inv.get("trig_y"))} if y(inv.get("trig_y")) else {})}} if (inv["trig_d"] == "up") == inv["up"] else {}),
                                **({"rec": rec, **({"rec_y": y(inv.get("rec_y"))} if y(inv.get("rec_y")) else {})} if rec else {})}
                if inv.get("more"):       # 글이 쓰지 않은 줄(접어 둠) — forecast_ai.evidence 의 more 그대로
                    evs[x["id"]]["more"] = inv["more"]
                if inv.get("parts"):      # 글 묶음(문단 · 묶음 제목 · 그래프) — forecast_parts.build 가 만든 조각 그대로
                    evs[x["id"]]["parts"] = inv["parts"]
        else:
            x.update(ava=M.mc.ava_of(nick), conf=M.CONF_OF.get(i, 2))
            why = [{"c": "", "s": l["s"], "t": l["t"], "d": "2026-{:02d}-{:02d}".format(*map(int, l["d"].split(".")))} for l in M.facts(tgt, up, many=i == 0)]
            if why:
                x["why"] = why
        umo, ud = map(int, until.split("."))
        end = dt.date(2027 if umo < mo else 2026, umo, ud)
        n = M.n10(tgt, up, pct, days)
        x.update(base={"day": at.date().isoformat(), "close": 100}, until=(end - dt.timedelta(days=m == "us")).isoformat(), n=n)
        if tgt in M.SMALL:
            x["small"] = True
        if state != "run":
            res = {"state": state, "day": end.isoformat()}
            if not x.get("small"):
                res["pts"] = max(1, 10 - n) if state == "hit" else 0
            if state == "hit" and n <= 2:
                res["rare"] = True
            x["res"] = res
        items.append(x)
    items.sort(key=lambda x: -x["at"])
    shutil.rmtree(dst, ignore_errors=True)

    def save(p, o):
        p = os.path.join(dst, p)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fp:
            json.dump(o, fp, ensure_ascii=False, separators=(",", ":"))
    save("v1/fc/new.json", {"v": 1, "items": items[:100]})
    for k, e in evs.items():
        save(f"v1/fc/e/{k}.json", e)
    for pid in {x["pid"] for x in items}:
        me = [x for x in items if x["pid"] == pid]
        save(f"v1/fc/r/{pid}.json", {"v": 1, "n": {x["id"]: mock_counts(x) for x in me}})
        save(f"v1/fc/m/{pid}.json", {"v": 1, "pid": pid, "nick": me[0]["nick"], "open": [x for x in me if "res" not in x], "done": [x for x in me if "res" in x]})
    for m, c in {(x["mkt"], x["code"]) for x in items}:
        save(f"v1/fc/t/{m}/{c.replace('^', '_')}.json", {"v": 1, "mkt": m, "code": c, "items": [x for x in items if (x["mkt"], x["code"]) == (m, c)]})
    save("v1/fc/mark.json", {"v": 1, "lv": {pids[n]: g for n, g in M.GRADE_OF.items() if n in pids and g}, "big": {"kr": ["005930", "000660", "066570"], "us": ["NVDA", "TSLA", "AAPL", "SBUX", "V", "REGN"]}})
    for m, fs in json.load(open(os.path.join(HERE, "why_files.json"), encoding="utf-8")).items():   # 이유 파일 견본(why_rows.py 가 12-29 기록으로 만든 것) — 실제 값은 quick-kr · quick-us 의 _why/
        for c, f in fs.items():
            save(f"{m}/_why/{c}.json", f)
    order = [(w, p, d) for d in (20, 40, 60) for w in "ud" for p in M.STEPS]
    for m in ("kr", "us"):    # `10번 중 n번` 표 — 목업에 있는 대상만(실제 값은 quick-kr · quick-us 의 _n10.json)
        rs = {}
        for name, (mk, code, _) in codes.items():
            r = M.RATES.get(name) or {}
            if mk == m and all(f"{w}{p}_{d}" in r for w, p, d in order):
                rs[code] = "".join("x" if r[f"{w}{p}_{d}"] == 10 else str(r[f"{w}{p}_{d}"]) for w, p, d in order)
        save(f"{m}_n10.json", {"v": 2, "steps": list(M.STEPS), "days": [20, 40, 60], "rows": rs})
    return len(items)


def mock_mine():
    """내 전망 예시 둘 — (한 건, 결과 없음) · (여덟 달 동안 쌓인 것). 정한 씨앗으로 만든 가짜 기록이고 화면의 수는 모두 여기서 센다."""
    import random
    r, kst = random.Random(77), dt.timezone(dt.timedelta(hours=9))
    why = json.load(open(os.path.join(HERE, "why_files.json"), encoding="utf-8"))
    pool = {s: [x for m in why.values() for f in m.values() for x in f["r"] if x["s"] == s] for s in ("up", "dn")}
    code = {"삼성전자": ("kr", "005930", "stock"), "SK하이닉스": ("kr", "000660", "stock"), "엔비디아": ("us", "NVDA", "stock"), "테슬라": ("us", "TSLA", "stock"), "애플": ("us", "AAPL", "stock"),
            "코스피": ("kr", "^KS11", "index"), "나스닥": ("us", "^IXIC", "index")}
    up_rate = {"삼성전자": .9, "SK하이닉스": 1, "엔비디아": 1, "테슬라": 0, "애플": .6, "코스피": .5, "나스닥": .7}
    pick = {"요즘 일어난 일": 7, "주가 움직임": 5, "업계 사정": 4, "시장 분위기": 3, "회사 실적": 2}

    def one(t, up, day, days):
        m, c, kind = code[t]
        pct = next((p for p in M.STEPS if f"{'u' if up else 'd'}{p}_{days}" in M.RATES[t] and M.n10(t, up, p, days) <= r.choice((4, 6, 6))), 10)
        at = int(dt.datetime(day.year, day.month, day.day, 21, r.randrange(60), tzinfo=kst).timestamp() * 1000)
        ws = []
        for cat in dict.fromkeys(r.choices(list(pick), weights=list(pick.values()), k=r.choice((0, 1, 2, 2, 3)))):
            xs = [x for x in pool["up" if up else "dn"] if x["c"] == cat]
            if xs:
                ws.append({"c": cat, "s": "up" if up else "dn", "t": r.choice(xs)["t"], "d": day.isoformat()})
        x = {"id": f"pidme0000000-{at:x}"[:21], "pid": "pidme0000000", "nick": M.ME, "ava": M.mc.ME_AVA, "kind": kind, "mkt": m, "code": c, "way": "up" if up else "down", "pct": pct, "days": days, "at": at, "rule": 1,
             "text": "예시로 넣은 전망입니다.", "conf": r.choice((1, 2, 2, 3, 3)), "n": M.n10(t, up, pct, days), "until": (day + dt.timedelta(days=days * 7 // 5 + 2)).isoformat()}
        if ws:
            x["why"] = ws
        return x
    today, day, last, got = dt.date(2026, 12, 29), dt.date(2026, 5, 4), {}, []
    while day < today:
        t = r.choices(list(code), weights=(8, 5, 8, 6, 3, 5, 3))[0]
        days = r.choice((20, 20, 20, 40, 60))
        if last.get((t, days), "") < day.isoformat():
            x = one(t, r.random() < up_rate[t], day, days)
            last[(t, days)] = x["until"]
            if x["until"] <= today.isoformat():
                win = r.random() < x["n"] / 10 - (.05 if x["way"] == "up" else .2)
                x["res"] = {"state": "hit" if win else "miss", "day": x["until"], "pts": max(1, 10 - x["n"]) if win else 0}
                if win and x["n"] <= 2:
                    x["res"]["rare"] = True
            got.append(x)
        day += dt.timedelta(days=r.choice((3, 5, 6, 8)))
    first = one("삼성전자", True, today, 20)
    f = lambda xs: {"v": 1, "pid": "pidme0000000", "nick": M.ME, "open": [x for x in xs if "res" not in x], "done": [x for x in xs if "res" in x]}  # noqa: E731
    return f([first]), f(got)


def mine_script(o):
    """내 기록 파일만 예시로 바꿔 답한다 — 나머지 자료는 실제 목업 파일."""
    s = sum(x["res"]["pts"] for x in o["done"])
    mark = {"v": 1, "lv": {"pidme0000000": 2 if s >= 30 else 1 if s >= 10 else 0}, "big": {"kr": ["005930", "000660"], "us": ["NVDA", "TSLA", "AAPL"]}}
    return ('<script>if(!location.search)history.replaceState(null,"","?me=1"+location.hash);(function(r){window.fetch=function(u,o){if(/fc\\/mark/.test(String(u)))return Promise.resolve(new Response(\'' + json.dumps(mark) + '\'));return /fc\\/m\\/pidme0000000/.test(String(u))?Promise.resolve(new Response(JSON.stringify('
            + json.dumps(o, ensure_ascii=False).replace("</", "<\\/") + '))):r(u,o);};})(window.fetch.bind(window));</script>')


def mock_board():
    """실제 댓글 코드(board.js)와 가짜 로그인 · 가짜 서버(fakeapi.js) — 로그인 · 등록 · 신고까지 눌러 볼 수 있다."""
    css, js, fake = (open(os.path.join(EXP, "comments", "board", f), encoding="utf-8").read().replace("</script", "<\\/script") for f in ("board.css", "board.js", "test/fakeapi.js"))
    first = ('if(!/fakeapi=/.test(location.search)){var u=sessionStorage.getItem("fc-who")||"member";history.replaceState(null,"",location.pathname+(location.search?location.search+"&":"?")+"fakeapi="+u+location.hash);}else sessionStorage.setItem("fc-who",new URLSearchParams(location.search).get("fakeapi"));'
             f'window.NF_BOARD_DATA="{PUB}";')
    lock = '(function(a){Object.defineProperty(window,"NFAuth",{get:function(){return a;},set:function(){}});})(window.NFAuth);'   # 목업 틀의 테마 코드가 진짜 로그인으로 덮어쓰지 않게
    return f"<style>{css}</style><script>{first}\n{fake}\n{lock}</script>", f"<script>{js}</script>"


def missing_images(h):
    bad = []
    for u in sorted(set(re.findall(re.escape(IMG) + r"(?:fc|my)/\w+\.\w+", h))):
        try:
            urllib.request.urlopen(urllib.request.Request(u, method="HEAD", headers={"User-Agent": "Newfact/1.0"}), timeout=20)
        except OSError:
            bad.append(u)
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--mock", action="store_true")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.mock:
        px = WR._parts_inv()      # 글 묶음 견본(운영 전망 한 줄 + AI 답) — 실제 스크립트가 조각을 그리는지 본다
        M.INV[px["name"]] = px
        M.FC.append((px["name"], px["target"], px["up"], px["pct"], px["days"], px["until"], "run", px["text"]))
        n = mock_data(os.path.join(OUT, PUB))
        before, after = mock_board()
        page = body(True)
        one, many = mock_mine()
        for name, go in ((MOCK, ""), (MOCK_ONE, mine_script(one)), (MOCK_MANY, mine_script(many)), (MOCK_WRITE, '<script>if(!/write=/.test(location.search))history.replaceState(null,"","?write=1");</script>'), (MOCK_EMPTY, '<script>if(!location.search)history.replaceState(null,"","?me=1&fakeapi=empty");</script>')):
            path, pg = MYP.live_mock(go + before + page + after, os.path.join(OUT, name), TITLE)
            pg = pg.replace("path === '/p/scenario.html'", "/mock_myfc-live[^/]*$/.test(path)").replace("'/p/scenario.html", f"'{MOCK}")   # 하단 메뉴 `내 전망` 칸도 목업 안에서
            with open(path, "w", encoding="utf-8") as f:
                f.write(pg)
        print("[전망] 목업", path, "· 예시 전망", n)
        return
    b = dk.safe_js(body())
    left = re.findall(r'(?:\.\./|["\'(]grade/|mock_)[^"\')\s]{0,60}', b)
    if left:
        sys.exit(f"목업 주소가 남음: {sorted(set(left))[:5]}")
    with open(BODY, "w", encoding="utf-8") as f:
        f.write(b)
    print(f"[전망] 본문 {len(b.encode()) / 1024:.0f}KB")
    if a.dry:
        return
    bad = missing_images(b)
    if bad:
        sys.exit(f"[전망] 그림이 아직 없음 {len(bad)}개: {bad[:3]}")
    import publish_pages as PP
    sys.exit(0 if PP.publish_one(KEY, TITLE, BODY, os.path.join(HERE, "data"), "fc_") else 1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from dotenv import load_dotenv
    load_dotenv(os.path.join(EXP, "..", ".env"))
    main()
