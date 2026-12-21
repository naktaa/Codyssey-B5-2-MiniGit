"""Mini Git 시연(TASK-002 LOG·ANCESTORS): 명령을 하나씩 실행하고, 그때마다 저장소 내부 상태를 보여 주며 기대값과 비교한다.

python3.12 scripts/demo2.py         한 화면을 갱신하며 엔터로 한 단계씩 (a: 끝까지 자동, Ctrl+C: 중단)
python3.12 scripts/demo2.py --auto  끝까지 자동
터미널이 아닌 곳(| tee build/demo.log)으로 출력하면 화면 갱신 없이 한 줄씩 로그를 남긴다.

명령은 main.py의 parse_line·execute로 실행한다. CLI에 입력했을 때와 같은 파싱·출력이고,
같은 프로세스라서 Repository 내부(브랜치 HEAD, 부모 연결)를 직접 읽어 보여 줄 수 있다.

화면 형식은 demo1.py와 같다. 다른 점은 hash 자리표시 하나다:
명령·기대값의 {c1}, {c2}...는 n번째로 만든 커밋의 hash로 바꿔 실행한다(hash가 실행마다 달라서).
"""

import os
import re
import sys
import time
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python"))  # 소스는 python/ 폴더에 있다

from main import parse_line, execute      # noqa: E402
from repository import MiniGitError, Repository  # noqa: E402

TTY = sys.stdout.isatty()


def commit_out(branch, msg):
    """COMMIT 출력 `[branch xxxxxx] msg`. hash는 시각에 따라 달라서 6자리 16진수로 판정한다."""
    pattern = re.compile(r"\[%s [0-9a-f]{6}\] %s" % (re.escape(branch), re.escape(msg)))

    f = lambda out, hashes: pattern.fullmatch(out) is not None
    f.desc = "[%s xxxxxx] %s (xxxxxx = 6자리 hash)" % (branch, msg)

    return f


def init_out(user):
    return "Initialized repository.\nCurrent branch: main\nCurrent user: %s" % user


def log_out(author, entries):
    """LOG 출력. entries = [(n, 브랜치, 메시지)]를 이 순서 그대로 기대한다.
    hash는 n번째 커밋의 실제 hash와 정확히 비교하고, 시각은 형식만 본다."""
    def f(out, hashes):
        lines = []
        for n, branch, msg in entries:
            lines.append(r"commit %s \(%s, \d{4}-\d\d-\d\d \d\d:\d\d:\d\d\) \[%s\]"
                         % (hashes["c%d" % n], re.escape(author), re.escape(branch)))
            lines.append(re.escape(msg))

        return re.fullmatch("\n".join(lines), out) is not None

    f.desc = " / ".join("commit c%d (%s, 시각) [%s] / %s" % (n, author, b, m) for n, b, m in entries)

    return f


INVALID = "Invalid args"

# (제목, [(명령, 설명, 기대값)])
# 명령은 REPL에 입력한 것과 같이 실행한다. 기대값: 문자열이면 그대로 비교, 함수면 함수로 판정.
# 미션 8절 흐름에 main 커밋 하나(c4)를 더해 조상이 여러 개인 경우를 만든다.
#   c1 ─┬─ c2 (feature)
#       └─ c3 ── c4 (main)
SCENARIOS = [
    ("LOG·ANCESTORS: 분기한 커밋 그래프", [
        ('init "Alice"', "저장소 초기화", init_out("Alice")),
        ('commit "Initial commit"', "루트 커밋 c1", commit_out("main", "Initial commit")),
        ("branch feature", "c1에서 feature 브랜치 생성", "Created branch: feature"),
        ("switch feature", "HEAD를 feature로 이동", "Switched to branch: feature"),
        ('commit "Add login feature"', "feature 커밋 c2(부모 c1)", commit_out("feature", "Add login feature")),
        ("switch main", "HEAD를 main으로 이동", "Switched to branch: main"),
        ('commit "Add payment feature"', "main 커밋 c3(부모 c1) — 여기서 그래프가 갈라짐", commit_out("main", "Add payment feature")),
        ('commit "Fix payment bug"', "main 커밋 c4(부모 c3) — 조상이 여러 개인 커밋", commit_out("main", "Fix payment bug")),
        ("log", "부모가 항상 자식보다 먼저(c1 → c2 → c3 → c4)",
         log_out("Alice", [(1, "main", "Initial commit"), (2, "feature", "Add login feature"),
                           (3, "main", "Add payment feature"), (4, "main", "Fix payment bug")])),
        ("ancestors {c4}", "도달 가능한 조상 전부, 가까운 순. 다른 브랜치의 c2는 빠짐",
         "Ancestors of {c4}:\n- {c3}: Add payment feature\n- {c1}: Initial commit"),
        ("ancestors {c2}", "다른 브랜치에서도 분기점 c1까지 이어짐",
         "Ancestors of {c2}:\n- {c1}: Initial commit"),
    ]),
    ("LOG·ANCESTORS 에러 문구와 빈 결과", [
        ("log", "INIT 전 명령", "Not initialized"),
        ('init "Alice"', "초기화", init_out("Alice")),
        ("log", "커밋이 없을 때", "No commits"),
        ('commit "Initial commit"', "루트 커밋 c1", commit_out("main", "Initial commit")),
        ("ancestors {c1}", "루트는 조상이 없음", "No ancestors"),
        ("ancestors zzzzzz", "없는 커밋 hash", "Unknown commit: zzzzzz"),
        ("ancestors", "인자 없음", INVALID),
        ("log x", "LOG는 인자 없이만(--sort-by는 TASK-005)", INVALID),
    ]),
]

