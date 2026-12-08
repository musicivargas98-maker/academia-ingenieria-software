"""Genera js/manifest.js: el índice de lecciones que usa index.html.

Para cada documento de DOCS guarda la ruta, el título (h1), los ids de las
secciones h2 (mismo algoritmo de ids que js/markdown.js), sus títulos, los
minutos estimados de lectura y la fase. También indexa los términos del
glosario para la búsqueda global (Ctrl+K). Así la web no necesita descargar
las ~40 lecciones para mostrar el índice.

Uso (Windows, PowerShell o Git Bash, desde cualquier carpeta):
    python scripts/generar_manifest.py

Vuelve a ejecutarlo cada vez que agregues o renombres secciones (## ...) en
un .md, y antes de hacer git push. Termina con código 1 si falta un archivo.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "js" / "manifest.js"

# Documentos generales (ruta, etiqueta). Las fases se agregan abajo.
GENERALES = [
    ("00_GUIA_Y_HABITOS_BIG_TECH.md", "Guía de estudio y hábitos"),
    ("MALLA_CURRICULAR_MAESTRA.md", "Malla curricular maestra"),
    ("Academia_Ingenieria_Software.md", "Visión general de la Academia"),
    ("Reglas_del_Proyecto.md", "Reglas del proyecto"),
    ("Perfil_del_Estudiante.md", "Guía para crear tu perfil"),
    ("recursos/BIBLIOTECA_UNIVERSIDADES.md", "Biblioteca de universidades"),
    ("recursos/GLOSARIO_CS_INGENIERIA.md", "Glosario de CS e ingeniería"),
    ("recursos/CHEATSHEET_COMANDOS.md", "Cheatsheet de comandos"),
    ("plantillas_big_tech/DESIGN_DOC_RFC.md", "Plantilla: Design Doc / RFC"),
    ("plantillas_big_tech/CODE_REVIEW_CHECKLIST.md", "Plantilla: Code review"),
    ("plantillas_big_tech/BLAMELESS_POSTMORTEM.md", "Plantilla: Postmortem sin culpa"),
]
FASES = 6
MODULOS_POR_FASE = 4
GLOSARIO = "recursos/GLOSARIO_CS_INGENIERIA.md"

RE_FENCE = re.compile(r"^\s*```(\S*)")
RE_FENCE_END = re.compile(r"^\s*```\s*$")
RE_HEAD = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
RE_QUOTE = re.compile(r"^\s*>\s?")


def lista_docs() -> list[dict]:
    docs = [{"path": p, "label": l, "phase": 0} for p, l in GENERALES]
    for n in range(1, FASES + 1):
        base = f"fases/fase_0{n}/"
        docs.append({"path": base + "README_FASE.md", "label": "Guía de la fase", "phase": n})
        for k in range(1, MODULOS_POR_FASE + 1):
            docs.append({"path": f"{base}modulo_0{k}.md", "label": f"Módulo {k}", "phase": n})
    return docs


def texto_plano(s: str) -> str:
    """Equivale a plainText() de js/markdown.js."""
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    return re.sub(r"[*_]{1,2}([^*_]+)[*_]{1,2}", r"\1", s)


def slugify(t: str) -> str:
    """Equivale a slugify() de js/markdown.js (\\w de Python ≈ \\p{L}\\p{N}_)."""
    t = re.sub(r"[^\w\s-]", "", t.lower())
    return re.sub(r"\s", "-", t.strip())


def analizar(texto: str) -> dict:
    """Recorre los encabezados en el mismo orden que el parser del navegador."""
    ids: dict[str, int] = {}
    titulo, secs, heads = "", [], []
    en_bloque = False
    palabras = 0
    for crudo in texto.replace("\r", "").split("\n"):
        linea = crudo
        while RE_QUOTE.match(linea):
            linea = RE_QUOTE.sub("", linea, count=1)
        if en_bloque:
            if RE_FENCE_END.match(linea):
                en_bloque = False
            else:
                palabras += len(linea.split())
            continue
        if RE_FENCE.match(linea):
            en_bloque = True
            continue
        m = RE_HEAD.match(linea)
        if m:
            nivel, txt = len(m.group(1)), texto_plano(m.group(2))
            base = slugify(txt)
            k = ids.get(base, 0)
            ids[base] = k + 1
            ident = f"{base}-{k}" if k else base
            if nivel == 1 and not titulo:
                titulo = txt.strip()
            elif nivel == 2:
                secs.append(ident)
                heads.append(txt.strip())
        palabras += sum(1 for p in linea.split() if re.search(r"[\w]", p))
    return {"title": titulo, "secs": secs, "heads": heads, "min": max(1, round(palabras / 200))}


def glosario(texto: str) -> list[list[str]]:
    terminos, ancla = [], ""
    for linea in texto.replace("\r", "").split("\n"):
        m = RE_HEAD.match(linea)
        if m:
            ancla = slugify(texto_plano(m.group(2)))
            continue
        m = re.match(r"^\s*[-*]\s+\*\*(.+?):?\*\*:?\s*(.*)$", linea)
        if m and ancla:
            termino = texto_plano(m.group(1)).rstrip(":").strip()
            definicion = texto_plano(m.group(2)).strip()
            if len(definicion) > 160:
                definicion = definicion[:157].rstrip() + "…"
            terminos.append([termino, definicion, ancla])
    return terminos


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    docs, faltan = [], []
    for d in lista_docs():
        ruta = RAIZ / d["path"]
        if not ruta.is_file():
            faltan.append(d["path"])
            continue
        d.update(analizar(ruta.read_text(encoding="utf-8")))
        docs.append(d)
    if faltan:
        print("ERROR: faltan estos archivos de DOCS:")
        for f in faltan:
            print("  -", f)
        return 1
    terminos = glosario((RAIZ / GLOSARIO).read_text(encoding="utf-8"))
    js = (
        "/* Generado por scripts/generar_manifest.py. No lo edites a mano: vuelve a ejecutar\n"
        "   python scripts/generar_manifest.py cuando cambien las lecciones. */\n"
        '"use strict";\n'
        "const DOCS = " + json.dumps(docs, ensure_ascii=False, separators=(",", ":")).replace('},{"path"', '},\n{"path"') + ";\n"
        "const GLOSSARY = " + json.dumps(terminos, ensure_ascii=False, separators=(",", ":")).replace("],[", "],\n[") + ";\n"
    )
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(js, encoding="utf-8", newline="\n")
    secciones = sum(len(d["secs"]) for d in docs)
    print(f"OK: {len(docs)} documentos, {secciones} secciones, {len(terminos)} términos de glosario.")
    print(f"Escrito: {SALIDA.relative_to(RAIZ).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
