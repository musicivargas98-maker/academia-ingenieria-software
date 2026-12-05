"""Ejecuta todos los laboratorios de la Fase 2 y muestra un resumen por lab.

Uso (desde cualquier carpeta):
    python ejercicios/fase_02/verificar_fase_02.py
"""

import io
import sys
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

LABS = [
    ("Lab 1 · Matemática discreta", "test_lab01_discretas"),
    ("Lab 2 · Estructuras lineales y hash", "test_lab02_lineales"),
    ("Lab 3 · Árboles, heaps, tries, UF", "test_lab03_arboles"),
    ("Lab 4 · Ordenamiento y búsqueda", "test_lab04_ordenamiento"),
    ("Lab 5 · Backtracking, greedy, DP", "test_lab05_paradigmas"),
    ("Lab 6 · Grafos", "test_lab06_grafos"),
]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    total_ok = 0
    print("=" * 60)
    print(" ACADEMIA · Fase 2 — verificación de laboratorios")
    print("=" * 60)
    for titulo, modulo in LABS:
        suite = unittest.defaultTestLoader.loadTestsFromName(modulo)
        resultado = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
        # Un test con varios subTest fallidos cuenta una sola vez.
        fallidos = {getattr(t, "test_case", t).id() for t, _ in resultado.failures + resultado.errors}
        fallos = len(fallidos)
        ok = resultado.testsRun - fallos
        estado = "✅ COMPLETO" if fallos == 0 else f"⏳ {fallos} test(s) pendientes"
        print(f" {titulo:<36} {ok:>3}/{resultado.testsRun:<3} {estado}")
        total_ok += fallos == 0
    print("-" * 60)
    print(f" Labs completados: {total_ok}/{len(LABS)}")
    print("=" * 60)
    return 0 if total_ok == len(LABS) else 1


if __name__ == "__main__":
    sys.exit(main())
