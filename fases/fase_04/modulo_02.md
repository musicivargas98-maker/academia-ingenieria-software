# Módulo 2 — Bases de datos: SQL avanzado, modelado, índices, transacciones, NoSQL y caché

**Semanas 4–9 · Referentes:** CMU 15-445 (*Database Systems*), *Use The Index, Luke*, documentación de PostgreSQL (capítulos de *Concurrency Control* y *Performance Tips*), *Designing Data-Intensive Applications* (caps. 2, 3, 7), PostgreSQL Exercises, *SQL Antipatterns* (Karwin), documentación de Redis.
**Laboratorios asociados:** `lab02_sql.py` (26 tests) y `lab03_bd_internos.py` (52 tests); la parte de caché se completa en el Lab 6 (módulo 4).
**Temas del campus:** *SQL avanzado y modelado relacional* · *Internos de BD: índices, ACID y aislamiento* · *NoSQL, caché y mensajería básica*.

> **Idea central:** una base de datos es un **programa muy sofisticado que guarda datos de forma duradera y te promete invariantes** (integridad, atomicidad, aislamiento). Escribir buen SQL es *describir qué quieres* (conjuntos); entender los índices y las transacciones es saber *qué hará el motor para dártelo* y cuánto costará. Casi todo problema de rendimiento o corrupción de datos nace de ignorar una de las dos mitades.

> **Cómo está verificado este módulo.** Todos los bloques `python` de esta página usan `sqlite3` (incluido en Python) y comprueban sus resultados con `assert`; se ejecutaron uno por uno. Los bloques `sql` marcados con ⚠️ son **PostgreSQL** y **no se ejecutaron** al construir la academia (solo había SQLite): pruébalos en tu contenedor. Las salidas de `EXPLAIN` de PostgreSQL que se muestran son **ilustrativas del formato**, no mediciones.

## 1. SQL: pensar en conjuntos

### 1.1 Orden lógico de ejecución
Escribes `SELECT` primero, pero el motor lo **evalúa al final**:
```
FROM / JOIN  →  WHERE  →  GROUP BY  →  HAVING  →  SELECT  →  DISTINCT  →  ORDER BY  →  LIMIT
```
Consecuencias: `WHERE` filtra **filas** *antes* de agrupar (no puede usar agregados); `HAVING` filtra **grupos** *después*; los alias del `SELECT` no existen todavía en `WHERE` (PostgreSQL lo rechaza; SQLite lo tolera por extensión, no te acostumbres). Regla práctica: **filtra lo antes posible** (en `WHERE`) y deja `HAVING` solo para condiciones sobre agregados.

### 1.2 Dataset de práctica (el mismo esquema que usa el Lab 2)
```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.executescript("""
CREATE TABLE clientes (id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, pais TEXT NOT NULL);
CREATE TABLE pedidos  (id INTEGER PRIMARY KEY, cliente_id INTEGER NOT NULL REFERENCES clientes(id),
                       fecha TEXT NOT NULL, estado TEXT NOT NULL);
CREATE TABLE items    (pedido_id INTEGER NOT NULL REFERENCES pedidos(id), producto TEXT NOT NULL,
                       cantidad INTEGER NOT NULL, precio INTEGER NOT NULL);       -- precio en centavos
INSERT INTO clientes VALUES (1,'Ana','CO'),(2,'Bob','MX'),(3,'Cy','CO'),(4,'Di','AR');
INSERT INTO pedidos  VALUES (1,1,'2024-01-05','pagado'),(2,1,'2024-02-10','pagado'),
                            (3,2,'2024-02-11','cancelado'),(4,3,'2024-03-01','pagado');
INSERT INTO items    VALUES (1,'lápiz',2,150),(1,'cuaderno',1,900),(2,'lápiz',10,150),
                            (3,'cuaderno',3,900),(4,'regla',1,300),(4,'lápiz',5,150);
""")

ventas_por_pais = conn.execute("""
    SELECT c.pais, SUM(i.cantidad * i.precio) AS total
    FROM clientes c
    JOIN pedidos p ON p.cliente_id = c.id
    JOIN items   i ON i.pedido_id  = p.id
    WHERE p.estado = 'pagado'                -- filtrar filas ANTES de agrupar
    GROUP BY c.pais
    ORDER BY total DESC, c.pais
""").fetchall()
assert ventas_por_pais == [("CO", 3750)]     # 1200 + 1500 + 1050; Bob (MX) solo tiene un pedido cancelado
```

### 1.3 JOIN, anti-join y la lógica de tres valores
- `INNER JOIN`: solo filas con pareja. `LEFT JOIN`: todas las de la izquierda; sin pareja, las columnas de la derecha son `NULL`.
- **Anti-join** ("clientes que *nunca* pidieron"): `LEFT JOIN ... WHERE p.id IS NULL` o `NOT EXISTS`.
- `NULL` significa **desconocido**: `NULL = NULL` no es verdadero, es `NULL`; y `x NOT IN (..., NULL)` **nunca** es verdadero.

```python
# (usa la conexión del dataset anterior)
sin_pedidos = conn.execute("""
    SELECT c.nombre FROM clientes c
    LEFT JOIN pedidos p ON p.cliente_id = c.id
    WHERE p.id IS NULL
""").fetchall()
assert sin_pedidos == [("Di",)]

# La trampa de NOT IN con NULL:
conn.executescript("CREATE TABLE a(x); CREATE TABLE b(y); INSERT INTO a VALUES (1),(2); INSERT INTO b VALUES (1),(NULL);")
assert conn.execute("SELECT x FROM a WHERE x NOT IN (SELECT y FROM b)").fetchall() == []        # ¡vacío!
assert conn.execute("SELECT x FROM a WHERE NOT EXISTS (SELECT 1 FROM b WHERE b.y = a.x)").fetchall() == [(2,)]
```
Tu resultado "no tiene sentido" cuando el subconjunto contiene un `NULL`; usa `NOT EXISTS`.

