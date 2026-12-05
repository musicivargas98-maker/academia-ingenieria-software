# Módulo 4 — Redes (TCP/IP, DNS, HTTP, TLS, sockets) y proyectos de la fase

**Semanas 11–14 · Referentes:** Stanford CS144, *Computer Networking: A Top-Down Approach* (Kurose & Ross), *Beej's Guide to Network Programming*, MDN Web Docs (HTTP), RFC 9110/9112 (HTTP), RFC 1035 (DNS), RFC 793/9293 (TCP), RFC 8446 (TLS 1.3), *High Performance Browser Networking* (Grigorik).
**Laboratorios asociados:** `lab05_redes.py` y `lab06_shell_http.py` · **Proyectos 1 y 2** de la fase.
**Temas del campus:** *Redes: TCP/IP, DNS, HTTP, TLS y sockets* · *Proyectos de Fase 3*.

> **Idea central:** la red es una pila de **contratos** (protocolos). Cada capa promete algo a la de arriba y se apoya en la de abajo. Casi todos los problemas de red se resuelven preguntando: *¿en qué capa está fallando el contrato?*

## 1. El modelo de capas
| Capa (TCP/IP) | Función | Unidad | Ejemplos |
|---|---|---|---|
| **Aplicación** | lo que ven las apps | mensaje | HTTP, DNS, SMTP, SSH, TLS (entre aplicación y transporte) |
| **Transporte** | entrega entre **procesos** (puertos) | segmento / datagrama | TCP, UDP, QUIC |
| **Red** | entrega entre **máquinas**, enrutamiento | paquete | IPv4, IPv6, ICMP |
| **Enlace** | entrega entre vecinos directos | trama | Ethernet, Wi-Fi, ARP |
| **Física** | bits en el medio | señal | cobre, fibra, radio |

(El modelo OSI de 7 capas añade sesión y presentación, útiles como vocabulario.)

**Encapsulación:** cada capa añade su cabecera. Un `GET /` viaja así:
```
[ Ethernet | IP | TCP | HTTP: "GET / HTTP/1.1 ..." ]
   trama   paquete segmento     datos de aplicación
```
**MTU** (≈ 1500 B en Ethernet): tamaño máximo de una trama; **MSS** (≈ 1460 B) = lo que cabe de datos TCP. Los datos grandes se parten en segmentos.

**Extremo a extremo:** la red central es "tonta" (solo reenvía paquetes, sin garantías); la inteligencia (fiabilidad, orden, cifrado) está en los **extremos**. Por eso Internet escala.

## 2. IPv4, CIDR y enrutamiento
Una dirección IPv4 son 32 bits escritos como 4 octetos (`192.168.1.10`). Se divide en **red** y **host** según la **máscara**; CIDR escribe `192.168.1.0/24` = los 24 primeros bits identifican la red.

| CIDR | Máscara | Hosts utilizables | Ejemplo de red |
|---|---|---|---|
| `/8` | 255.0.0.0 | 16 777 214 | `10.0.0.0` |
| `/16` | 255.255.0.0 | 65 534 | `172.16.0.0` |
| `/24` | 255.255.255.0 | 254 | `192.168.1.0` |
| `/26` | 255.255.255.192 | 62 | `172.16.5.128` |
| `/30` | 255.255.255.252 | 2 | enlace punto a punto |
| `/31` | 255.255.255.254 | 2 (RFC 3021) | enlace punto a punto sin broadcast |
| `/32` | 255.255.255.255 | 1 | un único host |

- `red = ip & máscara`; `broadcast = red | ~máscara`; hosts = 2^(32−p) − 2 (red y broadcast no se asignan).
- **Ejemplo:** `172.16.5.130/26` → máscara `.192` (bloques de 64): red `172.16.5.128`, broadcast `172.16.5.191`, rango `.129–.190` (62 hosts). El Lab 5 lo calcula con `info_subred`.
- **Subredes:** dividir `192.168.1.0/24` en 4 de `/26`: `.0`, `.64`, `.128`, `.192` (`subdividir`).
- **Direcciones privadas (RFC 1918):** `10/8`, `172.16/12`, `192.168/16` (no se enrutan en Internet). **NAT** permite que muchos hosts privados compartan una IP pública traduciendo `(IP, puerto)`.
- **Enrutamiento:** cada router compara la IP destino con su tabla y elige la entrada de **prefijo más largo** (*longest prefix match*; `ruta_mas_especifica` del Lab 5). `0.0.0.0/0` es la ruta por defecto. Los routers reales usan Tries/TCAM (tu Fase 2 en acción). Protocolos: OSPF/IS-IS dentro de una organización, **BGP** entre ellas.
- **IPv6:** 128 bits (`2606:2800:220:1::1`), sin NAT obligatorio, sin *broadcast*. **ICMP** (`ping`, `traceroute`) lleva errores y diagnóstico. **ARP** traduce IP → MAC en la red local.
- **Checksum de Internet:** la cabecera IPv4, TCP y UDP usan la suma en complemento a uno de palabras de 16 bits (Lab 5: `checksum_internet`). Ejemplo canónico del RFC 1071: bytes `00 01 f2 03 f4 f5 f6 f7` → `0x220D`. Detecta errores de transmisión aleatorios, **no** manipulación maliciosa (para eso: TLS/MAC).

