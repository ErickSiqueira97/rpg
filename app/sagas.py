"""Sagas: campanhas longas em atos, separadas das missões curtas.

Saga 1 — A Cicatriz do Multiverso. Cada ato é jogado como uma aventura própria (tipo
"saga") e o progresso da campanha fica na ficha do personagem (``sheet.campanhas``):
atos concluídos, decisões, revelações já conquistadas e eventos globais.

A mitologia completa é a "bíblia do mestre": vai só para o narrador, marcada como
segredo, e nunca é enviada ao navegador. O jogador conquista as revelações ato a ato.

Os nomes seguem uma metáfora única, para que tudo tenha significado:
o Véu é o tecido que separa os mundos; a Primeira Interferência foi uma Costura
forçada (feita com o Fuso Sem-Fim); o Nó Primordial é onde os fios se embolaram;
a Cicatriz é o que a costura malfeita deixou no mundo.
"""

from __future__ import annotations

import json
import re
import unicodedata

from app.disposicao import confirmar
from app.missions import MissionScript

# --------------------------------------------------------------------------- nomes com significado
# Anacronte: do grego ana- ("contra, para trás") + khronos ("tempo") + arkhon ("o que governa").
# "Aquele que governa a partir de fora do tempo". Na Saga 1 é só uma assinatura ("A.") em
# registros impossíveis; sua natureza fica para sagas futuras.
ANACRONTE = "Anacronte"

MITOLOGIA = f"""BÍBLIA DO MESTRE — SEGREDO. Use para dar coerência; NUNCA revele ao jogador mais do que o ato permite.
- O Multiverso tem incontáveis mundos com história, tempo e leis próprias. Alguns têm origens ligadas entre si; não são cópias uns dos outros.
- O Véu é o conjunto de leis que mantém cada realidade na própria continuidade. Não é uma parede: é um tecido. Quando é forçado, lugares se sobrepõem, épocas se misturam, criaturas atravessam e pessoas lembram do que nunca aconteceu.
- Dungeons sempre existiram: naturais (instabilidades espontâneas), artificiais (criadas por alguma inteligência) e anômalas (alteram espaço, tempo e estrutura). Antes da saga, só as duas primeiras eram conhecidas.
- A Primeira Interferência, chamada pelos poucos que a conhecem de "a Costura", juntou três coisas: um artefato (o Fuso Sem-Fim, capaz de puxar fios do Véu), um ritual feito por mais de uma inteligência e uma manipulação (alguém enganou os outros sobre o que o ritual faria). Ninguém envolvido entende o resultado por inteiro.
- O resultado foi o Nó Primordial: uma região onde realidades estão sendo forçadas a coexistir. Talvez não seja a origem do problema; talvez seja só onde ele ficou visível.
- Três forças disputam o Nó, sem aliança entre elas: os Manipuladores (a arma deles é a informação; alguns acreditam que desviar um destino evita algo pior), os Arquitetos (querem reorganizar o Véu numa realidade "mais estável" segundo os próprios critérios) e os Devoradores (não criaram nada; se alimentam das rupturas). Um Arquiteto pode estar tentando fechar uma ruptura que ajudou a abrir.
- {ANACRONTE}: só existe como assinatura "A." em registros que descrevem acontecimentos que ainda não ocorreram. Não diga quem ou o que é, não confirme ligação com nenhuma força. Ninguém na Saga 1 sabe.
- Nunca revele nesta saga: quem fez a Costura; se o Nó foi criado, encontrado ou despertado; se as três forças são independentes; o que há além do Véu; se o colapso é acidente ou plano; se existe quem compreenda toda a estrutura.
- Os protagonistas são aventureiros comuns, sem destino escolhido. Ficam importantes porque decidem continuar investigando quando poderiam desistir.
- Emissários das três forças (só aparecem pelo nome a partir do Ato V; antes, no máximo boatos de "três visitantes"): Dom Entrelinha fala pelos Manipuladores (coleciona segredos; nada do que diz é mentira inteira); Dama Esquadria fala pelos Arquitetos (mede tudo; quer recortar o Véu do jeito dela); Senhor Fastio fala pelos Devoradores (sempre com fome; ajuda e cobra crescendo).
- A Traça do Véu come as bordas podres do tecido: é perigosa, mas sem ela os rasgos crescem mais depressa.
- Cinzário, um dos mundos do Ato IV, é a Véspera de outra linha do tempo, a que caiu. Só revele isso se o jogador juntar as pistas (o pregoeiro, os mapas, as falas de Vesta).
- O Bastidor é o aro antigo que mantém o Nó Primordial esticado; está corrompido. A Desfiadora não fez a Costura: só aproveita o rasgo para atravessar.
"""


from app.saga_base import Ato, Saga  # noqa: E402,F401 (reexportados: quem importa de app.sagas continua valendo)


# --------------------------------------------------------------------------- elenco recorrente e grupos
ELENCO = (
    ("severina", {"nome": "Severina Prumo", "papel": "mestra da Ordem do Limiar", "grupo": "ordem_do_limiar"}),
    ("tacito", {"nome": "Tácito Rubrica", "papel": "arquivista da Ordem do Limiar", "grupo": "ordem_do_limiar"}),
    ("horacia", {"nome": "Horácia Vau", "papel": "líder da Expedição Clepsidra", "grupo": "ordem_do_limiar"}),
    ("lucrecio", {"nome": "Lucrécio Dízimo", "papel": "agente da Companhia Fiel da Balança", "grupo": "fiel_da_balanca"}),
    ("vesta", {"nome": "Vesta Rescaldo", "papel": "bibliotecária e guardiã das brasas de Cinzário", "grupo": "cinzario"}),
)
GRUPOS = (
    ("ordem_do_limiar", "Ordem do Limiar"),
    ("fiel_da_balanca", "Companhia Fiel da Balança"),
    ("povo_de_vespera", "Povo de Véspera"),
    ("cinzario", "Sobreviventes de Cinzário"),
    ("entrelinha", "Dom Entrelinha"),
    ("esquadria", "Dama Esquadria"),
    ("fastio", "Senhor Fastio"),
)

MARCAS_ATO_1 = (
    # O estado do caderno (com quem ficou) decide; o texto do desfecho só vale se o caderno ficou no chão.
    {"id": "caderno_com_ordem", "descricao": "O caderno de Horácia foi entregue à Ordem do Limiar.",
     "objeto": ("caderno_horacia", ("Severina Prumo", "Tácito Rubrica")),
     "texto": r"\b(entreg\w*|lev\w*|devolv\w*)\b.{0,40}\b(ordem|severina|tacito)\b",
     "reputacao": {"ordem_do_limiar": 1}, "relacoes": {"severina": 1, "tacito": 1}, "grupoExclusivo": "caderno"},
    {"id": "caderno_vendido", "descricao": "O caderno de Horácia foi negociado com a Companhia Fiel da Balança.",
     "objeto": ("caderno_horacia", ("Lucrécio Dízimo",)),
     "texto": r"\b(vend\w*|negoci\w*|troc\w*)\b.{0,40}\b(fiel da balanca|lucrecio)\b",
     "reputacao": {"fiel_da_balanca": 1, "ordem_do_limiar": -1}, "relacoes": {"lucrecio": 1, "severina": -1}, "grupoExclusivo": "caderno"},
    {"id": "caderno_com_protagonista", "descricao": "Você ficou com o caderno de Horácia.",
     "objeto": ("caderno_horacia", ("protagonista",)),
     "texto": r"\b(fic\w* com|guard\w*|lev\w* comigo|mantenh\w*)\b",
     "grupoExclusivo": "caderno"},
    {"id": "lucrecio_desmascarado", "descricao": "Lucrécio Dízimo foi desmascarado como receptador da Clepsidra.",
     "atorRevelado": "lucrecio", "reputacao": {"fiel_da_balanca": -2, "ordem_do_limiar": 1}, "relacoes": {"lucrecio": -2}},
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "caderno_com_ordem"}, "efeitos": (
        {"tipo": "pista", "texto": "Cópia da Ordem: a última página do caderno de Horácia fala de uma câmara 'onde as horas giram ao contrário'."},
        {"tipo": "elenco", "id": "tacito", "nota": "veio junto, mandado por Severina, para registrar tudo"},
    )},
    {"se": {"marca": "caderno_com_protagonista"}, "efeitos": (
        {"tipo": "objeto", "objeto": {"id": "caderno_horacia", "nome": "caderno de Horácia", "termos": ["caderno", "diario"],
                                       "local": "", "portador": "protagonista"}},
        {"tipo": "pista", "texto": "No caderno de Horácia, a letra envelhece de página em página, como se escrita ao longo de anos."},
    )},
    {"se": {"marca": "caderno_vendido"}, "efeitos": (
        {"tipo": "ator", "inimigo": {"id": "agente_balanca", "nome": "Homem de luvas de couro", "vida": 9, "vidaMax": 9,
                                     "ca": 12, "ativo": False, "ataque": 3, "dado": 6},
         "ator": {"id": "agente_balanca", "perfil": "contrabandista", "nomePublico": "Homem de luvas de couro",
                  "referencia": "homem de luvas de couro", "nomeReal": "Agente da Fiel da Balança",
                  "identidade": "foi mandado por Lucrécio, que leu o caderno, para pegar o registro do futuro antes do protagonista",
                  "segredo": "tem uma cópia do mapa do caderno de Horácia", "termos": ["agente da fiel da balanca", "mandado por lucrecio"],
                  "locais": ["templo", "fortaleza", "floresta", "camara"], "inimigoId": "agente_balanca",
                  "rotaFuga": "por uma fenda no sal", "destinoFuga": ["fenda", "saida"],
                  "pistasParaIdentificar": 2,
                  "pistas": [
                      {"id": "selo", "metodo": "observar", "cd": 12, "peso": 1,
                       "texto": "As luvas de couro do homem têm o selo de uma balança, gasto de tanto uso."},
                      {"id": "mapa", "metodo": "investigar", "cd": 13, "peso": 1,
                       "texto": "Ele consulta um mapa copiado à mão, com a letra de Horácia Vau."},
                  ]}},
    )},
    {"se": {"reputacao": ("fiel_da_balanca", "<=", -1)}, "efeitos": (
        {"tipo": "nota", "texto": "A Companhia Fiel da Balança sabe que o protagonista expôs Lucrécio: quem for da Fiel da Balança no Poço o trata como inimigo."},
    )},
    {"se": {"relacao": ("severina", ">=", 1)}, "efeitos": (
        {"tipo": "pista", "texto": "Severina ensinou o sinal da Ordem para pedir socorro no Poço: três batidas, uma pausa, uma batida."},
    )},
)

