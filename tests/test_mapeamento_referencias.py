"""Fase 1 do mapeamento das referências: docs/referencias/mapeamento.json é só planejamento (o motor não o lê),
mas precisa bater com os registros do código e seguir as regras de nome do projeto."""

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import pytest

import app.contratos  # noqa: F401  (registram roteiros no CATALOG)
import app.missoes_c6  # noqa: F401
import app.missoes_c10  # noqa: F401
import app.travessias  # noqa: F401
from app.bestiario import CRIATURAS, DANO_NOMES
from app.engine.fontes import FONTES
from app.engine.habilidades import HABILIDADES
from app.grupo_historias import HISTORIAS
from app.items import ITEMS
from app.missions import CATALOG
from app.sagas import SAGAS
from app.techniques import TECNICAS
from app.termos import termos_proibidos

RAIZ = Path(__file__).resolve().parents[1] / "docs" / "referencias"
MAPA = json.loads((RAIZ / "mapeamento.json").read_text(encoding="utf-8"))

RANKS = ("E", "D", "C", "B", "A", "S", "S+")
TIPOS = ("saga", "campanha_grupo", "missao_solo", "contrato")
STATUS_ARCO = ("jogavel", "parcial", "sem_uso", "sistema")
TRIAGEM = ("ja_tem_arco", "rende_arco", "duplicata", "tropo", "fora")
TIPO_CRIATURA = ("aberracao", "besta", "celestial", "constructo", "corruptor", "dragao", "elemental", "fada",
                 "gigante", "humanoide", "limo", "monstruosidade", "morto_vivo", "planta")
ARMAS_SRD = ("espada_longa", "machado_grande", "rapieira", "espada_curta", "adaga", "bordao", "maca", "arco_curto",
             "arco_longo", "besta_leve", "besta_pesada", "montante")
LITORAL = re.compile(r"\b(mar|mares|mare|praia|porto|farol|faroleiro|sal|salinas|afogados?|coral|navio|conves|"
                     r"gaivota|cais|ondas?|barco|naufragio|costa|litoral|ilha|recife|ancora|marinheiro|concha|"
                     r"perola)\b")
GANCHOS = {"em_jogo", "pergunta", "virada", "proximo", "forma"}


