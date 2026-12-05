import random
import unittest
from collections import Counter

from lab01_particionado import (AnilloHash, FiltroBloom, MenosConexiones, PotenciaDeDos,
                                RoundRobinPonderado, fraccion_reasignada, hash_estable, rendezvous)

CLAVES = [f"usuario:{i}" for i in range(20000)]


class TestHashEstable(unittest.TestCase):
    def test_valor_conocido(self):
        # SHA-256("a") empieza por ca978112ca1bbdca
        self.assertEqual(hash_estable("a"), 0xCA978112CA1BBDCA)

    def test_determinista_y_rango(self):
        for c in ("", "x", "ñandú", 42, "x" * 1000):
            self.assertEqual(hash_estable(c), hash_estable(c))
            self.assertTrue(0 <= hash_estable(c) < 2 ** 64)

    def test_int_y_str_equivalentes(self):
        self.assertEqual(hash_estable(42), hash_estable("42"))


class TestAnillo(unittest.TestCase):
    def test_vacio(self):
        with self.assertRaises(LookupError):
            AnilloHash().nodo_para("k")
        with self.assertRaises(LookupError):
            AnilloHash().nodos_para("k", 2)

    def test_un_nodo_recibe_todo(self):
        a = AnilloHash(["solo"])
        self.assertTrue(all(a.nodo_para(c) == "solo" for c in CLAVES[:200]))

    def test_determinista_entre_instancias(self):
        a = AnilloHash(["a", "b", "c"])
        b = AnilloHash(["c", "a", "b"])         # orden de alta distinto
        for c in CLAVES[:500]:
            self.assertEqual(a.nodo_para(c), b.nodo_para(c))

    def test_duplicados_y_quitar_inexistente(self):
        a = AnilloHash(["a"])
        with self.assertRaises(ValueError):
            a.agregar("a")
        with self.assertRaises(KeyError):
            a.quitar("zzz")
        with self.assertRaises(ValueError):
            AnilloHash(vnodos=0)

    def test_nodos_y_len(self):
        a = AnilloHash(["b", "a", "c"])
        self.assertEqual(a.nodos, ["a", "b", "c"])
        self.assertEqual(len(a), 3)
        a.quitar("b")
        self.assertEqual(a.nodos, ["a", "c"])
        self.assertEqual(len(a), 2)

    def test_reparto_equilibrado_con_vnodos(self):
        a = AnilloHash([f"n{i}" for i in range(5)], vnodos=200)
        cuenta = Counter(a.nodo_para(c) for c in CLAVES)
        media = len(CLAVES) / 5
        for nodo, k in cuenta.items():
            self.assertLess(abs(k - media) / media, 0.25, (nodo, k))

    def test_pocos_vnodos_reparte_peor(self):
        def desv(v):
            a = AnilloHash([f"n{i}" for i in range(5)], vnodos=v)
            c = Counter(a.nodo_para(x) for x in CLAVES)
            return max(c.values()) - min(c.values())
        self.assertGreater(desv(1), desv(300))

    def test_agregar_nodo_mueve_poco_y_solo_hacia_el_nuevo(self):
        a = AnilloHash([f"n{i}" for i in range(10)], vnodos=150)
        antes = {c: a.nodo_para(c) for c in CLAVES}
        a.agregar("nuevo")
        despues = {c: a.nodo_para(c) for c in CLAVES}
        movidas = [c for c in CLAVES if antes[c] != despues[c]]
        self.assertTrue(all(despues[c] == "nuevo" for c in movidas))   # nadie se mueve entre viejos
        frac = len(movidas) / len(CLAVES)
        self.assertTrue(0.04 < frac < 0.16, frac)                       # ~1/11 = 9 %

    def test_quitar_nodo_solo_reasigna_sus_claves(self):
        a = AnilloHash([f"n{i}" for i in range(8)], vnodos=100)
        antes = {c: a.nodo_para(c) for c in CLAVES[:5000]}
        a.quitar("n3")
        for c, viejo in antes.items():
            nuevo = a.nodo_para(c)
            if viejo != "n3":
                self.assertEqual(nuevo, viejo)
            else:
                self.assertNotEqual(nuevo, "n3")

    def test_modulo_mueve_casi_todo(self):
        viejos = [f"n{i}" for i in range(10)]
        nuevos = viejos + ["n10"]
        f = fraccion_reasignada(CLAVES, lambda c: viejos[hash_estable(c) % 10], lambda c: nuevos[hash_estable(c) % 11])
        self.assertGreater(f, 0.85)

    def test_fraccion_reasignada_bordes(self):
        self.assertEqual(fraccion_reasignada([], str, str), 0.0)
        self.assertEqual(fraccion_reasignada([1, 2], lambda c: 0, lambda c: 1), 1.0)
        self.assertEqual(fraccion_reasignada([1, 2], lambda c: 0, lambda c: 0), 0.0)

    def test_replicas_distintas_y_primero_coincide(self):
        a = AnilloHash([f"n{i}" for i in range(6)], vnodos=50)
        for c in CLAVES[:300]:
            reps = a.nodos_para(c, 3)
            self.assertEqual(len(reps), 3)
            self.assertEqual(len(set(reps)), 3)
            self.assertEqual(reps[0], a.nodo_para(c))

    def test_replicas_mas_que_nodos(self):
        a = AnilloHash(["a", "b"], vnodos=10)
        self.assertEqual(sorted(a.nodos_para("k", 5)), ["a", "b"])

    def test_replicas_sobreviven_a_la_caida_del_primario(self):
        a = AnilloHash([f"n{i}" for i in range(6)], vnodos=50)
        for c in CLAVES[:200]:
            primario, segundo, _ = a.nodos_para(c, 3)
            b = AnilloHash([n for n in a.nodos if n != primario], vnodos=50)
            self.assertEqual(b.nodo_para(c), segundo)


