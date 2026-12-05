import hashlib
import math
import random
import unittest

from lab04_rendimiento import (BufferCircular, CacheLRUConTTL, HistogramaLog, codificar_campo, codificar_mensaje,
                               codificar_varint, decodificar_mensaje, decodificar_varint, des_zigzag, desenmarcar,
                               enmarcar, indice_busqueda_binaria, ley_de_amdahl, ley_de_little, map_reduce, medir,
                               omision_coordinada, percentil, resumen_latencias, top_k_frecuentes, zigzag)


class TestVarint(unittest.TestCase):
    def test_vectores_conocidos(self):
        self.assertEqual(codificar_varint(0), b"\x00")
        self.assertEqual(codificar_varint(1), b"\x01")
        self.assertEqual(codificar_varint(127), b"\x7f")
        self.assertEqual(codificar_varint(128), b"\x80\x01")
        self.assertEqual(codificar_varint(300), b"\xac\x02")
        self.assertEqual(codificar_varint(16384), b"\x80\x80\x01")
        self.assertEqual(codificar_varint(2 ** 64 - 1), b"\xff" * 9 + b"\x01")

    def test_ida_y_vuelta(self):
        rnd = random.Random(1)
        for _ in range(500):
            n = rnd.getrandbits(rnd.randint(1, 64))
            b = codificar_varint(n)
            self.assertEqual(decodificar_varint(b), (n, len(b)))

    def test_posicion_y_basura_posterior(self):
        datos = b"\xff" + codificar_varint(300) + b"\x99\x99"
        self.assertEqual(decodificar_varint(datos, 1), (300, 3))

    def test_errores(self):
        with self.assertRaises(ValueError):
            codificar_varint(-1)
        for malo in (b"", b"\x80", b"\xff\xff", b"\x80" * 11 + b"\x01"):
            with self.assertRaises(ValueError):
                decodificar_varint(malo)

    def test_longitud_crece_con_el_valor(self):
        self.assertEqual([len(codificar_varint(2 ** (7 * k) - 1)) for k in range(1, 6)], [1, 2, 3, 4, 5])
        self.assertEqual(len(codificar_varint(2 ** 35)), 6)

    def test_zigzag(self):
        self.assertEqual([zigzag(n) for n in (0, -1, 1, -2, 2, -3)], [0, 1, 2, 3, 4, 5])
        self.assertEqual(zigzag(-2 ** 63), 2 ** 64 - 1)
        for n in (0, 1, -1, 12345, -12345, 2 ** 62, -2 ** 63, 2 ** 63 - 1):
            self.assertEqual(des_zigzag(zigzag(n)), n)
        self.assertEqual(len(codificar_varint(zigzag(-1))), 1)       # -1 ocupa 1 byte, no 10


