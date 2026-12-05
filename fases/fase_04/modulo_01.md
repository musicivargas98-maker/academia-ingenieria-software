# Módulo 1 — Código mantenible y testing: SOLID, patrones, refactoring y TDD

**Semanas 1–3 · Referentes:** MIT 6.031 (*Software Construction*), *A Philosophy of Software Design* (Ousterhout), *Refactoring* (Fowler), *Software Engineering at Google* (caps. de pruebas y revisión de código), *Google Engineering Practices*, *Test-Driven Development by Example* (Beck), *Growing Object-Oriented Software, Guided by Tests*.
**Laboratorio asociado:** `lab01_patrones_solid.py` (46 tests).
**Temas del campus:** *Clean Code, SOLID, refactorización y patrones* · *Testing: pirámide, TDD y E2E* (la parte E2E con Playwright se ve en el módulo 4).

> **Idea central:** el software se escribe una vez y se **modifica** cientos de veces. Un diseño es bueno si cambiar una regla de negocio cuesta tocar **un solo lugar** y si los tests te dicen en segundos si rompiste algo. Todo lo de este módulo (SOLID, patrones, TDD) son técnicas para bajar el **coste del cambio**; si una técnica lo sube, no la uses.

## 1. ¿Qué es "buen código"?

### 1.1 Complejidad: lo que de verdad duele
Ousterhout define la complejidad como *todo lo que hace difícil entender o modificar el sistema*. Se manifiesta de tres formas:
1. **Amplificación del cambio:** una modificación aparentemente simple obliga a tocar muchos sitios (el mismo `if tipo == "premium"` copiado en 12 archivos).
2. **Carga cognitiva:** cuánto debes saber para hacer un cambio con seguridad (efectos laterales ocultos, estado global, orden de llamadas implícito).
3. **Incógnitas desconocidas:** no sabes qué código hay que tocar ni qué puede romperse. Es la peor: no hay forma de pedir ayuda a una pregunta que ni sabes formular.

Sus causas son dos: **dependencias** (un trozo de código no se entiende ni cambia aislado) y **oscuridad** (la información importante no es evidente: nombres vagos, excepciones silenciosas, constantes mágicas).

### 1.2 Acoplamiento y cohesión
- **Acoplamiento:** cuánto sabe un módulo de los *detalles* de otro. Bajo = puedes cambiar uno sin tocar el otro.
- **Cohesión:** cuánto pertenece junto lo que hay dentro de un módulo. Alta = el módulo hace *una cosa* y sus partes se necesitan entre sí.

```python
# ❌ Alto acoplamiento: la regla de negocio conoce el correo, la BD y el formato del log.
import sqlite3, smtplib

def registrar(email, password):
    conn = sqlite3.connect("prod.db")                    # dependencia concreta y global
    conn.execute("INSERT INTO usuarios VALUES (?, ?)", (email, password))
    smtplib.SMTP("smtp.empresa.com").sendmail("a@b", email, "Bienvenido")   # ¿cómo pruebas esto?
```
```python
# ✅ Acoplamiento bajo: la regla depende de *capacidades* que le entregan por el constructor.
class ServicioRegistro:
    def __init__(self, repo, hasher, notificador):
        self.repo, self.hasher, self.notificador = repo, hasher, notificador

    def registrar(self, email, password):
        usuario = self.repo.guardar((email, self.hasher(password)))
        self.notificador(email)
        return usuario

# En un test, las dependencias son objetos triviales:
guardados, avisos = [], []
class RepoFalso:
    def guardar(self, u):
        guardados.append(u); return u

ServicioRegistro(RepoFalso(), lambda p: "hash:" + p, avisos.append).registrar("a@x.com", "12345678")
assert guardados == [("a@x.com", "hash:12345678")] and avisos == ["a@x.com"]
```

### 1.3 Módulos profundos frente a superficiales
Un módulo **profundo** ofrece una interfaz pequeña y esconde mucha funcionalidad (el modelo de archivos de Unix: `open/read/write/close` esconde discos, cachés, permisos y buffers). Uno **superficial** tiene una interfaz casi tan compleja como su implementación (una clase con 15 *getters* y *setters* que solo reenvían). Regla práctica: **si añadir una clase no oculta nada, no ahorra nada**.

