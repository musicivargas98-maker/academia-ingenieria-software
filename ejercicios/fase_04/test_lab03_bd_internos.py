import math
import os
import random
import sqlite3
import tempfile
import threading
import time
import unittest

import lab03_bd_internos as L


# ----------------------------- MVCC -----------------------------------------
class TestMVCC(unittest.TestCase):
    def setUp(self):
        self.s = L.MVCCStore()

    def test_lectura_de_lo_confirmado(self):
        t = self.s.begin()
        t.put("x", 1)
        self.assertEqual(t.get("x"), 1)               # lee sus propias escrituras
        self.assertIsNone(self.s.leer("x"))           # nadie más lo ve aún
        t.commit()
        self.assertEqual(self.s.leer("x"), 1)

    def test_aislamiento_por_instantanea(self):
        w = self.s.begin(); w.put("x", 1); w.commit()
        lector = self.s.begin()
        w2 = self.s.begin(); w2.put("x", 2); w2.put("y", 9); w2.commit()
        self.assertEqual(lector.get("x"), 1)          # no ve el commit posterior
        self.assertIsNone(lector.get("y"))
        self.assertEqual(self.s.leer("x"), 2)
        lector.commit()                                # solo lectura: nunca falla

    def test_primero_en_confirmar_gana(self):
        a, b = self.s.begin(), self.s.begin()
        a.put("x", "A"); b.put("x", "B")
        a.commit()
        with self.assertRaises(L.ConflictoEscritura):
            b.commit()
        self.assertEqual(b.estado, "abortada")
        self.assertEqual(self.s.leer("x"), "A")

    def test_escrituras_disjuntas_no_chocan(self):
        a, b = self.s.begin(), self.s.begin()
        a.put("x", 1); b.put("y", 2)
        a.commit(); b.commit()
        self.assertEqual(self.s.instantanea(), {"x": 1, "y": 2})

    def test_write_skew_es_posible_en_snapshot_isolation(self):
        # Anomalía clásica: invariante x + y >= 1 violada porque ambas leen una versión vieja.
        setup = self.s.begin(); setup.put("x", 1); setup.put("y", 1); setup.commit()
        a, b = self.s.begin(), self.s.begin()
        if a.get("x") + a.get("y") >= 2:
            a.put("x", 0)
        if b.get("x") + b.get("y") >= 2:
            b.put("y", 0)
        a.commit(); b.commit()                         # ambas confirman: no hay conflicto de escritura
        self.assertEqual(self.s.instantanea(), {"x": 0, "y": 0})

    def test_borrado(self):
        t = self.s.begin(); t.put("x", 1); t.commit()
        viejo = self.s.begin()
        t = self.s.begin(); t.delete("x")
        self.assertIsNone(t.get("x"))
        self.assertEqual(t.get("x", "nada"), "nada")
        t.commit()
        self.assertIsNone(self.s.leer("x"))
        self.assertEqual(viejo.get("x"), 1)            # la instantánea vieja aún lo ve
        self.assertEqual(self.s.instantanea(), {})

    def test_borrar_y_reescribir_en_la_misma_tx(self):
        t = self.s.begin(); t.put("x", 1); t.commit()
        t = self.s.begin(); t.delete("x"); t.put("x", 5); t.commit()
        self.assertEqual(self.s.leer("x"), 5)

    def test_rollback_descarta_todo(self):
        t = self.s.begin(); t.put("x", 1); t.rollback()
        self.assertEqual(t.estado, "abortada")
        self.assertIsNone(self.s.leer("x"))
        self.assertEqual(self.s.total_versiones(), 0)

    def test_transaccion_cerrada_no_se_puede_usar(self):
        t = self.s.begin(); t.commit()
        for op in (lambda: t.get("x"), lambda: t.put("x", 1), lambda: t.delete("x"),
                   t.commit, t.rollback):
            with self.assertRaises(L.TransaccionCerrada):
                op()

    def test_timestamps_de_commit_crecen(self):
        a = self.s.begin(); a.put("x", 1)
        b = self.s.begin(); b.put("y", 1)
        self.assertLess(a.commit(), b.commit())

    def test_limpiar_conserva_lo_visible(self):
        for i in range(10):
            t = self.s.begin(); t.put("x", i); t.commit()
        self.assertEqual(self.s.total_versiones(), 10)
        self.assertEqual(self.s.limpiar(), 9)
        self.assertEqual(self.s.leer("x"), 9)
        self.assertEqual(self.s.total_versiones(), 1)

    def test_limpiar_respeta_transacciones_activas(self):
        t = self.s.begin(); t.put("x", 0); t.commit()
        lector = self.s.begin()                        # ve x=0
        for i in range(1, 6):
            t = self.s.begin(); t.put("x", i); t.commit()
        self.s.limpiar()
        self.assertEqual(lector.get("x"), 0)           # su versión sobrevivió
        self.assertEqual(self.s.total_versiones(), 6)  # x=0 + las 5 nuevas (todas posteriores a su snapshot)
        lector.commit()
        self.s.limpiar()
        self.assertEqual(self.s.total_versiones(), 1)

    def test_limpiar_elimina_claves_borradas(self):
        t = self.s.begin(); t.put("x", 1); t.commit()
        t = self.s.begin(); t.delete("x"); t.commit()
        self.assertEqual(self.s.total_versiones(), 2)
        self.assertEqual(self.s.limpiar(), 2)
        self.assertEqual(self.s.total_versiones(), 0)

    def test_fuzz_serial_contra_dict(self):
        rnd = random.Random(7)
        modelo = {}
        for _ in range(400):
            t = self.s.begin()
            tentativo = dict(modelo)
            for _ in range(rnd.randint(0, 4)):
                k = rnd.choice("abcdef")
                if rnd.random() < 0.3:
                    t.delete(k); tentativo.pop(k, None)
                else:
                    v = rnd.randint(0, 99); t.put(k, v); tentativo[k] = v
            if rnd.random() < 0.8:
                t.commit(); modelo = tentativo
            else:
                t.rollback()
            self.assertEqual(self.s.instantanea(), modelo)
            if rnd.random() < 0.1:
                self.s.limpiar()
                self.assertEqual(self.s.instantanea(), modelo)

    def test_fuzz_las_lecturas_son_repetibles(self):
        rnd = random.Random(11)
        for _ in range(40):
            lector = self.s.begin()
            foto = self.s.instantanea()
            for _ in range(rnd.randint(1, 6)):
                w = self.s.begin()
                for _ in range(3):
                    w.put(rnd.choice("abcd"), rnd.randint(0, 9))
                try:
                    w.commit()
                except L.ConflictoEscritura:
                    pass
                for k in "abcd":
                    self.assertEqual(lector.get(k), foto.get(k))
            lector.rollback()


