import io
import json
import threading
import time
import unittest
import urllib.error
import urllib.request
from wsgiref.simple_server import WSGIRequestHandler, make_server
from wsgiref.validate import validator

import lab04_api_rest as L


def app_demo():
    app = L.App()
    datos = {1: {"id": 1, "nombre": "Ana"}, 2: {"id": 2, "nombre": "Bob"}}

    @app.get("/usuarios")
    def listar(p):
        return list(datos.values())

    @app.get("/usuarios/me")
    def yo(p):
        return {"id": 0, "nombre": "yo"}

    @app.get("/usuarios/{id:int}")
    def uno(p):
        u = datos.get(p.params["id"])
        if u is None:
            raise L.ErrorHTTP(404, "usuario no existe")
        return u

    @app.post("/usuarios")
    def crear(p):
        d = L.validar_esquema(p.json(), {"nombre": {"tipo": str, "largo_min": 1, "largo_max": 20}})
        nuevo = {"id": max(datos) + 1, **d}
        datos[nuevo["id"]] = nuevo
        return L.Respuesta(201, nuevo, {"Location": f"/usuarios/{nuevo['id']}"})

    @app.delete("/usuarios/{id:int}")
    def borrar(p):
        datos.pop(p.params["id"], None)
        return None

    @app.get("/boom")
    def boom(p):
        raise RuntimeError("secreto interno 12345")

    @app.get("/tupla")
    def tupla(p):
        return 202, {"ok": True}

    @app.get("/no-json")
    def no_json(p):
        return {"x": object()}

    @app.get("/archivos/{nombre}/v/{ver:int}")
    def archivo(p):
        return p.params

    return app, datos


class TestRuteo(unittest.TestCase):
    def setUp(self):
        self.app, self.datos = app_demo()
        self.c = L.ClientePrueba(self.app)

    def test_get_basico(self):
        r = self.c.get("/usuarios/1")
        self.assertEqual((r.estado, r.cuerpo), (200, {"id": 1, "nombre": "Ana"}))

    def test_parametro_int_convertido(self):
        r = self.c.get("/archivos/foto.png/v/12")
        self.assertEqual(r.cuerpo, {"nombre": "foto.png", "ver": 12})
        self.assertIsInstance(r.cuerpo["ver"], int)

    def test_parametro_int_invalido_es_404(self):
        for ruta in ("/usuarios/abc", "/usuarios/-1", "/usuarios/1.5", "/usuarios/1/x"):
            self.assertEqual(self.c.get(ruta).estado, 404, ruta)

    def test_estatica_gana_a_dinamica(self):
        self.assertEqual(self.c.get("/usuarios/me").cuerpo["nombre"], "yo")

    def test_barra_final_se_ignora(self):
        self.assertEqual(self.c.get("/usuarios/1/").estado, 200)
        self.assertEqual(self.c.get("/usuarios/").estado, 200)

    def test_404_formato_uniforme(self):
        r = self.c.get("/nada")
        self.assertEqual(r.estado, 404)
        self.assertEqual(r.cuerpo["error"]["codigo"], "no_encontrado")
        self.assertIn("mensaje", r.cuerpo["error"])

    def test_405_con_allow(self):
        r = self.c.solicitar("PUT", "/usuarios/1")
        self.assertEqual(r.estado, 405)
        self.assertEqual(r.cabeceras["Allow"], "DELETE, GET")
        self.assertEqual(r.cuerpo["error"]["codigo"], "metodo_no_permitido")
        self.assertEqual(self.c.solicitar("PATCH", "/usuarios").cabeceras["Allow"], "GET, POST")

    def test_metodo_minuscula(self):
        self.assertEqual(self.c.solicitar("get", "/usuarios/1").estado, 200)

    def test_crear_201_y_location(self):
        r = self.c.post("/usuarios", json_={"nombre": "Cy"})
        self.assertEqual(r.estado, 201)
        self.assertEqual(r.cabeceras["Location"], "/usuarios/3")
        self.assertEqual(self.c.get("/usuarios/3").cuerpo["nombre"], "Cy")

    def test_delete_devuelve_204_sin_cuerpo(self):
        r = self.c.delete("/usuarios/1")
        self.assertEqual((r.estado, r.cuerpo, r.bytes()), (204, None, b""))
        self.assertEqual(self.c.get("/usuarios/1").estado, 404)

    def test_tupla_estado_cuerpo(self):
        r = self.c.get("/tupla")
        self.assertEqual((r.estado, r.cuerpo), (202, {"ok": True}))

    def test_error_inesperado_no_filtra_detalles(self):
        r = self.c.get("/boom")
        self.assertEqual(r.estado, 500)
        self.assertNotIn("12345", json.dumps(r.cuerpo))
        self.assertEqual(r.cuerpo["error"]["codigo"], "error_interno")

    def test_cuerpo_no_serializable_es_500(self):
        self.assertEqual(self.c.get("/no-json").estado, 500)

    def test_registro_duplicado_y_patrones_invalidos(self):
        with self.assertRaises(ValueError):
            self.app.get("/usuarios")(lambda p: None)
        for patron in ("sin-barra", "/a/{x}/{x}"):
            with self.assertRaises(ValueError):
                L.compilar_patron(patron)

    def test_caracteres_especiales_en_patron_son_literales(self):
        app = L.App()
        app.get("/a.b/{x}")(lambda p: p.params)
        c = L.ClientePrueba(app)
        self.assertEqual(c.get("/a.b/z").estado, 200)
        self.assertEqual(c.get("/aXb/z").estado, 404)

    def test_consulta_en_la_ruta(self):
        app = L.App()
        app.get("/q")(lambda p: p.consulta)
        r = L.ClientePrueba(app).get("/q?a=1&b=&a=2")
        self.assertEqual(r.cuerpo, {"a": "1", "b": ""})


