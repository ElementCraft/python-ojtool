import random
import unittest
from collections import deque

import ojtool
from ojtool import BinaryTree, Graph, Matrix, Seq, Tree, rand


class SeqTest(unittest.TestCase):
    def test_one_arg_and_two_arg(self):
        self.assertEqual(Seq(lambda i: i * i).getrange(0, 3), [0, 1, 4, 9])
        fib = Seq(lambda i, get: get(i - 1) + get(i - 2), [1, 1])
        self.assertEqual(fib.get(10), 89)
        self.assertEqual(fib.getrange(0, 5), [1, 1, 2, 3, 5, 8])

    def test_class_methods(self):
        self.assertEqual(Seq.arithmetic(2, 3).take(4), [2, 5, 8, 11])
        self.assertEqual(Seq.geometric(1, 2).take(4), [1, 2, 4, 8])
        self.assertEqual(Seq.fibonacci(0, 1).get(10), 55)
        self.assertEqual(Seq.from_list([5, 6, 7]).get(2), 7)

    def test_slice(self):
        seq = Seq(lambda i: i)
        self.assertEqual(seq[2:6], [2, 3, 4, 5])
        with self.assertRaises(ValueError):
            _ = seq[2:]


class MatrixTest(unittest.TestCase):
    def test_matrix(self):
        m = Matrix.random(2, 3, 1, 9, rng=random.Random(1))
        self.assertEqual(m.n, 2)
        self.assertEqual(m.m, 3)
        self.assertEqual(len(m.flatten()), 6)
        self.assertEqual(m.transpose().n, 3)
        self.assertEqual(m.transpose().m, 2)

    def test_symmetric(self):
        m = Matrix.symmetric(4, 1, 9, rng=random.Random(2))
        self.assertEqual(m, m.transpose())
        self.assertEqual(Matrix.identity(3).flatten(), [1, 0, 0, 0, 1, 0, 0, 0, 1])


class GraphTest(unittest.TestCase):
    def test_random_undirected(self):
        g = Graph.random(30, 60, connected=True, rng=random.Random(1))
        self.assertEqual(len(g.edges), 60)
        self.assertTrue(g.connected)
        self.assertEqual(len(set(g.edges)), 60)
        for u, v in g.edges:
            self.assertNotEqual(u, v)
        self.assertEqual(len(g.adjacency()), 30)
        self.assertEqual(len(g.adjacency(pad=True)), 31)
        self.assertEqual(g.adjacency(pad=True)[0], [])

    def test_random_directed_connected(self):
        g = Graph.random(20, 40, directed=True, connected=True, rng=random.Random(2))
        self.assertEqual(len(g.edges), 40)
        # 有向连通模式保证根节点可达所有节点
        seen = {1}
        queue = deque([1])
        while queue:
            u = queue.popleft()
            for v in g.neighbors(u):
                if v not in seen:
                    seen.add(v)
                    queue.append(v)
        self.assertEqual(len(seen), 20)

    def test_weighted(self):
        g = Graph.random(10, 15, weighted=True, weight_range=(3, 3), rng=random.Random(3))
        self.assertTrue(all(len(edge) == 3 and edge[2] == 3 for edge in g.edges))

    def test_dag(self):
        g = Graph.random_dag(30, 100, rng=random.Random(4))
        self.assertEqual(len(g.edges), 100)
        indegree = [0] * (g.n + 1)
        adjacency = [[] for _ in range(g.n + 1)]
        for u, v in g.edges:
            adjacency[u].append(v)
            indegree[v] += 1
        queue = deque([i for i in range(1, g.n + 1) if indegree[i] == 0])
        visited = 0
        while queue:
            u = queue.popleft()
            visited += 1
            for v in adjacency[u]:
                indegree[v] -= 1
                if indegree[v] == 0:
                    queue.append(v)
        self.assertEqual(visited, g.n)

    def test_bipartite(self):
        g = Graph.random_bipartite(10, 20, 50, rng=random.Random(5))
        self.assertEqual(len(g.edges), 50)
        for u, v in g.edges:
            self.assertTrue((u <= 10 < v) or (v <= 10 < u))

    def test_empty(self):
        g = Graph.random(0, 0)
        self.assertEqual(g.n, 0)
        self.assertEqual(g.edges, [])

    def test_base_zero(self):
        g = Graph.random(10, 12, base=0, rng=random.Random(6))
        self.assertTrue(all(0 <= u < 10 and 0 <= v < 10 for u, v in g.edges))


