"""Fase 2 do mapeamento das referências: os ganchos do conteúdo que já existe (data/ganchos.json, app/ganchos.py).

Cada conteúdo jogável tem uma pergunta, uma frase de fim e um próximo conteúdo; a tela recebe só o que o jogador
pode ver, e o narrador recebe em_jogo e a virada como segredo."""

import json
import re
import unicodedata
from pathlib import Path

import httpx
import pytest

import app.contratos  # noqa: F401  (registram roteiros no CATALOG)
import app.missoes_c6  # noqa: F401
import app.missoes_c10  # noqa: F401
import app.travessias  # noqa: F401
from app import ganchos
from app.config import Settings
from app.engine.npcs import mundo_publico
from app.factory import create_app
from app.grupo_historias import HISTORIAS
from app.missions import CATALOG
from app.progressao import marcar_conclusao
from app.rotina import LUGARES, MODELOS, ROTINAS
from app.sagas import SAGAS
from app.termos import termos_proibidos

RAIZ = Path(__file__).resolve().parents[1]
DADOS = json.loads((RAIZ / "data" / "ganchos.json").read_text(encoding="utf-8"))
MAPA = json.loads((RAIZ / "docs" / "referencias" / "mapeamento.json").read_text(encoding="utf-8"))
RANKS = ("E", "D", "C", "B", "A", "S")
LITORAL = re.compile(r"\b(mar|mares|mare|praia|porto|farol|faroleiro|sal|salinas|afogados?|coral|navio|conves|"
                     r"gaivota|cais|ondas?|barco|naufragio|costa|litoral|ilha|recife|ancora|marinheiro|concha|"
                     r"perola)\b")


