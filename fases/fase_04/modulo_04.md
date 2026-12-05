# Módulo 4 — Frontend moderno y Proyecto SaaS Full-Stack en producción

**Semanas 14–18 (+ 2 de colchón) · Referentes:** *Full Stack Open* (partes 0–2, 5, 7 y 9), MDN Web Docs, *TypeScript Handbook*, documentación de React y de Next.js, web.dev (Core Web Vitals y accesibilidad), WCAG 2.2, *The Twelve-Factor App*, *Stripe Docs* (webhooks e idempotencia, como referencia de diseño), documentación de PostgreSQL (*row-level security*).
**Laboratorio asociado:** `lab06_saas.py` (74 tests) · **Proyecto de la fase:** Plataforma SaaS Full-Stack.
**Temas del campus:** *Frontend moderno: TypeScript, componentes y accesibilidad* · *Proyecto SaaS Full-Stack en producción (hito empleable)*.

> **Idea central:** un producto no es una suma de tecnologías sino un **sistema que debe seguir funcionando cuando el usuario hace lo inesperado, el proveedor de pagos repite un evento o un cliente intenta ver datos de otro**. Este módulo junta todo lo anterior: el frontend es la parte que ve el usuario, y el SaaS es la prueba de que sabes **entregar**.

> **Honestidad sobre lo verificado.** El entorno donde se construyó esta academia solo tenía **Python y SQLite**: **no había Node, TypeScript, React, Playwright, Docker ni PostgreSQL**. Por eso: (1) los bloques `python` de este módulo (accesibilidad, reparto de dinero, webhooks, máquina de estados, multi-tenancy con SQLite) **sí se ejecutaron** y sus `assert` pasan; (2) los fragmentos marcados con ⚠️ (**TypeScript, React, Playwright, YAML de CI, Docker Compose, Caddy, PostgreSQL**) son material de estudio **no ejecutado ni compilado**; escribí su sintaxis con cuidado, pero **tú debes ejecutarlos**, y si algo falla, es parte del aprendizaje: lee el error, consulta la documentación oficial y corrige. Las versiones de las bibliotecas cambian: usa la documentación vigente.

## 1. Cómo funciona el navegador (lo mínimo que necesitas)
- **Pipeline de renderizado:** HTML → **DOM**; CSS → **CSSOM**; ambos → *render tree* → **layout** (tamaños y posiciones) → **paint** → **composite** (capas en la GPU). Cambiar una propiedad que fuerza *layout* (`width`, `top`) es más caro que una que solo compone (`transform`, `opacity`).
- **Un solo hilo principal:** JavaScript, estilos, *layout* y eventos comparten el mismo hilo. Una tarea larga (> 50 ms) **congela la interfaz**. El **bucle de eventos** (*event loop*) ejecuta una tarea, luego vacía las microtareas (promesas), luego renderiza si toca. De ahí `async/await`, `requestAnimationFrame`, *Web Workers* y la regla "no bloquees el hilo principal".
- **Red:** el navegador consulta DNS, abre TCP+TLS (módulo 4 de la Fase 3), envía HTTP y **cachea** según `Cache-Control`/`ETag`. Los archivos de tu *bundle* con *hash* en el nombre (`app.3f9c.js`) se cachean "para siempre".
- **Seguridad:** *same-origin policy* (un origen = esquema+host+puerto; una página no lee respuestas de otro origen salvo que **CORS** lo permita; CORS protege al **usuario**, no a tu servidor), cookies con `SameSite`, CSP.

## 2. HTML semántico y accesibilidad (a11y)
La accesibilidad **no es opcional** (ley en muchos países, ~15 % de la población tiene alguna discapacidad, y mejora el SEO y el uso con una sola mano). Se construye desde el HTML correcto, no con parches:
- Usa el elemento que **significa** lo que es: `<button>` (no `<div onclick>`), `<a href>` para navegar, `<nav>`, `<main>`, `<header>`, `<h1>…<h6>` en orden, `<label for>` para cada campo, `<ul>/<li>` para listas, `<table>` con `<th scope>`. Un `<button>` gratis te da foco, teclado (Enter/Espacio) y rol para lectores de pantalla.
- **Teclado:** todo lo accionable debe alcanzarse con `Tab`, tener un **foco visible** (`:focus-visible`, nunca `outline: none` sin sustituto) y no atrapar el foco (excepto en modales, que además lo devuelven al cerrar).
- **Texto alternativo:** `alt` descriptivo en imágenes informativas, `alt=""` en las decorativas.
- **Formularios:** `<label>` asociado, mensajes de error **cerca del campo** y vinculados con `aria-describedby`, `aria-invalid="true"`, y no dependas **solo del color** para indicar un error.
- **ARIA** (*Accessible Rich Internet Applications*): primera regla: **no uses ARIA si hay un elemento HTML nativo**. Úsalo para lo que HTML no tiene (`aria-live="polite"` para anunciar un mensaje dinámico, `aria-expanded` en un desplegable, `role="dialog"`+`aria-modal`).
- **Contraste (WCAG 2.2 AA):** texto normal ≥ **4,5:1**; texto grande (≥ 24 px o 19 px en negrita) y componentes de interfaz ≥ **3:1**. Se calcula a partir de la luminancia relativa:
```python
def luminancia(color_hex):
    r, g, b = (int(color_hex[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lineal = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lineal(r) + 0.7152 * lineal(g) + 0.0722 * lineal(b)

def contraste(a, b):
    mayor, menor = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (mayor + 0.05) / (menor + 0.05)

assert round(contraste("#000000", "#ffffff"), 1) == 21.0               # el máximo posible
assert contraste("#767676", "#ffffff") >= 4.5 > contraste("#777777", "#ffffff")   # el gris más claro que aún cumple AA sobre blanco
```
- **Cómo probar:** (1) recorre toda tu app **solo con el teclado**; (2) usa un lector de pantalla (NVDA en Windows, VoiceOver en Mac) 10 minutos; (3) auditorías automáticas (Lighthouse, axe DevTools) ⚠️ detectan ~30–40 % de los problemas: no reemplazan los pasos 1–2; (4) amplía el texto al 200 % y revisa que nada se rompa.

