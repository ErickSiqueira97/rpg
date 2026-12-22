"""Pergaminho da Loja de uso único (decisão do Erick, 22/12/2026, opção 3): lido na missão, dispara a técnica uma vez,
sem PE e sem o herói conhecê-la, e some. Não ensina: técnica só se aprende na Árvore. Quem já tinha aprendido mantém."""

import copy
import json

import httpx
import pytest

from app.arvore import acertar_pergaminhos_antigos, item_pergaminho_heranca, migrar, utilizaveis
from app.config import Settings
from app.engine import pergaminhos
from app.engine.resolve import resolve_action
from app.factory import create_app
from app.inventory import agrupar, usar
from app.items import ITEMS, detalhar, marcar_requisitos
from app.shop import vitrine
from app.story import Character
from app.techniques import TECNICAS, aprender, estudar
from app.turno_etapas import motivo_para_pular
from conftest import em_combate
from test_fase1d_campanha_frente_a import _comecar, _ficha, _gravar, _mundo, mesa  # noqa: F401

ATTRS = {"forca": 16, "agilidade": 12, "vigor": 12, "percepcao": 12, "intelecto": 8, "essencia": 8}
RELAMPAGO = "Pergaminho: Relâmpago Acorrentado"
ESCUDO = "Pergaminho: Escudo de Tinta"
DE_PERGAMINHO = [t for t in TECNICAS.values() if t["fonte"] == "pergaminho"]


def guerreiro(**extra):
    """Sem Via e sem reserva: não usa técnica nenhuma."""
    return {"classeId": "guerreiro", "nivel": 1, "reserva": "nenhuma", "viaId": "", "peMax": 0, **extra}


def mundo(*itens, luta=True, **extra):
    base = {"vida": 10, "vidaMax": 20, "pe": 0, "peMax": 0, "energia": 0, "inventario": list(itens), "inimigos": [], **extra}
    if luta:
        base["inimigos"] = [{"id": "lobo", "nome": "Lobo", "vida": 90, "vidaMax": 90, "ca": 1, "ativo": True, "zona": "perto"}]
        em_combate(base)
    return base


def agir(sheet, world, acao, seed="s"):
    heroi = Character("c", "u", "Lia", "Porto", "Guerreiro", "", dict(ATTRS), sheet)
    return resolve_action(character=heroi, world=world, action=acao, intent={"tipo": "nenhum"}, seed=seed, mode="missao",
                          profile="normal", abertura=False, now=0)


# ------------------------------------------------------------------ o motor


def test_ler_dispara_a_tecnica_desconhecida_sem_pe_e_o_item_some():
    ficha = guerreiro()
    antes = copy.deepcopy(ficha)
    res = agir(ficha, mundo(RELAMPAGO, "uma adaga"), f"Leio o {RELAMPAGO} contra o Lobo.")
    texto = " ".join(res["linhas"])
    assert res["linhas"][0].startswith("📜 Pergaminho: Relâmpago Acorrentado lido")
    assert "eletrico" in texto or "elétrico" in texto
    assert res["mundo"]["inimigos"][0]["vida"] < 90
    assert res["mundo"]["inventario"] == ["uma adaga"] and res["mundo"]["pe"] == 0
    assert "arvore" not in res["sheet"] and not res["sheet"].get("tecnicasAprendidas")
    assert not res["sheet"].get("tecnicasDescobertas") and res["sheet"].get("deck") == antes.get("deck")


def test_segunda_leitura_e_impossivel_e_nao_gasta_a_vez():
    primeira = agir(guerreiro(), mundo(RELAMPAGO), f"Leio o {RELAMPAGO} contra o Lobo.")
    world = primeira["mundo"]
    vida = world["inimigos"][0]["vida"]
    segunda = agir(primeira["sheet"], em_combate(world), f"Leio o {RELAMPAGO} contra o Lobo.")
    assert "não está na sua mochila" in " ".join(segunda["linhas"])
    assert segunda["mundo"]["inimigos"][0]["vida"] == vida


def test_dois_iguais_gasta_um_por_leitura():
    res = agir(guerreiro(), mundo(RELAMPAGO, RELAMPAGO), f"Leio o {RELAMPAGO} contra o Lobo.")
    assert res["mundo"]["inventario"] == [RELAMPAGO]