## 2. SOLID con criterio
SOLID no son leyes: son **síntomas a vigilar**. Cada letra responde a un dolor concreto.

### S — Responsabilidad única (*Single Responsibility*)
"Un módulo debe tener **una razón para cambiar**" (es decir, responder a un único actor). Síntoma: cambias el formato del informe y rompes el cálculo.
```python
# ❌ Tres razones de cambio en una clase: cálculo, formato y persistencia.
class Informe:
    def __init__(self, ventas): self.ventas = ventas
    def total(self): return sum(self.ventas)
    def en_texto(self): return f"TOTAL: {self.total() / 100:.2f}"
    def guardar(self, ruta): open(ruta, "w").write(self.en_texto())

# ✅ Separadas: cada una cambia por su propio motivo.
def total(ventas): return sum(ventas)
def formatear(total_centavos): return f"TOTAL: {total_centavos / 100:.2f}"
def guardar(ruta, texto):
    with open(ruta, "w", encoding="utf-8") as f: f.write(texto)

assert formatear(total([1050, 950])) == "TOTAL: 20.00"
```

### O — Abierto/cerrado (*Open/Closed*)
Abierto a la **extensión**, cerrado a la **modificación**: añadir un caso nuevo = añadir código nuevo, no editar el existente. Es exactamente la primera parte del Lab 1 (`Descuento`).
```python
class Descuento:                                  # interfaz
    def aplicar(self, subtotal): raise NotImplementedError

class Porcentaje(Descuento):
    def __init__(self, p): self.p = p
    def aplicar(self, subtotal): return subtotal - subtotal * self.p // 100

def total_a_pagar(subtotal, descuento):           # no conoce los tipos concretos
    return descuento.aplicar(subtotal)

class DosPorUno(Descuento):                       # extensión: NO se toca total_a_pagar
    def aplicar(self, subtotal): return subtotal // 2

assert total_a_pagar(1000, Porcentaje(10)) == 900
assert total_a_pagar(1000, DosPorUno()) == 500
```
**Cuándo NO:** si solo existe un descuento y nadie ha pedido otro, una función simple es mejor. Abre el diseño en el **segundo** caso real (Regla de tres).

### L — Sustitución de Liskov
Un subtipo debe poder usarse **donde se espera el tipo base sin que el programa se rompa**. El ejemplo clásico: `Cuadrado` hereda de `Rectangulo`; el código que asigna `ancho` y `alto` por separado y espera `área = ancho × alto` falla con un cuadrado.
```python
class Rectangulo:
    def __init__(self, ancho, alto): self.ancho, self.alto = ancho, alto
    def area(self): return self.ancho * self.alto

class Cuadrado(Rectangulo):                       # ❌ rompe la expectativa "ancho y alto son independientes"
    def __init__(self, lado): super().__init__(lado, lado)
    @property
    def ancho(self): return self.alto
    @ancho.setter
    def ancho(self, v): self.alto = v

def agrandar_ancho(r):
    r.ancho = 10
    r.alto = 2
    return r.area()                               # contrato esperado: 20

assert agrandar_ancho(Rectangulo(1, 1)) == 20
assert agrandar_ancho(Cuadrado(1)) == 4           # ¡no es 20! El subtipo viola el contrato
```
Señales de violación de Liskov: subclases que lanzan `NotImplementedError` para un método heredado, que endurecen precondiciones o debilitan postcondiciones, o código con `isinstance` para tratar "casos especiales". **Remedio:** composición y jerarquías por *comportamiento*, no por "es-un" del mundo real.

### I — Segregación de interfaces
Los clientes no deben depender de métodos que no usan. En Python se expresa con `typing.Protocol` pequeños.
```python
from typing import Protocol

class Lector(Protocol):
    def read(self, n: int) -> bytes: ...

def contar_bytes(origen: Lector) -> int:           # solo exige "read": archivos, sockets o BytesIO sirven
    total = 0
    while chunk := origen.read(4):
        total += len(chunk)
    return total

import io
assert contar_bytes(io.BytesIO(b"hola mundo")) == 10
```

