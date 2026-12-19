"""Plano de progressão, fase 2: XP e Runas pelo rank da missão, com freio de nível e de repetição.
Fase 1e (17/12): XP 40% menor, teto diário por faixa e XP proporcional aos turnos jogados."""

import httpx
import pytest

from app import progressao as P
from app.config import Settings
from app.engine.math import XP_BY_LEVEL
from app.factory import create_app
from app.missions import mission_by_id
from test_fase0_missao_farol import NarradorRoteirizado, dados_no_maximo  # noqa: F401 (fixture)
from test_guilda_rank import FICHA_API, _conta


# --------------------------------------------------------------------------- tabela


def test_tabela_por_rank_e_tipo():
    # Fase 1e: 40% abaixo do plano de 07/12 (E 300, D 800, C 1.800, B 3.400, A 4.700, S 7.200).
    assert P.recompensa_de_conclusao("E", "missao", 1)["xp"] == 180
    assert P.recompensa_de_conclusao("D", "missao", 3)["xp"] == 480
    assert P.recompensa_de_conclusao("C", "missao", 5)["xp"] == 1080
    assert P.recompensa_de_conclusao("B", "missao", 8)["xp"] == 2040
    assert P.recompensa_de_conclusao("A", "missao", 11)["xp"] == 2820
    assert P.recompensa_de_conclusao("S", "missao", 20)["xp"] == 4320
    # Ato de saga e noite em grupo valem 2 contratos; rotina, meio.
    assert P.recompensa_de_conclusao("D", "saga", 3)["xp"] == 960
    assert P.recompensa_de_conclusao("C", "grupo", 6)["xp"] == 2160
    assert P.recompensa_de_conclusao("B", "rotina", 9)["xp"] == 1020
    # Runas: tabela por rank, ato e grupo 1,5 vez.
    assert P.recompensa_de_conclusao("E", "missao", 1)["runas"] == 50
    assert P.recompensa_de_conclusao("E", "saga", 1)["runas"] == 75
    assert P.recompensa_de_conclusao("S", "missao", 17)["runas"] == 600


def test_rank_e_tipo_desconhecidos_caem_no_padrao():
    assert P.recompensa_de_conclusao(None, None, 1)["xp"] == 180
    assert P.recompensa_de_conclusao("Z", "outro", 1) == P.recompensa_de_conclusao("E", "missao", 1)
    assert P.rank_do_roteiro(None) == "E"


def test_freio_abaixo_do_nivel_so_no_xp():
    no_teto = P.recompensa_de_conclusao("D", "saga", 4)
    acima = P.recompensa_de_conclusao("D", "saga", 5)
    assert no_teto["xp"] == 960 and not no_teto["abaixoDoNivel"]
    assert acima["xp"] == 240 and acima["abaixoDoNivel"]
    assert "abaixo do seu nível" in acima["motivo"]
    assert acima["runas"] == no_teto["runas"]  # dinheiro de missão fácil continua igual
    assert not P.recompensa_de_conclusao("S", "missao", 20)["abaixoDoNivel"]  # S não tem teto


def test_freio_de_repeticao():
    assert [P.recompensa_de_conclusao("C", "missao", 5, vezes)["xp"] for vezes in (0, 1, 2, 7)] == [1080, 540, 108, 108]
    assert [P.recompensa_de_conclusao("C", "missao", 5, vezes)["runas"] for vezes in (0, 1, 2)] == [150, 75, 15]
    # Os dois freios se somam.
    assert P.recompensa_de_conclusao("E", "missao", 9, 1)["xp"] == round(180 * 0.5 * 0.25)


def test_contador_de_conclusoes_e_ficha_antiga():
    assert P.vezes_concluido({}, "farol-de-vespera") == 0
    assert P.vezes_concluido({}, "cicatriz-ato-1", ja_concluido=True) == 1  # ato já em campanhas[saga].concluidos
    sheet = P.marcar_conclusao({"xp": 0}, "farol-de-vespera")
    assert sheet["conclusoesXp"] == {"farol-de-vespera": 1}
    sheet = P.marcar_conclusao(sheet, "farol-de-vespera")
    assert P.vezes_concluido(sheet, "farol-de-vespera") == 2
    assert P.marcar_conclusao({}, "ato", ja_concluido=True)["conclusoesXp"] == {"ato": 2}
    assert P.vezes_concluido({"conclusoesXp": "lixo"}, "x") == 0


