"""Caso Gerlo × Rimo-Pardo (investigação do Duet, 23/12, cartão 103): numa sessão real da Longa Geada, o narrador chamou
o NPC Gerlo Cardo de "Rimo-Pardo", o nome do chefe da mesma missão. O contexto juntava roteiro, NPCs e inimigos sem
amarrar nome → papel. Aqui se prova o que dá sem provedor real: o texto do prompt e a montagem do contexto."""

from app.missions import mission_by_id
from app.story import REGRA_INIMIGOS, REGRA_NOMES, SYSTEM_PROMPT, assemble_context, format_world, initial_world
from tests.test_ajustes_origem_admin_cd_marcos import _hero

KRAMPUS = "longa-geada-de-vau-das-candeias"
GERLO = "Gerlo Cardo, o lenhador-guia"


def _linha(texto: str, comeco: str) -> str:
    return next(linha for linha in texto.splitlines() if linha.startswith(comeco))


def _cena_do_gerlo(nome_no_estado: str = "Gerlo") -> dict:
    """A cena do relato: o herói com o Gerlo no campo de neve; o chefe longe, no altar. O narrador listou o Gerlo no
    <estado> só pelo primeiro nome, como faz na prática."""
    world = initial_world(_hero(), mission_by_id(KRAMPUS))
    world["local"] = "Campo de neve funda"
    world["npcs"] = [{"nome": nome_no_estado, "papel": "lenhador", "presente": True}]
    return world


def test_system_prompt_trava_os_nomes_de_npc_e_inimigo_e_nao_so_o_do_protagonista():
    regra = _linha(SYSTEM_PROMPT, "- Nomes no beat e na prosa")
    assert "protagonista = ficha" in regra and "NPC e inimigo = mundo" in regra and "Nunca troque" in regra


def test_linha_do_chefe_diz_especie_papel_e_lugar():
    chefe = _linha(format_world(_cena_do_gerlo()), "- Rimo-Pardo")
    assert "cervo da geada" in chefe
    assert "chefe da missão" in chefe
    assert "Clareira do Altar de Gelo" in chefe
    assert "não é NPC" in chefe
    assert "Gerlo" not in chefe


def test_linha_do_npc_traz_o_nome_do_ator_e_nunca_o_do_chefe():
    npc = _linha(format_world(_cena_do_gerlo()), "- Gerlo [")
    assert f"nome do ator: {GERLO}" in npc
    assert "Rimo" not in npc


def test_npc_ja_com_o_nome_completo_nao_repete_o_ator():
    npc = _linha(format_world(_cena_do_gerlo(GERLO)), f"- {GERLO} (")
    assert "nome do ator" not in npc


def test_regra_de_nomes_vai_ao_mundo_quando_npc_e_inimigo_dividem_a_cena():
    world = _cena_do_gerlo()
    assert REGRA_NOMES in format_world(world)
    world["npcs"] = []
    assert REGRA_NOMES not in format_world(world)  # sem NPC não há troca possível: a regra não gasta token


def test_contexto_montado_para_a_cena_do_gerlo_amarra_os_dois_nomes():
    pacote = assemble_context(character=_hero(), world=_cena_do_gerlo(), summary="", recent=[], action="Falo com o Gerlo.",
                              max_recent=8, max_context_tokens=6000, summary_max_tokens=450, message_max_tokens=180)
    sistema, canon = pacote.messages[0]["content"], pacote.messages[1]["content"]
    assert "NPC e inimigo = mundo" in sistema
    # Cartão 439: a lista de NPCs fica na parte fixa do mundo; os inimigos e os segredos, no estado da cena.
    npcs = canon.split("\n\nMUNDO\n\n", 1)[1].split("MEMÓRIA DA SAGA", 1)[0].split("NPCs:", 1)[1]
    cena = canon.split("\n\nCENA\n\n", 1)[1]
    inimigos = cena.split("Inimigos presentes:", 1)[1].split(REGRA_INIMIGOS, 1)[0]
    assert "Rimo-Pardo (cervo da geada; chefe da missão; em Clareira do Altar de Gelo" in inimigos
    assert "Gerlo" not in inimigos
    assert f"- Gerlo [nome do ator: {GERLO}" in npcs
    # O bloco do segredo continua chamando o Gerlo pelo nome público, sem o nome do chefe na linha dele.
    segredo = _linha(cena.split("NPCs com segredo", 1)[1], f"- {GERLO} (em cena)")
    assert f'Chame-o só de "{GERLO}"' in segredo and "Rimo" not in segredo


def test_chefe_que_e_o_proprio_npc_diz_que_e_a_mesma_pessoa():
    """No Farol o Guardião É o NPC do cadastro: a regra não pode separá-los. Antes da revelação, só o codinome."""
    world = initial_world(_hero(), mission_by_id("farol-de-vespera"))
    world["local"] = "Topo do farol"
    for enemy in world["inimigos"]:
        enemy["ativo"] = True
    chefe = _linha(format_world(world), "- Guardião do Farol de Véspera (")
    assert "é o NPC Guardião do Farol de Véspera" in chefe
    assert "Elói" not in chefe and "não é NPC" not in chefe
