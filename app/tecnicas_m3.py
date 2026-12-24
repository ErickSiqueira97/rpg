"""SRD 5.2.1, Etapa 4, Lote M3: as magias de círculo 2 como técnicas (tabela aprovada pelo Erick em 16/12).

Mesmas decisões dos Lotes M1 e M2: a magia que cabe numa Via entra na trilha dela (fonte "via"); as outras viram
pergaminho, juntando as parecidas (a primeira em ``origem_srd``, as outras em ``juntaSrd``). Ficaram de fora
find-steed (montaria) e gentle-repose (conservar um corpo). As regras novas que estas técnicas pedem ao motor
estão em app/engine/magias_m3.py. Chaves novas do efeito:

- ataque: ``raios`` (Riscos de Brasa: três ataques, cada um com a sua rolagem); ``contra`` (só contra esses tipos
  de criatura: Chapa em Brasa); ``aoAcertar.arde`` (dano por rodada no alvo atingido).
- condição: ``contra`` (Nó na Garganta, só humanoides) e ``condicaoEscolhida`` (Véu nos Olhos: cego ou surdo).
- área: ``semSalvar`` (pega sem salvaguarda), ``zonaFere`` (a zona fere de novo a cada rodada, com concentração),
  ``empurra`` (quem falha é jogado longe), ``esconde`` (Breu: você fica Escondido) e ``arde`` (dano por rodada em
  quem falha: Agulha na Mente).
- utilidade: os estados ``armaLume``, ``turvo``, ``casca``, ``talento``, ``laco``, ``gume``, ``semRastro``,
  ``copias``, ``sumir``, ``tamanho``, ``noAr`` e ``olhos``; ``contraInimigo`` (a outra forma da magia, num inimigo
  citado: Pé no Ar, Tamanho Trocado e Ânimo Sereno); ``abrigo`` (Abrigo Dobrado); e os auxílios ``animo``,
  ``cura_roda``, ``alivio`` e ``sereno``.
"""

from __future__ import annotations

# Trilha das Vias: uma técnica de círculo 2 por Via, desbloqueada pela progressão.
TRILHA_M3 = [
    {"id": "aura_brado_racha", "nome": "Brado que Racha", "via": "aura", "circulo": 2, "modo": "area", "dano": "trovao",
     "efeito": {"alvos": 3, "salvar": "vigor", "dados": [3, 8]}, "origem_srd": "spells:shatter",
     "descricao": "Área, até 3 alvos: 3d8 + bônus, dano de trovão; resistência de Vigor reduz à metade."},
    {"id": "culinaria_caldo_animo", "nome": "Caldo de Ânimo", "via": "culinaria", "circulo": 2, "modo": "utilidade",
     "dano": "", "efeito": {"auxilio": "animo", "valor": 5, "descricao": "um caldo quente que dá fôlego"},
     "origem_srd": "spells:aid",
     "descricao": "5 PV temporários em você e, na campanha em grupo, em até 2 aliados na mesma frente."},
    {"id": "engenho_rede_arame", "nome": "Rede de Arame", "via": "engenho", "circulo": 2, "modo": "area", "dano": "",
     "efeito": {"alvos": 3, "salvar": "agilidade", "semDano": True, "condicao": "contido", "rodadas": 3, "sair": "forca"},
     "origem_srd": "spells:web",
     "descricao": "Concentração, área, até 3 alvos, sem dano: Agilidade ou fica Contido até vencer Força (no máximo "
                  "3 rodadas)."},
    {"id": "fe_arma_lume", "nome": "Arma do Lume", "via": "fe", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"armaLume": {"rodadas": 10, "dado": 8, "tipo": "energia"}, "descricao": "uma arma de luz flutua ao seu lado"},
     "origem_srd": "spells:spiritual-weapon",
     "descricao": "Concentração, 10 rodadas: uma arma de luz luta ao seu lado e ataca um inimigo a cada rodada "
                  "(1d8 + bônus, dano de energia)."},
    {"id": "folego_corpo_turvo", "nome": "Corpo Turvo", "via": "folego_interior", "circulo": 2, "modo": "utilidade",
     "dano": "", "efeito": {"turvo": {"rodadas": 10}, "descricao": "o contorno do corpo treme e borra"},
     "origem_srd": "spells:blur",
     "descricao": "Concentração, 10 rodadas: quem ataca você tem desvantagem."},
    {"id": "grimorio_riscos_brasa", "nome": "Riscos de Brasa", "via": "grimorio", "circulo": 2, "modo": "ataque",
     "dano": "fogo", "efeito": {"raios": 3, "dados": [2, 6]}, "origem_srd": "spells:scorching-ray",
     "descricao": "Três riscos de fogo, cada um com o seu ataque: 2d6 + bônus, dano de fogo, em cada acerto."},
    {"id": "rancor_no_garganta", "nome": "Nó na Garganta", "via": "rancor", "circulo": 2, "modo": "condicao", "dano": "",
     "efeito": {"condicao": "paralisado", "rodadas": 3, "salvar": "essencia", "sair": "essencia", "contra": ["humanoide"]},
     "origem_srd": "spells:hold-person",
     "descricao": "Concentração, só em humanoides: Essência ou fica Paralisado até vencer Essência (no máximo 3 rodadas)."},
    {"id": "sangue_sangria_lenta", "nome": "Sangria Lenta", "via": "sangue", "circulo": 2, "modo": "condicao", "dano": "",
     "efeito": {"condicao": "enfraquecido", "rodadas": 10, "salvar": "vigor", "sair": "vigor"},
     "origem_srd": "spells:ray-of-enfeeblement",
     "descricao": "Concentração: Vigor ou fica Enfraquecido (desvantagem nos ataques) até vencer Vigor (no máximo "
                  "10 rodadas)."},
    {"id": "trans_casca_cerne", "nome": "Casca de Cerne", "via": "transmutacao", "circulo": 2, "modo": "utilidade",
     "dano": "", "efeito": {"casca": {"ca": 2}, "descricao": "a pele endurece como casca de árvore"},
     "origem_srd": "spells:barkskin",
     "descricao": "+2 na defesa até o fim do combate, sem concentração."},
]

