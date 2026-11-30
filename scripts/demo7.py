"""Mini Git 시연(TASK-007 DIFF): 명령을 하나씩 실행하고, 비교할 파일 내용과 저장소 상태를 보여 주며 기대값과 비교한다.

python3.12 scripts/demo7.py         한 화면을 갱신하며 엔터로 한 단계씩 (a: 끝까지 자동, Ctrl+C: 중단)
python3.12 scripts/demo7.py --auto  끝까지 자동
터미널이 아닌 곳(| tee build/demo.log)으로 출력하면 화면 갱신 없이 한 줄씩 로그를 남긴다.

명령은 main.py의 parse_line·execute로 실행한다. CLI에 입력했을 때와 같은 파싱·출력이다.

화면·색·조작·로그 형식은 demo6.py와 같다. 다른 점은 세 가지다:
- 비교할 파일은 시작할 때 build/tmp/demo7/에 새로 만든다(실행할 때마다 같은 내용으로 덮어씀).
- 상태 칸은 저장소 표와 비교 파일 내용만 보여 준다(DIFF는 브랜치·커밋을 바꾸지 않음).
- 경로가 실행 위치에 따라 달라지지 않도록 저장소 루트로 이동한 뒤 실행한다.
"""

import os
import sys
import time
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python"))  # 소스는 python/ 폴더에 있다

from main import parse_line, execute      # noqa: E402
from repository import MiniGitError, Repository  # noqa: E402

TTY = sys.stdout.isatty()

DIR = "build/tmp/demo7"  # 저장소 루트 기준 상대 경로(명령에 그대로 보이게)

# 이름 → 줄 목록. 디렉터리와 UTF-8이 아닌 파일은 make_files에서 따로 만든다.
FILES = {
    "a.txt": ["Mini Git", "init main", "commit login", "commit payment", "end"],
    "b.txt": ["Mini Git", "init main", "commit login page", "commit payment", "merge feature", "end"],
    "same.txt": ["Mini Git", "init main", "commit login", "commit payment", "end"],
    "empty.txt": [],
    "my notes.txt": ["Mini Git", "end"],
}
NOT_UTF8 = "latin1.txt"
A_DIR = "folder"


def make_files():
    """시연용 파일을 build/tmp/demo7/에 만든다. 이 폴더 안의 파일만 덮어쓴다."""
    os.makedirs(os.path.join(DIR, A_DIR), exist_ok=True)

    for name, lines in FILES.items():
        with open(os.path.join(DIR, name), "w", encoding="utf-8") as f:
            f.write("".join(line + "\n" for line in lines))

    with open(os.path.join(DIR, NOT_UTF8), "wb") as f:
        f.write("café\n".encode("latin-1"))  # é = 0xE9 한 바이트라 UTF-8로 읽으면 실패


def p(name):
    """명령에 넣을 경로. 공백이 있으면 따옴표로 감싼다."""
    path = "%s/%s" % (DIR, name)
    return '"%s"' % path if " " in path else path


def init_out(user):
    return "Initialized repository.\nCurrent branch: main\nCurrent user: %s" % user


INVALID = "Invalid args"
SAME = "No differences"

A_TO_B = "\n".join([
    "  Mini Git",
    "  init main",
    "- commit login",
    "+ commit login page",
    "  commit payment",
    "+ merge feature",
    "  end",
])

B_TO_A = "\n".join([
    "  Mini Git",
    "  init main",
    "- commit login page",
    "+ commit login",
    "  commit payment",
    "- merge feature",
    "  end",
])

