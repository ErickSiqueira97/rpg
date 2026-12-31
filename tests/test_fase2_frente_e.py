"""Fase 2, Frente E (onboarding e entrada): itens 25 a 27, um teste (ou mais) por item."""

import httpx
import pytest

from app import retorno
from app.config import Settings
from app.engine import prova
from app.factory import create_app
from app.herois_prontos import HEROIS
from app.items import ITEMS


def _app(tmp_path, **kw):
    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off", **kw))


async def _conta(client, nome, **extra):
    dados = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo", **extra})).json()
    return {"Authorization": f"Bearer {dados['token']}", "Accept": "application/json"}, dados


# ---------------------------------------------------------------- item 25: começar em 1 toque, com herói pronto
@pytest.mark.asyncio
async def test_item25_herois_prontos_um_por_via_viram_personagem_normal_e_abrem_a_primeira_cena(tmp_path):
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        dados = (await client.get("/api/herois-prontos")).json()
        assert [h["via"] for h in dados["herois"]] == ["Marcial", "Arcana", "Fé"]
        classes = []
        for n, heroi in enumerate(dados["herois"]):
            h, _ = await _conta(client, f"pronto{n}")
            ficha = (await client.post("/api/personagens", headers=h, json=heroi["ficha"])).json()
            classes.append(ficha["sheet"]["classeId"] if "sheet" in ficha else ficha["ficha"]["classeId"])
            # O mesmo toque segue para a primeira cena: cria a missão e já narra a abertura.
            saga = (await client.post("/api/sagas", headers=h, json={"personagemId": ficha["id"],
                                                                     "roteiroId": dados["missao"]})).json()
            abertura = await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
            assert abertura.status_code == 200 and abertura.json()["narrativa"]
        assert classes == ["espadachim", "grimorista", "devoto"]


def test_item25_ficha_pronta_e_a_mesma_que_a_criacao_manda():
    for heroi in HEROIS:
        assert set(heroi["ficha"]) >= {"nome", "origem", "origemId", "arquetipo", "classe", "atributos", "corpo"}
        assert sorted(heroi["ficha"]["atributos"].values()) == [8, 10, 12, 13, 14, 15]  # arranjo padrão


# ---------------------------------------------------------------- item 26: missão guiada curta com convite
def test_item26_prova_cabe_em_ate_seis_turnos_do_jogador():
    # Chegada (1) + teste (1) + Boneco (até RODADAS_BONECO) + decisão (1).
    assert 1 + 1 + prova.RODADAS_BONECO + 1 <= 6


async def _heroi_pronto_para_a_prova(tmp_path):
    from tests.test_guilda_jornada import FICHA, Jornada

    j = Jornada(tmp_path)
    await j.entrar(cadastro=True)
    pid = (await j.client.post("/api/personagens", headers=j.h, json=FICHA)).json()["id"]
    # Portão do jogador novo: a Prova só abre depois da primeira missão (feito do Farol gravado).
    from app import guilda

    store = j.app.state.store
    ficha = store.get_character(store.user_by_username("lume_teste").id, pid)
    ficha.sheet = guilda.registrar_feitos(ficha.sheet, [{"tipo": "missao", "id": "farol-de-vespera", "rank": "E"}], agora=1)
    store.update_character_sheet(ficha)
    j.narrador.roteiro = None
    return j, pid


async def _abrir_prova(j, pid):
    saga = (await j.client.post("/api/sagas", headers=j.h, json={"personagemId": pid, "roteiroId": prova.PROVA_ID})).json()
    url = f"/api/sagas/{saga['id']}/turnos"
    await j.turno(url, abertura=True)
    return url


async def _jogar_prova(j, url):
    """Chegada, teste, Boneco e decisão; devolve (último turno, turnos do jogador)."""
    turnos = 0
    for texto in ["Cumprimento Quitéria.", "Faço a tentativa.", *["Ataco o Boneco de Aferição com a espada."] * 3]:
        r = await j.turno(url, texto=texto)
        turnos += 1
        if r["mundo"]["progressoConclusao"].get("provaCombate"):
            break
    r = await j.turno(url, texto="Levanto a viga e protejo o recruta primeiro.")
    return r, turnos + 1


@pytest.mark.guilda
@pytest.mark.asyncio
async def test_item26_prova_termina_com_recompensa_e_convite_da_guilda(tmp_path):
    j, pid = await _heroi_pronto_para_a_prova(tmp_path)
    r, turnos = await _jogar_prova(j, await _abrir_prova(j, pid))
    assert r["mundo"]["objetivoStatus"] == "concluida" and turnos <= 6
    recompensa = r["mundo"]["recompensa"]
    assert recompensa["convite"].startswith("A Guilda do Arremate te recebe como Rank")
    assert recompensa["xp"]["ganho"] > 0


