"""Bugs da versão 97: ação repetida, marco sem teste, dica da poção, texto da técnica, vida após a
derrota, boas-vindas no lobby e heróis presos em 0 PV (docs/historico/RELATORIO-AJUSTES.md, "Ajustes de bugs da versão 97")."""

import pytest


def _hero(classe="cacador"):
    from app.engine.sheet import blank_sheet
    from app.story import Character

    attrs = {"forca": 12, "agilidade": 12, "vigor": 12, "percepcao": 10, "intelecto": 10, "essencia": 10}
    return Character("c", "u", "Teste", "Porto", classe, "", attrs, blank_sheet(classe, attrs))


def _guardiao(**extra):
    enemy = {"id": "guardiao_farol", "nome": "Guardião", "vida": 11, "vidaMax": 11, "ca": 12, "ativo": True,
             "zona": "corpo", "ataque": 3, "dado": 6, "danoMod": 1, "final": True}
    enemy.update(extra)
    return enemy


def _caido(**extra):
    world = {"vida": 0, "vidaMax": 12, "condicoes": ["inconsciente", "caido"], "inventario": [], "caiuA0": True,
             "morte": {"sucessos": 0, "falhas": 0, "estavel": False},
             "inimigos": [_guardiao(vida=5)], "objetivoStatus": "ativa"}
    world.update(extra)
    return world