class TreeTest(unittest.TestCase):
    def test_kinds(self):
        for kind in ("random", "chain", "star", "binary"):
            tree = Tree.random(50, kind, rng=random.Random(7))
            self.assertEqual(len(tree.edges), 49)
            self.assertTrue(tree.is_tree)
            self.assertEqual(tree.preorder()[0], 1)
            self.assertEqual(len(tree.level_order()), 50)
            self.assertEqual(len(tree.postorder()), 50)
            self.assertEqual(len(tree.parent_array()), 51)

    def test_from_parents(self):
        tree = Tree.from_parents([1, 1, 2, 3])
        self.assertEqual(tree.edges, [(1, 2), (1, 3), (2, 4), (3, 5)])
        self.assertTrue(tree.is_tree)

    def test_weighted(self):
        tree = Tree.chain(5, weighted=True, weight_range=(2, 2), rng=random.Random(8))
        self.assertTrue(all(edge[2] == 2 for edge in tree.edges))

    def test_height_chain(self):
        tree = Tree.chain(2000)
        self.assertEqual(tree.height(), 1999)

    def test_empty(self):
        tree = Tree.random(0)
        self.assertEqual(tree.height(), 0)
        self.assertEqual(tree.parent_array(), [0])
        self.assertEqual(tree.preorder(), [])
        self.assertEqual(tree.postorder(), [])


class BinaryTreeTest(unittest.TestCase):
    def test_complete(self):
        tree = BinaryTree.complete(10)
        self.assertEqual(tree.left_array(), [0, 2, 4, 6, 8, 10, 0, 0, 0, 0, 0])
        self.assertEqual(tree.right_array(), [0, 3, 5, 7, 9, 0, 0, 0, 0, 0, 0])
        self.assertEqual(len(tree.preorder()), 10)
        self.assertEqual(len(tree.inorder()), 10)
        self.assertEqual(len(tree.postorder()), 10)
        self.assertEqual(tree.level_order(), list(range(1, 11)))
        self.assertEqual(tree.height(), 4)

    def test_chain(self):
        tree = BinaryTree.chain(1000)
        self.assertEqual(len(tree.preorder()), 1000)
        self.assertEqual(tree.height(), 1000)

    def test_random(self):
        tree = BinaryTree.random(100, rng=random.Random(9))
        self.assertEqual(len(tree.edges), 99)
        self.assertEqual(len(tree.preorder()), 100)
        self.assertEqual(len(tree.postorder()), 100)
        self.assertEqual(len(tree.parent_array()), 101)

    def test_base_zero(self):
        tree = BinaryTree.complete(3, base=0)
        self.assertEqual(tree.left_array(), [1, -1, -1])
        self.assertEqual(tree.parent_array(), [-1, 0, 0])


class RandomUtilsTest(unittest.TestCase):
    def setUp(self):
        rand.seed(2025)

    def test_basic(self):
        for _ in range(100):
            self.assertTrue(1 <= rand.int(1, 3) <= 3)
            self.assertTrue(1 <= rand.int(3, 1) <= 3)
            self.assertTrue(0.0 <= rand.float(0, 1) <= 1.0)
        self.assertIsInstance(rand.bool(), bool)
        self.assertIn(rand.choice([1, 2, 3]), (1, 2, 3))
        self.assertEqual(len(rand.choices([1, 2], 3)), 3)
        self.assertEqual(sorted(rand.shuffle([1, 2, 3])), [1, 2, 3])

    def test_ints(self):
        values = rand.ints(10, 1, 10, unique=True, sorted=True)
        self.assertEqual(values, sorted(set(values)))
        self.assertTrue(all(1 <= v <= 10 for v in values))
        with self.assertRaises(ValueError):
            rand.ints(11, 1, 10, unique=True)
        self.assertEqual(rand.permutation(5)[0] in range(1, 6), True)
        self.assertEqual(sorted(rand.permutation(5)), [1, 2, 3, 4, 5])

    def test_strings_and_numbers(self):
        s = rand.string(20, "ab")
        self.assertEqual(len(s), 20)
        self.assertTrue(set(s) <= {"a", "b"})
        values = rand.strings(5, 3, unique=True)
        self.assertEqual(len(set(values)), 5)
        for _ in range(20):
            n = rand.number(5)
            self.assertEqual(len(str(n)), 5)
            self.assertEqual(len(str(rand.number(1, first_nonzero=False))), 1)

    def test_complex(self):
        m = rand.matrix(3, 4, 1, 9)
        self.assertEqual((m.n, m.m), (3, 4))
        g = rand.graph(10, 15, connected=True)
        self.assertEqual(len(g.edges), 15)
        t = rand.tree(10, "chain")
        self.assertEqual(len(t.edges), 9)
        b = rand.binary_tree(10, "complete")
        self.assertEqual(b.height(), 4)
        points = rand.points(5, 1, 3, 1, 3, unique=True)
        self.assertEqual(len(set(points)), 5)


if __name__ == "__main__":
    unittest.main()
