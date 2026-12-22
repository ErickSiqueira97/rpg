"""O chefe sempre cara a cara (pedido do Erick, 15/12, PR #227).

- Convencer o chefe fora da luta só com um 20 natural; passar na CD não basta.
- Se a tentativa falha, a luta começa: quem vence a iniciativa age primeiro (empate, o herói). O chefe só ataca na
  hora se tirar mais (reteste do Bambu, 22/12: empate 6 = 6 e o Elói atacou mesmo assim).
- Na luta, negociar com o chefe também pede o 20 natural.
Sem rede e sem IA: motor puro, com o d20 travado num valor."""

import pytest

from app.catalog import ensure_level_one_marks
from app.engine import rng
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.missions import STARTER
from app.progressao import contornados
from app.story import Character, initial_world

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 18}
PERSUADIR = {"tipo": "pericia", "intencao": "influenciar", "atributo": "essencia", "pericia": "persuasao",
             "dificuldade": "facil", "vantagem": "nenhuma"}


def _hero(attrs=None):
    attrs = attrs or ATTRS
    return Character("c", "u", "Rizzo", "Porto", "cacador", "", attrs, ensure_level_one_marks(blank_sheet("cacador", attrs)))


@pytest.fixture
def d20(monkeypatch):
    """d20(valor): todo d20 sai esse valor (os outros dados, o máximo)."""
    estado = {"valor": 20}
    original = rng._Gerador.randint

    def travado(self, a, b):
        original(self, a, b)
        valor = estado["valor"] if (a, b) == (1, 20) else b
        registro = rng._REGISTRO.get()
        if registro and a == 1:
            registro[-1]["valor"] = int(valor)
        return valor

    monkeypatch.setattr(rng._Gerador, "randint", travado)
    return lambda valor: estado.update(valor=valor)


def _agir(world, texto, intent=PERSUADIR, seed="s", heroi=None):
    return resolve_action(character=heroi or _hero(), world=world, action=texto, intent=dict(intent), seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def _guardiao(world):
    return next(i for i in world["inimigos"] if i.get("final"))


def test_20_natural_convence_o_chefe_e_tira_25_por_cento(d20):
    d20(20)
    world = initial_world(_hero(), STARTER)
    res = _agir(world, "Baixo a arma e proponho um acordo ao Guardião.")
    world = res["mundo"]
    guardiao = _guardiao(world)
    assert res["rolagem"]["contraOChefe"] and res["rolagem"]["resultado"] == "sucesso"
    assert guardiao.get("convencido") and guardiao.get("superado") and guardiao["vida"] > 0
    assert world["progressoConclusao"]["guardiaoDerrotado"] is True
    assert "20 natural" in " ".join(res["linhas"])
    assert [(m["id"], m["como"], m["corte"]) for m in contornados(world)] == [("guardiaoDerrotado", "convencido", 0.25)]


@pytest.mark.parametrize("agilidade, chefe_primeiro", [(8, True), (10, False), (16, False)],
                         ids=["chefe-tira-mais", "empate", "heroi-tira-mais"])
def test_sucesso_sem_20_natural_nao_convence_e_a_iniciativa_decide_quem_age(d20, agilidade, chefe_primeiro):
    d20(19)  # 19 + essência 18 passa folgado na CD fácil, mas contra o chefe não basta
    world = initial_world(_hero(), STARTER)
    res = _agir(world, "Baixo a arma e proponho um acordo ao Guardião.", heroi=_hero({**ATTRS, "agilidade": agilidade}))
    world = res["mundo"]
    guardiao = _guardiao(world)
    linhas = " ".join(res["linhas"])
    assert res["rolagem"]["resultado"] == "falha"
    assert not guardiao.get("superado") and not guardiao.get("convencido")
    assert guardiao.get("ativo") is True
    assert world["progressoConclusao"]["guardiaoDerrotado"] is False
    assert "Só um 20 natural" in linhas and "parte para o ataque" in linhas
    # A luta segue com a iniciativa rolada, na vez do herói, em qualquer ramo.
    assert world["iniciativa"]["ativa"] and world["iniciativa"]["vez"] == "heroi"
    assert world["iniciativa"]["ordem"][0]["heroi"] is not chefe_primeiro
    if chefe_primeiro:
        # O chefe tirou mais: ataca já neste turno.
        assert "começa: a conversa falhou" in linhas
        assert linhas.index("começa: a conversa falhou") < linhas.index("ataca:")
        assert world["inimigosAgiram"] == ["0:guardiao_farol"]
    else:
        # Empate ou herói na frente: o chefe só entra na luta; nenhum golpe dele neste turno.
        assert "A próxima ação é sua." in linhas and "ataca:" not in linhas
        assert world["inimigosAgiram"] == []
        assert world["vida"] == world["vidaMax"]


def test_persuadir_outra_pessoa_segue_a_cd_de_sempre(d20):
    d20(15)
    world = initial_world(_hero(), STARTER)
    res = _agir(world, "Convenço a Maíra a me contar o que há na caixa.")
    assert not res["rolagem"].get("contraOChefe")
    assert res["rolagem"]["resultado"] == "sucesso"
    assert not _guardiao(res["mundo"]).get("ativo")



@pytest.mark.parametrize("natural, rendeu", [(19, False), (20, True)])
def test_na_luta_o_chefe_so_se_rende_com_20_natural_e_paga_o_xp_cheio(d20, natural, rendeu):
    d20(natural)
    world = initial_world(_hero(), STARTER)
    _guardiao(world)["ativo"] = True
    res = _agir(world, "Proponho ao Guardião que se renda e baixe a arma.")
    world = res["mundo"]
    guardiao = _guardiao(world)
    assert res["rolagem"]["contraOChefe"]
    assert bool(guardiao.get("negociado")) is rendeu
    assert world["progressoConclusao"]["guardiaoDerrotado"] is rendeu
    assert not guardiao.get("convencido")  # render cara a cara, na luta, não corta XP
    assert contornados(world) == []
    if not rendeu:
        assert "só se rende com um 20 natural" in " ".join(res["linhas"])
