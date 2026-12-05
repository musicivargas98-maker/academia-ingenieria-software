# Design Doc / RFC — <Título del cambio>

| Campo | Valor |
|---|---|
| **Autor(es)** | tu-usuario-github |
| **Revisores** | nombre1, nombre2 |
| **Estado** | `Borrador` → `En revisión` → `Aprobado` → `Implementado` → `Obsoleto` |
| **Creado** | AAAA-MM-DD |
| **Última actualización** | AAAA-MM-DD |
| **Ticket / Issue** | enlace |

> **Cómo usar esta plantilla:** copia el archivo a `docs/design/AAAA-MM-titulo.md` en tu proyecto. Escribe en frases cortas. Un buen Design Doc se puede leer en 10–15 minutos. Elimina estas instrucciones y los comentarios en cursiva al terminar.

---

## 1. Contexto y problema (Context)
*¿Qué problema existe hoy? ¿A quién afecta? ¿Por qué ahora? Incluye datos: métricas, tickets, quejas.*

Ejemplo: "El endpoint `/search` tarda p95 = 2.4 s con 50 000 productos. El 18 % de las búsquedas termina en abandono."

## 2. Objetivos (Goals)
*Lista medible. Cada objetivo debe poder verificarse como cumplido o no.*
- G1: p95 de `/search` < 300 ms con 500 000 productos.
- G2: …

## 3. No-objetivos (Non-goals)
*Lo que explícitamente NO se resuelve en este diseño. Evita discusiones de alcance.*
- NG1: Búsqueda semántica con embeddings.
- NG2: …

## 4. Requisitos
### 4.1 Funcionales
- RF1: …
### 4.2 No funcionales
| Atributo | Requisito |
|---|---|
| Latencia | p95 < 300 ms, p99 < 800 ms |
| Disponibilidad | 99.9 % mensual |
| Consistencia | Eventual aceptable (≤ 5 s) |
| Seguridad | Autenticación JWT, datos cifrados en tránsito |
| Costo | < 200 USD/mes |
| Escala | 100 rps sostenidos, picos de 500 rps |

## 5. Diseño propuesto (Proposed Design)
### 5.1 Visión general
*Diagrama de alto nivel. ASCII o Mermaid.*

```
Cliente ──► API Gateway ──► Servicio Búsqueda ──► Índice (OpenSearch)
                                   │
                                   └──► Caché (Redis)
```

### 5.2 Componentes
| Componente | Responsabilidad | Tecnología |
|---|---|---|
| … | … | … |

### 5.3 Modelo de datos
*Tablas/colecciones, claves, índices, estimación de tamaño.*

### 5.4 APIs / Contratos
*Endpoints, request/response, códigos de error, versionado, idempotencia.*

### 5.5 Flujos clave
*Secuencia del camino feliz y de los caminos de fallo.*

### 5.6 Estrategia de fallos
*Timeouts, reintentos con backoff, circuit breaker, degradación elegante, qué pasa si cae X.*

## 6. Estimación de capacidad
*Cálculos explícitos: usuarios, rps, almacenamiento/año, ancho de banda.*

## 7. Alternativas consideradas
| Alternativa | Pros | Contras | Por qué se descartó |
|---|---|---|---|
| A. … | | | |
| B. … | | | |

## 8. Seguridad y privacidad
*Amenazas (STRIDE), datos personales, autorización, secretos, auditoría.*

## 9. Observabilidad
*Logs estructurados, métricas (RED/USE), trazas, dashboards, alertas, SLOs.*

## 10. Plan de pruebas
*Unitarias, integración, carga (k6/Locust), caos, pruebas de aceptación.*

## 11. Plan de despliegue y rollback
- Feature flag: `nombre_flag`
- Fases: 1 % → 10 % → 50 % → 100 %
- Criterio de rollback: error rate > 1 % o p95 > 500 ms
- Migraciones de datos: reversibles / compatibles hacia atrás

## 12. Riesgos y preguntas abiertas
| Riesgo / Pregunta | Probabilidad | Impacto | Mitigación / Dueño |
|---|---|---|---|
| … | | | |

## 13. Cronograma
| Hito | Fecha | Entregable |
|---|---|---|
| M1 | | |

## 14. Decisiones (log)
| Fecha | Decisión | Motivo | Quién |
|---|---|---|---|

## Apéndice
*Enlaces, benchmarks, referencias, glosario.*

---
### Checklist de calidad antes de pedir revisión
- [ ] El problema se entiende sin conocer la solución.
- [ ] Objetivos medibles y no-objetivos explícitos.
- [ ] Al menos 2 alternativas reales con trade-offs.
- [ ] Caminos de fallo y rollback descritos.
- [ ] Capacidad estimada con números.
- [ ] Seguridad y observabilidad cubiertas.
- [ ] Alguien ajeno al tema lo entendió en una lectura.
