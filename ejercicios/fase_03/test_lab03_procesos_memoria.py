import random
import time
import unittest

from lab03_procesos_memoria import (
    Asignador, FalloDePagina, MMU, MiniFS, fallos_fifo, fallos_lru,
    fallos_optimo, fcfs, metricas, promedios, round_robin, sjf, srtf,
    traducir_dos_niveles,
)


def procs_aleatorios(rnd, n=None):
    n = n or rnd.randint(1, 8)
    return [(f"P{i}", rnd.randint(0, 12), rnd.randint(1, 7)) for i in range(n)]


def validar_gantt(test, procs, gantt, apropiativo):
    """Invariantes que TODO planificador correcto debe cumplir."""
    llegada = {n: ll for n, ll, _ in procs}
    dur = {n: d for n, _, d in procs}
    usado = {n: 0 for n in dur}
    previo_fin = 0
    for k, (n, ini, fin) in enumerate(gantt):
        test.assertLess(ini, fin, "segmento vacío")
        test.assertGreaterEqual(ini, previo_fin, "segmentos solapados o desordenados")
        test.assertGreaterEqual(ini, llegada[n], f"{n} corre antes de llegar")
        if k and gantt[k - 1][0] == n:
            test.assertNotEqual(gantt[k - 1][2], ini, "segmentos contiguos sin fusionar")
        usado[n] += fin - ini
        previo_fin = fin
    test.assertEqual(usado, dur, "cada proceso debe recibir exactamente su duración")
    if not apropiativo:
        test.assertEqual(len(gantt), len(procs), "no apropiativo = un segmento por proceso")
    # conservador de trabajo: no hay CPU ociosa si hay trabajo listo
    terminado = {}
    for n, ini, fin in gantt:
        terminado[n] = fin
    for (n1, i1, f1), (n2, i2, f2) in zip(gantt, gantt[1:]):
        if f1 < i2:
            for n, ll, _ in procs:
                if ll <= f1:
                    test.assertLessEqual(terminado[n], f1, "CPU ociosa con procesos listos")


class TestPlanificadores(unittest.TestCase):
    def test_fcfs_clasico(self):
        p = [("P1", 0, 24), ("P2", 0, 3), ("P3", 0, 3)]
        self.assertEqual(fcfs(p), [("P1", 0, 24), ("P2", 24, 27), ("P3", 27, 30)])
        m = metricas(p, fcfs(p))
        self.assertEqual([m[n]["espera"] for n in ("P1", "P2", "P3")], [0, 24, 27])
        self.assertAlmostEqual(promedios(m)["espera"], 17)

    def test_fcfs_ocioso_y_orden_de_llegada(self):
        self.assertEqual(fcfs([("B", 10, 2), ("A", 0, 2)]), [("A", 0, 2), ("B", 10, 12)])

    def test_fcfs_empate_respeta_orden_de_lista(self):
        self.assertEqual([s[0] for s in fcfs([("X", 1, 1), ("Y", 1, 1), ("Z", 1, 1)])], ["X", "Y", "Z"])

    def test_sjf_clasico(self):
        p = [("P1", 0, 7), ("P2", 2, 4), ("P3", 4, 1), ("P4", 5, 4)]
        self.assertEqual(sjf(p), [("P1", 0, 7), ("P3", 7, 8), ("P2", 8, 12), ("P4", 12, 16)])

    def test_sjf_salta_huecos(self):
        self.assertEqual(sjf([("A", 5, 2), ("B", 0, 1)]), [("B", 0, 1), ("A", 5, 7)])

    def test_srtf_clasico(self):
        p = [("P1", 0, 7), ("P2", 2, 4), ("P3", 4, 1), ("P4", 5, 4)]
        self.assertEqual(srtf(p), [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 5),
                                   ("P2", 5, 7), ("P4", 7, 11), ("P1", 11, 16)])

    def test_srtf_no_expulsa_en_empate(self):
        # A (rest. 2 en t=1) vs B recién llegado con 2: A sigue
        self.assertEqual(srtf([("A", 0, 3), ("B", 1, 2)]), [("A", 0, 3), ("B", 3, 5)])

    def test_round_robin_clasico(self):
        p = [("P1", 0, 24), ("P2", 0, 3), ("P3", 0, 3)]
        self.assertEqual(round_robin(p, 4), [("P1", 0, 4), ("P2", 4, 7), ("P3", 7, 10), ("P1", 10, 30)])
        m = metricas(p, round_robin(p, 4))
        self.assertEqual([m[n]["espera"] for n in ("P1", "P2", "P3")], [6, 4, 7])
        self.assertAlmostEqual(promedios(m)["espera"], 17 / 3)

    def test_round_robin_llegada_antes_que_expulsado(self):
        p = [("P1", 0, 5), ("P2", 1, 3), ("P3", 2, 1)]
        self.assertEqual(round_robin(p, 2), [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 5),
                                             ("P1", 5, 7), ("P2", 7, 8), ("P1", 8, 9)])

    def test_round_robin_cpu_ociosa(self):
        self.assertEqual(round_robin([("A", 0, 1), ("B", 5, 1)], 3), [("A", 0, 1), ("B", 5, 6)])

    def test_round_robin_quantum_invalido(self):
        for q in (0, -1):
            with self.assertRaises(ValueError):
                round_robin([("A", 0, 1)], q)

    def test_round_robin_quantum_enorme_equivale_a_fcfs(self):
        p = [("A", 0, 5), ("B", 1, 3), ("C", 2, 4)]
        self.assertEqual(round_robin(p, 10 ** 6), fcfs(p))

    def test_metricas_con_respuesta(self):
        p = [("A", 0, 4), ("B", 1, 2)]
        m = metricas(p, fcfs(p))
        self.assertEqual(m["A"], {"retorno": 4, "espera": 0, "respuesta": 0})
        self.assertEqual(m["B"], {"retorno": 5, "espera": 3, "respuesta": 3})
        self.assertEqual(promedios(m), {"retorno": 4.5, "espera": 1.5, "respuesta": 1.5})

    def test_invariantes_aleatorios(self):
        rnd = random.Random(2024)
        for _ in range(150):
            p = procs_aleatorios(rnd)
            validar_gantt(self, p, fcfs(p), False)
            validar_gantt(self, p, sjf(p), False)
            validar_gantt(self, p, srtf(p), True)
            validar_gantt(self, p, round_robin(p, rnd.randint(1, 4)), True)

    def test_srtf_es_optimo_en_retorno_promedio(self):
        rnd = random.Random(99)
        for _ in range(100):
            p = procs_aleatorios(rnd)
            mejor = promedios(metricas(p, srtf(p)))["retorno"]
            for otro in (fcfs(p), sjf(p), round_robin(p, 2), round_robin(p, 3)):
                self.assertLessEqual(mejor, promedios(metricas(p, otro))["retorno"] + 1e-9)


