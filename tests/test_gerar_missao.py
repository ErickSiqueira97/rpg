"""O importador de missões (scripts/gerar_missao.py) num repositório de mentira: gera, é idempotente, recusa o
que não fecha e nunca sobrescreve em silêncio. A entrada é a da Missão 02, com imagens sintéticas no lugar das
do pacote (o pacote nunca entra no repositório)."""

import copy
import difflib
import json
import math
import shutil
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from app import nevoa
from scripts.gerador import entrada as E
from scripts.gerador import superficies as S
from scripts.gerador.assets import AssetInvalido

RAIZ = Path(__file__).resolve().parents[1]
ENTRADA = RAIZ / "scripts/gerador/entradas/labirinto-dos-espelhos-quebrados.yaml"
COPIAR = ("data/bestiario.json", "data/ganchos.json", "docs/referencias/mapeamento.json", "LICENSES-ASSETS.md",
          "static/arte-ia.js")


def _imagem(caminho: Path, largura: int, altura: int) -> None:
    img = Image.new("RGB", (largura, altura))
    d = ImageDraw.Draw(img)
    for x in range(largura):
        d.line([(x, 0), (x, altura - 1)], fill=(int(60 + 50 * math.sin(x / 40)), 40 + x % 120, 90))
    img.save(caminho)


