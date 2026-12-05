import itertools
import random
import unittest

from lab02_consistencia import (AlmacenQuorum, GContador, LWWRegistro, ORSet, PNContador, RelojLamport,
                                SinQuorum, fusionar_hermanos, vv_comparar, vv_fusionar, vv_incrementar)


class TestLamport(unittest.TestCase):
    def test_tick_y_enviar(self):
        r = RelojLamport()
        self.assertEqual(r.valor, 0)
        self.assertEqual(r.tick(), 1)
        self.assertEqual(r.enviar(), 2)
        self.assertEqual(r.valor, 2)

    def test_recibir_salta_al_futuro(self):
        r = RelojLamport()
        self.assertEqual(r.recibir(10), 11)
        self.assertEqual(r.recibir(3), 12)       # un mensaje "viejo" igual avanza el reloj

    def test_causalidad_en_un_intercambio(self):
        a, b = RelojLamport(), RelojLamport()
        for _ in range(5):
            a.tick()
        t_envio = a.enviar()
        t_recep = b.recibir(t_envio)
        self.assertLess(t_envio, t_recep)

    def test_monotono_en_ejecucion_aleatoria(self):
        rnd = random.Random(3)
        relojes = [RelojLamport() for _ in range(4)]
        ultimo = [0] * 4
        for _ in range(500):
            i, j = rnd.randrange(4), rnd.randrange(4)
            if rnd.random() < 0.5:
                t = relojes[i].enviar()
                self.assertGreater(t, ultimo[i])
                ultimo[i] = t
                if i != j:
                    t2 = relojes[j].recibir(t)
                    self.assertGreater(t2, t)
                    self.assertGreater(t2, ultimo[j])
                    ultimo[j] = t2
            else:
                ultimo[i] = relojes[i].tick()

    def test_no_implica_causalidad_inversa(self):
        # dos eventos concurrentes pueden tener cualquier orden de marcas
        a, b = RelojLamport(), RelojLamport()
        for _ in range(3):
            a.tick()
        self.assertLess(b.tick(), a.valor)      # b va "antes" en marca sin haber causalidad


class TestVectores(unittest.TestCase):
    def test_incrementar_no_muta(self):
        v = {"a": 1}
        w = vv_incrementar(v, "b")
        self.assertEqual(v, {"a": 1})
        self.assertEqual(w, {"a": 1, "b": 1})
        self.assertEqual(vv_incrementar(w, "a"), {"a": 2, "b": 1})

    def test_fusionar_maximo(self):
        self.assertEqual(vv_fusionar({"a": 2, "b": 1}, {"b": 3, "c": 1}), {"a": 2, "b": 3, "c": 1})
        self.assertEqual(vv_fusionar({}, {}), {})

    def test_comparar_casos(self):
        self.assertEqual(vv_comparar({"a": 1}, {"a": 1}), "igual")
        self.assertEqual(vv_comparar({}, {"a": 0}), "igual")             # ausente = 0
        self.assertEqual(vv_comparar({"a": 1}, {"a": 2}), "antes")
        self.assertEqual(vv_comparar({"a": 1}, {"a": 1, "b": 1}), "antes")
        self.assertEqual(vv_comparar({"a": 2, "b": 1}, {"a": 1}), "despues")
        self.assertEqual(vv_comparar({"a": 1}, {"b": 1}), "concurrente")
        self.assertEqual(vv_comparar({"a": 2, "b": 1}, {"a": 1, "b": 2}), "concurrente")

    def test_antisimetria_y_orden_parcial(self):
        rnd = random.Random(9)
        inv = {"antes": "despues", "despues": "antes", "igual": "igual", "concurrente": "concurrente"}
        vs = [{k: rnd.randint(0, 3) for k in "abc" if rnd.random() < 0.8} for _ in range(40)]
        for x, y in itertools.product(vs, vs):
            self.assertEqual(vv_comparar(x, y), inv[vv_comparar(y, x)])
        for x, y, z in itertools.product(vs[:15], repeat=3):          # transitividad
            if vv_comparar(x, y) == "antes" and vv_comparar(y, z) == "antes":
                self.assertEqual(vv_comparar(x, z), "antes")

    def test_fusion_es_cota_superior(self):
        rnd = random.Random(2)
        for _ in range(100):
            x = {k: rnd.randint(0, 4) for k in "abc"}
            y = {k: rnd.randint(0, 4) for k in "abc"}
            m = vv_fusionar(x, y)
            self.assertIn(vv_comparar(x, m), ("antes", "igual"))
            self.assertIn(vv_comparar(y, m), ("antes", "igual"))

    def test_escenario_dynamo(self):
        # a escribe; luego b y c actualizan SIN ver la escritura del otro -> hermanos
        v0 = vv_incrementar({}, "a")
        vb = vv_incrementar(v0, "b")
        vc = vv_incrementar(v0, "c")
        self.assertEqual(vv_comparar(vb, vc), "concurrente")
        hermanos = fusionar_hermanos([(v0, "inicial"), (vb, "B"), (vc, "C")])
        self.assertEqual([val for _, val in hermanos], ["B", "C"])      # 'inicial' esta dominado
        resuelto = vv_incrementar(vv_fusionar(vb, vc), "a")
        self.assertEqual(fusionar_hermanos([(vb, "B"), (vc, "C"), (resuelto, "BC")]), [(resuelto, "BC")])

    def test_hermanos_duplicados_y_vacios(self):
        self.assertEqual(fusionar_hermanos([]), [])
        v = {"a": 1}
        self.assertEqual(len(fusionar_hermanos([(v, "x"), ({"a": 1}, "x")])), 1)
        self.assertEqual(len(fusionar_hermanos([(v, "x"), ({"a": 1}, "y")])), 2)   # mismo vector, otro valor


