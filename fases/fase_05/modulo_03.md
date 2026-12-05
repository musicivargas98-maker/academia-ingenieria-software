# Módulo 3 — Contenedores, Kubernetes, IaC y CI/CD

| | |
|---|---|
| **Duración** | Semanas 10–13 (≈ 4 semanas a 20–25 h) |
| **Temas del campus (`index.html`)** | *Contenedores y Kubernetes (bases)* · *IaC y CI/CD* |
| **Laboratorios** | [Lab 6 — Plataforma](../../ejercicios/fase_05/lab06_plataforma.py) (grafo de dependencias, plan/aplicar, pipeline con caché, matriz, *rolling update*, autoescalado) |
| **Lecturas** | *Kubernetes Up & Running* (Burns, Beda, Hightower) · documentación oficial de Docker y Kubernetes · *Terraform: Up & Running* (Brikman) · *Accelerate* (Forsgren, Humble, Kim) y los informes DORA · *The Twelve-Factor App* · *Continuous Delivery* (Humble y Farley) |
| **Prerrequisito** | Módulos 1–2; Fase 3 (procesos, redes, Linux, shell) |

> **Mapa mental del módulo.** Todo este módulo es **declarar el estado deseado y dejar que una máquina lo haga cumplir**: el Dockerfile declara una imagen; Kubernetes, cuántas réplicas; Terraform, qué infraestructura; el pipeline, qué pasos deben pasar antes de desplegar. Las herramientas cambian cada pocos años, pero la idea —**grafo de dependencias + diferencia entre lo deseado y lo real + bucle de reconciliación**— no. El Lab 6 te hace construir ese núcleo.

> **Honestidad sobre lo verificado.** En el entorno donde se construyó esta academia solo había Python: **Docker, Kubernetes, Terraform y GitHub Actions no se ejecutaron**. Todo fragmento de `Dockerfile`, `docker-compose`, YAML de Kubernetes, HCL y *workflows* de este módulo está marcado con ⚠️: léelo, ejecútalo en tu máquina y trata cualquier diferencia con tu versión como parte del aprendizaje. Los bloques de **Python** sí se ejecutaron y sus `assert` pasan.

## Mapa de laboratorios

| Concepto | Dónde se practica | Qué comprobarás |
|---|---|---|
| Orden de construcción y ciclos | Lab 6 · `orden_topologico`, `CicloError` | Determinismo y ciclo concreto en el error |
| Etapas paralelas / camino crítico | Lab 6 · `niveles_paralelos` | Qué corre en paralelo en un pipeline |
| Plan/aplicar, deriva, reemplazo por campos inmutables | Lab 6 · `planificar`, `aplicar` | Convergencia: tras aplicar, el plan queda vacío |
| Pipeline con caché y fallos parciales | Lab 6 · `ejecutar_pipeline`, `expandir_matriz` | Un fallo omite dependientes, no independientes |
| *Rolling update* con `maxSurge`/`maxUnavailable` | Lab 6 · `rolling_update` | Invariantes de disponibilidad y de exceso |
| HPA con estabilización | Lab 6 · `replicas_deseadas`, `Autoescalador` | Sube de inmediato, baja con ventana |

---

## 1. Contenedores

### 1.1 Qué es (y qué no es) un contenedor
Un contenedor es un **proceso de Linux aislado**: usa **namespaces** (ve su propio árbol de procesos, red, sistema de archivos, usuarios), **cgroups** (límites de CPU/memoria/E-S) y un sistema de archivos por **capas** (*union filesystem*). **No** es una máquina virtual: comparte el *kernel* del anfitrión, arranca en milisegundos y pesa megas. Consecuencia de seguridad: el aislamiento es más débil que el de una VM (un fallo del *kernel* afecta a todos).

- **Imagen:** plantilla inmutable, hecha de capas de solo lectura, identificada por un *digest* (`sha256:…`). **Contenedor:** instancia en ejecución (imagen + una capa de escritura efímera).
- **Registro** (Docker Hub, GHCR, ECR, GCR): almacén de imágenes. Una etiqueta (`app:1.4`) puede moverse; un *digest* no: para producción, fija por digest.
- **Docker** es una de las herramientas; el estándar es OCI (`containerd`, `runc`, Podman). Kubernetes ya no usa Docker directamente (usa `containerd`/CRI-O), pero las imágenes son las mismas.

### 1.2 Dockerfile: cómo se escribe uno bueno ⚠️
```dockerfile
# syntax=docker/dockerfile:1
# --- etapa 1: construir (herramientas pesadas que NO viajan a producción) ---
FROM python:3.12-slim AS build
WORKDIR /app
COPY requirements.txt .                      # primero lo que cambia POCO ...
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt
COPY . .                                     # ... y al final lo que cambia mucho

# --- etapa 2: imagen final mínima ---
FROM python:3.12-slim
RUN useradd --create-home --uid 10001 app    # NO ejecutar como root
WORKDIR /app
COPY --from=build /install /usr/local
COPY --from=build /app /app
USER 10001
ENV PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health')"
CMD ["python", "-m", "app"]                  # forma 'exec' (JSON): recibe las señales (SIGTERM)
```
Reglas que ahorran horas y problemas:
1. **Orden por frecuencia de cambio.** Cada instrucción es una capa con caché; si una capa cambia, se **reconstruyen todas las siguientes**. Copia primero los archivos de dependencias, instala, y *después* el código.
2. **Multi-stage:** compila en una etapa grande, copia solo el resultado a una imagen pequeña (menos superficie de ataque, menos descarga).
3. **No root**, sistema de archivos de solo lectura cuando se pueda, **sin secretos en capas** (una capa borrada sigue en el historial: usa *secrets* de BuildKit o variables en tiempo de ejecución).
4. **`.dockerignore`** (`.git`, `node_modules`, `.env`, `__pycache__`) para que el contexto sea pequeño y no se filtre nada.
5. **Versiones fijadas** (`python:3.12.4-slim`, o por digest) para builds reproducibles; **un proceso por contenedor**; **logs a `stdout`**; **`CMD` en forma exec** y manejar `SIGTERM` para apagar con elegancia.

