"""정렬 알고리즘 모듈. 표준 정렬 API(sorted, list.sort)를 쓰지 않고 직접 구현한다."""

from typing import Callable, TypeVar

T = TypeVar("T")


def merge_sort(items: list[T], key: Callable[[T], object]) -> list[T]:
    """key 기준 오름차순으로 정렬한 새 리스트를 돌려준다(입력은 바꾸지 않음).

    - 시간복잡도: 평균·최악 모두 O(n log n) (반씩 나누는 깊이 log n, 깊이마다 합치기 O(n))
    - 추가 메모리: O(n) (합칠 때 새 리스트를 만든다)
    - 안정 정렬: key가 같은 원소는 입력 순서를 유지한다
    """
    if len(items) <= 1:
        return list(items)

    mid = len(items) // 2
    left = merge_sort(items[:mid], key)
    right = merge_sort(items[mid:], key)

    return _merge(left, right, key)


def _merge(left: list[T], right: list[T], key: Callable[[T], object]) -> list[T]:
    """정렬된 두 리스트를 하나의 정렬된 리스트로 합친다."""
    merged = []
    i = 0
    j = 0

    while i < len(left) and j < len(right):
        # 같을 때(<=) 왼쪽을 먼저 넣어야 원래 앞에 있던 원소가 앞에 남는다(안정 정렬).
        if key(left[i]) <= key(right[j]):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    # 한쪽이 먼저 끝나면 남은 쪽은 이미 정렬되어 있으므로 그대로 붙인다.
    merged.extend(left[i:])
    merged.extend(right[j:])

    return merged