class TestLWW(unittest.TestCase):
    def test_gana_la_marca_mayor(self):
        a, b = LWWRegistro("a"), LWWRegistro("b")
        a.asignar("x", 5)
        b.asignar("y", 7)
        a.fusionar(b)
        b.fusionar(a)
        self.assertEqual((a.valor, b.valor), ("y", "y"))

    def test_empate_se_resuelve_por_nodo(self):
        a, b = LWWRegistro("a"), LWWRegistro("b")
        a.asignar("x", 5)
        b.asignar("y", 5)
        a.fusionar(b)
        b.fusionar(a)
        self.assertEqual(a.valor, b.valor)
        self.assertEqual(a.valor, "y")                 # 'b' > 'a'

    def test_escritura_antigua_se_ignora(self):
        r = LWWRegistro("a")
        r.asignar("nuevo", 10)
        r.asignar("viejo", 3)
        self.assertEqual(r.valor, "nuevo")

    def test_ts_cero_valido_e_inicial_none(self):
        r = LWWRegistro("a")
        self.assertIsNone(r.valor)
        r.asignar("v", 0)
        self.assertEqual(r.valor, "v")

    def test_idempotente_y_conmutativo(self):
        rnd = random.Random(1)
        for _ in range(50):
            a, b = LWWRegistro("a"), LWWRegistro("b")
            a.asignar("A", rnd.randint(0, 5))
            b.asignar("B", rnd.randint(0, 5))
            x, y = LWWRegistro("x"), LWWRegistro("y")
            x.fusionar(a), x.fusionar(b), x.fusionar(b)
            y.fusionar(b), y.fusionar(a)
            self.assertEqual(x.valor, y.valor)

    def test_lww_pierde_escrituras_concurrentes(self):
        # propiedad, no bug: con relojes desordenados la escritura 'mas reciente de verdad' puede perderse
        a, b = LWWRegistro("a"), LWWRegistro("b")
        a.asignar("primera", 100)          # reloj de a adelantado
        b.asignar("segunda", 50)           # ocurre despues en la realidad, pero marca menor
        a.fusionar(b)
        self.assertEqual(a.valor, "primera")