```python
import hashlib

def construir(instrucciones, archivos, cache):
    """Simula el caché de capas: la clave de una capa depende de su instrucción, del padre y,
    para COPY, del CONTENIDO de los archivos copiados. Devuelve el costo en segundos."""
    padre, costo = "", 0
    for instr, args, segundos in instrucciones:
        contenido = ""
        if instr == "COPY":
            contenido = "".join(archivos[a] for a in args)
        clave = hashlib.sha256(f"{padre}|{instr}|{args}|{contenido}".encode()).hexdigest()
        if clave not in cache:
            cache.add(clave)
            costo += segundos                     # capa reconstruida
        padre = clave
    return costo

ARCHIVOS = {"requirements.txt": "flask==3.0", "app.py": "v1", "otro.py": "x"}
mal = [("FROM", ["python"], 5), ("COPY", ["requirements.txt", "app.py", "otro.py"], 1), ("RUN", ["pip install"], 60)]
bien = [("FROM", ["python"], 5), ("COPY", ["requirements.txt"], 1), ("RUN", ["pip install"], 60),
        ("COPY", ["app.py", "otro.py"], 1)]

cache_mal, cache_bien = set(), set()
assert construir(mal, ARCHIVOS, cache_mal) == 66 and construir(bien, ARCHIVOS, cache_bien) == 67   # primer build
ARCHIVOS["app.py"] = "v2"                                      # el desarrollador edita UNA línea de código
costo_mal = construir(mal, ARCHIVOS, cache_mal)
costo_bien = construir(bien, ARCHIVOS, cache_bien)
print(f"tras editar app.py: orden malo {costo_mal} s, orden bueno {costo_bien} s")
assert costo_mal == 61 and costo_bien == 1                     # el malo reinstala dependencias cada vez
ARCHIVOS["requirements.txt"] = "flask==3.1"                    # solo si cambian las dependencias se paga el RUN
assert construir(bien, ARCHIVOS, cache_bien) == 62               # RUN (60) + las dos COPY (1 + 1); FROM sigue en caché
```

### 1.3 Docker Compose: un entorno completo en un comando ⚠️
```yaml
# docker-compose.yml  (arranque local del proyecto: API + worker + PostgreSQL + Redis + RabbitMQ)
services:
  api:
    build: ./api
    ports: ["8000:8000"]
    environment:
      DATABASE_URL: postgresql://app:dev@db:5432/app
      REDIS_URL: redis://cache:6379/0
      AMQP_URL: amqp://guest:guest@mq:5672/
    depends_on:
      db: { condition: service_healthy }
  worker:
    build: ./worker
    environment: { DATABASE_URL: "postgresql://app:dev@db:5432/app", AMQP_URL: "amqp://guest:guest@mq:5672/" }
    deploy: { replicas: 3 }
    depends_on: [mq, db]
  db:
    image: postgres:16
    environment: { POSTGRES_USER: app, POSTGRES_PASSWORD: dev, POSTGRES_DB: app }
    volumes: ["pgdata:/var/lib/postgresql/data"]
    healthcheck: { test: ["CMD-SHELL", "pg_isready -U app"], interval: 5s, retries: 10 }
  cache: { image: "redis:7" }
  mq: { image: "rabbitmq:3-management", ports: ["15672:15672"] }
volumes: { pgdata: {} }
```
Los servicios se ven por **nombre** (`db`, `cache`) en una red interna; los **volúmenes** conservan datos entre reinicios (sin volumen, los datos mueren con el contenedor). Comandos: `docker compose up -d --build`, `docker compose logs -f api`, `docker compose exec db psql -U app`, `docker compose down -v` (borra volúmenes).

## 2. Kubernetes (bases)

### 2.1 Qué problema resuelve
Con 3 contenedores usas Compose; con 300 en 20 máquinas necesitas: **colocarlos** (¿en qué nodo cabe?), **repararlos** (si cae uno, crear otro), **escalarlos**, **actualizarlos sin cortar el servicio**, **descubrirlos** (IPs que cambian) y **configurarlos**. Kubernetes (K8s) hace eso con un modelo **declarativo**: tú escribes *qué* quieres (3 réplicas de la imagen X) y controladores trabajan sin parar para que la realidad coincida.

### 2.2 Arquitectura
- **Plano de control:** `kube-apiserver` (la única puerta: toda herramienta habla con él), **`etcd`** (la base de datos del cluster, **un almacén replicado con Raft** — el Lab 3 en producción), `kube-scheduler` (asigna Pods a nodos según recursos y reglas), `controller-manager` (los bucles de reconciliación) y, en la nube, el *cloud-controller*.
- **Nodos de trabajo:** `kubelet` (arranca los contenedores del nodo y reporta), `kube-proxy` (reglas de red de los Services) y el *runtime* de contenedores (`containerd`).

### 2.3 Objetos esenciales
| Objeto | Para qué | Nota clave |
|---|---|---|
| **Pod** | La unidad mínima: 1+ contenedores que comparten red y volúmenes | Efímero: nace y muere; **no** lo crees a mano |
| **ReplicaSet** | Mantiene N Pods iguales | Lo gestiona el Deployment |
| **Deployment** | Pods *sin estado* + actualizaciones graduales + *rollback* | El objeto que más usarás |
| **Service** | IP/nombre estables (DNS) delante de Pods cambiantes; balancea | `ClusterIP` (interno), `NodePort`, `LoadBalancer` |
| **Ingress** | Rutas HTTP(S) externas → Services (TLS, host/ruta) | Necesita un *controller* (Nginx, Traefik) |
| **ConfigMap / Secret** | Configuración / datos sensibles | El *Secret* está en **base64, NO cifrado**: activa cifrado en reposo y RBAC estricto |
| **StatefulSet** | Pods *con estado*: identidad estable (`db-0`, `db-1`) y disco propio | Bases de datos; mejor un servicio gestionado |
| **DaemonSet** | Un Pod por nodo | Agentes de logs/métricas |
| **Job / CronJob** | Tareas finitas / programadas | |
| **PV / PVC** | Almacenamiento persistente y su solicitud | |
| **HPA** | Autoescalado horizontal por métricas | Fórmula de abajo |
| **Namespace · RBAC · NetworkPolicy** | Aislamiento lógico · permisos · reglas de tráfico entre Pods | Por defecto **todo Pod habla con todo** |

