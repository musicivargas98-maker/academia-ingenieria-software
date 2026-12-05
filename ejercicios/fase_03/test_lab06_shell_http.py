import http.client
import os
import random
import shutil
import socket
import sys
import tempfile
import threading
import time
import unittest

from lab06_shell_http import (
    Comando, ErrorSintaxis, Linea, Resultado, ServidorHTTP, Shell,
    parsear, ruta_segura, tokenizar,
)

EXE = sys.executable


def py(codigo):
    """Línea de shell que ejecuta código Python (usa solo comillas simples dentro)."""
    return f'"{EXE}" -c "{codigo}"'


def nl(b):
    """Normaliza saltos de línea (en Windows print escribe \\r\\n)."""
    return b.replace(b"\r\n", b"\n")


W = lambda t: ("palabra", t)       # noqa: E731
OP = lambda t: ("op", t)           # noqa: E731


class TestTokenizar(unittest.TestCase):
    def test_palabras_simples(self):
        self.assertEqual(tokenizar("ls -l  /tmp\t x"), [W("ls"), W("-l"), W("/tmp"), W("x")])
        self.assertEqual(tokenizar(""), [])
        self.assertEqual(tokenizar("   \t "), [])

    def test_operadores_pegados(self):
        self.assertEqual(tokenizar("a|b>c<d&"),
                         [W("a"), OP("|"), W("b"), OP(">"), W("c"), OP("<"), W("d"), OP("&")])
        self.assertEqual(tokenizar("a>>b"), [W("a"), OP(">>"), W("b")])
        self.assertEqual(tokenizar("a > > b"), [W("a"), OP(">"), OP(">"), W("b")])
        self.assertEqual(tokenizar("a>>>b"), [W("a"), OP(">>"), OP(">"), W("b")])

    def test_comillas(self):
        self.assertEqual(tokenizar('echo "a | b" \'c > d\''), [W("echo"), W("a | b"), W("c > d")])
        self.assertEqual(tokenizar('a"b c"d'), [W("ab cd")])
        self.assertEqual(tokenizar("x'y z'\"w v\""), [W("xy zw v")])
        self.assertEqual(tokenizar('"" \'\''), [W(""), W("")])
        self.assertEqual(tokenizar("\"it's\""), [W("it's")])

    def test_comillas_sin_cerrar(self):
        for malo in ('echo "hola', "echo 'hola", 'echo "a\'b'):
            with self.assertRaises(ErrorSintaxis, msg=malo):
                tokenizar(malo)

    def test_comentarios(self):
        self.assertEqual(tokenizar("ls # nota | no"), [W("ls")])
        self.assertEqual(tokenizar("# todo"), [])
        self.assertEqual(tokenizar("a#b"), [W("a#b")])
        self.assertEqual(tokenizar('echo "# no"'), [W("echo"), W("# no")])

    def test_expansion(self):
        env = {"HOME": "/h", "X": "1"}
        self.assertEqual(tokenizar("echo $HOME ${X}y '$HOME' \"$HOME\" $NADA.", env),
                         [W("echo"), W("/h"), W("1y"), W("$HOME"), W("/h"), W(".")])
        self.assertEqual(tokenizar("echo $HOME", None), [W("echo"), W("$HOME")])
        self.assertEqual(tokenizar("a$ b", env), [W("a$"), W("b")])
        self.assertEqual(tokenizar("$X$X", env), [W("11")])

    def test_expansion_sin_cerrar(self):
        with self.assertRaises(ErrorSintaxis):
            tokenizar("echo ${HOME", {"HOME": "x"})


