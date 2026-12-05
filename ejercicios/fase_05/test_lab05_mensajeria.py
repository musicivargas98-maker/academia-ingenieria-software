import random
import sqlite3
import threading
import unittest
from collections import Counter, defaultdict

from lab05_mensajeria import (AlmacenEventos, ColaMensajes, ConflictoVersion, ConsumidorIdempotente, GrupoConsumidores,
                              LogParticionado, Outbox, ReordenadorSecuencia, Saga)


class Reloj:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class TestCola(unittest.TestCase):
    def setUp(self):
        self.r = Reloj()
        self.q = ColaMensajes(visibilidad=30, max_entregas=3, reloj=self.r)

    def test_fifo_basico(self):
        for c in "abc":
            self.q.enviar(c)
        self.assertEqual([e.cuerpo for e in self.q.recibir(10)], ["a", "b", "c"])
        self.assertEqual(self.q.recibir(10), [])

    def test_max_n(self):
        for c in "abcd":
            self.q.enviar(c)
        self.assertEqual([e.cuerpo for e in self.q.recibir(2)], ["a", "b"])
        self.assertEqual([e.cuerpo for e in self.q.recibir(2)], ["c", "d"])

    def test_entrega_tiene_id_intentos_y_recibo(self):
        mid = self.q.enviar("x")
        e, = self.q.recibir()
        self.assertEqual((e.id, e.cuerpo, e.intentos), (mid, "x", 1))
        self.assertTrue(e.recibo)

    def test_ids_unicos(self):
        self.assertEqual(len({self.q.enviar(i) for i in range(50)}), 50)

    def test_confirmar_borra(self):
        self.q.enviar("a")
        e, = self.q.recibir()
        self.assertTrue(self.q.confirmar(e.recibo))
        self.assertEqual((self.q.pendientes(), self.q.visibles()), (0, 0))
        self.r.t = 1000
        self.assertEqual(self.q.recibir(), [])
        self.assertFalse(self.q.confirmar(e.recibo))                  # segundo ack: ya no existe

    def test_sin_confirmar_reaparece_tras_la_visibilidad(self):
        self.q.enviar("a")
        e1, = self.q.recibir()
        self.r.t = 29.9
        self.assertEqual(self.q.recibir(), [])
        self.assertEqual((self.q.pendientes(), self.q.visibles()), (1, 0))
        self.r.t = 30
        e2, = self.q.recibir()
        self.assertEqual((e2.id, e2.intentos), (e1.id, 2))
        self.assertNotEqual(e1.recibo, e2.recibo)

    def test_recibo_viejo_ya_no_sirve(self):
        self.q.enviar("a")
        e1, = self.q.recibir()
        self.r.t = 31
        e2, = self.q.recibir()
        self.assertFalse(self.q.confirmar(e1.recibo))                 # otro consumidor ya lo tiene
        self.assertEqual(self.q.pendientes(), 1)
        self.assertTrue(self.q.confirmar(e2.recibo))

    def test_recibo_desconocido(self):
        self.assertFalse(self.q.confirmar("nada"))
        self.assertFalse(self.q.rechazar("nada"))
        self.assertFalse(self.q.extender("nada", 5))

    def test_rechazar_lo_devuelve_ya(self):
        self.q.enviar("a")
        e, = self.q.recibir()
        self.assertTrue(self.q.rechazar(e.recibo))
        e2, = self.q.recibir()
        self.assertEqual(e2.intentos, 2)
        self.assertFalse(self.q.rechazar(e.recibo))                   # el recibo anterior quedo obsoleto

    def test_extender_visibilidad(self):
        self.q.enviar("a")
        e, = self.q.recibir()
        self.r.t = 20
        self.assertTrue(self.q.extender(e.recibo, 60))                # ahora invisible hasta t=80
        self.r.t = 79
        self.assertEqual(self.q.recibir(), [])
        self.r.t = 80
        self.assertEqual(len(self.q.recibir()), 1)

    def test_no_se_puede_extender_si_ya_vencio(self):
        self.q.enviar("a")
        e, = self.q.recibir()
        self.r.t = 31
        self.assertFalse(self.q.extender(e.recibo, 60))

    def test_dlq_tras_max_entregas(self):
        mid = self.q.enviar("veneno")
        for intento in range(1, 4):
            e, = self.q.recibir()
            self.assertEqual(e.intentos, intento)
            self.r.t += 31                                            # el consumidor nunca confirma
        self.assertEqual(self.q.recibir(), [])                        # no hay 4.a entrega
        self.assertEqual(self.q.muertos(), [(mid, "veneno", 3)])
        self.assertEqual(self.q.pendientes(), 0)

    def test_dlq_con_nack(self):
        mid = self.q.enviar("x")
        for _ in range(3):
            e, = self.q.recibir()
            self.q.rechazar(e.recibo)
        self.assertEqual(self.q.recibir(), [])
        self.assertEqual([m[0] for m in self.q.muertos()], [mid])

    def test_mensaje_sano_no_va_a_la_dlq_si_se_confirma_a_tiempo(self):
        self.q.enviar("ok")
        e, = self.q.recibir()
        self.r.t = 31
        e, = self.q.recibir()
        self.q.confirmar(e.recibo)
        self.r.t = 1000
        self.assertEqual(self.q.muertos(), [])

    def test_los_demas_mensajes_siguen_fluyendo_con_uno_venenoso(self):
        self.q.enviar("veneno")
        procesados = []
        for i in range(5):
            self.q.enviar(f"bueno{i}")
        for _ in range(10):
            for e in self.q.recibir(10):
                if e.cuerpo == "veneno":
                    continue
                procesados.append(e.cuerpo)
                self.q.confirmar(e.recibo)
            self.r.t += 31
        self.assertEqual(procesados, [f"bueno{i}" for i in range(5)])
        self.assertEqual(len(self.q.muertos()), 1)

    def test_reaparecidos_respetan_el_orden_original(self):
        for c in "abc":
            self.q.enviar(c)
        a, b = self.q.recibir(2)
        self.q.confirmar(a.recibo)                                    # b queda sin confirmar
        self.r.t = 31
        self.assertEqual([e.cuerpo for e in self.q.recibir(5)], ["b", "c"])

    def test_dedup(self):
        m1 = self.q.enviar("pago", dedup_id="orden-7")
        m2 = self.q.enviar("pago", dedup_id="orden-7")
        m3 = self.q.enviar("otro", dedup_id="orden-8")
        self.assertEqual(m1, m2)
        self.assertNotEqual(m1, m3)
        self.assertEqual(self.q.pendientes(), 2)

    def test_validacion(self):
        with self.assertRaises(ValueError):
            ColaMensajes(visibilidad=0)
        with self.assertRaises(ValueError):
            ColaMensajes(max_entregas=0)

    def test_consumidores_concurrentes_sin_duplicar_entregas(self):
        q = ColaMensajes(visibilidad=1000, reloj=Reloj())
        for i in range(400):
            q.enviar(i)
        vistos = []
        lock = threading.Lock()

        def consumir():
            while True:
                lote = q.recibir(5)
                if not lote:
                    return
                with lock:
                    vistos.extend(e.cuerpo for e in lote)
                for e in lote:
                    q.confirmar(e.recibo)
        hs = [threading.Thread(target=consumir) for _ in range(6)]
        [h.start() for h in hs]
        [h.join() for h in hs]
        self.assertEqual(sorted(vistos), list(range(400)))
        self.assertEqual(q.pendientes(), 0)


