# Fase 1 — Fundamentos de Ciencias de la Computación y Herramientas

| | |
|---|---|
| **Duración** | 2–3 meses (≈ 10 semanas a 15–20 h/semana) |
| **Referentes** | Harvard CS50x · UC Berkeley CS 61A · MIT Missing Semester |
| **Lenguajes** | Python 3 (principal), nociones de C (lectura) |
| **Herramientas** | VS Code, Bash/Zsh (Git Bash en Windows), Git, GitHub, Markdown |
| **Proyectos** | (1) Gestor financiero/inventario CLI · (2) Clon de `wc`/`grep` |
| **Laboratorios** | `ejercicios/fase_01/` (6 retos con tests automáticos) |

## 1. Objetivos de la fase
Al terminar serás capaz de:
1. Explicar cómo representa la computadora números, texto y datos (binario, hexadecimal, Unicode).
2. Distinguir **stack** de **heap**, valores de referencias, y razonar sobre el ciclo de vida de los datos.
3. Descomponer problemas en funciones con contratos claros (abstracción).
4. Resolver problemas con **recursión** y **funciones de orden superior** (`map`, `filter`, `reduce`, closures).
5. Modelar dominios con **POO** (encapsulación, composición sobre herencia, polimorfismo).
6. Escribir **tests automáticos** y usarlos para guiar el diseño.
7. Moverte con fluidez en la terminal: tuberías, redirecciones, búsqueda, scripts.
8. Trabajar con **Git y GitHub profesionalmente**: ramas, PRs, resolución de conflictos, historia limpia.

## 2. Mapa de módulos
| Módulo | Título | Semanas | Archivo |
|---|---|---|---|
| 1 | Lógica, binario y modelo de memoria | 1–2 | [modulo_01.md](modulo_01.md) |
| 2 | Python sólido: abstracción, recursión y orden superior | 3–5 | [modulo_02.md](modulo_02.md) |
| 3 | POO, errores, persistencia y testing | 6–8 | [modulo_03.md](modulo_03.md) |
| 4 | Terminal Linux/Bash, Git y GitHub profesional | 9–10 | [modulo_04.md](modulo_04.md) |

> El módulo 4 se **empieza en la semana 1** (usar Git desde el primer día) y se profundiza al final.

## 3. Temas obligatorios
- Lógica booleana, tablas de verdad, De Morgan.
- Sistemas numéricos (binario, hex), complemento a dos, punto flotante (por qué `0.1 + 0.2 != 0.3`).
- Unicode y UTF-8.
- Stack vs. heap, referencias, mutabilidad, copia superficial vs. profunda, recolección de basura.
- Abstracción y descomposición, funciones puras, efectos secundarios.
- Recursión: caso base, paso recursivo, pila de llamadas, memoización.
- Funciones de primera clase, closures, comprensiones, decoradores.
- POO: clases, encapsulación, composición, polimorfismo, protocolos/duck typing.
- Excepciones, validación, context managers.
- Archivos, JSON, CSV, `pathlib`, `argparse`.
- `unittest`/`pytest`, TDD, depuración con `pdb` y prints estratégicos.
- Linux/Bash: filesystem, permisos, pipes, `grep`, `sed`, `awk`, scripts.
- Git: commit, branch, merge, rebase, stash, bisect, PR, `.gitignore`, convenciones de commits.

## 4. Habilidades prácticas (checklist de salida)
- [ ] Convertir manualmente entre decimal, binario y hex.
- [ ] Dibujar el diagrama de stack/heap de un programa de 15 líneas.
- [ ] Implementar recursión + versión iterativa y compararlas.
- [ ] Escribir una clase con invariantes validados y tests.
- [ ] Leer un traceback y localizar el bug en < 5 minutos.
- [ ] Encadenar 4 comandos con pipes para responder una pregunta sobre un log.
- [ ] Crear una rama, abrir un PR, resolver un conflicto de merge.
- [ ] Mantener un repo con README, `.gitignore`, tests y commits atómicos.

## 5. Recursos de la fase
- 🎓 Harvard **CS50x** (semanas 0–6 son el núcleo), UC Berkeley **CS 61A** (lecturas de recursión y orden superior), MIT **Missing Semester** (shell, Git, depuración).
- 📖 *Automate the Boring Stuff with Python*; *Think Like a Programmer*; *Pro Git* (caps. 1–3).
- 🧩 **Exercism** (track Python), **OSSU**, **GitHub Skills**.
- Otros materiales: [Biblioteca](../../recursos/BIBLIOTECA_UNIVERSIDADES.md), [Cheatsheet](../../recursos/CHEATSHEET_COMANDOS.md), [Glosario](../../recursos/GLOSARIO_CS_INGENIERIA.md).

