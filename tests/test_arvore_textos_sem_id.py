"""Árvore ARV3 + ARV4 (auditoria "sem cara de IA" de 23/12): o texto que o servidor monta para o jogador ler.

Travam: nenhum motivo, falta ou efeito da Árvore e das técnicas sai com o id cru sem acento ("pede forca 12",
"mod de dano trovao"), nem com o tipo de dano substantivo sem o "de" ("dano fogo"), nem com o rótulo de título da
camada colado no meio da frase ("A camada IV — Assinatura pede…"). E o motivo de outra Via, que se repete em dezenas de
nós, é uma frase curta."""

import re

import httpx
import pytest

from app import arvore, arvore_tela
from app.arvore import arvore_nova, camada_na_frase, falta_atributo, nos
from app.engine.combat import DANO_NOMES
from app.engine.math import ATTR_NAMES
from app.techniques import TECNICAS, publica
from tests.test_arvore_tela import _app, _ficha, _heroi_api, heroi

# Ids que só existem sem acento: se aparecem como palavra no texto, é o id vazando, não o rótulo.
IDS_CRUS = sorted({i for i, r in {**ATTR_NAMES, **DANO_NOMES}.items() if i != r.lower()})
ID_CRU = re.compile(r"\b(" + "|".join(IDS_CRUS) + r")\b")
CAMADA_COM_TRAVESSAO = re.compile(r"camada [IVX]+ —")
DANO_SEM_DE = re.compile(r"\bdano (" + "|".join(DANO_NOMES[d] for d in ("acido", "energia", "fogo", "frio", "trovao",
                                                                            "veneno")) + r")\b")
CAMPOS = {"texto", "motivo", "efeito", "mensagem", "requisito", "linhas"}
ACESOS = ("grimorio_centelha", "grimorio_sopro_geada", "grimorio_vida_falsa", "grimorio_raio_gelo")


def _defeitos(texto: str) -> list[str]:
    return [p.pattern for p in (ID_CRU, CAMADA_COM_TRAVESSAO, DANO_SEM_DE) if p.search(texto)]


def _textos(dado, chave=""):
    """Todo texto dos campos lidos pelo jogador, em qualquer profundidade da resposta."""
    if isinstance(dado, dict):
        for k, v in dado.items():
            yield from _textos(v, k)
    elif isinstance(dado, list):
        for v in dado:
            yield from _textos(v, chave)
    elif isinstance(dado, str) and chave in CAMPOS and dado:
        yield chave, dado


def test_os_padroes_pegam_o_texto_velho():
    """A régua morde: os textos que a auditoria mediu no main 8c315458 caem nela."""
    for velho in ("A camada III — Maestria inicial pede forca 12; você tem 8.", "pede essencia 15", "pede percepcao 14",
                  "3d6 + mod de dano trovao (ataque contra a CA)", "3d6 + mod de dano fogo (ataque contra a CA)",
                  "Fora da sua Via não se vai mais fundo do que dentro: a sua técnica mais funda é da camada III — "
                  "Maestria inicial."):
        assert _defeitos(velho), velho


def test_portao_de_atributo_diz_o_rotulo_e_a_camada_sem_travessao():
    """Todo portão de atributo de todo nó, com o herói fraco em tudo: a falta usa o rótulo e a camada entre parênteses."""
    fraco = {a: 3 for a in ATTR_NAMES}
    vistos = set()
    for via in ("grimorio", "fe", "folego_interior", "pacto"):
        sheet = heroi(nivel=20, viaId=via)
        for no in nos().values():
            texto = falta_atributo(sheet, no, fraco)
            if not no.get("portao"):
                assert texto == ""
                continue
            assert texto.startswith(camada_na_frase(no["camada"], "A") + " pede "), texto
            assert not _defeitos(texto), texto
            vistos.update(r for r in ATTR_NAMES.values() if f" pede {r} " in texto)
    assert vistos >= {"Força", "Essência", "Percepção", "Intelecto"}, vistos
    assert camada_na_frase(3, "A") == "A camada IV (Assinatura)"


