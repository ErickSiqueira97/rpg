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
NEG = ("text, letters, numbers, digits, signage, black bars, letterbox, watermark, logo, signature, cartoon, anime, cute, chibi, bright saturated colors, "
       "visible face, blurry, low resolution, frame, border")
FIM = ("full-bleed image with no black bars or letterbox, epic and somber mood, concept art for a dark fantasy film. Key elements sit in the middle horizontal band; "
       "the lower-left area stays dark and calm.")
HEROI = "In the right foreground a lone cloaked hero seen from behind, face hidden, {arma}, rim-lit by that light."

PALETA = {
    "vespera": "muted palette of deep night blue and warm sepia, amber lantern light, salt mist and drizzle",
    "cinzario": "muted palette of charcoal grey, blue-black and ember orange, drifting ash and embers",
    "avesso": "palette of deep violet, bruised purple and black, cold lilac glow, impossible geometry, floating debris",
    "aquarela": "washed-out watercolor tones of faded rose, pale teal and ochre, ink bleeding into mist, melancholic",
    "metronomo": "palette of tarnished bronze, brass and smoky umber, ticking gears, warm furnace light, dust in the air",
    "rasgo": "palette of black, deep crimson and molten red, a glowing tear of light splitting the sky, sparks and smoke",
    "gume": "palette of rust red, cold iron grey and dirty snow white, smoke from forges, grey ash snow falling",
    "areal": "palette of pale gold sand, deep indigo dusk and shards of glass catching light, sand flowing uphill, heat haze",
    "relento": "palette of pale sky blue, faded green hills and chalk white stone, wind-blown grass, a low golden sun",
    "urdume": "palette of ash grey wool, dull ivory and dried-blood red thread, pale moonlight, loose fibers drifting in the wind",
}


def _p(cena: str, foco: str, mundo: str, arma: str = "sword lowered") -> str:
    return (f"A dark, cinematic fantasy digital painting, wide panoramic shot of {cena}. {foco} "
            f"{HEROI.format(arma=arma)} Painterly brushwork, {PALETA[mundo]}, volumetric light, {FIM}")