class TestReemplazoPaginas(unittest.TestCase):
    REFS = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]

    def test_valores_clasicos(self):
        self.assertEqual(fallos_fifo(self.REFS, 3), 9)
        self.assertEqual(fallos_fifo(self.REFS, 4), 10)    # ¡anomalía de Belady!
        self.assertEqual(fallos_lru(self.REFS, 3), 10)
        self.assertEqual(fallos_lru(self.REFS, 4), 8)
        self.assertEqual(fallos_optimo(self.REFS, 3), 7)
        self.assertEqual(fallos_optimo(self.REFS, 4), 6)

    def test_casos_borde(self):
        for f in (fallos_fifo, fallos_lru, fallos_optimo):
            self.assertEqual(f([], 3), 0)
            self.assertEqual(f([7, 7, 7], 1), 1)
            self.assertEqual(f([1, 2, 1, 2], 2), 2)
            self.assertEqual(f([1, 2, 3, 1], 1), 4)
            with self.assertRaises(ValueError):
                f([1], 0)

    def test_no_modifica_la_entrada(self):
        refs = list(self.REFS)
        for f in (fallos_fifo, fallos_lru, fallos_optimo):
            f(refs, 3)
        self.assertEqual(refs, self.REFS)

    def test_propiedades_aleatorias(self):
        rnd = random.Random(11)
        for _ in range(60):
            refs = [rnd.randint(0, 9) for _ in range(rnd.randint(1, 60))]
            distintas = len(set(refs))
            lru_prev = None
            for m in range(1, 11):
                o, l, f = fallos_optimo(refs, m), fallos_lru(refs, m), fallos_fifo(refs, m)
                self.assertLessEqual(o, l)
                self.assertLessEqual(o, f)
                self.assertGreaterEqual(o, distintas if m >= distintas else 0)
                if lru_prev is not None:
                    self.assertLessEqual(l, lru_prev, "LRU es un algoritmo de pila: más marcos nunca empeora")
                lru_prev = l
            self.assertEqual(fallos_fifo(refs, 10), distintas)
            self.assertEqual(fallos_lru(refs, 10), distintas)

    def test_rendimiento(self):
        rnd = random.Random(1)
        refs = [rnd.randint(0, 99) for _ in range(60000)]
        t = time.perf_counter()
        fallos_lru(refs, 50)
        fallos_fifo(refs, 50)
        self.assertLess(time.perf_counter() - t, 2.0)


