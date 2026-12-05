import json
import random
import sqlite3
import threading
import time
import unittest

import lab06_saas as L


class Reloj:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t


# ------------------------------ FakeRedis ----------------------------------------
class TestFakeRedis(unittest.TestCase):
    def setUp(self):
        self.r = Reloj()
        self.db = L.FakeRedis(self.r)

    def test_set_get_y_conversion_a_str(self):
        self.assertTrue(self.db.set("a", 5))
        self.assertEqual(self.db.get("a"), "5")
        self.assertIsNone(self.db.get("nada"))
        self.assertTrue(self.db.exists("a"))
        self.assertFalse(self.db.exists("nada"))

    def test_ttl_y_expiracion(self):
        self.db.set("a", "x", ex=10)
        self.assertEqual(self.db.ttl("a"), 10)
        self.r.t += 3.2
        self.assertEqual(self.db.ttl("a"), 7)                      # redondeo hacia arriba
        self.r.t += 6.8
        self.assertIsNone(self.db.get("a"))
        self.assertEqual(self.db.ttl("a"), -2)
        self.assertFalse(self.db.exists("a"))

    def test_ttl_codigos(self):
        self.db.set("a", 1)
        self.assertEqual(self.db.ttl("a"), -1)
        self.assertEqual(self.db.ttl("zzz"), -2)

    def test_set_borra_el_ttl_previo(self):
        self.db.set("a", 1, ex=5)
        self.db.set("a", 2)
        self.r.t += 100
        self.assertEqual(self.db.get("a"), "2")

    def test_ex_invalido(self):
        for ex in (0, -1):
            with self.assertRaises(ValueError):
                self.db.set("a", 1, ex=ex)

    def test_nx(self):
        self.assertTrue(self.db.set("l", "yo", nx=True))
        self.assertFalse(self.db.set("l", "otro", nx=True))
        self.assertEqual(self.db.get("l"), "yo")
        self.db.set("l2", "v", ex=1, nx=True)
        self.r.t += 2
        self.assertTrue(self.db.set("l2", "nuevo", nx=True))        # el vencido cuenta como inexistente

    def test_delete(self):
        self.db.set("a", 1); self.db.set("b", 2); self.db.set("c", 3, ex=1)
        self.r.t += 5
        self.assertEqual(self.db.delete("a", "b", "c", "zzz"), 2)   # "c" ya había vencido
        self.assertEqual(self.db.keys(), [])

    def test_incr(self):
        self.assertEqual(self.db.incr("n"), 1)
        self.assertEqual(self.db.incr("n", 5), 6)
        self.assertEqual(self.db.incr("n", -10), -4)
        self.assertEqual(self.db.get("n"), "-4")
        self.db.set("t", "abc")
        with self.assertRaises(ValueError):
            self.db.incr("t")

    def test_incr_conserva_ttl(self):
        self.db.incr("c")
        self.db.expire("c", 30)
        self.r.t += 10
        self.db.incr("c")
        self.assertEqual(self.db.ttl("c"), 20)

    def test_expire(self):
        self.assertFalse(self.db.expire("no", 5))
        self.db.set("a", 1)
        self.assertTrue(self.db.expire("a", 5))
        self.assertEqual(self.db.ttl("a"), 5)
        self.assertTrue(self.db.expire("a", 0))                     # <=0 borra
        self.assertFalse(self.db.exists("a"))

    def test_keys_con_patron(self):
        for k in ("user:1", "user:2", "sesion:1", "user:10"):
            self.db.set(k, 1)
        self.db.set("user:caduca", 1, ex=1)
        self.r.t += 2
        self.assertEqual(self.db.keys("user:*"), ["user:1", "user:10", "user:2"])
        self.assertEqual(self.db.keys("user:?"), ["user:1", "user:2"])
        self.assertEqual(self.db.keys(), ["sesion:1", "user:1", "user:10", "user:2"])

    def test_hashes(self):
        self.assertEqual(self.db.hset("h", "a", 1), 1)
        self.assertEqual(self.db.hset("h", "a", 2), 0)
        self.db.hset("h", "b", "x")
        self.assertEqual(self.db.hget("h", "a"), "2")
        self.assertIsNone(self.db.hget("h", "zzz"))
        self.assertIsNone(self.db.hget("nada", "a"))
        self.assertEqual(self.db.hgetall("h"), {"a": "2", "b": "x"})
        self.assertEqual(self.db.hgetall("nada"), {})
        self.assertEqual(self.db.hincrby("h", "n", 3), 3)
        self.assertEqual(self.db.hincrby("h", "n", 2), 5)
        with self.assertRaises(ValueError):
            self.db.hincrby("h", "b")
        copia = self.db.hgetall("h")
        copia["a"] = "mutado"
        self.assertEqual(self.db.hget("h", "a"), "2")               # hgetall devuelve copia

    def test_listas_como_cola(self):
        self.assertEqual(self.db.rpush("q", 1, 2), 2)
        self.assertEqual(self.db.rpush("q", "tres"), 3)
        self.assertEqual(self.db.llen("q"), 3)
        self.assertEqual([self.db.lpop("q") for _ in range(3)], ["1", "2", "tres"])
        self.assertIsNone(self.db.lpop("q"))
        self.assertEqual(self.db.llen("q"), 0)
        self.assertFalse(self.db.exists("q"))                       # vacía = no existe

    def test_wrongtype(self):
        self.db.set("s", 1)
        self.db.hset("h", "a", 1)
        self.db.rpush("l", 1)
        for op in (lambda: self.db.hget("s", "a"), lambda: self.db.rpush("s", 1), lambda: self.db.get("h"),
                   lambda: self.db.incr("l"), lambda: self.db.lpop("h"), lambda: self.db.hset("l", "a", 1)):
            with self.assertRaises(TypeError):
                op()

    def test_set_sobrescribe_otro_tipo(self):
        self.db.hset("h", "a", 1)
        self.db.set("h", "texto")
        self.assertEqual(self.db.get("h"), "texto")

    def test_hilos_incr_atomico(self):
        def hilo():
            for _ in range(500):
                self.db.incr("c")
        hs = [threading.Thread(target=hilo) for _ in range(8)]
        [h.start() for h in hs]
        [h.join() for h in hs]
        self.assertEqual(self.db.get("c"), "4000")


