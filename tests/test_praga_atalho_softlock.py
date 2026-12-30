"""Cartão 342: a Praga pelo atalho (app/engine/chefe.py) entrava em soft-lock.

Prova jogada do Bambu (30/12): direto ao chefe, pagando o atalho, chefe morto, "Seguir os rastros" em 0/1 para
sempre, sem desfecho nem recompensa, Diário sem a pista do ninho.
"""

import httpx
import pytest

from app import caca
from app import rotina as R
from app.config import Settings
from app.desfecho import em_desfecho, foi_pulado
from app.factory import create_app
from test_guilda_rank import FICHA_API, _conta

RID = "rotina-praga-vespera-e"


@pytest.mark.asyncio
async def test_praga_pelo_atalho_nao_trava(tmp_path, monkeypatch):
    monkeypatch.setattr(caca, "percepcao_passiva", lambda *_a, **_k: 20)
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "rotina_praga")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        store = app.state.store
        uid = store.user_by_username("rotina_praga").id
        monkeypatch.setattr(R, "oferta_do_dia", lambda *_a, **_k: [R.ROTINAS[RID]])
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": RID})
        assert r.status_code == 200, r.text
        sid = r.json()["id"]
        await client.post(f"/api/sagas/{sid}/turnos", headers=h, json={"abertura": True})
        chefe = R.ROTINAS[RID].final_enemy[1]
        for _ in range(30):
            w = store.saga_memory(uid, sid)["mundo"]
            boss = next(e for e in w["inimigos"] if e.get("final"))
            if int(boss["vida"]) <= 0:
                break
            w["vida"] = w["vidaMax"]  # a prova é do registro, não do dado: o herói não cai no meio
            store.save_world(uid, sid, w)
            r = await client.post(f"/api/sagas/{sid}/turnos", headers=h, json={"texto": f"Ataco o {chefe}."})
            assert r.status_code == 200, r.text
        w = store.saga_memory(uid, sid)["mundo"]
        assert w.get("atalhoChefePago")
        assert int(next(e for e in w["inimigos"] if e.get("final"))["vida"]) <= 0
        progresso = w["progressoConclusao"]
        assert progresso["pragaVencida"]
        # O rastro que o atalho ultrapassou fica registrado como pulado (não 0/1 para sempre) e o desfecho abre.
        assert foi_pulado(progresso["origemAchada"]), "Seguir os rastros ficou 0/1 com o chefe morto"
        assert [(m["id"], m["estado"]) for m in w["marcosOrdem"]] == [("origemAchada", "pulado"),
                                                                       ("pragaVencida", "cumprido")]
        assert em_desfecho(w)
        # O ninho aberto (segunda chance de quem não leu os sinais) entra no Diário.
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=h, json={"texto": "Examino o ninho."})
        assert r.status_code == 200, r.text
        w = store.saga_memory(uid, sid)["mundo"]
        assert w["caca"]["vistas"] == ["rotina_praga_vespera"]
        assert any(e.get("tipo") == "caca" for e in w.get("eventos") or [])
        # E a decisão final fecha a missão.
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=h, json={"texto": "Destruo o ninho."})
        assert r.status_code == 200, r.text
        w = store.saga_memory(uid, sid)["mundo"]
        assert w.get("objetivoStatus") == "concluida" and w.get("recompensaElegivel")
    app.state.store.close()



def _mundo_chefe_caido(atalho):
    marcos = [{"id": "rastro", "rotulo": "Seguir rastros", "tipo": "narrativo"},
              {"id": "chefe", "rotulo": "Chefe vencido", "tipo": "inimigo"},
              {"id": "fim", "rotulo": "Destino decidido", "tipo": "final"}]
    return {"marcosConclusao": marcos, "progressoConclusao": {"rastro": False, "chefe": False, "fim": ""},
            "turnoAtual": 5, "atalhoChefePago": atalho, "inimigos": [{"nome": "Chefe", "final": True, "vida": 0}]}


@pytest.mark.parametrize("creditar", ["dano", "convencido"])
def test_motor_creditando_o_chefe_pelo_atalho_fecha_o_rastro(creditar):
    """Mecanismo (qualquer missão): pelo atalho pago, o passo narrativo ultrapassado vira pulado. Sem atalho segue
    aberto, para ainda ser cumprido depois do chefe (o diário do Corvo-Marinho, tests/test_bug01_campanha_conclui.py)."""
    from app.engine.chefe import _marcar_convencido
    from app.engine.resolve import _mark_engine_progress

    creditar = _mark_engine_progress if creditar == "dano" else _marcar_convencido
    w = _mundo_chefe_caido(atalho=True)
    creditar(w)
    assert foi_pulado(w["progressoConclusao"]["rastro"])
    assert [(m["id"], m["estado"]) for m in w["marcosOrdem"]] == [("rastro", "pulado"), ("chefe", "cumprido")]
    w = _mundo_chefe_caido(atalho=False)
    creditar(w)
    assert w["progressoConclusao"]["rastro"] is False and w["progressoConclusao"]["chefe"] is True
