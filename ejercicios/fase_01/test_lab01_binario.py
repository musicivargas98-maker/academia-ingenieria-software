import unittest

from lab01_binario import (
    a_binario, de_binario, a_hex, complemento_a_dos, de_complemento_a_dos,
    es_potencia_de_2, contar_bits, bit_activo, xor, flotantes_casi_iguales,
    bytes_utf8,
)


class TestConversiones(unittest.TestCase):
    def test_a_binario_casos_basicos(self):
        self.assertEqual(a_binario(0), "0")
        self.assertEqual(a_binario(1), "1")
        self.assertEqual(a_binario(2), "10")
        self.assertEqual(a_binario(202), "11001010")

    def test_a_binario_coincide_con_bin(self):
        for n in range(0, 1025):
            with self.subTest(n=n):
                self.assertEqual(a_binario(n), bin(n)[2:])

    def test_a_binario_negativo(self):
        with self.assertRaises(ValueError):
            a_binario(-1)

    def test_de_binario(self):
        self.assertEqual(de_binario("0"), 0)
        self.assertEqual(de_binario("11001010"), 202)
        self.assertEqual(de_binario("0001"), 1)

    def test_de_binario_invalido(self):
        for malo in ("", "102", "abc", "1 0", "-1"):
            with self.subTest(malo=malo):
                with self.assertRaises(ValueError):
                    de_binario(malo)

    def test_ida_y_vuelta(self):
        for n in (0, 1, 7, 255, 1024, 2**40 + 5):
            with self.subTest(n=n):
                self.assertEqual(de_binario(a_binario(n)), n)

    def test_a_hex(self):
        self.assertEqual(a_hex(0), "0")
        self.assertEqual(a_hex(9), "9")
        self.assertEqual(a_hex(10), "A")
        self.assertEqual(a_hex(202), "CA")
        self.assertEqual(a_hex(255), "FF")
        self.assertEqual(a_hex(4096), "1000")

    def test_a_hex_coincide(self):
        for n in range(0, 600):
            self.assertEqual(a_hex(n), format(n, "X"))

    def test_a_hex_negativo(self):
        with self.assertRaises(ValueError):
            a_hex(-5)


class TestComplementoADos(unittest.TestCase):
    def test_positivos_y_negativos(self):
        self.assertEqual(complemento_a_dos(5), "00000101")
        self.assertEqual(complemento_a_dos(-5), "11111011")
        self.assertEqual(complemento_a_dos(0), "00000000")
        self.assertEqual(complemento_a_dos(-1), "11111111")

    def test_extremos(self):
        self.assertEqual(complemento_a_dos(127), "01111111")
        self.assertEqual(complemento_a_dos(-128), "10000000")

    def test_fuera_de_rango(self):
        with self.assertRaises(ValueError):
            complemento_a_dos(128)
        with self.assertRaises(ValueError):
            complemento_a_dos(-129)

    def test_otros_anchos(self):
        self.assertEqual(complemento_a_dos(-2, bits=4), "1110")
        self.assertEqual(complemento_a_dos(7, bits=4), "0111")
        with self.assertRaises(ValueError):
            complemento_a_dos(8, bits=4)

    def test_decodificar(self):
        self.assertEqual(de_complemento_a_dos("11111011"), -5)
        self.assertEqual(de_complemento_a_dos("01111111"), 127)
        self.assertEqual(de_complemento_a_dos("10000000"), -128)
        self.assertEqual(de_complemento_a_dos("1110"), -2)

    def test_decodificar_invalido(self):
        with self.assertRaises(ValueError):
            de_complemento_a_dos("12")

    def test_ida_y_vuelta_todo_el_rango(self):
        for n in range(-128, 128):
            with self.subTest(n=n):
                self.assertEqual(de_complemento_a_dos(complemento_a_dos(n)), n)


class TestBits(unittest.TestCase):
    def test_potencia_de_2(self):
        verdaderos = [1, 2, 4, 8, 1024, 2**30]
        falsos = [0, -2, -8, 3, 6, 12, 1023, 2**30 + 1]
        for n in verdaderos:
            self.assertTrue(es_potencia_de_2(n), n)
        for n in falsos:
            self.assertFalse(es_potencia_de_2(n), n)

    def test_contar_bits(self):
        self.assertEqual(contar_bits(0), 0)
        self.assertEqual(contar_bits(0b1011), 3)
        self.assertEqual(contar_bits(255), 8)
        self.assertEqual(contar_bits(2**20), 1)
        with self.assertRaises(ValueError):
            contar_bits(-1)

    def test_contar_bits_coincide(self):
        for n in range(0, 500):
            self.assertEqual(contar_bits(n), bin(n).count("1"))

    def test_bit_activo(self):
        self.assertTrue(bit_activo(0b100, 2))
        self.assertFalse(bit_activo(0b100, 1))
        self.assertTrue(bit_activo(1, 0))
        self.assertFalse(bit_activo(0, 5))
        self.assertFalse(bit_activo(5, 100))
        with self.assertRaises(ValueError):
            bit_activo(5, -1)


class TestLogicaYFlotantes(unittest.TestCase):
    def test_xor_tabla_de_verdad(self):
        self.assertIs(xor(False, False), False)
        self.assertIs(xor(False, True), True)
        self.assertIs(xor(True, False), True)
        self.assertIs(xor(True, True), False)

    def test_xor_no_usa_operadores_prohibidos(self):
        import inspect
        self.assertIs(xor(True, False), True)   # primero debe funcionar
        fuente = inspect.getsource(xor)
        cuerpo = fuente.split('"""')[-1]
        self.assertNotIn("^", cuerpo)
        self.assertNotIn("!=", cuerpo)

    def test_flotantes(self):
        self.assertNotEqual(0.1 + 0.2, 0.3)
        self.assertTrue(flotantes_casi_iguales(0.1 + 0.2, 0.3))
        self.assertFalse(flotantes_casi_iguales(0.3, 0.31))
        self.assertTrue(flotantes_casi_iguales(1.0, 1.05, tolerancia=0.1))

    def test_bytes_utf8(self):
        self.assertEqual(bytes_utf8(""), 0)
        self.assertEqual(bytes_utf8("a"), 1)
        self.assertEqual(bytes_utf8("ñ"), 2)
        self.assertEqual(bytes_utf8("€"), 3)
        self.assertEqual(bytes_utf8("😀"), 4)
        self.assertEqual(bytes_utf8("añ😀"), 7)


if __name__ == "__main__":
    unittest.main()
