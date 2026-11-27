"""정렬 알고리즘 직접 구현 (sorted(), list.sort() 미사용).

병합 정렬(merge sort)을 사용한다.
- 시간복잡도: 평균 O(n log n), 최악 O(n log n) — 입력 상태와 무관하게 항상 반씩 나눈다.
- 공간복잡도: O(n) — 병합할 때 보조 리스트가 필요하다.
- 안정 정렬(stable): 키가 같으면 왼쪽 원소를 먼저 가져오므로(<=) 원래 순서가 유지된다.
"""

from typing import Callable, Sequence, TypeVar

T = TypeVar("T")
K = TypeVar("K")


def merge_sort(items: Sequence[T], key: Callable[[T], K]) -> list[T]:
    """key 함수로 뽑은 값을 기준으로 오름차순 정렬한 새 리스트를 돌려준다.

    비교 기준을 key 함수로 주입하므로 날짜/작성자 등 기준을 자유롭게 바꿀 수 있다.
    원본 시퀀스는 변경하지 않는다.
    """
    keyed = [(key(item), item) for item in items]
    return [item for _, item in _merge_sort_keyed(keyed)]


def _merge_sort_keyed(pairs: list) -> list:
    """(키, 값) 쌍 리스트를 재귀적으로 나눈 뒤 병합한다."""
    if len(pairs) <= 1:
        return pairs
    middle = len(pairs) // 2
    left = _merge_sort_keyed(pairs[:middle])
    right = _merge_sort_keyed(pairs[middle:])
    return _merge(left, right)


def _merge(left: list, right: list) -> list:
    """정렬된 두 리스트를 하나로 합친다. 키가 같으면 left 쪽을 먼저 넣어 안정성을 지킨다."""
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i][0] <= right[j][0]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged
