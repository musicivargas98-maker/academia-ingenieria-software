import random
import time
import unittest
from bisect import bisect_left, bisect_right

from lab04_ordenamiento import (
    merge_sort, quick_sort, lower_bound, upper_bound, busqueda_binaria,
    contar_inversiones, k_esimo_menor, ordenar_por_conteo, raiz_entera,
    busqueda_en_rotado,
)


class TestMergeSort(unittest.TestCase):
    def test_casos_basicos(self):
        self.assertEqual(merge_sort([]), [])
        self.assertEqual(merge_sort([1]), [1])
        self.assertEqual(merge_sort([3, 1, 2]), [1, 2, 3])
        self.assertEqual(merge_sort([2, 2, 1, 1]), [1, 1, 2, 2])

    def test_no_modifica_y_devuelve_nueva(self):
        original = [5, 3, 1]
        r = merge_sort(original)
        self.assertEqual(original, [5, 3, 1])
        self.assertIsNot(r, original)
        solo = [1, 2]
        self.assertIsNot(merge_sort(solo), solo)

    def test_aleatorio(self):
        rnd = random.Random(20)
        for n in (0, 1, 2, 3, 10, 100, 1000):
            xs = [rnd.randint(-50, 50) for _ in range(n)]
            self.assertEqual(merge_sort(xs), sorted(xs))

    def test_estable(self):
        datos = [(1, "a"), (0, "b"), (1, "c"), (0, "d"), (1, "e")]

        class Clave:
            def __init__(self, t): self.t = t
            def __le__(self, o): return self.t[0] <= o.t[0]
            def __lt__(self, o): return self.t[0] < o.t[0]

        r = [c.t for c in merge_sort([Clave(t) for t in datos])]
        self.assertEqual(r, [(0, "b"), (0, "d"), (1, "a"), (1, "c"), (1, "e")])

    def test_rendimiento_peores_casos(self):
        for xs in (list(range(50000)), list(range(50000, 0, -1)), [7] * 50000):
            t0 = time.perf_counter()
            self.assertEqual(merge_sort(xs), sorted(xs))
            self.assertLess(time.perf_counter() - t0, 3.0)


class TestQuickSort(unittest.TestCase):
    def test_en_sitio(self):
        xs = [3, 1, 2]
        self.assertIsNone(quick_sort(xs))
        self.assertEqual(xs, [1, 2, 3])
        vacio = []
        quick_sort(vacio)
        self.assertEqual(vacio, [])

    def test_aleatorio(self):
        rnd = random.Random(21)
        for n in (1, 2, 5, 50, 500, 5000):
            xs = [rnd.randint(-100, 100) for _ in range(n)]
            esperado = sorted(xs)
            quick_sort(xs)
            self.assertEqual(xs, esperado)

    def test_casos_patologicos(self):
        for base in (list(range(5000)), list(range(5000, 0, -1)), [4] * 5000,
                     [1, 2] * 2500):
            xs = list(base)
            t0 = time.perf_counter()
            quick_sort(xs)
            self.assertEqual(xs, sorted(base))
            self.assertLess(time.perf_counter() - t0, 2.0)

    def test_grande(self):
        rnd = random.Random(22)
        xs = [rnd.random() for _ in range(100000)]
        esperado = sorted(xs)
        t0 = time.perf_counter()
        quick_sort(xs)
        self.assertEqual(xs, esperado)
        self.assertLess(time.perf_counter() - t0, 5.0)


