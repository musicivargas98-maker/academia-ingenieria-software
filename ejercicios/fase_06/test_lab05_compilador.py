import copy
import random
import unittest

from lab05_compilador import (ErrorCompilacion, ErrorEjecucion, ErrorLexico, ErrorSintactico, LimiteExcedido,
                              Token, aplicar, compilar, correr, diff, diff_con_claves, ejecutar, lexer, parsear,
                              plegar_constantes)


def tipos(fuente):
    return [(t.tipo, t.valor) for t in lexer(fuente)]


class TestLexer(unittest.TestCase):
    def test_basico(self):
        self.assertEqual(tipos("let x = 12;"), [("kw", "let"), ("id", "x"), ("op", "="), ("num", 12), ("op", ";"), ("fin", None)])

    def test_numeros(self):
        t = tipos("3 3.25 007")
        self.assertEqual([v for _, v in t[:3]], [3, 3.25, 7])
        self.assertIsInstance(t[0][1], int)
        self.assertIsInstance(t[1][1], float)

    def test_numeros_mal_formados(self):
        for malo in ("3.", "3.x", "5. + 1"):
            with self.assertRaises(ErrorLexico):
                lexer(malo)

    def test_operadores_largos_primero(self):
        self.assertEqual([v for _, v in tipos("a<=b==c!=d&&e||f**g")[:-1]],
                         ["a", "<=", "b", "==", "c", "!=", "d", "&&", "e", "||", "f", "**", "g"])
        self.assertEqual([v for _, v in tipos("a<b>c=d!e")[:-1]], ["a", "<", "b", ">", "c", "=", "d", "!", "e"])

    def test_comentarios_y_lineas(self):
        t = lexer("a # comentario con $@ raros\nb\n\nc")
        self.assertEqual([(x.valor, x.linea) for x in t[:-1]], [("a", 1), ("b", 2), ("c", 4)])
        self.assertEqual(t[-1], Token("fin", None, 4))

    def test_palabras_clave_vs_identificadores(self):
        t = tipos("if iffy true _x1 fn1")
        self.assertEqual([x for x, _ in t[:-1]], ["kw", "id", "kw", "id", "id"])

    def test_errores_con_linea(self):
        for malo, linea in [("a @ b", 1), ("x\n\n$", 3), ("a & b", 1), ("a | b", 1)]:
            with self.assertRaises(ErrorLexico) as cm:
                lexer(malo)
            self.assertIn(f"linea {linea}", str(cm.exception))

    def test_vacio(self):
        self.assertEqual(tipos(""), [("fin", None)])
        self.assertEqual(tipos("  # nada"), [("fin", None)])


