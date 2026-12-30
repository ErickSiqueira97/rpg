"""Ajustes de turno da versão 98: narração de reserva, dado pendente que não trava, ação repetida fora
de combate e texto das técnicas (docs/historico/RELATORIO-AJUSTES.md, "Ajustes de turno da versão 98")."""

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _Ao_vivo, _mesa  # noqa: E402

ATAQUE_TXT = "Ataco o Guardião com a minha arma."


async def _em_luta(app, client, headers, sid, vida=40):
    """Abre a cena e põe o Guardião acordado na frente do herói (vida alta para não cair no teste)."""
    await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
    store = app.state.store
    user = store.user_by_username("lia")
    mundo = store.saga_memory(user.id, sid)["mundo"]
    for inimigo in mundo.get("inimigos") or []:
        if inimigo.get("id") == "guardiao_farol":
            # Dado de 1: a vida do herói vem da ficha (9 PV), não dos 99 abaixo, e um crítico do Guardião antes do
            # ataque derrubava o herói (o turno virava teste contra a morte, às vezes).
            inimigo.update({"ativo": True, "vida": vida, "vidaMax": vida, "dado": 1})
    mundo.update({"vida": 99, "vidaMax": 99})  # o herói não cai antes de atacar
    store.save_world(user.id, sid, mundo)
    return store, user


def _guardiao(store, user, sid):
    mundo = store.saga_memory(user.id, sid)["mundo"]
    return next(e for e in mundo["inimigos"] if e.get("id") == "guardiao_farol")


# ------------------------------------------------------------------ 1) narração falha depois do dano


@pytest.mark.asyncio
async def test_narracao_falha_apos_dano_aplica_o_dano_uma_vez_so(tmp_path):
    gateway = _Ao_vivo()
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        store, user = await _em_luta(app, client, headers, sid)
        vida_antes = _guardiao(store, user, sid)["vida"]
        gateway.falhar_narrador = True
        corpo = {"texto": ATAQUE_TXT, "idTurno": "envio-1"}
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json=corpo)
        assert r.status_code == 200, r.text
        dados = r.json()
        assert dados["narracaoReserva"] is True and dados["mesa"]
        assert "se perdeu" not in dados["narrativa"]
        vida_depois = _guardiao(store, user, sid)["vida"]
        perdeu = vida_antes - vida_depois
        assert dados["mesa"]["resumo"]["tipo"] == "ataque"
        if dados["mesa"]["resumo"]["resultado"] == "sucesso":
            assert perdeu > 0 and f"sofre {perdeu} de dano" in dados["narrativa"]
        else:
            assert perdeu == 0 and "erra" in dados["narrativa"]
        mensagens = len(store.saga_memory(user.id, sid)["mensagens"])

        # Reenviar o mesmo envio (rede caiu, clique duplo) devolve o turno gravado: nada rola de novo.
        gateway.falhar_narrador = False
        de_novo = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json=corpo)
        assert de_novo.status_code == 200
        assert de_novo.json()["repetido"] is True
        assert de_novo.json()["narrativa"] == dados["narrativa"]
        assert _guardiao(store, user, sid)["vida"] == vida_depois
        assert len(store.saga_memory(user.id, sid)["mensagens"]) == mensagens


@pytest.mark.asyncio
async def test_narracao_falha_gasta_um_turno_e_nao_deixa_trava(tmp_path):
    gateway = _Ao_vivo()
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        store, user = await _em_luta(app, client, headers, sid)
        gateway.falhar_narrador = True
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": ATAQUE_TXT})
        assert r.status_code == 200
        n = len(store.saga_memory(user.id, sid)["mensagens"])
        assert store.pending_roll(sid, n) is None
        # A ação seguinte (outra frase) anda normalmente.
        gateway.falhar_narrador = False
        seguinte = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Recuo dois passos."})
        assert seguinte.status_code == 200, seguinte.text


@pytest.mark.asyncio
async def test_narracao_vazia_com_dados_tambem_usa_a_reserva(tmp_path):
    gateway = _Ao_vivo(["<narrativa>\n\n</narrativa>\n<estado>\n{}\n</estado>"])
    async with _mesa(tmp_path, _Ao_vivo()) as (app, client, headers, sid):
        store, user = await _em_luta(app, client, headers, sid)
        app.state.narrator.gateway = gateway
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": ATAQUE_TXT})
        assert r.status_code == 200, r.text
        assert r.json()["narracaoReserva"] is True