### 2.4 Deployment, Service y *probes* ⚠️
```yaml
apiVersion: apps/v1
kind: Deployment
metadata: { name: api, labels: { app: api } }
spec:
  replicas: 3
  selector: { matchLabels: { app: api } }
  strategy:
    type: RollingUpdate
    rollingUpdate: { maxSurge: 1, maxUnavailable: 0 }     # sin perder capacidad durante la actualización
  template:
    metadata: { labels: { app: api } }
    spec:
      containers:
        - name: api
          image: ghcr.io/miorg/api:1.4.2                  # nunca ':latest' en producción
          ports: [{ containerPort: 8000 }]
          envFrom: [{ configMapRef: { name: api-config } }, { secretRef: { name: api-secrets } }]
          resources:
            requests: { cpu: "250m", memory: "256Mi" }    # lo que el scheduler RESERVA
            limits:   { cpu: "500m", memory: "512Mi" }    # tope: pasar de memoria = OOMKilled
          readinessProbe: { httpGet: { path: /ready,  port: 8000 }, periodSeconds: 5 }    # ¿recibe tráfico?
          livenessProbe:  { httpGet: { path: /health, port: 8000 }, periodSeconds: 10, failureThreshold: 3 }  # ¿se reinicia?
      terminationGracePeriodSeconds: 30
---
apiVersion: v1
kind: Service
metadata: { name: api }
spec:
  selector: { app: api }
  ports: [{ port: 80, targetPort: 8000 }]
```
- **Readiness** decide si el Pod entra al balanceo (un Pod que arranca despacio o pierde la BD sale del servicio sin reiniciarse). **Liveness** decide si se **reinicia** (úsala con cuidado: una liveness que depende de la base de datos reinicia *todos* los Pods cuando la BD falla). **Startup** protege el arranque lento.
- **requests** vs **limits:** el scheduler usa *requests*; si un contenedor excede su *limit* de memoria, lo matan (**OOMKilled**); de CPU, solo lo ralentizan (*throttling*). Sin *requests* nada es predecible.
- **Apagado elegante:** K8s envía `SIGTERM`, espera `terminationGracePeriodSeconds` y luego `SIGKILL`; tu proceso debe dejar de aceptar peticiones, terminar las activas y salir.

### 2.5 El bucle de reconciliación
Los controladores no «ejecutan órdenes»: **observan** el estado real, **lo comparan** con el deseado y **corrigen**, una y otra vez. Por eso el sistema se autocura y por eso las acciones deben ser **idempotentes**.

```python
import itertools

class Cluster:
    def __init__(self):
        self.pods, self._ids = {}, itertools.count(1)
    def crear_pod(self, imagen):
        self.pods[f"pod-{next(self._ids)}"] = imagen
    def matar(self, nombre):
        del self.pods[nombre]

def reconciliar(cluster, deseado_replicas, imagen):
    """Un paso del controlador: observar -> comparar -> actuar. Devuelve cuántas acciones hizo."""
    actuales = [n for n, i in cluster.pods.items() if i == imagen]
    acciones = 0
    for _ in range(deseado_replicas - len(actuales)):
        cluster.crear_pod(imagen)
        acciones += 1
    for nombre in actuales[deseado_replicas:]:
        cluster.matar(nombre)
        acciones += 1
    return acciones

c = Cluster()
assert reconciliar(c, 3, "api:1") == 3 and len(c.pods) == 3
assert reconciliar(c, 3, "api:1") == 0                      # idempotente: ya está bien, no hace nada
c.matar("pod-2")                                            # un nodo muere
assert reconciliar(c, 3, "api:1") == 1 and len(c.pods) == 3 # se autocura
assert reconciliar(c, 2, "api:1") == 1 and len(c.pods) == 2 # escalar hacia abajo es el mismo bucle
print(sorted(c.pods))
```

### 2.6 Actualizaciones graduales y autoescalado
`maxSurge` = cuántos Pods **extra** puede haber; `maxUnavailable` = cuántos pueden faltar. Con `maxSurge: 1` y `maxUnavailable: 0` K8s crea un Pod nuevo, espera a que esté *ready* y recién entonces elimina uno viejo: **nunca baja la capacidad**. Con ambos en 0 el despliegue no avanzaría (el Lab 6 lo rechaza).

```python
def rolling_update(viejos, deseado, surge=1, no_disp=0):
    if surge == 0 and no_disp == 0:
        raise ValueError("se atasca")
    v, listos, arr = viejos, 0, 0
    historia = [(v, listos, arr)]
    minimo = max(0, deseado - no_disp)
    while (v, listos, arr) != (0, deseado, 0):
        listos, arr = listos + arr, 0                            # los arrancando pasan a listos
        v -= min(v, max(0, v + listos - minimo))                 # quita viejos sin bajar del mínimo
        arr = max(0, min(deseado - listos, deseado + surge - (v + listos)))   # crea sin pasar del máximo
        historia.append((v, listos, arr))
    return historia

h = rolling_update(4, 4, surge=1, no_disp=0)
for v, listos, arr in h:
    assert v + listos >= 4                    # capacidad nunca por debajo de lo deseado
    assert v + listos + arr <= 5              # exceso máximo: 1
assert h[0] == (4, 0, 0) and h[-1] == (0, 4, 0)
print(len(h) - 1, "pasos:", h)

import math
def hpa(actuales, metrica, objetivo, tolerancia=0.1, minimo=1, maximo=100):
    razon = metrica / objetivo
    n = actuales if abs(razon - 1) <= tolerancia else math.ceil(actuales * razon)
    return max(minimo, min(maximo, n))
assert hpa(4, 90, 60) == 6 and hpa(3, 61, 60) == 3 and hpa(10, 15, 60) == 3
```
**HPA:** `réplicas = ⌈actuales × métrica / objetivo⌉` (CPU, memoria o métricas propias como *lag* de cola). Sube rápido, baja con **ventana de estabilización** (5 min por defecto) para no oscilar. KEDA escala según el tamaño de una cola. El *Cluster Autoscaler* agrega **nodos** cuando no caben Pods.

