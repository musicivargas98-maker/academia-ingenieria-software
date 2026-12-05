import sys
import threading
import time
import unittest

from lab04_concurrencia import (
    BufferAcotado, BufferCerrado, ContadorSeguro, Futuro, LectoresEscritores,
    PoolHilos, Semaforo, detectar_deadlock, filosofos, secuencia_segura,
)


def en_hilos(n, fn, *args):
    """Lanza n hilos que ejecutan fn(i, *args) y espera (con tope de seguridad)."""
    errores = []

    def corre(i):
        try:
            fn(i, *args)
        except BaseException as e:  # noqa: BLE001
            errores.append(e)

    hilos = [threading.Thread(target=corre, args=(i,), daemon=True) for i in range(n)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(30)
        if h.is_alive():
            raise AssertionError("un hilo no terminó: ¿deadlock?")
    if errores:
        raise errores[0]


class AgresivoConCambioDeHilo(unittest.TestCase):
    """Fuerza cambios de hilo muy frecuentes para exponer carreras."""

    def setUp(self):
        self._intervalo = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)

    def tearDown(self):
        sys.setswitchinterval(self._intervalo)


class TestContador(AgresivoConCambioDeHilo):
    def test_incrementar_concurrente(self):
        c = ContadorSeguro()
        en_hilos(8, lambda i: [c.incrementar() for _ in range(5000)])
        self.assertEqual(c.valor(), 40000)

    def test_incrementar_devuelve_valor_nuevo(self):
        c = ContadorSeguro(10)
        self.assertEqual(c.incrementar(), 11)
        self.assertEqual(c.incrementar(5), 16)

    def test_actualizar_es_atomico_aunque_fn_ceda_la_cpu(self):
        c = ContadorSeguro()

        def lento(v):
            time.sleep(0)       # cede el hilo en mitad de la lectura-modificación-escritura
            return v + 1

        en_hilos(8, lambda i: [c.actualizar(lento) for _ in range(300)])
        self.assertEqual(c.valor(), 2400)

    def test_inicial(self):
        self.assertEqual(ContadorSeguro(7).valor(), 7)


class TestBuffer(AgresivoConCambioDeHilo):
    def test_fifo_simple_y_len(self):
        b = BufferAcotado(3)
        for x in "abc":
            b.poner(x)
        self.assertEqual(len(b), 3)
        self.assertEqual([b.sacar() for _ in range(3)], ["a", "b", "c"])
        self.assertEqual(len(b), 0)

    def test_capacidad_invalida(self):
        for c in (0, -2):
            with self.assertRaises(ValueError):
                BufferAcotado(c)

    def test_timeouts(self):
        b = BufferAcotado(1)
        t = time.perf_counter()
        with self.assertRaises(TimeoutError):
            b.sacar(timeout=0.1)
        self.assertGreaterEqual(time.perf_counter() - t, 0.08)
        b.poner(1)
        with self.assertRaises(TimeoutError):
            b.poner(2, timeout=0.1)
        self.assertEqual(len(b), 1)

    def test_poner_bloquea_hasta_que_haya_lugar(self):
        b = BufferAcotado(1)
        b.poner("x")
        hecho = []
        h = threading.Thread(target=lambda: (b.poner("y"), hecho.append(1)), daemon=True)
        h.start()
        time.sleep(0.15)
        self.assertEqual(hecho, [], "poner debía quedar bloqueado")
        self.assertEqual(b.sacar(), "x")
        h.join(5)
        self.assertEqual(hecho, [1])
        self.assertEqual(b.sacar(), "y")

    def test_multiples_productores_consumidores_sin_perdidas(self):
        b = BufferAcotado(4)
        productores, consumidores, por_prod = 4, 3, 500
        recibidos, lock = [], threading.Lock()
        maximo = [0]

        def prod(i):
            for k in range(por_prod):
                b.poner((i, k))
                maximo[0] = max(maximo[0], len(b))

        def cons(i):
            while True:
                try:
                    x = b.sacar()
                except BufferCerrado:
                    return
                with lock:
                    recibidos.append(x)

        cs = [threading.Thread(target=cons, args=(i,), daemon=True) for i in range(consumidores)]
        for c in cs:
            c.start()
        en_hilos(productores, prod)
        b.cerrar()
        for c in cs:
            c.join(10)
            self.assertFalse(c.is_alive())
        self.assertEqual(len(recibidos), productores * por_prod)
        self.assertEqual(len(set(recibidos)), productores * por_prod)
        self.assertLessEqual(maximo[0], 4)

    def test_cerrar_entrega_pendientes_y_despierta(self):
        b = BufferAcotado(5)
        b.poner(1)
        b.poner(2)
        b.cerrar()
        self.assertEqual(b.sacar(), 1)
        self.assertEqual(b.sacar(), 2)
        with self.assertRaises(BufferCerrado):
            b.sacar()
        with self.assertRaises(RuntimeError):
            b.poner(3)

    def test_cerrar_despierta_consumidor_bloqueado(self):
        b = BufferAcotado(1)
        resultado = []

        def espera():
            try:
                b.sacar()
            except BufferCerrado:
                resultado.append("cerrado")

        h = threading.Thread(target=espera, daemon=True)
        h.start()
        time.sleep(0.1)
        b.cerrar()
        h.join(5)
        self.assertEqual(resultado, ["cerrado"])


