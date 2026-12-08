# Reglas del Proyecto: Academia de Ingeniería de Software

- **Idioma:** Todo el contenido pedagógico, comentarios explicativos, interfaz web y documentación debe estar en español claro y profesional. Mantén en inglés los términos técnicos estándar de la industria (commit, pull request, array, middleware, etc.).
- **Entorno del estudiante:** Windows + VS Code + Terminal (PowerShell / Git Bash). Todos los comandos y scripts de prueba deben funcionar correctamente en Windows.
- **Calidad estricta:** Nunca resumas módulos, nunca dejes plantillas con "[Completar]" ni archivos vacíos. Prioriza profundidad real y ejemplos de código ejecutables.
- **Validación:** Antes de dar por terminada cualquier entrega, verifica que los scripts de pruebas corran sin errores de sintaxis y que `index.html` no tenga fallos de JavaScript.
- **Diseño del campus web:** Minimalista, limpio, tipografía legible, modo oscuro/claro, sin librerías externas ni *build step*: `index.html` carga `styles.css` y los archivos de `js/` en orden, y funciona igual en Vercel y en un servidor local. Persistencia en `localStorage` (clave `academia_ingenieria_software_v1`) + respaldo JSON; todo respaldo antiguo debe seguir importándose sin perder datos. Nunca insertes datos del usuario con `innerHTML`.
- **Índice de lecciones:** si cambias los títulos `##` de un `.md`, ejecuta `python scripts/generar_manifest.py` antes de publicar.
- **Integridad:** Al avanzar a nuevas fases (Entregas 2 a 6), nunca borres ni sobreescribas el progreso, notas o archivos ya completados de fases anteriores.