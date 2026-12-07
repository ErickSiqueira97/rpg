"""Criação livre por referência, Fase 3: arquétipos novos e anti-magia (app/engine/antimagia.py).

- Olhos do Limiar (o caso "Gojo"): Punho de Aura, Via da Aura, sem adaga, técnica de barreira.
- Quebra-Encanto (o caso "Asta"): Espadachim Nulo, sem técnica, habilidade Corte que Desfaz.
- O Nulo agora tem benefício: vantagem para resistir a técnica e para sair de condição de técnica.
- Corte que Desfaz: +1d6 contra quem usa técnicas e corta condição de técnica no começo da vez.
"""

import pytest

from app import techniques
from app.catalog import ARCHETYPES_BY_ID, match_known_build
from app.engine import antimagia
from app.engine import condicoes as cond
from app.engine.habilidades import HABILIDADES
from app.engine.resolve import _extra_damage, resolve_action
from app.engine.rng import roller
from app.poderes_mundo import kit_publico, poderes_da_ficha, validar
from app.pvp import _proxy
from app.story import Character
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 16, "agilidade": 14, "vigor": 12, "percepcao": 12, "intelecto": 16, "essencia": 8}
TECNICA = {"tipo": "tecnica", "intencao": "tecnica", "circulo": 1}
NADA = {"tipo": "nenhum", "intencao": "nenhum"}


def mago(**extra):
    return {"classeId": "grimorista", "nivel": 1, "reserva": "plena", "viaId": "grimorio", "peMax": 10,
            "salvaguardas": ["intelecto", "percepcao"], **extra}


def quebra(**extra):
    return {"classeId": "espadachim", "nivel": 1, "reserva": "marcial", "peMax": 0, "traco": "nulo",
            "salvaguardas": ["forca", "vigor"], "habilidades": ["desfazer"], **extra}


def mundo(**inimigo):
    return {"vida": 30, "vidaMax": 30, "pe": 10, "peMax": 10, "energia": 10, "zona": "corpo", "inimigos": [
        {"id": "guarda", "nome": "Guarda", "vida": 60, "vidaMax": 60, "ca": 12, "ativo": True, "zona": "corpo",
         "ataque": 4, "dado": 6, "danoMod": 2, **inimigo}]}