### 1.4 Agregaciones y la trampa del abanico (*fan-out*)
Al hacer `JOIN` de uno-a-muchos, cada fila "del uno" se **repite** por cada fila "del muchos". Contar con `COUNT(*)` cuenta filas del producto, no entidades:
```python
filas = conn.execute("""
    SELECT c.nombre, COUNT(*) AS filas, COUNT(DISTINCT p.id) AS pedidos
    FROM clientes c
    JOIN pedidos p ON p.cliente_id = c.id
    JOIN items   i ON i.pedido_id  = p.id
    WHERE p.estado = 'pagado'
    GROUP BY c.id
    ORDER BY c.id
""").fetchall()
assert filas == [("Ana", 3, 2), ("Cy", 2, 1)]    # Ana tiene 2 pedidos pero 3 filas tras el JOIN con items
```
`HAVING` sirve para filtrar por el agregado: `HAVING COUNT(DISTINCT p.id) >= 2` conserva solo a Ana. Otra regla de oro: **todo lo que sale en el `SELECT` y no es agregado debe estar en el `GROUP BY`** (PostgreSQL lo exige; SQLite te deja elegir una fila arbitraria y esconde el bug).

## 2. CTE, recursión y funciones de ventana

### 2.1 CTE (`WITH`): dar nombre a un paso
Una CTE es una subconsulta con nombre; hace legible lo que sería un `SELECT` anidado de 5 niveles. En consultas **recursivas** permite recorrer jerarquías (organigramas, categorías, hilos de comentarios):
```python
conn.executescript("""
CREATE TABLE empleados (id INTEGER PRIMARY KEY, nombre TEXT, jefe_id INTEGER REFERENCES empleados(id));
INSERT INTO empleados VALUES (1,'Dir',NULL),(2,'A',1),(3,'B',1),(4,'C',2);
""")
subordinados = conn.execute("""
    WITH RECURSIVE sub(id, nombre, nivel) AS (
        SELECT id, nombre, 1 FROM empleados WHERE jefe_id = ?        -- caso base
        UNION ALL
        SELECT e.id, e.nombre, s.nivel + 1                           -- paso recursivo
        FROM empleados e JOIN sub s ON e.jefe_id = s.id
    )
    SELECT id, nombre, nivel FROM sub ORDER BY nivel, id
""", (1,)).fetchall()
assert subordinados == [(2, "A", 1), (3, "B", 1), (4, "C", 2)]
```
**Cuidado:** si los datos tienen un **ciclo** (A es jefe de B y B de A), la recursión no termina. En producción limita la profundidad (`WHERE nivel < 20`) o usa `UNION` (que deduplica) cuando sea apropiado.

### 2.2 Funciones de ventana
Calculan sobre un "marco" de filas **sin colapsarlas** (a diferencia de `GROUP BY`). Forma: `función() OVER (PARTITION BY ... ORDER BY ... [marco])`.

| Necesidad | Herramienta |
|---|---|
| "El mejor de cada grupo" (top-N por grupo) | `ROW_NUMBER() OVER (PARTITION BY g ORDER BY m DESC)` y filtrar `= 1` |
| Ranking con empates | `RANK` (1,1,3) o `DENSE_RANK` (1,1,2) |
| Acumulados y medias móviles | `SUM(x) OVER (ORDER BY t)` / `AVG(x) OVER (ORDER BY t ROWS 2 PRECEDING)` |
| Valor de la fila anterior/siguiente | `LAG(x)` / `LEAD(x)` |

```python
conn.executescript("CREATE TABLE s(n, v); INSERT INTO s VALUES ('a',100),('b',100),('c',90);")
assert conn.execute("""
    SELECT n, v,
           RANK()       OVER (ORDER BY v DESC),
           DENSE_RANK() OVER (ORDER BY v DESC),
           ROW_NUMBER() OVER (ORDER BY v DESC, n)
    FROM s ORDER BY v DESC, n""").fetchall() == [("a", 100, 1, 1, 1), ("b", 100, 1, 1, 2), ("c", 90, 3, 2, 3)]

acumulado = conn.execute("""
    WITH m AS (
        SELECT substr(p.fecha, 1, 7) AS mes, SUM(i.cantidad * i.precio) AS ventas
        FROM pedidos p JOIN items i ON i.pedido_id = p.id
        WHERE p.estado = 'pagado' GROUP BY mes)
    SELECT mes, ventas, SUM(ventas) OVER (ORDER BY mes) FROM m ORDER BY mes
""").fetchall()
assert acumulado == [("2024-01", 1200, 1200), ("2024-02", 1500, 2700), ("2024-03", 1050, 3750)]

dias = conn.execute("""
    SELECT id, CAST(julianday(fecha) - julianday(LAG(fecha) OVER (PARTITION BY cliente_id ORDER BY fecha)) AS INTEGER)
    FROM pedidos WHERE cliente_id = 1 ORDER BY fecha
""").fetchall()
assert dias == [(1, None), (2, 36)]          # el primer pedido no tiene "anterior" -> NULL
```
**Desempate:** un "top-1 por grupo" sin criterio de desempate devuelve resultados no deterministas cuando hay empates; **siempre** añade una segunda columna al `ORDER BY` (el Lab 2 lo exige).

## 3. Modelado relacional y normalización

### 3.1 Formas normales (la versión práctica)
Cada hecho debe vivir en **un solo lugar**; si está en dos, tarde o temprano se contradirán (anomalías de inserción, actualización y borrado).
| Forma | Regla | Ejemplo de violación |
|---|---|---|
| **1FN** | Valores atómicos, sin listas ni grupos repetidos | `productos = "lápiz,regla"` en una celda |
| **2FN** | Sin dependencia parcial de *parte* de una clave compuesta | `linea(pedido_id, sku, cantidad, nombre_producto)`: `nombre_producto` depende solo de `sku` |
| **3FN** | Sin dependencias transitivas (atributo no clave → otro atributo no clave) | `pedido(id, cliente_id, cliente_email)`: el email depende del cliente, no del pedido |
| **BCNF** | Todo determinante es clave candidata | Casos raros con varias claves candidatas solapadas |

