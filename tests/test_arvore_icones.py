"""Ícones pintados das técnicas na Árvore (docs/fases/fase-icones-tecnicas-arvore.md).

Contrato: `static/img/tecnicas/<id>.webp` (256×256) existe só para id de nó da árvore; o nó da tela leva `icone` com
a URL versionada pelo conteúdo quando o arquivo existe e `None` quando não existe (o nó cai no selo desenhado).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from PIL import Image

from app import arvore_tela

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "static/img/tecnicas"
IDS = {n["id"] for n in json.loads((RAIZ / "app/arvore_nos.json").read_text(encoding="utf-8"))["nos"]}
# Os do padrão antigo do Hub de técnicas (`<id-com-hífens>-{64,128,256}.webp`, scripts/arte/manifesto_tecnicas.py)
# moram na mesma pasta e não são ícones da Árvore.
ICONES = sorted(p for p in PASTA.glob("*.webp") if "_" in p.stem)


def test_todo_icone_e_de_um_no_da_arvore_256_e_leve():
    assert len(ICONES) >= 83
    for arquivo in ICONES:
        assert arquivo.stem in IDS, arquivo.name
        with Image.open(arquivo) as im:
            assert im.size == (256, 256), arquivo.name
        assert arquivo.stat().st_size <= 40_960, arquivo.name


def test_no_com_arquivo_leva_url_versionada_e_sem_arquivo_leva_none():
    assert re.fullmatch(r"/static/img/tecnicas/fe_juizo\.webp\?v=[0-9a-f]{10}", arvore_tela.icone("fe_juizo"))
    assert arvore_tela.icone("nao_existe") is None
    com = {i for i in IDS if arvore_tela.icone(i)}
    assert com == {p.stem for p in ICONES}


def test_a_tela_da_arvore_manda_o_icone_de_cada_no():
    from app.arvore import arvore_nova

    sheet = {"classeId": "grimorista", "nivel": 1, "reserva": "plena", "viaId": "grimorio", "arvore": arvore_nova(),
             "peMax": 14}
    estado = arvore_tela.estado_arvore(sheet, None, 0)
    por_id = {n["id"]: n for n in estado["nos"]}
    assert set(por_id) == IDS
    assert por_id["grimorio_centelha"]["icone"].startswith("/static/img/tecnicas/grimorio_centelha.webp?v=")
    sem = sorted(IDS - {p.stem for p in ICONES})  # hoje 126 (energia_barreira entre eles); a arte nova só os encolhe
    assert sem and all(por_id[i]["icone"] is None for i in sem)
    assert sum(1 for n in estado["nos"] if n["icone"]) == len(ICONES)


# Cartão 288: a borda de pedra da arte é a borda do ícone. A medida de cada arte (raio da pedra e da ponta das gemas)
# mora em static/img/tecnicas/bordas.json; arte nova sem medida cairia no círculo inscrito, com o fundo escuro em volta.
def _medidor():
    import importlib.util

    spec = importlib.util.spec_from_file_location("medir_borda_icones", RAIZ / "scripts/arte/medir_borda_icones.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_toda_arte_tem_a_borda_de_pedra_medida_e_igual_a_medida_de_hoje():
    bordas = json.loads((PASTA / "bordas.json").read_text(encoding="utf-8"))["icones"]
    assert set(bordas) == {p.stem for p in ICONES}, "rode scripts/arte/medir_borda_icones.py depois de trocar arte"
    medidor = _medidor()
    for arquivo in ICONES:
        b = bordas[arquivo.stem]
        # A pedra fica dentro do quadrado e as gemas passam dela (ou encostam), sem chegar na borda do quadrado.
        assert 0.33 <= b["pedra"] <= 0.45, arquivo.name
        assert b["pedra"] <= b["gemas"] <= 0.48, arquivo.name
        assert medidor.medir(arquivo) == b, arquivo.name


def test_a_borda_inclui_o_contorno_escuro_de_fora_da_pedra():
    # Cartão 268 (Bambu, 28/12): a maior queda de brilho parava no aro claro; no Raio em Linha o recorte (0,351)
    # tirava o anel de pedra inteiro e, nas outras, o contorno escuro de fora. A pedra vai até o fim desse contorno.
    bordas = json.loads((PASTA / "bordas.json").read_text(encoding="utf-8"))["icones"]
    assert bordas["magia_raio_linha"]["pedra"] >= 0.41
    # Cartão 75 (31/12): energia_golpe virou a arte final de 24/12, com a pedra mais estreita. Nela o contorno de fora
    # termina em 0,38 (medida 0,382) e o medidor antigo, com o defeito, parava em 0,351.
    assert bordas["energia_golpe"]["pedra"] >= 0.375


def test_a_tela_da_arvore_manda_a_borda_de_cada_icone():
    from app.arvore import arvore_nova

    bordas = json.loads((PASTA / "bordas.json").read_text(encoding="utf-8"))["icones"]
    sheet = {"classeId": "grimorista", "nivel": 1, "reserva": "plena", "viaId": "grimorio", "arvore": arvore_nova(),
             "peMax": 14}
    estado = arvore_tela.estado_arvore(sheet, None, 0)
    for n in estado["nos"]:
        if n["icone"]:
            assert n["iconeBorda"] == bordas[n["id"]], n["id"]
        else:
            assert n["iconeBorda"] is None, n["id"]
    assert arvore_tela.borda_icone("nao_existe") is None
