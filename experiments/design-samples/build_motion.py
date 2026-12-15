"""그래프 등장 모션 시안 — 화면을 내려 그래프가 보일 때 한 번 움직이는 모양을 유형마다 본다.

    python experiments/design-samples/build_motion.py     # output/mock_graph_motion.html

그래프는 build_graphs.py 의 유형 샘플(지금 공용 함수가 그린 것 그대로)을 쓴다 — 그래프 HTML 은 건드리지 않고,
아래 스크립트가 막대 · 선 · 점을 찾아 클래스만 붙인다. 움직임은 CSS 전환(transform · opacity · stroke-dashoffset · clip-path)뿐이다.
"""
import os

import build_graphs as G

OUT = os.path.join(G.HERE, "output", "mock_graph_motion.html")

# 유형 키 → (모션 종류, 모션 설명)
MOTION = {
    "col": ("col", "막대가 0 기준선에서 자랍니다(왼쪽부터 차례로). 숫자는 막대가 다 자랄 즈음 나타납니다."),
    "sparse": ("line", "선이 왼쪽에서 오른쪽으로 그려지고, 점 · 숫자는 선이 지나갈 때 나타납니다."),
    "dense": ("line", "선이 왼쪽에서 오른쪽으로 그려지고, 끝 점 · 끝 값은 마지막에 나타납니다."),
    "tabs": ("lineonly", "선만 그려집니다. 숫자는 버튼을 눌러야 보이는 그래프라 그대로 둡니다."),
    "band": ("line", "기준선은 그대로 있고, 주인공 선만 그려집니다."),
    "range": ("gauge", "말풍선 · 점이 왼쪽 끝에서 제자리로 미끄러지고, 색 채움이 같이 늘어납니다."),
    "zone": ("gauge", "말풍선 · 점이 왼쪽 끝에서 제자리로 미끄러집니다. 세 칸 막대는 그대로 있습니다."),
    "track": ("track", "막대가 왼쪽에서 오른쪽으로 펼쳐집니다."),
    "rowbar": ("hbar", "줄마다 막대가 왼쪽에서 자랍니다(위 줄부터 차례로)."),
    "thinbar": ("hbar", "막대가 왼쪽에서 자랍니다(위 줄부터 차례로)."),
    "arc": ("arc", "바늘이 반대쪽 끝에서 출발합니다 — 하락이면 강한 상승 끝에서 내려오고, 상승이면 강한 하락 끝에서 올라갑니다."),
}

CSS = """
:root{--d:900ms;--ease:cubic-bezier(.22,.9,.3,1);}
body{margin:0;background:#F1F5F9;font-family:-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Noto Sans KR','Malgun Gothic',sans-serif;color:#111;}
header{max-width:420px;margin:0 auto;padding:20px 16px 4px;}
h1{font-size:22px;line-height:30px;margin:0 0 6px;} header p{margin:0 0 6px;font-size:14px;line-height:22px;color:#4B5563;}
.bar{position:sticky;top:0;z-index:9;background:#F1F5F9;border-bottom:1px solid #E2E8F0;}
.bar>div{max-width:420px;margin:0 auto;padding:8px 16px;display:flex;flex-wrap:wrap;gap:6px;align-items:center;}
.bar b{font-size:13px;line-height:20px;color:#6B7280;font-weight:600;flex:0 0 36px;}
.bar button,.re{font:inherit;font-size:13px;line-height:20px;padding:4px 10px;border:1px solid #CBD5E1;border-radius:8px;background:#fff;color:#111;cursor:pointer;}
.bar button.on{background:#3D4045;border-color:#3D4045;color:#fff;font-weight:700;}
main{max-width:420px;margin:0 auto;padding:8px 16px 60vh;}
h2{font-size:18px;line-height:26px;margin:28px 0 10px;}
article.g{background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:14px;margin:0 0 20px;}
h3{font-size:16px;line-height:24px;margin:0 0 4px;display:flex;justify-content:space-between;align-items:center;gap:8px;}
.how{margin:0 0 12px;font-size:13px;line-height:20px;color:#374151;}
.frame{width:312px;max-width:100%;margin:0 auto;padding:0 5px;box-sizing:border-box;font-size:16px;line-height:24px;}
.re{flex:none;font-weight:400;}

/* 종류별 모션 · 0.9초(확정). .mo = 준비(숨김), .in = 화면에 들어옴 */
body[data-mode="a"] .mo .m-up,body[data-mode="a"] .mo .m-dn{transform:scaleY(0);}
body[data-mode="a"] .m-up{transform-origin:50% 100%;} body[data-mode="a"] .m-dn{transform-origin:50% 0;}
body[data-mode="a"] .mo.in .m-up,body[data-mode="a"] .mo.in .m-dn{transform:none;transition:transform var(--d) var(--ease) var(--t,0ms);}
body[data-mode="a"] .mo .m-lbl{opacity:0;}
body[data-mode="a"] .mo.in .m-lbl{opacity:1;transition:opacity 200ms linear calc(var(--t,0ms) + var(--d)*.6);}
body[data-mode="a"] .mo .m-line{stroke-dasharray:var(--len);stroke-dashoffset:var(--off);}
body[data-mode="a"] .mo.in .m-line{stroke-dashoffset:0;transition:stroke-dashoffset calc(var(--d)*1.5) ease-out;}
body[data-mode="a"] .mo .m-dot{opacity:0;}
body[data-mode="a"] .mo.in .m-dot{opacity:1;transition:opacity 160ms linear calc(var(--f,1)*var(--d)*1.35);}
body[data-mode="a"] .mo .m-slide{translate:var(--dx) 0;}
body[data-mode="a"] .mo.in .m-slide{translate:0 0;transition:translate calc(var(--d)*1.2) var(--ease);}
body[data-mode="a"] .mo .m-fill{transform:scaleX(0);transform-origin:0 50%;}
body[data-mode="a"] .mo.in .m-fill{transform:none;transition:transform calc(var(--d)*1.2) var(--ease) var(--t,0ms);}
body[data-mode="a"] .mo .m-wipe{clip-path:inset(0 100% 0 0 round 6px);}
body[data-mode="a"] .mo.in .m-wipe{clip-path:inset(0 0 0 0 round 6px);transition:clip-path calc(var(--d)*1.2) var(--ease);}
body[data-mode="a"] .m-needle{transform-box:view-box;transform-origin:var(--ox) var(--oy);}
body[data-mode="a"] .mo .m-needle{transform:rotate(var(--rot));}
body[data-mode="a"] .mo.in .m-needle{transform:rotate(0deg);transition:transform calc(var(--d)*1.4) cubic-bezier(.3,1.25,.5,1);}
"""

