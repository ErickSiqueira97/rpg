"""Cartão 361 · Nota 91, frente Narração: prosa limpa e fiel ao estado do motor.

- item 2: morto não recua nem foge na prosa; o herói não desfere "três golpes" quando o motor rolou um.
- item 4: a tela recebe a prosa uma vez, já conferida; a cena reescrita não troca o que o jogador já leu.
"""

import sys
from pathlib import Path

import pytest

from app.memory import conferir_alvo_e_atores, conferir_golpes_contados

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa  # noqa: E402
from test_cartao290_narrador_fio import Provedor, _gateway  # noqa: E402
from test_narrador_v99 import _sse  # noqa: E402


# ------------------------------------------------------------------ item 2: prosa contra o estado


def test_inimigo_caido_nao_recua_nem_foge():
    mundo = {"inimigos": [{"id": "croc", "nome": "Crocodilo", "vida": 0, "vidaMax": 8, "ativo": False}]}
    resolved = {"linhas": [], "rolagem": {}}
    assert any(p.startswith("ATORES:") for p in conferir_alvo_e_atores("O Crocodilo recua para a água.", mundo, resolved))
    assert any(p.startswith("ATORES:") for p in conferir_alvo_e_atores("O Crocodilo foge pela margem.", mundo, resolved))
    assert conferir_alvo_e_atores("O Crocodilo não se levanta mais.", mundo, resolved) == []


def test_golpes_da_prosa_nao_passam_dos_rolados():
    um = {"rolagem": {"tipo": "ataque"}}
    assert conferir_golpes_contados("Você desfere três golpes rápidos no Crocodilo.", um)
    assert conferir_golpes_contados("Você golpeia o Crocodilo duas vezes.", um)
    assert conferir_golpes_contados("Você desfere um golpe firme no Crocodilo.", um) == []
    dois = {"rolagem": {"tipo": "ataque", "golpes": [{}, {}]}}
    assert conferir_golpes_contados("Você desfere dois golpes no Crocodilo.", dois) == []  # Ataque Extra
    assert conferir_golpes_contados("Você conta três golpes no tronco.", {"rolagem": {"tipo": "teste"}}) == []


# ------------------------------------------------------------------ item 4: texto transmitido não muda


@pytest.mark.asyncio
@pytest.mark.parametrize("unica", [False, True])
async def test_cena_reescrita_chega_uma_vez_so_na_tela(tmp_path, unica):
    provedor = Provedor("normal")
    async with _mesa(tmp_path, _gateway(provedor), narrador_chamada_unica=unica) as (app, client, headers, sid):
        sse = {**headers, "Accept": "text/event-stream"}
        await client.post(f"/api/sagas/{sid}/turnos", headers=sse, json={"abertura": True})
        # A mesma prosa da abertura: o validador "repete a abertura" recusa a cena e o servidor a troca.
        eventos = _sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse,
                                         json={"texto": "Olho a escada do farol.", "idTurno": "c361"}))
        assert "done" in eventos, eventos.get("erro")
        assert len(eventos.get("token", [])) == 1
        assert [t for t in eventos.get("troca", []) if not t.get("rascunho")] == []
        assert eventos["token"][0]["texto"].strip() in eventos["done"][0]["narrativa"]
