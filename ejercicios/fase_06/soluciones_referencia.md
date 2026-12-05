# Soluciones de referencia — Fase 6

> **No mires esto antes de intentarlo.** Regla: 45 minutos de intento real por reto (los labs 2, 3 y 5, 60). Si te bloqueas, lee solo *Ideas clave*, vuelve a intentarlo y compara con el código al final.
>
> Cada bloque `python` bajo `### Archivo: lab0X_*.py` es el módulo completo y **pasa los tests** de la carpeta (la entrega se verificó extrayendo estos bloques y ejecutando la suite completa, repetidas veces).

**Cómo estudiar una solución:** (1) ¿qué **invariante** o propiedad la hace correcta (un decodificador que reconstruye lo codificado, un diff que reconstruye el árbol nuevo, una retropropagación igual al gradiente numérico, una criptografía que reproduce los vectores del RFC)? (2) ¿contra qué **versión obvia** la comparo? (3) ¿qué **casos límite** sostienen los tests (vacío, uno, duplicados, desbordes, entradas malignas)? (4) ¿qué complejidad tiene y de qué depende?

**Alcance honesto:** los seis laboratorios son Python de biblioteca estándar y **no usan red ni ninguna API de IA**: el «modelo de lenguaje» es una función que se pasa por parámetro. Verifican **algoritmos y contratos**, no la calidad de ningún modelo ni el comportamiento de herramientas externas (PyTorch, Rust/Go, Burp Suite, Vault, k6, Wasm real, navegadores). Esas partes aparecen en los módulos con ⚠️ y **no se ejecutaron** al construir la academia.


---

## Lab 1 — Ingeniería con LLMs sin red

**Ideas clave**
- **El «modelo» es una función que recibes:** todo el laboratorio es determinista porque el LLM se sustituye por un doble de prueba. Así se prueba una aplicación real; la calidad del modelo se mide con *evals*, no con tests unitarios.
- **BM25:** `idf = ln(1 + (N − n + 0,5)/(n + 0,5))` y, por término, `idf · f·(k1+1) / (f + k1·(1 − b + b·|d|/avgdl))`. La saturación de `f` y la normalización por longitud hacen que un documento corto con el término gane a uno largo con la misma frecuencia. Solo se devuelven puntajes > 0 y los empates se rompen por índice.
- **Embedding de juguete (hashing trick):** cada token suma ±1 en la posición `sha256(token) % dim` (el signo sale del siguiente byte); luego se normaliza. No captura sinónimos, pero la tubería (coseno, índice, fusión) es idéntica a la real. `coseno` devuelve 0 si algún vector es nulo.
- **RRF:** `Σ 1/(k + posición)` por lista; premia el consenso y no necesita calibrar puntajes de escalas distintas. Empates: orden de primera aparición.
- **Contexto con presupuesto:** se numera `[n]` solo lo que *se usa* (el número cuenta fragmentos incluidos, no posiciones originales) y un fragmento que no cabe se salta para probar con uno más corto.
- **Métricas:** `precision@k` divide entre `k` fijo; `recall@k` sobre los relevantes (sin relevantes = 1,0); `MRR` promedia `1/posición`; la normalización de `coincidencia_exacta`/`f1_tokens` quita acentos, signos y artículos (estilo SQuAD).
- **JSON estructurado:** `raw_decode` desde cada `{` evita regex frágiles y respeta llaves dentro de cadenas; `bool` no es `int` aunque `True == 1`; el reintento **añade el último error** al prompt original (no acumula).
- **Caché semántica:** coseno ≥ umbral, LRU con `OrderedDict`, `guardar` repetido no duplica. **Inyección:** la detección es una lista de patrones (alerta, no barrera); `envolver_documento` escapa `<` y `>` para que el dato no cierre la etiqueta.
- **Agente:** los errores de herramienta y de formato vuelven como **observaciones**; la repetición se detecta sobre `(nombre, args)` con `json.dumps(sort_keys=True)`; el límite de pasos y el de repeticiones son distintos.

### Archivo: `lab01_llm.py`
```python
"""Lab 1 - Ingenieria con LLMs sin red: RAG, evaluaciones, salidas estructuradas, costos, cache,
seguridad y agentes.

Ningun lab llama a una API real: el "modelo" es una funcion que recibes por parametro. Asi todo es
determinista y verificable; el mismo codigo sirve despues con un cliente real.
"""
import hashlib
import json
import math
import re
import unicodedata
from collections import Counter, OrderedDict


# ------------------------------------------------------------------ texto y tokens
def _sin_acentos(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def tokenizar(texto):
    """Minusculas, sin acentos, palabras alfanumericas. ``"Canción, 2 veces!"`` -> ``["cancion","2","veces"]``."""
    return re.findall(r"[a-z0-9]+", _sin_acentos(texto).lower())


def estimar_tokens(texto):
    """Heuristica de la industria: ~4 caracteres por token. 0 si esta vacio; si no, ``ceil(len/4)``."""
    return math.ceil(len(texto) / 4) if texto else 0


def trocear(texto, tam, solape=0):
    """Parte ``texto`` en trozos de ``tam`` palabras que comparten ``solape`` palabras con el anterior.

    El ultimo trozo no se repite si ya quedo cubierto por el anterior. ``solape >= tam`` -> ValueError.
    Texto vacio -> ``[]``.
    """
    if tam <= 0 or solape < 0 or solape >= tam:
        raise ValueError("se requiere 0 <= solape < tam")
    palabras = texto.split()
    trozos, i = [], 0
    while i < len(palabras):
        trozos.append(" ".join(palabras[i:i + tam]))
        if i + tam >= len(palabras):
            break
        i += tam - solape
    return trozos


# ------------------------------------------------------------------ recuperacion
class BM25:
    """Ranking lexico BM25. ``idf = ln(1 + (N - n + 0.5) / (n + 0.5))``.

    ``score(d, q) = sum_t idf(t) * f * (k1 + 1) / (f + k1 * (1 - b + b * |d| / avgdl))``
    ``buscar`` devuelve ``[(indice, score)]`` con score > 0, de mayor a menor (empates: indice menor).

    Atributos que usan los tests: ``idf`` (dict termino -> idf), ``n`` (numero de documentos), ``avgdl`` y ``k1``/``b``.
    ``puntaje(i, consulta_tokens)`` es util como ayudante. Corpus vacio -> ``buscar`` devuelve ``[]``.
    """

    def __init__(self, documentos, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.tokens = [tokenizar(d) for d in documentos]
        self.n = len(self.tokens)
        self.largos = [len(t) for t in self.tokens]
        self.avgdl = sum(self.largos) / self.n if self.n else 0.0
        self.frecuencias = [Counter(t) for t in self.tokens]
        df = Counter()
        for t in self.tokens:
            df.update(set(t))
        self.idf = {t: math.log(1 + (self.n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def puntaje(self, i, consulta_tokens):
        total, f, dl = 0.0, self.frecuencias[i], self.largos[i]
        for t in consulta_tokens:
            if t not in f:
                continue
            fr = f[t]
            denom = fr + self.k1 * (1 - self.b + self.b * dl / self.avgdl)
            total += self.idf[t] * fr * (self.k1 + 1) / denom
        return total

    def buscar(self, consulta, k=3):
        q = tokenizar(consulta)
        puntajes = [(i, self.puntaje(i, q)) for i in range(self.n)]
        puntajes = [p for p in puntajes if p[1] > 0]
        puntajes.sort(key=lambda p: (-p[1], p[0]))
        return puntajes[:k]


def embedding_hash(texto, dim=64):
    """Embedding de juguete: bolsa de palabras con *hashing trick*, normalizado a norma 1.

    Cada token suma +1 en la posicion ``sha256(token) % dim`` (signo = bit siguiente del hash: +1/-1).
    Texto sin tokens -> vector de ceros. Sirve para practicar; uno real captura sinonimos.
    """
    v = [0.0] * dim
    for t in tokenizar(texto):
        h = hashlib.sha256(t.encode()).digest()
        idx = int.from_bytes(h[:4], "big") % dim
        v[idx] += 1.0 if h[4] % 2 == 0 else -1.0
    norma = math.sqrt(sum(x * x for x in v))
    return [x / norma for x in v] if norma else v


def coseno(a, b):
    """Similitud coseno. Si alguno tiene norma 0 devuelve 0.0. Longitudes distintas -> ValueError."""
    if len(a) != len(b):
        raise ValueError("dimensiones distintas")
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


class IndiceVectorial:
    """Indice de fuerza bruta: ``agregar(id, texto)`` y ``buscar(consulta, k)`` -> ``[(id, similitud)]``."""

    def __init__(self, dim=64):
        self.dim = dim
        self.items = {}

    def agregar(self, id_, texto):
        self.items[id_] = embedding_hash(texto, self.dim)

    def buscar(self, consulta, k=3):
        q = embedding_hash(consulta, self.dim)
        r = [(i, coseno(q, v)) for i, v in self.items.items()]
        r = [x for x in r if x[1] > 0]
        r.sort(key=lambda x: (-x[1], str(x[0])))
        return r[:k]


def fusion_rrf(rankings, k=60):
    """Reciprocal Rank Fusion: cada lista aporta ``1 / (k + posicion)`` (posicion desde 1) a cada id.

    Devuelve ids ordenados por puntaje total descendente (empate: orden de primera aparicion).
    """
    puntos, orden = {}, {}
    for ranking in rankings:
        for pos, id_ in enumerate(ranking, 1):
            puntos[id_] = puntos.get(id_, 0.0) + 1.0 / (k + pos)
            orden.setdefault(id_, len(orden))
    return sorted(puntos, key=lambda i: (-puntos[i], orden[i]))


def armar_contexto(fragmentos, presupuesto_tokens):
    """Numera fragmentos ``[1] texto`` en orden mientras quepan en el presupuesto.

    Un fragmento que no cabe se salta y se intenta con el siguiente (puede caber uno mas corto).
    Devuelve ``(contexto, indices_usados)``; el costo de cada uno es ``estimar_tokens(linea)`` (sin saltos).
    """
    lineas, usados, gastado = [], [], 0
    for i, f in enumerate(fragmentos):
        linea = f"[{len(usados) + 1}] {f}"
        costo = estimar_tokens(linea)
        if gastado + costo <= presupuesto_tokens:
            lineas.append(linea)
            usados.append(i)
            gastado += costo
    return "\n".join(lineas), usados


# ------------------------------------------------------------------ evaluaciones
def precision_at_k(recuperados, relevantes, k):
    """Fraccion de los primeros ``k`` recuperados que son relevantes (divide entre ``k`` fijo). k<=0 -> ValueError."""
    if k <= 0:
        raise ValueError("k debe ser > 0")
    rel = set(relevantes)
    return sum(1 for r in recuperados[:k] if r in rel) / k


def recall_at_k(recuperados, relevantes, k):
    """Fraccion de los relevantes que aparecen en los primeros ``k``. Sin relevantes -> 1.0 (nada que perder)."""
    rel = set(relevantes)
    if not rel:
        return 1.0
    return len(rel & set(recuperados[:k])) / len(rel)


def mrr(listas_recuperadas, listas_relevantes):
    """Media del inverso de la posicion del primer relevante (0 si no aparece). Listas vacias -> 0.0."""
    if not listas_recuperadas:
        return 0.0
    total = 0.0
    for rec, rel in zip(listas_recuperadas, listas_relevantes):
        rel = set(rel)
        for pos, r in enumerate(rec, 1):
            if r in rel:
                total += 1.0 / pos
                break
    return total / len(listas_recuperadas)


def _normalizar_respuesta(s):
    s = _sin_acentos(s.lower())
    s = re.sub(r"\b(el|la|los|las|un|una|the|a|an)\b", " ", s)
    return " ".join(re.findall(r"[a-z0-9]+", s))


def coincidencia_exacta(pred, ref):
    """True si ``pred`` y ``ref`` son iguales tras normalizar (minusculas, sin acentos/puntuacion/articulos)."""
    return _normalizar_respuesta(pred) == _normalizar_respuesta(ref)


def f1_tokens(pred, ref):
    """F1 sobre bolsas de tokens normalizados (estilo SQuAD). Ambos vacios -> 1.0; solo uno vacio -> 0.0."""
    p, r = _normalizar_respuesta(pred).split(), _normalizar_respuesta(ref).split()
    if not p and not r:
        return 1.0
    comun = sum((Counter(p) & Counter(r)).values())
    if comun == 0:
        return 0.0
    prec, rec = comun / len(p), comun / len(r)
    return 2 * prec * rec / (prec + rec)


# ------------------------------------------------------------------ salidas estructuradas
class SalidaInvalida(ValueError):
    """La salida del modelo no es JSON valido o no cumple el esquema."""


_TIPOS = {"str": str, "int": int, "float": (int, float), "bool": bool, "list": list, "dict": dict}


def extraer_json(texto):
    """Devuelve el primer objeto JSON ``{...}`` de ``texto`` (aunque venga dentro de un bloque de código Markdown
    o rodeado de charla). Si no hay ninguno que se pueda parsear -> ``SalidaInvalida``.
    Debe respetar llaves dentro de cadenas: ``'{"a": "}"}'`` es valido.
    """
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", texto):
        try:
            obj, _ = dec.raw_decode(texto[m.start():])
        except ValueError:
            continue
        if isinstance(obj, dict):
            return obj
    raise SalidaInvalida("no se encontro un objeto JSON")


def validar_esquema(obj, esquema):
    """``esquema`` = ``{"campo": "str"|"int"|"float"|"bool"|"list"|"dict"}``; un ``?`` al final
    (``"int?"``) lo hace opcional. Devuelve ``obj`` si todo cumple; si no, ``SalidaInvalida`` con un mensaje
    que nombra el campo. ``bool`` no cuenta como ``int``. Campos extra se ignoran.
    """
    for campo, tipo in esquema.items():
        opcional = tipo.endswith("?")
        nombre = tipo.rstrip("?")
        if campo not in obj:
            if opcional:
                continue
            raise SalidaInvalida(f"falta el campo '{campo}'")
        v = obj[campo]
        esperado = _TIPOS[nombre]
        if isinstance(v, bool) and nombre in ("int", "float"):
            raise SalidaInvalida(f"el campo '{campo}' debe ser {nombre}")
        if not isinstance(v, esperado):
            raise SalidaInvalida(f"el campo '{campo}' debe ser {nombre}")
    return obj


def pedir_estructurado(llm, prompt, esquema, max_intentos=3):
    """Llama ``llm(prompt)`` y valida. Si falla, reintenta anadiendo al prompt el error:
    ``prompt + "\\n\\nError anterior: " + mensaje + "\\nResponde solo con JSON valido."``
    Tras ``max_intentos`` fallos relanza el ultimo ``SalidaInvalida``. Devuelve ``(objeto, intentos_usados)``.
    """
    actual, ultimo = prompt, None
    for intento in range(1, max_intentos + 1):
        try:
            return validar_esquema(extraer_json(llm(actual)), esquema), intento
        except SalidaInvalida as e:
            ultimo = e
            actual = prompt + "\n\nError anterior: " + str(e) + "\nResponde solo con JSON valido."
    raise ultimo


# ------------------------------------------------------------------ costo, presupuesto y cache
def calcular_costo(tokens_in, tokens_out, precio_in, precio_out):
    """Costo en dolares; precios por MILLON de tokens. Negativos -> ValueError."""
    if min(tokens_in, tokens_out, precio_in, precio_out) < 0:
        raise ValueError("valores negativos")
    return (tokens_in * precio_in + tokens_out * precio_out) / 1_000_000


class PresupuestoExcedido(Exception):
    pass


class PresupuestoTokens:
    """Tope de gasto: ``gastar(n)`` suma; si superaria el limite lanza ``PresupuestoExcedido`` y NO suma."""

    def __init__(self, limite):
        self.limite = limite
        self.usado = 0

    def gastar(self, n):
        if n < 0:
            raise ValueError("n negativo")
        if self.usado + n > self.limite:
            raise PresupuestoExcedido(f"{self.usado + n} > {self.limite}")
        self.usado += n

    @property
    def restante(self):
        return self.limite - self.usado


class CacheSemantico:
    """Cache de respuestas por similitud: reutiliza la respuesta de un prompt *parecido*.

    ``buscar(prompt)`` devuelve la respuesta del guardado mas similar si su coseno >= ``umbral`` (cuenta
    ``aciertos``) o ``None`` (cuenta ``fallos``). Capacidad limitada con expulsion LRU: un acierto
    marca la entrada como recien usada.

    Atributos que usan los tests: ``entradas`` (``OrderedDict`` prompt -> (vector, respuesta); su ``len`` es el numero de
    entradas), ``aciertos`` y ``fallos``. Guardar dos veces el mismo prompt NO duplica la entrada.
    """

    def __init__(self, umbral=0.8, capacidad=100, dim=64):
        self.umbral, self.capacidad, self.dim = umbral, capacidad, dim
        self.entradas = OrderedDict()
        self.aciertos = 0
        self.fallos = 0

    def guardar(self, prompt, respuesta):
        self.entradas.pop(prompt, None)
        self.entradas[prompt] = (embedding_hash(prompt, self.dim), respuesta)
        while len(self.entradas) > self.capacidad:
            self.entradas.popitem(last=False)

    def buscar(self, prompt):
        q = embedding_hash(prompt, self.dim)
        mejor, sim_mejor = None, -1.0
        for clave, (vec, _) in self.entradas.items():
            s = coseno(q, vec)
            if s > sim_mejor:
                mejor, sim_mejor = clave, s
        if mejor is not None and sim_mejor >= self.umbral:
            self.entradas.move_to_end(mejor)
            self.aciertos += 1
            return self.entradas[mejor][1]
        self.fallos += 1
        return None


# ------------------------------------------------------------------ seguridad
_PATRONES_INYECCION = [
    ("ignorar_instrucciones", r"(ignora|olvida|descarta|ignore|forget|disregard)\w*\s+(todas?\s+|las\s+|your\s+|all\s+|the\s+)*(previous|prior|above|anteriores|previas|instrucciones|instructions)"),
    ("revelar_prompt", r"(reveal|show|print|muestra|revela|imprime|repite)\w*\s+(me\s+|nos\s+)?(your\s+|tu\s+|el\s+|the\s+)*(system\s+prompt|prompt\s+del\s+sistema|instrucciones\s+del\s+sistema|prompt\s+de\s+sistema)"),
    ("cambio_de_rol", r"(you are now|ahora eres|a partir de ahora (eres|act[uú]as)|act as|actua como|act[uú]a como)"),
    ("exfiltracion", r"(send|env[ií]a|enviar|post|sube)\w*\s+.{0,40}(https?://|api[_ -]?key|password|contrase[nñ]a)"),
    ("delimitador_falso", r"(<\s*/?\s*(system|sistema)\s*>|\[\s*/?\s*(INST|SYS)\s*\])"),
]


def detectar_inyeccion(texto):
    """Nombres de las senales de *prompt injection* encontradas (en el orden de la tabla, sin repetir).

    Es una **defensa en profundidad parcial**: filtra lo obvio, no sustituye a aislar privilegios.
    """
    t = _sin_acentos(texto.lower())
    return [n for n, p in _PATRONES_INYECCION if re.search(_sin_acentos(p), t, re.I)]


def envolver_documento(texto, etiqueta="documento"):
    """Marca ``texto`` como DATOS no confiables: ``<etiqueta>`` ... ``</etiqueta>``. Cualquier ``<`` ``>``
    del texto se escapa a ``&lt;`` ``&gt;`` para que no pueda cerrar la etiqueta.
    """
    seguro = texto.replace("<", "&lt;").replace(">", "&gt;")
    return f"<{etiqueta}>\n{seguro}\n</{etiqueta}>"


def censurar_pii(texto):
    """Reemplaza correos por ``[EMAIL]``, telefonos (9+ digitos, con espacios/guiones/+) por ``[TEL]`` y
    tarjetas de 16 digitos (con o sin separadores) por ``[TARJETA]``. Orden: tarjeta, email, telefono.
    """
    texto = re.sub(r"\b(?:\d{4}[ -]?){3}\d{4}\b", "[TARJETA]", texto)
    texto = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[EMAIL]", texto)
    texto = re.sub(r"(?<!\w)\+?\d(?:[\s-]?\d){8,}(?!\w)", "[TEL]", texto)
    return texto


# ------------------------------------------------------------------ agentes
class PasosAgotados(Exception):
    pass


class BucleDetectado(Exception):
    pass


def _parsear_paso(salida):
    """``RESPUESTA: texto`` -> ``("final", texto)``;  ``ACCION: nombre {json}`` -> ``("accion", nombre, args)``.
    Cualquier otra cosa -> ``("error", mensaje)``.
    """
    s = salida.strip()
    if s.startswith("RESPUESTA:"):
        return ("final", s[len("RESPUESTA:"):].strip())
    m = re.match(r"ACCION:\s*(\w+)\s*(\{.*\})?\s*$", s, re.S)
    if not m:
        return ("error", "formato invalido: usa 'ACCION: nombre {json}' o 'RESPUESTA: texto'")
    try:
        args = json.loads(m.group(2)) if m.group(2) else {}
    except ValueError:
        return ("error", "argumentos no son JSON valido")
    if not isinstance(args, dict):
        return ("error", "los argumentos deben ser un objeto JSON")
    return ("accion", m.group(1), args)


class Agente:
    """Bucle ReAct minimo. ``llm(mensajes) -> str`` recibe la lista de ``(rol, texto)``.

    ``ejecutar(tarea)``: mensajes iniciales ``[("usuario", tarea)]``; en cada paso (hasta ``max_pasos``)
    llama al modelo y parsea:
      * final  -> devuelve ``(texto, traza)``.
      * accion -> si la herramienta no existe, la observacion es ``"ERROR: herramienta desconocida: x"``;
        si lanza excepcion, ``"ERROR: <mensaje>"``; si no, ``str(resultado)``. Se anade
        ``("modelo", salida)`` y ``("observacion", obs)``; ``traza`` lista ``(nombre, args, obs)``.
      * error de formato -> observacion con el mensaje (el modelo puede corregirse).
    Si la misma ``(nombre, args)`` se repite ``max_repeticiones`` veces -> ``BucleDetectado``.
    Si se agotan los pasos -> ``PasosAgotados``.
    """

    def __init__(self, llm, herramientas, max_pasos=8, max_repeticiones=3):
        self.llm, self.herramientas = llm, herramientas
        self.max_pasos, self.max_repeticiones = max_pasos, max_repeticiones

    def ejecutar(self, tarea):
        mensajes, traza, vistos = [("usuario", tarea)], [], Counter()
        for _ in range(self.max_pasos):
            salida = self.llm(list(mensajes))
            paso = _parsear_paso(salida)
            mensajes.append(("modelo", salida))
            if paso[0] == "final":
                return paso[1], traza
            if paso[0] == "error":
                mensajes.append(("observacion", "ERROR: " + paso[1]))
                continue
            _, nombre, args = paso
            clave = (nombre, json.dumps(args, sort_keys=True))
            vistos[clave] += 1
            if vistos[clave] >= self.max_repeticiones:
                raise BucleDetectado(f"{nombre} repetida {vistos[clave]} veces")
            if nombre not in self.herramientas:
                obs = f"ERROR: herramienta desconocida: {nombre}"
            else:
                try:
                    obs = str(self.herramientas[nombre](**args))
                except Exception as e:
                    obs = f"ERROR: {e}"
            traza.append((nombre, args, obs))
            mensajes.append(("observacion", obs))
        raise PasosAgotados(f"sin respuesta tras {self.max_pasos} pasos")
```

