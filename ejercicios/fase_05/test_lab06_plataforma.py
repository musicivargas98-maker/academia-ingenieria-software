import math
import random
import threading
import unittest

from lab06_plataforma import (Autoescalador, CicloError, Contador, Gauge, Histograma, Plan, Registro, aplicar,
                              consumo_presupuesto, debe_alertar, dias_hasta_agotar, disponibilidad,
                              disponibilidad_paralelo, disponibilidad_serie, ejecutar_pipeline, expandir_matriz,
                              minutos_permitidos, niveles_paralelos, orden_topologico, parsear_exposicion,
                              planificar, replicas_deseadas, rolling_update, servidores_necesarios, tasa,
                              tasa_quema)


class Reloj:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


# ============================================================ grafo y topologia
class TestTopologico(unittest.TestCase):
    def test_orden_basico(self):
        g = {"app": ["db", "red"], "db": ["red"], "red": []}
        self.assertEqual(orden_topologico(g), ["red", "db", "app"])

    def test_desempate_alfabetico_y_determinista(self):
        g = {"c": [], "a": [], "b": [], "z": ["a"]}
        self.assertEqual(orden_topologico(g), ["a", "b", "c", "z"])
        self.assertEqual(orden_topologico(dict(reversed(list(g.items())))), ["a", "b", "c", "z"])

    def test_vacio(self):
        self.assertEqual(orden_topologico({}), [])
        self.assertEqual(niveles_paralelos({}), [])

    def test_dependencia_inexistente(self):
        with self.assertRaises(ValueError) as cm:
            orden_topologico({"a": ["fantasma"]})
        self.assertIn("fantasma", str(cm.exception))

    def test_ciclo_simple_y_mensaje(self):
        with self.assertRaises(CicloError) as cm:
            orden_topologico({"a": ["b"], "b": ["a"]})
        self.assertEqual(cm.exception.ciclo, ["a", "b", "a"])
        self.assertIn("a -> b -> a", str(cm.exception))
        self.assertIsInstance(cm.exception, ValueError)

    def test_autociclo(self):
        with self.assertRaises(CicloError) as cm:
            orden_topologico({"a": ["a"]})
        self.assertEqual(cm.exception.ciclo, ["a", "a"])

    def test_ciclo_detras_de_nodos_validos(self):
        g = {"ok": [], "x": ["ok", "y"], "y": ["z"], "z": ["x"], "w": ["x"]}
        with self.assertRaises(CicloError) as cm:
            orden_topologico(g)
        c = cm.exception.ciclo
        self.assertEqual(c[0], c[-1])
        self.assertEqual(set(c), {"x", "y", "z"})
        for a, b in zip(c, c[1:]):
            self.assertIn(b, g[a])             # cada paso es una arista real

    def test_valido_en_grafos_aleatorios(self):
        rnd = random.Random(1)
        for _ in range(100):
            n = rnd.randint(1, 15)
            nombres = [f"n{i}" for i in range(n)]
            g = {nombres[i]: [m for m in nombres[:i] if rnd.random() < 0.3] for i in range(n)}
            rnd.shuffle(nombres)
            g = {k: g[k] for k in nombres}
            orden = orden_topologico(g)
            self.assertEqual(sorted(orden), sorted(g))
            pos = {x: i for i, x in enumerate(orden)}
            for nodo, deps in g.items():
                self.assertTrue(all(pos[d] < pos[nodo] for d in deps))

    def test_dependencias_repetidas(self):
        self.assertEqual(orden_topologico({"a": [], "b": ["a", "a"]}), ["a", "b"])

    def test_niveles(self):
        g = {"lint": [], "unit": [], "build": ["lint", "unit"], "e2e": ["build"], "docs": ["lint"]}
        self.assertEqual(niveles_paralelos(g), [["lint", "unit"], ["build", "docs"], ["e2e"]])

    def test_nivel_es_el_camino_mas_largo(self):
        g = {"a": [], "b": ["a"], "c": ["a", "b"]}
        self.assertEqual(niveles_paralelos(g), [["a"], ["b"], ["c"]])

    def test_niveles_con_ciclo(self):
        with self.assertRaises(CicloError):
            niveles_paralelos({"a": ["b"], "b": ["a"]})