class TestContadores(unittest.TestCase):
    def test_g_basico(self):
        a, b = GContador("a"), GContador("b")
        a.incrementar(), a.incrementar(3), b.incrementar(2)
        a.fusionar(b)
        b.fusionar(a)
        self.assertEqual((a.valor, b.valor), (6, 6))

    def test_g_no_decrece(self):
        with self.assertRaises(ValueError):
            GContador("a").incrementar(-1)

    def test_g_fusion_idempotente(self):
        a, b = GContador("a"), GContador("b")
        b.incrementar(4)
        for _ in range(5):
            a.fusionar(b)
        self.assertEqual(a.valor, 4)

    def test_g_fusion_no_retrocede(self):
        a, b = GContador("a"), GContador("a")        # misma identidad, b con estado viejo
        a.incrementar(5)
        b.incrementar(2)
        a.fusionar(b)
        self.assertEqual(a.valor, 5)

    def test_pn(self):
        a, b = PNContador("a"), PNContador("b")
        a.incrementar(10)
        b.decrementar(3)
        a.fusionar(b), b.fusionar(a)
        self.assertEqual((a.valor, b.valor), (7, 7))
        a.decrementar(20)
        self.assertEqual(a.valor, -13)

    def test_convergencia_con_orden_de_fusion_aleatorio(self):
        for semilla in range(20):
            rnd = random.Random(semilla)
            reps = [PNContador(f"n{i}") for i in range(4)]
            esperado = 0
            for _ in range(60):
                r = rnd.choice(reps)
                if rnd.random() < 0.6:
                    n = rnd.randint(1, 5)
                    r.incrementar(n)
                    esperado += n
                else:
                    n = rnd.randint(1, 3)
                    r.decrementar(n)
                    esperado -= n
                if rnd.random() < 0.3:
                    a, b = rnd.sample(reps, 2)
                    a.fusionar(b)
            for _ in range(3):                      # rondas de gossip hasta converger
                for a, b in itertools.permutations(reps, 2):
                    a.fusionar(b)
            self.assertEqual({r.valor for r in reps}, {esperado})


class TestORSet(unittest.TestCase):
    def test_basico(self):
        s = ORSet("a")
        s.agregar("x")
        self.assertIn("x", s)
        s.quitar("x")
        self.assertNotIn("x", s)
        self.assertEqual(s.elementos(), set())
        with self.assertRaises(KeyError):
            s.quitar("x")
        with self.assertRaises(KeyError):
            s.quitar("nunca")

    def test_re_agregar_despues_de_quitar(self):
        s = ORSet("a")
        s.agregar("x"), s.quitar("x"), s.agregar("x")
        self.assertIn("x", s)

    def test_adicion_concurrente_gana_al_borrado(self):
        a, b = ORSet("a"), ORSet("b")
        a.agregar("x")
        b.fusionar(a)                    # b ya conoce el x de a
        a.quitar("x")                    # a lo borra...
        b.agregar("x")                   # ...mientras b lo vuelve a agregar (concurrente)
        a.fusionar(b), b.fusionar(a)
        self.assertIn("x", a)
        self.assertIn("x", b)

    def test_borrado_observado_se_propaga(self):
        a, b = ORSet("a"), ORSet("b")
        a.agregar("x")
        b.fusionar(a)
        b.quitar("x")
        a.fusionar(b)
        self.assertNotIn("x", a)

    def test_propiedades_semirreticulo(self):
        rnd = random.Random(4)

        def estado(r):
            return ({e: frozenset(t) for e, t in r._altas.items()}, frozenset(r._lapidas))

        for _ in range(40):
            reps = [ORSet(n) for n in "abc"]
            for _ in range(25):
                r = rnd.choice(reps)
                e = rnd.choice("pqr")
                if rnd.random() < 0.6:
                    r.agregar(e)
                elif e in r:
                    r.quitar(e)
                if rnd.random() < 0.3:
                    a, b = rnd.sample(reps, 2)
                    a.fusionar(b)
            x, y = ORSet("x"), ORSet("y")
            for r in reps:
                x.fusionar(r)
            for r in reversed(reps):
                y.fusionar(r)
                y.fusionar(r)                        # idempotencia
            self.assertEqual(x.elementos(), y.elementos())
            self.assertEqual(estado(x), estado(y))

    def test_fusion_no_modifica_al_otro(self):
        a, b = ORSet("a"), ORSet("b")
        b.agregar("z")
        a.fusionar(b)
        a.quitar("z")
        self.assertIn("z", b)