def _agir(world, acao="olho em volta", intent=None, seed="v", character=None):
    from app.engine.resolve import resolve_action

    return resolve_action(character=character or _hero(), world=world, action=acao,
                          intent=intent or {"tipo": "nenhum", "intencao": "nenhum"},
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


ATAQUE = {"tipo": "ataque", "intencao": "atacar", "alvo": "Guardião"}


# ------------------------------------------------------------------ 1) ação repetida não trava


def test_acao_repetida_a_0_pv_ainda_rola_teste_contra_a_morte():
    # A última ação falhou e o herói caiu; repetir o mesmo texto antes devolvia "A situação não mudou".
    world = _caido(ultimaAcao="ataco o guardião", ultimaRolagem={"tipo": "ataque", "resultado": "falha"})
    res = _agir(world, acao="ataco o guardião", intent=ATAQUE)
    assert any(l.startswith("💀 Contra a morte") for l in res["linhas"])
    assert not any("não mudou" in l for l in res["linhas"])
    assert res.get("semRodada") is not True


def test_falha_contra_a_morte_e_mesmo_texto_rola_de_novo():
    world = _caido()
    for i in range(3):
        res = _agir(world, acao="continuo tentando", seed=f"r{i}")
        assert any(l.startswith("💀 Contra a morte") for l in res["linhas"]), res["linhas"]
        world = res["mundo"]
        if world.get("derrota") or int(world.get("vida") or 0) > 0:
            break


def test_tres_sucessos_contra_a_morte_voltam_com_1_pv():
    # Sem inimigo de pé: com ele, no modo único, os golpes no chão impedem de levantar (test_modo_unico.py).
    world = _caido(ultimaAcao="resisto", ultimaRolagem={"resultado": "falha"}, inimigos=[])
    sucessos = 0
    for i in range(200):
        res = _agir(world, acao="resisto", seed=f"s{i}")
        assert any(l.startswith("💀 Contra a morte") for l in res["linhas"])
        if res["rolagem"]["usado"] >= 10 and res["rolagem"]["usado"] != 20:
            sucessos += 1
            world = res["mundo"]
            if sucessos == 3:
                break
        else:
            world = _caido(morte=dict(world["morte"]), ultimaAcao="resisto", ultimaRolagem={"resultado": "falha"}, inimigos=[])
    assert sucessos == 3
    assert world["vida"] == 1
    assert "caido" not in world["condicoes"] and "inconsciente" not in world["condicoes"]
    assert world["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}


def test_acao_repetida_em_combate_inimigo_age():
    world = {"vida": 12, "vidaMax": 12, "inventario": [], "objetivoStatus": "ativa", "zona": "corpo",
             "inimigos": [_guardiao()], "ultimaAcao": "ataco o guardião",
             "ultimaRolagem": {"tipo": "ataque", "resultado": "falha"}}
    res = _agir(world, acao="ataco o guardião", intent=ATAQUE, seed="c1")
    assert not any("não mudou" in l for l in res["linhas"])
    assert res.get("semRodada") is not True
    assert any("Guardião" in l and ("defesa" in l or "perde a ação" in l) for l in res["linhas"]), res["linhas"]


def test_acao_repetida_nao_ataque_em_combate_inimigo_age():
    world = {"vida": 12, "vidaMax": 12, "inventario": [], "objetivoStatus": "ativa", "zona": "corpo",
             "inimigos": [_guardiao()], "ultimaAcao": "procuro uma saída",
             "ultimaRolagem": {"tipo": "teste", "resultado": "falha"}}
    res = _agir(world, acao="procuro uma saída", seed="c2",
                intent={"tipo": "pericia", "pericia": "percepcao", "atributo": "percepcao", "intencao": "teste", "dificuldade": "medio"})
    assert not any("não mudou" in l for l in res["linhas"])
    assert any("Guardião" in l for l in res["linhas"]), res["linhas"]


def test_acao_repetida_fora_de_perigo_sugere_alternativas():
    world = {"vida": 12, "vidaMax": 12, "inventario": [], "objetivoStatus": "ativa", "inimigos": [],
             "ultimaAcao": "arrombo o baú", "ultimaRolagem": {"tipo": "teste", "resultado": "falha", "rotulo": "Atletismo"}}
    res = _agir(world, acao="arrombo o baú")
    assert any("não mudou" in l for l in res["linhas"])
    dica = next(l for l in res["linhas"] if l.startswith("Tente algo diferente"))
    assert dica.count(";") >= 1 and "Atletismo" not in dica  # sem rótulo interno (ajustes de cota, item 2)


# ------------------------------------------------------------------ 2) marco só com progresso real


def _mundo_farol(**extra):
    world = {
        "roteiroId": "farol-de-vespera", "objetivoStatus": "ativa", "vida": 12, "vidaMax": 12, "inventario": [],
        "marcosConclusao": [
            {"id": "causaDescoberta", "rotulo": "Causa do farol descoberta", "tipo": "narrativo"},
            {"id": "guardiaoDerrotado", "rotulo": "Guardião superado", "tipo": "inimigo"},
            {"id": "escolhaFinal", "rotulo": "Destino da caixa decidido", "tipo": "final"},
        ],
        "progressoConclusao": {"causaDescoberta": True, "guardiaoDerrotado": True, "escolhaFinal": False},
        "inimigos": [_guardiao(vida=0, ativo=False)],
    }
    world.update(extra)
    return world


def test_marco_final_nao_completa_com_acao_qualquer_sem_teste():
    from app.story import validate_narrator_patch

    _patch, updates = validate_narrator_patch(
        _mundo_farol(), {"marcos": {"escolhaFinal": "a caixa fica com Maíra"}}, "desligo o mecanismo da lanterna",
        progresso={"testes": [], "inimigoCaiu": False})
    assert "escolhaFinal" not in (updates.get("marcos") or {})


def test_marco_final_nao_completa_no_encerramento_da_ia_sem_progresso():
    from app.story import validate_narrator_patch

    patch, updates = validate_narrator_patch(
        _mundo_farol(), {"objetivoStatus": "concluida", "beat": "a luz se apaga"}, "desligo o mecanismo da lanterna",
        progresso={"testes": [], "inimigoCaiu": False})
    assert "escolhaFinal" not in (updates.get("marcos") or {})
    assert updates.get("encerramentoRecusado") == "concluida"


def test_marco_final_completa_com_decisao_explicita():
    from app.story import validate_narrator_patch

    _patch, updates = validate_narrator_patch(
        _mundo_farol(), {"marcos": {"escolhaFinal": "entregue a Maíra"}}, "Entrego a caixa lacrada para Maíra",
        progresso={"testes": [], "inimigoCaiu": False})
    assert updates["marcos"]["escolhaFinal"]


def test_marco_final_nao_completa_so_com_teste_vencido():
    """Fase 2, item 10: o marco de decisão só credita com a escolha do jogador. Um teste vencido sem escolha não decide
    (antes, "estudo o símbolo com cuidado" com teste vencido fechava "Destino da caixa decidido")."""
    from app.story import validate_narrator_patch

    _patch, updates = validate_narrator_patch(
        _mundo_farol(), {"marcos": {"escolhaFinal": True}}, "estudo o símbolo com cuidado",
        progresso={"testes": [{"tipo": "teste", "resultado": "sucesso", "pericia": "arcanismo"}], "inimigoCaiu": False})
    assert not (updates.get("marcos") or {}).get("escolhaFinal")


def test_decisao_final_explicita_pelo_rotulo_do_marco():
    from app.story import decisao_final_explicita

    livro = {"marcosConclusao": [{"id": "destinoDoLivro", "rotulo": "Destino do livro decidido", "tipo": "final"}]}
    assert decisao_final_explicita(livro, "Queimo o livro-caixa na lareira")
    assert not decisao_final_explicita(livro, "Queimo a carta")
    assert not decisao_final_explicita(livro, "olho o livro")  # sem verbo de decisão


def test_mexer_em_mecanismo_com_faiscas_pede_teste():
    from app.engine.resolve import _force_risky

    nada = {"tipo": "nenhum", "intencao": "nenhum"}
    forced = _force_risky("Desligo o mecanismo da lanterna, que solta faíscas", nada, {})
    assert forced["tipo"] == "pericia" and forced["forcado"]
    # Perigo avisado antes pelo narrador também conta, mesmo sem a palavra no texto do jogador.
    avisado = _force_risky("Desligo o mecanismo da lanterna", nada, {"perigosAvisados": ["faíscas no mecanismo da lanterna"]})
    assert avisado["tipo"] == "pericia"
    # Sem perigo nenhum, continua só narração.
    assert _force_risky("Desligo o mecanismo da lanterna", nada, {})["tipo"] == "nenhum"


def test_mecanismo_com_faiscas_rola_dado_no_motor():
    world = {"vida": 12, "vidaMax": 12, "inventario": [], "objetivoStatus": "ativa", "inimigos": [],
             "perigosAvisados": ["faíscas saltam do mecanismo da lanterna"]}
    res = _agir(world, acao="desligo o mecanismo da lanterna")
    assert res["rolagem"] and res["rolagem"]["tipo"] == "teste"
    assert res["mesa"] is not None


# ------------------------------------------------------------------ 3) poção inicial


def _app(tmp_path):
    from app.config import Settings
    from app.factory import create_app

    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))