JS = r"""
(function(){
  var frames=[].slice.call(document.querySelectorAll('.frame'));
  function st(el){return el.getAttribute('style')||'';}
  function lenAtX(p,x,len){var lo=0,hi=len;for(var i=0;i<18;i++){var m=(lo+hi)/2;if(p.getPointAtLength(m).x<x)lo=m;else hi=m;}return lo;}
  function tag(f){
    var k=f.dataset.kind;
    if(k==='col'){
      var bars=[],lbls=[];
      [].forEach.call(f.querySelectorAll('span[style*="left:calc("]'),function(e){
        var s=st(e);
        if(/background:#/.test(s)&&/border-radius:3px 3px 0 0/.test(s)){e.classList.add('m-up');bars.push(e);}
        else if(/background:#/.test(s)&&/border-radius:0 0 3px 3px/.test(s)){e.classList.add('m-dn');bars.push(e);}
        else if(/text-align:center/.test(s)){e.classList.add('m-lbl');lbls.push(e);}
      });
      bars.forEach(function(e,i){e.style.setProperty('--t',Math.round(i/bars.length*240)+'ms');});
      lbls.forEach(function(e,i){e.style.setProperty('--t',Math.round(i/lbls.length*240)+'ms');});
    }
    if(k==='line'||k==='lineonly'){
      [].forEach.call(f.querySelectorAll('svg[viewBox]'),function(svg){
        var w=svg.viewBox.baseVal.width,sc=svg.closest('[data-lscroll]');
        var x0=sc?Math.max(0,sc.getBoundingClientRect().left-svg.getBoundingClientRect().left):0;   // 넘겨 보기 그래프 = 보이는 구간부터 그린다
        var grid=0;[].forEach.call(svg.querySelectorAll('line'),function(l){if(l.getAttribute('x1')==='0')grid=Math.max(grid,+l.getAttribute('y1'));});
        [].forEach.call(svg.querySelectorAll('polyline,path[fill="none"]'),function(p){
          var pts=p.getAttribute('points');
          if(pts){var ys=pts.trim().split(/\s+/).map(function(q){return q.split(',')[1];});if(ys.every(function(y){return y===ys[0];}))return;}   // 평평한 기준선 = 그대로
          var len=p.getTotalLength();if(!len)return;
          p.classList.add('m-line');p.style.setProperty('--len',len.toFixed(1));p.style.setProperty('--off',(len-lenAtX(p,x0,len)).toFixed(1));
        });
        if(k==='lineonly')return;
        [].forEach.call(svg.querySelectorAll('circle,text'),function(e){
          var x=+(e.getAttribute('cx')||e.getAttribute('x')),y=+(e.getAttribute('cy')||e.getAttribute('y'));
          if(e.tagName==='text'&&grid&&y>grid+4)return;   // 가로축 이름 = 그대로
          if(x<=x0)return;
          e.classList.add('m-dot');e.style.setProperty('--f',((x-x0)/(w-x0)).toFixed(3));
        });
      });
    }
    if(k==='gauge'){
      [].forEach.call(f.querySelectorAll('[data-range-gauge] span[style*="left:clamp("]'),function(e){
        var round=/border-radius:50%/.test(st(e))||/border-top:6px/.test(st(e));
        e.classList.add('m-slide');e.style.setProperty('--dx',-(e.offsetLeft-(round?14:0))+'px');
      });
      [].forEach.call(f.querySelectorAll('[data-range-gauge] span[style*="width:clamp("]'),function(e){e.classList.add('m-fill');});
    }
    if(k==='track'){
      [].forEach.call(f.querySelectorAll('span[style*="height:24px"][style*="overflow:hidden"]'),function(e){e.classList.add('m-wipe');});
    }
    if(k==='hbar'){
      var fills=f.querySelectorAll('span[style*="height:100%"][style*="width:"]');
      [].forEach.call(fills,function(e,i){e.classList.add('m-fill');e.style.setProperty('--t',i*70+'ms');});
    }
    if(k==='arc'){
      var n=f.querySelector('svg line[stroke="#111"]');
      if(n){var x1=+n.getAttribute('x1'),y1=+n.getAttribute('y1'),a=Math.atan2(+n.getAttribute('y2')-y1,+n.getAttribute('x2')-x1)*180/Math.PI;
        n.classList.add('m-needle');n.style.setProperty('--ox',x1+'px');n.style.setProperty('--oy',y1+'px');n.style.setProperty('--rot',((a<-90?0:-180)-a)+'deg');}   // 하락 쪽 바늘 = 강한 상승 끝에서, 상승 쪽 바늘 = 강한 하락 끝에서 출발
    }
    f.classList.add('mo');
  }
  frames.forEach(tag);
  var io;
  function watch(){   // 한 번 등장하면 관찰을 끊는다 — 다시 올라갔다 내려와도 움직이지 않음
    if(io)io.disconnect();
    io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target);}});},{threshold:0.4});
    frames.forEach(function(f){f.classList.remove('in');});
    void document.body.offsetWidth;
    frames.forEach(function(f){io.observe(f);});
  }
  watch();
  document.addEventListener('click',function(ev){
    var b=ev.target.closest('button');if(!b)return;
    if(b.dataset.mode){document.body.dataset.mode=b.dataset.mode;}
    else if(b.classList.contains('re')){var f=b.closest('article').querySelector('.frame');f.classList.remove('in');void f.offsetWidth;f.classList.add('in');return;}
    else if(b.dataset.all===undefined)return;
    if(b.parentNode.dataset.group){[].forEach.call(b.parentNode.querySelectorAll('button'),function(x){x.classList.toggle('on',x===b);});}
    watch();
  });
})();
"""


