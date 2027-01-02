"""Catálogo universal de itens (definições) e as seis raridades.

Definição ≠ posse: aqui fica só o que um item É (id permanente, nome, categoria,
raridade, dados mecânicos). Quem tem o quê fica na mochila da ficha.

Regras deste catálogo:
- Ids são permanentes: nunca renomear nem reaproveitar um id.
- Raridade NÃO multiplica poder. Ela registra como o item se obtém, sua história e
  seu lugar na coleção. Todo número mecânico vem de `mecanica` e é validado aqui.
- Os itens atuais (armas do SRD, broquel, poções da loja) foram migrados com os
  mesmos ids e efeitos; o nome exibido na mochila continua o mesmo de antes.
"""

from __future__ import annotations

from app.engine.equipment import ALIASES, EQUIPMENT, item_id as equipment_id

RARIDADES = (
    {"id": "comum", "nome": "Comum", "ordem": 1},
    {"id": "incomum", "nome": "Incomum", "ordem": 2},
    {"id": "raro", "nome": "Raro", "ordem": 3},
    {"id": "epico", "nome": "Épico", "ordem": 4},
    {"id": "lendario", "nome": "Lendário", "ordem": 5},
    {"id": "mitico", "nome": "Mítico", "ordem": 6},
)
RARIDADE_IDS = tuple(item["id"] for item in RARIDADES)

# Encaixes da mesa de dados e os visuais grátis de cada um (todos têm a mesa completa).
ENCAIXES_MESA = ("tabuleiro", "aparencia", "animacao", "efeito", "moldura", "selo", "marcador")
VISUAIS_GRATIS = {"tabuleiro": ("padrao",), "aparencia": ("padrao",), "animacao": ("padrao", "rapida"),
                  "efeito": ("padrao", "nenhum"), "moldura": ("padrao",), "selo": ("padrao",), "marcador": ("padrao",)}

# Conjuntos: peças do mesmo tema com 20% de desconto sobre o que ainda falta na coleção.
DESCONTO_CONJUNTO = 0.20
CONJUNTOS_COSMETICOS = {
    "conjunto_taverna": {"nome": "Conjunto da Taverna", "descricao": "Feltro da Taverna, Dados de Osso, Moldura de Carvalho, Lacre e Marcador da Caneca.",
                         "itens": ("tabuleiro_taverna", "aparencia_osso", "moldura_carvalho", "selo_caneca", "marcador_caneca")},
    "conjunto_corvo": {"nome": "Conjunto do Corvo-Marinho", "descricao": "Convés, Dados de Coral, Moldura da Maré, Lacre da Âncora e Marcador Navio.",
                       "itens": ("tabuleiro_conves", "aparencia_coral", "moldura_mare", "selo_ancora", "marcador_navio")},
    "conjunto_estelar": {"nome": "Conjunto Estelar", "descricao": "Observatório, Dados de Cristal Arcano, Moldura Estelar, Lacre da Runa e Marcador Estrela.",
                         "itens": ("tabuleiro_observatorio", "mesa_cristal_arcano", "moldura_estelar", "selo_runa", "marcador_estrela")},
    "conjunto_obsidiana": {"nome": "Conjunto da Obsidiana", "descricao": "Altar de Obsidiana, Dados de Obsidiana Real, Moldura de Ouro Negro, Lacre de Ouro e Marcador Chama.",
                           "itens": ("tabuleiro_obsidiana", "mesa_obsidiana_real", "moldura_ouro_negro", "selo_ouro", "marcador_chama")},
}

CATEGORIAS = {
    "arma": "Arma",
    "armadura": "Armadura",
    "escudo": "Escudo",
    "acessorio": "Acessório",
    "consumivel": "Consumível",
    "material": "Material",
    "livro": "Livro ou pergaminho",
    "cosmetico": "Cosmético",
    "reliquia": "Relíquia",
    "especial": "Especial ou de missão",
    # SRD 5.2.1, Etapa 2, Parte C (app/engine/itens_srd_aventura.py).
    "ferramenta": "Ferramenta ou foco",
    "aventura": "Equipamento de aventura",
}

# Campos mecânicos aceitos por categoria. Qualquer outro campo é erro de catálogo:
# descrição textual não vira efeito; só o que o motor já sabe aplicar.
CAMPOS_MECANICOS = {
    # SRD 5.2.1, Etapa 1: arma e escudo também aceitam efeitos tipados.
    "arma": {"slot", "categoria", "dado", "qtdDados", "dadoVersatil", "tipoDano", "propriedades", "escala", "feito", "maestria", "efeitos"},
    "escudo": {"slot", "bonusCA", "conjunto", "efeitos"},
    "armadura": {"slot", "tipoArmadura", "caBase", "agiMax", "forcaMin", "efeitos", "conjunto"},
    "acessorio": {"slot", "efeitos", "conjunto"},
    "consumivel": {"cura", "colateral", "efeitos", "condicao", "tiraCondicoes", "vidaTemp", "curaTotal",
                   # Etapa 2, Parte B: frasco jogado no inimigo e veneno passado na lâmina (app/engine/itens_frasco.py).
                   "arremesso", "lamina",
                   # Etapa 2, Parte C: veneno no copo de alguém da cena, fora da luta.
                   "copo"},
    # Árvore A1 (PR3): `heranca` = pergaminho de herança (excedente da migração), que acende o nó sem ponto.
    # `conjura` = pergaminho de uso único: lido na missão, dispara a técnica uma vez (app/engine/pergaminhos.py).
    "livro": {"ensina", "uso", "sobeAtributo", "heranca", "conjura"},
    "material": {"forja"},
    "especial": {"uso"},
    "reliquia": {"reliquia"},
    "cosmetico": set(),
    # Etapa 2, Parte C: citada na ação, dá vantagem numa das perícias do ofício (app/engine/itens_oficio.py).
    "ferramenta": {"oficio"},
    "aventura": {"oficio"},
}

