import ipaddress
import random
import struct
import unittest

from lab05_redes import (
    ErrorHTTP, Peticion, checksum_internet, construir_consulta,
    construir_respuesta, cwnd_tahoe, codificar_nombre, decodificar_nombre,
    ejecutar_eventos, es_privada, go_back_n, info_subred, int_a_ip,
    ip_a_int, ip_en_cidr, mascara, parsear_cidr, parsear_peticion,
    parsear_respuesta, repeticion_selectiva, ruta_mas_especifica,
    subdividir, tipo_mime, transicion, verificar_checksum,
)


class TestIPv4(unittest.TestCase):
    def test_roundtrip_y_valores(self):
        self.assertEqual(ip_a_int("0.0.0.0"), 0)
        self.assertEqual(ip_a_int("192.168.1.10"), 3232235786)
        self.assertEqual(ip_a_int("255.255.255.255"), 2 ** 32 - 1)
        self.assertEqual(int_a_ip(3232235786), "192.168.1.10")
        rnd = random.Random(3)
        for _ in range(200):
            n = rnd.randrange(2 ** 32)
            self.assertEqual(ip_a_int(int_a_ip(n)), n)
            self.assertEqual(ip_a_int(int_a_ip(n)), int(ipaddress.IPv4Address(n)))

    def test_ips_invalidas(self):
        for ip in ("", "1.2.3", "1.2.3.4.5", "256.0.0.1", "1.2.3.-4", "a.b.c.d",
                   "01.2.3.4", "1.2.3.04", " 1.2.3.4", "1.2.3.4 ", "1..2.3", "+1.2.3.4", "1.2.3.٤"):
            with self.assertRaises(ValueError, msg=repr(ip)):
                ip_a_int(ip)
        for n in (-1, 2 ** 32):
            with self.assertRaises(ValueError):
                int_a_ip(n)

    def test_mascara(self):
        self.assertEqual(mascara(0), 0)
        self.assertEqual(mascara(8), 0xFF000000)
        self.assertEqual(mascara(24), 0xFFFFFF00)
        self.assertEqual(mascara(32), 0xFFFFFFFF)
        for p in (-1, 33):
            with self.assertRaises(ValueError):
                mascara(p)

    def test_parsear_cidr(self):
        self.assertEqual(parsear_cidr("10.1.2.3/8"), (ip_a_int("10.1.2.3"), 8))
        for malo in ("10.0.0.0", "10.0.0.0/33", "10.0.0.0/-1", "10.0.0.0/x", "10.0.0/8", "10.0.0.0/8/8", "10.0.0.0/"):
            with self.assertRaises(ValueError, msg=malo):
                parsear_cidr(malo)

    def test_info_subred_24(self):
        self.assertEqual(info_subred("192.168.1.77/24"), {
            "red": "192.168.1.0", "broadcast": "192.168.1.255", "mascara": "255.255.255.0",
            "primera": "192.168.1.1", "ultima": "192.168.1.254", "hosts": 254})

    def test_info_subred_otros_prefijos(self):
        i = info_subred("172.16.5.130/26")
        self.assertEqual((i["red"], i["broadcast"], i["hosts"]), ("172.16.5.128", "172.16.5.191", 62))
        self.assertEqual(info_subred("10.0.0.0/8")["hosts"], 2 ** 24 - 2)
        self.assertEqual(info_subred("0.0.0.0/0")["hosts"], 2 ** 32 - 2)
        i30 = info_subred("10.0.0.4/30")
        self.assertEqual((i30["primera"], i30["ultima"], i30["hosts"]), ("10.0.0.5", "10.0.0.6", 2))

    def test_info_subred_31_y_32(self):
        i = info_subred("10.0.0.2/31")
        self.assertEqual((i["red"], i["primera"], i["ultima"], i["broadcast"], i["hosts"]),
                         ("10.0.0.2", "10.0.0.2", "10.0.0.3", "10.0.0.3", 2))
        j = info_subred("8.8.8.8/32")
        self.assertEqual((j["primera"], j["ultima"], j["hosts"]), ("8.8.8.8", "8.8.8.8", 1))

    def test_info_subred_contra_stdlib(self):
        rnd = random.Random(4)
        for _ in range(100):
            p = rnd.randint(1, 30)
            ip = int_a_ip(rnd.randrange(2 ** 32))
            red = ipaddress.ip_network(f"{ip}/{p}", strict=False)
            i = info_subred(f"{ip}/{p}")
            self.assertEqual(i["red"], str(red.network_address))
            self.assertEqual(i["broadcast"], str(red.broadcast_address))
            self.assertEqual(i["hosts"], red.num_addresses - 2)
            self.assertEqual(i["mascara"], str(red.netmask))

    def test_ip_en_cidr(self):
        self.assertTrue(ip_en_cidr("192.168.1.200", "192.168.1.0/24"))
        self.assertFalse(ip_en_cidr("192.168.2.1", "192.168.1.0/24"))
        self.assertTrue(ip_en_cidr("1.2.3.4", "0.0.0.0/0"))
        self.assertTrue(ip_en_cidr("1.2.3.4", "1.2.3.4/32"))
        self.assertFalse(ip_en_cidr("1.2.3.5", "1.2.3.4/32"))
        self.assertTrue(ip_en_cidr("10.0.0.75", "10.0.0.77/29"))    # la base no está normalizada (red 10.0.0.72)
        self.assertFalse(ip_en_cidr("10.0.0.3", "10.0.0.77/29"))

    def test_subdividir(self):
        self.assertEqual(subdividir("192.168.1.0/24", 26),
                         ["192.168.1.0/26", "192.168.1.64/26", "192.168.1.128/26", "192.168.1.192/26"])
        self.assertEqual(subdividir("10.0.0.0/30", 30), ["10.0.0.0/30"])
        self.assertEqual(len(subdividir("10.0.0.0/16", 24)), 256)
        self.assertEqual(subdividir("10.0.0.9/31", 32), ["10.0.0.8/32", "10.0.0.9/32"])
        for nuevo in (23, 33):
            with self.assertRaises(ValueError):
                subdividir("10.0.0.0/24", nuevo)

    def test_es_privada(self):
        for ip in ("10.0.0.1", "10.255.255.255", "172.16.0.1", "172.31.255.255", "192.168.0.1"):
            self.assertTrue(es_privada(ip), ip)
        for ip in ("11.0.0.1", "172.15.255.255", "172.32.0.0", "192.169.0.1", "8.8.8.8"):
            self.assertFalse(es_privada(ip), ip)

    def test_longest_prefix_match(self):
        tabla = [("0.0.0.0/0", "gateway"), ("10.0.0.0/8", "vpn"),
                 ("10.1.0.0/16", "oficina"), ("10.1.2.0/24", "lab")]
        self.assertEqual(ruta_mas_especifica(tabla, "10.1.2.3"), "lab")
        self.assertEqual(ruta_mas_especifica(tabla, "10.1.9.9"), "oficina")
        self.assertEqual(ruta_mas_especifica(tabla, "10.9.9.9"), "vpn")
        self.assertEqual(ruta_mas_especifica(tabla, "8.8.8.8"), "gateway")
        self.assertIsNone(ruta_mas_especifica([("10.0.0.0/8", "x")], "11.0.0.1"))
        self.assertIsNone(ruta_mas_especifica([], "1.1.1.1"))


