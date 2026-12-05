# Soluciones de referencia — Fase 4

> **No mires esto antes de intentarlo.** Regla: 45 minutos de intento real por reto. Si te bloqueas, lee solo *Ideas clave*, vuelve a intentarlo y compara con el código al final.
>
> Cada bloque `python` bajo `### Archivo: lab0X_*.py` es el módulo completo y **pasa los tests** de la carpeta (la entrega se verificó extrayendo estos bloques y ejecutando la suite completa, incluidas las pruebas con hilos, de rendimiento y de servidor HTTP local).

**Cómo estudiar una solución:** (1) ¿cuál es el **invariante** que la hace correcta (suma de saldos, orden de versiones, unicidad de la clave de idempotencia)? (2) ¿qué pasa en el caso límite (vacío, duplicado, reintento, cliente malicioso)? (3) ¿qué ocurre con dos peticiones concurrentes? (4) ¿cuánto cuesta cuando los datos se multiplican por 1 000? Anota tus respuestas en el Cuaderno Técnico de `index.html`.

**Alcance honesto:** los laboratorios verificables están en Python (biblioteca estándar) para que cualquier persona pueda ejecutarlos sin instalar nada. El material de frontend (TypeScript, React, Playwright) del módulo 4 **no se ejecutó** en el entorno donde se construyó la academia: está marcado como tal en el módulo.


---

## Lab 1 — Patrones de diseño y SOLID

**Ideas clave**
- **Abierto/cerrado con Strategy:** `calcular_total` solo conoce la interfaz `aplicar`. Un descuento nuevo es una clase nueva; ninguna línea existente cambia. El test crea un descuento propio que la solución nunca vio: si tu función hace `isinstance` o `if tipo == ...`, falla.
- **Dinero en enteros:** el descuento porcentual se redondea hacia abajo (`subtotal * p // 100`) para que toda operación sea exacta y reproducible. Con `float`, `0.1 + 0.2 != 0.3` y los centavos se pierden.
- **Observer con aislamiento de fallos:** un suscriptor roto no debe impedir que los demás reciban el evento; por eso `publicar` atrapa `Exception`, la guarda en `errores` y sigue. Iterar sobre una **copia** de la lista permite que un handler se cancele a sí mismo durante la publicación sin saltarse a otro.
- **Cancelar = cerrar sobre la entrada:** `suscribir` devuelve una clausura que borra *esa* tupla (no "el primer handler igual"), y es idempotente. Cuidado con publicar `"*"`: el comodín no debe entregarse dos veces.
- **Registro/Factory:** el decorador devuelve la clase **intacta** (no un wrapper), así que sigue siendo usable y testeable. El `KeyError` que lista los nombres disponibles convierte un typo en un mensaje accionable.
- **Inversión de dependencias:** `ServicioRegistro` recibe repositorio, hasher y notificador por el constructor; en los tests se reemplazan por *fakes* triviales (una lista, una lambda). Si tu servicio importara `hashlib` o enviara correos directamente, no podrías probarlo sin efectos secundarios. Valida **antes** de consultar el repositorio (barato primero) y notifica **después** de guardar.
- **Adapter:** traduce *la forma* (nombres, códigos, excepciones) del sistema heredado a tu interfaz. Todo lo "feo" (`"05"`, `TimeoutError`) queda confinado en una sola clase.
- **Decoradores:** `functools.wraps` conserva `__name__`/`__doc__`; sin él, el *debugging* y la documentación se rompen. `reintentar` cuenta intentos **totales** (no reintentos) y relanza la última excepción original. `memoizar_con_ttl` recibe el reloj por parámetro: probar caducidad sin `sleep` hace los tests rápidos y deterministas.
- **Result (Ok/Err):** los errores son valores que viajan por el tipo de retorno; `and_then` encadena pasos que pueden fallar y el primer `Err` corta el resto (programación "ferroviaria"). `intentar` atrapa `Exception` pero deja pasar `KeyboardInterrupt`.

### Archivo: `lab01_patrones_solid.py`
```python
"""Lab 1 · Diseño mantenible: SOLID y patrones clásicos, con pruebas que los exigen.

Cada sección pide un patrón y los tests comprueban la **propiedad de diseño**
(no solo el resultado): por ejemplo, que puedas añadir un descuento NUEVO sin
modificar `calcular_total` (principio abierto/cerrado), o que `ServicioRegistro`
reciba sus dependencias por el constructor (inversión de dependencias).

Convenciones: los importes son enteros en **centavos** (nunca `float` para dinero).

Ejecuta los tests con:
    python -m unittest test_lab01_patrones_solid -v
"""
import time
from dataclasses import dataclass, field


# ==========================================================================
# 1. Strategy + Open/Closed: descuentos intercambiables
# ==========================================================================
class Descuento:
    """Interfaz: `aplicar(subtotal)` recibe centavos y devuelve el total a pagar en centavos."""

    def aplicar(self, subtotal):
        raise NotImplementedError


class SinDescuento(Descuento):
    """Devuelve el subtotal sin cambios."""

    def aplicar(self, subtotal):
        return subtotal


class Porcentaje(Descuento):
    """`Porcentaje(p)`: descuenta p % (0 ≤ p ≤ 100, si no ValueError).

    El importe descontado se redondea hacia ABAJO (a favor de la tienda):
    total = subtotal - subtotal * p // 100.
    """

    def __init__(self, porcentaje):
        if not 0 <= porcentaje <= 100:
            raise ValueError("porcentaje fuera de rango")
        self.porcentaje = porcentaje

    def aplicar(self, subtotal):
        return subtotal - subtotal * self.porcentaje // 100


class MontoFijoSiSuperaMinimo(Descuento):
    """`MontoFijoSiSuperaMinimo(minimo, monto)`: si subtotal >= minimo resta `monto`
    (el total nunca baja de 0); si no, no cambia nada."""

    def __init__(self, minimo, monto):
        self.minimo = minimo
        self.monto = monto

    def aplicar(self, subtotal):
        return max(0, subtotal - self.monto) if subtotal >= self.minimo else subtotal


class Combinado(Descuento):
    """`Combinado(*descuentos)`: los aplica EN ORDEN, cada uno sobre el resultado del anterior."""

    def __init__(self, *descuentos):
        self.descuentos = descuentos

    def aplicar(self, subtotal):
        for d in self.descuentos:
            subtotal = d.aplicar(subtotal)
        return subtotal


def calcular_total(lineas, descuento=None):
    """`lineas` es una lista de `(nombre, precio_centavos, cantidad)`.

    subtotal = Σ precio × cantidad; luego se aplica `descuento` (por defecto
    `SinDescuento`).  Cantidad ≤ 0 o precio < 0 → ValueError.
    Esta función NO debe conocer los tipos concretos de descuento.
    """
    subtotal = 0
    for _, precio, cantidad in lineas:
        if cantidad <= 0 or precio < 0:
            raise ValueError("línea inválida")
        subtotal += precio * cantidad
    return (descuento or SinDescuento()).aplicar(subtotal)


# ==========================================================================
# 2. Observer: bus de eventos
# ==========================================================================
class EventBus:
    """Publicador/suscriptor desacoplado.

    * `suscribir(evento, fn)` → devuelve una función `cancelar()` que quita ESA suscripción
      (llamarla dos veces es inofensivo).  `evento="*"` recibe todos los eventos.
    * `publicar(evento, **datos)`: llama `fn(evento, datos)` a los suscriptores del evento y
      luego a los de "*", en orden de suscripción.  Devuelve cuántos handlers terminaron
      sin error.  Si un handler lanza una excepción NO se interrumpe a los demás: la
      excepción se guarda en la lista `self.errores` como `(evento, excepcion)`.
    * Un handler puede cancelarse a sí mismo durante `publicar` sin romper la iteración.
    """

    def __init__(self):
        self._handlers = {}
        self.errores = []

    def suscribir(self, evento, fn):
        entrada = (fn,)
        self._handlers.setdefault(evento, []).append(entrada)

        def cancelar():
            lista = self._handlers.get(evento, [])
            if entrada in lista:
                lista.remove(entrada)
        return cancelar

    def publicar(self, evento, **datos):
        ok = 0
        for clave in ((evento,) if evento == "*" else (evento, "*")):
            for (fn,) in list(self._handlers.get(clave, [])):
                try:
                    fn(evento, datos)
                    ok += 1
                except Exception as e:      # noqa: BLE001
                    self.errores.append((evento, e))
        return ok


# ==========================================================================
# 3. Factory / Registro (extensible sin `if/elif`)
# ==========================================================================
class Registro:
    """Registro de clases por nombre.

    * `@registro.registrar("email")` registra la clase decorada (y la devuelve intacta).
      Un nombre repetido → ValueError.
    * `crear(nombre, *args, **kwargs)` instancia la clase registrada; si no existe lanza
      `KeyError` cuyo mensaje incluye los nombres disponibles ordenados.
    * `nombres()` → lista ordenada.
    """

    def __init__(self):
        self._clases = {}

    def registrar(self, nombre):
        def deco(cls):
            if nombre in self._clases:
                raise ValueError(f"'{nombre}' ya está registrado")
            self._clases[nombre] = cls
            return cls
        return deco

    def crear(self, nombre, *args, **kwargs):
        if nombre not in self._clases:
            raise KeyError(f"'{nombre}' no existe; disponibles: {self.nombres()}")
        return self._clases[nombre](*args, **kwargs)

    def nombres(self):
        return sorted(self._clases)


# ==========================================================================
# 4. Repository + inyección de dependencias (DIP)
# ==========================================================================
@dataclass
class Usuario:
    email: str
    password_hash: str
    id: int = None


class EmailYaRegistrado(Exception):
    """Se intentó registrar un email que ya existe."""


class DatosInvalidos(Exception):
    """Email o contraseña inválidos."""


class RepoUsuariosMemoria:
    """Repositorio en memoria con ids autoincrementales desde 1.

    * `guardar(usuario)`: asigna `usuario.id` si es None y lo guarda (o reemplaza si ya existía);
      devuelve el usuario.
    * `obtener(id)` → Usuario o None.   * `buscar_por_email(email)` → Usuario o None.
    * `eliminar(id)` → True si existía.  * `listar()` → lista ordenada por id.
    """

    def __init__(self):
        self._datos = {}
        self._sig = 1

    def guardar(self, usuario):
        if usuario.id is None:
            usuario.id = self._sig
            self._sig += 1
        self._datos[usuario.id] = usuario
        return usuario

    def obtener(self, id):
        return self._datos.get(id)

    def buscar_por_email(self, email):
        return next((u for u in self._datos.values() if u.email == email), None)

    def eliminar(self, id):
        return self._datos.pop(id, None) is not None

    def listar(self):
        return [self._datos[k] for k in sorted(self._datos)]


class ServicioRegistro:
    """Caso de uso "registrar usuario" con TODAS sus dependencias inyectadas.

    `ServicioRegistro(repo, hasher, notificador)`:
      * `hasher(password) -> str`  * `notificador(email)` se llama tras guardar.
    `registrar(email, password)`:
      1. email se normaliza (`strip().lower()`) y debe contener exactamente una '@' con texto a
         ambos lados, si no `DatosInvalidos`.  La contraseña debe tener ≥ 8 caracteres.
      2. Si el email ya existe → `EmailYaRegistrado` (y NO se notifica).
      3. Guarda `Usuario(email, hasher(password))`, notifica y devuelve el usuario guardado.
    Si el notificador falla, el usuario YA queda guardado (la excepción se propaga).
    """

    def __init__(self, repo, hasher, notificador):
        self.repo = repo
        self.hasher = hasher
        self.notificador = notificador

    def registrar(self, email, password):
        email = email.strip().lower()
        partes = email.split("@")
        if len(partes) != 2 or not partes[0] or not partes[1]:
            raise DatosInvalidos("email inválido")
        if len(password) < 8:
            raise DatosInvalidos("contraseña demasiado corta")
        if self.repo.buscar_por_email(email):
            raise EmailYaRegistrado(email)
        usuario = self.repo.guardar(Usuario(email, self.hasher(password)))
        self.notificador(email)
        return usuario


# ==========================================================================
# 5. Adapter: envolver una API heredada
# ==========================================================================
@dataclass
class ResultadoPago:
    ok: bool
    referencia: str = None
    error: str = None


class AdaptadorPasarela:
    """Adapta una pasarela heredada a la interfaz limpia `cobrar(monto_centavos, tarjeta)`.

    La pasarela heredada expone `cobrar_centavos(tarjeta, monto) -> dict` con
    `{"codigo": "00", "ref": "..."}` en éxito o `{"codigo": "05"|"51"|..., "ref": None}` en fallo,
    y puede lanzar `TimeoutError`.  El adaptador:
      * valida `monto_centavos > 0` (ValueError),
      * devuelve `ResultadoPago(True, ref)` si el código es "00",
      * `ResultadoPago(False, None, "rechazado (<codigo>)")` si no,
      * y convierte `TimeoutError` en `ResultadoPago(False, None, "timeout")`.
    """

    def __init__(self, legado):
        self.legado = legado

    def cobrar(self, monto_centavos, tarjeta):
        if monto_centavos <= 0:
            raise ValueError("monto debe ser > 0")
        try:
            r = self.legado.cobrar_centavos(tarjeta, monto_centavos)
        except TimeoutError:
            return ResultadoPago(False, None, "timeout")
        if r["codigo"] == "00":
            return ResultadoPago(True, r["ref"])
        return ResultadoPago(False, None, f"rechazado ({r['codigo']})")


# ==========================================================================
# 6. Decorator: comportamiento transversal sin tocar la función
# ==========================================================================
def reintentar(veces, excepciones=(Exception,), esperas=(), dormir=time.sleep):
    """Decorador: reintenta la función hasta `veces` intentos TOTALES si lanza una de `excepciones`.

    * Entre intentos llama `dormir(esperas[i])` (el i-ésimo fallo usa `esperas[i]`; si la lista
      es más corta se reutiliza el último valor; si está vacía no duerme).
    * Si se agotan los intentos relanza la ÚLTIMA excepción.
    * Excepciones que no están en `excepciones` se propagan de inmediato.
    * Conserva `__name__` y `__doc__` (usa `functools.wraps`).
    * `veces < 1` → ValueError al decorar.
    """
    import functools
    if veces < 1:
        raise ValueError("veces debe ser >= 1")

    def deco(fn):
        @functools.wraps(fn)
        def envoltura(*args, **kwargs):
            for intento in range(veces):
                try:
                    return fn(*args, **kwargs)
                except excepciones:
                    if intento == veces - 1:
                        raise
                    if esperas:
                        dormir(esperas[min(intento, len(esperas) - 1)])
        return envoltura
    return deco


def memoizar_con_ttl(ttl, reloj=time.monotonic):
    """Decorador: cachea el resultado por argumentos posicionales hashables durante `ttl` segundos.

    El reloj es inyectable (para probar sin esperar).  La función decorada expone
    `invalidar()` que vacía la caché y `.llamadas` (cuántas veces se ejecutó la función real).
    """
    import functools

    def deco(fn):
        cache = {}

        @functools.wraps(fn)
        def envoltura(*args):
            ahora = reloj()
            if args in cache and ahora - cache[args][0] < ttl:
                return cache[args][1]
            valor = fn(*args)
            envoltura.llamadas += 1
            cache[args] = (ahora, valor)
            return valor

        envoltura.llamadas = 0
        envoltura.invalidar = cache.clear
        return envoltura
    return deco


# ==========================================================================
# 7. Result: errores como valores
# ==========================================================================
@dataclass(frozen=True)
class Ok:
    valor: object

    def es_ok(self):
        return True

    def map(self, fn):
        return Ok(fn(self.valor))

    def and_then(self, fn):
        return fn(self.valor)

    def unwrap_or(self, defecto):
        return self.valor


@dataclass(frozen=True)
class Err:
    error: object

    def es_ok(self):
        return False

    def map(self, fn):
        return self

    def and_then(self, fn):
        return self

    def unwrap_or(self, defecto):
        return defecto


def intentar(fn, *args, **kwargs):
    """Ejecuta `fn`; devuelve `Ok(resultado)` o `Err(excepcion)` (solo `Exception`, no `BaseException`)."""
    try:
        return Ok(fn(*args, **kwargs))
    except Exception as e:      # noqa: BLE001
        return Err(e)
```

