"""Plano de progressão, fase 3: contratos de rotina da Guilda."""

import httpx
import pytest

from app import rotina as R
from app.config import Settings
from app.factory import create_app
from app.mapas import mapa_da_missao, validar_mapas
from app.missions import mission_by_id
from app.validar_historias import validar_roteiro
from test_guilda_rank import FICHA_API, _conta


def test_120_contratos_validos_nos_seis_ranks():
    assert len(R.ROTINAS) - len(R.CACADAS) == 4 * 5 * 6  # a Caçada (SRD, Etapa 3) tem um contrato por criatura
    erros = [e for s in R.ROTINAS.values() for e in validar_roteiro(s)]
    assert erros == []
    assert validar_mapas() == []
    for rank, nivel in R.NIVEL_DO_RANK.items():
        script = R.ROTINAS[f"rotina-praga-vespera-{rank.lower()}"]
        assert script.recommended_level == nivel and script.title.startswith(f"Rotina {rank}:")


def test_textos_concordam_e_sem_tema_de_mar():
    for s in R.ROTINAS.values():
        texto = " ".join([s.title, s.place, s.objective, *s.beats]).lower()
        assert "{" not in texto and "nos ladeiras" not in texto and "nos ruínas" not in texto
        for palavra in ("mar ", "praia", "maré", "navio", "porto", "litoral", "naufr"):
            assert palavra not in texto, (s.id, palavra)


def test_rotina_e_achada_pelo_motor_e_tem_mapa():
    script = mission_by_id("rotina-recado-cinzario-b")
    assert script is R.ROTINAS["rotina-recado-cinzario-b"]
    mapa = mapa_da_missao(script.id)
    assert mapa is not None and len([n for n in mapa["nos"] if n["id"].startswith("obj-")]) == 3


def test_oferta_do_dia_estavel_no_rank_do_heroi_e_muda_por_dia():
    sheet = {"nivel": 6}
    hoje = R.oferta_do_dia("heroi-1", sheet, "2026-12-08")
    assert hoje == R.oferta_do_dia("heroi-1", sheet, "2026-12-08")  # mesma semente, mesma oferta
    assert len(hoje) == 3 and len({s.id.split("-")[1] for s in hoje}) == 3  # modelos diferentes
    assert all(s.id.split("-")[3] == "c" for s in hoje)  # nível 6 sem rank da Guilda: faixa C
    dias = {tuple(s.id for s in R.oferta_do_dia("heroi-1", sheet, f"2026-12-{d:02d}")) for d in range(1, 15)}
    assert len(dias) > 5
    com_rank = {"nivel": 9, "guilda": {"rank": "D", "historico": [], "feitos": []}}
    assert all(s.id.split("-")[3] == "d" for s in R.oferta_do_dia("heroi-1", com_rank, "2026-12-08"))


def test_limite_pago_por_dia():
    sheet = {}
    for _ in range(3):
        assert R.restantes_hoje(sheet, "d1") > 0
        sheet = R.marcar_paga(sheet, "d1")
    assert R.restantes_hoje(sheet, "d1") == 0
    assert R.restantes_hoje(sheet, "d2") == 3  # dia novo zera


# --------------------------------------------------------------------------- pela API


async def _heroi(client, nome):
    h = await _conta(client, nome)
    pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
    return h, pid


async def _concluir(app, client, h, uid, rid, pid):
    r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": rid})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    await client.post(f"/api/sagas/{sid}/turnos", headers=h, json={"abertura": True})
    store = app.state.store
    w = store.saga_memory(uid, sid)["mundo"]
    script = R.ROTINAS[rid]
    w["progressoConclusao"] = {**(w.get("progressoConclusao") or {}), script.markers[0][0]: True, script.markers[1][0]: True}
    for inimigo in w.get("inimigos") or []:
        inimigo["vida"] = 0
    # A rotina foi jogada até aqui (3 turnos; o da decisão é o 4º): XP cheio pelos turnos (Fase 1d).
    w["turnosHeroi"] = 3
    store.save_world(uid, sid, w)
    texto = {"praga": "Decido: entrego o ninho à Guilda do Arremate.",
             "escolta": "Decido: entrego a carga à Guilda do Arremate.",
             "achado": "Decido: entrego o relicário à Guilda do Arremate.",
             "recado": "Decido: entrego o recado à Guilda do Arremate.",
             "caca": "Decido: selo a entrada do covil e aviso a Guilda do Arremate."}[rid.split("-")[1]]
    r = await client.post(f"/api/sagas/{sid}/turnos", headers=h, json={"texto": texto})
    assert r.status_code == 200, r.text
    mundo = store.saga_memory(uid, sid)["mundo"]
    assert mundo["objetivoStatus"] == "concluida", mundo.get("progressoConclusao")
    return mundo


