# TASK-001: REPL·파서 + INIT/BRANCH/SWITCH/COMMIT

상태: 완료 · 기준 SHA: `3e5d946` · 다음: 없음

## 목표와 완료 기준

- 목표: `python3.12 python/main.py`로 REPL을 띄워 미션 8절 예시의 init → commit → branch → switch → commit 흐름이 같은 문구로 출력됨 (REQ-001~006, 역색인 갱신은 TASK-004)
- 완료 기준(사용자 테스트):
  ```text
  mini-git> init "Alice"            → Initialized repository. / Current branch: main / Current user: Alice
  mini-git> COMMIT "Initial commit" → [main xxxxxx] Initial commit
  mini-git> branch feature          → Created branch: feature
  mini-git> switch feature          → Switched to branch: feature
  mini-git> commit "Add login"      → [feature yyyyyy] Add login
  mini-git> switch nope             → Unknown branch: nope
  mini-git> commit Add login        → Invalid args
  mini-git> commit "unclosed        → Invalid args
  mini-git> foo                     → Unknown command: foo
  mini-git> quit                    → 종료 (exit, EXIT, Ctrl-D도 종료)
  ```
  INIT 전 `commit "x"` → `Not initialized`, INIT 두 번째 → `Already initialized`, 같은 이름 BRANCH 두 번째 → `Branch already exists: feature`
- 안 할 것: LOG/PATH/ANCESTORS/SEARCH/MERGE/DIFF(이번엔 `Unknown command`), 역색인, 파일 저장

## 계획 (승인본)

- 수정 파일: `repository.py`(신규: `MiniGitError`, `Commit`, `Repository`), `main.py`(신규: `parse_line`, `execute`, `main`), `docs/tasks/TASK-001.md`, `docs/tasks/README.md`
- 구현 방향:
  - `Repository`: `commits` dict(hash → Commit), `branches` dict(이름 → HEAD hash, 첫 커밋 전 None), `current_branch`. 첫 커밋 전 COMMIT은 부모 0개인 루트.
  - hash: sha1 앞 6자리, 이미 있으면 카운터를 올려 재생성.
  - 파서: `shlex.split`, 닫히지 않은 따옴표는 `Invalid args`. 명령은 `lower()`로 비교, 네 명령 모두 인자 1개.
  - 에러는 `MiniGitError`로 던지고 REPL 루프에서 문구만 출력.
- 주의: 따옴표 없는 여러 단어는 `Invalid args`(미션 4절 그대로). 출력 사이 빈 줄 없음.
- 리뷰: 원하면

## 진행 기록

- 검증(Claude): `ast.parse` 문법 검사 통과, `parse_line`/`execute`/`Repository` 직접 호출 단위 확인 통과(에러 문구 8종, 부모 연결, 브랜치 HEAD, 빈 HEAD 루트, 5000개 커밋 hash 유일). REPL 입출력(`input`) 실행은 하지 않음 — 사용자 테스트 대기.
- 시연 자동화(Claude): `scripts/demo.py`와 `docs/demo-scenario.md` 추가(5-1 형식). 사용자 테스트는 `python3.12 scripts/demo.py`로 진행. 파이프 모드 49/49 통과, 기대값을 일부러 틀리게 한 경우 ✗ 표시와 exit 1, 터미널 화면 렌더 확인. 엔터로 진행하는 화면 확인은 사용자 몫.
- 시연 색(Claude): 명령별 색·성공/에러 출력 색·상태 칸 색 추가(`NO_COLOR` 지원). 파이프 49/49 통과(색 코드 0개), `NO_COLOR` 시 색 코드 0개, 의사 터미널 렌더 확인. 실제 색감은 사용자 확인.
- 시연 색 수정(Claude): 색을 핑크(명령어)·초록(실행으로 바뀐 상태) 2개로 줄이고, 실행 전 스냅샷과 비교해 바뀐 칸만 표시. 파이프 49/49 통과(색 코드 0개), 의사 터미널에서 init·commit·에러·3000개 커밋 화면 확인. 실제 색감은 사용자 확인.
- 시연 축소(Claude): 49개 → 22개(완료 기준 17개 + 루트·부모 연결·hash 유일 Check 3개 + 준비 init 2개). 파이프 22/22 통과. 미션 확인 범위는 `docs/demo-scenario.md`에 표로 정리.
- 시연 재정리(Claude): 내부 확인(Check) 3개를 빼고 명령 입력과 결과만 남김 → 19개. 부모 연결은 상태 칸 부모 열로 봄. 파이프 19/19 통과.
- 시연 재정리(Claude): 종료·단순 에러 시나리오를 빼고 미션 8절 흐름 5개만 남김. 종료와 에러 문구는 직접 입력해 확인. 파이프 5/5 통과.
- 시연 파일 이름 변경(TASK-002 때, 사용자 요청): `scripts/demo.py` → `scripts/demo1.py`. 내용은 원본 그대로(사용법 두 줄만 파일명 변경). 이제 사용자 테스트는 `python3.12 scripts/demo1.py`. 파이프 5/5 통과.
- 디렉터리 정리(TASK-002 때, 사용자 요청): `main.py`·`repository.py`를 `python/`으로 이동. 실행은 `python3.12 python/main.py`. 시연 15/15 유지.
- 시연 복원(TASK-002 때, 사용자 요청): 커밋 전 19단계 버전(지난 세션 기록에서 복원)에서 종료 4단계만 빼고 15단계로(8절 흐름 5 + 표준 에러·인자 규칙 10). 파이프 15/15 통과.
- 테스트(사용자, 2026-11-29): 시연 `demo1.py`와 직접 입력 확인 → 완료 처리.

## 결과

- 된 것: REPL·파서, INIT/BRANCH/SWITCH/COMMIT, Commit·Repository, sha1 6자리 + 카운터 재시도 hash, 표준 에러 문구. 시연 `scripts/demo1.py` 15단계.
- 남은 것: COMMIT 시 역색인 갱신(TASK-004), 옵션 형식 `--author=`·`--sort-by=`(TASK-004·005).
- 학습 파일: [study-note.md](/docs/study-note.md) 2~4절.
