"""Narrador pede teste demais e sempre com CD 15 (feedback: "morri pra uma escada")."""

from app.engine.resolve import _force_risky, parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.engine.testes import acao_trivial, dispensar_trivial, _fold
from app.narrator import ARBITER_PROMPT
from app.story import Character


def _hero(attrs=None, classe="espadachim"):
    attrs = attrs or {"forca": 16, "agilidade": 14, "vigor": 14, "percepcao": 10, "intelecto": 10, "essencia": 10}
    sheet = blank_sheet(classe, attrs)
    return Character("c", "u", "Lia", "Porto", classe, "", attrs, sheet)


def _world(**extra):
    world = {"vida": 12, "vidaMax": 12, "condicoes": [], "morte": {"sucessos": 0, "falhas": 0, "estavel": False}}
    world.update(extra)
    return world


def _intent(pericia="atletismo", dificuldade="medio", alvo="escada", falha="nenhum", tipo="pericia"):
    return parse_intent(
        '{"intencao":"teste","teste":{"tipo":"%s","pericia":"%s","dificuldade":"%s","alvo":"%s"},'
        '"riscos":{"falha":"%s"}}' % (tipo, pericia, dificuldade, alvo, falha)
    )


def _play(action, intent, world=None, seed="s", hero=None, mode="missao", profile="normal"):
    return resolve_action(
        character=hero or _hero(), world=world or _world(), action=action, intent=intent, seed=seed,
        mode=mode, profile=profile, abertura=False, now=0,
    )


# ---------- Item 1: ação trivial não gera pedido de teste ----------


def test_acoes_triviais_nao_rolam_mesmo_que_o_arbitro_peca():
    casos = [
        ("Subo a escada", "atletismo", "escada"),
        ("escalo a escada do armazém", "atletismo", "escada"),
        ("abro a porta da taverna", "atletismo", "porta"),
        ("vou até o cais", "acrobacia", "cais"),
        ("pergunto ao guarda onde fica o porto", "persuasao", "guarda"),
        ("pego a chave que está na mesa", "prestidigitacao", "chave"),
    ]
    for action, pericia, alvo in casos:
        res = _play(action, _intent(pericia=pericia, alvo=alvo, falha="dano_medio"))
        assert res["rolagem"] is None, action
        assert res["mundo"]["vida"] == 12, action


def test_escada_cinco_vezes_nao_pede_nenhum_teste():
    world = _world()
    for turno in range(5):
        res = _play("subo a escada", _intent(falha="dano_medio"), world=world, seed=f"t{turno}")
        assert res["rolagem"] is None
        world = res["mundo"]
    assert world["vida"] == 12
    assert not world.get("desafios")


def test_perigo_no_texto_mantem_o_teste():
    for action in ("subo a escada podre correndo", "escalo a parede lisa", "abro a porta trancada"):
        res = _play(action, _intent())
        assert res["rolagem"] is not None and res["rolagem"]["tipo"] == "teste", action


def test_perigo_avisado_pelo_narrador_tira_a_escada_do_trivial():
    world = _world(perigosAvisados=["a escada está podre"])
    res = _play("subo a escada", _intent(), world=world)
    assert res["rolagem"] is not None


def test_influenciar_e_investigar_nao_sao_triviais():
    for texto in ("convenço o guarda a me deixar passar", "vou examinar o baú", "entro furtivamente no galpão"):
        assert not acao_trivial(_fold(texto)), texto


def test_force_risky_nao_transforma_escada_comum_em_atletismo():
    nenhum = {"tipo": "nenhum", "intencao": "nenhum"}
    assert _force_risky("escalo a escada", dict(nenhum))["tipo"] == "nenhum"
    assert _force_risky("escalo o muro", dict(nenhum))["tipo"] == "pericia"
    assert _force_risky("salto o vão sem apoio", dict(nenhum))["tipo"] == "pericia"


def test_dispensa_nao_mexe_em_ataque_nem_tecnica():
    ataque = {"tipo": "ataque", "intencao": "atacar"}
    assert dispensar_trivial(ataque, _fold("vou até ele e ataco"))["tipo"] == "ataque"


def test_prompt_do_arbitro_tem_a_regra_de_teste_tambem_nas_missoes():
    texto = ARBITER_PROMPT
    assert "Não force teste para pergunta, emoção ou movimento simples" in texto
    assert "subir ou descer uma escada" in texto
    assert "No máximo 1 teste por cena" in texto
    assert "Ação comum com pequeno risco usa facil" in texto
    assert "Dificuldade padrão é medio" not in texto
