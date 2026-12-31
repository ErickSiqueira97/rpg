"""Cartão 169 (141-A9), item 3: a missão perdida fecha como derrota.

Na jogada da Sol, a aventura derrotada seguia em "Em andamento", com Continuar e a vida cheia. A derrota já
gravava `derrota` e `objetivoStatus = "falhou"` no mundo (app/engine/acao_vida.py), mas a lista de Aventuras
só fechava a `concluida`, o progresso da preparação só pulava `concluida` e `abandonada`, e a morte do perfil
brutal nem gravava o status. Agora o servidor diz na lista se a aventura está `encerrada` e a derrota (ou a
morte) sai como `falhou`; a lista, o progresso e o mapa das campanhas leem esse campo.
"""

import pytest

from app.engine.acao_vida import ensure_defeated
from app.engine.world import objective_status


def test_status_da_derrota_e_da_morte_fecha_como_falhou():
    assert objective_status({"objetivoStatus": "ativa"}) == "ativa"
    assert objective_status({}) == "ativa"
    assert objective_status({"objetivoStatus": "desviada", "derrota": True}) == "falhou"
    # Perfil brutal: a morte só marca `morto` e deixava o status em "ativa".
    assert objective_status({"objetivoStatus": "ativa", "morto": True}) == "falhou"
    # O que já é terminal fica como está.
    assert objective_status({"objetivoStatus": "concluida", "derrota": True}) == "concluida"
    assert objective_status({"objetivoStatus": "abandonada"}) == "abandonada"


async def _conta(http, usuario):
    token = (await http.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    ficha = {"nome": "Sol", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
             "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
    heroi = (await http.post("/api/personagens", headers=headers, json=ficha)).json()["id"]
    return token, headers, heroi


def _gravar(store, user_id, saga_id, world):
    store.save_turn(user_id=user_id, saga_id=saga_id, player_text="Sigo.", narrative="Feito.", world=world, summary="",
                    title="Aventura", route="fake", model="fake", estimated_prompt_tokens=0, estimated_completion_tokens=0,
                    provider_prompt_tokens=None, provider_completion_tokens=None, now=2_000_000_000)


@pytest.mark.asyncio
async def test_aventura_derrotada_sai_de_em_andamento_e_do_progresso(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        token, headers, heroi = await _conta(http, "sol169")
        user_id = store.user_by_token(token).id
        criar = {"personagemId": heroi, "roteiroId": "farol-de-vespera"}
        perdida = (await http.post("/api/sagas", headers=headers, json=criar)).json()["id"]
        world = store.saga_memory(user_id, perdida)["mundo"]
        world["progressoConclusao"] = {"causaDescoberta": True}
        # A 3ª falha contra a morte, pelo caminho do motor: derrota, status "falhou" e a vida de volta.
        world["vida"], world["morte"] = 0, {"sucessos": 0, "falhas": 3, "estavel": False}
        assert ensure_defeated(world)
        assert world["vida"] == world["vidaMax"]  # o herói volta à cidade inteiro: é a regra, não o defeito
        _gravar(store, user_id, perdida, world)

        morta = (await http.post("/api/sagas", headers=headers, json={**criar, "roteiroId": "livro-do-sal"})).json()["id"]
        world = store.saga_memory(user_id, morta)["mundo"]
        world["morto"], world["vida"] = True, 0  # brutal: só `morto`, o status ficou "ativa"
        _gravar(store, user_id, morta, world)

        viva = (await http.post("/api/sagas", headers=headers, json={**criar, "roteiroId": "livro-do-sal"})).json()["id"]
        world = store.saga_memory(user_id, viva)["mundo"]
        _gravar(store, user_id, viva, world)

        lista = {s["id"]: s for s in (await http.get("/api/sagas", headers=headers)).json()}
        assert lista[perdida]["encerrada"] is True and lista[perdida]["objetivoStatus"] == "falhou"
        assert lista[morta]["encerrada"] is True and lista[morta]["objetivoStatus"] == "falhou"
        assert lista[viva]["encerrada"] is False and lista[viva]["objetivoStatus"] == "ativa"

        # A preparação não herda o progresso da corrida perdida: a próxima começa do zero.
        progresso = (await http.get(f"/api/missoes/progresso?personagemId={heroi}", headers=headers)).json()["missoes"]
        assert "farol-de-vespera" not in progresso
        assert progresso["livro-do-sal"]["sagaId"] == viva
    store.close()