_TIPOS_HALITO = ["fogo", "frio", "acido", "eletrico", "veneno"]

# Pergaminhos de combate e de apoio.
MAGIAS_M3 = [
    # Aura
    {"id": "magia_talento_aceso", "nome": "Talento Aceso", "via": "aura", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"talento": {"rodadas": 10}, "descricao": "um atributo ganha brilho"}, "origem_srd": "spells:enhance-ability",
     "descricao": "Concentração, 10 rodadas: vantagem nos testes do atributo que você disser (sem dizer, o da sua Via)."},
    {"id": "magia_sopro_empurra", "nome": "Sopro que Empurra", "via": "aura", "circulo": 2, "modo": "area", "dano": "",
     "efeito": {"alvos": 3, "salvar": "forca", "semDano": True, "empurra": True}, "origem_srd": "spells:gust-of-wind",
     "descricao": "Área, até 3 alvos, sem dano: Força ou é jogado longe (você deixa de estar no corpo a corpo)."},
    {"id": "magia_laco_guarda", "nome": "Laço de Guarda", "via": "aura", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"laco": {"bonus": 1}, "descricao": "um fio de luz liga você a quem protege"}, "origem_srd": "spells:warding-bond",
     "descricao": "Até o fim do combate, +1 na defesa e nas resistências. Na campanha em grupo vai para o aliado citado, "
                  "e você leva metade do dano que ele levar."},
    # Culinária
    {"id": "magia_cha_alivio", "nome": "Chá de Alívio", "via": "culinaria", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"auxilio": "alivio", "descricao": "um chá amargo que limpa o corpo"},
     "origem_srd": "spells:lesser-restoration", "juntaSrd": ["spells:protection-from-poison"],
     "descricao": "Tira Cego, Surdo, Paralisado e Envenenado de você (no grupo, do aliado citado); quem estava "
                  "Envenenado resiste a veneno até o fim do combate."},
    # Engenho
    {"id": "magia_chapa_brasa", "nome": "Chapa em Brasa", "via": "engenho", "circulo": 2, "modo": "ataque", "dano": "fogo",
     "efeito": {"nuncaErra": True, "dados": [2, 8], "fixo": 0, "contra": ["humanoide", "constructo", "gigante"],
                "aoAcertar": {"arde": {"dado": 8, "qtd": 2, "tipo": "fogo", "rodadas": 3, "condicao": "enfraquecido"}}},
     "origem_srd": "spells:heat-metal",
     "descricao": "Concentração, contra quem usa arma ou armadura de metal (humanoides, constructos e gigantes): 2d8 "
                  "de fogo sem rolagem e mais 2d8 por rodada (no máximo 3); enquanto arde, ataca com desvantagem."},
    {"id": "magia_gume_desperto", "nome": "Gume Desperto", "via": "engenho", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"gume": {"bonus": 1}, "descricao": "a arma acorda e fica afiada"}, "origem_srd": "spells:magic-weapon",
     "descricao": "+1 no ataque e no dano com arma até o fim da missão."},
    # Fé
    {"id": "magia_animo_sereno", "nome": "Ânimo Sereno", "via": "fe", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"auxilio": "sereno",
                "contraInimigo": {"salvar": "essencia", "condicao": "enfeiticado", "rodadas": 10, "contra": ["humanoide"]},
                "descricao": "uma calma desce sobre a cena"},
     "origem_srd": "spells:calm-emotions",
     "descricao": "Tira Amedrontado e Enfeitiçado de você e dos aliados na mesma frente. Citando um humanoide inimigo: "
                  "Essência ou ele deixa de atacar você até ser ferido por você (no máximo 10 rodadas)."},
    {"id": "magia_facho_palido", "nome": "Facho Pálido", "via": "fe", "circulo": 2, "modo": "area", "dano": "radiante",
     "efeito": {"alvos": 2, "salvar": "vigor", "dados": [2, 10], "zonaFere": {"rodadas": 10}},
     "origem_srd": "spells:moonbeam",
     "descricao": "Concentração, área, até 2 alvos: 2d10 + bônus, dano radiante, agora e a cada rodada (10 rodadas); Vigor "
                  "reduz à metade."},
    {"id": "magia_roda_cura", "nome": "Roda de Cura", "via": "fe", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"auxilio": "cura_roda", "dados": [2, 8], "foraDeCombate": True, "descricao": "uma prece em roda"},
     "origem_srd": "spells:prayer-of-healing",
     "descricao": "Só fora de combate: cura 2d8 + bônus em você e, na campanha em grupo, em até 2 aliados na mesma frente."},
    {"id": "magia_golpe_aceso", "nome": "Golpe Aceso", "via": "fe", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"proximoGolpe": {"dados": [2, 6], "tipo": "radiante", "condicao": "iluminado"},
                "descricao": "a arma se acende"},
     "origem_srd": "spells:shining-smite",
     "descricao": "O próximo acerto com arma soma 2d6 radiante, e o alvo brilha por 10 rodadas (quem o ataca tem "
                  "vantagem)."},
    # Fôlego Interior
    {"id": "magia_halito_fera", "nome": "Hálito de Fera", "via": "folego_interior", "circulo": 2, "modo": "area",
     "dano": "fogo", "efeito": {"alvos": 2, "salvar": "agilidade", "dados": [3, 6], "tipoEscolhido": _TIPOS_HALITO},
     "origem_srd": "spells:dragons-breath",
     "descricao": "Área, até 2 alvos: 3d6 + bônus; diga o tipo (fogo, frio, ácido, elétrico ou veneno). Sem dizer, é "
                  "fogo. Agilidade reduz à metade."},
    {"id": "magia_lamina_brasa", "nome": "Lâmina de Brasa", "via": "folego_interior", "circulo": 2, "modo": "ataque",
     "dano": "fogo", "efeito": {"dados": [3, 6]}, "origem_srd": "spells:flame-blade",
     "descricao": "Ataque corpo a corpo de 3d6 + bônus, dano de fogo."},
    {"id": "magia_passo_sem_rastro", "nome": "Passo sem Rastro", "via": "folego_interior", "circulo": 2, "modo": "utilidade",
     "dano": "", "efeito": {"semRastro": {"bonus": 5}, "descricao": "os passos não deixam marca"},
     "origem_srd": "spells:pass-without-trace",
     "descricao": "Concentração, até você sair do lugar: +5 em Furtividade para você e, na campanha em grupo, para "
                  "todos na mesma frente."},
    {"id": "magia_pe_no_ar", "nome": "Pé no Ar", "via": "folego_interior", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"noAr": {"rodadas": 10},
                "contraInimigo": {"salvar": "vigor", "condicao": "flutuando", "rodadas": 10, "sair": "vigor"},
                "descricao": "o chão deixa de segurar"},
     "origem_srd": "spells:levitate", "juntaSrd": ["spells:spider-climb"],
     "descricao": "Concentração, 10 rodadas: você flutua ou anda pelas paredes, e quem ataca você tem desvantagem. "
                  "Citando um inimigo: Vigor ou ele flutua (desvantagem nos ataques, sem trocar de zona) até vencer Vigor."},
    # Grimório
    {"id": "magia_brasa_rolante", "nome": "Brasa Rolante", "via": "grimorio", "circulo": 2, "modo": "area", "dano": "fogo",
     "efeito": {"alvos": 2, "salvar": "agilidade", "dados": [2, 6], "zonaFere": {"rodadas": 10}},
     "origem_srd": "spells:flaming-sphere",
     "descricao": "Concentração, área, até 2 alvos: 2d6 + bônus, dano de fogo, agora e a cada rodada (10 rodadas); Agilidade "
                  "reduz à metade."},
    {"id": "magia_agulha_mente", "nome": "Agulha na Mente", "via": "grimorio", "circulo": 2, "modo": "area",
     "dano": "psiquico", "efeito": {"alvos": 1, "salvar": "intelecto", "dados": [3, 8],
                                    "arde": {"dado": 8, "tipo": "psiquico", "salvar": "intelecto", "rodadas": 3}},
     "origem_srd": "spells:mind-spike", "juntaSrd": ["spells:phantasmal-force"],
     "descricao": "Um alvo: 3d8 + bônus, dano psíquico, Intelecto reduz à metade; quem falha leva 1d8 psíquico por rodada até "
                  "vencer Intelecto (no máximo 3 rodadas)."},
    {"id": "magia_copias_tinta", "nome": "Cópias de Tinta", "via": "grimorio", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"copias": {"qtd": 3, "rodadas": 10}, "descricao": "três cópias suas, pintadas no ar"},
     "origem_srd": "spells:mirror-image",
     "descricao": "Três cópias por 10 rodadas: cada golpe que acertaria você tem metade de chance de cair numa cópia, "
                  "que some."},
    # Rancor
    {"id": "magia_veu_olhos", "nome": "Véu nos Olhos", "via": "rancor", "circulo": 2, "modo": "condicao", "dano": "",
     "efeito": {"condicao": "cego", "condicaoEscolhida": {"surdo": ["surdo", "ensurdecer", "ensurdeco", "ouvido", "ouvidos"]},
                "rodadas": 10, "salvar": "vigor", "sair": "vigor"},
     "origem_srd": "spells:blindness-deafness",
     "descricao": "Vigor ou fica Cego (ou Surdo, se você disser) até vencer Vigor (no máximo 10 rodadas)."},
    {"id": "magia_zona_muda", "nome": "Zona Muda", "via": "rancor", "circulo": 2, "modo": "area", "dano": "",
     "efeito": {"alvos": 3, "semSalvar": True, "semDano": True, "condicao": "silenciado", "rodadas": 10},
     "origem_srd": "spells:silence",
     "descricao": "Concentração, até 3 inimigos, sem resistência: nenhum som por 10 rodadas; eles não usam a ação "
                  "especial (sopro, grito, feitiço)."},
    {"id": "magia_palavra_mansa", "nome": "Palavra Mansa", "via": "rancor", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"ordem": True, "descricao": "um pedido razoável, dito com calma"}, "origem_srd": "spells:suggestion",
     "descricao": "Concentração: um pedido razoável a alguém; resiste com Essência. Como a Voz de Bronze, mas dura "
                  "enquanto você se concentra. Nunca serve para fazê-lo se ferir."},
    # Sangue
    {"id": "magia_breu", "nome": "Breu", "via": "sangue", "circulo": 2, "modo": "area", "dano": "",
     "efeito": {"alvos": 3, "semSalvar": True, "semDano": True, "condicao": "cego", "rodadas": 10, "esconde": True},
     "origem_srd": "spells:darkness",
     "descricao": "Concentração, 10 rodadas: um breu que nem a visão no escuro atravessa; até 3 inimigos ficam Cegos "
                  "e você fica Escondido."},
    {"id": "magia_olhos_abertos", "nome": "Olhos Abertos", "via": "sangue", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"olhos": True, "descricao": "os olhos se abrem para o escuro e o oculto"},
     "origem_srd": "spells:darkvision", "juntaSrd": ["spells:see-invisibility"],
     "descricao": "Até o fim da missão: vê no escuro e vê quem está Invisível."},
    {"id": "magia_sumir_vista", "nome": "Sumir de Vista", "via": "sangue", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"sumir": {"rodadas": 10}, "descricao": "você some da vista de todos"}, "origem_srd": "spells:invisibility",
     "descricao": "Concentração, 10 rodadas: fica Invisível (vantagem no ataque e desvantagem para quem ataca você) até "
                  "atacar ou usar outra técnica."},
    # Transmutação
    {"id": "magia_tamanho_trocado", "nome": "Tamanho Trocado", "via": "transmutacao", "circulo": 2, "modo": "utilidade",
     "dano": "", "efeito": {"tamanho": {"rodadas": 10, "dado": 4},
                           "contraInimigo": {"salvar": "vigor", "condicao": "encolhido", "rodadas": 10},
                           "descricao": "o corpo muda de tamanho"},
     "origem_srd": "spells:enlarge-reduce",
     "descricao": "Concentração, 10 rodadas: você cresce (+1d4 no dano com arma e vantagem nos testes de Força). "
                  "Citando um inimigo: Vigor ou ele encolhe (-1d4 no dano e desvantagem em Força)."},
    {"id": "magia_chao_espinhos", "nome": "Chão de Espinhos", "via": "transmutacao", "circulo": 2, "modo": "area",
     "dano": "perfurante", "efeito": {"alvos": 3, "semSalvar": True, "dados": [2, 4], "fixo": 0, "zonaFere": {"rodadas": 10}},
     "origem_srd": "spells:spike-growth",
     "descricao": "Concentração, até 3 inimigos, sem resistência: 2d4 perfurante agora e a cada rodada em que se "
                  "mexem no chão de espinhos (10 rodadas)."},
    # Pergaminhos de cena: só descrição. Cada um junta magias parecidas (a primeira em `origem_srd`).
    {"id": "magia_rastro_achado", "nome": "Rastro Achado", "via": "*", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "você sente para onde está o que procura"}, "origem_srd": "spells:locate-object",
     "juntaSrd": ["spells:locate-animals-or-plants", "spells:find-traps"],
     "descricao": "Efeito de cena: sente a direção de um objeto, um bicho ou uma planta que você conhece, ou sabe se há "
                  "armadilha por perto."},
    {"id": "magia_verdade_mostra", "nome": "Verdade à Mostra", "via": "*", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "mentir fica difícil perto de você"}, "origem_srd": "spells:zone-of-truth",
     "juntaSrd": ["spells:detect-thoughts"],
     "descricao": "Efeito de cena: quem fala com você não consegue mentir de propósito, ou você ouve o que alguém pensa "
                  "por cima."},
    {"id": "magia_feicao_trocada", "nome": "Feição Trocada", "via": "*", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "o corpo ou a aura mudam de cara"}, "origem_srd": "spells:alter-self",
     "juntaSrd": ["spells:arcanists-magic-aura"],
     "descricao": "Efeito de cena: muda o rosto, a voz ou o corpo (guelras, garras), ou faz um objeto parecer mágico "
                  "ou comum."},
    {"id": "magia_recado_alado", "nome": "Recado Alado", "via": "*", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "o recado chega sem você"}, "origem_srd": "spells:animal-messenger",
     "juntaSrd": ["spells:magic-mouth"],
     "descricao": "Efeito de cena: um bichinho leva um recado curto, ou um objeto fala a mensagem quando alguém chega."},
    {"id": "magia_tranca_chave", "nome": "Tranca e Chave", "via": "*", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "a fechadura obedece"}, "origem_srd": "spells:arcane-lock", "juntaSrd": ["spells:knock"],
     "descricao": "Efeito de cena: tranca uma porta para todos menos quem você escolher, ou abre uma trancada (com um "
                  "estalo alto)."},
    {"id": "magia_abrigo_dobrado", "nome": "Abrigo Dobrado", "via": "*", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"abrigo": True, "foraDeCombate": True, "descricao": "uma fresta no ar vira abrigo"},
     "usos": {"limite": 1, "periodo": "missao"}, "origem_srd": "spells:rope-trick",
     "descricao": "Só fora de combate, 1 vez por missão: o grupo descansa seguro onde está (vale para o próximo "
                  "descanso longo)."},
    {"id": "magia_lume_perene", "nome": "Lume Perene", "via": "*", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "uma chama fria que não apaga"}, "origem_srd": "spells:continual-flame",
     "descricao": "Efeito de cena: uma chama sem calor que não se apaga, presa num objeto."},
    {"id": "magia_voz_prende", "nome": "Voz que Prende", "via": "*", "circulo": 2, "modo": "utilidade", "dano": "",
     "efeito": {"descricao": "quem ouve não consegue desviar a atenção"}, "origem_srd": "spells:enthrall",
     "descricao": "Efeito de cena: enquanto você fala, quem ouve presta atenção em você e mal nota o resto."},
]

# Magias de círculo 2 que o jogo já tinha com outro nome: só ganham o rastreio (Corrosão ganha o ácido que fica).
JA_EXISTEM_M3 = {
    "trans_corrosao": "spells:acid-arrow",
    "magia_adivinhacao": "spells:augury",
    "magia_teleporte_curto": "spells:misty-step",
}
EFEITO_CORROSAO = {"aoAcertar": {"arde": {"dado": 4, "qtd": 2, "tipo": "acido", "rodadas": 1}}}
DESCRICAO_CORROSAO = "Ataque ácido; acertou, o ácido fica e corrói mais 2d4 na rodada seguinte."
