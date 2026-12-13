"""Gera um emblema de liga com o Qwen-Image (Space mcp-tools/Qwen-Image no Hugging Face).

Uso: python scripts/arte/emblemas/gerar.py SEMENTE liga [liga ...]  (sai em /tmp/emb/<liga>-<semente>.webp)
Sementes escolhidas na Fase 1 (13/12/2026): recruta 37, andarilho 11, guardiao 11, veterano 37, mestre 11, lendas 23, trono 11.
Precisa de `pip install gradio_client`. Não roda no CI.
"""
import sys, shutil
from gradio_client import Client
from prompts import BASE, P
c = Client("mcp-tools/Qwen-Image", verbose=False)
NEG = "text, letters, watermark, signature, person, human face, body, blurry, low resolution, cropped, scenery, landscape, frame, border, square tile, app icon background, plaque"
for nome in sys.argv[2:]:
    r = c.predict(prompt=BASE.format(x=P[nome]), seed=int(sys.argv[1]), randomize_seed=False, aspect_ratio="1:1", negative_prompt=NEG + ("" if nome == "trono" else ", crown, tiara"),
                  guidance_scale=4, num_inference_steps=16, api_name="/generate_image")
    src = r[0]
    ext = src.rsplit(".", 1)[-1]
    shutil.copy(src, f"/tmp/emb/{nome}-{sys.argv[1]}.{ext}")
    print(nome, ext, flush=True)
