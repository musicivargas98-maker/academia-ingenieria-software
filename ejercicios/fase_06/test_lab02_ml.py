import math
import random
import unittest

from lab02_ml import (RedNeuronal, RegresionLineal, RegresionLogistica, aplicar_estandar, auc_roc,
                      desviacion, division_entrenamiento_prueba, entropia_cruzada, estandarizar, exactitud,
                      gradiente_numerico, knn_predecir, matriz_confusion, matvec, media, mse, pliegues_k,
                      precision_recall_f1, producto_punto, r2, regresion_simple, sigmoide, transponer)


def datos_lineales(n=60, semilla=1, ruido=0.0):
    rnd = random.Random(semilla)
    X = [[rnd.uniform(-2, 2), rnd.uniform(-2, 2)] for _ in range(n)]
    y = [3 * a - 2 * b + 1 + rnd.gauss(0, ruido) for a, b in X]
    return X, y


def datos_separables(n=80, semilla=2):
    rnd = random.Random(semilla)
    X, y = [], []
    for i in range(n):
        c = i % 2
        cx = 2.0 if c else -2.0
        X.append([rnd.gauss(cx, 0.7), rnd.gauss(cx, 0.7)])
        y.append(c)
    return X, y


class TestAlgebra(unittest.TestCase):
    def test_punto_y_matvec(self):
        self.assertEqual(producto_punto([1, 2, 3], [4, 5, 6]), 32)
        self.assertEqual(matvec([[1, 0], [0, 2]], [3, 4]), [3, 8])
        with self.assertRaises(ValueError):
            producto_punto([1], [1, 2])

    def test_transponer(self):
        self.assertEqual(transponer([[1, 2, 3], [4, 5, 6]]), [[1, 4], [2, 5], [3, 6]])
        self.assertEqual(transponer(transponer([[1, 2], [3, 4]])), [[1, 2], [3, 4]])

    def test_media_desviacion(self):
        self.assertEqual(media([1, 2, 3, 4]), 2.5)
        self.assertAlmostEqual(desviacion([2, 4, 4, 4, 5, 5, 7, 9]), 2.0)
        self.assertEqual(desviacion([5, 5, 5]), 0.0)
        with self.assertRaises(ValueError):
            media([])

    def test_estandarizar(self):
        X = [[1, 10, 7], [2, 20, 7], [3, 30, 7]]
        Xz, ms, ds = estandarizar(X)
        self.assertEqual(ms, [2, 20, 7])
        self.assertEqual(ds[2], 1.0)                       # columna constante
        self.assertEqual([f[2] for f in Xz], [0.0, 0.0, 0.0])
        for j in range(2):
            col = [f[j] for f in Xz]
            self.assertAlmostEqual(media(col), 0.0)
            self.assertAlmostEqual(desviacion(col), 1.0)
        self.assertEqual(aplicar_estandar([[2, 20, 7]], ms, ds), [[0.0, 0.0, 0.0]])
        self.assertAlmostEqual(aplicar_estandar([[4, 20, 7]], ms, ds)[0][0], (4 - 2) / ds[0])


