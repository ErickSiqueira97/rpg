"""Chamado do Poço (feedback do Gustavo, prompt 05): XP pelo rank, sorteio diário, Restauração do Poço,
traço Sistema (Inspiração e a Exaustão de quem jogou e fechou o dia com 0/3) e compatibilidade."""

import time

import pytest

from app.engine import chamado
from app.engine import condicoes as cond
from app.engine.resolve import resolve_action
from app.story import Character
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 12, "agilidade": 14, "vigor": 12, "percepcao": 14, "intelecto": 10, "essencia": 12}
NADA = {"tipo": "nenhum", "intencao": "nenhum"}
DIA = int(time.mktime((2026, 12, 10, 12, 0, 0, 0, 0, 0)))
AMANHA = DIA + 86400


def ficha(nivel=1, **extra):
    base = {"classeId": "invocador", "nivel": nivel, "reserva": "plena", "peMax": 10, "chamadoSemente": "heroi-1"}
    base.update(extra)
    return base


def mundo(**extra):
    base = {"vida": 4, "vidaMax": 20, "pe": 1, "peMax": 10, "energia": 1, "zona": "corpo", "inimigos": []}
    base.update(extra)
    return base


def turno(acao, sheet, world, intent=NADA, seed="s"):
    heroi = Character("c", "u", "Jin", "Porto", "Invocador", "", dict(ATTRS), sheet)
    return resolve_action(character=heroi, world=em_combate(world), action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def com_objetivos(sheet, *ids, dia=None):
    sheet["chamadoDia"] = {"dia": dia or chamado.hoje(), "feitos": [], "objetivos": list(ids)}
    return sheet


# ---------------------------------------------------------------- XP por rank

@pytest.mark.parametrize("nivel,xp", [(1, 18), (2, 18), (3, 48), (4, 48), (5, 108), (7, 108), (8, 204), (10, 204),
                                      (11, 282), (16, 282), (17, 432), (20, 432)])
def test_xp_por_objetivo_e_10_por_cento_do_contrato_do_rank(nivel, xp):
    assert chamado.xp_por_objetivo({"nivel": nivel}) == xp


def test_tres_objetivos_valem_menos_que_uma_rotina():
    from app.progressao import MULTIPLICADOR_XP, XP_POR_RANK

    for rank, contrato in XP_POR_RANK.items():
        assert 3 * contrato * chamado.FRACAO_DO_CONTRATO < contrato * MULTIPLICADOR_XP["rotina"], rank


# ---------------------------------------------------------------- sorteio

def test_sorteio_mesma_data_e_heroi_da_os_mesmos_tres():
    a = chamado.sortear("2026-12-10", "heroi-1")
    assert a == chamado.sortear("2026-12-10", "heroi-1")
    assert len(a) == 3 and len(set(a)) == 3 and set(a) <= set(chamado.OBJETIVOS)
    outros = {tuple(chamado.sortear("2026-12-10", f"h{i}")) for i in range(20)}
    dias = {tuple(chamado.sortear(f"2026-12-{d:02d}", "heroi-1")) for d in range(1, 21)}
    assert len(outros) > 3 and len(dias) > 3  # varia por herói e por dia


def test_lista_tem_os_oito_objetivos_sem_dinheiro():
    assert set(chamado.OBJETIVOS) == {"vencer", "vencer_ileso", "percepcao", "tecnica", "concluir", "pocao", "social", "fugir"}
    assert not any(p in t.lower() for t in chamado.OBJETIVOS.values() for p in ("runa", "diamante", "compre", "loja"))


def test_painel_usa_o_sorteio_e_o_xp_do_rank():
    sheet = ficha(nivel=5)
    p = chamado.painel(sheet, DIA)
    assert [o["id"] for o in p["objetivos"]] == chamado.sortear("2026-12-10", "heroi-1")
    assert all(o["xp"] == 108 for o in p["objetivos"]) and p["feitos"] == 0 and p["total"] == 3


# ---------------------------------------------------------------- 3/3, carga e validade

def _completar(sheet, now=DIA):
    linhas = []
    for oid in chamado.painel(sheet, now)["objetivos"]:
        linhas += chamado.registrar(sheet, oid["id"], now)
    return linhas


def test_tres_de_tres_da_uma_carga_e_nao_outra_no_mesmo_dia():
    sheet = ficha()
    linhas = _completar(sheet)
    assert sheet["cargaPoco"] == {"ganha": "2026-12-10", "expira": "2026-12-17"}
    assert sheet["xpChamadoPendente"] == 54
    assert any("Restauração do Poço está carregada" in l for l in linhas)
    assert _completar(sheet) == []  # mesmo dia: nada de novo
    assert sheet["cargaPoco"]["ganha"] == "2026-12-10"


def test_carga_vale_sete_dias():
    sheet = ficha()
    _completar(sheet)
    assert chamado.carga(sheet, DIA + 7 * 86400) is not None
    assert chamado.carga(sheet, DIA + 8 * 86400) is None
    assert "cargaPoco" not in sheet


def test_no_maximo_uma_carga_guardada():
    sheet = ficha()
    _completar(sheet)
    _completar(sheet, AMANHA)
    assert sheet["cargaPoco"] == {"ganha": "2026-12-11", "expira": "2026-12-18"}  # renova, não acumula


# ---------------------------------------------------------------- restauração

def test_restauracao_cura_pv_pe_e_condicoes_e_gasta_a_carga():
    sheet = ficha(cargaPoco={"ganha": chamado.hoje(), "expira": "2999-01-01"})
    world = mundo()
    cond.aplicar(world, "envenenado", 3)
    cond.aplicar(world, "atordoado", 1)
    cond.aplicar(world, "escondido")
    res = turno("uso a restauração do Poço", sheet, world)
    assert res["linhas"][0].startswith("🕳️ Restauração do Poço: Vida 20/20, PE 10/10.")
    assert res["mundo"]["vida"] == 20 and res["mundo"]["pe"] == 10
    assert not cond.tem(res["mundo"], "envenenado") and not cond.tem(res["mundo"], "atordoado")
    assert cond.tem(res["mundo"], "escondido")  # o que ajuda fica
    assert "cargaPoco" not in res["sheet"]


def test_restauracao_uma_por_missao():
    sheet = ficha(cargaPoco={"ganha": chamado.hoje(), "expira": "2999-01-01"})
    res = turno("uso a restauração do Poço", sheet, mundo())
    res["sheet"]["cargaPoco"] = {"ganha": chamado.hoje(), "expira": "2999-01-01"}
    de_novo = turno("uso a restauração do Poço", res["sheet"], {**res["mundo"], "vida": 3}, seed="t")
    assert "já foi usada nesta missão" in de_novo["linhas"][0] and de_novo["mundo"]["vida"] == 3


@pytest.mark.parametrize("extra,motivo", [
    ({"pvp": True}, "duelo"), ({"treino": True}, "duelo"), ({"prova": {"etapa": "inicio"}}, "Prova"),
    ({"heroiChave": "h1"}, "grupo"), ({"vida": 0}, "0 PV"),
])
def test_restauracao_bloqueada(extra, motivo):
    sheet = ficha(cargaPoco={"ganha": chamado.hoje(), "expira": "2999-01-01"})
    world = mundo(**extra)
    assert motivo in chamado.bloqueio(world, sheet)
    linhas, usou = chamado.restaurar(world, sheet)
    assert not usou and "cargaPoco" in sheet


def test_restauracao_sem_carga():
    res = turno("uso a restauração do Poço", ficha(), mundo())
    assert "não tem a Restauração do Poço carregada" in res["linhas"][0] and res["mundo"]["vida"] == 4


def test_restauracao_em_combate_gasta_a_acao():
    sheet = ficha(cargaPoco={"ganha": chamado.hoje(), "expira": "2999-01-01"})
    inimigo = {"id": "lobo", "nome": "Lobo", "vida": 30, "vidaMax": 30, "ca": 12, "ativo": True, "zona": "corpo",
               "ataque": 4, "dado": 6, "danoMod": 2}
    res = turno("uso a restauração do Poço", sheet, mundo(inimigos=[inimigo]))
    assert any("Lobo ataca" in l for l in res["linhas"])


# ---------------------------------------------------------------- traço Sistema

def test_sistema_ganha_inspiracao_ao_completar():
    sheet = ficha(traco="sistema", inspiracao=False)
    linhas = _completar(sheet)
    assert sheet["inspiracao"] is True and any("Sistema" in l for l in linhas)


def test_sem_o_traco_nao_ganha_inspiracao():
    sheet = ficha(inspiracao=False)
    _completar(sheet)
    assert sheet["inspiracao"] is False


def test_exaustao_do_sistema_so_para_quem_jogou_e_fez_zero():
    jogou_zero = ficha(traco="sistema")
    chamado.marcar_jogou(jogou_zero, DIA)
    chamado.painel(jogou_zero, AMANHA)  # vira o dia
    assert jogou_zero["exaustaoSistemaPendente"] == "2026-12-10"
    world = mundo()
    linhas = chamado.cobrar_exaustao_do_sistema(world, jogou_zero)
    assert world["exaustao"] == 1 and "10/12" in linhas[0]
    assert chamado.cobrar_exaustao_do_sistema(world, jogou_zero) == [] and world["exaustao"] == 1  # 1 por dia

    nao_jogou = ficha(traco="sistema")
    chamado.painel(nao_jogou, DIA)
    chamado.painel(nao_jogou, AMANHA)
    assert "exaustaoSistemaPendente" not in nao_jogou

    fez_um = ficha(traco="sistema")
    chamado.marcar_jogou(fez_um, DIA)
    chamado.registrar(fez_um, chamado.painel(fez_um, DIA)["objetivos"][0]["id"], DIA)
    chamado.painel(fez_um, AMANHA)
    assert "exaustaoSistemaPendente" not in fez_um

    sem_traco = ficha()
    chamado.marcar_jogou(sem_traco, DIA)
    chamado.painel(sem_traco, AMANHA)
    assert "exaustaoSistemaPendente" not in sem_traco


def test_exaustao_cobrada_no_turno():
    sheet = ficha(traco="sistema", exaustaoSistemaPendente="2026-12-09")
    res = turno("observo a sala", sheet, mundo())
    assert res["mundo"]["exaustao"] == 1 and any("Sistema:" in l for l in res["linhas"])


# ---------------------------------------------------------------- objetivos no motor

def test_percepcao_social_e_vencer_ileso():
    sheet = com_objetivos(ficha(), "percepcao", "social", "vencer_ileso")
    assert chamado.registrar(sheet, "teste") == []  # objetivo que não é de hoje
    from app.engine.resolve import _daily_call

    _daily_call(mundo(), sheet, None, {"tipo": "pericia", "pericia": "investigacao"}, True)
    _daily_call(mundo(), sheet, None, {"tipo": "pericia", "pericia": "persuasao"}, True)
    assert sheet["chamadoDia"]["feitos"] == ["percepcao", "social"]
    ferido = mundo(feridoNaLuta=True, inimigos=[{"nome": "Lobo", "vida": 0}])
    _daily_call(ferido, sheet, None, NADA, False)
    assert "vencer_ileso" not in sheet["chamadoDia"]["feitos"]
    ileso = mundo(inimigos=[{"nome": "Corvo", "vida": 0}])
    _daily_call(ileso, sheet, None, NADA, False)
    assert sheet["chamadoDia"]["feitos"] == ["percepcao", "social", "vencer_ileso"]
    assert "cargaPoco" in sheet


def test_dano_marca_ferido_na_luta_e_fim_da_luta_limpa():
    sheet = com_objetivos(ficha(), "vencer_ileso", "tecnica", "pocao")
    inimigo = {"id": "lobo", "nome": "Lobo", "vida": 30, "vidaMax": 30, "ca": 12, "ativo": True, "zona": "corpo",
               "ataque": 20, "dado": 6, "danoMod": 2}
    res = turno("observo o lobo", sheet, mundo(vida=20, inimigos=[inimigo]))
    assert res["mundo"].get("feridoNaLuta")
    res["mundo"]["inimigos"] = []
    depois = turno("respiro fundo", res["sheet"], res["mundo"], seed="t")
    assert not depois["mundo"].get("feridoNaLuta")


def test_fuga_com_sucesso_conta():
    sheet = com_objetivos(ficha(), "fugir", "tecnica", "pocao")
    from app.engine.resolve import _daily_call

    _daily_call(mundo(fugaDoCombate=True), sheet, None, {"tipo": "pericia", "intencao": "fugir", "pericia": "atletismo"}, True)
    assert sheet["chamadoDia"]["feitos"] == ["fugir"]


def test_duelo_e_treino_nao_contam():
    from app.engine.resolve import _daily_call

    sheet = com_objetivos(ficha(), "percepcao", "social", "tecnica")
    assert _daily_call(mundo(pvp=True), sheet, None, {"tipo": "pericia", "pericia": "percepcao"}, True) == []
    assert sheet["chamadoDia"]["feitos"] == []


def test_publico_para_a_tela():
    sheet = ficha(cargaPoco={"ganha": chamado.hoje(), "expira": "2999-01-01"})
    res = turno("observo a sala", sheet, mundo())
    pub = res["mundo"]["chamado"]
    assert pub["total"] == 3 and pub["carga"] and pub["podeRestaurar"] and pub["sugerirRestaurar"]
    assert chamado.publico(mundo(pvp=True), sheet, True) is None


# ---------------------------------------------------------------- compatibilidade

def test_ficha_antiga_do_dia_em_curso_segue_com_25():
    sheet = ficha(chamadoDia={"dia": chamado.hoje(DIA), "feitos": ["tecnica"]})
    p = chamado.painel(sheet, DIA)
    assert [o["id"] for o in p["objetivos"]] == ["vencer", "teste", "tecnica"] and p["xpPorObjetivo"] == 25
    assert chamado.registrar(sheet, "teste", DIA)[0].endswith("(+25 XP). 2/3 hoje.")
    # no dia seguinte, vira o Chamado novo
    novo = chamado.painel(sheet, AMANHA)
    assert novo["xpPorObjetivo"] == 18 and len(novo["objetivos"]) == 3 and "objetivos" in sheet["chamadoDia"]


def test_ficha_lida_do_banco_ganha_semente(tmp_path):
    from app.db import Store

    store = Store(str(tmp_path / "rpg.sqlite"))
    user, _token = store.create_user("gustavo", "segredo-123", 0, 30)
    char = store.create_character(user.id, "Jin", "Porto", "Invocador", "", dict(ATTRS), 0,
                                  sheet={"escala": "5e", "classeId": "invocador", "nivel": 1, "xpChamadoPendente": 0})
    lido = store.get_character(user.id, char.id)
    assert lido.sheet["chamadoSemente"] == char.id


# ---------------------------------------------------------------- API: aba Técnicas e poção

import httpx  # noqa: E402

from app.config import Settings  # noqa: E402
from app.factory import create_app  # noqa: E402


@pytest.mark.asyncio
async def test_api_card_da_aba_tecnicas_e_pocao_conta(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "gustavo", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        body = {"nome": "Jin", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        cid = (await client.post("/api/personagens", headers=headers, json=body)).json()["id"]
        aba = (await client.get(f"/api/personagens/{cid}/tecnicas", headers=headers)).json()
        assert len(aba["chamado"]["objetivos"]) == 3 and aba["chamado"]["xpPorObjetivo"] == 18
        assert aba["chamado"]["carga"] is None
        user = store.user_by_token(token)
        heroi = store.get_character(user.id, cid)
        hoje = chamado.hoje()
        heroi.sheet = {**heroi.sheet, "chamadoDia": {"dia": hoje, "feitos": [], "objetivos": ["pocao", "tecnica", "vencer"]}}
        store.update_character_sheet(heroi)
        xp_antes = int(heroi.sheet.get("xp") or 0)
        saga = (await client.post("/api/sagas", headers=headers, json={"personagemId": cid})).json()
        await client.post(f"/api/sagas/{saga['id']}/turnos", headers=headers, json={"abertura": True})
        mundo_salvo = store.saga_memory(user.id, saga["id"])["mundo"]
        mundo_salvo["vida"] = 1
        mundo_salvo["inventario"] = [*(mundo_salvo.get("inventario") or []), "Poção de Cura"]
        store.save_world(user.id, saga["id"], mundo_salvo)
        r = await client.post(f"/api/sagas/{saga['id']}/usar", headers=headers, json={"item": "Poção de Cura"})
        assert r.status_code == 200, r.text
        assert any("Use uma poção" in l for l in r.json()["linhas"])
        depois = store.get_character(user.id, cid).sheet
        assert depois["chamadoDia"]["feitos"] == ["pocao"] and int(depois.get("xp") or 0) == xp_antes + 18
        # Rejogada do Caju (28/12): o botão "Poço 1/3" da fileira lê mundo.chamado; a resposta e o mundo salvo
        # (o que volta ao recarregar) já trazem a conta nova, sem esperar o próximo turno.
        assert r.json()["mundo"]["chamado"]["feitos"] == 1
        assert store.saga_memory(user.id, saga["id"])["mundo"]["chamado"]["feitos"] == 1
    store.close()
