import unittest
from dataclasses import FrozenInstanceError

from lab01_patrones_solid import (
    AdaptadorPasarela, Combinado, DatosInvalidos, Descuento, EmailYaRegistrado,
    Err, EventBus, MontoFijoSiSuperaMinimo, Ok, Porcentaje, RepoUsuariosMemoria,
    Registro, ResultadoPago, ServicioRegistro, SinDescuento, Usuario,
    calcular_total, intentar, memoizar_con_ttl, reintentar,
)


class TestDescuentos(unittest.TestCase):
    LINEAS = [("libro", 2500, 2), ("lapiz", 150, 4)]       # subtotal 5600

    def test_sin_descuento(self):
        self.assertEqual(calcular_total(self.LINEAS), 5600)
        self.assertEqual(calcular_total(self.LINEAS, SinDescuento()), 5600)
        self.assertEqual(calcular_total([]), 0)

    def test_porcentaje(self):
        self.assertEqual(calcular_total(self.LINEAS, Porcentaje(10)), 5600 - 560)
        self.assertEqual(Porcentaje(0).aplicar(999), 999)
        self.assertEqual(Porcentaje(100).aplicar(999), 0)
        self.assertEqual(Porcentaje(15).aplicar(999), 999 - 149)      # 149,85 → se descuenta 149
        for malo in (-1, 101):
            with self.assertRaises(ValueError):
                Porcentaje(malo)

    def test_monto_fijo(self):
        d = MontoFijoSiSuperaMinimo(5000, 1000)
        self.assertEqual(d.aplicar(5000), 4000)
        self.assertEqual(d.aplicar(4999), 4999)
        self.assertEqual(MontoFijoSiSuperaMinimo(0, 500).aplicar(300), 0)    # nunca negativo

    def test_combinado_orden_importa(self):
        a = Combinado(Porcentaje(10), MontoFijoSiSuperaMinimo(5000, 1000))
        b = Combinado(MontoFijoSiSuperaMinimo(5000, 1000), Porcentaje(10))
        self.assertEqual(a.aplicar(5600), 5040 - 1000)        # 10 % -> 5040 (>=5000) -> 4040
        self.assertEqual(b.aplicar(5600), 4600 - 460)
        self.assertEqual(Combinado().aplicar(77), 77)

    def test_lineas_invalidas(self):
        for l in ([("x", 100, 0)], [("x", -1, 1)], [("x", 100, -2)]):
            with self.assertRaises(ValueError):
                calcular_total(l)

    def test_abierto_cerrado_un_descuento_nuevo_sin_tocar_calcular_total(self):
        class Black(Descuento):
            def aplicar(self, subtotal):
                return subtotal // 2

        self.assertEqual(calcular_total(self.LINEAS, Black()), 2800)
        self.assertEqual(calcular_total(self.LINEAS, Combinado(Black(), Porcentaje(50))), 1400)


class TestEventBus(unittest.TestCase):
    def test_publicar_y_orden(self):
        bus, log = EventBus(), []
        bus.suscribir("pago", lambda e, d: log.append(("a", e, d)))
        bus.suscribir("pago", lambda e, d: log.append(("b", e, d)))
        self.assertEqual(bus.publicar("pago", monto=5), 2)
        self.assertEqual(log, [("a", "pago", {"monto": 5}), ("b", "pago", {"monto": 5})])

    def test_sin_suscriptores(self):
        self.assertEqual(EventBus().publicar("nada"), 0)

    def test_comodin(self):
        bus, visto = EventBus(), []
        bus.suscribir("*", lambda e, d: visto.append(e))
        bus.suscribir("x", lambda e, d: visto.append("x!"))
        self.assertEqual(bus.publicar("x"), 2)
        self.assertEqual(visto, ["x!", "x"])        # primero los específicos
        bus.publicar("*")
        self.assertEqual(visto[-1], "*")

    def test_cancelar(self):
        bus, log = EventBus(), []
        cancelar = bus.suscribir("e", lambda e, d: log.append(1))
        bus.publicar("e")
        cancelar()
        cancelar()                      # idempotente
        bus.publicar("e")
        self.assertEqual(log, [1])

    def test_error_en_un_handler_no_detiene_a_los_demas(self):
        bus, log = EventBus(), []
        bus.suscribir("e", lambda e, d: 1 / 0)
        bus.suscribir("e", lambda e, d: log.append("ok"))
        self.assertEqual(bus.publicar("e"), 1)
        self.assertEqual(log, ["ok"])
        self.assertEqual(len(bus.errores), 1)
        self.assertEqual(bus.errores[0][0], "e")
        self.assertIsInstance(bus.errores[0][1], ZeroDivisionError)

    def test_handler_que_se_cancela_a_si_mismo(self):
        bus, log, cancelar = EventBus(), [], []

        def una_vez(e, d):
            log.append("una")
            cancelar[0]()

        cancelar.append(bus.suscribir("e", una_vez))
        bus.suscribir("e", lambda e, d: log.append("siempre"))
        bus.publicar("e")
        bus.publicar("e")
        self.assertEqual(log, ["una", "siempre", "siempre"])

    def test_cancelar_dos_veces_la_misma_funcion_cancela_solo_su_suscripcion(self):
        bus, log = EventBus(), []
        f = lambda e, d: log.append(1)      # noqa: E731
        c1 = bus.suscribir("e", f)
        bus.suscribir("e", f)
        c1()
        bus.publicar("e")
        self.assertEqual(log, [1])


