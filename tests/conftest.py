import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app.db

# Senha nova em produção usa 600 mil rodadas (~0,1 s cada); a suíte cria milhares de contas.
# Os testes de senha conferem o padrão em app.db.PBKDF2_PADRAO.
app.db.PBKDF2_ROUNDS = 1_000


@pytest.fixture(autouse=True)
def _guilda_legado(request, monkeypatch):
    """Testes de antes da Guilda criam heróis e jogam direto qualquer missão: para eles, o herói criado no teste
    é um herói antigo (sem a trava de rank, sem a Prova sugerida). Os testes da Guilda marcam
    @pytest.mark.guilda e jogam com a regra de produção (app.guilda.PROVA_DISPONIVEL = True)."""
    if request.node.get_closest_marker("guilda") is None:
        from app import guilda

        monkeypatch.setattr(guilda, "PROVA_DISPONIVEL", False)


@pytest.fixture(autouse=True)
def _admin_pelo_cadastro(request, monkeypatch):
    """Testes do painel ADM cadastram o admin pela API. A regra de produção (nome de admin reservado)
    vale só nos testes marcados com @pytest.mark.admin_reservado."""
    if request.node.get_closest_marker("admin_reservado") is None:
        from app import admin

        monkeypatch.setattr(admin, "RESERVAR_NOME_NO_CADASTRO", False)


@pytest.fixture(autouse=True)
def _termo_aceito(request, monkeypatch):
    """Testes de antes do termo de conduta (Fase 2, item 24) jogam sem o aceite. Os do termo marcam
    @pytest.mark.termo e jogam com a regra de produção (sem aceite, o turno é recusado)."""
    if request.node.get_closest_marker("termo") is None:
        from app import termo_conduta

        monkeypatch.setattr(termo_conduta, "TERMO_OBRIGATORIO", False)


@pytest.fixture(autouse=True)
def _rng_sem_segredo():
    """O segredo das sementes (``app.engine.rng._SEGREDO``) é global do processo. Quem cria o app com
    ``semente_segredo`` (ex.: test_comparar_narradores, que usa um segredo aleatório) o deixa ligado, e no mesmo
    worker do xdist o teste seguinte rola outros dados: test_marcos_classe::test_motor_aplica_dano_de_tecnica_do_marco
    piscava assim (cartão 121). Todo teste começa sem segredo e, no fim, o valor de antes volta."""
    from app.engine import rng

    antes = rng._SEGREDO
    rng.definir_segredo("")
    yield
    rng._SEGREDO = antes


def em_combate(world: dict | None) -> dict | None:
    """Mundo de teste já no meio de um combate, com a iniciativa rolada e o herói na vez.

    Os testes de mecânica (técnicas, condições, reações...) montam o combate já em andamento;
    sem isto, o motor rolaria a iniciativa e quem a ganhasse agiria antes do herói, misturando
    o ataque do inimigo no que o teste quer medir. A iniciativa tem testes próprios."""
    if not isinstance(world, dict) or world.get("iniciativa"):
        return world
    from app.engine.resolve import _enemy_key

    ordem = [{"chave": "heroi", "nome": "Herói", "heroi": True, "d20": 20, "mod": 0, "valor": 99}]
    ordem += [{"chave": _enemy_key(e), "nome": e.get("nome") or "", "heroi": False, "d20": 1, "mod": 0, "valor": 1}
              for e in world.get("inimigos") or []]
    world["iniciativa"] = {"ativa": True, "ordem": ordem, "vez": "heroi", "rodada": 1}
    return world


def no_motor(monkeypatch, nome: str, valor) -> None:
    """Troca ``nome`` no resolve.py e em todas as partes da ação (app/engine/acao_*.py) que o usam.

    Desde a divisão do resolve.py (Fase 3), o dado rola no módulo de cada parte; trocar só no resolve.py
    não pega o ataque, a técnica nem a morte."""
    import importlib
    import pkgutil

    import app.engine as engine

    modulos = [importlib.import_module("app.engine.resolve")] + [
        importlib.import_module(f"app.engine.{m.name}") for m in pkgutil.iter_modules(engine.__path__)
        if m.name.startswith("acao_")]
    for modulo in modulos:
        if hasattr(modulo, nome):
            monkeypatch.setattr(modulo, nome, valor)


def farol_sem_atores():
    """O roteiro do farol sem o NPC com segredo, os pontos e o ambiente: uma missão de marcos simples.

    O farol era o exemplo de missão sem NPC do motor até ganhar o Guardião como ator (Onda das Missões). As regras
    dessas missões (teste vencido credita o marco, o chefe aparece na lista de inimigos...) seguem testadas aqui; o
    farol de verdade tem os testes dele em test_farol_mecanica_abertura.py."""
    from dataclasses import replace

    from app.missions import STARTER

    return replace(STARTER, atores=(), pontos=(), ambiente=())
