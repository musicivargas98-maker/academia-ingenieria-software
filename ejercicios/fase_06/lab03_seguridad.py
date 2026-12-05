"""Lab 3 - Ciberseguridad y DevSecOps (Ruta C): tokens firmados, TOTP, contrasenas, secretos,
rutas seguras, SQL parametrizado, cabeceras, modelado de amenazas y registro a prueba de manipulacion.

Solo biblioteca estandar (``hmac``, ``hashlib``, ``secrets``, ``sqlite3``). No inventes criptografia:
aqui se *compone* lo que ya existe y se prueba contra vectores oficiales (RFC 4226 y RFC 6238).
"""
import base64
import hashlib
import hmac
import json
import math
import posixpath
import re
import secrets
import struct
from collections import Counter

def b64url_codificar(datos):
    """Base64 URL-safe SIN relleno ``=`` (bytes -> str)."""
    raise NotImplementedError('Completa b64url_codificar')

def b64url_decodificar(texto):
    """Inversa de ``b64url_codificar``. Entrada invalida -> ``ValueError``.

    Ojo: ``base64`` de Python IGNORA en silencio los caracteres fuera del alfabeto; hay que validarlo a mano.
    """
    raise NotImplementedError('Completa b64url_decodificar')

class TokenInvalido(Exception):
    """El token no se acepta; el mensaje dice por que (formato, algoritmo, firma, expirado, aun_no_valido)."""

def firmar_token(carga, secreto, ahora, ttl=3600):
    """Token estilo JWT HS256: ``cabecera.carga.firma`` (cada parte en base64url).

    Cabecera ``{"alg":"HS256","typ":"JWT"}``; a la carga se anaden ``iat = ahora`` y ``exp = ahora + ttl``
    (sin pisar claves ya presentes en ``carga``). La firma es HMAC-SHA256 de ``cabecera.carga`` con ``secreto``.
    JSON compacto con claves ordenadas, para que el resultado sea determinista.
    """
    raise NotImplementedError('Completa firmar_token')

def verificar_token(token, secreto, ahora):
    """Devuelve la carga si el token es valido; si no, ``TokenInvalido`` con el motivo en el mensaje:

    * ``formato``: no son 3 partes, base64 o JSON invalidos, o la carga no es un objeto.
    * ``algoritmo``: la cabecera no declara exactamente ``HS256`` (rechaza ``none`` y cualquier otro: **la
      cabecera la controla el atacante, nunca elijas el algoritmo segun ella**).
    * ``firma``: la firma no coincide (compara en tiempo constante con ``hmac.compare_digest``).
    * ``expirado``: ``exp <= ahora``.   * ``aun_no_valido``: ``nbf > ahora``.
    El orden de comprobacion es el de la lista: la firma se verifica ANTES de mirar fechas.
    """
    raise NotImplementedError('Completa verificar_token')

def hotp(secreto, contador, digitos=6):
    """Codigo de un solo uso basado en contador (RFC 4226): HMAC-SHA1 del contador de 8 bytes big-endian,
    truncamiento dinamico (4 bits bajos del ultimo byte = desplazamiento) y modulo ``10**digitos``,
    con ceros a la izquierda. Devuelve ``str``.
    """
    raise NotImplementedError('Completa hotp')

def totp(secreto, tiempo, paso=30, digitos=6):
    """TOTP (RFC 6238) = ``hotp(secreto, tiempo // paso)``."""
    raise NotImplementedError('Completa totp')

def verificar_totp(secreto, codigo, tiempo, ventana=1, paso=30, digitos=6):
    """True si ``codigo`` coincide con el TOTP de alguno de los pasos ``-ventana..+ventana`` alrededor de ``tiempo``
    (tolera desfase de reloj). Compara en tiempo constante y NO corta al primer acierto (siempre revisa todos).
    """
    raise NotImplementedError('Completa verificar_totp')

