#include <queue>
#include <unordered_set>

#include "Graph.h"

using namespace std;

vector<string> topological_order(const CommitGraph& graph) {
    vector<string> res;
    unordered_map<string, int> indegree;
    unordered_map<string, vector<string>> edges;

    for (const auto& hash : graph.order) {
        const Commit& commit = graph.commits.at(hash);

        for (const auto& parent : commit.parents) {
            indegree[commit.hash]++;
            edges[parent].push_back(hash);
        }
    }

    // 위상정렬
    queue<string> q;

    for (const auto& hash : graph.order) {
        if (indegree[hash]) continue;
        q.push(hash);
    }

    while (!q.empty()) {
        string now = q.front();
        q.pop();
        res.push_back(now);

        for (const auto& next : edges[now]) {
            indegree[next]--;
            if (indegree[next]) continue;
            q.push(next);
        }
    }

    return res;
}

vector<string> ancestors(const CommitGraph& graph, const string& start) {
    vector<string> res;
    queue<string> q;
    unordered_set<string> visited;

    q.push(start);
    visited.insert(start);

    while (!q.empty()) {
        string now = q.front();
        q.pop();

        for (const auto& parent : graph.commits.at(now).parents) {
            if (visited.find(parent) != visited.end()) continue;

            visited.insert(parent);
            res.push_back(parent);
            q.push(parent);
        }
    }

    return res;
}
