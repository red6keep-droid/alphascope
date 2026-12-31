"""내가 생각한 전망 시나리오 — 적기 화면 다시 짠 시안 셋 (지금 적기 화면 mock_myfc_write.html 은 그대로 둔다).

    python experiments/my-forecast/mock_write_alts.py

독자 쪽에서 본 순서: 대상 → 무슨 일이 있나(근거) → 그래서 결론(방향 → 폭 · 기간). 폭 · 기간을 근거보다 먼저 묻지 않는다.
  mock_myfc_write-a.html  A 이야기 먼저(채택) — 대상 → 어떤 시나리오입니까(내 글 먼저) + `근거 찾기`(첨부처럼: 창에서 상승 근거 · 하락 근거 → 분류 칸 → 색 카드로 찾아 붙임) → 그래서 결론 → 대본 한 줄 · 등록
  mock_myfc_write-b.html  B 한 번에 한 질문 — 질문 하나씩 넘기고, 위에 답한 것이 칸으로 남아 눌러 고침
  mock_myfc_write-c.html  C 대본 한 줄 — 문장의 빈칸을 아무 순서로 눌러 채우고 언제든 바꿈, 아래에 `왜냐하면`
  mock_myfc_write-d.html  D 대화 — 분석이가 묻고 내 캐릭터(우선 하락이)가 답하는 채팅: 대상 → 시나리오 · 근거 찾기 → 방향 → 폭 · 기간 → 정리 · 등록, 내 말풍선을 누르면 그 질문으로
대상 찾기는 넷 다 한 칸(지수 · 업종 · 종목을 한 번에 찾음 — `무엇을 전망` 단계 없음). 재료 = materials.json(build_materials.py), 과거 기록 = rates.json.
"""
import html
import json
import re
import os
import sys

import mock_my_forecast as M
import design_kit as dk

# 화살표가 여는 데이터 화면 = output/src/ 사본(12-03) — 원본 폴더(kr-market-report · daily-report · kr-stocks output)는 git 제외라 다른 PC 에 없다.
# 사본 새로 = cp kr-market-report/output/kr_report_mock.html → src/kr_report.html · daily-report/output/daily_mock.html → src/daily.html · kr-stocks/output/000660 · 005930.html
# 사본에 든 Firebase 웹 키는 지운다(커밋 훅 헌법 제11조 검사): sed -i '' -E 's/AIza[0-9A-Za-z_-]{30,}/KEY_REMOVED_IN_COPY/g' output/src/*.html

CSS = """<style>
.mfx-sec{margin:0 0 30px;}
.mfx-sec[hidden]{display:none;}
.mfx-q{margin:0 0 10px;font-size:18px;line-height:27px;font-weight:700;color:#111;}
.mfx-sub{margin:18px 0 6px;font-size:14px;line-height:20px;font-weight:700;color:#6B7280;}
.mfx-quick{margin:10px 0 0;}
.mfx-tally{margin:10px 0 0;font-size:14px;line-height:20px;color:#6B7280;}
.mfx-tally b{font-weight:700;}.mfx-tally .u{color:#D93025;}.mfx-tally .d{color:#1A73E8;}
.mfx-gap{margin-top:12px;}
.mfx-card{padding:16px 14px;border:1px solid #111;border-radius:12px;background:#fff;}
.mfx-card p{margin:0;}
.mfx-line{font-size:19px;line-height:31px;font-weight:700;color:#111;word-break:keep-all;}
.mfx-line .u{color:#D93025;}.mfx-line .d{color:#1A73E8;}
.mfx-past{margin-top:8px !important;font-size:15px;line-height:22px;color:#333;}
.mfx-past b{font-family:var(--num);}
.post-body .mf ul.mfx-why{list-style:none;margin:12px 0 0;padding:12px 0 0;border-top:1px solid #E2E8F0;}
.mfx-why li{position:relative;margin:4px 0 0;padding-left:12px;font-size:15px;line-height:22px;color:#333;}
.mfx-why li:first-child{margin-top:0;}
.mfx-why li::before{content:"";position:absolute;left:0;top:10px;width:3px;height:3px;border-radius:50%;background:#111;}
/* A 재료 카드 — 세부마다 카드 하나, 색 = 가이드 강조 카드(design_kit.CARD_DIR): 상승 쪽 #FFF7EE · #FEE6CA · 하락 쪽 #EFF6FF · #D6E8FE · 방향 없는 사실 #F8FAFC · #E2E8F0. 카드 전체가 누르는 자리 */
.mfx-cards{display:flex;flex-direction:column;gap:8px;margin:12px 0 0;}
/* 이유 카드(12-02 밤 사용자) — 창 안은 모두 고른 쪽 이유라 ▲▼ 없음. 체크 선은 왼쪽: 안 고름 = 중립 카드(#F8FAFC · #E2E8F0) + 연한 회색 체크, 고름 = 주황 카드(상승 쪽 강조 카드 색) + 빨간 체크 / 내릴 만한 이유 창은 파랑 */
.mfx-c{position:relative;display:block;width:100%;box-sizing:border-box;margin:0;padding:14px 14px 14px 48px;border:1px solid #E2E8F0;border-radius:10px;background:#F8FAFC;font:inherit;text-align:left;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.mfx-c-n{display:block;margin:0 0 4px;font-size:14px;line-height:20px;color:#475569;}
.mfx-c-t{display:block;font-size:17px;line-height:26px;font-weight:700;color:#111;}
.mfx-c-s{display:block;margin:4px 0 0;font-size:14px;line-height:20px;color:#475569;}
.mfx-c::after{content:"";position:absolute;left:14px;top:50%;width:24px;height:24px;margin-top:-12px;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M5 12l5 5L19 7' fill='none' stroke='%23CBD5E1' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/24px 24px no-repeat;}
.mfx-c.is-up[aria-pressed="true"]{background:#FFF7EE;border-color:#FEE6CA;}.mfx-c.is-up[aria-pressed="true"]::after{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M5 12l5 5L19 7' fill='none' stroke='%23D93025' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E");}
.mfx-c.is-dn[aria-pressed="true"]{background:#EFF6FF;border-color:#D6E8FE;}.mfx-c.is-dn[aria-pressed="true"]::after{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M5 12l5 5L19 7' fill='none' stroke='%231A73E8' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E");}
.mfx-c.has-go{padding-right:48px;}
.mfx-go{position:absolute;right:2px;top:50%;width:44px;height:44px;margin-top:-22px;display:block;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20'%3E%3Cpath d='M7.5 4.5L13 10l-5.5 5.5' fill='none' stroke='%236B7280' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/20px 20px no-repeat;-webkit-tap-highlight-color:transparent;}
.mfx-go:active{opacity:.55;}
/* 12-03 사용자: 이유를 고르는 중에 다른 화면으로 빠져나가면 안 됨 → 근거 자세히 = 펼침 · 팝업 위 팝업 두 시안 견주기(창 맨 위 점선 칸에서 바꿈) */
.mfx-go{cursor:pointer;}
.mfx-go.is-fold{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20'%3E%3Cpath d='M4.5 7.5L10 13l5.5-5.5' fill='none' stroke='%236B7280' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E");}
.mfx-go.is-fold[aria-expanded="true"]{transform:rotate(180deg);}
.mfx-c.is-open{border-radius:10px 10px 0 0;}
.mfx-more{margin:-8px 0 0;padding:10px;border:1px solid #E2E8F0;border-top:0;border-radius:0 0 10px 10px;background:#fff;}
/* 근거 풀이(12-03 사용자: 페이지가 아니라 그 문장 하나의 자세한 설명) — 작은 그래프 · 숫자 줄 · 기준 풀이 · 출처 */
.mfx-y-ttl{margin:0 0 6px;font-size:13px;line-height:19px;font-weight:700;color:#475569;}
.mfx-y-svg{display:block;width:100%;height:auto;margin:0 0 10px;}
.mfx-y-bar{display:grid;grid-template-columns:78px 1fr auto;align-items:center;gap:8px;margin:0 0 7px;font-size:13px;line-height:17px;color:#475569;}   /* 12-03 사용자: 세로 10% 작게 → 12-03 밤 막대 20% 더 작게 · 줄 사이 20% 넓게(정수 px) */
.mfx-y-bar .tr{position:relative;height:8px;border-radius:3px;background:#F1F5F9;}
.mfx-y-bar .tr i{position:absolute;left:0;top:0;bottom:0;border-radius:3px;background:#94A3B8;}
.mfx-y-bar .tr i.up{background:#ED8E87;}.mfx-y-bar .tr i.dn{background:#82B1F0;}   /* 우리 막대 증감 색(가이드라인 ① 오름 · 내림) */
.mfx-y-bar .tr b{position:absolute;top:-3px;bottom:-3px;width:0;border-left:2px dashed #111;}
.mfx-y-bar em{font-style:normal;font-weight:700;color:#111;font-family:var(--num);}
.mfx-y-lg{margin:-2px 0 10px;font-size:12px;line-height:17px;color:#6B7280;}
.post-body .mf dl.mfx-y-rows,dl.mfx-y-rows{margin:0 0 10px;padding:0;}
.mfx-y-rows div{display:flex;justify-content:space-between;gap:10px;padding:5px 0;border-bottom:1px solid #F1F5F9;font-size:14px;line-height:20px;}
.mfx-y-rows dt{flex:none;margin:0;color:#6B7280;}.mfx-y-rows dd{margin:0;text-align:right;font-weight:700;color:#111;}
.mfx-y-chart{margin:0 0 12px -10px;}
.post-body .mf ol.mfx-y-steps,ol.mfx-y-steps{margin:0 0 10px;padding:0;list-style:none;}   /* 12-03 사용자: 좌우 여백 같게 — 테마 ol 왼쪽 들여쓰기 24 가 덮던 것 */
.mfx-y-steps li{display:flex;align-items:baseline;gap:8px;margin:0 0 6px;padding:8px 10px;border:1px solid #E2E8F0;border-radius:8px;font-size:14px;line-height:20px;color:#6B7280;}
.mfx-y-steps li b{flex:none;font-weight:700;color:#475569;}
.mfx-y-steps li span{flex:1;min-width:0;}
.mfx-y-steps li.is-on{border-color:#1A73E8;background:#EFF6FF;color:#111;}.mfx-y-steps li.is-on b{color:#1A73E8;}
.mfx-y-steps li.is-on.up{border-color:#D93025;background:#FFF5F5;}.mfx-y-steps li.is-on.up b{color:#D93025;}
.mfx-y-steps li em{flex:none;font-style:normal;font-size:12px;line-height:18px;padding:0 7px;border-radius:9px;background:#1A73E8;color:#fff;font-weight:700;}
.mfx-y-steps li.up em{background:#D93025;}
.mfx-y-lead{margin:0 0 8px !important;font-size:15px;line-height:23px;font-weight:700;color:#111;}
.mfx-y-note{margin:0 0 8px !important;font-size:14px;line-height:21px;color:#333;}
.mfx-y-note.is-mk{display:flex;gap:4px;}.mfx-y-note.is-mk i{flex:none;font-style:normal;}.mfx-y-note.is-mk span{flex:1;min-width:0;}   /* ※ 줄 = 둘째 줄이 ※ 아래로 들어가지 않게(12-03 밤 사용자) */
.mfx-y-lgd{display:flex;align-items:flex-start;gap:12px;margin:-2px 0 10px;font-size:13px;line-height:20px;color:#6B7280;}
.mfx-y-lgd .cs{display:flex;flex-wrap:wrap;column-gap:12px;}
.mfx-y-lgd .c{display:inline-flex;align-items:center;gap:5px;white-space:nowrap;}
.mfx-y-lgd .c i{display:inline-block;width:9px;height:9px;border-radius:2px;}   /* 범례 색 네모 = dk.legend_bar 칩(9 · 모서리 2 · 사이 5) */
.mfx-y-lgd .u{flex:none;margin-left:auto;white-space:nowrap;}
.mfx-y-src{margin:0 !important;font-size:12px;line-height:17px;color:#9CA3AF;}
.post-body .mfx-go::after,.post-body .mfx-go::before{content:none !important;display:none !important;}   /* 테마가 새 탭 링크에 붙이는 작은 ↗ 끔 */
.mfx-c-n,.mfx-c-t,.mfx-c-s,.mfx-atts li span{word-break:keep-all !important;overflow-wrap:normal !important;}   /* 테마 값이 덮어 낱말 가운데서 끊기던 것 */
/* 분류 탭 = 홈 테마 종목 묶음 탭 그대로(테마 #watch-tabs .seg): 하나로 이은 박스 · 사이 세로선 · 바깥 귀퉁이만 7 · 고름 = 굵은 검정 + 1px 검은 외곽선 · 넘치면 가로로 넘김 */
.mfx-segs{display:flex;gap:0;margin:0 0 12px;overflow-x:auto;scrollbar-width:none;}.mfx-segs::-webkit-scrollbar{display:none;}
.mfx-segs .seg{flex:1 0 auto;margin:0;padding:6px 14px;border:1px solid #E2E8F0;border-radius:0;background:#fff;font:inherit;font-size:14px;line-height:20px;font-weight:400;color:#6B7280;text-align:center;white-space:nowrap;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.mfx-segs .seg+.seg{border-left:0;}.mfx-segs .seg:first-child{border-radius:7px 0 0 7px;}.mfx-segs .seg:last-child{border-radius:0 7px 7px 0;}.mfx-segs .seg:only-child{border-radius:7px;}
.mfx-segs .seg[aria-selected="true"]{color:#111;font-weight:700;box-shadow:inset 0 0 0 1px #111;}
.mfx-pop .mfx-cards{margin-top:0;max-height:48vh;overflow-y:auto;scrollbar-width:none;}
/* 창 = 캐릭터 알림창 꼴(댓글 .cv-toast: 흰 바탕 · 3px 검은 테두리 · 모서리 24) + 머리에 작은 캐릭터(오를 만한 이유 = 상승이 · 내릴 만한 이유 = 하락이) */
.mfx-pop .rt-pop-box{border:3px solid #111;border-radius:24px;box-shadow:none;overflow:hidden;}
.mfx-pop .rt-pop-head{display:flex;align-items:flex-start;gap:8px;border-bottom:0;padding-top:30px;padding-bottom:0;}   /* 캐릭터 · 제목 위 여백 20 → 30(12-02 사용자 +10), 닫기 버튼은 제자리 */
.mfx-pop .rt-pop-head::after{display:none;}
.mfx-pop .mfx-hc{flex:none;display:block;width:48px;height:48px;object-fit:contain;}
.mfx-pop .rt-pop-title{flex:1;min-width:0;margin-top:13px;}   /* 캐릭터 48 가운데 = (48 − 행간 21) ÷ 2 = 13.5 → 정수 13 */
/* A 근거 붙이기 — 첨부 버튼 · 붙인 줄 · 창 */
.mfx-att{margin:10px 0 0;}
.mfx-att[hidden]{display:none;}
.mfx-att-btn{display:inline-flex;align-items:center;gap:6px;margin:0;padding:8px 14px;border:1px solid #111;border-radius:8px;background:#fff;font:inherit;font-size:15px;line-height:22px;font-weight:700;color:#111;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.mfx-att-btn:active{background:#F8FAFC;}
.mfx-att-btn svg{flex:none;}
.post-body .mf ul.mfx-atts{list-style:none;margin:10px 0 0;padding:0;}
.mfx-atts li{display:flex;align-items:flex-start;gap:8px;margin:6px 0 0;padding:9px 8px 9px 12px;border:1px solid #E2E8F0;border-radius:8px;background:#F8FAFC;font-size:15px;line-height:22px;color:#111;}
.mfx-atts li:first-child{margin-top:0;}
.mfx-atts li.is-up{background:#FFF7EE;border-color:#FEE6CA;}.mfx-atts li.is-dn{background:#EFF6FF;border-color:#D6E8FE;}
.mfx-atts li span{flex:1;min-width:0;word-break:keep-all;}
.mfx-atts li span{overflow-wrap:normal;}
.mfx-atts li button{flex:none;width:22px;height:22px;margin:0;padding:0;border:0;background:none;font:inherit;font-size:18px;line-height:22px;color:#6B7280;cursor:pointer;}
.mfx-pop .cv-win-body{padding:16px 16px 16px;}
/* A 말풍선 질문(12-01 사용자) — 내 라벨 캐릭터(라벨 단계 그림)가 묻는다. 말풍선 = 라벨 설명 화면과 같은 연한 회색 #F1F5F9 */
.mfx-say{display:flex;align-items:center;gap:10px;margin:0 0 12px;}
.mfx-say img{flex:none;display:block;width:52px;height:52px;border-radius:50%;object-fit:cover;background:#fff;border:1px solid #E2E8F0;box-sizing:border-box;}
.mfx-say-b{position:relative;flex:1;min-width:0;padding:8px 14px 9px;border-radius:12px;background:#F1F5F9;}
.mfx-say-b::before{content:"";position:absolute;left:-6px;top:50%;margin-top:-6px;width:12px;height:12px;background:#F1F5F9;transform:rotate(45deg);}
.mfx-say-n{position:relative;display:block;font-size:13px;line-height:19px;color:#6B7280;}
.mfx-say-q{position:relative;display:block;font-size:17px;line-height:25px;font-weight:700;color:#111;word-break:keep-all;}
/* 종목 로고 = 공용 name_logo(우리 gh-pages 로고, 없으면 두 글자 원) */
.mf-picked>span{display:flex;flex-wrap:wrap;align-items:center;}
.mf-picked>span>small{flex-basis:100%;}
.mfx-logo{display:inline-flex;align-items:center;}
.mfx-sg{display:inline-flex;align-items:center;}
/* D 대화(12-01 사용자) — 분석이가 묻고 내 캐릭터(우선 하락이 — 나중에 내 라벨 캐릭터)가 답하는 채팅. 지난 답은 말풍선으로 남고 누르면 그 질문으로 돌아가 고침 */
.mfx-chat{display:flex;flex-direction:column;gap:14px;}
.mfx-row{display:flex;align-items:flex-start;gap:8px;}
.mfx-row img.av{flex:none;display:block;width:40px;height:40px;border-radius:50%;object-fit:cover;background:#fff;border:1px solid #E2E8F0;box-sizing:border-box;}
.mfx-row .col{min-width:0;max-width:78%;display:flex;flex-direction:column;align-items:flex-start;}
.mfx-row.me .col{align-items:flex-end;}
.mfx-bub+.mfx-bub{margin-top:6px;}
.mfx-row.me button.mfx-bub{font:inherit;font-size:16px;line-height:24px;}
.mfx-row.me .mfx-bub.mfx-opt{text-align:right;}
.mfx-opt small{display:block;margin-top:1px;font-size:13px;line-height:19px;font-weight:400;color:#6B7280;}
.mfx-pickc .mf-chip{display:inline-flex;align-items:center;}
.mfx-pickc .mfx-logo img{width:20px !important;height:20px !important;margin-right:6px !important;}
.mfx-row .nm{display:block;margin:0 0 3px;font-size:13px;line-height:19px;color:#6B7280;}
.mfx-bub{display:inline-block;box-sizing:border-box;max-width:100%;padding:9px 13px;border-radius:4px 14px 14px 14px;background:#F1F5F9;font-size:16px;line-height:24px;color:#111;word-break:keep-all;text-align:left;}
.mfx-row.me{flex-direction:row-reverse;}
.mfx-row.me .col{text-align:right;}
.mfx-row.me .mfx-bub{border-radius:14px 4px 14px 14px;background:#fff;border:1px solid #CBD5E1;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.mfx-row.me .mfx-bub b.u{color:#D93025;}.mfx-row.me .mfx-bub b.d{color:#1A73E8;}
.mfx-row.me .mfx-bub .mfx-logo{vertical-align:middle;}
.mfx-row.me .mfx-bub ul.mfx-atts{margin:8px 0 0;}
.mfx-row.me .mfx-bub .mfx-atts li button{display:none;}
.mfx-edit{display:block;margin:3px 2px 0;font-size:13px;line-height:19px;color:#6B7280;}
.mfx-in{margin:2px 0 0 48px;}
.mfx-in.mfx-right{margin:2px 48px 0 24px;}
.mfx-right .mf-chips{justify-content:flex-end;}
.mfx-blank{margin:0;padding:0 2px;border:0;border-bottom:2px solid #111;background:none;font:inherit;font-weight:700;color:#111;cursor:pointer;}
.mfx-blank.is-open{background:#FEF2F2;border-bottom-color:#D93025;}
.mfx-conf{display:flex;align-items:center;gap:4px;margin-top:8px !important;font-size:15px;line-height:22px;color:#333;}
.mfx-conf i{width:10px;height:10px;border-radius:5px;background:#E2E8F0;}.mfx-conf i.on{background:#111;}.mfx-conf b{margin-left:4px;}
.mfx-up{color:#D93025;font-weight:700;}.mfx-dn{color:#1A73E8;font-weight:700;}
.mfx-chat .mfx-re~*{opacity:.35;pointer-events:none;}
.mfx-row.me .mfx-bub.is-on{border-color:#111;font-weight:700;}
.mfx-in.mfx-right>.mfx-att-btn{display:flex;width:max-content;margin-left:auto;}
.mfx-row.me .mfx-bub.mfx-keep{border-style:dashed;color:#6B7280;}
.mfx-bub .mfx-again{display:flex;width:max-content;margin-left:auto;margin-top:8px;padding:5px 10px;font-size:14px;line-height:20px;font-weight:400;border-color:#CBD5E1;}
.mfx-bub .mfx-atts{margin:8px 0 0 !important;}
.mfx-in .mfx-keepc{margin-top:8px;}
.mf-chip.mfx-none{border-style:dashed;color:#6B7280;}
.mfx-right .mf-find input{text-align:right;}
.mfx-right .mf-find input:focus{text-align:left;}
.mfx-in .mf-send{margin-top:12px;}
.mfx-in .mf-send[hidden]{display:none;}
.mfx-in textarea{min-height:104px;max-height:260px;overflow-y:auto;}   /* 적을수록 칸이 늘고, 260 넘으면 칸 안에서 스크롤(12-01) */
.mfx .mf-send{padding:7px 0;font-size:16px;line-height:25px;}   /* 대화 화면 버튼 = 대화 본문 글자 16 · 높이 51 → 41(12-01) */
.mfx-row .mfx-card{margin-top:8px;}
/* D 1걸음 고르기 말풍선 — 내 쪽(오른쪽) 흰 말풍선 안에 칸 */
.mfx-row.me .col.mfx-pick{flex:1;max-width:none;}
.mfx-row.me .mfx-bub.mfx-pickb{display:block;width:100%;cursor:default;text-align:left;}
.mfx-pick-in{margin:12px 0 0;padding:12px 0 0;border-top:1px solid #E2E8F0;}
.mfx-pick-in .mf-grp:first-child{margin-top:0;}
.mfx-pickb .mf-chip{display:inline-flex;align-items:center;}
.mfx-pickb .mfx-logo img{width:20px !important;height:20px !important;margin-right:6px !important;}
/* B — 한 번에 한 질문 */
.mfx-bar{height:4px;margin:0 0 14px;border-radius:2px;background:#E2E8F0;overflow:hidden;}
.mfx-bar i{display:block;height:4px;background:#111;}
.mfx-done{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 20px;}
.mfx-done:empty{display:none;}
.mfx-done button{margin:0;padding:6px 10px;border:1px solid #CBD5E1;border-radius:16px;background:#F8FAFC;font:inherit;font-size:14px;line-height:20px;color:#111;cursor:pointer;}
.mfx-done button .u{color:#D93025;font-weight:700;}.mfx-done button .d{color:#1A73E8;font-weight:700;}
.mfx-nav{display:flex;gap:8px;margin:22px 0 0;}
.mfx-nav .mf-send{margin:0;}
.mfx-nav .mfx-prev{flex:none;width:96px;border-color:#CBD5E1;font-weight:400;color:#333;}
/* C — 대본 한 줄(빈칸) */
.mfx-sent{font-size:20px;line-height:40px;font-weight:700;color:#111;word-break:keep-all;}
.mfx-blank{display:inline;margin:0 1px;padding:3px 8px;border:0;border-bottom:2px solid #111;border-radius:6px 6px 0 0;background:#F1F5F9;font:inherit;font-weight:700;color:#111;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.mfx-blank.is-empty{border-bottom-style:dashed;border-bottom-color:#94A3B8;color:#94A3B8;font-weight:400;}
.mfx-blank.is-on{background:#111;color:#fff;}
.mfx-blank.u{color:#D93025;border-bottom-color:#D93025;}.mfx-blank.d{color:#1A73E8;border-bottom-color:#1A73E8;}
.mfx-blank.is-on.u,.mfx-blank.is-on.d{color:#fff;}
.mfx-panel{margin:14px 0 0;padding:14px 12px;border-radius:10px;background:#F8FAFC;border:1px solid #E2E8F0;}
.mfx-panel[hidden]{display:none;}
.mfx-panel .mfx-sub:first-child{margin-top:0;}
</style>"""

