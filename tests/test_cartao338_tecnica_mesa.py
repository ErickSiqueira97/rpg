"""Cartão 338, instância da mesa (QA em produção, 31/12: Grande Contenção e Contenção Noite I, em grupo).

As técnicas da Alexandrina saíram narradas sem alvo, sem rolagem e sem custo (PE 17/17, sem curar e sem cobrar).

A barra de técnicas (348/360) escreve "Uso Mãos que Curam." para toda cura: `textoDaTecnica` nunca põe alvo em cura.
No solo, isso cura quem lança. Na mesa, com aliados, o motor pergunta em quem (cartão 150: sem alvo pergunta antes e
não cobra PE, item nem turno) e devolve a resposta com ``repetida``, sem rolar nem cobrar. O solo honra esse contrato
(resposta do motor, sem IA e sem gastar turno). O turno em grupo não honrava: a pergunta não chegava ao jogador, a
ação ia ao narrador como feita (a IA narrava a cura) e o turno era gasto.

Régua: nenhuma ação com custo ou rolagem resolve sem o motor registrar alvo, rolagem e débito — solo e mesa, no mesmo
caminho; a sala muda só a presença dos jogadores.
"""
import json

import pytest

from app.arvore import ORIGEM_PONTO, migrar
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.grupo_comum import _devolver, _visao
from app.plans import day_key
from app.story import Character
from app.techniques import TECNICAS, custo_pe
from test_campanha_pausa import _acao, _mundo, mesa  # noqa: F401 (fixture)

ATTRS = {"forca": 10, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 16}
CURA_DA_BARRA = "Uso Mãos que Curam."  # o texto exato que a barra escreve (static/tela-jogo.js, textoDaTecnica)
CURA_EM_MIM = "Uso Mãos que Curam em mim."
CUSTO = custo_pe(int(TECNICAS["fe_maos_curam"]["circulo"]))
VITAIS = {"vida": 8, "vidaMax": 20, "pe": 17, "peMax": 17, "energia": 17, "energiaMax": 17, "zona": "corpo",
          "condicoes": [], "inventario": []}
COMUM = {"npcs": [], "lugar": "Salão do Sino", "emCombate": True,
         "inimigos": [{"id": "eco", "nome": "Eco do Sino", "vida": 60, "vidaMax": 60, "ca": 10, "zona": "corpo",
                       "ativo": True}]}


def _devota_sheet(base: dict | None = None) -> dict:
    sheet = blank_sheet("devoto", ATTRS)
    sheet.update({"viaId": "fe"})
    sheet = migrar(sheet)["sheet"]
    sheet["arvore"]["nos"] = {"fe_maos_curam": {"origem": ORIGEM_PONTO, "em": 0},
                              "fe_lanca_luz": {"origem": ORIGEM_PONTO, "em": 0}}
    return {**(base or {}), **sheet}


def _alexandrina():
    return Character("c", "u", "Alexandrina", "Porto", "Devota", "", dict(ATTRS), _devota_sheet())


def _copia(d):
    return json.loads(json.dumps(d))


def _solo(texto, intent):
    res = resolve_action(character=_alexandrina(), world={**_copia(VITAIS), **_copia(COMUM)}, action=texto,
                         intent=dict(intent), seed="s", mode="missao", profile="normal", abertura=False, now=0)
    return res, res["mundo"]


def _mesa(texto, intent):
    mundo = _copia(COMUM)
    mundo["grupo"] = {"herois": {"a": _copia(VITAIS), "b": _copia(VITAIS)}, "ordem": ["a", "b"]}
    visao = _visao(mundo, mundo["grupo"]["herois"]["a"])
    visao.update(heroiChave="a", rodadaGrupo=1, aliadosDaMesa=[{"id": "b", "nome": "Bruno", "perto": True, "dePe": True}])
    res = resolve_action(character=_alexandrina(), world=visao, action=texto, intent=dict(intent), seed="g|1|a",
                         mode="missao", profile="normal", abertura=False, now=0)
    _devolver(mundo, "a", res["mundo"], "")
    return res, mundo["grupo"]["herois"]["a"]


