"""Heróis prontos (Fase 2, item 25): para quem quer jogar já, sem montar ficha.

Um por Via (marcial, arcana e fé), montados com as classes e origens que já existem. O corpo da ficha é o mesmo
que a tela de criação manda para ``POST /api/personagens``: o servidor valida igual e o herói vira um personagem
normal da conta (dá para renomear e ocupa uma vaga como qualquer outro).
"""

from __future__ import annotations

HEROIS = (
    {"id": "marcial", "via": "Marcial", "classe": "Espadachim",
     "resumo": "Lâmina firme e armadura: aguenta o tranco na linha de frente.",
     "ficha": {"nome": "Bram Ventofundo", "origem": "Cadete da Muralha", "origemId": "cadete_da_muralha",
               "arquetipo": "Espadachim", "classe": "Espadachim", "corpo": "masculino",
               # Reserva curta (decisão do Erick, 23/12/2026): o Bram nasce com Via para ter PE. Nenhum
               # arquétipo associa Via ao Espadachim; Aura usa Força, o atributo da classe e o maior do Bram.
               "via": "aura",
               "conceito": "Cadete que largou a muralha para provar o próprio valor na Guilda.",
               "atributos": {"forca": 15, "agilidade": 12, "vigor": 14, "percepcao": 13, "intelecto": 8, "essencia": 10}}},
    {"id": "arcana", "via": "Arcana", "classe": "Grimorista",
     "resumo": "Grimório e fogo de tinta: resolve de longe e entende o oculto.",
     "ficha": {"nome": "Ilse Tinteiro", "origem": "Nobre Decadente", "origemId": "nobre_decadente",
               "arquetipo": "Grimorista", "classe": "Grimorista", "corpo": "feminino",
               "conceito": "Herdeira sem fortuna que trocou os salões pelos grimórios da Guilda.",
               "atributos": {"forca": 8, "agilidade": 13, "vigor": 12, "percepcao": 14, "intelecto": 15, "essencia": 10}}},
    {"id": "fe", "via": "Fé", "classe": "Devoto",
     "resumo": "Cura e proteção: mantém o grupo de pé e enfrenta o profano.",
     "ficha": {"nome": "Teodoro Lume", "origem": "Aspirante a Herói", "origemId": "aspirante_a_heroi",
               "arquetipo": "Devoto", "classe": "Devoto", "corpo": "masculino",
               "conceito": "Aprendiz de templo que jurou proteger quem não pode se proteger.",
               "atributos": {"forca": 13, "agilidade": 10, "vigor": 14, "percepcao": 12, "intelecto": 8, "essencia": 15}}},
)


def publico() -> dict:
    """Os três heróis e a missão que o "Jogar agora" abre: a abertura (o Farol). Herói recém-criado está sob o
    portão do jogador novo (app/guilda.py: liberada_no_portao), e a Prova só abre depois da primeira missão."""
    from app.missions import STARTER

    return {"herois": [dict(h) for h in HEROIS], "missao": STARTER.id}