JS = r"""<script>(function(){var D=__DATA__,MODE='__MODE__';
var S={t:'',dir:'',pct:5,days:20,ch:[],txt:''},UNTIL={"20":"12.30","40":"1.30","60":"2.28"},MON={"20":1,"40":2,"60":3};
var ROOT=document.querySelector('.mfx');
function el(tag,cls,txt){var e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=txt;return e;}
function info(n){for(var i=0;i<D.t.length;i++)if(D.t[i][0]===n)return D.t[i];}
function josa(w,a,b){var l=w.charAt(w.length-1);if(l>='0'&&l<='9')return '013678'.indexOf(l)>=0?a:b;var c=w.charCodeAt(w.length-1);return (c>=0xAC00&&c<=0xD7A3&&(c-0xAC00)%28)?a:b;}
var SIDE={},FS='',MORE='';   /* MORE = 펼친 카드(근거 자세히 = 카드 아래 펼침, 12-29) */
/* 근거 풀이 — D.why[사실 문장]: line(선 그래프 + 가장 높았던 날 · 지금 · 흔한 범위 선) · bars(가로 막대 + 기준 선) · text(숫자 줄만) */
var NS='http://www.w3.org/2000/svg';function sv(t,a){var e=document.createElementNS(NS,t);for(var k in a)e.setAttribute(k,a[k]);return e;}
function num(v){return v.toLocaleString('en-US',{minimumFractionDigits:v%1?1:0,maximumFractionDigits:2});}
function mk(t){var p=el('p','mfx-y-note is-mk');p.appendChild(el('i','','※'));p.appendChild(el('span','',t));return p;}
function whyUI(t){var w=D.why[t],box=el('div','mfx-y');if(!w){box.appendChild(el('p','mfx-y-note','이 근거의 풀이(견준 숫자 · 기준)는 실제 판에서 같은 모양으로 붙습니다.'));return box;}
 if(w.title)box.appendChild(el('p','mfx-y-ttl',w.title));
 if(w.html){var gh=el('div','mfx-y-chart');gh.innerHTML=w.html;box.appendChild(gh);}
 if(w.lead){var ld=el('p','mfx-y-lead');ld.innerHTML=w.lead;box.appendChild(ld);}if(w.text)box.appendChild(mk(w.text));
 if(w.kind==='bars'){var mx=Math.max.apply(null,w.bars.map(function(b){return b[1];}).concat(w.line?[w.line[0]]:[]))*1.08;
  w.bars.forEach(function(b){var r=el('div','mfx-y-bar'),tr=el('span','tr'),f=el('i',b[2]==='0'?'':b[2]);f.style.width=(b[1]/mx*100)+'%';tr.appendChild(f);if(w.line){var ln=el('b');ln.style.left=(w.line[0]/mx*100)+'%';tr.appendChild(ln);}
   r.appendChild(el('span','',b[0]));r.appendChild(tr);r.appendChild(el('em','',num(b[1])+(w.unit||'')));box.appendChild(r);});
  if(w.line)box.appendChild(el('p','mfx-y-lg','점선 = '+w.line[1]));if(w.lg&&w.lg.push){var lg=el('div','mfx-y-lgd'),cs=el('span','cs');w.lg.forEach(function(x){var c=el('span','c'),q=el('i');q.style.background=x[0];c.appendChild(q);c.appendChild(document.createTextNode(x[1]));cs.appendChild(c);});lg.appendChild(cs);if(w.lgu)lg.appendChild(el('span','u','단위 : '+w.lgu));box.appendChild(lg);}else if(w.lg)box.appendChild(el('p','mfx-y-lg',w.lg));}
 if(w.kind==='steps'){if(w.st)box.appendChild(el('p','mfx-y-ttl',w.st));var ol=el('ol','mfx-y-steps');w.steps.forEach(function(x){var li=el('li',x[2]?'is-on '+(w.side||'dn'):'');li.appendChild(el('b','',x[0]));li.appendChild(el('span','',x[1]));if(x[2])li.appendChild(el('em','','지금'));ol.appendChild(li);});box.appendChild(ol);}
 if(w.news){box.appendChild(el('p','mfx-y-ttl','이 일을 다룬 소식'));w.news.forEach(function(x){var d=el('div','mfx-y-n'),s=el('small');d.appendChild(el('p','',x[0]));s.appendChild(el('span','',x[1]));s.appendChild(el('i','',x[2]));var a=el('a','','원문');a.href=x[3];a.target='_blank';a.rel='noopener';s.appendChild(a);d.appendChild(s);box.appendChild(d);});}
 var dl=el('dl','mfx-y-rows');(w.rows||[]).forEach(function(r){var d=el('div');d.appendChild(el('dt','',r[0]));d.appendChild(el('dd','',r[1]));dl.appendChild(d);});box.appendChild(dl);
 if(w.note)box.appendChild(mk(w.note.replace(/`/g,'')));if(w.src)box.appendChild(el('p','mfx-y-src',w.src));return box;}
function side(k){if(SIDE[k])return SIDE[k];var m=D.m[S.t]||[],r='';m.forEach(function(c){c.i.forEach(function(it){it.l.forEach(function(x){if((it.h?it.n:x.t)===k)r=x.s;});});});return r;}
function rate(){if(!S.t||!S.dir)return null;return D.r[S.t][(S.dir==='up'?'u':'d')+S.pct+'_'+S.days];}
function ready(){return !!(S.t&&S.dir&&(S.ch.length||S.txt.trim()));}
/* 대상 찾기 — 지수 · 업종 · 종목을 한 칸에서 */
function targetUI(host,onpick){host.innerHTML='';var f=el('div','mf-find'),inp=el('input'),ul=el('ul','mf-sugg');inp.type='text';inp.placeholder='이름 입력 (예: 삼성, 반도체, 코스피)';inp.autocomplete='off';f.appendChild(inp);f.appendChild(ul);host.appendChild(f);
 var KN={idx:'지수',ind:'업종',stk:'종목'};
 function find(){var q=inp.value.trim().toLowerCase();ul.innerHTML='';if(!q)return;var n=0;D.t.forEach(function(x){if(n>=6||(x[0]+' '+x[2]).toLowerCase().indexOf(q)<0)return;n++;
  var li=el('li'),nm=el('span','mfx-sg');if(D.logo[x[0]]){var lg=el('span','mfx-logo');lg.innerHTML=D.logo[x[0]];nm.appendChild(lg);}nm.appendChild(document.createTextNode(x[0]));li.appendChild(nm);li.appendChild(el('small','',KN[x[1]]));li.addEventListener('click',function(){S.t=x[0];S.ch=[];onpick();});ul.appendChild(li);});}
 inp.addEventListener('input',find);
 var q=el('div','mf-chips mfx-quick');D.q.forEach(function(n){var b=el('button','mf-chip',n);b.type='button';b.addEventListener('click',function(){S.t=n;S.ch=[];onpick();});q.appendChild(b);});host.appendChild(q);}
function pickedUI(host,onre){SIDE=SIDE||{};host.innerHTML='';var p=el('div','mf-picked'),sp=el('span');if(D.logo[S.t]){var lg=el('span','mfx-logo');lg.innerHTML=D.logo[S.t];sp.appendChild(lg);}sp.appendChild(el('span','',S.t));var h=(info(S.t)||[])[3];if(h)sp.appendChild(el('small','',h));
 var b=el('button','','바꾸기');b.type='button';b.addEventListener('click',onre);p.appendChild(sp);p.appendChild(b);host.appendChild(p);}
/* 재료 고르기 — 분류 칸 → 세부 → 사실 한 줄(요즘 일어난 일은 바로) */
var CAT=0,OPEN='';
function matsUI(host,onchange){host.innerHTML='';var m=D.m[S.t];if(!m)return false;if(CAT>=m.length)CAT=0;
 var chips=el('div','mf-chips');m.forEach(function(c,ci){var b=el('button','mf-chip',c.c);b.type='button';b.setAttribute('aria-pressed',ci===CAT);b.addEventListener('click',function(){CAT=ci;OPEN='';matsUI(host,onchange);});chips.appendChild(b);});host.appendChild(chips);
 var ul=el('ul','mf-mat');
 function line(li,x,it){var key=(it&&it.h)?it.n:x.t,r=el('div','mf-mat-l');r.setAttribute('role','checkbox');r.setAttribute('aria-checked',S.ch.indexOf(key)>=0);r.appendChild(el('i'));var sp=el('span');
  if(x.s){sp.appendChild(el('em','is-'+x.s,x.s==='up'?'▲':'▼'));}sp.appendChild(document.createTextNode(key));if(it&&it.h&&x.t!==it.n)sp.appendChild(el('span','mf-mat-s',x.t));r.appendChild(sp);r.appendChild(el('small','',key.indexOf(x.d)===0?'':x.d));
  r.addEventListener('click',function(){var k=S.ch.indexOf(key);if(k>=0)S.ch.splice(k,1);else S.ch.push(key);matsUI(host,onchange);onchange();});li.appendChild(r);}
 if(m[CAT].f){ul.classList.add('is-flat');m[CAT].i.forEach(function(it){var li=el('li');line(li,it.l[0],it);ul.appendChild(li);});}
 else m[CAT].i.forEach(function(it){var li=el('li'),h=el('button','mf-mat-n',it.n);h.type='button';h.setAttribute('aria-expanded',OPEN===it.n);h.addEventListener('click',function(){OPEN=OPEN===it.n?'':it.n;matsUI(host,onchange);});li.appendChild(h);
  if(OPEN===it.n)it.l.forEach(function(x){line(li,x);});ul.appendChild(li);});
 host.appendChild(ul);return true;}
/* A 근거 찾기 창 — ① 상승 근거 · 하락 근거 고름 ② 분류 칸 ③ 카드(그 쪽 재료 + 방향 없는 사실). 방향 없는 사실은 고른 쪽의 근거로 붙는다 */
function cardsUI(host,onchange){host.innerHTML='';var all=D.m[S.t];if(!all)return false;
 var g=el('div','mf-dirs');[['up','▲ 상승 근거'],['dn','▼ 하락 근거']].forEach(function(x){var b=el('button','mf-chip',x[1]);b.type='button';b.dataset.dir=x[0];b.setAttribute('aria-pressed',FS===x[0]);
  b.addEventListener('click',function(){FS=x[0];CAT=0;cardsUI(host,onchange);});g.appendChild(b);});if(!window.__lockSide)host.appendChild(g);if(!FS)return true;
 var m=[];all.forEach(function(c){var rows=[];c.i.forEach(function(it){it.l.forEach(function(x){if(!x.s||x.s===FS)rows.push([it,x]);});});if(rows.length)m.push({c:c.c,rows:rows});});
 if(CAT>=m.length)CAT=0;
 /* 12-02 사용자: 분류 = 서브탭(테마 .rt-sub · .rt-subtab 그대로, 넘치면 가로로 넘김) · 고름 표시 = 동그라미 없이 체크 선(안 고름 연한 회색 → 고르면 쪽 색) · ▲▼ 자리에 글자가 들어오지 않게 내어 쓰기
    · 방향 없는 사실(일정 · 이슈 · 큰 흐름)은 고른 쪽의 생각 문장(vu · vd)을 굵게, 사실은 그 위 작은 줄 · 줄이 많으면 목록만 창 안에서 스크롤(탭 · 선택 버튼은 그대로) */
 var tabs=el('div','mfx-segs');tabs.setAttribute('role','tablist');m.forEach(function(c,ci){var b=el('button','seg',c.c);b.setAttribute('role','tab');b.type='button';b.setAttribute('aria-selected',ci===CAT);b.addEventListener('click',function(){CAT=ci;cardsUI(host,onchange);});tabs.appendChild(b);});host.appendChild(tabs);
 var box=el('div','mfx-cards');
 m[CAT].rows.forEach(function(r){var it=r[0],x=r[1],v=x.s?'':(FS==='up'?x.vu:x.vd),key=v||(it.h?it.n:x.t),on=S.ch.indexOf(key)>=0,c=el('button','mfx-c is-'+FS);c.type='button';c.setAttribute('aria-pressed',on);
  var cal=v&&x.t.indexOf(it.n.replace(/^[0-9.]+ /,''))>=0,top=cal?'일정':v?it.n+' ('+x.d+')':it.h?'뉴스 ('+x.d+')':x.s?'':it.n+' ('+x.d+')';
  if(top)c.appendChild(el('span','mfx-c-n',top));
  var t=el('span','mfx-c-t');t.appendChild(document.createTextNode(key));c.appendChild(t);
  if(v&&!cal)c.appendChild(el('span','mfx-c-s',x.t));
  if(it.h&&x.t!==it.n)c.appendChild(el('span','mfx-c-s',x.t));
  if(x.s)c.appendChild(el('span','mfx-c-s','('+x.d+') 데이터 기준'));
  /* 오른쪽 버튼 = 이 줄을 낸 우리 데이터 화면. 12-03 사용자: 다른 화면(새 탭)으로 빠져나가지 않음 → 펼침(카드 아래) · 팝업 위 팝업(창 위에 한 겹, `뒤로` · `이 이유 고르기`) */
  var redraw=function(){var y=box.scrollTop;cardsUI(host,onchange);host.querySelector('.mfx-cards').scrollTop=y;};
  var src=x.t;if(src){var go=el('span','mfx-go is-fold');go.setAttribute('role','button');go.tabIndex=0;go.setAttribute('aria-label','근거 자세히');go.setAttribute('aria-expanded',MORE===key);
   go.addEventListener('click',function(e){e.stopPropagation();MORE=MORE===key?'':key;redraw();});c.appendChild(go);c.classList.add('has-go');}
  c.addEventListener('click',function(){var k=S.ch.indexOf(key);if(k>=0){S.ch.splice(k,1);delete SIDE[key];}else{S.ch.push(key);SIDE[key]=FS;}redraw();onchange();});box.appendChild(c);
  if(src&&MORE===key){c.classList.add('is-open');var mo=el('div','mfx-more');mo.appendChild(whyUI(x.t));box.appendChild(mo);}});
 host.appendChild(box);return true;}
function srcOf(it,x){var ti=info(S.t)||[],mk=/^(S&P|나스닥|미국)/.test(S.t)||ti[1]==='stk'&&/^[A-Z]/.test((ti[2]||''))?'us':'kr';
 if(/업계/.test(x.t))return D.src[S.t]||D.src[mk+'_ind']||'';if(/^\d+월 \d+일/.test(x.t)||/일정/.test(it.n))return D.src[mk+'_cal']||'';return D.src[mk]||'';}
/* 붙인 근거 — 첨부 줄: 쪽 색 바탕 · 왼쪽 ▲▼ · 오른쪽 × */
function attUI(host,onchange){host.innerHTML='';if(!S.ch.length)return;var ul=el('ul','mfx-atts');
 S.ch.forEach(function(t){var s=side(t),li=el('li','is-'+(s||'0')),sp=el('span');sp.appendChild(document.createTextNode(t));var b=el('button','','×');b.type='button';b.setAttribute('aria-label','빼기');
  b.addEventListener('click',function(){S.ch.splice(S.ch.indexOf(t),1);delete SIDE[t];onchange();});li.appendChild(sp);li.appendChild(b);ul.appendChild(li);});host.appendChild(ul);}
function gotUI(host,onchange){host.innerHTML='';if(!S.ch.length)return;host.appendChild(el('div','mfx-sub','담은 근거'));var ul=el('ul','mf-got');
 S.ch.forEach(function(t){var li=el('li'),sp=el('span'),s=side(t);if(s)sp.appendChild(el('em',s==='up'?'u':'d',(s==='up'?'▲ ':'▼ ')));sp.appendChild(document.createTextNode(t));var b=el('button','','×');b.type='button';b.setAttribute('aria-label','빼기');
  b.addEventListener('click',function(){S.ch.splice(S.ch.indexOf(t),1);onchange();});li.appendChild(sp);li.appendChild(b);ul.appendChild(li);});host.appendChild(ul);
 host.querySelectorAll('em').forEach(function(e){e.style.fontStyle='normal';e.style.fontWeight='700';e.style.color=e.className==='u'?'#D93025':'#1A73E8';});}
var TA=el('textarea');TA.placeholder='내 생각을 적어 주십시오';function grow(){TA.style.height='auto';TA.style.height=Math.min(TA.scrollHeight+2,260)+'px';}TA.addEventListener('input',function(){S.txt=TA.value;grow();if(window.__draw)window.__draw(1);});
function tally(host){host.innerHTML='';var u=0,d=0;S.ch.forEach(function(t){var s=side(t);if(s==='up')u++;if(s==='dn')d++;});if(!u&&!d)return;
 host.appendChild(document.createTextNode('붙인 근거 '));if(u){host.appendChild(el('b','u','▲ 상승 쪽 '+u+'개'));}if(u&&d)host.appendChild(document.createTextNode(' · '));if(d){host.appendChild(el('b','d','▼ 하락 쪽 '+d+'개'));}}
function dirUI(host,on){host.innerHTML='';var g=el('div','mf-dirs');[['up','▲ 상승'],['dn','▼ 하락']].forEach(function(x){var b=el('button','mf-chip',x[1]);b.type='button';b.dataset.dir=x[0];b.setAttribute('aria-pressed',S.dir===x[0]);
  b.addEventListener('click',function(){S.dir=x[0];on();});g.appendChild(b);});host.appendChild(g);}
function pctUI(host,on){host.innerHTML='';var g=el('div','mf-chips mf-pcts'+(S.dir==='dn'?' is-dn':''));[3,5,10,20].forEach(function(p){var b=el('button','mf-chip',(S.dir==='dn'?'−':'+')+p+'%');b.type='button';b.setAttribute('aria-pressed',S.pct===p);
  b.addEventListener('click',function(){S.pct=p;on();});g.appendChild(b);});host.appendChild(g);}
function daysUI(host,on){host.innerHTML='';var g=el('div','mf-chips');[20,40,60].forEach(function(d){var b=el('button','mf-chip',MON[d]+'개월 후까지');b.type='button';b.setAttribute('aria-pressed',S.days===d);
  b.addEventListener('click',function(){S.days=d;on();});g.appendChild(b);});host.appendChild(g);}
function lineHTML(p){p.innerHTML='';p.appendChild(document.createTextNode(S.t+josa(S.t,'은','는')+' '+UNTIL[S.days]+'까지 '+S.pct+'% 이상 '));p.appendChild(el('span',S.dir==='up'?'u':'d',S.dir==='up'?'상승':'하락'));p.appendChild(document.createTextNode('할 것 같습니다.'));}
function pastP(){var p=el('p','mfx-past');p.appendChild(document.createTextNode('과거 기록 '));p.appendChild(el('b','','10번 중 '+rate()+'번'));
 p.appendChild(document.createTextNode(' — 지난 10년 동안 '+MON[S.days]+'개월 안에 그렇게 된 횟수입니다'));return p;}
function card(host,why){host.innerHTML='';if(!S.t||!S.dir)return;var c=el('div','mfx-card'),p=el('p','mfx-line');lineHTML(p);c.appendChild(p);c.appendChild(pastP());
 if(why&&(S.ch.length||S.txt.trim())){var ul=el('ul','mfx-why');S.ch.forEach(function(t){ul.appendChild(el('li','',t));});if(S.txt.trim())ul.appendChild(el('li','',S.txt.trim()));c.appendChild(ul);}host.appendChild(c);}
function sendBtn(){var b=el('button','mf-send','등록');b.type='button';b.disabled=!ready();b.addEventListener('click',function(){location.href='mock_myfc_mine.html';});return b;}
function say(q){var w=el('div','mfx-say'),im=el('img');im.src=D.me.img;im.alt=D.me.label;im.width=52;im.height=52;w.appendChild(im);var b=el('div','mfx-say-b');b.appendChild(el('span','mfx-say-n',D.me.label));b.appendChild(el('span','mfx-say-q',q));w.appendChild(b);return w;}
function sec(q){var s=el('div','mfx-sec');if(q)s.appendChild(MODE==='a'?say(q):el('div','mfx-q',q));ROOT.appendChild(s);return s;}

/* ── A 이야기 먼저: 한 화면에서 아래로 ── */
if(MODE==='a'){
 var s1=sec('어떤 대상의 시나리오를 쓰시겠습니까?'),h1=el('div');s1.appendChild(h1);
 /* 내 시나리오가 먼저 — 근거는 첨부처럼: `근거 붙이기` → 창에서 찾아 붙임. 처음부터 재료를 깔아 두지 않는다 */
 var s2=sec('어떤 시나리오입니까?'),hb=el('div','mfx-att'),hg=el('div');TA.placeholder='생각하는 시나리오를 적어 주십시오';s2.appendChild(TA);s2.appendChild(hb);s2.appendChild(hg);
 var ab=el('button','mfx-att-btn');ab.type='button';ab.innerHTML='<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M16.5 9.6l-6.2 6.2a4 4 0 0 1-5.7-5.7l6.6-6.6a2.7 2.7 0 0 1 3.8 3.8l-6.5 6.5a1.3 1.3 0 0 1-1.9-1.9l6-6"/></svg><span>근거 찾기</span>';hb.appendChild(ab);
 var POP=document.querySelector('[data-win="mats"]'),PH=POP.querySelector('.mfx-pop-host'),PT=POP.querySelector('.rt-pop-title');
 function shut(){POP.hidden=true;document.documentElement.style.overflow='';draw(1);}
 ab.addEventListener('click',function(){PT.textContent=S.t+' 근거 찾기';FS='';CAT=0;cardsUI(PH,function(){});POP.hidden=false;document.documentElement.style.overflow='hidden';});
 POP.querySelectorAll('[data-win-close]').forEach(function(x){x.addEventListener('click',shut);});POP.addEventListener('click',function(e){if(e.target===POP)shut();});
 var s3=sec('그래서 어떻게 될 것 같습니까?'),hd=el('div'),ht=el('div','mfx-tally');s3.appendChild(hd);s3.appendChild(ht);
 var s4=sec('얼마나, 언제까지입니까?'),hp=el('div'),hy=el('div','mfx-gap');s4.appendChild(hp);s4.appendChild(hy);
 var s5=sec(''),hc=el('div'),hs=el('div');s5.appendChild(hc);s5.appendChild(hs);
 var draw=window.__draw=function(soft){
  if(!soft){if(S.t)pickedUI(h1,function(){S.t='';S.ch=[];draw();});else targetUI(h1,draw);
   hb.hidden=!(S.t&&D.m[S.t]);dirUI(hd,draw);pctUI(hp,draw);daysUI(hy,draw);}
  attUI(hg,function(){draw(1);});tally(ht);
  s2.hidden=!S.t;s3.hidden=!S.t;s4.hidden=!S.dir;s5.hidden=!S.dir;card(hc,0);hs.innerHTML='';hs.appendChild(sendBtn());};
 S.t='SK하이닉스';CAT=0;S.ch=['밤사이 미국에서 함께 움직이는 종목이 올랐습니다','반도체 업계 메모리 값이 오르고 있습니다'];draw();
}
/* ── D 대화: 분석이가 묻고 내가 답한다 ── */
if(MODE==='d'){
 var CH=el('div','mfx-chat');ROOT.appendChild(CH);var STEP=1,MAXS=1;
 var POP=document.querySelector('[data-win="mats"]'),PH=POP.querySelector('.mfx-pop-host'),PT=POP.querySelector('.rt-pop-title'),HG=null;
 var shutP=function(){POP.hidden=true;document.documentElement.style.overflow='';};
 POP.querySelectorAll('[data-win-close]').forEach(function(x){x.addEventListener('click',function(){shutP();});});POP.addEventListener('click',function(e){if(e.target===POP)shutP();});
 function ask(html){var r=el('div','mfx-row'),im=el('img','av');im.src=D.who.q.img;im.alt=D.who.q.name;var c=el('div','col');var b=el('div','mfx-bub');b.innerHTML=html;c.appendChild(b);r.appendChild(im);r.appendChild(c);CH.appendChild(r);return c;}
 function mine(node,n){if(n===1&&STEP===1){var r1=el('div','mfx-row me'),i1=el('img','av');i1.src=D.who.a.img;i1.alt=D.who.a.name;var c1=el('div','col'),b1=el('div','mfx-bub');b1.appendChild(node);c1.appendChild(b1);b1.addEventListener('click',function(){KIND='';NAT='';drawD();});r1.appendChild(i1);r1.appendChild(c1);CH.appendChild(r1);return;}var r=el('div','mfx-row me'),im=el('img','av');im.src=D.who.a.img;im.alt=D.who.a.name;var c=el('div','col'),b=el('div','mfx-bub');b.appendChild(node);c.appendChild(b);
  b.addEventListener('click',function(){if(n===1.5){STEP=1;S.t='';}else STEP=n;drawD();});r.appendChild(im);r.appendChild(c);CH.appendChild(r);}
 function inbox(){var d=el('div','mfx-in');CH.appendChild(d);return d;}
 function askMany(list){var r=el('div','mfx-row'),im=el('img','av');im.src=D.who.q.img;im.alt=D.who.q.name;var c=el('div','col');list.forEach(function(h){var b=el('div','mfx-bub');b.innerHTML=h;c.appendChild(b);});r.appendChild(im);r.appendChild(c);CH.appendChild(r);}
 /* 1걸음 고르기 — 내 캐릭터 쪽 말풍선 안에서: 종류(지수 · 업종 · 종목) → 그 안의 대상 */
 var KIND='',FIND='',PICKED=false,DAYOK=false,CONF=0,REG=false;   /* FIND = 자료를 찾아볼까요 답(y · n) · PICKED = 자료 고르기 끝 */
 /* 1걸음(12-01 확정) — 내 말풍선 셋 중 하나를 누름 → 그 종류 안에서 대상 */
 var KO={idx:['요즘 시장을 전망','코스피 · 코스닥 · S&P 500 · 나스닥','<b>어느 시장이요?</b>'],ind:['핫한 분야를 전망','반도체 · 2차전지 · 바이오 …','<b>어떤 분야요?</b>'],stk:['내가 관심을 둔 종목을 전망','삼성전자 · 엔비디아 …','<b>어떤 종목이요?</b>']};
 function optBox(){var r=el('div','mfx-row me'),im=el('img','av');im.src=D.who.a.img;im.alt=D.who.a.name;var c=el('div','col');
  ['idx','ind','stk'].forEach(function(k){var b=el('button','mfx-bub mfx-opt',KO[k][0]);b.type='button';b.appendChild(el('small','',KO[k][1]));b.addEventListener('click',function(){KIND=k;S.t='';drawD();});c.appendChild(b);});
  r.appendChild(im);r.appendChild(c);CH.appendChild(r);}
 /* 분야를 고르면 나라부터 한 번 더 묻기(12-01) */
 var NAT='',NATS={us:'미국에서요',kr:'한국에서요'};
 /* 핫한 분야 = 이름만 들어도 알고 우리 자료가 있는 것만(12-01 자료 수 표). 나머지 분야는 `찾는 분야가 없어요` → 종목으로 */
 var HOT={kr:['반도체','2차전지','바이오','자동차','조선','원전 · 발전설비','건설','은행'],us:['반도체','기술','금융','에너지','헬스케어','커뮤니케이션']};
 function natAsk(live){if(KIND!=='ind')return false;ask('<b>어느 나라에서 뜨는 분야요?</b>');
  if(live&&!NAT){var r=el('div','mfx-row me'),im=el('img','av');im.src=D.who.a.img;im.alt=D.who.a.name;var c=el('div','col');
   ['kr','us'].forEach(function(k){var b=el('button','mfx-bub',NATS[k]);b.type='button';b.addEventListener('click',function(){NAT=k;S.t='';drawD();});c.appendChild(b);});
   r.appendChild(im);r.appendChild(c);CH.appendChild(r);return true;}
  var r2=el('div','mfx-row me'),i2=el('img','av');i2.src=D.who.a.img;i2.alt=D.who.a.name;var c2=el('div','col'),b2=el('div','mfx-bub',NATS[NAT]);b2.addEventListener('click',function(){NAT='';STEP=1;S.t='';drawD();});c2.appendChild(b2);r2.appendChild(i2);r2.appendChild(c2);CH.appendChild(r2);return false;}
 function pickIn(done){var h=inbox();h.className+=' mfx-right';   /* 내가 고르는 답 = 오른쪽(12-01) */
  function chip(n,sub){var x=el('button','mf-chip');x.type='button';if(D.logo[n]){var lg=el('span','mfx-logo');lg.innerHTML=D.logo[n];x.appendChild(lg);}x.appendChild(document.createTextNode(sub||n));x.addEventListener('click',function(){S.t=n;S.ch=[];done();});return x;}
  if(KIND==='idx'){var w=el('div','mf-chips mfx-pickc');D.t.forEach(function(t){if(t[1]==='idx')w.appendChild(chip(t[0]));});h.appendChild(w);}
  if(KIND==='ind'){var w=el('div','mf-chips mfx-pickc');(HOT[NAT]||[]).forEach(function(n){var x=D.ind.find(function(y){return y.m===NAT&&y.name===n;});if(x)w.appendChild(chip(x.full,x.name));});
   var no=el('button','mf-chip mfx-none','찾는 분야가 없어요');no.type='button';no.addEventListener('click',function(){KIND='stk';NAT='';S.t='';EDIT='';resetAfterTarget();drawD();window.scrollTo(0,document.body.scrollHeight);});w.appendChild(no);h.appendChild(w);}
  if(KIND==='stk'){var f=el('div','mf-find'),inp=el('input'),ul=el('ul','mf-sugg');inp.type='text';inp.placeholder='종목 이름 입력 (예: 삼성)';inp.autocomplete='off';f.appendChild(inp);f.appendChild(ul);h.appendChild(f);
   inp.addEventListener('input',function(){var q=inp.value.trim().toLowerCase();ul.innerHTML='';if(!q)return;D.t.forEach(function(t){if(t[1]!=='stk'||(t[0]+' '+t[2]).toLowerCase().indexOf(q)<0)return;
    var li=el('li'),nm=el('span','mfx-sg');if(D.logo[t[0]]){var lg=el('span','mfx-logo');lg.innerHTML=D.logo[t[0]];nm.appendChild(lg);}nm.appendChild(document.createTextNode(t[0]));li.appendChild(nm);li.appendChild(el('small','',t[2].split(' ')[0]));
    li.addEventListener('click',function(){S.t=t[0];S.ch=[];done();});ul.appendChild(li);});});
   var w=el('div','mf-chips mfx-quick mfx-pickc');D.q.forEach(function(n){if((info(n)||[])[1]==='stk')w.appendChild(chip(n));});h.appendChild(w);}}
 function pickBox(done){var r=el('div','mfx-row me'),im=el('img','av');im.src=D.who.a.img;im.alt=D.who.a.name;var c=el('div','col mfx-pick'),b=el('div','mfx-bub mfx-pickb');c.appendChild(b);r.appendChild(im);r.appendChild(c);CH.appendChild(r);
  var g=el('div','mf-chips');[['idx','지수'],['ind','업종'],['stk','종목']].forEach(function(k){var x=el('button','mf-chip',k[1]);x.type='button';x.setAttribute('aria-pressed',KIND===k[0]);x.addEventListener('click',function(){KIND=k[0];drawD();});g.appendChild(x);});b.appendChild(g);
  if(!KIND)return;var h=el('div','mfx-pick-in');b.appendChild(h);
  function chip(n,sub){var x=el('button','mf-chip');x.type='button';if(D.logo[n]){var lg=el('span','mfx-logo');lg.innerHTML=D.logo[n];x.appendChild(lg);}x.appendChild(document.createTextNode(sub||n));x.addEventListener('click',function(){S.t=n;S.ch=[];done();});return x;}
  if(KIND==='idx'){var w=el('div','mf-chips');D.t.forEach(function(t){if(t[1]==='idx')w.appendChild(chip(t[0]));});h.appendChild(w);}
  if(KIND==='ind'){[['미국','us'],['한국','kr']].forEach(function(m){h.appendChild(el('div','mf-grp',m[0]));var w=el('div','mf-chips');D.ind.forEach(function(x){if(x.m===m[1])w.appendChild(chip(x.full,x.name));});h.appendChild(w);});}
  if(KIND==='stk'){var f=el('div','mf-find'),inp=el('input'),ul=el('ul','mf-sugg');inp.type='text';inp.placeholder='종목 이름 입력 (예: 삼성)';inp.autocomplete='off';f.appendChild(inp);f.appendChild(ul);h.appendChild(f);
   inp.addEventListener('input',function(){var q=inp.value.trim().toLowerCase();ul.innerHTML='';if(!q)return;D.t.forEach(function(t){if(t[1]!=='stk'||(t[0]+' '+t[2]).toLowerCase().indexOf(q)<0)return;
    var li=el('li'),nm=el('span','mfx-sg');if(D.logo[t[0]]){var lg=el('span','mfx-logo');lg.innerHTML=D.logo[t[0]];nm.appendChild(lg);}nm.appendChild(document.createTextNode(t[0]));li.appendChild(nm);li.appendChild(el('small','',t[2].split(' ')[0]));
    li.addEventListener('click',function(){S.t=t[0];S.ch=[];done();});ul.appendChild(li);});});
   var w=el('div','mf-chips mfx-quick');D.q.forEach(function(n){if((info(n)||[])[1]==='stk')w.appendChild(chip(n));});h.appendChild(w);}}
 function next(n){STEP=Math.max(n,MAXS);MAXS=Math.max(MAXS,n);drawD();window.scrollTo(0,document.body.scrollHeight);}
 function frag(){return document.createDocumentFragment();}
 /* ── 그리기(12-01 다시 짬) ──
    · 지난 내 답을 누르면 그 자리에서만 다시 고른다(EDIT). 아래 대화는 지우지 않고 흐리게 두고, `그대로 둘게요`로 닫는다.
    · 답을 바꿔도 뒤의 답은 남긴다(기간을 바꾸면 폭 · 이야기 · 자신감은 그대로, 반응 말만 새로). 대상을 바꿀 때만 뒤를 처음부터.
    · 이유 고르기 = `오를 만한 이유 찾기` 버튼 → 창에서 고르고 닫으면 바로 다음. 고른 뒤 버튼 이름 = `다시 찾기`(더 넣기 · 빼기). */
 var EDIT='',PCTOK=false,TXTOK=false,ONPOP=null,FRESH=false;
 shutP=function(){POP.hidden=true;document.documentElement.style.overflow='';if(ONPOP)ONPOP();};
 function bottom(){window.scrollTo(0,document.body.scrollHeight);}
 function redraw(first){var y=window.scrollY;drawD();if(first)bottom();else window.scrollTo(0,y);}
 function meRow(cls){var r=el('div','mfx-row me'+(cls?' '+cls:'')),im=el('img','av');im.src=D.who.a.img;im.alt=D.who.a.name;var c=el('div','col');r.appendChild(im);r.appendChild(c);CH.appendChild(r);return c;}
 function said(html,key){var c=meRow(),b=el('div','mfx-bub');b.innerHTML=html;if(key)b.addEventListener('click',function(){EDIT=key;redraw(false);});else b.style.cursor='default';c.appendChild(b);return b;}
 /* 고르는 답 — 아직 안 골랐거나(처음) 다시 고르는 중(EDIT)이면 답 말풍선들, 아니면 고른 답 하나. 돌려주는 값 true = 여기서 멈춤(아직 답 없음) */
 function choice(key,has,cur,opts,pick){
  if(has&&EDIT!==key){said(cur,key);return false;}
  var ed=has&&EDIT===key,c=meRow(ed?'mfx-re':'');
  opts.forEach(function(o){var b=el('button','mfx-bub'+(o[2]?' '+o[2]:''));b.type='button';b.innerHTML=o[1];if(ed&&o[3])b.className+=' is-on';
   b.addEventListener('click',function(){EDIT='';pick(o[0]);redraw(!ed);});c.appendChild(b);});
  if(ed){var x=el('button','mfx-bub mfx-keep','그대로 둘게요');x.type='button';x.addEventListener('click',function(){EDIT='';redraw(false);});c.appendChild(x);}
  return !has;}
 function resetAfterTarget(){FIND='';S.ch=[];SIDE={};S.dir='';DAYOK=false;PCTOK=false;TXTOK=false;S.txt='';TA.value='';CONF=0;REG=false;}
 function openWhy(){PT.textContent=S.t+' '+WHYW[FIND];var hc=POP.querySelector('.mfx-hc');if(!hc){hc=el('img','mfx-hc');hc.alt='';hc.width=48;hc.height=48;PT.parentNode.insertBefore(hc,PT);}hc.src=FIND==='up'?D.ch.up:D.ch.dn;FS=FIND;window.__lockSide=true;CAT=0;cardsUI(PH,function(){});POP.hidden=false;document.documentElement.style.overflow='hidden';
  var had=S.ch.length;ONPOP=function(){ONPOP=null;redraw(!had&&S.ch.length>0);};}
 var WHYW={up:'오를 만한 이유',dn:'내릴 만한 이유'};
 var CLIP='<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M16.5 9.6l-6.2 6.2a4 4 0 0 1-5.7-5.7l6.6-6.6a2.7 2.7 0 0 1 3.8 3.8l-6.5 6.5a1.3 1.3 0 0 1-1.9-1.9l6-6"/></svg>';
 var drawD=window.__draw=function(soft){if(soft)return;CH.innerHTML='';var h;
  /* 1 인사 · 무엇을 전망 */
  ask('안녕하세요, 작가님!<br><b>오늘의 시나리오 작성을 도와드릴까요?</b>');said('네, 도와주세요');
  ask('좋아요.<br><b>먼저 무엇을 전망할지 골라 주세요.</b>');
  if(choice('kind',!!KIND,KIND?KO[KIND][0]:'',['idx','ind','stk'].map(function(k){return [k,KO[k][0]+'<small>'+KO[k][1]+'</small>','mfx-opt',k===KIND];}),function(k){if(k!==KIND){KIND=k;NAT='';S.t='';resetAfterTarget();}}))return;
  if(KIND==='ind'){ask('<b>어느 나라에서 뜨는 분야요?</b>');
   if(choice('nat',!!NAT,NATS[NAT]||'',['kr','us'].map(function(k){return [k,NATS[k],'',k===NAT];}),function(k){if(k!==NAT){NAT=k;S.t='';resetAfterTarget();}}))return;}
  ask(KO[KIND][2]);
  if(!S.t||EDIT==='t'){var keepT=S.t,ch0=S.ch.slice();
   pickIn(function(){EDIT='';if(S.t!==keepT)resetAfterTarget();else S.ch=ch0;redraw(!keepT);});
   if(!keepT)return;
   var pin=CH.lastElementChild;pin.className+=' mfx-re';var kx=el('button','mf-chip mfx-none mfx-keepc','그대로 둘게요');kx.type='button';kx.addEventListener('click',function(){EDIT='';redraw(false);});pin.appendChild(kx);}
  else said((D.logo[S.t]?'<span class="mfx-logo">'+D.logo[S.t]+'</span>':'')+'<b>'+S.t+'</b>'+josa(S.t,'을','를')+' 전망할게요.','t');
  /* 2 이유 찾기 */
  var hasM=!!D.m[S.t],FL={up:'<span class="mfx-up">▲</span> 오를 만한 이유를 찾아 주세요',dn:'<span class="mfx-dn">▼</span> 내릴 만한 이유를 찾아 주세요',n:'괜찮아요, 바로 정할게요'};
  if(hasM){ask(S.t+'에 관심이 많으셨군요!<br><b>제가 관련 자료를 찾아볼까요?</b>');
   if(choice('find',!!FIND,FL[FIND]||'',['up','dn','n'].map(function(k){return [k,FL[k],'',k===FIND];}),function(k){if(k!==FIND){FIND=k;S.ch=[];SIDE={};}}))return;
   if(FIND!=='n'){ask(WHYW[FIND]+'를 찾아볼게요.<br><b>눈에 띄는 걸 골라 보세요.</b>');
    if(!S.ch.length){h=inbox();h.className+=' mfx-right';var ab=el('button','mfx-att-btn');ab.type='button';ab.innerHTML=CLIP+'<span>'+WHYW[FIND]+' 찾기</span>';ab.addEventListener('click',openWhy);h.appendChild(ab);return;}
    var pb=said('이게 눈에 띄네요.'),ah=el('div');attUI(ah,function(){redraw(false);});pb.appendChild(ah);
    var again=el('button','mfx-att-btn mfx-again');again.type='button';again.innerHTML=CLIP+'<span>다시 찾기</span>';again.addEventListener('click',openWhy);pb.appendChild(again);}}
  /* 3 방향 — 이유 쪽을 골랐으면 그쪽으로 짐작해 확인 */
  var DL={up:'<span class="mfx-up">▲ 상승</span>할 것 같아요',dn:'<span class="mfx-dn">▼ 하락</span>할 것 같아요'};
  var guess=(hasM&&(FIND==='up'||FIND==='dn'))?FIND:'',other=guess==='up'?'dn':'up';
  if(guess)ask(WHYW[guess]+'를 고르셨네요.<br><b>'+S.t+josa(S.t,'이','가')+' '+(guess==='up'?'상승':'하락')+'할 것 같으신 거죠?</b>');
  else ask((hasM?'좋아요.<br>':S.t+josa(S.t,'이군요','군요')+'!<br>')+'<b>'+S.t+josa(S.t,'은','는')+' 어떻게 될 것 같으세요?</b>');
  var dopts=guess?[[guess,'네, '+DL[guess]],[other,'아니요, '+DL[other]]]:[['up',DL.up],['dn',DL.dn]];
  dopts.forEach(function(o){o[2]='';o[3]=o[0]===S.dir;});
  if(choice('dir',!!S.dir,S.dir?(dopts.filter(function(o){return o[0]===S.dir;})[0][1]):'',dopts,function(k){S.dir=k;if(DAYOK){var k0=(k==='up'?'u':'d'),st0=[3,5,7,10,15,20,30,50],rr0=D.r[S.t],i0=0;while(i0<st0.length-1&&(rr0[k0+st0[i0]+'_'+S.days]===undefined||rr0[k0+st0[i0]+'_'+S.days]>6))i0++;if(PCTOK&&st0.slice(i0,i0+4).indexOf(S.pct)<0)PCTOK=false;}}))return;
  /* 4 기간 → 그때까지 얼마나 */
  var dw=S.dir==='up'?'상승':'하락',dc=S.dir==='up'?'mfx-up':'mfx-dn',sg=S.dir==='dn'?'−':'+';
  ask('<b>'+dw+'이 언제까지 이어질 것 같으세요?</b>');
  /* 폭 선택지(12-01) — 너무 흔한 폭은 내놓지 않는다: 그 대상 · 방향 · 기간의 지난 10년 기록이 10번 중 PICK_MAX 번 이하인 폭 가운데 낮은 것부터 네 칸.
     폭 단계 3 · 5 · 7 · 10 · 15 · 20 · 30 · 50%(자료가 네 칸뿐인 묶음은 3 · 5 · 10 · 20). 기간은 1 · 2 · 3개월 고정. */
  var PICK_MAX=6;
  function offer(){var k=(S.dir==='up'?'u':'d'),rr=D.r[S.t],st=[3,5,7,10,15,20,30,50].filter(function(p){return rr[k+p+'_'+S.days]!==undefined;});
   var i=0;while(i<st.length-1&&rr[k+st[i]+'_'+S.days]>PICK_MAX)i++;return st.slice(i,i+4).map(function(p){return [p,rr[k+p+'_'+S.days]];});}
  function fitPct(){if(PCTOK&&!offer().some(function(o){return o[0]===S.pct;}))PCTOK=false;}   /* 기간 · 방향을 바꿔 고른 폭이 선택지에서 빠지면 폭만 다시 묻는다 */
  if(choice('days',DAYOK,'<b>'+MON[S.days]+'개월 후('+UNTIL[S.days]+')</b>까지요.',[20,40,60].map(function(d){return [d,MON[d]+'개월 후까지','',DAYOK&&d===S.days];}),function(d){S.days=d;DAYOK=true;fitPct();}))return;
  ask(MON[S.days]+'개월 후까지군요.<br><b>그때까지 얼마나 '+dw+'할 것 같으세요?</b>');
  if(choice('pct',PCTOK,'<b class="'+dc+'">'+S.pct+'% 이상</b>이요.',offer().map(function(o){var p=o[0],n=o[1];
    return [p,'<b class="'+dc+'">'+sg+p+'% 이상</b><small>지난 10년 10번 중 '+n+'번</small>','mfx-opt',PCTOK&&p===S.pct];}),function(p){S.pct=p;PCTOK=true;}))return;
  /* 5 반응 + 이야기 — 과거 기록은 사실로만(앞날의 보장처럼 말하지 않는다) */
  var rn=rate(),rec='지난 10년 동안 <b>10번 중 '+rn+'번</b>',tier=rn>=9?5:rn>=7?4:rn>=4?3:rn>=2?2:1;
  ask(tier===5?rec+' 있던 일이에요.<br>지난 10년엔 자주 있던 일이지만, 이번에도 그럴지는 지나 봐야 알죠.<br><b>그럼 앞으로 어떤 이야기가 펼쳐질까요?</b>'
   :tier===4?rec+' 있던 일이에요.<br>과거에는 그런 편이었는데, 이번에는 어떨까요?<br><b>그럼 앞으로 어떤 이야기가 펼쳐질까요?</b>'
   :tier===3?rec+' 있던 일이에요.<br>과거 기록만 보면 동전 던지기네요. 앞면일까요, 뒷면일까요?<br><b>그럼 앞으로 어떤 이야기가 펼쳐질까요?</b>'
   :tier===2?'오, '+rec+'뿐이었어요.<br>과거에는 드물었던 쪽을 고르셨네요. 과감한데요?<br><b>어떤 이야기가 숨어 있는지 들려주세요.</b>'
   :rn===0?'와우, 정말요? 지난 10년 동안 <b>한 번도 없던 일</b>이에요.<br>처음 있는 일을 내다보시는 거네요.<br><b>어떤 이야기가 숨어 있는지 꼭 들려주세요.</b>'
   :'와우, 정말요? '+rec+' 있을까 말까 한 일이에요.<br>이게 맞으면 정말 대단한 건데요.<br><b>어떤 이야기가 숨어 있는지 꼭 들려주세요.</b>');
  if(!TXTOK||EDIT==='txt'){var edT=TXTOK;h=inbox();if(edT)h.className+=' mfx-re';TA.placeholder='왜 그렇게 될 것 같은지 이야기를 적어 주세요';h.appendChild(TA);setTimeout(grow,0);
   var sb=el('button','mf-send',edT?'고쳐서 보내기':'보내기');sb.type='button';sb.addEventListener('click',function(){if(S.txt.trim()){TXTOK=true;EDIT='';redraw(!edT);}});h.appendChild(sb);
   if(edT){var kt=el('button','mf-chip mfx-none mfx-keepc','그대로 둘게요');kt.type='button';kt.addEventListener('click',function(){EDIT='';redraw(false);});h.appendChild(kt);}
   if(!edT)return;}
  else{var tb=said('','txt');tb.textContent=S.txt.trim();}
  /* 6 자신감(재미용 — 점수 · 판정에 쓰지 않음) */
  ask(tier<=2?'흥미로운 이야기네요.<br><b>그런데 정말 자신 있으세요?</b>':'잘 들었어요.<br><b>이 시나리오, 얼마나 자신 있으세요?</b>');
  var CL={1:['살짝이요','살짝'],2:['꽤 자신 있어요','꽤'],3:['확신해요!','확신']};
  if(choice('conf',!!CONF,CONF?CL[CONF][0]:'',[1,2,3].map(function(k){return [k,CL[k][0],'',k===CONF];}),function(k){CONF=k;}))return;
  /* 7 등록 */
  var g3=tier<=2?0:tier===3?1:2,RC=[['그래도 과감하게 적어 본 게 멋져요.','과거에 드물던 시나리오에 꽤 자신 있으시군요. 기대할게요.','확신까지! 결과가 정말 궁금해지네요.'],['솔직해서 좋아요. 동전은 던져 봐야 아니까요.','좋아요, 지켜볼게요.','동전 던지기에서 확신이라, 뭔가 보신 게 있군요.'],['신중하시네요. 과거는 과거일 뿐이니까요.','좋아요, 지켜볼게요.','좋아요. 이번에도 과거와 같을지 같이 지켜봐요.']];
  var c=ask(RC[g3][CONF-1]+'<br><b>이 시나리오로 등록할까요?</b>');var hc=el('div');c.appendChild(hc);card(hc,1);
  var cf=el('p','mfx-conf');cf.appendChild(document.createTextNode('자신감 '));for(var k5=1;k5<=3;k5++)cf.appendChild(el('i',k5<=CONF?'on':''));cf.appendChild(el('b','',CL[CONF][1]));hc.querySelector('.mfx-card').insertBefore(cf,hc.querySelector('.mfx-past').nextSibling);
  if(!REG){h=inbox();var rb=el('button','mf-send','등록');rb.type='button';rb.addEventListener('click',function(){REG=true;redraw(true);});h.appendChild(rb);return;}
  said('네, 등록할게요');
  ask('등록했어요! <b>'+UNTIL[S.days]+'</b>에 결과를 알려 드릴게요.<br>그날까지 저도 같이 지켜볼게요.');
  var ce=meRow();
  [['내 기록 보러 갈게요',function(){location.href='mock_myfc_mine.html';}],['하나 더 써 볼게요',function(){KIND='';NAT='';S.t='';EDIT='';resetAfterTarget();drawD();window.scrollTo(0,0);}]].forEach(function(o){var b=el('button','mfx-bub',o[0]);b.type='button';b.addEventListener('click',o[1]);ce.appendChild(b);});};
 KIND='';S.dir='';drawD();   /* 목업 첫 모습 = 인사에 답한 뒤 무엇을 전망할지 고르기 */
}
/* ── B 한 번에 한 질문 ── */
if(MODE==='b'){
 var STEP=1,bar=el('div','mfx-bar'),bi=el('i');bar.appendChild(bi);ROOT.appendChild(bar);var done=el('div','mfx-done');ROOT.appendChild(done);var body=el('div');ROOT.appendChild(body);var nav=el('div','mfx-nav');ROOT.appendChild(nav);
 function go(n){STEP=n;drawB();window.scrollTo(0,0);}
 function chip(html,n){var b=el('button');b.type='button';b.innerHTML=html;b.addEventListener('click',function(){go(n);});done.appendChild(b);}
 var drawB=window.__draw=function(soft){
  bi.style.width=(STEP*20)+'%';done.innerHTML='';
  if(S.t&&STEP>1)chip(S.t,1);if((S.ch.length||S.txt.trim())&&STEP>2)chip('근거 '+(S.ch.length+(S.txt.trim()?1:0))+'개',2);
  if(S.dir&&STEP>3)chip('<span class="'+(S.dir==='up'?'u':'d')+'">'+(S.dir==='up'?'▲ 상승':'▼ 하락')+'</span>',3);if(S.dir&&STEP>4)chip(UNTIL[S.days]+'까지 '+S.pct+'% 이상',4);
  if(!soft){body.innerHTML='';var q=el('div','mfx-q'),h=el('div');body.appendChild(q);body.appendChild(h);
   if(STEP===1){q.textContent='어떤 대상의 시나리오를 쓰시겠습니까?';targetUI(h,function(){go(2);});}
   if(STEP===2){q.textContent=S.t+'에서 어떤 점을 보셨습니까?';var hm=el('div'),hg=el('div');h.appendChild(hm);h.appendChild(hg);var has=matsUI(hm,function(){gotUI(hg,function(){drawB();});drawB(1);});gotUI(hg,function(){drawB();});
    if(has)h.appendChild(el('div','mfx-sub','내 생각 적기'));h.appendChild(TA);}
   if(STEP===3){q.textContent='그래서 어떻게 될 것 같습니까?';var hd=el('div'),ht=el('div','mfx-tally');h.appendChild(hd);h.appendChild(ht);dirUI(hd,function(){go(4);});tally(ht);}
   if(STEP===4){q.textContent='얼마나, 언제까지입니까?';var hp=el('div'),hy=el('div','mfx-gap'),hc=el('div','mfx-gap');h.appendChild(hp);h.appendChild(hy);h.appendChild(hc);
    var re=function(){pctUI(hp,re);daysUI(hy,re);hc.innerHTML='';hc.appendChild(pastP());};re();}
   if(STEP===5){q.textContent='이렇게 등록합니다';card(h,1);}}
  nav.innerHTML='';if(STEP>1){var p=el('button','mf-send mfx-prev','이전');p.type='button';p.addEventListener('click',function(){go(STEP-1);});nav.appendChild(p);}
  if(STEP===5)nav.appendChild(sendBtn());
  else if(STEP===2||STEP===4){var n=el('button','mf-send','다음');n.type='button';n.disabled=STEP===2&&!(S.ch.length||S.txt.trim());n.addEventListener('click',function(){go(STEP+1);});nav.appendChild(n);}};
 drawB();
}
/* ── C 대본 한 줄: 빈칸을 아무 순서로 ── */
if(MODE==='c'){
 var ON='',sc=sec(''),cardC=el('div','mfx-card'),sent=el('p','mfx-sent'),past=el('div'),panel=el('div','mfx-panel');cardC.appendChild(sent);cardC.appendChild(past);sc.appendChild(cardC);sc.appendChild(panel);
 var sw=sec('왜냐하면'),hm=el('div'),hg=el('div'),l2=el('div','mfx-sub','내 생각 적기');sw.appendChild(hm);sw.appendChild(hg);sw.appendChild(l2);sw.appendChild(TA);var hs=el('div');ROOT.appendChild(hs);
 function blank(k,txt,empty,cls){var b=el('button','mfx-blank'+(empty?' is-empty':'')+(ON===k?' is-on':'')+(cls?' '+cls:''),txt);b.type='button';b.addEventListener('click',function(){ON=ON===k?'':k;drawC();});return b;}
 var drawC=window.__draw=function(soft){
  if(!soft){sent.innerHTML='';sent.appendChild(blank('t',S.t||'어떤 대상',!S.t));sent.appendChild(document.createTextNode((S.t?josa(S.t,'은','는'):'은') +' '));
   sent.appendChild(blank('days',MON[S.days]+'개월 후('+UNTIL[S.days]+')',0));sent.appendChild(document.createTextNode('까지 '));sent.appendChild(blank('pct',S.pct+'% 이상',0));sent.appendChild(document.createTextNode(' '));
   sent.appendChild(blank('dir',S.dir?(S.dir==='up'?'상승':'하락'):'상승 · 하락',!S.dir,S.dir==='up'?'u':S.dir==='dn'?'d':''));sent.appendChild(document.createTextNode('할 것 같습니다.'));
   panel.hidden=!ON;panel.innerHTML='';var h=el('div');panel.appendChild(h);var shut=function(){ON='';drawC();};
   if(ON==='t')targetUI(h,function(){CAT=0;OPEN='';ON=S.dir?'':'dir';drawC();});if(ON==='days')daysUI(h,shut);if(ON==='pct')pctUI(h,shut);if(ON==='dir')dirUI(h,shut);
   var has=S.t&&matsUI(hm,function(){drawC(1);});hm.hidden=!has;l2.hidden=!has;sw.hidden=!S.t;}
  past.innerHTML='';if(S.t&&S.dir)past.appendChild(pastP());gotUI(hg,function(){drawC();});hs.innerHTML='';hs.appendChild(sendBtn());};
 ON='t';drawC();
}
})();</script>"""


