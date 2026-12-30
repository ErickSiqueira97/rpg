"""Guilda e rank, Fase 2: rank e rank mínimo em cada missão, a trava ao aceitar e o quadro na API."""

from pathlib import Path

import httpx
import pytest

from app import guilda
from app.config import Settings
from app.factory import create_app
from app.grupo_historias import CONTENCAO, CORVO, historias_publicas
from app.missions import CATALOG
from app.saga_colmeia import COLMEIA
from app.saga_retrato import RETRATO
from app.sagas import CICATRIZ

FICHA = {"nome": "Lia", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}


# --------------------------------------------------------------------------- tabela aprovada


def test_rank_minimo_das_missoes_que_ja_existiam():
    assert CATALOG["farol-de-vespera"].rank_minimo == "E"  # a abertura do portão do jogador novo
    assert CATALOG["livro-do-sal"].rank_minimo == "E"
    assert CICATRIZ.rank_minimo is None  # Arquivo da Cicatriz
    assert COLMEIA.rank_minimo == "E" and RETRATO.rank_minimo == "E"
    assert CORVO.rank_minimo == "E" and CONTENCAO.rank_minimo == "D"
    assert not CATALOG["farol-de-vespera"].contrato and not CATALOG["livro-do-sal"].contrato


def test_rank_dos_atos_e_dos_chefes_pelo_nivel():
    for saga in (CICATRIZ, COLMEIA, RETRATO):
        ranks = [guilda.rank_de_roteiro(ato.script) for ato in saga.atos]
        assert ranks == ["E", "E", "D", "D", "D", "C"], saga.id
    assert guilda.rank_minimo_de_roteiro("colmeia-ato-1") == ("E", False, 1)
    assert guilda.rank_minimo_de_roteiro("colmeia-ato-3") == ("E", False, 3)
    assert guilda.rank_minimo_de_roteiro("livro-do-sal") == ("E", False, 1)
    assert guilda.rank_minimo_de_roteiro("farol-de-vespera") == ("E", False, 1)


# --------------------------------------------------------------------------- regra de acesso


def _novo(rank=None, **extra):
    bloco = {"criadoNaGuilda": True}
    if rank:
        bloco["rank"] = rank
    return {"nivel": 1, "guilda": bloco, **extra}


def test_sem_a_prova_no_jogo_heroi_sem_rank_so_esbarra_no_contrato():
    # Regra da Fase 2 (PROVA_DISPONIVEL False, a dos testes legados): sem Prova não há caminho para o rank, então o
    # herói sem rank (antigo ou novo, a marca não decide mais nada) só esbarra nos contratos da Guilda.
    for sem_rank in ({"nivel": 1}, _novo()):
        assert guilda.acesso(sem_rank, "D")["liberada"] is True
        trava = guilda.acesso(sem_rank, "D", contrato=True)
        assert trava["liberada"] is False and trava["faltam"] == ["fazer a Prova da Guilda"]


@pytest.mark.guilda
def test_heroi_antigo_ou_novo_sem_rank_precisa_da_prova():
    # Régua única (emenda de 20/12/2026 19:04): com a Prova no jogo, a marca criadoNaGuilda não decide acesso.
    for sem_rank in ({"nivel": 1}, _novo()):
        descobriu = guilda.registrar_feitos(sem_rank, [{"tipo": "missao", "id": "farol-de-vespera", "rank": "E"}], agora=1)
        ac = guilda.acesso(descobriu, "E")
        assert ac["liberada"] is False and ac["rankMinimo"] == "E"
        assert ac["motivo"] == ("Esta missão pede rank E da Guilda do Arremate, e você ainda não tem rank. "
                                "Falta: fazer a Prova da Guilda.")
        assert guilda.acesso(descobriu, None)["liberada"] is False  # o portão fecha até o que não pede rank
        assert guilda.acesso(descobriu, "D", contrato=True)["faltam"] == ["fazer a Prova da Guilda"]


