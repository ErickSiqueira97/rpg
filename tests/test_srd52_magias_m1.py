"""SRD 5.2.1, Etapa 4, Lote M1: os 27 truques do SRD como técnicas (semente fixa).

Tabela aprovada pelo Erick em 16/12 (doc "Lote M1 das magias: os truques"): 8 truques novos na trilha das Vias,
4 pergaminhos com regra, 3 pergaminhos de cena que juntam 9 truques e 6 truques que o jogo já tinha.
"""

import json
from types import SimpleNamespace

from app import srd
from app.engine import condicoes as cond
from app.engine import magias_srd
from app.engine.acao_ataque import _perfil_do_ataque
from app.engine.acao_comum import _save_bonus
from app.engine.resolve import resolve_action
from app.grupo_comum import VITAIS, entregar_auxilios
from app.items import ITEMS
from app.narrator import PROTECTED_WORLD
from app.shop import COMERCIANTES
from app.story import Character
from app.techniques import (JA_EXISTEM_M1, MAGIAS_M1, TECNICAS, TRILHA_M1, aprendidas, publica, trilha_da_via,
                            validar_tecnica)
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 10, "agilidade": 12, "vigor": 12, "percepcao": 16, "intelecto": 16, "essencia": 16}
TECNICA = {"tipo": "tecnica", "intencao": "tecnica", "circulo": 0}
ATAQUE = {"tipo": "ataque", "intencao": "atacar"}
NOMES_TRILHA = ["Selo da Brasa", "Estalo de Aura", "Sopro de Geada", "Escárnio", "Palavra de Rumo", "Toque de Bobina",
                "Cuspe de Peçonha", "Madeira Firme"]
NOMES_PERGAMINHO = ["Fagulha da Vigília", "Golpe Certo", "Amparo", "Gole de Caldo", "Luzes e Sinais", "Mãos de Ofício",
                    "Sopro do Mato"]


def ficha(via="grimorio", deck=(), nivel=1, classe="grimorista", **extra):
    base = {"classeId": classe, "nivel": nivel, "reserva": "plena", "viaId": via, "peMax": 6,
            "salvaguardas": ["intelecto", "percepcao"], "tecnicasConcedidas": list(deck), "deck": list(deck)}
    base.update(extra)
    return base


def mundo(**extra):
    base = {"vida": 20, "vidaMax": 20, "pe": 6, "peMax": 6, "energia": 6, "zona": "corpo", "inimigos": [
        {"id": "guarda", "nome": "Guarda", "vida": 60, "vidaMax": 60, "ca": 1, "ativo": True, "zona": "corpo",
         "ataque": -10, "dado": 4, "danoMod": 0, "salvaguarda": -20}]}
    base.update(extra)
    return base


