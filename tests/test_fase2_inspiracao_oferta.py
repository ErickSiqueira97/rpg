"""Fase 2, Prompt 1: a Inspiração Heroica oferecida pelo motor e rerrolada de verdade (solo, grupo e duelo).

Playtests de 15/12 a 19/12: depois de um 1 natural ou de uma salvaguarda falhada, nenhuma oferta; a rerrolagem
gastava o turno; o bônus somado não batia com o exibido ("Forjado: +1"). Aqui: o motor oferece "Usar Inspiração?" no
fim da resolução que falhou; aceitar rerrola e mostra "antigo → novo (+Δ)" com o total igual ao d20 novo mais o mesmo
bônus; recusar guarda a Inspiração; nenhum dos dois abre rodada nem gasta turno; sem Inspiração, nada muda.
"""
import json
import re
import sys

import pytest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from test_bug05_tecnicas import _kong, _mundo  # noqa: E402

from app.engine import oferta_inspiracao as oferta  # noqa: E402
from app.engine.acao_testes import pode_rerrolar  # noqa: E402
from app.engine.resolve import _resolver, resolve_action  # noqa: E402

LOBO = {"id": "lobo", "nome": "Lobo Cinzento", "vida": 40, "vidaMax": 40, "ca": 12, "ataque": 4, "dado": 6, "danoMod": 2,
        "zona": "corpo", "salvaguarda": -20, "ativo": True}
SOPRO = {"nome": "Sopro de Cinza", "salvaguarda": "agilidade", "cd": 17, "dano": [2, 6], "condicao": "caido", "rodadas": 2}
ATAQUE = {"tipo": "ataque", "intencao": "atacar", "alvo": "Lobo Cinzento"}
TESTE = {"tipo": "pericia", "intencao": "investigar", "teste": {"pericia": "investigacao", "cd": 15}}
SALVA = {"tipo": "salvaguarda", "intencao": "resistir", "teste": {"atributo": "agilidade", "cd": 18}}


def _heroi(inspiracao=True, **sheet):
    kong = _kong()
    kong.sheet["inspiracao"] = inspiracao
    kong.sheet.update(sheet)
    return kong


def _agir(heroi, mundo, texto, intent=None, seed="s", resolver=resolve_action):
    return resolver(character=heroi, world=json.loads(json.dumps(mundo)), action=texto, intent=intent or {"tipo": "nenhum"},
                    seed=seed, mode="missao", profile="normal", abertura=False, now=0)


def _primeira(heroi_fn, mundo, texto, intent, cond, seeds=600):
    """O primeiro turno (por semente) em que `cond(res)` vale: deixa o teste independente da semente exata."""
    for i in range(seeds):
        res = _agir(heroi_fn(), mundo, texto, intent, seed=f"insp-{i}")
        if cond(res):
            return res
    raise AssertionError("nenhuma semente produziu o cenário")


def _natural(res):
    roll = res.get("rolagem") or {}
    return int(((roll.get("golpes") or [roll])[0]).get("usado") or 0)


def _texto(res):
    return "\n".join(res["linhas"])


def _seguinte(res, heroi, texto, cond=lambda r: True, seeds=200):
    for i in range(seeds):
        nova = _agir(heroi(), res["mundo"], texto, seed=f"resp-{i}")
        if cond(nova):
            return nova
    raise AssertionError("nenhuma semente produziu a resposta")


def _ataque_com_1_natural(heroi_fn=_heroi):
    return _primeira(heroi_fn, _mundo(inimigos=[dict(LOBO)]), "Ataco o Lobo Cinzento com os punhos.", ATAQUE,
                     lambda r: _natural(r) == 1)


# ------------------------------------------------------------------ ataque com 1 natural
def test_ataque_com_1_natural_e_inspiracao_oferece_a_escolha():
    res = _ataque_com_1_natural()
    assert "✨ Usar Inspiração? Ataque: o d20 deu 1 e falhou." in _texto(res)
    assert res["linhas"][-1].startswith("✨ Usar Inspiração?")  # a pergunta fecha a resolução
    botoes = res["mundo"]["ofertaInspiracao"]["botoes"]
    assert [b["rotulo"] for b in botoes] == ["Rerrolar com Inspiração", "Manter o resultado"]
    assert res["sheet"]["inspiracao"] is True  # oferecer não gasta nada


