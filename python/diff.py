"""DIFF 알고리즘: 두 줄 목록을 LCS(최장 공통 부분 수열)로 비교한다. 파일 I/O는 하지 않는다."""


def diff_lines(a: list[str], b: list[str]) -> list[tuple[str, str]]:
    """a(이전)와 b(이후)를 줄 단위로 비교해 (접두어, 줄) 목록을 원래 순서대로 돌려준다.

    접두어: " " 공통, "-" a에만 있음(삭제), "+" b에만 있음(추가).
    공통 줄 수가 최대(LCS)가 되도록 고른다. 시간·공간 O(n*m).
    """
    n, m = len(a), len(b)

    # dp[i][j] = a[i:]와 b[j:]의 LCS 길이(뒤에서부터 채움).
    # 뒤에서부터 채우면 아래 따라가기를 앞에서부터 할 수 있어, 결과를 뒤집지 않고 원래 순서대로 쌓는다.
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            if a[i] == b[j]:
                dp[i][j] = dp[i + 1][j + 1] + 1
            else:
                dp[i][j] = max(dp[i + 1][j], dp[i][j + 1])

    result = []
    i = j = 0

    while i < n and j < m:
        if a[i] == b[j]:
            result.append((" ", a[i]))
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            # 동률이면 삭제를 먼저 내서 바뀐 줄이 "- 옛 줄" 다음 "+ 새 줄" 순서로 나온다.
            result.append(("-", a[i]))
            i += 1
        else:
            result.append(("+", b[j]))
            j += 1

    # 한쪽이 끝나면 남은 줄은 모두 삭제 또는 추가
    for line in a[i:]:
        result.append(("-", line))
    for line in b[j:]:
        result.append(("+", line))

    return result
