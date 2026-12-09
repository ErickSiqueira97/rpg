"""Fase 1: regras de motor das sagas novas, itens de história e o validador de histórias."""

import re
import unicodedata

import pytest

from app.engine import sagas_motor
from app.engine.combat import apply_resistance
from app.engine.effects import bonus_iniciativa
from app.engine.equipment import CONJUNTOS, equip_item, pecas_do_conjunto
from app.engine.resolve import _item_action
from app.engine.sheet import blank_sheet
from app.items import ITEMS, descrever
from app.mapas import mapa_da_saga, validar_mapas
from app.missions import MissionScript
from app.poderes_mundo import RECOMPENSAS_PODER, validar
from app.saga_colmeia import COLMEIA
from app.saga_retrato import RETRATO
from app.sagas import SAGAS, aplicar_entrada, contexto_campanha, registrar_conclusao
from app.shop import vitrine
from app.story import Character, initial_world
from app.validar_historias import validar_historias, validar_roteiro

ATTRS = {"forca": 12, "agilidade": 15, "vigor": 13, "percepcao": 12, "intelecto": 14, "essencia": 10}


def _heroi():
    return Character("c", "u", "Lia", "Porto", "sombra", "", dict.fromkeys(ATTRS, 10), {})


def _ato(saga, numero):
    return next(a for a in saga.atos if a.numero == numero)


def _mundo(sheet, saga, numero):
    script = _ato(saga, numero).script
    world = initial_world(_heroi(), script)
    world["campanha"] = contexto_campanha(sheet, script.id)
    notas = aplicar_entrada(world, world["campanha"], script.id)
    return world, notas


def _concluir(sheet, world, desfecho, ajustar=None):
    final = next(m["id"] for m in world["marcosConclusao"] if m["tipo"] == "final")
    world["progressoConclusao"][final] = desfecho
    if ajustar:
        ajustar(world)
    return registrar_conclusao(sheet, world)


def _marcas(sheet, saga):
    return set(sheet["campanhas"][saga.id].get("marcas") or [])


def _contadores(sheet, saga):
    return sheet["campanhas"][saga.id].get("contadores") or {}


# --------------------------------------------------------------------------- sagas registradas


def test_tres_sagas_de_seis_atos_com_mapa():
    assert {"cicatriz-do-multiverso", "colmeia-de-bronze", "cidade-sem-retrato"} <= set(SAGAS)  # e as da Fase C4
    for saga in (COLMEIA, RETRATO):
        assert [a.numero for a in saga.atos] == [1, 2, 3, 4, 5, 6]
        assert all(a.script is not None and a.script.lore for a in saga.atos)
        mapa = mapa_da_saga(saga.id, {})
        assert mapa["id"] == f"saga-{saga.id}" and mapa["resumo"].startswith("1 de 6")
    assert validar_mapas() == []


def test_validador_de_historias_aceita_todas_e_recusa_termo_protegido():
    assert validar_historias() == []
    ruim = MissionScript(
        id="teste-ruim", kind="missao", title="O chakra perdido", place="Lugar", objective="Achar o chakra.",
        beats=("Uma cena.",), span="curta", recommended_level=2, final_enemy=("bicho", "Bicho", 80, 20),
        markers=(("achado", "Achado", "narrativo"), ("fim", "Destino decidido", "final")),
    )
    erros = validar_roteiro(ruim)
    assert any("termo protegido chakra" in e for e in erros)
    assert any("vida 80 fora da faixa" in e for e in erros)
    assert any("CA 20 fora da faixa" in e for e in erros)
    assert any("não cita o objeto" in e for e in erros)
    assert any("nenhum marco de inimigo" in e for e in erros)


_MAR = ("sal", "mare", "mar", "farol", "convés", "conves", "gaivota", "porto", "cais", "onda", "naufrago", "praia", "sereia")


def _fold(texto):
    return unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()


