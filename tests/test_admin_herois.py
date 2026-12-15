"""Painel ADM: abas Heróis e Balanceamento, ficha completa e tempo jogado.

Só admin lê; nada muda; nada secreto nem id interno sai; os alertas de progressão e de ritmo apontam
quem está fora do esperado para o nível e o tempo jogado.
"""

import json

import httpx
import pytest

from app.admin_herois import RITMO_MIN_SEGUNDOS, alertas_progressao
from app.config import Settings
from app.engine.math import XP_BY_LEVEL
from app.factory import create_app
from app.presenca import TEMPO_MAX_ENTRE_SINAIS, Presenca

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}
SEGREDOS = ("senha", "segredo", "password", "hash", "token", "email", "e-mail", "pbkdf2", "user_id", "userid", "$")


def _app(tmp_path, now=None):
    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                               admin_usuarios=("erick",)), now=now)


async def _conta(http, usuario):
    token = (await http.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})).json()["token"]
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


async def _heroi(http, headers, nome="Lia", classe="espadachim", raca="humano"):
    body = {"nome": nome, "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": classe.title(),
            "classe": classe, "raca": raca, "atributos": dict(ATTRS), "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    r = await http.post("/api/personagens", headers=headers, json=body)
    assert r.status_code == 200, r.text
    return r.json()["id"]


def _mudar_ficha(store, usuario, heroi, **campos):
    ch = store.get_character(store.user_by_username(usuario).id, heroi)
    ch.sheet = {**(ch.sheet or {}), **campos}
    store.update_character_sheet(ch)
    return ch


def _foto(store):
    """Tudo o que o painel poderia mudar. Antes, o jogo carrega cada herói uma vez (a leitura normal acerta
    fichas antigas e grava), como já teria acontecido ao jogar."""
    store.admin_herois(ocultar_teste=False)
    with store._lock:
        return [store._db.execute(f"SELECT * FROM {t} ORDER BY rowid").fetchall()
                for t in ("characters", "sagas", "wallets", "users", "fights")]


@pytest.mark.asyncio
async def test_so_admin_le_herois_e_balanceamento(tmp_path):
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        await _conta(http, "erick")
        lia = await _conta(http, "lia")
        await _heroi(http, lia)
        for rota in ("/api/admin/herois", "/api/admin/balanceamento"):
            http.cookies.clear()
            assert (await http.get(rota)).status_code == 401
            negado = await http.get(rota, headers=lia)
            assert negado.status_code == 403 and "Lia" not in negado.text
    app.state.store.close()


@pytest.mark.asyncio
async def test_lista_de_herois_com_filtros_sem_segredo_e_sem_mudar_nada(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        erick = await _conta(http, "erick")
        lia = await _conta(http, "lia")
        bia = await _conta(http, "bia")
        teste = await _conta(http, "novato_solo01")  # nasce marcada como conta de teste
        id_lia = await _heroi(http, lia, "Lia")
        await _heroi(http, bia, "Bia", classe="furioso", raca="feral")
        await _heroi(http, teste, "Teste")
        antes = _foto(store)
        r = await http.get("/api/admin/herois", headers=erick)
        assert r.status_code == 200, r.text
        assert r.headers["cache-control"] == "no-store"
        assert _foto(store) == antes  # só leitura
        dados = r.json()
        assert {h["nome"] for h in dados["herois"]} == {"Lia", "Bia"}  # a conta de teste fica de fora
        lia_linha = next(h for h in dados["herois"] if h["nome"] == "Lia")
        assert lia_linha["conta"] == "lia" and lia_linha["classe"] == "Espadachim" and lia_linha["raca"] == "Humano"
        assert lia_linha["nivel"] == 1 and lia_linha["faixa"] == "E" and lia_linha["vidaMax"] > 0 and lia_linha["ca"] > 0
        assert lia_linha["atributos"]["agilidade"] == 16 and lia_linha["segundos"] == 0
        # Ficha nova e certa: só a escolha do Estilo de Luta, que a criação pela API não faz, aparece.
        assert lia_linha["alertas"] == ["Escolha de habilidade pendente: Estilo de Luta."]
        assert {"id": "furioso", "nome": "Furioso"} in dados["opcoes"]["classes"]
        texto = r.text.lower()
        for palavra in SEGREDOS:
            assert palavra not in texto, palavra
        assert id_lia not in r.text and store.user_by_username("lia").id not in r.text

        so_furioso = (await http.get("/api/admin/herois?classe=furioso", headers=erick)).json()
        assert [h["nome"] for h in so_furioso["herois"]] == ["Bia"]
        assert [h["nome"] for h in (await http.get("/api/admin/herois?raca=humano", headers=erick)).json()["herois"]] == ["Lia"]
        assert [h["nome"] for h in (await http.get("/api/admin/herois?busca=BI", headers=erick)).json()["herois"]] == ["Bia"]
        com_teste = (await http.get("/api/admin/herois?ocultarTeste=0&ordem=nome&direcao=asc", headers=erick)).json()
        assert [h["nome"] for h in com_teste["herois"]] == ["Bia", "Lia", "Teste"]
        assert (await http.get("/api/admin/herois?ordem=senha", headers=erick)).status_code == 400
        assert (await http.get("/api/admin/herois?direcao=x", headers=erick)).status_code == 400
        assert (await http.get("/api/admin/herois?pagina=x", headers=erick)).status_code == 400
    store.close()


@pytest.mark.asyncio
async def test_alertas_de_progressao_aparecem_na_lista_e_na_ficha(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        erick = await _conta(http, "erick")
        lia = await _conta(http, "lia")
        heroi = await _heroi(http, lia, "Lia")
        ch = store.get_character(store.user_by_username("lia").id, heroi)
        assert alertas_progressao(ch) == ["Escolha de habilidade pendente: Estilo de Luta."]
        # Nível 3 sem subclasse: os marcos da subclasse não existem.
        ch = _mudar_ficha(store, "lia", heroi, nivel=3, xp=900)
        assert any(a.startswith("Sem subclasse no nível 3") for a in alertas_progressao(ch))
        # Com subclasse, o marco de nível 3 sumido da ficha aparece como falta (a leitura do jogo o repõe, então
        # aqui a ficha é a da memória).
        ch.sheet = {**ch.sheet, "subclasse": "Lâmina Campeã",
                    "marcosSaga": [m for m in ch.sheet.get("marcosSaga") or [] if int(m.get("nivel") or 0) != 3]}
        assert any(a.startswith("Habilidade do nível que falta: Golpe de Especialista (nível 3)")
                   for a in alertas_progressao(ch))
        # XP que já dá outro nível e melhoria de atributo pendente, gravados.
        ch = _mudar_ficha(store, "lia", heroi, nivel=3, xp=99999, pendente=True, subclasse="Lâmina Campeã")
        alertas = alertas_progressao(ch)
        assert any(a.startswith("XP 99999 já dá o nível") for a in alertas)
        assert "Melhoria de atributo pendente." in alertas

        dados = (await http.get("/api/admin/herois?soAlertas=1", headers=erick)).json()
        assert [h["nome"] for h in dados["herois"]] == ["Lia"] and dados["comAlerta"] == 1
        assert (await http.get("/api/admin/herois?ordem=alertas", headers=erick)).json()["herois"][0]["nome"] == "Lia"
        # O mesmo alerta na ficha completa da conta, com a trilha, as técnicas, o baú e a atividade.
        r = await http.get("/api/admin/contas/lia/fichas", headers=erick)
        f = r.json()["fichas"][0]
        assert "Melhoria de atributo pendente." in f["alertas"]
        assert f["faixa"] == "D" and isinstance(f["trilha"], list) and "deckLimite" in f
        assert {"nome", "base", "raca", "origem", "classe", "outros"} <= set(f["origemAtributos"][0])
        assert f["segundos"] == 0 and f["aventuras"] == 0 and f["criadoEm"] > 0
        assert r.json()["conta"]["segundos"] == 0
        assert heroi not in r.text
    store.close()


@pytest.mark.asyncio
async def test_ritmo_marca_quem_sobe_rapido_ou_devagar_demais(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        erick = await _conta(http, "erick")
        # Quatro heróis no nível 3 com 2 h de aventura (1 nível por hora), um no 17 com as mesmas 2 h (rápido)
        # e um no nível 2 com 20 h (devagar).
        niveis = {"Ana": 3, "Bel": 3, "Cid": 3, "Dan": 3, "Eva": 17, "Fia": 2}
        for nome, nivel in niveis.items():
            heroi = await _heroi(http, await _conta(http, nome.lower()), nome)
            _mudar_ficha(store, nome.lower(), heroi, nivel=nivel, xp=XP_BY_LEVEL[nivel - 1])
            with store.transaction() as db:
                db.execute("UPDATE characters SET segundos_jogados = ? WHERE id = ?",
                           (7200 if nome != "Fia" else 72000, heroi))
        dados = (await http.get("/api/admin/herois?ordem=nome&direcao=asc", headers=erick)).json()
        assert dados["ritmo"]["base"] == "tempo" and dados["ritmo"]["herois"] == 6
        por_nome = {h["nome"]: h for h in dados["herois"]}
        assert any(a.startswith("Subiu rápido") for a in por_nome["Eva"]["alertas"])
        assert any(a.startswith("Subindo devagar") for a in por_nome["Fia"]["alertas"])
        assert not any(a.startswith(("Subiu", "Subindo")) for a in por_nome["Ana"]["alertas"])
        assert por_nome["Ana"]["ritmo"] == 1.0
    store.close()


@pytest.mark.asyncio
async def test_balanceamento_tem_medias_por_classe_raca_e_faixa_com_lutas(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        erick = await _conta(http, "erick")
        lia = await _conta(http, "lia")
        bia = await _conta(http, "bia")
        await _heroi(http, lia, "Lia")
        await _heroi(http, await _conta(http, "leo"), "Leo")
        await _heroi(http, bia, "Bia", classe="furioso", raca="feral")
        lia_id = store.user_by_username("lia").id
        for resultado in ("jogador", "jogador", "jogador", "oponente"):
            store.record_fight(lia_id, {"racaId": "humano", "classeId": "espadachim", "nivel": 1}, "Boneco", resultado, "treino", 1)
        antes = _foto(store)
        r = await http.get("/api/admin/balanceamento", headers=erick)
        assert r.status_code == 200 and _foto(store) == antes
        dados = r.json()
        assert dados["herois"] == 3
        espadachim = next(c for c in dados["porClasse"] if c["id"] == "espadachim")
        assert espadachim["herois"] == 2 and espadachim["nivelMedio"] == 1.0
        assert espadachim["lutas"] == 4 and espadachim["vitoriasPct"] == 75
        assert espadachim["atributos"]["agilidade"] == 16.0
        feral = next(c for c in dados["porRaca"] if c["id"] == "feral")
        assert feral["herois"] == 1 and feral["lutas"] == 0 and feral["vitoriasPct"] is None
        assert [f["id"] for f in dados["porFaixa"]] == ["E"]
        for palavra in SEGREDOS:
            assert palavra not in r.text.lower(), palavra
    store.close()


def test_presenca_soma_o_tempo_entre_sinais_e_a_aventura():
    p = Presenca()
    p.sinal("u", 1000, {"tela": "cidade"})
    p.sinal("u", 1030, {"tela": "aventura", "sagaId": "s1"})  # os 30 s anteriores foram na cidade
    p.sinal("u", 1060, {"tela": "aventura", "sagaId": "s1"})
    p.sinal("u", 1160, {"tela": "aventura", "sagaId": "s1"})  # 100 s parado conta só o teto
    assert p.colher("u") == (30 + 30 + TEMPO_MAX_ENTRE_SINAIS, {"s1": 30 + TEMPO_MAX_ENTRE_SINAIS})
    assert p.colher("u") == (0, {})
    p.sinal("u", 5000, {"tela": "cidade"})  # sessão nova depois de uma pausa: a pausa não conta
    assert p.colher("u") == (0, {})
    p.sinal("u", 5030, {"tela": "cidade"})
    assert p.sair("u") == (30, {})
    assert p.sair("u") == (0, {}) and p.colher("ninguem") == (0, {})


@pytest.mark.asyncio
async def test_tempo_jogado_vai_para_a_conta_e_para_o_heroi_da_aventura(tmp_path):
    relogio = {"t": 1_800_000_000}
    app = _app(tmp_path, now=lambda: relogio["t"])
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        erick = await _conta(http, "erick")
        lia = await _conta(http, "lia")
        bia = await _conta(http, "bia")
        heroi = await _heroi(http, lia, "Lia")
        saga_id = (await http.post("/api/sagas", headers=lia, json={"personagemId": heroi})).json()["id"]
        for _ in range(12):  # 6 minutos na aventura, um sinal a cada 30 s
            await http.post("/api/presenca", headers=lia, json={"tela": "aventura", "sagaId": saga_id})
            await http.post("/api/presenca", headers=bia, json={"tela": "aventura", "sagaId": saga_id})  # a saga não é dela
            relogio["t"] += 30
        await http.post("/api/sair", headers=lia)  # o que faltava gravar vai no Sair
        with store._lock:
            conta = store._db.execute("SELECT segundos_jogados FROM users WHERE username = 'lia'").fetchone()[0]
            do_heroi = store._db.execute("SELECT segundos_jogados FROM characters WHERE id = ?", (heroi,)).fetchone()[0]
        assert conta == 11 * 30 and do_heroi == 11 * 30
        f = (await http.get("/api/admin/contas/lia/fichas", headers=erick)).json()
        assert f["conta"]["segundos"] == 330 and f["fichas"][0]["segundos"] == 330 and f["fichas"][0]["aventuras"] == 1
        linha = (await http.get("/api/admin/herois", headers=erick)).json()["herois"][0]
        assert linha["segundos"] == 330 and linha["contaSegundos"] == 330
    store.close()


def test_tempo_numa_saga_de_outra_conta_nao_vai_para_heroi_nenhum(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    store.somar_tempo_jogado("ninguem", 0, {})  # nada a gravar
    store.somar_tempo_jogado("ninguem", 30, {"saga-que-nao-existe": 30})
    with store._lock:
        assert store._db.execute("SELECT COALESCE(SUM(segundos_jogados), 0) FROM characters").fetchone()[0] == 0
    assert store.admin_atividade([]) == {}
    assert RITMO_MIN_SEGUNDOS == 1800
    assert json.dumps(store.admin_lutas()) == "[]"
    store.close()
