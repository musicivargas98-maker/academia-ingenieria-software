import random
import time
import unittest

from lab02_lineales import (
    Pila, ColaDosPilas, ListaEnlazada, parentesis_balanceados, evaluar_postfija,
    siguiente_mayor, dos_sumas, ventana_maxima_suma, LRUCache,
)


class TestPila(unittest.TestCase):
    def test_lifo(self):
        p = Pila()
        self.assertTrue(p.esta_vacia())
        for i in range(5):
            p.push(i)
        self.assertEqual(len(p), 5)
        self.assertEqual(p.peek(), 4)
        self.assertEqual([p.pop() for _ in range(5)], [4, 3, 2, 1, 0])
        self.assertTrue(p.esta_vacia())

    def test_vacia(self):
        p = Pila()
        with self.assertRaises(IndexError):
            p.pop()
        with self.assertRaises(IndexError):
            p.peek()


class TestColaDosPilas(unittest.TestCase):
    def test_fifo(self):
        c = ColaDosPilas()
        for i in range(5):
            c.encolar(i)
        self.assertEqual(len(c), 5)
        self.assertEqual([c.desencolar() for _ in range(3)], [0, 1, 2])
        c.encolar(5)
        self.assertEqual([c.desencolar() for _ in range(3)], [3, 4, 5])
        self.assertEqual(len(c), 0)

    def test_vacia(self):
        with self.assertRaises(IndexError):
            ColaDosPilas().desencolar()

    def test_contra_lista(self):
        rnd = random.Random(3)
        c, ref = ColaDosPilas(), []
        for _ in range(3000):
            if ref and rnd.random() < 0.45:
                self.assertEqual(c.desencolar(), ref.pop(0))
            else:
                x = rnd.randint(0, 99)
                c.encolar(x)
                ref.append(x)
            self.assertEqual(len(c), len(ref))

    def test_usa_pilas_y_es_rapida(self):
        c = ColaDosPilas()
        t0 = time.perf_counter()
        for i in range(100000):
            c.encolar(i)
        for i in range(100000):
            self.assertEqual(c.desencolar(), i)
        self.assertLess(time.perf_counter() - t0, 3.0)


class TestListaEnlazada(unittest.TestCase):
    def test_basico(self):
        l = ListaEnlazada([1, 2, 3])
        l.agregar_inicio(0)
        l.agregar_final(4)
        self.assertEqual(l.a_lista(), [0, 1, 2, 3, 4])
        self.assertEqual(len(l), 5)
        self.assertEqual(list(l), [0, 1, 2, 3, 4])

    def test_vacia(self):
        l = ListaEnlazada()
        self.assertEqual(l.a_lista(), [])
        self.assertEqual(len(l), 0)
        self.assertFalse(l.eliminar(1))
        l.invertir()
        l.agregar_final(1)
        self.assertEqual(l.a_lista(), [1])

    def test_eliminar_casos(self):
        l = ListaEnlazada([1, 2, 3, 2, 4])
        self.assertTrue(l.eliminar(1))            # cabeza
        self.assertEqual(l.a_lista(), [2, 3, 2, 4])
        self.assertTrue(l.eliminar(2))            # primera aparición
        self.assertEqual(l.a_lista(), [3, 2, 4])
        self.assertTrue(l.eliminar(4))            # cola
        l.agregar_final(9)                        # la cola debe seguir bien
        self.assertEqual(l.a_lista(), [3, 2, 9])
        self.assertFalse(l.eliminar(77))
        self.assertEqual(len(l), 3)

    def test_eliminar_hasta_vaciar_y_reusar(self):
        l = ListaEnlazada([1])
        self.assertTrue(l.eliminar(1))
        self.assertEqual(len(l), 0)
        l.agregar_final(5)
        l.agregar_inicio(4)
        self.assertEqual(l.a_lista(), [4, 5])

    def test_invertir(self):
        l = ListaEnlazada(range(5))
        l.invertir()
        self.assertEqual(l.a_lista(), [4, 3, 2, 1, 0])
        l.agregar_final(-1)                       # nueva cola correcta
        self.assertEqual(l.a_lista(), [4, 3, 2, 1, 0, -1])
        l.invertir()
        self.assertEqual(l.a_lista(), [-1, 0, 1, 2, 3, 4])

    def test_invertir_en_sitio_no_crea_nodos(self):
        import lab02_lineales as modulo
        l = ListaEnlazada([1, 2, 3])
        original = modulo._Nodo.__init__
        creados = []

        def contador(self, *args, **kwargs):
            creados.append(1)
            original(self, *args, **kwargs)

        modulo._Nodo.__init__ = contador
        try:
            l.invertir()
        finally:
            modulo._Nodo.__init__ = original
        self.assertEqual(creados, [], "invertir debe re-enlazar, no crear nodos")
        self.assertEqual(l.a_lista(), [3, 2, 1])

    def test_agregar_final_es_O1(self):
        l = ListaEnlazada()
        t0 = time.perf_counter()
        for i in range(30000):
            l.agregar_final(i)
        self.assertEqual(len(l), 30000)
        self.assertLess(time.perf_counter() - t0, 1.5, "agregar_final debe ser O(1)")


