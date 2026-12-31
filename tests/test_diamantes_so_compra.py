"""Cartão 128, trava da regra do Erick: Diamante só vem de dinheiro real (compra na Loja) ou do administrador.

Concluir missão, a Prova da Guilda, contrato, escolta, ato de saga ou noite em grupo não muda o saldo de Diamantes
da conta; as Runas sobem como antes. Antes desta trava, toda conclusão pagava +5 (+10 no ato de saga) pela mesma
função (`app.wallet.pagar_recompensa`): Prova 5 → 10 e Feira das Horas Vagas 10 → 15 em produção (25/12).

Quem quiser abrir uma fonte nova de Diamante precisa mudar este arquivo de propósito, com a decisão do Erick.
"""

import ast
from pathlib import Path

import httpx
import pytest

from app.carteira_admin import conceder_diamantes
from app.missions import mission_by_id
from app.sagas import ATO_1
from app.db import Store
from app.wallet import RECOMPENSAS, estornar_diamantes_de_missao, pagar_recompensa
from tests.test_fase0_missao_farol import dados_no_maximo  # noqa: F401 (fixture)
from tests.test_fase1d_campanha_frente_a import _comecar, _vencer_noite, mesa  # noqa: F401 (fixture)
from tests.test_guilda_jornada import FICHA, Jornada, _fala

SALDO_COMPRADO = 7  # a conta já tem Diamantes (de compra ou do administrador): o teste vê que nada entra nem sai


def _diamantes(store, user_id):
    return store.wallet_balance("conta", user_id, "diamantes")


def _lancamentos_de_diamante(store, user_id):
    with store.transaction() as db:
        return [tuple(r) for r in db.execute(
            "SELECT source_type, amount FROM wallet_transactions WHERE owner_id = ? AND currency = 'diamantes'"
            " ORDER BY created_at", (user_id,)).fetchall()]


# ------------------------------------------------------------------ nível da carteira (o caminho comum)
@pytest.mark.parametrize("tipo, origem", [("missao", "missao"), ("saga", "missao"), ("missao", "grupo")])
def test_pagar_recompensa_credita_so_runas(tmp_path, tipo, origem):
    store = Store(str(tmp_path / "rpg.sqlite"))
    try:
        pago = pagar_recompensa(store, character_id="p1", tipo=tipo, missao_id="m1", now=10, origem=origem)
        assert pago["runas"] == RECOMPENSAS[tipo]["runas"] == store.wallet_balance("personagem", "p1", "runas", 11)
        assert set(pago["valores"]) == {"runas"} and "diamantes" not in pago
        with store.transaction() as db:
            assert db.execute("SELECT COUNT(*) FROM wallet_transactions WHERE currency = 'diamantes'").fetchone()[0] == 0
            chaves = [r[0] for r in db.execute("SELECT idempotency_key FROM wallet_transactions").fetchall()]
        assert chaves == ["recompensa:missao:m1"]  # a chave das Runas é a mesma de antes
    finally:
        store.close()


def test_tabela_de_recompensa_nao_tem_diamante():
    assert RECOMPENSAS and all(set(valores) == {"runas"} for valores in RECOMPENSAS.values())


def test_lancamento_antigo_de_missao_fica_no_saldo_e_nao_se_repete(tmp_path):
    """Quem recebeu Diamante de missão antes do Cartão 128 não perde nada nem recebe de novo."""
    store = Store(str(tmp_path / "rpg.sqlite"))
    try:
        store.wallet_apply("conta", "u1", "diamantes", 5, reason="Recompensa de missão concluída", source_type="missao",
                           source_id="m1", key="recompensa:diamantes:m1", now=10)
        pagar_recompensa(store, character_id="p1", tipo="missao", missao_id="m1", now=11)
        pagar_recompensa(store, character_id="p1", tipo="missao", missao_id="m2", now=12)
        assert _diamantes(store, "u1") == 5
        assert _lancamentos_de_diamante(store, "u1") == [("missao", 5)]
    finally:
        store.close()


def _diamante_antigo_de_missao(store, user_id, missao_id, now):
    """O que o `pagar_recompensa` de antes do Cartão 128 gravava na conta (mesma chave, mesmo motivo)."""
    store.wallet_apply("conta", user_id, "diamantes", 5, reason="Recompensa de missão concluída", source_type="missao",
                       source_id=missao_id, key=f"recompensa:diamantes:{missao_id}", now=now)


def test_estorno_tira_so_o_diamante_de_missao_uma_vez(tmp_path):
    store = Store(str(tmp_path / "rpg.sqlite"))
    try:
        store.wallet_apply("conta", "u1", "diamantes", 7, reason="Compra", source_type="compra", key="compra:p1", now=1)
        _diamante_antigo_de_missao(store, "u1", "prova", 2)
        _diamante_antigo_de_missao(store, "u1", "feira", 3)
        _diamante_antigo_de_missao(store, "u2", "farol", 2)  # u2 gastou: saldo 3, deve 5
        store.wallet_apply("conta", "u2", "diamantes", -2, reason="Cosmético", source_type="cosmetico", key="c:u2", now=3)
        assert estornar_diamantes_de_missao(store, now=10) == {"u1": 10, "u2": 3}
        assert estornar_diamantes_de_missao(store, now=11) == {}
        assert (_diamantes(store, "u1"), _diamantes(store, "u2")) == (7, 0)
        assert _lancamentos_de_diamante(store, "u1")[-1] == ("correcao", -10)
    finally:
        store.close()