class TestLog(unittest.TestCase):
    def test_validacion(self):
        with self.assertRaises(ValueError):
            LogParticionado(0)
        with self.assertRaises(ValueError):
            LogParticionado(2).leer(0, -1)

    def test_offsets_por_particion(self):
        log = LogParticionado(3)
        vistos = defaultdict(list)
        for i in range(60):
            p, off = log.producir(f"k{i % 7}", i)
            vistos[p].append(off)
        for p, offs in vistos.items():
            self.assertEqual(offs, list(range(len(offs))))
            self.assertEqual(log.fin(p), len(offs))

    def test_misma_clave_misma_particion_y_orden(self):
        log = LogParticionado(5)
        ps = {log.producir("cliente-42", i)[0] for i in range(30)}
        self.assertEqual(len(ps), 1)
        p = ps.pop()
        self.assertEqual([v for _, _, v in log.leer(p, 0)], list(range(30)))
        self.assertEqual(log.particion_de("cliente-42"), p)

    def test_reparto_aceptable(self):
        log = LogParticionado(4)
        c = Counter(log.producir(f"u{i}", i)[0] for i in range(4000))
        self.assertTrue(all(800 < v < 1200 for v in c.values()), c)

    def test_sin_clave_round_robin(self):
        log = LogParticionado(3)
        self.assertEqual([log.producir(None, i)[0] for i in range(7)], [0, 1, 2, 0, 1, 2, 0])

    def test_leer_con_limite_y_offset(self):
        log = LogParticionado(1)
        for i in range(10):
            log.producir("k", f"v{i}")
        self.assertEqual(log.leer(0, 3, 2), [(3, "k", "v3"), (4, "k", "v4")])
        self.assertEqual(log.leer(0, 10), [])
        self.assertEqual(log.leer(0, 8)[-1], (9, "k", "v9"))

    def test_leer_no_borra(self):
        log = LogParticionado(1)
        log.producir("k", 1)
        self.assertEqual(log.leer(0, 0), log.leer(0, 0))

    def test_produccion_concurrente(self):
        log = LogParticionado(4)

        def prod(n):
            for i in range(250):
                log.producir(f"h{n}", i)
        hs = [threading.Thread(target=prod, args=(n,)) for n in range(8)]
        [h.start() for h in hs]
        [h.join() for h in hs]
        self.assertEqual(sum(log.fin(p) for p in range(4)), 2000)
        for n in range(8):                                             # el orden por clave se conserva
            p = log.particion_de(f"h{n}")
            propios = [v for _, c, v in log.leer(p, 0, 5000) if c == f"h{n}"]
            self.assertEqual(propios, list(range(250)))