**Complejidad**

| Elemento | Tiempo | Notas |
|---|---|---|
| `calcular_total` | O(líneas + descuentos) | cada descuento es O(1) |
| `EventBus.publicar` | O(suscriptores) | copia la lista: O(s) memoria extra |
| `Registro.crear` | O(1) (+ O(n log n) solo al construir el error) | |
| `RepoUsuariosMemoria.buscar_por_email` | O(n) | en una BD real sería un índice único → O(log n) |
| `memoizar_con_ttl` | O(1) por llamada | la caché crece sin límite: en producción, LRU + TTL |


---

## Lab 2 — SQL avanzado, normalización y migraciones

**Ideas clave**
- **Piensa en conjuntos, no en bucles:** cada consulta de `q_*` se prueba contra un cálculo hecho con bucles en Python sobre datos aleatorios. Si tu SQL coincide en 3 bases distintas, es correcto por construcción y no por suerte con un ejemplo.
- **Filtrar antes de agregar:** el estado `pagado` va en el `WHERE` (filas que entran al grupo), no en el `HAVING` (grupos que sobreviven). `HAVING` solo para condiciones sobre agregados (`COUNT(DISTINCT ...) >= ?`).
- **`COUNT(DISTINCT pedido_id)`:** al unir `pedidos` con `items` cada pedido aparece una vez por ítem; `COUNT(*)` contaría ítems, no pedidos.
- **Anti-join:** "clientes sin pedidos" = `LEFT JOIN ... WHERE p.id IS NULL` o `NOT EXISTS`. Evita `NOT IN` con subconsultas que puedan devolver `NULL` (la comparación con `NULL` es desconocida y no devuelve filas).
- **Funciones de ventana:** `ROW_NUMBER() OVER (PARTITION BY categoria ORDER BY unidades DESC, nombre)` para "el mejor de cada grupo" (el desempate determinista es parte del enunciado); `SUM(...) OVER (ORDER BY mes)` para acumulados; `LAG(fecha)` para "el valor anterior". `DENSE_RANK` mantiene empates sin dejar huecos (1,1,2) mientras `RANK` salta (1,1,3).
- **CTE recursiva:** `WITH RECURSIVE` = caso base (`UNION ALL`) paso recursivo; el `nivel` se incrementa en cada vuelta. Con una cadena de 2 000 niveles comprueba que no explota. Un ciclo en los datos la haría infinita: en producción limita la profundidad.
- **Normalización:** de una tabla plana a `cliente`/`producto`/`pedido`/`linea`: cada hecho vive en UN solo lugar (3FN). Las restricciones (`UNIQUE(email)`, `CHECK(cantidad > 0)`, claves foráneas, PK compuesta) hacen que los datos inválidos sean **imposibles**, no solo "mal vistos".
- **Migración de datos:** `INSERT ... SELECT ... GROUP BY` deduplica; el test comprueba que los totales por pedido se conservan (la migración no puede cambiar el negocio) y que `PRAGMA foreign_key_check` queda vacío.
- **Migraciones versionadas:** tabla `schema_version`; aplicar solo versiones mayores a la actual, ordenadas; cada una **atómica** (script + registro de versión en la misma transacción) para que un fallo a medias no deje la BD en un estado que ninguna versión describe. Ejecutar dos veces no debe hacer nada (idempotencia).

### Archivo: `lab02_sql.py`
```python
"""Lab 2 · SQL avanzado, modelado relacional y migraciones (con SQLite).

SQLite viene con Python (`sqlite3`), así que no instalas nada.  Es un motor real:
soporta CTEs recursivas, *window functions*, claves foráneas y transacciones.
Todo lo que practiques aquí se traslada casi igual a PostgreSQL.

Cómo funciona este lab
----------------------
Cada función `q_*` devuelve una **cadena SQL** (un único `SELECT`).  Los tests crean una
base de datos con el esquema de abajo, ejecutan tu SQL y comparan el resultado con el que
calculan en Python con bucles.  Las columnas deben llamarse EXACTAMENTE como se indica
(usa `AS`) y respetar el orden de filas pedido.  Los parámetros se pasan con `?`.

Esquema de práctica (importes en centavos; solo los pedidos con estado 'pagado' cuentan
como ventas):

    clientes(id, nombre, pais)
    productos(id, nombre, categoria, precio)
    pedidos(id, cliente_id, fecha 'YYYY-MM-DD', estado)       -- estado: 'pagado'|'pendiente'|'cancelado'
    items(pedido_id, producto_id, cantidad, precio_unit)
    empleados(id, nombre, jefe_id, depto, salario)             -- jefe_id NULL = director

Ejecuta los tests con:
    python -m unittest test_lab02_sql -v
"""


# ==========================================================================
# 1. Consultas analíticas
# ==========================================================================
def q_ventas_por_pais():
    """Columnas `pais`, `total` (Σ cantidad × precio_unit de pedidos 'pagado').

    Solo países con ventas. Orden: `total` descendente y luego `pais` ascendente.
    """
    return """
        SELECT c.pais AS pais, SUM(i.cantidad * i.precio_unit) AS total
        FROM pedidos p
        JOIN clientes c ON c.id = p.cliente_id
        JOIN items i ON i.pedido_id = p.id
        WHERE p.estado = 'pagado'
        GROUP BY c.pais
        ORDER BY total DESC, pais ASC
    """


def q_clientes_sin_pedidos():
    """Columna `nombre`: clientes que no tienen NINGÚN pedido (de cualquier estado), orden alfabético.

    Pista: anti-join con `LEFT JOIN ... WHERE pedidos.id IS NULL` (o `NOT EXISTS`).
    """
    return """
        SELECT c.nombre AS nombre
        FROM clientes c
        LEFT JOIN pedidos p ON p.cliente_id = c.id
        WHERE p.id IS NULL
        ORDER BY nombre
    """


def q_clientes_vip():
    """Parámetros posicionales: `(min_pedidos, min_gasto)`.

    Columnas `nombre`, `pedidos` (nº de pedidos pagados distintos), `gasto` (Σ importes pagados).
    Solo clientes con `pedidos >= ?` y `gasto >= ?`.  Orden: `gasto` desc, `nombre` asc.
    Pista: `GROUP BY` + `HAVING` (filtra grupos), no `WHERE`.
    """
    return """
        SELECT c.nombre AS nombre,
               COUNT(DISTINCT p.id) AS pedidos,
               SUM(i.cantidad * i.precio_unit) AS gasto
        FROM clientes c
        JOIN pedidos p ON p.cliente_id = c.id AND p.estado = 'pagado'
        JOIN items i ON i.pedido_id = p.id
        GROUP BY c.id
        HAVING COUNT(DISTINCT p.id) >= ? AND SUM(i.cantidad * i.precio_unit) >= ?
        ORDER BY gasto DESC, nombre ASC
    """


def q_top_producto_por_categoria():
    """Columnas `categoria`, `producto`, `unidades`: el producto MÁS VENDIDO (Σ cantidad en
    pedidos pagados) de cada categoría.  Empate → nombre de producto ascendente.
    Solo categorías con ventas.  Orden por `categoria`.

    Pista: `ROW_NUMBER() OVER (PARTITION BY categoria ORDER BY unidades DESC, producto)`.
    """
    return """
        SELECT categoria, producto, unidades FROM (
            SELECT pr.categoria AS categoria, pr.nombre AS producto, SUM(i.cantidad) AS unidades,
                   ROW_NUMBER() OVER (PARTITION BY pr.categoria
                                      ORDER BY SUM(i.cantidad) DESC, pr.nombre ASC) AS rn
            FROM items i
            JOIN pedidos p ON p.id = i.pedido_id AND p.estado = 'pagado'
            JOIN productos pr ON pr.id = i.producto_id
            GROUP BY pr.id
        )
        WHERE rn = 1
        ORDER BY categoria
    """


def q_acumulado_mensual():
    """Columnas `mes` ('YYYY-MM'), `ventas` (Σ pagado del mes), `acumulado` (suma corrida hasta ese mes
    inclusive).  Solo meses con ventas, orden cronológico.

    Pista: agrega por mes en una subconsulta/CTE y usa `SUM(ventas) OVER (ORDER BY mes)`.
    """
    return """
        WITH mensual AS (
            SELECT strftime('%Y-%m', p.fecha) AS mes, SUM(i.cantidad * i.precio_unit) AS ventas
            FROM pedidos p JOIN items i ON i.pedido_id = p.id
            WHERE p.estado = 'pagado'
            GROUP BY mes
        )
        SELECT mes, ventas, SUM(ventas) OVER (ORDER BY mes) AS acumulado
        FROM mensual
        ORDER BY mes
    """


def q_subordinados():
    """Parámetro: `(jefe_id,)`.  Columnas `id`, `nombre`, `nivel`: TODOS los empleados que dependen
    directa o indirectamente del jefe (sin incluirlo), con `nivel` 1 = reporte directo, 2 = el
    reporte de un reporte, etc.  Orden: `nivel`, `id`.

    Pista: CTE recursiva (`WITH RECURSIVE`): caso base = reportes directos; paso = hijos de lo ya hallado.
    """
    return """
        WITH RECURSIVE arbol(id, nombre, nivel) AS (
            SELECT id, nombre, 1 FROM empleados WHERE jefe_id = ?
            UNION ALL
            SELECT e.id, e.nombre, a.nivel + 1
            FROM empleados e JOIN arbol a ON e.jefe_id = a.id
        )
        SELECT id, nombre, nivel FROM arbol ORDER BY nivel, id
    """


def q_ranking_salarios():
    """Columnas `depto`, `nombre`, `salario`, `posicion`: los 2 salarios MÁS ALTOS distintos de cada
    departamento (si hay empate en salario, todos los empatados entran con la misma posición:
    `DENSE_RANK`).  Orden: `depto`, `posicion`, `nombre`.
    """
    return """
        SELECT depto, nombre, salario, posicion FROM (
            SELECT depto, nombre, salario,
                   DENSE_RANK() OVER (PARTITION BY depto ORDER BY salario DESC) AS posicion
            FROM empleados
        )
        WHERE posicion <= 2
        ORDER BY depto, posicion, nombre
    """


def q_ultimo_pedido_por_cliente():
    """Columnas `cliente`, `pedido_id`, `fecha`: el pedido MÁS RECIENTE (cualquier estado) de cada cliente
    que tenga pedidos.  Empate de fecha → mayor `id`.  Orden por `cliente` (nombre)."""
    return """
        SELECT cliente, pedido_id, fecha FROM (
            SELECT c.nombre AS cliente, p.id AS pedido_id, p.fecha AS fecha,
                   ROW_NUMBER() OVER (PARTITION BY c.id ORDER BY p.fecha DESC, p.id DESC) AS rn
            FROM pedidos p JOIN clientes c ON c.id = p.cliente_id
        )
        WHERE rn = 1
        ORDER BY cliente
    """


def q_dias_desde_pedido_anterior():
    """Columnas `cliente_id`, `pedido_id`, `dias`: para cada pedido (cualquier estado), los días enteros
    transcurridos desde el pedido anterior del MISMO cliente (orden por fecha, luego id);
    `NULL` en el primero.  Orden: `cliente_id`, `fecha`, `pedido_id`.

    Pista: `LAG(fecha) OVER (PARTITION BY cliente_id ORDER BY fecha, id)` y `julianday()`.
    """
    return """
        SELECT cliente_id, pedido_id,
               CAST(julianday(fecha) - julianday(anterior) AS INTEGER) AS dias
        FROM (
            SELECT cliente_id, id AS pedido_id, fecha,
                   LAG(fecha) OVER (PARTITION BY cliente_id ORDER BY fecha, id) AS anterior
            FROM pedidos
        )
        ORDER BY cliente_id, fecha, pedido_id
    """


# ==========================================================================
# 2. Normalización: de una tabla plana a 3FN
# ==========================================================================
def ddl_normalizado():
    """Devuelve un SCRIPT SQL (varias sentencias) que crea el esquema normalizado a partir de la tabla plana
    `pedidos_planos(pedido_id, cliente_email, cliente_nombre, sku, producto_nombre, precio_cents,
    cantidad, fecha)`.  Tablas y columnas EXACTAS:

        cliente(id INTEGER PK, email TEXT NOT NULL UNIQUE, nombre TEXT NOT NULL)
        producto(sku TEXT PK, nombre TEXT NOT NULL, precio_cents INTEGER NOT NULL CHECK(precio_cents >= 0))
        pedido(id INTEGER PK, cliente_id → cliente(id) NOT NULL, fecha TEXT NOT NULL)
        linea(pedido_id → pedido(id), sku → producto(sku), cantidad INTEGER NOT NULL CHECK(cantidad > 0),
              precio_cents INTEGER NOT NULL, PRIMARY KEY (pedido_id, sku))

    Las claves foráneas deben DECLARARSE (`REFERENCES`).
    """
    return """
        CREATE TABLE cliente (
            id INTEGER PRIMARY KEY,
            email TEXT NOT NULL UNIQUE,
            nombre TEXT NOT NULL
        );
        CREATE TABLE producto (
            sku TEXT PRIMARY KEY,
            nombre TEXT NOT NULL,
            precio_cents INTEGER NOT NULL CHECK (precio_cents >= 0)
        );
        CREATE TABLE pedido (
            id INTEGER PRIMARY KEY,
            cliente_id INTEGER NOT NULL REFERENCES cliente(id),
            fecha TEXT NOT NULL
        );
        CREATE TABLE linea (
            pedido_id INTEGER NOT NULL REFERENCES pedido(id),
            sku TEXT NOT NULL REFERENCES producto(sku),
            cantidad INTEGER NOT NULL CHECK (cantidad > 0),
            precio_cents INTEGER NOT NULL,
            PRIMARY KEY (pedido_id, sku)
        );
    """


def sql_migracion_datos():
    """SCRIPT SQL que copia los datos de `pedidos_planos` a las tablas normalizadas, sin duplicados:
    un cliente por email, un producto por sku, un pedido por `pedido_id`, una línea por (pedido, sku).
    El orden de los `INSERT` debe respetar las claves foráneas.
    """
    return """
        INSERT INTO cliente (email, nombre)
            SELECT cliente_email, MIN(cliente_nombre) FROM pedidos_planos GROUP BY cliente_email;
        INSERT INTO producto (sku, nombre, precio_cents)
            SELECT sku, MIN(producto_nombre), MIN(precio_cents) FROM pedidos_planos GROUP BY sku;
        INSERT INTO pedido (id, cliente_id, fecha)
            SELECT pp.pedido_id, c.id, MIN(pp.fecha)
            FROM pedidos_planos pp JOIN cliente c ON c.email = pp.cliente_email
            GROUP BY pp.pedido_id;
        INSERT INTO linea (pedido_id, sku, cantidad, precio_cents)
            SELECT pedido_id, sku, SUM(cantidad), MIN(precio_cents)
            FROM pedidos_planos GROUP BY pedido_id, sku;
    """


# ==========================================================================
# 3. Migraciones versionadas
# ==========================================================================
def version_actual(conn):
    """Versión más alta aplicada según la tabla `schema_version(version INTEGER PRIMARY KEY, aplicada_en TEXT)`;
    0 si la tabla no existe o está vacía.  No debe fallar en una base nueva."""
    existe = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_version'").fetchone()
    if not existe:
        return 0
    fila = conn.execute("SELECT MAX(version) FROM schema_version").fetchone()
    return fila[0] or 0


def aplicar_migraciones(conn, migraciones):
    """Aplica, en orden de versión, las migraciones PENDIENTES y devuelve la lista de versiones aplicadas.

    `migraciones` es una lista de `(version:int, script_sql:str)` (puede venir desordenada).
    * Crea `schema_version` si no existe y registra cada versión aplicada.
    * Es **idempotente**: llamarla otra vez no repite nada.
    * Cada migración es **atómica**: o se aplica entera junto con su fila en `schema_version`, o no
      queda rastro (si el script falla se hace rollback y se relanza la excepción; las anteriores
      siguen aplicadas).
    * Versiones duplicadas en la lista → ValueError antes de tocar la base.
    Pista: `conn.executescript` confirma la transacción en curso; usa `BEGIN`/`COMMIT`/`ROLLBACK`
    explícitos dentro del script o `conn.execute("BEGIN")` y ejecuta sentencia a sentencia.
    """
    versiones = [v for v, _ in migraciones]
    if len(set(versiones)) != len(versiones):
        raise ValueError("versiones duplicadas")
    conn.execute("CREATE TABLE IF NOT EXISTS schema_version "
                 "(version INTEGER PRIMARY KEY, aplicada_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    conn.commit()
    actual = version_actual(conn)
    aplicadas = []
    for version, script in sorted(migraciones):
        if version <= actual:
            continue
        try:
            conn.executescript(f"BEGIN;\n{script}\nINSERT INTO schema_version (version) VALUES ({int(version)});\nCOMMIT;")
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        aplicadas.append(version)
    return aplicadas
```