class TestMensajes(unittest.TestCase):
    def test_ejemplo_oficial_de_la_documentacion(self):
        # message Test1 { int32 a = 1; }  con a = 150  ->  08 96 01
        self.assertEqual(codificar_mensaje({1: 150}), bytes.fromhex("089601"))
        # message Test2 { string b = 2; }  con b = "testing"  ->  12 07 74 65 73 74 69 6e 67
        self.assertEqual(codificar_mensaje({2: "testing"}), bytes.fromhex("120774657374696e67"))

    def test_anidado_oficial(self):
        # message Test3 { Test1 c = 3; }  con c.a = 150  ->  1a 03 08 96 01
        self.assertEqual(codificar_mensaje({3: {1: 150}}), bytes.fromhex("1a03089601"))

    def test_orden_por_numero_y_tipos(self):
        m = codificar_mensaje({5: True, 1: b"\x00\x01", 3: "ñ"})
        self.assertEqual(m, bytes.fromhex("0a020001") + bytes.fromhex("1a02c3b1") + bytes.fromhex("2801"))

    def test_repetidos(self):
        m = codificar_mensaje({1: [1, 2, 3], 2: ["a", "b"]})
        self.assertEqual(decodificar_mensaje(m), {1: [1, 2, 3], 2: [b"a", b"b"]})

    def test_decodificar(self):
        m = codificar_mensaje({1: 150, 2: "testing", 3: {1: 7}})
        d = decodificar_mensaje(m)
        self.assertEqual(d[1], [150])
        self.assertEqual(d[2], [b"testing"])
        self.assertEqual(decodificar_mensaje(d[3][0]), {1: [7]})
        self.assertEqual(decodificar_mensaje(b""), {})

    def test_campo_con_numero_grande(self):
        c = codificar_campo(2 ** 20, 1)
        self.assertEqual(decodificar_mensaje(c), {2 ** 20: [1]})

    def test_tipos_no_soportados(self):
        with self.assertRaises(TypeError):
            codificar_campo(1, 1.5)
        with self.assertRaises(TypeError):
            codificar_campo(1, None)
        with self.assertRaises(ValueError):
            codificar_campo(1, -1)

    def test_decodificar_invalido(self):
        for malo in (bytes.fromhex("0a05aa"), bytes.fromhex("0d00000000"), bytes.fromhex("0001"), bytes.fromhex("08")):
            with self.assertRaises(ValueError):
                decodificar_mensaje(malo)

    def test_fuzz_ida_y_vuelta(self):
        rnd = random.Random(7)
        for _ in range(200):
            campos = {}
            for n in rnd.sample(range(1, 200), rnd.randint(0, 6)):
                campos[n] = rnd.choice([rnd.getrandbits(40), bytes(rnd.getrandbits(8) for _ in range(rnd.randint(0, 9)))])
            d = decodificar_mensaje(codificar_mensaje(campos))
            self.assertEqual({k: v[0] for k, v in d.items()}, campos)

    def test_fuzz_no_revienta_con_basura(self):
        rnd = random.Random(8)
        for _ in range(500):
            basura = bytes(rnd.getrandbits(8) for _ in range(rnd.randint(0, 30)))
            try:
                decodificar_mensaje(basura)
            except ValueError:
                pass

    def test_enmarcado(self):
        msgs = [b"hola", b"", b"x" * 300]
        flujo = b"".join(enmarcar(m) for m in msgs)
        self.assertEqual(desenmarcar(flujo), (msgs, b""))

    def test_enmarcado_parcial(self):
        flujo = enmarcar(b"uno") + enmarcar(b"dos-largo")
        for corte in range(len(flujo) + 1):
            m1, resto = desenmarcar(flujo[:corte])
            m2, resto2 = desenmarcar(resto + flujo[corte:])
            self.assertEqual(m1 + m2, [b"uno", b"dos-largo"], corte)
            self.assertEqual(resto2, b"")

    def test_enmarcado_varint_cortado_al_final(self):
        self.assertEqual(desenmarcar(b"\x80"), ([], b"\x80"))


class TestBufferCircular(unittest.TestCase):
    def test_basico(self):
        b = BufferCircular(3)
        self.assertTrue(b.vacio and not b.lleno)
        for x in (1, 2, 3):
            self.assertTrue(b.empujar(x))
        self.assertTrue(b.lleno)
        self.assertFalse(b.empujar(4))
        self.assertEqual(len(b), 3)
        self.assertEqual([b.sacar(), b.sacar()], [1, 2])
        self.assertTrue(b.empujar(4) and b.empujar(5))
        self.assertEqual(b.a_lista(), [3, 4, 5])
        self.assertEqual([b.sacar(), b.sacar(), b.sacar(), b.sacar()], [3, 4, 5, None])

    def test_sobrescribir(self):
        b = BufferCircular(3)
        for x in range(7):
            b.empujar_sobrescribiendo(x)
        self.assertEqual(b.a_lista(), [4, 5, 6])

    def test_no_crece(self):
        b = BufferCircular(4)
        for i in range(1000):
            b.empujar(i)
            b.sacar()
        self.assertEqual(len(b.datos), 4)

    def test_capacidad_invalida_y_uno(self):
        with self.assertRaises(ValueError):
            BufferCircular(0)
        b = BufferCircular(1)
        self.assertTrue(b.empujar("a"))
        self.assertFalse(b.empujar("b"))
        self.assertEqual(b.sacar(), "a")

    def test_contra_modelo(self):
        rnd = random.Random(3)
        b, modelo = BufferCircular(5), []
        for _ in range(2000):
            if rnd.random() < 0.55:
                x = rnd.random()
                ok = b.empujar(x)
                self.assertEqual(ok, len(modelo) < 5)
                if ok:
                    modelo.append(x)
            else:
                self.assertEqual(b.sacar(), modelo.pop(0) if modelo else None)
            self.assertEqual(b.a_lista(), modelo)


