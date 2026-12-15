"""만화로 보는 증시시황 — 펼친 화면 인트로 모션 시안 (목업).

mock_float_story(하락 편)를 그대로 만들고 모션만 더한다.
- 원을 누르면 펼쳐진 뒤, 스크롤해 화면에 들어온 순서대로 하나씩 나온다(앞 것이 끝나야 다음 것).
- 그림 = 가림막이 걷히며 등장 · 글 = 자리를 미리 잡아 둬서 글이 밀리지 않음.
- 마지막 한마디 = 캐릭터가 말하듯 흔들리고, 말풍선 안 낱말이 하나씩 나온다. 말하는 GIF 는 아직 없어
  자산 대장의 하락이-담담(course/chars/down_calm.webp)을 CSS 로 들썩이게 한 자리 채우기.
- 글을 누르면 그 칸을 바로 끝까지 보여 줌. 기기 설정이 `동작 줄이기`면 모션 없이 바로 다 보임.
- 글씨 = 낱말이 흐릿하다가 차례로 선명해짐(12-15 C안 확정 — 글자 쓰기 · 떠오름 · 한 줄씩 · 빛이 쓸고 감은 거둠).
- 그림 = 걷히며 나타난 뒤 7초 동안 천천히 줌아웃.
- 마지막 한마디 칸 시안(화면 아래 고르기 줄, ?say=now · a · b): 지금 = 흉상 64 · A안 = 배경 있는 얼굴 원 88(말할 때 테두리 빛) · B안 = 글 폭 얼굴 띠 + 아래 겹친 말풍선.
- 확인용: ?open=1 = 열자마자 펼침 · ?motion=0 = 모션 끔(지금 화면과 비교).
출력: output/mock_diary_motion.html (커밋 안 함). AI 0 · 네트워크 0.
"""
import json
import os
import sys

import mock_float_story as mfs

OUT = os.path.join(mfs.BASE, "output", "mock_diary_motion.html")
TALK = "img/talk_bust_down.webp"   # 지금 = 흉상 자리 채우기(자산 대장 하락이-담담 course/chars/down_calm.webp 복사 — 목업 서버가 course/ 를 안 내줌)
FACE = "img/talk_face_down.webp"   # A · B안 = 루프 첫 장면(cells/src/loop_down_b.png)에서 얼굴만 자른 자리 채우기
WIDE = "img/talk_wide_down.webp"

