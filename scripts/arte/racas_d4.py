"""Fase D4: gravura de cada raça para o outro corpo, a partir da gravura aprovada (mesmo traço e enquadramento).

Usa o Qwen-Image-Edit-2511 (Space Qwen/Qwen-Image-Edit-2511, precisa de HF_TOKEN) para trocar só o corpo,
e o acabamento de scripts/arte/acabamento.py (papel #EADFC4, 3:4, 96/192/384 px, WebP 74).
    HF_TOKEN=... python scripts/arte/racas_d4.py            # gera as que faltam e faz o acabamento
    python scripts/arte/racas_d4.py --so-acabamento         # só o acabamento dos PNG em /tmp/racas-d4
Saída: static/img/retratos/racas/<raca>-<corpo>-<largura>.webp. A carta escolhe o arquivo em static/retrato.js.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from acabamento import LARGURAS_RETRATO, QUALIDADE_RETRATO, acertar_papel, salvar  # noqa: E402

RACAS = Path(__file__).resolve().parents[2] / "static" / "img" / "retratos" / "racas"
BRUTO = Path("/tmp/racas-d4")
# Corpo já desenhado em cada gravura (o mesmo CORPO_DA_ARTE de static/retrato.js); o Autômato é neutro.
FEMININAS = {"noturno", "longevo", "estelar", "feral", "marcado_abissal", "espirito_amaldicoado", "pequenino"}
NEUTRAS = {"automato"}


# O que não pode sumir na troca de corpo (a primeira passada, sem isto, apagou os traços de 12 raças).
TRACOS = {
    "estelar": "tiny glowing star specks scattered on the face, neck and hair like constellations",
    "feral": "a wild untamed mane, small fangs, fierce eyes and a shaggy fur collar",
    "licantropo": "shaggy hair, a gaunt wolfish face, sharp cheekbones and a rough fur mantle",
    "longevo": "long pointed elven ears and very long straight hair",
    "oni": "pointed ears, two lower tusks jutting from the jaw, a heavy brow, a hair topknot and a brutish face",
    "pequenino": "small halfling proportions, a round youthful face, curly hair and a simple buttoned shirt",
    "receptaculo": "round rune circles marked on the skin of the face, neck and shoulders",
    "rochoso": "cracked stone patches on the skin of the face and scalp, rock flakes in the hair",
    "sangue_de_colosso": "a huge rugged weathered face, a thick neck, scars and a rough cloak",
    "espirito_amaldicoado": "a pale ghostly face, dark hollow sorrowful eyes and long pale hair",
    "iluminado": "a shaved head, a serene smile, a halo of thin light rays behind the head and wrapped monk robes",
    "morto_andante": "an undead sunken face with one hollow eye socket, thin stringy hair, tight rotting skin and tattered clothes",
}


def outro_corpo(raca: str) -> str:
    return "masculino" if raca in FEMININAS else "feminino"


def pedido(raca: str, corpo: str) -> str:
    troca = ("Change the person into a woman: feminine face and features, no beard, no mustache, hair longer and tied back"
             if corpo == "feminino" else
             "Change the person into a man: masculine face and jaw, short hair or a short beard, broader shoulders")
    tracos = f" Keep exactly these race traits: {TRACOS[raca]}." if raca in TRACOS else ""
    return (f"{troca}.{tracos} Keep the race ({raca.replace('_', ' ')}) and all its traits, the same pose, framing and head "
            "size, the same antique steel-engraving crosshatching in sepia ink on cream paper, the same clothes and "
            "background. No text.")


def gerar(raca: str) -> Path:
    from gradio_client import Client, handle_file

    corpo = outro_corpo(raca)
    cliente = Client("Qwen/Qwen-Image-Edit-2511", token=os.environ.get("HF_TOKEN"))
    r = cliente.predict(images=[{"image": handle_file(str(RACAS / f"{raca}-384.webp")), "caption": None}],
                        prompt=pedido(raca, corpo), seed=0, randomize_seed=True, true_guidance_scale=4.0,
                        num_inference_steps=40, height=1152, width=864, rewrite_prompt=False, api_name="/infer")
    img = r[0][0]["image"]
    origem = Path(img if isinstance(img, str) else (img.get("path") or img.get("url")))
    BRUTO.mkdir(exist_ok=True)
    destino = BRUTO / f"{raca}-{corpo}.png"
    destino.write_bytes(origem.read_bytes())
    return destino


def acabar(png: Path) -> None:
    from PIL import Image, ImageOps

    img = ImageOps.fit(acertar_papel(Image.open(png).convert("RGB")), (864, 1152), Image.LANCZOS, centering=(0.5, 0.35))
    for largura in LARGURAS_RETRATO:
        salvar(img.resize((largura, largura * 4 // 3), Image.LANCZOS), RACAS / f"{png.stem}-{largura}.webp", QUALIDADE_RETRATO)


if __name__ == "__main__":
    if "--so-acabamento" not in sys.argv:
        for arquivo in sorted(RACAS.glob("*-384.webp")):
            raca = arquivo.name[: -len("-384.webp")]
            if raca in NEUTRAS or raca.endswith(("-masculino", "-feminino")):
                continue
            pronta = RACAS / f"{raca}-{outro_corpo(raca)}-384.webp"
            if not pronta.exists() and not (BRUTO / f"{raca}-{outro_corpo(raca)}.png").exists():
                gerar(raca)
    for png in sorted(BRUTO.glob("*.png")):
        acabar(png)
        print(png.stem)