def _fold(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", str(texto).lower()) if not unicodedata.combining(c))


def _registros():
    """id -> (rank, objeto do registro), na ordem dos registros."""
    out = {sid: ((s.rank_minimo or "E"), s) for sid, s in SAGAS.items()}
    out |= {gid: ((g.rank_minimo or "E"), g) for gid, g in HISTORIAS.items()}
    out |= {mid: ((m.rank_minimo or "E"), m) for mid, m in CATALOG.items()}
    return out


REGISTROS = _registros()


def _textos_para_o_jogador():
    for cid, g in DADOS["conteudos"].items():
        yield cid, g["pergunta"]
        yield cid, g["frase"]
        for eco in g.get("ecos") or []:
            yield cid, eco["frase"]
    for modelo, por_lugar in DADOS["rotina"].items():
        for lugar, frase in por_lugar.items():
            yield f"rotina {modelo}/{lugar}", frase


def _roteiro_final(cid):
    """O roteiro que fecha o conteúdo: a própria missão, o último ato da saga ou a última noite."""
    return next(r for r in ganchos._indice() if ganchos.conteudo_do_roteiro(r) == (cid, True))


def _mundo_no_fim(cid, decisao=""):
    return {"roteiroId": _roteiro_final(cid), "objetivoStatus": "concluida",
            "marcosConclusao": [{"id": "fim", "tipo": "final", "rotulo": "Fim"}],
            "progressoConclusao": {"fim": decisao} if decisao else {}}


def test_todo_conteudo_registrado_tem_gancho_completo():
    assert set(DADOS["conteudos"]) == set(REGISTROS)
    formas = set(DADOS["formas"])
    for cid, g in DADOS["conteudos"].items():
        assert g["em_jogo"] and g["pergunta"] and g["frase"], cid
        assert g["forma"] in formas, cid
        assert g["pergunta"].endswith("?"), cid
        if g["proximo"]:
            assert g["proximo"] in REGISTROS and g["proximo"] != cid, cid
            assert RANKS.index(REGISTROS[g["proximo"]][0]) >= RANKS.index(REGISTROS[cid][0]), cid


def test_a_forma_do_gancho_nao_repete_em_seguida_no_mesmo_rank():
    for rank in RANKS:
        formas = [DADOS["conteudos"][cid]["forma"] for cid, (r, _) in REGISTROS.items() if r == rank]
        for a, b in zip(formas, formas[1:]):
            assert a != b, (rank, formas)


def test_rotina_tem_uma_frase_por_modelo_e_lugar():
    modelos = {m[0] for m in MODELOS}
    lugares = {lugar["id"] for lugar in LUGARES}
    assert set(DADOS["rotina"]) == modelos
    for modelo, por_lugar in DADOS["rotina"].items():
        assert set(por_lugar) == lugares, modelo
    assert sum(len(v) for v in DADOS["rotina"].values()) == 20


def test_textos_sem_termo_proibido_e_com_pouco_litoral():
    textos = list(_textos_para_o_jogador())
    for onde, texto in textos:
        assert not termos_proibidos(texto), (onde, texto)
    com_litoral = [t for _, t in textos if LITORAL.search(_fold(t))]
    assert len(com_litoral) * 5 <= len(textos), com_litoral


def test_arco_origem_bate_com_o_mapeamento():
    for c in MAPA["conteudos"]:
        if c["status"] != "jogavel":
            continue
        _, registro = REGISTROS[c["id"]]
        assert sorted(registro.arco_origem) == sorted(c["arcos"]), c["id"]


def test_tela_recebe_a_pergunta_e_no_fim_a_frase_mas_nunca_o_segredo():
    for cid, g in DADOS["conteudos"].items():
        mundo = _mundo_no_fim(cid)
        mundo["objetivoStatus"] = "em_andamento"
        aberto = ganchos.publico(mundo)
        assert aberto == {"conteudo": cid, "pergunta": g["pergunta"]}, cid
        mundo["objetivoStatus"] = "concluida"
        fim = ganchos.publico(mundo)
        assert fim["frase"] == g["frase"] and fim["forma"] == g["forma"], cid
        if g["proximo"]:
            assert fim["proximo"]["id"] == g["proximo"] and fim["proximo"]["rank"] in RANKS, cid
        texto = json.dumps(fim, ensure_ascii=False)
        assert g["em_jogo"] not in texto and (not g["virada"] or g["virada"] not in texto), cid


def test_ato_do_meio_da_saga_mostra_a_pergunta_sem_a_frase_do_fim():
    saga = next(s for s in SAGAS.values() if len(s.atos) > 1 and s.atos[0].script is not None)
    mundo = {"roteiroId": saga.atos[0].script.id, "objetivoStatus": "concluida"}
    assert ganchos.publico(mundo) == {"conteudo": saga.id, "pergunta": DADOS["conteudos"][saga.id]["pergunta"]}


def test_mundo_publico_nao_vaza_em_jogo_virada_nem_ecos():
    cid = next(c for c, g in DADOS["conteudos"].items() if g["virada"])
    g = DADOS["conteudos"][cid]
    mundo = _mundo_no_fim(cid)
    mundo["ecosRecebidos"] = ["Eco: segredo do narrador."]
    publico = mundo_publico(mundo)
    assert "ecosRecebidos" not in publico
    assert publico["gancho"]["frase"] == g["frase"]
    texto = json.dumps(publico, ensure_ascii=False)
    assert g["em_jogo"] not in texto and g["virada"] not in texto and "segredo do narrador" not in texto


def test_narrador_recebe_em_jogo_virada_e_ecos():
    cid = next(c for c, g in DADOS["conteudos"].items() if g["virada"])
    g = DADOS["conteudos"][cid]
    mundo = _mundo_no_fim(cid)
    mundo["objetivoStatus"] = "em_andamento"
    mundo["ecosRecebidos"] = ["Eco: um filhote ronda a trilha."]
    linhas = "\n".join(ganchos.linhas_narrador(mundo))
    assert g["em_jogo"] in linhas and g["virada"] in linhas and g["pergunta"] in linhas
    assert "SEGREDO" in linhas.upper() and "um filhote ronda a trilha" in linhas


def test_rotina_concluida_mostra_frase_e_proximo_do_mesmo_mundo():
    rid = next(r for r in ROTINAS if "-cinzario-" in r and r.endswith("-c"))
    assert ganchos.publico({"roteiroId": rid, "objetivoStatus": "em_andamento"}) is None
    fim = ganchos.publico({"roteiroId": rid, "objetivoStatus": "concluida"})
    modelo = rid.split("-")[1]
    assert fim["frase"] == DADOS["rotina"][modelo]["cinzario"]
    if fim.get("proximo"):
        assert fim["proximo"]["mundo"] == "Cinzário" and fim["proximo"]["tipo"] != "saga"
        assert RANKS.index(fim["proximo"]["rank"]) >= RANKS.index("C")


def test_eco_muda_o_fim_e_chega_ao_conteudo_ligado():
    cid = "contrato-fenda-rubra"
    eco = DADOS["conteudos"][cid]["ecos"][0]
    sem_eco = ganchos.publico(_mundo_no_fim(cid, "Decido destruir o ninho inteiro."))
    assert sem_eco["frase"] == DADOS["conteudos"][cid]["frase"]
    mundo = _mundo_no_fim(cid, "Decido poupar a ninhada e levá-la para longe.")
    assert ganchos.publico(mundo)["frase"] == eco["frase"]
    ficha = ganchos.registrar_eco({}, mundo)
    assert ficha[ganchos.CAMPO_ECOS][eco["id"]]["para"] == eco["proximo"]
    alvo = next(r for r in ganchos._indice() if ganchos.conteudo_do_roteiro(r)[0] == eco["proximo"])
    assert ganchos.ecos_para(ficha, alvo) == [eco["narrador"]]
    assert ganchos.ecos_para(ficha, "contrato-vale-desbotado") == []
    assert ganchos.registrar_eco({}, _mundo_no_fim(cid, "Destruo o ninho.")) == {}


def test_perguntas_em_aberto_somem_quando_o_proximo_e_concluido():
    assert ganchos.perguntas_em_aberto({}) == []
    cid = next(c for c, g in DADOS["conteudos"].items() if g["proximo"])
    proximo = DADOS["conteudos"][cid]["proximo"]
    ficha = marcar_conclusao({}, _roteiro_final(cid))
    perguntas = ganchos.perguntas_em_aberto(ficha)
    assert [p["de"]["id"] for p in perguntas] == [cid]
    assert perguntas[0]["proximo"]["id"] == proximo and perguntas[0]["frase"]
    ficha = marcar_conclusao(ficha, _roteiro_final(proximo))
    assert cid not in [p["de"]["id"] for p in ganchos.perguntas_em_aberto(ficha)]
    muitos = {}
    for c in DADOS["conteudos"]:
        muitos = marcar_conclusao(muitos, _roteiro_final(c))
    assert len(ganchos.perguntas_em_aberto(muitos)) <= ganchos.MAX_PERGUNTAS


@pytest.mark.asyncio
async def test_endpoint_de_perguntas(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "ganchos_p", "senha": "segredo1"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        ficha = {"nome": "Lia", "origem": "Vale", "arquetipo": "Errante", "conceito": "",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        r = await client.get(f"/api/personagens/{pid}/perguntas", headers=h)
        assert r.status_code == 200 and r.json() == {"perguntas": []}
        client.cookies.clear()  # sem login: o cookie HttpOnly da sessão também sai
        assert (await client.get(f"/api/personagens/{pid}/perguntas")).status_code == 401
    app.state.store.close()


def test_campanha_em_grupo_recebe_o_eco_na_primeira_noite():
    origem = "livro-do-sal"
    eco = DADOS["conteudos"][origem]["ecos"][0]
    campanha = HISTORIAS[eco["proximo"]]
    ficha = ganchos.registrar_eco({}, _mundo_no_fim(origem, "Uso os segredos do livro para chantagear o conselho."))
    assert ganchos.ecos_para(ficha, campanha.atos[0].script.id) == [eco["narrador"]]
    assert ganchos.ecos_para({}, campanha.atos[0].script.id) == []
