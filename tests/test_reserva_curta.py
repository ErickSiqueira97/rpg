"""Reserva curta do Espadachim e do Furioso (decisão do Erick, 23/12/2026; origem: PR #464, caso do Rizzo).

Com Via, a classe sem reserva ganha PE na régua da meia reserva (`MEIA_PE`); sem Via (ou com traço Nulo), segue 0.
O rótulo da reserva continua "nenhuma": o tier (1º círculo), o custo e as taxas dos Mestres não mudam. Plena, pacto,
meia e marcial: a conta é a mesma de antes. Sem Via, o kit da classe (Ficha) continua funcionando na missão.
"""

from pathlib import Path

import httpx
import pytest

from app.arvore import mestres_do_heroi
from app.config import Settings
from app.db import Store
from app.engine.math import MEIA_PE, PACTO_PE, PLENA_PE, modifier
from app.engine.resolve import resolve_action
from app.engine.sheet import CLASSES, ajustar_reserva_curta, blank_sheet, pe_max, recompute_pe
from app.factory import create_app
from app.herois_prontos import HEROIS
from app.story import Character
from app.techniques import custo_pe, tier_da_ficha
from conftest import em_combate

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 14}
SEM_RESERVA = ("espadachim", "furioso")


def ficha(classe: str, nivel: int = 1, via: str = "", traco: str = "") -> dict:
    sheet = blank_sheet(classe, ATTRS, level=nivel, traco=traco)
    sheet["viaId"] = via
    return recompute_pe(sheet, ATTRS)


# ---------------------------------------------------------------- a conta


@pytest.mark.parametrize("classe", SEM_RESERVA)
def test_sem_reserva_com_via_tem_pe_na_regua_da_meia_reserva(classe):
    for nivel in range(1, 21):
        sheet = ficha(classe, nivel, via="aura")
        assert sheet["peMax"] == MEIA_PE[nivel - 1] > 0
        assert sheet["reserva"] == "nenhuma"  # o rótulo não muda: tier, custo e Mestres leem ele


@pytest.mark.parametrize("classe", SEM_RESERVA)
def test_sem_reserva_sem_via_ou_nulo_segue_sem_pe(classe):
    for nivel in (1, 9, 20):
        assert ficha(classe, nivel)["peMax"] == 0
        assert ficha(classe, nivel, via="aura", traco="nulo")["peMax"] == 0  # Nulo não usa Via
    assert pe_max(classe, 5, ATTRS) == (0, "nenhuma")


def test_reserva_curta_nao_mexe_no_tier_no_custo_nem_nos_mestres():
    com_via = ficha("espadachim", 20, via="aura")
    assert tier_da_ficha(com_via) == 1
    assert custo_pe(1, com_via["reserva"]) == 2
    assert [m["runas"] for m in mestres_do_heroi(com_via)] == [75]  # só o 1º Mestre, como antes


def test_regressao_plena_pacto_meia_e_marcial_nao_mudam_com_via():
    """Valores antes/depois: a conta das outras reservas é a da tabela, com ou sem Via."""
    for classe, spec in CLASSES.items():
        if spec["reserva"] == "nenhuma":
            continue
        for nivel in range(1, 21):
            esperado = {
                "plena": PLENA_PE[nivel - 1],
                "plena_nivel": PLENA_PE[nivel - 1] + nivel,
                "meia": MEIA_PE[nivel - 1],
                "pacto": PACTO_PE[nivel - 1],
                "marcial": max(1, nivel + modifier(ATTRS[spec["atributo"]])),
            }[spec["reserva"]]
            assert ficha(classe, nivel)["peMax"] == esperado, (classe, nivel)
            assert ficha(classe, nivel, via="aura")["peMax"] == esperado, (classe, nivel)


def test_ficha_antiga_ganha_o_pe_uma_vez():
    antiga = ficha("espadachim", 9, via="aura") | {"peMax": 0}
    assert ajustar_reserva_curta(antiga) and antiga["peMax"] == MEIA_PE[8]
    assert not ajustar_reserva_curta(antiga)  # idempotente
    assert not ajustar_reserva_curta(ficha("espadachim", 9))  # sem Via: nada
    assert not ajustar_reserva_curta(ficha("furioso", 9, via="aura", traco="nulo") | {"peMax": 0})
    assert not ajustar_reserva_curta(ficha("grimorista", 9, via="grimorio"))


