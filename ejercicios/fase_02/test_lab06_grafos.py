import math
import random
import time
import unittest
from collections import deque

from lab06_grafos import (
    bfs_distancias, dfs_orden, componentes_conexas, orden_topologico,
    tiene_ciclo_dirigido, dijkstra, camino_minimo, kruskal, prim, a_estrella,
    islas,
)


def grafo_aleatorio_pesos(n, m, rnd, dirigido=True, maxw=20):
    g = {i: [] for i in range(n)}
    for _ in range(m):
        u, v, w = rnd.randrange(n), rnd.randrange(n), rnd.randint(0, maxw)
        g[u].append((v, w))
        if not dirigido:
            g[v].append((u, w))
    return g


def bellman_ford(g, origen):
    dist = {u: math.inf for u in g}
    dist[origen] = 0
    for _ in range(len(g)):
        for u in g:
            for v, w in g[u]:
                if dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w
    return {u: d for u, d in dist.items() if d != math.inf}


class TestRecorridos(unittest.TestCase):
    G = {1: [2, 3], 2: [4], 3: [4], 4: [], 5: [1]}

    def test_bfs(self):
        self.assertEqual(bfs_distancias(self.G, 1), {1: 0, 2: 1, 3: 1, 4: 2})
        self.assertEqual(bfs_distancias(self.G, 4), {4: 0})
        self.assertEqual(bfs_distancias({}, "x"), {"x": 0})

    def test_bfs_nodo_solo_vecino_y_ciclos(self):
        g = {"a": ["b"], "b": ["c", "a"]}                  # "c" sin clave propia
        self.assertEqual(bfs_distancias(g, "a"), {"a": 0, "b": 1, "c": 2})

    def test_bfs_vs_bellman_ford_unitario(self):
        rnd = random.Random(40)
        n = 60
        g = {i: [rnd.randrange(n) for _ in range(rnd.randint(0, 3))] for i in range(n)}
        gp = {u: [(v, 1) for v in vs] for u, vs in g.items()}
        self.assertEqual(bfs_distancias(g, 0), bellman_ford(gp, 0))

    def test_dfs_orden(self):
        self.assertEqual(dfs_orden(self.G, 1), [1, 2, 4, 3])
        self.assertEqual(dfs_orden(self.G, 5), [5, 1, 2, 4, 3])
        self.assertEqual(dfs_orden({1: [1, 2], 2: [1]}, 1), [1, 2])
        self.assertEqual(dfs_orden({}, 9), [9])

    def test_dfs_cadena_larga_sin_recursion(self):
        n = 20000
        g = {i: [i + 1] for i in range(n)}
        self.assertEqual(dfs_orden(g, 0), list(range(n + 1)))

    def test_componentes(self):
        g = {1: [2], 2: [1], 3: [4], 4: [], 5: []}
        comps = {frozenset(c) for c in componentes_conexas(g)}
        self.assertEqual(comps, {frozenset({1, 2}), frozenset({3, 4}), frozenset({5})})
        self.assertEqual(componentes_conexas({}), [])

    def test_componentes_aristas_en_un_solo_sentido(self):
        comps = {frozenset(c) for c in componentes_conexas({1: [2], 3: [2]})}
        self.assertEqual(comps, {frozenset({1, 2, 3})})

    def test_islas(self):
        mapa = ["11000", "11000", "00100", "00011"]
        self.assertEqual(islas(mapa), 3)
        self.assertEqual(islas([]), 0)
        self.assertEqual(islas(["000"]), 0)
        self.assertEqual(islas(["101", "010", "101"]), 5)      # diagonales NO conectan

    def test_islas_grande_sin_recursion(self):
        self.assertEqual(islas(["1" * 300] * 300), 1)
        tablero = ["".join("1" if (r + c) % 2 == 0 else "0" for c in range(300)) for r in range(300)]
        self.assertEqual(islas(tablero), 45000)


