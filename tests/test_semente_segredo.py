"""Fase 1, item B: a semente dos dados mistura um segredo do servidor."""

import pytest

from app.config import Settings, load_settings
from app.engine import rng
from app.factory import create_app


@pytest.fixture(autouse=True)
def _sem_segredo_depois():
    yield
    rng.definir_segredo("")


def _dados(seed: str, n: int = 12) -> list[int]:
    gerador = rng.roller(seed)
    return [gerador.randint(1, 20) for _ in range(n)]


def test_mesma_saga_com_segredos_diferentes_rola_dados_diferentes():
    seed = rng.state_seed("saga-x", 7) + "|ataque"
    rng.definir_segredo("segredo-um")
    um = _dados(seed)
    assert _dados(seed) == um  # o mesmo segredo repete (turno refeito, replay)
    rng.definir_segredo("segredo-dois")
    assert _dados(seed) != um


def test_sem_segredo_os_dados_sao_os_de_antes():
    import hashlib
    import random

    seed = "saga-y|3|estado|teste"
    rng.definir_segredo("")
    antes = random.Random(int.from_bytes(hashlib.sha256(seed.encode()).digest()[:8], "big"))
    assert _dados(seed) == [antes.randint(1, 20) for _ in range(12)]


def test_com_segredo_nao_da_para_calcular_o_d20_pelo_id_e_turno():
    import hashlib
    import random

    seed = rng.state_seed("saga-z", 2) + "|teste"
    previsto = random.Random(int.from_bytes(hashlib.sha256(seed.encode()).digest()[:8], "big"))
    rng.definir_segredo("so-o-servidor-sabe")
    assert _dados(seed, 20) != [previsto.randint(1, 20) for _ in range(20)]


def test_o_app_liga_o_segredo_da_configuracao(tmp_path, monkeypatch):
    monkeypatch.setenv("RPG_SEMENTE_SEGREDO", "  do-env  ")
    assert load_settings().semente_segredo == "do-env"
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, semente_segredo="do-app"))
    assert rng.tem_segredo()
    assert "do-app" in app.state.settings.secrets  # some dos logs como as outras chaves
    app.state.store.close()
