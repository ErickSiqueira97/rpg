"""Ajustes de turno da versão 98: narração de reserva, dado pendente que não trava, ação repetida fora
de combate e texto das técnicas (RELATORIO-AJUSTES.md, "Ajustes de turno da versão 98")."""

import json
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
            inimigo.update({"ativo": True, "vida": vida, "vidaMax": vida})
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
    assert "Sua técnica acerta: Guardião sofre 8 de dano." in texto and "Guardião cai." in texto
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
    assert "idTurno: idDoEnvio(payload.texto)" in js
    assert 'event === "fechado"' in js
    assert "if (resultado.ok) envioSemConfirmacao = null;" in js
    assert "/static/app.js?v=99" in (raiz / "index.html").read_text(encoding="utf-8")