class TestRegresion(unittest.TestCase):
    def test_simple_exacta(self):
        a, b = regresion_simple([0, 1, 2, 3], [1, 3, 5, 7])
        self.assertAlmostEqual(a, 2.0)
        self.assertAlmostEqual(b, 1.0)
        with self.assertRaises(ValueError):
            regresion_simple([2, 2, 2], [1, 2, 3])

    def test_simple_con_ruido_minimiza_error(self):
        x = [1, 2, 3, 4, 5]
        y = [2.1, 3.9, 6.2, 7.8, 10.1]
        a, b = regresion_simple(x, y)
        base = mse(y, [a * xi + b for xi in x])
        for da, db in [(0.1, 0), (-0.1, 0), (0, 0.1), (0, -0.1)]:
            self.assertLessEqual(base, mse(y, [(a + da) * xi + b + db for xi in x]))

    def test_mse_r2(self):
        self.assertEqual(mse([1, 2, 3], [1, 2, 3]), 0)
        self.assertAlmostEqual(mse([0, 0], [1, 3]), 5.0)
        self.assertEqual(r2([1, 2, 3], [1, 2, 3]), 1.0)
        self.assertAlmostEqual(r2([1, 2, 3], [2, 2, 2]), 0.0)   # predecir la media
        self.assertLess(r2([1, 2, 3], [3, 2, 1]), 0)
        self.assertEqual(r2([5, 5], [5, 5]), 1.0)
        self.assertEqual(r2([5, 5], [4, 6]), 0.0)

    def test_descenso_recupera_parametros(self):
        X, y = datos_lineales()
        m = RegresionLineal(lr=0.1, epocas=800).ajustar(X, y)
        self.assertAlmostEqual(m.w[0], 3, places=3)
        self.assertAlmostEqual(m.w[1], -2, places=3)
        self.assertAlmostEqual(m.b, 1, places=3)
        self.assertLess(m.historial[-1], 1e-6)

    def test_historial_decrece(self):
        X, y = datos_lineales(ruido=0.3)
        m = RegresionLineal(lr=0.05, epocas=200).ajustar(X, y)
        self.assertEqual(len(m.historial), 200)
        self.assertTrue(all(b <= a + 1e-12 for a, b in zip(m.historial, m.historial[1:])))

    def test_lr_enorme_diverge(self):
        X, y = datos_lineales()
        m = RegresionLineal(lr=5.0, epocas=30).ajustar(X, y)
        self.assertGreater(m.historial[-1], m.historial[0])

    def test_l2_encoge_pesos(self):
        X, y = datos_lineales(ruido=0.2)
        libre = RegresionLineal(lr=0.05, epocas=600).ajustar(X, y)
        reg = RegresionLineal(lr=0.05, epocas=600, l2=1.0).ajustar(X, y)
        self.assertLess(sum(w * w for w in reg.w), sum(w * w for w in libre.w))

    def test_gradiente_coincide_con_el_numerico(self):
        X, y = datos_lineales(n=10, ruido=0.5)
        m = RegresionLineal(lr=1.0, epocas=1, l2=0.3)
        m.w, m.b = [0.5, -0.5], 0.2

        def perdida(p):
            mm = RegresionLineal(); mm.w, mm.b = p[:2], p[2]
            return mse(y, mm.predecir(X)) + 0.3 * (p[0] ** 2 + p[1] ** 2)
        g = gradiente_numerico(perdida, [0.5, -0.5, 0.2])
        # una epoca desde w=0 no sirve; reproducimos el paso a mano desde ese punto:
        m2 = RegresionLineal(lr=1.0, epocas=0)
        m2.w, m2.b = [0.5, -0.5], 0.2
        n = len(X)
        err = [p - t for p, t in zip(m2.predecir(X), y)]
        gw = [2 / n * sum(e * f[j] for e, f in zip(err, X)) + 2 * 0.3 * m2.w[j] for j in range(2)]
        gb = 2 / n * sum(err)
        for a, b in zip(g, gw + [gb]):
            self.assertAlmostEqual(a, b, places=4)


class TestClasificacion(unittest.TestCase):
    def test_sigmoide(self):
        self.assertEqual(sigmoide(0), 0.5)
        self.assertAlmostEqual(sigmoide(2) + sigmoide(-2), 1.0)
        self.assertEqual(sigmoide(1000), 1.0)
        self.assertEqual(sigmoide(-1000), 0.0)
        self.assertAlmostEqual(sigmoide(math.log(3)), 0.75)

    def test_entropia(self):
        self.assertAlmostEqual(entropia_cruzada([1], [0.5]), math.log(2))
        self.assertAlmostEqual(entropia_cruzada([1, 0], [1.0, 0.0]), 0.0, places=9)
        self.assertTrue(math.isfinite(entropia_cruzada([1], [0.0])))
        self.assertGreater(entropia_cruzada([1], [0.1]), entropia_cruzada([1], [0.9]))

    def test_logistica_separa(self):
        X, y = datos_separables()
        m = RegresionLogistica(lr=0.5, epocas=300).ajustar(X, y)
        self.assertGreaterEqual(exactitud(y, m.predecir(X)), 0.95)
        self.assertLess(m.historial[-1], m.historial[0])
        self.assertTrue(all(0 <= p <= 1 for p in m.predecir_proba(X)))

    def test_logistica_umbral(self):
        X, y = datos_separables()
        m = RegresionLogistica().ajustar(X, y)
        self.assertGreaterEqual(sum(m.predecir(X, 0.1)), sum(m.predecir(X, 0.9)))

    def test_logistica_generaliza(self):
        X, y = datos_separables(200, semilla=7)
        Xe, ye, Xp, yp = division_entrenamiento_prueba(X, y, 0.25, random.Random(3))
        m = RegresionLogistica().ajustar(Xe, ye)
        self.assertGreaterEqual(exactitud(yp, m.predecir(Xp)), 0.9)

    def test_knn(self):
        Xe = [[0, 0], [0, 1], [5, 5], [5, 6]]
        ye = ["a", "a", "b", "b"]
        self.assertEqual(knn_predecir(Xe, ye, [[0.2, 0.2], [5, 5.5]], k=3), ["a", "b"])
        self.assertEqual(knn_predecir(Xe, ye, [[1, 1]], k=1), ["a"])

    def test_knn_empate_gana_el_mas_cercano(self):
        Xe = [[0], [10]]
        self.assertEqual(knn_predecir(Xe, ["x", "y"], [[7]], k=2), ["y"])
        self.assertEqual(knn_predecir(Xe, ["x", "y"], [[2]], k=2), ["x"])

    def test_knn_distancias_iguales_por_indice(self):
        self.assertEqual(knn_predecir([[1], [-1]], ["p", "q"], [[0]], k=1), ["p"])


