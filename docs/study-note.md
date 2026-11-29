# Mini Git: 커밋 그래프와 브랜치를 메모리에서 직접 구현하기

## 1. 한눈에 보기

- **목적:** Git 커밋이 부모를 가리키는 그래프(DAG)이고, 브랜치는 커밋 하나를 가리키는 이름일 뿐이라는 것을 직접 만들어 확인합니다.
- **기능 (현재 TASK-003까지):** `mini-git>` REPL, 명령 파서, `INIT`·`BRANCH`·`SWITCH`·`COMMIT`, 커밋 노드와 hash 생성, `LOG`(위상 정렬)·`ANCESTORS`(조상 탐색)·`PATH`(무방향 최단 경로, 동률이면 사전순 최소).
- **직접 작성 / 가져다 쓴 것:** 저장소 구조·명령 처리·hash 재시도는 직접 작성했습니다. Kahn 위상 정렬·BFS 조상 탐색·최단 경로는 사용자가 C++([cpp-practice/Graph.cpp](/cpp-practice/Graph.cpp))로 직접 구현하고 Python으로 포팅했습니다. 표준 라이브러리 `shlex`(따옴표 분리), `hashlib`(sha1), `datetime`(timestamp), `dataclasses`, `collections.deque`(큐)·`defaultdict`(없는 키를 0·빈 목록으로)만 씁니다. 그래프 라이브러리는 쓰지 않습니다.
- **결과:** TASK-001은 시연 스크립트로 미션 8절 흐름을 확인했습니다(사용자 확인, 2026-11-29). TASK-002는 시연 demo2와 직접 입력으로 LOG·ANCESTORS를 확인했습니다(사용자 확인, 2026-11-29). TASK-003 PATH는 C++ 확인 케이스와 demo3 자동 실행까지 Claude가 확인했고 사용자 테스트를 기다리고 있습니다. 상세는 6절.
- **범위 밖 (이후 TASK):** 역색인·SEARCH(TASK-004), 정렬·`LOG --sort-by`(TASK-005), 보너스 MERGE·DIFF·정렬 비교(TASK-006~008). 파일 저장은 하지 않습니다.
- **관련 파일:** [python/main.py](/python/main.py), [python/repository.py](/python/repository.py), [python/graph.py](/python/graph.py), [cpp-practice/](/cpp-practice/Graph.h), [scripts/demo1.py](/scripts/demo1.py), [scripts/demo2.py](/scripts/demo2.py), [scripts/demo3.py](/scripts/demo3.py), [TASK-001](/docs/tasks/TASK-001.md), [TASK-002](/docs/tasks/TASK-002.md), [TASK-003](/docs/tasks/TASK-003.md), [시연 시나리오](/docs/demo-scenario.md)

## 2. 구조

**흐름:** `입력 한 줄 → parse_line(토큰) → execute(명령 분기) → Repository 메서드(상태 변경) 또는 graph 함수(읽기 전용 탐색) → 출력 문자열 → print`

```text
 +--------+  line   +------------+  tokens  +---------+  call   +------------+
 |  main  |-------->| parse_line |--------->| execute |-------->| Repository |
 | (REPL) |<--------------------------------|         |<--------| commits    |
 +--------+        output str / MiniGitError +---------+  Commit | branches   |
                                                  |              +------------+
                                                  | commits            ^
                                                  v                    | read only
                                             +-------------------+     |
                                             | graph             |-----+
                                             | topological_order |
                                             | ancestors         |
                                             | shortest_path     |
                                             +-------------------+
```

`main.py`는 입력을 해석하고 출력 문구를 만드는 일만 하고, 상태는 모두 `Repository`가 가집니다. 탐색 알고리즘은 `graph.py`에 따로 두어(미션 7절 "알고리즘 로직 분리") `commits` dict만 받아 읽고 결과 목록을 돌려줍니다. 에러는 어디서 나든 `MiniGitError`로 올라와 REPL이 문구만 출력합니다.

