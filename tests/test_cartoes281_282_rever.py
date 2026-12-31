"""Cartões 281 e 282 (trio QA, 26/12): rever uma partida é ler o que ficou gravado.

281: o "Rever" do Histórico reabre a missão pelo GET da saga, que puxava a vida máxima e a barra de XP da ficha de
hoje (no fim do Farol, 88/300; no Rever depois da Prova, 268/300). A ordem das mensagens dependia do empate de
`created_at` (jogada e narração do turno gravam no mesmo segundo), sem desempate no PostgreSQL.

282: o XP da revelação saía só como total, sem as parcelas; o GET da saga cortava nas 200 mensagens mais novas e a
carteira nas 20 últimas entradas (as antigas de Diamantes sumiam).
"""

from __future__ import annotations

import copy

import pytest

from app.carteira_admin import conceder_diamantes
from app.db import Store
from app.recompensa import completar_xp, montar, parcelas_da_linha
from app.rever import gravar_retrato, progresso_gravado
from tests.test_diamantes_so_compra import _concluir
from tests.test_fase0_missao_farol import dados_no_maximo  # noqa: F401 (fixture)
from tests.test_guilda_jornada import FICHA, Jornada

LINHA_XP = "+45 XP: missão de rank E +45: reduzido por poucos turnos jogados (2 de 8 para o XP cheio) (o guardião deu +25 na luta)"


def _o_que_o_rever_mostra(saga: dict) -> dict:
    mundo = saga["mundo"]
    return {"mensagens": saga["mensagens"], "vida": mundo.get("vida"), "vidaMax": mundo.get("vidaMax"),
            "pe": mundo.get("pe"), "runas": mundo.get("runas"), "recompensa": mundo.get("recompensa"),
            "ganhos": mundo.get("ganhosDaConclusao"), "diario": mundo.get("diarioGuilda"),
            "progresso": (saga.get("detalhamentoFicha") or {}).get("progresso")}


# ------------------------------------------------------------------ 281: o Rever é idêntico ao fim, pela API
@pytest.mark.asyncio
async def test_rever_mostra_o_fim_gravado_mesmo_depois_do_heroi_mudar(tmp_path, dados_no_maximo):  # noqa: F811
    j = Jornada(tmp_path)
    store = j.app.state.store
    await j.entrar(cadastro=True)
    pid = (await j.client.post("/api/personagens", headers=j.h, json=FICHA)).json()["id"]
    try:
        fim = await _concluir(j, pid, "farol-de-vespera")
        sid = (await j.client.get("/api/sagas", headers=j.h)).json()[0]["id"]
        assert fim["mundo"]["fichaNoFim"]["xp"] == fim["mundo"]["recompensa"]["xp"]["total"]  # o retrato é o do fim
        logo_depois = _o_que_o_rever_mostra((await j.client.get(f"/api/sagas/{sid}", headers=j.h)).json())
        assert logo_depois["progresso"]["xp"] == fim["mundo"]["recompensa"]["xp"]["total"]
        assert [m["papel"] for m in logo_depois["mensagens"][:3]] == ["narrator", "player", "narrator"]

        # O herói segue a vida: joga a Prova (mais XP) e ganha PV máximo.
        j.narrador.roteiro = None
        await j.prova(pid)
        heroi = store.get_character(store.user_by_token(j.h["Authorization"].split(" ", 1)[1]).id, pid)
        assert int(heroi.sheet["xp"]) > logo_depois["progresso"]["xp"]
        heroi.sheet = {**heroi.sheet, "vidaMax": int(heroi.sheet.get("vidaMax") or 9) + 6}
        store.update_character_sheet(heroi)

        for _ in range(2):  # rever de novo e de novo: sempre o mesmo
            rever = _o_que_o_rever_mostra((await j.client.get(f"/api/sagas/{sid}", headers=j.h)).json())
            assert rever == logo_depois
    finally:
        await j.client.aclose()
        store.close()


