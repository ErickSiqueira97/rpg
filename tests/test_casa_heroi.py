"""Casa do Herói (Cartão 120, Missão 33 da Astra): camadas e cômodos por Runas, teto 32.000, vagas de bestas
0→1→2→3 (Mansão sem 4ª), Barraco grátis depois da 1ª missão e visita opt-in só leitura."""

import json
import uuid

import httpx
import pytest

from app import bestiario, casa
from app.config import Settings
from app.factory import create_app

ATTRS = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}


# ----------------------------------------------------------------------------- regras puras
def test_numeros_do_desenho_e_teto_de_32000():
    assert [c.custo for c in casa.CAMADAS] == [0, 4000, 8000, 12000]
    assert casa.custo_total_camadas() == 24000
    assert {c.id: sum(c.custos) for c in casa.COMODOS} == {
        "trofeus": 2000, "galeria": 1500, "estandarte": 1000, "jardim": 1500, "oficina": 2000}
    assert casa.custo_total_comodos() == 8000
    assert casa.custo_total_camadas() + casa.custo_total_comodos() == casa.TETO_RUNAS == 32000
    completo = {c.id: casa.NIVEL_MAX_COMODO for c in casa.COMODOS}
    assert casa.gasto(3, completo) == casa.TETO_RUNAS


def test_vagas_de_bestas_por_camada_e_mansao_sem_quarta():
    assert [casa.vagas(i) for i in range(len(casa.CAMADAS))] == [0, 1, 2, 3]
    assert casa.vagas(99) == 3 and casa.VAGAS_MAX == 3


def test_trava_de_rank_das_bestas():
    assert casa.pode_adestrar("E", "E") and casa.pode_adestrar("C", "B")
    assert not casa.pode_adestrar("S", "C")
    assert casa.pode_adestrar(None, None) and not casa.pode_adestrar("D", None)  # sem rank = E


# ----------------------------------------------------------------------------- pela API
@pytest.fixture
def app(tmp_path):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    yield application
    application.state.store.close()