**Desnormalizar** (duplicar datos para leer más rápido) es una decisión de ingeniería legítima *después de medir*, con un mecanismo que mantenga la copia al día (trigger, evento, vista materializada). Un caso clásico que **no** es desnormalización sino necesidad: guardar `precio_cents` en la línea del pedido (el precio de entonces), aunque el producto cambie de precio.

### 3.2 De una tabla plana a un modelo normalizado (Lab 2)
```python
db = sqlite3.connect(":memory:")
db.execute("PRAGMA foreign_keys = ON")
db.executescript("""
CREATE TABLE pedidos_planos (pedido_id INTEGER, cliente_email TEXT, cliente_nombre TEXT, sku TEXT,
                             producto_nombre TEXT, precio_cents INTEGER, cantidad INTEGER, fecha TEXT);
INSERT INTO pedidos_planos VALUES
 (1,'ana@x.com','Ana','A1','Lápiz',150,2,'2024-01-05'), (1,'ana@x.com','Ana','B2','Cuaderno',900,1,'2024-01-05'),
 (2,'ana@x.com','Ana','A1','Lápiz',150,10,'2024-02-10'), (3,'bob@x.com','Bob','B2','Cuaderno',900,3,'2024-02-11');

CREATE TABLE cliente  (id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, nombre TEXT NOT NULL);
CREATE TABLE producto (sku TEXT PRIMARY KEY, nombre TEXT NOT NULL, precio_cents INTEGER NOT NULL CHECK (precio_cents >= 0));
CREATE TABLE pedido   (id INTEGER PRIMARY KEY, cliente_id INTEGER NOT NULL REFERENCES cliente(id), fecha TEXT NOT NULL);
CREATE TABLE linea    (pedido_id INTEGER NOT NULL REFERENCES pedido(id), sku TEXT NOT NULL REFERENCES producto(sku),
                       cantidad INTEGER NOT NULL CHECK (cantidad > 0), precio_cents INTEGER NOT NULL,
                       PRIMARY KEY (pedido_id, sku));

INSERT INTO cliente (email, nombre) SELECT DISTINCT cliente_email, cliente_nombre FROM pedidos_planos;
INSERT INTO producto SELECT sku, MIN(producto_nombre), MIN(precio_cents) FROM pedidos_planos GROUP BY sku;
INSERT INTO pedido SELECT DISTINCT pp.pedido_id, c.id, pp.fecha FROM pedidos_planos pp JOIN cliente c ON c.email = pp.cliente_email;
INSERT INTO linea SELECT pedido_id, sku, cantidad, precio_cents FROM pedidos_planos;
""")
assert db.execute("SELECT COUNT(*) FROM cliente").fetchone()[0] == 2        # deduplicados
assert db.execute("PRAGMA foreign_key_check").fetchall() == []              # integridad referencial
total_plano = db.execute("SELECT SUM(precio_cents * cantidad) FROM pedidos_planos").fetchone()[0]
total_nuevo = db.execute("SELECT SUM(precio_cents * cantidad) FROM linea").fetchone()[0]
assert total_plano == total_nuevo == 5400                                    # la migración no cambió el negocio

try:
    db.execute("INSERT INTO linea VALUES (1, 'A1', 0, 150)")                 # cantidad 0: la BD lo impide
    raise AssertionError("debió fallar")
except sqlite3.IntegrityError:
    pass
```
Puntos clave: (1) **verifica invariantes** tras migrar (conteos, totales, `foreign_key_check`); (2) las restricciones (`UNIQUE`, `CHECK`, FK, PK compuesta) hacen que los datos inválidos sean **imposibles**, no solo "mal vistos" por la aplicación; (3) en SQLite las claves foráneas **no se aplican** salvo `PRAGMA foreign_keys = ON` por conexión (en PostgreSQL siempre).

### 3.3 Reglas de modelado que ahorran dolor
- **Clave primaria sustituta** (`id`) para entidades que cambian; **clave natural** (`sku`) solo si es verdaderamente estable.
- **Dinero:** enteros en la unidad mínima (`precio_cents`) o `NUMERIC(12,2)`; nunca `FLOAT`.
- **Fechas:** guarda en UTC con tipo fecha-hora con zona (`TIMESTAMPTZ` en PostgreSQL) y convierte en la capa de presentación.
- **Borrado lógico** (`deleted_at`) complica cada consulta y los `UNIQUE`; úsalo solo si el negocio necesita recuperar o auditar; si no, borra de verdad o archiva.
- **Enumeraciones:** `CHECK (estado IN ('pagado','pendiente','cancelado'))` o tabla de referencia.
- **Evita EAV** ("entidad-atributo-valor") y columnas JSON para datos que consultarás y unirás con frecuencia; JSON sí es útil para atributos verdaderamente variables y raramente filtrados.
- **Antipatrones** habituales (*SQL Antipatterns*): listas separadas por comas en una columna, claves foráneas "implícitas" sin restricción, `SELECT *`, mezclar presentación en la BD.

## 4. Migraciones: evolucionar el esquema sin romper nada
Un esquema **vive**: se versiona en el repositorio igual que el código.
- Cada migración es un archivo numerado e **inmutable** una vez aplicado en un entorno compartido (para corregir, crea otra).
- Una tabla `schema_version` registra qué se aplicó; el *runner* aplica solo las pendientes, **en orden**, y cada una de forma **atómica** (el script y su registro de versión en la misma transacción). Es exactamente lo que implementa `aplicar_migraciones` del Lab 2.
- **DDL transaccional:** PostgreSQL y SQLite permiten revertir un `CREATE TABLE`; MySQL no (cada DDL hace *commit* implícito): ahí un fallo a medias deja el esquema a medias.

```python
m = sqlite3.connect(":memory:", isolation_level=None)       # control manual de transacciones
m.executescript("CREATE TABLE schema_version (version INTEGER PRIMARY KEY);")
try:
    m.executescript("""
        BEGIN;
        CREATE TABLE nueva (x INTEGER);
        INSERT INTO tabla_inexistente VALUES (1);           -- falla a mitad de la migración
        INSERT INTO schema_version VALUES (2);
        COMMIT;""")
except sqlite3.OperationalError:
    m.execute("ROLLBACK")                                   # deshacer TODO, incluido el CREATE TABLE
tablas = {r[0] for r in m.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
assert "nueva" not in tablas and m.execute("SELECT COUNT(*) FROM schema_version").fetchone()[0] == 0
```

