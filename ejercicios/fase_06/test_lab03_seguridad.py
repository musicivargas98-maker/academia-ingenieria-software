import base64
import hashlib
import hmac
import json
import sqlite3
import unittest

from lab03_seguridad import (CadenaAuditoria, LimitadorLogin, PermisoDenegado, STRIDE, TokenInvalido,
                             amenazas_stride, auditar_cabeceras, b64url_codificar, b64url_decodificar,
                             consulta_segura, detectar_secretos, entropia_shannon, escapar_html, escapar_like,
                             firmar_token, hash_password, hotp, modelo_amenazas, necesita_rehash, nivel_riesgo,
                             problemas_password, ruta_segura, totp, verificar_password, verificar_token,
                             verificar_totp)

K = b"clave-secreta-de-prueba"


class TestBase64Url(unittest.TestCase):
    def test_sin_relleno_y_url_safe(self):
        self.assertEqual(b64url_codificar(b"\xfb\xff\xfe"), "-__-")
        self.assertEqual(b64url_codificar(b"a"), "YQ")
        self.assertEqual(b64url_codificar(b""), "")

    def test_ida_y_vuelta(self):
        for n in range(0, 40):
            d = bytes(range(n))
            self.assertEqual(b64url_decodificar(b64url_codificar(d)), d)

    def test_invalido(self):
        with self.assertRaises(ValueError):
            b64url_decodificar("a")           # longitud imposible
        with self.assertRaises(ValueError):
            b64url_decodificar("@@@@")


class TestToken(unittest.TestCase):
    def test_ida_y_vuelta(self):
        t = firmar_token({"sub": "ana", "rol": "admin"}, K, ahora=1000, ttl=60)
        c = verificar_token(t, K, 1030)
        self.assertEqual(c, {"sub": "ana", "rol": "admin", "iat": 1000, "exp": 1060})

    def test_determinista_y_estructura(self):
        a = firmar_token({"sub": "x"}, K, 5)
        self.assertEqual(a, firmar_token({"sub": "x"}, K, 5))
        cab, pay, firma = a.split(".")
        self.assertEqual(json.loads(b64url_decodificar(cab)), {"alg": "HS256", "typ": "JWT"})
        self.assertEqual(cab, b64url_codificar(b'{"alg":"HS256","typ":"JWT"}'))
        esperada = hmac.new(K, f"{cab}.{pay}".encode(), hashlib.sha256).digest()
        self.assertEqual(b64url_decodificar(firma), esperada)
        self.assertNotIn("=", a)

    def test_no_pisa_claves_presentes(self):
        t = firmar_token({"exp": 5000, "iat": 1}, K, 100, ttl=10)
        self.assertEqual(verificar_token(t, K, 200)["exp"], 5000)

    def test_expiracion(self):
        t = firmar_token({}, K, 0, ttl=10)
        verificar_token(t, K, 9)
        with self.assertRaises(TokenInvalido) as cm:
            verificar_token(t, K, 10)
        self.assertEqual(str(cm.exception), "expirado")

    def test_nbf(self):
        t = firmar_token({"nbf": 50}, K, 0, ttl=1000)
        with self.assertRaises(TokenInvalido) as cm:
            verificar_token(t, K, 49)
        self.assertEqual(str(cm.exception), "aun_no_valido")
        verificar_token(t, K, 50)

    def test_firma_incorrecta_y_manipulacion(self):
        t = firmar_token({"rol": "usuario"}, K, 0)
        with self.assertRaises(TokenInvalido) as cm:
            verificar_token(t, b"otra", 1)
        self.assertEqual(str(cm.exception), "firma")
        cab, pay, fir = t.split(".")
        pay2 = b64url_codificar(json.dumps({"rol": "admin", "iat": 0, "exp": 3600}, separators=(",", ":"), sort_keys=True).encode())
        with self.assertRaises(TokenInvalido) as cm:
            verificar_token(f"{cab}.{pay2}.{fir}", K, 1)
        self.assertEqual(str(cm.exception), "firma")

    def test_ataque_alg_none(self):
        cab = b64url_codificar(b'{"alg":"none","typ":"JWT"}')
        pay = b64url_codificar(b'{"rol":"admin"}')
        for token in (f"{cab}.{pay}.", f"{cab}.{pay}.AAAA"):
            with self.assertRaises(TokenInvalido) as cm:
                verificar_token(token, K, 0)
            self.assertEqual(str(cm.exception), "algoritmo")

    def test_otro_algoritmo(self):
        cab = b64url_codificar(b'{"alg":"HS512","typ":"JWT"}')
        pay = b64url_codificar(b'{}')
        with self.assertRaises(TokenInvalido) as cm:
            verificar_token(f"{cab}.{pay}.xx", K, 0)
        self.assertEqual(str(cm.exception), "algoritmo")

    def test_formato(self):
        for t in ["", "a.b", "a.b.c.d", "!!.@@.##", None, 42,
                  b64url_codificar(b"[1]") + "." + b64url_codificar(b"{}") + ".AA",
                  b64url_codificar(b"{}") + "." + b64url_codificar(b"no es json") + ".AA"]:
            with self.assertRaises(TokenInvalido) as cm:
                verificar_token(t, K, 0)
            self.assertEqual(str(cm.exception), "formato", t)

    def test_la_firma_se_verifica_antes_que_la_fecha(self):
        t = firmar_token({}, K, 0, ttl=1)
        with self.assertRaises(TokenInvalido) as cm:
            verificar_token(t, b"mala", 999)
        self.assertEqual(str(cm.exception), "firma")


