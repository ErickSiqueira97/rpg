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
    (lambda e: e["besta"].update(vida=99), "besta.vida: 99 fora da faixa 16 a 32"),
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
    # Cartão 159 (anti-spoiler): o objetivo do marco de combate não diz o nome da besta antes da cena.
    (lambda e: e["marcos"][3].update(pendente="Enfrentar o " + e["besta"]["nome"]), "nomeia a besta antes da cena"),
    (lambda e: e.update(title="x"), "use o nome em português"),
    (lambda e: e["marcos"][1].update(lugar="Poço seco da praça"), "é a partida ou a região inteira"),
    (lambda e: e["marcos"][1].update(lugar=e.get("mapa_lugar") or e["lugar"]), "é a partida ou a região inteira"),
    (lambda e: e["caca"][0].update(candidata=False), "fora do bestiário"),
    (lambda e: e.update(ameaca={"invencivel": True}), "exatamente um marco de fuga"),
    (lambda e: e["assets"].update(banner_status="provisoria_texto"), "banner provisório exige o motivo"),
    (lambda e: e["assets"].update(banner_formato="png"), "assets.banner_formato: um de"),
    (lambda e: e["assets"].update(banner_faixa_topo=10), "só com banner_formato: webp"),
    (lambda e: e["assets"].update(banner_formato="webp", banner_faixa_topo=-1), "um inteiro ≥ 0"),
    (lambda e: e["assets"].update(banner_formato="webp", banner_status="provisoria_texto", banner_motivo="x"),
     "webp pede uma arte de origem"),
])
def test_entrada_que_nao_fecha_e_recusada(repo, mexer, trecho):
    raiz, pacote, e = repo
    mexer(e)
    erros = E.validar(e, pacote, {"criaturas": {}})
    assert any(trecho in x for x in erros), erros


def test_nome_da_besta_vale_no_texto_revelado_depois_da_descoberta(repo):
    """Cartão 159: o nome da besta entra no pendente_revelado, que só sai com o marco da descoberta."""
    raiz, pacote, e = repo
    combate = e["marcos"][3]
    combate.update(pendente="Achar o que guarda o fim do caminho", pendente_revelado="Enfrentar o " + e["besta"]["nome"],
                   revela_quando=e["marcos"][2]["id"])
    assert not [x for x in E.validar(e, pacote, {"criaturas": {}}) if "nomeia a besta" in x or "revela_quando" in x]


def test_banner_com_o_selo_da_carta_e_recusado_pela_proporcao(repo, tmp_path):
    raiz, pacote, e = repo
    _imagem(pacote / "artes-limpas/arte-02.png", 936, 478)  # a carta com o selo tem 936×478
    with pytest.raises(AssetInvalido, match="proporção"):
        S.planejar(e, raiz, pacote)


# Banner pintado (assets.banner_formato: webp): faixa 3:1 em WebP de verdade, como os banners de docs/arte/banners.md.

def _pintado(repo, topo=100):
    raiz, pacote, e = repo
    _imagem(pacote / "artes-limpas/pintura.png", 2688, 1536)  # a arte aprovada do cervo tem esse tamanho (16:7)
    e["assets"].update(arte_origem="artes-limpas/pintura.png", banner_formato="webp", banner_faixa_topo=topo)
    return raiz, pacote, e


def test_banner_pintado_sai_em_webp_de_verdade_nos_dois_tamanhos_e_e_idempotente(repo):
    raiz, pacote, e = _pintado(repo)
    bestiario = json.loads((RAIZ / "data/bestiario.json").read_text(encoding="utf-8"))
    assert E.validar(e, pacote, bestiario) == []
    plano, escritas = _gerar(raiz, pacote, e)
    nomes = {m.caminho.relative_to(raiz).as_posix() for m in escritas}
    assert {"static/art/banners/labirinto-de-teste.webp", "static/art/banners/labirinto-de-teste-768.webp"} <= nomes
    assert not (raiz / "static/art/banners/labirinto-de-teste.svg").exists()
    for nome, tamanho, teto in (("labirinto-de-teste.webp", (1536, 512), 61_440), ("labirinto-de-teste-768.webp", (768, 256), 40_960)):
        caminho = raiz / "static/art/banners" / nome
        with Image.open(caminho) as img:
            assert (img.format, img.size) == ("WEBP", tamanho)
        assert caminho.stat().st_size <= teto
    missao = _missao_gerada(raiz, e)
    assert missao["banner"] == "labirinto-de-teste.webp"
    assert missao["assets"]["banner"]["formato"] == "webp" and missao["assets"]["banner"]["faixa_topo"] == 100
    licencas = (raiz / "LICENSES-ASSETS.md").read_text(encoding="utf-8")
    assert licencas.count("`static/art/banners/labirinto-de-teste.webp` e `static/art/banners/labirinto-de-teste-768.webp`") == 1
    antes = {p: p.read_bytes() for p in raiz.rglob("*") if p.is_file()}
    plano2, escritas2 = _gerar(raiz, pacote, e)
    assert escritas2 == [] and {m.tipo for m in plano2.mudancas} == {"igual"}
    assert antes == {p: p.read_bytes() for p in raiz.rglob("*") if p.is_file()}