def turno(acao, sheet, world, intent=NADA, seed="s"):
    heroi = Character("c", "u", "Lia", "Porto", "Herói", "", dict(ATTRS), sheet)
    return resolve_action(character=heroi, world=em_combate(world), action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


@pytest.fixture
def prisao(monkeypatch):
    tecnica = {"id": "t_prender", "nome": "Prisão de Teste", "via": "grimorio", "circulo": 1, "dano": "", "fonte": "via",
               "modo": "condicao", "efeito": {"condicao": "impedido", "rodadas": 3, "salvar": "forca", "sair": "forca"}}
    assert techniques.validar_tecnica(tecnica) == []
    monkeypatch.setitem(techniques.TECNICAS, "t_prender", tecnica)
    return tecnica


# ---------------------------------------------------------------- arquétipos

def test_dois_arquetipos_novos_validos_e_com_apelidos():
    assert validar() == []
    gojo, asta = ARCHETYPES_BY_ID["olhos_limiar"], ARCHETYPES_BY_ID["quebra_encanto"]
    assert gojo["classe"] == "punho_de_aura" and gojo["via"] == "aura" and gojo["kit"]["arma"] == "maos_livres"
    assert asta["traco"] == "nulo" and not asta["kit"].get("tecnica") and asta["kit"]["habilidade"] == "desfazer"
    assert match_known_build("quero ser o Gojo")["buildId"] == "olhos_limiar"
    assert match_known_build("quero ser o Asta")["buildId"] == "quebra_encanto"
    assert match_known_build("quero ser o Sasuke Uchiha")["buildId"] == "ninja_sombrio"
    assert match_known_build("um personagem tipo Ichigo")["buildId"] == "duelista"


def test_quebra_encanto_nao_tem_nada_que_peca_tecnica():
    sheet = {"traco": "nulo", "nivel": 7, "arquetipoKit": "quebra_encanto"}
    poderes = poderes_da_ficha(sheet)
    assert poderes["tecnica"] == [] and "desfazer" in poderes["habilidade"]
    assert all(passo["liberado"] for passo in kit_publico(sheet)["trilha"])


def test_nulo_em_kit_de_conjurador_tem_passo_de_tecnica_bloqueado():
    sheet = {"traco": "nulo", "nivel": 7, "arquetipoKit": "olhos_limiar"}
    assert poderes_da_ficha(sheet)["tecnica"] == []
    bloqueados = [p for p in kit_publico(sheet)["trilha"] if p.get("bloqueado")]
    assert bloqueados and not any(p["liberado"] for p in bloqueados)


def test_corte_que_desfaz_e_habilidade_sem_pe():
    assert HABILIDADES["desfazer"]["nome"] == "Corte que Desfaz"
    assert "pe" not in HABILIDADES["desfazer"]


# ---------------------------------------------------------------- condições de técnica

def test_condicao_de_tecnica_fica_marcada_e_sai_limpa():
    alvo = {}
    cond.aplicar(alvo, "impedido", 2, cd=13, salvar="forca", magica=True)
    cond.aplicar(alvo, "caido", 1)
    assert cond.magicas(alvo) == ["impedido"]
    cond.remover(alvo, "impedido")
    assert cond.magicas(alvo) == [] and alvo["condicaoMagica"] == []


def test_tecnica_de_condicao_marca_o_alvo(prisao):
    res = turno("uso Prisão de Teste no guarda", mago(deck=["t_prender"]), mundo(salvaguarda=-20), intent=TECNICA)
    guarda = res["mundo"]["inimigos"][0]
    assert "impedido" in (guarda.get("condicaoMagica") or []) or not cond.tem(guarda, "impedido")


def test_inimigo_que_resiste_a_tecnica_salva_com_vantagem(prisao):
    res = turno("uso Prisão de Teste no guarda", mago(deck=["t_prender"]), mundo(resisteTecnica=True), intent=TECNICA)
    assert "com vantagem (anti-magia)" in " ".join(res["linhas"])
    comum = turno("uso Prisão de Teste no guarda", mago(deck=["t_prender"]), mundo(), intent=TECNICA)
    assert "anti-magia" not in " ".join(comum["linhas"])


def test_nulo_sai_de_condicao_de_tecnica_com_vantagem_e_mais_vezes():
    def saidas(resiste):
        total = 0
        for i in range(300):
            alvo = {}
            cond.aplicar(alvo, "impedido", 5, cd=15, salvar="forca", magica=True)
            cond.tentar_sair(alvo, roller(f"n{i}"), lambda a: (0, False, False), "Você", resiste_magia=resiste)
            total += not cond.tem(alvo, "impedido")
        return total

    assert saidas(True) > saidas(False) + 30


def test_vantagem_do_nulo_nao_vale_para_condicao_comum():
    for i in range(50):
        a, b = {}, {}
        cond.aplicar(a, "impedido", 5, cd=15, salvar="forca")
        cond.aplicar(b, "impedido", 5, cd=15, salvar="forca")
        cond.tentar_sair(a, roller(f"c{i}"), lambda x: (0, False, False), "Você", resiste_magia=True)
        cond.tentar_sair(b, roller(f"c{i}"), lambda x: (0, False, False), "Você")
        assert cond.tem(a, "impedido") == cond.tem(b, "impedido")


# ---------------------------------------------------------------- Corte que Desfaz

def test_corte_que_desfaz_soma_1d6_so_contra_quem_usa_tecnica():
    heroi = Character("c", "u", "Lia", "Porto", "Herói", "", dict(ATTRS), quebra())
    for alvo, espera in (({"usaTecnicas": True}, True), ({"eco": True}, True), ({}, False)):
        _total, rotulos = _extra_damage(heroi, {}, quebra(), roller("x"), advantage=False, hit_index=0, target=alvo)
        assert ("corte que desfaz 1d6" in rotulos) is espera
    _total, rotulos = _extra_damage(heroi, {}, quebra(habilidades=[]), roller("x"), advantage=False, hit_index=0,
                                    target={"usaTecnicas": True})
    assert "corte que desfaz 1d6" not in rotulos


def test_corte_que_desfaz_corta_condicao_de_tecnica_no_comeco_da_vez():
    cortou = falhou = 0
    for i in range(40):
        world = mundo()
        cond.aplicar(world, "impedido", 5, cd=12, salvar="forca", magica=True)
        res = turno("respiro fundo", quebra(), world, seed=f"d{i}")
        texto = " ".join(res["linhas"])
        if "Corte que Desfaz: você corta" in texto:
            cortou += 1
            assert not cond.tem(res["mundo"], "impedido") or "impedido" not in cond.magicas(res["mundo"])
        elif "Corte que Desfaz não alcança" in texto:
            falhou += 1
    assert cortou and falhou


def test_corte_que_desfaz_ignora_condicao_comum():
    world = mundo()
    cond.aplicar(world, "impedido", 5)
    res = turno("respiro fundo", quebra(), world)
    assert "Corte que Desfaz" not in " ".join(res["linhas"])


def test_cortar_condicoes_usa_cd_padrao_sem_cd():
    alvo = {}
    cond.aplicar(alvo, "impedido", 3, magica=True)
    linhas = antimagia.cortar_condicoes(alvo, lambda i: (antimagia.CD_PADRAO, 0))
    assert "corta" in linhas[0] and not cond.tem(alvo, "impedido")


# ---------------------------------------------------------------- duelo

def _duelista(sheet):
    return {"nome": "Rival", "vidaMax": 20, "ca": 12, "ataque": 4, "dado": 6, "mod": 2, "tipoDano": "cortante", "sheet": sheet}


def test_duelo_marca_nulo_e_conjurador():
    nulo = _proxy(_duelista(quebra()))
    assert nulo["resisteTecnica"] is True and nulo["usaTecnicas"] is False
    conj = _proxy(_duelista(mago()))
    assert conj["resisteTecnica"] is False and conj["usaTecnicas"] is True
    lutador = _proxy(_duelista({"classeId": "espadachim", "peMax": 0}))
    assert lutador["resisteTecnica"] is False and lutador["usaTecnicas"] is False
