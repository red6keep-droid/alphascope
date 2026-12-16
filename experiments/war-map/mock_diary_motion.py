"""만화로 보는 증시시황 — 펼친 화면 인트로 모션 시안 (목업).

mock_float_story(하락 편)를 그대로 만들고 모션만 더한다.
- 원을 누르면 펼쳐진 뒤, 스크롤해 화면에 들어온 순서대로 하나씩 나온다(앞 것이 끝나야 다음 것).
- 그림 = 가림막이 걷히며 등장 · 글 = 자리를 미리 잡아 둬서 글이 밀리지 않음.
- 마지막 한마디 = 캐릭터가 말하듯 흔들리고, 말풍선 안 낱말이 하나씩 나온다. 말하는 GIF 는 아직 없어
  자산 대장의 하락이-담담(course/chars/down_calm.webp)을 CSS 로 들썩이게 한 자리 채우기.
- 글을 누르면 그 칸을 바로 끝까지 보여 줌. 기기 설정이 `동작 줄이기`면 모션 없이 바로 다 보임.
- 글씨 = 낱말이 흐릿하다가 차례로 선명해짐(12-15 C안 확정 — 글자 쓰기 · 떠오름 · 한 줄씩 · 빛이 쓸고 감은 거둠).
- 그림 = 걷히며 나타난 뒤 7초 동안 천천히 줌아웃.
- 마지막 한마디 칸 = 배경 있는 얼굴 원 88(말풍선 = 펼친 칸 바탕보다 15% 어둡게 한 색에서 다시 15% 어둡게, 말하기 = 한 바퀴 → 1초 쉼 → 한 바퀴 → 2초 쉼 → … 되풀이), 시선은 말풍선 쪽(오른쪽), 테두리는 가만히(12-15 A안 확정 · 말할 때 테두리 빛은 뺌 — 흉상 64 · 글 폭 얼굴 띠는 거둠).
- 확인용: ?open=1 = 열자마자 펼침 · ?motion=0 = 모션 끔(지금 화면과 비교).
출력: output/mock_diary_motion.html (커밋 안 함). AI 0 · 네트워크 0.
"""
import json
import os
import sys

import mock_float_story as mfs