## 3. TypeScript ⚠️
TypeScript añade **tipos estáticos** a JavaScript: detecta errores *antes* de ejecutar, documenta el código y habilita el autocompletado. Se compila a JavaScript (los tipos desaparecen). Activa siempre `"strict": true` en `tsconfig.json`.

```ts
// ⚠️ TypeScript: no compilado al construir la academia
// 1) Uniones discriminadas: el estado de una petición NO puede estar "cargando y con datos y con error" a la vez.
type Estado<T> =
  | { tipo: "cargando" }
  | { tipo: "error"; mensaje: string }
  | { tipo: "ok"; datos: T };

function mostrar<T>(e: Estado<T>): string {
  switch (e.tipo) {
    case "cargando": return "Cargando…";
    case "error":    return `Error: ${e.mensaje}`;       // aquí TS sabe que existe e.mensaje
    case "ok":       return `Listo (${JSON.stringify(e.datos)})`;
  }                                                      // si olvidas un caso, el compilador avisa (exhaustividad)
}

// 2) El tipo de lo que devuelve la red es lo que TÚ DECLARAS, no lo que llega: valida en la frontera.
interface Tarea { id: number; titulo: string; hecha: boolean }

function esTarea(x: unknown): x is Tarea {               // "type guard": comprobación en tiempo de ejecución
  return typeof x === "object" && x !== null
    && typeof (x as Tarea).id === "number"
    && typeof (x as Tarea).titulo === "string"
    && typeof (x as Tarea).hecha === "boolean";
}

async function cargarTareas(): Promise<Tarea[]> {
  const r = await fetch("/api/tareas");
  if (!r.ok) throw new Error(`HTTP ${r.status}`);        // fetch NO lanza por un 404/500: hay que comprobarlo
  const json: unknown = await r.json();                  // `unknown` obliga a validar antes de usar (a diferencia de `any`)
  if (!Array.isArray(json) || !json.every(esTarea)) throw new Error("respuesta inesperada");
  return json;
}
```
Conceptos que debes dominar: tipos primitivos, `interface` frente a `type`, uniones e intersecciones, **genéricos** (`Array<T>`, funciones `<T>`), **narrowing** (`typeof`, `in`, discriminantes), `unknown` frente a `any` (evita `any`), `readonly`, `Partial/Pick/Omit/Record`, `null`/`undefined` con `strictNullChecks`, y la diferencia clave: **los tipos no existen en tiempo de ejecución**, así que los datos externos (API, `localStorage`, formularios) se validan con código (o con una biblioteca de esquemas como Zod) y de ahí **derivas** el tipo.

## 4. Componentes y estado con React ⚠️
React construye la interfaz como una **función del estado**: `UI = f(estado)`. Cuando el estado cambia, React vuelve a ejecutar tus componentes y actualiza solo lo que cambió en el DOM.

```tsx
// ⚠️ React + TypeScript: no compilado al construir la academia
import { useEffect, useState, type FormEvent } from "react";

interface Tarea { id: number; titulo: string; hecha: boolean }

export function ListaTareas() {
  const [tareas, setTareas] = useState<Tarea[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [titulo, setTitulo] = useState("");

  useEffect(() => {
    const ctrl = new AbortController();                       // cancelar si el componente se desmonta
    fetch("/api/tareas", { signal: ctrl.signal })
      .then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then((datos: Tarea[]) => setTareas(datos))
      .catch((e) => { if (e.name !== "AbortError") setError(String(e.message)); })
      .finally(() => setCargando(false));
    return () => ctrl.abort();                                // limpieza del efecto
  }, []);                                                      // [] = solo al montar

  async function agregar(e: FormEvent) {
    e.preventDefault();
    const r = await fetch("/api/tareas", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Idempotency-Key": crypto.randomUUID() },
      body: JSON.stringify({ titulo }),
    });
    if (!r.ok) { setError("No se pudo guardar la tarea"); return; }
    const nueva: Tarea = await r.json();
    setTareas((ts) => [...ts, nueva]);                       // nunca mutar: se crea un arreglo nuevo
    setTitulo("");
  }

  if (cargando) return <p role="status">Cargando…</p>;
  if (error)    return <p role="alert">{error}</p>;
  return (
    <section aria-labelledby="t-tareas">
      <h2 id="t-tareas">Mis tareas</h2>
      {tareas.length === 0 ? <p>Todavía no tienes tareas.</p> : (
        <ul>{tareas.map((t) => <li key={t.id}>{t.hecha ? "✅" : "⬜"} {t.titulo}</li>)}</ul>
      )}
      <form onSubmit={agregar}>
        <label htmlFor="nueva">Nueva tarea</label>
        <input id="nueva" value={titulo} onChange={(e) => setTitulo(e.target.value)} required maxLength={100} />
        <button type="submit">Añadir</button>
      </form>
    </section>
  );
}
```
**Qué observar en el ejemplo:** los **tres estados** (cargando / error / vacío / con datos) están contemplados siempre; `role="status"`/`role="alert"` anuncian cambios a los lectores de pantalla; el `<label htmlFor>` asocia la etiqueta; la `Idempotency-Key` hace seguro reintentar (módulo 3); el `AbortController` evita actualizar un componente ya desmontado.

