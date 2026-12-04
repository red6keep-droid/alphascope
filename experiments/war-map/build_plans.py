"""전장 일지 3안 목업 — 확정 문체로 쓴 목표 글(자동화 시험의 본보기 · 목표 글 원본 = DAYS 의 "c").

    python experiments/war-map/build_plans.py

- 1안(부대 · 병사 일지) · 2안(시황을 전장 말로)은 3안으로 확정되며 거둠 — 글은 git 이력에.
- 3안 = 뉴스로 다 아는 소식만, 이름은 실제 이름 그대로, 전장 말은 동작과 분위기에만, 숫자 한두 개.
- 그림은 장면 시험 결과(output/scene-test)에서 맞는 것을 빌려 온 임시 그림이다.
- 출력: output/mock_plan_compare.html, 그림은 output/img/plan_*.webp
"""
import html
import os
import re
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
IMG = os.path.join(OUT, "img")
SRC = os.path.join(OUT, "scene-test")

DAYS = [
    {
        "key": "1123",
        "c": {'title': '비는 바다 건너에서 왔다', 'alts': ['우산 없이 맞은 월요일', '아무도 버티지 못한 참호'], 'weather': '비', 'scene': 'D3 급락 · 주인공 하락이 · 강도 3 · 수정 지시 = 비', 'board': '코스피 −3.31% · 2연패', 'say': ('하락이', '우산은 내일도 챙겨야겠다.'), 'cuts': [(None, 'v6/D1A', '밤사이 바다 건너 미국 전선에서 나쁜 소식이 왔다. 엔비디아가 크게 무너졌다는 것이다. 아침이 되자 그 충격이 우리 전선 바로 옆에 떨어졌다. 삼성전자와 SK하이닉스가 나란히 물러섰고, 하락이는 빗속에서 참호 안으로 몸을 던졌다. 버틴 곳이 한 군데도 없었다. 이틀째 패배, 그것도 크게 진 하루다.'), ('밤에 온 전갈', 'v6/M1A', '밤늦게 진지에 소식이 돌았다. 정부가 증안펀드에 출동 준비를 시켰다는 것이다. 너무 작다는 사람도 있고, 바닥이 가깝다는 사람도 있다. 병사들은 바다 건너 하늘만 보고 있다. 바다 건너의 후퇴는 오늘 밤 멈출까.')], 'names': ['엔비디아', '삼성전자', 'SK하이닉스']}, "tab": "11.23 한국", "mood": "하락",
        "where": "우리 전선(한국) · 2026년 11월 23일 월요일", "index": "코스피 −3.31%",
    },
    {
        "key": "1130",
        "c": {'title': '호각이 울릴 만큼 달렸다', 'alts': ['기다리던 지원군이 도착했다', '빼앗긴 고지에 다시 깃발을'], 'weather': '맑음', 'scene': 'S1 상승 사흘째 · 주인공 상승이 + 하락이 · 강도 3 · 수정 지시 = 맑은 낮 금빛 햇살', 'board': '코스피 +6.21% · 3연승 · 5,000 고지 탈환', 'say': ('상승이', '헹가래는 처음이라 멀미가 난다!'), 'cuts': [(None, 'v6/U3A', '기다리던 증안펀드가 드디어 우리 전선에 도착했다. 맨 앞에서 달린 것은 삼성전자와 SK하이닉스다. 너무 빨리 달려서 사이드카 호각까지 울렸다. 지난주에 내준 5,000 고지에 깃발이 다시 섰다. 사흘째 승리, 그것도 대승이다. 상승이는 고지 위에서 헹가래를 받았다.'), ('돌아온 외국인', 'v6/U4B', '떠났던 외국인이 큰 무리로 돌아왔다. 오늘 승리의 절반은 이들 몫이다. 팔 만큼 팔았다는 말이 바다 건너에서도 들려온다.'), ('아직 짐도 못 푼 지원군', 'v6/M1B', '저녁 진지는 오랜만에 시끄럽다. 그래도 증안펀드는 이제 막 짐을 풀었을 뿐이다. 바다 건너 미국 전선에서는 엔비디아의 젠슨 황이 청문회에 불려 간다는 소식이 돈다. 바다 건너 하늘은 오늘 밤 맑을까.')], 'names': ['삼성전자', 'SK하이닉스', '엔비디아']}, "tab": "11.30 한국", "mood": "급등",
        "where": "우리 전선(한국) · 2026년 11월 30일 월요일", "index": "코스피 +6.21%",
    },
    {
        "key": "1201",
        "c": {'title': '대장이 불려 간 날, 깃발은 나아갔다', 'alts': ['구름 아래에서도 멈추지 않았다', '앞줄만 뜨거운 승리'], 'weather': '구름 조금', 'scene': 'U1 상승 · 주인공 상승이 · 강도 2 · 수정 지시 = 구름 낀 하늘', 'board': '나스닥 +1.45% · S&P 500 +0.65% · 2연승', 'say': ('상승이', '구름은 꼈어도 비는 안 왔다.'), 'cuts': [(None, 'v6/base_up', '전선에는 아침부터 구름이 끼어 있었다. 젠슨 황이 의회 청문회에 불려 간다는 소식 때문이다. 그런데 엔비디아는 물러서지 않았다. 알파벳이 크게 앞으로 달려 나갔고, 상승이도 함성을 지르며 뒤를 따랐다. 11월의 마지막 전투는 승리다.'), ('뒷줄은 조용히 물러섰다', 'v6/M2A', '모두가 이긴 날은 아니다. 필수소비재와 금융은 조용히 뒤로 물러섰다. 앞줄만 뜨거운 승리다. 이제 눈은 청문회와 금요일 고용 보고서로 간다. 청문회가 끝나면 구름은 걷힐까.')], 'names': ['엔비디아', '알파벳']}, "tab": "12.01 미국", "mood": "상승",
        "where": "미국 전선 · 2026년 11월 30일 월요일(현지)", "index": "나스닥 +1.45% · S&P 500 +0.65%",
    },
    {'key': '1201kr', 'tab': '12.01 한국', 'mood': '상승', 'where': '우리 전선(한국) · 2026년 12월 1일 화요일', 'index': '코스피 +1.21%', 'c': {'title': '나흘째, 고지는 눈앞이었다', 'alts': ['어깨동무한 두 병사', '올라섰다 한 발 내려온 고지'], 'weather': '맑음', 'scene': 'S1 상승 나흘째 · 주인공 상승이 + 하락이 · 강도 3 · 수정 지시 = 깃발이 날리는 바람', 'board': '코스피 +1.21% · 4연승 · 장중 5,300 고지', 'say': ('하락이', '나흘째 할 일이 없다. 나쁘지 않다.'), 'cuts': [(None, 'v6/U2B', '바다 건너 하늘에는 구름이 꼈지만 비는 오지 않았다. 밤사이 건너온 승전 소식을 받아 우리 전선은 나흘째 이겼다. 요새 도시에서는 반도체 수출이 역대 최대라는 소식이 올라왔고, 외국인은 사흘째 전선에 남았다. 한때 5,300 고지에 올라섰지만 해 질 녘에는 한 발 아래로 내려왔다. 그래도 승리다. 상승이와 하락이가 어깨동무를 했다.'), ('옆 전선은 따라오지 못했다', 'v6/M3A', '다만 코스닥 쪽은 오늘 조금 물러섰다. 금융과 조선이 앞장선 날이고, 헬스케어는 쉬어 갔다. 오늘 밤에는 드디어 젠슨 황의 청문회가 열린다. 눈앞의 고지는 내일 우리 것이 될까.')], 'names': []}},
]

