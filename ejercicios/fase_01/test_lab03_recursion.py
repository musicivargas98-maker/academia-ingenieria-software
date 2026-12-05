import math
import time
import unittest

from lab03_recursion import (
    factorial, suma_digitos, fib, aplanar, potencia_rapida, permutaciones,
    subconjuntos, hanoi, busqueda_binaria, contar_cambio,
)


class TestBasicas(unittest.TestCase):
    def test_factorial(self):
        for n in range(0, 21):
            self.assertEqual(factorial(n), math.factorial(n))
        with self.assertRaises(ValueError):
            factorial(-1)

    def test_suma_digitos(self):
        self.assertEqual(suma_digitos(0), 0)
        self.assertEqual(suma_digitos(7), 7)
        self.assertEqual(suma_digitos(493), 16)
        self.assertEqual(suma_digitos(10**12), 1)
        with self.assertRaises(ValueError):
            suma_digitos(-5)

    def test_fib_valores(self):
        esperados = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55]
        self.assertEqual([fib(i) for i in range(11)], esperados)

    def test_fib_grande_y_rapido(self):
        t0 = time.perf_counter()
        self.assertEqual(fib(90), 2880067194370816120)
        self.assertLess(time.perf_counter() - t0, 1.0, "fib(90) debe ser instantáneo")

    def test_fib_negativo(self):
        with self.assertRaises(ValueError):
            fib(-1)

    def test_potencia_rapida(self):
        casos = [(2, 10), (5, 0), (0, 0), (0, 5), (3, 7), (-2, 3), (-2, 4), (7, 1), (2, 100)]
        for b, e in casos:
            with self.subTest(b=b, e=e):
                self.assertEqual(potencia_rapida(b, e), b ** e)
        with self.assertRaises(ValueError):
            potencia_rapida(2, -1)

    def test_potencia_exponente_enorme_no_desborda_pila(self):
        self.assertEqual(potencia_rapida(1, 10**9), 1)


class TestAplanar(unittest.TestCase):
    def test_casos(self):
        self.assertEqual(aplanar([1, [2, [3, 4]], 5]), [1, 2, 3, 4, 5])
        self.assertEqual(aplanar([]), [])
        self.assertEqual(aplanar([[], [[]]]), [])
        self.assertEqual(aplanar([[[["x"]]]]), ["x"])
        self.assertEqual(aplanar([1, 2, 3]), [1, 2, 3])

    def test_no_modifica_entrada(self):
        original = [1, [2, [3]]]
        copia = [1, [2, [3]]]
        aplanar(original)
        self.assertEqual(original, copia)


class TestCombinatoria(unittest.TestCase):
    def test_permutaciones_orden(self):
        self.assertEqual(
            permutaciones([1, 2, 3]),
            [[1, 2, 3], [1, 3, 2], [2, 1, 3], [2, 3, 1], [3, 1, 2], [3, 2, 1]],
        )

    def test_permutaciones_bordes(self):
        self.assertEqual(permutaciones([]), [[]])
        self.assertEqual(permutaciones(["a"]), [["a"]])
        self.assertEqual(len(permutaciones(list(range(6)))), 720)

    def test_subconjuntos(self):
        res = subconjuntos([1, 2])
        self.assertEqual(sorted(map(tuple, res)), [(), (1,), (1, 2), (2,)])
        self.assertEqual(subconjuntos([]), [[]])
        self.assertEqual(len(subconjuntos(list(range(8)))), 256)

    def test_subconjuntos_sin_repetidos(self):
        res = subconjuntos([1, 2, 3, 4])
        self.assertEqual(len({tuple(sorted(s)) for s in res}), 16)

    def test_hanoi_pequenos(self):
        self.assertEqual(hanoi(1), [("A", "C")])
        self.assertEqual(hanoi(2), [("A", "B"), ("A", "C"), ("B", "C")])

    def test_hanoi_es_valido(self):
        for n in range(1, 9):
            with self.subTest(n=n):
                movs = hanoi(n)
                self.assertEqual(len(movs), 2 ** n - 1)
                torres = {"A": list(range(n, 0, -1)), "B": [], "C": []}
                for desde, hasta in movs:
                    self.assertTrue(torres[desde], "mover desde torre vacía")
                    disco = torres[desde].pop()
                    if torres[hasta]:
                        self.assertLess(disco, torres[hasta][-1],
                                        "disco grande sobre uno pequeño")
                    torres[hasta].append(disco)
                self.assertEqual(torres["C"], list(range(n, 0, -1)))
                self.assertEqual(torres["A"], [])


class TestBusquedaYCambio(unittest.TestCase):
    def test_busqueda_binaria(self):
        xs = [1, 3, 5, 7, 9, 11]
        for i, x in enumerate(xs):
            self.assertEqual(busqueda_binaria(xs, x), i)
        for ausente in (0, 2, 4, 12):
            self.assertEqual(busqueda_binaria(xs, ausente), -1)
        self.assertEqual(busqueda_binaria([], 1), -1)
        self.assertEqual(busqueda_binaria([4], 4), 0)

    def test_busqueda_binaria_grande(self):
        xs = list(range(0, 2_000_000, 2))
        self.assertEqual(busqueda_binaria(xs, 1_999_998), 999_999)
        self.assertEqual(busqueda_binaria(xs, 1_999_999), -1)

    def test_contar_cambio(self):
        self.assertEqual(contar_cambio([1, 2, 5], 5), 4)
        self.assertEqual(contar_cambio([2], 3), 0)
        self.assertEqual(contar_cambio([1], 0), 1)
        self.assertEqual(contar_cambio([2, 5, 3, 6], 10), 5)

    def test_contar_cambio_rapido(self):
        t0 = time.perf_counter()
        r = contar_cambio([1, 2, 5, 10, 20, 50], 300)
        self.assertGreater(r, 0)
        self.assertLess(time.perf_counter() - t0, 2.0)


if __name__ == "__main__":
    unittest.main()