class TestParser(unittest.TestCase):
    def e(self, src):
        return parsear(src + ";")[0][1]

    def test_precedencia(self):
        self.assertEqual(self.e("1 + 2 * 3"), ("bin", "+", ("num", 1), ("bin", "*", ("num", 2), ("num", 3))))
        self.assertEqual(self.e("(1 + 2) * 3"), ("bin", "*", ("bin", "+", ("num", 1), ("num", 2)), ("num", 3)))

    def test_asociatividad_izquierda(self):
        self.assertEqual(self.e("10 - 3 - 2"), ("bin", "-", ("bin", "-", ("num", 10), ("num", 3)), ("num", 2)))
        self.assertEqual(self.e("8 / 4 / 2"), ("bin", "/", ("bin", "/", ("num", 8), ("num", 4)), ("num", 2)))

    def test_potencia_asocia_a_la_derecha_y_gana_al_unario(self):
        self.assertEqual(self.e("2 ** 3 ** 2"), ("bin", "**", ("num", 2), ("bin", "**", ("num", 3), ("num", 2))))
        self.assertEqual(self.e("-2 ** 2"), ("un", "-", ("bin", "**", ("num", 2), ("num", 2))))
        self.assertEqual(self.e("2 ** -1"), ("bin", "**", ("num", 2), ("un", "-", ("num", 1))))

    def test_logicos_y_comparaciones(self):
        self.assertEqual(self.e("a || b && c"), ("bin", "||", ("var", "a"), ("bin", "&&", ("var", "b"), ("var", "c"))))
        self.assertEqual(self.e("a < b == c < d")[0:2], ("bin", "=="))
        self.assertEqual(self.e("!a && b"), ("bin", "&&", ("un", "!", ("var", "a")), ("var", "b")))
        self.assertEqual(self.e("1 + 2 < 4"), ("bin", "<", ("bin", "+", ("num", 1), ("num", 2)), ("num", 4)))

    def test_unarios_anidados(self):
        self.assertEqual(self.e("- - 3"), ("un", "-", ("un", "-", ("num", 3))))
        self.assertEqual(self.e("!!x"), ("un", "!", ("un", "!", ("var", "x"))))
        self.assertEqual(self.e("2 * -3"), ("bin", "*", ("num", 2), ("un", "-", ("num", 3))))

    def test_llamadas(self):
        self.assertEqual(self.e("f()"), ("llamada", "f", []))
        self.assertEqual(self.e("f(1, g(2) + 3)"), ("llamada", "f", [("num", 1), ("bin", "+", ("llamada", "g", [("num", 2)]), ("num", 3))]))

    def test_booleanos_son_numeros(self):
        self.assertEqual(self.e("true + false"), ("bin", "+", ("num", 1), ("num", 0)))

    def test_sentencias(self):
        p = parsear("let x = 1; x = x + 1; fn f(a, b) { return a; } return;")
        self.assertEqual([s[0] for s in p], ["let", "asig", "fn", "return"])
        self.assertEqual(p[2], ("fn", "f", ["a", "b"], [("return", ("var", "a"))]))
        self.assertEqual(p[3], ("return", ("num", 0)))

    def test_if_else_if(self):
        p = parsear("if (a) { x; } else if (b) { y; } else { z; }")[0]
        self.assertEqual(p[0], "if")
        self.assertEqual(p[3][0][0], "if")                 # el else contiene otro if
        self.assertEqual(p[3][0][3], [("expr", ("var", "z"))])

    def test_errores_sintacticos(self):
        for malo, parte in [("let = 3;", "id"), ("1 +;", "no se esperaba"), ("(1 + 2;", "')'"), ("x = 1", "';'"),
                            ("if (1) { x;", "falta"), ("fn (a) {}", "id"), ("f(1,);", "no se esperaba"), ("}", "no se esperaba")]:
            with self.assertRaises(ErrorSintactico, msg=malo) as cm:
                parsear(malo)
            self.assertIn(parte, str(cm.exception), malo)

    def test_error_con_numero_de_linea(self):
        with self.assertRaises(ErrorSintactico) as cm:
            parsear("let a = 1;\nlet b = ;\n")
        self.assertIn("linea 2", str(cm.exception))

    def test_vacio(self):
        self.assertEqual(parsear(""), [])


class TestOptimizador(unittest.TestCase):
    def test_pliega_expresiones(self):
        self.assertEqual(plegar_constantes(parsear("1 + 2 * 3;")), [("expr", ("num", 7))])
        self.assertEqual(plegar_constantes(parsear("-(2 ** 3);")), [("expr", ("num", -8))])
        self.assertEqual(plegar_constantes(parsear("!0 && 1 < 2;")), [("expr", ("num", 1))])
        self.assertEqual(plegar_constantes(parsear("7 / 2;")), [("expr", ("num", 3.5))])
        self.assertEqual(plegar_constantes(parsear("8 / 2;")), [("expr", ("num", 4))])
        self.assertIsInstance(plegar_constantes(parsear("8 / 2;"))[0][1][1], int)

    def test_pliega_parcialmente(self):
        self.assertEqual(plegar_constantes(parsear("x + 2 * 3;")), [("expr", ("bin", "+", ("var", "x"), ("num", 6)))])
        self.assertEqual(plegar_constantes(parsear("(1 + 2) * x;")), [("expr", ("bin", "*", ("num", 3), ("var", "x")))])

    def test_pliega_en_todos_los_contextos(self):
        p = plegar_constantes(parsear("fn f(a) { while (1 + 1 > a) { a = a + 2 * 2; } return 3 * 3; } print(f(1 + 1));"))
        self.assertEqual(p[0][3][0][1], ("bin", ">", ("num", 2), ("var", "a")))
        self.assertEqual(p[0][3][0][2][0], ("asig", "a", ("bin", "+", ("var", "a"), ("num", 4))))
        self.assertEqual(p[0][3][1], ("return", ("num", 9)))
        self.assertEqual(p[1], ("expr", ("llamada", "print", [("llamada", "f", [("num", 2)])])))

    def test_no_pliega_lo_que_falla(self):
        for src in ("1 / 0;", "5 % 0;", "0 ** -1;", "2 ** 100000;"):
            arbol = plegar_constantes(parsear(src))
            self.assertEqual(arbol[0][1][0], "bin", src)
        self.assertEqual(plegar_constantes(parsear("(-8) ** 0.5;"))[0][1][0], "bin")

    def test_no_modifica_la_entrada(self):
        a = parsear("1 + 2;")
        copia = copy.deepcopy(a)
        plegar_constantes(a)
        self.assertEqual(a, copia)

    def test_bytecode_optimizado_es_mas_corto(self):
        sin = compilar("print(2 * 3 + 4);").codigo
        con = compilar("print(2 * 3 + 4);", optimizar=True).codigo
        self.assertEqual(con, [("PUSH", 10), ("CALL", ("print", 1)), ("POP", None)])
        self.assertGreater(len(sin), len(con))


