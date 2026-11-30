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
├── scripts/             # TASK별 시연 스크립트 (demo1.py, demo2.py ...)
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

<!-- 기능이 구현되는 TASK마다 명령·기능·출력 표를 채웁니다. -->