def test_trocar_o_banner_de_svg_para_pintado_pede_force_e_troca_a_linha_da_licenca(repo):
    raiz, pacote, e = repo
    _gerar(raiz, pacote, e)
    raiz, pacote, e = _pintado((raiz, pacote, e))
    assert S.planejar(e, raiz, pacote).conflitos  # sem --force, nada se sobrescreve em silêncio
    _gerar(raiz, pacote, e, force=True)
    licencas = (raiz / "LICENSES-ASSETS.md").read_text(encoding="utf-8")
    assert "`static/art/banners/labirinto-de-teste.svg`" not in licencas
    assert licencas.count("`static/art/banners/labirinto-de-teste.webp`") == 1
    assert _missao_gerada(raiz, e)["banner"] == "labirinto-de-teste.webp"


def test_faixa_pintada_fora_da_arte_e_recusada(repo):
    raiz, pacote, e = _pintado(repo, topo=700)  # 2688/3 = 896 linhas; 700 + 896 passa das 1536
    with pytest.raises(AssetInvalido, match="sai da arte"):
        S.planejar(e, raiz, pacote)


# Item 3a da lapidação: um consumível do catálogo (app/items.py) na recompensa, entregue como item de mochila.

def _missao_gerada(raiz, e):
    return json.loads((raiz / "data/missoes" / f"{e['id']}.json").read_text(encoding="utf-8"))


def test_consumivel_do_catalogo_passa_e_entra_na_entrega_depois_do_item(repo):
    raiz, pacote, e = repo
    e["recompensa"]["consumivel"] = {"catalogo": "pocao_cura", "quantidade": 2}
    bestiario = json.loads((RAIZ / "data/bestiario.json").read_text(encoding="utf-8"))
    assert E.validar(e, pacote, bestiario) == []  # o catálogo vem do próprio jogo quando não é passado
    _gerar(raiz, pacote, e)
    dados = _missao_gerada(raiz, e)
    assert dados["entrega"]["itens"] == ["Anel do Reflexo", "Poção de Cura", "Poção de Cura"]
    assert dados["item"]["id"] == "anel_de_teste"  # o item de recompensa segue sendo o único equipamento
    assert "pocao_cura" not in json.dumps(dados) and "consumivel" not in json.dumps(dados["molde"])


def test_consumivel_sem_item_de_recompensa_gera_so_a_entrega(repo):
    raiz, pacote, e = repo
    e["recompensa"].pop("item")
    e["recompensa"]["consumivel"] = {"catalogo": "pocao_cura"}  # quantidade omitida vale 1
    assert E.validar(e, pacote, {"criaturas": {"reflexo_de_teste": {}}}) == []
    _gerar(raiz, pacote, e)
    dados = _missao_gerada(raiz, e)
    assert "item" not in dados and "item_apelidos" not in dados
    assert dados["entrega"] == {"poderes": [], "itens": ["Poção de Cura"]}