CSS = """
:root{--ink:#222;--paper:#fffdf6;--line:rgba(0,0,0,.14);--sub:#6b6b6b;--page:#f4f1ea;--gold:#b08a2e;--on:#2b2b2b;--onink:#fff;--chip:#ece7da}
@media (prefers-color-scheme:dark){:root{--ink:#eee;--paper:#1f1f1f;--line:rgba(255,255,255,.16);--sub:#aaa;--page:#141414;--on:#eee;--onink:#141414;--chip:#2a2a2a}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font-family:system-ui,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;line-height:1.75}
.wrap{max-width:1560px;margin:0 auto;padding:18px 16px 60px}
h1{font-size:1.2rem;margin:.1em 0 .6em}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px}
.tabs button{font:inherit;font-size:.92rem;border:1px solid var(--line);background:var(--paper);color:var(--ink);border-radius:999px;padding:.3em .9em;cursor:pointer}
.tabs button.on{background:var(--on);color:var(--onink);border-color:var(--on);font-weight:700}
.tabs button small{font-weight:400;opacity:.75;margin-left:.3em}
.day{display:none}.day.on{display:block}
.where{color:var(--sub);font-size:.88rem;margin:10px 0 12px}
.cols{display:grid;grid-template-columns:minmax(0,640px);gap:18px;align-items:start}
.plan{background:var(--paper);border:1px solid var(--line);border-radius:10px;padding:16px 16px 12px;min-width:0}
.tag{display:inline-block;font-size:.78rem;font-weight:700;background:var(--chip);border-radius:4px;padding:.1em .55em;margin-bottom:.5em}
.plan h2{font-size:1.2rem;line-height:1.4;margin:0 0 .5em}
.plan img{display:block;width:100%;border-radius:6px;aspect-ratio:16/9;object-fit:cover;background:#cfe3f5}
.scenes{margin:14px 0 4px;padding:0;list-style:none;font-size:.95rem}
.scenes li{margin:0 0 .45em}
.scenes b{font-weight:700}
.plan h3{font-size:.95rem;margin:1.3em 0 .5em;color:var(--sub)}
.plan p{margin:0 0 .9em}
.history{margin:16px 0 6px;padding:12px 14px;border-left:4px solid var(--gold);background:var(--chip);border-radius:0 6px 6px 0}
.history b{display:block;font-size:.82rem;color:var(--sub);margin-bottom:.2em}
.cut{margin:0 0 20px}
.cut .lab{font-size:.82rem;font-weight:700;color:var(--sub);margin:0 0 .4em}
.cut p{margin:.7em 0 0}.cut h4{font-size:1.05rem;margin:.8em 0 -.3em}
.wx{color:var(--sub);font-size:.85rem;margin:-.2em 0 .9em}
.meta{margin-top:10px;padding-top:8px;border-top:1px dashed var(--line);color:var(--sub);font-size:.8rem}
.alts{font-size:.9rem;margin:0 0 6px}.alts b{display:block;font-size:.8rem;color:var(--sub);font-weight:700}.alts span{display:block}
.say{margin:4px 0 14px;padding:10px 14px;border-radius:14px;background:var(--chip);font-weight:600}.say b{display:block;font-size:.8rem;color:var(--sub);font-weight:700}
.board{margin:0 0 14px;padding:8px 12px;border:1px solid var(--line);border-radius:6px;font-size:.9rem}.board b{display:block;font-size:.78rem;color:var(--sub)}
.cap{color:var(--sub);font-size:.8rem;margin:20px 0 0}
.pick{display:none}
@media (max-width:1100px){
  .cols{grid-template-columns:1fr}
  .pick{display:flex;gap:6px;margin:0 0 10px;position:sticky;top:0;background:var(--page);padding:6px 0;z-index:2}
  .pick button{flex:1;font:inherit;font-size:.92rem;border:1px solid var(--line);background:var(--paper);color:var(--ink);border-radius:8px;padding:.45em 0;cursor:pointer}
  .pick button.on{background:var(--on);color:var(--onink);border-color:var(--on);font-weight:700}
}
"""

