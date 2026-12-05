import itertools
import random
import unittest

from lab03_raft import NodoRaft


# ====================================================================== arnes
class Cluster:
    """Red simulada y determinista. Cada ``paso`` entrega los mensajes pendientes y da un tick a cada nodo.

    Verifica en CADA paso las propiedades de seguridad de Raft:
      * un solo lider por term;
      * Log Matching;
      * lo confirmado no cambia nunca y los ``aplicados`` de todos son prefijos de una misma secuencia;
      * Leader Completeness: un lider recien elegido contiene todo lo confirmado antes de serlo.
    """

    def __init__(self, n=3, semilla=0, latido=2, perdida=0.0):
        self.n = n
        self.rnd = random.Random(semilla)
        self.perdida = perdida
        ids = list(range(n))
        self.nodos = {}
        for i in ids:
            r = random.Random(semilla * 1000 + i)
            self.nodos[i] = NodoRaft(i, [j for j in ids if j != i], (lambda r=r: r.randint(10, 24)), latido)
        self.cola = []
        self.caidos = set()
        self.bloqueados = set()
        self.t = 0
        self.lideres_por_term = {}
        self.confirmado = {}

    # ---- fallos
    def caer(self, i):
        self.caidos.add(i)

    def levantar(self, i):
        if i in self.caidos:
            self.caidos.discard(i)
            self.nodos[i].reiniciar()

    def bloquear(self, a, b):
        self.bloqueados |= {(a, b), (b, a)}

    def aislar(self, i):
        for j in range(self.n):
            if j != i:
                self.bloquear(i, j)

    def particionar(self, grupo_a):
        resto = [i for i in range(self.n) if i not in grupo_a]
        for a, b in itertools.product(grupo_a, resto):
            self.bloquear(a, b)

    def curar(self):
        self.bloqueados.clear()

    # ---- ejecucion
    def paso(self):
        entrega, self.cola = self.cola, []
        for dst, msg in entrega:
            if dst in self.caidos or (msg["de"], dst) in self.bloqueados or msg["de"] in self.caidos:
                continue
            if self.perdida and self.rnd.random() < self.perdida:
                continue
            self.cola += self.nodos[dst].recibir(msg)
        for i, nodo in self.nodos.items():
            if i not in self.caidos:
                self.cola += nodo.tick()
        self.t += 1
        self.verificar()

    def correr(self, ticks):
        for _ in range(ticks):
            self.paso()

    def correr_hasta(self, cond, maximo=400):
        for _ in range(maximo):
            if cond():
                return True
            self.paso()
        return cond()

    # ---- consultas
    def lideres(self):
        return [n for i, n in self.nodos.items() if i not in self.caidos and n.estado == "lider"]

    def lider(self):
        ls = self.lideres()
        return max(ls, key=lambda n: n.term) if ls else None

    def proponer(self, cmd):
        l = self.lider()
        return None if l is None else l.proponer(cmd)

    def vivos(self):
        return [n for i, n in self.nodos.items() if i not in self.caidos]

    # ---- invariantes
    def verificar(self):
        for n in self.vivos():
            if n.estado == "lider":
                antes = self.lideres_por_term.setdefault(n.term, set())
                if n.id not in antes:
                    antes.add(n.id)
                    assert len(antes) == 1, f"dos lideres en el term {n.term}: {antes}"
                    for idx, e in self.confirmado.items():
                        assert len(n.log) >= idx and n.log[idx - 1] == e, \
                            f"el lider {n.id} (term {n.term}) perdio la entrada confirmada {idx}={e}"
        todos = list(self.nodos.values())
        for a, b in itertools.combinations(todos, 2):
            for i in range(min(len(a.log), len(b.log)), 0, -1):
                if a.log[i - 1][0] == b.log[i - 1][0]:
                    assert a.log[:i] == b.log[:i], f"Log Matching roto en {i}"
                    break
        for n in todos:
            for idx in range(1, n.commit_index + 1):
                e = n.log[idx - 1]
                assert self.confirmado.setdefault(idx, e) == e, f"entrada confirmada {idx} cambio"
        aplic = sorted((n.aplicados for n in todos), key=len)
        for corta, larga in zip(aplic, aplic[1:]):
            assert larga[:len(corta)] == corta, "los aplicados divergen"