def test_aceitar_rerrola_mostra_antigo_novo_e_o_bonus_exibido_e_o_somado():
    falha = _ataque_com_1_natural()
    mod = int(falha["rolagem"]["mod"])
    res = _seguinte(falha, _heroi, "Uso minha inspiração.", lambda r: r["rolagem"]["resultado"] == "sucesso")
    novo = res["rolagem"]["usado"]
    assert res["linhas"][0] == f"✨ Inspiração Heroica: d20 1 → {novo} ({novo - 1:+d})"
    # bônus exibido = bônus somado: o total é o d20 novo mais o mesmo bônus do golpe original
    assert res["rolagem"]["total"] == novo + mod and res["rolagem"]["mod"] == mod
    assert res["rolagem"]["inspiracao"] == {"antes": 1, "depois": novo} and res["rolagem"]["dano"] > 0
    assert res["mundo"]["inimigos"][0]["vida"] < falha["mundo"]["inimigos"][0]["vida"]  # o resultado mudou na mesa
    assert res["sheet"]["inspiracao"] is False and "ofertaInspiracao" not in res["mundo"]
    assert res["mesa"]  # a mesa de dados anima o d20 novo


def test_rerrolagem_do_ataque_nao_soma_o_forjado_acumulado_na_falha():
    """Bug de 18/12 ("Forjado: +1"): o golpe rerrolado recalculava o bônus depois da falha."""
    def forjado():
        return _heroi(traco="forjado_na_luta")

    falha = _primeira(forjado, _mundo(inimigos=[dict(LOBO)]), "Ataco o Lobo Cinzento com os punhos.", ATAQUE,
                      lambda r: _natural(r) == 1)
    assert falha["mundo"].get("forjadoAcumulo") == 1  # a falha acumulou +1 para o PRÓXIMO ataque
    res = _seguinte(falha, forjado, "Uso minha inspiração.")
    assert res["rolagem"]["mod"] == falha["rolagem"]["mod"]
    assert res["rolagem"]["total"] == res["rolagem"]["usado"] + falha["rolagem"]["mod"]
    assert "forjado" not in _texto(res)


# ------------------------------------------------------------------ teste e salvaguarda
def test_teste_de_pericia_falho_oferece_e_aceitar_rerrola_com_o_mesmo_modificador():
    falha = _primeira(_heroi, _mundo(), "Procuro pistas na estante com atenção.", TESTE,
                      lambda r: (r.get("rolagem") or {}).get("resultado") == "falha")
    assert "✨ Usar Inspiração?" in _texto(falha)
    antes, mod = falha["rolagem"]["usado"], falha["rolagem"]["total"] - falha["rolagem"]["usado"]
    res = _seguinte(falha, _heroi, "Uso minha inspiração.")
    novo = res["rolagem"]["usado"]
    assert f"d20 {antes} → {novo} ({novo - antes:+d}) → {novo + mod} vs CD" in res["linhas"][0]
    assert res["rolagem"]["total"] == novo + mod


def test_salvaguarda_pedida_que_falha_oferece_e_rerrola():
    falha = _primeira(_heroi, _mundo(), "Resisto ao veneno com todas as forças.", SALVA,
                      lambda r: (r.get("rolagem") or {}).get("resultado") == "falha")
    assert "✨ Usar Inspiração?" in _texto(falha)
    res = _seguinte(falha, _heroi, "Uso minha inspiração.")
    assert res["rolagem"]["inspiracao"]["antes"] == falha["rolagem"]["usado"] and res["sheet"]["inspiracao"] is False


def _sopro_falhado():
    lobo = {**LOBO, "especial": dict(SOPRO)}
    return _primeira(_heroi, _mundo(inimigos=[lobo]), "Ataco o Lobo Cinzento com os punhos.", ATAQUE,
                     lambda r: "Sopro de Cinza" in _texto(r) and "— falha" in _texto(r) and r["mundo"].get("vida", 0) > 0)


