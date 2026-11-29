# Mini Git 시연 시나리오

[demo.py](/scripts/demo.py)는 미리 정한 명령을 엔터를 칠 때마다 하나씩 실행하고, 실행 전후의 저장소 내부 상태(현재 브랜치, 브랜치별 HEAD, 커밋 그래프)를 한 화면에 보여 줍니다. 명령 1개가 TASK 1개이고, 지금은 시나리오 1개에 TASK 5개입니다. REPL에 실제로 입력하는 명령과 그 결과만 다루고, 종료와 단순한 에러 처리는 넣지 않습니다. 결과는 기대값과 비교해 판정합니다.

명령은 [main.py](/main.py)의 `parse_line`·`execute`로 실행합니다. CLI에 직접 입력했을 때와 파싱·출력이 같고, 같은 프로세스 안이라 Repository 내부를 바로 읽어 화면에 그릴 수 있습니다.

## 실행

```bash
python3.12 scripts/demo.py                               # 엔터로 한 단계씩
python3.12 scripts/demo.py --auto                        # 끝까지 자동
python3.12 scripts/demo.py --auto | tee build/demo.log   # 한 줄 로그로 저장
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
[미션 8절 흐름: init → commit → branch → switch → commit]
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

파이프로 저장한 로그는 TASK마다 한 줄입니다. 실패한 TASK에만 `기대:` 줄이 붙습니다.

```text
✓ TASK-005 [미션 8절 흐름: init → commit → branch → switch → commit] commit "Add login" → [feature 271e1c] Add login
```

hash는 시각에 따라 달라서 `COMMIT` 출력은 `commit_out`으로 `[main xxxxxx] 메시지`(6자리 16진수) 형식만 판정합니다.

## 시나리오 흐름

| # | TASK | 시나리오 | 입력하는 명령 |
| --- | --- | --- | --- |
| 1 | 001-005 | 미션 8절 흐름 | `init "Alice"` → `COMMIT "Initial commit"` → `branch feature` → `switch feature` → `commit "Add login"` |

## 미션 어디까지 확인하나

[MISSION.md](/docs/MISSION.md) 기준으로 이 시연이 보여 주는 범위입니다. 표의 REQ 번호는 [tasks/README.md](/docs/tasks/README.md)의 요구사항 번호입니다.

| 미션 원문 | 보여 주는 것 | TASK |
| --- | --- | --- |
| 2절 CLI 인터페이스(REPL) — REQ-001 | `mini-git>`에서 명령 반복 실행 | 001-005 |
| 4절 CLI 공통 규칙 — REQ-002 | 대소문자 무시(`COMMIT`), 공백 든 인자는 따옴표로(`"Add login"`) | 002, 005 |
| 4절 커밋 그래프 — REQ-003 | 부모 0개(첫 커밋의 부모 `-`)·1개(직전 HEAD hash)를 상태 칸 부모 열로 봄 | 002, 005 |
| 4절 INIT — REQ-004 | main 브랜치·HEAD·author 설정 출력 | 001 |
| 4절 BRANCH / SWITCH — REQ-005 | 생성·전환 | 003-004 |
| 4절 COMMIT — REQ-006 | HEAD를 부모로 새 커밋, hash 포함 출력 | 002, 005 |
| 8절 결과 예시 | init → commit → branch → switch → commit 흐름과 출력 문구 | 001-005 (예시의 LOG 부분 제외) |

시연에 넣지 않은 것:

| 내용 | 이유 |
| --- | --- |
| 종료(`exit`·`quit`·Ctrl-D) | 명령 결과를 보여 주는 시연이 아님 |
| 단순한 에러 문구(`Invalid args`, `Unknown branch` 등) | 시연 대상에서 제외. 직접 입력해 확인 |
| hash 유일, 부모 2개(merge) | hash 유일은 구현 때 단위 확인, merge는 보너스 TASK-006 |
| LOG·ANCESTORS·PATH·SEARCH·정렬·보너스 | 구현 전 (TASK-002~008) |

TASK가 끝날 때마다 SCENARIOS에 그 기능의 시나리오를 더하고 이 표를 갱신합니다.

## 코드 위치

| 내용 | 코드 |
| --- | --- |
| COMMIT 출력 판정·INIT 기대 출력 | [L26-35](/scripts/demo.py#L26) |
| 시나리오 목록(명령·설명·기대값) | [L40-48](/scripts/demo.py#L40) |
| 색 정의·칠하기 | [L54-56](/scripts/demo.py#L54), [L75-77](/scripts/demo.py#L75) |
| 단계 실행(main 루프와 같은 순서) | [L61-70](/scripts/demo.py#L61) |
| 실행 전 스냅샷 | [L94-101](/scripts/demo.py#L94) |
| 상태 칸·바뀐 부분 칠하기 | [L104-146](/scripts/demo.py#L104) |
| 한 화면 그리기 | [L149-171](/scripts/demo.py#L149) |
| 엔터·a·EOF 처리 | [L185-193](/scripts/demo.py#L185) |
| TASK 진행·결과 요약 | [L196-226](/scripts/demo.py#L196) |

시나리오를 더하려면 SCENARIOS에 `(명령, 설명, 기대값)` 한 줄을 추가합니다. 기대값이 문자열이면 출력과 그대로 비교하고, `commit_out(...)` 같은 함수면 그 함수로 판정합니다.
