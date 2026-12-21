"""Regressão dos relatos dos jogadores (auditoria): farol, caixa, bônus, guardião, equipamento."""

import json

import httpx
import pytest
from conftest import farol_sem_atores  # noqa: E402

from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine.combat import weapon_profile
from app.engine.equipment import EQUIPMENT, equip_item, equipment_details, grant_starting_kit, item_id
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.missions import STARTER
from app.story import SYSTEM_PROMPT, Character, format_world, initial_world, validate_narrator_patch

ATTRS = {"forca": 12, "agilidade": 16, "vigor": 14, "percepcao": 14, "intelecto": 10, "essencia": 10}


def _hero(classe="cacador", attrs=None):
    attrs = attrs or ATTRS
    sheet = ensure_level_one_marks(blank_sheet(classe, attrs))
    return Character("c", "u", "Timo", "Porto", classe, "", attrs, sheet)


def _intent(**kw):
    base = {
        "intencao": "teste", "tipo": "pericia", "atributo": "intelecto", "pericia": "investigacao",
        "dificuldade": "dificil", "vantagem": "nenhuma", "condicao": "", "falha": "nenhum", "alvo": "",
        "circulo": 1, "via": "", "cobertura": "", "zona": "", "alcance": "", "cura": False,
        "usar_inspiracao": False, "forcado": False,
    }
    base.update(kw)
    return base


def _run(hero, world, action, intent, seed="s", mode="missao"):
    return resolve_action(character=hero, world=world, action=action, intent=intent, seed=seed,
                          mode=mode, profile="normal", abertura=False, now=0)


def _first_failure(hero, world, action, intent):
    for n in range(60):
        res = _run(hero, json.loads(json.dumps(world)), action, intent, seed=f"falha{n}")
        if (res["rolagem"] or {}).get("resultado") == "falha":
            return res
    raise AssertionError("nenhuma semente falhou")


def _sem_ataque(res):
    return not any(("Ataque" in line or "ataca" in line) for line in res["linhas"])


# ---------- Teste 1: investigação repetida ----------

def test_investigacao_repetida_mantem_cd_e_nao_rerrola_a_mesma_abordagem():
    hero = _hero()
    first = _first_failure(hero, initial_world(hero, STARTER), "examino a joia", _intent(alvo="joia"))
    cd = first["rolagem"]["cd"]
    assert first["rolagem"]["pista"] in {"forte", "parcial", "ambiente"}
    # Reescrito, sem nada novo, e o árbitro tentando subir a dificuldade: vale o resultado anterior.
    again = _run(hero, first["mundo"], "olho a joia mais uma vez", _intent(alvo="joia", dificuldade="muito_dificil"), seed="z1")
    assert again["rolagem"]["repetida"] is True
    assert again["rolagem"]["cd"] == cd
    assert any("mesma abordagem" in line for line in again["linhas"])
    # Abordagem nova (luz, ferramenta): rola de novo, com a MESMA CD.
    new = _run(hero, again["mundo"], "examino a joia com mais luz, pela base", _intent(alvo="joia", dificuldade="facil"), seed="z2")
    assert not new["rolagem"].get("repetida")
    assert new["rolagem"]["cd"] == cd
    # Duas falhas no mesmo obstáculo: a próxima tentativa passa com custo, sem rolar de novo.
    if new["rolagem"]["resultado"] == "falha":
        twice = _run(hero, new["mundo"], "examino a joia com mais luz", _intent(alvo="joia"), seed="z3")
        assert twice["rolagem"]["comCusto"] is True and twice["rolagem"]["dados"] == []


def test_desafio_resolvido_nao_volta_ao_inicio():
    hero = _hero()
    world = initial_world(hero, STARTER)
    for n in range(60):
        res = _run(hero, json.loads(json.dumps(world)), "examino a joia", _intent(alvo="joia", dificuldade="facil"), seed=f"ok{n}")
        if res["rolagem"]["resultado"] == "sucesso":
            break
    later = _run(hero, res["mundo"], "examino a joia", _intent(alvo="joia"), seed="depois")
    assert later["rolagem"]["resultado"] == "sucesso"
    assert any("já resolvido" in line for line in later["linhas"])