# O árbitro (IA) pode ler a frase de qualquer jeito: o motor decide pela técnica citada.
INTENCOES = {
    "nenhum": {"tipo": "nenhum", "intencao": "nenhum"},
    "tecnica": {"tipo": "tecnica", "intencao": "tecnica"},
    "ataque": {"tipo": "ataque", "intencao": "atacar", "atributo": "forca", "alvo": "Eco do Sino"},
    "pericia": {"tipo": "pericia", "intencao": "teste", "pericia": "religiao", "atributo": "essencia"},
}


# ------------------------------------------------------------------ motor: solo × mesa, a mesma frase


@pytest.mark.parametrize("arbitro", INTENCOES)
def test_cura_com_alvo_rola_cobra_e_cura_igual_no_solo_e_na_mesa(arbitro):
    for agir in (_solo, _mesa):
        res, heroi = agir(CURA_EM_MIM, INTENCOES[arbitro])
        rolagem = res.get("rolagem") or {}
        assert rolagem.get("tipo") == "tecnica" and rolagem.get("custoPe") == CUSTO, (agir.__name__, res["linhas"])
        assert heroi["pe"] == 17 - CUSTO and heroi["vida"] > 8, (agir.__name__, res["linhas"])


@pytest.mark.parametrize("arbitro", INTENCOES)
def test_cura_da_barra_sem_alvo_no_solo_cura_quem_lanca(arbitro):
    res, heroi = _solo(CURA_DA_BARRA, INTENCOES[arbitro])
    assert (res.get("rolagem") or {}).get("custoPe") == CUSTO and heroi["pe"] == 17 - CUSTO and heroi["vida"] > 8


@pytest.mark.parametrize("arbitro", INTENCOES)
def test_cura_da_barra_sem_alvo_na_mesa_e_resposta_do_motor_sem_rolar_nem_cobrar(arbitro):
    """O motor pergunta em quem (cartão 150) e marca a resposta como ``repetida``: o contrato que o solo honra."""
    res, heroi = _mesa(CURA_DA_BARRA, INTENCOES[arbitro])
    assert res.get("rolagem") is None and res.get("repetida") is True, res["linhas"]
    assert heroi["pe"] == 17 and heroi["vida"] == 8
    assert any(linha.startswith("Em quem você usa Mãos que Curam?") for linha in res["linhas"]), res["linhas"]


@pytest.mark.parametrize("texto", ["Uso Lança de Luz contra o Eco do Sino.", "Uso Lança de Luz."])
@pytest.mark.parametrize("arbitro", INTENCOES)
def test_tecnica_de_ataque_rola_e_cobra_igual_no_solo_e_na_mesa(texto, arbitro):
    for agir in (_solo, _mesa):
        res, heroi = agir(texto, INTENCOES[arbitro])
        rolagem = res.get("rolagem") or {}
        assert rolagem.get("tipo") == "tecnica" and rolagem.get("resultado") in {"sucesso", "falha"}, res["linhas"]
        assert heroi["pe"] == 17 - rolagem["custoPe"] and rolagem["custoPe"] > 0, (agir.__name__, res["linhas"])


# ------------------------------------------------------------------ o turno em grupo (API), a mesa do QA


def _virar_devota(app, p, nome):
    store = app.state.store
    ficha = store.get_character(p[nome]["uid"], p[nome]["c"])
    ficha.sheet = _devota_sheet(ficha.sheet)
    store.update_character_sheet(ficha)


def _preparar(app, gid, p):
    """Ana é a Alexandrina do relatório (PE 17/17, ferida) em luta contra o Eco; Bia luta ao lado."""
    _virar_devota(app, p, "ana")
    mundo = _mundo(app, gid)
    mundo.update(_copia(COMUM))
    for nome in ("ana", "bia"):
        mundo["grupo"]["herois"][p[nome]["uid"]].update(_copia(VITAIS))
    with app.state.store._db:
        app.state.store._db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(mundo), gid))


def _ana(app, gid, p):
    return _mundo(app, gid)["grupo"]["herois"][p["ana"]["uid"]]


def _mensagens(app, gid, papel):
    return [r[0] for r in app.state.store._db.execute(
        "SELECT content FROM grupo_mensagens WHERE grupo_id = ? AND role = ? ORDER BY id", (gid, papel))]


def _rodada(app, gid):
    return int(app.state.store._db.execute("SELECT round FROM grupos WHERE id = ?", (gid,)).fetchone()[0])


def _pedidos_ao_narrador(app):
    return [m[-1]["content"] for _rota, m in app.state.gateway.calls if "RODADA" in (m[-1].get("content") or "")]