def test_salvaguarda_imposta_pelo_inimigo_que_falha_oferece_e_aceitar_desfaz_a_falha():
    falha = _sopro_falhado()
    assert "✨ Usar Inspiração? Resistência de Agilidade" in _texto(falha)
    assert "caido" in falha["mundo"]["condicoes"]
    res = _seguinte(falha, _heroi, "Uso minha inspiração.", lambda r: r["rolagem"]["resultado"] == "sucesso")
    assert res["linhas"][0].startswith("✨ Inspiração Heroica: d20 ") and "— você resiste" in res["linhas"][0]
    assert "caido" not in res["mundo"]["condicoes"]
    assert res["mundo"]["vida"] >= falha["mundo"]["vida"]
    assert res.get("semRodada") and not any("Lobo Cinzento ataca" in x for x in res["linhas"])


# ------------------------------------------------------------------ sem Inspiração: nada muda
def test_sem_inspiracao_nenhuma_oferta_e_fluxo_identico():
    mundo = _mundo(inimigos=[dict(LOBO)])
    for i in range(40):
        seed = f"igual-{i}"
        novo = _agir(_heroi(inspiracao=False), mundo, "Ataco o Lobo Cinzento com os punhos.", ATAQUE, seed=seed)
        antigo = _agir(_heroi(inspiracao=False), mundo, "Ataco o Lobo Cinzento com os punhos.", ATAQUE, seed=seed,
                       resolver=_resolver)
        assert "ofertaInspiracao" not in novo and "ofertaInspiracao" not in novo["mundo"]
        assert novo["linhas"] == antigo["linhas"] and novo["mundo"] == antigo["mundo"]
        assert "Usar Inspiração" not in _texto(novo)


def test_sucesso_nao_oferece():
    res = _primeira(_heroi, _mundo(inimigos=[dict(LOBO)]), "Ataco o Lobo Cinzento com os punhos.", ATAQUE,
                    lambda r: (r.get("rolagem") or {}).get("resultado") == "sucesso")
    assert "ofertaInspiracao" not in res["mundo"]


# ------------------------------------------------------------------ não consome turno nem ação
def test_aceitar_e_recusar_nao_consomem_turno_nem_acao():
    falha = _ataque_com_1_natural()
    turno_antes = falha["mundo"].get("turno")
    condicoes_antes = falha["mundo"].get("condicaoRodadas")
    for texto in ("Uso minha inspiração.", "Mantenho o resultado e guardo a inspiração."):
        res = _agir(_heroi(), falha["mundo"], texto, seed="resp")
        assert res.get("semRodada") and res.get("repetida") and res.get("inspiracaoResposta")
        assert res["mundo"].get("turno") == turno_antes  # ação, bônus e reação do turno intactos
        assert res["mundo"].get("condicaoRodadas") == condicoes_antes  # a rodada não passou
        assert not any("ataca:" in linha for linha in res["linhas"])  # inimigo nenhum agiu


def test_contador_de_turnos_da_missao_e_turno_do_dia_ficam_parados():
    """O narrador trata a resposta como `repetida`: sem árbitro (IA), turno do dia devolvido e o contador da missão
    (progressao.contar_turno) só anda pela ação original."""
    from app import turno_etapas as etapas
    from app.progressao import CAMPO_TURNOS, contar_turno

    falha = _ataque_com_1_natural()
    mundo = {**falha["mundo"], CAMPO_TURNOS: 1}  # a ação original já contou
    assert etapas.motivo_para_pular(mundo, "Uso minha inspiração.", abertura=False, encerrar=False) == ("repetida", False)
    assert etapas.resposta_sem_ia(mundo, "Mantenho o resultado e guardo a inspiração.")
    res = _agir(_heroi(), mundo, "Uso minha inspiração.")
    contar_turno(res["mundo"], abertura=False, conta=not res.get("repetida"))
    assert res["mundo"][CAMPO_TURNOS] == 1
    from app.story import parse_narration

    cena, reserva = etapas.cena_de_reserva(parse_narration("<narrativa>x</narrativa>"), repetida=True,
                                          reserva=False, encerrar=False, resolved=res, mundo=res["mundo"],
                                          texto_jogador="Uso minha inspiração.", texto_fim="")
    assert reserva and not cena.patch and "Inspiração Heroica" not in cena.narrative  # Nota 91: frase própria
    assert cena.narrative.startswith("Você respira fundo e tenta outra vez.")
    tela, _ = etapas.texto_da_cena(cena.narrative, "Herói", "u", res["mundo"], res)
    assert tela.count("Inspiração Heroica: d20 1 →") == 1  # a linha do motor no topo, uma vez só


