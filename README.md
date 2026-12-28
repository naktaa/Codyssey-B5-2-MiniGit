# Mini Git

커밋 그래프(DAG), 브랜치, 위상 정렬 로그, 최단 경로, 역색인 검색, 직접 구현한 정렬을 지원하는 CLI 기반 Mini Git입니다.

## 구조

```text
.
├── python/              # 제출 코드 (Python 3.10 이상)
│   ├── main.py          # REPL 진입점
│   ├── repository.py    # 커밋·브랜치·HEAD
│   ├── graph.py         # 위상 정렬·BFS·최단 경로
│   ├── index.py         # 역색인 (keyword·author)
│   ├── sorting.py       # 직접 구현한 정렬: 병합(LOG --sort-by)·힙·삽입
│   ├── benchmark.py     # 보너스: 정렬 3종 실행 시간 비교
│   └── diff.py          # 보너스: 줄 단위 비교
├── cpp-practice/        # 그래프 알고리즘 C++ 학습 구현 (Python으로 포팅)
├── scripts/             # 시연 스크립트: 통합 demo.py, TASK별 demo1.py~demo7.py
└── docs/
```

## 실행

Python 3.10 이상, 외부 의존성 없음. 저장소 루트에서 실행합니다.

```bash
# [PC] 저장소 루트 — REPL 시작 (기본 python3가 3.9라면 python3.12 사용)
python3.12 python/main.py

# [PC] 저장소 루트 — 보너스: 병합·힙·삽입 정렬 실행 시간 비교 (입력 크기 100~4000)
python3.12 python/benchmark.py
```

## 기능과 사용법

명령과 옵션은 대소문자를 구분하지 않습니다. 공백이 들어간 인자는 따옴표로 감쌉니다(예: `commit "Add login"`). 종료는 `exit`, `quit` 또는 Ctrl-D입니다. `DIFF`를 제외한 명령은 `INIT` 이후에 사용할 수 있으며, 그 전에 입력하면 `Not initialized`를 출력합니다.

| 명령 | 기능 | 출력 | 에러 |
| --- | --- | --- | --- |
| `INIT <user>` | 저장소 생성, main 브랜치와 작성자 설정 | `Initialized repository.` / `Current branch: main` / `Current user: <user>` | `Already initialized` |
| `BRANCH <name>` | 현재 HEAD에서 브랜치 생성 | `Created branch: <name>` | `Branch already exists: <name>` |
| `SWITCH <name>` | 브랜치 전환 | `Switched to branch: <name>` | `Unknown branch: <name>` |
| `COMMIT <message>` | 현재 HEAD를 부모로 커밋 생성, 검색 색인 갱신 | `[<branch> <hash>] <message>` | `Invalid args`(빈 메시지) |
| `LOG` | 전체 커밋 출력, 부모 커밋을 항상 먼저 출력(위상 정렬) | 커밋마다 `commit <hash> (<author>, <timestamp>) [<branch>]`와 메시지, 커밋이 없으면 `No commits` | `Invalid args` |
| `LOG --sort-by=date\|author` | 날짜 또는 작성자 기준 오름차순 출력(병합 정렬, 동률은 생성 순서) | `LOG`와 같음 | `Invalid args`(지원하지 않는 기준, 빈 값) |
| `ANCESTORS <hash>` | 모든 조상 커밋을 가까운 순서로 출력(자기 자신 제외) | `Ancestors of <hash>:`와 `- <hash>: <message>` 목록, 조상이 없으면 `No ancestors` | `Unknown commit: <hash>` |
| `PATH <hash1> <hash2>` | 두 커밋 사이의 최단 경로(방향 무시, 동률이면 사전순으로 가장 앞선 경로) | `Path: <hash1> -> ... -> <hash2>`, 경로가 없으면 `No path` | `Unknown commit: <hash>` |
| `SEARCH <keyword>` | 커밋 메시지 단어 검색(역색인, 대소문자 무시, 여러 단어는 모두 포함) | `Found N commit(s):`, 빈 줄, `- <hash>: <message>` 목록, 결과가 없으면 `No commits found` | `Invalid args` |
| `SEARCH --author=<name>` | 작성자 검색(역색인) | `SEARCH <keyword>`와 같음 | `Invalid args`(빈 이름) |
| `MERGE <branch>` (보너스) | 현재 HEAD와 대상 브랜치 HEAD를 부모로 하는 merge commit 생성 | `[<branch> <hash>] Merge branch '<name>'` | `Unknown branch: <name>`, `Nothing to merge`, `Already up to date` |
| `DIFF <file1> <file2>` (보너스) | 두 텍스트 파일을 줄 단위로 비교(LCS) | 공통 줄은 `  `, file1에만 있는 줄은 `- `, file2에만 있는 줄은 `+ `로 시작, 차이가 없으면 `No differences` | `Unknown file: <path>` |

모든 명령에서 인자 개수가 맞지 않거나 따옴표가 닫히지 않으면 `Invalid args`, 없는 명령은 `Unknown command: <cmd>`를 출력합니다.

정렬 성능 비교(보너스)는 REPL 명령이 아닌 별도 스크립트 `python3.12 python/benchmark.py`로 실행합니다. 병합 정렬(O(n log n), 추가 메모리 O(n)), 힙 정렬(O(n log n), 추가 메모리 O(1)), 삽입 정렬(O(n²))로 무작위 정수 100~4000개를 정렬하고 실행 시간(ms)을 표로 출력합니다. 입력 크기가 2배가 되면 삽입 정렬은 약 4배, 병합·힙 정렬은 약 2배 조금 넘게 늘어납니다.

설계와 개념 설명, 검증 기록은 [docs/study-note.md](/docs/study-note.md)에 정리했습니다.
