"""Ejecuta todos los laboratorios de la Fase 3 y muestra un resumen por lab.

Uso (desde cualquier carpeta):
    python ejercicios/fase_03/verificar_fase_03.py
"""

import io
import sys
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

LABS = [
    ("Lab 1 · Lógica digital y ALU", "test_lab01_logica_digital"),
    ("Lab 2 · CPU, ensamblador y caché", "test_lab02_cpu_memoria"),
    ("Lab 3 · Procesos, memoria y archivos", "test_lab03_procesos_memoria"),
    ("Lab 4 · Concurrencia", "test_lab04_concurrencia"),
    ("Lab 5 · Redes (IP, HTTP, DNS, TCP)", "test_lab05_redes"),
    ("Lab 6 · Shell y servidor HTTP", "test_lab06_shell_http"),
]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    total_ok = 0
    print("=" * 60)
    print(" ACADEMIA · Fase 3 — verificación de laboratorios")
    print("=" * 60)
    for titulo, modulo in LABS:
        suite = unittest.defaultTestLoader.loadTestsFromName(modulo)
        resultado = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
        # Un test con varios subTest fallidos cuenta una sola vez.
        fallidos = {getattr(t, "test_case", t).id() for t, _ in resultado.failures + resultado.errors}
        fallos = len(fallidos)
        ok = resultado.testsRun - fallos
        estado = "✅ COMPLETO" if fallos == 0 else f"⏳ {fallos} test(s) pendientes"
        print(f" {titulo:<38} {ok:>3}/{resultado.testsRun:<3} {estado}")
        total_ok += fallos == 0
    print("-" * 60)
    print(f" Labs completados: {total_ok}/{len(LABS)}")
    print("=" * 60)
    return 0 if total_ok == len(LABS) else 1


if __name__ == "__main__":
    sys.exit(main())
