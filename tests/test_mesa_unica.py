"""Mesa única (bug achado pelo Erick em 20/12): o jogador só participa de UMA mesa ativa por vez.

Ativa = membro "aceito" em mesa "lobby" ou "ativo" (a pausada segue "ativo"). Para criar, aceitar convite ou entrar
por código em outra, precisa sair da atual. Convite pendente, mesa encerrada e mesa fechada não bloqueiam.
"""

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.grupo_comum import CAMPANHA_INATIVA_SEGUNDOS, SALA_INATIVA_SEGUNDOS
from app.grupo_historias import historia_por_id

HISTORIA = "grupo-corvo-marinho"
TITULO = historia_por_id(HISTORIA).title
SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


class Jogo:
    def __init__(self, client, app, clock):
        self.client, self.app, self.clock, self.p = client, app, clock, {}

    async def post(self, quem, caminho, corpo=None):
        return await self.client.post(caminho, headers=self.p[quem]["h"], json=corpo or {})

    async def criar(self, quem, convidados=()):
        return await self.post(quem, "/api/grupos", {"historiaId": HISTORIA, "personagemId": self.p[quem]["c"],
                                                     "convidados": list(convidados)})

    async def sala(self, quem, convidados=()):
        r = await self.criar(quem, convidados)
        assert r.status_code == 200, r.text
        # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
        r = await self.aceitar(quem, r.json()["id"])
        assert r.status_code == 200, r.text
        return r.json()

    async def aceitar(self, quem, gid):
        return await self.post(quem, f"/api/grupos/{gid}/aceitar", {"personagemId": self.p[quem]["c"]})

    async def sair(self, quem, gid):
        r = await self.post(quem, f"/api/grupos/{gid}/sair")
        assert r.status_code == 200, r.text

    async def em_jogo(self, anfitriao, convidado):
        gid = (await self.sala(anfitriao, [convidado]))["id"]
        assert (await self.aceitar(convidado, gid)).status_code == 200
        r = await self.post(anfitriao, f"/api/grupos/{gid}/iniciar")
        assert r.status_code == 200, r.text
        return gid

    async def mesas(self, quem):
        return (await self.client.get("/api/grupos", headers=self.p[quem]["h"])).json()["mesas"]