# ---------- Teste 2: caixa no farol (19 vs CD 20) ----------

def test_caixa_falha_registra_pista_sem_ataque_nem_dano():
    hero = _hero()
    world = initial_world(hero, STARTER)
    intent = _intent(pericia="prestidigitacao", atributo="agilidade", alvo="caixa", falha="dano_medio")
    res = _first_failure(hero, world, "tento abrir a caixa", intent)
    assert res["mundo"]["vida"] == res["mundo"]["vidaMax"]
    assert _sem_ataque(res)
    margin = res["rolagem"]["margem"]
    # Bug 14 (decisão da Sasa, 15/12): falha nunca dá pista forte; perto da CD, parcial com custo.
    expected = "parcial" if margin >= -4 else "ambiente"
    assert res["rolagem"]["pista"] == expected
    assert res["mundo"]["desafios"]  # o obstáculo ficou registrado com CD e tentativa


# ---------- Teste 3: bônus de 1d6 ----------

def test_bonus_d6_soma_no_teste_anterior_e_nao_vira_ataque():
    hero = _hero()
    world = initial_world(hero, STARTER)
    world["dadosBonus"] = [{"dado": 6, "fonte": "Inspiração de Bardo"}]
    failed = _first_failure(hero, world, "tento abrir a caixa", _intent(pericia="prestidigitacao", atributo="agilidade", alvo="caixa"))
    before = failed["rolagem"]["total"]
    # O árbitro errou e mandou "ataque": o motor não deixa virar ataque.
    res = _run(hero, failed["mundo"], "uso meu dado de bônus de 1d6 pra somar na rolagem", _intent(tipo="ataque", intencao="atacar"), seed="bonus")
    assert _sem_ataque(res)
    assert res["rolagem"]["bonusAplicado"] is True
    extra = res["rolagem"]["total"] - before
    assert 1 <= extra <= 6
    assert res["rolagem"]["resultado"] == ("sucesso" if res["rolagem"]["total"] >= res["rolagem"]["cd"] else "falha")
    assert res["mundo"]["dadosBonus"] == []
    # Consumível: não dá para usar de novo.
    again = _run(hero, res["mundo"], "somo meu d6 de bônus de novo", _intent(), seed="bonus2")
    assert again["rolagem"] is None and _sem_ataque(again)


def test_inspiracao_heroica_rerrola_o_d20_do_teste_falho():
    hero = _hero()
    hero.sheet["inspiracao"] = True
    failed = _first_failure(hero, initial_world(hero, STARTER), "examino a joia", _intent(alvo="joia"))
    res = _run(hero, failed["mundo"], "uso minha inspiração", _intent(), seed="insp")
    assert res["rolagem"]["bonusAplicado"] is True
    assert res["sheet"]["inspiracao"] is False
    assert any("Inspiração Heroica" in line for line in res["linhas"])
    assert _sem_ataque(res)


def test_sem_bonus_disponivel_nada_e_rolado():
    hero = _hero()
    hero.sheet["inspiracao"] = False
    failed = _first_failure(hero, initial_world(hero, STARTER), "examino a joia", _intent(alvo="joia"))
    res = _run(hero, failed["mundo"], "somo meu dado de bônus", _intent(), seed="nada")
    assert res["rolagem"] is None
    assert "Nada foi rolado" in res["linhas"][0]


# ---------- Teste 4: guardião na entrada, personagem no alto ----------

@pytest.mark.parametrize("roteiro", [STARTER, farol_sem_atores()], ids=["com-ator", "sem-ator"])
def test_guardiao_inativo_nao_ataca_e_personagem_nao_se_move(roteiro):
    hero = _hero()
    world = initial_world(hero, roteiro)
    world["local"] = "alto do farol"
    res = _run(hero, world, "investigo a caixa no alto do farol", _intent(tipo="ataque", intencao="atacar", zona="longe", alvo="caixa"))
    guardiao = res["mundo"]["inimigos"][0]
    assert guardiao["ativo"] is False and guardiao["vida"] == guardiao["vidaMax"]
    assert res["mundo"].get("zona", "corpo") == "corpo"
    assert _sem_ataque(res)
    # A IA não vê o Guardião como "em combate".
    shown = format_world(res["mundo"])
    assert "em combate" not in shown.replace("fora de combate", "")
    # Sem ator, ele vem na lista de inimigos; com ator, só no bloco dele, que também diz que não ataca sozinho.
    assert ("não ataca, não foge" if roteiro.atores else "fora de combate") in shown


