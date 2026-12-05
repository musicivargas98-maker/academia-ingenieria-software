# Módulo 3 — POO, errores, persistencia y testing

**Semanas 6–8 · Referentes:** CS50x (Python, OOP), CS 61A (Objetos), *Automate the Boring Stuff* (archivos), MIT 6.031 (testing, adelanto).
**Laboratorio asociado:** `lab05_cuenta.py` · **Proyecto 1** (Gestor CLI)

## 1. Programación orientada a objetos (POO)

### 1.1 Idea central
Un **objeto** agrupa **estado** (datos) y **comportamiento** (métodos) manteniendo sus **invariantes**: reglas que siempre deben cumplirse (ej. "el saldo nunca es negativo").

```python
class CuentaBancaria:
    def __init__(self, titular: str, saldo_centavos: int = 0):
        if saldo_centavos < 0:
            raise ValueError("saldo inicial negativo")
        self._titular = titular
        self._saldo = saldo_centavos          # entero: evita errores de float

    @property
    def saldo(self) -> int:
        return self._saldo

    def depositar(self, monto: int) -> None:
        if monto <= 0:
            raise ValueError("monto debe ser > 0")
        self._saldo += monto

    def retirar(self, monto: int) -> None:
        if monto <= 0:
            raise ValueError("monto debe ser > 0")
        if monto > self._saldo:
            raise FondosInsuficientes(self._saldo, monto)
        self._saldo -= monto
```

### 1.2 Los cuatro pilares (con criterio)
| Pilar | Qué es | Ejemplo |
|---|---|---|
| **Encapsulación** | Oculta el estado; solo se modifica por métodos que cuidan invariantes | `_saldo` + `depositar()` |
| **Abstracción** | Exponer qué hace, no cómo | `cuenta.retirar(500)` |
| **Herencia** | Reutilizar y especializar (es-un) | `CuentaAhorro(CuentaBancaria)` |
| **Polimorfismo** | Mismo mensaje, distinto comportamiento | `figura.area()` en `Circulo`/`Rectangulo` |

### 1.3 Composición sobre herencia
Herencia = acoplamiento fuerte. Pregunta antes: ¿**es un** o **tiene un**?
```python
# ❌ Herencia forzada: Pila "es una" lista → expone insert(0), sort()...
class Pila(list): ...

# ✅ Composición: Pila "tiene una" lista y expone solo lo necesario
class Pila:
    def __init__(self):
        self._items = []
    def push(self, x): self._items.append(x)
    def pop(self):
        if not self._items:
            raise IndexError("pop de pila vacía")
        return self._items.pop()
    def __len__(self): return len(self._items)
```

### 1.4 Polimorfismo y duck typing
```python
from abc import ABC, abstractmethod
import math

class Figura(ABC):
    @abstractmethod
    def area(self) -> float: ...

class Circulo(Figura):
    def __init__(self, r): self.r = r
    def area(self): return math.pi * self.r ** 2

class Rectangulo(Figura):
    def __init__(self, a, b): self.a, self.b = a, b
    def area(self): return self.a * self.b

total = sum(f.area() for f in [Circulo(1), Rectangulo(2, 3)])   # sin if/elif por tipo
```
"Si camina como pato y hace cuac como pato…": a Python le basta con que el objeto tenga el método.

### 1.5 Métodos especiales y dataclasses
```python
from dataclasses import dataclass, field
from datetime import date

@dataclass(frozen=True)          # inmutable, __eq__, __repr__, __hash__ gratis
class Transaccion:
    fecha: date
    monto_centavos: int
    categoria: str
    nota: str = ""

    def __post_init__(self):
        if self.monto_centavos == 0:
            raise ValueError("monto no puede ser 0")
```
Otros: `__str__`, `__repr__`, `__eq__`, `__lt__`, `__len__`, `__iter__`, `__enter__/__exit__`.

## 2. Manejo de errores