class TestChecksum(unittest.TestCase):
    def test_ejemplo_rfc1071(self):
        self.assertEqual(checksum_internet(bytes.fromhex("0001f203f4f5f6f7")), 0x220D)

    def test_cabecera_ipv4(self):
        cab = bytes.fromhex("4500007300004000" "4011" "0000" "c0a80001c0a800c7")
        self.assertEqual(checksum_internet(cab), 0xB861)

    def test_longitud_impar_y_vacio(self):
        self.assertEqual(checksum_internet(b""), 0xFFFF)
        self.assertEqual(checksum_internet(b"\x12"), checksum_internet(b"\x12\x00"))
        self.assertEqual(checksum_internet(b"\x00\x00"), 0xFFFF)

    def test_acarreo_circular(self):
        self.assertEqual(checksum_internet(b"\xff\xff\x00\x01"), 0xFFFE)
        self.assertEqual(checksum_internet(b"\xff\xff\xff\xff"), 0x0000)

    def test_verificar(self):
        datos = b"hola redes!"
        c = checksum_internet(datos)
        self.assertTrue(verificar_checksum(datos, c))
        self.assertFalse(verificar_checksum(datos, c ^ 1))
        self.assertFalse(verificar_checksum(b"hola redes?", c))

    def test_detecta_un_bit_volteado(self):
        rnd = random.Random(9)
        for _ in range(100):
            datos = bytes(rnd.randrange(256) for _ in range(rnd.randint(2, 40)))
            c = checksum_internet(datos)
            i, bit = rnd.randrange(len(datos)), rnd.randrange(8)
            roto = bytearray(datos)
            roto[i] ^= 1 << bit
            self.assertTrue(verificar_checksum(datos, c))
            self.assertFalse(verificar_checksum(bytes(roto), c))

    def test_no_modifica_entrada(self):
        b = bytearray(b"abc")
        checksum_internet(bytes(b))
        self.assertEqual(b, bytearray(b"abc"))


