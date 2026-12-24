"""Árvore de Habilidades, Lote A1, PR2: campo `feature_arvore` no Settings e `aprendidas()` derivando da Árvore.

Com a flag desligada (só pela válvula explícita, desde a virada do PR6), `aprendidas()` é o
`aprendidas_legado()` byte a byte. Com ela ligada (o padrão), é `arvore.utilizaveis()`: a ficha migrada tem o
mesmo conjunto utilizável (e o mesmo Ranking de Poder) e a ficha sem Árvore cai no mesmo caminho legado.
"""

import pytest

from app.arvore import arvore_ligada, arvore_nova, migrar, utilizaveis
from app.config import Settings, load_settings
from app.guilda import _pontos_ficha, avaliar
from app.techniques import TECNICAS, aprendidas, aprendidas_legado
from tests import test_arvore as _casos

ATRIBUTOS = {"FOR": 10, "DES": 12, "CON": 14, "INT": 16, "SAB": 12, "CAR": 10}


def ficha(**extra):
    base = {"classeId": "grimorista", "nivel": 1, "reserva": "plena", "viaId": "grimorio", "peMax": 4}
    base.update(extra)
    return base


def pergaminhos_de(*vias, circulo_max=5):
    return [tid for tid, t in TECNICAS.items()
            if t["fonte"] == "pergaminho" and t["via"] in vias and int(t["circulo"]) <= circulo_max]


def veterano_sintetico():
    """Veterano sintético de rank alto com técnicas (o antigo "wendel_like" do PR1; o caso oficial é o de baixo)."""
    return ficha(nivel=15, guilda={"rank": "A"},
                 tecnicasAprendidas=pergaminhos_de("grimorio")[:6] + pergaminhos_de("*")[:6],
                 tecnicasConcedidas=["fe_lanca_luz", "aura_pele_ferro"])


def invocador_sintetico():
    """Invocador sintético nível 10 rank B (o antigo "tizatto_like" do PR1; o caso oficial é o de baixo)."""
    return {"classeId": "invocador", "nivel": 10, "reserva": "plena", "viaId": "fe", "guilda": {"rank": "B"},
            "tecnicasAprendidas": pergaminhos_de("fe")[:5] + ["magia_conversa_bicho", "magia_criado_ninguem"],
            "tecnicasConcedidas": ["magia_bicho_companheiro"]}


# Casos OFICIAIS (A13): os mesmos de tests/test_arvore.py, uma fonte só.
wendel_like = _casos.wendel_like
tizatto_like = _casos.tizatto_like


# As fichas do PR1 (tests/test_arvore.py) e as dos casos-modelo, todas ainda sem Árvore.
FICHAS_SEM_ARVORE = [
    ficha(),
    ficha(nivel=5),
    ficha(nivel=9, tecnicasAprendidas=["grimorio_relampago"]),
    ficha(nivel=9, guilda={"rank": "C"},
          tecnicasAprendidas=["grimorio_relampago", "magia_area_fogo", "magia_ler_oculto"],
          tecnicasConcedidas=["fe_lanca_luz", "sangue_garra"], deck=["grimorio_centelha"]),
    ficha(classeId="artifice", reserva="meia", nivel=4, tecnicasAprendidas=["grimorio_relampago"]),
    ficha(classeId="punho_de_aura", reserva="marcial", viaId="aura", nivel=8, tecnicasConcedidas=["magia_area_fogo"]),
    ficha(viaId="", reserva="nenhuma"),
    ficha(traco="nulo"),
    {"classeId": "desperto", "nivel": 3, "reserva": "plena", "viaId": ""},
    {"nivel": 3},
    {},
    wendel_like(),
    tizatto_like(),
    veterano_sintetico(),
    invocador_sintetico(),
]
CASOS_MODELO = [pytest.param(wendel_like, id="wendel-oficial"), pytest.param(tizatto_like, id="tizatto-oficial"),
                pytest.param(veterano_sintetico, id="veterano-sintetico"),
                pytest.param(invocador_sintetico, id="invocador-sintetico")]


class Ligada:
    feature_arvore = True


class Desligada:
    feature_arvore = False


@pytest.fixture
def sem_env(monkeypatch):
    monkeypatch.delenv("FEATURE_ARVORE", raising=False)


# ------------------------------------------------------------------ Settings


def test_feature_arvore_nasce_ligada_desde_a_virada(sem_env):
    # A virada (PR6): sem a variável (ou vazia), a Árvore é o jogo. Desligar é explícito (teste do "resto", abaixo).
    assert Settings().feature_arvore is True
    assert load_settings({}).feature_arvore is True
    assert load_settings({"FEATURE_ARVORE": ""}).feature_arvore is True
    assert arvore_ligada(load_settings({})) is True


@pytest.mark.parametrize("valor", ["1", "true", "TRUE", "sim", "yes", "on", " On "])
def test_feature_arvore_liga_pelas_variantes_do_bool_da_casa(valor):
    assert load_settings({"FEATURE_ARVORE": valor}).feature_arvore is True


@pytest.mark.parametrize("valor", ["0", "false", "nao", "off", "qualquer"])
def test_feature_arvore_fica_desligada_no_resto(valor):
    assert load_settings({"FEATURE_ARVORE": valor}).feature_arvore is False