def test_nomes_novos_sem_vocabulario_do_mar():
    nomes = [COLMEIA.titulo, RETRATO.titulo]
    for saga in (COLMEIA, RETRATO):
        nomes += [d["nome"] for _, d in saga.elenco] + [n for _, n in saga.grupos] + [a.titulo for a in saga.atos]
        nomes += [a.script.final_enemy[1] for a in saga.atos if a.script.final_enemy]
    nomes += [ITEMS[i]["nome"] for i in ("chapeu_compasso", "luvas_compasso", "botas_compasso", "casaco_compasso",
                                         "gibao_borrao", "moldura_prende", "diario_relojoeiro", "manual_moldura")]
    nomes.append(CONJUNTOS["vestes_compasso"]["nome"])
    com_mar = [n for n in nomes if any(re.search(rf"\b{p}\b", _fold(n)) for p in _MAR)]
    assert com_mar == []


# --------------------------------------------------------------------------- A Colmeia de Bronze


def test_enxame_aprende_o_dano_e_resiste_no_ato_seguinte():
    sheet = {}
    world, _ = _mundo(sheet, COLMEIA, 1)
    sheet = _concluir(sheet, world, "Lia protege o aprendiz", lambda w: None)
    world, _ = _mundo(sheet, COLMEIA, 2)
    zangao = next(e for e in world["inimigos"] if e["id"] == "zangao_afinador")
    assert zangao["enxame"] is True
    assert apply_resistance(10, "cortante", zangao) == 10
    apply_resistance(6, "fogo", zangao)
    assert zangao["aprendeu"] == ["cortante", "fogo"]
    sheet = _concluir(sheet, world, "Lia guarda o mapa do ninho")
    assert _contadores(sheet, COLMEIA)["enxameAprendeu"] == ["cortante", "fogo"]
    world, notas = _mundo(sheet, COLMEIA, 3)
    soldado = next(e for e in world["inimigos"] if e["id"] == "soldado_mil_oficios")
    assert {"cortante", "fogo"} <= set(soldado["resistencias"])
    assert apply_resistance(10, "cortante", soldado) == 5
    assert any("O enxame aprendeu" in n for n in notas)


def test_enxame_nunca_aprende_mais_de_quatro_tipos():
    novo = sagas_motor.atualizar_contadores({}, {"inimigos": [{"enxame": True, "aprendeu": ["a", "b", "c", "d", "e"]}]})
    assert novo["enxameAprendeu"] == ["a", "b", "c", "d"]


def test_pendula_escala_pelas_marcas_com_teto():
    sheet = {"campanhas": {"colmeia-de-bronze": {
        "concluidos": [1, 2, 3, 4, 5],
        "marcas": ["zangao_destruido", "herdeira_atacada", "guarda_destruido", "ordem_cumprida"],
        "contadores": {"enxameAprendeu": ["cortante", "fogo", "perfurante"]},
    }}}
    world, notas = _mundo(sheet, COLMEIA, 6)
    pendula = next(e for e in world["inimigos"] if e["id"] == "pendula_desperta")
    assert pendula["escalaVida"] <= sagas_motor.ESCALA_VIDA_MAX
    assert pendula["escalaAtaque"] <= sagas_motor.ESCALA_ATAQUE_MAX
    assert pendula["vida"] == 45 + pendula["escalaVida"] and pendula["vida"] > 45
    assert {"cortante", "fogo", "perfurante"} <= set(pendula["resistencias"])
    assert not any("negocia" in n.lower() for n in notas)


def test_herdeira_ouvida_sem_enxame_treinado_abre_negociacao():
    sheet = {"campanhas": {"colmeia-de-bronze": {"concluidos": [1, 2, 3, 4, 5], "marcas": ["herdeira_ouvida"]}}}
    world, notas = _mundo(sheet, COLMEIA, 6)
    pendula = next(e for e in world["inimigos"] if e["id"] == "pendula_desperta")
    assert pendula["vida"] == 45
    assert any("herdeira" in n.lower() or "pêndula" in n.lower() for n in notas)