class TestRendezvous(unittest.TestCase):
    NODOS = [f"n{i}" for i in range(8)]

    def test_determinista_e_independiente_del_orden(self):
        for c in CLAVES[:200]:
            self.assertEqual(rendezvous(c, self.NODOS), rendezvous(c, list(reversed(self.NODOS))))

    def test_n_resultados_ordenados_y_distintos(self):
        r = rendezvous("k", self.NODOS, n=3)
        self.assertEqual(len(r), 3)
        self.assertEqual(len(set(r)), 3)
        self.assertEqual(r[0], rendezvous("k", self.NODOS)[0])
        self.assertEqual(len(rendezvous("k", self.NODOS, n=99)), 8)

    def test_quitar_nodo_solo_mueve_sus_claves(self):
        sin = [n for n in self.NODOS if n != "n2"]
        for c in CLAVES[:3000]:
            antes = rendezvous(c, self.NODOS)[0]
            despues = rendezvous(c, sin)[0]
            if antes != "n2":
                self.assertEqual(antes, despues)
            else:
                self.assertNotEqual(despues, "n2")

    def test_equilibrio(self):
        cuenta = Counter(rendezvous(c, self.NODOS)[0] for c in CLAVES)
        media = len(CLAVES) / 8
        self.assertTrue(all(abs(k - media) / media < 0.12 for k in cuenta.values()), cuenta)

    def test_sin_nodos(self):
        self.assertEqual(rendezvous("k", []), [])


class TestBloom(unittest.TestCase):
    def test_tamano_optimo_conocido(self):
        self.assertEqual(FiltroBloom.tamano_optimo(1000, 0.01), (9586, 7))
        m, k = FiltroBloom.tamano_optimo(1, 0.5)
        self.assertGreaterEqual(k, 1)
        self.assertGreaterEqual(m, 1)

    def test_validacion(self):
        for args in ((0, 0.1), (10, 0), (10, 1), (10, 1.5)):
            with self.assertRaises(ValueError):
                FiltroBloom(*args)

    def test_sin_falsos_negativos(self):
        f = FiltroBloom(5000, 0.01)
        elementos = [f"id-{i}" for i in range(5000)]
        for e in elementos:
            f.agregar(e)
        self.assertTrue(all(e in f for e in elementos))
        self.assertEqual(len(f), 5000)

    def test_falsos_positivos_acotados(self):
        f = FiltroBloom(5000, 0.01)
        for i in range(5000):
            f.agregar(f"in-{i}")
        fp = sum(1 for i in range(20000) if f"out-{i}" in f) / 20000
        self.assertLess(fp, 0.02)           # el objetivo es 1 %; 2 % da margen estadistico
        self.assertGreater(fp, 0.0)         # un filtro al 100 % de capacidad SI da algunos

    def test_vacio_no_contiene_nada(self):
        f = FiltroBloom(100)
        self.assertFalse(any(f"x{i}" in f for i in range(1000)))
        self.assertEqual(len(f), 0)
        self.assertEqual(f.tasa_estimada(), 0.0)

    def test_tasa_estimada_crece_y_se_acerca_al_objetivo(self):
        f = FiltroBloom(2000, 0.01)
        previa = 0.0
        for i in range(2000):
            f.agregar(i)
            if i % 500 == 499:
                self.assertGreater(f.tasa_estimada(), previa)
                previa = f.tasa_estimada()
        self.assertAlmostEqual(f.tasa_estimada(), 0.01, delta=0.004)

    def test_mas_precision_usa_mas_bits(self):
        self.assertGreater(FiltroBloom(1000, 0.001).m, FiltroBloom(1000, 0.1).m)

    def test_tipos_distintos_mismo_texto(self):
        f = FiltroBloom(100)
        f.agregar(7)
        self.assertIn("7", f)       # se hashea str(elemento)