class TestOTP(unittest.TestCase):
    S = b"12345678901234567890"

    def test_vectores_rfc4226(self):
        esperados = ["755224", "287082", "359152", "969429", "338314", "254676", "287922", "162583", "399871", "520489"]
        self.assertEqual([hotp(self.S, c) for c in range(10)], esperados)

    def test_vectores_rfc6238(self):
        casos = {59: "94287082", 1111111109: "07081804", 1111111111: "14050471",
                 1234567890: "89005924", 2000000000: "69279037", 20000000000: "65353130"}
        for t, cod in casos.items():
            self.assertEqual(totp(self.S, t, digitos=8), cod, t)

    def test_ceros_a_la_izquierda_y_longitud(self):
        for c in range(200):
            self.assertEqual(len(hotp(self.S, c)), 6)
        self.assertEqual(len(totp(self.S, 59, digitos=8)), 8)
        self.assertEqual(totp(self.S, 1111111109, digitos=8)[0], "0")

    def test_paso(self):
        self.assertEqual(totp(self.S, 29), totp(self.S, 0))
        self.assertNotEqual(totp(self.S, 30), totp(self.S, 29))
        self.assertEqual(totp(self.S, 119, paso=60), hotp(self.S, 1))

    def test_ventana(self):
        t = 1_000_000
        cod = totp(self.S, t)
        self.assertTrue(verificar_totp(self.S, cod, t))
        self.assertTrue(verificar_totp(self.S, cod, t + 30))
        self.assertTrue(verificar_totp(self.S, cod, t - 30))
        self.assertFalse(verificar_totp(self.S, cod, t + 90))
        self.assertTrue(verificar_totp(self.S, cod, t + 90, ventana=3))
        self.assertFalse(verificar_totp(self.S, "000000", t, ventana=0) and cod != "000000")
        self.assertFalse(verificar_totp(self.S, "12345", t))

    def test_verificar_acepta_int(self):
        t = 2_000_000
        self.assertTrue(verificar_totp(self.S, int(totp(self.S, t)), t) or totp(self.S, t).startswith("0"))

    def test_tiempo_cerca_de_cero(self):
        self.assertTrue(verificar_totp(self.S, totp(self.S, 5), 5, ventana=2))