class TestGrupo(unittest.TestCase):
    def setUp(self):
        self.log = LogParticionado(4)
        for i in range(40):
            self.log.producir(None, i)          # 10 por particion, round robin
        self.g = GrupoConsumidores(self.log)

    def test_asignacion_reparte_todas_las_particiones(self):
        self.g.unirse("b"), self.g.unirse("a"), self.g.unirse("c")
        asign = {m: self.g.asignacion(m) for m in "abc"}
        self.assertEqual(asign, {"a": [0, 3], "b": [1], "c": [2]})
        self.assertEqual(sorted(sum(asign.values(), [])), [0, 1, 2, 3])
        self.assertEqual(self.g.asignacion("desconocido"), [])
        self.assertEqual(self.g.miembros, ["a", "b", "c"])

    def test_mas_miembros_que_particiones(self):
        for m in "abcdef":
            self.g.unirse(m)
        self.assertEqual([self.g.asignacion(m) for m in "abcdef"], [[0], [1], [2], [3], [], []])

    def test_unirse_dos_veces(self):
        self.g.unirse("a"), self.g.unirse("a")
        self.assertEqual(self.g.miembros, ["a"])

    def test_un_miembro_lee_todo_y_avanza(self):
        self.g.unirse("a")
        lote = self.g.sondear("a", 1000)
        self.assertEqual(sorted(v for _, _, _, v in lote), list(range(40)))
        self.assertEqual(self.g.sondear("a", 1000), [])            # la posicion avanzo

    def test_max_n_se_respeta(self):
        self.g.unirse("a")
        self.assertEqual(len(self.g.sondear("a", 7)), 7)
        self.assertEqual(len(self.g.sondear("a", 7)), 7)

    def test_sin_commit_el_retraso_no_baja(self):
        self.g.unirse("a")
        self.g.sondear("a")
        self.assertEqual(self.g.retraso(), 40)
        self.g.commit("a")
        self.assertEqual(self.g.retraso(), 0)

    def test_commit_solo_de_mis_particiones(self):
        self.g.unirse("a"), self.g.unirse("b")
        self.g.sondear("a"), self.g.sondear("b")
        self.g.commit("a")
        self.assertEqual([self.g.confirmado(p) for p in range(4)], [10, 0, 10, 0])
        self.assertEqual(self.g.retraso(), 20)

    def test_rebalanceo_reprocesa_lo_no_confirmado(self):
        self.g.unirse("a"), self.g.unirse("b")
        self.g.sondear("a", 5)
        self.g.commit("a")                                         # confirma 5 de la particion 0
        self.g.sondear("a", 100)                                   # lee el resto, SIN confirmar
        self.g.salir("b")                                          # rebalanceo
        relec = self.g.sondear("a", 1000)
        offs0 = [off for p, off, _, _ in relec if p == 0]
        self.assertEqual(offs0, list(range(5, 10)))                # reanuda en el offset confirmado
        offs1 = [off for p, off, _, _ in relec if p == 1]
        self.assertEqual(offs1, list(range(10)))                   # p1 (antes de b) desde 0

    def test_at_least_once_con_caida_antes_del_commit(self):
        self.g.unirse("a")
        procesados = []
        lote = self.g.sondear("a", 10)
        procesados += [v for *_, v in lote]                        # procesa...
        # ...y "muere" antes de hacer commit: el reemplazo reprocesa
        self.g.salir("a"), self.g.unirse("a2")
        lote2 = self.g.sondear("a2", 10)
        procesados += [v for *_, v in lote2]
        self.assertGreater(len(procesados), len(set(procesados)))     # hubo duplicados
        self.assertEqual(set(procesados) >= {v for *_, v in lote}, True)

    def test_commit_antes_de_procesar_es_at_most_once(self):
        self.g.unirse("a")
        lote = self.g.sondear("a", 10)
        self.g.commit("a")                                         # confirma ANTES de procesar y muere
        self.g.salir("a"), self.g.unirse("a2")
        resto = self.g.sondear("a2", 1000)
        self.assertFalse({v for *_, v in lote} & {v for *_, v in resto})   # lo leido jamas se reentrega

    def test_dos_miembros_no_ven_los_mismos_registros(self):
        self.g.unirse("a"), self.g.unirse("b")
        va = {(p, o) for p, o, _, _ in self.g.sondear("a", 1000)}
        vb = {(p, o) for p, o, _, _ in self.g.sondear("b", 1000)}
        self.assertFalse(va & vb)
        self.assertEqual(len(va | vb), 40)

    def test_registros_nuevos_se_consumen_incrementalmente(self):
        self.g.unirse("a")
        self.g.sondear("a", 1000)
        self.log.producir(None, 99)
        nuevo = self.g.sondear("a", 1000)
        self.assertEqual([v for *_, v in nuevo], [99])

    def test_grupos_independientes(self):
        g2 = GrupoConsumidores(self.log, "otro")
        self.g.unirse("a"), g2.unirse("x")
        self.g.sondear("a", 1000)
        self.g.commit("a")
        self.assertEqual(g2.retraso(), 40)
        self.assertEqual(len(g2.sondear("x", 1000)), 40)