# ====================================================================== IaC
class TestPlan(unittest.TestCase):
    DEPS = {"vm": ["red", "disco"], "lb": ["vm"], "dns": ["lb"]}

    def test_estado_vacio_crea_todo_en_orden(self):
        deseado = {n: {"v": 1} for n in ("red", "disco", "vm", "lb", "dns")}
        p = planificar(deseado, {}, self.DEPS)
        self.assertEqual(p.crear, ["disco", "red", "vm", "lb", "dns"])
        self.assertEqual((p.actualizar, p.reemplazar, p.borrar), ([], [], []))

    def test_borrado_en_orden_inverso(self):
        actual = {n: {"v": 1} for n in ("red", "disco", "vm", "lb", "dns")}
        p = planificar({}, actual, self.DEPS)
        self.assertEqual(p.borrar, ["dns", "lb", "vm", "red", "disco"])
        self.assertEqual(p.crear, [])

    def test_actualizar_in_place(self):
        d = {"red": {"cidr": "10.0.0.0/16", "tag": "b"}}
        a = {"red": {"cidr": "10.0.0.0/16", "tag": "a"}}
        self.assertEqual(planificar(d, a, inmutables=("cidr",)), Plan([], ["red"], [], []))

    def test_cambio_de_campo_inmutable_reemplaza(self):
        d = {"red": {"cidr": "10.1.0.0/16", "tag": "a"}}
        a = {"red": {"cidr": "10.0.0.0/16", "tag": "a"}}
        self.assertEqual(planificar(d, a, inmutables=("cidr",)), Plan([], [], ["red"], []))

    def test_sin_cambios_plan_vacio(self):
        e = {"a": {"x": [1, 2], "y": {"z": 1}}}
        p = planificar(e, {"a": {"x": [1, 2], "y": {"z": 1}}})
        self.assertEqual(p, Plan([], [], [], []))

    def test_plan_mixto(self):
        deseado = {"a": {"v": 2}, "b": {"v": 1}, "nuevo": {"v": 1}}
        actual = {"a": {"v": 1}, "b": {"v": 1}, "viejo": {"v": 1}}
        self.assertEqual(planificar(deseado, actual), Plan(["nuevo"], ["a"], [], ["viejo"]))

    def test_dependencia_fuera_del_estado_deseado(self):
        with self.assertRaises(ValueError):
            planificar({"vm": {}}, {}, {"vm": ["red"]})

    def test_ciclo_en_dependencias(self):
        with self.assertRaises(CicloError):
            planificar({"a": {}, "b": {}}, {}, {"a": ["b"], "b": ["a"]})

    def test_aplicar_converge_y_es_idempotente(self):
        deseado = {"red": {"cidr": "A"}, "vm": {"tam": 2}, "db": {"v": 1}}
        actual = {"red": {"cidr": "B"}, "vm": {"tam": 2}, "huerfano": {"x": 1}}
        p = planificar(deseado, actual, {"vm": ["red"]}, inmutables=("cidr",))
        self.assertEqual((p.crear, p.reemplazar, p.borrar), (["db"], ["red"], ["huerfano"]))
        nuevo = aplicar(p, deseado, actual)
        self.assertEqual(nuevo, deseado)
        self.assertEqual(planificar(deseado, nuevo, {"vm": ["red"]}, inmutables=("cidr",)), Plan([], [], [], []))

    def test_aplicar_no_muta_ni_comparte_referencias(self):
        deseado = {"a": {"lista": [1]}}
        actual = {"b": {"x": 1}}
        p = planificar(deseado, actual)
        nuevo = aplicar(p, deseado, actual)
        nuevo["a"]["lista"].append(2)
        self.assertEqual(deseado, {"a": {"lista": [1]}})
        self.assertEqual(actual, {"b": {"x": 1}})

    def test_deriva_manual_se_detecta(self):
        deseado = {"sg": {"puertos": [443]}}
        real = {"sg": {"puertos": [443, 22]}}            # alguien abrio el 22 a mano
        p = planificar(deseado, real)
        self.assertEqual(p.actualizar, ["sg"])
        self.assertEqual(aplicar(p, deseado, real), deseado)

    def test_convergencia_aleatoria(self):
        rnd = random.Random(5)
        for _ in range(100):
            nombres = [f"r{i}" for i in range(8)]
            deseado = {n: {"v": rnd.randint(0, 2)} for n in nombres if rnd.random() < 0.6}
            actual = {n: {"v": rnd.randint(0, 2)} for n in nombres if rnd.random() < 0.6}
            deps = {n: [m for m in nombres[:i] if m in deseado and rnd.random() < 0.3] for i, n in enumerate(nombres) if n in deseado}
            p = planificar(deseado, actual, deps)
            self.assertEqual(aplicar(p, deseado, actual), deseado)
            self.assertEqual(planificar(deseado, deseado, deps), Plan([], [], [], []))


