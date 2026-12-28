"""Mini Git 통합 시연: 핵심 기능을 저장소 하나로 이어서 보여 준다.

python3.12 scripts/demo.py         한 화면을 갱신하며 엔터로 한 단계씩 (a: 끝까지 자동, Ctrl+C: 중단)
python3.12 scripts/demo.py --auto  끝까지 자동
터미널이 아닌 곳(| tee build/demo.log)으로 출력하면 화면 갱신 없이 한 줄씩 로그를 남긴다.

Mini Git 명령은 main.py의 parse_line·execute로 실행한다. CLI에 입력했을 때와 같은 파싱·출력이다.
마지막 정렬 성능 비교만 REPL 명령이 아니라서 python/benchmark.py를 따로 실행한다.
기능별 세부 검증(에러 문구 전체, 경계 상황)은 demo1.py~demo7.py에 있다.
"""

import os
import re
import subprocess
import sys
import time
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python"))  # 소스는 python/ 폴더에 있다

from main import parse_line, execute      # noqa: E402
from repository import MiniGitError, Repository  # noqa: E402

TTY = sys.stdout.isatty()

DIR = "build/tmp/demo"  # DIFF용 파일 위치. 저장소 루트 기준 상대 경로(명령에 그대로 보이게)
FILES = {
    "a.txt": ["Mini Git", "init main", "commit login", "commit payment", "end"],
    "b.txt": ["Mini Git", "init main", "commit login page", "commit payment", "merge feature", "end"],
}
BENCHMARK = "python3.12 python/benchmark.py"


# ---------- 기대값 ----------

def commit_out(branch, msg):
    """COMMIT·MERGE 출력 `[branch xxxxxx] msg`. hash는 실행마다 달라서 6자리 16진수로 판정한다."""
    pattern = re.compile(r"\[%s [0-9a-f]{6}\] %s" % (re.escape(branch), re.escape(msg)))

    f = lambda out, hashes: pattern.fullmatch(out) is not None
    f.desc = "[%s xxxxxx] %s (xxxxxx = 6자리 hash)" % (branch, msg)

    return f


def log_out(entries):
    """LOG 출력. entries = [(n, 브랜치, 메시지)]를 이 순서 그대로 기대한다.
    hash는 n번째 커밋의 실제 hash와 정확히 비교하고, 시각은 형식만 본다."""
    def f(out, hashes):
        lines = []
        for n, branch, msg in entries:
            lines.append(r"commit %s \(Alice, \d{4}-\d\d-\d\d \d\d:\d\d:\d\d\) \[%s\]"
                         % (hashes["c%d" % n], re.escape(branch)))
            lines.append(re.escape(msg))

        return re.fullmatch("\n".join(lines), out) is not None

    f.desc = " / ".join("commit c%d (Alice, 시각) [%s] / %s" % entry for entry in entries)

    return f


# ---------- 시나리오 ----------

MERGE_MSG = "Merge branch 'feature'"
LOG_3 = [(1, "main", "Initial commit"), (2, "feature", "Add login feature"), (3, "main", "Add payment feature")]
LOG_4 = LOG_3 + [(4, "main", MERGE_MSG)]

