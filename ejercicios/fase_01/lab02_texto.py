"""Laboratorio 2 — Texto, estructuras nativas y abstracción (Módulo 2).

Completa cada función. Prioriza claridad y funciones pequeñas.
Ejecuta los tests:
    python -m unittest test_lab02_texto -v
"""


def es_palindromo(texto: str) -> bool:
    """True si el texto es palíndromo ignorando mayúsculas y todo lo que no sea
    letra o dígito (espacios, puntuación).

    es_palindromo("Anita lava la tina")           -> True
    es_palindromo("A man, a plan, a canal: Panama") -> True
    es_palindromo("")                              -> True
    Pista: str.isalnum() y comparar con el reverso [::-1].
    """
    raise NotImplementedError("Completa es_palindromo")


def tokenizar(texto: str) -> list:
    """Devuelve las palabras en minúsculas. Una palabra es una secuencia de
    letras (incluye á é í ó ú ñ ü). Ignora números y puntuación.

    tokenizar("¡Hola, Mundo! 123 más") -> ["hola", "mundo", "más"]
    Pista: re.findall.
    """
    raise NotImplementedError("Completa tokenizar")


def top_palabras(texto: str, n: int = 3) -> list:
    """Las n palabras más frecuentes como lista de tuplas (palabra, cantidad).

    Orden: mayor cantidad primero; si empatan, alfabético ascendente.
    top_palabras("el gato y el perro y el pez", 2) -> [("el", 3), ("y", 2)]
    """
    raise NotImplementedError("Completa top_palabras")


def cifrado_cesar(texto: str, desplazamiento: int) -> str:
    """Desplaza solo las letras a-z / A-Z (conservando mayúsculas) y deja
    intacto cualquier otro carácter. El desplazamiento puede ser negativo o
    mayor que 26.

    cifrado_cesar("Hola, Mundo!", 3)  -> "Krod, Pxqgr!"
    cifrado_cesar("Krod", -3)         -> "Hola"
    """
    raise NotImplementedError("Completa cifrado_cesar")


def son_anagramas(a: str, b: str) -> bool:
    """True si a y b son anagramas ignorando mayúsculas y espacios.

    son_anagramas("Roma", "amor")              -> True
    son_anagramas("Dormitory", "dirty room")   -> True
    """
    raise NotImplementedError("Completa son_anagramas")


def comprimir_rle(texto: str) -> str:
    """Compresión Run-Length: cada letra seguida de cuántas veces se repite
    consecutivamente. La entrada solo contiene letras.

    comprimir_rle("aaabcc") -> "a3b1c2"
    comprimir_rle("")       -> ""
    """
    raise NotImplementedError("Completa comprimir_rle")


def descomprimir_rle(comprimido: str) -> str:
    """Inversa de comprimir_rle.

    descomprimir_rle("a3b1c2") -> "aaabcc"
    Soporta contadores de varios dígitos: "x12" -> "x" * 12
    """
    raise NotImplementedError("Completa descomprimir_rle")


def invertir_palabras(frase: str) -> str:
    """Invierte el orden de las palabras (separadas por espacios en blanco);
    el resultado usa un solo espacio entre palabras.

    invertir_palabras("hola   mundo cruel") -> "cruel mundo hola"
    """
    raise NotImplementedError("Completa invertir_palabras")
