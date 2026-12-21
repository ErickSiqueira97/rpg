"""Portão do jogador novo (PR1, motor): sequência estrita da decisão do Erick (20/12/2026, 18:04), com a emenda
da régua única (20/12/2026, 19:04).

Herói sem rank (antigo ou novo, sem exceção) joga a abertura (o Farol), depois a Prova, e nada mais. Com rank, o
rank decide. A única exceção é a CONTA ADM (app.admin.eh_admin), que joga livre para o playtest. A conta mora num
ponto só: app/guilda.py: acesso().
"""

from types import SimpleNamespace

import httpx
import pytest

from app import guilda, rotina
from app.config import Settings
from app.engine.prova import PROVA_ID
from app.factory import create_app
from app.mesa_missoes import recusa
from app.missions import CATALOG, STARTER
from app.rotina import ROTINAS
from app.sagas import CICATRIZ

pytestmark = pytest.mark.guilda

FICHA = {"nome": "Lia Maré", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
DIA = "2026-12-20"
FAROL = "farol-de-vespera"
MISSAO_E = "livro-do-sal"
MISSAO_D = next(s.id for s in CATALOG.values() if s.rank_minimo == "D" and not s.contrato)
CONTRATO_E = next(s.id for s in CATALOG.values() if s.rank_minimo == "E" and s.contrato)
SAGA_E = "colmeia-ato-1"
ROTINA = next(iter(ROTINAS))


def _novo(rank=None, *, descobriu=False, **extra):
    bloco = {"criadoNaGuilda": True}
    if rank:
        bloco["rank"] = rank
    sheet = {"nivel": 1, "guilda": bloco, **extra}
    if descobriu:
        sheet = guilda.registrar_feitos(sheet, [{"tipo": "missao", "id": FAROL, "rank": "E", "nome": "O sinal do farol"}], agora=1)
    return sheet


def _acesso(sheet, roteiro_id):
    minimo, contrato, ato = guilda.rank_minimo_de_roteiro(roteiro_id)
    return guilda.acesso(sheet, minimo, contrato=contrato, comecada=ato > 1, attributes={}, roteiro_id=roteiro_id)


def _ficha(sheet):
    return SimpleNamespace(id="heroi-1", sheet=sheet, attributes={})


# --------------------------------------------------------------------------- regra (unidade)


def test_abertura_e_o_starter_e_vale_rank_e():
    assert guilda.ID_ABERTURA == STARTER.id == FAROL
    assert STARTER.rank_minimo == "E"
    assert CICATRIZ.rank_minimo is None  # a saga continua livre pra quem tem rank (trava None deliberada)


def test_descobriu_guilda_sem_estado_novo():
    assert guilda.descobriu_guilda(_novo()) is False
    assert guilda.descobriu_guilda(_novo(descobriu=True)) is True
    assert guilda.descobriu_guilda(_novo(conclusoesXp={FAROL: 1})) is True
    assert guilda.descobriu_guilda(_novo(conclusoesXp={})) is False
    feita = guilda.registrar_feitos(_novo(), [{"tipo": "prova", "id": PROVA_ID, "pontos": 3}], agora=1)
    assert guilda.descobriu_guilda(feita) is True


def test_a_pre_descoberta_so_o_farol():
    sheet = _novo()
    assert guilda.sob_portao(sheet)
    assert _acesso(sheet, FAROL)["liberada"] is True
    for roteiro in (MISSAO_E, MISSAO_D, CONTRATO_E, SAGA_E, CICATRIZ.atos[0].script.id, ROTINA, PROVA_ID):
        ac = _acesso(sheet, roteiro)
        assert ac["liberada"] is False, roteiro
        assert ac["faltam"] == ["concluir a primeira missão"], roteiro
        assert ac["motivo"].endswith("Falta: concluir a primeira missão."), roteiro
    # Sem o id do conteúdo, o padrão seguro do portão é bloquear (inclusive rank_minimo None).
    assert guilda.acesso(sheet, None)["liberada"] is False
    assert guilda.acesso(sheet, "E")["liberada"] is False
    # Rotina: o quadro do herói sob o portão fica vazio.
    assert rotina.oferta_do_dia("heroi-1", sheet, DIA) == []
    # Mesa: o porteiro por assento recusa missão E e D; a abertura passa.
    assert recusa(_ficha(sheet), MISSAO_E, abrindo=True, dia=DIA)[0] == "rank_insuficiente"
    assert recusa(_ficha(sheet), MISSAO_D, abrindo=True, dia=DIA)[0] == "rank_insuficiente"
    assert recusa(_ficha(sheet), ROTINA, abrindo=True, dia=DIA)[0] == "rotina_fora_do_quadro"
    assert recusa(_ficha(sheet), FAROL, abrindo=True, dia=DIA) is None


def test_b_pos_descoberta_so_a_prova():
    sheet = _novo(descobriu=True)
    assert guilda.sob_portao(sheet) and guilda.liberada_no_portao(sheet) == PROVA_ID
    assert _acesso(sheet, PROVA_ID)["liberada"] is True
    for roteiro in (FAROL, MISSAO_E, MISSAO_D, CONTRATO_E, SAGA_E, CICATRIZ.atos[0].script.id, ROTINA):
        ac = _acesso(sheet, roteiro)
        assert ac["liberada"] is False and ac["faltam"] == ["fazer a Prova da Guilda"], roteiro
    # Mensagem da trava de rank de sempre quando o conteúdo tem rank mínimo.
    assert _acesso(sheet, MISSAO_E)["motivo"] == ("Esta missão pede rank E da Guilda do Arremate, e você ainda não "
                                                  "tem rank. Falta: fazer a Prova da Guilda.")
    assert rotina.oferta_do_dia("heroi-1", sheet, DIA) == []
    assert recusa(_ficha(sheet), MISSAO_E, abrindo=True, dia=DIA)[0] == "rank_insuficiente"


def test_c_com_rank_regra_de_sempre():
    sheet = _novo("E", descobriu=True)
    assert not guilda.sob_portao(sheet)
    for roteiro in (FAROL, MISSAO_E, CONTRATO_E, SAGA_E, CICATRIZ.atos[0].script.id):
        assert _acesso(sheet, roteiro)["liberada"] is True, roteiro
    assert _acesso(sheet, MISSAO_D)["liberada"] is False
    assert _acesso(sheet, MISSAO_D)["faltam"][0] == "chegar ao rank D"
    assert guilda.acesso(sheet, None)["liberada"] is True  # None volta a ser livre
    assert len(rotina.oferta_do_dia("heroi-1", sheet, DIA)) == rotina.POR_DIA
    assert _acesso(_novo("D"), MISSAO_D)["liberada"] is True


def _antigo(rank=None, *, descobriu=False):
    """Herói de antes da Prova: a ficha sem a marca criadoNaGuilda."""
    sheet = {"nivel": 1, **({"guilda": {"rank": rank}} if rank else {})}
    if descobriu:
        sheet = guilda.registrar_feitos(sheet, [{"tipo": "missao", "id": FAROL, "rank": "E", "nome": "O sinal do farol"}], agora=1)
    return sheet


def test_d_heroi_antigo_sem_rank_segue_o_portao():
    # Emenda de 20/12 19:04: a exceção do herói antigo acabou. Sem rank, a sequência do portão manda.
    antigo = _antigo()
    assert guilda.heroi_antigo(antigo) and guilda.sob_portao(antigo)
    assert _acesso(antigo, FAROL)["liberada"] is True
    for roteiro in (MISSAO_E, MISSAO_D, CONTRATO_E, SAGA_E, CICATRIZ.atos[0].script.id, ROTINA, PROVA_ID):
        ac = _acesso(antigo, roteiro)
        assert ac["liberada"] is False and ac["faltam"] == ["concluir a primeira missão"], roteiro
    assert guilda.acesso(antigo, None)["liberada"] is False
    assert rotina.oferta_do_dia("heroi-1", antigo, DIA) == []
    assert recusa(_ficha(antigo), MISSAO_E, abrindo=True, dia=DIA)[0] == "rank_insuficiente"
    # Com uma conclusão registrada: só a Prova.
    descobriu = _antigo(descobriu=True)
    assert _acesso(descobriu, PROVA_ID)["liberada"] is True
    for roteiro in (FAROL, MISSAO_E, MISSAO_D, CONTRATO_E, SAGA_E):
        assert _acesso(descobriu, roteiro)["faltam"] == ["fazer a Prova da Guilda"], roteiro


def test_d_heroi_antigo_com_rank_segue_o_rank():
    antigo = _antigo("E")
    assert guilda.heroi_antigo(antigo) and not guilda.sob_portao(antigo)
    for roteiro in (FAROL, MISSAO_E, CONTRATO_E, SAGA_E, CICATRIZ.atos[0].script.id):
        assert _acesso(antigo, roteiro)["liberada"] is True, roteiro
    ac = _acesso(antigo, MISSAO_D)
    assert ac["liberada"] is False and ac["faltam"][0] == "chegar ao rank D"  # D+ negado: o rank não alcança
    assert recusa(_ficha(antigo), MISSAO_D, abrindo=True, dia=DIA)[0] == "rank_insuficiente"
    assert guilda.acesso(antigo, None)["liberada"] is True
    assert _acesso(_antigo("D"), MISSAO_D)["liberada"] is True


def test_d_heroi_antigo_sem_rank_com_missao_comecada_nao_trava():
    assert guilda.acesso(_antigo(), "D", comecada=True, roteiro_id="colmeia-ato-2")["liberada"] is True
    assert _acesso(_antigo(), "colmeia-ato-2")["liberada"] is True  # ato 2 = saga já começada


def test_adm_libera_tudo_e_so_com_a_marca_da_conta():
    for sheet in (_novo(), _novo(descobriu=True), _antigo(), _novo("E")):
        for roteiro in (FAROL, MISSAO_E, MISSAO_D, CONTRATO_E, SAGA_E, CICATRIZ.atos[0].script.id, PROVA_ID):
            minimo, contrato, ato = guilda.rank_minimo_de_roteiro(roteiro)
            ac = guilda.acesso(sheet, minimo, contrato=contrato, roteiro_id=roteiro, adm=True)
            assert ac["liberada"] is True and ac["faltam"] == [], roteiro
        assert guilda.acesso(sheet, "S", adm=True)["liberada"] is True
    assert recusa(_ficha(_novo()), MISSAO_D, abrindo=True, dia=DIA, adm=True) is None
    assert recusa(_ficha(_novo()), MISSAO_D, abrindo=True, dia=DIA)[0] == "rank_insuficiente"


def test_missao_comecada_nunca_trava():
    assert guilda.acesso(_novo(), "E", comecada=True)["liberada"] is True
    assert guilda.acesso(_novo(), None, comecada=True, roteiro_id="colmeia-ato-2")["liberada"] is True


def test_sem_a_prova_ligada_nao_ha_portao(monkeypatch):
    monkeypatch.setattr(guilda, "PROVA_DISPONIVEL", False)
    assert not guilda.sob_portao(_novo())


# --------------------------------------------------------------------------- API (início real e cartões)


async def _conta(client, usuario):
    token = (await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo1"})).json()["token"]
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


def _mexer_na_ficha(app, usuario, pid, mudar):
    store = app.state.store
    personagem = store.get_character(store.user_by_username(usuario).id, pid)
    personagem.sheet = mudar(dict(personagem.sheet or {}))
    store.update_character_sheet(personagem)


def _descobrir(sheet):
    return guilda.registrar_feitos(sheet, [{"tipo": "missao", "id": FAROL, "rank": "E", "nome": "O sinal do farol"}], agora=1)


def _com_rank(rank):
    def mudar(sheet):
        sheet["guilda"] = {**(sheet.get("guilda") or {}), "rank": rank}
        return sheet
    return mudar


async def _iniciar(client, h, pid, roteiro):
    return await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": roteiro})


async def _quadro(client, h, pid):
    lista = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()["missoes"]
    return lista, {m["id"]: m for m in lista}


async def _cicatriz(client, h, pid):
    sagas = {s["id"]: s for s in (await client.get(f"/api/campanhas?personagemId={pid}", headers=h)).json()["sagas"]}
    return sagas[CICATRIZ.id]


@pytest.mark.asyncio
async def test_api_sequencia_do_heroi_novo(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        usuario = "portao_novo"
        h = await _conta(client, usuario)
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]

        # (a) Pré-descoberta: o Farol é a sugerida (primeiro) e o único liberado; a Prova não é sugerida.
        lista, missoes = await _quadro(client, h, pid)
        assert lista[0]["id"] == FAROL and lista[0]["sugerida"] is True
        assert [m["id"] for m in lista if m.get("liberada")] == [FAROL]
        assert all(m["sugerida"] is False for m in lista[1:])
        assert not any(m.get("rotina") for m in lista)
        assert missoes[MISSAO_E]["faltam"] == ["concluir a primeira missão"]
        assert (await _cicatriz(client, h, pid))["liberada"] is False  # (e)
        for roteiro in (MISSAO_E, MISSAO_D, CONTRATO_E, SAGA_E, CICATRIZ.atos[0].script.id):
            r = await _iniciar(client, h, pid, roteiro)
            assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente", (roteiro, r.text)
        r = await _iniciar(client, h, pid, ROTINA)
        assert r.status_code == 409 and r.json()["codigo"] == "rotina_fora_do_quadro"
        # (b) A Prova antes da descoberta: 409 no padrão da trava, faltando a primeira missão.
        r = await _iniciar(client, h, pid, PROVA_ID)
        assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente"
        assert r.json()["faltam"] == ["concluir a primeira missão"]
        r = await _iniciar(client, h, pid, FAROL)
        assert r.status_code == 200, r.text
        # Sem id pedido, o servidor usa a abertura: também passa.
        assert (await client.post("/api/sagas", headers=h, json={"personagemId": pid})).status_code == 200

        # (b) Concluiu o Farol: a Prova é a sugerida e a única liberada; o resto (Farol incluso) fecha.
        _mexer_na_ficha(app, usuario, pid, _descobrir)
        lista, missoes = await _quadro(client, h, pid)
        assert lista[0]["id"] == PROVA_ID and lista[0]["sugerida"] is True
        assert [m["id"] for m in lista if m.get("liberada")] == [PROVA_ID]
        assert missoes[FAROL]["sugerida"] is False and missoes[FAROL]["faltam"] == ["fazer a Prova da Guilda"]
        assert (await _cicatriz(client, h, pid))["liberada"] is False  # (e)
        for roteiro in (MISSAO_E, FAROL, CICATRIZ.atos[0].script.id):
            r = await _iniciar(client, h, pid, roteiro)
            assert r.status_code == 409 and r.json()["faltam"] == ["fazer a Prova da Guilda"], roteiro
        r = await _iniciar(client, h, pid, PROVA_ID)
        assert r.status_code == 200, r.text

        # (c) Passou na Prova (rank gravado): rank E inteiro, D conforme o rank, Cicatriz aberta.
        _mexer_na_ficha(app, usuario, pid, _com_rank("E"))
        lista, missoes = await _quadro(client, h, pid)
        assert all(m["sugerida"] is False for m in lista) and PROVA_ID not in missoes
        assert missoes[FAROL]["liberada"] is True and missoes[MISSAO_E]["liberada"] is True
        assert missoes[MISSAO_D]["liberada"] is False
        assert sum(1 for m in lista if m.get("rotina")) == rotina.POR_DIA
        assert (await _cicatriz(client, h, pid))["liberada"] is True  # (e)
        for roteiro in (MISSAO_E, CONTRATO_E, SAGA_E, CICATRIZ.atos[0].script.id):
            r = await _iniciar(client, h, pid, roteiro)
            assert r.status_code == 200, (roteiro, r.text)
        assert (await _iniciar(client, h, pid, MISSAO_D)).status_code == 409
        r = await _iniciar(client, h, pid, PROVA_ID)
        assert r.status_code == 409 and r.json()["codigo"] == "prova_feita"
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_mesa_e_campanha_fecham_para_o_heroi_no_portao(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "portao_mesa")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
        for historia in (MISSAO_E, MISSAO_D, "grupo-corvo-marinho"):
            r = await client.post("/api/grupos", headers=h, json={"historiaId": historia, "personagemId": pid})
            assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente", (historia, r.text)
        campanhas = (await client.get(f"/api/aventuras?personagemId={pid}", headers=h)).json()["campanhas"]
        assert campanhas and all(c["liberada"] is False for c in campanhas)
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_heroi_antigo_segue_a_regua_unica(tmp_path, monkeypatch):
    monkeypatch.setattr(guilda, "PROVA_DISPONIVEL", False)  # criado sem a marca: herói antigo
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        usuario = "portao_antigo"
        h = await _conta(client, usuario)
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
        monkeypatch.setattr(guilda, "PROVA_DISPONIVEL", True)
        # Sem rank: o portão, igual ao herói novo (o Farol é a sugerida e o único liberado).
        lista, missoes = await _quadro(client, h, pid)
        assert lista[0]["id"] == FAROL and lista[0]["sugerida"] is True
        assert [m["id"] for m in lista if m.get("liberada")] == [FAROL]
        assert (await _cicatriz(client, h, pid))["liberada"] is False
        for roteiro in (MISSAO_E, MISSAO_D, CICATRIZ.atos[0].script.id, PROVA_ID):
            r = await _iniciar(client, h, pid, roteiro)
            assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente", (roteiro, r.text)
        assert (await _iniciar(client, h, pid, FAROL)).status_code == 200
        r = await client.post("/api/grupos", headers=h, json={"historiaId": "grupo-corvo-marinho", "personagemId": pid})
        assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente"
        # Com rank E: o rank decide (D negado), sem exceção.
        _mexer_na_ficha(app, usuario, pid, _com_rank("E"))
        _, missoes = await _quadro(client, h, pid)
        assert missoes[MISSAO_E]["liberada"] is True and missoes[MISSAO_D]["liberada"] is False
        assert (await _iniciar(client, h, pid, MISSAO_E)).status_code == 200
        r = await _iniciar(client, h, pid, MISSAO_D)
        assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente"
    app.state.store.close()


async def _todos_os_cartoes(client, h, pid):
    _, missoes = await _quadro(client, h, pid)
    sagas = (await client.get(f"/api/campanhas?personagemId={pid}", headers=h)).json()["sagas"]
    campanhas = (await client.get(f"/api/aventuras?personagemId={pid}", headers=h)).json()["campanhas"]
    atos = [ato for s in sagas for ato in s["atos"]]
    return missoes, sagas, atos, campanhas


@pytest.mark.asyncio
async def test_api_conta_adm_joga_livre_com_heroi_sem_rank(tmp_path):
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off", admin_usuarios=("chefe",))
    app = create_app(settings)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "Chefe")  # casefold: "Chefe" é o "chefe" de ADMIN_USUARIOS
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
        assert guilda.sob_portao(app.state.store.get_character(app.state.store.user_by_username("Chefe").id, pid).sheet)
        # Cartões: tudo liberado (missões, contratos, sagas, atos, campanhas em grupo).
        missoes, sagas, atos, campanhas = await _todos_os_cartoes(client, h, pid)
        assert missoes and all(m["liberada"] is True and m["faltam"] == [] for m in missoes.values())
        assert sagas and all(s["liberada"] is True for s in sagas)
        assert atos and all(a["liberada"] is True for a in atos)
        assert campanhas and all(c["liberada"] is True for c in campanhas)
        # Início real: D+ e a Prova fora de sequência passam.
        for roteiro in (MISSAO_D, CONTRATO_E, CICATRIZ.atos[0].script.id, PROVA_ID):
            r = await _iniciar(client, h, pid, roteiro)
            assert r.status_code == 200, (roteiro, r.text)
        # Mesa (missão D) e campanha em grupo: o dono ADM abre.
        r = await client.post("/api/grupos", headers=h, json={"historiaId": MISSAO_D, "personagemId": pid})
        assert r.status_code == 200, r.text
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_conta_adm_abre_campanha_em_grupo(tmp_path):
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off", admin_usuarios=("chefe",))
    app = create_app(settings)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "chefe")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
        r = await client.post("/api/grupos", headers=h, json={"historiaId": "grupo-corvo-marinho", "personagemId": pid})
        assert r.status_code == 200, r.text
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_conta_comum_sem_rank_segue_o_portao_mesmo_com_adm_na_casa(tmp_path):
    # O bypass é da CONTA ADM, não do herói: outra conta, no mesmo servidor, segue o portão.
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off", admin_usuarios=("chefe",))
    app = create_app(settings)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "jogadora_comum")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
        missoes, sagas, atos, campanhas = await _todos_os_cartoes(client, h, pid)
        assert [i for i, m in missoes.items() if m.get("liberada")] == [FAROL]
        assert all(s["liberada"] is False for s in sagas)
        assert campanhas and all(c["liberada"] is False for c in campanhas)
        for roteiro in (MISSAO_D, PROVA_ID):
            r = await _iniciar(client, h, pid, roteiro)
            assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente", roteiro
        for historia in (MISSAO_D, "grupo-corvo-marinho"):
            r = await client.post("/api/grupos", headers=h, json={"historiaId": historia, "personagemId": pid})
            assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente", historia
    app.state.store.close()
