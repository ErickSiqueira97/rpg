"""Etapa 0 do plano de poderes: condições, reações, usos, marcas, área, afinidade e efeitos de item.

Tudo com semente fixa: o motor decide, o narrador só conta.
"""

import pytest

from app import techniques
from app.engine import condicoes as cond
from app.engine import reacoes, usos
from app.engine.combat import apply_resistance, enemy_save_bonus, resistance_note
from app.engine.effects import validar_efeito
from app.engine.equipment import EQUIPMENT, equip_item, unequip_item
from app.engine.resolve import resolve_action
from app.engine.rng import roller
from app.story import Character
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 14, "agilidade": 14, "vigor": 12, "percepcao": 12, "intelecto": 16, "essencia": 8}


def ficha(**extra):
    base = {"classeId": "grimorista", "nivel": 1, "reserva": "plena", "viaId": "grimorio", "peMax": 10,
            "salvaguardas": ["intelecto", "percepcao"]}
    base.update(extra)
    return base


def heroi(sheet=None):
    return Character("c", "u", "Lia", "Porto", "Grimorista", "", dict(ATTRS), sheet or ficha())


def mundo(**extra):
    base = {"vida": 20, "vidaMax": 20, "pe": 10, "peMax": 10, "energia": 10, "zona": "corpo", "inimigos": [
        {"id": "guarda", "nome": "Guarda", "vida": 40, "vidaMax": 40, "ca": 12, "ativo": True, "zona": "corpo",
         "ataque": 4, "dado": 6, "danoMod": 2}]}
    base.update(extra)
    return base