def test_arvore_ligada_honra_o_settings_acima_da_variavel(monkeypatch):
    monkeypatch.setenv("FEATURE_ARVORE", "1")
    assert arvore_ligada(Settings(feature_arvore=False)) is False
    monkeypatch.delenv("FEATURE_ARVORE")
    assert arvore_ligada(Settings(feature_arvore=True)) is True
    # Sem Settings, a reserva continua sendo a variável (a mesma que o load_settings lê):
    # sem ela, a virada manda — ligada; com o desligar explícito, desligada.
    assert arvore_ligada() is True
    monkeypatch.setenv("FEATURE_ARVORE", "0")
    assert arvore_ligada() is False


# ------------------------------------------------------------------ flag desligada = o jogo de hoje


@pytest.fixture
def desligada(monkeypatch):
    # Desde a virada (PR6), sem a variável a Árvore está ligada: desligada é com o valor explícito.
    monkeypatch.setenv("FEATURE_ARVORE", "0")


@pytest.mark.parametrize("sheet", FICHAS_SEM_ARVORE)
def test_flag_desligada_aprendidas_e_o_legado(desligada, sheet):
    assert aprendidas(sheet) == aprendidas_legado(sheet)
    assert aprendidas(sheet, Desligada()) == aprendidas_legado(sheet)


def test_flag_desligada_ignora_a_arvore_mesmo_na_ficha_migrada(desligada):
    nova = ficha(arvore=arvore_nova())  # herói novo da Árvore: nada aceso
    assert aprendidas(nova) == aprendidas_legado(nova) and aprendidas(nova)
    migrada = migrar(wendel_like())["sheet"]
    assert aprendidas(migrada) == aprendidas_legado(migrada)


# ------------------------------------------------------------------ flag ligada


@pytest.mark.parametrize("sheet", FICHAS_SEM_ARVORE)
def test_flag_ligada_ficha_sem_arvore_cai_no_legado(monkeypatch, sheet):
    monkeypatch.setenv("FEATURE_ARVORE", "1")
    assert aprendidas(sheet) == aprendidas_legado(sheet)
    assert aprendidas(sheet, Ligada()) == aprendidas_legado(sheet)


def test_flag_ligada_deriva_da_arvore(monkeypatch):
    """A ligação está viva: com a flag, quem manda é a Árvore (herói novo nasce apagado, decisão do Erick)."""
    nova = ficha(arvore=arvore_nova())
    assert aprendidas(nova, Ligada()) == utilizaveis(nova) == []
    monkeypatch.setenv("FEATURE_ARVORE", "1")
    assert aprendidas(nova) == []
    assert aprendidas(nova, Desligada()) == aprendidas_legado(nova) != []


@pytest.mark.parametrize("caso", CASOS_MODELO)
def test_flag_ligada_ficha_migrada_mantem_o_conjunto_utilizavel(monkeypatch, caso):
    monkeypatch.delenv("FEATURE_ARVORE", raising=False)
    sheet = caso()
    antes = aprendidas(sheet)
    saida = migrar(sheet)
    migrada, rel = saida["sheet"], saida["relatorio"]
    assert rel["perdidas"] == []
    monkeypatch.setenv("FEATURE_ARVORE", "1")
    depois = aprendidas(migrada)
    assert set(depois) == set(antes)  # ninguém perde técnica utilizável, nem ganha
    assert sorted(depois) == rel["utilizaveisDepois"] == rel["utilizaveisAntes"]
    assert len(depois) == len(set(depois))


@pytest.mark.parametrize("caso", CASOS_MODELO)
def test_ranking_de_poder_igual_com_a_flag_ligada_e_desligada(monkeypatch, caso):
    migrada = migrar(caso())["sheet"]
    monkeypatch.delenv("FEATURE_ARVORE", raising=False)
    poder_desligada = avaliar(migrada, ATRIBUTOS)["pontos"]
    ficha_desligada = _pontos_ficha(migrada, ATRIBUTOS)
    monkeypatch.setenv("FEATURE_ARVORE", "1")
    assert avaliar(migrada, ATRIBUTOS)["pontos"] == poder_desligada
    assert _pontos_ficha(migrada, ATRIBUTOS) == ficha_desligada


def test_ranking_de_poder_igual_abaixo_do_teto_de_tecnicas(monkeypatch):
    """Wendel/Tizatto batem no teto de técnicas do Poder (5); aqui uma ficha abaixo dele, onde a contagem pesa."""
    from app.guilda import TETO_TECNICAS

    for sheet in (ficha(classeId="cozinheiro", viaId="culinaria", nivel=1),
                  {"classeId": "desperto", "nivel": 1, "reserva": "plena", "viaId": ""}):
        assert 0 < len(aprendidas_legado(sheet)) < TETO_TECNICAS
        migrada = migrar(sheet)["sheet"]
        monkeypatch.delenv("FEATURE_ARVORE", raising=False)
        desligada = _pontos_ficha(migrada, ATRIBUTOS)
        monkeypatch.setenv("FEATURE_ARVORE", "1")
        assert _pontos_ficha(migrada, ATRIBUTOS) == desligada
        assert desligada["tecnicas"] == len(aprendidas_legado(sheet))


def test_migracao_le_o_legado_mesmo_com_a_flag_ligada(monkeypatch):
    """A herança é o `aprendidas()` de antes da Árvore: ligar a flag não muda o que a migração herda."""
    monkeypatch.delenv("FEATURE_ARVORE", raising=False)
    desligada = migrar(tizatto_like(), agora=1)
    monkeypatch.setenv("FEATURE_ARVORE", "1")
    assert migrar(tizatto_like(), agora=1) == desligada