JS = """
var KEY='warPlanCompare3';
function get(){try{return JSON.parse(localStorage.getItem(KEY))||{}}catch(e){return {}}}
function put(o){try{localStorage.setItem(KEY,JSON.stringify(o))}catch(e){}}
function show(day,plan){
  document.querySelectorAll('.day').forEach(function(d){d.classList.toggle('on',d.id==='d'+day)});
  document.querySelectorAll('.tabs button').forEach(function(b){b.classList.toggle('on',b.dataset.day===day)});
  document.querySelectorAll('.pick button').forEach(function(b){b.classList.toggle('on',b.dataset.plan===plan)});
  document.body.dataset.plan=plan;put({day:day,plan:plan});
}
var s=get(),day=s.day||'%s',plan='c';
if(!document.getElementById('d'+day))day='%s';
document.querySelectorAll('.tabs button').forEach(function(b){b.onclick=function(){day=b.dataset.day;show(day,plan);window.scrollTo(0,0)}});
document.querySelectorAll('.pick button').forEach(function(b){b.onclick=function(){plan=b.dataset.plan;show(day,plan)}});
show(day,plan);
"""


def img(src, name):
    """장면 시험 그림을 output/img/plan_<name>.webp 로 가져온다."""
    os.makedirs(IMG, exist_ok=True)
    dst = os.path.join(IMG, f"plan_{name}.webp")
    shutil.copyfile(os.path.join(SRC, src + ".webp"), dst)
    return f"img/plan_{name}.webp"