def test_retrato_grava_uma_vez_so_e_so_quando_encerra():
    mundo = {"objetivoStatus": "ativa"}
    gravar_retrato(mundo, {"xp": 10, "nivel": 1, "vidaMax": 9})
    assert "fichaNoFim" not in mundo
    mundo["objetivoStatus"] = "concluida"
    gravar_retrato(mundo, {"xp": 88, "nivel": 1, "vidaMax": 9})
    gravar_retrato(mundo, {"xp": 900, "nivel": 3, "vidaMax": 21})  # depois do fim, nada reescreve
    assert mundo["fichaNoFim"] == {"nivel": 1, "xp": 88, "vidaMax": 9}
    assert progresso_gravado(mundo, {"xp": 900, "xpProximoNivel": 2700, "vidaPorNivel": 6})["xp"] == 88


def test_save_antigo_sem_retrato_usa_a_recompensa_e_sem_nada_nao_inventa_numero():
    antigo = {"objetivoStatus": "concluida", "recompensa": {"xp": {"total": 320}, "nivel": {"de": 1, "para": 2}}}
    p = progresso_gravado(antigo, {"xp": 5000, "xpProximoNivel": 6500, "vidaPorNivel": 6})
    assert (p["xp"], p["xpProximoNivel"], p["nivelSeguinte"], p["vidaPorNivel"]) == (320, 900, 3, 6)
    abandonada = {"objetivoStatus": "abandonada"}
    p = progresso_gravado(abandonada, {"xp": 5000, "xpProximoNivel": 6500, "vidaPorNivel": 6})
    assert "xp" not in p and p["vidaPorNivel"] == 6  # a barra some; o número de hoje não aparece


# ------------------------------------------------------------------ 281: ordem estável das mensagens
def _store(tmp_path) -> tuple[Store, str, str]:
    store = Store(str(tmp_path / "ordem.sqlite"))
    user, _token = store.create_user("ordem_teste", "segredo", 1, 7)
    character = store.create_character(user.id, "Herói", "origem", "classe", "conceito", {}, 1)
    return store, user.id, store.create_saga(user.id, character, {}, 1)["id"]


def _turno(store, user_id, saga_id, n, now):
    store.save_turn(user_id=user_id, saga_id=saga_id, player_text=f"ação {n}", narrative=f"🎲 resultado {n}", world={},
                    summary="", title="t", route="r", model="m", estimated_prompt_tokens=0,
                    estimated_completion_tokens=0, provider_prompt_tokens=None, provider_completion_tokens=None, now=now)


def test_turnos_no_mesmo_segundo_releem_na_ordem_em_que_foram_jogados(tmp_path):
    store, uid, sid = _store(tmp_path)
    try:
        for n in range(1, 6):
            _turno(store, uid, sid, n, now=1_800_000_000)  # tudo no mesmo segundo
        textos = [m["texto"] for m in store.get_saga(uid, sid)["mensagens"]]
        assert textos == [t for n in range(1, 6) for t in (f"ação {n}", f"🎲 resultado {n}")]
        assert [m["content"] for m in store.saga_memory(uid, sid)["mensagens"]] == textos  # o narrador lê igual
    finally:
        store.close()


def test_linhas_antigas_sem_seq_poem_a_jogada_antes_da_narracao(tmp_path):
    store, uid, sid = _store(tmp_path)
    try:
        with store._lock, store._db:  # gravadas antes do seq, e o banco devolvendo a narração primeiro
            for i, (role, texto) in enumerate((("narrator", "🎲 resultado 1"), ("player", "ação 1"))):
                store._db.execute("INSERT INTO messages (id, saga_id, role, content, created_at) VALUES (?, ?, ?, ?, ?)",
                                  (f"m{i}", sid, role, texto, 1_700_000_000))
        _turno(store, uid, sid, 2, now=1_700_000_005)
        assert [m["texto"] for m in store.get_saga(uid, sid)["mensagens"]] == [
            "ação 1", "🎲 resultado 1", "ação 2", "🎲 resultado 2"]
    finally:
        store.close()