### 2.7 Diagnóstico: el orden que siempre funciona ⚠️
```powershell
kubectl get pods -o wide                       # ¿qué estado tiene? ¿en qué nodo?
kubectl describe pod api-7d9f-xk2lp            # sección Events: la causa casi siempre está aquí
kubectl logs api-7d9f-xk2lp --previous         # logs de la ejecución ANTERIOR (si reinició)
kubectl rollout status deploy/api ; kubectl rollout undo deploy/api       # estado y marcha atrás
kubectl top pods ; kubectl get events --sort-by=.lastTimestamp
kubectl port-forward svc/api 8000:80           # probar un Service desde tu máquina
```
| Estado | Causa habitual | Primera acción |
|---|---|---|
| `Pending` | No hay nodo con recursos (requests), *taints*, PVC sin enlazar | `describe` → Events |
| `ImagePullBackOff` | Imagen/etiqueta inexistente o credenciales del registro | revisa nombre, tag, `imagePullSecrets` |
| `CrashLoopBackOff` | El proceso termina con error al arrancar | `logs --previous`, variables/secrets faltantes |
| `OOMKilled` | Excedió el *limit* de memoria | sube el límite o arregla la fuga |
| `Running` pero `0/1 Ready` | Falla la *readiness probe* | ruta/puerto de la sonda, dependencia caída |
| Service sin tráfico | El `selector` no coincide con las etiquetas del Pod | `kubectl get endpoints api` |

## 3. Infraestructura como código (IaC)

### 3.1 Por qué
Crear servidores a clics produce **«copos de nieve»**: nadie sabe qué hay, no se puede reproducir ni revisar. IaC trata la infraestructura como **software**: versionada en Git, revisada en *pull requests*, probada, reproducible (el mismo código crea desarrollo, *staging* y producción) y con **historial de cambios**.

**Declarativo vs imperativo.** *Declarativo* (Terraform, CloudFormation, Kubernetes YAML): describes el **resultado** y la herramienta calcula los pasos. *Imperativo* (scripts, Ansible en parte): describes los **pasos**. Lo declarativo es idempotente por diseño; lo imperativo exige cuidarlo tú.

### 3.2 Terraform en una página
- **Proveedores** (`aws`, `google`, `kubernetes`…) traducen recursos a llamadas de API.
- **Recursos** y **dependencias:** `aws_instance.web` que usa `aws_subnet.main.id` crea una dependencia implícita → define el **grafo**.
- **Estado (`terraform.tfstate`):** el mapa «lo que declaré ↔ lo que existe». Es **sensible** (puede contener secretos) y **crítico**: guárdalo en un *backend remoto* **con bloqueo** (S3 + DynamoDB, GCS, Terraform Cloud) y nunca en Git.
- **Ciclo:** `terraform init` → `fmt`/`validate` → **`plan`** (diferencia) → revisión → **`apply`**. El `plan` es el artefacto que se revisa en el PR.
- **Deriva (*drift*):** alguien cambió algo a mano; el siguiente `plan` lo muestra y `apply` lo revierte (o lo importas con `terraform import`).
- **Reemplazo:** ciertos cambios no son posibles *in-place* (p. ej. la zona de una instancia); el plan muestra `-/+` (destruir y crear), con impacto potencial en datos: **léelo siempre**.
- **Módulos** (reutilización), **workspaces/entornos** (mejor carpetas o *stacks* por entorno), `prevent_destroy` en recursos críticos.

```hcl
# main.tf  ⚠️ no ejecutado al construir la academia
terraform {
  required_version = ">= 1.6"
  backend "s3" { bucket = "mi-estado-tf", key = "prod/terraform.tfstate", region = "us-east-1", dynamodb_table = "tf-locks" }
}

resource "aws_vpc" "main" {
  cidr_block = "10.0.0.0/16"            # cambiarlo fuerza reemplazo (destruir y crear)
  tags       = { Name = "prod" }
}

resource "aws_subnet" "app" {
  vpc_id     = aws_vpc.main.id           # dependencia implícita: primero la VPC
  cidr_block = "10.0.1.0/24"
}

resource "aws_db_instance" "pg" {
  identifier          = "app-db"
  engine              = "postgres"
  instance_class      = "db.t4g.medium"
  allocated_storage   = 50
  username            = "app"
  password            = var.db_password  # variable sensible; NUNCA literal en el código
  skip_final_snapshot = false
  lifecycle { prevent_destroy = true }
}
```

El **Lab 6** reproduce el corazón de esto: `orden_topologico` (dependencias), `planificar` (qué crear/actualizar/**reemplazar**/borrar y en qué orden —borrar es el orden inverso—) y `aplicar`. Antes de seguir, prueba el mismo cálculo con la biblioteca estándar:

```python
from graphlib import TopologicalSorter, CycleError

deps = {"vm": {"red", "disco"}, "lb": {"vm"}, "dns": {"lb"}, "red": set(), "disco": set()}
orden_crear = list(TopologicalSorter(deps).static_order())
assert orden_crear.index("red") < orden_crear.index("vm") < orden_crear.index("lb") < orden_crear.index("dns")
orden_borrar = list(reversed(orden_crear))                    # destruir: primero los dependientes
assert orden_borrar.index("dns") < orden_borrar.index("lb") < orden_borrar.index("vm") < orden_borrar.index("red")

try:
    list(TopologicalSorter({"a": {"b"}, "b": {"a"}}).static_order())
    raise AssertionError("debía detectar el ciclo")
except CycleError as e:
    print("ciclo detectado:", e.args[1])

def plan(deseado, actual, inmutables=("cidr",)):
    crear = sorted(set(deseado) - set(actual))
    borrar = sorted(set(actual) - set(deseado))
    cambian = [n for n in deseado if n in actual and deseado[n] != actual[n]]
    reemplazar = [n for n in cambian if any(deseado[n].get(k) != actual[n].get(k) for k in inmutables)]
    actualizar = [n for n in cambian if n not in reemplazar]
    return {"crear": crear, "actualizar": sorted(actualizar), "reemplazar": sorted(reemplazar), "borrar": borrar}

actual = {"red": {"cidr": "10.0.0.0/16", "tag": "a"}, "vieja": {}}
deseado = {"red": {"cidr": "10.1.0.0/16", "tag": "a"}, "db": {"tam": 50}}
p = plan(deseado, actual)
assert p == {"crear": ["db"], "actualizar": [], "reemplazar": ["red"], "borrar": ["vieja"]}
print("plan:", p)
```
**Seguridad de IaC:** no pongas secretos en el código ni en el estado en claro (usa un gestor de secretos y variables sensibles); da a Terraform **permisos mínimos**; escanea el código (`tfsec`, `checkov`) para detectar buckets públicos o puertos abiertos al mundo; aplica solo desde CI con aprobación humana en producción. Alternativas: **OpenTofu** (bifurcación de código abierto), **Pulumi** (lenguajes generales), **CloudFormation/CDK**, **Ansible** (configuración de servidores).

## 4. Integración y entrega continuas

### 4.1 Conceptos
- **CI (integración continua):** cada cambio se integra en la rama principal **varias veces al día** y una máquina verifica que sigue sano: compilar, *lint*, tests, escaneos. Objetivo: encontrar el error cuando cuesta minutos arreglarlo, no semanas.
- **Entrega continua:** la rama principal está **siempre lista para desplegarse** y el despliegue es un botón. **Despliegue continuo:** sin botón, todo cambio verde llega a producción.
- **Desarrollo basado en el tronco** (*trunk-based*): ramas de vida corta, integración frecuente, **banderas de funcionalidad** (*feature flags*) para separar *desplegar* de *liberar*.
- **Métricas DORA:** frecuencia de despliegue, tiempo de entrega de un cambio (*lead time*), tasa de fallos de cambio y **tiempo medio de recuperación (MTTR)**. Los equipos de alto rendimiento mejoran las cuatro a la vez: velocidad y estabilidad **no** son un compromiso.

```python
from datetime import datetime, timedelta

def dora(despliegues, dias):
    """despliegues: lista de (commit_en, desplegado_en, fallo(bool), restaurado_en|None)."""
    freq = len(despliegues) / dias
    lead = sum((d - c for c, d, _, _ in despliegues), timedelta()) / len(despliegues)
    fallos = [x for x in despliegues if x[2]]
    tasa_fallos = len(fallos) / len(despliegues)
    mttr = sum((r - d for _, d, _, r in fallos), timedelta()) / len(fallos) if fallos else timedelta(0)
    return freq, lead, tasa_fallos, mttr

t0 = datetime(2026, 1, 5, 9, 0)
datos = [(t0 + timedelta(hours=i * 8), t0 + timedelta(hours=i * 8 + 2), i == 3, t0 + timedelta(hours=i * 8 + 2, minutes=30) if i == 3 else None)
         for i in range(10)]
freq, lead, tasa, mttr = dora(datos, dias=4)
print(f"{freq:.1f} despl./día · lead time {lead} · fallos {tasa:.0%} · MTTR {mttr}")
assert (round(freq, 1), lead, tasa, mttr) == (2.5, timedelta(hours=2), 0.1, timedelta(minutes=30))
```

### 4.2 Un pipeline completo (GitHub Actions) ⚠️
```yaml
# .github/workflows/ci.yml
name: ci
on:
  pull_request:
  push: { branches: [main] }
permissions: { contents: read }                     # permisos mínimos del GITHUB_TOKEN
concurrency: { group: "ci-${{ github.ref }}", cancel-in-progress: true }

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix: { python: ["3.11", "3.12"], os: [ubuntu-latest] }
    steps:
      - uses: actions/checkout@v4                   # en proyectos serios, fija la acción por SHA del commit
      - uses: actions/setup-python@v5
        with: { python-version: "${{ matrix.python }}", cache: pip }
      - run: pip install -r requirements.txt
      - run: python -m unittest discover -s tests
      - run: python ejercicios/fase_05/verificar_fase_05.py

  seguridad:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install pip-audit && pip-audit -r requirements.txt     # dependencias con CVE
      # + detector de secretos (gitleaks) y análisis estático (CodeQL)

  imagen:
    needs: [test, seguridad]                        # el DAG: solo si los dos anteriores pasan
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    permissions: { contents: read, packages: write, id-token: write }
    steps:
      - uses: actions/checkout@v4
      - uses: docker/login-action@v3
        with: { registry: ghcr.io, username: "${{ github.actor }}", password: "${{ secrets.GITHUB_TOKEN }}" }
      - uses: docker/build-push-action@v6
        with: { push: true, tags: "ghcr.io/${{ github.repository }}:${{ github.sha }}", cache-from: type=gha, cache-to: "type=gha,mode=max" }

  desplegar:
    needs: imagen
    runs-on: ubuntu-latest
    environment: produccion                          # exige aprobación manual configurada en el repositorio
    steps:
      - run: echo "kubectl set image deploy/api api=ghcr.io/${{ github.repository }}:${{ github.sha }}"
```
Ideas clave: **el pipeline es un DAG** (`needs`) y la **matriz** multiplica trabajos (`expandir_matriz`, Lab 6); la **caché** se indexa por el *hash del contenido* de las entradas; los trabajos independientes corren en paralelo (el **camino crítico** fija el tiempo mínimo); un fallo omite a los dependientes pero no a los independientes; **construye una vez, despliega la misma imagen en todos los entornos** (etiquetada con el SHA del commit); para hablar con la nube usa **OIDC** (credenciales efímeras) en vez de claves de larga vida guardadas como secreto.