**Complejidad**

| Consulta / función | Coste típico | Notas |
|---|---|---|
| `q_ventas_por_pais`, `q_clientes_vip` | O(items) + ordenar | con índice en `items(pedido_id)` el join evita el producto cartesiano |
| `q_top_producto_por_categoria` | O(n log n) | la ventana ordena por partición |
| `q_acumulado_mensual` | O(m log m) | m = meses |
| `q_subordinados` | O(subárbol) | un paso por nivel |
| `q_dias_desde_pedido_anterior` | O(n log n) | `LAG` sobre partición ordenada |
| `aplicar_migraciones` | O(k log k) | k = migraciones; cada una cuesta lo que cueste su DDL |


---

## Lab 3 — Internos de bases de datos

**Ideas clave**
- **MVCC (snapshot isolation):** cada clave guarda una lista de versiones `(ts_commit, valor)`. Una transacción lee "el mundo tal como estaba en su `snapshot_ts`", así que **lectores y escritores no se bloquean**. La lectura se hace con búsqueda binaria sobre los `ts` (O(log v)).
- **Primero en confirmar gana:** al hacer `commit`, si CUALQUIERA de las claves escritas tiene una versión con `ts > snapshot_ts`, otra transacción concurrente escribió antes → `ConflictoEscritura` y la transacción se aborta. Escrituras sobre claves distintas no chocan.
- **Write skew:** snapshot isolation NO es serializable. El test `write_skew` lo demuestra: dos transacciones leen `x+y >= 2`, cada una baja una variable distinta, ambas confirman y el invariante `x+y >= 1` se rompe. Para evitarlo se necesita `SELECT ... FOR UPDATE` o aislamiento SERIALIZABLE.
- **Limpieza (VACUUM):** una versión solo puede borrarse si ninguna transacción activa puede verla: se conserva la última versión visible para el snapshot **más antiguo** activo y todo lo posterior. Una clave cuyo único resto es una lápida (borrado) desaparece del todo.
- **Transferencias atómicas:** `BEGIN IMMEDIATE` toma el bloqueo de escritura desde el principio, así que dos transferencias concurrentes se serializan y nunca se gasta dos veces el mismo saldo. Todo error (validación, saldo, un trigger que falla a mitad) termina en `ROLLBACK`: el invariante "la suma de saldos no cambia" se prueba con 8 hilos.
- **Bloqueo optimista:** `UPDATE ... WHERE id = ? AND version = ?`; si `rowcount == 0` alguien se adelantó. No retienes locks mientras el usuario "piensa". El reintento vuelve a **leer** y vuelve a calcular (no reutiliza el valor viejo). Es la base del `If-Match`/ETag en HTTP.
- **Índices:** `EXPLAIN QUERY PLAN` distingue `SEARCH` (usa el índice para saltar a las filas) de `SCAN` (recorre todo, aunque lo haga sobre un índice cubriente). Reglas que los tests verifican: prefijo izquierdo, igualdad primero y rango al final, y que `total + 0 = ?` o una función sobre la columna **anula** el índice (no es *sargable*).
- **Árbol B:** nodos con entre `t-1` y `2t-1` claves; la inserción **divide preventivamente** los nodos llenos al bajar, así nunca hay que subir de nuevo. La altura es O(log_t n): con `t=16` y 20 000 claves son ≤ 4 nodos por búsqueda, es decir, ≤ 4 lecturas de página en disco. `rango` baja a la primera clave ≥ `lo` y recorre en orden sin tocar el resto.

### Archivo: `lab03_bd_internos.py`
```python
"""Lab 3 - Internos de bases de datos: MVCC, transacciones, bloqueo optimista, índices y B-Tree.

Reglas del laboratorio
----------------------
* Solo biblioteca estándar (sqlite3, threading, bisect, re).
* Todo el dinero se expresa en centavos enteros.
* Los tests incluyen pruebas con hilos y comparaciones contra un modelo simple (dict).
"""
import re
from bisect import bisect_left, insort

# ---------------------------------------------------------------------------
# Parte A - MVCC con aislamiento por instantánea (snapshot isolation)
# ---------------------------------------------------------------------------


class ConflictoEscritura(Exception):
    """Dos transacciones concurrentes escribieron la misma clave (gana la primera en confirmar)."""


class TransaccionCerrada(RuntimeError):
    """Se intentó usar una transacción ya confirmada o abortada."""


_BORRADO = object()   # marca de lápida (tombstone)


class MVCCStore:
    """Almacén clave-valor multiversión.

    Cada clave guarda una lista ordenada de versiones ``(ts_commit, valor)``.
    Una transacción lee siempre como estaba el almacén en el instante en que empezó
    (``snapshot_ts``) y al confirmar falla si alguna clave que escribió fue
    confirmada por otra transacción después de ese instante ("first committer wins").
    """

    def __init__(self):
        self._versiones = {}     # clave -> [(ts, valor | _BORRADO), ...] ascendente por ts
        self._reloj = 0
        self._activas = []       # snapshot_ts de las transacciones abiertas

    def begin(self):
        """Abre una transacción con la instantánea del momento actual."""
        self._activas.append(self._reloj)
        return Transaccion(self, self._reloj)

    def leer(self, clave, default=None):
        """Último valor confirmado de ``clave`` (fuera de cualquier transacción)."""
        return self._leer_en(clave, self._reloj, default)

    def instantanea(self):
        """dict con el último valor confirmado de cada clave no borrada."""
        return {k: v for k in self._versiones
                if (v := self._leer_en(k, self._reloj, _BORRADO)) is not _BORRADO}

    def total_versiones(self):
        return sum(len(v) for v in self._versiones.values())

    def limpiar(self):
        """Elimina versiones que ninguna transacción activa puede ver (VACUUM).

        Devuelve cuántas versiones se descartaron.
        """
        piso = min(self._activas) if self._activas else self._reloj
        descartadas = 0
        for clave in list(self._versiones):
            vers = self._versiones[clave]
            # índice de la última versión visible para la transacción más antigua
            base = -1
            for i, (ts, _) in enumerate(vers):
                if ts <= piso:
                    base = i
                else:
                    break
            nuevas = vers[base:] if base >= 0 else vers
            if len(nuevas) == 1 and nuevas[0][1] is _BORRADO and nuevas[0][0] <= piso:
                nuevas = []
            descartadas += len(vers) - len(nuevas)
            if nuevas:
                self._versiones[clave] = nuevas
            else:
                del self._versiones[clave]
        return descartadas

    # -- internos -----------------------------------------------------------
    def _leer_en(self, clave, ts, default):
        vers = self._versiones.get(clave)
        if not vers:
            return default
        # búsqueda binaria por ts
        lo, hi = 0, len(vers)
        while lo < hi:
            medio = (lo + hi) // 2
            if vers[medio][0] <= ts:
                lo = medio + 1
            else:
                hi = medio
        if lo == 0:
            return default
        valor = vers[lo - 1][1]
        return default if valor is _BORRADO else valor

    def _ultimo_ts(self, clave):
        vers = self._versiones.get(clave)
        return vers[-1][0] if vers else 0

    def _cerrar(self, snapshot_ts):
        self._activas.remove(snapshot_ts)


class Transaccion:
    def __init__(self, store, snapshot_ts):
        self._store = store
        self.snapshot_ts = snapshot_ts
        self._escrituras = {}
        self.estado = "activa"

    def _exigir_activa(self):
        if self.estado != "activa":
            raise TransaccionCerrada(f"la transacción está {self.estado}")

    def get(self, clave, default=None):
        self._exigir_activa()
        if clave in self._escrituras:
            v = self._escrituras[clave]
            return default if v is _BORRADO else v
        return self._store._leer_en(clave, self.snapshot_ts, default)

    def put(self, clave, valor):
        self._exigir_activa()
        self._escrituras[clave] = valor

    def delete(self, clave):
        self._exigir_activa()
        self._escrituras[clave] = _BORRADO

    def commit(self):
        """Confirma. Devuelve el ts de commit o lanza ConflictoEscritura (y aborta)."""
        self._exigir_activa()
        for clave in self._escrituras:
            if self._store._ultimo_ts(clave) > self.snapshot_ts:
                self.rollback()
                raise ConflictoEscritura(f"conflicto en {clave!r}")
        st = self._store
        st._reloj += 1
        for clave, valor in self._escrituras.items():
            st._versiones.setdefault(clave, []).append((st._reloj, valor))
        self.estado = "confirmada"
        st._cerrar(self.snapshot_ts)
        return st._reloj

    def rollback(self):
        self._exigir_activa()
        self._escrituras.clear()
        self.estado = "abortada"
        self._store._cerrar(self.snapshot_ts)


# ---------------------------------------------------------------------------
# Parte B - Transacciones SQL: transferencias atómicas y bloqueo optimista
# ---------------------------------------------------------------------------


class SaldoInsuficiente(Exception):
    pass


class CuentaInexistente(Exception):
    pass


def transferir(conn, origen, destino, monto):
    """Mueve ``monto`` centavos de ``origen`` a ``destino`` de forma atómica.

    ``conn`` está en modo autocommit (``isolation_level=None``); tabla ``cuentas(id, saldo)``.
    * monto <= 0 o origen == destino -> ValueError (sin tocar la BD).
    * cuenta inexistente -> CuentaInexistente; saldo insuficiente -> SaldoInsuficiente.
    * Ante cualquier error no debe quedar NINGÚN cambio parcial.
    * Debe ser seguro con varios hilos/conexiones (usa BEGIN IMMEDIATE).
    """
    if monto <= 0 or origen == destino:
        raise ValueError("monto debe ser > 0 y las cuentas distintas")
    conn.execute("BEGIN IMMEDIATE")
    try:
        fila = conn.execute("SELECT saldo FROM cuentas WHERE id = ?", (origen,)).fetchone()
        if fila is None or conn.execute("SELECT 1 FROM cuentas WHERE id = ?", (destino,)).fetchone() is None:
            raise CuentaInexistente(f"{origen} -> {destino}")
        if fila[0] < monto:
            raise SaldoInsuficiente(f"saldo {fila[0]} < {monto}")
        conn.execute("UPDATE cuentas SET saldo = saldo - ? WHERE id = ?", (monto, origen))
        conn.execute("UPDATE cuentas SET saldo = saldo + ? WHERE id = ?", (monto, destino))
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise


class ConflictoVersion(Exception):
    """La fila cambió desde que se leyó (otro proceso la actualizó)."""


class DocumentoInexistente(Exception):
    pass


def actualizar_optimista(conn, doc_id, contenido, version_esperada):
    """UPDATE condicionado por versión sobre ``documentos(id, contenido, version)``.

    Devuelve la nueva versión (``version_esperada + 1``).
    Lanza DocumentoInexistente si el id no existe y ConflictoVersion si la versión no coincide.
    """
    cur = conn.execute(
        "UPDATE documentos SET contenido = ?, version = version + 1 WHERE id = ? AND version = ?",
        (contenido, doc_id, version_esperada))
    if cur.rowcount == 1:
        return version_esperada + 1
    existe = conn.execute("SELECT 1 FROM documentos WHERE id = ?", (doc_id,)).fetchone()
    if existe is None:
        raise DocumentoInexistente(doc_id)
    raise ConflictoVersion(f"{doc_id}: versión esperada {version_esperada}")


def actualizar_con_reintento(conn, doc_id, transformar, max_intentos=10):
    """Lee-modifica-escribe con bloqueo optimista y reintentos.

    Lee (contenido, version), calcula ``transformar(contenido)`` y llama a
    ``actualizar_optimista``. Si hay ConflictoVersion vuelve a leer y reintenta, hasta
    ``max_intentos`` intentos en total; agotados, relanza ConflictoVersion.
    Devuelve la versión final. ``transformar`` se invoca una vez por intento.
    """
    ultimo = None
    for _ in range(max_intentos):
        fila = conn.execute("SELECT contenido, version FROM documentos WHERE id = ?", (doc_id,)).fetchone()
        if fila is None:
            raise DocumentoInexistente(doc_id)
        try:
            return actualizar_optimista(conn, doc_id, transformar(fila[0]), fila[1])
        except ConflictoVersion as e:
            ultimo = e
    raise ultimo


# ---------------------------------------------------------------------------
# Parte C - Índices y planes de ejecución
# ---------------------------------------------------------------------------

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def plan_usa_indice(conn, sql, params=()):
    """Nombre del índice que usa el plan de ``sql`` para BUSCAR filas, o None.

    Usa ``EXPLAIN QUERY PLAN``. Solo cuentan los pasos ``SEARCH`` (un ``SCAN`` recorre
    toda la tabla aunque use un índice cubriente). Para la clave primaria devuelve
    ``"PRIMARY KEY"``.
    """
    for fila in conn.execute("EXPLAIN QUERY PLAN " + sql, params):
        detalle = fila[3]
        if not detalle.startswith("SEARCH"):
            continue
        m = re.search(r"USING (?:COVERING )?INDEX (\S+)", detalle)
        if m:
            return m.group(1)
        if "PRIMARY KEY" in detalle:
            return "PRIMARY KEY"
    return None


def sugerir_indice(tabla, igualdad, rango=None):
    """Sentencia CREATE INDEX para consultas ``col1=? AND col2=? [AND rango>?]``.

    Regla: primero las columnas de igualdad (en el orden dado) y al final la de rango.
    Nombre: ``ix_<tabla>_<col1>_<col2>...``. Valida identificadores (ValueError si alguno
    no es ``[A-Za-z_][A-Za-z0-9_]*``) y exige al menos una columna.
    """
    cols = list(igualdad) + ([rango] if rango else [])
    if not cols:
        raise ValueError("se necesita al menos una columna")
    for ident in [tabla, *cols]:
        if not isinstance(ident, str) or not _IDENT.match(ident):
            raise ValueError(f"identificador inválido: {ident!r}")
    return f"CREATE INDEX ix_{tabla}_{'_'.join(cols)} ON {tabla}({', '.join(cols)})"


# ---------------------------------------------------------------------------
# Parte D - Árbol B
# ---------------------------------------------------------------------------


class NodoB:
    def __init__(self, hoja=True):
        self.hoja = hoja
        self.claves = []
        self.valores = []
        self.hijos = []


class ArbolB:
    """Árbol B de grado mínimo ``t`` (cada nodo no raíz tiene entre t-1 y 2t-1 claves).

    Operaciones: insertar (con división preventiva en el descenso), buscar, items
    (en orden), rango (inclusivo), altura y validar.
    ``ultimo_costo`` guarda cuántos nodos visitó la última llamada a ``buscar``.
    """

    def __init__(self, t=2):
        if t < 2:
            raise ValueError("t debe ser >= 2")
        self.t = t
        self.raiz = NodoB(True)
        self._n = 0
        self.ultimo_costo = 0

    def __len__(self):
        return self._n

    def buscar(self, clave, default=None):
        nodo = self.raiz
        visitados = 0
        while True:
            visitados += 1
            i = bisect_left(nodo.claves, clave)
            if i < len(nodo.claves) and nodo.claves[i] == clave:
                self.ultimo_costo = visitados
                return nodo.valores[i]
            if nodo.hoja:
                self.ultimo_costo = visitados
                return default
            nodo = nodo.hijos[i]

    def __contains__(self, clave):
        marca = object()
        return self.buscar(clave, marca) is not marca

    def insertar(self, clave, valor):
        """Inserta o actualiza. Complejidad O(t log_t n)."""
        if self._actualizar(clave, valor):
            return
        t = self.t
        if len(self.raiz.claves) == 2 * t - 1:
            nueva = NodoB(False)
            nueva.hijos.append(self.raiz)
            self._dividir(nueva, 0)
            self.raiz = nueva
        nodo = self.raiz
        while True:
            i = bisect_left(nodo.claves, clave)
            if nodo.hoja:
                nodo.claves.insert(i, clave)
                nodo.valores.insert(i, valor)
                break
            if len(nodo.hijos[i].claves) == 2 * t - 1:
                self._dividir(nodo, i)
                if clave > nodo.claves[i]:
                    i += 1
            nodo = nodo.hijos[i]
        self._n += 1

    def _actualizar(self, clave, valor):
        nodo = self.raiz
        while True:
            i = bisect_left(nodo.claves, clave)
            if i < len(nodo.claves) and nodo.claves[i] == clave:
                nodo.valores[i] = valor
                return True
            if nodo.hoja:
                return False
            nodo = nodo.hijos[i]

    def _dividir(self, padre, i):
        t = self.t
        y = padre.hijos[i]
        z = NodoB(y.hoja)
        mc, mv = y.claves[t - 1], y.valores[t - 1]
        z.claves, z.valores = y.claves[t:], y.valores[t:]
        y.claves, y.valores = y.claves[:t - 1], y.valores[:t - 1]
        if not y.hoja:
            z.hijos, y.hijos = y.hijos[t:], y.hijos[:t]
        padre.claves.insert(i, mc)
        padre.valores.insert(i, mv)
        padre.hijos.insert(i + 1, z)

    def items(self):
        """Pares (clave, valor) en orden ascendente."""
        def rec(nodo):
            for i, c in enumerate(nodo.claves):
                if not nodo.hoja:
                    yield from rec(nodo.hijos[i])
                yield c, nodo.valores[i]
            if not nodo.hoja:
                yield from rec(nodo.hijos[-1])
        return rec(self.raiz)

    def rango(self, lo, hi):
        """Pares con ``lo <= clave <= hi`` en orden, sin recorrer todo el árbol."""
        def rec(nodo):
            i = bisect_left(nodo.claves, lo)
            n = len(nodo.claves)
            while i < n:
                if not nodo.hoja:
                    yield from rec(nodo.hijos[i])
                if nodo.claves[i] > hi:
                    return
                yield nodo.claves[i], nodo.valores[i]
                i += 1
            if not nodo.hoja:
                yield from rec(nodo.hijos[n])
        return rec(self.raiz)

    def altura(self):
        """Número de niveles (un árbol con solo la raíz tiene altura 1)."""
        h, nodo = 1, self.raiz
        while not nodo.hoja:
            nodo = nodo.hijos[0]
            h += 1
        return h

    def validar(self):
        """Comprueba los invariantes del árbol B; True si se cumplen, ValueError si no."""
        t = self.t
        profundidades = set()

        def rec(nodo, es_raiz, nivel, lo, hi):
            n = len(nodo.claves)
            if n > 2 * t - 1 or (not es_raiz and n < t - 1) or (es_raiz and n < 1 and self._n):
                raise ValueError("número de claves fuera de rango")
            if nodo.claves != sorted(nodo.claves) or len(set(nodo.claves)) != n:
                raise ValueError("claves desordenadas o repetidas")
            if len(nodo.valores) != n:
                raise ValueError("valores desalineados")
            if n and ((lo is not None and nodo.claves[0] <= lo) or (hi is not None and nodo.claves[-1] >= hi)):
                raise ValueError("clave fuera del intervalo del padre")
            if nodo.hoja:
                if nodo.hijos:
                    raise ValueError("hoja con hijos")
                profundidades.add(nivel)
                return n
            if len(nodo.hijos) != n + 1:
                raise ValueError("hijos != claves + 1")
            total = n
            limites = [lo] + nodo.claves + [hi]
            for k, h in enumerate(nodo.hijos):
                total += rec(h, False, nivel + 1, limites[k], limites[k + 1])
            return total

        cuenta = rec(self.raiz, True, 0, None, None)
        if len(profundidades) > 1:
            raise ValueError("hojas a distinta profundidad")
        if cuenta != self._n:
            raise ValueError("el contador de elementos no coincide")
        return True
```

