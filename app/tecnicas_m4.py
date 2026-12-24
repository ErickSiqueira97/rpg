"""SRD 5.2.1, Etapa 4, Lote M4: as magias de círculo 3 como técnicas (tabela aprovada pelo Erick em 16/12).

Mesmas decisões dos Lotes M1 a M3: a magia que cabe numa Via entra na trilha dela (fonte "via"); as outras viram
pergaminho, juntando as parecidas (a primeira em ``origem_srd``, as outras em ``juntaSrd``). Ficaram de fora
phantom-steed (montaria), tongues (o jogo não tem barreira de língua) e create-food-and-water (a Despensa Limpa e a
comida da Culinária já cobrem). As regras novas que estas técnicas pedem ao motor estão em app/engine/magias_m4.py.
Chaves novas do efeito:

- área: ``zonaCondicao`` (Fumaça de Panela e Nevasca Curta: a zona pede a salvaguarda de novo a cada rodada) e
  ``paredeVento`` (Parede de Vento: o vento fica e atrapalha quem ataca de longe).
- utilidade: os estados ``pulso``, ``piscante``, ``forro``, ``esperanca``, ``circulo`` e ``nevoa``; ``servo`` e
  ``matilha`` (aliados que lutam ao seu lado); ``marcaArmada``; ``desfazerNo``; ``solDeBolso``; e o auxílio
  ``revive`` (Sopro de Volta, só na campanha em grupo).
- reação: ``engolir`` (Palavra Engolida, app/engine/reacoes.py).
"""

from __future__ import annotations

# Trilha das Vias: uma técnica de círculo 3 por Via, desbloqueada pela progressão.
TRILHA_M4 = [
    {"id": "aura_pulso_acelerado", "nome": "Pulso Acelerado", "via": "aura", "circulo": 3, "modo": "utilidade", "dano": "",
     "efeito": {"pulso": {"rodadas": 10, "ca": 2}, "descricao": "o coração dispara e o corpo responde antes"},
     "origem_srd": "spells:haste",
     "descricao": "Concentração, 10 rodadas: +2 na defesa e vantagem nas resistências de Agilidade. Quando acaba, você "
                  "perde a próxima ação."},
    {"id": "culinaria_fumaca_panela", "nome": "Fumaça de Panela", "via": "culinaria", "circulo": 3, "modo": "area",
     "dano": "", "efeito": {"alvos": 3, "salvar": "vigor", "semDano": True, "condicao": "envenenado", "rodadas": 1,
                            "zonaCondicao": {"condicoes": ["envenenado", "sem_acao"], "rodadas": 10}},
     "origem_srd": "spells:stinking-cloud",
     "descricao": "Concentração, área, até 3 alvos, 10 rodadas: no começo de cada rodada, quem está na fumaça faz Vigor "
                  "ou fica Envenenado e sem ação naquela rodada."},
    {"id": "engenho_descarga_linha", "nome": "Descarga em Linha", "via": "engenho", "circulo": 3, "modo": "area",
     "dano": "eletrico", "efeito": {"alvos": 3, "salvar": "agilidade"}, "origem_srd": "spells:lightning-bolt",
     "descricao": "Área em linha, até 3 alvos: 6d6 + bônus, dano elétrico; Agilidade reduz à metade (quem está Molhado salva "
                  "com desvantagem)."},
    {"id": "fe_guardas_lume", "nome": "Guardas do Lume", "via": "fe", "circulo": 3, "modo": "area", "dano": "radiante",
     "efeito": {"alvos": 3, "salvar": "essencia", "dados": [3, 8], "zonaFere": {"rodadas": 10}},
     "origem_srd": "spells:spirit-guardians",
     "descricao": "Concentração, 10 rodadas: espíritos de luz em volta de você; até 3 inimigos levam 3d8 + bônus, dano radiante, "
                  "agora e a cada rodada; Essência reduz à metade."},
    {"id": "folego_passo_piscante", "nome": "Passo Piscante", "via": "folego_interior", "circulo": 3, "modo": "utilidade",
     "dano": "", "efeito": {"piscante": {"rodadas": 10}, "descricao": "o corpo pisca entre aqui e um outro lugar"},
     "origem_srd": "spells:blink",
     "descricao": "10 rodadas, sem concentração: depois da sua ação, metade de chance de você sumir até a próxima; "
                  "nessa rodada nenhum ataque chega em você."},
    {"id": "grimorio_areia_relogio", "nome": "Areia no Relógio", "via": "grimorio", "circulo": 3, "modo": "area",
     "dano": "", "efeito": {"alvos": 3, "salvar": "essencia", "semDano": True, "condicao": "vagaroso", "rodadas": 10,
                            "sair": "essencia"},
     "origem_srd": "spells:slow",
     "descricao": "Concentração, área, até 3 alvos: Essência ou fica Vagaroso (-2 na defesa, desvantagem em Agilidade e "
                  "não troca de zona) até vencer Essência (no máximo 10 rodadas)."},
    {"id": "rancor_praga_rogada", "nome": "Praga Rogada", "via": "rancor", "circulo": 3, "modo": "condicao", "dano": "",
     "efeito": {"condicao": "amaldicoado", "rodadas": 10, "salvar": "essencia", "praga": {"dado": 8, "tipo": "necrotico"}},
     "origem_srd": "spells:bestow-curse",
     "descricao": "Concentração, 10 rodadas: Essência ou fica Amaldiçoado (não recebe cura) e leva +1d8 necrótico em "
                  "cada acerto seu."},
    {"id": "sangue_servo_osso", "nome": "Servo de Osso", "via": "sangue", "circulo": 3, "modo": "utilidade", "dano": "",
     "efeito": {"servo": {"tecnica": "sangue_servo_osso", "dado": 8, "tipo": "cortante"},
                "descricao": "os ossos de um inimigo caído se erguem"},
     "usos": {"limite": 1, "periodo": "missao"}, "origem_srd": "spells:animate-dead",
     "descricao": "1 vez por missão, em combate, com um inimigo já derrubado na missão: ele se ergue e luta ao seu lado "
                  "até o fim do combate, atacando 1 inimigo no fim de cada rodada (1d8 + bônus, dano cortante)."},
    {"id": "trans_mato_cerrado", "nome": "Mato Cerrado", "via": "transmutacao", "circulo": 3, "modo": "area", "dano": "",
     "efeito": {"alvos": 3, "semSalvar": True, "semDano": True, "condicao": "lento", "rodadas": 99},
     "origem_srd": "spells:plant-growth",
     "descricao": "Área, até 3 inimigos, sem resistência e sem concentração: o mato cresce e os deixa Lentos até o fim "
                  "do combate."},
]