### 4.1 Dónde vive cada tipo de estado
| Tipo | Ejemplo | Dónde ponerlo |
|---|---|---|
| **Local de la interfaz** | Si un menú está abierto, el texto de un campo | `useState` en el componente |
| **Derivado** | El número de tareas pendientes | **Calcúlalo** al renderizar, no lo guardes (evita desincronización) |
| **De servidor** (datos remotos) | La lista de tareas | Una biblioteca de *data fetching* (**TanStack Query**, SWR): caché, reintentos, invalidación, estados de carga |
| **De URL** | Filtros, página, pestaña activa | La URL (`?pagina=2`): se puede compartir y volver atrás |
| **Global de cliente** | Usuario actual, tema | Contexto de React o un almacén ligero (Zustand); **solo** si de verdad lo necesitan muchos componentes |
Error clásico: copiar datos del servidor a un `useState` global y mantenerlos sincronizados a mano. Los datos de servidor tienen **dueño** (el servidor) y la caché del cliente es solo una copia con fecha de caducidad.

### 4.2 Reglas de buenos componentes
Pequeños y con una responsabilidad; **datos hacia abajo** (props) y **eventos hacia arriba** (callbacks); `key` estable y única en las listas (nunca el índice si la lista cambia de orden); no mutes el estado (`[...ts, nueva]`, no `ts.push`); los efectos son para **sincronizar con sistemas externos**, no para derivar datos; extrae lógica reutilizable a *hooks* personalizados (`useTareas`).

### 4.3 Next.js y renderizado ⚠️
Next.js añade enrutamiento por carpetas, y modos de renderizado: **CSR** (en el navegador; simple, pero HTML vacío al inicio), **SSR** (el servidor genera el HTML en cada petición; bueno para SEO y primer pintado), **SSG/ISR** (HTML generado en la compilación o regenerado periódicamente; el más rápido para contenido que cambia poco) y **componentes de servidor** (parte del árbol se ejecuta solo en el servidor y no envía JavaScript al cliente). Criterio: una aplicación **tras login** (como tu SaaS) rara vez necesita SEO: una SPA con React+Vite es suficiente; elige Next.js si necesitas páginas públicas indexables o quieres unificar frontend y BFF.

## 5. Rendimiento web
**Core Web Vitals** (medidos en usuarios reales): **LCP** (*Largest Contentful Paint*, tiempo hasta el elemento principal) ≤ 2,5 s; **INP** (*Interaction to Next Paint*, latencia de respuesta a las interacciones) ≤ 200 ms; **CLS** (*Cumulative Layout Shift*, saltos de la maquetación) ≤ 0,1.
- **Reduce lo que envías:** *code splitting* por ruta (`import()` dinámico / `React.lazy`), elimina dependencias pesadas (revisa el tamaño del *bundle* con el analizador), compresión (gzip/brotli), imágenes en formatos modernos y con `width`/`height` (evita CLS) y `loading="lazy"`.
- **Cachea:** archivos con hash + `Cache-Control: immutable`, CDN para estáticos, caché de datos del servidor en el cliente.
- **No bloquees el hilo principal:** tareas pesadas → *Web Worker*; listas largas → **virtualización**; *debounce* en búsquedas por teclado; evita renders innecesarios (mide antes de usar `memo`/`useMemo`: son una optimización, no un hábito).
- **Mide, no adivines:** Lighthouse y el panel *Performance* de DevTools ⚠️ en una **máquina lenta y red 4G simulada**; el rendimiento percibido en tu portátil potente miente.

## 6. Pruebas de frontend ⚠️
- **Componentes (Testing Library):** prueba lo que ve y hace **el usuario** (consultas por rol y etiqueta: `getByRole("button", {name: "Añadir"})`), no detalles internos como el estado o los nombres de clases. Resultado: refactorizas sin romper tests y, de paso, tu HTML es accesible.
- **E2E (Playwright):** pocos flujos críticos contra la aplicación real (registro, pago). Usa localizadores accesibles, **espera por condiciones** (Playwright espera automáticamente), datos de prueba aislados y el mismo `docker compose` de la CI.
```ts
// ⚠️ Playwright: no ejecutado al construir la academia
import { test, expect } from "@playwright/test";

test("un usuario nuevo se registra y crea su primera tarea", async ({ page }) => {
  await page.goto("/registro");
  await page.getByLabel("Correo").fill(`ana+${Date.now()}@example.com`);
  await page.getByLabel("Contraseña").fill("una-contraseña-larga-123");
  await page.getByRole("button", { name: "Crear cuenta" }).click();

  await expect(page.getByRole("heading", { name: "Mis tareas" })).toBeVisible();
  await page.getByLabel("Nueva tarea").fill("Comprar pan");
  await page.getByRole("button", { name: "Añadir" }).click();
  await expect(page.getByRole("listitem")).toContainText("Comprar pan");
});
```
- **Accesibilidad automatizada:** `@axe-core/playwright` dentro de los E2E para detectar regresiones.
- **Tests de contrato:** valida que las respuestas reales de tu API cumplen el OpenAPI; evita que el frontend y el backend se desincronicen.

