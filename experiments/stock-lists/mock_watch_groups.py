"""관심 종목 그룹 · 편집 화면 · 그래프 보기 목업 — 종목 모아보기 `관심` 탭.

    python experiments/stock-lists/mock_watch_groups.py   → output/mock_stock-lists-groups.html (미국) · mock_stock-lists-groups-kr.html (한국)

기존 관심 탭(mock_stock_lists.py)을 그대로 그린 뒤 묶음 줄 · 편집을 바꿔 끼운다. 정한 것:
  - 업종 탭 · 스위치 없음: 종목을 담으면 그 업종 이름의 그룹이 저절로 생기고 그리로 들어간다. 이름은 바꿀 수 있다.
    이름을 바꾼 업종 그룹에도 같은 업종 종목이 계속 들어간다. 저절로 생긴 그룹은 비면 사라지고, 내가 만든 그룹은 남는다.
  - 종목 하나를 여러 그룹에 넣을 수 있다. 그룹에 안 넣은 종목은 `전체` 에만 보인다.
  - 그룹 알약 아래 스위치: `차트 | 가격`(차트가 기본) · 차트일 때 오른쪽 `네 칸 | 두 칸`(아이콘 — 네 칸 = 작은 봉차트 둘씩, 두 칸 = 종목 페이지 맨 위 봉차트의 그림만 한 줄에 하나 — 칸 머리 = 로고 · 이름 · 오늘 등락률 · 현재가 / 아래 작은 줄 `거래량 평소의 0.8배 · 1년 고점보다 −36.2%` · 전체 화면 버튼) · `일봉 | 주봉`. 편집 화면에 넣지 않고 이 화면에서 바로 바꾼다.
  - 차트 보기 = 모양 견주기: 작은 봉차트 두 칸씩, 한 쪽에 10개(두 칸씩 보기는 5개)까지 세로로 넘겨 보고, 넘으면 아래 `‹ 1 / 2 ›` 화살표.
    작은 차트 = 봉(몸통 3 · 칸 4px, 한 칸 약 40봉) + 이동평균 둘 + 뒤 격자 + 아래 날짜 줄(해가 바뀌는 자리만 연도), 가격 눈금 없음(머리 = 로고 · 이름 / 오늘 등락률 · 현재가 — 현재가는 자리가 모자란 종목만 통째로 빠짐, 숫자를 자르지 않는다). 밀다 손을 떼면 미끄러지다 멈춤.
    옆으로 밀면 지난 구간 · 날짜도 같이, 세로로 움직이면 화면이 넘어간다. 칸 오른쪽 위 버튼 = 종목 페이지 맨 위 봉차트(candle_chart.js)의 전체 화면 — 아이콘 · 꼴은 그 차트의 전체 화면 버튼과 같게(네 방향 화살표 · 32 × 30).
    목업 자료 = 종목 페이지 목업에 든 실제 일봉(없는 종목은 종가로 만든 근사).
  - 목록 끝 `종목 편집`(작은 실행 버튼) → 전체 화면 `관심 종목 편집`, 탭 둘 `종목 · 그룹`(증권사 관심 편집 화면 참고).
      종목: 그룹 알약 · `전체 선택` · `+ 종목 추가` · 줄 체크 → 아래 한 줄 `맨 위 · 맨 아래 · 위로 · 아래로`(아이콘) · `그룹 이동` · `삭제`
      그룹: `전체 선택` · `+ 그룹 추가` · 줄 체크 · 연필 = 이름 바꾸기 → 아래 한 줄 옮기기 아이콘 넷 · `삭제`(그룹만 지움, 종목은 남음)
  주소 끝 ?open=edit · pick · group · big, ?view=price · ?cols=1 · ?pg=1 · ?unit=w · ?pan=40 로 상태를 바로 연다(확인용).
저장 = 지금 관심 종목처럼 이 브라우저(localStorage)만 — 새 서버 · 새 쓰기 없음.
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mock_stock_lists as M  # noqa: E402
import candle_chart as CC  # noqa: E402  큰 봉차트(전체 화면) = 종목 페이지와 같은 스크립트

dk = M.dk
GROUPS = [{"id": "g1", "n": "지켜볼 종목"}]   # 내가 만든 그룹. 업종 그룹은 화면이 담긴 종목에서 만든다
# 나라마다: 파일 이름 · 이름을 바꾼 업종 그룹 예시 · 내가 만든 그룹에도 넣은 종목 예시
MARKETS = {
    "us": {"name": "mock_stock-lists-groups.html", "rename": {"기술": "빅테크"}, "of": {"TSLA": ["g1"], "IONQ": ["g1"], "PLTR": ["g1"]}},
    "kr": {"name": "mock_stock-lists-groups-kr.html", "rename": {"기술": "IT 대형주"}, "of": {"000660.KS": ["g1"], "012450.KS": ["g1"]}},
}
GROUP_MAX, NAME_MAX = 20, 12   # 업종 그룹(최대 11)까지 셈

CSS = """<style>
[data-sl-watch] [data-sl-edit]{padding:5px 11px !important;border:1px solid #111 !important;border-radius:8px !important;background:#fff !important;color:#111 !important;font-size:14px !important;line-height:20px !important;font-weight:700 !important;}   /* 편집 = 작은 실행 버튼(가이드라인 10절) */
.wg-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:0;}
.wg-cell{display:block;min-width:0;margin:0;padding:8px 6px 4px;overflow:hidden;touch-action:pan-y;-webkit-user-select:none;user-select:none;border:1px solid #E2E8F0;border-radius:8px;box-sizing:border-box;background:#fff;font:inherit;text-align:left;cursor:grab;-webkit-tap-highlight-color:transparent;}
.wg-ch{display:flex;align-items:flex-start;gap:6px;margin:0 0 4px;}
.wg-nm{flex:1 1 auto;min-width:0;display:block;}
.wg-nm b{display:block;font-size:15px;line-height:22px;font-weight:700;color:#111;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.wg-nm>span{display:block;font-size:14px;line-height:20px;}
.wg-nm .wg-l2{display:flex;align-items:baseline;gap:4px;font-size:13px;line-height:19px;white-space:nowrap;overflow:hidden;}
.wg-nm .wg-l2 i{flex:none;font-style:normal;color:#6B7280;}
.wg-nm .wg-l2 .wg-dot{margin:0 2px;}
.wg-fs{flex:none;display:inline-flex;align-items:center;justify-content:center;width:32px;height:30px;margin:2px 0 0;padding:0;border:1px solid #CAD1DC;border-radius:6px;background:#fff;cursor:pointer;touch-action:manipulation;-webkit-tap-highlight-color:transparent;}
.wg-fs:active{border-color:#111;}
.wg-cell svg{display:block;}
.wg-cell [data-th]{display:block;}
.wg-big{padding:10px 10px 8px !important;touch-action:auto !important;cursor:default !important;}
.wg-big .wg-ch{align-items:center;margin:0 0 6px;}
.wg-big .wg-nm{display:block;}
.wg-big .wg-l1{display:flex;align-items:baseline;gap:8px;}
.wg-big .wg-l1 b{flex:0 1 auto;min-width:0;font-size:16px;line-height:22px;}
.wg-big .wg-l1 .wg-pc{flex:none;font-size:15px;line-height:22px;}
.wg-big .wg-l1 .wg-x1{flex:none;font-size:14px;line-height:22px;color:#111;}
.wg-lg{flex:none;display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;margin-right:2px;}
.wg-lg>*{width:32px !important;height:32px !important;margin:0 !important;line-height:32px !important;font-size:12px !important;vertical-align:0 !important;}
.wg-big .wg-fs{margin:0;}
/* 두 칸씩 = 종목 페이지 봉차트에서 그림만 — 머리 줄(현재가 · 일 · 전체 화면) · 거래량 줄 · 시고저종 줄 · 이동평균 범례 · 축 방식 글자는 칸 안에서만 숨김(전체 화면에서는 다 나옴) */
.wg-big [data-wg-c]>div:not(:has(>canvas)){display:none !important;}
.wg-big [data-wg-c] canvas~:nth-child(2),.wg-big [data-wg-c] canvas~:nth-child(3),.wg-big [data-wg-c] canvas~:nth-child(5){display:none !important;}
.wg-big [data-wg-c]{min-height:0 !important;}
.wg-ch4{position:relative;display:block;}
.wg-ch4 .wg-fs{position:absolute;right:0;top:0;margin:0;}
.wg-ch4 .wg-l1{display:flex;align-items:center;gap:5px;padding-right:36px;}
.wg-ch4 .wg-l1 b{flex:1 1 auto;min-width:0;}
.wg-ch4 .wg-l2{display:flex;flex-wrap:wrap;align-items:baseline;column-gap:5px;height:19px;padding-right:32px;font-size:13px;line-height:19px;white-space:nowrap;overflow:hidden;}
.wg-ch4 .wg-l2 .wg-x1{font-size:13px;color:#111;}
@media (max-width:379px){.wg-ch4 .wg-l2,.wg-ch4 .wg-l2 .wg-x1{font-size:12px;}.wg-ch4 .wg-l2{column-gap:4px;}}   /* 좁은 폰(360 · 375) = 둘째 줄 12 — 여섯 자리 원 가격이 들어가게 */
.wg-lg4{width:20px !important;height:20px !important;margin:0 !important;}
.wg-lg4>*{width:20px !important;height:20px !important;line-height:20px !important;font-size:9px !important;}
.wg-sw{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:0 0 10px;}
.wg-sw .mkt-tabs{margin:0;}
.wg-swr{display:flex;align-items:center;gap:8px;}
.wg-sw .seg svg{display:block;}
.wg-sw [data-cols]{padding:6px 9px;}
.wg-pg{display:flex;align-items:center;justify-content:center;gap:14px;height:44px;margin:8px 0 0;}
.wg-pg span{min-width:56px;font-size:15px;line-height:22px;color:#111;text-align:center;}
.wg-pg small{position:absolute;left:22px;font-size:13px;line-height:19px;color:#6B7280;}
.wg-hold{position:absolute;left:-9999px;top:0;width:360px;height:0;overflow:hidden;}
/* 편집 화면 — 전체 화면, 탭 셋 */
.wg-ed{position:fixed;left:0;right:0;top:0;bottom:0;z-index:900;display:flex;flex-direction:column;background:#fff;font-size:16px;line-height:24px;color:#111;}
.wg-eh{flex:none;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:14px 16px 4px;}
.wg-eh b{font-size:20px;line-height:28px;font-weight:700;}
.wg-ok{padding:6px 16px;border:1px solid #111;border-radius:8px;background:#fff;font:inherit;font-size:15px;line-height:22px;font-weight:700;color:#111;cursor:pointer;}
.wg-et{flex:none;display:flex;gap:7px;padding:0 3px;box-shadow:inset 0 -2px 0 #eee;}
.wg-et button{position:relative;padding:8px 13px;border:0;border-bottom:4px solid transparent;background:none;font:inherit;font-size:18px;line-height:24px;font-weight:700;color:#6B7280;cursor:pointer;white-space:nowrap;}
.wg-et button[aria-selected="true"]{color:var(--accent,#E53E3E);}
.wg-et button[aria-selected="true"]::after{content:"";position:absolute;left:5%;right:5%;bottom:-4px;height:4px;background:var(--accent,#E53E3E);}
.wg-eb{flex:1 1 auto;overflow:auto;padding:14px 16px 24px;-webkit-overflow-scrolling:touch;}
.wg-eb .seg-row{padding:0;margin:0 0 6px;}
.wg-top{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:0;padding:0 0 4px;border-bottom:1px solid #111;}
.wg-all,.wg-plus{display:inline-flex;align-items:center;margin:0;padding:10px 0;border:0;background:none;font:inherit;font-size:15px;line-height:22px;color:#111;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.wg-plus{gap:8px;font-size:16px;line-height:24px;font-weight:700;}   /* 목록 끝 `종목 추가`(mock_stock_lists.watch_member) 와 같은 꼴 */
.wg-ck{flex:none;display:inline-flex;align-items:center;justify-content:center;width:24px;height:24px;margin:0 12px 0 0;border:1px solid #CBD5E1;border-radius:6px;box-sizing:border-box;background:#fff;}
.wg-ck svg{display:none;}
[data-sel] .wg-ck,[aria-checked="true"]>.wg-ck{border-color:#111;}   /* 고름 = 테두리 1px 진하게 + 굵은 체크, 검은 바탕 X(가이드라인 10절) */
[data-sel] .wg-ck svg,[aria-checked="true"]>.wg-ck svg{display:block;}
.wg-er{display:flex;align-items:center;min-height:36px;padding:12px 0;border-bottom:1px solid #E2E8F0;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.wg-er .wg-gn{flex:1 1 auto;min-width:0;font-size:16px;line-height:24px;font-weight:700;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.wg-er .wg-gn i{font-style:normal;font-weight:400;font-size:14px;color:#6B7280;margin-left:6px;}
.wg-er input{flex:1 1 auto;min-width:0;height:40px;box-sizing:border-box;border:1px solid #111;border-radius:8px;padding:0 12px;font:inherit;font-size:16px;color:#111;background:#fff;outline:none;}
.wg-pen{flex:none;display:inline-flex;align-items:center;justify-content:center;width:40px;height:40px;margin:-2px -8px -2px 4px;border:0;background:none;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.wg-ren{flex:none;margin:0 0 0 8px;padding:5px 11px;border:1px solid #111;border-radius:8px;background:#fff;font:inherit;font-size:14px;line-height:20px;font-weight:700;color:#111;cursor:pointer;white-space:nowrap;}
.wg-none{margin:24px 0 0;font-size:15px;line-height:22px;color:#6B7280;text-align:center;}
.wg-bar{flex:none;display:flex;align-items:center;gap:6px;padding:10px 16px calc(10px + env(safe-area-inset-bottom));border-top:1px solid #E2E8F0;background:#F8FAFC;}
.wg-ib,.wg-tb{flex:none;display:inline-flex;align-items:center;justify-content:center;height:44px;border:1px solid #CBD5E1;border-radius:8px;box-sizing:border-box;background:#fff;font:inherit;font-size:15px;line-height:22px;color:#333;cursor:pointer;white-space:nowrap;-webkit-tap-highlight-color:transparent;}
.wg-ib{width:44px;padding:0;}
.wg-tb{padding:0 13px;}
.wg-sp{flex:1 1 auto;}
.wg-ib[disabled],.wg-tb[disabled]{opacity:.4;cursor:default;}
/* 그룹 선택 창 */
.wg-opt{display:flex;align-items:center;gap:10px;width:100%;margin:0;padding:13px 0;border:0;border-top:1px solid #E2E8F0;background:none;font:inherit;font-size:16px;line-height:24px;color:#111;text-align:left;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.wg-opt:first-child{border-top:0;padding-top:0;}
.wg-opt b{flex:1 1 auto;min-width:0;font-weight:400;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.wg-opt[aria-checked="true"] b{font-weight:700;}
.wg-opt .wg-box{flex:none;width:24px;height:24px;border:1px solid #CBD5E1;border-radius:5px;box-sizing:border-box;display:flex;align-items:center;justify-content:center;}
.wg-opt[aria-checked="true"] .wg-box{border-color:#111;}
.wg-opt i{flex:none;font-style:normal;font-size:14px;line-height:20px;color:#6B7280;}
.wg-done{width:100%;margin:16px 0 0;}
.wg-new{display:flex;gap:8px;margin:0;}
.wg-new input{flex:1 1 auto;min-width:0;height:44px;box-sizing:border-box;border:1px solid #CBD5E1;border-radius:8px;padding:0 12px;font:inherit;font-size:16px;color:#111;background:#fff;outline:none;}
.wg-new input:focus{border-color:#111;}
.wg-new button{flex:none;height:44px;padding:0 16px;border:1px solid #111;border-radius:8px;background:#fff;color:#111;font:inherit;font-size:15px;line-height:22px;font-weight:700;cursor:pointer;}
</style>"""

# 묶음 줄 · 거르기 · 그래프 — mock_stock_lists.WATCH_JS 의 `var cur=''` ~ `function edit(on)` 앞까지를 이 코드로 바꾼다
HEAD_JS = r"""
var G=X0.groups.slice(),GM={},cur='',VIEW=/[?&]view=price/.test(location.search)?'price':'chart',UNIT=/[?&]unit=w/.test(location.search)?'W':'D',COLS=/[?&]cols=1/.test(location.search)?1:2,ED=null;
var UNITS=[['D','일봉'],['W','주봉']];
function unitName(){return UNIT==='W'?'주봉':'일봉';}
Object.keys(X0.of).forEach(function(k){GM[k]=X0.of[k].slice();});
function gname(id){for(var i=0;i<G.length;i++)if(G[i].id===id)return G[i].n;return '';}
function symOf(x){return x.getAttribute('data-sym');}
function gidx(id){for(var i=0;i<G.length;i++)if(G[i].id===id)return i;return 99;}
function gs(sym){return (GM[sym]||[]).filter(gname).sort(function(a,b){return gidx(a)-gidx(b);});}
function inG(sym,id){return gs(sym).indexOf(id)>=0;}
function gcount(id){return rowsEl().filter(function(x){return inG(symOf(x),id);}).length;}
/* 업종 그룹 = 업종을 기억(sec). 이름을 바꿔도 같은 업종 종목은 이리로. 없으면 업종 이름으로 새로 만든다 */
function secGroup(sec){for(var i=0;i<G.length;i++)if(G[i].sec===sec)return G[i];
 var n=X0.rename[sec]||sec,k=1;while(G.some(function(g){return g.n===n;}))n=(X0.rename[sec]||sec)+' '+(++k);
 var g={id:'s'+G.length+Date.now(),n:n,sec:sec},u=0;while(u<G.length&&G[u].sec)u++;G.splice(u,0,g);return g;}
function autoAdd(s){var r=BY[s];if(!r)return;var a=gs(s),g=secGroup(r.sec);if(a.indexOf(g.id)<0)a.push(g.id);
 if(cur.indexOf('g:')===0&&a.indexOf(cur.slice(2))<0)a.push(cur.slice(2));GM[s]=a;}
rowsEl().forEach(function(x){var s=symOf(x),r=BY[s];if(r){var a=gs(s),g=secGroup(r.sec);if(a.indexOf(g.id)<0)a.unshift(g.id);GM[s]=a;}});
function prune(){G=G.filter(function(g){return !g.sec||gcount(g.id)>0;});}
function pill(k,t,at){return '<button class="seg" type="button" '+(at||'data-comp')+'="'+esc(k)+'" aria-selected="'+((at?EG:cur)===k)+'">'+esc(t)+'</button>';}
function comp(){var box=W.querySelector('[data-sl-comp]'),n=rowsEl().length;prune();
 if(cur&&!gname(cur.slice(2)))cur='';
 if(!n){box.innerHTML='';return;}
 var ICO4='<svg viewBox="0 0 16 16" width="16" height="16" role="img" aria-label="네 칸씩 보기"><path d="M2.5 2.5h4.5v4.5h-4.5zM9 2.5h4.5v4.5H9zM2.5 9h4.5v4.5h-4.5zM9 9h4.5v4.5H9z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>',
    ICO2='<svg viewBox="0 0 16 16" width="16" height="16" role="img" aria-label="두 칸씩 보기"><path d="M2.5 2.5h11v4.5h-11zM2.5 9h11v4.5h-11z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>';
function sw2(at,xs,on,lab){return '<div class="mkt-tabs seg-row" role="tablist" aria-label="'+lab+'">'+xs.map(function(x){return '<button class="seg" type="button" '+at+'="'+x[0]+'" aria-selected="'+(on===x[0])+'">'+x[1]+'</button>';}).join('')+'</div>';}
 box.innerHTML='<div class="seg-row sl-joined cp-pills">'+[pill('','전체')].concat(G.map(function(g){return pill('g:'+g.id,g.n);})).join('')+'</div>'+
  '<div class="wg-sw">'+sw2('data-view',[['chart','차트'],['price','가격']],VIEW,'종목 표시')+(VIEW==='chart'?'<span class="wg-swr">'+sw2('data-cols',[[2,ICO4],[1,ICO2]],COLS,'한 화면에 보이는 수')+sw2('data-unit',UNITS,UNIT,'차트 봉')+'</span>':'')+'</div>';}
/* 차트 보기 — 한 화면에 작은 봉차트 넷, 세로로 넘기지 않고 아래 화살표로 다음 넷. 누르면 큰 봉차트(전체 화면) */
var PG=+((/[?&]pg=(\d+)/.exec(location.search)||[])[1]||0);
function barsOf(sym){var h=document.querySelector('[data-wg-c="'+sym+'"]');if(!h)return [];
 if(!h.__b){try{h.__b=JSON.parse(h.getAttribute('data-candle')).bars;}catch(e){h.__b=[];}}return h.__b;}
function weekly(b){var out=[],k0='';b.forEach(function(x){var t=new Date(x[0]+'T00:00:00Z');t.setUTCDate(t.getUTCDate()-(t.getUTCDay()+6)%7);var k=t.toISOString().slice(0,10);
  if(k!==k0){k0=k;out.push(x.slice());}else{var c=out[out.length-1];c[2]=Math.max(c[2],x[2]);c[3]=Math.min(c[3],x[3]);c[4]=x[4];}});return out;}
var PAN={},PAN0=+((/[?&]pan=(\d+)/.exec(location.search)||[])[1]||0);   /* 종목마다 옆으로 민 봉 수(0 = 최신) */
function srcOf(sym){var h=document.querySelector('[data-wg-c="'+sym+'"]');if(!h)return [];var k='__'+UNIT;if(!h[k])h[k]=UNIT==='W'?weekly(barsOf(sym)):barsOf(sym);return h[k];}
function thumb(sym,w,H,plain){var src=srcOf(sym);if(src.length<5)return '';
 /* 봉 = 몸통 3 + 사이 1(칸 4px, 한 칸에 약 40봉 — 증권사 멀티 차트 정도). 아래 16 = 날짜 줄(plain = 설정 미리보기, 날짜 없음 · 칸 2) */
 var SLOT=plain?2:4,BW=plain?1:3,AX=plain?0:16,h=H-AX,n=Math.min(Math.floor(w/SLOT),src.length),mx=src.length-n,pan=Math.max(0,Math.min(PAN[sym]==null?PAN0:PAN[sym],mx));PAN[sym]=pan;
 var off=src.length-n-pan,v=src.slice(off,off+n),ma=UNIT==='W'?[13,26]:[20,60],MC=['#E5534B','#F08C2E'];
 var lo=Infinity,hi=-Infinity;v.forEach(function(b){if(b[3]<lo)lo=b[3];if(b[2]>hi)hi=b[2];});var rg=hi-lo||1;
 function Y(p){return Math.round((5+(h-10)*(1-(p-lo)/rg))*10)/10;}
 function X(i){return i*SLOT+(SLOT-1)/2+.5-(BW%2?0:.5);}
 /* 뒤 격자 = 가로 셋 + 세로(봉 13개마다, 자료 자리에 붙어 밀면 같이 움직임) · 세로선 아래 날짜 */
 var o='',g='',tx='',STEP=plain?999:13;for(var q=1;q<=3;q++){var gy=Math.round(h*q/4)+.5;g+='M0 '+gy+'H'+w;}
 v.forEach(function(b,i){if((off+i)%STEP)return;var x=Math.round(X(i))+.5;g+='M'+x+' 0V'+h;
  var pv=src[off+i-STEP],ny=pv&&pv[0].slice(0,4)!==b[0].slice(0,4),lab=(ny?b[0].slice(2,4)+'/':'')+b[0].slice(5,7)+'/'+b[0].slice(8,10),ed=ny?26:16;   /* 해가 바뀐 자리만 연도(26/02/17) */
  if(x>ed&&x<w-ed)tx+='<text x="'+x+'" y="'+(h+13)+'" text-anchor="middle" font-size="12" fill="#6B7280"'+(ny?' font-weight="700"':'')+'>'+lab+'</text>';});
 if(AX)g+='M0 '+(h+.5)+'H'+w;
 o+='<path d="'+g+'" stroke="#ECF0F5" stroke-width="1" fill="none"/>'+tx;
 ma.forEach(function(pn,mi){var d='';for(var i=0;i<n;i++){var j=off+i;if(j<pn-1)continue;var sum=0;for(var k=j-pn+1;k<=j;k++)sum+=src[k][4];
   var y=Y(sum/pn);if(y<0||y>h)continue;d+=(d?'L':'M')+X(i)+' '+y;}
  if(d)o+='<path d="'+d+'" fill="none" stroke="'+MC[mi]+'" stroke-width="1" opacity=".8"/>';});
 var wu='',wd='',wf='',bu='',bd='';v.forEach(function(b,i){var x=Math.round(X(i))+.5,t='M'+x+' '+Y(b[2])+'V'+Y(b[3]);
  var y1=Y(Math.max(b[1],b[4])),y2=Y(Math.min(b[1],b[4]));if(y2-y1<1)y2=y1+1;var r='M'+(x-BW/2)+' '+y1+'h'+BW+'V'+y2+'h-'+BW+'z';
  if(b[4]>b[1]){wu+=t;bu+=r;}else if(b[4]<b[1]){wd+=t;bd+=r;}else wf+=t+'M'+(x-BW/2)+' '+(y1+.5)+'h'+BW;});
 o+='<path d="'+wu+'" stroke="'+C.up+'" stroke-width="1"/><path d="'+wd+'" stroke="'+C.down+'" stroke-width="1"/><path d="'+wf+'" stroke="#9CA3AF" stroke-width="1"/>'+
  '<path d="'+bu+'" fill="'+C.up+'"/><path d="'+bd+'" fill="'+C.down+'"/>';
 return '<svg viewBox="0 0 '+w+' '+H+'" width="'+w+'" height="'+H+'" aria-hidden="true">'+o+'</svg>';}
function home(){var hd=document.querySelector('.wg-hold');if(hd)[].forEach.call(W.querySelectorAll('[data-wg-c]'),function(r){hd.appendChild(r);});}   /* 다시 그리기 전에 봉차트 칸을 제자리로 */
function grid(){var box=W.querySelector('[data-wg-grid]');home();
 if(!box){box=document.createElement('div');box.setAttribute('data-wg-grid','');box.style.position='relative';L.parentNode.parentNode.insertBefore(box,L.parentNode);}
 if(VIEW!=='chart'||!rowsEl().length){box.hidden=true;return;}
 box.hidden=false;L.parentNode.hidden=true;
 var PER=COLS===1?5:10,v=rowsEl().filter(shown),pages=Math.max(1,Math.ceil(v.length/PER));if(PG>=pages)PG=pages-1;   /* 한 쪽 = 네 칸씩 10개 · 두 칸씩 5개 */
 var bw=box.clientWidth||358,cw=((COLS===1?bw:Math.floor((bw-8)/2))-14)&~1;
 var ch=230,sh=ch-66;
 var arrow=function(k,d,off){return '<button type="button" class="wg-ib" data-pg="'+k+'" aria-label="'+(k<0?'이전 종목':'다음 종목')+'"'+(off?' disabled':'')+'><svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true"><path d="'+d+'" fill="none" stroke="#333" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></button>';};
 box.innerHTML='<div class="wg-grid"'+(COLS===1?' style="grid-template-columns:1fr;"':'')+'>'+v.slice(PG*PER,PG*PER+PER).map(function(x){var s=symOf(x),r=BY[s]||{};
   if(COLS===1){var lg=x.querySelector(':scope > span:not([data-sl-price]) > span'),vr=X0.vr[s],oh=X0.oh[s];
    return '<div class="wg-cell wg-big"><span class="wg-ch"><span class="wg-lg">'+(lg?lg.innerHTML:'')+'</span><span class="wg-nm"><span class="wg-l1"><b>'+esc(r.n||s)+'</b><span class="wg-pc">'+pct(r.r)+'</span><span class="wg-x1">'+esc(r.p||'')+'</span></span>'+
    '<span class="wg-l2">'+[vr?'<i>거래량 평소의 '+vr.toFixed(1)+'배</i>':'',oh!=null?'<i>1년 고점보다 '+(oh>=0?'+':'−')+Math.abs(oh).toFixed(1)+'%</i>':''].filter(Boolean).join('<i class="wg-dot">·</i>')+'</span></span>'+
    '<button type="button" class="wg-fs" data-full="'+esc(s)+'" aria-label="'+esc(r.n||s)+' 전체 화면">'+FSI+'</button></span><div data-slot="'+esc(s)+'"></div></div>';}
   var lg4=x.querySelector(':scope > span:not([data-sl-price]) > span');
   return '<div class="wg-cell" data-cell="'+esc(s)+'" data-w="'+cw+'" data-h="'+sh+'" style="height:'+ch+'px;"><span class="wg-ch wg-ch4"><span class="wg-nm"><span class="wg-l1"><span class="wg-lg wg-lg4">'+(lg4?lg4.innerHTML:'')+'</span><b>'+esc(r.n||s)+'</b></span>'+
    '<span class="wg-l2">'+pct(r.r)+'<span class="wg-x1">'+esc(r.p||'')+'</span></span></span>'+
    '<button type="button" class="wg-fs" data-full="'+esc(s)+'" aria-label="'+esc(r.n||s)+' 전체 화면">'+FSI+'</button></span><span data-th>'+(thumb(s,cw,sh)||'')+'</span></div>';}).join('')+'</div>'+
  (pages>1?'<div class="wg-pg">'+arrow(-1,'M10 3 5 8l5 5',PG<=0)+'<span>'+(PG+1)+' / '+pages+'</span>'+arrow(1,'M6 3l5 5-5 5',PG>=pages-1)+'</div>':'');
 /* 두 칸씩 = 종목 페이지 맨 위 봉차트를 칸 안에 그대로(머리 줄 · 이동평균 · 거래량 · 전체 화면 버튼까지) */
 if(COLS===1)[].forEach.call(box.querySelectorAll('[data-slot]'),function(sl){var r=document.querySelector('[data-wg-c="'+sl.getAttribute('data-slot')+'"]');
  if(r){sl.appendChild(r);if(r.__c){if(r.__c.unit!==UNIT){r.__c.unit=UNIT;r.__c.build();}r.__c.topBar();r.__c.draw();}}});}
/* 작은 차트 = 옆으로 밀면 지난 구간(오른쪽으로 밀기 = 과거) · 날짜 줄도 같이 움직임. 큰 차트는 칸 오른쪽 위 버튼. 세로로 움직이면 화면이 넘어간다(touch-action:pan-y) */
var DRAG=null,FSI='<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#111" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 2h4v4M14 2l-4 4M6 2H2v4M2 2l4 4M10 14h4v-4M14 14l-4-4M6 14H2v-4M2 14l4-4"/></svg>';
W.addEventListener('click',function(e){var b=e.target.closest('[data-pg]');if(b&&!b.disabled){PG+=+b.getAttribute('data-pg');grid();W.querySelector('[data-wg-grid]').scrollIntoView({block:'start'});window.scrollBy(0,-120);return;}
 b=e.target.closest('[data-full]');if(b){var h=document.querySelector('[data-wg-c="'+b.getAttribute('data-full')+'"]');if(h&&h.__c)h.__c.toggleFull();}});   /* 큰 차트 = 이 버튼으로만(차트를 눌러서는 안 열림) */
var GLIDE=0;
function panTo(c,s,v){PAN[s]=v;c.querySelector('[data-th]').innerHTML=thumb(s,+c.getAttribute('data-w'),+c.getAttribute('data-h'));return PAN[s];}   /* thumb 가 끝에서 멈춘 값으로 고쳐 준다 */
W.addEventListener('pointerdown',function(e){var c=e.target.closest('[data-cell]');if(!c||COLS===1||e.target.closest('[data-full]'))return;var s=c.getAttribute('data-cell');
 cancelAnimationFrame(GLIDE);DRAG={c:c,s:s,x:e.clientX,p:PAN[s]||0,mv:false,lx:e.clientX,lt:e.timeStamp,vx:0};try{c.setPointerCapture(e.pointerId);}catch(_){}});
W.addEventListener('pointermove',function(e){if(!DRAG)return;var dx=e.clientX-DRAG.x;if(!DRAG.mv&&Math.abs(dx)<6)return;DRAG.mv=true;
 var dt=e.timeStamp-DRAG.lt;if(dt>0){DRAG.vx=.6*DRAG.vx+.4*(e.clientX-DRAG.lx)/dt;DRAG.lx=e.clientX;DRAG.lt=e.timeStamp;}   /* 속도(px/ms) — 조금 고르게 */
 panTo(DRAG.c,DRAG.s,DRAG.p+Math.round(dx/4));});
/* 손을 떼면 그 속도로 미끄러지다 멈춘다(종목 페이지 봉차트를 밀 때와 같은 느낌) */
function dragEnd(e){var d=DRAG;DRAG=null;if(!d||!d.mv||e.type==='pointercancel'||e.timeStamp-d.lt>80)return;
 var vx=d.vx,pos=(PAN[d.s]||0)*4,t0=0;if(Math.abs(vx)<.15)return;
 (function step(t){if(!t0){t0=t;GLIDE=requestAnimationFrame(step);return;}var dt=Math.min(40,t-t0);t0=t;pos+=vx*dt;vx*=Math.pow(.996,dt);
  var want=Math.round(pos/4),got=panTo(d.c,d.s,want);if(got!==want||Math.abs(vx)<.02)return;GLIDE=requestAnimationFrame(step);})(0);}
W.addEventListener('pointerup',dragEnd);W.addEventListener('pointercancel',dragEnd);
window.addEventListener('load',grid);window.addEventListener('resize',grid);
function shown(x){return !cur||inG(symOf(x),cur.slice(2));}
function seps(){comp();var vis=rowsEl().filter(function(x){var on=shown(x);x.style.display=on?'flex':'none';return on;});
 vis.forEach(function(x,i){x.style.borderTop=i?'1px solid #E2E8F0':'0';x.style.paddingTop=(i?C.pad:C.top)+'px';});var n=rowsEl().length;
 L.parentNode.hidden=!n;W.querySelector('[data-sl-has]').hidden=!n;W.querySelector('[data-sl-empty]').hidden=!!n;grid();if(ED)drawEd();}
W.addEventListener('click',function(e){var b=e.target.closest('[data-comp]');if(b){cur=b.getAttribute('data-comp');PG=0;seps();return;}
 if((b=e.target.closest('[data-view]'))){VIEW=b.getAttribute('data-view');seps();return;}
 if((b=e.target.closest('[data-cols]'))){COLS=+b.getAttribute('data-cols');PG=0;seps();return;}
 if((b=e.target.closest('[data-unit]'))){UNIT=b.getAttribute('data-unit');PAN={};seps();}});
seps();
"""

# 편집 화면 · 그룹 선택 창 — WATCH_JS 맨 끝(닫는 괄호 앞)에 붙인다
TAIL_JS = r"""
function mkGroup(name){name=String(name||'').trim();if(!name){return null;}
 if(G.some(function(g){return g.n===name;})){toast('같은 이름의 그룹이 있습니다');return null;}
 if(G.length>=X0.gmax){toast('그룹은 '+X0.gmax+'개까지 만들 수 있습니다');return null;}
 var g={id:'g'+Date.now(),n:name.slice(0,X0.nmax)};G.push(g);return g;}
function newBox(ph){return '<div class="wg-new"><input type="text" maxlength="'+X0.nmax+'" placeholder="'+ph+'" autocomplete="off" enterkeyhint="done"><button type="button" data-mk>추가</button></div>';}
/* 고른 종목 → 그룹에 넣기 = 그룹 선택(여러 개 체크, 누를 때마다 고른 종목 모두에 반영) */
function move(syms){if(!syms.length)return;var r=BY[syms[0]],o=pop('그룹 선택','','sl-short'),bd=o.querySelector('.sl-pop-body');
 var who=esc(r?r.n:syms[0])+(syms.length>1?' 외 '+(syms.length-1)+'종목':'');
 function allIn(id){return syms.every(function(s){return inG(s,id);});}
 function draw(){bd.innerHTML='<p style="margin:0 0 12px;font-size:15px;line-height:22px;color:#6B7280;">'+who+'</p><div role="group">'+
   G.map(function(g){var on=allIn(g.id);return '<button type="button" class="wg-opt" role="checkbox" data-g="'+g.id+'" aria-checked="'+on+'"><span class="wg-box">'+(on?CKB:'')+'</span><b>'+esc(g.n)+'</b><i>'+gcount(g.id)+'</i></button>';}).join('')+
   '</div><div style="margin:14px 0 0;">'+newBox('새 그룹 이름')+'</div><button type="button" class="sl-bar-btn sl-bar-main wg-done" data-ok>완료</button>';}
 function put(id,on){syms.forEach(function(s){var a=gs(s).filter(function(x){return x!==id;});if(on)a.push(id);if(a.length)GM[s]=a;else delete GM[s];});}
 draw();
 bd.addEventListener('click',function(e){var b=e.target.closest('[data-g]');
  if(b){var k=b.getAttribute('data-g');put(k,!allIn(k));draw();return;}
  if(e.target.closest('[data-mk]')){var g=mkGroup(bd.querySelector('.wg-new input').value);if(g){put(g.id,true);draw();}return;}
  if(e.target.closest('[data-ok]')){o.close();seps();}});
 bd.addEventListener('keydown',function(e){if(e.key==='Enter'&&e.target.matches('.wg-new input'))bd.querySelector('[data-mk]').click();});}

var CKB='<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M3 8.5l3.2 3.2L13 5" fill="none" stroke="#111" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
/* ── 편집 화면: 탭 셋(종목 · 그룹 · 화면 설정). 고친 것은 바로 반영, `완료` = 닫기 ── */
var TAB='s',EG='',PICK={},GPICK={},REN='';
var CK='<span class="wg-ck"><svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M3 8.5l3.2 3.2L13 5" fill="none" stroke="#111" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg></span>';
function ic(d){return '<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true"><path d="'+d+'" fill="none" stroke="#333" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';}
var MV=[['top','맨 위로','M3 2.5h10M4 10l4-4 4 4'],['end','맨 아래로','M3 13.5h10M4 6l4 4 4-4'],['up','위로','M4 10l4-4 4 4'],['down','아래로','M4 6l4 4 4-4']];
function mvBtns(off){return MV.map(function(m){return '<button type="button" class="wg-ib" data-mv="'+m[0]+'" aria-label="'+m[1]+'"'+(off?' disabled':'')+'>'+ic(m[2])+'</button>';}).join('');}
function edRows(){return rowsEl().filter(function(x){return !EG||inG(symOf(x),EG.slice(2));});}
function picked(){return edRows().filter(function(x){return PICK[symOf(x)];});}
function gpicked(){return G.filter(function(g){return GPICK[g.id];});}
function openEd(){if(ED)return;ED=document.createElement('div');ED.className='wg-ed';ED.setAttribute('role','dialog');ED.setAttribute('aria-label','관심 종목 편집');
 TAB='s';EG=cur;PICK={};GPICK={};REN='';body.appendChild(ED);body.style.overflow='hidden';drawEd();}
function closeEd(){var e=ED;ED=null;e.remove();body.style.overflow='';cur=EG&&gname(EG.slice(2))?EG:'';seps();}
function tabBtn(k,t){return '<button type="button" role="tab" data-ed-tab="'+k+'" aria-selected="'+(TAB===k)+'">'+t+'</button>';}
function drawEd(){if(!ED)return;var sc=ED.querySelector('.wg-eb'),top=sc?sc.scrollTop:0,h='',bar='';
 if(EG&&!gname(EG.slice(2)))EG='';
 if(TAB==='s'){var rs=edRows(),n=picked().length;
  h='<div class="seg-row sl-joined cp-pills">'+[pill('','전체','data-ed-g')].concat(G.map(function(g){return pill('g:'+g.id,g.n,'data-ed-g');})).join('')+'</div>'+
   '<div class="wg-top"><button type="button" class="wg-all" role="checkbox" data-ed-all aria-checked="'+(!!n&&n===rs.length)+'">'+CK+'<span>전체 선택 ('+n+')</span></button>'+
   '<button type="button" class="wg-plus" data-ed-add>'+X0.plus+'종목 추가</button></div>'+
   (rs.length?rs.map(function(x){var s=symOf(x),left=x.querySelector(':scope > span:not([data-sl-price]):not([data-sl-grip]):not([data-sl-spark])');
     return '<div class="wg-er" data-s="'+esc(s)+'"'+(PICK[s]?' data-sel':'')+'>'+CK+(left?left.outerHTML:esc(s))+'</div>';}).join(''):'<p class="wg-none">이 그룹에 담긴 종목이 없습니다.</p>');
  bar=mvBtns(!n)+'<span class="wg-sp"></span><button type="button" class="wg-tb" data-ed-group'+(n?'':' disabled')+'>그룹 이동</button><button type="button" class="wg-tb" data-ed-del'+(n?'':' disabled')+'>삭제</button>';
 }else{var m=gpicked().length;
  h='<div class="wg-top"><button type="button" class="wg-all" role="checkbox" data-ed-all aria-checked="'+(!!m&&m===G.length)+'">'+CK+'<span>전체 선택 ('+m+')</span></button>'+
   '<button type="button" class="wg-plus" data-ed-newg>'+X0.plus+'그룹 추가</button></div>'+
   (G.length?G.map(function(g){return '<div class="wg-er" data-g="'+g.id+'"'+(GPICK[g.id]?' data-sel':'')+'>'+CK+
     (REN===g.id?'<input type="text" maxlength="'+X0.nmax+'" value="'+esc(g.n)+'" autocomplete="off" enterkeyhint="done"><button type="button" class="wg-ren" data-ren-ok>확인</button>'
      :'<span class="wg-gn">'+esc(g.n)+'<i>'+gcount(g.id)+'</i></span><button type="button" class="wg-pen" data-ren aria-label="'+esc(g.n)+' 이름 바꾸기">'+ic('M10.5 3 13 5.5 5.5 13H3v-2.5zM9 4.5 11.5 7')+'</button>')+'</div>';}).join(''):'<p class="wg-none">그룹이 없습니다.</p>');
  bar=mvBtns(!m)+'<span class="wg-sp"></span><button type="button" class="wg-tb" data-ed-gdel'+(m?'':' disabled')+'>삭제</button>';
 }
 ED.innerHTML='<div class="wg-eh"><b>관심 종목 편집</b><button type="button" class="wg-ok" data-ed-close>완료</button></div>'+
  '<div class="wg-et" role="tablist">'+tabBtn('s','종목')+tabBtn('g','그룹')+'</div><div class="wg-eb">'+h+'</div>'+(bar?'<div class="wg-bar">'+bar+'</div>':'');
 ED.querySelector('.wg-eb').scrollTop=top;
 var inp=ED.querySelector('.wg-er input');if(inp){inp.focus();inp.select();}}
function reorder(list,isSel,k){var s=list.filter(isSel),o=list.filter(function(x){return !isSel(x);}),v=list.slice(),i;
 if(k==='top')return s.concat(o);if(k==='end')return o.concat(s);
 if(k==='up'){for(i=1;i<v.length;i++)if(isSel(v[i])&&!isSel(v[i-1])){var t=v[i-1];v[i-1]=v[i];v[i]=t;}}
 else{for(i=v.length-2;i>=0;i--)if(isSel(v[i])&&!isSel(v[i+1])){var u=v[i+1];v[i+1]=v[i];v[i]=u;}}
 return v;}
function mvStocks(k){var v=edRows(),nv=reorder(v,function(x){return !!PICK[symOf(x)];},k),all=rowsEl(),slots=[];
 all.forEach(function(x,i){if(v.indexOf(x)>=0)slots.push(i);});slots.forEach(function(p,i){all[p]=nv[i];});all.forEach(function(x){L.appendChild(x);});seps();
 var f=ED.querySelector('.wg-er[data-sel]');if(f&&(k==='top'||k==='end'))ED.querySelector('.wg-eb').scrollTop=k==='top'?0:99999;}
function renSave(){var g=G.filter(function(x){return x.id===REN;})[0],inp=ED.querySelector('.wg-er input');if(!g||!inp){REN='';return;}
 var v=inp.value.trim();if(v&&v!==g.n){if(G.some(function(x){return x.n===v;})){toast('같은 이름의 그룹이 있습니다');return;}g.n=v;}REN='';seps();}
function ask(title,text,ok,fn){var c=pop(title,'<p style="margin:0 0 18px;font-size:16px;line-height:26px;color:#333;word-break:keep-all;">'+text+'</p>'+
  '<div style="display:flex;gap:10px;"><button type="button" class="sl-bar-btn" data-c>취소</button><button type="button" class="sl-bar-btn sl-bar-main" data-ok>'+ok+'</button></div>','sl-short');
 c.querySelector('[data-c]').onclick=c.close;c.querySelector('[data-ok]').onclick=function(){c.close();fn();};}
document.addEventListener('click',function(e){if(!ED||!ED.contains(e.target))return;var t=e.target,b;
 if(t.closest('[data-ed-close]')){closeEd();return;}
 if((b=t.closest('[data-ed-tab]'))){TAB=b.getAttribute('data-ed-tab');REN='';drawEd();ED.querySelector('.wg-eb').scrollTop=0;return;}
 if((b=t.closest('[data-ed-g]'))){EG=b.getAttribute('data-ed-g');PICK={};drawEd();return;}
 if(t.closest('[data-ed-all]')){if(TAB==='s'){var rs=edRows(),all=picked().length===rs.length;rs.forEach(function(x){PICK[symOf(x)]=!all;});}
  else{var ga=gpicked().length===G.length;G.forEach(function(g){GPICK[g.id]=!ga;});}drawEd();return;}
 if(t.closest('[data-ed-add]')){W.querySelector('[data-sl-add]').click();return;}
 if(t.closest('[data-ed-newg]')){var o=pop('그룹 추가',newBox('새 그룹 이름'),'sl-short'),ni=o.querySelector('input');setTimeout(function(){ni.focus();},30);
  function mk(){if(mkGroup(ni.value)){o.close();seps();}}o.querySelector('[data-mk]').onclick=mk;ni.addEventListener('keydown',function(ev){if(ev.key==='Enter')mk();});return;}
 if((b=t.closest('[data-mv]'))&&!b.disabled){var k=b.getAttribute('data-mv');if(TAB==='s')mvStocks(k);else{G=reorder(G,function(g){return !!GPICK[g.id];},k);seps();}return;}
 if((b=t.closest('[data-ed-group]'))&&!b.disabled){move(picked().map(symOf));return;}
 if((b=t.closest('[data-ed-del]'))&&!b.disabled){var ps=picked().map(symOf);
  function go(){ps.forEach(function(s){delete PICK[s];drop(s);});toast(ps.length>1?ps.length+'종목을 관심 종목에서 뺐습니다':'관심 종목에서 뺐습니다');if(!rowsEl().length)closeEd();}
  if(ps.length>1)ask('관심 종목 '+ps.length+'개를 뺄까요?','고른 종목이 관심 종목과 모든 그룹에서 빠집니다.','빼기',go);else go();return;}
 if((b=t.closest('[data-ed-gdel]'))&&!b.disabled){var gp=gpicked();
  ask(gp.length>1?'그룹 '+gp.length+'개를 지울까요?':'‘'+esc(gp[0].n)+'’ 그룹을 지울까요?','그룹만 지워집니다. 담긴 종목은 관심 종목과 다른 그룹에 그대로 남습니다.','지우기',function(){
   var ids=gp.map(function(g){return g.id;});G=G.filter(function(g){return ids.indexOf(g.id)<0;});
   Object.keys(GM).forEach(function(s){GM[s]=GM[s].filter(function(x){return ids.indexOf(x)<0;});if(!GM[s].length)delete GM[s];});GPICK={};seps();toast('그룹을 지웠습니다');});return;}
 if(t.closest('[data-ren-ok]')){renSave();return;}
 if((b=t.closest('[data-ren]'))){REN=b.closest('[data-g]').getAttribute('data-g');drawEd();return;}
 if((b=t.closest('.wg-er'))&&!t.closest('input')){if(b.hasAttribute('data-s')){var s=b.getAttribute('data-s');PICK[s]=!PICK[s];}else{var gi=b.getAttribute('data-g');GPICK[gi]=!GPICK[gi];}drawEd();}});
document.addEventListener('keydown',function(e){if(ED&&e.key==='Enter'&&e.target.matches('.wg-er input'))renSave();});
/* 확인용 주소 */
var Q=(/[?&]open=([a-z]+)/.exec(location.search)||[])[1];
if(Q==='big'){Q='';window.addEventListener('load',function(){var c=W.querySelector('[data-full]');if(c)c.click();});}   /* 확인용: 첫 작은 차트를 누른 모습 */
var T2=[rowsEl()[0],rowsEl()[3]].filter(Boolean).map(symOf);function p2(){T2.forEach(function(s){PICK[s]=true;});}
if(Q){openEd();if(Q==='pick'){p2();drawEd();}if(Q==='down'){p2();mvStocks('down');}
 if(Q==='move'){p2();drawEd();move(T2);}
 if(Q==='group'){TAB='g';GPICK[G[G.length-1].id]=true;drawEd();}if(Q==='ren'){TAB='g';REN=G[0].id;drawEd();}}
"""


def patch(js, px, mk, vr, oh):
    """기존 관심 탭 코드에 그룹 · 편집 화면을 끼운다 — 바꿀 자리를 못 찾으면 멈춘다(원본이 바뀐 것)."""
    a, b = js.index("var cur='';"), js.index("function edit(on)")
    js = js[:a] + HEAD_JS + js[b:]

    def swap(old, new):
        nonlocal js
        assert old in js, f"관심 탭 코드에서 못 찾음: {old[:50]}"
        js = js.replace(old, new, 1)
    swap("if(r.m===C.m){L.insertAdjacentHTML", "if(r.m===C.m){autoAdd(s);L.insertAdjacentHTML")   # 담으면 업종 그룹으로
    swap("function drop(s){", "function drop(s){delete GM[s];")
    swap("function edit(on){", "function edit(on){if(on){openEd();return;}")   # `편집` · 길게 누르기 = 편집 화면
    swap("})();</script>", TAIL_JS + "})();</script>")
    cfg = {"groups": GROUPS, "of": mk["of"], "rename": mk["rename"], "gmax": GROUP_MAX, "nmax": NAME_MAX, "px": px, "plus": M.PLUS_ICON, "vr": vr, "oh": oh}
    head = "var X0=" + json.dumps(cfg, ensure_ascii=False) + ";\n"
    return js.replace("<script>(function(){", "<script>(function(){\n" + head, 1)


def closes(rows, m):
    """담은 종목의 1년 종가 — 간단 종목 파일 px (일봉이 없는 종목의 근사용)."""
    out = {}
    for s in M.WATCH:
        if s in rows and rows[s]["m"] == m:
            raw = M.git_show(f"origin/quick-{m}:{m}/{s.split('.')[0]}.json")
            if raw:
                out[s] = [round(float(v), 2) for v in (json.loads(raw).get("px") or [])]
    return out


def holders(rows, m, px):
    """담은 종목마다 화면 밖 봉차트 칸([data-candle]) — 작은 차트가 이 일봉을 읽고, 누르면 이 칸이 전체 화면으로 열린다.
    목업 자료 = 종목 페이지 목업에 든 실제 일봉(최근 1년 남짓). 목업이 없는 종목은 종가로 만든 근사(시가 = 전날 종가).
    실제 = 종목마다 일봉 파일을 따로 올려, 화면에 들어온 넷만 받는다."""
    out, n_real = "", 0
    for s in M.WATCH:
        if s not in rows or rows[s]["m"] != m:
            continue
        code = s.split(".")[0]
        f = os.path.join(M.EXP, "stock-radar" if m == "us" else "kr-stocks", "output", f"mock_{code}.html")
        d = None
        if os.path.exists(f):
            mm = re.search(r'data-candle="([^"]*)"', open(f, encoding="utf-8").read())
            if mm:
                d = json.loads(html.unescape(mm.group(1)))
                d.pop("avg", None)
                n_real += 1
        if d is None and px.get(s):
            c = px[s]
            d = {"name": rows[s]["n"], "dec": 2 if m == "us" else 0,
                 "bars": [[f"2026-01-{1 + i % 28:02d}", c[i - 1], max(c[i - 1], c[i]), min(c[i - 1], c[i]), c[i], 0] for i in range(1, len(c))]}
        if d:
            out += f'<div data-candle="{html.escape(json.dumps(d, ensure_ascii=False, separators=(",", ":")), quote=True)}" data-wg-c="{html.escape(s)}" style="min-height:300px;"></div>'
    print(f"[관심 그룹] {m} 일봉 {n_real}종목(실제)")
    return f'<div class="wg-hold" aria-hidden="true">{out}</div>'


_DATA = None


def data():
    """간단 종목 목록(한 번만 읽음) — MY 페이지 관심 종목 탭도 이것을 쓴다."""
    global _DATA
    if _DATA is None:
        rows, etf = M.load()
        M.extra_rows(rows, [x for _, syms in M.U.WATCH_NEXT for x in syms])
        _DATA = rows, etf
    return _DATA


def tail(m):
    """관심 탭 아래 붙는 것 — 그룹 · 편집 CSS, 화면 밖 일봉 칸, 봉차트 · 알약 · 관심 탭 스크립트."""
    rows, _ = data()
    mk = MARKETS[m]
    px = closes(rows, m)
    print(f"[관심 그룹] {m} 종가 줄 {len(px)}종목")
    vr = {s: rows[s]["v"] for s in M.WATCH if s in rows and rows[s]["m"] == m and rows[s].get("v")}
    oh = {s: rows[s]["h"] for s in M.WATCH if s in rows and rows[s]["m"] == m and rows[s].get("h") is not None}
    return CSS + holders(rows, m, px) + CC.SCRIPT + M.PAGE_JS + patch(M.WATCH_JS, px, mk, vr, oh)


def edit_label(html_):
    assert html_.count('cursor:pointer;">편집</button>') == 1, '목록 끝 편집 버튼을 못 찾음'
    return html_.replace('cursor:pointer;">편집</button>', 'cursor:pointer;">종목 편집</button>')   # `편집` 만으로는 작아 보임


def watch_parts(m="us", state="watch"):
    """관심 탭 하나만 — (본문, 꼬리). MY 페이지 `관심 종목` 탭이 종목 모아보기 관심 탭과 같게 보이도록 그대로 떼어 준다."""
    rows, _ = data()
    body = M.PAGE_CSS + M.watch_tab(rows, state, m)
    if state != "watch":   # 빈 화면 = 종목 모아보기 빈 목업(mock_stock-lists-empty.html)과 같은 스크립트
        return body, M.PAGE_JS + M.WATCH_JS
    return edit_label(body), tail(m)


def main():
    os.makedirs(M.OUT, exist_ok=True)
    rows, etf = data()
    for m, mk in MARKETS.items():
        body = edit_label(M.page(rows, etf, "watch", m, [], 0))
        path = dk.write_mock(dk.align_titles(dk.WRAP_OPEN + body + dk.WRAP_CLOSE), os.path.join(M.OUT, mk["name"]), "종목 모아보기")
        if not path:
            print("[관심 그룹] index.html 없음 — 만들지 않음")
            return
        pg = open(path, encoding="utf-8").read().replace("</body>", tail(m) + M.tab_star() + "</body>", 1)
        open(path, "w", encoding="utf-8").write(pg)
        print(f"[관심 그룹] {mk['name']}")


if __name__ == "__main__":
    main()
