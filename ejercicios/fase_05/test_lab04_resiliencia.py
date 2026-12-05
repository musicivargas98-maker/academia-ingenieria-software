import random
import threading
import unittest

from lab04_resiliencia import (AIMD, Bulkhead, BulkheadLleno, CircuitBreaker, CircuitoAbierto, DetectorFallos,
                               Plazo, PlazoVencido, PresupuestoReintentos, ReintentosAgotados, VentanaDeslizanteContador,
                               VentanaDeslizanteLog, VentanaFija, backoff, reintentar)


class Reloj:
    def __init__(self, t=0.0):
        self.t = t

    def __call__(self):
        return self.t

    def avanzar(self, dt):
        self.t += dt


class Falla(Exception):
    pass


class TestBackoff(unittest.TestCase):
    def test_exponencial_con_tope(self):
        self.assertEqual([backoff(k, base=1, factor=2, tope=10) for k in range(6)], [1, 2, 4, 8, 10, 10])

    def test_valores_por_defecto(self):
        self.assertAlmostEqual(backoff(0), 0.1)
        self.assertAlmostEqual(backoff(3), 0.8)
        self.assertEqual(backoff(50), 30.0)

    def test_intentos_enormes_no_desbordan(self):
        self.assertEqual(backoff(5000, base=1, factor=2, tope=60), 60)

    def test_jitter_completo_en_rango(self):
        rnd = random.Random(1)
        xs = [backoff(3, base=1, tope=100, jitter="completo", rnd=rnd) for _ in range(500)]
        self.assertTrue(all(0 <= x <= 8 for x in xs))
        self.assertGreater(max(xs), 7)
        self.assertLess(min(xs), 1)

    def test_jitter_igual_en_rango(self):
        rnd = random.Random(1)
        xs = [backoff(3, base=1, tope=100, jitter="igual", rnd=rnd) for _ in range(500)]
        self.assertTrue(all(4 <= x <= 8 for x in xs))

    def test_jitter_usa_el_rnd_inyectado(self):
        class Fijo:
            def random(self):
                return 0.25
        self.assertEqual(backoff(2, base=1, jitter="completo", rnd=Fijo()), 1.0)       # 0.25 * 4
        self.assertEqual(backoff(2, base=1, jitter="igual", rnd=Fijo()), 2.5)          # 2 + 0.25*2

    def test_validacion(self):
        with self.assertRaises(ValueError):
            backoff(-1)
        with self.assertRaises(ValueError):
            backoff(1, jitter="raro")

    def test_el_jitter_dispersa_a_la_manada(self):
        rnd = random.Random(2)
        sin = {backoff(4) for _ in range(100)}
        con = {round(backoff(4, jitter="completo", rnd=rnd), 6) for _ in range(100)}
        self.assertEqual(len(sin), 1)
        self.assertGreater(len(con), 90)


