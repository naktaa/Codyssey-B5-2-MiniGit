"""커밋 그래프 탐색 알고리즘: 위상 정렬(LOG), 조상 탐색(ANCESTORS), 최단 경로(PATH).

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


def shortest_path(commits: dict[str, Commit], start: str, goal: str) -> list[str]:
    """부모-자식 연결을 무방향으로 본 start → goal 최단 경로를 hash 목록으로 돌려준다.

    최단 경로가 여러 개면 사전순으로 가장 작은 경로. start == goal이면 [start], 경로가 없으면 빈 목록.
    1) goal에서 BFS로 모든 커밋의 "goal까지 거리"를 구한다.
    2) start부터 한 칸씩, 거리가 1 작은 이웃 중 hash가 가장 작은 것으로 간다.
    정렬 없이 최솟값만 고르므로 O(V+E). hash 길이가 모두 같아(6자리) 칸마다 작은 것을 고르면
    "h1->h2->..." 문자열 전체도 사전순 최소가 된다.
    """
    result: list[str] = []
    dist: dict[str, int] = {}
    edges: defaultdict[str, list[str]] = defaultdict(list)

    # 무방향: 연결 한 쌍마다 양쪽에 넣는다(LOG의 edges는 부모 → 자식 한쪽만).
    for h, commit in commits.items():
        for parent in commit.parents:
            edges[parent].append(h)
            edges[h].append(parent)

    # 1) goal에서 BFS. dist에 있으면 방문한 커밋이라 visited를 따로 두지 않는다.
    queue: deque[str] = deque([goal])
    dist[goal] = 0

    while queue:
        now = queue.popleft()

        for nxt in edges[now]:
            if nxt in dist:
                continue
            dist[nxt] = dist[now] + 1
            queue.append(nxt)

    # goal에서 퍼진 BFS가 start에 닿지 않았으면 연결이 없다(No path).
    if start not in dist:
        return result

    # 2) start부터 전진. 거리가 매번 1씩 줄어 되돌아갈 수 없으므로 visited가 필요 없다.
    now = start
    result.append(now)

    while now != goal:
        best = ""  # "" = 아직 후보 없음

        for nxt in edges[now]:
            # 거리가 1 작은 이웃만 최단 경로 위에 있다
            if dist[nxt] != dist[now] - 1:
                continue
            # ""는 어떤 문자열보다 작아서 비교 전에 먼저 채운다
            if best == "" or nxt < best:
                best = nxt

        now = best
        result.append(now)

    return result
