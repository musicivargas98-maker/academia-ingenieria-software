import functools
import itertools
import math
import random
import statistics
import unittest
from collections import Counter, OrderedDict

from lab06_entrevistas import (LRU, MedianaMovil, Trie, UnionFind, agua_atrapada, buscar_en_rotado, camino_mas_corto,
                               capacidad_minima_envio, comparar_versiones, distancia_edicion, dos_suma,
                               fusionar_intervalos, generar_changelog, k_mas_cercanos, maximos_de_ventana,
                               monedas_minimas, numero_de_islas, orden_de_cursos, parentesis_generados,
                               parentesis_validos, parsear_version, perfil_de_carga, permutaciones, robo_de_casas,
                               salas_necesarias, siguiente_mayor, siguiente_version, subarreglos_con_suma,
                               subcadena_sin_repetidos, subconjuntos_con_suma, subsecuencia_creciente_mas_larga,
                               tres_suma, validar_adr, ventana_minima)

R = random.Random(2026)


def lista(n, lo, hi):
    return [R.randint(lo, hi) for _ in range(R.randint(0, n))]


class TestDosPunterosHash(unittest.TestCase):
    def test_dos_suma(self):
        self.assertEqual(dos_suma([2, 7, 11, 15], 9), (0, 1))
        self.assertEqual(dos_suma([3, 3], 6), (0, 1))
        self.assertIsNone(dos_suma([1, 2, 3], 10))
        self.assertIsNone(dos_suma([], 0))
        self.assertIsNone(dos_suma([5], 10))                    # no se usa el mismo elemento dos veces
        self.assertEqual(dos_suma([-1, -2, -3, -4], -6), (1, 3))

    def test_dos_suma_contra_fuerza_bruta(self):
        for _ in range(300):
            nums, obj = lista(10, -5, 5), R.randint(-8, 8)
            esperado = next(((i, j) for j in range(len(nums)) for i in range(j) if nums[i] + nums[j] == obj), None)
            self.assertEqual(dos_suma(nums, obj), esperado, (nums, obj))

    def test_tres_suma(self):
        self.assertEqual(tres_suma([-1, 0, 1, 2, -1, -4]), [[-1, -1, 2], [-1, 0, 1]])
        self.assertEqual(tres_suma([0, 0, 0, 0]), [[0, 0, 0]])
        self.assertEqual(tres_suma([1, 2, 3]), [])
        self.assertEqual(tres_suma([]), [])

    def test_tres_suma_contra_fuerza_bruta(self):
        for _ in range(200):
            nums = lista(9, -4, 4)
            esperado = sorted({tuple(sorted(c)) for c in itertools.combinations(nums, 3) if sum(c) == 0})
            self.assertEqual(tres_suma(nums), [list(t) for t in esperado], nums)

    def test_agua(self):
        self.assertEqual(agua_atrapada([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]), 6)
        self.assertEqual(agua_atrapada([4, 2, 0, 3, 2, 5]), 9)
        self.assertEqual(agua_atrapada([]), 0)
        self.assertEqual(agua_atrapada([3]), 0)
        self.assertEqual(agua_atrapada([1, 2, 3, 4]), 0)

    def test_agua_contra_definicion(self):
        for _ in range(300):
            h = lista(12, 0, 6)
            esperado = sum(max(0, min(max(h[:i + 1]), max(h[i:])) - h[i]) for i in range(len(h)))
            self.assertEqual(agua_atrapada(h), esperado, h)