class TestCompilador(unittest.TestCase):
    def test_bytecode_exacto(self):
        self.assertEqual(compilar("1 + 2 * 3;").codigo,
                         [("PUSH", 1), ("PUSH", 2), ("PUSH", 3), ("MUL", None), ("ADD", None), ("POP", None)])
        self.assertEqual(compilar("let x = -4; x = !x;").codigo,
                         [("PUSH", 4), ("NEG", None), ("DEF", "x"), ("LOAD", "x"), ("NOT", None), ("SET", "x")])

    def test_if_while_saltos(self):
        c = compilar("if (a) { b; } else { c; }").codigo
        self.assertEqual(c, [("LOAD", "a"), ("JZ", 5), ("LOAD", "b"), ("POP", None), ("JMP", 7), ("LOAD", "c"), ("POP", None)])
        w = compilar("while (a) { b; }").codigo
        self.assertEqual(w, [("LOAD", "a"), ("JZ", 5), ("LOAD", "b"), ("POP", None), ("JMP", 0)])
        self.assertEqual(compilar("if (a) { b; }").codigo, [("LOAD", "a"), ("JZ", 4), ("LOAD", "b"), ("POP", None)])

    def test_saltos_validos(self):
        src = "let i = 0; while (i < 3 && !(i == 5 || i == 9)) { if (i % 2 == 0) { i = i + 1; } else { i = i + 1; } }"
        c = compilar(src).codigo
        for op, arg in c:
            if op in ("JMP", "JZ", "JNZ"):
                self.assertTrue(0 <= arg <= len(c), (op, arg))

    def test_funciones(self):
        p = compilar("fn f(a) { return a + 1; } print(f(2));")
        self.assertEqual(p.funciones["f"], (["a"], [("LOAD", "a"), ("PUSH", 1), ("ADD", None), ("RET", None), ("PUSH", 0), ("RET", None)]))
        self.assertEqual(p.codigo, [("PUSH", 2), ("CALL", ("f", 1)), ("CALL", ("print", 1)), ("POP", None)])

    def test_errores_de_compilacion(self):
        for malo in ("return 1;", "fn f() { fn g() {} }", "fn f() {} fn f() {}", "fn print() {}", "fn f(a, a) {}"):
            with self.assertRaises(ErrorCompilacion, msg=malo):
                compilar(malo)