class TestBusquedas(unittest.TestCase):
    def test_bounds_contra_bisect(self):
        rnd = random.Random(23)
        for _ in range(200):
            xs = sorted(rnd.randint(0, 20) for _ in range(rnd.randint(0, 30)))
            for x in range(-1, 23):
                self.assertEqual(lower_bound(xs, x), bisect_left(xs, x))
                self.assertEqual(upper_bound(xs, x), bisect_right(xs, x))

    def test_busqueda_primera_aparicion(self):
        xs = [1, 2, 2, 2, 3, 5, 5]
        self.assertEqual(busqueda_binaria(xs, 2), 1)
        self.assertEqual(busqueda_binaria(xs, 5), 5)
        self.assertEqual(busqueda_binaria(xs, 1), 0)
        self.assertEqual(busqueda_binaria(xs, 4), -1)
        self.assertEqual(busqueda_binaria(xs, 0), -1)
        self.assertEqual(busqueda_binaria(xs, 9), -1)
        self.assertEqual(busqueda_binaria([], 1), -1)

    def test_busqueda_grande(self):
        xs = list(range(0, 4_000_000, 2))
        t0 = time.perf_counter()
        for i in range(0, 4_000_000, 40_000):
            self.assertEqual(busqueda_binaria(xs, i), i // 2)
            self.assertEqual(busqueda_binaria(xs, i + 1), -1)
        self.assertLess(time.perf_counter() - t0, 1.0)

    def test_rotado(self):
        xs = [4, 5, 6, 7, 0, 1, 2]
        for i, x in enumerate(xs):
            self.assertEqual(busqueda_en_rotado(xs, x), i)
        self.assertEqual(busqueda_en_rotado(xs, 3), -1)
        self.assertEqual(busqueda_en_rotado([], 1), -1)
        self.assertEqual(busqueda_en_rotado([1], 1), 0)
        self.assertEqual(busqueda_en_rotado([2, 1], 1), 1)

    def test_rotado_todas_las_rotaciones(self):
        base = list(range(0, 40, 2))
        for r in range(len(base)):
            xs = base[r:] + base[:r]
            for i, x in enumerate(xs):
                self.assertEqual(busqueda_en_rotado(xs, x), i)
            self.assertEqual(busqueda_en_rotado(xs, 7), -1)

    def test_raiz_entera(self):
        for n in list(range(0, 2000)) + [10**12, 10**12 - 1, 2**64]:
            r = raiz_entera(n)
            self.assertTrue(r * r <= n < (r + 1) * (r + 1), n)
        self.assertEqual(raiz_entera(10**40 + 1), 10**20)
        with self.assertRaises(ValueError):
            raiz_entera(-1)


class TestOtros(unittest.TestCase):
    def test_inversiones(self):
        self.assertEqual(contar_inversiones([2, 4, 1, 3, 5]), 3)
        self.assertEqual(contar_inversiones([]), 0)
        self.assertEqual(contar_inversiones([1, 2, 3]), 0)
        self.assertEqual(contar_inversiones([3, 2, 1]), 3)
        self.assertEqual(contar_inversiones([2, 2, 2]), 0)

    def test_inversiones_vs_fuerza_bruta(self):
        rnd = random.Random(24)
        xs = [rnd.randint(0, 40) for _ in range(300)]
        copia = list(xs)
        esperado = sum(xs[i] > xs[j] for i in range(len(xs)) for j in range(i + 1, len(xs)))
        self.assertEqual(contar_inversiones(xs), esperado)
        self.assertEqual(xs, copia)

    def test_inversiones_rendimiento(self):
        n = 100000
        t0 = time.perf_counter()
        self.assertEqual(contar_inversiones(list(range(n, 0, -1))), n * (n - 1) // 2)
        self.assertLess(time.perf_counter() - t0, 4.0)

    def test_k_esimo(self):
        xs = [7, 10, 4, 3, 20, 15]
        copia = list(xs)
        self.assertEqual([k_esimo_menor(xs, k) for k in range(1, 7)], sorted(xs))
        self.assertEqual(xs, copia)
        self.assertEqual(k_esimo_menor([2, 2, 1], 2), 2)
        self.assertEqual(k_esimo_menor([5], 1), 5)
        for k in (0, 7, -1):
            with self.assertRaises(ValueError):
                k_esimo_menor(xs, k)

    def test_k_esimo_aleatorio_y_rapido(self):
        rnd = random.Random(25)
        xs = [rnd.randint(0, 100) for _ in range(2000)]
        s = sorted(xs)
        for k in (1, 2, 500, 1999, 2000):
            self.assertEqual(k_esimo_menor(xs, k), s[k - 1])
        grande = [rnd.randint(0, 10**9) for _ in range(300000)]
        t0 = time.perf_counter()
        k_esimo_menor(grande, 150000)
        self.assertLess(time.perf_counter() - t0, 3.0)

    def test_conteo(self):
        self.assertEqual(ordenar_por_conteo([3, 1, 2, 1, 0], 3), [0, 1, 1, 2, 3])
        self.assertEqual(ordenar_por_conteo([], 5), [])
        rnd = random.Random(26)
        xs = [rnd.randint(0, 99) for _ in range(5000)]
        self.assertEqual(ordenar_por_conteo(xs, 99), sorted(xs))
        for malo in ([-1], [4]):
            with self.assertRaises(ValueError):
                ordenar_por_conteo(malo, 3)


if __name__ == "__main__":
    unittest.main()
