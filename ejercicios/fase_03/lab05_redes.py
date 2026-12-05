"""Lab 5 · Redes: direccionamiento IP, checksum, HTTP, DNS y TCP.

Todo se hace sobre bytes y enteros (sin abrir sockets): así los tests son
deterministas y puedes depurar cada protocolo con un `print`.

Puedes usar `struct`, `ipaddress` solo para `AAAA` (en DNS) y `urllib.parse`
para la query-string.  El resto (IPv4, CIDR, checksum, parser HTTP, DNS) debes
escribirlo tú.

Ejecuta los tests con:
    python -m unittest test_lab05_redes -v
"""
import ipaddress
import struct
from dataclasses import dataclass, field
from urllib.parse import parse_qsl

def ip_a_int(ip):
    """'192.168.1.10' → 3232235786. ValueError si no son 4 octetos decimales 0-255
    (se rechazan ceros a la izquierda como '01', espacios y signos)."""
    raise NotImplementedError('Completa ip_a_int')

def int_a_ip(n):
    """Inversa de `ip_a_int`. ValueError si n no está en [0, 2**32 - 1]."""
    raise NotImplementedError('Completa int_a_ip')

def mascara(prefijo):
    """Máscara de red como entero: mascara(24) == 0xFFFFFF00. ValueError si prefijo ∉ [0, 32]."""
    raise NotImplementedError('Completa mascara')

def parsear_cidr(cidr):
    """'10.1.2.3/8' → (entero_de_la_ip, 8) SIN aplicar la máscara. ValueError si es inválido."""
    raise NotImplementedError('Completa parsear_cidr')

def info_subred(cidr):
    """Devuelve un dict con (todas cadenas, salvo `hosts`, que es int):

    `red`, `broadcast`, `mascara`, `primera`, `ultima`, `hosts` (utilizables).
    Casos especiales: /32 → un solo host (primera = ultima = red);
    /31 → 2 hosts (RFC 3021: primera = red, ultima = broadcast).
    Se normaliza: '192.168.1.77/24' tiene red 192.168.1.0.
    """
    raise NotImplementedError('Completa info_subred')

def ip_en_cidr(ip, cidr):
    """True si `ip` pertenece a la red `cidr`."""
    raise NotImplementedError('Completa ip_en_cidr')

def subdividir(cidr, nuevo_prefijo):
    """Divide la red en subredes de `nuevo_prefijo`; devuelve lista ordenada de 'a.b.c.d/p'.

    ValueError si nuevo_prefijo < prefijo original o > 32.
    """
    raise NotImplementedError('Completa subdividir')

def es_privada(ip):
    """True para 10.0.0.0/8, 172.16.0.0/12 y 192.168.0.0/16 (RFC 1918)."""
    raise NotImplementedError('Completa es_privada')

def ruta_mas_especifica(tabla, ip):
    """Longest-prefix match. `tabla` es una lista de `(cidr, destino)`.

    Devuelve el destino de la entrada que contiene `ip` con el PREFIJO MÁS LARGO,
    o `None` si ninguna coincide.  La ruta por defecto es '0.0.0.0/0'.
    """
    raise NotImplementedError('Completa ruta_mas_especifica')

def checksum_internet(datos):
    """Complemento a uno de la suma de palabras de 16 bits (big-endian).

    Si la longitud es impar se rellena con un byte 0 al final.  Los acarreos
    que desbordan 16 bits se suman de vuelta (end-around carry).  Ejemplo RFC:
    bytes 00 01 f2 03 f4 f5 f6 f7 → 0x220d.
    """
    raise NotImplementedError('Completa checksum_internet')

def verificar_checksum(datos, checksum):
    """True si `checksum` es correcto para `datos` (relleno con 0 si la longitud es impar,
    y luego se agregan los 2 bytes del checksum; el resultado debe ser 0)."""
    raise NotImplementedError('Completa verificar_checksum')

class ErrorHTTP(Exception):
    """Petición mal formada. `args[0]` = código HTTP sugerido (400, 505...), `args[1]` = mensaje."""

@dataclass
class Peticion:
    metodo: str
    ruta: str
    version: str
    cabeceras: dict = field(default_factory=dict)
    cuerpo: bytes = b''
    query: dict = field(default_factory=dict)
FRASES = {200: 'OK', 201: 'Created', 204: 'No Content', 301: 'Moved Permanently', 302: 'Found', 304: 'Not Modified', 400: 'Bad Request', 403: 'Forbidden', 404: 'Not Found', 405: 'Method Not Allowed', 500: 'Internal Server Error', 505: 'HTTP Version Not Supported'}

