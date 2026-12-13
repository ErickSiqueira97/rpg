"""Acabamento dos emblemas: recorte do fundo, escala que cresce a cada liga, brilho na cor da liga e as 3 saídas.

Uso (com as imagens escolhidas em /tmp/emb): cd /tmp/emb && python finalizar.py  →  /tmp/emb/final/<liga>-{512,256,96}.webp
Precisa de `pip install "rembg[cpu]"`. Não roda no CI.
"""
from rembg import remove, new_session
from PIL import Image, ImageFilter
import os
ESC = [("recruta","recruta-37",0.80,None),("andarilho","andarilho-11",0.83,(150,175,200)),("guardiao","guardiao-11",0.86,(240,180,60)),
       ("veterano","veterano-37",0.89,(120,190,255)),("mestre","mestre-11",0.92,(170,90,255)),("lendas","lendas-23",0.95,(150,60,255)),
       ("trono","trono-11",0.99,(255,215,110))]
s = new_session("isnet-general-use")
import numpy as np
def recortar(src, mascara):
    # Fundo quase preto e liso: alfa = o que difere do fundo, somado ao recorte do rembg (asas douradas o rembg perde).
    p = np.asarray(src).astype(np.float32)
    h, w, _ = p.shape
    cantos = np.concatenate([p[:40, :40].reshape(-1, 3), p[:40, -40:].reshape(-1, 3), p[-40:, :40].reshape(-1, 3), p[-40:, -40:].reshape(-1, 3)])
    fundo = np.median(cantos, axis=0)
    dist = np.abs(p - fundo).max(axis=2)
    a = np.clip((dist - 10) / 45, 0, 1)
    a = np.maximum(a, np.asarray(mascara).astype(np.float32) / 255)
    cor = (p - (1 - a[..., None]) * fundo) / np.maximum(a[..., None], 1e-3)
    out = np.dstack([np.clip(cor, 0, 255), a * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")
os.makedirs("final", exist_ok=True)
for nome, fonte, frac, brilho in ESC:
    src = Image.open(fonte + ".webp").convert("RGB")
    cut = recortar(src, remove(src, session=s).split()[3])
    cut = cut.crop(cut.getbbox())
    W = 1024
    alvo = int(W * frac * 0.96)
    k = min(alvo / cut.width, alvo / cut.height)
    cut = cut.resize((round(cut.width * k), round(cut.height * k)), Image.LANCZOS)
    tela = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    pos = ((W - cut.width) // 2, (W - cut.height) // 2)
    if brilho:
        a = cut.split()[3].point(lambda v: 255 if v > 40 else 0)
        halo = Image.new("RGBA", cut.size, brilho + (0,)); halo.putalpha(a.point(lambda v: v * (0.55 if nome != "trono" else 0.8)))
        h = Image.new("RGBA", (W, W), (0, 0, 0, 0)); h.paste(halo, pos, halo)
        h = h.filter(ImageFilter.GaussianBlur(28 if nome != "trono" else 40))
        tela = Image.alpha_composite(tela, h)
    camada = Image.new("RGBA", (W, W), (0, 0, 0, 0)); camada.paste(cut, pos, cut)
    tela = Image.alpha_composite(tela, camada)
    for px in (512, 256, 96):
        im = tela.resize((px, px), Image.LANCZOS)
        if px == 96: im = im.filter(ImageFilter.UnsharpMask(1, 60, 2))
        im.save(f"final/{nome}-{px}.webp", quality=90, method=6)
        im.save(f"final/{nome}-{px}.png", optimize=False)
    print(nome, flush=True)