class TestReintentar(unittest.TestCase):
    def llamador(self, fallos, exc=Falla):
        estado = {"n": 0}

        def fn():
            estado["n"] += 1
            if estado["n"] <= fallos:
                raise exc(f"fallo {estado['n']}")
            return "ok"
        return fn, estado

    def test_exito_inmediato_no_duerme(self):
        esperas = []
        fn, st = self.llamador(0)
        self.assertEqual(reintentar(fn, dormir=esperas.append), "ok")
        self.assertEqual((st["n"], esperas), (1, []))

    def test_reintenta_hasta_tener_exito(self):
        esperas = []
        fn, st = self.llamador(2)
        r = reintentar(fn, intentos=5, base=1, jitter="ninguno", dormir=esperas.append)
        self.assertEqual((r, st["n"], esperas), ("ok", 3, [1, 2]))

    def test_agota_los_intentos(self):
        esperas = []
        fn, st = self.llamador(99)
        with self.assertRaises(ReintentosAgotados) as cm:
            reintentar(fn, intentos=4, base=1, jitter="ninguno", dormir=esperas.append)
        self.assertEqual(st["n"], 4)
        self.assertEqual(esperas, [1, 2, 4])                 # no duerme tras el ultimo intento
        self.assertEqual(cm.exception.intentos, 4)
        self.assertEqual(str(cm.exception.ultimo), "fallo 4")
        self.assertIs(cm.exception.__cause__, cm.exception.ultimo)

    def test_un_solo_intento(self):
        fn, st = self.llamador(99)
        with self.assertRaises(ReintentosAgotados) as cm:
            reintentar(fn, intentos=1, dormir=lambda s: self.fail("no debe dormir"))
        self.assertEqual(cm.exception.intentos, 1)

    def test_excepcion_no_reintentable_se_propaga_al_instante(self):
        fn, st = self.llamador(99, exc=KeyError)
        with self.assertRaises(KeyError):
            reintentar(fn, intentos=5, reintentable=(Falla,), dormir=lambda s: None)
        self.assertEqual(st["n"], 1)

    def test_intentos_invalidos(self):
        with self.assertRaises(ValueError):
            reintentar(lambda: 1, intentos=0)

    def test_usa_jitter_y_rnd(self):
        esperas = []
        fn, _ = self.llamador(3)
        reintentar(fn, intentos=4, base=1, jitter="completo", rnd=random.Random(5), dormir=esperas.append)
        r = random.Random(5)
        self.assertEqual(esperas, [r.random() * 1, r.random() * 2, r.random() * 4])

    def test_presupuesto_corta_la_tormenta(self):
        pres = PresupuestoReintentos(ratio=0.0, minimo=2)
        total = 0
        for _ in range(10):
            fn, st = self.llamador(99)
            with self.assertRaises(ReintentosAgotados):
                reintentar(fn, intentos=5, dormir=lambda s: None, presupuesto=pres)
            total += st["n"]
        # 10 llamadas logicas + solo 2 reintentos en total
        self.assertEqual(total, 12)
        self.assertEqual((pres.peticiones, pres.reintentos), (10, 2))

    def test_sin_presupuesto_se_reintenta_siempre(self):
        fn, st = self.llamador(2)
        self.assertEqual(reintentar(fn, intentos=3, dormir=lambda s: None), "ok")


class TestPresupuesto(unittest.TestCase):
    def test_proporcion(self):
        p = PresupuestoReintentos(ratio=0.1, minimo=10)
        for _ in range(1000):
            p.registrar_peticion()
        permitidos = sum(p.puede_reintentar() for _ in range(5000))
        self.assertEqual(permitidos, 110)                       # 10 + 0.1 * 1000

    def test_minimo_sin_trafico(self):
        p = PresupuestoReintentos(ratio=0.1, minimo=3)
        self.assertEqual([p.puede_reintentar() for _ in range(5)], [True, True, True, False, False])

    def test_el_trafico_repone_presupuesto(self):
        p = PresupuestoReintentos(ratio=0.5, minimo=0)
        self.assertFalse(p.puede_reintentar())
        p.registrar_peticion(), p.registrar_peticion()
        self.assertTrue(p.puede_reintentar())
        self.assertFalse(p.puede_reintentar())

    def test_validacion(self):
        with self.assertRaises(ValueError):
            PresupuestoReintentos(ratio=-1)


