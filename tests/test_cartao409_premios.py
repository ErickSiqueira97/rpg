from dataclasses import replace

import pytest

from scripts import checar_catalogo_375 as auditor


@pytest.mark.parametrize("campo", ["recompensa_item", "recompensa_extra"])
def test_item_da_ultima_noite_precisa_existir(monkeypatch, campo):
    campanha = next(iter(auditor.HISTORIAS.values()))
    ultimo = campanha.atos[-1].script
    assert not list(auditor.recompensas(ultimo))
    valor = "ausente" if campo == "recompensa_item" else ("ausente",)
    monkeypatch.setitem(auditor.HISTORIAS, campanha.id, replace(campanha, **{campo: valor}))
    assert any("ausente" in erro for _, erro in auditor.recompensas(ultimo))


def test_entrega_de_consumivel_sem_equipamento():
    from scripts.gerador.portao import recompensas_itemizadas

    assert not recompensas_itemizadas({"entrega": {"itens": ["Poção de Cura"]}})
    assert recompensas_itemizadas({"entrega": {"itens": ["Consumível inexistente"]}})


def test_item_que_nao_resolve_na_mochila(monkeypatch):
    from app import dados_missoes

    dados = dados_missoes.missoes()[0]
    script = auditor.CATALOG[dados["id"]]
    assert not list(auditor.recompensas(script))
    monkeypatch.setattr(dados_missoes, "missoes", lambda: [{**dados, "entrega": {"itens": ["Desconhecido"]}}])
    assert any("sem id na mochila" in msg for _, msg in auditor.recompensas(script))
