"""Item 5 dos ajustes gerais: contas de teste fora dos totais do painel ADM."""

import sqlite3
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app


def _app(path):
    app = create_app(Settings(database_path=str(path), fake=True, admin_usuarios=("erick",)))
    return app, httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


async def _entrar(client, usuario):
    r = await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"], "Accept": "application/json"}


NOVATOS = [f"novato_solo0{i}" for i in range(1, 7)] + ["novato_x"]


@pytest.mark.asyncio
async def test_contas_novato_sao_de_teste_e_ficam_fora_dos_totais(tmp_path):
    app, client = _app(tmp_path / "rpg.sqlite")
    async with client:
        erick = await _entrar(client, "erick")
        for nome in [*NOVATOS, "lia", "novatoreal"]:
            await _entrar(client, nome)
        d = (await client.get("/api/admin/contas", headers=erick)).json()
        assert d["ocultarTeste"] is True
        nomes = {c["usuario"] for c in d["contas"]}
        assert nomes == {"erick", "lia", "novatoreal"}  # "novatoreal" não tem o prefixo novato_
        assert d["total"] == 3 and d["contadores"]["total"] == 3 and d["contadores"]["hoje"] == 3
        assert d["contadores"]["teste"] == len(NOVATOS)
        tudo = (await client.get("/api/admin/contas?ocultarTeste=0", headers=erick)).json()
        assert tudo["total"] == 3 + len(NOVATOS)
        assert all(c["teste"] for c in tudo["contas"] if c["usuario"].startswith("novato_"))
        assert tudo["contadores"]["total"] == 3  # o total continua só de jogadores reais
    app.state.store.close()


@pytest.mark.asyncio
async def test_online_conta_so_jogadores_reais(tmp_path):
    app, client = _app(tmp_path / "rpg.sqlite")
    async with client:
        erick = await _entrar(client, "erick")
        lia = await _entrar(client, "lia")
        novato = await _entrar(client, "novato_solo01")
        await client.post("/api/presenca", headers=lia, json={"tela": "cidade"})
        await client.post("/api/presenca", headers=novato, json={"tela": "cidade"})
        contas = (await client.get("/api/admin/contas", headers=erick)).json()
        assert contas["contadores"]["onlineTeste"] == 1
        online = (await client.get("/api/admin/online", headers=erick)).json()
        assert [j["usuario"] for j in online["jogando"]] == ["lia"] and online["teste"] == 1
        todos = (await client.get("/api/admin/online?ocultarTeste=0", headers=erick)).json()
        assert {j["usuario"] for j in todos["jogando"]} == {"lia", "novato_solo01"}
        assert contas["contadores"]["online"] == 1  # só a Lia; o novato fica no onlineTeste
    app.state.store.close()


@pytest.mark.asyncio
async def test_admin_so_marca_e_desmarca_teste_e_fica_no_log(tmp_path):
    app, client = _app(tmp_path / "rpg.sqlite")
    async with client:
        erick = await _entrar(client, "erick")
        lia = await _entrar(client, "lia")
        # Conta comum não mexe em nada.
        assert (await client.post("/api/admin/contas/lia/teste", headers=lia, json={"teste": True})).status_code == 403
        assert (await client.post("/api/admin/contas/lia/teste", headers=erick, json={"teste": "sim"})).status_code == 400
        assert (await client.post("/api/admin/contas/ninguem/teste", headers=erick, json={"teste": True})).status_code == 404
        r = await client.post("/api/admin/contas/lia/teste", headers=erick, json={"teste": True})
        assert r.status_code == 200 and r.json()["mudou"] is True
        assert (await client.get("/api/admin/contas", headers=erick)).json()["contadores"]["teste"] == 1
        # A conta continua inteira: entra, joga, nada foi apagado nem editado.
        assert (await client.get("/api/eu", headers=lia)).status_code == 200
        r = await client.post("/api/admin/contas/lia/teste", headers=erick, json={"teste": False})
        assert r.json()["mudou"] is True
        log = app.state.store.admin_log()
        assert [item["acao"] for item in log[:2]] == ["desmarcar_teste", "marcar_teste"]
        assert all(item["admin"] == "erick" and item["usuario"] == "lia" for item in log[:2])
    app.state.store.close()


def test_admin_nao_ganhou_rota_de_apagar_banir_ou_editar():
    app, _client = _app(Path("/tmp") / "rpg-admin-rotas-teste.sqlite")
    rotas = [(r.path, sorted(r.methods or [])) for r in app.routes if getattr(r, "path", "").startswith("/api/admin")]
    escritas = [path for path, metodos in rotas if set(metodos) - {"GET", "HEAD"}]
    # /narrador/testar é POST, mas não grava nada no banco: só faz 1 chamada mínima a cada provedor.
    # /pagamentos/{id}/estornar passa pela confirmação única dos pagamentos e fica no histórico do pedido.
    assert all(path.endswith(("/status", "/resetar-vida", "/resetar-vida-presos", "/teste", "/narrador/testar", "/estornar"))
               for path in escritas), escritas
    assert not any("DELETE" in metodos or "PUT" in metodos or "PATCH" in metodos for _p, metodos in rotas)
    app.state.store.close()


@pytest.mark.asyncio
async def test_banco_antigo_marca_os_novato_na_migracao(tmp_path):
    caminho = tmp_path / "rpg.sqlite"
    app, client = _app(caminho)
    async with client:
        for nome in ("erick", "novato_solo03", "lia"):
            await _entrar(client, nome)
    app.state.store.close()
    # Banco de antes do ajuste: sem a coluna is_teste.
    db = sqlite3.connect(caminho)
    db.execute("ALTER TABLE users DROP COLUMN is_teste")
    db.commit()
    db.close()
    app, client = _app(caminho)
    async with client:
        erick = {"Authorization": "Bearer " + (await client.post("/api/entrar", json={"usuario": "erick", "senha": "segredo"})).json()["token"]}
        d = (await client.get("/api/admin/contas?ocultarTeste=0", headers=erick)).json()
        assert {c["usuario"]: c["teste"] for c in d["contas"]} == {"erick": False, "novato_solo03": True, "lia": False}
    app.state.store.close()


def test_painel_tem_o_filtro_ligado_por_padrao():
    html = Path("static/admin.html").read_text(encoding="utf-8")
    assert 'id="ocultar-teste" checked' in html and "Ocultar contas de teste" in html
    js = Path("static/admin.js").read_text(encoding="utf-8")
    assert "ocultarTeste" in js and "/teste" in js