# ------------------------------ Cache-aside ---------------------------------------
class TestCacheAside(unittest.TestCase):
    def setUp(self):
        self.r = Reloj()
        self.db = L.FakeRedis(self.r)
        self.c = L.CacheAside(self.db, ttl=60, ttl_negativo=5)

    def test_acierto_y_fallo(self):
        n = []
        cargar = lambda: n.append(1) or {"id": 7, "tags": ["a", "ñ"]}    # noqa: E731
        self.assertEqual(self.c.obtener("u:7", cargar), {"id": 7, "tags": ["a", "ñ"]})
        self.assertEqual(self.c.obtener("u:7", cargar), {"id": 7, "tags": ["a", "ñ"]})
        self.assertEqual(len(n), 1)
        self.assertEqual((self.c.aciertos, self.c.fallos), (1, 1))
        self.assertEqual(self.db.ttl("cache:u:7"), 60)

    def test_tipos_json_validos(self):
        for v in (0, False, "", [], {}, 3.5, "x"):
            self.c.invalidar("k")
            self.assertEqual(self.c.obtener("k", lambda v=v: v), v)
            self.assertEqual(self.c.obtener("k", lambda: "NO SE DEBE LLAMAR"), v)   # 0/""/False cuentan como dato

    def test_expira_y_recarga(self):
        n = []
        self.c.obtener("k", lambda: n.append(1) or 1)
        self.r.t += 61
        self.c.obtener("k", lambda: n.append(1) or 2)
        self.assertEqual(len(n), 2)

    def test_cache_negativa(self):
        n = []
        self.assertIsNone(self.c.obtener("no", lambda: n.append(1)))
        self.assertIsNone(self.c.obtener("no", lambda: n.append(1)))
        self.assertEqual(len(n), 1)
        self.assertEqual(self.db.ttl("cache:no"), 5)                 # TTL corto
        self.r.t += 6
        self.c.obtener("no", lambda: n.append(1))
        self.assertEqual(len(n), 2)

    def test_error_no_se_cachea(self):
        def malo():
            raise RuntimeError("bd caída")
        for _ in range(2):
            with self.assertRaises(RuntimeError):
                self.c.obtener("k", malo)
        self.assertFalse(self.db.exists("cache:k"))
        self.assertEqual(self.c.obtener("k", lambda: "ya sí"), "ya sí")   # el lock quedó libre

    def test_no_serializable_no_se_cachea(self):
        with self.assertRaises(TypeError):
            self.c.obtener("k", lambda: {1, 2})
        self.assertFalse(self.db.exists("cache:k"))

    def test_invalidar_y_actualizar(self):
        self.c.obtener("a", lambda: 1)
        self.c.obtener("b", lambda: 2)
        self.assertEqual(self.c.invalidar("a", "b", "c"), 2)
        self.c.actualizar("a", {"nuevo": True})
        self.assertEqual(self.c.obtener("a", lambda: "no"), {"nuevo": True})
        self.assertEqual(self.db.ttl("cache:a"), 60)

    def test_prefijo(self):
        c2 = L.CacheAside(self.db, prefijo="v2:")
        c2.obtener("x", lambda: 1)
        self.assertEqual(self.db.keys(), ["v2:x"])

    def test_estampida_una_sola_carga(self):
        llamadas, soltar = [], threading.Event()

        def lento():
            llamadas.append(1)
            soltar.wait(2)
            return "valor"

        resultados = []
        hilos = [threading.Thread(target=lambda: resultados.append(self.c.obtener("caliente", lento))) for _ in range(16)]
        [h.start() for h in hilos]
        time.sleep(0.2)
        soltar.set()
        [h.join() for h in hilos]
        self.assertEqual(len(llamadas), 1)
        self.assertEqual(resultados, ["valor"] * 16)
        self.assertEqual(self.c.fallos, 1)
        self.assertEqual(self.c.aciertos, 15)

    def test_claves_distintas_no_se_bloquean_entre_si(self):
        entra_a, sale_a = threading.Event(), threading.Event()

        def lenta_a():
            entra_a.set()
            sale_a.wait(3)
            return "A"

        h = threading.Thread(target=lambda: self.c.obtener("a", lenta_a))
        h.start()
        entra_a.wait(2)
        t0 = time.perf_counter()
        self.assertEqual(self.c.obtener("b", lambda: "B"), "B")      # no espera a "a"
        self.assertLess(time.perf_counter() - t0, 1.0)
        sale_a.set()
        h.join()


