"""Fluxo do novato, rodada 3: Mochila em duas colunas, Usar na cidade e etapas marcando o feito."""

from pathlib import Path

import pytest

STATIC = Path(__file__).resolve().parent.parent / "static"


# ------------------------------------------------------------------ item 1: primeira tela do lobby


def test_mochila_em_duas_colunas_e_topo_compacto_no_celular():
    css = (STATIC / "gravura.css").read_text(encoding="utf-8")
    bloco = css[css.index("rodada 3, item 1"):]
    assert bloco.index("@media (max-width: 40rem)") < bloco.index(".inv-coluna { display: contents; }")
    # Boneco ~40% à esquerda e os 9 espaços em 3x3 à direita.
    assert "grid-template-columns: minmax(0, 40fr) repeat(3, minmax(0, 20fr))" in bloco
    assert ".inv-centro { grid-column: 1; grid-row: 1 / span 3;" in bloco
    # Cartão do herói numa linha (retrato pequeno, nome, nível, vida) e a aventura numa linha fina.
    assert "#lobby .card-personagem .ficha-classe { display: none; }" in bloco
    assert "text-overflow: ellipsis" in bloco[bloco.index("Aventura em andamento"):]
    # Celular baixo (360x640): o boneco encolhe inteiro; os espaços continuam com 44 px ou mais.
    assert "@media (max-width: 40rem) and (max-height: 45rem)" in bloco
    assert ".inv-espaco { min-height: 2.9rem; }" in bloco
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'classe.className = "ficha-classe";' in js


# ------------------------------------------------------------------ item 2: Poção de Cura, acabamento


async def _heroi_com_pocao(http, store, usuario):
    token = (await http.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    sheet = {"nome": "Rizzo", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
             "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
    heroi = (await http.post("/api/personagens", headers=headers, json=sheet)).json()["id"]
    user_id = store.user_by_token(token).id
    store.mutate_satchel(user_id, heroi, lambda s: (s.update(inventario=[*(s.get("inventario") or []), "Poção de Cura"]) or {"ok": True}))
    return headers, heroi, user_id


@pytest.mark.asyncio
async def test_usar_pocao_na_cidade_com_vida_cheia_avisa_e_nao_gasta(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers, heroi, _uid = await _heroi_com_pocao(http, app.state.store, "cidade")
        cidade = (await http.get(f"/api/personagens/{heroi}/cidade", headers=headers)).json()
        pocao = next(linha for linha in cidade["mochila"] if linha["nome"] == "Poção de Cura")
        assert pocao["usavel"] and pocao["cura"]  # a tela mostra "Usar"
        r = await http.post(f"/api/personagens/{heroi}/usar", headers=headers, json={"item": "Poção de Cura", "chave": "a1"})
        assert r.status_code == 400
        assert r.json()["mensagem"] == "A vida já está cheia: a poção ficaria desperdiçada."
        cidade = (await http.get(f"/api/personagens/{heroi}/cidade", headers=headers)).json()
        assert cidade["inventario"].count("Poção de Cura") == 1  # não gastou
        outro = await http.post(f"/api/personagens/{heroi}/usar", headers=headers, json={"item": "Pertence pessoal", "chave": "a2"})
        assert outro.status_code == 400
    app.state.store.close()


def test_usar_na_cidade_cura_pela_regra_da_missao_quando_ferido():
    from app.inventory import usar_na_cidade

    satchel = {"inventario": ["Poção de Cura", "Poção de Cura"]}
    r = usar_na_cidade(satchel, "Poção de Cura", 3, 20, "semente", "k1")
    assert r["ok"] and 3 + 4 <= r["vida"] <= 3 + 10  # 2d4 + 2
    assert satchel["inventario"] == ["Poção de Cura"]
    de_novo = usar_na_cidade(satchel, "Poção de Cura", 3, 20, "semente", "k1")  # mesmo pedido
    assert de_novo.get("repetida") and satchel["inventario"] == ["Poção de Cura"]


@pytest.mark.asyncio
async def test_pocao_na_missao_cura_2d4_mais_2_e_some_uma_vez(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers, heroi, user_id = await _heroi_com_pocao(http, store, "missao")
        saga_id = (await http.post("/api/sagas", headers=headers, json={"personagemId": heroi})).json()["id"]
        world = store.saga_memory(user_id, saga_id)["mundo"]
        assert world["inventario"].count("Poção de Cura") == 1
        world["vida"] = 1  # tomou dano
        store.save_world(user_id, saga_id, world)
        r = await http.post(f"/api/sagas/{saga_id}/usar", headers=headers, json={"item": "Poção de Cura", "chave": "u1"})
        assert r.status_code == 200, r.text
        depois = store.saga_memory(user_id, saga_id)["mundo"]
        assert min(depois["vidaMax"], 1 + 4) <= depois["vida"] <= min(depois["vidaMax"], 1 + 10)
        assert depois["inventario"].count("Poção de Cura") == 0
        repetido = await http.post(f"/api/sagas/{saga_id}/usar", headers=headers, json={"item": "Poção de Cura", "chave": "u1"})
        assert repetido.status_code == 200
        assert store.saga_memory(user_id, saga_id)["mundo"]["vida"] == depois["vida"]
    store.close()


def test_selo_novo_fica_na_visita_e_some_ao_abrir_o_item():
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    inv = (STATIC / "inventario.js").read_text(encoding="utf-8")
    assert "inventario: comSeloNovo(data.detalhamento.inventario)" in js
    assert "function esquecerNovosDaTela()" in js and "linha.novo = false;" in js and 'closest(".inv-celula[data-chave]")' in js
    assert 'usar: (nome) => acaoCidade("/usar", { item: nome }),\n        usarSoCura: true,' in js
    assert "(!acoes.usarSoCura || linha.cura)" in inv
