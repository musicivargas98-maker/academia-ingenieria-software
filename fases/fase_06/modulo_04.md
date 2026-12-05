# Módulo 4 — Capstone en producción, Open Source y carrera

| | |
|---|---|
| **Duración** | Semanas 8–16 (en paralelo con los módulos 2 y 3; el capstone concentra las últimas 6 semanas). ≈ 120 h |
| **Tema del campus (`index.html`)** | *Capstone en producción y 3–5 PRs Open Source*: ADRs · Pruebas de carga k6/Locust · Observabilidad · PRs en Open Source |
| **Laboratorio** | [Lab 6 — parte B: herramientas del capstone](../../ejercicios/fase_06/lab06_entrevistas.py) (`parsear_version`, `comparar_versiones`, `siguiente_version`, `generar_changelog`, `validar_adr`, `perfil_de_carga`) y los laboratorios de la Fase 5 (resiliencia, mensajería, SLOs) como componentes del proyecto |
| **Lecturas** | *Staff Engineer* y *The Staff Engineer's Path* · *The Pragmatic Programmer* · *Release It!* (Nygard) · *Accelerate* (DORA) · *Software Engineering at Google* (gratis en línea) · *Working in Public* (Eghbal) · guías **opensource.guide** y **firsttimersonly** · [Plantilla de Design Doc](../../plantillas_big_tech/DESIGN_DOC_RFC.md), [Checklist de code review](../../plantillas_big_tech/CODE_REVIEW_CHECKLIST.md), [Postmortem sin culpa](../../plantillas_big_tech/BLAMELESS_POSTMORTEM.md) |
| **Prerrequisito** | Módulos 1–3 (al menos el 1 y la ruta elegida del 2) y la Fase 5 |

> **Mapa mental del módulo.** Hasta ahora has hecho **ejercicios y proyectos que solo tú usabas**. Un ingeniero senior se distingue por algo más incómodo: **su software lo usan otras personas, falla en horas inconvenientes, evoluciona con el tiempo y otros pueden entenderlo y mantenerlo**. Este módulo tiene tres actos: (1) **lanzar y operar** un producto real (capstone); (2) **colaborar en software ajeno** (Open Source), que es el mejor gimnasio de lectura de código, revisión y comunicación; y (3) **convertir todo eso en evidencia y trayectoria** (portafolio, entrevistas, crecimiento).

> **Alcance honesto de lo verificado.** Los bloques `python` y el Lab 6 (parte B) se ejecutaron en verde. **No se ejecutó ni desplegó nada real**: **k6, Locust, Docker, GitHub Actions, Grafana, Terraform, un servidor en la nube, ni el flujo de PRs en GitHub** están descritos como material de estudio (⚠️). Las **licencias, la normativa de privacidad y los consejos de carrera** son orientaciones generales, **no asesoría legal ni profesional**. El capstone y los PRs son **trabajo tuyo en el mundo real**: ningún laboratorio puede sustituirlos; lo que sí hace esta academia es darte el **método, las herramientas de verificación y los criterios de aceptación**.

## Mapa de laboratorios

| Concepto | Dónde se practica | Qué comprobarás |
|---|---|---|
| Versionado semántico | Lab 6 · `parsear_version`, `comparar_versiones` | Orden oficial de SemVer, pre-releases, ignorar `+metadatos`, rechazar `01.2.3` |
| Versión desde commits | Lab 6 · `siguiente_version` | `feat` → menor; `fix`/`perf` → parche; `!`/`BREAKING CHANGE` → mayor; reglas de `0.x` |
| Changelog | Lab 6 · `generar_changelog` | Secciones, ámbitos, cambios incompatibles sin duplicarse |
| Decisiones de arquitectura | Lab 6 · `validar_adr` | Un ADR completo: título, estado, contexto, decisión, alternativas, consecuencias |
| Pruebas de carga | Lab 6 · `perfil_de_carga` | Rampas, mesetas y saltos como los de k6/Locust |
| SLOs, resiliencia, mensajería | Fase 5 · Labs 4, 5 y 6 | Componentes que el capstone reutiliza |

---

# PARTE I — Capstone: un producto con usuarios reales

## 1. Qué es (y qué no es) el capstone

Un **capstone** es **un producto completo, en producción, con usuarios reales** (aunque sean 10 personas), que **demuestra todas tus habilidades de la «T»**: tu ruta profunda (módulo 2), la ingeniería con IA donde aporta valor (módulo 1) y la operación de sistemas de la Fase 5. **No es** otra aplicación de ejemplo con *login*, ni un proyecto de «tutorial con otro color».

**Criterios de un buen capstone:**
1. **Resuelve un problema real de personas reales.** Antes de escribir código, habla con **5 usuarios potenciales** (20 minutos cada uno): ¿cómo lo hacen hoy?, ¿qué les duele?, ¿qué pagarían o dejarían de hacer? Si no encuentras 5 personas con ese dolor, **cambia de problema**.
2. **Cabe en ~120 h.** Un MVP en 3–4 semanas, y el resto en operar, medir y mejorar. **Recorta sin piedad**: es preferible un producto pequeño bien operado a uno enorme a medias.
3. **Tiene un componente difícil que justifica la «T»**: p. ej. un motor de reglas con alto rendimiento (A), un modelo con evaluación honesta y deriva monitorizada (B), un sistema con modelo de amenazas serio (C), una app con presupuesto de rendimiento y offline (D), o un asistente con RAG evaluado (módulo 1).
4. **Está en producción**: URL pública (o instalable), despliegue automatizado, datos reales, **copia de seguridad restaurable**, monitorización y alertas.
5. **Deja rastro de decisiones**: ADRs, Design Doc, pruebas de carga, SLOs, runbooks, un postmortem real (o simulado con caos).

