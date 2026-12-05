import re
import tempfile
import unittest
from pathlib import Path

from lab06_wc import contar_texto, filtrar_lineas, ejecutar_wc, ejecutar_grep


class TestContarTexto(unittest.TestCase):
    def test_basico(self):
        self.assertEqual(contar_texto("a b\nc"), (1, 3, 5))
        self.assertEqual(contar_texto(""), (0, 0, 0))
        self.assertEqual(contar_texto("hola mundo\n"), (1, 2, 11))

    def test_bytes_utf8(self):
        self.assertEqual(contar_texto("ñ\n"), (1, 1, 3))
        self.assertEqual(contar_texto("😀"), (0, 1, 4))

    def test_espacios_multiples(self):
        self.assertEqual(contar_texto("  a \t\t b  \n\n"), (2, 2, 12))


class TestFiltrarLineas(unittest.TestCase):
    L = ["Hola mundo", "adiós", "HOLA otra vez", "nada", "hola123"]

    def test_literal(self):
        self.assertEqual(filtrar_lineas(self.L, "hola"), [(5, "hola123")])

    def test_ignorar_mayusculas(self):
        r = filtrar_lineas(self.L, "hola", ignorar_mayusculas=True)
        self.assertEqual([n for n, _ in r], [1, 3, 5])

    def test_invertir(self):
        r = filtrar_lineas(self.L, "hola", ignorar_mayusculas=True, invertir=True)
        self.assertEqual(r, [(2, "adiós"), (4, "nada")])

    def test_regex(self):
        self.assertEqual(filtrar_lineas(self.L, r"\d+$", regex=True), [(5, "hola123")])
        self.assertEqual(filtrar_lineas(["a.b", "axb"], "a.b"), [(1, "a.b")])
        self.assertEqual(len(filtrar_lineas(["a.b", "axb"], "a.b", regex=True)), 2)

    def test_regex_invalida(self):
        with self.assertRaises(re.error):
            filtrar_lineas(["x"], "(", regex=True)

    def test_sin_coincidencias_y_vacio(self):
        self.assertEqual(filtrar_lineas(self.L, "zzz"), [])
        self.assertEqual(filtrar_lineas([], "a"), [])


class BaseConArchivos(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)

    def crear(self, nombre, contenido: bytes):
        ruta = self.dir / nombre
        ruta.write_bytes(contenido)
        return str(ruta)


class TestWc(BaseConArchivos):
    def test_stdin_por_defecto(self):
        cod, out, err = ejecutar_wc([], "a b\nc")
        self.assertEqual((cod, err), (0, ""))
        self.assertEqual(out.split(), ["1", "3", "5"])
        self.assertTrue(out.endswith("\n"))

    def test_opciones(self):
        self.assertEqual(ejecutar_wc(["-l"], "a\nb\nc\n")[1].split(), ["3"])
        self.assertEqual(ejecutar_wc(["-w"], "uno dos tres")[1].split(), ["3"])
        self.assertEqual(ejecutar_wc(["-c"], "ñ")[1].split(), ["2"])
        self.assertEqual(ejecutar_wc(["-lw"], "a b\nc\n")[1].split(), ["2", "3"])
        self.assertEqual(ejecutar_wc(["-l", "-c"], "a\n")[1].split(), ["1", "2"])

    def test_alineacion_siete_columnas(self):
        _, out, _ = ejecutar_wc(["-l"], "x\n")
        self.assertEqual(out, "      1\n")

    def test_un_archivo(self):
        f = self.crear("a.txt", "hola mundo\ncómo estás\n".encode("utf-8"))
        cod, out, err = ejecutar_wc([f])
        self.assertEqual((cod, err), (0, ""))
        self.assertEqual(out.split(), ["2", "4", "24", f])

    def test_bytes_se_cuentan_del_archivo_real(self):
        f = self.crear("crlf.txt", b"a\r\nb\r\n")
        _, out, _ = ejecutar_wc(["-lc", f])
        self.assertEqual(out.split(), ["2", "6", f])

    def test_varios_archivos_con_total(self):
        f1 = self.crear("1.txt", b"a b\n")
        f2 = self.crear("2.txt", b"c\nd\ne\n")
        cod, out, _ = ejecutar_wc(["-l", f1, f2])
        self.assertEqual(cod, 0)
        filas = [l.split() for l in out.splitlines()]
        self.assertEqual(filas, [["1", f1], ["3", f2], ["4", "total"]])

    def test_archivo_inexistente(self):
        buena = self.crear("ok.txt", b"x\n")
        mala = str(self.dir / "no_existe.txt")
        cod, out, err = ejecutar_wc(["-l", mala, buena])
        self.assertEqual(cod, 1)
        self.assertEqual(err, f"wc: {mala}: No such file or directory\n")
        self.assertIn("1", out.split())
        self.assertIn(buena, out)

    def test_opcion_invalida(self):
        cod, out, err = ejecutar_wc(["-z"], "x")
        self.assertEqual(cod, 2)
        self.assertEqual(out, "")
        self.assertNotEqual(err, "")

    def test_archivo_vacio(self):
        f = self.crear("vacio.txt", b"")
        _, out, _ = ejecutar_wc([f])
        self.assertEqual(out.split(), ["0", "0", "0", f])


