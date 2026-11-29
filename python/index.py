"""커밋 검색용 역색인(Inverted Index).

키워드(또는 작성자) -> 커밋 hash 목록을 미리 만들어 두어, 검색할 때
모든 커밋을 순회하지 않고 dict 조회 한 번으로 후보를 가져온다.

- 순회 검색: 커밋 N개의 메시지(길이 L)를 모두 훑으므로 O(N·L)
- 역색인 검색: dict 조회 평균 O(1) + 결과 k개를 꺼내는 O(k)
- 대가: COMMIT마다 메시지 토큰 수만큼 색인을 갱신하는 비용과 그만큼의 메모리
"""


class InvertedIndex:
    """keyword -> hash 목록, author -> hash 목록 두 가지 색인."""

    def __init__(self) -> None:
        # 값 목록은 커밋 생성 순서를 유지한다(검색 결과도 생성 순서로 나온다).
        self.keyword: dict[str, list[str]] = {}
        self.author: dict[str, list[str]] = {}

    def add(self, commit_hash: str, message: str, author: str) -> None:
        """새 커밋을 두 색인에 넣는다. 키는 lower로 정규화한다.
        Commit 대신 값만 받는 이유: repository.py가 이 모듈을 import하므로
        여기서 Commit을 import하면 순환 import가 된다."""
        for token in message.split():
            _append(self.keyword, token.lower(), commit_hash)

        _append(self.author, author.lower(), commit_hash)

    def search_keyword(self, query: str) -> list[str]:
        """질의의 모든 단어를 포함한 커밋 hash 목록(AND, 토큰 정확 일치)."""
        tokens = [t.lower() for t in query.split()]

        if not tokens:
            return []

        # 첫 단어 목록을 후보로 삼고, 나머지 단어는 set으로 바꿔 O(1)로 포함 여부를 본다.
        candidates = self.keyword.get(tokens[0], [])
        others = [set(self.keyword.get(t, [])) for t in tokens[1:]]

        result = []
        for h in candidates:
            if all(h in s for s in others):
                result.append(h)

        return result

    def search_author(self, name: str) -> list[str]:
        """해당 작성자의 커밋 hash 목록. 색인 원본을 밖에서 못 바꾸게 복사해 돌려준다."""
        return list(self.author.get(name.lower(), []))


def _append(table: dict[str, list[str]], key: str, commit_hash: str) -> None:
    """table[key] 목록에 hash를 추가한다.
    한 메시지에 같은 단어가 두 번 나올 수 있는데, 커밋은 생성 순서대로 들어오므로
    마지막 원소만 확인하면 중복을 O(1)로 막을 수 있다."""
    hashes = table.setdefault(key, [])

    if hashes and hashes[-1] == commit_hash:
        return

    hashes.append(commit_hash)
