import unittest

from lab02_texto import (
    es_palindromo, tokenizar, top_palabras, cifrado_cesar, son_anagramas,
    comprimir_rle, descomprimir_rle, invertir_palabras,
)


class TestPalindromo(unittest.TestCase):
    def test_verdaderos(self):
        for t in ("Anita lava la tina", "A man, a plan, a canal: Panama",
                  "", "a", "racecar", "12321"):
            with self.subTest(t=t):
                self.assertTrue(es_palindromo(t))

    def test_falsos(self):
        for t in ("hola", "ab", "12345"):
            with self.subTest(t=t):
                self.assertFalse(es_palindromo(t))


class TestTokenizar(unittest.TestCase):
    def test_basico(self):
        self.assertEqual(tokenizar("¡Hola, Mundo! 123 más"), ["hola", "mundo", "más"])

    def test_vacio_y_signos(self):
        self.assertEqual(tokenizar(""), [])
        self.assertEqual(tokenizar("... 42 ---"), [])

    def test_acentos_y_enie(self):
        self.assertEqual(tokenizar("Pingüino Ñandú"), ["pingüino", "ñandú"])

    def test_top_palabras(self):
        texto = "el gato y el perro y el pez"
        self.assertEqual(top_palabras(texto, 2), [("el", 3), ("y", 2)])

    def test_top_desempate_alfabetico(self):
        self.assertEqual(top_palabras("b a c b a c", 3),
                         [("a", 2), ("b", 2), ("c", 2)])

    def test_top_n_mayor_que_unicas(self):
        self.assertEqual(top_palabras("uno dos", 10), [("dos", 1), ("uno", 1)])

    def test_top_ignora_mayusculas(self):
        self.assertEqual(top_palabras("Sol sol SOL luna", 1), [("sol", 3)])

    def test_top_vacio(self):
        self.assertEqual(top_palabras("", 3), [])


class TestCesar(unittest.TestCase):
    def test_cifrar(self):
        self.assertEqual(cifrado_cesar("Hola, Mundo!", 3), "Krod, Pxqgr!")

    def test_descifrar(self):
        self.assertEqual(cifrado_cesar("Krod", -3), "Hola")

    def test_vuelta_completa(self):
        self.assertEqual(cifrado_cesar("abc xyz", 26), "abc xyz")
        self.assertEqual(cifrado_cesar("xyz", 3), "abc")
        self.assertEqual(cifrado_cesar("abc", 29), "def")

    def test_no_letras_intactas(self):
        self.assertEqual(cifrado_cesar("ñ 123 á", 5), "ñ 123 á")

    def test_ida_y_vuelta(self):
        t = "The Quick Brown Fox, 2024!"
        for k in (-30, -1, 0, 1, 13, 25, 100):
            self.assertEqual(cifrado_cesar(cifrado_cesar(t, k), -k), t)


class TestAnagramas(unittest.TestCase):
    def test_verdaderos(self):
        self.assertTrue(son_anagramas("Roma", "amor"))
        self.assertTrue(son_anagramas("Dormitory", "dirty room"))
        self.assertTrue(son_anagramas("", ""))

    def test_falsos(self):
        self.assertFalse(son_anagramas("hola", "halo!"))
        self.assertFalse(son_anagramas("aab", "abb"))
        self.assertFalse(son_anagramas("a", ""))


class TestRLE(unittest.TestCase):
    def test_comprimir(self):
        self.assertEqual(comprimir_rle("aaabcc"), "a3b1c2")
        self.assertEqual(comprimir_rle(""), "")
        self.assertEqual(comprimir_rle("z"), "z1")
        self.assertEqual(comprimir_rle("x" * 12), "x12")

    def test_descomprimir(self):
        self.assertEqual(descomprimir_rle("a3b1c2"), "aaabcc")
        self.assertEqual(descomprimir_rle(""), "")
        self.assertEqual(descomprimir_rle("x12"), "x" * 12)

    def test_ida_y_vuelta(self):
        for t in ("", "a", "aabbbcccc", "abcabc", "zzzzzzzzzzzzzzz"):
            with self.subTest(t=t):
                self.assertEqual(descomprimir_rle(comprimir_rle(t)), t)


class TestInvertirPalabras(unittest.TestCase):
    def test_basico(self):
        self.assertEqual(invertir_palabras("hola   mundo cruel"), "cruel mundo hola")

    def test_borde(self):
        self.assertEqual(invertir_palabras(""), "")
        self.assertEqual(invertir_palabras("   "), "")
        self.assertEqual(invertir_palabras("solo"), "solo")
        self.assertEqual(invertir_palabras("  a\tb\nc "), "c b a")


if __name__ == "__main__":
    unittest.main()
