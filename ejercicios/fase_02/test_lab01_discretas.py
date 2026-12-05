import math
import random
import unittest

from lab01_discretas import (
    es_tautologia, son_equivalentes, n_choose_k, triangulo_pascal,
    permutaciones_k, catalan, derangements, mcd, euclides_extendido,
    inverso_modular, criba_primos,
)


class TestLogica(unittest.TestCase):
    def test_tautologias(self):
        self.assertTrue(es_tautologia(lambda p: p or not p, 1))
        # De Morgan
        self.assertTrue(es_tautologia(
            lambda p, q: (not (p and q)) == ((not p) or (not q)), 2))
        # modus ponens: ((p -> q) and p) -> q
        self.assertTrue(es_tautologia(
            lambda p, q: (not (((not p) or q) and p)) or q, 2))

    def test_no_tautologias(self):
        self.assertFalse(es_tautologia(lambda p, q: p or q, 2))
        self.assertFalse(es_tautologia(lambda p: p and not p, 1))

    def test_cero_variables(self):
        self.assertTrue(es_tautologia(lambda: True, 0))
        self.assertFalse(es_tautologia(lambda: False, 0))

    def test_equivalencias(self):
        implica = lambda p, q: (not p) or q
        contrapositiva = lambda p, q: implica(not q, not p)
        self.assertTrue(son_equivalentes(implica, contrapositiva, 2))
        self.assertFalse(son_equivalentes(implica, lambda p, q: implica(q, p), 2))

    def test_equivalencia_tres_variables(self):
        distrib1 = lambda p, q, r: p and (q or r)
        distrib2 = lambda p, q, r: (p and q) or (p and r)
        self.assertTrue(son_equivalentes(distrib1, distrib2, 3))


class TestCombinatoria(unittest.TestCase):
    def test_n_choose_k_coincide_con_math_comb(self):
        for n in range(0, 40):
            for k in range(0, 45):
                with self.subTest(n=n, k=k):
                    self.assertEqual(n_choose_k(n, k), math.comb(n, k))

    def test_n_choose_k_grande(self):
        self.assertEqual(n_choose_k(52, 5), 2598960)
        self.assertEqual(n_choose_k(1000, 500), math.comb(1000, 500))

    def test_n_choose_k_invalido(self):
        for n, k in ((-1, 0), (3, -1)):
            with self.assertRaises(ValueError):
                n_choose_k(n, k)

    def test_pascal(self):
        self.assertEqual(triangulo_pascal(0), [])
        self.assertEqual(triangulo_pascal(1), [[1]])
        self.assertEqual(triangulo_pascal(5),
                         [[1], [1, 1], [1, 2, 1], [1, 3, 3, 1], [1, 4, 6, 4, 1]])
        with self.assertRaises(ValueError):
            triangulo_pascal(-1)

    def test_pascal_igual_a_binomiales(self):
        t = triangulo_pascal(30)
        for n, fila in enumerate(t):
            self.assertEqual(fila, [math.comb(n, k) for k in range(n + 1)])

    def test_permutaciones_k(self):
        self.assertEqual(permutaciones_k(5, 2), 20)
        self.assertEqual(permutaciones_k(4, 4), 24)
        self.assertEqual(permutaciones_k(4, 0), 1)
        self.assertEqual(permutaciones_k(3, 5), 0)
        for n in range(0, 12):
            for k in range(0, n + 1):
                self.assertEqual(permutaciones_k(n, k), math.perm(n, k))
        with self.assertRaises(ValueError):
            permutaciones_k(-1, 1)

    def test_catalan(self):
        self.assertEqual([catalan(i) for i in range(7)], [1, 1, 2, 5, 14, 42, 132])
        self.assertEqual(catalan(30), 3814986502092304)
        with self.assertRaises(ValueError):
            catalan(-1)

    def test_derangements(self):
        self.assertEqual([derangements(i) for i in range(7)], [1, 0, 1, 2, 9, 44, 265])
        # comprobación por fuerza bruta para n pequeño
        from itertools import permutations
        for n in range(1, 8):
            fuerza_bruta = sum(all(p[i] != i for i in range(n)) for p in permutations(range(n)))
            self.assertEqual(derangements(n), fuerza_bruta)
        with self.assertRaises(ValueError):
            derangements(-1)


class TestTeoriaDeNumeros(unittest.TestCase):
    def test_mcd(self):
        self.assertEqual(mcd(12, 18), 6)
        self.assertEqual(mcd(-12, 18), 6)
        self.assertEqual(mcd(0, 5), 5)
        self.assertEqual(mcd(7, 0), 7)
        self.assertEqual(mcd(0, 0), 0)
        self.assertEqual(mcd(17, 5), 1)

    def test_mcd_aleatorio(self):
        rnd = random.Random(1)
        for _ in range(300):
            a, b = rnd.randint(-10**9, 10**9), rnd.randint(-10**9, 10**9)
            self.assertEqual(mcd(a, b), math.gcd(a, b))

    def test_mcd_es_iterativo_y_rapido(self):
        a, b = 2 ** 4000 + 1, 2 ** 3999 + 7     # sería recursión profunda si fuera lento
        self.assertEqual(mcd(a, b), math.gcd(a, b))

    def test_euclides_extendido(self):
        rnd = random.Random(2)
        casos = [(240, 46), (0, 5), (5, 0), (0, 0), (1, 1), (17, 5)]
        casos += [(rnd.randint(0, 10**6), rnd.randint(0, 10**6)) for _ in range(200)]
        for a, b in casos:
            with self.subTest(a=a, b=b):
                g, x, y = euclides_extendido(a, b)
                self.assertEqual(g, math.gcd(a, b))
                self.assertEqual(a * x + b * y, g)

    def test_euclides_extendido_negativos(self):
        with self.assertRaises(ValueError):
            euclides_extendido(-1, 3)

    def test_inverso_modular(self):
        self.assertEqual(inverso_modular(3, 11), 4)
        for m in (7, 13, 101, 1000003):
            for a in (1, 2, 3, 5, 10, m - 1, m + 4):
                x = inverso_modular(a, m)
                self.assertTrue(0 <= x < m)
                self.assertEqual((a * x) % m, 1)

    def test_inverso_modular_inexistente(self):
        with self.assertRaises(ValueError):
            inverso_modular(4, 8)
        with self.assertRaises(ValueError):
            inverso_modular(3, 1)

    def test_criba(self):
        self.assertEqual(criba_primos(20), [2, 3, 5, 7, 11, 13, 17, 19])
        self.assertEqual(criba_primos(1), [])
        self.assertEqual(criba_primos(0), [])
        self.assertEqual(criba_primos(2), [2])
        self.assertEqual(len(criba_primos(100)), 25)
        self.assertEqual(len(criba_primos(10 ** 6)), 78498)


if __name__ == "__main__":
    unittest.main()
