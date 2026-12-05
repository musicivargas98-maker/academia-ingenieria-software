"""Lab 2 - Machine Learning desde cero (Ruta B): algebra, regresion, clasificacion, metricas,
validacion cruzada y una red neuronal con retropropagacion. Solo biblioteca estandar.

Los datos son listas de listas (filas = ejemplos). Nada usa aleatoriedad global: quien necesita azar
recibe un ``random.Random`` por parametro.
"""
import math
import random

def producto_punto(a, b):
    """Suma de ``a[i]*b[i]``. Longitudes distintas -> ValueError."""
    raise NotImplementedError('Completa producto_punto')

def matvec(M, v):
    """Producto matriz (lista de filas) por vector."""
    raise NotImplementedError('Completa matvec')

def transponer(M):
    """Transpuesta de una matriz rectangular no vacia."""
    raise NotImplementedError('Completa transponer')

def media(xs):
    """Media aritmetica. Lista vacia -> ValueError."""
    raise NotImplementedError('Completa media')

def desviacion(xs):
    """Desviacion tipica *poblacional* (divide entre n)."""
    raise NotImplementedError('Completa desviacion')

def estandarizar(X):
    """Devuelve ``(Xz, medias, desvs)``: cada columna restada su media y dividida por su desviacion
    (si la desviacion es 0 la columna queda en ceros y se guarda desviacion 1.0 para poder reutilizarla)."""
    raise NotImplementedError('Completa estandarizar')

def aplicar_estandar(X, medias, desvs):
    """Aplica a datos nuevos las medias/desviaciones aprendidas en entrenamiento (evita *data leakage*)."""
    raise NotImplementedError('Completa aplicar_estandar')

def regresion_simple(x, y):
    """Minimos cuadrados para ``y = a*x + b``. Devuelve ``(a, b)``. ``x`` constante -> ValueError."""
    raise NotImplementedError('Completa regresion_simple')

def mse(y_real, y_pred):
    """Error cuadratico medio."""
    raise NotImplementedError('Completa mse')

def r2(y_real, y_pred):
    """Coeficiente de determinacion ``1 - SSres/SStot``. Si ``SStot == 0``: 1.0 si el ajuste es perfecto, si no 0.0."""
    raise NotImplementedError('Completa r2')

class RegresionLineal:
    """``y = w.x + b`` entrenada por descenso de gradiente por lotes sobre el MSE (con penalizacion L2 ``l2 * sum(w^2)``;
    el sesgo ``b`` no se penaliza).

    ``ajustar(X, y)`` hace ``epocas`` pasos con tasa ``lr``, partiendo de ``w = [0]*d`` y ``b = 0``; guarda ``historial``
    (MSE sin penalizacion tras cada epoca). Atributos publicos: ``w`` (lista), ``b`` (float) e ``historial``.
    ``predecir(X)`` -> lista.
    Gradientes: ``dw_j = 2/n * sum(err_i * x_ij) + 2*l2*w_j``,  ``db = 2/n * sum(err_i)``  con ``err = pred - y``.
    """

    def __init__(self, lr=0.1, epocas=500, l2=0.0):
        raise NotImplementedError('Completa RegresionLineal.__init__')

    def predecir(self, X):
        raise NotImplementedError('Completa RegresionLineal.predecir')

    def ajustar(self, X, y):
        raise NotImplementedError('Completa RegresionLineal.ajustar')

def sigmoide(z):
    """``1/(1+e^-z)`` estable para |z| grande (sin OverflowError)."""
    raise NotImplementedError('Completa sigmoide')

def entropia_cruzada(y_real, prob, eps=1e-12):
    """Perdida logistica media ``-mean(y ln p + (1-y) ln(1-p))`` con ``p`` recortada a ``[eps, 1-eps]``."""
    raise NotImplementedError('Completa entropia_cruzada')

class RegresionLogistica:
    """Clasificador binario ``p = sigmoide(w.x + b)`` por descenso de gradiente (entropia cruzada + L2).

    Gradiente: ``dw_j = 1/n * sum((p_i - y_i) x_ij) + 2*l2*w_j``; ``db = 1/n * sum(p_i - y_i)``.
    ``predecir_proba(X)`` -> probabilidades; ``predecir(X, umbral=0.5)`` -> 0/1 (``p >= umbral``).
    Atributos publicos: ``w``, ``b`` e ``historial`` (entropia cruzada tras cada epoca). Parte de ``w = [0]*d``, ``b = 0``.
    """

    def __init__(self, lr=0.5, epocas=400, l2=0.0):
        raise NotImplementedError('Completa RegresionLogistica.__init__')

    def predecir_proba(self, X):
        raise NotImplementedError('Completa RegresionLogistica.predecir_proba')

    def predecir(self, X, umbral=0.5):
        raise NotImplementedError('Completa RegresionLogistica.predecir')

    def ajustar(self, X, y):
        raise NotImplementedError('Completa RegresionLogistica.ajustar')

def knn_predecir(X_ent, y_ent, X_nuevo, k=3):
    """k vecinos mas cercanos (distancia euclidiana) con voto por mayoria; empate de votos: gana la clase del
    vecino mas cercano entre las empatadas. Distancias iguales: gana el ejemplo de menor indice."""
    raise NotImplementedError('Completa knn_predecir')

def matriz_confusion(y_real, y_pred):
    """Para clasificacion binaria 0/1 devuelve ``(tn, fp, fn, tp)``."""
    raise NotImplementedError('Completa matriz_confusion')

def exactitud(y_real, y_pred):
    raise NotImplementedError('Completa exactitud')

def precision_recall_f1(y_real, y_pred):
    """``(precision, recall, f1)``; las divisiones por cero valen 0.0."""
    raise NotImplementedError('Completa precision_recall_f1')

def auc_roc(y_real, puntajes):
    """Area bajo la curva ROC = probabilidad de que un positivo puntue mas que un negativo (empates cuentan 1/2).
    Sin positivos o sin negativos -> ValueError."""
    raise NotImplementedError('Completa auc_roc')

def division_entrenamiento_prueba(X, y, prop_prueba, rnd):
    """Baraja los indices con ``rnd.shuffle`` y reserva ``round(n*prop_prueba)`` para prueba.
    Devuelve ``(X_ent, y_ent, X_pru, y_pru)``. ``prop_prueba`` fuera de (0,1) -> ValueError."""
    raise NotImplementedError('Completa division_entrenamiento_prueba')

def pliegues_k(n, k):
    """Indices ``0..n-1`` repartidos en ``k`` pliegues contiguos; los primeros ``n % k`` tienen un elemento mas.
    Devuelve lista de ``(indices_entrenamiento, indices_validacion)``. ``k`` fuera de ``2..n`` -> ValueError."""
    raise NotImplementedError('Completa pliegues_k')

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
        raise NotImplementedError('Completa RedNeuronal.__init__')

    def predecir_proba(self, X):
        raise NotImplementedError('Completa RedNeuronal.predecir_proba')

    def predecir(self, X):
        raise NotImplementedError('Completa RedNeuronal.predecir')

    def ajustar(self, X, y, epocas=2000):
        raise NotImplementedError('Completa RedNeuronal.ajustar')

def gradiente_numerico(f, x, h=1e-05):
    """Gradiente de ``f`` (lista -> float) por diferencias centrales: ``(f(x+h e_i) - f(x-h e_i)) / 2h``.
    Es la herramienta para **comprobar** a mano cualquier retropropagacion."""
    raise NotImplementedError('Completa gradiente_numerico')
