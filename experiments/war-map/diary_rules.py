"""전장 일지 낱말 규칙 — 규칙 · 통과 예문 · 걸림 예문을 한 자리에.

규칙을 고칠 때는 예문부터 더하고 `python diary_rules.py` 로 확인한다(하나라도 틀리면 종료 코드 1).
한국어는 낱말이 붙어 쓰여서 글자 조각으로 찾으면 다른 낱말 속 글자가 걸린다(`실적의` 속 `적의`).
그래서 낱말 첫 글자가 될 말은 앞에 한글이 붙지 않을 때만 잡는다(`(?<![가-힣])`).
"""
import re
import sys

NOT_AFTER_HANGUL = r"(?<![가-힣])"

# 금지 낱말 — 전장 비유는 움직임 · 분위기에만(적 · 죽음 · 피 · 부상 X), 매매 권유 X
FORBID = (NOT_AFTER_HANGUL + r"적(?:군|의|진)"
          r"|사망|전사(?!적)|죽음|죽었|죽어"
          r"|" + NOT_AFTER_HANGUL + r"피[를가]"
          r"|테러|사세요|파세요|팔아라")

# (글, 걸려야 할 낱말 목록) — 빈 목록 = 통과해야 함
EXAMPLES = [
    ("연기 속에서도 실적의 향방을 찾아야 한다.", []),
    ("성적의 무게가 전선을 눌렀다.", []),
    ("목적의식이 분명한 병사들이다.", []),
    ("적의 진지로 돌진했다.", ["적의"]),
    ("(적의 포화) 속에서 버틴다.", ["적의"]),
    ("적진 한가운데로 나아갔다.", ["적진"]),
    ("적군이 몰려왔다.", ["적군"]),
    ("병사들이 피를 흘렸다.", ["피를"]),
    ("숨을 죽인 채 지켜본다.", []),
    ("모두 숨죽여 지켜본다.", []),
    ("전사적 대응에 나섰다.", []),
    ("용감한 전사가 앞장섰다.", ["전사"]),
    ("지금 사세요.", ["사세요"]),
    ("죽음의 계곡을 지났다.", ["죽음"]),
]


# 지수 방향 · 크기 대조 — 코드가 일봉으로 센 등락(일지 첫 칸의 승리 · 패배)과 시황 글이 적은 기준 지수 등락이 다르면 내지 않는다.
# 12-12 주간 편: 야후에 금요일 일봉이 없어 한 주를 +2.09%(승리)로 셈 — 시황 글은 `코스피는 … 3.38% 하락`.
INDEX_NAME = {"kr": r"코스피(?!200)", "us": r"S&P ?500"}
UP = r"상승|급등|반등|올[랐라]|오른|강세"
DOWN = r"하락|급락|내[렸린려]|떨어|약세|밀려"
INDEX_ROW = r"\s?(?:\([^)\n]{0,12}\))?\s?[0-9][0-9,]*\.?[0-9]*\s?([▲▼])\s?([0-9]+\.?[0-9]*)\s?%(?!p)"   # 이름 (설명)지수 값 ▲▼등락% — `코스피보다 ▲4.74%` · `%p` 는 아님
INDEX_TOL = 0.05   # %p — 글은 소수 둘째 자리까지 적음


def index_in_text(text, mkt):
    """시황 글에서 기준 지수의 첫 `○○% 상승 · 하락` → (부호 붙은 등락, 근거 글) · 못 찾으면 (None, None)."""
    for m in re.finditer(INDEX_NAME[mkt] + r"[^.\n]{0,25}?([0-9][0-9,]*\.?[0-9]*)\s*%\s*([가-힣]{0,6})", text or ""):
        w, v = m.group(2), float(m.group(1).replace(",", ""))
        if re.match(UP, w):
            return v, m.group(0)
        if re.match(DOWN, w):
            return -v, m.group(0)
    m = re.search(INDEX_NAME[mkt] + INDEX_ROW, text or "")   # 평일 편 = 문장 대신 지수 표 줄(`코스피5,131.24 ▲1.32%`)
    if m:
        return (1 if m.group(1) == "▲" else -1) * float(m.group(2)), m.group(0)
    return None, None