### 1.1 Ideas de partida (adapta a tu realidad)
Herramienta para una asociación o comunidad local · gestor de inventario para un pequeño comercio · agenda de turnos para una clínica o gimnasio · tablero de métricas para un proyecto Open Source · asistente de documentación para un equipo (RAG con evals) · clasificador de tickets · API pública de datos abiertos con caché y límites · extensión o CLI usada por un grupo de desarrolladores. **La mejor idea es la que ya tienes cerca de ti.**

### 1.2 Plan de 8 semanas (≈ 6 semanas de trabajo intenso)
| Semana | Foco | Entregable verificable |
|---|---|---|
| 1 | **Descubrimiento**: 5 entrevistas, problema, alcance, *anti-objetivos* | Documento de 1 página + **Design Doc** (plantilla) revisado por otra persona |
| 2 | **Arquitectura y decisiones**: diagrama, modelo de datos, ADR-001..005, modelo de amenazas | ADRs validados (`validar_adr`) y diagrama |
| 3 | **MVP vertical delgado** (de la UI a la base de datos, desplegado) | Un usuario real completa el flujo principal en producción |
| 4 | **Calidad**: pruebas (unitarias, integración, propiedad), CI, revisión de código | CI en verde, cobertura de lo crítico, *linters* |
| 5 | **Operación**: observabilidad, SLOs, alertas, respaldo, *runbooks*, **pruebas de carga** | Panel + alerta real + informe de carga |
| 6 | **Seguridad y fiabilidad**: modelo de amenazas aplicado, límites, reintentos, caos | Experimentos de caos documentados; secretos fuera del repo |
| 7 | **Usuarios**: ampliar a 10–50 usuarios, recoger *feedback*, medir uso | Métricas de producto y 10 mejoras priorizadas |
| 8 | **Cierre**: postmortem, retrospectiva, README, demostración de 10 minutos | Release 1.0.0 con changelog y **demo grabada** |

---

## 2. Decisiones de arquitectura: ADRs

Un **ADR** (*Architecture Decision Record*) es un documento **corto e inmutable** que registra **una** decisión importante: el **contexto**, la **decisión**, las **alternativas** consideradas y las **consecuencias** (también las malas). Su valor aparece **meses después** («¿por qué usamos esta base de datos?»): evita relitigar decisiones y enseña a quien llega.

**Plantilla (Markdown):**
```
# ADR-007: Usar PostgreSQL como base de datos principal
Estado: aceptado            (propuesto | aceptado | rechazado | obsoleto | reemplazado)
Fecha: 2026-03-01
Reemplazado por: ADR-012    (solo si el estado es "reemplazado")

## Contexto
Qué problema y qué restricciones (escala esperada, equipo, plazo, presupuesto).
## Decisión
Qué haremos, en una o dos frases claras.
## Alternativas
- MongoDB: por qué no.
- SQLite: por qué no.
## Consecuencias
Qué ganamos, qué perdemos, qué riesgos aceptamos y cómo los mitigamos.
```
**Reglas:** un ADR **no se edita** para cambiar la historia: si la decisión cambia, se escribe **uno nuevo** que lo **reemplaza**; se guardan en el repositorio (`docs/adr/0007-postgresql.md`) y se revisan en un PR; deben incluir **alternativas reales** (un ADR sin alternativas es una justificación, no una decisión); y se escriben **antes** de implementar, cuando aún se puede cambiar de opinión barato. `validar_adr` del Lab 6 es un **linter** de estas reglas: devuelve la lista de problemas (`sin_titulo`, `sin_estado`, `estado_invalido`, `falta_contexto`, `falta_decision`, `falta_consecuencias`, `sin_alternativas`, `reemplazado_sin_referencia`) y se puede ejecutar en CI para que **un ADR mal formado bloquee el PR**.

```python
import re, unicodedata

ESTADOS = {"propuesto", "aceptado", "rechazado", "obsoleto", "reemplazado"}

def validar_adr(texto):
    plano = "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))
    lineas = plano.splitlines(); r = []
    if not lineas or not re.match(r"^# ADR-\d{3,}:\s*\S", lineas[0]): r.append("sin_titulo")
    m = re.search(r"(?mi)^estado:\s*(\w+)", plano); estado = m.group(1).lower() if m else None
    if estado is None: r.append("sin_estado")
    elif estado not in ESTADOS: r.append("estado_invalido")
    for sec in ("contexto", "decision", "consecuencias"):
        if not re.search(rf"(?mi)^##\s+{sec}\s*$", plano): r.append(f"falta_{sec}")
    alt = re.search(r"(?mis)^##\s+alternativas\s*$(.*?)(?=^##\s|\Z)", plano)
    if not alt or not re.search(r"(?m)^\s*-\s+\S", alt.group(1)): r.append("sin_alternativas")
    if estado == "reemplazado" and not re.search(r"(?mi)^reemplazado por:\s*ADR-\d{3,}", plano): r.append("reemplazado_sin_referencia")
    return r

ADR = """# ADR-001: Usar SQLite al inicio
Estado: aceptado

## Contexto
Un solo servidor y menos de 50 usuarios.

## Decisión
SQLite con copias de seguridad diarias.

## Alternativas
- PostgreSQL: más operación de la que hace falta hoy.

## Consecuencias
Migrar a PostgreSQL si hay varios escritores (ADR futuro).
"""
assert validar_adr(ADR) == []
assert validar_adr(ADR.replace("## Alternativas\n- PostgreSQL: más operación de la que hace falta hoy.\n", "")) == ["sin_alternativas"]
assert validar_adr(ADR.replace("aceptado", "quizás")) == ["estado_invalido"]
assert validar_adr(ADR.replace("aceptado", "reemplazado")) == ["reemplazado_sin_referencia"]
assert validar_adr("") == ["sin_titulo", "sin_estado", "falta_contexto", "falta_decision", "falta_consecuencias", "sin_alternativas"]
```

