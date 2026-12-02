"""Boneco de pé do inventário: gera os derivados WebP e o poses.json de cada corpo.

Não desenha nem muda o traço. Pega as peças recortadas (PNG com alfa, fora do repositório),
monta cada uma na prancha comum de composição (1100x1300, as mesmas contas de `ac.py`/`acf.py`
do protótipo), recorta cada camada ao que ela ocupa e salva em WebP com alfa, no dobro do
tamanho exibido. As posições saem no poses.json, em pixels da prancha final: o front-end só
lê e posiciona, sem número fixo no JS.

    python scripts/arte/boneco.py --origem ~/arte-ia/boneco-albion-v1

A origem é a pasta do zip `boneco-albion-v1` (base-personagem.png, base-feminina.png, pecas/,
pecas-fem/). Precisa do Pillow; o servidor do jogo não precisa. Depois rode
`python scripts/arte/acabamento.py` para pôr a chave `boneco` e a versão nova em static/arte-ia.js.

Saída, por corpo (masculino, feminino):
- static/img/boneco/<corpo>/base.webp (corpo de roupa simples: o visual sem armadura);
- static/img/boneco/<corpo>/pecas/<peca>.webp (perneiras, peitoral, botas, manto, elmo, espada, escudo);
- static/img/boneco/<corpo>/poses.json (prancha, camadas com x/y/w/h, ordem, visuais e espaços);
- static/img/boneco/manifest.json (arquivos, bytes e a origem de cada um).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parents[2]
SAIDA = RAIZ / "static" / "img" / "boneco"

QUALIDADE = 80
LIMITE_BYTES = 120_000  # nenhuma camada acima de ~120 KB
ALTURA_2X = 880  # altura da prancha final em px (exibida a 440 px)
LARGURA_MAX_CORPO = 480

# Prancha de composição do protótipo (ac.py): 1100x1300 com centro CX. As botas pisam em SOLA.
# No protótipo a base ficava encostada em x=125 (prancha só dela); aqui ela vai para o mesmo
# centro e o mesmo chão da armadura, para o herói não pular de lugar ao vestir (o recorte da
# base tem 8-9 px de margem embaixo).
CW, CH, CX, SOLA = 1100, 1300, 555, 1195

# Ordem de trás para frente (NOTAS.md do zip). O corpo base vem logo depois do manto e some
# quando há armadura (a túnica é mais larga que as perneiras).
ORDEM = ["manto", "base", "perneiras", "bota-esq", "bota-dir", "espada", "peitoral", "elmo", "escudo"]

# Visual do corpo pelo conjunto de armadura vestido (tipoArmadura do catálogo), não pelo item.
VISUAIS = {
    "sem_armadura": {"camadas": ["base"]},
    "pesada": {"camadas": ["perneiras", "peitoral"]},
    # TODO arte: leve e média ainda não têm desenho próprio; usam a pesada com um tom discreto.
    "media": {"camadas": ["perneiras", "peitoral"], "tom": "media", "todoArte": True},
    "leve": {"camadas": ["perneiras", "peitoral"], "tom": "leve", "todoArte": True},
}
# Peças que aparecem só com item no espaço. Mãos, acessório e distância ficam só no espaço.
ESPACOS = {"manto": ["manto"], "pes": ["bota-esq", "bota-dir"], "arma": ["espada"], "cabeca": ["elmo"], "escudo": ["escudo"]}

# Ponto do corpo de cada espaço, na prancha de composição: onde chega o fio que liga o espaço ao
# corpo e onde fica o ícone discreto das peças que não têm desenho vestido (mãos, acessório,
# distância). Iguais nos dois corpos (mesma prancha, mesmo centro e mesmo chão).
ANCORAS = {
    "cabeca": (CX, 150), "manto": (CX - 150, 330), "armadura": (CX, 420), "maos": (CX - 196, 700),
    "pes": (CX - 84, 1110), "acessorio": (CX + 70, 350), "arma": (CX + 202, 690), "escudo": (CX - 212, 655),
    "distancia": (CX - 140, 300),
}
# Espaços sem peça vestida: mostram o ícone do item sobre o corpo, no ponto da âncora.
ICONE_NO_CORPO = ["maos", "acessorio", "distancia"]

# CFG de ac.py (masculino) e acf.py (feminino): âncora, posição na prancha, escala e giro.
CFG = {
    "masculino": {
        "base": dict(arquivo="base-personagem.png", anchor="bc", pos=(CX, SOLA + 8), sx=1.0),
        "manto": dict(arquivo="pecas/manto.png", anchor="tc", pos=(CX, 222), sx=500 / 580, sy=740 / 832),
        "perneiras": dict(arquivo="pecas/perneiras.png", anchor=(143, 0), pos=(CX, 740), sx=0.95),
        "bota-esq": dict(arquivo="pecas/bota-esq.png", anchor="bc", pos=(CX - 84, 1195), sx=0.46),
        "bota-dir": dict(arquivo="pecas/bota-dir.png", anchor="bc", pos=(CX + 84, 1195), sx=0.46),
        "peitoral": dict(arquivo="pecas/peitoral-bracais-fauld.png", anchor=(340, 0), pos=(CX, 196), sx=0.74),
        "elmo": dict(arquivo="pecas/elmo.png", anchor="bc", pos=(CX, 236), sx=150 / 523),
        "espada": dict(arquivo="pecas/espada.png", anchor=(101, 130), pos=(CX + 202, 686), sx=0.68, rot=-20),
        "escudo": dict(arquivo="pecas/escudo.png", anchor="c", pos=(CX - 212, 655), sx=0.35, rot=6),
    },
    "feminino": {
        "base": dict(arquivo="base-feminina.png", anchor="bc", pos=(CX, SOLA + 9), sx=1.0),
        "manto": dict(arquivo="pecas-fem/manto.png", anchor="tc", pos=(CX, 222), sx=500 / 580, sy=740 / 832),
        "perneiras": dict(arquivo="pecas-fem/perneiras.png", anchor=(143, 0), pos=(CX, 742), sx=0.88, sy=0.95),
        "bota-esq": dict(arquivo="pecas-fem/bota-esq.png", anchor="bc", pos=(CX - 78, 1195), sx=0.43),
        "bota-dir": dict(arquivo="pecas-fem/bota-dir.png", anchor="bc", pos=(CX + 78, 1195), sx=0.43),
        "peitoral": dict(arquivo="pecas-fem/peitoral-bracais-fauld-fem.png", anchor=(277, 0), pos=(CX, 196), sx=0.76, sy=0.87),
        "elmo": dict(arquivo="pecas-fem/elmo.png", anchor="bc", pos=(CX, 232), sx=140 / 523),
        "espada": dict(arquivo="pecas-fem/espada.png", anchor=(101, 130), pos=(CX + 180, 686), sx=0.66, rot=-20),
        "escudo": dict(arquivo="pecas-fem/escudo.png", anchor="c", pos=(CX - 190, 662), sx=0.35, rot=6),
    },
}


# Espada: no protótipo (sx 0.46, -5°) ela ficava curta (~0,65 m) e ao lado da manopla. Aqui o
# centro do punho (101, 130 no PNG) fica no centro da manopla direita da tela e a escala dá
# ~0,95 m para um herói de ~1,75 m; inclinada 20° para fora, a ponta para perto do chão.


def na_prancha(img: Image.Image, cfg: dict) -> Image.Image:
    """A mesma conta de `layer()` do protótipo: a peça posta na prancha 1100x1300."""
    sx = cfg["sx"]
    sy = cfg.get("sy") or sx
    w, h = max(1, round(img.size[0] * sx)), max(1, round(img.size[1] * sy))
    im = img.resize((w, h), Image.LANCZOS)
    anchor = cfg["anchor"]
    if isinstance(anchor, str):
        ax, ay = {"tc": (w / 2, 0), "bc": (w / 2, h), "tl": (0, 0), "c": (w / 2, h / 2)}[anchor]
    else:
        ax, ay = anchor[0] * sx, anchor[1] * sy
    px, py = cfg["pos"]
    rot = cfg.get("rot", 0)
    if rot:
        pad = int(max(w, h))
        grande = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
        grande.paste(im, (pad, pad))
        im = grande.rotate(-rot, center=(pad + ax, pad + ay), resample=Image.BICUBIC)
        x0, y0 = px - ax - pad, py - ay - pad
    else:
        x0, y0 = px - ax, py - ay
    prancha = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    prancha.paste(im, (round(x0), round(y0)), im)
    return prancha


def caixa(im: Image.Image) -> tuple[int, int, int, int]:
    return im.getchannel("A").point(lambda a: 255 if a > 6 else 0).getbbox()


def salvar(img: Image.Image, destino: Path) -> int:
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino, "WEBP", quality=QUALIDADE, method=6, alpha_quality=90)
    return destino.stat().st_size


def gerar(origem: Path, saida: Path) -> dict:
    # 1) tudo na prancha de composição
    camadas = {corpo: {nome: na_prancha(Image.open(origem / c["arquivo"]).convert("RGBA"), c) for nome, c in cfg.items()}
               for corpo, cfg in CFG.items()}
    # 2) uma moldura só para os dois corpos (masculino e feminino ficam no mesmo lugar)
    caixas = [caixa(im) for corpo in camadas.values() for im in corpo.values()]
    margem = 12
    x0 = max(0, min(c[0] for c in caixas) - margem)
    y0 = max(0, min(c[1] for c in caixas) - margem)
    x1 = min(CW, max(c[2] for c in caixas) + margem)
    y1 = min(CH, max(c[3] for c in caixas) + margem)
    # simétrica em volta do centro do corpo: o herói fica no meio da vitrine
    meia = max(CX - x0, x1 - CX)
    x0, x1 = max(0, CX - meia), min(CW, CX + meia)
    escala = ALTURA_2X / (y1 - y0)
    largura, altura = round((x1 - x0) * escala), ALTURA_2X
    manifesto = {"escala": round(escala, 5), "prancha": [largura, altura], "arquivos": []}
    for corpo, porNome in camadas.items():
        poses = {
            "corpo": corpo,
            "largura": largura,
            "altura": altura,
            "ordem": ORDEM,
            "visuais": VISUAIS,
            "espacos": ESPACOS,
            "iconeNoCorpo": ICONE_NO_CORPO,
            "ancoras": {slot: {"x": round((ax - x0) * escala), "y": round((ay - y0) * escala)} for slot, (ax, ay) in ANCORAS.items()},
            "camadas": {},
        }
        for nome in ORDEM:
            im = porNome[nome]
            bx0, by0, bx1, by1 = caixa(im)
            recorte = im.crop((bx0, by0, bx1, by1))
            w, h = max(1, round((bx1 - bx0) * escala)), max(1, round((by1 - by0) * escala))
            recorte = recorte.resize((w, h), Image.LANCZOS)
            rel = "base.webp" if nome == "base" else f"pecas/{nome}.webp"
            if nome == "base" and w > LARGURA_MAX_CORPO:
                raise SystemExit(f"{corpo}: corpo com {w} px de largura (máximo {LARGURA_MAX_CORPO})")
            tamanho = salvar(recorte, saida / corpo / rel)
            if tamanho > LIMITE_BYTES:
                raise SystemExit(f"{corpo}/{rel}: {tamanho} bytes (limite {LIMITE_BYTES})")
            poses["camadas"][nome] = {
                "arquivo": rel,
                "x": round((bx0 - x0) * escala), "y": round((by0 - y0) * escala), "w": w, "h": h,
            }
            manifesto["arquivos"].append({"corpo": corpo, "camada": nome, "arquivo": f"{corpo}/{rel}",
                                          "bytes": tamanho, "origem": CFG[corpo][nome]["arquivo"]})
        (saida / corpo / "poses.json").write_text(json.dumps(poses, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (saida / "manifest.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return manifesto


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--origem", type=Path, required=True, help="pasta do zip boneco-albion-v1")
    ap.add_argument("--saida", type=Path, default=SAIDA)
    args = ap.parse_args()
    manifesto = gerar(args.origem, args.saida)
    print("prancha:", manifesto["prancha"], "escala:", manifesto["escala"])
    for a in manifesto["arquivos"]:
        print(f"  {a['arquivo']}: {a['bytes'] // 1024} KB")


if __name__ == "__main__":
    main()
