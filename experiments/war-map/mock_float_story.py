"""증시 시황 글 + 떠 있는 캐릭터 원(전장 일지 열기) 목업.

    python experiments/war-map/mock_float_story.py

- 재료 = 시황 목업(market-commentary/output/mock_story_us.html — 미국 아침 편, S&P 500 하락한 날).
  없으면 market-commentary/mock_story.py 를 먼저 돌린다.
- 원 = 배너 아래 끝과 제목 영역 경계의 오른쪽 끝, 원 가운데가 경계에 걸침. 화면에 고정돼 떠 있다가
  `한눈에 보기` 카드가 원 자리까지 올라오면 숨고(그 아래 본문 내내 숨김), 위로 올리면 다시 나타난다.
- 원을 누르면 배너가 위로 올라가며 사라지고, 제목 영역이 아래로 벌어지며 그 사이에 `만화로 보는 증시시황`(가칭)이 펼쳐진다.
  펼친 칸 = 다크 모드 수준 네이비 바탕(#0F1626) · 펼쳤을 때 시황 제목 위 여백 +20 · 그림은 글 폭(좌우 14 · 둥글기 8) · 강조 문장 굵게 · 맨 위 `쩐의 전쟁` 배너(바탕 없는 그림 한 장 = 글자 + 작은 글씨 `만화로 보는 증시시황` + 맞선 두 캐릭터, 글 칸 왼쪽 17 · 폭 334, 위 20 · 아래 48) + 오른쪽 위 원 × 닫기(가운데 = 상단 전체 메뉴 버튼 가운데). 상단 = 실제 앱(폰)처럼 뒤로 · 제목 · `11.17 종가`(나라 이름 뺌) · 공유 · 전체 메뉴(그래프 전체 보기 닫기와 같은 크기 30 · × 14 · 원 #26365F · × 흰색) → 편 제목(강좌 제목 크기 26/36 · 800, 배너와 사이 48) → 그림 2장(둘째 그림 제목 27/37 · 800) · 일지 글 = 22/41(블로그 본문 19 보다 3 크게) → 끝 물음(색 칸 없이 점선 테두리 — 펼친 칸 색이 장마다 달라서).
  맨 아래 `접기`(더 보기 버튼과 같은 크기 dk.FOLD_BTN, 바탕 · 테두리 #1F2C4E = 원 × 닫기보다 조금 어둡게(넓어서) · 글자 흰색) = 시황 글로 돌아감.
- 원 안 그림 = 하락이 밤 들판 걷기 B안 루프(output/img/float_down_b.gif, 원을 다 채움 · 처음부터 왼쪽으로 걸음). 펼친 칸 이름 줄 32 는 아직 A안 자리 채우기. 일지 글 = 일지 시험 글(diary-test 5차) 한 편을 자리 채우기로.
- 출력: output/mock_float_story.html (커밋 안 함). AI 0 · 네트워크 0.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import design_kit as dk   # 접기 버튼 = 더 보기 버튼 꼴(FOLD_BTN · ACC_CHEV)

BASE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(BASE)
MC = os.path.join(EXP, "market-commentary", "output")
# 장 분위기마다 바탕 시황 · 원 그림 · 출력. 상승 = 한국 저녁 편(코스피 +1.99%, 주황 테마) · 보합 = 시황 색 시안의 보합 편(보라 테마).
# 펼친 칸 색(바탕 · 원 × 닫기 · 접기) — 12-05 사용자: 하락 = 지금 네이비 그대로 · 상승 = 다크 모드 회색 + 주황 5% · 보합 = 회색 + 보라 10%
# (시안 mock_diary_tint.py — 회색 #161616 · #333333 · #2A2A2A 에 시황 테마 색 #EA580C · #7C3AED 를 섞음)
NAVY = ("#0F1626", "#26365F", "#1F2C4E")
PANEL = {
    "down": NAVY,
    "up":   ("#211916", "#3C3531", "#342C28"),
    "flat": ("#201A2C", "#3A3446", "#322C3E"),
}
MOODS = {
    "down": (os.path.join(MC, "mock_story_us.html"), "img/float_down_b.gif", os.path.join(BASE, "output", "mock_float_story.html")),
    "up":   (os.path.join(MC, "mock_story.html"), "img/float_up_b.gif", os.path.join(BASE, "output", "mock_float_story_up.html")),
    "flat": (os.path.join(MC, "mock_story_theme_flat_a.html"), "img/float_mid_b.gif", os.path.join(BASE, "output", "mock_float_story_flat.html")),
}

D = 59   # 원 지름(px) — 12-05 60 → 72 → 66 → 59(B안 밤 배경이 눈에 띄어 10% 작게, 정수)
IMG = 55   # 옛 A안(흰 배경) 원 안 그림 크기(px) — B안은 원을 다 채워 쓰지 않음
GUT = 6   # 화면 오른쪽 여백(px) — 12-05 글 영역 바깥선(14)에서 3 → 5 더 오른쪽
GAP = 2   # 제목 글자와 원 사이(px) — 원이 차지한 칸에 제목 두 줄이 들어오지 않게(첫 줄은 원 왼쪽 끝 앞에서 끊고, 닿으면 제목을 내림)

DIARY = {   # 자리 채우기 — 일지 글은 전장 일지 창 몫
    "title": "전선에서 불어온 찬 바람",
    "img": "img/float_diary_X01.webp",   # 첫 그림 = 그날 전투(X01 참호)
    "img2": "img/float_diary_M03.webp",   # 둘째 그림 = 다음에 볼 것(M03 망루 · 분석이)
    "sub2": "망루에서 바다 건너를 살피다",
    "text2": "분석이는 망루에 올라 바다 건너 전선을 살폈다. <b>바람이 어디서 멎을지는 아직 보이지 않았다.</b>",
    "text": "바다 건너서 <b>AI 투자 불안이라는 센 바람</b>이 우리 전선에 불어왔다. 참호에 있던 하락이가 눈 휘둥그레지며 몸을 던졌고, 배낭은 날아갔다. <b>삼성전자와 SK하이닉스가 그 바람에 휩쓸려 쓰러졌다.</b>",
    "question": "오늘 밤 미국 기술주는 진정될까?",
    "say": "바람이 너무 세서 배낭이 날아갔다.",
}



def diary_from_test6():
    """전장 일지 6차 시험(diary_test6.py, Nemotron)의 11.18 미국 편 — 바탕 시황 글과 같은 날.
    검사를 통과한 판 가운데 첫 판. 없으면 위 자리 채우기 글. 고른 카드는 아직 그림이 없어 그림 칸은 점선 자리."""
    import json
    import re
    p = os.path.join(BASE, "diary-test", "results6.json")
    if not os.path.exists(p):
        return None
    runs = json.load(open(p, encoding="utf-8"))["days"].get("1118", {}).get("out", {}).get("nvidia-nemotron") or []
    run = next((r for r in runs if r.get("pass")), None)
    if not run:
        return None
    sys.path.insert(0, BASE)
    import diary_test6 as D6
    import diary_test3 as D3
    raw = next(t for t in reversed(run["tries"]) if t.get("raw"))["raw"]
    v, info = D3.assemble("1118", raw)
    q = info["q"]
    names = D6.D4.names_in("1118")

    def bold(text, last):
        ss = re.split(r"(?<=[.!])\s+", text.strip())
        keep = [i for i, x in enumerate(ss) if (last and i == len(ss) - 1) or (not last and any(n in x for n in names))]
        return " ".join(f"<b>{x}</b>" if i in keep else x for i, x in enumerate(ss))

    def card(n):
        c = raw.get(f"cut{n}") or {}
        cid = (c.get("card") or "")[:3].upper()
        place = D6.CARDS.get(cid, ("", ""))[1]
        when = " · ".join(x for x in (c.get("weather"), c.get("time")) if x and x != "없음")
        return f"{place}" + (f" · {when}" if when else "")

    t1 = v["cuts"][0]["text"]
    t2 = v["cuts"][1]["text"]
    if q and t2.endswith(q):
        t2 = t2[: -len(q)].strip()
    say = v.get("say") or {}
    return {"title": v["title"], "img": None, "img2": None, "ph": card(1), "ph2": card(2),
            "sub2": v["cuts"][1].get("subtitle") or "", "text": bold(t1, False), "text2": bold(t2, True),
            "question": q, "who": say.get("who") or "하락이", "say": say.get("line") or ""}


DIARY = diary_from_test6() or dict(DIARY, who="하락이")
# 12-06 디자인 확인용: 글과 상관없이 그림 2장을 자리 채우기로 넣음(점선 자리 대신)
DIARY = dict(DIARY, img="img/float_diary_X01.webp", img2="img/float_diary_M03.webp")
BANNER = "img/banner_jjeon.webp"   # 쩐의 전쟁 머리 배너(cells/src/jj_banner2.png = 합친 판(jj_banner.png)에 새 하락이(jj_down.png)를 바꿔 넣고 가장자리 다듬어 1086×298)


def fig(img, ph):
    if img:
        return f'<figure><img src="{img}" alt="AI 생성 이미지" width="900" height="506"></figure>'
    return f'<figure class="wf-ph"><span>그림 자리 · {ph}</span></figure>'


CSS = f"""
<style>
#wf-diary figure.wf-ph{{aspect-ratio:900/506;display:flex;align-items:center;justify-content:center;border:1px dashed #3A4868;border-radius:8px;}}
#wf-diary figure.wf-ph span{{font-size:13px;line-height:20px;color:#9AA6BD;padding:0 12px;text-align:center;word-break:keep-all;}}
#wf-btn{{position:fixed;z-index:40;width:{D}px;height:{D}px;padding:0;border:0;border-radius:50%;
  background:#fff;box-shadow:0 2px 8px rgba(0,0,0,.12);overflow:hidden;cursor:pointer;
  transition:opacity .2s,transform .2s;-webkit-tap-highlight-color:transparent;}}
