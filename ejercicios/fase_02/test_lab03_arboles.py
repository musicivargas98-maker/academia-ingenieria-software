import heapq
import random
import time
import unittest

from lab03_arboles import (
    Nodo, BST, es_bst_valido, MinHeap, k_mayores, Trie, UnionFind,
)


class TestBST(unittest.TestCase):
    def test_vacio(self):
        t = BST()
        self.assertEqual(len(t), 0)
        self.assertEqual(t.altura(), 0)
        self.assertEqual(t.inorden(), [])
        self.assertFalse(t.contiene(1))
        self.assertFalse(t.eliminar(1))
        with self.assertRaises(ValueError):
            t.minimo()
        with self.assertRaises(ValueError):
            t.maximo()

    def test_insertar_y_consultas(self):
        t = BST()
        for k in (50, 30, 70, 20, 40, 60, 80):
            self.assertTrue(t.insertar(k))
        self.assertFalse(t.insertar(40))          # duplicado
        self.assertEqual(len(t), 7)
        self.assertEqual(t.inorden(), [20, 30, 40, 50, 60, 70, 80])
        self.assertEqual((t.minimo(), t.maximo()), (20, 80))
        self.assertEqual(t.altura(), 3)
        self.assertTrue(t.contiene(60))
        self.assertFalse(t.contiene(65))

    def test_altura_degenerada(self):
        t = BST()
        for k in range(300):
            t.insertar(k)
        self.assertEqual(t.altura(), 300)

    def test_eliminar_tres_casos(self):
        t = BST()
        for k in (50, 30, 70, 20, 40, 60, 80, 65):
            t.insertar(k)
        self.assertTrue(t.eliminar(20))           # hoja
        self.assertTrue(t.eliminar(60))           # un hijo (65)
        self.assertTrue(t.eliminar(50))           # dos hijos (raíz)
        self.assertFalse(t.eliminar(999))
        self.assertEqual(t.inorden(), [30, 40, 65, 70, 80])
        self.assertEqual(len(t), 5)
        self.assertTrue(es_bst_valido(t.raiz))

    def test_eliminar_la_ultima_clave(self):
        t = BST()
        t.insertar(1)
        self.assertTrue(t.eliminar(1))
        self.assertIsNone(t.raiz)
        self.assertEqual(len(t), 0)

    def test_aleatorio_contra_set(self):
        rnd = random.Random(8)
        t, ref = BST(), set()
        for _ in range(2000):
            k = rnd.randint(0, 150)
            if rnd.random() < 0.6:
                self.assertEqual(t.insertar(k), k not in ref)
                ref.add(k)
            else:
                self.assertEqual(t.eliminar(k), k in ref)
                ref.discard(k)
            self.assertEqual(len(t), len(ref))
        self.assertEqual(t.inorden(), sorted(ref))
        self.assertTrue(es_bst_valido(t.raiz))
        for k in range(0, 151):
            self.assertEqual(t.contiene(k), k in ref)

    def test_es_bst_valido(self):
        self.assertTrue(es_bst_valido(None))
        self.assertTrue(es_bst_valido(Nodo(5)))
        bueno = Nodo(10, Nodo(5, Nodo(2), Nodo(7)), Nodo(15, None, Nodo(20)))
        self.assertTrue(es_bst_valido(bueno))
        # Trampa: 12 es mayor que su padre 7 pero también mayor que la raíz 10
        # y está en el subárbol IZQUIERDO: inválido aunque cada hijo parezca bien.
        trampa = Nodo(10, Nodo(5, None, Nodo(12)), Nodo(15))
        self.assertFalse(es_bst_valido(trampa))
        self.assertFalse(es_bst_valido(Nodo(5, Nodo(5))))      # duplicado
        self.assertFalse(es_bst_valido(Nodo(5, None, Nodo(3))))


class TestMinHeap(unittest.TestCase):
    def test_orden(self):
        h = MinHeap()
        for x in (5, 3, 8, 1, 9, 2):
            h.push(x)
        self.assertEqual(h.peek(), 1)
        self.assertEqual(len(h), 6)
        self.assertEqual([h.pop() for _ in range(6)], [1, 2, 3, 5, 8, 9])

    def test_vacio(self):
        h = MinHeap()
        with self.assertRaises(IndexError):
            h.pop()
        with self.assertRaises(IndexError):
            h.peek()

    def test_duplicados_y_aleatorio(self):
        rnd = random.Random(9)
        datos = [rnd.randint(0, 50) for _ in range(5000)]
        h = MinHeap()
        for x in datos:
            h.push(x)
        self.assertEqual([h.pop() for _ in range(len(datos))], sorted(datos))

    def test_desde_lista(self):
        rnd = random.Random(10)
        datos = [rnd.randint(-100, 100) for _ in range(1000)]
        copia = list(datos)
        h = MinHeap.desde_lista(datos)
        self.assertEqual(datos, copia, "no debe modificar la lista original")
        self.assertEqual([h.pop() for _ in range(len(datos))], sorted(datos))
        self.assertEqual(len(MinHeap.desde_lista([])), 0)

    def test_intercalado_con_heapq(self):
        rnd = random.Random(11)
        h, ref = MinHeap(), []
        for _ in range(4000):
            if ref and rnd.random() < 0.4:
                self.assertEqual(h.pop(), heapq.heappop(ref))
            else:
                x = rnd.randint(0, 1000)
                h.push(x)
                heapq.heappush(ref, x)
            if ref:
                self.assertEqual(h.peek(), ref[0])

    def test_k_mayores(self):
        self.assertEqual(k_mayores([3, 1, 4, 1, 5, 9, 2, 6], 3), [9, 6, 5])
        self.assertEqual(k_mayores([1, 2], 5), [2, 1])
        self.assertEqual(k_mayores([1, 2], 0), [])
        self.assertEqual(k_mayores([], 3), [])
        self.assertEqual(k_mayores([5, 5, 5, 1], 2), [5, 5])

    def test_k_mayores_grande(self):
        rnd = random.Random(12)
        datos = [rnd.randint(0, 10**6) for _ in range(100000)]
        copia = list(datos)
        t0 = time.perf_counter()
        r = k_mayores(datos, 10)
        self.assertLess(time.perf_counter() - t0, 3.0)
        self.assertEqual(r, sorted(datos, reverse=True)[:10])
        self.assertEqual(datos, copia)


