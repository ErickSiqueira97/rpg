"""Técnicas individuais, aprendizado híbrido e deck (F3).

Cada técnica é um modelo que o motor resolve de verdade (`_technique` em resolve.py):
- modo "ataque": rolagem de ataque contra a CA; dano = `dados_de_dano` (truque 2d6 crescendo no 5, 11 e 17; círculo c: (c + 2 + c // 2)d6) + mod.
- modo "cura": (círculo + 1)d6 + mod em si.
- modo "vigor": PV temporários = 2d4 + 4 no círculo 1, +5 por círculo acima (Vida Falsa do SRD 5.2);
  PV temporários não somam: fica o maior.
O que muda entre técnicas é o que o motor aplica: círculo/custo, modo e tipo de dano
(que conta contra resistências e vulnerabilidades). Nome sozinho não é efeito.

Fluxo de aprendizado (híbrido):
- fonte "via": desbloqueada pela progressão (Via da ficha + círculo permitido pelo nível).
- fonte "pergaminho": só se aprende na Árvore. O pergaminho da Loja é de uso único na missão e não ensina
  (app/engine/pergaminhos.py). Quem aprendeu por pergaminho antes de 22/12/2026 mantém a técnica.
- Preparada = está no deck. Só técnica aprendida entra no deck, sem repetir, até o limite.
"""

from __future__ import annotations

import json

import re
import unicodedata

from app.engine.math import modifier

# (id, nome, via ("" = energia sem Via), círculo, modo, tipo de dano, fonte)
_TABELA = [
    # Fôlego Interior (Agilidade): selos de elemento.
    ("folego_lamina_vento", "Lâmina de Vento", "folego_interior", 0, "ataque", "cortante", "via"),
    ("folego_selo_fogo", "Selo do Fogo", "folego_interior", 1, "ataque", "fogo", "via"),
    ("folego_respiracao_calma", "Respiração Calma", "folego_interior", 1, "cura", "", "via"),
    ("folego_dragao_trovao", "Dragão do Trovão", "folego_interior", 1, "ataque", "trovao", "pergaminho"),
    # Aura (Força): o corpo como arma.
    ("aura_punho", "Punho de Aura", "aura", 0, "ataque", "energia", "via"),
    ("aura_impacto", "Impacto Concentrado", "aura", 1, "ataque", "contundente", "via"),
    ("aura_pele_ferro", "Pele de Ferro", "aura", 1, "vigor", "", "via"),
    ("aura_onda", "Estrondo de Aura", "aura", 1, "ataque", "trovao", "pergaminho"),
    # Grimório (Intelecto): afinidades elementais.
    ("grimorio_centelha", "Centelha", "grimorio", 0, "ataque", "fogo", "via"),
    ("grimorio_raio_gelo", "Raio de Gelo", "grimorio", 1, "ataque", "frio", "via"),
    ("grimorio_vida_falsa", "Vida Falsa", "grimorio", 1, "vigor", "", "via"),
    ("grimorio_relampago", "Relâmpago Acorrentado", "grimorio", 2, "ataque", "eletrico", "pergaminho"),
    # Transmutação (Intelecto): troca equivalente.
    ("trans_respingo_acido", "Respingo Ácido", "transmutacao", 0, "ataque", "acido", "via"),
    ("trans_lanca_pedra", "Lança de Pedra", "transmutacao", 1, "ataque", "perfurante", "via"),
    ("trans_remendo", "Remendo de Carne", "transmutacao", 1, "cura", "", "via"),
    ("trans_corrosao", "Corrosão Profunda", "transmutacao", 2, "ataque", "acido", "pergaminho"),
    # Rancor (Essência): maldições.
    ("rancor_toque", "Toque do Rancor", "rancor", 0, "ataque", "necrotico", "via"),
    ("rancor_grito", "Grito de Mágoa", "rancor", 1, "ataque", "psiquico", "via"),
    ("rancor_casca", "Casca de Ressentimento", "rancor", 1, "vigor", "", "via"),
    ("rancor_maldicao", "Maldição Antiga", "rancor", 2, "ataque", "necrotico", "pergaminho"),
    # Fé (Percepção): luz, cura e proteção.
    ("fe_chama_sagrada", "Chama Sagrada", "fe", 0, "ataque", "radiante", "via"),
    ("fe_lanca_luz", "Lança de Luz", "fe", 1, "ataque", "radiante", "via"),
    ("fe_maos_curam", "Mãos que Curam", "fe", 1, "cura", "", "via"),
    ("fe_juizo", "Juízo Trovejante", "fe", 2, "ataque", "trovao", "pergaminho"),
    # Engenho (Intelecto): gadgets.
    ("engenho_disparo", "Disparo de Engenho", "engenho", 0, "ataque", "perfurante", "via"),
    ("engenho_granada", "Granada de Pólvora", "engenho", 1, "ataque", "fogo", "via"),
    ("engenho_placa", "Placa de Reforço", "engenho", 1, "vigor", "", "via"),
    ("engenho_bobina", "Bobina Elétrica", "engenho", 2, "ataque", "eletrico", "pergaminho"),
    # Sangue (Vigor): fúria e formas.
    ("sangue_garra", "Garra Rubra", "sangue", 0, "ataque", "cortante", "via"),
    ("sangue_dreno", "Dreno Vital", "sangue", 1, "ataque", "necrotico", "via"),
    ("sangue_regeneracao", "Regeneração", "sangue", 1, "cura", "", "via"),
    ("sangue_frenesi", "Frenesi Escarlate", "sangue", 1, "ataque", "perfurante", "pergaminho"),
    # Culinária de Batalha (Percepção): porções que dão poder.
    ("culinaria_tempero", "Tempero Ardente", "culinaria", 0, "ataque", "fogo", "via"),
    ("culinaria_caldo", "Caldo Restaurador", "culinaria", 1, "cura", "", "via"),
    ("culinaria_prato_forte", "Prato Reforçado", "culinaria", 1, "vigor", "", "via"),
    ("culinaria_wok", "Chama do Wok", "culinaria", 1, "ataque", "fogo", "pergaminho"),
    # Energia sem Via (classes com reserva própria e sem Via escolhida).
    ("energia_golpe", "Golpe de Energia", "", 0, "ataque", "energia", "via"),
    ("energia_explosao", "Explosão de Energia", "", 1, "ataque", "energia", "via"),
]

MODOS = {
    "ataque": "Ataque", "cura": "Cura", "vigor": "PV temporários",
    # Etapa 0 do plano de poderes (o motor resolve; o conteúdo entra nas Etapas 1 a 3):
    "condicao": "Condição",   # alvo faz salvaguarda; falhou, recebe a condição
    "area": "Área",           # até N alvos, salvaguarda para metade do dano
    "reacao": "Reação",       # dispara sozinha num evento (uma por rodada)
    "utilidade": "Utilidade",  # efeito fora de combate, sem rolagem de ataque
}
# Campos extras de cada técnica (opcionais; ver validar_tecnica):
# - efeito: {"condicao", "rodadas", "salvar", "sair"} (condicao); {"alvos", "salvar", "condicao", "rodadas"} (area);
#           {"reacao": id de app/engine/reacoes.py} (reacao); {"descricao"} (utilidade)
# - usos: {"limite": int, "periodo": "rodada" | "missao" | "descanso_longo" | "dia"}

TECNICAS = {
    tid: {"id": tid, "nome": nome, "via": via, "circulo": circulo, "modo": modo, "dano": dano, "fonte": fonte}
    for tid, nome, via, circulo, modo, dano, fonte in _TABELA
}

# Etapa 2 do plano de poderes: as 15 magias (nomes aprovados em docs/poderes.md). Ids descrevem a função.
# via "*" = qualquer Via (pergaminho geral). "atributo" troca o atributo da Via no cálculo.
MAGIAS = [
    {"id": "magia_area_fogo", "nome": "Chuva de Brasa", "via": "grimorio", "circulo": 2, "modo": "area", "dano": "fogo",
     "efeito": {"alvos": 3, "salvar": "agilidade", "nota": "cordas e velas ao redor pegam fogo"},
     "descricao": "Até 3 alvos, 5d6 + bônus, dano de fogo; resistência de Agilidade para metade. Queima cordas e velas."},
    {"id": "magia_barreira", "nome": "Escudo de Tinta", "via": "grimorio", "circulo": 1, "modo": "reacao", "dano": "",
     "efeito": {"reacao": "barreira"},
     "descricao": "+5 na defesa contra um ataque que ia acertar (2 PE)."},
    {"id": "magia_cura_basica", "nome": "Ponto Firme", "via": "fe", "circulo": 1, "modo": "cura", "dano": "", "atributo": "essencia",
     "descricao": "Cura 2d6 + Essência. Não pega em quem está Amaldiçoado."},
    {"id": "magia_teleporte_curto", "nome": "Passo do Rasgo", "via": "folego_interior", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"zona": True, "condicaoPropria": "desorientado", "rodadas": 2, "descricao": "você atravessa uma fenda e troca de zona sem provocar ataque"},
     "descricao": "Troca de zona sem ataque de oportunidade; Desorientado na rodada seguinte."},
    {"id": "magia_parar_tempo", "nome": "Ponteiro Parado", "via": "grimorio", "circulo": 2, "modo": "condicao", "dano": "",
     "efeito": {"condicao": "sem_acao", "rodadas": 1, "salvar": "intelecto"}, "usos": {"limite": 1, "periodo": "missao"},
     "descricao": "O alvo rola resistência de Intelecto; falhou, perde a próxima ação. Uma vez por missão."},
    {"id": "magia_ilusao", "nome": "Aquarela Falsa", "via": "grimorio", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"ilusao": True, "descricao": "uma imagem pintada no ar"},
     "descricao": "Cria uma imagem; quem vê testa Percepção para não acreditar. Serve para vencer sem lutar."},
    {"id": "magia_ordem_mental", "nome": "Voz de Bronze", "via": "rancor", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"ordem": True, "descricao": "uma ordem curta, com som de sino"},
     "descricao": "Uma ordem curta a alguém; resiste com Essência. Nunca serve para fazê-lo se ferir."},
    {"id": "magia_eco_dos_mortos", "nome": "Pergunta ao Eco", "via": "rancor", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"eco": True, "descricao": "três perguntas a um morto que o mundo lembra; ele só responde o que viu"},
     "descricao": "Três perguntas a um morto registrado na memória do mundo; as respostas só trazem o que ele viu."},
    {"id": "magia_raio_linha", "nome": "Faísca de Limiar", "via": "grimorio", "circulo": 1, "modo": "area", "dano": "eletrico",
     "efeito": {"alvos": 2, "salvar": "agilidade", "nota": "linha"},
     "descricao": "Linha: até 2 alvos, 3d6 + bônus, dano elétrico; resistência de Agilidade para metade (Molhado salva com desvantagem)."},
    {"id": "magia_prender", "nome": "Grilhão de Geada", "via": "grimorio", "circulo": 1, "modo": "condicao", "dano": "frio",
     "efeito": {"condicao": "impedido", "rodadas": 3, "salvar": "forca", "sair": "forca"},
     "descricao": "O alvo rola resistência de Força; falhou, fica Impedido até vencer Força (no máximo 3 rodadas)."},
    {"id": "magia_invisibilidade", "nome": "Manto da Penumbra", "via": "folego_interior", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"condicaoPropria": "escondido", "rodadas": 10, "luzFraca": True, "descricao": "a penumbra cobre você"},
     "descricao": "Escondido até atacar ou falar (até 10 rodadas). Só em luz fraca."},
    {"id": "magia_adivinhacao", "nome": "Folhear o Amanhã", "via": "*", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"adivinhacao": True, "descricao": "uma pergunta de sim ou não sobre o futuro próximo"},
     "descricao": "Uma pergunta de sim ou não sobre o futuro próximo. O Mestre decide se a resposta vem clara."},
    {"id": "magia_metamorfose", "nome": "Pele Emprestada", "via": "sangue", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"forma": True, "rodadas": 10, "descricao": "você vira um animal comum"},
     "descricao": "Vira um animal comum por 10 rodadas: sem técnicas, com vantagem em Percepção."},
    {"id": "magia_selamento", "nome": "Lacre do Avesso", "via": "rancor", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"lacre": True, "salvar": "essencia", "descricao": "um lacre do Avesso fecha o que você tocou"},
     "descricao": "Sela uma porta, um objeto ou uma criatura abaixo de 25% da vida (resistência de Essência)."},
    {"id": "magia_gravidade", "nome": "Peso do Poço", "via": "aura", "circulo": 1, "modo": "condicao", "dano": "contundente",
     "efeito": {"condicao": "caido", "rodadas": 1, "salvar": "forca", "dano": 2},
     "descricao": "O alvo rola resistência de Força; falhou, cai e leva 2d6 contundente (mais perto de parede ou queda)."},
]
# Referências Fase 3 (Fase C7): seis magias novas que usam as condições do SRD 5.2 (cego, atordoado,
# incapacitado, envenenado, enfeitiçado) e o dreno de vida. Também vêm em pergaminho e vendem na loja.
MAGIAS_C7 = [
    {"id": "magia_clarao", "nome": "Clarão do Lume", "via": "fe", "circulo": 1, "modo": "condicao", "dano": "radiante",
     "efeito": {"condicao": "cego", "rodadas": 2, "salvar": "vigor", "sair": "vigor"},
     "descricao": "O alvo rola resistência de Vigor; falhou, fica Cego até vencer Vigor (no máximo 2 rodadas): "
                  "ataca com desvantagem e quem o ataca tem vantagem."},
    {"id": "magia_badalada", "nome": "Badalada", "via": "aura", "circulo": 2, "modo": "condicao", "dano": "trovao",
     "efeito": {"condicao": "atordoado", "rodadas": 1, "salvar": "vigor", "dano": 2}, "usos": {"limite": 1, "periodo": "missao"},
     "descricao": "Um sino bate dentro do alvo: resistência de Vigor; falhou, leva 2d6 de trovão e fica Atordoado "
                  "(perde a próxima ação e quem o ataca tem vantagem). Uma vez por missão."},
    {"id": "magia_cancao_ninar", "nome": "Canção de Ninar", "via": "grimorio", "circulo": 2, "modo": "area", "dano": "",
     "efeito": {"alvos": 3, "salvar": "essencia", "semDano": True, "condicao": "incapacitado", "rodadas": 1},
     "descricao": "Até 3 alvos rolam resistência de Essência; quem falha fica Incapacitado e perde a próxima ação. Sem dano."},
    {"id": "magia_sopro_peste", "nome": "Sopro de Peste", "via": "sangue", "circulo": 1, "modo": "condicao", "dano": "veneno",
     "efeito": {"condicao": "envenenado", "rodadas": 3, "salvar": "vigor", "sair": "vigor", "dano": 1},
     "descricao": "O alvo rola resistência de Vigor; falhou, leva 1d6 de veneno e fica Envenenado até vencer Vigor "
                  "(no máximo 3 rodadas): desvantagem em ataques e testes."},
    {"id": "magia_voz_doce", "nome": "Voz Doce", "via": "rancor", "circulo": 1, "modo": "condicao", "dano": "",
     "efeito": {"condicao": "enfeiticado", "rodadas": 3, "salvar": "essencia", "sair": "essencia"},
     "descricao": "O alvo rola resistência de Essência; falhou, fica Enfeitiçado: não ataca você até vencer Essência "
                  "(no máximo 3 rodadas). O encanto quebra se você o ferir."},
    {"id": "magia_sede_avesso", "nome": "Sede do Avesso", "via": "sangue", "circulo": 2, "modo": "ataque", "dano": "necrotico",
     "efeito": {"dreno": True},
     "descricao": "Ataque de 3d6 + bônus, dano necrótico; você recupera metade do dano causado (nada, se estiver Amaldiçoado)."},
]
MAGIAS.extend(MAGIAS_C7)
for _magia in MAGIAS:
    TECNICAS[_magia["id"]] = {"fonte": "pergaminho", **_magia}
