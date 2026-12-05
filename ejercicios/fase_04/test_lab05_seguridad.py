import base64
import json
import os
import sqlite3
import tempfile
import time
import unittest

import lab05_seguridad as L

SECRETO = "un-secreto-largo-de-32-bytes-ok!!"


# ------------------------------ contraseñas ---------------------------------
class TestPassword(unittest.TestCase):
    def test_formato_y_verificacion(self):
        h = L.hash_password("correcta", iteraciones=1000)
        alg, it, sal, dk = h.split("$")
        self.assertEqual((alg, it), ("pbkdf2_sha256", "1000"))
        self.assertEqual(len(base64.b64decode(sal)), 16)
        self.assertEqual(len(base64.b64decode(dk)), 32)
        self.assertTrue(L.verificar_password("correcta", h))
        self.assertFalse(L.verificar_password("Correcta", h))
        self.assertFalse(L.verificar_password("correcta ", h))

    def test_sal_aleatoria_por_hash(self):
        a, b = L.hash_password("x", 10), L.hash_password("x", 10)
        self.assertNotEqual(a, b)
        self.assertTrue(L.verificar_password("x", a) and L.verificar_password("x", b))

    def test_sal_fija_es_determinista(self):
        a = L.hash_password("x", 10, sal=b"s" * 16)
        self.assertEqual(a, L.hash_password("x", 10, sal=b"s" * 16))

    def test_vector_conocido_pbkdf2(self):
        import hashlib
        esperado = base64.b64encode(hashlib.pbkdf2_hmac("sha256", b"password", b"salt", 4096)).decode()
        self.assertEqual(L.hash_password("password", 4096, sal=b"salt").split("$")[3], esperado)

    def test_normalizacion_unicode(self):
        compuesta, descompuesta = "caf\u00e9", "cafe\u0301"
        h = L.hash_password(compuesta, 10)
        self.assertTrue(L.verificar_password(descompuesta, h))

    def test_iteraciones_por_defecto_son_altas(self):
        self.assertGreaterEqual(L.ITERACIONES_POR_DEFECTO, 600_000)
        self.assertEqual(int(L.hash_password("x").split("$")[1]), L.ITERACIONES_POR_DEFECTO)

    def test_argumentos_invalidos(self):
        for pw in ("", None, 123, b"bytes"):
            with self.assertRaises(ValueError, msg=repr(pw)):
                L.hash_password(pw, 10)
        with self.assertRaises(ValueError):
            L.hash_password("x", 0)

    def test_hash_malformado_nunca_lanza(self):
        h = L.hash_password("x", 10)
        malos = ["", "basura", "a$b$c$d", h.replace("pbkdf2_sha256", "md5"), h + "$extra", None, 42,
                 "pbkdf2_sha256$-5$AAAA$AAAA", "pbkdf2_sha256$abc$AAAA$AAAA",
                 "pbkdf2_sha256$99999999999$AAAA$AAAA",       # DoS por iteraciones
                 "pbkdf2_sha256$10$@@@$@@@"]
        for m in malos:
            self.assertFalse(L.verificar_password("x", m), repr(m))

    def test_password_invalida_al_verificar(self):
        h = L.hash_password("x", 10)
        for pw in ("", None, 5):
            self.assertFalse(L.verificar_password(pw, h))

    def test_necesita_rehash(self):
        viejo, nuevo = L.hash_password("x", 1000), L.hash_password("x", 5000)
        self.assertTrue(L.necesita_rehash(viejo, 5000))
        self.assertFalse(L.necesita_rehash(nuevo, 5000))
        self.assertTrue(L.necesita_rehash("basura", 5000))