class TestQuorum(unittest.TestCase):
    def test_validacion(self):
        for args in ((0, 1, 1), (3, 0, 1), (3, 1, 4), (3, 4, 1)):
            with self.assertRaises(ValueError):
                AlmacenQuorum(*args)

    def test_fuerte(self):
        self.assertTrue(AlmacenQuorum(3, 2, 2).fuerte)
        self.assertFalse(AlmacenQuorum(3, 1, 1).fuerte)
        self.assertFalse(AlmacenQuorum(4, 2, 2).fuerte)

    def test_lectura_fresca_con_r_mas_w_mayor_que_n(self):
        s = AlmacenQuorum(5, 3, 3)
        for v in range(10):
            s.escribir("k", v)
            self.assertEqual(s.leer("k", reparar=False), v)

    def test_lectura_obsoleta_con_r1_w1(self):
        s = AlmacenQuorum(3, 1, 1)
        s.escribir("k", "nuevo")                 # solo llega a la replica 0
        self.assertIsNone(s.leer("k", reparar=False))      # lee la replica 2: aun no lo tiene

    def test_cualquier_patron_de_caidas_conserva_frescura(self):
        rnd = random.Random(11)
        s = AlmacenQuorum(5, 3, 3)
        ultimo = None
        for v in range(300):
            s.caer(rnd.randrange(5)) if rnd.random() < 0.4 else s.levantar(rnd.randrange(5))
            try:
                if rnd.random() < 0.5:
                    s.escribir("k", v)
                    ultimo = v
                else:
                    self.assertEqual(s.leer("k", reparar=rnd.random() < 0.5), ultimo)
            except SinQuorum:
                pass

    def test_sin_quorum(self):
        s = AlmacenQuorum(3, 2, 2)
        s.caer(0), s.caer(1)
        with self.assertRaises(SinQuorum):
            s.escribir("k", 1)
        with self.assertRaises(SinQuorum):
            s.leer("k")
        s.levantar(0)
        self.assertEqual(s.escribir("k", 1), 1)

    def test_escritura_fallida_no_deja_rastro(self):
        s = AlmacenQuorum(3, 2, 3)
        s.caer(2)
        with self.assertRaises(SinQuorum):
            s.escribir("k", "x")
        s.levantar(2)
        self.assertEqual([s.replica(i) for i in range(3)], [{}, {}, {}])
        self.assertEqual(s.escribir("k", "y"), 1)        # la version no se consumio en vano

    def test_reparacion_en_lectura(self):
        s = AlmacenQuorum(3, 3, 1)               # R=3: la lectura toca todas
        s.escribir("k", "v")                     # solo en la replica 0
        self.assertEqual(s.replica(1), {})
        self.assertEqual(s.leer("k"), "v")
        self.assertTrue(all(s.replica(i) == {"k": (1, "v")} for i in range(3)))

    def test_sin_reparacion_no_toca_replicas(self):
        s = AlmacenQuorum(3, 3, 1)
        s.escribir("k", "v")
        s.leer("k", reparar=False)
        self.assertEqual(s.replica(1), {})

    def test_replica_devuelve_copia(self):
        s = AlmacenQuorum(3, 2, 2)
        s.escribir("k", "v")
        s.replica(0).clear()
        self.assertIn("k", s.replica(0))

    def test_anti_entropia(self):
        s = AlmacenQuorum(4, 1, 1)
        s.escribir("a", 1)
        s.escribir("b", 2)
        s.caer(3)
        s.anti_entropia()
        for i in range(3):
            self.assertEqual(s.replica(i), {"a": (1, 1), "b": (2, 2)})
        self.assertEqual(s.replica(3), {})                # la caida no se sincroniza

    def test_clave_inexistente(self):
        self.assertIsNone(AlmacenQuorum(3, 2, 2).leer("no"))

    def test_gana_la_version_mayor_entre_las_consultadas(self):
        s = AlmacenQuorum(3, 3, 2)
        s.escribir("k", "v1")                     # replicas 0,1
        s.caer(0)
        s.escribir("k", "v2")                     # replicas 1,2
        s.levantar(0)
        self.assertEqual(s.leer("k"), "v2")


if __name__ == "__main__":
    unittest.main()