def test_recusa_nao_gasta_o_pergaminho():
    nulo = agir(guerreiro(traco="nulo"), mundo(RELAMPAGO), f"Leio o {RELAMPAGO} contra o Lobo.")
    assert "Traço Nulo" in nulo["linhas"][0] and nulo["mundo"]["inventario"] == [RELAMPAGO]
    cura = next(t["nome"] for t in DE_PERGAMINHO if t["modo"] == "cura")
    cheio = agir(guerreiro(), mundo(f"Pergaminho: {cura}", luta=False, vida=20), f"Leio o Pergaminho: {cura}.")
    assert "vida já está cheia" in cheio["linhas"][0] and cheio["mundo"]["inventario"] == [f"Pergaminho: {cura}"]
    ferido = agir(guerreiro(), mundo(f"Pergaminho: {cura}", luta=False), f"Leio o Pergaminho: {cura}.")
    assert ferido["mundo"]["vida"] > 10 and ferido["mundo"]["inventario"] == []


def test_reacao_lida_fica_pronta_uma_vez_e_sem_pe():
    res = agir(guerreiro(), mundo(ESCUDO, luta=False), f"Leio o {ESCUDO}.")
    world = res["mundo"]
    assert world["inventario"] == [] and world[pergaminhos.CAMPO_PRONTOS] == ["magia_barreira"]
    (chave, definicao), = pergaminhos.reacoes_prontas(world)
    assert definicao["custoPe"] == 0 and definicao["evento"] == "ao_ser_atingido"
    pergaminhos.reacao_disparou(world, chave)
    assert pergaminhos.reacoes_prontas(world) == []


@pytest.mark.parametrize("tecnica", DE_PERGAMINHO, ids=lambda t: t["id"])
def test_todo_pergaminho_resolve_e_some_ou_explica_por_que_nao(tecnica):
    """As 111 técnicas, com quem não conhece nenhuma: ou o papel é gasto e há efeito, ou ele fica e o motivo aparece."""
    item = f"Pergaminho: {tecnica['nome']}"
    ofensiva = tecnica["modo"] in {"ataque", "area", "condicao"}
    ficha = guerreiro()
    res = agir(ficha, mundo(item, luta=ofensiva), f"Leio o {item}" + (" contra o Lobo." if ofensiva else "."))
    texto = " ".join(res["linhas"])
    assert res["mundo"]["pe"] == 0 and not res["sheet"].get("tecnicasAprendidas")
    if item in res["mundo"]["inventario"]:
        assert "continua na mochila" in texto and len(res["linhas"]) >= 2, texto
        assert not ofensiva, texto
    else:
        assert "sai da mochila" in texto and len(res["linhas"]) >= 2, texto


def test_mencionar_ou_negar_nao_gasta():
    for acao in ("Mostro o pergaminho ao guarda.", f"Não leio o {RELAMPAGO}.", "Olho em volta."):
        assert pergaminhos.citado(mundo(RELAMPAGO), acao) is None
    assert motivo_para_pular(mundo(RELAMPAGO), f"Leio o {RELAMPAGO}.", abertura=False, encerrar=False) == ("pergaminho", False)


# ------------------------------------------------------------------ item, Loja e mochila


def test_loja_mantem_preco_e_diz_uso_unico():
    precos = {o["id"]: o["preco"] for secao in vitrine()["secoes"] for o in secao["ofertas"]}
    for tecnica in DE_PERGAMINHO:
        chave = f"pergaminho_{tecnica['id']}"
        item = ITEMS[chave]
        assert item["mecanica"] == {"conjura": tecnica["id"]} and item["descricao"].startswith("Uso único em missão")
        textos = json.dumps(detalhar(item["nome"]), ensure_ascii=False).lower()
        assert "aprende" not in textos and "revela" not in textos and "(2 pe)" not in textos
        if chave in precos:
            assert precos[chave] == (100 if tecnica["circulo"] <= 1 else 250)
    assert precos["pergaminho_grimorio_relampago"] == 250 and precos["pergaminho_magia_barreira"] == 100


def test_mochila_agrupa_traz_a_leitura_e_usar_manda_ler():
    linha, = agrupar([RELAMPAGO, RELAMPAGO])
    assert linha["quantidade"] == 2 and linha["leitura"] == {"tecnica": "Relâmpago Acorrentado", "contraAlvo": True}
    assert agrupar([ESCUDO])[0]["leitura"]["contraAlvo"] is False
    assert "leitura" not in agrupar(["Poção de Cura"])[0]
    world = mundo(RELAMPAGO)
    res = usar(world, RELAMPAGO, "s")
    assert res["ok"] is False and "leio o" in res["linhas"][0] and world["inventario"] == [RELAMPAGO]


def test_so_o_traco_nulo_barra_a_leitura():
    assert marcar_requisitos(RELAMPAGO, "guerreiro", ATTRS, guerreiro())[0]["ok"] is True
    assert marcar_requisitos(RELAMPAGO, "guerreiro", ATTRS, guerreiro(traco="nulo"))[0]["ok"] is False


