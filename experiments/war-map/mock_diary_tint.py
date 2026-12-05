"""만화로 보는 증시시황 펼친 칸 바탕 색 시안 — 다크 모드 회색에 캐릭터 테마 색을 2 · 5 · 10% 섞기.

    python experiments/war-map/mock_diary_tint.py

- 바탕 = 색 없는 다크 모드 회색 #161616(블로그에 다크 모드가 없어 흔한 값). 섞는 색 = 시황 장 분위기 테마 색(story_render.MOOD_THEME solid):
  하락이 = 파랑 #2563EB · 상승이 = 주황 #EA580C · 분석이 = 보라 #7C3AED.
- 원 × 닫기(#333333) · 접기(#2A2A2A)도 회색에서 같은 비율로 섞음(바탕만 물들고 단추가 회색으로 남으면 따로 놀아서). 맨 위에 지금 네이비 #0F1626 을 견줌으로 하나.
- 출력: output/mock_diary_tint.html (커밋 안 함). AI 0 · 네트워크 0.
"""
import os

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "output", "mock_diary_tint.html")

BG, XBTN, FOLD = "#161616", "#333333", "#2A2A2A"
NAVY = ("#0F1626", "#26365F", "#1F2C4E")   # 지금 펼친 칸 — 견줌
MOODS = [("하락이 · 하락한 날", "#2563EB", "img/float_down_b.gif", "칩이 식고 서버가 멈춘 날"),
         ("상승이 · 상승한 날", "#EA580C", "img/float_up_b.gif", "반도체가 다시 고지에 올랐다"),
         ("분석이 · 보합인 날", "#7C3AED", "img/float_mid_b.gif", "양쪽 진지가 서로 노려본 날")]
STEPS = (0, 2, 5, 10)


def mix(a, b, p):
    a, b = [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in (a, b)]
    return "#%02X%02X%02X" % tuple(round(x * (1 - p / 100) + y * p / 100) for x, y in zip(a, b))


def panel(color, gif, title, p):
    if p is None:
        bg, xb, fd = NAVY
        label = "견줌 = 지금 네이비"
    else:
        bg, xb, fd = mix(BG, color, p), mix(XBTN, color, p), mix(FOLD, color, p)
        label = "회색 그대로(0%)" if p == 0 else f"회색 + {p}%"
    return (f'<p class="lab">{label} · 바탕 {bg}</p>'
            f'<div class="pn" style="background:{bg};">'
            f'<div class="top"><img src="{gif}" alt=""><span>만화로 보는 증시시황</span>'
            f'<i style="background:{xb};"><svg width="14" height="14" viewBox="0 0 10 10" fill="none" stroke="#fff" stroke-width="1.4" stroke-linecap="round"><path d="M2 2l6 6M8 2L2 8"/></svg></i></div>'
            f'<h3>{title}</h3><div class="ph"></div>'
            f'<p class="tx">어제의 전장은 조용히 끝났고, 오늘 아침 진지에는 새 소식이 도착했다.</p>'
            f'<b class="fold" style="background:{fd};border-color:{fd};">접기</b></div>')


def main():
    body = []
    for name, color, gif, title in MOODS:
        body.append(f'<h2>{name}</h2>' + "".join(panel(color, gif, title, p) for p in (None,) + STEPS))
    html = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>[시안] 펼친 칸 바탕 색 2 · 5 · 10%</title><style>
body{{margin:0;background:#fff;font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo",sans-serif;color:#111;}}
.wrap{{max-width:390px;margin:0 auto;padding:16px 0 40px;}}
h1{{font-size:20px;line-height:30px;margin:0 14px 4px;}} .note{{font-size:13px;line-height:20px;color:#6B7280;margin:0 14px 8px;}}
h2{{font-size:18px;line-height:28px;margin:32px 14px 8px;}}
.lab{{font-size:13px;line-height:20px;color:#6B7280;margin:14px 14px 6px;}}
.pn{{padding:24px 14px 28px;}}
.top{{display:flex;align-items:center;gap:8px;margin:0 0 23px;}}
.top img{{width:32px;height:32px;border-radius:50%;object-fit:cover;}}
.top span{{flex:1;font-size:20px;line-height:30px;font-weight:700;color:#E5E9F2;}}
.top i{{width:30px;height:30px;border-radius:50%;display:flex;align-items:center;justify-content:center;}}
h3{{font-size:26px;line-height:36px;font-weight:800;color:#fff;margin:0 0 16px;word-break:keep-all;}}
.ph{{aspect-ratio:900/506;border:1px dashed #3A4868;border-radius:8px;}}
.tx{{font-size:17px;line-height:28px;color:#D7DCE6;margin:16px 0 20px;word-break:keep-all;}}
.fold{{display:block;height:44px;line-height:42px;border:1px solid;border-radius:8px;text-align:center;font-size:15px;color:#fff;font-weight:700;}}
</style></head><body><div class="wrap"><h1>펼친 칸 바탕 색 시안</h1>
<p class="note">다크 모드 회색 #161616 에 그날 캐릭터 테마 색을 2 · 5 · 10% 섞음. 닫기 · 접기 단추도 같은 비율. 맨 위 = 지금 네이비.</p>
{''.join(body)}</div></body></html>"""
    open(OUT, "w", encoding="utf-8").write(html)
    print(OUT)


if __name__ == "__main__":
    main()