_IDS_MAGIAS = {m["id"] for m in MAGIAS}

# Plano de progressão (fases C e B): círculos 3, 4 e 5, o teto do jogo (PLENA_CIRCLE). Uma técnica por círculo
# em cada Via, todas desbloqueadas pela progressão (fonte "via"): Via plena abre o 3 no nível 5, o 4 no 7 e o
# 5 no 9; meia, no 9, 13 e 17. Dano, cura e PV temporários seguem as fórmulas por círculo do motor.
CIRCULOS_ALTOS = [
    # Fôlego Interior (Agilidade)
    {"id": "folego_selo_tempestade", "nome": "Selo da Tempestade", "via": "folego_interior", "circulo": 3, "modo": "area",
     "dano": "trovao", "efeito": {"alvos": 3, "salvar": "agilidade"},
     "descricao": "Até 3 alvos, 6d6 + bônus, dano de trovão; resistência de Agilidade para metade."},
    {"id": "folego_lamina_vendaval", "nome": "Lâmina do Vendaval", "via": "folego_interior", "circulo": 4, "modo": "ataque",
     "dano": "cortante", "descricao": "Ataque de 8d6 + bônus, dano cortante."},
    {"id": "folego_selo_sol", "nome": "Selo do Sol Nascente", "via": "folego_interior", "circulo": 5, "modo": "area",
     "dano": "fogo", "efeito": {"alvos": 4, "salvar": "agilidade"},
     "descricao": "Até 4 alvos, 9d6 + bônus, dano de fogo; resistência de Agilidade para metade."},
    # Aura (Força)
    {"id": "aura_punho_partemuros", "nome": "Punho Partemuros", "via": "aura", "circulo": 3, "modo": "ataque",
     "dano": "contundente", "descricao": "Ataque de 6d6 + bônus, dano contundente."},
    {"id": "aura_couraca", "nome": "Couraça de Aura", "via": "aura", "circulo": 4, "modo": "vigor", "dano": "",
     "descricao": "2d4 + 19 PV temporários."},
    {"id": "aura_onda_sismica", "nome": "Onda Sísmica", "via": "aura", "circulo": 5, "modo": "area",
     "dano": "trovao", "efeito": {"alvos": 4, "salvar": "forca", "condicao": "caido", "rodadas": 1},
     "descricao": "Até 4 alvos, 9d6 + bônus, dano de trovão, e caem; resistência de Força para metade e ficar de pé."},
    # Grimório (Intelecto)
    {"id": "grimorio_bola_brasa", "nome": "Bola de Brasa", "via": "grimorio", "circulo": 3, "modo": "area",
     "dano": "fogo", "efeito": {"alvos": 3, "salvar": "agilidade"},
     "descricao": "Até 3 alvos, 6d6 + bônus, dano de fogo; resistência de Agilidade para metade."},
    {"id": "grimorio_muralha_gelo", "nome": "Muralha de Gelo", "via": "grimorio", "circulo": 4, "modo": "condicao",
     "dano": "frio", "efeito": {"condicao": "impedido", "rodadas": 3, "salvar": "forca", "sair": "forca"},
     "descricao": "O alvo rola resistência de Força; falhou, fica Impedido no gelo até vencer Força (no máximo 3 rodadas)."},
    {"id": "grimorio_cadeia_relampagos", "nome": "Cadeia de Relâmpagos", "via": "grimorio", "circulo": 5, "modo": "area",
     "dano": "eletrico", "efeito": {"alvos": 4, "salvar": "agilidade"},
     "descricao": "Até 4 alvos, 9d6 + bônus, dano elétrico; resistência de Agilidade para metade."},
    # Transmutação (Intelecto)
    {"id": "trans_pele_pedra", "nome": "Pele de Pedra", "via": "transmutacao", "circulo": 3, "modo": "vigor", "dano": "",
     "descricao": "2d4 + 14 PV temporários."},
    {"id": "trans_chao_engole", "nome": "Chão que Engole", "via": "transmutacao", "circulo": 4, "modo": "condicao",
     "dano": "contundente", "efeito": {"condicao": "impedido", "rodadas": 3, "salvar": "agilidade", "sair": "forca"},
     "descricao": "O chão se abre sob o alvo: resistência de Agilidade; falhou, fica Impedido até vencer Força (no máximo 3 rodadas)."},
    {"id": "trans_dissolucao", "nome": "Dissolução", "via": "transmutacao", "circulo": 5, "modo": "ataque",
     "dano": "acido", "descricao": "Ataque de 9d6 + bônus, dano de ácido."},
    # Rancor (Essência)
    {"id": "rancor_peso_culpa", "nome": "Peso da Culpa", "via": "rancor", "circulo": 3, "modo": "condicao",
     "dano": "psiquico", "efeito": {"condicao": "amedrontado", "rodadas": 3, "salvar": "essencia", "sair": "essencia"},
     "descricao": "O alvo rola resistência de Essência; falhou, fica Amedrontado até vencer Essência (no máximo 3 rodadas)."},
    {"id": "rancor_coro_lamentos", "nome": "Coro de Lamentos", "via": "rancor", "circulo": 4, "modo": "area",
     "dano": "psiquico", "efeito": {"alvos": 3, "salvar": "essencia"},
     "descricao": "Até 3 alvos, 8d6 + bônus, dano psíquico; resistência de Essência para metade."},
    {"id": "rancor_sentenca", "nome": "Sentença do Rancor", "via": "rancor", "circulo": 5, "modo": "ataque",
     "dano": "necrotico", "descricao": "Ataque de 9d6 + bônus, dano necrótico."},
    # Fé (Percepção)
    {"id": "fe_bencao_restauradora", "nome": "Bênção Restauradora", "via": "fe", "circulo": 3, "modo": "cura", "dano": "",
     "descricao": "Cura 4d6 + bônus."},
    {"id": "fe_coluna_luz", "nome": "Coluna de Luz", "via": "fe", "circulo": 4, "modo": "area",
     "dano": "radiante", "efeito": {"alvos": 3, "salvar": "vigor"},
     "descricao": "Até 3 alvos, 8d6 + bônus, dano radiante; resistência de Vigor para metade."},
    {"id": "fe_milagre", "nome": "Milagre da Soleira", "via": "fe", "circulo": 5, "modo": "cura", "dano": "",
     "descricao": "Cura 6d6 + bônus."},
    # Engenho (Intelecto)
    {"id": "engenho_torreta", "nome": "Torreta Portátil", "via": "engenho", "circulo": 3, "modo": "ataque",
     "dano": "perfurante", "descricao": "Ataque de 6d6 + bônus, dano perfurante."},
    {"id": "engenho_escudo_bobinas", "nome": "Escudo de Bobinas", "via": "engenho", "circulo": 4, "modo": "vigor", "dano": "",
     "descricao": "2d4 + 19 PV temporários."},
    {"id": "engenho_bombarda", "nome": "Bombarda", "via": "engenho", "circulo": 5, "modo": "area",
     "dano": "fogo", "efeito": {"alvos": 4, "salvar": "agilidade"},
     "descricao": "Até 4 alvos, 9d6 + bônus, dano de fogo; resistência de Agilidade para metade."},
    # Sangue (Vigor)
    {"id": "sangue_sede_rubra", "nome": "Sede Rubra", "via": "sangue", "circulo": 3, "modo": "ataque",
     "dano": "necrotico", "descricao": "Ataque de 6d6 + bônus, dano necrótico."},
    {"id": "sangue_coracao_incansavel", "nome": "Coração Incansável", "via": "sangue", "circulo": 4, "modo": "cura", "dano": "",
     "descricao": "Cura 5d6 + bônus."},
    {"id": "sangue_furia_escarlate", "nome": "Fúria Escarlate", "via": "sangue", "circulo": 5, "modo": "ataque",
     "dano": "cortante", "descricao": "Ataque de 9d6 + bônus, dano cortante."},
    # Culinária de Batalha (Percepção)
    {"id": "culinaria_banquete", "nome": "Banquete Restaurador", "via": "culinaria", "circulo": 3, "modo": "cura", "dano": "",
     "descricao": "Cura 4d6 + bônus."},
    {"id": "culinaria_pimenta_dragao", "nome": "Pimenta-Dragão", "via": "culinaria", "circulo": 4, "modo": "area",
     "dano": "fogo", "efeito": {"alvos": 3, "salvar": "vigor"},
     "descricao": "Até 3 alvos, 8d6 + bônus, dano de fogo; resistência de Vigor para metade."},
    {"id": "culinaria_prato_mestre", "nome": "Prato do Mestre", "via": "culinaria", "circulo": 5, "modo": "vigor", "dano": "",
     "descricao": "2d4 + 24 PV temporários."},
    # Energia sem Via
    {"id": "energia_rajada", "nome": "Rajada de Energia", "via": "", "circulo": 3, "modo": "ataque",
     "dano": "energia", "descricao": "Ataque de 6d6 + bônus, dano de energia."},
    {"id": "energia_barreira", "nome": "Barreira de Energia", "via": "", "circulo": 4, "modo": "vigor", "dano": "",
     "descricao": "2d4 + 19 PV temporários."},
    {"id": "energia_torrente", "nome": "Torrente de Energia", "via": "", "circulo": 5, "modo": "area",
     "dano": "energia", "efeito": {"alvos": 4, "salvar": "agilidade"},
     "descricao": "Até 4 alvos, 9d6 + bônus, dano de energia; resistência de Agilidade para metade."},
]
for _alta in CIRCULOS_ALTOS:
    TECNICAS[_alta["id"]] = {"fonte": "via", **_alta}