SYMS = {"삼성전자": "005930.KS", "SK하이닉스": "000660.KS", "엔비디아": "NVDA", "테슬라": "TSLA", "애플": "AAPL", "네패스": "033640.KQ", "태웅": "044490.KQ"}


# 폭 단계 여덟 칸 과거 기록(build_rates.py) — 없는 대상(ETF 없는 묶음)은 옛 네 칸
try:
    WIDE = json.load(open(os.path.join(M.HERE, "rates_wide.json"), encoding="utf-8"))["r"]
except OSError:
    WIDE = {}


def my_face(g):
    """내 쪽 말풍선 그림 = 내 라벨 단계 캐릭터의 얼굴(장면 그림 cast_n 에서 얼굴만 자른 cast_n_face.png). 자른 그림이 없는 단계는 장면 그림 그대로."""
    f = f"grade/cast_{g + 1}_face.png"
    return f if os.path.exists(os.path.join(M.HERE, "output", f)) else f"grade/cast_{g + 1}.webp"


def tri_txt(v, px=12, dec=1, unit="%"):
    """▲ 5.6% — 증감 색, 삼각형 = 숫자 높이 80%(dk.tri_px). 금리 차이 = dec 2 · unit %p."""
    col = dk_UP if v > 0 else dk_DN
    return f'<span style="color:{col};font-weight:700;white-space:nowrap;"><span style="font-size:{M.dk.tri_px(px)}px;">{"▲" if v > 0 else "▼"}</span>{abs(v):.{dec}f}{unit}</span>'