# (제목, [(명령, 설명, 기대값)])
# {c1}은 첫 번째로 만든 커밋의 hash다. 실행 직전에 실제 값으로 바꾼다.
#   c1 ─┬─ c2 (feature) ─┐
#       └─ c3 (main) ────┴─ c4 (merge commit)
SECTIONS = [
    ("1. 저장소와 브랜치", [
        ('init "Alice"', "저장소 초기화, main 브랜치·author 설정",
         "Initialized repository.\nCurrent branch: main\nCurrent user: Alice"),
        ('COMMIT "Initial commit"', "명령은 대소문자 무시. 첫 커밋 c1이라 부모 없음(-)", commit_out("main", "Initial commit")),
        ("branch feature", "현재 HEAD(c1)에서 브랜치 생성", "Created branch: feature"),
        ("switch feature", "HEAD를 feature로 이동", "Switched to branch: feature"),
        ('commit "Add login feature"', "feature 커밋 c2, 부모는 c1", commit_out("feature", "Add login feature")),
        ("switch main", "HEAD를 main으로 이동", "Switched to branch: main"),
        ('commit "Add payment feature"', "main 커밋 c3, 부모는 c1 — 그래프가 갈라짐", commit_out("main", "Add payment feature")),
    ]),
    ("2. 로그와 정렬", [
        ("log", "위상 정렬: 부모가 항상 자식보다 먼저", log_out(LOG_3)),
        ("log --sort-by=date", "직접 구현한 병합 정렬, 시각 오름차순", log_out(LOG_3)),
        ("log --sort-by=author", "작성자 기준. 작성자가 같으면 안정 정렬이라 생성 순서 유지", log_out(LOG_3)),
    ]),
    ("3. 경로와 검색", [
        ("path {c2} {c3}", "최단 경로: 부모 연결을 무방향으로 보고 c1을 거쳐 감", "Path: {c2} -> {c1} -> {c3}"),
        ('search "login"', "모든 커밋을 돌지 않고 keyword 역색인에서 바로 조회", "Found 1 commit:\n\n- {c2}: Add login feature"),
        ("search --author=Alice", "author 역색인 조회",
         "Found 3 commits:\n\n- {c1}: Initial commit\n- {c2}: Add login feature\n- {c3}: Add payment feature"),
    ]),
    ("4. 병합 (보너스)", [
        ("merge feature", "부모가 2개(c3, c2)인 커밋 c4 생성", commit_out("main", MERGE_MSG)),
        ("log", "c4는 두 부모가 모두 나온 뒤 마지막에 출력", log_out(LOG_4)),
        ("ancestors {c4}", "두 갈래를 모두 따라가고, 겹치는 c1은 한 번만",
         "Ancestors of {c4}:\n- {c3}: Add payment feature\n- {c2}: Add login feature\n- {c1}: Initial commit"),
    ]),
    ("5. 대표 에러", [
        ("switch nope", "없는 브랜치", "Unknown branch: nope"),
        ("path {c1} zzzzzz", "없는 커밋", "Unknown commit: zzzzzz"),
        ("commit Add login", "공백이 든 메시지를 따옴표로 감싸지 않음", "Invalid args"),
    ]),
    ("6. 파일 비교와 정렬 성능 (보너스)", [
        ("diff %s/a.txt %s/b.txt" % (DIR, DIR), "줄 단위 비교: - 삭제, + 추가, 나머지는 공통",
         "  Mini Git\n  init main\n- commit login\n+ commit login page\n  commit payment\n+ merge feature\n  end"),
        (BENCHMARK, "크기가 2배면 삽입은 약 4배, 병합·힙은 2배 남짓 (잠시 걸림)", None),
    ]),
]


# ---------- 실행 ----------

def make_files():
    """DIFF용 파일을 build/tmp/demo/에 만든다. 이 폴더의 a.txt·b.txt만 덮어쓴다."""
    os.makedirs(DIR, exist_ok=True)

    for name, lines in FILES.items():
        with open(os.path.join(DIR, name), "w", encoding="utf-8") as f:
            f.write("".join(line + "\n" for line in lines))


def hash_names(repo):
    """{c1: 첫 커밋 hash, c2: ...}. commits dict는 생성 순서를 유지한다."""
    return {"c%d" % i: h for i, h in enumerate(repo.commits, 1)}


def run_benchmark():
    """정렬 성능 비교를 실행한다. 시간은 매번 달라서 정상 종료했는지만 판정한다."""
    done = subprocess.run([sys.executable, "python/benchmark.py"], capture_output=True, text=True)

    return (done.stdout + done.stderr).rstrip(), done.returncode == 0, "정상 종료(exit code 0)"


def run(repo, cmd, expected, hashes):
    """단계 하나를 실행해 (출력, 통과 여부, 기대 설명)을 돌려준다. cmd는 자리표시를 바꾼 뒤의 명령."""
    if cmd == BENCHMARK:
        return run_benchmark()

    # main()의 루프와 같은 순서: 파싱 → 실행 → 에러 문구 출력
    try:
        out = execute(repo, parse_line(cmd))
    except MiniGitError as e:
        out = str(e)

    if callable(expected):
        return out, expected(out, hashes), expected.desc

    expected = expected.format(**hashes)

    return out, out == expected, expected


# ---------- 화면 ----------

COLOR = TTY and "NO_COLOR" not in os.environ  # 터미널일 때만 색을 입힌다 (파이프·로그에는 색 코드가 섞이지 않음)
CLEAR = "\033[2J\033[H"
RULE = "─" * 72