## 3. Transporte: UDP, TCP y QUIC
### 3.1 UDP
Datagramas sin conexión, sin orden ni retransmisión, cabecera de 8 bytes. Ideal para DNS, voz/vídeo en tiempo real, juegos, y como base de QUIC.

### 3.2 TCP: un flujo de bytes fiable y ordenado
**TCP ofrece:** conexión, entrega **ordenada y sin pérdidas**, control de **flujo** y control de **congestión**. **No** conserva los límites de mensajes (un `send` de 100 B puede llegar como dos `recv` de 50 B; dos `send` pueden llegar en un solo `recv`): el **delimitado es tu trabajo** (de ahí `\r\n\r\n` y `Content-Length` en HTTP).

**Cabecera (campos clave):** puertos origen/destino, **número de secuencia**, **número de ACK**, banderas (`SYN`, `ACK`, `FIN`, `RST`, `PSH`), **ventana** (rwnd), checksum, opciones (MSS, *window scale*, SACK, *timestamps*).

**Handshake de tres vías:** `SYN` (cliente, seq=x) → `SYN+ACK` (servidor, seq=y, ack=x+1) → `ACK` (ack=y+1). Cuesta **1 RTT** antes de enviar datos (por eso existen *keep-alive*, conexiones persistentes y TCP Fast Open). El Lab 5 modela toda la máquina de estados:

```
Cliente: CLOSED ─abrir─► SYN_SENT ─recv SYN+ACK/ACK─► ESTABLISHED ─cerrar/FIN─► FIN_WAIT_1 ─ACK─► FIN_WAIT_2 ─FIN/ACK─► TIME_WAIT ─2·MSL─► CLOSED
Servidor: CLOSED ─abrir pasivo─► LISTEN ─SYN/SYN+ACK─► SYN_RCVD ─ACK─► ESTABLISHED ─recv FIN/ACK─► CLOSE_WAIT ─cerrar/FIN─► LAST_ACK ─ACK─► CLOSED
```
- **`TIME_WAIT`** (≈ 60 s en Linux) en quien cierra primero: absorbe segmentos retrasados de la conexión anterior y garantiza que el último ACK llegue. Muchos `TIME_WAIT` en un servidor suelen indicar que **tú** cierras primero muchas conexiones cortas → reutiliza conexiones (*keep-alive*, *pooling*).
- **Muchos `CLOSE_WAIT`** indican un *bug*: la otra parte cerró y **tu aplicación no llamó a `close()`**.
- **`RST`:** aborta la conexión (puerto cerrado, error).

**Fiabilidad:** cada byte tiene número; el receptor confirma con ACK **acumulativos** (y SACK); el emisor retransmite si vence un **temporizador (RTO)** o tras 3 ACK duplicados (*fast retransmit*). Compara en el Lab 5 `go_back_n` y `repeticion_selectiva`: con una pérdida en el paquete 1 de 5 y ventana 4, **8** transmisiones frente a **6**.

**Control de flujo:** el receptor anuncia cuánto cabe en su búfer (`rwnd`); el emisor no excede `min(rwnd, cwnd)`. **Control de congestión:** el emisor infiere la congestión de la red por las pérdidas/retardos y ajusta `cwnd`: **slow start** (duplica por RTT hasta `ssthresh`: 1, 2, 4, 8…), **congestion avoidance** (+1 por RTT) y reducción al detectar pérdida (Tahoe: `cwnd = 1`; Reno/CUBIC: reducción multiplicativa). Resultado: la "sierra" **AIMD**. `cwnd_tahoe(8, 8, {5})` → `[1, 2, 4, 8, 9, 1, 2, 4]`. BBR estima ancho de banda y RTT en lugar de reaccionar a pérdidas.

**Nagle y *delayed ACK*:** agrupan envíos pequeños (reducen paquetes, aumentan latencia); en protocolos interactivos se desactiva con `TCP_NODELAY`.

### 3.3 QUIC (y HTTP/3)
Transporte sobre **UDP** implementado en espacio de usuario: **TLS 1.3 integrado**, handshake de 1 RTT (0-RTT al reanudar), **flujos independientes** (una pérdida no bloquea los demás: adiós al *head-of-line blocking* de TCP) y **migración de conexión** (cambias de Wi-Fi a datos sin reiniciar).