### Migraciones sin tiempo de inactividad (patrón *expand / contract*) ⚠️
Cambiar el nombre de una columna en caliente rompe a las instancias antiguas de la aplicación que siguen corriendo durante el despliegue. Se hace en pasos desplegables por separado:
1. **Expandir:** añadir la columna nueva (nullable) — compatible con el código viejo.
2. **Doble escritura:** el código nuevo escribe en ambas y lee de la vieja; **rellenar** el histórico por lotes.
3. **Cambiar lectura** a la nueva; verificar.
4. **Contraer:** eliminar la vieja en un despliegue posterior.
```sql
-- ⚠️ PostgreSQL, no ejecutado al construir la academia
ALTER TABLE usuarios ADD COLUMN nombre_completo text;                       -- 1. expandir (rápido)
UPDATE usuarios SET nombre_completo = nombre || ' ' || apellido
 WHERE id BETWEEN 1 AND 10000 AND nombre_completo IS NULL;                 -- 2. relleno por lotes (no uno gigante)
CREATE INDEX CONCURRENTLY ix_usuarios_nombre_completo ON usuarios(nombre_completo);   -- sin bloquear escrituras
```
Operaciones peligrosas en tablas grandes: añadir una columna `NOT NULL` con valor por defecto en versiones antiguas, crear un índice sin `CONCURRENTLY`, `ALTER TYPE` que reescribe la tabla. Prueba siempre con un volumen realista.

## 5. Índices y planes de ejecución

### 5.1 Qué es un índice y por qué casi siempre es un árbol B
Los datos viven en **páginas** (bloques de 4–16 KiB) y leer del disco es órdenes de magnitud más lento que leer de la RAM. Un **árbol B / B+** es una estructura ordenada con **ramificación enorme** (cientos de claves por nodo), de modo que con 3–4 niveles se localiza una fila entre cientos de millones: **3–4 lecturas de página**. Insertar mantiene el árbol equilibrado dividiendo nodos llenos; eso cuesta: **cada índice acelera lecturas y ralentiza escrituras** y ocupa espacio. Tú construyes uno en el Lab 3 (`ArbolB`): comprueba que con 20 000 claves y `t = 16` la altura es ≤ 4.

Un índice B+ también sirve para **rangos** y **ordenación** (las hojas están enlazadas y ordenadas), no solo para igualdad.

### 5.2 Ver el plan
Antes de crear un índice, **mira qué hace el motor**. En SQLite: `EXPLAIN QUERY PLAN`; en PostgreSQL: `EXPLAIN` (estimado) y `EXPLAIN ANALYZE` (ejecuta y mide).
```python
p = sqlite3.connect(":memory:")
p.execute("CREATE TABLE pedidos (id INTEGER PRIMARY KEY, cliente_id INT, estado TEXT, total INT, nota TEXT)")
p.executemany("INSERT INTO pedidos VALUES (?,?,?,?,?)",
              [(i, i % 50, "pagado" if i % 3 else "pendiente", i * 10, "n") for i in range(1, 3001)])

def plan(sql, params=()):
    return " | ".join(r[3] for r in p.execute("EXPLAIN QUERY PLAN " + sql, params))

q = "SELECT * FROM pedidos WHERE cliente_id = ?"
assert plan(q, (7,)).startswith("SCAN")                                  # sin índice: recorre las 3000 filas
p.execute("CREATE INDEX ix_cliente ON pedidos(cliente_id)")
assert "SEARCH pedidos USING INDEX ix_cliente" in plan(q, (7,))          # con índice: salta a las filas
assert "USING INTEGER PRIMARY KEY" in plan("SELECT * FROM pedidos WHERE id = ?", (7,))
```

### 5.3 Reglas que los tests del Lab 3 verifican
```python
p.execute("DROP INDEX ix_cliente")                          # (el compuesto lo sustituye)
p.execute("CREATE INDEX ix_ce ON pedidos(cliente_id, estado)")
assert "ix_ce" in plan("SELECT * FROM pedidos WHERE cliente_id = ? AND estado = ?", (7, "x"))
assert "ix_ce" in plan("SELECT * FROM pedidos WHERE cliente_id = ?", (7,))               # prefijo izquierdo: sí
assert plan("SELECT * FROM pedidos WHERE estado = ?", ("x",)).startswith("SCAN")         # solo la 2.ª columna: no sirve

p.execute("CREATE INDEX ix_total ON pedidos(total)")
assert "ix_total" in plan("SELECT * FROM pedidos WHERE total = ?", (50,))
assert plan("SELECT * FROM pedidos WHERE total + 0 = ?", (50,)).startswith("SCAN")       # función sobre la columna: NO sargable
```
1. **Prefijo izquierdo:** un índice `(a, b, c)` sirve para consultas por `a`, por `a,b` y por `a,b,c`, **no** por `b` sola.
2. **Orden de columnas:** primero las de **igualdad**, al final la de **rango**: `(cliente_id, estado, total)` para `cliente_id = ? AND estado = ? AND total > ?`. Las columnas tras la de rango no ayudan a filtrar.
3. **Sargabilidad (*SARG-able*):** una función o cálculo sobre la columna (`total + 0`, `lower(email)`, `fecha::date`) impide usar su índice. Reescribe la condición (`total = ?`) o crea un **índice sobre la expresión** (PostgreSQL: `CREATE INDEX ON t (lower(email))`).
4. **Selectividad:** indexar una columna con 3 valores (`estado`) rara vez ayuda: si el filtro devuelve el 33 % de la tabla, leer secuencialmente es más barato. El optimizador lo sabe (usa estadísticas) y a veces ignorará tu índice **con razón**.
5. **Índice cubriente:** si el índice contiene todas las columnas que la consulta pide, ni siquiera se toca la tabla (*index-only scan*); en PostgreSQL se logra con `INCLUDE`.
6. **Índice parcial** ⚠️: `CREATE INDEX ON pedidos (cliente_id) WHERE estado = 'pendiente'` indexa solo el subconjunto que consultas, y es pequeño y rápido.
7. **`LIKE '%texto'`** (comodín al inicio) no usa un índice B-tree; para búsqueda de texto usa índices de texto completo/trigramas.
8. **Claves foráneas:** PostgreSQL **no** crea automáticamente un índice en la columna hija; sin él, borrar un padre o hacer `JOIN` recorre toda la tabla hija.