class TestVentanas(unittest.TestCase):
    def test_sin_repetidos(self):
        for s, e in [("abcabcbb", 3), ("bbbbb", 1), ("pwwkew", 3), ("", 0), ("abba", 2), ("dvdf", 3), ("tmmzuxt", 5)]:
            self.assertEqual(subcadena_sin_repetidos(s), e, s)

    def test_sin_repetidos_contra_fuerza_bruta(self):
        for _ in range(300):
            s = "".join(R.choice("abc") for _ in range(R.randint(0, 12)))
            mejor = max((j - i for i in range(len(s)) for j in range(i, len(s) + 1) if len(set(s[i:j])) == j - i), default=0)
            self.assertEqual(subcadena_sin_repetidos(s), mejor, s)

    def test_ventana_minima(self):
        self.assertEqual(ventana_minima("ADOBECODEBANC", "ABC"), "BANC")
        self.assertEqual(ventana_minima("a", "a"), "a")
        self.assertEqual(ventana_minima("a", "aa"), "")
        self.assertEqual(ventana_minima("abc", ""), "")
        self.assertEqual(ventana_minima("aabdec", "abc"), "abdec")
        self.assertEqual(ventana_minima("xaby", "ab"), "ab")

    def test_ventana_minima_contra_fuerza_bruta(self):
        for _ in range(300):
            s = "".join(R.choice("abc") for _ in range(R.randint(0, 10)))
            t = "".join(R.choice("abc") for _ in range(R.randint(1, 4)))
            mejor = ""
            for i in range(len(s)):
                for j in range(i + 1, len(s) + 1):
                    if not (Counter(t) - Counter(s[i:j])) and (mejor == "" or j - i < len(mejor)):
                        mejor = s[i:j]
            self.assertEqual(ventana_minima(s, t), mejor, (s, t))

    def test_maximos(self):
        self.assertEqual(maximos_de_ventana([1, 3, -1, -3, 5, 3, 6, 7], 3), [3, 3, 5, 5, 6, 7])
        self.assertEqual(maximos_de_ventana([1], 1), [1])
        self.assertEqual(maximos_de_ventana([4, 3, 2, 1], 2), [4, 3, 2])
        self.assertEqual(maximos_de_ventana([5, 5, 5], 2), [5, 5])
        for k in (0, 4):
            with self.assertRaises(ValueError):
                maximos_de_ventana([1, 2, 3], k)

    def test_maximos_contra_fuerza_bruta(self):
        for _ in range(200):
            nums = [R.randint(-9, 9) for _ in range(R.randint(1, 15))]
            k = R.randint(1, len(nums))
            self.assertEqual(maximos_de_ventana(nums, k), [max(nums[i:i + k]) for i in range(len(nums) - k + 1)])

    def test_subarreglos(self):
        self.assertEqual(subarreglos_con_suma([1, 1, 1], 2), 2)
        self.assertEqual(subarreglos_con_suma([1, -1, 0], 0), 3)
        self.assertEqual(subarreglos_con_suma([], 0), 0)
        self.assertEqual(subarreglos_con_suma([0, 0, 0], 0), 6)

    def test_subarreglos_contra_fuerza_bruta(self):
        for _ in range(300):
            nums, obj = lista(10, -3, 3), R.randint(-3, 3)
            esperado = sum(1 for i in range(len(nums)) for j in range(i, len(nums)) if sum(nums[i:j + 1]) == obj)
            self.assertEqual(subarreglos_con_suma(nums, obj), esperado)


