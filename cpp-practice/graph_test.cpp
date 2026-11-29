#include <cstdio>
#include <string>
#include <vector>

#include "Graph.h"

using namespace std;

/* 커밋 하나를 저장소에 넣는다. 생성 순서(order)도 함께 남긴다. */
static void add(CommitGraph& g, const string& hash, const vector<string>& parents) {
    g.commits[hash] = Commit{hash, "msg " + hash, parents};
    g.order.push_back(hash);
}

/* hash 목록을 [a, b, c] 형식으로 출력한다. */
static void print_list(const vector<string>& list) {
    printf("[");
    for (size_t i = 0; i < list.size(); i++) {
        printf(i == 0 ? "%s" : ", %s", list[i].c_str());
    }
    printf("]");
}

/* 실습 확인용 main. 각 줄의 (기대: ...)와 출력이 같은지 확인한다. */
int main(void) {
    printf("== 분기 그래프 (demo2와 같은 모양) ==\n");
    // c1 ─┬─ c2 (feature)
    //     └─ c3 ── c4 (main)
    CommitGraph g;
    add(g, "c1", {});
    add(g, "c2", {"c1"});
    add(g, "c3", {"c1"});
    add(g, "c4", {"c3"});
    printf("log          -> "); print_list(topological_order(g)); printf("  (기대: [c1, c2, c3, c4])\n");
    printf("ancestors c4 -> "); print_list(ancestors(g, "c4")); printf("  (기대: [c3, c1])  c2는 조상 아님\n");
    printf("ancestors c2 -> "); print_list(ancestors(g, "c2")); printf("  (기대: [c1])\n");
    printf("ancestors c1 -> "); print_list(ancestors(g, "c1")); printf("  (기대: [])  루트\n");

    printf("\n== 생성 순서와 다른 FIFO 순서 ==\n");
    // a ─┬─ b ── c (main)
    //    └─ d     (c 다음에 만든 다른 브랜치)
    CommitGraph f;
    add(f, "a", {});
    add(f, "b", {"a"});
    add(f, "c", {"b"});
    add(f, "d", {"a"});
    printf("log          -> "); print_list(topological_order(f)); printf("  (기대: [a, b, d, c])  생성 순 a,b,c,d가 아님\n");

    printf("\n== merge 다이아몬드 (부모 2개) ==\n");
    // a ─┬─ b ─┬─ m
    //    └─ c ─┘
    CommitGraph m;
    add(m, "a", {});
    add(m, "b", {"a"});
    add(m, "c", {"a"});
    add(m, "m", {"b", "c"});
    printf("log          -> "); print_list(topological_order(m)); printf("  (기대: [a, b, c, m])  m은 부모 둘 다 나온 뒤\n");
    printf("ancestors m  -> "); print_list(ancestors(m, "m")); printf("  (기대: [b, c, a])  a는 두 길로 닿아도 한 번\n");

    printf("\n== 루트 2개 (서로 연결 안 됨) ==\n");
    CommitGraph r;
    add(r, "x", {});
    add(r, "y", {});
    add(r, "x2", {"x"});
    printf("log          -> "); print_list(topological_order(r)); printf("  (기대: [x, y, x2])\n");
    printf("ancestors x2 -> "); print_list(ancestors(r, "x2")); printf("  (기대: [x])  y는 닿지 않음\n");

    printf("\n== 빈 그래프 ==\n");
    CommitGraph e;
    printf("log          -> "); print_list(topological_order(e)); printf("  (기대: [])\n");

    return 0;
}
