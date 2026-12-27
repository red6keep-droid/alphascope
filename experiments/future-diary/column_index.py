"""칼럼 발행 목록 하나로 — 손으로 낸 편(published.json, 이 폴더) + 자동으로 낸 리포트 칼럼(상태 저장소 columns-state `broker-column/published.json`).

- 자동 목록 = 환경 변수 COLUMN_AUTO_PJ 파일(GitHub 실행, 상태 저장소를 받아 둔 곳) · 없으면 로컬 git 원격 `state` 의 columns-state 에서 읽는다.
- 원격을 못 읽으면 예외 — 홈 카드 · 칼럼 목록에서 자동 편이 조용히 빠지지 않게.
- 홈 카드(publish_column.push_home) · 칼럼 목록 페이지(render_column_list) · 다음 편 캐릭터 · 최근 묶음(column_draft)이 모두 이것을 읽는다.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.append(os.path.join(ROOT, "experiments"))
import state_git  # noqa: E402
PJ = os.path.join(HERE, "published.json")
AUTO_PATH = "broker-column/published.json"


def manual():
    return json.load(open(PJ, encoding="utf-8")) if os.path.exists(PJ) else {}


def auto():
    p = os.environ.get("COLUMN_AUTO_PJ")
    if p:
        return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    subprocess.run(["git", "-C", ROOT, "fetch", "-q", "state", "columns-state"], check=True)
    try:   # 방금 받았으니 다시 읽고(fresh), 파일이 없을 때만 빈 값 — 그 밖의 실패는 멈춘다(strict)
        t = state_git.text(f"state/columns-state:{AUTO_PATH}", ROOT, fresh=True, strict=True)
    except RuntimeError as e:
        raise RuntimeError(f"자동 칼럼 목록을 못 읽음: {e}") from None
    return json.loads(t) if t is not None else {}   # 없음 = 아직 자동 편이 없다


def all_published():
    """손 편 다음에 자동 편(같은 날이면 뒤에 적힌 편이 먼저 — columns_json · rows_of 규칙). `gone`(내린 날)이 있는 편은 뺀다 — 기록 줄은 남긴다."""
    return {k: v for k, v in {**manual(), **auto()}.items() if not v.get("gone")}
