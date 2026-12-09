"""Fase D4: gera as pinturas da Prova, dos 9 contratos e das 20 rotinas da Guilda (docs/arte/banners.md).

Usa o Qwen-Image no Space mcp-tools/Qwen-Image (precisa de HF_TOKEN, cota do ZeroGPU) e grava em
static/art/banners/<id>.webp (1536×512) e <id>-768.webp (768×256), WebP qualidade 80.
    HF_TOKEN=... python scripts/arte/banners_d4.py [id ...]
Sem ids, gera só as que ainda não existem no disco.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parents[2] / "static" / "art" / "banners"
NEG = ("text, letters, watermark, logo, signature, cartoon, anime, cute, chibi, bright saturated colors, "
       "visible face, blurry, low resolution, frame, border")
FIM = ("epic and somber mood, concept art for a dark fantasy film. Key elements sit in the middle horizontal band; "
       "the lower-left area stays dark and calm.")
HEROI = "In the right foreground a lone cloaked hero seen from behind, face hidden, {arma}, rim-lit by that light."

PALETA = {
    "vespera": "muted palette of deep night blue and warm sepia, amber lantern light, salt mist and drizzle",
    "cinzario": "muted palette of charcoal grey, blue-black and ember orange, drifting ash and embers",
    "avesso": "palette of deep violet, bruised purple and black, cold lilac glow, impossible geometry, floating debris",
    "aquarela": "washed-out watercolor tones of faded rose, pale teal and ochre, ink bleeding into mist, melancholic",
    "metronomo": "palette of tarnished bronze, brass and smoky umber, ticking gears, warm furnace light, dust in the air",
    "rasgo": "palette of black, deep crimson and molten red, a glowing tear of light splitting the sky, sparks and smoke",
}


def _p(cena: str, foco: str, mundo: str, arma: str = "sword lowered") -> str:
    return (f"A dark, cinematic fantasy digital painting, wide panoramic shot of {cena}. {foco} "
            f"{HEROI.format(arma=arma)} Painterly brushwork, {PALETA[mundo]}, volumetric light, {FIM}")


PROMPTS: dict[str, str] = {
    "prova-da-guilda": _p(
        "the vast stone hall of an old adventurers' guild at night, arches, a long counter with ledgers and wax seals",
        "In the middle stands a tall wooden-and-iron training dummy construct with a riveted chest plate and one glowing "
        "amber rune, under a hanging brass lantern casting god-rays through dust; three marked stations behind it: "
        "a chalk circle, a sparring ring and a dark corridor to a stone well with a fallen beam.", "vespera"),
    "contrato-horto-borrado": _p(
        "an overgrown painted orchard at dusk, trees whose leaves drip like wet ink",
        "Dozens of small rabbits made of living ink gnaw the trees, and among them a huge smeared hare of black and rose "
        "ink with glowing pale eyes rises from a burrow lit by a single paper lantern.", "aquarela", "short blade drawn"),
    "contrato-feira-horas-vagas": _p(
        "a crowded night market inside a giant clocktower district, stalls lit by lanterns, hanging clock faces",
        "In the hero's raised hand a sealed brass pocket watch glows warm amber, and shadowy merchants and a masked "
        "courier watch it from between the stalls.", "metronomo", "holding the sealed pocket watch"),
    "contrato-ninho-raso": _p(
        "white salt flats at night with a fresh sinkhole opening into a shallow cave of crooked salt crystals",
        "Inside the cave a monstrous crustacean matriarch with a twisted shell of jagged salt guards a pale pulsing "
        "core, lit from below by cold light; small salt crawlers swarm around it.", "avesso"),
    "contrato-estrada-de-brasa": _p(
        "a cracked road through a burned land of ash dunes, smoldering embers along the path",
        "An ambush of hooded highwaymen blocks the road beside an overturned cart, and their leader swings a glowing "
        "red-hot chain, the only warm light in the scene.", "cinzario"),
    "contrato-masmorra-contrapeso": _p(
        "a deep clockwork dungeon, a vertical shaft of interlocking bronze gears and stairs",
        "A colossal pendulum swings through the shaft, and before it stands a hulking bronze automaton guardian with "
        "a furnace glowing in its chest.", "metronomo"),
    "contrato-vale-desbotado": _p(
        "a wide valley where the colors are draining away, half the hills vivid and half faded to grey paper",
        "A tall pale deer with antlers like dripping brushstrokes walks through the mist, draining color from the "
        "grass behind it; something glows faintly in its antlers.", "aquarela", "bow in hand"),
    "contrato-poco-segundo": _p(
        "the bottom of an immense stone well turned into a dungeon, stairs spiraling down into darkness",
        "At the very bottom a towering stone guardian with one cold lilac eye stands before a floating heart-shaped "
        "crystal, debris hovering upside down around them.", "avesso"),
    "contrato-torres-de-cinza": _p(
        "a ruined city of tall ash-grey towers under siege, siege fires on the plain",
        "Ranks of soot-black soldiers surround the towers, and on a rise their commander in a sooty marshal's cloak "
        "and helmet raises a burning standard, embers and ash raining down.", "cinzario"),
    "contrato-fenda-rubra": _p(
        "a deep red rift torn into the ground and the sky, cliffs of black rock",
        "Inside the glowing crimson fissure a young red dragon coils around a nest of large eggs, wings half open, "
        "molten light pouring up from the rift.", "rasgo", "shield raised"),
}

MUNDOS = {
    "vespera": "the misty outskirts of a harbor town with a distant lighthouse, salt marsh and stone walls",
    "metronomo": "the streets beneath a giant clockwork city, catwalks between enormous turning gears",
    "aquarela": "steep painted hillside streets where the houses bleed color like wet watercolor",
    "cinzario": "the ruins of an ash-covered city, broken arches and smoldering rubble",
    "avesso": "underground galleries where the stone floor curves up into the ceiling, upside-down stairs",
}
SERVICO = {
    "praga": "A swarm of small vermin {bicho} pours out of the cracks toward the hero, lit by a single lantern.",
    "escolta": "The hero walks ahead of a hunched porter carrying a heavy pack and a lantern, guarding him along the path; "
               "eyes watch from the dark.",
    "achado": "On a broken pedestal a small ornate reliquary glows warm gold, and a silent spectral guardian stands over it.",
    "recado": "A running messenger hands the hero a folded letter closed with a red wax seal, the seal catching the only light.",
}
BICHOS = {
    "vespera": "of rats carrying tiny glowing lantern-lights on their backs",
    "metronomo": "of moths with brass gear-shaped wings",
    "aquarela": "of small rabbits made of dripping ink",
    "cinzario": "of beetles glowing like embers",
    "avesso": "of pale spiders crawling on the ceiling",
}
for tipo, frase in SERVICO.items():
    for mundo, cena in MUNDOS.items():
        PROMPTS[f"rotina-{tipo}-{mundo}"] = _p(cena, frase.format(bicho=BICHOS[mundo]), mundo)


def recortar(origem: Path, destino_id: str) -> None:
    """Faixa 3:1 do meio (um pouco acima do centro, onde fica o assunto), 1536×512 e 768×256."""
    from PIL import Image

    im = Image.open(origem).convert("RGB")
    w, h = im.size
    alto = round(w / 3)
    topo = max(0, min(h - alto, round(h * 0.42 - alto / 2)))
    faixa = im.crop((0, topo, w, topo + alto))
    faixa.resize((1536, 512), Image.LANCZOS).save(PASTA / f"{destino_id}.webp", "WEBP", quality=80)
    faixa.resize((768, 256), Image.LANCZOS).save(PASTA / f"{destino_id}-768.webp", "WEBP", quality=80)


def gerar(ids: list[str]) -> None:
    from gradio_client import Client

    cliente = Client("mcp-tools/Qwen-Image", token=os.environ.get("HF_TOKEN"))
    bruto = Path("/tmp/banners-d4")
    bruto.mkdir(exist_ok=True)
    for i in ids:
        r = cliente.predict(prompt=PROMPTS[i], negative_prompt=NEG, seed=0, randomize_seed=True, aspect_ratio="16:9",
                            guidance_scale=4, num_inference_steps=16, api_name="/generate_image")
        destino = bruto / f"{i}.png"
        destino.write_bytes(Path(r[0]).read_bytes())
        recortar(destino, i)
        print(i, "semente", r[1], flush=True)


if __name__ == "__main__":
    pedidos = sys.argv[1:] or [i for i in PROMPTS if not (PASTA / f"{i}.webp").exists()]
    gerar(pedidos)
