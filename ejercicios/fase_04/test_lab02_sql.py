import random
import sqlite3
import unittest
from collections import defaultdict
from datetime import date

import lab02_sql as L

ESQUEMA = """
CREATE TABLE clientes (id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, pais TEXT NOT NULL);
CREATE TABLE productos (id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, categoria TEXT NOT NULL, precio INTEGER NOT NULL);
CREATE TABLE pedidos (id INTEGER PRIMARY KEY, cliente_id INTEGER NOT NULL REFERENCES clientes(id),
                      fecha TEXT NOT NULL, estado TEXT NOT NULL);
CREATE TABLE items (pedido_id INTEGER NOT NULL REFERENCES pedidos(id), producto_id INTEGER NOT NULL REFERENCES productos(id),
                    cantidad INTEGER NOT NULL, precio_unit INTEGER NOT NULL);
CREATE TABLE empleados (id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, jefe_id INTEGER REFERENCES empleados(id),
                        depto TEXT NOT NULL, salario INTEGER NOT NULL);
"""


def base_aleatoria(semilla, n_clientes=25, n_pedidos=120):
    rnd = random.Random(semilla)
    conn = sqlite3.connect(":memory:")
    conn.executescript(ESQUEMA)
    paises = ["CO", "MX", "AR", "ES", "CL"]
    conn.executemany("INSERT INTO clientes VALUES (?,?,?)",
                     [(i, f"cli{i:02d}", rnd.choice(paises)) for i in range(1, n_clientes + 1)])
    cats = ["libros", "ropa", "hogar"]
    conn.executemany("INSERT INTO productos VALUES (?,?,?,?)",
                     [(i, f"prod{i:02d}", rnd.choice(cats), rnd.randint(5, 90) * 100) for i in range(1, 16)])
    for pid in range(1, n_pedidos + 1):
        cli = rnd.randint(1, n_clientes - 4)          # los últimos 4 clientes nunca compran
        f = date(2024, rnd.randint(1, 6), rnd.randint(1, 28)).isoformat()
        conn.execute("INSERT INTO pedidos VALUES (?,?,?,?)",
                     (pid, cli, f, rnd.choice(["pagado", "pagado", "pagado", "pendiente", "cancelado"])))
        for prod in rnd.sample(range(1, 16), rnd.randint(1, 4)):
            precio = conn.execute("SELECT precio FROM productos WHERE id=?", (prod,)).fetchone()[0]
            conn.execute("INSERT INTO items VALUES (?,?,?,?)", (pid, prod, rnd.randint(1, 5), precio))
    # empleados: árbol de 3 niveles
    emp = [(1, "Dir", None, "dir", 9000), (2, "A", 1, "ing", 5000), (3, "B", 1, "ing", 5000),
           (4, "C", 2, "ing", 4000), (5, "D", 2, "ing", 3500), (6, "E", 3, "ven", 3000),
           (7, "F", 4, "ing", 2500), (8, "G", 6, "ven", 3000), (9, "H", 6, "ven", 2800),
           (10, "I", 3, "ven", 2000), (11, "J", 8, "ven", 1500)]
    conn.executemany("INSERT INTO empleados VALUES (?,?,?,?,?)", emp)
    return conn


def datos(conn):
    """Carga todo a Python para calcular los resultados esperados con bucles."""
    c = {r[0]: r for r in conn.execute("SELECT * FROM clientes")}
    pr = {r[0]: r for r in conn.execute("SELECT * FROM productos")}
    pe = {r[0]: r for r in conn.execute("SELECT * FROM pedidos")}
    its = list(conn.execute("SELECT * FROM items"))
    return c, pr, pe, its


