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

def q_ventas_por_pais():
    """Columnas `pais`, `total` (Σ cantidad × precio_unit de pedidos 'pagado').

    Solo países con ventas. Orden: `total` descendente y luego `pais` ascendente.
    """
    raise NotImplementedError('Completa q_ventas_por_pais')

def q_clientes_sin_pedidos():
    """Columna `nombre`: clientes que no tienen NINGÚN pedido (de cualquier estado), orden alfabético.

    Pista: anti-join con `LEFT JOIN ... WHERE pedidos.id IS NULL` (o `NOT EXISTS`).
    """
    raise NotImplementedError('Completa q_clientes_sin_pedidos')

def q_clientes_vip():
    """Parámetros posicionales: `(min_pedidos, min_gasto)`.

    Columnas `nombre`, `pedidos` (nº de pedidos pagados distintos), `gasto` (Σ importes pagados).
    Solo clientes con `pedidos >= ?` y `gasto >= ?`.  Orden: `gasto` desc, `nombre` asc.
    Pista: `GROUP BY` + `HAVING` (filtra grupos), no `WHERE`.
    """
    raise NotImplementedError('Completa q_clientes_vip')

def q_top_producto_por_categoria():
    """Columnas `categoria`, `producto`, `unidades`: el producto MÁS VENDIDO (Σ cantidad en
    pedidos pagados) de cada categoría.  Empate → nombre de producto ascendente.
    Solo categorías con ventas.  Orden por `categoria`.

    Pista: `ROW_NUMBER() OVER (PARTITION BY categoria ORDER BY unidades DESC, producto)`.
    """
    raise NotImplementedError('Completa q_top_producto_por_categoria')

def q_acumulado_mensual():
    """Columnas `mes` ('YYYY-MM'), `ventas` (Σ pagado del mes), `acumulado` (suma corrida hasta ese mes
    inclusive).  Solo meses con ventas, orden cronológico.

    Pista: agrega por mes en una subconsulta/CTE y usa `SUM(ventas) OVER (ORDER BY mes)`.
    """
    raise NotImplementedError('Completa q_acumulado_mensual')

def q_subordinados():
    """Parámetro: `(jefe_id,)`.  Columnas `id`, `nombre`, `nivel`: TODOS los empleados que dependen
    directa o indirectamente del jefe (sin incluirlo), con `nivel` 1 = reporte directo, 2 = el
    reporte de un reporte, etc.  Orden: `nivel`, `id`.

    Pista: CTE recursiva (`WITH RECURSIVE`): caso base = reportes directos; paso = hijos de lo ya hallado.
    """
    raise NotImplementedError('Completa q_subordinados')

def q_ranking_salarios():
    """Columnas `depto`, `nombre`, `salario`, `posicion`: los 2 salarios MÁS ALTOS distintos de cada
    departamento (si hay empate en salario, todos los empatados entran con la misma posición:
    `DENSE_RANK`).  Orden: `depto`, `posicion`, `nombre`.
    """
    raise NotImplementedError('Completa q_ranking_salarios')

def q_ultimo_pedido_por_cliente():
    """Columnas `cliente`, `pedido_id`, `fecha`: el pedido MÁS RECIENTE (cualquier estado) de cada cliente
    que tenga pedidos.  Empate de fecha → mayor `id`.  Orden por `cliente` (nombre)."""
    raise NotImplementedError('Completa q_ultimo_pedido_por_cliente')

def q_dias_desde_pedido_anterior():
    """Columnas `cliente_id`, `pedido_id`, `dias`: para cada pedido (cualquier estado), los días enteros
    transcurridos desde el pedido anterior del MISMO cliente (orden por fecha, luego id);
    `NULL` en el primero.  Orden: `cliente_id`, `fecha`, `pedido_id`.

    Pista: `LAG(fecha) OVER (PARTITION BY cliente_id ORDER BY fecha, id)` y `julianday()`.
    """
    raise NotImplementedError('Completa q_dias_desde_pedido_anterior')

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
    raise NotImplementedError('Completa ddl_normalizado')

def sql_migracion_datos():
    """SCRIPT SQL que copia los datos de `pedidos_planos` a las tablas normalizadas, sin duplicados:
    un cliente por email, un producto por sku, un pedido por `pedido_id`, una línea por (pedido, sku).
    El orden de los `INSERT` debe respetar las claves foráneas.
    """
    raise NotImplementedError('Completa sql_migracion_datos')

def version_actual(conn):
    """Versión más alta aplicada según la tabla `schema_version(version INTEGER PRIMARY KEY, aplicada_en TEXT)`;
    0 si la tabla no existe o está vacía.  No debe fallar en una base nueva."""
    raise NotImplementedError('Completa version_actual')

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
    raise NotImplementedError('Completa aplicar_migraciones')