class TestIdempotente(unittest.TestCase):
    def test_procesa_una_vez(self):
        efectos = []
        c = ConsumidorIdempotente(efectos.append)
        self.assertEqual(c.manejar("m1", "a"), "procesado")
        self.assertEqual(c.manejar("m1", "a"), "duplicado")
        self.assertEqual(c.manejar("m2", "b"), "procesado")
        self.assertEqual(efectos, ["a", "b"])
        self.assertEqual(c.vistos(), 2)

    def test_fallo_no_marca_como_visto(self):
        estado = {"falla": True, "n": 0}

        def proc(p):
            estado["n"] += 1
            if estado["falla"]:
                raise RuntimeError("boom")
        c = ConsumidorIdempotente(proc)
        with self.assertRaises(RuntimeError):
            c.manejar("m1", "x")
        estado["falla"] = False
        self.assertEqual(c.manejar("m1", "x"), "procesado")
        self.assertEqual(estado["n"], 2)

    def test_entregas_simultaneas_del_mismo_id(self):
        efectos = []
        dentro = threading.Event()

        def lento(p):
            dentro.set()
            threading.Event().wait(0.05)
            efectos.append(p)
        c = ConsumidorIdempotente(lento)
        res = []
        hs = [threading.Thread(target=lambda: res.append(c.manejar("m", "x"))) for _ in range(6)]
        [h.start() for h in hs]
        [h.join() for h in hs]
        self.assertEqual(efectos, ["x"])
        self.assertEqual(Counter(res), {"procesado": 1, "duplicado": 5})

    def test_exactamente_una_vez_efectivo_con_cola_ruidosa(self):
        # entrega repetida + consumidor idempotente = efecto unico
        r = Reloj()
        q = ColaMensajes(visibilidad=1, max_entregas=50, reloj=r)
        saldo = {"v": 0}
        c = ConsumidorIdempotente(lambda monto: saldo.__setitem__("v", saldo["v"] + monto))
        for i in range(20):
            q.enviar(10, dedup_id=f"dep-{i}")
            q.enviar(10, dedup_id=f"dep-{i}")                       # el productor reintenta
        rnd = random.Random(4)
        for _ in range(200):
            for e in q.recibir(5):
                c.manejar(e.id, e.cuerpo)
                if rnd.random() < 0.6:                              # el ack se pierde el 40 % de las veces
                    q.confirmar(e.recibo)
            r.t += 1
        self.assertEqual(q.pendientes(), 0)
        self.assertEqual(saldo["v"], 200)


