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
    # No lugar do método, o gancho: os sinos, as crianças, as lendas e o "ele sempre volta". O rumor "ferro não o
    # fere" saiu da sinopse (23/12): entregava, antes de jogar, que o dano não o derruba.
    assert "dobram sozinhos" in KRAMPUS.objective and "sempre volta" in KRAMPUS.objective
    assert "ferro" not in KRAMPUS.objective and "não o fere" not in KRAMPUS.objective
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


# --------------------------------------------------------------------------- a apresentação antes de jogar (23/12)
# Sinopse, cartão, painel e banner não entregam o que a mesa só descobre jogando: quem é o chefe, como enfraquecê-lo
# e o que a recompensa conta da noite. Só texto e apresentação: o motor, a escala e os elos não mudaram.

CHEFE = ("Krampus",)


def _cartao():
    from app.grupo_historias import historias_publicas

    return next(h for h in historias_publicas() if h["id"] == ID)


def test_cartao_nao_diz_quem_e_o_chefe_nem_mostra_a_figura():
    cartao = _cartao()
    assert cartao["chefe"] == "desconhecido"
    # Nenhum texto do cartão (sinopse, lugar, noites, marcos, recompensa) nomeia o chefe nem o método.
    textos = [cartao["titulo"], cartao["lugar"], cartao["objetivo"], *cartao["nomesAtos"], *cartao["marcos"],
              *[a["titulo"] for a in cartao["listaAtos"]], *[a["resumo"] for a in cartao["listaAtos"]],
              *cartao["recompensa"]["itens"]]
    texto = "\n".join(textos)
    for termo in (*CHEFE, *PROIBIDO, "corrente", "elo"):
        assert termo not in texto, f"spoiler no cartão: {termo!r}"
    # O banner é a gravura da vila na noite (sinos, lua, candeia), não a pintura com o rosto dele.
    for banner in (cartao["banner"], *[a["banner"] for a in cartao["listaAtos"]]):
        assert "imagem" not in banner
        assert banner["motivos"] == ["sino", "lua", "chama"] and banner["cena"] == "cidade"


def test_pintura_do_krampus_fica_guardada_e_as_outras_campanhas_seguem_iguais():
    from app.banners import IMAGENS, PINTURAS_GUARDADAS, banner
    from app.grupo_historias import HISTORIAS, historias_publicas

    # O arquivo segue registrado (pintura e licença ficam no repositório): só não sai no banner.
    assert "grupo-krampus" in IMAGENS and "grupo-krampus" in PINTURAS_GUARDADAS
    assert "imagem" not in banner("grupo-krampus")
    # As outras campanhas: pintura no cartão e o nome do inimigo final em "Chefe final", como antes.
    for h in historias_publicas():
        if h["id"] == ID:
            continue
        assert h["banner"].get("imagem"), h["id"]
        assert h["chefe"] == HISTORIAS[h["id"]].atos[-1].script.final_enemy[1], h["id"]


def test_marcos_do_cartao_sao_objetivos_neutros_e_sem_mapa_seguem_os_rotulos():
    from app.grupo_historias import HISTORIAS, historias_publicas

    assert _cartao()["marcos"] == ["Seguir os sinos da encosta antes que ele leve mais alguém", NEUTRO_CORRENTE,
                                   "Descobrir o que espera no centro do Círculo de Correntes", NEUTRO_DESTINO]
    for h in historias_publicas():
        if h["id"] != ID:
            assert h["marcos"] == [r for ato in HISTORIAS[h["id"]].atos for _c, r, _t in ato.script.markers], h["id"]


def test_recompensa_nao_conta_a_noite_antes_da_hora():
    from app.items import ITEMS, catalogo_publico

    descricao = ITEMS[KRAMPUS.recompensa_item]["descricao"]
    for termo in (*CHEFE, "corrente", "couraça", "elo", "coisa boa"):
        assert termo not in descricao, f"a recompensa entrega: {termo!r}"
    # O catálogo de itens é público: a mesma descrição é a que sai lá.
    publico = next(i for i in catalogo_publico()["itens"] if i["id"] == KRAMPUS.recompensa_item)
    assert publico["descricao"] == descricao