class TestRegistro(unittest.TestCase):
    def setUp(self):
        self.reg = Registro()

        @self.reg.registrar("email")
        class Email:
            def __init__(self, destino="x"):
                self.destino = destino

        @self.reg.registrar("sms")
        class Sms:
            def __init__(self, numero):
                self.numero = numero

        self.Email, self.Sms = Email, Sms

    def test_crear(self):
        self.assertIsInstance(self.reg.crear("email"), self.Email)
        self.assertEqual(self.reg.crear("sms", "123").numero, "123")
        self.assertEqual(self.reg.crear("email", destino="a@b").destino, "a@b")

    def test_decorador_devuelve_la_clase(self):
        self.assertEqual(self.Email.__name__, "Email")

    def test_nombres_ordenados(self):
        self.assertEqual(self.reg.nombres(), ["email", "sms"])

    def test_desconocido(self):
        with self.assertRaises(KeyError) as cm:
            self.reg.crear("push")
        self.assertIn("email", str(cm.exception))
        self.assertIn("sms", str(cm.exception))

    def test_duplicado(self):
        with self.assertRaises(ValueError):
            self.reg.registrar("email")(object)

    def test_registros_independientes(self):
        self.assertEqual(Registro().nombres(), [])


class TestRepoYServicio(unittest.TestCase):
    def setUp(self):
        self.repo = RepoUsuariosMemoria()
        self.avisados = []
        self.svc = ServicioRegistro(self.repo, lambda p: "H:" + p, self.avisados.append)

    def test_repo_ids_y_busquedas(self):
        a = self.repo.guardar(Usuario("a@x.com", "h"))
        b = self.repo.guardar(Usuario("b@x.com", "h"))
        self.assertEqual((a.id, b.id), (1, 2))
        self.assertIs(self.repo.obtener(1), a)
        self.assertIsNone(self.repo.obtener(99))
        self.assertIs(self.repo.buscar_por_email("b@x.com"), b)
        self.assertIsNone(self.repo.buscar_por_email("zz"))
        a.password_hash = "nuevo"
        self.repo.guardar(a)
        self.assertEqual(self.repo.obtener(1).password_hash, "nuevo")
        self.assertEqual(len(self.repo.listar()), 2)
        self.assertTrue(self.repo.eliminar(1))
        self.assertFalse(self.repo.eliminar(1))
        self.assertEqual([u.id for u in self.repo.listar()], [2])
        self.assertEqual(self.repo.guardar(Usuario("c@x.com", "h")).id, 3)    # los ids no se reutilizan

    def test_registro_exitoso(self):
        u = self.svc.registrar("  Ana@Correo.COM ", "secreto123")
        self.assertEqual((u.email, u.password_hash, u.id), ("ana@correo.com", "H:secreto123", 1))
        self.assertEqual(self.avisados, ["ana@correo.com"])
        self.assertIs(self.repo.obtener(1), u)

    def test_duplicado_no_notifica(self):
        self.svc.registrar("a@x.com", "12345678")
        with self.assertRaises(EmailYaRegistrado):
            self.svc.registrar("A@X.com", "otra-clave")
        self.assertEqual(len(self.avisados), 1)
        self.assertEqual(len(self.repo.listar()), 1)

    def test_validaciones(self):
        for email, pw in (("sin-arroba", "12345678"), ("@x.com", "12345678"), ("a@", "12345678"),
                          ("a@b@c", "12345678"), ("a@x.com", "corta"), ("", "12345678")):
            with self.assertRaises(DatosInvalidos, msg=(email, pw)):
                self.svc.registrar(email, pw)
        self.assertEqual(self.repo.listar(), [])

    def test_si_falla_el_notificador_el_usuario_queda_guardado(self):
        def malo(email):
            raise ConnectionError("smtp caído")

        svc = ServicioRegistro(self.repo, str, malo)
        with self.assertRaises(ConnectionError):
            svc.registrar("a@x.com", "12345678")
        self.assertIsNotNone(self.repo.buscar_por_email("a@x.com"))

    def test_inyeccion_de_dependencias_con_dobles(self):
        class RepoFalso:
            def __init__(self):
                self.guardados = []

            def buscar_por_email(self, email):
                return None

            def guardar(self, u):
                u.id = 42
                self.guardados.append(u)
                return u

        repo = RepoFalso()
        u = ServicioRegistro(repo, lambda p: "x", lambda e: None).registrar("a@x.com", "12345678")
        self.assertEqual(u.id, 42)
        self.assertEqual(len(repo.guardados), 1)