## 4. DNS: el directorio de Internet
Traduce nombres a direcciones (y mucho más).
- **Jerarquía:** raíz (`.`) → TLD (`.com`, `.co`) → dominio (`ejemplo.com`) → subdominios. Cada nivel lo administra un **servidor autoritativo**.
- **Resolución:** tu equipo pregunta a un **resolutor recursivo** (el de tu ISP, `1.1.1.1`, `8.8.8.8`), que consulta **iterativamente** raíz → TLD → autoritativo y **cachea** según el **TTL**.
- **Registros:** `A` (IPv4), `AAAA` (IPv6), `CNAME` (alias), `MX` (correo), `NS` (servidores de nombres), `TXT` (SPF, verificaciones), `SOA`, `PTR` (inverso).
- **Transporte:** UDP/53 (TCP si la respuesta es grande o para transferencias); DoT/DoH cifran la consulta.
- **Formato del mensaje (Lab 5):** cabecera de 12 bytes (id, flags, 4 contadores) + preguntas + respuestas. Los nombres se codifican como **etiquetas con prefijo de longitud** (`\x03www\x07ejemplo\x03com\x00`) y la **compresión** reemplaza sufijos repetidos por **punteros** (`0xC0 | offset`). Un decodificador robusto limita los saltos (¡un puntero que apunta a sí mismo es un bucle infinito!).
- **Seguridad:** DNS clásico no autentica (envenenamiento de caché) → **DNSSEC**; el tráfico en claro revela tus consultas → DoH/DoT.

```bash
dig ejemplo.com A +short         # solo la respuesta
dig +trace ejemplo.com           # sigue la delegación raíz → TLD → autoritativo
dig @1.1.1.1 ejemplo.com MX      # preguntar a un resolutor concreto
nslookup ejemplo.com             # alternativa disponible en Windows
```
**Experimento:** haz `dig` dos veces seguidas y observa cómo baja el TTL (cache). Captura la consulta con Wireshark (`dns`) y localiza el `Transaction ID`, el *flag* de recursión y el registro de respuesta.

## 5. HTTP
### 5.1 HTTP/1.1: un protocolo de texto
```
GET /index.html HTTP/1.1\r\n
Host: ejemplo.com\r\n
User-Agent: curl/8.5.0\r\n
Accept: */*\r\n
\r\n
```
```
HTTP/1.1 200 OK\r\n
Content-Type: text/html; charset=utf-8\r\n
Content-Length: 1256\r\n
Connection: keep-alive\r\n
\r\n
<!doctype html>...
```
- **Línea de petición/estado**, **cabeceras** (`Nombre: valor`), **línea en blanco** (CRLF CRLF), **cuerpo** (delimitado por `Content-Length` o `Transfer-Encoding: chunked`).
- **Métodos:** `GET` (leer, idempotente, seguro), `HEAD` (solo cabeceras), `POST` (crear/procesar), `PUT` (reemplazar, idempotente), `PATCH`, `DELETE` (idempotente), `OPTIONS`.
- **Estados:** `2xx` éxito (200, 201, 204), `3xx` redirección (301, 302, 304), `4xx` error del **cliente** (400, 401, 403, 404, 405, 429), `5xx` error del **servidor** (500, 502, 503, 504).
- **Cabeceras clave:** `Host` (obligatoria en 1.1; permite varios sitios por IP), `Content-Type`/`Content-Length`, `Connection`, `Cache-Control`, `ETag`/`If-None-Match`/`If-Modified-Since` (caché condicional → `304`), `Range` (→ `206`), `Authorization`, `Cookie`/`Set-Cookie`, `Location`.
- **Conexiones persistentes:** en HTTP/1.1 la conexión se reutiliza por defecto (*keep-alive*); `Connection: close` la cierra. Sin pipelining práctico, aparece el **head-of-line blocking** a nivel HTTP.
- **El parser del Lab 5 (y por qué es estricto):** exige CRLF, una línea de petición de 3 campos, nombres de cabecera sin espacios y `Host` en 1.1. Las ambigüedades entre un proxy y un servidor al interpretar `Content-Length`/`Transfer-Encoding` o espacios son la base de los ataques de ***HTTP request smuggling***. Un parser **rechaza** lo ambiguo en lugar de "adivinar".

### 5.2 HTTP/2 y HTTP/3
| | HTTP/1.1 | HTTP/2 | HTTP/3 |
|---|---|---|---|
| Formato | texto | **binario** en *frames* | binario |
| Multiplexación | 1 petición por conexión a la vez | **muchos flujos** en una conexión | muchos flujos **independientes** |
| Cabeceras | texto repetido | **HPACK** (compresión) | QPACK |
| Transporte | TCP | TCP (+TLS) | **QUIC (UDP)** |
| Problema que resuelve | — | HOL a nivel HTTP | HOL a nivel TCP |

### 5.3 WebSockets
Tras un `GET` con `Upgrade: websocket` y `Sec-WebSocket-Key`, el servidor responde `101 Switching Protocols` y la conexión TCP queda abierta para **mensajes bidireccionales** (chat, notificaciones, juegos). Alternativas: *Server-Sent Events*, *long polling*.