def hash_password(password, sal=None, iteraciones=600000):
    """Hash lento con PBKDF2-HMAC-SHA256. Formato autodescriptivo ``pbkdf2$sha256$<iter>$<sal_b64url>$<hash_b64url>``.
    ``sal`` por defecto: 16 bytes de ``secrets.token_bytes``; clave derivada de 32 bytes.
    """
    raise NotImplementedError('Completa hash_password')

def verificar_password(password, almacenado):
    """True si ``password`` produce el hash almacenado (tiempo constante). Formato roto -> False (nunca excepcion)."""
    raise NotImplementedError('Completa verificar_password')

def necesita_rehash(almacenado, minimo_iteraciones):
    """True si el hash usa menos iteraciones que el minimo actual o tiene formato desconocido
    (tras un login correcto se vuelve a hashear y se guarda)."""
    raise NotImplementedError('Completa necesita_rehash')

def problemas_password(password, usuario=''):
    """Lista de problemas (vacia = aceptable). Criterios estilo NIST 800-63B, sin reglas de "una mayuscula y un simbolo":
    * ``"corta"``: menos de 12 caracteres.   * ``"comun"``: (en minusculas) esta en la lista de contrasenas comunes.
    * ``"contiene_usuario"``: ``usuario`` (no vacio, >= 3 chars) aparece dentro, sin distinguir mayusculas.
    * ``"repetitiva"``: un solo caracter distinto o 4+ iguales seguidos.
    Se devuelven en ese orden.
    """
    raise NotImplementedError('Completa problemas_password')

class LimitadorLogin:
    """Frena la fuerza bruta: tras ``max_fallos`` fallos seguidos de una clave se bloquea ``bloqueo`` segundos,
    y el bloqueo se DUPLICA con cada nuevo bloqueo consecutivo (tope ``tope``). Un login correcto lo reinicia.

    ``permitido(clave, ahora)`` -> bool.  ``registrar(clave, ok, ahora)``.
    Un fallo registrado mientras esta bloqueado no suma (el intento ni debio ejecutarse).
    """

    def __init__(self, max_fallos=5, bloqueo=60, tope=3600):
        raise NotImplementedError('Completa LimitadorLogin.__init__')

    def permitido(self, clave, ahora):
        raise NotImplementedError('Completa LimitadorLogin.permitido')

    def registrar(self, clave, ok, ahora):
        raise NotImplementedError('Completa LimitadorLogin.registrar')

def entropia_shannon(texto):
    """Bits por caracter: ``-sum p log2 p``. Vacio -> 0.0."""
    raise NotImplementedError('Completa entropia_shannon')

def detectar_secretos(texto):
    """Escanea ``texto`` linea a linea (numeradas desde 1). Devuelve ``[(linea, tipo)]`` ordenado por linea y,
    dentro de la linea, por el orden de las reglas. Tipos: los de ``_REGLAS_SECRETO`` y ``"alta_entropia"``
    (valor entre comillas de 16+ caracteres asignado a un nombre tipo secret/token/password/api_key/clave
    cuya entropia de Shannon sea >= 3.5 bits/car). Una linea no repite el mismo tipo.
    """
    raise NotImplementedError('Completa detectar_secretos')

class PermisoDenegado(Exception):
    pass

def ruta_segura(base, solicitada):
    """Resuelve ``solicitada`` dentro de ``base`` (rutas estilo POSIX, sin tocar el disco).

    Reglas: ``\\`` se trata como ``/``; un byte nulo -> ``PermisoDenegado``; si ``solicitada`` es absoluta se
    rechaza; se normaliza (``..``, ``.``, ``//``) y si el resultado sale de ``base`` (incluido el truco del
    prefijo: ``/srv/datos-secretos`` NO esta dentro de ``/srv/datos``) -> ``PermisoDenegado``.
    Devuelve la ruta normalizada completa. Decodificar ``%2e%2e`` es cosa de la capa HTTP, no de esta funcion
    (decodifica UNA sola vez antes de llamarla).
    """
    raise NotImplementedError('Completa ruta_segura')

