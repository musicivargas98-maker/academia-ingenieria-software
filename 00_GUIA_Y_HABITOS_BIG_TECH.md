# 00 · Guía de Estudio y Hábitos de Ingeniería Big Tech

> Esta guía es el "manual de operación" de toda la Academia. Léela completa antes de empezar la Fase 1 y relee la sección 8 cada mes.

## 1. Principio rector: ingeniería es construir, no coleccionar certificados

Un ingeniero se forma resolviendo problemas que no sabe resolver todavía. Ver videos produce la **ilusión de competencia**: reconoces la solución cuando la ves, pero no puedes producirla. Toda la Academia está diseñada para atacar esa ilusión con tres mecanismos:

1. **Práctica con fricción**: escribir código desde una hoja en blanco.
2. **Recuerdo activo (active recall)**: intentar recordar antes de mirar la respuesta (quizzes de `index.html`).
3. **Repetición espaciada**: volver a lo aprendido a intervalos crecientes (1, 3, 7, 21, 60 días).

## 2. Regla 70 / 30

| Proporción | Actividad | Ejemplos |
|---|---|---|
| **70 %** | Código, laboratorios, proyectos, depuración | Resolver `ejercicios/`, construir proyectos de portafolio, leer y modificar código ajeno |
| **30 %** | Teoría, lectura, clases | Ver una lectura de MIT, leer un capítulo de CS:APP, escribir notas |

**Cómo aplicarla**: por cada 60 min de video/lectura, dedica ≥ 140 min a práctica. Si una semana terminas con más teoría que código, la semana siguiente compensas.

**Señales de que rompes la regla**: "ya vi todo el curso pero no sé empezar un proyecto"; abrir tutoriales y copiar sin entender; evitar los ejercicios difíciles.

## 3. Técnica Feynman (aplicada a ingeniería)

1. **Elige** un concepto (p. ej. *hash table*).
2. **Explícalo** por escrito como si hablaras con alguien de 15 años, sin jerga (usa el Cuaderno Técnico de `index.html`).
3. **Encuentra los huecos**: donde dudes, vuelve a la fuente (libro, documentación, código).
4. **Simplifica y crea una analogía**: "una hash table es un casillero con una fórmula que te dice en qué casilla buscar".
5. **Verifica con código**: implementa el concepto de cero. Si no puedes implementarlo, no lo has entendido.

> Prueba de fuego: ¿puedes explicar el *por qué* (trade-offs) y no solo el *qué*?

## 4. Rutina semanal realista (15–20 h/semana)

Plan base para estudiantes con otras obligaciones. Ajusta horarios, mantén las proporciones.

| Día | Bloque | Horas | Contenido |
|---|---|---|---|
| Lun | Noche | 2 h | Teoría ligera (1 lectura/capítulo) + notas Feynman |
| Mar | Noche | 2 h | Laboratorio práctico (`ejercicios/`) |
| Mié | Noche | 2 h | Laboratorio práctico + revisión de errores |
| Jue | Noche | 2 h | Proyecto de portafolio (avance concreto) |
| Vie | Noche | 1 h | Repaso con quizzes + repetición espaciada |
| Sáb | Mañana | 4–5 h | **Bloque profundo**: proyecto de portafolio + commit/PR |
| Dom | Mañana | 3–4 h | Algoritmos/entrevistas (desde Fase 2) + planificación semanal |
| **Total** | | **16–18 h** | |

**Reglas de la rutina**
- **Bloques de 50 min + 10 min de pausa** (Pomodoro ampliado). Sin teléfono en la mesa.
- **Un solo objetivo medible por sesión**: "implementar `push/pop` con tests", no "estudiar pilas".
- **Racha mínima viable**: en días malos, 25 min cuentan. El hábito importa más que la intensidad.
- **Revisión semanal (domingo, 20 min)**: ¿qué terminé? ¿qué me bloqueó? ¿cuál es el objetivo de la próxima semana?

## 5. Cómo leer documentación en inglés técnico

El 95 % de la documentación de primer nivel está en inglés. Es una habilidad entrenable:

1. **Lee primero la estructura**: índice, *Getting Started*, *Concepts*, *API Reference*, *FAQ*.
2. **Orden de lectura**: Overview → Quickstart → Concepts → Reference (consulta) → Source code (último recurso).
3. **Glosario personal**: cada término nuevo (*idempotent*, *throughput*, *backpressure*) va al cuaderno con una frase propia.
4. **Vocabulario de modales**: `MUST` (obligatorio), `SHOULD` (recomendado), `MAY` (opcional) — vienen del RFC 2119 y definen contratos.
5. **Lee mensajes de error completos**: la primera línea dice *qué*, el *stack trace* dice *dónde*, la última línea suele decir *por qué*.
6. **Busca en inglés**: copia el error exacto entre comillas. Prioriza documentación oficial, luego Stack Overflow, luego blogs.
7. **Escribe en inglés**: commits, nombres de variables, issues y PRs. Es el estándar de la industria.