def turno(acao, sheet, world=None, seed="s", intent=TECNICA):
    heroi = Character("c", "u", "Lia", "Porto", "Grimorista", "", dict(ATTRS), sheet)
    return resolve_action(character=heroi, world=em_combate(world or mundo()), action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def _truques_do_filtro() -> dict[str, str]:
    filtro = json.loads((srd.PASTA / "filtro.json").read_text(encoding="utf-8"))
    return {"spells:" + r["index"]: r["status"] for r in filtro["tipos"]["spells"] if r["nivel"] == 0}


def _acertou(res) -> bool:
    return (res["rolagem"] or {}).get("resultado") == "sucesso"


# ---------------------------------------------------------------- o lote inteiro

def test_os_27_truques_do_srd_estao_no_jogo_e_nenhum_esta_fora():
    truques = _truques_do_filtro()
    assert len(truques) == 27 and "fora" not in truques.values()
    origens = [t.get("origem_srd") for t in TECNICAS.values() if str(t.get("origem_srd") or "").startswith("spells:")]
    juntas = [o for t in TECNICAS.values() for o in t.get("juntaSrd") or []]
    assert sorted(o for o in origens + juntas if o in truques) == sorted(truques)  # cada truque uma vez só


def test_tecnicas_novas_validas_com_os_nomes_aprovados():
    assert [t["nome"] for t in TRILHA_M1] == NOMES_TRILHA
    assert [t["nome"] for t in MAGIAS_M1] == NOMES_PERGAMINHO
    for t in TRILHA_M1 + MAGIAS_M1:
        tecnica = TECNICAS[t["id"]]
        assert validar_tecnica(tecnica) == [], t["id"]
        assert tecnica["circulo"] == 0 and publica(tecnica)["efeito"] == t["descricao"]
    assert all(TECNICAS[t["id"]]["fonte"] == "via" for t in TRILHA_M1)
    assert all(TECNICAS[t["id"]]["fonte"] == "pergaminho" for t in MAGIAS_M1)
    assert {tid: TECNICAS[tid]["origem_srd"] for tid in JA_EXISTEM_M1} == JA_EXISTEM_M1


def test_validador_pega_condicao_e_auxilio_errados():
    ruim = {"id": "x", "modo": "ataque", "efeito": {"aoAcertar": {"condicao": "voando"}, "auxilio": "cura_total"}}
    assert validar_tecnica(ruim) == ["x: condição inválida ao acertar (voando)", "x: auxílio desconhecido"]


def test_cada_via_ganha_um_truque_novo_na_trilha_desde_o_nivel_1():
    for truque in TRILHA_M1:
        sheet = ficha(via=truque["via"])
        assert truque["id"] in aprendidas(sheet), truque["id"]
        trilha = trilha_da_via(sheet, [{"id": tid, "raridade": "", "naipe": "", "arte": None, "situacao": "pronta"}
                                       for tid in aprendidas(sheet)])
        assert truque["id"] in [n["id"] for n in trilha["nos"]]


def test_pergaminhos_novos_na_loja_a_100_runas_e_fora_da_trilha():
    ofertas = {o["id"]: o for o in COMERCIANTES["porto_vespera"]["ofertas"] if isinstance(o, dict)}
    for magia in MAGIAS_M1:
        chave = "pergaminho_" + magia["id"]
        assert chave in ITEMS and ITEMS[chave]["mecanica"]["conjura"] == magia["id"]
        assert ofertas[chave]["preco"] == 100
    sheet = ficha(via="fe", nivel=3)
    assert "magia_amparo" not in aprendidas(sheet)  # pergaminho: só depois de estudar e aprender


def test_nomes_sem_termo_proibido_e_no_maximo_1_em_5_de_mar():
    from app.termos import termos_proibidos

    mar = {"sal", "maré", "mar", "farol", "convés", "gaivota", "porto", "cais", "onda", "náufrago", "peixe", "rede"}
    novas = TRILHA_M1 + MAGIAS_M1
    nomes = [t["nome"] for t in novas]
    assert len([n for n in nomes if set(n.casefold().split()) & mar]) * 5 <= len(nomes)
    assert termos_proibidos(" ".join(nomes + [t["descricao"] for t in novas])) == []


# ---------------------------------------------------------------- condição ao acertar

def test_sopro_de_geada_deixa_o_alvo_lento():
    res = turno("uso Sopro de Geada no guarda", ficha(deck=["grimorio_sopro_geada"]))
    assert _acertou(res) and "lento por 1 rodada" in res["linhas"][0]
    assert res["mundo"]["inimigos"][0]["vida"] < 60 and res["mundo"]["pe"] == 6  # truque: grátis


def test_escarnio_enfraquece_e_toque_de_bobina_deixa_lento():
    res = turno("uso Escárnio no guarda", ficha(via="rancor", deck=["rancor_escarnio"]))
    assert _acertou(res) and "enfraquecido" in res["linhas"][0]
    bobina = turno("uso Toque de Bobina no guarda", ficha(via="engenho", deck=["engenho_toque_bobina"]))
    assert _acertou(bobina) and "lento" in bobina["linhas"][0]


def test_condicao_ao_acertar_dura_a_vez_do_inimigo_e_some_na_rodada_seguinte():
    alvo = {"nome": "Guarda"}
    assert magias_srd.ao_acertar({"aoAcertar": {"condicao": "lento", "rodadas": 1}}, alvo, "heroi") == ["lento por 1 rodada"]
    assert cond.tem(alvo, "lento")
    cond.passar_rodada(alvo)
    assert not cond.tem(alvo, "lento")


def test_fagulha_da_vigilia_tira_invisivel_e_escondido():
    world = mundo()
    cond.aplicar(world["inimigos"][0], "invisivel", 5)
    cond.aplicar(world["inimigos"][0], "escondido", 5)
    res = turno("uso Fagulha da Vigília no guarda", ficha(via="fe", deck=["magia_fagulha_vigilia"]), world=world)
    inimigo = res["mundo"]["inimigos"][0]
    assert _acertou(res) and "deixa de estar invisível e escondido" in res["linhas"][0]
    assert not cond.tem(inimigo, "invisivel") and not cond.tem(inimigo, "escondido")


def test_truques_de_dano_simples_acertam_com_o_tipo_certo():
    for tid, via, tipo in (("folego_selo_brasa", "folego_interior", "fogo"), ("aura_estalo", "aura", "trovao"),
                           ("sangue_cuspe_peconha", "sangue", "veneno")):
        res = turno(f"uso {TECNICAS[tid]['nome']} no guarda", ficha(via=via, deck=[tid]))
        assert _acertou(res) and tipo in res["linhas"][0], tid


# ---------------------------------------------------------------- auxílio no solo

def test_palavra_de_rumo_da_um_d4_de_bonus_que_nao_acumula():
    sheet = ficha(via="fe", deck=["fe_palavra_rumo"])
    res = turno("uso Palavra de Rumo", sheet, world=mundo(inimigos=[]))
    assert res["mundo"]["dadosBonus"] == [{"dado": 4, "fonte": "Palavra de Rumo"}]
    de_novo = turno("uso Palavra de Rumo", sheet, world=res["mundo"], seed="2")
    assert de_novo["mundo"]["dadosBonus"] == [{"dado": 4, "fonte": "Palavra de Rumo"}]


def test_amparo_guarda_1d4_e_a_proxima_salvaguarda_gasta():
    sheet = ficha(via="fe", deck=["magia_amparo"])
    res = turno("uso Amparo", sheet, world=mundo(inimigos=[]))
    valor = res["mundo"]["amparo"]["valor"]
    assert 1 <= valor <= 4 and f"guarda +{valor}" in " ".join(res["linhas"])
    heroi = Character("c", "u", "Lia", "Porto", "Grimorista", "", dict(ATTRS), sheet)
    world = res["mundo"]
    sem = _save_bonus(heroi, sheet, {"vida": 20}, "vigor")[0]
    assert _save_bonus(heroi, sheet, world, "vigor")[0] == sem + valor
    assert "amparo" not in world and _save_bonus(heroi, sheet, world, "vigor")[0] == sem


def test_gole_de_caldo_so_na_campanha_em_grupo():
    res = turno("uso Gole de Caldo", ficha(via="culinaria", deck=["magia_gole_caldo"]), world=mundo(inimigos=[]))
    assert "só vale na campanha em grupo" in res["linhas"][0] and res["rolagem"] is None


# ---------------------------------------------------------------- arma com o atributo da Via

def _perfil(world, classe="grimorista"):
    a = SimpleNamespace(level=1, class_id=classe)
    _perfil_do_ataque(Character("c", "u", "Lia", "Porto", "X", "", dict(ATTRS), {}), world, ficha(classe=classe), a)
    return a


def test_madeira_firme_troca_o_atributo_e_o_dado_por_10_rodadas():
    sheet = ficha(via="transmutacao", deck=["trans_madeira_firme"])
    res = turno("uso Madeira Firme", sheet, world=mundo(inimigos=[]))
    world = res["mundo"]
    assert world["armaDaVia"] == {"atributo": "intelecto", "dado": 8, "rodadas": 10, "fonte": "Madeira Firme"}
    a = _perfil(world)
    assert a.ability == "intelecto" and a.sides == 8  # o golpe do Grimorista é d6
    assert _perfil(world, classe="artifice").ability == "agilidade"  # à distância não muda
    ataque = turno("ataco o guarda", sheet, world=world, seed="3", intent=ATAQUE)
    assert ataque["rolagem"]["atributo"] == "intelecto"
    world = ataque["mundo"]
    assert world["armaDaVia"]["rodadas"] == 9  # a rodada do ataque já contou
    for _ in range(9):
        linhas = magias_srd.passar_rodada(world)
    assert "armaDaVia" not in world and linhas == ["Madeira Firme se desfaz: a arma volta ao normal."]


def test_golpe_certo_vale_so_no_proximo_golpe_com_arma():
    sheet = ficha(via="grimorio", deck=["magia_golpe_certo"])
    res = turno("uso Golpe Certo", sheet, world=mundo(inimigos=[]))
    world = res["mundo"]
    assert world["golpeCerto"] == {"atributo": "intelecto", "fonte": "Golpe Certo"}
    assert _perfil(world).ability == "intelecto" and "golpeCerto" not in world
    assert _perfil(world).ability == "agilidade"


# ---------------------------------------------------------------- campanha em grupo

def _mesa(**herois):
    return {"grupo": {"herois": herois}}


def test_no_grupo_o_auxilio_vai_para_o_aliado_citado():
    sheet = ficha(via="fe", deck=["fe_palavra_rumo"])
    res = turno("uso Palavra de Rumo em Bruno, antes da escalada", sheet, world=mundo(inimigos=[], heroiChave="u1"))
    assert "dadosBonus" not in res["mundo"] and len(res["mundo"]["auxilios"]) == 1
    mesa = _mesa(u1={"vida": 20}, u2={"vida": 18})
    mesa["auxilios"] = res["mundo"]["auxilios"]
    linhas = entregar_auxilios(mesa, {"u1": "Lia Prado", "u2": "Bruno Sá"})
    assert mesa["grupo"]["herois"]["u2"]["dadosBonus"] == [{"dado": 4, "fonte": "Palavra de Rumo"}]
    assert "dadosBonus" not in mesa["grupo"]["herois"]["u1"] and "auxilios" not in mesa
    assert linhas == ['Palavra de Rumo: Bruno Sá ganha 1d4 para somar num teste de perícia que falhar ("somo o dado de bônus").']


def test_no_grupo_sem_nome_o_auxilio_fica_com_quem_usou():
    mesa = _mesa(u1={"vida": 20}, u2={"vida": 18})
    mesa["auxilios"] = [{"tipo": "amparo", "dado": 4, "valor": 3, "fonte": "Amparo", "de": "u1", "texto": "uso amparo"}]
    entregar_auxilios(mesa, {"u1": "Lia", "u2": "Bruno"})
    assert mesa["grupo"]["herois"]["u1"]["amparo"] == {"valor": 3, "fonte": "Amparo"}


def test_gole_de_caldo_estabiliza_o_aliado_caido():
    sheet = ficha(via="culinaria", deck=["magia_gole_caldo"])
    res = turno("uso Gole de Caldo", sheet, world=mundo(inimigos=[], heroiChave="u1"))
    assert res["mundo"]["auxilios"][0]["tipo"] == "estabilizar"
    morte = {"sucessos": 1, "falhas": 2, "estavel": False}
    mesa = _mesa(u1={"vida": 20}, u2={"vida": 0, "morte": dict(morte)}, u3={"vida": 0, "morte": dict(morte)})
    mesa["auxilios"] = [{**res["mundo"]["auxilios"][0], "texto": "dou o gole de caldo para a Rita"}]
    entregar_auxilios(mesa, {"u1": "Lia", "u2": "Bruno", "u3": "Rita"})
    assert mesa["grupo"]["herois"]["u3"]["morte"] == {"sucessos": 0, "falhas": 0, "estavel": True}
    assert mesa["grupo"]["herois"]["u2"]["morte"] == morte  # só o citado
    ninguem = _mesa(u1={"vida": 20}, u2={"vida": 5})
    ninguem["auxilios"] = [{"tipo": "estabilizar", "fonte": "Gole de Caldo", "de": "u1", "texto": "uso"}]
    assert entregar_auxilios(ninguem, {"u1": "Lia", "u2": "Bruno"}) == ["Gole de Caldo: nenhum aliado caído perto para receber."]


def test_gole_de_caldo_respeita_a_frente_de_cada_heroi():
    mesa = {"grupo": {"frentes": [["a", "A"], ["b", "B"]], "herois": {
        "u1": {"vida": 20, "local": "a"}, "u2": {"vida": 0, "local": "b"}, "u3": {"vida": 0, "local": "a"}}}}
    mesa["auxilios"] = [{"tipo": "estabilizar", "fonte": "Gole de Caldo", "de": "u1", "texto": "uso"}]
    entregar_auxilios(mesa, {"u1": "Lia", "u2": "Bruno", "u3": "Rita"})
    assert mesa["grupo"]["herois"]["u3"]["morte"]["estavel"] and "morte" not in mesa["grupo"]["herois"]["u2"]


def test_estado_novo_e_de_cada_heroi_e_o_narrador_nao_mexe():
    assert {"amparo", "armaDaVia", "golpeCerto", "dadosBonus"} <= set(VITAIS)
    assert {"amparo", "armaDaVia", "golpeCerto", "auxilios"} <= set(PROTECTED_WORLD)