class TestJSONyValidacion(unittest.TestCase):
    def setUp(self):
        self.app, _ = app_demo()
        self.c = L.ClientePrueba(self.app)

    def test_json_invalido_400(self):
        r = self.c.post("/usuarios", cuerpo=b"{no es json", cabeceras={"Content-Type": "application/json"})
        self.assertEqual(r.estado, 400)

    def test_json_con_bytes_invalidos_400(self):
        r = self.c.post("/usuarios", cuerpo=b"\xff\xfe", cabeceras={"Content-Type": "application/json"})
        self.assertEqual(r.estado, 400)

    def test_cuerpo_vacio_400(self):
        self.assertEqual(self.c.post("/usuarios", cabeceras={"Content-Type": "application/json"}).estado, 400)

    def test_content_type_incorrecto_415(self):
        r = self.c.post("/usuarios", cuerpo=b'{"nombre":"x"}', cabeceras={"Content-Type": "text/plain"})
        self.assertEqual(r.estado, 415)
        self.assertEqual(r.cuerpo["error"]["codigo"], "tipo_no_soportado")

    def test_content_type_con_charset_ok(self):
        r = self.c.post("/usuarios", cuerpo=b'{"nombre":"x"}',
                        cabeceras={"content-type": "Application/JSON; charset=utf-8"})
        self.assertEqual(r.estado, 201)

    def test_validacion_422_con_detalles(self):
        r = self.c.post("/usuarios", json_={"nombre": ""})
        self.assertEqual(r.estado, 422)
        self.assertEqual(r.cuerpo["error"]["detalles"], [{"campo": "nombre", "error": "mínimo 1 caracteres"}])

    def test_cuerpo_demasiado_grande_413(self):
        app = L.App(max_cuerpo=10)
        app.post("/x")(lambda p: {})
        r = L.ClientePrueba(app).post("/x", cuerpo=b"x" * 11)
        self.assertEqual(r.estado, 413)

    def test_esquema_todos_los_errores_a_la_vez(self):
        esq = {"nombre": {"tipo": str, "largo_max": 3}, "edad": {"tipo": int, "min": 0, "max": 150},
               "activo": {"tipo": bool}, "nota": {"tipo": str, "requerido": False},
               "rol": {"tipo": str, "opciones": ["a", "b"]}, "precio": {"tipo": float, "min": 0}}
        with self.assertRaises(L.ErrorHTTP) as cm:
            L.validar_esquema({"nombre": "largo!", "edad": True, "rol": "z", "precio": -1}, esq)
        self.assertEqual(cm.exception.estado, 422)
        self.assertEqual([d["campo"] for d in cm.exception.detalles], ["nombre", "edad", "activo", "rol", "precio"])
        ok = L.validar_esquema({"nombre": "abc", "edad": 30, "activo": False, "rol": "a", "precio": 3,
                                "extra": "se ignora", "nota": None}, esq)
        self.assertEqual(ok, {"nombre": "abc", "edad": 30, "activo": False, "rol": "a", "precio": 3.0})
        self.assertIsInstance(ok["precio"], float)

    def test_esquema_rechaza_no_dict(self):
        for malo in ([], "x", 3, None):
            with self.assertRaises(L.ErrorHTTP) as cm:
                L.validar_esquema(malo, {"a": {"tipo": int}})
            self.assertEqual(cm.exception.estado, 422)

    def test_bool_no_es_int(self):
        with self.assertRaises(L.ErrorHTTP):
            L.validar_esquema({"n": True}, {"n": {"tipo": int}})
        with self.assertRaises(L.ErrorHTTP):
            L.validar_esquema({"n": False}, {"n": {"tipo": float}})


