"""Fase 3 do mapeamento das referências: Bestiário 2 (data/bestiario.json e app/bestiario.py).

Tipo, vulnerabilidade, imunidade, lore, pergunta e pista para cada criatura; o combate aplica o que a ficha diz;
conhecimento em 4 etapas gravado só pelo motor; cada vitória conta uma vez por luta; 20 espécies comuns da rotina."""

import json
import re
import sqlite3
import unicodedata
from pathlib import Path

from app import bestiario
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
    roteiro = {c.id for c in bestiario.CRIATURAS if c.grupo != "rotina"}
    assert set(DADOS["criaturas"]) == roteiro and len(roteiro) == 107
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
    assert cobertos == {s.final_enemy[0] for s in ROTINAS.values()}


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
    fonte = (RAIZ / "app" / "engine" / "resolve.py").read_text(encoding="utf-8")
    trecho = fonte[fonte.index('enemy["lido"] = True'):]
    assert trecho.index("if total < dc") < trecho.index('enemy["lidoOk"] = True')
    assert 'living[0]["lidoOk"] = True' in fonte