class TestParsear(unittest.TestCase):
    def test_vacio(self):
        self.assertEqual(parsear(""), Linea([], False))
        self.assertEqual(parsear("  # solo comentario"), Linea([], False))

    def test_comando_simple(self):
        self.assertEqual(parsear("ls -l"), Linea([Comando(["ls", "-l"])], False))

    def test_tuberia_y_redirecciones(self):
        r = parsear('cat < in.txt | grep "hola mundo" | sort >> out.txt &')
        self.assertEqual(r, Linea([
            Comando(["cat"], entrada="in.txt"),
            Comando(["grep", "hola mundo"]),
            Comando(["sort"], salida="out.txt", anexar=True),
        ], True))

    def test_redireccion_en_cualquier_posicion(self):
        self.assertEqual(parsear("> out echo hola").comandos[0], Comando(["echo", "hola"], salida="out"))
        self.assertEqual(parsear("echo > out hola").comandos[0], Comando(["echo", "hola"], salida="out"))
        self.assertEqual(parsear("cmd a >b <c").comandos[0], Comando(["cmd", "a"], "c", "b", False))

    def test_truncar_vs_anexar(self):
        self.assertFalse(parsear("a > f").comandos[0].anexar)
        self.assertTrue(parsear("a >> f").comandos[0].anexar)

    def test_operadores_entre_comillas_son_texto(self):
        r = parsear('echo "a|b" ">" \'&\'')
        self.assertEqual(r, Linea([Comando(["echo", "a|b", ">", "&"])], False))

    def test_expansion_en_parseo(self):
        r = parsear("echo $A > $B", {"A": "x", "B": "f.txt"})
        self.assertEqual(r.comandos[0], Comando(["echo", "x"], salida="f.txt"))

    def test_errores_de_sintaxis(self):
        malas = ["| ls", "ls |", "ls | | wc", "ls >", "ls > > f", "ls <", "ls > | wc", "ls > a > b",
                 "ls > a >> b", "cat < a < b", "> f", "ls & ls", "&", "ls && ls", "| ", "ls | &"]
        for linea in malas:
            with self.assertRaises(ErrorSintaxis, msg=linea):
                parsear(linea)

    def test_ampersand_final(self):
        self.assertTrue(parsear("sleep 1 &").fondo)
        self.assertFalse(parsear("sleep 1").fondo)
        self.assertEqual(parsear("sleep 1&").comandos[0].args, ["sleep", "1"])