def test_rank_igual_ou_maior_libera_e_menor_diz_o_que_falta():
    assert guilda.acesso(_novo("E"), "E")["liberada"] is True
    assert guilda.acesso(_novo("C"), "D")["liberada"] is True
    ac = guilda.acesso(_novo("E"), "D", attributes={})
    assert ac["liberada"] is False
    assert ac["faltam"][0] == "chegar ao rank D"
    assert "chegar ao nível 3" in ac["faltam"] and 'concluir 2 missões de rank E ou acima (as de "Só hoje" não contam)' in ac["faltam"]
    # Cumpre tudo para D, mas o rank só muda na reavaliação.
    pronto = guilda.registrar_feitos(_novo("E", nivel=3), [{"tipo": "missao", "id": f"m{i}", "rank": "E"} for i in range(2)], agora=1)
    pronto["pericias"] = ["atletismo", "intimidacao"]
    ac = guilda.acesso(pronto, "D", attributes={"forca": 16, "vigor": 14})
    assert ac["faltam"] == ["chegar ao rank D", "pedir uma reavaliação na Guilda"]


def test_saga_comecada_nunca_trava_no_meio():
    assert guilda.acesso(_novo(), "E", comecada=True)["liberada"] is True


@pytest.mark.guilda
def test_marca_de_heroi_novo_so_com_a_prova(monkeypatch):
    assert guilda.PROVA_DISPONIVEL is True  # Fase 3: a Prova existe, a regra de produção está ligada
    monkeypatch.setattr(guilda, "PROVA_DISPONIVEL", False)
    assert guilda.marcar_heroi_novo({"nivel": 1}) == {"nivel": 1}  # desligada: ninguém novo é marcado
    monkeypatch.setattr(guilda, "PROVA_DISPONIVEL", True)
    assert guilda.marcar_heroi_novo({"nivel": 1})["guilda"] == {"criadoNaGuilda": True}
    # A marca sobrevive a feitos e ao rank gravado.
    ficha = guilda.registrar_feitos(guilda.marcar_heroi_novo({}), [{"tipo": "missao", "id": "x", "rank": "E"}], agora=1)
    ficha = guilda.aplicar_rank(ficha, guilda.avaliar(ficha, {}), motivo_texto="ok", agora=2)
    assert guilda.estado(ficha)["criadoNaGuilda"] is True


def test_historias_de_grupo_mostram_rank():
    por_id = {h["id"]: h for h in historias_publicas()}
    assert (por_id["grupo-corvo-marinho"]["rank"], por_id["grupo-corvo-marinho"]["rankMinimo"]) == ("E", "E")
    assert (por_id["grupo-grande-contencao"]["rank"], por_id["grupo-grande-contencao"]["rankMinimo"]) == ("D", "D")


# --------------------------------------------------------------------------- API


async def _conta(client, usuario):
    token = (await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo1"})).json()["token"]
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


def _app(tmp_path):
    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))


def _gravar_rank(app, usuario, pid, rank):
    store = app.state.store
    personagem = store.get_character(store.user_by_username(usuario).id, pid)
    sheet = dict(personagem.sheet or {})
    sheet["guilda"] = {**(sheet.get("guilda") or {}), "rank": rank}
    personagem.sheet = sheet
    store.update_character_sheet(personagem)


