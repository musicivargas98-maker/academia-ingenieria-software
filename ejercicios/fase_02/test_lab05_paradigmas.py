import itertools
import random
import time
import unittest
from collections import Counter

from lab05_paradigmas import (
    n_reinas, generar_parentesis, subconjunto_suma, max_actividades, mochila,
    lcs, distancia_edicion, min_monedas, lis, caminos_grid,
)


class TestBacktracking(unittest.TestCase):
    def test_n_reinas(self):
        self.assertEqual([n_reinas(n) for n in range(1, 9)], [1, 0, 0, 2, 10, 4, 40, 92])
        with self.assertRaises(ValueError):
            n_reinas(0)

    def test_n_reinas_9_rapido(self):
        t0 = time.perf_counter()
        self.assertEqual(n_reinas(9), 352)
        self.assertLess(time.perf_counter() - t0, 5.0)

    def test_parentesis(self):
        self.assertEqual(generar_parentesis(0), [""])
        self.assertEqual(generar_parentesis(1), ["()"])
        self.assertEqual(generar_parentesis(2), ["(())", "()()"])
        self.assertEqual(generar_parentesis(3),
                         ["((()))", "(()())", "(())()", "()(())", "()()()"])
        self.assertEqual([len(generar_parentesis(n)) for n in range(8)],
                         [1, 1, 2, 5, 14, 42, 132, 429])
        with self.assertRaises(ValueError):
            generar_parentesis(-1)

    def test_subconjunto_suma_existe(self):
        items = [3, 34, 4, 12, 5, 2]
        r = subconjunto_suma(items, 9)
        self.assertIsNotNone(r)
        self.assertEqual(sum(r), 9)
        self.assertFalse(Counter(r) - Counter(items), "usa elementos que no existen")

    def test_subconjunto_suma_casos(self):
        self.assertEqual(subconjunto_suma([1, 2], 0), [])
        self.assertIsNone(subconjunto_suma([1, 2], 4))
        self.assertIsNone(subconjunto_suma([], 3))
        r = subconjunto_suma([5, 5], 10)
        self.assertEqual(sorted(r), [5, 5])
        self.assertIsNone(subconjunto_suma([5], 10))      # no reutilizar

    def test_subconjunto_suma_aleatorio_vs_fuerza_bruta(self):
        rnd = random.Random(30)
        for _ in range(150):
            items = [rnd.randint(1, 12) for _ in range(rnd.randint(0, 9))]
            objetivo = rnd.randint(0, 40)
            existe = any(sum(c) == objetivo for r in range(len(items) + 1)
                         for c in itertools.combinations(items, r))
            res = subconjunto_suma(items, objetivo)
            self.assertEqual(res is not None, existe, (items, objetivo))
            if res is not None:
                self.assertEqual(sum(res), objetivo)
                self.assertFalse(Counter(res) - Counter(items))

    def test_subconjunto_suma_poda(self):
        items = [10] * 28 + [1]
        t0 = time.perf_counter()
        self.assertIsNone(subconjunto_suma(items, 5))     # imposible: necesita poda
        self.assertLess(time.perf_counter() - t0, 3.0)


class TestGreedy(unittest.TestCase):
    def test_actividades(self):
        self.assertEqual(max_actividades([(1, 3), (2, 4), (3, 5)]), 2)
        self.assertEqual(max_actividades([]), 0)
        self.assertEqual(max_actividades([(1, 10), (2, 3), (4, 5), (6, 7)]), 3)
        self.assertEqual(max_actividades([(1, 2), (2, 3), (3, 4)]), 3)   # tocan extremos
        self.assertEqual(max_actividades([(1, 5), (1, 5), (1, 5)]), 1)

    def test_vs_fuerza_bruta(self):
        rnd = random.Random(31)
        for _ in range(100):
            iv = []
            for _ in range(rnd.randint(0, 9)):
                a = rnd.randint(0, 15)
                iv.append((a, a + rnd.randint(1, 6)))
            mejor = 0
            for r in range(len(iv) + 1):
                for c in itertools.combinations(iv, r):
                    ordenados = sorted(c, key=lambda t: t[1])
                    if all(ordenados[i][1] <= ordenados[i + 1][0] for i in range(len(ordenados) - 1)):
                        mejor = max(mejor, r)
            self.assertEqual(max_actividades(iv), mejor, iv)