# ====================================================================== CI/CD
class TestPipeline(unittest.TestCase):
    def trabajo(self, nombre, bitacora, necesita=(), falla=False, clave=None, valor=None):
        def accion(entradas):
            bitacora.append(nombre)
            if falla:
                raise RuntimeError(f"{nombre} fallo")
            return valor if valor is not None else nombre.upper()
        return {"necesita": list(necesita), "accion": accion, "clave_cache": clave}

    def test_orden_y_paso_de_resultados(self):
        b = []
        entradas_vistas = {}

        def build(entradas):
            entradas_vistas.update(entradas)
            return "artefacto"
        t = {"lint": self.trabajo("lint", b), "test": self.trabajo("test", b),
             "build": {"necesita": ["lint", "test"], "accion": build}}
        r = ejecutar_pipeline(t)
        self.assertEqual(b, ["lint", "test"])
        self.assertEqual(r.orden, ["lint", "test", "build"])
        self.assertEqual(r.estados, {"lint": "ok", "test": "ok", "build": "ok"})
        self.assertEqual(entradas_vistas, {"lint": "LINT", "test": "TEST"})
        self.assertEqual(r.resultados["build"], "artefacto")

    def test_fallo_omite_dependientes_pero_no_independientes(self):
        b = []
        t = {"a": self.trabajo("a", b), "b": self.trabajo("b", b, ["a"], falla=True),
             "c": self.trabajo("c", b, ["b"]), "d": self.trabajo("d", b, ["c"]), "e": self.trabajo("e", b, ["a"])}
        r = ejecutar_pipeline(t)
        self.assertEqual(r.estados, {"a": "ok", "b": "fallido", "c": "omitido", "d": "omitido", "e": "ok"})
        self.assertEqual(b, ["a", "b", "e"])
        self.assertEqual(str(r.errores["b"]), "b fallo")
        self.assertNotIn("c", r.resultados)

    def test_cache_evita_reejecutar(self):
        cache = {}
        b1, b2 = [], []
        def armar(b):
            return {"dep": self.trabajo("dep", b, clave="dep@h1", valor="v1"),
                    "app": self.trabajo("app", b, ["dep"], clave="app@h9")}
        r1 = ejecutar_pipeline(armar(b1), cache)
        self.assertEqual((r1.estados, b1), ({"dep": "ok", "app": "ok"}, ["dep", "app"]))
        r2 = ejecutar_pipeline(armar(b2), cache)
        self.assertEqual((r2.estados, b2), ({"dep": "cache", "app": "cache"}, []))
        self.assertEqual(r2.resultados["dep"], "v1")

    def test_cache_parcial_cambia_la_clave_aguas_abajo(self):
        cache = {}
        b = []
        ejecutar_pipeline({"dep": self.trabajo("dep", b, clave="dep@1"), "app": self.trabajo("app", b, ["dep"], clave="app@1")}, cache)
        b.clear()
        r = ejecutar_pipeline({"dep": self.trabajo("dep", b, clave="dep@2"), "app": self.trabajo("app", b, ["dep"], clave="app@2")}, cache)
        self.assertEqual((r.estados, b), ({"dep": "ok", "app": "ok"}, ["dep", "app"]))

    def test_fallos_no_se_guardan_en_cache(self):
        cache = {}
        ejecutar_pipeline({"a": self.trabajo("a", [], falla=True, clave="k")}, cache)
        self.assertEqual(cache, {})

    def test_sin_cache_se_ignora_la_clave(self):
        b = []
        ejecutar_pipeline({"a": self.trabajo("a", b, clave="k")})
        ejecutar_pipeline({"a": self.trabajo("a", b, clave="k")})
        self.assertEqual(b, ["a", "a"])

    def test_dependiente_de_un_trabajo_en_cache_corre(self):
        cache = {"base@1": "BASE"}
        b = []
        r = ejecutar_pipeline({"base": self.trabajo("base", b, clave="base@1"), "x": self.trabajo("x", b, ["base"])}, cache)
        self.assertEqual((r.estados, b), ({"base": "cache", "x": "ok"}, ["x"]))

    def test_ciclo(self):
        with self.assertRaises(CicloError):
            ejecutar_pipeline({"a": self.trabajo("a", [], ["b"]), "b": self.trabajo("b", [], ["a"])})

    def test_vacio_y_sin_necesita(self):
        self.assertEqual(ejecutar_pipeline({}).estados, {})
        r = ejecutar_pipeline({"x": {"accion": lambda e: 5}})
        self.assertEqual((r.estados, r.resultados), ({"x": "ok"}, {"x": 5}))

    def test_resultado_falsy_cuenta_como_cache(self):
        cache = {}
        ejecutar_pipeline({"a": {"accion": lambda e: 0, "clave_cache": "k"}}, cache)
        r = ejecutar_pipeline({"a": {"accion": lambda e: self.fail("no debia correr"), "clave_cache": "k"}}, cache)
        self.assertEqual((r.estados, r.resultados), ({"a": "cache"}, {"a": 0}))