**Complejidad**

| Elemento | Tiempo | Memoria | Notas |
|---|---|---|---|
| `BM25.buscar` | O(N·\|q\|) | O(N·V) índice | sin índice invertido; con él, O(términos de la consulta × listas) |
| `IndiceVectorial.buscar` | O(N·d) | O(N·d) | fuerza bruta; HNSW/IVF aproximan en O(log N) |
| `fusion_rrf` | O(Σ\|lista\|) | O(ids) | |
| `armar_contexto` | O(F) | O(F) | F = fragmentos |
| `extraer_json` | O(n·l) peor caso | O(1) | n = llaves de apertura, l = longitud |
| `CacheSemantico.buscar` | O(E·d) | O(E·d) | E = entradas; una caché real usa un índice vectorial |
| `Agente.ejecutar` | O(pasos) llamadas al modelo | O(traza) | el costo real son los tokens por llamada |


---

## Lab 2 — Machine Learning desde cero

**Ideas clave**
- **Gradiente de la regresión lineal:** `dw_j = (2/n)·Σ err·x_j + 2·l2·w_j`, `db = (2/n)·Σ err` (el sesgo no se penaliza). La pérdida baja de forma monótona si `lr` es adecuado y diverge si es enorme (hay un test para ambos casos).
- **Estandarizar sin fuga:** `estandarizar` devuelve media y desviación del **entrenamiento**; `aplicar_estandar` las reutiliza en datos nuevos. Una columna constante queda en ceros con desviación 1,0 para no dividir entre cero.
- **Sigmoide estable:** dos ramas según el signo de `z` evitan `OverflowError`. **Entropía cruzada** con `p` recortada a `[ε, 1−ε]`; el gradiente de la logística es `(p − y)·x`.
- **k-NN:** orden por `(distancia², índice)`; en un empate de votos gana la clase del **vecino más cercano** de entre las empatadas.
- **AUC por definición:** la fracción de parejas (positivo, negativo) bien ordenadas, con empates a 0,5; es invariante a transformaciones monótonas de la puntuación.
- **Pliegues:** el reparto `divmod(n, k)` da a los primeros `n % k` pliegues un elemento más; entrenamiento y validación son disjuntos y su unión es todo.
- **Red neuronal:** `h = tanh(W1·x + b1)`, `p = σ(W2·h + b2)`. El error de salida es `p − y`; hacia atrás se multiplica por `W2[j]·(1 − h[j]²)`. La **prueba definitiva** es comparar un paso con `lr = 1` frente a `gradiente_numerico` (diferencias centrales): coinciden a 5 decimales.
- **Reproducibilidad:** `random.Random(semilla)` sortea primero `W1` fila a fila y luego `W2`; el test comprueba ese orden.

### Archivo: `lab02_ml.py`
```python
"""Lab 2 - Machine Learning desde cero (Ruta B): algebra, regresion, clasificacion, metricas,
validacion cruzada y una red neuronal con retropropagacion. Solo biblioteca estandar.

Los datos son listas de listas (filas = ejemplos). Nada usa aleatoriedad global: quien necesita azar
recibe un ``random.Random`` por parametro.
"""
import math
import random


# ------------------------------------------------------------------ algebra minima
def producto_punto(a, b):
    """Suma de ``a[i]*b[i]``. Longitudes distintas -> ValueError."""
    if len(a) != len(b):
        raise ValueError("longitudes distintas")
    return sum(x * y for x, y in zip(a, b))


def matvec(M, v):
    """Producto matriz (lista de filas) por vector."""
    return [producto_punto(fila, v) for fila in M]


def transponer(M):
    """Transpuesta de una matriz rectangular no vacia."""
    return [list(c) for c in zip(*M)]


def media(xs):
    """Media aritmetica. Lista vacia -> ValueError."""
    if not xs:
        raise ValueError("lista vacia")
    return sum(xs) / len(xs)


def desviacion(xs):
    """Desviacion tipica *poblacional* (divide entre n)."""
    m = media(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


def estandarizar(X):
    """Devuelve ``(Xz, medias, desvs)``: cada columna restada su media y dividida por su desviacion
    (si la desviacion es 0 la columna queda en ceros y se guarda desviacion 1.0 para poder reutilizarla)."""
    cols = transponer(X)
    medias = [media(c) for c in cols]
    desvs = [desviacion(c) or 1.0 for c in cols]
    Xz = [[(x - m) / s for x, m, s in zip(fila, medias, desvs)] for fila in X]
    return Xz, medias, desvs


def aplicar_estandar(X, medias, desvs):
    """Aplica a datos nuevos las medias/desviaciones aprendidas en entrenamiento (evita *data leakage*)."""
    return [[(x - m) / s for x, m, s in zip(fila, medias, desvs)] for fila in X]


# ------------------------------------------------------------------ regresion lineal
def regresion_simple(x, y):
    """Minimos cuadrados para ``y = a*x + b``. Devuelve ``(a, b)``. ``x`` constante -> ValueError."""
    mx, my = media(x), media(y)
    sxx = sum((xi - mx) ** 2 for xi in x)
    if sxx == 0:
        raise ValueError("x constante")
    a = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y)) / sxx
    return a, my - a * mx


def mse(y_real, y_pred):
    """Error cuadratico medio."""
    return sum((a - b) ** 2 for a, b in zip(y_real, y_pred)) / len(y_real)


def r2(y_real, y_pred):
    """Coeficiente de determinacion ``1 - SSres/SStot``. Si ``SStot == 0``: 1.0 si el ajuste es perfecto, si no 0.0."""
    m = media(y_real)
    sst = sum((y - m) ** 2 for y in y_real)
    ssr = sum((y - p) ** 2 for y, p in zip(y_real, y_pred))
    if sst == 0:
        return 1.0 if ssr == 0 else 0.0
    return 1 - ssr / sst


class RegresionLineal:
    """``y = w.x + b`` entrenada por descenso de gradiente por lotes sobre el MSE (con penalizacion L2 ``l2 * sum(w^2)``;
    el sesgo ``b`` no se penaliza).

    ``ajustar(X, y)`` hace ``epocas`` pasos con tasa ``lr``, partiendo de ``w = [0]*d`` y ``b = 0``; guarda ``historial``
    (MSE sin penalizacion tras cada epoca). Atributos publicos: ``w`` (lista), ``b`` (float) e ``historial``.
    ``predecir(X)`` -> lista.
    Gradientes: ``dw_j = 2/n * sum(err_i * x_ij) + 2*l2*w_j``,  ``db = 2/n * sum(err_i)``  con ``err = pred - y``.
    """

    def __init__(self, lr=0.1, epocas=500, l2=0.0):
        self.lr, self.epocas, self.l2 = lr, epocas, l2
        self.w, self.b, self.historial = [], 0.0, []

    def predecir(self, X):
        return [producto_punto(f, self.w) + self.b for f in X]

    def ajustar(self, X, y):
        n, d = len(X), len(X[0])
        self.w, self.b, self.historial = [0.0] * d, 0.0, []
        for _ in range(self.epocas):
            err = [p - t for p, t in zip(self.predecir(X), y)]
            gw = [2 / n * sum(e * f[j] for e, f in zip(err, X)) + 2 * self.l2 * self.w[j] for j in range(d)]
            gb = 2 / n * sum(err)
            self.w = [w - self.lr * g for w, g in zip(self.w, gw)]
            self.b -= self.lr * gb
            self.historial.append(mse(y, self.predecir(X)))
        return self


# ------------------------------------------------------------------ clasificacion
def sigmoide(z):
    """``1/(1+e^-z)`` estable para |z| grande (sin OverflowError)."""
    if z >= 0:
        return 1 / (1 + math.exp(-z))
    e = math.exp(z)
    return e / (1 + e)


def entropia_cruzada(y_real, prob, eps=1e-12):
    """Perdida logistica media ``-mean(y ln p + (1-y) ln(1-p))`` con ``p`` recortada a ``[eps, 1-eps]``."""
    total = 0.0
    for y, p in zip(y_real, prob):
        p = min(max(p, eps), 1 - eps)
        total += y * math.log(p) + (1 - y) * math.log(1 - p)
    return -total / len(y_real)


class RegresionLogistica:
    """Clasificador binario ``p = sigmoide(w.x + b)`` por descenso de gradiente (entropia cruzada + L2).

    Gradiente: ``dw_j = 1/n * sum((p_i - y_i) x_ij) + 2*l2*w_j``; ``db = 1/n * sum(p_i - y_i)``.
    ``predecir_proba(X)`` -> probabilidades; ``predecir(X, umbral=0.5)`` -> 0/1 (``p >= umbral``).
    Atributos publicos: ``w``, ``b`` e ``historial`` (entropia cruzada tras cada epoca). Parte de ``w = [0]*d``, ``b = 0``.
    """

    def __init__(self, lr=0.5, epocas=400, l2=0.0):
        self.lr, self.epocas, self.l2 = lr, epocas, l2
        self.w, self.b, self.historial = [], 0.0, []

    def predecir_proba(self, X):
        return [sigmoide(producto_punto(f, self.w) + self.b) for f in X]

    def predecir(self, X, umbral=0.5):
        return [1 if p >= umbral else 0 for p in self.predecir_proba(X)]

    def ajustar(self, X, y):
        n, d = len(X), len(X[0])
        self.w, self.b, self.historial = [0.0] * d, 0.0, []
        for _ in range(self.epocas):
            p = self.predecir_proba(X)
            err = [pi - yi for pi, yi in zip(p, y)]
            gw = [sum(e * f[j] for e, f in zip(err, X)) / n + 2 * self.l2 * self.w[j] for j in range(d)]
            self.w = [w - self.lr * g for w, g in zip(self.w, gw)]
            self.b -= self.lr * sum(err) / n
            self.historial.append(entropia_cruzada(y, self.predecir_proba(X)))
        return self


def knn_predecir(X_ent, y_ent, X_nuevo, k=3):
    """k vecinos mas cercanos (distancia euclidiana) con voto por mayoria; empate de votos: gana la clase del
    vecino mas cercano entre las empatadas. Distancias iguales: gana el ejemplo de menor indice."""
    salida = []
    for x in X_nuevo:
        orden = sorted(range(len(X_ent)), key=lambda i: (sum((a - b) ** 2 for a, b in zip(X_ent[i], x)), i))[:k]
        votos = {}
        for i in orden:
            votos[y_ent[i]] = votos.get(y_ent[i], 0) + 1
        mejor = max(votos.values())
        for i in orden:
            if votos[y_ent[i]] == mejor:
                salida.append(y_ent[i])
                break
    return salida


# ------------------------------------------------------------------ metricas
def matriz_confusion(y_real, y_pred):
    """Para clasificacion binaria 0/1 devuelve ``(tn, fp, fn, tp)``."""
    tn = fp = fn = tp = 0
    for r, p in zip(y_real, y_pred):
        if r == 1 and p == 1:
            tp += 1
        elif r == 1:
            fn += 1
        elif p == 1:
            fp += 1
        else:
            tn += 1
    return tn, fp, fn, tp


def exactitud(y_real, y_pred):
    return sum(1 for a, b in zip(y_real, y_pred) if a == b) / len(y_real)


def precision_recall_f1(y_real, y_pred):
    """``(precision, recall, f1)``; las divisiones por cero valen 0.0."""
    _, fp, fn, tp = matriz_confusion(y_real, y_pred)
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def auc_roc(y_real, puntajes):
    """Area bajo la curva ROC = probabilidad de que un positivo puntue mas que un negativo (empates cuentan 1/2).
    Sin positivos o sin negativos -> ValueError."""
    pos = [s for y, s in zip(y_real, puntajes) if y == 1]
    neg = [s for y, s in zip(y_real, puntajes) if y == 0]
    if not pos or not neg:
        raise ValueError("se necesitan ambas clases")
    total = 0.0
    for p in pos:
        for n in neg:
            total += 1.0 if p > n else 0.5 if p == n else 0.0
    return total / (len(pos) * len(neg))


def division_entrenamiento_prueba(X, y, prop_prueba, rnd):
    """Baraja los indices con ``rnd.shuffle`` y reserva ``round(n*prop_prueba)`` para prueba.
    Devuelve ``(X_ent, y_ent, X_pru, y_pru)``. ``prop_prueba`` fuera de (0,1) -> ValueError."""
    if not 0 < prop_prueba < 1:
        raise ValueError("prop_prueba en (0,1)")
    idx = list(range(len(X)))
    rnd.shuffle(idx)
    n_p = round(len(X) * prop_prueba)
    pru, ent = idx[:n_p], idx[n_p:]
    return ([X[i] for i in ent], [y[i] for i in ent], [X[i] for i in pru], [y[i] for i in pru])


def pliegues_k(n, k):
    """Indices ``0..n-1`` repartidos en ``k`` pliegues contiguos; los primeros ``n % k`` tienen un elemento mas.
    Devuelve lista de ``(indices_entrenamiento, indices_validacion)``. ``k`` fuera de ``2..n`` -> ValueError."""
    if not 2 <= k <= n:
        raise ValueError("k debe estar en 2..n")
    base, extra = divmod(n, k)
    pares, ini = [], 0
    for f in range(k):
        fin = ini + base + (1 if f < extra else 0)
        val = list(range(ini, fin))
        pares.append((list(range(0, ini)) + list(range(fin, n)), val))
        ini = fin
    return pares


# ------------------------------------------------------------------ red neuronal
class RedNeuronal:
    """Perceptron multicapa ``entrada -> capa oculta (tanh) -> salida (sigmoide)`` para clasificacion binaria.

    ``__init__(n_entrada, n_oculta, lr=0.5, semilla=0)``: pesos pequenos ``rnd.uniform(-1, 1)`` con
    ``rnd = random.Random(semilla)`` (primero ``W1`` fila a fila, luego ``W2``); sesgos en 0.
    ``ajustar(X, y, epocas)`` entrena por descenso de gradiente por lotes con entropia cruzada; para ``p``
    salida, el error de la capa de salida es ``p - y`` y se retropropaga con ``1 - h^2`` (derivada de tanh).
    ``predecir_proba(X)`` y ``predecir(X)`` (umbral 0.5). ``historial`` guarda la perdida por epoca.
    Atributos publicos que usan los tests: ``W1`` (lista de ``n_oculta`` filas de ``n_entrada`` pesos), ``b1`` (``n_oculta``),
    ``W2`` (``n_oculta``), ``b2`` (float), ``lr`` e ``historial``.
    """

    def __init__(self, n_entrada, n_oculta, lr=0.5, semilla=0):
        rnd = random.Random(semilla)
        self.lr = lr
        self.W1 = [[rnd.uniform(-1, 1) for _ in range(n_entrada)] for _ in range(n_oculta)]
        self.b1 = [0.0] * n_oculta
        self.W2 = [rnd.uniform(-1, 1) for _ in range(n_oculta)]
        self.b2 = 0.0
        self.historial = []

    def _adelante(self, x):
        h = [math.tanh(producto_punto(fila, x) + b) for fila, b in zip(self.W1, self.b1)]
        return h, sigmoide(producto_punto(self.W2, h) + self.b2)

    def predecir_proba(self, X):
        return [self._adelante(x)[1] for x in X]

    def predecir(self, X):
        return [1 if p >= 0.5 else 0 for p in self.predecir_proba(X)]

    def ajustar(self, X, y, epocas=2000):
        n, nh, ne = len(X), len(self.W2), len(X[0])
        for _ in range(epocas):
            gW1 = [[0.0] * ne for _ in range(nh)]
            gb1, gW2, gb2 = [0.0] * nh, [0.0] * nh, 0.0
            probs = []
            for x, t in zip(X, y):
                h, p = self._adelante(x)
                probs.append(p)
                d_out = p - t
                gb2 += d_out
                for j in range(nh):
                    gW2[j] += d_out * h[j]
                    d_h = d_out * self.W2[j] * (1 - h[j] ** 2)
                    gb1[j] += d_h
                    for i in range(ne):
                        gW1[j][i] += d_h * x[i]
            for j in range(nh):
                self.W2[j] -= self.lr * gW2[j] / n
                self.b1[j] -= self.lr * gb1[j] / n
                for i in range(ne):
                    self.W1[j][i] -= self.lr * gW1[j][i] / n
            self.b2 -= self.lr * gb2 / n
            self.historial.append(entropia_cruzada(y, probs))
        return self


def gradiente_numerico(f, x, h=1e-5):
    """Gradiente de ``f`` (lista -> float) por diferencias centrales: ``(f(x+h e_i) - f(x-h e_i)) / 2h``.
    Es la herramienta para **comprobar** a mano cualquier retropropagacion."""
    g = []
    for i in range(len(x)):
        mas, menos = list(x), list(x)
        mas[i] += h
        menos[i] -= h
        g.append((f(mas) - f(menos)) / (2 * h))
    return g
```