@pytest.fixture
def repo(tmp_path):
    raiz = tmp_path / "repo"
    for rel in COPIAR:
        (raiz / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(RAIZ / rel, raiz / rel)
    pacote = tmp_path / "pacote"
    (pacote / "artes-limpas").mkdir(parents=True)
    (pacote / "mapas").mkdir()
    _imagem(pacote / "artes-limpas/arte-02.png", 936, 410)
    _imagem(pacote / "mapas/salas-do-espelho-encantado.png", 1920, 1080)
    e = E.ler(ENTRADA)
    e["id"] = "labirinto-de-teste"  # não colide com a missão já gerada no repositório de verdade
    e["besta"]["id"] = e["marcos"][3]["besta"] = "reflexo_de_teste"
    e["caca"][0]["especie"] = "reflexo_de_teste"
    e["recompensa"]["item"]["id"] = "anel_de_teste"
    e["assets"]["mapa"]["conferido_visualmente"] = True
    return raiz, pacote, e


def _gerar(raiz, pacote, e, force=False):
    plano = S.planejar(e, raiz, pacote, force=force)
    assert not plano.conflitos, plano.conflitos
    return plano, S.aplicar(plano)


def test_a_entrada_da_missao_02_passa_na_validacao_com_os_assets_do_pacote(repo):
    raiz, pacote, e = repo
    bestiario = json.loads((RAIZ / "data/bestiario.json").read_text(encoding="utf-8"))
    assert E.validar(e, pacote, bestiario) == []


def test_gera_todas_as_superficies_e_rodar_de_novo_nao_muda_nada(repo):
    raiz, pacote, e = repo
    plano, escritas = _gerar(raiz, pacote, e)
    nomes = {m.caminho.relative_to(raiz).as_posix() for m in escritas}
    assert nomes == {
        "data/missoes/labirinto-de-teste.json", "data/mapas/missao-labirinto-de-teste.json",
        "static/img/mapas/labirinto-de-teste.svg", "static/art/banners/labirinto-de-teste.svg",
        "static/art/banners/labirinto-de-teste-768.webp", *COPIAR}
    antes = {p: p.read_bytes() for p in raiz.rglob("*") if p.is_file()}
    plano2, escritas2 = _gerar(raiz, pacote, e)
    assert escritas2 == [] and {m.tipo for m in plano2.mudancas} == {"igual"}
    assert antes == {p: p.read_bytes() for p in raiz.rglob("*") if p.is_file()}


def test_registros_recebem_so_a_entrada_e_as_contagens_calculadas(repo):
    raiz, pacote, e = repo
    mapa_antes = json.loads((raiz / "docs/referencias/mapeamento.json").read_text(encoding="utf-8"))
    plano, _ = _gerar(raiz, pacote, e)
    mapa = json.loads((raiz / "docs/referencias/mapeamento.json").read_text(encoding="utf-8"))
    assert mapa["distribuicao"]["hoje"]["missao_solo"]["D"] == mapa_antes["distribuicao"]["hoje"]["missao_solo"]["D"] + 1
    assert mapa["distribuicao"]["alvo"]["missao_solo"]["D"] >= mapa["distribuicao"]["hoje"]["missao_solo"]["D"]
    assert mapa["bestiario_hoje"] == mapa_antes["bestiario_hoje"] + 1
    assert [c["id"] for c in mapa["conteudos"]].count("labirinto-de-teste") == 1
    ganchos = json.loads((raiz / "data/ganchos.json").read_text(encoding="utf-8"))["conteudos"]
    assert ganchos["labirinto-de-teste"]["forma"] == "criatura_foge"
    # O diff do arquivo é só a entrada nova: as outras linhas não mudam de lugar nem de formato.
    velho = (RAIZ / "data/ganchos.json").read_text(encoding="utf-8").splitlines()
    novo = (raiz / "data/ganchos.json").read_text(encoding="utf-8").splitlines()
    removidas = [linha for linha in difflib.ndiff(velho, novo) if linha.startswith("- ")]
    assert removidas in ([], ["-   }"])  # só a vírgula da entrada anterior; nada mais muda de lugar ou de formato
    licencas = (raiz / "LICENSES-ASSETS.md").read_text(encoding="utf-8")
    assert licencas.count("`static/img/mapas/labirinto-de-teste.svg`") == 1
    assert "pendentes de confirmação" in licencas.split("labirinto-de-teste.svg`", 1)[1].split("\n", 1)[0]
    assert '"anel_de_teste": "acessorios/anel-giz"' in (raiz / "static/arte-ia.js").read_text(encoding="utf-8")


def test_mapa_segue_o_molde_e_os_pesos(repo):
    raiz, pacote, e = repo
    plano, _ = _gerar(raiz, pacote, e)
    mapa = json.loads((raiz / "data/mapas/missao-labirinto-de-teste.json").read_text(encoding="utf-8"))
    assert [o["marco"] for o in mapa["objetivos"]] == [m["id"] for m in e["marcos"]]
    assert (mapa["entrada"]["x"], mapa["entrada"]["y"]) == (120, 580)
    assert all(110 <= o["x"] <= 890 and 120 <= o["y"] <= 600 for o in mapa["objetivos"])
    assert mapa["fundo"] == "/static/img/mapas/labirinto-de-teste.svg?v=1"
    assert plano.assets["mapa"]["largura"] == 1600 and plano.assets["mapa"]["webp_bytes"] <= 600_000
    assert (plano.assets["banner"]["largura"], plano.assets["banner"]["altura"]) == (936, 410)
    assert plano.assets["banner"]["svg_bytes"] <= 140_000 and plano.assets["banner"]["svg_768_bytes"] <= 40_960  # MAX_BANNER_LEVE de test_arte_ia
    svg = (raiz / "static/art/banners/labirinto-de-teste-768.webp").read_text(encoding="utf-8")
    assert svg.startswith('<svg xmlns="http://www.w3.org/2000/svg" width="768" height="336"')


def test_missao_gerada_sai_com_a_nevoa_e_a_checklist_confere(repo, monkeypatch):
    from app import mapas
    from scripts import gerar_missao

    raiz, pacote, e = repo
    _gerar(raiz, pacote, e)
    mapa = json.loads((raiz / "data/mapas/missao-labirinto-de-teste.json").read_text(encoding="utf-8"))
    assert nevoa.RAIO_MIN <= mapa["nevoa"]["raio"] <= nevoa.RAIO_MAX
    # A missão recém-gerada, carregada no jogo: a névoa cobre e revela sem passo manual.
    dados = mapas._dados
    monkeypatch.setattr(mapas, "_dados", lambda nome: mapa if nome == "missao-labirinto-de-teste" else dados(nome))
    monkeypatch.setitem(mapas.CATALOG, "labirinto-de-teste", mapas.CATALOG["labirinto-dos-espelhos-quebrados"])
    assert nevoa.conferir("labirinto-de-teste") == []
    # A validação embutida do importador roda essa conferência e exige os dados no mapa.
    assert "tests/test_nevoa.py" in gerar_missao.TESTES_AMARRADOS
    assert "erros += conferir_nevoa(mid)" in gerar_missao.AUTOCONFERENCIA and '.get("nevoa")' in gerar_missao.AUTOCONFERENCIA


def test_o_mapa_da_missao_02_no_repositorio_e_o_que_o_gerador_escreve():
    texto = S._json(S.mapa_json(E.ler(ENTRADA), True), 2)
    assert (RAIZ / "data/mapas/missao-labirinto-dos-espelhos-quebrados.json").read_text(encoding="utf-8") == texto


def test_id_ja_gerado_com_outro_conteudo_pede_force(repo):
    raiz, pacote, e = repo
    _gerar(raiz, pacote, e)
    outra = copy.deepcopy(e)
    outra["titulo"] = "O Labirinto Reescrito"
    plano = S.planejar(outra, raiz, pacote)
    assert any("já existe com outro conteúdo" in c for c in plano.conflitos)
    _, escritas = _gerar(raiz, pacote, outra, force=True)
    assert json.loads((raiz / "data/missoes/labirinto-de-teste.json").read_text(encoding="utf-8"))["titulo"] == "O Labirinto Reescrito"
    mapa = json.loads((raiz / "docs/referencias/mapeamento.json").read_text(encoding="utf-8"))
    antes = json.loads((RAIZ / "docs/referencias/mapeamento.json").read_text(encoding="utf-8"))
    assert mapa["distribuicao"]["hoje"]["missao_solo"]["D"] == antes["distribuicao"]["hoje"]["missao_solo"]["D"] + 1


def test_id_de_conteudo_feito_a_mao_nem_force_resolve(repo):
    raiz, pacote, e = repo
    e["id"] = "livro-do-sal"
    assert any("nem --force" in c for c in S.planejar(e, raiz, pacote, force=True).conflitos)


def test_dry_run_nao_escreve(repo):
    raiz, pacote, e = repo
    antes = {p: p.read_bytes() for p in raiz.rglob("*") if p.is_file()}
    plano = S.planejar(e, raiz, pacote)
    assert any(m.tipo == "criado" for m in plano.mudancas)
    assert antes == {p: p.read_bytes() for p in raiz.rglob("*") if p.is_file()}


@pytest.mark.parametrize("mexer, trecho", [
    (lambda e: e["besta"].update(vida=99), "besta.vida: 99 fora da faixa 12 a 32"),
    (lambda e: e["besta"].update(ca=20), "besta.ca: 20 fora da faixa"),
    (lambda e: e["besta"].update(vulnerabilidades=["contundente"]), "dano de arma"),
    (lambda e: e["assets"]["mapa"].update(conferido_visualmente=False), "conferido_visualmente: true"),
    (lambda e: e["marcos"][2].pop("escolha"), "exatamente um marco com escolha"),
    (lambda e: e["marcos"][2]["escolha"]["opcoes"].pop(), "de 2 a 4 opções"),
    (lambda e: e.update(tipo="campanha"), "campanha não é um tipo gerável"),
    (lambda e: e.update(herois={"min": 1, "max": 9}), "max <= 8"),
    (lambda e: e.pop("selo_origem"), "selo_origem: obrigatório"),
    (lambda e: e["recompensa"].update(xp=300), "recompensa.xp"),
    (lambda e: e["marcos"][3].update(credito="local_alcancado"), "marco de combate credita por inimigo_superado"),
    (lambda e: e["marcos"][0].update(credito="o narrador conta"), "credito precisa ser um de"),
    (lambda e: e.update(title="x"), "use o nome em português"),
    (lambda e: e["marcos"][1].update(lugar="Poço seco da praça"), "é a partida ou a região inteira"),
    (lambda e: e["marcos"][1].update(lugar=e.get("mapa_lugar") or e["lugar"]), "é a partida ou a região inteira"),
    (lambda e: e["caca"][0].update(candidata=False), "fora do bestiário"),
    (lambda e: e.update(ameaca={"invencivel": True}), "exatamente um marco de fuga"),
    (lambda e: e["assets"].update(banner_status="provisoria_texto"), "banner provisório exige o motivo"),
])
def test_entrada_que_nao_fecha_e_recusada(repo, mexer, trecho):
    raiz, pacote, e = repo
    mexer(e)
    erros = E.validar(e, pacote, {"criaturas": {}})
    assert any(trecho in x for x in erros), erros


def test_banner_com_o_selo_da_carta_e_recusado_pela_proporcao(repo, tmp_path):
    raiz, pacote, e = repo
    _imagem(pacote / "artes-limpas/arte-02.png", 936, 478)  # a carta com o selo tem 936×478
    with pytest.raises(AssetInvalido, match="proporção"):
        S.planejar(e, raiz, pacote)