class TestTrie(unittest.TestCase):
    def setUp(self):
        self.t = Trie()
        for p in ("casa", "cas", "caso", "cosa", "perro", "per", "casas"):
            self.t.insertar(p)

    def test_contiene_y_prefijo(self):
        self.assertTrue(self.t.contiene("cas"))
        self.assertTrue(self.t.contiene("casa"))
        self.assertFalse(self.t.contiene("ca"))
        self.assertFalse(self.t.contiene("casita"))
        self.assertTrue(self.t.tiene_prefijo("ca"))
        self.assertTrue(self.t.tiene_prefijo(""))
        self.assertFalse(self.t.tiene_prefijo("x"))
        self.assertFalse(self.t.tiene_prefijo("casitas"))

    def test_idempotente_y_len(self):
        self.assertEqual(len(self.t), 7)
        self.t.insertar("casa")
        self.assertEqual(len(self.t), 7)

    def test_autocompletar_alfabetico(self):
        self.assertEqual(self.t.autocompletar("cas", 10), ["cas", "casa", "casas", "caso"])
        self.assertEqual(self.t.autocompletar("cas", 2), ["cas", "casa"])
        self.assertEqual(self.t.autocompletar("pe"), ["per", "perro"])
        self.assertEqual(self.t.autocompletar("zzz"), [])
        self.assertEqual(self.t.autocompletar("cas", 0), [])
        self.assertEqual(self.t.autocompletar("", 100),
                         ["cas", "casa", "casas", "caso", "cosa", "per", "perro"])

    def test_vs_fuerza_bruta(self):
        rnd = random.Random(13)
        palabras = {"".join(rnd.choice("abc") for _ in range(rnd.randint(1, 6))) for _ in range(400)}
        t = Trie()
        for p in palabras:
            t.insertar(p)
        self.assertEqual(len(t), len(palabras))
        for pref in ("", "a", "ab", "abc", "ca", "cc", "bbb"):
            esperado = sorted(p for p in palabras if p.startswith(pref))[:7]
            self.assertEqual(t.autocompletar(pref, 7), esperado)

    def test_rendimiento(self):
        t = Trie()
        rnd = random.Random(14)
        for _ in range(50000):
            t.insertar("".join(rnd.choice("abcdefgh") for _ in range(8)))
        t0 = time.perf_counter()
        for _ in range(2000):
            t.autocompletar("ab", 5)
        self.assertLess(time.perf_counter() - t0, 2.0)


class TestUnionFind(unittest.TestCase):
    def test_basico(self):
        u = UnionFind(6)
        self.assertEqual(u.componentes, 6)
        self.assertTrue(u.union(0, 1))
        self.assertTrue(u.union(1, 2))
        self.assertFalse(u.union(0, 2))
        self.assertTrue(u.conectados(0, 2))
        self.assertFalse(u.conectados(0, 3))
        self.assertEqual(u.componentes, 4)
        self.assertEqual(u.find(0), u.find(2))

    def test_rendimiento_cadena(self):
        n = 200000
        u = UnionFind(n)
        t0 = time.perf_counter()
        for i in range(n - 1):
            u.union(i, i + 1)
        for i in range(0, n, 997):
            self.assertTrue(u.conectados(0, i))
        self.assertEqual(u.componentes, 1)
        self.assertLess(time.perf_counter() - t0, 3.0)

    def test_contra_modelo(self):
        rnd = random.Random(15)
        n = 60
        u = UnionFind(n)
        etiquetas = list(range(n))
        for _ in range(500):
            a, b = rnd.randrange(n), rnd.randrange(n)
            distintos = etiquetas[a] != etiquetas[b]
            self.assertEqual(u.union(a, b), distintos)
            if distintos:
                viejo, nuevo = etiquetas[b], etiquetas[a]
                etiquetas = [nuevo if e == viejo else e for e in etiquetas]
            self.assertEqual(u.componentes, len(set(etiquetas)))
        for a in range(n):
            for b in range(0, n, 7):
                self.assertEqual(u.conectados(a, b), etiquetas[a] == etiquetas[b])


if __name__ == "__main__":
    unittest.main()