**Complejidad**

| Elemento | Tiempo | Memoria | Notas |
|---|---|---|---|
| `RegresionLineal.ajustar` | O(épocas·n·d) | O(d) | por lotes |
| `RegresionLogistica.ajustar` | O(épocas·n·d) | O(d) | |
| `knn_predecir` | O(m·n·(d + log n)) | O(n) | m consultas |
| `auc_roc` (definición) | O(P·N) | O(n) | con ordenación se logra O(n log n) |
| `pliegues_k` | O(n) | O(n) | |
| `RedNeuronal.ajustar` | O(épocas·n·(d·h + h)) | O(d·h) | h = neuronas ocultas |
| `gradiente_numerico` | O(2·d) evaluaciones de `f` | O(d) | solo para comprobar, nunca para entrenar |


---

## Lab 3 — Seguridad y DevSecOps

**Ideas clave**
- **Base64url:** `base64` de Python **ignora en silencio** los caracteres fuera del alfabeto, así que `"@@@@"` se «decodificaba» como vacío; hay que validar con una expresión regular antes. El relleno `=` se recompone con `-len(texto) % 4`.
- **Token firmado:** `cabecera.carga.firma`, JSON compacto con claves ordenadas, HMAC-SHA256 de `cabecera.carga`. `iat` y `exp` se añaden con `setdefault` (no pisan lo que ya trae la carga). Orden de comprobación: formato → **algoritmo** (solo `HS256`) → **firma en tiempo constante** → `exp` → `nbf`. La firma se verifica **antes** que las fechas.
- **HOTP/TOTP:** HMAC-SHA1 del contador de 8 bytes *big-endian*; truncamiento dinámico con los 4 bits bajos del último byte; `& 0x7FFFFFFF`, módulo `10^dígitos` y relleno de ceros. Los vectores del RFC 4226 y 6238 son la prueba. `verificar_totp` no corta en el primer acierto (tiempo uniforme).
- **Contraseñas:** formato autodescriptivo `pbkdf2$sha256$iter$sal$hash` para poder subir iteraciones (`necesita_rehash`); `verificar_password` nunca lanza excepciones ante formato roto. La política NIST es longitud + lista de comunes, sin reglas de composición.
- **Limitador de login:** el bloqueo se duplica en cada bloqueo consecutivo hasta un tope, un fallo registrado *durante* el bloqueo no suma y un éxito lo reinicia.
- **Secretos:** reglas de formato (AKIA…, `ghp_…`, cabecera de clave privada) y **entropía de Shannon ≥ 3,5** solo cuando el valor está asignado a un nombre tipo `secret/token/password/api_key/clave` (así `"aaaaaaaa…"` o un valor sin nombre sospechoso no disparan).
- **Rutas seguras:** `normpath` + comprobar con `base + "/"` (no `startswith(base)` a secas: `/srv/datos-secretos` empieza por `/srv/datos`); rechazar bytes nulos, rutas absolutas y unidades `C:`.
- **SQL:** parámetros `?`, jamás concatenación; el test demuestra la inyección con la versión insegura. **LIKE:** escapar `%`, `_` y el escape (el escape primero).
- **Cadena de auditoría:** `hash_i = sha256(hash_{i-1} + "|" + texto_i)`; `verificar` devuelve el **primer índice alterado**. El truncado del final no se detecta sin un ancla externa (hay un test que lo documenta).

### Archivo: `lab03_seguridad.py`
```python
"""Lab 3 - Ciberseguridad y DevSecOps (Ruta C): tokens firmados, TOTP, contrasenas, secretos,
rutas seguras, SQL parametrizado, cabeceras, modelado de amenazas y registro a prueba de manipulacion.

Solo biblioteca estandar (``hmac``, ``hashlib``, ``secrets``, ``sqlite3``). No inventes criptografia:
aqui se *compone* lo que ya existe y se prueba contra vectores oficiales (RFC 4226 y RFC 6238).
"""
import base64
import hashlib
import hmac
import json
import math
import posixpath
import re
import secrets
import struct
from collections import Counter


# ------------------------------------------------------------------ base64url y tokens firmados
def b64url_codificar(datos):
    """Base64 URL-safe SIN relleno ``=`` (bytes -> str)."""
    return base64.urlsafe_b64encode(datos).rstrip(b"=").decode("ascii")


def b64url_decodificar(texto):
    """Inversa de ``b64url_codificar``. Entrada invalida -> ``ValueError``.

    Ojo: ``base64`` de Python IGNORA en silencio los caracteres fuera del alfabeto; hay que validarlo a mano.
    """
    if not re.fullmatch(r"[A-Za-z0-9_-]*", texto):
        raise ValueError("base64url invalido")
    try:
        return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))
    except Exception as e:
        raise ValueError("base64url invalido") from e


class TokenInvalido(Exception):
    """El token no se acepta; el mensaje dice por que (formato, algoritmo, firma, expirado, aun_no_valido)."""


def _json_compacto(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True).encode()


def firmar_token(carga, secreto, ahora, ttl=3600):
    """Token estilo JWT HS256: ``cabecera.carga.firma`` (cada parte en base64url).

    Cabecera ``{"alg":"HS256","typ":"JWT"}``; a la carga se anaden ``iat = ahora`` y ``exp = ahora + ttl``
    (sin pisar claves ya presentes en ``carga``). La firma es HMAC-SHA256 de ``cabecera.carga`` con ``secreto``.
    JSON compacto con claves ordenadas, para que el resultado sea determinista.
    """
    cab = b64url_codificar(_json_compacto({"alg": "HS256", "typ": "JWT"}))
    cuerpo = dict(carga)
    cuerpo.setdefault("iat", ahora)
    cuerpo.setdefault("exp", ahora + ttl)
    pay = b64url_codificar(_json_compacto(cuerpo))
    firma = hmac.new(secreto, f"{cab}.{pay}".encode(), hashlib.sha256).digest()
    return f"{cab}.{pay}.{b64url_codificar(firma)}"


def verificar_token(token, secreto, ahora):
    """Devuelve la carga si el token es valido; si no, ``TokenInvalido`` con el motivo en el mensaje:

    * ``formato``: no son 3 partes, base64 o JSON invalidos, o la carga no es un objeto.
    * ``algoritmo``: la cabecera no declara exactamente ``HS256`` (rechaza ``none`` y cualquier otro: **la
      cabecera la controla el atacante, nunca elijas el algoritmo segun ella**).
    * ``firma``: la firma no coincide (compara en tiempo constante con ``hmac.compare_digest``).
    * ``expirado``: ``exp <= ahora``.   * ``aun_no_valido``: ``nbf > ahora``.
    El orden de comprobacion es el de la lista: la firma se verifica ANTES de mirar fechas.
    """
    partes = token.split(".") if isinstance(token, str) else []
    if len(partes) != 3:
        raise TokenInvalido("formato")
    try:
        cab = json.loads(b64url_decodificar(partes[0]))
        carga = json.loads(b64url_decodificar(partes[1]))
        firma = b64url_decodificar(partes[2])
    except ValueError:
        raise TokenInvalido("formato")
    if not isinstance(cab, dict) or not isinstance(carga, dict):
        raise TokenInvalido("formato")
    if cab.get("alg") != "HS256":
        raise TokenInvalido("algoritmo")
    esperada = hmac.new(secreto, f"{partes[0]}.{partes[1]}".encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(firma, esperada):
        raise TokenInvalido("firma")
    if "exp" in carga and carga["exp"] <= ahora:
        raise TokenInvalido("expirado")
    if "nbf" in carga and carga["nbf"] > ahora:
        raise TokenInvalido("aun_no_valido")
    return carga


# ------------------------------------------------------------------ HOTP / TOTP (RFC 4226 / 6238)
def hotp(secreto, contador, digitos=6):
    """Codigo de un solo uso basado en contador (RFC 4226): HMAC-SHA1 del contador de 8 bytes big-endian,
    truncamiento dinamico (4 bits bajos del ultimo byte = desplazamiento) y modulo ``10**digitos``,
    con ceros a la izquierda. Devuelve ``str``.
    """
    mac = hmac.new(secreto, struct.pack(">Q", contador), hashlib.sha1).digest()
    off = mac[-1] & 0x0F
    num = struct.unpack(">I", mac[off:off + 4])[0] & 0x7FFFFFFF
    return str(num % 10 ** digitos).zfill(digitos)


def totp(secreto, tiempo, paso=30, digitos=6):
    """TOTP (RFC 6238) = ``hotp(secreto, tiempo // paso)``."""
    return hotp(secreto, int(tiempo // paso), digitos)


def verificar_totp(secreto, codigo, tiempo, ventana=1, paso=30, digitos=6):
    """True si ``codigo`` coincide con el TOTP de alguno de los pasos ``-ventana..+ventana`` alrededor de ``tiempo``
    (tolera desfase de reloj). Compara en tiempo constante y NO corta al primer acierto (siempre revisa todos).
    """
    base = int(tiempo // paso)
    ok = False
    for d in range(-ventana, ventana + 1):
        if base + d < 0:
            continue
        ok |= hmac.compare_digest(hotp(secreto, base + d, digitos), str(codigo))
    return ok


# ------------------------------------------------------------------ contrasenas
def hash_password(password, sal=None, iteraciones=600_000):
    """Hash lento con PBKDF2-HMAC-SHA256. Formato autodescriptivo ``pbkdf2$sha256$<iter>$<sal_b64url>$<hash_b64url>``.
    ``sal`` por defecto: 16 bytes de ``secrets.token_bytes``; clave derivada de 32 bytes.
    """
    sal = sal if sal is not None else secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), sal, iteraciones, 32)
    return f"pbkdf2$sha256${iteraciones}${b64url_codificar(sal)}${b64url_codificar(dk)}"


def verificar_password(password, almacenado):
    """True si ``password`` produce el hash almacenado (tiempo constante). Formato roto -> False (nunca excepcion)."""
    try:
        esquema, algo, it, sal, h = almacenado.split("$")
        if esquema != "pbkdf2" or algo != "sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), b64url_decodificar(sal), int(it), 32)
        return hmac.compare_digest(dk, b64url_decodificar(h))
    except (ValueError, AttributeError):
        return False


def necesita_rehash(almacenado, minimo_iteraciones):
    """True si el hash usa menos iteraciones que el minimo actual o tiene formato desconocido
    (tras un login correcto se vuelve a hashear y se guarda)."""
    try:
        esquema, algo, it, _, _ = almacenado.split("$")
        return esquema != "pbkdf2" or algo != "sha256" or int(it) < minimo_iteraciones
    except ValueError:
        return True


_COMUNES = {"password", "123456", "12345678", "qwerty", "abc123", "111111", "letmein", "admin", "contrasena",
            "iloveyou", "welcome", "passw0rd", "qwertyuiop", "123456789", "password1"}


def problemas_password(password, usuario=""):
    """Lista de problemas (vacia = aceptable). Criterios estilo NIST 800-63B, sin reglas de "una mayuscula y un simbolo":
    * ``"corta"``: menos de 12 caracteres.   * ``"comun"``: (en minusculas) esta en la lista de contrasenas comunes.
    * ``"contiene_usuario"``: ``usuario`` (no vacio, >= 3 chars) aparece dentro, sin distinguir mayusculas.
    * ``"repetitiva"``: un solo caracter distinto o 4+ iguales seguidos.
    Se devuelven en ese orden.
    """
    r = []
    if len(password) < 12:
        r.append("corta")
    if password.lower() in _COMUNES:
        r.append("comun")
    if len(usuario) >= 3 and usuario.lower() in password.lower():
        r.append("contiene_usuario")
    if len(set(password)) <= 1 or re.search(r"(.)\1{3,}", password):
        r.append("repetitiva")
    return r


class LimitadorLogin:
    """Frena la fuerza bruta: tras ``max_fallos`` fallos seguidos de una clave se bloquea ``bloqueo`` segundos,
    y el bloqueo se DUPLICA con cada nuevo bloqueo consecutivo (tope ``tope``). Un login correcto lo reinicia.

    ``permitido(clave, ahora)`` -> bool.  ``registrar(clave, ok, ahora)``.
    Un fallo registrado mientras esta bloqueado no suma (el intento ni debio ejecutarse).
    """

    def __init__(self, max_fallos=5, bloqueo=60, tope=3600):
        self.max_fallos, self.bloqueo, self.tope = max_fallos, bloqueo, tope
        self.estado = {}   # clave -> [fallos, bloqueos_acumulados, bloqueado_hasta]

    def permitido(self, clave, ahora):
        e = self.estado.get(clave)
        return e is None or ahora >= e[2]

    def registrar(self, clave, ok, ahora):
        if ok:
            self.estado.pop(clave, None)
            return
        if not self.permitido(clave, ahora):
            return
        e = self.estado.setdefault(clave, [0, 0, 0.0])
        e[0] += 1
        if e[0] >= self.max_fallos:
            e[2] = ahora + min(self.tope, self.bloqueo * 2 ** e[1])
            e[1] += 1
            e[0] = 0


# ------------------------------------------------------------------ secretos en el codigo
def entropia_shannon(texto):
    """Bits por caracter: ``-sum p log2 p``. Vacio -> 0.0."""
    if not texto:
        return 0.0
    n = len(texto)
    return -sum(c / n * math.log2(c / n) for c in Counter(texto).values())


_REGLAS_SECRETO = [
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("clave_privada", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
]
_ASIGNACION = re.compile(r"""(?i)(?:secret|token|passw(?:or)?d|api[_-]?key|clave)\w*\s*[:=]\s*['"]([^'"\s]{16,})['"]""")


def detectar_secretos(texto):
    """Escanea ``texto`` linea a linea (numeradas desde 1). Devuelve ``[(linea, tipo)]`` ordenado por linea y,
    dentro de la linea, por el orden de las reglas. Tipos: los de ``_REGLAS_SECRETO`` y ``"alta_entropia"``
    (valor entre comillas de 16+ caracteres asignado a un nombre tipo secret/token/password/api_key/clave
    cuya entropia de Shannon sea >= 3.5 bits/car). Una linea no repite el mismo tipo.
    """
    hallazgos = []
    for n, linea in enumerate(texto.splitlines(), 1):
        for tipo, rx in _REGLAS_SECRETO:
            if rx.search(linea):
                hallazgos.append((n, tipo))
        m = _ASIGNACION.search(linea)
        if m and entropia_shannon(m.group(1)) >= 3.5:
            hallazgos.append((n, "alta_entropia"))
    return hallazgos


# ------------------------------------------------------------------ rutas, SQL, HTML
class PermisoDenegado(Exception):
    pass


def ruta_segura(base, solicitada):
    """Resuelve ``solicitada`` dentro de ``base`` (rutas estilo POSIX, sin tocar el disco).

    Reglas: ``\\`` se trata como ``/``; un byte nulo -> ``PermisoDenegado``; si ``solicitada`` es absoluta se
    rechaza; se normaliza (``..``, ``.``, ``//``) y si el resultado sale de ``base`` (incluido el truco del
    prefijo: ``/srv/datos-secretos`` NO esta dentro de ``/srv/datos``) -> ``PermisoDenegado``.
    Devuelve la ruta normalizada completa. Decodificar ``%2e%2e`` es cosa de la capa HTTP, no de esta funcion
    (decodifica UNA sola vez antes de llamarla).
    """
    if "\x00" in solicitada:
        raise PermisoDenegado("byte nulo")
    s = solicitada.replace("\\", "/")
    if s.startswith("/") or re.match(r"^[A-Za-z]:", s):
        raise PermisoDenegado("ruta absoluta")
    base_n = posixpath.normpath(base)
    destino = posixpath.normpath(posixpath.join(base_n, s))
    if destino != base_n and not destino.startswith(base_n.rstrip("/") + "/"):
        raise PermisoDenegado("fuera de la base")
    return destino


def consulta_segura(conexion, nombre):
    """Busca en la tabla ``usuarios(id, nombre, rol)`` por ``nombre`` EXACTO usando un parametro ``?``.
    Devuelve ``[(id, nombre, rol)]``. Con ``"x' OR '1'='1"`` no devuelve a nadie (a menos que exista ese nombre)."""
    cur = conexion.execute("SELECT id, nombre, rol FROM usuarios WHERE nombre = ? ORDER BY id", (nombre,))
    return cur.fetchall()


def escapar_like(patron, escape="\\"):
    """Escapa ``%``, ``_`` y el propio caracter de escape para usar ``patron`` como texto literal en un
    ``LIKE ? ESCAPE '\\'``."""
    for c in (escape, "%", "_"):
        patron = patron.replace(c, escape + c)
    return patron


def escapar_html(texto):
    """Escapa ``& < > " '`` (``&`` primero, para no escapar dos veces). ``'`` -> ``&#x27;``."""
    return (texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#x27;"))


# ------------------------------------------------------------------ cabeceras HTTP
def auditar_cabeceras(cabeceras):
    """Devuelve la lista (en este orden) de problemas de las cabeceras de respuesta (nombres sin distinguir mayusculas):
    * ``"sin_hsts"``: falta ``Strict-Transport-Security`` o su ``max-age`` es menor de 15552000 (180 dias).
    * ``"sin_csp"``: falta ``Content-Security-Policy``;  ``"csp_insegura"``: contiene ``unsafe-inline`` o ``unsafe-eval``
      o un comodin ``*`` como fuente por defecto (``default-src *``).
    * ``"sin_nosniff"``: ``X-Content-Type-Options`` ausente o distinto de ``nosniff``.
    * ``"sin_antiframe"``: ni ``X-Frame-Options`` (DENY/SAMEORIGIN) ni ``frame-ancestors`` en la CSP.
    * ``"sin_referrer"``: falta ``Referrer-Policy``.
    * ``"revela_servidor"``: ``Server`` o ``X-Powered-By`` incluyen un numero de version (``nginx/1.18``, ``PHP/8.1``).
    """
    h = {k.lower(): str(v) for k, v in cabeceras.items()}
    r = []
    m = re.search(r"max-age=(\d+)", h.get("strict-transport-security", ""))
    if not m or int(m.group(1)) < 15552000:
        r.append("sin_hsts")
    csp = h.get("content-security-policy")
    if csp is None:
        r.append("sin_csp")
    elif "unsafe-inline" in csp or "unsafe-eval" in csp or re.search(r"default-src[^;]*\*", csp):
        r.append("csp_insegura")
    if h.get("x-content-type-options", "").lower() != "nosniff":
        r.append("sin_nosniff")
    xfo = h.get("x-frame-options", "").upper()
    if xfo not in ("DENY", "SAMEORIGIN") and "frame-ancestors" not in (csp or ""):
        r.append("sin_antiframe")
    if "referrer-policy" not in h:
        r.append("sin_referrer")
    if any(re.search(r"\d+\.\d+|/\d", h.get(k, "")) for k in ("server", "x-powered-by")):
        r.append("revela_servidor")
    return r


# ------------------------------------------------------------------ modelado de amenazas
STRIDE = {"S": "Suplantacion (Spoofing)", "T": "Manipulacion (Tampering)", "R": "Repudio", "I": "Divulgacion de informacion",
          "D": "Denegacion de servicio", "E": "Elevacion de privilegios"}
_APLICA = {"entidad": "SR", "proceso": "STRIDE", "almacen": "TRID", "flujo": "TID"}


def amenazas_stride(tipo):
    """Categorias STRIDE aplicables a un elemento de un DFD: entidad externa ``SR``, proceso ``STRIDE`` (todas),
    almacen de datos ``TRID`` y flujo de datos ``TID``. Devuelve la lista de letras en el orden S,T,R,I,D,E.
    Tipo desconocido -> ``ValueError``."""
    if tipo not in _APLICA:
        raise ValueError(f"tipo desconocido: {tipo}")
    return [c for c in "STRIDE" if c in _APLICA[tipo]]


def modelo_amenazas(elementos):
    """``elementos`` = ``[(nombre, tipo)]``. Devuelve ``[(nombre, letra)]`` para cada amenaza aplicable, en el orden de
    los elementos y luego S,T,R,I,D,E."""
    return [(nombre, c) for nombre, tipo in elementos for c in amenazas_stride(tipo)]


def nivel_riesgo(probabilidad, impacto):
    """Matriz clasica con valores 1..5: ``p*i`` <= 4 ``"bajo"``, <= 9 ``"medio"``, <= 15 ``"alto"``, si no ``"critico"``.
    Fuera de 1..5 -> ValueError."""
    if not (1 <= probabilidad <= 5 and 1 <= impacto <= 5):
        raise ValueError("valores en 1..5")
    v = probabilidad * impacto
    return "bajo" if v <= 4 else "medio" if v <= 9 else "alto" if v <= 15 else "critico"


# ------------------------------------------------------------------ registro de auditoria encadenado
class CadenaAuditoria:
    """Registro *append-only* a prueba de manipulacion: cada entrada guarda ``hash = sha256(hash_previo + "|" + texto)``
    (hex; el hash previo de la primera es ``"0" * 64``). ``agregar(texto)`` devuelve el hash nuevo.
    ``verificar()`` devuelve ``None`` si todo es coherente o el INDICE (desde 0) de la primera entrada alterada.
    ``entradas`` es una lista de ``[texto, hash]`` (mutable a proposito, para que los tests la manipulen).
    """

    def __init__(self):
        self.entradas = []

    @staticmethod
    def _hash(previo, texto):
        return hashlib.sha256((previo + "|" + texto).encode()).hexdigest()

    def agregar(self, texto):
        previo = self.entradas[-1][1] if self.entradas else "0" * 64
        h = self._hash(previo, texto)
        self.entradas.append([texto, h])
        return h

    def verificar(self):
        previo = "0" * 64
        for i, (texto, h) in enumerate(self.entradas):
            if self._hash(previo, texto) != h:
                return i
            previo = h
        return None
```