class TestEjecucion(unittest.TestCase):
    def test_aritmetica(self):
        self.assertEqual(correr("print(1 + 2 * 3); print((1 + 2) * 3); print(10 - 3 - 2); print(7 % 4); print(2 ** 10);"), [7, 9, 5, 3, 1024])
        self.assertEqual(correr("print(-2 ** 2); print(2 ** 3 ** 2); print(7 / 2); print(8 / 2);"), [-4, 512, 3.5, 4])
        self.assertIsInstance(correr("print(8 / 2);")[0], int)

    def test_comparaciones_y_logica(self):
        self.assertEqual(correr("print(1 < 2); print(2 <= 1); print(3 == 3); print(3 != 3); print(!0); print(!5); print(true + true);"),
                         [1, 0, 1, 0, 1, 0, 2])
        self.assertEqual(correr("print(5 && 7); print(0 && 7); print(0 || 3); print(0 || 0);"), [1, 0, 1, 0])

    def test_cortocircuito(self):
        src = "fn ruido(x) { print(x); return 1; } print(0 && ruido(1)); print(1 || ruido(2)); print(1 && ruido(3)); print(0 || ruido(4));"
        self.assertEqual(correr(src), [0, 1, 3, 1, 4, 1])

    def test_variables_y_asignacion(self):
        self.assertEqual(correr("let x = 1; x = x + 41; print(x);"), [42])
        self.assertEqual(correr("let a = 2; let b = a * a; a = 5; print(a + b);"), [9])

    def test_if_while(self):
        self.assertEqual(correr("let s = 0; let i = 1; while (i <= 10) { s = s + i; i = i + 1; } print(s);"), [55])
        self.assertEqual(correr("let x = 5; if (x > 3) { print(1); } else { print(2); } if (x > 9) { print(3); } else if (x > 4) { print(4); } else { print(5); }"), [1, 4])

    def test_funciones_y_recursion(self):
        src = "fn fact(n) { if (n <= 1) { return 1; } return n * fact(n - 1); } print(fact(10));"
        self.assertEqual(correr(src), [3628800])
        fib = "fn fib(n) { if (n < 2) { return n; } return fib(n - 1) + fib(n - 2); } print(fib(15));"
        self.assertEqual(correr(fib), [610])
        self.assertEqual(correr("fn f() { } print(f());"), [0])
        self.assertEqual(correr("fn g(a, b) { return a - b; } print(g(10, 3));"), [7])

    def test_ambito(self):
        src = "let x = 1; fn f() { let x = 2; return x; } fn g() { x = 99; return 0; } print(f()); print(x); g(); print(x);"
        self.assertEqual(correr(src), [2, 1, 99])
        self.assertEqual(correr("let y = 7; fn f() { return y; } print(f());"), [7])      # lee globales
        self.assertEqual(correr("fn f(a) { a = a + 1; return a; } let a = 10; print(f(1)); print(a);"), [2, 10])

    def test_funcion_usada_antes_de_definirse_dentro_de_otra(self):
        self.assertEqual(correr("fn a() { return b(); } fn b() { return 5; } print(a());"), [5])

    def test_errores_de_ejecucion(self):
        casos = [("print(x);", "x"), ("x = 1;", "x"), ("print(1 / 0);", "division"), ("print(1 % 0);", "division"),
                 ("f();", "f"), ("fn f(a) {} f();", "espera 1"), ("print(1, 2);", "print"), ("print((-8) ** 0.5);", "invalida"),
                 ("print(10.0 ** 400);", "desbordamiento")]
        for src, parte in casos:
            with self.assertRaises(ErrorEjecucion, msg=src) as cm:
                correr(src)
            self.assertIn(parte, str(cm.exception), src)

    def test_los_errores_no_se_ocultan_por_optimizar(self):
        with self.assertRaises(ErrorEjecucion):
            ejecutar(compilar("print(1 / 0);", optimizar=True))

    def test_limite_de_pasos(self):
        with self.assertRaises(LimiteExcedido):
            correr("while (1) { }", max_pasos=1000)
        self.assertEqual(correr("let i = 0; while (i < 100) { i = i + 1; } print(i);", max_pasos=100000), [100])

    def test_recursion_infinita(self):
        with self.assertRaises(ErrorEjecucion) as cm:
            correr("fn f() { return f(); } f();")
        self.assertIn("pila", str(cm.exception))
        self.assertEqual(correr("fn c(n) { if (n == 0) { return 0; } return 1 + c(n - 1); } print(c(150));"), [150])

    def test_acepta_texto_y_programa(self):
        self.assertEqual(ejecutar("print(1);"), [1])
        self.assertEqual(ejecutar(compilar("print(1);")), [1])

    def test_optimizar_no_cambia_el_resultado(self):
        programas = [
            "print(2 ** 3 ** 2 + -2 ** 2);", "let x = 3; print(x * (2 + 2) - 1 / 2);",
            "fn f(n) { if (n < 2) { return 1; } return n * f(n - 1); } print(f(5) + 2 * 3);",
            "let i = 0; while (i < 3 + 2) { print(i * 2 * 2); i = i + 1; }",
            "print(1 < 2 && 3 > 4 || !0);", "print(10 % 4 + 7 % 3 * 2);",
        ]
        for p in programas:
            self.assertEqual(ejecutar(compilar(p)), ejecutar(compilar(p, optimizar=True)), p)

    def test_fuzz_expresiones_contra_python(self):
        rnd = random.Random(11)

        def gen(prof):
            if prof == 0 or rnd.random() < 0.25:
                return str(rnd.randint(0, 9))
            op = rnd.choice(["+", "-", "*", "%"])
            return f"({gen(prof - 1)} {op} {gen(prof - 1)})"
        for _ in range(300):
            e = gen(4)
            try:
                esperado = eval(e)
            except ZeroDivisionError:
                with self.assertRaises(ErrorEjecucion):
                    correr(f"print({e});")
                continue
            self.assertEqual(correr(f"print({e});"), [esperado], e)
            self.assertEqual(ejecutar(compilar(f"print({e});", optimizar=True)), [esperado], e)