def test_ia_nao_move_nem_ativa_inimigo_sem_acao_do_jogador():
    hero = _hero()
    world = initial_world(hero, STARTER)
    world["local"] = "alto do farol"
    patch = {"local": "entrada do farol", "ativarInimigos": ["Guardião do Farol de Véspera"]}
    _clean, updates = validate_narrator_patch(world, patch, "investigo a caixa com cuidado")
    assert "local" not in updates and "ativar" not in updates
    _clean, updates = validate_narrator_patch(world, patch, "desço as escadas até a entrada")
    assert updates["local"] == "entrada do farol" and updates["ativar"]


def test_ataque_sem_inimigo_ativo_nao_rola_mas_atacar_o_guardiao_pelo_nome_inicia_combate():
    hero = _hero()
    world = initial_world(hero, STARTER)
    world["pistas"] = ["marcas de botas na escada do farol"]  # Fase 2, item 16: o chefe vem depois de alguma exploração
    nothing = _run(hero, world, "ataco", _intent(tipo="ataque", intencao="atacar"))
    assert nothing["rolagem"] is None
    fight = _run(hero, world, "ataco o guardião", _intent(tipo="ataque", intencao="atacar"))
    assert fight["mundo"]["inimigos"][0]["ativo"] is True
    assert any("inicia o combate" in line for line in fight["linhas"])


# ---------- Teste 5 e 6: falha narrativa e continuidade ----------

def test_prompt_de_falha_proporcional_e_cena_viva():
    assert '"pista"' in SYSTEM_PROMPT and "Falha não trava a aventura" in SYSTEM_PROMPT
    assert "Resolver uma ação não encerra a cena" in SYSTEM_PROMPT
    assert "Não ofereça listas numeradas" in SYSTEM_PROMPT


def test_ia_nao_encerra_missao_antes_dos_marcos():
    hero = _hero()
    world = initial_world(hero, STARTER)
    clean, updates = validate_narrator_patch(world, {"objetivoStatus": "concluida", "objetivo": "Missão cumprida"}, "abro a caixa")
    assert "objetivoStatus" not in clean and updates["encerramentoRecusado"] == "concluida"
    clean, _updates = validate_narrator_patch(world, {"objetivoStatus": "falhou", "objetivo": "Fugir"}, "abro a caixa")
    assert clean["objetivoStatus"] == "desviada"
    world["progressoConclusao"].update({"causaDescoberta": True, "guardiaoDerrotado": True, "escolhaFinal": "entregou a caixa"})
    clean, _updates = validate_narrator_patch(world, {"objetivoStatus": "concluida"}, "entrego a caixa")
    assert clean["objetivoStatus"] == "concluida"


def test_guardiao_derrotado_vira_marco_do_motor():
    hero = _hero(attrs={**ATTRS, "agilidade": 20})
    world = initial_world(hero, STARTER)
    world["inimigos"][0].update({"ativo": True, "vida": 1})
    for n in range(40):
        res = _run(hero, json.loads(json.dumps(world)), "ataco o guardião", _intent(tipo="ataque", intencao="atacar"), seed=f"g{n}")
        if res["mundo"]["inimigos"][0]["vida"] == 0:
            break
    assert res["mundo"]["progressoConclusao"]["guardiaoDerrotado"] is True


# ---------- Teste 7: arma no inventário ----------