def test_ritmo_cerca_de_147_contratos_ate_o_20():
    """Fase 1e: com o XP 40% menor, o 1 ao 20 pede cerca de 147 contratos cheios (eram 88)."""
    faixas = {"E": (1, 2), "D": (3, 4), "C": (5, 7), "B": (8, 10), "A": (11, 16), "S": (17, 19)}
    total = sum((XP_BY_LEVEL[fim] - XP_BY_LEVEL[ini - 1]) / P.XP_POR_RANK[r] for r, (ini, fim) in faixas.items())
    assert 135 <= total <= 160


def test_heroi_novo_no_farol_livro_e_saga_1_chega_ao_4():
    from app.engine.math import level_for_xp
    from app.sagas import CICATRIZ

    xp = 0
    for rid in ("farol-de-vespera", "livro-do-sal"):
        xp += P.recompensa_de_conclusao(P.rank_do_roteiro(mission_by_id(rid)), "missao", level_for_xp(xp))["xp"]
    for ato in CICATRIZ.atos:
        xp += P.recompensa_de_conclusao(P.rank_do_roteiro(ato.script), "saga", level_for_xp(xp))["xp"]
    assert level_for_xp(xp) == NIVEL_DEPOIS_DA_SAGA_1


# Fase 1e: com o XP 40% menor, a primeira saga deixa o herói novo no nível 4 (era 5).
NIVEL_DEPOIS_DA_SAGA_1 = 4


def _mundo_pedralva(**progresso):
    roteiro = mission_by_id("ferrugem-ato-2")
    return {"roteiroId": roteiro.id, "progressoConclusao": dict(progresso),
            "marcosConclusao": [{"id": i, "rotulo": r, "tipo": t} for i, r, t in roteiro.markers]}


def test_passos_contornados_nao_pagam_xp():
    """Relato do Wendel (15/12): o cerco de Pedralva (rank B) fechou com 4 testes e uma conversa, o Cavaleiro de
    Lingote nunca apareceu e o ato pagou cheio. Com o fim liberado, o que foi contornado não paga."""
    from app.desfecho import CONTORNADO

    cheio = P.recompensa_de_conclusao("B", "saga", 9)
    assert cheio["xp"] == 4080 and cheio["fatorJogado"] == 1.0

    jogado = _mundo_pedralva(cercoArmado=True, intendenteIdentificado=True, cavaleiroSuperado="caiu",
                             destinoDePedralva="poupo a cidade")
    assert P.contornados(jogado) == []
    assert P.recompensa_de_conclusao("B", "saga", 9, 0, P.contornados(jogado))["xp"] == 4080

    sem_cavaleiro = _mundo_pedralva(cercoArmado=True, intendenteIdentificado=True, cavaleiroSuperado=CONTORNADO,
                                    destinoDePedralva="poupo a cidade")
    pulados = P.contornados(sem_cavaleiro)
    assert [m["id"] for m in pulados] == ["cavaleiroSuperado"]
    premio = P.recompensa_de_conclusao("B", "saga", 9, 0, pulados)
    assert premio["xp"] == 2040 and premio["fatorJogado"] == 0.5
    assert "passos pulados (Cavaleiro de Lingote superado)" in premio["motivo"]
    assert premio["runas"] == cheio["runas"]  # Runas não mudam

    quase_nada = _mundo_pedralva(cercoArmado=True, intendenteIdentificado=CONTORNADO, cavaleiroSuperado=CONTORNADO,
                                 destinoDePedralva="poupo a cidade")
    assert P.recompensa_de_conclusao("B", "saga", 9, 0, P.contornados(quase_nada))["xp"] == 1020  # 25%, piso
    tudo = _mundo_pedralva(cercoArmado=CONTORNADO, intendenteIdentificado=CONTORNADO, cavaleiroSuperado=CONTORNADO)
    assert P.recompensa_de_conclusao("B", "saga", 9, 0, P.contornados(tudo))["xp"] == 1020  # nunca abaixo do piso
    # Os freios se somam: repetição e passo contornado.
    assert P.recompensa_de_conclusao("B", "saga", 9, 1, pulados)["xp"] == 1020
    assert P.contornados(None) == [] and P.fator_jogado(None) == 1.0