### D — Inversión de dependencias
Los módulos de **alto nivel** (reglas de negocio) no dependen de los de **bajo nivel** (BD, red, reloj); ambos dependen de **abstracciones**, y quien ensambla las piezas es el "punto de entrada" (*composition root*). Beneficio inmediato: **tests rápidos y deterministas** (el reloj, el correo y la BD se sustituyen). Es la segunda mitad del Lab 1 (`ServicioRegistro`).

> **Contrapeso (Ousterhout):** dividir en muchas clases diminutas puede *aumentar* la complejidad. SOLID es una herramienta para reducir dependencias, no un objetivo de "más clases".

## 3. Patrones de diseño que sí usarás cada semana
Un patrón es un **nombre** para una solución recurrente: su mayor valor es el vocabulario común ("esto es un Repository"). Cada uno resuelve un problema; si no tienes el problema, no uses el patrón.

| Patrón | Problema que resuelve | Python idiomático | Lab 1 |
|---|---|---|---|
| **Strategy** | Varios algoritmos intercambiables | Clases con el mismo método, o simplemente **funciones** | `Descuento`, `Combinado` |
| **Observer** | Notificar a N interesados sin acoplarlos | Lista de *callbacks*, bus de eventos | `EventBus` |
| **Factory / Registro** | Crear objetos por nombre sin `if/elif` | `dict` + decorador de registro | `Registro` |
| **Repository** | Aislar el acceso a datos del dominio | Clase con `guardar/obtener/buscar...` | `RepoUsuariosMemoria` |
| **Adapter** | Encajar una API ajena en tu interfaz | Clase envoltorio que traduce | `AdaptadorPasarela` |
| **Decorator** | Añadir comportamiento transversal (reintentos, caché, log) | `@decorador` con `functools.wraps` | `reintentar`, `memoizar_con_ttl` |
| **Result / Either** | Errores esperados como valores | `Ok`/`Err` | `Ok`, `Err`, `intentar` |

### 3.1 Observer con aislamiento de fallos
```python
class EventBus:
    def __init__(self):
        self.handlers, self.errores = {}, []

    def suscribir(self, evento, fn):
        self.handlers.setdefault(evento, []).append(fn)
        return lambda: self.handlers[evento].remove(fn)       # cancelar

    def publicar(self, evento, **datos):
        ok = 0
        for fn in list(self.handlers.get(evento, [])):        # copia: un handler puede cancelarse
            try:
                fn(evento, datos); ok += 1
            except Exception as e:                            # un suscriptor roto no detiene a los demás
                self.errores.append((evento, e))
        return ok

bus, recibidos = EventBus(), []
bus.suscribir("pago", lambda e, d: 1 / 0)                     # handler defectuoso
bus.suscribir("pago", lambda e, d: recibidos.append(d["monto"]))
assert bus.publicar("pago", monto=500) == 1 and recibidos == [500]
assert isinstance(bus.errores[0][1], ZeroDivisionError)
```
**Trampa clásica:** un *observer* que se suscribe y nunca se desuscribe es una **fuga de memoria** (el bus mantiene la referencia). Por eso `suscribir` devuelve `cancelar()`.

### 3.2 Decorator: reintentos sin dormir en los tests
```python
import functools, time

def reintentar(veces, excepciones=(Exception,), dormir=time.sleep, espera=0.0):
    def deco(fn):
        @functools.wraps(fn)                                  # conserva __name__ y __doc__
        def envoltura(*a, **k):
            for intento in range(veces):
                try:
                    return fn(*a, **k)
                except excepciones:
                    if intento == veces - 1:
                        raise                                 # relanza la ÚLTIMA excepción original
                    dormir(espera * 2 ** intento)             # backoff exponencial
        return envoltura
    return deco

dormidos, estado = [], {"n": 0}

@reintentar(4, (ConnectionError,), dormir=dormidos.append, espera=0.5)
def llamar_api():
    """Llama a una API inestable."""
    estado["n"] += 1
    if estado["n"] < 3:
        raise ConnectionError("caída")
    return "ok"

assert llamar_api() == "ok" and dormidos == [0.5, 1.0]        # el test no duerme: `dormir` es inyectable
assert llamar_api.__name__ == "llamar_api"
```
> **Práctica de producción:** añade *jitter* aleatorio al *backoff* para que miles de clientes no reintenten sincronizados, y solo reintenta operaciones **idempotentes** (módulo 3).

