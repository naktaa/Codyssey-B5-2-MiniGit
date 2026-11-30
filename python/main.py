"""Mini Git CLI 진입점: REPL 루프, 명령 파서, 명령 디스패치."""

import shlex

from diff import diff_lines
from graph import ancestors, shortest_path, topological_order
from repository import MiniGitError, Repository
from sorting import merge_sort


def parse_line(line: str) -> list[str]:
    """한 줄을 토큰으로 나눈다. 따옴표로 감싼 인자는 공백을 포함할 수 있다."""
    try:
        return shlex.split(line)
    except ValueError:
        # 닫히지 않은 따옴표 같은 입력
        raise MiniGitError("Invalid args")


def read_lines(path: str) -> list[str]:
    """텍스트 파일을 UTF-8로 읽어 줄 목록으로 돌려준다. 읽을 수 없으면 Unknown file."""
    try:
        with open(path, encoding="utf-8") as f:
            # splitlines라 마지막 줄 끝 개행 유무와 \r\n·\n 차이는 비교하지 않는다.
            return f.read().splitlines()
    except (OSError, UnicodeDecodeError):
        # 없음·디렉터리·권한(OSError), UTF-8 아님(UnicodeDecodeError)을 한 문구로 묶는다.
        raise MiniGitError(f"Unknown file: {path}")


def execute(repo: Repository, tokens: list[str]) -> str:
    """토큰으로 명령을 실행하고 출력할 문자열을 돌려준다."""
    command = tokens[0].lower()  # 명령어는 대소문자를 구분하지 않는다
    args = tokens[1:]

    if command in ("init", "branch", "switch", "commit", "merge"):
        # 다섯 명령 모두 인자는 정확히 1개(빈 문자열 제외)
        if len(args) != 1 or args[0] == "":
            raise MiniGitError("Invalid args")

        arg = args[0]

        if command == "init":
            repo.init(arg)
            return (
                "Initialized repository.\n"
                f"Current branch: {repo.current_branch}\n"
                f"Current user: {repo.author}"
            )

        if command == "branch":
            repo.branch(arg)
            return f"Created branch: {arg}"

        if command == "switch":
            repo.switch(arg)
            return f"Switched to branch: {arg}"

        # COMMIT과 MERGE는 출력 형식이 같다.
        new = repo.commit(arg) if command == "commit" else repo.merge(arg)
        return f"[{new.branch} {new.hash}] {new.message}"

    if command == "log":
        prefix = "--sort-by="
        # 정렬 기준 -> key 함수. author는 대소문자를 무시하고 비교한다.
        keys = {
            "date": lambda c: c.timestamp,  # "YYYY-MM-DD HH:MM:SS"라 문자열 비교가 곧 시각 비교
            "author": lambda c: c.author.lower(),
        }

        if len(args) > 1:
            raise MiniGitError("Invalid args")

        # 옵션 이름·값 모두 대소문자를 무시한다(--SORT-BY=Date도 허용).
        option = args[0].lower() if args else ""

        if args and not option.startswith(prefix):
            raise MiniGitError("Invalid args")

        sort_by = option[len(prefix):]

        if args and sort_by not in keys:
            raise MiniGitError("Invalid args")

        repo.require_init()

        if args:
            # 입력이 생성 순서이고 안정 정렬이라 동률은 생성 순서로 남는다.
            order = merge_sort(list(repo.commits.values()), keys[sort_by])
        else:
            order = topological_order(repo.commits)

        if not order:
            return "No commits"

        lines = []
        for c in order:
            lines.append(f"commit {c.hash} ({c.author}, {c.timestamp}) [{c.branch}]")
            lines.append(c.message)

        return "\n".join(lines)

    if command == "ancestors":
        if len(args) != 1:
            raise MiniGitError("Invalid args")

        start = repo.get_commit(args[0])
        found = ancestors(repo.commits, start.hash)

        if not found:
            return "No ancestors"

        lines = [f"Ancestors of {start.hash}:"]
        for h in found:
            lines.append(f"- {h}: {repo.commits[h].message}")

        return "\n".join(lines)

    if command == "path":
        if len(args) != 2:
            raise MiniGitError("Invalid args")

        # 두 hash 모두 확인(INIT 전이면 Not initialized, 없으면 Unknown commit)
        start = repo.get_commit(args[0])
        goal = repo.get_commit(args[1])
        found = shortest_path(repo.commits, start.hash, goal.hash)

        if not found:
            return "No path"

        return "Path: " + " -> ".join(found)

    if command == "search":
        if len(args) != 1:
            raise MiniGitError("Invalid args")

        # --author="Alice Kim"은 shlex가 따옴표를 벗겨 한 토큰으로 묶어 준다.
        prefix = "--author="
        arg = args[0]
        value = arg[len(prefix):] if arg.startswith(prefix) else arg

        if value.strip() == "":
            raise MiniGitError("Invalid args")

        repo.require_init()

        if arg.startswith(prefix):
            found = repo.index.search_author(value)
        else:
            found = repo.index.search_keyword(value)

        if not found:
            return "No commits found"

        noun = "commit" if len(found) == 1 else "commits"
        lines = [f"Found {len(found)} {noun}:", ""]
        for h in found:
            lines.append(f"- {h}: {repo.commits[h].message}")

        return "\n".join(lines)

    if command == "diff":
        if len(args) != 2:
            raise MiniGitError("Invalid args")

        # 저장소를 쓰지 않는 파일 비교라 INIT 없이도 실행한다.
        result = diff_lines(read_lines(args[0]), read_lines(args[1]))

        if all(op == " " for op, _ in result):
            return "No differences"

        return "\n".join(f"{op} {line}" for op, line in result)

    raise MiniGitError(f"Unknown command: {tokens[0]}")


def main() -> None:
    """mini-git> 프롬프트에서 명령을 반복해서 읽고 실행한다."""
    repo = Repository()

    while True:
        try:
            line = input("mini-git> ")
        except (EOFError, KeyboardInterrupt):
            # Ctrl-D / Ctrl-C에서 traceback 대신 줄을 바꾸고 깔끔히 종료한다.
            print()
            break

        try:
            tokens = parse_line(line)

            if not tokens:
                continue

            if tokens[0].lower() in ("exit", "quit"):
                break

            print(execute(repo, tokens))
        except MiniGitError as e:
            print(e)


if __name__ == "__main__":
    main()