def turno(acao, *, sheet=None, world=None, intent=None, seed="s"):
    intent = intent or {"tipo": "nenhum", "intencao": "nenhum"}
    return resolve_action(character=heroi(sheet), world=em_combate(world or mundo()), action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


ATAQUE = {"tipo": "ataque", "intencao": "atacar"}
TECNICA = {"tipo": "tecnica", "intencao": "tecnica", "circulo": 1}


@pytest.fixture
def tecnica_extra(monkeypatch):
    """Registra técnicas de teste (o conteúdo de verdade entra nas Etapas 1 a 3)."""
    def registrar(**tecnica):
        tecnica = {"via": "grimorio", "circulo": 1, "dano": "", "fonte": "via", **tecnica}
        assert techniques.validar_tecnica(tecnica) == []
        monkeypatch.setitem(techniques.TECNICAS, tecnica["id"], tecnica)
        return tecnica
    return registrar


# ---------------------------------------------------------------- registro

def test_registro_valido_e_tem_as_novas():
    assert cond.validar_registro() == []
    assert set(cond.NOVAS) <= set(cond.CONDICOES)


def test_aplicar_passar_rodada_e_remover():
    alvo = {}
    assert cond.aplicar(alvo, "impedido", 2, cd=13, salvar="forca")
    assert not cond.aplicar(alvo, "inexistente", 1)
    assert cond.tem(alvo, "impedido") and alvo["condicaoSalvar"]["impedido"] == {"atributo": "forca", "cd": 13}
    assert cond.passar_rodada(alvo) == []
    assert cond.passar_rodada(alvo) == ["impedido"]
    assert alvo["condicoes"] == [] and "impedido" not in alvo.get("condicaoSalvar", {})


@pytest.mark.parametrize("cid,kind,esperado", [
    ("desorientado", "ataque", (False, True)),
    ("exausto", "pericia", (False, True)),
    ("escondido", "ataque", (True, False)),
    ("amaldicoado", "ataque", (False, False)),
])
def test_lados_proprios(cid, kind, esperado):
    alvo = {}
    cond.aplicar(alvo, cid)
    assert cond.lados_proprios(alvo, kind)[:2] == esperado


def test_lados_contra_caido_impedido_molhado_provocado():
    caido = {"condicoes": ["caido"]}
    assert cond.lados_contra(caido, corpo=True)[:2] == (True, False)
    assert cond.lados_contra(caido, corpo=False)[:2] == (False, True)
    assert cond.lados_contra({"condicoes": ["impedido"]})[:2] == (True, False)
    assert cond.lados_contra({"condicoes": ["escondido"]})[:2] == (False, True)
    molhado = {"condicoes": ["molhado"]}
    assert cond.lados_contra(molhado, dano="eletrico")[:2] == (True, False)
    assert cond.lados_contra(molhado, dano="fogo")[:2] == (False, False)
    provocado = {}
    cond.aplicar(provocado, "provocado", 1, fonte="tanque")
    assert cond.lados_contra({}, atacante=provocado, chave_defensor="mago")[:2] == (False, True)
    assert cond.lados_contra({}, atacante=provocado, chave_defensor="tanque")[:2] == (False, False)


def test_tentar_sair_com_salvaguarda():
    alvo = {}
    cond.aplicar(alvo, "impedido", 0, cd=10, salvar="forca")
    linhas = cond.tentar_sair(alvo, roller("x"), lambda _a: (30, False, False), "Guarda")
    assert not cond.tem(alvo, "impedido") and "sai de Impedido" in linhas[0]
    cond.aplicar(alvo, "impedido", 0, cd=40, salvar="forca")
    linhas = cond.tentar_sair(alvo, roller("x"), lambda _a: (0, False, False), "Guarda")
    assert cond.tem(alvo, "impedido") and "continua" in linhas[0]


# ---------------------------------------------------------------- no motor

def test_inimigo_sem_acao_perde_a_vez():
    world = mundo()
    # Rodadas contam a partir da rodada em que a condição entrou: aplicada antes da ação, 2 cobrem esta rodada.
    cond.aplicar(world["inimigos"][0], "sem_acao", 2)
    res = turno("ataco o guarda", world=world, intent=ATAQUE)
    texto = " ".join(res["linhas"])
    assert "Guarda perde a ação" in texto
    assert res["mundo"]["vida"] == 20


def test_heroi_sem_acao_perde_a_rodada():
    world = mundo()
    cond.aplicar(world, "sem_acao", 2)
    res = turno("ataco o guarda", world=world, intent=ATAQUE)
    assert "Você perde esta ação" in res["linhas"][0]
    assert res["mundo"]["inimigos"][0]["vida"] == 40  # não atacou
    assert not cond.tem(res["mundo"], "sem_acao")


def test_impedido_nao_troca_de_zona():
    world = mundo()
    cond.aplicar(world, "impedido", 3)
    res = turno("recuo para longe", world=world, intent={"tipo": "nenhum", "intencao": "nenhum", "zona": "longe"})
    assert res["mundo"]["zona"] == "corpo"
    assert any("impedido" in linha for linha in res["linhas"])


def test_alvo_impedido_da_vantagem_no_ataque():
    world = mundo()
    cond.aplicar(world["inimigos"][0], "impedido", 3)
    res = turno("ataco o guarda", world=world, intent=ATAQUE)
    assert res["rolagem"]["modo"] == "vantagem"
    assert "alvo impedido" in " ".join(res["linhas"])


def test_escondido_sai_ao_atacar():
    world = mundo()
    cond.aplicar(world, "escondido", 5)
    res = turno("ataco o guarda", world=world, intent=ATAQUE)
    assert res["rolagem"]["modo"] == "vantagem"
    assert not cond.tem(res["mundo"], "escondido")


def test_amaldicoado_bloqueia_cura_sem_gastar_pe():
    world = mundo(vida=5)
    cond.aplicar(world, "amaldicoado", 3)
    res = turno("uso Mãos que Curam", sheet=ficha(viaId="fe", deck=["fe_maos_curam"]), world=world, intent=TECNICA)
    assert "a cura não pega" in res["linhas"][0]
    assert res["mundo"]["vida"] == 5 and res["mundo"]["pe"] == 10


def test_salvaguarda_do_heroi_no_comeco_da_rodada():
    world = mundo()
    cond.aplicar(world, "impedido", 0, cd=2, salvar="forca")
    res = turno("observo", world=world)
    assert not cond.tem(res["mundo"], "impedido")
    assert "Você sai de Impedido" in res["linhas"][0]


def test_mesma_semente_mesmo_resultado():
    a = turno("ataco o guarda", world=mundo(), intent=ATAQUE, seed="fixa")
    b = turno("ataco o guarda", world=mundo(), intent=ATAQUE, seed="fixa")
    assert a["linhas"] == b["linhas"] and a["mundo"] == b["mundo"]


# ---------------------------------------------------------------- reações

@pytest.fixture
def reacao(monkeypatch):
    def registrar(rid, **definicao):
        assert reacoes.validar(definicao) == []
        monkeypatch.setitem(reacoes.REACOES, rid, {"nome": rid.title(), **definicao})
    return registrar


def test_reacao_bonus_ca_vira_erro_e_custa_pe(reacao):
    reacao("barreira_teste", evento="ao_ser_atingido", efeito={"tipo": "bonus_ca", "valor": 5}, custoPe=2)
    sheet = ficha(reacoes=["barreira_teste"])
    achou = False
    for i in range(300):
        sem = turno("ataco o guarda", world=mundo(), intent=ATAQUE, seed=f"b{i}")
        if not any("Guarda ataca" in l and "acerto" in l and "crítico" not in l for l in sem["linhas"]):
            continue
        com = turno("ataco o guarda", sheet=sheet, world=mundo(), intent=ATAQUE, seed=f"b{i}")
        reacao_linhas = [l for l in com["linhas"] if l.startswith("↺ Reação")]
        if reacao_linhas:
            achou = True
            assert "+5 de defesa" in reacao_linhas[0] and "-2 PE" in reacao_linhas[0]
            assert com["mundo"]["vida"] == 20
            assert com["mundo"]["pe"] == 8 and com["mundo"]["reacaoUsada"] is True
            break
    assert achou


def test_reacao_contra_ataque_quando_inimigo_erra(reacao):
    reacao("contra_teste", evento="inimigo_errou", efeito={"tipo": "contra_ataque", "desvantagem": True})
    sheet = ficha(reacoes=["contra_teste"])
    for i in range(300):
        res = turno("ataco o guarda", sheet=sheet, world=mundo(), intent=ATAQUE, seed=f"c{i}")
        if any("Guarda ataca" in l and "erro" in l for l in res["linhas"]):
            linhas = [l for l in res["linhas"] if l.startswith("↺ Reação")]
            assert len(linhas) == 1 and "(desvantagem)" in linhas[0]
            return
    raise AssertionError("nenhuma semente com erro do inimigo")


def test_uma_reacao_por_rodada(reacao):
    reacao("contra_teste", evento="inimigo_errou", efeito={"tipo": "contra_ataque"})
    world = mundo(reacaoUsada=True)
    assert reacoes.disponivel(world, ficha(reacoes=["contra_teste"]), "inimigo_errou") is None
    world["reacaoUsada"] = False
    assert reacoes.disponivel(world, ficha(reacoes=["contra_teste"]), "inimigo_errou")[0] == "contra_teste"


# ---------------------------------------------------------------- usos e marcas

def test_usos_por_periodo():
    world, sheet = {}, {}
    assert usos.gastar(world, sheet, "x", 1, "missao")
    assert not usos.gastar(world, sheet, "x", 1, "missao")
    assert usos.gastar(world, sheet, "r", 1, "rodada")
    usos.zerar(world, "rodada")
    assert usos.restantes(world, sheet, "r", 1, "rodada") == 1
    assert usos.restantes(world, sheet, "x", 1, "missao") == 0
    dia = 1_700_000_000
    assert usos.gastar(world, sheet, "d", 1, "dia", now=dia)
    assert not usos.gastar(world, sheet, "d", 1, "dia", now=dia + 60)
    assert usos.gastar(world, sheet, "d", 1, "dia", now=dia + 86400)
    assert "d" in sheet["usosDia"] and "d" not in world["usos"]


def test_descanso_longo_zera_usos_do_periodo():
    world = mundo(seguro=True)
    usos.gastar(world, {}, "t", 1, "descanso_longo")
    usos.gastar(world, {}, "m", 1, "missao")
    res = resolve_action(character=heroi(), world=world, action="descanso longo", intent={"intencao": "descansar_longo"},
                         seed="d", mode="saga", profile="normal", abertura=False, now=10**6)
    assert "t" not in res["mundo"]["usos"] and "m" in res["mundo"]["usos"]


def test_marcas_na_ficha():
    sheet = {}
    assert usos.marcar(sheet, "pacto", motivo="usou o pacto na ponte") == 1
    assert usos.marcar(sheet, "pacto", 2) == 3
    assert usos.marcas(sheet, "pacto") == 3 and usos.marcas(sheet, "bussola") == 0
    assert usos.resumo_marcas(sheet) == "pacto 3"
    assert sheet["marcas"]["pacto"]["historico"] == ["usou o pacto na ponte"]


def test_marcas_chegam_ao_narrador():
    from app.story import format_sheet

    sheet = ficha(marcas={"pacto": {"total": 2, "historico": []}})
    assert "Marcas (fato do motor, não mude os números): pacto 2" in format_sheet(heroi(sheet))


# ---------------------------------------------------------------- técnicas novas

def test_tecnica_de_condicao(tecnica_extra):
    tecnica_extra(id="t_prender", nome="Prisão de Teste", modo="condicao",
                  efeito={"condicao": "impedido", "rodadas": 2, "salvar": "forca", "sair": "forca"})
    world = mundo()
    world["inimigos"][0]["salvaguarda"] = -20  # falha sempre
    res = turno("uso Prisão de Teste no guarda", sheet=ficha(deck=["t_prender"]), world=world, intent=TECNICA)
    guarda = res["mundo"]["inimigos"][0]
    assert cond.tem(guarda, "impedido") or any("sai de Impedido" in l for l in res["linhas"])
    assert "falha: fica impedido" in " ".join(res["linhas"])
    assert res["mundo"]["pe"] == 8


def test_tecnica_de_area_metade_no_sucesso(tecnica_extra):
    tecnica_extra(id="t_area", nome="Chuva de Teste", modo="area", dano="fogo", efeito={"alvos": 2, "salvar": "agilidade"})
    world = mundo()
    world["inimigos"].append({"id": "b", "nome": "Bandido", "vida": 40, "vidaMax": 40, "ca": 10, "ativo": True,
                              "salvaguarda": 50, "vulnerabilidades": ["fogo"]})
    world["inimigos"].append({"id": "c", "nome": "Terceiro", "vida": 40, "vidaMax": 40, "ca": 10, "ativo": True})
    world["inimigos"][0]["salvaguarda"] = -20
    res = turno("lanço Chuva de Teste", sheet=ficha(deck=["t_area"]), world=world, intent=TECNICA)
    guarda, bandido, terceiro = res["mundo"]["inimigos"]
    cheio = 40 - guarda["vida"]
    assert cheio > 0
    assert 40 - bandido["vida"] == (cheio // 2) * 2  # metade, dobrada pela vulnerabilidade
    assert terceiro["vida"] == 40  # só 2 alvos
    assert "vulnerável a fogo: dano dobrado" in " ".join(res["linhas"])


def test_tecnica_de_utilidade_e_de_reacao(tecnica_extra, reacao):
    tecnica_extra(id="t_util", nome="Luz de Teste", modo="utilidade", efeito={"descricao": "ilumina a sala"})
    res = turno("uso Luz de Teste", sheet=ficha(deck=["t_util"]), world=mundo(inimigos=[]), intent=TECNICA)
    assert "ilumina a sala" in res["linhas"][0] and res["mundo"]["pe"] == 8
    reacao("barreira_teste", evento="ao_ser_atingido", efeito={"tipo": "bonus_ca", "valor": 5})
    tecnica_extra(id="t_reacao", nome="Escudo de Teste", modo="reacao", efeito={"reacao": "barreira_teste"})
    res = turno("uso Escudo de Teste", sheet=ficha(deck=["t_reacao"]), world=mundo(), intent=TECNICA)
    assert "é uma reação" in res["linhas"][0] and res["mundo"]["pe"] == 10
    assert reacoes.conhecidas(ficha(deck=["t_reacao"]))[0][1]["nome"] == "Escudo de Teste"


def test_tecnica_com_uso_por_missao(tecnica_extra):
    tecnica_extra(id="t_uma", nome="Parada de Teste", modo="condicao", usos={"limite": 1, "periodo": "missao"},
                  efeito={"condicao": "sem_acao", "rodadas": 1, "salvar": "intelecto"})
    sheet = ficha(deck=["t_uma"])
    primeira = turno("uso Parada de Teste", sheet=sheet, world=mundo(), intent=TECNICA)
    segunda = turno("uso Parada de Teste", sheet=sheet, world=primeira["mundo"], intent=TECNICA, seed="s2")
    assert "já foi usada o máximo" in segunda["linhas"][-1]


def test_validar_tecnica_recusa_modo_sem_campos():
    assert techniques.validar_tecnica({"id": "x", "modo": "condicao", "efeito": {}})
    assert techniques.validar_tecnica({"id": "x", "modo": "reacao", "efeito": {"reacao": "nao_existe"}})
    assert techniques.validar_tecnica({"id": "x", "modo": "voar"})
    assert all(techniques.validar_tecnica(t) == [] for t in techniques.TECNICAS.values())


# ---------------------------------------------------------------- afinidade

def test_afinidade_com_aviso():
    perfil = {"vulnerabilidades": ["fogo"], "resistencias": ["frio"], "imunidades": ["veneno"]}
    assert apply_resistance(7, "fogo", perfil) == 14
    assert resistance_note("fogo", perfil) == "vulnerável a fogo: dano dobrado"
    assert resistance_note("frio", perfil) == "resiste a frio: metade do dano"
    assert resistance_note("veneno", perfil) == "imune a veneno: sem dano"
    assert resistance_note("radiante", perfil) == ""


def test_salvaguarda_do_inimigo():
    assert enemy_save_bonus({"ataque": 5}, "forca") == 3
    assert enemy_save_bonus({"salvaguarda": 1}, "forca") == 1
    assert enemy_save_bonus({"salvaguardas": {"forca": 6}, "salvaguarda": 1}, "forca") == 6


# ---------------------------------------------------------------- efeitos de item

def test_validar_novos_efeitos_de_item():
    assert validar_efeito({"tipo": "bonus_ataque", "bonus": 2}) == []
    assert validar_efeito({"tipo": "bonus_ataque", "bonus": 9})
    assert validar_efeito({"tipo": "dano_extra", "dado": 6}) == []
    assert validar_efeito({"tipo": "dano_extra", "dado": 20})
    assert validar_efeito({"tipo": "maldicao", "custo_pv": 1}) == []
    assert validar_efeito({"tipo": "espaco_mochila", "bonus": 4}) == []
    assert validar_efeito({"tipo": "uso_por_missao", "usos": 1, "descricao": "abre uma porta"}) == []
    assert validar_efeito({"tipo": "revelar_mapa", "usos": 1}) == []
    assert validar_efeito({"tipo": "revelar_mapa"})


@pytest.fixture
def anel_maldito(monkeypatch):
    anel = {"id": "anel_teste", "nome": "um anel de teste", "slot": "acessorio",
            "efeitos": [{"tipo": "bonus_ataque", "bonus": 2}, {"tipo": "maldicao", "custo_pv": 1}]}
    monkeypatch.setitem(EQUIPMENT, "anel_teste", anel)
    return anel


def test_item_maldito_nao_sai_e_cobra_pv_em_combate(anel_maldito):
    world = mundo(inventario=["um anel de resistência ao fogo"], equipados={"acessorio": {"id": "anel_teste", "nome": "um anel de teste"}})
    troca = equip_item(world, "um anel de resistência ao fogo")
    assert troca["ok"] is False and "é maldito" in troca["linhas"][0]
    assert unequip_item(world, "acessorio")["ok"] is False
    res = turno("ataco o guarda", world=world, intent=ATAQUE, seed="m")
    assert "Maldição (anel de teste): -1 PV" in res["linhas"][0]
    assert "anel de teste +2" in " ".join(res["linhas"])


def test_dano_extra_e_espaco_de_mochila(monkeypatch):
    from app.engine.effects import capacidade_mochila, dano_extra_itens

    monkeypatch.setitem(EQUIPMENT, "luva_teste", {"id": "luva_teste", "nome": "uma luva de teste", "slot": "maos",
                                                  "efeitos": [{"tipo": "dano_extra", "dado": 4}, {"tipo": "espaco_mochila", "bonus": 3}]})
    world = {"equipados": {"maos": {"id": "luva_teste", "nome": "uma luva de teste"}}}
    assert dano_extra_itens(world) == [(4, "luva de teste 1d4")]
    assert capacidade_mochila(10, world) == 13
    assert capacidade_mochila(None, world) is None


def test_uso_de_item_por_missao(monkeypatch):
    from app.engine.effects import usar_efeito_item

    monkeypatch.setitem(EQUIPMENT, "chave_teste", {"id": "chave_teste", "nome": "a chave de teste", "slot": "acessorio",
                                                   "efeitos": [{"tipo": "uso_por_missao", "usos": 1, "descricao": "abre uma porta"}]})
    world = {"equipados": {"acessorio": {"id": "chave_teste", "nome": "a chave de teste"}}}
    assert usar_efeito_item(world, {}, "chave_teste", "uso_por_missao") == (True, "a chave de teste: abre uma porta.")
    assert usar_efeito_item(world, {}, "chave_teste", "uso_por_missao")[0] is False


def test_revelar_local_do_mapa():
    from app.mapas import mapa_da_saga, revelar_local

    sheet = {}
    antes = mapa_da_saga("cicatriz-do-multiverso", sheet)
    escondidos = [n for n in antes["nos"] if n["tipo"] == "local" and n["estado"] == "bloqueado"]
    if not escondidos:
        pytest.skip("mapa sem lugar escondido")
    titulo = revelar_local(sheet, "cicatriz-do-multiverso")
    assert titulo
    depois = mapa_da_saga("cicatriz-do-multiverso", sheet)
    assert any(n["titulo"] == titulo for n in depois["nos"])


def test_tela_conhece_todas_as_condicoes():
    import pathlib
    import re

    js = pathlib.Path(__file__).resolve().parent.parent.joinpath("static", "app.js").read_text(encoding="utf-8")
    bloco = js.split("const NOMES_CONDICAO = {", 1)[1].split("};", 1)[0]
    nomes = dict(re.findall(r'(\w+): "([^"]+)"', bloco))
    assert nomes == {cid: dados["nome"] for cid, dados in cond.CONDICOES.items()}