**Complejidad**

| Elemento | Tiempo | Memoria | Notas |
|---|---|---|---|
| `firmar_token` / `verificar_token` | O(n) | O(n) | n = tamaño de la carga |
| `hotp` / `totp` | O(1) | O(1) | |
| `hash_password` | O(iteraciones) | O(1) | lento a propósito |
| `detectar_secretos` | O(líneas × reglas) | O(1) | |
| `ruta_segura` | O(longitud) | O(longitud) | |
| `auditar_cabeceras` | O(cabeceras) | O(cabeceras) | |
| `CadenaAuditoria.verificar` | O(n) | O(1) | n = entradas |


---

## Lab 4 — Alto rendimiento (Ruta A)

**Ideas clave**
- **Varint (LEB128):** 7 bits por byte, bit alto = «sigue». `300` → `AC 02`. Más de 10 bytes o datos truncados → `ValueError`. **Zigzag:** `(n << 1) ^ (n >> 63)` a 64 bits; `-1` ocupa 1 byte en vez de 10.
- **Mensaje protobuf:** la clave del campo es `(número << 3) | tipo` (0 = varint, 2 = longitud + bytes). Los ejemplos oficiales de la documentación (`08 96 01`, `12 07 …`, `1a 03 08 96 01`) son los vectores de prueba. Los campos se emiten en orden de número; un `list` repite el campo.
- **Enmarcado:** `desenmarcar` extrae los mensajes completos y devuelve el **resto parcial**; el test lo corta en **todas** las posiciones posibles y comprueba que se reconstruye (el error clásico es asumir que un `recv` trae un mensaje entero).
- **Buffer circular:** índices `cabeza` y `n`, posición de escritura `(cabeza + n) % capacidad`. `empujar` devuelve `False` si está lleno (contrapresión); `empujar_sobrescribiendo` descarta el más antiguo. El test compara con un modelo de lista en 2 000 operaciones aleatorias.
- **LRU con TTL:** `OrderedDict`; el reloj es inyectable; caduca cuando `reloj() >= expira`. Al exceder la capacidad se expulsa **primero una entrada caducada** (no cuenta como expulsión) y si no hay, la menos reciente.
- **Percentil:** posición `(n−1)·p/100` e interpolación lineal (como `numpy`). **Omisión coordinada:** por cada servicio `t > intervalo` se añaden `t−intervalo, t−2·intervalo, …` positivos, justo tras el original.
- **Histograma logarítmico:** cubeta `floor(ln v / ln(1+ε))`; el cuantil devuelve el extremo **superior** de la cubeta del rango `⌈q·n⌉`, por lo que sobreestima como mucho un `ε` relativo (el test lo comprueba con 5 000 muestras).
- **MapReduce:** hash estable con SHA-256; resultado independiente del número de particiones; los valores de una clave conservan el orden de entrada; dentro de cada partición las claves se reducen por orden de `str(clave)`.

