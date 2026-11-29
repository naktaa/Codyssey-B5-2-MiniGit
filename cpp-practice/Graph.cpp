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

vector<string> shortest_path(const CommitGraph& graph, const string& from, const string& to) {
    vector<string> res;
    unordered_map<string, int> dist;
    unordered_map<string, vector<string>> edges;

    for (const auto& hash : graph.order) {
        const Commit& commit = graph.commits.at(hash);

        for (const auto& parent : commit.parents) {
            edges[parent].push_back(hash);
            edges[hash].push_back(parent);
        }
    }

    // dist
    queue<string> q;
    q.push(to);
    dist[to]++;

    while (!q.empty()) {
        string now = q.front();
        q.pop();

        for (const string& next : edges[now]) {
            if (dist.find(next) != dist.end()) continue;
            dist[next] = dist[now] + 1;
            q.push(next);
        }
    }

    // 경로 없을경우 빈 목록
    if (dist.find(from) == dist.end()) return {};

    // from 부터 시작
    string now = from;
    res.push_back(now);

    while (now != to) {
        string hash = "";

        for (const string& next : edges[now]) {
            if (dist[now] != dist[next] + 1) continue;
            if (hash == "" || next < hash) hash = next;
        }

        now = hash;
        res.push_back(now);
    }

    return res;
}