class TestConsultas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bases = [base_aleatoria(s) for s in (1, 2, 3)]

    @classmethod
    def tearDownClass(cls):
        for b in cls.bases:
            b.close()

    def correr(self, conn, sql, params=()):
        return [tuple(r) for r in conn.execute(sql, params)]

    def columnas(self, conn, sql, params=()):
        return [d[0] for d in conn.execute(sql, params).description]

    def test_ventas_por_pais(self):
        for conn in self.bases:
            c, pr, pe, its = datos(conn)
            tot = defaultdict(int)
            for pid, _, cant, pu in its:
                if pe[pid][3] == "pagado":
                    tot[c[pe[pid][1]][2]] += cant * pu
            esperado = sorted(tot.items(), key=lambda kv: (-kv[1], kv[0]))
            self.assertEqual(self.correr(conn, L.q_ventas_por_pais()), esperado)
            self.assertEqual(self.columnas(conn, L.q_ventas_por_pais()), ["pais", "total"])

    def test_clientes_sin_pedidos(self):
        for conn in self.bases:
            c, pr, pe, its = datos(conn)
            con = {p[1] for p in pe.values()}
            esperado = sorted((v[1],) for k, v in c.items() if k not in con)
            self.assertTrue(esperado)
            self.assertEqual(self.correr(conn, L.q_clientes_sin_pedidos()), esperado)
            self.assertEqual(self.columnas(conn, L.q_clientes_sin_pedidos()), ["nombre"])

    def test_clientes_vip(self):
        for conn in self.bases:
            c, pr, pe, its = datos(conn)
            gasto, peds = defaultdict(int), defaultdict(set)
            for pid, _, cant, pu in its:
                if pe[pid][3] == "pagado":
                    cli = pe[pid][1]
                    gasto[cli] += cant * pu
                    peds[cli].add(pid)
            for min_p, min_g in ((1, 0), (3, 20000), (5, 50000), (100, 0)):
                esperado = sorted(((c[k][1], len(peds[k]), gasto[k]) for k in gasto
                                   if len(peds[k]) >= min_p and gasto[k] >= min_g),
                                  key=lambda r: (-r[2], r[1 - 1]))
                self.assertEqual(self.correr(conn, L.q_clientes_vip(), (min_p, min_g)), esperado, (min_p, min_g))
            self.assertEqual(self.columnas(conn, L.q_clientes_vip(), (1, 0)), ["nombre", "pedidos", "gasto"])

    def test_top_producto_por_categoria(self):
        for conn in self.bases:
            c, pr, pe, its = datos(conn)
            uds = defaultdict(int)
            for pid, prod, cant, pu in its:
                if pe[pid][3] == "pagado":
                    uds[prod] += cant
            mejor = {}
            for prod, u in uds.items():
                cat, nom = pr[prod][2], pr[prod][1]
                if cat not in mejor or (-u, nom) < (-mejor[cat][2], mejor[cat][1]):
                    mejor[cat] = (cat, nom, u)
            esperado = sorted(mejor.values())
            self.assertEqual(self.correr(conn, L.q_top_producto_por_categoria()), esperado)
            self.assertEqual(self.columnas(conn, L.q_top_producto_por_categoria()),
                             ["categoria", "producto", "unidades"])

    def test_acumulado_mensual(self):
        for conn in self.bases:
            c, pr, pe, its = datos(conn)
            m = defaultdict(int)
            for pid, _, cant, pu in its:
                if pe[pid][3] == "pagado":
                    m[pe[pid][2][:7]] += cant * pu
            esperado, acc = [], 0
            for mes in sorted(m):
                acc += m[mes]
                esperado.append((mes, m[mes], acc))
            self.assertEqual(self.correr(conn, L.q_acumulado_mensual()), esperado)
            self.assertEqual(self.columnas(conn, L.q_acumulado_mensual()), ["mes", "ventas", "acumulado"])

    def test_subordinados(self):
        conn = self.bases[0]
        self.assertEqual(self.correr(conn, L.q_subordinados(), (1,)), [
            (2, "A", 1), (3, "B", 1), (4, "C", 2), (5, "D", 2), (6, "E", 2), (10, "I", 2),
            (7, "F", 3), (8, "G", 3), (9, "H", 3), (11, "J", 4)])
        self.assertEqual(self.correr(conn, L.q_subordinados(), (3,)),
                         [(6, "E", 1), (10, "I", 1), (8, "G", 2), (9, "H", 2), (11, "J", 3)])
        self.assertEqual(self.correr(conn, L.q_subordinados(), (11,)), [])
        self.assertEqual(self.correr(conn, L.q_subordinados(), (999,)), [])
        self.assertEqual(self.columnas(conn, L.q_subordinados(), (1,)), ["id", "nombre", "nivel"])

    def test_subordinados_cadena_larga(self):
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        conn.executescript(ESQUEMA)
        conn.executemany("INSERT INTO empleados VALUES (?,?,?,?,?)",
                         [(i, f"e{i}", i - 1 if i > 1 else None, "x", 1) for i in range(1, 2001)])
        filas = self.correr(conn, L.q_subordinados(), (1,))
        self.assertEqual(len(filas), 1999)
        self.assertEqual(filas[-1], (2000, "e2000", 1999))

    def test_ranking_salarios(self):
        conn = self.bases[0]
        self.assertEqual(self.correr(conn, L.q_ranking_salarios()), [
            ("dir", "Dir", 9000, 1),
            ("ing", "A", 5000, 1), ("ing", "B", 5000, 1), ("ing", "C", 4000, 2),
            ("ven", "E", 3000, 1), ("ven", "G", 3000, 1), ("ven", "H", 2800, 2)])
        self.assertEqual(self.columnas(conn, L.q_ranking_salarios()), ["depto", "nombre", "salario", "posicion"])

    def test_ultimo_pedido_por_cliente(self):
        for conn in self.bases:
            c, pr, pe, its = datos(conn)
            mejor = {}
            for pid, (_, cli, f, _) in pe.items():
                if cli not in mejor or (f, pid) > (mejor[cli][1], mejor[cli][0]):
                    mejor[cli] = (pid, f)
            esperado = sorted((c[cli][1], pid, f) for cli, (pid, f) in mejor.items())
            self.assertEqual(self.correr(conn, L.q_ultimo_pedido_por_cliente()), esperado)
            self.assertEqual(self.columnas(conn, L.q_ultimo_pedido_por_cliente()), ["cliente", "pedido_id", "fecha"])

    def test_dias_desde_pedido_anterior(self):
        for conn in self.bases:
            c, pr, pe, its = datos(conn)
            por_cli = defaultdict(list)
            for pid, (_, cli, f, _) in pe.items():
                por_cli[cli].append((f, pid))
            esperado = []
            for cli in sorted(por_cli):
                prev = None
                for f, pid in sorted(por_cli[cli]):
                    dias = None if prev is None else (date.fromisoformat(f) - date.fromisoformat(prev)).days
                    esperado.append((cli, pid, dias))
                    prev = f
            self.assertEqual(self.correr(conn, L.q_dias_desde_pedido_anterior()), esperado)
            self.assertEqual(self.columnas(conn, L.q_dias_desde_pedido_anterior()), ["cliente_id", "pedido_id", "dias"])

    def test_las_consultas_son_de_solo_lectura(self):
        for f in (L.q_ventas_por_pais, L.q_clientes_sin_pedidos, L.q_top_producto_por_categoria,
                  L.q_acumulado_mensual, L.q_ranking_salarios, L.q_ultimo_pedido_por_cliente,
                  L.q_dias_desde_pedido_anterior):
            sql = f().strip().upper()
            self.assertTrue(sql.startswith(("SELECT", "WITH")), f.__name__)
            self.assertNotIn(";", sql.rstrip("; \n"), f.__name__)