class TestMatriz(unittest.TestCase):
    def test_producto_en_orden(self):
        m = expandir_matriz({"os": ["linux", "win"], "py": ["3.11", "3.12"]})
        self.assertEqual(m, [{"os": "linux", "py": "3.11"}, {"os": "linux", "py": "3.12"},
                             {"os": "win", "py": "3.11"}, {"os": "win", "py": "3.12"}])

    def test_excluir_parcial(self):
        m = expandir_matriz({"os": ["linux", "win", "mac"], "py": ["3.11", "3.12"]}, excluir=[{"os": "win", "py": "3.11"}, {"os": "mac"}])
        self.assertEqual(m, [{"os": "linux", "py": "3.11"}, {"os": "linux", "py": "3.12"}, {"os": "win", "py": "3.12"}])

    def test_incluir_al_final_y_copias(self):
        extra = {"os": "linux", "py": "3.13", "experimental": True}
        m = expandir_matriz({"os": ["linux"], "py": ["3.12"]}, incluir=[extra])
        self.assertEqual(m[-1], extra)
        m[-1]["x"] = 1
        self.assertNotIn("x", extra)

    def test_tamano(self):
        self.assertEqual(len(expandir_matriz({"a": range(3), "b": range(4), "c": range(5)})), 60)

    def test_sin_ejes(self):
        self.assertEqual(expandir_matriz({}), [{}])