class TestProgramacionDinamica(unittest.TestCase):
    def test_mochila(self):
        self.assertEqual(mochila([1, 3, 4, 5], [1, 4, 5, 7], 7), 9)
        self.assertEqual(mochila([], [], 10), 0)
        self.assertEqual(mochila([5], [10], 4), 0)
        self.assertEqual(mochila([5], [10], 5), 10)
        self.assertEqual(mochila([2, 2], [3, 3], 3), 3)       # 0/1: cada objeto una vez
        with self.assertRaises(ValueError):
            mochila([1], [1, 2], 5)

    def test_mochila_vs_fuerza_bruta(self):
        rnd = random.Random(32)
        for _ in range(100):
            n = rnd.randint(0, 9)
            w = [rnd.randint(1, 10) for _ in range(n)]
            v = [rnd.randint(0, 20) for _ in range(n)]
            cap = rnd.randint(0, 30)
            mejor = 0
            for mascara in range(1 << n):
                pw = sum(w[i] for i in range(n) if mascara >> i & 1)
                if pw <= cap:
                    mejor = max(mejor, sum(v[i] for i in range(n) if mascara >> i & 1))
            self.assertEqual(mochila(w, v, cap), mejor)

    def test_mochila_grande(self):
        rnd = random.Random(33)
        w = [rnd.randint(1, 50) for _ in range(200)]
        v = [rnd.randint(1, 100) for _ in range(200)]
        t0 = time.perf_counter()
        r = mochila(w, v, 2000)
        self.assertGreater(r, 0)
        self.assertLess(time.perf_counter() - t0, 3.0)

    def test_lcs(self):
        self.assertEqual(lcs("ABCBDAB", "BDCABA"), 4)
        self.assertEqual(lcs("", "abc"), 0)
        self.assertEqual(lcs("abc", "abc"), 3)
        self.assertEqual(lcs("abc", "def"), 0)
        self.assertEqual(lcs("AGGTAB", "GXTXAYB"), 4 - 0)

    def test_lcs_grande(self):
        a, b = "ab" * 1000, "ba" * 1000
        t0 = time.perf_counter()
        self.assertEqual(lcs(a, b), 1999)
        self.assertLess(time.perf_counter() - t0, 5.0)

    def test_edicion(self):
        self.assertEqual(distancia_edicion("kitten", "sitting"), 3)
        self.assertEqual(distancia_edicion("", "abc"), 3)
        self.assertEqual(distancia_edicion("abc", ""), 3)
        self.assertEqual(distancia_edicion("abc", "abc"), 0)
        self.assertEqual(distancia_edicion("intention", "execution"), 5)
        self.assertEqual(distancia_edicion("a", "b"), 1)

    def test_edicion_simetrica_y_triangular(self):
        rnd = random.Random(34)
        pal = ["".join(rnd.choice("abc") for _ in range(rnd.randint(0, 8))) for _ in range(30)]
        for a in pal:
            for b in pal[:10]:
                self.assertEqual(distancia_edicion(a, b), distancia_edicion(b, a))
                self.assertGreaterEqual(distancia_edicion(a, b), abs(len(a) - len(b)))

    def test_monedas(self):
        self.assertEqual(min_monedas([1, 3, 4], 6), 2)       # greedy daría 3
        self.assertEqual(min_monedas([2], 3), -1)
        self.assertEqual(min_monedas([1, 2, 5], 11), 3)
        self.assertEqual(min_monedas([5], 0), 0)
        self.assertEqual(min_monedas([], 0), 0)
        self.assertEqual(min_monedas([], 5), -1)

    def test_monedas_grande(self):
        t0 = time.perf_counter()
        self.assertEqual(min_monedas([186, 419, 83, 408], 6249), 20)
        self.assertLess(time.perf_counter() - t0, 3.0)

    def test_lis(self):
        self.assertEqual(lis([10, 9, 2, 5, 3, 7, 101, 18]), 4)
        self.assertEqual(lis([]), 0)
        self.assertEqual(lis([5]), 1)
        self.assertEqual(lis([7, 7, 7]), 1)                  # estrictamente creciente
        self.assertEqual(lis([1, 2, 3, 4]), 4)
        self.assertEqual(lis([4, 3, 2, 1]), 1)

    def test_lis_vs_cuadratico_y_rendimiento(self):
        rnd = random.Random(35)
        xs = [rnd.randint(0, 100) for _ in range(300)]
        dp = [1] * len(xs)
        for i in range(len(xs)):
            for j in range(i):
                if xs[j] < xs[i]:
                    dp[i] = max(dp[i], dp[j] + 1)
        self.assertEqual(lis(xs), max(dp))
        grande = list(range(200000))
        t0 = time.perf_counter()
        self.assertEqual(lis(grande), 200000)
        self.assertLess(time.perf_counter() - t0, 2.0, "debe ser O(n log n)")

    def test_caminos(self):
        self.assertEqual(caminos_grid(3, 3), 6)
        self.assertEqual(caminos_grid(1, 1), 1)
        self.assertEqual(caminos_grid(3, 3, {(1, 1)}), 2)
        self.assertEqual(caminos_grid(2, 2, {(0, 0)}), 0)
        self.assertEqual(caminos_grid(2, 2, {(1, 1)}), 0)
        self.assertEqual(caminos_grid(1, 5), 1)
        self.assertEqual(caminos_grid(18, 18), 2333606220)

    def test_caminos_grande(self):
        t0 = time.perf_counter()
        r = caminos_grid(300, 300, {(5, 5)})
        self.assertGreater(r, 0)
        self.assertLess(time.perf_counter() - t0, 3.0)


if __name__ == "__main__":
    unittest.main()