TIPOS_MARCA = ["acido", "frio", "fogo", "eletrico", "trovao"]
TIPOS_CIRCULO = ["corruptor", "celestial", "fada", "morto_vivo", "elemental"]

# Pergaminhos de combate e de apoio.
MAGIAS_M4 = [
    # Aura
    {"id": "magia_parede_vento", "nome": "Parede de Vento", "via": "aura", "circulo": 3, "modo": "area",
     "dano": "contundente", "efeito": {"alvos": 3, "salvar": "forca", "dados": [4, 8], "paredeVento": {"rodadas": 10}},
     "origem_srd": "spells:wind-wall",
     "descricao": "Concentração, 10 rodadas: ao subir, até 3 inimigos levam 4d8 + bônus, dano contundente (Força reduz à "
                  "metade); ataques de longe contra você e os aliados na mesma frente têm desvantagem."},
    # Culinária
    {"id": "magia_colherada_roda", "nome": "Colherada da Roda", "via": "culinaria", "circulo": 3, "modo": "utilidade",
     "dano": "", "efeito": {"auxilio": "cura_roda", "dados": [2, 4], "descricao": "uma colherada para cada um da roda"},
     "origem_srd": "spells:mass-healing-word",
     "descricao": "Cura 2d4 + bônus em você e, na campanha em grupo, em até 2 aliados; vale em combate."},
    # Engenho
    {"id": "magia_marca_armada", "nome": "Marca Armada", "via": "engenho", "circulo": 3, "modo": "utilidade", "dano": "",
     "efeito": {"marcaArmada": {"dados": [5, 8], "alvos": 3, "salvar": "agilidade", "tipos": TIPOS_MARCA},
                "foraDeCombate": True, "descricao": "uma marca riscada no chão espera o primeiro inimigo"},
     "origem_srd": "spells:glyph-of-warding",
     "descricao": "Só fora de combate: a marca fica neste lugar. No primeiro combate aqui, até 3 inimigos levam 5d8 do "
                  "tipo que você disser (ácido, frio, fogo, elétrico ou trovão; sem dizer, trovão); Agilidade reduz à "
                  "metade. Uma marca por vez."},
    {"id": "magia_forro_isolante", "nome": "Forro Isolante", "via": "engenho", "circulo": 3, "modo": "utilidade", "dano": "",
     "efeito": {"forro": {"tipos": TIPOS_MARCA}, "descricao": "um forro fino que segura a energia"},
     "origem_srd": "spells:protection-from-energy",
     "descricao": "Concentração, até o fim do combate: você resiste a um tipo de dano (ácido, frio, fogo, elétrico ou "
                  "trovão; sem dizer, fogo). Na campanha em grupo pode ir para o aliado citado."},
    # Fé
    {"id": "magia_fio_esperanca", "nome": "Fio de Esperança", "via": "fe", "circulo": 3, "modo": "utilidade", "dano": "",
     "efeito": {"esperanca": {"rodadas": 10}, "descricao": "um fio de luz que não deixa ninguém desistir"},
     "origem_srd": "spells:beacon-of-hope",
     "descricao": "Concentração, 10 rodadas: vantagem nas resistências de Essência, e as curas que você recebe "
                  "saem no máximo. Vale também para os aliados na mesma frente."},
    {"id": "magia_circulo_cinza", "nome": "Círculo de Cinza", "via": "fe", "circulo": 3, "modo": "utilidade", "dano": "",
     "efeito": {"circulo": {"tipos": TIPOS_CIRCULO}, "descricao": "um círculo de cinza no chão, em volta de vocês"},
     "origem_srd": "spells:magic-circle",
     "descricao": "Até o fim do combate, contra um tipo de criatura (corruptor, celestial, fada, morto-vivo ou elemental; "
                  "sem dizer, morto-vivo): ela tem desvantagem para atacar você e os aliados na mesma frente e não deixa "
                  "ninguém Enfeitiçado nem Amedrontado."},
    {"id": "magia_sopro_volta", "nome": "Sopro de Volta", "via": "fe", "circulo": 3, "modo": "utilidade", "dano": "",
     "efeito": {"auxilio": "revive", "descricao": "um sopro que traz de volta"},
     "origem_srd": "spells:revivify",
     "descricao": "Só na campanha em grupo: um aliado que caiu a 0 PV neste combate volta com 1 PV. Não desfaz a morte "
                  "do Julgamento."},
    # Fôlego Interior
    {"id": "magia_nuvem_raios", "nome": "Nuvem de Raios", "via": "folego_interior", "circulo": 3, "modo": "area",
     "dano": "eletrico", "efeito": {"alvos": 2, "salvar": "agilidade", "dados": [3, 10], "zonaFere": {"rodadas": 10}},
     "origem_srd": "spells:call-lightning",
     "descricao": "Concentração, área, até 2 alvos: 3d10 + bônus, dano elétrico, agora e a cada rodada (10 rodadas); Agilidade "
                  "reduz à metade."},
    {"id": "magia_corpo_nevoa", "nome": "Corpo de Névoa", "via": "folego_interior", "circulo": 3, "modo": "utilidade",
     "dano": "", "efeito": {"nevoa": {"rodadas": 10}, "descricao": "o corpo vira névoa"},
     "origem_srd": "spells:gaseous-form",
     "descricao": "Concentração, 10 rodadas: resiste a contundente, cortante e perfurante e troca de zona sem ataque de "
                  "oportunidade, mas não ataca nem usa técnicas."},
    # Grimório
    {"id": "magia_nevasca_curta", "nome": "Nevasca Curta", "via": "grimorio", "circulo": 3, "modo": "area", "dano": "",
     "efeito": {"alvos": 3, "salvar": "agilidade", "semDano": True, "condicao": "caido", "rodadas": 1,
                "zonaCondicao": {"condicoes": ["caido"], "rodadas": 10}},
     "origem_srd": "spells:sleet-storm",
     "descricao": "Concentração, área, até 3 alvos, 10 rodadas: no começo de cada rodada, quem está na nevasca faz "
                  "Agilidade ou cai (Caído)."},
    {"id": "magia_desfazer_no", "nome": "Desfazer o Nó", "via": "grimorio", "circulo": 3, "modo": "utilidade", "dano": "",
     "efeito": {"desfazerNo": True, "descricao": "os fios da técnica se desfazem"},
     "origem_srd": "spells:dispel-magic", "juntaSrd": ["spells:remove-curse"],
     "descricao": "Tira de você (ou do aliado citado, na campanha em grupo) as condições que vieram de técnica e a "
                  "Amaldiçoado, solta um item maldito para poder tirá-lo e encerra o efeito de técnica que um inimigo "
                  "mantém em você."},
    # Rancor
    {"id": "magia_palavra_engolida", "nome": "Palavra Engolida", "via": "rancor", "circulo": 3, "modo": "reacao",
     "dano": "", "efeito": {"reacao": "engolir"}, "origem_srd": "spells:counterspell",
     "descricao": "Reação, contra um inimigo que usa técnicas, quando ele vai usar a ação especial: ele faz Vigor; "
                  "falhou, a ação especial não sai. O PE é gasto mesmo que ele passe."},
    {"id": "magia_espiral_prende", "nome": "Espiral que Prende", "via": "rancor", "circulo": 3, "modo": "area", "dano": "",
     "efeito": {"alvos": 3, "salvar": "essencia", "semDano": True, "condicao": "fascinado", "rodadas": 10,
                "sair": "essencia"},
     "origem_srd": "spells:hypnotic-pattern",
     "descricao": "Concentração, área, até 3 alvos: Essência ou fica Fascinado (sem ação) até levar dano ou vencer "
                  "Essência (no máximo 10 rodadas)."},
    # Sangue
    {"id": "magia_pavor_sangue", "nome": "Pavor no Sangue", "via": "sangue", "circulo": 3, "modo": "area", "dano": "",
     "efeito": {"alvos": 3, "salvar": "essencia", "semDano": True, "condicao": "amedrontado", "rodadas": 10,
                "sair": "essencia"},
     "origem_srd": "spells:fear",
     "descricao": "Concentração, área, até 3 alvos: Essência ou fica Amedrontado até vencer Essência (no máximo 10 "
                  "rodadas)."},
    # Transmutação
    {"id": "magia_matilha_chamada", "nome": "Matilha Chamada", "via": "transmutacao", "circulo": 3, "modo": "utilidade",
     "dano": "", "efeito": {"matilha": {"tecnica": "magia_matilha_chamada", "rodadas": 10, "dado": 8, "tipo": "cortante",
                                        "alvos": 2},
                            "descricao": "uma matilha de espíritos de bicho atende ao chamado"},
     "origem_srd": "spells:conjure-animals",
     "descricao": "Concentração, 10 rodadas: no fim de cada rodada a matilha ataca até 2 inimigos, 1d8 + bônus, dano cortante, "
                  "em cada um."},
    # Pergaminhos de cena: só descrição. Cada um junta magias parecidas (a primeira em `origem_srd`).
    {"id": "magia_olho_distante", "nome": "Olho Distante", "via": "*", "circulo": 3, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "um olho que vê longe"}, "origem_srd": "spells:clairvoyance",
     "descricao": "Efeito de cena: você vê e ouve um lugar da missão em que já esteve; o narrador só conta o que o mapa "
                  "da missão tem."},
    {"id": "magia_pes_agua", "nome": "Pés na Água", "via": "*", "circulo": 3, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "a água deixa de ser obstáculo"}, "origem_srd": "spells:water-breathing",
     "juntaSrd": ["spells:water-walk"],
     "descricao": "Efeito de cena: você e o grupo respiram debaixo d'água, ou andam sobre ela, até o fim da missão."},
    {"id": "magia_pedra_esconde", "nome": "Pedra que Esconde", "via": "*", "circulo": 3, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "a pedra abre espaço para você"}, "origem_srd": "spells:meld-into-stone",
     "juntaSrd": ["spells:nondetection"],
     "descricao": "Efeito de cena: você entra numa parede de pedra e fica Escondido, ou nenhuma técnica de achar acha "
                  "você até o fim da missão."},
    {"id": "magia_sol_bolso", "nome": "Sol de Bolso", "via": "*", "circulo": 3, "modo": "utilidade", "dano": "",
     "efeito": {"solDeBolso": True, "descricao": "uma luz forte como o meio-dia"}, "origem_srd": "spells:daylight",
     "descricao": "Efeito de cena: luz forte numa zona até o fim da cena; desfaz o Breu."},
]

# Magias de círculo 3 que o jogo já tinha com outro nome: só ganham o rastreio.
JA_EXISTEM_M4 = {
    "grimorio_bola_brasa": "spells:fireball",
    "magia_sede_avesso": "spells:vampiric-touch",
    "magia_eco_dos_mortos": "spells:speak-with-dead",
}

# Magias de círculo 3 que entram numa técnica que já existe (``juntaSrd``), com o pedaço que a descrição ganha.
JUNTAS_M4 = {
    "magia_ilusao": ("spells:major-image", " A imagem pode ter som, cheiro e calor."),
    "magia_pe_no_ar": ("spells:fly", " Em você, passa a alcançar quem voa."),
    "magia_abrigo_dobrado": ("spells:tiny-hut", ""),
    "magia_recado_alado": ("spells:sending", " O recado chega a alguém que você conhece, onde ele estiver."),
    "magia_conversa_bicho": ("spells:speak-with-plants", " As plantas também respondem, só com o que a cena tem."),
}