class LegadoFalso:
    def __init__(self, respuesta):
        self.respuesta, self.llamadas = respuesta, []

    def cobrar_centavos(self, tarjeta, monto):
        self.llamadas.append((tarjeta, monto))
        if isinstance(self.respuesta, Exception):
            raise self.respuesta
        return self.respuesta


class TestAdapter(unittest.TestCase):
    def test_exito(self):
        legado = LegadoFalso({"codigo": "00", "ref": "TX-1"})
        r = AdaptadorPasarela(legado).cobrar(1500, "4111")
        self.assertEqual(r, ResultadoPago(True, "TX-1", None))
        self.assertEqual(legado.llamadas, [("4111", 1500)])

    def test_rechazo(self):
        r = AdaptadorPasarela(LegadoFalso({"codigo": "51", "ref": None})).cobrar(10, "t")
        self.assertEqual(r, ResultadoPago(False, None, "rechazado (51)"))

    def test_timeout(self):
        r = AdaptadorPasarela(LegadoFalso(TimeoutError())).cobrar(10, "t")
        self.assertEqual(r, ResultadoPago(False, None, "timeout"))

    def test_monto_invalido_no_llega_al_legado(self):
        legado = LegadoFalso({"codigo": "00", "ref": "x"})
        for monto in (0, -5):
            with self.assertRaises(ValueError):
                AdaptadorPasarela(legado).cobrar(monto, "t")
        self.assertEqual(legado.llamadas, [])

    def test_otros_errores_se_propagan(self):
        error = RuntimeError("bug")
        legado = LegadoFalso(error)
        with self.assertRaises(RuntimeError) as cm:
            AdaptadorPasarela(legado).cobrar(10, "t")
        self.assertIs(cm.exception, error)                 # la MISMA excepción, sin envolver
        self.assertEqual(legado.llamadas, [("t", 10)])


class TestReintentar(unittest.TestCase):
    def test_exito_al_tercer_intento_con_esperas(self):
        dormidos, estado = [], {"n": 0}

        @reintentar(5, (ConnectionError,), esperas=(1, 2, 4), dormir=dormidos.append)
        def inestable():
            estado["n"] += 1
            if estado["n"] < 3:
                raise ConnectionError("fallo")
            return "listo"

        self.assertEqual(inestable(), "listo")
        self.assertEqual(estado["n"], 3)
        self.assertEqual(dormidos, [1, 2])

    def test_agota_intentos_y_relanza_la_ultima(self):
        n = {"i": 0}

        @reintentar(3, (ValueError,), dormir=lambda s: None)
        def siempre():
            n["i"] += 1
            raise ValueError(f"intento {n['i']}")

        with self.assertRaises(ValueError) as cm:
            siempre()
        self.assertEqual(str(cm.exception), "intento 3")
        self.assertEqual(n["i"], 3)

    def test_excepcion_no_listada_no_reintenta(self):
        n = {"i": 0}

        @reintentar(5, (ConnectionError,), dormir=lambda s: None)
        def f():
            n["i"] += 1
            raise KeyError("x")

        with self.assertRaises(KeyError):
            f()
        self.assertEqual(n["i"], 1)

    def test_reutiliza_la_ultima_espera_y_sin_esperas_no_duerme(self):
        dormidos = []

        @reintentar(4, (ValueError,), esperas=(0.5,), dormir=dormidos.append)
        def f():
            raise ValueError

        with self.assertRaises(ValueError):
            f()
        self.assertEqual(dormidos, [0.5, 0.5, 0.5])
        dormidos.clear()

        @reintentar(3, (ValueError,), dormir=dormidos.append)
        def g():
            raise ValueError

        with self.assertRaises(ValueError):
            g()
        self.assertEqual(dormidos, [])

    def test_conserva_metadatos_y_argumentos(self):
        @reintentar(2)
        def suma(a, b=0):
            """suma dos números"""
            return a + b

        self.assertEqual((suma.__name__, suma.__doc__), ("suma", "suma dos números"))
        self.assertEqual(suma(2, b=3), 5)

    def test_veces_invalido(self):
        with self.assertRaises(ValueError):
            reintentar(0)