# Fase 4 do balanceamento: técnicas de ataque nos círculos que faltavam a Rancor, Transmutação e Fé
# (sem elas, o herói dessas Vias batia de arma nos níveis 5 a 8 e perdia feio para a Fúria).
CIRCULOS_FASE4 = [
    {"id": "trans_estilhaco_cristal", "nome": "Estilhaço de Cristal", "via": "transmutacao", "circulo": 3, "modo": "ataque",
     "dano": "perfurante", "descricao": "Ataque de 6d6 + bônus, dano perfurante: a pedra vira cristal e dispara."},
    {"id": "rancor_mao_ressentimento", "nome": "Mão do Ressentimento", "via": "rancor", "circulo": 3, "modo": "ataque",
     "dano": "necrotico", "descricao": "Ataque de 6d6 + bônus, dano necrótico: uma mão de sombra aperta o alvo."},
    {"id": "fe_lanca_aurora", "nome": "Lança da Aurora", "via": "fe", "circulo": 3, "modo": "ataque",
     "dano": "radiante", "descricao": "Ataque de 6d6 + bônus, dano radiante."},
    {"id": "fe_sol_julgador", "nome": "Sol Julgador", "via": "fe", "circulo": 5, "modo": "ataque",
     "dano": "radiante", "descricao": "Ataque de 9d6 + bônus, dano radiante."},
]
for _nova in CIRCULOS_FASE4:
    TECNICAS[_nova["id"]] = {"fonte": "via", **_nova}

# SRD 5.2.1, Etapa 4, Lote M1: os 27 truques do SRD (docs/srd52-comparacao.md, seção das magias). Decisões do
# Erick (16/12): uma técnica nova por Via em cada círculo da trilha; o resto vira pergaminho; magia só de cena
# vira pergaminho de utilidade, juntando as parecidas. `origem_srd` rastreia o SRD; o motor não lê data/srd52/.
# - aoAcertar: {"condicao", "rodadas"} aplica a condição no alvo atingido; {"remove": [...]} tira condições dele.
# - auxilio: "dado_teste" (+1d4 no próximo teste de perícia), "amparo" (+1d4 na próxima salvaguarda) ou
#   "estabilizar" (aliado caído fica estável). Na campanha em grupo vai para o aliado citado (app/grupo_comum.py).
# - armaDaVia: a arma corpo a corpo usa o atributo da Via e o dado vira d8 por N rodadas (Madeira Firme).
# - golpeCerto: o próximo ataque com arma usa o atributo da Via.
TRILHA_M1 = [
    {"id": "folego_selo_brasa", "nome": "Selo da Brasa", "via": "folego_interior", "circulo": 0, "modo": "ataque",
     "dano": "fogo", "origem_srd": "spells:produce-flame",
     "descricao": "Ataque de 2d6 + bônus, dano de fogo; fica mais forte nos níveis 5, 11 e 17. A brasa acende na palma e voa."},
    {"id": "aura_estalo", "nome": "Estalo de Aura", "via": "aura", "circulo": 0, "modo": "ataque",
     "dano": "trovao", "origem_srd": "spells:sorcerous-burst",
     "descricao": "Ataque de 2d6 + bônus, dano de trovão; fica mais forte nos níveis 5, 11 e 17. A aura estala no alvo."},
    {"id": "grimorio_sopro_geada", "nome": "Sopro de Geada", "via": "grimorio", "circulo": 0, "modo": "ataque",
     "dano": "frio", "efeito": {"aoAcertar": {"condicao": "lento", "rodadas": 1}}, "origem_srd": "spells:ray-of-frost",
     "descricao": "Ataque de 2d6 + bônus, dano de frio; fica mais forte nos níveis 5, 11 e 17. Acertou, o alvo fica Lento por 1 rodada."},
    {"id": "rancor_escarnio", "nome": "Escárnio", "via": "rancor", "circulo": 0, "modo": "ataque",
     "dano": "psiquico", "efeito": {"aoAcertar": {"condicao": "enfraquecido", "rodadas": 1}},
     "origem_srd": "spells:vicious-mockery",
     "descricao": "Ataque de 2d6 + bônus, dano psíquico; fica mais forte nos níveis 5, 11 e 17. Acertou, o alvo fica Enfraquecido "
                  "(desvantagem no próximo ataque)."},
    {"id": "fe_palavra_rumo", "nome": "Palavra de Rumo", "via": "fe", "circulo": 0, "modo": "utilidade", "dano": "",
     "efeito": {"auxilio": "dado_teste", "dado": 4, "descricao": "uma palavra que aponta o caminho"},
     "origem_srd": "spells:guidance",
     "descricao": "Você ou um aliado ganha 1d4 para somar num teste de perícia que falhar (\"somo o dado de bônus\")."},
    {"id": "engenho_toque_bobina", "nome": "Toque de Bobina", "via": "engenho", "circulo": 0, "modo": "ataque",
     "dano": "eletrico", "efeito": {"aoAcertar": {"condicao": "lento", "rodadas": 1}},
     "origem_srd": "spells:shocking-grasp",
     "descricao": "Ataque de 2d6 + bônus, dano elétrico; fica mais forte nos níveis 5, 11 e 17. Acertou, o alvo fica Lento por 1 rodada."},
    {"id": "sangue_cuspe_peconha", "nome": "Cuspe de Peçonha", "via": "sangue", "circulo": 0, "modo": "ataque",
     "dano": "veneno", "origem_srd": "spells:poison-spray",
     "descricao": "Ataque de 2d6 + bônus, dano de veneno; fica mais forte nos níveis 5, 11 e 17."},
    {"id": "trans_madeira_firme", "nome": "Madeira Firme", "via": "transmutacao", "circulo": 0, "modo": "utilidade",
     "dano": "", "efeito": {"armaDaVia": True, "rodadas": 10, "dado": 8, "descricao": "a arma endurece como cerne de lei"},
     "origem_srd": "spells:shillelagh",
     "descricao": "Por 10 rodadas, a arma corpo a corpo usa o atributo da Via no ataque e no dano, e o dado vira d8."},
]
for _truque in TRILHA_M1:
    TECNICAS[_truque["id"]] = {"fonte": "via", **_truque}

MAGIAS_M1 = [
    {"id": "magia_fagulha_vigilia", "nome": "Fagulha da Vigília", "via": "fe", "circulo": 0, "modo": "ataque",
     "dano": "radiante", "efeito": {"aoAcertar": {"remove": ["invisivel", "escondido"]}}, "origem_srd": "spells:starry-wisp",
     "descricao": "Ataque de 2d6 + bônus, dano radiante; fica mais forte nos níveis 5, 11 e 17. Acertou, o alvo deixa de estar Invisível ou Escondido."},
    {"id": "magia_golpe_certo", "nome": "Golpe Certo", "via": "*", "circulo": 0, "modo": "utilidade", "dano": "",
     "efeito": {"golpeCerto": True, "descricao": "você enxerga a brecha antes do golpe"}, "origem_srd": "spells:true-strike",
     "descricao": "O próximo ataque com arma usa o atributo da sua Via no ataque e no dano."},
    {"id": "magia_amparo", "nome": "Amparo", "via": "fe", "circulo": 0, "modo": "utilidade", "dano": "",
     "efeito": {"auxilio": "amparo", "dado": 4, "descricao": "um sinal de proteção traçado no ar"},
     "origem_srd": "spells:resistance",
     "descricao": "Você ou um aliado soma 1d4 na próxima resistência."},
    {"id": "magia_gole_caldo", "nome": "Gole de Caldo", "via": "culinaria", "circulo": 0, "modo": "utilidade", "dano": "",
     "efeito": {"auxilio": "estabilizar", "descricao": "um gole de caldo quente na boca de quem caiu"},
     "origem_srd": "spells:spare-the-dying",
     "descricao": "Um aliado caído a 0 PV fica estável. Só na campanha em grupo."},
    # Pergaminhos de cena: só descrição, para a cena e o narrador. Cada um junta truques parecidos do SRD
    # (o primeiro vai em `origem_srd`; os outros, em `juntaSrd`, conferidos em tests/test_srd52_magias_m1.py).
    {"id": "magia_luzes_sinais", "nome": "Luzes e Sinais", "via": "*", "circulo": 0, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "uma luz na ponta dos dedos, luzinhas que flutuam, um sinal que todos notam ou um recado sussurrado"},
     "origem_srd": "spells:light", "juntaSrd": ["spells:dancing-lights", "spells:thaumaturgy", "spells:message"],
     "descricao": "Efeito de cena: acende uma luz, faz luzinhas dançarem, um sinal teatral (voz forte, chama que treme, "
                  "porta que bate) ou manda um recado sussurrado a quem você vê."},
    {"id": "magia_maos_oficio", "nome": "Mãos de Ofício", "via": "*", "circulo": 0, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "uma mão que não é sua mexe, conserta ou arruma algo pequeno"},
     "origem_srd": "spells:mage-hand", "juntaSrd": ["spells:mending", "spells:prestidigitation"],
     "descricao": "Efeito de cena: uma mão fantasma pega algo leve, conserta um rasgo ou uma quebra pequena, limpa, "
                  "aquece ou dá cheiro a um objeto."},
    {"id": "magia_sopro_mato", "nome": "Sopro do Mato", "via": "*", "circulo": 0, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "o mato, o vento ou a chama respondem a um gesto pequeno"},
     "origem_srd": "spells:druidcraft", "juntaSrd": ["spells:elementalism"],
     "descricao": "Efeito de cena: prevê o tempo do dia, faz uma flor abrir, uma brisa soprar, uma chama pequena acender "
                  "ou apagar, ou um punhado de terra se mexer."},
]
for _magia in MAGIAS_M1:
    TECNICAS[_magia["id"]] = {"fonte": "pergaminho", **_magia}
_IDS_MAGIAS |= {m["id"] for m in MAGIAS_M1}

# Truques do SRD que o jogo já tinha com outro nome: só ganham o rastreio.
JA_EXISTEM_M1 = {
    "grimorio_centelha": "spells:fire-bolt",
    "fe_chama_sagrada": "spells:sacred-flame",
    "trans_respingo_acido": "spells:acid-splash",
    "rancor_toque": "spells:chill-touch",
    "energia_golpe": "spells:eldritch-blast",
    "magia_ilusao": "spells:minor-illusion",
}
for _tid, _origem in JA_EXISTEM_M1.items():
    TECNICAS[_tid]["origem_srd"] = _origem