## 7. Seguridad desde el frontend
- React escapa por defecto; el riesgo está en `dangerouslySetInnerHTML`, `innerHTML` y en URLs `javascript:` (valida los `href` que vengan de datos).
- **No guardes tokens de larga duración en `localStorage`** (cualquier XSS los lee): usa cookies `HttpOnly; Secure; SameSite`.
- **Nunca confíes en el frontend para autorizar**: ocultar un botón no protege el endpoint (módulo 3).
- Dependencias: `npm audit`, *lockfile* confirmado, y desconfía de paquetes diminutos o recién publicados (*supply chain*).
- CSP estricta ⚠️ y `Subresource Integrity` para scripts de terceros.

## 8. Piezas del SaaS, con código verificable (conectan con el Lab 6)

### 8.1 Dinero: nunca pierdas un centavo
Reparte un importe entre partes (comisión de plataforma, vendedor, impuestos) sin que la suma cambie. El método del **resto mayor** asigna a cada parte `monto·peso//total` y reparte los centavos sobrantes a quienes tienen el resto más alto.
```python
def repartir(monto, pesos):
    total = sum(pesos)
    partes = [monto * p // total for p in pesos]
    restos = [monto * p % total for p in pesos]
    sobran = monto - sum(partes)
    for i in sorted(range(len(pesos)), key=lambda i: (-restos[i], i))[:sobran]:
        partes[i] += 1
    return partes

assert repartir(100, [1, 1, 1]) == [34, 33, 33]            # no [33, 33, 33] (se perdería 1 centavo)
assert repartir(10, [1, 1, 1, 3]) == [2, 2, 1, 5]
assert sum(repartir(999_999, [7, 11, 13])) == 999_999      # propiedad: la suma se conserva siempre

def comision(monto, bps):                                  # puntos básicos (1 bps = 0,01 %), redondeo half-up en enteros
    return (monto * bps + 5000) // 10000

assert comision(10_000, 290) == 290 and comision(1, 5000) == 1 and comision(1, 4999) == 0
```

### 8.2 Máquina de estados de un pago
Un pago no es un booleano `pagado`: es un **proceso** con estados y transiciones válidas. Declararlas en una tabla impide estados imposibles ("reembolsado antes de capturado") y hace trivial razonar sobre eventos repetidos o fuera de orden.
```python
TRANSICIONES = {
    "creado":      {"autorizado", "fallido"},
    "autorizado":  {"capturado", "anulado", "fallido"},
    "capturado":   {"reembolsado_parcial", "reembolsado"},
    "reembolsado_parcial": {"reembolsado_parcial", "reembolsado"},
}

class Pago:
    def __init__(self, monto):
        self.estado, self.monto, self.reembolsado = "creado", monto, 0

    def _ir(self, nuevo):
        if nuevo not in TRANSICIONES.get(self.estado, set()):
            raise ValueError(f"{self.estado} -> {nuevo} no permitido")   # estado intacto
        self.estado = nuevo

    def reembolsar(self, cantidad):
        if not 0 < cantidad <= self.monto - self.reembolsado:
            raise ValueError("monto de reembolso inválido")
        self._ir("reembolsado" if self.reembolsado + cantidad == self.monto else "reembolsado_parcial")
        self.reembolsado += cantidad

p = Pago(1000)
for paso in ("autorizado", "capturado"):
    p._ir(paso)
p.reembolsar(400); p.reembolsar(600)
assert (p.estado, p.reembolsado) == ("reembolsado", 1000)
try:
    Pago(500)._ir("capturado"); raise AssertionError              # no se puede capturar sin autorizar
except ValueError:
    pass
```
Los **webhooks pueden llegar fuera de orden**: el evento "capturado" puede llegar *antes* que "autorizado". Decide la política (consultar al proveedor el estado actual, guardar el evento y reintentar, o aceptar saltos válidos) y pruébala.

### 8.3 Webhooks: firma, marca de tiempo e idempotencia
Un webhook es una petición **entrante** de un tercero a tu servidor: cualquiera en Internet puede fingir ser el proveedor. Tres controles obligatorios:
1. **Firma HMAC** del cuerpo **exacto** con un secreto compartido (compara en tiempo constante).
2. **Marca de tiempo firmada** y tolerancia (±5 min) → impide repetir una petición capturada (*replay*).
3. **Idempotencia por id de evento** → el proveedor **reintenta** cuando no recibe un `2xx`, así que verás el mismo evento más de una vez.
```python
import hashlib, hmac, json

SECRETO = b"whsec_prueba_123"

def firmar(payload, ts):
    mac = hmac.new(SECRETO, f"{ts}.".encode() + payload, hashlib.sha256).hexdigest()
    return f"t={ts},v1={mac}"

def verificar(payload, cabecera, ahora, tolerancia=300):
    partes = dict(p.split("=", 1) for p in cabecera.split(","))
    ts = int(partes["t"])
    if abs(ahora - ts) > tolerancia:
        raise ValueError("fuera de tolerancia (replay)")
    esperada = hmac.new(SECRETO, f"{ts}.".encode() + payload, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(esperada, partes["v1"]):
        raise ValueError("firma inválida")

procesados, efectos = set(), []

def recibir(payload, cabecera, ahora):
    verificar(payload, cabecera, ahora)
    evento = json.loads(payload)
    if evento["id"] in procesados:
        return "duplicado"                                  # 2xx: el proveedor deja de reintentar
    efectos.append(evento["tipo"])                          # ...el efecto de negocio ocurre UNA sola vez
    procesados.add(evento["id"])                            # se marca DESPUÉS de procesar con éxito
    return "procesado"

cuerpo = json.dumps({"id": "evt_1", "tipo": "pago.capturado"}).encode()
cab = firmar(cuerpo, 1000)
assert [recibir(cuerpo, cab, 1000) for _ in range(3)] == ["procesado", "duplicado", "duplicado"]
assert efectos == ["pago.capturado"]
for malo, motivo in ((cuerpo + b" ", "firma"), (cuerpo, "replay")):
    try:
        recibir(malo, cab, 1000 if motivo == "firma" else 5000); raise AssertionError(motivo)
    except ValueError:
        pass
```
Esto es el núcleo de `ProcesadorWebhooks` del Lab 6 (que además serializa entregas simultáneas del mismo evento y soporta varias firmas `v1` para **rotar** el secreto sin perder eventos). Añade la **conciliación** (comparar tu libro con el del proveedor) como red de seguridad contra eventos perdidos.