**Complejidad**

| Operación | Tiempo | Notas |
|---|---|---|
| `Transaccion.get` | O(log v) | v = versiones de la clave |
| `Transaccion.commit` | O(k) | k = claves escritas |
| `MVCCStore.limpiar` | O(total de versiones) | |
| `transferir` | O(1) con PK | serializada por el lock de escritura |
| `ArbolB.buscar` | O(log_t n) nodos, O(log t) por nodo (bisect) | |
| `ArbolB.insertar` | O(t · log_t n) | cada división copia O(t) |
| `ArbolB.rango` | O(log_t n + m) | m = resultados |


---

## Lab 4 — Un framework REST desde cero

**Ideas clave**
- **Enrutamiento:** cada patrón (`/u/{id:int}`) se compila a una expresión regular con **grupos con nombre**; las partes literales pasan por `re.escape` (un `.` en la ruta no debe significar "cualquier carácter"). Con varias coincidencias gana la ruta con **menos parámetros** (`/usuarios/me` antes que `/usuarios/{id}`).
- **404 vs 405:** si la ruta existe con otro método es `405` con la cabecera `Allow` (obligatoria por la RFC); si no existe ninguna, `404`.
- **Errores uniformes:** `{"error": {"codigo", "mensaje", "detalles"}}` siempre. Una excepción inesperada devuelve `500` **sin** filtrar el mensaje interno (los detalles son una fuga de información); aquí solo se oculta, en producción además se registra con un id de petición.
- **Validación:** se reportan **todos** los errores a la vez (`422` con `detalles`), no solo el primero. `True` NO es un entero válido aunque `isinstance(True, int)` sea cierto en Python; `int` sí es un `float` válido.
- **Middleware:** una cadena de funciones `mw(peticion, siguiente)`; el primero registrado es el más externo (envuelve al resto). Como el despacho interno ya convierte las excepciones en respuestas, los middleware **siempre ven una `Respuesta`**, incluidos los errores.
- **Paginación por cursor:** el cursor es opaco (base64 de `{"id": último}`) y la página siguiente se calcula con `bisect_right` sobre el id: O(log n) por página, y es **estable** si se insertan datos nuevos (un `OFFSET` repetiría o saltaría filas). `siguiente = None` en la última página evita pedir una página vacía.
- **Idempotencia:** `Idempotency-Key` + huella de la petición. Misma clave y misma petición → se devuelve la respuesta guardada **sin ejecutar**; misma clave con otro cuerpo → `422`. Las `5xx` no se guardan (el cliente debe poder reintentar); las `4xx` sí. Un *lock por clave* evita que dos clics simultáneos ejecuten el cobro dos veces. Se guarda una **copia profunda** para que mutar la respuesta devuelta no corrompa el almacén.
- **ETag:** hash del cuerpo serializado; si `If-None-Match` coincide → `304` sin cuerpo. Ahorra ancho de banda sin perder frescura.
- **Token bucket:** las fichas se recargan *perezosamente* al consultar (`min(capacidad, fichas + Δt·tasa)`), sin hilos ni temporizadores. Un rechazo no consume fichas y devuelve cuánto esperar → `Retry-After` redondeado hacia arriba, mínimo 1.
- **WSGI:** `PATH_INFO` llega como latin-1; las cabeceras llegan como `HTTP_X_NOMBRE`; el cuerpo se lee con `CONTENT_LENGTH` **después** de comprobar el límite (no leas un cuerpo de 2 GB para decir "demasiado grande"). El test usa `wsgiref.validate` para verificar que cumples PEP 3333 y un servidor real en un hilo.