### 3.3 Result: errores esperados como valores
```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Ok:
    valor: object
    def and_then(self, fn): return fn(self.valor)

@dataclass(frozen=True)
class Err:
    error: object
    def and_then(self, fn): return self                       # el primer error corta la cadena

def parsear(texto):
    return Ok(int(texto)) if texto.isdigit() else Err(f"no es un entero: {texto!r}")

def dividir_100(n):
    return Ok(100 // n) if n else Err("división por cero")

assert parsear("4").and_then(dividir_100) == Ok(25)
assert parsear("0").and_then(dividir_100) == Err("división por cero")
assert parsear("x").and_then(dividir_100) == Err("no es un entero: 'x'")
```
**Criterio:** usa excepciones para lo **excepcional** (bug, disco lleno) y valores para lo **esperado** (validación de entrada, "no encontrado"); no mezcles estilos dentro del mismo módulo.

## 4. Olores de código y refactorización

### 4.1 Catálogo mínimo de olores
| Olor | Síntoma | Refactorización típica |
|---|---|---|
| **Método largo** | No cabe en una pantalla; comentarios que "titulan" bloques | *Extract Function* |
| **Condicional que se repite** | El mismo `if tipo == ...` en varios sitios | *Replace Conditional with Polymorphism* / tabla de estrategias |
| **Número/cadena mágica** | `if estado == 3`, `* 0.21` | Constante con nombre o `Enum` |
| **Lista larga de parámetros** | 6+ argumentos que viajan juntos | *Introduce Parameter Object* (`dataclass`) |
| **Envidia de características** | Un método usa más datos de otra clase que de la suya | *Move Method* |
| **Cambio divergente / escopeta** | Una razón de cambio toca muchas clases (o una clase cambia por muchas razones) | Reagrupar responsabilidades |
| **Obsesión por primitivos** | Emails, dinero o ids como `str`/`float` sueltos | Tipo de dominio pequeño |
| **Código duplicado** | Copia-pega | Extraer, **pero solo** si es duplicación de *conocimiento*, no de coincidencia |
| **Comentario que explica *qué*** | `# suma uno a i` | Renombrar; el comentario debe explicar el *por qué* |

### 4.2 El procedimiento seguro (refactorizar ≠ reescribir)
1. **Congela el comportamiento con tests de caracterización:** si no hay tests, escribe unos que fijen lo que el código hace *hoy* (aunque te parezca raro).
2. Da **pasos pequeños** (minutos, no horas), ejecuta los tests tras cada paso y haz *commit* cuando estén en verde.
3. Nunca mezcles **refactor** y **cambio de comportamiento** en el mismo commit: el revisor no podrá distinguir qué cambió.
4. Si un paso rompe tests, **revierte** (`git restore`) en lugar de "arreglar hacia delante".

```python
# ANTES: cadena condicional duplicada en cada nueva regla.
def precio_final(tipo, total):
    if tipo == "vip":
        return total - total * 20 // 100
    elif tipo == "empleado":
        return total - total * 30 // 100
    elif tipo == "estudiante":
        return total - total * 10 // 100
    return total

# Paso 0: tests de caracterización (congelan el comportamiento actual).
casos = [("vip", 1000, 800), ("empleado", 1000, 700), ("estudiante", 1000, 900),
         ("normal", 1000, 1000), ("desconocido", 55, 55), ("vip", 999, 800)]
for tipo, total, esperado in casos:
    assert precio_final(tipo, total) == esperado, (tipo, total)

# DESPUÉS: datos en lugar de ramas (abierto/cerrado). Mismos tests, mismo resultado.
DESCUENTOS = {"vip": 20, "empleado": 30, "estudiante": 10}

def precio_final(tipo, total):
    return total - total * DESCUENTOS.get(tipo, 0) // 100

for tipo, total, esperado in casos:
    assert precio_final(tipo, total) == esperado, (tipo, total)
```
Observa el `("vip", 999, 800)`: el test de caracterización capturó el redondeo (999 − 199 = 800). Si hubieras "mejorado" el redondeo durante el refactor, habrías cambiado el negocio sin avisar.