def nodo(n=3, id=0, limite=10, latido=2):
    return NodoRaft(id, [i for i in range(n) if i != id], lambda: limite, latido)


def pedir(term, de, idx=0, t=0):
    return {"tipo": "PedirVoto", "term": term, "de": de, "ultimo_idx": idx, "ultimo_term": t}


def voto(term, de, ok=True):
    return {"tipo": "VotoResp", "term": term, "de": de, "concedido": ok}


def agregar(term, de, prev_idx=0, prev_term=0, entradas=(), commit=0):
    return {"tipo": "AgregarEntradas", "term": term, "de": de, "prev_idx": prev_idx,
            "prev_term": prev_term, "entradas": list(entradas), "commit": commit}


def resp(term, de, exito, match):
    return {"tipo": "AgregarResp", "term": term, "de": de, "exito": exito, "match_idx": match}


def hacer_lider(n):
    """Lleva un nodo (5 integrantes o 3) a lider usando solo la API publica."""
    while n.estado != "lider":
        salida = n.tick()
        if n.estado == "candidato":
            for p in n.pares:
                if n.estado == "lider":
                    break
                n.recibir(voto(n.term, p))
    return n


# ================================================================ nodo aislado
class TestEleccionNodo(unittest.TestCase):
    def test_estado_inicial(self):
        n = nodo()
        self.assertEqual((n.estado, n.term, n.voto, n.log, n.commit_index, n.aplicados),
                         ("seguidor", 0, None, [], 0, []))

    def test_no_se_postula_antes_del_timeout(self):
        n = nodo(limite=10)
        for _ in range(9):
            self.assertEqual(n.tick(), [])
        self.assertEqual(n.estado, "seguidor")

    def test_se_postula_al_vencer(self):
        n = nodo(limite=10)
        salida = [n.tick() for _ in range(10)][-1]
        self.assertEqual((n.estado, n.term, n.voto), ("candidato", 1, 0))
        self.assertEqual(sorted(d for d, _ in salida), [1, 2])
        for _, m in salida:
            self.assertEqual((m["tipo"], m["term"], m["de"], m["ultimo_idx"], m["ultimo_term"]), ("PedirVoto", 1, 0, 0, 0))

    def test_solicitud_lleva_el_ultimo_del_log(self):
        n = nodo()
        n.recibir(agregar(2, 1, 0, 0, [(1, "a"), (2, "b")]))
        for _ in range(10):
            salida = n.tick()
        self.assertEqual(n.term, 3)
        m = salida[0][1]
        self.assertEqual((m["ultimo_idx"], m["ultimo_term"]), (2, 2))

    def test_timeout_se_vuelve_a_sortear(self):
        valores = iter([5, 7, 9, 11, 13, 15])
        n = NodoRaft(0, [1, 2], lambda: next(valores))
        for _ in range(5):
            n.tick()
        self.assertEqual(n.term, 1)                      # 1.er timeout = 5
        for _ in range(6):
            n.tick()
        self.assertEqual(n.term, 1)                      # el 2.o fue 7 (no 5)
        n.tick()
        self.assertEqual(n.term, 2)

    def test_candidato_reintenta_con_term_mayor(self):
        n = nodo(limite=4)
        for _ in range(4):
            n.tick()
        self.assertEqual(n.term, 1)
        for _ in range(4):
            n.tick()
        self.assertEqual((n.estado, n.term), ("candidato", 2))

    def test_gana_con_mayoria_de_cinco(self):
        n = nodo(5, limite=3)
        for _ in range(3):
            n.tick()
        self.assertEqual(n.recibir(voto(1, 1)), [])
        self.assertEqual(n.estado, "candidato")           # 2 de 5: aun no
        salida = n.recibir(voto(1, 2))                    # 3 de 5
        self.assertEqual(n.estado, "lider")
        self.assertEqual(n.lider, 0)
        self.assertEqual(sorted(d for d, _ in salida), [1, 2, 3, 4])
        self.assertTrue(all(m["tipo"] == "AgregarEntradas" and m["entradas"] == [] for _, m in salida))

    def test_voto_duplicado_no_cuenta_dos_veces(self):
        n = nodo(5, limite=3)
        for _ in range(3):
            n.tick()
        n.recibir(voto(1, 1))
        n.recibir(voto(1, 1))
        n.recibir(voto(1, 1))
        self.assertEqual(n.estado, "candidato")

    def test_votos_negados_o_de_otro_term_no_cuentan(self):
        n = nodo(5, limite=3)
        for _ in range(3):
            n.tick()
        n.recibir(voto(1, 1, ok=False))
        n.recibir(voto(1, 2, ok=False))
        n.recibir(voto(1, 3, ok=False))
        self.assertEqual(n.estado, "candidato")
        n.tick(), n.tick(), n.tick()                      # nueva eleccion: term 2
        n.recibir(voto(1, 1))                             # voto retrasado del term 1
        n.recibir(voto(1, 2))
        self.assertEqual((n.estado, n.term), ("candidato", 2))

    def test_un_solo_nodo_se_elige_y_confirma_solo(self):
        n = NodoRaft(0, [], lambda: 3)
        for _ in range(3):
            n.tick()
        self.assertEqual(n.estado, "lider")
        self.assertEqual(n.proponer("x"), 1)
        self.assertEqual((n.commit_index, n.aplicados), (1, ["x"]))

    def test_candidato_cede_ante_lider_del_mismo_term(self):
        n = nodo(limite=3)
        for _ in range(3):
            n.tick()
        salida = n.recibir(agregar(1, 2))
        self.assertEqual((n.estado, n.lider, n.term), ("seguidor", 2, 1))
        self.assertTrue(salida[0][1]["exito"])

    def test_lider_cede_ante_term_mayor(self):
        n = hacer_lider(nodo(limite=3))
        t = n.term
        n.recibir(pedir(t + 5, 2))
        self.assertEqual((n.estado, n.term), ("seguidor", t + 5))
        self.assertIsNone(n.lider)
        self.assertEqual(n.proponer("x"), None)

    def test_seguidor_ignora_su_propio_timeout_si_hay_latidos(self):
        n = nodo(limite=10)
        for _ in range(200):
            n.tick()
            n.tick()
            n.tick()
            n.recibir(agregar(1, 1))                      # latido cada 3 ticks (< 10)
        self.assertEqual((n.estado, n.term), ("seguidor", 1))

    def test_latidos_cada_n_ticks(self):
        n = hacer_lider(nodo(limite=3, latido=4))
        emitidos = [bool(n.tick()) for _ in range(12)]
        self.assertEqual(emitidos, [False, False, False, True] * 3)

    def test_mensaje_desconocido(self):
        with self.assertRaises(ValueError):
            nodo().recibir({"tipo": "Raro", "term": 0, "de": 1})


