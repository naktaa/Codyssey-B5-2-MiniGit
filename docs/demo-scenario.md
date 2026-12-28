# Mini Git 시연 시나리오

시연 스크립트는 두 종류입니다. 전체를 보여 줄 때는 통합 시연 [demo.py](/scripts/demo.py)를, 기능 하나를 에러 문구와 경계 상황까지 자세히 확인할 때는 TASK별 시연 `demo1.py`~`demo7.py`를 씁니다.

## 통합 시연 (demo.py)

```bash
python3.12 scripts/demo.py                               # 엔터로 한 단계씩
python3.12 scripts/demo.py --auto                        # 끝까지 자동
python3.12 scripts/demo.py --auto | tee build/demo.log   # 한 줄 로그로 저장
```

핵심 기능 21단계를 저장소 하나로 이어서 보여 줍니다. 엔터·`a`·Ctrl+C 조작과 색은 아래 TASK별 시연과 같습니다. 한 단계에 엔터를 두 번 칩니다(실행 → 다음 단계).

```text
c1 ─┬─ c2 (feature) ─┐
    └─ c3 (main) ────┴─ c4 (merge commit)
```

| 구간 | 단계 | 명령 | 확인할 것 |
| --- | --- | --- | --- |
| 1. 저장소와 브랜치 | 1-7 | `init` → `COMMIT` → `branch` → `switch` → `commit` → `switch` → `commit` | HEAD 이동, 새 커밋의 부모, c1에서 그래프가 갈라짐 |
| 2. 로그와 정렬 | 8-10 | `log` → `log --sort-by=date` → `log --sort-by=author` | 부모가 자식보다 먼저 출력(위상 정렬), 직접 구현한 병합 정렬 |
| 3. 경로와 검색 | 11-13 | `path c2 c3` → `search "login"` → `search --author=Alice` | c1을 거치는 최단 경로, 역색인에서 바로 조회 |
| 4. 병합 (보너스) | 14-16 | `merge feature` → `log` → `ancestors c4` | 부모가 2개인 커밋, 두 부모 뒤에 출력, 조상은 한 번씩만 |
| 5. 대표 에러 | 17-19 | `switch nope` → `path c1 zzzzzz` → `commit Add login` | `Unknown branch`, `Unknown commit`, `Invalid args` |
| 6. 파일 비교와 정렬 성능 (보너스) | 20-21 | `diff a.txt b.txt` → `python/benchmark.py` | 줄 단위 추가·삭제·공통, 입력 크기별 정렬 시간 |

- `c1`~`c4`는 n번째로 만든 커밋입니다. 명령에는 실제 hash가 들어가고, 화면의 커밋 목록에도 같은 번호가 붙습니다.
- 작성자가 한 명이고 커밋을 시간순으로 만들어서 8~10단계의 출력 순서는 같습니다. 정렬 기준의 차이는 말로 설명합니다.
- 화면은 모든 단계가 31줄로 같아서 구분선과 상태 칸의 위치가 움직이지 않습니다. 터미널 높이는 31줄 이상이어야 합니다.
- 역색인은 검색 단계(12-13)에서 표와 브랜치 자리에, 비교할 파일 내용은 DIFF 단계(20)에서만 보여 줍니다. DIFF용 파일은 `build/tmp/demo/`에 만듭니다.
- 21단계는 REPL 명령이 아니라 별도 스크립트입니다. 시간은 매번 달라서 정상 종료했는지만 판정합니다.
- 통합 시연에서 뺀 `No path`(루트가 2개인 저장소)는 [demo3.py](/scripts/demo3.py), 나머지 에러 문구와 경계 상황은 해당 TASK의 시연에서 보여 줍니다.