# 칸 높이를 가장 긴 단계에 맞춰 고정한다. 단계가 바뀌어도 구분선과 상태 칸의 위치가 그대로다.
GAP = ["", ""]  # 블록 사이 간격
OUTPUT_HEIGHT = 8  # 커밋 4개를 출력하는 LOG
STATE_HEIGHT = 16  # 표 3 + 빈 줄 2 + 브랜치 3 + 빈 줄 2 + 커밋 6
BRANCH_MAX = 2  # 이 시연에서 생기는 브랜치 수

# 색은 두 가지만 쓴다: 명령어는 핑크, 실행으로 바뀐 상태는 초록
PINK = "1;35"
GREEN = "1;32"


def paint(text, code):
    """색 코드를 입힌다. 폭 계산(pad) 뒤에 호출해야 열이 어긋나지 않는다."""
    return "\033[%sm%s\033[0m" % (code, text) if COLOR and text else text


def width(text):
    """터미널에서 차지하는 칸 수. 한글은 2칸."""
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)


def pad(text, n):
    return text + " " * max(0, n - width(text))


def snapshot(repo):
    """저장소 상태 복사본. 실행 전 것과 비교해 달라진 칸만 초록으로 칠한다."""
    return {
        "values": ["예" if repo.initialized else "아니오", repo.current_branch or "(없음)",
                   repo.author or "(없음)", str(len(repo.commits))],
        "branches": dict(repo.branches),
        "current": repo.current_branch,
        "hashes": set(repo.commits),
    }


def mark(text, changed):
    """실행으로 바뀐 부분만 초록으로 칠한다."""
    return paint(text, GREEN) if changed else text


def repo_lines(repo, before):
    """저장소 표와 브랜치별 HEAD. before(실행 전 스냅샷)와 다른 부분을 초록으로 칠한다."""
    now = snapshot(repo)

    header = ["초기화", "현재 브랜치", "author", "커밋 수"]
    widths = [max(width(h), width(v)) for h, v in zip(header, now["values"])]
    cells = [mark(pad(v, w), v != old) for v, w, old in zip(now["values"], widths, before["values"])]
    lines = ["| " + " | ".join(pad(h, w) for h, w in zip(header, widths)) + " |",
             "|" + "|".join("-" * (w + 2) for w in widths) + "|",
             "| " + " | ".join(cells) + " |"]

    lines += GAP + ["  브랜치 → HEAD 커밋"]
    for name, h in repo.branches.items():
        is_new = name not in before["branches"]
        name_cell = mark(pad(name, 8), is_new)
        head_cell = mark(h or "(커밋 없음)", is_new or before["branches"][name] != h)
        here = mark("   ← 현재", before["current"] != name) if name == repo.current_branch else ""
        lines.append("  %s %s%s" % (name_cell, head_cell, here))
    lines += [""] * (BRANCH_MAX - len(repo.branches))

    return lines


def commit_lines(repo, before):
    """커밋 목록. 실행으로 새로 생긴 커밋을 초록으로 칠한다."""
    # merge commit은 부모가 2개(hash,hash = 13자)라 부모 열을 13칸으로 잡는다.
    lines = ["  커밋 (생성 순서)",
             "     %s %s %s %s" % (pad("hash", 6), pad("부모", 13), pad("브랜치", 8), "메시지")]
    for i, c in enumerate(repo.commits.values(), 1):
        row = "c%d %s %s %s %s" % (i, c.hash, pad(",".join(c.parents) or "-", 13), pad(c.branch, 8), c.message)
        lines.append("  " + mark(row, c.hash not in before["hashes"]))

    return lines


def index_lines(repo):
    """역색인 두 개(키 → hash 목록). keyword는 두 열로 보여 준다."""
    cells = [pad("%s %s" % (pad(key, 8), ", ".join(hashes)), 34) for key, hashes in repo.index.keyword.items()]

    lines = ["  역색인 keyword → hash 목록"]
    for i in range(0, len(cells), 2):
        lines.append(("  " + "".join(cells[i:i + 2])).rstrip())

    lines += GAP + ["  역색인 author → hash 목록"]
    for key, hashes in repo.index.author.items():
        lines.append("  %s %s" % (pad(key, 8), ", ".join(hashes)))

    return lines


