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


def heap_sort(items: list[T], key: Callable[[T], object]) -> None:
    """key 기준 오름차순으로 items를 제자리에서 정렬한다(새 리스트를 만들지 않고 None을 돌려줌).

    - 시간복잡도: 평균·최악 모두 O(n log n) (힙 만들기 O(n) + 루트 꺼내기 n번 × 내려보내기 O(log n))
    - 추가 메모리: O(1) (리스트 안에서 자리만 바꾸고, 내려보내기도 반복문이라 재귀 스택이 없다)
    - 불안정 정렬: 루트를 맨 뒤와 바꿀 때 key가 같은 원소의 순서가 뒤집힐 수 있다
    """
    n = len(items)

    # 자식이 있는 마지막 노드(n // 2 - 1)부터 거꾸로 내려보내면 전체가 최대 힙이 된다.
    for start in range(n // 2 - 1, -1, -1):
        _sift_down(items, start, n, key)

    # 루트(최댓값)를 정렬되지 않은 구간의 맨 뒤로 보내고, 줄어든 구간을 다시 힙으로 정리한다.
    for end in range(n - 1, 0, -1):
        items[0], items[end] = items[end], items[0]
        _sift_down(items, 0, end, key)


def _sift_down(items: list[T], start: int, end: int, key: Callable[[T], object]) -> None:
    """items[start]를 items[:end] 구간의 최대 힙 규칙에 맞는 자리까지 내려보낸다."""
    parent = start

    while True:
        # 배열로 표현한 힙에서 i번 노드의 자식은 2i+1, 2i+2번이다.
        child = 2 * parent + 1
        if child >= end:
            return

        # 두 자식 중 더 큰 쪽과 비교해야 바꾼 뒤에도 부모가 두 자식보다 크다.
        if child + 1 < end and key(items[child]) < key(items[child + 1]):
            child += 1

        if key(items[parent]) >= key(items[child]):
            return

        items[parent], items[child] = items[child], items[parent]
        parent = child


def insertion_sort(items: list[T], key: Callable[[T], object]) -> None:
    """key 기준 오름차순으로 items를 제자리에서 정렬한다(새 리스트를 만들지 않고 None을 돌려줌).

    - 시간복잡도: 평균·최악 O(n²) (원소마다 앞부분을 최대 i칸 밀어야 함), 이미 정렬된 입력은 O(n)
    - 추가 메모리: O(1) (꺼낸 원소 하나만 따로 들고 있다)
    - 안정 정렬: key가 같은 원소는 입력 순서를 유지한다
    """
    for i in range(1, len(items)):
        current = items[i]
        current_key = key(current)
        j = i - 1

        # 더 큰(>) 원소만 뒤로 민다. 같은 값 앞에서 멈춰야 원래 순서가 유지된다(안정 정렬).
        while j >= 0 and key(items[j]) > current_key:
            items[j + 1] = items[j]
            j -= 1

        items[j + 1] = current