def consulta_segura(conexion, nombre):
    """Busca en la tabla ``usuarios(id, nombre, rol)`` por ``nombre`` EXACTO usando un parametro ``?``.
    Devuelve ``[(id, nombre, rol)]``. Con ``"x' OR '1'='1"`` no devuelve a nadie (a menos que exista ese nombre)."""
    raise NotImplementedError('Completa consulta_segura')

def escapar_like(patron, escape='\\'):
    """Escapa ``%``, ``_`` y el propio caracter de escape para usar ``patron`` como texto literal en un
    ``LIKE ? ESCAPE '\\'``."""
    raise NotImplementedError('Completa escapar_like')

def escapar_html(texto):
    """Escapa ``& < > " '`` (``&`` primero, para no escapar dos veces). ``'`` -> ``&#x27;``."""
    raise NotImplementedError('Completa escapar_html')

def auditar_cabeceras(cabeceras):
    """Devuelve la lista (en este orden) de problemas de las cabeceras de respuesta (nombres sin distinguir mayusculas):
    * ``"sin_hsts"``: falta ``Strict-Transport-Security`` o su ``max-age`` es menor de 15552000 (180 dias).
    * ``"sin_csp"``: falta ``Content-Security-Policy``;  ``"csp_insegura"``: contiene ``unsafe-inline`` o ``unsafe-eval``
      o un comodin ``*`` como fuente por defecto (``default-src *``).
    * ``"sin_nosniff"``: ``X-Content-Type-Options`` ausente o distinto de ``nosniff``.
    * ``"sin_antiframe"``: ni ``X-Frame-Options`` (DENY/SAMEORIGIN) ni ``frame-ancestors`` en la CSP.
    * ``"sin_referrer"``: falta ``Referrer-Policy``.
    * ``"revela_servidor"``: ``Server`` o ``X-Powered-By`` incluyen un numero de version (``nginx/1.18``, ``PHP/8.1``).
    """
    raise NotImplementedError('Completa auditar_cabeceras')
STRIDE = {'S': 'Suplantacion (Spoofing)', 'T': 'Manipulacion (Tampering)', 'R': 'Repudio', 'I': 'Divulgacion de informacion', 'D': 'Denegacion de servicio', 'E': 'Elevacion de privilegios'}

def amenazas_stride(tipo):
    """Categorias STRIDE aplicables a un elemento de un DFD: entidad externa ``SR``, proceso ``STRIDE`` (todas),
    almacen de datos ``TRID`` y flujo de datos ``TID``. Devuelve la lista de letras en el orden S,T,R,I,D,E.
    Tipo desconocido -> ``ValueError``."""
    raise NotImplementedError('Completa amenazas_stride')

def modelo_amenazas(elementos):
    """``elementos`` = ``[(nombre, tipo)]``. Devuelve ``[(nombre, letra)]`` para cada amenaza aplicable, en el orden de
    los elementos y luego S,T,R,I,D,E."""
    raise NotImplementedError('Completa modelo_amenazas')

def nivel_riesgo(probabilidad, impacto):
    """Matriz clasica con valores 1..5: ``p*i`` <= 4 ``"bajo"``, <= 9 ``"medio"``, <= 15 ``"alto"``, si no ``"critico"``.
    Fuera de 1..5 -> ValueError."""
    raise NotImplementedError('Completa nivel_riesgo')

class CadenaAuditoria:
    """Registro *append-only* a prueba de manipulacion: cada entrada guarda ``hash = sha256(hash_previo + "|" + texto)``
    (hex; el hash previo de la primera es ``"0" * 64``). ``agregar(texto)`` devuelve el hash nuevo.
    ``verificar()`` devuelve ``None`` si todo es coherente o el INDICE (desde 0) de la primera entrada alterada.
    ``entradas`` es una lista de ``[texto, hash]`` (mutable a proposito, para que los tests la manipulen).
    """

    def __init__(self):
        raise NotImplementedError('Completa CadenaAuditoria.__init__')

    def agregar(self, texto):
        raise NotImplementedError('Completa CadenaAuditoria.agregar')

    def verificar(self):
        raise NotImplementedError('Completa CadenaAuditoria.verificar')