def test_consumivel_entregue_cai_na_mochila_como_a_pocao_do_catalogo(repo, monkeypatch):
    from app import poderes_mundo
    from app.engine.equipment import EQUIPMENT
    from app.items import ITEMS, id_por_nome

    raiz, pacote, e = repo
    e["recompensa"]["consumivel"] = {"catalogo": "pocao_cura", "quantidade": 2}
    _gerar(raiz, pacote, e)
    entrega = _missao_gerada(raiz, e)["entrega"]
    monkeypatch.setitem(poderes_mundo.RECOMPENSAS_PODER, e["id"], entrega)
    ficha, mundo = {}, {"inventario": ["Poção de Cura"]}
    assert poderes_mundo.conceder_recompensas(ficha, mundo, e["id"])
    assert mundo["inventario"].count("Poção de Cura") == 3
    assert id_por_nome("Poção de Cura") == "pocao_cura" and ITEMS["pocao_cura"]["categoria"] == "consumivel"
    assert "pocao_cura" not in EQUIPMENT
    assert poderes_mundo.conceder_recompensas(ficha, mundo, e["id"]) == []  # uma vez por herói


@pytest.mark.parametrize("consumivel, trecho", [
    ({"catalogo": "pocao_que_nao_existe"}, "'pocao_que_nao_existe' não existe em app/items.py"),
    ({"catalogo": "espada_longa"}, "'espada_longa' é arma, não consumível"),
    ({"catalogo": "Poção de Cura"}, "o id snake_case de um consumível"),
    ({}, "o id snake_case de um consumível"),
    ({"catalogo": "pocao_cura", "quantidade": 0}, "quantidade: inteiro de 1 a 3"),
    ({"catalogo": "pocao_cura", "quantidade": 4}, "quantidade: inteiro de 1 a 3"),
    ({"catalogo": "pocao_cura", "quantidade": "2"}, "quantidade: inteiro de 1 a 3"),
    ({"catalogo": "pocao_cura", "bonus": 2}, "recompensa.consumivel.bonus: só catalogo e quantidade"),
    ("pocao_cura", "recompensa.consumivel: um mapa"),
])
def test_consumivel_que_nao_e_do_catalogo_e_recusado(repo, consumivel, trecho):
    raiz, pacote, e = repo
    e["recompensa"]["consumivel"] = consumivel
    erros = E.validar(e, pacote, {"criaturas": {}})
    assert any(trecho in x for x in erros), erros


def test_o_gerador_reprova_a_entrada_com_consumivel_que_nao_e_consumivel(repo, tmp_path, capsys):
    import yaml

    from scripts import gerar_missao

    raiz, pacote, e = repo
    e["recompensa"]["consumivel"] = {"catalogo": "broquel", "quantidade": 1}
    caminho = tmp_path / "entrada.yaml"
    caminho.write_text(yaml.safe_dump(e, allow_unicode=True), encoding="utf-8")
    assert gerar_missao.main([str(caminho), "--pacote", str(pacote), "--dry-run"]) == 1
    saida = capsys.readouterr().err
    assert "ENTRADA REPROVADA" in saida and "'broquel' é escudo, não consumível" in saida


def test_409_rejeita_regressoes_antes_de_gerar(repo):
    _, pacote, e = repo
    bestiario = json.loads((RAIZ / "data/bestiario.json").read_text(encoding="utf-8"))
    e["abertura"] += " Quem percebe os sinais é o motor."
    e["cenas"][1] += " <estado>uma frase factual do que mudou</estado>"
    escolha = next(m["escolha"] for m in e["marcos"] if m.get("escolha"))
    escolha["opcoes"][0]["texto"] = escolha["opcoes"][1]["texto"]
    erros = E.validar(e, pacote, bestiario)
    assert any("P6" in erro and "abertura" in erro for erro in erros)
    assert any("P6" in erro and "cenas[1]" in erro for erro in erros)
    assert any("P1" in erro and "chip" in erro for erro in erros)


@pytest.mark.parametrize("arquivo", sorted(ENTRADA.parent.glob("*.yaml")), ids=lambda p: p.stem)
def test_409_entradas_revisadas_passam_no_filtro(arquivo):
    from scripts.gerador.portao import regressoes_da_entrada

    assert regressoes_da_entrada(E.ler(arquivo)) == []


@pytest.mark.parametrize("campo", ["nome_entrega", "selo"])
def test_409_recompensa_anunciada_precisa_ser_entregavel(repo, campo):
    _, pacote, e = repo
    bestiario = json.loads((RAIZ / "data/bestiario.json").read_text(encoding="utf-8"))
    assert E.validar(e, pacote, bestiario) == []
    if campo == "nome_entrega":
        e["recompensa"]["item"]["nome_entrega"] = "Anel errado"
    else:
        e["recompensa_mesa"]["nome"] = " "
    assert any("P3" in erro for erro in E.validar(e, pacote, bestiario))