# ------------------------------------------------------------------ DOM virtual
def el(tag, attrs=None, *hijos):
    return (tag, dict(attrs or {}), list(hijos))


class TestDomVirtual(unittest.TestCase):
    def test_iguales_sin_parches(self):
        a = el("div", {"id": "x"}, "hola", el("b", {}, "n"))
        self.assertEqual(diff(a, copy.deepcopy(a)), [])

    def test_texto(self):
        self.assertEqual(diff("a", "b"), [("reemplazar", (), "b")])
        self.assertEqual(diff(el("p", {}, "a"), el("p", {}, "b")), [("reemplazar", (0,), "b")])
        self.assertEqual(diff(el("p", {}, "a"), el("p", {}, el("b"))), [("reemplazar", (0,), el("b"))])

    def test_etiqueta_distinta_no_baja(self):
        v, n = el("div", {"a": 1}, "x"), el("span", {"a": 2}, "y")
        self.assertEqual(diff(v, n), [("reemplazar", (), n)])

    def test_atributos_orden(self):
        v = el("a", {"href": "1", "x": "1", "viejo": "1"})
        n = el("a", {"href": "2", "x": "1", "nuevo": "1", "b": "0"})
        self.assertEqual(diff(v, n), [("poner_attr", (), "b", "0"), ("poner_attr", (), "href", "2"),
                                      ("poner_attr", (), "nuevo", "1"), ("quitar_attr", (), "viejo")])

    def test_hijos_insertar_y_eliminar(self):
        v = el("ul", {}, "a")
        n = el("ul", {}, "a", "b", "c")
        self.assertEqual(diff(v, n), [("insertar", (), "b"), ("insertar", (), "c")])
        v2 = el("ul", {}, "a", "b", "c", "d")
        self.assertEqual(diff(v2, el("ul", {}, "a")), [("eliminar", (), 3), ("eliminar", (), 2), ("eliminar", (), 1)])

    def test_rutas_profundas(self):
        v = el("div", {}, el("p", {}, el("b", {"x": 1}, "t")))
        n = el("div", {}, el("p", {}, el("b", {"x": 2}, "t")))
        self.assertEqual(diff(v, n), [("poner_attr", (0, 0), "x", 2)])

    def test_aplicar_no_muta_y_copia_parches(self):
        v = el("ul", {}, "a")
        n = el("ul", {"k": 1}, "a", el("li", {}, "z"))
        v0 = copy.deepcopy(v)
        res = aplicar(v, diff(v, n))
        self.assertEqual(v, v0)
        self.assertEqual(res, n)
        res[2][1][2].append("sucio")                        # mutar el resultado no debe tocar n ni los parches
        self.assertEqual(n, el("ul", {"k": 1}, "a", el("li", {}, "z")))

    def test_reemplazo_de_raiz(self):
        self.assertEqual(aplicar("a", diff("a", el("p"))), el("p"))

    def test_ruta_invalida(self):
        with self.assertRaises(ValueError):
            aplicar(el("p"), [("reemplazar", (3, 1), "x")])
        with self.assertRaises(ValueError):
            aplicar(el("p"), [("quitar_attr", (), "no-existe")])
        with self.assertRaises(ValueError):
            aplicar(el("p"), [("magia", ())])

    def test_propiedad_aplicar_diff_da_el_nuevo(self):
        rnd = random.Random(21)

        def arbol(prof):
            if prof == 0 or rnd.random() < 0.3:
                return rnd.choice(["a", "b", "c"])
            return (rnd.choice(["div", "p", "span"]), {rnd.choice("xyz"): rnd.randint(0, 2) for _ in range(rnd.randint(0, 3))},
                    [arbol(prof - 1) for _ in range(rnd.randint(0, 4))])
        for _ in range(500):
            a, b = arbol(3), arbol(3)
            self.assertEqual(aplicar(a, diff(a, b)), b)
            self.assertEqual(diff(a, a), [])

    def test_los_parches_son_minimos_en_un_cambio_simple(self):
        v = el("div", {}, *[el("p", {}, f"fila {i}") for i in range(100)])
        n = el("div", {}, *[el("p", {}, f"fila {i}" if i != 57 else "CAMBIO") for i in range(100)])
        self.assertEqual(diff(v, n), [("reemplazar", (57, 0), "CAMBIO")])