### 5.4 Herramientas
```bash
curl -v http://localhost:8080/hola.txt            # petición + cabeceras (> enviadas, < recibidas)
curl -I http://localhost:8080/                    # HEAD
curl -X POST -d 'a=1' http://localhost:8080/api   # POST
curl --path-as-is 'http://localhost:8080/../secreto'   # NO normaliza ../ (prueba de path traversal)
curl -s -o /dev/null -w '%{http_code} %{time_total}s\n' http://localhost:8080/
printf 'GET / HTTP/1.1\r\nHost: x\r\n\r\n' | nc localhost 8080    # a mano con netcat
```
Los DevTools del navegador (pestaña **Network**) muestran la cascada de tiempos: DNS, conexión, TLS, *time to first byte*, descarga.

## 6. TLS: confidencialidad, integridad y autenticidad
- **Qué ofrece:** cifrado (nadie lee), integridad (nadie modifica sin ser detectado) y **autenticación del servidor** mediante certificados.
- **Handshake TLS 1.3 (simplificado, 1 RTT):** el cliente envía `ClientHello` (versiones, suites, **`key_share`** ECDHE, **SNI** = nombre del host, **ALPN** = `h2`, `http/1.1`) → el servidor responde `ServerHello` + su **certificado** + una **firma** que demuestra posesión de la clave privada → ambos derivan **claves de sesión** y todo lo posterior va cifrado (AEAD, p. ej. AES-GCM o ChaCha20-Poly1305).
- **Cifrado asimétrico** (intercambio de claves y firmas) solo para el *handshake*; **simétrico** para los datos (es mucho más rápido). **Secreto hacia adelante** (*forward secrecy*): claves efímeras; si roban la clave del servidor mañana, no descifran el tráfico de ayer.
- **Certificados X.509:** vinculan un **nombre** a una **clave pública**, firmados por una **CA**. El cliente valida la **cadena** (hoja → intermedia → raíz de confianza del SO/navegador), el **nombre** (SAN), la **vigencia** y la revocación. **Let's Encrypt** automatiza certificados gratuitos (ACME).
- **HSTS** obliga a usar HTTPS; **certificate pinning**, *Certificate Transparency* y mTLS (autenticación mutua) son defensas adicionales.
- **Errores clásicos:** deshabilitar la verificación de certificados "para que funcione" (`verify=False`), usar versiones/suites obsoletas, guardar claves privadas en el repositorio.

Certificado **autofirmado de prueba** para tu servidor (Proyecto 2 avanzado):
```bash
openssl req -x509 -newkey rsa:2048 -nodes -keyout clave.pem -out cert.pem -days 30 -subj "/CN=localhost"
curl --cacert cert.pem https://localhost:8443/        # o `curl -k` solo para pruebas locales
```
Inspecciona un sitio real: `openssl s_client -connect ejemplo.com:443 -servername ejemplo.com </dev/null | openssl x509 -noout -subject -issuer -dates`.

## 7. La API de sockets
Un **socket** es un descriptor de archivo que representa un extremo de comunicación. Los servidores TCP siguen siempre el mismo ciclo:
```
 SERVIDOR                          CLIENTE
 socket()                          socket()
 bind(puerto)
 listen(backlog)
 accept() ◄──────── SYN ─────────  connect()
 recv() / send()  ◄──────────────► send() / recv()
 close()                           close()
```
### 7.1 Servidor mínimo en C
```c
// hola_http.c — compilar en Linux/WSL2: gcc -Wall -Wextra -o hola_http hola_http.c
#include <netinet/in.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

int main(void) {
    int srv = socket(AF_INET, SOCK_STREAM, 0);
    if (srv < 0) { perror("socket"); return 1; }
    int uno = 1;
    setsockopt(srv, SOL_SOCKET, SO_REUSEADDR, &uno, sizeof uno);   // reiniciar sin esperar TIME_WAIT

    struct sockaddr_in dir = {0};
    dir.sin_family = AF_INET;
    dir.sin_addr.s_addr = htonl(INADDR_LOOPBACK);                   // solo escucha en 127.0.0.1
    dir.sin_port = htons(8080);
    if (bind(srv, (struct sockaddr *)&dir, sizeof dir) < 0) { perror("bind"); return 1; }
    if (listen(srv, 128) < 0) { perror("listen"); return 1; }

    for (;;) {
        int cli = accept(srv, NULL, NULL);
        if (cli < 0) { perror("accept"); continue; }
        char buf[4096];
        ssize_t n = recv(cli, buf, sizeof buf - 1, 0);               // ¡no asumas que llegó TODA la petición!
        if (n > 0) {
            const char *resp = "HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
                               "Content-Length: 5\r\nConnection: close\r\n\r\nhola\n";
            send(cli, resp, strlen(resp), 0);
        }
        close(cli);
    }
}
```
Pruébalo con `curl -v http://127.0.0.1:8080/`. Observa sus defectos (son tu lista de tareas): atiende **un cliente a la vez**, asume que `recv` entrega la petición completa, no valida nada, `send` puede enviar menos de lo pedido.

