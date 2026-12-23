"""Krampus sem spoiler (relato do Erick jogando, 22/12 03:14–03:15): o objetivo público da mesa entregava a
solução inteira desde o começo — a corrente forjada por atos, desfazê-los, a couraça, o Saco e a escolha final.

A régua: texto de jogador provoca, não explica. O objetivo profundo NÃO é só reescrito: ele nem está na lista
no começo. Ele é DESCOBERTO por observação, num momento específico da Caçada — a quebra do PRIMEIRO elo da
vila, quando a mesa vê a corrente reagir ao ato desfeito — e só então entra nos marcos e no nó do mapa, como o
mapa revela um lugar nomeado. O destino do Krampus segue a mesma régua: só aparece depois da couraça caída.
"""

from __future__ import annotations

from app import mesa_couraca as mc
from app.engine.npcs import liberar_pista, preparar_atores
from app.grupo_krampus import ID, KRAMPUS, ROTEIRO

ATO = KRAMPUS.atos[0]
NOMES = {"u1": "Ana", "u2": "Bia", "u3": "Caio"}
# O método, em fragmentos: nada disso pode aparecer em texto público antes da cena de observação.
PROIBIDO = ("forjaram a corrente", "desfaz", "couraça", "Saco")
NEUTRO_CORRENTE = "Chegar à orla do Círculo de Correntes"
PROFUNDO_CORRENTE = "Descobrir que atos da vila forjaram a corrente e desfazê-los"
NEUTRO_DESTINO = "A Pedra do Sino, no fim da noite"
PROFUNDO_DESTINO = "Decidir o destino do Krampus e do sino"


def _mundo(locais=("vila", "vila", "circulo")) -> dict:
    chefe = {"id": "krampus", "nome": "o Krampus", "final": True, "vida": 110, "vidaMax": 110, "ca": 19, "danoMod": 7,
             "ativo": False, "frente": "circulo"}
    herois = {uid: {"vida": 120, "vidaMax": 120, "local": local} for uid, local in zip(NOMES, locais)}
    mundo = {"roteiroId": ID, "inimigos": [chefe], "progressoConclusao": {k: False for k, _r, _t in ROTEIRO.markers},
             "grupo": {"herois": herois, "ordem": list(NOMES), "frentes": [list(f) for f in ATO.frentes], "n": 3},
             "pistas": [], "marcosConclusao": [{"id": k, "rotulo": r, "tipo": t} for k, r, t in ROTEIRO.markers]}
    preparar_atores(mundo, ROTEIRO.atores)
    return mundo


def _descobrir(mundo, ator_id, pistas=None):
    ator = next(a for a in mundo["segredos"]["atores"] if a["id"] == ator_id)
    for pista in pistas or [p["id"] for p in ator["pistas"]][:2]:
        liberar_pista(mundo, ator_id, pista)
    return ator


def _acao(mundo, dados, uid, texto, intent=None, resultado=None, rodada=1):
    rolagem = {"tipo": "teste", "resultado": resultado} if resultado else None
    return mc.apos_acao(mundo, dados, ATO, uid, NOMES, texto, intent or {"tipo": "pericia"}, {"rolagem": rolagem}, rodada)


def _nos_do_mapa(mundo=None):
    from app.mapas import mapa_da_missao

    mapa = mapa_da_missao(ID, mundo) if mundo is not None else mapa_da_missao(ID)
    return {n["id"]: n for n in mapa["nos"]}


# --------------------------------------------------------------------------- o começo: nada do método


def test_payload_publico_inicial_nao_entrega_o_metodo():
    from app.grupo_historias import historias_publicas
    from app.mapas import objetivo_do_marco

    publica = next(h for h in historias_publicas() if h["id"] == ID)
    partes = [KRAMPUS.objective, ROTEIRO.objective, publica["objetivo"],
              *[a["resumo"] for a in publica["listaAtos"]]]
    partes += [objetivo_do_marco(ID, chave, rotulo) for chave, rotulo, _t in ROTEIRO.markers]
    partes += [n["titulo"] for n in _nos_do_mapa().values()]
    texto = "\n".join(partes)
    for termo in PROIBIDO:
        assert termo not in texto, f"spoiler no payload inicial: {termo!r}"
    # No lugar do método, o gancho: os sinos, as crianças, o rumor de que ferro não o fere.
    assert "dobram sozinhos" in KRAMPUS.objective and "ferro não o fere" in KRAMPUS.objective
    assert "trazer as crianças de volta" in ROTEIRO.objective
    # E os dois nós guardados mostram os textos neutros (um caminho, um lugar): nos marcos e, quando o nó
    # da corrente vira o objetivo atual do mapa (a névoa só o revela aí), no título dele.
    assert objetivo_do_marco(ID, "couracaRompida", "") == NEUTRO_CORRENTE
    assert objetivo_do_marco(ID, "destinoDoKrampus", "") == NEUTRO_DESTINO
    mundo = _mundo()
    mundo["progressoConclusao"]["levadaTestemunhada"] = True
    assert _nos_do_mapa(mundo)["obj-couracaRompida"]["titulo"] == NEUTRO_CORRENTE