CSS = """
<style>
#wf-diary.wf-mo .wf-banner{opacity:0;transform:translateY(14px) scale(.96);}
#wf-diary.wf-mo .wf-banner.wf-shown{opacity:1;transform:none;transition:opacity .6s ease,transform .7s cubic-bezier(.2,.8,.2,1);}
#wf-diary.wf-mo figure{position:relative;overflow:hidden;border-radius:8px;}
#wf-diary.wf-mo figure img{transform:scale(1.22);filter:brightness(.6);}
#wf-diary.wf-mo figure::after{content:"";position:absolute;inset:0;background:#0F1626;transform-origin:top;}
#wf-diary.wf-mo figure.wf-shown img{transform:none;filter:none;transition:transform 7s cubic-bezier(.25,.6,.3,1),filter 1.2s ease;}   /* 걷히고 나서도 7초 동안 천천히 줌아웃 */
#wf-diary.wf-mo figure.wf-shown::after{transform:scaleY(0);transition:transform .8s cubic-bezier(.7,0,.2,1);}
#wf-diary.wf-mo .wf-u{opacity:0;}
#wf-diary.wf-mo .wf-u.wf-on{opacity:1;}
/* 글씨 = 낱말이 흐릿하다가 차례로 선명해짐(12-15 C안 확정) */
#wf-diary.wf-mo .wf-u{display:inline-block;filter:blur(8px);}
#wf-diary.wf-mo .wf-u.wf-on{filter:none;transition:opacity .6s ease,filter .7s ease;}
#mo-bar{position:fixed;left:6px;right:6px;bottom:8px;z-index:50;display:flex;flex-wrap:wrap;gap:4px;padding:6px;border-radius:12px;background:rgba(30,30,30,.92);font-family:inherit;}
#mo-bar b{width:100%;font-size:11px;line-height:16px;color:#bbb;font-weight:400;}
#mo-bar button{flex:1 1 auto;padding:6px 7px;border:1px solid #555;border-radius:9px;background:#2a2a2a;color:#ddd;font-size:12px;line-height:16px;font-family:inherit;}
#mo-bar button.on{background:#fff;color:#111;border-color:#fff;font-weight:700;}
/* A안 = 배경 있는 얼굴 클로즈업 원 88, 말하는 동안 테두리가 숨 쉬듯 빛남 */
#wf-diary .wf-say.sa-a{align-items:center;gap:12px;}
#wf-diary .sa-a .wf-who{width:88px;height:88px;border-radius:50%;overflow:hidden;box-shadow:0 0 0 2px #26365F;transform-origin:50% 50%;}
#wf-diary .sa-a .wf-who img{object-fit:cover;}
#wf-diary .sa-a .wf-who.wf-talk{animation:wf-ring .9s ease-in-out infinite;}
#wf-diary .sa-a .wf-who.wf-talk img{animation:wf-bob .32s ease-in-out infinite;}
@keyframes wf-ring{0%,100%{box-shadow:0 0 0 2px #3A4E80,0 0 0 0 rgba(140,170,255,.0);}50%{box-shadow:0 0 0 3px #8CAAFF,0 0 14px 4px rgba(140,170,255,.45);}}
@keyframes wf-bob{0%,100%{transform:scale(1.04) translateY(0);}50%{transform:scale(1.06) translateY(-2px);}}
#wf-diary .sa-a .wf-bub{border-radius:14px;}
#wf-diary .sa-a .wf-bub::before{content:"";position:absolute;left:-7px;top:50%;margin-top:-7px;border:7px solid transparent;border-left:0;border-right-color:#1F2C4E;}
/* B안 = 글 폭 가로 띠(16:9 위쪽 잘라 2.2:1)에 얼굴 클로즈업, 말풍선이 아래에서 겹침 = 만화 칸 */
#wf-diary .wf-say.sa-b{display:block;}
#wf-diary .sa-b .wf-who{display:block;width:100%;height:auto;aspect-ratio:2.2/1;border-radius:8px;overflow:hidden;transform-origin:50% 50%;}
#wf-diary .sa-b .wf-who{position:relative;}
#wf-diary .sa-b .wf-who img{position:absolute;inset:0;object-fit:cover;object-position:50% 40%;}
#wf-diary .sa-b .wf-bub{position:relative;z-index:1;}
#wf-diary .sa-b .wf-who.wf-talk{animation:none;}
#wf-diary .sa-b .wf-who.wf-talk img{animation:wf-bob .32s ease-in-out infinite;}
#wf-diary .sa-b .wf-bub{display:block;flex:none;margin:-30px 14px 0;border-radius:14px;box-shadow:0 4px 14px rgba(0,0,0,.35);}
#wf-diary .sa-b .wf-bub::before{content:"";position:absolute;left:28px;top:-9px;border:9px solid transparent;border-top:0;border-bottom-color:#1F2C4E;}
#wf-diary.wf-mo .wf-q{opacity:0;transform:translateY(8px);}
#wf-diary.wf-mo .wf-q.wf-shown{opacity:1;transform:none;transition:opacity .4s,transform .4s;}
#wf-diary .wf-say{display:flex;align-items:flex-end;gap:10px;}
#wf-diary .wf-who{flex:none;width:64px;height:64px;transform-origin:50% 100%;}
#wf-diary .wf-who img{display:block;width:100%;height:100%;object-fit:contain;}
#wf-diary .wf-who.wf-talk{animation:wf-talk .32s ease-in-out infinite;}
@keyframes wf-talk{0%,100%{transform:translateY(0) scale(1,1);}40%{transform:translateY(-3px) scale(.97,1.04) rotate(-2deg);}70%{transform:translateY(0) scale(1.03,.97) rotate(1deg);}}
#wf-diary .wf-bub{position:relative;flex:1;padding:9px 13px;border-radius:14px 14px 14px 4px;background:#1F2C4E;color:#E5E9F2;}
#wf-diary .wf-bub small{display:block;font-size:14px;line-height:20px;color:#9AA6BD;}
#wf-diary.wf-mo .wf-who{opacity:0;transform:translateY(10px);}
#wf-diary.wf-mo .wf-who.wf-shown{opacity:1;transform:none;transition:opacity .3s,transform .3s;}
#wf-diary.wf-mo .wf-w{opacity:0;display:inline-block;transform:translateY(6px) scale(.9);}
#wf-diary.wf-mo .wf-w.wf-on{opacity:1;transform:none;transition:opacity .15s,transform .2s cubic-bezier(.3,1.6,.5,1);}
</style>
"""