class TestPaginacion(unittest.TestCase):
    def setUp(self):
        self.items = [{"id": i * 2, "v": i} for i in range(1, 51)]    # ids 2,4,...,100

    def recorrer(self, limite, items=None):
        items, cur, vistos, paginas = items or self.items, None, [], 0
        while True:
            p = L.paginar(items, cur, limite)
            vistos += p["datos"]
            paginas += 1
            cur = p["siguiente"]
            if cur is None:
                return vistos, paginas

    def test_recorre_todo_sin_perder_ni_repetir(self):
        for limite in (1, 7, 10, 50, 100):
            vistos, _ = self.recorrer(limite)
            self.assertEqual(vistos, self.items, limite)

    def test_numero_de_paginas_y_ultima_sin_cursor(self):
        _, paginas = self.recorrer(10)
        self.assertEqual(paginas, 5)
        p = L.paginar(self.items, None, 50)
        self.assertIsNone(p["siguiente"])
        self.assertEqual(len(p["datos"]), 50)

    def test_lista_vacia(self):
        self.assertEqual(L.paginar([], None, 5), {"datos": [], "siguiente": None})

    def test_cursor_estable_ante_inserciones(self):
        p1 = L.paginar(self.items, None, 10)
        items = [{"id": 1, "v": "nuevo-al-principio"}] + self.items       # llega algo antes del cursor
        p2 = L.paginar(items, p1["siguiente"], 10)
        self.assertEqual([x["id"] for x in p2["datos"]], list(range(22, 42, 2)))   # no repite ni salta

    def test_cursor_de_id_inexistente_sigue_en_el_siguiente(self):
        c = L.codificar_cursor(5)
        self.assertEqual(L.paginar(self.items, c, 2)["datos"][0]["id"], 6)

    def test_cursor_ida_y_vuelta_y_opaco(self):
        for i in (0, 1, 255, 10**12):
            c = L.codificar_cursor(i)
            self.assertEqual(L.decodificar_cursor(c), i)
            self.assertNotIn("=", c)
            self.assertNotIn("id", c)

    def test_cursor_corrupto_400(self):
        for malo in ("", "###", "e30", "bm90LWpzb24", L.codificar_cursor(1)[:-3] + "!!", "eyJpZCI6InUifQ"):
            with self.assertRaises(L.ErrorHTTP, msg=malo) as cm:
                L.decodificar_cursor(malo)
            self.assertEqual(cm.exception.estado, 400)

    def test_limite_invalido(self):
        for malo in (0, -1, 101, "abc", None, "5.5"):
            with self.assertRaises(L.ErrorHTTP, msg=repr(malo)) as cm:
                L.paginar(self.items, None, malo)
            self.assertEqual(cm.exception.estado, 400)
        self.assertEqual(len(L.paginar(self.items, None, "5")["datos"]), 5)
        self.assertEqual(len(L.paginar(self.items, None, 200, max_limite=500)["datos"]), 50)

    def test_rendimiento_no_es_lineal_por_pagina(self):
        grande = [{"id": i} for i in range(1, 200001)]
        t0 = time.perf_counter()
        vistos, _ = self.recorrer(100, grande)
        self.assertEqual(len(vistos), 200000)
        self.assertLess(time.perf_counter() - t0, 3.0)

    def test_via_endpoint(self):
        app = L.App()
        app.get("/items")(lambda p: L.paginar(self.items, p.consulta.get("cursor"), p.consulta.get("limite", 20)))
        c = L.ClientePrueba(app)
        r = c.get("/items?limite=30")
        r2 = c.get("/items", consulta={"limite": "30", "cursor": r.cuerpo["siguiente"]})
        self.assertEqual(len(r.cuerpo["datos"]) + len(r2.cuerpo["datos"]), 50)
        self.assertEqual(c.get("/items?cursor=zzz").estado, 400)


