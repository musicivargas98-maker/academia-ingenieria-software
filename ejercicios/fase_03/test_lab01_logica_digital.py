import ast
import inspect
import itertools
import random
import unittest
from unittest import mock

import lab01_logica_digital as L
from lab01_logica_digital import (
    nand, not_, and_, or_, xor_, mux, dmux, a_bits, de_bits, bus_not, bus_and,
    bus_mux, half_adder, full_adder, sumar_bus, incrementar_bus, negar_bus,
    restar_bus, es_cero, alu, Registro, Contador, RAM,
)

BITS = (0, 1)


class TestCompuertas(unittest.TestCase):
    def test_tablas_de_verdad(self):
        for a, b in itertools.product(BITS, BITS):
            self.assertEqual(and_(a, b), a & b, ("and", a, b))
            self.assertEqual(or_(a, b), a | b, ("or", a, b))
            self.assertEqual(xor_(a, b), a ^ b, ("xor", a, b))
        self.assertEqual(not_(0), 1)
        self.assertEqual(not_(1), 0)

    def test_retornan_enteros_0_o_1(self):
        for a, b in itertools.product(BITS, BITS):
            for r in (and_(a, b), or_(a, b), xor_(a, b), not_(a)):
                self.assertIn(r, (0, 1))
                self.assertIsInstance(r, int)
                self.assertNotIsInstance(r, bool)

    def test_solo_se_permite_nand_como_primitiva(self):
        """Las compuertas no pueden usar operadores lógicos/bit a bit de Python."""
        self.assertEqual((not_(0), and_(1, 1), or_(0, 1), xor_(1, 1)), (1, 1, 1, 0))   # primero deben funcionar
        prohibidos = (ast.BoolOp, ast.BitAnd, ast.BitOr, ast.BitXor, ast.Invert, ast.Not)
        for f in (not_, and_, or_, xor_, mux, dmux):
            arbol = ast.parse(inspect.getsource(f).strip())
            for nodo in ast.walk(arbol):
                self.assertNotIsInstance(nodo, prohibidos,
                                         f"{f.__name__} usa un operador de Python prohibido")

    def test_las_compuertas_realmente_usan_nand(self):
        llamadas = []

        def espia(a, b):
            llamadas.append((a, b))
            return 0 if (a == 1 and b == 1) else 1

        with mock.patch.object(L, "nand", espia):
            for f, args in ((L.not_, (1,)), (L.and_, (1, 1)), (L.or_, (0, 1)), (L.xor_, (1, 0))):
                llamadas.clear()
                f(*args)
                self.assertGreater(len(llamadas), 0, f"{f.__name__} no usa nand")

    def test_mux(self):
        for a, b, s in itertools.product(BITS, BITS, BITS):
            self.assertEqual(mux(a, b, s), b if s else a)

    def test_dmux(self):
        for x, s in itertools.product(BITS, BITS):
            esperado = (0, x) if s else (x, 0)
            self.assertEqual(tuple(dmux(x, s)), esperado)


class TestBuses(unittest.TestCase):
    def test_a_bits_ejemplos(self):
        self.assertEqual(a_bits(5, 4), [0, 1, 0, 1])
        self.assertEqual(a_bits(-1, 4), [1, 1, 1, 1])
        self.assertEqual(a_bits(-8, 4), [1, 0, 0, 0])
        self.assertEqual(a_bits(0, 3), [0, 0, 0])
        self.assertEqual(len(a_bits(7)), 16)

    def test_a_bits_fuera_de_rango(self):
        for n, ancho in ((8, 4), (-9, 4), (2 ** 15, 16), (-2 ** 15 - 1, 16)):
            with self.assertRaises(ValueError):
                a_bits(n, ancho)

    def test_roundtrip_exhaustivo_8_bits(self):
        for n in range(-128, 128):
            self.assertEqual(de_bits(a_bits(n, 8)), n)

    def test_de_bits_sin_signo(self):
        self.assertEqual(de_bits([1, 1, 1, 1], con_signo=False), 15)
        self.assertEqual(de_bits([1, 1, 1, 1]), -1)
        self.assertEqual(de_bits([0, 1, 1, 1], con_signo=False), 7)

    def test_operaciones_de_bus(self):
        a, b = a_bits(0b0110, 4), a_bits(0b0011, 4)
        self.assertEqual(de_bits(bus_not(a), False), 0b1001)
        self.assertEqual(de_bits(bus_and(a, b), False), 0b0010)
        self.assertEqual(bus_mux(a, b, 0), a)
        self.assertEqual(bus_mux(a, b, 1), b)