# ------------------------------------------------------------------ só compra e administrador creditam Diamante
PODEM_CREDITAR = {"pagamentos_store.py", "carteira_admin.py"}  # compra (Mercado Pago) e concessão do administrador


def _creditos_de_diamante(arquivo: Path):
    """Chamadas a `wallet_apply`/`_wallet_apply` com a moeda "diamantes" e valor que não é negativo à vista."""
    arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
    for no in ast.walk(arvore):
        if not (isinstance(no, ast.Call) and isinstance(no.func, ast.Attribute)
                and no.func.attr in {"wallet_apply", "_wallet_apply"}):
            continue
        args = list(no.args)
        moedas = [i for i, a in enumerate(args) if isinstance(a, ast.Constant) and a.value == "diamantes"]
        if not moedas:
            continue
        valor = args[moedas[0] + 1] if moedas[0] + 1 < len(args) else None
        debito = isinstance(valor, ast.UnaryOp) and isinstance(valor.op, ast.USub)
        if not debito:
            yield no.lineno


def test_so_compra_e_administrador_creditam_diamante():
    achados = {f"{arquivo.name}:{linha}" for arquivo in sorted(Path("app").rglob("*.py"))
               for linha in _creditos_de_diamante(arquivo) if arquivo.name not in PODEM_CREDITAR}
    assert not achados, f"crédito de Diamante fora da compra e do administrador: {sorted(achados)}"
    # A trava enxerga os créditos que existem (compra, devolução da contestação e concessão do administrador).
    permitidos = [linha for nome in PODEM_CREDITAR for linha in _creditos_de_diamante(Path("app") / nome)]
    assert len(permitidos) >= 3


def test_como_ganhar_diz_que_diamante_so_vem_de_compra():
    html = Path("static/index.html").read_text(encoding="utf-8")
    loja = Path("static/loja.js").read_text(encoding="utf-8")
    diamantes = Path("static/diamantes.js").read_text(encoding="utf-8")
    assert "Só se compram, na aba Diamantes, e valem para a conta toda. Jogar não dá Diamantes." in html
    for texto in (html, loja, diamantes):
        assert "vêm jogando" not in texto and "vêm só jogando" not in texto and "ganhar jogando" not in texto


# ------------------------------------------------------------------ jogando pela API (solo)
async def _concluir(j, pid, roteiro_id):
    """Joga a missão (contrato, rotina, ato de saga) até o fim, como o `Jornada.jogar`, achando qualquer roteiro."""
    roteiro = mission_by_id(roteiro_id)
    assert roteiro is not None, roteiro_id
    r = await j.client.post("/api/sagas", headers=j.h, json={"personagemId": pid, "roteiroId": roteiro_id})
    assert r.status_code == 200, (roteiro_id, r.text)
    url = f"/api/sagas/{r.json()['id']}/turnos"
    j.narrador.roteiro, j.narrador.feitos = roteiro, set()
    await j.turno(url, abertura=True)
    for i in range(30):
        r = await j.turno(url, texto=_fala(roteiro, j.narrador.feitos, i))
        j.narrador.feitos = {k for k, v in (r["mundo"].get("progressoConclusao") or {}).items() if v}
        if r["mundo"].get("objetivoStatus") == "concluida":
            return r
    raise AssertionError(f"{roteiro_id} não concluiu: {r['mundo'].get('progressoConclusao')}")