### 8.4 Multi-tenancy: aislar datos por organización
| Estrategia | Aislamiento | Coste operativo | Cuándo |
|---|---|---|---|
| **Esquema compartido** + columna `tenant_id` | Lógico (depende de que **toda** consulta filtre) | El más bajo | Casi todos los SaaS al principio |
| Un **esquema** por tenant | Medio | Migraciones × N tenants | Pocos tenants grandes |
| Una **base de datos** por tenant | Alto | El más alto | Requisitos regulatorios o clientes enterprise |
En el esquema compartido el riesgo es **olvidar un filtro** en una sola consulta. Tres defensas combinadas: (1) un repositorio **acotado a un tenant** que añade el filtro siempre (el `RepoTareas` del Lab 6); (2) **claves foráneas compuestas** que hacen imposible que una fila apunte a un padre de otro tenant; (3) **row-level security** de PostgreSQL ⚠️ como red de seguridad en la propia BD.
```python
import sqlite3

bd = sqlite3.connect(":memory:")
bd.execute("PRAGMA foreign_keys = ON")
bd.executescript("""
CREATE TABLE proyectos (id INTEGER PRIMARY KEY, tenant_id TEXT NOT NULL, nombre TEXT NOT NULL,
                        UNIQUE (tenant_id, id));                                  -- necesario para la FK compuesta
CREATE TABLE tareas    (id INTEGER PRIMARY KEY, tenant_id TEXT NOT NULL, proyecto_id INTEGER NOT NULL, titulo TEXT NOT NULL,
                        FOREIGN KEY (tenant_id, proyecto_id) REFERENCES proyectos (tenant_id, id));
INSERT INTO proyectos VALUES (1, 'acme', 'Web'), (2, 'globex', 'App');
""")
bd.execute("INSERT INTO tareas (tenant_id, proyecto_id, titulo) VALUES ('acme', 1, 'ok')")      # mismo tenant: permitido
try:
    bd.execute("INSERT INTO tareas (tenant_id, proyecto_id, titulo) VALUES ('acme', 2, 'cruce')")   # proyecto 2 es de globex
    raise AssertionError("debió fallar")
except sqlite3.IntegrityError:
    pass                                                                                        # la BD impide el cruce entre tenants
```
```sql
-- ⚠️ PostgreSQL, no ejecutado al construir la academia: row-level security como segunda barrera
ALTER TABLE tareas ENABLE ROW LEVEL SECURITY;
CREATE POLICY aislamiento_tenant ON tareas
  USING (tenant_id = current_setting('app.tenant_id'));
-- en cada petición, la aplicación hace:  SET LOCAL app.tenant_id = '<el tenant de la SESIÓN, nunca del cuerpo>';
```
Identifica al tenant por **subdominio** (`acme.app.com`) o por la sesión del usuario, con validación estricta (`acme.evil.com`, `a.b.app.com` y `www` no son tenants). El Lab 6 incluye `tenant_desde_host` con 17 casos hostiles. Y recuerda: el test más importante del SaaS es el de **acceso cruzado** (módulo 3, ejercicio 7).

### 8.5 Caché y límites con Redis
Usa el Lab 6 (`FakeRedis`, `CacheAside`, `limite_ventana_fija`, `adquirir_lock`/`liberar_lock`) como **especificación**: caché negativa, *single-flight*, TTL, contador con expiración reparable y lock con token. Reglas: la caché **nunca** es la fuente de verdad (puedes borrarla entera y todo sigue funcionando, solo más lento); toda clave tiene TTL; y las claves incluyen el **tenant** (`t:{tenant}:tarea:42`) para no mezclar datos.

## 9. Guía del Proyecto SaaS (semanas 14–20)

### 9.1 Arquitectura de referencia
```
Navegador (React/TS) ──HTTPS──► Caddy/Nginx (TLS, compresión) ──► API (FastAPI/Django/Nest)
                                                                     │   ├─► PostgreSQL (datos, RLS)
                                                                     │   ├─► Redis (caché, límites, locks)
                                                                     │   └─► Cola/worker (correos, conciliación) [avanzado]
Proveedor de pagos (simulado) ──webhook firmado──► POST /webhooks/pagos (idempotente)
```
**Capas del backend:** *api* (rutas, validación, serialización) → *servicios/dominio* (reglas de negocio puras, **sin** `import` de framework ni de BD) → *repos* (acceso a datos) → BD. Las reglas viven en el dominio y se prueban **sin** servidor ni BD (módulo 1); los repos se prueban con la BD real (integración).