def test_lamina_no_inventario_equipa_e_o_combate_usa_a_arma():
    world = {"inventario": ["uma lâmina gasta"], "equipados": {}}
    result = equip_item(world, "uma lâmina gasta")
    assert result["ok"] is True
    assert world["inventario"] == []
    assert world["equipados"]["arma"]["id"] == "espada_longa"
    assert equipment_details(world)["equipados"][0]["nome"] == "uma espada longa"
    sides, dmg, ranged, ability = weapon_profile("sombra", {}, {"forca": 14, "agilidade": 10}, "corpo", world)
    assert (sides, dmg, ranged) == (10, "cortante", False)  # versátil em duas mãos (5e)
    hero = _hero("sombra")
    combat = {**initial_world(hero), **world, "inimigos": [{"id": "b", "nome": "Bandido", "vida": 30, "vidaMax": 30, "ca": 1}]}
    res = _run(hero, combat, "ataco o bandido", _intent(tipo="ataque", intencao="atacar"), seed="arma")
    assert any("1d10" in line or "2d10" in line for line in res["linhas"])


def test_duas_maos_e_escudo_nao_cabem_juntos():
    world = {"inventario": ["um machado grande", "um broquel"], "equipados": {}}
    assert equip_item(world, "um machado grande")["ok"] is True
    assert equip_item(world, "um broquel")["ok"] is False
    assert world["inventario"] == ["um broquel"]


# ---------- Teste 8: equipamento inicial ----------

@pytest.mark.parametrize("classe", ["espadachim", "furioso", "punho_de_aura", "sombra", "cacador", "sentinela",
                                    "exorcista", "grimorista", "alquimista", "desperto", "invocador", "devoto",
                                    "idolo", "cozinheiro_de_batalha", "artifice"])
def test_toda_classe_comeca_com_opcao_ofensiva_sem_duplicar(classe):
    world = {"inventario": ["uma lâmina gasta", "um pertence pessoal"] if classe == "espadachim" else ["um pertence pessoal"], "equipados": {}}
    grant_starting_kit(world, classe, ATTRS)
    grant_starting_kit(world, classe, ATTRS)  # segunda vez não entrega de novo
    owned = [item_id(name) for name in world["inventario"]] + [entry["id"] for entry in world["equipados"].values()]
    weapons = [key for key in owned if key and EQUIPMENT[key]["slot"] in {"arma", "distancia"}]
    if classe == "punho_de_aura":
        # Criação livre, Fase 2: o Punho de Aura começa de mãos livres; a opção ofensiva é o golpe
        # desarmado com o dado de Artes Marciais, que o motor usa com ou sem arma.
        from app.engine.combat import weapon_profile

        assert not weapons and weapon_profile(classe, {"nivel": 1}, ATTRS, "corpo", world)[0] == 6
    else:
        assert weapons, classe
    ids = [key for key in owned if key]
    assert len(ids) == len(set(ids)), owned


@pytest.mark.asyncio
async def test_ficha_nova_nasce_com_kit_e_a_missao_mostra(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "timo", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        sheet = {"nome": "Timo", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        character = (await client.post("/api/personagens", headers=headers, json=sheet)).json()
        cidade = (await client.get(f"/api/personagens/{character['id']}/cidade", headers=headers)).json()
        assert cidade["equipados"]["equipados"], "ficha nova sem arma equipada"
        saga = (await client.post("/api/sagas", headers=headers, json={"personagemId": character["id"]})).json()
        memory = app.state.store.saga_memory(app.state.store.user_by_token(token).id, saga["id"])
        assert memory["mundo"]["equipados"], "missão sem a arma do kit"
        assert memory["mundo"]["kitInicial"] is True
    app.state.store.close()


# ---------- Dano só por perigo (5e) ----------

def test_falha_em_investigacao_nunca_tira_vida_mas_queda_ao_escalar_pode():
    hero = _hero()
    calm = {"vida": 12, "vidaMax": 12, "zona": "corpo", "inimigos": []}
    res = _first_failure(hero, calm, "procuro marcas na parede", _intent(alvo="parede", falha="dano_grave"))
    assert res["mundo"]["vida"] == 12
    climb = _first_failure(hero, calm, "escalo o paredão", _intent(pericia="atletismo", atributo="forca", alvo="paredao", falha="dano_leve", dificuldade="quase_impossivel"))
    assert climb["mundo"]["vida"] < 12
