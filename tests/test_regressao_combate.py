"""Regressão geral 02/12: soco desarmado pelo SRD 5.2 (1 + Força, contundente, sem dado)."""

import re

from app.engine.combat import weapon_profile
from app.engine.resolve import resolve_action
from conftest import em_combate
from test_combate_habilidades import ATTRS, _hero, _skill_intent, _world

ATAQUE = _skill_intent(intencao="ataque", tipo="ataque", dificuldade="medio")
ESPADA = {"arma": {"id": "espada_longa", "nome": "uma espada longa"}}


def _atacar(classe, equipados, seed):
    world = em_combate({**_world("Lobo"), "equipados": equipados})
    world["inimigos"][0]["ca"] = 1  # acerta sempre (fora o 1 natural)
    return resolve_action(character=_hero(classe), world=world, action="Ataco o lobo com os punhos.", intent=ATAQUE,
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


def test_sem_arma_o_soco_e_1_mais_forca_contundente():
    assert weapon_profile("sentinela", {"nivel": 1}, ATTRS, "corpo", {"equipados": {}}) == (0, "contundente", False, "forca")
    acertos = 0
    for i in range(30):
        res = _atacar("sentinela", {}, f"soco{i}")
        golpe = next(linha for linha in res["linhas"] if linha.startswith("⚔️ Ataque"))
        if "erro" in golpe:
            continue
        # Força 12 → +1: o soco dá 1 + 1 = 2, também no crítico (o crítico só dobra dados).
        assert re.search(r"dano 1 \(desarmado\) \+ 1 = 2 contundente", golpe), golpe
        assert "cortante" not in golpe
        # Nenhum dado de dano na mesa: o soco não rola dado.
        seu_dano = [g for g in res["mesa"]["grupos"] if g["rotulo"] == "Seu dano"]
        assert not seu_dano
        acertos += 1
    assert acertos


def test_com_arma_equipada_continua_a_arma():
    assert weapon_profile("sentinela", {"nivel": 1}, ATTRS, "corpo", {"equipados": ESPADA})[:2] == (8, "cortante")  # escudo do Sentinela: sem versátil
    res = _atacar("sentinela", ESPADA, "espada")
    golpe = next(linha for linha in res["linhas"] if linha.startswith("⚔️ Ataque"))
    assert "desarmado" not in golpe


def test_punho_de_aura_desarmado_usa_artes_marciais():
    assert weapon_profile("punho_de_aura", {"nivel": 1}, ATTRS, "corpo", {"equipados": {}}) == (6, "contundente", False, "agilidade")


def test_sem_estado_de_equipamento_segue_o_golpe_da_classe():
    # Perfil de duelo de treino e mundos antigos (sem `equipados`): nada muda no balanceamento.
    assert weapon_profile("sentinela", {"nivel": 1}, ATTRS) == (8, "cortante", False, "forca")
    assert weapon_profile("sentinela", {"nivel": 1}, ATTRS, "corpo", {}) == (8, "cortante", False, "forca")


# --------------------------------------------------------------- narrador × motor (A3, B2, B8)
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from app import memory
from app.story import REGRA_INIMIGOS, Character, format_sheet, format_world

SEM_LUTA = {"linhas": ["Não há inimigo de pé para atacar."], "rolagem": None}


def test_narrador_nao_pode_criar_monstro_que_o_motor_nao_tem():
    mundo = {"inimigos": [], "npcs": []}
    problemas = memoria_validar("Do mato, uma criatura de garras salta sobre você, rosnando.", mundo, {"linhas": [], "rolagem": None})
    assert any(p.startswith("INIMIGO:") for p in problemas)
    # Lembrança no passado, ou nada respondendo, não é luta inventada.
    assert not memoria_validar("Os bandidos atacaram a caravana ontem.", mundo, {"linhas": [], "rolagem": None})
    assert not memoria_validar("Seu grito ecoa, mas nenhuma criatura surge. Só o vento.", mundo, {"linhas": [], "rolagem": None})


def test_narrador_nao_da_por_derrotado_um_inimigo_que_nunca_existiu():
    mundo = {"inimigos": [], "npcs": []}
    problemas = memoria_validar("A criatura já jaz derrotada aos seus pés.", mundo, SEM_LUTA)
    assert any("derrotado" in p for p in problemas)
    # Inimigo que o motor de fato derrubou pode ser narrado como derrotado.
    caido = {"inimigos": [{"nome": "Lobo", "vida": 0, "vidaMax": 9}], "npcs": []}
    assert not memoria_validar("O lobo jaz derrotado aos seus pés.", caido, SEM_LUTA)


def test_turno_com_luta_ou_inimigo_em_combate_nao_e_fantasma():
    lobo = {"inimigos": [{"nome": "Lobo", "vida": 5, "vidaMax": 9}], "npcs": []}
    assert not memoria_validar("O lobo ataca, mas você desvia.", lobo, {"linhas": [], "rolagem": None})
    # O golpe que derrubou o último inimigo neste turno pode ser contado.
    morto = {"inimigos": [{"nome": "Lobo", "vida": 0, "vidaMax": 9}], "npcs": []}
    resolvido = {"linhas": ["⚔️ Ataque: 15 + 4 = 19 vs CA 12 — acerto · dano 1d8 + 2 = 7 cortante"], "rolagem": {"tipo": "ataque"}}
    assert not memoria_validar("O lobo ataca uma última vez antes de cair.", morto, resolvido)


def memoria_validar(texto, mundo, resolvido):
    return memory.validar(texto, world=mundo, resolved=resolvido)


def test_regra_de_inimigos_vai_para_o_narrador():
    texto = format_world({"inimigos": [], "npcs": []})
    assert REGRA_INIMIGOS in texto and "Só o motor cria inimigos" in texto


def test_narrador_usa_o_genero_do_corpo_escolhido():
    def ficha(corpo):
        return Character("c", "u", "Rin", "Porto", "sentinela", "", dict(ATTRS), {"corpo": corpo} if corpo else {})

    assert "Refira-se à protagonista sempre no feminino" in format_sheet(ficha("feminino"))
    assert "sempre no masculino" in format_sheet(ficha("masculino"))
    assert "Gênero" not in format_sheet(ficha(""))


def test_teste_nao_repete_o_nome_quando_pericia_e_atributo_coincidem():
    from app.engine.resolve import resolve_action

    world = {"vida": 12, "vidaMax": 12, "condicoes": [], "inimigos": []}
    intent = _skill_intent(dificuldade="medio", falha="nenhum", alvo="")
    res = resolve_action(character=_hero(), world=world, action="Procuro rastros no chão.", intent=intent,
                         seed="perc", mode="missao", profile="normal", abertura=False, now=0)
    linha = next(linha for linha in res["linhas"] if linha.startswith("🎲 "))
    assert linha.startswith("🎲 Percepção: ") and "(Percepção)" not in linha


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js não instalado")
def test_log_esconde_linha_de_zona_e_o_teste_que_o_placar_ja_mostrou():
    fonte = (Path(__file__).resolve().parent.parent / "static" / "app.js").read_text(encoding="utf-8")
    inicio = fonte.index("const LINHA_ZONA")
    fim = fonte.index("function renderizarNarracao")
    trecho = fonte[inicio:fim]
    linhas = ["Zona: perto → corpo.", "⚂ Percepção: 18 + 3 = 21 vs CD 15 — sucesso", "Você olha em volta."]
    script = trecho + f"\nconsole.log(JSON.stringify([linhasVisiveis({json.dumps(linhas)}, {{ semLinhaDoTeste: true }}), linhasVisiveis({json.dumps(linhas)})]));"
    saida = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout
    ao_vivo, historico = json.loads(saida)
    assert ao_vivo == ["Você olha em volta."]
    # No histórico (sem a mesa na tela), a conta do teste continua; a linha de zona nunca aparece.
    assert historico == ["⚂ Percepção: 18 + 3 = 21 vs CD 15 — sucesso", "Você olha em volta."]
