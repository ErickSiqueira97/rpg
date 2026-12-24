"""A prévia mostra apenas etapas que o herói já alcançou."""


def etapa_publica(titulo: str, resumo: str, *, visivel: bool, reserva: str = "Por descobrir.") -> dict:
    if visivel:
        return {"titulo": titulo, "resumo": resumo}
    return {"titulo": reserva, "resumo": "Por descobrir."}


# Texto do catálogo separado do roteiro que orienta o mestre.
OBJETIVOS: dict[str, str] = {
    "contrato-horto-borrado": "Investigar o ataque dos coelhos-de-tinta ao Horto Borrado.",
    "contrato-feira-horas-vagas": "Entregar o relógio lacrado de Teodoro na Feira das Horas Vagas.",
    "contrato-ninho-raso": "Explorar o Ninho Raso nas Salinas do Relento.",
    "contrato-estrada-de-brasa": "Investigar os assaltos na Estrada de Brasa.",
    "contrato-masmorra-contrapeso": "Descobrir por que os relógios pararam perto da masmorra do Contrapeso.",
    "contrato-vale-desbotado": "Seguir o rastro da fera que rouba as cores do vale.",
    "contrato-pedagio-da-vila-seca": "Investigar a cobrança de ferro na Vila Seca.",
    "contrato-poco-segundo": "Explorar o poço que se abriu ao lado do Poço do Avesso.",
    "contrato-torres-de-cinza": "Encontrar uma passagem pelo cerco das Torres de Cinza.",
    "contrato-fenda-rubra": "Investigar o rasgo no Véu que surgiu na Fenda Rubra.",
    "contrato-lote-sem-mundo": "Vigiar o lote principal no leilão da Casa de Lances.",
    "contrato-caderno-de-cinzas": "Investigar os desaparecimentos em Cinzário.",
    "contrato-cartas-ao-ontem": "Rastrear as cartas que chegam na véspera do envio.",
    "contrato-estalagem-sem-nome": "Procurar os viajantes perdidos na Estalagem das Mil Chaves.",
    "contrato-cacada-do-rasgo": "Escoltar Ilka até o outro lado do Rasgo.",
    "missao-urna-da-companhia": "Levar a urna de Dona Celeste Vau ao lugar de descanso.",
    "missao-familia-de-rufino": "Procurar Clara, a filha desaparecida de Rufino Arado.",
    "missao-hora-que-se-repete": "Descobrir por que a mesma hora se repete no Bairro do Pêndulo Parado.",
    "travessia-livro-de-contas": "Conduzir o Corvo-Marinho até as Salinas do Relento.",
    "travessia-fruto-que-nao-apodrece": "Entregar a caixa de frutos na Margem de Cinzário.",
    "travessia-imediato-partido": "Levar o Corvo-Marinho às Docas do Metrônomo pela rota longa.",
    "missao-estalagem-nomes-riscados": "Investigar a perda de memória dos hóspedes da Estalagem do Pavio Baixo.",
    "missao-correio-que-entrega-ontem": "Seguir o rastro da fera que ronda o posto de correio.",
    "missao-exame-dos-cartografos": "Prestar o exame de admissão da Casa dos Cartógrafos.",
    "missao-torneio-da-taca-rachada": "Disputar o torneio da Arena do Fundo Rasgado.",
    "missao-muralha-de-brumal": "Defender a muralha de Brumal durante a noite.",
    "missao-casa-das-criancas-de-ferro": "Procurar as crianças que deixaram a Casa do Fole.",
    "missao-menina-que-segura-a-tempestade": "Descobrir por que a tempestade poupa a Vidraria da Duna Alta.",
    "missao-homem-que-desfia-os-anos": "Investigar os relatos de anos perdidos na Planície Cardada.",
    "missao-casa-que-anda-sobre-a-tinta": "Descobrir de onde vêm as rachaduras da Casa Pastel.",
    "missao-palavra-que-o-comendador-levou": "Investigar a última palavra do Comendador Aurélio Vasto.",
    "missao-tres-que-cavam-a-cinza": "Escoltar três condenados pelo Vale da Brasa Funda.",
    "missao-camaras-do-relogio-que-testa": "Entrar nas câmaras de prova do Grande Mecanismo de Aferição.",
    "missao-escada-que-fura-o-teto-do-rasgo": "Subir a Escada dos Ossos de Pedra dentro do Rasgo.",
    "missao-pedido-que-vira-vidro": "Investigar por que as crianças da cidade estão virando vidro.",
    "cripta-de-khorval": "Procurar os mineiros desaparecidos sob Pedrasul.",
}


