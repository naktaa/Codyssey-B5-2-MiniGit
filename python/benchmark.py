"""정렬 알고리즘 실행 시간 비교 스크립트(보너스). 실행: python3.12 python/benchmark.py

시드를 고정한 무작위 정수 리스트를 크기별로 만들어 병합·힙·삽입 정렬의 실행 시간을 표로 출력한다.
"""

import random
import time

from sorting import heap_sort, insertion_sort, merge_sort

SIZES = [100, 500, 1000, 2000, 4000]
SEED = 42


def identity(value: int) -> int:
    """정수 자체를 비교 기준으로 쓰는 key 함수."""
    return value


def is_ascending(values: list[int]) -> bool:
    """이웃한 두 값이 모두 앞 <= 뒤이면 오름차순이다(표준 정렬 API 없이 확인)."""
    for i in range(1, len(values)):
        if values[i - 1] > values[i]:
            return False

    return True


def measure(name: str, data: list[int]) -> float:
    """data의 복사본을 name 알고리즘으로 정렬하고, 정렬에 걸린 시간(ms)을 돌려준다."""
    # 복사는 측정 밖에서 해서, 세 알고리즘이 같은 입력을 정렬하고 정렬 시간만 잰다.
    values = list(data)

    start = time.perf_counter()
    if name == "merge":
        # 병합 정렬은 새 리스트를 돌려주고, 힙·삽입 정렬은 values를 직접 바꾼다.
        values = merge_sort(values, identity)
    elif name == "heap":
        heap_sort(values, identity)
    else:
        insertion_sort(values, identity)
    elapsed_ms = (time.perf_counter() - start) * 1000

    if len(values) != len(data) or not is_ascending(values):
        raise RuntimeError(f"{name} sort failed for size {len(data)}")

    return elapsed_ms


def main() -> None:
    """크기별로 세 알고리즘의 실행 시간을 표로 출력한다."""
    rng = random.Random(SEED)
    names = ["merge", "heap", "insertion"]

    print(f"{'size':>6}  {'merge(ms)':>10}  {'heap(ms)':>10}  {'insertion(ms)':>14}")
    for size in SIZES:
        data = [rng.randint(0, 1_000_000) for _ in range(size)]
        times = [measure(name, data) for name in names]
        print(f"{size:>6}  {times[0]:>10.2f}  {times[1]:>10.2f}  {times[2]:>14.2f}")


if __name__ == "__main__":
    main()
