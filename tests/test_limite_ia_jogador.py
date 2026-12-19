"""Item 5 da fila de provedores: limite diário de turnos com IA por jogador (sem cobrança).

NARRADOR_TURNOS_IA_DIA (padrão 40; 0 = sem limite), desligado para contas de teste e admin.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ajustes_narrador import _mesa  # noqa: E402
from test_fila_provedores import Roteiro, _gateway  # noqa: E402
from test_muitas_mesas import CENA  # noqa: E402

from app.config import Settings, load_settings  # noqa: E402
from app.limite_ia import mensagem_limite  # noqa: E402

ACOES = ("Olho o céu.", "Escuto o mar.", "Cheiro o ar salgado.", "Toco a água fria.")


async def _jogar(client, headers, sid, texto):
    return await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"texto": texto})


def test_padrao_e_variavel():
    assert Settings().narrador_turnos_ia_dia == 40
    assert load_settings({"NARRADOR_TURNOS_IA_DIA": "0"}).narrador_turnos_ia_dia == 0
    assert load_settings({"NARRADOR_TURNOS_IA_DIA": "15"}).narrador_turnos_ia_dia == 15


def test_mensagem_diz_quando_renova():
    agora = 1_765_000_000  # 2025-12-06 05:46 UTC = 02:46 de Brasília
    texto, reset = mensagem_limite(40, agora, -3)
    assert "40 turnos de hoje" in texto and "meia-noite (horário de Brasília)" in texto
    assert "não foram gastos" in texto and reset > agora and (reset - agora) < 86400


@pytest.mark.asyncio
async def test_limite_diario_barra_depois_de_n_turnos_com_ia_e_repeticao_segue(tmp_path):
    roteiro = Roteiro(json_texto=CENA)
    async with _mesa(tmp_path, _gateway(roteiro), narrador_turnos_ia_dia=3) as (app, client, headers, sid):
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})  # 1 (abertura)
        for texto in ACOES[:2]:  # 2 e 3
            r = await _jogar(client, headers, sid, texto)
            assert r.status_code == 200, r.text[:300]
        store = app.state.store
        user = store.user_by_username("lia")
        antes = store.saga_memory(user.id, sid)
        chamadas = len(roteiro.chamadas)
        r = await _jogar(client, headers, sid, ACOES[2])
        assert r.status_code == 402  # contador único (Fase 1d): o teto é o menor entre o plano e o narrador
        dados = r.json()
        assert dados["codigo"] == "cota" and "renovam à meia-noite" in dados["mensagem"] and dados["resetEm"]
        assert dados["usados"] == dados["limite"] == 3
        assert len(roteiro.chamadas) == chamadas  # nem chamou a IA
        assert len(store.saga_memory(user.id, sid)["mensagens"]) == len(antes["mensagens"])
        # Ação repetida não usa IA: segue funcionando depois do limite.
        r = await _jogar(client, headers, sid, ACOES[1])
        assert r.status_code == 200 and "Insistir do mesmo jeito" in r.json()["narrativa"]


@pytest.mark.asyncio
async def test_turno_que_falhou_nao_conta(tmp_path):
    roteiro = Roteiro({"gemini/": ["429"] * 20, "groq/": ["429"] * 20, "openrouter/": ["429"] * 20},
                      json_texto=CENA)
    async with _mesa(tmp_path, _gateway(roteiro), narrador_turnos_ia_dia=1) as (app, client, headers, sid):
        r = await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        assert r.status_code != 200
        user = app.state.store.user_by_username("lia")
        from app.plans import day_key
        import time
        assert app.state.store.daily_turns(user.id, day_key(int(time.time()), -3)) == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("como", ["admin", "teste", "zero"])
async def test_sem_limite_para_admin_conta_de_teste_e_zero(tmp_path, como):
    extra = {"narrador_turnos_ia_dia": 0 if como == "zero" else 1}
    if como == "admin":
        extra["admin_usuarios"] = ("lia",)
    async with _mesa(tmp_path, _gateway(Roteiro(json_texto=CENA)), **extra) as (app, client, headers, sid):
        store = app.state.store
        if como == "teste":
            user = store.user_by_username("lia")
            store.admin_marcar_teste(user.id, "lia", True, "admin", 0)
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        for texto in ACOES[:3]:
            r = await _jogar(client, headers, sid, texto)
            assert r.status_code == 200, r.text[:300]


def _eventos_sse(resp):
    eventos: dict[str, list] = {}
    for bloco in resp.text.split("\n\n"):
        linhas = dict(l.split(": ", 1) for l in bloco.splitlines() if ": " in l and not l.startswith(":"))
        if "event" in linhas:
            import json

            eventos.setdefault(linhas["event"], []).append(json.loads(linhas.get("data") or "null"))
    return eventos


@pytest.mark.asyncio
async def test_limite_vale_pela_rota_sse_do_navegador(tmp_path):
    """O navegador joga por SSE. Antes, cada passo do turno rodava numa Task com contexto novo e o uso
    de IA do turno (USO_DO_TURNO) se perdia: o turno nunca contava e o limite nunca enchia."""
    import time

    from app.plans import day_key

    roteiro = Roteiro(json_texto=CENA)
    async with _mesa(tmp_path, _gateway(roteiro), narrador_turnos_ia_dia=2) as (app, client, headers, sid):
        sse = {**headers, "Accept": "text/event-stream"}
        store = app.state.store
        user = store.user_by_username("lia")
        dia = day_key(int(time.time()), -3)
        abertura = _eventos_sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse, json={"abertura": True}))
        assert "done" in abertura, abertura
        assert store.daily_turns(user.id, dia) == 1
        r = _eventos_sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse,
                                           json={"texto": ACOES[0], "idTurno": "a"}))
        assert "done" in r, r
        assert store.daily_turns(user.id, dia) == 2
        chamadas = len(roteiro.chamadas)
        barrado = _eventos_sse(await client.post(f"/api/sagas/{sid}/turnos", headers=sse,
                                                 json={"texto": ACOES[1], "idTurno": "b"}))
        assert barrado.get("cota") and barrado["cota"][0]["codigo"] == "cota", barrado
        assert len(roteiro.chamadas) == chamadas


# --- Pro: limite próprio (NARRADOR_TURNOS_IA_DIA_PRO, padrão 0 = sem teto) ---------------------------

class _StoreFalso:
    def eh_conta_teste(self, user_id):
        return False


def _usuario(plan="trial", pro_ate=0, trial_ends_at=0):
    from types import SimpleNamespace

    return SimpleNamespace(id="u1", username="bia", plan=plan, pro_ate=pro_ate, trial_ends_at=trial_ends_at)


def test_pro_padrao_sem_teto_e_variavel():
    assert Settings().narrador_turnos_ia_dia_pro == 0
    assert load_settings({"NARRADOR_TURNOS_IA_DIA_PRO": "200"}).narrador_turnos_ia_dia_pro == 200


@pytest.mark.parametrize("usuario", [_usuario(plan="paid"), _usuario(plan="free", pro_ate=2_000)],
                         ids=["plano-paid-gravado", "pro-comprado-pro_ate"])
def test_pro_ativo_fica_sem_limite(usuario):
    from app.limite_ia import limite_do_jogador

    settings = Settings(narrador_turnos_ia_dia=40)
    assert limite_do_jogador(_StoreFalso(), settings, usuario, now=1_000) is None
    com_teto = Settings(narrador_turnos_ia_dia=40, narrador_turnos_ia_dia_pro=150)
    assert limite_do_jogador(_StoreFalso(), com_teto, usuario, now=1_000) == 150


def test_pro_vencido_e_gratis_voltam_ao_limite_geral():
    from app.limite_ia import limite_do_jogador

    settings = Settings(narrador_turnos_ia_dia=40)
    assert limite_do_jogador(_StoreFalso(), settings, _usuario(plan="free", pro_ate=500), now=1_000) == 40
    assert limite_do_jogador(_StoreFalso(), settings, _usuario(plan="trial", trial_ends_at=5_000), now=1_000) == 40


@pytest.mark.asyncio
async def test_conta_pro_passa_do_limite_geral(tmp_path):
    async with _mesa(tmp_path, _gateway(Roteiro(json_texto=CENA)), narrador_turnos_ia_dia=1) as (app, client, headers, sid):
        store = app.state.store
        store.set_plan(store.user_by_username("lia").id, "paid")
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        for texto in ACOES[:3]:
            r = await _jogar(client, headers, sid, texto)
            assert r.status_code == 200, r.text[:300]
        eu = (await client.get("/api/eu", headers=headers)).json()
        assert eu.get("turnosIaLimite", "faltou") is None


# --- Fase 1d: contador único ---------------------------------------------------------------------------

def test_limite_unico_e_o_menor_dos_dois_tetos_e_o_pro_segue_sem_teto():
    """Fase 1d: um contador só (daily_turns), com o menor entre a cota do plano e o teto do narrador. O Pro
    (narração sem teto de turnos) não passa a ser limitado pelo contador unificado."""
    from app.limite_ia import limite_unico

    class _Store(_StoreFalso):
        pass

    s = Settings(narrador_turnos_ia_dia=40, trial_turns_per_day=25, free_turns_per_day=20, paid_turns_per_day=0)
    assert limite_unico(_Store(), s, _usuario(plan="trial", trial_ends_at=5_000), now=1_000) == 25
    assert limite_unico(_Store(), s, _usuario(plan="free"), now=1_000) == 20
    assert limite_unico(_Store(), Settings(narrador_turnos_ia_dia=15, free_turns_per_day=20), _usuario(plan="free"),
                        now=1_000) == 15
    # Pro gravado e Pro comprado: sem teto nenhum (os dois tetos do Pro são 0 por padrão).
    assert limite_unico(_Store(), s, _usuario(plan="paid"), now=1_000) is None
    assert limite_unico(_Store(), s, _usuario(plan="free", pro_ate=2_000), now=1_000) is None
    # Só se alguém configurar um teto para o Pro ele passa a valer.
    com_teto = Settings(narrador_turnos_ia_dia=40, narrador_turnos_ia_dia_pro=150, paid_turns_per_day=0)
    assert limite_unico(_Store(), com_teto, _usuario(plan="paid"), now=1_000) == 150
    # Admin: fora do teto do narrador, mas não da cota do plano.
    admin = Settings(narrador_turnos_ia_dia=5, trial_turns_per_day=30, admin_usuarios=("bia",))
    assert limite_unico(_Store(), admin, _usuario(plan="trial", trial_ends_at=5_000), now=1_000) == 30


@pytest.mark.asyncio
async def test_conta_pro_nao_tem_teto_no_contador_unico(tmp_path):
    async with _mesa(tmp_path, _gateway(Roteiro(json_texto=CENA)), narrador_turnos_ia_dia=1,
                     trial_turns_per_day=1) as (app, client, headers, sid):
        store = app.state.store
        store.set_plan(store.user_by_username("lia").id, "paid")
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        for texto in ACOES:
            r = await _jogar(client, headers, sid, texto)
            assert r.status_code == 200, r.text[:300]
        eu = (await client.get("/api/eu", headers=headers)).json()
        assert eu["turnosLimite"] is None and eu["turnosUsados"] >= 4


@pytest.mark.asyncio
async def test_narracao_de_reserva_devolve_o_turno(tmp_path):
    """Contador único: a regra de devolução é uma só. Turno que falha, repete ou sai pela narração de reserva (sem IA)
    não gasta."""
    import time

    from app.plans import day_key

    roteiro = Roteiro(json_texto=CENA)
    async with _mesa(tmp_path, _gateway(roteiro), narrador_turnos_ia_dia=10) as (app, client, headers, sid):
        store = app.state.store
        user = store.user_by_username("lia")
        dia = day_key(int(time.time()), -3)
        await client.post(f"/api/sagas/{sid}/turnos", headers=headers, json={"abertura": True})
        antes = store.daily_turns(user.id, dia)
        roteiro.acoes = {"gemini/": ["429"] * 50, "groq/": ["429"] * 50, "openrouter/": ["429"] * 50}
        r = await _jogar(client, headers, sid, ACOES[0])
        if r.status_code == 200 and r.json().get("narracaoReserva"):
            assert store.daily_turns(user.id, dia) == antes
        else:
            assert store.daily_turns(user.id, dia) == antes  # falhou: também não gasta


def test_plano_gratis_tem_40_turnos_por_dia_por_padrao():
    """Erick, 19/12 ("Pode subir o teto para 40"): o grátis sobe de 20 para 40 turnos por dia, igual ao teste de 7
    dias e ao teto do narrador. Uma FREE_TURNS_PER_DAY definida no ambiente continua mandando."""
    from app.limite_ia import limite_unico

    assert Settings().free_turns_per_day == 40
    padrao = load_settings({})
    assert padrao.free_turns_per_day == 40 == padrao.trial_turns_per_day == padrao.narrador_turnos_ia_dia
    assert limite_unico(_StoreFalso(), padrao, _usuario(plan="free"), now=1_000) == 40
    assert load_settings({"FREE_TURNS_PER_DAY": "20"}).free_turns_per_day == 20