# ------------------------------ JWT ---------------------------------------------
def b64u(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def forjar(cabecera, payload, firma=b""):
    return ".".join([b64u(json.dumps(cabecera).encode()), b64u(json.dumps(payload).encode()), b64u(firma)])


class TestJWT(unittest.TestCase):
    AHORA = 1_700_000_000

    def token(self, **extra):
        return L.jwt_firmar({"sub": "42", "exp": self.AHORA + 60, **extra}, SECRETO)

    def test_ida_y_vuelta(self):
        p = L.jwt_verificar(self.token(rol="admin"), SECRETO, self.AHORA)
        self.assertEqual(p, {"sub": "42", "exp": self.AHORA + 60, "rol": "admin"})

    def test_estructura_y_determinismo(self):
        t = self.token()
        self.assertEqual(len(t.split(".")), 3)
        self.assertNotIn("=", t)
        self.assertEqual(t, self.token())
        cab = json.loads(base64.urlsafe_b64decode(t.split(".")[0] + "=="))
        self.assertEqual(cab, {"alg": "HS256", "typ": "JWT"})

    def test_vector_hs256_conocido(self):
        # Verificado con la implementación de referencia de hmac/hashlib.
        import hashlib, hmac
        t = L.jwt_firmar({"a": 1}, "0123456789abcdef")
        cab, cuerpo, firma = t.split(".")
        esperado = b64u(hmac.new(b"0123456789abcdef", f"{cab}.{cuerpo}".encode(), hashlib.sha256).digest())
        self.assertEqual(firma, esperado)

    def test_firma_alterada(self):
        t = self.token()
        cab, cuerpo, firma = t.split(".")
        for malo in (f"{cab}.{cuerpo}.{firma[:-2]}AA", f"{cab}.{cuerpo}.", f"{cab}.{cuerpo}"):
            with self.assertRaises(L.TokenInvalido):
                L.jwt_verificar(malo, SECRETO, self.AHORA)

    def test_payload_alterado_con_firma_original(self):
        cab, cuerpo, firma = self.token().split(".")
        nuevo = b64u(json.dumps({"sub": "1", "exp": self.AHORA + 60}).encode())
        with self.assertRaises(L.TokenInvalido):
            L.jwt_verificar(f"{cab}.{nuevo}.{firma}", SECRETO, self.AHORA)

    def test_otro_secreto(self):
        with self.assertRaises(L.TokenInvalido):
            L.jwt_verificar(self.token(), "otro-secreto-igual-de-largo-12345", self.AHORA)

    def test_alg_none_rechazado(self):
        t = forjar({"alg": "none", "typ": "JWT"}, {"sub": "1", "exp": self.AHORA + 60})
        with self.assertRaises(L.TokenInvalido):
            L.jwt_verificar(t, SECRETO, self.AHORA)

    def test_alg_distinto_rechazado_aunque_la_firma_sea_valida(self):
        import hashlib, hmac
        cab = b64u(json.dumps({"alg": "HS512", "typ": "JWT"}).encode())
        cuerpo = b64u(json.dumps({"exp": self.AHORA + 60}).encode())
        firma = hmac.new(SECRETO.encode(), f"{cab}.{cuerpo}".encode(), hashlib.sha512).digest()
        with self.assertRaises(L.TokenInvalido):
            L.jwt_verificar(f"{cab}.{cuerpo}.{b64u(firma)}", SECRETO, self.AHORA)

    def test_basura(self):
        for malo in ("", "a.b", "a.b.c.d", "...", "###.###.###", None, 123, "e30.e30.e30", "e30=.e30.e30"):
            with self.assertRaises(L.TokenInvalido, msg=repr(malo)):
                L.jwt_verificar(malo, SECRETO, self.AHORA)

    def test_payload_no_objeto_con_firma_valida(self):
        t = L.jwt_firmar([1, 2], SECRETO)
        with self.assertRaises(L.TokenInvalido):
            L.jwt_verificar(t, SECRETO, self.AHORA)

    def test_expiracion(self):
        t = self.token()
        L.jwt_verificar(t, SECRETO, self.AHORA + 59)
        with self.assertRaises(L.TokenExpirado):
            L.jwt_verificar(t, SECRETO, self.AHORA + 60)                 # exp es exclusivo
        with self.assertRaises(L.TokenExpirado):
            L.jwt_verificar(t, SECRETO, self.AHORA + 3600)
        L.jwt_verificar(t, SECRETO, self.AHORA + 65, tolerancia=10)       # reloj desfasado
        self.assertTrue(issubclass(L.TokenExpirado, L.TokenInvalido))

    def test_exp_obligatorio_y_numerico(self):
        for p in ({"sub": "1"}, {"exp": "999999999999"}, {"exp": True}, {"exp": None}):
            with self.assertRaises(L.TokenInvalido, msg=str(p)):
                L.jwt_verificar(L.jwt_firmar(p, SECRETO), SECRETO, self.AHORA)

    def test_nbf(self):
        t = self.token(nbf=self.AHORA + 30)
        with self.assertRaises(L.TokenInvalido):
            L.jwt_verificar(t, SECRETO, self.AHORA)
        L.jwt_verificar(t, SECRETO, self.AHORA + 30)
        L.jwt_verificar(t, SECRETO, self.AHORA + 25, tolerancia=5)
        with self.assertRaises(L.TokenInvalido):
            L.jwt_verificar(self.token(nbf="ya"), SECRETO, self.AHORA)

    def test_audiencia_y_emisor(self):
        t = self.token(aud="api", iss="auth.example")
        L.jwt_verificar(t, SECRETO, self.AHORA, audiencia="api", emisor="auth.example")
        L.jwt_verificar(self.token(aud=["web", "api"]), SECRETO, self.AHORA, audiencia="api")
        for kw in ({"audiencia": "otra"}, {"emisor": "evil"}):
            with self.assertRaises(L.TokenInvalido):
                L.jwt_verificar(t, SECRETO, self.AHORA, **kw)
        with self.assertRaises(L.TokenInvalido):
            L.jwt_verificar(self.token(), SECRETO, self.AHORA, audiencia="api")   # el token no trae aud
        L.jwt_verificar(self.token(), SECRETO, self.AHORA)                        # no se exige -> ok

    def test_secreto_corto_es_error_de_programador(self):
        with self.assertRaises(ValueError):
            L.jwt_firmar({}, "corto")
        with self.assertRaises(ValueError):
            L.jwt_verificar(self.token(), "corto", self.AHORA)

    def test_unicode_en_payload(self):
        p = L.jwt_verificar(self.token(nombre="Ñandú ✓"), SECRETO, self.AHORA)
        self.assertEqual(p["nombre"], "Ñandú ✓")


# ------------------------------ RBAC --------------------------------------------
class TestRBAC(unittest.TestCase):
    def setUp(self):
        self.r = L.RBAC({
            "lector": {"permisos": ["articulos:leer"]},
            "editor": {"permisos": ["articulos:crear", "articulos:editar"], "hereda": ["lector"]},
            "admin": {"permisos": ["usuarios:*"], "hereda": ["editor"]},
            "root": {"permisos": ["*"]},
            "vacio": {},
        })

    def test_herencia_transitiva(self):
        self.assertEqual(self.r.permisos("editor"), {"articulos:leer", "articulos:crear", "articulos:editar"})
        self.assertEqual(self.r.permisos("admin"),
                         {"usuarios:*", "articulos:leer", "articulos:crear", "articulos:editar"})
        self.assertEqual(self.r.permisos("vacio"), frozenset())
        with self.assertRaises(KeyError):
            self.r.permisos("nadie")

    def test_permitido(self):
        p = self.r.permitido
        self.assertTrue(p(["lector"], "articulos:leer"))
        self.assertFalse(p(["lector"], "articulos:editar"))
        self.assertTrue(p(["editor"], "articulos:leer"))                 # heredado
        self.assertFalse(p(["editor"], "usuarios:borrar"))
        self.assertTrue(p(["admin"], "usuarios:borrar"))                 # comodín recurso:*
        self.assertFalse(p(["admin"], "facturas:leer"))
        self.assertTrue(p(["root"], "cualquier:cosa"))
        self.assertTrue(p(["lector", "admin"], "usuarios:crear"))        # basta un rol
        self.assertFalse(p([], "articulos:leer"))

    def test_roles_desconocidos_deniegan(self):
        self.assertFalse(self.r.permitido(["hacker", "otro"], "articulos:leer"))
        self.assertTrue(self.r.permitido(["hacker", "lector"], "articulos:leer"))

    def test_comodin_no_cruza_recursos(self):
        r = L.RBAC({"a": {"permisos": ["usuarios:*"]}})
        self.assertFalse(r.permitido(["a"], "usuariosx:leer"))
        self.assertFalse(r.permitido(["a"], "otro:usuarios"))

    def test_permiso_mal_formado(self):
        for malo in ("leer", "a:b:c", ":x", "a:", "*", "a b:c"):
            with self.assertRaises(ValueError, msg=malo):
                self.r.permitido(["root"], malo)

    def test_ciclos_y_padres_inexistentes(self):
        with self.assertRaises(ValueError):
            L.RBAC({"a": {"hereda": ["b"]}, "b": {"hereda": ["a"]}})
        with self.assertRaises(ValueError):
            L.RBAC({"a": {"hereda": ["a"]}})
        with self.assertRaises(ValueError):
            L.RBAC({"a": {"hereda": ["fantasma"]}})

    def test_herencia_en_diamante(self):
        r = L.RBAC({"base": {"permisos": ["x:a"]}, "i": {"hereda": ["base"], "permisos": ["x:b"]},
                    "d": {"hereda": ["base"], "permisos": ["x:c"]}, "top": {"hereda": ["i", "d"]}})
        self.assertEqual(r.permisos("top"), {"x:a", "x:b", "x:c"})


# ------------------------------ XSS / redirect / traversal ------------------------
class TestEntradasHostiles(unittest.TestCase):
    def test_escapar_html(self):
        self.assertEqual(L.escapar_html('<script>alert("x")</script>'),
                         "&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;")
        self.assertEqual(L.escapar_html("a & b ' c"), "a &amp; b &#x27; c")
        self.assertEqual(L.escapar_html(42), "42")
        self.assertEqual(L.escapar_html("&amp;"), "&amp;amp;")        # no se escapa "a medias"

    def test_escapado_impide_romper_atributo(self):
        v = L.escapar_html('" onmouseover="alert(1)')
        self.assertNotIn('"', v)
        self.assertEqual(L.escapar_html("</title><img src=x onerror=alert(1)>").count("<"), 0)

    def test_redireccion_segura_permitidas(self):
        ok = L.url_redireccion_segura
        for destino in ("/", "/panel", "/panel?next=/a&b=1", "/a/b#frag"):
            self.assertTrue(ok(destino), destino)
        self.assertTrue(ok("https://app.ejemplo.com/ok", ["app.ejemplo.com"]))
        self.assertTrue(ok("https://APP.ejemplo.com", ["app.EJEMPLO.com"]))

    def test_redireccion_segura_bloqueadas(self):
        ok = L.url_redireccion_segura
        permitidos = ["app.ejemplo.com"]
        malos = ["//evil.com", "///evil.com", "/\\evil.com", "\\\\evil.com", "/\t/evil.com", "/ /evil.com",
                 "javascript:alert(1)", "data:text/html,x", "http://app.ejemplo.com/", "https://evil.com",
                 "https://app.ejemplo.com.evil.com", "https://app.ejemplo.com@evil.com",
                 "https://evil.com@app.ejemplo.com", "https://app.ejemplo.com:8443/x",
                 "https://app.ejemplo.com\\@evil.com", "ftp://app.ejemplo.com", "panel", "", None, 5,
                 "https://", "https:///evil.com", "/\n/evil.com"]
        for m in malos:
            self.assertFalse(ok(m, permitidos), repr(m))

    def test_https_sin_lista_blanca_nunca(self):
        self.assertFalse(L.url_redireccion_segura("https://app.ejemplo.com"))

    def test_ruta_segura(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "sub"))
            open(os.path.join(d, "sub", "a.txt"), "w").close()
            base = os.path.realpath(d)
            self.assertEqual(L.ruta_segura(d, "sub/a.txt"), os.path.join(base, "sub", "a.txt"))
            self.assertEqual(L.ruta_segura(d, "sub/../sub/a.txt"), os.path.join(base, "sub", "a.txt"))
            self.assertEqual(L.ruta_segura(d, "nuevo.txt"), os.path.join(base, "nuevo.txt"))    # puede no existir
            self.assertEqual(L.ruta_segura(d, "."), base)
            malos = ["../x", "sub/../../x", "../" + os.path.basename(base) + "_hermano/x", "/etc/passwd",
                     "a\x00.txt", "sub/../..", os.path.abspath(os.sep)]
            if os.name == "nt":
                malos += ["..\\x", "C:\\Windows\\win.ini", "sub\\..\\..\\x"]
            for m in malos:
                with self.assertRaises(L.PermisoDenegado, msg=repr(m)):
                    L.ruta_segura(d, m)

    def test_ruta_segura_prefijo_engañoso(self):
        with tempfile.TemporaryDirectory() as d:
            base = os.path.join(d, "datos")
            os.makedirs(base)
            os.makedirs(os.path.join(d, "datos-secreto"))
            with self.assertRaises(L.PermisoDenegado):
                L.ruta_segura(base, "../datos-secreto/clave.txt")      # startswith ingenuo lo dejaría pasar

    def test_ruta_segura_enlace_simbolico(self):
        with tempfile.TemporaryDirectory() as d:
            base, fuera = os.path.join(d, "base"), os.path.join(d, "fuera")
            os.makedirs(base); os.makedirs(fuera)
            try:
                os.symlink(fuera, os.path.join(base, "atajo"), target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("no se pueden crear enlaces simbólicos en este entorno")
            with self.assertRaises(L.PermisoDenegado):
                L.ruta_segura(base, "atajo/secreto.txt")


# ------------------------------ SQL injection --------------------------------------
class TestSQL(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.execute("CREATE TABLE usuarios (id INTEGER PRIMARY KEY, nombre TEXT, email TEXT, rol TEXT)")
        self.c.executemany("INSERT INTO usuarios VALUES (?,?,?,?)", [
            (1, "ana", "ana@x.com", "admin"), (2, "ana maria", "am@x.com", "user"),
            (3, "bob", "bob@x.com", "user"), (4, "100% real", "r@x.com", "user"),
            (5, "a_b", "u@x.com", "user"), (6, "o'brien", "ob@x.com", "user"), (7, "path\\to", "p@x.com", "user")])
        self.addCleanup(self.c.close)

    def nombres(self, *a, **k):
        return [r[1] for r in L.buscar_usuarios(self.c, *a, **k)]

    def test_busqueda_contiene_y_orden(self):
        self.assertEqual(self.nombres("ana"), ["ana", "ana maria"])
        self.assertEqual(self.nombres("ana", direccion="DESC"), ["ana maria", "ana"])
        self.assertEqual(self.nombres("ana", orden="email"), ["ana maria", "ana"])
        self.assertEqual(self.nombres(""), ["100% real", "a_b", "ana", "ana maria", "bob", "o'brien", "path\\to"])
        self.assertEqual(self.nombres("", limite=2), ["100% real", "a_b"])

    def test_columnas_devueltas_no_incluyen_rol(self):
        fila = L.buscar_usuarios(self.c, "bob")[0]
        self.assertEqual(fila, (3, "bob", "bob@x.com"))

    def test_comodines_like_son_literales(self):
        self.assertEqual(self.nombres("%"), ["100% real"])
        self.assertEqual(self.nombres("_"), ["a_b"])
        self.assertEqual(self.nombres("a_b"), ["a_b"])
        self.assertEqual(self.nombres("\\"), ["path\\to"])
        self.assertEqual(self.nombres("a%b"), [])

    def test_inyecciones_no_hacen_nada(self):
        for payload in ("' OR '1'='1", "'; DROP TABLE usuarios; --", "x' UNION SELECT 1,rol,3 FROM usuarios --",
                        "\" OR 1=1 --", "o'brien"):
            res = self.nombres(payload)
            if payload == "o'brien":
                self.assertEqual(res, ["o'brien"])                     # las comillas son datos válidos
            else:
                self.assertEqual(res, [], payload)
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0], 7)

    def test_orden_con_lista_blanca(self):
        for malo in ("rol", "nombre; DROP TABLE usuarios", "1", "id DESC, rol", "", None, "NOMBRE"):
            with self.assertRaises(ValueError, msg=repr(malo)):
                L.buscar_usuarios(self.c, "a", orden=malo)
        for malo in ("up", "asc; --", "", None):
            with self.assertRaises(ValueError, msg=repr(malo)):
                L.buscar_usuarios(self.c, "a", direccion=malo)
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0], 7)

    def test_limite(self):
        for malo in (0, -1, 201, "5", 2.5, True, None):
            with self.assertRaises(ValueError, msg=repr(malo)):
                L.buscar_usuarios(self.c, "a", limite=malo)
        self.assertEqual(len(L.buscar_usuarios(self.c, "", limite=200)), 7)

    def test_desempate_estable_por_id(self):
        self.c.executemany("INSERT INTO usuarios VALUES (?,?,?,?)", [(10, "zed", "m@x.com", "u"), (11, "zed", "m@x.com", "u")])
        self.assertEqual([r[0] for r in L.buscar_usuarios(self.c, "zed", orden="email")], [10, 11])
        self.assertEqual([r[0] for r in L.buscar_usuarios(self.c, "zed", orden="nombre", direccion="desc")], [10, 11])


