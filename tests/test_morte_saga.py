"""Teste contra a morte no ato de saga: 3 falhas encerram (antes as falhas passavam de 3 sem fim)."""
from app.engine.resolve import apply_death_roll, ensure_defeated, resolve_action
from tests.test_vida_presa import _caido, _hero


def _agir_saga(world, seed="s"):
    return resolve_action(character=_hero(), world=world, action="tento resistir", intent={"tipo": "nenhum", "intencao": "nenhum"},
                          seed=seed, mode="saga", profile="normal", abertura=False, now=0)


def test_saga_normal_terceira_falha_e_derrota():
    world = _caido()
    for _ in range(2):
        apply_death_roll(world, 5, "saga", "normal")
        assert not world.get("derrota")
    linha = apply_death_roll(world, 5, "saga", "normal")
    assert "falhas 3" in linha
    assert world["derrota"] is True and world["objetivoStatus"] == "falhou"
    assert world["vida"] == world["vidaMax"]  # volta à cidade com a vida cheia, como na missão
    assert not world.get("morto") and not world.get("julgamentoDisponivel")


def test_saga_brutal_continua_matando():
    world = _caido(morte={"sucessos": 0, "falhas": 2, "estavel": False})
    apply_death_roll(world, 5, "saga", "brutal")
    assert world["morto"] is True


def test_saga_implacavel_inimigo_bate_no_caido_ate_a_derrota():
    world = _caido(dificuldade="implacavel")
    for i in range(6):
        res = _agir_saga(world, seed=f"i{i}")
        world = res["mundo"]
        if world.get("derrota") or world["vida"] > 0:
            break
    assert world.get("derrota") or world["vida"] > 0
    if world.get("derrota"):
        assert any("Derrota" in linha for linha in res["linhas"])


def test_saga_salva_presa_com_dez_falhas_vira_derrota():
    world = _caido(morte={"sucessos": 2, "falhas": 10, "estavel": False}, julgamentoDisponivel=True, morto=False)
    assert ensure_defeated(world) is True
    assert world["derrota"] is True and world["vida"] == world["vidaMax"]
    assert "julgamentoDisponivel" not in world