### 7.2 Servidor en Python y tipos de arquitectura
| Arquitectura | Cómo | Pro | Contra |
|---|---|---|---|
| **Secuencial** | atiende uno a uno | trivial | un cliente lento bloquea a todos |
| **Hilo por conexión** | un hilo por `accept` | simple de escribir | memoria por hilo; sin límite se agota (*fork bomb* de hilos) |
| **Pool de hilos** | N workers + cola | acota recursos | un worker se "pierde" con un cliente lento si no hay *timeout* |
| **Proceso por conexión / pre-fork** | procesos (Apache prefork, Gunicorn) | aislamiento, evita el GIL | más memoria |
| **E/S multiplexada (`select`/`epoll`)** | un hilo vigila miles de sockets | escala a decenas de miles (**C10K**) | código en estilo de máquina de estados |
| **`async`/`await`** | corrutinas sobre un bucle de eventos | legible + escalable | el código bloqueante congela todo el bucle |

Servidor de eco con **E/S multiplexada** (probado; en Windows también funciona con `selectors`):
```python
# eco_sel.py
import os, selectors, socket

sel = selectors.DefaultSelector()

def aceptar(srv):
    conn, _ = srv.accept()
    conn.setblocking(False)
    sel.register(conn, selectors.EVENT_READ, atender)

def atender(conn):
    try:
        datos = conn.recv(4096)
    except ConnectionError:
        datos = b""
    if datos:
        conn.sendall(datos)              # simplificación: bloquearía con un cliente que no lee
    else:
        sel.unregister(conn)
        conn.close()

srv = socket.socket()
if os.name != "nt":                      # en Windows SO_REUSEADDR permite "robar" un puerto ocupado
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("127.0.0.1", 9000))
srv.listen()
srv.setblocking(False)
sel.register(srv, selectors.EVENT_READ, aceptar)
while True:
    for key, _ in sel.select():
        key.data(key.fileobj)
```
Versión con `asyncio`:
```python
import asyncio

async def atender(reader, writer):
    while datos := await reader.read(4096):
        writer.write(datos)
        await writer.drain()             # backpressure: espera si el cliente no lee
    writer.close()
    await writer.wait_closed()

async def main():
    servidor = await asyncio.start_server(atender, "127.0.0.1", 9000)
    async with servidor:
        await servidor.serve_forever()

asyncio.run(main())
```
### 7.3 Reglas de oro de la programación con sockets
1. **TCP es un flujo:** haz bucles de `recv` hasta tener el mensaje completo (cabecera hasta `\r\n\r\n`, luego `Content-Length` bytes). Haz bucles de `send` o usa `sendall`.
2. **Timeouts en todo** (`settimeout`): sin ellos un cliente mudo ocupa un worker para siempre (*slowloris*).
3. **Limita todo:** tamaño de cabecera (p. ej. 16 KiB), de cuerpo, nº de conexiones, nº de hilos.
4. **Maneja los errores de red como normales:** `ConnectionResetError`, `BrokenPipeError`, `socket.timeout`. Un cliente que se va **no** debe tumbar al servidor.
5. **Siempre `close()`** (usa `with`/`finally`), o filtrarás descriptores (`ulimit -n` ≈ 1024 por defecto en Linux).
6. **Orden de bytes de red:** *big-endian* (`htons`, `struct.pack("!H", ...)` en Python).
7. **Escucha solo donde debes** (`127.0.0.1` en desarrollo; `0.0.0.0` expone el servicio a toda la red).
8. **Windows:** no uses `SO_REUSEADDR` para *escuchar* (permite que dos procesos compartan el puerto). Usa `SO_EXCLUSIVEADDRUSE` o simplemente omítelo.

## 8. Seguridad mínima de un servidor de red
| Amenaza | Defensa |
|---|---|
| **Path traversal** (`GET /../../etc/passwd`, `%2e%2e/`, `..%2f`) | normalizar con pila, rechazar `..` que escapen, `realpath` + comparar con `raiz + os.sep` (no solo `startswith`) |
| **Slowloris** (conexiones abiertas sin completar) | timeouts de lectura, límite de conexiones por IP, pool acotado |
| **Request smuggling** | parser estricto; rechazar ambigüedades |
| **Cabeceras gigantes / *Zip bombs*** | límites de tamaño |
| **Inyección en logs** | sanear saltos de línea al registrar |
| **Exposición accidental** | `127.0.0.1` por defecto; servir solo desde `www/`; no listar directorios |
| **DoS por conexiones** | *rate limiting*, límites de descriptores, proxy inverso (nginx) delante |
| **Datos en claro** | TLS |