**Cuántos ADRs:** en el capstone, de **5 a 12**: lenguaje y *framework*, base de datos, estilo de despliegue, autenticación, estrategia de pruebas, caché, cola/asincronía, observabilidad, manejo de datos personales. Los que **más valor** dan documentan una decisión **difícil de revertir**.

---

## 3. Calidad y entrega continua

- **Trunk-based + ramas cortas** con *feature flags* (Fase 5); **PRs pequeños** (< 400 líneas) con descripción, capturas y plan de pruebas. Usa la [checklist de revisión de código](../../plantillas_big_tech/CODE_REVIEW_CHECKLIST.md) también **para revisar tu propio PR antes de pedir revisión**.
- **Pirámide de pruebas**: muchas unitarias rápidas (lógica de dominio pura), algunas de integración (con la base de datos real en contenedor ⚠️) y pocas de extremo a extremo (el flujo crítico). Añade **pruebas de propiedad** o de comparación con una versión simple (como en el Lab 6) donde haya algoritmos.
- **Pipeline** ⚠️: `lint → tipos → pruebas → escaneo de secretos/dependencias → construir imagen → desplegar a *staging* → prueba de humo → promover a producción`. Una sola imagen inmutable promovida entre entornos (Fase 5).
- **Versionado y *releases*:** **SemVer** `MAYOR.MENOR.PARCHE` + **Conventional Commits** (`feat:`, `fix:`, `perf:`, `docs:`, `chore:`, `refactor:`, `test:`, `ci:`; `!` o un pie `BREAKING CHANGE:` marca un cambio incompatible). Con eso **la versión y el *changelog* se calculan automáticamente** (semantic-release, release-please ⚠️). El Lab 6 implementa la lógica:
  - `parsear_version("1.2.3-rc.1+build5")` → `(1, 2, 3, "rc.1")` (los metadatos `+…` no cuentan; los ceros a la izquierda se rechazan).
  - `comparar_versiones`: mayor, menor, parche; una versión **con** pre-release es **menor** que la misma sin ella; entre pre-releases: identificadores numéricos como números, alfanuméricos como texto, un numérico es menor que un alfanumérico y gana el más largo con prefijo igual (el orden oficial de semver.org: `1.0.0-alpha < 1.0.0-alpha.1 < 1.0.0-alpha.beta < 1.0.0-beta < 1.0.0-beta.2 < 1.0.0-beta.11 < 1.0.0-rc.1 < 1.0.0`).
  - `siguiente_version(version, commits)`: cualquier cambio incompatible → mayor (si la mayor es 0, sube la menor, como en `0.x`); si no, algún `feat` → menor; si no, algún `fix`/`perf` → parche; si nada cuenta, **no hay release**.
  - `generar_changelog(commits)`: secciones *Cambios incompatibles*, *Funcionalidades*, *Correcciones*, ignorando `chore/docs/test/…`.

```python
import re

def parsear(v):
    m = re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?", v)
    if not m: raise ValueError(v)
    return int(m[1]), int(m[2]), int(m[3]), m[4] or ""

def siguiente(version, commits):
    mayor, menor, parche, pre = parsear(version); nivel = 0
    for c in commits:
        primera = c.split("\n", 1)[0]
        if re.match(r"^\w+(\([^)]*\))?!:", primera) or "BREAKING CHANGE" in c: nivel = max(nivel, 3)
        elif re.match(r"^feat(\([^)]*\))?:", primera): nivel = max(nivel, 2)
        elif re.match(r"^(fix|perf)(\([^)]*\))?:", primera): nivel = max(nivel, 1)
    if nivel == 0: return version
    if pre: return f"{mayor}.{menor}.{parche}"
    if nivel == 3: return f"{mayor}.{menor + 1}.0" if mayor == 0 else f"{mayor + 1}.0.0"
    if nivel == 2: return f"{mayor}.{menor + 1}.0"
    return f"{mayor}.{menor}.{parche + 1}"

assert siguiente("1.4.2", ["fix: corrige redondeo"]) == "1.4.3"
assert siguiente("1.4.2", ["fix: x", "feat(api): nuevo endpoint"]) == "1.5.0"
assert siguiente("1.4.2", ["feat: x", "refactor!: cambia el contrato"]) == "2.0.0"
assert siguiente("1.4.2", ["docs: manual", "chore: deps", "no sigue el formato"]) == "1.4.2"        # sin release
assert siguiente("0.4.1", ["feat!: rompe"]) == "0.5.0" and siguiente("1.0.0-rc.1", ["fix: a"]) == "1.0.0"
assert siguiente("1.0.0", ["fix: no es!: ruptura"]) == "1.0.1"                                         # el '!' debe ir ANTES de ':' en el prefijo
for malo in ("1.2", "01.2.3", "v1.0.0"):
    try: parsear(malo); assert False
    except ValueError: pass
```