class TestRedisPatrones(unittest.TestCase):
    def setUp(self):
        self.r = Reloj()
        self.db = L.FakeRedis(self.r)

    def test_ventana_fija(self):
        res = [L.limite_ventana_fija(self.db, "ip1", 3, 60) for _ in range(5)]
        self.assertEqual(res, [(True, 2), (True, 1), (True, 0), (False, 0), (False, 0)])
        self.assertEqual(self.db.ttl("rl:ip1"), 60)
        self.assertEqual(L.limite_ventana_fija(self.db, "ip2", 3, 60), (True, 2))     # claves independientes
        self.r.t += 61
        self.assertEqual(L.limite_ventana_fija(self.db, "ip1", 3, 60), (True, 2))     # ventana nueva

    def test_ventana_fija_repara_clave_sin_ttl(self):
        self.db.set("rl:x", 5)                                      # quedó sin TTL por un fallo previo
        L.limite_ventana_fija(self.db, "x", 3, 30)
        self.assertEqual(self.db.ttl("rl:x"), 30)

    def test_ventana_fija_no_reinicia_ttl_en_cada_llamada(self):
        L.limite_ventana_fija(self.db, "k", 10, 60)
        self.r.t += 30
        L.limite_ventana_fija(self.db, "k", 10, 60)
        self.assertEqual(self.db.ttl("rl:k"), 30)

    def test_lock_exclusivo(self):
        t1 = L.adquirir_lock(self.db, "job", 10)
        self.assertIsNotNone(t1)
        self.assertIsNone(L.adquirir_lock(self.db, "job", 10))
        self.assertTrue(L.liberar_lock(self.db, "job", t1))
        self.assertIsNotNone(L.adquirir_lock(self.db, "job", 10))

    def test_tokens_unicos(self):
        a = L.adquirir_lock(self.db, "a", 10)
        b = L.adquirir_lock(self.db, "b", 10)
        self.assertNotEqual(a, b)
        self.assertEqual(len(a), 16)
        self.assertEqual(L.adquirir_lock(self.db, "c", 10, token="fijo"), "fijo")

    def test_lock_expirado_lo_puede_tomar_otro_y_el_viejo_no_lo_libera(self):
        viejo = L.adquirir_lock(self.db, "job", 5)
        self.r.t += 6                                               # el dueño viejo tardó demasiado
        nuevo = L.adquirir_lock(self.db, "job", 5)
        self.assertIsNotNone(nuevo)
        self.assertFalse(L.liberar_lock(self.db, "job", viejo))     # no puede borrar el lock ajeno
        self.assertEqual(self.db.get("lock:job"), nuevo)
        self.assertTrue(L.liberar_lock(self.db, "job", nuevo))

    def test_liberar_lock_inexistente(self):
        self.assertFalse(L.liberar_lock(self.db, "nada", "x"))

    def test_un_solo_ganador_entre_hilos(self):
        ganadores = []

        def hilo():
            t = L.adquirir_lock(self.db, "unico", 100)
            if t:
                ganadores.append(t)

        hs = [threading.Thread(target=hilo) for _ in range(20)]
        [h.start() for h in hs]
        [h.join() for h in hs]
        self.assertEqual(len(ganadores), 1)