### 5.4 Leer `EXPLAIN ANALYZE` (PostgreSQL) ⚠️
```sql
-- ⚠️ PostgreSQL. La salida de abajo es ILUSTRATIVA del formato (los números no son una medición real).
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM pedidos WHERE cliente_id = 7 AND estado = 'pagado';

--  Index Scan using ix_pedidos_cliente_estado on pedidos  (cost=0.43..8.45 rows=1 width=44)
--                                            (actual time=0.021..0.024 rows=3 loops=1)
--    Index Cond: ((cliente_id = 7) AND (estado = 'pagado'::text))
--    Buffers: shared hit=4
--  Planning Time: 0.1 ms   Execution Time: 0.05 ms
```
Qué mirar: (1) **tipo de nodo** (`Seq Scan`, `Index Scan`, `Index Only Scan`, `Bitmap Heap Scan`, `Nested Loop`/`Hash Join`/`Merge Join`); (2) **`rows` estimadas frente a reales**: si difieren en órdenes de magnitud, las estadísticas están viejas (`ANALYZE`); (3) **`Buffers`** (páginas leídas de caché vs disco); (4) el nodo con mayor `actual time`. `EXPLAIN ANALYZE` **ejecuta** la consulta: envuélvelo en una transacción con `ROLLBACK` si es un `UPDATE`/`DELETE`.

### 5.5 El problema N+1
El error de rendimiento más común con ORM: 1 consulta para la lista y **N** más para los detalles.
```python
vistos = []
conn.set_trace_callback(vistos.append)                # registra cada sentencia SQL ejecutada

# N+1: una consulta por cliente
for (cid,) in conn.execute("SELECT id FROM clientes").fetchall():
    conn.execute("SELECT COUNT(*) FROM pedidos WHERE cliente_id = ?", (cid,)).fetchone()
n_mas_1 = len([q for q in vistos if q.startswith("SELECT")])
assert n_mas_1 == 5                                   # 1 + 4 clientes

vistos.clear()
conn.execute("""SELECT c.id, COUNT(p.id) FROM clientes c LEFT JOIN pedidos p ON p.cliente_id = c.id GROUP BY c.id""").fetchall()
assert len([q for q in vistos if q.startswith("SELECT")]) == 1      # la misma información con 1 consulta
conn.set_trace_callback(None)
```
Detección: cuenta consultas en un test de integración (`assert num_consultas <= 3`), o activa el *log* de consultas lentas. Remedios: `JOIN`, carga anticipada (*eager loading*: `selectinload`/`joinedload`), o *dataloader* en GraphQL.

## 6. Transacciones, ACID y aislamiento

### 6.1 ACID
- **Atomicidad:** todo o nada. Si algo falla a mitad, se deshace **todo**.
- **Consistencia:** una transacción lleva la BD de un estado válido a otro válido (las restricciones se cumplen). La "C" depende de que tú declares las restricciones.
- **Aislamiento:** transacciones concurrentes no se ven a medias unas a otras (con distintos grados, §6.3).
- **Durabilidad:** lo confirmado sobrevive a un fallo; se logra con el **WAL** (*write-ahead log*): primero se escribe y se sincroniza el registro de cambios, luego se actualizan las páginas.

```python
c = sqlite3.connect(":memory:")
c.execute("CREATE TABLE cuentas (id INTEGER PRIMARY KEY, saldo INTEGER NOT NULL CHECK (saldo >= 0))")
c.executemany("INSERT INTO cuentas VALUES (?,?)", [(1, 100), (2, 0)])
c.commit()
try:
    with c:                                                       # commit al salir bien; rollback si hay excepción
        c.execute("UPDATE cuentas SET saldo = saldo + 150 WHERE id = 2")
        c.execute("UPDATE cuentas SET saldo = saldo - 150 WHERE id = 1")   # viola CHECK (saldo >= 0)
except sqlite3.IntegrityError:
    pass
assert dict(c.execute("SELECT id, saldo FROM cuentas")) == {1: 100, 2: 0}  # el primer UPDATE también se deshizo
```

### 6.2 Anomalías de concurrencia
| Anomalía | Qué ocurre |
|---|---|
| **Lectura sucia** (*dirty read*) | Lees datos que otra transacción aún no confirmó (y quizá revierta) |
| **Lectura no repetible** | Lees una fila dos veces y cambia entre medias porque otra confirmó |
| **Fantasma** (*phantom*) | Repites una consulta de rango y aparecen/desaparecen filas |
| **Actualización perdida** (*lost update*) | Dos transacciones leen el mismo valor, ambas escriben y una pisa a la otra |
| **Sesgo de escritura** (*write skew*) | Dos transacciones leen datos solapados y escriben **filas distintas**; cada una es válida sola, juntas rompen un invariante |

```python
# Actualización perdida: dos "sesiones" intercaladas a mano.
saldo = 100
lectura_a, lectura_b = saldo, saldo          # A y B leen 100
saldo = lectura_a + 10                       # A escribe 110
saldo = lectura_b + 20                       # B escribe 120: el +10 de A se perdió
assert saldo == 120 != 130

# Arreglo: que la base haga la operación atómicamente (leer-modificar-escribir en una sola sentencia).
c.execute("UPDATE cuentas SET saldo = saldo + 10 WHERE id = 1")
c.execute("UPDATE cuentas SET saldo = saldo + 20 WHERE id = 1")
assert c.execute("SELECT saldo FROM cuentas WHERE id = 1").fetchone()[0] == 130
```

