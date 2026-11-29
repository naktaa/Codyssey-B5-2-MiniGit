# TASK-003: PATH (무방향 최단 경로 + 사전순 최소)

상태: 완료 · 기준 SHA: `98f5b62` · 다음: 없음

## 목표와 완료 기준

- 목표: `path <c1> <c2>`가 커밋-부모 연결을 무방향으로 본 최단 경로를 출력하고, 동률이면 사전순 최소 경로, 없으면 `No path` (REQ-009)
- 완료 기준(사용자 테스트):
  1. C++: `./build/graph`의 모든 줄이 `(기대: ...)`와 같음
  2. 8절 흐름 후 `path <h2> <h3>` → `Path: <h2> -> <h1> -> <h3>`, `path <h1> <h1>` → `Path: <h1>`
  3. 빈 HEAD에서 만든 브랜치의 루트 커밋과 main 커밋 사이 `path` → `No path`
  4. `path <h1>` → `Invalid args`, `path <h1> zzzzzz` → `Unknown commit: zzzzzz`, INIT 전 `path a b` → `Not initialized`
  5. `python3.12 scripts/demo3.py` 전 단계 통과
- 안 할 것: merge 명령(TASK-006), 접두어 hash 검색

## 계획 (승인본)

- 구현할 함수(사용자, C++): `shortest_path(graph, from, to)` — from부터 to까지의 hash 목록. from == to면 `[from]`, 경로가 없으면 빈 목록
- 지킬 규칙:
  - 간선은 `parents`(자식 → 부모)에만 있으므로 무방향 이웃을 양쪽으로 만듦
  - 최단(간선 수)이 먼저이고, 길이가 같을 때만 사전순. "매번 가장 작은 이웃으로 가기"만으로는 더 긴 길로 빠질 수 있음(확인 케이스 3)
  - hash 길이가 모두 같아(6자리) 경로 문자열 사전순 = 앞 hash부터 하나씩 비교한 순서
  - `sort`·`priority_queue`·그래프 라이브러리 금지, O(V+E) 목표
- Claude: `Graph.h` 선언·계약 주석, `Graph.cpp` 빈 본문, `graph_test.cpp` PATH 확인 케이스 → 사용자 통과 후 `python/graph.py` 포팅, `python/main.py` `path` 분기, `scripts/demo3.py`, 문서(`README.md` 상태, `study-note.md` PATH 절, `demo-scenario.md`)
- 출력 형식: `Path: a -> b -> c`(8절 예시), 같은 커밋이면 `Path: a`
- 리뷰: 원하면

## 진행 기록

- C++ 뼈대(Claude): `Graph.h` 선언·계약 주석, `Graph.cpp` 빈 본문, `graph_test.cpp` PATH 확인 10줄(분기·동률 다이아몬드·짧은 길이 우선·연결 안 됨). sanitizer 빌드 성공, 경고는 빈 본문의 unused parameter 3개뿐(구현하면 사라짐). 출력은 전부 `[]`.
- C++ 실습(사용자): `shortest_path`를 양방향 edges + `to`에서 BFS 거리표(dist가 visited 겸용) + `from`에서 거리 1 작은 이웃 중 최소 hash로 전진하는 방식으로 구현. 코칭 리뷰로 무한 루프(`min("", x)`는 항상 `""`), BFS의 parents 단방향, `res` 미기록, 경로 없음 가드 누락을 짚었고, 사용자 요청으로 수정 코드 블록을 제시, 사용자가 반영. `./build/graph` 전 줄 기대값 일치, 경고·sanitizer 오류 없음(Claude 확인).
- 포팅(Claude): 사용자 로직을 `python/graph.py` `shortest_path`로 옮김(C++ `dist[to]`=1 시작은 0 시작으로, 동작 동일). `main.py`에 `path` 분기(인자 2개, `get_commit` 두 번, `No path`/`Path: a -> b`). C++ 케이스 + 고립 루트 11/11, `execute` 경유 출력·에러 확인, `ast.parse` 통과.
- 시연(Claude): `scripts/demo3.py` 24단계(분기 그래프 PATH 12 + No path 6 + 에러 6). 파이프 24/24, 기대값을 틀리면 해당 단계 ✗·실패 표시. demo1 15/15·demo2 19/19 회귀 없음. 동률 케이스는 merge가 없어 시연에 넣지 못함(TASK-006에서). 학습 파일 3절·4-6·6·7절·부록, `demo-scenario.md` TASK-003 절 추가.
- 테스트(사용자, 2026-11-29): 시연 `demo3.py`와 직접 입력 확인, 문제 없음 → 완료 처리.

## 결과

- 된 것: PATH(무방향 최단 경로, 동률이면 사전순 최소, 없으면 `No path`). 사용자가 C++(`cpp-practice/Graph.cpp`)로 goal 기준 BFS 거리표 + 최소 이웃 전진 방식을 직접 구현 → Claude가 `python/graph.py`로 포팅, `python/main.py` `path` 분기, 시연 `scripts/demo3.py` 24단계.
- 남은 것: 동률(사전순) 시연은 merge가 생기는 TASK-006에서.
- 학습 파일: [study-note.md](/docs/study-note.md) 3절(PATH 개념), 4-6절.