# ----------------------------- Transacciones SQL -------------------------------
def abrir(ruta):
    c = sqlite3.connect(ruta, isolation_level=None, timeout=30)
    return c


class BaseSQL(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ruta = os.path.join(self.tmp.name, "t.db")
        self.conn = abrir(self.ruta)
        self.conn.executescript("""
            CREATE TABLE cuentas (id INTEGER PRIMARY KEY, saldo INTEGER NOT NULL CHECK (saldo >= 0));
            CREATE TABLE documentos (id INTEGER PRIMARY KEY, contenido, version INTEGER NOT NULL DEFAULT 1);
        """)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.conn.close)

    def saldos(self, conn=None):
        return dict((conn or self.conn).execute("SELECT id, saldo FROM cuentas"))


class TestTransferir(BaseSQL):
    def setUp(self):
        super().setUp()
        self.conn.executemany("INSERT INTO cuentas VALUES (?,?)", [(1, 1000), (2, 500), (3, 0)])

    def test_transferencia_correcta(self):
        L.transferir(self.conn, 1, 2, 300)
        self.assertEqual(self.saldos(), {1: 700, 2: 800, 3: 0})
        self.assertFalse(self.conn.in_transaction)

    def test_saldo_insuficiente_no_cambia_nada(self):
        with self.assertRaises(L.SaldoInsuficiente):
            L.transferir(self.conn, 3, 1, 1)
        with self.assertRaises(L.SaldoInsuficiente):
            L.transferir(self.conn, 2, 1, 501)
        self.assertEqual(self.saldos(), {1: 1000, 2: 500, 3: 0})
        self.assertFalse(self.conn.in_transaction)

    def test_exactamente_el_saldo(self):
        L.transferir(self.conn, 2, 3, 500)
        self.assertEqual(self.saldos(), {1: 1000, 2: 0, 3: 500})

    def test_cuenta_inexistente_hace_rollback(self):
        for o, d in ((1, 99), (99, 1)):
            with self.assertRaises(L.CuentaInexistente):
                L.transferir(self.conn, o, d, 10)
        self.assertEqual(self.saldos(), {1: 1000, 2: 500, 3: 0})
        self.assertFalse(self.conn.in_transaction)

    def test_argumentos_invalidos(self):
        for args in ((1, 2, 0), (1, 2, -5), (1, 1, 10)):
            with self.assertRaises(ValueError):
                L.transferir(self.conn, *args)
        self.assertEqual(self.saldos(), {1: 1000, 2: 500, 3: 0})
        self.assertFalse(self.conn.in_transaction)

    def test_fallo_a_mitad_deja_la_bd_intacta(self):
        # Un trigger hace fallar el segundo UPDATE: el primero debe deshacerse.
        self.conn.executescript("""
            CREATE TRIGGER no_a_3 BEFORE UPDATE ON cuentas WHEN NEW.id = 3
            BEGIN SELECT RAISE(ABORT, 'bloqueada'); END;""")
        with self.assertRaises(sqlite3.DatabaseError):
            L.transferir(self.conn, 1, 3, 100)
        self.assertEqual(self.saldos(), {1: 1000, 2: 500, 3: 0})
        self.assertFalse(self.conn.in_transaction)

    def test_concurrencia_conserva_el_dinero(self):
        self.conn.execute("DELETE FROM cuentas")
        self.conn.executemany("INSERT INTO cuentas VALUES (?,?)", [(i, 1000) for i in range(1, 6)])
        errores, rechazadas = [], []

        def trabajador(semilla):
            c = abrir(self.ruta)
            try:
                rnd = random.Random(semilla)
                for _ in range(60):
                    o, d = rnd.sample(range(1, 6), 2)
                    try:
                        L.transferir(c, o, d, rnd.randint(1, 600))
                    except L.SaldoInsuficiente:
                        rechazadas.append(1)
            except Exception as e:                      # noqa: BLE001
                errores.append(repr(e))
            finally:
                c.close()

        hilos = [threading.Thread(target=trabajador, args=(s,)) for s in range(8)]
        [h.start() for h in hilos]
        [h.join() for h in hilos]
        self.assertEqual(errores, [])
        saldos = self.saldos()
        self.assertEqual(sum(saldos.values()), 5000)
        self.assertTrue(all(v >= 0 for v in saldos.values()))
        self.assertTrue(rechazadas)                     # hubo contención real