#wf-btn{{display:flex;align-items:center;justify-content:center;}}
#wf-btn img{{display:block;width:100%;height:100%;object-fit:cover;}}   /* B안 = 밤 들판 그림이 원을 다 채움 */
#wf-btn:active{{transform:scale(.94);}}
#wf-btn.wf-hide{{opacity:0;transform:scale(.8);pointer-events:none;}}
figure[data-bleed].wf-fig{{overflow:hidden;transition:height .45s cubic-bezier(.4,0,.2,1),margin-bottom .45s;}}
figure[data-bleed].wf-fig img{{transition:transform .45s cubic-bezier(.4,0,.2,1),opacity .45s;}}
figure[data-bleed].wf-up img{{transform:translateY(-100%);opacity:0;}}
#wf-diary{{overflow:hidden;height:0;margin:0 -14px;background:#0F1626;transition:height .5s cubic-bezier(.4,0,.2,1),margin-bottom .5s;}}
#wf-diary.wf-on{{margin-bottom:20px;}}
#wf-diary .wf-in{{position:relative;padding:24px 14px 28px;}}
#wf-diary .wf-banner{{display:block;width:369px;max-width:calc(100% + 7px)!important;height:auto;margin:20px 0 43px 7px;}}   /* 바탕 없는 배너(banner_jjeon.py). 12-06 상승이 왼쪽 15 · 하락이 오른쪽 3 옮기고 그만큼 글자를 키움 → 하락이 오른쪽 5 더 · 글자 그만큼 → 최종판에서 하락이 오른쪽 15 · 글자 그만큼 → 글 칸 왼쪽 17 · 폭 349 → 하락이 오른쪽 10 · 상승이 왼쪽 10 · 글자 그만큼 → 글 칸 왼쪽 7 · 폭 369(왼쪽 끝 21 · 오른쪽 끝 390 = 화면 끝, 테마의 그림 폭 100% 고정을 !important 로 7px 넘김). 위 20 = × 닫기와 하락이 귀가 안 겹치게 · 아래 43 = 편 제목 위 여백(48 - 5, 제목 쪽 여백은 겹쳐 사라져서 배너 쪽에 줌) */
#wf-x{{position:absolute;top:10px;right:10px;z-index:1;display:flex;align-items:center;justify-content:center;width:35px;height:35px;border-radius:50%;background:#26365F;border:0;padding:0;cursor:pointer;-webkit-tap-highlight-color:transparent;}}
#wf-x:active{{transform:scale(.92);}}
#wf-diary h3{{margin:0 0 16px;font-size:26px;line-height:36px;font-weight:800;color:#fff;word-break:keep-all;}}
#wf-diary h4{{margin:34px 0 16px;font-size:27px;line-height:37px;font-weight:800;color:#E5E9F2;word-break:keep-all;}}
#wf-diary figure{{margin:0 0 12px;}}
#wf-diary figure img{{display:block;width:100%;height:auto;border-radius:8px;}}
#wf-diary p b{{font-weight:700;color:#fff;}}
#wf-diary p{{margin:0 0 12px;font-size:22px;line-height:41px;color:#C9D1E0;word-break:keep-all;}}
#wf-diary .wf-q{{margin:20px 0 8px;padding:11px 13px;border-radius:12px;border:1px dashed rgba(255,255,255,.32);font-size:16px;line-height:24px;font-weight:700;color:#fff;}}
#wf-diary .wf-say{{font-size:15px;line-height:23px;color:#9AA6BD;}}
#wf-close{{width:100%;margin:20px 0 0;font-family:inherit;{dk.FOLD_BTN}background:#1F2C4E;border-color:#1F2C4E;color:#fff;}}
#wf-close svg{{transform:rotate(180deg);}}
#wf-close:active{{background:#26365F;}}
</style>
"""


def diary_html():
    d = DIARY
    return (f'<div id="wf-diary" aria-hidden="true"><div class="wf-in">'
            f'<img class="wf-banner" src="{BANNER}?v={int(os.path.getmtime(os.path.join(BASE, "output", BANNER)))}" alt="쩐의 전쟁 만화로 보는 증시시황" width="1199" height="306">'
            f'<button id="wf-x" type="button" aria-label="닫기"><svg width="14" height="14" viewBox="0 0 10 10" fill="none" stroke="#fff" stroke-width="1.4" stroke-linecap="round" aria-hidden="true"><path d="M2 2l6 6M8 2L2 8"/></svg></button><h3>#1 {d["title"]}</h3>'
            f'{fig(d["img"], d.get("ph"))}'
            f'<p>{d["text"]}</p>'
            f'<h4>#2 {d["sub2"]}</h4>'
            f'{fig(d["img2"], d.get("ph2"))}'
            f'<p>{d["text2"]}</p>'
            f'<div class="wf-q">{d["question"]}</div>'
            f'<p class="wf-say">{d["who"]}: {d["say"]}</p>'
            f'<button id="wf-close" type="button"><span>접기</span> {dk.ACC_CHEV}</button></div></div>')


JS = """
<script>
(function(){
  var D=%(D)d, GUT=%(GUT)d, GAP=%(GAP)d;
  function addMenu(){   // 상단 = 실제 앱(폰)처럼 공유 버튼 뒤 전체 메뉴 버튼(테마 .nav-toggle 같은 꼴 · body.detail-nav)
    var meta=document.querySelector('.pr-sticky .post-title-meta');
    if(!meta||meta.querySelector('.nav-toggle')) return !!meta;
    var t=document.createElement('button'); t.className='nav-toggle'; t.type='button'; t.setAttribute('aria-label','메뉴 열기');
    t.innerHTML='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M3 6h18M3 12h18M3 18h18"/></svg>';
    meta.appendChild(t); document.body.classList.add('detail-nav'); return true;
  }
  if(!addMenu()) window.addEventListener('load', addMenu);
  function alignX(){   // × 닫기 가운데 = 전체 메뉴 버튼 가운데(세로선)
    var t=document.querySelector('.pr-sticky .nav-toggle'), x=document.getElementById('wf-x'), inn=document.querySelector('#wf-diary .wf-in');
    if(!t||!x||!inn) return;
    var tr=t.getBoundingClientRect(), ir=inn.getBoundingClientRect();
    x.style.right='auto'; x.style.left=Math.round(tr.left+tr.width/2-ir.left-x.offsetWidth/2)+'px';
  }
  var fig=document.querySelector('figure[data-bleed]');
  var head=document.querySelector('h2[data-headline]');
  if(!fig||!head) return;
  var ov=null; document.querySelectorAll('h2').forEach(function(h){ if(!ov && h.textContent.trim()==='한눈에 보기') ov=h; });
  fig.classList.add('wf-fig');
  fig.insertAdjacentHTML('afterend', %(DIARY)s);
  var diary=document.getElementById('wf-diary');
  var btn=document.createElement('button');
  btn.id='wf-btn'; btn.type='button'; btn.setAttribute('aria-label','만화로 보는 증시시황 열기');
  btn.innerHTML='<img src="%(IMGSRC)s" alt="">';
  document.body.appendChild(btn);
  var top0=0, open=false;
  var tspan=head.querySelector('span>span:last-child'), orig=tspan?tspan.textContent:'';
  function esc(t){ var d=document.createElement('div'); d.textContent=t; return d.innerHTML; }
  function fitHead(left, cy){   // 제목 두 줄이 원 영역에 들어오지 않게: 첫 줄 = 원 왼쪽 끝 - GAP 앞에서 끝나는 마지막 낱말까지(12-05 원 72 로 키운 뒤 `3대`가 원 아래로 들어가 고침), 그래도 원 아래쪽에 닿는 글자가 있으면 제목을 그만큼 내림
    if(!tspan) return;
    tspan.textContent=orig; head.style.paddingTop='';
    var cx=left+D/2, R=D/2, node=tspan.firstChild, words=orig.split(' '), pos=0, cut=-1, top1=null;
    for(var i=0;i<words.length;i++){
      pos+=words[i].length;
      var rg=document.createRange(); rg.setStart(node,pos-1); rg.setEnd(node,pos); var q=rg.getBoundingClientRect();
      if(top1===null) top1=q.top; else if(q.top>top1+4) break;
      if(q.right<=left-GAP) cut=pos;
      pos+=1;
    }
    if(cut>0 && cut<orig.length) tspan.innerHTML=esc(orig.slice(0,cut))+'<br>'+esc(orig.slice(cut+1));
    var t1=tspan.firstChild, need=0;
    for(var k=0;k<t1.length;k++){
      var rr=document.createRange(); rr.setStart(t1,k); rr.setEnd(t1,k+1); var c=rr.getBoundingClientRect();
      var dx=Math.max(0, Math.max(c.left-cx, cx-c.right));
      if(dx>=R+GAP) continue;
      var bottom=cy+Math.sqrt(Math.max(0,(R+GAP)*(R+GAP)-dx*dx));   // 원(+GAP) 아래 끝, 그 글자 자리에서
      need=Math.max(need, bottom-(c.top+3));   // 글자 윗선 ≈ 글자 칸 위 + 3
    }
    if(need>0) head.style.paddingTop=(parseFloat(getComputedStyle(head).paddingTop)+Math.ceil(need))+'px';
  }
  function place(){   // 원 자리 = 배너 아래 끝(문서 기준) - 반지름, 화면 오른쪽 끝
    var r=fig.getBoundingClientRect();
    top0=Math.round(r.bottom+window.scrollY-D/2);   // 정수 px
    btn.style.top=top0+'px';
    var left=Math.min(r.right,document.documentElement.clientWidth)-GUT-D;
    btn.style.left=left+'px';
    fitHead(left, r.bottom);
    check();
  }
  function check(){   // 한눈에 보기 카드 윗선이 원 아래 끝까지 올라오면 숨김(그 아래 내내)
    if(open){ btn.classList.add('wf-hide'); return; }
    var hide = ov && ov.getBoundingClientRect().top < top0+D;
    btn.classList.toggle('wf-hide', !!hide);
  }
  function toTop(cb){
    if(window.scrollY<2){ cb(); return; }
    window.scrollTo({top:0,behavior:'smooth'});
    var t=setInterval(function(){ if(window.scrollY<2){ clearInterval(t); cb(); } },30);
  }
  btn.addEventListener('click', function(){
    open=true; check(); addMenu(); alignX();
    toTop(function(){
      var h=fig.offsetHeight;
      fig.style.height=h+'px'; fig.offsetHeight;
      fig.classList.add('wf-up'); fig.style.height='0px'; fig.style.marginBottom='0px';
      diary.style.height=diary.scrollHeight+'px'; diary.classList.add('wf-on'); diary.setAttribute('aria-hidden','false');
      setTimeout(function(){ diary.style.height='auto'; },520);
    });
  });
  function closeDiary(){
    toTop(function(){
      diary.style.height=diary.scrollHeight+'px'; diary.offsetHeight;
      diary.style.height='0px'; diary.classList.remove('wf-on'); diary.setAttribute('aria-hidden','true');
      var img=fig.querySelector('img');
      fig.style.height=img.offsetHeight+'px'; fig.style.marginBottom='';
      fig.classList.remove('wf-up');
      setTimeout(function(){ fig.style.height=''; open=false; place(); },520);
    });
  }
  document.getElementById('wf-close').addEventListener('click', closeDiary);
  document.getElementById('wf-x').addEventListener('click', closeDiary);
  window.addEventListener('scroll', check, {passive:true});
  window.addEventListener('resize', function(){ alignX(); if(!open) place(); });
  window.addEventListener('load', place);
  place();
  var q=new URLSearchParams(location.search);   // 확인용: ?y=스크롤 · ?open=1 누른 뒤 · ?close=1 닫은 뒤
  if(q.get('y')) setTimeout(function(){ window.scrollTo(0,+q.get('y')); check(); },300);
  if(q.get('open')) setTimeout(function(){ btn.click(); if(q.get('close')) setTimeout(function(){ document.getElementById('wf-close').click(); },900); },300);
})();
</script>
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    for mood in ("down", "up", "flat"):
        build(mood)


