"""커밋 그래프 탐색 알고리즘.

모든 함수는 "노드 -> 이웃 노드 목록"을 돌려주는 함수(neighbors)를 인자로 받는다.
간선 정의(부모 방향 / 무방향)를 바꾸고 싶으면 neighbors만 바꿔 넘기면 되므로
LOG, PATH, ANCESTORS가 같은 탐색 코드를 재사용한다.
"""

from collections import deque
from typing import Callable, Hashable, Iterable, Optional

Neighbors = Callable[[str], Iterable[str]]


def bfs_order(start: str, neighbors: Neighbors) -> list[str]:
    """start에서 BFS로 도달 가능한 노드를 방문 순서대로 돌려준다 (start 포함).

    각 노드는 visited 집합으로 한 번만 방문하므로 O(V + E).
    부모가 여러 개인 merge 구조에서도 조상이 중복 출력되지 않는다.
    """
    visited = {start}
    order = [start]
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for nxt in neighbors(node):
            if nxt not in visited:
                visited.add(nxt)
                order.append(nxt)
                queue.append(nxt)
    return order


def bfs_distances(start: str, neighbors: Neighbors) -> dict[str, int]:
    """start에서 각 노드까지의 최소 간선 수를 BFS로 구한다."""
    dist = {start: 0}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for nxt in neighbors(node):
            if nxt not in dist:
                dist[nxt] = dist[node] + 1
                queue.append(nxt)
    return dist


def shortest_path(source: str, target: str, neighbors: Neighbors) -> Optional[list[str]]:
    """source → target 최단 경로(간선 수 최소) 중 사전순으로 가장 작은 경로를 돌려준다.

    1) target에서 BFS를 돌려 모든 노드의 "target까지 거리"를 구한다.
    2) source부터 한 걸음씩, 거리가 정확히 1 줄어드는 이웃 중 가장 작은 hash를 고른다.
    hash 길이가 모두 같으므로 "h1->h2->..." 문자열의 사전순 비교는 앞 노드부터
    hash를 비교하는 것과 같고, 따라서 매 단계 최소 hash를 고르는 그리디가 정답이다.
    경로가 없으면 None.
    """
    dist_to_target = bfs_distances(target, neighbors)
    if source not in dist_to_target:
        return None
    path = [source]
    current = source
    while current != target:
        candidates = [n for n in neighbors(current) if dist_to_target.get(n) == dist_to_target[current] - 1]
        current = _min_value(candidates)
        path.append(current)
    return path


def topological_order(nodes: Iterable[str], parents: Neighbors, children: Neighbors) -> list[str]:
    """Kahn 알고리즘으로 "부모가 항상 자식보다 먼저" 나오는 순서를 만든다.

    진입 차수 = 부모 수. 부모가 모두 출력된(진입 차수 0) 커밋만 큐에 넣는다.
    nodes를 생성 순서로 넘기면 같은 조건의 커밋끼리는 생성 순서가 유지된다.
    출력 개수가 노드 수보다 적으면 사이클이 있다는 뜻이므로 ValueError.
    """
    node_list = list(nodes)
    in_degree = {node: len(list(parents(node))) for node in node_list}
    queue = deque(node for node in node_list if in_degree[node] == 0)
    order = []
    while queue:
        node = queue.popleft()
        order.append(node)
        for child in children(node):
            in_degree[child] -= 1
            if in_degree[child] == 0:
                queue.append(child)
    if len(order) != len(node_list):
        raise ValueError("Cycle detected: commit graph is not a DAG")
    return order


def _min_value(values: list[Hashable]):
    """리스트의 최솟값을 선형 탐색으로 찾는다 (정렬 API 미사용)."""
    smallest = values[0]
    for value in values[1:]:
        if value < smallest:
            smallest = value
    return smallest