PROMPTS: dict[str, str] = {
    "prova-da-guilda": _p(
        "a vast vaulted stone hall at night, bare walls, arches, a long counter with ledgers and wax seals",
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
        "a rough medieval dirt-and-cobble track winding through a burned land of ash dunes, smoldering embers along the path",
        "An ambush of ragged hooded highwaymen with clubs blocks the track beside an overturned wooden cart, and their "
        "bearded leader in a scorched leather coat swings a glowing red-hot iron chain, the only warm light in the scene.", "cinzario"),
    "contrato-masmorra-contrapeso": _p(
        "a deep clockwork dungeon, a vertical shaft of interlocking bronze gears and stairs",
        "A colossal brass pendulum, a heavy round bob on a long rigid rod, swings across the shaft above a chasm, and "
        "before it stands a hulking bronze automaton guardian with a furnace glowing in its chest.", "metronomo"),
    "contrato-vale-desbotado": _p(
        "a wide valley where the colors are draining away, half the hills vivid and half faded to grey paper",
        "A tall pale deer with antlers like dripping brushstrokes walks through the mist, draining color from the "
        "grass behind it; something glows faintly in its antlers.", "aquarela", "bow in hand"),
    "contrato-pedagio-da-vila-seca": _p(
        "a poor mountain village of stone houses on a dry ridge, a single wooden bridge over a gorge closed by a "
        "heavy iron toll gate, a line of villagers carrying pots and hoes to pay",
        "On the bridge stands a broad lord in riveted iron-studded leather with a great axe, two iron-collared mastiffs "
        "at his feet; beside the hero, a young clerk with a ledger looks away from the lord.", "gume",
        "hand on the hilt"),
    "contrato-poco-segundo": _p(
        "the bottom of an immense stone well turned into a dungeon, stairs spiraling down into darkness",
        "At the very bottom, facing the hero, a towering humanoid stone golem guardian three times his height, with one "
        "cold lilac eye, stands before a floating heart-shaped crystal, debris hovering upside down around them.", "avesso"),
    "contrato-torres-de-cinza": _p(
        "a ruined city of tall ash-grey towers under siege, siege fires on the plain",
        "Ranks of soot-black soldiers surround the towers, and on a rise their commander, a gaunt old general with a "
        "bare grey head, long white beard and a sooty patched cloak, raises a burning standard, embers and ash raining down.", "cinzario"),
    "contrato-fenda-rubra": _p(
        "a deep red rift torn into the ground and the sky, cliffs of black rock",
        "In the middle of the scene a large young red dragon, clearly visible and lit from below, coils on a ledge "
        "around a nest of five big glowing eggs, wings half open, molten crimson light pouring up from the fissure.", "rasgo", "shield raised"),
    # Fase C2: os 5 contratos novos (2 B, 2 A e 1 S).
    "contrato-lote-sem-mundo": _p(
        "a grand auction hall inside a clockwork city, galleries of masked bidders, giant brass clock faces on the walls",
        "In the center, on a velvet pedestal under a hanging chandelier, a small ornate brass wind-up box glows with "
        "foreign blue light, and a tall woman thief with a heavy auction gavel leaps onto the stage from a balcony.",
        "metronomo"),
    "contrato-caderno-de-cinzas": _p(
        "a burned archive library of tall blackened shelves, drifting ash like snow, scorched books",
        "In the center, at a high desk lit by one candle, a gaunt robed scribe with no shadow writes names with charcoal "
        "in a huge open book whose pages crumble into ash, while faint grey silhouettes fade from the shelves.",
        "cinzario"),
    "contrato-cartas-ao-ontem": _p(
        "a crooked night post office in a clockwork city, walls of brass pigeonholes stuffed with sealed letters",
        "In the center, a tall bronze automaton courier with a long coat and a leather mail bag strides through a storm "
        "of floating letters, each letter stamped with a glowing clock seal, the clocks on the walls running backwards.",
        "metronomo"),
    "contrato-estalagem-sem-nome": _p(
        "a tall crooked roadside inn on a misty painted road, dozens of glowing windows, paint dripping from its walls",
        "In the center, at the open doorway, a tall innkeeper woman holds up a giant ring of hundreds of keys, while "
        "the corridor behind her has dark doors smeared with dripping ink stains.",
        "aquarela"),
    "contrato-cacada-do-rasgo": _p(
        "a narrow stone bridge across a deep glowing tear in the world, black cliffs, mist rising from the abyss",
        "In the middle of the bridge a pale spectral hunter knight in frost armor on a misty horse raises a horn, "
        "riders of fog behind him, and in front of the hero a small child with a glowing seam of light on her chest "
        "hides behind the hero's cloak.", "rasgo", "shield raised"),
    # Fase C4, Saga 4: O Cerco de Urdume (capa e 6 atos; o arquivo é <saga>-<n>, a chave do jogo é <saga>:<n>).
    "cerco-de-urdume": _p(
        "a walled town in the middle of an endless plain of grey carded wool, three concentric rings of towering woven walls",
        "The walls are made of tightly knitted thick red-and-ivory thread like giant tapestry, and outside on the plain "
        "tall faceless figures made of loose unraveling thread walk slowly toward the town under a pale moon.", "urdume"),
    "cerco-de-urdume-1": _p(
        "the inner ring of a giant woven wall at night under storm clouds, a fresh hole where a whole row of knitting has unraveled",
        "Loose threads hang from the hole like a pulled sweater, guards with lanterns and robed weavers stand below it, "
        "and through the hole faceless thread figures watch from the dark plain beyond.", "urdume", "hand on the loose thread"),
    "cerco-de-urdume-2": _p(
        "a patrol crossing an endless plain of grey wool that looks like carded fleece, low clouds",
        "A huge rolling ball made of tangled thread figures, big as a cart, tumbles after the patrol, and a single "
        "embroidered thread glows faintly inside it.", "urdume", "spear lowered"),
    "cerco-de-urdume-3": _p(
        "a great woven town gate at dusk, lanterns on the wall, townsfolk crowding behind the guards",
        "A lone faceless figure of loose thread wearing an old hat stands at the gate with an open hand, and a towering "
        "guardian construct of hard braided rope with blade arms marches out toward it.", "urdume", "sword half drawn"),
    "cerco-de-urdume-4": _p(
        "a vast vaulted cellar under a weavers' hall, rows of spools as big as barrels each with a name tag, warm glowing thread",
        "An enormous spindle turns by itself in the middle, winding thread from the walls, beside a table with a huge open "
        "ledger and folded letters sealed with a single letter A.", "urdume", "lantern raised"),
    "cerco-de-urdume-5": _p(
        "the middle ring of the woven walls under a huge long moon, robed weavers singing on top of the wall",
        "The three rings of wall pull toward each other like the laces of a giant boot, and a war loom with spear arms "
        "guards the main loop, sparks of thread flying.", "urdume", "blade raised against the loom"),
    "cerco-de-urdume-6": _p(
        "a town square where three rings of woven walls have been pulled into a single knot as tall as a cathedral",
        "Through gaps in the pulsing knot other worlds flicker, a glass tower, a clock, a painted sky; a woman bound in "
        "the thread at its heart opens her arms, and a folded letter hangs from a strand.", "urdume", "sword lowered"),
    # Fase C4, Saga 5: A Coroa de Ferrugem.
    "coroa-de-ferrugem": _p(
        "a kingdom of iron valleys under a red sky, two rival castles on opposite ridges and a mercenary camp between them",
        "In the middle, a crater smokes where a crown of red rusted iron glows on a rock, and grey ash snow drifts down "
        "from northern mountains.", "gume"),
    "coroa-de-ferrugem-1": _p(
        "a mercenary camp at dusk, campfires, tents and a tall red banner on a pole",
        "A charismatic woman captain in red-scarfed armor raises a cup among her soldiers, while a young banner-bearer "
        "slips into a map tent in the background.", "gume", "spear resting on the shoulder"),
    "coroa-de-ferrugem-2": _p(
        "a castle on a high iron valley under siege, a small town clinging to its walls",
        "At the gate, an empty suit of armor filled with glowing molten iron, taller than a man, blocks the way while "
        "a messenger with a white flag descends the road.", "gume", "shield raised"),
    "coroa-de-ferrugem-3": _p(
        "a smoking crater in a forest whose trees have bark of iron, the ground turned to rust",
        "At the bottom a rusted iron crown glows on a rock, and a hollow figure of rust shaped like an old king rises "
        "from the ground to guard it; banners of two houses on the horizon.", "gume", "sword drawn"),
    "coroa-de-ferrugem-4": _p(
        "a mountain pass in the north under falling warm grey ash snow, refugees with furs coming down",
        "Pieces of calendars, small bells and toys fall with the snow, and a knight in cracked frost armor who does not "
        "know what year it is stands in the mouth of the pass.", "gume", "torch raised"),
    "coroa-de-ferrugem-5": _p(
        "a great feast hall of anvils and iron pillars, a long table with two noble houses and mercenaries",
        "A goblet falls, a guest collapses, the iron doors close by themselves, and an executioner in red armor walks in "
        "with a heavy blade.", "gume", "hand on the hilt"),
    "coroa-de-ferrugem-6": _p(
        "a vast underground forge under a red eclipse seen through a shaft, a river of molten iron",
        "Soldiers in red cloaks walk toward a giant crucible pulled by their own armor, and in the middle a woman "
        "wearing the rusted crown, half turned to iron, raises her arms.", "gume", "sword lowered"),
    # Fase C4, Saga 6: O Herdeiro da Areia Lenta.
    "herdeiro-da-areia-lenta": _p(
        "an endless desert where golden sand flows uphill toward a gigantic hourglass tower of glass as tall as a mountain",
        "A city of glass glitters at the foot of the dunes, and on a ridge a slim masked boy in desert robes raises a hand "
        "and the wind obeys him.", "areal"),
    "herdeiro-da-areia-lenta-1": _p(
        "a palace of glass in a desert city at sunset, rows of hourglasses on stone shelves, a garden of glass flowers",
        "A tired noble duke receives large keys while a teenage heir and his stern tutor watch, and an old hourglass "
        "keeper with trembling hands hides behind a pillar.", "areal", "hand on the sword"),
    "herdeiro-da-areia-lenta-2": _p(
        "a glass city at night bursting into a rain of shards and molten light, soldiers climbing the walls",
        "A duelist in mirrored armor that reflects the fire blocks the sand gate, while a boy and a woman run along the "
        "wall toward the dark dunes.", "areal", "sword drawn"),
    "herdeiro-da-areia-lenta-3": _p(
        "a nomad camp among moving dunes, stone kilns blowing glass, colorful glass charms hanging on poles",
        "A beetle as big as a house eats the slow sand at the edge of the camp, and in the middle a boy reads a folded "
        "letter while a word glows on his tongue.", "areal", "spear lowered"),
    "herdeiro-da-areia-lenta-4": _p(
        "a deep glass mine full of glowing crystal galleries, rebels with torches",
        "A masked leader with a blank white mask raises a hand to stop the wind, and a general whose body is covered in "
        "glass plates defends the last gallery.", "areal", "shield raised"),
    "herdeiro-da-areia-lenta-5": _p(
        "a palace of stopped clocks on the edge of the desert, an assembly hall with nobles in rich robes",
        "A giant guardian made of clock hands blocks the judgment door, and a woman in a dark veil looks through a "
        "window at the distant hourglass tower.", "areal", "hand on the hilt"),
    "herdeiro-da-areia-lenta-6": _p(
        "the inside of a mountain-sized hourglass of glass, rivers of golden sand rising and falling through the neck",
        "At the narrow neck a boy with a glowing word on his lips commands the sand, cracks in the glass open onto other "
        "worlds, and a single grain of sand floats still.", "areal", "sword lowered"),
    # Fase C4, Saga 7: As Seis Eras de Véspera.
    "seis-eras-de-vespera": _p(
        "one harbor town painted as four eras side by side, straw huts, stone streets, a lantern-lit present and a city of ash",
        "In the middle a walking water clock the size of a wagon drips backward, and six glowing threads float above the "
        "rooftops toward a hooded archivist.", "vespera"),
    "seis-eras-de-vespera-1": _p(
        "a candle-lit archive of a guild of cartographers, tall shelves, an open iron vault",
        "On the desk lies a fresh ledger page dated tomorrow, signed with a single letter A, and an old woman arrives "
        "with a dripping water clock on wheels.", "vespera", "lantern raised"),
    "seis-eras-de-vespera-2": _p(
        "a riverside settlement of straw and stone on its founding day, builders raising a first foundation stone",
        "A living stone guardian rises over the building site, and a thin thread of light glows inside the foundation "
        "stone, watched by a young squire.", "vespera", "sword lowered"),
    "seis-eras-de-vespera-3": _p(
        "a fallen town in the future turned to ash and black glass, an empty guild tower standing alone",
        "On the tower stairs a servant with needle-like fingers holds a glowing thread, and a scavenger girl with dark "
        "glass goggles points the way.", "cinzario", "sword drawn"),
    "seis-eras-de-vespera-4": _p(
        "an impossible tower where every floor is a different era, straw, stone, lanterns, ash, a broken clock face on top",
        "On the last floor a faceless knight made of the armor of every era guards a single glowing thread.",
        "avesso", "shield raised"),
    "seis-eras-de-vespera-5": _p(
        "a town frozen in time at midday, people stopped mid-step, a bell's sound visible as rings in the air",
        "In the square an older, tired version of the hero blocks the way to a water clock on wheels.", "vespera",
        "sword half drawn"),
    "seis-eras-de-vespera-6": _p(
        "a library without walls at the end of time, shelves floating over darkness, each book a dying world",
        "At a single archivist desk an ancient hooded man holds six glowing threads between his fingers and lowers "
        "his hood.", "avesso", "sword lowered"),
    # Fase C5: O Leilão da Casa Ponteiro (campanha em grupo).
    "grupo-leilao-ponteiro": _p(
        "a masked ball in a clockwork mansion high above a city of gears, chandeliers turning like cogs",
        "A crowd of masked dancers waltzes around an auction stand where a large brass winding key glows on velvet.",
        "metronomo", "hand on hilt"),
    "grupo-leilao-1": _p(
        "a vault full of turning gears behind a ballroom, velvet ropes and brass pipes",
        "A tall brass automaton with an auctioneer's gavel for a hand guards a glowing winding key and a bound nobleman.",
        "metronomo", "sword drawn"),
    "grupo-leilao-2": _p(
        "the streets of a city of gears at night, huge brass gates closing slowly, gas lamps and steam",
        "On top of a clock tower a nobleman made of springs and porcelain winds up clockwork guards that march below.",
        "metronomo", "sword drawn"),
    # Fase C5: A Caçada do Cervo de Vidro (campanha em grupo).
    "grupo-cacada-cervo": _p(
        "painted hills where the colors run like wet watercolor, a forest of smeared trees",
        "A stag made of clear glass stands on a hilltop, and wherever it steps the colors of the grass turn bright again.",
        "aquarela", "bow drawn"),
    "grupo-cacada-1": _p(
        "a misty dark clearing at dusk in a smeared watercolor forest, fresh paint footprints on the ground, light rain",
        "A pack of dogs made of runny ink wash circles a small glass fawn hidden in the grass, led by a large ink wolf.",
        "aquarela", "bow drawn"),
    "grupo-cacada-2": _p(
        "painted hills at night, every color draining to grey where hired hunters with nets pass",
        "A merchant in a bright patchwork coat, grey as ash underneath, raises a saw toward a cornered glass stag in "
        "the valley while hunters close in with nets.", "aquarela", "sword drawn"),
    # Fase C5: O Cerco do Bastião Cinzento (campanha em grupo).
    "grupo-cerco-bastiao": _p(
        "a grey stone fortress on a ridge at the edge of an ash-covered wasteland, a small stone village behind it",
        "Down the slope a horde of ash soldiers marches behind a burnt cloth banner, under a sky full of falling ash.",
        "cinzario", "shield raised"),
    "grupo-bastiao-1": _p(
        "a grey fortress at dusk, villagers carrying stones to the wall, a blacksmith's forge glowing",
        "In an old cistern beneath the wall an ash scout on a horse of embers studies a sawn iron grate.",
        "cinzario", "lantern raised"),
    "grupo-bastiao-2": _p(
        "a fortress gate under siege at night, burning oil on the walls, ladders of ash against the stone",
        "A battering ram made of fused ash corpses slams the gate, and chained prisoners glow with ember chains behind it.",
        "cinzario", "sword drawn"),
    "grupo-bastiao-3": _p(
        "the courtyard of a grey fortress at the last hour before dawn, fire and ash everywhere",
        "A dead standard-bearer in melted armor plants a burnt cloth banner, and ash soldiers rise from the ground around it "
        "while the first light touches the horizon.", "cinzario", "sword drawn"),
    # Fase C8: travessias no Corvo-Marinho (o navio fora da campanha em grupo).
    "travessia-livro-de-contas": _p(
        "a freshly repainted two-masted ship leaving a misty harbor town at morning, gulls over grey water",
        "A grey-haired ship scribe opens a crate in the hold and finds a ledger under bales of wool, while a lean "
        "smuggler waits on a far wooden pier.", "vespera", "hand on hilt"),
    "travessia-fruto-que-nao-apodrece": _p(
        "a two-masted ship crossing a stormy dark sea toward a coast of grey ash and dead orchards",
        "An open dark wooden box holds twelve strange glowing fruits, and on the ash shore a collector with a glass "
        "blade waits beside a warehouse.", "cinzario", "sword drawn"),
    "travessia-imediato-partido": _p(
        "clockwork docks with brass cranes at dusk, a two-masted ship arriving after a long voyage",
        "A broad-shouldered old first mate with a split oar stands on top of a brass crane, his raider crew behind "
        "him, and a woman captain faces him from the ship's bow.", "metronomo", "sword drawn"),
    # Fase C6: missões solo e campanhas em grupo das Referências.
    "missao-urna-da-companhia": _p(
        "a mountain trail of five stone cairns under a wide pale sky, a valley of wildflowers far below",
        "A sullen boy walks three steps behind, holding a small clay urn against his chest, while an old stone sentinel "
        "half-buried in the slope opens its eyes.", "vespera", "walking staff in hand"),
    "missao-familia-de-rufino": _p(
        "a tidy farmhouse on grey salt flats, a village road and an abandoned windmill in the distance",
        "A huge farmer stands in a child's bedroom that is too neat, and on the road a band of mercenaries rides toward "
        "the village.", "vespera", "hand on hilt"),
    "missao-hora-que-se-repete": _p(
        "a clockwork district frozen at three in the afternoon, a market street, a crack in the sky shaped like a clock face",
        "Apples fall from a vendor's cart in the exact same arc for the hundredth time, and a giant clock hand stands "
        "awake in the middle of the square.", "metronomo", "sword drawn"),
    "missao-estalagem-nomes-riscados": _p(
        "a crooked wooden roadside inn on a road of grey ash at night, warm firelight in the windows, smoke curling low",
        "Inside, a servant with a blank, smiling face carries soup past a woman who reaches for him, and a thin clerk "
        "with ash-black fingers holds a great ledger bound in pressed ash while a shadow of soot rises from the hearth.",
        "cinzario", "hand on hilt"),
    "missao-correio-que-entrega-ontem": _p(
        "a narrow clockwork street before dawn, a small mail house with a brass bell tower, blank shop fronts without signs",
        "A huge watchdog made of stamped brass and old wax seals stands over a torn mail sack full of letters, and in "
        "the back room an old iron mailbox engraved with a clock face glows warm.", "metronomo", "hand on hilt"),
    "missao-exame-dos-cartografos": _p(
        "a painted watercolor valley in the morning whose hills drip and shift like wet paint, a small striped exam tent",
        "Six young candidates hold maps and brushes while a towering guardian made of fresh dripping paint rises from "
        "the river, and a woman in a stained apron watches with a red notebook.", "aquarela", "sword lowered"),
    "missao-torneio-da-taca-rachada": _p(
        "a torn floating fragment of land in a starless void holding a ruined sand arena, a roaring hostile crowd on the stands",
        "A faceless armored warrior made of pale echoing light stands in the sand, and in a high balcony a smiling "
        "nobleman in an embroidered coat raises a cracked golden cup that leaks sand.", "rasgo", "sword drawn"),
    "missao-muralha-de-brumal": _p(
        "a towering white stone city wall at dusk above a valley of rising violet mist, a glowing fissure in the valley floor",
        "Giants made of mist with iron brands on their chests walk toward the gate, and the largest one stops below "
        "the wall and calls out, while bells ring in the city behind.", "avesso", "sword drawn"),
    "grupo-torre-das-cartas-vivas": _p(
        "a tall clockwork tower in a brass city where the floors are made of giant playing cards stacked to the sky",
        "Paper-card soldiers march in a line up the stairs, and at the very top a queen card with a woman's face glows in the window.", "metronomo", "sword drawn"),
    "grupo-torre-cartas-1": _p(
        "a hall of giant playing cards inside a clockwork tower, a market of card stalls and a winding staircase",
        "A hooded hunter with a crossbow loaded with ace cards waits on the stairs, a stolen deck at his belt, while card soldiers march below.", "metronomo"),
    "grupo-torre-cartas-2": _p(
        "the top floor of a tower of cards, mirrors reflecting cards instead of faces, a bridge of cards over an abyss",
        "A tall queen card steps out of the deck with a living woman's face, flying ace cards circling her like blades.", "metronomo", "sword drawn"),
    "grupo-semente-que-cobra": _p(
        "an inverted twilight world of floating roots, a hidden giant plant whose seeds fall like glowing embers",
        "Small seeds glow in the chests of travelers, and hounds made of roots sniff the ground while a vast plant matriarch looms in the dark.", "avesso"),
    "grupo-semente-1": _p(
        "a crooked healer's hut with no sign in an alley of roots at night, a garden of people half turned into plants",
        "A doctor in green gloves opens the door with a tired smile, and in the garden an old man covered in roots rises to attack.", "avesso"),
    "grupo-semente-2": _p(
        "a tunnel of living roots descending to a vast underground chamber where stolen memories hang like glowing fruit",
        "A colossal plant matriarch opens her leaves at the heart of the chamber, dropping walking grafts of root and flesh.", "avesso", "sword drawn"),
    "grupo-saloes-do-avesso": _p(
        "a dreamlike inverted palace of mirrors and endless halls inside a sleeping man's mind",
        "A ghostly cursed troop with empty medal ribbons marches down a hall, and on a mirror throne a man identical to the sleeper smiles.", "avesso"),
    "grupo-saloes-1": _p(
        "a hall of many doors opening onto memories, a corridor of portraits with a child's face scratched out",
        "A young woman with a hand mirror leads the way, while an armed memory made of shifting light guards a locked door.", "avesso"),
    "grupo-saloes-2": _p(
        "a barracks courtyard inside a dream, guards with borrowed faces turning slowly, a staircase up to a third hall",
        "The largest guard has the face of a little girl and blocks the stairs, while a cursed troop stands in formation.", "avesso", "sword drawn"),
    "grupo-saloes-3": _p(
        "a bridge of hanging medals over a void leading to a mirror throne at the bottom of a dream",
        "A man identical to the sleeper sits on the mirror throne and strikes the glass, releasing reflections of himself.", "avesso", "sword drawn"),
    "grupo-horas-vazias-do-areal": _p(
        "a fortress of sandstone and glass on top of a dune under a still moon, sand flowing uphill toward it",
        "Faceless guardians with hourglasses in their chests stand on the walls, and a woman looks down from the highest window.", "areal"),
    "grupo-horas-vazias-1": _p(
        "a desert caravan at sunset crossing dunes where sand runs uphill, a dry well and a gate of glass in the distance",
        "Glass jackals hunt silently around the caravan, and at the gate a female guardian with an almost full hourglass in her chest waits.", "areal"),
    "grupo-horas-vazias-2": _p(
        "a corridor of plain unmarked stone chambers inside a desert fortress, each door opening onto a duel",
        "An ancient guardian with an almost empty hourglass in his chest stands in the last chamber, sand pouring from the cracks.", "areal", "sword drawn"),
    "grupo-horas-vazias-3": _p(
        "a stair of sand rising to a throne room of hourglasses under a frozen moon, a garden of glowing hours",
        "A pale lord of empty hours turns the great hourglass of the throne, raising armed mirages from the sand, while a woman watches.", "areal", "sword drawn"),
    "grupo-rachadura-na-bigorna": _p(
        "a colossal anvil the size of a city floating in a red tear in the sky, chunks of broken worlds chained around it",
        "Hammers bigger than towers nail pieces of worlds together, and a thin glowing crack runs down the side of the anvil.", "rasgo"),
    "grupo-bigorna-1": _p(
        "a dock of floating wreckage in a red void, chunks of worlds tied with chains, a workshop and a floating prison",
        "A commander unrolls a map of the giant anvil on a crate, and a war machine shaped like a hammer descends on the dock.", "rasgo"),
    "grupo-bigorna-2": _p(
        "an approach platform before a colossal anvil, a bridge of hammers and a signal tower in a red void",
        "A captain in armor made of fragments of her own world defends the only passage, soldiers of shards behind her.", "rasgo", "sword drawn"),
    "grupo-bigorna-3": _p(
        "the hull of a colossal anvil in a red void, a glowing crack splitting its side, a bridge high above",
        "The anvil itself awakens, releasing hammer machines, while a tyrant in a heavy coat watches from the bridge above.", "rasgo", "sword drawn"),
    "grupo-fiandeira-atras-das-linhas": _p(
        "a grey war-torn plain of carded wool at dawn, trenches of wool and a sunken city glowing underground",
        "Gaunt figures made of loose threads patrol the plain, pulling threads from sleeping soldiers, and a lone weaver's loom glows far below.", "urdume"),
    "grupo-fiandeira-1": _p(
        "wool trenches on a grey plain at dawn, a broken bridge and a watchtower of tangled thread, a gate leading underground",
        "A giant made of tangled threads, faces woven into its body, guards the gate, and a sergeant in a patched cloak checks his map.", "urdume", "sword drawn"),
    "grupo-fiandeira-2": _p(
        "a sunken underground city of hanging wool cages, a loom glowing in the middle, a hall of loose threads",
        "A king made of unraveled thread rises from his hall, loose threads lashing out, while a weaver works the loom among the cages.", "urdume", "sword drawn"),
    # Plano de 15/12 (segunda rodada), item 3: A Praça do Patíbulo, capa e noites.
    "grupo-praca-do-patibulo": _p(
        "a crowded torch-lit city square at dawn, a new wooden gallows in the middle, city walls with an army of shining armor gathering outside",
        "An old locksmith in chains climbs the gallows steps beside a marshal with a greatsword, the iron handle of the trapdoor glinting.", "vespera"),
    "grupo-patibulo-1": _p(
        "a closed city gate at night, rooftops around a torch-lit square, a stone jail with barred windows, silent bell towers",
        "A hooded executioner in black armor guards a cell door, while a jailer with a ring of keys watches the gallows trapdoor.", "vespera", "sword drawn"),
    "grupo-patibulo-2": _p(
        "a city square turned battlefield at sunrise, a fleeing crowd, guards fighting soldiers in shining sky-colored armor, a gallows at the center",
        "A marshal with a greatsword stands on the gallows holding the trapdoor shut, an old locksmith kneeling behind him.", "vespera", "sword drawn"),
    "grupo-patibulo-3": _p(
        "a ruined city square at night, smoke rising from a burning palace, a breach in the city wall, a bell tower against the sky",
        "A towering emperor from another world walks through the breach with six glowing door handles hanging on his chest, star-bright scouts falling from the sky around him.", "vespera", "sword drawn"),
    # Plano de 15/12, segunda rodada, item 2: as duas campanhas das Referências F4 que não tinham prompt.
    "grupo-provas-dos-novatos": _p(
        "a guild training yard of packed earth at dusk below the lighthouse town, banners on poles, a wooden judges' platform",
        "A stern examiner in a long grey coat holding a ledger watches a small group of young recruits, and in the shadow "
        "of an archway a hooded man offers a glinting brass rank stamp to one of them.", "vespera"),
    "grupo-provas-1": _p(
        "a guild training yard at dusk with four marked stations: an empty map room, a fox-filled grove, straw training dummies and a tournament ring",
        "Armed straw dummies lurch to life in the yard while sly foxes dart between them, and a hooded former examiner with a "
        "dagger waits in the tournament ring under hanging lanterns.", "vespera", "short blade drawn"),
    "grupo-provas-2": _p(
        "a moonlit country road through windswept hills, a field of thistles, an old windmill and a worn stone bridge over a river",
        "A huge scaled serpent coils around the old bridge, demanding a toll, while hooded pursuers close in along the road "
        "and fresh boot prints lead onto the bridge.", "relento"),
    "grupo-festival-das-academias": _p(
        "a festival square on windswept hills crowded with tall wooden stands and the colorful banners of many academies",
        "Young students in different uniforms gather below a grand stand where a white-haired headmistress reads the rules, "
        "and a pale-masked judge watches from the edge of the crowd.", "relento"),
    "grupo-festival-1": _p(
        "a festival of trials across rooftops, a cluttered alchemy laboratory and a training arena on windswept hills",
        "A massive rebellious training construct of wood and iron breaks its chains in the arena, swinging its fists, "
        "while students race across the rooftops behind it.", "relento", "sword drawn"),
    "grupo-festival-2": _p(
        "a festival arena at night with emptied stands, corridors of iron cages and torn banners",
        "A stitched beast made of three creatures bursts from an open cage, roaring, and judges in white masks reveal "
        "themselves as renegades with drawn blades.", "relento", "sword drawn"),
    "quatro-mestres-antes-do-ocaso": _p(
        "four slender towers on four horizons, wind hills, chimney smoke, a lightning spire and glass dunes, all under one huge low red sun",
        "A lone bronze door stands in the sand in the middle distance, and the sun is about to set behind it.", "areal"),
    "quatro-mestres-antes-do-ocaso:1": _p(
        "a slender chalk-white tower on green hills, ringed by weathervanes spinning without wind, a terrace near the top",
        "An empty suit of armor holding a different weapon on each step guards the spiral stair, and an old woman with a staff waits on the terrace.", "relento"),
    "quatro-mestres-antes-do-ocaso:2": _p(
        "a black brick tower rising out of a city of chimneys, a hot forge glowing at the top",
        "A serpent made of soot and smoke coils around the tower, and a burly smith in a scorched apron watches from the top.", "cinzario", "sword drawn"),
    "quatro-mestres-antes-do-ocaso:3": _p(
        "an iron needle tower covered in lightning rods above a city of giant gears, a bolt striking its tip",
        "A brass clockwork lark the size of a man dives from the rope room, and a nearly blind old man listens at the door.", "metronomo", "sword drawn"),
    "quatro-mestres-antes-do-ocaso:4": _p(
        "a sandstone tower among dunes of glass, sand flowing uphill around it, a garden of stone statues at its feet",
        "A giant of melted glass sand rises from a dune, and a broad woman with a mace on her shoulder guards the door.", "areal", "sword drawn"),
    "quatro-mestres-antes-do-ocaso:5": _p(
        "a stone lookout terrace with a bell at the edge of a deep sand valley, a lone bronze door standing in the sand far below",
        "A shadow as big as a valley walks ahead of the setting sun toward the lookout, and a bell ringer pulls the rope.", "areal"),
    "quatro-mestres-antes-do-ocaso:6": _p(
        "a lone bronze door standing in the sand, a red sky and a setting sun visible through its open frame",
        "A tall swordsman in a long dusk-colored coat waits before the door as the air around him freezes in place.", "areal", "sword drawn"),
    "companhia-que-bebe-a-terra": _p(
        "an endless plain of grey ash under a dull sky, a colossal black iron pump the size of a district drinking from the ground",
        "Green sap glows through its hoses, and a band of outlaws with coal-blackened faces watches it from a ridge of slag.", "cinzario"),
    "companhia-que-bebe-a-terra:1": _p(
        "an iron train platform in a field of grey ash at dusk, a house-sized pump with hoses at the end of the rails",
        "Iron arms and a drinking nozzle rise from the pump as outlaws arm a charge beside the tracks.", "cinzario", "sword drawn"),
    "companhia-que-bebe-a-terra:2": _p(
        "a street of plank houses at the mouth of a mine at night, three pumps looming behind, lanterns swinging",
        "A line of grey dead miners with picks on their shoulders walks down into the mine, led by a shouting dead foreman.", "cinzario", "sword drawn"),
    "companhia-que-bebe-a-terra:3": _p(
        "an armored train racing straight across fields of grey ash, black-painted windows and sealed tanks, smoke trailing",
        "A hound fed on living coal, its mouth glowing like a furnace, runs along the wagon roofs toward the outlaws.", "cinzario", "sword drawn"),
    "companhia-que-bebe-a-terra:4": _p(
        "a hill of slag with old furnace caves and a campfire, company lanterns lighting up one by one all around the hill",
        "A gang leader with a heavy crossbow stands over an open chest of money while his own band turns to face him.", "cinzario", "sword drawn"),
    "companhia-que-bebe-a-terra:5": _p(
        "a church-sized cellar with rows of glass tanks full of glowing green sap, sleeping figures inside each tank",
        "One tank in the middle stands open and empty, wet footprints leading away to a man who wears the face of an ally.", "cinzario", "sword drawn"),
    "companhia-que-bebe-a-terra:6": _p(
        "a colossal black iron pump the size of a district, chimneys and hoses plunging into the dark depths of the ground",
        "Iron arms unfold to guard its glowing green heart, and a director in a clean coat watches from a command bridge above.", "cinzario", "sword drawn"),
    "dia-em-que-vespera-caiu": _p(
        "an old stone city at noon with half of its central district collapsed into a crater, a great stone arch broken on the ground",
        "Hundreds of grey hawks perch silently on the remaining rooftops, and a dark shape rises slowly from deep below the crater.", "vespera"),
    "dia-em-que-vespera-caiu:1": _p(
        "an old stone district around a great cistern, hundreds of grey hawks perched silently on every rooftop",
        "A barefoot girl draws chalk circles on the square while the largest hawk spreads its wings on the cistern tower.", "vespera"),
    "dia-em-que-vespera-caiu:2": _p(
        "a long street of workshops at night with open doors, lanterns hanging over the pavement",
        "A file of grey dead soldiers in old uniforms walks in perfect step, and a woman in a closed cloak calls one of them by name.", "vespera", "sword drawn"),
    "dia-em-que-vespera-caiu:3": _p(
        "a city district just collapsed at noon, a great stone arch fallen across the square, dust hanging in the air",
        "A hunter in a dark bronze helm lifts a beam from the rubble while grey dead figures try to walk out of houses that no longer exist.", "vespera", "sword drawn"),
    "dia-em-que-vespera-caiu:4": _p(
        "the walkway on top of a tall cracked old city wall, a collapsed district below and a burnt valley on the horizon",
        "A hunter in a closed bronze helm with no eye slits waits in the middle of the walkway, a blade in hand.", "vespera", "sword drawn"),
    "dia-em-que-vespera-caiu:5": _p(
        "a huge crater in the middle of a city where a market used to be, its edges slowly crumbling",
        "A young man with a melted bronze necklace sits on a stone at the bottom, ringed by grey dead soldiers, a smaller figure one step behind him.", "vespera", "sword drawn"),
    "dia-em-que-vespera-caiu:6": _p(
        "a hidden stone gallery under a city around the mouth of a deep well, stones and dust pulled downward",
        "A dark shapeless mass the size of a house rises slowly from the well, and everything around it sags under its weight.", "vespera", "sword drawn"),
    "pacto-das-lanternas-acesas": _p(
        "a painted world fading to grey, a village of brightly painted houses and windmills at the edge of a colorless ancient forest",
        "Young guardians with glass lanterns glowing in their chests face shadows without color, and a small white creature watches from a well.", "aquarela"),
    "pacto-das-lanternas-acesas:1": _p(
        "a wooden bridge in a painted village of windmills releasing colored dust, a grey forest all around",
        "A shadow without color tears the paint off the planks, and a woman with a dim glass lantern on her chest raises it to hold the shadow back.", "aquarela", "sword drawn"),
    "pacto-das-lanternas-acesas:2": _p(
        "an ancient forest drained of color, grey trunks and white leaves, a single red flower on the ground",
        "Foxes made of black ink watch from the trees, and a huge crane with shifting colored feathers crosses far in the background.", "aquarela", "sword drawn"),
    "pacto-das-lanternas-acesas:3": _p(
        "a great mill of stone wheels grinding tree trunks, clouds of dust of every color in the air",
        "A construct of stone wheels and pestle arms descends to guard a closed wing, while a tired woman in gloves watches from above.", "aquarela", "sword drawn"),
    "pacto-das-lanternas-acesas:4": _p(
        "a tower of shelves full of glass jars with names, many of them empty, lit by a few remaining lanterns",
        "A woman drained of all color, a dark lantern on her chest, walks between the shelves pulling color out of the jars.", "aquarela", "sword drawn"),
    "pacto-das-lanternas-acesas:5": _p(
        "the last colorful lake in a grey forest, green water and yellow reeds, hunters with nets around the shore",
        "A wounded crane the size of a house, feathers changing color, stands on a rock in the middle of the lake.", "aquarela", "sword drawn"),
    "pacto-das-lanternas-acesas:6": _p(
        "a round cavern at the bottom of a well full of ink of every color climbing the walls in threads toward the light",
        "A small polite white creature waits on an island of paper in the middle, as the ink around it begins to rise.", "aquarela", "sword drawn"),
    "legiao-que-ninguem-conta": _p(
        "a front line of trenches made of stopped gears at the edge of a clockwork city, a bright capital with new clocks far behind",
        "Pilots without numbers on their uniforms climb down from eight-legged war machines, while bronze machines with glass boxes glowing in their chests advance.", "metronomo"),
    "legiao-que-ninguem-conta:1": _p(
        "a trench of stopped gears on a clockwork front, eight-legged war machines waiting in a row, a propaganda poster on a wall",
        "A bronze machine with scythe legs breaks through the trench, and a young captain presses his forehead against a fallen machine as if listening.", "metronomo", "sword drawn"),
    "legiao-que-ninguem-conta:2": _p(
        "a round room full of brass speaking tubes descending into the floor, in a bright clockwork capital",
        "A long thin bronze machine crawls out of a tube, while a young officer hides a locked folder under her desk.", "metronomo", "sword drawn"),
    "legiao-que-ninguem-conta:3": _p(
        "a vast foundry among gears the size of houses, furnaces glowing, a smoke duct seen from inside",
        "A tall machine with glass eyes that see in the dark guards a corridor, and a thin chained engineer with patched glasses works at a bench.", "metronomo", "sword drawn"),
    "legiao-que-ninguem-conta:4": _p(
        "a bronze dome whose walls hold hundreds of glass boxes each with a faint light inside, pilot tags arranged in rows on the floor like a cemetery",
        "A tall standing machine with a single bright glass box in its chest raises its arms in the middle of the dome.", "metronomo", "sword drawn"),
    "legiao-que-ninguem-conta:5": _p(
        "an enormous hangar inside a foundry, rails and cranes, a map table covered in calculations",
        "A two-legged iron giant the size of a tower takes its first step, a cannon on its shoulder glowing with a light that freezes the air.", "metronomo", "sword drawn"),
    "legiao-que-ninguem-conta:6": _p(
        "an office inside the gears of an invented clock tower over a bright capital full of music, a faded blank banner on the wall",
        "An old colonel in a clockwork armor never used in war winds its spring, and the air around him stops in broken pieces.", "metronomo", "sword drawn"),
    # Plano de 15/12 (segunda rodada), item 3: A Descida das Sete Cobranças, capa e atos.
    "descida-das-sete-cobrancas": _p(
        "an immense round pit in a violet inverted world, seven layers descending into darkness, rope ladders and tiny camps clinging to its walls",
        "A small band of pilgrims with lanterns stands at the rim, one of them holding up a brass compass whose needle points straight down.", "avesso"),
    "descida-das-sete-cobrancas:1": _p(
        "the stone rim of a vast violet pit, lilac mist rising from below, a pilgrims' camp with small fires along the edge",
        "A giant pale larva the size of a cart chews through the rim stone, while a gloved nun with a staff holds a lantern over the edge.", "avesso", "sword drawn"),
    "descida-das-sete-cobrancas:2": _p(
        "an upside-down forest growing from the wall of a pit, trunks coming out of rock and crowns pointing down, trees swelling like breathing chests",
        "A tall thin creature with a row of mouths along its back gathers glowing bubbles of breath, as a man with a coiled rope stares at a compass.", "avesso", "sword drawn"),
    "descida-das-sete-cobrancas:3": _p(
        "a cluster of stone houses hanging on a pit wall, rope ladders between windows, a single white lantern lit at night",
        "A figure turned inside out, face folded inward, crawls toward the houses, while a man in inside-out clothes spreads a hand-drawn map.", "avesso", "sword drawn"),
    "descida-das-sete-cobrancas:4": _p(
        "a mirrored grove deep underground, every tree growing up and an identical one growing down, lilac light coming from the ground",
        "A living tangle of roots the size of a house drags things down, and a white-haired woman with a broken compass needle on a cord looks up.", "avesso", "sword drawn"),
    "descida-das-sete-cobrancas:5": _p(
        "a wide staircase of black stone descending into darkness, on every step an object left behind, a shoe, a portrait, a braid",
        "A giant built from abandoned objects rises from the steps, facing a guardian in black stone armor who never turns her back on the dark.", "avesso", "sword drawn"),
    "descida-das-sete-cobrancas:6": _p(
        "the bottom of a bottomless pit, a breathing throat of lilac stone ringed with slowly opening teeth, countless old compasses all pointing to the center",
        "The great maw opens wide with ancient hunger, pulling the air inward, as a lone hero lifts a glowing brass compass above the abyss.", "avesso", "sword drawn"),
    # Plano de 15/12, item 5: as 14 pinturas das sagas As Fendas do Chamado e Os Herdeiros do Inverno Parado.
    "fendas-do-chamado": _p(
        "a damp hunters' guild outpost in the misty outskirts of a lantern-lit city at night, small glowing tears in the air above the rooftops",
        "Hunters wait in line before a brass scale while a clerk stamps ranks on their palms, and one stamp drips off a hand like ink.", "relento"),
    "fendas-do-chamado:1": _p(
        "the cellar of a guild outpost, barrels and a brass weighing scale, a small glowing rift torn in the stone wall",
        "A pale crawling creature squeezes out of the rift, feeding on whatever falls from the other side, lantern light shaking on the floor.", "vespera", "sword drawn"),
    "fendas-do-chamado:2": _p(
        "a narrow street of old houses where every doorway glows with a different faint light, as if each door opened somewhere else",
        "A huge lean hound made of shadow guards a knot of light in the middle of the street, and an archer with a bow taller than herself aims from a rooftop.", "vespera", "sword drawn"),
    "fendas-do-chamado:3": _p(
        "an open proving ground in wind-blown fields, a tamed rift fenced by brass stakes, examiners with ledgers watching from a wooden stand",
        "In the middle of the scene, large and clearly visible, a young duelist in a fine long coat stands in a fencing guard before a glowing tear in the air, rapier pointed at the hero, demanding a duel.", "relento", "sword drawn"),
    "fendas-do-chamado:4": _p(
        "an old grey stone quarry at the edge of a city, a deep pit with a rift glowing at its center, abandoned cranes and ropes",
        "A sentinel made of quarry stone, tall as a wall, rises over the glowing rift with cracks of light along its body.", "vespera", "sword drawn"),
    "fendas-do-chamado:5": _p(
        "an underground market in city cellars, low lanterns, stalls selling glowing shards in jars, maps and painted stamps",
        "A man with two faces, one on each side of his head, waits at the back of the market with a short sword and an open hand.", "vespera", "sword drawn"),
    "fendas-do-chamado:6": _p(
        "a vast hall of stitched stone at the bottom of a staircase that seems to go down and up at once, under the city",
        "A colossal seated giant of stitched grey flesh and stone, tall as a house, slumps against the far wall; two great wooden doors are set in its chest, one of them creaking open with light pouring out.", "vespera", "sword drawn"),
    "herdeiros-do-inverno-parado": _p(
        "a forge-school on a cold iron mountainside with every furnace dark, and beyond the valley a long-dead forge breathing snow",
        "Young heirs of master smiths in leather aprons stand around a cold anvil, while grey snow drifts out of an old furnace mouth far below.", "gume"),
    "herdeiros-do-inverno-parado:1": _p(
        "a forge-school in the mountains at dawn, all chimneys cold, frost creeping over anvils and tools in the yard",
        "A pack of wolves made of iron filings gathers out of the cold and circles the school, sparks of rust in their eyes.", "gume", "sword drawn"),
    "herdeiros-do-inverno-parado:2": _p(
        "an abandoned smiths' village at the bottom of a valley, a great stone furnace the size of a chapel, cold wind blowing out of its mouth",
        "A large crow of tin with a riveted beak perches on the furnace mouth and calls a flock of metal birds out of the grey sky.", "gume", "sword drawn"),
    "herdeiros-do-inverno-parado:3": _p(
        "a frozen copy of a smiths' village under grey snow, chimney smoke frozen in the air, bells and calendar pages stuck in the ice",
        "A statue of frost shaped like an old smith steps off its pedestal in the square, hammer raised, frost cracking from its joints.", "gume", "sword drawn"),
    "herdeiros-do-inverno-parado:4": _p(
        "a bridge of ice over a river frozen in the middle of a flood, waves standing still, a white palace on the far bank",
        "A young smith with a cracked sword stands alone in the middle of the bridge, furious, the frozen waves rising behind him.", "gume", "sword drawn"),
    "herdeiros-do-inverno-parado:5": _p(
        "a palace of molded grey snow, columns still shaped like the chimneys they once were, colder inside than out",
        "An armor made of fused grey snow, empty inside, bars the door of the great hall with a halberd of ice.", "gume", "sword drawn"),
    "herdeiros-do-inverno-parado:6": _p(
        "a throne room of snow, the only warm place in a frozen valley, ice spreading across the floor from the throne",
        "A pale regent rises from a throne of snow, her chest glowing from within like a lantern where she swallowed a living ember.", "gume", "sword drawn"),
    "missao-casa-das-criancas-de-ferro": _p(
        "a stone orphanage beside a forge town in a cold iron mountain range at dusk, an iron gate at the back of the yard",
        "Children in aprons sing around a long soup table while a giant made of hollow iron molds, voices glowing inside its chest, waits behind the iron gate.", "gume"),
    "missao-menina-que-segura-a-tempestade": _p(
        "a glassworks with tall chimneys on a high dune, a towering sandstorm wall circling the town at dusk",
        "On the rooftop a kneeling girl whose hands are turning to glass prays and the storm parts around her, while a huge stag of sand with antlers of glass rises from the dug-out dunes.", "areal"),
    "missao-homem-que-desfia-os-anos": _p(
        "a wide pale plain of carded wool grass at dawn, an abandoned wool mill with broken sails",
        "A thin, well-dressed man stands in the mill doorway surrounded by floating grey yarn balls that glow faintly, each holding a lost year.", "urdume"),
    "missao-casa-que-anda-sobre-a-tinta": _p(
        "a tall crooked family house walking on legs of dripping paint across a misty painted valley",
        "Cracks of light run up the walls, and from the open fireplace a flame of every color rises like a living heart, reaching toward a grandmother in an embroidered shawl.", "aquarela"),
    "missao-palavra-que-o-comendador-levou": _p(
        "a grand manor of bronze bell towers on a hill above a night city lit by paper lanterns, one tower exploding in the distance",
        "A masked figure with a smooth faceless bronze mask stands on a rooftop, and below a huge armor shaped like a bell awakens before a vault door.", "vespera", "sword drawn"),
    "missao-tres-que-cavam-a-cinza": _p(
        "a deep valley of ash and embers, fields of glowing ember flowers growing over old bones",
        "Three chained convicts dig in the ash while at the end of the valley a giant of burning roots tends the flowers, and a woman officer watches from a ridge.", "cinzario"),
    "missao-camaras-do-relogio-que-testa": _p(
        "a colossal underground chamber of interlocking bronze gears and shifting rooms below a clocktower district",
        "A heart of gears the size of a house hangs in the center with sharp clock hands for limbs, a calm glowing speaker grille above it, and scratched warnings on the walls.", "metronomo", "sword drawn"),
    "missao-escada-que-fura-o-teto-do-rasgo": _p(
        "an impossible staircase of stone bones climbing through the middle of a red tear in the sky",
        "At the top, a being of cracked light hangs from the ceiling of the tear like a mouth, a girl trapped inside its glow, and a small boy with a pickaxe climbs behind the hero.", "rasgo", "sword drawn"),
    "missao-pedido-que-vira-vidro": _p(
        "a palace of clock hands in a golden desert at noon, a giant hourglass turning on top of its tower, glass statues of children weeping sand on the stairs",
        "A small white creature with glass eyes sits on a ledge, and the tallest glass statue, a girl with a dark jewel in her chest, starts to move.", "areal", "sword drawn"),
    "grupo-caravana-sono-lento": _p(
        "a long caravan of twelve covered wagons on a misty night road, lanterns swaying, every passenger asleep",
        "Grey glowing threads run from the blankets of the sleepers to the last wagon, where a woman weaves by "
        "lamplight and a doorway of dreams opens onto a wheat field at sunset.", "vespera", "hand on hilt"),
    "grupo-sono-1": _p(
        "the inside of a covered wagon at night, rows of sleeping travelers under grey blankets",
        "A giant stitched together from blankets rises in the back of the wagon, its seams glowing with grey thread.",
        "vespera", "sword drawn"),
    "grupo-sono-2": _p(
        "layered dreamscapes stacked like floors: a frozen road, a village, a bedroom, and at the bottom a golden wheat field",
        "A tall veiled woman made of mourning cloth stands over the wheat field while sleepwalkers climb toward the "
        "heroes, and a small girl in a straw hat watches.", "vespera", "sword drawn"),
    "grupo-feira-virou-pedra": _p(
        "a lantern festival in an old market square at night, garlands and sweet stalls, a silent bell tower",
        "Half the crowd has frozen into white stone mid-dance, a porcelain-masked figure winds a music box on the "
        "bandstand, and one little girl still runs between the statues.", "vespera", "hand on hilt"),
    "grupo-feira-1": _p(
        "a crowded market festival street at night lit by paper lanterns, a sweets stall with grey sugar",
        "On the bandstand a figure in a porcelain mask turns the crank of a large music box with a man trapped inside.",
        "vespera", "sword drawn"),
    "grupo-feira-2": _p(
        "dark cobbled streets full of frozen stone people, fallen lanterns, a small apothecary lit at the far corner",
        "A woman in a bell-ringer's cloak rings a tiny bell and the statues start to walk, while the heroes escort a "
        "frightened girl across a lamplit bridge.", "vespera", "sword drawn"),
    "grupo-serpe-debaixo-da-prata": _p(
        "a mining village of ash-grey stone clinging to a dark mountain at night, a narrow gorge lit by three bonfires",
        "From the mine mouth above, a huge serpent of grey ash and glowing embers coils out over veins of silver while "
        "a line of wagons crosses the gorge.", "cinzario", "sword drawn"),
    "grupo-serpe-1": _p(
        "a deep mine gallery with warm silver veins glowing in the walls, oil lamps blown out, an old line scratched in the rock",
        "A tall figure made of cooled silver, shaped like a miner, blocks the tunnel while a bookkeeper in ash-stained "
        "spectacles hides a ledger behind her back.", "cinzario", "sword drawn"),
    "grupo-serpe-2": _p(
        "a narrow mountain gorge at night with three bonfires, a rope bridge and a line of fleeing wagons",
        "Below, a colossal ash serpent with ember eyes rises from a silver nest as small ember creatures crawl up the "
        "walls toward the bridge.", "cinzario", "sword drawn"),
    "grupo-viveiro-apagou-vale": _p(
        "a watercolor valley village at dusk with dark street lamps, red autumn leaves frozen in mid-air, a glass aviary with open doors",
        "Painted birds and ink lizards scatter through the lanes, and a manor glows on the hill above.", "aquarela",
        "short blade drawn"),
    "grupo-viveiro-1": _p(
        "a painter's studio full of easels and pigment jars, the lamps swallowed into darkness",
        "A peacock as big as a cart, made of dark ink, spreads its tail and drinks the light, while an apprentice "
        "with blue-stained hands watches from behind an easel.", "aquarela", "short blade drawn"),
    "grupo-viveiro-2": _p(
        "a still autumn forest where red leaves hang motionless in the air, a leaf bridge and a manor hall beyond",
        "A nobleman in a red frock coat paints a huge autumn canvas, and walking figures made of leaves step out of "
        "the woods toward the heroes.", "aquarela", "short blade drawn"),
    "grupo-seis-lentes-rasgo": _p(
        "a city of glass towers on the edge of a glowing tear in a red sky, a faint dome of light rising over it",
        "A fleet of glass ships pours out of the tear, and above them a cloaked lens-cutter holds a broken astrolabe "
        "set with five glowing lenses.", "rasgo", "sword drawn"),
    "grupo-lentes-1": _p(
        "a glass city square at night lit orange by a glowing memory forge where townsfolk line up, a tall lit lens tower",
        "A huge giant of glowing transparent glass with five bright lenses in its chest climbs the lit tower, and a "
        "councilwoman in glass gloves looks away.", "rasgo", "sword drawn"),
    "grupo-lentes-2": _p(
        "fragments of worlds floating inside a red tear of light, a broken bridge leading to a slowly turning observatory",
        "At the heart of a giant astrolabe set with six lenses, a lens-cutter turns a ring and mirror copies of "
        "himself step out of the glass.", "rasgo", "sword drawn"),
    "grupo-resgate-da-re": _p(
        "a grim hilltop citadel of judgment above a harbor town at night, torches on the walls, a bell tower",
        "A woman blacksmith in chains is led across a chain bridge toward a great iron door, and a judge with a gavel "
        "watches from a high window.", "vespera", "sword drawn"),
    "grupo-re-1": _p(
        "the dungeons beneath a citadel of judgment, cells, a sealed archive with an empty burnt shelf",
        "A giant jailer with keys instead of fingers blocks the corridor to a single lit cell.", "vespera", "sword drawn"),
    "grupo-re-2": _p(
        "a tribunal hall and a chain bridge toward a great iron door at night, a bell counting the last hour",
        "A judge in a black robe raises his gavel and bailiffs pour into the hall from every side.", "vespera",
        "sword drawn"),
    "grupo-escadaria-doze-horas": _p(
        "an impossible staircase of twelve landings hanging upside down inside a bottomless well, a giant clock hand above",
        "On each landing an ancient armored guardian waits, and at the top a lady holds the last clock hand.",
        "avesso", "shield raised"),
    "grupo-horas-1": _p(
        "the first six landings of an upside-down staircase in a dark well, a giant clock hand marking the hour",
        "An old cleaning woman sweeps the steps, leaving a dried flower on the sixth, where an ancient knight in "
        "time-frozen armor waits with his sword lowered.", "avesso", "sword lowered"),
    "grupo-horas-2": _p(
        "the last landings of an upside-down staircase near midnight, twelve bells ringing",
        "A tall lady in a gown of clock hands turns an hourglass, and echoes of armored guardians climb the stairs.",
        "avesso", "sword drawn"),
    # Fase C4, Saga 8: O Avesso da Costura.
    "avesso-da-costura": _p(
        "a ruined kingdom on the underside of a woven sky, broken bridges of thread, cities hanging upside down",
        "In the middle three shattered pieces of a great spindle glow apart, and far below a huge knot of black thread "
        "pulses like a heart.", "avesso"),
    "avesso-da-costura-1": _p(
        "a candle-lit guild hall at night, a long counter with ledgers and a brass weighing scale shaking by itself",
        "At the open door stands a silent figure made of black thread, waiting, and a clerk keeps writing in a book "
        "with a knot drawn on its cover.", "vespera", "lantern raised"),
    "avesso-da-costura-2": _p(
        "a court whose walls are made of giant folded sheets of blank parchment, bridges of thread over a dark void",
        "Before a glowing spindle fragment stands a tall figure made of folded blank paper, speaking with a borrowed voice.",
        "avesso", "sword half drawn"),
    "avesso-da-costura-3": _p(
        "a city where everything is at right angles, square trees, square clouds, rulers of light across the streets",
        "A giant built of rulers and compasses guards a spindle fragment beside a huge model of square worlds.",
        "avesso", "shield raised"),
    "avesso-da-costura-4": _p(
        "an endless banquet table crossing the horizon, gaunt guests eating without stopping",
        "At the head of the table a mouth the size of a door with needle teeth guards the third spindle fragment.",
        "avesso", "sword drawn"),
    "avesso-da-costura-5": _p(
        "a secret vault beneath a guild hall, portraits of founders, an embroidery frame as big as the room",
        "A giant brass weighing scale come alive blocks the frame, and a young clerk sits on the stairs hugging a "
        "leather book.", "vespera", "sword lowered"),
    "avesso-da-costura-6": _p(
        "the bottom of a bottomless well, a colossal knot of thread with a spindle turning inside it",
        "A towering figure of living thread with three faces rises from the knot, and every world hangs from it on a "
        "single thread.", "avesso", "sword lowered"),
}