### 6.3 Niveles de aislamiento (semántica de PostgreSQL)
| Nivel | Previene | Notas |
|---|---|---|
| `READ COMMITTED` (por defecto) | Lecturas sucias | Cada **sentencia** ve lo confirmado hasta ese instante; permite lecturas no repetibles y fantasmas |
| `REPEATABLE READ` | + lecturas no repetibles y fantasmas | Toda la transacción ve **una instantánea** (*snapshot*); permite *write skew*; puede abortar con "no se pudo serializar el acceso" |
| `SERIALIZABLE` | Todas las anomalías | Equivale a ejecutar en serie; PostgreSQL usa SSI y puede abortar transacciones: **tu código debe reintentar** |
La norma SQL y otros motores (MySQL/InnoDB, Oracle) **no** coinciden exactamente en lo que significa cada nivel. Lee la documentación de *tu* motor.

### 6.4 MVCC (control de concurrencia multiversión)
En vez de bloquear, el motor guarda **varias versiones** de cada fila, cada una marcada con la transacción que la creó (y la que la borró). Una transacción lee "el mundo tal como estaba en su instantánea". Resultado: **los lectores no bloquean a los escritores ni viceversa**. El precio: las versiones viejas se acumulan y hay que limpiarlas (`VACUUM` en PostgreSQL). El Lab 3 implementa un `MVCCStore` completo: lectura por instantánea, *first-committer-wins*, la demostración de *write skew* y la limpieza.

### 6.5 Bloqueo pesimista y optimista
- **Pesimista:** bloquear la fila antes de modificarla: `SELECT ... FOR UPDATE` ⚠️. Seguro, pero retiene bloqueos y puede causar esperas y *deadlocks*.
- **Optimista:** no bloquear; añade una columna `version` y haz `UPDATE ... WHERE id = ? AND version = ?`; si afectó 0 filas, alguien se adelantó: reintenta. Ideal cuando los conflictos son raros y hay "tiempo de pensar" del usuario (formularios de edición). Es el equivalente en BD del ETag/`If-Match` de HTTP (módulo 3). El Lab 3 lo implementa con `actualizar_con_reintento`.
```sql
-- ⚠️ PostgreSQL, no ejecutado al construir la academia
BEGIN;
SELECT saldo FROM cuentas WHERE id = 1 FOR UPDATE;      -- nadie más modifica esta fila hasta COMMIT
UPDATE cuentas SET saldo = saldo - 100 WHERE id = 1;
COMMIT;
```
- **Deadlocks:** dos transacciones se esperan mutuamente (A bloquea 1 y pide 2; B bloquea 2 y pide 1). El motor detecta el ciclo y aborta una. Prevención: **adquirir los bloqueos siempre en el mismo orden** (p. ej. por `id` ascendente) y mantener las transacciones **cortas** (nunca esperes a un usuario ni llames a una API externa con una transacción abierta).
- **Transferencia correcta (Lab 3):** `BEGIN IMMEDIATE` (o `FOR UPDATE`), comprobar saldo y mover el dinero en la **misma** transacción; todo error → `ROLLBACK`. Con 8 hilos haciendo 60 transferencias cada uno, la suma de saldos debe conservarse.

### 6.6 Conexiones
Abrir una conexión a PostgreSQL cuesta decenas de milisegundos y un proceso del servidor: usa un **pool de conexiones** de tamaño acotado (el tamaño óptimo suele ser pequeño: unas decenas, no miles) y devuelve cada conexión rápido. Un pool agotado es una causa típica de "la API se queda colgada".

## 7. NoSQL y caché

### 7.1 Familias y cuándo elegirlas
| Familia | Modelo | Ejemplos | Encaja con | Trade-off |
|---|---|---|---|---|
| **Clave-valor** | `clave → blob` | Redis, DynamoDB, Memcached | Sesiones, cachés, contadores, colas ligeras | Solo accedes por clave |
| **Documentos** | JSON anidado por entidad | MongoDB, Firestore | Entidades autocontenidas y de forma variable | Joins y transacciones multi-documento costosos |
| **Columnar / ancho** | Familias de columnas | Cassandra, BigQuery | Series temporales, analítica, escritura masiva | Modelado rígido alrededor de las consultas |
| **Grafos** | Nodos y aristas | Neo4j | Recomendaciones, redes, rutas | Nicho; escalado difícil |
| **Relacional** | Tablas + SQL | PostgreSQL, MySQL | **Por defecto** para casi todo | Escalado horizontal de escritura más difícil |

**Criterio:** empieza con **PostgreSQL** (soporta JSON, búsqueda de texto y mucha carga) y añade otro almacén **cuando midas** un problema que el relacional no resuelve (latencia de lectura → Redis; analítica → columnar; carga de escritura gigante con claves de acceso simples → clave-valor distribuido). Cada almacén extra es otra cosa que operar, respaldar y mantener consistente.

**Modelado orientado a consultas:** en NoSQL modelas desde **las consultas** (qué pantallas y endpoints tienes) y aceptas duplicar datos; en relacional modelas desde **las entidades** y dejas que las consultas se resuelvan con joins.

**CAP en una frase:** si hay una **partición de red**, un sistema distribuido debe elegir entre **consistencia** (rechazar peticiones para no mostrar datos desfasados) y **disponibilidad** (responder aunque los datos puedan estar desfasados). PACELC añade: *incluso sin partición* eliges entre latencia y consistencia. Se profundiza en la Fase 5.

### 7.2 Redis: lo que usarás
Almacén en memoria con estructuras: cadenas, hashes, listas, conjuntos, conjuntos ordenados. Cada comando es **atómico**, de ahí su utilidad para contadores y bloqueos.
```text
# ⚠️ comandos de Redis, no ejecutados al construir la academia (el Lab 6 los simula con FakeRedis)
SET sesion:abc "{...}" EX 3600        # con caducidad de 1 hora
GET sesion:abc
INCR rl:ip:1.2.3.4                    # contador atómico → limitador de tasa
EXPIRE rl:ip:1.2.3.4 60
SET lock:job-42 <token> NX EX 30      # lock distribuido simple: solo lo crea si no existe
```