# ------------------------------ Pagos ---------------------------------------------
class TestPago(unittest.TestCase):
    def test_camino_feliz(self):
        p = L.Pago("p1", 10_000).autorizar().capturar()
        self.assertEqual((p.estado, p.capturado, p.neto), ("capturado", 10_000, 10_000))
        p.reembolsar(2_500)
        self.assertEqual((p.estado, p.reembolsado, p.neto), ("reembolsado_parcial", 2_500, 7_500))
        p.reembolsar(7_500)
        self.assertEqual((p.estado, p.neto), ("reembolsado", 0))
        self.assertEqual([h[0] for h in p.historial],
                         ["creado", "autorizado", "capturado", "reembolsado_parcial", "reembolsado"])
        self.assertEqual(p.historial[3][1], 2_500)

    def test_captura_parcial(self):
        p = L.Pago("p", 1000).autorizar().capturar(600)
        self.assertEqual(p.capturado, 600)
        with self.assertRaises(ValueError):
            p.reembolsar(601)                                       # solo se puede devolver lo capturado
        p.reembolsar(600)
        self.assertEqual(p.estado, "reembolsado")

    def test_transiciones_invalidas(self):
        def nuevo(*pasos):
            p = L.Pago("x", 100)
            for paso in pasos:
                getattr(p, paso)() if paso != "capturar" else p.capturar()
            return p
        casos = [
            (nuevo(), "capturar"), (nuevo(), "anular"), (nuevo("autorizar"), "autorizar"),
            (nuevo("autorizar", "anular"), "capturar"), (nuevo("autorizar", "capturar"), "anular"),
            (nuevo("autorizar", "capturar"), "fallar"), (nuevo("fallar"), "autorizar"),
            (nuevo("fallar"), "fallar"), (nuevo("autorizar", "anular"), "fallar"),
        ]
        for p, op in casos:
            antes = (p.estado, list(p.historial))
            with self.assertRaises(L.TransicionInvalida, msg=f"{antes[0]}.{op}"):
                getattr(p, op)()
            self.assertEqual((p.estado, p.historial), antes)         # un fallo no cambia nada
        with self.assertRaises(L.TransicionInvalida):
            L.Pago("x", 100).reembolsar(1)
        with self.assertRaises(L.TransicionInvalida):
            L.Pago("x", 100).autorizar().reembolsar(1)

    def test_fallar_desde_creado_y_autorizado(self):
        self.assertEqual(L.Pago("x", 1).fallar().estado, "fallido")
        self.assertEqual(L.Pago("x", 1).autorizar().fallar().estado, "fallido")

    def test_anular(self):
        self.assertEqual(L.Pago("x", 1).autorizar().anular().estado, "anulado")

    def test_montos_invalidos(self):
        for m in (0, -5, 1.5, "100", True, None):
            with self.assertRaises(ValueError, msg=repr(m)):
                L.Pago("x", m)
        p = L.Pago("x", 1000).autorizar()
        for m in (0, -1, 1001, 1.5, True, "5"):
            with self.assertRaises(ValueError, msg=repr(m)):
                p.capturar(m)
        self.assertEqual(p.estado, "autorizado")
        p.capturar()
        for m in (0, -1, 1001, 2.5, True):
            with self.assertRaises(ValueError, msg=repr(m)):
                p.reembolsar(m)
        self.assertEqual((p.estado, p.reembolsado), ("capturado", 0))

    def test_reembolso_que_excede_lo_restante(self):
        p = L.Pago("x", 1000).autorizar().capturar().reembolsar(400)
        with self.assertRaises(ValueError):
            p.reembolsar(601)
        p.reembolsar(600)
        with self.assertRaises(L.TransicionInvalida):
            p.reembolsar(1)                                          # ya está todo devuelto

    def test_invariante_en_fuzz(self):
        rnd = random.Random(3)
        for _ in range(300):
            p = L.Pago("x", rnd.randint(1, 5000)).autorizar().capturar()
            while True:
                m = rnd.randint(1, p.capturado)
                try:
                    p.reembolsar(m)
                except ValueError:
                    continue
                except L.TransicionInvalida:
                    break
                self.assertLessEqual(p.reembolsado, p.capturado)
                self.assertEqual(p.neto, p.capturado - p.reembolsado)
            self.assertEqual((p.estado, p.neto), ("reembolsado", 0))