class TestPassword(unittest.TestCase):
    IT = 1000

    def test_formato_y_verificacion(self):
        h = hash_password("hunter2hunter2", sal=b"0123456789abcdef", iteraciones=self.IT)
        esquema, algo, it, sal, dk = h.split("$")
        self.assertEqual((esquema, algo, it), ("pbkdf2", "sha256", "1000"))
        self.assertEqual(b64url_decodificar(sal), b"0123456789abcdef")
        self.assertEqual(b64url_decodificar(dk), hashlib.pbkdf2_hmac("sha256", b"hunter2hunter2", b"0123456789abcdef", 1000, 32))
        self.assertTrue(verificar_password("hunter2hunter2", h))
        self.assertFalse(verificar_password("hunter2hunter3", h))
        self.assertFalse(verificar_password("", h))

    def test_sal_aleatoria_por_defecto(self):
        a = hash_password("misma", iteraciones=self.IT)
        b = hash_password("misma", iteraciones=self.IT)
        self.assertNotEqual(a, b)
        self.assertTrue(verificar_password("misma", a) and verificar_password("misma", b))
        self.assertEqual(len(b64url_decodificar(a.split("$")[3])), 16)

    def test_formato_roto_nunca_lanza(self):
        for x in ["", "basura", "a$b$c", "md5$sha256$1$aa$bb", "pbkdf2$sha256$x$aa$bb", "pbkdf2$sha256$10$@@$@@", None]:
            self.assertFalse(verificar_password("x", x))

    def test_unicode(self):
        h = hash_password("contraseña-ñandú-🔑", iteraciones=self.IT)
        self.assertTrue(verificar_password("contraseña-ñandú-🔑", h))

    def test_rehash(self):
        h = hash_password("x" * 12, iteraciones=1000)
        self.assertTrue(necesita_rehash(h, 600_000))
        self.assertFalse(necesita_rehash(h, 1000))
        self.assertFalse(necesita_rehash(h, 500))
        self.assertTrue(necesita_rehash("legacy", 1000))
        self.assertTrue(necesita_rehash("bcrypt$sha256$99999999$a$b", 1000))

    def test_problemas(self):
        self.assertEqual(problemas_password("correcto-caballo-bateria"), [])
        self.assertEqual(problemas_password("corta"), ["corta"])
        self.assertEqual(problemas_password("Password"), ["corta", "comun"])
        self.assertEqual(problemas_password("ana-es-genial-123", "Ana"), ["contiene_usuario"])
        self.assertEqual(problemas_password("ab", "ab"), ["corta"])           # usuario < 3 chars no cuenta
        self.assertEqual(problemas_password("aaaaaaaaaaaaaaaa"), ["repetitiva"])
        self.assertEqual(problemas_password("xxxxxxxxxxxxxxxxxxxxxxx"), ["repetitiva"])
        self.assertEqual(problemas_password("letmein"), ["corta", "comun"])
        self.assertEqual(problemas_password("1234567890ab"), [])

    def test_limitador(self):
        lim = LimitadorLogin(max_fallos=3, bloqueo=60, tope=300)
        for _ in range(2):
            lim.registrar("ip1", False, 0)
        self.assertTrue(lim.permitido("ip1", 0))
        lim.registrar("ip1", False, 0)                 # 3er fallo -> bloqueo 60
        self.assertFalse(lim.permitido("ip1", 59))
        self.assertTrue(lim.permitido("ip1", 60))
        self.assertTrue(lim.permitido("ip2", 0))       # otras claves no se ven afectadas
        lim.registrar("ip1", False, 10)                # estaba bloqueada: no suma
        for _ in range(3):
            lim.registrar("ip1", False, 100)           # 2o bloqueo -> 120 s
        self.assertFalse(lim.permitido("ip1", 219))
        self.assertTrue(lim.permitido("ip1", 220))
        for _ in range(3):
            lim.registrar("ip1", False, 300)           # 3er bloqueo -> 240
        self.assertFalse(lim.permitido("ip1", 539))
        for _ in range(3):
            lim.registrar("ip1", False, 600)           # 4o -> 480 pero tope 300
        self.assertFalse(lim.permitido("ip1", 899))
        self.assertTrue(lim.permitido("ip1", 900))

    def test_limitador_exito_reinicia(self):
        lim = LimitadorLogin(max_fallos=3, bloqueo=60)
        lim.registrar("u", False, 0)
        lim.registrar("u", False, 0)
        lim.registrar("u", True, 0)
        lim.registrar("u", False, 0)
        lim.registrar("u", False, 0)
        self.assertTrue(lim.permitido("u", 0))         # solo 2 fallos desde el reinicio