def test_efeito_gerado_diz_o_tipo_de_dano_pelo_rotulo():
    gerados = [publica(t)["efeito"] for t in TECNICAS.values() if not t.get("descricao") and t["modo"] == "ataque"]
    assert len(gerados) >= 26
    for efeito in gerados:
        assert not _defeitos(efeito), efeito
    todos = {publica(t)["efeito"] for t in TECNICAS.values()}
    assert "dano de trovão: 3d6 + mod (ataque contra a CA)" in todos
    assert "dano necrótico: 3d6 + mod (ataque contra a CA)" in todos
    assert not [e for e in todos if _defeitos(e)]


def test_motivo_de_outra_via_e_curto_e_diz_a_camada_uma_vez():
    """O motivo que se repete nos nós de outra Via: uma frase, a camada uma vez, sem a sentença longa de antes."""
    indice = nos()
    sheet = heroi(nivel=20, acesos={t: "ponto" for t in ACESOS}, mestres=("1",))
    motivos = {arvore._barrado_pelo_dip(sheet, no, indice) for no in indice.values()} - {""}
    assert motivos, "o herói deveria ter nós de outra Via fundos demais"
    for motivo in motivos:
        assert motivo.count("camada") == 1 and len(motivo) <= 100 and not _defeitos(motivo), motivo
        assert "não se vai mais fundo" not in motivo


@pytest.mark.asyncio
async def test_api_da_arvore_e_das_tecnicas_sem_id_cru(tmp_path, ligada):
    """O que o jogador lê, direto das rotas: Árvore inteira (209 nós, faltas, Mestres) e o hub de técnicas."""
    app = _app(tmp_path, True)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, cid, _ = await _heroi_api(client, store, {"arvore": {**arvore_nova(), "nos": {t: {"origem": "ponto"} for t in ACESOS},
                                                                 "gastos": 0, "mestres": {"1": {"em": 0, "runas": 0}}},
                                                      "nivel": 6})
        ficha = _ficha(store, cid)
        ficha.attributes = {a: 8 for a in ATTR_NAMES}
        store.update_character(ficha)
        resp = await client.get(f"/api/personagens/{cid}/arvore", headers=h)
        assert resp.status_code == 200
        corpo = resp.json()
        tipos = {f["tipo"] for n in corpo["nos"] for f in n["faltas"]}
        assert {"dip", "atributo"} <= tipos, tipos
        textos = list(_textos(corpo))
        tecnicas = await client.get(f"/api/personagens/{cid}/tecnicas", headers=h)
        assert tecnicas.status_code == 200
        textos += list(_textos(tecnicas.json()))
        recusa = await client.post(f"/api/personagens/{cid}/arvore/aprender", headers=h, json={"no": "grimorio_relampago"})
        assert recusa.status_code == 400
        textos += list(_textos(recusa.json()))
    store.close()
    assert len(textos) > 200
    ruins = sorted({t for _, t in textos if _defeitos(t)})
    assert not ruins, ruins[:10]


@pytest.fixture
def ligada(monkeypatch):
    monkeypatch.setenv("FEATURE_ARVORE", "1")


def test_tela_e_motor_usam_o_mesmo_texto():
    """A carta (faltas) e a recusa do motor saem da mesma função: trocar o texto num lugar troca nos dois."""
    indice = nos()
    sheet = heroi(nivel=6, acesos={t: "ponto" for t in ACESOS}, mestres=("1",))
    no = indice["grimorio_relampago"]
    fraco = {a: 8 for a in ATTR_NAMES}
    faltas = arvore_tela.faltas(sheet, {"runas": 0}, fraco, no, indice)
    atributo = next(f["texto"] for f in faltas if f["tipo"] == "atributo")
    assert atributo == "A camada III (Maestria inicial) pede Intelecto 12; você tem 8."