class TestMMU(unittest.TestCase):
    def setUp(self):
        self.mmu = MMU(4096, {0: 5, 1: 9, 2: 3, 3: 7, 4: 1}, tlb_capacidad=2)

    def test_traduccion(self):
        self.assertEqual(self.mmu.traducir(0), 5 * 4096)
        self.assertEqual(self.mmu.traducir(4096 + 100), 9 * 4096 + 100)
        self.assertEqual(self.mmu.traducir(2 * 4096 + 4095), 3 * 4096 + 4095)

    def test_tlb_aciertos_y_fallos(self):
        self.mmu.traducir(10)       # miss
        self.mmu.traducir(20)       # hit (misma página)
        self.mmu.traducir(4096)     # miss
        self.mmu.traducir(30)       # hit
        self.assertEqual((self.mmu.tlb_hits, self.mmu.tlb_misses), (2, 2))

    def test_tlb_lru(self):
        m = self.mmu
        for pag in (0, 1, 0, 2):      # capacidad 2: al entrar la 2 sale la 1 (LRU)
            m.traducir(pag * 4096)
        h, ms = m.tlb_hits, m.tlb_misses
        m.traducir(0)                 # sigue en TLB
        self.assertEqual((m.tlb_hits, m.tlb_misses), (h + 1, ms))
        m.traducir(4096)              # fue expulsada
        self.assertEqual((m.tlb_hits, m.tlb_misses), (h + 1, ms + 1))

    def test_fallo_de_pagina(self):
        with self.assertRaises(FalloDePagina) as cm:
            self.mmu.traducir(50 * 4096)
        self.assertEqual(cm.exception.args[0], 50)
        self.assertEqual(self.mmu.page_faults, 1)
        self.assertEqual(self.mmu.tlb_misses, 1)

    def test_direccion_negativa(self):
        with self.assertRaises(ValueError):
            self.mmu.traducir(-1)

    def test_mapear_invalida_tlb(self):
        self.mmu.traducir(0)
        self.mmu.mapear(0, 42)
        self.assertEqual(self.mmu.traducir(8), 42 * 4096 + 8)   # no usa la traducción vieja

    def test_desmapear_causa_fallo_aunque_estuviera_en_tlb(self):
        self.mmu.traducir(0)
        self.mmu.desmapear(0)
        with self.assertRaises(FalloDePagina):
            self.mmu.traducir(0)
        with self.assertRaises(KeyError):
            self.mmu.desmapear(99)

    def test_vaciar_tlb(self):
        self.mmu.traducir(0)
        self.mmu.vaciar_tlb()
        h = self.mmu.tlb_hits
        self.mmu.traducir(0)
        self.assertEqual(self.mmu.tlb_hits, h)

    def test_tabla_se_copia(self):
        t = {0: 1}
        mmu = MMU(16, t)
        t[0] = 99
        self.assertEqual(mmu.traducir(3), 16 + 3)

    def test_tamano_no_potencia_de_dos(self):
        mmu = MMU(100, {2: 7})
        self.assertEqual(mmu.traducir(250), 7 * 100 + 50)

    def test_efecto_de_la_tlb_en_bucle(self):
        mmu = MMU(4096, {i: i + 10 for i in range(8)}, tlb_capacidad=4)
        for _ in range(100):
            for pag in range(4):
                mmu.traducir(pag * 4096)
        self.assertEqual(mmu.tlb_misses, 4)
        self.assertEqual(mmu.tlb_hits, 396)