## 5. Testing: pirámide, TDD y dobles de prueba

### 5.1 La pirámide
```
          ▲  pocos, lentos, frágiles
         /E2E\        navegador real, flujos de usuario (Playwright)
        /──────\
       /Integra-\     varios módulos + BD real / red local
      /  ción    \
     /────────────\
    /  Unitarias   \  muchos, rápidos (ms), deterministas, sin E/S
   ▼────────────────▼
```
- **Unitarias:** una unidad de lógica, sin red ni disco ni reloj real. Deben correr en **milisegundos**: si tu suite tarda minutos, nadie la ejecutará.
- **Integración:** comprueban que las piezas encajan (tu repositorio contra una **BD real**, tu API contra su serialización). Detectan los bugs que los dobles esconden.
- **E2E:** pocos y críticos (registro, pago). Lentos y propensos a falsos fallos; úsalos para los **3–5 flujos que no pueden romperse**.
- **Anti-patrón del "cono de helado":** muchos E2E y casi nada unitario → suite lenta, intermitente y poco informativa.

### 5.2 Un buen test
Cumple **FIRST**: *Fast, Isolated, Repeatable, Self-validating, Timely*. Estructura **Arrange-Act-Assert** (preparar, actuar, comprobar) y **una idea por test**. El nombre cuenta la regla: `test_un_pago_duplicado_no_se_cobra_dos_veces`, no `test_pago_2`.

**Tests deterministas:** el tiempo, el azar, el orden de iteración de un `set` y la red son fuentes clásicas de *flakiness*. Se inyectan:
```python
def hace_falta_renovar(emitido_en, ahora, ttl=3600):
    return ahora - emitido_en >= ttl                     # `ahora` es un parámetro, no time.time()

assert not hace_falta_renovar(emitido_en=1000, ahora=1000 + 3599)
assert hace_falta_renovar(emitido_en=1000, ahora=1000 + 3600)   # el límite exacto, sin esperar una hora
```

### 5.3 TDD: rojo, verde, refactor
1. **Rojo:** escribe un test que falle por la razón correcta (la funcionalidad no existe).
2. **Verde:** escribe **el código más simple** que lo haga pasar (aunque sea una trampa obvia).
3. **Refactor:** limpia manteniendo todo en verde.
Beneficios: el diseño nace *desde el uso* (si es difícil de probar, es difícil de usar), cada línea existe por un motivo y tienes una red de seguridad desde el minuto uno. Mini-*kata* (un carrito de compras en tres ciclos):

```python
import unittest

# --- Ciclo 1 (rojo): "un carrito vacío vale 0".  Verde mínimo: return 0.
# --- Ciclo 2 (rojo): "suma precio × cantidad".   Verde: sumar en un bucle (el `return 0` desaparece).
# --- Ciclo 3 (rojo): "no admite cantidades <= 0". Verde: validar y lanzar ValueError.
class Carrito:
    def __init__(self):
        self.lineas = []

    def agregar(self, nombre, precio_centavos, cantidad=1):
        if cantidad <= 0:
            raise ValueError("cantidad debe ser > 0")
        self.lineas.append((nombre, precio_centavos, cantidad))

    def total(self):
        return sum(precio * cantidad for _, precio, cantidad in self.lineas)

class TestCarrito(unittest.TestCase):
    def test_vacio_vale_cero(self):
        self.assertEqual(Carrito().total(), 0)

    def test_suma_precio_por_cantidad(self):
        c = Carrito(); c.agregar("pan", 250, 2); c.agregar("leche", 199)
        self.assertEqual(c.total(), 699)

    def test_rechaza_cantidades_no_positivas(self):
        for malo in (0, -1):
            with self.assertRaises(ValueError):
                Carrito().agregar("pan", 250, malo)

import io
suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestCarrito)
resultado = unittest.TextTestRunner(verbosity=0, stream=io.StringIO()).run(suite)
assert resultado.wasSuccessful()                      # en tu proyecto: python -m unittest -v
```
**Cuándo TDD brilla:** lógica de dominio con reglas claras (precios, permisos, máquinas de estados). **Cuándo cuesta:** interfaces gráficas, exploración de una API desconocida (haz primero un *spike* desechable y luego reescribe con tests).

