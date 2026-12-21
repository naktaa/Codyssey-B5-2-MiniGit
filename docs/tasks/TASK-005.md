# TASK-005: 안정 병합 정렬 + LOG --sort-by

상태: 완료 · 기준 SHA: `32f7890` · 다음: 없음

## 목표와 완료 기준

- 목표: `log --sort-by=date|author`가 직접 구현한 안정 병합 정렬(`sorted()`·`list.sort()` 없이)로 커밋을 정렬해 출력합니다(REQ-011, REQ-002 옵션 형식).
- 완료 기준(사용자 테스트):
  1. 미션 8절 흐름 뒤 `log --sort-by=author`, `log --sort-by=date`를 입력하면 커밋 3개가 생성 순서로 출력됩니다.
  2. `LOG --SORT-BY=Date`도 같은 결과입니다.
  3. `log --sort-by=`, `log --sort-by=name`, `log --sort-by=date x`, `log date`는 모두 `Invalid args`입니다.
  4. INIT 전 `log --sort-by=date`는 `Not initialized`, 커밋이 없으면 `No commits`입니다.
  5. 기존 `log`는 그대로 위상 정렬 순서로 나옵니다. `python3.12 scripts/demo5.py`의 모든 단계가 통과합니다.
- 안 할 것: 작성자 변경 명령(1명 고정, 사용자 결정), 내림차순 옵션, 두 번째 정렬 알고리즘·실행 시간 비교(TASK-008)

## 계획 (승인본)

- 수정 파일: `python/sorting.py`(새 파일), `python/main.py`, `scripts/demo5.py`(새 파일), `docs/demo-scenario.md`, `docs/study-note.md`, `README.md`, `docs/tasks/README.md`
- 구현 방향:
  - `merge_sort(items, key)`: 새 리스트를 돌려줍니다. 재귀로 반씩 나누고, 합칠 때 `key(left) <= key(right)`이면 왼쪽을 먼저 넣습니다(안정 정렬). 평균·최악 O(n log n), 추가 메모리 O(n)
  - `log` 분기: 인자 0개면 위상 정렬, `--sort-by=date`이면 key=`timestamp`, `--sort-by=author`이면 key=`author.lower()`, 그 밖은 `Invalid args`. 입력은 `repo.commits.values()`(생성 순서)
  - 방향은 오름차순, 동률은 생성 순서 유지, 옵션 값 대소문자 무시. 출력은 LOG와 같은 형식
- 주의: 실제 시각과 작성자 1명 때문에 REPL에서는 date·author 정렬 모두 생성 순서와 같게 나옵니다. 순서가 바뀌는 경우는 `merge_sort` 단위 확인으로 봅니다
- 리뷰: 원하면

## 진행 기록

- 판정: 작성자 변경 명령 없이 1명 고정 유지 (사용자 결정, 미션 명령 범위 유지)
- 문제: demo5에서 `LOG --SORT-BY=Date`가 `Invalid args` / 접두어 비교가 대소문자 구분 / 옵션 전체를 lower 후 비교하도록 수정 / 18/18 통과
- 판정: 출력은 미션 8절 예시(브랜치 없음)와 달리 LOG와 같은 `[branch]` 포함 형식 (출력 코드 공유, 미션 8절은 "참고 예시")
- 확인(Claude): `py_compile` 통과, `merge_sort` 직접 호출(빈·1개·무작위 200회 정렬과 동률 안정성·입력 불변) 통과, `sorted(`·`.sort(` 없음, `demo5.py --auto` 18/18, 기존 demo1~4 15/15·19/19·24/24·26/26
- 판정: 시연 점검은 사용자가 직접 화면을 보며 확인하기로 하고 완료 처리 (사용자 결정, 2026-12-21). Claude가 `--auto`로 다시 돌려 demo1~7 모두 통과
- 판정: demo5 화면 32줄 → 24줄(브랜치·커밋 칸 축소), 화면의 출처 문구 제거

## 결과

- 된 것: `python/sorting.py`의 안정 병합 정렬 `merge_sort`(key 함수, `sorted()`·`list.sort()` 없음)와 `LOG --sort-by=date|author`(옵션 대소문자 무시), 시연 `scripts/demo5.py` 18단계.
- 남은 것: 작성자가 1명 고정이라 REPL에서 정렬이 순서를 바꾸는 장면은 없음(직접 호출로 확인).
- 학습 파일: [study-note.md](/docs/study-note.md) 3절(병합 정렬·안정성), 4-8절.
