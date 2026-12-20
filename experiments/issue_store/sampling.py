"""검증 스크립트가 함께 쓰는 표본 뽑기."""
import numpy as np


def spaced_random(rng, gap, k, valid):
    """서로 gap 넘게 떨어진 아무 날 k개(valid = 뽑을 수 있는 날 번호들) — 섞은 순서대로 받아 기간 전체에 고르게 뽑는다.
    날짜순으로 정렬해 앞에서 자르면 앞쪽 해에 쏠린다. rng = 부르는 스크립트의 난수(스크립트마다 씨앗이 다르다)."""
    picks = []
    for i in rng.permutation(valid):
        if all(abs(i - j) > gap for j in picks):
            picks.append(i)
            if len(picks) >= k:
                break
    return np.array(picks)