### Archivo: `lab04_api_rest.py`
```python
"""Lab 4 - Un micro-framework de API REST (sin dependencias) + adaptador WSGI.

Cubre lo que todo backend serio necesita y que un framework suele esconder:
enrutamiento con parámetros tipados, errores uniformes, validación de entrada,
middleware, paginación por cursor, idempotencia, ETag, límite de tasa y WSGI.

Convenciones
------------
* Los nombres de cabecera de ``Peticion.cabeceras`` van SIEMPRE en minúsculas.
* Los errores se responden como ``{"error": {"codigo", "mensaje"[, "detalles"]}}``.
* Un manejador devuelve ``Respuesta``, ``(estado, cuerpo)``, ``None`` (-> 204) o cualquier
  objeto serializable a JSON (-> 200).
"""
import base64
import copy
import hashlib
import json
import math
import re
import threading
import time
import uuid
from bisect import bisect_right
from dataclasses import dataclass, field
from http import HTTPStatus
from urllib.parse import parse_qs

_CODIGOS = {
    400: "solicitud_invalida", 401: "no_autenticado", 403: "prohibido", 404: "no_encontrado",
    405: "metodo_no_permitido", 409: "conflicto", 413: "cuerpo_demasiado_grande",
    415: "tipo_no_soportado", 422: "entidad_no_procesable", 429: "demasiadas_solicitudes",
    500: "error_interno",
}


class ErrorHTTP(Exception):
    """Error controlado que se convierte en una respuesta JSON con el estado dado."""

    def __init__(self, estado, mensaje, codigo=None, cabeceras=None, detalles=None):
        super().__init__(mensaje)
        self.estado = estado
        self.mensaje = mensaje
        self.codigo = codigo or _CODIGOS.get(estado, "error")
        self.cabeceras = dict(cabeceras or {})
        self.detalles = detalles


@dataclass
class Peticion:
    metodo: str
    ruta: str
    consulta: dict = field(default_factory=dict)      # str -> str (primer valor)
    cabeceras: dict = field(default_factory=dict)     # claves en minúsculas
    cuerpo: bytes = b""
    params: dict = field(default_factory=dict)        # parámetros de ruta ya convertidos
    id: str = None

    def __post_init__(self):
        self.metodo = self.metodo.upper()
        self.cabeceras = {k.lower(): v for k, v in self.cabeceras.items()}

    def json(self):
        """Cuerpo como JSON. 400 si está vacío o es inválido, 415 si no es application/json."""
        if not self.cuerpo:
            raise ErrorHTTP(400, "se esperaba un cuerpo JSON")
        tipo = self.cabeceras.get("content-type", "").split(";")[0].strip().lower()
        if tipo != "application/json":
            raise ErrorHTTP(415, "Content-Type debe ser application/json")
        try:
            return json.loads(self.cuerpo.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise ErrorHTTP(400, "JSON inválido") from None


@dataclass
class Respuesta:
    estado: int = 200
    cuerpo: object = None
    cabeceras: dict = field(default_factory=dict)

    def bytes(self):
        if self.cuerpo is None:
            return b""
        return json.dumps(self.cuerpo, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def respuesta_error(estado, mensaje, codigo=None, cabeceras=None, detalles=None):
    err = {"codigo": codigo or _CODIGOS.get(estado, "error"), "mensaje": mensaje}
    if detalles:
        err["detalles"] = detalles
    return Respuesta(estado, {"error": err}, dict(cabeceras or {}))


def a_respuesta(valor):
    """Normaliza lo que devuelve un manejador a ``Respuesta``."""
    if isinstance(valor, Respuesta):
        return valor
    if valor is None:
        return Respuesta(204)
    if isinstance(valor, tuple) and len(valor) == 2 and isinstance(valor[0], int):
        return Respuesta(valor[0], valor[1])
    return Respuesta(200, valor)


# ---------------------------------------------------------------------------
# Enrutamiento
# ---------------------------------------------------------------------------

_PARAM = re.compile(r"\{(\w+)(?::(int|str))?\}")


def compilar_patron(patron):
    """Convierte ``/u/{id:int}/p/{slug}`` en (regex, {nombre: conversor}).

    ``{x:int}`` solo acepta dígitos y entrega ``int``; ``{x}``/``{x:str}`` acepta cualquier
    segmento no vacío sin "/". ValueError si el patrón no empieza por "/" o repite un nombre.
    """
    if not patron.startswith("/"):
        raise ValueError("el patrón debe empezar por '/'")
    partes, conv, pos = [], {}, 0
    for m in _PARAM.finditer(patron):
        nombre, tipo = m.group(1), m.group(2) or "str"
        if nombre in conv:
            raise ValueError(f"parámetro repetido: {nombre}")
        partes.append(re.escape(patron[pos:m.start()]))
        partes.append(f"(?P<{nombre}>{'[0-9]+' if tipo == 'int' else '[^/]+'})")
        conv[nombre] = int if tipo == "int" else str
        pos = m.end()
    partes.append(re.escape(patron[pos:]))
    return re.compile("^" + "".join(partes) + "$"), conv


@dataclass
class _Ruta:
    metodo: str
    patron: str
    regex: re.Pattern
    conv: dict
    manejador: object


def _normalizar_ruta(ruta):
    return ruta.rstrip("/") or "/" if len(ruta) > 1 else ruta


class App:
    def __init__(self, max_cuerpo=1_000_000):
        self._rutas = []
        self._middleware = []
        self.max_cuerpo = max_cuerpo

    # -- registro ------------------------------------------------------------
    def ruta(self, metodo, patron):
        metodo = metodo.upper()
        regex, conv = compilar_patron(patron)

        def registrar(fn):
            if any(r.metodo == metodo and r.patron == patron for r in self._rutas):
                raise ValueError(f"ruta duplicada: {metodo} {patron}")
            self._rutas.append(_Ruta(metodo, patron, regex, conv, fn))
            return fn
        return registrar

    def get(self, patron):
        return self.ruta("GET", patron)

    def post(self, patron):
        return self.ruta("POST", patron)

    def put(self, patron):
        return self.ruta("PUT", patron)

    def patch(self, patron):
        return self.ruta("PATCH", patron)

    def delete(self, patron):
        return self.ruta("DELETE", patron)

    def usar(self, middleware):
        """Añade un middleware ``mw(peticion, siguiente) -> Respuesta``. El primero añadido es el más externo."""
        self._middleware.append(middleware)

    # -- despacho -------------------------------------------------------------
    def _buscar(self, metodo, ruta):
        """Devuelve (ruta_encontrada, params) o lanza ErrorHTTP 404/405.

        Entre varias rutas que casan gana la de MENOS parámetros (``/u/me`` antes que
        ``/u/{id}``); a igualdad, la registrada primero.
        """
        candidatas, metodos = [], set()
        for r in self._rutas:
            m = r.regex.match(ruta)
            if not m:
                continue
            metodos.add(r.metodo)
            if r.metodo == metodo:
                candidatas.append((len(r.conv), r, m))
        if candidatas:
            _, r, m = min(candidatas, key=lambda c: c[0])      # min es estable: gana la primera
            return r, {k: r.conv[k](v) for k, v in m.groupdict().items()}
        if metodos:
            raise ErrorHTTP(405, f"método {metodo} no permitido", cabeceras={"Allow": ", ".join(sorted(metodos))})
        raise ErrorHTTP(404, f"no existe {ruta}")

    def _despachar(self, peticion):
        try:
            ruta, params = self._buscar(peticion.metodo, _normalizar_ruta(peticion.ruta))
            peticion.params = params
            return a_respuesta(ruta.manejador(peticion))
        except ErrorHTTP as e:
            return respuesta_error(e.estado, e.mensaje, e.codigo, e.cabeceras, e.detalles)

    def manejar(self, peticion):
        """Procesa una Peticion y SIEMPRE devuelve una Respuesta (nunca lanza)."""
        try:
            if len(peticion.cuerpo) > self.max_cuerpo:
                raise ErrorHTTP(413, "cuerpo demasiado grande")
            cadena = self._despachar
            for mw in reversed(self._middleware):
                cadena = (lambda mw, sig: lambda p: mw(p, sig))(mw, cadena)
            resp = cadena(peticion)
            resp.bytes()                                    # detecta cuerpos no serializables
            return resp
        except ErrorHTTP as e:
            return respuesta_error(e.estado, e.mensaje, e.codigo, e.cabeceras, e.detalles)
        except Exception:                                   # noqa: BLE001 - no filtrar detalles al cliente
            return respuesta_error(500, "error interno del servidor")

    # -- WSGI ----------------------------------------------------------------
    def wsgi(self, environ, start_response):
        """Aplicación WSGI (PEP 3333)."""
        largo = environ.get("CONTENT_LENGTH") or "0"
        try:
            largo = int(largo)
        except ValueError:
            largo = -1
        if largo < 0:
            resp = respuesta_error(400, "Content-Length inválido")
        elif largo > self.max_cuerpo:
            resp = respuesta_error(413, "cuerpo demasiado grande")
        else:
            cuerpo = environ["wsgi.input"].read(largo) if largo else b""
            cab = {}
            for k, v in environ.items():
                if k.startswith("HTTP_"):
                    cab[k[5:].replace("_", "-").lower()] = v
            if environ.get("CONTENT_TYPE"):
                cab["content-type"] = environ["CONTENT_TYPE"]
            ruta = environ.get("PATH_INFO", "/") or "/"
            try:                                            # PEP 3333: PATH_INFO llega como latin-1
                ruta = ruta.encode("latin-1").decode("utf-8")
            except (UnicodeEncodeError, UnicodeDecodeError):
                pass
            consulta = {k: v[0] for k, v in parse_qs(environ.get("QUERY_STRING", ""), keep_blank_values=True).items()}
            resp = self.manejar(Peticion(environ["REQUEST_METHOD"], ruta, consulta, cab, cuerpo))
        datos = resp.bytes()
        cabeceras = dict(resp.cabeceras)
        if datos:
            cabeceras.setdefault("Content-Type", "application/json; charset=utf-8")
        cabeceras["Content-Length"] = str(len(datos))
        start_response(f"{resp.estado} {HTTPStatus(resp.estado).phrase}", list(cabeceras.items()))
        return [datos]


class ClientePrueba:
    """Cliente en memoria para probar una App sin red."""

    def __init__(self, app):
        self.app = app

    def solicitar(self, metodo, ruta, json_=None, cabeceras=None, consulta=None, cuerpo=None):
        cab = dict(cabeceras or {})
        if "?" in ruta:
            ruta, _, qs = ruta.partition("?")
            consulta = {**{k: v[0] for k, v in parse_qs(qs, keep_blank_values=True).items()}, **(consulta or {})}
        if json_ is not None:
            cuerpo = json.dumps(json_).encode("utf-8")
            cab.setdefault("Content-Type", "application/json")
        return self.app.manejar(Peticion(metodo, ruta, dict(consulta or {}), cab, cuerpo or b""))

    def get(self, ruta, **kw):
        return self.solicitar("GET", ruta, **kw)

    def post(self, ruta, **kw):
        return self.solicitar("POST", ruta, **kw)

    def put(self, ruta, **kw):
        return self.solicitar("PUT", ruta, **kw)

    def delete(self, ruta, **kw):
        return self.solicitar("DELETE", ruta, **kw)


# ---------------------------------------------------------------------------
# Validación de entrada
# ---------------------------------------------------------------------------

def validar_esquema(datos, esquema):
    """Valida y limpia un objeto JSON.

    ``esquema``: ``{campo: {"tipo": str|int|float|bool, "requerido": bool=True,
    "min": n, "max": n, "largo_max": n, "largo_min": n, "opciones": [...]}}``.
    * ``datos`` no-dict -> ErrorHTTP 422.
    * Solo se devuelven los campos del esquema (los demás se ignoran).
    * ``bool`` NO es un ``int`` válido; ``int`` sí es un ``float`` válido (se devuelve float).
    * Se reportan TODOS los errores a la vez en ``detalles`` como ``[{"campo", "error"}]``
      (orden del esquema), con estado 422.
    """
    if not isinstance(datos, dict):
        raise ErrorHTTP(422, "se esperaba un objeto JSON")
    limpio, errores = {}, []
    for campo, regla in esquema.items():
        if campo not in datos or datos[campo] is None:
            if regla.get("requerido", True):
                errores.append({"campo": campo, "error": "es obligatorio"})
            continue
        v, tipo = datos[campo], regla["tipo"]
        if tipo is bool:
            ok = isinstance(v, bool)
        elif tipo is int:
            ok = isinstance(v, int) and not isinstance(v, bool)
        elif tipo is float:
            ok = isinstance(v, (int, float)) and not isinstance(v, bool)
            if ok:
                v = float(v)
        else:
            ok = isinstance(v, tipo)
        if not ok:
            errores.append({"campo": campo, "error": f"debe ser {tipo.__name__}"})
            continue
        if tipo in (int, float):
            if "min" in regla and v < regla["min"]:
                errores.append({"campo": campo, "error": f"debe ser >= {regla['min']}"})
                continue
            if "max" in regla and v > regla["max"]:
                errores.append({"campo": campo, "error": f"debe ser <= {regla['max']}"})
                continue
        if tipo is str:
            if "largo_min" in regla and len(v) < regla["largo_min"]:
                errores.append({"campo": campo, "error": f"mínimo {regla['largo_min']} caracteres"})
                continue
            if "largo_max" in regla and len(v) > regla["largo_max"]:
                errores.append({"campo": campo, "error": f"máximo {regla['largo_max']} caracteres"})
                continue
        if "opciones" in regla and v not in regla["opciones"]:
            errores.append({"campo": campo, "error": "valor no permitido"})
            continue
        limpio[campo] = v
    if errores:
        raise ErrorHTTP(422, "datos inválidos", detalles=errores)
    return limpio


# ---------------------------------------------------------------------------
# Paginación por cursor
# ---------------------------------------------------------------------------

def codificar_cursor(ultimo_id):
    """Cursor opaco: base64url (sin relleno) de ``{"id": ultimo_id}``."""
    crudo = json.dumps({"id": ultimo_id}, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(crudo).decode().rstrip("=")


def decodificar_cursor(texto):
    """Inverso de codificar_cursor. Cursor corrupto -> ErrorHTTP 400."""
    try:
        crudo = base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))
        valor = json.loads(crudo)["id"]
        if isinstance(valor, bool) or not isinstance(valor, int):
            raise ValueError
        return valor
    except (ValueError, KeyError, TypeError, UnicodeDecodeError):
        raise ErrorHTTP(400, "cursor inválido") from None


def paginar(items, cursor=None, limite=20, max_limite=100):
    """Página de ``items`` (lista de dicts con "id" entero, ordenada ascendente por id).

    Devuelve ``{"datos": [...], "siguiente": cursor | None}``. ``siguiente`` es None cuando
    ya no quedan más elementos (no devuelve un cursor que lleve a una página vacía).
    ``limite`` puede llegar como str; debe ser 1..max_limite (si no, ErrorHTTP 400).
    Debe costar O(log n + limite) por página, no O(n): usa bisect.
    """
    try:
        limite = int(limite)
    except (TypeError, ValueError):
        raise ErrorHTTP(400, "limite inválido") from None
    if not 1 <= limite <= max_limite:
        raise ErrorHTTP(400, f"limite debe estar entre 1 y {max_limite}")
    inicio = 0 if cursor is None else bisect_right(items, decodificar_cursor(cursor), key=lambda x: x["id"])
    pagina = items[inicio:inicio + limite]
    hay_mas = inicio + limite < len(items)
    return {"datos": pagina, "siguiente": codificar_cursor(pagina[-1]["id"]) if hay_mas else None}


# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------

def middleware_id_peticion(generador=lambda: uuid.uuid4().hex):
    """Asigna ``peticion.id`` (reusa la cabecera X-Request-ID si viene) y la devuelve en la respuesta."""
    def mw(peticion, siguiente):
        peticion.id = peticion.cabeceras.get("x-request-id") or generador()
        resp = siguiente(peticion)
        resp.cabeceras["X-Request-ID"] = peticion.id
        return resp
    return mw


def middleware_etag():
    """ETag débil-simple para GET 200: ``"<16 hex de sha256 del cuerpo>"``.

    Si ``If-None-Match`` coincide (o es ``*``) responde 304 sin cuerpo (conservando ETag).
    """
    def mw(peticion, siguiente):
        resp = siguiente(peticion)
        if peticion.metodo != "GET" or resp.estado != 200 or resp.cuerpo is None:
            return resp
        etag = '"' + hashlib.sha256(resp.bytes()).hexdigest()[:16] + '"'
        resp.cabeceras["ETag"] = etag
        candidatos = [c.strip() for c in peticion.cabeceras.get("if-none-match", "").split(",")]
        if etag in candidatos or "*" in candidatos:
            return Respuesta(304, None, {"ETag": etag})
        return resp
    return mw


def middleware_idempotencia(almacen, metodos=("POST",)):
    """Idempotency-Key para POST.

    * Sin cabecera ``Idempotency-Key`` (o método no listado): pasa sin más.
    * Primera vez: ejecuta, guarda la respuesta si el estado < 500 y la devuelve.
    * Repetición con la MISMA petición (método+ruta+cuerpo): devuelve la respuesta guardada
      (copia) con la cabecera ``Idempotent-Replay: true`` y SIN ejecutar el manejador.
    * Misma clave con petición distinta: 422 con codigo ``clave_reutilizada``.
    * Dos peticiones concurrentes con la misma clave se serializan: el manejador corre una vez.
    ``almacen`` es un dict clave -> (huella, Respuesta).
    """
    meta, locks = threading.Lock(), {}

    def mw(peticion, siguiente):
        clave = peticion.cabeceras.get("idempotency-key")
        if peticion.metodo not in metodos or not clave:
            return siguiente(peticion)
        huella = hashlib.sha256(b"\0".join([peticion.metodo.encode(), peticion.ruta.encode(), peticion.cuerpo])).hexdigest()
        with meta:
            lock = locks.setdefault(clave, threading.Lock())
        with lock:
            if clave in almacen:
                huella_previa, previa = almacen[clave]
                if huella_previa != huella:
                    return respuesta_error(422, "la clave de idempotencia ya se usó con otra petición", "clave_reutilizada")
                copia = copy.deepcopy(previa)
                copia.cabeceras["Idempotent-Replay"] = "true"
                return copia
            resp = siguiente(peticion)
            if resp.estado < 500:
                almacen[clave] = (huella, copy.deepcopy(resp))
            return resp
    return mw


class LimitadorTasa:
    """Cubo de fichas (token bucket) por clave, con reloj inyectable.

    Cada clave arranca con ``capacidad`` fichas y recupera ``recarga_por_seg`` fichas por segundo
    (sin pasar de la capacidad). ``permitir`` devuelve ``(ok, espera)`` donde ``espera`` son
    los segundos (float) hasta poder pagar ``costo`` si fue rechazado, o 0.0 si ok.
    Un rechazo NO consume fichas. ``costo`` > capacidad -> ValueError. Seguro entre hilos.
    """

    def __init__(self, capacidad, recarga_por_seg, reloj=time.monotonic):
        if capacidad <= 0 or recarga_por_seg <= 0:
            raise ValueError("capacidad y recarga deben ser > 0")
        self.capacidad, self.recarga, self.reloj = capacidad, recarga_por_seg, reloj
        self._cubos = {}
        self._lock = threading.Lock()

    def permitir(self, clave, costo=1):
        if costo > self.capacidad or costo <= 0:
            raise ValueError("costo fuera de rango")
        with self._lock:
            ahora = self.reloj()
            fichas, ultimo = self._cubos.get(clave, (float(self.capacidad), ahora))
            fichas = min(self.capacidad, fichas + (ahora - ultimo) * self.recarga)
            if fichas >= costo:
                self._cubos[clave] = (fichas - costo, ahora)
                return True, 0.0
            self._cubos[clave] = (fichas, ahora)
            return False, (costo - fichas) / self.recarga


def middleware_limite_tasa(limitador, clave_fn=lambda p: p.cabeceras.get("x-api-key", "anonimo")):
    """429 con ``Retry-After`` (segundos enteros, redondeo hacia arriba, mínimo 1) si se excede."""
    def mw(peticion, siguiente):
        ok, espera = limitador.permitir(clave_fn(peticion))
        if not ok:
            return respuesta_error(429, "demasiadas solicitudes", cabeceras={"Retry-After": str(max(1, math.ceil(espera)))})
        return siguiente(peticion)
    return mw
```

**Complejidad**

| Elemento | Tiempo | Notas |
|---|---|---|
| `App._buscar` | O(rutas · largo) | un router real usa un árbol de prefijos (trie) → O(segmentos) |
| `paginar` | O(log n + límite) | `OFFSET` en SQL sería O(offset) |
| `LimitadorTasa.permitir` | O(1) | memoria O(claves activas): purgar cubos inactivos en producción |
| `middleware_idempotencia` | O(tamaño del cuerpo) por el hash | el almacén crece: TTL de 24 h en la práctica |
| `validar_esquema` | O(campos) | |


---

## Lab 5 — Seguridad de aplicaciones

**Ideas clave**
- **Contraseñas:** nunca hashes rápidos (SHA-256 simple se prueba a miles de millones por segundo en una GPU). PBKDF2 con una **sal única por usuario** y cientos de miles de iteraciones encarece cada intento. El formato `alg$iter$sal$hash` guarda los parámetros **dentro** del hash, lo que permite subir las iteraciones en el futuro y detectar quién necesita *rehash* tras iniciar sesión. Se normaliza con NFKC para que `é` compuesta y descompuesta sean la misma contraseña.
- **Tiempo constante:** `hmac.compare_digest` en vez de `==`; una comparación que se detiene en el primer byte distinto filtra, por temporización, cuántos bytes acertaste. Al verificar, topa las iteraciones (un hash manipulado con 10¹² iteraciones sería un DoS) y **nunca lances**: un hash ilegible simplemente no verifica.
- **JWT estricto:** (1) rechaza `alg: none` y cualquier algoritmo que no sea el esperado: **nunca confíes en lo que el token dice de sí mismo**; (2) verifica la firma **antes** de interpretar el payload; (3) `exp` es obligatorio, numérico y exclusivo (`ahora >= exp` ya expiró); (4) valida `aud` e `iss` si los exiges; (5) `base64url` con regex estricta (sin `=`, `+`, `/`) para evitar tokens maleables. Un secreto de menos de 16 bytes es un error de programación (`ValueError`), no un token inválido.
- **RBAC:** los permisos efectivos de un rol = los suyos ∪ los heredados (cierre transitivo). Se detectan ciclos (`A→B→A`) y padres inexistentes **al construir**, no en producción. Los roles desconocidos **deniegan** (fail closed). El comodín `recurso:*` no cruza recursos (`usuariosx:leer` no coincide).
- **XSS:** se escapa **al emitir**, según el contexto (HTML, atributo, URL, JS). `html.escape(quote=True)` cubre nodo de texto y atributo entre comillas; escapar dos veces (`&amp;amp;`) es un error de presentación, no de seguridad.
- **Open redirect:** lista blanca, no lista negra. Seguro = ruta local con UNA sola `/` o `https` a un host **exacto** permitido. Los trucos clásicos: `//evil.com`, `/\evil.com`, `https://bueno.com@evil.com`, `bueno.com.evil.com`, saltos de línea/tabuladores que el navegador ignora.
- **Path traversal:** resuelve la ruta (`..`, enlaces simbólicos) y comprueba que el resultado esté **dentro** de la raíz comparando padres (`raiz in candidato.parents`), no con `startswith` (que acepta `/datos-secreto` cuando la raíz es `/datos`).
- **SQL injection:** los **valores** se parametrizan (`?`); los **identificadores** (columna de `ORDER BY`) no se pueden parametrizar, así que se validan contra una lista blanca. Los comodines de `LIKE` que el usuario escribe (`%`, `_`) se escapan para que sean literales.
- **CSRF:** token = HMAC(secreto, id de sesión): el atacante no puede forjarlo sin el secreto y no sirve para otra sesión. Complemento: cookies `SameSite`.
- **Fuerza bruta:** ventana deslizante + bloqueo temporal; los fallos durante el bloqueo **no lo extienden** (si no, un atacante podría bloquear a la víctima para siempre). Cuidado: bloquear por usuario permite *denegación de servicio dirigida*; combínalo con límites por IP y CAPTCHA.
- **Secretos en el código:** los patrones (`AKIA...`, `ghp_...`, claves privadas, JWT, `password = "..."`) detectan lo evidente; se ignoran las plantillas (`changeme`, `${VAR}`) y el informe **enmascara** el valor, porque un reporte con el secreto completo es otra fuga.
- **TOTP:** `HOTP(K, C)` = truncamiento dinámico de `HMAC-SHA1(K, C)`; `TOTP = HOTP(K, ⌊t/30⌋)`. Los tests usan los vectores oficiales de los RFC 4226 y 6238. Se acepta ±1 paso por desfase de relojes y se guarda el último contador aceptado para impedir la **reutilización** del código (anti-replay).