class TestAritmetica(unittest.TestCase):
    def test_half_adder(self):
        for a, b in itertools.product(BITS, BITS):
            s, c = half_adder(a, b)
            self.assertEqual(s + 2 * c, a + b)

    def test_full_adder(self):
        for a, b, c in itertools.product(BITS, BITS, BITS):
            s, co = full_adder(a, b, c)
            self.assertEqual(s + 2 * co, a + b + c, (a, b, c))

    def test_sumar_bus_exhaustivo_4_bits(self):
        for a in range(-8, 8):
            for b in range(-8, 8):
                r = de_bits(sumar_bus(a_bits(a, 4), a_bits(b, 4)))
                esperado = ((a + b + 8) % 16) - 8
                self.assertEqual(r, esperado, (a, b))

    def test_sumar_bus_16_bits_aleatorio(self):
        rnd = random.Random(1)
        for _ in range(200):
            a, b = rnd.randint(-2 ** 14, 2 ** 14 - 1), rnd.randint(-2 ** 14, 2 ** 14 - 1)
            self.assertEqual(de_bits(sumar_bus(a_bits(a), a_bits(b))), a + b)

    def test_desbordamiento_envuelve(self):
        r = sumar_bus(a_bits(127, 8), a_bits(1, 8))
        self.assertEqual(de_bits(r), -128)

    def test_incrementar_negar_restar(self):
        for a in range(-8, 8):
            self.assertEqual(de_bits(incrementar_bus(a_bits(a, 4))), ((a + 1 + 8) % 16) - 8)
            self.assertEqual(de_bits(negar_bus(a_bits(a, 4))), ((-a + 8) % 16) - 8)
        for a, b in itertools.product(range(-8, 8), repeat=2):
            self.assertEqual(de_bits(restar_bus(a_bits(a, 4), a_bits(b, 4))), ((a - b + 8) % 16) - 8)

    def test_es_cero(self):
        self.assertEqual(es_cero([0, 0, 0, 0]), 1)
        self.assertEqual(es_cero([0, 0, 1, 0]), 0)
        self.assertEqual(es_cero([1, 0, 0, 0]), 0)


def alu_modelo(x, y, zx, nx, zy, ny, f, no, ancho=16):
    """Modelo de referencia con enteros de Python."""
    m = (1 << ancho) - 1
    x &= m
    y &= m
    if zx: x = 0
    if nx: x = ~x & m
    if zy: y = 0
    if ny: y = ~y & m
    out = (x + y) & m if f else x & y
    if no: out = ~out & m
    signo = (out >> (ancho - 1)) & 1
    return out, int(out == 0), signo


class TestALU(unittest.TestCase):
    # Tabla oficial de Nand2Tetris: (zx nx zy ny f no) -> función
    FUNCIONES = {
        "0": ((1, 0, 1, 0, 1, 0), lambda x, y: 0),
        "1": ((1, 1, 1, 1, 1, 1), lambda x, y: 1),
        "-1": ((1, 1, 1, 0, 1, 0), lambda x, y: -1),
        "x": ((0, 0, 1, 1, 0, 0), lambda x, y: x),
        "y": ((1, 1, 0, 0, 0, 0), lambda x, y: y),
        "!x": ((0, 0, 1, 1, 0, 1), lambda x, y: ~x),
        "!y": ((1, 1, 0, 0, 0, 1), lambda x, y: ~y),
        "-x": ((0, 0, 1, 1, 1, 1), lambda x, y: -x),
        "-y": ((1, 1, 0, 0, 1, 1), lambda x, y: -y),
        "x+1": ((0, 1, 1, 1, 1, 1), lambda x, y: x + 1),
        "y+1": ((1, 1, 0, 1, 1, 1), lambda x, y: y + 1),
        "x-1": ((0, 0, 1, 1, 1, 0), lambda x, y: x - 1),
        "y-1": ((1, 1, 0, 0, 1, 0), lambda x, y: y - 1),
        "x+y": ((0, 0, 0, 0, 1, 0), lambda x, y: x + y),
        "x-y": ((0, 1, 0, 0, 1, 1), lambda x, y: x - y),
        "y-x": ((0, 0, 0, 1, 1, 1), lambda x, y: y - x),
        "x&y": ((0, 0, 0, 0, 0, 0), lambda x, y: x & y),
        "x|y": ((0, 1, 0, 1, 0, 1), lambda x, y: x | y),
    }

    def test_las_18_funciones_oficiales(self):
        rnd = random.Random(7)
        pares = [(0, 0), (1, -1), (-1, -1), (5, 3), (3, 5), (-32768, 32767)]
        pares += [(rnd.randint(-2 ** 14, 2 ** 14), rnd.randint(-2 ** 14, 2 ** 14)) for _ in range(10)]
        for nombre, (ctrl, fun) in self.FUNCIONES.items():
            for x, y in pares:
                out, zr, ng = alu(a_bits(x), a_bits(y), *ctrl)
                esperado = fun(x, y)
                esperado = ((esperado + 2 ** 15) % 2 ** 16) - 2 ** 15
                self.assertEqual(de_bits(out), esperado, (nombre, x, y))
                self.assertEqual(zr, int(esperado == 0), (nombre, x, y, "zr"))
                self.assertEqual(ng, int(esperado < 0), (nombre, x, y, "ng"))

    def test_todas_las_64_combinaciones_de_control_contra_el_modelo(self):
        rnd = random.Random(3)
        for ctrl in itertools.product(BITS, repeat=6):
            for _ in range(5):
                x, y = rnd.randrange(65536), rnd.randrange(65536)
                xb = a_bits(x - 65536 if x >= 32768 else x)
                yb = a_bits(y - 65536 if y >= 32768 else y)
                out, zr, ng = alu(xb, yb, *ctrl)
                eo, ez, en = alu_modelo(x, y, *ctrl)
                self.assertEqual(de_bits(out, False), eo, (ctrl, x, y))
                self.assertEqual((zr, ng), (ez, en), (ctrl, x, y))

    def test_ancho_arbitrario(self):
        out, zr, ng = alu(a_bits(3, 4), a_bits(4, 4), 0, 0, 0, 0, 1, 0)
        self.assertEqual((de_bits(out), zr, ng), (7, 0, 0))
        out, zr, ng = alu(a_bits(7, 4), a_bits(1, 4), 0, 0, 0, 0, 1, 0)
        self.assertEqual((de_bits(out), zr, ng), (-8, 0, 1))


