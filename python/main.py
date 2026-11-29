"""Mini Git CLI 진입점: REPL 루프, 명령 파서, 명령 디스패치."""

import shlex

from graph import ancestors, shortest_path, topological_order
from repository import MiniGitError, Repository


def parse_line(line: str) -> list[str]:
    """한 줄을 토큰으로 나눈다. 따옴표로 감싼 인자는 공백을 포함할 수 있다."""
    try:
        return shlex.split(line)
    except ValueError:
        # 닫히지 않은 따옴표 같은 입력
        raise MiniGitError("Invalid args")


def execute(repo: Repository, tokens: list[str]) -> str:
    """토큰으로 명령을 실행하고 출력할 문자열을 돌려준다."""
    command = tokens[0].lower()  # 명령어는 대소문자를 구분하지 않는다
    args = tokens[1:]

    if command in ("init", "branch", "switch", "commit"):
        # 네 명령 모두 인자는 정확히 1개(빈 문자열 제외)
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

        new = repo.commit(arg)
        return f"[{new.branch} {new.hash}] {new.message}"

    if command == "log":
        # --sort-by 옵션은 TASK-005에서 붙인다. 지금은 인자 없이만 허용.
        if args:
            raise MiniGitError("Invalid args")

        repo.require_init()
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
