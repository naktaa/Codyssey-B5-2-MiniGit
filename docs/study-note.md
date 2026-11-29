# Mini Git: 커밋 그래프와 브랜치를 메모리에서 직접 구현하기

## 1. 한눈에 보기

- **목적:** Git 커밋이 부모를 가리키는 그래프(DAG)이고, 브랜치는 커밋 하나를 가리키는 이름일 뿐이라는 것을 직접 만들어 확인합니다.
- **기능 (현재 TASK-001까지):** `mini-git>` REPL, 명령 파서, `INIT`·`BRANCH`·`SWITCH`·`COMMIT`, 커밋 노드와 hash 생성.
- **직접 작성 / 가져다 쓴 것:** 저장소 구조·명령 처리·hash 재시도는 직접 작성했습니다. 표준 라이브러리 `shlex`(따옴표 분리), `hashlib`(sha1), `datetime`(timestamp), `dataclasses`만 씁니다.
- **결과:** 시연 스크립트로 미션 8절 흐름을 확인했습니다(사용자 확인, 2026-11-29). 상세는 6절.
- **범위 밖 (이후 TASK):** LOG·ANCESTORS(TASK-002), PATH(TASK-003), 역색인·SEARCH(TASK-004), 정렬(TASK-005), 보너스 MERGE·DIFF·정렬 비교(TASK-006~008). 파일 저장은 하지 않습니다.
- **관련 파일:** [main.py](/main.py), [repository.py](/repository.py), [scripts/demo.py](/scripts/demo.py), [TASK-001](/docs/tasks/TASK-001.md), [시연 시나리오](/docs/demo-scenario.md)

## 2. 구조

**흐름:** `입력 한 줄 → parse_line(토큰) → execute(명령 분기) → Repository 메서드(상태 변경) → 출력 문자열 → print`

```text
 +--------+  line   +------------+  tokens  +---------+  call   +------------+
 |  main  |-------->| parse_line |--------->| execute |-------->| Repository |
 | (REPL) |<--------------------------------|         |<--------| commits    |
 +--------+        output str / MiniGitError +---------+  Commit | branches   |
                                                                 +------------+
```

`main.py`는 입력을 해석하고 출력 문구를 만드는 일만 하고, 상태는 모두 `Repository`가 가집니다. 에러는 어디서 나든 `MiniGitError`로 올라와 REPL이 문구만 출력합니다.

