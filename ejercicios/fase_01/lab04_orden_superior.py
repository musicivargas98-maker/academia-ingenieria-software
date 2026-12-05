"""Laboratorio 4 — Funciones de orden superior, closures y decoradores (Módulo 2).

Ejecuta los tests:
    python -m unittest test_lab04_orden_superior -v
"""


def componer(*funciones):
    """Compone funciones de derecha a izquierda.

    componer(f, g, h)(x) == f(g(h(x)))
    componer() devuelve la función identidad.
    """
    raise NotImplementedError("Completa componer")


def aplicar_n_veces(f, n: int, x):
    """Aplica f a x, n veces: aplicar_n_veces(f, 3, x) == f(f(f(x))).
    Con n == 0 devuelve x. Lanza ValueError si n < 0.
    """
    raise NotImplementedError("Completa aplicar_n_veces")


def crear_contador(inicio: int = 0, paso: int = 1):
    """Devuelve una función sin argumentos; cada llamada devuelve el siguiente
    valor del conteo (la primera llamada devuelve inicio + paso). Cada contador
    es independiente. Usa un closure con `nonlocal`.
    """
    raise NotImplementedError("Completa crear_contador")


def memoizar(f):
    """Decorador que guarda en caché los resultados por argumentos posicionales
    (hashables). Si se llama de nuevo con los mismos argumentos, NO vuelve a
    ejecutar f. Debe conservar __name__ (usa functools.wraps).
    """
    raise NotImplementedError("Completa memoizar")


def reintentar(max_intentos: int, excepciones: tuple = (Exception,)):
    """Fábrica de decoradores: reintenta la función si lanza alguna de
    `excepciones`, hasta `max_intentos` llamadas en total. Si todas fallan,
    vuelve a lanzar la ÚLTIMA excepción. Si lanza otra clase de excepción, la
    propaga de inmediato (sin reintentar). max_intentos < 1 -> ValueError (al
    crear el decorador).

        @reintentar(3, (ConnectionError,))
        def llamar_api(): ...
    """
    raise NotImplementedError("Completa reintentar")


def agrupar_por(items, clave):
    """Agrupa items en un dict {clave(item): [items...]} conservando el orden
    de aparición.

    agrupar_por(["pan", "piña", "sal"], lambda s: s[0])
        -> {"p": ["pan", "piña"], "s": ["sal"]}
    """
    raise NotImplementedError("Completa agrupar_por")


def fibonacci_hasta(limite: int):
    """GENERADOR que produce los números de Fibonacci <= limite, empezando en 0.

    list(fibonacci_hasta(20)) -> [0, 1, 1, 2, 3, 5, 8, 13]
    Debe ser un generador (usa yield), no construir una lista.
    """
    raise NotImplementedError("Completa fibonacci_hasta")


def crear_multiplicadores(n: int):
    """Devuelve una lista de n funciones; la función i-ésima multiplica su
    argumento por i. (Cuidado con la trampa de closures en bucles.)

    [f(10) for f in crear_multiplicadores(4)] -> [0, 10, 20, 30]
    """
    raise NotImplementedError("Completa crear_multiplicadores")
