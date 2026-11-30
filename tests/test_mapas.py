"""Mapas em dois níveis (saga e missão) no mesmo contrato e no mesmo renderizador."""

import json
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.mapas import mapa_da_missao, mapa_da_saga, validar_mapas
from app.missions import CATALOG
from app.sagas import ATOS

HTML = Path("static/index.html").read_text(encoding="utf-8")
APP = Path("static/app.js").read_text(encoding="utf-8")
MAPA_JS = Path("static/mapa.js").read_text(encoding="utf-8")
CAMPOS_NO = {"id", "tipo", "titulo", "subtitulo", "x", "y", "estado", "icone", "progresso", "objetivos", "acao"}


def _contrato(mapa):
    assert set(mapa) >= {"id", "titulo", "tipo", "lugar", "coord", "nos", "arestas", "leyenda"}
    ids = {n["id"] for n in mapa["nos"]}
    for no in mapa["nos"]:
        assert set(no) == CAMPOS_NO, no["id"]  # 'segredo' nunca sai do servidor
        if no["tipo"] in {"ato", "local", "objetivo"}:
            assert no["subtitulo"], no["id"]  # o lugar é obrigatório
        assert 0 <= no["x"] <= mapa["coord"]["largura"] and 0 <= no["y"] <= mapa["coord"]["altura"]
    for aresta in mapa["arestas"]:
        assert aresta["de"] in ids and aresta["para"] in ids


def test_todos_os_atos_e_missoes_tem_mapa():
    assert validar_mapas() == []
    for rid in list(CATALOG) + list(ATOS):
        _contrato(mapa_da_missao(rid))


def test_mapa_da_saga_para_heroi_novo():
    mapa = mapa_da_saga("cicatriz-do-multiverso", {})
    _contrato(mapa)
    atos = [n for n in mapa["nos"] if n["tipo"] == "ato"]
    assert len(atos) == 6 and all(a["subtitulo"] for a in atos)
    assert atos[0]["estado"] == "disponivel" and atos[0]["progresso"]["total"] > 0 and atos[0]["acao"]["tipo"] == "abrirAto"
    assert all(a["estado"] == "bloqueado" and a["objetivos"] == [] for a in atos[1:])  # ato fechado não revela objetivos
    # nem o lugar: nada de "Poço do Avesso", "Metrônomo" ou "Nó Primordial" antes da hora
    assert all(a["subtitulo"] == "Sob a névoa" for a in atos[1:])
    texto = json.dumps([n for n in mapa["nos"] if n["estado"] == "bloqueado"], ensure_ascii=False)
    for futuro in ("Poço do Avesso", "Metrônomo", "Aquarela", "Cinzário", "Nó Primordial"):
        assert futuro not in texto, futuro
    letreiros = json.dumps(mapa["letreiros"], ensure_ascii=False)  # a gravura também não antecipa lugares
    assert mapa["letreiros"] and all(futuro not in letreiros for futuro in ("Poço do Avesso", "Metrônomo", "Aquarela", "Cinzário", "Nó Primordial"))
    ocultos = [n for n in mapa["nos"] if n["tipo"] == "local" and n["estado"] == "bloqueado"]
    assert ocultos and all(n["titulo"] == "Terra incógnita" for n in ocultos)
    em_curso = mapa_da_saga("cicatriz-do-multiverso", {}, {atos[0]["acao"]["id"]})
    assert next(n for n in em_curso["nos"] if n["id"] == "ato-1")["estado"] == "atual"


def test_mapa_da_missao_mostra_onde_estou_e_o_que_falta():
    mapa = mapa_da_missao("cicatriz-ato-1", {"progressoConclusao": {"registrosExaminados": True}, "local": "Cais e tabernas de Véspera"})
    _contrato(mapa)
    estados = {n["id"]: n["estado"] for n in mapa["nos"]}
    assert estados["obj-registrosExaminados"] == "concluido" and estados["obj-relatosConfrontados"] == "disponivel"
    jogador = next(n for n in mapa["nos"] if n["tipo"] == "jogador")
    assert jogador["subtitulo"] == "Cais e tabernas de Véspera"


def test_nada_da_biblia_do_mestre_no_mapa():
    texto = json.dumps([mapa_da_saga("cicatriz-do-multiverso", {})] + [mapa_da_missao(r) for r in list(CATALOG) + list(ATOS)], ensure_ascii=False)
    for proibido in ("MITOLOGIA", "segredo", "revelacao", "evento_global", "elenco"):
        assert proibido not in texto


def test_um_renderizador_e_uma_entrada_por_tela():
    assert "window.rpgMapa = { montar, atualizar, destruir, abrir," in MAPA_JS
    # Tela cheia é o mesmo componente (montar dentro de um diálogo), não um segundo mapa.
    assert "const inst = montar({ ...op, alvo: corpo, cobrir: true });" in MAPA_JS
    assert 'id="missao-bussola"' in HTML and "rpgMapa.abrir(" in APP
    assert "fetch(" not in MAPA_JS and "innerHTML" not in MAPA_JS
    assert '"mp-camada-" + nome' in MAPA_JS and '.mp-no[data-id]' in MAPA_JS  # camada não se confunde com nó
    assert 'camadas.contador.append(s("g", { class: "mp-contador-g"' in MAPA_JS and '"aria-hidden": "true" },' in MAPA_JS  # contador fora do botão
    assert '"/" + no.progresso.total + " objetivos"' in MAPA_JS  # nome acessível contém o "0/4" visível
    assert 'if (!(no.tipo === "local" && no.estado === "bloqueado")) g.append(rot);' in MAPA_JS  # "Terra incógnita" não se repete na carta
    assert "dados.letreiros || []" in MAPA_JS and 'class: "mp-letreiro"' in MAPA_JS  # letreiros da carta, decorativos
    assert 'id="missao-mapa"' in HTML and 'id="prep-mapa"' in HTML and 'tela-tab-mapa' not in HTML
    assert APP.count("rpgMapa.montar(") == 3  # saga, missão e prévia: o mesmo componente
    assert HTML.index("static/mapa.js") < HTML.index("static/app.js") and "static/mapa.css" in HTML


@pytest.mark.asyncio
async def test_apis_trazem_o_mapa_como_campo_opcional(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "cartografa", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        campanhas = (await client.get("/api/campanhas", headers=headers)).json()
        assert campanhas["sagas"][0]["atos"] and campanhas["sagas"][0]["mapa"]["tipo"] == "saga"
        missoes = (await client.get("/api/missoes")).json()["missoes"]
        for m in missoes:
            assert m["titulo"] and m["lugar"] and m["mapaId"] == "missao-" + m["id"] and m["mapa"]["tipo"] == "missao" and m["objetivos"]
    app.state.store.close()
