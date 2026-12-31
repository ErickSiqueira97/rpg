"""Cartão 346: o XP da conclusão não entra em dobro quando o turno cai no meio da gravação.

Antes, a ficha com o XP gravava sozinha (update_character_sheet) e o mundo com `xpPago` só depois, no save_turn.
Uma falha entre as duas deixava o XP na ficha e o mundo sem a marca: o reenvio do mesmo turno pagava outra vez
(caso do Quati, Sinos de Gelo, 832 → 1012). Agora a ficha grava na mesma transação do turno.
"""

import httpx
import pytest

from app import desfecho
from app.config import Settings
from app.engine import chamado
from app.factory import create_app
from test_fim_de_missao_desfecho import _saga_do_sal


class _Queda(RuntimeError):
    pass


async def _concluir(pasta, monkeypatch, *, cair: bool) -> tuple[int, dict]:
    """Sal no desfecho. Com `cair`, o botão de encerrar cai ao gravar o turno; depois o jogador decide por texto.

    Devolve (XP da ficha no fim, mundo gravado)."""
    pasta.mkdir()
    app = create_app(Settings(database_path=str(pasta / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token, headers, saga_id = await _saga_do_sal(client)
        user = store.user_by_token(token)
        memoria = store.saga_memory(user.id, saga_id)
        pid, mundo = memoria["personagemId"], memoria["mundo"]
        mundo["progressoConclusao"].update(ladraoIdentificado=True, suspeitoVencido=True)
        mundo["fase"], mundo["turnosDesfecho"] = "desfecho", desfecho.TURNOS_BOTAO_ENCERRAR
        store.save_world(user.id, saga_id, mundo)
        xp_antes = int(store.get_character(user.id, pid).sheet.get("xp") or 0)
        url = f"/api/sagas/{saga_id}/turnos"
        corpo = {"texto": desfecho.TEXTO_ENCERRAR, "encerrar": True}
        sse = {**headers, "Accept": "text/event-stream"}
        if cair:
            def cai(**_kw):
                raise _Queda("queda entre o crédito do XP e a marca de pago")

            with monkeypatch.context() as m:
                m.setattr(store, "save_turn", cai)
                with pytest.raises(_Queda):
                    await client.post(url, headers=sse, json=corpo)
            # O turno não gravou: nem a marca de pago nem o XP na ficha.
            assert not store.saga_memory(user.id, saga_id)["mundo"].get("xpPago")
            assert int(store.get_character(user.id, pid).sheet.get("xp") or 0) == xp_antes
        # O jogador escreve a decisão com outras palavras: chave de turno nova, o motor resolve de novo a partir
        # da ficha gravada (a decisão do desfecho não rola dado, então não há turno pendente que feche antes).
        assert (await client.post(url, headers=sse, json={"texto": "Devolvo o livro à guilda"})).status_code == 200
        assert store.saga_memory(user.id, saga_id)["mundo"].get("xpPago") is True
        # Missão encerrada: o botão não paga de novo.
        assert (await client.post(url, headers={**headers, "Accept": "application/json"}, json=corpo)).status_code == 409
        xp = int(store.get_character(user.id, pid).sheet.get("xp") or 0)
        final = store.saga_memory(user.id, saga_id)["mundo"]
    store.close()
    assert xp > xp_antes
    return xp, final


@pytest.mark.asyncio
async def test_turno_que_cai_ao_gravar_nao_paga_o_xp_duas_vezes(tmp_path, monkeypatch):
    # O Chamado do dia é sorteado por herói: a mesma semente nas duas contas deixa o XP comparável.
    sortear = chamado.sortear
    monkeypatch.setattr(chamado, "sortear", lambda dia, _semente: sortear(dia, "cartao346"))
    xp_limpo, mundo_limpo = await _concluir(tmp_path / "limpo", monkeypatch, cair=False)
    xp_reenvio, mundo_reenvio = await _concluir(tmp_path / "queda", monkeypatch, cair=True)
    assert mundo_reenvio.get("xpPago") is True
    assert mundo_reenvio["xpGanho"] == mundo_limpo["xpGanho"]
    # O reenvio paga o mesmo XP de uma conclusão sem queda: uma vez só.
    assert xp_reenvio == xp_limpo, (xp_limpo, xp_reenvio)