### 5.4 Dobles de prueba: *fake* frente a *mock*
| Doble | Qué es | Úsalo para |
|---|---|---|
| **Dummy** | Relleno que nunca se usa | Satisfacer un parámetro obligatorio |
| **Stub** | Devuelve respuestas fijas | Controlar la entrada indirecta |
| **Spy** | Registra cómo lo llamaron | Comprobar una salida indirecta |
| **Mock** | Spy con **expectativas preprogramadas** que hace fallar el test | Verificar una *interacción* concreta (p. ej. "se llamó a `cobrar` una vez") |
| **Fake** | **Implementación real simplificada** (BD en memoria, reloj manual) | Casi todo lo demás |

```python
from unittest.mock import Mock

class Servicio:
    def __init__(self, repo): self.repo = repo
    def alta(self, email):
        if self.repo.existe(email):
            raise ValueError("duplicado")
        self.repo.guardar(email)

# Con MOCK: el test conoce la implementación (qué métodos y en qué orden).
repo = Mock(); repo.existe.return_value = False
Servicio(repo).alta("a@x.com")
repo.guardar.assert_called_once_with("a@x.com")

# Con FAKE: el test comprueba el COMPORTAMIENTO observable.
class RepoEnMemoria:
    def __init__(self): self.datos = set()
    def existe(self, e): return e in self.datos
    def guardar(self, e): self.datos.add(e)

repo = RepoEnMemoria(); s = Servicio(repo)
s.alta("a@x.com")
try:
    s.alta("a@x.com"); raise AssertionError("debió fallar")
except ValueError:
    pass
assert repo.datos == {"a@x.com"}
```
Si mañana `alta` hace `repo.guardar_si_no_existe(email)`, el test del **mock** se rompe aunque el comportamiento sea idéntico; el del **fake** seguiría pasando si el fake implementa la nueva operación. Regla: *mockea fronteras que cuestan o son impredecibles* (red, pasarelas de pago, correo) y usa **fakes** para tu propio dominio.

### 5.5 Pruebas con propiedades y comparación con un modelo
Los tests por ejemplos prueban lo que *imaginaste*. Una **propiedad** afirma algo para *muchas* entradas generadas al azar (con semilla fija para reproducirla). Dos patrones muy rentables: **idempotencia/invariantes** y **comparar con un modelo simple**.
```python
import random

def normalizar_email(texto):
    return texto.strip().lower()

rnd = random.Random(42)                                      # semilla fija: el fallo se puede reproducir
alfabeto = " AbZ@.x\t9"
for _ in range(2000):
    s = "".join(rnd.choice(alfabeto) for _ in range(rnd.randint(0, 12)))
    una = normalizar_email(s)
    assert normalizar_email(una) == una                      # propiedad: idempotente
    assert una == una.strip()                                # propiedad: nunca queda con espacios en los bordes
    assert una == una.lower()
```
El Lab 3 (árbol B contra un `dict`) y el Lab 6 (`repartir` suma siempre exactamente el monto) aplican esta técnica intensivamente.

### 5.6 Cobertura: útil, no suficiente
La cobertura de **líneas** dice qué código se *ejecutó*, no qué se *verificó*. Un test sin aserciones da 100 %.
```python
def envio_gratis(total_centavos):              # regla de negocio: gratis desde 5000 centavos INCLUSIVE
    if total_centavos > 5000:                  # BUG: debía ser >=
        return True
    return False

assert envio_gratis(10000) is True             # estas dos aserciones ejecutan el 100 % de las líneas...
assert envio_gratis(100) is False
assert envio_gratis(5000) is False             # ...y el bug sigue vivo: la regla decía True
```
- Mide **ramas** (`coverage run --branch`) y prueba los **límites** (0, 1, n−1, n, n+1, vacío, máximo).
- El **mutation testing** (concepto) cambia tu código a propósito (`>` por `>=`) y comprueba que *algún test falle*; si ninguno falla, tu suite no vigila esa línea.
- Exige cobertura alta en la **lógica crítica** (permisos, dinero, multi-tenancy), no un 80 % global que se alcanza con getters.

