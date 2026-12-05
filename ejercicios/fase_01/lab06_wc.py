"""Laboratorio 6 — Clon mínimo de `wc` y `grep` (Módulo 4 / Proyecto 2).

Las funciones `ejecutar_*` NO imprimen ni leen sys.argv: reciben `argv` y
`stdin` y devuelven (codigo_salida, stdout, stderr). Así son 100 % testeables;
en tu proyecto real las conectarás a sys.argv / sys.stdin / sys.exit.

Ejecuta los tests:
    python -m unittest test_lab06_wc -v
"""

import re
from pathlib import Path


def contar_texto(texto: str) -> tuple:
    """Devuelve (lineas, palabras, bytes) igual que `wc`.

    lineas   = cantidad de '\\n'            ("a b\\nc" -> 1)
    palabras = secuencias separadas por espacio en blanco
    bytes    = tamaño en UTF-8
    contar_texto("a b\\nc") -> (1, 3, 5)
    """
    raise NotImplementedError("Completa contar_texto")


def filtrar_lineas(lineas, patron, ignorar_mayusculas=False, invertir=False,
                   regex=False) -> list:
    """Filtra líneas (sin '\\n') que coinciden con `patron`.

    Devuelve una lista de tuplas (numero_de_linea_desde_1, linea).
      * regex=False: `patron` es una subcadena literal.
      * regex=True : `patron` es una expresión regular (re.search).
      * ignorar_mayusculas: no distingue mayúsculas de minúsculas.
      * invertir: devuelve las líneas que NO coinciden (como grep -v).
    Una regex inválida debe propagar re.error.
    """
    raise NotImplementedError("Completa filtrar_lineas")


def ejecutar_wc(argv: list, stdin: str = "") -> tuple:
    """Simula `wc [-l] [-w] [-c] [archivo...]`.

    * Sin opciones muestra líneas, palabras y bytes (en ese orden).
    * Sin archivos lee `stdin` (texto) y no imprime nombre.
    * Cada contador se alinea a la derecha en 7 columnas, separados por un
      espacio, seguidos de " nombre" cuando hay archivo. Línea terminada en '\\n'.
    * Con 2+ archivos añade al final una línea "total".
    * Los archivos se leen como bytes (los bytes se cuentan del archivo real) y
      se decodifican en UTF-8 con errors="replace" para líneas y palabras.
    * Archivo inexistente: stderr "wc: NOMBRE: No such file or directory\\n",
      se sigue con los demás y el código de salida final es 1.
    * Opción desconocida: código 2 y mensaje en stderr.
    * Se admiten opciones combinadas: -lw
    """
    raise NotImplementedError("Completa ejecutar_wc")


def ejecutar_grep(argv: list, stdin: str = "") -> tuple:
    """Simula `grep [-n] [-i] [-v] [-E] patron [archivo...]`.

    * Sin archivos busca en `stdin`.
    * -n antepone el número de línea ("3:texto"); -i ignora mayúsculas;
      -v invierte; -E interpreta el patrón como regex (sin -E es literal).
    * Con 2+ archivos antepone "archivo:" a cada línea de salida
      (y con -n queda "archivo:3:texto").
    * Código de salida: 0 si hubo alguna coincidencia, 1 si ninguna, 2 si hubo
      error (falta el patrón, opción desconocida, regex inválida o archivo
      inexistente; este último con stderr
      "grep: NOMBRE: No such file or directory\\n").
    * Se admiten opciones combinadas: -in
    """
    raise NotImplementedError("Completa ejecutar_grep")