class TestCircuitBreaker(unittest.TestCase):
    def setUp(self):
        self.r = Reloj()
        self.cb = CircuitBreaker(umbral=3, espera=10, exitos_para_cerrar=2, excepciones=(Falla,), reloj=self.r)

    def falla(self):
        raise Falla("x")

    def provocar(self, n):
        for _ in range(n):
            with self.assertRaises(Falla):
                self.cb.llamar(self.falla)

    def test_cerrado_pasa_resultados_y_argumentos(self):
        self.assertEqual(self.cb.llamar(lambda a, b=1: a + b, 2, b=5), 7)
        self.assertEqual(self.cb.estado, "cerrado")

    def test_abre_tras_umbral_consecutivo(self):
        self.provocar(2)
        self.assertEqual(self.cb.estado, "cerrado")
        self.provocar(1)
        self.assertEqual(self.cb.estado, "abierto")

    def test_un_exito_reinicia_la_cuenta(self):
        self.provocar(2)
        self.cb.llamar(lambda: 1)
        self.provocar(2)
        self.assertEqual(self.cb.estado, "cerrado")

    def test_abierto_rechaza_sin_llamar(self):
        self.provocar(3)
        llamadas = []
        with self.assertRaises(CircuitoAbierto):
            self.cb.llamar(lambda: llamadas.append(1))
        self.assertEqual(llamadas, [])
        self.assertEqual(self.cb.rechazadas, 1)

    def test_semiabierto_tras_la_espera(self):
        self.provocar(3)
        self.r.avanzar(9.99)
        self.assertEqual(self.cb.estado, "abierto")
        self.r.avanzar(0.01)
        self.assertEqual(self.cb.estado, "semiabierto")

    def test_se_cierra_tras_los_exitos_pedidos(self):
        self.provocar(3)
        self.r.avanzar(10)
        self.cb.llamar(lambda: 1)
        self.assertEqual(self.cb.estado, "semiabierto")
        self.cb.llamar(lambda: 1)
        self.assertEqual(self.cb.estado, "cerrado")
        self.provocar(2)                                   # y empieza con la cuenta en cero
        self.assertEqual(self.cb.estado, "cerrado")

    def test_un_fallo_en_semiabierto_reabre_y_reinicia_la_espera(self):
        self.provocar(3)
        self.r.avanzar(10)
        self.provocar(1)
        self.assertEqual(self.cb.estado, "abierto")
        self.r.avanzar(9)
        self.assertEqual(self.cb.estado, "abierto")
        self.r.avanzar(1)
        self.assertEqual(self.cb.estado, "semiabierto")

    def test_semiabierto_solo_una_prueba_a_la_vez(self):
        self.provocar(3)
        self.r.avanzar(10)
        dentro = threading.Event()
        liberar = threading.Event()
        resultados = []

        def lenta():
            dentro.set()
            liberar.wait(5)
            return "ok"

        t = threading.Thread(target=lambda: resultados.append(self.cb.llamar(lenta)))
        t.start()
        self.assertTrue(dentro.wait(5))
        with self.assertRaises(CircuitoAbierto):
            self.cb.llamar(lambda: "segunda")
        liberar.set()
        t.join()
        self.assertEqual(resultados, ["ok"])
        self.assertEqual(self.cb.llamar(lambda: "ya puede"), "ya puede")

    def test_excepciones_ajenas_no_cuentan(self):
        for _ in range(10):
            with self.assertRaises(KeyError):
                self.cb.llamar(lambda: {}["x"])
        self.assertEqual(self.cb.estado, "cerrado")

    def test_excepcion_ajena_en_prueba_libera_el_semiabierto(self):
        self.provocar(3)
        self.r.avanzar(10)
        with self.assertRaises(KeyError):
            self.cb.llamar(lambda: {}["x"])
        self.assertEqual(self.cb.llamar(lambda: 1), 1)         # no quedo atascado en 'probando'

    def test_la_excepcion_original_se_propaga(self):
        err = Falla("original")
        with self.assertRaises(Falla) as cm:
            self.cb.llamar(lambda: (_ for _ in ()).throw(err))
        self.assertIs(cm.exception, err)

    def test_validacion(self):
        for kw in ({"umbral": 0}, {"exitos_para_cerrar": 0}, {"espera": -1}):
            with self.assertRaises(ValueError):
                CircuitBreaker(**kw)

    def test_concurrencia_no_rompe_contadores(self):
        cb = CircuitBreaker(umbral=50, espera=1000, reloj=Reloj())
        def trabajo():
            for _ in range(20):
                try:
                    cb.llamar(lambda: (_ for _ in ()).throw(Falla()))
                except (Falla, CircuitoAbierto):
                    pass
        hilos = [threading.Thread(target=trabajo) for _ in range(8)]
        [h.start() for h in hilos]
        [h.join() for h in hilos]
        self.assertEqual(cb.estado, "abierto")
        self.assertEqual(cb.rechazadas, 8 * 20 - 50)

    def test_proteccion_en_cascada(self):
        # el servicio dependiente esta caido: el breaker evita 990 llamadas inutiles
        llamadas = []
        def malo():
            llamadas.append(1)
            raise Falla()
        for _ in range(1000):
            try:
                self.cb.llamar(malo)
            except (Falla, CircuitoAbierto):
                pass
        self.assertEqual(len(llamadas), 3)