@pytest.mark.guilda
@pytest.mark.asyncio
async def test_cartao334_repeticao_da_prova_sem_cerimonia_e_sem_botao_das_missoes(tmp_path):
    # Duas Provas abertas antes de qualquer uma acabar: a trava de /api/sagas só olha a ficha na criação.
    j, pid = await _heroi_pronto_para_a_prova(tmp_path)
    primeira, segunda = await _abrir_prova(j, pid), await _abrir_prova(j, pid)
    r, _ = await _jogar_prova(j, primeira)
    # 1ª vez: a cerimônia (app.js liga em mundo.conviteGuilda) e o botão "Ver as missões" (recompensa.convite).
    assert r["mundo"]["conviteGuilda"]["rank"] and r["mundo"]["recompensa"]["convite"]
    r, _ = await _jogar_prova(j, segunda)
    assert r["mundo"]["objetivoStatus"] == "concluida"
    assert "conviteGuilda" not in r["mundo"] and r["mundo"]["recompensa"]["convite"] is None


# ---------------------------------------------------------------- item 27: retorno diário e convite de amigo
@pytest.mark.asyncio
async def test_item27_retorno_diario_uma_vez_por_dia_com_sequencia_e_cosmetico_no_setimo(tmp_path):
    agora = [1_800_000_000]
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"),
                     now=lambda: agora[0])
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, _ = await _conta(client, "assiduo")
        pid = (await client.post("/api/personagens", headers=h, json=HEROIS[0]["ficha"])).json()["id"]
        antes = (await client.get(f"/api/personagens/{pid}/cidade", headers=h)).json()["runas"]
        assert (await client.get("/api/retorno", headers=h)).json()["disponivel"] is True
        r = (await client.post("/api/retorno", headers=h, json={"personagemId": pid})).json()
        assert r["runas"] == retorno.runas_do_dia("E") == 10 and r["sequencia"] == 1 and r["cosmetico"] is None
        depois = (await client.get(f"/api/personagens/{pid}/cidade", headers=h)).json()["runas"]
        assert depois == antes + 10
        repetido = await client.post("/api/retorno", headers=h, json={"personagemId": pid})
        assert repetido.status_code == 409  # uma vez por dia
        for dia in range(2, 8):
            agora[0] += 86_400
            r = (await client.post("/api/retorno", headers=h, json={"personagemId": pid})).json()
            assert r["sequencia"] == dia
        assert r["cosmetico"] == "moldura_assiduo"
        assert "moldura_assiduo" in app.state.store.owned_cosmetics(r and (await client.get("/api/eu", headers=h)).json()["id"])
        agora[0] += 3 * 86_400  # pulou dias: a sequência recomeça
        r = (await client.post("/api/retorno", headers=h, json={"personagemId": pid})).json()
        assert r["sequencia"] == 1


def test_item27_recompensas_sao_cosmeticas_e_nunca_vendidas():
    for item_id in ("moldura_assiduo", *retorno.COSMETICOS_DO_CONVITE):
        item = ITEMS[item_id]
        assert item["categoria"] == "cosmetico" and not item["mecanica"] and not item["preco"] and item["exclusivo"]


@pytest.mark.asyncio
async def test_item27_convite_da_cosmetico_aos_dois_uma_vez_quando_o_amigo_conclui(tmp_path):
    app = _app(tmp_path)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h_anf, anfitriao = await _conta(client, "anfitriao")
        assert (await client.get("/api/convite", headers=h_anf)).json()["link"] == "/?convite=anfitriao"
        _h, amigo = await _conta(client, "amigo", convite="anfitriao")
        _h2, eu_mesmo = await _conta(client, "sozinho", convite="sozinho")
        assert store.convite_registrar(amigo["jogador"]["id"], "outro", 0) is False  # um convite por amigo
        assert retorno.ao_concluir_missao(store, eu_mesmo["jogador"]["id"], 0) == []  # convidar a si mesmo não conta
        assert retorno.ao_concluir_missao(store, amigo["jogador"]["id"], 1)
        for conta in (anfitriao, amigo):
            assert set(retorno.COSMETICOS_DO_CONVITE) <= store.owned_cosmetics(conta["jogador"]["id"])
        assert retorno.ao_concluir_missao(store, amigo["jogador"]["id"], 2) == []  # uma vez só
        assert (await client.get("/api/convite", headers=h_anf)).json()["concluidos"] == 1