# ------------------------------------------------------------------ recusar e caducar
def test_recusar_guarda_a_inspiracao_e_para_de_oferecer():
    falha = _ataque_com_1_natural()
    res = _agir(_heroi(), falha["mundo"], "Mantenho o resultado e guardo a inspiração.")
    assert res["linhas"] == ["✨ Inspiração Heroica guardada. Vale o resultado de Ataque."]
    assert res["sheet"]["inspiracao"] is True and res["rolagem"] is None
    assert not pode_rerrolar(res["sheet"], res["mundo"])


def test_nao_uso_a_inspiracao_e_recusa_e_nao_aceite():
    mundo = {"ofertaInspiracao": {"rotulo": "Ataque"}}
    assert oferta.resposta(mundo, "Não uso minha inspiração") == "recusa"
    assert oferta.resposta(mundo, "Uso minha inspiração!") == "aceita"
    assert oferta.resposta(mundo, "Ataco o guardião usando minha inspiração") == ""
    assert oferta.resposta(mundo, "Corro para a porta") == ""
    assert oferta.resposta({}, "Uso minha inspiração") == ""


def test_outra_acao_faz_a_oferta_caducar():
    falha = _ataque_com_1_natural()
    res = _agir(_heroi(), falha["mundo"], "Olho em volta procurando uma saída.", {"tipo": "nenhum", "intencao": "narrar"})
    assert "ofertaInspiracao" not in res["mundo"] and res["sheet"]["inspiracao"] is True
    if (res["mundo"].get("ultimaRolagem") or {}).get("tipo") == "ataque":
        assert not pode_rerrolar(res["sheet"], res["mundo"])


# ------------------------------------------------------------------ duelo e grupo
def test_duelo_com_oferta_aberta_a_vez_fica_e_a_resposta_fecha_a_acao_original():
    from app.pvp import _proxima_vez

    duel = {"round": 3}
    state = {"primeiro": 0}
    assert _proxima_vez({"ofertaInspiracao": {"rotulo": "Ataque"}}, duel, state, 1) == (1, 3)
    # a resposta encerra a ação que falhou: a vez passa como teria passado (a rodada vira quando volta ao primeiro)
    assert _proxima_vez({"semRodada": True, "inspiracaoResposta": True}, duel, state, 1) == (0, 4)
    assert _proxima_vez({"semRodada": True}, duel, state, 1) == (1, 3)  # bug 21 continua: pedido sem efeito não passa


def test_grupo_a_oferta_e_os_dados_da_salvaguarda_sao_de_cada_heroi():
    from app.grupo_comum import VITAIS, _devolver, _visao

    assert "ofertaInspiracao" in VITAIS and "salvaguardaFalhou" in VITAIS
    mundo = {"grupo": {"herois": {"a": {"vida": 10}, "b": {"vida": 10}}}, "inimigos": []}
    visao = _visao(mundo, mundo["grupo"]["herois"]["a"])
    visao["ofertaInspiracao"] = {"rotulo": "Ataque"}
    _devolver(mundo, "a", visao, "")
    assert "ofertaInspiracao" in _visao(mundo, mundo["grupo"]["herois"]["a"])
    assert "ofertaInspiracao" not in _visao(mundo, mundo["grupo"]["herois"]["b"]) and "ofertaInspiracao" not in mundo


def test_telas_mostram_a_recusa_ao_lado_da_rerrolagem():
    # solo: os dois botões vêm do motor (mundo.ofertaInspiracao); grupo e duelo: o chip ao lado da rerrolagem
    app_js = Path("static/app.js").read_text(encoding="utf-8")
    # Cartão 375: as opções da missão (solo e mesa) são do componente único; os botões do motor vêm na frente.
    tela = Path("static/missao-tela.js").read_text(encoding="utf-8")
    assert "const daOferta = oferta && Array.isArray(oferta.botoes) ? oferta.botoes : (presenca && presenca.podeRerrolar" in tela
    assert "...daOferta.map((b) => ({ tipo: \"rascunho\", ...b }))" in tela
    assert "!ultima.inspiracaoRecusada" in app_js
    for arquivo in ("static/missao-tela.js", "static/duelo-tela.js"):
        js = Path(arquivo).read_text(encoding="utf-8")
        assert re.search(r'rotulo: "Manter o resultado", nota: "guarda a Inspiração · não gasta turno"', js), arquivo


