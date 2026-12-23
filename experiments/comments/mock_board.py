"""토론 모아보기 목업 — 하단 메뉴 `토론` 칸이 여는 화면. 여러 곳(시황 · 리포트 · 종목 · 핫이슈 · 증시 전망 · 기사)에 달린 댓글을 한 목록으로.

  output/mock_board.html        회원 — 연필 = `어디에 쓸까요?` → 글쓰기
  output/mock_board-guest.html  로그인 전 — 연필 · 좋아요 · 점 세 개 = 로그인 창

화면 = 확정된 댓글 보기(mock_comments.comment_page)와 같은 부품: 제목 줄 → 자리 거르기 줄 → `댓글 n` → 안내 상자 → 글 칸 목록(처음 5 · 10개씩 더 보기) → 금융감독원 신고 띠.
글 칸 = 댓글 보기 글 칸(mock_comments.item) + 맨 위 꼬리표 = 어디에 달린 댓글(누르면 그 글의 댓글 보기).
실제는 고정 페이지 하나(/p/board.html)가 board.newfact.app/v1/feed/{자리}.json 을 읽어 그린다(앱도 같은 파일). 순서 = 쓴 시각 최신순.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(EXP, "mock-invest"))
import design_kit as dk  # noqa: E402
import mock_comments as mc  # noqa: E402
import mock_invest as mi  # noqa: E402

esc = mc.esc
SHOW, STEP = 5, 10   # 더 보기 규칙(dk.more_list) — 처음 5 · 누를 때마다 10

# 자리 거르기 줄 — (열쇠, 이름)
ROOMS = [("all", "전체"), ("kr", "한국 증시"), ("us", "미국 증시"), ("stock", "종목"), ("issue", "핫이슈"), ("forecast", "증시 전망"), ("news", "뉴스")]
# 댓글이 달린 곳 — (자리, 꼬리표, 그 글의 댓글 보기)
WHERE = {
    "story": ("kr", "11.27 증시 시황", "mock_comments_page.html"),
    "report": ("kr", "11.27 한국 증시 리포트", "mock_comments_page-report.html"),
    "us": ("us", "11.27 미국 증시 리포트", "mock_comments_page-report-us.html"),
    "stock": ("stock", "SK하이닉스", "mock_comments_page-stock.html"),
    "issue": ("issue", "Hot Issue · 엔비디아", "mock_comments_page-issue.html"),
    "forecast": ("forecast", "증시 전망 · S&P 500 급락, 반등할까 더 빠질까?", "mock_comments_page-forecast.html"),
    "article": ("news", "크래프톤, 자체 개발 거대언어모델 정식 출시", "mock_comments_page-article.html"),
}
US_CMTS = [   # 미국 증시 리포트 댓글 예시(댓글 보기 목업은 0개라 여기서만)
    ("새벽장지기", "11.27 07:48", "나스닥만 하락한 밤이었네요", "기술주가 빠지고 다른 업종은 버틴 날이라 지수마다 달랐습니다.", "", []),
    ("달러모으기", "11.27 07:31", "환율도 같이 봐야겠어요", "밤사이 달러가 강해져서 원화로 바꾸면 차이가 더 났습니다[:mid_think:]", "", []),
]
SOURCES = [("story", mc.STORY_CMTS), ("report", mc.REPORT_CMTS), ("us", US_CMTS), ("stock", mc.STOCK_CMTS),
           ("issue", mc.ISSUE_CMTS), ("forecast", mc.FORECAST_CMTS), ("article", mc.ARTICLE_CMTS)]
TOTAL = {"kr": mc.STORY_TOTAL + mc.REPORT_TOTAL, "us": 41, "stock": mc.STOCK_TOTAL, "issue": mc.ISSUE_TOTAL,
         "forecast": mc.FORECAST_TOTAL, "news": mc.ARTICLE_TOTAL}   # 목업 댓글 수 — 자리마다 그 종류 글 전부의 합
TOTAL["all"] = sum(TOTAL.values())


def when_key(w):
    """`11.27 15:21` → 정렬 열쇠(월 · 일 · 시 · 분)."""
    return tuple(int(x) for x in re.findall(r"\d+", w))


def feed():
    """모든 곳의 댓글을 한 줄로 — 쓴 시각 최신순.
    목업: 예시 댓글은 곳마다 시각이 몰려 있어(리포트 16시대 · 기사 11시대 …) 곳마다 차례로 섞고 시각을 7분씩 다시 매긴다(실서비스 = 쓴 시각 그대로)."""
    srcs = [(src, sorted(cs, key=lambda c: when_key(c[1]), reverse=True)) for src, cs in SOURCES]
    mixed = [(src, cs[i]) for i in range(max(len(cs) for _, cs in srcs)) for src, cs in srcs if i < len(cs)]
    t = 17 * 60 + 5
    out = []
    for src, c in mixed:
        out.append((src, (c[0], f"11.27 {t // 60:02d}:{t % 60:02d}") + tuple(c[2:])))
        t -= 7
    return out


def row(k, src, c, member):
    """댓글 보기 글 칸 그대로 + 맨 위 꼬리표(어디에 달린 댓글 ›, 누르면 그 글의 댓글 보기)."""
    room, label, href = WHERE[src]
    link = "mock_comments_thread.html" if member else "mock_comments_thread-guest.html"
    li = mc.item(c, member, f"f{k}", link)
    tag = f'<a class="cv-tag bd-tag" href="{href}">{esc(label)}{mc.GO}</a>'
    return li.replace('<li class="cv-item">', f'<li class="cv-item" data-room="{room}">{tag}', 1)


def rooms():
    """자리 거르기 줄 = 콘텐츠 탭 꼴(흰 바탕 테두리 · 글자 15 · 고른 칸 = 검정 테두리 굵게), 넘치면 옆으로 밀림(테마 .seg-row)."""
    return ('<div class="seg-row bd-rooms" role="tablist" aria-label="댓글이 달린 곳">'
            + "".join(f'<button class="seg" type="button" role="tab" data-room-pick="{k}" aria-selected="{str(k == "all").lower()}">{n}</button>' for k, n in ROOMS)
            + '</div>')


CSS = """<style>
/* 자리 거르기 줄 = 콘텐츠 탭(mock_my_page.CONTENT_CSS)과 같은 값 */
.bd-rooms.seg-row{display:flex;gap:0;padding:0;margin:4px 0 0;max-width:100%;overflow-x:auto;scrollbar-width:none;}
.bd-rooms.seg-row::-webkit-scrollbar{display:none;}
.bd-rooms .seg{position:relative;flex:none;padding:8px 14px;font-size:15px;line-height:22px;border-width:1.5px;white-space:nowrap;}
.bd-rooms .seg+.seg{border-left:1.5px solid #E2E8F0;margin-left:-1.5px;}
.bd-rooms .seg[aria-selected="true"]{z-index:1;font-weight:700;color:#111;background:#fff;border-color:#111;box-shadow:none;}
/* 꼬리표 = 어디에 달린 댓글 — 누르면 그 글의 댓글 보기 */
.comments .bd-tag{display:inline-flex;align-items:center;gap:2px;max-width:100%;box-sizing:border-box;text-decoration:none;}
.comments .bd-tag svg{flex:none;width:14px;height:14px;}
.cc-page .cc-page-h.bd-h{margin-top:20px;}
.cv-item[hidden]{display:none;}
.bd-where .cv-sym-row small{margin-left:auto;padding-left:12px;font-size:13px;line-height:19px;color:#6B7280;white-space:nowrap;}
.bd-where .cv-sym-row .bd-logo{flex:none;margin-right:8px;}
.bd-where-h{margin:14px 0 6px;font-size:13px;line-height:19px;font-weight:700;color:#6B7280;}
</style>"""


def where_win():
    """연필 → 어디에 쓸까요? — 글은 늘 한 곳에 붙는다. 오늘 글 · 진행 중인 핫이슈 · 증시 전망 · 종목 찾기."""
    today = "".join(f'<button class="cv-sym-row" type="button" data-where="{esc(WHERE[k][1])}">{esc(WHERE[k][1])}<small>{n}</small></button>'
                    for k, n in (("story", "한국 증시"), ("report", "한국 증시"), ("us", "미국 증시"), ("issue", "핫이슈"), ("forecast", "증시 전망")))
    syms = "".join(f'<button class="cv-sym-row" type="button" data-where="{esc(v[0])}" data-symrow="{esc(v[0])} {k}">'
                   f'<span class="bd-logo">{dk.name_logo(k + ".KS" if k.isdigit() else k, v[0], 24)}</span>{esc(v[0])}<small>{esc(v[1])}</small></button>'
                   for k, v in mc.STOCKS.items())
    body = (today + '<div class="bd-where-h">종목</div>'
            + '<input class="cv-in" data-bdq placeholder="종목 이름 · 코드" aria-label="종목 찾기" style="margin:0 0 4px;">' + syms)
    return mc.win("where", "어디에 쓸까요?", body, "bd-where")


JS = """<script>(function(){
var q=function(s,r){return (r||document).querySelector(s);},qa=function(s,r){return [].slice.call((r||document).querySelectorAll(s));};
var list=q('.bd-list'),all=qa('li.cv-item',list),btn=q('[data-bdmore]'),num=q('.bd-h .cc-n'),TOTAL=__TOTAL__,room='all',shown=__SHOW__,STEP=__STEP__;
function fmt(n){return String(n).replace(/\\B(?=(\\d{3})+(?!\\d))/g,',');}
function draw(){qa('.bd-add',list).forEach(function(x){x.remove();});
var m=all.filter(function(li){return room==='all'||li.getAttribute('data-room')===room;}),t=TOTAL[room];
all.forEach(function(li){li.hidden=true;});m.slice(0,shown).forEach(function(li){li.hidden=false;});
for(var i=m.length;i<shown&&i<t;i++){var c=m[i%m.length].cloneNode(true);c.hidden=false;c.classList.add('bd-add');list.appendChild(c);}   /* 목업: 예시가 모자라면 돌려 붙임(실서비스 = 다음 10개를 받아 옴) */
num.textContent=fmt(t);var r=t-shown;btn.querySelector('span').textContent=r>0?'댓글 '+Math.min(STEP,r)+'개 더 보기':'접기';btn.classList.toggle('is-open',r<=0);btn.hidden=t<=__SHOW__;}
qa('[data-room-pick]').forEach(function(b){b.addEventListener('click',function(){room=b.getAttribute('data-room-pick');shown=__SHOW__;
qa('[data-room-pick]').forEach(function(x){x.setAttribute('aria-selected',String(x===b));});draw();});});
btn.addEventListener('click',function(){if(shown>=TOTAL[room]){shown=__SHOW__;draw();btn.scrollIntoView({block:'center'});return;}shown+=STEP;draw();});
draw();
var fab=q('.cv-fab');if(fab&&!fab.hasAttribute('data-guest')){var f=fab.cloneNode(true);fab.parentNode.replaceChild(f,fab);   /* 회원 연필 = 어디에 쓸지 먼저 */
f.addEventListener('click',function(){q('[data-win="where"]').hidden=false;});}
qa('[data-where]').forEach(function(b){b.addEventListener('click',function(){q('[data-win="where"]').hidden=true;var w=q('[data-win="write"]');if(!w)return;
var p=q('.cv-where',w);if(p)p.textContent=b.getAttribute('data-where')+'에 쓰는 댓글';w.hidden=false;});});
var sq=q('[data-bdq]');if(sq)sq.addEventListener('input',function(){var v=sq.value.trim().toLowerCase();qa('[data-symrow]').forEach(function(r){r.hidden=v&&r.getAttribute('data-symrow').toLowerCase().indexOf(v)<0;});});
qa('[data-win="where"]').forEach(function(w){w.addEventListener('click',function(e){if(e.target===w||e.target.closest('[data-win-close]'))w.hidden=true;});});
})();</script>"""


def body(member):
    """제목 줄 아래 본문 — 자리 거르기 → `댓글 n` → 안내 상자 → 목록 → 더 보기 → 신고 띠."""
    rows = "".join(row(k, src, c, member) for k, (src, c) in enumerate(feed()))
    more = (f'<button type="button" data-bdmore style="{dk.FOLD_BTN}width:100%;"><span></span> {dk.ACC_CHEV}</button>')
    return (f'<div data-design="2" style="font-family:var(--report-font);">{CSS}{rooms()}{mc.PAGE_CSS}'
            f'<div class="comments is-open cc-page"><div class="cc-page-h bd-h">댓글 <span class="cc-n">{TOTAL["all"]:,}</span></div>'
            f'{mc.guard()}<ol class="cv-list bd-list">{rows}</ol>{more}{mc.fss_band()}</div></div>')


def build(name, member):
    p = open(mc.BASE, encoding="utf-8").read()
    p = re.sub(r'(<h3 class="post-title">)[^<]*(</h3>)', r"\g<1>토론\g<2>", p, count=1)
    op = '<div class="post-body entry-content">'
    a = p.index(op) + len(op)
    e = p.index('</div><div class="post-share-buttons', a)
    p = p[:a] + mc.CSS + mc.CC_CSS + body(member) + p[e:]
    js = (mc.JS.replace("__NICK_A__", mc.json.dumps(mc.NICK_A, ensure_ascii=False)).replace("__NICK_B__", mc.json.dumps(mc.NICK_B, ensure_ascii=False))
          .replace("__RLEFT__", str(mc.REACT_LEFT)).replace("__TOAST_PX__", mc.json.dumps({k: round(80 * (100 - s) / 100) for s, ks in mc.STK_SHRINK.items() for k in ks}))
          .replace("__STK_MAX__", str(mc.STK_MAX)).replace("__ME__", mc.json.dumps(mc.ME, ensure_ascii=False)))
    mine = JS.replace("__TOTAL__", mc.json.dumps(TOTAL)).replace("__SHOW__", str(SHOW)).replace("__STEP__", str(STEP))
    fab = f'<button class="cv-fab" type="button" aria-label="글쓰기"{"" if member else " data-guest"}>{mc.PENCIL}</button>'
    # 하단 메뉴 = 테마 메뉴 첫 줄 6칸(홈 · 리포트 · 종목 · 전망 · 핫이슈 · 토론), 토론 칸 켜짐
    nav = (mi.NAV_CSS + mi.theme_tabbar()
           + "<script>setTimeout(function(){var a=document.querySelector(\".as-tabbar a[data-tab='board']\");if(a)a.classList.add('on');},0);</script>")
    p = re.sub(r"<nav[^>]*as-tabbar[^>]*>.*?</nav>", "", p, count=1, flags=re.S)
    p = p.replace("</body>", fab + mc.windows(member, False) + (where_win() if member else "") + js + mine + nav + "</body>", 1)
    p = re.sub(r"<title>[^<]*</title>", f"<title>토론 모아보기{'' if member else ' · 로그인 전'} — 목업</title>", p, count=1)
    mc.write_out(name, p)


def main():
    build("mock_board.html", True)
    build("mock_board-guest.html", False)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
