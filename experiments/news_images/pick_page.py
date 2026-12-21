"""사진 후보 검수표 껍데기 — 분류마다 카드 격자 · 누르면 고름 · 맨 위 저장 버튼이 고른 카드의 data-* 값을 JSON 으로 내려받는다.

부르는 곳: fetch_kogl(공공누리) · fetch_wm_gov(정부 사진). 카드 HTML 은 부르는 쪽이 만든다 — 카드는 `<label class=c><input type=checkbox data-…>` 꼴.
find_similar 의 검수표는 정답 샘플 줄 · 고른 수 표시가 있어 따로 둔다.
"""
import html


def by_topic(rows):
    """rows 를 topic 칸으로 묶는다 — 처음 나온 순서 그대로."""
    by = {}
    for r in rows:
        by.setdefault(r["topic"], []).append(r)
    return by


def topic_section(topic, n, cards):
    """분류 한 칸 — 제목(장 수) + 카드 격자."""
    return f"<h2>{html.escape(topic)} <span class=m>{n}장</span></h2><div class=g>{cards}</div>"


def page(title, note, save_name, keys, parts):
    """검수표 한 장. keys = 카드 input 의 data-* 이름(저장 JSON 칸), save_name = 내려받을 파일 이름."""
    pick = ",".join(f"{k}:i.dataset.{k}" for k in keys)
    return f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>{title}</title>
<style>body{{font-family:-apple-system,sans-serif;margin:16px;background:#fff;color:#111}}h2{{font-size:18px;margin:28px 0 10px}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}}.c{{display:flex;flex-direction:column;gap:4px;border:1px solid #E2E8F0;border-radius:10px;padding:8px;cursor:pointer}}
.c:has(input:checked){{border:2px solid #111;background:#F8FAFC}}.c img{{width:100%;height:150px;object-fit:cover;border-radius:6px}}.t{{font-size:13px;line-height:18px}}
.m{{font-size:12px;color:#64748B}}#save{{position:sticky;top:0;z-index:2;height:40px;padding:0 16px;border:1px solid #111;border-radius:8px;background:#fff;font-weight:700}}</style>
<p class=m>{note}</p>
<button id=save>고른 것 저장({save_name})</button>{"".join(parts)}
<script>document.getElementById('save').onclick=()=>{{const p=[...document.querySelectorAll('input:checked')].map(i=>({{{pick}}}));
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(p,null,1)],{{type:'application/json'}}));a.download='{save_name}';a.click();}}</script>"""