# (제목, [(명령, 설명, 기대값)])
# 명령은 REPL에 입력한 것과 같이 실행한다. 기대값은 출력과 그대로 비교한다.
SCENARIOS = [
    ("DIFF: 줄 단위 비교 (INIT 없이)", [
        ("diff %s %s" % (p("a.txt"), p("b.txt")), "바뀐 줄은 - 다음 +, 끼어든 줄은 +, 나머지는 공통", A_TO_B),
        ("diff %s %s" % (p("b.txt"), p("a.txt")), "순서를 바꾸면 +와 -가 뒤바뀜", B_TO_A),
        ("diff %s %s" % (p("a.txt"), p("same.txt")), "내용이 같은 파일", SAME),
        ("diff %s %s" % (p("empty.txt"), p("a.txt")), "빈 파일 → 모든 줄이 추가",
         "\n".join("+ " + line for line in FILES["a.txt"])),
        ("diff %s %s" % (p("a.txt"), p("empty.txt")), "빈 파일로 → 모든 줄이 삭제",
         "\n".join("- " + line for line in FILES["a.txt"])),
        ("diff %s %s" % (p("empty.txt"), p("empty.txt")), "빈 파일끼리", SAME),
        ("DIFF %s %s" % (p("my notes.txt"), p("a.txt")), "명령어 대소문자 무시, 공백 든 경로는 따옴표로",
         "  Mini Git\n+ init main\n+ commit login\n+ commit payment\n  end"),
    ]),
    ("에러 문구 (비교할 수 없을 때)", [
        ("diff", "인자 없음", INVALID),
        ("diff %s" % p("a.txt"), "인자 1개", INVALID),
        ("diff %s %s %s" % (p("a.txt"), p("b.txt"), p("same.txt")), "인자 3개", INVALID),
        ("diff %s %s" % (p("nope.txt"), p("a.txt")), "첫 파일이 없음", "Unknown file: %s/nope.txt" % DIR),
        ("diff %s %s" % (p("a.txt"), p("nope.txt")), "둘째 파일이 없음", "Unknown file: %s/nope.txt" % DIR),
        ("diff %s %s" % (p(A_DIR), p("a.txt")), "파일이 아니라 디렉터리", "Unknown file: %s/%s" % (DIR, A_DIR)),
        ("diff %s %s" % (p(NOT_UTF8), p("a.txt")), "UTF-8이 아닌 파일", "Unknown file: %s/%s" % (DIR, NOT_UTF8)),
    ]),
    ("저장소와 독립", [
        ('init "Alice"', "저장소 초기화", init_out("Alice")),
        ('commit "Initial commit"', "커밋 1개 (출력 hash는 판정하지 않음)", None),
        ("diff %s %s" % (p("a.txt"), p("b.txt")), "INIT 뒤에도 같은 결과, 커밋 수·브랜치는 그대로", A_TO_B),
    ]),
]

COLOR = TTY and "NO_COLOR" not in os.environ  # 터미널일 때만 색을 입힌다 (파이프·로그에는 색 코드가 섞이지 않음)
CLEAR = "\033[2J\033[H"
RULE = "─" * 72

# 색은 두 가지만 쓴다: 명령어는 핑크, 실행으로 바뀐 상태는 초록
PINK = "1;35"
GREEN = "1;32"


# ---------- 실행 ----------

def run(repo, cmd, expected):
    """단계 하나를 실행해 (출력, 통과 여부, 기대 설명)을 돌려준다. expected가 None이면 출력 형식을 보지 않는다."""
    # main()의 루프와 같은 순서: 파싱 → 빈 줄 무시 → 실행 → 에러 문구 출력
    try:
        tokens = parse_line(cmd)
        out = execute(repo, tokens) if tokens else ""
    except MiniGitError as e:
        out = str(e)

    if expected is None:
        return out, True, "(판정 없음)"

    return out, out == expected, expected


# ---------- 화면 ----------

def paint(text, code):
    """색 코드를 입힌다. 폭 계산(pad) 뒤에 호출해야 열이 어긋나지 않는다."""
    return "\033[%sm%s\033[0m" % (code, text) if COLOR and text else text


def width(text):
    """터미널에서 차지하는 칸 수. 한글은 2칸."""
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)


def pad(text, n):
    return text + " " * max(0, n - width(text))


def table_values(repo):
    return ["예" if repo.initialized else "아니오", repo.current_branch or "(없음)",
            repo.author or "(없음)", str(len(repo.commits))]