class TestOptimista(BaseSQL):
    def setUp(self):
        super().setUp()
        self.conn.execute("INSERT INTO documentos VALUES (1, 'a', 1)")

    def test_actualiza_y_sube_version(self):
        self.assertEqual(L.actualizar_optimista(self.conn, 1, "b", 1), 2)
        self.assertEqual(self.conn.execute("SELECT contenido, version FROM documentos").fetchone(), ("b", 2))

    def test_version_vieja_conflicto(self):
        L.actualizar_optimista(self.conn, 1, "b", 1)
        with self.assertRaises(L.ConflictoVersion):
            L.actualizar_optimista(self.conn, 1, "c", 1)
        self.assertEqual(self.conn.execute("SELECT contenido, version FROM documentos").fetchone(), ("b", 2))

    def test_inexistente(self):
        with self.assertRaises(L.DocumentoInexistente):
            L.actualizar_optimista(self.conn, 42, "x", 1)

    def test_reintento_tras_conflicto_simulado(self):
        otra = abrir(self.ruta)
        self.addCleanup(otra.close)
        llamadas = []

        def transformar(texto):
            llamadas.append(texto)
            if len(llamadas) == 1:                      # otro proceso se adelanta
                L.actualizar_optimista(otra, 1, "zz", 1)
            return texto + "!"

        v = L.actualizar_con_reintento(self.conn, 1, transformar)
        self.assertEqual(llamadas, ["a", "zz"])         # el 2º intento parte del valor nuevo
        self.assertEqual(v, 3)
        self.assertEqual(self.conn.execute("SELECT contenido FROM documentos").fetchone()[0], "zz!")

    def test_agota_intentos(self):
        otra = abrir(self.ruta)
        self.addCleanup(otra.close)
        n = []

        def siempre_pierde(texto):
            n.append(1)
            L.actualizar_optimista(otra, 1, texto + "x", self.conn.execute(
                "SELECT version FROM documentos").fetchone()[0])
            return "nunca"

        with self.assertRaises(L.ConflictoVersion):
            L.actualizar_con_reintento(self.conn, 1, siempre_pierde, max_intentos=3)
        self.assertEqual(len(n), 3)

    def test_documento_inexistente_en_reintento(self):
        with self.assertRaises(L.DocumentoInexistente):
            L.actualizar_con_reintento(self.conn, 99, lambda x: x)

    def test_contador_concurrente_no_pierde_actualizaciones(self):
        self.conn.execute("INSERT INTO documentos VALUES (2, 0, 1)")
        errores = []

        def trabajador():
            c = abrir(self.ruta)
            try:
                for _ in range(25):
                    L.actualizar_con_reintento(c, 2, lambda v: v + 1, max_intentos=10_000)
            except Exception as e:                      # noqa: BLE001
                errores.append(repr(e))
            finally:
                c.close()

        hilos = [threading.Thread(target=trabajador) for _ in range(6)]
        [h.start() for h in hilos]
        [h.join() for h in hilos]
        self.assertEqual(errores, [])
        self.assertEqual(self.conn.execute("SELECT contenido, version FROM documentos WHERE id=2").fetchone(),
                         (150, 151))