class TestSemaforo(AgresivoConCambioDeHilo):
    def test_limita_concurrencia(self):
        sem = Semaforo(3)
        dentro, maximo, lock = [0], [0], threading.Lock()

        def tarea(i):
            for _ in range(20):
                with sem:
                    with lock:
                        dentro[0] += 1
                        maximo[0] = max(maximo[0], dentro[0])
                    time.sleep(0.001)
                    with lock:
                        dentro[0] -= 1

        en_hilos(10, tarea)
        self.assertEqual(maximo[0], 3)
        self.assertEqual(dentro[0], 0)

    def test_valor_inicial_y_timeout(self):
        sem = Semaforo(1)
        self.assertTrue(sem.adquirir())
        t = time.perf_counter()
        self.assertFalse(sem.adquirir(timeout=0.1))
        self.assertGreaterEqual(time.perf_counter() - t, 0.08)
        sem.liberar()
        self.assertTrue(sem.adquirir(timeout=0.1))

    def test_timeout_no_consume_permiso(self):
        sem = Semaforo(0)
        self.assertFalse(sem.adquirir(timeout=0.05))
        sem.liberar()
        self.assertTrue(sem.adquirir(timeout=0.5))
        self.assertFalse(sem.adquirir(timeout=0.05))

    def test_cero_inicial_bloquea_hasta_liberar(self):
        sem = Semaforo(0)
        pasado = []
        h = threading.Thread(target=lambda: (sem.adquirir(), pasado.append(1)), daemon=True)
        h.start()
        time.sleep(0.1)
        self.assertEqual(pasado, [])
        sem.liberar()
        h.join(5)
        self.assertEqual(pasado, [1])

    def test_valor_negativo(self):
        with self.assertRaises(ValueError):
            Semaforo(-1)

    def test_exclusion_mutua_con_semaforo_binario(self):
        sem, contador = Semaforo(1), [0]

        def tarea(i):
            for _ in range(2000):
                with sem:
                    v = contador[0]
                    contador[0] = v + 1

        en_hilos(6, tarea)
        self.assertEqual(contador[0], 12000)

    def test_libera_aunque_el_cuerpo_falle(self):
        sem = Semaforo(1)
        with self.assertRaises(ZeroDivisionError):
            with sem:
                1 / 0
        self.assertTrue(sem.adquirir(timeout=0.2))