class TestMiddleware(unittest.TestCase):
    def test_orden_de_middleware(self):
        app, traza = L.App(), []

        def mk(nombre):
            def mw(p, sig):
                traza.append("entra " + nombre)
                r = sig(p)
                traza.append("sale " + nombre)
                return r
            return mw
        app.usar(mk("A")); app.usar(mk("B"))
        app.get("/")(lambda p: traza.append("manejador"))
        L.ClientePrueba(app).get("/")
        self.assertEqual(traza, ["entra A", "entra B", "manejador", "sale B", "sale A"])

    def test_middleware_puede_cortocircuitar(self):
        app = L.App()
        app.usar(lambda p, sig: L.respuesta_error(401, "falta token") if "authorization" not in p.cabeceras else sig(p))
        app.get("/x")(lambda p: {"ok": 1})
        c = L.ClientePrueba(app)
        self.assertEqual(c.get("/x").estado, 401)
        self.assertEqual(c.get("/x", cabeceras={"Authorization": "t"}).estado, 200)

    def test_middleware_ve_respuestas_de_error(self):
        app, vistos = L.App(), []
        app.usar(lambda p, sig: (lambda r: (vistos.append(r.estado), r)[1])(sig(p)))
        app.get("/x")(lambda p: (_ for _ in ()).throw(L.ErrorHTTP(409, "choque")))
        L.ClientePrueba(app).get("/x")
        L.ClientePrueba(app).get("/no-existe")
        self.assertEqual(vistos, [409, 404])

    def test_excepcion_en_middleware_es_500_o_su_error(self):
        app = L.App()
        app.usar(lambda p, sig: 1 / 0)
        self.assertEqual(L.ClientePrueba(app).get("/x").estado, 500)
        app2 = L.App()
        app2.usar(lambda p, sig: (_ for _ in ()).throw(L.ErrorHTTP(403, "no")))
        self.assertEqual(L.ClientePrueba(app2).get("/x").estado, 403)

    def test_id_de_peticion(self):
        app, n = L.App(), iter(range(1, 100))
        app.usar(L.middleware_id_peticion(lambda: f"id{next(n)}"))
        app.get("/x")(lambda p: {"id": p.id})
        c = L.ClientePrueba(app)
        r = c.get("/x")
        self.assertEqual((r.cuerpo["id"], r.cabeceras["X-Request-ID"]), ("id1", "id1"))
        r = c.get("/x", cabeceras={"X-Request-ID": "mio"})
        self.assertEqual((r.cuerpo["id"], r.cabeceras["X-Request-ID"]), ("mio", "mio"))
        self.assertEqual(c.get("/nada").cabeceras["X-Request-ID"], "id2")

    def test_etag(self):
        app, contenido = L.App(), {"v": 1}
        app.usar(L.middleware_etag())
        app.get("/x")(lambda p: contenido)
        app.post("/x")(lambda p: contenido)
        c = L.ClientePrueba(app)
        r = c.get("/x")
        etag = r.cabeceras["ETag"]
        self.assertRegex(etag, r'^"[0-9a-f]{16}"$')
        self.assertEqual(c.get("/x").cabeceras["ETag"], etag)               # determinista
        r304 = c.get("/x", cabeceras={"If-None-Match": etag})
        self.assertEqual((r304.estado, r304.bytes(), r304.cabeceras["ETag"]), (304, b"", etag))
        self.assertEqual(c.get("/x", cabeceras={"If-None-Match": '"otro", ' + etag}).estado, 304)
        self.assertEqual(c.get("/x", cabeceras={"If-None-Match": "*"}).estado, 304)
        self.assertEqual(c.get("/x", cabeceras={"If-None-Match": '"otro"'}).estado, 200)
        contenido["v"] = 2
        self.assertEqual(c.get("/x", cabeceras={"If-None-Match": etag}).estado, 200)   # cambió
        self.assertNotIn("ETag", c.post("/x").cabeceras)                    # solo GET
        self.assertNotIn("ETag", c.get("/nada").cabeceras)                  # solo 200