def test_estudar_nao_ensina():
    satchel = {"inventario": [RELAMPAGO]}
    ficha = migrar({"classeId": "grimorista", "nivel": 3, "reserva": "plena", "viaId": "grimorio", "peMax": 4})["sheet"]
    antes = copy.deepcopy(ficha)
    assert estudar(ficha, satchel, RELAMPAGO)["ok"] is False
    assert ficha == antes and satchel["inventario"] == [RELAMPAGO]


def test_com_arvore_nada_se_aprende_fora_dela(monkeypatch):
    monkeypatch.setenv("FEATURE_ARVORE", "1")
    ficha = migrar({"classeId": "grimorista", "nivel": 3, "reserva": "plena", "viaId": "grimorio", "peMax": 4,
                    "tecnicasDescobertas": ["grimorio_relampago"]})["sheet"]
    res = aprender(ficha, "grimorio_relampago")
    assert res["ok"] is False and "Árvore" in res["linhas"][0]


# ------------------------------------------------------------------ quem já aprendeu mantém


def antigo(**extra):
    """Herói migrado antes desta mudança (sem a marca), com a técnica aprendida por pergaminho fora da Árvore."""
    ficha = migrar({"classeId": "grimorista", "nivel": 3, "reserva": "plena", "viaId": "grimorio", "peMax": 4})["sheet"]
    ficha["arvore"].pop("pergaminhosAcertados")
    return {**ficha, "tecnicasAprendidas": ["grimorio_relampago"], **extra}


@pytest.fixture
def ligada(monkeypatch):
    monkeypatch.setenv("FEATURE_ARVORE", "1")


def test_aprendida_por_pergaminho_continua_na_migracao():
    ficha = {"classeId": "grimorista", "nivel": 3, "reserva": "plena", "viaId": "grimorio", "peMax": 4,
             "tecnicasAprendidas": ["grimorio_relampago"]}
    assert "grimorio_relampago" in utilizaveis(migrar(ficha)["sheet"])


@pytest.mark.parametrize("lugar", ["inventario", "bau"])
def test_excedente_antigo_vira_pergaminho_de_heranca_e_ainda_devolve_a_tecnica(ligada, lugar):
    ficha, satchel = antigo(), {"inventario": ["Poção de Cura"], "bau": []}
    satchel[lugar] = [*satchel[lugar], RELAMPAGO]
    res = acertar_pergaminhos_antigos(ficha, satchel)
    heranca = item_pergaminho_heranca("grimorio_relampago")
    assert res["trocados"] == ["grimorio_relampago"] and heranca in satchel[lugar] and RELAMPAGO not in satchel[lugar]
    satchel["inventario"] = [heranca]
    assert estudar(ficha, satchel, heranca)["ok"] is True
    assert "grimorio_relampago" in utilizaveis(ficha) and satchel["inventario"] == []


def test_aprendida_sem_papel_acende_como_heranca_uma_vez_so(ligada):
    ficha, satchel = antigo(), {"inventario": []}
    gastos = ficha["arvore"]["gastos"]
    assert acertar_pergaminhos_antigos(ficha, satchel)["acesos"] == ["grimorio_relampago"]
    assert "grimorio_relampago" in utilizaveis(ficha) and ficha["arvore"]["gastos"] == gastos
    foto = copy.deepcopy(ficha)
    assert acertar_pergaminhos_antigos(ficha, satchel)["ok"] is False and ficha == foto


def test_pergaminho_comprado_por_quem_nunca_aprendeu_fica_como_esta(ligada):
    ficha, satchel = antigo(tecnicasAprendidas=[]), {"inventario": [RELAMPAGO]}
    res = acertar_pergaminhos_antigos(ficha, satchel)
    assert not res["trocados"] and not res["acesos"] and satchel["inventario"] == [RELAMPAGO]


# ------------------------------------------------------------------ de ponta a ponta


