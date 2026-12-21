"""Preparo das imagens do importador: WebP nos tamanhos do molde, embutido em invólucro SVG+base64.

O invólucro existe porque o canal de push do projeto só leva texto UTF-8 (mesmo padrão do #288 e do #289).
Alvos da Parte 4 do estudo do mapa: banner 936 px (≤ ~140 KB de invólucro) e 768×336 (≤ 40 KB de arquivo,
o teto que o teste da casa cobra de todo banner leve: MAX_BANNER_LEVE em tests/test_arte_ia.py), proporção
2,28:1 ±5%; mapa recortado na proporção da carta do jogo (1000×700, 10:7) a 1600×1120, com WebP ≤ 600 KB.
A qualidade desce até caber; se não couber, falha alto.
"""

from __future__ import annotations

import base64
import hashlib
import io
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

PROPORCAO_BANNER = 936 / 410
TOLERANCIA_PROPORCAO = 0.05
BANNER_LARGURA = 936
BANNER_768 = (768, 336)
TETO_BANNER = 140_000
TETO_BANNER_768 = 40_960
MAPA_LARGURA = 1600
MAPA_ALTURA = 1120  # 1600 na proporção da carta: coord 1000×700 (10:7) em todos os data/mapas/*.json
TETO_MAPA_WEBP = 600_000
QUALIDADES = (86, 82, 78, 74, 70, 66, 62, 56, 50, 44, 38, 32)


class AssetInvalido(ValueError):
    pass


@dataclass(frozen=True)
class Preparado:
    svg: str
    largura: int
    altura: int
    webp_bytes: int
    qualidade: int


def sha256(caminho: Path) -> str:
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()


def _abrir(caminho: Path) -> Image.Image:
    img = Image.open(caminho)
    img.load()
    return img.convert("RGB")


def _webp(img: Image.Image, qualidade: int) -> bytes:
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=qualidade, method=6)
    return buf.getvalue()


def _involucro(webp: bytes, largura: int, altura: int, comentario: str) -> str:
    b64 = base64.b64encode(webp).decode("ascii")
    linhas = [b64[i:i + 100] for i in range(0, len(b64), 100)]
    comentario = comentario.replace("--", "—")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" viewBox="0 0 {largura} {altura}">\n'
            f"<!-- {comentario} -->\n"
            f'<image x="0" y="0" width="{largura}" height="{altura}" href="data:image/webp;base64,'
            + "\n".join(linhas) + '"/>\n</svg>\n')


def _caber(img: Image.Image, teto_svg: int | None, teto_webp: int | None, comentario: str) -> Preparado:
    for q in QUALIDADES:
        webp = _webp(img, q)
        svg = _involucro(webp, img.width, img.height, comentario)
        if (teto_svg is None or len(svg.encode("utf-8")) <= teto_svg) and (teto_webp is None or len(webp) <= teto_webp):
            return Preparado(svg, img.width, img.height, len(webp), q)
    raise AssetInvalido(f"não coube no teto nem com qualidade {QUALIDADES[-1]} ({img.width}×{img.height})")


def banner(origem: Path, mid: str, credito: str) -> tuple[Preparado, Preparado]:
    """(banner cheio, versão 768). A proporção da arte limpa precisa ser ~2,28:1 (sem o selo da carta)."""
    img = _abrir(origem)
    proporcao = img.width / img.height
    if abs(proporcao / PROPORCAO_BANNER - 1) > TOLERANCIA_PROPORCAO:
        raise AssetInvalido(f"banner {origem.name}: proporção {proporcao:.2f}:1 fora de 2,28:1 ±5% (use a arte limpa, sem o selo)")
    if img.width < BANNER_768[0]:
        raise AssetInvalido(f"banner {origem.name}: {img.width} px de largura, menos que 768")
    if img.width > BANNER_LARGURA:
        img = img.resize((BANNER_LARGURA, round(BANNER_LARGURA / proporcao)), Image.Resampling.LANCZOS)
    cheio = _caber(img, TETO_BANNER, None, f"Banner da missão {mid}: {credito}. WebP embutido em base64 porque o "
                                           "canal de push só transporta texto UTF-8. Gerado por scripts/gerar_missao.py.")
    menor = img.resize(BANNER_768, Image.Resampling.LANCZOS)
    leve = _caber(menor, TETO_BANNER_768, None, f"Versão de 768 px do banner da missão {mid}, no mesmo invólucro SVG. "
                                                "O nome termina em -768.webp pela convenção de dois tamanhos (banner.js).")
    return cheio, leve


def mapa(origem: Path, mid: str, credito: str) -> Preparado:
    img = _abrir(origem)
    if img.width < MAPA_LARGURA:
        raise AssetInvalido(f"mapa {origem.name}: {img.width} px de largura, menos que {MAPA_LARGURA}")
    # A carta do jogo é 1000×700 (10:7) em todos os mapas e os fundos nativos são desenhados nessa tela; a arte
    # do pacote vem em outra proporção (16:9). Sem o recorte, o invólucro SVG guarda o 16:9 e o navegador encaixa
    # o SVG na moldura com meet: sobram faixas de papel em cima e embaixo na folha de detalhes (visto em produção
    # em 21/12/2026, na missão das Minas). Recorta o centro na proporção da carta, como o banner faz com a dele.
    alvo = MAPA_LARGURA / MAPA_ALTURA
    if img.width / img.height > alvo:
        corte = round(img.height * alvo)
        x0 = (img.width - corte) // 2
        img = img.crop((x0, 0, x0 + corte, img.height))
    else:
        corte = round(img.width / alvo)
        y0 = (img.height - corte) // 2
        img = img.crop((0, y0, img.width, y0 + corte))
    if img.width < 1000 or img.height < 700:
        raise AssetInvalido(f"mapa {origem.name}: recorte na proporção da carta fica {img.width}×{img.height}, "
                            "menos que a tela de 1000×700")
    img = img.resize((MAPA_LARGURA, MAPA_ALTURA), Image.Resampling.LANCZOS)
    return _caber(img, None, TETO_MAPA_WEBP, f"Fundo do mapa da missão {mid}: {credito}. WebP embutido em base64 "
                                             "porque o canal de push só transporta texto UTF-8. Gerado por scripts/gerar_missao.py.")