def render():
    items = G.collect()
    made = G.samples()
    groups = {}
    for key, grp, name, _why, _where, (how, *arg) in G.TYPES:
        if how == "call":
            html = made[arg[0]]
        else:
            kind, needle = arg
            cand = [it for it in items if it["kind"] == kind and needle in it["title"]]
            html = cand[0]["html"] if cand else ""
        kind, text = MOTION[key]
        groups.setdefault(grp, []).append(
            f'<article class="g"><h3>{G.esc(name)}<button class="re">다시 보기</button></h3><p class="how">{G.esc(text)}</p>'
            f'<div class="frame" data-kind="{kind}">{html}</div></article>')
    small = [it for it in items if it["kind"] == "arc" and "작은 반원" in it["title"]]   # 상승 쪽 바늘 예시
    if small:
        groups["기타"].append(f'<article class="g"><h3>반원 게이지 (작은 것 · 상승)<button class="re">다시 보기</button></h3>'
                              f'<p class="how">{G.esc(MOTION["arc"][1])}</p><div class="frame" data-kind="arc">{small[0]["html"]}</div></article>')
    body = "".join(f'<h2>{G.esc(g)}</h2>{"".join(v)}' for g, v in groups.items())
    head = ('<header><h1>그래프 등장 모션</h1>'
            '<p>화면을 내려 그래프가 보일 때 한 번만 움직입니다. 다시 올라갔다 내려와도 움직이지 않습니다. 다시 보려면 카드의 <b>다시 보기</b> 또는 <b>처음부터</b>를 누르세요.</p>'
            '<p>그래프는 지금 쓰는 유형 11가지 그대로입니다. 봉차트는 스스로 그리는 차트라 뺐습니다.</p></header>')
    bar = ('<div class="bar"><div data-group="1"><b>모션</b><button class="on" data-mode="a">확정 — 종류별 · 0.9초</button>'
           '<button data-mode="none">지금 (모션 없음)</button><button data-all="1" style="margin-left:auto;">처음부터</button></div></div>')
    return ('<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>그래프 등장 모션</title><style>{CSS}</style></head><body data-mode="a">{head}{bar}<main>{body}</main>'
            f'<script>{JS}</script></body></html>')


if __name__ == "__main__":
    open(OUT, "w", encoding="utf-8").write(render())
    print(OUT)