# ====================================================================== SLO
class TestSLO(unittest.TestCase):
    def test_minutos_permitidos(self):
        self.assertAlmostEqual(minutos_permitidos(0.999), 43.2)
        self.assertAlmostEqual(minutos_permitidos(0.9999), 4.32)
        self.assertAlmostEqual(minutos_permitidos(0.99, dias=7), 100.8)

    def test_validacion_del_slo(self):
        for slo in (0, 1, 1.5, -0.1):
            with self.assertRaises(ValueError):
                minutos_permitidos(slo)
            with self.assertRaises(ValueError):
                tasa_quema(slo, 1, 10)

    def test_disponibilidad(self):
        self.assertEqual(disponibilidad(999, 1000), 0.999)
        self.assertEqual(disponibilidad(0, 0), 1.0)
        for args in ((5, 3), (-1, 3), (0, -1)):
            with self.assertRaises(ValueError):
                disponibilidad(*args)

    def test_consumo_del_presupuesto(self):
        self.assertAlmostEqual(consumo_presupuesto(0.999, 9995, 10000), 0.5)
        self.assertAlmostEqual(consumo_presupuesto(0.999, 9990, 10000), 1.0)
        self.assertGreater(consumo_presupuesto(0.999, 9900, 10000), 1.0)
        self.assertEqual(consumo_presupuesto(0.999, 10000, 10000), 0.0)

    def test_tasa_de_quema(self):
        self.assertAlmostEqual(tasa_quema(0.999, 1, 1000), 1.0)
        self.assertAlmostEqual(tasa_quema(0.999, 144, 10000), 14.4)
        self.assertEqual(tasa_quema(0.999, 0, 1000), 0.0)
        self.assertEqual(tasa_quema(0.999, 0, 0), 0.0)

    def test_alerta_multiventana(self):
        slo = 0.999
        # 1 h y 5 min: umbral 14.4 (consume el 2 % del presupuesto mensual en 1 h)
        self.assertTrue(debe_alertar(slo, (150, 10000), (20, 1000), 14.4))
        self.assertFalse(debe_alertar(slo, (150, 10000), (1, 1000), 14.4))          # ya se recupero
        self.assertFalse(debe_alertar(slo, (5, 10000), (20, 1000), 14.4))           # pico breve
        # (con floats no pruebes igualdad exacta en el umbral: 0.0144 / 0.001 = 14.399999999999999)
        self.assertTrue(debe_alertar(slo, (145, 10000), (15, 1000), 14.4))

    def test_dias_hasta_agotar(self):
        self.assertAlmostEqual(dias_hasta_agotar(1.0), 30.0)
        self.assertAlmostEqual(dias_hasta_agotar(14.4), 30 / 14.4)
        self.assertAlmostEqual(dias_hasta_agotar(2.0, consumido=0.5), 7.5)
        self.assertEqual(dias_hasta_agotar(0), math.inf)
        self.assertEqual(dias_hasta_agotar(5, consumido=1.2), 0.0)

    def test_composicion(self):
        self.assertAlmostEqual(disponibilidad_serie(0.999, 0.999, 0.999), 0.997002999, places=9)
        self.assertAlmostEqual(disponibilidad_paralelo(0.99, 0.99), 0.9999)
        self.assertEqual(disponibilidad_serie(), 1)
        self.assertLess(disponibilidad_serie(0.9999, 0.99), 0.99)             # lo serial nunca supera al peor
        self.assertGreater(disponibilidad_paralelo(0.9, 0.5), 0.9)            # lo redundante nunca baja del mejor

    def test_capacidad_ley_de_little(self):
        self.assertEqual(servidores_necesarios(1000, 0.2, 50, utilizacion_max=0.7), 6)
        self.assertEqual(servidores_necesarios(1000, 0.2, 50, 0.7, redundancia=1), 7)
        self.assertEqual(servidores_necesarios(10, 0.1, 100, 1.0), 1)
        for args in ((0, 1, 1), (1, 0, 1), (1, 1, 0)):
            with self.assertRaises(ValueError):
                servidores_necesarios(*args)
        with self.assertRaises(ValueError):
            servidores_necesarios(1, 1, 1, utilizacion_max=1.5)