def index_mismatch(text, mkt, ret):
    """다르면 설명 글, 같거나 글에 없으면 None."""
    v, hit = index_in_text(text, mkt)
    if v is None or ret is None:
        return None
    if abs(v - ret) <= INDEX_TOL:
        return None
    return f"코드 {ret:+.2f}% · 시황 글 「{hit.strip()}」"


INDEX_EXAMPLES = [   # (글, 시장, 코드 등락, 걸려야 하나)
    ("이번 주 코스피는 외국인의 거센 매도세에 3.38% 하락한 반면", "kr", 2.09, True),
    ("이번 주 코스피는 외국인의 거센 매도세에 3.38% 하락한 반면", "kr", -3.38, False),
    ("AI 자금난 우려에 코스피 5.36% 급락, 매도 사이드카 발동", "kr", -5.36, False),
    ("코스피 2.00% 상승", "kr", 2.0, False),
    ("코스피 2.00% 상승", "kr", -2.0, True),
    ("S&P 500은 3.16% 하락했고", "us", -3.16, False),
    ("나스닥 1.18% 하락", "us", 0.3, False),          # 기준 지수(S&P 500) 아님 — 대조 안 함
    ("코스피200 선물 1.2% 상승", "kr", -0.8, False),   # 코스피200 은 코스피 아님
    ("S&P 500 (대형주)6,984.58 ▼1.15%나스닥 (기술주)23,308.75 ▼1.18%", "us", -1.15, False),   # 평일 편 지수 표
    ("S&P 500 (대형주)6,984.58 ▼1.15%나스닥 (기술주)23,308.75 ▼1.18%", "us", 0.4, True),
    ("코스피5,131.24 ▲1.32%", "kr", -1.3, True),
    ("헬스케어 코스피보다 ▲4.74%", "kr", 1.32, False),             # 업종 표의 `코스피보다` 는 지수 줄 아님
    ("테슬라TSLAS&P 500과 반대로 상승▲3.84%", "us", -1.15, False),
    ("메타METAS&P 500보다 ▼2.95%p 더 하락▼4.10%", "us", -1.15, False),
]


def forbid_hits(text):
    return sorted(set(re.findall(FORBID, text or "")))


def where(text, hits):
    """걸린 낱말이 든 문장 — 고쳐 쓰기 지시에 그대로 보여 준다(낱말만 주면 모델이 어디를 고칠지 몰라 같은 글을 다시 씀)."""
    out = []
    for s in re.split(r"(?<=[.!?])\s+|\n", text or ""):
        if any(h in s for h in hits) and re.search(FORBID, s):
            out.append(s.strip())
    return out


def describe(text):
    """검사 설명 칸 — `적의 — 「적의 진지로 돌진했다.」`"""
    hits = forbid_hits(text)
    if not hits:
        return "없음"
    return ", ".join(hits) + " — " + " / ".join(f"「{s}」" for s in where(text, hits))


def selftest():
    bad = []
    for text, want in EXAMPLES:
        got = forbid_hits(text)
        if got != sorted(want):
            bad.append(f"  {text} → 걸림 {got or '없음'} (기대 {want or '없음'})")
    for text, mkt, ret, want in INDEX_EXAMPLES:
        got = index_mismatch(text, mkt, ret) is not None
        if got != want:
            bad.append(f"  [지수] {text} ({mkt} {ret:+}) → {'걸림' if got else '통과'} (기대 {'걸림' if want else '통과'})")
    print(f"낱말 규칙 예문 {len(EXAMPLES)}개 · 지수 대조 예문 {len(INDEX_EXAMPLES)}개 · 틀림 {len(bad)}")
    print("\n".join(bad))
    return not bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(0 if selftest() else 1)