class Reloj:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class TestCache(unittest.TestCase):
    def test_lru(self):
        c = CacheLRUConTTL(2, reloj=Reloj())
        c.poner("a", 1)
        c.poner("b", 2)
        self.assertEqual(c.obtener("a"), 1)
        c.poner("c", 3)                         # expulsa b
        self.assertIsNone(c.obtener("b"))
        self.assertEqual((c.obtener("a"), c.obtener("c")), (1, 3))
        self.assertEqual((c.aciertos, c.fallos, c.expulsiones), (3, 1, 1))

    def test_defecto_y_actualizar(self):
        c = CacheLRUConTTL(2, reloj=Reloj())
        self.assertEqual(c.obtener("x", "nada"), "nada")
        c.poner("a", 1)
        c.poner("a", 2)
        self.assertEqual(len(c), 1)
        self.assertEqual(c.obtener("a"), 2)

    def test_ttl(self):
        r = Reloj()
        c = CacheLRUConTTL(5, ttl=10, reloj=r)
        c.poner("a", 1)
        c.poner("b", 2, ttl=3)
        c.poner("c", 3, ttl=None)               # usa el ttl por defecto (10)
        r.t = 2.9
        self.assertEqual(c.obtener("b"), 2)
        r.t = 3.0                               # expira exactamente en t >= expira
        self.assertIsNone(c.obtener("b"))
        self.assertEqual(len(c), 2)
        r.t = 10.0
        self.assertIsNone(c.obtener("a"))
        self.assertEqual((c.aciertos, c.fallos), (1, 2))

    def test_sin_ttl_no_caduca(self):
        r = Reloj()
        c = CacheLRUConTTL(2, reloj=r)
        c.poner("a", 1)
        r.t = 1e9
        self.assertEqual(c.obtener("a"), 1)

    def test_prefiere_expulsar_caducadas(self):
        r = Reloj()
        c = CacheLRUConTTL(3, reloj=r)
        c.poner("viejo-vigente", 1)
        c.poner("caduca", 2, ttl=5)
        c.poner("c", 3)
        r.t = 6
        c.poner("d", 4)                          # sobra uno: debe irse "caduca", no "viejo-vigente"
        self.assertEqual(c.expulsiones, 0)
        self.assertEqual(c.obtener("viejo-vigente"), 1)
        self.assertIsNone(c.obtener("caduca"))

    def test_expiracion_cuenta_como_fallo_no_como_expulsion(self):
        r = Reloj()
        c = CacheLRUConTTL(2, ttl=1, reloj=r)
        c.poner("a", 1)
        r.t = 5
        c.obtener("a")
        self.assertEqual((c.fallos, c.expulsiones, len(c)), (1, 0, 0))

    def test_contra_modelo_sin_ttl(self):
        from collections import OrderedDict
        rnd = random.Random(9)
        c, m = CacheLRUConTTL(4, reloj=Reloj()), OrderedDict()
        for _ in range(3000):
            k = rnd.randint(0, 9)
            if rnd.random() < 0.5:
                c.poner(k, k * 2)
                m.pop(k, None)
                m[k] = k * 2
                if len(m) > 4:
                    m.popitem(last=False)
            else:
                esperado = m.get(k)
                if k in m:
                    m.move_to_end(k)
                self.assertEqual(c.obtener(k), esperado)
        self.assertEqual(list(c.datos), list(m))