# ------------------------------------------------------------------ pela API: solo, duelo e grupo
FALHA_TESTE = {"tipo": "teste", "rotulo": "Investigação", "resultado": "falha", "dados": [2], "usado": 2, "mod": 3,
               "total": 5, "cd": 15}
OFERTA = {"rotulo": "Investigação", "dado": 2, "tipo": "teste", "botoes": [dict(b) for b in oferta.BOTOES]}


def _dar_inspiracao(store, user_id: str, character_id: str) -> None:
    ficha = store.get_character(user_id, character_id)
    ficha.sheet["inspiracao"] = True
    store.update_character_sheet(ficha)


@pytest.mark.asyncio
async def test_api_solo_aceitar_rerrola_sem_gastar_turno_do_dia_nem_o_contador_da_missao(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app
    from app.progressao import CAMPO_TURNOS
    from tests.test_fim_de_missao_desfecho import _eventos, _saga_do_sal

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token, headers, saga_id = await _saga_do_sal(client)
        user = store.user_by_token(token)
        _dar_inspiracao(store, user.id, (await client.get(f"/api/sagas/{saga_id}", headers=headers)).json()["personagemId"])
        mundo = store.saga_memory(user.id, saga_id)["mundo"]
        mundo.update({"ultimaRolagem": dict(FALHA_TESTE), "ofertaInspiracao": json.loads(json.dumps(OFERTA)), CAMPO_TURNOS: 4})
        store.save_world(user.id, saga_id, mundo)
        usados = (await client.get("/api/eu", headers=headers)).json()["turnosUsados"]
        resposta = await client.post(f"/api/sagas/{saga_id}/turnos", headers={**headers, "Accept": "text/event-stream"},
                                     json={"texto": "Uso minha inspiração."})
        assert resposta.status_code == 200, resposta.text
        feito = _eventos(resposta)["done"]
        assert re.search(r"Inspiração Heroica: d20 2 → (\d+) \(([+-]\d+)\) → (\d+) vs CD 15", feito["narrativa"])
        novo, delta, total = map(int, re.search(r"d20 2 → (\d+) \(([+-]\d+)\) → (\d+)", feito["narrativa"]).groups())
        assert delta == novo - 2 and total == novo + 3  # o bônus exibido é o somado
        assert feito["cota"]["usados"] == usados  # turno do dia não gasto
        final = store.saga_memory(user.id, saga_id)["mundo"]
        assert final[CAMPO_TURNOS] == 4 and "ofertaInspiracao" not in final  # o contador da missão não andou
        assert final["ultimaRolagem"]["inspiracao"] == {"antes": 2, "depois": novo}
    store.close()


@pytest.mark.asyncio
async def test_api_duelo_oferta_segura_a_vez_e_a_resposta_a_passa_sem_gastar_turno(tmp_path):
    import httpx

    from app.config import Settings
    from app.engine.acao_comum import _enemy_key
    from app.factory import create_app
    from tests.test_duelos import _duelo_aceito
    from tests.test_grupo import SHEET, Clock

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=Clock())
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for nome in ("rizzo", "sasa"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            c = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
            p[nome] = {"h": h, "c": c["id"], "u": store.user_by_token(token).id}
        duel_id, _ = await _duelo_aceito(client, p)
        views = {n: (await client.get(f"/api/duelos/{duel_id}", headers=p[n]["h"])).json() for n in p}
        vez = next(n for n, v in views.items() if v["suaVez"])
        assento = str(next(f for f in views[vez]["lutadores"] if f["voce"])["assento"])
        row = store._db.execute("SELECT state_json, round FROM duels WHERE id = ?", (duel_id,)).fetchone()
        state = json.loads(row["state_json"])
        mundo = state["mundos"][assento]
        alvo = _enemy_key(mundo["inimigos"][0])
        mundo["ultimaRolagem"] = {"tipo": "ataque", "rotulo": "Ataque", "dados": [1], "usado": 1, "mod": 3, "total": 4,
                                  "cd": 12, "resultado": "falha", "golpe": 0, "alvoChave": alvo, "dano": 0}
        mundo["ofertaInspiracao"] = {**OFERTA, "rotulo": "Ataque", "tipo": "ataque", "dado": 1}
        store._db.execute("UPDATE duels SET state_json = ? WHERE id = ?", (json.dumps(state), duel_id))
        snap = json.loads(store._db.execute("SELECT snapshot_json FROM duel_participants WHERE duel_id = ? AND seat = ?",
                                            (duel_id, int(assento))).fetchone()["snapshot_json"])
        snap["sheet"]["inspiracao"] = True
        store._db.execute("UPDATE duel_participants SET snapshot_json = ? WHERE duel_id = ? AND seat = ?",
                          (json.dumps(snap), duel_id, int(assento)))
        store._db.commit()
        antes = (await client.get(f"/api/duelos/{duel_id}", headers=p[vez]["h"])).json()
        eu = next(f for f in antes["lutadores"] if f["voce"])
        assert eu["podeRerrolar"] and antes["suaVez"]
        usados = (await client.get("/api/eu", headers=p[vez]["h"])).json()["turnosUsados"]
        feito = await client.post(f"/api/duelos/{duel_id}/turno", headers=p[vez]["h"], json={"texto": "Uso minha inspiração."})
        assert feito.status_code == 200, feito.text
        corpo = feito.json()
        assert any("✨ Inspiração Heroica: d20 1 →" in m["texto"] for m in corpo["mensagens"])
        assert corpo["suaVez"] is False  # a resposta fecha a jogada original: a vez passa como passaria
        assert (await client.get("/api/eu", headers=p[vez]["h"])).json()["turnosUsados"] == usados
        snap = json.loads(store._db.execute("SELECT snapshot_json FROM duel_participants WHERE duel_id = ? AND seat = ?",
                                            (duel_id, int(assento))).fetchone()["snapshot_json"])
        assert snap["sheet"]["inspiracao"] is False
    store.close()


@pytest.mark.asyncio
async def test_api_grupo_resposta_resolvida_na_hora_fora_da_rodada(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app
    from tests.test_grupo import SHEET, Clock, _mesa_iniciada

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=Clock())
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for nome in ("rizzo", "sasa", "teemo"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            c = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
            p[nome] = {"h": h, "c": c["id"], "u": store.user_by_token(token).id}
        gid, mesa = await _mesa_iniciada(client, p)
        _dar_inspiracao(store, p["sasa"]["u"], p["sasa"]["c"])
        row = store._db.execute("SELECT world_json FROM grupos WHERE id = ?", (gid,)).fetchone()
        mundo = json.loads(row["world_json"])
        heroi = mundo["grupo"]["herois"][p["sasa"]["u"]]
        heroi.update({"ultimaRolagem": dict(FALHA_TESTE), "ofertaInspiracao": json.loads(json.dumps(OFERTA))})
        store._db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(mundo), gid))
        store._db.commit()
        visto = (await client.get(f"/api/grupos/{gid}", headers=p["sasa"]["h"])).json()
        assert visto["podeRerrolar"]
        usados = (await client.get("/api/eu", headers=p["sasa"]["h"])).json()["turnosUsados"]
        feito = await client.post(f"/api/grupos/{gid}/acao", headers=p["sasa"]["h"],
                                  json={"texto": "Uso minha inspiração.", "pronto": True})
        assert feito.status_code == 200, feito.text
        corpo = feito.json()
        assert corpo["rodada"] == mesa["rodada"]  # a rodada não andou
        assert not (corpo.get("minhaAcao") or {}).get("pronto")  # não virou a ação da rodada
        assert any("Inspiração Heroica: d20 2 →" in m["texto"] for m in corpo["mensagens"])
        assert (await client.get("/api/eu", headers=p["sasa"]["h"])).json()["turnosUsados"] == usados
        assert store.get_character(p["sasa"]["u"], p["sasa"]["c"]).sheet["inspiracao"] is False
        assert not corpo["podeRerrolar"]
    store.close()
