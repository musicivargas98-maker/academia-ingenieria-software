# Perfil del Estudiante · Guía para crear tu `MI_PERFIL.md`

Tu perfil es un archivo **privado** donde describes tu punto de partida, tu tiempo y tus metas. Sirve para tres cosas:

1. Elegir el ritmo correcto de la Malla (cuántos módulos por semana son realistas para ti).
2. Medir tu avance con honestidad: cada 3 meses lo relees y actualizas.
3. Dar contexto a un tutor, mentor o asistente de IA para que sus explicaciones se ajusten a tu nivel.

## Dónde se guarda y por qué es privado

Crea el archivo `MI_PERFIL.md` en la raíz del proyecto (junto a `index.html`). Ese nombre ya está en `.gitignore`, así que **Git nunca lo subirá a GitHub** ni aparecerá en el sitio publicado. Puedes escribir en él datos personales con tranquilidad.

Para comprobar que Git lo ignora, ejecuta en la terminal desde la carpeta del proyecto:

```powershell
git check-ignore -v MI_PERFIL.md
```

Si la respuesta muestra `.gitignore` y `MI_PERFIL.md`, está protegido. Si no muestra nada, no hagas `git add` de ese archivo hasta revisar tu `.gitignore`.

## Qué secciones incluir

Copia esta estructura en tu `MI_PERFIL.md` y responde cada punto con tus propias palabras. Las preguntas guía te ayudan a ser concreto.

| Sección | Preguntas guía |
|---|---|
| **Nivel actual** | ¿Has programado antes? ¿Qué lenguajes? ¿Podrías escribir hoy, sin ayuda, un programa que lea un archivo y cuente palabras? |
| **Qué ya sé hacer** | Herramientas y conceptos que dominas: terminal, Git, funciones, clases, SQL, HTML… Sé específico. |
| **Qué me cuesta más** | Temas que evitas o que te frustran. Esos son justo los que más rendimiento darán si los atacas primero. |
| **Tiempo disponible** | Horas por día entre semana y en fin de semana, y en qué franja horaria rindes mejor. La Malla asume 15–20 h/semana. |
| **Meta principal** | ¿Qué quieres lograr y para cuándo? Por ejemplo: primer empleo remoto, crear un producto propio o cambiar de área. Pon una fecha. |
| **Herramientas instaladas** | Sistema operativo, versión de Python (`python --version`), Git (`git --version`) y editor. |
| **Estilo de aprendizaje** | ¿Aprendes mejor con videos, lectura, diagramas o resolviendo ejercicios? ¿Prefieres explicaciones cortas o detalladas? |
| **Compromisos** | Tu rutina semanal fija y cómo vas a medirla (racha, minutos de Pomodoro, módulos por mes). |

## Ejemplo completo

Este ejemplo es ficticio y solo muestra el nivel de detalle que funciona bien:

```markdown
# Mi perfil · actualizado el 2026-01-15

- **Nivel actual:** principiante. Hice scripts sencillos en Python siguiendo videos, pero me bloqueo sin un tutorial.
- **Qué ya sé hacer:** variables, condicionales, bucles y funciones básicas. Uso VS Code. Nunca he usado Git.
- **Qué me cuesta más:** la recursión y entender los mensajes de error largos.
- **Tiempo disponible:** 2 h diarias de lunes a viernes (6:00–8:00) y 4 h el sábado. Total: 14 h/semana.
- **Meta principal:** conseguir mi primer empleo como desarrollador backend junior antes de diciembre de 2027.
- **Herramientas instaladas:** Windows 11, Python 3.12, VS Code. Pendiente: instalar Git.
- **Estilo de aprendizaje:** primero un ejemplo corto que funcione y después la teoría; muchos ejercicios con tests.
- **Compromisos:** 5 sesiones de Pomodoro de 50/10 por semana como mínimo; exportar el respaldo JSON cada domingo.
```

## Cómo usarlo durante la Academia

- **Al empezar cada fase**, compara tu perfil con los requisitos del `README_FASE.md` y ajusta tu calendario.
- **Cada 3 meses**, actualiza la sección «Nivel actual» y mira cuánto cambió: es tu mejor motivación.
- **Si usas un asistente de IA**, pásale tu perfil al comienzo de la conversación y pídele explicaciones a tu nivel, sin que te dé las soluciones de los laboratorios (ver la sección 7 de `00_GUIA_Y_HABITOS_BIG_TECH.md`).
