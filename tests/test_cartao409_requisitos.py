from dataclasses import replace

import pytest

from app.missions import STARTER
from app.validar_historias import requisitos_da_missao
from scripts.checar_catalogo_375 import verificar


@pytest.mark.parametrize("condicao", ["apos_marco:ausente", "escolha:ausente", "apoz_marco:alvo"])
def test_caca_sem_gatilho_no_roteiro(condicao):
    pista = {"onde": STARTER.markers[0][0], "condicao": condicao}
    s = replace(STARTER, caca=({"pista": pista},))
    assert any(condicao in motivo for _, motivo in verificar(s))


@pytest.mark.parametrize("campo,alvo", [("preparo", "ausente"), ("marco", "ausente"), ("pistas", ["ausente"])])
def test_requisito_ausente_do_ator(campo, alvo):
    ator = {"id": "vigia", "preparo": {"exige": alvo} if campo == "preparo" else {},
            "superacao": {"rotas": [{"pericias": ["persuasao"], "exige": {campo: alvo}}]} if campo != "preparo" else {}}
    assert any("ausente" in erro for erro in requisitos_da_missao({"porta"}, [ator], [], set()))


def test_gatilhos_resolvem_no_mesmo_roteiro():
    ator = {"id": "vigia", "pistas": [{"id": "chave"}], "preparo": {"exige": "porta"},
            "superacao": {"pericias": ["persuasao"], "exige": {"marco": "porta", "pistas": ["chave"]}}}
    pistas = [{"pista": {"onde": "porta", "condicao": c}} for c in ("apos_marco:porta", "escolha:abrir", "noite")]
    assert not requisitos_da_missao({"porta"}, [ator], pistas, {"abrir"})


def test_escolha_presa_a_marco_ausente(monkeypatch):
    from app.escolhas import ESCOLHAS

    monkeypatch.setitem(ESCOLHAS, STARTER.id, {"marco": "ausente", "opcoes": []})
    assert any("escolha presa a marco ausente" in msg for _, msg in verificar(STARTER))
