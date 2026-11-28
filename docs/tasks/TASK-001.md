# TASK-001: REPL·파서 + INIT/BRANCH/SWITCH/COMMIT

상태: 테스트 대기 · 기준 SHA: `3e5d946` · 다음: 사용자 기능 테스트 결과 받기

## 목표와 완료 기준

- 목표: `python3.12 main.py`로 REPL을 띄워 미션 8절 예시의 init → commit → branch → switch → commit 흐름이 같은 문구로 출력됨 (REQ-001~006, 역색인 갱신은 TASK-004)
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
