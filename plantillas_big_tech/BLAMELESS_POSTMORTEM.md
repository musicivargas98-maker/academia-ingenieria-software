# Postmortem sin culpa (Blameless) — <Título del incidente/bug>

> **Filosofía (Google SRE / Etsy):** las personas actúan con la información y las herramientas que tienen. Si un error humano causó un fallo, el sistema permitió que ocurriera. Buscamos **causas sistémicas**, no culpables. El objetivo es aprender y prevenir.

| Campo | Valor |
|---|---|
| **Fecha del incidente** | AAAA-MM-DD |
| **Duración** | HH:MM (inicio → resolución) |
| **Severidad** | SEV1 crítico · SEV2 alto · SEV3 medio · SEV4 bajo |
| **Autor del postmortem** | |
| **Estado** | Borrador / Revisado / Acciones completadas |

## 1. Resumen ejecutivo (3–4 líneas)
*Qué pasó, a quién afectó, cuánto duró y cómo se resolvió.*

Ejemplo: "Durante 47 minutos, el 12 % de los pagos falló con error 500 por agotamiento del pool de conexiones a PostgreSQL tras un despliegue que introdujo una consulta N+1. Se resolvió con rollback."

## 2. Impacto
| Métrica | Valor |
|---|---|
| Usuarios afectados | |
| Peticiones fallidas | |
| Ingresos / datos perdidos | |
| SLO consumido (error budget) | |

## 3. Línea de tiempo (hora local)
| Hora | Evento |
|---|---|
| 14:02 | Despliegue de v1.8.0 |
| 14:11 | Primera alerta: error rate > 5 % |
| 14:15 | Se declara el incidente |
| … | … |
| 14:49 | Rollback completado, métricas normales |

**Tiempos clave:** detección (TTD) · reconocimiento · mitigación (TTM) · resolución (TTR).

## 4. Detección
- ¿Cómo nos enteramos? (alerta, usuario, casualidad)
- ¿Debimos enterarnos antes? ¿Qué alerta faltó?

## 5. Análisis de causa raíz
### 5.1 Los 5 Porqués
1. ¿Por qué fallaron los pagos? → Timeouts al obtener conexión de BD.
2. ¿Por qué hubo timeouts? → Pool agotado.
3. ¿Por qué se agotó? → Cada petición hacía 40 consultas.
4. ¿Por qué 40 consultas? → N+1 introducido en el nuevo listado.
5. ¿Por qué llegó a producción? → No hay test de carga ni detección de N+1 en CI.

### 5.2 Factores contribuyentes
- Técnicos: …
- Procesos: …
- Humanos/organizativos (sin culpa): …

### 5.3 Diagrama causal (opcional)
```
Deploy ──► consulta N+1 ──► pool agotado ──► timeouts ──► errores 500
              ▲
        sin test de carga
```

## 6. Qué salió bien
- Rollback documentado funcionó en 4 minutos.
- …

## 7. Qué salió mal
- Alerta de saturación del pool inexistente.
- …

## 8. Dónde tuvimos suerte
*Factores que pudieron empeorar el incidente.*

## 9. Acciones correctivas
| # | Acción | Tipo | Dueño | Prioridad | Fecha | Estado |
|---|---|---|---|---|---|---|
| 1 | Alerta sobre uso del pool > 80 % | Detectar | | P0 | | ☐ |
| 2 | Test que detecta N+1 en CI | Prevenir | | P1 | | ☐ |
| 3 | Test de carga previo al deploy | Prevenir | | P1 | | ☐ |
| 4 | Runbook de rollback actualizado | Mitigar | | P2 | | ☐ |

*Tipos: Prevenir · Detectar · Mitigar · Procesos. Toda acción tiene dueño y fecha.*

## 10. Lecciones aprendidas
*Principios generales que otros equipos/proyectos pueden reutilizar.*

## 11. Mini-postmortem para bugs personales (versión ligera, 5 minutos)
Úsalo en tu cuaderno cada vez que un bug te cueste > 1 hora.

```
Bug:            (síntoma observable)
Causa raíz:     (qué lo provocó realmente)
Cómo lo hallé:  (técnica: print, debugger, bisect, test)
Tiempo perdido: (minutos)
Por qué no lo vi antes: (suposición equivocada)
Prevención:     (test, assert, tipo, linter, hábito)
```

---
### Checklist de calidad
- [ ] No hay nombres propios en la sección de causas.
- [ ] Cada acción tiene dueño, fecha y verificación.
- [ ] La línea de tiempo permite reconstruir el incidente.
- [ ] Se identificó cómo se pudo detectar antes.
- [ ] Se compartió con el equipo (o se publicó en tu repo de aprendizaje).