## 6. Hábitos de ingeniería de Google, Meta, Amazon y Microsoft

### Google
- **Code review obligatorio** para todo cambio. Un cambio debe ser pequeño (< 400 líneas idealmente) y tener un propósito único.
- **Design docs** antes de construir algo no trivial (ver `plantillas_big_tech/DESIGN_DOC_RFC.md`).
- **Tests como parte del código**: no hay cambio sin pruebas.
- **Blameless postmortems**: se analiza el sistema, no se culpa a personas (ver `BLAMELESS_POSTMORTEM.md`).
- **SRE**: la fiabilidad es una característica medible (SLI/SLO/error budget).

### Meta
- **Move fast with stable infrastructure**: iterar rápido pero con CI sólido.
- **Impacto medible**: cada trabajo se justifica con una métrica.
- **Diffs pequeños y frecuentes** (stacked diffs).

### Amazon
- **Working backwards**: se escribe primero el comunicado de prensa/FAQ del producto.
- **Documentos narrativos de 6 páginas** en vez de slides.
- **Ownership y "You build it, you run it"**: quien construye opera.
- **Leadership Principles** (base de la entrevista conductual): Customer Obsession, Ownership, Dive Deep, Bias for Action, Deliver Results…

### Microsoft
- **Growth mindset**: aprender de los errores, no defenderlos.
- **Shift-left**: seguridad y calidad desde el diseño, no al final.

### Hábitos transversales (los 12 de la Academia)
1. Commit pequeño y atómico, mensaje en imperativo (`Add retry to payment client`).
2. Nunca hacer push directo a `main`: rama → PR → revisión (aunque trabajes solo).
3. Escribir el test que reproduce el bug **antes** de arreglarlo.
4. Medir antes de optimizar (profiler, no intuición).
5. Documentar el **por qué**, no el qué (el código ya dice el qué).
6. Nombres que revelan intención (`remaining_retries`, no `x2`).
7. Automatizar lo que haces dos veces (scripts, Makefile, CI).
8. Pedir ayuda tras **30 minutos** de bloqueo productivo, con una pregunta bien formulada.
9. Revisar tu propio PR antes de pedir revisión (ver `CODE_REVIEW_CHECKLIST.md`).
10. Registrar decisiones importantes (ADRs).
11. Tratar los warnings como errores pendientes.
12. Descansar: dormir 7–8 h rinde más que una hora extra de código cansado.

## 7. Cómo pedir ayuda (y a una IA) sin sabotear tu aprendizaje

Pregunta con la plantilla **MRE** (Minimal Reproducible Example):
1. **Objetivo**: qué intentas lograr.
2. **Esperado vs. real**: qué debería pasar y qué pasa.
3. **Código mínimo** que reproduce el problema.
4. **Lo que ya probaste**.

Con asistentes de IA: **primero intenta 30 min por tu cuenta**; pide *pistas*, no soluciones; pídele que te haga preguntas socráticas; nunca pegues código que no puedas explicar línea por línea. Usa la IA como revisor y tutor, no como sustituto del esfuerzo.

## 8. Métricas de progreso honesto

Cada mes responde por escrito:
- ¿Qué puedo construir ahora que no podía hace un mes?
- ¿Qué concepto sigo sin poder explicar sin mirar apuntes?
- ¿Cuántas horas de código real hice (no de video)?
- ¿Qué proyecto de portafolio avanzó y cuál es su siguiente hito?
- ¿Qué error recurrente cometo? (Conviértelo en un ítem de checklist.)

## 9. Entorno recomendado (Windows)

- **Terminal**: Windows Terminal + PowerShell 7 + **Git Bash**; desde la Fase 3, **WSL2 (Ubuntu)**.
- **Editor**: VS Code con extensiones Python, Pylance, GitLens, Markdown All in One, EditorConfig, Error Lens.
- **Control de versiones**: Git + cuenta de GitHub con clave SSH.
- **Python 3.11+**, `venv` por proyecto.
- **Respaldo**: cada semana exporta tu progreso desde `index.html` (botón *Exportar JSON*) y guárdalo en un repo privado.

## 10. Antipatrones del autodidacta (evítalos)

| Antipatrón | Síntoma | Corrección |
|---|---|---|
| Tutorial hell | Terminas 5 cursos sin proyecto propio | Después de cada módulo, construye algo sin guía |
| Perfeccionismo de setup | Semanas configurando el editor | Setup en 1 hora, luego a programar |
| Saltarse fundamentos | "Me voy directo a React" | Respeta el orden de fases: cada una apoya la siguiente |
| Memorizar sintaxis | Flashcards de funciones | Memoriza *ideas*; la sintaxis se busca |
| No terminar proyectos | 10 repos a medias | Define un MVP y termínalo antes de embellecer |
| Aprender solo | Sin feedback externo | Publica en GitHub, pide code review, contribuye a Open Source |

---
**Siguiente paso**: abre `MALLA_CURRICULAR_MAESTRA.md` y luego `fases/fase_01/README_FASE.md`.
