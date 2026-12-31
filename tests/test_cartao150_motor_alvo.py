"""Cartão 150 (Bambu jogando, 24/12): o motor lia a ação do jogador errado.

Régua do Erick: ação clara executa exatamente o que o jogador disse; ação ambígua ou sem alvo pergunta antes;
o motor nunca cobra PE, item ou turno por uma interpretação que o jogador não confirmou.

1. Cura citando o aliado X não cai em Y (nem em quem lançou).
2. Técnica não é classificada nem executada como poção.
3. "Ataco e fujo" não executa a fuga sem o jogador decidir.
"""

import json

from app.engine.resolve import resolve_action
from app.grupo_comum import entregar_auxilios
from app.story import Character
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 12, "agilidade": 12, "vigor": 12, "percepcao": 16, "intelecto": 10, "essencia": 16}
TECNICA = {"tipo": "tecnica", "intencao": "tecnica", "cura": True}


def _curandeira(*deck):
    sheet = {"classeId": "grimorista", "nivel": 3, "reserva": "plena", "viaId": "fe", "peMax": 8,
             "tecnicasConcedidas": list(deck), "deck": list(deck)}
    return Character("c", "u1", "Rosa Vale", "Porto", "Curandeira", "", dict(ATTRS), sheet)


def _visao(**extra):
    """O mundo como a mesa entrega ao motor para a Rosa (u1): Lia (u2) e Bruno (u3) estão na mesma cena."""
    w = {"vida": 12, "vidaMax": 20, "pe": 8, "peMax": 8, "energia": 8, "zona": "corpo", "condicoes": [], "inventario": [],
         "inimigos": [], "npcs": [], "lugar": "Ponte", "heroiChave": "u1", "rodadaGrupo": 3,
         "aliadosDaMesa": [{"id": "u2", "nome": "Lia Prado", "perto": True}, {"id": "u3", "nome": "Bruno Sá", "perto": True}]}
    w.update(extra)
    return w


def _mesa(resolvido: dict) -> dict:
    return {"grupo": {"herois": {"u1": {"vida": resolvido["vida"], "vidaMax": 20},
                                 "u2": {"vida": 4, "vidaMax": 18}, "u3": {"vida": 9, "vidaMax": 22}}},
            "auxilios": resolvido.get("auxilios") or []}


