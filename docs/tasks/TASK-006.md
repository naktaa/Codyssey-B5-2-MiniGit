# TASK-006: (보너스) MERGE — 부모 2개인 merge commit

상태: 완료 · 기준 SHA: `6e10ea9` · 다음: 없음

## 목표와 완료 기준

- 목표: `merge <branch>`가 현재 브랜치 HEAD와 대상 브랜치 HEAD를 부모로 하는 merge commit을 만들고, LOG·ANCESTORS·PATH가 이 그래프에서 맞게 동작합니다(BONUS-1).
- 완료 기준(사용자 테스트):
  1. 미션 8절 흐름 뒤 `merge feature`를 입력하면 `[main xxxxxx] Merge branch 'feature'`가 나오고, `log`에서 이 커밋이 맨 마지막에 나옵니다.
  2. `ancestors <merge hash>`를 입력하면 나머지 3개 커밋이 중복 없이 모두 나옵니다.
  3. `path <feature hash> <payment hash>`의 결과가 길이 2이고, 가운데 커밋은 Initial commit과 merge 중 hash가 작은 쪽입니다.
  4. 에러: INIT 전 `Not initialized`, `merge nope`은 `Unknown branch: nope`, HEAD가 빈 쪽이 있으면 `Nothing to merge`, 자기 자신이거나 같은 HEAD면 `Already up to date`, `merge`·`merge a b`는 `Invalid args`입니다.
  5. `python3.12 scripts/demo6.py`의 모든 단계가 통과합니다.
- 안 할 것: 충돌 처리·파일 내용, fast-forward, 조상 관계 판단, merge 메시지 인자, 3개 이상 부모

## 계획 (승인본)

- 수정 파일: `python/repository.py`, `python/main.py`, `scripts/demo6.py`(새 파일), `docs/demo-scenario.md`, `docs/study-note.md`, `docs/tasks/README.md`
- 구현 방향:
  - `commit()`의 커밋 생성 부분을 `_add_commit(message, parents)`로 빼서 `commit`·`merge`가 함께 씁니다.
  - `merge(name)`: 검사 순서는 Not initialized → Unknown branch → Nothing to merge(어느 HEAD가 None) → Already up to date(자기 자신·같은 HEAD). 부모는 `[현재 HEAD, 대상 HEAD]`, 메시지는 `Merge branch '<name>'`이고 현재 브랜치만 이동합니다.
  - `main.py`: `merge`를 인자 1개 명령 묶음에 넣고, 출력은 COMMIT과 같은 형식입니다.
- 주의: merge 메시지 토큰 `'feature'`에 따옴표가 붙어 `search feature`로는 나오지 않습니다(SEARCH 규칙 그대로).
- 리뷰: 원하면

## 진행 기록

- 판정: 메시지는 자동 생성, 예외는 에러 문구로 막음(조상·fast-forward 판단 없음) (사용자 결정)
- 판정: LOG·ANCESTORS·PATH(`graph.py`)는 바꾸지 않음 → 이미 parents 목록을 다뤄 merge 그래프를 처리함(함수 직접 호출로 확인)
- 판정: demo6 PATH 동률 기대값은 hash가 실행마다 달라 `path_tie_out`으로 `min(c1, c4)`을 계산해 판정
- 확인(Claude): `py_compile` 통과, 함수 직접 호출(부모 순서·브랜치 이동·다이아몬드 LOG/ANCESTORS/PATH·에러 4종) 통과, `demo6.py --auto` 23/23, 기존 demo1~5 15/15·19/19·24/24·26/26·18/18(commit 리팩터 회귀 없음)
- 판정: 시연 점검은 사용자가 직접 화면을 보며 확인하기로 하고 완료 처리 (사용자 결정, 2026-12-21). Claude가 `--auto`로 다시 돌려 demo1~7 모두 통과
- 판정: demo6 화면 34줄 → 28줄(브랜치·커밋 칸 축소), 화면의 출처 문구 제거

## 결과

- 된 것: `Repository.merge`(부모 `[현재 HEAD, 대상 HEAD]`, 현재 브랜치만 이동)와 `commit`·`merge` 공통 `_add_commit`, 시연 `scripts/demo6.py` 23단계. LOG·ANCESTORS·PATH는 바꾸지 않고 merge 그래프 처리.
- 남은 것: 충돌·fast-forward·조상 판단은 범위 밖.
- 학습 파일: [study-note.md](/docs/study-note.md) 3절(merge commit), 4-9절.