@pytest.mark.asyncio
async def test_concluir_missoes_pela_api_nao_mexe_nos_diamantes(tmp_path, dados_no_maximo):  # noqa: F811
    j = Jornada(tmp_path)
    store = j.app.state.store
    await j.entrar(cadastro=True)
    pid = (await j.client.post("/api/personagens", headers=j.h, json=FICHA)).json()["id"]
    uid = store.user_by_token(j.h["Authorization"].split(" ", 1)[1]).id
    conceder_diamantes(store, "lume_teste", SALDO_COMPRADO, "Saldo inicial do teste", chave="teste:saldo")

    def runas():
        return store.wallet_balance("personagem", pid, "runas")

    async def checar(nome, jogar):
        antes = runas()
        r = await jogar()
        mundo = (r or {}).get("mundo") or {}
        assert _diamantes(store, uid) == SALDO_COMPRADO, nome
        assert runas() > antes, nome
        assert "diamantesGanhos" not in mundo, nome
        assert not any("Diamante" in str(linha) for linha in mundo.get("ganhosDaConclusao") or []), nome
        assert (mundo.get("recompensa") or {}).get("diamantes") is None, nome

    try:
        # Missão genérica: o portão do jogador novo (Farol de Véspera), antes da Prova.
        await checar("farol", lambda: _concluir(j, pid, "farol-de-vespera"))
        j.narrador.roteiro = None

        # Prova da Guilda (5 → 10 em produção, 25/12).
        async def jogar_prova():
            await j.prova(pid)
            return None
        await checar("prova", jogar_prova)
        assert (await j.client.get(f"/api/personagens/{pid}/guilda", headers=j.h)).json()["rank"] == "E"

        # Contrato da Feira das Horas Vagas (10 → 15 em produção, 25/12).
        await checar("feira", lambda: _concluir(j, pid, "contrato-feira-horas-vagas"))

        # Escolta (rotina paga do quadro).
        quadro = (await j.client.get(f"/api/missoes?personagemId={pid}", headers=j.h)).json()["missoes"]
        rotinas = [m["id"] for m in quadro if m.get("rotina") and m.get("rotinaRestantesHoje", 0) > 0]
        escolta = next((m for m in rotinas if "escolta" in m), None) or rotinas[0]
        await checar(escolta, lambda: _concluir(j, pid, escolta))

        # Ato de saga (pagava +10).
        assert ATO_1.kind == "saga"
        await checar("ato de saga", lambda: _concluir(j, pid, ATO_1.id))

        assert _lancamentos_de_diamante(store, uid) == [("admin", SALDO_COMPRADO)]
    finally:
        await j.client.aclose()
        store.close()


@pytest.mark.asyncio
async def test_caso_jogado_conta_com_diamante_antigo_de_missao(tmp_path, dados_no_maximo):  # noqa: F811
    """O caso da Sol (29/12): a conta tinha jogado Prova e Feira antes do #561 (+5 e +5 no extrato). Jogar de novo não
    mexe nos Diamantes, Runas e XP sobem; o estorno deixa só o comprado."""
    j = Jornada(tmp_path)
    store = j.app.state.store
    await j.entrar(cadastro=True)
    pid = (await j.client.post("/api/personagens", headers=j.h, json=FICHA)).json()["id"]
    uid = store.user_by_token(j.h["Authorization"].split(" ", 1)[1]).id
    conceder_diamantes(store, "lume_teste", SALDO_COMPRADO, "Saldo inicial do teste", chave="teste:saldo")
    for missao in ("prova-de-25-12", "feira-de-25-12"):
        _diamante_antigo_de_missao(store, uid, missao, j.agora)
    saldo = SALDO_COMPRADO + 10

    def ficha():
        sheet = store.get_character(uid, pid).sheet
        return int(sheet.get("nivel") or 1), int(sheet.get("xp") or 0), store.wallet_balance("personagem", pid, "runas")

    async def checar(nome, jogar):
        nivel, xp, runas = ficha()
        await jogar()
        depois = ficha()
        assert _diamantes(store, uid) == saldo, nome
        assert depois[2] > runas and depois[:2] > (nivel, xp), nome

    try:
        await checar("farol", lambda: _concluir(j, pid, "farol-de-vespera"))
        j.narrador.roteiro = None
        await checar("prova", lambda: j.prova(pid))
        await checar("feira", lambda: _concluir(j, pid, "contrato-feira-horas-vagas"))
        assert estornar_diamantes_de_missao(store, now=j.agora) == {uid: 10}
        assert _diamantes(store, uid) == SALDO_COMPRADO
        carteira = (await j.client.get(f"/api/carteira?personagemId={pid}", headers=j.h)).json()
        assert carteira["diamantes"]["saldo"] == SALDO_COMPRADO
    finally:
        await j.client.aclose()
        store.close()


# ------------------------------------------------------------------ noite de campanha em grupo
@pytest.mark.asyncio
async def test_noite_em_grupo_nao_mexe_nos_diamantes(mesa):  # noqa: F811
    client, p, _clock, app = mesa
    store = app.state.store
    for nome in ("ana", "bia"):
        conceder_diamantes(store, nome, SALDO_COMPRADO, "Saldo inicial do teste", chave=f"teste:{nome}")
    runas_antes = {n: store.wallet_balance("personagem", p[n]["c"], "runas") for n in ("ana", "bia")}
    gid = await _comecar(client, p)
    fim = await _vencer_noite(client, p, app, gid)
    linhas = [m["texto"] for m in fim["mensagens"] if m["texto"].startswith("Recompensa de ")]
    assert len(linhas) == 2 and not any("Diamante" in t for t in linhas)
    for nome in ("ana", "bia"):
        assert _diamantes(store, p[nome]["uid"]) == SALDO_COMPRADO, nome
        assert store.wallet_balance("personagem", p[nome]["c"], "runas") > runas_antes[nome], nome
        assert _lancamentos_de_diamante(store, p[nome]["uid"]) == [("admin", SALDO_COMPRADO)], nome