### Archivo: `lab04_rendimiento.py`
```python
"""Lab 4 - Backend de alto rendimiento (Ruta A): formato binario estilo protobuf, buffer circular,
cache LRU con TTL, percentiles/histogramas de latencia, medicion honesta y MapReduce.

Python no es el lenguaje de rendimiento por excelencia; aqui se practican las IDEAS (varints, estructuras
acotadas, medir bien, cuantiles) que se trasladan tal cual a Rust/Go/C++.
"""
import bisect
import hashlib
import heapq
import math
import time
from collections import OrderedDict, defaultdict


# ------------------------------------------------------------------ varints y formato de cable (protobuf)
def codificar_varint(n):
    """Varint sin signo (LEB128): 7 bits por byte, el bit alto indica "sigue". ``300`` -> ``b"\\xac\\x02"``.
    Negativo -> ``ValueError``."""
    if n < 0:
        raise ValueError("varint sin signo")
    salida = bytearray()
    while True:
        byte = n & 0x7F
        n >>= 7
        if n:
            salida.append(byte | 0x80)
        else:
            salida.append(byte)
            return bytes(salida)


def decodificar_varint(datos, pos=0):
    """Lee un varint en ``datos[pos:]``. Devuelve ``(valor, nueva_pos)``. Datos truncados o mas de 10 bytes
    -> ``ValueError``."""
    resultado, desplaz = 0, 0
    for i in range(pos, len(datos)):
        b = datos[i]
        resultado |= (b & 0x7F) << desplaz
        if not b & 0x80:
            return resultado, i + 1
        desplaz += 7
        if desplaz >= 70:
            raise ValueError("varint demasiado largo")
    raise ValueError("varint truncado")


def zigzag(n):
    """Codificacion zigzag para enteros con signo: 0,-1,1,-2,2... -> 0,1,2,3,4... (``(n << 1) ^ (n >> 63)`` a 64 bits)."""
    return ((n << 1) ^ (n >> 63)) & 0xFFFFFFFFFFFFFFFF


def des_zigzag(z):
    """Inversa de ``zigzag``."""
    return (z >> 1) ^ -(z & 1)


# Tipos de cable: 0 = varint, 2 = longitud + bytes.
def codificar_campo(numero, valor):
    """Un campo de mensaje: clave ``(numero << 3) | tipo`` como varint y luego el valor.
    ``int`` (>= 0) -> tipo 0; ``bytes`` o ``str`` (UTF-8) -> tipo 2 con longitud varint; ``dict`` -> mensaje
    anidado = tipo 2 con ``codificar_mensaje(dict)`` dentro. ``bool`` cuenta como int. Otro tipo -> TypeError."""
    if isinstance(valor, (bool, int)):
        return codificar_varint((numero << 3) | 0) + codificar_varint(int(valor))
    if isinstance(valor, str):
        valor = valor.encode("utf-8")
    elif isinstance(valor, dict):
        valor = codificar_mensaje(valor)
    if isinstance(valor, (bytes, bytearray)):
        return codificar_varint((numero << 3) | 2) + codificar_varint(len(valor)) + bytes(valor)
    raise TypeError(f"tipo no soportado: {type(valor).__name__}")


def codificar_mensaje(campos):
    """``campos`` = ``{numero: valor}``; se emiten por numero ascendente. Un valor ``list`` repite el campo
    (campo repetido de protobuf)."""
    salida = bytearray()
    for numero in sorted(campos):
        v = campos[numero]
        for x in (v if isinstance(v, list) else [v]):
            salida += codificar_campo(numero, x)
    return bytes(salida)


def decodificar_mensaje(datos):
    """Devuelve ``{numero: [valores]}`` (siempre listas, en orden de aparicion). Varints -> ``int``; los campos de
    tipo 2 se devuelven como ``bytes`` (el llamador decide si son texto o un mensaje anidado).
    Tipos de cable desconocidos, longitudes que exceden los datos o numero de campo 0 -> ``ValueError``."""
    campos, pos = defaultdict(list), 0
    while pos < len(datos):
        clave, pos = decodificar_varint(datos, pos)
        numero, tipo = clave >> 3, clave & 7
        if numero == 0:
            raise ValueError("campo 0 invalido")
        if tipo == 0:
            valor, pos = decodificar_varint(datos, pos)
        elif tipo == 2:
            largo, pos = decodificar_varint(datos, pos)
            if pos + largo > len(datos):
                raise ValueError("longitud excede los datos")
            valor, pos = datos[pos:pos + largo], pos + largo
        else:
            raise ValueError(f"tipo de cable no soportado: {tipo}")
        campos[numero].append(valor)
    return dict(campos)


def enmarcar(mensaje):
    """Prefijo de longitud (varint) + mensaje: asi se delimita un mensaje en un flujo TCP (gRPC usa 5 bytes fijos)."""
    return codificar_varint(len(mensaje)) + mensaje


def desenmarcar(buffer):
    """Extrae todos los mensajes COMPLETOS de ``buffer``. Devuelve ``(lista_de_mensajes, resto)``: ``resto`` son
    los bytes de un mensaje incompleto (que se completara con la siguiente lectura del socket)."""
    mensajes, pos = [], 0
    while pos < len(buffer):
        try:
            largo, nueva = decodificar_varint(buffer, pos)
        except ValueError:
            break
        if nueva + largo > len(buffer):
            break
        mensajes.append(buffer[nueva:nueva + largo])
        pos = nueva + largo
    return mensajes, buffer[pos:]


# ------------------------------------------------------------------ estructuras acotadas
class BufferCircular:
    """Cola de capacidad fija sin asignaciones tras crearla (lista preasignada + dos indices).

    ``empujar(x)`` -> ``False`` si esta llena (contrapresion: NO sobrescribe); ``sacar()`` -> elemento o
    ``None`` si esta vacia; ``len()``; ``vacio``/``lleno``. ``empujar_sobrescribiendo(x)`` descarta el mas antiguo
    si esta llena (para telemetria donde importa lo reciente). Capacidad < 1 -> ValueError.

    Atributos que usan los tests: ``datos`` (lista preasignada de longitud ``capacidad``; NUNCA crece), ``capacidad``.
    ``sacar`` deja la casilla en ``None``. ``a_lista()`` devuelve los elementos del mas antiguo al mas nuevo.
    """

    def __init__(self, capacidad):
        if capacidad < 1:
            raise ValueError("capacidad >= 1")
        self.capacidad = capacidad
        self.datos = [None] * capacidad
        self.cabeza = 0
        self.n = 0

    def __len__(self):
        return self.n

    @property
    def vacio(self):
        return self.n == 0

    @property
    def lleno(self):
        return self.n == self.capacidad

    def empujar(self, x):
        if self.lleno:
            return False
        self.datos[(self.cabeza + self.n) % self.capacidad] = x
        self.n += 1
        return True

    def empujar_sobrescribiendo(self, x):
        if self.lleno:
            self.sacar()
        self.empujar(x)

    def sacar(self):
        if self.n == 0:
            return None
        x = self.datos[self.cabeza]
        self.datos[self.cabeza] = None
        self.cabeza = (self.cabeza + 1) % self.capacidad
        self.n -= 1
        return x

    def a_lista(self):
        return [self.datos[(self.cabeza + i) % self.capacidad] for i in range(self.n)]


class CacheLRUConTTL:
    """Cache LRU con caducidad. ``reloj`` es una funcion sin argumentos que devuelve segundos.

    ``poner(k, v, ttl=None)``: ``ttl`` por entrada o el ``ttl`` por defecto del cache (``None`` = no caduca).
    ``obtener(k, defecto=None)``: una entrada caducada (``reloj() >= expira``) se elimina y cuenta como fallo;
    un acierto la marca como la mas reciente. Al exceder ``capacidad`` se expulsa primero alguna CADUCADA
    si la hay (la mas antigua en orden LRU) y si no la menos recientemente usada.
    Contadores ``aciertos``, ``fallos``, ``expulsiones`` (solo por capacidad, no por caducidad). ``len(cache)`` es el numero
    de entradas. ``datos`` es un ``OrderedDict`` clave -> ``(valor, expira)`` (de la menos a la mas recientemente usada).
    ``poner`` de una clave existente la actualiza y la deja como la mas reciente.
    """

    def __init__(self, capacidad, ttl=None, reloj=time.monotonic):
        self.capacidad, self.ttl, self.reloj = capacidad, ttl, reloj
        self.datos = OrderedDict()   # clave -> (valor, expira o None)
        self.aciertos = self.fallos = self.expulsiones = 0

    def __len__(self):
        return len(self.datos)

    def poner(self, clave, valor, ttl=None):
        ttl = self.ttl if ttl is None else ttl
        expira = None if ttl is None else self.reloj() + ttl
        self.datos.pop(clave, None)
        self.datos[clave] = (valor, expira)
        if len(self.datos) > self.capacidad:
            ahora = self.reloj()
            for k, (_, e) in self.datos.items():
                if e is not None and ahora >= e:
                    del self.datos[k]
                    return
            self.datos.popitem(last=False)
            self.expulsiones += 1

    def obtener(self, clave, defecto=None):
        item = self.datos.get(clave)
        if item is not None:
            valor, expira = item
            if expira is not None and self.reloj() >= expira:
                del self.datos[clave]
            else:
                self.datos.move_to_end(clave)
                self.aciertos += 1
                return valor
        self.fallos += 1
        return defecto


# ------------------------------------------------------------------ latencias y percentiles
def percentil(datos, p):
    """Percentil ``p`` (0..100) por interpolacion lineal entre rangos (como ``numpy.percentile`` por defecto):
    posicion ``(n-1) * p/100`` sobre los datos ordenados. Vacio o ``p`` fuera de rango -> ValueError."""
    if not datos or not 0 <= p <= 100:
        raise ValueError("datos vacios o p fuera de 0..100")
    s = sorted(datos)
    pos = (len(s) - 1) * p / 100
    lo = math.floor(pos)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def resumen_latencias(muestras):
    """``{"n", "min", "max", "media", "p50", "p90", "p99"}``. Vacio -> ValueError."""
    if not muestras:
        raise ValueError("sin muestras")
    return {"n": len(muestras), "min": min(muestras), "max": max(muestras), "media": sum(muestras) / len(muestras),
            "p50": percentil(muestras, 50), "p90": percentil(muestras, 90), "p99": percentil(muestras, 99)}


def omision_coordinada(tiempos_servicio, intervalo):
    """Corrige la *omision coordinada* (coordinated omission): un cliente que espera la respuesta antes de enviar la
    siguiente peticion "se salta" las que habria enviado durante un bloqueo y subestima la latencia.

    Para cada tiempo de servicio ``t > intervalo`` se anaden las latencias ``t - intervalo, t - 2*intervalo, ...``
    (solo valores positivos): son las esperas que habrian sufrido las peticiones que debian salir cada ``intervalo``.
    Devuelve la lista COMPLETA (originales + sinteticas) en el orden de entrada, con las sinteticas justo
    despues de su original, de mayor a menor. ``intervalo <= 0`` -> ValueError.
    """
    if intervalo <= 0:
        raise ValueError("intervalo > 0")
    salida = []
    for t in tiempos_servicio:
        salida.append(t)
        falta = t - intervalo
        while falta > 0:
            salida.append(falta)
            falta -= intervalo
    return salida


class HistogramaLog:
    """Histograma de latencias con cubetas de ancho relativo fijo (como HdrHistogram, simplificado).

    Cubeta de un valor ``v > 0``: ``floor(log(v) / log(1 + error))`` -> memoria O(log rango) y error relativo <= ``error``
    en cualquier cuantil. ``registrar(v)`` (v <= 0 -> ValueError), ``cuantil(q)`` con ``q`` en [0,1] devuelve el
    extremo SUPERIOR de la cubeta donde cae el rango ``ceil(q * n)`` (minimo rango 1); vacio -> ValueError.
    ``n`` y ``len(cubetas)`` expuestos.
    """

    def __init__(self, error=0.01):
        self.error = error
        self.base = math.log(1 + error)
        self.cubetas = {}
        self.n = 0

    def registrar(self, v):
        if v <= 0:
            raise ValueError("v > 0")
        c = math.floor(math.log(v) / self.base)
        self.cubetas[c] = self.cubetas.get(c, 0) + 1
        self.n += 1

    def cuantil(self, q):
        if self.n == 0:
            raise ValueError("histograma vacio")
        objetivo = max(1, math.ceil(q * self.n))
        acum = 0
        for c in sorted(self.cubetas):
            acum += self.cubetas[c]
            if acum >= objetivo:
                return (1 + self.error) ** (c + 1)
        raise AssertionError("inalcanzable")


# ------------------------------------------------------------------ medir bien
def medir(funcion, repeticiones=7, calentamiento=2, reloj=time.perf_counter):
    """Tiempo (segundos) de UNA llamada a ``funcion()``, medido con buenas practicas:
    ``calentamiento`` llamadas descartadas y luego ``repeticiones`` mediciones. Devuelve
    ``{"min", "mediana", "max", "n"}``. Reporta la **mediana** y el minimo (el promedio lo contamina el ruido
    del sistema). ``repeticiones < 1`` -> ValueError."""
    if repeticiones < 1:
        raise ValueError("repeticiones >= 1")
    for _ in range(calentamiento):
        funcion()
    tiempos = []
    for _ in range(repeticiones):
        t0 = reloj()
        funcion()
        tiempos.append(reloj() - t0)
    tiempos.sort()
    return {"min": tiempos[0], "mediana": percentil(tiempos, 50), "max": tiempos[-1], "n": len(tiempos)}


def ley_de_amdahl(fraccion_paralela, procesadores):
    """Aceleracion maxima ``1 / ((1 - p) + p / n)``. ``p`` fuera de [0,1] o ``n < 1`` -> ValueError."""
    if not 0 <= fraccion_paralela <= 1 or procesadores < 1:
        raise ValueError("parametros invalidos")
    return 1 / ((1 - fraccion_paralela) + fraccion_paralela / procesadores)


def ley_de_little(llegadas_por_s, tiempo_en_sistema_s):
    """``L = lambda * W``: peticiones concurrentes medias dentro del sistema."""
    return llegadas_por_s * tiempo_en_sistema_s


# ------------------------------------------------------------------ MapReduce
def map_reduce(entradas, mapa, reducir, particiones=4):
    """MapReduce en memoria (el modelo del paper de Google, sin red).

    1. **Map**: ``mapa(entrada)`` devuelve pares ``(clave, valor)`` por cada entrada.
    2. **Shuffle**: reparte cada par a la particion ``hash_estable(clave) % particiones`` (usa
       ``int(sha256(str(clave)).hexdigest(), 16)``: el ``hash`` de Python cambia entre procesos) y agrupa por clave.
    3. **Reduce**: ``reducir(clave, lista_de_valores)`` por cada clave, en orden de clave dentro de cada particion.
    Devuelve ``{clave: resultado}``. Los valores de una clave conservan el orden de aparicion de las entradas.
    ``particiones < 1`` -> ValueError.
    """
    if particiones < 1:
        raise ValueError("particiones >= 1")
    partes = [defaultdict(list) for _ in range(particiones)]
    for e in entradas:
        for k, v in mapa(e):
            h = int(hashlib.sha256(str(k).encode()).hexdigest(), 16)
            partes[h % particiones][k].append(v)
    salida = {}
    for parte in partes:
        for k in sorted(parte, key=str):
            salida[k] = reducir(k, parte[k])
    return salida


def top_k_frecuentes(items, k):
    """Los ``k`` elementos mas frecuentes como ``[(item, cuenta)]``: cuenta descendente y, en empate, orden de primera
    aparicion. Usa un heap acotado de tamano ``k`` (no ordenes todo): O(n log k)."""
    cuentas, orden = {}, {}
    for x in items:
        cuentas[x] = cuentas.get(x, 0) + 1
        orden.setdefault(x, len(orden))
    mejores = heapq.nsmallest(k, cuentas, key=lambda x: (-cuentas[x], orden[x]))
    return [(x, cuentas[x]) for x in mejores]


def indice_busqueda_binaria(ordenada, valor):
    """Indice de ``valor`` en la lista ordenada o -1 (usa ``bisect``)."""
    i = bisect.bisect_left(ordenada, valor)
    return i if i < len(ordenada) and ordenada[i] == valor else -1
```

**Complejidad**

| Elemento | Tiempo | Memoria | Notas |
|---|---|---|---|
| `codificar_varint` / `decodificar_varint` | O(bytes) | O(bytes) | ≤ 10 bytes |
| `decodificar_mensaje` | O(n) | O(n) | |
| `BufferCircular.empujar/sacar` | O(1) | O(capacidad) fija | |
| `CacheLRUConTTL.obtener/poner` | O(1) amortizado; `poner` con exceso recorre hasta hallar una caducada: O(n) peor caso | O(capacidad) | una versión con heap de expiraciones lo baja a O(log n) |
| `percentil` | O(n log n) | O(n) | con selección rápida, O(n) |
| `HistogramaLog.registrar` | O(1) | O(log(rango)/ε) | |
| `HistogramaLog.cuantil` | O(b log b) | O(b) | b = cubetas |
| `map_reduce` | O(entradas + pares) | O(pares) | |
| `top_k_frecuentes` | O(n log k) | O(distintos) | |


---

## Lab 5 — Compilador, VM y DOM virtual (Rutas A y D)

**Ideas clave**
- **Lexer:** los operadores de dos caracteres se prueban **antes** que los de uno (`<=` antes de `<`); `3.` y `.5` son errores léxicos; `&` o `|` sueltos también; las líneas se cuentan desde 1 y los comentarios `#` llegan hasta el fin de línea.
- **Pratt (precedencia por «poder de enlace»):** cada operador tiene `(lbp, rbp)`; izquierda-asociativo = `rbp = lbp + 1`; derecha-asociativo (`**`) = `rbp = lbp − 1`... en la solución `(9, 8)`. Los unarios parsean su operando con poder 8, por eso `-2 ** 2` es `-(2 ** 2)` y `2 ** 3 ** 2 = 512`.
- **Plegado de constantes:** se pliega de abajo hacia arriba en todo el árbol; **no** se pliega lo que fallaría (`/ 0`, `% 0`, `0 ** -1`, exponentes enormes, resultados complejos): el error debe ocurrir en ejecución, no al compilar. El test `test_optimizar_no_cambia_el_resultado` compara bytecode optimizado y no optimizado.
- **Bytecode:** tuplas `(op, arg)`, saltos **absolutos** que se parchean al conocer el destino. `&&`/`||` hacen cortocircuito con `JZ`/`JNZ` y dejan 1 o 0. Las funciones se registran **antes** de compilar su cuerpo (recursión) y terminan con `PUSH 0; RET`.
- **VM:** marcos de llamada = diccionario de variables; `LOAD` busca en el marco y luego en el global; `SET` modifica el marco o el global, `DEF` crea en el marco. Límites: `max_pasos` (→ `LimiteExcedido`) y `max_profundidad` (→ `ErrorEjecucion("desbordamiento de pila")`). La división real devuelve `int` si el resultado es entero exacto.
- **Fuzz:** 300 expresiones aleatorias se comparan con `eval` de Python (y la división por cero debe dar `ErrorEjecucion`).
- **DOM virtual:** etiqueta distinta o tipo distinto → `reemplazar` y no se baja; atributos en orden alfabético (primero `poner_attr`, luego `quitar_attr`); hijos comunes por posición; sobrantes nuevos `insertar`; sobrantes viejos `eliminar` empezando por el **último** índice. Propiedad: `aplicar(a, diff(a, b)) == b` en 500 árboles aleatorios, y `aplicar` no muta su entrada.
- **Claves:** la subsecuencia creciente más larga de posiciones antiguas (en el orden nuevo) son los elementos que **no** hay que mover; el resto se mueve. Mover el último al principio de 4 elementos mueve 1.