FICHA = {"nome": "Jin", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}


async def _conta(http, usuario):
    token = (await http.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})).json()["token"]
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


@pytest.mark.asyncio
async def test_heroi_novo_nasce_com_uma_pocao_de_cura(tmp_path):
    import httpx

    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers = await _conta(http, "pocao_ini")
        previa = (await http.post("/api/personagens/detalhamento", headers=headers, json=FICHA)).json()
        assert previa["kitInicial"]["mochila"].count("Poção de Cura") == 1
        heroi = (await http.post("/api/personagens", headers=headers, json=FICHA)).json()["id"]
        cidade = (await http.get(f"/api/personagens/{heroi}/cidade", headers=headers)).json()
        assert cidade["inventario"].count("Poção de Cura") == 1
        saga = (await http.post("/api/sagas", headers=headers, json={"personagemId": heroi})).json()
        mundo = (await http.get(f"/api/sagas/{saga['id']}", headers=headers)).json()["mundo"]
        assert mundo["inventario"].count("Poção de Cura") == 1  # o tutorial do farol tem o que ensinar
    app.state.store.close()


def test_tutorial_js_versao_nova_no_index():
    from pathlib import Path

    html = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf-8")
    assert "/static/tutorial.js?v=2" in html


# ------------------------------------------------------------------ 4) "contra CA" no ataque de técnica


