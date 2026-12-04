"""Item 3 da fila de provedores: o aviso de "muitas mesas" só quando todos os provedores estão fora.

- ação repetida (o motor responde curto, sem IA) não passa pelo limitador;
- com um provedor em 429 e outro livre, o turno sai normal (nada de aviso);
- com todos em pausa, nenhuma chamada é feita: o aviso diz o tempo real, ou sai a narração de reserva
  quando a ação tem teste; o turno do dia e a vida não são gastos.
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa  # noqa: E402
from test_fila_provedores import Roteiro, _gateway  # noqa: E402

from app.gate import Gate  # noqa: E402
from app.llm import cadeia_do_narrador  # noqa: E402

CENA = json.dumps({"intencao": "nenhum", "teste": {"tipo": "nenhum"}, "riscos": {"falha": "nenhum"},
                   "narrativa": {"cena": "O céu está cinzento sobre o cais.", "sucesso": "", "falha": ""},
                   "estado": {"beat": "Lia olhou o céu."}}, ensure_ascii=False)
PROSA_ABERTURA = ("<narrativa>\nA névoa cobre o cais de Véspera.\n</narrativa>\n<estado>\n"
                  '{"beat":"Lia chegou ao cais."}\n</estado>')


def _roteiro():
    return Roteiro(json_texto=CENA)


async def _abrir(client, headers, sid):
    r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
    assert r.status_code == 200, r.text[:500]


@pytest.mark.asyncio
async def test_acao_repetida_nao_passa_pelo_limitador(tmp_path):
    gw = _gateway(_roteiro())
    async with _mesa(tmp_path, gw) as (app, client, headers, sid):
        await _abrir(client, headers, sid)
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Olho o céu."})
        assert r.status_code == 200, r.text[:500]
        # Limitador lotado (todas as vagas ocupadas, sem fila de espera).
        cheio = Gate(1, 0, 0.1)
        await cheio.__aenter__()
        app.state.narrator.gate = cheio
        chamadas = len(gw.complete.chamadas)
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Olho o céu."})
        assert r.status_code == 200, r.text[:500]
        assert "Insistir do mesmo jeito" in r.json()["narrativa"]
        assert len(gw.complete.chamadas) == chamadas  # sem IA
        # Uma ação nova precisa da IA: aí sim o limitador barra, com o tempo estimado.
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Ando até o farol."})
        assert r.status_code == 429
        assert "tente de novo em ~1 min" in r.json()["mensagem"]
        assert "uns segundos" not in r.json()["mensagem"]


@pytest.mark.asyncio
async def test_um_provedor_esgotado_e_outro_livre_nao_mostra_aviso(tmp_path):
    roteiro = Roteiro({"gemini/": ["429dia"] * 5}, json_texto=CENA)
    gw = _gateway(roteiro, narrador_preferencia=5)
    async with _mesa(tmp_path, gw) as (app, client, headers, sid):
        await _abrir(client, headers, sid)
        for texto in ("Olho o céu.", "Escuto o mar.", "Cheiro o ar salgado."):
            r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": texto})
            assert r.status_code == 200, r.text[:500]
            assert not r.json().get("narracaoReserva")
        gemini = [m for m in roteiro.chamadas if m.startswith("gemini/")]
        assert len(gemini) == 1  # esgotou na 1ª e ficou em pausa: não é mais chamado


@pytest.mark.asyncio
async def test_limitador_so_barra_com_todos_esgotados_e_diz_o_tempo_real(tmp_path):
    gw = _gateway(_roteiro())
    async with _mesa(tmp_path, gw) as (app, client, headers, sid):
        await _abrir(client, headers, sid)
        store = app.state.store
        user = store.user_by_username("lia")
        antes = store.saga_memory(user.id, sid)
        for tentativa in cadeia_do_narrador(gw.settings):
            gw.fila.pausar(tentativa.model, 12 * 60, "cota_minuto")
        # O limitador lotado não importa: sem provedor livre, o turno nem pede vaga.
        cheio = Gate(1, 0, 0.1)
        await cheio.__aenter__()
        app.state.narrator.gate = cheio
        chamadas = len(gw.complete.chamadas)
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Olho o céu."})
        assert r.status_code == 503
        assert "tente de novo em ~12 min" in r.json()["mensagem"]
        assert len(gw.complete.chamadas) == chamadas
        depois = store.saga_memory(user.id, sid)
        assert len(depois["mensagens"]) == len(antes["mensagens"])
        # Ação com teste: o motor resolve e sai a narração de reserva, sem esperar nem chamar a IA.
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Ataco o poste com a espada."})
        assert r.status_code == 200, r.text[:500]
        assert r.json()["narracaoReserva"] is True
        assert len(gw.complete.chamadas) == chamadas