# SRD 5.2.1, Etapa 4, Lote M2: as 56 magias de círculo 1 (tabela aprovada pelo Erick em 16/12). Mesmas decisões
# do Lote M1. Chaves novas do efeito (app/engine/magias_srd.py):
# - dados: [quantidade, lados] no lugar dos d6 do círculo; fixo: soma fixa no lugar do atributo; nuncaErra: o ataque
#   acerta sempre (Dardos de Tinta); tipoEscolhido: o herói diz o tipo do dano (Esfera Furta-Cor).
# - bencao, marca, halo, coragem, companheiro, casaca, tregua: estados do herói (alguns com concentração).
# - proximoGolpe: o próximo acerto com arma ganha dados, tipo, condição e dano por rodada (arde).
# - tambem: condições a mais no modo condição (Gás do Riso).
# - auxilio "bencao", "cura" e "cura_frente": vão para aliados na campanha em grupo.
TRILHA_M2 = [
    {"id": "aura_onda_choque", "nome": "Onda de Aura", "via": "aura", "circulo": 1, "modo": "area", "dano": "trovao",
     "efeito": {"alvos": 2, "salvar": "vigor", "dados": [2, 8], "nota": "quem não resiste é jogado para longe"},
     "origem_srd": "spells:thunderwave",
     "descricao": "Área, até 2 alvos: 2d8 + bônus, dano de trovão; resistência de Vigor reduz à metade."},
    {"id": "culinaria_bagas_partilha", "nome": "Bagas da Partilha", "via": "culinaria", "circulo": 1, "modo": "utilidade",
     "dano": "", "efeito": {"auxilio": "cura_frente", "dados": [1, 4], "descricao": "bagas que alimentam e fecham feridas"},
     "origem_srd": "spells:goodberry",
     "descricao": "Cura 1d4 em você e, na campanha em grupo, em cada aliado na mesma frente."},
    {"id": "engenho_graxa", "nome": "Graxa de Oficina", "via": "engenho", "circulo": 1, "modo": "area", "dano": "",
     "efeito": {"alvos": 2, "salvar": "agilidade", "semDano": True, "condicao": "caido", "rodadas": 1},
     "origem_srd": "spells:grease",
     "descricao": "Área, até 2 alvos, sem dano: resistência de Agilidade ou fica Caído por 1 rodada."},
    {"id": "fe_bencao_lume", "nome": "Bênção do Lume", "via": "fe", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"bencao": {"dado": 4, "rodadas": 10, "aliados": 2}, "descricao": "o lume pousa nos ombros"},
     "origem_srd": "spells:bless",
     "descricao": "Concentração, 10 rodadas: +1d4 nos ataques e nas resistências. Na campanha em grupo, também em "
                  "até 2 aliados que você citar."},
    {"id": "folego_selo_golpe", "nome": "Selo no Golpe", "via": "folego_interior", "circulo": 1, "modo": "utilidade",
     "dano": "", "efeito": {"proximoGolpe": {"dados": [1, 6], "tipo": "fogo", "arde": {"dado": 6, "tipo": "fogo", "salvar": "vigor"}},
                            "descricao": "um selo de fogo se fecha na arma"},
     "origem_srd": "spells:searing-smite",
     "descricao": "O próximo acerto com arma soma 1d6 de fogo, e o alvo arde 1d6 por rodada até vencer Vigor."},
    {"id": "grimorio_dardos_tinta", "nome": "Dardos de Tinta", "via": "grimorio", "circulo": 1, "modo": "ataque",
     "dano": "energia", "efeito": {"nuncaErra": True, "dados": [3, 4], "fixo": 3},
     "origem_srd": "spells:magic-missile",
     "descricao": "Três dardos de 1d4 + 1 de energia que nunca erram."},
    {"id": "rancor_mau_olhado", "nome": "Mau-Olhado", "via": "rancor", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"marca": {"dado": 6, "tipo": "necrotico", "rodadas": 10}, "descricao": "um olhar torto que gruda no alvo"},
     "origem_srd": "spells:hex", "juntaSrd": ["spells:hunters-mark"],
     "descricao": "Concentração, 10 rodadas: o inimigo marcado (o citado, ou o primeiro) leva +1d6 necrótico a cada "
                  "acerto seu."},
    {"id": "sangue_raio_nausea", "nome": "Raio de Náusea", "via": "sangue", "circulo": 1, "modo": "ataque", "dano": "veneno",
     "efeito": {"dados": [2, 8], "aoAcertar": {"condicao": "envenenado", "rodadas": 1}},
     "origem_srd": "spells:ray-of-sickness",
     "descricao": "Ataque de 2d8 + bônus, dano de veneno; acertou, o alvo fica Envenenado por 1 rodada."},
    {"id": "trans_raizes_presas", "nome": "Raízes Presas", "via": "transmutacao", "circulo": 1, "modo": "area", "dano": "",
     "efeito": {"alvos": 2, "salvar": "forca", "semDano": True, "condicao": "contido", "rodadas": 3, "sair": "forca"},
     "origem_srd": "spells:entangle",
     "descricao": "Concentração, área, até 2 alvos, sem dano: Força ou fica Contido até vencer Força (no máximo 3 rodadas)."},
]
for _tecnica_m2 in TRILHA_M2:
    TECNICAS[_tecnica_m2["id"]] = {"fonte": "via", **_tecnica_m2}

_TIPOS_FURTA_COR = ["fogo", "frio", "acido", "eletrico", "veneno", "trovao"]
MAGIAS_M2 = [
    {"id": "magia_esfera_furta_cor", "nome": "Esfera Furta-Cor", "via": "grimorio", "circulo": 1, "modo": "ataque",
     "dano": "fogo", "efeito": {"dados": [3, 8], "tipoEscolhido": _TIPOS_FURTA_COR}, "origem_srd": "spells:chromatic-orb",
     "descricao": "Ataque de 3d8 + bônus; diga o tipo (fogo, frio, ácido, elétrico, veneno ou trovão). Sem dizer, é fogo."},
    {"id": "magia_casaca_tinta", "nome": "Casaca de Tinta", "via": "grimorio", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"casaca": True, "descricao": "uma casaca de tinta seca sobre a roupa"}, "origem_srd": "spells:mage-armor",
     "descricao": "Sem armadura vestida, a defesa vira 13 + Agilidade (se for melhor) até o descanso longo."},
    {"id": "magia_bicho_companheiro", "nome": "Bicho Companheiro", "via": "grimorio", "circulo": 1, "modo": "utilidade",
     "dano": "", "efeito": {"companheiro": {"rodadas": 3, "dado": 4}, "descricao": "um bichinho atende ao chamado"},
     "usos": {"limite": 1, "periodo": "missao"}, "origem_srd": "spells:find-familiar",
     "descricao": "Chama um bichinho aliado por 3 rodadas, 1 vez por missão. Ele não ataca: dá +1d4 nos seus ataques e, "
                  "a cada rodada, aponta o inimigo escondido."},
    {"id": "magia_sussurro_torto", "nome": "Sussurro Torto", "via": "rancor", "circulo": 1, "modo": "area",
     "dano": "psiquico", "efeito": {"alvos": 1, "salvar": "essencia", "dados": [3, 6], "condicao": "amedrontado", "rodadas": 1},
     "origem_srd": "spells:dissonant-whispers",
     "descricao": "Um alvo: 3d6 + bônus, dano psíquico; Essência reduz à metade, e quem falha fica Amedrontado por 1 rodada."},
    {"id": "magia_peso_ombro", "nome": "Peso no Ombro", "via": "rancor", "circulo": 1, "modo": "area", "dano": "",
     "efeito": {"alvos": 3, "salvar": "essencia", "semDano": True, "condicao": "agourado", "rodadas": 10},
     "origem_srd": "spells:bane",
     "descricao": "Concentração, até 3 inimigos: Essência ou tira 1d4 dos ataques e das resistências por 10 rodadas."},
    {"id": "magia_revide_rancor", "nome": "Revide do Rancor", "via": "rancor", "circulo": 1, "modo": "reacao", "dano": "fogo",
     "efeito": {"reacao": "revide"}, "origem_srd": "spells:hellish-rebuke",
     "descricao": "Reação quando um golpe te fere: 2d10 de fogo em quem bateu; Agilidade reduz à metade (2 PE)."},
    {"id": "magia_palavra_ergue", "nome": "Palavra que Ergue", "via": "fe", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"auxilio": "cura", "dados": [2, 4], "descricao": "uma palavra que levanta"},
     "origem_srd": "spells:healing-word",
     "descricao": "Cura 2d4 + bônus. Na campanha em grupo, cura o aliado citado na mesma frente, mesmo caído a 0 PV."},
    {"id": "magia_halo_guarda", "nome": "Halo de Guarda", "via": "fe", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"halo": {"ca": 2, "rodadas": 10}, "descricao": "um halo claro gira à sua volta"},
     "origem_srd": "spells:shield-of-faith",
     "descricao": "Concentração, +2 na defesa por 10 rodadas."},
    {"id": "magia_tregua", "nome": "Trégua", "via": "fe", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"tregua": True, "descricao": "um sinal de paz que pesa em quem quer bater"},
     "origem_srd": "spells:sanctuary", "juntaSrd": ["spells:protection-from-evil-and-good"],
     "descricao": "Até você atacar, quem te ataca rola resistência de Essência; se falhar, perde o golpe."},
    {"id": "magia_golpe_consagrado", "nome": "Golpe Consagrado", "via": "fe", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"proximoGolpe": {"dados": [2, 8], "tipo": "radiante", "contra": ["morto_vivo", "corruptor"]},
                "descricao": "a arma brilha com luz consagrada"},
     "origem_srd": "spells:divine-smite", "juntaSrd": ["spells:divine-favor"],
     "descricao": "O próximo acerto com arma soma 2d8 radiante (3d8 contra mortos-vivos e corruptores)."},
    {"id": "magia_coragem_acesa", "nome": "Coragem Acesa", "via": "aura", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"coragem": {"rodadas": 10}, "descricao": "a aura acende a coragem"}, "origem_srd": "spells:heroism",
     "descricao": "Concentração, 10 rodadas: não fica Amedrontado e, a cada rodada, ganha PV temporários iguais ao bônus."},
    {"id": "magia_gas_riso", "nome": "Gás do Riso", "via": "engenho", "circulo": 1, "modo": "condicao", "dano": "",
     "efeito": {"condicao": "incapacitado", "tambem": ["caido"], "rodadas": 3, "salvar": "essencia", "sair": "essencia"},
     "origem_srd": "spells:hideous-laughter",
     "descricao": "Resistência de Essência; falhou, cai de rir: perde a próxima ação e fica Caído até vencer Essência "
                  "(no máximo 3 rodadas)."},
    {"id": "magia_golpe_espinho", "nome": "Golpe de Espinho", "via": "transmutacao", "circulo": 1, "modo": "utilidade",
     "dano": "", "efeito": {"proximoGolpe": {"tipo": "perfurante", "condicao": "contido", "salvar": "forca",
                                             "arde": {"dado": 6, "tipo": "perfurante", "preso": "contido"}},
                            "descricao": "espinhos brotam da arma"},
     "origem_srd": "spells:ensnaring-strike",
     "descricao": "O próximo acerto com arma prende o alvo: Força ou fica Contido e leva 1d6 perfurante por rodada até se "
                  "soltar (Força)."},
    {"id": "magia_po_vaga_lume", "nome": "Pó de Vaga-lume", "via": "transmutacao", "circulo": 1, "modo": "area", "dano": "",
     "efeito": {"alvos": 3, "salvar": "agilidade", "semDano": True, "condicao": "iluminado", "rodadas": 10},
     "origem_srd": "spells:faerie-fire",
     "descricao": "Área, até 3 alvos: Agilidade ou brilha por 10 rodadas (quem o ataca tem vantagem, e ele não fica "
                  "Invisível nem Escondido)."},
    {"id": "magia_leque_fogo", "nome": "Leque de Fogo", "via": "folego_interior", "circulo": 1, "modo": "area", "dano": "fogo",
     "efeito": {"alvos": 2, "salvar": "agilidade", "dados": [3, 6]}, "origem_srd": "spells:burning-hands",
     "descricao": "Área, até 2 alvos: 3d6 + bônus, dano de fogo; Agilidade reduz à metade."},
    {"id": "magia_folego_nevoa", "nome": "Fôlego de Névoa", "via": "folego_interior", "circulo": 1, "modo": "utilidade",
     "dano": "", "efeito": {"condicaoPropria": "escondido", "rodadas": 3, "descricao": "uma névoa sai do seu fôlego"},
     "origem_srd": "spells:fog-cloud",
     "descricao": "Uma névoa cobre você: fica Escondido por 3 rodadas."},
    # Pergaminhos de cena: só descrição. Cada um junta magias parecidas (a primeira em `origem_srd`).
    {"id": "magia_ler_oculto", "nome": "Ler o Oculto", "via": "*", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "você sente o que a cena esconde"}, "origem_srd": "spells:detect-magic",
     "juntaSrd": ["spells:detect-evil-and-good", "spells:detect-poison-and-disease", "spells:identify"],
     "descricao": "Efeito de cena: sente o que a cena tem de mágico, de profano ou de envenenado, ou entende o que um "
                  "item faz."},
    {"id": "magia_veu_tinta", "nome": "Véu de Tinta", "via": "*", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "a tinta cobre o que você quiser"}, "origem_srd": "spells:silent-image",
     "juntaSrd": ["spells:disguise-self", "spells:illusory-script"],
     "descricao": "Efeito de cena: uma imagem maior que a Aquarela Falsa, outro rosto para você, ou um texto que só quem "
                  "você escolhe lê."},
    {"id": "magia_criado_ninguem", "nome": "Criado de Ninguém", "via": "*", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "uma força sem dono trabalha para você"}, "origem_srd": "spells:unseen-servant",
     "juntaSrd": ["spells:floating-disk", "spells:alarm"],
     "descricao": "Efeito de cena: uma força que carrega, arruma e serve, um disco que leva peso, ou um aviso se alguém "
                  "passar por ali."},
    {"id": "magia_despensa_limpa", "nome": "Despensa Limpa", "via": "*", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "água limpa e comida boa"}, "origem_srd": "spells:create-or-destroy-water",
     "juntaSrd": ["spells:purify-food-and-drink"],
     "descricao": "Efeito de cena: faz ou some com água e deixa comida e bebida boas para consumo."},
    {"id": "magia_pernas_lebre", "nome": "Pernas de Lebre", "via": "*", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "as pernas ficam leves"}, "origem_srd": "spells:longstrider",
     "juntaSrd": ["spells:jump", "spells:feather-fall", "spells:expeditious-retreat"],
     "descricao": "Efeito de cena: andar mais, saltar longe, cair devagar ou disparar numa fuga."},
    {"id": "magia_conversa_bicho", "nome": "Conversa de Bicho", "via": "*", "circulo": 1, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "o bicho entende você"}, "origem_srd": "spells:speak-with-animals",
     "juntaSrd": ["spells:animal-friendship"],
     "descricao": "Efeito de cena: fala com um animal comum ou o acalma para que não ataque."},
]
for _magia in MAGIAS_M2:
    TECNICAS[_magia["id"]] = {"fonte": "pergaminho", **_magia}