class TestSecuencial(unittest.TestCase):
    def test_registro_retiene_y_carga(self):
        r = Registro(4)
        self.assertEqual(r.tick(a_bits(5, 4), 1), a_bits(0, 4))   # ve el valor viejo
        self.assertEqual(r.tick(a_bits(9 - 16, 4), 0), a_bits(5, 4))  # no carga
        self.assertEqual(r.tick(a_bits(2, 4), 0), a_bits(5, 4))
        self.assertEqual(r.tick(a_bits(7, 4), 1), a_bits(5, 4))
        self.assertEqual(r.valor, a_bits(7, 4))

    def test_registro_no_comparte_listas_con_el_llamador(self):
        r = Registro(4)
        entrada = a_bits(3, 4)
        r.tick(entrada, 1)
        entrada[0] = 1
        self.assertEqual(r.valor, a_bits(3, 4))
        salida = r.tick(a_bits(0, 4), 0)
        salida[3] = 0
        self.assertEqual(r.valor, a_bits(3, 4))

    def test_contador_prioridades(self):
        c = Contador(8)
        cero, diez = a_bits(0, 8), a_bits(10, 8)
        vistos = [de_bits(c.tick(cero, 0, 1, 0), False) for _ in range(3)]  # 0 1 2
        self.assertEqual(vistos, [0, 1, 2])
        self.assertEqual(de_bits(c.tick(diez, 1, 1, 0), False), 3)       # carga > inc
        self.assertEqual(de_bits(c.tick(cero, 0, 1, 0), False), 10)
        self.assertEqual(de_bits(c.tick(diez, 1, 1, 1), False), 11)      # reset > carga
        self.assertEqual(de_bits(c.tick(cero, 0, 0, 0), False), 0)
        self.assertEqual(de_bits(c.tick(cero, 0, 0, 0), False), 0)       # mantiene

    def test_contador_desborda_a_cero(self):
        c = Contador(2)
        z = a_bits(0, 2)
        vistos = [de_bits(c.tick(z, 0, 1, 0), False) for _ in range(6)]
        self.assertEqual(vistos, [0, 1, 2, 3, 0, 1])

    def test_ram(self):
        ram = RAM(4, 8)
        self.assertEqual(ram.ciclo(a_bits(42, 8), 2, 1), a_bits(0, 8))
        self.assertEqual(ram.ciclo(a_bits(0, 8), 2, 0), a_bits(42, 8))
        self.assertEqual(ram.ciclo(a_bits(0, 8), 1, 0), a_bits(0, 8))
        self.assertEqual(ram.ciclo(a_bits(7, 8), 2, 1), a_bits(42, 8))
        self.assertEqual(ram.ciclo(a_bits(0, 8), 2, 0), a_bits(7, 8))
        for malo in (4, -1):
            with self.assertRaises(IndexError):
                ram.ciclo(a_bits(0, 8), malo, 0)


class TestIntegracion(unittest.TestCase):
    def test_programa_sumador_con_registro(self):
        """Acumulador: acc = acc + x durante 5 ciclos usando ALU + Registro."""
        acc = Registro(16)
        total = 0
        for x in (3, 5, 7, 11, 13):
            actual = acc.valor
            suma, _, _ = alu(actual, a_bits(x), 0, 0, 0, 0, 1, 0)
            acc.tick(suma, 1)
            total += x
        self.assertEqual(de_bits(acc.valor), total)


if __name__ == "__main__":
    unittest.main()
