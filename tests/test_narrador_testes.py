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


# ---------- Item 2: CD graduada, vem do contexto e não fica sempre 15 ----------


def _cd(action, dificuldade, pericia="atletismo", hero=None, world=None, motivo=""):
    intent = _intent(pericia=pericia, dificuldade=dificuldade, alvo="muro")
    intent["motivoCd"] = motivo
    res = _play(action, intent, hero=hero, world=world)
    return res["rolagem"]


def test_cd_segue_o_rotulo_da_situacao():
    # Lia: Força 16 e Atletismo proficiente (+5), então nada é rebaixado pela calibragem.
    esperado = {"muito_facil": 5, "facil": 10, "medio": 13, "dificil": 15, "muito_dificil": 20}
    vistos = {rotulo: _cd("escalo o muro molhado", rotulo)["cd"] for rotulo in esperado}
    assert vistos == esperado
    assert len(set(vistos.values())) == len(esperado)  # não é sempre 15


def test_missao_corta_quase_impossivel_em_20_e_saga_chega_a_25():
    assert _cd("escalo o muro liso", "quase_impossivel")["cd"] == 20
    intent = _intent(dificuldade="quase_impossivel", alvo="muro")
    res = _play("escalo o muro liso", intent, mode="saga", profile="normal")
    assert res["rolagem"]["cd"] == 25


def test_sem_rotulo_usa_12_e_avisa_no_log(caplog):
    intent = parse_intent('{"teste":{"tipo":"pericia","pericia":"atletismo","alvo":"muro"}}')
    with caplog.at_level("WARNING", logger="rpg.narrador"):
        res = _play("escalo o muro molhado", intent)
    assert res["rolagem"]["cd"] == 12
    assert any("padrão 12" in rec.getMessage() for rec in caplog.records)


def test_personagem_fraco_naquilo_enfrenta_a_cd_do_rotulo():
    # Ajuste de CD (dez/2026): medio é 13 também para quem tem bônus +0; antes virava 10 e a CD
    # saía quase sempre 10 no nível 1.
    rolagem = _cd("examino as marcas no muro", "medio", pericia="investigacao")
    assert rolagem["mod"] <= 1
    assert rolagem["cd"] == 13
    assert _cd("examino as marcas no muro", "dificil", pericia="investigacao")["cd"] == 15


def test_esconder_e_influenciar_nao_tem_mais_15_fixo():
    hero = _hero({"forca": 10, "agilidade": 16, "vigor": 14, "percepcao": 10, "intelecto": 10, "essencia": 14})
    esconder = parse_intent('{"intencao":"esconder","teste":{"tipo":"pericia","pericia":"furtividade","dificuldade":"facil","alvo":"sacos"}}')
    res = _play("me escondo atrás dos sacos", esconder, hero=hero)
    assert res["rolagem"]["cd"] == 10
    influenciar = parse_intent('{"intencao":"influenciar","teste":{"tipo":"pericia","pericia":"persuasao","dificuldade":"medio","alvo":"guarda"}}')
    res = _play("convenço o guarda a me deixar passar", influenciar, hero=hero)
    assert res["rolagem"]["cd"] == 13
    assert res["rolagem"]["cd"] != 15


def test_motivo_da_cd_chega_ao_narrador():
    intent = parse_intent('{"teste":{"tipo":"pericia","pericia":"atletismo","dificuldade":"medio","alvo":"muro","motivo_cd":"a pedra está molhada"}}')
    res = _play("escalo o muro molhado", intent)
    assert res["rolagem"]["motivoCd"] == "a pedra está molhada"
    from app.engine.resolve import format_locked

    assert "a pedra está molhada" in format_locked(res)


def _chance(bonus: int, cd: int) -> float:
    """Chance de d20 + bônus >= CD (20 e 1 naturais não decidem testes)."""
    return max(0, min(20, 21 - (cd - bonus))) / 20


def test_taxa_de_acerto_no_nivel_1():
    """Validação pedida pela Sasa: com a escala nova, nível 1 acerta a maioria dos testes comuns.

    Bônus típicos de nível 1: +0 (fraco, sem perícia), +2 (atributo bom), +5 (atributo bom + perícia).
    """
    # Antes: quase tudo era "medio" = 15.
    antes = {b: _chance(b, 15) for b in (0, 2, 5)}
    assert antes == {0: 0.30, 2: 0.40, 5: 0.55}
    # Agora: ação comum com pequeno risco é facil (10); médio é 13, mas quem tem +1 ou menos cai para 10.
    facil = {b: _chance(b, 10) for b in (0, 2, 5)}
    medio = {0: _chance(0, 10), 2: _chance(2, 13), 5: _chance(5, 13)}
    assert facil == {0: 0.55, 2: 0.65, 5: 0.80}
    assert medio == {0: 0.55, 2: 0.50, 5: 0.65}
    # Medido no motor: 200 sementes, Lia (+5 em Atletismo) num muro "medio".
    acertos = sum(
        _play("escalo o muro molhado", _intent(dificuldade="medio", alvo="muro"), seed=f"taxa{n}")["rolagem"]["resultado"] == "sucesso"
        for n in range(200)
    )
    assert 0.55 <= acertos / 200 <= 0.75


# ---------- Item 3: falha não repete o mesmo teste e faz a história andar ----------


def _falha(action, intent, world=None, hero=None, prefixo="f"):
    import json

    for n in range(200):
        res = _play(action, intent, world=json.loads(json.dumps(world or _world())), seed=f"{prefixo}{n}", hero=hero)
        if (res["rolagem"] or {}).get("resultado") == "falha":
            return res
    raise AssertionError("nenhuma semente falhou")


def _fraco():
    return _hero({"forca": 8, "agilidade": 8, "vigor": 14, "percepcao": 10, "intelecto": 10, "essencia": 10}, "grimorista")