class TestClaves(unittest.TestCase):
    def test_sin_cambios(self):
        l = [("a", 1), ("b", 2)]
        self.assertEqual(diff_con_claves(l, l), ([], [], [], []))

    def test_insertar_eliminar_actualizar(self):
        v = [("a", 1), ("b", 2), ("c", 3)]
        n = [("a", 1), ("c", 30), ("d", 4)]
        self.assertEqual(diff_con_claves(v, n), (["b"], [], ["d"], ["c"]))

    def test_mover_el_ultimo_al_principio(self):
        v = [("a", 1), ("b", 2), ("c", 3), ("d", 4)]
        n = [("d", 4), ("a", 1), ("b", 2), ("c", 3)]
        self.assertEqual(diff_con_claves(v, n), ([], ["d"], [], []))      # solo UNO se mueve, no cuatro

    def test_invertir(self):
        v = [(k, k) for k in "abcd"]
        n = list(reversed(v))
        e, m, i, a = diff_con_claves(v, n)
        self.assertEqual(len(m), 3)                                        # subsecuencia creciente maxima = 1

    def test_intercambio(self):
        v = [(k, k) for k in "abc"]
        n = [("c", "c"), ("b", "b"), ("a", "a")]
        self.assertEqual(len(diff_con_claves(v, n)[1]), 2)

    def test_claves_repetidas(self):
        with self.assertRaises(ValueError):
            diff_con_claves([("a", 1), ("a", 2)], [])
        with self.assertRaises(ValueError):
            diff_con_claves([], [("a", 1), ("a", 2)])

    def test_vacios(self):
        self.assertEqual(diff_con_claves([], []), ([], [], [], []))
        self.assertEqual(diff_con_claves([], [("a", 1)]), ([], [], ["a"], []))
        self.assertEqual(diff_con_claves([("a", 1)], []), (["a"], [], [], []))

    def test_los_que_no_se_mueven_forman_una_subsecuencia_creciente(self):
        rnd = random.Random(5)
        for _ in range(200):
            claves = list(range(8))
            v = [(k, 0) for k in rnd.sample(claves, rnd.randint(0, 8))]
            n = [(k, 0) for k in rnd.sample(claves, rnd.randint(0, 8))]
            e, m, i, a = diff_con_claves(v, n)
            pos_v = {k: j for j, (k, _) in enumerate(v)}
            quietos = [pos_v[k] for k, _ in n if k in pos_v and k not in m]
            self.assertEqual(quietos, sorted(quietos))
            comunes = [k for k, _ in n if k in pos_v]
            # optimalidad: ninguna subsecuencia creciente mas larga que la elegida
            mejor = 0
            seq = [pos_v[k] for k in comunes]
            dp = [1] * len(seq)
            for x in range(len(seq)):
                for y in range(x):
                    if seq[y] < seq[x]:
                        dp[x] = max(dp[x], dp[y] + 1)
            mejor = max(dp, default=0)
            self.assertEqual(len(comunes) - len(m), mejor)


if __name__ == "__main__":
    unittest.main()
