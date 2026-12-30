"""Cartão 346: o XP da conclusão não entra em dobro quando o turno cai no meio da gravação.

Antes, a ficha com o XP gravava sozinha (update_character_sheet) e o mundo com `xpPago` só depois, no save_turn.
Uma falha entre as duas deixava o XP na ficha e o mundo sem a marca: o reenvio do mesmo turno pagava outra vez
(caso do Quati, Sinos de Gelo, 832 → 1012). Agora a ficha grava na mesma transação do turno.
"""

import httpx
import pytest

from app import desfecho
from app.config import Settings
from app.factory import create_app
from test_fim_de_missao_desfecho import _saga_do_sal


class _Queda(RuntimeError):
    pass


@pytest.mark.asyncio
async def test_turno_que_cai_ao_gravar_nao_paga_o_xp_duas_vezes(tmp_path, monkeypatch):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token, headers, saga_id = await _saga_do_sal(client)
        user = store.user_by_token(token)
        mundo = store.saga_memory(user.id, saga_id)["mundo"]
        pid = mundo.get("personagemId") or store.saga_memory(user.id, saga_id)["personagemId"]
        mundo["progressoConclusao"].update(ladraoIdentificado=True, suspeitoVencido=True)
        mundo["fase"], mundo["turnosDesfecho"] = "desfecho", desfecho.TURNOS_BOTAO_ENCERRAR
        store.save_world(user.id, saga_id, mundo)
        xp_antes = int(store.get_character(user.id, pid).sheet.get("xp") or 0)
        url = f"/api/sagas/{saga_id}/turnos"
        corpo = {"texto": desfecho.TEXTO_ENCERRAR, "encerrar": True}
        sse = {**headers, "Accept": "text/event-stream"}

        # 1ª tentativa: o desfecho calcula e credita, e o processo cai ao gravar o turno.
        gravar = store.save_turn

        def cai(**_kw):
            raise _Queda("queda entre o crédito e a marca de pago")

        monkeypatch.setattr(store, "save_turn", cai)
        try:
            await client.post(url, headers=sse, json=corpo)
        except _Queda:
            pass
        assert not store.saga_memory(user.id, saga_id)["mundo"].get("xpPago")
        # Nada pago nem marcado: a ficha não ganhou o XP sozinha.
        assert int(store.get_character(user.id, pid).sheet.get("xp") or 0) == xp_antes

        # 2ª tentativa (reenvio): conclui e paga uma vez só.
        monkeypatch.setattr(store, "save_turn", gravar)
        resposta = await client.post(url, headers=sse, json=corpo)
        assert resposta.status_code == 200
        final = store.saga_memory(user.id, saga_id)["mundo"]
        assert final.get("xpPago") is True and final.get("xpGanho", 0) > 0
        xp_depois = int(store.get_character(user.id, pid).sheet.get("xp") or 0)
        assert xp_depois == xp_antes + int(final["xpGanho"]), (xp_antes, final["xpGanho"], xp_depois)

        # Missão encerrada: nem o botão nem outro turno pagam de novo.
        assert (await client.post(url, headers={**headers, "Accept": "application/json"}, json=corpo)).status_code == 409
        assert int(store.get_character(user.id, pid).sheet.get("xp") or 0) == xp_depois
    store.close()