> **Un matiz de diseño que el Lab 6 prueba:** el *changelog* y la versión se calculan **a partir de la primera línea** del mensaje (para el `!`) y del texto completo (para `BREAKING CHANGE`). Si tu equipo no escribe commits convencionales **con disciplina** (revisión de PR o un *hook* `commit-msg` ⚠️), la automatización producirá versiones erróneas: la herramienta amplifica los hábitos, buenos o malos.

---

## 4. Pruebas de carga: k6 y Locust ⚠️

Una **prueba de carga** responde: **¿cuánto aguanta mi sistema, qué se rompe primero y cumple mis SLOs bajo la carga prevista?** Si no la haces tú, la hacen tus usuarios el día del lanzamiento.

### 4.1 Tipos
| Tipo | Forma | Pregunta |
|---|---|---|
| **Humo** (*smoke*) | 1–5 usuarios, 1 min | ¿Funciona el script y el sistema bajo carga mínima? |
| **Carga** (*load*) | Rampa a la carga **esperada** y meseta (30–60 min) | ¿Cumple los SLOs en el uso normal y en el pico previsto? |
| **Estrés** (*stress*) | Rampa **por encima** de lo esperado hasta que falle | ¿Dónde está el límite y **cómo falla** (degrada o se cae en cascada)? |
| **Pico** (*spike*) | Salto brusco (×5–×10) | ¿Se recupera? ¿Funcionan los límites y el autoescalado? |
| **Resistencia** (*soak*) | Carga media durante horas | ¿Hay fugas de memoria o de conexiones, crecimiento de la cola? |

### 4.2 Diseñar el perfil y calcular
`perfil_de_carga(etapas, paso)` del Lab 6 convierte `[(duración_s, usuarios_objetivo)]` en la rampa que ejecutaría k6 (`stages`) o Locust (`LoadTestShape`): **interpolación lineal** desde el valor anterior (se parte de 0), con saltos instantáneos para duración 0. Antes de lanzar, **calcula** la carga esperada con la **Ley de Little** (Fase 5): usuarios concurrentes `L = λ·W`; si esperas 200 peticiones/s con latencia de 100 ms, hay ~20 peticiones en vuelo; con *think time* de 5 s por usuario, 200 req/s ≈ 1 000 usuarios virtuales.

```python
def perfil_de_carga(etapas, paso=1):
    if paso <= 0 or any(d < 0 for d, _ in etapas): raise ValueError("paso > 0 y duraciones >= 0")
    total = sum(d for d, _ in etapas); puntos, t = [], 0
    while t <= total:
        previo, inicio, valor = 0, 0, None
        for dur, obj in etapas:
            if t < inicio + dur or (dur == 0 and t == inicio):
                valor = previo + (obj - previo) * (t - inicio) / dur if dur else obj
                break
            previo, inicio = obj, inicio + dur
        puntos.append((t, round(valor if valor is not None else previo))); t += paso
    return puntos

# Carga: rampa 60 s a 100 usuarios, meseta 120 s, bajada 60 s.
perfil = perfil_de_carga([(60, 100), (120, 100), (60, 0)], paso=30)
assert perfil == [(0, 0), (30, 50), (60, 100), (90, 100), (120, 100), (150, 100), (180, 100), (210, 50), (240, 0)]
# Pico: salto instantaneo (duracion 0) a 500 usuarios.
pico = dict(perfil_de_carga([(10, 50), (0, 500), (10, 500)], paso=5))
assert pico[10] == 500 and pico[5] == 25 and pico[0] == 0

# Dimensionar con la Ley de Little: lambda = usuarios / (latencia + tiempo de reflexion)
usuarios, latencia, reflexion = 1000, 0.1, 4.9
tasa = usuarios / (latencia + reflexion)                    # peticiones por segundo
assert abs(tasa - 200) < 1e-9 and abs(tasa * latencia - 20) < 1e-9      # 200 req/s con ~20 en vuelo
```

### 4.3 Scripts mínimos ⚠️ (no ejecutados al construir la academia)
**k6** (JavaScript; ejecuta con `k6 run carga.js`):
```js
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '1m', target: 100 },   // rampa
    { duration: '3m', target: 100 },   // meseta
    { duration: '30s', target: 0 },    // bajada
  ],
  thresholds: {                         // los SLOs se convierten en criterios de aprobado/suspenso
    http_req_failed:   ['rate<0.01'],   // menos del 1 % de errores
    http_req_duration: ['p(95)<300', 'p(99)<800'],   // percentiles, NO la media
  },
};

export default function () {
  const r = http.get(`${__ENV.BASE_URL}/api/items`);
  check(r, { 'status 200': (res) => res.status === 200 });
  sleep(1);                              // "tiempo de reflexion" del usuario
}
```
**Locust** (Python; ejecuta con `locust -f locustfile.py --host https://...`):
```py
from locust import HttpUser, task, between

class Usuario(HttpUser):
    wait_time = between(1, 3)            # tiempo de reflexion
    @task(5)                             # peso 5: lo mas frecuente
    def listar(self):
        self.client.get("/api/items")
    @task(1)
    def crear(self):
        self.client.post("/api/items", json={"nombre": "x"})
```