class TestDAG(unittest.TestCase):
    def _valido(self, g, orden):
        nodos = set(g) | {v for vs in g.values() for v in vs}
        self.assertEqual(sorted(orden, key=str), sorted(nodos, key=str))
        pos = {u: i for i, u in enumerate(orden)}
        for u, vs in g.items():
            for v in vs:
                self.assertLess(pos[u], pos[v], f"{u} debe ir antes que {v}")

    def test_topologico(self):
        g = {"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": [], "e": []}
        self._valido(g, orden_topologico(g))
        g2 = {1: [2], 2: [3]}                                   # 3 solo como vecino
        self.assertEqual(orden_topologico(g2), [1, 2, 3])
        self.assertEqual(orden_topologico({}), [])

    def test_topologico_ciclo(self):
        for g in ({1: [2], 2: [1]}, {1: [1]}, {1: [2], 2: [3], 3: [1], 4: []}):
            with self.assertRaises(ValueError):
                orden_topologico(g)

    def test_topologico_aleatorio(self):
        rnd = random.Random(41)
        n = 200
        perm = list(range(n))
        rnd.shuffle(perm)
        g = {u: [] for u in range(n)}
        for _ in range(600):
            a, b = sorted(rnd.sample(range(n), 2))
            g[perm[a]].append(perm[b])                           # siempre hacia "adelante"
        self._valido(g, orden_topologico(g))

    def test_ciclo(self):
        self.assertTrue(tiene_ciclo_dirigido({1: [2], 2: [3], 3: [1]}))
        self.assertTrue(tiene_ciclo_dirigido({1: [1]}))
        self.assertFalse(tiene_ciclo_dirigido({1: [2, 3], 2: [3], 3: []}))
        self.assertFalse(tiene_ciclo_dirigido({}))

    def test_ciclo_cadena_larga(self):
        n = 3000
        cadena = {i: [i + 1] for i in range(n)}
        self.assertFalse(tiene_ciclo_dirigido(cadena))
        cadena[n] = [0]
        self.assertTrue(tiene_ciclo_dirigido(cadena))


class TestCaminosMinimos(unittest.TestCase):
    G = {"A": [("B", 7), ("C", 9), ("F", 14)], "B": [("A", 7), ("C", 10), ("D", 15)],
         "C": [("A", 9), ("B", 10), ("D", 11), ("F", 2)], "D": [("B", 15), ("C", 11), ("E", 6)],
         "E": [("D", 6), ("F", 9)], "F": [("A", 14), ("C", 2), ("E", 9)]}

    def test_dijkstra_clasico(self):
        self.assertEqual(dijkstra(self.G, "A"), {"A": 0, "B": 7, "C": 9, "D": 20, "E": 20, "F": 11})

    def test_dijkstra_inalcanzables_y_nodo_sin_clave(self):
        g = {1: [(2, 5)], 3: [(1, 1)]}
        self.assertEqual(dijkstra(g, 1), {1: 0, 2: 5})

    def test_dijkstra_peso_negativo(self):
        with self.assertRaises(ValueError):
            dijkstra({1: [(2, -1)]}, 1)

    def test_dijkstra_pesos_cero_y_empates_no_comparables(self):
        g = {"a": [(object(), 1)]}
        # nodos no comparables entre sí: el heap no debe compararlos
        x, y = object(), object()
        g = {"s": [(x, 1), (y, 1)], x: [("t", 1)], y: [("t", 1)]}
        self.assertEqual(dijkstra(g, "s")["t"], 2)

    def test_dijkstra_vs_bellman_ford(self):
        rnd = random.Random(42)
        for _ in range(40):
            g = grafo_aleatorio_pesos(25, 80, rnd)
            self.assertEqual(dijkstra(g, 0), bellman_ford(g, 0))

    def test_dijkstra_grande(self):
        rnd = random.Random(43)
        g = grafo_aleatorio_pesos(20000, 100000, rnd, maxw=100)
        t0 = time.perf_counter()
        d = dijkstra(g, 0)
        self.assertGreater(len(d), 1000)
        self.assertLess(time.perf_counter() - t0, 4.0)

    def test_camino_minimo(self):
        self.assertEqual(camino_minimo(self.G, "A", "E"), (20, ["A", "C", "F", "E"]))
        self.assertEqual(camino_minimo(self.G, "A", "A"), (0, ["A"]))
        d, c = camino_minimo({1: [(2, 1)], 3: []}, 1, 3)
        self.assertEqual((d, c), (math.inf, []))

    def test_camino_minimo_consistente(self):
        rnd = random.Random(44)
        for _ in range(30):
            g = grafo_aleatorio_pesos(30, 100, rnd)
            todas = dijkstra(g, 0)
            for destino in range(30):
                d, camino = camino_minimo(g, 0, destino)
                if destino in todas:
                    self.assertEqual(d, todas[destino])
                    self.assertEqual(camino[0], 0)
                    self.assertEqual(camino[-1], destino)
                    costo = sum(min(w for v, w in g[a] if v == b) for a, b in zip(camino, camino[1:]))
                    self.assertEqual(costo, d)
                else:
                    self.assertEqual((d, camino), (math.inf, []))


