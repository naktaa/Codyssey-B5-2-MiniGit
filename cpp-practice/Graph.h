#ifndef GRAPH_H
#define GRAPH_H

#include <string>
#include <unordered_map>
#include <vector>

using namespace std;

// 커밋 노드. 그래프 알고리즘에 필요한 필드만 둔다(Python Commit의 author·timestamp·branch는 생략).
struct Commit {
    string hash;
    string message;
    vector<string> parents;  // 0개 이상(루트는 비어 있음). 자식 → 부모 방향
};

// 커밋 저장소. Python Repository.commits(dict)에 해당한다.
struct CommitGraph {
    unordered_map<string, Commit> commits;  // hash → Commit
    vector<string> order;                   // 생성 순서. unordered_map은 넣은 순서를 기억하지 않아서 따로 둔다
};

/*
 * LOG: 부모가 항상 자식보다 먼저 오는 hash 목록을 돌려준다(Kahn 위상 정렬).
 * 서로 독립인 커밋은 큐에 들어간 순서(FIFO). 커밋이 없으면 빈 목록.
 */
vector<string> topological_order(const CommitGraph& graph);

/*
 * ANCESTORS: start에서 parents를 따라 닿는 모든 조상 hash를 가까운 순으로 돌려준다(BFS).
 * 자기 자신은 빼고, 같은 조상은 한 번만 넣는다. 조상이 없으면 빈 목록.
 * start는 graph.commits에 있는 hash라고 가정한다(없는 hash 검사는 호출하는 쪽에서 함).
 */
vector<string> ancestors(const CommitGraph& graph, const string& start);

/*
 * PATH: 커밋-부모 연결을 무방향 간선으로 보고 from에서 to까지의 최단 경로(간선 수 최소)를 돌려준다.
 * 최단 경로가 여러 개면 hash를 앞에서부터 비교해 사전순으로 가장 작은 경로.
 * (hash 길이가 모두 같아서 "h1->h2->..." 문자열 비교와 결과가 같다.)
 * from == to면 [from], 경로가 없으면 빈 목록.
 * from·to는 graph.commits에 있는 hash라고 가정한다.
 */
vector<string> shortest_path(const CommitGraph& graph, const string& from, const string& to);

#endif