class TestVotar(unittest.TestCase):
    def test_concede_el_primero_y_niega_al_segundo(self):
        n = nodo(5)
        r = n.recibir(pedir(1, 1))
        self.assertEqual(r, [(1, {"tipo": "VotoResp", "term": 1, "de": 0, "concedido": True})])
        self.assertEqual(n.voto, 1)
        self.assertFalse(n.recibir(pedir(1, 2))[0][1]["concedido"])
        self.assertEqual(n.voto, 1)

    def test_repite_el_voto_al_mismo_candidato(self):
        n = nodo()
        self.assertTrue(n.recibir(pedir(1, 1))[0][1]["concedido"])
        self.assertTrue(n.recibir(pedir(1, 1))[0][1]["concedido"])

    def test_term_menor_se_rechaza_y_se_informa_el_propio(self):
        n = nodo()
        n.recibir(agregar(5, 1))
        r = n.recibir(pedir(3, 2))[0][1]
        self.assertEqual((r["concedido"], r["term"]), (False, 5))
        self.assertEqual(n.term, 5)

    def test_term_mayor_borra_voto_previo(self):
        n = nodo()
        n.recibir(pedir(1, 1))
        r = n.recibir(pedir(2, 2))[0][1]
        self.assertTrue(r["concedido"])
        self.assertEqual((n.term, n.voto), (2, 2))

    def test_log_desactualizado_no_recibe_voto(self):
        n = nodo(5)
        n.recibir(agregar(2, 1, 0, 0, [(1, "a"), (2, "b")]))
        casos = [((3, 1, 5, 1), False),     # term mayor, pero ultimo_term 1 < 2 (aunque log mas largo)
                 ((4, 2, 1, 2), False),     # mismo ultimo_term, log mas corto
                 ((5, 3, 2, 2), True),      # igual de al dia
                 ((6, 4, 1, 3), True)]      # ultimo_term mayor gana aunque sea mas corto
        for (term, de, idx, t), esperado in casos:
            r = n.recibir(pedir(term, de, idx, t))[0][1]
            self.assertEqual(r["concedido"], esperado, (term, de, idx, t))

    def test_el_voto_sobrevive_a_un_reinicio(self):
        n = nodo()
        n.recibir(pedir(4, 1))
        n.reiniciar()
        self.assertFalse(n.recibir(pedir(4, 2))[0][1]["concedido"])
        self.assertTrue(n.recibir(pedir(4, 1))[0][1]["concedido"])

    def test_conceder_voto_reinicia_el_temporizador(self):
        n = nodo(limite=10)
        for _ in range(9):
            n.tick()
        n.recibir(pedir(1, 1))
        for _ in range(9):
            n.tick()
        self.assertEqual(n.estado, "seguidor")

    def test_negar_voto_no_reinicia_el_temporizador(self):
        n = nodo(limite=10)
        n.recibir(pedir(1, 1))
        for _ in range(5):
            n.tick()
        n.recibir(pedir(1, 2))                  # negado
        for _ in range(5):
            n.tick()
        self.assertEqual(n.estado, "candidato")