class TestVentanas(unittest.TestCase):
    def test_fija_borde_permite_doble(self):
        r = Reloj(9.9)
        v = VentanaFija(5, 10, r)
        a = sum(v.permitir() for _ in range(10))
        r.t = 10.0
        b = sum(v.permitir() for _ in range(10))
        self.assertEqual((a, b), (5, 5))                     # 10 peticiones en 0.1 s: el defecto

    def test_log_no_permite_rafaga_en_el_borde(self):
        r = Reloj(9.9)
        v = VentanaDeslizanteLog(5, 10, r)
        a = sum(v.permitir() for _ in range(10))
        r.t = 10.0
        b = sum(v.permitir() for _ in range(10))
        self.assertEqual((a, b), (5, 0))

    def test_log_semantica_exacta(self):
        r = Reloj()
        v = VentanaDeslizanteLog(3, 10, r)
        for t in (0, 1, 2):
            r.t = t
            self.assertTrue(v.permitir())
        r.t = 3
        self.assertFalse(v.permitir())
        r.t = 9.99
        self.assertFalse(v.permitir())
        r.t = 10                                             # la marca de t=0 sale (0 <= 10 - 10)
        self.assertTrue(v.permitir())
        r.t = 10.5
        self.assertFalse(v.permitir())                       # marcas vigentes: 1, 2, 10

    def test_log_no_registra_las_rechazadas(self):
        r = Reloj()
        v = VentanaDeslizanteLog(1, 10, r)
        self.assertTrue(v.permitir())
        for t in range(1, 10):
            r.t = t
            self.assertFalse(v.permitir())                   # intentar no extiende el castigo
        r.t = 10
        self.assertTrue(v.permitir())

    def test_claves_independientes(self):
        r = Reloj()
        for cls in (VentanaFija, VentanaDeslizanteLog, VentanaDeslizanteContador):
            v = cls(1, 10, r)
            self.assertTrue(v.permitir("a"))
            self.assertTrue(v.permitir("b"))
            self.assertFalse(v.permitir("a"))

    def test_contador_pondera_la_ventana_anterior(self):
        r = Reloj()
        v = VentanaDeslizanteContador(10, 10, r)
        r.t = 0
        self.assertEqual(sum(v.permitir() for _ in range(10)), 10)
        r.t = 15                                             # mitad de la ventana 1: previa pesa 0.5 -> 5
        self.assertEqual(sum(v.permitir() for _ in range(10)), 5)
        r.t = 19.9999                                        # casi al final: la previa (5) pesa ~0
        self.assertGreaterEqual(sum(v.permitir() for _ in range(10)), 4)

    def test_contador_olvida_tras_dos_ventanas(self):
        r = Reloj()
        v = VentanaDeslizanteContador(4, 10, r)
        for _ in range(4):
            v.permitir()
        r.t = 25
        self.assertEqual(sum(v.permitir() for _ in range(10)), 4)

    def test_contador_cerca_del_log_con_trafico_aleatorio(self):
        rnd = random.Random(8)
        r1, r2 = Reloj(), Reloj()
        exacta = VentanaDeslizanteLog(20, 10, r1)
        aprox = VentanaDeslizanteContador(20, 10, r2)
        acepta_exacta = acepta_aprox = 0
        t = 0.0
        for _ in range(4000):
            t += rnd.expovariate(3.0)
            r1.t = r2.t = t
            acepta_exacta += exacta.permitir()
            acepta_aprox += aprox.permitir()
        self.assertLess(abs(acepta_exacta - acepta_aprox) / acepta_exacta, 0.15)

    def test_ninguna_ventana_deslizante_supera_el_limite_en_ninguna_ventana(self):
        rnd = random.Random(3)
        r = Reloj()
        v = VentanaDeslizanteLog(7, 5, r)
        aceptadas = []
        t = 0.0
        for _ in range(3000):
            t += rnd.random()
            r.t = t
            if v.permitir():
                aceptadas.append(t)
        for i, ti in enumerate(aceptadas):
            en_ventana = sum(1 for x in aceptadas[i:] if x < ti + 5)
            self.assertLessEqual(en_ventana, 7)


