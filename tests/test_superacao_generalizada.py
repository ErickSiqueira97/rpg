"""Superação generalizada (Classe 4 da auditoria do Duet, docs/fases/fase-superacao-generalizada.md).

- A rota social declarada no ator ligado ao chefe (``superacao``) pode exigir o que o herói sabe: o ator revelado,
  um marco cumprido ou pistas do ator (inclusive a que vem de uma escolha, ``pistaDoAtor``).
- ``rotas`` extras somam perícias e CDs; vale a de menor CD entre as cumpridas.
- Farol (aceite): descobrir que o Guardião é Elói Varela passa a valer no convencer (Persuasão CD 13).
- Sem declaração, ou sem a informação exigida, segue o 20 natural de sempre (#227).
Sem rede e sem IA: motor puro, com o d20 travado num valor."""

import copy

import pytest

from app.catalog import ensure_level_one_marks
from app.engine import chefe as regra_chefe
from app.engine import npcs, rng
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.escolhas import _aplicar_efeito
from app.missions import SAL, STARTER
from app.progressao import contornados
from app.story import Character, initial_world
from scripts.gerador import entrada as E

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 18}
PERSUADIR = {"tipo": "pericia", "intencao": "influenciar", "atributo": "essencia", "pericia": "persuasao",
             "dificuldade": "facil", "vantagem": "nenhuma"}
INTIMIDAR = {**PERSUADIR, "pericia": "intimidacao", "intencao": "intimidar"}