class TestDinero(unittest.TestCase):
    def test_repartir_ejemplos(self):
        self.assertEqual(L.repartir(100, [1, 1, 1]), [34, 33, 33])
        self.assertEqual(L.repartir(10, [1, 1]), [5, 5])
        self.assertEqual(L.repartir(1, [1, 1, 1]), [1, 0, 0])
        self.assertEqual(L.repartir(0, [3, 4]), [0, 0])
        self.assertEqual(L.repartir(100, [50, 30, 20]), [50, 30, 20])
        self.assertEqual(L.repartir(7, [0, 3, 0, 4]), [0, 3, 0, 4])
        self.assertEqual(L.repartir(10, [1, 2]), [3, 7])

    def test_repartir_resto_mayor_no_solo_el_primero(self):
        # 10 * [1,1,1,3]/6: exactos 1.67,1.67,1.67,5 -> sobran 2: van a los DOS primeros
        self.assertEqual(L.repartir(10, [1, 1, 1, 3]), [2, 2, 1, 5])
        self.assertEqual(L.repartir(5, [2, 2, 1]), [2, 2, 1])
        self.assertEqual(L.repartir(3, [1, 5]), [1, 2])               # resto: 0.5 vs 2.5 -> 2.5 gana el centavo extra

    def test_repartir_propiedades(self):
        rnd = random.Random(9)
        for _ in range(2000):
            n = rnd.randint(1, 8)
            pesos = [rnd.randint(0, 20) for _ in range(n)]
            if sum(pesos) == 0:
                pesos[0] = 1
            monto = rnd.randint(0, 10**9)
            partes = L.repartir(monto, pesos)
            self.assertEqual(sum(partes), monto)
            total = sum(pesos)
            for parte, peso in zip(partes, pesos):
                exacto = monto * peso / total
                self.assertLess(abs(parte - exacto), 1.0 + 1e-6)
                if peso == 0:
                    self.assertEqual(parte, 0)

    def test_repartir_invalido(self):
        for args in ((-1, [1]), (10, []), (10, [0, 0]), (10, [-1, 2])):
            with self.assertRaises(ValueError, msg=args):
                L.repartir(*args)

    def test_comision(self):
        self.assertEqual(L.calcular_comision(10_000, 290), 290)       # 2,9 % de $100,00
        self.assertEqual(L.calcular_comision(1, 5000), 1)             # 0,5 -> half-up
        self.assertEqual(L.calcular_comision(1, 4999), 0)
        self.assertEqual(L.calcular_comision(333, 250), 8)            # 8,325 -> 8
        self.assertEqual(L.calcular_comision(0, 300), 0)
        self.assertEqual(L.calcular_comision(10**12, 1), 10**8)
        for args in ((-1, 10), (10, -1)):
            with self.assertRaises(ValueError):
                L.calcular_comision(*args)

    def test_conciliar(self):
        libro = [("a", 100), ("b", 200), ("c", 300), ("d", 400)]
        prov = [("b", 200), ("c", 350), ("e", 500), ("d", 400)]
        self.assertEqual(L.conciliar(libro, prov), {
            "coinciden": 2, "solo_libro": ["a"], "solo_proveedor": ["e"], "monto_distinto": [("c", 300, 350)]})
        self.assertEqual(L.conciliar([], []), {"coinciden": 0, "solo_libro": [], "solo_proveedor": [], "monto_distinto": []})
        self.assertEqual(L.conciliar(libro, libro)["coinciden"], 4)

    def test_conciliar_ids_repetidos(self):
        with self.assertRaises(ValueError):
            L.conciliar([("a", 1), ("a", 1)], [])
        with self.assertRaises(ValueError):
            L.conciliar([], [("a", 1), ("a", 2)])


# ------------------------------ Webhooks -------------------------------------------
SEC = b"whsec_prueba_123"