def test_escalar_respeita_o_teto():
    chefe = {"vida": 40, "ataque": 5}
    for _ in range(10):
        sagas_motor.escalar_inimigo(chefe, 10, 2)
    assert chefe["vida"] == 70 and chefe["ataque"] == 9


def test_vestes_do_compasso_dao_iniciativa_e_nao_vendem():
    pecas = pecas_do_conjunto("vestes_compasso")
    assert len(pecas) == 4
    world = {"inventario": [p["nome"] for p in pecas], "equipados": {}}
    for peca in pecas[:2]:
        assert equip_item(world, peca["nome"], "artifice", ATTRS)["ok"]
    assert bonus_iniciativa(world)[0] == 1
    for peca in pecas[2:]:
        assert equip_item(world, peca["nome"], "artifice", ATTRS)["ok"]
    assert bonus_iniciativa(world)[0] == 2  # teto
    secoes = {s["id"] for s in vitrine()["secoes"]}
    assert "conjunto:vestes_compasso" not in secoes
    vendidos = {o.get("itemId") for s in vitrine()["secoes"] for o in s["ofertas"]}
    assert not vendidos & {p["id"] for p in pecas} and not vendidos & {"gibao_borrao", "moldura_prende"}


def test_diario_do_relojoeiro_le_o_inimigo_uma_vez_por_missao():
    sheet = blank_sheet("sombra", ATTRS)
    world = {"inventario": ["Diário do Relojoeiro Mudo"],
             "inimigos": [{"id": "x", "nome": "Guarda do Favo", "vida": 30, "ativo": True, "resistencias": ["fogo"]}]}
    linhas = _item_action(_heroi(), world, sheet, "leio o diario do relojoeiro", "s")
    assert "Guarda do Favo" in linhas[0] and "resiste a fogo" in linhas[0]
    assert "já mostrou" in _item_action(_heroi(), world, sheet, "leio o diario do relojoeiro", "s")[0]


def test_manual_da_moldura_da_vantagem_uma_vez_por_missao():
    sheet = blank_sheet("sombra", ATTRS)
    world = {"inventario": ["Manual da Moldura"]}
    assert "Vantagem" in _item_action(_heroi(), world, sheet, "leio o manual da moldura", "s")[0]
    assert world["vantagemProximoTeste"] == "Manual da Moldura"
    assert "já ensinou" in _item_action(_heroi(), world, sheet, "leio o manual da moldura", "s")[0]


def test_recompensas_das_sagas_apontam_para_itens_reais():
    assert validar() == []
    esperado = {"colmeia-ato-3": "chapeu_compasso", "colmeia-ato-4": "diario_relojoeiro", "colmeia-ato-6": "casaco_compasso",
                "retrato-ato-2": "gibao_borrao", "retrato-ato-5": "moldura_prende", "retrato-ato-6": "porta_6"}
    for rid, iid in esperado.items():
        assert iid in {descrever(n)["id"] for n in RECOMPENSAS_PODER[rid]["itens"]}, rid


# --------------------------------------------------------------------------- A Cidade Sem Retrato


def test_tinta_da_vantagem_apaga_lembranca_e_so_uma_dose_por_ato():
    sheet = {"campanhas": {"cidade-sem-retrato": {"concluidos": [1]}}}
    world, _ = _mundo(sheet, RETRATO, 2)
    assert world["tintaDisponivel"] is True
    linhas = sagas_motor.acao(world, "bebo a tinta de poder")
    assert "vantagem no próximo teste" in linhas[0] and "1 de 3" in linhas[0]
    assert world["vantagemProximoTeste"] == "tinta de poder"
    assert "já correu" in sagas_motor.acao(world, "bebo mais tinta")[0]
    sheet = _concluir(sheet, world, "Lia ajuda o grevista")
    contadores = _contadores(sheet, RETRATO)
    assert contadores["tintaNaPele"] == 1 and contadores["lembrancasApagadas"] == [sagas_motor.LEMBRANCAS[0]]
    world, notas = _mundo(sheet, RETRATO, 3)
    assert any(sagas_motor.LEMBRANCAS[0] in n for n in notas)