### Archivo: `lab05_seguridad.py`
```python
"""Lab 5 - Seguridad de aplicaciones (OWASP) con solo biblioteca estándar.

Cada función corresponde a una defensa concreta:
contraseñas (PBKDF2), JWT HS256 estricto, RBAC, anti-XSS, anti open-redirect, anti
path traversal, anti SQL injection, CSRF, bloqueo de fuerza bruta, detección de secretos
y TOTP (RFC 6238).

Ninguna de estas funciones sustituye una biblioteca auditada en producción; el objetivo es
entender el mecanismo y sus modos de fallo.
"""
import base64
import binascii
import hashlib
import hmac
import html
import json
import math
import os
import re
import secrets
import unicodedata
from pathlib import Path
from urllib.parse import quote, urlparse

# ---------------------------------------------------------------------------
# 1. Contraseñas
# ---------------------------------------------------------------------------

ITERACIONES_POR_DEFECTO = 600_000
_MAX_ITERACIONES = 10_000_000          # tope al verificar: evita DoS con hashes manipulados


def _norm(password):
    return unicodedata.normalize("NFKC", password).encode("utf-8")


def hash_password(password, iteraciones=ITERACIONES_POR_DEFECTO, sal=None):
    """Hash PBKDF2-HMAC-SHA256 con formato ``pbkdf2_sha256$<iter>$<sal_b64>$<hash_b64>``.

    * La contraseña se normaliza con NFKC (así "é" compuesta y descompuesta coinciden).
    * Sal aleatoria de 16 bytes salvo que se pase ``sal`` (bytes) para pruebas.
    * ValueError si la contraseña no es str o está vacía, o si iteraciones < 1.
    """
    if not isinstance(password, str) or not password:
        raise ValueError("la contraseña debe ser un str no vacío")
    if iteraciones < 1:
        raise ValueError("iteraciones debe ser >= 1")
    sal = os.urandom(16) if sal is None else sal
    dk = hashlib.pbkdf2_hmac("sha256", _norm(password), sal, iteraciones)
    return "pbkdf2_sha256${}${}${}".format(
        iteraciones, base64.b64encode(sal).decode(), base64.b64encode(dk).decode())


def _partes_hash(almacenado):
    try:
        alg, it, sal, dk = almacenado.split("$")
        if alg != "pbkdf2_sha256":
            return None
        it = int(it)
        if not 1 <= it <= _MAX_ITERACIONES:
            return None
        return it, base64.b64decode(sal, validate=True), base64.b64decode(dk, validate=True)
    except (ValueError, AttributeError, binascii.Error):
        return None


def verificar_password(password, almacenado):
    """True si ``password`` corresponde a ``almacenado``. Comparación en tiempo constante.

    Nunca lanza: un hash mal formado, de otro algoritmo o con demasiadas iteraciones -> False.
    """
    partes = _partes_hash(almacenado)
    if partes is None or not isinstance(password, str) or not password:
        return False
    it, sal, esperado = partes
    dk = hashlib.pbkdf2_hmac("sha256", _norm(password), sal, it, dklen=len(esperado))
    return hmac.compare_digest(dk, esperado)


def necesita_rehash(almacenado, iteraciones_minimas=ITERACIONES_POR_DEFECTO):
    """True si el hash usa menos iteraciones que las exigidas hoy (o es ilegible)."""
    partes = _partes_hash(almacenado)
    return partes is None or partes[0] < iteraciones_minimas


# ---------------------------------------------------------------------------
# 2. JWT HS256 estricto
# ---------------------------------------------------------------------------


class TokenInvalido(Exception):
    pass


class TokenExpirado(TokenInvalido):
    pass


_B64URL = re.compile(r"^[A-Za-z0-9_-]*$")


def _b64u(datos):
    return base64.urlsafe_b64encode(datos).decode().rstrip("=")


def _b64u_decode(texto):
    if not _B64URL.match(texto):
        raise TokenInvalido("base64url inválido")
    try:
        return base64.b64decode(texto.replace("-", "+").replace("_", "/") + "=" * (-len(texto) % 4), validate=True)
    except (ValueError, binascii.Error):
        raise TokenInvalido("base64url inválido") from None


def _clave(secreto):
    clave = secreto.encode() if isinstance(secreto, str) else secreto
    if len(clave) < 16:
        raise ValueError("el secreto debe tener al menos 16 bytes")
    return clave


def jwt_firmar(payload, secreto):
    """Token ``cabecera.payload.firma`` con alg HS256. JSON compacto y con claves ordenadas."""
    cab = _b64u(json.dumps({"alg": "HS256", "typ": "JWT"}, sort_keys=True, separators=(",", ":")).encode())
    cuerpo = _b64u(json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode())
    firma = hmac.new(_clave(secreto), f"{cab}.{cuerpo}".encode(), hashlib.sha256).digest()
    return f"{cab}.{cuerpo}.{_b64u(firma)}"


def jwt_verificar(token, secreto, ahora, audiencia=None, emisor=None, tolerancia=0):
    """Devuelve el payload (dict) o lanza TokenInvalido / TokenExpirado.

    Reglas (todas obligatorias):
    * Exactamente 3 segmentos base64url sin relleno.
    * La cabecera debe ser JSON con ``alg == "HS256"``: se rechaza "none", HS512, RS256...
      (nunca confiar en el algoritmo que declara el token).
    * Firma válida (comparación en tiempo constante) ANTES de interpretar el payload.
    * ``exp`` obligatorio y numérico: ``ahora - tolerancia >= exp`` -> TokenExpirado.
    * ``nbf`` opcional: ``ahora + tolerancia < nbf`` -> TokenInvalido.
    * ``audiencia``: si se exige, ``aud`` (str o lista) debe contenerla.
    * ``emisor``: si se exige, ``iss`` debe coincidir.
    """
    clave = _clave(secreto)
    if not isinstance(token, str):
        raise TokenInvalido("token no es str")
    partes = token.split(".")
    if len(partes) != 3:
        raise TokenInvalido("estructura inválida")
    cab_b, cuerpo_b, firma_b = partes
    try:
        cab = json.loads(_b64u_decode(cab_b))
    except (ValueError, UnicodeDecodeError):
        raise TokenInvalido("cabecera ilegible") from None
    if not isinstance(cab, dict) or cab.get("alg") != "HS256":
        raise TokenInvalido("algoritmo no permitido")
    esperada = hmac.new(clave, f"{cab_b}.{cuerpo_b}".encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(esperada, _b64u_decode(firma_b)):
        raise TokenInvalido("firma inválida")
    try:
        payload = json.loads(_b64u_decode(cuerpo_b))
    except (ValueError, UnicodeDecodeError):
        raise TokenInvalido("payload ilegible") from None
    if not isinstance(payload, dict):
        raise TokenInvalido("payload no es un objeto")
    exp = payload.get("exp")
    if isinstance(exp, bool) or not isinstance(exp, (int, float)):
        raise TokenInvalido("falta exp numérico")
    if ahora - tolerancia >= exp:
        raise TokenExpirado("token expirado")
    nbf = payload.get("nbf")
    if nbf is not None and (isinstance(nbf, bool) or not isinstance(nbf, (int, float)) or ahora + tolerancia < nbf):
        raise TokenInvalido("token aún no válido")
    if audiencia is not None:
        aud = payload.get("aud")
        if audiencia not in (aud if isinstance(aud, list) else [aud]):
            raise TokenInvalido("audiencia incorrecta")
    if emisor is not None and payload.get("iss") != emisor:
        raise TokenInvalido("emisor incorrecto")
    return payload


# ---------------------------------------------------------------------------
# 3. RBAC con herencia y comodines
# ---------------------------------------------------------------------------


class RBAC:
    """Control de acceso por roles.

    ``roles = {"editor": {"permisos": ["articulos:crear"], "hereda": ["lector"]}, ...}``
    Un permiso tiene la forma ``recurso:accion``. Comodines: ``recurso:*`` y ``*``.
    ValueError si un rol hereda de otro inexistente o hay ciclos de herencia.
    """

    def __init__(self, roles):
        self._roles = {r: {"permisos": list(d.get("permisos", [])), "hereda": list(d.get("hereda", []))}
                       for r, d in roles.items()}
        for r, d in self._roles.items():
            for padre in d["hereda"]:
                if padre not in self._roles:
                    raise ValueError(f"{r} hereda de un rol inexistente: {padre}")
        self._cache = {}
        for r in self._roles:
            self._resolver(r, [])

    def _resolver(self, rol, pila):
        if rol in pila:
            raise ValueError("ciclo de herencia: " + " -> ".join(pila + [rol]))
        if rol not in self._cache:
            efectivos = set(self._roles[rol]["permisos"])
            for padre in self._roles[rol]["hereda"]:
                efectivos |= self._resolver(padre, pila + [rol])
            self._cache[rol] = frozenset(efectivos)
        return self._cache[rol]

    def permisos(self, rol):
        """Permisos efectivos (propios + heredados). KeyError si el rol no existe."""
        return self._cache[rol]

    def permitido(self, roles, permiso):
        """True si algún rol concede ``permiso``. Roles desconocidos se ignoran (deniegan)."""
        if not re.fullmatch(r"[\w-]+:[\w-]+", permiso):
            raise ValueError(f"permiso mal formado: {permiso!r}")
        recurso = permiso.split(":")[0]
        for rol in roles:
            efectivos = self._cache.get(rol, frozenset())
            if permiso in efectivos or "*" in efectivos or f"{recurso}:*" in efectivos:
                return True
        return False


# ---------------------------------------------------------------------------
# 4. Entradas hostiles: XSS, open redirect, path traversal
# ---------------------------------------------------------------------------


def escapar_html(texto):
    """Escapa & < > " ' para insertar texto no confiable en HTML (nodo de texto o atributo entre comillas)."""
    return html.escape(str(texto), quote=True)


def url_redireccion_segura(destino, hosts_permitidos=()):
    """True si es seguro redirigir a ``destino`` (prevención de open redirect).

    Seguro: (a) ruta local que empieza por UNA sola "/" ("/panel?x=1"), o (b) URL ``https``
    cuyo host (minúsculas, sin usuario ni puerto) esté EXACTAMENTE en ``hosts_permitidos``.
    Inseguro: "//host", "/\\host", "javascript:", "http://", "https://bueno.com@malo.com",
    subdominios engañosos ("bueno.com.malo.com"), caracteres de control, espacios, "\\".
    """
    if not isinstance(destino, str) or not destino:
        return False
    if any(ord(c) < 33 or ord(c) == 127 for c in destino) or "\\" in destino:
        return False
    if destino.startswith("/"):
        return not destino.startswith("//")
    try:
        u = urlparse(destino)
        host = u.hostname
        if u.scheme != "https" or not host or u.username is not None or u.password is not None or u.port is not None:
            return False
    except ValueError:
        return False
    return host.lower() in {h.lower() for h in hosts_permitidos}


class PermisoDenegado(Exception):
    pass


def ruta_segura(base, relativa):
    """Resuelve ``relativa`` dentro de ``base`` o lanza PermisoDenegado (path traversal).

    Rechaza bytes NUL, rutas absolutas y cualquier resultado que, tras resolver ``..`` y enlaces
    simbólicos, quede fuera de ``base``. Devuelve la ruta resuelta como str.
    """
    if "\x00" in relativa:
        raise PermisoDenegado("byte nulo")
    raiz = Path(base).resolve()
    candidato = Path(os.path.join(str(raiz), relativa)).resolve()
    if candidato != raiz and raiz not in candidato.parents:
        raise PermisoDenegado(f"fuera de la raíz: {relativa!r}")
    return str(candidato)


# ---------------------------------------------------------------------------
# 5. SQL: consultas parametrizadas y listas blancas
# ---------------------------------------------------------------------------

_ORDENABLES = ("id", "nombre", "email")


def buscar_usuarios(conn, texto, orden="nombre", direccion="asc", limite=50):
    """Usuarios cuyo ``nombre`` CONTIENE ``texto`` (tabla ``usuarios(id, nombre, email, rol)``).

    * ``texto`` va como PARÁMETRO; los comodines de LIKE (% _ \\) se tratan como literales.
    * ``orden`` solo puede ser id|nombre|email y ``direccion`` asc|desc (cualquier otra cosa:
      ValueError), porque los identificadores no se pueden parametrizar.
    * ``limite`` entero entre 1 y 200 (ValueError si no).
    * Devuelve lista de tuplas ``(id, nombre, email)`` (nunca ``rol``).
    """
    if orden not in _ORDENABLES:
        raise ValueError("columna de orden no permitida")
    if str(direccion).lower() not in ("asc", "desc"):
        raise ValueError("dirección inválida")
    if isinstance(limite, bool) or not isinstance(limite, int) or not 1 <= limite <= 200:
        raise ValueError("limite fuera de rango")
    patron = "%" + texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    sql = ("SELECT id, nombre, email FROM usuarios WHERE nombre LIKE ? ESCAPE '\\' "
           f"ORDER BY {orden} {str(direccion).upper()}, id LIMIT ?")
    return conn.execute(sql, (patron, limite)).fetchall()


# ---------------------------------------------------------------------------
# 6. CSRF
# ---------------------------------------------------------------------------


def crear_token_csrf(secreto, sesion_id):
    """Token CSRF ligado a la sesión: HMAC-SHA256(secreto, sesion_id) en hexadecimal."""
    return hmac.new(_clave(secreto), sesion_id.encode(), hashlib.sha256).hexdigest()


def verificar_token_csrf(secreto, sesion_id, token):
    """True si el token corresponde a esa sesión (tiempo constante; tokens no-str -> False)."""
    if not isinstance(token, str):
        return False
    return hmac.compare_digest(crear_token_csrf(secreto, sesion_id), token)


# ---------------------------------------------------------------------------
# 7. Fuerza bruta: bloqueo temporal por usuario
# ---------------------------------------------------------------------------


class BloqueoIntentos:
    """Bloquea a un usuario tras ``max_intentos`` fallos dentro de ``ventana`` segundos.

    * El bloqueo dura ``bloqueo`` segundos desde el fallo que lo activó. Mientras dura,
      los nuevos fallos NO lo extienden. Al terminar, el contador vuelve a cero.
    * Los fallos más viejos que ``ventana`` dejan de contar.
    * ``registrar_exito`` borra los fallos acumulados (no levanta un bloqueo activo).
    * Los usuarios se normalizan con ``strip().casefold()``.
    """

    def __init__(self, max_intentos=5, ventana=300, bloqueo=900, reloj=None):
        import time
        self.max_intentos, self.ventana, self.bloqueo = max_intentos, ventana, bloqueo
        self.reloj = reloj or time.monotonic
        self._fallos = {}
        self._hasta = {}

    @staticmethod
    def _k(usuario):
        return usuario.strip().casefold()

    def bloqueado_por(self, usuario):
        """Segundos (entero, redondeado hacia arriba) que faltan de bloqueo; 0 si no está bloqueado."""
        k, ahora = self._k(usuario), self.reloj()
        hasta = self._hasta.get(k)
        if hasta is None:
            return 0
        if ahora >= hasta:
            del self._hasta[k]
            self._fallos.pop(k, None)
            return 0
        return math.ceil(hasta - ahora)

    def registrar_fallo(self, usuario):
        """Anota un fallo. Devuelve cuántos intentos le quedan antes de bloquearse (0 si ya está bloqueado)."""
        if self.bloqueado_por(usuario):
            return 0
        k, ahora = self._k(usuario), self.reloj()
        recientes = [t for t in self._fallos.get(k, []) if ahora - t < self.ventana]
        recientes.append(ahora)
        self._fallos[k] = recientes
        if len(recientes) >= self.max_intentos:
            self._hasta[k] = ahora + self.bloqueo
            return 0
        return self.max_intentos - len(recientes)

    def registrar_exito(self, usuario):
        self._fallos.pop(self._k(usuario), None)


# ---------------------------------------------------------------------------
# 8. Detección de secretos en texto/código
# ---------------------------------------------------------------------------

_PLACEHOLDER = re.compile(r"^(x+|\*+|changeme|change_me|example|<.*>|\$\{.*\}|\{\{.*\}\}|tu_.*|your_.*)$", re.I)
_REGLAS_SECRETO = [
    ("aws_access_key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("llave_privada", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
]
_ASIGNACION = re.compile(
    r"""(?ix)\b(?:password|passwd|secret|api[_-]?key|token)\b\s*[:=]\s*(?P<q>["'])(?P<valor>[^"'\s]{8,})(?P=q)""")


def _enmascarar(valor):
    return valor[:4] + "*" * min(len(valor) - 4, 12)


def detectar_secretos(texto):
    """Busca credenciales incrustadas. Devuelve ``[{"tipo", "linea", "fragmento"}]`` ordenado por línea.

    * Tipos: aws_access_key, github_token, llave_privada, jwt y asignacion_secreto
      (``password = "..."``, ``api_key: '...'``... con valor de 8+ caracteres sin espacios).
    * Se ignoran valores de plantilla (``changeme``, ``xxxxxxxx``, ``<token>``, ``${VAR}``, ``tu_...``).
    * ``fragmento`` va ENMASCARADO (4 primeros caracteres + asteriscos): el informe nunca debe
      contener el secreto completo. Una línea puede producir varios hallazgos de tipos distintos,
      pero un mismo tramo no se reporta dos veces.
    """
    hallazgos = []
    for n, linea in enumerate(texto.splitlines(), 1):
        ocupados = []
        for tipo, rx in _REGLAS_SECRETO:
            for m in rx.finditer(linea):
                hallazgos.append({"tipo": tipo, "linea": n, "fragmento": _enmascarar(m.group(0))})
                ocupados.append(m.span())
        for m in _ASIGNACION.finditer(linea):
            if _PLACEHOLDER.match(m.group("valor")):
                continue
            a, b = m.span("valor")
            if any(a < fin and b > ini for ini, fin in ocupados):
                continue
            hallazgos.append({"tipo": "asignacion_secreto", "linea": n, "fragmento": _enmascarar(m.group("valor"))})
    return hallazgos


# ---------------------------------------------------------------------------
# 9. TOTP / HOTP (RFC 4226 y RFC 6238, SHA-1)
# ---------------------------------------------------------------------------


def hotp(secreto, contador, digitos=6):
    """Código HOTP de ``digitos`` cifras (str con ceros a la izquierda). RFC 4226 §5.3."""
    mac = hmac.new(secreto, contador.to_bytes(8, "big"), hashlib.sha1).digest()
    desplazamiento = mac[-1] & 0x0F
    numero = int.from_bytes(mac[desplazamiento:desplazamiento + 4], "big") & 0x7FFFFFFF
    return str(numero % 10 ** digitos).zfill(digitos)


def totp(secreto, t, paso=30, digitos=6):
    """Código TOTP para el instante ``t`` (segundos Unix)."""
    return hotp(secreto, int(t) // paso, digitos)


def verificar_totp(secreto, codigo, t, ventana=1, paso=30, digitos=6, ultimo_contador=None):
    """Devuelve el contador que coincide o None.

    Acepta desfases de ±``ventana`` pasos (relojes desincronizados). Si se da
    ``ultimo_contador`` (el último aceptado para ese usuario) solo se aceptan contadores
    MAYORES: así un código no se puede reutilizar (anti-replay). El código debe ser un str de
    exactamente ``digitos`` dígitos ASCII.
    """
    if not isinstance(codigo, str) or len(codigo) != digitos or not (codigo.isascii() and codigo.isdigit()):
        return None
    actual = int(t) // paso
    coincidencia = None
    for c in range(max(0, actual - ventana), actual + ventana + 1):
        if ultimo_contador is not None and c <= ultimo_contador:
            continue
        if hmac.compare_digest(hotp(secreto, c, digitos), codigo) and coincidencia is None:
            coincidencia = c
    return coincidencia


def decodificar_secreto_base32(texto):
    """Base32 tolerante (mayúsculas/minúsculas, espacios, guiones, sin relleno). ValueError si es inválido."""
    limpio = re.sub(r"[\s-]", "", texto).upper()
    if not limpio:
        raise ValueError("secreto vacío")
    try:
        return base64.b32decode(limpio + "=" * (-len(limpio) % 8))
    except (binascii.Error, ValueError):
        raise ValueError("base32 inválido") from None


def uri_otpauth(secreto_b32, cuenta, emisor, digitos=6, paso=30):
    """URI para códigos QR de Google Authenticator & cía (parámetros en este orden)."""
    etiqueta = f"{quote(emisor, safe='')}:{quote(cuenta, safe='')}"
    return (f"otpauth://totp/{etiqueta}?secret={secreto_b32}&issuer={quote(emisor, safe='')}"
            f"&algorithm=SHA1&digits={digitos}&period={paso}")


def generar_secreto_base32(nbytes=20):
    """Secreto aleatorio criptográficamente seguro, codificado en base32 sin relleno."""
    return base64.b32encode(secrets.token_bytes(nbytes)).decode().rstrip("=")
```

