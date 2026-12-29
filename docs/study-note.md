# Mini Git: 커밋 그래프와 브랜치를 메모리에서 직접 구현하기

## 1. 한눈에 보기

**핵심:** 커밋은 부모를 가리키는 그래프(DAG)이고 브랜치는 커밋 하나를 가리키는 이름

| 기능 | 명령 | 핵심 방법 | 설명 |
| --- | --- | --- | --- |
| 저장소·브랜치 | `INIT` `BRANCH` `SWITCH` `COMMIT` | dict 2개(커밋, 브랜치) | [4-3](#4-3-저장소-상태-변화) |
| 부모 먼저 로그 | `LOG` | Kahn 위상 정렬 | [4-4](#4-4-log) |
| 조상 탐색 | `ANCESTORS` | BFS + visited | [4-5](#4-5-ancestors) |
| 최단 경로 | `PATH` | 무방향 BFS + 거리표 | [4-6](#4-6-path) |
| 검색 | `SEARCH` | 역색인 2종 | [4-7](#4-7-search) |
| 정렬 로그 | `LOG --sort-by=date\|author` | 안정 병합 정렬 | [4-8](#4-8-log---sort-by) |
| 병합 (보너스) | `MERGE` | 부모 2개인 커밋 | [4-9](#4-9-merge) |
| 파일 비교 (보너스) | `DIFF` | LCS | [4-10](#4-10-diff) |
| 정렬 비교 (보너스) | `benchmark.py` | 병합·힙·삽입 시간 측정 | [4-11](#4-11-정렬-실행-시간-비교) |

- **사용자 직접 구현:** 위상 정렬, 조상 탐색, 최단 경로를 C++([Graph.cpp](/cpp-practice/Graph.cpp))로 구현 후 Python으로 포팅
- **라이브러리 없이 구현:** 저장소, 명령 처리, 역색인, 정렬 3종, LCS
- **표준 라이브러리 사용:** `shlex`, `hashlib`, `datetime`, `dataclasses`, `collections`, 측정용 `random`·`time`
- **사용하지 않은 것:** `sorted()`, `list.sort()`, 그래프 라이브러리
- **범위 밖:** 파일 저장, merge 충돌 처리
- **관련 문서:** [시연 시나리오](/docs/demo-scenario.md), [TASK 목록](/docs/tasks/README.md)

## 2. 구조

**흐름:** `입력 한 줄 → 토큰 → 명령 분기 → 모듈 호출 → 출력 문자열`

![Mini Git 구조](/docs/images/minigit-structure.svg)

입력 해석과 출력 문구는 `main.py`, 상태는 `Repository`, 알고리즘은 별도 모듈 담당. 알고리즘 모듈은 필요한 데이터만 받아 결과를 반환하고 저장소 상태는 바꾸지 않는 구조.

| 파일 | 구성 요소 | 하는 일 | 코드 |
| --- | --- | --- | --- |
| `main.py` | `main` | 입력 반복, 종료, 에러 문구 출력 | [L177-200](/python/main.py#L177) |
| | `parse_line` | 따옴표를 고려한 토큰 분리 | [L11-17](/python/main.py#L11) |
| | `execute` | 명령 분기, 인자 검사, 출력 문구 생성 | [L31-174](/python/main.py#L31) |
| | `read_lines` | DIFF용 파일 읽기 | [L20-28](/python/main.py#L20) |
| `repository.py` | `Commit` | 커밋 노드 | [L19-27](/python/repository.py#L19) |
| | `Repository` | 커밋, 브랜치, 현재 브랜치 보관 | [L30-48](/python/repository.py#L30) |
| | `MiniGitError` | 화면에 보여 줄 에러 문구 전달 | [L14-15](/python/repository.py#L14) |
| `graph.py` | `topological_order` | 부모가 먼저 오는 커밋 목록 | [L14-49](/python/graph.py#L14) |
| | `ancestors` | 가까운 순 조상 목록 | [L52-73](/python/graph.py#L52) |
| | `shortest_path` | 사전순 최소 최단 경로 | [L76-130](/python/graph.py#L76) |
| `index.py` | `InvertedIndex` | 단어·작성자별 커밋 hash 목록 | [L12-49](/python/index.py#L12) |
| `sorting.py` | `merge_sort` | 안정 병합 정렬 | [L8-44](/python/sorting.py#L8) |
| | `heap_sort` | 비교용 힙 정렬 | [L47-84](/python/sorting.py#L47) |
| | `insertion_sort` | 비교용 삽입 정렬 | [L87-104](/python/sorting.py#L87) |
| `diff.py` | `diff_lines` | 줄 단위 비교 | [L4-44](/python/diff.py#L4) |
| `benchmark.py` | `measure`, `main` | 정렬 3종 시간 측정 | [L29-59](/python/benchmark.py#L29) |

## 3. 알아야 할 개념

미션 3절의 학습 목표 5개와 같은 순서.

### 왜 커밋 그래프는 DAG인가

**새 커밋은 이미 있는 커밋만 부모로 가리키기 때문.**

- 화살표가 항상 과거로만 향해 순환 불가능 ([L96-98](/python/repository.py#L96))
- 부모가 2개인 merge commit이 있어 트리가 아닌 DAG
- merge의 두 부모도 이미 있는 HEAD라 순환 없음 ([L119-121](/python/repository.py#L119))

### 왜 LOG에 위상 정렬을 쓰는가

**"부모가 항상 자식보다 먼저"가 위상 정렬의 정의이기 때문.**

- 진입 차수: 아직 출력되지 않은 부모 수
- Kahn 알고리즘: 진입 차수가 0인 커밋만 큐에 넣고 차례로 출력 ([L42-47](/python/graph.py#L42))
- 부모가 모두 나오기 전에는 자식이 큐에 들어갈 수 없는 구조
- 준비된 커밋이 여럿이면 큐에 들어간 순서대로 출력

생성 순서가 빠른 커밋을 먼저 고르려면 우선순위 큐 필요. 미션의 정렬 API 금지에 걸릴 수 있어 제외.

### 왜 조상과 최단 경로를 BFS로 찾는가

**가까운 커밋부터 한 단계씩 넓혀 가므로 처음 닿은 거리가 곧 최단 거리이기 때문.** 두 탐색 모두 O(V+E).

| 구분 | ANCESTORS | PATH |
| --- | --- | --- |
| 따라가는 방향 | 부모 방향만 | 부모·자식 양방향 |
| 중복 방지 | `visited` | 거리표 `dist` |
| 결과 순서 | 가까운 조상 먼저 | 사전순으로 가장 작은 최단 경로 |

- **visited가 필요한 이유:** merge가 있으면 같은 조상에 두 길로 도달. 없으면 두 번 출력 ([L65-66](/python/graph.py#L65))
- **PATH를 두 단계로 나눈 이유:** 일반 BFS는 최단 경로가 여러 개일 때 사전순 최소를 보장하지 않음

PATH의 두 단계 ([L95-128](/python/graph.py#L95)):

1. goal에서 BFS로 모든 커밋까지의 거리 기록
2. start에서 **거리가 1 작은 이웃** 중 **hash가 가장 작은 것**으로 이동

거리 조건은 최단 보장, 최소 hash 선택은 사전순 보장. 최솟값만 찾으면 되므로 정렬 불필요.

### 왜 병합 정렬인가

**안정 정렬이면서 최악에도 O(n log n)이고 직접 설명할 수 있을 만큼 단순하기 때문.**

- **시간:** 반씩 나누는 깊이 log n × 깊이마다 합치는 일 n = 평균·최악 모두 O(n log n)
- **메모리:** 합칠 때 새 리스트를 만들어 O(n) 추가 사용
- **안정성:** 값이 같으면 `<=`로 왼쪽을 먼저 넣어 입력 순서 유지 ([L33](/python/sorting.py#L33))
- **효과:** 입력이 생성 순서라서 같은 작성자의 커밋도 생성 순서로 출력 ([L87-89](/python/main.py#L87))

정렬 기준은 **key 함수**로 전달. 정렬 코드 하나로 date와 author 모두 처리 ([L66-69](/python/main.py#L66)).

### 왜 역색인이 순회 검색보다 빠른가

**검색할 때 모든 커밋을 읽지 않고 미리 만든 "단어 → 커밋 목록"에서 바로 꺼내기 때문.** 책 뒤의 찾아보기와 같은 원리.

| 방식 | 검색 비용 | 이유 |
| --- | --- | --- |
| 순회 검색 | O(N·L) | 커밋 N개의 메시지(길이 L)를 매번 확인 |
| 역색인 | 평균 O(1) + O(k) | dict 조회 한 번 + 결과 k개 꺼내기 |

- **대가:** COMMIT마다 토큰 수만큼 색인 갱신, 그만큼의 메모리 사용 ([L20-27](/python/index.py#L20))
- **이득인 조건:** 저장은 한 번, 검색은 여러 번인 경우

## 4. 구현 흐름

### 4-1. 입력을 토큰으로 분리

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | `mini-git>`에서 한 줄 입력. Ctrl-D와 Ctrl-C는 종료 | [L182-187](/python/main.py#L182) |
| 2 | `shlex.split`으로 분리. `commit "Add login"` → `["commit", "Add login"]` | [L14](/python/main.py#L14) |
| 3 | 따옴표가 닫히지 않으면 `Invalid args` | [L15-17](/python/main.py#L15) |
| 4 | 빈 줄은 건너뛰고 `exit`와 `quit`는 종료 | [L192-196](/python/main.py#L192) |

### 4-2. 명령 분기와 출력

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | 명령 이름을 소문자로 바꿔 대소문자 무시 | [L33](/python/main.py#L33) |
| 2 | INIT·BRANCH·SWITCH·COMMIT·MERGE는 인자 1개 확인 | [L36-39](/python/main.py#L36) |
| 3 | `Repository` 메서드 호출 후 출력 문구 생성 | [L43-61](/python/main.py#L43) |
| 4 | LOG·ANCESTORS·PATH는 `graph` 함수 결과 출력 | [L63-131](/python/main.py#L63) |
| 5 | 없는 명령은 `Unknown command: <원문>` | [L174](/python/main.py#L174) |

**에러 처리:** 어디서 실패하든 `MiniGitError`를 던지고 REPL이 문구만 출력 ([L199-200](/python/main.py#L199)). 상태를 바꾸기 전에 검사하므로 에러가 나도 저장소는 그대로 유지.

### 4-3. 저장소 상태 변화

**브랜치는 hash 하나로 충분.** 이전 커밋은 부모를 따라가면 모두 도달 가능.

```text
init "Alice"             branches = {main: None}
commit "Initial commit"  branches = {main: a1}                a1.parents = []
branch feature           branches = {main: a1, feature: a1}   HEAD hash만 복사
switch feature           current  = feature
commit "Add login"       branches = {main: a1, feature: d4}   d4.parents = [a1]
```

| 연산 | 바뀌는 것 | 에러 조건 | 코드 |
| --- | --- | --- | --- |
| `init` | 작성자, `main` 브랜치, 현재 브랜치 | 이미 초기화 | [L64-72](/python/repository.py#L64) |
| `branch` | 새 이름에 현재 HEAD hash 복사 | 같은 이름 있음 | [L74-81](/python/repository.py#L74) |
| `switch` | 현재 브랜치 | 없는 이름 | [L83-90](/python/repository.py#L83) |
| `commit` | 커밋 추가, 색인 갱신, 현재 브랜치 이동 | INIT 전 | [L92-100](/python/repository.py#L92) |
| `merge` | 부모가 2개인 것 외에는 `commit`과 동일 | [4-9](#4-9-merge) 참고 | [L102-121](/python/repository.py#L102) |

**커밋 저장**

- dict 사용으로 hash 조회 평균 O(1), 넣은 순서가 곧 생성 순서 ([L37-39](/python/repository.py#L37))
- hash는 sha1 앞 6자리. 이미 있으면 카운터를 올려 다시 생성 ([L142-151](/python/repository.py#L142))

**경계 사례:** 첫 커밋 전에 만든 브랜치는 `None`을 복사. 그 브랜치의 첫 커밋도 부모가 없는 루트가 되어 `No path` 확인 가능.

### 4-4. LOG

예시 그래프:

```text
c1 ─┬─ c2 (feature)
    └─ c3 ── c4 (main)
```

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | INIT 확인 후 `topological_order` 호출 | [L85-91](/python/main.py#L85) |
| 2 | 부모 → 자식 목록을 만들고 진입 차수 계산 | [L22-29](/python/graph.py#L22) |
| 3 | 진입 차수가 0인 루트를 큐에 추가 | [L31-36](/python/graph.py#L31) |
| 4 | 하나씩 꺼내며 자식의 차수를 1 줄이고 0이 되면 큐에 추가 | [L38-47](/python/graph.py#L38) |
| 5 | 커밋마다 정보와 메시지 출력. 없으면 `No commits` | [L93-101](/python/main.py#L93) |

처음 진입 차수는 c1만 0. 큐에 c1만 넣고 시작.

![위상 정렬 흐름](/docs/images/minigit-topological.svg)

- **주황:** 지금 꺼낸 커밋과 차수를 줄이는 간선
- **진한 색:** 이미 처리한 커밋
- **흰색 실선:** 차수가 0이 되어 큐에서 대기
- **점선:** 아직 출력되지 않은 부모가 있어 큐에 들어가지 못한 커밋

**시간복잡도:** 커밋과 간선을 한 번씩 확인하므로 O(V+E)

### 4-5. ANCESTORS

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | 인자 1개 확인 | [L104-105](/python/main.py#L104) |
| 2 | hash로 커밋 조회. 없으면 `Unknown commit: <hash>` | [L55-62](/python/repository.py#L55) |
| 3 | 시작 커밋부터 BFS. 처음 보는 부모만 결과와 큐에 추가 | [L57-71](/python/graph.py#L57) |
| 4 | 조상 목록 출력. 루트면 `No ancestors` | [L110-117](/python/main.py#L110) |

merge 뒤 그래프([4-9](#4-9-merge))에서 `ancestors c4`. c4의 부모는 c3과 c2, 화살표는 부모 방향.

![BFS 조상 탐색 흐름](/docs/images/minigit-bfs.svg)

- **3번이 핵심:** c2의 부모 c1은 이미 방문한 커밋이라 결과에 다시 넣지 않음
- 가까운 c3과 c2가 먼저, 먼 c1이 나중에 결과에 추가
- 자기 자신은 처음부터 visited에 넣어 결과에서 제외
- 부모 방향만 따라가므로 merge 전 그래프(4-4)에서는 c2가 c4의 결과에서 제외

### 4-6. PATH

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | 인자 2개와 두 hash 확인 | [L120-125](/python/main.py#L120) |
| 2 | 부모와 자식을 서로 이웃으로 등록 | [L89-93](/python/graph.py#L89) |
| 3 | goal에서 BFS로 거리표 작성 | [L95-106](/python/graph.py#L95) |
| 4 | start가 거리표에 없으면 빈 목록 반환 | [L108-110](/python/graph.py#L108) |
| 5 | 거리가 1 작은 이웃 중 최소 hash로 이동 | [L112-128](/python/graph.py#L112) |
| 6 | 경로 출력. 빈 목록이면 `No path` | [L128-131](/python/main.py#L128) |

**무방향 간선이 필요한 이유:** `path c2 c3` 예시

![PATH에 무방향 간선이 필요한 이유](/docs/images/minigit-path-undirected.svg)

저장된 간선은 자식 → 부모뿐이라, 다른 브랜치로 내려가려면 부모 → 자식 방향도 필요 ([L89-93](/python/graph.py#L89)).

`path r0 m0` 예시:

```text
r0 ─┬─ a1 ── a2 ─┬─ m0
    └─ b1 ───────┘
```

goal인 m0까지의 거리:

| m0 | a2 | b1 | a1 | r0 |
| :---: | :---: | :---: | :---: | :---: |
| 0 | 1 | 1 | 2 | 2 |

start인 r0부터 이동:

| 현재 커밋 | 거리가 1 작은 이웃 | 제외한 이웃 | 지금까지의 경로 |
| --- | --- | --- | --- |
| r0 (거리 2) | b1 (거리 1) | a1 (거리 2) | `r0 -> b1` |
| b1 (거리 1) | m0 (거리 0) | r0 (거리 2) | `r0 -> b1 -> m0` |

a1이 b1보다 사전순으로 작지만 거리가 줄지 않아 후보에서 제외.

**C++ 실습에서 겪은 문제:** 후보 없음을 뜻하는 `""`가 모든 문자열보다 작아 `min` 비교만으로는 계속 `""`가 남는 무한 루프 발생. 비어 있으면 먼저 채우도록 수정 ([L124](/python/graph.py#L124)).

### 4-7. SEARCH

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | COMMIT 때 소문자 토큰과 작성자를 색인에 추가 | [L20-27](/python/index.py#L20) |
| 2 | 검색 인자 1개 확인 | [L134-135](/python/main.py#L134) |
| 3 | `--author=`이면 작성자, 아니면 키워드로 구분 | [L138-143](/python/main.py#L138) |
| 4 | 색인에서 hash 목록 조회 | [L147-150](/python/main.py#L147) |
| 5 | 결과 출력. 없으면 `No commits found` | [L152-160](/python/main.py#L152) |

```text
c1 "Initial commit"        initial:[c1]  commit:[c1]
c2 "Add login feature"     add:[c2]      login:[c2]   feature:[c2]
c3 "Add payment feature"   add:[c2,c3]   payment:[c3] feature:[c2,c3]

search "add feature"  → add와 feature에 모두 있는 c2, c3
search log            → "log" 키가 없어 No commits found
```

**`search "feature payment"`의 검색 과정**

![역색인 검색 과정](/docs/images/minigit-inverted-index.svg)

- **여러 단어(AND):** 첫 단어의 목록을 후보로 두고 나머지 단어는 `set`으로 포함 여부 확인 ([L36-45](/python/index.py#L36))
- **결과 순서:** 목록이 생성 순서로 쌓여 별도 정렬 불필요
- **중복 방지:** 한 메시지에 같은 단어가 반복되면 목록의 마지막 hash만 비교해 제외 ([L52-61](/python/index.py#L52))

### 4-8. LOG --sort-by

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | 옵션 형식 확인. 이름과 값 모두 대소문자 무시 | [L71-78](/python/main.py#L71) |
| 2 | 값이 `date`나 `author`인지 확인 | [L80-83](/python/main.py#L80) |
| 3 | 생성 순서 목록과 key 함수를 `merge_sort`에 전달 | [L87-89](/python/main.py#L87) |
| 4 | LOG와 같은 형식으로 출력 | [L93-101](/python/main.py#L93) |

**숫자 8개의 병합 정렬 과정**

![병합 정렬 과정](/docs/images/minigit-merge-sort.svg)

- **나누기:** 1개가 될 때까지 반씩 분리. 1개짜리는 이미 정렬된 상태
- **합치기:** 두 묶음의 맨 앞을 비교해 작은 것부터 꺼내기 ([L31-42](/python/sorting.py#L31))
- 그림은 깊이별로 묶은 모습. 실제 재귀는 왼쪽 절반을 모두 끝낸 뒤 오른쪽 처리 ([L18-22](/python/sorting.py#L18))

**값이 같을 때의 순서:** 작성자 a, b의 커밋을 author로 정렬하는 예시(숫자는 생성 순서)

| 단계 | 왼쪽 묶음 | 오른쪽 묶음 | 설명 |
| --- | --- | --- | --- |
| 나누기 | `[b1, a1]` | `[b2, a2]` | 입력 `[b1, a1, b2, a2]`를 반으로 분리 |
| 묶음별 정렬 | `[a1, b1]` | `[a2, b2]` | 묶음 안에서 a가 b보다 먼저 |

마지막 합치기 결과는 `[a1, a2, b1, b2]`. 값이 같으면 왼쪽 묶음을 먼저 꺼내 a1이 a2보다, b1이 b2보다 앞에 위치.

**REPL에서 순서가 바뀌지 않는 이유:** 작성자가 1명이고 시각도 생성 순서대로 증가. 순서가 바뀌는 경우는 `merge_sort` 직접 호출로 확인.

### 4-9. MERGE

**merge commit은 부모가 2개인 커밋.** 첫 부모는 현재 브랜치 HEAD, 두 번째 부모는 대상 브랜치 HEAD.

merge 전:

```text
c1 ─┬─ c2 (feature)
    └─ c3 (main)
```

merge 후:

```text
c1 ─┬─ c2 (feature) ─┐
    └─ c3 ───────────┴─ c4 (main)
```

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | INIT 여부와 대상 브랜치 확인 | [L105-108](/python/repository.py#L105) |
| 2 | 한쪽에 커밋이 없으면 `Nothing to merge` | [L110-114](/python/repository.py#L110) |
| 3 | 같은 브랜치이거나 HEAD가 같으면 `Already up to date` | [L116-117](/python/repository.py#L116) |
| 4 | 두 HEAD를 부모로 커밋 생성 | [L119-121](/python/repository.py#L119) |
| 5 | 저장, 색인 갱신, 현재 브랜치 이동은 `commit`과 공통 | [L123-140](/python/repository.py#L123) |

**기존 탐색 코드는 수정 없이 동작.** 처음부터 부모를 목록으로 다룬 결과.

| 명령 | merge 뒤 달라지는 상황 | 처리 방법 |
| --- | --- | --- |
| LOG | c4의 진입 차수가 2 | 두 부모가 모두 나온 뒤 큐에 추가 |
| ANCESTORS | c1에 두 길로 도달 | visited로 한 번만 출력 |
| PATH | c2에서 c3까지 최단 경로가 2개 | c1과 c4 중 작은 hash 선택 |

### 4-10. DIFF

**LCS는 두 파일에서 순서를 지키며 가장 많이 남길 수 있는 공통 줄.** 나머지 줄을 삭제(`-`)와 추가(`+`)로 표시. 같은 줄 번호끼리 비교하면 앞에 한 줄만 추가돼도 뒤가 모두 다르게 나오는 문제 해결.

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | 인자 2개 확인. INIT 불필요 | [L162-164](/python/main.py#L162) |
| 2 | 두 파일을 줄 목록으로 읽기 | [L20-28](/python/main.py#L20) |
| 3 | LCS 길이 표를 뒤에서부터 작성 | [L12-20](/python/diff.py#L12) |
| 4 | 표의 처음부터 따라가며 공통·삭제·추가 결정 | [L22-36](/python/diff.py#L22) |
| 5 | 한쪽이 끝나면 남은 줄을 그대로 추가 | [L38-42](/python/diff.py#L38) |
| 6 | 결과 출력. 모두 같으면 `No differences` | [L169-172](/python/main.py#L169) |

`dp[i][j]`는 `a[i:]`와 `b[j:]`의 LCS 길이 ([L15-20](/python/diff.py#L15)):

- 두 줄이 같으면 `dp[i+1][j+1] + 1`
- 다르면 `dp[i+1][j]`와 `dp[i][j+1]` 중 큰 값

a가 `A B C D`, b가 `A C D E`일 때(글자 하나가 파일의 한 줄):

**표 채우기**

![LCS 알고리즘](/docs/images/minigit-lcs-fill.svg)

**완성된 표를 따라가며 DIFF 만들기**

![LCS로 DIFF를 만드는 과정](/docs/images/minigit-lcs.svg)

실제 출력 예시:

```text
  init main
- commit login
+ commit login page
  commit payment
+ merge feature
```

- **뒤에서부터 채우는 이유:** 결과를 앞에서부터 쌓을 수 있어 뒤집기 불필요
- **`>=`를 쓰는 이유:** 동률이면 삭제를 먼저 골라 옛 줄 다음에 새 줄 출력 ([L30-32](/python/diff.py#L30))
- **복잡도:** 시간과 메모리 모두 O(n·m)

### 4-11. 정렬 실행 시간 비교

**알고리즘 비교**

| 정렬 | 최선 | 평균 | 최악 | 추가 메모리 | 안정 | 이 프로젝트 |
| --- | --- | --- | --- | --- | --- | --- |
| 병합 | O(n log n) | O(n log n) | O(n log n) | O(n) | O | `LOG --sort-by` |
| 힙 | O(n log n) | O(n log n) | O(n log n) | O(1) | X | 시간 비교용 |
| 삽입 | O(n) | O(n²) | O(n²) | O(1) | O | 시간 비교용 |
| 퀵 | O(n log n) | O(n log n) | O(n²) | O(log n) | X | 구현 안 함 |
| Timsort | O(n) | O(n log n) | O(n log n) | O(n) | O | 구현 안 함(`sorted()` 내부) |

- **힙:** 최대 힙의 루트를 맨 뒤로 보내고 남은 구간을 다시 정리 ([L56-63](/python/sorting.py#L56)). 멀리 있는 원소와 자리를 바꿔 불안정
- **삽입:** 앞부분을 정렬된 상태로 두고 다음 원소를 알맞은 자리에 끼워 넣기 ([L94-104](/python/sorting.py#L94)). 더 큰 원소만 밀어 안정
- **퀵:** 피벗보다 작은 쪽과 큰 쪽으로 나누기 반복. 피벗이 계속 한쪽 끝이면 O(n²)
- **Timsort:** 이미 정렬된 구간을 찾아 병합하는 병합 정렬의 개량형

**선택 이유:** 힙은 병합과 복잡도가 같으면서 추가 메모리가 O(1). 삽입은 O(n²)과의 차이를 보여 주는 비교 대상.

**측정 방법**

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | 시드를 고정해 크기별 정수 목록 생성 | [L52-57](/python/benchmark.py#L52) |
| 2 | 측정 전에 복사해 같은 입력 사용 | [L31-34](/python/benchmark.py#L31) |
| 3 | 정렬 시간만 ms로 측정 | [L34-42](/python/benchmark.py#L34) |
| 4 | 오름차순이 아니면 에러 | [L44-45](/python/benchmark.py#L44) |

**측정 결과** (사용자 1회 실행, 통합 시연 21단계, Python 3.12.13, macOS, 단위 ms)

![정렬 실행 시간 비교](/docs/images/minigit-benchmark.svg)

| 크기 | 병합 | 힙 | 삽입 |
| ---: | ---: | ---: | ---: |
| 100 | 0.96 | 0.18 | 0.21 |
| 500 | 1.11 | 1.29 | 6.29 |
| 1000 | 2.45 | 2.77 | 28.10 |
| 2000 | 5.37 | 6.30 | 113.79 |
| 4000 | 11.69 | 14.01 | 450.03 |

- **삽입:** 크기가 2배면 시간은 약 4배. O(n²)과 일치
- **병합·힙:** 크기가 2배면 시간은 2배 남짓. O(n log n)과 일치
- **4000개 기준:** 삽입이 병합보다 약 40배 느림
- **힙이 병합보다 조금 느린 이유(추정):** 내려보낼 때마다 비교 2번, 떨어진 칸 접근
- **100개에서 병합이 느린 이유(추정):** 첫 측정에 섞인 준비 비용

시간은 컴퓨터마다 다르므로 숫자보다 **크기가 2배일 때의 증가 비율**이 핵심.

### 4-12. 시연 스크립트와 동작 규칙

| 시연 | 단계 | 확인 내용 |
| --- | ---: | --- |
| [demo1.py](/scripts/demo1.py) | 15 | INIT, BRANCH, SWITCH, COMMIT |
| [demo2.py](/scripts/demo2.py) | 19 | LOG, ANCESTORS |
| [demo3.py](/scripts/demo3.py) | 24 | PATH |
| [demo4.py](/scripts/demo4.py) | 26 | SEARCH |
| [demo5.py](/scripts/demo5.py) | 18 | LOG --sort-by |
| [demo6.py](/scripts/demo6.py) | 23 | MERGE |
| [demo7.py](/scripts/demo7.py) | 17 | DIFF |

실행 전후 상태를 비교해 바뀐 칸만 초록색으로 표시. 화면 읽는 법은 [demo-scenario.md](/docs/demo-scenario.md) 참고.

| 항목 | 규칙 |
| --- | --- |
| timestamp | 실제 시각 `YYYY-MM-DD HH:MM:SS` |
| LOG 순서 | 부모 먼저. 서로 독립인 커밋은 큐에 들어간 순서 |
| ANCESTORS 순서 | 가까운 조상 먼저. 자기 자신 제외 |
| PATH 출력 | `Path: a -> b -> c`. 같은 커밋이면 `Path: a` |
| SEARCH 일치 | 소문자로 바꾼 단어 전체 일치. 여러 단어는 AND |
| `--sort-by` | 오름차순. 동률은 생성 순서 |
| DIFF 출력 | 공백은 공통, `-`는 file1에만, `+`는 file2에만 |

## 5. 재현

Python 3.10 이상 필요. 이 PC의 기본 `python3`는 3.9.6이라 `python3.12` 사용.

```bash
# [PC] Codyssey-B5-2-MiniGit — 프로그램, 시연, 정렬 비교 실행
python3.12 python/main.py
python3.12 scripts/demo1.py         # demo1~7. 엔터로 한 단계씩, --auto는 자동
python3.12 python/benchmark.py
```

<details><summary>직접 입력해 보기 (펼치기)</summary>

`xxxxxx`, `yyyyyy`, `zzzzzz`, `wwwwww`는 실행할 때 나온 hash로 교체.

**저장소와 브랜치**

```text
log                       # Not initialized
init "Alice"              # Initialized repository. / Current branch: main / Current user: Alice
log                       # No commits
commit "Initial commit"   # [main xxxxxx] Initial commit
branch feature            # Created branch: feature
switch feature            # Switched to branch: feature
commit "Add login"        # [feature yyyyyy] Add login
switch main               # Switched to branch: main
commit "Add payment"      # [main zzzzzz] Add payment
```

**탐색**

```text
log                       # xxxxxx → yyyyyy → zzzzzz
ancestors zzzzzz          # Ancestors of zzzzzz: / - xxxxxx: Initial commit
ancestors xxxxxx          # No ancestors
ancestors abcdef          # Unknown commit: abcdef
path yyyyyy zzzzzz        # Path: yyyyyy -> xxxxxx -> zzzzzz
path xxxxxx xxxxxx        # Path: xxxxxx
path xxxxxx               # Invalid args
```

**검색과 정렬**

```text
search "add"              # Found 2 commits: yyyyyy, zzzzzz
search LOGIN              # Found 1 commit: yyyyyy
search log                # No commits found
search --author=alice     # Found 3 commits
search                    # Invalid args
log --sort-by=author      # xxxxxx → yyyyyy → zzzzzz
LOG --SORT-BY=Date        # 같은 결과
log --sort-by=name        # Invalid args
```

**병합과 에러**

```text
merge feature             # [main wwwwww] Merge branch 'feature'
ancestors wwwwww          # zzzzzz, yyyyyy, xxxxxx
path yyyyyy zzzzzz        # 가운데는 xxxxxx와 wwwwww 중 작은 hash
merge main                # Already up to date
commit Add login          # Invalid args
switch nope               # Unknown branch: nope
```

**파일 비교** (demo7을 한 번 실행하면 예제 파일 생성)

```text
diff build/tmp/demo7/a.txt build/tmp/demo7/b.txt      # 공통, -, + 줄
diff build/tmp/demo7/a.txt build/tmp/demo7/same.txt   # No differences
diff nope.txt build/tmp/demo7/a.txt                   # Unknown file: nope.txt
quit
```

</details>

## 6. 검증과 한계

**현재 버전 검증 (2026-11-29 ~ 2026-12-21)**

| TASK | Claude 확인 | 사용자 확인 |
| --- | --- | --- |
| [001](/docs/tasks/TASK-001.md) 저장소 | demo1 15/15, 에러 문구 8종, 커밋 5000개의 hash 유일 | 시연·직접 입력 확인 (11-29) |
| [002](/docs/tasks/TASK-002.md) LOG·ANCESTORS | demo2 19/19, merge와 루트 2개가 섞인 그래프 | 시연·직접 입력 확인 (11-29) |
| [003](/docs/tasks/TASK-003.md) PATH | demo3 24/24, C++ 출력 10줄, 포팅 케이스 11/11 | 시연·직접 입력 확인 (11-29) |
| [004](/docs/tasks/TASK-004.md) SEARCH | demo4 26/26 | 완료 처리 (12-21) |
| [005](/docs/tasks/TASK-005.md) 정렬 | demo5 18/18, 무작위 200회 정렬과 동률 순서 | 완료 처리 (12-21) |
| [006](/docs/tasks/TASK-006.md) MERGE | demo6 23/23, 부모 순서, 최단 경로 동률, 에러 4종 | 완료 처리 (12-21) |
| [007](/docs/tasks/TASK-007.md) DIFF | demo7 17/17, 빈 입력·교체·추가·완전히 다른 입력 | 완료 처리 (12-21) |
| [008](/docs/tasks/TASK-008.md) 정렬 비교 | 힙·삽입 직접 호출 13/13 | 측정표와 증가 비율 확인 (11-30) |

- **완료 처리의 의미:** 자동 시연 통과 후 사용자가 시연을 직접 보며 확인하기로 하고 완료한 상태
- **제약 점검(Claude, 12-21):** 정렬 API와 그래프 라이브러리 없음, 함수·클래스 docstring 있음(`__init__` 제외)

**한계**

| 영역 | 내용 |
| --- | --- |
| 저장 | 메모리에만 보관해 종료하면 삭제. 커밋에 파일 내용 없음 |
| hash | 카운터를 섞어 만들어 내용이 같아도 매번 다른 값 |
| LOG | 서로 독립인 커밋은 생성 순서와 다를 수 있음. a → b → c 뒤 a에서 갈라진 d를 만들면 a, b, d, c |
| PATH | 모든 hash의 길이가 같다는 전제. 길이가 다르면 사전순이 달라질 수 있음 |
| SEARCH | 문장부호를 지우지 않아 `bug,`와 `bug`는 다른 단어. merge 메시지의 `'feature'`도 `feature`로 검색 불가 |
| 정렬 로그 | 작성자가 1명이고 시각이 순서대로라 REPL 결과는 항상 생성 순서 |
| MERGE | 충돌 처리와 fast-forward 없음. 대상이 이미 조상이어도 새 커밋 생성 |
| DIFF | 마지막 줄바꿈과 `\r\n` 차이 무시. 수만 줄 파일에는 느림 |
| 정렬 비교 | 크기마다 1회 측정, 무작위 입력만 사용. 메모리는 측정하지 않음 |

순환 감지는 구현하지 않음. 이미 있는 커밋만 부모가 되어 순환이 생길 수 없는 구조.

**더 보기**

- **왜 `shlex`를 쓰나?** 따옴표 안의 공백을 한 인자로 묶고 닫히지 않은 따옴표를 예외로 알려 주기 때문 ([L14-17](/python/main.py#L14))
- **`commit ""`은 왜 에러인가?** 인자는 있지만 빈 메시지라 의미가 없기 때문 ([L38](/python/main.py#L38))
- **왜 큐를 `deque`로 쓰나?** `list.pop(0)`은 뒤 원소를 모두 당겨 O(n), `popleft()`는 O(1) ([L39](/python/graph.py#L39))
- **생성 순서로 출력해도 부모가 먼저 아닌가?** 지금 구조에서는 맞음. 다만 저장 방식에 기댄 결과이고 위상 정렬은 그래프 구조만으로 순서 보장

## 7. 평가 대비 질문

**[예측]** 은 입력이 바뀔 때의 결과를 맞히는 질문.

### 커밋과 브랜치

- **Q. Git 커밋 그래프가 트리가 아니라 DAG인 이유는?**
  - merge commit처럼 부모가 여러 개일 수 있고, 이미 있는 커밋만 가리켜 순환이 없기 때문 ([L96-98](/python/repository.py#L96))
- **Q. 브랜치를 hash 하나로 저장해도 되는 이유는?**
  - 이전 커밋은 부모를 따라가면 모두 도달 가능하기 때문 ([L41-42](/python/repository.py#L41), [L81](/python/repository.py#L81))
- **Q. hash로 커밋을 찾는 시간복잡도는? 리스트였다면?**
  - dict는 평균 O(1), 리스트는 하나씩 비교해 O(n) ([L37-39](/python/repository.py#L37))
- **Q. 6자리 hash가 겹치지 않게 하는 방법은?**
  - 이미 있는 hash면 카운터를 올려 다시 생성 ([L142-151](/python/repository.py#L142))
- **Q. `COMMIT Add login`과 `COMMIT "Add login"`의 차이는?**
  - 앞은 인자가 2개라 `Invalid args`, 뒤는 인자 1개라 정상 ([L36-39](/python/main.py#L36))
- **Q. [예측] `init "Alice"` → `branch dev` → `commit "a"` → `switch dev` → `commit "b"`에서 a와 b의 부모는?**
  - 둘 다 없음. dev는 첫 커밋 전의 `None`을 복사했고 main에 커밋해도 그대로 유지 ([L81](/python/repository.py#L81), [L96-98](/python/repository.py#L96))

### LOG와 ANCESTORS

- **Q. Kahn 알고리즘에서 자식이 부모보다 먼저 나올 수 없는 이유는?**
  - 부모가 모두 나와 진입 차수가 0이 된 뒤에만 큐에 들어가기 때문 ([L42-47](/python/graph.py#L42))
- **Q. LOG와 ANCESTORS의 시간복잡도는?**
  - 둘 다 O(V+E). 커밋과 간선을 한 번씩 확인 ([L14-49](/python/graph.py#L14), [L52-73](/python/graph.py#L52))
- **Q. ANCESTORS에 visited가 없으면 언제 틀리나?**
  - merge로 같은 조상에 두 길로 닿을 때 그 조상이 두 번 출력 ([L65-69](/python/graph.py#L65))
- **Q. [예측] a → b → c 뒤에 a에서 갈라진 d를 만들면 LOG 순서는?**
  - a, b, d, c. a를 꺼낼 때 b와 d가 함께 큐에 들어가고 c는 b 다음에 추가 ([L31-47](/python/graph.py#L31))
- **Q. [예측] 4-4의 그래프에서 `ancestors c2`의 결과는? c2가 c4의 조상이 아닌 이유는?**
  - c1 하나. 부모 방향만 따라가므로 c4에서 c2로 내려갈 수 없음 ([L64](/python/graph.py#L64))

### PATH

- **Q. 부모 방향으로만 찾으면 언제 틀리나?**
  - 다른 브랜치의 커밋끼리는 공통 조상까지 올라갔다 내려와야 하는데 내려올 수 없어 `No path` ([L89-93](/python/graph.py#L89))
- **Q. 최단 경로가 여러 개일 때 정렬 없이 사전순 최소를 고르는 방법은?**
  - 거리가 1 작은 이웃 중 최소 hash를 매번 선택 ([L116-128](/python/graph.py#L116))
- **Q. 2단계에 visited가 필요 없는 이유는?**
  - 한 칸마다 거리가 1씩 줄어 되돌아갈 수 없기 때문 ([L112-128](/python/graph.py#L112))
- **Q. [예측] 거리 조건 없이 가장 작은 이웃으로만 가면?**
  - 더 긴 길로 갈 수 있음. 4-6의 예시에서 a1로 가면 3칸, 정답인 b1로 가면 2칸 ([L121](/python/graph.py#L121))

### 역색인

- **Q. 순회 검색보다 빠른 이유와 대가는?**
  - 순회는 O(N·L), 역색인은 평균 O(1) + O(k). 대가는 COMMIT마다 드는 갱신 비용과 메모리 ([L1-9](/python/index.py#L1))
- **Q. 같은 단어가 두 번 나와도 hash가 한 번만 들어가는 이유는?**
  - 커밋이 하나씩 차례로 들어와 목록의 마지막 hash만 비교하면 충분 ([L52-61](/python/index.py#L52))
- **Q. 여러 단어 검색 결과가 정렬 없이 생성 순서인 이유는?**
  - 생성 순서로 쌓인 첫 단어 목록을 앞에서부터 거르기 때문 ([L36-45](/python/index.py#L36))
- **Q. [예측] `commit "fix bug, fix test"` 뒤 `search bug`의 결과는?**
  - `No commits found`. 색인에는 쉼표가 붙은 `bug,`로 저장 ([L24-25](/python/index.py#L24))

### 정렬

- **Q. 병합 정렬의 복잡도와 퀵 정렬과의 차이는?**
  - 병합은 평균·최악 O(n log n), 메모리 O(n). 퀵은 최악 O(n²)이지만 새 리스트가 필요 없는 제자리 정렬 ([L8-22](/python/sorting.py#L8))
- **Q. 병합 정렬이 안정적인 이유는? `<=`를 `<`로 바꾸면?**
  - 같은 값이면 왼쪽을 먼저 넣기 때문. `<`로 바꾸면 오른쪽이 먼저 들어가 순서가 바뀜 ([L33](/python/sorting.py#L33))
- **Q. 정렬 코드 하나로 date와 author를 모두 처리하는 방법은?**
  - 비교할 값을 꺼내는 key 함수를 인자로 전달 ([L66-69](/python/main.py#L66), [L89](/python/main.py#L89))
- **Q. 최악에도 O(n log n)인 정렬은? 그중 추가 메모리가 O(1)인 것은?**
  - 병합, 힙, Timsort. 추가 메모리 O(1)은 힙 (4-11 비교표)
- **Q. Python `sorted()`는 어떤 정렬인가?**
  - Timsort. 병합 정렬의 개량형이고 거의 정렬된 입력은 O(n)에 가까움 (4-11 비교표)
- **Q. 병합 대신 힙 정렬을 쓸 때의 장단점은?**
  - 추가 메모리가 O(1)로 줄지만 불안정하고 이번 측정에서는 조금 느림 ([L47-63](/python/sorting.py#L47))
- **Q. 힙에서 두 자식 중 큰 쪽과 바꾸는 이유는?**
  - 작은 쪽을 올리면 다른 자식보다 작아 최대 힙 규칙이 깨지기 때문 ([L76-78](/python/sorting.py#L76))
- **Q. 삽입 정렬에서 `>`를 `>=`로 바꾸면?**
  - 정렬은 되지만 같은 값의 순서가 바뀌어 불안정 ([L100](/python/sorting.py#L100))
- **Q. 시간 측정 전에 복사하는 이유는?**
  - 세 정렬에 같은 입력을 주고 정렬 시간만 재기 위해서 ([L31-34](/python/benchmark.py#L31))
- **Q. [예측] 작성자가 여러 명이면 같은 작성자의 커밋 순서는?**
  - 생성 순서. 입력이 생성 순서이고 안정 정렬이기 때문 ([L87-89](/python/main.py#L87))
- **Q. [예측] 크기를 4000에서 8000으로 늘리면?**
  - 삽입은 약 4배, 병합과 힙은 2배 남짓 (4-11 측정표)

### MERGE와 DIFF

- **Q. merge commit이 있어도 DAG가 유지되는 이유는?**
  - 두 부모 모두 이미 있는 커밋이라 과거로만 연결 ([L119-121](/python/repository.py#L119))
- **Q. MERGE를 추가하면서 탐색 코드를 고치지 않은 이유는?**
  - 처음부터 부모를 목록으로 다뤄 부모 2개도 처리 가능 (4-9 표)
- **Q. merge 뒤 feature 브랜치는 어디를 가리키나?**
  - 그대로 c2. 현재 브랜치인 main만 이동 ([L123-140](/python/repository.py#L123))
- **Q. [예측] 4-9의 merge 뒤 `path c2 c3`의 결과는?**
  - 길이가 2인 경로 두 개 중 가운데 hash(c1 또는 c4)가 작은 쪽 ([L112-128](/python/graph.py#L112))
- **Q. DIFF에서 같은 줄 번호끼리 비교하면 언제 틀리나?**
  - 맨 앞에 한 줄이 추가되면 뒤의 줄이 모두 다르게 표시. LCS는 `+` 한 줄로 끝 ([L15-20](/python/diff.py#L15))
- **Q. LCS 표를 뒤에서부터 채우는 이유는?**
  - 결과를 앞에서부터 쌓아 뒤집을 필요가 없기 때문 ([L12-13](/python/diff.py#L12), [L22-36](/python/diff.py#L22))
- **Q. DIFF의 시간·메모리 복잡도는?**
  - 둘 다 O(n·m). (n+1)×(m+1) 크기의 표를 한 번 채우는 비용 ([L14-20](/python/diff.py#L14))
- **Q. [예측] file1이 `x, y`, file2가 `p, q`이면 출력은?**
  - `- x`, `- y`, `+ p`, `+ q`. 공통 줄이 없고 동률이면 삭제 먼저 ([L30-32](/python/diff.py#L30))

## 부록

**명령별 출력과 에러**

| 명령 | 정상 출력 | 고유 에러 |
| --- | --- | --- |
| `INIT <user>` | `Initialized repository.` 외 2줄 | `Already initialized` |
| `BRANCH <name>` | `Created branch: <name>` | `Branch already exists: <name>` |
| `SWITCH <name>` | `Switched to branch: <name>` | `Unknown branch: <name>` |
| `COMMIT <message>` | `[<branch> <hash>] <message>` | - |
| `MERGE <branch>` | `[<branch> <hash>] Merge branch '<name>'` | `Unknown branch: <name>`, `Nothing to merge`, `Already up to date` |
| `LOG`, `LOG --sort-by=date\|author` | `commit <hash> (<author>, <timestamp>) [<branch>]` + 메시지, 또는 `No commits` | - |
| `ANCESTORS <hash>` | `Ancestors of <hash>:` + 목록, 또는 `No ancestors` | `Unknown commit: <hash>` |
| `PATH <hash1> <hash2>` | `Path: <h1> -> ... -> <h2>`, 또는 `No path` | `Unknown commit: <hash>` |
| `SEARCH <keyword>`, `SEARCH --author=<name>` | `Found N commit(s):` + 목록, 또는 `No commits found` | - |
| `DIFF <file1> <file2>` | 접두어가 붙은 전체 줄, 또는 `No differences` | `Unknown file: <path>` |

**공통 에러**

- `Invalid args`: 인자 개수, 옵션, 따옴표 오류
- `Not initialized`: INIT과 DIFF를 제외한 명령을 INIT 전에 실행
- `Unknown command: <cmd>`: 없는 명령

**실제 Git과 비교**

| 항목 | Mini Git | 실제 Git |
| --- | --- | --- |
| hash | 메시지·작성자·시각·카운터의 sha1 앞 6자리 | 커밋 내용 전체의 sha1 40자리. 내용이 같으면 hash도 동일 |
| 브랜치 | dict의 이름 → hash | `.git/refs/heads/<name>` 파일의 hash |
| HEAD | `current_branch`의 이름 | `.git/HEAD`의 `ref: refs/heads/<name>` |
| LOG | 전체 커밋, 부모 먼저 | 현재 HEAD에서 닿는 커밋, 최신순. `--topo-order --reverse`가 비슷 |
| 조상 | 자기 자신 제외 | `git rev-list <hash>`는 자기 자신 포함 |
| diff | LCS로 전체 줄 출력 | Myers 알고리즘으로 바뀐 곳 주변만 출력 |