### 4.4 Cómo hacerlo bien
1. **Carga a tasa de llegada constante**, no solo «N usuarios que esperan la respuesta» (omisión coordinada, módulo 2): usa ejecutores de *arrival rate* (k6 `constant-arrival-rate`) ⚠️.
2. **Entorno parecido a producción** (mismo tamaño de base de datos y datos realistas); probar contra un servidor pequeño con una tabla vacía **no** dice nada.
3. **El generador de carga no debe ser el cuello de botella**: vigila su CPU y su red; distribúyelo si hace falta.
4. **Mide en el servidor**, no solo en el cliente: RED + saturación (CPU, memoria, conexiones, cola, *pool* de la base de datos, GC). El cuello de botella casi siempre es **un recurso agotado**, y lo ves en la métrica de **saturación**.
5. **Un cambio cada vez**: sube la carga por escalones y observa en cuál se dobla la curva de latencia (el «codo» de la Ley de Little: la latencia explota cuando la utilización pasa de ~70–80 %).
6. **Pruebas destructivas solo en entornos de prueba** y **nunca contra servicios de terceros** sin permiso (es indistinguible de un ataque de denegación de servicio).
7. **Informe**: perfil, versión del código, entorno, resultados (p50/p95/p99, errores, rendimiento), **cuello de botella hallado**, cambio hecho y **resultado después**. Guarda el informe en el repositorio; la próxima vez compáralo.

---

## 5. Operar: observabilidad, SLOs y fiabilidad (resumen aplicado)

Toda la teoría está en la Fase 5, módulo 4; el capstone la **aplica**:
- **Logs estructurados con `trace_id`**, **métricas RED** (y de saturación) expuestas en `/metrics`, un **panel** (Grafana ⚠️ o el de tu proveedor) con las señales doradas y **una sola alerta basada en SLO** (tasa de quema de presupuesto de error), no diez alertas de CPU.
- **SLO por escrito** (`docs/SLO.md`): p. ej. «el 99,5 % de las peticiones a `/api/*` tardan < 400 ms y el 99,9 % no devuelven 5xx, en 30 días». Eso da un **presupuesto de error** (en 30 días, 99,9 % = 43,2 min) que decide si se despliega o se estabiliza.
- **Copias de seguridad que **has restaurado** al menos una vez** (una copia que nunca restauraste es una esperanza). Define **RPO** (cuántos datos puedes perder) y **RTO** (cuánto puedes tardar en volver).
- **Runbooks** (qué hacer cuando suena cada alerta), **página de estado** o aviso a usuarios, y un canal de soporte.
- **Experimentos de caos** pequeños (matar el contenedor de la base de datos en *staging*; cortar la red a la API externa) con **hipótesis** y resultado anotado; el **postmortem sin culpa** de uno de ellos (real o simulado) es entregable.

### 5.1 Lista de «preparado para producción» (*production readiness*)
```python
REQUISITOS = {
    "bloqueantes": ["ci_verde", "secretos_fuera_del_repo", "copia_restaurada", "slo_definido", "alerta_por_slo", "runbook", "rollback_probado", "limites_de_tasa", "prueba_de_carga"],
    "importantes": ["trazas", "panel", "modelo_de_amenazas", "adr_al_dia", "changelog", "pagina_de_estado"],
}

def listo_para_produccion(estado):
    faltan_bloq = [r for r in REQUISITOS["bloqueantes"] if not estado.get(r)]
    faltan_imp = [r for r in REQUISITOS["importantes"] if not estado.get(r)]
    return (not faltan_bloq, faltan_bloq, faltan_imp)

estado = {r: True for r in REQUISITOS["bloqueantes"]}
ok, bloq, imp = listo_para_produccion(estado)
assert ok and bloq == [] and len(imp) == 6                # se puede lanzar, con deuda "importante" anotada
estado["copia_restaurada"] = False                         # la copia existe pero nunca se probo restaurar
ok, bloq, _ = listo_para_produccion(estado)
assert not ok and bloq == ["copia_restaurada"]             # BLOQUEA el lanzamiento
```

---

## 6. Proyecto: el capstone (criterios de aceptación)

**Entregables obligatorios:**
1. **URL en producción** (o paquete instalable) con **≥ 10 usuarios reales** durante ≥ 2 semanas y evidencia de uso (métricas anonimizadas, no capturas con datos personales).
2. **Repositorio** público (o privado con acceso a evaluadores) con README (qué hace, cómo se ejecuta en una orden, arquitectura, decisiones, límites), licencia, `CONTRIBUTING.md`, CI en verde y **historial de commits convencionales**.
3. **Design Doc** (plantilla) y **5–12 ADRs válidos** (`validar_adr` sin problemas).
4. **Pruebas**: unitarias + integración + al menos un conjunto de **pruebas de propiedad o comparación con una versión simple**; cobertura de lo crítico (no de todo).
5. **Informe de carga** (k6/Locust) con perfil, umbrales de SLO, **cuello de botella encontrado y corregido** y resultados antes/después.
6. **Observabilidad**: panel, SLO escrito y **alerta por tasa de quema**; runbook por alerta.
7. **Seguridad**: modelo de amenazas (STRIDE), secretos fuera del repo, dependencias escaneadas, cabeceras auditadas, política de datos personales (qué guardas, por cuánto tiempo).
8. **Fiabilidad**: copia restaurada (con fecha y tiempo medido), **≥ 3 experimentos de caos** y **un postmortem sin culpa**.
9. **Release 1.0.0** con *changelog* generado y **demo grabada de 10 minutos** (problema → solución → arquitectura → decisión difícil → qué falló → qué sigue).
10. **Retrospectiva** de una página: qué decidirías distinto, qué subestimaste (horas reales vs. estimadas) y qué aprendiste de los usuarios.

**Rúbrica (100 puntos):** Problema y usuarios reales 15 · Arquitectura y ADRs 15 · Calidad del código y pruebas 15 · Operación (observabilidad, SLO, copias, caos) 20 · Carga y rendimiento 10 · Seguridad y privacidad 10 · Documentación y demo 10 · Profundidad de la «T» (tu ruta) 5. **Aprobado: ≥ 75**, y **ningún bloque de «bloqueantes» incumplido**.