**Complejidad**

| Función | Tiempo | Notas |
|---|---|---|
| `hash_password` / `verificar_password` | O(iteraciones) — **a propósito** | 600 000 iteraciones cuestan unas décimas de segundo según el equipo: ese coste es la defensa |
| `jwt_verificar` | O(tamaño) | un HMAC |
| `RBAC.permitido` | O(roles) | permisos efectivos precalculados al construir |
| `ruta_segura` | O(segmentos) + syscalls | |
| `detectar_secretos` | O(n · patrones) | las regex no deben tener retroceso catastrófico |
| `verificar_totp` | O(ventana) | 3 HMAC con la ventana por defecto |


---

## Lab 6 — Caché, pagos y multi-tenancy

**Ideas clave**
- **FakeRedis:** un `dict` + expiraciones **perezosas** (se comprueban al acceder) con reloj inyectable: puedes "avanzar 61 segundos" sin dormir. Reglas de Redis que se prueban: `SET` borra el TTL anterior, `INCR` lo conserva, una lista vacía deja de existir, usar el comando de otro tipo es `WRONGTYPE`. Un `RLock` hace atómicas las operaciones compuestas entre hilos.
- **Cache-aside:** leer caché → si falla, cargar de la fuente y guardar. Tres detalles que separan un caché de juguete de uno real: (1) **caché negativa** (guardar "no existe" con TTL corto) para no martillar la BD con ids inexistentes; (2) **single-flight**: con 16 hilos pidiendo la misma clave fría se carga UNA vez (doble comprobación dentro del lock por clave, y locks distintos por clave para no serializar todo); (3) un error al cargar **no se cachea**. Los valores falsos (`0`, `""`, `False`) son datos válidos: distingue "no hay" con `is None`.
- **Limitador de ventana fija:** `INCR` y, si es el primero, `EXPIRE`. Si el proceso muere entre ambos la clave queda eterna; la comprobación `ttl == -1` la repara. Su defecto conocido: una ráfaga en el borde de dos ventanas puede duplicar el límite (la ventana deslizante o el token bucket lo evitan).
- **Lock distribuido:** `SET NX EX` con un **token único**; al liberar solo se borra si el token es el tuyo. Si no, un dueño lento cuyo lock ya expiró borraría el lock de otro. En Redis real la comparación y el borrado deben ir en un script Lua para ser atómicos.
- **Máquina de estados del pago:** una tabla explícita de transiciones y **ninguna** operación puede dejar el objeto a medias (primero se valida el estado, luego el monto, y solo entonces se muta). Invariantes: `reembolsado ≤ capturado ≤ monto` y `neto = capturado − reembolsado`; el test los verifica con una prueba aleatoria de 300 pagos.
- **Reparto sin perder centavos:** `repartir(100, [1,1,1]) = [34, 33, 33]`, no `[33,33,33]` (se perdería un centavo). Método del resto mayor: base `monto*peso//total` y los centavos sobrantes se asignan a los mayores restos (empate → índice menor, para ser determinista). Propiedad: la suma es exacta y cada parte difiere menos de 1 centavo de su valor ideal.
- **Comisiones:** `(monto·bps + 5000) // 10000` es *half-up* en enteros, sin `float`.
- **Conciliación:** comparar el libro propio con el del proveedor por id: coinciden / faltan en uno / en otro / monto distinto. Es el control que detecta webhooks perdidos.
- **Webhooks seguros:** firma = HMAC-SHA256 de `"<timestamp>." + cuerpo`. El timestamp va **dentro** de lo firmado (si no, un atacante reenvía una firma vieja con fecha nueva) y se rechaza lo que esté fuera de ±5 min (anti-replay). Se verifica sobre los **bytes exactos** recibidos, no sobre el JSON re-serializado. Varias firmas `v1` permiten **rotar** el secreto sin perder eventos.
- **Procesador idempotente:** el proveedor reintenta, así que el mismo evento llegará dos veces. Se registra el `id` **después** de procesar con éxito: si el manejador falla, el reintento se procesa; si ya estaba, `"duplicado"`. Un tipo sin manejador responde `"ignorado"` (2xx) para que el proveedor no reintente eternamente. Entregas simultáneas del mismo evento se serializan.
- **Multi-tenancy:** el repositorio nace **acotado a un tenant** y *todas* las consultas filtran por `tenant_id`; el id de una tarea ajena produce el mismo error que uno inexistente (no revela qué existe). Un test "mutante" ejecuta cada operación contra ids del otro tenant. El tenant sale del subdominio con validación estricta (`acme.evil.com`, `a.b.app.com`, `www` → nada). En BD reales refuerza con *row-level security*.

