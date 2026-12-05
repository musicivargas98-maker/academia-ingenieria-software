"""Laboratorio 5 — POO, excepciones y persistencia JSON atómica (Módulo 3).

Ejecuta los tests:
    python -m unittest test_lab05_cuenta -v
"""

import json
import os
import tempfile
from pathlib import Path


class GestorError(Exception):
    """Base de los errores del dominio (ya definida; no la modifiques)."""


class FondosInsuficientes(GestorError):
    """Se intentó retirar más de lo disponible.

    Debe guardar los atributos `saldo` y `pedido`, y su mensaje (str(e)) debe
    mencionar ambos valores. Ej.: "saldo 500 insuficiente para retirar 900".
    """

    def __init__(self, saldo: int, pedido: int):
        raise NotImplementedError("Completa FondosInsuficientes.__init__")


class CuentaBancaria:
    """Cuenta con saldo en CENTAVOS (enteros, nunca floats).

    Invariantes:
      * titular: str no vacía (tras strip). Si no, ValueError.
      * saldo_centavos inicial: int >= 0. Si no, ValueError.
      * Todo monto de depósito/retiro: int > 0 (los bool y floats NO valen).
        Si no, ValueError.
      * Nunca queda un saldo negativo: retirar de más lanza FondosInsuficientes
        y el estado NO cambia.

    API:
      titular (propiedad de solo lectura)
      saldo (propiedad de solo lectura, int)
      depositar(monto) / retirar(monto)
      historial (propiedad): lista NUEVA de tuplas ("deposito"|"retiro", monto)
          en orden cronológico. El saldo inicial NO cuenta como movimiento.
          Modificar la lista devuelta no debe afectar a la cuenta.
      to_dict() -> {"titular": str, "saldo_centavos": int,
                    "historial": [["deposito", 500], ...]}
      from_dict(d) (classmethod) -> reconstruye una cuenta idéntica
      __repr__ -> "CuentaBancaria(titular='Ana', saldo=1500)"
    """

    def __init__(self, titular: str, saldo_centavos: int = 0):
        raise NotImplementedError("Completa CuentaBancaria.__init__")

    @property
    def titular(self) -> str:
        raise NotImplementedError

    @property
    def saldo(self) -> int:
        raise NotImplementedError

    @property
    def historial(self) -> list:
        raise NotImplementedError

    def depositar(self, monto: int) -> None:
        raise NotImplementedError("Completa depositar")

    def retirar(self, monto: int) -> None:
        raise NotImplementedError("Completa retirar")

    def to_dict(self) -> dict:
        raise NotImplementedError("Completa to_dict")

    @classmethod
    def from_dict(cls, d: dict) -> "CuentaBancaria":
        raise NotImplementedError("Completa from_dict")

    def __repr__(self) -> str:
        raise NotImplementedError("Completa __repr__")


def guardar_json(ruta, datos) -> None:
    """Guarda `datos` como JSON (UTF-8, indent=2, ensure_ascii=False) de forma
    ATÓMICA: escribe en un archivo temporal del MISMO directorio y luego usa
    os.replace. Si algo falla (p. ej. datos no serializables):
      * el archivo original queda intacto,
      * no queda ningún archivo temporal,
      * se propaga la excepción original.
    Crea los directorios padre si no existen. `ruta` puede ser str o Path.
    """
    raise NotImplementedError("Completa guardar_json")


def cargar_json(ruta, por_defecto=None):
    """Carga un JSON. Si el archivo no existe devuelve `por_defecto`.
    Si el contenido no es JSON válido, lanza GestorError (con `from e`)
    mencionando la ruta en el mensaje.
    """
    raise NotImplementedError("Completa cargar_json")