class TestPercentiles(unittest.TestCase):
    def test_interpolacion(self):
        self.assertEqual(percentil([1, 2, 3, 4], 0), 1)
        self.assertEqual(percentil([1, 2, 3, 4], 100), 4)
        self.assertAlmostEqual(percentil([1, 2, 3, 4], 50), 2.5)
        self.assertAlmostEqual(percentil([10, 20, 30, 40, 50], 25), 20)
        self.assertAlmostEqual(percentil([15, 20, 35, 40, 50], 40), 29.0)      # valor de manual
        self.assertEqual(percentil([7], 99), 7)
        self.assertEqual(percentil([3, 1, 2], 50), 2)                           # ordena por dentro

    def test_errores(self):
        for d, p in [([], 50), ([1], -1), ([1], 101)]:
            with self.assertRaises(ValueError):
                percentil(d, p)

    def test_monotono(self):
        rnd = random.Random(2)
        d = [rnd.random() for _ in range(101)]
        ps = [percentil(d, p) for p in range(0, 101, 5)]
        self.assertEqual(ps, sorted(ps))

    def test_resumen(self):
        r = resumen_latencias(list(range(1, 101)))
        self.assertEqual((r["n"], r["min"], r["max"]), (100, 1, 100))
        self.assertAlmostEqual(r["media"], 50.5)
        self.assertAlmostEqual(r["p50"], 50.5)
        self.assertAlmostEqual(r["p99"], 99.01)
        with self.assertRaises(ValueError):
            resumen_latencias([])

    def test_la_media_oculta_la_cola(self):
        d = [10] * 99 + [5000]
        r = resumen_latencias(d)
        self.assertLess(r["media"], 70)
        self.assertEqual(r["p50"], 10)
        self.assertGreater(r["p99"], 10)
        self.assertEqual(r["max"], 5000)

    def test_omision_coordinada(self):
        self.assertEqual(omision_coordinada([10, 10], 10), [10, 10])
        self.assertEqual(omision_coordinada([10, 35, 10], 10), [10, 35, 25, 15, 5, 10])
        self.assertEqual(omision_coordinada([], 5), [])
        with self.assertRaises(ValueError):
            omision_coordinada([1], 0)

    def test_omision_coordinada_sube_la_cola(self):
        crudo = [10.0] * 99 + [1000.0]
        corregido = omision_coordinada(crudo, 10.0)
        self.assertGreater(percentil(corregido, 99), percentil(crudo, 99) + 1)
        self.assertGreater(len(corregido), len(crudo))
        self.assertGreater(percentil(corregido, 90), percentil(crudo, 90))

    def test_histograma_error_relativo(self):
        rnd = random.Random(5)
        h = HistogramaLog(0.01)
        datos = [math.exp(rnd.uniform(0, 10)) for _ in range(5000)]
        for d in datos:
            h.registrar(d)
        for q in (0.5, 0.9, 0.99, 0.999):
            exacto = sorted(datos)[max(1, math.ceil(q * len(datos))) - 1]
            aprox = h.cuantil(q)
            self.assertGreaterEqual(aprox, exacto)
            self.assertLessEqual(aprox / exacto, 1.0101)
        self.assertLess(len(h.cubetas), 1200)          # ~ ln(rango)/ln(1.01) -> memoria logaritmica

    def test_histograma_casos(self):
        h = HistogramaLog(0.1)
        with self.assertRaises(ValueError):
            h.cuantil(0.5)
        with self.assertRaises(ValueError):
            h.registrar(0)
        h.registrar(5.0)
        self.assertEqual(h.n, 1)
        self.assertEqual(h.cuantil(0.0), h.cuantil(1.0))
        c = math.floor(math.log(5.0) / math.log(1.1))
        self.assertAlmostEqual(h.cuantil(0.5), 1.1 ** (c + 1))


class TestMedirYLeyes(unittest.TestCase):
    def test_medir_con_reloj_falso(self):
        ticks = iter([0, 1, 10, 13, 20, 26, 30, 40, 50, 51])
        llamadas = []
        r = medir(lambda: llamadas.append(1), repeticiones=5, calentamiento=2, reloj=lambda: next(ticks))
        self.assertEqual(len(llamadas), 7)
        self.assertEqual(r["n"], 5)
        self.assertEqual((r["min"], r["mediana"], r["max"]), (1, 3, 10))

    def test_medir_real(self):
        r = medir(lambda: sum(range(1000)), repeticiones=5)
        self.assertGreater(r["mediana"], 0)
        self.assertLessEqual(r["min"], r["mediana"])
        self.assertLessEqual(r["mediana"], r["max"])
        with self.assertRaises(ValueError):
            medir(lambda: None, repeticiones=0)

    def test_amdahl(self):
        self.assertEqual(ley_de_amdahl(0, 1000), 1.0)
        self.assertAlmostEqual(ley_de_amdahl(1, 8), 8.0)
        self.assertAlmostEqual(ley_de_amdahl(0.9, 10), 1 / (0.1 + 0.09))
        self.assertLess(ley_de_amdahl(0.95, 10 ** 9), 20.0001)       # el limite es 1/(1-p)
        for p, n in [(-0.1, 2), (1.1, 2), (0.5, 0)]:
            with self.assertRaises(ValueError):
                ley_de_amdahl(p, n)

    def test_little(self):
        self.assertEqual(ley_de_little(200, 0.05), 10)