def _modo(tecnica_id):
    from app.techniques import TECNICAS

    return TECNICAS[tecnica_id].get("modo")


def _tecnicas_com_rolagem():
    from app.techniques import TECNICAS

    return sorted(t for t, d in TECNICAS.items() if d.get("via") and d.get("modo") in ("ataque", "condicao", "area"))


@pytest.mark.parametrize("tecnica_id", _tecnicas_com_rolagem())
def test_linha_da_tecnica_mostra_ca_no_ataque_e_cd_so_na_salvaguarda(monkeypatch, tecnica_id):
    from test_um_natural_psiquico import TECNICA, ficha, forcar_d20, mundo, turno
    from app.techniques import TECNICAS

    forcar_d20(monkeypatch, valor=12)
    via = TECNICAS[tecnica_id]["via"]
    world = mundo(vida=20)
    if (TECNICAS[tecnica_id].get("efeito") or {}).get("lacre"):
        world["inimigos"][0]["vida"] = 10
    intent = {**TECNICA, "circulo": int(TECNICAS[tecnica_id].get("circulo") or 0)}
    from app.techniques import nivel_do_circulo

    # Círculos 4 e 5 (plano de progressão) pedem nível mais alto que o 5.
    nivel = max(5, nivel_do_circulo(ficha(via=via, deck=[tecnica_id], nivel=5), intent["circulo"]) or 5)
    res = turno(f"uso {TECNICAS[tecnica_id]['nome']} no guarda", ficha(via=via, deck=[tecnica_id], nivel=nivel), world, intent=intent)
    linha = next(l for l in res["linhas"] if l.startswith("✨ Técnica"))
    if _modo(tecnica_id) == "ataque":
        assert "contra a defesa " in linha and "CD" not in linha, linha
        assert res["mesa"]["resumo"]["alvo"] == "CA"
    else:
        assert "CD " in linha and "defesa" not in linha and "CA" not in linha, linha
        assert res["mesa"]["resumo"]["alvo"] == "CD"


def test_rancor_ataque_mostra_contra_ca_do_inimigo(monkeypatch):
    from test_um_natural_psiquico import TECNICA, ficha, forcar_d20, mundo, turno
    from app.techniques import TECNICAS

    ataque = next(t for t, d in sorted(TECNICAS.items()) if d.get("via") == "rancor" and d.get("modo") == "ataque")
    forcar_d20(monkeypatch, valor=12)
    world = mundo(vida=20)
    world["inimigos"][0]["ca"] = 12
    res = turno(f"uso {TECNICAS[ataque]['nome']} no guarda", ficha(deck=[ataque], nivel=1), world,
                intent={**TECNICA, "circulo": int(TECNICAS[ataque].get("circulo") or 0)})
    linha = next(l for l in res["linhas"] if l.startswith("✨ Técnica"))
    assert "contra a defesa 12" in linha and "CD 10" not in linha, linha


# ------------------------------------------------------------------ 5) vida cheia depois da Derrota


def test_derrota_grava_vida_cheia_e_tira_caido():
    from app.engine.resolve import apply_death_roll

    world = _caido(morte={"sucessos": 0, "falhas": 2, "estavel": False})
    apply_death_roll(world, 5, "missao", "normal")
    assert world["derrota"] is True and world["objetivoStatus"] == "falhou"
    assert world["vida"] == world["vidaMax"] == 12
    assert "caido" not in world["condicoes"] and "inconsciente" not in world["condicoes"]


