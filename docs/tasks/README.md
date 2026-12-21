# TASK 목록

<!-- 재개 지점입니다. 세션 시작 시 이 파일과 진행 중 TASK 파일만 읽습니다. 짧게 유지합니다. -->

진행 방식: 미션 · Claude 구현 · 모든 TASK 완료(2026-12-21) · 시연은 사용자가 직접 보며 확인

## 요구사항

<!-- 미션 원문의 필수·선택·보너스·제약. 사용자 테스트로 확인된 것만 체크하고 TASK를 붙입니다. -->

- [x] REQ-001 REPL: `mini-git>` 반복 입력, exit/quit 종료 (2절) — TASK-001
- [x] REQ-002 CLI 규칙: 대소문자 무시, 따옴표 인자, `--author=`/`--sort-by=` 형식, 표준 에러 문구 (4절) — TASK-001, 옵션은 TASK-004·005
- [x] REQ-003 커밋 그래프: hash/message/author/timestamp/parents, 0개 이상 부모, DAG, hash 조회용 dict, hash 유일 (4절) — TASK-001
- [x] REQ-004 INIT: main 브랜치·HEAD·author 설정 (4절) — TASK-001
- [x] REQ-005 BRANCH / SWITCH (4절) — TASK-001
- [x] REQ-006 COMMIT: HEAD를 부모로 새 커밋, 역색인 갱신 (4절) — TASK-001, 인덱스 갱신은 TASK-004
- [x] REQ-007 LOG: 부모가 자식보다 먼저(위상 정렬) (4절) — TASK-002
- [x] REQ-008 ANCESTORS: 도달 가능한 모든 조상 (4절) — TASK-002
- [x] REQ-009 PATH: 무방향 최단 경로, 동률이면 `hash1->hash2->...` 사전순 최소, 없으면 `No path` (4절) — TASK-003
- [x] REQ-010 역색인 2종(keyword, author) + `SEARCH <keyword>` / `SEARCH --author=<name>` (4절) — TASK-004
- [x] REQ-011 정렬 직접 구현(`sorted()`·`list.sort()` 금지) + `LOG --sort-by=date|author` (4·7절) — TASK-005
- [x] REQ-012 제약: 그래프 라이브러리 금지, 알고리즘 로직 분리, docstring, Python 3.10 이상 (6·7절) — 전 TASK(`sorted(`·`.sort(`·그래프 import 없음, 함수·클래스 docstring 확인)
- [x] REQ-013 제출물: 엔트리 포인트 `python/main.py` + `README.md` (2절) — 전 TASK
- [x] BONUS-1 `merge <branch_name>`: 부모 2개인 merge commit (5절) — TASK-006
- [x] BONUS-2 `diff <file1> <file2>`: 줄 단위 추가/삭제/공통 (5절) — TASK-007
- [x] BONUS-3 정렬 알고리즘 2개 이상 + 입력 크기별 실행 시간 비교 (5절) — TASK-008(병합·힙·삽입, `python/benchmark.py`)

## TASK

| TASK | 목표 | 상태 |
| --- | --- | --- |
| TASK-001 | REPL·파서 + INIT/BRANCH/SWITCH/COMMIT, Commit·Repository, hash 생성 (`python/main.py`, `python/repository.py`) | 완료 |
| TASK-002 | LOG(Kahn 위상 정렬) + ANCESTORS(BFS). C++ 실습(`cpp-practice/Graph.cpp`) → 포팅(`python/graph.py`) | 완료 |
| TASK-003 | PATH: 무방향 BFS + 사전순 최소 경로. C++ 실습 → 포팅(`python/graph.py`) | 완료 |
| TASK-004 | 역색인 + SEARCH keyword / --author, COMMIT 시 갱신 (`python/index.py`) | 완료 |
| TASK-005 | 안정 병합 정렬 직접 구현 + LOG --sort-by (`python/sorting.py`) | 완료 |
| TASK-006 | (보너스) MERGE: 두 HEAD를 부모로 (`python/repository.py`) | 완료 |
| TASK-007 | (보너스) DIFF: LCS 줄 비교 (`python/diff.py`) | 완료 |
| TASK-008 | (보너스) 정렬 3종(병합·힙·삽입) 실행 시간 비교 (`python/sorting.py`, `python/benchmark.py`) | 완료 |

TASK 파일은 각 TASK 계획 승인 후 `docs/tasks/TASK-NNN.md`로 만듭니다. 학습 파일은 TASK마다 `docs/study-note.md`를 보완합니다.

## 메모

원문 모호함은 아래 기본값으로 정했습니다. 바꾸고 싶으면 해당 TASK 계획 때 알려 주세요.

- timestamp: 실제 시각 `YYYY-MM-DD HH:MM:SS`. 정렬 동률은 생성 순서 유지(안정 정렬)
- LOG: 저장소 전체 커밋 대상(예시처럼 다른 브랜치 커밋도 출력). 서로 독립인 커밋은 Kahn 큐(FIFO)에서 준비된 순서(우선순위 큐는 정렬 API 금지에 걸릴 소지, TASK-002). `[branch]`는 커밋 생성 당시 브랜치. 커밋이 없으면 `No commits`
- ANCESTORS 출력: `Ancestors of <hash>:` + `- hash: message` 줄, 없으면 `No ancestors`
- hash: sha1 앞 6자리, 중복이면 카운터를 올려 다시 생성. 비교는 6자리 전체 일치만(접두어 검색 없음)
- 빈 HEAD(첫 커밋 전)에서 BRANCH 허용 → 그 브랜치의 첫 COMMIT은 부모 0개인 루트 (`No path` 시연 가능)
- SEARCH: 메시지를 공백 split + lower한 토큰과 정확 일치(부분 문자열 아님). 여러 단어는 AND. author도 lower로 정규화
- LOG --sort-by: 오름차순, 동률은 생성 순서(안정 병합 정렬), 옵션 이름·값 대소문자 무시. 작성자는 INIT 1명 고정 유지(TASK-005 사용자 결정)
- MERGE: 메시지 자동 `Merge branch '<name>'`, 부모 `[현재 HEAD, 대상 HEAD]`, 현재 브랜치만 이동. 빈 HEAD는 `Nothing to merge`, 자기 자신·같은 HEAD는 `Already up to date`. fast-forward·조상 판단 없음(TASK-006 사용자 결정)
- DIFF: 접두어 `  `/`- `/`+ `로 전체 줄 출력, 차이 없으면 `No differences`, INIT 불필요, 읽기 실패는 `Unknown file: <path>`(TASK-007 사용자 결정)
- 정렬 비교: 병합(O(n log n), 메모리 O(n)) + 힙(O(n log n), 메모리 O(1)) + 삽입(O(n²)). 별도 스크립트 `python3.12 python/benchmark.py`, 시드 고정 무작위 정수, 크기 100·500·1000·2000·4000, 1회 측정(TASK-008 사용자 결정)
- ANCESTORS: 자기 자신 제외, 가까운 순(BFS)
- INIT 전 명령은 `Not initialized`, INIT 두 번째는 `Already initialized`
- 실행: 기본 `python3`는 3.9.6이라 `python3.12 python/main.py`로 실행(미션은 3.10 이상)