class TestLectoresEscritores(AgresivoConCambioDeHilo):
    def test_lectores_simultaneos(self):
        rw = LectoresEscritores()
        dentro, maximo, lock = [0], [0], threading.Lock()
        barrera = threading.Barrier(3, timeout=5)    # solo pasa si 3 lectores coinciden

        def lector(i):
            with rw.lectura():
                barrera.wait()
                with lock:
                    dentro[0] += 1
                    maximo[0] = max(maximo[0], dentro[0])
                time.sleep(0.02)
                with lock:
                    dentro[0] -= 1

        en_hilos(3, lector)
        self.assertEqual(maximo[0], 3)

    def test_exclusion_de_escritores_y_consistencia(self):
        rw = LectoresEscritores()
        estado = {"a": 0, "b": 0}
        violaciones = []

        def escritor(i):
            for _ in range(200):
                with rw.escritura():
                    estado["a"] += 1
                    time.sleep(0)
                    estado["b"] += 1

        def lector(i):
            for _ in range(400):
                with rw.lectura():
                    if estado["a"] != estado["b"]:
                        violaciones.append((estado["a"], estado["b"]))

        hilos = [threading.Thread(target=escritor, args=(i,), daemon=True) for i in range(3)]
        hilos += [threading.Thread(target=lector, args=(i,), daemon=True) for i in range(5)]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join(30)
            self.assertFalse(h.is_alive(), "posible deadlock")
        self.assertEqual(violaciones, [])
        self.assertEqual(estado, {"a": 600, "b": 600})

    def test_escritor_espera_a_lector(self):
        rw = LectoresEscritores()
        entro = []
        rw.adquirir_lectura()
        h = threading.Thread(target=lambda: (rw.adquirir_escritura(), entro.append("w"),
                                             rw.liberar_escritura()), daemon=True)
        h.start()
        time.sleep(0.15)
        self.assertEqual(entro, [], "el escritor no debe entrar con un lector dentro")
        rw.liberar_lectura()
        h.join(5)
        self.assertEqual(entro, ["w"])

    def test_preferencia_de_escritores(self):
        rw = LectoresEscritores()
        orden = []
        rw.adquirir_lectura()                    # R1 dentro

        def escritor():
            with rw.escritura():
                orden.append("W")

        def lector2():
            with rw.lectura():
                orden.append("R2")

        w = threading.Thread(target=escritor, daemon=True)
        w.start()
        time.sleep(0.2)                          # W ya está esperando
        r2 = threading.Thread(target=lector2, daemon=True)
        r2.start()
        time.sleep(0.2)
        self.assertEqual(orden, [], "R2 debe esperar detrás del escritor que espera")
        rw.liberar_lectura()
        w.join(5)
        r2.join(5)
        self.assertEqual(orden, ["W", "R2"])

    def test_context_manager_libera_en_excepcion(self):
        rw = LectoresEscritores()
        with self.assertRaises(KeyError):
            with rw.escritura():
                raise KeyError
        with rw.lectura():
            pass
        with rw.escritura():
            pass


class TestPool(unittest.TestCase):
    def test_resultados(self):
        with PoolHilos(3) as pool:
            futs = [pool.enviar(lambda x, y=0: x * x + y, i, y=1) for i in range(20)]
            self.assertEqual([f.resultado(5) for f in futs], [i * i + 1 for i in range(20)])

    def test_concurrencia_acotada_por_n(self):
        dentro, maximo, lock = [0], [0], threading.Lock()

        def tarea():
            with lock:
                dentro[0] += 1
                maximo[0] = max(maximo[0], dentro[0])
            time.sleep(0.05)
            with lock:
                dentro[0] -= 1

        with PoolHilos(4) as pool:
            futs = [pool.enviar(tarea) for _ in range(16)]
            for f in futs:
                f.resultado(10)
        self.assertGreaterEqual(maximo[0], 2)
        self.assertLessEqual(maximo[0], 4)

    def test_excepcion_llega_al_futuro_y_el_worker_sobrevive(self):
        with PoolHilos(1) as pool:
            malo = pool.enviar(lambda: 1 / 0)
            with self.assertRaises(ZeroDivisionError):
                malo.resultado(5)
            self.assertEqual(pool.enviar(lambda: "vivo").resultado(5), "vivo")

    def test_timeout_del_futuro(self):
        ev = threading.Event()
        with PoolHilos(1) as pool:
            f = pool.enviar(ev.wait)
            self.assertFalse(f.listo())
            with self.assertRaises(TimeoutError):
                f.resultado(timeout=0.1)
            ev.set()
            self.assertTrue(f.resultado(5))
            self.assertTrue(f.listo())

    def test_cerrar_ejecuta_pendientes_y_rechaza_nuevas(self):
        hechos, lock = [], threading.Lock()

        def tarea(i):
            time.sleep(0.01)
            with lock:
                hechos.append(i)

        pool = PoolHilos(2)
        for i in range(10):
            pool.enviar(tarea, i)
        pool.cerrar()
        self.assertEqual(sorted(hechos), list(range(10)))
        with self.assertRaises(RuntimeError):
            pool.enviar(tarea, 99)
        pool.cerrar()    # idempotente

    def test_n_invalido(self):
        with self.assertRaises(ValueError):
            PoolHilos(0)

    def test_futuro_aislado(self):
        f = Futuro()
        self.assertFalse(f.listo())
        f._fijar(valor=5)
        self.assertEqual(f.resultado(0.1), 5)
        g = Futuro()
        g._fijar(error=ValueError("x"))
        with self.assertRaises(ValueError):
            g.resultado(0.1)