class TestDosNiveles(unittest.TestCase):
    def test_traduccion_32_bits(self):
        directorio = {1: {2: 0x55}, 0: {0: 0x10}}
        dv = (1 << 22) | (2 << 12) | 0xABC
        self.assertEqual(traducir_dos_niveles(dv, directorio, 10, 10, 12), (0x55 << 12) | 0xABC)
        self.assertEqual(traducir_dos_niveles(7, directorio, 10, 10, 12), (0x10 << 12) | 7)

    def test_fallos(self):
        directorio = {1: {2: 0x55}}
        with self.assertRaises(FalloDePagina) as cm:
            traducir_dos_niveles((3 << 22), directorio, 10, 10, 12)
        self.assertEqual(cm.exception.args[0], (3, 0))
        with self.assertRaises(FalloDePagina) as cm:
            traducir_dos_niveles((1 << 22) | (5 << 12), directorio, 10, 10, 12)
        self.assertEqual(cm.exception.args[0], (1, 5))

    def test_fuera_de_rango(self):
        for dv in (-1, 1 << 32):
            with self.assertRaises(ValueError):
                traducir_dos_niveles(dv, {}, 10, 10, 12)

    def test_bits_pequenos(self):
        # 2+2+3 = 7 bits; dv = 0b10_01_101
        d = {2: {1: 6}}
        self.assertEqual(traducir_dos_niveles(0b1001101, d, 2, 2, 3), (6 << 3) | 0b101)


class TestAsignador(unittest.TestCase):
    def preparar(self):
        a = Asignador(100)
        bloques = [a.malloc(n) for n in (10, 30, 10, 20, 10)]
        self.assertEqual(bloques, [0, 10, 40, 50, 70])
        a.free(10)
        a.free(50)
        return a

    def test_estado_inicial_y_basico(self):
        a = Asignador(50)
        self.assertEqual(a.libres(), [(0, 50)])
        self.assertEqual(a.malloc(20), 0)
        self.assertEqual(a.malloc(30), 20)
        self.assertIsNone(a.malloc(1))
        self.assertEqual(a.usados(), {0: 20, 20: 30})
        self.assertEqual(a.libres(), [])
        self.assertEqual(a.fragmentacion_externa(), 0.0)

    def test_estrategias(self):
        self.assertEqual(self.preparar().libres(), [(10, 30), (50, 20), (80, 20)])
        for estrategia, n, esperado in (("first", 15, 10), ("best", 15, 50), ("worst", 15, 10),
                                        ("first", 20, 10), ("best", 20, 50), ("worst", 20, 10),
                                        ("best", 25, 10), ("worst", 31, None)):
            a = self.preparar()
            self.assertEqual(a.malloc(n, estrategia), esperado, (estrategia, n))

    def test_worst_fit_empate_menor_direccion(self):
        a = Asignador(40)
        x, y, z = a.malloc(10), a.malloc(10), a.malloc(10)
        a.free(x)
        a.free(z)           # huecos (0,10) y (20,20): el mayor es el segundo
        self.assertEqual(a.malloc(5, "worst"), 20)

    def test_coalescing(self):
        a = self.preparar()
        a.free(0)                      # se une con (10,30)
        self.assertEqual(a.libres(), [(0, 40), (50, 20), (80, 20)])
        a.free(40)                     # une (0,40) + bloque 40..50 + (50,20)
        self.assertEqual(a.libres(), [(0, 70), (80, 20)])
        a.free(70)
        self.assertEqual(a.libres(), [(0, 100)])

    def test_fragmentacion(self):
        a = self.preparar()
        self.assertAlmostEqual(a.fragmentacion_externa(), 1 - 30 / 70)

    def test_errores(self):
        a = Asignador(10)
        p = a.malloc(4)
        with self.assertRaises(ValueError):
            a.free(1)            # no es inicio de bloque
        a.free(p)
        with self.assertRaises(ValueError):
            a.free(p)            # doble free
        for n in (0, -3):
            with self.assertRaises(ValueError):
                a.malloc(n)
        with self.assertRaises(ValueError):
            a.malloc(2, "random")

    def test_reutilizacion_exacta(self):
        a = Asignador(30)
        x = a.malloc(10)
        a.malloc(10)
        a.free(x)
        self.assertEqual(a.malloc(10, "best"), x)

    def test_fuzz_invariantes(self):
        rnd = random.Random(8)
        a = Asignador(500)
        vivos = []
        for _ in range(2000):
            if vivos and rnd.random() < 0.45:
                a.free(vivos.pop(rnd.randrange(len(vivos))))
            else:
                p = a.malloc(rnd.randint(1, 40), rnd.choice(["first", "best", "worst"]))
                if p is not None:
                    vivos.append(p)
            usados, libres = a.usados(), a.libres()
            self.assertEqual(sum(usados.values()) + sum(t for _, t in libres), 500)
            segmentos = sorted([(d, t) for d, t in usados.items()] + libres)
            fin = 0
            for ini, t in segmentos:
                self.assertEqual(ini, fin, "huecos o solapamientos en el heap")
                fin = ini + t
            self.assertEqual(fin, 500)
            for (i1, t1), (i2, _) in zip(libres, libres[1:]):
                self.assertLess(i1 + t1, i2, "dos huecos libres adyacentes sin fusionar")