def test_falha_nao_repete_o_mesmo_teste_mesmo_com_pista_nova():
    hero = _fraco()
    primeira = _falha("escalo o muro molhado", _intent(dificuldade="dificil", alvo="muro"), hero=hero)
    mundo = primeira["mundo"]
    # O narrador registrou uma pista na falha: antes isso liberava rolar de novo.
    mundo["pistas"] = [*(mundo.get("pistas") or []), "há uma rachadura à esquerda"]
    de_novo = _play("tento escalar o muro molhado mais uma vez", _intent(dificuldade="dificil", alvo="muro"), world=mundo, seed="x", hero=hero)
    assert de_novo["rolagem"]["repetida"] is True
    assert not de_novo["rolagem"].get("dados")  # não rolou de novo


def test_alvo_renomeado_ou_pericia_vizinha_continua_o_mesmo_obstaculo():
    hero = _fraco()
    primeira = _falha("escalo o muro molhado", _intent(dificuldade="dificil", alvo="muro"), hero=hero)
    # Árbitro chamou de outro nome ("muro alto") e trocou Atletismo por Acrobacia.
    de_novo = _play("subo pelo muro molhado", _intent(pericia="acrobacia", dificuldade="dificil", alvo="muro alto"),
                    world=primeira["mundo"], seed="y", hero=hero)
    assert de_novo["rolagem"]["repetida"] is True


def test_duas_falhas_e_a_terceira_passa_com_custo():
    hero = _fraco()
    intent = _intent(dificuldade="dificil", alvo="muro", falha="dano_leve")
    primeira = _falha("escalo o muro molhado", intent, hero=hero)
    segunda = _falha("escalo o muro molhado usando a corda", intent, world=primeira["mundo"], hero=hero, prefixo="g")
    assert segunda["mundo"]["desafios"][segunda["rolagem"]["desafio"]]["falhas"] == 2
    vida = segunda["mundo"]["vida"]
    terceira = _play("escalo o muro molhado de novo", intent, world=segunda["mundo"], seed="h", hero=hero)
    assert terceira["rolagem"]["comCusto"] is True
    assert terceira["rolagem"]["resultado"] == "sucesso"
    assert terceira["rolagem"]["dados"] == []  # sem nova rolagem
    assert terceira["mundo"]["vida"] == vida  # o custo não é PV
    assert any("passa" in linha and "custo" in linha for linha in terceira["linhas"])
    # Depois disso o obstáculo está superado.
    depois = _play("escalo o muro molhado", intent, world=terceira["mundo"], seed="i", hero=hero)
    assert any("já resolvido" in linha for linha in depois["linhas"])


def test_prompts_proibem_repetir_o_teste():
    from app.story import SYSTEM_PROMPT

    assert "Não peça o mesmo teste duas vezes seguidas" in ARBITER_PROMPT
    assert "nunca peça o mesmo teste de novo" in SYSTEM_PROMPT
    assert '"comCusto": true' in SYSTEM_PROMPT


# ---------- Item 4: dano de cenário não mata sem aviso ----------


def test_queda_sem_aviso_deixa_com_1_pv():
    hero = _fraco()
    world = _world(vida=2, vidaMax=8)
    res = _falha("escalo o muro molhado", _intent(dificuldade="dificil", alvo="muro", falha="dano_grave"), world=world, hero=hero)
    mundo = res["mundo"]
    assert mundo["vida"] == 1
    assert not mundo.get("morto") and "inconsciente" not in (mundo.get("condicoes") or [])
    assert any("1 PV" in linha for linha in res["linhas"])


def test_armadilha_sem_aviso_tambem_nao_derruba():
    hero = _fraco()
    intent = _intent(tipo="salvaguarda", pericia="", dificuldade="dificil", alvo="armadilha", falha="dano_grave")
    intent["atributo"] = "agilidade"
    # Com folga de PV, a armadilha sem aviso para em 1 PV. A 1 PV não há o que poupar: o dano vale
    # (ajustes de cota do narrador, item 3; tests/test_cota_um_pv.py).
    res = _falha("atravesso o corredor da armadilha", intent, world=_world(vida=3, vidaMax=8), hero=hero)
    assert res["mundo"]["vida"] == 1


def test_perigo_avisado_pode_derrubar():
    hero = _fraco()
    world = _world(vida=1, vidaMax=8, perigosAvisados=["o muro molhado está desmoronando"])
    res = _falha("escalo o muro molhado", _intent(dificuldade="dificil", alvo="muro", falha="dano_grave"), world=world, hero=hero)
    assert res["mundo"]["vida"] == 0
    assert "inconsciente" in res["mundo"]["condicoes"]


def test_dano_que_nao_zera_e_aplicado_inteiro():
    hero = _fraco()
    res = _falha("escalo o muro molhado", _intent(dificuldade="dificil", alvo="muro", falha="dano_leve"),
                 world=_world(vida=12, vidaMax=12), hero=hero)
    assert 8 <= res["mundo"]["vida"] <= 11  # 1d4 + nível//4: nada é cortado


def test_narrador_registra_perigo_avisado():
    from app.story import SYSTEM_PROMPT, apply_engine_updates, validate_narrator_patch

    world = _world()
    _patch, updates = validate_narrator_patch(world, {"beat": "x", "perigos": ["degrau podre na escada"]}, "olho a escada")
    apply_engine_updates(world, updates)
    assert world["perigosAvisados"] == ["degrau podre na escada"]
    assert '"perigos"' in SYSTEM_PROMPT
    # Com o aviso dado, a escada deixa de ser trivial e o dano pode contar.
    res = _play("subo a escada", _intent(falha="dano_medio"), world=world)
    assert res["rolagem"] is not None
