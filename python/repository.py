"""커밋 그래프와 저장소 상태를 다루는 모듈.

알고리즘(탐색·정렬·인덱싱)은 이후 TASK에서 별도 모듈로 분리하고,
이 모듈은 자료구조와 INIT/BRANCH/SWITCH/COMMIT 상태 변경만 맡는다.
"""

import hashlib
from dataclasses import dataclass, field
from datetime import datetime

from index import InvertedIndex


class MiniGitError(Exception):
    """사용자에게 그대로 보여줄 에러 문구를 담는 예외."""


@dataclass
class Commit:
    """커밋 노드. parents는 0개 이상(루트는 빈 리스트)."""

    hash: str
    message: str
    author: str
    timestamp: str  # "YYYY-MM-DD HH:MM:SS"
    parents: list[str] = field(default_factory=list)
    branch: str = ""  # 커밋이 만들어진 당시의 브랜치(LOG 표시용)


class Repository:
    """메모리 상의 Mini Git 저장소."""

    def __init__(self) -> None:
        self.initialized = False
        self.author = ""

        # hash -> Commit. 해시맵이라 hash 조회가 O(1)이고,
        # dict는 삽입 순서를 유지하므로 생성 순서 목록을 따로 두지 않는다.
        self.commits: dict[str, Commit] = {}

        # 브랜치 이름 -> 그 브랜치가 가리키는 커밋 hash (첫 커밋 전에는 None)
        self.branches: dict[str, str | None] = {}

        self.current_branch = ""
        self._counter = 0  # hash 재시도용 카운터

        # SEARCH용 역색인(keyword/author -> hash 목록). COMMIT 때 갱신한다.
        self.index = InvertedIndex()

    def require_init(self) -> None:
        """INIT 전이면 Not initialized 에러를 낸다."""
        if not self.initialized:
            raise MiniGitError("Not initialized")

    def get_commit(self, commit_hash: str) -> Commit:
        """hash로 커밋을 찾는다(dict라 O(1)). 없으면 Unknown commit 에러."""
        self.require_init()

        if commit_hash not in self.commits:
            raise MiniGitError(f"Unknown commit: {commit_hash}")

        return self.commits[commit_hash]

    def init(self, author: str) -> None:
        """저장소를 초기화한다: main 브랜치 생성, HEAD 설정, author 설정."""
        if self.initialized:
            raise MiniGitError("Already initialized")

        self.initialized = True
        self.author = author
        self.branches = {"main": None}
        self.current_branch = "main"

    def branch(self, name: str) -> None:
        """현재 HEAD가 가리키는 커밋에서 새 브랜치를 만든다."""
        self.require_init()

        if name in self.branches:
            raise MiniGitError(f"Branch already exists: {name}")

        self.branches[name] = self.branches[self.current_branch]

    def switch(self, name: str) -> None:
        """HEAD를 지정한 브랜치로 옮긴다."""
        self.require_init()

        if name not in self.branches:
            raise MiniGitError(f"Unknown branch: {name}")

        self.current_branch = name

    def commit(self, message: str) -> Commit:
        """현재 HEAD를 부모로 하는 새 커밋을 만들고 브랜치를 앞으로 옮긴다."""
        self.require_init()

        head = self.branches[self.current_branch]
        # 첫 커밋 전(HEAD 없음)이면 부모 0개인 루트 커밋이 된다.
        parents = [head] if head is not None else []

        return self._add_commit(message, parents)

    def merge(self, name: str) -> Commit:
        """현재 HEAD와 대상 브랜치 HEAD를 부모로 하는 merge commit을 만든다.
        현재 브랜치만 앞으로 옮기고, 대상 브랜치는 그대로 둔다."""
        self.require_init()

        if name not in self.branches:
            raise MiniGitError(f"Unknown branch: {name}")

        head = self.branches[self.current_branch]
        other = self.branches[name]

        if head is None or other is None:
            raise MiniGitError("Nothing to merge")

        if name == self.current_branch or head == other:
            raise MiniGitError("Already up to date")

        # 두 부모 모두 이미 있는 커밋이라 새 커밋에서 과거로만 이어져 순환(DAG 위반)이 생기지 않는다.
        # 첫 부모를 현재 쪽으로 두는 것은 실제 Git과 같다.
        return self._add_commit(f"Merge branch '{name}'", [head, other])

    def _add_commit(self, message: str, parents: list[str]) -> Commit:
        """커밋을 만들어 저장하고, 역색인을 갱신하고, 현재 브랜치를 새 커밋으로 옮긴다."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        new = Commit(
            hash=self._new_hash(message, timestamp),
            message=message,
            author=self.author,
            timestamp=timestamp,
            parents=parents,
            branch=self.current_branch,
        )

        self.commits[new.hash] = new
        self.index.add(new.hash, new.message, new.author)
        self.branches[self.current_branch] = new.hash

        return new

    def _new_hash(self, message: str, timestamp: str) -> str:
        """sha1 앞 6자리. 6자리로 줄이면 충돌할 수 있어서,
        이미 쓴 hash면 카운터를 올려 다시 만든다(세션 내 유일 보장)."""
        while True:
            self._counter += 1
            raw = f"{message}|{self.author}|{timestamp}|{self._counter}"
            candidate = hashlib.sha1(raw.encode()).hexdigest()[:6]

            if candidate not in self.commits:
                return candidate