## 6. Revisión de código (*code review*)
Lo que más mejora a un equipo después de los tests. Guía (*Google Engineering Practices*):
- **Cambios pequeños** (< 400 líneas): se revisan bien y se revierten fácil. Un PR de 3 000 líneas no se revisa: se aprueba.
- La pregunta del revisor: *¿mejora la salud del código?* No busca perfección; busca que el código **no empeore** y que el autor aprenda.
- Orden de lectura: **diseño** → funcionalidad → complejidad → **tests** → nombres → comentarios → estilo (el estilo lo automatiza el linter).
- Comenta con **preguntas y razones**, no órdenes: "¿qué ocurre si `items` está vacío? Este camino parece dividir por cero" vs "arregla esto".
- Prefijos útiles: `Nit:` (opcional), `Pregunta:`, `Bloqueante:`. Elogia lo bien hecho.
- Como autor: descripción con **qué, por qué y cómo probarlo**; auto-revisa tu *diff* antes de pedir revisión.
Usa el [checklist de revisión](../../plantillas_big_tech/CODE_REVIEW_CHECKLIST.md) de la Academia.

## 7. Laboratorio de este módulo

### Lab 1 — Patrones y SOLID (`ejercicios/fase_04/lab01_patrones_solid.py`)
| Parte | Qué construyes | Idea a dominar |
|---|---|---|
| 1 | `Descuento`, `Porcentaje`, `MontoFijoSiSuperaMinimo`, `Combinado`, `calcular_total` | Strategy + abierto/cerrado; dinero en enteros |
| 2 | `EventBus` | Observer, `cancelar()`, comodín `"*"`, aislamiento de fallos |
| 3 | `Registro` | Factory por nombre y errores accionables |
| 4 | `RepoUsuariosMemoria`, `ServicioRegistro` | Repository + inyección de dependencias; orden de validaciones |
| 5 | `AdaptadorPasarela` | Adapter: confinar lo "feo" de un sistema heredado |
| 6 | `reintentar`, `memoizar_con_ttl` | Decoradores, `functools.wraps`, reloj y `sleep` inyectables |
| 7 | `Ok`, `Err`, `intentar` | Errores como valores, composición con `and_then` |

**Cómo abordarlo:** lee los tests antes de escribir código: **expresan el diseño** (p. ej. hay un test que añade un descuento nuevo sin modificar `calcular_total`). Ve de la parte 1 a la 7 y ejecuta `python -m unittest test_lab01_patrones_solid -v` tras cada clase. Cuando todo pase, **refactoriza** tu propia solución (nombres, duplicación) con los tests como red.

## 8. Errores comunes vs. criterio de ingeniero
| Error común | Criterio de ingeniero |
|---|---|
| Aplicar un patrón "porque sí" | Nombra el *problema* que resuelve; si no lo tienes, una función simple basta |
| Herencia para reutilizar código | Composición; herencia solo si hay una relación de **sustitución** real |
| Clases con un solo método y estado compartido | Una función; o un objeto que oculte complejidad (módulo profundo) |
| `except Exception: pass` | Captura lo que sabes tratar, registra el resto y no escondas errores |
| Mockear todo, incluso tu dominio | *Fakes* para el dominio; mocks solo en fronteras costosas |
| Tests que dependen de `time.time()`, `random` o el orden de un `set` | Inyecta reloj y semilla; ordena antes de comparar |
| Un test que comprueba 8 cosas | Un comportamiento por test, con nombre que cuente la regla |
| Refactor + cambio de comportamiento en el mismo commit | Commits separados: primero el refactor (verde), luego el cambio |
| Duplicación eliminada por apariencia (dos cosas que solo *se parecen* hoy) | Elimina la duplicación de **conocimiento**; tolera la coincidencia |
| Perseguir 100 % de cobertura | Cobertura alta en lo crítico + pruebas de límites + propiedades |