class TestMetricas(unittest.TestCase):
    Y = [1, 1, 1, 0, 0, 0, 0, 1]
    P = [1, 0, 1, 0, 1, 0, 0, 0]

    def test_confusion(self):
        self.assertEqual(matriz_confusion(self.Y, self.P), (3, 1, 2, 2))   # tn, fp, fn, tp

    def test_exactitud_prf(self):
        self.assertAlmostEqual(exactitud(self.Y, self.P), 5 / 8)
        p, r, f = precision_recall_f1(self.Y, self.P)
        self.assertAlmostEqual(p, 2 / 3)
        self.assertAlmostEqual(r, 2 / 4)
        self.assertAlmostEqual(f, 2 * (2 / 3) * 0.5 / (2 / 3 + 0.5))

    def test_division_por_cero(self):
        self.assertEqual(precision_recall_f1([0, 0], [0, 0]), (0.0, 0.0, 0.0))
        self.assertEqual(precision_recall_f1([1, 1], [0, 0]), (0.0, 0.0, 0.0))

    def test_accuracy_miente_con_desbalance(self):
        y = [0] * 95 + [1] * 5
        pred = [0] * 100
        self.assertEqual(exactitud(y, pred), 0.95)
        self.assertEqual(precision_recall_f1(y, pred)[1], 0.0)

    def test_auc(self):
        self.assertEqual(auc_roc([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]), 1.0)
        self.assertEqual(auc_roc([0, 0, 1, 1], [0.9, 0.8, 0.2, 0.1]), 0.0)
        self.assertEqual(auc_roc([0, 1], [0.5, 0.5]), 0.5)
        self.assertAlmostEqual(auc_roc([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8]), 0.75)
        with self.assertRaises(ValueError):
            auc_roc([1, 1], [0.1, 0.2])

    def test_auc_invariante_a_transformacion_monotona(self):
        rnd = random.Random(5)
        y = [rnd.randint(0, 1) for _ in range(40)]
        s = [rnd.random() for _ in range(40)]
        self.assertAlmostEqual(auc_roc(y, s), auc_roc(y, [math.exp(5 * v) for v in s]))

    def test_division(self):
        X = [[i] for i in range(10)]
        y = list(range(10))
        a = division_entrenamiento_prueba(X, y, 0.3, random.Random(1))
        b = division_entrenamiento_prueba(X, y, 0.3, random.Random(1))
        self.assertEqual(a, b)
        Xe, ye, Xp, yp = a
        self.assertEqual((len(Xe), len(Xp)), (7, 3))
        self.assertEqual(sorted(ye + yp), y)
        self.assertEqual([f[0] for f in Xe], ye)
        for p in (0, 1, -0.1):
            with self.assertRaises(ValueError):
                division_entrenamiento_prueba(X, y, p, random.Random(1))

    def test_pliegues(self):
        pl = pliegues_k(10, 3)
        self.assertEqual([len(v) for _, v in pl], [4, 3, 3])
        self.assertEqual(pl[0][1], [0, 1, 2, 3])
        self.assertEqual(pl[1][0], [0, 1, 2, 3, 7, 8, 9])
        for ent, val in pl:
            self.assertFalse(set(ent) & set(val))
            self.assertEqual(sorted(ent + val), list(range(10)))
        self.assertEqual(sorted(i for _, v in pl for i in v), list(range(10)))
        for k in (1, 11, 0):
            with self.assertRaises(ValueError):
                pliegues_k(10, k)
        self.assertEqual(len(pliegues_k(5, 5)), 5)


