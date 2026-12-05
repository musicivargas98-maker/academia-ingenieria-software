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
Token = namedtuple('Token', 'tipo valor linea')

def lexer(fuente):
    """Convierte el texto en ``Token``s y termina con ``Token("fin", None, linea)``.

    Numeros: ``12``, ``3.5`` (``3.`` y ``.5`` NO son validos -> ``ErrorLexico``); identificadores
    ``[A-Za-z_][A-Za-z0-9_]*``; palabras clave en ``_KEYWORDS`` (tipo ``kw``); operadores de 2 caracteres antes que
    de 1; ``#`` comenta hasta fin de linea; las lineas se cuentan desde 1.
    Caracter no reconocido (incluida una ``&`` o ``|`` sueltas) -> ``ErrorLexico`` con el numero de linea en el mensaje.
    Los numeros se devuelven ya convertidos (``int`` o ``float``).
    """
    raise NotImplementedError('Completa lexer')

def parsear(fuente):
    """Texto -> lista de sentencias (arbol sintactico, ver la tabla de nodos arriba).

    Precedencia (de menor a mayor): ``||``, ``&&``, igualdad, comparacion, ``+ -``, ``* / %``, unarios ``! -``, ``**``.
    Todo es asociativo por la izquierda salvo ``**`` (derecha). Por eso ``-2 ** 2`` es ``-(2 ** 2)`` = -4 y
    ``2 ** 3 ** 2`` = 512. Errores -> ``ErrorSintactico`` con la linea.
    """
    raise NotImplementedError('Completa parsear')

def plegar_constantes(nodo):
    """Plegado de constantes: sustituye por ``("num", v)`` toda expresion ``bin``/``un`` cuyos operandos sean
    constantes (tras plegar los hijos), en TODO el arbol (sentencias, bloques, argumentos). Devuelve un arbol nuevo.

    NO pliega lo que fallaria en ejecucion (division o modulo por 0, potencia que desborda ``float``, exponente
    gigante ``> 1000``): se deja intacto para que el error ocurra en tiempo de ejecucion y no al compilar.
    """
    raise NotImplementedError('Completa plegar_constantes')
Programa = namedtuple('Programa', 'codigo funciones')

def compilar(fuente, optimizar=False):
    """Texto -> ``Programa(codigo, funciones)``. Con ``optimizar=True`` aplica ``plegar_constantes`` al arbol.

    Instrucciones: tuplas ``(operacion, argumento)`` (argumento ``None`` si no lo hay). Pila: ``PUSH v``, ``POP``;
    variables: ``LOAD n``, ``DEF n`` (crea en el marco actual), ``SET n`` (marco actual y si no, global);
    aritmetica/comparacion: ``ADD SUB MUL DIV MOD POW EQ NE LT LE GT GE`` y unarias ``NEG NOT``;
    saltos absolutos: ``JMP t``, ``JZ t`` (saca y salta si es 0), ``JNZ t``; ``CALL (nombre, argc)``, ``RET``.
    Un ``&&``/``||`` hace *cortocircuito* y deja 1 o 0. Cada funcion termina con ``PUSH 0; RET``.
    ``return`` fuera de una funcion, funciones anidadas, duplicadas o llamadas ``print`` -> ``ErrorCompilacion``.
    """
    raise NotImplementedError('Completa compilar')

def ejecutar(programa, max_pasos=1000000, max_profundidad=200):
    """Ejecuta un ``Programa`` (o texto fuente) y devuelve la lista de valores impresos con ``print``.

    Cada llamada crea un marco con sus variables; ``LOAD`` busca en el marco y luego en el global. Variable
    inexistente, funcion desconocida, aridad incorrecta, division/modulo por cero y desbordamiento de potencia
    -> ``ErrorEjecucion`` (mensaje con el nombre). Mas de ``max_profundidad`` llamadas anidadas ->
    ``ErrorEjecucion("desbordamiento de pila")``. Mas de ``max_pasos`` instrucciones -> ``LimiteExcedido``
    (la proteccion contra bucles infinitos). ``print(x)`` imprime un valor y devuelve 0.
    """
    raise NotImplementedError('Completa ejecutar')

def correr(fuente, **kw):
    """Atajo: compila y ejecuta el texto."""
    raise NotImplementedError('Completa correr')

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
    raise NotImplementedError('Completa diff')

def aplicar(arbol, parches):
    """Aplica los parches a una COPIA de ``arbol`` y la devuelve (la entrada no se modifica).
    ``aplicar(a, diff(a, b)) == b`` siempre. Ruta inexistente -> ``ValueError``."""
    raise NotImplementedError('Completa aplicar')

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
    raise NotImplementedError('Completa diff_con_claves')