| 내용 | 코드 |
| --- | --- |
| 단계 목록(명령·설명·기대값) | [L74-112](/scripts/demo.py#L74) |
| 단계 실행 | [L138-154](/scripts/demo.py#L138) |
| 정렬 성능 비교 실행 | [L131-135](/scripts/demo.py#L131) |
| 단계별로 보여 줄 상태 고르기 | [L267-278](/scripts/demo.py#L267) |
| 전체 진행 | [L333-371](/scripts/demo.py#L333) |

## TASK별 시연

[demo1.py](/scripts/demo1.py)는 미리 정한 명령을 엔터를 칠 때마다 하나씩 실행하고, 실행 전후의 저장소 내부 상태(현재 브랜치, 브랜치별 HEAD, 커밋 그래프)를 한 화면에 보여 줍니다. 명령 1개가 TASK 1개이고, 지금은 시나리오 2개에 TASK 15개입니다. REPL에 실제로 입력하는 명령과 그 결과만 다루고, TASK 완료 기준의 정상 동작과 에러 문구를 모두 확인합니다(종료는 제외). 결과는 기대값과 비교해 판정합니다.

명령은 [main.py](/python/main.py)의 `parse_line`·`execute`로 실행합니다. CLI에 직접 입력했을 때와 파싱·출력이 같고, 같은 프로세스 안이라 Repository 내부를 바로 읽어 화면에 그릴 수 있습니다.

## 실행

```bash
python3.12 scripts/demo1.py                               # 엔터로 한 단계씩 (TASK-002~007은 demo2.py~demo7.py)
python3.12 scripts/demo1.py --auto                        # 끝까지 자동
python3.12 scripts/demo1.py --auto | tee build/demo.log   # 한 줄 로그로 저장
```

기본 `python3`는 3.9.6이라 `python3.12`로 실행합니다.

| 입력 | 동작 |
| --- | --- |
| Enter | 다음 화면으로 (실행 전 → 실행 후 → 다음 TASK) |
| `a` + Enter | 나머지를 끝까지 자동 실행 (화면마다 0.5초) |
| Ctrl+C | 그 자리에서 중단 (exit code 130) |

- TASK 하나에 엔터를 두 번 칩니다. 첫 엔터는 실행, 두 번째 엔터는 결과를 본 뒤 다음 TASK로 넘어갑니다.
- 모두 통과하면 exit code 0, 하나라도 틀리면 1입니다.
- 입력이 없는 환경(`< /dev/null`)에서는 자동 모드로 넘어갑니다.
- 출력이 터미널이 아니면(파이프·파일) 화면을 지우지 않고, 엔터도 기다리지 않고, TASK마다 한 줄씩 기록합니다.

## 화면 읽는 법

TASK-003 `branch feature`를 실행한 뒤의 화면입니다(색은 빼고 보임).

```text
[기본 흐름: init → commit → branch → switch → commit]
TASK-003  현재 HEAD에서 브랜치 생성
  mini-git> branch feature
  Created branch: feature



────────────────────────────────────────────────────────────────────────
| 초기화 | 현재 브랜치 | author | 커밋 수 |
|--------|-------------|--------|---------|
| 예     | main        | Alice  | 1       |

  브랜치 → HEAD 커밋
  main     107cf9   ← 현재
  feature  107cf9
  ...
  커밋 (생성 순서, 최근 6개)
  hash   부모   브랜치   메시지
  107cf9 -      main     Initial commit
────────────────────────────────────────────────────────────────────────
```

- **첫 줄**: 시나리오 제목입니다. 시나리오의 첫 TASK에는 `빈 저장소에서 시작`이 붙습니다. 시나리오마다 새 Repository로 시작합니다.
- **TASK 줄**: 이 명령으로 확인할 점
- **`mini-git>` 줄과 출력 칸**: 실행한 명령과 프로그램이 돌려준 출력입니다. 칸 높이는 INIT 출력(3줄)에 맞춰 고정되어 있어 아래 상태 칸이 흔들리지 않습니다. 출력 칸이 비어 있으면 실행 전입니다.
- **판정**: 기대값과 같으면 아무것도 표시하지 않고, 다를 때만 핑크 `✗ 기대: ...` 줄이 나옵니다.
- **상태 칸**
  - 위쪽 표: 초기화 여부, 현재 브랜치, author, 커밋 수
  - 브랜치 → HEAD 커밋: 현재 브랜치에 `← 현재`가 붙습니다. 첫 커밋 전 브랜치는 `(커밋 없음)`입니다.
  - 커밋 목록: hash, 부모(없으면 `-`), 생성 당시 브랜치, 메시지. 최근 6개만 보여 주고 더 있으면 생략 줄이 붙습니다.

## 색

색은 두 가지만 씁니다. 터미널에서만 켜지고, 파이프·로그에는 색 코드가 들어가지 않습니다. `NO_COLOR=1`을 주면 터미널에서도 꺼집니다.

| 대상 | 색 |
| --- | --- |
| `mini-git>` 뒤 명령어 줄 | 핑크 |
| 실행 후 상태 칸에서 실행 전과 달라진 부분 | 초록 |
| 기대와 다를 때 `✗ 기대: ...` | 핑크 |
| 그 밖의 출력·제목 | 기본색 |

바뀐 부분 표시는 이렇게 동작합니다.

- 실행 직전에 상태(초기화·현재 브랜치·author·커밋 수, 브랜치별 HEAD, 커밋 hash 목록)를 스냅샷으로 떠 두고, 실행 후 화면에서 그것과 다른 칸만 초록으로 칠합니다.
- 위쪽 표는 바뀐 칸만, 브랜치 목록은 새 브랜치 줄·바뀐 HEAD hash·옮겨 간 `← 현재`를, 커밋 목록은 새로 생긴 커밋 줄과 바뀐 생략 줄을 칠합니다.
- 실행 전 화면에는 초록이 없습니다. 그래서 TASK마다 색이 사라졌다가 엔터를 치면 다시 나타납니다.

| TASK | 명령 | 초록으로 칠해지는 곳 |
| --- | --- | --- |
| 001 | `init "Alice"` | 표의 초기화·현재 브랜치·author, main 줄 전체 |
| 002 | `COMMIT "Initial commit"` | 커밋 수, main의 HEAD hash, 새 커밋 줄(부모 `-`) |
| 003 | `branch feature` | feature 줄 전체 |
| 004 | `switch feature` | 표의 현재 브랜치, 옮겨 간 `← 현재` |
| 005 | `commit "Add login"` | 커밋 수, feature의 HEAD hash, 새 커밋 줄(부모 열에 Initial commit의 hash) |
| 010 | `branch feature` (두 번째) | 없음 (`Branch already exists`) |

파이프로 저장한 로그는 TASK마다 한 줄입니다. 실패한 TASK에만 `기대:` 줄이 붙습니다.

```text
✓ TASK-005 [기본 흐름: init → commit → branch → switch → commit] commit "Add login" → [feature 271e1c] Add login
```

hash는 시각에 따라 달라서 `COMMIT` 출력은 `commit_out`으로 `[main xxxxxx] 메시지`(6자리 16진수) 형식만 판정합니다.

## 시나리오 흐름

| # | TASK | 시나리오 | 입력하는 명령 |
| --- | --- | --- | --- |
| 1 | 001-005 | 기본 흐름 | `init "Alice"` → `COMMIT "Initial commit"` → `branch feature` → `switch feature` → `commit "Add login"` |
| 2 | 006-015 | 에러 문구와 인자·따옴표 규칙 | INIT 전 `commit "x"`(Not initialized) → `init "Alice"` → `init "Bob"`(Already initialized) → `branch feature` → `branch feature`(Branch already exists) → `switch nope`(Unknown branch) → `foo`(Unknown command) → `commit Add login`·`commit "unclosed`(Invalid args) → `commit "Add login page"` |

두 시나리오를 합치면 [TASK-001](/docs/tasks/TASK-001.md)의 완료 기준 중 종료를 뺀 전부를 덮습니다. 시나리오 2의 `init "Alice"`·`branch feature`는 다음 에러를 내기 위한 준비 단계이고, 마지막 `commit "Add login page"`는 공백 든 따옴표 인자 확인입니다.

## 미션 어디까지 확인하나

[MISSION.md](/docs/MISSION.md) 기준으로 이 시연이 보여 주는 범위입니다. 표의 REQ 번호는 [tasks/README.md](/docs/tasks/README.md)의 요구사항 번호입니다.

| 미션 원문 | 보여 주는 것 | TASK |
| --- | --- | --- |
| 2절 CLI 인터페이스(REPL) — REQ-001 | `mini-git>`에서 명령 반복 실행 | 001-005 |
| 4절 CLI 공통 규칙 — REQ-002 | 대소문자 무시(`COMMIT`), 공백 든 인자는 따옴표로, 표준 에러 문구(`Invalid args`, `Unknown branch: <name>` 등) | 002, 005, 006-015 |
| 4절 커밋 그래프 — REQ-003 | 부모 0개(첫 커밋의 부모 `-`)·1개(직전 HEAD hash)를 상태 칸 부모 열로 봄 | 002, 005 |
| 4절 INIT — REQ-004 | main 브랜치·HEAD·author 설정 출력, 두 번째 INIT 에러 | 001, 007-008 |
| 4절 BRANCH / SWITCH — REQ-005 | 생성·전환, 중복과 없는 브랜치 에러 | 003-004, 009-011 |
| 4절 COMMIT — REQ-006 | HEAD를 부모로 새 커밋, hash 포함 출력 | 002, 005, 015 |
| 8절 결과 예시 | init → commit → branch → switch → commit 흐름과 출력 문구 | 001-005 (예시의 LOG 부분 제외) |

시연에 넣지 않은 것:

| 내용 | 이유 |
| --- | --- |
| 종료(`exit`·`quit`·Ctrl-D) | 명령 결과를 보여 주는 시연이 아님. 직접 입력해 확인 |
| hash 유일, 부모 2개(merge) | hash 유일은 구현 때 단위 확인, merge는 보너스 TASK-006 시연 [demo6.py](/scripts/demo6.py) |
| LOG·ANCESTORS | TASK-002 시연 [demo2.py](/scripts/demo2.py)에서 확인 (아래 절) |
| PATH | TASK-003 시연 [demo3.py](/scripts/demo3.py)에서 확인 (아래 절) |
| SEARCH | TASK-004 시연 [demo4.py](/scripts/demo4.py)에서 확인 (아래 절) |
| `LOG --sort-by` | TASK-005 시연 [demo5.py](/scripts/demo5.py)에서 확인 (아래 절) |
| MERGE (보너스) | TASK-006 시연 [demo6.py](/scripts/demo6.py)에서 확인 (아래 절) |
| DIFF (보너스) | TASK-007 시연 [demo7.py](/scripts/demo7.py)에서 확인 (아래 절) |
| 보너스 정렬 비교 | REPL 명령이 아니라 `python3.12 python/benchmark.py`로 확인 (TASK-008, 시연 스크립트 없음) |

TASK가 끝날 때마다 `scripts/demoN.py`(N = TASK 번호)를 같은 형식으로 새로 만들고 이 문서에 그 TASK 절을 더합니다. 시연에는 그 TASK 완료 기준의 정상 동작과 에러 문구를 빠짐없이 넣고(종료 제외), 입력하는 명령은 모두 단계로 보여 줍니다.

## 코드 위치

| 내용 | 코드 |
| --- | --- |
| COMMIT 출력 판정·INIT 기대 출력 | [L26-37](/scripts/demo1.py#L26) |
| 시나리오 목록(명령·설명·기대값) | [L40-64](/scripts/demo1.py#L40) |
| 색 정의·칠하기 | [L66-73](/scripts/demo1.py#L66), [L94-96](/scripts/demo1.py#L94) |
| 단계 실행(main 루프와 같은 순서) | [L78-89](/scripts/demo1.py#L78) |
| 실행 전 스냅샷 | [L113-120](/scripts/demo1.py#L113) |
| 상태 칸·바뀐 부분 칠하기 | [L123-170](/scripts/demo1.py#L123) |
| 한 화면 그리기 | [L173-198](/scripts/demo1.py#L173) |
| 엔터·a·EOF 처리 | [L214-223](/scripts/demo1.py#L214) |
| TASK 진행·결과 요약 | [L226-261](/scripts/demo1.py#L226) |

시나리오를 더하려면 SCENARIOS에 `(명령, 설명, 기대값)` 한 줄을 추가합니다. 기대값이 문자열이면 출력과 그대로 비교하고, `commit_out(...)` 같은 함수면 그 함수로 판정합니다.

## TASK-002 시연 (demo2.py)

```bash
python3.12 scripts/demo2.py            # 엔터로 한 단계씩
python3.12 scripts/demo2.py --auto     # 끝까지 자동
```

[demo2.py](/scripts/demo2.py)는 demo1.py와 화면·색·조작·로그 형식이 같습니다. 시나리오 2개에 단계 19개를 모두 화면으로 보여 주며, 그래프를 만드는 명령도 하나씩 입력하는 그대로 보입니다. [TASK-002](/docs/tasks/TASK-002.md) 완료 기준 1~4를 모두 덮습니다. demo1.py와 다른 점은 hash 자리표시 하나입니다.

- **hash 자리표시:** 시나리오의 `{c1}`, `{c2}`...는 n번째로 만든 커밋의 hash입니다. hash가 실행 시각마다 달라서 실행 직전에 실제 hash로 바꿉니다. 화면과 로그에는 바뀐 값이 보여 상태 칸의 커밋 목록과 바로 맞춰 볼 수 있습니다. LOG 판정(`log_out`)은 hash를 n번째 커밋과 정확히 비교하고 순서도 그대로 보며, 시각은 형식만 봅니다.
- **화면 높이:** 출력 칸은 demo1.py와 같은 4줄이라 화면이 29줄입니다. `log` 실행 후 화면만 LOG 출력 8줄 때문에 33줄로 늘어납니다.

시나리오 1은 미션 8절 흐름에 main 커밋 하나(c4)를 더해, 조상이 여러 개인 커밋과 조상이 아닌 다른 브랜치 커밋을 함께 만듭니다.

```text
c1 ─┬─ c2 (feature)
    └─ c3 ── c4 (main)
```

| TASK | 명령 | 확인할 것 |
| --- | --- | --- |
| 001 | `init "Alice"` | 저장소 초기화 |
| 002 | `commit "Initial commit"` | 루트 커밋 c1 |
| 003-004 | `branch feature` → `switch feature` | c1에서 분기 |
| 005 | `commit "Add login feature"` | feature 커밋 c2(부모 c1) |
| 006-007 | `switch main` → `commit "Add payment feature"` | main 커밋 c3(부모 c1), 그래프가 갈라짐 |
| 008 | `commit "Fix payment bug"` | main 커밋 c4(부모 c3) |
| 009 | `log` | c1 → c2 → c3 → c4. 모든 커밋이 부모보다 뒤, hash·author·timestamp·message 표시 |
| 010 | `ancestors {c4}` | c3, c1이 가까운 순으로 빠짐없이 나오고 c2는 빠짐 |
| 011 | `ancestors {c2}` | feature 쪽에서도 분기점 c1까지 이어짐 |

시나리오 2(에러 문구와 빈 결과)는 빈 저장소에서 시작합니다.

| TASK | 명령 | 확인할 것 |
| --- | --- | --- |
| 012 | `log` | INIT 전 → `Not initialized` |
| 013-014 | `init "Alice"` → `log` | 커밋이 없으면 `No commits` |
| 015-016 | `commit "Initial commit"` → `ancestors {c1}` | 루트는 `No ancestors` |
| 017 | `ancestors zzzzzz` | `Unknown commit: zzzzzz` |
| 018-019 | `ancestors`, `log x` | 인자 개수가 틀리면 `Invalid args` (`--sort-by`는 TASK-005) |

| 미션 원문 | 보여 주는 것 | TASK |
| --- | --- | --- |
| 4절 LOG — REQ-007 | 부모가 항상 자식보다 먼저 출력(위상 정렬), hash/author/timestamp/message 식별, 커밋이 없을 때 | 009, 014 |
| 4절 ANCESTORS — REQ-008 | 도달 가능한 모든 조상을 빠짐없이 출력, 조상이 없을 때 | 010-011, 016 |
| 4절 CLI 공통 규칙 — REQ-002 | 표준 에러 문구(`Unknown commit: <hash>`, `Invalid args`, `Not initialized`) | 012, 017-019 |
| 8절 결과 예시 | 예시의 `log` 출력 형식(`commit hash (author, timestamp) [branch]` + 메시지) | 009 |

넣지 않은 것: merge 커밋(부모 2개)은 보너스 TASK-006 시연 [demo6.py](/scripts/demo6.py)에서 봅니다.

| 내용 | 코드 |
| --- | --- |
| LOG 판정 `log_out` | [L43-57](/scripts/demo2.py#L43) |
| 시나리오 목록(INVALID 포함) | [L60-95](/scripts/demo2.py#L60) |
| hash 자리표시 → 실제 hash, 단계 실행 | [L109-128](/scripts/demo2.py#L109), [L277-278](/scripts/demo2.py#L277) |

## TASK-003 시연 (demo3.py)

```bash
python3.12 scripts/demo3.py            # 엔터로 한 단계씩
python3.12 scripts/demo3.py --auto     # 끝까지 자동
```

[demo3.py](/scripts/demo3.py)는 demo2.py와 화면·색·조작·로그 형식, `{c1}` hash 자리표시가 같습니다. 바뀐 것은 시나리오뿐입니다. 시나리오 3개에 단계 24개이고, [TASK-003](/docs/tasks/TASK-003.md) 완료 기준 2~5를 모두 덮습니다. PATH 출력은 한 줄이라 화면 높이는 29줄로 고정입니다.

시나리오 1은 demo2와 같은 그래프에서 분기를 건너는 경로를 봅니다.

```text
c1 ─┬─ c2 (feature)
    └─ c3 ── c4 (main)
```

| TASK | 명령 | 확인할 것 |
| --- | --- | --- |
| 001-008 | `init` → `commit` → `branch feature` → `switch feature` → `commit` → `switch main` → `commit` ×2 | demo2와 같은 그래프(c1~c4) |
| 009 | `path {c2} {c4}` | 무방향: 부모 c1로 올라갔다 c3, c4로 내려감 → `Path: c2 -> c1 -> c3 -> c4` |
| 010 | `path {c4} {c2}` | 반대 방향도 같은 길을 거꾸로 |
| 011 | `path {c1} {c3}` | 직접 연결은 한 칸 |
| 012 | `PATH {c1} {c1}` | 같은 커밋 → `Path: c1`, 명령어 대소문자 무시 |

시나리오 2(No path)는 첫 커밋 전에 만든 브랜치로 서로 연결되지 않은 루트 2개를 만듭니다.

| TASK | 명령 | 확인할 것 |
| --- | --- | --- |
| 013-014 | `init "Alice"` → `branch other` | HEAD가 비어 있는 브랜치 |
| 015 | `commit "Main root"` | main 루트 c1 |
| 016-017 | `switch other` → `commit "Other root"` | 부모 없는 두 번째 루트 c2 |
| 018 | `path {c1} {c2}` | `No path` |

시나리오 3(에러 문구)은 빈 저장소에서 시작합니다.

| TASK | 명령 | 확인할 것 |
| --- | --- | --- |
| 019 | `path a1b2c3 d4e5f6` | INIT 전 → `Not initialized` |
| 020-021 | `init "Alice"` → `commit "Initial commit"` | 루트 c1 |
| 022-023 | `path {c1}`, `path {c1} {c1} {c1}` | 인자가 2개가 아니면 `Invalid args` |
| 024 | `path {c1} zzzzzz` | `Unknown commit: zzzzzz` |

| 미션 원문 | 보여 주는 것 | TASK |
| --- | --- | --- |
| 4절 PATH — REQ-009 | 무방향 최단 경로, 경로가 없으면 `No path` | 009-012, 018 |
| 4절 CLI 공통 규칙 — REQ-002 | 대소문자 무시, 표준 에러 문구(`Not initialized`, `Invalid args`, `Unknown commit: <hash>`) | 012, 019-024 |
| 8절 결과 예시 | `Path: a1b2c3 -> g7h8i9` 형식 | 009-012 |

넣지 않은 것: 최단 경로가 여러 개인 동률(사전순 최소)은 merge 커밋이 있어야 생깁니다. 지금 명령으로 만드는 그래프는 트리라 최단 경로가 하나뿐이어서, 동률은 C++ 확인 케이스(`cpp-practice/graph_test.cpp`의 다이아몬드·짧은 길이 우선)와 Python 단위 확인으로 봤습니다. 동률 시연은 TASK-006 [demo6.py](/scripts/demo6.py)의 `path {c2} {c3}`에서 합니다.

| 내용 | 코드 |
| --- | --- |
| 시나리오 목록(INVALID 포함) | [L43-82](/scripts/demo3.py#L43) |
| hash 자리표시 → 실제 hash, 단계 실행 | [L96-115](/scripts/demo3.py#L96), [L265-272](/scripts/demo3.py#L265) |

## TASK-004 시연 (demo4.py)

```bash
python3.12 scripts/demo4.py            # 엔터로 한 단계씩
python3.12 scripts/demo4.py --auto     # 끝까지 자동
```

[demo4.py](/scripts/demo4.py)는 demo3.py와 색·조작·로그 형식, `{c1}` hash 자리표시가 같습니다. 바뀐 것은 세 가지입니다.

- 상태 칸 아래에 **역색인 keyword·author**(키 → hash 목록)를 보여 줍니다. COMMIT으로 목록이 바뀐 키만 초록으로 칠합니다. keyword는 앞의 6개 키를 두 열(3줄)로 보이고, 더 있으면 `… 키 N개 생략`이 붙습니다.
- SEARCH 출력은 최대 5줄(`Found` 줄, 빈 줄, 커밋 3개)이라 출력 칸을 6줄로 늘렸습니다. 대신 브랜치 칸은 2줄, 커밋 목록은 최근 3개만 잡아 화면 높이는 30줄로 고정입니다(터미널 창보다 길면 위쪽 명령·결과가 밀려 올라가 보이지 않기 때문).
- 결과가 없을 때의 기대값은 `NONE`(`No commits found`)으로 씁니다.

시나리오 3개에 단계 26개이고, [TASK-004](/docs/tasks/TASK-004.md) 완료 기준 1~6을 모두 덮습니다.

시나리오 1은 미션 8절 흐름으로 커밋 3개를 만든 뒤 검색합니다.

| TASK | 명령 | 확인할 것 |
| --- | --- | --- |
| 001-007 | `init "Alice"` → `commit "Initial commit"` → `branch feature` → `switch feature` → `commit "Add login feature"` → `switch main` → `commit "Add payment feature"` | COMMIT마다 색인 키가 늘어남(c3에서 add·feature 목록에 이어 붙음) |
| 008 | `search "login"` | 미션 8절 예시와 같은 `Found 1 commit:` 형식 |
| 009 | `SEARCH LOGIN` | 명령어·키워드 대소문자 무시 |
| 010 | `search "add feature"` | 여러 단어는 AND → c2, c3 (생성 순서) |
| 011 | `search "login payment"` | 둘 다 가진 커밋 없음 → `No commits found` |
| 012 | `search log` | 토큰 정확 일치만(부분 문자열 아님) |
| 013-014 | `search --author=Alice`, `search --author=alice` | author 색인, 이름도 대소문자 무시 → 3개 |
| 015 | `search --author=Bob` | 없는 작성자 |

시나리오 2는 같은 단어가 두 번 나오는 메시지와 공백 있는 작성자 이름을 봅니다.

| TASK | 명령 | 확인할 것 |
| --- | --- | --- |
| 016-017 | `init "Alice Kim"` → `commit "fix bug, fix test"` | 색인의 fix 목록에 c1이 한 번만 들어감 |
| 018 | `search fix` | 결과가 중복되지 않음 |
| 019 | `search --author="Alice Kim"` | 따옴표로 감싼 공백 포함 이름 |

시나리오 3(에러 문구)은 빈 저장소에서 시작합니다.

| TASK | 명령 | 확인할 것 |
| --- | --- | --- |
| 020 | `search login` | INIT 전 → `Not initialized` |
| 021 | `init "Alice"` | 초기화 |
| 022-025 | `search`, `search login feature`, `search --author=`, `search ""` | 인자 개수, 빈 이름·키워드 → `Invalid args` |
| 026 | `search login` | 커밋이 없으면 `No commits found` |

| 미션 원문 | 보여 주는 것 | TASK |
| --- | --- | --- |
| 4절 역색인 — REQ-010 | keyword·author 두 색인, 공백 split + lower 토큰, 순회 없이 조회 | 001-019 (상태 칸 색인) |
| 4절 COMMIT — REQ-006 | 생성할 때 역색인 갱신 | 002, 005, 007, 017 |
| 4절 SEARCH `<keyword>` / `--author=<name>` — REQ-010 | 키워드·작성자 검색 | 008-019 |
| 4절 CLI 공통 규칙 — REQ-002 | `--author=` 옵션 형식, 따옴표 인자, 표준 에러 문구 | 009, 013, 019-025 |
| 8절 결과 예시 | `search "login"` → `Found 1 commit:` / 빈 줄 / `- hash: message` | 008 |

| 내용 | 코드 |
| --- | --- |
| 시나리오 목록(INVALID·NONE 포함) | [L47-87](/scripts/demo4.py#L47) |
| 실행 전 스냅샷(색인 복사) | [L147-157](/scripts/demo4.py#L147) |
| 역색인 칸 | [L211-236](/scripts/demo4.py#L211) |

## TASK-005 시연 (demo5.py)

```bash
python3.12 scripts/demo5.py            # 엔터로 한 단계씩
python3.12 scripts/demo5.py --auto     # 끝까지 자동
```

[demo5.py](/scripts/demo5.py)는 demo3.py와 화면·색·조작·로그 형식, `{c1}` hash 자리표시가 같고, LOG 판정 `log_out`은 demo2.py와 같습니다. 바뀐 것은 두 가지입니다.

- LOG 출력이 최대 6줄(커밋 3개 × 2줄)이라 출력 칸을 7줄로 늘렸습니다. 브랜치 칸은 2줄, 커밋 목록은 최근 3개만 잡아 화면 높이는 24줄로 고정입니다.
- demo4의 역색인 칸은 뺐습니다(정렬은 색인을 바꾸지 않음).

시나리오 2개에 단계 18개이고, [TASK-005](/docs/tasks/TASK-005.md) 완료 기준 1~5를 모두 덮습니다.

**미리 알아 둘 점:** timestamp가 실제 시각이고 작성자가 INIT 때 1명이라, `--sort-by=date`와 `--sort-by=author`는 모두 생성 순서(c1 → c2 → c3)로 나옵니다. 시연이 보여 주는 것은 "정렬 경로를 타도 순서가 깨지지 않고, 동률이 생성 순서로 남는다(안정 정렬)"는 점입니다. 섞인 입력을 실제로 재배열하는 것은 `merge_sort`를 직접 호출해 확인했습니다([study-note 6절](/docs/study-note.md)).

시나리오 1은 미션 8절 흐름으로 커밋 3개를 만든 뒤 LOG 세 가지를 비교합니다.

| TASK | 명령 | 확인할 것 |
| --- | --- | --- |
| 001-007 | `init "Alice"` → `commit "Initial commit"` → `branch feature` → `switch feature` → `commit "Add login feature"` → `switch main` → `commit "Add payment feature"` | c1, c2(feature), c3(main) |
| 008 | `log` | 옵션이 없으면 그대로 위상 정렬 |
| 009 | `log --sort-by=date` | key=timestamp 오름차순 |
| 010 | `log --sort-by=author` | key=author, 동률은 생성 순서(미션 8절 예시) |
| 011 | `LOG --SORT-BY=Date` | 명령어·옵션·값 대소문자 무시 |

시나리오 2(에러 문구와 빈 결과)는 빈 저장소에서 시작합니다.

| TASK | 명령 | 확인할 것 |
| --- | --- | --- |
| 012 | `log --sort-by=date` | INIT 전 → `Not initialized` |
| 013-014 | `init "Alice"` → `log --sort-by=author` | 커밋이 없으면 `No commits` |
| 015-018 | `log --sort-by=`, `log --sort-by=name`, `log --sort-by=date x`, `log date` | 빈 값·다른 기준·인자 2개·형식 틀림 → `Invalid args` |

| 미션 원문 | 보여 주는 것 | TASK |
| --- | --- | --- |
| 4절 `LOG --sort-by=date\|author` — REQ-011 | date·author 기준 정렬, 동률은 생성 순서 | 009-011 |
| 7절 정렬 직접 구현 — REQ-011 | `sorted()`·`list.sort()` 없이 `merge_sort`, 기준을 key 함수로 바꿈 | 009-011 |
| 4절 LOG — REQ-007 | 옵션이 없으면 위상 정렬 유지 | 008 |
| 4절 CLI 공통 규칙 — REQ-002 | `--sort-by=` 옵션 형식, 대소문자 무시, 표준 에러 문구 | 011-018 |
| 8절 결과 예시 | `log --sort-by=author` → 커밋 3개가 c1, c2, c3 순서 | 010 |

| 내용 | 코드 |
| --- | --- |
| LOG 판정 `log_out` | [L45-59](/scripts/demo5.py#L45) |
| 시나리오 목록(INVALID 포함) | [L62-93](/scripts/demo5.py#L62) |

## TASK-006 시연 (demo6.py)

```bash
python3.12 scripts/demo6.py            # 엔터로 한 단계씩
python3.12 scripts/demo6.py --auto     # 끝까지 자동
```

[demo6.py](/scripts/demo6.py)는 demo5.py와 화면·색·조작·로그 형식, `{c1}` hash 자리표시, LOG 판정 `log_out`이 같습니다. 바뀐 것은 세 가지입니다.

- LOG 출력이 최대 8줄(커밋 4개 × 2줄)이라 출력 칸을 9줄로 늘렸습니다. 브랜치 칸은 3줄, 커밋 목록은 최근 4개만 잡아 화면 높이는 28줄로 고정입니다.
- 상태 칸의 부모 열을 13칸으로 넓혀 merge commit의 부모 2개(`hash,hash`)가 한 칸에 보입니다.
- PATH 동률 판정 `path_tie_out`: 최단 경로가 둘일 때 어느 쪽이 사전순 최소인지는 실행마다 달라지는 hash에 달려 있어서, 실제 hash로 가운데 커밋(`min(c1, c4)`)을 계산해 비교합니다.

시나리오 2개에 단계 23개이고, [TASK-006](/docs/tasks/TASK-006.md) 완료 기준 1~4를 모두 덮습니다.

시나리오 1은 미션 8절 흐름 뒤 feature를 main에 병합합니다.

```text
c1 ─┬─ c2 (feature) ─┐
    └─ c3 ───────────┴─ c4 (main, merge)   c4.parents = [c3, c2]
```

| TASK | 명령 | 확인할 것 |
| --- | --- | --- |
| 001-007 | `init "Alice"` → `commit "Initial commit"` → `branch feature` → `switch feature` → `commit "Add login feature"` → `switch main` → `commit "Add payment feature"` | c1, c2(feature), c3(main) |
| 008 | `merge feature` | `[main xxxxxx] Merge branch 'feature'`, 상태 칸에서 c4 부모 열 `c3,c2`, main만 c4로 이동(feature는 c2 그대로) |
| 009 | `log` | c4는 진입 차수 2라 두 부모 뒤 맨 마지막 |
| 010 | `ancestors {c4}` | c3, c2, c1. 두 길로 닿는 c1이 한 번만 |
| 011 | `path {c2} {c3}` | 길이 2 경로 두 개 중 가운데 hash가 작은 쪽(최단 경로 동률 → 사전순 최소) |
| 012 | `search merge` | merge commit도 역색인에 들어감 |

시나리오 2(merge를 만들 수 없을 때)는 빈 저장소에서 시작합니다.

| TASK | 명령 | 확인할 것 |
| --- | --- | --- |
| 013 | `merge feature` | INIT 전 → `Not initialized` |
| 014-015 | `init "Alice"` → `merge nope` | `Unknown branch: nope` |
| 016-017 | `branch empty` → `merge empty` | 첫 커밋 전이라 양쪽 HEAD가 비어 있음 → `Nothing to merge` |
| 018-019 | `commit "Initial commit"` → `merge main` | 자기 자신 → `Already up to date` |
| 020-021 | `branch dev` → `merge dev` | 두 HEAD가 같음 → `Already up to date` |
| 022-023 | `merge`, `merge feature dev` | 인자 개수 → `Invalid args` |

| 미션 원문 | 보여 주는 것 | TASK |
| --- | --- | --- |
| 5절 Merge — BONUS-1 | 현재 HEAD와 대상 HEAD를 부모로 하는 merge commit | 008 |
| 4절 커밋 그래프 — REQ-003 | 부모 2개, DAG 유지 | 008 |
| 4절 LOG·ANCESTORS — REQ-007·008 | merge 그래프에서 부모 먼저, 조상 중복 없음 | 009-010 |
| 4절 PATH — REQ-009 | 최단 경로가 여러 개면 사전순 최소 | 011 |
| 4절 COMMIT 역색인 갱신 — REQ-006 | merge commit도 색인됨 | 012 |
| 4절 CLI 공통 규칙 — REQ-002 | 표준 에러 문구 | 013-023 |

| 내용 | 코드 |
| --- | --- |
| PATH 동률 판정 `path_tie_out` | [L63-72](/scripts/demo6.py#L63) |
| 시나리오 목록(INVALID 포함) | [L75-113](/scripts/demo6.py#L75) |

## TASK-007 시연 (demo7.py)

```bash
python3.12 scripts/demo7.py            # 엔터로 한 단계씩
python3.12 scripts/demo7.py --auto     # 끝까지 자동
```

[demo7.py](/scripts/demo7.py)는 demo6.py와 색·조작·로그 형식이 같습니다. 바뀐 것은 네 가지입니다.

- 시작할 때 비교할 파일을 `build/tmp/demo7/`에 만듭니다(매번 같은 내용으로 덮어씀). 이 폴더 밖의 파일은 건드리지 않습니다.
- 명령의 상대 경로가 실행 위치와 상관없이 같도록 저장소 루트로 이동한 뒤 실행합니다.
- 상태 칸은 저장소 표와 비교 파일 내용(줄은 ` / `로 구분)만 보여 줍니다. DIFF는 브랜치·커밋을 바꾸지 않아 브랜치·커밋 목록은 뺐습니다.
- DIFF 출력이 최대 7줄이라 출력 칸을 8줄로 잡았습니다. 화면 높이는 25줄로 고정입니다.

시나리오 3개에 단계 17개이고, [TASK-007](/docs/tasks/TASK-007.md) 완료 기준 1~4를 모두 덮습니다.

| 파일 | 내용 |
| --- | --- |
| `a.txt` | Mini Git / init main / commit login / commit payment / end |
| `b.txt` | Mini Git / init main / commit login page / commit payment / merge feature / end |
| `same.txt` | `a.txt`와 같음 |
| `empty.txt` | 빈 파일 |
| `my notes.txt` | Mini Git / end (공백 든 이름) |
| `latin1.txt` | `café`를 latin-1로 저장(UTF-8 아님) |
| `folder/` | 디렉터리 |

시나리오 1(INIT 없이 비교)은 빈 저장소에서 시작합니다.

| TASK | 명령 | 확인할 것 |
| --- | --- | --- |
| 001 | `diff a.txt b.txt` | 바뀐 줄은 `- commit login` 다음 `+ commit login page`, 끼어든 줄은 `+ merge feature`, 나머지 4줄은 공통 |
| 002 | `diff b.txt a.txt` | 순서를 바꾸면 `+`·`-`가 뒤바뀜 |
| 003 | `diff a.txt same.txt` | `No differences` |
| 004-005 | `diff empty.txt a.txt`, `diff a.txt empty.txt` | 모든 줄이 `+` / 모든 줄이 `-` |
| 006 | `diff empty.txt empty.txt` | `No differences` |
| 007 | `DIFF "my notes.txt" a.txt` | 명령어 대소문자 무시, 따옴표 경로, 사이에 끼어든 3줄이 `+` |

시나리오 2(에러 문구)는 빈 저장소에서 시작합니다.

| TASK | 명령 | 확인할 것 |
| --- | --- | --- |
| 008-010 | `diff`, `diff a.txt`, `diff a.txt b.txt same.txt` | 인자가 2개가 아니면 `Invalid args` |
| 011-012 | `diff nope.txt a.txt`, `diff a.txt nope.txt` | 어느 쪽이든 없는 파일 → `Unknown file: <path>` |
| 013 | `diff folder a.txt` | 디렉터리 → `Unknown file: <path>` |
| 014 | `diff latin1.txt a.txt` | UTF-8 아님 → `Unknown file: <path>` |

시나리오 3(저장소와 독립)은 INIT·COMMIT 뒤에도 같은 결과가 나오고, 상태 칸의 커밋 수·브랜치가 그대로인 것을 봅니다.

| TASK | 명령 | 확인할 것 |
| --- | --- | --- |
| 015-016 | `init "Alice"` → `commit "Initial commit"` | 커밋 1개 (COMMIT 출력은 판정하지 않음) |
| 017 | `diff a.txt b.txt` | TASK-001과 같은 출력, 커밋 수 1 그대로 |

명령의 경로는 실제로는 `build/tmp/demo7/a.txt`처럼 전체 경로로 입력하며, 표에서는 파일 이름만 적었습니다.

| 미션 원문 | 보여 주는 것 | TASK |
| --- | --- | --- |
| 5절 Diff — BONUS-2 | 두 텍스트 파일을 줄 단위로 비교, 추가(`+`)·삭제(`-`)·공통 구분 | 001-007, 017 |
| 4절 CLI 공통 규칙 — REQ-002 | 대소문자 무시, 공백 든 인자는 따옴표로, `Invalid args`와 `Unknown <대상>: <값>` 형식 에러 | 007-014 |

| 내용 | 코드 |
| --- | --- |
| 시연 파일 정의·생성 | [L28-53](/scripts/demo7.py#L28) |
| 시나리오 목록(A_TO_B·B_TO_A 기대 출력 포함) | [L60-116](/scripts/demo7.py#L60) |
| 상태 칸(저장소 표·파일 내용) | [L165-185](/scripts/demo7.py#L165) |
