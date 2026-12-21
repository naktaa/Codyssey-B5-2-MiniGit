# TASK-007: (보너스) DIFF — LCS 줄 단위 비교

상태: 완료 · 기준 SHA: `43a6c95` · 다음: 없음

## 목표와 완료 기준

- 목표: `diff <file1> <file2>`가 두 텍스트 파일을 줄 단위로 비교해 공통(`  `)·삭제(`- `)·추가(`+ `) 줄을 원래 순서대로 출력합니다(BONUS-2).
- 완료 기준(사용자 테스트):
  1. 내용이 다른 두 파일로 `diff a.txt b.txt`를 실행하면 원래 순서대로 `  `/`-`/`+` 줄이 나오고, 공통 줄 수가 최대(LCS)입니다.
  2. 같은 파일끼리 비교하면 `No differences`, 빈 파일과 비교하면 모든 줄이 `+` 또는 `-`로 나옵니다.
  3. INIT 전에도 동작합니다. 공백이 든 경로는 따옴표로 감싸서 쓸 수 있습니다.
  4. 에러: 파일이 없으면 `Unknown file: <path>`, `diff`·`diff a`·`diff a b c`는 `Invalid args`입니다.
  5. `python3.12 scripts/demo7.py`의 모든 단계가 통과합니다.
- 안 할 것: hunk(`@@`)·문맥 줄 수 생략, 색, 단어 단위 비교, 공백 무시 옵션, 저장소 커밋 사이 diff

## 계획 (승인본)

- 수정 파일: `python/diff.py`(새 파일), `python/main.py`, `scripts/demo7.py`(새 파일), `docs/demo-scenario.md`, `docs/study-note.md`, `docs/tasks/README.md`
- 구현 방향:
  - `diff.py`의 `diff_lines(a, b)`: 뒤에서부터 채우는 LCS 표(`dp[i][j]` = `a[i:]`와 `b[j:]`의 LCS 길이)를 만들고, `(0, 0)`부터 따라가며 `" "`/`"-"`/`"+"` 목록을 만듭니다. 동률이면 `-`를 먼저 냅니다. O(n·m)입니다.
  - `main.py`: `read_lines(path)`는 UTF-8로 읽어 `splitlines`로 나누고, `OSError`·`UnicodeDecodeError`가 나면 `Unknown file: <path>`를 냅니다. `diff`는 인자 2개를 받고 INIT 검사가 없습니다. 모든 줄이 공통이면 `No differences`를 출력합니다.
- 주의: 마지막 줄 끝 개행 유무와 `\r\n`·`\n` 차이는 비교하지 않습니다(`splitlines`).
- 리뷰: 원하면

## 진행 기록

- 판정: 출력은 접두어 3종, 차이가 없으면 `No differences`, INIT 불필요, 파일 에러는 `Unknown file: <path>` (사용자 결정)
- 판정: main.py 줄이 밀려(import 1줄, `read_lines` 11줄, diff 분기 12줄) study-note의 main.py 링크 41개를 새 번호로 바꿈 → 옛 파일의 모든 비어 있지 않은 줄이 새 번호와 내용이 같음을 스크립트로 확인
- 판정: demo7 비교 파일은 실행할 때 `build/tmp/demo7/`에 만들고, 저장소 루트로 이동한 뒤 상대 경로로 실행
- 확인(Claude): `py_compile` 통과, `diff_lines` 직접 호출 8케이스(공통+삭제 = a, 공통+추가 = b, `ABCBDAB`/`BDCABA` LCS 4) 통과, `demo7.py --auto` 17/17, 기존 demo1~6 15/15·19/19·24/24·26/26·18/18·23/23
- 판정: 시연 점검은 사용자가 직접 화면을 보며 확인하기로 하고 완료 처리 (사용자 결정, 2026-12-21). Claude가 `--auto`로 다시 돌려 demo1~7 모두 통과

## 결과

- 된 것: `python/diff.py`의 `diff_lines`(LCS 표로 공통 줄 최대, `  `/`- `/`+ ` 출력)와 `main.py`의 `read_lines`·`diff` 분기, 시연 `scripts/demo7.py` 17단계.
- 남은 것: hunk(`@@`)·큰 파일용 알고리즘(Myers)은 범위 밖.
- 학습 파일: [study-note.md](/docs/study-note.md) 3절(LCS 개념), 4-10절.