# ------------------------------ CSRF ----------------------------------------------
class TestCSRF(unittest.TestCase):
    def test_token_ligado_a_la_sesion(self):
        t = L.crear_token_csrf(SECRETO, "sesion-1")
        self.assertRegex(t, r"^[0-9a-f]{64}$")
        self.assertEqual(t, L.crear_token_csrf(SECRETO, "sesion-1"))
        self.assertTrue(L.verificar_token_csrf(SECRETO, "sesion-1", t))
        self.assertFalse(L.verificar_token_csrf(SECRETO, "sesion-2", t))
        self.assertFalse(L.verificar_token_csrf("otro-secreto-igual-de-largo-12345", "sesion-1", t))

    def test_tokens_invalidos(self):
        t = L.crear_token_csrf(SECRETO, "s")
        for malo in ("", t[:-1], t.upper(), None, 5, b"x", t + "0"):
            self.assertFalse(L.verificar_token_csrf(SECRETO, "s", malo), repr(malo))

    def test_secreto_corto(self):
        with self.assertRaises(ValueError):
            L.crear_token_csrf("corto", "s")


# ------------------------------ Fuerza bruta -----------------------------------------
class Reloj:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


class TestBloqueo(unittest.TestCase):
    def setUp(self):
        self.r = Reloj()
        self.b = L.BloqueoIntentos(max_intentos=3, ventana=60, bloqueo=300, reloj=self.r)

    def test_bloquea_al_tercer_fallo(self):
        self.assertEqual(self.b.registrar_fallo("ana"), 2)
        self.assertEqual(self.b.registrar_fallo("ana"), 1)
        self.assertEqual(self.b.bloqueado_por("ana"), 0)
        self.assertEqual(self.b.registrar_fallo("ana"), 0)
        self.assertEqual(self.b.bloqueado_por("ana"), 300)
        self.r.t += 100.2
        self.assertEqual(self.b.bloqueado_por("ana"), 200)          # redondeo hacia arriba

    def test_el_bloqueo_expira_y_reinicia(self):
        for _ in range(3):
            self.b.registrar_fallo("ana")
        self.r.t += 300
        self.assertEqual(self.b.bloqueado_por("ana"), 0)
        self.assertEqual(self.b.registrar_fallo("ana"), 2)           # contador de nuevo en cero

    def test_fallos_durante_el_bloqueo_no_lo_extienden(self):
        for _ in range(3):
            self.b.registrar_fallo("ana")
        self.r.t += 100
        self.assertEqual(self.b.registrar_fallo("ana"), 0)
        self.assertEqual(self.b.bloqueado_por("ana"), 200)

    def test_ventana_deslizante(self):
        self.b.registrar_fallo("ana")
        self.b.registrar_fallo("ana")
        self.r.t += 61                                               # los dos fallos viejos ya no cuentan
        self.assertEqual(self.b.registrar_fallo("ana"), 2)
        self.assertEqual(self.b.bloqueado_por("ana"), 0)

    def test_ventana_justo_en_el_borde(self):
        self.b.registrar_fallo("ana")
        self.r.t += 59.9
        self.b.registrar_fallo("ana")
        self.assertEqual(self.b.registrar_fallo("ana"), 0)           # 3 dentro de 60 s -> bloqueado

    def test_exito_reinicia_contador(self):
        self.b.registrar_fallo("ana"); self.b.registrar_fallo("ana")
        self.b.registrar_exito("ana")
        self.assertEqual(self.b.registrar_fallo("ana"), 2)

    def test_exito_no_levanta_bloqueo_activo(self):
        for _ in range(3):
            self.b.registrar_fallo("ana")
        self.b.registrar_exito("ana")
        self.assertGreater(self.b.bloqueado_por("ana"), 0)

    def test_usuarios_independientes_y_normalizados(self):
        for _ in range(3):
            self.b.registrar_fallo("Ana")
        self.assertGreater(self.b.bloqueado_por("  ANA "), 0)        # "Ana" y "ana" son el mismo
        self.assertEqual(self.b.bloqueado_por("bob"), 0)
        self.assertEqual(self.b.registrar_fallo("bob"), 2)