JS = """
<script>
(function(){
  var q=new URLSearchParams(location.search), MOTION=q.get('motion')!=='0' && !matchMedia('(prefers-reduced-motion: reduce)').matches;
  var diary=document.getElementById('wf-diary'); if(!diary) return;
  var say=diary.querySelector('.wf-say');
  // 한마디 = 캐릭터 + 말풍선 꼴로 바꿈
  var m=say.textContent.match(/^([^:]+):\\s*(.*)$/), who=m?m[1]:'', line=m?m[2]:say.textContent;
  var SA=['now','a','b'].indexOf(q.get('say'))>=0 ? q.get('say') : 'a';   // 말하는 칸 시안: now = 지금(흉상) · a = A안 · b = B안
  if(SA!=='now') say.classList.add('sa-'+SA);
  say.innerHTML='<span class="wf-who"><img src="'+(SA==='now'?'%(TALK)s':SA==='a'?'%(FACE)s':'%(WIDE)s')+'" alt=""></span><span class="wf-bub"><small>'+who+'</small><span class="wf-line"></span></span>';
  var lineEl=say.querySelector('.wf-line'), whoEl=say.querySelector('.wf-who');
  line.split(' ').forEach(function(w,i){ if(i) lineEl.appendChild(document.createTextNode(' ')); var s=document.createElement('span'); s.className='wf-w'; s.textContent=w; lineEl.appendChild(s); });
  if(!MOTION) return;
  diary.classList.add('wf-mo');
  // 글을 낱말로 감쌈(굵게 b 안쪽도). 자리는 그대로라 글이 밀리지 않음
  function wrap(el){
    var out=[];
    (function walk(n){
      Array.prototype.slice.call(n.childNodes).forEach(function(c){
        if(c.nodeType===3){ var f=document.createDocumentFragment();
          var parts = c.textContent.split(/(\\s+)/);
          parts.forEach(function(t){ if(!t) return;
            if(/^\\s+$/.test(t)){ f.appendChild(document.createTextNode(t)); return; }
            var s=document.createElement('span'); s.className='wf-u'; s.textContent=t; f.appendChild(s); out.push(s); });
          n.replaceChild(f,c);
        } else if(c.nodeType===1) walk(c);
      });
    })(el);
    return out;
  }
  function plan(us, head){   // 낱말마다 시작 시각(ms) — 제목은 천천히, 문장 끝은 조금 쉼
    var d=[], t=0, g=head?60:35;
    us.forEach(function(u){ d.push(t); t+=g+(/[.,?!]$/.test(u.textContent)?160:0); });
    return d;
  }
  var steps=[], timers=[];
  function T(fn,ms){ timers.push(setTimeout(fn,ms)); }
  Array.prototype.forEach.call(diary.querySelector('.wf-in').children, function(el){
    if(el.classList.contains('wf-banner')) steps.push({el:el, run:function(done){ el.classList.add('wf-shown'); T(done,500); }, end:function(){ el.classList.add('wf-shown'); }});
    else if(el.tagName==='FIGURE') steps.push({el:el, run:function(done){ el.classList.add('wf-shown'); T(done,800); }, end:function(){ el.classList.add('wf-shown'); }});   // 줌아웃은 계속 이어지고 다음 칸은 걷힘이 끝나면 시작
    else if(el.tagName==='H3'||el.tagName==='H4'||(el.tagName==='P'&&!el.classList.contains('wf-say'))){
      var head=el.tagName!=='P', cs=wrap(el), st={el:el};
      st.run=function(done){ var d=plan(cs, head), last=0;
        cs.forEach(function(u,i){ last=Math.max(last,d[i]); T(function(){ u.classList.add('wf-on'); }, d[i]); });
        T(done, last+250); };
      st.end=function(){ cs.forEach(function(c){ c.classList.add('wf-on'); }); };
      steps.push(st);
    }
    else if(el.classList.contains('wf-q')) steps.push({el:el, run:function(done){ el.classList.add('wf-shown'); T(done,450); }, end:function(){ el.classList.add('wf-shown'); }});
    else if(el.classList.contains('wf-say')){
      var ws=lineEl.querySelectorAll('.wf-w'), st2={el:el, stop:false};
      st2.run=function(done){ whoEl.classList.add('wf-shown');
        T(function(){ whoEl.classList.add('wf-talk'); var i=0;
          (function next(){ if(st2.stop) return;
            if(i>=ws.length){ T(function(){ whoEl.classList.remove('wf-talk'); done(); },250); return; }
            var w=ws[i++]; w.classList.add('wf-on');
            T(next, 170 + w.textContent.length*35 + (/[.,?!]$/.test(w.textContent)?260:0));   // 긴 낱말 · 문장 끝은 조금 쉼
          })(); },350); };
      st2.end=function(){ st2.stop=true; whoEl.classList.add('wf-shown'); whoEl.classList.remove('wf-talk'); ws.forEach(function(w){ w.classList.add('wf-on'); }); };
      steps.push(st2);
    }
  });
  var cur=0, busy=false, seen=new Set();
  function pump(){   // 앞 것이 끝났고 다음 것이 화면에 들어와 있으면 시작
    if(busy||cur>=steps.length||!diary.classList.contains('wf-on')) return;
    var s=steps[cur]; if(!seen.has(s.el)) return;
    busy=true; s.run(function(){ s.finished=true; busy=false; cur++; pump(); });
  }
  var io=new IntersectionObserver(function(es){ es.forEach(function(e){ if(e.isIntersecting) seen.add(e.target); }); pump(); }, {threshold:0, rootMargin:'0px 0px -18%% 0px'});
  steps.forEach(function(s){ io.observe(s.el); });
  // 누르면 그 칸까지 바로 다 보임(기다리기 싫은 독자)
  diary.addEventListener('click', function(e){
    if(e.target.closest('button')) return;
    var k=steps.findIndex(function(s){ return s.el.contains(e.target); }); if(k<cur||k<0) return;
    timers.forEach(clearTimeout); timers=[]; busy=false;
    for(var j=cur;j<=k;j++) steps[j].end();
    cur=k+1; pump();
  });
  function reset(){ timers.forEach(clearTimeout); timers=[]; busy=false; cur=0; seen=new Set();
    diary.querySelectorAll('.wf-shown,.wf-on.wf-u,.wf-on.wf-w').forEach(function(x){ x.classList.remove('wf-shown'); if(x.classList.contains('wf-u')||x.classList.contains('wf-w')) x.classList.remove('wf-on'); });
    whoEl.classList.remove('wf-talk'); steps.forEach(function(s){ s.stop=false; io.unobserve(s.el); io.observe(s.el); }); }
  new MutationObserver(function(){ if(diary.classList.contains('wf-on')) T(pump,450); else reset(); }).observe(diary,{attributes:true,attributeFilter:['class']});
  if(q.get('end')) setTimeout(function(){ steps.forEach(function(x){ x.end(); }); cur=steps.length; if(q.get('talk')) whoEl.classList.add('wf-talk'); },1200);   // 확인용: ?end=1 = 바로 끝 화면(?talk=1 = 말하는 중 모습)
  // 목업 확인용 말하는 칸 시안 고르기(누르면 그 시안으로 다시 열림 — 마지막 한마디까지 스크롤)
  var NAMES=[['now','지금 · 흉상 64'],['a','A안 (추천) · 배경 + 얼굴 원 88'],['b','B안 · 글 폭 얼굴 띠 + 말풍선']];
  var bar=document.createElement('div'); bar.id='mo-bar'; bar.innerHTML='<b>목업 확인용 · 마지막 한마디 칸 시안 (누르면 처음부터 다시)</b>';
  NAMES.forEach(function(n){ var b=document.createElement('button'); b.type='button'; b.textContent=n[1]; if(n[0]===SA) b.className='on';
    b.addEventListener('click', function(){ location.search='?open=1&say='+n[0]; }); bar.appendChild(b); });
  document.body.appendChild(bar);
})();
</script>
"""


