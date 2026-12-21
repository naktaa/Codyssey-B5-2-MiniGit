# TASK-004: 역색인 + SEARCH

상태: 완료 · 기준 SHA: `35dce88` · 다음: 없음

## 목표와 완료 기준

- 목표: `search <keyword>`와 `search --author=<name>`이 모든 커밋을 순회하지 않고 역색인에서 바로 후보를 가져와 출력합니다(REQ-010, REQ-006의 색인 갱신).
- 완료 기준(사용자 테스트):
  1. 미션 8절 흐름 뒤 `search "login"`를 입력하면 `Found 1 commit:`, 빈 줄, `- <h2>: Add login feature`가 출력됩니다.
  2. 대소문자를 무시합니다. `search LOGIN`도 같은 결과입니다.
  3. 여러 단어는 AND입니다. `search "add feature"`는 h2와 h3 2개를 `Found 2 commits:`로 출력하고(생성 순서), `search "login payment"`는 `No commits found`입니다.
  4. 정확히 일치하는 토큰만 찾습니다. `search log`는 `No commits found`입니다.
  5. `search --author=alice`와 `search --author=Alice`는 둘 다 커밋 3개를 출력하고, `search --author=Bob`은 `No commits found`입니다.
  6. `search`, `search a b`, `search --author=`는 `Invalid args`입니다. INIT 전 `search x`는 `Not initialized`입니다.
  7. `python3.12 scripts/demo4.py`의 모든 단계가 통과합니다.
- 안 할 것: 부분 문자열·접두어 검색, 구두점 제거, author를 바꾸는 명령, `LOG --sort-by`(TASK-005)

## 계획 (승인본)

- 수정 파일: `python/index.py`(새 파일), `python/repository.py`, `python/main.py`, `scripts/demo4.py`(새 파일), `docs/demo-scenario.md`, `docs/study-note.md`, `README.md`
- 구현 방향:
  - `InvertedIndex`: `keyword`·`author`는 lower 키 → hash 목록(생성 순서). `add`는 토큰마다 추가하되 목록의 마지막 원소가 같은 hash면 건너뜀(같은 단어 중복 방지). `search_keyword`는 첫 단어 목록을 후보로 두고 나머지 단어를 set으로 확인(AND). `search_author`는 목록의 복사본을 돌려줌
  - `Repository.commit()`에서 커밋을 저장한 직후 `index.add`
  - `main.py`의 `search` 분기: 인자 1개, `--author=` 접두어로 구분, 빈 값은 `Invalid args`, `Found N commit(s):` / 빈 줄 / `- hash: message`, 없으면 `No commits found`
- 주의: author는 INIT 때 1명으로 고정이라 author 색인 키도 1개. 여러 작성자는 TASK-005 `--sort-by=author` 계획 때 다시 논의
- 리뷰: 원하면

## 진행 기록

- 판정: `InvertedIndex.add`가 Commit 대신 (hash, message, author)를 받음 → `repository.py`가 `index.py`를 import하므로 Commit을 import하면 순환 import가 되기 때문
- 판정: demo4 출력 칸 높이 4 → 6줄 (SEARCH 출력 최대 5줄 + 실패 표시 1줄), 상태 칸에 색인 표시 추가
- 확인(Claude): `py_compile`(`python/*.py`, `scripts/demo4.py`) 통과, `demo4.py --auto` 26/26 통과, 기존 demo1~3 15/15·19/19·24/24 통과
- 판정: 시연 점검은 사용자가 직접 화면을 보며 확인하기로 하고 완료 처리 (사용자 결정, 2026-12-21). Claude가 `--auto`로 다시 돌려 demo1~7 모두 통과
- 판정: demo4 화면이 43줄이라 터미널보다 길어 위쪽 명령·결과가 밀려 보임 → 브랜치·커밋 칸을 줄이고 keyword 색인을 두 열로 묶어 30줄로. 출처 문구(미션 N절)도 화면에서 뺌

## 결과

- 된 것: `python/index.py`의 `InvertedIndex`(keyword·author 역색인, COMMIT 때 갱신)와 `SEARCH <keyword>`(여러 단어 AND, 토큰 정확 일치)·`SEARCH --author=<name>`, 시연 `scripts/demo4.py` 26단계.
- 남은 것: 부분 문자열·구두점 제거 검색은 범위 밖.
- 학습 파일: [study-note.md](/docs/study-note.md) 3절(역색인 개념), 4-7절.