class TestGrep(BaseConArchivos):
    TEXTO = "Hola mundo\nadiós\nHOLA otra vez\nnada\n"

    def test_stdin_literal(self):
        cod, out, err = ejecutar_grep(["Hola"], self.TEXTO)
        self.assertEqual((cod, out, err), (0, "Hola mundo\n", ""))

    def test_sin_coincidencias_codigo_1(self):
        cod, out, err = ejecutar_grep(["zzz"], self.TEXTO)
        self.assertEqual((cod, out, err), (1, "", ""))

    def test_i_n_v(self):
        _, out, _ = ejecutar_grep(["-i", "hola"], self.TEXTO)
        self.assertEqual(out, "Hola mundo\nHOLA otra vez\n")
        _, out, _ = ejecutar_grep(["-n", "nada"], self.TEXTO)
        self.assertEqual(out, "4:nada\n")
        _, out, _ = ejecutar_grep(["-v", "-i", "hola"], self.TEXTO)
        self.assertEqual(out, "adiós\nnada\n")

    def test_opciones_combinadas(self):
        _, out, _ = ejecutar_grep(["-in", "hola"], self.TEXTO)
        self.assertEqual(out, "1:Hola mundo\n3:HOLA otra vez\n")

    def test_regex_con_E(self):
        _, out, _ = ejecutar_grep(["-E", r"^(adi|na)"], self.TEXTO)
        self.assertEqual(out, "adiós\nnada\n")
        # sin -E es literal
        cod, out, _ = ejecutar_grep([r"^(adi|na)"], self.TEXTO)
        self.assertEqual((cod, out), (1, ""))

    def test_regex_invalida(self):
        cod, out, err = ejecutar_grep(["-E", "("], "x")
        self.assertEqual(cod, 2)
        self.assertEqual(out, "")
        self.assertNotEqual(err, "")

    def test_falta_patron_y_opcion_invalida(self):
        self.assertEqual(ejecutar_grep([], "x")[0], 2)
        self.assertEqual(ejecutar_grep(["-q", "x"], "x")[0], 2)

    def test_un_archivo_sin_prefijo(self):
        f = self.crear("a.txt", "uno\ndos\ntres\n".encode())
        cod, out, _ = ejecutar_grep(["o", f])
        self.assertEqual((cod, out), (0, "uno\ndos\n"))

    def test_varios_archivos_con_prefijo(self):
        f1 = self.crear("1.txt", b"gato\nperro\n")
        f2 = self.crear("2.txt", b"pato\ngato\n")
        cod, out, _ = ejecutar_grep(["-n", "gato", f1, f2])
        self.assertEqual(cod, 0)
        self.assertEqual(out, f"{f1}:1:gato\n{f2}:2:gato\n")
        _, out, _ = ejecutar_grep(["gato", f1, f2])
        self.assertEqual(out, f"{f1}:gato\n{f2}:gato\n")

    def test_archivo_inexistente_codigo_2(self):
        buena = self.crear("ok.txt", b"hola\n")
        mala = str(self.dir / "nope.txt")
        cod, out, err = ejecutar_grep(["hola", mala, buena])
        self.assertEqual(cod, 2)
        self.assertEqual(err, f"grep: {mala}: No such file or directory\n")
        self.assertIn("hola", out)

    def test_lineas_crlf(self):
        f = self.crear("w.txt", b"a\r\nb\r\n")
        _, out, _ = ejecutar_grep(["a", f])
        self.assertEqual(out, "a\n")

    def test_pipeline_wc_sobre_grep(self):
        _, filtrado, _ = ejecutar_grep(["-i", "hola"], self.TEXTO)
        _, conteo, _ = ejecutar_wc(["-l"], filtrado)
        self.assertEqual(conteo.split(), ["2"])


if __name__ == "__main__":
    unittest.main()
