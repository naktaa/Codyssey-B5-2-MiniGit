# Mini Git: 커밋 그래프와 브랜치를 메모리에서 직접 구현하기

## 1. 한눈에 보기

- **목적:** Git 커밋이 부모를 가리키는 그래프(DAG)이고, 브랜치는 커밋 하나를 가리키는 이름일 뿐이라는 것을 직접 만들어 확인합니다.
- **기능 (현재 TASK-008까지):** `mini-git>` REPL, 명령 파서, `INIT`·`BRANCH`·`SWITCH`·`COMMIT`, 커밋 노드와 hash 생성, `LOG`(위상 정렬)·`ANCESTORS`(조상 탐색)·`PATH`(무방향 최단 경로, 동률이면 사전순 최소), 역색인 2종과 `SEARCH <keyword>`·`SEARCH --author=<name>`, 직접 구현한 안정 병합 정렬과 `LOG --sort-by=date|author`, 보너스 `MERGE <branch>`(부모 2개인 merge commit)·`DIFF <file1> <file2>`(LCS 줄 단위 비교), 정렬 3종(병합·힙·삽입) 실행 시간 비교 스크립트.
- **직접 작성 / 가져다 쓴 것:** 저장소 구조·명령 처리·hash 재시도·역색인·병합·힙·삽입 정렬·LCS diff는 직접 작성했습니다(`sorted()`·`list.sort()` 없음). Kahn 위상 정렬·BFS 조상 탐색·최단 경로는 사용자가 C++([cpp-practice/Graph.cpp](/cpp-practice/Graph.cpp))로 직접 구현하고 Python으로 포팅했습니다. 표준 라이브러리 `shlex`(따옴표 분리), `hashlib`(sha1), `datetime`(timestamp), `dataclasses`, `collections.deque`(큐)·`defaultdict`(없는 키를 0·빈 목록으로), 실행 시간 비교용 `random`(시드 고정 입력)·`time.perf_counter`(시간 측정)만 씁니다. 그래프 라이브러리는 쓰지 않습니다.
- **결과:** TASK-001은 시연 스크립트로 미션 8절 흐름을 확인했습니다(사용자 확인, 2026-11-29). TASK-002는 시연 demo2와 직접 입력으로 LOG·ANCESTORS를 확인했습니다(사용자 확인, 2026-11-29). TASK-003은 시연 demo3과 직접 입력으로 PATH를 확인했습니다(사용자 확인, 2026-11-29). TASK-008은 benchmark 실행으로 크기별 시간 비교를 확인했습니다(사용자 확인, 2026-11-30). TASK-004~007은 Claude가 시연 demo4~7을 자동 실행해 모두 통과했고, 사용자가 시연을 직접 보며 확인하기로 하고 완료 처리했습니다(2026-12-21). 상세는 6절.
- **범위 밖:** 파일 저장·merge 충돌 처리는 하지 않습니다.
- **관련 파일:** [python/main.py](/python/main.py), [python/repository.py](/python/repository.py), [python/graph.py](/python/graph.py), [python/index.py](/python/index.py), [python/sorting.py](/python/sorting.py), [python/benchmark.py](/python/benchmark.py), [python/diff.py](/python/diff.py), [cpp-practice/](/cpp-practice/Graph.h), [scripts/demo1.py](/scripts/demo1.py), [scripts/demo2.py](/scripts/demo2.py), [scripts/demo3.py](/scripts/demo3.py), [scripts/demo4.py](/scripts/demo4.py), [scripts/demo5.py](/scripts/demo5.py), [scripts/demo6.py](/scripts/demo6.py), [scripts/demo7.py](/scripts/demo7.py), [TASK-001](/docs/tasks/TASK-001.md), [TASK-002](/docs/tasks/TASK-002.md), [TASK-003](/docs/tasks/TASK-003.md), [TASK-004](/docs/tasks/TASK-004.md), [TASK-005](/docs/tasks/TASK-005.md), [TASK-006](/docs/tasks/TASK-006.md), [TASK-007](/docs/tasks/TASK-007.md), [TASK-008](/docs/tasks/TASK-008.md), [시연 시나리오](/docs/demo-scenario.md)

## 2. 구조

**흐름:** `입력 한 줄 → parse_line(토큰) → execute(명령 분기) → Repository 메서드(상태 변경) 또는 graph 함수(읽기 전용 탐색)·역색인 조회 → 출력 문자열 → print`

```text
 +--------+  line   +------------+  tokens  +---------+  call   +------------+  add   +---------------+
 |  main  |-------->| parse_line |--------->| execute |-------->| Repository |------->| InvertedIndex |
 | (REPL) |<--------------------------------|         |<--------| commits    |        | keyword       |
 +--------+        output str / MiniGitError +---------+  Commit | branches   |        | author        |
                                                  |   |          | index -----|------->+---------------+
                                                  |   |          +------------+               ^
                                                  |   |  search_keyword / search_author       |
                                                  |   +---------------------------------------+
                                                  | commits            ^
                                                  v                    | read only
                                             +-------------------+     |
                                             | graph             |-----+
                                             | topological_order |
                                             | ancestors         |
                                             | shortest_path     |
                                             +-------------------+
```

`main.py`는 입력을 해석하고 출력 문구를 만드는 일만 하고, 상태는 모두 `Repository`가 가집니다. 탐색 알고리즘은 `graph.py`에 따로 두어(미션 7절 "알고리즘 로직 분리") `commits` dict만 받아 읽고 결과 목록을 돌려줍니다. 역색인은 `index.py`의 `InvertedIndex`로 분리했습니다. `Repository`가 하나를 가지고 COMMIT 때 갱신하며, SEARCH는 이 색인만 조회합니다. 정렬은 `sorting.py`의 `merge_sort`로 분리했고, 커밋 목록과 key 함수만 받아 새 리스트를 돌려줍니다(`LOG --sort-by`). 보너스 비교용 `heap_sort`·`insertion_sort`도 같은 파일에 두었고, REPL과 상관없는 `benchmark.py`만 이 둘을 씁니다. DIFF는 저장소를 거치지 않습니다. `execute`가 `read_lines`로 두 파일을 읽고 `diff.py`의 `diff_lines`에 줄 목록만 넘깁니다. 에러는 어디서 나든 `MiniGitError`로 올라와 REPL이 문구만 출력합니다.

