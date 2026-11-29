# TASK-002: LOG(Kahn 위상 정렬) + ANCESTORS(BFS)

상태: 완료 · 기준 SHA: `6a8dccc` · 다음: 없음

## 목표와 완료 기준

- 목표: `log`가 부모를 항상 자식보다 먼저 출력하고, `ancestors <hash>`가 도달 가능한 조상을 빠짐없이 출력함 (REQ-007, REQ-008)
- 완료 기준(사용자 테스트): 시연 `python3.12 scripts/demo2.py`(그래프 흐름 11단계 + 에러·빈 결과 8단계, 완료 기준 1~4 전부) + `python3.12 python/main.py`에 직접 입력(아래 3·4의 에러·빈 결과):
  1. 8절 흐름(init "Alice" → commit "Initial commit" → branch feature → switch feature → commit "Add login feature" → switch main → commit "Add payment feature") 후 `log`:
     ```text
     commit <h1> (Alice, <시각>) [main]
     Initial commit
     commit <h2> (Alice, <시각>) [feature]
     Add login feature
     commit <h3> (Alice, <시각>) [main]
     Add payment feature
     ```
  2. `ancestors <h3>` → `Ancestors of <h3>:` / `- <h1>: Initial commit`, `ancestors <h1>` → `No ancestors`
  3. `ancestors zzzzzz` → `Unknown commit: zzzzzz`, `ancestors` → `Invalid args`, `log x` → `Invalid args`
  4. INIT 전 `log` → `Not initialized`, INIT 직후 `log` → `No commits`
- 안 할 것: `LOG --sort-by`(TASK-005), PATH(TASK-003), 순환 감지(구조상 DAG)

## 계획 (승인본)

- 수정 파일: `graph.py`(신규: `topological_order`, `ancestors`), `repository.py`(`_require_init` → `require_init` 공개, `get_commit` 추가), `main.py`(`log`·`ancestors` 분기), `docs/tasks/TASK-002.md`, `docs/tasks/README.md`, `docs/study-note.md`
- 구현 방향:
  - `topological_order`: Kahn. 진입 차수 = `len(parents)`, 부모 → 자식 목록을 생성 순서로 만들고 차수 0인 커밋을 `deque`로 FIFO 처리.
  - `ancestors`: parents 방향 BFS, `visited` set으로 중복 제거, 자기 자신 제외, 가까운 순.
  - `get_commit`: 없으면 `Unknown commit: <hash>` (PATH에서도 재사용).
- 주의: 독립 커밋 순서는 생성 순서가 아니라 Kahn FIFO 순서(우선순위 큐는 정렬 API 금지에 걸릴 소지). 8절 예시 출력은 같음.
- 리뷰: 원하면

## 추가 계획 (승인본, 2026-11-29)

- 목표: 그래프 알고리즘을 사용자가 C++로 직접 구현해 보고, Claude가 그 로직을 Python으로 포팅 (5-1 방식)
- 수정 파일: 루트 Python 3개 → `python/`, 신규 `cpp-practice/Graph.h`(자료구조·원형)·`Graph.cpp`(빈 본문)·`graph_test.cpp`(Claude 작성 확인용 main), 시연 import 경로, 문서 경로, CLAUDE.md(디렉터리 규칙·진행 방식·C++ 빌드)
- 판정: C 대신 C++17 → C로 짤 이점이 없음(컨테이너 직접 구현은 5-1에서 함). STL `unordered_map`·`vector`·`queue`·`unordered_set`은 Python dict·list·deque·set과 1:1이고 미션 7절 "기본 자료형 허용"과 같은 성격. `std::sort`·`priority_queue`·그래프 라이브러리는 쓰지 않음
- 주의: `unordered_map`은 넣은 순서를 기억하지 않아 `CommitGraph.order`(생성 순서)를 따로 둠. 이 순서를 따라야 Python과 LOG 결과가 같음
- 기존 `python/graph.py`(Claude 구현)는 포팅 전까지 그대로 둠(사용자 결정)
- 완료 기준: `./build/graph` 출력이 모든 줄의 `(기대: ...)`와 같음(사용자 확인) → 포팅 후 `python3.12 scripts/demo2.py` 19/19(사용자 확인)

## 진행 기록