class TestIdempotencia(unittest.TestCase):
    def montar(self, demora=0):
        app, self.creados = L.App(), []
        self.almacen = {}
        app.usar(L.middleware_idempotencia(self.almacen))

        @app.post("/pagos")
        def pagar(p):
            if demora:
                time.sleep(demora)
            self.creados.append(p.json())
            return L.Respuesta(201, {"pago": len(self.creados)}, {"Location": f"/pagos/{len(self.creados)}"})

        @app.post("/falla")
        def falla(p):
            self.creados.append(1)
            if len(self.creados) == 1:
                raise RuntimeError("transitorio")
            return {"ok": True}
        return L.ClientePrueba(app)

    def test_repeticion_devuelve_lo_mismo_sin_reejecutar(self):
        c = self.montar()
        h = {"Idempotency-Key": "k1"}
        r1 = c.post("/pagos", json_={"monto": 5}, cabeceras=h)
        r2 = c.post("/pagos", json_={"monto": 5}, cabeceras=h)
        self.assertEqual((r1.estado, r1.cuerpo), (201, {"pago": 1}))
        self.assertEqual((r2.estado, r2.cuerpo, r2.cabeceras["Location"]), (201, {"pago": 1}, "/pagos/1"))
        self.assertEqual(r2.cabeceras["Idempotent-Replay"], "true")
        self.assertNotIn("Idempotent-Replay", r1.cabeceras)
        self.assertEqual(len(self.creados), 1)

    def test_claves_distintas_son_operaciones_distintas(self):
        c = self.montar()
        c.post("/pagos", json_={"monto": 5}, cabeceras={"Idempotency-Key": "a"})
        c.post("/pagos", json_={"monto": 5}, cabeceras={"Idempotency-Key": "b"})
        self.assertEqual(len(self.creados), 2)

    def test_sin_clave_no_hay_idempotencia(self):
        c = self.montar()
        c.post("/pagos", json_={"monto": 5})
        c.post("/pagos", json_={"monto": 5})
        self.assertEqual(len(self.creados), 2)

    def test_misma_clave_otro_cuerpo_422(self):
        c = self.montar()
        h = {"Idempotency-Key": "k"}
        c.post("/pagos", json_={"monto": 5}, cabeceras=h)
        r = c.post("/pagos", json_={"monto": 6}, cabeceras=h)
        self.assertEqual(r.estado, 422)
        self.assertEqual(r.cuerpo["error"]["codigo"], "clave_reutilizada")
        self.assertEqual(len(self.creados), 1)

    def test_las_respuestas_5xx_no_se_guardan(self):
        c = self.montar()
        h = {"Idempotency-Key": "z"}
        self.assertEqual(c.post("/falla", cabeceras=h).estado, 500)
        self.assertEqual(c.post("/falla", cabeceras=h).estado, 200)          # el reintento sí se ejecuta
        self.assertEqual(c.post("/falla", cabeceras=h).cabeceras["Idempotent-Replay"], "true")

    def test_las_4xx_si_se_guardan(self):
        c = self.montar()
        h = {"Idempotency-Key": "q"}
        self.assertEqual(c.post("/pagos", cuerpo=b"{", cabeceras={**h, "Content-Type": "application/json"}).estado, 400)
        r = c.post("/pagos", cuerpo=b"{", cabeceras={**h, "Content-Type": "application/json"})
        self.assertEqual(r.estado, 400)
        self.assertEqual(r.cabeceras["Idempotent-Replay"], "true")

    def test_la_respuesta_guardada_no_se_corrompe(self):
        c = self.montar()
        h = {"Idempotency-Key": "k"}
        r1 = c.post("/pagos", json_={"monto": 5}, cabeceras=h)
        r1.cuerpo["pago"] = 999
        r1.cabeceras["X"] = "mutado"
        r2 = c.post("/pagos", json_={"monto": 5}, cabeceras=h)
        self.assertEqual(r2.cuerpo, {"pago": 1})
        self.assertNotIn("X", r2.cabeceras)

    def test_get_no_se_ve_afectado(self):
        app = L.App(); n = []
        app.usar(L.middleware_idempotencia({}))
        app.get("/x")(lambda p: n.append(1) or {"n": len(n)})
        c = L.ClientePrueba(app)
        h = {"Idempotency-Key": "k"}
        c.get("/x", cabeceras=h); c.get("/x", cabeceras=h)
        self.assertEqual(len(n), 2)

    def test_concurrencia_misma_clave_ejecuta_una_vez(self):
        c = self.montar(demora=0.05)
        resultados = []

        def hilo():
            resultados.append(c.post("/pagos", json_={"monto": 1}, cabeceras={"Idempotency-Key": "doble-click"}))

        hilos = [threading.Thread(target=hilo) for _ in range(10)]
        [h.start() for h in hilos]
        [h.join() for h in hilos]
        self.assertEqual(len(self.creados), 1)
        self.assertEqual({r.estado for r in resultados}, {201})
        self.assertEqual({json.dumps(r.cuerpo) for r in resultados}, {'{"pago": 1}'})
        self.assertEqual(sum("Idempotent-Replay" in r.cabeceras for r in resultados), 9)