class TestReordenador(unittest.TestCase):
    def test_en_orden(self):
        r = ReordenadorSecuencia()
        self.assertEqual([r.recibir(i, f"v{i}") for i in (1, 2, 3)], [["v1"], ["v2"], ["v3"]])

    def test_fuera_de_orden(self):
        r = ReordenadorSecuencia()
        self.assertEqual(r.recibir(3, "c"), [])
        self.assertEqual(r.recibir(2, "b"), [])
        self.assertEqual(r.pendientes(), 2)
        self.assertEqual(r.recibir(1, "a"), ["a", "b", "c"])
        self.assertEqual((r.siguiente, r.pendientes()), (4, 0))

    def test_duplicados_se_ignoran(self):
        r = ReordenadorSecuencia()
        r.recibir(2, "b")
        self.assertEqual(r.recibir(2, "OTRO"), [])                    # duplicado en espera
        self.assertEqual(r.recibir(1, "a"), ["a", "b"])
        self.assertEqual(r.recibir(1, "a"), [])                       # duplicado ya entregado
        self.assertEqual(r.recibir(2, "b"), [])

    def test_barajado_aleatorio_con_duplicados(self):
        rnd = random.Random(12)
        for _ in range(30):
            msgs = list(range(1, 101)) * 2
            rnd.shuffle(msgs)
            r = ReordenadorSecuencia()
            salida = []
            for s in msgs:
                salida += r.recibir(s, s)
            self.assertEqual(salida, list(range(1, 101)))

    def test_hueco_bloquea_lo_posterior(self):
        r = ReordenadorSecuencia()
        salida = []
        for s in (1, 2, 4, 5, 6):
            salida += r.recibir(s, s)
        self.assertEqual(salida, [1, 2])
        self.assertEqual(r.pendientes(), 3)


