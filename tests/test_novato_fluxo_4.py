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
    # Herói novo já nasce com 1 Poção de Cura (bugs v97, item 3): garante exatamente uma.
    store.mutate_satchel(user_id, heroi, lambda s: (s.update(inventario=[*(i for i in s.get("inventario") or [] if i != "Poção de Cura"), "Poção de Cura"]) or {"ok": True}))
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
    acao = css.split(".aviso-rapido-acao {", 1)[1].split("}", 1)[0]
    assert "min-height: var(--toque);" in acao
    assert "--toque: 2.75rem;" in (STATIC / "styles.css").read_text(encoding="utf-8")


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


# ------------------------------------------------------------------ item 4: depois da vitória


def _hero():
    from app.engine.sheet import blank_sheet
    from app.story import Character

    attrs = {"forca": 12, "agilidade": 12, "vigor": 12, "percepcao": 10, "intelecto": 10, "essencia": 10}
    return Character("c", "u", "Jin", "Porto", "espadachim", "", attrs, blank_sheet("espadachim", attrs))


def _caido_depois_da_vitoria(**morte):
    return {"vida": 0, "vidaMax": 7, "condicoes": ["inconsciente", "caido"], "inventario": [],
            "morte": {"sucessos": 0, "falhas": 0, "estavel": False, **morte},
            "inimigos": [{"nome": "Guardião", "vida": 0, "vidaMax": 11, "final": True}],
            "progressoConclusao": {"guardiaoDerrotado": True}, "objetivoStatus": "ativa"}


def _agir(world, seed="v"):
    from app.engine.resolve import resolve_action

    return resolve_action(character=_hero(), world=world, action="olho em volta", intent={"tipo": "nenhum", "intencao": "nenhum"},
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


def test_estavel_sem_luta_se_levanta_com_1_pv_e_sai_de_caido():
    res = _agir(_caido_depois_da_vitoria(sucessos=3, estavel=True))
    mundo = res["mundo"]
    assert mundo["vida"] == 1
    assert "inconsciente" not in mundo["condicoes"] and "caido" not in mundo["condicoes"]
    assert mundo["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}
    assert any("se levanta com 1 PV" in linha for linha in res["linhas"])
    # Com 1 PV, a poção já funciona (a ficha não ficou presa).
    from app.inventory import usar

    mundo["inventario"] = ["Poção de Cura"]
    assert usar(mundo, "Poção de Cura", "p", "k")["ok"]


def test_caido_sem_luta_rola_contra_a_morte_e_diz_o_que_falta():
    # Sem estar estável: cada ação é um teste contra a morte (SRD 5.2), com uma linha clara do caminho.
    vistos = set()
    for i in range(40):
        res = _agir(_caido_depois_da_vitoria(sucessos=2), seed=f"m{i}")
        mundo = res["mundo"]
        assert res["linhas"][0].startswith("💀 Contra a morte")
        if mundo["vida"] == 1:  # 20 natural, ou o 3º sucesso: estável e sem luta, levanta na hora
            assert "caido" not in mundo["condicoes"]
            vistos.add("levantou")
        elif mundo.get("derrota"):
            vistos.add("derrota")
        else:
            assert "A luta acabou, mas você segue caído" in res["linhas"][-1]
            vistos.add("caido")
    assert "levantou" in vistos and "caido" in vistos


def test_estavel_com_inimigo_em_pe_nao_levanta_e_o_inimigo_nao_recua():
    # Modo único (decisão do Erick, 20/12): o inimigo não recua mais; quem destrava a cena é o golpe dele no caído.
    from app.engine.resolve import levantar_se_estavel

    world = _caido_depois_da_vitoria(sucessos=3, estavel=True)
    world["inimigos"] = [{"nome": "Guardião", "vida": 5, "vidaMax": 11, "ativo": True}]
    assert levantar_se_estavel(world) == "" and world["vida"] == 0
    assert "recuou" not in world["inimigos"][0] and world["inimigos"][0]["ativo"] is True