| 구성 요소 | 하는 일 | 코드 |
| --- | --- | --- |
| `main()` | 프롬프트 반복, exit·quit·Ctrl-D 종료, 에러 문구 출력 | [L177-200](/python/main.py#L177) |
| `parse_line` | 따옴표를 고려해 토큰 분리, 닫히지 않은 따옴표는 `Invalid args` | [L11-17](/python/main.py#L11) |
| `execute` | 명령 이름(소문자) 분기, 인자 개수 검사, 출력 문구 생성 | [L31-174](/python/main.py#L31) |
| `Commit` | 커밋 노드: hash·message·author·timestamp·parents·branch | [L19-27](/python/repository.py#L19) |
| `Repository` | `commits`(hash → Commit), `branches`(이름 → HEAD hash), `current_branch` | [L30-48](/python/repository.py#L30) |
| `require_init`·`get_commit` | INIT 전 검사, hash로 커밋 찾기(없으면 `Unknown commit`) | [L50-62](/python/repository.py#L50) |
| `merge`·`_add_commit` | 두 HEAD를 부모로 merge commit 생성. 커밋 저장·색인 갱신·브랜치 이동은 `commit`과 `_add_commit`을 함께 씀 | [L102-140](/python/repository.py#L102) |
| `topological_order` | Kahn 알고리즘. 부모가 항상 자식보다 먼저 오는 커밋 목록 | [L14-49](/python/graph.py#L14) |
| `ancestors` | parents 방향 BFS. 도달 가능한 조상 hash를 가까운 순으로 | [L52-73](/python/graph.py#L52) |
| `shortest_path` | 무방향 최단 경로. goal에서 BFS로 거리표 → start에서 거리 1 작은 이웃 중 최소 hash로 전진 | [L76-130](/python/graph.py#L76) |
| `InvertedIndex` | `keyword`·`author`(lower 키 → hash 목록). `add`로 갱신, `search_keyword`(AND)·`search_author`로 조회 | [L12-49](/python/index.py#L12) |
| `merge_sort` | key 함수를 받아 오름차순 새 리스트를 돌려주는 안정 병합 정렬. `_merge`가 정렬된 두 리스트를 합침 | [L8-44](/python/sorting.py#L8) |
| `heap_sort`·`_sift_down` | 보너스: 최대 힙을 만든 뒤 루트를 맨 뒤로 보내며 제자리 정렬(추가 메모리 O(1), 불안정) | [L47-84](/python/sorting.py#L47) |
| `insertion_sort` | 보너스: 원소를 하나씩 꺼내 앞의 정렬된 구간에 끼워 넣는 제자리 안정 정렬(O(n²)) | [L87-104](/python/sorting.py#L87) |
| `measure`·`main` (benchmark) | 보너스: 시드 고정 무작위 정수를 크기별로 만들어 세 정렬의 시간(ms)을 재고 오름차순인지 확인 | [L29-59](/python/benchmark.py#L29) |
| `read_lines` | 파일을 UTF-8로 읽어 줄 목록으로. 못 읽으면 `Unknown file: <path>` | [L20-28](/python/main.py#L20) |
| `diff_lines` | LCS 표로 두 줄 목록을 비교해 `(" "\|"-"\|"+", 줄)` 목록을 원래 순서로 | [L4-44](/python/diff.py#L4) |
| `MiniGitError` | 사용자에게 보여 줄 문구를 담는 예외 | [L14-15](/python/repository.py#L14) |

## 3. 알아야 할 개념

### 왜 커밋 그래프는 DAG인가

커밋은 만들어질 때 이미 존재하는 커밋만 부모로 가리킵니다([L96-98](/python/repository.py#L96)). 새 커밋이 자기보다 나중에 생길 커밋을 가리킬 방법이 없으므로 화살표를 따라가면 언제나 과거로만 가고, 그래서 순환이 생기지 않습니다. 부모가 0개(루트)이거나 여러 개(merge)일 수 있어 트리가 아니라 DAG입니다. merge commit도 두 부모가 모두 이미 있는 HEAD라 같은 이유로 DAG가 유지됩니다([L119-121](/python/repository.py#L119)).

### merge commit이란 (부모 2개)

브랜치가 갈라진 뒤 양쪽에 커밋이 쌓이면, 두 갈래를 하나로 잇는 커밋이 merge commit입니다. 보통 커밋과 다른 점은 부모가 2개라는 것뿐입니다. 첫 부모는 현재 브랜치 HEAD, 두 번째 부모는 대상 브랜치 HEAD입니다(실제 Git과 같은 순서). 현재 브랜치만 merge commit으로 앞으로 가고, 대상 브랜치는 그대로입니다.

```text
merge 전                         merge feature (main에서)
c1 ─┬─ c2 (feature)              c1 ─┬─ c2 (feature) ─┐
    └─ c3 (main)                     └─ c3 ───────────┴─ c4 (main)   c4.parents = [c3, c2]
```

부모가 2개가 되면서 그래프에 처음으로 **같은 커밋에 닿는 길이 두 개** 생깁니다. 지금까지 만들어 둔 세 알고리즘이 이 경우를 위해 준비해 둔 장치가 여기서 실제로 쓰입니다.

| 알고리즘 | merge 그래프에서 생기는 일 | 처리 장치 |
| --- | --- | --- |
| LOG (Kahn) | c4는 부모가 둘이라 진입 차수 2 | 두 부모가 모두 꺼내진 뒤에야 큐에 들어감 → 항상 두 부모 뒤 |
| ANCESTORS (BFS) | c4에서 c3→c1, c2→c1 두 길로 c1에 닿음 | visited로 c1을 한 번만 출력 |
| PATH | c2→c3 최단 경로가 c2→c1→c3, c2→c4→c3 두 개(길이 2) | 거리 1 작은 이웃 중 최소 hash → 사전순 최소 경로 |

merge 코드를 쓰면서 LOG·ANCESTORS·PATH는 한 줄도 바꾸지 않았습니다. 처음부터 parents를 목록으로 다루고 부모가 여럿인 경우를 고려해 짰기 때문입니다.

### 왜 브랜치는 "커밋 hash 하나"로 충분한가

브랜치는 커밋 목록이 아니라 맨 끝 커밋(HEAD)을 가리키는 이름입니다([L41-42](/python/repository.py#L41)). 이전 커밋들은 부모를 따라가면 모두 닿기 때문에 따로 저장할 필요가 없습니다. 그래서 `BRANCH`는 현재 HEAD hash를 복사하기만 하고([L81](/python/repository.py#L81)), `COMMIT`은 현재 브랜치의 값만 새 hash로 바꿉니다([L138](/python/repository.py#L138)). ANCESTORS가 이 "부모를 따라가면 모두 닿는다"를 실제로 따라가 보는 명령입니다.

### 왜 커밋을 dict에 두고, hash를 6자리로 자르고 재시도하는가

미션은 hash로 커밋을 빠르게 찾으라고 요구합니다. dict는 해시맵이라 hash 조회가 평균 O(1)이고, 넣은 순서를 유지하므로 생성 순서 목록을 따로 두지 않아도 됩니다([L37-39](/python/repository.py#L37)). hash는 미션 예시처럼 sha1 앞 6자리라 겹칠 수 있어서, 입력에 카운터를 섞고 이미 쓴 hash면 카운터를 올려 다시 만듭니다([L142-151](/python/repository.py#L142)).

### 왜 LOG에 위상 정렬(Kahn)을 쓰는가

미션은 LOG를 "최신순"이 아니라 "부모가 항상 자식보다 먼저" 출력하라고 합니다. 이것이 위상 정렬의 정의입니다. Kahn 알고리즘은 "아직 출력 안 된 부모 수(진입 차수)"가 0인 커밋만 큐에 넣으므로, 부모가 모두 나오기 전에는 자식이 절대 나올 수 없습니다([L42-47](/python/graph.py#L42)). 준비된 커밋이 여럿이면 큐에 들어간 순서(FIFO)대로 꺼냅니다. 생성 순서가 가장 이른 것을 고르려면 우선순위 큐가 필요한데, 미션 7절의 정렬 API 금지에 걸릴 소지가 있어 쓰지 않았습니다.

### 왜 ANCESTORS는 BFS에 visited를 쓰는가

조상은 "parents 화살표를 따라 닿는 모든 커밋"이라 그래프 탐색 문제입니다. merge 커밋은 부모가 2개라 같은 조상에 두 길로 닿을 수 있고, visited set이 없으면 같은 조상을 두 번 출력합니다([L65-66](/python/graph.py#L65)). BFS는 큐로 한 단계씩 넓혀 가므로 가까운 조상이 먼저 나오고, 각 커밋과 간선을 한 번씩만 봐서 O(V+E)입니다.

### 왜 PATH는 goal에서 BFS한 뒤 가장 작은 이웃으로 전진하는가

미션은 최단 경로가 여러 개면 `hash1->hash2->...` 문자열이 사전순으로 가장 작은 것을 고르라고 합니다. 평범한 BFS에 `prev`를 기록하면 최단 경로는 얻지만, 여러 최단 경로 중 무엇이 남는지는 이웃을 넣은 순서에 달려 있습니다. 사전순을 맞추려면 이웃을 정렬해야 하는데, 정렬 API는 쓰지 않기로 했습니다. 그래서 두 단계로 나눕니다([L95-128](/python/graph.py#L95)).

1. goal에서 BFS로 모든 커밋에 "goal까지 거리"를 적습니다. 이 거리표가 visited도 겸합니다.
2. start에서 한 칸씩 갑니다. **거리가 1 작은 이웃**만 최단 경로 위에 있으므로 그것만 후보로 두고, 그중 **hash가 가장 작은 것**을 고릅니다. 고를 때는 최솟값만 찾으면 되므로 정렬이 필요 없습니다.

거리 조건은 "최단을 벗어나지 않음"을, 최솟값 고르기는 "사전순 최소"를 맡습니다. 사전순은 처음으로 다른 칸에서 결정되고, 거리 조건 덕분에 어느 후보를 골라도 goal까지 최단으로 닿을 수 있습니다. 그래서 매 칸에서 작은 것을 고르면 전체가 가장 작아집니다. hash 길이가 모두 6자리라 문자열 비교와 hash를 한 칸씩 비교한 결과가 같습니다. 2단계는 거리가 한 칸마다 1씩 줄어 되돌아갈 수 없으므로 visited가 필요 없고, 전체는 O(V+E)입니다.

### 왜 SEARCH에 역색인을 쓰는가 (순회 검색과 비교)

순회 검색은 질의가 올 때마다 커밋 N개의 메시지를 모두 쪼개 비교하므로 O(N·L)입니다(L은 메시지 길이). 역색인은 반대로 COMMIT할 때 미리 "단어 → 그 단어가 든 커밋 hash 목록"을 만들어 둡니다([L20-27](/python/index.py#L20)). 그러면 검색은 dict에서 키 하나를 찾는 평균 O(1)과 결과 k개를 꺼내는 O(k)로 끝나고, 커밋이 아무리 많아도 단어가 없는 커밋은 보지도 않습니다. 대가로 COMMIT마다 토큰 수만큼 색인을 갱신하는 비용과 그만큼의 메모리가 듭니다. 쓰기(COMMIT)는 한 번, 읽기(SEARCH)는 여러 번이라는 가정에서 이득입니다. 책 뒤의 "찾아보기"와 같은 원리입니다.

여러 단어(AND)는 첫 단어의 목록을 후보로 두고, 나머지 단어의 목록을 `set`으로 바꿔 포함 여부를 O(1)로 확인합니다([L36-45](/python/index.py#L36)). 목록 원소가 생성 순서로 쌓이므로, 후보를 앞에서부터 거르면 결과도 생성 순서로 나와서 정렬이 필요 없습니다. 한 메시지에 같은 단어가 두 번 나오면 hash가 두 번 들어갈 수 있는데, 커밋은 한 번에 하나씩 차례로 들어오므로 목록의 마지막 원소만 보면 중복을 막을 수 있습니다([L52-61](/python/index.py#L52)).

### 왜 LOG --sort-by에 병합 정렬을 쓰는가 (안정성과 복잡도)

미션 7절은 `sorted()`·`list.sort()`를 금지하고 "비교 기준을 바꿔 정렬"하라고 합니다. 그래서 정렬 함수가 비교할 값을 꺼내는 **key 함수**를 인자로 받게 했습니다. date면 `timestamp`, author면 `author.lower()`를 넘기고, 정렬 코드는 하나만 씁니다([L66-69](/python/main.py#L66)). timestamp는 `YYYY-MM-DD HH:MM:SS`처럼 큰 단위부터 0을 채운 고정 길이라 문자열 비교가 곧 시각 비교입니다.

병합 정렬은 리스트를 반씩 나눠 각각 정렬한 뒤, 앞에서부터 작은 것을 골라 합칩니다([L8-44](/python/sorting.py#L8)). 나누는 깊이가 log n이고 깊이마다 합치는 일이 모두 n번이라 **평균·최악 모두 O(n log n)**입니다. 입력이 이미 정렬되어 있든 거꾸로든 같습니다(퀵 정렬은 최악 O(n²)). 대가는 합칠 때 새 리스트를 만드는 **추가 메모리 O(n)**입니다.

**안정 정렬**은 key가 같은 원소들이 입력 순서를 유지한다는 뜻입니다. 합칠 때 두 값이 같으면 `<=`로 왼쪽(원래 앞에 있던 원소)을 먼저 넣기 때문에 성립합니다([L33](/python/sorting.py#L33)). `<`로 쓰면 오른쪽이 먼저 들어가 순서가 뒤집힙니다. 입력은 `repo.commits.values()`로 생성 순서이므로, 미션이 "자유"로 남긴 동률 규칙이 자동으로 "생성 순서"가 됩니다([L87-89](/python/main.py#L87)). `--sort-by=author`에서 같은 작성자의 커밋이 생성(시각) 순서로 나오는 것이 이 덕분입니다.

### O(n log n) 정렬 비교 (병합·퀵·힙·Timsort)

교과서의 대표 3종은 병합·퀵·힙 정렬입니다. Timsort는 Python 내장 `sorted()`·`list.sort()`가 쓰는 실무용 혼합 정렬이라 비교용으로 넣었습니다(미션 7절에서 금지된 API의 내부).

| 정렬 | 최선 | 평균 | 최악 | 추가 메모리 | 안정 | 핵심 아이디어 | 장점 | 단점 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 병합 (이 프로젝트) | O(n log n) | O(n log n) | O(n log n) | O(n) | ✅ | 반으로 쪼개 각각 정렬한 뒤, 앞에서부터 작은 것을 골라 합침 | 입력과 상관없이 항상 O(n log n), 안정 | 합칠 때 새 리스트가 필요해 메모리 O(n) |
| 퀵 | O(n log n) | O(n log n) | **O(n²)** | O(log n) (재귀 스택) | ❌ | 피벗 하나를 골라 작은 쪽·큰 쪽으로 나누고 각각 재귀 | 제자리 정렬이고 캐시 효율이 좋아 실제로 가장 빠른 편 | 피벗이 계속 한쪽 끝이면 최악 O(n²), 불안정 |
| 힙 | O(n log n) | O(n log n) | O(n log n) | **O(1)** | ❌ | 배열을 최대 힙으로 만든 뒤, 루트(최댓값)를 맨 뒤로 보내고 다시 힙 정리를 n번 반복 | 최악도 O(n log n)이면서 추가 메모리 없음 | 멀리 떨어진 원소끼리 바꿔 캐시 효율이 나쁘고 실제로 느린 편, 불안정 |
| Timsort (Python 내장) | **O(n)** | O(n log n) | O(n log n) | O(n) | ✅ | 이미 정렬된 구간(run)을 찾아 짧은 구간은 삽입 정렬로 늘리고, run끼리 병합 | 실제 데이터(일부 정렬된 경우)에 매우 빠르고 안정 | 구현이 복잡함(run 탐지·병합 규칙) |

- **퀵 정렬의 최악 O(n²):** 이미 정렬된 입력에서 항상 첫 원소를 피벗으로 고르면, 한쪽은 0개이고 다른 쪽은 n-1개로 나뉩니다. 그러면 깊이가 log n이 아니라 n이 되어 n + (n-1) + … = O(n²)입니다. 피벗을 무작위로 고르거나 세 값의 중앙값으로 고르면 실제로는 거의 일어나지 않습니다.
- **힙 정렬이 불안정한 이유:** 루트를 맨 끝과 바꾸는 순간 같은 값끼리의 순서가 뒤집힐 수 있습니다. 예: 최대 힙 `[2a, 2b, 1]` → 2a를 끝으로 보냄 → 다음에 2b를 그 앞에 둠 → 결과 `[1, 2b, 2a]`(a·b는 원래 순서 표시).
- **Timsort와 병합 정렬의 관계:** 병합 정렬의 개량형입니다. 처음부터 반씩 쪼개지 않고, 입력에 이미 있는 정렬된 구간을 그대로 run으로 씁니다. 그래서 거의 정렬된 입력은 O(n)에 끝납니다. 이 프로젝트의 커밋 목록은 생성 순서라 timestamp 기준으로 이미 정렬되어 있으므로, Timsort였다면 `--sort-by=date`는 run 하나로 끝났을 것입니다.
- **이 프로젝트가 병합 정렬을 고른 이유:** 동률(같은 작성자·같은 초)을 생성 순서로 남기려면 **안정 정렬**이어야 합니다. 퀵·힙은 여기서 빠지고, 안정이면서 직접 설명하고 구현할 수 있는 가장 단순한 것이 병합 정렬입니다. 메모리 O(n)은 커밋 수 정도라 문제가 되지 않습니다.
- **보너스 TASK-008(정렬 실행 시간 비교)과의 연결:** 이 표에서 병합 정렬과 복잡도가 같으면서 추가 메모리가 O(1)인 **힙 정렬**을 골랐고, 차이가 실행 시간으로 크게 드러나는 O(n²) **삽입 정렬**을 더했습니다(사용자 결정). 퀵 정렬은 최악 O(n²)이고 재귀 스택 O(log n)을 써서 "같은 복잡도 + 메모리 덜 씀" 조건에 힙보다 덜 맞습니다.

### 삽입 정렬과 힙 정렬 (TASK-008 비교 대상)

**삽입 정렬**은 카드를 손에 쥐고 정리하는 방식입니다. 앞부분을 항상 정렬된 상태로 두고, 다음 원소를 꺼내 자기보다 큰 원소를 한 칸씩 뒤로 밀어 빈자리에 넣습니다([L94-104](/python/sorting.py#L94)). i번째 원소는 최대 i칸을 밀어야 하므로 1 + 2 + … + (n-1) = **O(n²)**입니다. 무작위 입력에서는 평균 i/2칸이라 여전히 O(n²)이고, 이미 정렬된 입력은 한 칸도 밀지 않아 O(n)입니다. 더 큰(`>`) 원소만 밀고 같은 값 앞에서 멈추므로 **안정 정렬**입니다([L100](/python/sorting.py#L100)).

**힙 정렬**은 리스트를 그대로 완전 이진 트리로 봅니다. i번 칸의 자식은 2i+1, 2i+2번 칸입니다([L72](/python/sorting.py#L72)). 먼저 자식이 있는 마지막 칸부터 거꾸로 "내려보내기"를 해서 모든 부모가 자식보다 큰 **최대 힙**을 만듭니다([L57-58](/python/sorting.py#L57)). 그러면 맨 앞(루트)이 최댓값이므로, 루트를 정렬되지 않은 구간의 맨 뒤와 바꾸고 구간을 한 칸 줄인 뒤 새 루트를 다시 내려보냅니다([L61-63](/python/sorting.py#L61)). 내려보내기는 트리 높이 log n만큼이고 n번 반복하므로 **최악도 O(n log n)**입니다. 자리 바꾸기만 하고 내려보내기도 재귀 없이 반복문이라 **추가 메모리 O(1)**입니다. 대신 멀리 떨어진 원소끼리 바꾸므로 불안정합니다(위 표 아래 예시).

| 정렬 | 평균 | 최악 | 추가 메모리 | 안정 | 이 프로젝트에서 |
| --- | --- | --- | --- | --- | --- |
| 병합 | O(n log n) | O(n log n) | O(n) | ✅ | `LOG --sort-by` + 비교 |
| 힙 | O(n log n) | O(n log n) | O(1) | ❌ | 비교만 |
| 삽입 | O(n²) | O(n²) | O(1) | ✅ | 비교만 |

힙·삽입 정렬은 메모리를 아끼는 것이 장점이라 새 리스트를 만들지 않고 **입력 리스트를 직접 바꾸고 `None`을 돌려줍니다.** `merge_sort`(새 리스트 반환)와 쓰는 법이 달라서, benchmark는 복사본을 넘기고 결과를 꺼내는 방식만 다르게 처리합니다([L34-42](/python/benchmark.py#L34)).

### 왜 DIFF는 LCS(최장 공통 부분 수열)로 비교하는가

같은 줄 번호끼리 비교하면 앞에 한 줄만 끼어들어도 뒤의 모든 줄이 "다름"이 됩니다. 그래서 두 파일에서 **순서를 지키며 공통으로 남길 수 있는 줄을 최대로** 고르고(LCS), 나머지를 삭제(`-`)·추가(`+`)로 봅니다. 공통이 최대이면 바뀐 줄 수가 최소가 됩니다.

`dp[i][j]`는 `a[i:]`와 `b[j:]`의 LCS 길이입니다. 두 줄이 같으면 `1 + dp[i+1][j+1]`, 다르면 한쪽을 건너뛴 값 중 큰 쪽입니다([L15-20](/python/diff.py#L15)). 표를 뒤에서부터 채웠기 때문에 출력은 `(0, 0)`에서 앞으로 따라가며 바로 쌓을 수 있습니다. 앞에서부터 채우면 끝에서 거꾸로 따라간 뒤 결과를 뒤집어야 합니다. 표 크기 때문에 시간·메모리는 O(n·m)입니다.

## 4. 구현 흐름

### 4-1. 입력 → 토큰

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | `input("mini-git> ")`. Ctrl-D·Ctrl-C는 줄바꿈 후 종료 | [L182-187](/python/main.py#L182) |
| 2 | `shlex.split`으로 분리. `commit "Add login"` → `["commit", "Add login"]` | [L14](/python/main.py#L14) |
| 3 | 닫히지 않은 따옴표는 `ValueError` → `Invalid args` | [L15-17](/python/main.py#L15) |
| 4 | 빈 줄은 건너뛰고, `exit`·`quit`(대소문자 무시)이면 루프 종료 | [L192-196](/python/main.py#L192) |

### 4-2. 명령 분기 → 출력 문구

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | `tokens[0].lower()`로 대소문자 무시 | [L33](/python/main.py#L33) |
| 2 | INIT·BRANCH·SWITCH·COMMIT은 인자 정확히 1개. `commit Add login`(인자 2개)·`commit ""`는 `Invalid args` | [L36-39](/python/main.py#L36) |
| 3 | `Repository` 메서드 호출 후 미션 8절 문구로 출력 | [L43-61](/python/main.py#L43) |
| 4 | LOG·ANCESTORS·PATH는 `graph` 함수로 결과를 받아 출력 (4-4~4-6) | [L63-131](/python/main.py#L63) |
| 5 | 그 밖의 명령은 `Unknown command: <원문>` | [L174](/python/main.py#L174) |

에러는 모두 `MiniGitError(문구)`로 던집니다. 깊은 곳(`Repository`)에서 나도 REPL은 `print(e)` 한 줄로 처리하고([L199-200](/python/main.py#L199)), 에러가 나면 상태를 바꾸기 전에 멈춥니다.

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
| `init` | 이미 초기화면 `Already initialized` | `author`, `branches = {main: None}`, `current_branch = main` | [L64-72](/python/repository.py#L64) |
| `branch` | INIT 전이면 `Not initialized`, 같은 이름이면 `Branch already exists` | 새 이름 → 현재 HEAD hash | [L74-81](/python/repository.py#L74) |
| `switch` | 없는 이름이면 `Unknown branch` | `current_branch` | [L83-90](/python/repository.py#L83) |
| `commit` | INIT 전이면 `Not initialized` | 새 Commit 추가, 역색인 갱신, 현재 브랜치 HEAD를 새 hash로 | [L92-100](/python/repository.py#L92), [L123-140](/python/repository.py#L123) |
| `merge` | 4-9 참고 | 부모 2개인 Commit 추가, 나머지는 `commit`과 같음(대상 브랜치는 그대로) | [L102-121](/python/repository.py#L102) |

경계 사례: 첫 커밋 전에는 HEAD가 `None`이라 부모가 빈 리스트인 루트 커밋이 됩니다. 첫 커밋 전에 만든 브랜치도 `None`을 복사하므로, 그 브랜치의 첫 커밋 역시 루트가 됩니다. 이렇게 하면 서로 연결되지 않은 커밋이 생겨 이후 PATH의 `No path`를 보여 줄 수 있습니다.

### 4-4. LOG: Kahn 위상 정렬

LOG와 ANCESTORS는 상태를 바꾸지 않고 `commits`를 읽기만 합니다. 아래 예는 시연 demo2의 그래프입니다(c1에서 feature로 c2, main으로 c3 → c4).

```text
c1 ─┬─ c2 (feature)
    └─ c3 ── c4 (main)
```

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | 인자가 없으면 위상 정렬(인자가 있으면 4-8 `--sort-by`), INIT 전이면 `Not initialized` | [L85-91](/python/main.py#L85) |
| 2 | parents(역간선)를 뒤집어 부모 → 자식 목록(`edges`)을 만들고, 부모마다 진입 차수를 1씩 올림. 루트·자식 없는 커밋은 `defaultdict`가 0·빈 목록으로 읽음 | [L22-29](/python/graph.py#L22) |
| 3 | 진입 차수 0(루트)을 큐에 넣고, 꺼낼 때마다 자식의 차수를 1 줄여 0이 되면 큐에 넣음 | [L31-47](/python/graph.py#L31) |
| 4 | 커밋이 없으면 `No commits`, 있으면 `commit hash (author, timestamp) [branch]` + 메시지 | [L93-101](/python/main.py#L93) |

```text
준비      indegree = {c1:0, c2:1, c3:1, c4:1}   children = {c1:[c2,c3], c3:[c4]}   queue = [c1]
c1 꺼냄   order = [c1]           c2→0, c3→0 → queue = [c2, c3]
c2 꺼냄   order = [c1, c2]       자식 없음  → queue = [c3]
c3 꺼냄   order = [c1, c2, c3]   c4→0     → queue = [c4]
c4 꺼냄   order = [c1, c2, c3, c4]          queue = []  → 끝
```

merge 커밋(부모 2개, 4-9)은 진입 차수가 2라 두 부모가 모두 꺼내진 뒤에야 큐에 들어갑니다. 커밋마다 한 번 꺼내고 간선마다 한 번 차수를 줄이므로 O(V+E)입니다.

### 4-5. ANCESTORS: BFS 조상 탐색

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | 인자가 1개가 아니면 `Invalid args` | [L104-105](/python/main.py#L104) |
| 2 | `get_commit`: INIT 전이면 `Not initialized`, 없는 hash면 `Unknown commit: <hash>` | [L107](/python/main.py#L107), [L55-62](/python/repository.py#L55) |
| 3 | 시작 커밋을 visited·큐에 넣고, 꺼낸 커밋의 parents 중 처음 보는 것만 결과·큐에 추가 | [L57-71](/python/graph.py#L57) |
| 4 | 결과가 없으면(루트) `No ancestors`, 있으면 `Ancestors of <hash>:` + `- hash: message` | [L110-117](/python/main.py#L110) |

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
| 1 | 인자가 2개가 아니면 `Invalid args` | [L120-121](/python/main.py#L120) |
| 2 | `get_commit`으로 두 hash 확인: INIT 전이면 `Not initialized`, 없으면 `Unknown commit: <hash>` | [L124-125](/python/main.py#L124) |
| 3 | parents를 양방향 이웃 목록으로 만듦(LOG의 `edges`는 부모 → 자식 한쪽만) | [L89-93](/python/graph.py#L89) |
| 4 | goal에서 BFS로 거리표 `dist`. `dist`에 있으면 방문한 것 | [L95-106](/python/graph.py#L95) |
| 5 | start가 `dist`에 없으면 연결이 없음 → 빈 목록 | [L108-110](/python/graph.py#L108) |
| 6 | start부터 거리 1 작은 이웃 중 최소 hash로 전진, goal에서 멈춤 | [L112-128](/python/graph.py#L112) |
| 7 | 빈 목록이면 `No path`, 아니면 `Path: h1 -> h2 -> ...` | [L128-131](/python/main.py#L128) |

```text
r0 ─┬─ a1 ── a2 ─┬─ m0      path r0 m0   (m0의 부모: a2, b1)
    └─ b1 ───────┘
1단계  goal m0에서 BFS   dist = {m0:0, a2:1, b1:1, a1:2, r0:2}
2단계  r0(2)  이웃 a1(2), b1(1) → 후보 b1        → result = [r0, b1]
       b1(1)  이웃 r0(2), m0(0) → 후보 m0        → result = [r0, b1, m0]  끝
       a1이 b1보다 사전순은 작지만, 거리가 줄지 않아 후보에서 빠짐
```

`""`를 "아직 후보 없음" 표시로 쓰므로, 비교 전에 비어 있으면 먼저 채웁니다([L124](/python/graph.py#L124)). `""`는 어떤 문자열보다 작아서 `min`으로만 비교하면 끝까지 `""`로 남아 무한 루프가 됩니다(C++ 실습에서 실제로 겪은 문제).

### 4-7. SEARCH: 역색인 조회

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | COMMIT 때 메시지를 `split()` 후 `lower()`한 토큰과 author(lower)를 색인에 추가 | [L137](/python/repository.py#L137), [L20-27](/python/index.py#L20) |
| 2 | 인자가 1개가 아니면 `Invalid args`. `search login feature`(따옴표 없음)도 인자 2개 | [L134-135](/python/main.py#L134) |
| 3 | `--author=`로 시작하면 그 뒤를 이름으로, 아니면 인자 전체를 키워드로. 비어 있으면 `Invalid args` | [L138-143](/python/main.py#L138) |
| 4 | INIT 전이면 `Not initialized` | [L145](/python/main.py#L145) |
| 5 | `search_author`나 `search_keyword`로 hash 목록을 받음 | [L147-150](/python/main.py#L147) |
| 6 | 비어 있으면 `No commits found`, 있으면 `Found N commit(s):` + 빈 줄 + `- hash: message` | [L152-160](/python/main.py#L152) |

```text
c1 "Initial commit"   keyword = {initial:[c1], commit:[c1]}
c2 "Add login feature"         + {add:[c2], login:[c2], feature:[c2]}
c3 "Add payment feature"       add:[c2,c3], feature:[c2,c3], + payment:[c3]
                      author  = {alice:[c1,c2,c3]}

search "add feature"  후보 add → [c2, c3],  feature set {c2, c3}  → c2 ✓, c3 ✓  → Found 2 commits
search log            keyword에 "log" 키 없음 → [] → No commits found (login의 일부여도 못 찾음)
```

### 4-8. LOG --sort-by: 병합 정렬

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | 인자가 2개 이상이거나 `--sort-by=`로 시작하지 않으면 `Invalid args`. 옵션 이름·값은 lower로 바꿔 비교 | [L71-78](/python/main.py#L71) |
| 2 | 값이 `date`·`author`가 아니면(빈 값 포함) `Invalid args` | [L80-83](/python/main.py#L80) |
| 3 | INIT 전이면 `Not initialized` | [L85](/python/main.py#L85) |
| 4 | 생성 순서 리스트를 key 함수와 함께 `merge_sort`에 넘김 | [L87-89](/python/main.py#L87) |
| 5 | 출력은 LOG와 같은 형식, 커밋이 없으면 `No commits` | [L93-101](/python/main.py#L93) |

```text
key = author.lower(),  입력 [b1, a1, b2, a2]  (b·a는 작성자, 숫자는 생성 순서)
나누기   [b1, a1]          [b2, a2]
         [b1] [a1]         [b2] [a2]
합치기   [a1, b1]          [a2, b2]          (b > a라 오른쪽 a 먼저)
         a1 vs a2 같음 → 왼쪽 a1 먼저(<=)    → [a1, a2, ...]
         b1 vs b2 같음 → 왼쪽 b1 먼저        → [a1, a2, b1, b2]  같은 작성자 안에서 생성 순서 유지
```

REPL에서는 timestamp가 실제 시각이라 생성 순서대로 늘어나고, 작성자가 INIT 때 1명이라 date·author 정렬 모두 생성 순서와 같게 나옵니다. 정렬이 실제로 순서를 바꾸는 경우(섞인 입력, 동률 안정성)는 `merge_sort`를 직접 호출해 확인했습니다(6절).

### 4-9. MERGE: 부모 2개인 커밋

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | 인자가 정확히 1개가 아니면 `Invalid args`(INIT·COMMIT과 같은 검사) | [L36-39](/python/main.py#L36) |
| 2 | INIT 전이면 `Not initialized`, 없는 브랜치면 `Unknown branch: <name>` | [L105-108](/python/repository.py#L105) |
| 3 | 현재 HEAD나 대상 HEAD가 비어 있으면(첫 커밋 전) `Nothing to merge` | [L110-114](/python/repository.py#L110) |
| 4 | 자기 자신 브랜치이거나 두 HEAD가 같으면 `Already up to date` | [L116-117](/python/repository.py#L116) |
| 5 | `parents = [현재 HEAD, 대상 HEAD]`, 메시지 `Merge branch '<name>'`로 `_add_commit` | [L119-121](/python/repository.py#L119) |
| 6 | `_add_commit`: 저장 → 역색인 갱신 → 현재 브랜치만 이동. 출력은 COMMIT과 같은 `[<branch> <hash>] <message>` | [L123-140](/python/repository.py#L123), [L60-61](/python/main.py#L60) |

```text
merge feature 뒤 (c4 = merge, parents [c3, c2])
log           c1 → c2 → c3 → c4          c4 진입 차수 2: c2를 꺼내면 1, c3을 꺼내면 0 → 큐에
ancestors c4  c3, c2, c1                 c3→c1에서 c1 방문, c2→c1은 visited라 건너뜀
path c2 c3    dist(goal c3) = {c3:0, c1:1, c4:1, c2:2}
              c2의 이웃 c1(1), c4(1) 둘 다 후보 → hash가 작은 쪽으로 → Path: c2 -> min(c1,c4) -> c3
```

`commit`과 `merge`는 "부모 목록을 정하는 방법"만 다르고 나머지(시각·hash·저장·색인·브랜치 이동)는 같아서 `_add_commit` 하나로 묶었습니다([L123-140](/python/repository.py#L123)). 역색인도 여기서 갱신되므로 `search merge`로 merge commit을 찾을 수 있습니다.

### 4-10. DIFF: LCS 줄 단위 비교

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | 인자가 정확히 2개가 아니면 `Invalid args`. 저장소를 쓰지 않아 INIT 검사는 없음 | [L162-164](/python/main.py#L162) |
| 2 | file1, file2 순서로 UTF-8로 읽어 `splitlines`. 없음·디렉터리·권한·UTF-8 아님은 `Unknown file: <path>` | [L20-28](/python/main.py#L20) |
| 3 | LCS 표를 뒤에서부터 채움 | [L12-20](/python/diff.py#L12) |
| 4 | `(0, 0)`부터 따라감: 같으면 `" "`, 아래쪽(a를 건너뜀)이 크거나 같으면 `"-"`, 아니면 `"+"` | [L22-36](/python/diff.py#L22) |
| 5 | 한쪽이 끝나면 남은 줄을 `-` 또는 `+`로 붙임 | [L38-42](/python/diff.py#L38) |
| 6 | 전부 공통이면 `No differences`, 아니면 줄마다 `<접두어> <줄>` | [L169-172](/python/main.py#L169) |

```text
a = [Mini Git, init main, commit login, commit payment, end]
b = [Mini Git, init main, commit login page, commit payment, merge feature, end]
LCS = Mini Git, init main, commit payment, end (4줄)

  Mini Git
  init main
- commit login            ← 동률이면 삭제를 먼저 내서 "- 옛 줄" 다음 "+ 새 줄"
+ commit login page
  commit payment
+ merge feature
  end
```

동률일 때 `>=`로 삭제를 먼저 고르는 것은 출력 모양을 위한 선택입니다([L30-32](/python/diff.py#L30)). `>`로 바꿔도 공통 줄 수는 같고 `+`·`-` 순서만 바뀝니다.

### 4-11. 정렬 실행 시간 비교 (보너스)

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | `random.Random(42)`로 크기별(100·500·1000·2000·4000) 정수 리스트를 만듦. 시드가 같아 실행마다 같은 입력 | [L52-57](/python/benchmark.py#L52) |
| 2 | 알고리즘마다 `list(data)`로 복사본을 만든 뒤(측정 밖) 시작 시각을 잼 | [L32-34](/python/benchmark.py#L32) |
| 3 | 병합은 새 리스트를 받고, 힙·삽입은 복사본을 직접 정렬 | [L35-41](/python/benchmark.py#L35) |
| 4 | 끝 시각과의 차이를 ms로 바꿈 | [L42](/python/benchmark.py#L42) |
| 5 | 이웃한 두 값이 모두 앞 <= 뒤인지 확인(표준 정렬 API 없이). 아니면 `RuntimeError` | [L20-26](/python/benchmark.py#L20), [L44-45](/python/benchmark.py#L44) |
| 6 | 크기마다 한 줄로 세 시간을 출력 | [L55-59](/python/benchmark.py#L55) |

측정 결과(Claude가 한 번 실행, Python 3.12.13, macOS, 단위 ms):

```text
  size   merge(ms)    heap(ms)   insertion(ms)
   100        1.03        0.18            0.21
   500        1.17        1.32            6.27
  1000        2.47        2.85           28.14
  2000        5.50        6.29          113.84
  4000       11.87       14.31          476.91
```

- **삽입 정렬은 크기가 2배면 약 4배:** 1000 → 2000 → 4000에서 28 → 114 → 477ms로 매번 약 4배입니다. O(n²)이라 n이 2배면 (2n)² = 4n²이기 때문입니다.
- **병합·힙 정렬은 2배 남짓:** 같은 구간에서 2.5 → 5.5 → 11.9ms(병합), 2.9 → 6.3 → 14.3ms(힙)입니다. n log n은 n이 2배면 2 × (log 2n / log n)배라 2배보다 조금 큽니다. 4000개에서 삽입 정렬은 병합 정렬보다 약 40배 느립니다.
- **힙이 병합보다 조금 느린 이유:** 복잡도는 같지만 힙은 내려보내기마다 key 비교가 두 번(두 자식 비교 + 부모와 비교)이고, 2i+1번처럼 멀리 떨어진 칸을 오가 캐시 효율이 나쁩니다. 힙의 장점은 속도가 아니라 **추가 메모리 O(1)**입니다.
- **크기 100의 병합 1.03ms는 측정 잡음:** 첫 측정이라 함수 호출 준비 비용이 섞인 것으로 보입니다(500개보다 느림). 작은 입력에서는 상수 비용이 커서 삽입 정렬이 병합보다 빠를 수도 있습니다(Timsort가 짧은 구간에 삽입 정렬을 쓰는 이유). 반복 측정·평균은 이번 범위 밖입니다.
- 시간은 컴퓨터·실행마다 달라지므로, 숫자 자체보다 **크기를 2배로 할 때 몇 배가 되는지**를 봅니다.

### 4-12. 시연 스크립트

TASK마다 시연 파일이 따로 있습니다. [scripts/demo1.py](/scripts/demo1.py)(TASK-001, 15단계)와 [scripts/demo2.py](/scripts/demo2.py)(TASK-002, 19단계), [scripts/demo3.py](/scripts/demo3.py)(TASK-003, 24단계), [scripts/demo4.py](/scripts/demo4.py)(TASK-004, 26단계), [scripts/demo5.py](/scripts/demo5.py)(TASK-005, 18단계), [scripts/demo6.py](/scripts/demo6.py)(TASK-006, 23단계), [scripts/demo7.py](/scripts/demo7.py)(TASK-007, 17단계)는 `parse_line`·`execute`를 같은 프로세스에서 호출하고, 실행 전 상태를 스냅샷으로 떠 둔 뒤 실행 후 화면에서 바뀐 칸만 초록으로 칠합니다. 각 TASK 완료 기준의 정상 동작과 에러 문구를 모두 단계로 넣었습니다. demo4는 상태 칸 아래에 keyword·author 색인도 보여 줍니다. 한 화면이 터미널 창보다 길면 위쪽 명령·결과가 밀려 올라가 보이지 않으므로, 칸 수를 시연에 필요한 만큼만 잡아 모든 시연이 30줄 이하입니다. demo2~6은 hash가 실행마다 달라서 시나리오에 `{c1}` 같은 자리표시를 쓰고 실행 직전에 실제 hash로 바꿉니다. demo7은 비교할 파일을 실행할 때 `build/tmp/demo7/`에 만들고, 상태 칸에 그 파일 내용을 보여 줍니다. 사용법과 화면 읽는 법은 [demo-scenario.md](/docs/demo-scenario.md)에 있습니다.

| 항목 | 값 | 의미 |
| --- | --- | --- |
| 실행 | `python3.12 python/main.py` | 미션은 Python 3.10 이상(`list[str]`, `str \| None` 문법). 기본 `python3`는 3.9.6이라 쓰지 않음 |
| timestamp | `YYYY-MM-DD HH:MM:SS` | 실제 시각 |
| hash | sha1 앞 6자리 + 카운터 재시도 | 세션 내 유일 |
| LOG 순서 | Kahn 큐(FIFO) | 부모가 항상 먼저. 서로 독립인 커밋은 큐에 들어간 순서 |
| ANCESTORS 순서 | BFS | 가까운 조상 먼저, 자기 자신 제외 |
| PATH 출력 | `Path: a -> b -> c` | 미션 8절 예시 형식. 같은 커밋이면 `Path: a`, 연결이 없으면 `No path` |
| SEARCH 일치 | 공백 split + lower 토큰의 정확 일치, 여러 단어는 AND | 부분 문자열·구두점 제거 없음. 결과는 생성 순서 |
| `--sort-by` | 오름차순, 안정 병합 정렬 | date는 오래된 것부터, author는 이름 a→z(대소문자 무시). 동률은 생성 순서 |
| DIFF 출력 | `  `공통 / `- `file1에만 / `+ `file2에만 | 원래 순서대로 전체 줄. 차이가 없으면 `No differences` |

## 5. 재현

<details><summary>실행 → 확인 (펼치기)</summary>

Python 3.10 이상이 필요합니다.

```bash
# [PC] Codyssey-B5-2-MiniGit — 시연 (엔터로 한 단계씩, --auto는 자동)
python3.12 scripts/demo1.py
python3.12 scripts/demo2.py
python3.12 scripts/demo3.py
python3.12 scripts/demo4.py
python3.12 scripts/demo5.py
python3.12 scripts/demo6.py
python3.12 scripts/demo7.py

# [PC] Codyssey-B5-2-MiniGit — 보너스: 정렬 3종 실행 시간 비교 (크기 2배마다 삽입은 약 4배, 병합·힙은 2배 남짓)
python3.12 python/benchmark.py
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
mini-git> search "add"            # Found 2 commits: / (빈 줄) / - yyyyyy: Add login / - zzzzzz: Add payment
mini-git> search LOGIN            # Found 1 commit: / (빈 줄) / - yyyyyy: Add login
mini-git> search log              # No commits found (토큰 정확 일치)
mini-git> search --author=alice   # Found 3 commits: ...
mini-git> search                  # Invalid args
mini-git> log --sort-by=author    # xxxxxx → yyyyyy → zzzzzz (작성자가 같아 생성 순서 유지)
mini-git> LOG --SORT-BY=Date      # 같은 결과 (대소문자 무시)
mini-git> log --sort-by=name      # Invalid args
mini-git> merge feature           # [main wwwwww] Merge branch 'feature' (부모 zzzzzz, yyyyyy)
mini-git> ancestors wwwwww        # zzzzzz, yyyyyy, xxxxxx (xxxxxx는 한 번만)
mini-git> path yyyyyy zzzzzz      # Path: yyyyyy -> (xxxxxx와 wwwwww 중 작은 hash) -> zzzzzz
mini-git> merge main              # Already up to date
mini-git> commit Add login        # Invalid args
mini-git> switch nope             # Unknown branch: nope
mini-git> diff build/tmp/demo7/a.txt build/tmp/demo7/b.txt   # demo7을 한 번 실행하면 파일이 생김. "  "/"-"/"+" 줄
mini-git> diff build/tmp/demo7/a.txt build/tmp/demo7/same.txt  # No differences
mini-git> diff nope.txt build/tmp/demo7/a.txt  # Unknown file: nope.txt
mini-git> quit
```

</details>

## 6. 검증과 한계

**현재 버전 검증 (2026-11-29 ~ 2026-12-21)**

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
| TASK-003 시연 demo3·직접 입력 | 사용자 | 확인 |
| TASK-004 `py_compile`(`python/*.py`, `demo4.py`), 기존 demo1~3 자동 실행 | Claude | 통과 (15/15, 19/19, 24/24) |
| `demo4.py --auto` 파이프 모드 | Claude | 26/26 통과 (8절 흐름 SEARCH 15 + 중복 단어·공백 이름 4 + 에러 7) |
| TASK-004 시연 demo4·직접 입력 | 사용자 | 시연은 사용자가 직접 보며 확인하기로 하고 완료 처리 (2026-12-21) |
| TASK-005 `merge_sort` 직접 호출: 빈 리스트·1개, 무작위 200회(정렬 + 동률 원래 순서 유지), 입력 리스트 불변 | Claude | 통과 |
| `sorted(`·`.sort(` grep (`python/`) | Claude | 없음 |
| `demo5.py --auto` 파이프 모드, 기존 demo1~4 자동 실행 | Claude | 18/18 통과 (8절 흐름 LOG·sort-by 11 + 에러·빈 결과 7), 기존 15·19·24·26 모두 통과 |
| TASK-005 시연 demo5·직접 입력 | 사용자 | 시연은 사용자가 직접 보며 확인하기로 하고 완료 처리 (2026-12-21) |
| TASK-006 함수 직접 호출: merge 부모 순서 `[현재, 대상]`·현재 브랜치만 이동, 다이아몬드에서 LOG·ANCESTORS·PATH 동률(`min(c1, c4)`), 에러 4종(`Unknown branch`·`Nothing to merge`·`Already up to date`·`Invalid args`) | Claude | 통과 |
| `demo6.py --auto` 파이프 모드, 기존 demo1~5 자동 실행(commit 리팩터 회귀 확인) | Claude | 23/23 통과 (merge 그래프 12 + 에러 11), 기존 15·19·24·26·18 모두 통과 |
| TASK-006 시연 demo6·직접 입력 | 사용자 | 시연은 사용자가 직접 보며 확인하기로 하고 완료 처리 (2026-12-21) |
| TASK-007 `diff_lines` 직접 호출: 빈 입력 한쪽·양쪽, 같음, 중간 교체, 앞·뒤 추가, 완전히 다름, `ABCBDAB`/`BDCABA`(LCS 4). 모든 경우에서 공통+삭제 = file1, 공통+추가 = file2 | Claude | 통과 |
| `demo7.py --auto` 파이프 모드, 기존 demo1~6 자동 실행 | Claude | 17/17 통과 (비교 7 + 에러 7 + 저장소와 독립 3), 기존 15·19·24·26·18·23 모두 통과 |
| TASK-007 시연 demo7·직접 입력 | 사용자 | 시연은 사용자가 직접 보며 확인하기로 하고 완료 처리 (2026-12-21) |
| TASK-008 `heap_sort`·`insertion_sort` 직접 호출: 빈 리스트·1개·같은 값·역순·이미 정렬·무작위 200개 결과가 `merge_sort`와 같음, 삽입 정렬이 같은 key의 입력 순서 유지(300개) | Claude | 13/13 통과 |
| `python/benchmark.py` 실행(4-11 표), 기존 `demo5.py --auto` 회귀 | Claude | 표 출력·전체 0.7초, 18/18 통과 |
| TASK-008 benchmark 실행: 표 5줄, 2배마다 삽입 약 4배(27.9 → 113.8 → 450.6ms)·병합·힙 2배 남짓, 오름차순 확인 통과 | 사용자 | 확인 (2026-11-30) |
| 시연 화면 정리 뒤(demo4~6 높이 축소, 출처 문구 제거) `demo1~7 --auto` 재실행 | Claude | 15·19·24·26·18·23·17 모두 통과 (2026-12-21) |
| 제약 점검: `sorted(`·`.sort(`·그래프 라이브러리 import 없음, 모든 함수·클래스·모듈 docstring(`__init__` 제외) | Claude | 통과 (2026-12-21) |

- 한계: 저장소는 메모리에만 있어 종료하면 사라집니다.
- 한계: 커밋에는 파일 내용(스냅샷)이 없고 메시지·작성자·시각·부모만 있습니다.
- 한계: hash는 내용 주소가 아니라 카운터를 섞은 값이라, 같은 내용이라도 매번 다른 hash가 나옵니다(실제 Git과 다름).
- 한계: LOG에서 서로 독립인 커밋은 생성 순서가 아니라 Kahn 큐 순서입니다. 예: a → b → c(main) 뒤에 a에서 갈라진 d를 만들면 생성 순 a, b, c, d가 아니라 a, b, d, c로 나옵니다(둘 다 부모가 먼저라 미션 조건은 만족).
- 한계: PATH는 hash 길이가 모두 같다(6자리)는 전제로 칸마다 최소 hash를 고릅니다. 길이가 다른 이름이면 문자열 전체 비교와 결과가 달라질 수 있습니다(예: `c1->c10` 대 `c1->c2`).
- 한계: SEARCH는 공백으로만 나누므로 `bug,`와 `bug`는 다른 키입니다(미션의 최소 기준대로 구두점은 지우지 않음).
- 한계: author는 INIT 때 정한 1명이라 author 색인의 키도 하나뿐입니다. 작성자를 바꾸는 명령은 없습니다(미션 명령 범위 유지, 사용자 결정). 그래서 REPL의 `--sort-by=author`는 항상 생성 순서입니다.
- 한계: timestamp가 초 단위 실제 시각이라 `--sort-by=date`도 생성 순서와 같습니다. 같은 초에 만든 커밋은 동률이고 안정 정렬로 생성 순서를 유지합니다.
- 한계: MERGE는 파일 내용이 없어 충돌도 없고, 부모 2개인 커밋만 만듭니다. 대상이 이미 현재 HEAD의 조상이어도 새 merge commit을 만들고(fast-forward·조상 판단 없음, 사용자 결정), 현재 브랜치에 커밋이 없으면 `Nothing to merge`입니다(실제 Git은 fast-forward).
- 한계: merge 메시지 토큰은 `merge`, `branch`, `'feature'`(따옴표 포함)라 `search feature`로는 merge commit이 나오지 않습니다(SEARCH의 공백 split 규칙 그대로).
- 한계: DIFF는 `splitlines`로 나누므로 마지막 줄 끝 개행 유무와 `\r\n`·`\n` 차이는 다름으로 보지 않습니다. 같은 줄도 모두 출력하며(hunk·`@@` 없음), 표가 O(n·m)이라 수만 줄 파일에는 느립니다.
- 한계: 실행 시간 비교는 크기마다 1회 측정이라 작은 입력(100개)에서는 잡음이 큽니다. 입력도 무작위 정수 한 종류라, 이미 정렬된 입력(삽입 O(n))·역순 입력(삽입 최악)의 차이는 재지 않습니다. 메모리 사용량은 재지 않고 복잡도로만 설명합니다.
- 한계: 순환 감지는 하지 않습니다. 커밋은 이미 있는 HEAD만 부모로 삼아 구조상 순환이 생길 수 없기 때문입니다.

**더 보기**

- 왜 `shlex`를 쓰나 → 따옴표 안 공백을 한 인자로 묶고, 닫히지 않은 따옴표를 예외로 알려 줌 ([L14-17](/python/main.py#L14))
- `commit ""`은 왜 에러인가 → 빈 메시지는 인자가 있어도 의미가 없어 `Invalid args`로 처리 ([L38](/python/main.py#L38))
- 왜 큐를 list가 아니라 `deque`로 쓰나 → `list.pop(0)`은 뒤 원소를 모두 당겨 O(n)이고, `deque.popleft()`는 O(1) ([L39](/python/graph.py#L39))
- 생성 순서(dict 순서)를 그대로 출력해도 부모가 먼저 아닌가 → 지금 구조에서는 맞습니다. 다만 그건 "부모가 항상 먼저 만들어진다"는 저장 방식에 기댄 것이고, 위상 정렬은 그래프 구조(진입 차수)만으로 순서를 보장합니다.

## 7. 평가 대비 질문

- Q. Git 커밋 그래프가 트리가 아니라 DAG인 이유는? → 근거: [L96-98](/python/repository.py#L96)
- Q. 브랜치를 커밋 목록이 아니라 hash 하나로 저장해도 되는 이유는? → 근거: [L41-42](/python/repository.py#L41), [L81](/python/repository.py#L81)
- Q. hash로 커밋을 찾는 시간복잡도는? 리스트로 저장했다면? → 근거: [L37-39](/python/repository.py#L37)
- Q. 6자리 hash가 겹칠 수 있는데 어떻게 유일을 보장하나? → 근거: [L142-151](/python/repository.py#L142)
- Q. (예측) `init "Alice"` → `branch dev` → `commit "a"`를 하면 `a`의 부모는? 이어서 `switch dev` → `commit "b"`를 하면 `b`의 부모는? → 답: `a`는 루트(부모 없음, dev는 첫 커밋 전 HEAD `None`을 복사했으므로 main에 커밋해도 dev는 그대로), `b`도 루트. 근거: [L81](/python/repository.py#L81), [L96-98](/python/repository.py#L96)
- Q. `COMMIT Add login`(따옴표 없음)과 `COMMIT "Add login"`의 결과 차이는? → 근거: [L36-39](/python/main.py#L36)
- Q. Kahn 알고리즘에서 자식이 부모보다 먼저 나올 수 없는 이유는? → 근거: [L42-47](/python/graph.py#L42)
- Q. (예측) a → b → c(main), a에서 갈라진 d(feature)를 c 다음에 만들면 LOG 순서는? → 답: a, b, d, c. a를 꺼낼 때 자식 b, d가 큐에 들어가고, c는 b를 꺼낸 뒤에야 들어가기 때문. 근거: [L31-47](/python/graph.py#L31)
- Q. ANCESTORS에서 visited가 없으면 어떤 입력에서 결과가 틀리나? → 답: merge로 같은 조상에 두 길로 닿는 그래프(예: m의 부모 c, d가 모두 a의 자식)에서 a가 두 번 나옴. 근거: [L65-69](/python/graph.py#L65)
- Q. (예측) 위 demo2 그래프에서 `ancestors c2`의 결과는? c2가 c4의 조상이 아닌 이유는? → 답: c1 하나. parents 방향만 따라가므로 c4 → c3 → c1에서 c2로 내려가지 않음. 근거: [L64](/python/graph.py#L64)
- Q. PATH가 무방향이어야 하는 이유는? parents만 따라가면 어떤 입력에서 틀리나? → 답: 다른 브랜치 커밋 사이(c2 → c4)는 공통 조상으로 올라갔다 내려와야 함. parents만 보면 위로만 가서 `No path`. 근거: [L89-93](/python/graph.py#L89)
- Q. 최단 경로가 여러 개일 때 사전순 최소를 정렬 없이 고르는 방법은? → 근거: [L116-128](/python/graph.py#L116)
- Q. (예측) start에서 매번 "가장 작은 이웃"으로만 가면 어떤 그래프에서 틀리나? → 답: 작은 이웃이 더 긴 길로 이어질 때. 위 4-6의 `path r0 m0`에서 a1로 가면 3칸, 정답 b1 쪽은 2칸. 근거: [L121](/python/graph.py#L121)
- Q. 2단계에 visited가 필요 없는 이유는? → 답: 한 칸마다 거리가 1씩 줄어 되돌아갈 수 없고, 거리 0인 goal에서 멈춤. 근거: [L112-128](/python/graph.py#L112)
- Q. 역색인 검색이 순회 검색보다 빠른 이유를 시간복잡도로 설명하면? 대가는? → 답: 순회 O(N·L), 역색인은 dict 조회 평균 O(1) + 결과 O(k). 대가는 COMMIT마다 토큰 수만큼 갱신하는 비용과 메모리. 근거: [L1-9](/python/index.py#L1)
- Q. (예측) `commit "fix bug, fix test"` 뒤 `search bug`의 결과는? → 답: `No commits found`. 색인 키는 `bug,`(쉼표 포함)라 `bug`와 다름. 근거: [L24-25](/python/index.py#L24)
- Q. 같은 단어가 두 번 나오는 메시지에서 hash가 두 번 들어가지 않는 이유는? → 답: 커밋은 차례로 하나씩 들어오므로 목록의 마지막 원소가 이 hash인지만 보면 됨. 근거: [L52-61](/python/index.py#L52)
- Q. 여러 단어 AND 결과가 정렬 없이 생성 순서로 나오는 이유는? → 답: 색인 목록이 생성 순서로 쌓이고, 첫 단어 목록을 앞에서부터 거르기 때문. 근거: [L36-45](/python/index.py#L36)
- Q. 병합 정렬의 평균·최악 시간복잡도와 추가 메모리는? 퀵 정렬과 다른 점은? → 답: 둘 다 O(n log n), 메모리 O(n). 퀵 정렬은 피벗이 나쁘면 최악 O(n²)이지만 제자리 정렬. 근거: [L8-22](/python/sorting.py#L8)
- Q. 병합·퀵·힙 정렬 중 최악에도 O(n log n)인 것은? 추가 메모리 없이 그런 것은? → 답: 병합·힙. 추가 메모리 O(1)은 힙. 근거: 3절 O(n log n) 정렬 비교 표
- Q. Python `sorted()`는 어떤 정렬인가? 병합 정렬과의 관계는? → 답: Timsort. 이미 정렬된 구간(run)을 찾아 병합하는 병합 정렬의 개량형이라, 거의 정렬된 입력은 O(n). 근거: 3절 O(n log n) 정렬 비교 표
- Q. 병합 정렬이 안정 정렬인 이유는? `<=`를 `<`로 바꾸면? → 답: 같을 때 왼쪽(원래 앞)을 먼저 넣어서. `<`면 같은 값에서 오른쪽이 먼저 들어가 순서가 뒤집힘. 근거: [L33](/python/sorting.py#L33)
- Q. 정렬 코드를 하나만 쓰고 date·author 두 기준을 지원하는 방법은? → 답: 비교할 값을 꺼내는 key 함수를 인자로 넘김. 근거: [L66-69](/python/main.py#L66), [L89](/python/main.py#L89)
- Q. (예측) 작성자가 여럿이라면 `--sort-by=author`에서 같은 작성자의 커밋은 어떤 순서로 나오나? → 답: 생성 순서. 입력이 생성 순서이고 안정 정렬이라서. 근거: [L87-89](/python/main.py#L87)
- Q. merge commit을 만들어도 그래프가 DAG로 유지되는 이유는? → 답: 두 부모 모두 이미 존재하는 HEAD라 새 커밋에서 과거로만 이어짐. 근거: [L119-121](/python/repository.py#L119)
- Q. merge 기능을 넣으면서 LOG·ANCESTORS·PATH를 고치지 않아도 된 이유는? → 답: 처음부터 parents를 목록으로 다뤄 진입 차수 2(Kahn), 두 길로 닿는 조상(visited), 최단 경로 동률(최소 hash)을 처리해 둠. 근거: 3절 merge commit 표
- Q. (예측) c1 → c2(feature), c1 → c3(main), main에서 `merge feature`로 c4를 만든 뒤 `path c2 c3`의 결과는? → 답: 길이 2 경로 두 개 중 가운데 hash가 작은 쪽(c1 또는 c4). 근거: [L112-128](/python/graph.py#L112)
- Q. merge 뒤 feature 브랜치는 어디를 가리키나? → 답: 그대로 c2. 현재 브랜치(main)만 이동. 근거: [L123-140](/python/repository.py#L123)
- Q. LOG와 ANCESTORS의 시간복잡도는? → 답: 둘 다 O(V+E). 커밋마다 큐에서 한 번, 간선마다 한 번 봄. 근거: [L14-49](/python/graph.py#L14), [L52-73](/python/graph.py#L52)
- Q. DIFF에서 같은 줄 번호끼리만 비교하면 어떤 입력에서 틀리나? → 답: 맨 앞에 한 줄이 끼어들면 뒤의 모든 줄이 다름으로 나옴. LCS는 공통 줄을 최대로 남겨 `+` 한 줄로 끝남. 근거: [L15-20](/python/diff.py#L15)
- Q. LCS 표를 뒤에서부터 채운 이유는? → 답: `(0, 0)`부터 앞으로 따라가며 결과를 바로 쌓을 수 있어 뒤집을 필요가 없음. 근거: [L12-13](/python/diff.py#L12), [L22-36](/python/diff.py#L22)
- Q. (예측) file1 = `x, y`, file2 = `p, q`의 DIFF 출력은? → 답: `- x`, `- y`, `+ p`, `+ q`. 공통이 없고 동률마다 삭제를 먼저 고름. 근거: [L30-32](/python/diff.py#L30)
- Q. 병합 정렬과 복잡도가 같으면서 메모리를 덜 쓰는 정렬로 무엇을 골랐고, 대가는? → 답: 힙 정렬. 최악도 O(n log n)이고 추가 메모리 O(1)이지만 불안정하고, 실제로는 병합보다 조금 느림. 근거: [L47-63](/python/sorting.py#L47)
- Q. (예측) benchmark에서 크기를 4000 → 8000으로 늘리면 삽입 정렬 시간은? → 답: 약 4배(O(n²)). 병합·힙은 2배 남짓. 근거: 4-11 측정표
- Q. 힙 정렬의 내려보내기에서 두 자식 중 큰 쪽과 바꾸는 이유는? → 답: 작은 쪽과 바꾸면 올라간 자식이 다른 자식보다 작아 최대 힙 규칙이 깨짐. 근거: [L76-78](/python/sorting.py#L76)
- Q. 삽입 정렬에서 `>`를 `>=`로 바꾸면? → 답: 정렬은 되지만 같은 값도 밀어서 순서가 뒤집혀 불안정해짐. 근거: [L100](/python/sorting.py#L100)
- Q. benchmark에서 복사를 시간 측정 밖에서 하는 이유는? → 답: 세 알고리즘이 같은 입력을 정렬하게 하고, 정렬 시간만 비교하려고. 근거: [L31-34](/python/benchmark.py#L31)
- Q. DIFF의 시간·공간 복잡도는? → 답: 둘 다 O(n·m). (n+1)×(m+1) 표를 한 번씩 채움. 근거: [L14-20](/python/diff.py#L14)

## 부록

**기능 정리**

| 명령 | 출력 | 에러 |
| --- | --- | --- |
| `INIT <user>` | `Initialized repository.` / `Current branch: main` / `Current user: <user>` | `Already initialized` |
| `BRANCH <name>` | `Created branch: <name>` | `Not initialized`, `Branch already exists: <name>` |
| `SWITCH <name>` | `Switched to branch: <name>` | `Not initialized`, `Unknown branch: <name>` |
| `COMMIT <message>` | `[<branch> <hash>] <message>` | `Not initialized` |
| `MERGE <branch>` (보너스) | `[<branch> <hash>] Merge branch '<name>'` | `Not initialized`, `Unknown branch: <name>`, `Nothing to merge`, `Already up to date` |
| `LOG` | 커밋마다 `commit <hash> (<author>, <timestamp>) [<branch>]` + 메시지, 커밋이 없으면 `No commits` | `Not initialized`, `Invalid args`(`--sort-by=` 아닌 인자) |
| `LOG --sort-by=date\|author` | LOG와 같은 형식, 기준 오름차순(동률은 생성 순서) | `Not initialized`, `Invalid args`(빈 값·다른 기준·인자 2개 이상) |
| `ANCESTORS <hash>` | `Ancestors of <hash>:` + `- <hash>: <message>` 줄, 조상이 없으면 `No ancestors` | `Not initialized`, `Unknown commit: <hash>` |
| `PATH <hash1> <hash2>` | `Path: <h1> -> ... -> <h2>`, 연결이 없으면 `No path` | `Not initialized`, `Unknown commit: <hash>` |
| `SEARCH <keyword>` / `SEARCH --author=<name>` | `Found N commit(s):` + 빈 줄 + `- <hash>: <message>` 줄, 없으면 `No commits found` | `Not initialized`, `Invalid args`(인자 개수, 빈 키워드·이름) |
| `DIFF <file1> <file2>` (보너스) | 줄마다 `  `·`- `·`+ ` 접두어, 차이가 없으면 `No differences` (INIT 불필요) | `Unknown file: <path>`, `Invalid args`(인자가 2개 아님) |
| 공통 | — | `Invalid args`(인자 개수·따옴표), `Unknown command: <cmd>` |

**헷갈리는 개념 비교**

| 비교 | 이 구현 | 실제 Git | 차이 |
| --- | --- | --- | --- |
| hash | sha1(메시지·작성자·시각·카운터) 앞 6자리 | 커밋 내용 전체의 sha1(40자리) | Git은 내용이 같으면 hash가 같음(내용 주소) |
| 브랜치 | dict의 이름 → hash | `.git/refs/heads/<name>` 파일에 hash | 저장 위치만 다르고 개념은 같음 |
| HEAD | `current_branch` 이름 | `.git/HEAD`에 `ref: refs/heads/<name>` | 같음 |
| LOG | 저장소 전체 커밋, 부모 먼저(위상 정렬) | 기본은 현재 HEAD에서 닿는 커밋, 최신순 | Git도 `git log --topo-order --reverse`로 비슷한 순서를 볼 수 있음 |
| 조상 | BFS로 모든 조상 목록 | `git rev-list <hash>`(자기 자신 포함) | 이 구현은 자기 자신 제외 |
| diff | 두 파일 전체 줄을 LCS로 비교해 모두 출력 | Myers 알고리즘(최소 편집), 바뀐 곳 주변만 `@@` hunk로 출력 | 공통 줄을 최대로 남기는 목표는 같고 출력 범위·속도가 다름 |