### 7.3 Estrategias de caché
- **Cache-aside (carga perezosa):** la aplicación consulta la caché; si falla, lee de la BD, guarda en la caché y devuelve. La más usada y la más simple. Tras escribir en la BD, **invalida** la clave (o actualízala).
- **Write-through:** cada escritura va a la caché y a la BD a la vez; lecturas siempre calientes, escrituras más lentas.
- **Write-behind:** escribe en la caché y persiste de forma asíncrona; rápido pero con riesgo de pérdida.
- **TTL:** toda entrada debería caducar; un TTL es la red de seguridad contra una invalidación olvidada.
- **Problemas clásicos:** **estampida** (*thundering herd*: una clave caliente caduca y 500 peticiones golpean la BD a la vez → *single-flight*/lock por clave), **penetración** (consultas por claves inexistentes que nunca se cachean → **caché negativa** con TTL corto), **avalancha** (muchas claves caducan a la vez → *jitter* aleatorio en el TTL), **datos desfasados** (acepta cierta obsolescencia o invalida con eventos).
- "Hay solo dos cosas difíciles en informática: invalidar cachés y nombrar cosas." Antes de añadir una caché, **mide**: a menudo un índice correcto o eliminar el N+1 eran la solución.

```python
import time

class CacheAside:
    """Versión mínima: caché con TTL y caché negativa. El Lab 6 añade single-flight y Redis simulado."""
    def __init__(self, ttl, reloj=time.monotonic):
        self.ttl, self.reloj, self.datos, self.cargas = ttl, reloj, {}, 0

    def obtener(self, clave, cargar):
        entrada = self.datos.get(clave)
        if entrada and self.reloj() < entrada[0]:
            return entrada[1]                              # acierto
        self.cargas += 1
        valor = cargar()                                   # fallo: ir a la fuente
        self.datos[clave] = (self.reloj() + self.ttl, valor)   # se guarda incluso None (caché negativa)
        return valor

ahora = [0.0]
cache = CacheAside(ttl=60, reloj=lambda: ahora[0])
assert cache.obtener("u:1", lambda: {"id": 1}) == {"id": 1} and cache.obtener("u:1", lambda: "NO") == {"id": 1}
assert cache.cargas == 1
assert cache.obtener("u:9", lambda: None) is None and cache.obtener("u:9", lambda: "NO") is None
assert cache.cargas == 2                                   # el "no existe" también se cacheó
ahora[0] = 61                                              # avanza el reloj sin dormir
cache.obtener("u:1", lambda: {"id": 1, "v": 2})
assert cache.cargas == 3                                   # caducó y se recargó
```

## 8. Laboratorios de este módulo

### Lab 2 — SQL, normalización y migraciones (`ejercicios/fase_04/lab02_sql.py`)
| Parte | Qué construyes | Idea a dominar |
|---|---|---|
| Consultas | 9 funciones `q_*` que **devuelven SQL**: ventas por país, clientes sin pedidos, VIP, top por categoría, acumulado mensual, subordinados (CTE recursiva), ranking de salarios, último pedido, días desde el pedido anterior | JOIN, `HAVING`, ventanas, recursión, desempate determinista |
| Normalización | `ddl_normalizado()` + `sql_migracion_datos()` | 3FN, restricciones, `INSERT ... SELECT ... GROUP BY`, conservar totales |
| Migraciones | `version_actual`, `aplicar_migraciones` | Orden, idempotencia, atomicidad, rollback, versiones duplicadas |

**Cómo abordarlo:** abre `sqlite3` y prueba cada consulta a mano con el dataset del §1.2 **antes** de dejarla en el archivo. Los tests comparan tu SQL con un cálculo en Python sobre 3 bases aleatorias: si coincide en las tres, es correcto por construcción. Lee el mensaje de error: muestra la consulta y la diferencia.

### Lab 3 — Internos de BD (`ejercicios/fase_04/lab03_bd_internos.py`)
| Parte | Qué construyes | Idea a dominar |
|---|---|---|
| MVCC | `MVCCStore`, `Transaccion` (`get/put/delete/commit/rollback`), `limpiar` | Instantáneas, *first-committer-wins*, *write skew*, VACUUM |
| Transacciones SQL | `transferir`, `actualizar_optimista`, `actualizar_con_reintento` | Atomicidad, `BEGIN IMMEDIATE`, concurrencia con hilos, bloqueo optimista |
| Índices | `plan_usa_indice`, `sugerir_indice` | `SEARCH` frente a `SCAN`, prefijo izquierdo, igualdad antes que rango, sargabilidad |
| Árbol B | `NodoB`, `ArbolB` (`insertar`, `buscar`, `items`, `rango`, `altura`, `validar`) | División preventiva, invariantes, altura O(log_t n) |

**Cómo abordarlo:** (1) el árbol B primero con `t = 2` y dibuja el árbol en papel tras cada inserción; `validar()` te dice qué invariante rompiste; (2) MVCC: implementa `get` con búsqueda binaria sobre los `ts`; (3) las pruebas con hilos se **repiten** en tu máquina varias veces: si fallan solo a veces, tienes una condición de carrera, no mala suerte.