class TestMemoTTL(unittest.TestCase):
    def test_cache_y_expiracion(self):
        t = [0.0]

        @memoizar_con_ttl(10, reloj=lambda: t[0])
        def cuadrado(x):
            return x * x

        self.assertEqual(cuadrado(4), 16)
        self.assertEqual(cuadrado(4), 16)
        self.assertEqual(cuadrado.llamadas, 1)
        t[0] = 9.99
        cuadrado(4)
        self.assertEqual(cuadrado.llamadas, 1)
        t[0] = 10.0
        cuadrado(4)
        self.assertEqual(cuadrado.llamadas, 2)

    def test_argumentos_distintos_y_invalidar(self):
        @memoizar_con_ttl(100, reloj=lambda: 0)
        def f(a, b):
            return a + b

        f(1, 2); f(2, 1); f(1, 2)
        self.assertEqual(f.llamadas, 2)
        f.invalidar()
        f(1, 2)
        self.assertEqual(f.llamadas, 3)

    def test_cachea_valores_falsos(self):
        @memoizar_con_ttl(100, reloj=lambda: 0)
        def f(x):
            return None

        f(1); f(1)
        self.assertEqual(f.llamadas, 1)

    def test_no_cachea_excepciones(self):
        estado = {"n": 0}

        @memoizar_con_ttl(100, reloj=lambda: 0)
        def f(x):
            estado["n"] += 1
            if estado["n"] == 1:
                raise ValueError
            return "ok"

        with self.assertRaises(ValueError):
            f(1)
        self.assertEqual(f(1), "ok")


class TestResult(unittest.TestCase):
    def test_ok_y_err(self):
        self.assertTrue(Ok(1).es_ok())
        self.assertFalse(Err("x").es_ok())
        self.assertEqual(Ok(2).map(lambda v: v * 10), Ok(20))
        self.assertEqual(Err("e").map(lambda v: v * 10), Err("e"))
        self.assertEqual(Ok(2).unwrap_or(0), 2)
        self.assertEqual(Err("e").unwrap_or(0), 0)

    def test_and_then_encadena_y_corta(self):
        def dividir(a):
            return Ok(100 / a) if a else Err("división por cero")

        self.assertEqual(Ok(4).and_then(dividir), Ok(25.0))
        self.assertEqual(Ok(0).and_then(dividir), Err("división por cero"))
        self.assertEqual(Err("antes").and_then(dividir), Err("antes"))
        llamadas = []
        Err("e").and_then(lambda v: llamadas.append(v))
        self.assertEqual(llamadas, [])

    def test_intentar(self):
        self.assertEqual(intentar(int, "42"), Ok(42))
        r = intentar(int, "no")
        self.assertFalse(r.es_ok())
        self.assertIsInstance(r.error, ValueError)
        self.assertEqual(intentar(lambda a, b=1: a + b, 1, b=2), Ok(3))

    def test_no_captura_baseexception(self):
        def sale():
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            intentar(sale)

    def test_inmutables(self):
        o = Ok(1)
        with self.assertRaises(FrozenInstanceError):
            o.valor = 2
        self.assertEqual(o.map(lambda v: v + 1), Ok(2))     # devuelve uno nuevo
        self.assertEqual(o.valor, 1)

    def test_pipeline_realista(self):
        r = (intentar(int, "21").map(lambda n: n * 2)
             .and_then(lambda n: Ok(n) if n > 40 else Err("pequeño")))
        self.assertEqual(r, Ok(42))
        r2 = intentar(int, "x").map(lambda n: n * 2)
        self.assertFalse(r2.es_ok())


if __name__ == "__main__":
    unittest.main()
