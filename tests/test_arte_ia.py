"""Arte de IA aprovada (ART-BIBLE, 02/12/2026): arquivos, mapa do front-end e ids do catálogo."""

import json
from pathlib import Path

from app import catalog, items
from app.portraits import is_gallery_id

RAIZ = Path(__file__).resolve().parents[1]
IMG = RAIZ / "static" / "img"
MAPA_JS = RAIZ / "static" / "arte-ia.js"
# Metas do prompt de otimização (02/12/2026): ícone até ~12 KB, retrato de 384 px até 45 KB.
MAX_ICONE = 13 * 1024
MAX_RETRATO = 45 * 1024
MAX_BANNER_LEVE = 40 * 1024


def _mapa() -> dict:
    texto = MAPA_JS.read_text(encoding="utf-8")
    return json.loads(texto.split("window.rpgArteIA = ", 1)[1].rsplit(";", 1)[0])


def _ids(colecao) -> set[str]:
    if isinstance(colecao, dict):
        return set(colecao)
    return {c["id"] if isinstance(c, dict) else c for c in colecao}


def test_todo_arquivo_do_manifest_existe_e_tem_id_do_catalogo():
    manifest = json.loads((IMG / "itens" / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest) == 168
    for entrada in manifest:
        assert entrada["id"], entrada["slug"]
        for lado, caminho in entrada["arquivos"].items():
            arquivo = RAIZ / caminho.lstrip("/")
            assert arquivo.exists(), caminho
            assert lado in {"64", "128", "256"}


def test_mapa_do_front_aponta_para_arquivos_e_ids_reais():
    mapa = _mapa()
    validos = {
        "itens": set(items.ITEMS),
        "classes": _ids(catalog.CLASS_STATS),
        "vias": _ids(catalog.VIAS),
        "espacos": {"arma", "distancia", "escudo", "armadura", "cabeca", "maos", "pes", "manto", "acessorio"},
    }
    for tipo, ids in validos.items():
        for iid, base in mapa[tipo].items():
            assert iid in ids, (tipo, iid)
            for lado in mapa["lados"]:
                assert (IMG / "itens" / f"{base}-{lado}.webp").exists(), (tipo, iid, lado)
    # Tudo do catálogo que não é cosmético da mesa tem gravura; os cosméticos ficam em SVG. Os épicos trazem a
    # gravura no próprio item (`arte`), fora da primeira tela.
    for iid, item in items.ITEMS.items():
        if item.get("arte"):
            assert iid not in mapa["itens"], iid
            for lado in mapa["lados"]:
                assert (IMG / "itens" / f"{item['arte']}-{lado}.webp").exists(), (iid, lado)
    sem_arte = {i for i, it in items.ITEMS.items() if i not in mapa["itens"] and not it.get("arte")}
    # Fase 1d: as armas de fogo esperam gravura própria com o desenho de arma de fogo (forma arma_fogo), em vez da besta.
    assert all(items.ITEMS[i].get("categoria") == "cosmetico" or items.ITEMS[i].get("forma") == "arma_fogo" for i in sem_arte), sorted(sem_arte)
    assert set(mapa["classes"]) == validos["classes"]
    assert set(mapa["vias"]) == validos["vias"]
    assert set(mapa["espacos"]) == validos["espacos"]


def test_derivados_tem_tamanho_razoavel():
    for arquivo in (IMG / "itens").rglob("*.webp"):
        assert arquivo.stat().st_size <= MAX_ICONE, arquivo.name
    for arquivo in (IMG / "retratos").rglob("*.webp"):
        assert arquivo.stat().st_size <= MAX_RETRATO, arquivo.name


def test_retratos_de_raca_resolvem_pelo_id_de_galeria():
    mapa = _mapa()
    racas = _ids(catalog.RACES)
    assert set(mapa["racas"]) == racas, sorted(racas - set(mapa["racas"]))
    assert len(racas) == 19
    for rid in mapa["racas"]:
        assert rid in racas
        assert is_gallery_id("raca:" + rid)
        for largura in mapa["larguras"]:
            assert (IMG / "retratos" / "racas" / f"{rid}-{largura}.webp").exists(), (rid, largura)


def test_html_carrega_o_mapa_antes_do_inventario():
    html = (RAIZ / "static" / "index.html").read_text(encoding="utf-8")
    assert html.index("/static/arte-ia.js") < html.index("/static/inventario.js")


def test_paginas_usam_a_mesma_versao_dos_estaticos():
    """Com ?v= o navegador guarda o arquivo por um ano: duas páginas não podem pedir o mesmo
    arquivo com versões diferentes (uma delas ficaria presa ao conteúdo antigo)."""
    import re

    versoes: dict[str, set[str]] = {}
    for pagina in (RAIZ / "static").glob("*.html"):
        for caminho, v in re.findall(r"(/static/[\w/.\-]+)\?v=([0-9a-z]+)", pagina.read_text(encoding="utf-8")):
            versoes.setdefault(caminho, set()).add(v)
    divergentes = {c: v for c, v in versoes.items() if len(v) > 1}
    assert not divergentes, divergentes




def test_banners_tem_versao_leve():
    pasta = RAIZ / "static" / "art" / "banners"
    originais = [a for a in pasta.glob("*.webp") if not a.stem.endswith("-768")]
    for arquivo in originais:
        leve = arquivo.with_name(arquivo.stem + "-768.webp")
        assert leve.exists(), leve.name
        assert leve.stat().st_size < arquivo.stat().st_size, leve.name


def test_banner_leve_tem_peso_de_cartao():
    for arquivo in (RAIZ / "static" / "art" / "banners").glob("*-768.webp"):
        assert arquivo.stat().st_size <= MAX_BANNER_LEVE, arquivo.name


def test_img_do_html_tem_tamanho_alt_e_carga_preguicosa():
    """Toda <img> de arte no HTML tem width e height (sem salto de layout), alt e loading."""
    import re

    for pagina in (RAIZ / "static").glob("*.html"):
        for tag in re.findall(r"<img[^>]*>", pagina.read_text(encoding="utf-8")):
            for atributo in ("width=", "height=", "alt=", "loading=", "decoding="):
                assert atributo in tag, (pagina.name, atributo, tag[:80])
            caminho = re.search(r'src="(/static/[^"?]+)', tag)
            if caminho:
                assert (RAIZ / caminho.group(1).lstrip("/")).exists(), caminho.group(1)