## 9. Errores comunes vs. criterio de ingeniero
| Error común | Criterio de ingeniero |
|---|---|
| `SELECT *` en código de producción | Pide solo las columnas que usas; un cambio de esquema no debe romper tu consulta |
| Filtrar en la aplicación lo que debió filtrar la BD | `WHERE`/`LIMIT` en SQL; trae solo lo necesario |
| `NOT IN (subconsulta)` con posibles `NULL` | `NOT EXISTS` o `LEFT JOIN ... IS NULL` |
| `COUNT(*)` tras un `JOIN` uno-a-muchos | `COUNT(DISTINCT id)` o agrega antes de unir |
| Crear índices "por si acaso" en todo | Mide con `EXPLAIN`; cada índice cuesta escrituras y espacio |
| `WHERE lower(email) = ?` sobre columna indexada | Índice sobre la expresión o normaliza al guardar |
| Paginar con `OFFSET 100000` | Paginación por cursor (`WHERE id > ? ORDER BY id LIMIT ?`) |
| Transacción abierta mientras esperas a un usuario o una API | Transacciones cortas; la E/S externa va fuera |
| Leer-modificar-escribir en la aplicación | `UPDATE ... SET x = x + ?` atómico o bloqueo optimista |
| Migración que se ejecuta "a mano" en producción | Migraciones versionadas, atómicas y probadas con datos reales |
| Guardar dinero en `FLOAT` | Enteros en centavos o `NUMERIC` |
| Ignorar el `NULL` en las comparaciones | Piensa en tres valores; decláralos `NOT NULL` cuando no tenga sentido que falten |
| Cachear antes de medir | Primero índice y N+1; luego caché con TTL e invalidación definida |
| Cachear sin pensar en la estampida o en la clave inexistente | Single-flight, caché negativa, *jitter* |

## 10. Ejercicios guiados
1. En `pgexercises.com` (o con tu dataset) resuelve 15 ejercicios de agregaciones y `JOIN`; para cada uno escribe primero el orden lógico (FROM → ... → LIMIT) de tu consulta.
2. Con el dataset del §1.2 escribe: (a) clientes que compraron **todos** los productos de una lista (división relacional con `GROUP BY ... HAVING COUNT(DISTINCT ...)`); (b) el segundo pedido más caro de cada cliente (`ROW_NUMBER`); (c) la media móvil de 3 meses de las ventas.
3. Añade un ciclo al organigrama (A jefe de B y B de A) y comprueba que tu CTE recursiva se queda en bucle; corrígela limitando el nivel o detectando el ciclo.
4. Toma una tabla con la dirección repetida en cada fila de pedido y normalízala hasta 3FN con una migración que **verifique** conteos y totales antes y después.
5. Crea una tabla con 200 000 filas; mide el tiempo de una consulta con y sin índice; muestra el plan en cada caso. Prueba un índice compuesto en el orden incorrecto y explica por qué no se usa.
6. Provoca un **N+1** con un ORM (o a mano) y mídelo con el contador de consultas; arréglalo con un `JOIN` y escribe el test que impide que vuelva.
7. Dibuja la línea de tiempo de dos transacciones que producen *write skew* en una reserva de "al menos un médico de guardia" y propón tres formas de evitarlo (serializable, `FOR UPDATE` sobre un registro agregador, restricción en la BD).
8. Implementa el bloqueo optimista en un endpoint de edición y escribe el test de dos "usuarios" que editan a la vez; devuelve `409 Conflict` con un mensaje útil.
9. Escribe una migración *expand/contract* para dividir `nombre` en `nombre` y `apellido` en una tabla con filas existentes, en 4 migraciones, y razona qué versión del código convive con cuál.
10. Implementa una caché *cache-aside* con TTL y *jitter* y añade una prueba de estampida con 20 hilos que garantice una sola carga por clave (compara con tu solución del Lab 6).
11. (Reto) Añade al `ArbolB` la operación `eliminar` (casos: hoja, nodo interno con predecesor/sucesor, fusión y redistribución) y verifica los invariantes con una prueba aleatoria contra un `dict`.

## 11. Preguntas de entrevista técnica
1. Diferencia entre `WHERE` y `HAVING`. ¿En qué orden se evalúa una consulta SQL?
2. `INNER`, `LEFT`, `FULL` y `CROSS JOIN`. ¿Cómo encuentras filas sin pareja?
3. ¿Qué hace una función de ventana y en qué se diferencia de `GROUP BY`? `RANK` frente a `DENSE_RANK` frente a `ROW_NUMBER`.
4. ¿Qué es una CTE recursiva? ¿Cómo evitas un bucle infinito?
5. Explica 1FN, 2FN y 3FN con un ejemplo. ¿Cuándo desnormalizarías?
6. ¿Cómo funciona un índice B-tree? ¿Por qué lo usan las BD y no una tabla hash? ¿Qué es un índice compuesto y el prefijo izquierdo?
7. Una consulta tarda 8 s: ¿cómo la diagnosticas? (plan, estadísticas, índices, N+1, bloqueos, tamaño del resultado)
8. ¿Qué es ACID? Explica cada letra con un ejemplo bancario.
9. Describe los niveles de aislamiento y las anomalías que previene cada uno. ¿Qué es *write skew*?
10. ¿Qué es MVCC y qué ventaja y coste tiene? ¿Qué hace `VACUUM`?
11. Bloqueo optimista frente a pesimista: ¿cuándo cada uno? ¿Cómo detectas y evitas un *deadlock*?
12. ¿Qué es el problema N+1 y cómo lo detectas y lo resuelves?
13. Estrategias de caché: *cache-aside*, *write-through*, *write-behind*. ¿Qué es una estampida y cómo la evitas?
14. ¿Cuándo usarías MongoDB/Redis/Cassandra en vez de PostgreSQL? ¿Qué dice el teorema CAP?
15. ¿Cómo harías una migración que añade una columna `NOT NULL` a una tabla de 500 millones de filas sin detener el servicio?

## 12. Cierre del módulo
Termina cuando: (1) los **Labs 2 y 3** pasan sus 78 tests, (2) puedes resolver a mano "top-N por grupo", "acumulado" y "jerarquía" y leer un plan de ejecución diciendo si usa el índice, (3) puedes dibujar una anomalía de concurrencia y la defensa correspondiente, y (4) tienes una opinión argumentada sobre cuándo **no** añadir una caché ni una base NoSQL. Registra en el Cuaderno Técnico una consulta lenta que mejoraste, con el plan antes y después.

**Anterior:** [modulo_01.md](modulo_01.md) · **Siguiente:** [modulo_03.md](modulo_03.md) — APIs REST/GraphQL, autenticación y seguridad.

**Fase:** [README_FASE.md](README_FASE.md)
