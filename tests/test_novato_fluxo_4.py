"""Fluxo do novato, rodada 4: vida 0/7 e a Poção de Cura que não dava para usar."""

from pathlib import Path

import pytest

STATIC = Path(__file__).resolve().parent.parent / "static"


async def _heroi_com_pocao(http, store, usuario):
    token = (await http.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    sheet = {"nome": "Jin", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
             "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
    heroi = (await http.post("/api/personagens", headers=headers, json=sheet)).json()["id"]
    user_id = store.user_by_token(token).id
    store.mutate_satchel(user_id, heroi, lambda s: (s.update(inventario=[*(s.get("inventario") or []), "Poção de Cura"]) or {"ok": True}))
    return headers, heroi, user_id


def _jogar_turno(store, user_id, saga_id, world):
    store.save_turn(user_id=user_id, saga_id=saga_id, player_text="Sigo.", narrative="Feito.", world=world, summary="",
                    title="Aventura", route="fake", model="fake", estimated_prompt_tokens=0, estimated_completion_tokens=0,
                    provider_prompt_tokens=None, provider_completion_tokens=None, now=2_000_000_000)


def _app(tmp_path):
    from app.config import Settings
    from app.factory import create_app

    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))


# ------------------------------------------------------------------ item 2: o "Usar" da cidade não mente


@pytest.mark.asyncio
async def test_cidade_em_missao_manda_usar_la_e_nao_gasta(tmp_path):
    import httpx

    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers, heroi, user_id = await _heroi_com_pocao(http, store, "emmissao")
        saga_id = (await http.post("/api/sagas", headers=headers, json={"personagemId": heroi})).json()["id"]
        world = store.saga_memory(user_id, saga_id)["mundo"]
        world["vida"] = 0  # caiu na luta, como no reteste
        _jogar_turno(store, user_id, saga_id, world)
        # O cartão mostra a vida da missão em andamento: 0.
        card = next(c for c in (await http.get("/api/personagens", headers=headers)).json() if c["id"] == heroi)
        assert card["vida"] == 0
        r = await http.post(f"/api/personagens/{heroi}/usar", headers=headers, json={"item": "Poção de Cura", "chave": "c1"})
        assert r.status_code == 409
        assert r.json() == {"codigo": "em_missao", "mensagem": "Você está em missão: use a poção dentro da missão.", "sagaId": saga_id}
        cidade = (await http.get(f"/api/personagens/{heroi}/cidade", headers=headers)).json()
        assert sum(l["quantidade"] for l in cidade["mochila"] if l["nome"] == "Poção de Cura") == 1
    store.close()


@pytest.mark.asyncio
async def test_missao_encerrada_volta_a_vida_cheia_no_cartao_e_aviso_e_verdadeiro(tmp_path):
    import httpx

    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers, heroi, user_id = await _heroi_com_pocao(http, store, "encerrada")
        saga_id = (await http.post("/api/sagas", headers=headers, json={"personagemId": heroi})).json()["id"]
        world = store.saga_memory(user_id, saga_id)["mundo"]
        world["vida"] = 2
        world["objetivoStatus"] = "concluida"
        _jogar_turno(store, user_id, saga_id, world)
        card = next(c for c in (await http.get("/api/personagens", headers=headers)).json() if c["id"] == heroi)
        assert card["vida"] == card["vidaMax"]  # a vida volta ao máximo quando a missão termina
        r = await http.post(f"/api/personagens/{heroi}/usar", headers=headers, json={"item": "Poção de Cura", "chave": "c2"})
        assert r.status_code == 400
        assert r.json()["mensagem"] == "A vida já está cheia: a poção ficaria desperdiçada."  # e a tela mostra cheia
        cidade = (await http.get(f"/api/personagens/{heroi}/cidade", headers=headers)).json()
        assert sum(l["quantidade"] for l in cidade["mochila"] if l["nome"] == "Poção de Cura") == 1
    store.close()


def test_aviso_da_cidade_tem_botao_voltar_a_missao():
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'error.data.codigo === "em_missao"' in js and 'texto: "Voltar à missão"' in js
    aviso = (STATIC / "aviso.js").read_text(encoding="utf-8")
    assert "function mostrar(mensagem, tipo, acao)" in aviso
    css = (STATIC / "gravura.css").read_text(encoding="utf-8")
    assert ".aviso-rapido-acao {" in css and "min-height: 2.75rem" in css[css.index(".aviso-rapido-acao {"):]


# ------------------------------------------------------------------ item 3: caído a 0 PV (SRD 5.2)


def test_caido_a_zero_nao_bebe_a_pocao_e_a_mensagem_diz_o_caminho():
    from app.inventory import CAIDO_SEM_ITENS, usar

    world = {"vida": 0, "vidaMax": 7, "inventario": ["Poção de Cura"], "condicoes": ["inconsciente", "caido"],
             "morte": {"sucessos": 0, "falhas": 0, "estavel": False}}
    r = usar(world, "Poção de Cura", "s", "k0")
    assert not r["ok"] and r["linhas"] == [CAIDO_SEM_ITENS]
    assert "3 sucessos" in CAIDO_SEM_ITENS and "1 PV" in CAIDO_SEM_ITENS
    assert world["inventario"] == ["Poção de Cura"] and world["vida"] == 0  # nada gasto
    derrotado = {**world, "derrota": True}
    assert usar(derrotado, "Poção de Cura", "s", "k1")["linhas"] == ["Personagem derrotado não pode usar itens nesta missão."]


@pytest.mark.asyncio
async def test_pocao_na_missao_com_vida_baixa_cura_e_a_zero_recusa(tmp_path):
    import httpx

    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers, heroi, user_id = await _heroi_com_pocao(http, store, "missaobaixa")
        saga_id = (await http.post("/api/sagas", headers=headers, json={"personagemId": heroi})).json()["id"]
        world = store.saga_memory(user_id, saga_id)["mundo"]
        world["vida"] = 0
        world["condicoes"] = ["inconsciente", "caido"]
        store.save_world(user_id, saga_id, world)
        caido = await http.post(f"/api/sagas/{saga_id}/usar", headers=headers, json={"item": "Poção de Cura", "chave": "z0"})
        assert caido.status_code == 400 and "não consegue beber a poção sozinho" in caido.json()["mensagem"]
        assert store.saga_memory(user_id, saga_id)["mundo"]["inventario"].count("Poção de Cura") == 1
        # Levantou (1 PV): agora a poção cura 2d4+2, sem passar do máximo, e some uma vez.
        world = store.saga_memory(user_id, saga_id)["mundo"]
        world["vida"] = 1
        world["condicoes"] = []
        store.save_world(user_id, saga_id, world)
        r = await http.post(f"/api/sagas/{saga_id}/usar", headers=headers, json={"item": "Poção de Cura", "chave": "z1"})
        assert r.status_code == 200, r.text
        depois = store.saga_memory(user_id, saga_id)["mundo"]
        assert min(depois["vidaMax"], 1 + 4) <= depois["vida"] <= min(depois["vidaMax"], 1 + 10)
        assert depois["inventario"].count("Poção de Cura") == 0
    store.close()


def test_missao_esconde_usar_quando_caido_e_explica():
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "usar: caido ? null : (nome) => acaoMissao(\"/usar\", { item: nome })" in js
    assert "avisoUsar: caido ?" in js
    inv = (STATIC / "inventario.js").read_text(encoding="utf-8")
    assert 'html("p", "inv-aviso-usar", dados.avisoUsar)' in inv