@pytest.fixture
async def jogo(tmp_path):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=clock)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        j = Jogo(client, app, clock)
        for nome in ("ana", "bia", "caio", "davi"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
            j.p[nome] = {"h": h, "c": ficha["id"]}
        yield j
    app.state.store.close()


def _bloqueada(r, situacao):
    """409 que diz que já há mesa ativa, nomeia a mesa e aponta a saída."""
    assert r.status_code == 409, r.text
    corpo = r.json()
    assert corpo["codigo"] == "mesas_abertas"
    assert "já está numa mesa ativa" in corpo["mensagem"]
    assert f"“{TITULO}” ({situacao})" in corpo["mensagem"]
    assert "Saia da mesa atual para entrar em outra" in corpo["mensagem"]


@pytest.mark.asyncio
async def test_anfitriao_com_sala_aberta_nao_cria_outra(jogo):
    sala = await jogo.sala("ana")
    _bloqueada(await jogo.criar("ana", ["bia"]), "esperando jogadores")
    assert [m["id"] for m in await jogo.mesas("ana")] == [sala["id"]]
    assert await jogo.mesas("bia") == []  # a mesa recusada não deixou convite para trás


@pytest.mark.asyncio
async def test_em_jogo_ninguem_da_mesa_cria_outra(jogo):
    await jogo.em_jogo("ana", "bia")
    _bloqueada(await jogo.criar("ana"), "em jogo")
    _bloqueada(await jogo.criar("bia"), "em jogo")  # não só o anfitrião


@pytest.mark.asyncio
async def test_com_mesa_ativa_nao_aceita_convite_de_outra(jogo):
    await jogo.em_jogo("ana", "bia")
    outra = (await jogo.sala("caio", ["bia"]))["id"]  # convidar quem está em mesa segue livre
    _bloqueada(await jogo.aceitar("bia", outra), "em jogo")
    [convite] = [m for m in await jogo.mesas("bia") if m["id"] == outra]
    assert convite["meuEstado"] == "convidado"  # o convite continua de pé para depois de sair


@pytest.mark.asyncio
async def test_com_mesa_ativa_nao_entra_pelo_link(jogo):
    await jogo.sala("ana")
    outra = await jogo.sala("caio")
    _bloqueada(await jogo.post("ana", "/api/salas/entrar", {"token": outra["link"]}), "esperando jogadores")
    vista = (await jogo.client.get(f"/api/grupos/{outra['id']}", headers=jogo.p["caio"]["h"])).json()
    assert [x["usuario"] for x in vista["jogadores"]] == ["caio"]
    assert not any("entrou pelo link" in m["texto"] for m in vista["chat"])


@pytest.mark.asyncio
async def test_sair_libera_na_hora_aceitar_criar_e_link(jogo):
    gid = await jogo.em_jogo("ana", "bia")
    outra = await jogo.sala("caio", ["bia"])
    assert (await jogo.aceitar("bia", outra["id"])).status_code == 409
    await jogo.sair("bia", gid)
    assert (await jogo.aceitar("bia", outra["id"])).status_code == 200
    await jogo.sair("bia", outra["id"])
    nova = await jogo.sala("bia")
    await jogo.sair("bia", nova["id"])  # o anfitrião fecha a sala
    # Cartão 147 (parte 2): quem saiu não volta pelo link da mesma sala; o link de outra sala ela usa na hora.
    assert (await jogo.post("bia", "/api/salas/entrar", {"token": outra["link"]})).status_code == 404
    await jogo.sair("caio", outra["id"])
    de_caio = await jogo.sala("caio")
    r = await jogo.post("bia", "/api/salas/entrar", {"token": de_caio["link"]})
    assert r.status_code == 200 and r.json()["meuEstado"] == "aceito"


@pytest.mark.asyncio
async def test_removido_da_sala_fica_livre(jogo):
    gid = (await jogo.sala("ana", ["bia"]))["id"]
    assert (await jogo.aceitar("bia", gid)).status_code == 200
    assert (await jogo.post("ana", f"/api/grupos/{gid}/remover", {"usuario": "bia"})).status_code == 200
    await jogo.sala("bia")


@pytest.mark.asyncio
async def test_reentrar_na_propria_mesa_nunca_bloqueia(jogo):
    sala = await jogo.sala("ana", ["bia"])
    gid = sala["id"]
    assert (await jogo.aceitar("bia", gid)).status_code == 200
    for quem in ("ana", "bia"):  # o link da própria sala leva de volta a ela
        r = await jogo.post(quem, "/api/salas/entrar", {"token": sala["link"]})
        assert r.status_code == 200 and r.json()["id"] == gid
    await jogo.sair("bia", gid)
    # Cartão 147 (parte 2): quem saiu não volta pelo link; o anfitrião chama de novo pelo nome e ela senta.
    assert (await jogo.post("bia", "/api/salas/entrar", {"token": sala["link"]})).status_code == 404
    assert (await jogo.post("ana", f"/api/grupos/{gid}/convidar", {"usuario": "bia"})).status_code == 200
    r = await jogo.aceitar("bia", gid)
    assert r.status_code == 200 and r.json()["meuEstado"] == "aceito"
    assert (await jogo.post("ana", f"/api/grupos/{gid}/iniciar")).status_code == 200
    assert (await jogo.client.get(f"/api/grupos/{gid}", headers=jogo.p["bia"]["h"])).json()["estado"] == "ativo"


@pytest.mark.asyncio
async def test_pausada_bloqueia_outra_mas_retoma(jogo):
    gid = await jogo.em_jogo("ana", "bia")
    jogo.clock.t += CAMPANHA_INATIVA_SEGUNDOS + 60  # largou a mesa: ela pausa e continua sendo a mesa dele
    _bloqueada(await jogo.criar("ana"), "pausada")
    _bloqueada(await jogo.criar("bia"), "pausada")
    r = await jogo.post("bia", f"/api/grupos/{gid}/retomar")
    assert r.status_code == 200 and r.json()["pausa"] is None


@pytest.mark.asyncio
async def test_mesa_encerrada_nao_bloqueia(jogo):
    gid = await jogo.em_jogo("ana", "bia")
    await jogo.sair("bia", gid)
    assert (await jogo.post("ana", f"/api/grupos/{gid}/sozinho", {"escolha": "encerrar"})).json()["estado"] == "encerrado"
    await jogo.sala("ana")


@pytest.mark.asyncio
async def test_sala_cancelada_pelo_anfitriao_libera_o_convidado(jogo):
    gid = (await jogo.sala("ana", ["bia"]))["id"]
    assert (await jogo.aceitar("bia", gid)).status_code == 200
    await jogo.sair("ana", gid)
    await jogo.sala("bia")


@pytest.mark.asyncio
async def test_sala_vencida_nao_bloqueia_o_aceite(jogo):
    await jogo.sala("ana")
    outra = (await jogo.sala("caio", ["ana"]))["id"]
    jogo.clock.t += SALA_INATIVA_SEGUNDOS + 1
    db = jogo.app.state.store._db  # só a sala do caio teve movimento; nenhuma tela rodou a faxina ainda
    db.execute("UPDATE grupos SET updated_at = ? WHERE id = ?", (jogo.clock.t, outra))
    db.commit()
    assert (await jogo.aceitar("ana", outra)).status_code == 200


@pytest.mark.asyncio
async def test_convite_pendente_nao_bloqueia_criar(jogo):
    convite = (await jogo.sala("ana", ["bia"]))["id"]
    await jogo.client.get(f"/api/grupos/{convite}", headers=jogo.p["bia"]["h"])  # abriu o convite, não aceitou
    await jogo.sala("bia")


@pytest.mark.asyncio
async def test_quem_ja_acumulou_mesas_segue_jogando_mas_so_entra_em_outra_sem_nenhuma(jogo):
    """Contas de antes da trava: as mesas antigas continuam abrindo; a próxima só depois de sair de todas."""
    velha = await jogo.em_jogo("ana", "bia")
    nova = (await jogo.sala("caio", ["ana"]))["id"]
    db = jogo.app.state.store._db
    db.execute("UPDATE grupo_membros SET state = 'aceito', character_id = ? WHERE grupo_id = ? AND state = 'convidado'",
               (jogo.p["ana"]["c"], nova))
    db.commit()
    for gid in (velha, nova):
        assert (await jogo.client.get(f"/api/grupos/{gid}", headers=jogo.p["ana"]["h"])).status_code == 200
    assert (await jogo.post("caio", f"/api/grupos/{nova}/iniciar")).status_code == 200
    await jogo.sair("ana", nova)
    _bloqueada(await jogo.criar("ana"), "em jogo")
    await jogo.sair("ana", velha)
    await jogo.sala("ana")


async def _solo_pausada(jogo, quem="ana"):
    """Cartão 431: a missão solo (mesa de um herói só) largada pausa sozinha, como a mesa em grupo."""
    r = await jogo.post(quem, "/api/grupos", {"historiaId": HISTORIA, "personagemId": jogo.p[quem]["c"], "solo": True})
    assert r.status_code == 200, r.text
    solo = r.json()
    assert solo["solo"] and solo["estado"] == "ativo"
    jogo.clock.t += CAMPANHA_INATIVA_SEGUNDOS + 60
    await jogo.mesas(quem)  # a faxina roda e a solo pausa
    vista = (await jogo.client.get(f"/api/grupos/{solo['id']}", headers=jogo.p[quem]["h"])).json()
    assert vista["pausada"], vista
    return solo["id"]


@pytest.mark.asyncio
async def test_solo_pausada_nao_bloqueia_mesa_em_grupo(jogo):
    """Cartão 431: com a solo pausada, ela cria sala, aceita convite e entra por link numa mesa em grupo."""
    solo = await _solo_pausada(jogo)
    minha = await jogo.sala("ana", ["bia"])  # criar
    await jogo.sair("ana", minha["id"])
    convite = (await jogo.sala("caio", ["ana"]))["id"]
    assert (await jogo.aceitar("ana", convite)).status_code == 200  # aceitar convite
    await jogo.sair("ana", convite)
    outra = await jogo.sala("davi")
    r = await jogo.post("ana", "/api/salas/entrar", {"token": outra["link"]})  # link
    assert r.status_code == 200 and r.json()["meuEstado"] == "aceito"
    vista = (await jogo.client.get(f"/api/grupos/{solo}", headers=jogo.p["ana"]["h"])).json()
    assert vista["estado"] == "ativo" and vista["pausada"]  # a solo segue salva


@pytest.mark.asyncio
async def test_solo_pausada_ainda_segura_outra_solo(jogo):
    await _solo_pausada(jogo)
    r = await jogo.post("ana", "/api/grupos", {"historiaId": HISTORIA, "personagemId": jogo.p["ana"]["c"], "solo": True})
    _bloqueada(r, "pausada")


@pytest.mark.asyncio
async def test_solo_em_jogo_ainda_bloqueia_mesa_em_grupo(jogo):
    r = await jogo.post("ana", "/api/grupos", {"historiaId": HISTORIA, "personagemId": jogo.p["ana"]["c"], "solo": True})
    assert r.status_code == 200, r.text
    _bloqueada(await jogo.criar("ana"), "em jogo")


@pytest.mark.asyncio
async def test_solo_pausada_nao_retoma_com_a_mesa_em_grupo_aberta(jogo):
    """Sentada no grupo, a solo não volta a rodar junto: retomar pede sair da mesa atual; saindo, retoma."""
    solo = await _solo_pausada(jogo)
    gid = await jogo.em_jogo("caio", "ana")
    r = await jogo.post("ana", f"/api/grupos/{solo}/retomar")
    _bloqueada(r, "em jogo")
    vista = (await jogo.client.get(f"/api/grupos/{solo}", headers=jogo.p["ana"]["h"])).json()
    assert vista["pausada"]  # nada mudou na solo
    await jogo.sair("ana", gid)
    r = await jogo.post("ana", f"/api/grupos/{solo}/retomar")
    assert r.status_code == 200 and r.json()["pausa"] is None


@pytest.mark.asyncio
async def test_voltar_leva_a_mesa_em_grupo_e_nao_a_solo_pausada(jogo):
    solo = await _solo_pausada(jogo)
    gid = await jogo.em_jogo("caio", "ana")
    db = jogo.app.state.store._db  # a solo pausada mais recente que a mesa em grupo
    db.execute("UPDATE grupos SET updated_at = ? WHERE id = ?", (jogo.clock.t + 10, solo))
    db.commit()
    campanha = jogo.app.state.grupos.em_andamento(
        jogo.app.state.store.user_by_username("ana").id)
    assert campanha["id"] == gid and not campanha["pausada"]


def test_tela_leva_para_a_mesa_atual():
    """O erro ao abrir outra mesa traz o atalho para a atual, seja sala esperando, mesa em jogo ou pausada."""
    js = Path("static/aventuras.js").read_text(encoding="utf-8")
    trecho = js.split('"mesas_abertas"')[1].split("erroDaMesa(")[0]
    assert 'm.meuEstado === "aceito"' in trecho and 'm.estado !== "encerrado"' in trecho
    assert "Ir para a mesa atual" in trecho
