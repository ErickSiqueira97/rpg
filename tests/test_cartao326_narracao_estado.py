"""Cartão 326 (D7, playtest do Quati, 29/12): a narração só afirma o que o estado do jogo sustenta.

Os quatro casos do cartão, cada um na causa:
- consciente × inconsciente: a mesa em grupo entregava ao narrador um "protagonista" do solo de pé ("Vida: None/None",
  "Condições: nenhuma") ao lado do herói a 0 PV; agora cada herói vem com o estado dele e o caído é dito caído;
- cartão que voou não segue segurado: o objeto fora da mão não volta à mão na prosa (trava do inventário) e a mesa
  recebe a regra de que o estado vale sobre a cena anterior;
- quem está fora de cena não aparece presente: a trava de presença também vale para o NPC com segredo (Lucrécio);
- local do cabeçalho = local da cena: a narração que leva o herói a outro ponto do mapa sem o motor aceitar é
  contradição da cena (reescrita ou narração segura), não um local descartado em silêncio.
"""

import pytest

from app import memory as memoria
from app.local_da_cena import local_recusado
from app.mesa_contexto import REGRA_DA_MESA, linha_do_heroi, mundo_da_mesa
from app.sagas import ATO_1
from app.story import initial_world, validate_narrator_patch
from app.turno_etapas import ConferenciaCena
from tests import test_grupo_c5 as c5
from tests.test_grupo_c5 import mesa6  # noqa: F401
from tests.test_playtest_saga_1512 import heroi

CAIS = "Cais e tabernas de Véspera"


def _cicatriz(local=CAIS):
    world = initial_world(heroi(), ATO_1)
    world["local"] = local
    return world


# --------------------------------------------------------------------------- consciente × inconsciente (mesa)
@pytest.mark.asyncio
async def test_mesa_entrega_o_heroi_caido_como_caido_e_sem_protagonista_do_solo(mesa6, monkeypatch):  # noqa: F811
    client, p, app = mesa6
    nomes = c5.NOMES[:2]
    gid, _m = await c5._comecar(client, p, "grupo-provas-dos-novatos", nomes)
    w, _d, _a = c5._mundo(app, gid)
    caida = p[nomes[0]]["uid"]
    w["grupo"]["herois"][caida]["vida"] = 0
    c5._gravar(app, gid, w)
    # A caída age na rodada e rola contra a morte com o dado de verdade: num 20 natural (1 em 20) ela volta com 1 PV e o
    # teste caía no CI ("vida 1/9"). O teste é sobre o que a narração recebe, não sobre o dado: o teste contra a morte
    # sai de uma semente fixa que não dá 20 (cartao326|morte → 7).
    from app.engine import acao_vida, rng

    roller_real = acao_vida.roller
    monkeypatch.setattr(acao_vida, "roller", lambda semente: rng.roller("cartao326|morte")
                        if str(semente).endswith("|morte") else roller_real(semente))
    pedidos = []
    original = app.state.narrator._gather

    async def gather(route, messages, **kw):
        pedidos.append(messages)
        return await original(route, messages, **kw)

    monkeypatch.setattr(app.state.narrator, "_gather", gather)
    await c5._rodada(client, p, gid, nomes, texto="Arranco o cartão da mão de Severino")
    prompt = next(m["content"] for ms in pedidos for m in ms if m["role"] == "user" and "\nGRUPO\n" in m["content"])
    grupo = prompt.split("\nGRUPO\n", 1)[1].split("\n\n", 1)[0].splitlines()
    assert "vida 0/9 · caído a 0 PV, inconsciente (não fala nem age) · frente: Sala do Mapa em Branco" in grupo[0]
    assert "caído" not in grupo[1] and "vida 9/9" in grupo[1]
    mundo = prompt.split("\nMUNDO\n", 1)[1].split("\n\nÚltimos acontecimentos", 1)[0]
    # Nenhum segundo estado para "o protagonista": sem vida vazia, mãos vazias nem lugar nenhum.
    for linha in ("Vida:", "Condições:", "Itens:", "Equipado:", "Ataque do protagonista:", "Local exato do protagonista:"):
        assert f"\n{linha}" not in "\n" + mundo, linha
    assert "None" not in mundo
    # Quem está em cada frente vem do motor, frente por frente.
    assert "NPCs presentes na frente Sala do Mapa em Branco (lista do motor):" in mundo
    assert "NPCs presentes na frente Terreiro do Torneio (lista do motor):" in mundo  # a dupla cobre a frente do chefe (cartão 442)
    assert REGRA_DA_MESA in mundo


def test_heroi_morto_e_condicoes_aparecem_no_grupo():
    assert linha_do_heroi("Ana", {"vida": 0, "vidaMax": 9, "morto": True}) == "- Ana: vida 0/9 · morto"
    linha = linha_do_heroi("Bia", {"vida": 4, "vidaMax": 9, "condicoes": ["envenenado"]}, "Pátio")
    assert linha.startswith("- Bia: vida 4/9 · condições: ") and linha.endswith(" · frente: Pátio")
    assert "caído" not in linha