def _fold(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", str(texto).lower()) if not unicodedata.combining(c))


def _arcos_dos_arquivos():
    ids = []
    for prefixo, arquivo in (("A", "arcos-anime"), ("L", "arcos-livros-filmes"), ("J", "arcos-jogos")):
        arcos = json.loads((RAIZ / f"{arquivo}.json").read_text(encoding="utf-8"))
        ids += [f"{prefixo}{i:02d}" for i in range(len(arcos))]
    return ids


def _registros():
    """Todo roteiro jogável do código: id -> (tipo, rank)."""
    out = {sid: ("saga", s.rank_minimo or "E") for sid, s in SAGAS.items()}
    out |= {gid: ("campanha_grupo", g.rank_minimo or "E") for gid, g in HISTORIAS.items()}
    out |= {mid: ("contrato" if m.contrato else "missao_solo", m.rank_minimo or "E") for mid, m in CATALOG.items()}
    return out


CONTEUDOS = {c["id"]: c for c in MAPA["conteudos"]}
UNIVERSOS = MAPA["universos"]
PERSONAGENS = [p for u in UNIVERSOS for p in u["personagens"]]
ITENS = [i for u in UNIVERSOS for i in u["itens"]]


# --------------------------------------------------------------------------- ids e campos


def test_ids_unicos_em_cada_lista():
    listas = {
        "arcos": [a["id"] for a in MAPA["arcos"]],
        "conteudos": [c["id"] for c in MAPA["conteudos"]],
        "universos": [u["id"] for u in UNIVERSOS],
        "personagens": [p["id"] for p in PERSONAGENS],
        "itens": [i["id"] for i in ITENS],
        "criaturas": [c["id"] for c in MAPA["criaturas"]],
        "obras": [o["id"] for o in MAPA["obras"]],
    }
    for nome, ids in listas.items():
        repetidos = [i for i, n in Counter(ids).items() if n > 1]
        assert not repetidos, (nome, repetidos)


def test_os_75_arcos_com_status_tipo_rank_e_motivo():
    assert [a["id"] for a in MAPA["arcos"]] == _arcos_dos_arquivos()
    assert len(MAPA["arcos"]) == 75
    for a in MAPA["arcos"]:
        assert a["status"] in STATUS_ARCO, a["id"]
        assert a["motivo"].strip(), a["id"]
        for campo in ("obra_interna", "arco_interno", "formato_json", "gancho_trabalho", "usado_em", "par"):
            assert campo in a, (a["id"], campo)
        if a["status"] == "sistema":
            assert a["tipo"] is None and a["rank"] is None
            continue
        assert a["tipo"] in TIPOS, a["id"]
        assert a["rank"] in RANKS, a["id"]


def test_arco_jogavel_aponta_roteiro_que_existe_e_os_outros_tem_peca_planejada():
    registros = _registros()
    for a in MAPA["arcos"]:
        if a["status"] == "jogavel":
            assert a["usado_em"], a["id"]
            assert all(r in registros for r in a["usado_em"]), a["id"]
            assert (a["tipo"], a["rank"]) == registros[a["usado_em"][0]], a["id"]
        elif a["status"] in ("parcial", "sem_uso"):
            assert not a["usado_em"], a["id"]
            peca = CONTEUDOS[a["planejado_em"]]
            assert peca["status"] == "planejado" and a["id"] in peca["arcos"], a["id"]
            assert (a["tipo"], a["rank"]) == (peca["tipo"], peca["rank"]), a["id"]
        if a["status"] == "parcial":
            assert a["uso_parcial"], a["id"]


def test_obras_triadas_na_ordem_do_obras_json_e_curadoria_a_parte():
    base = json.loads((RAIZ / "obras.json").read_text(encoding="utf-8"))
    do_json = [o for o in MAPA["obras"] if o["origem"] == "obras.json"]
    assert [o["titulo"] for o in do_json] == [o["titulo"] for o in base]
    assert len(do_json) == 278
    ids_arco = {a["id"] for a in MAPA["arcos"]}
    for o in MAPA["obras"]:
        assert o["triagem"] in TRIAGEM, o["titulo"]
        assert all(a in ids_arco for a in o["arcos"]), o["titulo"]
        if o["triagem"] == "ja_tem_arco":
            assert o["arcos"], o["titulo"]
        if o["conteudo_planejado"]:
            assert CONTEUDOS[o["conteudo_planejado"]]["status"] == "planejado"
    curadoria = [o for o in MAPA["obras"] if o["origem"] == "curadoria"]
    assert curadoria and all(o["arcos"] for o in curadoria)
    titulos = {_fold(o["titulo"]) for o in base}
    assert not any(_fold(o["titulo"]) in titulos for o in curadoria)


def test_aposta_e_cassino_ficam_fora():
    fora = {o["titulo"] for o in MAPA["obras"] if o["triagem"] == "fora"}
    assert {"Kakegurui", "No Game, No Life"} <= fora


# --------------------------------------------------------------------------- conteúdo e distribuição


def test_todo_roteiro_do_codigo_esta_no_mapeamento_com_o_mesmo_tipo_e_rank():
    jogaveis = {c["id"]: (c["tipo"], c["rank"]) for c in MAPA["conteudos"] if c["status"] == "jogavel"}
    assert jogaveis == _registros()


def test_conteudo_tem_campos_e_bloco_de_ganchos():
    """Fase 2: o jogável copia o gancho de data/ganchos.json; o planejado fica vazio até ser escrito."""
    ganchos = json.loads((RAIZ.parents[1] / "data" / "ganchos.json").read_text(encoding="utf-8"))["conteudos"]
    for c in MAPA["conteudos"]:
        assert c["tipo"] in TIPOS and c["rank"] in RANKS, c["id"]
        assert c["status"] in ("jogavel", "planejado", "em_producao", "descartado"), c["id"]
        assert set(c["ganchos"]) == GANCHOS, c["id"]
        if c["status"] == "jogavel":
            g = ganchos[c["id"]]
            assert c["ganchos"] == {"em_jogo": g["em_jogo"], "pergunta": g["pergunta"], "virada": g["virada"] or "",
                                    "proximo": g["proximo"] or "", "forma": g["forma"]}, c["id"]
        else:
            assert not any(c["ganchos"].values()), c["id"]
        if c["status"] == "planejado":
            assert c["arcos"] and c["universo"], c["id"]
            assert c.get("nome_trabalho") and c.get("resumo"), c["id"]


def test_distribuicao_hoje_bate_com_os_registros():
    hoje = MAPA["distribuicao"]["hoje"]
    contagem = Counter(_registros().values())
    for tipo in TIPOS:
        for rank in RANKS:
            assert hoje[tipo][rank] == contagem[(tipo, rank)], (tipo, rank)
    assert sum(hoje["saga"].values()) == len(SAGAS)
    assert sum(hoje["campanha_grupo"].values()) == len(HISTORIAS)
    assert sum(hoje["missao_solo"].values()) + sum(hoje["contrato"].values()) == len(CATALOG)
    assert MAPA["bestiario_hoje"] == len([c for c in CRIATURAS if c.grupo != "cacadas"])  # as do SRD contam à parte


def test_alvo_nunca_fica_abaixo_do_que_ja_existe():
    d = MAPA["distribuicao"]
    for tipo in TIPOS:
        for rank in RANKS:
            assert d["alvo"][tipo][rank] >= d["hoje"][tipo][rank], (tipo, rank)


# --------------------------------------------------------------------------- universos, personagens, itens, criaturas


def test_personagem_usa_so_o_que_ja_existe_no_motor():
    itens = {i["id"] for i in ITENS}
    for p in PERSONAGENS:
        assert p["nome"].strip() and p["papel"].strip(), p["id"]
        assert p["fonte_poder"] in FONTES, p["id"]
        assert p["tecnica"] in TECNICAS, p["id"]
        assert p["habilidade"] in HABILIDADES, p["id"]
        assert p["arma"] in ARMAS_SRD, p["id"]
        assert p["item"] is None or p["item"] in itens, p["id"]
        assert isinstance(p["regra_nova"], bool), p["id"]
        assert all(c in CONTEUDOS for c in p["aparece_em"]), p["id"]
    assert len(FONTES) == 14


def test_item_tem_custo_contrapartida_e_base_no_motor():
    for i in ITENS:
        assert i["custo"].strip() and i["contrapartida"].strip() and i["efeito"].strip(), i["id"]
        assert i["rank"] in RANKS, i["id"]
        assert isinstance(i["regra_nova"], bool), i["id"]
        if i["base_motor"] is None:
            assert i["regra_nova"] or "fonte" in i["custo"].lower(), i["id"]
        else:
            assert i["base_motor"] in ITEMS, i["id"]


def test_criatura_planejada_tem_ficha_de_bestiario():
    ids_uni = {u["id"] for u in UNIVERSOS}
    for c in MAPA["criaturas"]:
        assert c["tipo"] in TIPO_CRIATURA, c["id"]
        assert c["rank"] in RANKS, c["id"]
        assert c["universo"] in ids_uni, c["id"]
        for campo in ("resistencias", "vulnerabilidades", "imunidades"):
            assert all(t in DANO_NOMES for t in c[campo]), (c["id"], campo)
        assert not set(c["resistencias"]) & set(c["vulnerabilidades"]), c["id"]
        assert c["lore_curta"].strip() and c["pergunta"].strip().endswith("?"), c["id"]
        assert isinstance(c["pode_virar_sombra"], bool), c["id"]
    for u in UNIVERSOS:
        assert 4 <= len(u["personagens"]) <= 6, u["id"]
        assert 3 <= len(u["criaturas"]) <= 5, u["id"]
        assert sum(1 for c in MAPA["criaturas"] if c["universo"] == u["id"] and c["chefe"]) >= 1, u["id"]


# --------------------------------------------------------------------------- regras de nome


def _lotes_de_nomes():
    return {
        "conteudos": [c["nome_trabalho"] for c in MAPA["conteudos"] if c["status"] == "planejado"],
        "personagens": [p["nome"] for p in PERSONAGENS],
        "itens": [i["nome"] for i in ITENS],
        "criaturas": [c["nome"] for c in MAPA["criaturas"]],
    }


@pytest.mark.parametrize("lote", ["conteudos", "personagens", "itens", "criaturas"])
def test_no_maximo_1_em_5_nomes_novos_com_litoral(lote):
    nomes = _lotes_de_nomes()[lote]
    com_litoral = [n for n in nomes if LITORAL.search(_fold(n))]
    assert len(com_litoral) * 5 <= len(nomes), com_litoral


def test_nomes_novos_sem_termo_proibido_nem_nome_de_obra():
    obras = {_fold(a["obra_interna"]) for a in MAPA["arcos"]}
    obras = {o for nome in obras for o in nome.split(" / ") if len(o) > 3}
    for lote, nomes in _lotes_de_nomes().items():
        for nome in nomes:
            assert not termos_proibidos(nome), (lote, nome)
            assert not any(o in _fold(nome) for o in obras), (lote, nome)
    textos = [c.get("resumo", "") for c in MAPA["conteudos"]] + [c["lore_curta"] for c in MAPA["criaturas"]]
    textos += [c["pergunta"] for c in MAPA["criaturas"]] + [i["efeito"] for i in ITENS]
    for t in textos:
        assert not termos_proibidos(t), t


# --------------------------------------------------------------------------- poderes e itens das referências


def test_os_49_arquetipos_das_referencias_estao_no_motor():
    base = json.loads((RAIZ / "arquetipos.json").read_text(encoding="utf-8"))
    assert [(a["categoria"], a["nome_referencia"]) for a in MAPA["arquetipos"]] == [
        (cat, a["nome"]) for cat, lista in base.items() for a in lista]
    assert len(MAPA["arquetipos"]) == 49
    tabelas = {"sistemas_de_poder": FONTES, "magias": TECNICAS, "habilidades": HABILIDADES, "itens": ITEMS}
    raiz = RAIZ.parents[1]
    for a in MAPA["arquetipos"]:
        assert a["status"] == "implementado", a["nome_referencia"]
        if a["id_motor"].startswith("app/"):
            assert (raiz / a["id_motor"]).is_file(), a["nome_referencia"]
        else:
            assert a["id_motor"] in tabelas[a["categoria"]], a["nome_referencia"]