COLOR = TTY and "NO_COLOR" not in os.environ  # 터미널일 때만 색을 입힌다 (파이프·로그에는 색 코드가 섞이지 않음)
CLEAR = "\033[2J\033[H"
RULE = "─" * 72
LIST_MAX = 6  # 커밋 목록은 최근 N개만 보여 화면 높이를 고정한다

# 색은 두 가지만 쓴다: 명령어는 핑크, 실행으로 바뀐 상태는 초록
PINK = "1;35"
GREEN = "1;32"


# ---------- 실행 ----------

def hash_names(repo):
    """{c1: 첫 커밋 hash, c2: ...}. commits dict는 생성 순서를 유지한다."""
    return {"c%d" % i: h for i, h in enumerate(repo.commits, 1)}


def run(repo, cmd, expected, hashes):
    """단계 하나를 실행해 (출력, 통과 여부, 기대 설명)을 돌려준다. cmd는 자리표시를 바꾼 뒤의 명령."""
    # main()의 루프와 같은 순서: 파싱 → 빈 줄 무시 → 실행 → 에러 문구 출력
    try:
        tokens = parse_line(cmd)
        out = execute(repo, tokens) if tokens else ""
    except MiniGitError as e:
        out = str(e)

    if callable(expected):
        return out, expected(out, hashes), expected.desc

    expected = expected.format(**hashes)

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


def snapshot(repo):
    """실행 전 상태. 실행 후 화면에서 이것과 다른 칸만 초록으로 칠한다."""
    return {
        "values": table_values(repo),
        "branches": dict(repo.branches),
        "current": repo.current_branch,
        "hashes": set(repo.commits),
    }


def state_lines(repo, before=None):
    """브랜치·HEAD·커밋 그래프를 있는 그대로 읽어 보여 준다.
    before(실행 전 스냅샷)가 있으면 그때와 달라진 부분을 초록으로 칠한다."""
    def mark(text, changed):
        return paint(text, GREEN) if before is not None and changed else text

    header = ["초기화", "현재 브랜치", "author", "커밋 수"]
    values = table_values(repo)
    widths = [max(width(h), width(v)) for h, v in zip(header, values)]
    old_values = before["values"] if before else values
    cells = [mark(pad(v, w), v != old) for v, w, old in zip(values, widths, old_values)]

    lines = ["| " + " | ".join(pad(h, w) for h, w in zip(header, widths)) + " |",
             "|" + "|".join("-" * (w + 2) for w in widths) + "|",
             "| " + " | ".join(cells) + " |",
             ""]

    lines.append("  브랜치 → HEAD 커밋")
    old_branches = before["branches"] if before else repo.branches
    moved = before is not None and before["current"] != repo.current_branch
    shown = list(repo.branches.items())[:LIST_MAX]

    for name, h in shown:
        is_new = name not in old_branches
        name_cell = mark(pad(name, 8), is_new)
        head_cell = mark(h or "(커밋 없음)", is_new or old_branches.get(name) != h)
        here = mark("   ← 현재", moved) if name == repo.current_branch else ""
        lines.append("  %s %s%s" % (name_cell, head_cell, here))
    lines += [""] * (LIST_MAX - len(shown))

    lines.append("  커밋 (생성 순서, 최근 %d개)" % LIST_MAX)
    lines.append("  %s %s %s %s" % (pad("hash", 6), pad("부모", 6), pad("브랜치", 8), "메시지"))
    commits = list(repo.commits.values())
    old_hashes = before["hashes"] if before else set(repo.commits)

    for c in commits[-LIST_MAX:]:
        row = "%s %s %s %s" % (pad(c.hash, 6), pad(",".join(c.parents) or "-", 6), pad(c.branch, 8), c.message)
        lines.append("  " + mark(row, c.hash not in old_hashes))
    lines += [""] * (LIST_MAX - len(commits[-LIST_MAX:]))

    if len(commits) > LIST_MAX:
        hidden = len(commits) - LIST_MAX
        old_hidden = max(0, len(old_hashes) - LIST_MAX)
        lines.append("  " + mark("… 앞의 %d개 생략" % hidden, hidden != old_hidden))
    else:
        lines.append("")

    return lines


def render(task, no, repo, result, new_scen, before):
    """한 화면: TASK와 명령 → 출력 칸(높이 고정) → 저장소 상태.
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

    height = 4  # INIT 출력 3줄 + 실패 표시 1줄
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

    for idx, task in enumerate(tasks):
        new_scen = idx == 0 or tasks[idx - 1][0] != task[0]

        if new_scen:                          # 시나리오마다 빈 저장소로 시작
            repo = Repository()

        hashes = hash_names(repo)             # 이 단계 실행 전까지 만든 커밋 hash
        task = (task[0], task[1].format(**hashes), task[2], task[3])  # 화면·로그에 실제 hash가 보이게 바꿔 둔다

        if TTY:                               # 엔터 1: 이 TASK 실행
            render(task, idx + 1, repo, None, new_scen, None)
            auto = wait(auto)

        before = snapshot(repo)               # 실행 후 화면에서 바뀐 부분을 찾기 위한 실행 전 상태
        result = run(repo, task[1], task[3], hashes)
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