class TestAgregarEntradas(unittest.TestCase):
    def test_rechaza_term_menor(self):
        n = nodo()
        n.recibir(agregar(3, 1))
        r = n.recibir(agregar(2, 2, entradas=[(2, "x")]))[0][1]
        self.assertFalse(r["exito"])
        self.assertEqual(r["term"], 3)
        self.assertEqual(n.log, [])
        self.assertEqual(n.lider, 1)

    def test_prev_fuera_del_log(self):
        n = nodo()
        n.recibir(agregar(1, 1, 0, 0, [(1, "a")]))
        r = n.recibir(agregar(1, 1, 3, 1, [(1, "d")]))[0][1]
        self.assertEqual((r["exito"], r["match_idx"]), (False, 1))
        self.assertEqual(n.log, [(1, "a")])

    def test_prev_con_term_distinto(self):
        n = nodo()
        n.recibir(agregar(1, 1, 0, 0, [(1, "a"), (1, "b")]))
        r = n.recibir(agregar(2, 2, 2, 2, [(2, "x")]))[0][1]
        self.assertEqual((r["exito"], r["match_idx"]), (False, 1))
        self.assertEqual(n.log, [(1, "a"), (1, "b")])

    def test_agrega_y_responde_match(self):
        n = nodo()
        r = n.recibir(agregar(1, 1, 0, 0, [(1, "a"), (1, "b")]))[0]
        self.assertEqual(r[0], 1)
        self.assertEqual((r[1]["exito"], r[1]["match_idx"], r[1]["tipo"]), (True, 2, "AgregarResp"))
        self.assertEqual(n.log, [(1, "a"), (1, "b")])

    def test_conflicto_trunca_el_sufijo(self):
        n = nodo()
        n.recibir(agregar(1, 1, 0, 0, [(1, "a"), (1, "b"), (1, "c")]))
        r = n.recibir(agregar(2, 2, 1, 1, [(2, "x")]))[0][1]
        self.assertTrue(r["exito"])
        self.assertEqual(n.log, [(1, "a"), (2, "x")])

    def test_mensaje_viejo_no_trunca_lo_ya_replicado(self):
        n = nodo()
        n.recibir(agregar(1, 1, 0, 0, [(1, "a"), (1, "b"), (1, "c")]))
        r = n.recibir(agregar(1, 1, 0, 0, [(1, "a")]))[0][1]      # retrasado y mas corto
        self.assertTrue(r["exito"])
        self.assertEqual(r["match_idx"], 1)
        self.assertEqual(n.log, [(1, "a"), (1, "b"), (1, "c")])

    def test_idempotente(self):
        n = nodo()
        m = agregar(1, 1, 0, 0, [(1, "a"), (1, "b")], commit=2)
        for _ in range(3):
            n.recibir(m)
        self.assertEqual((n.log, n.commit_index, n.aplicados), ([(1, "a"), (1, "b")], 2, ["a", "b"]))

    def test_commit_limitado_a_lo_que_ya_coincide(self):
        n = nodo()
        n.recibir(agregar(1, 1, 0, 0, [(1, "a")], commit=5))
        self.assertEqual((n.commit_index, n.aplicados), (1, ["a"]))        # no pasa de lo verificado

    def test_el_commit_nunca_retrocede(self):
        n = nodo()
        n.recibir(agregar(1, 1, 0, 0, [(1, "a"), (1, "b")], commit=2))
        n.recibir(agregar(1, 1, 0, 0, [(1, "a")], commit=0))
        self.assertEqual(n.commit_index, 2)

    def test_aplica_en_orden(self):
        n = nodo()
        n.recibir(agregar(1, 1, 0, 0, [(1, "a"), (1, "b"), (1, "c")], commit=1))
        self.assertEqual(n.aplicados, ["a"])
        n.recibir(agregar(1, 1, 3, 1, [], commit=3))
        self.assertEqual(n.aplicados, ["a", "b", "c"])

    def test_entradas_son_tuplas(self):
        n = nodo()
        n.recibir(agregar(1, 1, 0, 0, [[1, "a"]]))
        self.assertEqual(n.log, [(1, "a")])


