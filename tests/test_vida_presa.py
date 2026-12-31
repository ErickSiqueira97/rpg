"""Herói preso em 0 PV (caso do Marcos): salvaguardas contra a morte, saídas da missão e reset do ADM."""

import pytest


def _hero():
    from app.engine.sheet import blank_sheet
    from app.story import Character

    attrs = {"forca": 12, "agilidade": 12, "vigor": 12, "percepcao": 10, "intelecto": 10, "essencia": 10}
    return Character("c", "u", "Leonardo Kennedy", "Porto", "cacador", "", attrs, blank_sheet("cacador", attrs))


def _caido(**extra):
    world = {"vida": 0, "vidaMax": 12, "condicoes": ["inconsciente", "caido"], "inventario": [], "caiuA0": True,
             "morte": {"sucessos": 0, "falhas": 0, "estavel": False},
             "inimigos": [{"nome": "Guardião", "vida": 5, "vidaMax": 11, "ativo": True, "zona": "corpo"}],
             "objetivoStatus": "ativa"}
    world.update(extra)
    return world


def _agir(world, acao="olho em volta", intent=None, seed="v"):
    from app.engine.resolve import resolve_action

    return resolve_action(character=_hero(), world=world, action=acao, intent=intent or {"tipo": "nenhum", "intencao": "nenhum"},
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


# ------------------------------------------------------------------ item 2: salvaguardas coerentes


def test_tres_sucessos_estabilizam_com_contadores_zerados():
    from app.engine.resolve import apply_death_roll

    world = _caido(morte={"sucessos": 2, "falhas": 1, "estavel": False})
    linha = apply_death_roll(world, 15, "missao", "normal")
    assert "estável" in linha
    assert world["morte"] == {"sucessos": 0, "falhas": 0, "estavel": True}


def test_caso_marcos_estavel_com_inimigo_de_pe_nao_fica_preso():
    # Antes: estável + Guardião de pé = sem teste, inimigo parado, herói "agindo" a 0 PV para sempre.
    # Modo único (20/12): o Guardião não recua mais; golpeia o caído, e a missão segue até levantar ou perder.
    world = _caido(morte={"sucessos": 0, "falhas": 0, "estavel": True})
    for i in range(40):
        res = _agir(world, seed=f"m{i}")
        world = res["mundo"]
        assert "recuou" not in world["inimigos"][0]
        if world["vida"] > 0:
            break
    assert world["vida"] > 0 and i < 10
    assert "inconsciente" not in world["condicoes"] and "caido" not in world["condicoes"]
    assert world["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}


def test_terceiro_sucesso_em_luta_nao_levanta_com_inimigo_de_pe():
    for i in range(80):
        res = _agir(_caido(morte={"sucessos": 2, "falhas": 0, "estavel": False}), seed=f"t{i}")
        if 10 <= res["rolagem"]["usado"] < 20:
            assert res["mundo"]["vida"] == 0 and "caido" in res["mundo"]["condicoes"]
            assert res["mundo"]["morte"] == {"sucessos": 0, "falhas": 2, "estavel": False}
            return
    pytest.fail("nenhum sucesso em 80 rolagens")


def test_heroi_a_0_pv_nunca_age_sem_teste():
    # Caído e não estável: toda ação vira teste contra a morte, com o caminho dito na tela.
    res = _agir(_caido(), acao="ataco o guardião", intent={"tipo": "ataque", "intencao": "atacar", "alvo": "Guardião"})
    assert any(l.startswith("💀 Contra a morte") for l in res["linhas"])
    assert res["mundo"]["inimigos"][0]["vida"] == 5


def test_inimigo_que_recuou_volta_se_o_heroi_for_atras():
    # "recuou" ainda existe: a fuga do herói (combate_vivo) e as missões salvas antes do modo único.
    world = _caido(vida=1, condicoes=[])
    world["inimigos"][0].update(ativo=False, recuou=True)
    res = _agir(world, acao="ataco o guardião", intent={"tipo": "ataque", "intencao": "atacar", "alvo": "Guardião"}, seed="x")
    assert "recuou" not in res["mundo"]["inimigos"][0]


def test_nova_queda_depois_de_curado_abre_nova_rodada():
    # Caso "caí de novo e não pediu teste": a cura levantou o herói sem zerar o "estável" antigo.
    from app.engine.resolve import _apply_damage

    world = _caido(morte={"sucessos": 0, "falhas": 0, "estavel": True})
    world["vida"] = 6  # curado por técnica: a ficha de morte antiga ficou para trás
    _apply_damage(world, 20, mode="missao", profile="normal", crit=False)
    assert world["vida"] == 0
    assert world["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}
    res = _agir(world)
    assert any(l.startswith("💀 Contra a morte") for l in res["linhas"])


def test_cura_a_0_pv_limpa_caido_e_ficha_de_morte():
    world = _caido(morte={"sucessos": 1, "falhas": 2, "estavel": False}, inimigos=[])
    world["vida"] = 4
    mundo = _agir(world)["mundo"]
    assert mundo["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}
    assert "inconsciente" not in mundo["condicoes"] and "caido" not in mundo["condicoes"]
    assert "caiuA0" not in mundo


def test_dano_em_quem_esta_estavel_tira_a_estabilidade():
    from app.engine.resolve import _apply_damage

    world = _caido(morte={"sucessos": 0, "falhas": 0, "estavel": True})
    _apply_damage(world, 3, mode="missao", profile="normal", crit=False)
    assert world["morte"] == {"sucessos": 0, "falhas": 1, "estavel": False}


def test_tela_sempre_mostra_a_proxima_acao_do_caido():
    from app.engine.npcs import mundo_publico

    aviso = mundo_publico(_caido(morte={"sucessos": 1, "falhas": 2, "estavel": False}))["avisoCaido"]
    assert "sucessos 1/3" in aviso and "falhas 2/3" in aviso and "teste contra a morte" in aviso and "Abandonar" in aviso
    assert "seguem atacando você no chão" in aviso
    estavel = {"sucessos": 0, "falhas": 0, "estavel": True}
    assert "se levanta com 1 PV" in mundo_publico(_caido(morte=estavel, inimigos=[]))["avisoCaido"]
    assert "seguem atacando você no chão" in mundo_publico(_caido(morte=estavel))["avisoCaido"]
    assert mundo_publico({**_caido(), "vida": 3})["avisoCaido"] == ""
    assert mundo_publico({**_caido(), "derrota": True})["avisoCaido"] == ""


def test_aviso_do_caido_fica_acima_do_campo_de_acao():
    from pathlib import Path

    static = Path(__file__).resolve().parent.parent / "static"
    # Cartão 375: a marcação da missão nasce do componente único (static/missao-tela.js).
    tela = (static / "missao-tela.js").read_text(encoding="utf-8")
    assert tela.index('id: id("aviso-caido")') < tela.index('el("label", { htmlFor: id("texto"), className: "visually-hidden", textContent: "Sua ação" })')
    assert 'id: id("aviso-caido-abandonar")' in tela
    # O texto é o do motor (mundo.avisoCaido), desenhado pelo componente nos dois modos.
    assert 'avisoCaido: !encerrada && mundo && mundo.avisoCaido ? String(mundo.avisoCaido) : "",' in tela


# ------------------------------------------------------------------ item 1: vida cheia em toda saída


def _app(tmp_path, **extra):
    from app.config import Settings
    from app.factory import create_app

    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off", **extra))


async def _conta(http, store, usuario, nome="Leonardo Kennedy"):
    token = (await http.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    ficha = {"nome": nome, "origem": "Porto", "arquetipo": "Errante", "conceito": "",
             "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
    heroi = (await http.post("/api/personagens", headers=headers, json=ficha)).json()["id"]
    return headers, heroi, store.user_by_token(token).id


def _gravar(store, user_id, saga_id, world):
    store.save_turn(user_id=user_id, saga_id=saga_id, player_text="Sigo.", narrative="Feito.", world=world, summary="",
                    title="Aventura", route="fake", model="fake", estimated_prompt_tokens=0, estimated_completion_tokens=0,
                    provider_prompt_tokens=None, provider_completion_tokens=None, now=2_000_000_000)


async def _preso(http, store, headers, heroi, user_id):
    """Missão em andamento com o herói como o Marcos: 0 PV, estável, Guardião de pé."""
    saga_id = (await http.post("/api/sagas", headers=headers, json={"personagemId": heroi})).json()["id"]
    world = store.saga_memory(user_id, saga_id)["mundo"]
    world.update(vida=0, condicoes=["inconsciente", "caido"], morte={"sucessos": 0, "falhas": 0, "estavel": True},
                 inimigos=[{"nome": "Guardião", "vida": 5, "vidaMax": 11, "ativo": True}])
    _gravar(store, user_id, saga_id, world)
    return saga_id, int(world["vidaMax"])


async def _cartao(http, headers, heroi):
    return next(c for c in (await http.get("/api/personagens", headers=headers)).json() if c["id"] == heroi)


@pytest.mark.asyncio
async def test_abandonar_a_0_pv_volta_com_vida_cheia(tmp_path):
    import httpx

    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers, heroi, user_id = await _conta(http, store, "marcos")
        saga_id, vida_max = await _preso(http, store, headers, heroi, user_id)
        assert (await _cartao(http, headers, heroi))["vida"] == 0  # pausada: o cartão mostra a missão
        r = await http.post(f"/api/sagas/{saga_id}/abandonar", headers=headers, json={})
        assert r.status_code == 200
        mundo = r.json()["mundo"]
        assert mundo["vida"] == vida_max and mundo["objetivoStatus"] == "abandonada"
        assert "caido" not in mundo["condicoes"] and "inconsciente" not in mundo["condicoes"]
        assert mundo["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}
        assert "sem recompensa" in r.json()["linhas"][0]
        card = await _cartao(http, headers, heroi)
        assert card["vida"] == card["vidaMax"] == vida_max
        salvo = store.saga_memory(user_id, saga_id)["mundo"]
        assert salvo["vida"] == vida_max and not salvo.get("xpPago")
    store.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("fim", [{"objetivoStatus": "falhou", "derrota": True},
                                 {"objetivoStatus": "concluida"},
                                 {"objetivoStatus": "falhou", "morto": True}])
async def test_toda_missao_encerrada_devolve_a_vida_cheia_na_cidade(tmp_path, fim):
    import httpx

    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers, heroi, user_id = await _conta(http, store, "fim")
        saga_id, vida_max = await _preso(http, store, headers, heroi, user_id)
        world = store.saga_memory(user_id, saga_id)["mundo"]
        world.update(fim)
        _gravar(store, user_id, saga_id, world)
        card = await _cartao(http, headers, heroi)
        assert card["vida"] == card["vidaMax"] == vida_max
        # A próxima missão começa cheia, sem Caído nem ficha de morte.
        nova = (await http.post("/api/sagas", headers=headers, json={"personagemId": heroi})).json()["id"]
        mundo = store.saga_memory(user_id, nova)["mundo"]
        assert mundo["vida"] == vida_max and mundo["condicoes"] == [] and mundo["morte"]["estavel"] is False
    store.close()


def test_personagem_ja_preso_destrava_na_proxima_acao():
    # Conta presa antes da correção, sem inimigo de pé: a próxima ação na missão levanta o herói.
    res = _agir(_caido(morte={"sucessos": 3, "falhas": 0, "estavel": True}, inimigos=[]))
    assert res["mundo"]["vida"] == 1 and res["mundo"]["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}
    # Com inimigo de pé (modo único) também não trava: ele golpeia o caído.
    res = _agir(_caido(morte={"sucessos": 3, "falhas": 0, "estavel": True}))
    assert res["mundo"]["morte"]["falhas"] == 2 and not res["mundo"]["morte"]["estavel"]


# ------------------------------------------------------------------ item 3: Abandonar missão


def test_abandonar_visivel_a_0_pv_e_pede_confirmacao():
    from pathlib import Path

    js = (Path(__file__).resolve().parent.parent / "static" / "app.js").read_text(encoding="utf-8")
    # Só some com a missão encerrada (ou fora da tela de jogo): caído a 0 PV, continua à mão.
    assert 'document.querySelector("#abandonar").hidden = encerrada || jogoEl.hidden;' in js
    bloco = js[js.index('document.querySelector("#abandonar").addEventListener'):]
    assert bloco.index("rpgConfirmar") < bloco.index("/abandonar")
    assert "sem recompensa" in bloco and "vida cheia" in bloco
    # O atalho do aviso de caído aciona o mesmo botão (mesma confirmação): o componente chama eventos.abandonar e o
    # solo liga ao #abandonar (cartão 375).
    assert 'abandonar: () => document.querySelector("#abandonar").click(),' in js
    tela = (Path(__file__).resolve().parent.parent / "static" / "missao-tela.js").read_text(encoding="utf-8")
    assert 'raiz.querySelector(".aviso-caido button").addEventListener("click", () => ev("abandonar"));' in tela


@pytest.mark.asyncio
async def test_abandonar_missao_ja_encerrada_recusa(tmp_path):
    import httpx

    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers, heroi, user_id = await _conta(http, store, "duasvezes")
        saga_id, _vida_max = await _preso(http, store, headers, heroi, user_id)
        assert (await http.post(f"/api/sagas/{saga_id}/abandonar", headers=headers, json={})).status_code == 200
        assert (await http.post(f"/api/sagas/{saga_id}/abandonar", headers=headers, json={})).status_code == 400
    store.close()


def test_tres_falhas_na_missao_viram_derrota_e_a_tela_oferece_recomecar():
    from pathlib import Path

    from app.engine.resolve import apply_death_roll

    world = _caido(morte={"sucessos": 2, "falhas": 2, "estavel": False})
    apply_death_roll(world, 5, "missao", "normal")
    assert world["derrota"] is True and world["objetivoStatus"] == "falhou"
    static = Path(__file__).resolve().parent.parent / "static"
    assert 'id: id("fim-recomecar")' in (static / "missao-tela.js").read_text(encoding="utf-8")
    # Cartão 375: o fim sai do componente (fimDaMissao): derrota recomeça; herói morto ou missão concluída, não.
    tela = (static / "missao-tela.js").read_text(encoding="utf-8")
    assert 'recomecar: !(mundo && mundo.morto) && status !== "concluida",' in tela
    assert 'parte(raiz, "mt-fim-acoes").querySelector("button").hidden = !f.recomecar;' in tela
    js = (static / "app.js").read_text(encoding="utf-8")
    assert "criarMissao(fichaAtual.id, String(mundoAtual.roteiroId" in js


@pytest.mark.asyncio
async def test_recomecar_depois_da_derrota_abre_a_mesma_missao_cheia(tmp_path):
    import httpx

    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers, heroi, user_id = await _conta(http, store, "recomeca")
        saga_id, vida_max = await _preso(http, store, headers, heroi, user_id)
        world = store.saga_memory(user_id, saga_id)["mundo"]
        world.update(objetivoStatus="falhou", derrota=True)
        _gravar(store, user_id, saga_id, world)
        r = await http.post("/api/sagas", headers=headers, json={"personagemId": heroi, "roteiroId": world.get("roteiroId") or ""})
        assert r.status_code == 200
        nova = store.saga_memory(user_id, r.json()["id"])["mundo"]
        assert nova.get("roteiroId") == world.get("roteiroId")
        assert nova["vida"] == vida_max and nova["objetivoStatus"] == "ativa"
    store.close()


# ------------------------------------------------------------------ item 4: Resetar vida no painel ADM


@pytest.mark.asyncio
async def test_jogador_comum_e_sem_login_nao_resetam_vida(tmp_path):
    import httpx

    app = _app(tmp_path, admin_usuarios=("erick",))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers, heroi, user_id = await _conta(http, store, "marcos")
        saga_id, _vida_max = await _preso(http, store, headers, heroi, user_id)
        for caminho in ("/api/admin/contas/marcos/resetar-vida", "/api/admin/resetar-vida-presos"):
            http.cookies.clear()  # sem login: o cookie HttpOnly da sessão também sai
            assert (await http.post(caminho, json={})).status_code == 401
            assert (await http.post(caminho, headers=headers, json={})).status_code == 403
        assert store.saga_memory(user_id, saga_id)["mundo"]["vida"] == 0  # nada mudou
        assert store.admin_log() == []
    store.close()


@pytest.mark.asyncio
async def test_admin_reseta_a_vida_e_so_a_vida(tmp_path):
    import httpx

    app = _app(tmp_path, admin_usuarios=("erick",))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers, heroi, user_id = await _conta(http, store, "marcos")
        admin_headers, _h, _u = await _conta(http, store, "erick", nome="Erick")
        saga_id, vida_max = await _preso(http, store, headers, heroi, user_id)
        antes = store.saga_memory(user_id, saga_id)["mundo"]
        ficha_antes = store.get_character(user_id, heroi)
        contas = (await http.get("/api/admin/contas", headers=admin_headers)).json()
        marcos = next(c for c in contas["contas"] if c["usuario"] == "marcos")
        assert marcos["emMissao"] == [{"personagem": "Leonardo Kennedy", "vida": 0, "vidaMax": vida_max}]
        assert contas["contadores"]["presos"] == 1

        r = await http.post("/api/admin/contas/marcos/resetar-vida", headers=admin_headers, json={"personagem": "Leonardo Kennedy"})
        assert r.status_code == 200
        assert r.json()["linhas"] == [f"Leonardo Kennedy: 0/{vida_max} -> {vida_max}/{vida_max}"]
        depois = store.saga_memory(user_id, saga_id)["mundo"]
        assert depois["vida"] == vida_max
        assert "caido" not in depois["condicoes"] and "inconsciente" not in depois["condicoes"]
        assert depois["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}
        # Nada mais muda: missão, inimigos, itens, runas, ficha (nível, XP) e senha.
        for chave in ("objetivoStatus", "inimigos", "inventario", "runas", "equipados", "progressoConclusao"):
            assert depois.get(chave) == antes.get(chave), chave
        ficha = store.get_character(user_id, heroi)
        assert ficha.sheet == ficha_antes.sheet and ficha.satchel == ficha_antes.satchel
        assert (await http.post("/api/entrar", json={"usuario": "marcos", "senha": "segredo"})).status_code == 200
        # Registrado: quem, quando, em quem.
        registro = store.admin_log()
        assert len(registro) == 1 and registro[0]["admin"] == "erick" and registro[0]["usuario"] == "marcos"
        assert registro[0]["personagem"] == "Leonardo Kennedy" and registro[0]["quando"] > 0
        assert (await _cartao(http, headers, heroi))["vida"] == vida_max
    store.close()


@pytest.mark.asyncio
async def test_resetar_todos_so_pega_quem_esta_preso_em_0_pv(tmp_path):
    import httpx

    app = _app(tmp_path, admin_usuarios=("erick",))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        admin_headers, _h, _u = await _conta(http, store, "erick", nome="Erick")
        h1, p1, u1 = await _conta(http, store, "marcos")
        s1, vida1 = await _preso(http, store, h1, p1, u1)
        h2, p2, u2 = await _conta(http, store, "ferido", nome="Ana")
        s2 = (await http.post("/api/sagas", headers=h2, json={"personagemId": p2})).json()["id"]
        w2 = store.saga_memory(u2, s2)["mundo"]
        w2["vida"] = 2  # ferido, mas de pé: não é preso
        _gravar(store, u2, s2, w2)
        r = await http.post("/api/admin/resetar-vida-presos", headers=admin_headers, json={})
        assert r.status_code == 200 and r.json()["linhas"] == [f"Leonardo Kennedy: 0/{vida1} -> {vida1}/{vida1}"]
        assert store.saga_memory(u1, s1)["mundo"]["vida"] == vida1
        assert store.saga_memory(u2, s2)["mundo"]["vida"] == 2
        r = await http.post("/api/admin/resetar-vida-presos", headers=admin_headers, json={})
        assert r.json()["linhas"] == ["Nenhum herói preso em 0 PV."]
    store.close()


def test_painel_tem_botoes_com_confirmacao():
    from pathlib import Path

    static = Path(__file__).resolve().parent.parent / "static"
    html = (static / "admin.html").read_text(encoding="utf-8")
    assert 'id="resetar-presos"' in html and 'id="confirmar-reset"' in html
    js = (static / "admin.js").read_text(encoding="utf-8")
    assert js.count("confirmarReset(") >= 3  # definição + conta + todos
    assert "/resetar-vida" in js and "/api/admin/resetar-vida-presos" in js


# ------------------------------------------------------------------ extra: regra única (era a dificuldade Implacável)
# Modo único (20/12): o que era do Implacável vale sempre; o parâmetro de dificuldade saiu da missão.


def test_regra_unica_inimigos_atacam_o_caido_e_nao_recuam():
    world = _caido(morte={"sucessos": 0, "falhas": 0, "estavel": True})
    res = _agir(world)
    mundo = res["mundo"]
    assert "recuou" not in mundo["inimigos"][0]
    assert any("Guardião ataca você caído" in linha for linha in res["linhas"])
    assert not any("Implacável" in linha for linha in res["linhas"])
    # Perdeu a estabilidade com 2 falhas (crítico de perto); a próxima ação volta a ser teste.
    assert mundo["morte"] == {"sucessos": 0, "falhas": 2, "estavel": False}


def test_regra_unica_cair_costuma_virar_derrota():
    world = _caido()
    for i in range(6):
        res = _agir(world, seed=f"i{i}")
        world = res["mundo"]
        if world.get("derrota") or world["vida"] > 0:
            break
    assert world.get("derrota") or world["vida"] > 0  # nunca fica preso: derrota ou 20 natural


def test_xp_da_missao_sem_bonus_de_dificuldade():
    # O +50% do Implacável saiu junto com o seletor; o valor base é conferido em test_modo_unico.
    from app.engine import resolve

    assert not hasattr(resolve, "xp_da_missao") and not hasattr(resolve, "XP_IMPLACAVEL")


@pytest.mark.asyncio
async def test_missao_nasce_sem_dificuldade_mesmo_se_pedida(tmp_path):
    import httpx

    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers, heroi, user_id = await _conta(http, store, "dif")
        for pedida in ("implacavel", "normal", "inventada", None):
            corpo = {"personagemId": heroi, **({"dificuldade": pedida} if pedida else {})}
            saga_id = (await http.post("/api/sagas", headers=headers, json=corpo)).json()["id"]
            assert "dificuldade" not in store.saga_memory(user_id, saga_id)["mundo"]
            await http.post(f"/api/sagas/{saga_id}/abandonar", headers=headers, json={})
    store.close()


def test_recomecar_repete_a_missao_sem_dificuldade():
    """Aventuras por rank (20/12): a escolha de dificuldade saiu da tela. Modo único (20/12): o "Recomeçar" do fim da
    missão repete a mesma missão, sem mandar dificuldade; um mundo antigo com o campo joga igual ao novo."""
    from pathlib import Path

    static = Path(__file__).resolve().parent.parent / "static"
    assert "prep-dificuldade" not in (static / "index.html").read_text(encoding="utf-8")
    js = (static / "app.js").read_text(encoding="utf-8")
    assert "async function criarMissao(personagemId, roteiroId) {" in js
    assert "body.dificuldade" not in js and "mundoAtual.dificuldade" not in js
    assert 'await criarMissao(fichaAtual.id, String(mundoAtual.roteiroId || ""));' in js