def meta(text, names):
    """글 길이 · 숫자 · 종목 이름 수 — 두 안을 견줄 때 보는 값."""
    body = re.sub(r"\s", "", text)
    nums = re.findall(r"\d[\d,.]*", text)
    return f"글 {len(body):,}자 · 숫자 {len(nums)}개 · 종목 이름 {len(names)}개"


def paras(text):
    return "".join(f"<p>{html.escape(x)}</p>" for x in text.split("\n") if x.strip())


def plan_c(d):
    c = d["c"]
    cuts = "".join(
        f'<div class="cut"><img src="{img(src, d["key"] + "_c" + str(i + 1))}" alt="">'
        + (f"<h4>{html.escape(t)}</h4>" if t else "") + paras(x) + "</div>"
        for i, (t, src, x) in enumerate(c["cuts"]))
    full = " ".join(x for _, _, x in c["cuts"])
    who, line = c["say"]
    return f"""<section class="plan c"><span class="tag">3안 · 다 아는 소식을 전장 말로</span>
<h2>{html.escape(c["title"])}</h2>
{cuts}
<div class="say"><b>{html.escape(who)}</b>“{html.escape(line)}”</div>
<div class="board"><b>오늘의 전황판</b>{html.escape(c["board"])}</div>
<div class="alts"><b>제목 다른 시안</b>{"".join("<span>" + html.escape(x) + "</span>" for x in c["alts"])}</div>
<div class="meta">{meta(full, c["names"])} · 그림 {len(c["cuts"])}장<br>첫 그림 장면 = {html.escape(c["scene"])}</div></section>"""


def page():
    tabs = "".join(f'<button data-day="{d["key"]}">{d["tab"]}<small>{d["mood"]}</small></button>' for d in DAYS)
    days = "".join(
        f'<div class="day" id="d{d["key"]}"><div class="where">{html.escape(d["where"])} · {html.escape(d["index"])}</div>'
        f'<div class="cols">{plan_c(d)}</div></div>' for d in DAYS)
    first = DAYS[0]["key"]
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>전장 일지 3안</title><style>{CSS}</style></head>
<body data-plan="c"><div class="wrap">
<h1>전장 일지 — 3안(확정 문체)</h1>
<div class="tabs">{tabs}</div>
{days}
<p class="cap">목업 — 그림은 장면 시험에서 빌려 온 임시 그림. 숫자는 그날 종가 기준 어림.</p>
</div><script>{JS % (first, first)}</script></body></html>"""


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "mock_plan_compare.html"), "w", encoding="utf-8") as f:
        f.write(page())
    print("ok")
