"""Fluxo do novato, rodada 2: boneco na primeira tela, recompensa na mochila e etapas como objetivos."""

from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


# ------------------------------------------------------------------ item 1: boneco inteiro no celular


def test_boneco_escala_pela_altura_livre_no_celular():
    css = (STATIC / "gravura.css").read_text(encoding="utf-8")
    bloco = css[css.index("rodada 2, item 1"):]
    # O boneco cabe com os 9 espaços acima da barra: 100dvh menos a barra (com a área segura) e o entorno.
    assert "calc((100dvh - var(--barra-baixo) - var(--boneco-em-volta)) * 0.69)" in bloco
    assert "--barra-baixo: calc(4.6rem + env(safe-area-inset-bottom))" in css
    # A barra do herói encosta no topo só no celular; desktop continua igual. (O cabeçalho com nome e classe saiu na
    # limpeza do herói, 21/12: o cartão e a barra de cima já nomeiam o herói.)
    assert bloco.index("@media (max-width: 40rem)") < bloco.index("#lobby #hub > .hub-barra { margin-top: var(--espaco-minimo); }")
    assert "--espaco-minimo: 0.25rem;" in (STATIC / "styles.css").read_text(encoding="utf-8")


# ------------------------------------------------------------------ item 2: recompensa entra na mochila


import pytest  # noqa: E402


@pytest.mark.asyncio
async def test_pocao_do_guardiao_entra_na_mochila_uma_vez(tmp_path):
    import httpx

    from app.config import Settings
    from app.engine.world import merge_satchel
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        token = (await http.post("/api/cadastro", json={"usuario": "pocao", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        sheet = {"nome": "Rizzo", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        heroi = (await http.post("/api/personagens", headers=headers, json=sheet)).json()["id"]
        user_id = store.user_by_token(token).id
        saga_id = (await http.post("/api/sagas", headers=headers, json={"personagemId": heroi})).json()["id"]
        await http.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"abertura": True})
        antes = (await http.get(f"/api/personagens/{heroi}/cidade", headers=headers)).json()["inventario"].count("Poção de Cura")

        world = store.saga_memory(user_id, saga_id)["mundo"]
        world["inimigos"][0]["vida"] = 0
        world["progressoConclusao"]["guardiaoDerrotado"] = True
        store.save_world(user_id, saga_id, world)
        turno = await http.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"texto": "respiro e olho a torre"})
        assert turno.json()["recompensa"] == "Você ganhou 25 XP e encontrou Poção de Cura."

        # Já está na mochila do herói (cidade), com o selo "Novo", antes de a missão acabar.
        cidade = (await http.get(f"/api/personagens/{heroi}/cidade", headers=headers)).json()
        assert cidade["inventario"].count("Poção de Cura") == antes + 1
        assert any(linha["nome"] == "Poção de Cura" and linha.get("novo") for linha in cidade["mochila"])
        # E na mochila da missão, para usar agora.
        mundo = store.saga_memory(user_id, saga_id)["mundo"]
        assert "Poção de Cura" in mundo["inventario"]

        # Outro turno, recarga da página e o fim da missão não somam de novo.
        await http.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"texto": "subo a escada"})
        await http.get(f"/api/sagas/{saga_id}", headers=headers)
        cidade = (await http.get(f"/api/personagens/{heroi}/cidade", headers=headers)).json()
        assert cidade["inventario"].count("Poção de Cura") == antes + 1
        atual = store.get_character(user_id, heroi).satchel
        devolvida = merge_satchel(atual, store.saga_memory(user_id, saga_id)["mundo"])
        assert devolvida["inventario"].count("Poção de Cura") == antes + 1

        # Abrir a aba tira o selo.
        assert (await http.post(f"/api/personagens/{heroi}/mochila/vista", headers=headers, json={})).status_code == 200
        cidade = (await http.get(f"/api/personagens/{heroi}/cidade", headers=headers)).json()
        assert not any(linha.get("novo") for linha in cidade["mochila"])
    store.close()


def test_pocao_usada_na_missao_sai_da_mochila_no_fim():
    from app.engine.world import merge_satchel

    satchel = {"inventario": ["um bordão", "Poção de Cura"], "equipados": {}}
    world = {"mochilaInicial": {"inventario": ["um bordão", "Poção de Cura"], "equipados": {}},
             "inventario": ["um bordão"], "equipados": {}}
    assert merge_satchel(satchel, world)["inventario"] == ["um bordão"]


def test_fim_da_missao_marca_os_ganhos_como_novos():
    from app.engine.world import merge_satchel

    satchel = {"inventario": ["um bordão"], "equipados": {}}
    world = {"mochilaInicial": {"inventario": ["um bordão"], "equipados": {}},
             "inventario": ["um bordão", "Água do Relento"], "equipados": {}}
    devolvida = merge_satchel(satchel, world)
    assert devolvida["novos"] == ["Água do Relento"]


def test_selo_novo_na_tela():
    js = (STATIC / "inventario.js").read_text(encoding="utf-8")
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'html("span", "inv-novo", "Novo")' in js
    assert '"/mochila/vista"' in app


# ------------------------------------------------------------------ item 3: etapas como objetivos


def test_todo_marco_tem_objetivo_legivel_antes_de_cumprir():
    from app.grupo_historias import HISTORIAS
    from app.mapas import objetivo_do_marco
    from app.missions import CATALOG
    from app.sagas import ATOS

    scripts = [*CATALOG.values(), *ATOS.values(), *[ato.script for h in HISTORIAS.values() for ato in h.atos]]
    for script in scripts:
        for chave, rotulo, _tipo in script.markers:
            objetivo = objetivo_do_marco(script.id, chave, rotulo)
            assert objetivo and objetivo != rotulo, (script.id, chave)
            assert not objetivo.startswith("A cumprir"), (script.id, chave)  # todos têm texto próprio
    # Cartão 131: sem a causa descoberta, o gancho; com ela, o título.
    assert objetivo_do_marco("farol-de-vespera", "guardiaoDerrotado", "Guardião superado") == "Passar pela figura da lanterna azul"
    assert objetivo_do_marco("farol-de-vespera", "guardiaoDerrotado", "Guardião superado",
                             {"causaDescoberta": True}) == "Passar pelo Guardião"
    assert objetivo_do_marco("x", "y", "Algo feito") == "Por descobrir."  # fallback


def test_preparacao_e_mundo_mostram_objetivos():
    import asyncio

    import httpx

    from app.config import Settings
    from app.engine.npcs import mundo_publico
    from app.factory import create_app

    async def missoes():
        app = create_app(Settings(database_path=":memory:", fake=True, moderation="off"))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
            return (await http.get("/api/missoes")).json()["missoes"]

    farol = asyncio.run(missoes())[0]
    # Cartão 279: o passo que o mapa da prévia cobre com a névoa (o chefe, a decisão da caixa) sai "Por descobrir.".
    assert [o["objetivo"] for o in farol["objetivos"]] == ["Investigar o farol", "Por descobrir.", "Por descobrir."]
    assert all("titulo" not in o for o in farol["objetivos"])
    antigo = {"roteiroId": "farol-de-vespera", "marcosConclusao": [{"id": "causaDescoberta", "rotulo": "Causa do farol descoberta", "tipo": "narrativo"}]}
    assert mundo_publico(antigo)["marcosConclusao"][0]["objetivo"] == "Investigar o farol"

    js = (STATIC / "aventuras.js").read_text(encoding="utf-8")
    assert 'titulo: (feita && rotulos[o.id]) || o.objetivo || "Por descobrir.", estado: feita ? "feita" : ""' in js  # rodada 3: feita quando cumprida
