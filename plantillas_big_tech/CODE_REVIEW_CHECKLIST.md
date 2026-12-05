# Code Review Checklist

Basada en las *Google Engineering Practices* (Code Review Developer Guide). Úsala **antes de abrir tu PR** (autorrevisión) y **al revisar código ajeno**.

> **Principio:** un revisor aprueba un cambio cuando mejora la salud global del código, aunque no sea perfecto. No se busca perfección sino progreso continuo.

## A. Antes de abrir tu PR (autorrevisión)

### Alcance y descripción
- [ ] El PR hace **una sola cosa** (idealmente < 400 líneas cambiadas).
- [ ] Título en imperativo: `Add rate limiter to login endpoint`.
- [ ] Descripción: **qué** cambia, **por qué**, cómo probarlo, capturas si hay UI.
- [ ] Enlaza el issue/ticket.
- [ ] No mezclas refactor con cambio funcional.

### Higiene
- [ ] Sin código comentado, `print` de depuración ni `TODO` sin issue.
- [ ] Sin secretos, tokens ni archivos locales (`.env`, `.vscode` personal).
- [ ] `git diff` revisado línea por línea.
- [ ] Linter/formatter ejecutados sin warnings.
- [ ] Todos los tests pasan localmente.

## B. Lista del revisor (en orden de importancia)

### 1. Diseño
- [ ] ¿El cambio encaja en la arquitectura existente?
- [ ] ¿Está en el lugar correcto (módulo/capa)?
- [ ] ¿Es más complejo de lo necesario? (YAGNI, KISS)
- [ ] ¿Se interactúa bien con el resto del sistema?

### 2. Funcionalidad
- [ ] ¿Hace lo que el autor pretende y lo que el usuario necesita?
- [ ] ¿Casos límite? (vacío, `None`, negativo, unicode, muy grande, duplicados)
- [ ] ¿Concurrencia? (race conditions, deadlocks, idempotencia)
- [ ] ¿Errores y excepciones manejados con mensajes útiles?

### 3. Complejidad
- [ ] ¿Se entiende rápido? ¿Funciones < ~40 líneas con una responsabilidad?
- [ ] ¿Hay sobreingeniería (abstracciones para un futuro hipotético)?

### 4. Tests
- [ ] Hay tests nuevos o actualizados para el cambio.
- [ ] Los tests fallan si el código se rompe (no son vacuosos).
- [ ] Cubren caminos felices, de error y bordes.
- [ ] Son deterministas (sin dependencia de hora, red o aleatoriedad no fijada).

### 5. Nombres y comentarios
- [ ] Nombres que revelan intención.
- [ ] Los comentarios explican el *por qué*, no el *qué*.
- [ ] Docstrings en APIs públicas.

### 6. Estilo y consistencia
- [ ] Sigue la guía de estilo del repo (PEP 8, Prettier, etc.).
- [ ] Consistente con el código vecino.

### 7. Rendimiento
- [ ] Complejidad algorítmica razonable (¿O(n²) evitable?).
- [ ] Consultas N+1, falta de índices, lecturas completas innecesarias.
- [ ] No optimizar sin medir; sí evitar patologías evidentes.

### 8. Seguridad (OWASP)
- [ ] Validación y saneamiento de entradas.
- [ ] Sin SQL por concatenación (usar parámetros).
- [ ] Autenticación/autorización en cada endpoint sensible.
- [ ] Secretos fuera del código; datos sensibles no se loguean.
- [ ] Dependencias nuevas justificadas y sin vulnerabilidades conocidas.

### 9. Documentación y operación
- [ ] README/docs actualizados.
- [ ] Logs útiles y con nivel apropiado.
- [ ] Migraciones reversibles; feature flag si hay riesgo.

## C. Cómo dar feedback

| Evita | Prefiere |
|---|---|
| "Esto está mal." | "Si `items` está vacío, esta línea lanza `IndexError`. ¿Añadimos un guard?" |
| "Hazlo como yo." | "Una alternativa es X porque reduce Y. ¿Qué opinas?" |
| Comentarios sobre la persona | Comentarios sobre el código |

Prefijos recomendados:
- `blocker:` debe corregirse antes de aprobar.
- `suggestion:` mejora opcional.
- `nit:` detalle menor de estilo.
- `question:` necesito entender.
- `praise:` algo bien hecho (¡también se comenta lo bueno!).

## D. Cómo recibir feedback
1. Asume buena intención. El comentario es sobre el código.
2. Responde a **cada** comentario: arreglado, o explica por qué no.
3. Si no entiendes, pregunta; si discrepas, argumenta con datos.
4. Agradece y aprende: cada comentario recurrente es un ítem para tu checklist.

## E. Tiempos recomendados
- Primera respuesta a un PR: **< 1 día laboral**.
- PR pequeño: revisión en 10–20 minutos.
- Si un PR tarda > 1 hora en revisarse, es demasiado grande: pídele al autor que lo divida.

## F. Registro personal de errores recurrentes
| Fecha | PR | Comentario recibido | Regla a añadir a mi checklist |
|---|---|---|---|
| | | | |