```python
import graphlib, hashlib

def clave(nombre, entradas):
    return hashlib.sha256((nombre + "|" + "|".join(entradas)).encode()).hexdigest()[:10]

def ejecutar(trabajos, contenido, cache):
    """trabajos: nombre -> (dependencias, segundos). Devuelve (orden, segundos reales, trabajos en caché)."""
    ts = graphlib.TopologicalSorter({n: set(d) for n, (d, _) in trabajos.items()})
    claves, segundos, en_cache = {}, 0, []
    for n in ts.static_order():
        deps, costo = trabajos[n]
        k = clave(n, [contenido[n]] + [claves[d] for d in sorted(deps)])    # cambia si cambia el código O una dependencia
        claves[n] = k
        if k in cache:
            en_cache.append(n)
        else:
            cache.add(k)
            segundos += costo
    return segundos, sorted(en_cache)

T = {"lint": ([], 20), "test": ([], 120), "build": (["lint", "test"], 90), "e2e": (["build"], 300)}
C = {"lint": "l1", "test": "t1", "build": "b1", "e2e": "e1"}
cache = set()
assert ejecutar(T, C, cache) == (530, [])
assert ejecutar(T, C, cache) == (0, ["build", "e2e", "lint", "test"])        # nada cambió: todo en caché
C["test"] = "t2"                                                            # cambia el código de los tests
segundos, hits = ejecutar(T, C, cache)
assert hits == ["lint"] and segundos == 120 + 90 + 300                      # lint se reutiliza; test y TODO lo posterior se recalcula
print("tras tocar los tests:", segundos, "s, en caché:", hits)
```

### 4.3 Estrategias de despliegue
| Estrategia | Cómo | Riesgo | Costo | *Rollback* |
|---|---|---|---|---|
| **Recreate** | Apaga la versión vieja, arranca la nueva | **Caída** | Mínimo | Redesplegar |
| **Rolling** | Reemplaza instancia por instancia | Dos versiones conviven (¡compatibilidad!) | Bajo | Lento (otro rolling) |
| **Blue/Green** | Dos entornos completos; se conmuta el tráfico | Doble capacidad temporal | Alto | **Instantáneo** (volver a conmutar) |
| **Canary** | Pocos usuarios (1–5 %) a la nueva; se amplía si las métricas van bien | Una fracción afectada | Medio | Rápido (quitar el canario) |
| **Sombra (*shadow*)** | Copia del tráfico real a la nueva versión, sin respuesta al usuario | Efectos laterales si escribe | Alto | N/A |

Un canario necesita una **decisión automática y objetiva**: comparar el error del canario con el de la versión estable con suficientes muestras.

```python
import math

def decision_canario(err_base, n_base, err_canario, n_canario, min_muestras=500, z_critico=2.33):
    """Promover / esperar / revertir con una prueba z de una cola sobre dos proporciones."""
    if n_canario < min_muestras:
        return "esperar"
    p1, p2 = err_base / n_base, err_canario / n_canario
    p = (err_base + err_canario) / (n_base + n_canario)
    se = math.sqrt(p * (1 - p) * (1 / n_base + 1 / n_canario)) or 1e-12
    z = (p2 - p1) / se                                       # ¿el canario falla significativamente MÁS?
    return "revertir" if z > z_critico else "promover"

assert decision_canario(100, 100000, 1, 200) == "esperar"                # pocas muestras: no concluyas
assert decision_canario(100, 100000, 1, 1000) == "promover"              # 0,10 % vs 0,10 %: igual
assert decision_canario(100, 100000, 15, 1000) == "revertir"             # 1,5 % vs 0,1 %: claramente peor
assert decision_canario(100, 100000, 2, 1000) == "promover"              # 0,2 % vs 0,1 %: dentro del ruido estadístico
```

### 4.4 Migraciones de base de datos sin tiempo de inactividad
Con *rolling*, durante unos minutos conviven código **viejo y nuevo** contra **la misma** base. El esquema debe ser compatible con ambos: patrón **expandir → migrar → contraer**.
1. **Expandir:** agrega la columna nueva como *nullable* (la versión vieja la ignora).
2. **Desplegar** código que escribe en ambas y lee de la nueva con *fallback*; **rellena** los datos antiguos por lotes.
3. **Contraer:** cuando ya no queda código viejo, elimina la columna antigua en un despliegue posterior.
Nunca renombres o elimines una columna en el mismo despliegue que cambia el código.