def _painel(mundo):
    """Os marcos como o painel Missão da mesa os mostra (app/grupo_mesa.py): objetivo e "falta" do marco aberto."""
    from app.mapas import falta_guardada, objetivo_do_marco
    from app.story_progresso import falta_do_marco

    progresso = mundo["progressoConclusao"]
    return {m["id"]: (objetivo_do_marco(ID, m["id"], m["rotulo"], progresso, mundo),
                      falta_guardada(ID, m["id"], progresso, mundo) or falta_do_marco(mundo, m, progresso))
            for m in mundo["marcosConclusao"]}


def test_painel_nao_nomeia_o_chefe_antes_de_ele_se_mostrar():
    mundo = _mundo()
    painel = _painel(mundo)
    texto = "\n".join(f"{o} {f}" for o, f in painel.values())
    for termo in (*CHEFE, *PROIBIDO):
        assert termo not in texto, f"spoiler no painel da rodada 1: {termo!r}"
    assert painel["krampusSuperado"] == ("Descobrir o que espera no centro do Círculo de Correntes",
                                        "chegar ao centro do Círculo e encarar o que espera lá")
    # O nó do mapa, quando vira o objetivo atual, mostra o mesmo texto neutro.
    mundo["progressoConclusao"].update(levadaTestemunhada=True, couracaRompida=True)
    assert _nos_do_mapa(mundo)["obj-krampusSuperado"]["titulo"] == "Descobrir o que espera no centro do Círculo de Correntes"


def test_painel_nomeia_o_chefe_depois_da_cena_de_observacao():
    mundo, dados = _mundo(), {}
    _descobrir(mundo, "elo_sino")
    _acao(mundo, dados, "u1", "Pego o badalo no baú e devolvo o badalo ao sino da capela, e toco.", rodada=4)
    assert mundo["correnteRevelada"] is True
    # A linha de observação já disse "o Krampus cambaleia": daí em diante o painel diz o nome e o falta do motor.
    assert _painel(mundo)["krampusSuperado"] == ("Enfrentar o Krampus no Círculo de Correntes", "superar o Krampus")
    # Marco cumprido: nenhum falta, nem o guardado.
    mundo["progressoConclusao"]["krampusSuperado"] = True
    assert _painel(mundo)["krampusSuperado"][1] == ""


def test_pre_jogo_campanhas_sem_chefe_marcos_ou_arte_futura():
    import json

    from app.aventuras import catalogo
    from app.grupo_historias import HISTORIAS

    dados = catalogo()
    indice = {i["id"]: i for i in dados["itens"] if i["tipo"] == "campanha"}
    assert set(indice) == set(HISTORIAS)
    for item in dados["campanhas"]:
        campanha = HISTORIAS[item["id"]]
        assert "chefe" not in item and "marcos" not in item
        texto = json.dumps([item, indice[item["id"]]], ensure_ascii=False).casefold()
        final = campanha.atos[-1].script.final_enemy
        if final:
            assert final[1].casefold() not in texto, item["id"]
        for ato in campanha.atos:
            for _, rotulo, _ in ato.script.markers:
                assert rotulo.casefold() not in texto, item["id"]
        assert item["nomesAtos"] == [a["titulo"] for a in indice[item["id"]]["atos"]]
        for n, noite in enumerate(item["listaAtos"][1:], 2):
            assert noite["titulo"] == f"Noite {n}" and noite["resumo"] == "Por descobrir."
            assert noite["banner"]["fechado"] and "imagem" not in noite["banner"]


def test_pre_jogo_missoes_sem_nome_do_inimigo_final():
    import asyncio
    import json

    import httpx

    from app.config import Settings
    from app.factory import create_app
    from app.missions import CATALOG
    from app.previa import OBJETIVOS

    async def catalogo():
        app = create_app(Settings(database_path=":memory:", fake=True, moderation="off"))
        try:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
                return (await http.get("/api/missoes")).json()["missoes"]
        finally:
            app.state.store.close()

    itens = {item["id"]: item for item in asyncio.run(catalogo())}
    assert set(OBJETIVOS) <= set(CATALOG) <= set(itens)
    for chave, script in CATALOG.items():
        item = itens[chave]
        if script.final_enemy:
            assert script.final_enemy[1].casefold() not in json.dumps(item, ensure_ascii=False).casefold(), chave
        assert all("titulo" not in etapa for etapa in item["objetivos"])
        if chave in OBJETIVOS:
            assert all(etapa["objetivo"] == "Por descobrir." for etapa in item["objetivos"][1:])