def parsear_peticion(datos):
    """Convierte los bytes de una petición HTTP en una `Peticion`.

    Reglas (todo incumplimiento → `ErrorHTTP(400, msg)`, salvo la versión):
      * La cabecera termina en CRLF CRLF; las líneas se separan con CRLF.
      * Línea de petición: exactamente 3 campos 'MÉTODO RUTA VERSIÓN'. MÉTODO en
        mayúsculas ASCII; RUTA empieza con '/'. VERSIÓN 'HTTP/1.0' o 'HTTP/1.1'
        (otra del estilo 'HTTP/x.y' → `ErrorHTTP(505, ...)`; cualquier otra cosa → 400).
      * Cada cabecera es 'Nombre: valor' (nombre sin espacios, no vacío); el nombre se
        guarda en minúsculas y el valor sin espacios en los extremos. Si se repite se
        unen con ', '.
      * HTTP/1.1 exige cabecera Host.
      * Con Content-Length (entero ≥ 0, si no → 400) el cuerpo son EXACTAMENTE esos
        bytes tras la cabecera; si faltan bytes → 400. Sin Content-Length el cuerpo es b"".
      * La query-string ('/ruta?a=1&b=2') se separa de `ruta` y se decodifica en `query`
        (con porcentajes y '+', conservando valores vacíos; ante claves repetidas gana la última).
    """
    raise NotImplementedError('Completa parsear_peticion')

def construir_respuesta(codigo, cuerpo=b'', cabeceras=None):
    """Construye los bytes de una respuesta HTTP/1.1.

    * Línea de estado 'HTTP/1.1 <código> <frase>' (usa `FRASES`; código fuera de
      100..599 → ValueError; si no está en `FRASES` la frase es 'Unknown').
    * `cuerpo` debe ser `bytes` (si no, TypeError).
    * Las cabeceras de `cabeceras` (dict) van primero y en orden. Se añade
      `Content-Length` con el largo del cuerpo y `Connection: close` si el
      llamador no los dio (la comparación de nombres no distingue mayúsculas).
    * Para 204 y 304 no se envía cuerpo ni Content-Length.
    * Todas las líneas terminan en CRLF y hay una línea vacía antes del cuerpo.
    """
    raise NotImplementedError('Completa construir_respuesta')

def tipo_mime(ruta):
    """Content-Type según la extensión (sin distinguir mayúsculas).

    html → 'text/html; charset=utf-8'; css → 'text/css; charset=utf-8';
    js → 'text/javascript; charset=utf-8'; txt → 'text/plain; charset=utf-8';
    json → 'application/json'; png → 'image/png'; jpg/jpeg → 'image/jpeg';
    gif → 'image/gif'; svg → 'image/svg+xml'; ico → 'image/x-icon';
    pdf → 'application/pdf'; cualquier otra (o sin extensión) → 'application/octet-stream'.
    """
    raise NotImplementedError('Completa tipo_mime')

def codificar_nombre(nombre):
    """'www.ejemplo.com' → b'\\x03www\\x07ejemplo\\x03com\\x00'.

    Admite un punto final ('a.com.'); '' y '.' codifican la raíz (b'\\x00').
    ValueError si una etiqueta está vacía ('a..b') o mide > 63 bytes, o si
    el nombre codificado excede 255 bytes.
    """
    raise NotImplementedError('Completa codificar_nombre')

def decodificar_nombre(datos, offset):
    """Lee un nombre en `datos` desde `offset`, soportando COMPRESIÓN (punteros 0xC0).

    Devuelve `(nombre, offset_siguiente)` donde `offset_siguiente` es el byte
    justo después del nombre EN EL LUGAR ORIGINAL (si hubo puntero, justo
    después de sus 2 bytes). El nombre no lleva punto final ('' para la raíz).
    ValueError si el mensaje está truncado o los punteros forman un ciclo.
    """
    raise NotImplementedError('Completa decodificar_nombre')

def construir_consulta(nombre, id_, tipo=1):
    """Mensaje DNS de consulta con 1 pregunta.

    Cabecera de 12 bytes (`!HHHHHH`): id, flags=0x0100 (RD=1), QDCOUNT=1 y
    ANCOUNT=NSCOUNT=ARCOUNT=0.  Pregunta: nombre codificado + QTYPE (`tipo`) + QCLASS=1 (IN).
    """
    raise NotImplementedError('Completa construir_consulta')

