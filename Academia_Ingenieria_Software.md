# Academia de Ingeniería de Software · Visión general

Programa autodidacta de **18–24 meses** (15–20 h/semana) que te lleva desde los fundamentos de Ciencias de la Computación hasta el nivel que piden los equipos de ingeniería de empresas Big Tech. Está organizado en **6 fases**, cada una con lecciones en Markdown, laboratorios en Python con tests automáticos y proyectos de portafolio.

- **Campus web:** el archivo `index.html` es una aplicación sin dependencias que funciona publicada en Vercel o en un servidor local. Guarda tu progreso en el navegador (`localStorage`) y permite exportarlo e importarlo como JSON.
- **Hito empleable:** al terminar la **Fase 4** (≈ mes 12–15) tendrás un SaaS full-stack en producción y el perfil de un desarrollador Junior/Mid.

## 1. Estructura del programa

| Fase | Tema | Duración | Proyecto insignia |
|---|---|---|---|
| 1 | Fundamentos de CS, Python, terminal y Git | 2–3 meses | Gestor CLI con tests; clon de `grep`/`wc` |
| 2 | Matemática discreta, estructuras de datos y algoritmos | 3–4 meses | Autocompletado con tries; rutas con Dijkstra y A* |
| 3 | Arquitectura, sistemas operativos y redes | 3–4 meses | Shell con pipes; servidor HTTP multihilo |
| 4 | Ingeniería moderna, bases de datos y full-stack ★ | 4–5 meses | SaaS multiusuario en producción |
| 5 | Sistemas distribuidos, cloud, DevOps y system design | 3–4 meses | Plataforma de procesamiento asíncrono |
| 6 | Especialización en «T», IA aplicada y entrevistas | 3–4 meses | Capstone con usuarios reales + PRs Open Source |

Cada fase tiene la misma forma:

1. `fases/fase_0N/README_FASE.md`: objetivos, mapa de módulos, laboratorios, proyectos y criterios para dar la fase por terminada.
2. `fases/fase_0N/modulo_01.md` a `modulo_04.md`: las lecciones, con teoría, ejemplos ejecutables, errores típicos y ejercicios.
3. `ejercicios/fase_0N/`: laboratorios (`labNN_*.py`) que tú completas, sus tests (`test_labNN_*.py`), un verificador de la fase y soluciones de referencia para consultar **después** de intentarlo.

## 2. Cómo empezar (primer día)

1. Instala Python 3, Git y VS Code en Windows (detalles en la sección 9 de `00_GUIA_Y_HABITOS_BIG_TECH.md`).
2. Clona el repositorio y abre la carpeta en VS Code.
3. Abre el campus: la dirección de Vercel o, en local, un servidor desde la carpeta del proyecto:
   ```powershell
   python -m http.server 8000
   ```
   y visita `http://localhost:8000`. Abrir `index.html` con doble clic no sirve para leer las lecciones, porque el navegador bloquea la lectura de archivos locales.
4. Lee la guía de estudio (`00_GUIA_Y_HABITOS_BIG_TECH.md`) y crea tu perfil privado siguiendo `Perfil_del_Estudiante.md`.
5. Comprueba que los laboratorios se ejecutan (al principio verás tests pendientes, es lo esperado):
   ```powershell
   python ejercicios/fase_01/verificar_fase_01.py
   ```

## 3. Flujo de estudio recomendado

La regla es **70 % práctica y 30 % teoría**. Un ciclo típico por módulo:

1. **Leer** la lección en la vista «📖 Lecciones» del campus y marcar cada sección como leída. Mira los videos recomendados y usa los ejercicios interactivos.
2. **Practicar** con el laboratorio del módulo: implementa las funciones de `labNN_*.py` hasta que el verificador las marque como completas.
3. **Recordar** con el quiz del módulo sin mirar apuntes. Las preguntas que falles vuelven en el **repaso espaciado** (1, 3, 7, 21 y 60 días).
4. **Explicar** con tus palabras en el Cuaderno técnico (técnica Feynman): qué aprendiste, qué error cometiste y su causa raíz.
5. **Registrar** el tiempo con el Pomodoro (Práctica o Teoría) y marcar el módulo como completado en la Malla.
6. **Construir** los proyectos de la fase y publicarlos en GitHub con README y tests: son tu evidencia profesional.

