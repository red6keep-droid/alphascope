"""상승 · 하락 생각 표시 시안 — 전망 글 아래 `저도 상승이라고 생각해요` 두 버튼을 짧게 한 줄로(12-30 사용자).

    python experiments/my-forecast/mock_side_alts.py   →   output/mock_myfc_side-alts.html

고르면 mock_my_forecast.sides 를 그 꼴로 바꾸고 이 파일은 지운다.
"""
import mock_my_forecast as M

dk = M.dk

UP = dk.soft_icon("trend", bg="#FDE8E8", ink="#B91C1C")
DN = dk.soft_icon("trend_down", bg="#DCE9FC", ink="#1D4ED8")

CSS = """<style>
.sa{margin:0 0 44px;}
.sa-n{margin:0 0 4px;font-size:18px;line-height:26px;font-weight:700;color:#111;}
.sa-d{margin:0 0 14px !important;font-size:14px !important;line-height:20px !important;color:#6B7280;}
.sa-r{display:flex;align-items:center;padding:10px 0;border-top:1px solid #E2E8F0;}
.sa button{display:inline-flex;align-items:center;gap:6px;min-height:44px;margin:0;padding:0;border:0;background:none;font:inherit;font-size:15px;line-height:22px;color:#333;white-space:nowrap;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.sa button .n{font-family:var(--num);}
.sa button[aria-pressed="true"]{font-weight:700;}
.sa button[aria-pressed="true"][data-s="up"]{color:#D93025;}.sa button[aria-pressed="true"][data-s="dn"]{color:#1A73E8;}
.sa-a .sa-r{gap:20px;}
.sa-b .sa-r{gap:16px;}.sa-b .q{margin-right:auto;font-size:15px;line-height:22px;color:#6B7280;}
.sa-c .sa-r{gap:8px;}.sa-c button{flex:1 1 0;justify-content:center;border:1px solid #B5BAC0;border-radius:8px;background:#fff;}
.sa-c button[aria-pressed="true"][data-s="up"]{border-color:#D93025;background:#FFF5F5;}.sa-c button[aria-pressed="true"][data-s="dn"]{border-color:#1A73E8;background:#EFF6FF;}
.sa-e .sa-r{gap:12px;}.sa-e .bar{display:flex;flex:1;min-width:0;height:8px;gap:2px;}.sa-e .bar i{display:block;min-width:4px;border-radius:4px;}
.sa-e .bar .u{background:#ED8E87;}.sa-e .bar .d{background:#82B1F0;}
</style>"""
JS = """<script>document.querySelectorAll('.sa-r').forEach(function(r){var bs=r.querySelectorAll('button'),bar=r.querySelector('.bar');
function add(b,d){var n=b.querySelector('.n');n.textContent=+n.textContent+d;}
function draw(){if(!bar)return;bs.forEach(function(b){bar.querySelector(b.dataset.s==='up'?'.u':'.d').style.flexGrow=b.querySelector('.n').textContent;});}
bs.forEach(function(b){b.addEventListener('click',function(){var on=b.getAttribute('aria-pressed')!=='true';
bs.forEach(function(x){if(x.getAttribute('aria-pressed')==='true'){x.setAttribute('aria-pressed','false');add(x,-1);}});if(on){b.setAttribute('aria-pressed','true');add(b,1);}draw();});});draw();});</script>"""


def btn(s, n):
    word = "상승" if s == "up" else "하락"
    return f'<button type="button" data-s="{s}" aria-pressed="false" aria-label="{word}이라고 생각해요">{UP if s == "up" else DN}{word} <span class="n">{n}</span></button>'


def alt(cls, name, desc, inner):
    return f'<section class="sa {cls}"><div class="sa-n">{name}</div><p class="sa-d">{desc}</p><div class="sa-r">{inner}</div></section>'


if __name__ == "__main__":
    u, d = btn("up", 17), btn("dn", 1)
    body = CSS + "".join((
        alt("sa-a", "A · 글자만", "좋아요처럼 아이콘 · 상승 · 개수. 버튼 테두리 없음", u + d),
        alt("sa-b", "B · 질문 + 글자", "왼쪽에 짧은 질문, 오른쪽에 상승 · 하락. 버튼 테두리 없음", '<span class="q">어떻게 생각하세요?</span>' + u + d),
        alt("sa-c", "C · 버튼 2열", "지금 버튼에서 글만 짧게", u + d),
        alt("sa-e", "D · 막대", "가운데 막대로 어느 쪽이 많은지 보임. 버튼 테두리 없음", u + '<span class="bar"><i class="u"></i><i class="d"></i></span>' + d),
    )) + JS
    nf = M.name_file
    M.name_file = lambda n: "side-alts" if n == "상승 · 하락 표시 시안" else nf(n)
    M.frame("상승 · 하락 표시 시안", body, "상승 · 하락 표시 시안", back="mock_myfc_open-char.html")