class TestShellEjecucion(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.sh = Shell(cwd=self.dir)

    def tearDown(self):
        try:
            self.sh.esperar_trabajos()
        except Exception:      # noqa: BLE001
            pass
        shutil.rmtree(self.dir, ignore_errors=True)

    def ruta(self, nombre):
        return os.path.join(self.dir, nombre)

    def leer(self, nombre):
        with open(self.ruta(nombre), "rb") as f:
            return nl(f.read())

    def test_comando_externo(self):
        r = self.sh.ejecutar(py("print(2+3)"))
        self.assertIsInstance(r, Resultado)
        self.assertEqual((r.codigo, nl(r.salida)), (0, b"5\n"))

    def test_argumentos_con_espacios_y_comillas(self):
        r = self.sh.ejecutar(f'"{EXE}" -c "import sys; print(len(sys.argv)); print(sys.argv[1])" "hola mundo" x')
        self.assertEqual(nl(r.salida), b"3\nhola mundo\n")

    def test_codigo_de_salida(self):
        self.assertEqual(self.sh.ejecutar(py("import sys; sys.exit(3)")).codigo, 3)
        self.assertEqual(self.sh.ultimo, 3)
        self.assertEqual(self.sh.ejecutar(py("pass")).codigo, 0)
        self.assertEqual(self.sh.ultimo, 0)

    def test_comando_inexistente_127(self):
        r = self.sh.ejecutar("comando_que_no_existe_xyz_123 arg")
        self.assertEqual(r.codigo, 127)
        self.assertIn(b"comando_que_no_existe_xyz_123", r.error)

    def test_tuberia_de_dos(self):
        r = self.sh.ejecutar(py("print('hola')") + " | " +
                             py("import sys; print(sys.stdin.read().upper().strip())"))
        self.assertEqual((r.codigo, nl(r.salida)), (0, b"HOLA\n"))

    def test_tuberia_de_tres(self):
        gen = py("print('b'); print('a'); print('c'); print('a')")
        orden = py("import sys; print(chr(10).join(sorted(sys.stdin.read().split())))")
        cuenta = py("import sys; print(len(set(sys.stdin.read().split())))")
        r = self.sh.ejecutar(f"{gen} | {orden} | {cuenta}")
        self.assertEqual(nl(r.salida), b"3\n")

    def test_codigo_es_el_de_la_ultima_etapa(self):
        r = self.sh.ejecutar(py("import sys; sys.exit(5)") + " | " + py("pass"))
        self.assertEqual(r.codigo, 0)
        r = self.sh.ejecutar(py("pass") + " | " + py("import sys; sys.exit(9)"))
        self.assertEqual(r.codigo, 9)

    def test_tuberia_con_mucho_volumen_no_se_bloquea(self):
        prod = py("for i in range(100000): print('x' * 50)")
        cons = py("import sys; print(sum(1 for _ in sys.stdin))")
        inicio = time.perf_counter()
        r = self.sh.ejecutar(f"{prod} | {cons}")
        self.assertEqual(nl(r.salida), b"100000\n")
        self.assertLess(time.perf_counter() - inicio, 30)

    def test_redireccion_salida_trunca_y_anexa(self):
        r = self.sh.ejecutar(py("print('uno')") + " > out.txt")
        self.assertEqual((r.codigo, r.salida), (0, b""))
        self.assertEqual(self.leer("out.txt"), b"uno\n")
        self.sh.ejecutar(py("print('dos')") + " >> out.txt")
        self.assertEqual(self.leer("out.txt"), b"uno\ndos\n")
        self.sh.ejecutar(py("print('tres')") + " > out.txt")
        self.assertEqual(self.leer("out.txt"), b"tres\n")

    def test_redireccion_entrada(self):
        with open(self.ruta("in.txt"), "wb") as f:
            f.write(b"datos de entrada")
        r = self.sh.ejecutar(py("import sys; print(sys.stdin.read().upper())") + " < in.txt")
        self.assertEqual(nl(r.salida), b"DATOS DE ENTRADA\n")

    def test_entrada_inexistente(self):
        r = self.sh.ejecutar(py("pass") + " < no_existe.txt")
        self.assertEqual(r.codigo, 1)
        self.assertIn(b"no_existe.txt", r.error)

    def test_tuberia_con_redireccion_final(self):
        self.sh.ejecutar(py("print('abc')") + " | " + py("import sys; print(sys.stdin.read().strip()[::-1])") + " > rev.txt")
        self.assertEqual(self.leer("rev.txt"), b"cba\n")

    def test_etapa_intermedia_redirigida_deja_entrada_vacia(self):
        r = self.sh.ejecutar(py("print('x')") + " > mid.txt | " + py("import sys; print(len(sys.stdin.read()))"))
        self.assertEqual(nl(r.salida), b"0\n")
        self.assertEqual(self.leer("mid.txt"), b"x\n")

    def test_stderr_capturado(self):
        r = self.sh.ejecutar(py("import sys; sys.stderr.write('boom')"))
        self.assertIn(b"boom", r.error)
        self.assertEqual(r.salida, b"")

    def test_directorio_de_trabajo_para_hijos(self):
        r = self.sh.ejecutar(py("import os; print(os.getcwd())"))
        self.assertEqual(os.path.realpath(r.salida.decode().strip()), os.path.realpath(self.dir))

    def test_error_de_sintaxis_no_lanza(self):
        for linea in ("ls |", 'echo "abc', "> f"):
            r = self.sh.ejecutar(linea)
            self.assertEqual(r.codigo, 2, linea)
            self.assertTrue(r.error)

    def test_linea_vacia(self):
        r = self.sh.ejecutar("   # nada")
        self.assertEqual((r.codigo, r.salida), (0, b""))

    # ---- builtins ---------------------------------------------------------
    def test_pwd_y_cd(self):
        os.mkdir(self.ruta("sub"))
        self.assertEqual(self.sh.ejecutar("pwd").salida.decode().strip(), os.path.abspath(self.dir))
        self.assertEqual(self.sh.ejecutar("cd sub").codigo, 0)
        self.assertEqual(self.sh.cwd, os.path.abspath(self.ruta("sub")))
        self.assertEqual(self.sh.ejecutar("cd ..").codigo, 0)
        self.assertEqual(self.sh.cwd, os.path.abspath(self.dir))
        r = self.sh.ejecutar("cd no_existe")
        self.assertEqual(r.codigo, 1)
        self.assertEqual(self.sh.cwd, os.path.abspath(self.dir))
        r = self.sh.ejecutar(py("import os; print(os.listdir('.'))"))
        self.assertIn(b"sub", r.salida)

    def test_cd_cambia_donde_corren_los_hijos_y_las_redirecciones(self):
        os.mkdir(self.ruta("sub"))
        self.sh.ejecutar("cd sub")
        self.sh.ejecutar(py("print('hola')") + " > aqui.txt")
        self.assertTrue(os.path.exists(self.ruta("sub/aqui.txt")))
        self.assertFalse(os.path.exists(self.ruta("aqui.txt")))

    def test_cd_sin_argumento_usa_home(self):
        os.mkdir(self.ruta("casa"))
        self.sh.entorno["HOME"] = self.ruta("casa")
        self.sh.entorno["USERPROFILE"] = self.ruta("casa")
        self.assertEqual(self.sh.ejecutar("cd").codigo, 0)
        self.assertEqual(self.sh.cwd, os.path.abspath(self.ruta("casa")))

    def test_echo(self):
        self.assertEqual(self.sh.ejecutar("echo hola    mundo").salida, b"hola mundo\n")
        self.assertEqual(self.sh.ejecutar('echo "a   b"').salida, b"a   b\n")
        self.assertEqual(self.sh.ejecutar("echo -n sin_salto").salida, b"sin_salto")
        self.assertEqual(self.sh.ejecutar("echo").salida, b"\n")
        self.sh.ejecutar("echo guardado > e.txt")
        self.assertEqual(self.leer("e.txt"), b"guardado\n")

    def test_echo_como_primera_etapa_de_tuberia(self):
        r = self.sh.ejecutar("echo hola | " + py("import sys; print(sys.stdin.read().upper().strip())"))
        self.assertEqual(nl(r.salida), b"HOLA\n")

    def test_builtin_fuera_de_la_primera_etapa(self):
        r = self.sh.ejecutar(py("print('x')") + " | echo hola")
        self.assertEqual(r.codigo, 2)

    def test_export_y_expansion(self):
        self.assertEqual(self.sh.ejecutar("export NOMBRE=Ana EDAD=30").codigo, 0)
        self.assertEqual(self.sh.entorno["NOMBRE"], "Ana")
        self.assertEqual(self.sh.ejecutar('echo "hola $NOMBRE de ${EDAD} años"').salida.decode(), "hola Ana de 30 años\n")
        self.assertEqual(self.sh.ejecutar("echo '$NOMBRE'").salida, b"$NOMBRE\n")
        r = self.sh.ejecutar(py("import os; print(os.environ['NOMBRE'])"))
        self.assertEqual(nl(r.salida), b"Ana\n")

    def test_export_invalido(self):
        for malo in ("export 1A=x", "export SINIGUAL", "export =x", "export A-B=1"):
            self.assertEqual(self.sh.ejecutar(malo).codigo, 1, malo)

    def test_entorno_propio_no_toca_os_environ(self):
        self.sh.ejecutar("export VARIABLE_SOLO_DEL_SHELL_123=1")
        self.assertNotIn("VARIABLE_SOLO_DEL_SHELL_123", os.environ)
        otro = Shell(cwd=self.dir)
        self.assertNotIn("VARIABLE_SOLO_DEL_SHELL_123", otro.entorno)

    def test_exit(self):
        self.assertFalse(self.sh.terminado)
        r = self.sh.ejecutar("exit 7")
        self.assertTrue(self.sh.terminado)
        self.assertEqual((self.sh.codigo_salida, r.codigo), (7, 7))

    def test_exit_usa_el_ultimo_codigo(self):
        self.sh.ejecutar(py("import sys; sys.exit(4)"))
        self.sh.ejecutar("exit")
        self.assertEqual(self.sh.codigo_salida, 4)

    def test_exit_no_numerico(self):
        r = self.sh.ejecutar("exit abc")
        self.assertEqual(r.codigo, 2)
        self.assertFalse(self.sh.terminado)

    # ---- segundo plano ----------------------------------------------------
    def test_segundo_plano(self):
        cod = "import time; time.sleep(0.6); open('hecho.txt', 'w').write('ok')"
        t = time.perf_counter()
        r = self.sh.ejecutar(py(cod) + " &")
        self.assertEqual(r.codigo, 0)
        self.assertFalse(os.path.exists(self.ruta("hecho.txt")), "no debía esperar al proceso")
        self.assertEqual(len(self.sh.trabajos), 1)
        self.assertEqual(self.sh.esperar_trabajos(), [0])
        self.assertTrue(os.path.exists(self.ruta("hecho.txt")))
        self.assertEqual(self.sh.trabajos, [])
        self.assertGreaterEqual(time.perf_counter() - t, 0.5)

    def test_varios_trabajos_en_segundo_plano(self):
        self.sh.ejecutar(py("import sys; sys.exit(2)") + " &")
        self.sh.ejecutar(py("pass") + " &")
        self.assertEqual(sorted(self.sh.esperar_trabajos()), [0, 2])


class TestRutaSegura(unittest.TestCase):
    def setUp(self):
        self.base = tempfile.mkdtemp()
        self.raiz = os.path.join(self.base, "www")
        os.makedirs(os.path.join(self.raiz, "a"))
        self.real = os.path.realpath(self.raiz)

    def tearDown(self):
        shutil.rmtree(self.base, ignore_errors=True)

    def esperado(self, *partes):
        return os.path.join(self.real, *partes)

    def test_rutas_normales(self):
        self.assertEqual(ruta_segura(self.raiz, "/"), self.real)
        self.assertEqual(ruta_segura(self.raiz, "/index.html"), self.esperado("index.html"))
        self.assertEqual(ruta_segura(self.raiz, "/a/b.txt"), self.esperado("a", "b.txt"))
        self.assertEqual(ruta_segura(self.raiz, "/a/"), self.esperado("a"))

    def test_normaliza_puntos_y_barras(self):
        self.assertEqual(ruta_segura(self.raiz, "/./a/./b.txt"), self.esperado("a", "b.txt"))
        self.assertEqual(ruta_segura(self.raiz, "/a/../b.txt"), self.esperado("b.txt"))
        self.assertEqual(ruta_segura(self.raiz, "//a///b.txt"), self.esperado("a", "b.txt"))
        self.assertEqual(ruta_segura(self.raiz, "/a/x/../.."), self.real)

    def test_decodifica_porcentajes_una_vez(self):
        self.assertEqual(ruta_segura(self.raiz, "/con%20espacio.txt"), self.esperado("con espacio.txt"))
        self.assertEqual(ruta_segura(self.raiz, "/%61/b.txt"), self.esperado("a", "b.txt"))
        # doble codificación: %252e%252e se decodifica a '%2e%2e' (texto), NO a '..'
        self.assertEqual(ruta_segura(self.raiz, "/%252e%252e/x"), self.esperado("%2e%2e", "x"))

    def test_traversal_bloqueado(self):
        malos = ["/..", "/../secret.txt", "/a/../../secret.txt", "/../www/x", "/%2e%2e/secret.txt",
                 "/%2E%2E/secret.txt", "/..%2fsecret.txt", "/a/%2e%2e/%2e%2e/secret.txt", "/a/..%2f..%2fsecret.txt",
                 "/./../secret.txt", "/a/./../../x"]
        for m in malos:
            self.assertIsNone(ruta_segura(self.raiz, m), m)

    def test_caracteres_peligrosos(self):
        malos = ["/a%00b", "/a\x00b", "/a\\..\\b", "/%5c..%5csecret", "/C:/Windows/win.ini",
                 "/a/C:/x", "/archivo:flujo", "/x%0ay", "/x\ty"]
        for m in malos:
            self.assertIsNone(ruta_segura(self.raiz, m), repr(m))

    def test_ruta_relativa_o_vacia(self):
        for m in ("", "index.html", "a/b", "../x"):
            self.assertIsNone(ruta_segura(self.raiz, m), m)

    def test_prefijo_hermano_no_cuenta_como_dentro(self):
        # /srv/www vs /srv/www-secreto: startswith ingenuo lo aceptaría
        hermano = self.raiz + "-secreto"
        os.makedirs(hermano)
        r = ruta_segura(self.raiz, "/../www-secreto/x")
        self.assertIsNone(r)

    def test_fuzz_nunca_sale_de_la_raiz(self):
        rnd = random.Random(1)
        piezas = ["..", ".", "a", "b", "%2e%2e", "%2f", "", "x.txt", "%5c", "..%2f", "%2e", "~"]
        for _ in range(3000):
            ruta = "/" + "/".join(rnd.choice(piezas) for _ in range(rnd.randint(0, 8)))
            r = ruta_segura(self.raiz, ruta)
            if r is not None:
                self.assertTrue(r == self.real or r.startswith(self.real + os.sep), (ruta, r))

    @unittest.skipUnless(hasattr(os, "symlink"), "sin enlaces simbólicos")
    def test_enlace_simbolico_que_escapa(self):
        destino = os.path.join(self.base, "fuera")
        os.makedirs(destino)
        try:
            os.symlink(destino, os.path.join(self.raiz, "enlace"), target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("no se permiten enlaces simbólicos en este sistema")
        self.assertIsNone(ruta_segura(self.raiz, "/enlace/x.txt"))


def crudo(puerto, datos, leer_hasta_cierre=True, timeout=10):
    with socket.create_connection(("127.0.0.1", puerto), timeout=timeout) as s:
        s.sendall(datos)
        trozos = []
        while True:
            try:
                t = s.recv(65536)
            except socket.timeout:
                break
            if not t:
                break
            trozos.append(t)
        return b"".join(trozos)


def partir(raw):
    cab, _, cuerpo = raw.partition(b"\r\n\r\n")
    lineas = cab.decode("latin-1").split("\r\n")
    cabeceras = {}
    for l in lineas[1:]:
        k, _, v = l.partition(":")
        cabeceras[k.strip().lower()] = v.strip()
    return lineas[0], cabeceras, cuerpo


class TestServidorHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.mkdtemp()
        cls.raiz = os.path.join(cls.base, "www")
        os.makedirs(os.path.join(cls.raiz, "sub"))
        os.makedirs(os.path.join(cls.raiz, "vacio"))
        cls.binario = random.Random(1).randbytes(1_500_000)
        archivos = {
            "index.html": b"<h1>Inicio</h1>",
            "hola.txt": "hola mundo ñandú\n".encode(),
            "con espacio.txt": b"espacio",
            "estilo.css": b"body{}",
            "desconocido.xyz": b"\x00\x01",
            "sub/index.html": b"<p>sub</p>",
            "sub/pagina.html": b"<p>pagina</p>",
            "grande.png": cls.binario,
        }
        for nombre, datos in archivos.items():
            with open(os.path.join(cls.raiz, nombre), "wb") as f:
                f.write(datos)
        with open(os.path.join(cls.base, "secret.txt"), "wb") as f:
            f.write(b"TOP-SECRET-DATA")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.base, ignore_errors=True)

    def setUp(self):
        self.srv = None
        self.srv = ServidorHTTP(self.raiz, workers=4, timeout=0.6).iniciar()
        self.puerto = self.srv.puerto

    def tearDown(self):
        if self.srv is not None:
            self.srv.detener()

    def get(self, ruta, metodo="GET", cabeceras=None):
        c = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=10)
        try:
            c.request(metodo, ruta, headers=cabeceras or {})
            r = c.getresponse()
            return r.status, {k.lower(): v for k, v in r.getheaders()}, r.read()
        finally:
            c.close()

    def test_puerto_asignado(self):
        self.assertGreater(self.puerto, 0)

    def test_get_archivo(self):
        st, cab, cuerpo = self.get("/hola.txt")
        self.assertEqual(st, 200)
        self.assertEqual(cuerpo, "hola mundo ñandú\n".encode())
        self.assertEqual(cab["content-type"], "text/plain; charset=utf-8")
        self.assertEqual(cab["content-length"], str(len(cuerpo)))
        self.assertEqual(cab["connection"], "close")

    def test_raiz_sirve_index(self):
        st, cab, cuerpo = self.get("/")
        self.assertEqual((st, cuerpo), (200, b"<h1>Inicio</h1>"))
        self.assertEqual(cab["content-type"], "text/html; charset=utf-8")

    def test_directorio_con_y_sin_index(self):
        self.assertEqual(self.get("/sub/")[2], b"<p>sub</p>")
        self.assertEqual(self.get("/sub")[2], b"<p>sub</p>")
        self.assertEqual(self.get("/vacio/")[0], 404)

    def test_tipos_mime(self):
        self.assertEqual(self.get("/estilo.css")[1]["content-type"], "text/css; charset=utf-8")
        self.assertEqual(self.get("/grande.png")[1]["content-type"], "image/png")
        self.assertEqual(self.get("/desconocido.xyz")[1]["content-type"], "application/octet-stream")

    def test_404(self):
        st, cab, cuerpo = self.get("/no-existe.html")
        self.assertEqual(st, 404)
        self.assertIn(b"404", cuerpo)
        self.assertEqual(cab["content-length"], str(len(cuerpo)))

    def test_query_string_se_ignora(self):
        self.assertEqual(self.get("/hola.txt?x=1&y=2")[0], 200)

    def test_nombre_con_espacio_codificado(self):
        self.assertEqual(self.get("/con%20espacio.txt")[2], b"espacio")

    def test_head(self):
        st, cab, cuerpo = self.get("/hola.txt", "HEAD")
        self.assertEqual((st, cuerpo), (200, b""))
        self.assertEqual(cab["content-length"], str(len("hola mundo ñandú\n".encode())))
        self.assertEqual(self.get("/nada", "HEAD")[0], 404)

    def test_metodos_no_permitidos(self):
        for m in ("POST", "PUT", "DELETE"):
            st, cab, _ = self.get("/hola.txt", m)
            self.assertEqual(st, 405, m)
            self.assertEqual(cab["allow"], "GET, HEAD")

    def test_archivo_grande_integro(self):
        st, cab, cuerpo = self.get("/grande.png")
        self.assertEqual(st, 200)
        self.assertEqual(len(cuerpo), len(self.binario))
        self.assertEqual(cuerpo, self.binario)

    def test_path_traversal_403(self):
        for ruta in (b"/../secret.txt", b"/%2e%2e/secret.txt", b"/..%2fsecret.txt",
                     b"/sub/../../secret.txt", b"/%2E%2E%2Fsecret.txt"):
            raw = crudo(self.puerto, b"GET " + ruta + b" HTTP/1.1\r\nHost: x\r\n\r\n")
            estado, _, cuerpo = partir(raw)
            self.assertIn(b" 403 ", estado.encode(), ruta)
            self.assertNotIn(b"TOP-SECRET", raw, ruta)

    def test_peticiones_invalidas_400(self):
        malas = [b"BASURA\r\n\r\n", b"GET\r\n\r\n", b"GET / HTTP/1.1 extra\r\n\r\n",
                 b"GET sin-barra HTTP/1.1\r\n\r\n", b"GET / HTTP/1.1\r\nHeaderSinDosPuntos\r\n\r\n",
                 b"GET / FTP/1.0\r\n\r\n", b"\x00\x01\x02\xff\xfe\r\n\r\n"]
        for m in malas:
            estado, _, _ = partir(crudo(self.puerto, m))
            self.assertIn(" 400 ", estado, m)

    def test_version_http_no_soportada(self):
        estado, _, _ = partir(crudo(self.puerto, b"GET / HTTP/2.0\r\nHost: x\r\n\r\n"))
        self.assertIn(" 505 ", estado)

    def test_http_1_0_sin_host(self):
        estado, _, cuerpo = partir(crudo(self.puerto, b"GET /hola.txt HTTP/1.0\r\n\r\n"))
        self.assertIn(" 200 ", estado)
        self.assertTrue(cuerpo.startswith(b"hola"))

    def test_cabecera_gigante_400(self):
        basura = b"GET / HTTP/1.1\r\nX: " + b"a" * 40000 + b"\r\n\r\n"
        try:
            raw = crudo(self.puerto, basura)
        except (ConnectionError, OSError):
            return          # el servidor cerró en cuanto pasó el límite: también es válido
        if raw:
            self.assertIn(" 400 ", partir(raw)[0])

    def test_peticion_fragmentada(self):
        with socket.create_connection(("127.0.0.1", self.puerto), timeout=10) as s:
            for trozo in (b"GE", b"T /hola.txt HT", b"TP/1.1\r\nHo", b"st: x\r\n", b"\r\n"):
                s.sendall(trozo)
                time.sleep(0.05)
            raw = b""
            while True:
                t = s.recv(4096)
                if not t:
                    break
                raw += t
        self.assertIn(" 200 ", partir(raw)[0])

    def test_clientes_concurrentes(self):
        resultados, lock = [], threading.Lock()

        def cliente(i):
            st, _, cuerpo = self.get("/hola.txt")
            with lock:
                resultados.append((st, cuerpo))

        hilos = [threading.Thread(target=cliente, args=(i,)) for i in range(40)]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join(30)
        self.assertEqual(len(resultados), 40)
        self.assertTrue(all(r == (200, "hola mundo ñandú\n".encode()) for r in resultados))

    def test_descargas_grandes_en_paralelo(self):
        ok = []

        def cliente():
            ok.append(self.get("/grande.png")[2] == self.binario)

        hilos = [threading.Thread(target=cliente) for _ in range(6)]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join(60)
        self.assertEqual(ok, [True] * 6)

    def test_cliente_que_se_desconecta_no_tumba_al_servidor(self):
        for _ in range(10):
            s = socket.create_connection(("127.0.0.1", self.puerto))
            s.close()
        for _ in range(5):
            s = socket.create_connection(("127.0.0.1", self.puerto))
            s.sendall(b"GET /hola.txt HTTP/1.1\r\nHost: x\r\n\r\n")
            s.close()                      # se va sin leer la respuesta
        self.assertEqual(self.get("/hola.txt")[0], 200)

    def test_cliente_lento_no_bloquea_a_los_demas(self):
        lentos = []
        for _ in range(2):                 # ocupa 2 de los 4 workers sin completar la petición
            s = socket.create_connection(("127.0.0.1", self.puerto))
            s.sendall(b"GET /hola.txt HTTP/1.1\r\nHo")
            lentos.append(s)
        try:
            t = time.perf_counter()
            self.assertEqual(self.get("/hola.txt")[0], 200)
            self.assertLess(time.perf_counter() - t, 1.0)
        finally:
            for s in lentos:
                s.close()

    def test_timeout_libera_workers_bloqueados(self):
        lentos = []
        for _ in range(4):                 # TODOS los workers ocupados por clientes mudos
            s = socket.create_connection(("127.0.0.1", self.puerto))
            lentos.append(s)
        try:
            t = time.perf_counter()
            self.assertEqual(self.get("/hola.txt")[0], 200)     # espera a que venza el timeout (0.6 s)
            self.assertLess(time.perf_counter() - t, 8)
        finally:
            for s in lentos:
                s.close()

    def test_contador_de_peticiones(self):
        antes = self.srv.peticiones
        for _ in range(5):
            self.get("/hola.txt")
        time.sleep(0.2)
        self.assertGreaterEqual(self.srv.peticiones - antes, 5)

    def test_rendimiento_secuencial(self):
        t = time.perf_counter()
        for _ in range(150):
            self.assertEqual(self.get("/hola.txt")[0], 200)
        self.assertLess(time.perf_counter() - t, 15)