# Itens que não vêm do equipamento do motor.
_EXTRAS = {
    # Referências Fase 3 (Fase C7): materiais. Servem à Forja do Preço: um material paga a forja no lugar
    # das Runas ou dos PV máximos. Todos valem o mesmo na regra; o nome só diz de onde vêm.
    **{mid: {"nome": nome, "categoria": "material", "raridade": "comum", "empilhavel": True, "descricao": descricao,
             "origem": ["loja", "recompensa"], "mecanica": {"forja": True}}
       for mid, nome, descricao in (
           ("ferro_velho", "Lingote de Ferro Velho", "Ferro de pregos e dobradiças, fundido de novo. Paga uma forja."),
           ("fio_de_cobre", "Meada de Fio de Cobre", "Fio trançado dos engenhos do Metrônomo. Paga uma forja."),
           ("po_de_vidro", "Pó de Vidro do Rasgo", "Vidro moído das bordas de uma fenda; ainda brilha no escuro. Paga uma forja."),
           ("cinza_assentada", "Cinza Assentada", "Cinza do Cinzário que não voa mais: pesa como areia molhada. Paga uma forja."),
           ("resina_aquarela", "Resina de Aquarela", "Resina que guarda a cor de quem a tocou por último. Paga uma forja."),
           ("areia_ampulheta", "Areia de Ampulheta", "Areia que cai devagar demais, tirada de um relógio parado. Paga uma forja."),
       )},
    "pocao_cura": {
        "nome": "Poção de Cura", "categoria": "consumivel", "raridade": "comum", "empilhavel": True,
        "descricao": "Restaura 2d4 + 2 de vida.", "origem": ["loja"],
        "mecanica": {"cura": [2, 4, 2], "colateral": ""},
    },
    "pocao_maior": {
        "nome": "Poção de Cura Maior", "categoria": "consumivel", "raridade": "incomum", "empilhavel": True,
        "descricao": "Restaura 4d4 + 4 de vida.", "origem": ["loja"],
        "mecanica": {"cura": [4, 4, 4], "colateral": ""},
    },
    "tonico": {
        "nome": "Tônico Instável", "categoria": "consumivel", "raridade": "comum", "empilhavel": True,
        "descricao": "Restaura 4d4 + 4 de vida, mas pode envenenar quem usa.", "origem": ["loja"],
        "mecanica": {"cura": [4, 4, 4], "colateral": "veneno"},
    },
    "elixir_furia": {
        "nome": "Elixir de Fúria", "categoria": "consumivel", "raridade": "incomum", "empilhavel": True,
        "descricao": "+1d4 de dano corpo a corpo por um tempo, com risco de efeito colateral.", "origem": ["loja"],
        "mecanica": {"cura": None, "colateral": "furia"},
    },
    # Mesa de dados (cosméticos da conta, só por Diamantes). Só aparência: `mecanica` vazia,
    # e o motor nunca lê cosmético. `visual` é o id do tema em static/mesa/temas.js.
    "mesa_cristal_arcano": {
        "nome": "Dados de Cristal Arcano", "categoria": "cosmetico", "raridade": "epico", "empilhavel": False,
        "descricao": "Aparência da mesa de dados: cristal azul translúcido. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 120},
        "cosmetico": {"encaixe": "aparencia", "visual": "cristal_arcano"},
    },
    "mesa_chamas_eternas": {
        "nome": "Dados de Chamas Eternas", "categoria": "cosmetico", "raridade": "epico", "empilhavel": False,
        "descricao": "Aparência da mesa de dados: brasa escura com números em chama. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 120},
        "cosmetico": {"encaixe": "aparencia", "visual": "chamas_eternas"},
    },
    "mesa_obsidiana_real": {
        "nome": "Dados de Obsidiana Real", "categoria": "cosmetico", "raridade": "lendario", "empilhavel": False,
        "descricao": "Aparência da mesa de dados: obsidiana polida com filetes de ouro. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 180},
        "cosmetico": {"encaixe": "aparencia", "visual": "obsidiana_real"},
    },
    "mesa_lance_arcano": {
        "nome": "Lance Arcano", "categoria": "cosmetico", "raridade": "raro", "empilhavel": False,
        "descricao": "Animação da mesa: um clarão arcano no arremesso, arestas acesas e um rastro curto. Só visual; um pouco mais longo que o Lance comum.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 80},
        "cosmetico": {"encaixe": "animacao", "visual": "arcano"},
    },
    # Exclusivo do Pacote Inicial (compra em reais, uma vez por conta): não se vende por Diamantes.
    "mesa_farol_vespera": {
        "nome": "Dados do Farol de Véspera", "categoria": "cosmetico", "raridade": "lendario", "empilhavel": False,
        "descricao": "Aparência da mesa de dados: marfim da carta gravada, números em carmim e filete de ouro. Exclusivo do Pacote Inicial; só visual.",
        "origem": ["pacote_inicial"], "mecanica": {}, "preco": {}, "exclusivo": "pacote_inicial",
        "cosmetico": {"encaixe": "aparencia", "visual": "farol_vespera"},
    },
    # Fase 2, item 27: recompensas de jogo, nunca vendidas. Só visual.
    "moldura_assiduo": {
        "nome": "Moldura do Assíduo", "categoria": "cosmetico", "raridade": "raro", "empilhavel": False,
        "descricao": "Moldura da carta de retrato em bronze com sete cravos: sete dias seguidos de volta à Guilda. Só visual.",
        "origem": ["retorno_diario"], "mecanica": {}, "preco": {}, "exclusivo": "retorno_diario",
        "cosmetico": {"encaixe": "moldura", "visual": "assiduo"},
    },
    "moldura_companheiro": {
        "nome": "Moldura do Companheiro", "categoria": "cosmetico", "raridade": "epico", "empilhavel": False,
        "descricao": "Moldura da carta de retrato em verde e ouro, com dois elos: de quem trouxe um amigo para a Guilda. Só visual.",
        "origem": ["convite"], "mecanica": {}, "preco": {}, "exclusivo": "convite",
        "cosmetico": {"encaixe": "moldura", "visual": "companheiro"},
    },
    "dados_companheiro": {
        "nome": "Dados do Companheiro", "categoria": "cosmetico", "raridade": "epico", "empilhavel": False,
        "descricao": "Aparência da mesa de dados: jade com números em ouro, para quem trouxe ou veio por um amigo. Só visual.",
        "origem": ["convite"], "mecanica": {}, "preco": {}, "exclusivo": "convite",
        "cosmetico": {"encaixe": "aparencia", "visual": "companheiro"},
    },
    # Tabuleiros da mesa de dados (a superfície onde os dados rolam), como as arenas de um auto battler.
    "tabuleiro_taverna": {
        "nome": "Feltro da Taverna", "categoria": "cosmetico", "raridade": "raro", "empilhavel": False,
        "descricao": "Feltro verde gasto, borda de carvalho e marcas de caneca. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 150},
        "cosmetico": {"encaixe": "tabuleiro", "visual": "taverna"},
    },
    "tabuleiro_conves": {
        "nome": "Convés do Corvo-Marinho", "categoria": "cosmetico", "raridade": "epico", "empilhavel": False,
        "descricao": "Tábuas de convés, cordame e o brilho do mar entre as frestas. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 180},
        "cosmetico": {"encaixe": "tabuleiro", "visual": "conves"},
    },
    "tabuleiro_observatorio": {
        "nome": "Observatório Estelar", "categoria": "cosmetico", "raridade": "epico", "empilhavel": False,
        "descricao": "Céu noturno com constelações gravadas em prata. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 180},
        "cosmetico": {"encaixe": "tabuleiro", "visual": "observatorio"},
    },
    "tabuleiro_obsidiana": {
        "nome": "Altar de Obsidiana", "categoria": "cosmetico", "raridade": "lendario", "empilhavel": False,
        "descricao": "Pedra negra polida com um círculo de runas em ouro. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 220},
        "cosmetico": {"encaixe": "tabuleiro", "visual": "obsidiana"},
    },
    "tabuleiro_carta": {
        "nome": "Carta Gravada", "categoria": "cosmetico", "raridade": "epico", "empilhavel": False,
        "descricao": "Os dados rolam sobre a carta de Véspera e do Relento. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 180},
        "cosmetico": {"encaixe": "tabuleiro", "visual": "carta"},
    },
    # Dados novos dos conjuntos.
    "aparencia_osso": {
        "nome": "Dados de Osso Entalhado", "categoria": "cosmetico", "raridade": "raro", "empilhavel": False,
        "descricao": "Aparência da mesa de dados: osso amarelado com números a tinta. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 120},
        "cosmetico": {"encaixe": "aparencia", "visual": "osso"},
    },
    "aparencia_coral": {
        "nome": "Dados de Coral", "categoria": "cosmetico", "raridade": "epico", "empilhavel": False,
        "descricao": "Aparência da mesa de dados: coral rosado com números em espuma. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 120},
        "cosmetico": {"encaixe": "aparencia", "visual": "coral"},
    },
    # Molduras da carta de retrato (enfeitam o jogador; o personagem continua o mesmo).
    "moldura_carvalho": {
        "nome": "Moldura de Carvalho", "categoria": "cosmetico", "raridade": "raro", "empilhavel": False,
        "descricao": "Moldura da carta de retrato em madeira escura e ferragens. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 100},
        "cosmetico": {"encaixe": "moldura", "visual": "carvalho"},
    },
    "moldura_mare": {
        "nome": "Moldura da Maré", "categoria": "cosmetico", "raridade": "epico", "empilhavel": False,
        "descricao": "Moldura da carta de retrato em verde-mar, com ondas na borda. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 100},
        "cosmetico": {"encaixe": "moldura", "visual": "mare"},
    },
    "moldura_estelar": {
        "nome": "Moldura Estelar", "categoria": "cosmetico", "raridade": "epico", "empilhavel": False,
        "descricao": "Moldura da carta de retrato em azul-noite, com estrelas de prata. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 100},
        "cosmetico": {"encaixe": "moldura", "visual": "estelar"},
    },
    "moldura_ouro_negro": {
        "nome": "Moldura de Ouro Negro", "categoria": "cosmetico", "raridade": "lendario", "empilhavel": False,
        "descricao": "Moldura da carta de retrato em negro e ouro. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 140},
        "cosmetico": {"encaixe": "moldura", "visual": "ouro_negro"},
    },
    # Selo de pronto (o lacre que os outros veem quando você marca pronto na campanha).
    "selo_caneca": {
        "nome": "Lacre da Caneca", "categoria": "cosmetico", "raridade": "raro", "empilhavel": False,
        "descricao": "Selo de pronto da campanha: lacre verde com uma caneca. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 60},
        "cosmetico": {"encaixe": "selo", "visual": "caneca"},
    },
    "selo_ancora": {
        "nome": "Lacre da Âncora", "categoria": "cosmetico", "raridade": "raro", "empilhavel": False,
        "descricao": "Selo de pronto da campanha: lacre azul-petróleo com uma âncora. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 60},
        "cosmetico": {"encaixe": "selo", "visual": "ancora"},
    },
    "selo_runa": {
        "nome": "Lacre da Runa", "categoria": "cosmetico", "raridade": "epico", "empilhavel": False,
        "descricao": "Selo de pronto da campanha: lacre azul arcano com uma runa. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 60},
        "cosmetico": {"encaixe": "selo", "visual": "runa"},
    },
    "selo_ouro": {
        "nome": "Lacre de Ouro", "categoria": "cosmetico", "raridade": "lendario", "empilhavel": False,
        "descricao": "Selo de pronto da campanha: lacre dourado com uma coroa. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 80},
        "cosmetico": {"encaixe": "selo", "visual": "ouro"},
    },
    # Marcador no mapa (o seu “Você está aqui” nas cartas).
    "marcador_navio": {
        "nome": "Marcador Navio", "categoria": "cosmetico", "raridade": "raro", "empilhavel": False,
        "descricao": "Marcador do mapa: um pequeno navio no lugar do círculo. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 60},
        "cosmetico": {"encaixe": "marcador", "visual": "navio"},
    },
    "marcador_estrela": {
        "nome": "Marcador Estrela", "categoria": "cosmetico", "raridade": "epico", "empilhavel": False,
        "descricao": "Marcador do mapa: uma estrela de oito pontas. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 60},
        "cosmetico": {"encaixe": "marcador", "visual": "estrela"},
    },
    "marcador_chama": {
        "nome": "Marcador Chama", "categoria": "cosmetico", "raridade": "epico", "empilhavel": False,
        "descricao": "Marcador do mapa: uma chama acesa. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 60},
        "cosmetico": {"encaixe": "marcador", "visual": "chama"},
    },
    "marcador_caneca": {
        "nome": "Marcador Caneca", "categoria": "cosmetico", "raridade": "raro", "empilhavel": False,
        "descricao": "Marcador do mapa: uma caneca de taverna. Só visual; não muda nenhum número.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 60},
        "cosmetico": {"encaixe": "marcador", "visual": "caneca"},
    },
    "mesa_aura_dourada": {
        "nome": "Aura Dourada", "categoria": "cosmetico", "raridade": "raro", "empilhavel": False,
        "descricao": "Efeito da mesa: aura dourada quando os dados param. Só visual.",
        "origem": ["diamantes"], "mecanica": {}, "preco": {"diamantes": 60},
        "cosmetico": {"encaixe": "efeito", "visual": "aurea"},
    },
    # Recompensa da campanha em grupo A Grande Contenção (só história: o narrador usa; sem efeito no motor).
    "sino_de_bolso": {
        "nome": "Sino de Bolso", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Pequeno sino de bronze refundido com cinza da Maré. Tocado perto de onde alguém que você conheceu morreu, "
                     "o Eco dele responde a três perguntas sobre o que viu. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    # Recompensa da campanha em grupo O Leilão da Casa Ponteiro (só história: o narrador usa; sem efeito no motor).
    "mascara_de_lance": {
        "nome": "Máscara de Lance", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Máscara de baile da Casa Ponteiro, com um mostrador pequeno no lugar da boca. Usada numa festa, num "
                     "leilão ou num salão cheio, faz quem olha tomar você por um convidado esperado. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    # Recompensa da campanha em grupo A Caçada do Cervo de Vidro (só história: o narrador usa; sem efeito no motor).
    "apito_de_vidro": {
        "nome": "Apito de Vidro", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Apito feito de uma lasca do Cervo de Vidro. Soprado ao ar livre, deixa no chão um rastro de tinta "
                     "fresca que leva até o que o grupo procura, até a próxima chuva. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    # Recompensa da campanha em grupo O Cerco do Bastião Cinzento (só história: o narrador usa; sem efeito no motor).
    "flamula_bastiao": {
        "nome": "Flâmula do Bastião", "categoria": "especial", "raridade": "epico", "empilhavel": False,
        "descricao": "Tira do estandarte do Bastião Cinzento, com a borda chamuscada do último amanhecer do cerco. "
                     "Erguida diante de gente com medo, faz quem já ia fugir ficar mais uma cena. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    # Recompensas das campanhas em grupo da Fase C6 (só história: o narrador usa; sem efeito no motor).
    "martelo_absolvido": {
        "nome": "Martelo Absolvido", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "O martelo do Juiz-Mor, com o cabo rachado no dia em que a ré saiu livre. Batido na mesa diante de "
                     "uma acusação, faz todos na sala ouvirem a defesa até o fim. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    "ponteiro_da_meia_noite": {
        "nome": "Ponteiro da Meia-Noite", "categoria": "especial", "raridade": "lendario", "empilhavel": False,
        "descricao": "O último ponteiro da Escadaria das Doze Horas, frio como metal de poço. Segurado diante de alguém, "
                     "mostra ao herói a hora em que essa pessoa mais teve medo. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    # Recompensa da campanha em grupo da Fase C10 (só história: o narrador usa; sem efeito no motor).
    "cobertor_do_despertar": {
        "nome": "Cobertor do Despertar", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "O último cobertor da Caravana Lenta, com o fio cinza desfeito. Posto sobre alguém que dorme, "
                     "enfeitiçado ou desacordado, faz a pessoa acordar lembrando do próprio nome. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    "sininho_do_sineiro": {
        "nome": "Sininho do Sineiro", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "O sininho de bolso de Bento Badalo, com uma lasca de pedra presa na borda. Tocado diante de "
                     "alguém paralisado, preso ou enfeitiçado, faz a pessoa lembrar de se mexer. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    "segundo_livro_de_benedita": {
        "nome": "Segundo Livro de Benedita", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "O livro de contas escondido de Benedita Ábaco, com a marca do avô desenhada na capa e cinza "
                     "entre as páginas. Lido diante de um contrato ou de uma dívida, mostra o que foi apagado das "
                     "contas. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    "apito_de_turma": {
        "nome": "Apito de Turma", "categoria": "especial", "raridade": "incomum", "empilhavel": False,
        "descricao": "Apito de latão da Prova de Turma, com o nome de cada novato riscado em volta. Soprado num "
                     "aperto, chama um colega da turma para ajudar numa ação, mas o som entrega onde o grupo está. "
                     "Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    "insignia_calouro": {
        "nome": "Insígnia de Calouro Rachada", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Insígnia do Festival das Academias, rachada ao meio na final. Enquanto não se parte de vez, "
                     "a vontade de quem a usa aguenta mais, mas ele não pode recusar um desafio feito em público. "
                     "Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    "carta_em_branco": {
        "nome": "Carta em Branco", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Uma carta da Torre do Baralho que ninguém desenhou. Na mão de quem a guarda, parece sempre a carta que faltava; se ninguém a usar, volta numa noite qualquer como uma carta contra o grupo. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    "semente_domada": {
        "nome": "Semente Domada", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Uma semente do Avesso que parou de cobrar sozinha. Pulsa no peito quando alguém por perto mente sobre o que perdeu, e a Matriarca, se ainda viver, ouve quem a carrega. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    "medalha_devolvida": {
        "nome": "Medalha Devolvida", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Uma medalha da tropa da Sargenta Benvinda, devolvida e depois dada de presente. Enquanto está com alguém, os soldados que um dia foram abandonados reconhecem quem a carrega. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    "ampulheta_de_amalia": {
        "nome": "Ampulheta Partida de Amália", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Uma ampulheta rachada com os grãos que voltaram da fortaleza das Horas Vazias. Quem a vira lembra, por um instante, uma hora que nunca viveu. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    # O catálogo de itens é público (/api/itens) e o item aparece no cartão antes de jogar: a descrição não pode
    # entregar o chefe, a corrente nem o julgamento dos sinos (23/12).
    "sino_da_noite_longa": {
        "nome": "Sino da Noite Longa", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Um sino pequeno, de bronze rachado, trazido da noite mais longa de Vau das Candeias. Não toca quando sacudido: às vezes toca sozinho, uma vez, e quem passou aquela noite sabe por quê. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    "plano_em_sete_dobras": {
        "nome": "Plano em Sete Dobras", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "O plano do assalto à Bigorna de Mundos, dobrado sete vezes e cheio de anotações de quem voltou. Cada dobra lembra um papel que alguém cumpriu, e pesa mais quando alguém não voltou. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    "fuso_da_ultima_fiandeira": {
        "nome": "Fuso da Última Fiandeira", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "O fuso que Marta Lançadeira usou para tecer a fuga da Cidade Afundada do Novelo. Ainda gira sozinho quando um fio de alguém está para se soltar. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    "aldrava_do_patibulo": {
        "nome": "Aldrava do Patíbulo", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "A aldrava de ferro que Remígio Aldrava pregou na porta da cela dele, na Cadeia da Praça do Relento. Bate sozinha, uma vez, quando alguém por perto está para ser condenado sem culpa.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    "lume_do_viveiro": {
        "nome": "Lume do Viveiro", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Uma pena do Pavão de Tinta Escura presa num aro de vidro, que guarda um pouco da luz dos "
                     "lampiões do Vale do Anil. Erguido no escuro, acende uma luz morna que acalma bichos assustados. "
                     "Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    "sexta_lente_rachada": {
        "nome": "Sexta Lente Rachada", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Um caco da sexta lente do Rasgo, preso num aro de bronze, que ficou com os heróis depois da "
                     "noite no Observatório Partido. Olhando por ele, quem a segura lembra uma coisa que tinha "
                     "esquecido. Uma vez por aventura.",
        "origem": ["campanha_grupo"], "mecanica": {},
    },
    # Etapa 4 do plano de poderes. Poções por mundo (o Relento, a Aquarela e o Metrônomo).
    # Nota 91 (cartão 362): incomum, a Água cura mais que a Poção de Cura (comum, 2d4 + 2) e menos que a Poção de
    # Cura Maior (incomum, 4d4 + 4, só cura), porque também tira uma condição. Antes curava 2d4 + 2, igual à comum.
    "agua_relento": {
        "nome": "Água do Relento", "categoria": "consumivel", "raridade": "incomum", "empilhavel": True,
        "descricao": "Água de chuva recolhida no Relento: restaura 3d4 + 3 de vida e tira uma condição ruim.", "origem": ["loja"],
        "mecanica": {"cura": [3, 4, 3], "colateral": "limpa"},
    },
    "tonico_tinta": {
        "nome": "Tônico de Tinta", "categoria": "consumivel", "raridade": "raro", "empilhavel": True,
        "descricao": "Tinta da Aquarela que apaga o que pesa: remove todas as condições ruins.", "origem": ["loja"],
        "mecanica": {"cura": None, "colateral": "limpa_tudo"},
    },
    "elixir_bronze": {
        "nome": "Elixir de Bronze", "categoria": "consumivel", "raridade": "raro", "empilhavel": True,
        "descricao": "Gosto de relógio parado: recupera 1d4 + 2 de PE.", "origem": ["loja"],
        "mecanica": {"cura": None, "colateral": "pe"},
    },
    "bussola_mente": {
        "nome": "Bússola que Mente", "categoria": "especial", "raridade": "lendario", "empilhavel": False,
        "descricao": "Aponta para o que você mais quer, não para o norte. +1 num teste por dia; cada uso deixa uma marca, "
                     "e três marcas mudam a decisão final da saga.",
        "origem": ["historia"], "mecanica": {"uso": "bussola"},
    },
    "carta_respira": {
        "nome": "Carta que Respira", "categoria": "especial", "raridade": "lendario", "empilhavel": False,
        "descricao": "Mapa de papel que sobe e desce como um peito. Uma vez por ato, revela um lugar escondido do mapa.",
        "origem": ["historia"], "mecanica": {"uso": "carta"},
    },
    "mascara_cera": {
        "nome": "Máscara de Cera", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Cera morna que toma o rosto de alguém que você já viu. Manter o disfarce pede um teste de Enganação.",
        "origem": ["loja", "recompensa"], "mecanica": {"uso": "mascara"},
    },
    "chave_porteiro": {
        "nome": "Chave do Porteiro", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Chave de quem guarda as portas entre mundos. Abre uma porta trancada por missão, sem teste.",
        "origem": ["recompensa"], "mecanica": {"uso": "chave"},
    },
    # Os Quatro Mestres Antes do Ocaso, Ato VI: lembrança da saga, sem regra (a regra da chave é a do porteiro).
    "molho_quatro_torres": {
        "nome": "Molho das Quatro Torres", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Quatro dentes de chave de quatro torres, presos num aro de bronze: vento, brasa, relâmpago e pedra. "
                     "Não abre mais porta nenhuma, mas esquenta um pouco no fim de toda tarde.",
        "origem": ["historia"], "mecanica": {},
    },
    # A Companhia que Bebe a Terra, Ato VI: lembrança da saga, sem regra.
    "medalha_memoria_alheia": {
        "nome": "Medalha de Memória Alheia", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Medalha de bronze que o Diretor da Companhia da Seiva usava no peito, com a memória de um mineiro "
                     "morto dentro. Encostada na testa, mostra por um instante um pomar verde que nunca existiu no Cinzário.",
        "origem": ["historia"], "mecanica": {},
    },
    # O Pacto das Lanternas Acesas, Ato VI: lembrança da saga, sem regra.
    "vidro_lanterna_apagada": {
        "nome": "Vidro de Lanterna Apagada", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "O vidro de uma lanterna de Lanterna da Aquarela, sem cor nenhuma por dentro, com um nome gravado na "
                     "tampa. Contra a luz, às vezes, passa por ele um fio de cor que não estava lá.",
        "origem": ["historia"], "mecanica": {},
    },
    # A Legião que Ninguém Conta, Ato VI: lembrança da saga, sem regra.
    "plaqueta_sem_nome": {
        "nome": "Plaqueta Sem Nome", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "Uma plaqueta de piloto Sem-Hora, de lata, sem número e sem nome, do jeito que a República as fazia. "
                     "Quem a guarda risca nela, a ponta de faca, o nome de alguém que ninguém contou.",
        "origem": ["historia"], "mecanica": {},
    },
    # A Descida das Sete Cobranças, Ato VI: lembrança da saga, sem regra.
    "agulha_do_fundo": {
        "nome": "Agulha do Fundo", "categoria": "especial", "raridade": "raro", "empilhavel": False,
        "descricao": "A ponta da agulha da Bússola que Mente, que ficou no bolso depois do fundo do Poço do Avesso. "
                     "Não aponta para nada; só esquenta, de leve, quando alguém por perto quer muito uma coisa.",
        "origem": ["historia"], "mecanica": {},
    },
    "livro_caixa": {
        "nome": "Livro-Caixa", "categoria": "especial", "raridade": "epico", "empilhavel": False,
        "descricao": "As contas de alguém que devia demais. Uma vez por missão, revela o segredo de uma pessoa da cena.",
        "origem": ["historia"], "mecanica": {"uso": "livro"},
    },
    # Fase 1 do plano de conteúdo: livros de lore com regra, recompensas das Sagas 2 e 3.
    "diario_relojoeiro": {
        "nome": "Diário do Relojoeiro Mudo", "categoria": "livro", "raridade": "raro", "empilhavel": False,
        "descricao": "Ambrósio Escapo não fala, mas escreveu tudo: como cada engrenagem falha e onde cada inseto de bronze "
                     "é fraco. Uma vez por missão, ler o diário revela as resistências, fraquezas e o próximo golpe de um "
                     "adversário, sem teste.",
        "origem": ["historia"], "mecanica": {"uso": "diario"},
    },
    "manual_moldura": {
        "nome": "Manual da Moldura", "categoria": "livro", "raridade": "raro", "empilhavel": False,
        "descricao": "Caderno de aprendiz da Borra, com o que os pintores de Vitrália não ensinam: onde a pintura acaba e "
                     "a parede começa. Uma vez por missão, estudar o manual dá vantagem no próximo teste.",
        "origem": ["historia"], "mecanica": {"uso": "manual"},
    },
    "pertence_pessoal": {
        "nome": "um pertence pessoal", "categoria": "especial", "raridade": "comum", "empilhavel": False,
        "descricao": "Lembrança que acompanha o personagem desde a criação. Sem efeito mecânico.", "origem": ["criacao"],
        "mecanica": {},
    },
}

_DESCRICOES_ARMAS = {
    "arma": "Arma para o golpe de perto.",
    "distancia": "Arma para acertar de longe.",
    "escudo": "Escudo leve: soma à defesa quando equipado.",
}
_DESCRICOES_EXTRAS = {
    "manto_protecao": ("incomum", "Manto encantado: protege o corpo e a vontade."),
    "botas_elficas": ("incomum", "Botas encantadas que abafam os passos."),
    "luvas_ladrao": ("incomum", "Luvas encantadas que deixam os dedos leves."),
    "anel_resistencia_fogo": ("raro", "Anel encantado que protege do fogo."),
    "anel_cinza_negra": ("raro", "Cinza de um luto que não terminou, presa num aro escuro. Dá força ao golpe e não sai mais do dedo: "
                                 "a cada rodada de combate cobra um pouco de vida."),
    "saco_contador": ("incomum", "Bolsa de um contador do Mercado: por dentro é maior do que por fora, e ele nunca contou direito."),
    # Referências Fase 3 (Fase C7).
    "anel_resistencia_frio": ("raro", "Anel encantado que protege do frio."),
    "anel_resistencia_veneno": ("raro", "Anel encantado que protege do veneno."),
    "broche_anteparo": ("incomum", "Broche de latão com um escudo minúsculo gravado: a força pura bate nele e perde o fio."),
    "pingente_batedor": ("incomum", "Dente de fera preso num cordão de couro, usado pelos batedores do Cinzário para ler trilhas."),
    "lente_relojoeiro": ("incomum", "Lente de aro de bronze que os relojoeiros do Metrônomo prendem no olho para ver o que não encaixa."),
    "fita_da_promessa": ("incomum", "Fita de pano amarrada no pulso no dia de uma promessa. Enquanto não se desfaz, a vontade aguenta mais."),
}
# Itens lendários e de história: nunca na loja nem no kit inicial (só vêm da história).
_LENDARIOS = {"lamina_primeiro_rasgo": ("lendario", "Forjada quando a primeira fenda se abriu. Só aceita quem cumpriu um feito "
                                                    "e cresce com o dono: d8, d10 no nível 5, d12 no nível 11.")}
# Equipamento que só vem da história das sagas: raridade e descrição próprias, nunca na loja nem no kit.
_HISTORIA_SAGAS = {
    "gibao_borrao": ("raro", "Gibão costurado na Borra com linha embebida em tinta: o contorno de quem o veste borra no "
                             "escuro. Vantagem em Furtividade; ninguém leva a sério um vulto borrado (desvantagem em Intimidação)."),
    "lasca_brasa": ("raro", "Lasca da Brasa que Não Esfria, presa num engaste de ferro da Casa dos Herdeiros. Quem a "
                            "leva não sente o frio (resistência a frio), mas o peito brilha no escuro (desvantagem em Furtividade)."),
    "elmo_sem_rosto": ("raro", "Elmo de bronze escuro, forjado com o sino de uma aldeia queimada do Vale. A força pura "
                               "bate nele e perde o fio (resistência a energia), mas ninguém reconhece quem o usa "
                               "(desvantagem em Persuasão)."),
    "moldura_prende": ("raro", "Moldura de bolso do Ateliê do Ouvinte, presa a uma corrente. Quem a usa no pescoço mente "
                               "com a cara de um retrato (vantagem em Enganação), mas ela não solta mais e, a cada rodada "
                               "de combate, bebe um pouco da sua cor."),
}
_CAMPOS_MOTOR = ("slot", "categoria", "dado", "qtdDados", "dadoVersatil", "tipoDano", "propriedades", "bonusCA",
                 "tipoArmadura", "caBase", "agiMax", "forcaMin", "efeitos", "conjunto", "escala", "feito", "maestria")


_TIPO_ARMADURA = {"leve": "leve", "media": "média", "pesada": "pesada"}
# O efeito extra das poções que o cartão do item mostra (app/engine/world.py, consumable_effect).
_COLATERAL_VISIVEL = {"limpa": "tira uma condição ruim", "limpa_tudo": "tira todas as condições ruins"}
# Cartão 200 (R2): a descrição é frase de jogo; o crédito do SRD tem lugar próprio (rodapé e Loja).
_DESCRICOES_ARMADURA = {
    "leve": "Armadura leve: protege sem prender os movimentos.",
    "media": "Armadura média: protege mais, e a agilidade só ajuda até certo ponto.",
    "pesada": "Armadura pesada: a proteção vem toda dela, não da agilidade.",
}


def _from_equipment(entry: dict) -> dict:
    slot = entry["slot"]
    mecanica = {key: entry[key] for key in _CAMPOS_MOTOR if key in entry}
    if entry["id"] in _LENDARIOS:
        categoria = "arma"
        rar, descricao = _LENDARIOS[entry["id"]]
    elif entry["id"] in _HISTORIA_SAGAS:
        categoria = "acessorio" if slot == "acessorio" else "armadura"
        rar, descricao = _HISTORIA_SAGAS[entry["id"]]
    elif slot in {"arma", "distancia"}:
        categoria, descricao, rar = "arma", _DESCRICOES_ARMAS[slot], "comum"
    elif slot == "escudo":
        categoria, descricao, rar = "escudo", _DESCRICOES_ARMAS[slot], "comum"
    elif slot == "acessorio":
        rar, descricao = _DESCRICOES_EXTRAS.get(entry["id"], ("comum", "Acessório."))
        categoria = "acessorio"
    else:
        categoria = "armadura"
        if slot == "armadura":
            rar, descricao = "comum", _DESCRICOES_ARMADURA.get(entry["tipoArmadura"], "Armadura.")
        else:
            rar, descricao = _DESCRICOES_EXTRAS.get(entry["id"], ("comum", "Peça de armadura."))
    if entry.get("conjunto"):
        from app.engine.equipment import CONJUNTOS

        # A raridade marca a identidade da coleção (definida no conjunto), não multiplica números.
        conjunto = CONJUNTOS[entry["conjunto"]]
        rar = conjunto["raridade"]
        descricao = entry.get("descricao") or f"Peça do conjunto {conjunto['nome']}."
    so_historia = entry["id"] in _HISTORIA_SAGAS or (entry.get("conjunto") and CONJUNTOS[entry["conjunto"]].get("soHistoria"))
    saida = {
        "nome": entry["nome"],
        "categoria": categoria,
        "raridade": rar,
        "empilhavel": False,
        "descricao": descricao,
        "origem": ["historia"] if so_historia else ["kit", "loja"],
        "mecanica": mecanica,
        "forma": entry.get("forma", ""),
    }
    # Itens mágicos do SRD 5.2.1 (app/engine/itens_srd.py): raridade, descrição e origem próprias, e o rastreio.
    saida.update(entry.get("catalogo") or {})
    if entry.get("origem_srd"):
        saida["origem_srd"] = entry["origem_srd"]
    return saida


# Pergaminhos do SRD 5.2.1 (Etapa 4) que ainda não têm gravura própria: usam a de um pergaminho parecido.
ARTE_PROVISORIA_PERGAMINHO = {
    "magia_fagulha_vigilia": "pergaminhos/pergaminho-magia-clarao",
    "magia_golpe_certo": "pergaminhos/pergaminho-magia-adivinhacao",
    "magia_amparo": "pergaminhos/pergaminho-magia-barreira",
    "magia_gole_caldo": "pergaminhos/pergaminho-culinaria-wok",
    "magia_luzes_sinais": "pergaminhos/pergaminho-magia-ilusao",
    "magia_maos_oficio": "pergaminhos/pergaminho-engenho-bobina",
    "magia_sopro_mato": "pergaminhos/pergaminho-magia-metamorfose",
    # Lote M2 (círculo 1).
    "magia_esfera_furta_cor": "pergaminhos/pergaminho-magia-area-fogo",
    "magia_casaca_tinta": "pergaminhos/pergaminho-magia-barreira",
    "magia_bicho_companheiro": "pergaminhos/pergaminho-magia-metamorfose",
    "magia_sussurro_torto": "pergaminhos/pergaminho-magia-voz-doce",
    "magia_peso_ombro": "pergaminhos/pergaminho-rancor-maldicao",
    "magia_revide_rancor": "pergaminhos/pergaminho-rancor-maldicao",
    "magia_palavra_ergue": "pergaminhos/pergaminho-magia-cura-basica",
    "magia_halo_guarda": "pergaminhos/pergaminho-magia-barreira",
    "magia_tregua": "pergaminhos/pergaminho-fe-juizo",
    "magia_golpe_consagrado": "pergaminhos/pergaminho-fe-juizo",
    "magia_coragem_acesa": "pergaminhos/pergaminho-magia-cura-basica",
    "magia_gas_riso": "pergaminhos/pergaminho-magia-sopro-peste",
    "magia_golpe_espinho": "pergaminhos/pergaminho-magia-prender",
    "magia_po_vaga_lume": "pergaminhos/pergaminho-magia-clarao",
    "magia_leque_fogo": "pergaminhos/pergaminho-magia-area-fogo",
    "magia_folego_nevoa": "pergaminhos/pergaminho-magia-invisibilidade",
    "magia_ler_oculto": "pergaminhos/pergaminho-magia-adivinhacao",
    "magia_veu_tinta": "pergaminhos/pergaminho-magia-ilusao",
    "magia_criado_ninguem": "pergaminhos/pergaminho-magia-gravidade",
    "magia_despensa_limpa": "pergaminhos/pergaminho-culinaria-wok",
    "magia_pernas_lebre": "pergaminhos/pergaminho-magia-teleporte-curto",
    "magia_conversa_bicho": "pergaminhos/pergaminho-magia-voz-doce",
    # Lote M3 (círculo 2).
    "magia_talento_aceso": "pergaminhos/pergaminho-magia-clarao",
    "magia_sopro_empurra": "pergaminhos/pergaminho-aura-onda",
    "magia_laco_guarda": "pergaminhos/pergaminho-magia-barreira",
    "magia_cha_alivio": "pergaminhos/pergaminho-magia-cura-basica",
    "magia_chapa_brasa": "pergaminhos/pergaminho-magia-area-fogo",
    "magia_gume_desperto": "pergaminhos/pergaminho-engenho-bobina",
    "magia_animo_sereno": "pergaminhos/pergaminho-magia-cancao-ninar",
    "magia_facho_palido": "pergaminhos/pergaminho-fe-juizo",
    "magia_roda_cura": "pergaminhos/pergaminho-magia-cura-basica",
    "magia_golpe_aceso": "pergaminhos/pergaminho-fe-juizo",
    "magia_halito_fera": "pergaminhos/pergaminho-folego-dragao-trovao",
    "magia_lamina_brasa": "pergaminhos/pergaminho-magia-area-fogo",
    "magia_passo_sem_rastro": "pergaminhos/pergaminho-magia-invisibilidade",
    "magia_pe_no_ar": "pergaminhos/pergaminho-magia-gravidade",
    "magia_brasa_rolante": "pergaminhos/pergaminho-magia-area-fogo",
    "magia_agulha_mente": "pergaminhos/pergaminho-magia-ordem-mental",
    "magia_copias_tinta": "pergaminhos/pergaminho-magia-ilusao",
    "magia_veu_olhos": "pergaminhos/pergaminho-rancor-maldicao",
    "magia_zona_muda": "pergaminhos/pergaminho-magia-badalada",
    "magia_palavra_mansa": "pergaminhos/pergaminho-magia-voz-doce",
    "magia_breu": "pergaminhos/pergaminho-magia-invisibilidade",
    "magia_olhos_abertos": "pergaminhos/pergaminho-magia-adivinhacao",
    "magia_sumir_vista": "pergaminhos/pergaminho-magia-invisibilidade",
    "magia_tamanho_trocado": "pergaminhos/pergaminho-magia-metamorfose",
    "magia_chao_espinhos": "pergaminhos/pergaminho-magia-prender",
    "magia_rastro_achado": "pergaminhos/pergaminho-magia-adivinhacao",
    "magia_verdade_mostra": "pergaminhos/pergaminho-magia-ordem-mental",
    "magia_feicao_trocada": "pergaminhos/pergaminho-magia-metamorfose",
    "magia_recado_alado": "pergaminhos/pergaminho-magia-voz-doce",
    "magia_tranca_chave": "pergaminhos/pergaminho-magia-selamento",
    "magia_abrigo_dobrado": "pergaminhos/pergaminho-magia-teleporte-curto",
    "magia_lume_perene": "pergaminhos/pergaminho-magia-clarao",
    "magia_voz_prende": "pergaminhos/pergaminho-magia-cancao-ninar",
    # Lote M4 (círculo 3).
    "magia_parede_vento": "pergaminhos/pergaminho-aura-onda",
    "magia_colherada_roda": "pergaminhos/pergaminho-magia-cura-basica",
    "magia_marca_armada": "pergaminhos/pergaminho-magia-selamento",
    "magia_forro_isolante": "pergaminhos/pergaminho-magia-barreira",
    "magia_fio_esperanca": "pergaminhos/pergaminho-magia-clarao",
    "magia_circulo_cinza": "pergaminhos/pergaminho-magia-barreira",
    "magia_sopro_volta": "pergaminhos/pergaminho-magia-eco-dos-mortos",
    "magia_nuvem_raios": "pergaminhos/pergaminho-grimorio-relampago",
    "magia_corpo_nevoa": "pergaminhos/pergaminho-magia-invisibilidade",
    "magia_nevasca_curta": "pergaminhos/pergaminho-magia-prender",
    "magia_desfazer_no": "pergaminhos/pergaminho-magia-selamento",
    "magia_palavra_engolida": "pergaminhos/pergaminho-magia-badalada",
    "magia_espiral_prende": "pergaminhos/pergaminho-magia-ordem-mental",
    "magia_pavor_sangue": "pergaminhos/pergaminho-rancor-maldicao",
    "magia_matilha_chamada": "pergaminhos/pergaminho-magia-voz-doce",
    "magia_olho_distante": "pergaminhos/pergaminho-magia-adivinhacao",
    "magia_pes_agua": "pergaminhos/pergaminho-magia-gravidade",
    "magia_pedra_esconde": "pergaminhos/pergaminho-magia-invisibilidade",
    "magia_sol_bolso": "pergaminhos/pergaminho-magia-clarao",
}


def _pergaminhos() -> dict:
    """Um pergaminho por técnica de fonte "pergaminho": uso único na missão (decisão do Erick, 22/12/2026). Não ensina
    nada: técnica só se aprende na Árvore. Quem resolve a leitura é app/engine/pergaminhos.py."""
    from app.techniques import TECNICAS

    saida = {}
    for tecnica in TECNICAS.values():
        if tecnica["fonte"] != "pergaminho":
            continue
        key = "pergaminho_" + tecnica["id"]
        saida[key] = {
            "id": key, "nome": f"Pergaminho: {tecnica['nome']}", "categoria": "livro",
            "raridade": "incomum" if tecnica["circulo"] <= 1 else "raro", "empilhavel": True,
            "descricao": "Uso único em missão: leia para disparar a técnica uma vez, sem gastar PE e mesmo sem "
                         "conhecê-la. Depois de lido, some da mochila.",
            "origem": ["loja", "recompensa"], "mecanica": {"conjura": tecnica["id"]},
            "origem_srd": "magic-items:spell-scroll",
        }
        if tecnica["id"] in ARTE_PROVISORIA_PERGAMINHO:
            saida[key]["arte"] = ARTE_PROVISORIA_PERGAMINHO[tecnica["id"]]
    saida.update(_pergaminhos_de_heranca())
    return saida


# Gravura provisória do pergaminho de herança: a de um pergaminho já existente da mesma Via (no item, fora da primeira
# tela, como ARTE_PROVISORIA_PERGAMINHO). Energia e Qualquer Via usam a do pergaminho de clarão.
ARTE_PERGAMINHO_HERANCA = {
    "folego_interior": "pergaminhos/pergaminho-folego-dragao-trovao", "aura": "pergaminhos/pergaminho-aura-onda",
    "grimorio": "pergaminhos/pergaminho-grimorio-relampago", "transmutacao": "pergaminhos/pergaminho-trans-corrosao",
    "rancor": "pergaminhos/pergaminho-rancor-maldicao", "fe": "pergaminhos/pergaminho-fe-juizo",
    "engenho": "pergaminhos/pergaminho-engenho-bobina", "sangue": "pergaminhos/pergaminho-sangue-frenesi",
    "culinaria": "pergaminhos/pergaminho-culinaria-wok",
}
ARTE_PERGAMINHO_HERANCA_PADRAO = "pergaminhos/pergaminho-magia-clarao"


def _pergaminhos_de_heranca() -> dict:
    """Árvore A1 (PR3): a técnica que o herói já sabia e não coube no teto da migração vira este pergaminho. A da
    trilha da Via espera em `arvore.pergaminhosGuardados`; a que veio de pergaminho vai direto para a mochila. Nunca é
    vendido nem sorteado: só nasce da herança e, estudado, acende o nó sem ponto."""
    from app.arvore import PREFIXO_PERGAMINHO_HERANCA
    from app.techniques import TECNICAS

    saida = {}
    for tecnica in TECNICAS.values():
        key = PREFIXO_PERGAMINHO_HERANCA + tecnica["id"]
        saida[key] = {
            "id": key, "nome": f"Pergaminho de herança: {tecnica['nome']}", "categoria": "livro",
            "raridade": "incomum" if tecnica["circulo"] <= 1 else "raro", "empilhavel": False,
            "descricao": "O que você já sabia antes da Árvore. Estudar devolve a técnica à sua Árvore, sem gastar ponto.",
            "origem": ["heranca"], "mecanica": {"ensina": tecnica["id"], "heranca": True},
            "arte": ARTE_PERGAMINHO_HERANCA.get(tecnica["via"], ARTE_PERGAMINHO_HERANCA_PADRAO),
        }
    return saida


def _build() -> dict:
    catalog = {}
    for key, entry in EQUIPMENT.items():
        catalog[key] = {"id": key, **_from_equipment(entry)}
    for key, entry in _EXTRAS.items():
        catalog[key] = {"id": key, **entry}
    from app.engine import itens_srd, itens_srd_aventura, itens_srd_epicos, itens_srd_frascos, itens_srd_raros

    for key, entry in {**itens_srd.CONSUMIVEIS, **itens_srd_raros.CONSUMIVEIS, **itens_srd_epicos.CONSUMIVEIS,
                       **itens_srd_epicos.LIVROS, **itens_srd_frascos.CONSUMIVEIS, **itens_srd_aventura.ITENS}.items():
        catalog[key] = {"id": key, **entry}
    for key, srd in {**itens_srd.JA_EXISTEM, **itens_srd_raros.JA_EXISTEM, **itens_srd_epicos.JA_EXISTEM}.items():
        if key in catalog:
            catalog[key]["origem_srd"] = f"magic-items:{srd}"
    catalog.update(_pergaminhos())
    catalog.update(_reliquias())
    return catalog


SETE_PORTAS = ("Primeira", "Segunda", "Terceira", "Quarta", "Quinta", "Sexta", "Sétima")


def _reliquias() -> dict:
    """As Sete Portas: sete relíquias espalhadas pelas sagas. Com todas, um pedido no ato final."""
    return {
        f"porta_{n}": {
            "id": f"porta_{n}", "nome": f"{nome} Porta", "categoria": "reliquia", "raridade": "mitico", "empilhavel": False,
            "descricao": f"Uma das Sete Portas: uma maçaneta fria que abre para um mundo. Esta é a {nome.lower()}. "
                         "Juntas, as sete concedem um pedido no ato final de uma saga.",
            "origem": ["historia"], "mecanica": {"reliquia": "sete_portas"},
        }
        for n, nome in enumerate(SETE_PORTAS, start=1)
    }


def portas_reunidas(inventario: list | None) -> int:
    """Quantas das Sete Portas estão na mochila (contador da ficha e da saga)."""
    ids = {descrever(nome)["id"] for nome in inventario or []}
    return sum(1 for n in range(1, 8) if f"porta_{n}" in ids)


ITEMS = _build()
_POR_NOME = {" ".join(item["nome"].casefold().split()): key for key, item in ITEMS.items()}
# Nomes antigos (revisão de nomes, docs/poderes.md): mochilas salvas com o nome velho continuam valendo.
NOMES_ANTIGOS = {"Pergaminho: Onda de Aura": "pergaminho_aura_onda"}
for _antigo, _key in NOMES_ANTIGOS.items():
    _POR_NOME.setdefault(" ".join(_antigo.casefold().split()), _key)


def _erros_do_frasco(mecanica: dict) -> list[str]:
    """Frasco e veneno (Etapa 2, Parte B): os mesmos campos e tetos do uso por missão."""
    from app.engine.effects import CAMPOS_USO, _erros_do_que_faz

    from app.engine.math import SKILLS

    erros = [f"oficio: perícia desconhecida {p}" for p in mecanica.get("oficio") or [] if p not in SKILLS]
    for campo in ("arremesso", "lamina", "copo"):
        efeito = mecanica.get(campo)
        if efeito is None:
            continue
        extras = set(efeito) - CAMPOS_USO - {"contra", "precisa", "verdade"}
        erros.extend(_erros_do_que_faz(efeito) + ([f"{campo}: campos desconhecidos {sorted(extras)}"] if extras else []))
    return erros


def validar_catalogo(catalog: dict | None = None) -> list[str]:
    """Erros do catálogo (lista vazia = válido). Rodado nos testes e na carga do módulo."""
    erros = []
    for key, item in (catalog or ITEMS).items():
        if item.get("id") != key:
            erros.append(f"{key}: id diferente da chave")
        if item.get("raridade") not in RARIDADE_IDS:
            erros.append(f"{key}: raridade inválida")
        categoria = item.get("categoria")
        if categoria not in CATEGORIAS:
            erros.append(f"{key}: categoria inválida")
            continue
        permitidos = CAMPOS_MECANICOS.get(categoria)
        if permitidos is None:
            erros.append(f"{key}: categoria {categoria} ainda sem efeitos no motor")
            continue
        extras = set(item.get("mecanica") or {}) - permitidos
        if extras:
            erros.append(f"{key}: campos mecânicos sem regra no motor: {sorted(extras)}")
        from app.engine.effects import validar_efeito

        for efeito in (item.get("mecanica") or {}).get("efeitos") or []:
            erros.extend(f"{key}: {erro}" for erro in validar_efeito(efeito))
        erros.extend(f"{key}: {erro}" for erro in _erros_do_frasco(item.get("mecanica") or {}))
        conjunto = (item.get("mecanica") or {}).get("conjunto")
        if conjunto:
            from app.engine.equipment import CONJUNTOS

            if conjunto not in CONJUNTOS:
                erros.append(f"{key}: conjunto desconhecido")
    from app.engine.equipment import CONJUNTOS, pecas_do_conjunto, vestivel_por

    for conjunto_id, conjunto in CONJUNTOS.items():
        if conjunto.get("raridade") not in RARIDADE_IDS:
            erros.append(f"conjunto {conjunto_id}: raridade inválida")
        pensado = conjunto.get("pensadoPara") or []
        if not pensado or set(pensado) - set(vestivel_por(conjunto_id)):
            erros.append(f"conjunto {conjunto_id}: classe de destino não consegue vestir o conjunto inteiro")
        slots = [peca["slot"] for peca in pecas_do_conjunto(conjunto_id)]
        if len(slots) != len(set(slots)):
            erros.append(f"conjunto {conjunto_id}: duas peças no mesmo espaço")
        for limiar, efeitos in conjunto["bonus"].items():
            if limiar > len(slots):
                erros.append(f"conjunto {conjunto_id}: bônus de {limiar} peças, mas o conjunto tem {len(slots)}")
            for efeito in efeitos:
                erros.extend(f"conjunto {conjunto_id}: {erro}" for erro in validar_efeito(efeito))
        if not str(item.get("nome") or "").strip():
            erros.append(f"{key}: sem nome")
    for key, item in (catalog or ITEMS).items():
        if item.get("categoria") != "cosmetico":
            if item.get("cosmetico") or (item.get("preco") or {}).get("diamantes"):
                erros.append(f"{key}: só cosmético tem preço em Diamantes")
            continue
        info = item.get("cosmetico") or {}
        if info.get("encaixe") not in ENCAIXES_MESA:
            erros.append(f"{key}: encaixe de cosmético inválido")
        if not str(info.get("visual") or "").strip() or info.get("visual") in VISUAIS_GRATIS.get(info.get("encaixe"), ()):
            erros.append(f"{key}: visual inválido (vazio ou igual a um grátis)")
        preco = int((item.get("preco") or {}).get("diamantes") or 0)
        if item.get("exclusivo"):
            if preco:
                erros.append(f"{key}: cosmético exclusivo não se vende por Diamantes")
        elif preco <= 0:
            erros.append(f"{key}: cosmético sem preço em Diamantes")
        if item.get("mecanica"):
            erros.append(f"{key}: cosmético não pode ter efeito mecânico")
    return erros


_ERROS = validar_catalogo()
if _ERROS:  # catálogo inválido não sobe
    raise ValueError("Catálogo de itens inválido: " + "; ".join(_ERROS))


def item_por_id(key: str) -> dict | None:
    item = ITEMS.get(str(key or ""))
    return dict(item) if item else None


def id_por_nome(nome: object) -> str:
    """Id permanente a partir do nome guardado na mochila (inclui apelidos antigos)."""
    texto = " ".join(str(nome or "").casefold().split())
    return _POR_NOME.get(texto) or equipment_id(texto) or ""


# Fase 1e (decisão 2 da Sasa, 18/12): os três lendários que a Cicatriz do Multiverso (rank E, começo do jogo) entrega
# viram épicos nas recompensas de agora em diante, com o mesmo item e o mesmo efeito. Quem já ganhou mantém o item,
# o efeito e a raridade: o catálogo segue lendário, e o herói que ganhou depois da regra guarda o id na ficha em
# CAMPO_HISTORIA_EPICA, que a mochila mostra como épico. O Ponteiro da Meia-Noite segue lendário e as Portas, míticas.
LENDARIOS_DA_CICATRIZ = ("carta_respira", "bussola_mente", "lamina_primeiro_rasgo")
CAMPO_HISTORIA_EPICA = "historiaEpica"


def historia_epica(sheet: dict | None) -> set[str]:
    """Os ids dos lendários da Cicatriz que este herói ganhou já como épicos (vazio para quem ganhou antes)."""
    valor = (sheet or {}).get(CAMPO_HISTORIA_EPICA) if isinstance(sheet, dict) else None
    return {str(x) for x in valor} if isinstance(valor, list) else set()


def como_epico_de_historia(linha: dict, ids: set[str] | None) -> dict:
    """A linha da tela com a raridade épica, quando o item é um lendário da Cicatriz ganho depois da Fase 1e."""
    if not ids or linha.get("id") not in ids:
        return linha
    epico = next(item for item in RARIDADES if item["id"] == "epico")
    return {**linha, "raridade": "epico", "raridadeNome": epico["nome"], "ordemRaridade": epico["ordem"]}


def raridade(key: str) -> dict:
    rid = (ITEMS.get(key) or {}).get("raridade") or "comum"
    return next(item for item in RARIDADES if item["id"] == rid)


def descrever(nome: object) -> dict:
    """Ficha pública de um item da mochila; nomes sem cadastro viram item especial sem efeito."""
    key = id_por_nome(nome)
    item = ITEMS.get(key)
    if item is None:
        return {"id": "", "nome": str(nome), "categoria": "especial", "categoriaNome": CATEGORIAS["especial"],
                "raridade": "comum", "raridadeNome": "Comum", "descricao": "Item narrativo, sem efeito mecânico."}
    rar = raridade(key)
    # `arte`: gravura de item que não está em static/arte-ia.js (os épicos), para não pesar na primeira tela.
    return {
        "id": key, "nome": str(nome), "categoria": item["categoria"], "categoriaNome": CATEGORIAS[item["categoria"]],
        "raridade": rar["id"], "raridadeNome": rar["nome"], "descricao": item["descricao"],
        **({"arte": item["arte"]} if item.get("arte") else {}),
    }


def catalogo_publico() -> dict:
    return {
        "raridades": [dict(item) for item in RARIDADES],
        "categorias": [{"id": key, "nome": nome} for key, nome in CATEGORIAS.items()],
        "itens": [
            # `origem_srd` (rastreio do SRD 5.2.1, docs/srd52-comparacao.md) fica no servidor.
            {key: value for key, value in item.items() if key != "origem_srd"} | {"raridadeNome": raridade(item["id"])["nome"]}
            for item in ITEMS.values()
        ],
        # Nomes antigos que ainda podem estar nas mochilas (ex.: "uma lâmina gasta").
        "apelidos": {apelido: key for apelido, key in ALIASES.items() if key in ITEMS},
    }


def cosmeticos_da_mesa() -> list[dict]:
    """Cosméticos premium da mesa de dados, na ordem do catálogo."""
    return [dict(item) for item in ITEMS.values() if item["categoria"] == "cosmetico" and item.get("cosmetico")]


# ------------------------------------------------------------------ ficha completa para a tela
# Grupos do filtro da mochila: saem do espaço de equipar (a categoria do catálogo junta elmo,
# botas e manto em "armadura", o que confunde quem procura uma arma ou uma roupa).
GRUPOS = (
    ("armas", "Armas"),
    ("vestes", "Armaduras e vestes"),
    ("acessorios", "Acessórios"),
    ("consumiveis", "Consumíveis"),
    ("pergaminhos", "Pergaminhos"),
    ("outros", "Outros"),
)
_GRUPO_POR_SLOT = {"arma": "armas", "distancia": "armas", "escudo": "vestes", "armadura": "vestes", "cabeca": "vestes",
                   "maos": "vestes", "pes": "vestes", "manto": "vestes", "acessorio": "acessorios"}
# Gênero (filtro fino da loja e da mochila): sai do espaço e do tipo da arma, nunca de texto livre.
GENEROS = (
    ("espadas", "Espadas e lâminas"),
    ("machados", "Machados e maças"),
    ("hastes", "Lanças e hastes"),
    ("cajados", "Cajados"),
    ("distancia", "Arcos, bestas e fundas"),
    ("escudos", "Escudos"),
    ("peitorais", "Peitorais"),
    ("cabeca", "Capacetes e chapéus"),
    ("maos", "Luvas"),
    ("pes", "Botas"),
    ("mantos", "Mantos"),
    ("acessorios", "Acessórios"),
)
_GENERO_POR_SLOT = {"distancia": "distancia", "escudo": "escudos", "armadura": "peitorais", "cabeca": "cabeca",
                    "maos": "maos", "pes": "pes", "manto": "mantos", "acessorio": "acessorios"}


# Etapa 2, Parte A: armas de haste e de arremesso longo; machados e martelos que não são contundentes.
_HASTES = {"lanca", "azagaia", "tridente", "pique", "alabarda", "lamina_haste", "chicote"}
_MACHADOS = {"machadinha", "machado_batalha", "maca_estrela", "picareta_guerra"}


def genero(item_id: str, mecanica: dict) -> str:
    slot = mecanica.get("slot") or ""
    if slot != "arma":
        return _GENERO_POR_SLOT.get(slot, "")
    if item_id == "bordao":
        return "cajados"
    if item_id in _HASTES or "alcance" in (mecanica.get("propriedades") or []):
        return "hastes"
    if item_id in _MACHADOS:
        return "machados"
    if item_id.startswith("machado") or mecanica.get("tipoDano") == "contundente":
        return "machados"
    return "espadas"


PROPRIEDADES = {"versatil": "Versátil", "duas_maos": "Duas mãos", "pesada": "Pesada", "acuidade": "Acuidade",
                "leve": "Leve", "arremesso": "Arremesso", "municao": "Munição",
                # Etapa 2, Parte A: Alcance golpeia da zona perto; Recarga é só texto (uma ação por mensagem).
                "alcance": "Alcance", "recarga": "Recarga"}
_CATEGORIA_ARMA = {"simples": "simples", "marcial": "marciais"}


def _nome_conjunto(conjunto_id: str) -> str:
    from app.engine.equipment import CONJUNTOS

    return CONJUNTOS[conjunto_id]["nome"] if conjunto_id in CONJUNTOS else ""


def _requisitos(mec: dict) -> list[tuple[str, str]]:
    """(chave, texto) de cada requisito do item; a chave é a de equipment.requisito_atendido."""
    slot = mec.get("slot") or ""
    requisitos = []
    if slot in {"arma", "distancia"}:
        requisitos.append(("arma", "Proficiência em armas " + _CATEGORIA_ARMA.get(mec.get("categoria") or "simples", "simples")))
    if mec.get("tipoArmadura") in _TIPO_ARMADURA:
        requisitos.append(("armadura", f"Proficiência em armadura {_TIPO_ARMADURA[mec['tipoArmadura']]}"))
    if slot == "escudo":
        requisitos.append(("escudo", "Proficiência com escudos"))
    if mec.get("forcaMin"):
        requisitos.append(("forca", f"Força {mec['forcaMin']}"))
    if mec.get("ensina"):
        requisitos.append(("ensina", "Mesma Via da técnica e círculo permitido pelo nível"))
    if mec.get("conjura"):
        requisitos.append(("conjura", "Nenhum: qualquer herói lê, menos quem tem o traço Nulo"))
    return requisitos


_SUFIXO_REQUISITO = {True: " (você tem)", False: " (você não tem)", None: ""}


def marcar_requisitos(nome: object, class_id: str = "", attributes: dict | None = None, sheet: dict | None = None) -> list[dict]:
    """Requisitos do item com "ok": True/False se a ficha atende (None quando não depende da ficha),
    e o texto já dizendo "(você tem)" ou "(você não tem)".

    É o que responde "minha classe usa isso?" no detalhe da mochila e da loja.
    """
    from app.engine.equipment import EQUIPMENT, requisito_atendido

    info = descrever(nome)
    peca = EQUIPMENT.get(info["id"])
    mec = (ITEMS.get(info["id"]) or {}).get("mecanica") or {}
    marcados = []
    for chave, texto in _requisitos(mec):
        ok = requisito_atendido(peca, chave, class_id, attributes) if peca else None
        if chave == "ensina" and sheet is not None:
            # Fase 1d (pergaminho): avisa quando a Via do herói não aprende a técnica, com o motivo do motor.
            from app.techniques import TECNICAS, requisito_para_aprender

            motivo = requisito_para_aprender(TECNICAS[mec["ensina"]], sheet)
            marcados.append({"texto": texto + (f" (você não tem: {motivo.rstrip('.')})" if motivo else " (você tem)"), "ok": not motivo})
            continue
        if chave == "conjura" and sheet is not None:
            marcados.append({"texto": texto, "ok": sheet.get("traco") != "nulo"})
            continue
        marcados.append({"texto": texto + _SUFIXO_REQUISITO[ok], "ok": ok})
    return marcados


def _atributos_do_pergaminho(tid: str) -> list[dict]:
    """O que o pergaminho de uso único dispara e o preço de ler (nenhum PE)."""
    import re

    from app.techniques import TECNICAS, publica

    tecnica = publica(TECNICAS[tid])
    # O custo em PE da técnica não vale para o papel: sai do texto do efeito.
    efeito = re.sub(r"\s*\(\d+ PE\)|\s*O PE é gasto[^.]*\.", "", tecnica["efeito"])
    uso = "Uma vez, em missão. Não gasta PE e não ensina a técnica"
    if tecnica["modo"] == "reacao":
        uso = "Uma vez, em missão: lido, fica pronto e dispara sozinho no momento certo. Não gasta PE e não ensina a técnica"
    return [{"rotulo": "Dispara", "valor": f"{tecnica['nome']} ({tecnica['viaNome']}, círculo {tecnica['circulo']}): {efeito}"},
            {"rotulo": "Uso", "valor": uso}]


def detalhar(nome: object) -> dict:
    """Tudo o que a tela mostra de um item, montado num lugar só (mochila, espaço, baú, comparação).

    Só dados que existem no catálogo e no motor; o navegador não formata número de regra.
    """
    from app.engine.effects import descrever_efeito
    from app.engine.equipment import SLOT_NAMES

    info = descrever(nome)
    item = ITEMS.get(info["id"]) or {}
    mec = item.get("mecanica") or {}
    slot = mec.get("slot") or ""
    atributos = []
    if mec.get("dado"):
        qtd = int(mec.get("qtdDados") or 1)
        texto = f"{qtd if qtd > 1 else ''}d{mec['dado']} {mec.get('tipoDano', '')}".strip()
        if mec.get("dadoVersatil"):
            texto += f" (d{mec['dadoVersatil']} com as duas mãos)"
        if mec.get("escala"):
            # Cartão 443: a arma que sobe com o herói rola d10 no nível 5 e d12 no 11 (combat._equipped_weapon_profile);
            # o cartão dizia só o d8 do começo.
            texto += " (d10 a partir do nível 5, d12 a partir do 11)"
        atributos.append({"rotulo": "Dano", "valor": texto})
    if mec.get("maestria"):
        from app.engine.maestria import MAESTRIAS

        maestria = MAESTRIAS[mec["maestria"]]
        atributos.append({"rotulo": "Maestria", "valor": f"{maestria['nome']}: {maestria['regra']}"})
    if mec.get("caBase"):
        agi = "sem Agilidade" if mec.get("agiMax") == 0 else ("+ Agilidade" if mec.get("agiMax") is None else f"+ Agilidade (até +{mec['agiMax']})")
        atributos.append({"rotulo": "Defesa", "valor": f"{mec['caBase']} {agi}"})
        atributos.append({"rotulo": "Armadura", "valor": _TIPO_ARMADURA.get(mec.get("tipoArmadura"), str(mec.get("tipoArmadura")))})
    if mec.get("bonusCA"):
        atributos.append({"rotulo": "Defesa", "valor": f"+{mec['bonusCA']}"})
    if mec.get("cura"):
        qtd, faces, extra = mec["cura"]
        atributos.append({"rotulo": "Cura", "valor": f"{qtd}d{faces} + {extra}"})
    if mec.get("colateral") in _COLATERAL_VISIVEL:
        # Nota 91 (cartão 362): o que a poção faz além de curar aparece no cartão; sem isso a Água do Relento
        # (incomum) se lia igual à Poção de Cura (comum).
        atributos.append({"rotulo": "Condições", "valor": _COLATERAL_VISIVEL[mec["colateral"]]})
    if mec.get("conjura"):
        atributos.extend(_atributos_do_pergaminho(mec["conjura"]))
    if mec.get("ensina"):
        from app.techniques import TECNICAS, publica

        tecnica = publica(TECNICAS[mec["ensina"]])
        atributos.append({"rotulo": "Ensina", "valor": f"{tecnica['nome']} ({tecnica['viaNome']}, círculo {tecnica['circulo']}): {tecnica['efeito']}"})
        from app.techniques import custo_pe

        # Fase 1d (pergaminho): o custo de PE no detalhe; a reserva marcial paga 1 PE quando o custo base difere.
        base = custo_pe(int(TECNICAS[mec["ensina"]]["circulo"]))
        marcial = custo_pe(int(TECNICAS[mec["ensina"]]["circulo"]), "marcial")
        custo = f"{base} PE" if base else "não gasta PE"
        if base and marcial != base:
            custo += f" (reserva marcial: {marcial} PE)"
        atributos.append({"rotulo": "Custo", "valor": custo})
    requisitos = [texto for _chave, texto in _requisitos(mec)]
    categoria = info["categoria"]
    grupo = _GRUPO_POR_SLOT.get(slot) or {"consumivel": "consumiveis", "livro": "pergaminhos"}.get(categoria, "outros")
    return {
        **info,
        "ordemRaridade": raridade(info["id"])["ordem"] if info["id"] else 1,
        "slot": slot,
        "slotNome": SLOT_NAMES.get(slot, ""),
        "grupo": grupo,
        "genero": genero(info["id"], mec),
        "tipoDano": mec.get("tipoDano", ""),
        "tipoArmadura": mec.get("tipoArmadura", ""),
        "duasMaos": "duas_maos" in (mec.get("propriedades") or []),
        "atributos": atributos,
        "propriedades": [PROPRIEDADES.get(p, p) for p in mec.get("propriedades") or []],
        "efeitosTexto": [descrever_efeito(e) for e in mec.get("efeitos") or []],
        "requisitos": requisitos,
        "conjunto": mec.get("conjunto", ""),
        "conjuntoNome": _nome_conjunto(mec.get("conjunto", "")),
        "forma": item.get("forma", ""),
        "visual": item.get("visual", ""),
    }
