"""내가 생각한 전망 시나리오 — 처음 한 번 받는 동의 창 시안 (output/mock_myfc_consent.html).

    python experiments/my-forecast/mock_consent.py

창 = 모의투자 순위 참가 창과 같은 부품(mock_my_page.confirm_pop). 지금 등록 창의 글은 발행 스크립트(publish_forecast_page.kit)에서 읽는다.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import publish_forecast_page as P  # noqa: E402

pop = P.MYP.MY.confirm_pop
SEE = "동의하지 않아도 다른 회원의 전망은 그대로 볼 수 있습니다."
KEEP = "전망의 대상 · 방향 · 폭 · 기간 · 자신감 · 고른 이유 · 쓴 글 · 등록한 때와 판정 결과를 서버에 보관하고, 전망을 보여 주고 점수와 라벨을 매기는 데 씁니다."
SHOW = "전망과 판정 결과 · 점수 · 라벨은 별명 · 프로필 그림과 함께 누구나 볼 수 있습니다."
A_SEND = pop("a1", "이 시나리오로<br>등록할까요?", "up_walk", [KEEP, SHOW, "올린 시나리오는 고치거나 지울 수 없고, 탈퇴하면 바로 지워집니다.", SEE], "동의하고 등록")
A_REACT = pop("a2", "내 생각을<br>남길까요?", "up_walk", ["어느 전망에 어떤 버튼을 눌렀는지 서버에 보관하고, 버튼마다 합계를 보여 주는 데 씁니다.", "누가 눌렀는지는 다른 사람에게 보이지 않습니다.",
                                                "탈퇴하면 누가 눌렀는지는 바로 지워지고 합계만 남습니다.", SEE], "동의하고 누르기")
B_ONE = pop("b1", "전망 시나리오를<br>시작할까요?", "up_walk", [KEEP, SHOW, "다른 회원의 전망에 누른 생각 버튼 · 좋아요 · 싫어요도 보관하고, 합계만 보여 줍니다.",
                                                    "올린 시나리오는 고치거나 지울 수 없습니다.", "탈퇴하면 바로 지워지고, 누른 버튼은 합계만 남습니다.", SEE], "동의하고 시작")


def flat(h):
    """떠 있는 창 → 화면에 놓인 상자(시안끼리 나란히 보려고)."""
    h, n = re.subn(r'(<div data-mi-pop="[^"]*") hidden style="[^"]*"', r'\1 style="display:flex;justify-content:center;padding:24px 16px;border-radius:12px;background:rgba(15,23,42,.45);"', h, count=1)
    if n != 1:
        sys.exit("[동의 창] 확인 창의 꼴이 바뀜")
    return h


def part(name, when, h):
    return f'<h3 style="margin:36px 0 4px;font-size:19px;line-height:28px;font-weight:700;color:#111;">{name}</h3><p style="margin:0 0 12px;font-size:16px;line-height:24px;color:#6B7280;word-break:keep-all;">{when}</p>{flat(h)}'


def main():
    now = P.kit(True)["pops"]["send"]
    css = "".join(l for l in re.findall(r"[^\n]*\n", P.M.mc.CSS) if re.search(r"cv-tdlg|cv-tbtns|cv-tno|cv-tyes", l)).replace("<style>", "")
    body = (f"<style>{css}</style>"
            + part("A안 (추천) — 처음 등록할 때", "지금 등록 창에 동의를 합친 창. 두 번째 등록부터는 지금 창", A_SEND)
            + part("A안 (추천) — 생각 버튼 · 좋아요 · 싫어요를 처음 누를 때", "두 번째부터는 창 없이 바로 눌림", A_REACT)
            + part("B안 — 등록이든 버튼이든 처음 한 번", "이 창에 동의한 뒤, 등록할 때는 지금 창이 한 번 더 뜸", B_ONE)
            + part("지금 — 등록할 때마다", "동의 걸음 없음", now))
    print("[동의 창] 목업", P.dk.write_mock(body, os.path.join(P.OUT, "mock_myfc_consent.html"), "전망 시나리오 동의 창"))


if __name__ == "__main__":
    main()