class TestSecretos(unittest.TestCase):
    def test_entropia(self):
        self.assertEqual(entropia_shannon(""), 0.0)
        self.assertEqual(entropia_shannon("aaaa"), 0.0)
        self.assertAlmostEqual(entropia_shannon("abab"), 1.0)
        self.assertAlmostEqual(entropia_shannon("abcd"), 2.0)
        self.assertGreater(entropia_shannon("q8Zr3Lw0Xk9JvT2pN5mB"), 4.0)

    def test_reglas_conocidas(self):
        t = "\n".join([
            "x = 1",
            'aws = "AKIAIOSFODNN7EXAMPLE"',
            "token ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8",
            "-----BEGIN RSA PRIVATE KEY-----",
            "slack xoxb-1234567890-abcdefghij",
        ])
        self.assertEqual(detectar_secretos(t), [(2, "aws_access_key"), (3, "github_token"), (4, "clave_privada"), (5, "slack_token")])

    def test_alta_entropia_asignada(self):
        self.assertEqual(detectar_secretos('API_KEY = "q8Zr3Lw0Xk9JvT2pN5mB7c"'), [(1, "alta_entropia")])
        self.assertEqual(detectar_secretos("password: 'Xk9!vT2#pN5$mB7&cQ1r'"), [(1, "alta_entropia")])

    def test_falsos_positivos_evitados(self):
        for t in ['password = "aaaaaaaaaaaaaaaaaaaa"', 'nombre = "q8Zr3Lw0Xk9JvT2pN5mB7c"', 'token = "corto"',
                  'secret = os.environ["SECRET_KEY"]', "AKIA-no-es-una-clave", "ghp_corto"]:
            self.assertEqual(detectar_secretos(t), [], t)

    def test_varias_en_la_misma_linea_y_vacio(self):
        self.assertEqual(detectar_secretos(""), [])
        r = detectar_secretos('k = "AKIAIOSFODNN7EXAMPLE"; api_key = "q8Zr3Lw0Xk9JvT2pN5mB7c"')
        self.assertEqual(r, [(1, "aws_access_key"), (1, "alta_entropia")])