def _turnos(app, p, nome, clock):
    return app.state.store.daily_turns(p[nome]["uid"], day_key(clock.t, app.state.settings.day_offset_hours))


@pytest.mark.asyncio
async def test_mesa_cura_da_barra_sem_alvo_nao_e_narrada_pergunta_e_nao_gasta_turno(mesa):  # noqa: F811
    client, p, clock, app, gid = mesa
    _preparar(app, gid, p)
    rodada = _rodada(app, gid)
    narrados = len(_pedidos_ao_narrador(app))
    assert (await _acao(client, p, "ana", gid, texto=CURA_DA_BARRA)).status_code == 200
    r = await _acao(client, p, "bia", gid, texto="Ataco o Eco do Sino com a minha arma")
    assert r.status_code == 200, r.text
    assert _rodada(app, gid) == rodada + 1  # a rodada da Bia foi narrada
    ana = _ana(app, gid, p)
    # Nada de efeito sem registro: o PE e a vida da Alexandrina seguem iguais e não houve rolagem dela.
    assert ana["pe"] == 17 and ana["vida"] <= 8, ana
    assert (ana.get("ultimaRolagem") or {}).get("tipo") != "tecnica", ana.get("ultimaRolagem")
    # A pergunta do motor chega à mesa (antes ficava só no prompt do narrador).
    sistema = " ".join(_mensagens(app, gid, "sistema"))
    assert "Em quem você usa Mãos que Curam?" in sistema, sistema
    # O narrador não recebe a cura como ação feita: a IA não tem o que narrar dela.
    pedido = _pedidos_ao_narrador(app)[narrados:][-1]
    assert CURA_DA_BARRA not in pedido and "Ataco o Eco do Sino" in pedido, pedido
    # Como no solo, a resposta do motor não gasta o turno do dia; a da Bia gastou.
    assert _turnos(app, p, "ana", clock) == 0 and _turnos(app, p, "bia", clock) == 1


@pytest.mark.asyncio
async def test_mesa_so_respostas_do_motor_nao_chama_o_narrador_nem_passa_a_rodada(mesa):  # noqa: F811
    """Todos os prontos da rodada foram respondidos pelo motor: nada aconteceu, então nada é narrado nem gasto; as
    ações voltam para editar (como no solo, onde a pergunta volta ao campo sem gastar turno)."""
    client, p, clock, app, gid = mesa
    _preparar(app, gid, p)
    _virar_devota(app, p, "bia")
    rodada, narrados = _rodada(app, gid), len(_pedidos_ao_narrador(app))
    assert (await _acao(client, p, "ana", gid, texto=CURA_DA_BARRA)).status_code == 200
    assert (await _acao(client, p, "bia", gid, texto=CURA_DA_BARRA)).status_code == 200
    assert _rodada(app, gid) == rodada and len(_pedidos_ao_narrador(app)) == narrados
    for nome in ("ana", "bia"):
        heroi = _mundo(app, gid)["grupo"]["herois"][p[nome]["uid"]]
        assert heroi["pe"] == 17 and heroi["vida"] == 8, heroi
        assert _turnos(app, p, nome, clock) == 0
    prontos = app.state.store._db.execute(
        "SELECT COUNT(*) FROM grupo_acoes WHERE grupo_id = ? AND round = ? AND pronto = 1", (gid, rodada)).fetchone()[0]
    assert prontos == 0
    sistema = _mensagens(app, gid, "sistema")
    assert sum("Em quem você usa Mãos que Curam?" in linha for linha in sistema) == 2, sistema


@pytest.mark.asyncio
async def test_mesa_cura_com_alvo_rola_cobra_e_cura_como_no_solo(mesa):  # noqa: F811
    client, p, clock, app, gid = mesa
    _preparar(app, gid, p)
    assert (await _acao(client, p, "ana", gid, texto=CURA_EM_MIM)).status_code == 200
    assert (await _acao(client, p, "bia", gid, texto="Ataco o Eco do Sino com a minha arma")).status_code == 200
    ana = _ana(app, gid, p)
    assert ana["pe"] == 17 - CUSTO and ana["vida"] > 8, ana
    assert ana["ultimaRolagem"].get("tipo") == "tecnica" and ana["ultimaRolagem"].get("custoPe") == CUSTO
    assert _turnos(app, p, "ana", clock) == 1