### 2.1 Excepciones propias
```python
class GestorError(Exception):
    """Base de los errores del dominio."""

class FondosInsuficientes(GestorError):
    def __init__(self, saldo, pedido):
        super().__init__(f"saldo {saldo} insuficiente para retirar {pedido}")
        self.saldo, self.pedido = saldo, pedido
```
### 2.2 Estructura try/except/else/finally
```python
try:
    datos = json.loads(texto)
except json.JSONDecodeError as e:
    raise GestorError(f"archivo corrupto: {e}") from e   # conserva la causa
else:
    procesar(datos)
finally:
    limpiar()
```
**Reglas:**
1. Captura **excepciones específicas**.
2. Falla **rápido y ruidoso** (valida al entrar).
3. No uses excepciones para el flujo normal.
4. Mensajes de error: qué pasó, con qué valor, qué hacer.
5. En CLI: `sys.exit(1)` con mensaje en `stderr`.

### 2.3 Context managers
```python
with open("datos.json", encoding="utf-8") as f:
    datos = json.load(f)          # se cierra aunque haya excepción
```

## 3. Persistencia: archivos, JSON y CSV

### 3.1 Rutas con `pathlib`
```python
from pathlib import Path
base = Path.home() / ".gestor"
base.mkdir(exist_ok=True)
ruta = base / "datos.json"
```
### 3.2 JSON con escritura atómica
```python
import json, os, tempfile
from pathlib import Path

def guardar_json(ruta: Path, datos) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=ruta.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
        os.replace(tmp, ruta)          # atómico: o queda el viejo o el nuevo
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise

def cargar_json(ruta: Path, por_defecto):
    if not ruta.exists():
        return por_defecto
    with ruta.open(encoding="utf-8") as f:
        return json.load(f)
```
Por qué atómico: si el programa muere a mitad de escritura, un `open("w")` directo deja el archivo **truncado y los datos perdidos**.

### 3.3 CSV
```python
import csv
with open("export.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["fecha", "monto", "categoria"])
    w.writeheader()
    w.writerows(filas)
```
`newline=""` evita líneas en blanco extra en Windows.

### 3.4 Serialización de objetos
Convierte a diccionarios simples (`to_dict` / `from_dict`) y versiona el esquema:
```python
{"version": 1, "transacciones": [{"fecha": "2025-01-31", "monto_centavos": 1250, ...}]}
```

## 4. CLI con `argparse`
```python
import argparse, sys

def construir_parser():
    p = argparse.ArgumentParser(prog="gestor", description="Gestor financiero CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    add = sub.add_parser("add", help="Agregar transacción")
    add.add_argument("monto", type=float)
    add.add_argument("--cat", default="general")

    sub.add_parser("list", help="Listar transacciones")
    return p

def main(argv=None) -> int:
    args = construir_parser().parse_args(argv)
    try:
        ...
        return 0
    except GestorError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
```
Diseño: `main(argv)` recibe argumentos → **testeable** sin lanzar un subproceso.

## 5. Testing

### 5.1 Pirámide en esta fase
Muchos tests **unitarios** (rápidos, de funciones/clases), algunos de **integración** (persistencia con directorios temporales).

### 5.2 `unittest` (incluido en Python)
```python
import unittest
from cuenta import CuentaBancaria, FondosInsuficientes

class TestCuenta(unittest.TestCase):
    def setUp(self):
        self.c = CuentaBancaria("Ana", 1000)

    def test_deposito_aumenta_saldo(self):
        self.c.depositar(500)
        self.assertEqual(self.c.saldo, 1500)

    def test_retiro_mayor_al_saldo_falla(self):
        with self.assertRaises(FondosInsuficientes):
            self.c.retirar(2000)
        self.assertEqual(self.c.saldo, 1000)     # el estado no cambió

    def test_monto_no_positivo(self):
        for m in (0, -5):
            with self.subTest(monto=m):
                with self.assertRaises(ValueError):
                    self.c.depositar(m)

if __name__ == "__main__":
    unittest.main()
```
Ejecutar: `python -m unittest -v` · descubrimiento: `python -m unittest discover`.