def test_ensure_defeated_corrige_derrota_antiga_com_1_pv_mas_morte_fica_a_zero():
    from app.engine.resolve import ensure_defeated

    antiga = {"vida": 1, "vidaMax": 12, "derrota": True, "objetivoStatus": "falhou"}
    assert ensure_defeated(antiga) and antiga["vida"] == 12
    morto = {"vida": 0, "vidaMax": 12, "morto": True}
    assert ensure_defeated(morto) and morto["vida"] == 0 and morto["morto"] is True


@pytest.mark.asyncio
async def test_depois_da_derrota_api_e_tela_mostram_vida_cheia(tmp_path):
    import httpx

    from app.engine.resolve import apply_death_roll

    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers = await _conta(http, "derrota_v97")
        heroi = (await http.post("/api/personagens", headers=headers, json=FICHA)).json()["id"]
        saga_id = (await http.post("/api/sagas", headers=headers, json={"personagemId": heroi})).json()["id"]
        user_id = store.user_by_token(headers["Authorization"][7:]).id
        world = store.saga_memory(user_id, saga_id)["mundo"]
        world.update(vida=0, condicoes=["inconsciente", "caido"], morte={"sucessos": 0, "falhas": 2, "estavel": False})
        apply_death_roll(world, 3, "missao", "normal")  # terceira falha: Derrota
        store.save_turn(user_id=user_id, saga_id=saga_id, player_text="Resisto.", narrative="Tudo escurece.", world=world,
                        summary="", title="Aventura", route="fake", model="fake", estimated_prompt_tokens=0,
                        estimated_completion_tokens=0, provider_prompt_tokens=None, provider_completion_tokens=None,
                        now=2_000_000_000)
        cheia = world["vidaMax"]
        api_saga = (await http.get(f"/api/sagas/{saga_id}", headers=headers)).json()["mundo"]
        lista = next(s for s in (await http.get("/api/sagas", headers=headers)).json() if s["id"] == saga_id)
        card = next(c for c in (await http.get("/api/personagens", headers=headers)).json() if c["id"] == heroi)
        assert api_saga["vida"] == lista["vida"] == card["vida"] == cheia
        # Mandar outra ação na missão encerrada (ou voltar à cidade) não volta a vida para 0 ou 1.
        r = await http.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"texto": "olho em volta"})
        assert r.status_code == 409
        assert store.saga_memory(user_id, saga_id)["mundo"]["vida"] == cheia
    store.close()


# ------------------------------------------------------------------ 6) boas-vindas no lobby


@pytest.mark.asyncio
async def test_boas_vindas_aparece_para_conta_nova_e_some_ao_fechar(tmp_path):
    import httpx

    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers = await _conta(http, "novata_v97")
        assert (await http.get("/api/eu", headers=headers)).json()["boasVindas"] is True
        r = await http.post("/api/eu/preferencias", headers=headers, json={"boasVindasFechadas": True})
        assert r.status_code == 200
        assert (await http.get("/api/eu", headers=headers)).json()["boasVindas"] is False
        ruim = await http.post("/api/eu/preferencias", headers=headers, json={"boasVindasFechadas": False})
        assert ruim.status_code == 400
    app.state.store.close()


@pytest.mark.asyncio
async def test_boas_vindas_some_depois_da_primeira_missao(tmp_path):
    import httpx

    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers = await _conta(http, "jogou_v97")
        heroi = (await http.post("/api/personagens", headers=headers, json=FICHA)).json()["id"]
        saga_id = (await http.post("/api/sagas", headers=headers, json={"personagemId": heroi})).json()["id"]
        # Missão em andamento ainda não é "depois da 1ª missão".
        assert (await http.get("/api/eu", headers=headers)).json()["boasVindas"] is True
        assert (await http.post(f"/api/sagas/{saga_id}/abandonar", headers=headers)).status_code == 200
        assert (await http.get("/api/eu", headers=headers)).json()["boasVindas"] is False
    store.close()