class TestLiderNodo(unittest.TestCase):
    def test_proponer_en_seguidor(self):
        self.assertIsNone(nodo().proponer("x"))

    def test_proponer_agrega_y_replica_en_el_latido(self):
        n = hacer_lider(nodo(5, limite=3, latido=2))
        self.assertEqual(n.proponer("a"), 1)
        self.assertEqual(n.proponer("b"), 2)
        self.assertEqual(n.log, [(n.term, "a"), (n.term, "b")])
        n.tick()
        salida = n.tick()
        self.assertEqual(len(salida), 4)
        for _, m in salida:
            self.assertEqual((m["prev_idx"], m["entradas"]), (0, [(n.term, "a"), (n.term, "b")]))

    def test_confirma_con_mayoria_y_aplica(self):
        n = hacer_lider(nodo(5, limite=3))
        n.proponer("a")
        n.recibir(resp(n.term, 1, True, 1))
        self.assertEqual(n.commit_index, 0)                 # lider + 1 = 2 de 5
        n.recibir(resp(n.term, 2, True, 1))
        self.assertEqual((n.commit_index, n.aplicados), (1, ["a"]))

    def test_respuesta_duplicada_o_retrasada_no_confunde(self):
        n = hacer_lider(nodo(5, limite=3))
        n.proponer("a"), n.proponer("b")
        n.recibir(resp(n.term, 1, True, 2))
        n.recibir(resp(n.term, 1, True, 1))                 # retrasada: no baja el match
        n.recibir(resp(n.term, 1, True, 2))
        self.assertEqual(n.commit_index, 0)                 # sigue siendo 1 de 5 + lider
        n.recibir(resp(n.term, 2, True, 2))
        self.assertEqual(n.commit_index, 2)

    def test_retrocede_y_reenvia_tras_un_rechazo(self):
        n = nodo(limite=3)
        n.recibir(agregar(1, 1, 0, 0, [(1, "a"), (1, "b"), (1, "c"), (1, "d")]))
        hacer_lider(n)                                      # siguiente = 5 para cada seguidor
        salida = n.recibir(resp(n.term, 1, False, 1))       # el seguidor solo tiene 1 entrada
        self.assertEqual(len(salida), 1)
        dst, m = salida[0]
        self.assertEqual((dst, m["prev_idx"], m["prev_term"]), (1, 1, 1))
        self.assertEqual([c for _, c in m["entradas"]], ["b", "c", "d"])

    def test_rechazo_sin_pista_retrocede_de_uno_en_uno(self):
        n = nodo(limite=3)
        n.recibir(agregar(1, 1, 0, 0, [(1, "a"), (1, "b"), (1, "c")]))
        hacer_lider(n)                                      # siguiente = 4
        for esperado in (2, 1, 0):
            salida = n.recibir(resp(n.term, 2, False, 99))   # pista enorme: se usa siguiente - 1
            self.assertEqual(salida[0][1]["prev_idx"], esperado)

    def test_rechazo_sucesivo_nunca_baja_de_cero(self):
        n = hacer_lider(nodo(limite=3))
        n.proponer("a")
        for _ in range(5):
            salida = n.recibir(resp(n.term, 1, False, 0))
            self.assertEqual(salida[0][1]["prev_idx"], 0)
            self.assertEqual([c for _, c in salida[0][1]["entradas"]], ["a"])

    def test_ignora_respuestas_de_otro_term(self):
        n = hacer_lider(nodo(limite=3))
        n.proponer("a")
        self.assertEqual(n.recibir(resp(n.term - 1, 1, True, 1)), [])
        self.assertEqual(n.commit_index, 0)

    def test_solo_confirma_entradas_del_term_actual(self):
        # Figura 8 de Raft: replicar una entrada ANTIGUA en mayoria no basta para confirmarla.
        n = nodo(3, limite=3)
        n.recibir(agregar(2, 1, 0, 0, [(2, "vieja")]))              # entrada del term 2
        hacer_lider(n)                                              # ahora lider en un term > 2
        self.assertGreater(n.term, 2)
        n.recibir(resp(n.term, 1, True, 1))                         # replicada en mayoria...
        self.assertEqual(n.commit_index, 0)                         # ...pero NO se confirma
        n.proponer("nueva")
        n.recibir(resp(n.term, 1, True, 2))                         # al confirmar la nueva arrastra la vieja
        self.assertEqual((n.commit_index, n.aplicados), (2, ["vieja", "nueva"]))

    def test_nuevo_lider_empieza_replicando_desde_su_final(self):
        n = nodo(3, limite=3)
        n.recibir(agregar(1, 1, 0, 0, [(1, "a"), (1, "b")]))
        salida = hacer_lider(n).tick() or []
        n2 = nodo(3, limite=3)
        n2.recibir(agregar(1, 1, 0, 0, [(1, "a"), (1, "b")]))
        for _ in range(3):
            n2.tick()
        s = n2.recibir(voto(n2.term, 1))
        self.assertEqual(n2.estado, "lider")
        for _, m in s:
            self.assertEqual((m["prev_idx"], m["prev_term"], m["entradas"]), (2, 1, []))