def test_texto_de_reserva_conta_acerto_dano_e_queda():
    from app.memory import narrativa_de_reserva

    antes = {"vida": 12, "inimigos": [{"nome": "Guardião", "vida": 8, "vidaMax": 8}]}
    acerto = {"rolagem": {"tipo": "ataque", "resultado": "sucesso", "dano": 5},
              "mundo": {"vida": 12, "inimigos": [{"nome": "Guardião", "vida": 3, "vidaMax": 8}]}}
    assert narrativa_de_reserva(acerto, antes).startswith("Seu golpe acerta: Guardião sofre 5 de dano.")
    queda = {"rolagem": {"tipo": "tecnica", "resultado": "sucesso", "dano": 9},
             "mundo": {"vida": 9, "inimigos": [{"nome": "Guardião", "vida": 0, "vidaMax": 8}]}}
    texto = narrativa_de_reserva(queda, antes)
    # Cartão 290c: o dano é o resolvido (9, o da linha do motor), mesmo com o Guardião só tendo 8 PV.
    assert "Sua técnica acerta: Guardião sofre 9 de dano." in texto and "Guardião cai." in texto
    assert "Você perde 3 PV." in texto
    erro = {"rolagem": {"tipo": "ataque", "resultado": "falha"}, "mundo": antes}
    assert narrativa_de_reserva(erro, antes).startswith("Seu golpe erra; Guardião segue de pé.")
    teste = {"rolagem": {"tipo": "teste", "resultado": "sucesso", "rotulo": "Furtividade"}, "mundo": {"vida": 12}}
    assert narrativa_de_reserva(teste, {"vida": 12}).startswith("Você consegue (Furtividade).")


# ------------------------------------------------------------------ 2) dado rolado + nova ação


async def _cortar_depois_dos_dados(app, user, sid, texto):
    """A conexão cai depois que os dados rolaram e antes de gravar: o turno fica pendente."""
    turno = app.state.narrator.play(user, sid, texto=texto, abertura=False)
    mesa = None
    async for evento in turno:
        if evento.type == "dados":
            mesa = evento.data["mesa"]
            break
    await turno.aclose()
    return mesa


@pytest.mark.asyncio
async def test_dado_rolado_e_nova_acao_o_turno_nao_trava(tmp_path):
    gateway = _Ao_vivo()
    async with _mesa(tmp_path, gateway, trial_turns_per_day=50, free_turns_per_day=50) as (app, client, headers, sid):
        store, user = await _em_luta(app, client, headers, sid)
        vida_antes = _guardiao(store, user, sid)["vida"]
        mesa = await _cortar_depois_dos_dados(app, user, sid, ATAQUE_TXT)
        assert mesa is not None
        n = len(store.saga_memory(user.id, sid)["mensagens"])
        assert store.pending_roll(sid, n)["action"] == ATAQUE_TXT
        # Outra ação: antes era 409 "rolagem_pendente" até reenviar a frase antiga.
        r = await client.post(f"/api/sagas/{sid}/turnos", headers={**headers, "Accept": "text/event-stream"},
                              json={"texto": "Recuo dois passos e observo o Guardião."})
        assert r.status_code == 200
        eventos = [linha.split(": ", 1)[1] for linha in r.text.splitlines() if linha.startswith("event: ")]
        assert "erro" not in eventos
        assert eventos.index("fechado") < eventos.index("done")
        fechado = json.loads(next(b for b in r.text.split("\n\n") if b.startswith("event: fechado")).split("data: ", 1)[1])
        assert fechado["acao"] == ATAQUE_TXT and fechado["narrativa"]
        memoria = store.saga_memory(user.id, sid)
        jogador = [m["content"] for m in memoria["mensagens"] if m["role"] == "player"]
        assert jogador[-2:] == [ATAQUE_TXT, "Recuo dois passos e observo o Guardião."]
        assert store.pending_roll(sid, len(memoria["mensagens"])) is None
        # O ataque pendente valeu uma vez, com os dados que o jogador já viu.
        if mesa["resumo"]["resultado"] == "sucesso":
            assert _guardiao(store, user, sid)["vida"] < vida_antes


@pytest.mark.asyncio
async def test_dado_rolado_e_mesma_acao_continua_igual(tmp_path):
    gateway = _Ao_vivo()
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        store, user = await _em_luta(app, client, headers, sid)
        mesa = await _cortar_depois_dos_dados(app, user, sid, ATAQUE_TXT)
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": ATAQUE_TXT})
        assert r.status_code == 200 and r.json()["mesa"] == mesa


@pytest.mark.asyncio
async def test_fechar_o_turno_pendente_nao_gasta_turno_do_dia(tmp_path):
    import time

    from app.plans import day_key

    gateway = _Ao_vivo()
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        store, user = await _em_luta(app, client, headers, sid)
        dia = day_key(int(time.time()), store.characters_settings.day_offset_hours)
        await _cortar_depois_dos_dados(app, user, sid, ATAQUE_TXT)
        usados = store.daily_turns(user.id, dia)
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Recuo dois passos."})
        assert r.status_code == 200
        assert store.daily_turns(user.id, dia) == usados + 1  # só a ação nova conta