def objetivos_publicos(script) -> list[dict]:
    from app.mapas import objetivo_do_marco

    return [{"id": chave, "objetivo": (OBJETIVOS[script.id] if i == 0 else "Por descobrir.")
             if script.id in OBJETIVOS else objetivo_do_marco(script.id, chave, rotulo)}
            for i, (chave, rotulo, _) in enumerate(script.markers)]


# Só os textos de apresentação. As instruções de cada noite continuam no motor.
NOITES = {
    "grupo-contencao-2": ("A segunda maré", "Voltar às ruas de Véspera e procurar os desaparecidos."),
    "grupo-contencao-3": ("A ponte das salinas", "Reunir os moradores e defender a ponte."),
    "grupo-leilao-2": ("A última badalada", "Encontrar uma saída do Metrônomo."),
    "grupo-cacada-2": ("O rastro no vale", "Seguir o rastro do cervo até o outro lado do vale."),
    "grupo-bastiao-3": ("Até o amanhecer", "Manter o bastião de pé até a chegada do socorro."),
    "grupo-re-2": ("A passagem", "Encontrar uma rota de fuga pela cidadela."),
    "grupo-horas-2": ("Até a meia-noite", "Alcançar o alto da escadaria a tempo."),
    "grupo-sono-2": ("As camadas fundas", "Procurar os passageiros que ainda dormem."),
    "grupo-feira-2": ("As ruas de pedra", "Atravessar os bairros atingidos pelo sino."),
    "grupo-serpe-2": ("O passo das três fogueiras", "Proteger a travessia dos moradores."),
    "grupo-viveiro-2": ("O outono que não cai", "Subir o vale em busca da origem do desbotamento."),
    "grupo-lentes-2": ("As lentes restantes", "Seguir a pista das lentes pela cidade."),
    "grupo-provas-2": ("A ponte", "Reunir a turma antes da travessia."),
    "grupo-festival-2": ("A final", "Proteger os participantes na última prova."),
    "grupo-torre-cartas-2": ("O último andar", "Chegar ao alto da torre com as cartas reunidas."),
    "grupo-semente-2": ("O caminho das raízes", "Seguir as raízes para além da clínica."),
    "grupo-saloes-3": ("O último salão", "Levar as medalhas até o fim dos salões."),
    "grupo-horas-vazias-3": ("Além do areal", "Procurar a viajante no fim da travessia."),
    "grupo-bigorna-3": ("O assalto", "Entrar na forja seguindo o plano do grupo."),
    "grupo-fiandeira-2": ("A cidade afundada", "Procurar sinais de vida na cidade submersa."),
    "grupo-patibulo-2": ("O tumulto", "Encontrar uma passagem pela praça."),
    "grupo-patibulo-3": ("Além da praça", "Seguir as pistas deixadas pelo condenado."),
}

TITULOS_GRUPO = {"grupo-rachadura-na-bigorna": "A rachadura na forja"}
TITULOS_ATOS = {
    "O herdeiro que trai": "O herdeiro",
    "A traição do Carvoeiro": "O caminho do Carvoeiro",
    "O Guardião das Duas Portas": "As duas portas",
    "Anacronte": "A última hora",
    "A Draga-Mãe": "No fundo da mina",
}