class Reloj:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


class TestLimitadorTasa(unittest.TestCase):
    def test_cubo_se_agota_y_recarga(self):
        r = Reloj()
        lim = L.LimitadorTasa(3, 1.0, r)
        self.assertEqual([lim.permitir("a")[0] for _ in range(3)], [True] * 3)
        ok, espera = lim.permitir("a")
        self.assertFalse(ok)
        self.assertAlmostEqual(espera, 1.0)
        r.t += 0.5
        ok, espera = lim.permitir("a")
        self.assertFalse(ok)
        self.assertAlmostEqual(espera, 0.5)               # el rechazo no consumió ni reinició nada
        r.t += 0.5
        self.assertEqual(lim.permitir("a"), (True, 0.0))
        self.assertFalse(lim.permitir("a")[0])

    def test_no_supera_la_capacidad(self):
        r = Reloj()
        lim = L.LimitadorTasa(2, 10.0, r)
        lim.permitir("a")
        r.t += 1000
        self.assertEqual([lim.permitir("a")[0] for _ in range(3)], [True, True, False])

    def test_claves_independientes(self):
        lim = L.LimitadorTasa(1, 0.001, Reloj())
        self.assertTrue(lim.permitir("a")[0])
        self.assertFalse(lim.permitir("a")[0])
        self.assertTrue(lim.permitir("b")[0])

    def test_costo(self):
        lim = L.LimitadorTasa(10, 1.0, Reloj())
        self.assertTrue(lim.permitir("a", 7)[0])
        ok, espera = lim.permitir("a", 5)
        self.assertFalse(ok)
        self.assertAlmostEqual(espera, 2.0)
        with self.assertRaises(ValueError):
            lim.permitir("a", 11)
        with self.assertRaises(ValueError):
            lim.permitir("a", 0)

    def test_parametros_invalidos(self):
        for args in ((0, 1), (1, 0), (-1, 1)):
            with self.assertRaises(ValueError):
                L.LimitadorTasa(*args)

    def test_hilos_no_exceden_la_capacidad(self):
        lim = L.LimitadorTasa(100, 0.0001, Reloj())
        ok = []

        def hilo():
            for _ in range(50):
                ok.append(lim.permitir("k")[0])

        hilos = [threading.Thread(target=hilo) for _ in range(8)]
        [h.start() for h in hilos]
        [h.join() for h in hilos]
        self.assertEqual(sum(ok), 100)

    def test_middleware_429_retry_after(self):
        r, app = Reloj(), L.App()
        app.usar(L.middleware_limite_tasa(L.LimitadorTasa(2, 0.5, r)))
        app.get("/x")(lambda p: {"ok": 1})
        c = L.ClientePrueba(app)
        self.assertEqual([c.get("/x").estado for _ in range(2)], [200, 200])
        bloqueada = c.get("/x")
        self.assertEqual(bloqueada.estado, 429)
        self.assertEqual(bloqueada.cabeceras["Retry-After"], "2")
        self.assertEqual(bloqueada.cuerpo["error"]["codigo"], "demasiadas_solicitudes")
        r.t += 0.25
        self.assertEqual(c.get("/x").cabeceras["Retry-After"], "2")           # faltan 1.5 s -> redondea hacia arriba
        r.t += 2
        self.assertEqual(c.get("/x").estado, 200)

    def test_middleware_por_clave_de_api(self):
        app = L.App()
        app.usar(L.middleware_limite_tasa(L.LimitadorTasa(1, 0.001, Reloj())))
        app.get("/x")(lambda p: {})
        c = L.ClientePrueba(app)
        self.assertEqual(c.get("/x", cabeceras={"X-API-Key": "u1"}).estado, 200)
        self.assertEqual(c.get("/x", cabeceras={"X-API-Key": "u1"}).estado, 429)
        self.assertEqual(c.get("/x", cabeceras={"X-API-Key": "u2"}).estado, 200)

    def test_retry_after_minimo_1(self):
        r, app = Reloj(), L.App()
        app.usar(L.middleware_limite_tasa(L.LimitadorTasa(1, 1000.0, r)))
        app.get("/x")(lambda p: {})
        c = L.ClientePrueba(app)
        c.get("/x")
        self.assertEqual(c.get("/x").cabeceras["Retry-After"], "1")


