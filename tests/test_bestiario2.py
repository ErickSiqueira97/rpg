"""Fase 3 do mapeamento das referências: Bestiário 2 (data/bestiario.json e app/bestiario.py).

Tipo, vulnerabilidade, imunidade, lore, pergunta e pista para cada criatura; o combate aplica o que a ficha diz;
conhecimento em 4 etapas gravado só pelo motor; cada vitória conta uma vez por luta; 20 espécies comuns da rotina."""

import json
import re
import sqlite3
import unicodedata
from pathlib import Path

from app import bestiario, dados_missoes
from app.engine.combat import DANO_NOMES, apply_resistance
from app.rotina import ROTINAS
from app.sagas import SAGAS
from app.termos import termos_proibidos

RAIZ = Path(__file__).resolve().parents[1]
DADOS = json.loads((RAIZ / "data" / "bestiario.json").read_text(encoding="utf-8"))
POR_ID = {c.id: c for c in bestiario.CRIATURAS}
TIPOS = {"aberracao", "besta", "celestial", "constructo", "corruptor", "dragao", "elemental", "fada", "gigante",
         "humanoide", "limo", "monstruosidade", "morto_vivo", "planta"}
ARMAS = {"cortante", "perfurante", "contundente"}
LITORAL = re.compile(r"\b(mar|mares|mare|praia|porto|farol|faroleiro|sal|salinas|afogados?|coral|navio|conves|"
                     r"gaivota|cais|ondas?|barco|naufragio|costa|litoral|ilha|recife|ancora|marinheiro|concha|"
                     r"perola)\b")