class TestRutasSqlHtml(unittest.TestCase):
    def test_ruta_segura_ok(self):
        self.assertEqual(ruta_segura("/srv/datos", "a/b.txt"), "/srv/datos/a/b.txt")
        self.assertEqual(ruta_segura("/srv/datos/", "./a//b/../c.txt"), "/srv/datos/a/c.txt")
        self.assertEqual(ruta_segura("/srv/datos", "a\\b.txt"), "/srv/datos/a/b.txt")
        self.assertEqual(ruta_segura("/srv/datos", "."), "/srv/datos")

    def test_ruta_segura_ataques(self):
        for s in ["../etc/passwd", "a/../../etc/passwd", "..", "/etc/passwd", "..\\..\\windows", "C:\\windows\\x",
                  "a\x00.txt", "a/b/../../..", "../datos-secretos/x", "../datos2"]:
            with self.assertRaises(PermisoDenegado, msg=s):
                ruta_segura("/srv/datos", s)

    def test_prefijo_engananoso(self):
        with self.assertRaises(PermisoDenegado):
            ruta_segura("/srv/datos", "../datos-secretos/clave")
        self.assertEqual(ruta_segura("/srv/datos", "../datos/ok"), "/srv/datos/ok")

    def test_sqli(self):
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE usuarios (id INTEGER PRIMARY KEY, nombre TEXT, rol TEXT)")
        con.executemany("INSERT INTO usuarios (nombre, rol) VALUES (?, ?)", [("ana", "admin"), ("beto", "user"), ("x' OR '1'='1", "raro")])
        # La version INSEGURA (para ver el ataque):
        inseguro = con.execute("SELECT id, nombre, rol FROM usuarios WHERE nombre = 'zzz' OR '1'='1'").fetchall()
        self.assertEqual(len(inseguro), 3)
        self.assertEqual(consulta_segura(con, "ana"), [(1, "ana", "admin")])
        self.assertEqual(consulta_segura(con, "' OR '1'='1"), [])
        self.assertEqual(consulta_segura(con, "x' OR '1'='1"), [(3, "x' OR '1'='1", "raro")])   # literal, no logica
        self.assertEqual(consulta_segura(con, "'; DROP TABLE usuarios; --"), [])
        self.assertEqual(len(con.execute("SELECT * FROM usuarios").fetchall()), 3)

    def test_like(self):
        self.assertEqual(escapar_like("100%_off\\"), "100\\%\\_off\\\\")
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE t (s TEXT)")
        con.executemany("INSERT INTO t VALUES (?)", [("100%",), ("1000",), ("a_b",), ("axb",)])
        r = con.execute("SELECT s FROM t WHERE s LIKE ? ESCAPE '\\' ORDER BY s", (escapar_like("100%") + "%",)).fetchall()
        self.assertEqual(r, [("100%",)])
        r = con.execute("SELECT s FROM t WHERE s LIKE ? ESCAPE '\\'", (escapar_like("a_b"),)).fetchall()
        self.assertEqual(r, [("a_b",)])
        self.assertEqual(escapar_like("x#%", escape="#"), "x##" + "#%")

    def test_html(self):
        self.assertEqual(escapar_html("<script>alert('x')</script>"), "&lt;script&gt;alert(&#x27;x&#x27;)&lt;/script&gt;")
        self.assertEqual(escapar_html('a&b "c"'), "a&amp;b &quot;c&quot;")
        self.assertEqual(escapar_html("&lt;"), "&amp;lt;")
        self.assertEqual(escapar_html(""), "")