## 6. Plan semanal sugerido
| Semana | Foco | Entregable |
|---|---|---|
| 1 | Setup (VS Code, Python, Git Bash), Git básico, binario | Repo `academia-fase1` en GitHub |
| 2 | Lógica, memoria, Unicode, punto flotante | Lab 1 (`binario`) pasa tests |
| 3 | Funciones, abstracción, estructuras nativas | Lab 2 (`texto`) |
| 4 | Recursión y memoización | Lab 3 (`recursion`) |
| 5 | Orden superior, closures, decoradores | Lab 4 (`orden_superior`) |
| 6 | POO y diseño | Lab 5 (`cuenta`) + inicio del Proyecto 1 |
| 7 | Excepciones, archivos, JSON/CSV, argparse | Proyecto 1 MVP |
| 8 | Testing, TDD, depuración | Proyecto 1 con tests ≥ 80 % |
| 9 | Bash, pipes, scripts, Unix tools | Lab 6 (`wc`) + Proyecto 2 |
| 10 | Git avanzado, PRs, README, repaso | Proyecto 2 publicado + Quiz Fase 1 ≥ 80 % |

## 7. Proyectos reales de portafolio

### Proyecto 1 — Gestor financiero/inventario CLI (con persistencia y tests)
**Problema:** un usuario quiere registrar ingresos/gastos (o productos y stock) desde la terminal sin perder datos.

**MVP (obligatorio)**
- Comandos: `add`, `list`, `remove`, `summary`, `export`.
- Modelo con clases: `Transaction`/`Item`, `Ledger`/`Inventory`.
- Persistencia en **JSON** (archivo local en el directorio del usuario) con escritura atómica (escribir a temporal y renombrar).
- Validación: montos > 0, fechas ISO, categorías válidas; errores con mensajes claros y código de salida ≠ 0.
- Exportar a **CSV**.
- Tests con `unittest` para lógica de dominio y persistencia (usando directorios temporales).
- `README.md` con instalación, ejemplos de uso y diagrama de módulos.

**Nivel avanzado**
- Filtros (`--from`, `--to`, `--category`), búsqueda y ordenamiento.
- Presupuestos mensuales y alertas.
- Subcomandos con `argparse`, salida en tabla alineada.
- Migración de esquema de datos con campo `version`.
- GitHub Actions ejecutando los tests en cada push.
- Cobertura ≥ 85 % (`coverage run -m unittest`).

**Estructura sugerida**
```
gestor/
├── gestor/__init__.py
├── gestor/modelos.py        # dataclasses / clases de dominio
├── gestor/almacen.py        # lectura/escritura JSON/CSV
├── gestor/cli.py            # argparse + main()
├── tests/test_modelos.py
├── tests/test_almacen.py
├── README.md
└── .gitignore
```
**Criterios de aceptación:** un compañero clona el repo, sigue el README y lo usa sin ayuda; los tests pasan con `python -m unittest`.

### Proyecto 2 — Clon de utilidades Unix (`wc` y/o `grep`)
**MVP**
- `mywc`: cuenta líneas, palabras, bytes (`-l -w -c`), lee de archivos o de `stdin`.
- `mygrep`: busca un patrón (cadena y regex) en archivos o `stdin`, muestra número de línea (`-n`), ignora mayúsculas (`-i`), invierte (`-v`).
- Códigos de salida como los reales (`grep`: 0 hay coincidencias, 1 no hay, 2 error).
- Manejo correcto de archivos inexistentes y codificaciones.

**Avanzado**
- Búsqueda recursiva en directorios (`-r`), colores, contexto (`-A/-B/-C`).
- Procesamiento por streaming (archivos más grandes que la RAM).
- Comparación contra el comando real con un script de pruebas de equivalencia.
- Benchmark simple de rendimiento.

**Criterios de aceptación:** salida idéntica a `wc`/`grep` reales en 10 casos de prueba; funciona en pipelines (`cat f | mygrep x | mywc -l`).

## 8. Evaluación de cierre de fase
1. 4/4 módulos marcados en `index.html`.
2. `python -m unittest discover -s ejercicios/fase_01 -v` en verde con tus soluciones.
3. Quiz Fase 1 con ≥ 80 %.
4. Ambos proyectos en GitHub con README y tests.
5. Un postmortem personal (plantilla `BLAMELESS_POSTMORTEM.md`, sección 11) de un bug difícil que resolviste.

## 9. Errores típicos de la fase
- Saltar de tutorial en tutorial sin proyecto propio.
- No usar Git "porque es un script pequeño".
- Copiar soluciones de IA sin poder explicarlas.
- Probar manualmente en lugar de escribir tests.
- Confundir "funciona en mi ejemplo" con "es correcto".