class TestBulkhead(unittest.TestCase):
    def test_validacion(self):
        with self.assertRaises(ValueError):
            Bulkhead(0)

    def test_resultado_y_liberacion(self):
        b = Bulkhead(1)
        self.assertEqual(b.ejecutar(lambda x, y=0: x + y, 1, y=2), 3)
        self.assertEqual(b.en_uso, 0)

    def test_libera_aunque_falle(self):
        b = Bulkhead(1)
        with self.assertRaises(ZeroDivisionError):
            b.ejecutar(lambda: 1 / 0)
        self.assertEqual(b.en_uso, 0)
        self.assertEqual(b.ejecutar(lambda: "ok"), "ok")

    def test_rechaza_rapido_cuando_esta_lleno(self):
        b = Bulkhead(2)
        dentro = threading.Barrier(3)
        salir = threading.Event()

        def lenta():
            dentro.wait(5)
            salir.wait(5)

        hilos = [threading.Thread(target=lambda: b.ejecutar(lenta)) for _ in range(2)]
        [h.start() for h in hilos]
        dentro.wait(5)
        self.assertEqual(b.en_uso, 2)
        with self.assertRaises(BulkheadLleno):
            b.ejecutar(lambda: None)
        salir.set()
        [h.join() for h in hilos]
        self.assertEqual(b.en_uso, 0)

    def test_nunca_supera_el_maximo_bajo_carga(self):
        b = Bulkhead(3)
        visto = []
        lock = threading.Lock()
        actual = [0]

        def trabajo():
            with lock:
                actual[0] += 1
                visto.append(actual[0])
            for _ in range(200):
                pass
            with lock:
                actual[0] -= 1

        def hilo():
            for _ in range(100):
                try:
                    b.ejecutar(trabajo)
                except BulkheadLleno:
                    pass
        hs = [threading.Thread(target=hilo) for _ in range(8)]
        [h.start() for h in hs]
        [h.join() for h in hs]
        self.assertLessEqual(max(visto), 3)
        self.assertEqual(b.en_uso, 0)