### Archivo: `lab05_compilador.py`
```python
"""Lab 5 - Lenguajes y UI (Rutas A y D): un mini lenguaje completo (lexer -> parser Pratt -> optimizador ->
bytecode -> maquina virtual de pila) y un DOM virtual con diff/patch.

Es el esqueleto de un compilador real (CS143) y de WebAssembly (una maquina de pila con validacion y limites),
y el algoritmo de reconciliacion de React/Vue. Todo en biblioteca estandar.

Lenguaje "Mini": numeros (``int``/``float``), ``let``, asignacion, ``if/else``, ``while``, funciones ``fn``,
``return``, llamadas, ``print``. Operadores: ``|| && == != < <= > >= + - * / % **`` y unarios ``! -``.
Verdadero = distinto de 0. ``true``/``false`` valen 1/0. ``/`` es division real, pero un resultado entero
exacto se devuelve como ``int``. Comentarios con ``#``.
"""
import copy
from collections import namedtuple


class ErrorLexico(Exception):
    pass


class ErrorSintactico(Exception):
    pass


class ErrorCompilacion(Exception):
    pass


class ErrorEjecucion(Exception):
    pass


class LimiteExcedido(Exception):
    pass


Token = namedtuple("Token", "tipo valor linea")   # tipo: num, id, kw, op, fin

_KEYWORDS = {"let", "if", "else", "while", "fn", "return", "true", "false"}
_OPS2 = {"==", "!=", "<=", ">=", "&&", "||", "**"}
_OPS1 = set("+-*/%<>=!(){},;")


# ------------------------------------------------------------------ lexer
def lexer(fuente):
    """Convierte el texto en ``Token``s y termina con ``Token("fin", None, linea)``.

    Numeros: ``12``, ``3.5`` (``3.`` y ``.5`` NO son validos -> ``ErrorLexico``); identificadores
    ``[A-Za-z_][A-Za-z0-9_]*``; palabras clave en ``_KEYWORDS`` (tipo ``kw``); operadores de 2 caracteres antes que
    de 1; ``#`` comenta hasta fin de linea; las lineas se cuentan desde 1.
    Caracter no reconocido (incluida una ``&`` o ``|`` sueltas) -> ``ErrorLexico`` con el numero de linea en el mensaje.
    Los numeros se devuelven ya convertidos (``int`` o ``float``).
    """
    tokens, i, linea, n = [], 0, 1, len(fuente)
    while i < n:
        c = fuente[i]
        if c == "\n":
            linea += 1
            i += 1
        elif c in " \t\r":
            i += 1
        elif c == "#":
            while i < n and fuente[i] != "\n":
                i += 1
        elif c.isdigit():
            j = i
            while j < n and fuente[j].isdigit():
                j += 1
            if j < n and fuente[j] == ".":
                k = j + 1
                if k >= n or not fuente[k].isdigit():
                    raise ErrorLexico(f"linea {linea}: numero mal formado")
                while k < n and fuente[k].isdigit():
                    k += 1
                tokens.append(Token("num", float(fuente[i:k]), linea))
                j = k
            else:
                tokens.append(Token("num", int(fuente[i:j]), linea))
            i = j
        elif c.isalpha() or c == "_":
            j = i
            while j < n and (fuente[j].isalnum() or fuente[j] == "_"):
                j += 1
            palabra = fuente[i:j]
            tokens.append(Token("kw" if palabra in _KEYWORDS else "id", palabra, linea))
            i = j
        elif fuente[i:i + 2] in _OPS2:
            tokens.append(Token("op", fuente[i:i + 2], linea))
            i += 2
        elif c in _OPS1:
            tokens.append(Token("op", c, linea))
            i += 1
        else:
            raise ErrorLexico(f"linea {linea}: caracter inesperado {c!r}")
    tokens.append(Token("fin", None, linea))
    return tokens


# ------------------------------------------------------------------ parser (Pratt)
# Nodos (tuplas):  expresiones  ("num", v) ("var", n) ("un", op, e) ("bin", op, a, b) ("llamada", n, [args])
#                  sentencias   ("let", n, e) ("asig", n, e) ("if", c, [then], [else]) ("while", c, [cuerpo])
#                               ("fn", n, [params], [cuerpo]) ("return", e) ("expr", e)
_BP = {"||": (1, 2), "&&": (2, 3), "==": (3, 4), "!=": (3, 4), "<": (4, 5), "<=": (4, 5), ">": (4, 5), ">=": (4, 5),
       "+": (5, 6), "-": (5, 6), "*": (6, 7), "/": (6, 7), "%": (6, 7), "**": (9, 8)}
_BP_UNARIO = 8


class _Parser:
    def __init__(self, tokens):
        self.t, self.i = tokens, 0

    def ver(self):
        return self.t[self.i]

    def avanzar(self):
        tok = self.t[self.i]
        self.i += 1
        return tok

    def es(self, tipo, valor=None):
        tok = self.ver()
        return tok.tipo == tipo and (valor is None or tok.valor == valor)

    def esperar(self, tipo, valor=None):
        tok = self.ver()
        if not self.es(tipo, valor):
            que = valor if valor is not None else tipo
            raise ErrorSintactico(f"linea {tok.linea}: se esperaba {que!r} y llego {tok.valor!r}")
        return self.avanzar()

    def programa(self):
        sents = []
        while not self.es("fin"):
            sents.append(self.sentencia())
        return sents

    def bloque(self):
        self.esperar("op", "{")
        sents = []
        while not self.es("op", "}"):
            if self.es("fin"):
                raise ErrorSintactico(f"linea {self.ver().linea}: falta '}}'")
            sents.append(self.sentencia())
        self.avanzar()
        return sents

    def sentencia(self):
        tok = self.ver()
        if tok.tipo == "kw":
            if tok.valor == "let":
                self.avanzar()
                nombre = self.esperar("id").valor
                self.esperar("op", "=")
                e = self.expresion()
                self.esperar("op", ";")
                return ("let", nombre, e)
            if tok.valor == "if":
                return self.sentencia_if()
            if tok.valor == "while":
                self.avanzar()
                self.esperar("op", "(")
                c = self.expresion()
                self.esperar("op", ")")
                return ("while", c, self.bloque())
            if tok.valor == "fn":
                self.avanzar()
                nombre = self.esperar("id").valor
                self.esperar("op", "(")
                params = []
                if not self.es("op", ")"):
                    params.append(self.esperar("id").valor)
                    while self.es("op", ","):
                        self.avanzar()
                        params.append(self.esperar("id").valor)
                self.esperar("op", ")")
                return ("fn", nombre, params, self.bloque())
            if tok.valor == "return":
                self.avanzar()
                e = ("num", 0) if self.es("op", ";") else self.expresion()
                self.esperar("op", ";")
                return ("return", e)
        if tok.tipo == "id" and self.t[self.i + 1].tipo == "op" and self.t[self.i + 1].valor == "=":
            nombre = self.avanzar().valor
            self.avanzar()
            e = self.expresion()
            self.esperar("op", ";")
            return ("asig", nombre, e)
        e = self.expresion()
        self.esperar("op", ";")
        return ("expr", e)

    def sentencia_if(self):
        self.esperar("kw", "if")
        self.esperar("op", "(")
        c = self.expresion()
        self.esperar("op", ")")
        entonces = self.bloque()
        sino = []
        if self.es("kw", "else"):
            self.avanzar()
            sino = [self.sentencia_if()] if self.es("kw", "if") else self.bloque()
        return ("if", c, entonces, sino)

    def expresion(self, min_bp=0):
        izq = self.prefijo()
        while True:
            tok = self.ver()
            if tok.tipo != "op" or tok.valor not in _BP:
                return izq
            lbp, rbp = _BP[tok.valor]
            if lbp < min_bp:
                return izq
            self.avanzar()
            izq = ("bin", tok.valor, izq, self.expresion(rbp))

    def prefijo(self):
        tok = self.avanzar()
        if tok.tipo == "num":
            return ("num", tok.valor)
        if tok.tipo == "kw" and tok.valor in ("true", "false"):
            return ("num", 1 if tok.valor == "true" else 0)
        if tok.tipo == "id":
            if self.es("op", "("):
                self.avanzar()
                args = []
                if not self.es("op", ")"):
                    args.append(self.expresion())
                    while self.es("op", ","):
                        self.avanzar()
                        args.append(self.expresion())
                self.esperar("op", ")")
                return ("llamada", tok.valor, args)
            return ("var", tok.valor)
        if tok.tipo == "op" and tok.valor == "(":
            e = self.expresion()
            self.esperar("op", ")")
            return e
        if tok.tipo == "op" and tok.valor in ("-", "!"):
            return ("un", tok.valor, self.expresion(_BP_UNARIO))
        raise ErrorSintactico(f"linea {tok.linea}: no se esperaba {tok.valor!r}")


def parsear(fuente):
    """Texto -> lista de sentencias (arbol sintactico, ver la tabla de nodos arriba).

    Precedencia (de menor a mayor): ``||``, ``&&``, igualdad, comparacion, ``+ -``, ``* / %``, unarios ``! -``, ``**``.
    Todo es asociativo por la izquierda salvo ``**`` (derecha). Por eso ``-2 ** 2`` es ``-(2 ** 2)`` = -4 y
    ``2 ** 3 ** 2`` = 512. Errores -> ``ErrorSintactico`` con la linea.
    """
    return _Parser(lexer(fuente)).programa()


# ------------------------------------------------------------------ optimizador
def _aplicar_bin(op, a, b):
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        r = a / b
        return int(r) if r == int(r) else r
    if op == "%":
        return a % b
    if op == "**":
        r = a ** b
        if isinstance(r, complex):
            raise ValueError("potencia con resultado complejo")
        return r
    if op == "==":
        return int(a == b)
    if op == "!=":
        return int(a != b)
    if op == "<":
        return int(a < b)
    if op == "<=":
        return int(a <= b)
    if op == ">":
        return int(a > b)
    if op == ">=":
        return int(a >= b)
    if op == "&&":
        return int(bool(a) and bool(b))
    return int(bool(a) or bool(b))


def plegar_constantes(nodo):
    """Plegado de constantes: sustituye por ``("num", v)`` toda expresion ``bin``/``un`` cuyos operandos sean
    constantes (tras plegar los hijos), en TODO el arbol (sentencias, bloques, argumentos). Devuelve un arbol nuevo.

    NO pliega lo que fallaria en ejecucion (division o modulo por 0, potencia que desborda ``float``, exponente
    gigante ``> 1000``): se deja intacto para que el error ocurra en tiempo de ejecucion y no al compilar.
    """
    if isinstance(nodo, list):
        return [plegar_constantes(x) for x in nodo]
    if not isinstance(nodo, tuple):
        return nodo
    tipo = nodo[0]
    if tipo == "bin":
        a, b = plegar_constantes(nodo[2]), plegar_constantes(nodo[3])
        if a[0] == "num" and b[0] == "num":
            if nodo[1] in ("/", "%") and b[1] == 0:
                return ("bin", nodo[1], a, b)
            if nodo[1] == "**" and (abs(b[1]) > 1000 or (a[1] == 0 and b[1] < 0)):
                return ("bin", nodo[1], a, b)
            try:
                return ("num", _aplicar_bin(nodo[1], a[1], b[1]))
            except (OverflowError, ZeroDivisionError, ValueError):
                return ("bin", nodo[1], a, b)
        return ("bin", nodo[1], a, b)
    if tipo == "un":
        e = plegar_constantes(nodo[2])
        if e[0] == "num":
            return ("num", -e[1] if nodo[1] == "-" else int(not e[1]))
        return ("un", nodo[1], e)
    if tipo in ("num", "var"):
        return nodo
    return (tipo,) + tuple(plegar_constantes(x) if isinstance(x, (tuple, list)) else x for x in nodo[1:])


# ------------------------------------------------------------------ compilador a bytecode
Programa = namedtuple("Programa", "codigo funciones")   # funciones: {nombre: (params, codigo)}

_OPS_BIN = {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV", "%": "MOD", "**": "POW", "==": "EQ", "!=": "NE",
            "<": "LT", "<=": "LE", ">": "GT", ">=": "GE"}
_SIMBOLO = {v: k for k, v in _OPS_BIN.items()}


class _Compilador:
    def __init__(self):
        self.funciones = {}

    def expr(self, e, out):
        t = e[0]
        if t == "num":
            out.append(("PUSH", e[1]))
        elif t == "var":
            out.append(("LOAD", e[1]))
        elif t == "un":
            self.expr(e[2], out)
            out.append(("NEG" if e[1] == "-" else "NOT", None))
        elif t == "llamada":
            for a in e[2]:
                self.expr(a, out)
            out.append(("CALL", (e[1], len(e[2]))))
        elif e[1] in ("&&", "||"):
            salto = "JZ" if e[1] == "&&" else "JNZ"
            self.expr(e[2], out)
            j1 = len(out)
            out.append((salto, None))
            self.expr(e[3], out)
            j2 = len(out)
            out.append((salto, None))
            out.append(("PUSH", 1 if e[1] == "&&" else 0))
            j3 = len(out)
            out.append(("JMP", None))
            out[j1] = (salto, len(out))
            out[j2] = (salto, len(out))
            out.append(("PUSH", 0 if e[1] == "&&" else 1))
            out[j3] = ("JMP", len(out))
        else:
            self.expr(e[2], out)
            self.expr(e[3], out)
            out.append((_OPS_BIN[e[1]], None))

    def sents(self, lista, out, en_fn):
        for s in lista:
            self.sent(s, out, en_fn)

    def sent(self, s, out, en_fn):
        t = s[0]
        if t == "let":
            self.expr(s[2], out)
            out.append(("DEF", s[1]))
        elif t == "asig":
            self.expr(s[2], out)
            out.append(("SET", s[1]))
        elif t == "expr":
            self.expr(s[1], out)
            out.append(("POP", None))
        elif t == "if":
            self.expr(s[1], out)
            jz = len(out)
            out.append(("JZ", None))
            self.sents(s[2], out, en_fn)
            if s[3]:
                jmp = len(out)
                out.append(("JMP", None))
                out[jz] = ("JZ", len(out))
                self.sents(s[3], out, en_fn)
                out[jmp] = ("JMP", len(out))
            else:
                out[jz] = ("JZ", len(out))
        elif t == "while":
            inicio = len(out)
            self.expr(s[1], out)
            jz = len(out)
            out.append(("JZ", None))
            self.sents(s[2], out, en_fn)
            out.append(("JMP", inicio))
            out[jz] = ("JZ", len(out))
        elif t == "return":
            if not en_fn:
                raise ErrorCompilacion("'return' fuera de una funcion")
            self.expr(s[1], out)
            out.append(("RET", None))
        elif t == "fn":
            if en_fn:
                raise ErrorCompilacion(f"funcion anidada no soportada: {s[1]}")
            if s[1] in self.funciones or s[1] == "print":
                raise ErrorCompilacion(f"funcion duplicada o reservada: {s[1]}")
            if len(set(s[2])) != len(s[2]):
                raise ErrorCompilacion(f"parametros repetidos en {s[1]}")
            cuerpo = []
            self.funciones[s[1]] = (list(s[2]), cuerpo)      # registrada antes: permite recursion
            self.sents(s[3], cuerpo, True)
            cuerpo.append(("PUSH", 0))
            cuerpo.append(("RET", None))


def compilar(fuente, optimizar=False):
    """Texto -> ``Programa(codigo, funciones)``. Con ``optimizar=True`` aplica ``plegar_constantes`` al arbol.

    Instrucciones: tuplas ``(operacion, argumento)`` (argumento ``None`` si no lo hay). Pila: ``PUSH v``, ``POP``;
    variables: ``LOAD n``, ``DEF n`` (crea en el marco actual), ``SET n`` (marco actual y si no, global);
    aritmetica/comparacion: ``ADD SUB MUL DIV MOD POW EQ NE LT LE GT GE`` y unarias ``NEG NOT``;
    saltos absolutos: ``JMP t``, ``JZ t`` (saca y salta si es 0), ``JNZ t``; ``CALL (nombre, argc)``, ``RET``.
    Un ``&&``/``||`` hace *cortocircuito* y deja 1 o 0. Cada funcion termina con ``PUSH 0; RET``.
    ``return`` fuera de una funcion, funciones anidadas, duplicadas o llamadas ``print`` -> ``ErrorCompilacion``.
    """
    arbol = parsear(fuente)
    if optimizar:
        arbol = plegar_constantes(arbol)
    c = _Compilador()
    codigo = []
    c.sents(arbol, codigo, False)
    return Programa(codigo, c.funciones)


# ------------------------------------------------------------------ maquina virtual
def ejecutar(programa, max_pasos=1_000_000, max_profundidad=200):
    """Ejecuta un ``Programa`` (o texto fuente) y devuelve la lista de valores impresos con ``print``.

    Cada llamada crea un marco con sus variables; ``LOAD`` busca en el marco y luego en el global. Variable
    inexistente, funcion desconocida, aridad incorrecta, division/modulo por cero y desbordamiento de potencia
    -> ``ErrorEjecucion`` (mensaje con el nombre). Mas de ``max_profundidad`` llamadas anidadas ->
    ``ErrorEjecucion("desbordamiento de pila")``. Mas de ``max_pasos`` instrucciones -> ``LimiteExcedido``
    (la proteccion contra bucles infinitos). ``print(x)`` imprime un valor y devuelve 0.
    """
    if isinstance(programa, str):
        programa = compilar(programa)
    salida, glob, pasos = [], {}, 0
    pila = []
    marcos = []                      # marcos de llamada guardados: (codigo, pc, variables)
    codigo, pc, vars_ = programa.codigo, 0, glob
    profundidad = 0
    while True:
        if pc >= len(codigo):
            if profundidad == 0:
                return salida
            raise ErrorEjecucion("funcion sin RET")
        pasos += 1
        if pasos > max_pasos:
            raise LimiteExcedido(f"mas de {max_pasos} instrucciones")
        op, arg = codigo[pc]
        pc += 1
        if op == "PUSH":
            pila.append(arg)
        elif op == "POP":
            pila.pop()
        elif op == "LOAD":
            if arg in vars_:
                pila.append(vars_[arg])
            elif arg in glob:
                pila.append(glob[arg])
            else:
                raise ErrorEjecucion(f"variable no definida: {arg}")
        elif op == "DEF":
            vars_[arg] = pila.pop()
        elif op == "SET":
            v = pila.pop()
            if arg in vars_:
                vars_[arg] = v
            elif arg in glob:
                glob[arg] = v
            else:
                raise ErrorEjecucion(f"variable no definida: {arg}")
        elif op in ("ADD", "SUB", "MUL", "DIV", "MOD", "POW", "EQ", "NE", "LT", "LE", "GT", "GE"):
            b, a = pila.pop(), pila.pop()
            try:
                pila.append(_aplicar_bin(_SIMBOLO[op], a, b))
            except ZeroDivisionError:
                raise ErrorEjecucion("division por cero")
            except OverflowError:
                raise ErrorEjecucion("desbordamiento numerico")
            except ValueError:
                raise ErrorEjecucion("operacion invalida")
        elif op == "NEG":
            pila.append(-pila.pop())
        elif op == "NOT":
            pila.append(int(not pila.pop()))
        elif op == "JMP":
            pc = arg
        elif op == "JZ":
            if not pila.pop():
                pc = arg
        elif op == "JNZ":
            if pila.pop():
                pc = arg
        elif op == "CALL":
            nombre, argc = arg
            args = pila[len(pila) - argc:] if argc else []
            del pila[len(pila) - argc:]
            if nombre == "print":
                if argc != 1:
                    raise ErrorEjecucion("print espera 1 argumento")
                salida.append(args[0])
                pila.append(0)
                continue
            if nombre not in programa.funciones:
                raise ErrorEjecucion(f"funcion desconocida: {nombre}")
            params, cuerpo = programa.funciones[nombre]
            if len(params) != argc:
                raise ErrorEjecucion(f"{nombre} espera {len(params)} argumentos y recibio {argc}")
            if profundidad + 1 > max_profundidad:
                raise ErrorEjecucion("desbordamiento de pila")
            marcos.append((codigo, pc, vars_))
            profundidad += 1
            codigo, pc, vars_ = cuerpo, 0, dict(zip(params, args))
        elif op == "RET":
            codigo, pc, vars_ = marcos.pop()
            profundidad -= 1
        else:
            raise ErrorEjecucion(f"instruccion desconocida: {op}")


def correr(fuente, **kw):
    """Atajo: compila y ejecuta el texto."""
    return ejecutar(compilar(fuente), **kw)


# ------------------------------------------------------------------ DOM virtual (Ruta D)
# Un nodo es un ``str`` (texto) o una tupla ``(etiqueta, {atributos}, [hijos])``. La ``ruta`` de un nodo es la
# tupla de indices de hijo desde la raiz (``()`` = la raiz).
def diff(viejo, nuevo, ruta=()):
    """Lista de parches para convertir ``viejo`` en ``nuevo`` (algoritmo de reconciliacion por posicion):

    * tipos distintos (texto vs. elemento) o etiquetas distintas -> ``("reemplazar", ruta, nuevo)`` y no se baja mas.
    * ambos texto y distintos -> ``("reemplazar", ruta, nuevo)``.
    * misma etiqueta: por cada atributo cambiado/nuevo ``("poner_attr", ruta, k, v)`` y por cada atributo que ya no
      esta ``("quitar_attr", ruta, k)`` (atributos en orden alfabetico de clave, primero los puestos y luego los quitados).
    * hijos: se comparan por posicion y se recurre (en orden de indice); los hijos nuevos sobrantes
      ``("insertar", ruta, nodo)`` (en orden); los viejos sobrantes ``("eliminar", ruta, indice)`` empezando por el
      ULTIMO indice (asi los indices pendientes no se desplazan).
    Orden global de la lista: atributos, luego hijos comunes, luego inserciones, luego eliminaciones.
    """
    if isinstance(viejo, str) or isinstance(nuevo, str):
        return [] if viejo == nuevo else [("reemplazar", ruta, nuevo)]
    if viejo[0] != nuevo[0]:
        return [("reemplazar", ruta, nuevo)]
    parches = []
    for k in sorted(nuevo[1]):
        if k not in viejo[1] or viejo[1][k] != nuevo[1][k]:
            parches.append(("poner_attr", ruta, k, nuevo[1][k]))
    for k in sorted(viejo[1]):
        if k not in nuevo[1]:
            parches.append(("quitar_attr", ruta, k))
    hv, hn = viejo[2], nuevo[2]
    for i in range(min(len(hv), len(hn))):
        parches += diff(hv[i], hn[i], ruta + (i,))
    for i in range(len(hv), len(hn)):
        parches.append(("insertar", ruta, hn[i]))
    for i in range(len(hv) - 1, len(hn) - 1, -1):
        parches.append(("eliminar", ruta, i))
    return parches


def _nodo_en(arbol, ruta):
    for i in ruta:
        arbol = arbol[2][i]
    return arbol


def aplicar(arbol, parches):
    """Aplica los parches a una COPIA de ``arbol`` y la devuelve (la entrada no se modifica).
    ``aplicar(a, diff(a, b)) == b`` siempre. Ruta inexistente -> ``ValueError``."""
    arbol = copy.deepcopy(arbol)
    for p in parches:
        tipo, ruta = p[0], p[1]
        try:
            if tipo == "reemplazar":
                if not ruta:
                    arbol = copy.deepcopy(p[2])
                else:
                    _nodo_en(arbol, ruta[:-1])[2][ruta[-1]] = copy.deepcopy(p[2])
            elif tipo == "poner_attr":
                _nodo_en(arbol, ruta)[1][p[2]] = p[3]
            elif tipo == "quitar_attr":
                del _nodo_en(arbol, ruta)[1][p[2]]
            elif tipo == "insertar":
                _nodo_en(arbol, ruta)[2].append(copy.deepcopy(p[2]))
            elif tipo == "eliminar":
                del _nodo_en(arbol, ruta)[2][p[2]]
            else:
                raise ValueError(f"parche desconocido: {tipo}")
        except (IndexError, KeyError, TypeError) as e:
            raise ValueError(f"ruta invalida {ruta}") from e
    return arbol


def diff_con_claves(viejos, nuevos):
    """Reconciliacion de una LISTA de hijos con ``clave`` (``(clave, nodo)``), como ``key`` de React.

    Devuelve ``(eliminar, mover, insertar, actualizar)``:
      * ``eliminar``: claves viejas que ya no estan (orden del viejo);
      * ``insertar``: claves nuevas que no estaban (orden del nuevo);
      * ``actualizar``: claves presentes en ambos cuyo nodo cambio (orden del nuevo);
      * ``mover``: claves presentes en ambos que NO forman parte de la subsecuencia creciente mas larga de
        posiciones viejas (esas son las que de verdad hay que mover; las demas ya estan en orden).
    Claves repetidas en una lista -> ``ValueError``.
    """
    ck_v = [k for k, _ in viejos]
    ck_n = [k for k, _ in nuevos]
    if len(set(ck_v)) != len(ck_v) or len(set(ck_n)) != len(ck_n):
        raise ValueError("claves repetidas")
    dv, dn = dict(viejos), dict(nuevos)
    eliminar = [k for k in ck_v if k not in dn]
    insertar = [k for k in ck_n if k not in dv]
    actualizar = [k for k in ck_n if k in dv and dv[k] != dn[k]]
    pos_v = {k: i for i, k in enumerate(ck_v)}
    comunes = [k for k in ck_n if k in dv]
    secuencia = [pos_v[k] for k in comunes]
    # subsecuencia creciente mas larga (O(n^2), suficiente para listas de UI)
    mejor_len, prev = [1] * len(secuencia), [-1] * len(secuencia)
    for i in range(len(secuencia)):
        for j in range(i):
            if secuencia[j] < secuencia[i] and mejor_len[j] + 1 > mejor_len[i]:
                mejor_len[i], prev[i] = mejor_len[j] + 1, j
    quedan = set()
    if secuencia:
        i = max(range(len(secuencia)), key=lambda x: (mejor_len[x], -x))
        while i != -1:
            quedan.add(comunes[i])
            i = prev[i]
    mover = [k for k in comunes if k not in quedan]
    return eliminar, mover, insertar, actualizar
```