# ------------------------------------------------------------------ 282: nada antigo some
def test_rever_traz_a_partida_inteira_sem_corte_das_200(tmp_path):
    store, uid, sid = _store(tmp_path)
    try:
        for n in range(1, 131):
            _turno(store, uid, sid, n, now=1_800_000_000 + n)
        mensagens = store.get_saga(uid, sid)["mensagens"]
        assert len(mensagens) == 260
        assert mensagens[0]["texto"] == "ação 1" and mensagens[-1]["texto"] == "🎲 resultado 130"
    finally:
        store.close()


@pytest.mark.asyncio
async def test_carteira_traz_todas_as_entradas_de_diamantes(tmp_path):
    j = Jornada(tmp_path)
    store = j.app.state.store
    await j.entrar(cadastro=True)
    try:
        for n in range(1, 26):
            j.agora += 1
            conceder_diamantes(store, "lume_teste", 1, f"Entrada {n}", chave=f"teste:{n}")
        historico = (await j.client.get("/api/carteira", headers=j.h)).json()["diamantes"]["historico"]
        assert len(historico) == 25
        assert historico[0]["reason"] == "Entrada 25" and historico[-1]["reason"] == "Entrada 1"
    finally:
        await j.client.aclose()
        store.close()


# ------------------------------------------------------------------ 282: XP itemizado
def test_conclusao_grava_o_xp_por_parcela_e_o_guardiao_a_parte():
    mundo = {"inventario": [], "runas": 50, "xpGuardiao": 25,
             "xpParcelas": [{"rotulo": "Missão de rank E", "xp": 45}, {"rotulo": "Chamado do Poço", "xp": 10}]}
    r = montar(mundo, {"xp": 43, "nivel": 1}, {"xp": 98, "nivel": 1}, {"runas": 50}, inventario_antes=[])
    assert r["xp"]["ganho"] == 55
    assert r["xp"]["parcelas"] == [{"rotulo": "Missão de rank E", "xp": 45}, {"rotulo": "Chamado do Poço", "xp": 10}]
    assert sum(p["xp"] for p in r["xp"]["parcelas"]) == r["xp"]["ganho"]
    assert r["xp"]["naLuta"] == {"rotulo": "Guardião vencido", "xp": 25}


def test_parcela_de_outra_fonte_entra_para_a_soma_fechar():
    mundo = {"inventario": [], "runas": 0, "xpParcelas": [{"rotulo": "Missão de rank E", "xp": 45}]}
    r = montar(mundo, {"xp": 0}, {"xp": 60}, {"runas": 0}, inventario_antes=[])
    assert r["xp"]["parcelas"] == [{"rotulo": "Missão de rank E", "xp": 45}, {"rotulo": "Outros ganhos da conclusão", "xp": 15}]


def test_save_antigo_le_as_parcelas_da_linha_gravada_sem_recalcular():
    assert parcelas_da_linha(LINHA_XP) == ([{"rotulo": "Missão de rank E", "xp": 45}], 25)
    assert parcelas_da_linha("+40 XP: missão de rank E +30 · Chamado do Poço +10") == (
        [{"rotulo": "Missão de rank E", "xp": 30}, {"rotulo": "Chamado do Poço", "xp": 10}], 0)
    antigo = {"objetivoStatus": "concluida", "ganhosDaConclusao": [LINHA_XP, "+50 Runas (já na carteira: 50)"],
              "recompensa": {"xp": {"ganho": 45, "antes": 43, "total": 88, "motivo": "poucos turnos"}}}
    gravado = copy.deepcopy(antigo)
    completar_xp(antigo)
    assert antigo["recompensa"]["xp"]["parcelas"] == [{"rotulo": "Missão de rank E", "xp": 45}]
    assert antigo["recompensa"]["xp"]["naLuta"] == {"rotulo": "Guardião vencido", "xp": 25}
    assert {k: v for k, v in antigo["recompensa"]["xp"].items() if k not in {"parcelas", "naLuta"}} == gravado["recompensa"]["xp"]
    # A linha que não fecha com o ganho gravado não vira parcela (nada inventado).
    torto = copy.deepcopy(gravado)
    torto["recompensa"]["xp"]["ganho"] = 50
    completar_xp(torto)
    assert "parcelas" not in torto["recompensa"]["xp"]