def test_lobby_tem_boas_vindas_com_fechar_e_versoes_novas():
    from pathlib import Path

    raiz = Path(__file__).resolve().parent.parent / "static"
    html = (raiz / "index.html").read_text(encoding="utf-8")
    assert 'id="boas-vindas"' in html and 'id="boas-vindas-fechar"' in html
    assert "Comece pela primeira missão" in html
    import re

    assert int(re.search(r"/static/app\.js\?v=(\d+)", html).group(1)) >= 98  # v98 ou mais nova
    assert int(re.search(r"/static/gravura\.css\?v=(\d+)", html).group(1)) >= 102
    js = (raiz / "app.js").read_text(encoding="utf-8")
    assert "boasVindasFechadas: true" in js and "esconderBoasVindasSeJogou(sagas)" in js


# ------------------------------------------------------------------ 7) heróis presos em 0 PV (missões antigas)

# Estados que ficaram gravados antes das correções (PR #28 e item 1 desta branch).
ESTADOS_ANTIGOS = {
    # caso do Marcos: 3 sucessos (estável) com o Guardião de pé; antes, nada mais acontecia
    "estavel_com_guardiao": {"morte": {"sucessos": 0, "falhas": 0, "estavel": True}},
    # contadores pela metade e a última ação (que falhou) repetida: o bug 1 pulava o teste
    "acao_repetida": {"morte": {"sucessos": 1, "falhas": 1, "estavel": False}, "ultimaAcao": "ataco o guardião",
                      "ultimaRolagem": {"tipo": "ataque", "resultado": "falha"}},
    # ficha de morte velha, sem a chave "estavel"
    "ficha_sem_estavel": {"morte": {"sucessos": 2, "falhas": 0}},
    # estável no antigo modo Implacável: o inimigo ataca o caído e a próxima ação volta a ser teste
    "implacavel": {"dificuldade": "implacavel", "morte": {"sucessos": 0, "falhas": 0, "estavel": True}},
    # cartão 313: estável numa missão solo que guardou a marca da rodada de grupo (ou a vez da mesa): ninguém golpeia
    # o caído e ninguém luta por ele, então ele se levanta com 1 PV (antes: preso para sempre, só o ADM destravava)
    "marca_da_mesa_no_solo": {"rodadaGrupo": 3, "morte": {"sucessos": 0, "falhas": 0, "estavel": True}},
    "vez_da_mesa_no_solo": {"heroiChave": "u1", "morte": {"sucessos": 0, "falhas": 0, "estavel": True}},
}
# Ainda não volta sozinho: estável na mesa com o colega de pé ao lado, que nunca age (a luta é dele para acabar).
PRESO_DE_VERDADE = {"rodadaGrupo": 3, "morte": {"sucessos": 0, "falhas": 0, "estavel": True},
                    "aliadosDaMesa": [{"id": "u2", "nome": "Bia", "perto": True, "dePe": True}]}


@pytest.mark.parametrize("nome", sorted(ESTADOS_ANTIGOS))
def test_preso_antigo_volta_sozinho_com_as_regras_novas(nome):
    from app.destravar import diagnosticar

    diag = diagnosticar(_caido(**ESTADOS_ANTIGOS[nome]))
    assert diag["voltaSozinho"], diag


def test_preso_que_nao_volta_sozinho_e_detectado():
    from app.destravar import diagnosticar

    # Estável na mesa com o colega de pé ao lado que nunca age: os inimigos não recuam nem atacam.
    diag = diagnosticar(_caido(**PRESO_DE_VERDADE))
    assert not diag["voltaSozinho"], diag


