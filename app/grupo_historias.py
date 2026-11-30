"""Histórias exclusivas das campanhas em grupo (não aparecem nas aventuras solo nem na saga).

Mesmo formato das missões (MissionScript), escritas para 2 a 6 heróis: cada marco pede mais de
uma frente (alguém investiga, alguém negocia, alguém segura a linha), e o inimigo final cresce
com o tamanho do grupo (app/grupo.py).
"""

from __future__ import annotations

from app.missions import MissionScript

CORVO_MARINHO = MissionScript(
    id="grupo-corvo-marinho",
    kind="missao",
    title="O naufrágio do Corvo-Marinho",
    place="Praia dos Ossos, ao sul de Véspera",
    objective=(
        "Chegar ao casco do Corvo-Marinho antes da maré cheia, descobrir o que o navio trazia "
        "e decidir, juntos, o destino da carga."
    ),
    beats=(
        "O grupo chega à Praia dos Ossos ao entardecer. O Corvo-Marinho jaz tombado nas pedras, e a maré começa a subir. "
        "Saqueadores de Véspera já reviram a areia, e uma velha catadora, Dona Ilda, avisa que ninguém volta do porão depois que a água cobre a quilha.",
        "Para entrar no casco é preciso abrir caminho: uma escotilha emperrada, cordas podres e o costado inclinado. "
        "Uma ação sozinha raramente basta: o grupo divide o trabalho (forçar, segurar, vigiar os saqueadores).",
        "Dentro, o diário de bordo do capitão está preso numa cabine alagada. Ele conta que a carga foi embarcada sem registro "
        "num porto que não existe em nenhum mapa, e que a tripulação ouvia batidas vindas dos caixotes.",
        "No porão, o Caranguejo-Rei guarda os caixotes. Ele protege o ninho, não é um monstro qualquer: pode ser enfrentado, "
        "atraído para fora com comida ou com barulho, ou contornado enquanto parte do grupo o distrai.",
        "Superado o Caranguejo-Rei, os caixotes revelam a carga: frascos de água salgada que brilham por dentro e um selo de lacre igual ao do diário. "
        "Os saqueadores chegam à beira do casco e exigem a parte deles.",
        "O desfecho é uma decisão de grupo: entregar a carga à guarda de Véspera, dividir com os saqueadores, devolvê-la ao mar ou levá-la escondida. "
        "Cada escolha tem consequência na história; o grupo pode discordar e a cena mostra isso.",
    ),
    span="cerca de 10 rodadas",
    recommended_level=1,
    final_enemy=("caranguejo_rei", "Caranguejo-Rei do Corvo-Marinho", 12, 13),
    completion_markers=("diario_encontrado", "caranguejo_superado", "destino_da_carga"),
    markers=(
        ("diarioEncontrado", "Diário de bordo encontrado", "narrativo"),
        ("caranguejoSuperado", "Caranguejo-Rei superado", "inimigo"),
        ("destinoCarga", "Destino da carga decidido", "final"),
    ),
    ambiente=(("luz", "entardecer, porão escuro"), ("ruido", "ondas batendo no casco")),
    abertura="Descreva a chegada do grupo à Praia dos Ossos, apresentando cada herói pelo nome e a maré começando a subir.",
)

HISTORIAS = {h.id: h for h in (CORVO_MARINHO,)}


def historia_por_id(historia_id: str) -> MissionScript | None:
    return HISTORIAS.get(str(historia_id or ""))


def historias_publicas() -> list[dict]:
    return [
        {"id": h.id, "titulo": h.title, "lugar": h.place, "objetivo": h.objective, "duracao": h.span,
         "nivel": h.recommended_level, "marcos": [rotulo for _chave, rotulo, _tipo in h.markers]}
        for h in HISTORIAS.values()
    ]
