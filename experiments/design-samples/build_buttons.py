"""버튼 테두리 시안 — 실행 버튼 테두리 1px(지금 규칙) vs 2px 를 실제 자리 다섯 곳에 같이 그린다.

    python experiments/design-samples/build_buttons.py   → output/mock_buttons.html (목업 목록 `발행 예정` 칸 `버튼 공통 규칙`)

자리: 캐릭터 알림창 · 그룹 편집 창(관심 종목) · 그룹 지우기 확인 창 · 관심 편집 바(화면 아래) · 페이지 버튼(글 더 보기 · 홈 화면에 추가).
물러서는 버튼(아니요 · 취소 · 전체 삭제)은 두 안 모두 연한 테두리 #E2E8F0 · 회색 글자 · 보통 굵기 — 캐릭터 알림창 그대로.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.path.insert(0, os.path.join(EXP, "comments"))
import design_kit as dk  # noqa: E402
import mock_comments as MC  # noqa: E402  캐릭터 알림창 CSS 를 그대로 가져온다

OUT = os.path.join(HERE, "output")
STK = "../../comments/output/stickers"

ALERT_CSS = "\n".join(l for l in MC.CSS.split("\n") if l.startswith((".cv-toast", "@keyframes t", ".cv-tbtns", ".cv-tdlg")))

CSS = """<style>
.bt-var{display:flex;gap:8px;margin:0 0 6px;}
.bt-var a{flex:1;padding:8px 0;border:1px dashed #A78BFA;border-radius:8px;background:#F5F3FF;color:#5B21B6;font-size:14px;line-height:20px;text-align:center;text-decoration:none;}
.bt-var a[aria-current="true"]{background:#5B21B6;border-color:#5B21B6;color:#fff;font-weight:700;}
.bt-what{margin:0 0 22px;font-size:14px;line-height:20px;color:#6B7280;word-break:keep-all;}
.bt-sec{margin:0 0 30px;}
.bt-h{margin:0 0 10px;font-size:15px;line-height:22px;font-weight:700;color:#111;}
.bt-stage{position:relative;padding:20px 16px;border-radius:12px;background:rgba(15,23,42,.45);}
.bt-stage.bt-plain{background:#F8FAFC;}
/* 캐릭터 알림창을 제자리(가운데 고정)에서 꺼내 칸 안에 그린다 */
.bt-stage .cv-toast{position:static;transform:none;margin:0 auto;animation:none;opacity:1;}
.bt-box{background:#fff;border-radius:12px;overflow:hidden;}
.bt-head{display:flex;align-items:center;justify-content:space-between;padding:12px 12px 12px 18px;border-bottom:1px solid #E2E8F0;font-size:19px;line-height:28px;font-weight:700;color:#111;}
.bt-x{width:32px;height:32px;border:1px solid #E2E8F0;border-radius:8px;display:flex;align-items:center;justify-content:center;}
.bt-body{padding:14px 18px 18px;}
.bt-row{display:flex;gap:8px;}
.bt-in{flex:1 1 auto;min-width:0;height:44px;box-sizing:border-box;border:1px solid #CBD5E1;border-radius:8px;padding:0 12px;font:inherit;font-size:16px;color:#9CA3AF;display:flex;align-items:center;}
.bt-line{display:flex;align-items:center;gap:10px;padding:10px 0;border-top:1px solid #E2E8F0;margin-top:14px;font-size:16px;line-height:24px;font-weight:700;color:#111;}
.bt-line i{font-style:normal;font-weight:400;font-size:14px;color:#6B7280;}
.bt-ren{margin-left:auto;padding:5px 11px;border:1px solid #CBD5E1;border-radius:8px;background:#fff;font:inherit;font-size:14px;line-height:20px;color:#333;}
.bt-p{margin:0 0 18px;font-size:16px;line-height:26px;color:#333;word-break:keep-all;}
/* 두 종류 — 실행 = 흰 바탕 · #111 테두리 · 굵게(두께만 안마다), 물러서기 = #E2E8F0 · 회색 · 보통 */
.go,.back{box-sizing:border-box;border-radius:8px;background:#fff;font:inherit;cursor:pointer;text-align:center;}
.go,.cv-tdlg .cv-tbtns .go{border:1px solid #111;box-shadow:inset 0 0 0 var(--bx) #111;color:#111;font-weight:700;}   /* 2px = 테두리 1 + 안쪽 1 — 버튼 크기는 두 안 같게 */
.back{border:1px solid #E2E8F0;color:#6B7280;font-weight:400;}
.b-add{flex:none;height:44px;padding:0 16px;font-size:15px;line-height:22px;}
.b-wide{flex:1 1 0;height:48px;font-size:16px;line-height:24px;}
.b-more{display:block;margin:0 auto;padding:9px 42px;font-size:14px;line-height:20px;}
.b-a2hs{display:block;width:100%;margin-top:12px;padding:10px 12px;font-size:16px;line-height:24px;}
.bt-bar{display:flex;gap:10px;padding:10px 0 0;}
.bt-a2hs{padding:16px;border:1px solid #E2E8F0;border-radius:12px;background:#fff;}
.bt-a2hs b{display:block;font-size:16px;line-height:24px;color:#111;}
.bt-a2hs span{display:block;font-size:14px;line-height:20px;color:#6B7280;}
</style>"""

X = '<span class="bt-x"><svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true"><path d="M2 2l10 10M12 2 2 12" stroke="#111" stroke-width="2" stroke-linecap="round"/></svg></span>'


def sec(title, inner, plain=False):
    return f'<div class="bt-sec"><p class="bt-h">{title}</p><div class="bt-stage{" bt-plain" if plain else ""}">{inner}</div></div>'


def body():
    alert = ('<div class="cv-toast cv-tdlg tdv-mid tbA" style="max-width:326px;">'
             f'<span class="tc"><img src="{STK}/c_up_tablet.webp" alt="" width="80" height="80" style="width:80px;height:80px;"></span>'
             '<span class="tt">로그인이 필요한<br>서비스입니다.</span>'
             '<span class="cv-tbtns"><button class="cv-tno back" type="button">아니요</button><button class="cv-tyes go" type="button">로그인하기</button></span></div>')
    group = ('<div class="bt-box"><div class="bt-head">그룹 편집' + X + '</div><div class="bt-body">'
             '<div class="bt-row"><span class="bt-in">새 그룹 이름</span><button class="go b-add" type="button">추가</button></div>'
             '<div class="bt-line">빅테크 <i>5</i><button class="bt-ren" type="button">이름 바꾸기</button></div></div></div>')
    confirm = ('<div class="bt-box" style="max-width:400px;margin:0 auto;"><div class="bt-head">‘금융’ 그룹을 지울까요?' + X + '</div><div class="bt-body">'
               '<p class="bt-p">그룹만 지워집니다. 담긴 종목 1개는 관심 종목과 다른 그룹에 그대로 남습니다.</p>'
               '<div class="bt-row"><button class="back b-wide" type="button">취소</button><button class="go b-wide" type="button">지우기</button></div></div></div>')
    bar = '<div class="bt-bar"><button class="back b-wide" type="button">전체 삭제</button><button class="go b-wide" type="button">완료</button></div>'
    page = ('<button class="go b-more" type="button">글 더 보기</button><div style="height:20px;"></div>'
            '<div class="bt-a2hs"><b>Newfact 를 홈 화면에</b><span>앱처럼 바로 열 수 있습니다</span>'
            '<button class="go b-a2hs" type="button">홈 화면에 추가</button></div>')
    var = ('<div class="bt-var"><a href="?v=1" data-v="1">A안 1px (지금 규칙)</a><a href="?v=2" data-v="2">B안 2px</a></div>'
           '<p class="bt-what">실행 버튼 테두리 두께만 다릅니다. 물러서는 버튼(아니요 · 취소 · 전체 삭제)은 두 안 같음.</p>')
    js = ("<script>(function(){var v=/[?&]v=2/.test(location.search)?'2':'1';document.documentElement.style.setProperty('--bx',(v-1)+'px');"
          "document.querySelectorAll('[data-v]').forEach(function(a){a.setAttribute('aria-current',a.getAttribute('data-v')===v);});})();</script>")
    return (CSS + "<style>" + ALERT_CSS + "</style>" + var
            + sec("캐릭터 알림창 (로그인 · 프로필 · 답글 지우기)", alert)
            + sec("창 — 관심 종목 그룹 편집", group)
            + sec("확인 창 — 그룹 지우기 · 모두 빼기", confirm)
            + sec("화면 아래 편집 바 — 관심 종목 편집", bar, plain=True)
            + sec("페이지 버튼 — 글 목록 `글 더 보기` · 홈 화면에 추가 안내", page, plain=True)
            + js)


def main():
    os.makedirs(OUT, exist_ok=True)
    path = dk.write_mock(dk.WRAP_OPEN + body() + dk.WRAP_CLOSE, os.path.join(OUT, "mock_buttons.html"), "버튼 테두리 시안")
    print(f"[버튼 시안] {path}")


if __name__ == "__main__":
    main()