## 9. "¿Qué ocurre cuando escribes una URL y pulsas Enter?" (respuesta de entrevista)
1. El navegador **analiza la URL** (esquema, host, puerto, ruta), revisa su HSTS, cachés y *service workers*.
2. **DNS:** caché del navegador → del SO (`hosts`) → resolutor recursivo → raíz/TLD/autoritativo; devuelve `A/AAAA`.
3. Elige la ruta con la tabla de enrutamiento (¿misma subred? ¿puerta de enlace?). **ARP** resuelve la MAC del siguiente salto.
4. **TCP:** handshake de 3 vías con el puerto 443 (o **QUIC** sobre UDP). Los paquetes cruzan varios routers, **NAT** incluido.
5. **TLS 1.3:** `ClientHello`/`ServerHello`, certificado validado, claves de sesión (1 RTT).
6. **HTTP:** `GET / HTTP/2` (o 1.1/3) con `Host`, cookies, `Accept`…; la petición pasa quizá por **CDN**, balanceador, proxy inverso y llega a la aplicación.
7. El servidor consulta cachés/BD y responde `200` con HTML (y `Cache-Control`, cookies...).
8. El navegador **analiza el HTML**, descubre CSS/JS/imágenes y repite 2–7 (reutilizando conexiones), construye el DOM/CSSOM, calcula el *layout*, pinta y ejecuta JavaScript.
9. La conexión se mantiene (*keep-alive*/HTTP/2) o se cierra (`FIN`).

Practica dividir los 100–300 ms totales: DNS ~20 ms, TCP 1 RTT, TLS 1 RTT, TTFB, descarga. Cada RTT cuesta más cuanto más lejos esté el servidor: de ahí **CDN**, *edge computing* y reutilización de conexiones.

## 10. Laboratorios de este módulo

### Lab 5 — Redes (`ejercicios/fase_03/lab05_redes.py`)
| Parte | Qué construyes | Idea a dominar |
|---|---|---|
| IPv4/CIDR | `ip_a_int`, `info_subred`, `ip_en_cidr`, `subdividir`, `es_privada`, `ruta_mas_especifica` | máscara y prefijo; *longest prefix match* |
| Checksum | `checksum_internet`, `verificar_checksum` | complemento a uno, *end-around carry* |
| HTTP | `parsear_peticion`, `construir_respuesta`, `tipo_mime` | formato estricto, 400/505, `Content-Length` |
| DNS | `codificar_nombre`, `decodificar_nombre` (punteros), `construir_consulta`, `parsear_respuesta` | formato binario, compresión, validación |
| TCP | `transicion`, `ejecutar_eventos` | máquina de estados, handshake y cierre |
| Ventanas | `go_back_n`, `repeticion_selectiva`, `cwnd_tahoe` | fiabilidad y congestión |

**Cómo abordarlo:** haz primero IPv4 y checksum (puro cálculo); después HTTP (texto); luego DNS (bytes con `struct`); finalmente TCP. Para DNS, imprime `datos.hex()` y marca a mano campo por campo antes de codificar.

### Lab 6 — Shell y servidor HTTP (`ejercicios/fase_03/lab06_shell_http.py`)
| Parte | Qué construyes | Idea a dominar |
|---|---|---|
| Tokenizador/parser | `tokenizar`, `parsear` (comillas, `\|`, `<`, `>`, `>>`, `&`, `$VAR`) | gramática y errores de sintaxis |
| Shell | `Shell.ejecutar`: builtins, tuberías reales con `subprocess`, redirecciones, segundo plano | procesos, descriptores, EOF, código de salida |
| Seguridad | `ruta_segura` | *path traversal*: decodificar, normalizar, `realpath` |
| Servidor | `ServidorHTTP` con hilo de aceptación, pool, *timeouts*, GET/HEAD, errores | concurrencia, robustez, protocolo |

**Cómo abordarlo:** (1) parser con tokens `("palabra", x)` / `("op", x)`; (2) comando simple; (3) tuberías con **drenaje concurrente** de la salida (el test de 100 000 líneas detecta el deadlock clásico); (4) `ruta_segura` con sus tests de fuzzing; (5) servidor: primero secuencial y correcto, luego pool + timeouts. El **servidor se prueba con sockets reales** en `127.0.0.1`: la primera ejecución puede pedir permiso al firewall de Windows (acepta solo "redes privadas" o cancela: no necesita acceso externo).

## 11. Guía de los proyectos de la fase