@pytest.fixture
async def client(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        yield http


async def _heroi(client, nome="casa"):
    token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    body = {"nome": "Lia", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Espadachim",
            "classe": "espadachim", "raca": "humano", "atributos": dict(ATTRS), "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    pid = (await client.post("/api/personagens", headers=headers, json=body)).json()["id"]
    return headers, pid


def _concluir_missao(store, pid):
    with store.transaction() as db:
        uid = db.execute("SELECT user_id FROM characters WHERE id = ?", (pid,)).fetchone()["user_id"]
        db.execute("INSERT INTO sagas (id, user_id, character_id, title, world_json, summary, created_at, updated_at) "
                   "VALUES (?, ?, ?, 'Missão', ?, '', 1, 1)",
                   (str(uuid.uuid4()), uid, pid, json.dumps({"objetivoStatus": "concluida"})))


def _runas(store, pid, valor):
    store.wallet_apply("personagem", pid, "runas", valor, reason="teste", source_type="teste",
                       key=f"teste:{uuid.uuid4()}", now=1)


def _ficha(store, pid):
    with store.transaction() as db:
        row = db.execute("SELECT sheet_json, satchel_json FROM characters WHERE id = ?", (pid,)).fetchone()
    return row["sheet_json"], row["satchel_json"]


def _diamantes(store, pid):
    with store.transaction() as db:
        uid = db.execute("SELECT user_id FROM characters WHERE id = ?", (pid,)).fetchone()["user_id"]
    return store.wallet_balance("conta", uid, "diamantes")


@pytest.mark.asyncio
async def test_barraco_gratis_so_depois_da_primeira_missao(client, app):
    headers, pid = await _heroi(client)
    antes = (await client.get(f"/api/casa/{pid}", headers=headers)).json()
    assert antes["temCasa"] is False and "primeira missão" in antes["condicao"]
    assert (await client.post(f"/api/casa/{pid}/melhorar", headers=headers, json={"alvo": "camada"})).status_code == 409
    _concluir_missao(app.state.store, pid)
    depois = (await client.get(f"/api/casa/{pid}", headers=headers)).json()
    assert depois["temCasa"] is True and depois["camada"]["id"] == "barraco"
    assert depois["runas"] == 0 and depois["gasto"] == 0  # presente, não compra
    assert depois["jardim"] == {"vagas": 0, "bestas": []} and depois["visitaAberta"] is False


@pytest.mark.asyncio
async def test_compra_de_camada_debita_runas_com_trava_de_saldo_e_teto(client, app):
    store = app.state.store
    headers, pid = await _heroi(client)
    _concluir_missao(store, pid)
    _runas(store, pid, 3999)
    sem = await client.post(f"/api/casa/{pid}/melhorar", headers=headers, json={"alvo": "camada"})
    assert sem.status_code == 400 and sem.json()["mensagem"] == "Faltam 1 Runas."
    _runas(store, pid, 1 + 8000 + 12000 + 500)
    diamantes = _diamantes(store, pid)
    vistas = []
    for esperado in ("casa_de_pedra", "salao", "mansao"):
        r = await client.post(f"/api/casa/{pid}/melhorar", headers=headers, json={"alvo": "camada", "preco": 1})
        assert r.status_code == 200, r.text
        vistas.append((r.json()["casa"]["camada"]["id"], r.json()["casa"]["runas"]))
    assert vistas == [("casa_de_pedra", 20500), ("salao", 12500), ("mansao", 500)]  # preço do cliente ignorado
    teto = await client.post(f"/api/casa/{pid}/melhorar", headers=headers, json={"alvo": "camada"})
    assert teto.status_code == 409 and store.wallet_balance("personagem", pid, "runas") == 500
    assert _diamantes(store, pid) == diamantes  # Diamante nunca entra


@pytest.mark.asyncio
async def test_comodo_por_nivel_liberado_pela_camada_e_casa_completa_custa_32000(client, app):
    store = app.state.store
    headers, pid = await _heroi(client)
    _concluir_missao(store, pid)
    _runas(store, pid, 40000)
    await client.get(f"/api/casa/{pid}", headers=headers)  # o Store completa a ficha ao ler o perfil (chamadoSemente)
    ficha_antes = _ficha(store, pid)[0]
    trancado = await client.post(f"/api/casa/{pid}/melhorar", headers=headers, json={"alvo": "comodo", "comodo": "galeria"})
    assert trancado.status_code == 409 and "Casa de Pedra" in trancado.json()["mensagem"]
    t1 = await client.post(f"/api/casa/{pid}/melhorar", headers=headers, json={"alvo": "comodo", "comodo": "trofeus"})
    assert t1.json()["feito"]["custo"] == 800 and t1.json()["casa"]["runas"] == 39200
    for _ in range(3):
        assert (await client.post(f"/api/casa/{pid}/melhorar", headers=headers, json={"alvo": "camada"})).status_code == 200
    for comodo in ("trofeus", "galeria", "galeria", "estandarte", "estandarte", "jardim", "jardim", "oficina", "oficina"):
        r = await client.post(f"/api/casa/{pid}/melhorar", headers=headers, json={"alvo": "comodo", "comodo": comodo})
        assert r.status_code == 200, r.text
    final = r.json()["casa"]
    assert final["gasto"] == casa.TETO_RUNAS == 32000 and final["runas"] == 8000
    assert all(c["nivel"] == 2 and c["proximoCusto"] is None for c in final["comodos"])
    assert final["proximaCamada"] is None
    mais = await client.post(f"/api/casa/{pid}/melhorar", headers=headers, json={"alvo": "comodo", "comodo": "jardim"})
    assert mais.status_code == 409 and store.wallet_balance("personagem", pid, "runas") == 8000
    assert _ficha(store, pid)[0] == ficha_antes  # prestígio: a ficha não muda (CA-33.009)


@pytest.mark.asyncio
async def test_clique_duplo_cobra_uma_vez(client, app):
    """A chave da carteira é fixa por degrau: repetir o mesmo degrau não desconta de novo."""
    store = app.state.store
    _headers, pid = await _heroi(client)
    with store.transaction() as db:
        uid = db.execute("SELECT user_id FROM characters WHERE id = ?", (pid,)).fetchone()["user_id"]
    _concluir_missao(store, pid)
    _runas(store, pid, 5000)
    casa.melhorar(store, uid, pid, "camada", "", 2)
    with store.transaction() as db:  # a casa volta um degrau (como se o 2º clique lesse o estado velho)
        db.execute("UPDATE casa_heroi SET camada = 0 WHERE personagem_id = ?", (pid,))
    casa.melhorar(store, uid, pid, "camada", "", 3)
    assert store.wallet_balance("personagem", pid, "runas") == 1000


@pytest.mark.asyncio
async def test_dois_cliques_na_mesma_melhoria_nao_compram_dois_degraus(client, app):
    """A tela manda o degrau que mostrava (`de`); o 2º clique encontra a casa já mudada e não compra o seguinte."""
    store = app.state.store
    headers, pid = await _heroi(client)
    _concluir_missao(store, pid)
    _runas(store, pid, 20000)
    corpo = {"alvo": "camada", "de": 0}
    primeiro = await client.post(f"/api/casa/{pid}/melhorar", headers=headers, json=corpo)
    segundo = await client.post(f"/api/casa/{pid}/melhorar", headers=headers, json=corpo)
    assert primeiro.status_code == 200 and segundo.status_code == 409 and segundo.json()["codigo"] == "mudou"
    assert store.wallet_balance("personagem", pid, "runas") == 16000
    assert (await client.get(f"/api/casa/{pid}", headers=headers)).json()["camada"]["id"] == "casa_de_pedra"


def _estudar(store, uid, rank):
    criatura = next(c for c in bestiario.COLECIONAVEIS if c.rank == rank)
    with store.transaction() as db:
        db.execute("INSERT INTO bestiario (user_id, criatura, encontrada_em, derrotada, estudada) VALUES (?, ?, 1, 1, 1)",
                   (uid, criatura.id))
    return criatura.id


@pytest.mark.asyncio
async def test_vagas_do_jardim_0_1_2_3_e_mansao_sem_quarta(client, app):
    store = app.state.store
    headers, pid = await _heroi(client)
    _concluir_missao(store, pid)
    _runas(store, pid, 24000)
    with store.transaction() as db:
        uid = db.execute("SELECT user_id FROM characters WHERE id = ?", (pid,)).fetchone()["user_id"]
    feras = []
    for c in [c for c in bestiario.COLECIONAVEIS if c.rank in (None, "E")][:4]:
        with store.transaction() as db:
            db.execute("INSERT INTO bestiario (user_id, criatura, encontrada_em, derrotada, estudada) "
                       "VALUES (?, ?, 1, 1, 1)", (uid, c.id))
        feras.append(c.id)
    acima = _estudar(store, uid, "S")
    vagas = []
    for degrau in range(4):
        dados = (await client.get(f"/api/casa/{pid}", headers=headers)).json()
        vagas.append(dados["jardim"]["vagas"])
        assert acima not in {b["id"] for b in dados["adestradas"]}  # acima do rank não é adestrada
        if degrau:
            r = await client.post(f"/api/casa/{pid}/jardim", headers=headers, json={"besta": feras[degrau - 1]})
            assert r.status_code == 200, r.text
        cheia = await client.post(f"/api/casa/{pid}/jardim", headers=headers, json={"besta": feras[3]})
        assert cheia.status_code == 409 and cheia.json()["codigo"] == "vagas"
        if degrau < 3:
            await client.post(f"/api/casa/{pid}/melhorar", headers=headers, json={"alvo": "camada"})
    assert vagas == [0, 1, 2, 3]
    final = (await client.get(f"/api/casa/{pid}", headers=headers)).json()
    assert final["camada"]["id"] == "mansao" and len(final["jardim"]["bestas"]) == 3
    rank_s = await client.post(f"/api/casa/{pid}/jardim", headers=headers, json={"acao": "soltar", "besta": feras[0]})
    assert len(rank_s.json()["jardim"]["bestas"]) == 2
    recusa = await client.post(f"/api/casa/{pid}/jardim", headers=headers, json={"besta": acima})
    assert recusa.status_code == 400


@pytest.mark.asyncio
async def test_visita_opt_in_so_leitura(client, app):
    store = app.state.store
    headers, pid = await _heroi(client, "dona")
    visitante, _outro = await _heroi(client, "visita")
    _concluir_missao(store, pid)
    _runas(store, pid, 5000)
    await client.post(f"/api/casa/{pid}/melhorar", headers=headers, json={"alvo": "comodo", "comodo": "trofeus"})
    fechada = await client.get(f"/api/casa/visita/{pid}", headers=visitante)
    assert fechada.status_code == 404  # vem fechada
    assert (await client.get(f"/api/casa/{pid}", headers=visitante)).status_code == 404  # não é dono
    assert (await client.post(f"/api/casa/{pid}/melhorar", headers=visitante, json={"alvo": "camada"})).status_code == 404
    aberta = await client.post(f"/api/casa/{pid}/visita", headers=headers, json={"aberta": True})
    assert aberta.json()["visitaAberta"] is True

    with store.transaction() as db:
        antes = (dict(db.execute("SELECT * FROM casa_heroi WHERE personagem_id = ?", (pid,)).fetchone()),
                 db.execute("SELECT COUNT(*) FROM wallet_transactions").fetchone()[0])
    vista = (await client.get(f"/api/casa/visita/{pid}", headers=visitante)).json()
    assert vista["visita"] is True and vista["dono"] == "dona" and vista["camada"]["id"] == "barraco"
    assert vista["trofeus"]["bestiario"]["paginas"] == 0 and vista["trofeus"]["torre"] == []
    for segredo in ("runas", "gasto", "adestradas", "proximaCamada", "visitaAberta", "mochila", "ficha"):
        assert segredo not in vista
    with store.transaction() as db:
        depois = (dict(db.execute("SELECT * FROM casa_heroi WHERE personagem_id = ?", (pid,)).fetchone()),
                  db.execute("SELECT COUNT(*) FROM wallet_transactions").fetchone()[0])
    assert antes == depois  # a visita não grava nada

    await client.post(f"/api/casa/{pid}/visita", headers=headers, json={"aberta": False})
    assert (await client.get(f"/api/casa/visita/{pid}", headers=visitante)).status_code == 404


@pytest.mark.asyncio
async def test_trofeus_so_do_ja_conquistado(client, app):
    store = app.state.store
    headers, pid = await _heroi(client)
    _concluir_missao(store, pid)
    _runas(store, pid, 1000)
    sem_quarto = (await client.get(f"/api/casa/{pid}", headers=headers)).json()
    assert sem_quarto["trofeus"] is None  # o Quarto de Troféus ainda não foi montado
    await client.post(f"/api/casa/{pid}/melhorar", headers=headers, json={"alvo": "comodo", "comodo": "trofeus"})
    with store.transaction() as db:
        uid = db.execute("SELECT user_id FROM characters WHERE id = ?", (pid,)).fetchone()["user_id"]
    _estudar(store, uid, "E")
    trofeus = (await client.get(f"/api/casa/{pid}", headers=headers)).json()["trofeus"]
    assert trofeus["bestiario"]["paginas"] == 1 and trofeus["bestiario"]["estudadas"] == 1
    assert trofeus["torre"] == []  # nenhum marco da Torre guardado ainda