| 구성 요소 | 하는 일 | 코드 |
| --- | --- | --- |
| `main()` | 프롬프트 반복, exit·quit·Ctrl-D 종료, 에러 문구 출력 | [L47-66](/main.py#L47) |
| `parse_line` | 따옴표를 고려해 토큰 분리, 닫히지 않은 따옴표는 `Invalid args` | [L8-14](/main.py#L8) |
| `execute` | 명령 이름(소문자) 분기, 인자 개수 검사, 출력 문구 생성 | [L17-44](/main.py#L17) |
| `Commit` | 커밋 노드: hash·message·author·timestamp·parents·branch | [L17-25](/repository.py#L17) |
| `Repository` | `commits`(hash → Commit), `branches`(이름 → HEAD hash), `current_branch` | [L28-40](/repository.py#L28) |
| `MiniGitError` | 사용자에게 보여 줄 문구를 담는 예외 | [L12-13](/repository.py#L12) |

## 3. 알아야 할 개념

### 왜 커밋 그래프는 DAG인가

커밋은 만들어질 때 이미 존재하는 커밋만 부모로 가리킵니다([L72-74](/repository.py#L72)). 새 커밋이 자기보다 나중에 생길 커밋을 가리킬 방법이 없으므로 화살표를 따라가면 언제나 과거로만 가고, 그래서 순환이 생기지 않습니다. 부모가 0개(루트)이거나 여러 개(merge)일 수 있어 트리가 아니라 DAG입니다.

### 왜 브랜치는 "커밋 hash 하나"로 충분한가

브랜치는 커밋 목록이 아니라 맨 끝 커밋(HEAD)을 가리키는 이름입니다([L38](/repository.py#L38)). 이전 커밋들은 부모를 따라가면 모두 닿기 때문에 따로 저장할 필요가 없습니다. 그래서 `BRANCH`는 현재 HEAD hash를 복사하기만 하고([L60](/repository.py#L60)), `COMMIT`은 현재 브랜치의 값만 새 hash로 바꿉니다([L85](/repository.py#L85)).

### 왜 커밋 저장소를 dict로 두는가

미션은 hash로 커밋을 빠르게 찾으라고 요구합니다. dict는 해시맵이라 hash 조회가 평균 O(1)이고, 파이썬 dict는 넣은 순서를 유지하므로 생성 순서 목록을 따로 두지 않아도 됩니다([L34-36](/repository.py#L34)).

### 왜 hash를 6자리로 자르고 재시도하는가

미션 예시가 `a1b2c3`처럼 6자리를 씁니다. sha1을 6자리(16진수, 약 1677만 가지)로 자르면 서로 다른 입력이 같은 값이 될 수 있습니다. 그래서 입력에 카운터를 섞고, 이미 쓴 hash면 카운터를 올려 다시 만듭니다([L88-96](/repository.py#L88)). 카운터는 매번 증가하므로 같은 메시지·같은 초에 커밋해도 입력이 달라집니다.

### 왜 에러를 예외 하나로 통일하는가

`Not initialized`·`Unknown branch` 같은 에러는 깊은 곳(`Repository`)에서 나지만, 출력은 REPL 한 곳에서 해야 합니다. 모든 에러를 `MiniGitError(문구)`로 던지면 REPL은 `print(e)` 한 줄로 처리하고([L65-66](/main.py#L65)), 에러가 나면 상태를 바꾸기 전에 멈춥니다.

## 4. 구현 흐름

### 4-1. 입력 → 토큰

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | `input("mini-git> ")`. Ctrl-D·Ctrl-C는 줄바꿈 후 종료 | [L50-56](/main.py#L50) |
| 2 | `shlex.split`으로 분리. `commit "Add login"` → `["commit", "Add login"]` | [L11](/main.py#L11) |
| 3 | 닫히지 않은 따옴표는 `ValueError` → `Invalid args` | [L12-14](/main.py#L12) |
| 4 | 빈 줄은 건너뛰고, `exit`·`quit`(대소문자 무시)이면 루프 종료 | [L60-63](/main.py#L60) |

### 4-2. 명령 분기 → 출력 문구

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | `tokens[0].lower()`로 대소문자 무시 | [L19](/main.py#L19) |
| 2 | 네 명령 모두 인자 정확히 1개. `commit Add login`(인자 2개)·`commit ""`는 `Invalid args` | [L22-25](/main.py#L22) |
| 3 | `Repository` 메서드 호출 후 미션 8절 문구로 출력 | [L28-42](/main.py#L28) |
| 4 | 그 밖의 명령은 `Unknown command: <원문>` | [L44](/main.py#L44) |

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
| `init` | 이미 초기화면 `Already initialized` | `author`, `branches = {main: None}`, `current_branch = main` | [L46-53](/repository.py#L46) |
| `branch` | INIT 전이면 `Not initialized`, 같은 이름이면 `Branch already exists` | 새 이름 → 현재 HEAD hash | [L55-60](/repository.py#L55) |
| `switch` | 없는 이름이면 `Unknown branch` | `current_branch` | [L62-67](/repository.py#L62) |
| `commit` | INIT 전이면 `Not initialized` | 새 Commit 추가, 현재 브랜치 HEAD를 새 hash로 | [L69-86](/repository.py#L69) |

경계 사례: 첫 커밋 전에는 HEAD가 `None`이라 부모가 빈 리스트인 루트 커밋이 됩니다. 첫 커밋 전에 만든 브랜치도 `None`을 복사하므로, 그 브랜치의 첫 커밋 역시 루트가 됩니다. 이렇게 하면 서로 연결되지 않은 커밋이 생겨 이후 PATH의 `No path`를 보여 줄 수 있습니다.

### 4-4. 시연 스크립트

[scripts/demo.py](/scripts/demo.py)는 `parse_line`·`execute`를 같은 프로세스에서 호출해, 실행 전 상태를 스냅샷으로 떠 둔 뒤 실행 후 화면에서 바뀐 칸만 초록으로 칠합니다. 사용법과 화면 읽는 법은 [demo-scenario.md](/docs/demo-scenario.md)에 있습니다.

| 항목 | 값 | 의미 |
| --- | --- | --- |
| 실행 | `python3.12 main.py` | 미션은 Python 3.10 이상(`list[str]`, `str \| None` 문법). 기본 `python3`는 3.9.6이라 쓰지 않음 |
| timestamp | `YYYY-MM-DD HH:MM:SS` | 실제 시각 |
| hash | sha1 앞 6자리 + 카운터 재시도 | 세션 내 유일 |

## 5. 재현

<details><summary>실행 → 확인 (펼치기)</summary>

Python 3.10 이상이 필요합니다.

```bash
# [PC] Codyssey-B5-2-MiniGit — 시연 (엔터로 한 단계씩, --auto는 자동)
python3.12 scripts/demo.py
```

```bash
# [PC] Codyssey-B5-2-MiniGit — 직접 입력
python3.12 main.py
mini-git> init "Alice"            # Initialized repository. / Current branch: main / Current user: Alice
mini-git> commit "Initial commit" # [main xxxxxx] Initial commit
mini-git> branch feature          # Created branch: feature
mini-git> switch feature          # Switched to branch: feature
mini-git> commit "Add login"      # [feature yyyyyy] Add login
mini-git> commit Add login        # Invalid args
mini-git> switch nope             # Unknown branch: nope
mini-git> quit
```

</details>

## 6. 검증과 한계

**현재 버전 검증 (2026-11-29)**

| 항목 | 확인한 사람 | 결과 |
| --- | --- | --- |
| 시연 스크립트 미션 8절 흐름 5단계(출력 문구, 상태 칸 변화) | 사용자 | 확인 |
| 출력 문구가 미션 8절 예시와 같은지 | 사용자 | 미션 예시 유지로 결정 |
| `ast.parse` 문법 검사 | Claude | 통과 |
| 함수 직접 호출: 에러 문구 8종, 부모 연결, 브랜치 HEAD, 빈 HEAD 루트, 5000개 커밋 hash 유일 | Claude | 통과 |
| `demo.py --auto` 파이프 모드 | Claude | 5/5 통과 |

- 미검증: 직접 입력한 에러 문구·종료(exit·quit·EXIT·Ctrl-D)는 사용자 확인 여부를 TASK-001에 기록할 것(확인 필요)
- 한계: 저장소는 메모리에만 있어 종료하면 사라집니다.
- 한계: 커밋에는 파일 내용(스냅샷)이 없고 메시지·작성자·시각·부모만 있습니다.
- 한계: hash는 내용 주소가 아니라 카운터를 섞은 값이라, 같은 내용이라도 매번 다른 hash가 나옵니다(실제 Git과 다름).

**더 보기**

- 왜 `shlex`를 쓰나 → 따옴표 안 공백을 한 인자로 묶고, 닫히지 않은 따옴표를 예외로 알려 줌 ([L11-14](/main.py#L11))
- `commit ""`은 왜 에러인가 → 빈 메시지는 인자가 있어도 의미가 없어 `Invalid args`로 처리 ([L24](/main.py#L24))

## 7. 평가 대비 질문

- Q. Git 커밋 그래프가 트리가 아니라 DAG인 이유는? → 근거: [L72-74](/repository.py#L72)
- Q. 브랜치를 커밋 목록이 아니라 hash 하나로 저장해도 되는 이유는? → 근거: [L38](/repository.py#L38), [L60](/repository.py#L60)
- Q. hash로 커밋을 찾는 시간복잡도는? 리스트로 저장했다면? → 근거: [L34-36](/repository.py#L34)
- Q. 6자리 hash가 겹칠 수 있는데 어떻게 유일을 보장하나? → 근거: [L88-96](/repository.py#L88)
- Q. (예측) `init "Alice"` → `branch dev` → `commit "a"`를 하면 `a`의 부모는? 이어서 `switch dev` → `commit "b"`를 하면 `b`의 부모는? → 답: `a`는 루트(부모 없음, dev는 첫 커밋 전 HEAD `None`을 복사했으므로 main에 커밋해도 dev는 그대로), `b`도 루트. 근거: [L60](/repository.py#L60), [L72-74](/repository.py#L72)
- Q. `COMMIT Add login`(따옴표 없음)과 `COMMIT "Add login"`의 결과 차이는? → 근거: [L22-25](/main.py#L22)

## 부록

**기능 정리**

| 명령 | 출력 | 에러 |
| --- | --- | --- |
| `INIT <user>` | `Initialized repository.` / `Current branch: main` / `Current user: <user>` | `Already initialized` |
| `BRANCH <name>` | `Created branch: <name>` | `Not initialized`, `Branch already exists: <name>` |
| `SWITCH <name>` | `Switched to branch: <name>` | `Not initialized`, `Unknown branch: <name>` |
| `COMMIT <message>` | `[<branch> <hash>] <message>` | `Not initialized` |
| 공통 | — | `Invalid args`(인자 개수·따옴표), `Unknown command: <cmd>` |

**헷갈리는 개념 비교**

| 비교 | 이 구현 | 실제 Git | 차이 |
| --- | --- | --- | --- |
| hash | sha1(메시지·작성자·시각·카운터) 앞 6자리 | 커밋 내용 전체의 sha1(40자리) | Git은 내용이 같으면 hash가 같음(내용 주소) |
| 브랜치 | dict의 이름 → hash | `.git/refs/heads/<name>` 파일에 hash | 저장 위치만 다르고 개념은 같음 |
| HEAD | `current_branch` 이름 | `.git/HEAD`에 `ref: refs/heads/<name>` | 같음 |