class TestMapReduce(unittest.TestCase):
    DOCS = ["a b a", "b c", "a c c c"]

    def conteo(self, particiones):
        return map_reduce(self.DOCS, lambda d: [(w, 1) for w in d.split()], lambda k, vs: sum(vs), particiones)

    def test_conteo(self):
        self.assertEqual(self.conteo(3), {"a": 3, "b": 2, "c": 4})

    def test_resultado_independiente_de_particiones(self):
        base = self.conteo(1)
        for p in (2, 3, 7, 50):
            self.assertEqual(self.conteo(p), base)

    def test_valores_conservan_orden(self):
        r = map_reduce([1, 2, 3, 4, 5, 6], lambda x: [("par" if x % 2 == 0 else "impar", x)], lambda k, vs: vs, 3)
        self.assertEqual(r, {"par": [2, 4, 6], "impar": [1, 3, 5]})

    def test_orden_de_claves_por_particion_y_estabilidad(self):
        claves = [f"k{i}" for i in range(30)]
        r = map_reduce(claves, lambda k: [(k, 1)], lambda k, vs: sum(vs), 4)
        esperado = {i: [] for i in range(4)}
        for k in claves:
            esperado[int(hashlib.sha256(k.encode()).hexdigest(), 16) % 4].append(k)
        orden = []
        for i in range(4):
            orden += sorted(esperado[i])
        self.assertEqual(list(r), orden)

    def test_vacio_y_errores(self):
        self.assertEqual(map_reduce([], lambda x: [], lambda k, v: v, 2), {})
        with self.assertRaises(ValueError):
            map_reduce([1], lambda x: [(x, 1)], lambda k, v: v, 0)

    def test_claves_no_cadena(self):
        r = map_reduce([1, 2, 3, 4], lambda x: [(x % 2, x)], lambda k, vs: sum(vs), 2)
        self.assertEqual(r, {0: 6, 1: 4})

    def test_indice_invertido(self):
        docs = {1: "gato perro", 2: "perro pez", 3: "gato"}
        r = map_reduce(docs.items(), lambda kv: [(w, kv[0]) for w in kv[1].split()], lambda k, ids: sorted(set(ids)), 2)
        self.assertEqual(r, {"gato": [1, 3], "perro": [1, 2], "pez": [2]})


class TestTopK(unittest.TestCase):
    def test_basico(self):
        self.assertEqual(top_k_frecuentes("abracadabra", 2), [("a", 5), ("b", 2)])

    def test_empate_por_primera_aparicion(self):
        self.assertEqual(top_k_frecuentes(["x", "y", "z", "y", "x", "w"], 3), [("x", 2), ("y", 2), ("z", 1)])

    def test_k_mayor_que_distintos_y_cero(self):
        self.assertEqual(top_k_frecuentes([1, 1, 2], 10), [(1, 2), (2, 1)])
        self.assertEqual(top_k_frecuentes([1, 2], 0), [])
        self.assertEqual(top_k_frecuentes([], 3), [])

    def test_contra_ordenar_todo(self):
        rnd = random.Random(4)
        items = [rnd.randint(0, 20) for _ in range(500)]
        from collections import Counter
        orden = {}
        for x in items:
            orden.setdefault(x, len(orden))
        c = Counter(items)
        esperado = sorted(c.items(), key=lambda kv: (-kv[1], orden[kv[0]]))[:5]
        self.assertEqual(top_k_frecuentes(items, 5), esperado)

    def test_busqueda_binaria(self):
        l = [1, 3, 5, 7, 9]
        self.assertEqual([indice_busqueda_binaria(l, v) for v in (1, 5, 9, 4, 0, 10)], [0, 2, 4, -1, -1, -1])
        self.assertEqual(indice_busqueda_binaria([], 1), -1)


if __name__ == "__main__":
    unittest.main()