def build(mood):
    SRC, IMGSRC, OUT = MOODS[mood]
    if not os.path.exists(SRC):
        script = "mock_story_theme.py" if mood == "flat" else "mock_story.py"
        subprocess.run([sys.executable, os.path.join(EXP, "market-commentary", script)], check=True)
    h = open(SRC, encoding="utf-8").read()
    h = h.replace("[보합 · 시안 A 업종과 주요 종목까지] ", "")   # 색 시안 파일 제목 머리 빼기
    import re
    h = re.sub(r'(data-title-basis="1"[^>]*>[^<]*?)(?:미국|한국) 종가', r'\1종가', h)   # 제목 줄 날짜 `11.17 미국 종가` → `11.17 종가`(메뉴 버튼이 들어와 좁음)
    h = h.replace("story-mock/", "../../market-commentary/output/story-mock/")   # 시황 목업의 그림 = 그 폴더 것 그대로
    import json
    js = JS % {"D": D, "GUT": GUT, "GAP": GAP, "IMGSRC": IMGSRC, "DIARY": json.dumps(diary_html(), ensure_ascii=False)}
    css = CSS
    for old, new in zip(NAVY, PANEL[mood]):
        css = css.replace(old, new)
    h = h.replace("</head>", css + "</head>", 1).replace("</body>", js + "</body>", 1)
    h = h.replace("<title>", "<title>[떠 있는 일지 원] ", 1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(h)
    print(OUT)


if __name__ == "__main__":
    main()