def _fold(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", str(texto).lower()) if not unicodedata.combining(c))


def _db():
    db = sqlite3.connect(":memory:")
    db.executescript(bestiario.TABELA)
    return db


def test_toda_criatura_tem_dados_completos():
    roteiro = {c.id for c in bestiario.CRIATURAS if c.grupo not in ("rotina", "cacadas")}  # as do SRD: test_srd52_*
    assert set(DADOS["criaturas"]) == roteiro and len(roteiro) == 204 + len(dados_missoes.bestas())  # + as missões geradas pelo importador (data/missoes); 107 + Fendas (#132) + Provas (#133) + Herdeiros (#136) + Festival (#137) + 9 missões A e S + 6 campanhas do topo + Quatro Mestres + Companhia + Véspera Caiu + Lanternas + Legião + Pedágio da Vila Seca + Descida das Sete Cobranças + Praça do Patíbulo + Cripta de Khorval (#289) + Os Sinos da Noite Longa (#382)
    for cid, x in {**DADOS["criaturas"], **DADOS["rotina"]}.items():
        assert x["tipo"] in TIPOS, cid
        assert x["lore"] and x["pista"], cid
        if cid in DADOS["criaturas"]:
            assert x["pergunta"].endswith("?"), cid


def test_afinidades_seguem_as_regras_de_equilibrio():
    for c in bestiario.CRIATURAS:
        x = bestiario._extra(c.id)
        vuln, imune = set(x.get("vulnerabilidades") or ()), set(x.get("imunidades") or ())
        assert len(vuln) <= 1 and len(imune) <= 1, c.id
        assert vuln <= set(DANO_NOMES) and imune <= set(DANO_NOMES), c.id
        assert not imune & ARMAS, c.id  # a arma do herói sempre fere
        assert not vuln & ARMAS, c.id  # e nunca dobra contra um chefe
        assert not vuln & (set(c.resistencias) | imune), c.id
    # Imunidade é exceção: no máximo um terço das criaturas, e nunca na Prova.
    com_imunidade = [c for c in bestiario.CRIATURAS if bestiario._extra(c.id).get("imunidades")]
    assert len(com_imunidade) * 3 <= len(bestiario.CRIATURAS)
    assert not bestiario.afinidades("boneco_afericao").get("imunidades")


def test_textos_sem_termo_proibido_e_com_pouco_litoral():
    textos = [(cid, x[k]) for cid, x in DADOS["criaturas"].items() for k in ("lore", "pergunta", "pista")]
    textos += [(cid, x[k]) for cid, x in DADOS["rotina"].items() for k in ("lore", "pista")]
    for cid, texto in textos:
        assert not termos_proibidos(texto), (cid, texto)
    assert sum(1 for _, t in textos if LITORAL.search(_fold(t))) * 5 <= len(textos)


def test_criaturas_de_saga_tem_o_rank_da_saga():
    for saga in SAGAS.values():
        for ato in saga.atos:
            if ato.script and ato.script.final_enemy:
                assert POR_ID[ato.script.final_enemy[0]].rank == (saga.rank_minimo or "E"), ato.script.id
    assert POR_ID["vigia_treze"].rank == "E"
    assert all(c.rank for c in bestiario.CRIATURAS if c.id != "boneco_afericao" and c.id != "guardiao_farol")


def test_rotina_tem_20_especies_comuns_com_todos_os_ranks():
    especies = [c for c in bestiario.CRIATURAS if c.grupo == "rotina"]
    assert len(especies) == 20
    cobertos = {i for c in especies for i in c.ids}
    assert cobertos == {s.final_enemy[0] for s in ROTINAS.values() if not s.id.startswith("rotina-caca-")}


def test_o_mundo_aplica_a_vulnerabilidade_e_a_imunidade_da_ficha():
    from app.engine.sheet import blank_sheet
    from app.missions import CATALOG
    from app.story import Character, initial_world

    attrs = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
    heroi = Character("c", "u", "Lia", "Vale", "cacador", "", attrs, blank_sheet("cacador", attrs))
    mundo = initial_world(heroi, CATALOG["contrato-caderno-de-cinzas"])
    chefe = next(i for i in mundo["inimigos"] if i.get("final"))
    assert chefe["id"] == "escriba_sem_sombra" and chefe["vulnerabilidades"] == ["radiante"]
    assert apply_resistance(6, "radiante", chefe) == 12
    rotina = initial_world(heroi, ROTINAS["rotina-praga-cinzario-c"])
    assert rotina["inimigos"][0]["vulnerabilidades"] == ["fogo"]
    marechal = initial_world(heroi, CATALOG["contrato-torres-de-cinza"])["inimigos"][0]
    assert marechal["id"] == "marechal_fuligem" and apply_resistance(6, "veneno", marechal) == 0


def test_etapas_de_conhecimento():
    assert bestiario.etapa(None, "E", -1) == 0
    assert bestiario.etapa(None, None, -1) == 0
    assert bestiario.etapa(None, "C", 0) == -1
    assert bestiario.etapa(None, "C", 2) == 0
    assert bestiario.etapa((1, False, 0, False), "C", 0) == 1
    assert bestiario.etapa((1, True, 1, False), "C", 0) == 2
    assert bestiario.etapa((1, True, 3, False), "C", 0) == 3
    assert bestiario.etapa((1, False, 0, True), "C", 0) == 3


def test_ficha_por_etapa_so_revela_o_que_a_etapa_permite():
    rubra = POR_ID["rubra"]
    e0, e1, e2, e3 = (rubra.ficha_por_etapa(n) for n in range(4))
    assert "nome" not in e0 and e0["pista"] and e0["mundo"] == "o Rasgo"
    assert e1["nome"] == rubra.nome and e1["tipo"] == "dragao" and "pv" not in e1
    assert e2["pv"] == rubra.vida and "vulnerabilidades" not in e2 and "pergunta" not in e2
    assert e3["vulnerabilidades"] == ["frio"] and e3["pergunta"].endswith("?")


def test_vitoria_conta_uma_vez_por_luta_e_tres_estudam():
    db = _db()
    caido = {"roteiroId": "contrato-fenda-rubra", "inimigos": [{"id": "rubra", "vida": 0, "vidaMax": 130, "ativo": True}]}
    for _turno in range(4):  # o mesmo mundo salvo em vários turnos: uma vitória só
        bestiario.registrar(db, "ana", caido, 100, luta="saga-1")
    assert db.execute("SELECT vitorias, derrotada FROM bestiario").fetchone() == (1, 1)
    bestiario.registrar(db, "ana", caido, 200, luta="saga-2")
    bestiario.registrar(db, "ana", caido, 300, luta="saga-3")
    v = bestiario.visao(db, "ana")
    rubra = next(i for g in v["grupos"] for i in g["itens"] if i.get("id") == "rubra")
    assert rubra["vitorias"] == 3 and rubra["etapa"] == 3 and rubra["pergunta"]
    assert v["estudadas"] == 1


def test_leitura_bem_sucedida_estuda_sem_vencer():
    db = _db()
    lido = {"inimigos": [{"id": "rubra", "vida": 120, "vidaMax": 130, "ativo": True, "lidoOk": True}]}
    bestiario.registrar(db, "bia", lido, 100, luta="saga-1")
    rubra = next(i for g in bestiario.visao(db, "bia")["grupos"] for i in g["itens"] if i.get("id") == "rubra")
    assert rubra["etapa"] == 3 and rubra["vitorias"] == 0 and "vulnerabilidades" in rubra


def test_rastro_segue_o_rank_do_melhor_heroi_da_conta():
    db = _db()
    db.execute("CREATE TABLE characters (user_id TEXT, sheet_json TEXT)")
    db.execute("INSERT INTO characters VALUES (?, ?)", ("cris", json.dumps({"guilda": {"rank": "C"}})))
    itens = {i.get("id"): i for g in bestiario.visao(db, "cris")["grupos"] for i in g["itens"] if i.get("id")}
    assert itens["corca_desbotada"]["etapa"] == 0  # rank C, ao alcance
    assert "rubra" not in itens  # rank A, fora de alcance: só "?"


def test_banco_antigo_ganha_as_colunas_novas(tmp_path):
    from app.config import Settings
    from app.factory import create_app

    caminho = tmp_path / "rpg.sqlite"
    antigo = sqlite3.connect(caminho)
    antigo.execute("""CREATE TABLE bestiario (user_id TEXT NOT NULL, criatura TEXT NOT NULL,
                      encontrada_em INTEGER NOT NULL, derrotada INTEGER NOT NULL DEFAULT 0,
                      PRIMARY KEY (user_id, criatura))""")
    antigo.execute("INSERT INTO bestiario VALUES ('ana', 'rubra', 1, 1)")
    antigo.commit()
    antigo.close()
    app = create_app(Settings(database_path=str(caminho), fake=True, moderation="off"))
    colunas = {r[1] for r in app.state.store._db.execute("PRAGMA table_info(bestiario)")}
    assert {"vitorias", "estudada"} <= colunas
    rubra = next(i for g in app.state.store.bestiario("ana")["grupos"] for i in g["itens"] if i.get("id") == "rubra")
    assert rubra["etapa"] == 2
    app.state.store.close()


def test_olho_de_mestre_marca_a_leitura_so_quando_acerta():
    fonte = (RAIZ / "app" / "engine" / "acao_fontes.py").read_text(encoding="utf-8")
    trecho = fonte[fonte.index('enemy["lido"] = True'):]
    assert trecho.index("if total < dc") < trecho.index('enemy["lidoOk"] = True')
    assert 'living[0]["lidoOk"] = True' in fonte


# ---------------------------------------------------------------- parte B: sombras, coleção, prêmios e tela

def test_sombra_do_pastor_guarda_o_id_da_criatura():
    from tests.test_sombras_pastor import lobo, mundo, pastor, turno

    sheet = pastor(3, sombras=[])
    rubra = lobo("Rubra", vida=0, id="rubra")
    res = turno("ergo a sombra da rubra", sheet, mundo(rubra, lobo("Corvo")))
    assert res["mundo"]["aliados"][0]["criatura"] == "rubra"
    assert res["sheet"]["sombras"] == [{"nome": "Sombra de Rubra", "origem": "Rubra", "criatura": "rubra"}]
    assert res["sheet"]["sombrasErguidas"] == ["rubra"]
    # O dano continua o da sombra (1d6 fixo): o bestiário só liga a origem.
    assert res["mundo"]["aliados"][0]["dado"] == 6


def test_filtro_de_sombras_e_colecao_na_visao():
    db = _db()
    db.execute("CREATE TABLE characters (user_id TEXT, sheet_json TEXT)")
    db.execute("INSERT INTO characters VALUES (?, ?)", ("dani", json.dumps({"sombrasErguidas": ["rubra"]})))
    bestiario.registrar(db, "dani", {"inimigos": [{"id": "rubra", "vida": 0, "vidaMax": 130, "ativo": True}]}, 1, luta="x")
    v = bestiario.visao(db, "dani")
    rubra = next(i for g in v["grupos"] for i in g["itens"] if i.get("id") == "rubra")
    assert rubra["sombra"] is True
    rasgo = next(m for m in v["mundos"] if m["mundo"] == "o Rasgo")
    assert rasgo["vencidas"] == 1 and not rasgo["completo"] and "lore" not in rasgo
    dragoes = next(f for f in v["familias"] if f["tipo"] == "dragao")
    assert dragoes == {"tipo": "dragao", "total": 2, "estudadas": 0, "titulo": "Conhecedor de Dragões", "completa": False}


def _vencer_mundo(db, uid, mundo):
    for c in bestiario.CRIATURAS:
        if c.mundo == mundo:
            bestiario.registrar(db, uid, {"inimigos": [{"id": c.id, "vida": 0, "vidaMax": 9, "ativo": True}]}, 1, luta="m")


def test_mundo_completo_da_o_material_uma_vez_so():
    db = _db()
    assert bestiario.resgatar_mundo(db, "eva", "o Rasgo", "p1", 1) is None  # ainda não completo
    _vencer_mundo(db, "eva", "o Rasgo")
    rasgo = next(m for m in bestiario.visao(db, "eva")["mundos"] if m["mundo"] == "o Rasgo")
    assert rasgo["completo"] and rasgo["lore"] and not rasgo["resgatado"]
    assert bestiario.resgatar_mundo(db, "eva", "o Rasgo", "p1", 2) == "po_de_vidro"
    assert bestiario.resgatar_mundo(db, "eva", "o Rasgo", "p1", 3) is None
    assert next(m for m in bestiario.visao(db, "eva")["mundos"] if m["mundo"] == "o Rasgo")["resgatado"]
    assert bestiario.resgatar_mundo(db, "eva", "Mundo Nenhum", "p1", 4) is None


def test_todo_mundo_tem_material_de_forja_e_toda_criatura_um_mundo_com_premio():
    from app.items import ITEMS

    assert all(ITEMS[material]["categoria"] == "material" for material, _lore in bestiario.MUNDOS.values())
    assert {c.mundo for c in bestiario.CRIATURAS} <= set(bestiario.MUNDOS)
    assert {c.tipo for c in bestiario.CRIATURAS} <= set(bestiario.TITULOS)
    for _m, lore in bestiario.MUNDOS.values():
        assert not termos_proibidos(lore)
    for titulo in bestiario.TITULOS.values():
        assert not termos_proibidos(titulo)


def test_titulos_do_bestiario_viram_conquistas():
    from app.profiles import ACHIEVEMENTS

    por_id = {a[0]: a for a in ACHIEVEMENTS}
    totais = bestiario.total_por_tipo()
    for tipo, total in totais.items():
        chave = f"bestiario_{tipo}"
        assert por_id[chave][1] == bestiario.TITULOS[tipo] and por_id[chave][4] == chave and por_id[chave][5] == total


async def _conta(client, usuario):
    token = (await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo1"})).json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    ficha = {"nome": "Lia", "origem": "Vale", "arquetipo": "Errante", "conceito": "",
             "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
    pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
    return h, pid


async def test_endpoint_do_premio_de_mundo(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, pid = await _conta(client, "premio_b")
        url = "/api/bestiario/mundos/recompensa"
        r = await client.post(url, headers=h, json={"mundo": "o Rasgo", "personagemId": pid})
        assert r.status_code == 409
        store = app.state.store
        uid = store._db.execute("SELECT user_id FROM characters WHERE id = ?", (pid,)).fetchone()[0]
        with store._lock, store._db:
            _vencer_mundo(store._db, uid, "o Rasgo")
        r = await client.post(url, headers=h, json={"mundo": "o Rasgo", "personagemId": pid})
        assert r.status_code == 200 and r.json()["item"] == "Pó de Vidro do Rasgo"
        mochila = json.loads(store._db.execute("SELECT satchel_json FROM characters WHERE id = ?", (pid,)).fetchone()[0])
        assert mochila["inventario"].count("Pó de Vidro do Rasgo") == 1
        assert (await client.post(url, headers=h, json={"mundo": "o Rasgo", "personagemId": pid})).status_code == 409
        assert (await client.post(url, headers=h, json={"mundo": "o Rasgo", "personagemId": "outro"})).status_code == 404
        client.cookies.clear()  # sem login: o cookie HttpOnly da sessão também sai
        assert (await client.post(url, json={"mundo": "o Rasgo", "personagemId": pid})).status_code == 401
    app.state.store.close()


def test_tela_tem_filtros_colecao_e_aviso():
    js = (RAIZ / "static" / "bestiario.js").read_text(encoding="utf-8")
    app_js = (RAIZ / "static" / "app.js").read_text(encoding="utf-8")
    html = (RAIZ / "static" / "index.html").read_text(encoding="utf-8")
    for trecho in ('["mundo", "Mundo"]', '["rank", "Rank"]', '["tipo", "Tipo"]', '"Sombras"', "Coleção e prêmios",
                   "/api/bestiario/mundos/recompensa", "Nova entrada no bestiário", "SELO_ETAPA"):
        assert trecho in js, trecho
    assert 'id: id("bestiario-novidade")' in (RAIZ / "static" / "missao-tela.js").read_text(encoding="utf-8")  # cartão 375
    assert "rpgBestiario.verificarNovas(" in app_js