class TestArbolesExpansion(unittest.TestCase):
    ARISTAS = [(1, 0, 1), (3, 0, 2), (3, 1, 2), (6, 1, 3), (4, 2, 3), (2, 2, 4), (5, 3, 4)]

    def test_kruskal(self):
        total, elegidas = kruskal(5, self.ARISTAS)
        self.assertEqual(total, 1 + 3 + 4 + 2)
        self.assertEqual(len(elegidas), 4)
        self.assertEqual(sum(w for w, _, _ in elegidas), total)

    def test_kruskal_bosque_y_vacio(self):
        total, elegidas = kruskal(4, [(5, 0, 1), (7, 2, 3)])
        self.assertEqual((total, len(elegidas)), (12, 2))
        self.assertEqual(kruskal(3, []), (0, []))
        self.assertEqual(kruskal(0, []), (0, []))

    def test_kruskal_ignora_ciclos(self):
        total, elegidas = kruskal(3, [(1, 0, 1), (1, 1, 2), (1, 0, 2), (9, 0, 0)])
        self.assertEqual((total, len(elegidas)), (2, 2))

    def test_prim_y_kruskal_coinciden(self):
        rnd = random.Random(45)
        for _ in range(40):
            n = rnd.randint(2, 30)
            aristas = [(rnd.randint(1, 50), i, rnd.randrange(i)) for i in range(1, n)]   # conexo
            aristas += [(rnd.randint(1, 50), rnd.randrange(n), rnd.randrange(n)) for _ in range(n * 2)]
            g = {i: [] for i in range(n)}
            for w, u, v in aristas:
                if u != v:
                    g[u].append((v, w))
                    g[v].append((u, w))
            self.assertEqual(prim(g, 0), kruskal(n, aristas)[0])

    def test_prim_basico(self):
        g = {0: [(1, 1), (2, 3)], 1: [(0, 1), (2, 3), (3, 6)], 2: [(0, 3), (1, 3), (3, 4), (4, 2)],
             3: [(1, 6), (2, 4), (4, 5)], 4: [(2, 2), (3, 5)]}
        self.assertEqual(prim(g, 0), 10)
        self.assertEqual(prim({7: []}, 7), 0)
        self.assertEqual(prim({}, 7), 0)

    def test_prim_solo_su_componente(self):
        g = {0: [(1, 2)], 1: [(0, 2)], 2: [(3, 9)], 3: [(2, 9)]}
        self.assertEqual(prim(g, 0), 2)


def bfs_grid(mapa, inicio, meta):
    f, c = len(mapa), len(mapa[0])
    if mapa[inicio[0]][inicio[1]] == "#" or mapa[meta[0]][meta[1]] == "#":
        return -1
    dist = {inicio: 0}
    cola = deque([inicio])
    while cola:
        r, cc = cola.popleft()
        if (r, cc) == meta:
            return dist[(r, cc)]
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (r + dr, cc + dc)
            if 0 <= n[0] < f and 0 <= n[1] < c and mapa[n[0]][n[1]] != "#" and n not in dist:
                dist[n] = dist[(r, cc)] + 1
                cola.append(n)
    return -1


class TestAEstrella(unittest.TestCase):
    def test_casos(self):
        mapa = ["....",
                ".##.",
                "...."]
        self.assertEqual(a_estrella(mapa, (0, 0), (2, 3)), 5)
        self.assertEqual(a_estrella(mapa, (0, 0), (0, 0)), 0)
        self.assertEqual(a_estrella(["..#.", "..#."], (0, 0), (0, 3)), -1)
        self.assertEqual(a_estrella(["#."], (0, 0), (0, 1)), -1)
        self.assertEqual(a_estrella([".#"], (0, 0), (0, 1)), -1)

    def test_vs_bfs_aleatorio(self):
        rnd = random.Random(46)
        for _ in range(150):
            f, c = rnd.randint(1, 12), rnd.randint(1, 12)
            mapa = ["".join("#" if rnd.random() < 0.3 else "." for _ in range(c)) for _ in range(f)]
            ini, meta = (rnd.randrange(f), rnd.randrange(c)), (rnd.randrange(f), rnd.randrange(c))
            self.assertEqual(a_estrella(mapa, ini, meta), bfs_grid(mapa, ini, meta), (mapa, ini, meta))

    def test_mapa_grande(self):
        rnd = random.Random(47)
        mapa = ["".join("#" if rnd.random() < 0.2 else "." for _ in range(250)) for _ in range(250)]
        mapa[0] = "." + mapa[0][1:]
        mapa[-1] = mapa[-1][:-1] + "."
        t0 = time.perf_counter()
        r = a_estrella(mapa, (0, 0), (249, 249))
        self.assertEqual(r, bfs_grid(mapa, (0, 0), (249, 249)))
        self.assertLess(time.perf_counter() - t0, 5.0)


if __name__ == "__main__":
    unittest.main()