### 9.2 Modelo de datos mínimo (PostgreSQL) ⚠️
```sql
-- ⚠️ PostgreSQL, no ejecutado al construir la academia (la técnica de FK compuesta se verificó con SQLite en §8.4)
CREATE TABLE organizaciones (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, nombre text NOT NULL,
                             plan text NOT NULL DEFAULT 'gratis' CHECK (plan IN ('gratis','pro')));
CREATE TABLE usuarios (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, email text NOT NULL UNIQUE,
                       password_hash text NOT NULL, creado_en timestamptz NOT NULL DEFAULT now());
CREATE TABLE membresias (org_id bigint NOT NULL REFERENCES organizaciones(id) ON DELETE CASCADE,
                         usuario_id bigint NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
                         rol text NOT NULL CHECK (rol IN ('owner','admin','miembro','lector')),
                         PRIMARY KEY (org_id, usuario_id));
CREATE TABLE pagos (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, org_id bigint NOT NULL REFERENCES organizaciones(id),
                    monto_cents bigint NOT NULL CHECK (monto_cents > 0), estado text NOT NULL, proveedor_ref text UNIQUE);
CREATE TABLE eventos_webhook (id text PRIMARY KEY, tipo text NOT NULL, recibido_en timestamptz NOT NULL DEFAULT now());  -- dedupe por id
CREATE INDEX ix_membresias_usuario ON membresias(usuario_id);        -- FK hija sin índice = barridos completos
```
Matriz de permisos (ejemplo): `owner` todo y facturación; `admin` gestiona miembros y datos; `miembro` crea/edita lo suyo; `lector` solo lee. Impleméntala con la clase `RBAC` del Lab 5 **y** con propiedad de los objetos (módulo 3, §4).

### 9.3 Flujo de pago simulado
1. El usuario elige el plan → `POST /pagos` con `Idempotency-Key` → creas el pago en estado `creado` y devuelves una URL/ref del "proveedor".
2. Tu **proveedor falso** (un script o endpoint solo-desarrollo) envía `POST /webhooks/pagos` con firma: `pago.autorizado`, luego `pago.capturado` (o `pago.fallido`).
3. El webhook verifica firma y marca de tiempo, **deduplica por id de evento**, aplica la transición de estado y, al capturar, **activa el plan** de la organización, todo en **una transacción**.
4. Un trabajo de **conciliación** compara tus pagos con los del proveedor y reporta discrepancias (módulo 2 y Lab 6, `conciliar`).
5. Casos de prueba obligatorios: duplicado ×5, firma incorrecta, evento viejo (replay), evento fuera de orden, reembolso parcial y total, y fallo de tu BD a mitad (el reintento del proveedor debe terminar el trabajo).

### 9.4 Plan por *sprints* sugerido
| Sprint | Semanas | Entregable verificable |
|---|---|---|
| 0 — Cimientos | 14 | Repo, CI mínima (tests + linter + detector de secretos), `docker compose up` con BD, migración 0001, *health check* |
| 1 — Identidad | 14–15 | Registro/login (hash lento, bloqueo por intentos), organizaciones y membresías, RBAC, test de acceso cruzado |
| 2 — Dominio | 15–16 | Recurso principal CRUD con validación, errores uniformes, paginación por cursor, OpenAPI, frontend de lista y formulario accesibles |
| 3 — Dinero | 16–17 | Pagos simulados, webhooks idempotentes, conciliación, límites de tasa |
| 4 — Calidad | 17–18 | Cobertura crítica > 80 %, integración con BD real, E2E de 3 flujos, `EXPLAIN ANALYZE` e índices con medición |
| 5 — Salida | 18–20 | HTTPS en una URL pública, `SEGURIDAD.md`, `RENDIMIENTO.md`, README, postmortem, demo grabada |

### 9.5 Pipeline de CI ⚠️
```yaml
# ⚠️ GitHub Actions: no ejecutado al construir la academia
name: ci
on: [push, pull_request]
jobs:
  backend:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env: { POSTGRES_PASSWORD: ci }
        ports: ["5432:5432"]
        options: >-
          --health-cmd "pg_isready -U postgres" --health-interval 5s --health-retries 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install -r backend/requirements.txt coverage
      - run: coverage run -m unittest discover -s backend/tests && coverage report --fail-under=80
      - run: pip install pip-audit && pip-audit -r backend/requirements.txt     # dependencias vulnerables
  secretos:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - uses: gitleaks/gitleaks-action@v2
```
Una CI útil falla **rápido**, es **determinista** y bloquea el *merge* si algo está rojo. Añade después el frontend (`npm ci`, `npm test`, `npm run build`) y los E2E contra `docker compose`.

### 9.6 Despliegue con HTTPS ⚠️
```yaml
# ⚠️ docker-compose.yml de ejemplo: no ejecutado al construir la academia
services:
  api:
    build: ./backend
    environment:                       # secretos por variables de entorno, nunca en la imagen
      DATABASE_URL: postgres://app:${DB_PASSWORD}@db:5432/app
      SECRET_KEY: ${SECRET_KEY}
    depends_on: [db]
  db:
    image: postgres:16
    environment: { POSTGRES_PASSWORD: "${DB_PASSWORD}", POSTGRES_USER: app, POSTGRES_DB: app }
    volumes: [pgdata:/var/lib/postgresql/data]
  caddy:
    image: caddy:2
    ports: ["80:80", "443:443"]
    volumes: ["./Caddyfile:/etc/caddy/Caddyfile", "caddy_data:/data"]
volumes: { pgdata: {}, caddy_data: {} }
```
```text
# ⚠️ Caddyfile: HTTPS automático con Let's Encrypt para tu dominio
tuapp.example.com {
    encode gzip
    reverse_proxy api:8000
}
```
Lista de salida a producción: `DEBUG` apagado; migraciones aplicadas antes de arrancar la nueva versión; secretos fuera del repo; copias de seguridad de la BD **y una restauración probada**; *health check* y reinicio automático; registros estructurados sin datos personales; cabeceras de seguridad; límites de tasa; usuario de BD con **privilegios mínimos** (no el superusuario); y un plan de *rollback*. Opciones de alojamiento económicas: una VPS pequeña con Docker Compose, o un PaaS (Fly.io, Railway, Render) ⚠️: revisa precios y límites vigentes.