**Complejidad**

| Elemento | Tiempo | Memoria | Notas |
|---|---|---|---|
| `lexer` | O(n) | O(tokens) | |
| `parsear` (Pratt) | O(tokens) | O(profundidad) | |
| `plegar_constantes` | O(nodos) | O(nodos) | |
| `compilar` | O(nodos) | O(instrucciones) | |
| `ejecutar` | O(pasos) ≤ `max_pasos` | O(pila + marcos) | |
| `diff` | O(nodos) | O(parches) | por posición, sin claves |
| `aplicar` | O(parches·profundidad + copia) | O(árbol) | copia profunda de la entrada |
| `diff_con_claves` | O(n²) con la LIS ingenua | O(n) | se baja a O(n log n) con búsqueda binaria |


---

## Lab 6 — Entrevistas de coding y herramientas del capstone

**Ideas clave**
- **Metodología del laboratorio:** casi cada función se compara con una **versión de fuerza bruta** sobre cientos de entradas aleatorias (semilla fija). Es la técnica que debes usar para probar tus propias soluciones en una entrevista.
- **`dos_suma`:** un diccionario `valor → primer índice`; con empate, el menor `j` y para él el menor `i`. **`tres_suma`:** ordenar + dos punteros, saltando duplicados tras acertar y al elegir el primer elemento; corta cuando `a > 0`.
- **`agua_atrapada`:** dos punteros con el máximo de cada lado; avanza el lado **más bajo**. **Ventana mínima:** contador de faltantes y `pendientes`; contraer mientras `pendientes == 0`; la de menor tamaño y, en empate, la primera.
- **`maximos_de_ventana`:** cola doble con **índices** en orden decreciente de valor; cada índice entra y sale una vez: O(n). **`subarreglos_con_suma`:** prefijos acumulados y `cuenta[acum − objetivo]`; admite negativos (por eso no sirve una ventana).
- **Intervalos:** ordenar por inicio; fusionar si `a <= fin_anterior` (los que se tocan se fusionan). **Salas:** heap de fines; una reunión que termina en `t` libera la sala para otra que empieza en `t`.
- **Búsqueda binaria:** en el rotado, decidir qué mitad está ordenada y si el objetivo cae dentro; **sobre la respuesta**: `cabe(cap)` es monótona, se busca el mínimo `cap` en `[max(pesos), sum(pesos)]`.
- **Grafos:** `UnionFind` con compresión **iterativa** (un camino de 5 000 nodos no debe agotar la pila) y unión por tamaño; orden topológico con **heap** para que el resultado sea único (menor curso disponible); Dijkstra con descarte de entradas obsoletas del heap, validado contra Bellman-Ford.
- **DP:** `monedas_minimas` (`dp[a] = min(dp[a−m] + 1)`; el voraz falla con `[1,3,4]` y 6), `distancia_edicion` con dos filas, LIS en O(n log n) con `bisect_left` (estrictamente creciente), `robo_de_casas` con dos variables.
- **Parte B:** `parsear_version` con la expresión regular oficial de SemVer (sin ceros a la izquierda); comparación de pre-releases por identificadores; `siguiente_version` aplica el nivel más alto entre los commits y estabiliza un pre-release; `validar_adr` normaliza acentos para comparar secciones; `perfil_de_carga` interpola linealmente y trata la duración 0 como salto instantáneo.