### 11.1 Proyecto 1 — Shell (C, Go o Rust)
**Arquitectura propuesta**
```
         línea de texto
               │
   ┌───────────▼───────────┐
   │ lexer (tokens)        │  palabras y operadores, comillas, $VAR
   └───────────┬───────────┘
   ┌───────────▼───────────┐
   │ parser → Linea        │  [Comando(args, entrada, salida, anexar)], fondo
   └───────────┬───────────┘
   ┌───────────▼───────────┐
   │ ¿builtin?  cd/exit/…  │──► ejecuta en el propio proceso del shell
   └───────────┬───────────┘
   ┌───────────▼───────────┐
   │ ejecutor de pipeline  │  pipe() ×(N-1), fork() ×N, dup2, close, execvp, waitpid
   └───────────────────────┘
```
**Hitos**
| Hito | Entregable | Verificación |
|---|---|---|
| H1 | REPL + comando simple (`fork`/`execvp`/`waitpid`) | `ls`, `echo`, código de salida |
| H2 | Lexer/parser con comillas y operadores | misma tabla de casos que `test_lab06` (tu oráculo) |
| H3 | Redirecciones `<`, `>`, `>>` | `sort < in > out`; permisos `0644` |
| H4 | Pipes de N comandos | `ls \| grep c \| wc -l`; **sin cuelgues** |
| H5 | Builtins y `$?` | `cd` cambia el directorio del **shell** |
| H6 | `&` y recolección de zombis | `ps` sin `<defunct>` |
| H7 | Señales (`Ctrl+C` solo al hijo) | `sleep 10` + `Ctrl+C` no mata el shell |
| H8 | Calidad: `valgrind`, `-Wall -Wextra -Werror`, README | 0 fugas, 0 descriptores extra |

**Checklist de calidad:** cada `fork` tiene su `waitpid`; todos los `pipe` extremos se cierran en padre e hijos; un `exec` fallido hace `_exit(127)`; los errores usan `perror`; no hay `system()`; la gramática y los casos límite están documentados (¿qué pasa con `ls |`? ¿con `>` sin archivo? ¿con una línea vacía?).

### 11.2 Proyecto 2 — Servidor HTTP multihilo
**Arquitectura propuesta**
```
 cliente ──TCP──► [hilo acceptor] ──cola──► [pool de N workers]
                                              │ lee cabecera (timeout, límites)
                                              │ parsea petición  → 400/405/505
                                              │ resuelve ruta segura → 403/404
                                              │ lee archivo → envía 200 + cabeceras + cuerpo
                                              └ registra acceso (log) · cierra conexión
```
**Hitos**
| Hito | Entregable | Verificación |
|---|---|---|
| H1 | Eco TCP secuencial | `nc localhost 8080` |
| H2 | Parser HTTP + respuesta fija `200` | `curl -v` |
| H3 | Archivos estáticos + `Content-Type` + `404` | navegador mostrando tu sitio |
| H4 | `ruta_segura` + pruebas de *traversal* | `curl --path-as-is '/../x'` → 403/404 |
| H5 | Pool de hilos + cola acotada + *timeouts* | 100 clientes concurrentes; un cliente mudo no bloquea |
| H6 | Logs + métricas (peticiones/s, p50/p95/p99) | `ab -n 5000 -c 100` o `wrk -t4 -c100 -d10s` |
| H7 | **Comparativa** de arquitecturas (secuencial vs. hilo-por-conexión vs. pool vs. `epoll`/`asyncio`) | tabla y gráfico en el README |
| H8 | (Avanzado) *keep-alive*, `Range`, `304`, TLS | `curl -v` muestra reutilización de conexión |

**Cómo medir de forma honesta:** calienta el servidor, repite cada prueba ≥ 5 veces, reporta **percentiles** (no solo el promedio), mide también **errores** y uso de CPU/memoria (`pidstat`, `ps`), y **cambia una variable a la vez** (nº de workers, tamaño de archivo, concurrencia). Documenta tu máquina (CPU, RAM, SO) y los límites que encontraste (descriptores, backlog, `TIME_WAIT`).

**Preguntas que debe responder tu README:** ¿qué pasa si llegan 10 000 conexiones? ¿y si un cliente envía 1 byte por segundo? ¿y si pide un archivo de 2 GB? ¿y `GET /../..`? ¿cuál es el cuello de botella (CPU, E/S, red, locks) y cómo lo sabes?

## 12. Errores comunes vs. criterio de ingeniero
| Error común | Criterio de ingeniero |
|---|---|
| Suponer que un `recv` = un mensaje | Delimitar: `\r\n\r\n` + `Content-Length`; acumula en un búfer |
| `send` sin comprobar el retorno | `sendall` o bucle hasta enviar todo |
| Servidor sin timeouts ni límites | `settimeout`, tamaño máximo de cabecera/cuerpo, pool acotado |
| `0.0.0.0` por costumbre | `127.0.0.1` en desarrollo; abre solo lo necesario |
| Concatenar la ruta del cliente al directorio | `ruta_segura`: decodificar, normalizar, `realpath`, comparar con `raiz + os.sep` |
| Parser "tolerante" con espacios/cabeceras raras | Estricto y con 400: la ambigüedad es una vulnerabilidad |
| Ignorar los `TIME_WAIT`/`CLOSE_WAIT` | `ss -tan state time-wait`; reutiliza conexiones; cierra tus sockets |
| `verify=False` / `curl -k` "para que funcione" | Instala la CA correcta; autofirmado solo en pruebas locales |
| Medir con un solo `curl` | `ab`/`wrk` con percentiles y varias repeticiones |
| Depurar red "a ojo" | `curl -v`, `ss`, `tcpdump`, Wireshark: observa los bytes |
| Hilo por conexión sin tope | Pool + cola con *backpressure* o E/S asíncrona |

