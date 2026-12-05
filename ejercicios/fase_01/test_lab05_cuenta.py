import json
import os
import tempfile
import unittest
from pathlib import Path

from lab05_cuenta import (
    CuentaBancaria, FondosInsuficientes, GestorError, guardar_json, cargar_json,
)


class TestCuenta(unittest.TestCase):
    def setUp(self):
        self.c = CuentaBancaria("Ana", 1000)

    def test_estado_inicial(self):
        self.assertEqual(self.c.titular, "Ana")
        self.assertEqual(self.c.saldo, 1000)
        self.assertEqual(self.c.historial, [])
        self.assertEqual(CuentaBancaria("Luis").saldo, 0)

    def test_deposito_y_retiro(self):
        self.c.depositar(500)
        self.c.retirar(200)
        self.assertEqual(self.c.saldo, 1300)
        self.assertEqual(self.c.historial, [("deposito", 500), ("retiro", 200)])

    def test_retirar_todo_es_valido(self):
        self.c.retirar(1000)
        self.assertEqual(self.c.saldo, 0)

    def test_fondos_insuficientes_no_cambia_estado(self):
        with self.assertRaises(FondosInsuficientes) as cm:
            self.c.retirar(1001)
        self.assertEqual(self.c.saldo, 1000)
        self.assertEqual(self.c.historial, [])
        e = cm.exception
        self.assertEqual((e.saldo, e.pedido), (1000, 1001))
        self.assertIn("1000", str(e))
        self.assertIn("1001", str(e))

    def test_fondos_insuficientes_es_gestor_error(self):
        self.assertTrue(issubclass(FondosInsuficientes, GestorError))
        self.assertTrue(issubclass(GestorError, Exception))

    def test_montos_invalidos(self):
        for malo in (0, -5, 10.5, "100", None, True):
            with self.subTest(monto=malo):
                with self.assertRaises(ValueError):
                    self.c.depositar(malo)
                with self.assertRaises(ValueError):
                    self.c.retirar(malo)
        self.assertEqual(self.c.saldo, 1000)
        self.assertEqual(self.c.historial, [])

    def test_constructor_invalido(self):
        for titular, saldo in (("", 0), ("   ", 0), ("Ana", -1), ("Ana", 1.5)):
            with self.subTest(titular=titular, saldo=saldo):
                with self.assertRaises(ValueError):
                    CuentaBancaria(titular, saldo)

    def test_propiedades_solo_lectura(self):
        with self.assertRaises(AttributeError):
            self.c.saldo = 999999
        with self.assertRaises(AttributeError):
            self.c.titular = "Otro"

    def test_historial_es_copia(self):
        self.c.depositar(100)
        h = self.c.historial
        h.append(("deposito", 999))
        h.clear()
        self.assertEqual(self.c.historial, [("deposito", 100)])

    def test_to_dict_y_from_dict(self):
        self.c.depositar(500)
        self.c.retirar(250)
        d = self.c.to_dict()
        self.assertEqual(d, {
            "titular": "Ana",
            "saldo_centavos": 1250,
            "historial": [["deposito", 500], ["retiro", 250]],
        })
        json.dumps(d)  # debe ser serializable
        r = CuentaBancaria.from_dict(json.loads(json.dumps(d)))
        self.assertEqual(r.saldo, 1250)
        self.assertEqual(r.titular, "Ana")
        self.assertEqual(r.historial, [("deposito", 500), ("retiro", 250)])
        r.depositar(1)
        self.assertEqual(r.saldo, 1251)

    def test_repr(self):
        self.assertEqual(repr(self.c), "CuentaBancaria(titular='Ana', saldo=1000)")


class TestPersistencia(unittest.TestCase):
    def test_guardar_y_cargar(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "datos.json"
            guardar_json(ruta, {"a": 1, "b": ["ñ", "é"]})
            self.assertEqual(cargar_json(ruta), {"a": 1, "b": ["ñ", "é"]})
            texto = ruta.read_text(encoding="utf-8")
            self.assertIn("ñ", texto, "ensure_ascii=False")
            self.assertIn("\n", texto, "indent=2")

    def test_acepta_str_y_crea_directorios(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "a", "b", "x.json")
            guardar_json(ruta, [1, 2, 3])
            self.assertEqual(cargar_json(ruta), [1, 2, 3])

    def test_sobrescribe(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "x.json"
            guardar_json(ruta, {"v": 1})
            guardar_json(ruta, {"v": 2})
            self.assertEqual(cargar_json(ruta), {"v": 2})
            self.assertEqual(os.listdir(d), ["x.json"], "sin temporales")

    def test_fallo_conserva_original_y_no_deja_temporales(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "x.json"
            guardar_json(ruta, {"v": "original"})
            with self.assertRaises(TypeError):
                guardar_json(ruta, {"v": object()})
            self.assertEqual(cargar_json(ruta), {"v": "original"})
            self.assertEqual(os.listdir(d), ["x.json"])

    def test_cargar_inexistente_devuelve_defecto(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(cargar_json(Path(d) / "no.json", {"x": 0}), {"x": 0})
            self.assertIsNone(cargar_json(Path(d) / "no.json"))

    def test_cargar_corrupto(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "mal.json"
            ruta.write_text("{esto no es json", encoding="utf-8")
            with self.assertRaises(GestorError) as cm:
                cargar_json(ruta)
            self.assertIn("mal.json", str(cm.exception))
            self.assertIsInstance(cm.exception.__cause__, json.JSONDecodeError)

    def test_persistir_cuenta_completa(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "cuenta.json"
            c = CuentaBancaria("Eva", 100)
            c.depositar(50)
            guardar_json(ruta, c.to_dict())
            c2 = CuentaBancaria.from_dict(cargar_json(ruta))
            self.assertEqual(c2.saldo, 150)
            self.assertEqual(c2.historial, [("deposito", 50)])


if __name__ == "__main__":
    unittest.main()