class TestWebhookFirma(unittest.TestCase):
    P = b'{"id":"evt_1","tipo":"pago.capturado"}'

    def test_ida_y_vuelta(self):
        cab = L.firmar_webhook(SEC, self.P, 1000)
        self.assertRegex(cab, r"^t=1000,v1=[0-9a-f]{64}$")
        self.assertTrue(L.verificar_webhook(SEC, self.P, cab, 1000))
        self.assertTrue(L.verificar_webhook(SEC, self.P, cab, 1300))                 # justo en el borde
        self.assertTrue(L.verificar_webhook(SEC, self.P, cab, 700))

    def test_vector_hmac(self):
        import hashlib, hmac
        esperado = hmac.new(SEC, b"1000." + self.P, hashlib.sha256).hexdigest()
        self.assertEqual(L.firmar_webhook(SEC, self.P, 1000), f"t=1000,v1={esperado}")

    def test_replay_fuera_de_tolerancia(self):
        cab = L.firmar_webhook(SEC, self.P, 1000)
        for ahora in (1301, 699, 10_000):
            with self.assertRaises(L.FirmaInvalida):
                L.verificar_webhook(SEC, self.P, cab, ahora)
        self.assertTrue(L.verificar_webhook(SEC, self.P, cab, 1500, tolerancia=600))

    def test_payload_o_secreto_alterado(self):
        cab = L.firmar_webhook(SEC, self.P, 1000)
        for payload, secreto in ((self.P + b" ", SEC), (self.P.replace(b"evt_1", b"evt_2"), SEC), (self.P, b"otro")):
            with self.assertRaises(L.FirmaInvalida):
                L.verificar_webhook(secreto, payload, cab, 1000)

    def test_timestamp_atado_a_la_firma(self):
        cab = L.firmar_webhook(SEC, self.P, 1000)
        retocada = cab.replace("t=1000", "t=1100")                    # intentar "refrescar" una firma vieja
        with self.assertRaises(L.FirmaInvalida):
            L.verificar_webhook(SEC, self.P, retocada, 1100)

    def test_rotacion_de_secretos_varias_v1(self):
        viejo = L.firmar_webhook(b"viejo", self.P, 1000).split("v1=")[1]
        nuevo = L.firmar_webhook(SEC, self.P, 1000).split("v1=")[1]
        self.assertTrue(L.verificar_webhook(SEC, self.P, f"t=1000,v1={viejo},v1={nuevo}", 1000))
        self.assertTrue(L.verificar_webhook(SEC, self.P, f"v1={nuevo}, t=1000", 1000))      # orden y espacios libres
        with self.assertRaises(L.FirmaInvalida):
            L.verificar_webhook(SEC, self.P, f"t=1000,v1={viejo}", 1000)

    def test_cabeceras_mal_formadas(self):
        firma = L.firmar_webhook(SEC, self.P, 1000).split("v1=")[1]
        malas = ["", "basura", "t=1000", f"v1={firma}", f"t=abc,v1={firma}", f"t=,v1={firma}", "t=1000,v1=", f"t=1000;v1={firma}",
                 None, 123, f"t=1000,v1={firma[:-1]}"]
        for m in malas:
            with self.assertRaises(L.FirmaInvalida, msg=repr(m)):
                L.verificar_webhook(SEC, self.P, m, 1000)
        with self.assertRaises(L.FirmaInvalida):
            L.verificar_webhook(SEC, "no es bytes", L.firmar_webhook(SEC, self.P, 1000), 1000)