def test_cliente_manda_id_do_envio_e_mostra_o_turno_fechado():
    raiz = Path(__file__).resolve().parent.parent / "static"
    js = (raiz / "app.js").read_text(encoding="utf-8")
    # Cartão 224: o id do envio é do envioDeAcao (static/acao.js) e fica no aparelho por missão, para valer também
    # depois de recarregar a aba (tests/js/acao-reconexao.test.mjs prova o comportamento).
    acao = (raiz / "acao.js").read_text(encoding="utf-8")
    assert "payload = { ...payload, idTurno: idDoEnvio(payload.texto) }" in acao
    assert "if (payload.idTurno && (pendente() || {}).id === payload.idTurno) guardarPendente(null);" in acao
    assert 'event === "fechado"' in js
    html = (raiz / "index.html").read_text(encoding="utf-8")
    assert re.search(r"/static/app\.js\?v=\d+", html), (
        "index.html precisa carregar /static/app.js com pin de versão numérico (?v=N)"
    )


# ------------------------------------------------------------------ 3) ação repetida fora de combate


def _agir(world, acao, seed="v98"):
    from test_bugs_v97 import _hero

    from app.engine.resolve import resolve_action

    return resolve_action(character=_hero(), world=world, action=acao, intent={"tipo": "nenhum", "intencao": "nenhum"},
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


def _repetindo(**extra):
    world = {"vida": 10, "vidaMax": 10, "inventario": [], "objetivoStatus": "ativa", "local": "o cais",
             "ultimaAcao": "forço a porta do armazém", "ultimaRolagem": {"tipo": "teste", "resultado": "falha", "rotulo": "Atletismo"}}
    world.update(extra)
    return world


def test_repetir_fora_de_combate_sugere_caminhos_concretos_da_cena():
    world = _repetindo(npcs=[{"nome": "Maíra"}], apresentados=["Maíra"], pistas=["Rastros frescos seguem pela viela do cais."],
                       objetos=[{"id": "corda", "nome": "a corda do cais", "local": "o cais"}])
    res = _agir(world, "forço a porta do armazém")
    opcoes = res["mundo"]["opcoesRepeticao"]
    assert 2 <= len(opcoes) <= 3
    assert [o["id"] for o in opcoes] == ["ajuda", "objeto", "pista"]
    assert opcoes[0]["rotulo"] == "Pedir ajuda a Maíra"
    assert "corda do cais" in opcoes[1]["texto"] and "viela" in opcoes[2]["texto"]
    assert any(l.startswith("Tente algo diferente: pedir ajuda a Maíra") for l in res["linhas"])
    assert "mesa" not in res or not res.get("mesa")  # nada rolou


def test_repetir_sem_nada_na_cena_ainda_da_duas_saidas():
    res = _agir(_repetindo(), "forço a porta do armazém")
    opcoes = res["mundo"]["opcoesRepeticao"]
    assert len(opcoes) == 2 and opcoes[0]["rotulo"] == "Tentar de outro jeito"


def test_sugestoes_da_repeticao_somem_no_turno_seguinte():
    res = _agir(_repetindo(), "forço a porta do armazém")
    seguinte = _agir(res["mundo"], "olho em volta")
    assert "opcoesRepeticao" not in seguinte["mundo"]


@pytest.mark.asyncio
async def test_repetir_responde_curto_sem_ia_e_sem_gastar_turno_e_texto_livre_segue(tmp_path):
    import time

    from app.plans import day_key

    gateway = _Ao_vivo()
    async with _mesa(tmp_path, gateway) as (app, client, headers, sid):
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        store = app.state.store
        user = store.user_by_username("lia")
        mundo = store.saga_memory(user.id, sid)["mundo"]
        mundo.update({"ultimaAcao": "Forço a porta do armazém.",
                      "ultimaRolagem": {"tipo": "teste", "resultado": "falha", "rotulo": "Atletismo"}})
        store.save_world(user.id, sid, mundo)
        dia = day_key(int(time.time()), store.characters_settings.day_offset_hours)
        usados = store.daily_turns(user.id, dia)
        prosas = len([c for c in gateway.calls if c["expect"] == "prose"])
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Forço a porta do armazém."})
        assert r.status_code == 200, r.text
        corpo = r.json()
        assert "Insistir do mesmo jeito não muda nada" in corpo["narrativa"]
        assert "Tente algo diferente" in corpo["narrativa"]
        assert 2 <= len(corpo["mundo"]["opcoesRepeticao"]) <= 3
        assert len([c for c in gateway.calls if c["expect"] == "prose"]) == prosas  # o narrador nem foi chamado
        assert store.daily_turns(user.id, dia) == usados
        # Texto livre continua valendo logo depois.
        livre = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": "Procuro outra entrada pelos fundos."})
        assert livre.status_code == 200
        assert "Insistir" not in livre.json()["narrativa"]
        assert "opcoesRepeticao" not in livre.json()["mundo"]


def test_tela_mostra_as_sugestoes_da_repeticao_como_botoes():
    js = (Path(__file__).resolve().parent.parent / "static" / "app.js").read_text(encoding="utf-8")
    assert "mundo.opcoesRepeticao.forEach" in js


# ------------------------------------------------------------------ 4) técnica de ataque: "contra CA X"


@pytest.mark.parametrize("valor", [2, 12, 19])
def test_toque_do_rancor_mostra_contra_ca_em_acerto_e_erro(monkeypatch, valor):
    from test_um_natural_psiquico import TECNICA, ficha, forcar_d20, mundo, turno

    forcar_d20(monkeypatch, valor=valor)
    world = mundo(vida=20)
    world["inimigos"][0]["ca"] = 13
    res = turno("uso Toque do Rancor no guarda", ficha(via="rancor", deck=["rancor_toque"], nivel=1), world,
                intent={**TECNICA, "circulo": 0})
    linha = next(l for l in res["linhas"] if l.startswith("✨ Técnica"))
    assert "contra a defesa 13" in linha and "CD" not in linha, linha
    assert res["mesa"]["resumo"]["alvo"] == "CA" and res["mesa"]["resumo"]["cd"] == 13


def test_regra_do_toque_do_rancor_e_de_ataque_sem_cd():
    from test_bugs_v97 import _hero

    from app.techniques import TECNICAS, regra

    heroi = _hero()
    r = regra(TECNICAS["rancor_toque"], {**heroi.sheet, "via": "rancor"}, heroi.attributes)
    assert r["rolagem"] == "ataque" and r["cd"] is None and r["bonusAtaque"] is not None
    for tid, t in TECNICAS.items():
        rr = regra(t, {**heroi.sheet, "via": t.get("via") or "rancor"}, heroi.attributes)
        if rr["rolagem"] == "ataque":
            assert rr["cd"] is None, tid  # ataque nunca mostra CD
        elif rr["rolagem"] == "salvaguarda":
            assert rr["cd"] is not None and rr["bonusAtaque"] is None, tid


def test_quadro_da_tecnica_diz_contra_a_ca():
    raiz = Path(__file__).resolve().parent.parent / "static"
    js = (raiz / "tecnicas.js").read_text(encoding="utf-8")
    assert '" contra a defesa"' in js and '" contra a CA"' not in js and '" vs CA"' not in js
    assert "/static/tecnicas.js?v=7" in (raiz / "app.js").read_text(encoding="utf-8")  # baixa quando o hub abre


# ------------------------------------------------------------------ 5) estabilidade


@pytest.mark.asyncio
async def test_sse_manda_ping_enquanto_a_ia_demora_e_entrega_tudo_em_ordem():
    import asyncio

    from app.factory import _sse
    from app.narrator import GameEvent

    async def lento():
        yield GameEvent("pensando", {"texto": "a"})
        await asyncio.sleep(0.12)
        yield GameEvent("done", {"narrativa": "b"})

    partes = [p async for p in _sse(lento(), ping_seconds=0.05)]
    assert partes[0].startswith("event: pensando")
    assert partes[-1].startswith("event: done")
    assert ": ping\n\n" in partes[1:-1]


@pytest.mark.asyncio
async def test_sse_fechado_no_meio_fecha_o_turno_sem_erro():
    import asyncio

    from app.factory import _sse
    from app.narrator import GameEvent

    fechou = []

    async def preso():
        try:
            yield GameEvent("pensando", {})
            await asyncio.sleep(10)
            yield GameEvent("done", {})
        finally:
            fechou.append(True)

    stream = _sse(preso(), ping_seconds=0.02)
    assert (await stream.__anext__()).startswith("event: pensando")
    assert await stream.__anext__() == ": ping\n\n"
    await stream.aclose()  # o cliente foi embora
    assert fechou == [True]


def test_keep_alive_e_ping_tem_padrao_seguro_e_vem_do_ambiente():
    from app.config import Settings, load_settings

    assert Settings().keep_alive_seconds > 60 and Settings().sse_ping_seconds == 15
    main = (Path(__file__).resolve().parent.parent / "app" / "main.py").read_text(encoding="utf-8")
    assert "timeout_keep_alive=settings.keep_alive_seconds" in main
    lido = load_settings({"KEEP_ALIVE_SECONDS": "120", "SSE_PING_SECONDS": "0"})
    assert lido.keep_alive_seconds == 120 and lido.sse_ping_seconds == 0