Una fase está terminada cuando sus laboratorios están en verde, sus proyectos están publicados y superas el 80 % en su quiz.

## 4. El campus web (`index.html`)

| Vista | Para qué sirve |
|---|---|
| Panel de progreso | Avance global y por fase, racha, repasos pendientes de hoy, equilibrio práctica/teoría y respaldo JSON |
| Malla curricular | Los 47 módulos con su estado; cada módulo abre su lección y los prácticos muestran el comando para verificarlos |
| Lecciones | Lector de Markdown con índice, progreso por sección, videos y ejercicios interactivos |
| Quizzes | Banco de preguntas por fase y módulo, repaso mixto y repaso espaciado |
| Proyectos | Requisitos MVP y avanzados, enlace al repositorio y estado de cada proyecto |
| Biblioteca y Cheatsheet | Cursos universitarios, libros y comandos copiables |
| Cuaderno técnico | Notas en Markdown por fase con vista previa y exportación |

Atajo útil: **Ctrl+K** (o Cmd+K en Mac) abre la búsqueda global de módulos, lecciones, comandos, proyectos y términos del glosario.

**Tu progreso vive en tu navegador.** Si cambias de equipo o borras los datos del navegador, lo pierdes: usa «Exportar JSON» con frecuencia y guarda el archivo en un lugar seguro. Los respaldos antiguos siempre se pueden volver a importar.

## 5. Mapa del repositorio

```
├── index.html                      Campus web (carga los archivos de abajo, sin build step)
├── styles.css                      Estilos del campus (tema claro y oscuro)
├── js/
│   ├── data.js                     Datos: fases, módulos, proyectos, biblioteca, cheatsheet y quizzes
│   ├── manifest.js                 Índice de lecciones GENERADO (no editar a mano)
│   ├── videos.js                   Videos recomendados por lección
│   ├── markdown.js                 Lector de Markdown y resaltado de sintaxis
│   ├── widgets.js                  Ejercicios interactivos de las lecciones
│   └── app.js                      Lógica del campus: vistas, progreso, búsqueda, Pomodoro, repaso
├── sw.js · manifest.webmanifest    Modo app (PWA) y caché sin conexión
├── icons/                          Iconos del campus
├── scripts/generar_manifest.py     Regenera js/manifest.js a partir de las lecciones
├── 00_GUIA_Y_HABITOS_BIG_TECH.md   Cómo estudiar: rutina, 70/30, Feynman, entorno en Windows
├── MALLA_CURRICULAR_MAESTRA.md     Malla completa con dependencias y criterios de cierre
├── Academia_Ingenieria_Software.md Este documento
├── Reglas_del_Proyecto.md          Normas de calidad para mantener la Academia
├── Perfil_del_Estudiante.md        Guía para crear tu perfil privado (MI_PERFIL.md)
├── fases/fase_01 … fase_06/        Lecciones de cada fase
├── ejercicios/fase_01 … fase_06/   Laboratorios, tests, verificadores y soluciones
├── recursos/                       Biblioteca de universidades, glosario y cheatsheet extendido
└── plantillas_big_tech/            Design Doc / RFC, checklist de code review y postmortem
```

## 6. Mantenimiento

- Si editas una lección y cambias sus títulos `##`, vuelve a generar el índice antes de publicar:
  ```powershell
  python scripts/generar_manifest.py
  ```
- Los ids de las preguntas del quiz (`f1q01`, …) no deben cambiar: el repaso espaciado los usa para recordar tu historial.
- Antes de cada `git push`, ejecuta los verificadores de las fases que hayas tocado y revisa el campus en el navegador.