# ================================================================== metricas
class TestMetricas(unittest.TestCase):
    def test_contador(self):
        c = Contador("peticiones", "ayuda")
        c.inc()
        c.inc(4, metodo="GET")
        c.inc(metodo="GET")
        self.assertEqual((c.valor(), c.valor(metodo="GET"), c.valor(metodo="POST")), (1, 5, 0))
        with self.assertRaises(ValueError):
            c.inc(-1)

    def test_etiquetas_en_cualquier_orden(self):
        c = Contador("x")
        c.inc(a="1", b="2")
        c.inc(b="2", a="1")
        self.assertEqual(c.valor(a="1", b="2"), 2)

    def test_etiqueta_invalida(self):
        with self.assertRaises(ValueError):
            Contador("x").inc(**{"mala-etiqueta": 1})

    def test_gauge(self):
        g = Gauge("cola")
        g.set(10)
        g.inc(5)
        g.dec(3)
        g.dec(20, region="eu")
        self.assertEqual((g.valor(), g.valor(region="eu")), (12, -20))

    def test_contador_thread_safe(self):
        c = Contador("n")
        hs = [threading.Thread(target=lambda: [c.inc() for _ in range(2000)]) for _ in range(8)]
        [h.start() for h in hs]
        [h.join() for h in hs]
        self.assertEqual(c.valor(), 16000)

    def test_histograma_validacion(self):
        for b in ([], [1, 1], [0, 1], [-1], [1, math.inf]):
            with self.assertRaises(ValueError):
                Histograma("h", b)

    def test_histograma_cuenta_y_suma(self):
        h = Histograma("lat", [0.1, 0.5, 1.0])
        for v in (0.05, 0.1, 0.3, 0.7, 5.0):
            h.observar(v)
        self.assertEqual((h.cuenta(), round(h.suma(), 6)), (5, 6.15))
        self.assertEqual((h.cuenta(ruta="/x"), h.suma(ruta="/x")), (0, 0.0))

    def test_cuantil_interpolado(self):
        h = Histograma("lat", [1, 2, 4])
        for v in [0.5] * 10 + [1.5] * 10 + [3.0] * 20:        # 40 observaciones
            h.observar(v)
        self.assertAlmostEqual(h.cuantil(0.25), 1.0)          # rango 10: justo el limite de la 1.a cubeta
        self.assertAlmostEqual(h.cuantil(0.5), 2.0)           # rango 20: fin de la 2.a
        self.assertAlmostEqual(h.cuantil(0.75), 3.0)          # rango 30: mitad de la 3.a (2..4)
        self.assertAlmostEqual(h.cuantil(1.0), 4.0)
        self.assertAlmostEqual(h.cuantil(0.0), 0.0 + 1 * (0 / 10))

    def test_cuantil_en_inf_y_sin_datos(self):
        h = Histograma("lat", [1, 2])
        self.assertIsNone(h.cuantil(0.5))
        for _ in range(10):
            h.observar(100)
        self.assertEqual(h.cuantil(0.99), 2)                  # no se puede interpolar en +Inf
        with self.assertRaises(ValueError):
            h.cuantil(1.5)

    def test_cuantil_cerca_de_la_verdad(self):
        rnd = random.Random(2)
        datos = [rnd.expovariate(1 / 0.2) for _ in range(20000)]
        h = Histograma("lat", [0.05 * 2 ** i for i in range(8)])
        for d in datos:
            h.observar(d)
        datos.sort()
        for q in (0.5, 0.9, 0.99):
            real = datos[int(q * len(datos))]
            self.assertLess(abs(h.cuantil(q) - real) / real, 0.35, q)

    def test_registro_reutiliza_y_valida(self):
        r = Registro()
        self.assertIs(r.contador("a_total"), r.contador("a_total"))
        with self.assertRaises(ValueError):
            r.gauge("a_total")
        with self.assertRaises(ValueError):
            r.contador("1mala")
        with self.assertRaises(ValueError):
            r.contador("con espacio")

    def test_formato_de_exposicion(self):
        r = Registro()
        c = r.contador("http_peticiones_total", "Peticiones HTTP")
        c.inc(3, metodo="GET", codigo="200")
        c.inc(metodo="POST", codigo="500")
        r.gauge("temperatura").set(21.5)
        esperado = (
            '# HELP http_peticiones_total Peticiones HTTP\n'
            '# TYPE http_peticiones_total counter\n'
            'http_peticiones_total{codigo="200",metodo="GET"} 3\n'
            'http_peticiones_total{codigo="500",metodo="POST"} 1\n'
            '# TYPE temperatura gauge\n'
            'temperatura 21.5\n')
        self.assertEqual(r.exponer(), esperado)

    def test_exposicion_de_histograma(self):
        r = Registro()
        h = r.histograma("lat_s", [0.1, 1], "Latencia")
        for v in (0.05, 0.5, 2):
            h.observar(v, ruta="/a")
        self.assertEqual(r.exponer(), (
            '# HELP lat_s Latencia\n'
            '# TYPE lat_s histogram\n'
            'lat_s_bucket{ruta="/a",le="0.1"} 1\n'
            'lat_s_bucket{ruta="/a",le="1"} 2\n'
            'lat_s_bucket{ruta="/a",le="+Inf"} 3\n'
            'lat_s_sum{ruta="/a"} 2.55\n'
            'lat_s_count{ruta="/a"} 3\n'))

    def test_escape_de_etiquetas(self):
        r = Registro()
        r.contador("e").inc(msg='dice "hola"\nc:\\dir')
        linea = r.exponer().splitlines()[1]
        self.assertEqual(linea, 'e{msg="dice \\"hola\\"\\nc:\\\\dir"} 1')
        self.assertEqual(list(parsear_exposicion(r.exponer()))[0][1], (("msg", 'dice "hola"\nc:\\dir'),))

    def test_ida_y_vuelta(self):
        r = Registro()
        r.contador("a_total").inc(7, x="1")
        r.gauge("g").set(-2.5)
        h = r.histograma("h", [1, 10])
        for v in (0.5, 5, 50):
            h.observar(v)
        m = parsear_exposicion(r.exponer())
        self.assertEqual(m[("a_total", (("x", "1"),))], 7)
        self.assertEqual(m[("g", ())], -2.5)
        self.assertEqual(m[("h_bucket", (("le", "+Inf"),))], 3)
        self.assertEqual(m[("h_bucket", (("le", "1"),))], 1)
        self.assertEqual(m[("h_sum", ())], 55.5)
        self.assertEqual(m[("h_count", ())], 3)

    def test_parseo_ignora_comentarios_y_falla_con_basura(self):
        self.assertEqual(parsear_exposicion("# HELP x y\n\n# TYPE x gauge\nx 1\n"), {("x", ()): 1.0})
        for malo in ("esto no es una metrica", "x{a=1} 3", "x abc"):
            with self.assertRaises(ValueError):
                parsear_exposicion(malo)

    def test_exposicion_vacia(self):
        self.assertEqual(Registro().exponer(), "\n")
        self.assertEqual(parsear_exposicion(Registro().exponer()), {})

    def test_tasa(self):
        self.assertEqual(tasa([(0, 0), (10, 50)]), 5.0)
        self.assertEqual(tasa([(0, 10), (10, 10)]), 0.0)
        self.assertEqual(tasa([(0, 1)]), 0.0)
        self.assertEqual(tasa([]), 0.0)
        self.assertEqual(tasa([(5, 1), (5, 9)]), 0.0)

    def test_tasa_con_reinicio_del_contador(self):
        # 0 -> 100, el proceso se reinicia y vuelve a 30: incremento real = 100 + 30
        self.assertEqual(tasa([(0, 0), (10, 100), (20, 30)]), 130 / 20)

    def test_tasa_ordena_las_muestras(self):
        self.assertEqual(tasa([(10, 50), (0, 0)]), 5.0)