---

# PARTE II — Contribuir a Open Source

## 7. Por qué y cuándo

Contribuir a software libre es **el mejor entrenamiento real de lectura de código, revisión por pares y comunicación asíncrona**, y deja evidencia pública **verificable por cualquiera** (un PR aceptado en un proyecto conocido pesa más que un proyecto personal). También te hace **mantenedor potencial** y te expone a prácticas de calidad que quizá tu equipo no tenga. **Meta del campus: 3–5 PRs aceptados** (fusionados) en proyectos reales, **escalonados en dificultad**.

> **Sé honesto y respeta el tiempo ajeno.** Los mantenedores son voluntarios o están sobrecargados. Un PR que no entiendes, no probaste o generaste con una herramienta sin revisar **cuesta más tiempo del que ahorra**. Muchos proyectos tienen **políticas explícitas sobre contribuciones asistidas por IA**: léelas y cúmplelas; **declara** su uso cuando lo exijan y **tú eres responsable de cada línea** que envías.

## 8. Escalera de 5 PRs

| Nivel | Tipo de PR | Qué aprendes | Riesgo |
|---|---|---|---|
| **1** | **Documentación**: corregir un error, aclarar un ejemplo, traducir | El flujo completo (fork → rama → PR → revisión), tono y convenciones | Bajo |
| **2** | **Pruebas**: añadir un caso que faltaba o arreglar una prueba inestable | Leer el código **desde fuera**; la suite de pruebas del proyecto | Bajo |
| **3** | **Arreglo de un *bug* pequeño** etiquetado `good first issue` / `help wanted` | Reproducir, localizar, corregir, probar, y defender el cambio | Medio |
| **4** | **Mejora o funcionalidad pequeña** discutida **antes** en un *issue* | Diseñar con los mantenedores; compatibilidad hacia atrás | Medio |
| **5** | **Arreglo con impacto** (rendimiento, seguridad **por el canal privado indicado**, un *bug* difícil) o **revisar PRs de otros** | Profundidad en tu ruta; criterio | Alto |

### 8.1 Cómo elegir un proyecto
- **Que uses** (conoces su dolor) y que tenga **actividad reciente** (commits y respuestas en las últimas semanas), **mantenedores que responden** y un archivo `CONTRIBUTING.md`.
- **Tamaño asimilable**: empieza por proyectos medianos (miles de líneas, no millones). Herramientas CLI, bibliotecas de tu lenguaje y los proyectos que ya usas son buena puerta.
- Listados: **goodfirstissue.dev**, **up-for-grabs.net**, la etiqueta `good first issue` en GitHub, **firsttimersonly.com** ⚠️ (verifica su vigencia).
- **Señales de alerta**: *issues* sin respuesta durante meses, PRs ignorados, tono hostil, sin pruebas ni CI.

### 8.2 El flujo técnico (Git Bash o PowerShell) ⚠️ *no ejecutado aquí*
```powershell
git clone https://github.com/<tu-usuario>/<proyecto>.git        # tras hacer "Fork" en GitHub
cd <proyecto>
git remote add upstream https://github.com/<organizacion>/<proyecto>.git
git fetch upstream
git switch -c fix/mensaje-de-error-claro upstream/main          # una rama por cambio, desde la rama principal actual
# ... edita, ejecuta las pruebas y el linter del proyecto (lee CONTRIBUTING.md) ...
git add -p                                                      # revisa CADA trozo antes de preparar el commit
git commit -m "fix(parser): mensaje de error claro en JSON vacío"   # sigue la convención de commits del proyecto
git push -u origin fix/mensaje-de-error-claro
gh pr create --fill                                              # o desde la web; rellena la plantilla del PR
```
**Antes de abrir el PR:** lee `CONTRIBUTING.md` y el `CODE_OF_CONDUCT.md`; comprueba si **ya hay un PR o un *issue* asignado**; **comenta en el *issue*** que lo vas a abordar (y **no desaparezcas**: si no puedes, dilo); firma el **DCO/CLA** si lo exigen; ejecuta pruebas y *linters* localmente; **un PR = un propósito** y **pequeño**.

### 8.3 Cómo redactar un buen PR
```
Título: fix(parser): informar un error claro cuando el JSON de entrada está vacío
Qué cambia y por qué: (1-3 frases + enlace al issue: "Fixes #1234")
Cómo lo probé: pruebas nuevas (X), ejecuté la suite completa en Windows y Linux, pasos manuales
Impacto/compatibilidad: no cambia la API pública / cambia el mensaje del error (documentado)
Capturas o salida antes/después (si procede)
Checklist: [x] pruebas [x] documentación [x] changelog (si lo exigen)
```
**Durante la revisión:** responde **a todo comentario** con cortesía; agradece; si no estás de acuerdo, **argumenta con datos** y acepta la decisión del mantenedor (es su proyecto); haz los cambios **en commits adicionales** y avisa cuando estén listos; **no te tomes personal** una petición de cambios: es la forma habitual de colaboración. Si pasan semanas sin respuesta, un recordatorio amable tras 1–2 semanas es razonable; después, sigue adelante.