def test_teto_diario_um_nivel_por_dia():
    """Decisão do Erick (15/12): o Wendel chegou ao nível 10 jogando um ato a cada ~25 minutos. Cada conclusão paga
    o mesmo, mas o herói sobe no máximo um nível por dia; o que passa disso paga 10%."""
    assert P.orcamento_do_dia(9) == 16000 and P.orcamento_do_dia(10) == 21000
    ficha = {"nivel": 9, "xp": 48562}
    pagos = []
    for _ in range(4):  # quatro atos de rank B (6.800 cada) no mesmo dia
        xp, ficha, motivo = P.aplicar_teto_diario(ficha, 6800, "2026-12-14")
        pagos.append((xp, bool(motivo)))
    assert pagos == [(6800, False), (6800, False), (2400 + 440, True), (680, True)]
    assert ficha["xpDia"] == {"dia": "2026-12-14", "ganho": 16000 + 1120, "nivel": 9}
    _xp, _f, motivo = P.aplicar_teto_diario(ficha, 6800, "2026-12-14")
    assert "teto de um nível por dia (16.000 XP hoje; o resto paga 10%)" in motivo
    # Dia novo: orçamento novo, pelo nível do começo do dia.
    xp, ficha, motivo = P.aplicar_teto_diario({**ficha, "nivel": 10}, 6800, "2026-12-15")
    assert xp == 6800 and not motivo and ficha["xpDia"]["nivel"] == 10


def test_teto_diario_nao_vale_no_comeco_do_jogo():
    ficha = {"nivel": 2}
    for _ in range(10):
        xp, ficha, motivo = P.aplicar_teto_diario(ficha, 800, "d")
        assert xp == 800 and not motivo
    # Passou do nível 4 no meio do dia: o orçamento é o do nível 5 (7.500), não o de um nível baixo.
    ficha = {"nivel": 5, "xpDia": {"dia": "d", "ganho": 0, "nivel": 3}}
    xp, ficha, motivo = P.aplicar_teto_diario(ficha, 7000, "d")
    assert xp == 7000 and not motivo
    assert P.aplicar_teto_diario(ficha, 1000, "d")[0] == 500 + 50


def test_tabela_publica_vai_para_a_loja():
    t = P.tabela_publica()
    assert t["tetoDiario"]["faixas"] == [{"niveis": "5 a 10", "niveisPorDia": 1.0, "excedente": 0.1},
                                         {"niveis": "11 em diante", "niveisPorDia": 0.5, "excedente": 0.0}]
    assert t["runasPorRank"]["E"] == 50 and t["xpPorRank"]["S"] == 4320 and t["repeticao"] == [1.0, 0.5, 0.1]
    assert t["minimoDeTurnos"] == {"missao": 8, "saga": 10, "grupo": 10, "rotina": 4} and t["pisoTurnos"] == 0.25


# --------------------------------------------------------------------------- pela API


async def _jogar_farol(client, h, pid):
    sid = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()["id"]
    url = f"/api/sagas/{sid}/turnos"
    await client.post(url, headers=h, json={"abertura": True})
    for texto in ("Falo com Maíra: o que há na caixa?",
                  "Subo a escadaria do farol e examino o símbolo riscado na porta.",
                  "Baixo a arma e proponho um acordo ao Guardião: mostro o símbolo da caixa.",
                  "Subo ao topo do farol.",
                  "Decido: deixo a caixa lacrada sob a guarda do Guardião, aqui no farol."):
        r = await client.post(url, headers=h, json={"texto": texto})
        assert r.status_code == 200, r.text
    assert r.json()["mundo"]["objetivoStatus"] == "concluida"
    return sid


def _xp_runas(store, uid, pid):
    sheet = store.get_character(uid, pid).sheet
    return int(sheet.get("xp") or 0), store.wallet_balance("personagem", pid, "runas", 2_000_000_000), sheet


