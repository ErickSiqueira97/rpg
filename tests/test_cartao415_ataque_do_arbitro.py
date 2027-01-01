"""Cartão 415, decisão do dono (01/01): o golpe fora da lista do motor vira ataque básico.

Em combate, quando o árbitro lê ataque, o verbo é claramente ofensivo mas não está em `GOLPE_DECLARADO` e o texto cita
um inimigo presente, a ação resolve como ataque básico do motor: alvo, rolagem e dano registrados, sem custo extra.
Nunca como técnica (técnica é só pela barra + AGIR). Verbo ambíguo ("empurro", "seguro") não converte.
"""

import pytest

from app.catalog import ensure_level_one_marks
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.story import Character
from conftest import em_combate  # noqa: E402

FORTE = {"forca": 14, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 12}
PV = 30


def _heroi():
    return Character("c", "u", "Rin", "Porto", "espadachim", "", FORTE,
                     ensure_level_one_marks(blank_sheet("espadachim", FORTE)))


def _mundo(com_inimigo=True, ativo=True):
    inimigos = [{"id": "lobo", "nome": "Lobo Cinzento", "vida": PV, "vidaMax": PV, "ca": 5, "ataque": 3, "dado": 6,
                 "zona": "corpo", "ativo": ativo}] if com_inimigo else []
    world = {"vida": 40, "vidaMax": 40, "zona": "corpo", "condicoes": [], "inventario": [], "objetivoStatus": "ativa",
             "inimigos": inimigos}
    return em_combate(world) if com_inimigo and ativo else world


ATAQUE = '{"intencao": "atacar", "teste": {"tipo": "ataque", "atributo": "forca"}}'


def _agir(acao, intent=ATAQUE, seed="s", world=None):
    return resolve_action(character=_heroi(), world=world or _mundo(), action=acao, intent=parse_intent(intent),
                          seed=seed, mode="missao", profile="normal", abertura=False, now=1000)


def _pv(res) -> int:
    return int(res["mundo"]["inimigos"][0]["vida"])


FORA_DA_LISTA = [
    "Estripo o lobo",
    "Desmembro o lobo",
    "Eviscero o lobo com a lança",
    "Dou uma lambada no lobo",
    "Esquarteja o lobo",
    "Tento estripar o lobo",
    "Estripo ele",  # um inimigo só na luta: "ele" é o lobo
]


@pytest.mark.parametrize("acao", FORA_DA_LISTA)
def test_golpe_fora_da_lista_contra_o_inimigo_presente_e_ataque_basico(acao):
    for i in range(30):
        res = _agir(acao, seed=f"a{i}")
        rol = res["rolagem"]
        assert rol is not None and rol["tipo"] == "ataque", (acao, res["linhas"])
        assert rol["alvoChave"] == "lobo"
        assert not any(linha.startswith("🎲 Força") for linha in res["linhas"]), res["linhas"]
        if rol["resultado"] == "sucesso":
            assert rol["dano"] > 0 and _pv(res) == max(0, PV - rol["dano"])
            assert f"Lobo Cinzento: {PV} → {_pv(res)} PV" in next(
                linha for linha in res["linhas"] if linha.startswith("⚔️ Ataque:"))
            return
        assert _pv(res) == PV
    raise AssertionError(f"nenhum acerto em 30 sementes: {acao}")


def test_ataque_basico_nao_gasta_pe():
    antes = _heroi().sheet.get("pe")
    res = _agir("Estripo o lobo")
    assert res["rolagem"]["tipo"] == "ataque"
    assert res["sheet"].get("pe") == antes


@pytest.mark.parametrize("acao", [
    "Empurro o lobo",  # verbo ambíguo
    "Seguro o lobo pela nuca",
    "Agarro o lobo",
    "Canalizo fogo no lobo",  # cara de técnica: só pela barra
    "Não estripo o lobo",
    "Observo o lobo",
    "Falo com o lobo",
    "Me escondo do lobo",
    "Proponho uma trégua ao lobo",  # negociar tem rolagem própria (combate_vivo)
    "Fujo do lobo pela porta",
    "Estripo o bandido",  # ninguém com esse nome na luta
])
def test_nao_converte(acao):
    res = _agir(acao)
    assert (res["rolagem"] or {}).get("tipo") != "ataque", res["linhas"]
    assert _pv(res) == PV


def test_fora_de_combate_nao_converte():
    res = _agir("Estripo o lobo", world=_mundo(ativo=False))
    assert (res["rolagem"] or {}).get("tipo") != "ataque", res["linhas"]


def test_sem_o_arbitro_dizer_ataque_nao_converte():
    res = _agir("Estripo o lobo", intent='{"intencao": "teste", "teste": {"tipo": "atributo", "atributo": "forca"}}')
    assert (res["rolagem"] or {}).get("tipo") != "ataque", res["linhas"]


def test_pedido_de_tecnica_continua_tecnica():
    """Técnica só pela barra: o texto do botão ("uso uma técnica contra") segue técnica, não vira ataque básico."""
    res = _agir("Uso uma técnica contra o lobo")
    assert (res["rolagem"] or {}).get("tipo") != "ataque", res["linhas"]