class TestPlazo(unittest.TestCase):
    def test_restante_y_expiracion(self):
        r = Reloj(100)
        p = Plazo(5, r)
        self.assertEqual(p.restante(), 5)
        self.assertFalse(p.expirado)
        p.verificar()
        r.avanzar(4.5)
        self.assertEqual(p.restante(), 0.5)
        r.avanzar(0.5)
        self.assertTrue(p.expirado)
        self.assertEqual(p.restante(), 0)
        with self.assertRaises(PlazoVencido):
            p.verificar()
        r.avanzar(100)
        self.assertEqual(p.restante(), 0)

    def test_hijo_nunca_excede_al_padre(self):
        r = Reloj()
        p = Plazo(10, r)
        self.assertEqual(p.hijo(3).restante(), 3)
        r.avanzar(8)
        self.assertEqual(p.hijo(3).restante(), 2)

    def test_cadena_de_llamadas_comparte_el_presupuesto(self):
        r = Reloj()
        total = Plazo(1.0, r)
        gastado = []
        for _ in range(10):
            try:
                total.verificar()
            except PlazoVencido:
                break
            hijo = total.hijo(0.3)
            r.avanzar(min(hijo.restante(), 0.4))
            gastado.append(1)
        self.assertEqual(len(gastado), 4)                     # 0.3+0.3+0.3+0.1

    def test_cero_y_negativo(self):
        self.assertTrue(Plazo(0, Reloj()).expirado)
        with self.assertRaises(ValueError):
            Plazo(-1)

    def test_hijo_comparte_el_reloj(self):
        r = Reloj()
        h = Plazo(10, r).hijo(5)
        r.avanzar(5)
        self.assertTrue(h.expirado)


class TestDetector(unittest.TestCase):
    def test_vivos_y_sospechosos(self):
        r = Reloj()
        d = DetectorFallos(5, r)
        d.latido("a"), d.latido("b")
        r.avanzar(3)
        d.latido("b")
        self.assertEqual((d.vivos(), d.sospechosos()), (["a", "b"], []))
        r.avanzar(2)                                          # a: 5 s sin latido; b: 2 s
        self.assertEqual((d.vivos(), d.sospechosos()), (["b"], ["a"]))

    def test_resurreccion_y_olvido(self):
        r = Reloj()
        d = DetectorFallos(5, r)
        d.latido("a")
        r.avanzar(10)
        self.assertEqual(d.sospechosos(), ["a"])
        d.latido("a")
        self.assertEqual(d.vivos(), ["a"])
        d.olvidar("a")
        d.olvidar("a")
        self.assertEqual((d.vivos(), d.sospechosos()), ([], []))

    def test_nunca_visto_no_aparece(self):
        d = DetectorFallos(5, Reloj())
        self.assertEqual((d.vivos(), d.sospechosos()), ([], []))


class TestAIMD(unittest.TestCase):
    def test_crece_y_se_acota(self):
        a = AIMD(inicial=1, minimo=1, maximo=5)
        previo = a.limite
        for _ in range(500):
            a.exito()
            self.assertGreaterEqual(a.limite, previo)
            previo = a.limite
        self.assertEqual(a.limite, 5)

    def test_crecimiento_aproximadamente_lineal_por_ventana(self):
        a = AIMD(inicial=10, maximo=100)
        for _ in range(10):                                   # una ventana completa de exitos
            a.exito()
        self.assertEqual(a.limite, 10)                         # +~1 por ventana: 10 -> ~10.95 (aun int 10)
        for _ in range(11):
            a.exito()
        self.assertEqual(a.limite, 11)

    def test_decrece_multiplicativamente_con_piso(self):
        a = AIMD(inicial=64, minimo=2, maximo=100)
        a.fallo()
        self.assertEqual(a.limite, 32)
        for _ in range(20):
            a.fallo()
        self.assertEqual(a.limite, 2)

    def test_converge_alrededor_de_la_capacidad(self):
        a = AIMD(inicial=1, maximo=1000)
        capacidad = 40
        historia = []
        for _ in range(4000):
            if a.limite > capacidad:
                a.fallo()
            else:
                a.exito()
            historia.append(a.limite)
        cola = historia[2000:]
        media = sum(cola) / len(cola)
        self.assertTrue(25 < media < 41, media)
        self.assertLessEqual(max(cola), capacidad + 1)

    def test_validacion(self):
        for kw in ({"inicial": 0}, {"inicial": 5, "minimo": 6}, {"decremento": 1.0}, {"inicial": 200, "maximo": 100}):
            with self.assertRaises(ValueError):
                AIMD(**kw)


if __name__ == "__main__":
    unittest.main()