@pytest.mark.asyncio
async def test_api_quadro_aceite_pagamento_e_limite(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, pid = await _heroi(client, "rotina_um")
        store = app.state.store
        uid = store.user_by_username("rotina_um").id
        # Sem herói, o quadro não traz rotina; com herói, traz 3.
        sem = (await client.get("/api/missoes")).json()["missoes"]
        assert not any(m["rotina"] for m in sem)
        missoes = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()["missoes"]
        rotinas = [m for m in missoes if m["rotina"]]
        assert len(rotinas) == 3 and all(m["rank"] == "E" and m["liberada"] for m in rotinas)
        assert all(m["rotinaRestantesHoje"] == 3 and m["mapa"] for m in rotinas)
        # Fora do quadro de hoje: recusado.
        fora = next(rid for rid in R.ROTINAS if rid.endswith("-e") and rid not in {m["id"] for m in rotinas})
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": fora})
        assert r.status_code == 409 and r.json()["codigo"] == "rotina_fora_do_quadro"

        rid = next(m["id"] for m in rotinas if not m["id"].startswith("rotina-caca-"))  # a Caçada tem outro fim
        xp = []
        for numero in range(4):
            quadro = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()["missoes"]
            cartao = next(m for m in quadro if m["id"] == rid)
            assert cartao["rotinaRestantesHoje"] == 3 - numero
            assert cartao["rotinaLimite"] == 3
            previa = cartao["recompensa"]
            antes = int(store.get_character(uid, pid).sheet.get("xp") or 0)
            runas_antes = store.wallet_balance("personagem", pid, "runas", 2_000_000_000)
            mundo = await _concluir(app, client, h, uid, rid, pid)
            xp.append((mundo["xpGanho"], store.wallet_balance("personagem", pid, "runas", 2_000_000_000) - runas_antes))
            assert int(store.get_character(uid, pid).sheet.get("xp") or 0) - antes >= mundo["xpGanho"]
            assert xp[-1] == (previa["xp"], previa["runas"])
            if numero == 3:
                assert "Limite diário" in previa["motivo"] and "epicoTexto" not in previa
                # Cartão 452: a conclusão cortada diz por quê, na tela de fim e no registro.
                assert mundo["recompensa"]["aviso"] == R.AVISO_SEM_PAGAMENTO
                assert R.AVISO_SEM_PAGAMENTO in mundo["ganhosDaConclusao"]
            else:
                assert "aviso" not in mundo["recompensa"]
                assert R.AVISO_SEM_PAGAMENTO not in mundo["ganhosDaConclusao"]
        # Rank E, meio contrato: 90 XP (Fase 1d, 40% a menos) e 25 Runas, sem freio de repetição; o 4º do dia não paga.
        # (Do 2º em diante o herói está no nível 2, ainda na faixa E.)
        assert xp[:3] == [(90, 25)] * 3
        assert xp[3] == (0, 0)
        sheet = store.get_character(uid, pid).sheet
        # Rotina não vira feito da Guilda.
        assert not any(f["id"].startswith("rotina-") or f.get("nome", "").startswith("Rotina")
                       for f in (sheet.get("guilda") or {}).get("feitos") or [])
        depois = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()["missoes"]
        assert all(m["rotinaRestantesHoje"] == 0 for m in depois if m["rotina"])
    app.state.store.close()


async def test_api_cacada_do_quadro_conclui_e_paga(tmp_path, monkeypatch):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, pid = await _heroi(client, "rotina_caca")
        uid = app.state.store.user_by_username("rotina_caca").id
        rid = "rotina-caca-vespera-e-lobo_cinzento"  # Lote 1 do bestiário do SRD
        monkeypatch.setattr(R, "oferta_do_dia", lambda *_a, **_k: [R.ROTINAS[rid]])
        mundo = await _concluir(app, client, h, uid, rid, pid)
        assert mundo["xpGanho"] > 0