MUNDOS = {
    "vespera": "the misty outskirts of a harbor town with a distant lighthouse, salt marsh and stone walls",
    "metronomo": "the streets beneath a giant clockwork city, catwalks between enormous turning gears",
    "aquarela": "steep painted hillside streets where the houses bleed color like wet watercolor",
    "cinzario": "the ruins of an ash-covered city, broken arches and smoldering rubble",
    "avesso": "underground galleries where the stone floor curves up into the ceiling, upside-down stairs",
}
SERVICO = {
    "praga": "In the center of the image, large and clearly visible, a swarm of dozens of vermin {bicho} pours out of "
             "the cracks toward the hero, lit by a single lantern.",
    "escolta": "In the center of the image, large and clearly visible, a hunched old porter with a huge pack on his back "
               "and a lantern walks just behind the hero along the path, eyes watching them from the dark.",
    "achado": "In the center of the image, large and clearly visible on a broken stone pedestal, an ornate golden "
              "reliquary box glows warm gold, and a tall silent spectral guardian in a hooded robe stands over it.",
    "recado": "In the center of the image, large and clearly visible, a running messenger hands the hero a folded "
              "letter closed with a red wax seal, the seal catching the only light.",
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

    from PIL import ImageOps

    im = Image.open(origem).convert("RGB")
    # O modelo às vezes pinta faixas pretas (letterbox): corta as linhas e colunas de preto puro antes do recorte.
    import numpy as np

    cinza = np.asarray(im.convert("L"), dtype=float)
    def faixa_util(medias, relativo):
        # Média de 9 linhas vizinhas: a borda de 1 px que o modelo às vezes deixa não conta como conteúdo.
        suave = np.convolve(medias, np.ones(9) / 9, mode="same")
        # Faixas horizontais escuras (letterbox) às vezes vêm em cinza-azulado, não em preto puro:
        # nas linhas, conta como faixa o que fica abaixo de 40% do brilho típico da imagem.
        limite = max(4.0, 0.4 * float(np.median(suave))) if relativo else 4.0
        boas = suave >= limite
        # Maior trecho contínuo de conteúdo.
        melhor, ini = (0, len(boas)), None
        tamanho = 0
        for i, b in enumerate(list(boas) + [False]):
            if b and ini is None:
                ini = i
            elif not b and ini is not None:
                if i - ini > tamanho:
                    tamanho, melhor = i - ini, (ini, i)
                ini = None
        return melhor
    x0, x1 = faixa_util(cinza.mean(0), False)
    y0, y1 = faixa_util(cinza.mean(1), True)
    im = im.crop((x0, y0, x1, y1))
    faixa = ImageOps.fit(im, (1536, 512), Image.LANCZOS, centering=(0.5, 0.42))
    faixa.save(PASTA / f"{destino_id}.webp", "WEBP", quality=80)
    faixa.resize((768, 256), Image.LANCZOS).save(PASTA / f"{destino_id}-768.webp", "WEBP", quality=80)


def gerar(ids: list[str]) -> None:
    from gradio_client import Client

    cliente = Client("mcp-tools/Qwen-Image", token=os.environ.get("HF_TOKEN"))
    bruto = Path("/tmp/banners-d4")
    bruto.mkdir(exist_ok=True)
    for i in ids:
        r = cliente.predict(prompt=PROMPTS[i], negative_prompt=NEG, seed=0, randomize_seed=True, aspect_ratio="16:9",
                            guidance_scale=4, num_inference_steps=16, api_name="/generate_image")
        # Chave de ato de saga é <saga>:<n>, mas o arquivo é <saga>-<n> (app/banners.py).
        arquivo = i.replace(":", "-")
        destino = bruto / f"{arquivo}.png"
        destino.write_bytes(Path(r[0]).read_bytes())
        recortar(destino, arquivo)
        print(i, "semente", r[1], flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--so-recorte"]:
        for png in sorted(Path("/tmp/banners-d4").glob("*.png")):
            recortar(png, png.stem)
        sys.exit(0)
    pedidos = sys.argv[1:] or [i for i in PROMPTS if not (PASTA / f"{i.replace(':', '-')}.webp").exists()]
    gerar(pedidos)