def state_lines(repo, before=None):
    """저장소 표와 비교 파일 내용. before(실행 전 표 값)가 있으면 달라진 칸을 초록으로 칠한다."""
    header = ["초기화", "현재 브랜치", "author", "커밋 수"]
    values = table_values(repo)
    widths = [max(width(h), width(v)) for h, v in zip(header, values)]
    old_values = before if before is not None else values
    cells = [paint(pad(v, w), GREEN) if v != old else pad(v, w)
             for v, w, old in zip(values, widths, old_values)]

    lines = ["| " + " | ".join(pad(h, w) for h, w in zip(header, widths)) + " |",
             "|" + "|".join("-" * (w + 2) for w in widths) + "|",
             "| " + " | ".join(cells) + " |",
             ""]

    lines.append("  비교 파일 (%s/, 줄은 / 로 구분)" % DIR)
    for name, content in FILES.items():
        lines.append("  %s %s" % (pad(name, 13), " / ".join(content) or "(빈 파일)"))
    lines.append("  %s (UTF-8 아님)" % pad(NOT_UTF8, 13))
    lines.append("  %s (디렉터리)" % pad(A_DIR + "/", 13))

    return lines


def render(task, no, repo, result, new_scen, before):
    """한 화면: TASK와 명령 → 출력 칸(높이 고정) → 상태.
    result가 None이면 실행 전 화면이라 바뀐 부분 표시가 없다."""
    scen, cmd, note, _ = task

    print(CLEAR, end="")
    print("[%s]%s" % (scen, "  빈 저장소에서 시작" if new_scen else ""))
    print("TASK-%03d  %s" % (no, note))
    print("  mini-git> %s" % paint(cmd, PINK))

    lines = []

    if result is not None:
        out, ok, desc = result
        lines = ["  " + line for line in (out.splitlines() or [""])]
        if not ok:  # 기대와 다를 때만 표시
            lines.append(paint("  ✗ 기대: %s" % str(desc).replace("\n", " / "), PINK))

    height = 8  # DIFF 출력 최대 7줄(a → b) + 실패 표시 1줄
    for line in (lines + [""] * height)[:max(height, len(lines))]:
        print(line)

    print(RULE)
    for line in state_lines(repo, before if result is not None else None):
        print(line)
    print(RULE)


def log_line(no, task, result):
    """터미널이 아닐 때(파일 로그) 한 줄 기록."""
    scen, cmd, _, _ = task
    out, ok, desc = result

    print("%s TASK-%03d [%s] %s → %s" % ("✓" if ok else "✗", no, scen, cmd, out.replace("\n", " / ")))

    if not ok:
        print("    기대: %s" % str(desc).replace("\n", " / "))


# ---------- 진행 ----------

def wait(auto):
    """엔터를 기다린다. a를 누르거나 입력이 없으면 자동 모드로 바뀐다. 반환: auto."""
    if auto:
        time.sleep(0.5)
        return True

    try:
        return input().strip().lower() == "a"  # 안내 문구 없이 입력만 받는다
    except EOFError:  # 입력이 없으면(< /dev/null 등) 끝까지 자동
        return True


def main():
    auto = "--auto" in sys.argv
    tasks = [(title, cmd, note, exp) for title, steps in SCENARIOS for cmd, note, exp in steps]
    results = []
    repo = None

    os.chdir(ROOT)  # 명령의 상대 경로(build/tmp/demo7/...)가 어디서 실행해도 같게
    make_files()

    for idx, task in enumerate(tasks):
        new_scen = idx == 0 or tasks[idx - 1][0] != task[0]

        if new_scen:                          # 시나리오마다 빈 저장소로 시작
            repo = Repository()

        if TTY:                               # 엔터 1: 이 TASK 실행
            render(task, idx + 1, repo, None, new_scen, None)
            auto = wait(auto)

        before = table_values(repo)           # 실행 후 화면에서 바뀐 칸을 찾기 위한 실행 전 값
        result = run(repo, task[1], task[3])
        results.append(result)

        if TTY:                               # 엔터 2: 결과를 본 뒤 다음 TASK로
            render(task, idx + 1, repo, result, new_scen, before)
            auto = wait(auto)
        else:
            log_line(idx + 1, task, result)

    if TTY:
        print(CLEAR, end="")

    failed = [i for i, (_, ok, _) in enumerate(results, 1) if not ok]
    print("결과: %d / %d 통과" % (len(results) - len(failed), len(results)))

    if failed:
        print("실패: " + ", ".join("TASK-%03d" % n for n in failed))

    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n중단")
        sys.exit(130)  # 성공(0)과 구분. 셸 관례: 128 + SIGINT(2)