def test_mesa_sem_frentes_tem_o_local_da_cena_e_nao_o_do_protagonista():
    mundo = {**_cicatriz(), "grupo": {"herois": {"u1": {"vida": 9, "vidaMax": 9}}}}
    texto = mundo_da_mesa(mundo, {})
    assert f"Local da cena: {CAIS}" in texto
    assert "Local exato do protagonista" not in texto and "Vida:" not in texto
    assert "NPCs presentes na cena (lista do motor" in texto


# --------------------------------------------------------------------------- o cartão que voou
def test_cartao_que_voou_nao_segue_segurado():
    world = _cicatriz()
    world["objetos"] = [{"id": "cartao", "nome": "cartão de Severino", "termos": ["cartao"], "local": CAIS, "portador": ""}]
    problemas = memoria.validar("Você ainda segura o cartão contra o peito.", world=world, resolved={})
    assert any(p.startswith("INVENTÁRIO") for p in problemas)
    assert not memoria.validar("O cartão voa e cai entre as tábuas do cais.", world=world, resolved={})


# --------------------------------------------------------------------------- fora de cena (Lucrécio)
def test_ator_com_segredo_fora_de_cena_nao_aparece_presente_nem_fala():
    world = _cicatriz()
    assert "Lucrécio Dízimo" not in memoria.testemunhas(world)
    presenca = memoria.validar("Lucrécio Dízimo observa você de perto, encostado no balcão.", world=world, resolved={})
    assert presenca and presenca[0].startswith("PRESENÇA: Lucrécio Dízimo não está nesta cena")
    fala = memoria.validar("Lucrécio sorri e diz: 'A Clepsidra voltou ontem.'", world=world, resolved={})
    assert fala and fala[0].startswith("PERCEPÇÃO: Lucrécio Dízimo")
    # Dizer que ele não está, ou lembrar dele, é a narração certa.
    assert not memoria.validar("Lucrécio não está aqui; o balcão está vazio.", world=world, resolved={})
    assert not memoria.validar("Você lembra de Lucrécio jurando que a Clepsidra voltou.", world=world, resolved={})


def test_ator_com_segredo_na_cena_dele_pode_aparecer():
    world = _cicatriz("Escritório da Fiel da Balança")
    assert "Lucrécio Dízimo" in memoria.testemunhas(world)
    assert not memoria.validar("Lucrécio Dízimo observa você de perto e diz: 'Sente-se.'", world=world, resolved={})


# --------------------------------------------------------------------------- local do cabeçalho = local da cena
def test_narracao_em_outro_ponto_sem_movimento_e_contradicao():
    world = _cicatriz()
    patch = {"local": "Salinas do Relento"}
    problemas = local_recusado(world, patch, "Observo os barcos.", abertura=False, progresso={})
    assert problemas == [f"LOCAL: a narração leva você a Salinas do Relento, mas você continua em {CAIS}. Conte a cena "
                         f"em {CAIS}; o lugar só muda quando o jogador vai para outro."]
    # O motor também recusa o local: o cabeçalho fica no Cais, e por isso a prosa não pode ir às salinas.
    _patch, updates = validate_narrator_patch(world, dict(patch), "Observo os barcos.")
    assert "local" not in updates


def test_movimento_declarado_o_mesmo_ponto_e_a_regiao_nao_acusam():
    world = _cicatriz()
    vou = "Vou até as Salinas do Relento."
    assert local_recusado(world, {"local": "Salinas do Relento"}, vou, abertura=False, progresso={}) == []
    _patch, updates = validate_narrator_patch(world, {"local": "Salinas do Relento"}, vou)
    assert updates["local"] == "Salinas do Relento"  # o cabeçalho acompanha a cena
    assert local_recusado(world, {"local": "uma taberna do cais"}, "Olho em volta.", abertura=False, progresso={}) == []
    assert local_recusado(world, {"local": world["lugar"]}, "Olho em volta.", abertura=False, progresso={}) == []
    assert local_recusado(world, {"local": "Salinas do Relento"}, "", abertura=True, progresso={}) == []


def test_motor_ja_trocou_a_cena_e_a_prosa_foi_para_outro_ponto():
    """Chamada única: a prosa é escrita antes do motor; o motor levou ao Cais e a prosa, às salinas."""
    world = _cicatriz()
    world["_movidoPeloMotor"] = CAIS
    problemas = local_recusado(world, {"local": "Salinas do Relento"}, "Vou para o cais.", abertura=False, progresso={})
    assert problemas and problemas[0].startswith("LOCAL:")


def test_conferencia_da_cena_pede_correcao_e_cai_na_narracao_segura():
    from app.story import ParsedTurn

    world = _cicatriz()
    conferencia = ConferenciaCena(resolved={"linhas": []}, world=world, abertura=False, texto_jogador="Observo os barcos.",
                                  progresso={}, conhecimento=None, certezas=None, abertura_gravada="", vida_antes=12)
    cena = ParsedTurn(narrative="Você caminha entre as pilhas de sal das salinas.", beat="", patch={"local": "Salinas do Relento"})
    problemas = conferencia.problemas(cena)
    assert any(p.startswith("LOCAL:") for p in problemas["memoria"])
    corrigida, valida = conferencia.corrigir(cena, problemas, reescrita_ok=False)
    assert "salinas" not in corrigida.narrative.casefold() and corrigida.patch == {} and not valida
