"""Cartão 290c (reteste do Bambu, Cinzário): o painel mostrou "dano 8" e a narração "Seu golpe acerta: Escavador de
Ácido sofre 2 de dano.". A frase é a da narração de reserva (app/memory.py), que contava os PV que o inimigo PERDEU
(só tinha 2) em vez do dano que o motor resolveu e mostrou. O número da prosa é o mesmo da linha do motor."""

from app.memory import narrativa_de_reserva


def test_golpe_que_mata_conta_o_dano_resolvido_nao_os_pv_que_restavam():
    antes = {"vida": 12, "inimigos": [{"nome": "Escavador de Ácido", "vida": 2, "vidaMax": 22}]}
    golpe = {"rolagem": {"tipo": "ataque", "resultado": "sucesso", "dano": 8},
             "mundo": {"vida": 12, "inimigos": [{"nome": "Escavador de Ácido", "vida": 0, "vidaMax": 22}]}}
    texto = narrativa_de_reserva(golpe, antes)
    assert texto.startswith("Seu golpe acerta: Escavador de Ácido sofre 8 de dano. Escavador de Ácido cai."), texto