_IDS_MAGIAS |= {m["id"] for m in MAGIAS_M2}

# Magias de círculo 1 que o jogo já tinha com outro nome: só ganham o rastreio (Lança de Luz ganha o efeito do SRD).
JA_EXISTEM_M2 = {
    "fe_maos_curam": "spells:cure-wounds",
    "grimorio_vida_falsa": "spells:false-life",
    "magia_barreira": "spells:shield",
    "magia_ordem_mental": "spells:command",
    "magia_voz_doce": "spells:charm-person",
    "magia_clarao": "spells:color-spray",
    "magia_cancao_ninar": "spells:sleep",
    "fe_lanca_luz": "spells:guiding-bolt",
    "sangue_dreno": "spells:inflict-wounds",
    "grimorio_raio_gelo": "spells:ice-knife",
}
for _tid, _origem in JA_EXISTEM_M2.items():
    TECNICAS[_tid]["origem_srd"] = _origem
TECNICAS["fe_lanca_luz"]["efeito"] = {"aoAcertar": {"condicao": "iluminado", "rodadas": 1}}
TECNICAS["fe_lanca_luz"]["descricao"] = ("Ataque radiante; acertou, o alvo brilha por 1 rodada e o próximo ataque contra "
                                          "ele tem vantagem.")

# SRD 5.2.1, Etapa 4, Lote M3: as magias de círculo 2 (tabela aprovada pelo Erick em 16/12), em app/tecnicas_m3.py.
from app.tecnicas_m3 import DESCRICAO_CORROSAO, EFEITO_CORROSAO, JA_EXISTEM_M3, MAGIAS_M3, TRILHA_M3  # noqa: E402

for _tecnica_m3 in TRILHA_M3:
    TECNICAS[_tecnica_m3["id"]] = {"fonte": "via", **_tecnica_m3}
for _magia in MAGIAS_M3:
    TECNICAS[_magia["id"]] = {"fonte": "pergaminho", **_magia}
_IDS_MAGIAS |= {m["id"] for m in MAGIAS_M3}
for _tid, _origem in JA_EXISTEM_M3.items():
    TECNICAS[_tid]["origem_srd"] = _origem
TECNICAS["trans_corrosao"]["efeito"] = dict(EFEITO_CORROSAO)
TECNICAS["trans_corrosao"]["descricao"] = DESCRICAO_CORROSAO

# SRD 5.2.1, Etapa 4, Lote M4: as magias de círculo 3 (tabela aprovada pelo Erick em 16/12), em app/tecnicas_m4.py.
from app.tecnicas_m4 import JA_EXISTEM_M4, JUNTAS_M4, MAGIAS_M4, TRILHA_M4  # noqa: E402

for _tecnica_m4 in TRILHA_M4:
    TECNICAS[_tecnica_m4["id"]] = {"fonte": "via", **_tecnica_m4}
for _magia in MAGIAS_M4:
    TECNICAS[_magia["id"]] = {"fonte": "pergaminho", **_magia}
_IDS_MAGIAS |= {m["id"] for m in MAGIAS_M4}
for _tid, _origem in JA_EXISTEM_M4.items():
    TECNICAS[_tid]["origem_srd"] = _origem
for _tid, (_origem, _mais) in JUNTAS_M4.items():
    TECNICAS[_tid]["juntaSrd"] = [*(TECNICAS[_tid].get("juntaSrd") or []), _origem]
    TECNICAS[_tid]["descricao"] = TECNICAS[_tid]["descricao"] + _mais


def validar_tecnica(tecnica: dict) -> list[str]:
    from app.engine.condicoes import CONDICOES
    from app.engine.math import ATTR_NAMES
    from app.engine.usos import PERIODOS

    erros = []
    tid = tecnica.get("id", "?")
    modo = tecnica.get("modo")
    efeito = tecnica.get("efeito") or {}
    if modo not in MODOS:
        erros.append(f"{tid}: modo inválido")
    if modo == "condicao":
        if efeito.get("condicao") not in CONDICOES:
            erros.append(f"{tid}: condição inválida")
        if efeito.get("salvar") not in ATTR_NAMES:
            erros.append(f"{tid}: salvaguarda inválida")
    if modo == "area" and efeito.get("salvar", "agilidade") not in ATTR_NAMES:
        erros.append(f"{tid}: salvaguarda inválida")
    if modo == "utilidade" and efeito.get("condicaoPropria") and efeito["condicaoPropria"] not in CONDICOES:
        erros.append(f"{tid}: condição própria inválida")
    if modo == "area" and efeito.get("condicao") and efeito["condicao"] not in CONDICOES:
        erros.append(f"{tid}: condição inválida")
    if modo == "reacao":
        from app.engine.reacoes import REACOES

        if efeito.get("reacao") not in REACOES:
            erros.append(f"{tid}: reação desconhecida")
    usos = tecnica.get("usos")
    if usos and (usos.get("periodo") not in PERIODOS or int(usos.get("limite") or 0) < 1):
        erros.append(f"{tid}: usos inválidos")
    erros.extend(_erros_dos_truques(tid, efeito))
    return erros


AUXILIOS = ("dado_teste", "amparo", "estabilizar", "cura", "cura_frente",
            # Lote M3: Caldo de Ânimo, Roda de Cura, Chá de Alívio e Ânimo Sereno.
            "animo", "cura_roda", "alivio", "sereno",
            # Lote M4: Sopro de Volta.
            "revive")


def _erros_dos_truques(tid: str, efeito: dict) -> list[str]:
    """As chaves que o Lote M1 (os truques do SRD 5.2.1) trouxe: condição ao acertar e auxílio a um aliado."""
    from app.engine.condicoes import CONDICOES

    acerto = efeito.get("aoAcertar") or {}
    nomes = [acerto["condicao"]] if acerto.get("condicao") else []
    nomes += list(acerto.get("remove") or [])
    # Lote M3: as condições da forma contra um inimigo, a escolhida pelo herói e a que o dano por rodada traz.
    nomes += [str((efeito.get("contraInimigo") or {}).get("condicao") or "")] if efeito.get("contraInimigo") else []
    nomes += list((efeito.get("condicaoEscolhida") or {}).keys())
    nomes += [str(arde["condicao"]) for arde in (acerto.get("arde"), efeito.get("arde")) if arde and arde.get("condicao")]
    erros = [f"{tid}: condição inválida ao acertar ({c})" for c in nomes if c not in CONDICOES]
    if efeito.get("auxilio") and efeito["auxilio"] not in AUXILIOS:
        erros.append(f"{tid}: auxílio desconhecido")
    return erros


def _fold(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(texto).casefold()) if not unicodedata.combining(c))


# Tiers de círculo por reserva (Árvore A1 PR5; Decisão 1 da Missão 7 do Astra, aprovada pelo Erick):
# o nível em que cada círculo abre, por reserva. Plena e pacto dividem a escada; a meia abre os mesmos
# círculos 6–8 níveis depois; marcial e sem reserva param no 1º círculo. A elegibilidade
# (`circulo_maximo`) e a execução (`circulo_cobrado`) leem ESTA tabela — uma decisão só, nos dois
# lugares (antes a escada vivia espalhada: PLENA_CIRCLE/MEIA_CIRCLE no motor, os ramos marcial e
# "nenhuma" escritos à mão aqui, e a cobrança tratando "nenhuma" como teto 5).
TIERS_CIRCULO = {
    "plena": {0: 1, 1: 1, 2: 3, 3: 5, 4: 7, 5: 9},
    "pacto": {0: 1, 1: 1, 2: 3, 3: 5, 4: 7, 5: 9},
    "meia": {0: 1, 1: 1, 2: 5, 3: 9, 4: 13, 5: 17},
    "marcial": {0: 1, 1: 1},
    "nenhuma": {0: 1, 1: 1},
}


def nivel_do_tier(reserva: str, circulo: int) -> int | None:
    """O nível em que o círculo abre para a reserva, pela tabela (None = essa reserva nunca alcança).

    É a leitura crua da tabela; a resposta para uma ficha concreta (que considera a Via) é
    `nivel_do_circulo`."""
    return TIERS_CIRCULO.get(str(reserva or "nenhuma"), {}).get(int(circulo))


def tier_da_ficha(sheet: dict) -> int:
    """O círculo mais alto que a ficha alcança (o tier dela), pela tabela explícita por reserva.

    Marcial para no 1º para sempre: a execução dele cobra 1 PE por técnica, então aprender acima
    disso seria poder que o motor cobra diferente do que a carta diz. Sem reserva, idem quando a
    ficha tem Via; sem Via, 0 (a ficha não usa técnicas). Reserva desconhecida cai na régua de
    sem reserva, como o `circulo_maximo` de antes fazia."""
    reserva = str((sheet or {}).get("reserva") or "nenhuma")
    if reserva not in TIERS_CIRCULO:
        reserva = "nenhuma"
    if reserva == "nenhuma" and not (sheet or {}).get("viaId"):
        return 0
    nivel = int((sheet or {}).get("nivel") or 1)
    return max(c for c, abre in TIERS_CIRCULO[reserva].items() if nivel >= abre)


def circulo_maximo(sheet: dict) -> int:
    """Mesmo teto de círculo que o motor usa em `_technique`: o tier da ficha."""
    return tier_da_ficha(sheet)


def atributo_sem_via(sheet: dict, attributes: dict | None = None) -> str:
    """Atributo das técnicas de quem não tem Via (técnicas de Energia). Como no SRD, conjurar usa um
    atributo mental: o da classe, quando ele é mental (Desperto e Ídolo: Essência); senão, o maior entre
    Percepção, Intelecto e Essência (empate: nessa ordem)."""
    from app.engine.sheet import CLASSES

    mentais = ("percepcao", "intelecto", "essencia")
    da_classe = str(CLASSES.get(str(sheet.get("classeId") or ""), {}).get("atributo") or "")
    if da_classe in mentais:
        return da_classe
    attrs = attributes or {}
    return max(mentais, key=lambda nome: (int(attrs.get(nome, 10)), -mentais.index(nome)))


def via_da_ficha(sheet: dict) -> str | None:
    """Via usada para técnicas: a da ficha; '' = energia sem Via; None = a ficha não usa técnicas."""
    if sheet.get("traco") == "nulo":
        return None
    via = str(sheet.get("viaId") or "")
    if via:
        return via
    return "" if str(sheet.get("reserva") or "nenhuma") != "nenhuma" else None


def requisito_para_aprender(tecnica: dict, sheet: dict) -> str:
    via = via_da_ficha(sheet)
    if via is None:
        return "A ficha não usa técnicas (sem Via nem reserva de energia, ou traço Nulo)."
    if tecnica["via"] not in {via, "*"} and tecnica["id"] not in _concedidas(sheet):
        return "Técnica de outra Via."
    if tecnica["circulo"] > circulo_maximo(sheet):
        return f"Exige círculo {tecnica['circulo']}: ainda não alcançado no nível atual."
    return ""


