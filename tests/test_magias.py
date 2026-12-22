"""Etapa 2 do plano de poderes: as 15 magias como técnicas (semente fixa)."""

import pytest

from app.engine import condicoes as cond
from app.engine import reacoes
from app.engine.resolve import resolve_action
from app.items import ITEMS
from app.shop import COMERCIANTES
from app.story import Character
from app.techniques import MAGIAS, TECNICAS, aprendidas, aprender, publica, requisito_para_aprender, validar_tecnica
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 14, "agilidade": 14, "vigor": 12, "percepcao": 14, "intelecto": 16, "essencia": 14}
TECNICA = {"tipo": "tecnica", "intencao": "tecnica", "circulo": 1}
NOMES = ["Chuva de Brasa", "Escudo de Tinta", "Ponto Firme", "Passo do Rasgo", "Ponteiro Parado", "Aquarela Falsa",
         "Voz de Bronze", "Pergunta ao Eco", "Faísca de Limiar", "Grilhão de Geada", "Manto da Penumbra",
         "Folhear o Amanhã", "Pele Emprestada", "Lacre do Avesso", "Peso do Poço",
         # Fase C7
         "Clarão do Lume", "Badalada", "Canção de Ninar", "Sopro de Peste", "Voz Doce", "Sede do Avesso"]


def ficha(via="grimorio", deck=(), nivel=3, **extra):
    base = {"classeId": "grimorista", "nivel": nivel, "reserva": "plena", "viaId": via, "peMax": 14,
            "salvaguardas": ["intelecto", "percepcao"], "tecnicasConcedidas": list(deck), "deck": list(deck)}
    base.update(extra)
    return base


def mundo(**extra):
    base = {"vida": 20, "vidaMax": 20, "pe": 14, "peMax": 14, "energia": 14, "zona": "corpo", "inimigos": [
        {"id": "guarda", "nome": "Guarda", "vida": 60, "vidaMax": 60, "ca": 12, "ativo": True, "zona": "corpo",
         "ataque": 4, "dado": 6, "danoMod": 2, "salvaguarda": -20}]}
    base.update(extra)
    return base