dk_UP, dk_DN = "#D93025", "#1A73E8"


def why_line(w):
    """근거 풀이 선 그래프(12-03 사용자) = 우리 선 그래프(dk.trend_card, 가이드라인 9절) 그대로 — 끝 값은 끝 점 오른쪽 · 1년 일별이라 넘겨 보기(scroll_px).
    점 위 글자는 날짜 대신 `오늘 기준` 증감(가장 높았던 점 ▲n%). 흔한 범위 기준선은 뺌(12-03 사용자: 무슨 뜻인지 모름 — 풀이 문장으로만).
    아래 문장 = 가장 높았던 날 · 값 · 오늘 기준 증감."""
    dk = M.dk
    s = w["series"]   # [월.일, 종가, 해]
    n, vals, labels = len(s), [r[1] for r in s], []
    for i, (d, _, yr) in enumerate(s):   # 달 이름 = 달이 바뀌는 자리 `26.07` · 끝 30거래일 안은 뺌(가이드라인 9절)
        mo = int(d.split(".")[0])
        labels.append(f"{yr % 100}.{mo:02d}" if i and mo != int(s[i - 1][0].split(".")[0]) and i < n - 30 else "")
    lo_mark = w.get("mark") == "min"   # 짚는 점 = 가장 높았던 날(기본) · 가장 낮았던 날(환율처럼 지금이 바닥 쪽일 때) — 12-03 밤 근거 넓힘
    pk = (min if lo_mark else max)(range(n), key=lambda i: vals[i])
    labels = [lb if abs(i - pk) > 25 else "" for i, lb in enumerate(labels)]   # 짚는 날 이름(26.10.06)과 겹치는 달 이름은 뺌(15 → 25: 환율 26.10 · 26.10.27 붙음)
    now, top = vals[-1], vals[pk]
    fmt = lambda v: f"{v:,.2f}"   # noqa: E731
    html_ = dk.trend_card("", labels, [(w.get("name", "S&P 500 최근 1년"), vals, dk.CHART_MAIN, "solid")], fmt, bare=True, scroll_px=760)
    # 덧그림 — trend_card 촘촘한 선과 같은 자리 셈(위 14 · 아래 6 · 높이 TREND_H · 가로 = i ÷ (n − 1) %)
    ticks = dk._trend_ticks(min(vals), max(vals))
    H, t0, t1 = dk.TREND_H, ticks[0], ticks[-1]
    y = lambda v: 14 + (t1 - v) / (t1 - t0) * (H - 14 - 6)   # noqa: E731
    px = pk / (n - 1) * 100
    # ① 가장 높았던 날 세로 기준선(연하게, 선 아래에 깔림) — 12-03 사용자
    vline = f'<span aria-hidden="true" style="position:absolute;left:{px:.2f}%;top:0;bottom:0;width:1px;background:#E2E8F0;"></span>'
    j = html_.find('<svg viewBox="0 0 1000')
    html_ = html_[:j] + vline + html_[j:]
    # ② 가장 높았던 점 + 그 가격(점 위 · 값 글자 검정 12, 가이드라인 9절)
    marks = (f'<span style="position:absolute;left:calc({px:.2f}% - 4px);top:{y(top) - 4:.1f}px;width:8px;height:8px;box-sizing:border-box;border-radius:50%;background:#fff;border:2px solid {dk.CHART_MAIN};"></span>'
             f'<span style="position:absolute;left:{px:.2f}%;top:{max(y(top) - 22, -14):.1f}px;transform:translateX(-50%);font-size:12px;line-height:17px;color:#111;white-space:nowrap;">{fmt(top)}</span>')
    i = html_.find("</svg>", html_.find('preserveAspectRatio="none"')) + 6
    html_ = html_[:i] + marks + html_[i:]
    # ③ 가로축 = 가장 높았던 날 `26.10.06`(진하게)
    m, d = s[pk][0].split(".")
    xk = 'height:26px;margin-top:2px;">'
    k = html_.find(xk) + len(xk)
    html_ = html_[:k] + f'<span style="position:absolute;left:{px:.2f}%;top:0;transform:translateX(-50%);white-space:nowrap;font-size:12px;line-height:20px;color:#111;">{s[pk][2] % 100}.{int(m):02d}.{int(d):02d}</span>' + html_[k:]
    html_ = html_.replace("white-space:nowrap;font-size:14px;line-height:20px;color:#6B7280;", "white-space:nowrap;font-size:12px;line-height:20px;color:#6B7280;")   # 달 이름(14) = 가장 높았던 날(12)과 같게 — 작은 쪽 기준(12-03 사용자)
    # ④ 끝 값 = 가장 높았던 때보다 내렸으니 파랑 + 아래 줄에 증감(가장 높았던 때 대비)
    pp = w.get("chg") == "pp"   # 금리 = %p 차이(퍼센트의 퍼센트를 쓰지 않음)
    chg = (now - top) if pp else (now / top - 1) * 100
    col = dk_DN if chg < 0 else dk_UP
    tt = lambda px=12: tri_txt(chg, px, 2, "%p") if pp else tri_txt(chg, px)   # noqa: E731
    old = f'color:#111;">{fmt(now)}</span>'
    assert old in html_, "끝 값 글자를 못 찾음"
    html_ = html_.replace(old, f'color:{col};">{fmt(now)}<span style="display:block;font-size:12px;line-height:16px;">{tt()}</span></span>')
    extra = int(dk.text_px(re.sub(r"<[^>]+>", "", tt()), 12) - dk.text_px(fmt(now), 13)) + 2   # 아래 증감 줄이 끝 값보다 넓으면(▼0.24%p) 그만큼 오른쪽 칸을 넓혀 세로축에 잘리지 않게
    if extra > 0:
        html_ = re.sub(r"(width:760px;padding-right:)([\d.]+)px", lambda mm: f"{mm.group(1)}{round(float(mm.group(2))) + extra}px", html_, count=1)   # 틀 값이 소수(59.14)라 받아서 정수로
    m, d = s[pk][0].split(".")
    u = {"min": "낮았던"}.get(w.get("mark"), "높았던")
    un = w.get("unit", "")   # 문장 속 값 단위(원 · %) — 그래프 숫자는 범례 이름의 (원) · (%)로
    lead = f'가장 {u} {int(m)}월 {int(d)}일 {fmt(top)}{un}보다 오늘 기준 {tt(15)} {"상승" if chg > 0 else "하락"}한 {fmt(now)}{un}입니다.'
    return html_, lead