# ------------------------------ Detección de secretos -------------------------------
class TestSecretos(unittest.TestCase):
    AWS = "AKIAIOSFODNN7EXAMPLE"
    GH = "ghp_" + "a1B2c3D4e5" * 3 + "a1B2c3"
    JWT = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTYifQ.abcdEFGH1234abcd"

    def test_tipos(self):
        texto = "\n".join([
            "# config",
            f'aws = "{self.AWS}"',
            f"token_gh: {self.GH}",
            "-----BEGIN RSA PRIVATE KEY-----",
            f"Authorization: Bearer {self.JWT}",
            'password = "SuperSecreta123"',
            "api_key: 'k3y-muy-larga-987'",
        ])
        tipos = [(h["tipo"], h["linea"]) for h in L.detectar_secretos(texto)]
        self.assertEqual(tipos, [("aws_access_key", 2), ("github_token", 3), ("llave_privada", 4),
                                 ("jwt", 5), ("asignacion_secreto", 6), ("asignacion_secreto", 7)])

    def test_nunca_devuelve_el_secreto_completo(self):
        texto = f'x = "{self.AWS}"\npassword = "SuperSecreta123"\nt = {self.GH}\n{self.JWT}'
        informe = json.dumps(L.detectar_secretos(texto))
        for secreto in (self.AWS, "SuperSecreta123", self.GH, self.JWT):
            self.assertNotIn(secreto, informe)
        self.assertIn("AKIA", informe)                                # sí deja pista para ubicarlo

    def test_falsos_positivos_comunes(self):
        limpio = "\n".join([
            'password = "changeme"', 'password = "xxxxxxxx"', 'token = "<tu-token-aqui>"',
            'api_key = "${API_KEY}"', 'secret: "{{ vault.secret }}"', 'password = "corta"',
            'password = "tiene espacios dentro"', 'password = os.environ["DB_PASSWORD"]',
            "def password_valida(texto): pass", "AKIA corto", "ghp_corto", "eyJ.eyJ.sig",
            'token = "tu_token_real"', 'api_key = "YOUR_API_KEY_HERE"',
        ])
        self.assertEqual(L.detectar_secretos(limpio), [])

    def test_varios_en_la_misma_linea_y_sin_duplicados(self):
        h = L.detectar_secretos(f'x = ["{self.AWS}", "{self.GH}"]')
        self.assertEqual([x["tipo"] for x in h], ["aws_access_key", "github_token"])
        h2 = L.detectar_secretos(f'token = "{self.GH}"')
        self.assertEqual([x["tipo"] for x in h2], ["github_token"])   # no se repite como asignación

    def test_variantes_de_asignacion(self):
        for linea in ('PASSWORD="Abcdefgh1"', "api-key = 'abcdefgh12'", 'API_KEY: "abcdefgh12"',
                      'Secret = "abcdefgh12"', 'passwd : "abcdefgh12"'):
            self.assertEqual(len(L.detectar_secretos(linea)), 1, linea)

    def test_aws_asia_y_limites(self):
        self.assertEqual(len(L.detectar_secretos("ASIA" + "A1B2C3D4E5F6G7H8")), 1)
        self.assertEqual(L.detectar_secretos("XAKIAIOSFODNN7EXAMPLEX"), [])      # sin límites de palabra

    def test_texto_vacio(self):
        self.assertEqual(L.detectar_secretos(""), [])

    def test_rendimiento_texto_grande(self):
        texto = ("linea normal de codigo = 42\n" * 20000) + f'password = "SuperSecreta123"\n'
        t0 = time.perf_counter()
        h = L.detectar_secretos(texto)
        self.assertEqual([x["linea"] for x in h], [20001])
        self.assertLess(time.perf_counter() - t0, 3.0)