# --------------------------------------------------------------------------- a cena de observação


def test_primeiro_elo_da_vila_revela_o_objetivo_pela_observacao():
    from app.mapas import mapa_da_missao, objetivo_do_marco

    mundo, dados = _mundo(), {}
    _descobrir(mundo, "elo_sino")
    linhas = _acao(mundo, dados, "u1", "Pego o badalo no baú e devolvo o badalo ao sino da capela, e toco.", rodada=4)
    est = mc.estado(dados)
    assert est["quebrados"] == ["sino"] and est["revelado"] is True and est["reveladoRodada"] == 4
    assert mundo["correnteRevelada"] is True
    # A linha de observação sai junto da quebra, no apos_acao: ele cambaleia e segura a corrente.
    assert any("cambaleia" in linha and "elo a menos" in linha for linha in linhas)
    # O payload seguinte mostra o objetivo profundo no marco e no nó do mapa (com a levada cumprida, o nó
    # da corrente é o objetivo atual e sai da névoa).
    progresso = mundo["progressoConclusao"]
    # Com a contagem da corrente (Elos do Egoísmo, 22/12): quantos elos ainda seguram, sem o método.
    contado = PROFUNDO_CORRENTE + " (faltam 4 de 5 elos)"
    assert objetivo_do_marco(ID, "couracaRompida", "", progresso, mundo) == contado
    progresso["levadaTestemunhada"] = True
    nos = {n["id"]: n for n in mapa_da_missao(ID, mundo)["nos"]}
    assert nos["obj-couracaRompida"]["titulo"] == contado
    # O narrador recebe o beat da cena NAQUELA rodada — e em nenhuma outra.
    assert "CENA DE OBSERVAÇÃO NESTA RODADA: A PRIMEIRA PARTIDA" in mc.contexto(ATO, dados, NOMES, rodada=4)
    assert "CENA DE OBSERVAÇÃO" not in mc.contexto(ATO, dados, NOMES, rodada=5)
    # O segundo elo da vila não repete a cena.
    _descobrir(mundo, "elo_pao")
    linhas2 = _acao(mundo, dados, "u2", "Abro o celeiro e reparto o pão na praça.", rodada=5)
    assert not any("cambaleia" in linha for linha in linhas2)


def test_elo_forjado_pela_mesa_nao_revela_nada():
    mundo, dados = _mundo(), {}
    _acao(mundo, dados, "u1", "Saio saqueando as casas vazias da vila.")
    _acao(mundo, dados, "u1", "Devolvo tudo o que saqueamos às casas da vila.")
    est = mc.estado(dados)
    assert est["mesaQuebrados"] == ["saque"]  # o elo da mesa partiu...
    assert not est.get("revelado") and not mundo.get("correnteRevelada")  # ...mas a cena não é essa


# --------------------------------------------------------------------------- o destino, na mesma régua


def test_destino_so_aparece_depois_da_couraca_cair():
    from app.mapas import objetivo_do_marco

    mundo = _mundo()
    progresso = mundo["progressoConclusao"]
    # Nem com a corrente já revelada: o destino continua um lugar, não uma decisão anunciada. (O nó visitado
    # sai da névoa e mostra o título: é esse texto que está sob a régua.)
    mundo["correnteRevelada"] = True
    mundo["locaisVisitados"] = ["obj-destinoDoKrampus"]
    assert objetivo_do_marco(ID, "destinoDoKrampus", "", progresso, mundo) == NEUTRO_DESTINO
    assert _nos_do_mapa(mundo)["obj-destinoDoKrampus"]["titulo"] == NEUTRO_DESTINO
    progresso["couracaRompida"] = True
    assert objetivo_do_marco(ID, "destinoDoKrampus", "", progresso, mundo) == PROFUNDO_DESTINO
    assert _nos_do_mapa(mundo)["obj-destinoDoKrampus"]["titulo"] == PROFUNDO_DESTINO