# ============================================================ orquestacion
class TestRolling(unittest.TestCase):
    def test_surge_uno_sin_indisponibilidad(self):
        e = rolling_update(3, 3, surge=1, no_disponibles=0)
        self.assertEqual(e[0], (3, 0, 0))
        self.assertEqual(e[-1], (0, 3, 0))
        self.assertEqual(e[1], (3, 0, 1))                      # primero se crea 1 extra y se espera a que este listo
        for v, listos, arr in e:
            self.assertGreaterEqual(v + listos, 3)             # nunca hay menos de 3 disponibles
            self.assertLessEqual(v + listos + arr, 4)

    def test_sin_surge_con_una_indisponible(self):
        e = rolling_update(4, 4, surge=0, no_disponibles=1)
        for v, listos, arr in e:
            self.assertGreaterEqual(v + listos, 3)
            self.assertLessEqual(v + listos + arr, 4)
        self.assertEqual(e[-1], (0, 4, 0))

    def test_se_atasca_con_ambos_en_cero(self):
        with self.assertRaises(ValueError):
            rolling_update(3, 3, surge=0, no_disponibles=0)

    def test_negativos(self):
        for kw in ({"viejos": -1}, {"deseado": -1}, {"surge": -1}, {"no_disponibles": -1}):
            args = {"viejos": 3, "deseado": 3, "surge": 1, "no_disponibles": 0}
            args.update(kw)
            with self.assertRaises(ValueError):
                rolling_update(**args)

    def test_mas_surge_termina_en_menos_pasos(self):
        lento = len(rolling_update(10, 10, surge=1, no_disponibles=0))
        rapido = len(rolling_update(10, 10, surge=5, no_disponibles=0))
        self.assertLess(rapido, lento)

    def test_invariantes_en_muchas_configuraciones(self):
        for deseado in range(1, 13):
            for surge in range(0, 5):
                for nd in range(0, 4):
                    if surge == 0 and nd == 0:
                        continue
                    e = rolling_update(deseado, deseado, surge, nd)
                    self.assertEqual(e[-1], (0, deseado, 0))
                    for v, listos, arr in e:
                        self.assertGreaterEqual(v + listos, max(0, deseado - nd), (deseado, surge, nd, (v, listos, arr)))
                        self.assertLessEqual(v + listos + arr, deseado + surge)
                        self.assertLessEqual(listos + arr, deseado)

    def test_los_viejos_nunca_aumentan_y_los_listos_nunca_bajan(self):
        e = rolling_update(8, 8, 2, 1)
        for (v1, l1, _), (v2, l2, _) in zip(e, e[1:]):
            self.assertLessEqual(v2, v1)
            self.assertGreaterEqual(l2, l1)

    def test_ya_actualizado(self):
        self.assertEqual(rolling_update(0, 0, 1, 0), [(0, 0, 0)])

    def test_escalando_hacia_arriba_a_la_vez(self):
        e = rolling_update(2, 5, surge=1, no_disponibles=0)
        self.assertEqual(e[-1], (0, 5, 0))