MARCAS_ATO_2 = (
    {"id": "vigia_convencido", "descricao": "O Vigia Treze-Badaladas foi superado sem ser destruído.", "inimigoSuperado": "vigia_treze"},
    {"id": "vigia_destruido", "descricao": "O Vigia Treze-Badaladas foi destruído.", "inimigoCaido": "vigia_treze"},
    {"id": "registro_com_protagonista", "descricao": "Você guardou o registro do futuro.",
     "objeto": ("registro_futuro", ("protagonista",)), "texto": r"\b(guard\w*|fic\w* com|lev\w* comigo)\b", "grupoExclusivo": "registro"},
    {"id": "registro_destruido", "descricao": "O registro do futuro foi destruído.", "texto": r"\b(destru\w*|queim\w*|rasg\w*)\b",
     "grupoExclusivo": "registro"},
    {"id": "registro_com_ordem", "descricao": "O registro do futuro foi entregue à Ordem.",
     "objeto": ("registro_futuro", ("Severina Prumo", "Tácito Rubrica")), "texto": r"\b(entreg\w*)\b.{0,40}\b(ordem|severina|tacito)\b",
     "reputacao": {"ordem_do_limiar": 1}, "grupoExclusivo": "registro"},
    {"id": "agente_desmascarado", "descricao": "O agente da Fiel da Balança no Poço foi desmascarado.",
     "atorRevelado": "agente_balanca", "reputacao": {"fiel_da_balanca": -1}},
    {"id": "horacia_resgatada", "descricao": "Horácia Vau saiu do Poço com você.", "elencoAcompanha": "horacia",
     "relacoes": {"horacia": 2}},
)


# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="cicatriz-ato-1",
    kind="saga",
    title="A Cicatriz do Multiverso · Ato I: O mundo das masmorras",
    place="Porto de Véspera e as Salinas do Relento",
    objective=(
        "A Ordem do Limiar procura notícias da Expedição Clepsidra, que entrou numa masmorra recém-surgida "
        "nas salinas e não voltou. Descubra o que houve antes de decidir o que fazer com a estrutura."
    ),
    beats=(
        "Na sede da Ordem do Limiar (a guilda que cartografa dungeons; 'limiar' é a soleira entre dois lugares), a mestra Severina Prumo convoca o protagonista. Severina, severa; prumo, o fio que mostra o que está reto: ela quer ordem e números exatos. Uma estrutura nova surgiu nas Salinas do Relento e foi apelidada de Poço do Avesso.",
        "A Expedição Clepsidra (clepsidra é o relógio de água) entrou há três dias, liderada por Horácia Vau (Horácia guarda a palavra 'hora'; vau é a passagem rasa por onde se atravessa um rio), e não voltou. O arquivista Tácito Rubrica (tácito, o que fica calado, como o historiador romano; rubrica, a assinatura que garante um registro) mostra os diários dela: as datas não batem, e uma entrada está datada de duas semanas no futuro.",
        "Relatos contraditórios: Lucrécio Dízimo (no nome, 'lucro'; no sobrenome, a décima parte que cobra), da Companhia Fiel da Balança (o fiel é o ponteiro da balança; a ironia é que não são fiéis), que financia expedições, jura que a Clepsidra voltou ontem à noite; os guardas da estrada dizem que ninguém saiu. Recompensas e interesses comerciais disputam o protagonista.",
        "Nas Salinas do Relento, o Poço do Avesso (o avesso do tecido é onde aparecem as costuras) desce, mas quem desce sente que está subindo. O sal ao redor cristalizou em formas de uma arquitetura que ninguém conhece. Primeiros indícios de que algo está errado com o tempo e com o lugar.",
        "Na boca do Poço, o protagonista encontra o caderno de Horácia Vau. A última página está assinada só com 'A.' e diz que outra expedição entrará depois da Clepsidra, descrevendo detalhes do próprio protagonista. Ele decide: entrar, levar o caderno à Ordem ou negociá-lo com a Fiel da Balança.",
    ),
    span="cerca de 8 a 10 turnos",
    recommended_level=1,
    markers=(
        ("registrosExaminados", "Registros da Clepsidra examinados", "narrativo"),
        ("relatosConfrontados", "Relatos contraditórios esclarecidos", "narrativo"),
        ("bocaDoPoco", "Boca do Poço do Avesso alcançada", "narrativo"),
        ("destinoDoCaderno", "Destino do caderno de Horácia decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "lucrecio",
            "perfil": "comerciante",
            "nomePublico": "Lucrécio Dízimo",
            "referencia": "Lucrécio Dízimo",
            "nomeReal": "Lucrécio Dízimo, receptador da Clepsidra",
            "identidade": "comprou da Expedição Clepsidra, na véspera do sumiço, um fragmento de sal que marca uma hora que não existe; mente que ela voltou para esconder a compra",
            "segredo": "o fragmento está trancado no escritório da Fiel da Balança, junto com um recibo assinado por Horácia Vau",
            "termos": ["receptador"],
            "locais": ["fiel da balanca", "escritorio", "companhia"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "relatosConfrontados",
            "pistas": [
                {"id": "recibo", "metodo": "investigar", "cd": 13, "peso": 2,
                 "texto": "Entre os papéis da Fiel da Balança há um recibo de compra assinado por Horácia Vau, datado da véspera do sumiço."},
                {"id": "maos", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "Lucrécio esfrega sal cristalizado dos dedos enquanto fala, um sal que brilha como o das salinas."},
                {"id": "versao", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Pressionado, Lucrécio muda a hora em que 'viu a Clepsidra voltar' e evita olhar para a gaveta trancada."},
                {"id": "gaveta", "metodo": "arredores", "cd": 14, "peso": 1,
                 "texto": "A gaveta trancada do escritório está fria ao toque, como se guardasse algo que não pertence a este lugar."},
            ],
        },
    ),
    objetos=(
        {"id": "caderno_horacia", "nome": "caderno de Horácia", "termos": ["caderno", "diario"], "local": "boca do poço", "portador": ""},
    ),
    abertura=(
        "Abra o Ato I na sede da Ordem do Limiar, em Porto de Véspera. Mostre a mestra Severina Prumo e o pedido: "
        "notícias da Expedição Clepsidra. Não decida a ação do protagonista."
    ),
    lore=MITOLOGIA,
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="cicatriz-ato-2",
    kind="saga",
    title="A Cicatriz do Multiverso · Ato II: A masmorra impossível",
    place="Poço do Avesso, nas Salinas do Relento",
    objective=(
        "Atravesse o Poço do Avesso, descubra o destino da Expedição Clepsidra e encontre o que guarda o coração da masmorra."
    ),
    beats=(
        "Dentro do Poço, setores que não deveriam coexistir: um templo de uma civilização desaparecida, com orações a um céu de duas luas; uma fortaleza de outra época, de pedra nova e armas que ninguém fabrica; uma floresta de criaturas desconhecidas crescendo de dentro do sal.",
        "Uma região onde o tempo anda de outro jeito: uma tocha queima ao contrário, um passo dado agora deixa pegada ontem. Há escolhas de caminho, enigmas e consequências; nada obriga a lutar.",
        "Horácia Vau é encontrada viva, mas mais velha do que deveria: para ela, passaram-se anos. Ela fala da Costura como um boato e de três tipos de 'visitantes' que já viu no Poço, sem saber quem são.",
        "No coração do Poço, numa câmara de engrenagens quebradas, o Vigia Treze-Badaladas, um guardião de bronze e sal que bate uma hora que não existe, bloqueia a passagem. Pode ser enfrentado, contornado com astúcia ou convencido (ele obedece a quem mostrar uma hora que ele reconheça).",
        "Na câmara está um registro de expedição na letra do próprio protagonista, datado de semanas no futuro, assinado também por 'A.'. Ele decide o que fazer com o registro: ler, guardar, destruir ou entregar à Ordem.",
    ),
    span="cerca de 10 a 12 turnos",
    recommended_level=2,
    final_enemy=("vigia_treze", "Vigia Treze-Badaladas", 18, 13),
    markers=(
        ("setoresAtravessados", "Setores impossíveis atravessados", "narrativo"),
        ("clepsidraEncontrada", "Destino da Clepsidra descoberto", "narrativo"),
        ("vigiaSuperado", "Vigia Treze-Badaladas superado", "inimigo"),
        ("registroDoFuturo", "Destino do registro do futuro decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    objetos=(
        {"id": "registro_futuro", "nome": "registro do futuro", "termos": ["registro", "relato da expedicao"],
         "local": "câmara do relógio", "portador": ""},
    ),
    abertura=(
        "Abra o Ato II na descida do Poço do Avesso: quem desce sente que sobe. Mostre o primeiro setor impossível. "
        "Não decida a ação do protagonista."
    ),
    lore=MITOLOGIA,
)

# --------------------------------------------------------------------------- Ato III
ATO_3 = MissionScript(
    id="cicatriz-ato-3",
    kind="saga",
    title="A Cicatriz do Multiverso · Ato III: A realidade começa a falhar",
    place="Porto de Véspera",
    objective=(
        "Véspera acordou errada. Mapeie as falhas da realidade na cidade, descubra quem é o pregoeiro que anuncia o amanhã "
        "e decida o que fazer com o cais que dobrou sobre si mesmo."
    ),
    beats=(
        "Véspera acorda errada: no Mercado de Sal surgiu, durante a noite, uma torre de vidro que ninguém construiu, e meio porto jura ter ido a uma festa no cais que nunca aconteceu. A Ordem do Limiar pede ao protagonista que mapeie as falhas antes do pânico.",
        "Um pregoeiro do mercado anuncia em voz alta notícias que só acontecem no dia seguinte, e acerta. Ele reconhece o protagonista por um feito que o protagonista ainda não fez. Quem ele é fica a cargo do motor (NPC com segredo).",
        "O cais leste dobrou: quem entra por uma ponta sai pela mesma ponta, de costas. É uma passagem malformada para outro lugar, e ninguém consegue atravessá-la de propósito... ainda.",
        "À noite, a Traça do Véu, uma mariposa do tamanho de um barco que come o tecido da realidade (traça come pano) e, com ele, as lembranças de quem está perto, ronda o farol atraída pela luz. Pode ser enfrentada, presa numa armadilha de luz ou afastada.",
        "Chegam cartas à Ordem: outras dungeons pelo mundo começaram a mostrar anomalias parecidas. O protagonista decide o destino do cais dobrado: isolar a área, avisar a cidade, guardar segredo para evitar pânico ou atravessar.",
    ),
    span="cerca de 10 a 12 turnos",
    recommended_level=3,
    final_enemy=("traca_veu", "Traça do Véu", 26, 13),
    markers=(
        ("falhasMapeadas", "Falhas de Véspera mapeadas", "narrativo"),
        ("pregoeiroIdentificado", "Identidade do pregoeiro descoberta", "narrativo"),
        ("tracaSuperada", "Traça do Véu superada", "inimigo"),
        ("destinoDoCais", "Destino do cais dobrado decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "pregoeiro",
            "perfil": "civil",
            "nomePublico": "Pregoeiro do mercado",
            "referencia": "pregoeiro do mercado",
            "nomeReal": "Tácito Rubrica de outra linha do tempo",
            "identidade": "é o mesmo Tácito Rubrica da Ordem, vindo de uma linha do tempo vizinha em que Véspera já caiu; ficou preso aqui quando o Véu rasgou e lê em voz alta o que lembra do amanhã dele",
            "segredo": "carrega no bolso uma rubrica idêntica à de Tácito, com a data de um dia que ainda não veio",
            "termos": ["outra linha do tempo", "outro tacito"],
            "locais": ["mercado", "torre de vidro", "praca"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "pregoeiroIdentificado",
            "pistas": [
                {"id": "rubrica", "metodo": "investigar", "cd": 13, "peso": 2,
                 "texto": "A rubrica no papel do pregoeiro é idêntica à de Tácito Rubrica, traço por traço, mas a tinta é de um dia que ainda não veio."},
                {"id": "voz", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "Quando o pregoeiro se cansa, a voz dele fica igual à de Tácito, até no pigarro antes de ler."},
                {"id": "incendio", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Perguntado sobre a Ordem, o pregoeiro fala da sede 'antes do incêndio', um incêndio que nunca aconteceu."},
                {"id": "cinza", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "Onde o pregoeiro dorme, o chão está coberto de cinza fina, embora nada tenha queimado ali."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato III em Porto de Véspera, na manhã em que a cidade acorda errada: a torre de vidro no Mercado de Sal "
        "e gente lembrando de uma festa que não houve. Não decida a ação do protagonista."
    ),
    lore=MITOLOGIA,
)

MARCAS_ATO_3 = (
    {"id": "cidade_avisada", "descricao": "A cidade foi avisada das falhas do Véu.", "grupoExclusivo": "cais",
     "texto": r"\b(avis\w*|anunci\w*|cont\w*|alert\w*)\b.{0,40}\b(cidade|povo|todos|populacao|porto)\b",
     "reputacao": {"povo_de_vespera": 1, "ordem_do_limiar": -1}, "relacoes": {"severina": -1}},
    {"id": "segredo_guardado", "descricao": "As falhas do Véu foram escondidas da cidade.", "grupoExclusivo": "cais",
     "texto": r"\b(segredo|escond\w*|nao cont\w*|silencio|abaf\w*)\b",
     "reputacao": {"ordem_do_limiar": 1, "povo_de_vespera": -1}, "relacoes": {"severina": 1}},
    {"id": "cais_isolado", "descricao": "O cais dobrado foi isolado.", "grupoExclusivo": "cais",
     "texto": r"\b(isol\w*|interdit\w*|cerc\w*|bloque\w*|fech\w*)\b", "reputacao": {"ordem_do_limiar": 1}},
    {"id": "cais_atravessado", "descricao": "Você atravessou o cais dobrado.", "grupoExclusivo": "cais",
     "texto": r"\b(atravess\w*|cruz\w*)\b"},
    {"id": "traca_destruida", "descricao": "A Traça do Véu foi destruída.", "inimigoCaido": "traca_veu"},
    {"id": "traca_afastada", "descricao": "A Traça do Véu foi afastada sem ser destruída.", "inimigoSuperado": "traca_veu"},
    {"id": "pregoeiro_identificado", "descricao": "O pregoeiro foi reconhecido como um Tácito de outra linha do tempo.",
     "atorRevelado": "pregoeiro", "relacoes": {"tacito": 1}},
)

ENTRADA_ATO_3 = (
    {"se": {"marca": "horacia_resgatada"}, "efeitos": (
        {"tipo": "elenco", "id": "horacia", "nota": "está em Véspera, ainda se acostumando a ser anos mais velha, e reconhece os sinais do Avesso"},
        {"tipo": "pista", "texto": "Horácia avisa: no Avesso, antes de cada falha, o ar cheira a sal queimado."},
    )},
    {"se": {"marca": "registro_com_protagonista"}, "efeitos": (
        {"tipo": "objeto", "objeto": {"id": "registro_futuro", "nome": "registro do futuro", "termos": ["registro"],
                                       "local": "", "portador": "protagonista"}},
        {"tipo": "pista", "texto": "Páginas novas apareceram no registro do futuro durante a noite: a próxima descreve uma torre de vidro."},
    )},
    {"se": {"marca": "registro_destruido"}, "efeitos": (
        {"tipo": "pista", "texto": "As cinzas do registro destruído reapareceram, inteiras, na mesa de Tácito Rubrica. Destruí-lo não mudou nada."},
    )},
    {"se": {"marca": "registro_com_ordem"}, "efeitos": (
        {"tipo": "pista", "texto": "Tácito leu o registro do futuro para a Ordem: ele fala de 'um pregoeiro que sabe o amanhã'."},
    )},
    {"se": {"marca": "vigia_convencido"}, "efeitos": (
        {"tipo": "pista", "texto": "Desde o Poço, um sino bate treze vezes sempre que uma falha vai acontecer em Véspera: é o Vigia, avisando quem o poupou."},
    )},
    {"se": {"marca": "vigia_destruido"}, "efeitos": (
        {"tipo": "nota", "texto": "Sem o Vigia, o Poço deixou de contar as horas: as falhas em Véspera chegam sem aviso nenhum."},
    )},
    {"se": {"marca": "agente_desmascarado"}, "efeitos": (
        {"tipo": "nota", "texto": "A Fiel da Balança perdeu um agente por causa do protagonista: Lucrécio Dízimo tenta lucrar com o pânico vendendo amuletos contra falhas."},
    )},
    {"se": {"reputacao": ("fiel_da_balanca", "<=", -1)}, "efeitos": (
        {"tipo": "elenco", "id": "lucrecio", "nota": "anda pela cidade vendendo amuletos falsos e dizendo que a culpa das falhas é da Ordem"},
    )},
)

# --------------------------------------------------------------------------- Ato IV
ATO_4 = MissionScript(
    id="cicatriz-ato-4",
    kind="saga",
    title="A Cicatriz do Multiverso · Ato IV: Os outros mundos",
    place="Além do cais dobrado: Metrônomo, Aquarela e Cinzário",
    objective=(
        "Atravesse para os mundos ligados ao Avesso, entenda o que eles têm em comum com Véspera e volte, "
        "decidindo o que deve a quem ficou do outro lado."
    ),
    beats=(
        "A Ordem do Limiar organiza a travessia (pelo cais dobrado ou por outra passagem que o protagonista conheça). Do outro lado não há um mundo, há três, ligados por pontes de sal que não deveriam existir.",
        "Metrônomo: um mundo de engrenagens em que o tempo é racionado por máquinas, e cada pessoa carrega no peito o relógio das horas que lhe restam. Lá, o Cobrador de Horas cobra de cada viajante o tempo gasto no Avesso.",
        "Aquarela: um mundo em que a magia corre como água colorida pelas ruas e se mistura quando chove. Os aquarelistas sentem as rupturas como manchas escorrendo pelo céu.",
        "Cinzário: um mundo já destruído, só cinza e arquivos (cinza, cenário e cinerário, a urna das cinzas). Vesta Rescaldo (Vesta, a deusa do fogo do lar; rescaldo, o que sobra depois do incêndio) guarda as últimas brasas e conta que o fim começou com uma dungeon igual ao Poço do Avesso. Ela revela que a interferência foi intencional e que tem um nome: a Costura. Não sabe quem a fez.",
        "O Cobrador de Horas, na fronteira de Metrônomo, quer cobrar anos de vida para deixar o protagonista voltar. Pode ser enfrentado, enganado, convencido ou pago com outra coisa. No fim, Vesta pede ajuda, e o protagonista decide o que promete ou oferece a Cinzário.",
    ),
    span="cerca de 12 turnos",
    recommended_level=4,
    final_enemy=("cobrador_horas", "Cobrador de Horas", 30, 14),
    markers=(
        ("mundosVisitados", "Outros mundos conhecidos", "narrativo"),
        ("costuraRevelada", "A interferência intencional revelada", "narrativo"),
        ("cobradorSuperado", "Cobrador de Horas superado", "inimigo"),
        ("pactoComCinzario", "Promessa a Cinzário decidida", "final"),
    ),
    marcos_extras=(
        ("pactoComCinzario", {
            "opcoes": ("Prometer a Vesta que voltarei para ajudar Cinzário", "Oferecer a Vesta outra coisa em vez de promessa",
                       "Recusar qualquer promessa a Cinzário"),
            "como": "decida o que prometer ou oferecer a Cinzário",
        }),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "viajante",
            "perfil": "assassino",
            "nomePublico": "Viajante de capa de relógios",
            "referencia": "viajante de capa de relógios",
            "nomeReal": "Agente de Dom Entrelinha",
            "identidade": "serve a Dom Entrelinha: segue o protagonista desde Véspera e vende a cada mundo uma versão diferente da verdade",
            "segredo": "guarda uma página de livro em que só as entrelinhas estão escritas",
            "termos": ["entrelinha", "manipulador"],
            "locais": ["metronomo", "aquarela", "cinzario", "ponte"],
            "pistasParaIdentificar": 2,
            "pistas": [
                {"id": "capa_seca", "metodo": "observar", "cd": 13, "peso": 1,
                 "texto": "O viajante aparece em cada mundo um passo antes de você, sempre com a capa seca, até em Aquarela, onde chove cor."},
                {"id": "versoes", "metodo": "conversar", "cd": 14, "peso": 1,
                 "texto": "Ele conta a Vesta uma versão da história de Véspera diferente da que contou ao Cobrador, e as duas são quase verdade."},
                {"id": "pagina", "metodo": "investigar", "cd": 14, "peso": 1,
                 "texto": "Entre os relógios da capa há uma página de livro com as entrelinhas escritas e as linhas em branco."},
            ],
        },
    ),
    objetos=(
        {"id": "arquivo_cinzario", "nome": "arquivo de Cinzário", "termos": ["arquivo"], "local": "cinzario", "portador": ""},
    ),
    abertura=(
        "Abra o Ato IV na travessia: o protagonista passa pela dobra e vê três mundos ligados por pontes de sal. "
        "Não decida a ação do protagonista."
    ),
    lore=MITOLOGIA,
)

MARCAS_ATO_4 = (
    {"id": "arquivo_levado", "descricao": "Você levou o arquivo de Cinzário.", "grupoExclusivo": "pacto",
     "objeto": ("arquivo_cinzario", ("protagonista",)), "texto": r"\b(roub\w*|lev\w*)\b.{0,30}\b(arquivo)\b",
     "reputacao": {"cinzario": -2}, "relacoes": {"vesta": -2}},
    {"id": "promessa_cinzario", "descricao": "Você prometeu ajudar Cinzário.", "grupoExclusivo": "pacto",
     "texto": r"\b(promet\w*|jur\w*|ajud\w*)\b.{0,40}\b(cinzario|vesta|reconstru\w*)\b",
     "reputacao": {"cinzario": 2}, "relacoes": {"vesta": 2}},
    {"id": "refugiados_trazidos", "descricao": "Sobreviventes de Cinzário foram trazidos para Véspera.", "grupoExclusivo": "pacto",
     "texto": r"\b(trag\w*|trouxe|lev\w*|refugi\w*|abrig\w*)\b.{0,40}\b(vespera|refugiad\w*|sobreviv\w*)\b",
     "reputacao": {"cinzario": 1, "povo_de_vespera": -1}, "relacoes": {"vesta": 1}},
    {"id": "pacto_recusado", "descricao": "Você não prometeu nada a Cinzário.", "grupoExclusivo": "pacto",
     "texto": r"\b(recus\w*|neg\w*|nada)\b", "relacoes": {"vesta": -1}},
    {"id": "cobrador_pago", "descricao": "Você pagou o Cobrador de Horas com tempo da própria vida.",
     "texto": r"\b(pag\w*|cedi|dei)\b.{0,30}\b(anos?|horas?|tempo|vida)\b"},
    {"id": "cobrador_vencido", "descricao": "O Cobrador de Horas foi derrotado.", "inimigoCaido": "cobrador_horas"},
    {"id": "espiao_desmascarado", "descricao": "O viajante de capa de relógios foi desmascarado como agente de Dom Entrelinha.",
     "atorRevelado": "viajante", "reputacao": {"entrelinha": -1}},
)

ENTRADA_ATO_4 = (
    {"se": {"marca": "cidade_avisada"}, "efeitos": (
        {"tipo": "nota", "texto": "Véspera sabe das falhas: voluntários do porto guardam a travessia, e há gente demais olhando."},
    )},
    {"se": {"marca": "segredo_guardado"}, "efeitos": (
        {"tipo": "pista", "texto": "Severina deu a você o mapa secreto das dobras, que a Ordem esconde até da cidade."},
    )},
    {"se": {"marca": "cais_atravessado"}, "efeitos": (
        {"tipo": "pista", "texto": "Você já atravessou a dobra uma vez: sabe que, do outro lado, o primeiro passo tem de ser para trás."},
    )},
    {"se": {"marca": "traca_destruida"}, "efeitos": (
        {"tipo": "nota", "texto": "Em Cinzário, a morte da Traça do Véu é lida como mau presságio: ela comia as bordas podres e mantinha os rasgos pequenos."},
    )},
    {"se": {"marca": "traca_afastada"}, "efeitos": (
        {"tipo": "pista", "texto": "A Traça do Véu que você poupou pousou em Cinzário: ela só come onde o tecido já está podre, e mostra onde não pisar."},
    )},
    {"se": {"marca": "pregoeiro_identificado"}, "efeitos": (
        {"tipo": "elenco", "id": "tacito", "nota": "trouxe o outro Tácito, o pregoeiro, que diz reconhecer o caminho"},
        {"tipo": "pista", "texto": "O pregoeiro, ao ver as cinzas, chora: diz que já andou por aquelas ruas, quando elas tinham outro nome."},
    )},
    {"se": {"reputacao": ("povo_de_vespera", "<=", -1)}, "efeitos": (
        {"tipo": "nota", "texto": "Em Véspera, o povo desconfia da Ordem e do protagonista: há boatos de que vocês trazem as falhas."},
    )},
    {"se": {"relacao": ("horacia", ">=", 1)}, "efeitos": (
        {"tipo": "elenco", "id": "horacia", "nota": "insistiu em ir junto: passou anos no Avesso e conhece as pontes de sal"},
    )},
)

# --------------------------------------------------------------------------- Ato V
ATO_5 = MissionScript(
    id="cicatriz-ato-5",
    kind="saga",
    title="A Cicatriz do Multiverso · Ato V: A guerra das intenções",
    place="Porto de Véspera e o farol",
    objective=(
        "Três visitantes oferecem ajuda contra a ruptura, e nenhum diz toda a verdade. Ouça-os, descubra qual é o próximo "
        "alvo da ruptura, proteja-o e decida em quem confiar."
    ),
    beats=(
        "De volta a Véspera, o protagonista é procurado por três visitantes que dizem saber o que é a Costura. Cada um oferece algo, e nenhum mente por inteiro.",
        "Dom Entrelinha, elegante e gentil, coleciona segredos como quem coleciona selos (a verdade dele está sempre nas entrelinhas). Diz que fechar o Poço do Avesso provocará uma catástrofe maior e oferece contar quem fez a Costura em troca de um favor futuro, sem dizer qual.",
        "Dama Esquadria fala pouco e mede tudo (esquadria: o ângulo reto, o corte exato). Diz que o Véu é um tecido mal cortado e que só ela sabe recortá-lo; quer fechar o Poço, mas do jeito dela as bordas de Véspera mudam para sempre.",
        "O Senhor Fastio, cansado e sempre com fome (o nome é a ironia: fastio é falta de apetite), oferece ajuda bruta: quem ele ajuda fica mais forte, mas cada rasgo que ele 'conserta' cresce por dentro. Ele não esconde que se alimenta das rupturas.",
        "O Arauto do Fastio ataca o farol: é o sinal de que o próximo estágio da ruptura vai atingir o farol e a cidade. Pode ser enfrentado ou afastado. No fim, o protagonista decide em quem confia, ou se não confia em ninguém.",
    ),
    span="cerca de 12 turnos",
    recommended_level=4,
    final_enemy=("arauto_fastio", "Arauto do Fastio", 34, 14),
    markers=(
        ("ofertasOuvidas", "As três ofertas ouvidas", "narrativo"),
        ("alvoDescoberto", "Próximo alvo da ruptura descoberto", "narrativo"),
        ("arautoSuperado", "Arauto do Fastio superado", "inimigo"),
        ("confiancaEscolhida", "Em quem confiar decidido", "final"),
    ),
    marcos_extras=(
        ("confiancaEscolhida", {
            "opcoes": ("Confiar em Dom Entrelinha", "Confiar na Dama Esquadria", "Confiar no Senhor Fastio",
                       "Não confiar em nenhum dos três"),
            "como": "decida em quem confiar, ou se não confia em ninguém",
        }),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "severina_segredo",
            "perfil": "guarda",
            "nomePublico": "Severina Prumo",
            "referencia": "Severina Prumo",
            "nomeReal": "Severina Prumo, aliada secreta da Dama Esquadria",
            "identidade": "há meses troca cartas com a Dama Esquadria: acredita que só um recorte firme do Véu salva Véspera e esconde isso da própria Ordem",
            "segredo": "as cartas da Dama estão num cofre na sala dela; o último pedido da Dama é a chave do farol",
            "termos": ["aliada da dama", "aliada secreta", "trabalha para a dama"],
            "locais": ["ordem", "sede", "farol"],
            "pistasParaIdentificar": 3,
            "pistas": [
                {"id": "cartas", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "Na sala de Severina há cartas sem remetente, escritas em linhas perfeitamente retas, como se traçadas com régua."},
                {"id": "palavras", "metodo": "observar", "cd": 13, "peso": 1,
                 "texto": "Severina usa as mesmas palavras da Dama Esquadria: 'recorte', 'bordas', 'tecido mal cortado'."},
                {"id": "chave", "metodo": "conversar", "cd": 14, "peso": 1,
                 "texto": "Perguntada sobre o farol, Severina diz que a chave dele 'já está prometida', e se cala."},
                {"id": "esquadro", "metodo": "arredores", "cd": 13, "peso": 1,
                 "texto": "Um esquadro de bronze gravado com a letra E está pendurado onde antes ficava o prumo da mestra."},
            ],
        },
    ),
    abertura=(
        "Abra o Ato V em Porto de Véspera: o protagonista mal voltou dos outros mundos e há um bilhete à espera, sem assinatura, "
        "escrito nas entrelinhas de uma carta em branco. Não decida a ação do protagonista."
    ),
    lore=MITOLOGIA,
)

MARCAS_ATO_5 = (
    {"id": "confia_entrelinha", "descricao": "Você aceitou a oferta de Dom Entrelinha.", "grupoExclusivo": "alianca",
     "texto": r"\b(confi\w*|aceit\w*|ali\w*|acord\w*|escolh\w*)\b.{0,40}\b(entrelinha)\b",
     "reputacao": {"entrelinha": 2, "esquadria": -1, "fastio": -1}},
    {"id": "confia_esquadria", "descricao": "Você aceitou a oferta da Dama Esquadria.", "grupoExclusivo": "alianca",
     "texto": r"\b(confi\w*|aceit\w*|ali\w*|acord\w*|escolh\w*)\b.{0,40}\b(esquadria)\b",
     "reputacao": {"esquadria": 2, "entrelinha": -1, "fastio": -1}, "relacoes": {"severina": 1}},
    {"id": "confia_fastio", "descricao": "Você aceitou a ajuda do Senhor Fastio.", "grupoExclusivo": "alianca",
     "texto": r"\b(confi\w*|aceit\w*|ali\w*|acord\w*|escolh\w*)\b.{0,40}\b(fastio)\b",
     "reputacao": {"fastio": 2, "entrelinha": -1, "esquadria": -1}},
    {"id": "sem_alianca", "descricao": "Você recusou os três visitantes.", "grupoExclusivo": "alianca",
     "texto": r"\b(ningu\w*|nenhum\w*|recus\w*|sozinh\w*)\b",
     "reputacao": {"entrelinha": -1, "esquadria": -1, "fastio": -1, "ordem_do_limiar": 1}},
    {"id": "severina_exposta", "descricao": "Severina Prumo foi exposta como aliada secreta da Dama Esquadria.",
     "atorRevelado": "severina_segredo", "relacoes": {"severina": -2}, "reputacao": {"esquadria": -1}},
    {"id": "arauto_destruido", "descricao": "O Arauto do Fastio foi destruído.", "inimigoCaido": "arauto_fastio",
     "reputacao": {"fastio": -1}},
    {"id": "arauto_afastado", "descricao": "O Arauto do Fastio foi afastado.", "inimigoSuperado": "arauto_fastio"},
)

ENTRADA_ATO_5 = (
    {"se": {"marca": "promessa_cinzario"}, "efeitos": (
        {"tipo": "elenco", "id": "vesta", "nota": "veio a Véspera cobrar a promessa e ajudar: já ouviu as três vozes em Cinzário"},
        {"tipo": "pista", "texto": "Vesta avisa: em Cinzário, os três visitantes também apareceram, pouco antes do fim."},
    )},
    {"se": {"marca": "refugiados_trazidos"}, "efeitos": (
        {"tipo": "elenco", "id": "vesta", "nota": "mora agora no porto com os sobreviventes"},
        {"tipo": "nota", "texto": "Há sobreviventes de Cinzário morando no porto; o povo de Véspera os olha com medo, e os visitantes sabem disso."},
    )},
    {"se": {"marca": "arquivo_levado"}, "efeitos": (
        {"tipo": "objeto", "objeto": {"id": "arquivo_cinzario", "nome": "arquivo de Cinzário", "termos": ["arquivo"],
                                       "local": "", "portador": "protagonista"}},
        {"tipo": "pista", "texto": "No arquivo de Cinzário há um retrato de três figuras numa sala de fusos: uma de traços retos, uma elegante, uma magra e faminta."},
        {"tipo": "nota", "texto": "Os sobreviventes de Cinzário falam mal do protagonista a quem quiser ouvir: ele roubou o arquivo deles."},
    )},
    {"se": {"marca": "cobrador_pago"}, "efeitos": (
        {"tipo": "nota", "texto": "O protagonista pagou o Cobrador com tempo de vida: sente-se mais velho, e Dom Entrelinha sabe exatamente quanto."},
    )},
    {"se": {"marca": "espiao_desmascarado"}, "efeitos": (
        {"tipo": "pista", "texto": "O viajante desmascarado deixou cair a página das entrelinhas: o patrão dele se chama Dom Entrelinha."},
    )},
    {"se": {"reputacao": ("povo_de_vespera", "<=", -1)}, "efeitos": (
        {"tipo": "nota", "texto": "O povo de Véspera culpa o protagonista pelas falhas: ninguém no porto ajuda sem pagamento."},
    )},
    {"se": {"relacao": ("severina", "<=", -1)}, "efeitos": (
        {"tipo": "nota", "texto": "Severina Prumo trata o protagonista com frieza e o mantém longe da sala dela."},
    )},
    {"se": {"relacao": ("tacito", ">=", 1)}, "efeitos": (
        {"tipo": "pista", "texto": "Tácito Rubrica separou tudo o que a Ordem sabe sobre o farol: ele é mais antigo que o próprio porto."},
    )},
)

# --------------------------------------------------------------------------- Ato VI
ATO_6 = MissionScript(
    id="cicatriz-ato-6",
    kind="saga",
    title="A Cicatriz do Multiverso · Ato VI: A primeira contenção",
    place="O coração do Poço do Avesso: o Nó Primordial",
    objective=(
        "Desça ao fundo do Poço do Avesso, chegue ao Bastidor que segura o Nó Primordial, impeça a Desfiadora de "
        "atravessar e diga a última palavra sobre o Nó."
    ),
    beats=(
        "A ruptura avança: o farol de Véspera pisca na cor do Avesso e partes do porto se repetem como eco. O protagonista volta ao Poço do Avesso, mais fundo do que nunca, até onde a Clepsidra só viu de longe.",
        "No fundo está o Nó Primordial: fios de mundos diferentes embolados num nó do tamanho de uma catedral, preso pelo Bastidor, o aro antigo que mantém o tecido esticado (bastidor também é o que fica por trás da cena). O Bastidor está corrompido e cede.",
        "A Desfiadora, uma coisa feita de fios soltos que puxa e não corta, tenta atravessar o Nó por inteiro para o mundo principal. Ela não fez a Costura: só aproveita o rasgo. Pode ser enfrentada, contida pelo Bastidor ou enganada.",
        "Aliados escolhidos e inimigos feitos cobram suas promessas aqui, no pior momento. A vitória é parcial: o protagonista escolhe o destino do Nó (estabilizar o Bastidor, destruir o Nó, alterá-lo ou entregá-lo a quem prometeu).",
        "Ao encerrar o ato, narre a cena final: Véspera sobrevive e a Ordem registra a vitória. Mas o protagonista encontra um documento com o nome de todos da expedição, descrevendo o que ainda não aconteceu, assinado 'A.', que termina assim: 'A primeira ruptura foi apenas uma tentativa. A próxima não precisará de uma dungeon.'",
    ),
    span="cerca de 12 a 15 turnos",
    recommended_level=5,
    final_enemy=("desfiadora", "A Desfiadora", 45, 15),
    markers=(
        ("bastidorAlcancado", "O Bastidor alcançado", "narrativo"),
        ("desfiadoraContida", "A Desfiadora contida", "inimigo"),
        ("destinoDoNo", "Destino do Nó Primordial decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    abertura=(
        "Abra o Ato VI em Véspera, com o farol piscando na cor do Avesso e o porto se repetindo como eco. "
        "Não decida a ação do protagonista."
    ),
    lore=MITOLOGIA,
)

MARCAS_ATO_6 = (
    # Ficam gravadas para a Saga 2.
    {"id": "no_entregue", "descricao": "O Nó Primordial foi entregue a um dos visitantes.", "grupoExclusivo": "no",
     "texto": r"\b(entreg\w*|d(ei|ou)|cedi)\b.{0,40}\b(entrelinha|esquadria|fastio)\b"},
    {"id": "no_destruido", "descricao": "O Nó Primordial foi destruído.", "grupoExclusivo": "no",
     "texto": r"\b(destru\w*|desfiz|desfaz\w*|cort\w*)\b"},
    {"id": "no_alterado", "descricao": "O Nó Primordial foi alterado.", "grupoExclusivo": "no",
     "texto": r"\b(alter\w*|mud\w*|recort\w*|refiz)\b"},
    {"id": "no_estabilizado", "descricao": "O Bastidor foi reforçado e o Nó estabilizado.", "grupoExclusivo": "no",
     "texto": r"\b(estabiliz\w*|reforc\w*|consert\w*|prend\w*|segur\w*)\b"},
    {"id": "desfiadora_destruida", "descricao": "A Desfiadora foi destruída.", "inimigoCaido": "desfiadora"},
    {"id": "desfiadora_contida", "descricao": "A Desfiadora foi contida sem ser destruída.", "inimigoSuperado": "desfiadora"},
)

ENTRADA_ATO_6 = (
    {"se": {"marca": "confia_entrelinha"}, "efeitos": (
        {"tipo": "nota", "texto": "Dom Entrelinha aparece no Nó para cobrar o favor: quer que o Nó não seja destruído, só 'guardado'. Em troca, conhece cada fio do Bastidor."},
        {"tipo": "pista", "texto": "Dom Entrelinha soprou: a Desfiadora não enxerga o que está parado; ela sente o que se move."},
    )},
    {"se": {"marca": "confia_esquadria"}, "efeitos": (
        {"tipo": "nota", "texto": "A Dama Esquadria chega com réguas de luz para recortar o Nó: ajuda a conter a Desfiadora, mas o corte dela leva um pedaço de Véspera."},
        {"tipo": "pista", "texto": "Com as réguas da Dama, o Bastidor pode ser reforçado em três pontos."},
    )},
    {"se": {"marca": "confia_fastio"}, "efeitos": (
        {"tipo": "nota", "texto": "O Senhor Fastio come parte da Desfiadora e a enfraquece, mas cresce a cada fio que engole e não vai embora satisfeito."},
    )},
    {"se": {"marca": "sem_alianca"}, "efeitos": (
        {"tipo": "nota", "texto": "Os três visitantes observam de longe, ofendidos: nenhum ajuda, e um deles pode atrapalhar."},
        {"tipo": "pista", "texto": "Sem dever nada a ninguém, você pode escolher o destino do Nó sem cobrança."},
    )},
    {"se": {"marca": "severina_exposta"}, "efeitos": (
        {"tipo": "nota", "texto": "Severina Prumo, exposta, desce ao Nó por conta própria para cumprir o pedido da Dama Esquadria: pode ser convencida a ajudar ou atrapalhar."},
    )},
    {"se": {"relacao": ("horacia", ">=", 2)}, "efeitos": (
        {"tipo": "elenco", "id": "horacia", "nota": "volta ao Avesso com o protagonista: conhece o caminho até o fundo"},
        {"tipo": "pista", "texto": "Horácia sabe o atalho: um corredor onde o tempo corre a favor de quem desce."},
    )},
    {"se": {"relacao": ("vesta", ">=", 1)}, "efeitos": (
        {"tipo": "elenco", "id": "vesta", "nota": "trouxe a última brasa de Cinzário"},
        {"tipo": "pista", "texto": "A brasa de Vesta queima fios soltos: contra a Desfiadora, é uma arma."},
    )},
    {"se": {"reputacao": ("fiel_da_balanca", ">=", 1)}, "efeitos": (
        {"tipo": "elenco", "id": "lucrecio", "nota": "mandou mercenários da Fiel da Balança, que lutam bem e cobram caro"},
    )},
    {"se": {"marca": "arauto_destruido"}, "efeitos": (
        {"tipo": "nota", "texto": "Com o Arauto destruído, o Senhor Fastio está com mais fome e mais pressa."},
    )},
)

CICATRIZ = Saga(
    id="cicatriz-do-multiverso",
    titulo="A Cicatriz do Multiverso",
    genero="Mistério e fantasia cósmica",
    premissa=(
        "Durante anos, masmorras surgiram pelo mundo e a humanidade aprendeu a explorá-las, estudá-las e lucrar com elas. "
        "Ninguém sabia que eram manifestações de algo maior. Uma masmorra anormal começou a aproximar mundos que deveriam "
        "ficar separados. O mundo não está sendo invadido: está perdendo a capacidade de distinguir a própria realidade das outras."
    ),
    lore=MITOLOGIA,
    atos=(
        Ato(1, "O mundo das masmorras", "Apresentar o mundo e criar vínculo.",
            "Uma expedição desapareceu numa masmorra nova, e os registros dela falam de datas que não batem.",
            "Existem masmorras, e algumas são anormais.",
            "A Ordem do Limiar registra o Poço do Avesso como a primeira masmorra anômala conhecida.",
            ATO_1, marcas=MARCAS_ATO_1, elenco=("severina", "tacito")),
        Ato(2, "A masmorra impossível", "Apresentar o mistério e a identidade da saga.",
            "Dentro do Poço do Avesso, lugares de épocas e mundos diferentes dividem o mesmo corredor.",
            "A masmorra tem regiões de outras épocas e de outros mundos.",
            "Em Véspera, pessoas começam a lembrar de uma festa no cais que nunca aconteceu.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2),
        Ato(3, "A realidade começa a falhar", "Fazer a ameaça passar dos limites da dungeon.",
            "Véspera acorda com uma torre de vidro que ninguém construiu, e um pregoeiro anuncia o dia de amanhã.",
            "As anomalias afetam o mundo principal.",
            "Outras masmorras pelo mundo começam a mostrar anomalias parecidas com as do Poço do Avesso.",
            ATO_3, marcas=MARCAS_ATO_3, entrada=ENTRADA_ATO_3, elenco=("severina", "tacito")),
        Ato(4, "Os outros mundos", "Mostrar o tamanho do universo.",
            "Além do cais dobrado há mundos com histórias próprias. Um deles já acabou.",
            "Existem outras realidades independentes, e a interferência no Nó foi intencional.",
            "A Ordem do Limiar confirma que existem outros mundos, e que pelo menos um deles já acabou.",
            ATO_4, marcas=MARCAS_ATO_4, entrada=ENTRADA_ATO_4),
        Ato(5, "A guerra das intenções", "Introduzir o conflito entre as inteligências.",
            "Três visitantes oferecem ajuda para conter a ruptura. Nenhum diz toda a verdade.",
            "Diferentes inteligências interferem nas masmorras, cada uma com a própria intenção.",
            "O farol de Véspera passa a piscar numa cor que não existe.",
            ATO_5, marcas=MARCAS_ATO_5, entrada=ENTRADA_ATO_5, elenco=("tacito",)),
        Ato(6, "A primeira contenção", "Clímax e preparação da próxima saga.",
            "No fundo do Poço do Avesso, algo tenta atravessar por inteiro.",
            "A primeira masmorra foi alterada de propósito, mas a cadeia de responsáveis segue oculta.",
            "A ruptura para de crescer e a cidade acredita que a crise acabou. As masmorras, porém, começam a mudar.",
            ATO_6, marcas=MARCAS_ATO_6, entrada=ENTRADA_ATO_6),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
    rank_minimo=None,  # Arquivo da Cicatriz: o caso que fez a Guilda nascer fica livre para todo herói
    rank="C",
)

# Sagas 2 e 3 (Fase 1 do plano de conteúdo), cada uma no seu arquivo. Importadas aqui, depois de
# Saga e Ato existirem, para o registro continuar num lugar só.
from app.saga_colmeia import COLMEIA  # noqa: E402
from app.saga_retrato import RETRATO  # noqa: E402
from app.saga_urdume import URDUME  # noqa: E402
from app.saga_ferrugem import FERRUGEM  # noqa: E402
from app.saga_areal import AREAL  # noqa: E402
from app.saga_fendas import FENDAS  # noqa: E402
from app.saga_eras import ERAS  # noqa: E402
from app.saga_avesso import AVESSO  # noqa: E402
from app.saga_herdeiros import HERDEIROS  # noqa: E402
from app.saga_mestres import MESTRES  # noqa: E402
from app.saga_seiva import SEIVA  # noqa: E402
from app.saga_queda import QUEDA  # noqa: E402
from app.saga_lanternas import LANTERNAS  # noqa: E402
from app.saga_legiao import LEGIAO  # noqa: E402
from app.saga_descida import DESCIDA  # noqa: E402

SAGAS: dict[str, Saga] = {CICATRIZ.id: CICATRIZ, COLMEIA.id: COLMEIA, RETRATO.id: RETRATO, URDUME.id: URDUME, FERRUGEM.id: FERRUGEM, AREAL.id: AREAL, ERAS.id: ERAS, AVESSO.id: AVESSO, FENDAS.id: FENDAS, HERDEIROS.id: HERDEIROS, MESTRES.id: MESTRES, SEIVA.id: SEIVA, QUEDA.id: QUEDA, LANTERNAS.id: LANTERNAS, LEGIAO.id: LEGIAO, DESCIDA.id: DESCIDA}
ATOS: dict[str, MissionScript] = {ato.script.id: ato.script for saga in SAGAS.values() for ato in saga.atos if ato.script}


def saga_do_ato(script_id: str) -> tuple[Saga, Ato] | None:
    for saga in SAGAS.values():
        for ato in saga.atos:
            if ato.script and ato.script.id == script_id:
                return saga, ato
    return None


# --------------------------------------------------------------------------- progresso por personagem (Fio da Campanha)


def _fold(text: object) -> str:
    normalized = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _saga(saga_id: str) -> Saga | None:
    return SAGAS.get(saga_id)


def _elenco_base(saga: Saga | None) -> dict:
    return {eid: {"nome": dados["nome"], "papel": dados["papel"], "grupo": dados["grupo"], "relacao": 0,
                  "estado": "conhecido", "sabe": []}
            for eid, dados in (saga.elenco if saga else ())}


def progresso(sheet: dict, saga_id: str) -> dict:
    campanhas = sheet.get("campanhas") if isinstance(sheet.get("campanhas"), dict) else {}
    atual = campanhas.get(saga_id) if isinstance(campanhas.get(saga_id), dict) else {}
    saga = _saga(saga_id)
    elenco = _elenco_base(saga)
    for eid, dados in (atual.get("elenco") or {}).items():
        if eid in elenco and isinstance(dados, dict):
            elenco[eid].update({k: dados[k] for k in ("relacao", "estado", "sabe") if k in dados})
    reputacao = {gid: 0 for gid, _nome in (saga.grupos if saga else ())}
    reputacao.update({k: int(v) for k, v in (atual.get("reputacao") or {}).items() if k in reputacao})
    return {
        "concluidos": [int(n) for n in atual.get("concluidos") or []],
        "decisoes": list(atual.get("decisoes") or []),
        "revelacoes": list(atual.get("revelacoes") or []),
        "eventosGlobais": list(atual.get("eventosGlobais") or []),
        "marcas": list(atual.get("marcas") or []),
        # Contadores de motor que atravessam a saga (enxameAprendeu, tintaNaPele, planosOuvidos...).
        "contadores": dict(atual.get("contadores") or {}),
        "reputacao": reputacao,
        "elenco": elenco,
    }


def estado_do_ato(saga: Saga, ato: Ato, prog: dict) -> str:
    if ato.numero in prog["concluidos"]:
        return "concluido"
    if ato.script is None:
        return "em_breve"
    anteriores = [a.numero for a in saga.atos if a.numero < ato.numero]
    return "disponivel" if all(n in prog["concluidos"] for n in anteriores) else "travado"


def rotulo_relacao(valor: int) -> str:
    if valor >= 2:
        return "confia em você"
    if valor == 1:
        return "simpático a você"
    if valor == 0:
        return "neutro"
    if valor == -1:
        return "desconfiado de você"
    return "hostil a você"


def rotulo_reputacao(valor: int) -> str:
    if valor >= 2:
        return "aliado"
    return {1: "bem-visto", 0: "neutro", -1: "malvisto"}.get(valor, "inimigo")


def aviso_de_nivel(sugerido: int | None, sheet: dict | None) -> dict:
    """Fase 1d: o ato acima do nível do herói avisa no cartão, antes de entrar (antes, só se descobria lá dentro).
    A régua mora em app/guilda.py (cartão 324): a mesma conta vale para missão, campanha e mesa de evento."""
    from app.guilda import aviso_de_nivel as regua

    return regua(sugerido, sheet, alvo="ato")


def publica(saga: Saga, sheet: dict | None) -> dict:
    """O que o jogador pode ver da saga (sem a bíblia do mestre nem segredos dos NPCs)."""
    prog = progresso(sheet or {}, saga.id)
    nomes_grupo = dict(saga.grupos)
    conhecidos = {eid for eid, dados in prog["elenco"].items() if dados["relacao"] or dados["sabe"]}
    from app.banners import banner
    from app.previa import ATOS as textos_atos, etapa_publica

    return {
        "id": saga.id,
        "titulo": saga.titulo,
        "banner": banner(saga.id, saga.titulo, saga.premissa),
        "genero": saga.genero,
        "premissa": saga.premissa,
        "revelacoes": prog["revelacoes"],
        "eventosGlobais": prog["eventosGlobais"],
        "decisoes": prog["decisoes"],
        "relacoes": [
            {"nome": dados["nome"], "papel": dados["papel"], "relacao": rotulo_relacao(dados["relacao"])}
            for eid, dados in prog["elenco"].items() if eid in conhecidos
        ],
        "reputacao": [
            {"grupo": nomes_grupo[gid], "estado": rotulo_reputacao(valor)}
            for gid, valor in prog["reputacao"].items() if valor
        ],
        "atos": [
            {
                "numero": ato.numero,
                "estado": (estado := estado_do_ato(saga, ato, prog)),
                **etapa_publica(*textos_atos.get(ato.script.id if ato.script else "", (ato.titulo, ato.resumo)),
                                visivel=estado in {"disponivel", "concluido"}),
                "roteiroId": ato.script.id if ato.script else None,
                "nivelSugerido": ato.script.recommended_level if ato.script else None,
                **aviso_de_nivel(ato.script.recommended_level if ato.script else None, sheet),
                "banner": banner(f"{saga.id}:{ato.numero}", ato.titulo, ato.resumo,
                                 fechado=estado not in {"disponivel", "concluido"}),
            }
            for ato in saga.atos
        ],
    }


def pode_jogar(sheet: dict, script_id: str) -> str:
    """'' se pode; senão o motivo."""
    achado = saga_do_ato(script_id)
    if achado is None:
        return "Ato desconhecido."
    saga, ato = achado
    estado = estado_do_ato(saga, ato, progresso(sheet, saga.id))
    if estado == "travado":
        return f"Conclua os atos anteriores de {saga.titulo} primeiro."
    if estado == "concluido":
        return "Esse ato já foi concluído por este personagem."
    return ""


def contexto_campanha(sheet: dict, script_id: str) -> dict | None:
    """O que vem dos atos anteriores para o mundo do novo ato."""
    achado = saga_do_ato(script_id)
    if achado is None:
        return None
    saga, ato = achado
    prog = progresso(sheet, saga.id)
    # Fios entre sagas: as marcas que o mesmo personagem deixou nas outras sagas (o destino do Nó, da
    # Desfiadora...). Só leitura: a entrada do ato pode reagir a elas com {"outraSaga": (saga, marca)}.
    campanhas = sheet.get("campanhas") if isinstance(sheet.get("campanhas"), dict) else {}
    outras = {sid: list(dados.get("marcas") or []) for sid, dados in campanhas.items()
              if sid != saga.id and isinstance(dados, dict) and dados.get("marcas")}
    return {"id": saga.id, "titulo": saga.titulo, "ato": ato.numero, "atoTitulo": ato.titulo, **prog,
            "outrasSagas": outras}


# --------------------------------------------------------------------------- entrada do ato: consequências


def _compara(valor: int, operador: str, alvo: int) -> bool:
    return {"<=": valor <= alvo, ">=": valor >= alvo, "==": valor == alvo, "<": valor < alvo, ">": valor > alvo}[operador]


def condicao_vale(cond: dict, campanha: dict) -> bool:
    if "marca" in cond:
        return cond["marca"] in (campanha.get("marcas") or [])
    if "reputacao" in cond:
        grupo, operador, alvo = cond["reputacao"]
        return _compara(int((campanha.get("reputacao") or {}).get(grupo, 0)), operador, int(alvo))
    if "relacao" in cond:
        eid, operador, alvo = cond["relacao"]
        return _compara(int(((campanha.get("elenco") or {}).get(eid) or {}).get("relacao", 0)), operador, int(alvo))
    if "contador" in cond:
        nome, operador, alvo = cond["contador"]
        return _compara(valor_contador(campanha, nome), operador, int(alvo))
    if "todas" in cond:
        return all(condicao_vale(c, campanha) for c in cond["todas"])
    if "outraSaga" in cond:
        sid, marca = cond["outraSaga"]
        return marca in ((campanha.get("outrasSagas") or {}).get(sid) or [])
    if "nenhuma" in cond:
        return not any(condicao_vale(c, campanha) for c in cond["nenhuma"])
    return False


def valor_contador(campanha: dict | None, nome: str) -> int:
    """Contador da saga como número: listas contam itens (tipos de dano que o enxame aprendeu)."""
    valor = ((campanha or {}).get("contadores") or {}).get(nome)
    if isinstance(valor, list):
        return len(valor)
    try:
        return int(valor or 0)
    except (TypeError, ValueError):
        return 0


def _npc_do_elenco(dados: dict, local: str, nota: str = "") -> dict:
    lembra = "; ".join(item["conteudo"] for item in dados.get("sabe") or [])[:170]
    npc = {
        "nome": dados["nome"], "papel": dados["papel"],
        "personalidade": "", "objetivos": "", "conhecimentos": lembra,
        "relacoes": f"com o protagonista: {rotulo_relacao(int(dados.get('relacao') or 0))}",
        # Local fica em aberto até a cena ser definida (o "lugar" da aventura é uma região, não um ponto).
        "notas": nota[:180], "presente": True, "local": local, "recorrente": True,
    }
    confirmar(npc, rotulo_relacao(int(dados.get("relacao") or 0)), str(dados["papel"] or ""))
    return npc


def aplicar_entrada(world: dict, campanha: dict | None, script_id: str) -> list[str]:
    """Aplica no mundo novo o que os atos anteriores decidiram. Devolve notas para o narrador."""
    achado = saga_do_ato(script_id)
    if not campanha or achado is None:
        return []
    from app.engine.npcs import preparar_atores

    _saga_obj, ato = achado
    local = str(world.get("local") or world.get("lugar") or "")
    notas: list[str] = []
    npcs = list(world.get("npcs") or [])
    elenco = campanha.get("elenco") or {}

    def por_no_mundo(eid: str, nota: str = "") -> None:
        dados = elenco.get(eid)
        if dados and not any(_fold(n.get("nome")) == _fold(dados["nome"]) for n in npcs if isinstance(n, dict)):
            npcs.append(_npc_do_elenco(dados, str(world.get("local") or ""), nota))

    for eid in ato.elenco:
        por_no_mundo(eid)
    for regra in ato.entrada:
        if not condicao_vale(regra["se"], campanha):
            continue
        for efeito in regra["efeitos"]:
            tipo = efeito["tipo"]
            if tipo == "pista":
                world["pistas"] = [*(world.get("pistas") or []), efeito["texto"]][-20:]
            elif tipo == "elenco":
                por_no_mundo(efeito["id"], efeito.get("nota", ""))
                notas.append(f"{elenco.get(efeito['id'], {}).get('nome', efeito['id'])} {efeito.get('nota', 'está aqui')}.")
            elif tipo == "objeto":
                objeto = json.loads(json.dumps(efeito["objeto"]))
                objeto["local"] = objeto.get("local") or local
                world["objetos"] = [o for o in world.get("objetos") or [] if o.get("id") != objeto["id"]] + [objeto]
            elif tipo == "ator":
                if not any(i.get("id") == efeito["inimigo"]["id"] for i in world.get("inimigos") or []):
                    world["inimigos"] = [*(world.get("inimigos") or []), dict(efeito["inimigo"])]
                    preparar_atores(world, (efeito["ator"],))
            elif tipo == "nota":
                notas.append(efeito["texto"])
            elif tipo == "escalar":
                alvo = next((i for i in world.get("inimigos") or [] if i.get("id") == efeito["inimigo"]), None)
                if alvo is not None:
                    from app.engine.sagas_motor import escalar_inimigo

                    escalar_inimigo(alvo, int(efeito.get("vida") or 0), int(efeito.get("ataque") or 0))
                if efeito.get("nota"):
                    notas.append(efeito["nota"])
    from app.engine.sagas_motor import preparar_ato

    notas.extend(preparar_ato(world, campanha, dict(ato.mundo)))
    world["npcs"] = npcs[:6]
    if notas:
        world["campanha"] = {**campanha, "notasDeEntrada": notas}
    return notas


def memoria_inicial(campanha: dict | None, turno: int = 0) -> dict:
    """Semente da Memory Engine do novo ato: decisões anteriores e o que cada recorrente lembra."""
    if not campanha:
        return {}
    eventos, conhecimentos = [], []
    for indice, decisao in enumerate(campanha.get("decisoes") or []):
        eventos.append({"tipo": "campanha", "descricao": decisao, "origem": "motor", "confirmacao": "confirmado",
                        "importancia": 5, "turno": turno, "dedup": f"campanha|decisao|{indice}"})
    for indice, revelacao in enumerate(campanha.get("revelacoes") or []):
        eventos.append({"tipo": "campanha", "descricao": f"Já descoberto: {revelacao}", "origem": "motor",
                        "confirmacao": "confirmado", "importancia": 4, "turno": turno, "dedup": f"campanha|revelacao|{indice}"})
    for dados in (campanha.get("elenco") or {}).values():
        for item in dados.get("sabe") or []:
            conhecimentos.append({"npc": dados["nome"], "tipo": "conhecimento", "conteudo": item["conteudo"],
                                  "origem": item.get("origem") or "ato anterior", "turno": turno})
    return {"eventos": eventos, "conhecimentos": conhecimentos}


def formatar_campanha(campanha: dict | None) -> str:
    """Bloco do roteiro para o narrador: o que o personagem já viveu nesta saga."""
    if not campanha:
        return ""
    linhas = [f"CAMPANHA: {campanha.get('titulo')} — Ato {campanha.get('ato')}: {campanha.get('atoTitulo')}."]
    if campanha.get("revelacoes"):
        linhas.append("O protagonista já descobriu (pode usar): " + " ".join(campanha["revelacoes"]))
    if campanha.get("decisoes"):
        linhas.append("Decisões em atos anteriores (são fatos; têm consequência aqui): " + " | ".join(campanha["decisoes"]))
    relacoes = [f"{d['nome']} ({rotulo_relacao(int(d.get('relacao') or 0))})"
                for d in (campanha.get("elenco") or {}).values() if d.get("relacao") or d.get("sabe")]
    if relacoes:
        linhas.append("Personagens recorrentes e a relação com o protagonista: " + "; ".join(relacoes)
                      + ". Eles lembram só do que viveram com ele (ver MEMÓRIA ESTRUTURADA).")
    saga = _saga(str(campanha.get("id") or ""))
    grupos = saga.grupos if saga else GRUPOS
    reputacao = [f"{nome}: {rotulo_reputacao(int((campanha.get('reputacao') or {}).get(gid, 0)))}"
                 for gid, nome in grupos if (campanha.get("reputacao") or {}).get(gid)]
    if reputacao:
        linhas.append("Reputação com os grupos: " + "; ".join(reputacao) + ".")
    for nota in campanha.get("notasDeEntrada") or []:
        linhas.append("Consequência em vigor: " + nota)
    if campanha.get("eventosGlobais"):
        linhas.append("Estado do mundo principal: " + " ".join(campanha["eventosGlobais"]))
    linhas.append("Não antecipe revelações de atos seguintes.")
    return "\n".join(linhas)


# --------------------------------------------------------------------------- fim do ato: o que fica


def _objeto(world: dict, oid: str) -> dict | None:
    return next((o for o in world.get("objetos") or [] if isinstance(o, dict) and o.get("id") == oid), None)


def _marca_vale(marca: dict, world: dict, desfecho: str, saga: Saga | None = None, campanha: dict | None = None) -> bool:
    if marca.get("bloqueadaSe") and campanha is not None and condicao_vale(marca["bloqueadaSe"], campanha):
        return False  # a escolha não está mais ao alcance (ex.: tinta demais na pele)
    if marca.get("mundo"):
        chave, esperado = marca["mundo"]
        return world.get(chave) == esperado
    if marca.get("atorRevelado"):
        segredos = (world.get("segredos") or {}).get("atores") or []
        return any(a.get("id") == marca["atorRevelado"] and a.get("revelado") for a in segredos)
    if marca.get("inimigoSuperado"):
        alvo = next((i for i in world.get("inimigos") or [] if i.get("id") == marca["inimigoSuperado"]), None)
        return bool(alvo and alvo.get("superado"))
    if marca.get("inimigoCaido"):
        alvo = next((i for i in world.get("inimigos") or [] if i.get("id") == marca["inimigoCaido"]), None)
        return bool(alvo and int(alvo.get("vida") or 0) <= 0 and not alvo.get("superado"))
    if marca.get("elencoAcompanha"):
        nome = dict(saga.elenco if saga else ELENCO).get(marca["elencoAcompanha"], {}).get("nome", "")
        from app.engine.objetos import npcs_presentes

        return any(_fold(presente) == _fold(nome) for presente in npcs_presentes(world))
    if marca.get("objeto"):
        oid, portadores = marca["objeto"]
        objeto = _objeto(world, oid)
        if objeto is not None and objeto.get("portador"):
            # O estado do motor decide: com quem o objeto ficou.
            return any(_fold(objeto["portador"]) == _fold(p) for p in portadores)
    from app.engine.acao_comum import afirma

    # Cartão 406: o desfecho que nega a saída ("não fecho o portão") não a marca.
    return bool(marca.get("texto") and afirma(marca["texto"], _fold(desfecho)))


def _relacao_pela_disposicao(texto: str) -> int:
    t = _fold(texto)
    if re.search(r"\b(alia\w*|amig\w*|confi\w*|grat\w*|leal)\b", t):
        return 1
    if re.search(r"\b(hostil|odei\w*|furios\w*|traid\w*|inimig\w*|desconfi\w*)\b", t):
        return -1
    return 0


def registrar_conclusao(sheet: dict, world: dict, conhecimentos: dict | None = None) -> dict:
    """Ato concluído: revelação, evento global, marcas, reputação e elenco vão para a ficha. Idempotente."""
    campanha = world.get("campanha") if isinstance(world.get("campanha"), dict) else None
    if not campanha:
        return sheet
    achado = saga_do_ato(str(world.get("roteiroId") or ""))
    if achado is None:
        return sheet
    saga, ato = achado
    prog = progresso(sheet, saga.id)
    if ato.numero in prog["concluidos"]:
        return sheet
    prog["concluidos"] = sorted({*prog["concluidos"], ato.numero})
    prog["revelacoes"].append(ato.revelacao)
    if ato.evento_global:
        prog["eventosGlobais"].append(ato.evento_global)
    final = next((m["id"] for m in world.get("marcosConclusao") or [] if m.get("tipo") == "final"), None)
    escolha = (world.get("progressoConclusao") or {}).get(final) if final else None
    desfecho = escolha if isinstance(escolha, str) else ""
    if desfecho.strip():
        prog["decisoes"].append(f"Ato {ato.numero}: {desfecho.strip()[:160]}")
    from app.engine.sagas_motor import atualizar_contadores

    prog["contadores"] = atualizar_contadores(prog["contadores"], world)
    campanha = {**campanha, "contadores": prog["contadores"]}

    grupos_usados: set[str] = set()
    for marca in ato.marcas:
        exclusivo = marca.get("grupoExclusivo")
        if exclusivo and exclusivo in grupos_usados:
            continue
        if not _marca_vale(marca, world, desfecho, saga, campanha):
            continue
        if exclusivo:
            grupos_usados.add(exclusivo)
        prog["marcas"].append(marca["id"])
        prog["decisoes"].append(f"Ato {ato.numero}: {marca['descricao']}")
        for grupo, delta in (marca.get("reputacao") or {}).items():
            if grupo in prog["reputacao"]:
                prog["reputacao"][grupo] = max(-3, min(3, prog["reputacao"][grupo] + int(delta)))
        for eid, delta in (marca.get("relacoes") or {}).items():
            if eid in prog["elenco"]:
                prog["elenco"][eid]["relacao"] = max(-3, min(3, int(prog["elenco"][eid]["relacao"]) + int(delta)))

    # Recorrentes: a disposição narrada no fim do ato e o que eles presenciaram (Memory Engine).
    for eid, dados in prog["elenco"].items():
        npc = next((n for n in world.get("npcs") or [] if isinstance(n, dict) and _fold(n.get("nome")) == _fold(dados["nome"])), None)
        inicial = int(((campanha.get("elenco") or {}).get(eid) or {}).get("relacao") or 0)
        # Só conta a disposição que mudou no ato; o rótulo posto na entrada não é uma reação nova.
        if npc and npc.get("disposicao") and _fold(npc["disposicao"]) != _fold(rotulo_relacao(inicial)):
            dados["relacao"] = max(-3, min(3, int(dados["relacao"]) + _relacao_pela_disposicao(npc["disposicao"])))
        lembra = [{"conteudo": item["conteudo"][:200], "origem": f"Ato {ato.numero}"}
                  for item in (conhecimentos or {}).get(dados["nome"], []) if item.get("tipo") in {"presenciado", "recebido", "conhecimento"}]
        if lembra:
            antigos = [s for s in dados.get("sabe") or [] if s not in lembra]
            dados["sabe"] = (antigos + lembra)[-8:]

    novo = dict(sheet)
    campanhas = dict(novo.get("campanhas") or {})
    campanhas[saga.id] = prog
    novo["campanhas"] = campanhas
    return novo


def nomes_do_elenco(world: dict) -> list[str]:
    """Nomes dos recorrentes da saga do mundo (para buscar o que cada um presenciou)."""
    campanha = world.get("campanha") if isinstance(world.get("campanha"), dict) else None
    saga = _saga(str((campanha or {}).get("id") or ""))
    return [dados["nome"] for _eid, dados in (saga.elenco if saga else ())]


def ajustar_reputacao(sheet: dict, saga_id: str, deltas: dict) -> dict:
    """ECHO: uma facção da saga soube de algo e mudou de opinião no meio do ato (mesma reputação da campanha)."""
    saga = _saga(saga_id)
    if saga is None or not deltas:
        return sheet
    prog = progresso(sheet, saga_id)
    mudou = False
    for grupo, delta in deltas.items():
        if grupo in prog["reputacao"]:
            prog["reputacao"][grupo] = max(-3, min(3, prog["reputacao"][grupo] + int(delta)))
            mudou = True
    if not mudou:
        return sheet
    novo = dict(sheet)
    campanhas = dict(novo.get("campanhas") or {})
    campanhas[saga_id] = {**(campanhas.get(saga_id) or {}), "reputacao": prog["reputacao"]}
    novo["campanhas"] = campanhas
    return novo