def file_lines():
    """비교할 두 파일의 내용을 나란히 보여 준다."""
    left, right = FILES["a.txt"], FILES["b.txt"]

    lines = ["  %s %s" % (pad("[a.txt]", 30), "[b.txt]")]
    for i in range(max(len(left), len(right))):
        a = left[i] if i < len(left) else ""
        b = right[i] if i < len(right) else ""
        lines.append("  %s %s" % (pad(a, 30), b))

    return lines


def state_lines(repo, cmd, before):
    """명령을 이해하는 데 필요한 상태만 고른다: 기본은 저장소와 커밋, SEARCH는 역색인과 커밋, DIFF는 파일 내용."""
    if cmd == BENCHMARK:
        return ["  무작위 정수(시드 고정)를 크기별로 세 알고리즘으로 정렬한 시간"]

    if cmd.startswith("diff"):
        return file_lines()

    # 역색인은 표+브랜치와 같은 8줄이라, 자리를 바꿔 넣어도 커밋 목록의 위치가 그대로다.
    top = index_lines(repo) if cmd.startswith("search") else repo_lines(repo, before)

    return top + GAP + commit_lines(repo, before)


def fill(lines, height):
    """모자란 줄을 빈 줄로 채워 칸 높이를 맞춘다."""
    return lines + [""] * (height - len(lines))


def render(step, no, total, repo, result, before):
    """한 화면: 구간·설명·명령 → 출력 칸 → 상태. result가 None이면 실행 전 화면이다."""
    title, cmd, note, _ = step
    prompt = "$" if cmd == BENCHMARK else "mini-git>"

    lines = []
    if result is not None:
        out, ok, desc = result
        lines = ["  " + line for line in out.splitlines()]
        if not ok:  # 기대와 다를 때만 표시
            lines.append(paint("  ✗ 기대: %s" % desc.replace("\n", " / "), PINK))

    print(CLEAR, end="")
    print("[%s]" % title)
    print("%2d/%d  %s" % (no, total, note))
    print("  %s %s" % (prompt, paint(cmd, PINK)))
    print("\n".join(GAP + fill(lines, OUTPUT_HEIGHT)))
    print(RULE)
    print("\n".join(fill(state_lines(repo, cmd, before), STATE_HEIGHT)))
    print(RULE, end="", flush=True)  # 줄을 바꾸지 않아 커서가 한 줄을 더 차지하지 않는다


def log_line(step, no, total, result):
    """터미널이 아닐 때(파일 로그) 한 줄 기록."""
    title, cmd, _, _ = step
    out, ok, desc = result

    print("%s %02d/%d [%s] %s → %s" % ("✓" if ok else "✗", no, total, title, cmd, out.replace("\n", " / ")))

    if not ok:
        print("    기대: %s" % desc.replace("\n", " / "))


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
    steps = [(title, cmd, note, exp) for title, rows in SECTIONS for cmd, note, exp in rows]
    total = len(steps)
    failed = []
    repo = Repository()  # 처음부터 끝까지 저장소 하나를 이어서 쓴다

    os.chdir(ROOT)  # 어디서 실행해도 DIFF 경로와 benchmark.py 경로가 맞게 한다
    make_files()

    for no, (title, cmd, note, expected) in enumerate(steps, 1):
        hashes = hash_names(repo)  # 이 단계 실행 전까지 만든 커밋 hash
        cmd = cmd.format(**hashes)
        step = (title, cmd, note, expected)
        before = snapshot(repo)

        if TTY:  # 엔터 1: 이 단계 실행
            render(step, no, total, repo, None, before)
            auto = wait(auto)

        result = run(repo, cmd, expected, hashes)
        if not result[1]:
            failed.append(no)

        if TTY:  # 엔터 2: 결과를 본 뒤 다음 단계로
            render(step, no, total, repo, result, before)
            auto = wait(auto)
        else:
            log_line(step, no, total, result)

    if TTY:
        print(CLEAR, end="")

    print("결과: %d / %d 통과" % (total - len(failed), total))

    if failed:
        print("실패 단계: " + ", ".join(str(no) for no in failed))

    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n중단")
        sys.exit(130)  # 성공(0)과 구분. 셸 관례: 128 + SIGINT(2)