# ----------------------------- Índices -----------------------------------------
class TestIndices(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.execute("CREATE TABLE pedidos (id INTEGER PRIMARY KEY, cliente_id INT, estado TEXT, total INT, nota TEXT)")
        self.c.executemany("INSERT INTO pedidos VALUES (?,?,?,?,?)",
                           [(i, i % 50, "pagado" if i % 3 else "pendiente", i * 10, "n") for i in range(1, 3001)])
        self.addCleanup(self.c.close)

    def test_sin_indice_no_hay_busqueda(self):
        self.assertIsNone(L.plan_usa_indice(self.c, "SELECT * FROM pedidos WHERE cliente_id = ?", (3,)))

    def test_clave_primaria(self):
        self.assertEqual(L.plan_usa_indice(self.c, "SELECT * FROM pedidos WHERE id = ?", (3,)), "PRIMARY KEY")

    def test_indice_simple(self):
        self.c.execute("CREATE INDEX ix_cliente ON pedidos(cliente_id)")
        self.assertEqual(L.plan_usa_indice(self.c, "SELECT * FROM pedidos WHERE cliente_id = ?", (3,)), "ix_cliente")

    def test_scan_con_indice_cubriente_no_cuenta(self):
        self.c.execute("CREATE INDEX ix_estado_total ON pedidos(estado, total)")
        # recorre el índice entero (SCAN), no lo usa para buscar
        self.assertIsNone(L.plan_usa_indice(self.c, "SELECT total FROM pedidos WHERE total > ?", (10,)))

    def test_prefijo_izquierdo(self):
        self.c.execute("CREATE INDEX ix_ab ON pedidos(cliente_id, estado)")
        self.assertEqual(L.plan_usa_indice(self.c, "SELECT * FROM pedidos WHERE cliente_id=?", (1,)), "ix_ab")
        self.assertEqual(L.plan_usa_indice(self.c, "SELECT * FROM pedidos WHERE cliente_id=? AND estado=?", (1, "x")), "ix_ab")
        self.assertIsNone(L.plan_usa_indice(self.c, "SELECT * FROM pedidos WHERE estado=?", ("x",)))

    def test_funcion_sobre_la_columna_anula_el_indice(self):
        self.c.execute("CREATE INDEX ix_total ON pedidos(total)")
        self.assertEqual(L.plan_usa_indice(self.c, "SELECT * FROM pedidos WHERE total = ?", (50,)), "ix_total")
        self.assertIsNone(L.plan_usa_indice(self.c, "SELECT * FROM pedidos WHERE total + 0 = ?", (50,)))

    def test_sugerir_indice_texto(self):
        self.assertEqual(L.sugerir_indice("pedidos", ["cliente_id", "estado"], "total"),
                         "CREATE INDEX ix_pedidos_cliente_id_estado_total ON pedidos(cliente_id, estado, total)")
        self.assertEqual(L.sugerir_indice("pedidos", ["estado"]),
                         "CREATE INDEX ix_pedidos_estado ON pedidos(estado)")
        self.assertEqual(L.sugerir_indice("pedidos", [], "total"),
                         "CREATE INDEX ix_pedidos_total ON pedidos(total)")

    def test_sugerir_indice_validaciones(self):
        for args in (("pedidos", []), ("ped;DROP", ["a"]), ("pedidos", ["a b"]), ("1x", ["a"]),
                     ("pedidos", ["a"], "b)--")):
            with self.assertRaises(ValueError, msg=args):
                L.sugerir_indice(*args)

    def test_el_indice_sugerido_se_usa(self):
        sql = L.sugerir_indice("pedidos", ["cliente_id", "estado"], "total")
        self.c.execute(sql)
        usado = L.plan_usa_indice(
            self.c, "SELECT * FROM pedidos WHERE cliente_id=? AND estado=? AND total>?", (1, "pagado", 5))
        self.assertEqual(usado, "ix_pedidos_cliente_id_estado_total")


# ----------------------------- Árbol B ------------------------------------------
class TestArbolB(unittest.TestCase):
    def test_t_invalido(self):
        with self.assertRaises(ValueError):
            L.ArbolB(1)

    def test_vacio(self):
        a = L.ArbolB(2)
        self.assertEqual(len(a), 0)
        self.assertIsNone(a.buscar(1))
        self.assertEqual(list(a.items()), [])
        self.assertEqual(list(a.rango(0, 10)), [])
        self.assertEqual(a.altura(), 1)
        self.assertTrue(a.validar())

    def test_estructura_de_nodos(self):
        a = L.ArbolB(2)
        a.insertar(5, "cinco")
        self.assertIsInstance(a.raiz, L.NodoB)
        self.assertEqual((a.raiz.claves, a.raiz.valores, a.raiz.hoja), ([5], ["cinco"], True))
        for k in (1, 2, 3, 4):
            a.insertar(k, k)
        self.assertFalse(a.raiz.hoja)                       # la raíz se dividió
        self.assertEqual(len(a.raiz.hijos), len(a.raiz.claves) + 1)

    def test_insertar_y_buscar_basico(self):
        a = L.ArbolB(2)
        for k in [10, 20, 5, 6, 12, 30, 7, 17]:
            a.insertar(k, str(k))
            self.assertTrue(a.validar())
        self.assertEqual(len(a), 8)
        self.assertEqual(a.buscar(12), "12")
        self.assertIsNone(a.buscar(13))
        self.assertEqual(a.buscar(13, "no"), "no")
        self.assertIn(30, a)
        self.assertNotIn(31, a)
        self.assertEqual([k for k, _ in a.items()], [5, 6, 7, 10, 12, 17, 20, 30])

    def test_actualizar_no_duplica(self):
        a = L.ArbolB(3)
        for i in range(100):
            a.insertar(i, i)
        for i in range(100):
            a.insertar(i, -i)
        self.assertEqual(len(a), 100)
        self.assertEqual(a.buscar(37), -37)
        self.assertTrue(a.validar())

    def test_valor_none_distinguible_con_in(self):
        a = L.ArbolB(2)
        a.insertar(1, None)
        self.assertIn(1, a)

    def test_fuzz_contra_dict_y_invariantes(self):
        for t in (2, 3, 5, 16):
            rnd = random.Random(t)
            a, modelo = L.ArbolB(t), {}
            for paso in range(1500):
                k = rnd.randint(0, 600)
                a.insertar(k, paso)
                modelo[k] = paso
                if paso % 97 == 0:
                    self.assertTrue(a.validar())
            self.assertTrue(a.validar())
            self.assertEqual(len(a), len(modelo))
            self.assertEqual(list(a.items()), sorted(modelo.items()))
            for k in range(-5, 610):
                self.assertEqual(a.buscar(k, "x"), modelo.get(k, "x"))

    def test_rango_contra_filtro(self):
        rnd = random.Random(5)
        a, modelo = L.ArbolB(3), {}
        for _ in range(800):
            k = rnd.randint(0, 2000)
            a.insertar(k, k * 2); modelo[k] = k * 2
        for _ in range(300):
            lo, hi = sorted((rnd.randint(-50, 2050), rnd.randint(-50, 2050)))
            esperado = sorted((k, v) for k, v in modelo.items() if lo <= k <= hi)
            self.assertEqual(list(a.rango(lo, hi)), esperado, (lo, hi))
        self.assertEqual(list(a.rango(10, 5)), [])

    def test_orden_ascendente_y_descendente(self):
        for orden in (range(2000), range(2000, 0, -1)):
            a = L.ArbolB(4)
            for k in orden:
                a.insertar(k, k)
            self.assertTrue(a.validar())
            self.assertEqual([k for k, _ in a.items()], sorted(orden))

    def test_altura_logaritmica_y_costo_de_busqueda(self):
        n, t = 20000, 16
        a = L.ArbolB(t)
        claves = list(range(n))
        random.Random(1).shuffle(claves)
        for k in claves:
            a.insertar(k, k)
        cota = math.log((n + 1) / 2, t) + 1
        self.assertLessEqual(a.altura(), math.floor(cota))
        self.assertLessEqual(a.altura(), 4)
        for k in random.Random(2).sample(claves, 200):
            a.buscar(k)
            self.assertLessEqual(a.ultimo_costo, a.altura())
        a.buscar(-1)
        self.assertEqual(a.ultimo_costo, a.altura())

    def test_rango_visita_pocos_nodos(self):
        a = L.ArbolB(8)
        for k in range(50000):
            a.insertar(k, k)
        t0 = time.perf_counter()
        for _ in range(2000):
            self.assertEqual(len(list(a.rango(25000, 25009))), 10)
        self.assertLess(time.perf_counter() - t0, 3.0)  # O(log n + m): lejos de recorrer 50 000 claves

    def test_rendimiento_insercion(self):
        a = L.ArbolB(32)
        t0 = time.perf_counter()
        for k in range(60000):
            a.insertar(k, k)
        self.assertLess(time.perf_counter() - t0, 8.0)
        self.assertEqual(len(a), 60000)

    def test_claves_de_texto(self):
        a = L.ArbolB(2)
        palabras = "el rápido zorro marrón salta sobre el perro perezoso".split()
        for p in palabras:
            a.insertar(p, len(p))
        self.assertEqual([k for k, _ in a.items()], sorted(set(palabras)))
        self.assertTrue(a.validar())

    def test_validar_detecta_corrupcion(self):
        a = L.ArbolB(2)
        for k in range(30):
            a.insertar(k, k)
        a.raiz.claves[0], a.raiz.claves[-1] = a.raiz.claves[-1], a.raiz.claves[0]
        with self.assertRaises(ValueError):
            a.validar()


if __name__ == "__main__":
    unittest.main()