class TestCabecerasAmenazas(unittest.TestCase):
    BUENAS = {"Strict-Transport-Security": "max-age=31536000; includeSubDomains", "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'",
              "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Server": "mi-api"}

    def test_buenas(self):
        self.assertEqual(auditar_cabeceras(self.BUENAS), [])

    def test_vacias(self):
        self.assertEqual(auditar_cabeceras({}), ["sin_hsts", "sin_csp", "sin_nosniff", "sin_antiframe", "sin_referrer"])

    def test_hsts_corto(self):
        h = dict(self.BUENAS, **{"strict-transport-security": "max-age=100"})
        h.pop("Strict-Transport-Security")
        self.assertEqual(auditar_cabeceras(h), ["sin_hsts"])

    def test_csp_insegura(self):
        for csp in ["script-src 'self' 'unsafe-inline'; frame-ancestors 'none'", "default-src *; frame-ancestors 'none'", "script-src 'unsafe-eval'; frame-ancestors 'none'"]:
            self.assertEqual(auditar_cabeceras(dict(self.BUENAS, **{"Content-Security-Policy": csp})), ["csp_insegura"], csp)

    def test_antiframe_por_xfo(self):
        h = dict(self.BUENAS, **{"Content-Security-Policy": "default-src 'self'", "X-Frame-Options": "deny"})
        self.assertEqual(auditar_cabeceras(h), [])
        h["X-Frame-Options"] = "ALLOW-FROM x"
        self.assertEqual(auditar_cabeceras(h), ["sin_antiframe"])

    def test_nosniff_y_servidor(self):
        h = dict(self.BUENAS, **{"x-content-type-options": "otro"})
        h.pop("X-Content-Type-Options")
        self.assertEqual(auditar_cabeceras(h), ["sin_nosniff"])
        for srv in ({"Server": "nginx/1.18.0"}, {"X-Powered-By": "PHP/8.1"}, {"Server": "Apache 2.4"}):
            self.assertEqual(auditar_cabeceras(dict(self.BUENAS, **srv)), ["revela_servidor"], srv)

    def test_stride(self):
        self.assertEqual(amenazas_stride("entidad"), ["S", "R"])
        self.assertEqual(amenazas_stride("proceso"), list("STRIDE"))
        self.assertEqual(amenazas_stride("almacen"), ["T", "R", "I", "D"])
        self.assertEqual(amenazas_stride("flujo"), ["T", "I", "D"])
        with self.assertRaises(ValueError):
            amenazas_stride("nube")
        self.assertEqual(set(STRIDE), set("STRIDE"))

    def test_modelo(self):
        r = modelo_amenazas([("Usuario", "entidad"), ("API", "proceso"), ("BD", "almacen"), ("HTTPS", "flujo")])
        self.assertEqual(len(r), 2 + 6 + 4 + 3)
        self.assertEqual(r[:3], [("Usuario", "S"), ("Usuario", "R"), ("API", "S")])
        self.assertEqual(r[-3:], [("HTTPS", "T"), ("HTTPS", "I"), ("HTTPS", "D")])
        self.assertEqual(modelo_amenazas([]), [])

    def test_riesgo(self):
        self.assertEqual(nivel_riesgo(1, 4), "bajo")
        self.assertEqual(nivel_riesgo(2, 4), "medio")
        self.assertEqual(nivel_riesgo(3, 3), "medio")
        self.assertEqual(nivel_riesgo(2, 5), "alto")
        self.assertEqual(nivel_riesgo(3, 5), "alto")
        self.assertEqual(nivel_riesgo(4, 4), "critico")
        self.assertEqual(nivel_riesgo(5, 5), "critico")
        for p, i in [(0, 3), (3, 6)]:
            with self.assertRaises(ValueError):
                nivel_riesgo(p, i)


class TestAuditoria(unittest.TestCase):
    def lleno(self):
        c = CadenaAuditoria()
        for t in ["login ana", "borra fichero", "logout ana", "login beto"]:
            c.agregar(t)
        return c

    def test_valor_exacto_y_encadenado(self):
        c = CadenaAuditoria()
        h1 = c.agregar("a")
        self.assertEqual(h1, hashlib.sha256(("0" * 64 + "|a").encode()).hexdigest())
        h2 = c.agregar("b")
        self.assertEqual(h2, hashlib.sha256((h1 + "|b").encode()).hexdigest())
        self.assertEqual(c.entradas, [["a", h1], ["b", h2]])

    def test_intacta(self):
        self.assertIsNone(self.lleno().verificar())
        self.assertIsNone(CadenaAuditoria().verificar())

    def test_detecta_cambio_de_texto(self):
        c = self.lleno()
        c.entradas[1][0] = "no borro nada"
        self.assertEqual(c.verificar(), 1)

    def test_detecta_cambio_recalculando_hash_propio(self):
        c = self.lleno()
        c.entradas[1][0] = "x"
        c.entradas[1][1] = hashlib.sha256((c.entradas[0][1] + "|x").encode()).hexdigest()
        self.assertEqual(c.verificar(), 2)       # el atacante tendria que rehacer TODA la cadena posterior

    def test_detecta_borrado_y_reordenado(self):
        c = self.lleno()
        del c.entradas[1]
        self.assertEqual(c.verificar(), 1)
        d = self.lleno()
        d.entradas[0], d.entradas[1] = d.entradas[1], d.entradas[0]
        self.assertEqual(d.verificar(), 0)

    def test_truncar_el_final_no_se_detecta(self):
        """Limite conocido: un hash encadenado no detecta que quiten las ULTIMAS entradas; por eso se
        publica/ancla periodicamente el ultimo hash fuera del sistema."""
        c = self.lleno()
        c.entradas.pop()
        self.assertIsNone(c.verificar())


if __name__ == "__main__":
    unittest.main()