### 9.7 Observabilidad mínima
- **Registros estructurados** (JSON) con `request_id`, `usuario_id`, `org_id`, ruta, estado y latencia; **nunca** contraseñas, tokens ni tarjetas.
- **Métricas:** tasa de peticiones, tasa de errores `5xx`, latencia p50/p95/p99, saturación del pool de BD.
- **Alertas** accionables (no por cada error): "tasa de 5xx > 2 % durante 5 min", "ningún webhook recibido en 1 h".
- Un `GET /health` (¿vivo?) y `GET /ready` (¿puede atender?: BD y Redis responden).

## 10. Rúbrica de evaluación del proyecto
| Criterio | Peso | Evidencia |
|---|---|---|
| Autenticación y autorización correctas | 15 % | Tests de login, bloqueo, RBAC y **acceso cruzado entre tenants** |
| Modelo de datos y migraciones | 10 % | Esquema normalizado, restricciones, migraciones versionadas aplicadas por CI |
| API: diseño y robustez | 15 % | OpenAPI, errores uniformes, paginación por cursor, idempotencia, límites |
| Pagos y webhooks | 15 % | Firma, replay, duplicados, máquina de estados, conciliación |
| Rendimiento de BD | 10 % | ≥ 3 planes `EXPLAIN ANALYZE` antes/después con volumen realista, sin N+1 |
| Frontend y accesibilidad | 10 % | Teclado completo, lector de pantalla, contraste, estados de carga/error/vacío |
| Calidad y pruebas | 10 % | Cobertura crítica > 80 %, integración con BD real, E2E, CI en verde |
| Seguridad documentada | 5 % | `SEGURIDAD.md` con OWASP Top 10 y evidencia de ataques probados |
| Entrega y documentación | 10 % | HTTPS público, README reproducible con un comando, ADRs, demo |

## 11. Laboratorio de este módulo

### Lab 6 — Caché, pagos y multi-tenancy (`ejercicios/fase_04/lab06_saas.py`)
| Parte | Qué construyes | Idea a dominar |
|---|---|---|
| A. Redis simulado | `FakeRedis` (`set/get/incr/expire/ttl/keys`, hashes, listas) | TTL perezoso con reloj inyectable, atomicidad con `RLock`, `WRONGTYPE` |
| B. Patrones de caché | `CacheAside`, `limite_ventana_fija`, `adquirir_lock`/`liberar_lock` | Caché negativa, *single-flight*, token en el lock |
| C. Pagos | `Pago` (máquina de estados), `repartir`, `calcular_comision`, `conciliar` | Invariantes de dinero en enteros; una operación fallida no cambia nada |
| D. Webhooks | `firmar_webhook`, `verificar_webhook`, `ProcesadorWebhooks` | HMAC + marca de tiempo + idempotencia por id + rotación de secretos |
| E. Multi-tenant | `es_slug`, `tenant_desde_host`, `esquema_tareas`, `RepoTareas` | Aislamiento estructural; "no existe" ≡ "no es tuyo" |

**Cómo abordarlo:** A → B (cada clase es la base de la siguiente) → C (puro cálculo y estados) → D (reusa los vectores del §8.3) → E. Las pruebas de **concurrencia** (estampida con 16 hilos, 20 hilos compitiendo por un lock, 8 entregas simultáneas del mismo webhook) se repiten en tu máquina: ejecútalas 5 veces seguidas para detectar condiciones de carrera ocasionales. Las propiedades de `repartir` se comprueban con 2 000 casos aleatorios.

## 12. Errores comunes vs. criterio de ingeniero
| Error común | Criterio de ingeniero |
|---|---|
| Empezar por el frontend bonito y dejar la seguridad "para el final" | Autenticación, permisos y aislamiento de tenants **primero**; son lo más caro de añadir después |
| Estado global para todo | Local por defecto; datos de servidor en una biblioteca de caché; filtros en la URL |
| Copiar datos del servidor a `useState` y sincronizarlos a mano | Una sola fuente de verdad; invalidar/refrescar la consulta |
| `div` clicables, sin `label`, sin foco visible | HTML semántico y prueba solo con teclado |
| `any` para "que compile" | `unknown` + validación en la frontera de la red |
| Confiar en que el JSON del servidor tiene la forma del tipo | Validar (Zod u otra) y derivar el tipo |
| Optimizar rendimiento sin medir | Lighthouse / DevTools en dispositivo lento; presupuesto de *bundle* |
| Webhook sin firma, o procesarlo antes de verificar | Verifica firma y marca de tiempo **primero**; luego deduplica; luego procesa |
| Marcar el evento como procesado **antes** de procesarlo | Márcalo después de éxito (y de forma atómica con el efecto, idealmente en la misma transacción) |
| Un solo filtro `tenant_id` "que no se me olvide" | Repositorio acotado + FK compuestas + RLS + test de acceso cruzado |
| Caché como fuente de verdad | La caché es descartable; TTL siempre; claves con tenant |
| Desplegar a mano por SSH | Despliegue reproducible desde CI, con migraciones y *rollback* |
| Cobertura del 80 % en getters | 80 % **en la lógica crítica**, más pruebas de ataque y de concurrencia |
| "En mi máquina funciona" | `docker compose up` desde cero en una máquina limpia |