def test_sem_tinta_no_ato_beber_nao_e_acao():
    sheet = {}
    world, _ = _mundo(sheet, RETRATO, 1)
    assert sagas_motor.acao(world, "bebo a tinta") is None


def test_pele_cheia_de_tinta_recusa_dose():
    world = {"tintaDisponivel": True, "campanha": {"contadores": {"tintaNaPele": 3}}}
    assert "não aceita mais" in sagas_motor.acao(world, "bebo a tinta")[0]


def test_ouvidos_pintados_ouvem_planos_ate_serem_cobertos():
    sheet = {"campanhas": {"cidade-sem-retrato": {"concluidos": [1, 2]}}}
    world, _ = _mundo(sheet, RETRATO, 3)
    assert world["zonaOuvida"] is True
    assert sagas_motor.ouvidos(world, "Olho as flores da parede.") == []
    assert sagas_motor.ouvidos(world, "Digo a Íris: o plano é subir amanhã.")
    assert world["planosOuvidos"] == 1
    assert "cobre os ouvidos" in sagas_motor.acao(world, "cubro os ouvidos pintados com tinta")[0]
    assert sagas_motor.ouvidos(world, "Digo: vamos atacar esta noite.") == []
    assert world["planosOuvidos"] == 1
    sheet = _concluir(sheet, world, "Lia cobre os ouvidos pintados")
    assert "ouvidos_cobertos" in _marcas(sheet, RETRATO)
    assert _contadores(sheet, RETRATO)["planosOuvidos"] == 1


def test_tres_doses_de_tinta_tiram_a_opcao_de_quebrar_os_potes():
    base = {"concluidos": [1, 2, 3, 4, 5]}
    cheio = {"campanhas": {"cidade-sem-retrato": {**base, "contadores": {"tintaNaPele": 3}}}}
    world, notas = _mundo(cheio, RETRATO, 6)
    ouvinte = next(e for e in world["inimigos"] if e["id"] == "ouvinte")
    assert ouvinte["vida"] > 45 and any("Quebrar os potes não está mais ao alcance" in n for n in notas)
    cheio = _concluir(cheio, world, "Lia decide quebrar os potes de tinta")
    assert "potes_quebrados" not in _marcas(cheio, RETRATO)

    limpo = {"campanhas": {"cidade-sem-retrato": dict(base)}}
    world, _ = _mundo(limpo, RETRATO, 6)
    assert next(e for e in world["inimigos"] if e["id"] == "ouvinte")["vida"] == 45
    limpo = _concluir(limpo, world, "Lia decide quebrar os potes de tinta")
    assert "potes_quebrados" in _marcas(limpo, RETRATO)


def test_irmas_juntas_sobem_a_moldura_e_abrem_a_conversa():
    sheet = {"campanhas": {"cidade-sem-retrato": {
        "concluidos": [1, 2, 3, 4, 5], "elenco": {"iris": {"relacao": 1}, "sepia": {"relacao": 2}}}}}
    world, notas = _mundo(sheet, RETRATO, 6)
    assert any("Persuasão" in n for n in notas)
    nomes = {n["nome"] for n in world["npcs"]}
    assert {"Íris Vernis", "Sépia Vernis"} <= nomes


@pytest.mark.parametrize("texto,marca", [
    ("Lia entrega o pigmento a Sépia e à greve", "pigmento_com_greve"),
    ("Lia denuncia o pigmento à Galeria Alta", "pigmento_denunciado"),
    ("Lia destrói o estoque de pigmento", "pigmento_destruido"),
])
def test_destino_do_pigmento_vira_marca(texto, marca):
    sheet = {}
    world, _ = _mundo(sheet, RETRATO, 1)
    sheet = _concluir(sheet, world, texto)
    assert marca in _marcas(sheet, RETRATO)
