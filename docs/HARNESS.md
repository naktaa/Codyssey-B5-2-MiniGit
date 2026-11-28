# 작업 방식 (Claude Code)

PM 세션 하나가 계획과 구현을 맡고, 필요할 때만 리뷰를 따로 띄우는 가벼운 구성입니다. 매 세션 읽히는 건 `CLAUDE.md`뿐이고, 나머지는 필요할 때만 읽힙니다.

## 구성

```text
CLAUDE.md                   규칙·시작·흐름·리뷰 기준·프로젝트 칸 (매 세션)
docs/MISSION.md             미션 원문 / 프로젝트 개요
docs/tasks/README.md        요구사항 체크 + TASK 목록·상태 (재개 지점)
docs/tasks/_template.md     TASK 양식
.claude/skills/coach/       학습용 미션 코칭 (필요할 때)
.claude/skills/study-note/  학습 파일·README·운영 문서·시연 양식 (필요할 때)
.claude/agents/reviewer.md  독립 리뷰 (요청할 때)
.claude/settings.json       opusplan, git commit/push 확인, 위험 명령 차단
```

## 시작

```bash
gh repo create <이름> --template naktaa/Harness-test --private --clone
cd <이름> && claude
```

미션 원문을 붙여넣거나 만들고 싶은 것을 설명하면 계획안(`MISSION.md`, `tasks/README.md`, README 골격)이 나옵니다. 승인 후 `Chore: 미션 초기 구성`으로 커밋합니다.

## 유형별 흐름

| 유형 | TASK 진행 | 리뷰 | 학습 파일 |
| --- | --- | --- | --- |
| 개인 프로젝트 | 계획 승인 → Claude 구현 → 보고 → 테스트 → 기록 → 커밋 → `/clear` | 필요할 때 reviewer | 필요할 때 `docs/learning/NN-주제.md` |
| 미션 | 개인 프로젝트와 같음 (원문은 고치지 않음) | 위험한 변경이면 권장 | `docs/study-note.md`, 같은 틀 + 평가 대비 질문 |
| 학습용 미션 | 구현할 함수·규칙 승인 → PM 질문 → 직접 구현 / 템플릿 / 어려우면 대신 구현 → 코칭 리뷰 → 테스트 → 기록 | 같은 세션 코칭 리뷰 | 같은 틀, 4절은 연산 표·before/after |

## 리뷰 기준

| 변경 | 리뷰 |
| --- | --- |
| 작은 수정 | 없음 |
| 일반 기능 | 원하면 "reviewer로 리뷰해줘" |
| 메모리·소유권, 파일 삭제·덮어쓰기, 동시성, 여러 모듈, 평가 핵심 | 커밋 전 권장 |

## 컨텍스트 습관

- TASK가 끝나면 `/clear`. 다음 세션은 `tasks/README.md`와 진행 중 TASK 파일만 읽고 이어갑니다.
- 작업 중 개념 질문은 `/btw`로 합니다. 작업 맥락에 남지 않습니다.
- 방향이 틀리면 설명을 덧붙이지 말고 `Esc` → `/rewind`.
- 요청은 파일·함수와 완료 기준을 구체적으로: "`@python/store.py`에 EXPIRE 추가, `EXPIRE k 1` 후 2초 뒤 `GET k`가 `(nil)`이면 완료".
- 같은 말을 두 번 하게 되면 "CLAUDE.md에 추가해줘".
- `/context`로 맥락을 무엇이 차지하는지, `/usage`로 사용량 비중을 확인합니다.

새 프로젝트에 복사된 뒤 이 파일은 지워도 됩니다.