class TestIntervalosBusqueda(unittest.TestCase):
    def test_fusionar(self):
        self.assertEqual(fusionar_intervalos([[1, 3], [2, 6], [8, 10], [15, 18]]), [[1, 6], [8, 10], [15, 18]])
        self.assertEqual(fusionar_intervalos([[1, 4], [4, 5]]), [[1, 5]])
        self.assertEqual(fusionar_intervalos([[5, 6], [1, 10]]), [[1, 10]])
        self.assertEqual(fusionar_intervalos([]), [])
        self.assertEqual(fusionar_intervalos([(3, 4), (1, 2)]), [[1, 2], [3, 4]])

    def test_fusionar_no_modifica_la_entrada(self):
        e = [[1, 3], [2, 4]]
        fusionar_intervalos(e)
        self.assertEqual(e, [[1, 3], [2, 4]])

    def test_fusionar_propiedades(self):
        for _ in range(200):
            iv = [[a, a + R.randint(0, 5)] for a in lista(10, 0, 20)]
            res = fusionar_intervalos(iv)
            for (a, b), (c, d) in zip(res, res[1:]):
                self.assertLess(b, c)

            def cubiertos(ints):
                return {x for a, b in ints for x in range(a, b + 1)}
            self.assertEqual(cubiertos(res), cubiertos(iv))

    def test_salas(self):
        self.assertEqual(salas_necesarias([(0, 30), (5, 10), (15, 20)]), 2)
        self.assertEqual(salas_necesarias([(7, 10), (2, 4)]), 1)
        self.assertEqual(salas_necesarias([(1, 5), (5, 9)]), 1)           # termina en 5 y empieza en 5: misma sala
        self.assertEqual(salas_necesarias([]), 0)
        self.assertEqual(salas_necesarias([(0, 5)] * 4), 4)

    def test_salas_contra_barrido(self):
        for _ in range(200):
            r = [(a, a + R.randint(1, 6)) for a in lista(8, 0, 15)]
            esperado = max((sum(1 for a, b in r if a <= t < b) for t in range(0, 25)), default=0)
            self.assertEqual(salas_necesarias(r), esperado, r)

    def test_rotado(self):
        a = [4, 5, 6, 7, 0, 1, 2]
        self.assertEqual([buscar_en_rotado(a, v) for v in a], list(range(7)))
        self.assertEqual(buscar_en_rotado(a, 3), -1)
        self.assertEqual(buscar_en_rotado([], 1), -1)
        self.assertEqual(buscar_en_rotado([1], 1), 0)
        self.assertEqual(buscar_en_rotado([3, 1], 1), 1)

    def test_rotado_todas_las_rotaciones(self):
        base = list(range(0, 20, 2))
        for r in range(len(base)):
            a = base[r:] + base[:r]
            for v in range(-1, 21):
                self.assertEqual(buscar_en_rotado(a, v), a.index(v) if v in a else -1, (a, v))

    def test_capacidad(self):
        self.assertEqual(capacidad_minima_envio([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5), 15)
        self.assertEqual(capacidad_minima_envio([3, 2, 2, 4, 1, 4], 3), 6)
        self.assertEqual(capacidad_minima_envio([1, 2, 3, 1, 1], 4), 3)
        self.assertEqual(capacidad_minima_envio([5], 1), 5)

    def test_capacidad_contra_lineal(self):
        def cabe(p, cap, d):
            u, c = 1, 0
            for x in p:
                if c + x > cap:
                    u, c = u + 1, 0
                c += x
            return u <= d
        for _ in range(200):
            p = [R.randint(1, 9) for _ in range(R.randint(1, 8))]
            d = R.randint(1, len(p))
            esperado = next(c for c in range(max(p), sum(p) + 1) if cabe(p, c, d))
            self.assertEqual(capacidad_minima_envio(p, d), esperado, (p, d))


class TestPilasHeaps(unittest.TestCase):
    def test_siguiente_mayor(self):
        self.assertEqual(siguiente_mayor([2, 1, 2, 4, 3]), [4, 2, 4, -1, -1])
        self.assertEqual(siguiente_mayor([5, 5, 5]), [-1, -1, -1])
        self.assertEqual(siguiente_mayor([]), [])
        self.assertEqual(siguiente_mayor([1, 2, 3]), [2, 3, -1])

    def test_siguiente_mayor_contra_fuerza_bruta(self):
        for _ in range(300):
            n = lista(12, 0, 6)
            esperado = [next((y for y in n[i + 1:] if y > n[i]), -1) for i in range(len(n))]
            self.assertEqual(siguiente_mayor(n), esperado, n)

    def test_parentesis(self):
        for s, e in [("()[]{}", True), ("([{}])", True), ("(]", False), ("((", False), ("))", False), ("", True),
                     ("{[()()]}", True), ("a(b)c", True), ("([)]", False), ("]", False)]:
            self.assertEqual(parentesis_validos(s), e, s)

    def test_k_mas_cercanos(self):
        self.assertEqual(k_mas_cercanos([(1, 3), (-2, 2)], 1), [(-2, 2)])
        self.assertEqual(k_mas_cercanos([(3, 3), (5, -1), (-2, 4)], 2), [(3, 3), (-2, 4)])
        self.assertEqual(k_mas_cercanos([(1, 0), (0, 1), (-1, 0)], 2), [(1, 0), (0, 1)])     # empate: por aparicion
        self.assertEqual(k_mas_cercanos([(1, 1)], 5), [(1, 1)])
        self.assertEqual(k_mas_cercanos([(1, 1)], 0), [])

    def test_mediana_movil(self):
        m = MedianaMovil()
        with self.assertRaises(ValueError):
            m.mediana()
        m.agregar(1)
        self.assertEqual(m.mediana(), 1.0)
        m.agregar(2)
        self.assertEqual(m.mediana(), 1.5)
        m.agregar(3)
        self.assertEqual(m.mediana(), 2.0)

    def test_mediana_contra_statistics(self):
        for _ in range(100):
            m, vistos = MedianaMovil(), []
            for _ in range(R.randint(1, 40)):
                x = R.randint(-50, 50)
                m.agregar(x)
                vistos.append(x)
                self.assertEqual(m.mediana(), statistics.median(vistos))


class TestGrafos(unittest.TestCase):
    def test_union_find(self):
        uf = UnionFind()
        self.assertTrue(uf.unir(1, 2))
        self.assertTrue(uf.unir(3, 4))
        self.assertFalse(uf.conectados(1, 3))
        self.assertTrue(uf.unir(2, 3))
        self.assertFalse(uf.unir(1, 4))
        self.assertTrue(uf.conectados(1, 4))
        self.assertEqual(uf.componentes, 1)
        uf.hallar(99)
        self.assertEqual(uf.componentes, 2)

    def test_union_find_contra_modelo(self):
        for _ in range(100):
            uf, grupos = UnionFind(), {i: {i} for i in range(10)}
            for i in range(10):
                uf.hallar(i)
            for _ in range(15):
                a, b = R.randrange(10), R.randrange(10)
                unido = grupos[a] is not grupos[b]
                self.assertEqual(uf.unir(a, b), unido)
                if unido:
                    nuevo = grupos[a] | grupos[b]
                    for x in nuevo:
                        grupos[x] = nuevo
            for a in range(10):
                for b in range(10):
                    self.assertEqual(uf.conectados(a, b), grupos[a] is grupos[b])
            self.assertEqual(uf.componentes, len({id(g) for g in grupos.values()}))

    def test_union_find_camino_largo_no_recursivo(self):
        uf = UnionFind()
        for i in range(5000):
            uf.unir(i, i + 1)
        self.assertTrue(uf.conectados(0, 5000))
        self.assertEqual(uf.componentes, 1)

    def test_islas(self):
        self.assertEqual(numero_de_islas(["11110", "11010", "11000", "00000"]), 1)
        self.assertEqual(numero_de_islas(["11000", "11000", "00100", "00011"]), 3)
        self.assertEqual(numero_de_islas([[1, 0, 1], [0, 1, 0]]), 3)       # diagonales NO conectan
        self.assertEqual(numero_de_islas([]), 0)
        self.assertEqual(numero_de_islas(["000"]), 0)
        self.assertEqual(numero_de_islas(["1" * 50] * 50), 1)

    def test_cursos(self):
        self.assertEqual(orden_de_cursos(2, [(1, 0)]), [0, 1])
        self.assertEqual(orden_de_cursos(4, [(1, 0), (2, 0), (3, 1), (3, 2)]), [0, 1, 2, 3])
        self.assertEqual(orden_de_cursos(3, []), [0, 1, 2])
        self.assertEqual(orden_de_cursos(2, [(1, 0), (0, 1)]), [])
        self.assertEqual(orden_de_cursos(3, [(0, 2)]), [1, 2, 0])         # elige siempre el menor disponible
        self.assertEqual(orden_de_cursos(0, []), [])

    def test_cursos_es_orden_valido(self):
        for _ in range(200):
            n = R.randint(1, 8)
            aristas = [(a, b) for a in range(n) for b in range(a) if R.random() < 0.3]    # DAG: prereq < curso
            orden = orden_de_cursos(n, aristas)
            self.assertEqual(sorted(orden), list(range(n)))
            pos = {c: i for i, c in enumerate(orden)}
            for c, p in aristas:
                self.assertLess(pos[p], pos[c])

    def test_dijkstra(self):
        g = {"a": [("b", 7), ("c", 9), ("f", 14)], "b": [("a", 7), ("c", 10), ("d", 15)], "c": [("a", 9), ("b", 10), ("d", 11), ("f", 2)],
             "d": [("b", 15), ("c", 11), ("e", 6)], "e": [("d", 6), ("f", 9)], "f": [("a", 14), ("c", 2), ("e", 9)]}
        self.assertEqual(camino_mas_corto(g, "a", "e"), (20, ["a", "c", "f", "e"]))
        self.assertEqual(camino_mas_corto(g, "a", "a"), (0, ["a"]))
        self.assertEqual(camino_mas_corto({"a": [], "b": []}, "a", "b"), (float("inf"), []))
        self.assertEqual(camino_mas_corto({"a": [("b", 0)], "b": []}, "a", "b"), (0, ["a", "b"]))

    def test_dijkstra_contra_bellman_ford(self):
        for _ in range(200):
            n = 6
            g = {i: [(j, R.randint(0, 9)) for j in range(n) if j != i and R.random() < 0.35] for i in range(n)}
            dist = {i: math.inf for i in range(n)}
            dist[0] = 0
            for _ in range(n):
                for u in g:
                    for v, w in g[u]:
                        dist[v] = min(dist[v], dist[u] + w)
            for destino in range(n):
                d, camino = camino_mas_corto(g, 0, destino)
                self.assertEqual(d, dist[destino])
                if camino:
                    suma = sum(min(w for v, w in g[a] if v == b) for a, b in zip(camino, camino[1:]))
                    self.assertEqual(suma, d)
                    self.assertEqual((camino[0], camino[-1]), (0, destino))


class TestBacktrackingDP(unittest.TestCase):
    def test_permutaciones(self):
        self.assertEqual(permutaciones([1, 2, 3]), [list(p) for p in itertools.permutations([1, 2, 3])])
        self.assertEqual(permutaciones([]), [[]])
        self.assertEqual(permutaciones([7]), [[7]])
        self.assertEqual(len(permutaciones(list(range(6)))), 720)
        self.assertEqual(permutaciones(["a", "a"]), [["a", "a"], ["a", "a"]])

    def test_subconjuntos(self):
        self.assertEqual(subconjuntos_con_suma([2, 3, 5], 5), [[2, 3], [5]])
        self.assertEqual(subconjuntos_con_suma([1, 2, 3], 0), [[]])
        self.assertEqual(subconjuntos_con_suma([], 0), [[]])
        self.assertEqual(subconjuntos_con_suma([1, 1], 1), [[1], [1]])
        self.assertEqual(subconjuntos_con_suma([4], 3), [])

    def test_subconjuntos_contra_fuerza_bruta(self):
        for _ in range(100):
            nums, obj = lista(8, -2, 5), R.randint(-2, 8)
            esperado = sum(1 for r in range(len(nums) + 1) for c in itertools.combinations(range(len(nums)), r)
                           if sum(nums[i] for i in c) == obj)
            self.assertEqual(len(subconjuntos_con_suma(nums, obj)), esperado)

    def test_parentesis_generados(self):
        self.assertEqual(parentesis_generados(0), [""])
        self.assertEqual(parentesis_generados(1), ["()"])
        self.assertEqual(parentesis_generados(3), ["((()))", "(()())", "(())()", "()(())", "()()()"])
        for n, catalan in enumerate([1, 1, 2, 5, 14, 42, 132, 429]):
            r = parentesis_generados(n)
            self.assertEqual(len(r), catalan)
            self.assertEqual(r, sorted(r))
            self.assertTrue(all(parentesis_validos(s) for s in r))

    def test_monedas(self):
        self.assertEqual(monedas_minimas([1, 2, 5], 11), 3)
        self.assertEqual(monedas_minimas([2], 3), -1)
        self.assertEqual(monedas_minimas([1], 0), 0)
        self.assertEqual(monedas_minimas([1, 3, 4], 6), 2)                # el voraz daria 3
        self.assertEqual(monedas_minimas([186, 419, 83, 408], 6249), 20)

    def test_edicion(self):
        for a, b, d in [("kitten", "sitting", 3), ("", "abc", 3), ("abc", "", 3), ("", "", 0), ("igual", "igual", 0),
                        ("intention", "execution", 5), ("a", "b", 1), ("ab", "ba", 2)]:
            self.assertEqual(distancia_edicion(a, b), d, (a, b))

    def test_edicion_propiedades(self):
        for _ in range(200):
            a = "".join(R.choice("abc") for _ in range(R.randint(0, 7)))
            b = "".join(R.choice("abc") for _ in range(R.randint(0, 7)))
            c = "".join(R.choice("abc") for _ in range(R.randint(0, 7)))
            self.assertEqual(distancia_edicion(a, b), distancia_edicion(b, a))
            self.assertLessEqual(distancia_edicion(a, c), distancia_edicion(a, b) + distancia_edicion(b, c))
            self.assertLessEqual(abs(len(a) - len(b)), distancia_edicion(a, b))
            self.assertLessEqual(distancia_edicion(a, b), max(len(a), len(b)))

    def test_lis(self):
        self.assertEqual(subsecuencia_creciente_mas_larga([10, 9, 2, 5, 3, 7, 101, 18]), 4)
        self.assertEqual(subsecuencia_creciente_mas_larga([0, 1, 0, 3, 2, 3]), 4)
        self.assertEqual(subsecuencia_creciente_mas_larga([7, 7, 7]), 1)
        self.assertEqual(subsecuencia_creciente_mas_larga([]), 0)

    def test_lis_contra_cuadratico(self):
        for _ in range(300):
            n = lista(14, 0, 9)
            dp = []
            for i, x in enumerate(n):
                dp.append(1 + max((dp[j] for j in range(i) if n[j] < x), default=0))
            self.assertEqual(subsecuencia_creciente_mas_larga(n), max(dp, default=0), n)

    def test_robo(self):
        self.assertEqual(robo_de_casas([1, 2, 3, 1]), 4)
        self.assertEqual(robo_de_casas([2, 7, 9, 3, 1]), 12)
        self.assertEqual(robo_de_casas([]), 0)
        self.assertEqual(robo_de_casas([5]), 5)

    def test_robo_contra_fuerza_bruta(self):
        for _ in range(200):
            v = lista(10, 0, 9)
            esperado = max((sum(v[i] for i in c) for r in range(len(v) + 1) for c in itertools.combinations(range(len(v)), r)
                            if all(b - a > 1 for a, b in zip(c, c[1:]))), default=0)
            self.assertEqual(robo_de_casas(v), esperado, v)


class TestDiseno(unittest.TestCase):
    def test_trie(self):
        t = Trie()
        for p in ["casa", "cosa", "caso", "cas", "perro"]:
            t.insertar(p)
        self.assertTrue(t.existe("cas") and t.existe("casa"))
        self.assertFalse(t.existe("ca"))
        self.assertFalse(t.existe("casas"))
        self.assertEqual(t.con_prefijo("ca"), ["cas", "casa", "caso"])
        self.assertEqual(t.con_prefijo(""), ["cas", "casa", "caso", "cosa", "perro"])
        self.assertEqual(t.con_prefijo("x"), [])
        self.assertEqual(Trie().con_prefijo(""), [])

    def test_trie_borrar_y_poda(self):
        t = Trie()
        t.insertar("casa")
        t.insertar("cas")
        self.assertTrue(t.borrar("casa"))
        self.assertTrue(t.existe("cas"))
        self.assertFalse(t.existe("casa"))
        self.assertFalse(t.borrar("casa"))
        self.assertEqual(t.raiz, {"c": {"a": {"s": {"$": True}}}})        # 'a' final podada
        self.assertTrue(t.borrar("cas"))
        self.assertEqual(t.raiz, {})
        self.assertFalse(t.borrar("zzz"))

    def test_trie_contra_set(self):
        for _ in range(100):
            t, s = Trie(), set()
            for _ in range(40):
                p = "".join(R.choice("ab") for _ in range(R.randint(1, 4)))
                if R.random() < 0.6:
                    t.insertar(p)
                    s.add(p)
                else:
                    self.assertEqual(t.borrar(p), p in s)
                    s.discard(p)
                self.assertEqual(t.con_prefijo(""), sorted(s))
            for p in ("a", "b", "ab", "ba", "bb", "aaa"):
                self.assertEqual(t.existe(p), p in s)
                self.assertEqual(t.con_prefijo(p), sorted(x for x in s if x.startswith(p)))

    def test_lru(self):
        c = LRU(2)
        c.poner(1, 1)
        c.poner(2, 2)
        self.assertEqual(c.obtener(1), 1)
        c.poner(3, 3)
        self.assertEqual(c.obtener(2), -1)
        c.poner(4, 4)
        self.assertEqual([c.obtener(1), c.obtener(3), c.obtener(4)], [-1, 3, 4])

    def test_lru_actualizar_refresca(self):
        c = LRU(2)
        c.poner("a", 1)
        c.poner("b", 2)
        c.poner("a", 10)
        c.poner("c", 3)
        self.assertEqual((c.obtener("a"), c.obtener("b")), (10, -1))

    def test_lru_contra_modelo(self):
        for _ in range(50):
            c, m = LRU(3), OrderedDict()
            for _ in range(100):
                k = R.randint(0, 5)
                if R.random() < 0.5:
                    c.poner(k, k)
                    m.pop(k, None)
                    m[k] = k
                    if len(m) > 3:
                        m.popitem(last=False)
                else:
                    esperado = m[k] if k in m else -1
                    if k in m:
                        m.move_to_end(k)
                    self.assertEqual(c.obtener(k), esperado)


class TestVersiones(unittest.TestCase):
    def test_parsear(self):
        self.assertEqual(parsear_version("1.2.3"), (1, 2, 3, ""))
        self.assertEqual(parsear_version("1.2.3-rc.1"), (1, 2, 3, "rc.1"))
        self.assertEqual(parsear_version("1.2.3+build5"), (1, 2, 3, ""))
        self.assertEqual(parsear_version("0.0.0-alpha+x.y"), (0, 0, 0, "alpha"))
        for malo in ["1.2", "01.2.3", "1.2.3.4", "v1.2.3", "a.b.c", "", "1.2.-3", "1.2.3-"]:
            with self.assertRaises(ValueError, msg=malo):
                parsear_version(malo)

    def test_comparar_orden_oficial_de_semver(self):
        # El ejemplo de semver.org: cada una es menor que la siguiente
        orden = ["1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta", "1.0.0-beta", "1.0.0-beta.2", "1.0.0-beta.11",
                 "1.0.0-rc.1", "1.0.0"]
        for i, a in enumerate(orden):
            for j, b in enumerate(orden):
                self.assertEqual(comparar_versiones(a, b), (i > j) - (i < j), (a, b))

    def test_comparar_basico(self):
        self.assertEqual(comparar_versiones("1.2.3", "1.2.3"), 0)
        self.assertEqual(comparar_versiones("1.2.3", "1.2.3+otro"), 0)
        self.assertEqual(comparar_versiones("1.10.0", "1.9.0"), 1)
        self.assertEqual(comparar_versiones("2.0.0", "10.0.0"), -1)
        self.assertEqual(comparar_versiones("1.0.0-rc.1", "1.0.0"), -1)
        self.assertEqual(comparar_versiones("0.0.1", "0.0.2"), -1)

    def test_comparar_es_total_y_antisimetrico(self):
        vs = ["1.0.0", "1.0.0-a", "1.0.0-1", "1.0.0-a.1", "0.9.9", "1.0.1", "1.0.0-1.2", "1.0.0-b"]
        for a in vs:
            for b in vs:
                self.assertEqual(comparar_versiones(a, b), -comparar_versiones(b, a))
        self.assertEqual(sorted(vs, key=functools.cmp_to_key(comparar_versiones))[0], "0.9.9")

    def test_siguiente_version(self):
        self.assertEqual(siguiente_version("1.2.3", ["fix: arregla"]), "1.2.4")
        self.assertEqual(siguiente_version("1.2.3", ["fix: x", "feat(api): y"]), "1.3.0")
        self.assertEqual(siguiente_version("1.2.3", ["feat: x", "refactor!: cambia contrato"]), "2.0.0")
        self.assertEqual(siguiente_version("1.2.3", ["chore: x\n\nBREAKING CHANGE: adios"]), "2.0.0")
        self.assertEqual(siguiente_version("1.2.3", ["docs: x", "chore: y", "test: z", "mensaje cualquiera"]), "1.2.3")
        self.assertEqual(siguiente_version("1.2.3", []), "1.2.3")
        self.assertEqual(siguiente_version("1.2.3", ["perf: mas rapido"]), "1.2.4")

    def test_siguiente_version_0x_y_prerelease(self):
        self.assertEqual(siguiente_version("0.4.1", ["feat!: rompe"]), "0.5.0")
        self.assertEqual(siguiente_version("0.4.1", ["feat: nuevo"]), "0.5.0")
        self.assertEqual(siguiente_version("1.2.3-rc.1", ["fix: algo"]), "1.2.3")
        self.assertEqual(siguiente_version("1.2.3-rc.1", ["docs: algo"]), "1.2.3-rc.1")

    def test_el_bang_solo_cuenta_en_la_primera_linea_y_con_formato(self):
        self.assertEqual(siguiente_version("1.0.0", ["fix: cuidado con el signo!: no es breaking"]), "1.0.1")
        self.assertEqual(siguiente_version("1.0.0", ["fix(core)!: si es breaking"]), "2.0.0")

    def test_changelog(self):
        commits = ["feat(api): endpoint de pagos", "fix: corrige redondeo", "chore: sube dependencias",
                   "feat!: nueva autenticacion", "perf(db): indice nuevo", "no sigue el formato", "docs: manual",
                   "fix: segundo arreglo\n\nBREAKING CHANGE: cambia el error"]
        esperado = ("### Cambios incompatibles\n- nueva autenticacion\n- segundo arreglo\n\n"
                    "### Funcionalidades\n- **api:** endpoint de pagos\n\n"
                    "### Correcciones\n- corrige redondeo\n- **db:** indice nuevo\n")
        self.assertEqual(generar_changelog(commits), esperado)

    def test_changelog_vacio_y_parcial(self):
        self.assertEqual(generar_changelog([]), "")
        self.assertEqual(generar_changelog(["chore: x", "docs: y"]), "")
        self.assertEqual(generar_changelog(["fix: a"]), "### Correcciones\n- a\n")


ADR_OK = """# ADR-007: Usar PostgreSQL como base de datos principal
Estado: aceptado
Fecha: 2026-03-01

## Contexto
Necesitamos transacciones ACID.

## Decisión
Usaremos PostgreSQL 16.

## Alternativas
- MongoDB: sin transacciones multi-documento maduras en su momento.
- SQLite: no escala a varios escritores.

## Consecuencias
Operar un servidor; ganamos SQL y extensiones.
"""
ALTS = "- MongoDB: sin transacciones multi-documento maduras en su momento.\n- SQLite: no escala a varios escritores.\n"
TODOS = ["sin_titulo", "sin_estado", "falta_contexto", "falta_decision", "falta_consecuencias", "sin_alternativas"]


class TestADRyCarga(unittest.TestCase):
    def test_adr_valido(self):
        self.assertEqual(validar_adr(ADR_OK), [])

    def test_adr_problemas(self):
        self.assertEqual(validar_adr(ADR_OK.replace("# ADR-007:", "# Decision:")), ["sin_titulo"])
        self.assertEqual(validar_adr(ADR_OK.replace("# ADR-007:", "# ADR-7:")), ["sin_titulo"])
        self.assertEqual(validar_adr(ADR_OK.replace("Estado: aceptado\n", "")), ["sin_estado"])
        self.assertEqual(validar_adr(ADR_OK.replace("aceptado", "quizas")), ["estado_invalido"])
        self.assertEqual(validar_adr(ADR_OK.replace("## Contexto", "## Antecedentes")), ["falta_contexto"])
        self.assertEqual(validar_adr(ADR_OK.replace("## Consecuencias", "## Notas")), ["falta_consecuencias"])
        self.assertEqual(validar_adr(ADR_OK.replace("## Decisión", "## Decision")), [])           # sin acento tambien vale
        self.assertEqual(validar_adr(ADR_OK.replace("## Decisión", "## Resolucion")), ["falta_decision"])

    def test_adr_alternativas(self):
        self.assertEqual(validar_adr(ADR_OK.replace(ALTS, "Ninguna.\n")), ["sin_alternativas"])
        self.assertEqual(validar_adr(ADR_OK.replace("## Alternativas\n" + ALTS + "\n", "")), ["sin_alternativas"])

    def test_adr_reemplazado(self):
        r = ADR_OK.replace("aceptado", "reemplazado")
        self.assertEqual(validar_adr(r), ["reemplazado_sin_referencia"])
        self.assertEqual(validar_adr(r.replace("Fecha:", "Reemplazado por: ADR-012\nFecha:")), [])

    def test_adr_varios_y_orden(self):
        self.assertEqual(validar_adr("hola"), TODOS)
        self.assertEqual(validar_adr(""), TODOS)

    def test_perfil_de_carga(self):
        r = perfil_de_carga([(10, 10), (20, 10), (10, 0)], paso=10)
        self.assertEqual(r, [(0, 0), (10, 10), (20, 10), (30, 10), (40, 0)])
        r2 = perfil_de_carga([(4, 8)], paso=1)
        self.assertEqual(r2, [(0, 0), (1, 2), (2, 4), (3, 6), (4, 8)])

    def test_perfil_salto_y_redondeo(self):
        self.assertEqual(perfil_de_carga([(0, 50), (2, 50)], paso=1), [(0, 50), (1, 50), (2, 50)])
        self.assertEqual([u for _, u in perfil_de_carga([(3, 10)], 1)], [0, 3, 7, 10])
        self.assertEqual(perfil_de_carga([], paso=1), [(0, 0)])

    def test_perfil_errores(self):
        for et, p in [([(5, 1)], 0), ([(5, 1)], -1), ([(-1, 1)], 1)]:
            with self.assertRaises(ValueError):
                perfil_de_carga(et, p)

    def test_perfil_continuo_y_acotado(self):
        et = [(30, 20), (60, 100), (15, 100), (30, 0)]
        r = perfil_de_carga(et, paso=5)
        self.assertEqual(r[0], (0, 0))
        self.assertEqual(r[-1], (135, 0))
        self.assertEqual(max(u for _, u in r), 100)
        self.assertEqual(dict(r)[30], 20)
        self.assertEqual(dict(r)[90], 100)
        for (_, a), (_, b) in zip(r, r[1:]):
            self.assertLessEqual(abs(a - b), 17)             # pendiente maxima: 100 usuarios en 30 s x paso 5 = 16,7


if __name__ == "__main__":
    unittest.main()
