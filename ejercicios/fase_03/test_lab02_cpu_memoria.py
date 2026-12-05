import unittest

from lab02_cpu_memoria import (
    CPU, Cache, ErrorCPU, ErrorEnsamblador, descomponer_direccion,
    ensamblar, envolver16, fallos_recorrido_matriz,
)


def correr(texto, mem=None, **kw):
    cpu = CPU(**kw)
    cpu.cargar(texto)
    for i, v in (mem or {}).items():
        cpu.mem[i] = v
    cpu.ejecutar()
    return cpu


class TestEnvolver(unittest.TestCase):
    def test_valores(self):
        self.assertEqual(envolver16(0), 0)
        self.assertEqual(envolver16(32767), 32767)
        self.assertEqual(envolver16(32768), -32768)
        self.assertEqual(envolver16(-32769), 32767)
        self.assertEqual(envolver16(65536), 0)
        self.assertEqual(envolver16(-1), -1)
        self.assertEqual(envolver16(100000), -31072)


class TestEnsamblador(unittest.TestCase):
    def test_estructura(self):
        prog, etiq = ensamblar("""
            inicio:  MOV R0, 5   ; comentario
            bucle:
                     sub r0, 1
                     JNE bucle
                     HALT
        """)
        self.assertEqual([p[0] for p in prog], ["MOV", "SUB", "JNE", "HALT"])
        self.assertEqual(etiq, {"inicio": 0, "bucle": 1})

    def test_errores(self):
        casos = [
            "FOO R0, 1",             # instrucción desconocida
            "MOV R0",                # aridad
            "HALT R1",               # aridad
            "JMP nada",              # etiqueta no definida
            "a:\na:\nHALT",          # etiqueta repetida
            "MOV R9, 1",             # registro inválido
            "MOV R0, hola",          # operando inválido
        ]
        for texto in casos:
            with self.assertRaises(ErrorEnsamblador, msg=texto):
                ensamblar(texto)

    def test_programa_vacio_y_comentarios(self):
        prog, etiq = ensamblar("; nada\n\n   \n")
        self.assertEqual((prog, etiq), ([], {}))


class TestCPUBasica(unittest.TestCase):
    def test_estado_inicial(self):
        cpu = CPU(64)
        self.assertEqual(cpu.regs, [0] * 7 + [64])
        self.assertEqual(cpu.mem, [0] * 64)
        self.assertEqual((cpu.pc, cpu.pasos, cpu.salida), (0, 0, []))

    def test_mov_y_aritmetica(self):
        cpu = correr("""
            MOV R0, 7
            MOV R1, R0
            ADD R1, 3
            SUB R0, 2
            MUL R1, R0
            MOV R2, 0x10
            HALT
        """)
        self.assertEqual(cpu.regs[:3], [5, 50, 16])

    def test_overflow_envuelve(self):
        cpu = correr("MOV R0, 32767\nADD R0, 1\nMOV R1, -32768\nSUB R1, 1\nMOV R2, 300\nMUL R2, 300\nHALT")
        self.assertEqual(cpu.regs[:3], [-32768, 32767, envolver16(90000)])

    def test_print_y_halt_detiene(self):
        cpu = correr("PRINT 1\nHALT\nPRINT 2")
        self.assertEqual(cpu.salida, [1])
        self.assertEqual(cpu.pasos, 2)

    def test_terminar_sin_halt(self):
        cpu = correr("PRINT 9")
        self.assertEqual(cpu.salida, [9])

    def test_cmp_y_saltos(self):
        prog = """
            MOV R0, {a}
            CMP R0, {b}
            {salto} si
            PRINT 0
            HALT
        si: PRINT 1
            HALT
        """
        tabla = [
            ("JE", 3, 3, 1), ("JE", 3, 4, 0), ("JNE", 3, 4, 1), ("JNE", 3, 3, 0),
            ("JL", 2, 3, 1), ("JL", 3, 3, 0), ("JL", 4, 3, 0),
            ("JG", 4, 3, 1), ("JG", 3, 3, 0), ("JG", 2, 3, 0),
        ]
        for salto, a, b, esperado in tabla:
            cpu = correr(prog.format(a=a, b=b, salto=salto))
            self.assertEqual(cpu.salida, [esperado], (salto, a, b))

    def test_cmp_no_modifica_registros(self):
        cpu = correr("MOV R0, 4\nCMP R0, 9\nHALT")
        self.assertEqual(cpu.regs[0], 4)
        self.assertTrue(cpu.n)
        self.assertFalse(cpu.z)