- 검증(Claude): `ast.parse` 문법 검사 통과. `build/tmp/t002.py`로 `execute`·`graph` 직접 호출 확인 통과 — 8절 흐름 LOG 순서·형식, 에러 문구 6종, merge·루트 2개가 섞인 그래프에서 모든 커밋 1회·부모 먼저, 조상 BFS 순서 `m,c,d,b,a`·중복 없음. REPL 입출력 실행은 하지 않음 — 사용자 테스트 대기.
- 범위 추가(사용자 요청): `docs/demo-scenario.md`의 "TASK마다 시나리오 추가" 규칙을 놓쳐 데모 확장을 "안 할 것"에 뒀던 것을 바로잡음. 요청에 따라 데모를 TASK별 파일로 분리. 처음엔 공통 모듈(`demo_core.py`)로 나누고 준비 명령을 숨겼으나, 사용자 지적(TASK-001 형식이 바뀜, 입력 명령이 안 보임, 단계가 너무 적음)으로 되돌림 → `scripts/demo.py`를 원본 그대로 `scripts/demo1.py`로, `scripts/demo2.py`는 demo1과 같은 형식의 독립 파일로 작성(11단계 모두 화면 표시, `{cN}` hash 자리표시, 출력 칸 9줄).
- 시연 보강(사용자 요청): 데모는 TASK 완료 기준을 반드시 확인해야 함 → demo1은 커밋 전 19단계 버전(지난 세션 기록에서 복원)에서 종료 시나리오만 빼 15단계로, demo2는 에러·빈 결과 시나리오 8단계를 더해 19단계로. 파이프 15/15, 19/19 통과, 기대값 틀리면 exit 1 확인.
- 시연 화면 수정(사용자 지적: demo2에서 입력 명령이 안 보임): demo2만 출력 칸을 9줄로 늘려 화면이 34줄이 됐고, 터미널보다 길어 위쪽 `mini-git>` 줄이 밀려난 것으로 판단 → demo1과 같은 4줄로 되돌림. 화면 29줄(LOG 실행 후만 33줄), 19/19 통과.
- 검증(Claude, 보강 전): 파이프 모드 demo1 5/5, demo2 11/11 통과(exit 0). LOG 순서·ANCESTORS 기대를 일부러 틀리면 ✗와 `기대:` 줄, exit 1. 의사 터미널에서 화면 높이 고정(demo1 29줄, demo2 34줄) 확인. 엔터로 진행하는 화면 확인은 사용자 몫.
- 디렉터리 정리·C++ 뼈대(Claude): Python 3개를 `python/`으로 이동, `cpp-practice/` 뼈대 작성. clang++ C++17 sanitizer 빌드 경고 없음(본문이 비어 출력은 전부 `[]`), 확인용 main 기대값을 현재 Python 구현으로 대조해 일치. 시연 demo1 15/15, demo2 19/19, `python/main.py` 직접 실행 확인.

- C++ 실습(사용자): `cpp-practice/Graph.cpp`의 `ancestors`(BFS + visited, 큐에 넣을 때 표시)·`topological_order`(indegree·edges를 지역 unordered_map으로, graph.order 순회) 직접 구현. 코칭 리뷰로 반환 누락·visited 표시 누락·불필요한 복사를 짚고 사용자가 수정. `./build/graph` 전 줄 기대값 일치, 경고 없음(Claude 확인).
- 포팅(Claude): 사용자 로직을 `python/graph.py`로 옮김(C++ `[]` 기본값 동작은 `defaultdict`, `graph.order`는 dict 순서로 대체, 반환 형식은 기존대로). C++ 확인 케이스 10/10, demo1 15/15, demo2 19/19, 기대값을 틀리면 exit 1 확인.
- 리뷰(reviewer, 기준 `6a8dccc`, 정적): 완료 기준 1~4 로직상 충족, 로직 오류·회귀·경계 문제 없음. 지적 1건(낮음): 완료 기준의 실행 명령이 이동 전 경로 `main.py` → `python/main.py`로 수정.
- 테스트(사용자, 2026-11-29): 시연 `demo2.py`와 직접 입력 확인 → 완료 처리.

## 결과

- 된 것: LOG(Kahn 위상 정렬)·ANCESTORS(BFS + visited). 사용자가 C++(`cpp-practice/Graph.cpp`)로 직접 구현 → Claude가 `python/graph.py`로 포팅. 디렉터리 정리(`python/`·`cpp-practice/`·`scripts/`), 시연 `scripts/demo2.py` 19단계.
- 남은 것: `LOG --sort-by`(TASK-005), merge 커밋 LOG·ANCESTORS 확인(TASK-006).
- 학습 파일: [study-note.md](/docs/study-note.md) 3절(위상 정렬·BFS), 4-4·4-5절.