FLAT = """
CREATE TABLE pedidos_planos (pedido_id INTEGER, cliente_email TEXT, cliente_nombre TEXT, sku TEXT,
                             producto_nombre TEXT, precio_cents INTEGER, cantidad INTEGER, fecha TEXT);
"""


def base_plana():
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(FLAT)
    filas = [
        (1, "ana@x.com", "Ana", "A1", "Lápiz", 150, 2, "2024-01-05"),
        (1, "ana@x.com", "Ana", "B2", "Cuaderno", 900, 1, "2024-01-05"),
        (2, "ana@x.com", "Ana", "A1", "Lápiz", 150, 10, "2024-02-10"),
        (3, "bob@x.com", "Bob", "B2", "Cuaderno", 900, 3, "2024-02-11"),
        (4, "cy@x.com", "Cy", "C3", "Regla", 300, 1, "2024-03-01"),
        (4, "cy@x.com", "Cy", "A1", "Lápiz", 150, 5, "2024-03-01"),
    ]
    conn.executemany("INSERT INTO pedidos_planos VALUES (?,?,?,?,?,?,?,?)", filas)
    return conn, filas


class TestNormalizacion(unittest.TestCase):
    def setUp(self):
        self.conn, self.filas = base_plana()
        self.addCleanup(self.conn.close)
        self.conn.executescript(L.ddl_normalizado())
        self.conn.executescript(L.sql_migracion_datos())
        self.conn.commit()

    def test_tablas_y_columnas(self):
        esperadas = {"cliente": ["id", "email", "nombre"], "producto": ["sku", "nombre", "precio_cents"],
                     "pedido": ["id", "cliente_id", "fecha"],
                     "linea": ["pedido_id", "sku", "cantidad", "precio_cents"]}
        for t, cols in esperadas.items():
            self.assertEqual([r[1] for r in self.conn.execute(f"PRAGMA table_info({t})")], cols, t)

    def test_claves_foraneas_declaradas(self):
        def fks(t):
            return {(r[2], r[3], r[4]) for r in self.conn.execute(f"PRAGMA foreign_key_list({t})")}
        self.assertEqual(fks("pedido"), {("cliente", "cliente_id", "id")})
        self.assertEqual(fks("linea"), {("pedido", "pedido_id", "id"), ("producto", "sku", "sku")})

    def test_claves_primarias(self):
        pk = lambda t: [r[1] for r in sorted(self.conn.execute(f"PRAGMA table_info({t})"), key=lambda r: r[5]) if r[5]]  # noqa: E731
        self.assertEqual(pk("cliente"), ["id"])
        self.assertEqual(pk("producto"), ["sku"])
        self.assertEqual(pk("linea"), ["pedido_id", "sku"])

    def test_datos_sin_duplicados(self):
        q = lambda s: self.conn.execute(s).fetchone()[0]    # noqa: E731
        self.assertEqual(q("SELECT COUNT(*) FROM cliente"), 3)
        self.assertEqual(q("SELECT COUNT(*) FROM producto"), 3)
        self.assertEqual(q("SELECT COUNT(*) FROM pedido"), 4)
        self.assertEqual(q("SELECT COUNT(*) FROM linea"), 6)

    def test_integridad_referencial(self):
        self.assertEqual(self.conn.execute("PRAGMA foreign_key_check").fetchall(), [])
        pedidos = {r[0]: r[1] for r in self.conn.execute(
            "SELECT p.id, c.email FROM pedido p JOIN cliente c ON c.id = p.cliente_id")}
        self.assertEqual(pedidos, {1: "ana@x.com", 2: "ana@x.com", 3: "bob@x.com", 4: "cy@x.com"})

    def test_totales_se_conservan(self):
        original = defaultdict(int)
        for pid, _, _, _, _, precio, cant, _ in self.filas:
            original[pid] += precio * cant
        nuevo = dict(self.conn.execute("SELECT pedido_id, SUM(cantidad * precio_cents) FROM linea GROUP BY pedido_id"))
        self.assertEqual(nuevo, dict(original))

    def test_restricciones_activas(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO cliente (email, nombre) VALUES ('ana@x.com', 'Otra')")
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO linea VALUES (1, 'C3', 0, 100)")           # cantidad > 0
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO producto VALUES ('Z', 'x', -1)")           # precio >= 0
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO pedido VALUES (99, 12345, '2024-01-01')")  # FK con foreign_keys=ON
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO linea VALUES (1, 'A1', 1, 100)")           # PK compuesta duplicada

    def test_email_sin_nombre_no_permitido(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO cliente (email, nombre) VALUES ('z@x.com', NULL)")


MIG = [
    (1, "CREATE TABLE usuarios (id INTEGER PRIMARY KEY, email TEXT NOT NULL);"),
    (2, "ALTER TABLE usuarios ADD COLUMN nombre TEXT; CREATE INDEX ix_email ON usuarios(email);"),
    (3, "INSERT INTO usuarios (email, nombre) VALUES ('a@x.com', 'A');"),
]


class TestMigraciones(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_base_nueva(self):
        self.assertEqual(L.version_actual(self.conn), 0)

    def test_aplica_en_orden_aunque_vengan_desordenadas(self):
        self.assertEqual(L.aplicar_migraciones(self.conn, [MIG[2], MIG[0], MIG[1]]), [1, 2, 3])
        self.assertEqual(L.version_actual(self.conn), 3)
        self.assertEqual(self.conn.execute("SELECT email, nombre FROM usuarios").fetchall(), [("a@x.com", "A")])

    def test_idempotente_y_solo_pendientes(self):
        self.assertEqual(L.aplicar_migraciones(self.conn, MIG[:2]), [1, 2])
        self.assertEqual(L.aplicar_migraciones(self.conn, MIG[:2]), [])
        self.assertEqual(L.aplicar_migraciones(self.conn, MIG), [3])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0], 1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM schema_version").fetchone()[0], 3)

    def test_migracion_fallida_es_atomica(self):
        malas = MIG[:1] + [(2, "CREATE TABLE a (x INTEGER); INSERT INTO tabla_que_no_existe VALUES (1);")]
        with self.assertRaises(sqlite3.Error):
            L.aplicar_migraciones(self.conn, malas)
        self.assertEqual(L.version_actual(self.conn), 1)                       # la 1 sí quedó
        tablas = {r[0] for r in self.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertIn("usuarios", tablas)
        self.assertNotIn("a", tablas)                                          # la 2 no dejó rastro
        self.assertFalse(self.conn.in_transaction)
        # corregida la migración 2, se puede continuar
        self.assertEqual(L.aplicar_migraciones(self.conn, MIG), [2, 3])

    def test_versiones_duplicadas(self):
        with self.assertRaises(ValueError):
            L.aplicar_migraciones(self.conn, [(1, "SELECT 1;"), (1, "SELECT 2;")])
        self.assertEqual(L.version_actual(self.conn), 0)

    def test_huecos_de_version(self):
        self.assertEqual(L.aplicar_migraciones(self.conn, [(10, "CREATE TABLE a(x);"), (5, "CREATE TABLE b(x);")]), [5, 10])
        self.assertEqual(L.version_actual(self.conn), 10)
        self.assertEqual(L.aplicar_migraciones(self.conn, [(7, "CREATE TABLE c(x);")]), [])

    def test_lista_vacia(self):
        self.assertEqual(L.aplicar_migraciones(self.conn, []), [])
        self.assertEqual(L.version_actual(self.conn), 0)


if __name__ == "__main__":
    unittest.main()
