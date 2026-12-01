"""관심 종목 그룹(폴더) 시안 목업 — 종목 모아보기 `관심` 탭에 내가 만든 그룹을 더한다.

    python experiments/stock-lists/mock_watch_groups.py   → output/mock_stock-lists-groups.html (미국 · 관심 탭)

기존 관심 탭(mock_stock_lists.py)을 그대로 그린 뒤 편집 · 묶음 줄 코드만 바꿔 끼운다.
  - 종목 하나를 여러 그룹에 넣을 수 있다(12-01 사용자). 그룹에 안 넣은 종목은 `전체` 에만 보인다.
  - 고른 종목 → `그룹에 넣기` → `그룹 선택` 창에서 여러 개 체크(고른 종목 모두에 적용).
  - 목록 끝 `편집` 하나로 합침(12-01 사용자).
  - 편집 모드 = 골라서 실행(12-01 사용자 — 끌기는 손가락으로 힘들다 · 옮길 땐 삭제 · 그룹 칸이 필요 없다 · 그룹 칸이 무슨 뜻인지 모르겠다):
    줄을 누르면 체크 → 아래 바 `맨 위 · 위로 · 아래로 · 맨 아래` / `그룹에 넣기 · 삭제 · 완료`. 줄의 − · 그룹 칸 · ≡ 는 없앤다. 맨 위 줄 = `전체 선택` · `그룹 편집`.
  - `그룹 편집` 창: 새 그룹 · 이름 바꾸기 · 지우기 · 순서 바꾸기. 그룹을 지워도 종목은 관심 목록에 남는다.
  - 업종 탭 · 스위치 없음(12-01 사용자): 종목을 담으면 그 업종 이름의 그룹이 저절로 생기고 그리로 들어간다. 이름은 바꿀 수 있다.
    이름을 바꾼 업종 그룹에도 같은 업종 종목이 계속 들어간다. 저절로 생긴 그룹은 비면 사라지고, 내가 만든 그룹은 남는다.
저장 = 지금 관심 종목처럼 이 브라우저(localStorage)만 — 새 서버 · 새 쓰기 없음.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mock_stock_lists as M  # noqa: E402

dk = M.dk
NAME = "mock_stock-lists-groups.html"
# 예시 그룹(내가 만든 이름) — 나머지 종목은 그룹 없음
GROUPS = [{"id": "g1", "n": "지켜볼 종목"}]   # 내가 만든 그룹. 업종 그룹은 화면이 담긴 종목에서 만든다
RENAME = {"기술": "빅테크"}   # 예시 — 업종 그룹 `기술` 이름을 바꾼 모습
GROUP_OF = {"TSLA": ["g1"], "IONQ": ["g1"], "PLTR": ["g1"]}   # 업종 그룹에 더해 내가 만든 그룹에도
GROUP_MAX, NAME_MAX = 20, 12   # 업종 그룹(최대 11)까지 셈

CSS = """<style>
.wg-head{display:flex;align-items:center;justify-content:flex-end;margin:-6px 0 2px;}
.wg-head .mkt-tabs{margin:0;}
.wg-text{margin:0 0 0 auto;padding:7px 0 7px 12px;border:0;background:none;font:inherit;font-size:15px;line-height:22px;color:#6B7280;cursor:pointer;white-space:nowrap;-webkit-tap-highlight-color:transparent;}
.wg-make{display:inline-flex;align-items:center;gap:8px;margin:0;padding:6px 0;border:0;background:none;font:inherit;font-size:15px;line-height:22px;font-weight:700;color:#111;cursor:pointer;}
[data-sl-ck]{display:none;flex:none;align-self:center;width:24px;height:24px;margin:0 12px 0 0;border:1.5px solid #CBD5E1;border-radius:6px;box-sizing:border-box;background:#fff;align-items:center;justify-content:center;}
[data-sl-ck] svg{display:none;}
[data-sel] [data-sl-ck]{background:#111;border-color:#111;}[data-sel] [data-sl-ck] svg{display:block;}
body[data-sl-editing] [data-sl-watch] [data-sl-ck]{display:inline-flex;}
body[data-sl-editing] [data-sl-watch] [data-sl-rm],body[data-sl-editing] [data-sl-watch] [data-sl-grip]{display:none !important;}   /* 줄의 − · ≡ 없앰 */
body[data-sl-editing] [data-sl-watch] [data-sl-price]{display:flex !important;}   /* 자리가 남아 가격은 그대로 */
body[data-sl-editing] [data-sl-watch] [data-row-link]{cursor:pointer;}
.wg-top{display:none;align-items:center;justify-content:space-between;gap:12px;margin:0 0 4px;padding:0 0 0 6px;}
body[data-sl-editing] .wg-top{display:flex;}
.wg-all{display:inline-flex;align-items:center;margin:0;padding:8px 0;border:0;background:none;font:inherit;font-size:15px;line-height:22px;color:#111;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.wg-all [data-sl-ck]{display:inline-flex;margin-right:10px;}
.wg-all[aria-checked="true"] [data-sl-ck]{background:#111;border-color:#111;}.wg-all[aria-checked="true"] [data-sl-ck] svg{display:block;}
[data-sl-bar]{flex-direction:column;gap:8px !important;}
.wg-brow{display:flex;gap:8px;}
.wg-act{flex:1 1 0;min-width:0;height:44px;display:inline-flex;align-items:center;justify-content:center;gap:4px;padding:0 4px;border:1px solid #CBD5E1;border-radius:8px;box-sizing:border-box;background:#fff;font:inherit;font-size:14px;line-height:20px;color:#333;white-space:nowrap;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.wg-act[disabled]{opacity:.4;cursor:default;}
.wg-brow .sl-bar-btn{height:44px;}
[data-sl-watch] [data-sl-edit]{padding:5px 11px !important;border:1px solid #111 !important;border-radius:8px !important;background:#fff !important;color:#111 !important;font-size:14px !important;line-height:20px !important;font-weight:700 !important;}   /* 편집 = 작은 실행 버튼(가이드라인 10절) */
.wg-opt{display:flex;align-items:center;gap:10px;width:100%;margin:0;padding:13px 0;border:0;border-top:1px solid #E2E8F0;background:none;font:inherit;font-size:16px;line-height:24px;color:#111;text-align:left;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.wg-opt:first-child{border-top:0;padding-top:0;}
.wg-opt b{flex:1 1 auto;min-width:0;font-weight:400;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.wg-opt[aria-checked="true"] b{font-weight:700;}
.wg-opt .wg-box{flex:none;width:22px;height:22px;border:1.5px solid #CBD5E1;border-radius:5px;box-sizing:border-box;display:flex;align-items:center;justify-content:center;}
.wg-opt[aria-checked="true"] .wg-box{background:#111;border-color:#111;}
.wg-done{width:100%;margin:16px 0 0;}
.wg-opt i{flex:none;font-style:normal;font-size:14px;line-height:20px;color:#6B7280;}
.wg-new{display:flex;gap:8px;margin:0;}
.wg-new input,.wg-line input{flex:1 1 auto;min-width:0;height:44px;box-sizing:border-box;border:1px solid #CBD5E1;border-radius:8px;padding:0 12px;font:inherit;font-size:16px;color:#111;background:#fff;outline:none;}
.wg-new input:focus,.wg-line input:focus{border-color:#111;}
.wg-new button{flex:none;height:44px;padding:0 16px;border:1px solid #111;border-radius:8px;background:#fff;color:#111;font:inherit;font-size:15px;line-height:22px;font-weight:700;cursor:pointer;}
.wg-list{margin:14px 0 0;}
.wg-line{display:flex;align-items:center;gap:10px;padding:10px 0;border-top:1px solid #E2E8F0;background:#fff;}
.wg-line.sl-drag{background:#F8FAFC;box-shadow:0 4px 14px rgba(15,23,42,.12);position:relative;z-index:2;}
.wg-name{flex:1 1 auto;min-width:0;padding:5px 0;border:0;background:none;font:inherit;font-size:16px;line-height:24px;font-weight:700;color:#111;text-align:left;cursor:pointer;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.wg-name i{font-style:normal;font-weight:400;font-size:14px;color:#6B7280;margin-left:6px;}
.wg-ren{flex:none;padding:5px 11px;border:1px solid #CBD5E1;border-radius:8px;background:#fff;font:inherit;font-size:14px;line-height:20px;color:#333;cursor:pointer;white-space:nowrap;}
.wg-line [data-sl-rm]{display:inline-block !important;margin:0 !important;}
.wg-line [data-sl-grip]{display:inline-flex !important;}
</style>"""

# 묶음 줄 · 거르기 — mock_stock_lists.WATCH_JS 의 `var cur=''` ~ `function edit(on)` 앞까지를 이 코드로 바꾼다
HEAD_JS = r"""
var G=X0.groups.slice(),GM={},cur='';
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
function pill(k,t){return '<button class="seg" type="button" data-comp="'+esc(k)+'" aria-selected="'+(cur===k)+'">'+esc(t)+'</button>';}
function comp(){var box=W.querySelector('[data-sl-comp]'),n=rowsEl().length;prune();
 if(cur&&!gname(cur.slice(2)))cur='';
 if(!n){box.innerHTML='';return;}
 box.innerHTML='<div class="wg-top"><button type="button" class="wg-all" role="checkbox" aria-checked="false" data-wg-all><span data-sl-ck>'+CKS+'</span><span>전체 선택</span></button>'+
  '<button type="button" class="wg-ren" data-gedit>그룹 편집</button></div>'+
  '<div class="seg-row sl-joined cp-pills">'+[pill('','전체')].concat(G.map(function(g){return pill('g:'+g.id,g.n);})).join('')+'</div>';}
/* 편집 모드 = 줄을 눌러 고르고(체크) 아래 바 버튼으로 실행 */
var CKS='<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M3 8.5l3.2 3.2L13 5" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
function chip(x){if(x.querySelector('[data-sl-ck]'))return;var c=document.createElement('span');c.setAttribute('data-sl-ck','');c.innerHTML=CKS;x.insertBefore(c,x.firstChild);}
function sel(){return rowsEl().filter(function(x){return x.hasAttribute('data-sel')&&x.style.display!=='none';});}
function vis(){return rowsEl().filter(function(x){return x.style.display!=='none';});}
function bar(){var n=sel().length,v=vis().length,a=W.querySelector('.wg-all');
 document.querySelectorAll('[data-wg-act]').forEach(function(b){b.disabled=!n;});
 if(a){a.setAttribute('aria-checked',!!n&&n===v);a.querySelector('span:last-child').textContent=n?n+'개 선택':'전체 선택';}}
function tog(x){if(x.hasAttribute('data-sel'))x.removeAttribute('data-sel');else x.setAttribute('data-sel','');bar();}
function clearSel(){rowsEl().forEach(function(x){x.removeAttribute('data-sel');});bar();}
function shift(k){var s=sel(),v=vis();if(!s.length)return;
 if(k==='top'){var f=v[0];s.forEach(function(x){if(x!==f)L.insertBefore(x,f);else f=x.nextSibling;});}
 else if(k==='end'){s.forEach(function(x){L.appendChild(x);});}
 else if(k==='up'){s.forEach(function(x){var i=v.indexOf(x),pv=v[i-1];if(pv&&!pv.hasAttribute('data-sel')){L.insertBefore(x,pv);v[i-1]=x;v[i]=pv;}});}
 else{s.slice().reverse().forEach(function(x){var i=v.indexOf(x),nx=v[i+1];if(nx&&!nx.hasAttribute('data-sel')){L.insertBefore(nx,x);v[i+1]=x;v[i]=nx;}});}
 seps();s[k==='end'||k==='down'?s.length-1:0].scrollIntoView({block:'nearest'});}
function shown(x){return !cur||inG(symOf(x),cur.slice(2));}
function seps(){comp();var vis=rowsEl().filter(function(x){chip(x);var on=shown(x);x.style.display=on?'flex':'none';return on;});
 vis.forEach(function(x,i){x.style.borderTop=i?'1px solid #E2E8F0':'0';x.style.paddingTop=(i?C.pad:C.top)+'px';});var n=rowsEl().length;
 L.parentNode.hidden=!n;W.querySelector('[data-sl-has]').hidden=!n;W.querySelector('[data-sl-empty]').hidden=!!n;if(!n)edit(false);bar();}
W.addEventListener('click',function(e){var b=e.target.closest('[data-comp]');if(b){cur=b.getAttribute('data-comp');rowsEl().forEach(function(x){x.removeAttribute('data-sel');});seps();return;}
 if(e.target.closest('[data-wg-all]')){var v=vis(),all=sel().length===v.length;v.forEach(function(x){if(all)x.removeAttribute('data-sel');else x.setAttribute('data-sel','');});bar();return;}
 if(e.target.closest('[data-gedit]')){manage();}});
seps();
/* 아래 바 두 줄 — 옮기기 넷 / 그룹에 넣기 · 삭제 · 완료. 고른 종목이 없으면 완료만 눌린다 */
(function(){var B=document.querySelector('[data-sl-bar]');if(!B)return;
 function ic(d){return '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" style="flex:none;"><path d="'+d+'" fill="none" stroke="#333" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';}
 function act(k,t,d){return '<button type="button" class="wg-act" data-wg-act="'+k+'" disabled>'+(d?ic(d):'')+t+'</button>';}
 B.innerHTML='<div class="wg-brow">'+act('top','맨 위','M3 2.5h10M8 14V6M4.5 9 8 5.5 11.5 9')+act('up','위로','M8 13.5v-10M4 7.5l4-4 4 4')+
   act('down','아래로','M8 2.5v10M4 8.5l4 4 4-4')+act('end','맨 아래','M3 13.5h10M8 2v8M4.5 7 8 10.5 11.5 7')+'</div>'+
  '<div class="wg-brow">'+act('group','그룹에 넣기','')+act('del','삭제','')+
   '<button type="button" data-sl-clear hidden></button><button type="button" data-sl-done class="sl-bar-btn sl-bar-main">완료</button></div>';
 B.addEventListener('click',function(e){var b=e.target.closest('[data-wg-act]');if(!b||b.disabled)return;var k=b.getAttribute('data-wg-act'),s=sel();
  if(k==='group'){move(s.map(symOf));return;}
  if(k==='del'){if(s.length>1&&s.length===rowsEl().length){B.querySelector('[data-sl-clear]').click();return;}
   s.map(symOf).forEach(drop);toast(s.length>1?s.length+'종목을 관심 종목에서 뺐습니다':'관심 종목에서 뺐습니다');return;}
  shift(k);});})();
"""

# 그룹 선택 · 그룹 편집 창 — WATCH_JS 맨 끝(닫는 괄호 앞)에 붙인다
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
   G.map(function(g){var on=allIn(g.id);return '<button type="button" class="wg-opt" role="checkbox" data-g="'+g.id+'" aria-checked="'+on+'"><span class="wg-box">'+(on?CKS:'')+'</span><b>'+esc(g.n)+'</b><i>'+gcount(g.id)+'</i></button>';}).join('')+
   '</div><div style="margin:14px 0 0;">'+newBox('새 그룹 이름')+'</div><button type="button" class="sl-bar-btn sl-bar-main wg-done" data-ok>완료</button>';}
 function put(id,on){syms.forEach(function(s){var a=gs(s).filter(function(x){return x!==id;});if(on)a.push(id);if(a.length)GM[s]=a;else delete GM[s];});}
 draw();
 bd.addEventListener('click',function(e){var b=e.target.closest('[data-g]');
  if(b){var k=b.getAttribute('data-g');put(k,!allIn(k));draw();return;}
  if(e.target.closest('[data-mk]')){var g=mkGroup(bd.querySelector('.wg-new input').value);if(g){put(g.id,true);draw();}return;}
  if(e.target.closest('[data-ok]')){o.close();seps();}});
 bd.addEventListener('keydown',function(e){if(e.key==='Enter'&&e.target.matches('.wg-new input'))bd.querySelector('[data-mk]').click();});}
/* 그룹 편집 = 새 그룹 · 이름 바꾸기 · 지우기 · 순서 */
function manage(){var o=pop('그룹 편집','','sl-top-pop'),bd=o.querySelector('.sl-pop-body');
 function line(g){return '<div class="wg-line" data-gid="'+g.id+'">'+C.rm.replace('{name}',esc(g.n)+' 그룹')+
  '<button type="button" class="wg-name" data-ren>'+esc(g.n)+'<i>'+gcount(g.id)+'</i></button><button type="button" class="wg-ren" data-ren>이름 바꾸기</button>'+C.grip+'</div>';}
 function draw(){bd.innerHTML=newBox('새 그룹 이름')+'<div class="wg-list">'+G.map(line).join('')+'</div>';}
 draw();if(!G.length)setTimeout(function(){bd.querySelector('.wg-new input').focus();},30);
 function sync(){var ids=[].map.call(bd.querySelectorAll('[data-gid]'),function(x){return x.getAttribute('data-gid');});
  G.sort(function(a,b){return ids.indexOf(a.id)-ids.indexOf(b.id);});seps();}
 bd.addEventListener('click',function(e){var t=e.target,ln=t.closest('[data-gid]');
  if(t.closest('[data-mk]')){var inp=bd.querySelector('.wg-new input');if(mkGroup(inp.value)){draw();seps();}return;}
  if(!ln)return;var id=ln.getAttribute('data-gid'),g=G.filter(function(x){return x.id===id;})[0];
  if(t.closest('[data-sl-rm]')){var n=gcount(id),c=pop('‘'+esc(g.n)+'’ 그룹을 지울까요?','<p style="margin:0 0 18px;font-size:16px;line-height:26px;color:#333;word-break:keep-all;">'+
     (n?'그룹만 지워집니다. 담긴 종목 '+n+'개는 관심 종목과 다른 그룹에 그대로 남습니다.':'그룹만 지워집니다.')+'</p>'+
     '<div style="display:flex;gap:10px;"><button type="button" class="sl-bar-btn" data-c>취소</button><button type="button" class="sl-bar-btn sl-bar-main" data-ok>지우기</button></div>','sl-short');
   c.querySelector('[data-c]').onclick=c.close;
   c.querySelector('[data-ok]').onclick=function(){G=G.filter(function(x){return x.id!==id;});Object.keys(GM).forEach(function(k){GM[k]=GM[k].filter(function(x){return x!==id;});if(!GM[k].length)delete GM[k];});c.close();draw();seps();toast('그룹을 지웠습니다');};return;}
  if(t.closest('[data-ren]')){ln.innerHTML='<input type="text" maxlength="'+X0.nmax+'" value="'+esc(g.n)+'" autocomplete="off" enterkeyhint="done"><button type="button" class="wg-ren" data-save style="border-color:#111;color:#111;font-weight:700;">확인</button>';
   var inp=ln.querySelector('input');inp.focus();inp.select();
   function save(){var v=inp.value.trim();if(v&&v!==g.n){if(G.some(function(x){return x.n===v;})){toast('같은 이름의 그룹이 있습니다');return;}g.n=v;}draw();seps();}
   inp.addEventListener('keydown',function(ev){if(ev.key==='Enter')save();});ln.querySelector('[data-save]').addEventListener('click',function(ev){ev.stopPropagation();save();});}});
 bd.addEventListener('keydown',function(e){if(e.key==='Enter'&&e.target.matches('.wg-new input'))bd.querySelector('[data-mk]').click();});
 bd.addEventListener('pointerdown',function(e){var g=e.target.closest('[data-sl-grip]');if(!g)return;e.preventDefault();var ln=g.closest('[data-gid]'),box=ln.parentNode;ln.classList.add('sl-drag');
  try{g.setPointerCapture(e.pointerId);}catch(_){}
  function mv(ev){var after=null,rs=[].slice.call(box.children);for(var i=0;i<rs.length;i++){if(rs[i]===ln)continue;var b=rs[i].getBoundingClientRect();if(ev.clientY<b.top+b.height/2){after=rs[i];break;}}
   box.insertBefore(ln,after);}
  function up(){ln.classList.remove('sl-drag');g.removeEventListener('pointermove',mv);g.removeEventListener('pointerup',up);g.removeEventListener('pointercancel',up);sync();}
  g.addEventListener('pointermove',mv);g.addEventListener('pointerup',up);g.addEventListener('pointercancel',up);});}
if(/[?&]open=edit/.test(location.search))edit(true);
if(/[?&]open=pick/.test(location.search)){edit(true);rowsEl().slice(0,5).forEach(function(x,i){if(i===0||i===3)tog(x);});}
var DO=/[?&]do=(top|up|down|end)/.exec(location.search);if(DO)shift(DO[1]);   /* 확인용: ?open=pick&do=end */
if(/[?&]open=move/.test(location.search)){edit(true);tog(rowsEl()[0]);tog(rowsEl()[3]);move(sel().map(symOf));}
if(/[?&]open=manage/.test(location.search))manage();
"""


def patch(js):
    """기존 관심 탭 코드에 그룹을 끼운다 — 바꿀 자리를 못 찾으면 멈춘다(원본이 바뀐 것)."""
    a, b = js.index("var cur='';"), js.index("function edit(on)")
    js = js[:a] + HEAD_JS + js[b:]

    def swap(old, new):
        nonlocal js
        assert old in js, f"관심 탭 코드에서 못 찾음: {old[:50]}"
        js = js.replace(old, new, 1)
    # 그룹을 보고 있을 때 담으면 그 그룹으로
    swap("if(r.m===C.m){L.insertAdjacentHTML", "if(r.m===C.m){autoAdd(s);L.insertAdjacentHTML")
    swap("function drop(s){", "function drop(s){delete GM[s];")
    # 편집 모드에서 줄 누르기 = 고르기
    swap("var x=t.closest('[data-sl-rm]');if(x){", "var rw=body.hasAttribute('data-sl-editing')&&t.closest('[data-sl-list] [data-row-link]');if(rw){e.preventDefault();e.stopPropagation();tog(rw);return;}"
         "var x=t.closest('[data-sl-list] [data-sl-rm]');if(x){")
    swap("function edit(on){", "function edit(on){if(!on)clearSel();")
    swap("})();</script>", TAIL_JS + "})();</script>")
    cfg = {"groups": GROUPS, "of": GROUP_OF, "rename": RENAME, "gmax": GROUP_MAX, "nmax": NAME_MAX}
    head = "var X0=" + json.dumps(cfg, ensure_ascii=False) + ";\n"
    return js.replace("<script>(function(){", "<script>(function(){\n" + head, 1)


def main():
    os.makedirs(M.OUT, exist_ok=True)
    rows, etf = M.load()
    M.extra_rows(rows, [x for _, syms in M.U.WATCH_NEXT for x in syms])
    body = M.page(rows, etf, "watch", "us", [], 0)
    path = dk.write_mock(dk.align_titles(dk.WRAP_OPEN + body + dk.WRAP_CLOSE), os.path.join(M.OUT, NAME), "종목 모아보기")
    if not path:
        print("[관심 그룹] index.html 없음 — 만들지 않음")
        return
    pg = open(path, encoding="utf-8").read().replace("</body>", CSS + M.PAGE_JS + patch(M.WATCH_JS) + M.tab_star() + "</body>", 1)
    open(path, "w", encoding="utf-8").write(pg)
    print(f"[관심 그룹] {NAME}")


if __name__ == "__main__":
    main()
