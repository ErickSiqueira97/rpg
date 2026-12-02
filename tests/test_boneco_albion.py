"""Boneco de pé do inventário (docs/arte/boneco-albion.md): arquivos, poses.json e o corpo do herói."""

import json
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.engine.equipment import SLOT_NAMES
from app.factory import create_app

BONECO = Path("static/img/boneco")
CORPOS = ("masculino", "feminino")
ORDEM = ["manto", "base", "perneiras", "bota-esq", "bota-dir", "espada", "peitoral", "elmo", "escudo"]


def _poses(corpo):
    return json.loads((BONECO / corpo / "poses.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("corpo", CORPOS)
def test_poses_validas_e_arquivos_existem(corpo):
    poses = _poses(corpo)
    assert poses["corpo"] == corpo
    assert poses["largura"] > 0 and poses["altura"] > 0
    assert poses["ordem"] == ORDEM  # a ordem de camadas não muda
    assert set(poses["camadas"]) == set(ORDEM)
    for nome, c in poses["camadas"].items():
        arquivo = BONECO / corpo / c["arquivo"]
        assert arquivo.is_file(), arquivo
        assert arquivo.suffix == ".webp"
        assert arquivo.stat().st_size <= 120_000, arquivo  # nenhuma camada acima de ~120 KB
        assert 0 <= c["x"] and c["x"] + c["w"] <= poses["largura"] + 1, nome
        assert 0 <= c["y"] and c["y"] + c["h"] <= poses["altura"] + 1, nome
    assert poses["camadas"]["base"]["w"] <= 480
    # visual por conjunto de armadura; leve e média ainda sem arte própria
    assert set(poses["visuais"]) == {"sem_armadura", "leve", "media", "pesada"}
    assert poses["visuais"]["sem_armadura"]["camadas"] == ["base"]
    assert all(poses["visuais"][t].get("todoArte") for t in ("leve", "media"))
    for visual in poses["visuais"].values():
        assert set(visual["camadas"]) <= set(ORDEM)
    assert set(poses["espacos"]) <= set(SLOT_NAMES)
    assert {c for cs in poses["espacos"].values() for c in cs} <= set(ORDEM)


def test_corpos_usam_a_mesma_prancha_e_mesmas_camadas():
    m, f = _poses("masculino"), _poses("feminino")
    assert (m["largura"], m["altura"]) == (f["largura"], f["altura"])
    assert m["visuais"] == f["visuais"] and m["espacos"] == f["espacos"]


def test_mapa_de_arte_tem_o_boneco_igual_ao_poses_json():
    texto = Path("static/arte-ia.js").read_text(encoding="utf-8")
    mapa = json.loads(texto.split("window.rpgArteIA = ", 1)[1].rsplit(";", 1)[0])
    assert mapa["boneco"] == {corpo: _poses(corpo) for corpo in CORPOS}


def test_vitruviano_continua_como_fallback():
    js = Path("static/inventario.js").read_text(encoding="utf-8")
    assert Path("static/art/vitruviano.svg").is_file()
    assert "VITRUVIO" in js and "bonecoDePe(" in js and "semBoneco" in js
    # nenhuma posição de camada fixa no JS: tudo vem do poses.json
    assert "poses.camadas[nome]" in js


async def _conta(client, usuario):
    token = (await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})).json()["token"]
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


FICHA = {"nome": "Lia", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Espadachim",
         "classe": "espadachim", "raca": "humano", "bonusOrigem": {"agilidade": 2, "vigor": 1},
         "atributos": {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}}


@pytest.mark.asyncio
async def test_corpo_padrao_masculino_escolha_persiste_e_chega_ao_inventario(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "lia")
        padrao = (await client.post("/api/personagens", headers=h, json=FICHA)).json()
        assert padrao["corpo"] == "masculino"
        assert padrao["detalhamento"]["inventario"]["corpo"] == "masculino"

        # uma conta por ficha (o limite de personagens não entra neste teste)
        hf = await _conta(client, "ana")
        fem = (await client.post("/api/personagens", headers=hf, json={**FICHA, "nome": "Ana", "corpo": "feminino"})).json()
        assert fem["corpo"] == "feminino"
        lista = {p["id"]: p for p in (await client.get("/api/personagens", headers=hf)).json()}
        assert lista[fem["id"]]["corpo"] == "feminino"
        cidade = (await client.get(f"/api/personagens/{fem['id']}/cidade", headers=hf)).json()
        assert cidade["detalhamento"]["inventario"]["corpo"] == "feminino"

        invalido = await client.post("/api/personagens", headers=await _conta(client, "bia"), json={**FICHA, "nome": "Zed", "corpo": "outro"})
        assert invalido.status_code == 400

        trocado = await client.post(f"/api/personagens/{padrao['id']}/corpo", headers=h, json={"corpo": "feminino"})
        assert trocado.status_code == 200 and trocado.json()["corpo"] == "feminino"
        lista = {p["id"]: p for p in (await client.get("/api/personagens", headers=h)).json()}
        assert lista[padrao["id"]]["corpo"] == "feminino"
        ruim = await client.post(f"/api/personagens/{padrao['id']}/corpo", headers=h, json={"corpo": ""})
        assert ruim.status_code == 400

        outra = await _conta(client, "zed")
        alheio = await client.post(f"/api/personagens/{padrao['id']}/corpo", headers=outra, json={"corpo": "masculino"})
        assert alheio.status_code == 404


def test_ficha_antiga_sem_campo_le_masculino():
    from app.factory import corpo_do_boneco

    assert corpo_do_boneco({}) == "masculino"
    assert corpo_do_boneco(None) == "masculino"
    assert corpo_do_boneco({"corpo": "feminino"}) == "feminino"
    assert corpo_do_boneco({"corpo": "qualquer"}) == "masculino"