## 9. Ejercicios guiados
1. Toma un `if/elif` real de 8 ramas (tuyo o de un proyecto abierto), escribe **tests de caracterización** y refactoriza a una tabla de estrategias. Haz un commit por paso.
2. Añade al Lab 1 un descuento `LlevaNPagaM(n, m)` **sin modificar** `calcular_total`; demuestra con un test que no cambió ninguna línea existente.
3. Implementa `EventBus.suscribir_una_vez(evento, fn)` (se cancela tras la primera entrega) usando solo la API pública.
4. Escribe, con TDD estricto (un commit por ciclo), una clase `LimiteDiario` que impida superar N operaciones por día con un reloj inyectable. Anota qué diseño surgió "desde el uso".
5. Reescribe un test lleno de `Mock` como test con un *fake*; compara cuántas líneas del test dependen de la implementación.
6. Escribe una prueba por propiedades para `reintentar`: para cualquier `veces` entre 1 y 6 y cualquier número de fallos previos, el total de llamadas es `min(fallos+1, veces)` y los tiempos dormidos suman lo esperado.
7. Diseña un ejemplo de violación de Liskov **de tu dominio** (no Rectángulo/Cuadrado) y corrígelo con composición.
8. Mide la cobertura de ramas (`pip install coverage`; `coverage run --branch -m unittest` y `coverage report -m`) de tu Lab 1 y encuentra la rama que ningún test ejecuta.
9. Revisa un PR ajeno (de código abierto) con el checklist: escribe 5 comentarios con razón y prefijo, y 1 elogio concreto.
10. (Reto) Escribe un *mutador* de 30 líneas con `ast` que cambie `>` por `>=` en una función y ejecute tu suite; comprueba que algún test falla (si no, tu suite no vigila ese límite).

## 10. Preguntas de entrevista técnica
1. ¿Qué son acoplamiento y cohesión? Da un ejemplo de código con alto acoplamiento y cómo lo reducirías.
2. Explica SOLID con un ejemplo real de tu código. ¿Cuál es el principio más malinterpretado y por qué?
3. ¿Cuándo **no** aplicarías un patrón de diseño? ¿Qué es la Regla de tres?
4. Diferencia entre herencia y composición. ¿Qué es el principio de sustitución de Liskov? Ejemplo de violación.
5. ¿Qué es la inyección de dependencias y qué ventaja concreta da para las pruebas?
6. Strategy frente a State frente a Polymorphism: ¿en qué se parecen y en qué no?
7. ¿Cómo refactorizas código heredado sin tests? ¿Qué es un test de caracterización?
8. Explica la pirámide de pruebas. ¿Qué problemas trae un "cono de helado"?
9. ¿Qué es TDD y cuáles son sus límites? ¿Cuándo lo evitarías?
10. *Mock* frente a *fake* frente a *stub*: ¿cuál prefieres y por qué?
11. Tu suite tiene 95 % de cobertura y aun así se coló un bug: ¿cómo puede pasar y qué haces para evitarlo?
12. ¿Cómo haces tests deterministas con tiempo, azar o concurrencia?
13. ¿Qué buscas en una revisión de código y qué haces cuando no estás de acuerdo con el autor?
14. ¿Qué haría que un PR de 2 000 líneas fuera aceptable? ¿Cómo lo dividirías?

## 11. Cierre del módulo
Termina cuando: (1) el **Lab 1** pasa sus 46 tests, (2) puedes explicar cada patrón con el *problema* que resuelve y una situación donde **no** usarlo, (3) has refactorizado un fragmento con tests de caracterización, y (4) has hecho al menos una revisión de código con el checklist. Anota en el Cuaderno Técnico de `index.html` tres decisiones de diseño con su *trade-off*.

**Siguiente:** [modulo_02.md](modulo_02.md) — SQL avanzado, internos de bases de datos y caché.

**Fase:** [README_FASE.md](README_FASE.md)