class TestOutbox(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("CREATE TABLE pedidos (id INTEGER PRIMARY KEY, total INTEGER NOT NULL CHECK (total > 0))")
        self.conn.commit()
        self.ob = Outbox(self.conn)

    def crear(self, id, total):
        self.ob.ejecutar(lambda c: c.execute("INSERT INTO pedidos VALUES (?, ?)", (id, total)),
                         "pedido.creado", {"id": id, "total": total})

    def test_guarda_negocio_y_evento_juntos(self):
        self.crear(1, 500)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0], 1)
        self.assertEqual(self.ob.pendientes(), 1)

    def test_si_falla_el_negocio_no_hay_evento(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.crear(1, -5)
        self.assertEqual(self.ob.pendientes(), 0)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0], 0)

    def test_si_falla_el_evento_se_revierte_el_negocio(self):
        class NoSerializable:
            pass
        with self.assertRaises(TypeError):
            self.ob.ejecutar(lambda c: c.execute("INSERT INTO pedidos VALUES (9, 10)"), "x", {"o": NoSerializable()})
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0], 0)

    def test_despacha_en_orden_y_marca(self):
        for i in range(1, 6):
            self.crear(i, i * 100)
        publicados = []
        n = self.ob.despachar(lambda eid, tipo, p: publicados.append((tipo, p["id"])))
        self.assertEqual(n, 5)
        self.assertEqual(publicados, [("pedido.creado", i) for i in range(1, 6)])
        self.assertEqual(self.ob.pendientes(), 0)
        self.assertEqual(self.ob.despachar(lambda *a: self.fail("nada que publicar")), 0)

    def test_payload_viaja_como_json(self):
        self.ob.ejecutar(lambda c: None, "x", {"b": [1, 2], "a": {"z": None}})
        recibidos = []
        self.ob.despachar(lambda eid, t, p: recibidos.append(p))
        self.assertEqual(recibidos, [{"a": {"z": None}, "b": [1, 2]}])

    def test_fallo_al_publicar_conserva_el_resto_y_el_orden(self):
        for i in range(1, 6):
            self.crear(i, 10)
        publicados = []

        def inestable(eid, tipo, p):
            if p["id"] == 3:
                raise ConnectionError("broker caido")
            publicados.append(p["id"])
        with self.assertRaises(ConnectionError):
            self.ob.despachar(inestable)
        self.assertEqual(publicados, [1, 2])
        self.assertEqual(self.ob.pendientes(), 3)
        self.ob.despachar(lambda eid, t, p: publicados.append(p["id"]))      # el broker se recupero
        self.assertEqual(publicados, [1, 2, 3, 4, 5])

    def test_fallo_tras_publicar_antes_de_marcar_duplica_pero_no_pierde(self):
        # simulamos que el proceso muere justo despues de publicar el evento 1: al reintentar se re-publica
        self.crear(1, 10)
        entregados = []
        with self.assertRaises(KeyboardInterrupt):
            def publicar(eid, t, p):
                entregados.append(eid)
                raise KeyboardInterrupt()
            self.ob.despachar(publicar)
        self.ob.despachar(lambda eid, t, p: entregados.append(eid))
        self.assertEqual(entregados, [1, 1])                                  # duplicado, nunca perdido

    def test_lote(self):
        for i in range(1, 8):
            self.crear(i, 10)
        self.assertEqual(self.ob.despachar(lambda *a: None, lote=3), 3)
        self.assertEqual(self.ob.pendientes(), 4)

    def test_instanciar_dos_veces_no_borra_eventos(self):
        self.crear(1, 10)
        Outbox(self.conn)
        self.assertEqual(self.ob.pendientes(), 1)

    def test_de_extremo_a_extremo_con_consumidor_idempotente(self):
        for i in range(1, 6):
            self.crear(i, i)
        efectos = []
        consumidor = ConsumidorIdempotente(lambda p: efectos.append(p["id"]))
        fallos = {"n": 0}

        def publicar(eid, t, p):
            consumidor.manejar(f"evt-{eid}", p)
            fallos["n"] += 1
            if fallos["n"] in (2, 4):
                raise ConnectionError("ack perdido")      # el efecto ocurrio pero el outbox no se entero
        for _ in range(10):
            try:
                self.ob.despachar(publicar)
            except ConnectionError:
                pass
        self.assertEqual(self.ob.pendientes(), 0)
        self.assertEqual(efectos, [1, 2, 3, 4, 5])             # exactamente una vez, en orden