class TestHTTPParser(unittest.TestCase):
    def test_get_simple(self):
        p = parsear_peticion(b"GET /index.html HTTP/1.1\r\nHost: ejemplo.com\r\nAccept: */*\r\n\r\n")
        self.assertIsInstance(p, Peticion)
        self.assertEqual((p.metodo, p.ruta, p.version), ("GET", "/index.html", "HTTP/1.1"))
        self.assertEqual(p.cabeceras, {"host": "ejemplo.com", "accept": "*/*"})
        self.assertEqual((p.cuerpo, p.query), (b"", {}))

    def test_query_string(self):
        p = parsear_peticion(b"GET /buscar?q=hola+mundo&n=5&vacio=&acento=%C3%B1 HTTP/1.1\r\nHost: x\r\n\r\n")
        self.assertEqual(p.ruta, "/buscar")
        self.assertEqual(p.query, {"q": "hola mundo", "n": "5", "vacio": "", "acento": "ñ"})

    def test_post_con_cuerpo(self):
        raw = b"POST /api HTTP/1.1\r\nHost: x\r\nContent-Length: 11\r\n\r\nhola mundo!EXTRA"
        p = parsear_peticion(raw)
        self.assertEqual(p.cuerpo, b"hola mundo!")

    def test_cuerpo_incompleto(self):
        with self.assertRaises(ErrorHTTP) as cm:
            parsear_peticion(b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: 10\r\n\r\nabc")
        self.assertEqual(cm.exception.args[0], 400)

    def test_cabeceras_normalizadas_y_repetidas(self):
        p = parsear_peticion(b"GET / HTTP/1.1\r\nHOST:   x  \r\nX-A: 1\r\nx-a: 2\r\n\r\n")
        self.assertEqual(p.cabeceras["host"], "x")
        self.assertEqual(p.cabeceras["x-a"], "1, 2")

    def test_http_10_no_exige_host(self):
        p = parsear_peticion(b"GET / HTTP/1.0\r\n\r\n")
        self.assertEqual(p.version, "HTTP/1.0")

    def test_errores_400(self):
        malas = [
            b"",                                              # vacía
            b"GET / HTTP/1.1\r\nHost: x\r\n",                 # sin línea en blanco final
            b"GET /\r\nHost: x\r\n\r\n",                      # faltan campos
            b"GET / HTTP/1.1 extra\r\nHost: x\r\n\r\n",       # sobran campos
            b"get / HTTP/1.1\r\nHost: x\r\n\r\n",             # método en minúsculas
            b"GET index.html HTTP/1.1\r\nHost: x\r\n\r\n",    # ruta sin '/'
            b"GET / FTP/1.1\r\nHost: x\r\n\r\n",              # versión absurda
            b"GET / HTTP/1.1\r\n\r\n",                        # falta Host
            b"GET / HTTP/1.1\r\nHost x\r\n\r\n",              # cabecera sin ':'
            b"GET / HTTP/1.1\r\n: valor\r\nHost: x\r\n\r\n",  # nombre vacío
            b"GET / HTTP/1.1\r\nHost : x\r\n\r\n",            # espacio antes de ':'
            b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: abc\r\n\r\n",
            b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: -1\r\n\r\n",
            b"GET /\xff HTTP/1.1\r\nHost: x\r\n\r\n",         # no ASCII
        ]
        for raw in malas:
            with self.assertRaises(ErrorHTTP, msg=raw) as cm:
                parsear_peticion(raw)
            self.assertEqual(cm.exception.args[0], 400, raw)

    def test_version_no_soportada_505(self):
        for v in (b"HTTP/2.0", b"HTTP/0.9", b"HTTP/3"):
            with self.assertRaises(ErrorHTTP) as cm:
                parsear_peticion(b"GET / " + v + b"\r\nHost: x\r\n\r\n")
            self.assertEqual(cm.exception.args[0], 505, v)


class TestHTTPRespuesta(unittest.TestCase):
    @staticmethod
    def partir(raw):
        cab, _, cuerpo = raw.partition(b"\r\n\r\n")
        lineas = cab.decode().split("\r\n")
        return lineas[0], dict(l.split(": ", 1) for l in lineas[1:]), cuerpo

    def test_200_basico(self):
        raw = construir_respuesta(200, b"hola")
        estado, cab, cuerpo = self.partir(raw)
        self.assertEqual(estado, "HTTP/1.1 200 OK")
        self.assertEqual(cab, {"Content-Length": "4", "Connection": "close"})
        self.assertEqual(cuerpo, b"hola")
        self.assertTrue(raw.endswith(b"\r\n\r\nhola"))

    def test_frases(self):
        for cod, frase in ((404, "Not Found"), (500, "Internal Server Error"), (400, "Bad Request"),
                           (403, "Forbidden"), (405, "Method Not Allowed"), (301, "Moved Permanently")):
            self.assertEqual(self.partir(construir_respuesta(cod))[0], f"HTTP/1.1 {cod} {frase}")
        self.assertEqual(self.partir(construir_respuesta(299))[0], "HTTP/1.1 299 Unknown")

    def test_cabeceras_propias_y_orden(self):
        raw = construir_respuesta(200, b"x", {"Content-Type": "text/plain", "X-Id": "7"})
        _, cab, _ = self.partir(raw)
        self.assertEqual(list(cab), ["Content-Type", "X-Id", "Content-Length", "Connection"])

    def test_no_duplica_cabeceras_aunque_cambie_la_capitalizacion(self):
        raw = construir_respuesta(200, b"abc", {"content-length": "3", "CONNECTION": "keep-alive"})
        cabecera = raw.partition(b"\r\n\r\n")[0].lower()
        self.assertEqual(cabecera.count(b"content-length"), 1)
        self.assertEqual(cabecera.count(b"connection"), 1)
        self.assertIn(b"keep-alive", cabecera)

    def test_204_y_304_sin_cuerpo(self):
        for cod in (204, 304):
            raw = construir_respuesta(cod, b"ignorado")
            _, cab, cuerpo = self.partir(raw)
            self.assertEqual(cuerpo, b"")
            self.assertNotIn("Content-Length", cab)

    def test_cuerpo_binario_y_vacio(self):
        datos = bytes(range(256))
        self.assertEqual(construir_respuesta(200, datos).partition(b"\r\n\r\n")[2], datos)
        self.assertEqual(self.partir(construir_respuesta(404))[1]["Content-Length"], "0")

    def test_validaciones(self):
        for cod in (99, 600, 0, -5):
            with self.assertRaises(ValueError):
                construir_respuesta(cod)
        with self.assertRaises(TypeError):
            construir_respuesta(200, "texto")

    def test_no_modifica_el_dict_del_llamador(self):
        cab = {"X": "1"}
        construir_respuesta(200, b"", cab)
        self.assertEqual(cab, {"X": "1"})

    def test_ida_y_vuelta_con_el_parser(self):
        cuerpo = b"x" * 1000
        raw = (b"POST /subir HTTP/1.1\r\nHost: h\r\nContent-Length: 1000\r\n\r\n" + cuerpo)
        self.assertEqual(parsear_peticion(raw).cuerpo, cuerpo)

    def test_tipo_mime(self):
        casos = {"/a/index.html": "text/html; charset=utf-8", "estilo.CSS": "text/css; charset=utf-8",
                 "app.js": "text/javascript; charset=utf-8", "datos.json": "application/json",
                 "foto.JPG": "image/jpeg", "foto.jpeg": "image/jpeg", "logo.png": "image/png",
                 "a.gif": "image/gif", "i.svg": "image/svg+xml", "favicon.ico": "image/x-icon",
                 "doc.pdf": "application/pdf", "notas.txt": "text/plain; charset=utf-8",
                 "archivo.zip": "application/octet-stream", "LICENSE": "application/octet-stream",
                 "/dir.con.punto/LICENSE": "application/octet-stream", "a.tar.gz": "application/octet-stream"}
        for ruta, esperado in casos.items():
            self.assertEqual(tipo_mime(ruta), esperado, ruta)


# --- DNS: las respuestas se construyen a mano para no depender de tu código ---
def _nombre(n):
    return b"".join(bytes([len(p)]) + p.encode() for p in n.split(".")) + b"\x00"


def respuesta_dns(id_=0x1234, rcode=0, qr=True):
    cab = struct.pack("!HHHHHH", id_, (0x8180 if qr else 0x0100) | rcode, 1, 3, 0, 0)
    pregunta = _nombre("www.ejemplo.com") + struct.pack("!HH", 1, 1)
    # offset de 'www.ejemplo.com' = 12  → puntero 0xC00C
    cname = b"\xc0\x0c" + struct.pack("!HHIH", 5, 1, 300, 0)
    cname_rdata = b"\x03cdn" + b"\xc0\x10"                       # 'cdn.' + puntero a 'ejemplo.com' (offset 16)
    cname = b"\xc0\x0c" + struct.pack("!HHIH", 5, 1, 300, len(cname_rdata)) + cname_rdata
    a1 = b"\xc0\x0c" + struct.pack("!HHIH", 1, 1, 60, 4) + bytes([93, 184, 216, 34])
    aaaa = b"\xc0\x0c" + struct.pack("!HHIH", 28, 1, 120, 16) + ipaddress.IPv6Address("2606:2800:220:1::1").packed
    return cab + pregunta + cname + a1 + aaaa


class TestDNS(unittest.TestCase):
    def test_codificar_nombre(self):
        self.assertEqual(codificar_nombre("www.ejemplo.com"), b"\x03www\x07ejemplo\x03com\x00")
        self.assertEqual(codificar_nombre("a.com."), b"\x01a\x03com\x00")
        self.assertEqual(codificar_nombre(""), b"\x00")
        self.assertEqual(codificar_nombre("."), b"\x00")
        self.assertEqual(codificar_nombre("x" * 63 + ".com"), bytes([63]) + b"x" * 63 + b"\x03com\x00")

    def test_codificar_invalido(self):
        for malo in ("a..b", ".a", "x" * 64 + ".com", ".".join(["abcdefghi"] * 30)):
            with self.assertRaises(ValueError, msg=malo[:20]):
                codificar_nombre(malo)

    def test_decodificar_simple(self):
        datos = b"\xaa\xaa" + codificar_nombre("mail.ejemplo.org") + b"\xbb"
        self.assertEqual(decodificar_nombre(datos, 2), ("mail.ejemplo.org", len(datos) - 1))
        self.assertEqual(decodificar_nombre(b"\x00", 0), ("", 1))

    def test_decodificar_con_puntero(self):
        base = codificar_nombre("ejemplo.com")                   # en offset 0
        datos = base + b"\x03www\xc0\x00" + b"\xff"
        self.assertEqual(decodificar_nombre(datos, len(base)), ("www.ejemplo.com", len(datos) - 1))
        solo_puntero = base + b"\xc0\x00\xff"
        self.assertEqual(decodificar_nombre(solo_puntero, len(base)), ("ejemplo.com", len(base) + 2))

    def test_decodificar_ciclo_y_truncado(self):
        with self.assertRaises(ValueError):
            decodificar_nombre(b"\xc0\x00", 0)             # se apunta a sí mismo
        with self.assertRaises(ValueError):
            decodificar_nombre(b"\x03ab", 0)               # etiqueta truncada
        with self.assertRaises(ValueError):
            decodificar_nombre(b"\x03abc", 0)              # falta el 0 final
        with self.assertRaises(ValueError):
            decodificar_nombre(b"\xc0", 0)                 # puntero a medias
        with self.assertRaises(ValueError):
            decodificar_nombre(b"", 0)

    def test_ida_y_vuelta_nombres(self):
        for n in ("a.b", "www.universidad.edu.co", "x" * 63 + ".y"):
            self.assertEqual(decodificar_nombre(codificar_nombre(n), 0), (n, len(codificar_nombre(n))))

    def test_construir_consulta(self):
        q = construir_consulta("www.ejemplo.com", 0xBEEF)
        self.assertEqual(q[:12], struct.pack("!HHHHHH", 0xBEEF, 0x0100, 1, 0, 0, 0))
        self.assertEqual(q[12:], b"\x03www\x07ejemplo\x03com\x00" + struct.pack("!HH", 1, 1))
        q6 = construir_consulta("a.b", 1, tipo=28)
        self.assertEqual(q6[-4:], struct.pack("!HH", 28, 1))

    def test_parsear_respuesta(self):
        r = parsear_respuesta(respuesta_dns())
        self.assertEqual((r["id"], r["rcode"]), (0x1234, 0))
        cname, a, aaaa = r["respuestas"]
        self.assertEqual(cname, {"nombre": "www.ejemplo.com", "tipo": 5, "ttl": 300, "dato": "cdn.ejemplo.com"})
        self.assertEqual(a, {"nombre": "www.ejemplo.com", "tipo": 1, "ttl": 60, "dato": "93.184.216.34"})
        self.assertEqual(aaaa["dato"], "2606:2800:220:1::1")
        self.assertEqual(aaaa["ttl"], 120)

    def test_rcode_nxdomain(self):
        cab = struct.pack("!HHHHHH", 7, 0x8183, 1, 0, 0, 0)
        r = parsear_respuesta(cab + _nombre("no.existe") + struct.pack("!HH", 1, 1))
        self.assertEqual((r["rcode"], r["respuestas"]), (3, []))

    def test_tipo_desconocido_devuelve_bytes(self):
        cab = struct.pack("!HHHHHH", 1, 0x8180, 0, 1, 0, 0)
        reg = _nombre("a.b") + struct.pack("!HHIH", 16, 1, 5, 3) + b"\x02hi"
        self.assertEqual(parsear_respuesta(cab + reg)["respuestas"][0]["dato"], b"\x02hi")

    def test_respuestas_invalidas(self):
        validos = respuesta_dns()
        with self.assertRaises(ValueError):
            parsear_respuesta(b"\x00" * 5)
        with self.assertRaises(ValueError):
            parsear_respuesta(respuesta_dns(qr=False))        # es una consulta, no respuesta
        for corte in (20, 40, len(validos) - 3):
            with self.assertRaises(ValueError, msg=corte):
                parsear_respuesta(validos[:corte])

    def test_consulta_y_respuesta_comparten_id(self):
        q = construir_consulta("www.ejemplo.com", 0x1234)
        self.assertEqual(q[:2], respuesta_dns()[:2])


class TestTCP(unittest.TestCase):
    def test_handshake_cliente(self):
        self.assertEqual(ejecutar_eventos(["abrir_activo", "recv_SYN+ACK"]), ("ESTABLISHED", ["SYN", "ACK"]))

    def test_handshake_servidor(self):
        self.assertEqual(ejecutar_eventos(["abrir_pasivo", "recv_SYN", "recv_ACK"]), ("ESTABLISHED", ["SYN+ACK"]))

    def test_cierre_activo(self):
        ev = ["cerrar", "recv_ACK", "recv_FIN", "timeout"]
        self.assertEqual(ejecutar_eventos(ev, "ESTABLISHED"), ("CLOSED", ["FIN", "ACK"]))
        self.assertEqual(ejecutar_eventos(ev[:3], "ESTABLISHED")[0], "TIME_WAIT")

    def test_cierre_pasivo(self):
        self.assertEqual(ejecutar_eventos(["recv_FIN", "cerrar", "recv_ACK"], "ESTABLISHED"),
                         ("CLOSED", ["ACK", "FIN"]))

    def test_cierre_simultaneo(self):
        self.assertEqual(ejecutar_eventos(["cerrar", "recv_FIN", "recv_ACK", "timeout"], "ESTABLISHED"),
                         ("CLOSED", ["FIN", "ACK"]))
        self.assertEqual(transicion("FIN_WAIT_1", "recv_FIN+ACK"), ("TIME_WAIT", "ACK"))

    def test_apertura_simultanea(self):
        self.assertEqual(ejecutar_eventos(["abrir_activo", "recv_SYN", "recv_ACK"]),
                         ("ESTABLISHED", ["SYN", "SYN+ACK"]))

    def test_rst_y_timeouts(self):
        for e in ("ESTABLISHED", "FIN_WAIT_1", "FIN_WAIT_2", "CLOSE_WAIT", "CLOSING", "LAST_ACK", "SYN_SENT"):
            self.assertEqual(transicion(e, "recv_RST"), ("CLOSED", None), e)
        self.assertEqual(transicion("SYN_SENT", "timeout"), ("CLOSED", None))
        self.assertEqual(transicion("SYN_RCVD", "recv_RST"), ("LISTEN", None))

    def test_transiciones_ilegales(self):
        for estado, ev in (("CLOSED", "recv_SYN"), ("LISTEN", "recv_ACK"), ("ESTABLISHED", "abrir_activo"),
                           ("TIME_WAIT", "recv_FIN"), ("FIN_WAIT_2", "cerrar"), ("INVENTADO", "cerrar"),
                           ("CLOSED", "evento_raro")):
            with self.assertRaises(ValueError, msg=(estado, ev)):
                transicion(estado, ev)
        with self.assertRaises(ValueError):
            ejecutar_eventos(["abrir_activo", "recv_FIN"])


class TestVentanas(unittest.TestCase):
    def test_sin_perdidas(self):
        self.assertEqual(go_back_n(10, 4, set()), (10, 3))
        self.assertEqual(repeticion_selectiva(10, 4, set()), (10, 3))
        self.assertEqual(go_back_n(0, 3, set()), (0, 0))
        self.assertEqual(repeticion_selectiva(0, 3, {1}), (0, 0))

    def test_ejemplo_con_una_perdida(self):
        self.assertEqual(go_back_n(5, 4, {1}), (8, 2))
        self.assertEqual(repeticion_selectiva(5, 4, {1}), (6, 2))

    def test_perdida_en_el_ultimo(self):
        self.assertEqual(go_back_n(4, 4, {3}), (5, 2))
        self.assertEqual(repeticion_selectiva(4, 4, {3}), (5, 2))

    def test_perdida_en_el_primero_de_cada_ventana(self):
        self.assertEqual(go_back_n(6, 3, {0, 3}), (3 + 3 + 3 + 3, 4))
        self.assertEqual(repeticion_selectiva(6, 3, {0, 3}), (8, 4))

    def test_stop_and_wait(self):
        for perdidos in (set(), {0}, {2, 3}, {1, 4, 9}):
            esperado = 10 + len(perdidos)
            self.assertEqual(go_back_n(10, 1, perdidos)[0], esperado)
            self.assertEqual(repeticion_selectiva(10, 1, perdidos)[0], esperado)

    def test_ignora_perdidos_fuera_de_rango(self):
        self.assertEqual(go_back_n(3, 2, {50}), go_back_n(3, 2, set()))
        self.assertEqual(repeticion_selectiva(3, 2, {-1, 50}), repeticion_selectiva(3, 2, set()))

    def test_validacion(self):
        for f in (go_back_n, repeticion_selectiva):
            with self.assertRaises(ValueError):
                f(5, 0, set())

    def test_propiedades_aleatorias(self):
        rnd = random.Random(5)
        for _ in range(300):
            n = rnd.randint(1, 40)
            w = rnd.randint(1, 8)
            perdidos = {i for i in range(n) if rnd.random() < 0.3}
            gbn, sr = go_back_n(n, w, perdidos), repeticion_selectiva(n, w, perdidos)
            self.assertEqual(sr[0], n + len(perdidos), "SR retransmite exactamente cada paquete perdido una vez")
            self.assertGreaterEqual(gbn[0], sr[0])
            self.assertGreaterEqual(gbn[0], n)
            self.assertGreaterEqual(gbn[1], -(-n // w))
            self.assertLessEqual(gbn[1], n + len(perdidos))

    def test_no_modifica_el_conjunto(self):
        p = {1, 2}
        go_back_n(5, 3, p)
        repeticion_selectiva(5, 3, p)
        self.assertEqual(p, {1, 2})


class TestCongestion(unittest.TestCase):
    def test_sin_perdidas(self):
        self.assertEqual(cwnd_tahoe(8, 8, set()), [1, 2, 4, 8, 9, 10, 11, 12])

    def test_ssthresh_no_se_excede_en_slow_start(self):
        self.assertEqual(cwnd_tahoe(6, 6, set()), [1, 2, 4, 6, 7, 8])

    def test_perdida(self):
        self.assertEqual(cwnd_tahoe(8, 8, {5}), [1, 2, 4, 8, 9, 1, 2, 4])

    def test_perdida_temprana_ssthresh_minimo_2(self):
        # cwnd=1 al perderse en la ronda 1 → ssthresh = max(0,2)=2
        self.assertEqual(cwnd_tahoe(5, 16, {1}), [1, 1, 2, 3, 4])

    def test_varias_perdidas(self):
        self.assertEqual(cwnd_tahoe(10, 8, {5, 9}),
                         [1, 2, 4, 8, 9, 1, 2, 4, 5, 1])

    def test_cero_rondas(self):
        self.assertEqual(cwnd_tahoe(0, 8, set()), [])


if __name__ == "__main__":
    unittest.main()