def parsear_respuesta(datos):
    """Interpreta una respuesta DNS.

    Devuelve `{"id": int, "rcode": int, "respuestas": [ {...}, ... ]}`.
    Cada respuesta es `{"nombre", "tipo", "ttl", "dato"}` donde `dato` es:
      A (1) → 'a.b.c.d'; AAAA (28) → texto IPv6 (usa `ipaddress`);
      CNAME (5) → nombre (¡puede usar punteros dentro del RDATA!); otro tipo → los bytes crudos.
    Se saltan las preguntas (QDCOUNT).  ValueError si: el mensaje mide < 12 bytes,
    el bit QR no indica respuesta, o algo está truncado.
    """
    raise NotImplementedError('Completa parsear_respuesta')

def transicion(estado, evento):
    """Una transición de la máquina de estados de TCP (RFC 793, simplificada).

    Devuelve `(nuevo_estado, segmento_enviado_o_None)`. Estados: CLOSED, LISTEN,
    SYN_SENT, SYN_RCVD, ESTABLISHED, FIN_WAIT_1, FIN_WAIT_2, CLOSE_WAIT, CLOSING,
    LAST_ACK, TIME_WAIT.  Eventos y transiciones:

      CLOSED      abrir_pasivo→LISTEN · abrir_activo→SYN_SENT (envía SYN)
      LISTEN      recv_SYN→SYN_RCVD (SYN+ACK) · cerrar→CLOSED
      SYN_SENT    recv_SYN+ACK→ESTABLISHED (ACK) · recv_SYN→SYN_RCVD (SYN+ACK) ·
                  cerrar→CLOSED · timeout→CLOSED
      SYN_RCVD    recv_ACK→ESTABLISHED · cerrar→FIN_WAIT_1 (FIN) · recv_RST→LISTEN
      ESTABLISHED cerrar→FIN_WAIT_1 (FIN) · recv_FIN→CLOSE_WAIT (ACK)
      FIN_WAIT_1  recv_ACK→FIN_WAIT_2 · recv_FIN→CLOSING (ACK) · recv_FIN+ACK→TIME_WAIT (ACK)
      FIN_WAIT_2  recv_FIN→TIME_WAIT (ACK)
      CLOSE_WAIT  cerrar→LAST_ACK (FIN)
      CLOSING     recv_ACK→TIME_WAIT
      LAST_ACK    recv_ACK→CLOSED
      TIME_WAIT   timeout→CLOSED
      (recv_RST → CLOSED en SYN_SENT, ESTABLISHED, FIN_WAIT_1/2, CLOSE_WAIT, CLOSING, LAST_ACK)
    Cualquier otra combinación → ValueError.
    """
    raise NotImplementedError('Completa transicion')

def ejecutar_eventos(eventos, inicial='CLOSED'):
    """Aplica `transicion` a cada evento. Devuelve `(estado_final, [segmentos_enviados])`
    (solo los que no son None, en orden)."""
    raise NotImplementedError('Completa ejecutar_eventos')

def go_back_n(n, ventana, perdidos):
    """Simula Go-Back-N por rondas y devuelve `(transmisiones, rondas)`.

    Modelo: `n` paquetes numerados 0..n-1; ventana de tamaño `ventana` ≥ 1
    (ValueError si no); `perdidos` es el conjunto de números de paquete cuya
    PRIMERA transmisión se pierde (las retransmisiones nunca se pierden).
    Cada ronda el emisor (re)transmite TODOS los paquetes de la ventana
    [base, base+ventana) ∩ [0, n).  El receptor acepta solo en orden: tras una
    pérdida descarta los siguientes de esa ronda.  Al final de la ronda
    base = siguiente paquete esperado (ACK acumulativo).
    """
    raise NotImplementedError('Completa go_back_n')

def repeticion_selectiva(n, ventana, perdidos):
    """Igual que `go_back_n` pero con Selective Repeat: el receptor guarda los paquetes
    fuera de orden y el emisor retransmite SOLO los de la ventana aún no recibidos.
    base avanza hasta el primer paquete no recibido.  Devuelve `(transmisiones, rondas)`."""
    raise NotImplementedError('Completa repeticion_selectiva')

def cwnd_tahoe(rondas, ssthresh, perdidas):
    """Evolución de la ventana de congestión (TCP Tahoe) en `rondas` RTT.

    cwnd empieza en 1.  Devuelve la lista con el cwnd USADO en cada ronda.
    Tras cada ronda:
      * si hubo pérdida en esa ronda (número de ronda ∈ `perdidas`, contando desde 1):
        ssthresh = max(cwnd // 2, 2) y cwnd = 1;
      * si no y cwnd < ssthresh (slow start): cwnd = min(2*cwnd, ssthresh);
      * si no (congestion avoidance): cwnd += 1.
    """
    raise NotImplementedError('Completa cwnd_tahoe')