def _concedidas(sheet: dict) -> list[str]:
    """Técnicas dadas por recompensa, instrutor, subclasse ou kit do arquétipo (valem fora da Via)."""
    from app.poderes_mundo import poderes_da_ficha

    return _ids_validos(poderes_da_ficha(sheet)["tecnica"])


def _ids_validos(valores) -> list[str]:
    vistos, saida = set(), []
    for valor in valores or []:
        tid = valor.get("id") if isinstance(valor, dict) else valor
        if isinstance(tid, str) and tid in TECNICAS and tid not in vistos:
            vistos.add(tid)
            saida.append(tid)
    return saida


def aprendidas(sheet: dict, settings: object | None = None) -> list[str]:
    """O que o herói sabe usar: o ponto único de verdade do motor, do narrador, do deck e do Ranking de Poder.

    Flag da Árvore desligada (só pela válvula `FEATURE_ARVORE=0`): `aprendidas_legado()`, o jogo de antes.
    Ligada (o padrão desde a virada, PR6): `arvore.utilizaveis()` (nós acesos utilizáveis e não suspensos +
    concedidas; a ficha ainda sem Árvore cai no mesmo `aprendidas_legado()`).
    `settings` é opcional: sem ele, `arvore_ligada` lê `FEATURE_ARVORE`, a mesma variável do `load_settings`."""
    from app.arvore import arvore_ligada, utilizaveis

    if arvore_ligada(settings):
        return utilizaveis(sheet)
    return aprendidas_legado(sheet)


def aprendidas_legado(sheet: dict) -> list[str]:
    """O único caminho legado (antes da Árvore): desbloqueadas pela progressão + aprendidas no mundo (que ainda
    cumprem os requisitos) + concedidas. Não chama a Árvore, então `arvore.utilizaveis` pode usá-lo sem recursão."""
    via = via_da_ficha(sheet)
    if via is None:
        return []
    auto = [t["id"] for t in TECNICAS.values() if t["fonte"] == "via" and t["via"] == via and not requisito_para_aprender(t, sheet)]
    mundo = [tid for tid in _ids_validos(sheet.get("tecnicasAprendidas")) if not requisito_para_aprender(TECNICAS[tid], sheet)]
    # Concedidas (kit do arquétipo, recompensa de história): valem fora da Via, respeitando o círculo.
    dadas = [tid for tid in _concedidas(sheet) if not requisito_para_aprender(TECNICAS[tid], sheet)]
    return auto + [tid for tid in [*mundo, *dadas] if tid not in auto]


def limite_deck(sheet: dict, attributes: dict) -> int:
    """Provisório até o balanceamento: bônus de proficiência + modificador do atributo da Via (mín. 2),
    no espírito das magias preparadas do SRD. Cresce com o nível e com o atributo."""
    from app.catalog import VIAS
    from app.engine.sheet import proficiency_bonus

    via = next((v for v in VIAS if v["id"] == sheet.get("viaId")), None)
    atributo = via["atributo"] if via else atributo_sem_via(sheet, attributes)
    return max(2, proficiency_bonus(sheet) + modifier(int((attributes or {}).get(atributo, 10))))


def circulo_cobrado(circulo: int, sheet: dict) -> int:
    """O círculo que o motor cobra: o da técnica, limitado pelo tier da ficha — a mesma tabela que a
    elegibilidade consulta (antes, ficha sem reserva era cobrada como se alcançasse o círculo 5)."""
    return min(int(circulo), tier_da_ficha(sheet))


# Área ofensiva paga +1 PE (Árvore A1 PR5; Decisão 6 da Missão 7 do Astra, aprovada pelo Erick):
# acertar vários inimigos de uma vez custa um ponto a mais de fôlego.
SOBRETAXA_AREA = 1


def area_ofensiva(tecnica: dict) -> bool:
    """Área que causa dano: modo área com tipo de dano. Área sem dano (condição, ex.: Canção de
    Ninar) fica fora da sobretaxa, como a decisão manda."""
    return str((tecnica or {}).get("modo") or "") == "area" and bool((tecnica or {}).get("dano"))


def custo_da_tecnica(tecnica: dict, sheet: dict) -> int:
    """Fase 1d ("custo de PE do painel"): uma conta só para o painel, a carta e a cobrança. O painel usava o círculo
    da técnica e o motor cobrava o círculo limitado; agora os três usam o círculo cobrado.
    Área ofensiva soma a sobretaxa — menos a reserva marcial, cuja execução é "círculo 1 a 1 PE"
    pela Decisão 1 da Missão 7: a sobretaxa é da tabela padrão de PE (C1 2→3, C2 3→4, C3 5→6,
    C4 6→7, C5 7→8). Truque (custo 0) não é sobretaxado."""
    reserva = str((sheet or {}).get("reserva") or "")
    custo = custo_pe(circulo_cobrado(int(tecnica["circulo"]), sheet), reserva)
    if custo > 0 and reserva != "marcial" and area_ofensiva(tecnica):
        custo += SOBRETAXA_AREA
    return custo


def deck(sheet: dict) -> list[str]:
    validas = set(aprendidas(sheet))
    return [tid for tid in _ids_validos(sheet.get("deck")) if tid in validas]


def citaveis(sheet: dict) -> list[str]:
    """O que o herói conjura ao citar pelo nome: o deck primeiro e, com a Árvore ligada, todo nó aceso.

    Reteste do Bambu (22/12): a Fagulha da Vigília aprendida na Árvore e fora do deck. A aba Técnicas já não mostra o
    deck (PR6) e a decisão do Erick é "Loadout nenhum: na missão vale tudo que está aceso" (app/arvore.py); o motor
    ainda lia só o deck, a intenção virava "nenhum" e a vez passava sem rolagem. Esta é a fatia do A18 (motor sem
    deck) para a técnica citada pelo nome; sem citar, o motor segue escolhendo do deck. Ficha ainda sem Árvore
    (legado) segue com o deck: lá "não está preparada no deck" vale (Fase 2, item 7)."""
    from app.arvore import arvore_ligada, tem_arvore

    preparadas = deck(sheet)
    if not arvore_ligada() or not tem_arvore(sheet):
        return preparadas
    return [*preparadas, *(tid for tid in aprendidas(sheet) if tid not in preparadas)]


def _texto_da_habilidade(hid: str, nome: str) -> str:
    """O que o atalho escreve. O motor reconhece o nome (app/engine/acao_fontes.py); o Golpe no Fôlego vai num ataque."""
    if hid == "golpe_no_folego":
        return "Ataco {alvo} com golpe no fôlego."
    return f"Uso {nome}."


def deck_unico(sheet: dict, *, campanha: bool = False) -> list[dict]:
    """Nota 91 (cartão 364): um deck só para a missão e o duelo, com a habilidade que o herói ganhou na criação.

    Técnicas: as que o motor conjura ao citar pelo nome na missão (`citaveis`: deck + nós acesos), com o custo
    cobrado. Habilidades: as da ficha que se usam escrevendo (a da criação vem do kit do arquétipo, como o Brado de
    Ferro); as automáticas e as reações disparam sozinhas e ficam de fora. Habilidade só de campanha em grupo entra
    marcada como indisponível fora dela, com o motivo, em vez de sumir."""
    from app.engine import habilidades as habs

    cartas: list[dict] = []
    for tid in citaveis(sheet):
        t = TECNICAS[tid]
        cartas.append({"tipo": "tecnica", "id": tid, "nome": t["nome"], "modo": t.get("modo") or "",
                       "custoPe": custo_da_tecnica(t, sheet)})
    for hid in habs.da_ficha(sheet):
        h = habs.HABILIDADES[hid]
        if not str(h.get("comoUsar") or "").startswith("Escreva"):
            continue  # automática ou reação: não há o que escrever
        carta = {"tipo": "habilidade", "id": hid, "nome": h["nome"], "modo": "habilidade", "custoPe": 0,
                 "texto": _texto_da_habilidade(hid, h["nome"])}
        if h.get("campanha") and not campanha:
            carta.update(indisponivel=True, nota="só na campanha em grupo")
        cartas.append(carta)
    return cartas


def dados_de_dano(circulo: int, nivel: int = 1) -> int:
    """Dados de dano (d6) de uma técnica de ataque ou de área. Fonte única para o motor, a carta, o duelo
    e as réguas de balanceamento.

    Truque (círculo 0): 2d6, e cresce como no SRD: 3d6 no nível 5, 4d6 no 11 e 5d6 no 17.
    Círculo c: (c + 2 + c // 2)d6, ou seja 3d6, 5d6, 6d6, 8d6 e 9d6 do 1º ao 5º círculo
    (fase 4 do balanceamento: antes era (c + 2)d6, fraco demais perto das armas nos ranks altos)."""
    c = int(circulo)
    if c == 0:
        return 2 + sum(1 for marca in (5, 11, 17) if int(nivel or 1) >= marca)
    return c + 2 + c // 2


def custo_pe(circulo: int, reserva: str = "") -> int:
    """Custo em PE de uma técnica. Fonte única para a lista, a carta, a regra e o motor
    (`_technique` em resolve.py): truque (círculo 0) é grátis; reserva marcial paga 1 PE; o resto, a tabela."""
    from app.catalog import PE_COST

    c = int(circulo)
    if c == 0:
        return 0
    return 1 if reserva == "marcial" else PE_COST.get(c, 2)


def deck_inicial(sheet: dict, attributes: dict) -> list[str]:
    """Deck do herói recém-criado: as técnicas iniciais da classe/Via, até o limite.
    Ordem: truques de ataque, ataques do círculo 1, depois cura e vigor (a primeira luta precisa de golpe)."""
    if via_da_ficha(sheet) is None:
        return []
    ordem = {"ataque": 0, "area": 0, "cura": 1, "vigor": 2}
    candidatas = sorted(
        aprendidas(sheet),
        key=lambda tid: (ordem.get(TECNICAS[tid]["modo"], 3), int(TECNICAS[tid]["circulo"])),
    )
    return candidatas[: limite_deck(sheet, attributes)]


def montar_deck_inicial(sheet: dict, attributes: dict) -> int:
    """Preenche o deck só se ele estiver vazio. Devolve quantas técnicas entraram."""
    if deck(sheet):
        return 0
    ids = deck_inicial(sheet, attributes)
    if ids:
        sheet["deck"] = ids
    return len(ids)


def resumo_deck(sheet: dict, attributes: dict) -> dict:
    """Para o cartão do herói: o deck está vazio? (só importa para quem usa técnicas)."""
    if via_da_ficha(sheet) is None:
        return {"usaTecnicas": False, "deck": 0, "limiteDeck": 0}
    return {"usaTecnicas": True, "deck": len(deck(sheet)), "limiteDeck": limite_deck(sheet, attributes)}


