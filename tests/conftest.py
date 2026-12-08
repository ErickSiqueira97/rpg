import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture(autouse=True)
def _guilda_legado(request, monkeypatch):
    """Testes de antes da Guilda criam heróis e jogam direto qualquer missão: para eles, o herói criado no teste
    é um herói antigo (sem a trava de rank, sem a Prova sugerida). Os testes da Guilda marcam
    @pytest.mark.guilda e jogam com a regra de produção (app.guilda.PROVA_DISPONIVEL = True)."""
    if request.node.get_closest_marker("guilda") is None:
        from app import guilda

        monkeypatch.setattr(guilda, "PROVA_DISPONIVEL", False)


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