# ----------------------------- WSGI -------------------------------------------
def llamar_wsgi(app, metodo, ruta, cuerpo=b"", cabeceras=None, qs="", largo=None, validar=True):
    environ = {"REQUEST_METHOD": metodo, "PATH_INFO": ruta, "QUERY_STRING": qs, "SERVER_NAME": "t",
               "SERVER_PORT": "80", "SERVER_PROTOCOL": "HTTP/1.1", "wsgi.version": (1, 0),
               "wsgi.url_scheme": "http", "wsgi.input": io.BytesIO(cuerpo), "wsgi.errors": io.StringIO(),
               "wsgi.multithread": False, "wsgi.multiprocess": False, "wsgi.run_once": False,
               "SCRIPT_NAME": ""}
    if cuerpo or largo is not None:
        environ["CONTENT_LENGTH"] = str(len(cuerpo) if largo is None else largo)
    for k, v in (cabeceras or {}).items():
        environ["CONTENT_TYPE" if k == "Content-Type" else "HTTP_" + k.upper().replace("-", "_")] = v
    caja = {}

    def start_response(estado, cab, exc_info=None):
        caja["estado"], caja["cab"] = estado, dict(cab)

    aplicacion = validator(app.wsgi) if validar else app.wsgi
    it = aplicacion(environ, start_response)
    try:
        cuerpo_resp = b"".join(it)
    finally:
        if hasattr(it, "close"):
            it.close()
    return caja["estado"], caja["cab"], cuerpo_resp