# ------------------------------ TOTP -----------------------------------------------
class TestTOTP(unittest.TestCase):
    K = b"12345678901234567890"

    def test_vectores_hotp_rfc4226(self):
        esperados = ["755224", "287082", "359152", "969429", "338314",
                     "254676", "287922", "162583", "399871", "520489"]
        self.assertEqual([L.hotp(self.K, c) for c in range(10)], esperados)

    def test_vectores_totp_rfc6238_sha1(self):
        casos = {59: "94287082", 1111111109: "07081804", 1111111111: "14050471",
                 1234567890: "89005924", 2000000000: "69279037", 20000000000: "65353130"}
        for t, codigo in casos.items():
            self.assertEqual(L.totp(self.K, t, digitos=8), codigo, t)

    def test_seis_digitos_con_ceros(self):
        self.assertEqual(L.totp(self.K, 1111111109), "081804")
        self.assertEqual(len(L.totp(self.K, 1111111109)), 6)

    def test_verificar_con_ventana(self):
        t = 1_700_000_015
        codigo = L.totp(self.K, t)
        c = t // 30
        self.assertEqual(L.verificar_totp(self.K, codigo, t), c)
        self.assertEqual(L.verificar_totp(self.K, codigo, t + 30), c)         # reloj del servidor adelantado un paso
        self.assertEqual(L.verificar_totp(self.K, codigo, t - 30), c)
        self.assertIsNone(L.verificar_totp(self.K, codigo, t + 60))
        self.assertEqual(L.verificar_totp(self.K, codigo, t + 60, ventana=2), c)
        self.assertIsNone(L.verificar_totp(self.K, codigo, t + 30, ventana=0))

    def test_anti_replay(self):
        t = 1_700_000_015
        codigo = L.totp(self.K, t)
        c = L.verificar_totp(self.K, codigo, t)
        self.assertIsNone(L.verificar_totp(self.K, codigo, t, ultimo_contador=c))
        siguiente = L.totp(self.K, t + 30)
        self.assertEqual(L.verificar_totp(self.K, siguiente, t + 30, ultimo_contador=c), c + 1)

    def test_codigos_mal_formados(self):
        t = 1_700_000_015
        buenos = L.totp(self.K, t)
        for malo in ("", "12345", "1234567", "abcdef", " 123456", "12345٣", None, 123456, "000000" if buenos != "000000" else "111111"):
            self.assertIsNone(L.verificar_totp(self.K, malo, t), repr(malo))

    def test_contador_no_negativo_cerca_del_origen(self):
        self.assertEqual(L.verificar_totp(self.K, L.totp(self.K, 0), 0), 0)       # contador 0 es válido (no confundir con falsy)
        self.assertEqual(L.verificar_totp(self.K, L.totp(self.K, 0), 10, ventana=2), 0)

    def test_base32(self):
        self.assertEqual(L.decodificar_secreto_base32("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"), self.K)
        self.assertEqual(L.decodificar_secreto_base32("gezd gnbv-gy3t qojq gezd gnbv gy3t qojq"), self.K)
        for malo in ("", "   ", "11111111", "GEZD!GNB"):
            with self.assertRaises(ValueError, msg=repr(malo)):
                L.decodificar_secreto_base32(malo)

    def test_generar_secreto(self):
        a, b = L.generar_secreto_base32(), L.generar_secreto_base32()
        self.assertNotEqual(a, b)
        self.assertEqual(len(L.decodificar_secreto_base32(a)), 20)
        self.assertNotIn("=", a)
        self.assertEqual(len(L.decodificar_secreto_base32(L.generar_secreto_base32(32))), 32)

    def test_uri_otpauth(self):
        self.assertEqual(
            L.uri_otpauth("JBSWY3DPEHPK3PXP", "ana@ejemplo.com", "Mi App"),
            "otpauth://totp/Mi%20App:ana%40ejemplo.com?secret=JBSWY3DPEHPK3PXP&issuer=Mi%20App"
            "&algorithm=SHA1&digits=6&period=30")


if __name__ == "__main__":
    unittest.main()