```python
import sqlite3
db = sqlite3.connect(":memory:")
db.executescript("CREATE TABLE usuarios (id INTEGER PRIMARY KEY, nombre_completo TEXT);"
                 "INSERT INTO usuarios (nombre_completo) VALUES ('Ana Pérez'), ('Luis Gómez');")

def app_v1_lee(id):  return db.execute("SELECT nombre_completo FROM usuarios WHERE id=?", (id,)).fetchone()[0]
def app_v1_escribe(n): db.execute("INSERT INTO usuarios (nombre_completo) VALUES (?)", (n,))
def app_v2_lee(id):
    nombre, apellido, completo = db.execute("SELECT nombre, apellido, nombre_completo FROM usuarios WHERE id=?", (id,)).fetchone()
    return f"{nombre} {apellido}" if nombre else completo                 # fallback a lo antiguo
def app_v2_escribe(nombre, apellido):                                      # escribe en AMBOS formatos
    db.execute("INSERT INTO usuarios (nombre, apellido, nombre_completo) VALUES (?,?,?)", (nombre, apellido, f"{nombre} {apellido}"))

db.execute("ALTER TABLE usuarios ADD COLUMN nombre TEXT")                  # 1. EXPANDIR (sin romper v1)
db.execute("ALTER TABLE usuarios ADD COLUMN apellido TEXT")
assert app_v1_lee(1) == "Ana Pérez"                                        # v1 sigue funcionando
app_v2_escribe("Marta", "Ruiz")                                            # 2. v2 convive con v1
app_v1_escribe("Pedro Soto")
assert app_v2_lee(3) == "Marta Ruiz" and app_v2_lee(4) == "Pedro Soto"     # v2 lee ambos formatos
for id_, completo in db.execute("SELECT id, nombre_completo FROM usuarios WHERE nombre IS NULL").fetchall():
    n, a = completo.split(" ", 1)                                          # rellenado por lotes
    db.execute("UPDATE usuarios SET nombre=?, apellido=? WHERE id=?", (n, a, id_))
db.commit()
assert [app_v2_lee(i) for i in (1, 2, 3, 4)] == ["Ana Pérez", "Luis Gómez", "Marta Ruiz", "Pedro Soto"]
# 3. CONTRAER (despliegue posterior): ya nadie usa nombre_completo -> se elimina la columna vieja
print("migración en 3 fases sin romper ninguna versión del código")
```

## 5. La nube en una página

| Modelo | Tú gestionas | Ejemplos |
|---|---|---|
| **IaaS** | SO, runtime, app, datos | EC2, Compute Engine, VMs |
| **CaaS/Kubernetes** | Contenedores y su configuración | EKS, GKE, AKS, ECS, Cloud Run |
| **PaaS** | Solo app y datos | Elastic Beanstalk, App Engine, Heroku, Fly.io |
| **FaaS** (*serverless*) | Solo funciones | Lambda, Cloud Functions |
| **SaaS** | Nada (usas el producto) | GitHub, Gmail |

| Necesidad | AWS | GCP |
|---|---|---|
| Máquinas virtuales | EC2 | Compute Engine |
| Contenedores gestionados | ECS / EKS / Fargate | GKE / Cloud Run |
| Funciones | Lambda | Cloud Functions |
| Almacenamiento de objetos | S3 | Cloud Storage |
| Base relacional gestionada | RDS / Aurora | Cloud SQL / AlloyDB |
| Cola / pub-sub | SQS / SNS | Pub/Sub |
| Red privada y balanceo | VPC, ALB/NLB | VPC, Cloud Load Balancing |
| Identidad y permisos | IAM | IAM |
| Métricas y logs | CloudWatch | Cloud Monitoring/Logging |

- **Responsabilidad compartida:** el proveedor asegura la nube (centros de datos, hipervisor); **tú** aseguras *en* la nube (IAM, configuración, datos). La mayoría de los incidentes en la nube son **configuraciones erróneas** tuyas (bucket público, clave filtrada), no del proveedor.
- **IAM con mínimo privilegio:** roles para cargas de trabajo (no usuarios con claves), permisos por recurso, MFA, revisar y rotar. La política `*:*` es una deuda.
- **Disponibilidad:** una **zona de disponibilidad (AZ)** es un centro de datos aislado; despliega en **≥ 2–3 AZ** (la disponibilidad en paralelo del Lab 6 explica por qué) y usa **multi-región** solo si el negocio lo exige: cuesta mucho y complica los datos. Define **RTO** (cuánto tardas en volver) y **RPO** (cuántos datos aceptas perder) *antes* de elegir arquitectura: copias de seguridad ⇒ RPO de horas; réplica síncrona ⇒ RPO ≈ 0.
- **Costo (FinOps):** etiqueta todo; presupuestos y alertas; instancias *spot* para tareas tolerantes; ¡el tráfico de **salida** (*egress*) y los NAT *gateways* suelen sorprender!; apaga lo que no usas.
- **Serverless:** sin servidores que gestionar, escala a cero, pago por uso; pero latencia de arranque en frío, límites de tiempo/memoria, depuración local más difícil y riesgo de dependencia del proveedor. Excelente para cargas irregulares y *glue code*.

## 6. Cadena de suministro y secretos
- **Secretos:** nunca en Git, imágenes ni *logs*. Usa un gestor (AWS Secrets Manager, GCP Secret Manager, HashiCorp Vault, *Sealed Secrets* en K8s), con **rotación** y acceso por identidad de la carga de trabajo. El detector de secretos del Lab 5 de la Fase 4 va en *pre-commit* y en CI.
- **Dependencias:** fija versiones (*lockfiles*), automatiza actualizaciones (Dependabot/Renovate), audita vulnerabilidades en CI, genera un **SBOM** (lista de componentes) y **firma** las imágenes (Sigstore/cosign) para que el cluster solo ejecute lo que tu CI produjo. Fija las acciones de terceros de CI por **SHA**, no por etiqueta movible.
- **Principio:** el pipeline es un objetivo de ataque de altísimo valor (tiene credenciales de despliegue): dale **permisos mínimos**, entornos con aprobación y *runners* efímeros.

---