class TestDeadlock(unittest.TestCase):
    def test_ciclo_simple(self):
        posee = {"R1": "A", "R2": "B"}
        espera = {"A": "R2", "B": "R1"}
        self.assertEqual(detectar_deadlock(posee, espera), ["A", "B"])

    def test_sin_ciclo(self):
        self.assertEqual(detectar_deadlock({"R1": "A"}, {"B": "R1"}), [])
        self.assertEqual(detectar_deadlock({}, {}), [])
        self.assertEqual(detectar_deadlock({"R1": "A"}, {"A": "R9"}), [])    # recurso libre

    def test_ciclo_con_victima_externa(self):
        posee = {"R1": "A", "R2": "B", "R3": "C", "R4": "D"}
        espera = {"A": "R2", "B": "R3", "C": "R1", "D": "R1"}    # D espera pero no está en el ciclo
        self.assertEqual(detectar_deadlock(posee, espera), ["A", "B", "C"])

    def test_autoespera(self):
        self.assertEqual(detectar_deadlock({"R": "P"}, {"P": "R"}), ["P"])

    def test_dos_ciclos_independientes(self):
        posee = {"a": "P1", "b": "P2", "c": "P3", "d": "P4"}
        espera = {"P1": "b", "P2": "a", "P3": "d", "P4": "c"}
        self.assertEqual(detectar_deadlock(posee, espera), ["P1", "P2", "P3", "P4"])

    def test_cadena_larga_sin_ciclo_es_rapida(self):
        n = 20000
        posee = {i: i for i in range(n)}
        espera = {i: i + 1 for i in range(n - 1)}
        t = time.perf_counter()
        self.assertEqual(detectar_deadlock(posee, espera), [])
        self.assertLess(time.perf_counter() - t, 2)

    def test_cola_que_desemboca_en_ciclo(self):
        # 0 -> 1 -> 2 -> 3 -> 1 : solo 1,2,3 están en el ciclo
        posee = {"r0": 0, "r1": 1, "r2": 2, "r3": 3}
        espera = {0: "r1", 1: "r2", 2: "r3", 3: "r1"}
        self.assertEqual(detectar_deadlock(posee, espera), [1, 2, 3])


class TestBanquero(unittest.TestCase):
    MAX = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]
    ASIG = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]

    def test_estado_seguro_clasico(self):
        self.assertEqual(secuencia_segura([3, 3, 2], self.MAX, self.ASIG), [1, 3, 0, 2, 4])

    def test_estado_inseguro(self):
        # P1 pide (1,0,2) y se le concede, luego P4 pide (3,3,0): estado inseguro
        asig = [list(f) for f in self.ASIG]
        asig[1] = [3, 0, 2]
        asig[4] = [3, 3, 2]
        self.assertIsNone(secuencia_segura([0, 0, 0], self.MAX, asig))

    def test_inseguro_simple(self):
        self.assertIsNone(secuencia_segura([0], [[2], [2]], [[1], [1]]))
        self.assertEqual(secuencia_segura([1], [[2], [2]], [[1], [1]]), [0, 1])

    def test_sin_procesos(self):
        self.assertEqual(secuencia_segura([1], [], []), [])

    def test_no_modifica_entradas(self):
        disp = [3, 3, 2]
        secuencia_segura(disp, self.MAX, self.ASIG)
        self.assertEqual(disp, [3, 3, 2])
        self.assertEqual(self.ASIG[0], [0, 1, 0])


class TestFilosofos(unittest.TestCase):
    def test_todos_comen_sin_deadlock(self):
        self.assertEqual(filosofos(5, 200), [200] * 5)

    def test_vecinos_nunca_comen_a_la_vez(self):
        n = 5
        comiendo, lock, violaciones = set(), threading.Lock(), []

        def al_comer(i):
            with lock:
                if (i - 1) % n in comiendo or (i + 1) % n in comiendo:
                    violaciones.append(i)
                comiendo.add(i)
            time.sleep(0.0005)
            with lock:
                comiendo.discard(i)

        self.assertEqual(filosofos(n, 30, al_comer), [30] * n)
        self.assertEqual(violaciones, [])

    def test_dos_filosofos_y_muchos(self):
        self.assertEqual(filosofos(2, 100), [100, 100])
        self.assertEqual(filosofos(12, 20), [20] * 12)

    def test_n_invalido(self):
        with self.assertRaises(ValueError):
            filosofos(1, 5)

    def test_yield_en_medio_no_causa_deadlock(self):
        self.assertEqual(filosofos(5, 50, lambda i: time.sleep(0)), [50] * 5)


if __name__ == "__main__":
    unittest.main()