class TestReinicio(unittest.TestCase):
    def test_conserva_lo_persistente_y_pierde_lo_volatil(self):
        n = nodo()
        n.recibir(agregar(3, 1, 0, 0, [(2, "a"), (3, "b")], commit=2))
        n.recibir(pedir(4, 2, idx=2, t=3))               # al dia: recibe el voto
        n.reiniciar()
        self.assertEqual((n.term, n.voto, n.log), (4, 2, [(2, "a"), (3, "b")]))
        self.assertEqual((n.estado, n.lider, n.commit_index, n.aplicados), ("seguidor", None, 0, []))

    def test_reaplica_cuando_el_lider_informa_el_commit(self):
        n = nodo()
        n.recibir(agregar(1, 1, 0, 0, [(1, "a"), (1, "b")], commit=2))
        n.reiniciar()
        n.recibir(agregar(1, 1, 2, 1, [], commit=2))
        self.assertEqual(n.aplicados, ["a", "b"])

    def test_lider_reiniciado_deja_de_serlo(self):
        n = hacer_lider(nodo(limite=3))
        n.reiniciar()
        self.assertEqual(n.estado, "seguidor")
        self.assertIsNone(n.proponer("x"))


# ============================================================ cluster completo
class TestCluster(unittest.TestCase):
    def test_se_elige_un_lider(self):
        for semilla in range(10):
            c = Cluster(3, semilla)
            self.assertTrue(c.correr_hasta(lambda: c.lider() is not None, 150), semilla)
            c.correr(20)
            self.assertEqual(len(c.lideres()), 1)
            term = c.lider().term
            self.assertTrue(all(n.term == term and n.lider == c.lider().id for n in c.vivos()))

    def test_term_estable_con_latidos(self):
        c = Cluster(5, 3)
        c.correr_hasta(lambda: c.lider() is not None)
        t = c.lider().term
        c.correr(400)
        self.assertEqual((c.lider().term, len(c.lideres())), (t, 1))

    def test_replicacion_a_todos(self):
        c = Cluster(5, 1)
        c.correr_hasta(lambda: c.lider() is not None)
        for i in range(10):
            self.assertIsNotNone(c.proponer(f"cmd{i}"))
        c.correr(40)
        esperado = [f"cmd{i}" for i in range(10)]
        self.assertTrue(all(n.aplicados == esperado for n in c.vivos()))

    def test_caida_del_lider(self):
        c = Cluster(5, 2)
        c.correr_hasta(lambda: c.lider() is not None)
        for i in range(3):
            c.proponer(f"a{i}")
        c.correr(30)
        viejo = c.lider()
        c.caer(viejo.id)
        self.assertTrue(c.correr_hasta(lambda: c.lider() is not None and c.lider().id != viejo.id, 200))
        self.assertGreater(c.lider().term, viejo.term)
        c.proponer("b")
        c.correr(40)
        for n in c.vivos():
            self.assertEqual(n.aplicados, ["a0", "a1", "a2", "b"])

    def test_el_lider_antiguo_vuelve_y_se_pone_al_dia(self):
        c = Cluster(3, 4)
        c.correr_hasta(lambda: c.lider() is not None)
        viejo = c.lider()
        c.caer(viejo.id)
        c.correr_hasta(lambda: c.lider() is not None and c.lider().id != viejo.id)
        for i in range(5):
            c.proponer(f"x{i}")
        c.correr(30)
        c.levantar(viejo.id)
        c.correr(60)
        self.assertEqual(viejo.estado, "seguidor")
        self.assertEqual(viejo.aplicados, [f"x{i}" for i in range(5)])
        self.assertEqual(viejo.log, c.lider().log)

    def test_minoria_aislada_no_confirma_y_luego_se_sobrescribe(self):
        c = Cluster(5, 5)
        c.correr_hasta(lambda: c.lider() is not None)
        c.proponer("comun")
        c.correr(30)
        viejo = c.lider()
        c.aislar(viejo.id)
        self.assertEqual(viejo.proponer("perdido-1"), 2)
        viejo.proponer("perdido-2")
        c.correr(40)
        self.assertEqual(viejo.commit_index, 1)                      # sin mayoria no confirma
        self.assertEqual(viejo.aplicados, ["comun"])
        nuevo = max((n for n in c.vivos() if n.id != viejo.id and n.estado == "lider"), key=lambda n: n.term)
        nuevo.proponer("ganador")
        c.correr(30)
        self.assertEqual(nuevo.aplicados, ["comun", "ganador"])
        c.curar()
        c.correr(60)
        self.assertEqual(viejo.estado, "seguidor")
        self.assertEqual(viejo.aplicados, ["comun", "ganador"])
        self.assertNotIn("perdido-1", [cmd for _, cmd in viejo.log])

    def test_sin_quorum_no_hay_progreso_y_se_recupera(self):
        c = Cluster(5, 6)
        c.correr_hasta(lambda: c.lider() is not None)
        c.proponer("a")
        c.correr(30)
        vivos = [n.id for n in c.vivos()]
        lider = c.lider().id
        otros = [i for i in vivos if i != lider]
        for i in otros[:3]:
            c.caer(i)
        c.correr(100)
        if c.lider() is not None:
            c.proponer("sin-quorum")
        c.correr(60)
        self.assertTrue(all(n.commit_index <= 1 for n in c.vivos()))
        for i in otros[:3]:
            c.levantar(i)
        self.assertTrue(c.correr_hasta(lambda: c.lider() is not None))
        c.proponer("b")
        c.correr(80)
        self.assertTrue(all(n.aplicados[-1] == "b" and n.aplicados[0] == "a" for n in c.vivos()))

    def test_particion_en_dos_mitades_solo_la_mayoria_progresa(self):
        c = Cluster(5, 7)
        c.correr_hasta(lambda: c.lider() is not None)
        c.particionar({0, 1})                                # minoria 0,1 / mayoria 2,3,4
        c.correr(120)
        mayoria = [n for n in c.vivos() if n.id in (2, 3, 4) and n.estado == "lider"]
        self.assertEqual(len(mayoria), 1)
        mayoria[0].proponer("m")
        for n in c.vivos():
            if n.id in (0, 1) and n.estado == "lider":
                n.proponer("minoria")
        c.correr(40)
        self.assertEqual(mayoria[0].aplicados, ["m"])
        self.assertTrue(all(n.aplicados == [] for n in c.vivos() if n.id in (0, 1)))
        c.curar()
        c.correr(100)
        self.assertTrue(all(n.aplicados == ["m"] for n in c.vivos()))

    def test_red_con_perdida_de_mensajes(self):
        for semilla in range(5):
            c = Cluster(5, semilla, perdida=0.2)
            self.assertTrue(c.correr_hasta(lambda: c.lider() is not None, 400))
            for i in range(5):
                while c.proponer(f"c{i}") is None:
                    c.correr(5)
                c.correr(10)
            c.correr(200)
            self.assertTrue(c.correr_hasta(lambda: all(len(n.aplicados) >= 5 for n in c.vivos()), 600), semilla)
            self.assertEqual(c.lider().aplicados[:5], [f"c{i}" for i in range(5)])

    def test_el_dos_por_tres_basta(self):
        c = Cluster(3, 8)
        c.correr_hasta(lambda: c.lider() is not None)
        seguidor = next(n.id for n in c.vivos() if n.estado != "lider")
        c.caer(seguidor)
        c.proponer("x")
        c.correr(30)
        self.assertEqual(c.lider().aplicados, ["x"])