### 8.4 Licencias (orientación general, **no asesoría legal**)
- **Permisivas** (MIT, BSD, Apache-2.0): se puede usar casi para cualquier fin, incluido software cerrado; Apache-2.0 añade una cláusula explícita de patentes.
- **Copyleft** (GPL, AGPL, LGPL): los trabajos derivados que se distribuyen deben mantenerse bajo condiciones similares; la AGPL extiende la obligación a servicios en red.
- **Tus contribuciones** quedan bajo la licencia del proyecto (o el acuerdo que firmes). No copies código de fuentes con licencia incompatible, ni de tu empleador sin permiso: **comprueba tu contrato** si contribuyes desde un trabajo.
- **Tu capstone:** elige una licencia **explícita** (sin ella, por defecto, nadie puede reutilizarlo) y decláralo en el repositorio.

### 8.5 Más allá del código
**Triaje de *issues*** (reproducir, etiquetar, pedir datos), **revisar PRs de otros**, **responder preguntas**, **mejorar la documentación y los ejemplos**, **traducir**, **reportar bugs con un caso mínimo reproducible**. Un buen reporte de *bug* incluye: versión, sistema, pasos para reproducir, resultado esperado frente al obtenido y un ejemplo mínimo.

---

# PARTE III — Portafolio, carrera y siguiente etapa

## 9. Tu evidencia pública
Un empleador (o un cliente) no puede ver lo que sabes, **solo lo que has mostrado**. Prepara:
1. **Perfil de GitHub**: un README personal breve (quién eres, tu ruta, 3 proyectos con enlace), repositorios **anclados** con README cuidado (qué hace, captura/demo, cómo ejecutarlo, decisiones, límites).
2. **Capstone** con demo, ADRs, informe de carga y postmortem **visibles**.
3. **PRs a Open Source** enlazados con una línea de contexto cada uno («corregí X en Y: usado por Z»).
4. **Artículos o charlas** (1 cada trimestre): explicar algo que aprendiste con rigor te hace recordar y te da visibilidad. Un buen tema: «**lo que medí**» (resultados con números).
5. **CV de una página**: logros **cuantificados** y verificables («reduje el p99 de 800 ms a 120 ms…», «500 usuarios activos», «3 PRs aceptados en X»), no listas de tecnologías. **Historia de «T»**: *dónde soy profundo, dónde soy amplio y qué prueba tengo*.
6. **Currículum técnico mínimo viable**: enlaces que funcionan, sin datos privados, sin claves en el historial de Git (revisa con un escáner de secretos).

## 10. Trayectoria: de junior a senior y más allá
- **Senior no es «más años»**: es **alcance e impacto** (decisiones que afectan a varios equipos), **autonomía** (traes la solución, no solo la pregunta), **criterio** (qué **no** construir), **mentoría** y **comunicación escrita**. *Staff Engineer* (Larson) describe arquetipos (*Tech Lead*, *Architect*, *Solver*, *Right Hand*) y que el trabajo se desplaza de escribir código a **alinear, decidir y desbloquear**.
- **Hábitos que escalan:** documentación como código, **revisión de código generosa y rápida**, *design docs* antes de construir, métricas antes de opinar, **postmortems sin culpa**, enseñar lo que sabes.
- **Primeros 90 días en un empleo:** (1) **aprender** el sistema, el negocio y las personas; (2) **arreglar algo pequeño** pronto (primer PR en la primera semana); (3) **documentar lo que no estaba documentado** mientras lo aprendes; (4) **pedir feedback** a las 2, 6 y 12 semanas; (5) elegir **un problema de impacto** con tu responsable.
- **Cuidado de ti:** aprendizaje sostenible (los plazos largos ganan a los sprints), descanso, relaciones fuera de la pantalla, **límites** con el trabajo. La industria premia a quienes **permanecen aprendiendo durante décadas**.

## 11. Evaluación de cierre de la Fase 6 y de toda la Academia
**Para cerrar la Fase 6:**
1. Los 4 módulos marcados y las 8 tareas del campus completas en `index.html`.
2. `python ejercicios/fase_06/verificar_fase_06.py` → **6/6 labs**.
3. Quiz de la Fase 6 con ≥ 80 %.
4. **Capstone en producción** que cumple los 10 entregables y la rúbrica (≥ 75, sin bloqueantes incumplidos).
5. **3–5 PRs fusionados** en proyectos Open Source (con enlaces), al menos uno de nivel 3 o superior.
6. **≥ 6 simulacros de entrevista** realizados y su *feedback* archivado, y **banco STAR** completo.

**Para graduarte de la Academia:** las 6 fases al 100 % en `index.html` y sus laboratorios en verde (`verificar_fase_0X.py` de cada fase), **más** tres artefactos públicos: el **capstone**, el **proyecto de tu ruta** y un **portafolio** con PRs y *write-ups*. Y lo más importante: **un Cuaderno Técnico vivo** que seguirás alimentando.

---

