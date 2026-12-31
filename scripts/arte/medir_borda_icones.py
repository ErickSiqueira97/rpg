"""Mede a borda de pedra de cada ícone pintado da Árvore (cartão 288).

A arte (`static/img/tecnicas/<id>.webp`, 256×256) é um medalhão de pedra sobre um quadrado escuro, com quatro gemas
nos pontos cardeais que passam um pouco da pedra. A tela recorta a arte na borda de fora da pedra mais as pontas das
gemas, sem o fundo escuro em volta (o "círculo preto" do cartão 288). Este script grava, por ícone, em fração da
largura: `pedra` (raio da borda de fora da pedra) e `gemas` (raio da ponta das gemas).

    python scripts/arte/medir_borda_icones.py            # regrava static/img/tecnicas/bordas.json

`tests/test_arvore_icones.py` refaz a medida e exige uma entrada (igual) para cada ícone.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

RAIZ = Path(__file__).resolve().parents[2]
PASTA = RAIZ / "static/img/tecnicas"
SAIDA = PASTA / "bordas.json"
NOTA = "Gerado por scripts/arte/medir_borda_icones.py (cartão 288): raio da pedra e da ponta das gemas, em fração da largura."


def icones() -> list[Path]:
    """Os ícones da Árvore (`<id_com_sublinhado>.webp`); os do Hub antigo (`<id-com-hífen>-<lado>.webp`) ficam de fora."""
    return sorted(p for p in PASTA.glob("*.webp") if "_" in p.stem)


def _perfil(brilho: np.ndarray, mascara: np.ndarray, raio: np.ndarray, faixas: np.ndarray, passo: float,
            como=np.median) -> np.ndarray:
    return np.array([como(brilho[mascara & (raio >= f) & (raio < f + passo)]) for f in faixas])


def medir(arquivo: Path) -> dict[str, float]:
    rgb = np.asarray(Image.open(arquivo).convert("RGB"), dtype=float)
    lado = rgb.shape[0]
    brilho = rgb.max(axis=2)  # a gema vermelha é escura em luminância, não no canal dela
    centro = (lado - 1) / 2
    y, x = np.mgrid[0:lado, 0:lado]
    raio = np.hypot(x - centro, y - centro) / lado
    angulo = (np.degrees(np.arctan2(y - centro, x - centro)) + 360) % 90
    passo = 1 / lado
    faixas = np.arange(0.30, 0.497, passo)
    # Pedra: a maior queda de brilho do perfil radial entre 0,34 e 0,48, longe das gemas (diagonais).
    diagonal = (angulo > 18) & (angulo < 72)
    perfil = _perfil(brilho, diagonal, raio, faixas, passo)
    queda = perfil[:-1] - perfil[1:]
    valida = (faixas[:-1] > 0.34) & (faixas[:-1] < 0.48)
    pedra = float(faixas[int(np.argmax(np.where(valida, queda, -1e9)))] + passo)
    # Cartão 268 (Bambu, 28/12: ícones cortados): a maior queda é o fim do aro claro, não a borda de fora. A pedra
    # termina num contorno mais escuro que o fundo: se ele existe, o último raio desse vale (com o contorno) é a borda.
    # Sem contorno, fica a queda (o "mais claro que o fundo" estoura no fundo com brilho e volta o anel preto do 288).
    fundo = float(np.median(perfil[faixas >= 0.475]))
    vales = faixas[(faixas >= 0.34) & (faixas < 0.47) & (perfil < fundo - max(5.0, 0.15 * fundo))]
    if vales.size:
        pedra = max(pedra, float(vales.max() + passo))
    # Gemas: em cada ponto cardeal, o último raio (até 0,475) mais claro que o fundo logo ali fora (0,475 a 0,5). A gema
    # tem facetas escuras, então vale o último claro, não o primeiro escuro. Fica a 2ª maior das 4: uma gema não é cortada
    # e um borrão claro do fundo num lado só não infla o recorte.
    ang = np.degrees(np.arctan2(y - centro, x - centro))
    pontas = []
    for alvo in (-180, -90, 0, 90, 180):
        janela = np.abs(ang - alvo) < 4
        perfil_g = np.array([np.percentile(brilho[janela & (raio >= f) & (raio < f + 2 * passo)], 90) for f in faixas])
        fundo = float(np.median(perfil_g[faixas >= 0.475]))
        claros = [f for f, b in zip(faixas, perfil_g) if pedra <= f < 0.475 and b > fundo * 1.25 + 12]
        pontas.append(float(max(claros) + 2 * passo) if claros else pedra)
    pontas = [max(pontas[0], pontas[4])] + pontas[1:4]  # -180 e 180 são o mesmo lado
    gemas = sorted(pontas)[-2]
    return {"pedra": round(pedra, 3), "gemas": round(max(gemas, pedra), 3)}


def medir_todos() -> dict[str, dict[str, float]]:
    return {p.stem: medir(p) for p in icones()}


def main() -> int:
    dados = {"nota": NOTA, "icones": medir_todos()}
    SAIDA.write_text(json.dumps(dados, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(dados['icones'])} ícones medidos em {SAIDA.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