async def _presos_no_banco(http, store):
    """Três contas: uma presa que volta sozinha, uma que não volta e uma de pé (não entra)."""
    contas = {}
    for usuario, extra in (("volta", ESTADOS_ANTIGOS["acao_repetida"]),
                           ("trava", PRESO_DE_VERDADE),
                           ("depe", None)):
        headers = await _conta(http, usuario)
        heroi = (await http.post("/api/personagens", headers=headers, json=FICHA)).json()["id"]
        saga_id = (await http.post("/api/sagas", headers=headers, json={"personagemId": heroi})).json()["id"]
        user_id = store.user_by_token(headers["Authorization"][7:]).id
        world = store.saga_memory(user_id, saga_id)["mundo"]
        if extra is not None:
            world.update(vida=0, condicoes=["inconsciente", "caido"], caiuA0=True,
                         inimigos=[_guardiao(vida=5)], **extra)
            world["inventario"] = [*world.get("inventario", []), "Corda"]  # achou na missão
            store.save_world(user_id, saga_id, world)
        contas[usuario] = {"headers": headers, "heroi": heroi, "saga": saga_id, "user": user_id}
    return contas


@pytest.mark.asyncio
async def test_listar_presos_so_le_e_diz_quem_precisa_destravar(tmp_path):
    import hashlib

    import httpx

    from app.destravar import abrir_so_leitura, listar_presos

    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        await _presos_no_banco(http, store)
    banco = tmp_path / "rpg.sqlite"
    store.close()
    antes = hashlib.sha256(banco.read_bytes()).hexdigest()
    conexao = abrir_so_leitura(str(banco))
    presos = {p["usuario"]: p for p in listar_presos(conexao)}
    with pytest.raises(Exception):
        conexao.execute("UPDATE sagas SET title = 'x'")  # só leitura de verdade
    conexao.close()
    assert set(presos) == {"volta", "trava"}
    assert presos["volta"]["voltaSozinho"] is True
    assert presos["trava"]["voltaSozinho"] is False
    assert hashlib.sha256(banco.read_bytes()).hexdigest() == antes  # nada gravado


@pytest.mark.asyncio
async def test_destravar_encerra_so_a_missao_presa_sem_recompensa_e_com_vida_cheia(tmp_path):
    import httpx

    from app.destravar import destravar

    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        contas = await _presos_no_banco(http, store)
        trava = contas["trava"]
        ficha_antes = store.get_character(trava["user"], trava["heroi"]).sheet
        runas_antes = store.wallet_balance("personagem", trava["heroi"], "runas")
        outras = {k: store.saga_memory(v["user"], v["saga"])["mundo"] for k, v in contas.items() if k != "trava"}
        feitos = destravar(store, [trava["saga"]], admin="teste", now=1)
        assert [f["usuario"] for f in feitos] == ["trava"]
        mundo = store.saga_memory(trava["user"], trava["saga"])["mundo"]
        assert mundo["objetivoStatus"] == "abandonada" and mundo["vida"] == mundo["vidaMax"]
        assert "caido" not in mundo["condicoes"] and mundo["morte"] == {"sucessos": 0, "falhas": 0, "estavel": False}
        # Sem recompensa e nada mais da conta muda: ficha (XP) e Runas iguais; a mochila da missão volta.
        assert store.get_character(trava["user"], trava["heroi"]).sheet == ficha_antes
        assert store.wallet_balance("personagem", trava["heroi"], "runas") == runas_antes
        cidade = (await http.get(f"/api/personagens/{trava['heroi']}/cidade", headers=trava["headers"])).json()
        assert "Corda" in cidade["inventario"]
        # As outras missões não foram tocadas; repetir não faz nada.
        for k, v in contas.items():
            if k != "trava":
                assert store.saga_memory(v["user"], v["saga"])["mundo"] == outras[k]
        assert destravar(store, [trava["saga"]], admin="teste", now=2) == []
        assert any(l["acao"] == "destravar_preso_0pv" for l in store.admin_log())
    store.close()