def estado_tecnicas(sheet: dict, attributes: dict) -> dict:
    via = via_da_ficha(sheet)
    preparadas = deck(sheet)
    aprendidas_ids = aprendidas(sheet)
    descobertas = [tid for tid in _ids_validos(sheet.get("tecnicasDescobertas")) if tid not in aprendidas_ids]
    linhas = []
    for tecnica in TECNICAS.values():
        tid = tecnica["id"]
        if tid in preparadas:
            estado = "preparada"
        elif tid in aprendidas_ids:
            estado = "aprendida"
        elif tid in descobertas and (via is None or tecnica["via"] in {via, "*"}):
            estado = "descoberta"  # Fase 2, item 8: descoberta de outra Via vai para "Outras Vias", não para a grade da Via
        elif via is not None and tecnica["via"] == via and tecnica["fonte"] == "via":
            estado = "bloqueada"  # trilha fixa da Via: o jogador vê o que vem pela frente
        else:
            continue  # desconhecida: não aparece
        linhas.append({**publica(tecnica), "estado": estado, "requisito": requisito_para_aprender(tecnica, sheet),
                       **carta(tecnica, sheet, attributes, estado)})
    # Hub: pergaminhos da Via (ou de qualquer Via) que o herói ainda não achou. Lista à parte para não
    # mudar `tecnicas` do cliente antigo.
    conhecidas = {linha["id"] for linha in linhas}
    sem_pergaminho = [
        {**publica(t), "estado": "sem_pergaminho", "requisito": "Só se aprende na Árvore. O pergaminho dela é de uso único em missão.",
         **carta(t, sheet, attributes, "sem_pergaminho")}
        for t in TECNICAS.values()
        if via is not None and t["fonte"] == "pergaminho" and t["id"] not in conhecidas and t["via"] in {via, "*"}
    ]
    # Decisão 4 da Fase 1d: "Outras Vias", em cinza, deixa qualquer técnica encontrável pelo nome (Lança de Luz inclusive).
    vistas = conhecidas | {t["id"] for t in sem_pergaminho}
    outras_vias = [{**publica(t), "estado": "outra_via", "requisito": requisito_para_aprender(t, sheet),
                    **carta(t, sheet, attributes, "outra_via")}
                   for t in TECNICAS.values() if via is not None and t["id"] not in vistas and t["via"] not in {via, "*"}]
    # Fase 2, item 8: agrupadas pela Via da técnica (a tela mostra "Outras Vias · Fé"), depois círculo e nome.
    outras_vias.sort(key=lambda t: (str(t.get("viaNome") or t.get("via") or ""), int(t.get("circulo") or 0), str(t["nome"])))
    from app.engine import fontes

    copia = json.loads(json.dumps(sheet))  # o painel do dia não grava nada na ficha
    return {
        "usaTecnicas": via is not None,
        "limiteDeck": limite_deck(sheet, attributes) if via is not None else 0,
        "deck": preparadas,
        "tecnicas": linhas,
        "semPergaminho": sem_pergaminho,
        "outrasVias": outras_vias,
        "trilha": trilha_da_via(sheet, linhas + sem_pergaminho) if via is not None else None,
        "nivel": int(sheet.get("nivel") or 1),
        "circuloMax": circulo_maximo(sheet) if via is not None else 0,
        "viaId": via or "",
        "fontes": fontes.publicas(sheet),
        "habilidades": __import__("app.engine.habilidades", fromlist=["publicas"]).publicas(sheet),
        "kit": __import__("app.poderes_mundo", fromlist=["kit_publico"]).kit_publico(sheet),
        "kitPendente": not sheet.get("kitPoderesRecebido"),
        "instrutores": __import__("app.poderes_mundo", fromlist=["instrutores_publicos"]).instrutores_publicos(sheet),
        "chamado": fontes.chamado_do_dia(copia),
        "votos": fontes.votos(sheet) if fontes.tem(sheet, "voto") else None,
        "restricoesVoto": [{"id": k, "nome": v} for k, v in fontes.RESTRICOES_VOTO.items()],
    }


# ------------------------------------------------------------------ hub de Técnicas (só exibição)
# Mapeamento da ART-BIBLE ("Técnicas como cartas"): a moldura é a mesma do inventário.
RARIDADE_NOME = {"comum": "Comum", "incomum": "Incomum", "raro": "Raro", "epico": "Épico", "lendario": "Lendário"}
NAIPE_DO_MODO = {
    "ataque": "espadas", "area": "espadas",
    "reacao": "paus",
    "condicao": "ouros", "utilidade": "ouros",
    "cura": "copas", "vigor": "copas",
}
TIPO_DO_NAIPE = {"espadas": "Ataque", "paus": "Defesa", "ouros": "Magia", "copas": "Suporte"}
# Ícone provisório do inventário (static/inventario.js, FORMAS) para técnica sem gravura própria.
ICONE_PROVISORIO = {"espadas": "espada", "paus": "escudo", "ouros": "runa", "copas": "pocao"}
MANIFESTO_ARTE = "static/img/tecnicas/manifesto.json"
_manifesto_cache: dict | None = None


def raridade(tecnica: dict) -> str:
    """Peso da técnica: truque = comum; círculo 1 da Via = incomum; círculo 1 de pergaminho = raro;
    círculo 2 = épico; círculo 3 ou mais = lendário."""
    c = int(tecnica["circulo"])
    if c <= 0:
        return "comum"
    if c == 1:
        return "raro" if tecnica["fonte"] == "pergaminho" else "incomum"
    return "epico" if c == 2 else "lendario"


def naipe(tecnica: dict) -> str:
    return NAIPE_DO_MODO.get(tecnica["modo"], "ouros")