class TestMiniFS(unittest.TestCase):
    def test_escribir_leer_y_bloques(self):
        fs = MiniFS(8, 4)
        fs.escribir("/a.txt", b"hola mundo!")     # 11 B -> 3 bloques
        self.assertEqual(fs.leer("/a.txt"), b"hola mundo!")
        self.assertEqual(fs.stat("/a.txt"), {"tipo": "archivo", "tam": 11, "bloques": [0, 1, 2]})
        self.assertEqual(fs.bloques_libres(), 5)

    def test_directorios(self):
        fs = MiniFS()
        fs.mkdir("/docs")
        fs.mkdir("/docs/sub")
        fs.escribir("/docs/x.txt", b"x")
        self.assertEqual(fs.listar("/"), ["docs"])
        self.assertEqual(fs.listar("/docs"), ["sub", "x.txt"])
        self.assertEqual(fs.stat("/docs")["tipo"], "dir")
        self.assertEqual(fs.leer("/docs/x.txt"), b"x")

    def test_sobrescribir_reutiliza_bloques(self):
        fs = MiniFS(4, 4)
        fs.escribir("/f", b"a" * 16)             # usa los 4 bloques
        fs.escribir("/f", b"b" * 8)              # debe poder: libera antes de asignar
        self.assertEqual(fs.leer("/f"), b"b" * 8)
        self.assertEqual(fs.bloques_libres(), 2)

    def test_sin_espacio_deja_intacto(self):
        fs = MiniFS(3, 4)
        fs.escribir("/f", b"1234")
        with self.assertRaises(OSError):
            fs.escribir("/g", b"x" * 20)
        with self.assertRaises(OSError):
            fs.escribir("/f", b"y" * 20)
        self.assertEqual(fs.leer("/f"), b"1234")
        self.assertEqual(fs.bloques_libres(), 2)
        with self.assertRaises(FileNotFoundError):
            fs.leer("/g")

    def test_borrar_libera(self):
        fs = MiniFS(4, 4)
        fs.escribir("/a", b"x" * 8)
        fs.escribir("/b", b"y" * 8)
        fs.borrar("/a")
        self.assertEqual(fs.bloques_libres(), 2)
        fs.escribir("/c", b"z" * 4)
        self.assertEqual(fs.stat("/c")["bloques"], [0])     # menor bloque libre
        self.assertEqual(fs.listar("/"), ["b", "c"])

    def test_borrar_directorios(self):
        fs = MiniFS()
        fs.mkdir("/d")
        fs.escribir("/d/f", b"1")
        with self.assertRaises(OSError):
            fs.borrar("/d")
        fs.borrar("/d/f")
        fs.borrar("/d")
        self.assertEqual(fs.listar("/"), [])
        with self.assertRaises(OSError):
            fs.borrar("/")

    def test_archivo_vacio(self):
        fs = MiniFS(4, 4)
        fs.escribir("/vacio", b"")
        self.assertEqual(fs.leer("/vacio"), b"")
        self.assertEqual(fs.stat("/vacio")["bloques"], [])
        self.assertEqual(fs.bloques_libres(), 4)

    def test_errores_de_ruta(self):
        fs = MiniFS()
        fs.mkdir("/d")
        fs.escribir("/f", b"1")
        casos = [
            (FileNotFoundError, lambda: fs.leer("/nada")),
            (FileNotFoundError, lambda: fs.escribir("/no/existe/f", b"")),
            (FileNotFoundError, lambda: fs.mkdir("/x/y")),
            (FileExistsError, lambda: fs.mkdir("/d")),
            (FileExistsError, lambda: fs.mkdir("/f")),
            (NotADirectoryError, lambda: fs.listar("/f")),
            (NotADirectoryError, lambda: fs.escribir("/f/g", b"")),
            (IsADirectoryError, lambda: fs.leer("/d")),
            (IsADirectoryError, lambda: fs.escribir("/d", b"x")),
            (FileNotFoundError, lambda: fs.borrar("/nada")),
        ]
        for exc, accion in casos:
            with self.assertRaises(exc):
                accion()

    def test_normaliza_barras(self):
        fs = MiniFS()
        fs.mkdir("/a")
        fs.escribir("/a//f", b"1")
        self.assertEqual(fs.leer("/a/f/"), b"1")


if __name__ == "__main__":
    unittest.main()