## Errores típicos de este módulo
| Error | Por qué ocurre | Cómo evitarlo |
|---|---|---|
| `COPY . .` antes de instalar dependencias | Invalida el caché en cada cambio de código | Copiar primero `requirements.txt`/`package.json` |
| Imagen `latest` o sin fijar versión | Builds no reproducibles; «ayer funcionaba» | Etiqueta con versión/SHA y fija la base |
| Contenedor como root; secretos en la imagen | Valores por defecto cómodos | `USER` no root, secretos en tiempo de ejecución |
| Sin `requests`/`limits` en Kubernetes | El scheduler y el OOM actúan a ciegas | Define ambos; empieza medido (métricas) |
| Liveness que depende de la base de datos | Un fallo externo reinicia todos los Pods | Liveness solo del proceso; dependencias en readiness |
| Pods con estado sin volumen persistente | Los datos mueren con el Pod | PVC/StatefulSet, o un servicio gestionado |
| Editar recursos «a mano» en la consola | Deriva: el estado real deja de coincidir con el código | Todo cambio por IaC; `plan` periódico para detectar deriva |
| `terraform apply` sin leer el plan (`-/+`) | Reemplazar una base de datos = perder datos | Revisión del plan en el PR; `prevent_destroy` |
| Estado de Terraform en Git o sin bloqueo | Fuga de secretos y estados corruptos | Backend remoto con bloqueo y cifrado |
| Claves de nube de larga vida en secretos de CI | Si se filtran, es acceso total | OIDC + roles con permisos mínimos |
| Cambiar esquema y código en el mismo despliegue | Con *rolling* conviven ambas versiones | Expandir → migrar → contraer |
| Canary sin criterio objetivo de promoción | Decisiones a ojo | Métricas, mínimo de muestras, umbrales automáticos |
| Pipeline lento y secuencial | Todo en serie | DAG con paralelismo, caché por contenido, pruebas por impacto |

## Ejercicios guiados
1. **Optimiza un Dockerfile (⚠️ si tienes Docker).** Toma un `Dockerfile` ingenuo (`FROM python`, `COPY . .`, `pip install`) y reduce el tiempo de reconstrucción tras editar una línea y el tamaño final (multi-stage, `slim`, no root, `.dockerignore`). Mide antes/después con `docker build` y `docker images`. Verifica el modelo con el bloque de capas de arriba.
2. **Plan de Terraform a mano (Lab 6).** Para el estado deseado `{red, disco, vm, lb}` y un estado actual con una `vm` de otro tipo y un `bucket` sobrante, escribe el plan esperado y compruébalo con `planificar`. Añade un campo inmutable y un ciclo `lb → vm → lb`; observa el `CicloError`.
3. **Un pipeline para tu repositorio (Lab 6 + ⚠️ GitHub Actions).** Dibuja el DAG de tu proyecto (lint, tests unitarios, tests de integración, build, imagen, despliegue a *staging*, humo, producción). Calcula con `niveles_paralelos` su **camino crítico** y decide qué cachear y qué paralelizar. Implementa el `ci.yml` y mide el tiempo.
4. **Despliegue sin caída (Lab 6).** Para 6 réplicas, calcula con `rolling_update` cuántos pasos requiere cada combinación `maxSurge`/`maxUnavailable` (1/0, 2/0, 0/1, 25 %/25 %) y qué capacidad mínima tiene el servicio. Elige una para un servicio que no tolera pérdida de capacidad y otra para uno con presupuesto ajustado.
5. **Autoescalado y colas (Lab 6 + módulo 2).** Simula con `Autoescalador` un tráfico con picos cada 5 minutos; ajusta la ventana de bajada para que no oscile pero tampoco deje réplicas ociosas horas. Explica por qué para *workers* de colas conviene escalar por **lag** y no por CPU.
6. **Migración sin caída.** Con el patrón expandir-migrar-contraer, planifica el renombrado de la columna `precio` (entero, céntimos) a `precio_cents` en una tabla de 50 millones de filas: lotes de relleno, bloqueos, qué versión del código despliegas en cada paso y cómo haces *rollback* en cada uno.
7. **Runbook de diagnóstico (⚠️).** Escribe una tabla propia «síntoma → comando → causa probable» para los 6 estados de la sección 2.7 y practícala con un cluster local (kind/minikube) rompiéndolos a propósito.

## Preguntas de entrevista
1. ¿Qué diferencia hay entre un contenedor y una máquina virtual? ¿Qué implica para la seguridad?
2. ¿Por qué el orden de las instrucciones de un Dockerfile afecta al tiempo de construcción? ¿Qué es una compilación multi-stage?
3. Explica el flujo desde `kubectl apply` hasta que un Pod está sirviendo tráfico. ¿Qué papel tiene `etcd`?
4. ¿Diferencia entre *liveness* y *readiness*? ¿Cuál es el riesgo de una liveness mal diseñada?
5. ¿Qué pasa cuando un contenedor supera su límite de memoria y cuando supera el de CPU?
6. ¿Qué significa «declarativo» y por qué una acción debe ser idempotente en un bucle de reconciliación?
7. ¿Qué es el estado de Terraform, por qué es crítico y cómo se protege? ¿Qué es la deriva?
8. ¿Cómo detectas que un `plan` va a destruir una base de datos? ¿Qué barreras pondrías?
9. Compara blue/green, canary y rolling: riesgo, costo, *rollback*. ¿Cómo decides automáticamente promover un canario?
10. ¿Cómo cambias el esquema de una base de datos sin tiempo de inactividad cuando el despliegue es gradual?
11. ¿Cómo evitarías que un secreto termine en un repositorio o en una imagen? ¿Qué harías si ocurre?
12. ¿Qué son las métricas DORA y qué dice la investigación sobre velocidad y estabilidad?

## Cierre del módulo
- [ ] Lab 6 en verde (parte de IaC, pipeline, matriz, *rolling update* y autoescalado) — `verificar_fase_05.py`.
- [ ] Tengo un `Dockerfile` multi-stage y un `docker-compose.yml` de mi proyecto ⚠️.
- [ ] Puedo explicar la arquitectura de Kubernetes y diagnosticar un Pod en `CrashLoopBackOff` ⚠️.
- [ ] Mi infraestructura (aunque sea mínima) está declarada como código y el `plan` se revisa en un PR ⚠️.
- [ ] Mi pipeline de CI es un DAG con caché, tests y escaneos, y despliega siempre **la misma imagen** inmutable ⚠️.

⬅️ [Módulo 2 — Escalado, resiliencia y mensajería](modulo_02.md) · ➡️ [Módulo 4 — Observabilidad, SRE, System Design y Proyecto](modulo_04.md)