def _manifesto_completo() -> dict:
    global _manifesto_cache
    if _manifesto_cache is None:
        import json
        from pathlib import Path

        caminho = Path(__file__).resolve().parent.parent / MANIFESTO_ARTE
        try:
            _manifesto_cache = json.loads(caminho.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _manifesto_cache = {}
    return _manifesto_cache


def manifesto_arte() -> dict:
    """Arte por técnica (static/img/tecnicas/manifesto.json). Sem arquivo: tudo provisório."""
    return _manifesto_completo().get("tecnicas") or {}


def arte(tecnica: dict) -> dict:
    entrada = manifesto_arte().get(tecnica["id"]) or {}
    return {
        "url": entrada.get("arte") or None,
        "provisorio": entrada.get("provisorio") or ICONE_PROVISORIO[naipe(tecnica)],
        "todo": bool(entrada.get("todo", True)),
    }


def nivel_do_circulo(sheet: dict, circulo: int) -> int | None:
    """Menor nível em que a ficha alcança o círculo (mesma tabela do motor). None = nunca."""
    for nivel in range(1, 21):
        if circulo_maximo({**sheet, "nivel": nivel}) >= circulo:
            return nivel
    return None


def situacao(tecnica: dict, sheet: dict, estado: str) -> dict:
    """Estado calculado para a carta e a trilha: feito, pronto, bloqueado (com nível) ou sem pergaminho."""
    if estado in {"preparada", "aprendida"}:
        return {"situacao": "feito", "nivelLiberado": None}
    if estado == "sem_pergaminho":
        return {"situacao": "sem_pergaminho", "nivelLiberado": nivel_do_circulo(sheet, tecnica["circulo"])}
    motivo = requisito_para_aprender(tecnica, sheet)
    if estado == "descoberta" and not motivo:
        return {"situacao": "pronto", "nivelLiberado": None}
    nivel = nivel_do_circulo(sheet, tecnica["circulo"]) if tecnica["circulo"] > circulo_maximo(sheet) else None
    return {"situacao": "bloqueado", "nivelLiberado": nivel}


def regra(tecnica: dict, sheet: dict, attributes: dict) -> dict:
    """Números do quadro "Regra · SRD 5.2", com as mesmas contas de `_technique` (app/engine/resolve.py)."""
    from app.catalog import VIAS
    from app.engine.math import ATTR_NAMES, attack_bonus_cap, clamp
    from app.engine.resolve import technique_dc
    from app.engine.sheet import proficiency_bonus

    via_id = tecnica["via"] if tecnica["via"] not in {"", "*"} else str(sheet.get("viaId") or "")
    via = next((v for v in VIAS if v["id"] == via_id), None)
    atributo = tecnica.get("atributo") or (via["atributo"] if via else atributo_sem_via(sheet, attributes))
    nivel = int(sheet.get("nivel") or 1)
    mod = modifier(int((attributes or {}).get(atributo, 10)))
    prof = proficiency_bonus(sheet)
    bonus, _ = clamp(mod + prof, attack_bonus_cap(nivel))
    cd, _ = technique_dc(nivel, mod, prof)
    c = int(tecnica["circulo"])
    modo = tecnica["modo"]
    efeito = tecnica.get("efeito") or {}
    dano = tecnica.get("dano") or (via["dano"] if via and modo in {"ataque", "area"} else "")
    saida = {
        "atributo": atributo, "atributoNome": ATTR_NAMES.get(atributo, atributo.capitalize()), "mod": mod, "prof": prof,
        "rolagem": None, "bonusAtaque": None, "cd": None, "salvar": None, "salvarNome": None,
        "dados": None, "fixo": 0, "somaMod": False, "media": None, "alvos": 1, "dano": dano, "metadeNaSalvaguarda": False,
        "custoPe": custo_da_tecnica(tecnica, sheet),
    }
    qtd = dados_de_dano(c, nivel)
    if modo == "ataque":
        saida.update(rolagem="ataque", bonusAtaque=bonus, dados={"qtd": qtd, "lados": 6}, somaMod=True)
        saida["media"] = max(1, int(qtd * 3.5 + mod))
    elif modo == "area":
        salvar = str(efeito.get("salvar") or "agilidade")
        saida.update(rolagem="salvaguarda", cd=cd, salvar=salvar, salvarNome=ATTR_NAMES[salvar], dados={"qtd": qtd, "lados": 6},
                     somaMod=True, alvos=int(efeito.get("alvos") or 3), metadeNaSalvaguarda=True)
        saida["media"] = max(1, int(qtd * 3.5 + mod))
    elif modo == "condicao":
        salvar = efeito["salvar"]
        saida.update(rolagem="salvaguarda", cd=cd, salvar=salvar, salvarNome=ATTR_NAMES[salvar])
        if efeito.get("dano"):
            n = int(efeito["dano"])
            saida.update(dados={"qtd": n, "lados": 6}, media=max(1, int(n * 3.5)))
    elif modo == "cura":
        n = max(1, c + 1)
        saida.update(dados={"qtd": n, "lados": 6}, somaMod=True, media=max(1, int(n * 3.5 + mod)))
    elif modo == "vigor":
        fixo = 4 + 5 * max(0, c - 1)
        saida.update(dados={"qtd": 2, "lados": 4}, fixo=fixo, media=int(2 * 2.5 + fixo))
    elif modo == "utilidade" and efeito.get("salvar"):
        salvar = efeito["salvar"]
        saida.update(rolagem="salvaguarda", cd=cd, salvar=salvar, salvarNome=ATTR_NAMES.get(salvar, salvar))
    saida["notaAcerto"] = nota_de_acerto(tecnica, sheet, attributes)
    return saida


def _sinal(n: int) -> str:
    return f"+{n}" if n >= 0 else str(n)


def nota_de_acerto(tecnica: dict, sheet: dict, attributes: dict | None) -> str:
    """Nota 91 (cartão 364): a técnica de ataque grátis (o Golpe de Energia) com acerto abaixo do da arma explica a
    diferença na carta, em vez de parecer a escolha certa por não gastar PE.

    O acerto da técnica é o de `regra` (atributo da Via ou, sem Via, o mental mais alto, + proficiência, com o teto do
    nível). O da arma é o atributo da arma da classe + proficiência, com o mesmo teto (itens mágicos de fora: a carta
    não sabe o que está equipado). Acerto igual ou maior, ou técnica que custa PE: sem nota."""
    from app.catalog import VIAS
    from app.engine.combat import weapon_profile
    from app.engine.math import ATTR_NAMES, attack_bonus_cap, clamp
    from app.engine.sheet import proficiency_bonus

    if tecnica.get("modo") != "ataque" or custo_da_tecnica(tecnica, sheet) > 0:
        return ""
    attrs = attributes or {}
    via_id = tecnica["via"] if tecnica["via"] not in {"", "*"} else str(sheet.get("viaId") or "")
    via = next((v for v in VIAS if v["id"] == via_id), None)
    atributo = tecnica.get("atributo") or (via["atributo"] if via else atributo_sem_via(sheet, attrs))
    nivel = int(sheet.get("nivel") or 1)
    prof = proficiency_bonus(sheet)
    teto = attack_bonus_cap(nivel)
    da_tecnica, _ = clamp(modifier(int(attrs.get(atributo, 10))) + prof, teto)
    _lados, _tipo, _longe, atributo_arma = weapon_profile(str(sheet.get("classeId") or "espadachim"), sheet, attrs)
    da_arma, _ = clamp(modifier(int(attrs.get(atributo_arma, 10))) + prof, teto)
    if da_tecnica >= da_arma:
        return ""
    nome_t, nome_a = ATTR_NAMES.get(atributo, atributo), ATTR_NAMES.get(atributo_arma, atributo_arma)
    return (f"Acerto {_sinal(da_tecnica)} ({nome_t}), abaixo do da sua arma ({_sinal(da_arma)}, {nome_a}): "
            f"{tecnica['nome']} não gasta PE, mas mira com {nome_t}, não com o atributo da arma.")


def custo_do_catalogo(tecnica: dict, sheet: dict) -> dict:
    """Decisão 4 da Fase 1d: o catálogo mostra o custo base do círculo (1º = 2 PE, 2º = 3 PE) e, quando o herói paga
    outro valor, "você paga 1 PE (reserva marcial)"."""
    base = custo_pe(int(tecnica["circulo"]))
    pago = custo_da_tecnica(tecnica, sheet)
    nota = ""
    if pago != base:
        reserva = str((sheet or {}).get("reserva") or "")
        if reserva == "marcial":
            motivo = " (reserva marcial)"
        elif area_ofensiva(tecnica):
            motivo = " (área: +1 PE)"
        else:
            motivo = ""
        nota = f"você paga {pago} PE{motivo}"
    return {"custoBase": base, "custoNota": nota}


def carta(tecnica: dict, sheet: dict, attributes: dict, estado: str) -> dict:
    """Campos novos da carta (acréscimos ao formato de `publica`)."""
    n = naipe(tecnica)
    r = raridade(tecnica)

    return {
        "raridade": r, "raridadeNome": RARIDADE_NOME[r], "naipe": n, "tipo": TIPO_DO_NAIPE[n],
        "tempo": "Reação" if tecnica["modo"] == "reacao" else "Ação",
        "custoPe": custo_da_tecnica(tecnica, sheet),
        **custo_do_catalogo(tecnica, sheet),
        "alcance": None,  # o catálogo ainda não tem alcance (docs/ux/hub-tecnicas.md)
        "arte": arte(tecnica),
        "usos": tecnica.get("usos"),
        "descricao": tecnica.get("descricao") or "",
        "regra": regra(tecnica, sheet, attributes),
        **situacao(tecnica, sheet, estado),
    }


def trilha_da_via(sheet: dict, linhas: list[dict]) -> dict | None:
    """Constelação da Via: técnicas da Via por círculo e os próximos círculos (marcos), com o estado de cada nó."""
    from app.catalog import VIAS

    via_id = str(sheet.get("viaId") or "")
    via = next((v for v in VIAS if v["id"] == via_id), None)
    if via is None or via_da_ficha(sheet) is None:
        return None
    por_id = {linha["id"]: linha for linha in linhas}
    nos = []
    # Só a trilha própria da Via (`_TABELA`); as magias de pergaminho geral ficam na grade.
    proprias = (t for t in TECNICAS.values() if t["via"] == via_id and t["id"] not in _IDS_MAGIAS)
    for tecnica in sorted(proprias, key=lambda t: (t["circulo"], t["fonte"] != "via", t["nome"])):
        linha = por_id.get(tecnica["id"])
        if linha is None:
            continue
        nos.append({"id": tecnica["id"], "nome": tecnica["nome"], "circulo": tecnica["circulo"], "fonte": tecnica["fonte"],
                    "raridade": linha["raridade"], "naipe": linha["naipe"], "arte": linha["arte"],
                    "situacao": linha["situacao"], "nivel": nivel_do_circulo(sheet, tecnica["circulo"]) or None})
    maior = max((t["circulo"] for t in TECNICAS.values() if t["via"] == via_id and t["id"] not in _IDS_MAGIAS), default=0)
    for c in range(maior + 1, maior + 3):
        nivel = nivel_do_circulo(sheet, c)
        if nivel is None:
            break
        nos.append({"id": "", "nome": f"Círculo {c}", "circulo": c, "fonte": "marco", "raridade": raridade({"circulo": c, "fonte": "via"}),
                    "naipe": "ouros", "arte": None, "situacao": "feito" if circulo_maximo(sheet) >= c else "bloqueado", "nivel": nivel})
    return {"via": via_id, "viaNome": via["nome"], "arte": _manifesto_completo().get("vias", {}).get(via_id),
            "nivel": int(sheet.get("nivel") or 1), "circuloMax": circulo_maximo(sheet), "nos": nos}


# Tipo de dano que é substantivo pede "de" (dano de fogo); o que é adjetivo vem colado (dano cortante, dano elétrico).
_DANO_SUBSTANTIVO = frozenset({"acido", "energia", "fogo", "frio", "trovao", "veneno"})


def _dano_na_frase(dano: str) -> str:
    """"dano de trovão", "dano necrótico": o rótulo do combate, nunca o id sem acento."""
    from app.engine.combat import DANO_NOMES

    if not dano:
        return "dano"
    return f"dano {'de ' if dano in _DANO_SUBSTANTIVO else ''}{DANO_NOMES.get(dano, dano)}"


def publica(tecnica: dict) -> dict:
    from app.catalog import PE_COST, VIAS

    via = next((v for v in VIAS if v["id"] == tecnica["via"]), None)
    c = tecnica["circulo"]
    if tecnica.get("descricao"):
        efeito = tecnica["descricao"]
    elif tecnica["modo"] == "ataque":
        dados = "2d6" if c == 0 else f"{dados_de_dano(c)}d6"
        efeito = f"{_dano_na_frase(tecnica['dano'])}: {dados} + bônus (ataque contra a defesa)"
        if c == 0:
            efeito += "; fica mais forte nos níveis 5, 11 e 17"
    elif tecnica["modo"] == "cura":
        efeito = f"cura {c + 1}d6 + bônus"
    else:
        efeito = f"{2}d4 + {4 + 5 * max(0, c - 1)} PV temporários"
    custo = "não gasta PE" if c == 0 else f"{PE_COST.get(c, 2)} PE (marcial: 1 PE)"
    return {
        "id": tecnica["id"], "nome": tecnica["nome"], "via": tecnica["via"],
        "viaNome": via["nome"] if via else ("Qualquer Via" if tecnica["via"] == "*" else "Energia"),
        "circulo": c, "modo": tecnica["modo"], "modoNome": MODOS[tecnica["modo"]], "dano": tecnica["dano"],
        "fonte": tecnica["fonte"], "efeito": efeito, "custo": custo,
    }


# ------------------------------------------------------------------ ações (validadas aqui, gravadas pelo store)
def estudar(sheet: dict, satchel: dict, item_nome: str) -> dict:
    """Estuda um pergaminho de herança da mochila: devolve à Árvore a técnica que o herói já sabia, sem gastar ponto.

    O pergaminho da Loja não ensina mais nada (decisão do Erick, 22/12/2026): é de uso único, lido na missão."""
    from app.items import descrever, item_por_id

    info = descrever(item_nome)
    definicao = item_por_id(info["id"]) if info["id"] else None
    mecanica = (definicao or {}).get("mecanica") or {}
    if mecanica.get("conjura"):
        return {"ok": False, "linhas": ["Este pergaminho não ensina: é de uso único. Leve na mochila e leia na missão."]}
    ensina = mecanica.get("ensina")
    if not ensina or ensina not in TECNICAS:
        return {"ok": False, "linhas": ["Isso não é um pergaminho de técnica."]}
    mochila = list(satchel.get("inventario") or [])
    indice = next((i for i, nome in enumerate(mochila) if descrever(nome)["id"] == info["id"]), None)
    if indice is None:
        return {"ok": False, "linhas": ["O pergaminho não está na mochila."]}
    # Árvore A1 (PR3): o pergaminho de herança acende o nó sem ponto; com a flag desligada não ensina nada.
    from app.arvore import estudar_heranca

    resultado = estudar_heranca(sheet, ensina)
    if resultado["ok"]:
        mochila.pop(indice)
        satchel["inventario"] = mochila
    return resultado


def _usa_arvore(sheet: dict) -> bool:
    from app.arvore import arvore_ligada, tem_arvore

    return arvore_ligada() and tem_arvore(sheet)


def aprender(sheet: dict, tecnica_id: str) -> dict:
    tecnica = TECNICAS.get(str(tecnica_id or ""))
    if tecnica is None:
        return {"ok": False, "linhas": ["Técnica desconhecida."]}
    if tecnica["id"] in aprendidas(sheet):
        return {"ok": False, "linhas": ["Essa técnica já foi aprendida."]}
    # Caminho de antes da Árvore: só serve a quem já tinha descoberto a técnica (nenhum pergaminho descobre mais nada).
    descoberta = tecnica["fonte"] == "via" or tecnica["id"] in _ids_validos(sheet.get("tecnicasDescobertas"))
    if _usa_arvore(sheet) or not descoberta:
        return {"ok": False, "linhas": ["Técnica se aprende na Árvore de Habilidades."]}
    motivo = requisito_para_aprender(tecnica, sheet)
    if motivo:
        return {"ok": False, "linhas": [motivo]}
    sheet["tecnicasAprendidas"] = _ids_validos(sheet.get("tecnicasAprendidas")) + [tecnica["id"]]
    return {"ok": True, "linhas": [f"Técnica aprendida: {tecnica['nome']}."]}


def preparar_deck(sheet: dict, attributes: dict, ids: list) -> dict:
    pedidos = [str(item) for item in (ids or [])]
    if len(pedidos) != len(set(pedidos)):
        return {"ok": False, "linhas": ["O deck não pode repetir técnica."]}
    validas = set(aprendidas(sheet))
    fora = [tid for tid in pedidos if tid not in validas]
    if fora:
        return {"ok": False, "linhas": ["Só técnicas aprendidas entram no deck."]}
    limite = limite_deck(sheet, attributes)
    if len(pedidos) > limite:
        return {"ok": False, "linhas": [f"O deck comporta {limite} técnicas no nível atual."]}
    sheet["deck"] = pedidos
    return {"ok": True, "linhas": [f"Deck preparado: {len(pedidos)}/{limite} técnicas."]}


# ------------------------------------------------------------------ escolha no motor
def escolher(sheet: dict, acao: str, cura: bool) -> dict:
    """Qual técnica o motor resolve. Fichas sem deck mantêm o comportamento genérico antigo.

    - Cita uma técnica preparada pelo nome: usa essa.
    - Cita uma técnica que existe mas não está preparada: recusa (não gasta PE).
    - Não cita nenhuma: usa a primeira preparada do modo pedido (cura/vigor ou ataque).
    """
    preparadas = deck(sheet)
    texto = _fold(acao)

    def citada(tid: str) -> bool:
        nome = _fold(TECNICAS[tid]["nome"])
        return bool(re.search(r"\b" + re.escape(nome) + r"\b", texto))

    for tid in citaveis(sheet):
        if citada(tid):
            return {"tecnica": TECNICAS[tid], "citada": True}
    if not preparadas:
        return {}
    conhecidas = set(aprendidas(sheet))
    for tid in TECNICAS:
        if tid not in preparadas and citada(tid):
            if tid not in conhecidas:  # Fase 2, item 7
                return {"erro": f"Você não aprendeu {TECNICAS[tid]['nome']}. Nada foi gasto e a vez continua sua."}
            return {"erro": f"{TECNICAS[tid]['nome']} não está preparada no deck."}
    if re.search(r"\b(vigor|protec|pele de|casca|reforc)", texto):
        quer = {"vigor"}
    elif cura:
        quer = {"cura", "vigor"}
    else:
        quer = {"ataque"}
    # Cartão 114A: o deck primeiro, depois o que está aceso na Árvore (o jogador não vê mais o deck desde o PR6).
    for tid in citaveis(sheet):
        if TECNICAS[tid]["modo"] in quer:
            return {"tecnica": TECNICAS[tid]}
    return {"erro": "Nenhuma técnica preparada serve para isso (veja o deck na ficha)."}


_VERBO_DE_USO = re.compile(r"\b(uso|usar|uso a|conjuro|conjurar|lanco|lancar|invoco|invocar|ativo|ativar|solto|soltar|"
                           r"disparo|disparar|aplico|aplicar|canalizo|canalizar|faco|fazer)\b")


def tecnica_nao_aprendida(sheet: dict, acao: str) -> str:
    """Fase 2, item 7: o jogador digitou o uso de uma técnica que o herói não aprendeu. Devolve a recusa ("" se não).

    Não consome a vez nem PE. Nome de uma palavra só (Breu, Amparo, Trégua) precisa vir com inicial maiúscula, para
    "uso o breu para me esconder" continuar sendo uma ação comum."""
    texto = _fold(acao)
    if not _VERBO_DE_USO.search(texto):
        return ""
    conhecidas = set(aprendidas(sheet or {}))
    achadas = []
    for tid, t in TECNICAS.items():
        nome = str(t["nome"])
        if tid in conhecidas or not re.search(r"\b" + re.escape(_fold(nome)) + r"\b", texto):
            continue
        if " " not in nome.strip() and not re.search(r"\b" + re.escape(nome) + r"\b", acao):
            continue
        achadas.append(nome)
    if not achadas:
        return ""
    nome = max(achadas, key=len)
    return f"Você não aprendeu {nome}. Nada foi gasto e a vez continua sua."
