"""칼럼 발행 목록 하나로 — 손으로 낸 편(published.json, 이 폴더) + 자동으로 낸 리포트 칼럼(상태 저장소 columns-state `broker-column/published.json`).

- 자동 목록 = 환경 변수 COLUMN_AUTO_PJ 파일(GitHub 실행, 상태 저장소를 받아 둔 곳) · 없으면 로컬 git 원격 `state` 의 columns-state 에서 읽는다.
- 원격을 못 읽으면 예외 — 홈 카드 · 칼럼 목록에서 자동 편이 조용히 빠지지 않게.
- 홈 카드(publish_column.push_home) · 칼럼 목록 페이지(render_column_list) · 다음 편 캐릭터 · 최근 묶음(column_draft)이 모두 이것을 읽는다.
"""
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PJ = os.path.join(HERE, "published.json")
AUTO_PATH = "broker-column/published.json"


def manual():
    return json.load(open(PJ, encoding="utf-8")) if os.path.exists(PJ) else {}


def auto():
    p = os.environ.get("COLUMN_AUTO_PJ")
    if p:
        return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    subprocess.run(["git", "-C", ROOT, "fetch", "-q", "state", "columns-state"], check=True)
    r = subprocess.run(["git", "-C", ROOT, "show", f"state/columns-state:{AUTO_PATH}"], capture_output=True, text=True)
    if r.returncode:
        if "does not exist" in r.stderr or "exists on disk, but not in" in r.stderr:
            return {}   # 아직 자동 편이 없다
        raise RuntimeError(f"자동 칼럼 목록을 못 읽음: {r.stderr.strip()[:200]}")
    return json.loads(r.stdout)


def all_published():
    """손 편 다음에 자동 편(같은 날이면 뒤에 적힌 편이 먼저 — columns_json · rows_of 규칙)."""
    return {**manual(), **auto()}