def turno(acao, sheet, world=None, seed="s", intent=TECNICA):
    heroi = Character("c", "u", "Lia", "Porto", "Grimorista", "", dict(ATTRS), sheet)
    return resolve_action(character=heroi, world=em_combate(world or mundo()), action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def test_as_15_magias_existem_com_os_nomes_aprovados_e_sao_validas():
    assert [m["nome"] for m in MAGIAS] == NOMES
    for magia in MAGIAS:
        tecnica = TECNICAS[magia["id"]]
        assert validar_tecnica(tecnica) == [], magia["id"]
        assert "pergaminho_" + magia["id"] in ITEMS  # todas vêm de pergaminho
        assert publica(tecnica)["efeito"].startswith(magia["descricao"])  # o Lote M4 completa algumas


def test_pergaminhos_das_magias_na_loja():
    ofertas = {o["id"] if isinstance(o, dict) else o for o in COMERCIANTES["porto_vespera"]["ofertas"]}
    texto = str(ofertas)
    for magia in MAGIAS:
        assert "pergaminho_" + magia["id"] in texto


def test_via_qualquer_e_concedida_valem_fora_da_via():
    folhear = TECNICAS["magia_adivinhacao"]
    assert requisito_para_aprender(folhear, {"viaId": "fe", "reserva": "plena", "nivel": 1}) == ""
    sheet = {"viaId": "aura", "reserva": "meia", "nivel": 1, "tecnicasConcedidas": ["magia_teleporte_curto"]}
    assert "magia_teleporte_curto" in aprendidas(sheet)
    outra = {"viaId": "aura", "reserva": "meia", "nivel": 1, "tecnicasDescobertas": ["magia_teleporte_curto"]}
    assert aprender(outra, "magia_teleporte_curto")["ok"] is False  # pergaminho de outra Via não basta


def test_chuva_de_brasa_area_com_nota_do_ambiente():
    world = mundo()
    world["inimigos"].append({"id": "b", "nome": "Bandido", "vida": 30, "vidaMax": 30, "ca": 10, "ativo": True})
    res = turno("lanço Chuva de Brasa", ficha(deck=["magia_area_fogo"]), world=world)
    assert "Cordas e velas ao redor pegam fogo" in res["linhas"][0]
    assert res["mundo"]["inimigos"][0]["vida"] < 60 and res["mundo"]["inimigos"][1]["vida"] < 30
    assert res["mundo"]["pe"] == 14 - 4  # círculo 2 (3 PE) + 1 PE de área ofensiva (Árvore A1 PR5)


def test_escudo_de_tinta_e_reacao_no_deck():
    sheet = ficha(deck=["magia_barreira"])
    assert reacoes.conhecidas(sheet)[0][1]["nome"] == "Escudo de Tinta"
    assert "é uma reação" in turno("uso Escudo de Tinta", sheet)["linhas"][0]


def test_ponto_firme_usa_essencia_e_respeita_maldicao():
    sheet = ficha(via="fe", deck=["magia_cura_basica"])
    res = turno("uso Ponto Firme", sheet, world=mundo(vida=5, inimigos=[]))
    assert res["mundo"]["vida"] > 5
    amaldicoado = mundo(vida=5, inimigos=[])
    cond.aplicar(amaldicoado, "amaldicoado", 3)
    assert "a cura não pega" in turno("uso Ponto Firme", sheet, world=amaldicoado)["linhas"][0]


def test_passo_do_rasgo_troca_zona_sem_oportunidade_e_desorienta():
    res = turno("uso Passo do Rasgo", ficha(via="folego_interior", deck=["magia_teleporte_curto"]))
    assert res["mundo"]["zona"] == "longe"
    assert cond.tem(res["mundo"], "desorientado")
    assert not any("oportunidade" in l.lower() and "⚡" in l for l in res["linhas"])


def test_ponteiro_parado_uma_vez_por_missao():
    sheet = ficha(deck=["magia_parar_tempo"])
    res = turno("uso Ponteiro Parado no guarda", sheet)
    assert "perde a ação" in " ".join(res["linhas"])
    again = turno("uso Ponteiro Parado no guarda", sheet, world=res["mundo"], seed="2")
    assert "já foi usada o máximo" in again["linhas"][-1]


def test_aquarela_voz_eco_e_folhear_viram_fato():
    sheet = ficha(via="rancor", deck=["magia_ordem_mental", "magia_eco_dos_mortos", "magia_adivinhacao"])
    voz = turno("uso Voz de Bronze no vigia", sheet, world=mundo(inimigos=[]))
    assert "ordemAceita" in voz["mundo"]
    eco = turno("uso Pergunta ao Eco", sheet, world=mundo(inimigos=[]))
    assert eco["mundo"]["perguntasAoEco"] == 3
    folhear = turno("uso Folhear o Amanhã", sheet, world=mundo(inimigos=[]))
    assert folhear["mundo"]["leituraDoAmanha"] in {"clara", "vaga"}
    aquarela = turno("uso Aquarela Falsa", ficha(deck=["magia_ilusao"]), world=mundo(inimigos=[]))
    assert "ilusaoCriada" in aquarela["mundo"]


def test_faisca_de_limiar_molhado_salva_com_desvantagem():
    world = mundo()
    world["inimigos"][0]["salvaguarda"] = 3
    cond.aplicar(world["inimigos"][0], "molhado", 5)
    res = turno("uso Faísca de Limiar", ficha(deck=["magia_raio_linha"]), world=world)
    assert "Linha." in res["linhas"][0] and "eletrico" in res["linhas"][0]


def test_grilhao_de_geada_prende_e_peso_do_poco_derruba_com_dano():
    res = turno("uso Grilhão de Geada no guarda", ficha(deck=["magia_prender"]))
    assert "fica impedido" in " ".join(res["linhas"])
    peso = turno("uso Peso do Poço no guarda", ficha(via="aura", deck=["magia_gravidade"], reserva="meia"))
    assert "fica caído" in " ".join(peso["linhas"]) and peso["mundo"]["inimigos"][0]["vida"] < 60


def test_manto_da_penumbra_so_em_luz_fraca():
    sheet = ficha(via="folego_interior", deck=["magia_invisibilidade"])
    assert "só funciona em luz fraca" in turno("uso Manto da Penumbra", sheet, world=mundo(luzForte=True))["linhas"][0]
    res = turno("uso Manto da Penumbra", sheet, world=mundo(inimigos=[]))
    assert cond.tem(res["mundo"], "escondido")


def test_pele_emprestada_tira_tecnicas_e_volta():
    sheet = ficha(via="sangue", deck=["magia_metamorfose", "sangue_garra"])
    res = turno("uso Pele Emprestada", sheet, world=mundo(inimigos=[]))
    assert res["mundo"]["peleEmprestada"] == 10
    sem = turno("uso Garra Rubra", sheet, world=res["mundo"], seed="2")
    assert "Na Pele Emprestada não há técnicas" in sem["linhas"][-1]
    volta = turno("volto à minha forma", sheet, world=res["mundo"], seed="3", intent={"tipo": "nenhum", "intencao": "nenhum"})
    assert volta["mundo"]["peleEmprestada"] == 0


def test_lacre_do_avesso_so_em_criatura_fraca():
    sheet = ficha(via="rancor", deck=["magia_selamento"])
    forte = turno("uso Lacre do Avesso no guarda", sheet)
    assert "fraca o bastante" in forte["linhas"][0] and forte["mundo"]["pe"] == 14
    world = mundo()
    world["inimigos"][0]["vida"] = 10
    fraco = turno("uso Lacre do Avesso no guarda", sheet, world=world)
    assert fraco["mundo"]["inimigos"][0].get("selado") is True and fraco["mundo"]["inimigos"][0]["vida"] == 0


def test_nomes_sem_termo_proibido_e_no_maximo_1_em_5_de_mar():
    from app.termos import termos_proibidos

    mar = {"sal", "maré", "mar", "farol", "convés", "gaivota", "porto", "cais", "onda", "náufrago"}
    nomes = [m["nome"] for m in MAGIAS]
    com_mar = [n for n in nomes if set(n.casefold().split()) & mar]
    assert len(com_mar) * 5 <= len(nomes)
    assert termos_proibidos(" ".join(nomes + [m["descricao"] for m in MAGIAS])) == []