## Errores típicos de este módulo
| Error | Consecuencia | Qué hacer |
|---|---|---|
| Elegir un capstone sin hablar con usuarios | Producto que nadie quiere | 5 entrevistas antes de escribir código |
| Alcance de «la gran plataforma» | Nunca llega a producción | Recortar a un flujo vertical y desplegarlo en la semana 3 |
| ADRs escritos después, para justificar | Pierden su valor | Escribirlos antes de implementar, con alternativas reales |
| Prueba de carga contra un entorno de juguete | Cifras inservibles | Datos y tamaño realistas; tasa de llegada constante |
| Mirar solo el promedio en la carga | Se oculta la cola | Umbrales sobre p95/p99 y errores |
| Copia de seguridad nunca restaurada | Pérdida de datos al necesitarla | Restaurar de verdad y medir el tiempo |
| Alertas por todo (CPU, memoria…) | Fatiga y alertas ignoradas | Pocas alertas, basadas en SLO y con *runbook* |
| Versionar «a mano» sin convención | Releases erráticos | SemVer + commits convencionales + automatización |
| PR gigante o con varios propósitos | Rechazo o semanas de revisión | Un propósito, pequeño, con pruebas |
| Abrir PRs sin leer `CONTRIBUTING.md` ni hablar antes | Trabajo desperdiciado | Comentar en el *issue* y seguir las normas |
| Desaparecer tras reclamar un *issue* | Bloqueas a otros | Avisa si no puedes continuar |
| Enviar código que no entiendes (o generado sin revisar) | Cargas a los mantenedores | Entender, probar y cumplir la política de IA del proyecto |
| Portafolio de «tutoriales con otro color» | Poca evidencia | Un producto real con usuarios y medidas |

## Ejercicios guiados
1. **Entrevistas de usuarios.** Haz 5 entrevistas (20 min) con la guía: ¿cómo lo hacen hoy?, ¿cuándo fue la última vez?, ¿qué probaron?, ¿qué les costó? **No presentes tu solución.** Resume los patrones en media página y decide si el problema merece 120 horas.
2. **Tres ADRs en un fin de semana.** Escribe ADRs para lenguaje/framework, base de datos y despliegue de tu capstone; pásalos por `validar_adr`; pídele a alguien que haga de abogado del diablo sobre una de las alternativas.
3. **Versionado automático.** Escribe 15 mensajes de commit (con distintos tipos, ámbitos y un cambio incompatible), calcula la versión con `siguiente_version` y genera el changelog; compáralo con lo que daría `release-please` ⚠️.
4. **Prueba de carga a tu API.** Diseña el perfil con `perfil_de_carga` para humo, carga, estrés y pico; calcula con Little el número de usuarios virtuales para tu carga esperada; ejecuta con k6 o Locust ⚠️ y escribe el informe con el cuello de botella.
5. **Restaura una copia de seguridad.** Simula la pérdida de tu base de datos y restáurala desde la copia; mide el RTO real y compáralo con el que prometiste.
6. **Tu primer PR (nivel 1).** Encuentra una errata o una explicación poco clara en la documentación de un proyecto que uses y ábrelo. Anota el tiempo total y qué te sorprendió del proceso.
7. **Reproduce un bug (nivel 3).** Elige un *issue* `good first issue`, reprodúcelo localmente con un caso mínimo **antes** de tocar código y comenta tu hallazgo en el *issue*.
8. **Revisa un PR ajeno.** Elige un PR abierto de un proyecto que uses y escribe una revisión constructiva (aunque no la publiques) con la [checklist](../../plantillas_big_tech/CODE_REVIEW_CHECKLIST.md); compárala con la revisión real cuando se cierre.
9. **Postmortem de tu capstone.** Provoca un fallo controlado (corta la base de datos 5 minutos en *staging*), documenta la línea de tiempo, el impacto, la causa y las acciones con la [plantilla](../../plantillas_big_tech/BLAMELESS_POSTMORTEM.md).
10. **Demo de 10 minutos.** Grábate presentando tu capstone y revisa: ¿se entiende el problema en 60 segundos? ¿muestras una decisión difícil? ¿admites lo que falló?

## Preguntas de entrevista (sobre este módulo)
1. Háblame del proyecto del que más orgulloso estás: problema, usuarios, decisiones, qué falló y qué mediste.
2. ¿Qué es un ADR y por qué no se editan? ¿Qué decisión de tu proyecto fue difícil de revertir y cómo la documentaste?
3. ¿Cómo diseñarías una prueba de carga para un servicio nuevo? ¿Qué es la omisión coordinada y por qué la media engaña?
4. ¿Cómo decides si desplegar con un presupuesto de error casi agotado?
5. ¿Cómo manejarías un incidente a las 3 a. m. y qué cambiarías después?
6. Cuéntame de una contribución a Open Source: cómo elegiste el proyecto, cómo fue la revisión y qué aprendiste.
7. ¿Qué haces cuando un mantenedor rechaza tu PR?
8. ¿Cómo versionas un servicio con clientes que no actualizan? ¿Qué es un cambio incompatible?
9. ¿Qué significa «senior» para ti y qué evidencia darías?
10. ¿Cómo equilibras velocidad y calidad en un proyecto con un plazo apretado?
11. ¿Cómo manejas los datos personales de tus usuarios en tu capstone?
12. Si tuvieras 6 meses más sobre este proyecto, ¿qué harías primero y por qué?

## Cierre del módulo
- [ ] Capstone en producción con ≥ 10 usuarios reales y los 10 entregables completos.
- [ ] 5–12 ADRs válidos, informe de carga con cuello de botella corregido, SLO y alerta por quema, copia restaurada, ≥ 3 experimentos de caos y un postmortem.
- [ ] **3–5 PRs fusionados** en proyectos reales (con enlaces) y una revisión de PR ajeno.
- [ ] Portafolio público con README, demo, CV de una página y mi historia de «T».
- [ ] Lab 6 (partes A y B) en verde y `verificar_fase_06.py` en 6/6.
- [ ] Mi plan para los próximos 12 meses (qué voy a profundizar, a quién voy a pedir mentoría, qué voy a publicar) está en el Cuaderno Técnico.

⬅️ [Módulo 3 — Papers y entrevistas](modulo_03.md) · ➡️ [README de la Fase 6](README_FASE.md) · 🎓 [Volver al índice de la Academia](../../index.html)