## 13. Ejercicios guiados
1. Audita una página tuya con Lighthouse y con solo el teclado; lista 10 problemas de accesibilidad y corrige 5 con HTML semántico (no con ARIA).
2. Escribe en TypeScript la unión discriminada `Estado<T>` y un componente que la muestre con un `switch` exhaustivo; elimina un caso y comprueba que el compilador se queja.
3. En `ListaTareas` (§4) un error de `POST` hoy reemplaza **toda** la lista por el mensaje de error (porque `error` se comprueba antes de renderizar). Sepáralo: error de carga frente a error de guardado, deja la lista visible, anuncia el fallo con `role="alert"` y deshabilita el botón mientras se envía para evitar dobles envíos.
4. Sustituye el `useEffect`+`fetch` por una consulta con TanStack Query ⚠️ y compara: ¿qué te da gratis (caché, reintentos, invalidación tras crear)?
5. Mide el LCP de tu página con Lighthouse en modo móvil, aplica dos mejoras (imagen optimizada y *code splitting*) y documenta antes/después.
6. Escribe el proveedor de pagos **falso** como un script que envía eventos firmados a tu API (autorizado → capturado → reembolso parcial); haz que a veces repita el evento y a veces lo envíe fuera de orden.
7. Escribe un test que dispara 20 peticiones concurrentes `POST /pagos` con la **misma** `Idempotency-Key` y comprueba que solo se crea un pago.
8. Implementa la política de RLS de §8.4 ⚠️ en tu PostgreSQL y demuestra que, **aun con un bug** (una consulta sin `WHERE tenant_id`), no se filtran datos de otro tenant.
9. Crea una consulta lenta a propósito (sin índice, 500 000 filas), mide con `EXPLAIN ANALYZE`, crea el índice correcto, vuelve a medir y pega ambos planes en `docs/RENDIMIENTO.md` con tu análisis.
10. Escribe un **runbook** de una página: "los webhooks de pago dejaron de llegar": cómo lo detectas, cómo lo diagnosticas, cómo reprocesas y cómo concilias.
11. Haz una **demo de 5 minutos** del SaaS (registro, invitar usuario, pagar, ver el aislamiento entre tenants, mostrar el plan de una consulta) y grábala.
12. (Reto) Añade 2FA con TOTP (Lab 5) al login de tu SaaS, con códigos de recuperación hasheados y anti-*replay*.

## 14. Preguntas de entrevista técnica
1. ¿Qué ocurre desde que escribes una URL hasta que ves la página? (navegador: DNS, TLS, HTML, CSSOM, JS, *render*)
2. ¿Qué es el DOM virtual / la reconciliación en React? ¿Por qué importa la `key`?
3. `useEffect`: ¿cuándo se ejecuta, para qué sirve y qué errores típicos tiene? ¿Qué es la lista de dependencias?
4. ¿Dónde pondrías cada tipo de estado (local, servidor, URL, global)? ¿Por qué no copiar datos del servidor al estado local?
5. CSR frente a SSR frente a SSG. ¿Cuándo elegirías Next.js?
6. ¿Cómo haces una aplicación accesible? ¿Qué es ARIA y cuál es su primera regla?
7. ¿Qué son los Core Web Vitals y cómo mejorarías un LCP de 5 s?
8. TypeScript: `unknown` frente a `any`, uniones discriminadas, genéricos. ¿Por qué los tipos no validan datos en tiempo de ejecución?
9. Diseña la integración de pagos con un proveedor externo (flujo, webhooks, idempotencia, conciliación, reembolsos).
10. Recibes el mismo webhook 3 veces y otro fuera de orden. ¿Cómo lo manejas?
11. ¿Cómo aíslas los datos de distintos clientes en un SaaS multi-tenant? Pros y contras de cada estrategia.
12. ¿Cómo evitas que una consulta sin filtro de tenant filtre datos? ¿Qué es *row-level security*?
13. ¿Cómo desplegarías esta aplicación para que se actualice sin tiempo de inactividad? ¿Qué pasa con las migraciones?
14. ¿Qué métricas y alertas pondrías en producción y por qué?
15. Háblame de un bug de seguridad o de concurrencia que encontraste en tu proyecto y cómo lo detectaste y lo arreglaste.

## 15. Cierre de la fase
Con los **seis labs en verde** (`python ejercicios/fase_04/verificar_fase_04.py` → 6/6), el **SaaS desplegado con HTTPS**, `RENDIMIENTO.md` y `SEGURIDAD.md` publicados, el quiz de la Fase 4 por encima del 80 % y tu **demo grabada**, completa la [evaluación de cierre](README_FASE.md#9-evaluación-de-cierre-de-fase). Con esto cruzas el **hito de empleabilidad**: ya puedes postularte a puestos *Junior/Mid* de desarrollo de software con un producto real que defender en una entrevista.

**Siguiente:** **Fase 5 — Sistemas distribuidos, nube, DevOps y System Design** (3–4 meses): llevarás lo que hiciste aquí a escala (replicación, particionado, colas, contenedores, Kubernetes, observabilidad, SLO) y aprenderás a diseñar sistemas para millones de usuarios. *(La carpeta `fases/fase_05/` se genera en la siguiente entrega de esta academia.)*

**Anterior:** [modulo_03.md](modulo_03.md) · **Fase:** [README_FASE.md](README_FASE.md)