class TestProcesadorWebhooks(unittest.TestCase):
    def setUp(self):
        self.r = Reloj(5000)
        self.p = L.ProcesadorWebhooks(SEC, self.r)
        self.vistos = []

        @self.p.registrar("pago.capturado")
        def capturado(ev):
            self.vistos.append(ev["id"])

    def enviar(self, evento, ts=None):
        payload = json.dumps(evento).encode()
        return self.p.procesar(payload, L.firmar_webhook(SEC, payload, int(self.r() if ts is None else ts)))

    def test_procesa_una_vez(self):
        ev = {"id": "evt_1", "tipo": "pago.capturado", "datos": {"monto": 5}}
        self.assertEqual(self.enviar(ev), "procesado")
        self.assertEqual(self.enviar(ev), "duplicado")
        self.assertEqual(self.vistos, ["evt_1"])
        self.assertEqual(self.p.procesados, {"evt_1"})

    def test_tipo_sin_manejador_se_ignora_sin_marcar(self):
        ev = {"id": "evt_9", "tipo": "cliente.creado"}
        self.assertEqual(self.enviar(ev), "ignorado")
        self.assertEqual(self.p.procesados, set())
        self.assertEqual(self.enviar(ev), "ignorado")

    def test_firma_invalida_no_ejecuta_nada(self):
        payload = json.dumps({"id": "e", "tipo": "pago.capturado"}).encode()
        for cab in (L.firmar_webhook(b"otro", payload, 5000), L.firmar_webhook(SEC, payload, 1)):
            with self.assertRaises(L.FirmaInvalida):
                self.p.procesar(payload, cab)
        self.assertEqual(self.vistos, [])

    def test_payload_invalido_firmado(self):
        for payload in (b"{no json", b"[]", b'{"tipo":"x"}', b'{"id":1,"tipo":"x"}', b'{"id":"a"}', b'"texto"'):
            with self.assertRaises(ValueError, msg=payload):
                self.p.procesar(payload, L.firmar_webhook(SEC, payload, 5000))

    def test_si_el_manejador_falla_se_puede_reintentar(self):
        intentos = []

        @self.p.registrar("pago.fallido")
        def fallido(ev):
            intentos.append(1)
            if len(intentos) == 1:
                raise RuntimeError("bd caída")

        ev = {"id": "evt_f", "tipo": "pago.fallido"}
        with self.assertRaises(RuntimeError):
            self.enviar(ev)
        self.assertNotIn("evt_f", self.p.procesados)
        self.assertEqual(self.enviar(ev), "procesado")                 # el reintento del proveedor sí corre
        self.assertEqual(self.enviar(ev), "duplicado")
        self.assertEqual(len(intentos), 2)

    def test_entregas_concurrentes_del_mismo_evento(self):
        ejecuciones = []

        @self.p.registrar("lento")
        def lento(ev):
            time.sleep(0.05)
            ejecuciones.append(ev["id"])

        resultados = []
        ev = {"id": "evt_c", "tipo": "lento"}
        hs = [threading.Thread(target=lambda: resultados.append(self.enviar(ev))) for _ in range(8)]
        [h.start() for h in hs]
        [h.join() for h in hs]
        self.assertEqual(ejecuciones, ["evt_c"])
        self.assertEqual(sorted(resultados), ["duplicado"] * 7 + ["procesado"])

    def test_integracion_con_la_maquina_de_pagos(self):
        pagos = {"pi_1": L.Pago("pi_1", 5000).autorizar()}

        @self.p.registrar("pago.capturado.v2")
        def cap(ev):
            pagos[ev["datos"]["pago"]].capturar(ev["datos"]["monto"])

        ev = {"id": "evt_x", "tipo": "pago.capturado.v2", "datos": {"pago": "pi_1", "monto": 5000}}
        self.enviar(ev)
        self.enviar(ev)                                                # duplicado: no intenta capturar dos veces
        self.assertEqual((pagos["pi_1"].estado, pagos["pi_1"].capturado), ("capturado", 5000))


# ------------------------------ Multi-tenant -----------------------------------------
class TestTenantHost(unittest.TestCase):
    def test_extraccion(self):
        f = lambda h: L.tenant_desde_host(h, "app.com")             # noqa: E731
        self.assertEqual(f("acme.app.com"), "acme")
        self.assertEqual(f("ACME.App.COM"), "acme")
        self.assertEqual(f("acme.app.com:8443"), "acme")
        self.assertEqual(f("acme.app.com."), "acme")
        self.assertEqual(f("mi-empresa-2.app.com"), "mi-empresa-2")
        self.assertEqual(f("  acme.app.com  "), "acme")

    def test_rechazos(self):
        f = lambda h: L.tenant_desde_host(h, "app.com")             # noqa: E731
        for malo in ("app.com", "www.app.com", "api.app.com", "admin.app.com", "a.b.app.com", "acme.evil.com",
                     "acmeapp.com", "acme.app.com.evil.com", "-x.app.com", "x-.app.com", "ac_me.app.com",
                     ".app.com", "", "ñandú.app.com", "a" * 31 + ".app.com", None, 5, "evil.com/.app.com"):
            self.assertIsNone(f(malo), repr(malo))
        self.assertEqual(f("a" * 30 + ".app.com"), "a" * 30)
        self.assertEqual(f("a.app.com"), "a")

    def test_reservados_personalizados(self):
        self.assertIsNone(L.tenant_desde_host("blog.app.com", "app.com", reservados=("blog",)))
        self.assertEqual(L.tenant_desde_host("www.app.com", "app.com", reservados=()), "www")

    def test_es_slug(self):
        for ok in ("a", "ab", "a-b", "a1", "1a", "x" * 30):
            self.assertTrue(L.es_slug(ok), ok)
        for mal in ("", "-a", "a-", "A", "a b", "a_b", "x" * 31, None, 5, "a.b"):
            self.assertFalse(L.es_slug(mal), repr(mal))