class TestAlgoritmosConPilas(unittest.TestCase):
    def test_parentesis(self):
        buenos = ["", "()", "{[()]}", "a(b)c[d]{e}", "(())()"]
        malos = ["(", ")", "(]", "([)]", "((", "}{", "(()"]
        for s in buenos:
            self.assertTrue(parentesis_balanceados(s), s)
        for s in malos:
            self.assertFalse(parentesis_balanceados(s), s)

    def test_postfija(self):
        self.assertEqual(evaluar_postfija(["2", "3", "4", "*", "+"]), 14)
        self.assertEqual(evaluar_postfija(["5", "1", "2", "+", "4", "*", "+", "3", "-"]), 14)
        self.assertEqual(evaluar_postfija(["7"]), 7)
        self.assertEqual(evaluar_postfija(["7", "2", "/"]), 3)
        self.assertEqual(evaluar_postfija(["-7", "2", "/"]), -3)    # trunca hacia 0
        self.assertEqual(evaluar_postfija(["7", "-2", "/"]), -3)
        self.assertEqual(evaluar_postfija(["-7", "-2", "/"]), 3)

    def test_postfija_errores(self):
        with self.assertRaises(ZeroDivisionError):
            evaluar_postfija(["1", "0", "/"])
        for malo in ([], ["+"], ["1", "+"], ["1", "2"], ["a"], ["1", "2", "x"]):
            with self.subTest(malo=malo):
                with self.assertRaises(ValueError):
                    evaluar_postfija(malo)

    def test_siguiente_mayor(self):
        self.assertEqual(siguiente_mayor([2, 1, 5, 3, 4]), [5, 5, -1, 4, -1])
        self.assertEqual(siguiente_mayor([]), [])
        self.assertEqual(siguiente_mayor([3, 3, 3]), [-1, -1, -1])
        self.assertEqual(siguiente_mayor([1, 2, 3]), [2, 3, -1])

    def test_siguiente_mayor_vs_fuerza_bruta_y_rapido(self):
        rnd = random.Random(4)
        xs = [rnd.randint(0, 50) for _ in range(300)]
        esperado = []
        for i, x in enumerate(xs):
            esperado.append(next((y for y in xs[i + 1:] if y > x), -1))
        self.assertEqual(siguiente_mayor(xs), esperado)
        grande = list(range(200000, 0, -1))
        t0 = time.perf_counter()
        siguiente_mayor(grande)
        self.assertLess(time.perf_counter() - t0, 2.0, "debe ser O(n)")