@pytest.fixture
async def jogo(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "leitora", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Caju", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        cid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        app.state.store.wallet_apply("personagem", cid, "runas", 600, reason="teste", source_type="teste", key="t", now=1)
        yield client, h, cid, app, app.state.store.user_by_token(token).id
    app.state.store.close()


@pytest.mark.asyncio
async def test_comprar_entrar_em_missao_ler_e_consumir(jogo):
    client, h, cid, app, uid = jogo
    arvore_antes = (await client.get(f"/api/personagens/{cid}/arvore", headers=h)).json()
    compra = await client.post(f"/api/personagens/{cid}/loja", headers=h, json={"item": "pergaminho_grimorio_relampago", "chave": "c1"})
    assert compra.status_code == 200, compra.text
    saga = (await client.post("/api/sagas", headers=h, json={"personagemId": cid, "roteiroId": "farol-de-vespera"})).json()
    url = f"/api/sagas/{saga['id']}/turnos"
    abertura = (await client.post(url, headers=h, json={"abertura": True})).json()
    assert RELAMPAGO in abertura["mundo"]["inventario"]
    world = json.loads(app.state.store._db.execute("SELECT world_json FROM sagas WHERE id = ?", (saga["id"],)).fetchone()[0])
    world["inimigos"] = [{"id": "lobo", "nome": "Lobo", "vida": 90, "vidaMax": 90, "ca": 1, "ativo": True, "zona": "perto"}]
    em_combate(world)
    app.state.store._db.execute("UPDATE sagas SET world_json = ? WHERE id = ?", (json.dumps(world), saga["id"]))
    app.state.store._db.commit()

    pe = world["pe"]
    turno = (await client.post(url, headers=h, json={"texto": f"Leio o {RELAMPAGO} contra o Lobo."})).json()
    assert RELAMPAGO not in turno["mundo"]["inventario"] and turno["mundo"]["pe"] == pe
    assert "Relâmpago Acorrentado lido" in turno["narrativa"]
    outra = (await client.post(url, headers=h, json={"texto": f"Leio o {RELAMPAGO} contra o Lobo."})).json()
    assert "não está na sua mochila" in json.dumps(outra, ensure_ascii=False)
    sheet = app.state.store.get_character(uid, cid).sheet
    assert "grimorio_relampago" not in json.dumps(sheet)
    depois = (await client.get(f"/api/personagens/{cid}/arvore", headers=h)).json()
    assert {**depois, "runas": 0} == {**arvore_antes, "runas": 0}


@pytest.mark.asyncio
async def test_visita_a_cidade_acerta_o_heroi_antigo_so_fora_de_missao(jogo):
    client, h, cid, app, uid = jogo
    store = app.state.store
    heroi = store.get_character(uid, cid)
    heroi.sheet = {**heroi.sheet, **antigo()}
    store.update_character_sheet(heroi)
    criar = {"personagemId": cid, "roteiroId": "farol-de-vespera"}
    saga = (await client.post("/api/sagas", headers=h, json=criar)).json()
    await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
    heroi.sheet = {**heroi.sheet, **antigo()}  # a criação já acertou: volta ao estado antigo, agora em missão
    store.update_character_sheet(heroi)
    await client.get(f"/api/personagens/{cid}/cidade", headers=h)
    assert "pergaminhosAcertados" not in store.get_character(uid, cid).sheet["arvore"]
    world = json.loads(store._db.execute("SELECT world_json FROM sagas WHERE id = ?", (saga["id"],)).fetchone()[0])
    world["objetivoStatus"] = "concluida"
    store._db.execute("UPDATE sagas SET world_json = ? WHERE id = ?", (json.dumps(world), saga["id"]))
    store._db.commit()
    await client.get(f"/api/personagens/{cid}/cidade", headers=h)
    assert "grimorio_relampago" in utilizaveis(store.get_character(uid, cid).sheet)


@pytest.mark.asyncio
async def test_na_mesa_em_grupo_so_quem_leu_gasta(mesa):  # noqa: F811
    client, p, _clock, app = mesa
    for nome in ("ana", "bia"):
        f = _ficha(app, p, nome)
        app.state.store.mutate_character(p[nome]["uid"], f.id, lambda _s, bolsa: bolsa.update(
            inventario=[*(bolsa.get("inventario") or []), ESCUDO]) or {"ok": True})
    gid = await _comecar(client, p)
    w, _ = _mundo(app, gid)
    if ESCUDO not in w["grupo"]["herois"][p["ana"]["uid"]]["inventario"]:
        for nome in ("ana", "bia"):
            w["grupo"]["herois"][p[nome]["uid"]]["inventario"].append(ESCUDO)
        _gravar(app, gid, w)
    await client.post(f"/api/grupos/{gid}/acao", headers=p["ana"]["h"], json={"texto": f"Leio o {ESCUDO}.", "pronto": True})
    r = await client.post(f"/api/grupos/{gid}/acao", headers=p["bia"]["h"], json={"texto": "Olho em volta.", "pronto": True})
    assert r.status_code == 200, r.text
    herois = _mundo(app, gid)[0]["grupo"]["herois"]
    ana, bia = herois[p["ana"]["uid"]], herois[p["bia"]["uid"]]
    assert ESCUDO not in ana["inventario"] and ana["pergaminhosProntos"] == ["magia_barreira"]
    assert ESCUDO in bia["inventario"] and not bia.get("pergaminhosProntos")