### Archivo: `lab06_saas.py`
```python
"""Lab 6 - Piezas de un SaaS: caché tipo Redis, pagos/webhooks y multi-tenancy.

Todo con la biblioteca estándar. ``FakeRedis`` imita el subconjunto de Redis que se usa
en la práctica (cadenas con TTL, contadores, hashes, listas, SET NX) con reloj inyectable,
para poder probar expiraciones sin dormir.
El dinero es SIEMPRE un entero en centavos.
"""
import fnmatch
import functools
import hashlib
import hmac
import json
import math
import re
import secrets
import threading
import time

# ---------------------------------------------------------------------------
# A. FakeRedis
# ---------------------------------------------------------------------------


def _sync(fn):
    @functools.wraps(fn)
    def envoltura(self, *a, **k):
        with self._lock:
            return fn(self, *a, **k)
    return envoltura


class FakeRedis:
    """Subconjunto de Redis en memoria.

    * Los valores de tipo cadena se guardan como ``str`` (``set("k", 5)`` -> "5").
    * Expiración perezosa: una clave vencida se comporta como inexistente.
    * Usar una clave con el comando de otro tipo lanza ``TypeError("WRONGTYPE ...")``.
    * ``set`` sobrescribe cualquier tipo y borra el TTL previo (como Redis).
    """

    def __init__(self, reloj=time.monotonic):
        self.reloj = reloj
        self._datos = {}          # clave -> (tipo, valor)
        self._exp = {}            # clave -> instante de expiración
        self._lock = threading.RLock()

    def _purgar(self, k):
        if k in self._exp and self.reloj() >= self._exp[k]:
            del self._exp[k]
            self._datos.pop(k, None)

    def _leer(self, k, tipo):
        self._purgar(k)
        entrada = self._datos.get(k)
        if entrada is None:
            return None
        if entrada[0] != tipo:
            raise TypeError("WRONGTYPE la clave contiene otro tipo de valor")
        return entrada[1]

    @_sync
    def set(self, k, v, ex=None, nx=False):
        """SET con EX (segundos, > 0) y NX. Devuelve False solo si nx=True y la clave existe."""
        if ex is not None and ex <= 0:
            raise ValueError("ex debe ser > 0")
        self._purgar(k)
        if nx and k in self._datos:
            return False
        self._datos[k] = ("str", str(v))
        self._exp.pop(k, None)
        if ex is not None:
            self._exp[k] = self.reloj() + ex
        return True

    @_sync
    def get(self, k):
        return self._leer(k, "str")

    @_sync
    def exists(self, k):
        self._purgar(k)
        return k in self._datos

    @_sync
    def delete(self, *claves):
        """Borra claves; devuelve cuántas existían."""
        n = 0
        for k in claves:
            self._purgar(k)
            if self._datos.pop(k, None) is not None:
                n += 1
            self._exp.pop(k, None)
        return n

    @_sync
    def incr(self, k, n=1):
        """Suma ``n`` al entero guardado (0 si no existe). Conserva el TTL. ValueError si no es entero."""
        actual = self._leer(k, "str")
        try:
            nuevo = (0 if actual is None else int(actual)) + n
        except ValueError:
            raise ValueError("el valor no es un entero") from None
        ttl_previo = self._exp.get(k)
        self._datos[k] = ("str", str(nuevo))
        if ttl_previo is not None:
            self._exp[k] = ttl_previo
        return nuevo

    @_sync
    def expire(self, k, segundos):
        """Fija TTL. False si la clave no existe. ``segundos <= 0`` borra la clave (y devuelve True)."""
        self._purgar(k)
        if k not in self._datos:
            return False
        if segundos <= 0:
            self.delete(k)
        else:
            self._exp[k] = self.reloj() + segundos
        return True

    @_sync
    def ttl(self, k):
        """-2 si no existe, -1 si no expira, si no los segundos restantes (redondeo hacia arriba)."""
        self._purgar(k)
        if k not in self._datos:
            return -2
        if k not in self._exp:
            return -1
        return math.ceil(self._exp[k] - self.reloj())

    @_sync
    def keys(self, patron="*"):
        for k in list(self._datos):
            self._purgar(k)
        return sorted(k for k in self._datos if fnmatch.fnmatchcase(k, patron))

    # -- hashes ---------------------------------------------------------------
    @_sync
    def hset(self, k, campo, valor):
        """Devuelve 1 si el campo es nuevo, 0 si se sobrescribió."""
        h = self._leer(k, "hash")
        if h is None:
            h = self._datos.setdefault(k, ("hash", {}))[1]
        nuevo = campo not in h
        h[campo] = str(valor)
        return int(nuevo)

    @_sync
    def hget(self, k, campo):
        h = self._leer(k, "hash")
        return None if h is None else h.get(campo)

    @_sync
    def hgetall(self, k):
        h = self._leer(k, "hash")
        return {} if h is None else dict(h)

    @_sync
    def hincrby(self, k, campo, n=1):
        actual = self.hget(k, campo)
        try:
            nuevo = (0 if actual is None else int(actual)) + n
        except ValueError:
            raise ValueError("el campo no es un entero") from None
        self.hset(k, campo, nuevo)
        return nuevo

    # -- listas ---------------------------------------------------------------
    @_sync
    def rpush(self, k, *valores):
        """Añade al final; devuelve el largo resultante."""
        lista = self._leer(k, "list")
        if lista is None:
            lista = self._datos.setdefault(k, ("list", []))[1]
        lista.extend(str(v) for v in valores)
        return len(lista)

    @_sync
    def lpop(self, k):
        """Quita y devuelve el primero (None si no hay). Una lista vacía deja de existir."""
        lista = self._leer(k, "list")
        if not lista:
            return None
        v = lista.pop(0)
        if not lista:
            self.delete(k)
        return v

    @_sync
    def llen(self, k):
        lista = self._leer(k, "list")
        return 0 if lista is None else len(lista)


# ---------------------------------------------------------------------------
# B. Patrones de caché con Redis
# ---------------------------------------------------------------------------

_NULO = "\x00nulo"


class CacheAside:
    """Cache-aside con caché negativa y protección contra estampida (single-flight).

    ``obtener(clave, cargar)``:
    * Acierto -> devuelve el valor guardado (JSON).
    * Fallo -> llama ``cargar()`` UNA sola vez aunque haya muchos hilos pidiendo la misma
      clave a la vez; guarda con ``ttl`` y devuelve.
    * Si ``cargar()`` devuelve None se guarda un marcador con ``ttl_negativo`` (evita
      martillar la BD por claves inexistentes) y se devuelve None.
    * Si ``cargar()`` lanza, no se guarda nada y el error se propaga.
    Cuenta ``aciertos`` y ``fallos``. Las claves se guardan con ``prefijo``.
    """

    def __init__(self, redis, ttl=60, ttl_negativo=10, prefijo="cache:"):
        self.redis, self.ttl, self.ttl_negativo, self.prefijo = redis, ttl, ttl_negativo, prefijo
        self.aciertos = 0
        self.fallos = 0
        self._locks = {}
        self._meta = threading.Lock()

    def _lock(self, clave):
        with self._meta:
            return self._locks.setdefault(clave, threading.Lock())

    def _contar(self, campo):
        with self._meta:
            setattr(self, campo, getattr(self, campo) + 1)

    def obtener(self, clave, cargar):
        k = self.prefijo + clave
        v = self.redis.get(k)
        if v is not None:
            self._contar("aciertos")
            return None if v == _NULO else json.loads(v)
        with self._lock(clave):
            v = self.redis.get(k)                 # otro hilo pudo llenarla mientras esperábamos
            if v is not None:
                self._contar("aciertos")
                return None if v == _NULO else json.loads(v)
            self._contar("fallos")
            dato = cargar()
            if dato is None:
                self.redis.set(k, _NULO, ex=self.ttl_negativo)
            else:
                self.redis.set(k, json.dumps(dato), ex=self.ttl)
            return dato

    def actualizar(self, clave, valor):
        """Write-through: deja ``valor`` en la caché con TTL normal."""
        self.redis.set(self.prefijo + clave, json.dumps(valor), ex=self.ttl)

    def invalidar(self, *claves):
        """Borra entradas de caché; devuelve cuántas existían."""
        return self.redis.delete(*[self.prefijo + c for c in claves])


def limite_ventana_fija(redis, clave, limite, ventana):
    """Limitador de ventana fija con INCR+EXPIRE. Devuelve ``(permitido, restantes)``.

    El contador de la ventana se crea con el primer INCR (ahí se fija el TTL). Si por un fallo
    la clave existe SIN TTL, se repara fijándolo (evita contadores eternos).
    """
    k = f"rl:{clave}"
    n = redis.incr(k)
    if n == 1 or redis.ttl(k) == -1:
        redis.expire(k, ventana)
    return n <= limite, max(0, limite - n)


def adquirir_lock(redis, nombre, ttl, token=None):
    """Lock distribuido simple: ``SET lock:<nombre> <token> NX EX ttl``. Devuelve el token o None."""
    token = token or secrets.token_hex(8)
    return token if redis.set(f"lock:{nombre}", token, ex=ttl, nx=True) else None


def liberar_lock(redis, nombre, token):
    """Libera SOLO si el token coincide (así un dueño lento no borra el lock de otro). Devuelve bool.

    En Redis real esto debe ser atómico (script Lua); aquí FakeRedis es de un solo proceso.
    """
    k = f"lock:{nombre}"
    if redis.get(k) == token:
        redis.delete(k)
        return True
    return False


# ---------------------------------------------------------------------------
# C. Pagos: máquina de estados, dinero y webhooks
# ---------------------------------------------------------------------------


class TransicionInvalida(Exception):
    pass


class Pago:
    """Ciclo de vida de un pago (montos en centavos enteros).

        creado -> autorizado -> capturado -> reembolsado_parcial -> reembolsado
           \\          \\-> anulado           (reembolsos parciales repetidos hasta igualar lo capturado)
            \\-> fallido  (también desde autorizado)

    Cada operación valida PRIMERO el estado (TransicionInvalida) y DESPUÉS el monto (ValueError);
    si falla no cambia nada. ``historial`` guarda ``(estado, detalle)`` por cada cambio.
    """

    def __init__(self, id, monto):
        if isinstance(monto, bool) or not isinstance(monto, int) or monto <= 0:
            raise ValueError("monto debe ser un entero > 0")
        self.id, self.monto = id, monto
        self.estado = "creado"
        self.capturado = 0
        self.reembolsado = 0
        self.historial = [("creado", None)]

    def _cambiar(self, permitidos, nuevo, detalle=None):
        if self.estado not in permitidos:
            raise TransicionInvalida(f"{self.estado} -> {nuevo}")
        self.estado = nuevo
        self.historial.append((nuevo, detalle))

    @property
    def neto(self):
        return self.capturado - self.reembolsado

    def autorizar(self):
        self._cambiar(("creado",), "autorizado")
        return self

    def fallar(self):
        self._cambiar(("creado", "autorizado"), "fallido")
        return self

    def anular(self):
        self._cambiar(("autorizado",), "anulado")
        return self

    def capturar(self, monto=None):
        """Captura todo (por defecto) o una parte del monto autorizado."""
        if self.estado != "autorizado":
            raise TransicionInvalida(f"{self.estado} -> capturado")
        monto = self.monto if monto is None else monto
        if isinstance(monto, bool) or not isinstance(monto, int) or not 0 < monto <= self.monto:
            raise ValueError("monto de captura inválido")
        self.capturado = monto
        self._cambiar(("autorizado",), "capturado", monto)
        return self

    def reembolsar(self, monto):
        if self.estado not in ("capturado", "reembolsado_parcial"):
            raise TransicionInvalida(f"{self.estado} -> reembolsado")
        if isinstance(monto, bool) or not isinstance(monto, int) or not 0 < monto <= self.capturado - self.reembolsado:
            raise ValueError("monto de reembolso inválido")
        self.reembolsado += monto
        nuevo = "reembolsado" if self.reembolsado == self.capturado else "reembolsado_parcial"
        self._cambiar(("capturado", "reembolsado_parcial"), nuevo, monto)
        return self


def repartir(monto, pesos):
    """Reparte ``monto`` centavos según ``pesos`` sin perder ni crear ni un centavo.

    Método del resto mayor: cada parte recibe ``monto*peso//total``; los centavos sobrantes se
    dan de uno en uno a quienes tienen mayor resto (empate: el de menor índice).
    ValueError si monto < 0, no hay pesos, algún peso < 0 o la suma de pesos es 0.
    """
    if monto < 0 or not pesos or any(p < 0 for p in pesos) or sum(pesos) == 0:
        raise ValueError("parámetros inválidos")
    total = sum(pesos)
    partes = [monto * p // total for p in pesos]
    restos = [monto * p % total for p in pesos]
    sobran = monto - sum(partes)
    for i in sorted(range(len(pesos)), key=lambda i: (-restos[i], i))[:sobran]:
        partes[i] += 1
    return partes


def calcular_comision(monto, bps):
    """Comisión en puntos básicos (1 bps = 0,01 %) redondeada half-up a centavos enteros."""
    if monto < 0 or bps < 0:
        raise ValueError("monto y bps deben ser >= 0")
    return (monto * bps + 5000) // 10000


def conciliar(libro, proveedor):
    """Compara dos listas de ``(id, monto)``.

    Devuelve ``{"coinciden": n, "solo_libro": [ids], "solo_proveedor": [ids],
    "monto_distinto": [(id, monto_libro, monto_proveedor)]}`` con las listas ordenadas por id.
    ValueError si un id se repite dentro de la misma lista.
    """
    def indexar(pares):
        d = {}
        for i, m in pares:
            if i in d:
                raise ValueError(f"id repetido: {i}")
            d[i] = m
        return d

    a, b = indexar(libro), indexar(proveedor)
    comunes = a.keys() & b.keys()
    return {
        "coinciden": sum(1 for i in comunes if a[i] == b[i]),
        "solo_libro": sorted(a.keys() - b.keys()),
        "solo_proveedor": sorted(b.keys() - a.keys()),
        "monto_distinto": sorted((i, a[i], b[i]) for i in comunes if a[i] != b[i]),
    }


class FirmaInvalida(Exception):
    pass


def _mac(secreto, ts, payload):
    return hmac.new(secreto, f"{ts}.".encode() + payload, hashlib.sha256).hexdigest()


def firmar_webhook(secreto, payload, timestamp):
    """Cabecera ``t=<timestamp>,v1=<hex>`` con HMAC-SHA256 de ``"<timestamp>." + payload``."""
    return f"t={timestamp},v1={_mac(secreto, timestamp, payload)}"


def verificar_webhook(secreto, payload, cabecera, ahora, tolerancia=300):
    """True si la firma es válida y reciente; si no lanza FirmaInvalida.

    * La cabecera es una lista ``clave=valor`` separada por comas; debe tener un ``t`` entero
      y uno o más ``v1`` (rotación de secretos: basta que UNO coincida).
    * Rechaza marcas de tiempo a más de ``tolerancia`` segundos de ``ahora`` (pasado o futuro):
      anti-repetición (replay).
    * Comparación en tiempo constante; ``payload`` son los bytes EXACTOS recibidos.
    """
    if not isinstance(cabecera, str) or not isinstance(payload, bytes):
        raise FirmaInvalida("entrada inválida")
    t, firmas = None, []
    for trozo in cabecera.split(","):
        clave, sep, valor = trozo.strip().partition("=")
        if not sep:
            raise FirmaInvalida("cabecera mal formada")
        if clave == "t":
            try:
                t = int(valor)
            except ValueError:
                raise FirmaInvalida("timestamp inválido") from None
        elif clave == "v1":
            firmas.append(valor)
    if t is None or not firmas:
        raise FirmaInvalida("faltan t o v1")
    if abs(ahora - t) > tolerancia:
        raise FirmaInvalida("timestamp fuera de tolerancia")
    esperada = _mac(secreto, t, payload)
    coincide = False
    for f in firmas:
        coincide |= hmac.compare_digest(esperada, f)
    if not coincide:
        raise FirmaInvalida("firma no coincide")
    return True


class ProcesadorWebhooks:
    """Recibe webhooks de forma segura e idempotente.

    ``procesar(payload, cabecera)`` devuelve:
    * ``"procesado"``: firma OK, evento nuevo, manejador ejecutado sin error.
    * ``"duplicado"``: el ``id`` del evento ya se procesó (el proveedor reintenta): NO se re-ejecuta.
    * ``"ignorado"``: tipo sin manejador (se responde 2xx para que el proveedor no reintente) y no se
      marca como procesado.
    Errores: FirmaInvalida (firma/timestamp), ValueError (JSON inválido o sin ``id``/``tipo`` str).
    Si el manejador lanza, el evento NO queda marcado (el reintento del proveedor lo reprocesa).
    Eventos concurrentes con el mismo id se serializan: el manejador corre una vez.
    """

    def __init__(self, secreto, reloj=time.time, tolerancia=300):
        self.secreto, self.reloj, self.tolerancia = secreto, reloj, tolerancia
        self.procesados = set()
        self._manejadores = {}
        self._lock = threading.Lock()

    def registrar(self, tipo):
        def deco(fn):
            self._manejadores[tipo] = fn
            return fn
        return deco

    def procesar(self, payload, cabecera):
        verificar_webhook(self.secreto, payload, cabecera, self.reloj(), self.tolerancia)
        try:
            evento = json.loads(payload)
        except ValueError:
            raise ValueError("JSON inválido") from None
        if not isinstance(evento, dict) or not isinstance(evento.get("id"), str) or not isinstance(evento.get("tipo"), str):
            raise ValueError("el evento necesita id y tipo")
        with self._lock:
            if evento["id"] in self.procesados:
                return "duplicado"
            manejador = self._manejadores.get(evento["tipo"])
            if manejador is None:
                return "ignorado"
            manejador(evento)
            self.procesados.add(evento["id"])
            return "procesado"


# ---------------------------------------------------------------------------
# D. Multi-tenancy
# ---------------------------------------------------------------------------

_SLUG = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,28}[a-z0-9])?$")


def es_slug(texto):
    """Identificador de tenant válido: 1-30 caracteres [a-z0-9-], sin guion al inicio ni al final."""
    return isinstance(texto, str) and bool(_SLUG.match(texto))


def tenant_desde_host(host, dominio_base, reservados=("www", "api", "admin")):
    """Extrae el tenant del subdominio: ``acme.app.com`` (base ``app.com``) -> ``"acme"``.

    Devuelve None si: el host es el dominio base, el subdominio tiene más de una etiqueta
    (``a.b.app.com``), es un nombre reservado, no es un slug válido o el host no pertenece al
    dominio base (``acme.evil.com``, ``acmeapp.com``). Ignora mayúsculas, puerto y punto final.
    """
    if not isinstance(host, str):
        return None
    host = host.strip().lower().rstrip(".")
    host = re.sub(r":\d+$", "", host)
    base = dominio_base.lower()
    if not host.endswith("." + base):
        return None
    sub = host[:-(len(base) + 1)]
    if sub in reservados or not es_slug(sub):
        return None
    return sub


def esquema_tareas():
    """DDL de la tabla multi-tenant ``tareas`` con su índice por tenant."""
    return """
    CREATE TABLE tareas (
        id INTEGER PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        titulo TEXT NOT NULL,
        hecho INTEGER NOT NULL DEFAULT 0 CHECK (hecho IN (0, 1))
    );
    CREATE INDEX ix_tareas_tenant ON tareas(tenant_id, id);
    """


class TareaNoEncontrada(KeyError):
    pass


class RepoTareas:
    """Repositorio acotado a UN tenant: es imposible ver o tocar datos de otro.

    Toda consulta filtra por ``tenant_id``. Pedir una tarea ajena es indistinguible de pedir
    una inexistente (TareaNoEncontrada), para no revelar qué ids existen.
    """

    def __init__(self, conn, tenant_id):
        if not es_slug(tenant_id):
            raise ValueError("tenant_id inválido")
        self.conn, self.tenant_id = conn, tenant_id

    @staticmethod
    def _fila(f):
        return {"id": f[0], "titulo": f[1], "hecho": bool(f[2])}

    def crear(self, titulo):
        titulo = titulo.strip() if isinstance(titulo, str) else ""
        if not titulo or len(titulo) > 100:
            raise ValueError("el título debe tener 1 a 100 caracteres")
        cur = self.conn.execute("INSERT INTO tareas (tenant_id, titulo) VALUES (?, ?)", (self.tenant_id, titulo))
        return {"id": cur.lastrowid, "titulo": titulo, "hecho": False}

    def listar(self, solo_pendientes=False):
        sql = "SELECT id, titulo, hecho FROM tareas WHERE tenant_id = ?"
        if solo_pendientes:
            sql += " AND hecho = 0"
        return [self._fila(f) for f in self.conn.execute(sql + " ORDER BY id", (self.tenant_id,))]

    def obtener(self, tarea_id):
        f = self.conn.execute("SELECT id, titulo, hecho FROM tareas WHERE id = ? AND tenant_id = ?",
                              (tarea_id, self.tenant_id)).fetchone()
        if f is None:
            raise TareaNoEncontrada(tarea_id)
        return self._fila(f)

    def marcar_hecha(self, tarea_id):
        cur = self.conn.execute("UPDATE tareas SET hecho = 1 WHERE id = ? AND tenant_id = ?", (tarea_id, self.tenant_id))
        if cur.rowcount == 0:
            raise TareaNoEncontrada(tarea_id)
        return self.obtener(tarea_id)

    def borrar(self, tarea_id):
        """True si borró algo; False si no existía (o era de otro tenant)."""
        return self.conn.execute("DELETE FROM tareas WHERE id = ? AND tenant_id = ?",
                                 (tarea_id, self.tenant_id)).rowcount == 1
```

**Complejidad**

| Elemento | Tiempo | Notas |
|---|---|---|
| `FakeRedis.get/set/incr` | O(1) | `keys` es O(n) — en Redis real, usar `SCAN` |
| `CacheAside.obtener` | O(1) en acierto | en fallo, lo que cueste `cargar` (una sola vez por clave) |
| `repartir` | O(n log n) | por la ordenación de restos |
| `verificar_webhook` | O(tamaño del cuerpo) | un HMAC por cada `v1` |
| `conciliar` | O(a + b) | con diccionarios |
| `RepoTareas.*` | O(log n) con el índice `(tenant_id, id)` | sin ese índice sería O(n) |
