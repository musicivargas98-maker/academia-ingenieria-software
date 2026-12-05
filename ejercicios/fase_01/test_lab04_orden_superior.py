import inspect
import unittest

from lab04_orden_superior import (
    componer, aplicar_n_veces, crear_contador, memoizar, reintentar,
    agrupar_por, fibonacci_hasta, crear_multiplicadores,
)


class TestComposicion(unittest.TestCase):
    def test_componer_orden(self):
        f = lambda x: x + 1
        g = lambda x: x * 2
        self.assertEqual(componer(f, g)(5), 11)   # f(g(5))
        self.assertEqual(componer(g, f)(5), 12)   # g(f(5))

    def test_componer_tres(self):
        h = componer(str, abs, lambda x: x - 10)
        self.assertEqual(h(3), "7")

    def test_componer_identidad(self):
        self.assertEqual(componer()(42), 42)

    def test_aplicar_n_veces(self):
        self.assertEqual(aplicar_n_veces(lambda x: x * 2, 3, 1), 8)
        self.assertEqual(aplicar_n_veces(lambda x: x + "a", 0, "z"), "z")
        self.assertEqual(aplicar_n_veces(lambda x: x + "a", 3, ""), "aaa")
        with self.assertRaises(ValueError):
            aplicar_n_veces(abs, -1, 0)


class TestClosures(unittest.TestCase):
    def test_contador(self):
        c = crear_contador()
        self.assertEqual([c(), c(), c()], [1, 2, 3])

    def test_contador_parametros_e_independencia(self):
        a = crear_contador(10, 5)
        b = crear_contador()
        self.assertEqual(a(), 15)
        self.assertEqual(a(), 20)
        self.assertEqual(b(), 1)
        self.assertEqual(a(), 25)

    def test_multiplicadores(self):
        self.assertEqual([f(10) for f in crear_multiplicadores(4)], [0, 10, 20, 30])
        self.assertEqual(crear_multiplicadores(0), [])


class TestDecoradores(unittest.TestCase):
    def test_memoizar_cuenta_llamadas(self):
        llamadas = []

        @memoizar
        def cuadrado(x):
            llamadas.append(x)
            return x * x

        self.assertEqual(cuadrado(4), 16)
        self.assertEqual(cuadrado(4), 16)
        self.assertEqual(cuadrado(5), 25)
        self.assertEqual(llamadas, [4, 5])

    def test_memoizar_conserva_nombre(self):
        @memoizar
        def mi_funcion(x):
            return x
        self.assertEqual(mi_funcion.__name__, "mi_funcion")

    def test_memoizar_fibonacci_rapido(self):
        @memoizar
        def fib(n):
            return n if n < 2 else fib(n - 1) + fib(n - 2)
        self.assertEqual(fib(80), 23416728348467685)

    def test_reintentar_exito_tras_fallos(self):
        estado = {"n": 0}

        @reintentar(3)
        def inestable():
            estado["n"] += 1
            if estado["n"] < 3:
                raise ConnectionError("caído")
            return "ok"

        self.assertEqual(inestable(), "ok")
        self.assertEqual(estado["n"], 3)

    def test_reintentar_agota_intentos(self):
        estado = {"n": 0}

        @reintentar(3)
        def siempre_falla():
            estado["n"] += 1
            raise RuntimeError(f"fallo {estado['n']}")

        with self.assertRaises(RuntimeError) as cm:
            siempre_falla()
        self.assertEqual(str(cm.exception), "fallo 3")
        self.assertEqual(estado["n"], 3)

    def test_reintentar_excepcion_no_listada_se_propaga_ya(self):
        estado = {"n": 0}

        @reintentar(5, (ConnectionError,))
        def f():
            estado["n"] += 1
            raise ValueError("no reintentable")

        with self.assertRaises(ValueError):
            f()
        self.assertEqual(estado["n"], 1)

    def test_reintentar_argumentos_y_nombre(self):
        @reintentar(2)
        def suma(a, b=0):
            return a + b
        self.assertEqual(suma(2, b=3), 5)
        self.assertEqual(suma.__name__, "suma")

    def test_reintentar_parametro_invalido(self):
        with self.assertRaises(ValueError):
            reintentar(0)


class TestDatos(unittest.TestCase):
    def test_agrupar_por(self):
        r = agrupar_por(["pan", "piña", "sal", "pez", "sopa"], lambda s: s[0])
        self.assertEqual(r, {"p": ["pan", "piña", "pez"], "s": ["sal", "sopa"]})
        self.assertEqual(list(r.keys()), ["p", "s"])

    def test_agrupar_por_vacio_y_numeros(self):
        self.assertEqual(agrupar_por([], len), {})
        self.assertEqual(agrupar_por(range(6), lambda n: n % 3),
                         {0: [0, 3], 1: [1, 4], 2: [2, 5]})

    def test_fibonacci_hasta(self):
        g = fibonacci_hasta(20)
        self.assertTrue(inspect.isgenerator(g), "debe ser un generador (yield)")
        self.assertEqual(list(g), [0, 1, 1, 2, 3, 5, 8, 13])

    def test_fibonacci_bordes(self):
        self.assertEqual(list(fibonacci_hasta(0)), [0])
        self.assertEqual(list(fibonacci_hasta(-1)), [])
        self.assertEqual(list(fibonacci_hasta(1)), [0, 1, 1])

    def test_fibonacci_es_perezoso(self):
        g = fibonacci_hasta(10 ** 100)
        primeros = [next(g) for _ in range(10)]
        self.assertEqual(primeros, [0, 1, 1, 2, 3, 5, 8, 13, 21, 34])


if __name__ == "__main__":
    unittest.main()