class TestCPUMemoria(unittest.TestCase):
    def test_load_store_modos(self):
        cpu = correr("""
            MOV R1, 10
            STORE [10], 77
            LOAD R0, [10]
            LOAD R2, [R1]
            STORE [R1+1], R2
            LOAD R3, [R1+1]
            STORE [R1+2], -5
            HALT
        """)
        self.assertEqual(cpu.regs[:4], [77, 10, 77, 77])
        self.assertEqual(cpu.mem[10:13], [77, 77, -5])

    def test_direccion_fuera_de_rango(self):
        for prog in ("LOAD R0, [999]", "STORE [-1], 1", "MOV R1, 300\nLOAD R0, [R1]"):
            with self.assertRaises(ErrorCPU, msg=prog):
                correr(prog, tam_mem=256)

    def test_suma_de_arreglo_en_memoria(self):
        datos = {i: v for i, v in enumerate([4, 8, 15, 16, 23, 42])}
        cpu = correr("""
            MOV R0, 0        ; suma
            MOV R1, 0        ; i
        bucle:
            CMP R1, 6
            JE fin
            LOAD R2, [R1]
            ADD R0, R2
            ADD R1, 1
            JMP bucle
        fin: PRINT R0
            HALT
        """, mem=datos)
        self.assertEqual(cpu.salida, [108])

    def test_factorial_iterativo(self):
        cpu = correr("""
            MOV R0, 1
            MOV R1, 10
        l:  CMP R1, 1
            JE fin
            MUL R0, R1
            SUB R1, 1
            JMP l
        fin: PRINT R0
        """)
        self.assertEqual(cpu.salida, [envolver16(3628800)])

    def test_fibonacci(self):
        cpu = correr("""
            MOV R0, 0
            MOV R1, 1
            MOV R2, 10
        l:  PRINT R0
            MOV R3, R0
            ADD R3, R1
            MOV R0, R1
            MOV R1, R3
            SUB R2, 1
            CMP R2, 0
            JNE l
        """)
        self.assertEqual(cpu.salida, [0, 1, 1, 2, 3, 5, 8, 13, 21, 34])


class TestCPUPila(unittest.TestCase):
    def test_push_pop_lifo(self):
        cpu = correr("PUSH 1\nPUSH 2\nPUSH 3\nPOP R0\nPOP R1\nPOP R2\nHALT", tam_mem=32)
        self.assertEqual(cpu.regs[:3], [3, 2, 1])
        self.assertEqual(cpu.regs[7], 32)

    def test_pila_crece_hacia_abajo_en_memoria(self):
        cpu = correr("PUSH 11\nPUSH 22\nHALT", tam_mem=32)
        self.assertEqual(cpu.regs[7], 30)
        self.assertEqual(cpu.mem[30], 22)
        self.assertEqual(cpu.mem[31], 11)

    def test_pila_vacia_y_desbordada(self):
        with self.assertRaises(ErrorCPU):
            correr("POP R0")
        with self.assertRaises(ErrorCPU):
            correr("l: PUSH 1\nJMP l", tam_mem=16)

    def test_call_ret(self):
        cpu = correr("""
            MOV R0, 3
            CALL doble
            PRINT R0
            CALL doble
            PRINT R0
            HALT
        doble:
            ADD R0, R0
            RET
        """)
        self.assertEqual(cpu.salida, [6, 12])
        self.assertEqual(cpu.regs[7], 256)

    def test_recursion_factorial(self):
        cpu = correr("""
            MOV R0, 6
            CALL fact
            PRINT R0
            HALT
        fact:
            CMP R0, 1
            JG rec
            MOV R0, 1
            RET
        rec:
            PUSH R0
            SUB R0, 1
            CALL fact
            POP R1
            MUL R0, R1
            RET
        """)
        self.assertEqual(cpu.salida, [720])
        self.assertEqual(cpu.regs[7], 256)

    def test_ret_a_direccion_corrupta_termina_sin_cuelgue(self):
        cpu = correr("PUSH 999\nRET\nPRINT 1")
        self.assertEqual(cpu.salida, [])


class TestLimites(unittest.TestCase):
    def test_bucle_infinito_lanza_error(self):
        cpu = CPU()
        cpu.cargar("l: JMP l")
        with self.assertRaises(ErrorCPU):
            cpu.ejecutar(max_pasos=1000)

    def test_cargar_no_borra_memoria_y_reinicia_estado(self):
        cpu = CPU(16)
        cpu.mem[3] = 9
        cpu.cargar("MOV R0, 5\nPRINT R0\nHALT")
        cpu.ejecutar()
        self.assertEqual(cpu.mem[3], 9)
        cpu.cargar("PRINT 7")
        self.assertEqual((cpu.pc, cpu.pasos, cpu.salida, cpu.regs[0]), (0, 0, [], 0))
        cpu.ejecutar()
        self.assertEqual(cpu.salida, [7])

    def test_paso_a_paso(self):
        cpu = CPU()
        cpu.cargar("MOV R0, 1\nADD R0, 1\nHALT")
        self.assertTrue(cpu.paso())
        self.assertEqual(cpu.regs[0], 1)
        self.assertTrue(cpu.paso())
        self.assertEqual(cpu.regs[0], 2)
        cpu.paso()
        self.assertFalse(cpu.paso())