## 13. Ejercicios guiados
1. Con `info_subred`, diseña un plan de direccionamiento para una empresa con 4 departamentos (60, 28, 12 y 2 hosts) a partir de `192.168.10.0/24` (VLSM). Verifica que no se solapen.
2. Calcula a mano el checksum de Internet de `45 00 00 73 00 00 40 00 40 11 00 00 c0 a8 00 01 c0 a8 00 c7` (cabecera IPv4 con el checksum en 0) y comprueba que da `0xB861`.
3. Captura con Wireshark (filtro `tcp.port == 80`) una descarga con `curl http://example.com/` e identifica: SYN, SYN+ACK, ACK, `GET`, `200 OK`, FIN. Anota números de secuencia y ACK de los tres primeros paquetes.
4. Usa `dig +trace` para un dominio propio y dibuja la cadena de delegación. Cambia entre dos resolutores y compara tiempos de respuesta.
5. Escribe un cliente HTTP con `socket` (sin `requests`) que haga `GET`, lea hasta el final según `Content-Length` y muestre cabeceras y cuerpo por separado.
6. Escribe a mano (bytes) una consulta DNS para `www.ejemplo.com` y compárala con `construir_consulta`; luego decodifica con `parsear_respuesta` una respuesta real capturada con Wireshark (clic derecho → *Copy as Hex Stream*).
7. Reproduce la simulación de `cwnd_tahoe` con 20 rondas y pérdidas en las rondas 6 y 14; dibuja la "sierra" en una gráfica.
8. Ejecuta tu servidor del Lab 6 y lanza 200 conexiones concurrentes con un script; añade un cliente que envía 1 byte por segundo. Observa con `ss -tn` los estados y comprueba que el *timeout* recupera los workers.
9. Haz una **prueba de path traversal** con 15 variantes (`..`, `%2e%2e`, `..%2f`, `%5c`, doble codificación, `\x00`) contra tu servidor y documenta el estado de cada una.
10. Compara tres arquitecturas del eco (secuencial, hilo-por-conexión, `selectors`) con 1 000 conexiones concurrentes y reporta memoria y latencia.
11. (Reto) Implementa en tu servidor `Range: bytes=0-99` → `206 Partial Content` con `Content-Range`, y `If-Modified-Since` → `304`.

## 14. Preguntas de entrevista técnica
1. ¿Qué ocurre cuando escribes una URL en el navegador y pulsas Enter? (respuesta completa, §9)
2. Describe el handshake de TCP. ¿Por qué tres pasos y no dos? ¿Qué es `TIME_WAIT`?
3. Diferencia entre TCP y UDP. ¿Cuándo elegirías UDP?
4. ¿Cómo logra TCP ser fiable? ¿Qué es el control de flujo y qué el de congestión?
5. ¿Qué es *slow start*? ¿Por qué existe la "sierra" AIMD?
6. ¿Cómo funciona DNS? ¿Qué es el TTL y quién cachea?
7. Diferencias entre HTTP/1.1, HTTP/2 y HTTP/3. ¿Qué es el *head-of-line blocking*?
8. ¿Para qué sirve TLS? ¿Qué es un certificado y cómo se valida? ¿Qué es *forward secrecy*?
9. ¿Qué es NAT y qué problemas introduce? ¿Qué es CIDR?
10. ¿Cómo manejarías 10 000 conexiones concurrentes? (hilos vs. `epoll`/`async`)
11. ¿Cómo evitarías el *path traversal* en un servidor de archivos? ¿Qué es *slowloris*?
12. Tu API tarda 3 s intermitentemente: ¿cómo averiguas si es DNS, conexión, TLS, servidor o red?
13. Diferencia entre `GET` y `POST`; ¿qué significa idempotente?

## 15. Cierre de la fase
Con los **seis labs en verde**, los **dos proyectos publicados** (con README, pruebas y resultados medidos) y el quiz de la Fase 3 por encima del 80 %, completa la [evaluación de cierre](README_FASE.md#9-evaluación-de-cierre-de-fase). A partir de aquí **entiendes la máquina, el sistema operativo y la red**: la base sobre la que se construye todo el software moderno.

**Siguiente:** **Fase 4 — Ingeniería de software moderna, bases de datos y desarrollo full-stack** (el hito de **empleabilidad**): ahí usarás todo esto sin verlo, y sabrás depurarlo cuando falle.

**Anterior:** [modulo_03.md](modulo_03.md) · **Fase:** [README_FASE.md](README_FASE.md)
