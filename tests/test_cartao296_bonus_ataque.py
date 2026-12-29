"""Cartão 296: o bônus de ataque do herói é o mesmo entre as rodadas quando nada mudou nele.

Prova do Caju (27/12, Horto Borrado): +5 na rodada 1 e +6 nas seguintes, mesma arma e mesmo alvo.
"""

from app.catalog import ensure_level_one_marks
from app.contratos import HORTO
from app.engine.equipment import grant_starting_kit
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.story import Character, initial_world

ATTRS = {"forca": 15, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 13}
ATAQUE = {"tipo": "ataque", "intencao": "atacar", "alvo": "Lebre Borrão"}


def _heroi(classe="espadachim", traco=""):
    sheet = ensure_level_one_marks(blank_sheet(classe, ATTRS))
    sheet["traco"] = traco
    return Character("c", "u", "Rin", "Porto", classe, "", ATTRS, sheet)


def _horto(heroi):
    world = initial_world(heroi, HORTO)
    grant_starting_kit(world, heroi.sheet["classeId"], ATTRS)
    world.update(vida=400, vidaMax=400)
    for inimigo in world["inimigos"]:
        inimigo.update(vida=900, vidaMax=900, ativo=True)
    return world


def _atacar(heroi, world, seed, intent=ATAQUE, acao="Ataco a Lebre Borrão"):
    res = resolve_action(character=heroi, world=world, action=acao, intent=dict(intent), seed=seed,
                         mode="missao", profile="normal", abertura=False, now=1000)
    return res["mundo"], res["rolagem"]


def test_bonus_de_ataque_igual_nas_tres_rodadas_do_horto():
    heroi = _heroi()
    world = _horto(heroi)
    bonus = []
    for rodada in range(3):
        world, rolagem = _atacar(heroi, world, f"r{rodada}")
        bonus.append(rolagem["mod"])
    assert bonus == [bonus[0]] * 3, bonus


def _seed_com(heroi, world, resultado, intent=ATAQUE):
    for n in range(200):
        _w, rolagem = _atacar(heroi, world, f"busca{n}", intent)
        if rolagem["resultado"] == resultado:
            return f"busca{n}"
    raise AssertionError(resultado)


def test_forjado_na_luta_zera_no_acerto_mesmo_quando_o_arbitro_nao_rotula_ataque():
    """O acúmulo segue o que o motor rolou (um ataque), não o rótulo da intenção.

    Antes: um acerto com a intenção "atacar" e tipo fora de "ataque" (o árbitro errou o rótulo) não zerava o
    acúmulo, e o +1 ficava nas rodadas seguintes sem falha nova: +5, +6, +6.
    """
    heroi = _heroi(traco="forjado_na_luta")
    world = _horto(heroi)
    base = _atacar(heroi, world, "base")[1]["mod"]
    world, rolagem = _atacar(heroi, world, _seed_com(heroi, world, "falha"))
    assert rolagem["resultado"] == "falha"
    sem_rotulo = {"tipo": "nenhum", "intencao": "atacar", "alvo": "Lebre Borrão"}
    world, rolagem = _atacar(heroi, world, _seed_com(heroi, world, "sucesso", sem_rotulo), sem_rotulo,
                             acao="Acerto a lebre com a lâmina")
    assert rolagem["resultado"] == "sucesso"
    assert rolagem["mod"] == base + 1  # o +1 da falha anterior vale neste golpe
    world, rolagem = _atacar(heroi, world, "depois")
    assert rolagem["mod"] == base, "o acerto zera o Forjado na Luta"


def test_bencao_somada_ao_ataque_aparece_nas_notas_da_mesa():
    """O d4 da Bênção entra no bônus; a mesa precisa saber de onde veio (não um "Outros bônus" sem nome)."""
    from app.engine.dados import resumo_mecanico

    heroi = _heroi()
    world = _horto(heroi)
    base = _atacar(heroi, world, "base")[1]["mod"]
    world["bencao"] = {"dado": 4, "rodadas": 10, "fonte": "Bênção do Lume"}
    _w, rolagem = _atacar(heroi, world, "b1")
    extra = rolagem["mod"] - base
    assert 1 <= extra <= 4
    assert f"bênção +{extra}" in rolagem["notas"]
    rotulos = [m["rotulo"] for m in resumo_mecanico(rolagem)["modificadores"]]
    assert "Outros bônus" not in rotulos, rotulos