def why_news(w):
    """이슈 뉴스 수 = 핫이슈 페이지 그래프 그대로 — 24시간씩 끊어 센 기사 수(주황 선) + 평소 하루(점선, 비교 대상), 끝 값만."""
    dk, ds = M.dk, w["days"]
    labels = [x[0] if i in (0, len(ds) // 2, len(ds) - 1) else "" for i, x in enumerate(ds)]
    series = [("기사", [x[1] for x in ds], dk.CHART_MAIN, "solid"), ("평소", [w["base_day"]] * len(ds), dk.CHART_CMP, "dash")]
    # 끝 값에 단위 `건`(12-03 사용자) — fmt 안에서 붙여 끝 값 칸 폭에 넣는다(뒤에 붙이면 세로축 숫자에 붙음). 세로축 눈금은 정수라 숫자만.
    # 넘겨 보기 = S&P 500 선 그래프와 같은 틀(scroll_px) — 끝 값 ~ 세로축 숫자 10px 도 같게(12-03 밤 사용자)
    h = dk.trend_card(f"날마다 {w['name']} 기사 (건)", labels, series, lambda v: f"{v:.0f}건" if float(v).is_integer() else "", ends_only=True, scroll_px=760)
    return h.replace("white-space:nowrap;font-size:14px;line-height:20px;color:#6B7280;", "white-space:nowrap;font-size:12px;line-height:20px;color:#6B7280;")   # 가로축 날짜 = S&P 500 그래프와 같은 12px


def no_news(mats):
    """1차(12-29) — 기사에서 근거 고르기는 2차라 기사 줄(h)을 뺀다. 빈 분류는 없앤다."""
    out = {}
    for t, cs in mats.items():
        cs = [{**c, "i": [i for i in c["i"] if not i.get("h")]} for c in cs]
        out[t] = [c for c in cs if c["i"]]
    return out


def page(mode, title, name):
    quick = ["코스피", "S&P 500", "삼성전자", "SK하이닉스", "엔비디아"]
    g = M.GRADE_OF.get(M.ME, 0)   # 내 라벨 단계 → 그 단계 그림(라벨 설명 화면 cast_n) · 이름
    logo = {n: M.dk.name_logo(sym, n, 28) for n, sym in SYMS.items()}
    data = {"t": [[n, k, alt, how] for n, k, alt, how in M.TARGETS], "r": {n: WIDE.get(n) or M.RATES[M.RATE_KEY.get(n, n)] for n, *_ in M.TARGETS}, "m": no_news(M.MATS), "q": quick,
            "who": {"q": {"img": "grade/mid_question.webp", "name": "분석이"}, "a": {"img": my_face(g), "name": M.GRADES[g]}},
            "ind": [{"m": x["m"], "name": x["name"].replace(" 업종", ""), "full": x["full"]} for x in M.IND],
            "src": {"kr": "src/kr_report.html", "kr_cal": "src/kr_report.html", "us": "src/daily.html", "us_cal": "src/daily.html", "kr_ind": "src/000660.html", "SK하이닉스": "src/000660.html", "삼성전자": "src/005930.html"}, "ch": {"up": "../../comments/output/stickers/c_up_tablet.webp", "dn": "../../comments/output/stickers/c_down_middle.webp"}, "me": {"img": f"grade/cast_{g + 1}.webp", "label": M.GRADES[g]}, "logo": logo,
            "why": json.load(open(os.path.join(M.HERE, "why_samples.json"), encoding="utf-8"))}   # 근거 풀이 견본 넷(12-03) — 실제 판은 build_materials 가 같은 모양으로 담는다
    for w in data["why"].values():
        if w["kind"] == "line":
            w["html"], w["lead"] = why_line(w)
            del w["series"]
        if w["kind"] == "news":   # 핫이슈 페이지 얼마나 화제인가? 그래프와 같은 모양(mock_issue_watch.news_chart)
            w["html"] = why_news(w)
            del w["days"]
    pop = M.mc.win("mats", "근거 찾기", '<div class="mfx-pop-host"></div><div class="cv-btns"><button type="button" class="cv-yes" data-win-close>선택</button></div>', cls="mfx-pop") if mode in ("a", "d") else ""
    body = CSS + '<div class="mf-w mfx"></div>' + pop + JS.replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("__MODE__", mode)
    M.frame(title, body, name, back="mock_myfc_list.html")


# ── 근거 풀이 유형 모음(12-03 사용자: 유형마다 견본 하나 · 한 화면에서 한번에) ──
TYPES_CSS = """<style>
.mfx-ty{margin:0 0 34px;}
.mfx-ty h3{margin:0 0 6px;font-size:18px;line-height:26px;font-weight:700;color:#111;}
.mfx-ty-st{display:inline-block;margin:0 0 0 6px;padding:0 8px;border-radius:10px;background:#F1F5F9;font-size:12px;line-height:20px;font-weight:700;color:#475569;vertical-align:2px;}
.mfx-ty-st.is-ok{background:#ECFDF5;color:#047857;}
.mfx-ty-d{margin:0 0 4px !important;font-size:14px;line-height:21px;color:#475569;}
.mfx-ty-d b{color:#111;}
.mfx-ty-cap{margin:14px 0 6px !important;font-size:13px;line-height:19px;font-weight:700;color:#6B7280;}
.mfx-ty .mfx-cards{margin:0;}
.mfx-ty-toc{margin:0 0 24px;padding:12px 14px;border:1px solid #E2E8F0;border-radius:10px;background:#F8FAFC;}
.mfx-ty-toc p{margin:0 0 4px !important;font-size:14px;line-height:21px;color:#333;}
.mfx-ty-toc p:last-child{margin:0 !important;}
</style>"""


def types_page():
    """시장 전망(지수 대상) 근거 → 풀이 유형 다섯. 카드 모양은 근거 찾기 창(cardsUI)과 같게 — `하락 근거`를 고른 화면 기준."""
    why = json.load(open(os.path.join(M.HERE, "why_samples.json"), encoding="utf-8"))
    for w in why.values():
        if w["kind"] == "line":
            w["html"], w["lead"] = why_line(w)
            del w["series"]
        if w["kind"] == "news":   # 핫이슈 페이지 얼마나 화제인가? 그래프와 같은 모양(mock_issue_watch.news_chart)
            w["html"] = why_news(w)
            del w["days"]
    # (유형, 이름, 상태, 쓰는 근거, 보여 주는 것, 카드 목록) — 카드 = (쪽 up · dn, 위 작은 줄, 굵은 줄, 아래 줄, 풀이 키, 처음부터 펼침)
    # 12-03 밤 사용자: 시장 근거 넓힘 — A 에 환율 · 미국 10년 금리 · 공포 지수(접어 둠), 새 유형 F 기사 풀이(시장 뉴스 줄)
    T = [("A", "선 그래프 + 문장", "확정",
          "큰 흐름(S&P 500 · 나스닥 · 코스피 · 코스닥) · 투자자 예탁금(한국) · <b>새 후보</b> 원/달러 환율 · 미국 10년 국채 금리 · 공포 지수(VIX)",
          "1년 동안 움직인 길에서 지금이 어디쯤인지",
          [("dn", "큰 흐름 (12.01)", "S&P 500이 아직 더 내릴 것 같습니다", "가장 높았던 때(10.06)보다 5% 아래", "가장 높았던 때(10.06)보다 5% 아래", True),
           ("dn", "원/달러 환율 (12.03) · 새 후보", "원/달러 환율 움직임이 코스피에 부정적으로 작용할 것 같습니다", "1,326원 · 최근 1년 중 가장 낮은 쪽", "1,326원 · 최근 1년 중 가장 낮은 쪽", False),
           ("dn", "미국 10년 국채 금리 (12.02) · 새 후보", "미국 금리 움직임이 시장에 부정적으로 작용할 것 같습니다", "5.07% · 최근 1년 중 높은 쪽", "5.07% · 최근 1년 중 높은 쪽", False),
           ("dn", "공포 지수 (12.02) · 새 후보", "시장의 불안이 다시 커질 것 같습니다", "18.75 · 1주 전 28.29에서 내려옴", "18.75 · 1주 전 28.29에서 내려옴", False)]),
         ("B", "단계 판정표", "새 견본",
          "한국 증시 흐름 (시장 충격 줄이 나오면 같은 모양)",
          "몇 단계로 나누는지, 그중 지금은 어느 단계인지",
          [("dn", "", "한국 증시 전체가 조정을 받고 있습니다", "(12.02) 데이터 기준", "한국 증시 전체가 조정을 받고 있습니다", True)]),
         ("C", "기간별 막대", "새 견본",
          "외국인 n달째 사고팖(한국)",
          "달마다 쌓인 숫자 — ‘몇 달째’가 어디서 시작됐는지",
          [("dn", "", "외국인이 6달째 한국 주식을 팔고 있습니다", "(12.02) 데이터 기준", "외국인이 6달째 한국 주식을 팔고 있습니다", True)]),
         ("D", "평소와 견주기", "새 견본",
          "이슈 셋(관세 · 반도체 수출 규제 · 이란)",
          "날마다 기사 수와 평소 선 — 핫이슈 페이지 그래프와 같은 모양",
          [("dn", "관세 이슈 (12.02)", "관세 이슈가 다시 커질 것 같습니다", "지금 조용함 · 최근 이틀 뉴스 55건(평소 37건)", "지금 조용함 · 최근 이틀 뉴스 55건(평소 37건)", True)]),
         ("E", "일정 설명", "확정",
          "일정 넷(미국 고용 · 금리 결정 · 물가 발표 · 국내 옵션 만기)",
          "언제 무엇이 나오는지, 시장이 그 숫자를 어떻게 읽는지",
          [("dn", "일정", "12월 4일 미국 고용 발표가 시장에 부정적으로 작용할 것 같습니다", "", "12월 4일 미국 고용 발표", True)]),
         ("F", "기사 풀이", "새 유형",
          "시장 뉴스(시장 전체 일 — 수출 · 물가 · 금리 · 통화 · 정부 정책, 언론사 2곳 이상)",
          "무슨 일인지 한 문장, 기사들이 같게 쓴 숫자, 몇 곳이 다뤘는지",
          [("up", "시장 뉴스 (12.02)", "11월 수출 역대 최대 소식이 시장에 긍정적으로 작용할 것 같습니다", "11월 수출 역대 최대 반도체 비중 과반 · 언론사 7곳", "11월 수출 역대 최대 반도체 비중 과반 · 언론사 7곳", True)])]
    toc = "".join(f'<p><b>{k}</b> · {nm} — {use}</p>' for k, nm, _, use, *_ in T)
    body = (TYPES_CSS + '<div class="mf-w mfx">'
            '<p class="mfx-ty-d">시장 전망(지수)을 쓸 때 고를 수 있는 근거와, 펼쳤을 때 풀어 보여 주는 모양 여섯 가지입니다. 유형마다 견본 하나씩 — 카드 오른쪽 ⌄ 로 접고 펼칩니다. `새 후보` 카드는 접어 두었습니다.</p>'
            f'<div class="mfx-ty-toc">{toc}</div>')
    for k, nm, st, use, what, cards in T:
        body += (f'<section class="mfx-ty"><h3>{k} · {nm}<span class="mfx-ty-st{" is-ok" if st == "확정" else ""}">{st}</span></h3>'
                 f'<p class="mfx-ty-d"><b>쓰는 근거</b> · {use}</p><p class="mfx-ty-d"><b>보여 주는 것</b> · {what}</p>'
                 '<p class="mfx-ty-cap">목록 카드 → 펼친 모양</p><div class="mfx-cards">')
        for side, top, key, sub, wk, op in cards:
            body += (f'<button type="button" class="mfx-c is-{side} has-go{" is-open" if op else ""}" aria-pressed="false">'
                     + (f'<span class="mfx-c-n">{top}</span>' if top else "")
                     + f'<span class="mfx-c-t">{key}</span>' + (f'<span class="mfx-c-s">{sub}</span>' if sub else "")
                     + f'<span class="mfx-go is-fold" role="button" tabindex="0" aria-label="근거 자세히" aria-expanded="{"true" if op else "false"}"></span></button>'
                     f'<div class="mfx-more" data-why="{wk}"{"" if op else " hidden"}></div>')
        body += '</div></section>'
    body += "</div>"
    a, b = JS.index("function el("), JS.index("\n", JS.index("function el("))
    c, d = JS.index("var NS="), JS.index("function side(")
    js = ("<script>(function(){var D=" + json.dumps({"why": why}, ensure_ascii=False) + ";\n" + JS[a:b] + "\n" + JS[c:d] +
          "document.querySelectorAll('.mfx-ty [data-why]').forEach(function(h){h.appendChild(whyUI(h.dataset.why));var c=h.previousElementSibling,g=c.querySelector('.mfx-go');"
          "g.addEventListener('click',function(){var o=h.hidden;h.hidden=!o;c.classList.toggle('is-open',o);g.setAttribute('aria-expanded',o);});});})();</script>")
    nf = M.name_file   # 파일 이름 표(mock_my_forecast.name_file)는 건드리지 않고 이 화면만 더함
    M.name_file = lambda n: "why-types" if n == "근거 풀이 유형" else nf(n)
    M.frame("근거 풀이 유형 모음", CSS + body + js, "근거 풀이 유형", back="mock_myfc_list.html")
    M.name_file = nf


CHAR_CSS = """<style>
.mf-part-h{margin:55px 0 16px;font-size:20px;line-height:26px;font-weight:700;color:#111;}   /* 칼럼 소제목(휴대폰에서 보이는 값)과 같게 */
.mf-part-g{margin:14px 0 20px;}
.mf-why.is-full + .mf-part-g{margin-top:10px;}
.mf-part-h + .mf-why.is-full,.mf-part-g + .mf-why.is-full{margin-top:0;}
/* 근거 줄 = 날짜 · 내용 · 내용 바로 뒤 라벨(줄 사이 구분선 없음), 자세한 내용이 있으면 글 바로 뒤 팝업 창 아이콘(누르면 팝업) — 12-30 사용자 */
.mf-evx .mf-ev-box{margin:0;}   /* 카드 아님(12-30 사용자) */
.mf-evx .mfx-c{display:flex;align-items:baseline;gap:8px;margin:0;padding:6px 0;border:0;border-radius:0;background:none;cursor:default;}
.mf-evx .mfx-c.has-go{cursor:pointer;}
.mf-evx .mfx-c::after{display:none;}
.mf-evx .mfx-c-n{flex:none;width:38px;margin:0;color:#6B7280;}
.mf-evx .mfx-c-t{flex:1;min-width:0;font-size:16px;line-height:24px;font-weight:400;}
.mf-evx .mf-popi{margin-left:6px;vertical-align:-3px;color:#6B7280;}
.news-pop-body .mfx-y{padding-top:10px;}
.mfx-y-lead + .mfx-y-ttl{margin-top:16px;}
.mfx-y-n{padding:8px 0;}
.mfx-y-n p{margin:0 !important;font-size:16px;line-height:24px;color:#111;}
.mfx-y-n small{display:flex;align-items:center;gap:6px;margin-top:2px;font-size:13px;line-height:20px;color:#6B7280;}
.mfx-y-n small i{font-style:normal;font-size:12px;line-height:16px;padding:0 4px;border:1px solid #CBD5E1;border-radius:3px;}
.mfx-y-n small a{color:#6B7280;text-decoration:underline;text-underline-offset:3px;}
</style>"""


def ev_rows():
    """근거 줄 그리는 것 한 벌 — (row, box, wrap). 가상 투자자 전망 · 회원 전망이 같이 쓴다. 줄마다 풀이(w)가 있으면 누를 때 팝업."""
    why = {}

    def row(day, text, lab="", w=None):
        """근거 한 줄 — 날짜 · 내용 · 바로 뒤 라벨. w(풀이)가 있으면 누를 때 테마 팝업(data-news-pop), 제목 = 그 줄 내용."""
        inner = ((f'<span class="mfx-c-n">{M.esc(day)}</span>' if day else "") + f'<span class="mfx-c-t">{M.esc(text)}'
                 + (f' <span style="display:inline-block;white-space:nowrap;">{M.src_pills(lab)}{M.POP_ICO if w else ""}</span>' if lab else M.POP_ICO if w else "") + "</span>")   # 아이콘만 다음 줄로 떨어지지 않게 라벨과 한 덩이
        if not w:
            return f'<div class="mfx-c">{inner}</div>', ""
        w = dict(w)
        if w["kind"] == "line":
            w["html"], w["lead"] = why_line(w)
            del w["series"]
        k = str(len(why))
        why[k] = w
        return (f'<button type="button" class="mfx-c has-go" data-news-pop="mf-ev-{k}">{inner}</button>',
                f'<div data-news-pop-body="mf-ev-{k}" data-news-pop-title="{M.esc(text)}" data-why="{k}" hidden></div>')

    def box(rs):
        return f'<div class="mf-ev-box">{"".join(r[0] for r in rs)}</div>' + "".join(r[1] for r in rs)

    def wrap(inner):
        a, b = JS.index("function el("), JS.index("\n", JS.index("function el("))
        c, d = JS.index("var NS="), JS.index("function side(")
        html_ = f'<div class="mfx mf-evx">{inner}</div>'
        js = ("<script>(function(){var D=" + json.dumps({"why": why}, ensure_ascii=False) + ";\n" + JS[a:b] + "\n" + JS[c:d] +
              "document.querySelectorAll('.mf-evx [data-why]').forEach(function(h){h.appendChild(whyUI(h.dataset.why));"
              "document.querySelector('[data-news-pop=\"'+h.getAttribute('data-news-pop-body')+'\"]').addEventListener('click',function(){setTimeout(function(){document.querySelectorAll('.news-pop:not([hidden]) .mfx-y-chart *').forEach(function(x){if(x.scrollWidth>x.clientWidth+20&&/auto|scroll/.test(getComputedStyle(x).overflowX))x.scrollLeft=x.scrollWidth;});},0);});});})();</script>")   # 그래프는 가장 늦은 날부터 보이게
        return CSS + CHAR_CSS + html_ + js
    return row, box, wrap


def fact_page():
    """회원 전망(SK하이닉스)을 연 화면 — 근거 줄을 누르면 그 줄의 실제 값 · 기준이 팝업으로(12-30 사용자). 풀이 자료 = fact_pops.json(12-02 기준 값, 손으로 확인해 적음)."""
    pops = json.load(open(os.path.join(M.HERE, "fact_pops.json"), encoding="utf-8"))

    def hook(fs, past):
        row, box, wrap = ev_rows()
        return wrap(box([row(l["d"], l["t"], l["k"], pops.get(l["t"])) for l in fs]) + f'<ul class="mf-facts">{past}</ul>')

    M.FACT_HOOK = hook
    M.open_page(M.FC[0], "전망을 연 화면", M.FC_CMTS)
    M.FACT_HOOK = None


def char_page(who, name="가상 투자자 전망을 연 화면", file=None):
    """가상 투자자 전망을 연 화면 — 근거 칸 = 전망과 같은 쪽 근거만 한 카드에(투자법 신호 + 글이 댄 재료), 그 아래 지난 기록(12-30 사용자: 상승 전망이면 상승 쪽 근거만).
    반대쪽 재료는 전망 글 셋째 문단에 있다. 풀이 자료 = char_samples.json 의 trig_y · rec_y 칸, 팝업 그림 = 근거 풀이(whyUI)."""
    def evid(inv, past_li):
        row, box, wrap = ev_rows()
        rows = [row(inv["trig_day"], inv["trig_t"], "", inv["trig_y"])] if (inv["trig_d"] == "up") == inv["up"] else []   # 신호가 전망과 반대쪽이면 근거로 싣지 않음
        rows += [row(x["d"], x["t"], x["k"], x.get("y")) for x in M.same_side(inv)]
        rec = M.rec_short(inv)
        past = f'<div class="mf-ev-h">{M.ev_head("clock", "지난 기록", "gray")}</div>{box([row("", rec, "", inv["rec_y"])])}' if rec else ""
        return wrap(box(rows) + past)

    M.EV_HOOK = evid
    nf = M.name_file
    if file:
        M.name_file = lambda n: file if n == name else nf(n)
    M.open_page(next(f for f in M.FC if f[0] == who), name)
    M.EV_HOOK, M.name_file = None, nf


def _parts_inv():
    """글 묶음 견본 — parts_sample.json = 운영 전망 한 줄(f: 대상 · 그날 값 · 종가 · 재료 · 기록) + AI 답(got). 화면 조각은 운영과 같은 forecast_parts.build 가 만든다."""
    import forecast_ai as FA
    import forecast_parts as P
    x = json.load(open(os.path.join(M.HERE, "parts_sample.json"), encoding="utf-8"))
    f, got = x["f"], x["got"]
    f = {**f, "dir": got["dir"], "pieces": got, "support": [r["n"] for r in got["good"]]}
    e, md = FA.evidence(f), lambda d: f"{int(d[5:7])}.{d[8:]}"
    up = got["dir"] == "상승"
    return {"name": f["name"], "ava": FA.person(f["id"]).get("avatar"), "target": f["nm"], "sym": x["sym"], "up": up, "pct": f["pct"], "n": f["n10"], "days": f["days"], "wrote": md(f["day"]), "until": md(f["until"]),
            "close": f["close"], "chg": 0.0, "conf": f["conf"], "title": got["title"], "text": P.plain(f["mats"]["items"], got["dir"], got), "parts": e["parts"], "more": e.get("more"),
            "trig_t": e["trig"]["t"] if e.get("trig") else "", "trig_d": "up" if f["sig"] == "상승" else "dn", "trig_day": md(f["day"]),
            "trig_y": {"kind": "text", **(e.get("trig") or {}).get("y", {})}, "rec_y": {"kind": "text", "lead": f["rec"]["sent"], "rows": [["신호가 나온 때", f"{f['rec']['n']}번 가운데 {f['rec']['hit']}번"]] if f["rec"].get("n") else []},
            "ev": {"same": [{"s": "up" if up else "dn", "t": r["t"], "d": md(r["d"]), "k": r["k"], "y": {"kind": "text", **r["y"]}} for r in e["same"]], "opp": [], "said": [], "flat": []}}


def char_parts_page():
    """가상 투자자 전망을 연 화면 — 글 묶음(12-31 사용자 확정): 투자법 이름 없이 대상의 자리로 열고 · 수치는 그래프로 · `호재 소식` · `악재 소식` · `시장 상황` 묶음 제목(아이콘). 근거 칸은 그대로."""
    import forecast_parts as P
    x = _parts_inv()
    M.INV[x["name"]] = x
    f = (x["name"], x["target"], x["up"], x["pct"], x["days"], x["until"], "run", x["text"])
    M.FC.append(f)
    M.BODY_HOOK = lambda inv: P.html(inv["parts"])
    try:
        char_page(x["name"], "가상 투자자 전망을 연 화면 (글 묶음)", "open-char-parts")
    finally:
        M.BODY_HOOK = None
        M.FC.remove(f)
        del M.INV[x["name"]]


def news_check_page():
    """기사 풀이 1번 규칙 자동 결과(12-03 밤 사용자: 손대지 않은 결과를 보고 F 를 둘지 정함) — news_check.json(build_news_check.py) 그대로.
    12-04 고침 다섯: 시황 결과 뺌 · 꼬리표 안 씀(두 문장 다 둠) · 숫자 든 사실 문장 · 문장에 그대로 있는 숫자만 · 뺀 사건과 까닭."""
    nc = json.load(open(os.path.join(M.HERE, "news_check.json"), encoding="utf-8"))
    why, c, win = {}, nc["count"], nc["win"]
    md = lambda d: f"{int(d[5:7])}.{d[8:10]}"
    for r in nc["rows"]:
        gone = ", ".join(f"{n} {v}" for n, v in r["gone"][:3]) + (f" 외 {len(r['gone']) - 3}개" if len(r["gone"]) > 3 else "")
        why[r["event"]] = {"kind": "article", "lead": r["lead"] + ("" if r["formal"] else " (끝말 못 바꿈)"), "rows": r["nums"],
                           "note": f'{r["who"] + " · " if r["who"] else ""}언론사 {r["outlets"]}곳이 보도했습니다. 숫자는 두 곳 이상이 같게 쓰고 사실 문장에 그대로 있는 것만 실었습니다.'
                                   + (f' (실을 숫자 {r["more"]}개 더 있음)' if r["more"] else "") + (f' · 문장에 없어 뺀 숫자: {gone}' if gone else ""),
                           "src": f'{md(r["day"])} 기사 기준'}

    def card(r, op):
        e = html.escape(r["event"])
        return (f'<button type="button" class="mfx-c is-up has-go{" is-open" if op else ""}" aria-pressed="false">'
                f'<span class="mfx-c-n">시장 뉴스 ({md(r["day"])}) · 언론사 {r["outlets"]}곳 · {r["cat"]}</span>'
                f'<span class="mfx-c-t">{e}</span>'
                f'<span class="mfx-c-s">오를 만한 이유 창: {e} 소식이 시장에 긍정적으로 작용할 것 같습니다</span>'
                f'<span class="mfx-c-s">내릴 만한 이유 창: {e} 소식이 시장에 부정적으로 작용할 것 같습니다</span>'
                f'<span class="mfx-go is-fold" role="button" tabindex="0" aria-label="근거 자세히" aria-expanded="{"true" if op else "false"}"></span></button>'
                f'<div class="mfx-more" data-why="{e}"{"" if op else " hidden"}></div>')
    rs, dr = nc["rows"], nc["drop"]
    body = (TYPES_CSS + '<style>.mfx-dr{margin:12px 0 0;padding:0;list-style:none;}.mfx-dr li{padding:10px 0;border-top:1px solid #E2E8F0;}'
            '.mfx-dr li:first-child{border-top:0;}.mfx-dr b{display:block;font-size:15px;line-height:22px;color:#111;}'
            '.mfx-dr span{display:block;margin:2px 0 0;font-size:13px;line-height:19px;color:#6B7280;}</style>'
            '<div class="mf-w mfx">'
            f'<p class="mfx-ty-d">최근 {nc["days"]}일({md(nc["today"])}까지) 한국 뉴스 수집 기록에 1번 규칙을 그대로 돌린 결과입니다. 사람이 고치지 않았습니다. 문장 끝말(합니다체)만 기계로 바꿨습니다.</p>'
            '<div class="mfx-ty-toc">'
            f'<p><b>1</b> · 시장 전체 일 · 언론사 2곳 이상 — {c["all"]}건</p>'
            f'<p><b>2</b> · 시황 결과 기사 뺌(주가 움직임은 다른 풀이가 다룸) — {c["market"]}건</p>'
            f'<p><b>3</b> · 두 곳 이상이 같게 쓴 숫자 있음 — {c["agreed"]}건</p>'
            f'<p><b>4</b> · 그 숫자가 사실 문장에 그대로 있음 — {c["num"]}건</p>'
            f'<p><b>5</b> · 언론사 수 위 {win}건만 근거 찾기 창에(오를 · 내릴 만한 이유 창 둘 다, 쪽은 독자가 고름)</p></div>')
    body += f'<section class="mfx-ty"><h3>근거 찾기 창에 오르는 기사<span class="mfx-ty-st">{min(win, len(rs))}건</span></h3><div class="mfx-cards">'
    body += "".join(card(r, False) for r in rs[:win]) + "</div>"
    if rs[win:]:
        body += f'<p class="mfx-ty-cap">규칙은 통과했지만 {win}위 밖 — {len(rs) - win}건</p><div class="mfx-cards">' + "".join(card(r, False) for r in rs[win:]) + "</div>"
    body += "</section>"
    if dr:
        body += f'<section class="mfx-ty"><h3>뺀 사건과 까닭<span class="mfx-ty-st">{len(dr)}건</span></h3><ul class="mfx-dr">'
        for r in dr:
            g = ", ".join(f"{n} {v}" for n, v in r.get("gone") or [])
            body += (f'<li><b>{html.escape(r["event"])}</b><span>{md(r["day"])} · 언론사 {r["outlets"]}곳 · {r["why"]}'
                     + (f" ({html.escape(g)})" if g else "") + "</span></li>")
        body += "</ul></section>"
    body += "</div>"
    a, b = JS.index("function el("), JS.index("\n", JS.index("function el("))
    c0, d = JS.index("var NS="), JS.index("function side(")
    js = ("<script>(function(){var D=" + json.dumps({"why": why}, ensure_ascii=False) + ";\n" + JS[a:b] + "\n" + JS[c0:d] +
          "document.querySelectorAll('.mfx-ty [data-why]').forEach(function(h){h.appendChild(whyUI(h.dataset.why));var c=h.previousElementSibling,g=c.querySelector('.mfx-go');"
          "g.addEventListener('click',function(){var o=h.hidden;h.hidden=!o;c.classList.toggle('is-open',o);g.setAttribute('aria-expanded',o);});});})();</script>")
    nf = M.name_file
    M.name_file = lambda n: "news-check" if n == "기사 풀이 자동 결과" else nf(n)
    M.frame("기사 풀이 자동 결과", CSS + body + js, "기사 풀이 자동 결과", back="mock_myfc_list.html")
    M.name_file = nf


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    page("d", "전망 글쓰기", "전망 글쓰기 과정")
    types_page()
    news_check_page()
    fact_page()   # 회원 전망(SK하이닉스) — mock_my_forecast 가 그린 것 위에 팝업까지 다시 그림
    char_page("새벽수산시장")   # 종목 전망(봉차트 있음)
    char_page("연필깎는쌤", "가상 투자자 전망을 연 화면 (지수)", "open-char-index")   # 지수 전망(조건 = 선 그래프)
    char_parts_page()   # 글 묶음(12-31 확정)


# ── 첫 장면 시안 셋(12-01 사용자: 첫 장면부터 차근차근, 주고받는 느낌) ──
SCENE_CSS = """<style>
.mfx-scene{margin:0 0 34px;}
.mfx-cap{margin:18px 0 8px !important;padding-top:12px;border-top:1px dashed #CBD5E1;font-size:13px;line-height:19px;font-weight:700;color:#6B7280;}
.mfx-chat>.mfx-cap:first-child{margin-top:0 !important;padding-top:0;border-top:0;}
.mfx-scene h3{display:flex;align-items:center;gap:8px;margin:0 0 4px;font-size:16px;line-height:24px;font-weight:700;color:#111;}
.mfx-scene>p.why{margin:0 0 14px;font-size:13px;line-height:19px;color:#6B7280;}
.mfx-scene .mfx-chat{padding:16px 12px;border:2px dashed #CBD5E1;border-radius:10px;background:#fff;}
.mfx-row .nm{display:block;margin:0 0 3px;font-size:13px;line-height:19px;color:#6B7280;}
.mfx-bub+.mfx-bub{margin-top:6px;}
.mfx-row .col{display:flex;flex-direction:column;align-items:flex-start;}
.mfx-row.me .col{align-items:flex-end;}
.mfx-row.me .mfx-bub.is-on{border-color:#111;font-weight:700;}
.mfx-row.me .mfx-bub.mfx-opt{text-align:right;}
.mfx-opt small{display:block;margin-top:1px;font-size:13px;line-height:19px;font-weight:400;color:#6B7280;}
.mfx-ta{box-sizing:border-box;width:100%;min-height:96px;padding:10px 12px;border:1px solid #CBD5E1;border-radius:8px;font-size:16px;line-height:24px;color:#111;background:#fff;}
.mfx-atts-in{margin:8px 0 0 !important;}
.mfx-atts-in li{padding:7px 10px !important;font-size:14px !important;line-height:20px !important;}
.mfx-bar{display:flex !important;align-items:center;gap:8px;box-sizing:border-box;height:56px;margin:16px 0 0;padding:0 8px;border:1px solid #E2E8F0;background:#fff;border-radius:12px;}
.mfx-clip,.mfx-go{flex:none;display:inline-flex !important;align-items:center;justify-content:center;box-sizing:border-box;width:40px !important;height:40px !important;min-height:40px;margin:0;padding:0;border:0;border-radius:18px;background:#F1F5F9;color:#111;font:inherit;font-size:18px;font-weight:700;cursor:pointer;}
.mfx-go{background:#111;color:#fff;}
.mfx-bar-in{flex:1;min-width:0;box-sizing:border-box;height:40px;padding:9px 14px;border:1px solid #CBD5E1;border-radius:18px;font-size:15px;line-height:20px;color:#9CA3AF;}
.mfx-ib{display:inline-flex;align-items:center;gap:6px;}
.mfx-tabs{display:flex;gap:16px;margin:0 0 10px;}
.mfx-tabs button{padding:4px 0;border:0;border-bottom:2px solid transparent;background:none;font:inherit;font-size:15px;line-height:22px;color:#6B7280;cursor:pointer;}
.mfx-tabs button[aria-pressed="true"]{border-bottom-color:#111;color:#111;font-weight:700;}
</style>"""


def scene_page():
    g0 = M.GRADE_OF.get(M.ME, 0)   # 내 쪽 = 내 라벨 단계 캐릭터(12-01)
    me, q = f'<img class="av" src="{my_face(g0)}" alt="{M.GRADES[g0]}">', '<img class="av" src="grade/mid_question.webp" alt="분석이">'

    def ask(*lines, name=""):
        nm = f'<span class="nm">{name}</span>' if name else ""
        return f'<div class="mfx-row">{q}<div class="col">{nm}' + "".join(f'<div class="mfx-bub">{t}</div>' for t in lines) + "</div></div>"

    def reply(*chips, on=0):
        return (f'<div class="mfx-row me">{me}<div class="col">'
                + "".join(f'<button type="button" class="mfx-bub{" is-on" if i == on else ""}">{c}</button>' for i, c in enumerate(chips)) + "</div></div>")

    pick = (f'<div class="mfx-row me">{me}<div class="col mfx-pick"><div class="mfx-bub mfx-pickb"><div class="mf-chips">'
            + "".join(f'<button class="mf-chip" type="button" aria-pressed="false">{k}</button>' for k in ("지수", "업종", "종목")) + "</div></div></div></div>")
    opt = (f'<div class="mfx-row me">{me}<div class="col">'
           + "".join(f'<button type="button" class="mfx-bub mfx-opt">{t}<small>{sub}</small></button>'
                     for t, sub in (("요즘 시장을 전망", "코스피 · 코스닥 · S&P 500 · 나스닥"), ("핫한 분야를 전망", "반도체 · 2차전지 · 바이오 …"), ("내가 관심을 둔 종목을 전망", "삼성전자 · 엔비디아 …")))
           + "</div></div>")
    HOT_KR = ('반도체', '2차전지', '바이오', '자동차', '조선', '원전 · 발전설비', '건설', '은행')
    KR_CHIPS = ('<div class="mfx-in mfx-right"><div class="mf-chips mfx-pickc">' + "".join(
        f'<button class="mf-chip" type="button" aria-pressed="false">{x["name"].replace(" 업종", "")}</button>'
        for x in M.IND if x["m"] == "kr" and x["name"].replace(" 업종", "") in HOT_KR) + '<button class="mf-chip mfx-none" type="button">찾는 분야가 없어요</button>' + "</div></div>")
    scenes = [
        ("확정", "첫 장면 — 인사 한 말풍선 · 네 · 무엇을 전망",
         "인사와 질문은 말풍선 하나, 내가 ‘네, 도와주세요’를 누르면 무엇을 전망할지 묻고 내 말풍선 셋에서 고릅니다.",
         ask("안녕하세요, 작가님!<br><b>오늘의 시나리오 작성을 도와드릴까요?</b>") + reply("네, 도와주세요", "혼자 써 볼게요", on=0)
         + ask("좋아요.<br><b>먼저 무엇을 전망할지 골라 주세요.</b>") + opt),
        ("확정", "분야를 골랐을 때 — 어느 나라에서 뜨는지",
         "질문 하나로 ‘어느 나라에서 뜨는 분야요?’라고 묻고, 내 답은 ‘한국에서요 · 미국에서요’입니다.",
         reply("핫한 분야를 전망") + ask("<b>어느 나라에서 뜨는 분야요?</b>") + reply("한국에서요", "미국에서요", on=0)
         + ask("<b>어떤 분야요?</b>") + KR_CHIPS),
    ]
    # ── 둘째 장면(시나리오 쓰기 · 근거 찾기) 시안 셋 ──
    lg = M.dk.name_logo(SYMS["SK하이닉스"], "SK하이닉스", 28)
    clip = ('<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M16.5 9.6l-6.2 6.2a4 4 0 0 1-5.7-5.7l6.6-6.6a2.7 2.7 0 0 1 3.8 3.8l-6.5 6.5a1.3 1.3 0 0 1-1.9-1.9l6-6"/></svg>')
    txt = "메모리 값이 계속 오르고 있어서 다음 실적 발표 전까지는 분위기가 이어질 것 같아요."
    att = '<ul class="mfx-atts"><li class="is-up"><span><em>▲</em>반도체 업계 메모리 값이 오르고 있습니다</span><button type="button" aria-label="빼기">×</button></li></ul>'
    att_in = '<ul class="mfx-atts mfx-atts-in"><li class="is-up"><span><em>▲</em>반도체 업계 메모리 값이 오르고 있습니다</span></li></ul>'
    chose = f'<div class="mfx-row me">{me}<div class="col"><div class="mfx-bub"><span class="mfx-logo">{lg}</span><b>SK하이닉스</b>를 전망할게요.</div></div></div>'
    q2 = ask("SK하이닉스군요!<br><b>앞으로 어떤 이야기가 펼쳐질까요?</b>")
    att_btn = f'<button type="button" class="mfx-att-btn">{clip}<span>근거 찾기</span></button>'
    sent = f'<div class="mfx-row me">{me}<div class="col"><div class="mfx-bub">{txt}</div></div></div>'
    # 자료를 먼저 찾아 줄지 묻는 흐름(12-01) — 근거를 먼저 내밀지 않고, 묻고 나서만 보여 줌
    see_btn = f'<div class="mfx-in mfx-right"><button type="button" class="mfx-att-btn">{clip}<span>오를 만한 이유 찾기</span></button></div>'
    write_box = f'<div class="mfx-in"><div class="mfx-ta">{txt}</div><button type="button" class="mf-send">보내기</button></div>'
    picked = (f'<div class="mfx-row me">{me}<div class="col"><div class="mfx-bub">이게 눈에 띄네요.{att_in}'
              f'<button type="button" class="mfx-att-btn mfx-again">{clip}<span>다시 찾기</span></button></div></div></div>')
    my_n = f'<div class="mfx-row me">{me}<div class="col"><div class="mfx-bub">괜찮아요, 바로 정할게요</div></div></div>'
    scenes += [
        ("확정", "둘째 장면 — 오를 만한 이유 · 내릴 만한 이유 중에 찾기",
         "대상을 고르면 관련 자료를 찾아볼지 묻고, 내 말풍선에서 오를 만한 이유 · 내릴 만한 이유 · 바로 정하기를 고릅니다. `오를 만한 이유 찾기` 버튼으로 창을 열어 고릅니다(`골랐어요` 버튼 없음).",
         chose + ask("SK하이닉스에 관심이 많으셨군요!<br><b>제가 관련 자료를 찾아볼까요?</b>")
         + reply('<span class="mfx-up">▲</span> 오를 만한 이유를 찾아 주세요', '<span class="mfx-dn">▼</span> 내릴 만한 이유를 찾아 주세요', "괜찮아요, 바로 정할게요", on=0)
         + ask('오를 만한 이유를 찾아볼게요.<br><b>눈에 띄는 걸 골라 보세요.</b>') + see_btn
         + '<p class="mfx-cap">창에서 고르고 닫으면 바로 내 말이 되고 다음으로 넘어갑니다. 버튼은 `다시 찾기`로 바뀌어 더 넣거나 뺄 수 있습니다.</p>' + picked),
    ]

    def out(lst, title, name):
        body = CSS + SCENE_CSS + '<div class="mf-w mfx">' + "".join(
            f'<div class="mfx-scene"><h3><span class="mf-tagname">{tag}</span>{t}</h3><p class="why">{why}</p><div class="mfx-chat">{chat}</div></div>'
            for tag, t, why, chat in lst) + "</div>"
        M.frame(title, body, name, back="mock_myfc_list.html")
    # 확정된 것과 고를 시안을 다른 목업으로(12-01: 섞여 있으면 고르기 어렵다)
    # ── 셋째 장면(상승 · 하락 고르기) 시안 셋(12-01) — 앞 장면 = 자료 고르고 이야기 보낸 뒤 ──
    story = f'<div class="mfx-row me">{me}<div class="col"><div class="mfx-bub">{txt}</div></div></div>'
    up_b = '<span class="mfx-up">▲ 상승</span>할 것 같아요'
    dn_b = '<span class="mfx-dn">▼ 하락</span>할 것 같아요'
    scenes += [
        ("확정", "셋째 장면 — 자료 쪽을 골랐을 때: 짐작해 확인",
         "오를 만한 이유(또는 내릴 만한 이유)를 골라 붙였으면 그쪽으로 짐작해 묻고, 내 말풍선으로 네 · 아니요를 답합니다.",
         picked + ask('오를 만한 이유를 고르셨네요.<br><b>SK하이닉스가 상승할 것 같으신 거죠?</b>')
         + f'<div class="mfx-row me">{me}<div class="col"><button type="button" class="mfx-bub is-on">네, {up_b}</button><button type="button" class="mfx-bub">아니요, {dn_b}</button></div></div>'),
        ("확정", "셋째 장면 — 바로 정할게요를 골랐을 때: 둘 중에 고르기",
         "자료를 안 본 사람에게는 짐작하지 않고 묻습니다. 내 말풍선 둘 중에서 고릅니다.",
         my_n + ask("좋아요.<br><b>SK하이닉스는 어떻게 될 것 같으세요?</b>")
         + f'<div class="mfx-row me">{me}<div class="col"><button type="button" class="mfx-bub is-on">{up_b}</button><button type="button" class="mfx-bub">{dn_b}</button></div></div>'),
    ]

    # ── 넷째 장면(폭 · 기간) 시안 셋(12-01) — 앞 = 상승할 것 같아요 ──
    dir_b = f'<div class="mfx-row me">{me}<div class="col"><div class="mfx-bub">네, {up_b}</div></div></div>'

    def chips(items, on, cls=""):
        return (f'<div class="mf-chips {cls}">' + "".join(f'<button class="mf-chip" type="button" aria-pressed="{"true" if i == on else "false"}">{t}</button>' for i, t in enumerate(items)) + "</div>")
    pct_c, day_c = chips(["+3%", "+5%", "+10%", "+20%"], 1, "mf-pcts"), chips(["1개월 후까지", "2개월 후까지", "3개월 후까지"], 0)

    def my(html):
        return f'<div class="mfx-row me">{me}<div class="col"><div class="mfx-bub">{html}</div></div></div>'
    scenes += [
        ("확정", "넷째 장면 — 기간 먼저, 그때까지 얼마나",
         "언제까지 이어질지를 먼저 묻고, 답한 기간을 받아 그때까지 얼마나를 묻습니다. 폭마다 지난 10년 기록을 같이 보여 줍니다. 너무 흔한 폭은 내놓지 않습니다 — 그 대상 · 기간에서 10번 중 6번 이하였던 폭만, 낮은 것부터 네 칸(대상마다 다름).",
         dir_b + ask("<b>상승이 언제까지 이어질 것 같으세요?</b>") + my("<b>2개월 후(1.30)</b>까지요.")
         + ask("2개월 후까지군요.<br><b>그때까지 얼마나 상승할 것 같으세요?</b>")
         + f'<div class="mfx-row me">{me}<div class="col">' + "".join(
             f'<button type="button" class="mfx-bub mfx-opt"><b class="mfx-up">+{p}% 이상</b><small>지난 10년 10번 중 {n}번</small></button>'
             for p, n in ((10, 6), (15, 4), (20, 3), (30, 1))) + "</div></div>"),
    ]
    card5 = ('<div class="mfx-card"><p class="mfx-line">SK하이닉스는 1.30까지 20% 이상 <span class="u">상승</span>할 것 같습니다.</p>'
             '<p class="mfx-past">과거 기록 <b>10번 중 3번</b> — 지난 10년 동안 2개월 안에 그렇게 된 횟수입니다</p>'
             '<p class="mfx-conf">자신감 <i class="on"></i><i class="on"></i><i class="on"></i><b>확신</b></p>'
             f'<ul class="mfx-why"><li>반도체 업계 메모리 값이 오르고 있습니다</li><li>{txt}</li></ul></div>')
    def rx(pick, line):
        return my(f'<b class="mfx-up">{pick}</b>이요.') + ask(line)
    scenes += [
        ("확정", "다섯째 장면 — 과거 기록에 따라 다른 반응 · 이야기 쓰기",
         "폭을 고르면 과거 기록을 알려 주며 반응합니다. 과거 기록은 사실로만 말하고 앞날의 보장처럼 말하지 않습니다(자주 있던 일도 ‘이번에도 그럴지는 지나 봐야’). 드물던 일은 놀라며 궁금해합니다. 점수 말은 하지 않습니다. 아래는 다섯 가지 반응.",
         '<p class="mfx-cap">10번 중 9번 이상 — 자주 있던 일</p>'
         + rx("3% 이상", "지난 10년 동안 <b>10번 중 9번</b> 있던 일이에요.<br>지난 10년엔 자주 있던 일이지만, 이번에도 그럴지는 지나 봐야 알죠.<br><b>그럼 앞으로 어떤 이야기가 펼쳐질까요?</b>")
         + '<p class="mfx-cap">10번 중 7 ~ 8번 — 그런 편이던 일</p>'
         + rx("5% 이상", "지난 10년 동안 <b>10번 중 7번</b> 있던 일이에요.<br>과거에는 그런 편이었는데, 이번에는 어떨까요?<br><b>그럼 앞으로 어떤 이야기가 펼쳐질까요?</b>")
         + '<p class="mfx-cap">10번 중 4 ~ 6번 — 동전 던지기</p>'
         + rx("10% 이상", "지난 10년 동안 <b>10번 중 5번</b> 있던 일이에요.<br>과거 기록만 보면 동전 던지기네요. 앞면일까요, 뒷면일까요?<br><b>그럼 앞으로 어떤 이야기가 펼쳐질까요?</b>")
         + '<p class="mfx-cap">10번 중 2 ~ 3번 — 드물던 일</p>'
         + rx("20% 이상", "오, 지난 10년 동안 <b>10번 중 3번</b>뿐이었어요.<br>과거에는 드물었던 쪽을 고르셨네요. 과감한데요?<br><b>어떤 이야기가 숨어 있는지 들려주세요.</b>")
         + '<p class="mfx-cap">10번 중 1번 이하 — 놀라기</p>'
         + rx("20% 이상", "와우, 정말요? 지난 10년 동안 <b>10번 중 1번</b> 있을까 말까 한 일이에요.<br>이게 맞으면 정말 대단한 건데요.<br><b>어떤 이야기가 숨어 있는지 꼭 들려주세요.</b>")
         + write_box),
        ("확정", "여섯째 장면 — 자신감 · 등록",
         "이야기를 보내면 자신감을 묻습니다(드문 시나리오면 ‘그런데 정말 자신 있으세요?’). 답에 맞춰 한마디 하고 시나리오 카드와 등록. 자신감은 재미용 표시(점수 · 판정에 쓰지 않음).",
         story + ask("흥미로운 이야기네요.<br><b>그런데 정말 자신 있으세요?</b>")
         + reply("살짝이요", "꽤 자신 있어요", "확신해요!", on=2)
         + f'<div class="mfx-row">{q}<div class="col"><div class="mfx-bub">확신까지! 결과가 정말 궁금해지네요.<br><b>이 시나리오로 등록할까요?</b></div>{card5}</div></div>'
         + '<div class="mfx-in"><button type="button" class="mf-send">등록</button></div>'),
    ]
    scenes += [
        ("확정", "일곱째 장면 — 등록한 뒤",
         "등록을 누르면 대화 안에서 마지막 한마디를 하고, 내 말풍선 둘로 다음 길을 고릅니다. 점수 말은 하지 않습니다.",
         my("네, 등록할게요") + ask("등록했어요! <b>1.30</b>에 결과를 알려 드릴게요.<br>그날까지 저도 같이 지켜볼게요.")
         + reply("내 기록 보러 갈게요", "하나 더 써 볼게요", on=-1)),
    ]
    scenes += [
        ("확정", "지난 답 고치기 — 아래 대화는 지우지 않는다",
         "지난 내 답을 누르면 그 자리에서만 다시 고릅니다. 아래 대화는 흐리게 남고, `그대로 둘게요`로 닫습니다. 답을 바꿔도 뒤의 답(폭 · 이야기 · 자신감)은 그대로 — 대상을 바꿀 때만 뒤를 처음부터 다시 정합니다.",
         ask("<b>상승이 언제까지 이어질 것 같으세요?</b>")
         + f'<div class="mfx-row me">{me}<div class="col"><button type="button" class="mfx-bub">1개월 후까지</button><button type="button" class="mfx-bub is-on">2개월 후까지</button>'
           '<button type="button" class="mfx-bub">3개월 후까지</button><button type="button" class="mfx-bub mfx-keep">그대로 둘게요</button></div></div>'
         + '<div style="opacity:.35;">' + ask("2개월 후까지군요.<br><b>그때까지 얼마나 상승할 것 같으세요?</b>") + my('<b class="mfx-up">10% 이상</b>이요.') + story + '</div>'),
    ]
    out([x for x in scenes if x[0] == "확정"], "전망 글쓰기 — 확정된 장면", "확정된 장면들")

    # ── 자료 찾기 말 시안(12-01: `하락 자료를 찾아 주세요`가 딱딱하다 — 시나리오답게 다른 말로) ──
    def find_alt(tag, title, why, up, dn, back):
        return (tag, title, why,
                chose + ask("SK하이닉스에 관심이 많으셨군요!<br><b>제가 관련 자료를 찾아볼까요?</b>")
                + reply(up, dn, "괜찮아요, 바로 정할게요", on=-1)
                + '<p class="mfx-cap">아래쪽을 골랐을 때 묻는 쪽의 말</p>' + ask(back))
    U, Dn = '<span class="mfx-up">▲</span> ', '<span class="mfx-dn">▼</span> '
    alts_f = [
        find_alt("시안 A", "빨간불 · 파란불", "주식 화면에서 오르면 빨강, 내리면 파랑인 것을 그대로 말로. 우리 화면 색과도 같습니다.",
                 U + '<span class="mfx-up">빨간불</span> 켜질 이야기를 찾아 주세요', Dn + '<span class="mfx-dn">파란불</span> 켜질 이야기를 찾아 주세요',
                 '<span class="mfx-dn">파란불</span> 쪽 이야기를 찾아 왔어요.<br><b>눈에 띄는 걸 골라 보세요.</b>'),
        find_alt("시안 B", "좋은 소식 · 나쁜 소식", "가장 쉬운 말. 다만 내리는 쪽을 전망하는 사람에게는 ‘나쁜 소식’이 좋은 소식입니다.",
                 U + '좋은 소식을 찾아 주세요', Dn + '나쁜 소식을 찾아 주세요',
                 '나쁜 소식을 찾아 왔어요.<br><b>눈에 띄는 걸 골라 보세요.</b>'),
        find_alt("시안 C", "오를 만한 이유 · 내릴 만한 이유", "상승 · 하락을 풀어 쓴 말. 딱딱함은 덜하지만 재미는 덜합니다.",
                 U + '오를 만한 이유를 찾아 주세요', Dn + '내릴 만한 이유를 찾아 주세요',
                 '내릴 만한 이유를 찾아 왔어요.<br><b>눈에 띄는 걸 골라 보세요.</b>'),
        find_alt("시안 D", "해피엔딩 · 새드엔딩", "시나리오에 맞춘 영화 말. 재미는 가장 크지만, 내리는 쪽을 ‘새드’로 부르는 셈입니다.",
                 U + '해피엔딩 쪽 이야기를 찾아 주세요', Dn + '새드엔딩 쪽 이야기를 찾아 주세요',
                 '새드엔딩 쪽 이야기를 찾아 왔어요.<br><b>눈에 띄는 걸 골라 보세요.</b>'),
    ]
    # 12-01 시안 C(오를 만한 이유 · 내릴 만한 이유) 확정 — 시안 목업은 휴지통


if __name__ == "__main__":
    scene_page()