@pytest.mark.asyncio
async def test_api_sem_a_prova_nada_muda_para_quem_cria_heroi(tmp_path):
    # Regra desligada (o conftest desliga para testes sem @pytest.mark.guilda): herói novo joga como antigo.
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "quadro_hoje")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
        for roteiro in ("livro-do-sal", "colmeia-ato-1", "retrato-ato-1", "farol-de-vespera", "cicatriz-ato-1"):
            r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": roteiro})
            assert r.status_code == 200, (roteiro, r.text)
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_heroi_novo_da_guilda_e_travado_pelo_rank(tmp_path, monkeypatch):
    monkeypatch.setattr(guilda, "PROVA_DISPONIVEL", True)
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "quadro_novo")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
        # Portão do jogador novo (decisão do Erick, 20/12/2026): antes da primeira missão, só a abertura.
        for roteiro in ("livro-do-sal", "colmeia-ato-1", "retrato-ato-1"):
            r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": roteiro})
            assert r.status_code == 409, roteiro
            assert r.json()["codigo"] == "rank_insuficiente"
            assert r.json()["rankMinimo"] == "E" and r.json()["faltam"] == ["concluir a primeira missão"]
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "cicatriz-ato-1"})
        assert r.status_code == 409 and r.json()["faltam"] == ["concluir a primeira missão"]  # None não é passe livre
        assert (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).status_code == 200
        _gravar_rank(app, "quadro_novo", pid, "E")
        for roteiro in ("livro-do-sal", "cicatriz-ato-1"):
            r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": roteiro})
            assert r.status_code == 200, (roteiro, r.text)
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_saga_comecada_nao_trava_no_meio(tmp_path, monkeypatch):
    monkeypatch.setattr(guilda, "PROVA_DISPONIVEL", True)
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "quadro_meio")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
        store = app.state.store
        personagem = store.get_character(store.user_by_username("quadro_meio").id, pid)
        # Herói da Guilda sem rank que já tinha concluído o Ato 1 da Colmeia (ex.: rank perdido depois).
        personagem.sheet = {**(personagem.sheet or {}), "campanhas": {COLMEIA.id: {"concluidos": [1]}}}
        store.update_character_sheet(personagem)
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "colmeia-ato-2"})
        assert r.status_code == 200, r.text
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_quadro_de_missoes_e_sagas_com_rank(tmp_path, monkeypatch):
    monkeypatch.setattr(guilda, "PROVA_DISPONIVEL", True)
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        # Sem herói: só rank e rankMinimo, sem trava calculada (rota continua aberta).
        missoes = {m["id"]: m for m in (await client.get("/api/missoes")).json()["missoes"]}
        assert (missoes["livro-do-sal"]["rank"], missoes["livro-do-sal"]["rankMinimo"]) == ("E", "E")
        assert (missoes["farol-de-vespera"]["rank"], missoes["farol-de-vespera"]["rankMinimo"]) == ("E", "E")
        assert "liberada" not in missoes["livro-do-sal"]

        h = await _conta(client, "quadro_lista")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
        missoes = {m["id"]: m for m in (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()["missoes"]}
        assert missoes["livro-do-sal"]["liberada"] is False and missoes["livro-do-sal"]["faltam"] == ["concluir a primeira missão"]
        assert missoes["farol-de-vespera"]["liberada"] is True and missoes["farol-de-vespera"]["faltam"] == []
        client.cookies.clear()  # sem login: o cookie HttpOnly da sessão também sai
        assert (await client.get(f"/api/missoes?personagemId={pid}")).status_code == 401
        outro = await _conta(client, "quadro_outro")
        assert (await client.get(f"/api/missoes?personagemId={pid}", headers=outro)).status_code == 404

        sagas = {s["id"]: s for s in (await client.get(f"/api/campanhas?personagemId={pid}", headers=h)).json()["sagas"]}
        colmeia = sagas[COLMEIA.id]
        assert (colmeia["rank"], colmeia["rankMinimo"], colmeia["liberada"]) == ("C", "E", False)
        assert [(a["rank"], a["rankMinimo"]) for a in colmeia["atos"]] == [
            ("E", "E"), ("E", None), ("D", None), ("D", None), ("D", None), ("C", None)]
        assert colmeia["atos"][0]["liberada"] is False and colmeia["atos"][1]["liberada"] is True
        # Cicatriz (trava None deliberada): fechada pro herói sob o portão; abre com rank (abaixo).
        assert sagas[CICATRIZ.id]["liberada"] is False and sagas[CICATRIZ.id]["rankMinimo"] is None
        # Sem herói: campos sem trava.
        sem = {s["id"]: s for s in (await client.get("/api/campanhas", headers=h)).json()["sagas"]}
        assert "liberada" not in sem[COLMEIA.id] and sem[COLMEIA.id]["rankMinimo"] == "E"

        cidade = (await client.get(f"/api/personagens/{pid}/cidade", headers=h)).json()
        assert cidade["guilda"] == {"rank": None, "semRank": True, "rotulo": "Sem rank", "reavaliacaoDisponivel": False}
        _gravar_rank(app, "quadro_lista", pid, "D")
        cidade = (await client.get(f"/api/personagens/{pid}/cidade", headers=h)).json()
        assert cidade["guilda"]["rotulo"] == "Rank D"  # Fase 1d: um formatador só (guilda.rotulo_rank)
        missoes = {m["id"]: m for m in (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()["missoes"]}
        assert missoes["livro-do-sal"]["liberada"] is True
        sagas = {s["id"]: s for s in (await client.get(f"/api/campanhas?personagemId={pid}", headers=h)).json()["sagas"]}
        assert sagas[CICATRIZ.id]["liberada"] is True
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_grupo_cada_membro_precisa_do_rank(tmp_path, monkeypatch):
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        ha = await _conta(client, "anfitriao_antigo")
        antigo = (await client.post("/api/personagens", headers=ha, json=FICHA)).json()["id"]
        monkeypatch.setattr(guilda, "PROVA_DISPONIVEL", True)
        hb = await _conta(client, "convidado_novo")
        novo = (await client.post("/api/personagens", headers=hb, json=FICHA)).json()["id"]
        # Régua única (emenda de 20/12 19:04): o herói antigo sem rank também não abre a Grande Contenção (D);
        # com rank D, abre. O novo, sem a Prova, não abre.
        r = await client.post("/api/grupos", headers=ha, json={"historiaId": "grupo-grande-contencao", "personagemId": antigo})
        assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente"
        _gravar_rank(app, "anfitriao_antigo", antigo, "D")
        r = await client.post("/api/grupos", headers=hb, json={"historiaId": "grupo-grande-contencao", "personagemId": novo})
        assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente"
        sala = await client.post("/api/grupos", headers=ha, json={
            "historiaId": "grupo-grande-contencao", "personagemId": antigo, "convidados": ["convidado_novo"]})
        assert sala.status_code == 200, sala.text
        gid = sala.json()["id"]
        r = await client.post(f"/api/grupos/{gid}/aceitar", headers=hb, json={"personagemId": novo})
        assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente"
        assert "rank D" in r.json()["mensagem"]
        _gravar_rank(app, "convidado_novo", novo, "D")
        r = await client.post(f"/api/grupos/{gid}/aceitar", headers=hb, json={"personagemId": novo})
        assert r.status_code == 200, r.text
    app.state.store.close()


def test_selo_do_rank_fora_do_hub():
    # A faixa da Guilda saiu da tela do herói (21/12) e os botões do topo de Aventuras saíram na decisão das
    # 22:04: "Sem rank · a Prova abre os contratos" mora no bloco da Guilda da aba Rankings (rankings.js,
    # alimentado pela ponte do app.js); o rank de quem já tem fica na Ficha do herói (perfis.js), sem 2ª casa.
    html = Path("static/index.html").read_text(encoding="utf-8")
    js = Path("static/app.js").read_text(encoding="utf-8")
    perfis = Path("static/perfis.js").read_text(encoding="utf-8")
    rk = Path("static/rankings.js").read_text(encoding="utf-8")
    assert 'id="hub-rank"' not in html and 'id="aventuras-proximo-texto"' not in html
    assert "Sem rank · a Prova da Guilda abre os contratos" in rk and "window.rpgGuildaDoHeroi" in js
    assert '["guilda", "Guilda", (c.guilda && c.guilda.rank) || "—"' in perfis
