"""커밋 그래프 탐색 알고리즘: 위상 정렬(LOG), 조상 탐색(ANCESTORS).

cpp-practice/Graph.cpp(사용자 직접 구현)를 Python으로 포팅한 것이다.
그래프 라이브러리 없이 dict·list·set·deque만 쓴다.
간선은 Commit.parents(자식 → 부모, 역간선)로만 저장되어 있다.
C++의 CommitGraph.order(생성 순서)는 따로 없다. Python dict는 넣은 순서를 유지하므로 commits를 그대로 돈다.
"""

from collections import defaultdict, deque

from repository import Commit


def topological_order(commits: dict[str, Commit]) -> list[Commit]:
    """Kahn 알고리즘으로 부모가 항상 자식보다 먼저 오는 순서를 돌려준다.

    진입 차수 = 아직 출력되지 않은 부모 수. 0인 커밋부터 큐(FIFO)로 꺼낸다.
    """
    result: list[Commit] = []
    # C++ unordered_map의 []처럼 없는 키를 읽으면 0 / 빈 목록을 만든다.
    # 그래서 부모가 없는 루트(indegree에 없음)와 자식이 없는 커밋(edges에 없음)도 그대로 읽힌다.
    indegree: defaultdict[str, int] = defaultdict(int)
    edges: defaultdict[str, list[str]] = defaultdict(list)

    # parents(자식 → 부모)를 뒤집어 정방향 간선(부모 → 자식)을 만들고, 부모마다 진입 차수를 1씩 올린다.
    for h, commit in commits.items():
        for parent in commit.parents:
            indegree[h] += 1
            edges[parent].append(h)

    queue: deque[str] = deque()

    for h in commits:
        if indegree[h]:
            continue
        queue.append(h)

    while queue:
        now = queue.popleft()
        result.append(commits[now])

        for nxt in edges[now]:
            indegree[nxt] -= 1
            # 부모가 모두 나온 뒤에야 큐에 들어간다(merge 커밋은 부모 2개 모두 기다림).
            if indegree[nxt]:
                continue
            queue.append(nxt)

    return result


def ancestors(commits: dict[str, Commit], start: str) -> list[str]:
    """start에서 parents를 따라 도달 가능한 모든 조상 hash를 BFS로 돌려준다.

    자기 자신은 제외하고 가까운 순. merge로 같은 조상에 두 길로 닿아도 visited로 한 번만 넣는다.
    """
    result: list[str] = []
    queue: deque[str] = deque([start])
    visited = {start}  # 시작 커밋을 먼저 넣어 결과에서 뺀다

    while queue:
        now = queue.popleft()

        for parent in commits[now].parents:
            if parent in visited:
                continue

            # 큐에 넣는 순간 표시해야 아직 꺼내지 않은 커밋이 큐에 두 번 들어가지 않는다.
            visited.add(parent)
            result.append(parent)
            queue.append(parent)

    return result