class TestRedNeuronal(unittest.TestCase):
    XOR_X = [[0, 0], [0, 1], [1, 0], [1, 1]]
    XOR_Y = [0, 1, 1, 0]

    def test_modelo_lineal_no_resuelve_xor(self):
        m = RegresionLogistica(lr=0.5, epocas=2000).ajustar(self.XOR_X, self.XOR_Y)
        self.assertLess(exactitud(self.XOR_Y, m.predecir(self.XOR_X)), 1.0)

    def test_red_resuelve_xor(self):
        r = RedNeuronal(2, 4, lr=0.8, semilla=1).ajustar(self.XOR_X, self.XOR_Y, 4000)
        self.assertEqual(r.predecir(self.XOR_X), self.XOR_Y)
        self.assertLess(r.historial[-1], 0.05)
        self.assertEqual(len(r.historial), 4000)

    def test_reproducible_por_semilla(self):
        a = RedNeuronal(2, 3, semilla=7)
        b = RedNeuronal(2, 3, semilla=7)
        c = RedNeuronal(2, 3, semilla=8)
        self.assertEqual((a.W1, a.W2), (b.W1, b.W2))
        self.assertNotEqual(a.W1, c.W1)
        self.assertEqual(a.b1, [0.0] * 3)
        self.assertEqual(a.b2, 0.0)
        rnd = random.Random(7)
        self.assertEqual(a.W1[0][0], rnd.uniform(-1, 1))   # orden de sorteo documentado

    def test_retropropagacion_igual_a_gradiente_numerico(self):
        """El test mas importante: un paso con lr=1 mueve cada peso exactamente su gradiente."""
        X = [[0.5, -1.0], [1.5, 0.3], [-0.7, 0.8]]
        y = [1, 0, 1]
        red = RedNeuronal(2, 3, lr=1.0, semilla=4)
        ant = ([list(f) for f in red.W1], list(red.b1), list(red.W2), red.b2)

        def perdida(p):
            r = RedNeuronal(2, 3)
            r.W1 = [p[0:2], p[2:4], p[4:6]]
            r.b1, r.W2, r.b2 = p[6:9], p[9:12], p[12]
            return entropia_cruzada(y, r.predecir_proba(X))
        plano = [w for f in ant[0] for w in f] + ant[1] + ant[2] + [ant[3]]
        g = gradiente_numerico(perdida, plano)
        red.ajustar(X, y, epocas=1)
        nuevo = [w for f in red.W1 for w in f] + red.b1 + red.W2 + [red.b2]
        for gi, a, n in zip(g, plano, nuevo):
            self.assertAlmostEqual(a - n, gi, places=5)

    def test_perdida_baja(self):
        X, y = datos_separables(40)
        r = RedNeuronal(2, 3, lr=0.3, semilla=2).ajustar(X, y, 300)
        self.assertLess(r.historial[-1], r.historial[0])
        self.assertGreaterEqual(exactitud(y, r.predecir(X)), 0.95)

    def test_gradiente_numerico(self):
        g = gradiente_numerico(lambda v: v[0] ** 2 + 3 * v[0] * v[1] + math.sin(v[1]), [2.0, 1.0])
        self.assertAlmostEqual(g[0], 2 * 2 + 3 * 1, places=5)
        self.assertAlmostEqual(g[1], 3 * 2 + math.cos(1), places=5)
        self.assertEqual(gradiente_numerico(lambda v: 5.0, [1.0, 2.0, 3.0]), [0.0, 0.0, 0.0])


class TestFugaDeDatos(unittest.TestCase):
    def test_estandarizar_con_estadisticas_de_entrenamiento(self):
        Xe = [[1.0], [2.0], [3.0]]
        Xp = [[100.0]]
        _, ms, ds = estandarizar(Xe)
        z = aplicar_estandar(Xp, ms, ds)[0][0]
        self.assertAlmostEqual(z, (100 - 2) / ds[0])
        self.assertGreater(z, 50)       # si se reestandarizara solo la prueba valdria 0


if __name__ == "__main__":
    unittest.main()