@pytest.mark.asyncio
async def test_api_farol_paga_pelo_rank_e_repetir_paga_metade(tmp_path, dados_no_maximo):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "prog_farol")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        store = app.state.store
        uid = store.user_by_username("prog_farol").id

        xp0, runas0, _s = _xp_runas(store, uid, pid)
        sid = await _jogar_farol(client, h, pid)
        xp1, runas1, sheet = _xp_runas(store, uid, pid)
        ganho = xp1 - xp0
        # O Guardião foi convencido sem luta (20 natural): 25% a menos de XP (pedido do Erick, 15/12, PR #227).
        # Fase 1e: a missão fechou em 5 turnos (cheio a partir de 8), e vale o menor dos dois cortes: 5/8 de 180.
        assert ganho >= 112  # o Chamado do Poço pode somar o dele no mesmo turno
        mundo1 = store.saga_memory(uid, sid)["mundo"]
        assert mundo1["turnosHeroi"] == 5
        assert mundo1["xpGanho"] == 112
        assert mundo1["inimigos"][0].get("convencido")
        assert runas1 - runas0 == 50
        assert sheet["conclusoesXp"]["farol-de-vespera"] == 1

        sid2 = await _jogar_farol(client, h, pid)
        xp2, runas2, sheet = _xp_runas(store, uid, pid)
        mundo2 = store.saga_memory(uid, sid2)["mundo"]
        assert mundo2["xpGanho"] == 56  # repetição: metade de 112 (o herói, no nível 1, ainda está na faixa E)
        assert runas2 - runas1 == 25
        assert sheet["conclusoesXp"]["farol-de-vespera"] == 2
        assert any("reduzido por" in (e.get("titulo") or "") for e in mundo2["eventos"])
        assert any("missão curta demais: 5 turnos jogados" in (e.get("titulo") or "") for e in mundo2["eventos"])
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_heroi_alto_ganha_um_quarto_no_farol(tmp_path, dados_no_maximo):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "prog_alto")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        store = app.state.store
        uid = store.user_by_username("prog_alto").id
        personagem = store.get_character(uid, pid)
        personagem.sheet = {**(personagem.sheet or {}), "nivel": 6, "xp": XP_BY_LEVEL[5]}
        store.update_character_sheet(personagem)
        sid = await _jogar_farol(client, h, pid)
        assert store.saga_memory(uid, sid)["mundo"]["xpGanho"] == 28  # um quarto de 112 (5 turnos de 8)
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_noite_em_grupo_paga_pelo_nivel_de_cada_heroi(tmp_path):
    from test_grande_contencao import Clock, _comecar, gravar, mundo, rodada
    from test_grande_contencao import SHEET as FICHA_GRUPO

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for nome in ("rizzo", "sasa", "teemo"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            c = (await client.post("/api/personagens", headers=h, json={**FICHA_GRUPO, "nome": nome.title()})).json()
            p[nome] = {"h": h, "c": c["id"], "uid": app.state.store.user_by_token(token).id}
        store = app.state.store
        # Teemo já está no nível 6: a noite de rank D paga só um quarto para ele.
        teemo = store.get_character(p["teemo"]["uid"], p["teemo"]["c"])
        teemo.sheet = {**(teemo.sheet or {}), "nivel": 6, "xp": XP_BY_LEVEL[5]}
        store.update_character_sheet(teemo)
        antes = {n: int(store.get_character(p[n]["uid"], p[n]["c"]).sheet.get("xp") or 0) for n in p}
        nivel_antes = {n: int(store.get_character(p[n]["uid"], p[n]["c"]).sheet.get("nivel") or 1) for n in p}
        gid, _m = await _comecar(client, p)
        w, dados, _a = mundo(app, gid)
        store._db.execute("UPDATE grupos SET ato = 2 WHERE id = ?", (gid,))
        w.update(objetivoStatus="concluida", recompensaElegivel=True)
        gravar(app, gid, w, dados)
        fim = await rodada(client, p, gid)
        assert fim["resultado"] == "vitoria"
        ganhos = {n: int(store.get_character(p[n]["uid"], p[n]["c"]).sheet.get("xp") or 0) - antes[n] for n in p}
        # Fase 1e: a noite fechou numa rodada só (cheio a partir de 10): cada herói recebe o piso de 25%.
        assert ganhos["rizzo"] == ganhos["sasa"] == P.recompensa_de_conclusao("D", "grupo", nivel_antes["rizzo"], turnos=1)["xp"]
        assert ganhos["rizzo"] == P.XP_POR_RANK["D"] * 2 // 4
        assert ganhos["teemo"] == round(P.XP_POR_RANK["D"] * 2 * 0.25 * 0.25)
    app.state.store.close()