### 5.3 Qué probar (checklist de casos)
- Camino feliz.
- **Bordes**: vacío, un elemento, máximo, mínimo, cero.
- **Errores**: entradas inválidas, archivo inexistente, JSON corrupto.
- **Invariantes** tras fallos (el estado no queda a medias).
- **Regresión**: un test por cada bug que arreglas.

### 5.4 TDD (Red → Green → Refactor)
1. **Red:** escribe un test que falla.
2. **Green:** el código mínimo para pasarlo.
3. **Refactor:** limpia con la red de seguridad de los tests.

### 5.5 Pruebas con archivos temporales
```python
import tempfile, unittest
from pathlib import Path

class TestAlmacen(unittest.TestCase):
    def test_guardar_y_cargar(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "x.json"
            guardar_json(ruta, {"a": 1})
            self.assertEqual(cargar_json(ruta, None), {"a": 1})
```
### 5.6 Cobertura
```bash
pip install coverage
coverage run -m unittest discover
coverage report -m
```
Cobertura alta no garantiza calidad, pero cobertura baja garantiza ceguera.

## 6. Depuración
1. **Reproduce** el bug de forma mínima.
2. **Lee el traceback** de abajo hacia arriba: la última línea es el error; la penúltima, dónde.
3. **Hipótesis → experimento**: un `print` o `breakpoint()` por hipótesis.
4. `breakpoint()` abre `pdb`: `n` (next), `s` (step), `c` (continue), `p expr`, `l`, `q`.
5. Bisección: comenta la mitad del código/commits (`git bisect`).
6. **Rubber duck**: explica el problema en voz alta.
7. Escribe el test que lo reproduce, arréglalo y cierra con un mini-postmortem.

## 7. Errores comunes vs. criterio de ingeniero
| Error común | Criterio de ingeniero |
|---|---|
| Dinero con `float` | Enteros en centavos o `Decimal` |
| Atributos públicos modificados desde fuera | Propiedades y métodos que protegen invariantes |
| Herencia para reutilizar código | Composición; herencia solo para "es-un" real |
| `except Exception: pass` | Manejar o propagar con contexto; nunca silenciar |
| Escribir el JSON directamente con `open("w")` | Escritura atómica con archivo temporal |
| Tests que dependen del orden o del disco real | Tests independientes con `tempfile` |
| `print` para comunicar errores | `stderr` + código de salida |
| Probar todo a mano | Test automatizado reproducible |

## 8. Ejercicios guiados
1. Añade a `CuentaBancaria` historial de movimientos y `__repr__`.
2. Crea `CuentaAhorro` con tasa de interés usando composición (una `PoliticaInteres`).
3. Escribe `guardar_json` y un test que simule un fallo a mitad de escritura.
4. Convierte un script de 100 líneas con `input()` en funciones + `main(argv)` y pruébalo.

## 9. Preguntas de entrevista técnica
1. ¿Herencia vs. composición? Da un ejemplo donde la herencia sea un error.
2. ¿Qué es un invariante de clase? ¿Cómo lo proteges?
3. Diferencia entre `@staticmethod`, `@classmethod` y método de instancia.
4. ¿Por qué no usar `float` para dinero?
5. ¿Qué hace `with`? Implementa un context manager con `__enter__/__exit__`.
6. ¿Cómo testearías una función que lee la hora actual o llama a una API?  (inyección de dependencias / mocks)
7. ¿Qué es un test frágil? ¿Cómo lo evitas?
8. Explica el principio de responsabilidad única con un ejemplo.

**Anterior:** [modulo_02.md](modulo_02.md) · **Siguiente:** [modulo_04.md](modulo_04.md)
