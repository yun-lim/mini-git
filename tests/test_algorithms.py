"""정렬/그래프/역색인 알고리즘 단위 테스트."""

import random
import unittest
from collections import Counter

from minigit import graph
from minigit.index import InvertedIndex, tokenize
from minigit.sorting import merge_sort


class MergeSortTest(unittest.TestCase):
    def test_sorts_random_numbers(self):
        rng = random.Random(42)
        data = [rng.randint(-1000, 1000) for _ in range(500)]
        result = merge_sort(data, key=lambda x: x)
        self.assertEqual(Counter(result), Counter(data))
        for left, right in zip(result, result[1:]):
            self.assertLessEqual(left, right)

    def test_handles_empty_and_single(self):
        self.assertEqual(merge_sort([], key=lambda x: x), [])
        self.assertEqual(merge_sort([7], key=lambda x: x), [7])

    def test_is_stable_for_equal_keys(self):
        records = [("bob", 1), ("alice", 2), ("bob", 3), ("alice", 4)]
        result = merge_sort(records, key=lambda r: r[0])
        self.assertEqual(result, [("alice", 2), ("alice", 4), ("bob", 1), ("bob", 3)])

    def test_does_not_mutate_input(self):
        data = [3, 1, 2]
        merge_sort(data, key=lambda x: x)
        self.assertEqual(data, [3, 1, 2])


class GraphTest(unittest.TestCase):
    """다이아몬드 DAG: r -> {b, a} -> m (m은 부모가 2개)."""

    def setUp(self):
        self.parents = {"r": [], "b": ["r"], "a": ["r"], "m": ["b", "a"], "x": []}
        self.children = {"r": ["b", "a"], "b": ["m"], "a": ["m"], "m": [], "x": []}

    def undirected(self, node):
        return self.parents[node] + self.children[node]

    def test_topological_order_puts_parents_first(self):
        order = graph.topological_order(["r", "b", "a", "m", "x"], self.parents.get, self.children.get)
        position = {node: i for i, node in enumerate(order)}
        for child, parents in self.parents.items():
            for parent in parents:
                self.assertLess(position[parent], position[child])

    def test_topological_order_detects_cycle(self):
        parents = {"p": ["q"], "q": ["p"]}
        with self.assertRaises(ValueError):
            graph.topological_order(["p", "q"], parents.get, parents.get)

    def test_ancestors_visit_each_once_in_merge(self):
        order = graph.bfs_order("m", self.parents.get)
        self.assertEqual(order, ["m", "b", "a", "r"])

    def test_shortest_path_picks_lexicographically_smallest(self):
        # m -> r 최단 경로는 m-a-r, m-b-r 두 개 → 사전순으로 m->a->r
        self.assertEqual(graph.shortest_path("m", "r", self.undirected), ["m", "a", "r"])

    def test_shortest_path_uses_undirected_edges(self):
        # a와 b는 형제: 부모 방향만으로는 못 가지만 무방향이면 a-r-b 또는 a-m-b
        self.assertEqual(graph.shortest_path("a", "b", self.undirected), ["a", "m", "b"])

    def test_shortest_path_none_when_disconnected(self):
        self.assertIsNone(graph.shortest_path("m", "x", self.undirected))

    def test_shortest_path_to_self(self):
        self.assertEqual(graph.shortest_path("a", "a", self.undirected), ["a"])


class InvertedIndexTest(unittest.TestCase):
    def test_tokenize_lowercases_and_splits(self):
        self.assertEqual(tokenize("Add LOGIN feature, login!"), ["add", "login", "feature"])

    def test_keyword_and_author_lookup(self):
        index = InvertedIndex()
        index.add("h1", "Add login feature", "Alice")
        index.add("h2", "Fix login bug", "Bob")
        index.add("h3", "Add payment", "alice")
        self.assertEqual(index.search_keyword("LOGIN"), ["h1", "h2"])
        self.assertEqual(index.search_keyword("add login"), ["h1"])
        self.assertEqual(index.search_keyword("nothing"), [])
        self.assertEqual(index.search_author("ALICE"), ["h1", "h3"])


if __name__ == "__main__":
    unittest.main()