def test_o_banco_acerta_o_pe_das_fichas_antigas_ao_abrir(tmp_path):
    caminho = str(tmp_path / "rpg.sqlite")
    store = Store(caminho)
    user, _token = store.create_user("rizzo_antigo", "segredo", 0, 7)
    antiga = ficha("espadachim", 3, via="folego_interior") | {"peMax": 0}
    sem_via = ficha("furioso", 3)
    c_antiga = store.create_character(user.id, "Antiga", "Vale", "Espadachim", "x", ATTRS, 0, sheet=antiga)
    c_sem_via = store.create_character(user.id, "SemVia", "Vale", "Furioso", "x", ATTRS, 0, sheet=sem_via)
    store.close()
    store = Store(caminho)
    assert store.get_character(user.id, c_antiga.id).sheet["peMax"] == MEIA_PE[2]
    assert store.get_character(user.id, c_sem_via.id).sheet["peMax"] == 0
    store.close()


# ---------------------------------------------------------------- criação e o Bram


def _app(tmp_path):
    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))


async def _criar(client, usuario: str, corpo: dict) -> dict:
    conta = await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo1"})
    headers = {"Authorization": "Bearer " + conta.json()["token"], "Accept": "application/json"}
    resposta = await client.post("/api/personagens", headers=headers, json=corpo)
    assert resposta.status_code == 200, resposta.text
    return resposta.json()["ficha"]


def _corpo(classe: str, **extra) -> dict:
    return {"nome": "Prova", "origem": "Mercenário", "origemId": "mercenario", "arquetipo": "Errante",
            "conceito": "prova da reserva curta", "classe": classe, "atributos":
            {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}, **extra}


@pytest.mark.asyncio
async def test_criacao_da_o_pe_da_reserva_curta_e_o_nulo_continua_sem(tmp_path):
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as client:
        com_via = await _criar(client, "rc1", _corpo("Espadachim", via="aura"))
        sem_via = await _criar(client, "rc2", _corpo("Furioso"))
        nulo = await _criar(client, "rc3", _corpo("Furioso", via="aura", traco="nulo"))
    app.state.store.close()
    assert (com_via["viaId"], com_via["peMax"], com_via["reserva"]) == ("aura", MEIA_PE[0], "nenhuma")
    assert (sem_via["viaId"], sem_via["peMax"]) == ("", 0)
    assert (nulo["viaId"], nulo["peMax"]) == ("", 0)


@pytest.mark.asyncio
async def test_bram_nasce_com_via_e_com_pe(tmp_path):
    bram = HEROIS[0]
    assert bram["classe"] == "Espadachim" and bram["ficha"]["via"] == "aura"
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as client:
        sheet = await _criar(client, "bram", bram["ficha"])
    app.state.store.close()
    assert sheet["classeId"] == "espadachim" and sheet["viaId"] == "aura"
    assert sheet["peMax"] == MEIA_PE[0] > 0


# ---------------------------------------------------------------- sem Via também joga (regra de 23/12 14:17)


def _mundo() -> dict:
    return em_combate({"vida": 8, "vidaMax": 20, "pe": 0, "peMax": 0, "energia": 0, "zona": "corpo", "inimigos": [
        {"id": "g", "nome": "Guarda", "vida": 60, "vidaMax": 60, "ca": 12, "ativo": True, "zona": "corpo",
         "ataque": 4, "dado": 6, "danoMod": 2}]})


def _usar(classe: str, acao: str, traco: str = "") -> dict:
    from app.catalog import ensure_level_one_marks

    sheet = ensure_level_one_marks(ficha(classe, 1, traco=traco), include_pending=True)
    heroi = Character("c", "u", "Lia", "Porto", classe, "", dict(ATTRS), sheet)
    return resolve_action(character=heroi, world=_mundo(), action=acao, intent={"tipo": "habilidade"},
                          seed="rc", mode="missao", profile="normal", abertura=False, now=0)


@pytest.mark.parametrize("traco", ["", "nulo"])
def test_espadachim_sem_via_usa_retomar_folego_da_ficha(traco):
    res = _usar("espadachim", "uso Retomar Fôlego", traco)
    assert res["mundo"]["vida"] > 8 and res["mundo"]["retomarFolegoUsado"]


@pytest.mark.parametrize("traco", ["", "nulo"])
def test_furioso_sem_via_usa_a_furia_da_ficha(traco):
    res = _usar("furioso", "uso Fúria", traco)
    assert res["mundo"]["furiaAtiva"] is True


def test_o_aviso_do_sem_via_continua_apontando_a_ficha():
    """O texto do #464 só é verdade se o kit da classe funciona sem Via (os dois testes acima)."""
    tela = (Path(__file__).resolve().parents[1] / "static" / "tela-jogo.js").read_text(encoding="utf-8")
    assert "Os golpes da classe e as habilidades estão na Ficha." in tela