class TestDireccion(unittest.TestCase):
    def test_descomposicion(self):
        # líneas de 64 B, 8 conjuntos: offset 6 bits, índice 3 bits
        self.assertEqual(descomponer_direccion(0, 64, 8), (0, 0, 0))
        self.assertEqual(descomponer_direccion(63, 64, 8), (0, 0, 63))
        self.assertEqual(descomponer_direccion(64, 64, 8), (0, 1, 0))
        self.assertEqual(descomponer_direccion(64 * 8, 64, 8), (1, 0, 0))
        self.assertEqual(descomponer_direccion(0b101_011_000101, 64, 8), (0b101, 0b011, 0b000101))
        d = 0xABCD
        e, i, o = descomponer_direccion(d, 16, 4)
        self.assertEqual(((e * 4 + i) * 16) + o, d)


class TestCache(unittest.TestCase):
    def test_directa_conflictos(self):
        c = Cache(num_conjuntos=4, vias=1, tam_linea=16)
        # 0 y 64 caen en el mismo conjunto (índice 0) con etiquetas distintas
        self.assertFalse(c.acceder(0))
        self.assertTrue(c.acceder(8))       # misma línea
        self.assertFalse(c.acceder(64))     # expulsa a 0
        self.assertFalse(c.acceder(0))      # conflict miss
        self.assertEqual((c.aciertos, c.fallos), (1, 3))

    def test_dos_vias_evitan_el_conflicto(self):
        c = Cache(4, 2, 16)
        for d in (0, 64, 0, 64, 0, 64):
            c.acceder(d)
        self.assertEqual((c.aciertos, c.fallos), (4, 2))

    def test_lru_expulsa_el_menos_reciente(self):
        c = Cache(1, 2, 16)      # un solo conjunto, 2 vías
        for d in (0, 16, 0):     # 0 se vuelve el más reciente
            c.acceder(d)
        c.acceder(32)            # debe expulsar la línea de 16
        self.assertTrue(c.acceder(0))
        self.assertFalse(c.acceder(16))
        self.assertEqual(c.contenido(0)[-1], 1)

    def test_contenido_orden_lru(self):
        c = Cache(1, 3, 16)
        for d in (0, 16, 32, 0):
            c.acceder(d)
        self.assertEqual(c.contenido(0), [1, 2, 0])

    def test_tasa(self):
        c = Cache(2, 1, 16)
        self.assertEqual(c.tasa_aciertos(), 0.0)
        c.acceder(0); c.acceder(0); c.acceder(0); c.acceder(16)
        self.assertAlmostEqual(c.tasa_aciertos(), 0.5)

    def test_capacidad_nunca_excedida(self):
        import random
        rnd = random.Random(5)
        c = Cache(4, 2, 8)
        for _ in range(2000):
            c.acceder(rnd.randrange(0, 4096))
            for i in range(4):
                self.assertLessEqual(len(c.contenido(i)), 2)
        self.assertEqual(c.aciertos + c.fallos, 2000)


class TestLocalidad(unittest.TestCase):
    def test_filas_vs_columnas(self):
        n = 64
        por_filas = fallos_recorrido_matriz(n, True, Cache(8, 2, 64))
        por_cols = fallos_recorrido_matriz(n, False, Cache(8, 2, 64))
        self.assertEqual(por_filas, n * n * 4 // 64)    # solo fallos de arranque
        self.assertEqual(por_cols, n * n)               # cada acceso falla
        self.assertGreater(por_cols, 10 * por_filas)

    def test_si_cabe_todo_la_columna_no_penaliza(self):
        # matriz 8x8 de 4 B = 256 B; una caché de 16 líneas de 16 B la contiene entera
        c1, c2 = Cache(16, 1, 16), Cache(16, 1, 16)
        self.assertEqual(fallos_recorrido_matriz(8, True, c1), 16)
        self.assertEqual(fallos_recorrido_matriz(8, False, c2), 16)

    def test_cuenta_solo_el_recorrido(self):
        c = Cache(8, 2, 64)
        c.acceder(0)
        previos = c.fallos
        fallos_recorrido_matriz(4, True, c)
        self.assertEqual(c.fallos - previos, 0 if previos else 1)


if __name__ == "__main__":
    unittest.main()