def make_faces():
    """A · B안 자리 채우기 = 루프 첫 장면(640×360)에서 얼굴 원 · 가로 띠를 자름. 말하는 GIF 를 받으면 바꿈."""
    import shutil
    from PIL import Image
    shutil.copyfile(os.path.join(mfs.EXP, "course", "chars", "down_calm.webp"), os.path.join(mfs.BASE, "output", "img", "talk_bust_down.webp"))
    crops = {"down": ((200, 75, 350, 225), (125, 66, 425, 235)), "up": ((225, 65, 375, 215), (150, 56, 450, 225)),
             "mid": ((215, 75, 385, 245), (150, 76, 450, 245))}
    for k, (face, wide) in crops.items():
        im = Image.open(os.path.join(mfs.BASE, "cells", "src", f"loop_{k}_b.png")).convert("RGB")
        im.crop(face).resize((264, 264), Image.LANCZOS).save(os.path.join(mfs.BASE, "output", "img", f"talk_face_{k}.webp"), quality=88)
        im.crop(wide).resize((600, 338), Image.LANCZOS).save(os.path.join(mfs.BASE, "output", "img", f"talk_wide_{k}.webp"), quality=88)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    make_faces()
    src, img, base_out = mfs.MOODS["down"]
    mfs.MOODS["down"] = (src, img, OUT)
    mfs.build("down")
    h = open(OUT, encoding="utf-8").read()
    h = h.replace("[떠 있는 일지 원] ", "[일지 인트로 모션] ", 1)
    h = h.replace("</head>", CSS + "</head>", 1)
    h = h.replace("</body>", JS % {"TALK": TALK, "FACE": FACE, "WIDE": WIDE} + "</body>", 1)
    open(OUT, "w", encoding="utf-8").write(h)
    print(OUT)


if __name__ == "__main__":
    main()