def _hero():
    return Character("c", "u", "Rizzo", "Porto", "cacador", "", ATTRS, ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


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


def _agir(world, texto, intent=PERSUADIR, seed="s"):
    return resolve_action(character=_hero(), world=world, action=texto, intent=dict(intent), seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def _farol():
    return initial_world(_hero(), STARTER)


def _chefe(world):
    return next(i for i in world["inimigos"] if i.get("final"))


def _ator(world):
    return npcs.ator_do_inimigo(world, _chefe(world))


def _revelar_pelas_pistas(world):
    """O selo (peso 2) e o olhar (peso 1) fecham a identidade do Guardião (3), pelo caminho do motor."""
    npcs.liberar_pista(world, "guardiao", "selo")
    npcs.liberar_pista(world, "guardiao", "olhar")
    assert _ator(world)["revelado"] is True


# --------------------------------------------------------------- Farol: o caso de aceite


def test_farol_declara_a_superacao_pela_identidade():
    (spec,) = STARTER.atores
    sup = spec["superacao"]
    assert sup["pericias"] == ["persuasao"] and sup["cd"] == 13 and sup["exige"] == {"revelado": True}
    assert "Elói Varela" in sup["linha"]


def test_farol_sem_descobrir_quem_ele_e_segue_no_20_natural(d20):
    d20(19)
    world = _farol()
    assert regra_chefe.superacao_pelo_segredo(world, _chefe(world), "persuasao") is None
    res = _agir(world, "Baixo a arma e proponho um acordo ao Guardião.")
    assert res["rolagem"]["resultado"] == "falha" and not res["rolagem"].get("peloSegredo")
    assert "Só um 20 natural" in " ".join(res["linhas"])


def test_farol_descobrir_elói_varela_vale_no_convencer(d20):
    d20(10)  # 10 natural: sem a identidade, nunca convenceria
    world = _farol()
    _revelar_pelas_pistas(world)
    res = _agir(world, "Chamo o Guardião de Elói Varela e proponho um acordo.")
    world = res["mundo"]
    rolagem = res["rolagem"]
    assert rolagem["contraOChefe"] and rolagem["peloSegredo"] and rolagem["cd"] == 13
    assert rolagem["resultado"] == "sucesso"
    chefe = _chefe(world)
    assert chefe.get("convencido") and chefe.get("superado") and chefe["vida"] > 0
    assert world["progressoConclusao"]["guardiaoDerrotado"] is True
    assert "Elói Varela abaixa a lanterna azul" in " ".join(res["linhas"])
    # Convencer fora da luta continua pagando 25% a menos (a regra do #227 não muda).
    assert [(m["id"], m["como"]) for m in contornados(world)] == [("guardiaoDerrotado", "convencido")]


def test_farol_com_a_identidade_falhar_a_cd_ainda_puxa_a_luta(d20):
    d20(2)
    world = _farol()
    _revelar_pelas_pistas(world)
    res = _agir(world, "Chamo o Guardião de Elói Varela e proponho um acordo.")
    chefe = _chefe(res["mundo"])
    assert res["rolagem"]["resultado"] == "falha" and res["rolagem"]["cd"] == 13
    assert chefe.get("ativo") is True and not chefe.get("convencido")
    assert "não aceita e parte para o ataque" in " ".join(res["linhas"])


@pytest.mark.parametrize("natural, rendeu", [(2, False), (10, True)])
def test_farol_na_luta_negociar_com_a_identidade_vale_a_cd(d20, natural, rendeu):
    d20(natural)
    world = _farol()
    _revelar_pelas_pistas(world)
    _chefe(world)["ativo"] = True
    res = _agir(world, "Proponho ao Guardião que se renda e baixe a arma.")
    chefe = _chefe(res["mundo"])
    assert res["rolagem"]["contraOChefe"] and res["rolagem"]["peloSegredo"] and res["rolagem"]["cd"] == 13
    assert bool(chefe.get("negociado")) is rendeu
    assert not chefe.get("convencido")  # render na luta não corta XP


def test_farol_a_identidade_nao_abre_pericia_que_ele_nao_declara():
    world = _farol()
    _revelar_pelas_pistas(world)
    assert regra_chefe.superacao_pelo_segredo(world, _chefe(world), "intimidacao") is None
    assert "cdSegredo" not in regra_chefe.intencao_contra(world, _chefe(world), INTIMIDAR)


# --------------------------------------------------------------- os caminhos novos da declaração


def _com_superacao(sup):
    world = _farol()
    _ator(world)["superacao"] = copy.deepcopy(sup)
    return world


def test_exige_marco_vale_so_com_o_marco_cumprido():
    world = _com_superacao({"pericias": ["persuasao"], "cd": 12, "exige": {"marco": "causaDescoberta"}})
    assert regra_chefe.superacao_pelo_segredo(world, _chefe(world), "persuasao") is None
    world["progressoConclusao"]["causaDescoberta"] = True
    assert not _ator(world).get("revelado")  # o marco basta, sem a identidade
    assert regra_chefe.superacao_pelo_segredo(world, _chefe(world), "persuasao")["cd"] == 12


def test_exige_pistas_a_pista_da_escolha_pistaDoAtor_vale_na_conversa():
    """A informação prévia que vem de uma escolha (efeito ``pistaDoAtor``) conta para a rota que a exige."""
    world = _com_superacao({"pericias": ["persuasao"], "cd": 12, "exige": {"pistas": ["lampada"]}})
    npcs.liberar_pista(world, "guardiao", "sumico")  # outra pista não serve
    assert regra_chefe.superacao_pelo_segredo(world, _chefe(world), "persuasao") is None
    world = _com_superacao({"pericias": ["persuasao"], "cd": 12, "exige": {"pistas": ["lampada"]}})
    linhas = _aplicar_efeito(world, {"pistaDoAtor": ("guardiao", "lampada")})
    assert any("lâmpada azul" in linha for linha in linhas)
    assert not _ator(world).get("revelado")  # só a pista exigida (peso 2), sem a identidade inteira
    assert regra_chefe.superacao_pelo_segredo(world, _chefe(world), "persuasao")["cd"] == 12


def test_exige_junta_as_condicoes():
    world = _com_superacao({"pericias": ["persuasao"], "cd": 11,
                            "exige": {"marco": "causaDescoberta", "pistas": ["lampada"]}})
    world["progressoConclusao"]["causaDescoberta"] = True
    assert regra_chefe.superacao_pelo_segredo(world, _chefe(world), "persuasao") is None
    npcs.liberar_pista(world, "guardiao", "lampada")
    assert regra_chefe.superacao_pelo_segredo(world, _chefe(world), "persuasao")["cd"] == 11


def test_rotas_extras_somam_pericias_e_vale_a_menor_cd_cumprida(d20):
    world = _com_superacao({
        "pericias": ["persuasao"], "cd": 15, "motivo": "a identidade", "linha": "Ele cede pela conversa.",
        "rotas": [
            {"pericias": ["persuasao"], "cd": 12, "exige": {"pistas": ["lampada"]}, "motivo": "a lâmpada"},
            {"pericias": ["intimidacao"], "cd": 14, "exige": {"marco": "causaDescoberta"},
             "linha": "Ele recua diante da ameaça."},
        ],
    })
    boss = _chefe(world)
    assert regra_chefe.superacao_pelo_segredo(world, boss, "persuasao") is None
    _revelar_pelas_pistas(world)  # revela e marca causaDescoberta
    rota = regra_chefe.superacao_pelo_segredo(world, boss, "persuasao")
    assert rota["cd"] == 15 and rota["motivo"] == "a identidade"
    npcs.liberar_pista(world, "guardiao", "lampada")
    rota = regra_chefe.superacao_pelo_segredo(world, boss, "persuasao")
    assert rota["cd"] == 12 and rota["motivo"] == "a lâmpada" and rota["linha"] == "Ele cede pela conversa."
    rota = regra_chefe.superacao_pelo_segredo(world, boss, "intimidacao")
    assert rota["cd"] == 14 and rota["linha"] == "Ele recua diante da ameaça."
    d20(10)
    res = _agir(world, "Ameaço o Guardião: sei o que ele fez com a lâmpada.", INTIMIDAR)
    assert res["rolagem"]["cd"] == 14 and res["rolagem"]["peloSegredo"] and res["rolagem"]["resultado"] == "sucesso"
    assert "Ele recua diante da ameaça." in " ".join(res["linhas"])


def test_formato_do_337_sem_exige_continua_pedindo_o_ator_revelado():
    world = _com_superacao({"pericias": ["persuasao"], "cd": 14})
    world["progressoConclusao"]["causaDescoberta"] = True
    npcs.liberar_pista(world, "guardiao", "lampada")
    assert regra_chefe.superacao_pelo_segredo(world, _chefe(world), "persuasao") is None
    _ator(world)["revelado"] = True
    assert regra_chefe.superacao_pelo_segredo(world, _chefe(world), "persuasao")["cd"] == 14


# --------------------------------------------------------------- sem declaração: igual a hoje


def test_sem_declaracao_o_ator_revelado_nao_abre_cd(d20):
    """Livro do Sal não declara ``superacao``: o contrabandista revelado segue no 20 natural."""
    d20(19)
    world = initial_world(_hero(), SAL)
    boss = _chefe(world)
    ator = npcs.ator_do_inimigo(world, boss)
    assert "superacao" not in ator
    ator["revelado"] = True
    world["progressoConclusao"]["ladraoIdentificado"] = True
    assert regra_chefe.superacao_pelo_segredo(world, boss, "persuasao") is None
    intent = regra_chefe.intencao_contra(world, boss, PERSUADIR)
    assert intent["contraOChefe"] and "cdSegredo" not in intent
    assert regra_chefe.sucesso(30, 10, 19, intent) is False and regra_chefe.sucesso(1, 99, 20, intent) is True


# --------------------------------------------------------------- importador: a declaração como dado


def _npc(**superacao):
    return {"id": "vigia", "perfil": "guarda", "nomePublico": "A vigia", "referencia": "vigia", "identidade": "x",
            "segredo": "y", "pistas": [{"id": "rastro", "metodo": "investigar", "cd": 12, "texto": "t"}],
            "superacao": superacao}


def _erros(npc):
    erros: list[str] = []
    E._ator(npc, 0, {"vigiaVista", "fim"}, erros)
    return erros


def test_importador_aceita_a_superacao_declarada():
    assert _erros(_npc(pericias=["persuasao"], cd=13)) == []
    assert _erros(_npc(pericias=["persuasao"], cd=13, exige={"marco": "vigiaVista", "pistas": ["rastro"]},
                       rotas=[{"pericias": ["intimidacao", "enganacao"], "cd": 15, "exige": {"revelado": True}}])) == []


@pytest.mark.parametrize("sup, trecho", [
    ({"pericias": ["atletismo"], "cd": 13}, "pericias precisa ser uma lista de"),
    ({"pericias": ["persuasao"], "cd": 25}, "cd inteira de 10 a 20"),
    ({"pericias": ["persuasao"], "cd": 13, "exige": {}}, "sem informação, vale o 20 natural"),
    ({"pericias": ["persuasao"], "cd": 13, "exige": {"marco": "outro"}}, "não é marco da missão"),
    ({"pericias": ["persuasao"], "cd": 13, "exige": {"pistas": ["sumida"]}}, "não são pistas deste NPC"),
    ({"pericias": ["persuasao"], "cd": 13, "rotas": [{"pericias": ["persuasao"]}]}, "superacao.rotas[0]: cd inteira"),
])
def test_importador_recusa_a_superacao_que_nao_fecha(sup, trecho):
    erros = _erros(_npc(**sup))
    assert any(trecho in x for x in erros), erros