class TestSeguridadAleatoria(unittest.TestCase):
    """Cada ``paso`` del arnes verifica las invariantes; aqui solo se genera el caos."""

    def caos(self, semilla, n=5, ticks=700, perdida=0.1):
        c = Cluster(n, semilla, perdida=perdida)
        rnd = random.Random(semilla + 77)
        enviados = 0
        for _ in range(ticks):
            r = rnd.random()
            if r < 0.02:
                c.caer(rnd.randrange(n))
            elif r < 0.05:
                c.levantar(rnd.randrange(n))
            elif r < 0.07:
                c.aislar(rnd.randrange(n))
            elif r < 0.09:
                c.particionar(set(rnd.sample(range(n), rnd.randint(1, n // 2))))
            elif r < 0.13:
                c.curar()
            elif r < 0.30:
                lider = c.lider()
                if lider is not None:
                    lider.proponer(f"c{enviados}")
                    enviados += 1
            c.paso()
        return c

    def test_invariantes_bajo_caos(self):
        for semilla in range(25):
            self.caos(semilla)

    def test_invariantes_con_tres_nodos(self):
        for semilla in range(15):
            self.caos(100 + semilla, n=3, ticks=500)

    def test_se_recupera_tras_el_caos(self):
        for semilla in range(8):
            c = self.caos(200 + semilla)
            for i in range(5):
                c.levantar(i)
            c.curar()
            c.perdida = 0.0
            # Sin no-op inicial, un lider nuevo NO confirma entradas de terms anteriores (Figura 8) ni
            # pisa los sufijos divergentes hasta que recibe una propuesta de su propio term.
            c.correr(200)                          # red sana: se asienta un unico lider vigente
            self.assertEqual(len(c.lideres()), 1, semilla)
            idx = c.proponer("final")
            self.assertIsNotNone(idx)
            self.assertTrue(c.correr_hasta(lambda: all(n.aplicados and n.aplicados[-1] == "final"
                                                       for n in c.vivos()), 300), semilla)
            self.assertEqual(len({tuple(n.aplicados) for n in c.vivos()}), 1)


if __name__ == "__main__":
    unittest.main()