class TestHashYVentanas(unittest.TestCase):
    def test_dos_sumas(self):
        r = dos_sumas([2, 7, 11, 15], 9)
        self.assertEqual(r, (0, 1))
        self.assertIsNone(dos_sumas([1, 2, 3], 100))
        self.assertIsNone(dos_sumas([], 0))
        self.assertIsNone(dos_sumas([5], 10))        # no reutilizar el mismo elemento
        i, j = dos_sumas([3, 3], 6)
        self.assertEqual((i, j), (0, 1))

    def test_dos_sumas_validez_y_rendimiento(self):
        rnd = random.Random(5)
        xs = [rnd.randint(0, 10**6) for _ in range(50000)]
        i, j = 123, 40000
        r = dos_sumas(xs, xs[i] + xs[j])
        self.assertIsNotNone(r)
        a, b = r
        self.assertTrue(a < b)
        self.assertEqual(xs[a] + xs[b], xs[i] + xs[j])
        t0 = time.perf_counter()
        self.assertIsNone(dos_sumas(list(range(0, 100000, 2)), 3))
        self.assertLess(time.perf_counter() - t0, 1.0)

    def test_ventana(self):
        self.assertEqual(ventana_maxima_suma([1, 4, 2, 10, 2, 3, 1, 0, 20], 4), 24)
        self.assertEqual(ventana_maxima_suma([-1, -2, -3], 2), -3)
        self.assertEqual(ventana_maxima_suma([5], 1), 5)
        for k in (0, -1, 4):
            with self.assertRaises(ValueError):
                ventana_maxima_suma([1, 2, 3], k)

    def test_ventana_vs_fuerza_bruta(self):
        rnd = random.Random(6)
        xs = [rnd.randint(-50, 50) for _ in range(200)]
        for k in (1, 5, 37, 200):
            esperado = max(sum(xs[i:i + k]) for i in range(len(xs) - k + 1))
            self.assertEqual(ventana_maxima_suma(xs, k), esperado)


class TestLRU(unittest.TestCase):
    def test_comportamiento(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        self.assertEqual(c.get("a"), 1)     # a pasa a ser la más reciente
        c.put("c", 3)                       # expulsa b
        self.assertIsNone(c.get("b"))
        self.assertEqual(c.get("a"), 1)
        self.assertEqual(c.get("c"), 3)
        self.assertEqual(len(c), 2)

    def test_actualizar_no_expulsa(self):
        c = LRUCache(2)
        c.put(1, "x")
        c.put(2, "y")
        c.put(1, "z")                       # actualiza y refresca
        self.assertEqual(len(c), 2)
        c.put(3, "w")                       # expulsa 2
        self.assertIsNone(c.get(2))
        self.assertEqual(c.get(1), "z")

    def test_capacidad_uno_y_invalida(self):
        c = LRUCache(1)
        c.put(1, 1)
        c.put(2, 2)
        self.assertIsNone(c.get(1))
        self.assertEqual(c.get(2), 2)
        for cap in (0, -3):
            with self.assertRaises(ValueError):
                LRUCache(cap)

    def test_valor_none_y_clave_ausente(self):
        c = LRUCache(3)
        self.assertIsNone(c.get("nada"))
        self.assertEqual(len(c), 0)

    def test_contra_modelo(self):
        rnd = random.Random(7)
        cap = 5
        c, modelo = LRUCache(cap), []       # modelo: lista de (k, v), más reciente al final
        for _ in range(3000):
            k = rnd.randint(0, 9)
            if rnd.random() < 0.5:
                v = rnd.randint(0, 99)
                c.put(k, v)
                modelo = [(a, b) for a, b in modelo if a != k] + [(k, v)]
                modelo = modelo[-cap:]
            else:
                esperado = next((b for a, b in modelo if a == k), None)
                self.assertEqual(c.get(k), esperado)
                if esperado is not None:
                    modelo = [(a, b) for a, b in modelo if a != k] + [(k, esperado)]
            self.assertEqual(len(c), len(modelo))


if __name__ == "__main__":
    unittest.main()