OUT = os.path.join(mfs.BASE, "output", "mock_diary_motion.html")
# 편마다 한마디 칸 얼굴: (멈춘 그림들, 말하는 움직이는 그림들, 말하는 캐릭터, 한 번 말하기 ms, 출력)
#   움직이는 그림 k 는 멈춘 그림 k 에서 시작해 멈춘 그림 k+1 에서 끝남 → 말할 때마다 번갈아 써서 이음매가 없음
#   기본 = 루프 첫 장면에서 얼굴만 자른 자리 채우기(움직임 없음, CSS 들썩임), 말하는 영상이 있으면 build_talk 가 바꿈
TALKS = {
    "down": (["img/talk_face_down.webp"], [], "하락이", 3000, OUT),
    "up": (["img/talk_up_still_a.webp", "img/talk_up_still_b.webp"], ["img/talk_up_a.webp", "img/talk_up_b.webp"], "상승이", 3000, os.path.join(mfs.BASE, "output", "mock_diary_motion_up.html")),
    "flat": (["img/talk_face_mid.webp"], [], "분석이", 3000, os.path.join(mfs.BASE, "output", "mock_diary_motion_flat.html")),
}
TALK_MOOD = {"down": "down", "up": "up", "mid": "flat"}   # 말하는 영상 캐릭터 → 편(분석이 = 보합 편)
MOOD_NAME = {"down": "하락", "up": "상승", "flat": "보합"}
Q_COLOR = {"up": "#FFC999", "down": "#7DD4FF", "flat": "#F6A4FA"}   # 점선 질문 칸 글씨 = 상승이 · 하락이 · 분석이 색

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
/* 한마디 칸 = 배경 있는 얼굴 클로즈업 원 88(시선은 말풍선 쪽 오른쪽), 테두리는 가만히 */
#mo-replay{position:fixed;left:10px;bottom:10px;z-index:50;padding:6px 10px;border:0;border-radius:14px;background:#333;color:#fff;font-size:12px;font-family:inherit;opacity:.85;}
#wf-diary .wf-say.sa-a{align-items:center;gap:12px;}
#wf-diary .sa-a .wf-who{width:88px;height:88px;border-radius:50%;overflow:hidden;box-shadow:0 0 0 2px #26365F;transform-origin:50% 50%;}
#wf-diary .sa-a .wf-who{position:relative;}
#wf-diary .sa-a .wf-who img{object-fit:cover;}
#wf-diary .sa-a .wf-who img.wf-mv{position:absolute;inset:0;opacity:0;}
#wf-diary .sa-a .wf-who.wf-talk:not(.wf-anim) img{animation:wf-bob .32s ease-in-out infinite;}   /* 움직이는 그림이 없을 때만 들썩임 */
@keyframes wf-bob{0%,100%{transform:scale(1.04) translateY(0);}50%{transform:scale(1.06) translateY(-2px);}}
#wf-diary .sa-a .wf-bub{border-radius:14px;}
#wf-diary .sa-a .wf-bub::before{content:"";position:absolute;left:-7px;top:50%;margin-top:-7px;border:7px solid transparent;border-left:0;border-right-color:__BUB__;}
#wf-diary .wf-q{color:__QC__;word-break:keep-all!important;overflow-wrap:break-word!important;}   /* 점선 질문 칸 = 그날 주인공 색 · 낱말 단위 줄바꿈(블로그 전체 글자 단위 규칙의 예외) */
#wf-diary.wf-mo .wf-q{opacity:0;transform:translateY(8px);}
#wf-diary.wf-mo .wf-q.wf-shown{opacity:1;transform:none;transition:opacity .4s,transform .4s;}
#wf-diary .wf-say{display:flex;align-items:flex-end;gap:10px;}
#wf-diary .wf-who{flex:none;width:64px;height:64px;transform-origin:50% 100%;}
#wf-diary .wf-who img{display:block;width:100%;height:100%;object-fit:contain;}
#wf-diary .wf-bub{position:relative;flex:1;padding:9px 13px;border-radius:14px 14px 14px 4px;background:__BUB__;color:#E5E9F2;}
#wf-diary .wf-bub small{display:block;font-size:14px;line-height:20px;color:#9AA6BD;}
/* 원 = 작게 흐릿하다가 커지며 선명해짐 · 말풍선 = 원 쪽에서 흐릿하게 밀려 나오며 선명해짐(글씨와 같은 흐림 → 선명 결) */
#wf-diary.wf-mo .wf-who{opacity:0;transform:scale(.6);filter:blur(6px);}
#wf-diary.wf-mo .wf-who.wf-shown{opacity:1;transform:none;filter:none;transition:opacity .5s ease,transform .6s cubic-bezier(.2,1.3,.4,1),filter .6s ease;}
#wf-diary.wf-mo .wf-bub{opacity:0;transform:translateX(-14px);filter:blur(6px);}
#wf-diary.wf-mo .wf-bub.wf-shown{opacity:1;transform:none;filter:none;transition:opacity .5s ease,transform .5s cubic-bezier(.2,.8,.2,1),filter .6s ease;}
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
  say.classList.add('sa-a');
  var STILLS=%(STILLS)s, ANIMS=%(ANIMS)s, ANIM=ANIMS.length>0, side=0, talking=false;
  var IDLE=%(IDLE)s;   // 가끔 행동하는 무한 루프 그림이 있으면 말하기 박자 없이 원이 나타난 뒤 그냥 이어 돎
  say.innerHTML='<span class="wf-who'+(ANIM||IDLE?' wf-anim':'')+'"><img src="'+STILLS[0]+'" alt="">'+(ANIM||IDLE?'<img class="wf-mv" alt="">':'')+'</span><span class="wf-bub"><small>'+who+'</small><span class="wf-line"></span></span>';
  var lineEl=say.querySelector('.wf-line'), whoEl=say.querySelector('.wf-who'), whoImg=whoEl.querySelector('img'), mvImg=whoEl.querySelector('.wf-mv');
  // 말하기 = 움직이는 그림 한 바퀴(LOOP). 첫 말은 낱말이 다 나와도 그 바퀴를 끝까지 돌고 멈춤 → 1초 쉬고 다시 한 바퀴 → 2초 쉬고 다시 … (말풍선은 그대로)
  var LOOP=%(LOOP)d, PAUSES=[1000,2000], cyc=0, talkAt=0, blobs=[], burl='', nth=0;
  ANIMS.forEach(function(u,k){ fetch(u).then(function(r){ return r.blob(); }).then(function(b){ blobs[k]=b; }).catch(function(){}); });   // 펼칠 때 미리 받아 둠
  STILLS.forEach(function(u){ var i=new Image(); i.src=u; });
  function fresh(k){   // 같은 주소를 다시 넣으면 움직임이 처음부터 안 도는 브라우저가 있어 말할 때마다 새 주소로
    if(burl) URL.revokeObjectURL(burl);
    burl = blobs[k] ? URL.createObjectURL(blobs[k]) : '';
    return burl || (ANIMS[k]+'?n='+(++nth));
  }
  var idleBlob=null; if(IDLE) fetch(IDLE).then(function(r){ return r.blob(); }).then(function(b){ idleBlob=b; }).catch(function(){});
  function idle(on){ if(!IDLE) return;
    if(on){ if(mvImg.dataset.on) return; mvImg.dataset.on=1; mvImg.onload=function(){ mvImg.style.opacity=1; }; mvImg.src=idleBlob?URL.createObjectURL(idleBlob):IDLE; }
    else { delete mvImg.dataset.on; mvImg.style.opacity=0; mvImg.removeAttribute('src'); } }
  function talk(on){   // 말하기 = 움직이는 그림(side) 한 번, 끝나면 다음 멈춘 그림으로
    if(IDLE) return;
    whoEl.classList.toggle('wf-talk', !!on);
    // 그림을 바꿔 끼우는 순간 비지 않게 두 겹: 아래 멈춘 그림은 그대로 두고, 위 움직이는 그림은 다 받은 뒤에 보이고 · 멈출 땐 아래를 먼저 바꾼 뒤 숨김
    if(on){ talkAt=Date.now(); talking=true; if(ANIM){ mvImg.onload=function(){ mvImg.style.opacity=1; }; mvImg.src=fresh(side); } return; }
    if(talking && ANIM) side=(side+1)%%STILLS.length;
    talking=false;
    if(ANIM){ mvImg.onload=null; whoImg.src=STILLS[side]; var hide=function(){ if(!talking) mvImg.style.opacity=0; }; if(whoImg.decode) whoImg.decode().then(hide,hide); T(hide,150); }   // 늦어도 0.15초 뒤엔 숨김
  }
  function finishLoop(cb){ if(IDLE){ cb(); return; } var e=Date.now()-talkAt; T(function(){ talk(0); cb(); }, LOOP - (e %% LOOP)); }   // 바퀴 끝 = 첫 장면이라 멈출 때 튀지 않음
  function cycle(){ if(IDLE) return; T(function(){ talk(1); T(function(){ talk(0); cycle(); }, LOOP); }, PAUSES[cyc++ %% PAUSES.length]); }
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
      var bubEl=say.querySelector('.wf-bub');
      st2.run=function(done){ whoEl.classList.add('wf-shown'); idle(1); T(function(){ bubEl.classList.add('wf-shown'); },300);   // 원 → 말풍선 → 말
        T(function(){ talk(1); var i=0;
          (function next(){ if(st2.stop) return;
            if(i>=ws.length){ finishLoop(function(){ done(); cycle(); }); return; }
            var w=ws[i++]; w.classList.add('wf-on');
            T(next, 170 + w.textContent.length*35 + (/[.,?!]$/.test(w.textContent)?260:0));   // 긴 낱말 · 문장 끝은 조금 쉼
          })(); },750); };
      st2.end=function(){ st2.stop=true; whoEl.classList.add('wf-shown'); idle(1); bubEl.classList.add('wf-shown'); talk(0); cyc=0; cycle(); ws.forEach(function(w){ w.classList.add('wf-on'); }); };
      steps.push(st2);
    }
  });
  var cur=0, busy=false, seen=new Set();
  function pump(){   // 앞 것이 끝났고 다음 것이 화면에 들어와 있으면 시작
    if(busy||cur>=steps.length||!diary.classList.contains('wf-on')) return;
    var s=steps[cur];
    if(!seen.has(s.el) && s.el.getBoundingClientRect().top < innerHeight*0.82) seen.add(s.el);   // 빠르게 스크롤해 이미 지나간 칸도 본 것으로(안 그러면 거기서 멈춤)
    if(!seen.has(s.el)) return;
    busy=true; s.run(function(){ s.finished=true; busy=false; cur++; pump(); });
  }
  var io=new IntersectionObserver(function(es){ es.forEach(function(e){ if(e.isIntersecting) seen.add(e.target); }); pump(); }, {threshold:0, rootMargin:'0px 0px -18%% 0px'});
  steps.forEach(function(s){ io.observe(s.el); });
  window.addEventListener('scroll', function(){ pump(); }, {passive:true});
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
    talk(0); idle(0); side=0; cyc=0; if(ANIM){ whoImg.src=STILLS[0]; mvImg.style.opacity=0; } steps.forEach(function(s){ s.stop=false; io.unobserve(s.el); io.observe(s.el); }); }
  new MutationObserver(function(){ if(diary.classList.contains('wf-on')) T(pump,450); else reset(); }).observe(diary,{attributes:true,attributeFilter:['class']});
  if(q.get('end')) setTimeout(function(){ steps.forEach(function(x){ x.end(); }); cur=steps.length; if(q.get('talk')) talk(1); },1200);   // 확인용: ?end=1 = 바로 끝 화면(?talk=1 = 말하는 중 모습)
  var rb=document.createElement('button'); rb.id='mo-replay'; rb.type='button'; rb.textContent='목업 확인용 · 모션 다시 보기';
  rb.addEventListener('click', function(){ location.search='?open=1'; });
  document.body.appendChild(rb);
})();
</script>
"""


def make_faces():
    """한마디 칸 자리 채우기 = 루프 첫 장면(640×360)에서 얼굴 원을 자름. 말하는 GIF 를 받으면 바꿈."""
    from PIL import Image
    crops = {"down": (200, 75, 350, 225), "up": (225, 65, 375, 215), "mid": (215, 75, 385, 245)}
    for k, face in crops.items():
        im = Image.open(os.path.join(mfs.BASE, "cells", "src", f"loop_{k}_b.png")).convert("RGB")
        im.crop(face).resize((264, 264), Image.LANCZOS).save(os.path.join(mfs.BASE, "output", "img", f"talk_face_{k}.webp"), quality=88)


# 말하는 영상(사용자가 만든 640×360 · 30장 GIF, 로컬 cells/src/ 만 · 커밋 안 함) → 한마디 칸 원 그림
#   key: (원본, 얼굴 둘레 정사각형, 마지막 장)
#   상승 3차 = 0 ~ 5장 가만히 → 기울고 끄덕임 → 22장부터 고개 멈춤 · 25장부터 입 다묾(첫 장면보다 오른쪽 22px) → 0 ~ 26장
#   하락 = 얼굴이 화면을 거의 채움(세로 전체 360 정사각형으로 자름) · 0 ~ 10장 가만히 → 말 · 깜빡임 → 28장부터 느려짐(29장 입 다묾) → 0 ~ 29장
#   두 끝 모두 멈춘(느린) 장면이라 a = 앞으로 · b = 거꾸로를 말할 때마다 번갈아(멈춘 그림 a = 첫 장 · b = 마지막 장) → 이음매 없음.
TALK_SRC = {
    "up": ("talk_up_src.gif", (135, 0, 495, 360), 26),   # 12-15 얼굴이 커서 330 → 세로 전체 360(더 작게는 원본을 넓게 다시 뽑아야 함)
    "down": ("talk_down_src.gif", (235, 0, 595, 360), 29),
}


def build_talk(key):
    """264 애니메이션 WebP 80 두 개(talk_{key}_a/b) + 멈춘 그림 둘, 한 번만 돎. 원본이 없으면 None."""
    from PIL import Image, ImageSequence
    import numpy as np
    name, box, last = TALK_SRC[key]
    src = os.path.join(mfs.BASE, "cells", "src", name)
    if not os.path.exists(src):
        return None
    fr = [f.convert("RGB").crop(box).resize((264, 264), Image.LANCZOS) for f in ImageSequence.Iterator(Image.open(src))]
    base = fr[:last + 1]
    # 1초 10장이라 크게 움직이는 장(앞 장과 차이 > 7)은 툭 끊겨 보임 → 그 사이에 섞은 장을 하나 넣어 0.05초씩
    seq, dur = [base[0]], [100]
    for i in range(1, len(base)):
        step = np.abs(np.asarray(base[i], dtype=float) - np.asarray(base[i - 1], dtype=float)).mean()
        if step > 7:
            seq += [Image.blend(base[i - 1], base[i], 0.5), base[i]]
            dur += [50, 50]
        else:
            seq.append(base[i])
            dur.append(100)
    img = os.path.join(mfs.BASE, "output", "img")
    for ab, sq, du in (("a", seq, dur), ("b", seq[::-1], dur[::-1])):
        sq[0].save(os.path.join(img, f"talk_{key}_{ab}.webp"), save_all=True, append_images=sq[1:], duration=du, loop=1, quality=80, method=6)
    seq[0].save(os.path.join(img, f"talk_{key}_still_a.webp"), quality=85)
    seq[-1].save(os.path.join(img, f"talk_{key}_still_b.webp"), quality=85)
    return sum(dur)


# 가끔 행동하는 루프(4차, 사용자가 만든 640×360 · 30장 · 1초 10장 GIF — 5초를 청했으나 3초로 옴, 끝이 첫 장면과 다름)
#   → 고른 구간을 앞으로 · 거꾸로 이어 붙여 하나의 무한 루프로(이음매 없음), 두 끝(가만히 있는 장면)은 조금 더 머묾.
#   key: (원본, 얼굴 둘레 정사각형, 첫 장, 마지막 장)
#   분석이 = 0 ~ 9장 가만히 → 오른쪽으로 갸웃 → 23 ~ 26장 부리 벙긋 → 29장(기운 채 끝남)
#   상승이 = 3판 · 0 ~ 12장 가만히 → 13장 깜빡 → 오른쪽 위로 올려다봄, 16장부터 불꽃이 부풀고 18장부터 떨어져 나가 15장까지만
#   하락이 = 2판(귀 흔들림 줄임 · 바람 없음) · 0 ~ 6장 가만히 → 7 ~ 16장 오른쪽 아래를 내려다봄 → 18 ~ 19장 깜빡 → 20장부터 첫 자세 쪽으로
IDLE_SRC = {
    "mid": ("idle_mid_src.gif", (138, 0, 498, 360), 0, 29),
    "up": ("idle_up_src.gif", (138, 0, 498, 360), 0, 15),
    "down": ("idle_down_src.gif", (120, 0, 480, 360), 0, 29),
}
IDLE_HOLD = (1500, 600)   # 첫 장(가만히) · 마지막 장에서 더 머무는 ms


def build_idle(key):
    """176(원 88 의 2배) · 화질 70 무한 루프 애니메이션 WebP 하나(idle_{key}) + 첫 장 멈춘 그림. 원본이 없으면 None."""
    from PIL import Image, ImageSequence
    import numpy as np
    name, box, first, last = IDLE_SRC[key]
    src = os.path.join(mfs.BASE, "cells", "src", name)
    done = os.path.join(mfs.BASE, "output", "img", f"idle_{key}.webp")
    if not os.path.exists(src):   # 원본은 로컬에만 — 다른 PC 는 커밋된 루프 그림을 그대로 씀
        return 1 if os.path.exists(done) else None
    from PIL import ImageDraw
    mask = Image.new("L", (176, 176), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 175, 175), fill=255)   # 원 밖 귀퉁이는 화면에 안 보임 → 한 색으로
    black = Image.new("RGB", (176, 176), (0, 0, 0))
    fr = [Image.composite(f.convert("RGB").crop(box).resize((176, 176), Image.LANCZOS), black, mask) for f in ImageSequence.Iterator(Image.open(src))]
    base = fr[first:last + 1]
    seq, dur = [base[0]], [IDLE_HOLD[0]]
    for i in range(1, len(base)):   # 크게 움직이는 장(앞 장과 차이 > 7)은 섞은 장을 넣어 0.05초씩
        step = np.abs(np.asarray(base[i], dtype=float) - np.asarray(base[i - 1], dtype=float)).mean()
        if step > 7:
            seq += [Image.blend(base[i - 1], base[i], 0.5), base[i]]
            dur += [50, 50]
        else:
            seq.append(base[i])
            dur.append(100)
    dur[-1] = IDLE_HOLD[1]
    back_seq, back_dur = seq[-2:0:-1], dur[-2:0:-1]   # 두 끝은 겹치지 않게 빼고 거꾸로
    img = os.path.join(mfs.BASE, "output", "img")
    allseq, alldur = seq + back_seq, dur + back_dur
    allseq[0].save(os.path.join(img, f"idle_{key}.webp"), save_all=True, append_images=allseq[1:], duration=alldur, loop=0, quality=70, method=6)   # 264 · 80 이면 하락이 약 600KB(억새 바탕이 통째로 흔들림)
    seq[0].save(os.path.join(img, f"idle_{key}_still.webp"), quality=85)
    return sum(alldur)


def darker(hexc, r):
    """#RRGGBB 를 r 만큼 어둡게(각 색 × (1 - r))."""
    c = [int(hexc[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(v * (1 - r)):02X}" for v in c)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    make_faces()
    for key in TALK_SRC:
        ms = build_talk(key)
        if ms:   # 원본이 있으면 움직이는 그림으로, 한 번 말하기 = 그림 길이
            mood = TALK_MOOD[key]
            TALKS[mood] = ([f"img/talk_{key}_still_a.webp", f"img/talk_{key}_still_b.webp"], [f"img/talk_{key}_a.webp", f"img/talk_{key}_b.webp"]) + TALKS[mood][2:3] + (ms,) + TALKS[mood][4:]
    idle = {}
    for key in IDLE_SRC:   # 가끔 행동하는 루프가 있으면 말하기 판 대신 이것(원이 나타나면 그냥 이어 돎)
        ms = build_idle(key)
        if ms:
            mood = TALK_MOOD[key]
            idle[mood] = f"img/idle_{key}.webp"
            TALKS[mood] = ([f"img/idle_{key}_still.webp"], []) + TALKS[mood][2:3] + (ms,) + TALKS[mood][4:]
            print(key, "루프", os.path.getsize(os.path.join(mfs.BASE, "output", "img", f"idle_{key}.webp")) // 1024, "KB")
    base_diary = mfs.DIARY
    for mood, (stills, anims, who, loop_ms, out) in TALKS.items():
        src, img, _ = mfs.MOODS[mood]
        mfs.MOODS[mood] = (src, img, out)
        mfs.DIARY = dict(base_diary, who=who)   # 일지 글은 하락 편 자리 채우기 그대로, 한마디 캐릭터만 그 편 주인공
        mfs.build(mood)
        h = open(out, encoding="utf-8").read()
        h = h.replace("[떠 있는 일지 원] ", "[일지 인트로 모션 · " + MOOD_NAME[mood] + "] ", 1)
        css = CSS
        for old, new in zip(mfs.NAVY, mfs.PANEL[mood]):
            css = css.replace(old, new)
        css = css.replace("__QC__", Q_COLOR[mood])
        css = css.replace("__BUB__", darker(darker(mfs.PANEL[mood][0], 0.15), 0.15))   # 말풍선 = 펼친 칸 바탕보다 15% 어둡게 한 색에서 다시 15% 어둡게
        h = h.replace("</head>", css + "</head>", 1)
        h = h.replace("</body>", JS % {"STILLS": json.dumps(stills), "ANIMS": json.dumps(anims), "LOOP": loop_ms, "IDLE": json.dumps(idle.get(mood, ""))} + "</body>", 1)
        open(out, "w", encoding="utf-8").write(h)
        print(out)


if __name__ == "__main__":
    main()