class TestCicloDeVidaServidor(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        with open(os.path.join(self.dir, "a.txt"), "wb") as f:
            f.write(b"A")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_context_manager_y_detener(self):
        with ServidorHTTP(self.dir) as s:
            puerto = s.puerto
            self.assertGreater(puerto, 0)
            c = http.client.HTTPConnection("127.0.0.1", puerto, timeout=5)
            c.request("GET", "/a.txt")
            self.assertEqual(c.getresponse().read(), b"A")
            c.close()
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", puerto), timeout=1)

    def test_detener_es_idempotente(self):
        s = ServidorHTTP(self.dir).iniciar()
        s.detener()
        s.detener()

    def test_dos_servidores_a_la_vez(self):
        with ServidorHTTP(self.dir) as a, ServidorHTTP(self.dir) as b:
            self.assertNotEqual(a.puerto, b.puerto)

    def test_puerto_ocupado(self):
        with ServidorHTTP(self.dir) as a:
            with self.assertRaises(OSError):
                ServidorHTTP(self.dir, puerto=a.puerto).iniciar()

    def test_detener_con_cliente_conectado_no_cuelga(self):
        s = ServidorHTTP(self.dir, timeout=5).iniciar()
        cliente = socket.create_connection(("127.0.0.1", s.puerto))
        t = time.perf_counter()
        s.detener()
        cliente.close()
        self.assertLess(time.perf_counter() - t, 4)


if __name__ == "__main__":
    unittest.main()