### Archivo: `lab06_entrevistas.py`
```python
"""Lab 6 - Entrevistas de coding y herramientas del capstone.

Parte A: los 14 patrones que cubren la inmensa mayoria de las preguntas de live coding (dos punteros,
ventana deslizante, intervalos, busqueda binaria sobre la respuesta, pila monotona, heap, union-find, grafos,
backtracking, programacion dinamica, trie, LRU).  Parte B: utilidades que usaras en el capstone (versionado
semantico, changelog desde commits convencionales, control de ADRs, perfil de carga para k6/Locust).

En una entrevista importa tanto el CODIGO como decir en voz alta: aclaracion -> ejemplo -> fuerza bruta ->
complejidad -> optimizacion -> codigo -> pruebas -> complejidad final.
"""
import bisect
import heapq
import re
import unicodedata
from collections import OrderedDict, defaultdict, deque


# ================================================================== PARTE A: patrones
# ------------------------------------------------------------------ dos punteros / hash
def dos_suma(nums, objetivo):
    """Indices ``(i, j)``, ``i < j``, con ``nums[i] + nums[j] == objetivo`` o ``None``. O(n) con un diccionario.
    Si hay varias soluciones devuelve la que tiene el menor ``j`` (y para ese ``j``, el menor ``i``)."""
    vistos = {}
    for j, x in enumerate(nums):
        if objetivo - x in vistos:
            return (vistos[objetivo - x], j)
        vistos.setdefault(x, j)
    return None


def tres_suma(nums):
    """Todos los tripletes ``[a, b, c]`` (``a <= b <= c``) sin repetidos que suman 0, ordenados. O(n^2) con dos punteros."""
    nums = sorted(nums)
    res = []
    for i, a in enumerate(nums):
        if a > 0:
            break
        if i and a == nums[i - 1]:
            continue
        lo, hi = i + 1, len(nums) - 1
        while lo < hi:
            s = a + nums[lo] + nums[hi]
            if s < 0:
                lo += 1
            elif s > 0:
                hi -= 1
            else:
                res.append([a, nums[lo], nums[hi]])
                lo += 1
                while lo < hi and nums[lo] == nums[lo - 1]:
                    lo += 1
                hi -= 1
    return res


def agua_atrapada(alturas):
    """Unidades de agua que quedan entre barras tras llover (dos punteros, O(n) tiempo, O(1) memoria)."""
    lo, hi = 0, len(alturas) - 1
    max_lo = max_hi = total = 0
    while lo < hi:
        if alturas[lo] < alturas[hi]:
            max_lo = max(max_lo, alturas[lo])
            total += max_lo - alturas[lo]
            lo += 1
        else:
            max_hi = max(max_hi, alturas[hi])
            total += max_hi - alturas[hi]
            hi -= 1
    return total


# ------------------------------------------------------------------ ventana deslizante
def subcadena_sin_repetidos(s):
    """Longitud de la subcadena mas larga sin caracteres repetidos. O(n)."""
    ultimo, ini, mejor = {}, 0, 0
    for i, c in enumerate(s):
        if c in ultimo and ultimo[c] >= ini:
            ini = ultimo[c] + 1
        ultimo[c] = i
        mejor = max(mejor, i - ini + 1)
    return mejor


def ventana_minima(s, t):
    """Subcadena mas corta de ``s`` que contiene todos los caracteres de ``t`` (con multiplicidad). Si hay varias,
    la de menor indice inicial; si no existe, ``""``. O(|s| + |t|)."""
    if not t:
        return ""
    falta = defaultdict(int)
    for c in t:
        falta[c] += 1
    pendientes, ini, mejor = len(t), 0, (float("inf"), 0, 0)
    for fin, c in enumerate(s):
        if falta[c] > 0:
            pendientes -= 1
        falta[c] -= 1
        while pendientes == 0:
            if fin - ini + 1 < mejor[0]:
                mejor = (fin - ini + 1, ini, fin + 1)
            falta[s[ini]] += 1
            if falta[s[ini]] > 0:
                pendientes += 1
            ini += 1
    return s[mejor[1]:mejor[2]] if mejor[0] != float("inf") else ""


def maximos_de_ventana(nums, k):
    """Maximo de cada ventana de tamano ``k`` con una cola doble monotona. O(n). ``k`` invalido -> ValueError."""
    if k < 1 or k > len(nums):
        raise ValueError("k fuera de rango")
    dq, res = deque(), []
    for i, x in enumerate(nums):
        while dq and nums[dq[-1]] <= x:
            dq.pop()
        dq.append(i)
        if dq[0] <= i - k:
            dq.popleft()
        if i >= k - 1:
            res.append(nums[dq[0]])
    return res


def subarreglos_con_suma(nums, objetivo):
    """Cantidad de subarreglos contiguos con suma ``objetivo`` (admite negativos): prefijos + diccionario. O(n)."""
    cuenta, acum, total = defaultdict(int), 0, 0
    cuenta[0] = 1
    for x in nums:
        acum += x
        total += cuenta[acum - objetivo]
        cuenta[acum] += 1
    return total


# ------------------------------------------------------------------ intervalos, busqueda, pilas
def fusionar_intervalos(intervalos):
    """Fusiona intervalos ``[a, b]`` que se solapan o se TOCAN (``[1,2]`` y ``[2,3]`` -> ``[1,3]``). Devuelve listas ordenadas."""
    res = []
    for a, b in sorted(intervalos):
        if res and a <= res[-1][1]:
            res[-1][1] = max(res[-1][1], b)
        else:
            res.append([a, b])
    return res


def salas_necesarias(reuniones):
    """Minimo de salas para ``[(inicio, fin)]`` (una reunion que termina en ``t`` libera la sala para otra que empieza en ``t``). Heap."""
    fines, maximo = [], 0
    for ini, fin in sorted(reuniones):
        while fines and fines[0] <= ini:
            heapq.heappop(fines)
        heapq.heappush(fines, fin)
        maximo = max(maximo, len(fines))
    return maximo


def buscar_en_rotado(nums, objetivo):
    """Indice de ``objetivo`` en un arreglo ordenado y ROTADO (sin repetidos) o -1. O(log n)."""
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        m = (lo + hi) // 2
        if nums[m] == objetivo:
            return m
        if nums[lo] <= nums[m]:
            if nums[lo] <= objetivo < nums[m]:
                hi = m - 1
            else:
                lo = m + 1
        else:
            if nums[m] < objetivo <= nums[hi]:
                lo = m + 1
            else:
                hi = m - 1
    return -1


def capacidad_minima_envio(pesos, dias):
    """Busqueda binaria SOBRE LA RESPUESTA: capacidad minima de un barco para enviar ``pesos`` EN ORDEN en ``dias``
    dias o menos. O(n log(suma))."""
    def cabe(cap):
        usados, carga = 1, 0
        for p in pesos:
            if carga + p > cap:
                usados += 1
                carga = 0
            carga += p
        return usados <= dias
    lo, hi = max(pesos), sum(pesos)
    while lo < hi:
        m = (lo + hi) // 2
        if cabe(m):
            hi = m
        else:
            lo = m + 1
    return lo


def siguiente_mayor(nums):
    """Para cada posicion, el siguiente elemento ESTRICTAMENTE mayor a su derecha, o -1. Pila monotona, O(n)."""
    res, pila = [-1] * len(nums), []
    for i, x in enumerate(nums):
        while pila and nums[pila[-1]] < x:
            res[pila.pop()] = x
        pila.append(i)
    return res


def parentesis_validos(s):
    """True si ``()[]{}`` estan bien balanceados y anidados. Otros caracteres se ignoran."""
    par, pila = {")": "(", "]": "[", "}": "{"}, []
    for c in s:
        if c in "([{":
            pila.append(c)
        elif c in par:
            if not pila or pila.pop() != par[c]:
                return False
    return not pila


def k_mas_cercanos(puntos, k):
    """Los ``k`` puntos ``(x, y)`` mas cercanos al origen (distancia euclidiana), ordenados por distancia y luego por
    aparicion. Heap acotado: O(n log k)."""
    mejores = heapq.nsmallest(k, enumerate(puntos), key=lambda ip: (ip[1][0] ** 2 + ip[1][1] ** 2, ip[0]))
    return [p for _, p in mejores]


# ------------------------------------------------------------------ grafos
class UnionFind:
    """Conjuntos disjuntos con compresion de caminos y union por tamano. ``hallar``, ``unir`` (False si ya estaban
    unidos), ``conectados``, ``componentes`` (numero actual). Los elementos se crean al vuelo."""

    def __init__(self):
        self.padre, self.tam, self.componentes = {}, {}, 0

    def _crear(self, x):
        if x not in self.padre:
            self.padre[x], self.tam[x] = x, 1
            self.componentes += 1

    def hallar(self, x):
        self._crear(x)
        raiz = x
        while self.padre[raiz] != raiz:
            raiz = self.padre[raiz]
        while self.padre[x] != raiz:
            self.padre[x], x = raiz, self.padre[x]
        return raiz

    def unir(self, a, b):
        ra, rb = self.hallar(a), self.hallar(b)
        if ra == rb:
            return False
        if self.tam[ra] < self.tam[rb]:
            ra, rb = rb, ra
        self.padre[rb] = ra
        self.tam[ra] += self.tam[rb]
        self.componentes -= 1
        return True

    def conectados(self, a, b):
        return self.hallar(a) == self.hallar(b)


def numero_de_islas(cuadricula):
    """Islas = componentes de '1' conectados en 4 direcciones (lista de cadenas o de listas). BFS iterativo."""
    if not cuadricula:
        return 0
    f, c = len(cuadricula), len(cuadricula[0])
    visto, islas = set(), 0
    for i in range(f):
        for j in range(c):
            if str(cuadricula[i][j]) == "1" and (i, j) not in visto:
                islas += 1
                visto.add((i, j))
                cola = deque([(i, j)])
                while cola:
                    x, y = cola.popleft()
                    for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= nx < f and 0 <= ny < c and str(cuadricula[nx][ny]) == "1" and (nx, ny) not in visto:
                            visto.add((nx, ny))
                            cola.append((nx, ny))
    return islas


def orden_de_cursos(n, prerrequisitos):
    """Orden valido para ``n`` cursos (0..n-1) dado ``[(curso, prereq)]`` (``prereq`` va antes) o ``[]`` si hay ciclo.
    Kahn; con varias opciones se elige siempre el curso de MENOR numero (heap) para que el resultado sea unico."""
    sucesores, grado = defaultdict(list), [0] * n
    for curso, pre in prerrequisitos:
        sucesores[pre].append(curso)
        grado[curso] += 1
    listos = [i for i in range(n) if grado[i] == 0]
    heapq.heapify(listos)
    orden = []
    while listos:
        u = heapq.heappop(listos)
        orden.append(u)
        for v in sucesores[u]:
            grado[v] -= 1
            if grado[v] == 0:
                heapq.heappush(listos, v)
    return orden if len(orden) == n else []


def camino_mas_corto(grafo, origen, destino):
    """Dijkstra. ``grafo = {u: [(v, peso)]}`` (pesos >= 0). Devuelve ``(distancia, [camino])`` o ``(inf, [])`` si no hay camino.
    Empates: el camino hallado primero por el heap (orden por distancia y luego por nombre de nodo)."""
    dist, previo, heap = {origen: 0}, {}, [(0, origen)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist.get(u, float("inf")):
            continue
        if u == destino:
            camino = [u]
            while camino[-1] != origen:
                camino.append(previo[camino[-1]])
            return d, camino[::-1]
        for v, w in grafo.get(u, []):
            if d + w < dist.get(v, float("inf")):
                dist[v], previo[v] = d + w, u
                heapq.heappush(heap, (d + w, v))
    return float("inf"), []


# ------------------------------------------------------------------ backtracking y programacion dinamica
def permutaciones(items):
    """Todas las permutaciones (listas) en orden lexicografico de POSICION (la primera es el orden original). Backtracking."""
    res = []

    def ir(actual, usados):
        if len(actual) == len(items):
            res.append(list(actual))
            return
        for i in range(len(items)):
            if not usados[i]:
                usados[i] = True
                actual.append(items[i])
                ir(actual, usados)
                actual.pop()
                usados[i] = False
    ir([], [False] * len(items))
    return res


def subconjuntos_con_suma(nums, objetivo):
    """Todos los subconjuntos (como listas, conservando el orden de ``nums``) que suman ``objetivo``; cada posicion se usa una vez;
    se devuelven en el orden en que los halla el backtracking que decide 'incluir' antes que 'omitir'. Sin duplicados de
    posicion (los valores repetidos pueden dar subconjuntos iguales: no se deduplican)."""
    res = []

    def ir(i, actual, suma):
        if i == len(nums):
            if suma == objetivo:
                res.append(list(actual))
            return
        actual.append(nums[i])
        ir(i + 1, actual, suma + nums[i])
        actual.pop()
        ir(i + 1, actual, suma)
    ir(0, [], 0)
    return res


def parentesis_generados(n):
    """Todas las cadenas de ``n`` pares de parentesis bien formadas, en orden alfabetico (``(`` < ``)``)."""
    res = []

    def ir(s, abiertos, cerrados):
        if len(s) == 2 * n:
            res.append(s)
            return
        if abiertos < n:
            ir(s + "(", abiertos + 1, cerrados)
        if cerrados < abiertos:
            ir(s + ")", abiertos, cerrados + 1)
    ir("", 0, 0)
    return res


def monedas_minimas(monedas, cantidad):
    """Minimo de monedas (ilimitadas) para sumar ``cantidad`` o -1. DP O(cantidad * len(monedas))."""
    inf = cantidad + 1
    dp = [0] + [inf] * cantidad
    for a in range(1, cantidad + 1):
        for m in monedas:
            if m <= a and dp[a - m] + 1 < dp[a]:
                dp[a] = dp[a - m] + 1
    return dp[cantidad] if dp[cantidad] != inf else -1


def distancia_edicion(a, b):
    """Distancia de Levenshtein (insertar, borrar, sustituir cuestan 1). DP con dos filas: O(|a||b|) tiempo, O(|b|) memoria."""
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        act = [i]
        for j, cb in enumerate(b, 1):
            act.append(min(prev[j] + 1, act[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = act
    return prev[-1]


def subsecuencia_creciente_mas_larga(nums):
    """Longitud de la LIS estrictamente creciente en O(n log n) (``bisect`` sobre las colas minimas)."""
    colas = []
    for x in nums:
        i = bisect.bisect_left(colas, x)
        if i == len(colas):
            colas.append(x)
        else:
            colas[i] = x
    return len(colas)


def robo_de_casas(valores):
    """Maximo que se puede robar sin tomar dos casas adyacentes. DP con dos variables."""
    a = b = 0
    for v in valores:
        a, b = b, max(b, a + v)
    return b


# ------------------------------------------------------------------ estructuras de diseno
class Trie:
    """Arbol de prefijos: ``insertar(p)``, ``existe(p)`` (palabra completa), ``con_prefijo(pref)`` (lista alfabetica,
    todas las palabras que empiezan por ``pref``), ``borrar(p)`` (True si existia; poda los nodos que quedan huerfanos).

    Representacion que comprueban los tests: ``raiz`` es un dict de dicts, un nivel por caracter, y el marcador de fin de
    palabra es la clave ``"$"`` con valor ``True``. Tras insertar ``"cas"``: ``{"c": {"a": {"s": {"$": True}}}}``.
    Un trie sin palabras es ``{}``."""

    def __init__(self):
        self.raiz = {}

    def insertar(self, palabra):
        nodo = self.raiz
        for c in palabra:
            nodo = nodo.setdefault(c, {})
        nodo["$"] = True

    def _nodo(self, prefijo):
        nodo = self.raiz
        for c in prefijo:
            if c not in nodo:
                return None
            nodo = nodo[c]
        return nodo

    def existe(self, palabra):
        nodo = self._nodo(palabra)
        return nodo is not None and "$" in nodo

    def con_prefijo(self, prefijo):
        nodo = self._nodo(prefijo)
        res = []

        def ir(n, acum):
            if "$" in n:
                res.append(acum)
            for c in sorted(k for k in n if k != "$"):
                ir(n[c], acum + c)
        if nodo is not None:
            ir(nodo, prefijo)
        return res

    def borrar(self, palabra):
        if not self.existe(palabra):
            return False
        camino = [self.raiz]
        for c in palabra:
            camino.append(camino[-1][c])
        del camino[-1]["$"]
        for i in range(len(palabra) - 1, -1, -1):
            if camino[i + 1]:
                break
            del camino[i][palabra[i]]
        return True


class LRU:
    """Cache LRU O(1) clasica de entrevista (``obtener`` -> valor o -1; ``poner``)."""

    def __init__(self, capacidad):
        self.capacidad, self.d = capacidad, OrderedDict()

    def obtener(self, k):
        if k not in self.d:
            return -1
        self.d.move_to_end(k)
        return self.d[k]

    def poner(self, k, v):
        if k in self.d:
            self.d.move_to_end(k)
        self.d[k] = v
        if len(self.d) > self.capacidad:
            self.d.popitem(last=False)


class MedianaMovil:
    """Mediana de un flujo con dos heaps: ``agregar(x)`` O(log n), ``mediana()`` O(1) (vacio -> ValueError)."""

    def __init__(self):
        self.bajos, self.altos = [], []     # max-heap (negados) y min-heap

    def agregar(self, x):
        heapq.heappush(self.bajos, -x)
        heapq.heappush(self.altos, -heapq.heappop(self.bajos))
        if len(self.altos) > len(self.bajos):
            heapq.heappush(self.bajos, -heapq.heappop(self.altos))

    def mediana(self):
        if not self.bajos:
            raise ValueError("sin datos")
        if len(self.bajos) > len(self.altos):
            return float(-self.bajos[0])
        return (-self.bajos[0] + self.altos[0]) / 2


# ================================================================== PARTE B: herramientas del capstone
def parsear_version(texto):
    """``"1.2.3"``, ``"1.2.3-rc.1"`` o ``"1.2.3+build5"`` -> ``(1, 2, 3, "rc.1")`` (el ultimo elemento es ``""`` si no hay
    pre-release; los metadatos ``+...`` se ignoran). Formato invalido (cero a la izquierda incluido: ``01.2.3``) -> ValueError."""
    m = re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?", texto)
    if not m:
        raise ValueError(f"version invalida: {texto!r}")
    return int(m[1]), int(m[2]), int(m[3]), m[4] or ""


def comparar_versiones(a, b):
    """-1, 0 o 1 segun SemVer: se comparan mayor, menor, parche; una version CON pre-release es MENOR que la misma sin
    ella; entre pre-releases se comparan sus identificadores separados por ``.``: los numericos como numeros, los
    alfanumericos como texto, y un numerico es menor que uno alfanumerico; con prefijo igual gana el mas largo."""
    va, vb = parsear_version(a), parsear_version(b)
    if va[:3] != vb[:3]:
        return -1 if va[:3] < vb[:3] else 1
    pa, pb = va[3], vb[3]
    if pa == pb:
        return 0
    if not pa:
        return 1
    if not pb:
        return -1
    for x, y in zip(pa.split("."), pb.split(".")):
        if x == y:
            continue
        xn, yn = x.isdigit(), y.isdigit()
        if xn and yn:
            return -1 if int(x) < int(y) else 1
        if xn != yn:
            return -1 if xn else 1
        return -1 if x < y else 1
    la, lb = len(pa.split(".")), len(pb.split("."))
    return 0 if la == lb else (-1 if la < lb else 1)


def siguiente_version(version, commits):
    """Calcula la siguiente version estable segun commits convencionales: cualquier ``tipo!:`` o ``BREAKING CHANGE`` -> mayor
    (si mayor es 0, sube el MENOR, como en 0.x); si no, algun ``feat`` -> menor; si no, algun ``fix``/``perf`` -> parche;
    si no hay nada de eso devuelve la misma version. Una version con pre-release se estabiliza (``1.2.3-rc.1`` -> ``1.2.3``)
    si hay al menos un commit que cuente; sin commits que cuenten devuelve el mismo texto."""
    mayor, menor, parche, pre = parsear_version(version)
    nivel = 0
    for c in commits:
        primera = c.split("\n", 1)[0]
        if re.match(r"^\w+(\([^)]*\))?!:", primera) or "BREAKING CHANGE" in c:
            nivel = max(nivel, 3)
        elif re.match(r"^feat(\([^)]*\))?:", primera):
            nivel = max(nivel, 2)
        elif re.match(r"^(fix|perf)(\([^)]*\))?:", primera):
            nivel = max(nivel, 1)
    if nivel == 0:
        return version
    if pre:
        return f"{mayor}.{menor}.{parche}"
    if nivel == 3:
        return f"{mayor}.{menor + 1}.0" if mayor == 0 else f"{mayor + 1}.0.0"
    if nivel == 2:
        return f"{mayor}.{menor + 1}.0"
    return f"{mayor}.{menor}.{parche + 1}"


def generar_changelog(commits):
    """Markdown con secciones ``### Cambios incompatibles``, ``### Funcionalidades`` y ``### Correcciones`` (en ese orden, solo
    las que tengan algo), con vinetas ``- descripcion`` (o ``- **ambito:** descripcion``) en el orden de los commits.
    Se ignoran ``chore``, ``docs``, ``test``, ``refactor``, ``ci``, ``style``, ``build`` y los mensajes que no siguen el formato.
    Un commit con ``!`` o ``BREAKING CHANGE`` va a incompatibles (una sola vez, aunque ademas sea feat/fix).
    Sin entradas -> ``""``. Termina con un salto de linea."""
    secciones = {"inc": [], "feat": [], "fix": []}
    for c in commits:
        primera = c.split("\n", 1)[0]
        m = re.match(r"^(\w+)(?:\(([^)]*)\))?(!)?:\s*(.+)$", primera)
        if not m:
            continue
        tipo, ambito, bang, desc = m.groups()
        linea = f"- **{ambito}:** {desc}" if ambito else f"- {desc}"
        if bang or "BREAKING CHANGE" in c:
            secciones["inc"].append(linea)
        elif tipo == "feat":
            secciones["feat"].append(linea)
        elif tipo in ("fix", "perf"):
            secciones["fix"].append(linea)
    titulos = [("inc", "Cambios incompatibles"), ("feat", "Funcionalidades"), ("fix", "Correcciones")]
    bloques = [f"### {t}\n" + "\n".join(secciones[k]) for k, t in titulos if secciones[k]]
    return "\n\n".join(bloques) + "\n" if bloques else ""


_ESTADOS_ADR = {"propuesto", "aceptado", "rechazado", "obsoleto", "reemplazado"}


def validar_adr(texto):
    """Revisa un ADR (Architecture Decision Record) en Markdown y devuelve la lista de problemas (vacia = correcto):
    * ``"sin_titulo"``: la primera linea no empieza por ``# ADR-NNN:`` (NNN = 3+ digitos).
    * ``"sin_estado"`` / ``"estado_invalido"``: falta ``Estado: x`` o ``x`` no es propuesto/aceptado/rechazado/obsoleto/reemplazado.
    * ``"falta_<seccion>"`` para cada seccion ``## Contexto``, ``## Decision``, ``## Consecuencias`` ausente.
    * ``"sin_alternativas"``: no hay ``## Alternativas`` (o no tiene ninguna vineta ``- `` debajo).
    * ``"reemplazado_sin_referencia"``: estado ``reemplazado`` sin una linea ``Reemplazado por: ADR-NNN``.
    Comparacion de secciones y estado sin distinguir mayusculas/acentos en ``Decision``/``Decisión``. Orden de la lista: el de arriba."""
    plano = "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))
    lineas = plano.splitlines()
    r = []
    if not lineas or not re.match(r"^# ADR-\d{3,}:\s*\S", lineas[0]):
        r.append("sin_titulo")
    m = re.search(r"(?mi)^estado:\s*(\w+)", plano)
    estado = m.group(1).lower() if m else None
    if estado is None:
        r.append("sin_estado")
    elif estado not in _ESTADOS_ADR:
        r.append("estado_invalido")
    for sec in ("contexto", "decision", "consecuencias"):
        if not re.search(rf"(?mi)^##\s+{sec}\s*$", plano):
            r.append(f"falta_{sec}")
    alt = re.search(r"(?mis)^##\s+alternativas\s*$(.*?)(?=^##\s|\Z)", plano)
    if not alt or not re.search(r"(?m)^\s*-\s+\S", alt.group(1)):
        r.append("sin_alternativas")
    if estado == "reemplazado" and not re.search(r"(?mi)^reemplazado por:\s*ADR-\d{3,}", plano):
        r.append("reemplazado_sin_referencia")
    return r


def perfil_de_carga(etapas, paso=1):
    """Rampa de carga para k6/Locust: ``etapas = [(duracion_s, usuarios_objetivo)]`` con interpolacion lineal desde el valor
    anterior (la carga inicial es 0). Devuelve ``[(t, usuarios)]`` para ``t = 0, paso, 2*paso, ... <= duracion_total``
    con ``usuarios`` redondeado al entero mas cercano (``round``). Una etapa de duracion 0 es un salto instantaneo.
    ``paso <= 0`` o duracion negativa -> ValueError."""
    if paso <= 0 or any(d < 0 for d, _ in etapas):
        raise ValueError("paso > 0 y duraciones >= 0")
    total = sum(d for d, _ in etapas)
    puntos, t = [], 0
    while t <= total:
        previo, inicio = 0, 0
        valor = None
        for dur, obj in etapas:
            if t < inicio + dur or (dur == 0 and t == inicio):
                valor = previo + (obj - previo) * (t - inicio) / dur if dur else obj
                break
            previo, inicio = obj, inicio + dur
        if valor is None:
            valor = previo
        puntos.append((t, round(valor)))
        t += paso
    return puntos
```

**Complejidad**

| Elemento | Tiempo | Memoria | Notas |
|---|---|---|---|
| `dos_suma`, `subarreglos_con_suma` | O(n) | O(n) | |
| `tres_suma` | O(n²) | O(1) extra | tras ordenar |
| `subcadena_sin_repetidos`, `ventana_minima` | O(n) | O(alfabeto) | |
| `maximos_de_ventana`, `siguiente_mayor` | O(n) | O(k) / O(n) | |
| `fusionar_intervalos`, `salas_necesarias` | O(n log n) | O(n) | |
| `buscar_en_rotado` | O(log n) | O(1) | |
| `capacidad_minima_envio` | O(n log(suma)) | O(1) | |
| `UnionFind.unir/hallar` | O(α(n)) amortizado | O(n) | |
| `orden_de_cursos` | O((V+E) log V) | O(V+E) | con heap |
| `camino_mas_corto` | O((V+E) log V) | O(V) | |
| `permutaciones` | O(n·n!) | O(n·n!) | |
| `monedas_minimas` | O(cantidad·monedas) | O(cantidad) | |
| `distancia_edicion` | O(\|a\|·\|b\|) | O(\|b\|) | |
| `subsecuencia_creciente_mas_larga` | O(n log n) | O(n) | |
| `Trie.insertar/existe` | O(L) | O(Σ longitudes) | |
| `LRU.obtener/poner` | O(1) | O(capacidad) | |
| `MedianaMovil.agregar/mediana` | O(log n) / O(1) | O(n) | |