class TestAutoescalado(unittest.TestCase):
    def test_formula(self):
        self.assertEqual(replicas_deseadas(4, 90, 60), 6)           # 4 * 1.5
        self.assertEqual(replicas_deseadas(10, 30, 60), 5)
        self.assertEqual(replicas_deseadas(3, 61, 60), 3)           # dentro de la tolerancia
        self.assertEqual(replicas_deseadas(3, 54, 60), 3)           # razon 0.9: aun dentro
        self.assertEqual(replicas_deseadas(3, 53, 60), 3)           # ceil(3*0.883) = 3
        self.assertEqual(replicas_deseadas(10, 10, 60), 2)

    def test_limites(self):
        self.assertEqual(replicas_deseadas(4, 600, 60, maximo=20), 20)
        self.assertEqual(replicas_deseadas(4, 1, 60, minimo=2), 2)
        self.assertEqual(replicas_deseadas(0, 100, 60, minimo=1), 1)

    def test_validacion(self):
        for kw in ({"objetivo": 0}, {"objetivo": 60, "minimo": 5, "maximo": 2}):
            args = {"actuales": 1, "metrica": 1, "objetivo": 60}
            args.update(kw)
            with self.assertRaises(ValueError):
                replicas_deseadas(**args)

    def test_sube_de_inmediato(self):
        r = Reloj()
        a = Autoescalador(objetivo=50, ventana_bajada=300, reloj=r)
        self.assertEqual(a.decidir(4, 100), 8)

    def test_baja_con_estabilizacion(self):
        r = Reloj()
        a = Autoescalador(objetivo=50, ventana_bajada=300, reloj=r)
        self.assertEqual(a.decidir(5, 100), 10)                     # t=0: pico
        r.t = 100
        self.assertEqual(a.decidir(10, 10), 10)                     # recomienda 2, pero hubo un 10 hace 100 s
        r.t = 299
        self.assertEqual(a.decidir(10, 10), 10)
        r.t = 301                                                    # el pico (t=0) salio de la ventana
        self.assertEqual(a.decidir(10, 10), 2)

    def test_nunca_baja_mas_de_lo_recomendado_ni_sube_al_bajar(self):
        r = Reloj()
        a = Autoescalador(objetivo=50, ventana_bajada=100, reloj=r)
        a.decidir(2, 200)                                            # recomienda 8
        r.t = 10
        self.assertEqual(a.decidir(3, 10), 3)                        # max(8, 1) = 8 pero no puede subir al bajar: min(actuales, 8)

    def test_oscilacion_amortiguada(self):
        r = Reloj()
        a = Autoescalador(objetivo=50, ventana_bajada=300, reloj=r)
        replicas = 5
        historial = []
        for i in range(60):
            r.t = i * 10
            metrica = 120 if i % 6 == 0 else 20                     # picos breves cada minuto
            replicas = a.decidir(replicas, metrica)
            historial.append(replicas)
        cambios = sum(1 for x, y in zip(historial, historial[1:]) if y < x)
        self.assertEqual(cambios, 0)                                 # con picos frecuentes no se baja nunca


if __name__ == "__main__":
    unittest.main()