class TestWSGI(unittest.TestCase):
    def setUp(self):
        self.app, _ = app_demo()

    def test_get(self):
        estado, cab, cuerpo = llamar_wsgi(self.app, "GET", "/usuarios/1")
        self.assertEqual(estado, "200 OK")
        self.assertEqual(json.loads(cuerpo), {"id": 1, "nombre": "Ana"})
        self.assertEqual(cab["Content-Type"], "application/json; charset=utf-8")
        self.assertEqual(cab["Content-Length"], str(len(cuerpo)))

    def test_post_json(self):
        estado, cab, cuerpo = llamar_wsgi(self.app, "POST", "/usuarios", b'{"nombre":"Z\xc3\xa9"}',
                                          {"Content-Type": "application/json"})
        self.assertEqual(estado, "201 Created")
        self.assertEqual(json.loads(cuerpo)["nombre"], "Zé")
        self.assertEqual(cab["Location"], "/usuarios/3")

    def test_204_sin_content_type_y_largo_cero(self):
        estado, cab, cuerpo = llamar_wsgi(self.app, "DELETE", "/usuarios/1")
        self.assertEqual((estado, cuerpo, cab["Content-Length"]), ("204 No Content", b"", "0"))
        self.assertNotIn("Content-Type", cab)

    def test_404_y_405(self):
        self.assertEqual(llamar_wsgi(self.app, "GET", "/nada")[0], "404 Not Found")
        estado, cab, _ = llamar_wsgi(self.app, "PUT", "/usuarios")
        self.assertEqual((estado, cab["Allow"]), ("405 Method Not Allowed", "GET, POST"))

    def test_cabeceras_http_en_minusculas_y_consulta(self):
        app = L.App()
        app.get("/eco")(lambda p: {"h": p.cabeceras.get("x-mi-cabecera"), "q": p.consulta})
        _, _, cuerpo = llamar_wsgi(app, "GET", "/eco", cabeceras={"X-Mi-Cabecera": "hola"}, qs="a=1&a=2&b=%C3%B1")
        self.assertEqual(json.loads(cuerpo), {"h": "hola", "q": {"a": "1", "b": "ñ"}})

    def test_ruta_con_utf8(self):
        app = L.App()
        app.get("/cafés/{x}")(lambda p: p.params)
        ruta = "/cafés/ñandú".encode("utf-8").decode("latin-1")             # así la entrega el servidor WSGI
        _, _, cuerpo = llamar_wsgi(app, "GET", ruta)
        self.assertEqual(json.loads(cuerpo), {"x": "ñandú"})

    def test_cuerpo_grande_413_sin_leerlo(self):
        app = L.App(max_cuerpo=5)
        app.post("/x")(lambda p: {})
        estado, _, _ = llamar_wsgi(app, "POST", "/x", b"123456")
        self.assertTrue(estado.startswith("413"))

    def test_content_length_invalido(self):
        env_estado = llamar_wsgi(self.app, "POST", "/usuarios", b"", largo=-1, validar=False)[0]
        self.assertTrue(env_estado.startswith("400"))

    def test_500_no_filtra(self):
        estado, _, cuerpo = llamar_wsgi(self.app, "GET", "/boom")
        self.assertTrue(estado.startswith("500"))
        self.assertNotIn(b"12345", cuerpo)


class _Silencioso(WSGIRequestHandler):
    def log_message(self, *a, **k):
        pass


class TestServidorReal(unittest.TestCase):
    def setUp(self):
        self.app, _ = app_demo()
        self.srv = make_server("127.0.0.1", 0, self.app.wsgi, handler_class=_Silencioso)
        self.url = f"http://127.0.0.1:{self.srv.server_port}"
        self.hilo = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.hilo.start()

    def tearDown(self):
        self.srv.shutdown()
        self.hilo.join(5)
        self.srv.server_close()

    def pedir(self, metodo, ruta, datos=None):
        req = urllib.request.Request(self.url + ruta, method=metodo,
                                     data=None if datos is None else json.dumps(datos).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            with e:
                return e.code, dict(e.headers), e.read()

    def test_flujo_completo_por_http(self):
        estado, _, cuerpo = self.pedir("GET", "/usuarios/2")
        self.assertEqual((estado, json.loads(cuerpo)["nombre"]), (200, "Bob"))
        estado, cab, cuerpo = self.pedir("POST", "/usuarios", {"nombre": "Dan"})
        self.assertEqual((estado, cab["Location"]), (201, "/usuarios/3"))
        self.assertEqual(self.pedir("DELETE", "/usuarios/3")[0], 204)
        self.assertEqual(self.pedir("GET", "/usuarios/3")[0], 404)
        self.assertEqual(self.pedir("PUT", "/usuarios/1", {})[0], 405)
        self.assertEqual(self.pedir("POST", "/usuarios", {"nombre": ""})[0], 422)


if __name__ == "__main__":
    unittest.main()