class TestRoundRobin(unittest.TestCase):
    def test_secuencia_de_nginx(self):
        rr = RoundRobinPonderado({"a": 5, "b": 1, "c": 1})
        self.assertEqual([rr.siguiente() for _ in range(7)], list("aabacaa"))

    def test_proporcion_exacta_por_ciclo(self):
        pesos = {"x": 4, "y": 2, "z": 1}
        rr = RoundRobinPonderado(pesos)
        for _ in range(5):
            ciclo = Counter(rr.siguiente() for _ in range(sum(pesos.values())))
            self.assertEqual(dict(ciclo), pesos)

    def test_sin_rafagas_largas(self):
        rr = RoundRobinPonderado({"a": 5, "b": 1, "c": 1})
        seq = [rr.siguiente() for _ in range(70)]
        maxrun = run = 1
        for p, q in zip(seq, seq[1:]):
            run = run + 1 if p == q else 1
            maxrun = max(maxrun, run)
        # a a b a c a a | a a b a c a a: la unica racha larga es la del empalme de dos ciclos (4);
        # un round robin ingenuo ponderado daria aaaaabc, es decir, rachas de 5.
        self.assertLessEqual(maxrun, 4)

    def test_pesos_iguales_es_round_robin(self):
        rr = RoundRobinPonderado({"a": 1, "b": 1, "c": 1})
        self.assertEqual([rr.siguiente() for _ in range(6)], list("abcabc"))

    def test_un_solo_servidor(self):
        rr = RoundRobinPonderado({"u": 3})
        self.assertEqual({rr.siguiente() for _ in range(10)}, {"u"})

    def test_validacion(self):
        for pesos in ({}, {"a": 0}, {"a": -1}, {"a": 1.5}):
            with self.assertRaises(ValueError):
                RoundRobinPonderado(pesos)

    def test_no_comparte_estado_con_el_dict_original(self):
        pesos = {"a": 1, "b": 1}
        rr = RoundRobinPonderado(pesos)
        pesos["a"] = 100
        self.assertEqual(Counter(rr.siguiente() for _ in range(10)), {"a": 5, "b": 5})


class TestMenosConexiones(unittest.TestCase):
    def test_reparte_y_desempata_por_orden(self):
        lb = MenosConexiones(["a", "b", "c"])
        self.assertEqual([lb.adquirir() for _ in range(6)], list("abcabc"))

    def test_prefiere_el_liberado(self):
        lb = MenosConexiones(["a", "b"])
        lb.adquirir(), lb.adquirir(), lb.adquirir()        # a:2 b:1
        lb.liberar("a")
        lb.liberar("a")                                    # a:0 b:1
        self.assertEqual(lb.adquirir(), "a")
        self.assertEqual(lb.activas("a"), 1)

    def test_errores(self):
        lb = MenosConexiones(["a"])
        with self.assertRaises(ValueError):
            lb.liberar("a")
        with self.assertRaises(KeyError):
            lb.liberar("zz")
        with self.assertRaises(ValueError):
            MenosConexiones([])

    def test_cargas_desiguales_se_compensan(self):
        lb = MenosConexiones(["lento", "rapido"])
        # 'lento' retiene sus conexiones; 'rapido' las libera enseguida
        conteo = Counter()
        for _ in range(100):
            s = lb.adquirir()
            conteo[s] += 1
            if s == "rapido":
                lb.liberar(s)
        self.assertGreater(conteo["rapido"], 90)


class TestPotenciaDeDos(unittest.TestCase):
    def test_validacion(self):
        with self.assertRaises(ValueError):
            PotenciaDeDos(["solo"])

    def test_total_conservado(self):
        p = PotenciaDeDos(list("abcde"), random.Random(1))
        for _ in range(1000):
            p.asignar()
        self.assertEqual(sum(p.carga().values()), 1000)

    def test_mejor_que_una_opcion_al_azar(self):
        servidores = [f"s{i}" for i in range(20)]
        n = 20000
        p2 = PotenciaDeDos(servidores, random.Random(7))
        for _ in range(n):
            p2.asignar()
        rnd = random.Random(7)
        una = Counter(rnd.choice(servidores) for _ in range(n))
        media = n / 20
        self.assertLess(max(p2.carga().values()) - media, 8)
        self.assertGreater(max(una.values()) - media, 3 * (max(p2.carga().values()) - media))

    def test_reproducible_con_semilla(self):
        a = PotenciaDeDos(list("abcd"), random.Random(5))
        b = PotenciaDeDos(list("abcd"), random.Random(5))
        self.assertEqual([a.asignar() for _ in range(50)], [b.asignar() for _ in range(50)])

    def test_nunca_elige_al_mas_cargado_de_los_dos(self):
        p = PotenciaDeDos(["a", "b"], random.Random(0))
        for _ in range(200):
            antes = p.carga()
            elegido = p.asignar()
            otro = "b" if elegido == "a" else "a"
            self.assertLessEqual(antes[elegido], antes[otro])


if __name__ == "__main__":
    unittest.main()