| 구성 요소 | 하는 일 | 코드 |
| --- | --- | --- |
| `main()` | 프롬프트 반복, exit·quit·Ctrl-D 종료, 에러 문구 출력 | [L100-123](/python/main.py#L100) |
| `parse_line` | 따옴표를 고려해 토큰 분리, 닫히지 않은 따옴표는 `Invalid args` | [L9-15](/python/main.py#L9) |
| `execute` | 명령 이름(소문자) 분기, 인자 개수 검사, 출력 문구 생성 | [L18-97](/python/main.py#L18) |
| `Commit` | 커밋 노드: hash·message·author·timestamp·parents·branch | [L17-25](/python/repository.py#L17) |
| `Repository` | `commits`(hash → Commit), `branches`(이름 → HEAD hash), `current_branch` | [L28-43](/python/repository.py#L28) |
| `require_init`·`get_commit` | INIT 전 검사, hash로 커밋 찾기(없으면 `Unknown commit`) | [L45-57](/python/repository.py#L45) |
| `topological_order` | Kahn 알고리즘. 부모가 항상 자식보다 먼저 오는 커밋 목록 | [L14-49](/python/graph.py#L14) |
| `ancestors` | parents 방향 BFS. 도달 가능한 조상 hash를 가까운 순으로 | [L52-73](/python/graph.py#L52) |
| `shortest_path` | 무방향 최단 경로. goal에서 BFS로 거리표 → start에서 거리 1 작은 이웃 중 최소 hash로 전진 | [L76-130](/python/graph.py#L76) |
| `MiniGitError` | 사용자에게 보여 줄 문구를 담는 예외 | [L12-13](/python/repository.py#L12) |

## 3. 알아야 할 개념

### 왜 커밋 그래프는 DAG인가

커밋은 만들어질 때 이미 존재하는 커밋만 부모로 가리킵니다([L91-93](/python/repository.py#L91)). 새 커밋이 자기보다 나중에 생길 커밋을 가리킬 방법이 없으므로 화살표를 따라가면 언제나 과거로만 가고, 그래서 순환이 생기지 않습니다. 부모가 0개(루트)이거나 여러 개(merge)일 수 있어 트리가 아니라 DAG입니다.

### 왜 브랜치는 "커밋 hash 하나"로 충분한가

브랜치는 커밋 목록이 아니라 맨 끝 커밋(HEAD)을 가리키는 이름입니다([L39-40](/python/repository.py#L39)). 이전 커밋들은 부모를 따라가면 모두 닿기 때문에 따로 저장할 필요가 없습니다. 그래서 `BRANCH`는 현재 HEAD hash를 복사하기만 하고([L76](/python/repository.py#L76)), `COMMIT`은 현재 브랜치의 값만 새 hash로 바꿉니다([L106](/python/repository.py#L106)). ANCESTORS가 이 "부모를 따라가면 모두 닿는다"를 실제로 따라가 보는 명령입니다.

### 왜 커밋을 dict에 두고, hash를 6자리로 자르고 재시도하는가

미션은 hash로 커밋을 빠르게 찾으라고 요구합니다. dict는 해시맵이라 hash 조회가 평균 O(1)이고, 넣은 순서를 유지하므로 생성 순서 목록을 따로 두지 않아도 됩니다([L35-37](/python/repository.py#L35)). hash는 미션 예시처럼 sha1 앞 6자리라 겹칠 수 있어서, 입력에 카운터를 섞고 이미 쓴 hash면 카운터를 올려 다시 만듭니다([L110-119](/python/repository.py#L110)).

### 왜 LOG에 위상 정렬(Kahn)을 쓰는가

미션은 LOG를 "최신순"이 아니라 "부모가 항상 자식보다 먼저" 출력하라고 합니다. 이것이 위상 정렬의 정의입니다. Kahn 알고리즘은 "아직 출력 안 된 부모 수(진입 차수)"가 0인 커밋만 큐에 넣으므로, 부모가 모두 나오기 전에는 자식이 절대 나올 수 없습니다([L42-47](/python/graph.py#L42)). 준비된 커밋이 여럿이면 큐에 들어간 순서(FIFO)대로 꺼냅니다. 생성 순서가 가장 이른 것을 고르려면 우선순위 큐가 필요한데, 미션 7절의 정렬 API 금지에 걸릴 소지가 있어 쓰지 않았습니다.

### 왜 ANCESTORS는 BFS에 visited를 쓰는가

조상은 "parents 화살표를 따라 닿는 모든 커밋"이라 그래프 탐색 문제입니다. merge 커밋은 부모가 2개라 같은 조상에 두 길로 닿을 수 있고, visited set이 없으면 같은 조상을 두 번 출력합니다([L65-66](/python/graph.py#L65)). BFS는 큐로 한 단계씩 넓혀 가므로 가까운 조상이 먼저 나오고, 각 커밋과 간선을 한 번씩만 봐서 O(V+E)입니다.

### 왜 PATH는 goal에서 BFS한 뒤 가장 작은 이웃으로 전진하는가

미션은 최단 경로가 여러 개면 `hash1->hash2->...` 문자열이 사전순으로 가장 작은 것을 고르라고 합니다. 평범한 BFS에 `prev`를 기록하면 최단 경로는 얻지만, 여러 최단 경로 중 무엇이 남는지는 이웃을 넣은 순서에 달려 있습니다. 사전순을 맞추려면 이웃을 정렬해야 하는데, 정렬 API는 쓰지 않기로 했습니다. 그래서 두 단계로 나눕니다([L95-128](/python/graph.py#L95)).

1. goal에서 BFS로 모든 커밋에 "goal까지 거리"를 적습니다. 이 거리표가 visited도 겸합니다.
2. start에서 한 칸씩 갑니다. **거리가 1 작은 이웃**만 최단 경로 위에 있으므로 그것만 후보로 두고, 그중 **hash가 가장 작은 것**을 고릅니다. 고를 때는 최솟값만 찾으면 되므로 정렬이 필요 없습니다.

거리 조건은 "최단을 벗어나지 않음"을, 최솟값 고르기는 "사전순 최소"를 맡습니다. 사전순은 처음으로 다른 칸에서 결정되고, 거리 조건 덕분에 어느 후보를 골라도 goal까지 최단으로 닿을 수 있습니다. 그래서 매 칸에서 작은 것을 고르면 전체가 가장 작아집니다. hash 길이가 모두 6자리라 문자열 비교와 hash를 한 칸씩 비교한 결과가 같습니다. 2단계는 거리가 한 칸마다 1씩 줄어 되돌아갈 수 없으므로 visited가 필요 없고, 전체는 O(V+E)입니다.

## 4. 구현 흐름

### 4-1. 입력 → 토큰

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | `input("mini-git> ")`. Ctrl-D·Ctrl-C는 줄바꿈 후 종료 | [L105-110](/python/main.py#L105) |
| 2 | `shlex.split`으로 분리. `commit "Add login"` → `["commit", "Add login"]` | [L12](/python/main.py#L12) |
| 3 | 닫히지 않은 따옴표는 `ValueError` → `Invalid args` | [L13-15](/python/main.py#L13) |
| 4 | 빈 줄은 건너뛰고, `exit`·`quit`(대소문자 무시)이면 루프 종료 | [L115-119](/python/main.py#L115) |

### 4-2. 명령 분기 → 출력 문구

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | `tokens[0].lower()`로 대소문자 무시 | [L20](/python/main.py#L20) |
| 2 | INIT·BRANCH·SWITCH·COMMIT은 인자 정확히 1개. `commit Add login`(인자 2개)·`commit ""`는 `Invalid args` | [L23-26](/python/main.py#L23) |
| 3 | `Repository` 메서드 호출 후 미션 8절 문구로 출력 | [L30-47](/python/main.py#L30) |
| 4 | LOG·ANCESTORS·PATH는 `graph` 함수로 결과를 받아 출력 (4-4~4-6) | [L49-95](/python/main.py#L49) |
| 5 | 그 밖의 명령은 `Unknown command: <원문>` | [L97](/python/main.py#L97) |

에러는 모두 `MiniGitError(문구)`로 던집니다. 깊은 곳(`Repository`)에서 나도 REPL은 `print(e)` 한 줄로 처리하고([L122-123](/python/main.py#L122)), 에러가 나면 상태를 바꾸기 전에 멈춥니다.

### 4-3. Repository 상태 변화

미션 8절 흐름을 따라가며 상태가 어떻게 바뀌는지 봅니다.

```text
init "Alice"             branches = {main: None}            current = main   commits = {}
commit "Initial commit"  parents = []  (HEAD가 None → 루트)
                         commits = {a1: Commit(parents=[])}
                         branches = {main: a1}
branch feature           branches = {main: a1, feature: a1}  ← HEAD hash 복사만
switch feature           current = feature                  (commits·branches 그대로)
commit "Add login"       parents = [a1]  (feature의 HEAD)
                         commits = {a1, d4: Commit(parents=[a1])}
                         branches = {main: a1, feature: d4}  ← feature만 이동
```

| 연산 | 검사 | 바뀌는 것 | 코드 |
| --- | --- | --- | --- |
| `init` | 이미 초기화면 `Already initialized` | `author`, `branches = {main: None}`, `current_branch = main` | [L59-67](/python/repository.py#L59) |
| `branch` | INIT 전이면 `Not initialized`, 같은 이름이면 `Branch already exists` | 새 이름 → 현재 HEAD hash | [L69-76](/python/repository.py#L69) |
| `switch` | 없는 이름이면 `Unknown branch` | `current_branch` | [L78-85](/python/repository.py#L78) |
| `commit` | INIT 전이면 `Not initialized` | 새 Commit 추가, 현재 브랜치 HEAD를 새 hash로 | [L87-108](/python/repository.py#L87) |

경계 사례: 첫 커밋 전에는 HEAD가 `None`이라 부모가 빈 리스트인 루트 커밋이 됩니다. 첫 커밋 전에 만든 브랜치도 `None`을 복사하므로, 그 브랜치의 첫 커밋 역시 루트가 됩니다. 이렇게 하면 서로 연결되지 않은 커밋이 생겨 이후 PATH의 `No path`를 보여 줄 수 있습니다.

### 4-4. LOG: Kahn 위상 정렬

LOG와 ANCESTORS는 상태를 바꾸지 않고 `commits`를 읽기만 합니다. 아래 예는 시연 demo2의 그래프입니다(c1에서 feature로 c2, main으로 c3 → c4).

```text
c1 ─┬─ c2 (feature)
    └─ c3 ── c4 (main)
```

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | 인자가 있으면 `Invalid args`(`--sort-by`는 TASK-005), INIT 전이면 `Not initialized` | [L51-54](/python/main.py#L51) |
| 2 | parents(역간선)를 뒤집어 부모 → 자식 목록(`edges`)을 만들고, 부모마다 진입 차수를 1씩 올림. 루트·자식 없는 커밋은 `defaultdict`가 0·빈 목록으로 읽음 | [L22-29](/python/graph.py#L22) |
| 3 | 진입 차수 0(루트)을 큐에 넣고, 꺼낼 때마다 자식의 차수를 1 줄여 0이 되면 큐에 넣음 | [L31-47](/python/graph.py#L31) |
| 4 | 커밋이 없으면 `No commits`, 있으면 `commit hash (author, timestamp) [branch]` + 메시지 | [L57-65](/python/main.py#L57) |

```text
준비      indegree = {c1:0, c2:1, c3:1, c4:1}   children = {c1:[c2,c3], c3:[c4]}   queue = [c1]
c1 꺼냄   order = [c1]           c2→0, c3→0 → queue = [c2, c3]
c2 꺼냄   order = [c1, c2]       자식 없음  → queue = [c3]
c3 꺼냄   order = [c1, c2, c3]   c4→0     → queue = [c4]
c4 꺼냄   order = [c1, c2, c3, c4]          queue = []  → 끝
```

merge 커밋(부모 2개, TASK-006)은 진입 차수가 2라 두 부모가 모두 꺼내진 뒤에야 큐에 들어갑니다. 커밋마다 한 번 꺼내고 간선마다 한 번 차수를 줄이므로 O(V+E)입니다.

### 4-5. ANCESTORS: BFS 조상 탐색

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | 인자가 1개가 아니면 `Invalid args` | [L68-69](/python/main.py#L68) |
| 2 | `get_commit`: INIT 전이면 `Not initialized`, 없는 hash면 `Unknown commit: <hash>` | [L71](/python/main.py#L71), [L50-57](/python/repository.py#L50) |
| 3 | 시작 커밋을 visited·큐에 넣고, 꺼낸 커밋의 parents 중 처음 보는 것만 결과·큐에 추가 | [L57-71](/python/graph.py#L57) |
| 4 | 결과가 없으면(루트) `No ancestors`, 있으면 `Ancestors of <hash>:` + `- hash: message` | [L74-81](/python/main.py#L74) |

```text
ancestors c4
준비      visited = {c4}           queue = [c4]   result = []
c4 꺼냄   parents [c3] → 처음 봄   queue = [c3]   result = [c3]
c3 꺼냄   parents [c1] → 처음 봄   queue = [c1]   result = [c3, c1]
c1 꺼냄   parents [] (루트)        queue = []     → 끝. c2는 parents로 닿지 않아 빠짐
```

자기 자신은 처음부터 visited에 넣어 결과에서 빠집니다. 자식 방향(c1 → c2)은 따라가지 않으므로 다른 브랜치의 커밋은 조상에 나오지 않습니다.

### 4-6. PATH: 무방향 최단 경로

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | 인자가 2개가 아니면 `Invalid args` | [L84-85](/python/main.py#L84) |
| 2 | `get_commit`으로 두 hash 확인: INIT 전이면 `Not initialized`, 없으면 `Unknown commit: <hash>` | [L88-89](/python/main.py#L88) |
| 3 | parents를 양방향 이웃 목록으로 만듦(LOG의 `edges`는 부모 → 자식 한쪽만) | [L89-93](/python/graph.py#L89) |
| 4 | goal에서 BFS로 거리표 `dist`. `dist`에 있으면 방문한 것 | [L95-106](/python/graph.py#L95) |
| 5 | start가 `dist`에 없으면 연결이 없음 → 빈 목록 | [L108-110](/python/graph.py#L108) |
| 6 | start부터 거리 1 작은 이웃 중 최소 hash로 전진, goal에서 멈춤 | [L112-128](/python/graph.py#L112) |
| 7 | 빈 목록이면 `No path`, 아니면 `Path: h1 -> h2 -> ...` | [L92-95](/python/main.py#L92) |

```text
r0 ─┬─ a1 ── a2 ─┬─ m0      path r0 m0   (m0의 부모: a2, b1)
    └─ b1 ───────┘
1단계  goal m0에서 BFS   dist = {m0:0, a2:1, b1:1, a1:2, r0:2}
2단계  r0(2)  이웃 a1(2), b1(1) → 후보 b1        → result = [r0, b1]
       b1(1)  이웃 r0(2), m0(0) → 후보 m0        → result = [r0, b1, m0]  끝
       a1이 b1보다 사전순은 작지만, 거리가 줄지 않아 후보에서 빠짐
```

`""`를 "아직 후보 없음" 표시로 쓰므로, 비교 전에 비어 있으면 먼저 채웁니다([L124](/python/graph.py#L124)). `""`는 어떤 문자열보다 작아서 `min`으로만 비교하면 끝까지 `""`로 남아 무한 루프가 됩니다(C++ 실습에서 실제로 겪은 문제).

### 4-7. 시연 스크립트

TASK마다 시연 파일이 따로 있습니다. [scripts/demo1.py](/scripts/demo1.py)(TASK-001, 15단계)와 [scripts/demo2.py](/scripts/demo2.py)(TASK-002, 19단계), [scripts/demo3.py](/scripts/demo3.py)(TASK-003, 24단계)는 `parse_line`·`execute`를 같은 프로세스에서 호출하고, 실행 전 상태를 스냅샷으로 떠 둔 뒤 실행 후 화면에서 바뀐 칸만 초록으로 칠합니다. 각 TASK 완료 기준의 정상 동작과 에러 문구를 모두 단계로 넣었습니다. demo2·demo3은 hash가 실행마다 달라서 시나리오에 `{c1}` 같은 자리표시를 쓰고 실행 직전에 실제 hash로 바꿉니다. 사용법과 화면 읽는 법은 [demo-scenario.md](/docs/demo-scenario.md)에 있습니다.

| 항목 | 값 | 의미 |
| --- | --- | --- |
| 실행 | `python3.12 python/main.py` | 미션은 Python 3.10 이상(`list[str]`, `str \| None` 문법). 기본 `python3`는 3.9.6이라 쓰지 않음 |
| timestamp | `YYYY-MM-DD HH:MM:SS` | 실제 시각 |
| hash | sha1 앞 6자리 + 카운터 재시도 | 세션 내 유일 |
| LOG 순서 | Kahn 큐(FIFO) | 부모가 항상 먼저. 서로 독립인 커밋은 큐에 들어간 순서 |
| ANCESTORS 순서 | BFS | 가까운 조상 먼저, 자기 자신 제외 |
| PATH 출력 | `Path: a -> b -> c` | 미션 8절 예시 형식. 같은 커밋이면 `Path: a`, 연결이 없으면 `No path` |

## 5. 재현

<details><summary>실행 → 확인 (펼치기)</summary>

Python 3.10 이상이 필요합니다.

```bash
# [PC] Codyssey-B5-2-MiniGit — 시연 (엔터로 한 단계씩, --auto는 자동)
python3.12 scripts/demo1.py
python3.12 scripts/demo2.py
python3.12 scripts/demo3.py
```

```bash
# [PC] Codyssey-B5-2-MiniGit — 직접 입력
python3.12 python/main.py
mini-git> log                     # Not initialized
mini-git> init "Alice"            # Initialized repository. / Current branch: main / Current user: Alice
mini-git> log                     # No commits
mini-git> commit "Initial commit" # [main xxxxxx] Initial commit
mini-git> branch feature          # Created branch: feature
mini-git> switch feature          # Switched to branch: feature
mini-git> commit "Add login"      # [feature yyyyyy] Add login
mini-git> switch main             # Switched to branch: main
mini-git> commit "Add payment"    # [main zzzzzz] Add payment
mini-git> log                     # xxxxxx → yyyyyy → zzzzzz 순서로 commit 줄과 메시지
mini-git> ancestors zzzzzz        # Ancestors of zzzzzz: / - xxxxxx: Initial commit
mini-git> ancestors xxxxxx        # No ancestors
mini-git> ancestors abcdef        # Unknown commit: abcdef
mini-git> path yyyyyy zzzzzz      # Path: yyyyyy -> xxxxxx -> zzzzzz
mini-git> path xxxxxx xxxxxx      # Path: xxxxxx
mini-git> path xxxxxx             # Invalid args
mini-git> commit Add login        # Invalid args
mini-git> switch nope             # Unknown branch: nope
mini-git> quit
```

</details>

## 6. 검증과 한계

**현재 버전 검증 (2026-11-29)**

| 항목 | 확인한 사람 | 결과 |
| --- | --- | --- |
| TASK-001 시연 미션 8절 흐름 5단계(출력 문구, 상태 칸 변화) | 사용자 | 확인 |
| 출력 문구가 미션 8절 예시와 같은지 | 사용자 | 미션 예시 유지로 결정 |
| `ast.parse` 문법 검사 (`main.py`, `repository.py`, `graph.py`) | Claude | 통과 |
| 함수 직접 호출: 에러 문구 8종, 부모 연결, 브랜치 HEAD, 빈 HEAD 루트, 5000개 커밋 hash 유일 | Claude | 통과 |
| `demo1.py --auto` 파이프 모드 | Claude | 15/15 통과 (8절 흐름 5 + 표준 에러·인자 규칙 10) |
| TASK-002 함수 직접 호출: LOG 순서·형식, 에러 문구 6종, merge·루트 2개가 섞인 그래프에서 모든 커밋 1회·부모 먼저, 조상 BFS 순서·중복 없음 | Claude | 통과 |
| `demo2.py --auto` 파이프 모드, 기대값을 틀리면 exit 1 | Claude | 19/19 통과 (분기 그래프·LOG·ANCESTORS 11 + 에러·빈 결과 8) |
| TASK-001 시연 demo1·TASK-002 시연 demo2·직접 입력 | 사용자 | 확인 |
| TASK-003 C++ `./build/graph` PATH 10줄(분기·동률·짧은 길이 우선·연결 없음), sanitizer 빌드 경고 없음 | Claude | 통과 |
| TASK-003 Python 포팅: C++ 케이스 + 고립 루트 11/11, `execute` 경유 출력·에러 문구 | Claude | 통과 |
| `demo3.py --auto` 파이프 모드, 기대값을 틀리면 실패로 표시 | Claude | 24/24 통과 (분기 그래프 PATH 12 + No path 6 + 에러 6) |
| TASK-003 시연 demo3·직접 입력 | 사용자 | 대기 |

- 한계: 저장소는 메모리에만 있어 종료하면 사라집니다.
- 한계: 커밋에는 파일 내용(스냅샷)이 없고 메시지·작성자·시각·부모만 있습니다.
- 한계: hash는 내용 주소가 아니라 카운터를 섞은 값이라, 같은 내용이라도 매번 다른 hash가 나옵니다(실제 Git과 다름).
- 한계: LOG에서 서로 독립인 커밋은 생성 순서가 아니라 Kahn 큐 순서입니다. 예: a → b → c(main) 뒤에 a에서 갈라진 d를 만들면 생성 순 a, b, c, d가 아니라 a, b, d, c로 나옵니다(둘 다 부모가 먼저라 미션 조건은 만족).
- 한계: PATH는 hash 길이가 모두 같다(6자리)는 전제로 칸마다 최소 hash를 고릅니다. 길이가 다른 이름이면 문자열 전체 비교와 결과가 달라질 수 있습니다(예: `c1->c10` 대 `c1->c2`).
- 한계: 순환 감지는 하지 않습니다. 커밋은 이미 있는 HEAD만 부모로 삼아 구조상 순환이 생길 수 없기 때문입니다.

**더 보기**

- 왜 `shlex`를 쓰나 → 따옴표 안 공백을 한 인자로 묶고, 닫히지 않은 따옴표를 예외로 알려 줌 ([L12-15](/python/main.py#L12))
- `commit ""`은 왜 에러인가 → 빈 메시지는 인자가 있어도 의미가 없어 `Invalid args`로 처리 ([L25](/python/main.py#L25))
- 왜 큐를 list가 아니라 `deque`로 쓰나 → `list.pop(0)`은 뒤 원소를 모두 당겨 O(n)이고, `deque.popleft()`는 O(1) ([L39](/python/graph.py#L39))
- 생성 순서(dict 순서)를 그대로 출력해도 부모가 먼저 아닌가 → 지금 구조에서는 맞습니다. 다만 그건 "부모가 항상 먼저 만들어진다"는 저장 방식에 기댄 것이고, 위상 정렬은 그래프 구조(진입 차수)만으로 순서를 보장합니다.

## 7. 평가 대비 질문

- Q. Git 커밋 그래프가 트리가 아니라 DAG인 이유는? → 근거: [L91-93](/python/repository.py#L91)
- Q. 브랜치를 커밋 목록이 아니라 hash 하나로 저장해도 되는 이유는? → 근거: [L39-40](/python/repository.py#L39), [L76](/python/repository.py#L76)
- Q. hash로 커밋을 찾는 시간복잡도는? 리스트로 저장했다면? → 근거: [L35-37](/python/repository.py#L35)
- Q. 6자리 hash가 겹칠 수 있는데 어떻게 유일을 보장하나? → 근거: [L110-119](/python/repository.py#L110)
- Q. (예측) `init "Alice"` → `branch dev` → `commit "a"`를 하면 `a`의 부모는? 이어서 `switch dev` → `commit "b"`를 하면 `b`의 부모는? → 답: `a`는 루트(부모 없음, dev는 첫 커밋 전 HEAD `None`을 복사했으므로 main에 커밋해도 dev는 그대로), `b`도 루트. 근거: [L76](/python/repository.py#L76), [L91-93](/python/repository.py#L91)
- Q. `COMMIT Add login`(따옴표 없음)과 `COMMIT "Add login"`의 결과 차이는? → 근거: [L23-26](/python/main.py#L23)
- Q. Kahn 알고리즘에서 자식이 부모보다 먼저 나올 수 없는 이유는? → 근거: [L42-47](/python/graph.py#L42)
- Q. (예측) a → b → c(main), a에서 갈라진 d(feature)를 c 다음에 만들면 LOG 순서는? → 답: a, b, d, c. a를 꺼낼 때 자식 b, d가 큐에 들어가고, c는 b를 꺼낸 뒤에야 들어가기 때문. 근거: [L31-47](/python/graph.py#L31)
- Q. ANCESTORS에서 visited가 없으면 어떤 입력에서 결과가 틀리나? → 답: merge로 같은 조상에 두 길로 닿는 그래프(예: m의 부모 c, d가 모두 a의 자식)에서 a가 두 번 나옴. 근거: [L65-69](/python/graph.py#L65)
- Q. (예측) 위 demo2 그래프에서 `ancestors c2`의 결과는? c2가 c4의 조상이 아닌 이유는? → 답: c1 하나. parents 방향만 따라가므로 c4 → c3 → c1에서 c2로 내려가지 않음. 근거: [L64](/python/graph.py#L64)
- Q. PATH가 무방향이어야 하는 이유는? parents만 따라가면 어떤 입력에서 틀리나? → 답: 다른 브랜치 커밋 사이(c2 → c4)는 공통 조상으로 올라갔다 내려와야 함. parents만 보면 위로만 가서 `No path`. 근거: [L89-93](/python/graph.py#L89)
- Q. 최단 경로가 여러 개일 때 사전순 최소를 정렬 없이 고르는 방법은? → 근거: [L116-128](/python/graph.py#L116)
- Q. (예측) start에서 매번 "가장 작은 이웃"으로만 가면 어떤 그래프에서 틀리나? → 답: 작은 이웃이 더 긴 길로 이어질 때. 위 4-6의 `path r0 m0`에서 a1로 가면 3칸, 정답 b1 쪽은 2칸. 근거: [L121](/python/graph.py#L121)
- Q. 2단계에 visited가 필요 없는 이유는? → 답: 한 칸마다 거리가 1씩 줄어 되돌아갈 수 없고, 거리 0인 goal에서 멈춤. 근거: [L112-128](/python/graph.py#L112)
- Q. LOG와 ANCESTORS의 시간복잡도는? → 답: 둘 다 O(V+E). 커밋마다 큐에서 한 번, 간선마다 한 번 봄. 근거: [L14-49](/python/graph.py#L14), [L52-73](/python/graph.py#L52)

## 부록

**기능 정리**

| 명령 | 출력 | 에러 |
| --- | --- | --- |
| `INIT <user>` | `Initialized repository.` / `Current branch: main` / `Current user: <user>` | `Already initialized` |
| `BRANCH <name>` | `Created branch: <name>` | `Not initialized`, `Branch already exists: <name>` |
| `SWITCH <name>` | `Switched to branch: <name>` | `Not initialized`, `Unknown branch: <name>` |
| `COMMIT <message>` | `[<branch> <hash>] <message>` | `Not initialized` |
| `LOG` | 커밋마다 `commit <hash> (<author>, <timestamp>) [<branch>]` + 메시지, 커밋이 없으면 `No commits` | `Not initialized`, `Invalid args`(인자 있음) |
| `ANCESTORS <hash>` | `Ancestors of <hash>:` + `- <hash>: <message>` 줄, 조상이 없으면 `No ancestors` | `Not initialized`, `Unknown commit: <hash>` |
| `PATH <hash1> <hash2>` | `Path: <h1> -> ... -> <h2>`, 연결이 없으면 `No path` | `Not initialized`, `Unknown commit: <hash>` |
| 공통 | — | `Invalid args`(인자 개수·따옴표), `Unknown command: <cmd>` |

**헷갈리는 개념 비교**

| 비교 | 이 구현 | 실제 Git | 차이 |
| --- | --- | --- | --- |
| hash | sha1(메시지·작성자·시각·카운터) 앞 6자리 | 커밋 내용 전체의 sha1(40자리) | Git은 내용이 같으면 hash가 같음(내용 주소) |
| 브랜치 | dict의 이름 → hash | `.git/refs/heads/<name>` 파일에 hash | 저장 위치만 다르고 개념은 같음 |
| HEAD | `current_branch` 이름 | `.git/HEAD`에 `ref: refs/heads/<name>` | 같음 |
| LOG | 저장소 전체 커밋, 부모 먼저(위상 정렬) | 기본은 현재 HEAD에서 닿는 커밋, 최신순 | Git도 `git log --topo-order --reverse`로 비슷한 순서를 볼 수 있음 |
| 조상 | BFS로 모든 조상 목록 | `git rev-list <hash>`(자기 자신 포함) | 이 구현은 자기 자신 제외 |