class TestSaga(unittest.TestCase):
    def armar(self, falla_en=None, falla_comp=()):
        bitacora = []

        def paso(n):
            def accion(ctx):
                if n == falla_en:
                    raise RuntimeError(f"falla {n}")
                bitacora.append(f"+{n}")
                ctx[n] = True

            def comp(ctx):
                if n in falla_comp:
                    raise RuntimeError(f"comp {n}")
                bitacora.append(f"-{n}")
            return (n, accion, comp)
        return Saga([paso("reservar"), paso("cobrar"), paso("enviar")]), bitacora

    def test_camino_feliz(self):
        s, b = self.armar()
        ctx = {}
        r = s.ejecutar(ctx)
        self.assertTrue(r.ok)
        self.assertEqual((r.completados, r.compensados, r.error, r.fallos_compensacion),
                         (["reservar", "cobrar", "enviar"], [], None, []))
        self.assertEqual(b, ["+reservar", "+cobrar", "+enviar"])
        self.assertEqual(ctx, {"reservar": True, "cobrar": True, "enviar": True})

    def test_compensa_en_orden_inverso(self):
        s, b = self.armar(falla_en="enviar")
        r = s.ejecutar()
        self.assertFalse(r.ok)
        self.assertEqual(b, ["+reservar", "+cobrar", "-cobrar", "-reservar"])
        self.assertEqual((r.completados, r.compensados), (["reservar", "cobrar"], ["cobrar", "reservar"]))
        self.assertEqual(str(r.error), "falla enviar")

    def test_falla_el_primer_paso_no_compensa_nada(self):
        s, b = self.armar(falla_en="reservar")
        r = s.ejecutar()
        self.assertEqual((b, r.completados, r.compensados), ([], [], []))

    def test_falla_una_compensacion_y_sigue_con_las_demas(self):
        s, b = self.armar(falla_en="enviar", falla_comp=("cobrar",))
        r = s.ejecutar()
        self.assertEqual(b, ["+reservar", "+cobrar", "-reservar"])
        self.assertEqual(r.compensados, ["reservar"])
        self.assertEqual([(n, str(e)) for n, e in r.fallos_compensacion], [("cobrar", "comp cobrar")])

    def test_contexto_compartido_entre_pasos(self):
        def a(ctx):
            ctx["id"] = 7

        def b(ctx):
            ctx["usado"] = ctx["id"] * 2
        ctx = {}
        Saga([("a", a, lambda c: None), ("b", b, lambda c: None)]).ejecutar(ctx)
        self.assertEqual(ctx, {"id": 7, "usado": 14})

    def test_contexto_por_defecto_es_nuevo(self):
        s = Saga([("a", lambda c: c.setdefault("n", 0), lambda c: None)])
        self.assertTrue(s.ejecutar().ok)
        self.assertTrue(s.ejecutar().ok)

    def test_nombres_repetidos(self):
        with self.assertRaises(ValueError):
            Saga([("a", lambda c: 0, lambda c: 0), ("a", lambda c: 0, lambda c: 0)])

    def test_saga_vacia(self):
        self.assertEqual(Saga([]).ejecutar().ok, True)

    def test_no_traga_excepciones_base(self):
        def abortar(ctx):
            raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            Saga([("a", abortar, lambda c: None)]).ejecutar()


class TestAlmacenEventos(unittest.TestCase):
    def test_agregar_y_leer(self):
        s = AlmacenEventos()
        self.assertEqual(s.version("cuenta-1"), 0)
        self.assertEqual(s.agregar("cuenta-1", 0, ("deposito", 100)), 1)
        self.assertEqual(s.agregar("cuenta-1", 1, ("retiro", 30)), 2)
        self.assertEqual(s.leer("cuenta-1"), [("deposito", 100), ("retiro", 30)])
        self.assertEqual(s.leer("cuenta-1", 1), [("retiro", 30)])
        self.assertEqual(s.leer("nada"), [])

    def test_conflicto_de_version(self):
        s = AlmacenEventos()
        s.agregar("x", 0, "a")
        with self.assertRaises(ConflictoVersion):
            s.agregar("x", 0, "b")                  # otro escritor se adelanto
        with self.assertRaises(ConflictoVersion):
            s.agregar("x", 5, "b")
        self.assertEqual(s.leer("x"), ["a"])

    def test_streams_independientes(self):
        s = AlmacenEventos()
        s.agregar("a", 0, 1)
        s.agregar("b", 0, 2)
        self.assertEqual((s.version("a"), s.version("b")), (1, 1))

    def test_reconstruir_estado(self):
        s = AlmacenEventos()
        for i, e in enumerate([("dep", 100), ("ret", 30), ("dep", 5)]):
            s.agregar("c", i, e)

        def saldo(est, ev):
            return est + ev[1] if ev[0] == "dep" else est - ev[1]
        self.assertEqual(s.reconstruir("c", saldo, 0), 75)
        self.assertEqual(s.reconstruir("vacio", saldo, 0), 0)

    def test_leer_devuelve_copia(self):
        s = AlmacenEventos()
        s.agregar("x", 0, "a")
        s.leer("x").append("falso")
        self.assertEqual(s.leer("x"), ["a"])

    def test_escritores_concurrentes_con_reintento_optimista(self):
        s = AlmacenEventos()

        def escritor(n):
            for i in range(50):
                while True:
                    v = s.version("c")
                    try:
                        s.agregar("c", v, (n, i))
                        break
                    except ConflictoVersion:
                        continue
        hs = [threading.Thread(target=escritor, args=(n,)) for n in range(6)]
        [h.start() for h in hs]
        [h.join() for h in hs]
        eventos = s.leer("c")
        self.assertEqual(len(eventos), 300)
        for n in range(6):
            self.assertEqual([i for m, i in eventos if m == n], list(range(50)))


if __name__ == "__main__":
    unittest.main()