def _agir(character, world, texto, intent, seed="s150"):
    return resolve_action(character=character, world=json.loads(json.dumps(world)), action=texto, intent=dict(intent),
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


NOMES = {"u1": "Rosa Vale", "u2": "Lia Prado", "u3": "Bruno Sá"}


# ------------------------------------------------------------------ 1. cura no aliado citado

def test_cura_citando_lia_cai_na_lia_e_nao_em_quem_lancou():
    res = _agir(_curandeira("magia_cura_basica"), _visao(), "Uso Ponto Firme na Lia, que está sangrando", TECNICA)
    mundo = res["mundo"]
    assert mundo["vida"] == 12, "a cura caiu em quem lançou, não na Lia citada"
    assert mundo["pe"] < 8  # a técnica saiu: o PE foi pago por uma ação clara
    mesa = _mesa(mundo)
    linhas = entregar_auxilios(mesa, NOMES)
    assert mesa["grupo"]["herois"]["u2"]["vida"] > 4, linhas
    assert mesa["grupo"]["herois"]["u3"]["vida"] == 9 and mesa["grupo"]["herois"]["u1"]["vida"] == 12


def test_cura_vai_para_quem_a_frase_cura_mesmo_citando_outro_aliado_antes():
    res = _agir(_curandeira("magia_palavra_ergue"), _visao(), "Lia segura a porta e eu uso Palavra que Ergue no Bruno",
                TECNICA)
    mesa = _mesa(res["mundo"])
    entregar_auxilios(mesa, NOMES)
    assert mesa["grupo"]["herois"]["u3"]["vida"] > 9, "a cura foi para a Lia, citada antes, e não para o Bruno curado"
    assert mesa["grupo"]["herois"]["u2"]["vida"] == 4


def test_cura_sem_alvo_na_mesa_pergunta_e_nao_cobra_pe():
    res = _agir(_curandeira("magia_cura_basica"), _visao(), "Uso Ponto Firme.", TECNICA)
    mundo = res["mundo"]
    texto = "\n".join(res["linhas"])
    assert mundo["pe"] == 8 and mundo["vida"] == 12 and not mundo.get("auxilios")
    assert "Em quem" in texto and "Lia Prado" in texto and "Bruno Sá" in texto
    assert res.get("rolagem") is None and res.get("semRodada")


def test_cura_em_mim_na_mesa_cura_quem_lancou():
    res = _agir(_curandeira("magia_cura_basica"), _visao(), "Uso Ponto Firme em mim", TECNICA)
    assert res["mundo"]["vida"] > 12 and not res["mundo"].get("auxilios")


def test_cura_no_solo_segue_curando_o_heroi():
    world = _visao()
    for chave in ("heroiChave", "rodadaGrupo", "aliadosDaMesa"):
        world.pop(chave)
    res = _agir(_curandeira("magia_cura_basica"), world, "Uso Ponto Firme.", TECNICA)
    assert res["mundo"]["vida"] > 12


def test_auxilio_em_mim_cura_quem_lancou():
    res = _agir(_curandeira("magia_palavra_ergue"), _visao(), "Uso Palavra que Ergue em mim", TECNICA)
    mesa = _mesa(res["mundo"])
    entregar_auxilios(mesa, NOMES)
    assert mesa["grupo"]["herois"]["u1"]["vida"] > 12
    assert mesa["grupo"]["herois"]["u2"]["vida"] == 4 and mesa["grupo"]["herois"]["u3"]["vida"] == 9


def test_cura_citando_quem_nao_esta_na_mesa_pergunta_e_nao_cobra():
    res = _agir(_curandeira("magia_cura_basica"), _visao(), "Uso Ponto Firme na Maíra", TECNICA)
    mundo = res["mundo"]
    assert mundo["pe"] == 8 and mundo["vida"] == 12 and not mundo.get("auxilios")
    assert any("Em quem" in linha for linha in res["linhas"])


# ------------------------------------------------------------------ 2. técnica não vira poção

def test_botao_de_tecnica_de_cura_nao_bebe_a_pocao():
    from app.techniques import TECNICAS

    tid = next(t for t, d in TECNICAS.items() if d["nome"] == "Mãos que Curam")
    heroi = _curandeira(tid)
    world = _visao(inventario=["Poção de Cura", "Corda"])
    for chave in ("heroiChave", "rodadaGrupo", "aliadosDaMesa"):
        world.pop(chave)
    res = _agir(heroi, world, "Uso Mãos que Curam.", TECNICA)
    assert res["mundo"]["inventario"].count("Poção de Cura") == 1, "a técnica foi lida como a poção da mochila"
    assert any("Mãos que Curam" in linha for linha in res["linhas"])


def test_tecnica_para_curar_alguem_nao_bebe_a_pocao():
    world = _visao(inventario=["Poção de Cura"])
    res = _agir(_curandeira("magia_cura_basica"), world, "Uso Ponto Firme na Lia para curar o corte", TECNICA)
    assert res["mundo"]["inventario"] == ["Poção de Cura"]


def test_pedir_a_pocao_pelo_nome_segue_bebendo():
    world = _visao(inventario=["Poção de Cura"])
    for chave in ("heroiChave", "rodadaGrupo", "aliadosDaMesa"):
        world.pop(chave)
    res = _agir(_curandeira("magia_cura_basica"), world, "Uso a Poção de Cura", {"tipo": "nenhum", "intencao": "nenhum"})
    assert res["mundo"]["inventario"] == [] and res["mundo"]["vida"] > 12


def test_tecnica_na_mesa_com_pocao_na_mochila_nao_bebe():
    from app.techniques import TECNICAS

    tid = next(t for t, d in TECNICAS.items() if d["nome"] == "Mãos que Curam")
    world = _visao(inventario=["Poção de Cura"])
    res = _agir(_curandeira(tid), world, "Uso Mãos que Curam na Lia", TECNICA)
    assert res["mundo"]["inventario"] == ["Poção de Cura"]
    mesa = _mesa(res["mundo"])
    entregar_auxilios(mesa, NOMES)
    assert mesa["grupo"]["herois"]["u2"]["vida"] > 4


def test_tomo_a_pocao_pelo_nome_bebe():
    world = _visao(inventario=["Poção de Cura"])
    for chave in ("heroiChave", "rodadaGrupo", "aliadosDaMesa"):
        world.pop(chave)
    res = _agir(_curandeira("magia_cura_basica"), world, "Tomo a Poção de Cura", {"tipo": "nenhum", "intencao": "nenhum"})
    assert res["mundo"]["inventario"] == [] and res["mundo"]["vida"] > 12


# ------------------------------------------------------------------ 3. ataque não é fuga

def _luta(**extra):
    world = {"vida": 30, "vidaMax": 30, "pe": 4, "peMax": 4, "zona": "corpo", "condicoes": [], "inventario": [],
             "objetivoStatus": "ativa", "roteiroId": "farol-de-vespera", "progressoConclusao": {"guardiaoDerrotado": False},
             "marcosConclusao": [{"id": "guardiaoDerrotado", "rotulo": "Guardião superado", "tipo": "inimigo"}],
             "inimigos": [{"id": "guardiao", "nome": "Guardião", "vida": 30, "vidaMax": 30, "ca": 12, "ataque": 4,
                           "dado": 6, "zona": "corpo", "ativo": True, "final": True}]}
    world.update(extra)
    return em_combate(world)


def _lutador():
    from app.catalog import ensure_level_one_marks
    from app.engine.sheet import blank_sheet

    return Character("c", "u", "Rin", "Porto", "cacador", "", ATTRS, ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def test_ataco_e_fujo_pergunta_antes_e_nao_rola_fuga():
    res = _agir(_lutador(), _luta(), "Ataco o Guardião e fujo", {"tipo": "pericia", "intencao": "fugir", "dificuldade": "medio"})
    mundo = res["mundo"]
    texto = "\n".join(res["linhas"])
    assert "Fuga" not in texto and not mundo.get("fugaDoCombate"), "a fuga foi executada sem o jogador decidir"
    assert res.get("rolagem") is None and res.get("semRodada")
    assert not (mundo.get("turno") or {}).get("acao", {}).get("usada")
    assert mundo["inimigos"][0]["vida"] == 30 and mundo["vida"] == 30  # nada rolado, inimigo nenhum agiu
    assert {b["id"] for b in mundo.get("opcoesRepeticao") or []} == {"so_atacar", "so_fugir"}


def test_ataque_que_o_arbitro_leu_como_fuga_e_ataque():
    res = _agir(_lutador(), _luta(), "Ataco o Guardião com a espada e recuo um passo",
                {"tipo": "pericia", "intencao": "fugir", "dificuldade": "medio"})
    assert not res["mundo"].get("fugaDoCombate")
    assert (res.get("rolagem") or {}).get("tipo") == "ataque", res["linhas"]


def test_os_botoes_da_pergunta_resolvem_sem_perguntar_de_novo():
    res = _agir(_lutador(), _luta(), "Ataco o Guardião e fujo", {"tipo": "ataque", "intencao": "atacar"})
    botoes = {b["id"]: b["texto"] for b in res["mundo"]["opcoesRepeticao"]}
    atacar = _agir(_lutador(), _luta(), botoes["so_atacar"], {"tipo": "ataque", "intencao": "atacar"}, seed="a")
    assert (atacar.get("rolagem") or {}).get("tipo") == "ataque"
    fugir = _agir(_lutador(), _luta(), botoes["so_fugir"], {"tipo": "pericia", "intencao": "fugir"}, seed="f")
    assert any("Fuga" in linha for linha in fugir["linhas"])


def test_fugir_claro_segue_fugindo():
    res = _agir(_lutador(), _luta(), "Fujo da luta, correndo para longe", {"tipo": "pericia", "intencao": "fugir"})
    assert any("Fuga" in linha for linha in res["linhas"])


# Verificação da mesa (conta 3, 25/12): a fuga NEGADA no texto não é pedido de fuga. "Não fujo! Ataco o
# Guardião" é um ataque claro, mas a palavra negada disparava a pergunta "Atacar ou fugir?" — e, com o
# árbitro dizendo "fugir", a correção fuga_sem_pedido também não valia, porque o texto "tinha" fuga.

def test_negacao_nao_fujo_ataca_sem_perguntar():
    res = _agir(_lutador(), _luta(), "Não fujo! Ataco o Guardião com a espada.", {"tipo": "ataque", "intencao": "atacar"})
    assert (res.get("rolagem") or {}).get("tipo") == "ataque"
    assert not res.get("semRodada")


def test_negacao_nao_vou_fugir_ataca_sem_perguntar():
    res = _agir(_lutador(), _luta(), "Não vou fugir. Ataco o Guardião com tudo.", {"tipo": "ataque", "intencao": "atacar"})
    assert (res.get("rolagem") or {}).get("tipo") == "ataque"
    assert not res.get("semRodada")


def test_negacao_com_arbitro_dizendo_fuga_vira_ataque():
    res = _agir(_lutador(), _luta(), "Não fujo! Ataco o Guardião com a espada.",
                {"tipo": "pericia", "intencao": "fugir", "dificuldade": "medio"})
    assert (res.get("rolagem") or {}).get("tipo") == "ataque"
    assert not res["mundo"].get("fugaDoCombate")


def test_sem_fugir_ataca_sem_perguntar():
    res = _agir(_lutador(), _luta(), "Sem fugir! Ataco o Guardião.", {"tipo": "ataque", "intencao": "atacar"})
    assert (res.get("rolagem") or {}).get("tipo") == "ataque"
    assert not res.get("semRodada")


def test_nao_longe_da_fuga_nao_anula_o_pedido():
    res = _agir(_lutador(), _luta(), "Não tenho medo. Fujo da luta!",
                {"tipo": "pericia", "intencao": "fugir", "dificuldade": "medio"})
    assert any("Fuga" in linha for linha in res["linhas"])


def test_ataco_e_depois_fujo_pergunta():
    res = _agir(_lutador(), _luta(), "Ataco o Guardião e depois fujo", {"tipo": "ataque", "intencao": "atacar"})
    assert res.get("semRodada") and res["mundo"].get("opcoesRepeticao")


def test_recuo_e_ataco_com_intencao_de_ataque_ataca():
    res = _agir(_lutador(), _luta(), "Recuo um passo e ataco o Guardião", {"tipo": "ataque", "intencao": "atacar"})
    assert (res.get("rolagem") or {}).get("tipo") == "ataque"


# ------------------------------------------------------------------ a mesa entrega os aliados ao motor

def test_a_mesa_diz_ao_motor_quem_sao_os_aliados_e_a_chave_nao_fica_no_mundo_comum():
    from app.grupo_comum import _devolver, _visao, aliados_da_mesa

    mesa = {"grupo": {"frentes": [["a", "A"], ["b", "B"]], "herois": {
        "u1": {"vida": 12, "vidaMax": 20, "local": "a"}, "u2": {"vida": 4, "vidaMax": 18, "local": "a"},
        "u3": {"vida": 9, "vidaMax": 22, "local": "b"}}}, "inimigos": []}
    aliados = aliados_da_mesa(mesa, "u1", NOMES)
    assert aliados == [{"id": "u2", "nome": "Lia Prado", "perto": True, "dePe": True},
                       {"id": "u3", "nome": "Bruno Sá", "perto": False, "dePe": True}]
    visao = _visao(mesa, mesa["grupo"]["herois"]["u1"])
    visao["aliadosDaMesa"] = aliados
    _devolver(mesa, "u1", visao, "a")
    assert "aliadosDaMesa" not in mesa


def test_cura_para_aliado_em_outra_frente_nao_cobra():
    world = _visao(aliadosDaMesa=[{"id": "u2", "nome": "Lia Prado", "perto": True},
                                  {"id": "u3", "nome": "Bruno Sá", "perto": False}])
    res = _agir(_curandeira("magia_cura_basica"), world, "Uso Ponto Firme no Bruno", TECNICA)
    assert res["mundo"]["pe"] == 8 and not res["mundo"].get("auxilios") and res["mundo"]["vida"] == 12
    assert any("outra frente" in linha for linha in res["linhas"])
