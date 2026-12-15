"""만화로 보는 증시시황 — 펼친 화면 인트로 모션 시안 (목업).

mock_float_story(하락 편)를 그대로 만들고 모션만 더한다.
- 원을 누르면 펼쳐진 뒤, 스크롤해 화면에 들어온 순서대로 하나씩 나온다(앞 것이 끝나야 다음 것).
- 그림 = 아래에서 위로 걷히며(가림막) 살짝 줄어드는 등장. 글 = 한 글자씩 쓰이는 모션(자리는 미리 잡아 둬서 글이 밀리지 않음).
- 마지막 한마디 = 캐릭터가 말하듯 흔들리고, 말풍선 안 낱말이 하나씩 나온다. 말하는 GIF 는 아직 없어
  자산 대장의 하락이-담담(course/chars/down_calm.webp)을 CSS 로 들썩이게 한 자리 채우기.
- 글을 누르면 그 칸을 바로 끝까지 보여 줌. 기기 설정이 `동작 줄이기`면 모션 없이 바로 다 보임.
- 확인용: ?open=1 = 열자마자 펼침 · ?motion=0 = 모션 끔(지금 화면과 비교).
출력: output/mock_diary_motion.html (커밋 안 함). AI 0 · 네트워크 0.
"""
import json
import os
import sys

import mock_float_story as mfs

OUT = os.path.join(mfs.BASE, "output", "mock_diary_motion.html")
TALK = "../../course/chars/down_calm.webp"

CSS = """
<style>
#wf-diary.wf-mo .wf-banner{opacity:0;transform:translateY(14px) scale(.96);}
#wf-diary.wf-mo .wf-banner.wf-shown{opacity:1;transform:none;transition:opacity .6s ease,transform .7s cubic-bezier(.2,.8,.2,1);}
#wf-diary.wf-mo figure{position:relative;overflow:hidden;border-radius:8px;}
#wf-diary.wf-mo figure img{transform:scale(1.12);filter:brightness(.6);}
#wf-diary.wf-mo figure::after{content:"";position:absolute;inset:0;background:#0F1626;transform-origin:top;}
#wf-diary.wf-mo figure.wf-shown img{transform:none;filter:none;transition:transform 1.4s cubic-bezier(.2,.8,.2,1),filter 1.2s ease;}
#wf-diary.wf-mo figure.wf-shown::after{transform:scaleY(0);transition:transform .8s cubic-bezier(.7,0,.2,1);}
#wf-diary.wf-mo .wf-c{opacity:0;}
#wf-diary.wf-mo .wf-c.wf-on{opacity:1;transition:opacity .12s;}
#wf-diary .wf-caret{display:inline-block;width:2px;height:.9em;margin-left:1px;vertical-align:-.08em;background:#fff;animation:wf-blink .6s steps(1) infinite;}
@keyframes wf-blink{50%{opacity:0;}}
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
#mo-replay{position:fixed;left:10px;bottom:10px;z-index:50;padding:6px 10px;border:0;border-radius:14px;background:#333;color:#fff;font-size:12px;font-family:inherit;opacity:.85;}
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
  say.innerHTML='<span class="wf-who"><img src="%(TALK)s" alt=""></span><span class="wf-bub"><small>'+who+'</small><span class="wf-line"></span></span>';
  var lineEl=say.querySelector('.wf-line'), whoEl=say.querySelector('.wf-who');
  line.split(' ').forEach(function(w,i){ if(i) lineEl.appendChild(document.createTextNode(' ')); var s=document.createElement('span'); s.className='wf-w'; s.textContent=w; lineEl.appendChild(s); });
  if(!MOTION) return;
  diary.classList.add('wf-mo');
  // 글자를 한 글자씩 감쌈(굵게 b 안쪽도). 자리는 그대로라 글이 밀리지 않음
  function wrap(el){
    var out=[];
    (function walk(n){
      Array.prototype.slice.call(n.childNodes).forEach(function(c){
        if(c.nodeType===3){ var f=document.createDocumentFragment();
          Array.from(c.textContent).forEach(function(ch){ var s=document.createElement('span'); s.className='wf-c'; s.textContent=ch; f.appendChild(s); out.push(s); });
          n.replaceChild(f,c);
        } else if(c.nodeType===1) walk(c);
      });
    })(el);
    return out;
  }
  var steps=[], timers=[];
  function T(fn,ms){ timers.push(setTimeout(fn,ms)); }
  Array.prototype.forEach.call(diary.querySelector('.wf-in').children, function(el){
    if(el.classList.contains('wf-banner')) steps.push({el:el, run:function(done){ el.classList.add('wf-shown'); T(done,500); }, end:function(){ el.classList.add('wf-shown'); }});
    else if(el.tagName==='FIGURE') steps.push({el:el, run:function(done){ el.classList.add('wf-shown'); T(done,700); }, end:function(){ el.classList.add('wf-shown'); }});
    else if(el.tagName==='H3'||el.tagName==='H4'||(el.tagName==='P'&&!el.classList.contains('wf-say'))){
      var cs=wrap(el), caret=document.createElement('span'); caret.className='wf-caret';
      var head=el.tagName!=='P', ms=head?45:22;   // 제목은 천천히, 본문은 빠르게
      var st={el:el, i:0, stop:false};
      st.run=function(done){ st.done=done; (function next(){
          if(st.stop) return;
          if(st.i>=cs.length){ caret.remove(); done(); return; }
          var c=cs[st.i++]; c.classList.add('wf-on'); c.after(caret);
          T(next, /[.,?!]/.test(c.textContent)? ms*6 : ms);
        })(); };
      st.end=function(){ st.stop=true; cs.forEach(function(c){ c.classList.add('wf-on'); }); caret.remove(); };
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
    diary.querySelectorAll('.wf-shown,.wf-on.wf-c,.wf-on.wf-w').forEach(function(x){ x.classList.remove('wf-shown'); if(x.classList.contains('wf-c')||x.classList.contains('wf-w')) x.classList.remove('wf-on'); });
    whoEl.classList.remove('wf-talk'); steps.forEach(function(s){ s.stop=false; if('i' in s) s.i=0; io.unobserve(s.el); io.observe(s.el); }); }
  new MutationObserver(function(){ if(diary.classList.contains('wf-on')) T(pump,450); else reset(); }).observe(diary,{attributes:true,attributeFilter:['class']});
  var rb=document.createElement('button'); rb.id='mo-replay'; rb.type='button'; rb.textContent='목업 확인용 · 모션 다시 보기';
  rb.addEventListener('click', function(){ reset(); window.scrollTo(0,0); if(!diary.classList.contains('wf-on')) document.getElementById('wf-btn').click(); else T(pump,300); });
  document.body.appendChild(rb);
})();
</script>
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    src, img, base_out = mfs.MOODS["down"]
    mfs.MOODS["down"] = (src, img, OUT)
    mfs.build("down")
    h = open(OUT, encoding="utf-8").read()
    h = h.replace("[떠 있는 일지 원] ", "[일지 인트로 모션] ", 1)
    h = h.replace("</head>", CSS + "</head>", 1)
    h = h.replace("</body>", JS % {"TALK": TALK} + "</body>", 1)
    open(OUT, "w", encoding="utf-8").write(h)
    print(OUT)


if __name__ == "__main__":
    main()