class TestRepoTareas(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.executescript(L.esquema_tareas())
        self.addCleanup(self.conn.close)
        self.a, self.b = L.RepoTareas(self.conn, "acme"), L.RepoTareas(self.conn, "globex")

    def test_esquema(self):
        cols = [r[1] for r in self.conn.execute("PRAGMA table_info(tareas)")]
        self.assertEqual(cols, ["id", "tenant_id", "titulo", "hecho"])
        idx = [r[1] for r in self.conn.execute("PRAGMA index_list(tareas)")]
        self.assertIn("ix_tareas_tenant", idx)
        self.assertEqual([r[2] for r in self.conn.execute("PRAGMA index_info(ix_tareas_tenant)")], ["tenant_id", "id"])

    def test_crud_basico(self):
        t = self.a.crear("  comprar leche  ")
        self.assertEqual(t, {"id": t["id"], "titulo": "comprar leche", "hecho": False})
        self.assertEqual(self.a.obtener(t["id"]), t)
        self.assertEqual(self.a.marcar_hecha(t["id"])["hecho"], True)
        self.assertEqual(self.a.listar(solo_pendientes=True), [])
        self.assertEqual(len(self.a.listar()), 1)
        self.assertTrue(self.a.borrar(t["id"]))
        self.assertFalse(self.a.borrar(t["id"]))

    def test_aislamiento_total(self):
        ta, tb = self.a.crear("de acme"), self.b.crear("de globex")
        self.assertEqual([t["titulo"] for t in self.a.listar()], ["de acme"])
        self.assertEqual([t["titulo"] for t in self.b.listar()], ["de globex"])
        # adivinar ids del otro tenant no sirve y es indistinguible de "no existe"
        with self.assertRaises(L.TareaNoEncontrada):
            self.a.obtener(tb["id"])
        with self.assertRaises(L.TareaNoEncontrada):
            self.a.marcar_hecha(tb["id"])
        with self.assertRaises(L.TareaNoEncontrada):
            self.a.obtener(99999)
        self.assertFalse(self.a.borrar(tb["id"]))
        self.assertEqual(self.b.obtener(tb["id"])["hecho"], False)      # intacta
        self.assertEqual(len(self.b.listar()), 1)

    def test_listar_ordenado_y_filtro(self):
        ids = [self.a.crear(f"t{i}")["id"] for i in range(5)]
        self.b.crear("x")
        self.a.marcar_hecha(ids[1])
        self.assertEqual([t["id"] for t in self.a.listar()], ids)
        self.assertEqual([t["id"] for t in self.a.listar(True)], [ids[0], ids[2], ids[3], ids[4]])

    def test_validaciones(self):
        for malo in ("", "   ", "x" * 101, None, 5):
            with self.assertRaises(ValueError, msg=repr(malo)):
                self.a.crear(malo)
        self.assertEqual(len(self.a.crear("x" * 100)["titulo"]), 100)
        for tenant in ("", "Acme", "a b", "'; DROP TABLE tareas;--", None, "-x"):
            with self.assertRaises(ValueError, msg=repr(tenant)):
                L.RepoTareas(self.conn, tenant)

    def test_inyeccion_en_titulo_es_solo_texto(self):
        t = self.a.crear("x'); DELETE FROM tareas; --")
        self.assertEqual(self.a.obtener(t["id"])["titulo"], "x'); DELETE FROM tareas; --")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM tareas").fetchone()[0], 1)

    def test_ninguna_consulta_olvida_el_tenant(self):
        # Mutación: si alguna consulta pierde "AND tenant_id", este escenario lo detecta.
        for i in range(3):
            self.b.crear(f"b{i}")
        ids_b = [t["id"] for t in self.b.listar()]
        for i in ids_b:
            self.assertFalse(self.a.borrar(i))
            with self.assertRaises(L.TareaNoEncontrada):
                self.a.marcar_hecha(i)
        self.assertEqual([t["hecho"] for t in self.b.listar()], [False] * 3)
        self.assertEqual(self.a.listar(), [])


if __name__ == "__main__":
    unittest.main()
