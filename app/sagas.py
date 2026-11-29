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
from dataclasses import dataclass, field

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
"""


@dataclass(frozen=True)
class Ato:
    numero: int
    titulo: str
    funcao: str
    resumo: str  # o que o jogador vê antes de jogar
    revelacao: str  # o que o jogador passa a saber ao concluir
    evento_global: str  # o que muda no mundo principal ao concluir
    script: MissionScript | None = None  # None = ainda não jogável
    # Fio da Campanha: o que o servidor lê no fim do ato e aplica no começo do próximo.
    marcas: tuple[dict, ...] = ()  # decisões detectadas pelo estado (e, na falta, pelo desfecho)
    entrada: tuple[dict, ...] = ()  # regras "se X aconteceu antes, então Y" ao abrir o ato
    elenco: tuple[str, ...] = ()  # personagens recorrentes presentes ao abrir o ato


@dataclass(frozen=True)
class Saga:
    id: str
    titulo: str
    genero: str
    premissa: str
    lore: str
    atos: tuple[Ato, ...] = field(default_factory=tuple)
    elenco: tuple[tuple[str, dict], ...] = ()  # (id, {nome, papel, grupo})
    grupos: tuple[tuple[str, str], ...] = ()  # (id, nome) com reputação


# --------------------------------------------------------------------------- elenco recorrente e grupos
ELENCO = (
    ("odilia", {"nome": "Odília Prumo", "papel": "mestra da Ordem do Limiar", "grupo": "ordem_do_limiar"}),
    ("tobias", {"nome": "Tobias Sinete", "papel": "arquivista da Ordem do Limiar", "grupo": "ordem_do_limiar"}),
    ("mirela", {"nome": "Mirela Vau", "papel": "líder da Expedição Clepsidra", "grupo": "ordem_do_limiar"}),
    ("bartolo", {"nome": "Bartolo Dízimo", "papel": "agente da Companhia Vela Parda", "grupo": "vela_parda"}),
)
GRUPOS = (("ordem_do_limiar", "Ordem do Limiar"), ("vela_parda", "Companhia Vela Parda"))

MARCAS_ATO_1 = (
    # O estado do caderno (com quem ficou) decide; o texto do desfecho só vale se o caderno ficou no chão.
    {"id": "caderno_com_ordem", "descricao": "O caderno de Mirela foi entregue à Ordem do Limiar.",
     "objeto": ("caderno_mirela", ("Odília Prumo", "Tobias Sinete")),
     "texto": r"\b(entreg\w*|lev\w*|devolv\w*)\b.{0,40}\b(ordem|odilia|tobias)\b",
     "reputacao": {"ordem_do_limiar": 1}, "relacoes": {"odilia": 1, "tobias": 1}, "grupoExclusivo": "caderno"},
    {"id": "caderno_vendido", "descricao": "O caderno de Mirela foi negociado com a Companhia Vela Parda.",
     "objeto": ("caderno_mirela", ("Bartolo Dízimo",)),
     "texto": r"\b(vend\w*|negoci\w*|troc\w*)\b.{0,40}\b(vela parda|bartolo)\b",
     "reputacao": {"vela_parda": 1, "ordem_do_limiar": -1}, "relacoes": {"bartolo": 1, "odilia": -1}, "grupoExclusivo": "caderno"},
    {"id": "caderno_com_protagonista", "descricao": "O protagonista ficou com o caderno de Mirela.",
     "objeto": ("caderno_mirela", ("protagonista",)),
     "texto": r"\b(fic\w* com|guard\w*|lev\w* comigo|mantenh\w*)\b",
     "grupoExclusivo": "caderno"},
    {"id": "bartolo_desmascarado", "descricao": "Bartolo Dízimo foi desmascarado como receptador da Clepsidra.",
     "atorRevelado": "bartolo", "reputacao": {"vela_parda": -2, "ordem_do_limiar": 1}, "relacoes": {"bartolo": -2}},
)

ENTRADA_ATO_2 = (
    {"se": {"marca": "caderno_com_ordem"}, "efeitos": (
        {"tipo": "pista", "texto": "Cópia da Ordem: a última página do caderno de Mirela fala de uma câmara 'onde as horas giram ao contrário'."},
        {"tipo": "elenco", "id": "tobias", "nota": "veio junto, mandado por Odília, para registrar tudo"},
    )},
    {"se": {"marca": "caderno_com_protagonista"}, "efeitos": (
        {"tipo": "objeto", "objeto": {"id": "caderno_mirela", "nome": "caderno de Mirela", "termos": ["caderno", "diario"],
                                       "local": "", "portador": "protagonista"}},
        {"tipo": "pista", "texto": "No caderno de Mirela, a letra envelhece de página em página, como se escrita ao longo de anos."},
    )},
    {"se": {"marca": "caderno_vendido"}, "efeitos": (
        {"tipo": "ator", "inimigo": {"id": "agente_vela", "nome": "Homem de luvas de couro", "vida": 9, "vidaMax": 9,
                                     "ca": 12, "ativo": False, "ataque": 3, "dado": 6},
         "ator": {"id": "agente_vela", "perfil": "contrabandista", "nomePublico": "Homem de luvas de couro",
                  "referencia": "homem de luvas de couro", "nomeReal": "Agente da Vela Parda",
                  "identidade": "foi mandado por Bartolo, que leu o caderno, para pegar o registro do futuro antes do protagonista",
                  "segredo": "tem uma cópia do mapa do caderno de Mirela", "termos": ["agente da vela parda", "mandado por bartolo"],
                  "locais": ["templo", "fortaleza", "floresta", "camara"], "inimigoId": "agente_vela",
                  "rotaFuga": "por uma fenda no sal", "destinoFuga": ["fenda", "saida"],
                  "pistasParaIdentificar": 2,
                  "pistas": [
                      {"id": "selo", "metodo": "observar", "cd": 12, "peso": 1,
                       "texto": "As luvas de couro do homem têm o selo de uma vela parda, gasto de tanto uso."},
                      {"id": "mapa", "metodo": "investigar", "cd": 13, "peso": 1,
                       "texto": "Ele consulta um mapa copiado à mão, com a letra de Mirela Vau."},
                  ]}},
    )},
    {"se": {"reputacao": ("vela_parda", "<=", -1)}, "efeitos": (
        {"tipo": "nota", "texto": "A Companhia Vela Parda sabe que o protagonista expôs Bartolo: quem for da Vela Parda no Poço o trata como inimigo."},
    )},
    {"se": {"relacao": ("odilia", ">=", 1)}, "efeitos": (
        {"tipo": "pista", "texto": "Odília ensinou o sinal da Ordem para pedir socorro no Poço: três batidas, uma pausa, uma batida."},
    )},
)

MARCAS_ATO_2 = (
    {"id": "vigia_convencido", "descricao": "O Vigia do Relógio Partido foi superado sem ser destruído.", "inimigoSuperado": "vigia_relogio"},
    {"id": "vigia_destruido", "descricao": "O Vigia do Relógio Partido foi destruído.", "inimigoCaido": "vigia_relogio"},
    {"id": "registro_com_protagonista", "descricao": "O protagonista guardou o registro do futuro.",
     "objeto": ("registro_futuro", ("protagonista",)), "texto": r"\b(guard\w*|fic\w* com|lev\w* comigo)\b", "grupoExclusivo": "registro"},
    {"id": "registro_destruido", "descricao": "O registro do futuro foi destruído.", "texto": r"\b(destru\w*|queim\w*|rasg\w*)\b",
     "grupoExclusivo": "registro"},
    {"id": "registro_com_ordem", "descricao": "O registro do futuro foi entregue à Ordem.",
     "objeto": ("registro_futuro", ("Odília Prumo", "Tobias Sinete")), "texto": r"\b(entreg\w*)\b.{0,40}\b(ordem|odilia|tobias)\b",
     "reputacao": {"ordem_do_limiar": 1}, "grupoExclusivo": "registro"},
    {"id": "mirela_resgatada", "descricao": "Mirela Vau saiu do Poço com o protagonista.", "elencoAcompanha": "mirela",
     "relacoes": {"mirela": 2}},
)


# --------------------------------------------------------------------------- Ato I
ATO_1 = MissionScript(
    id="cicatriz-ato-1",
    kind="saga",
    title="A Cicatriz do Multiverso · Ato I: O mundo das dungeons",
    place="Porto de Véspera e as Salinas do Sul",
    objective=(
        "A Ordem do Limiar procura notícias da Expedição Clepsidra, que entrou numa dungeon recém-surgida "
        "nas salinas e não voltou. Descubra o que houve antes de decidir o que fazer com a estrutura."
    ),
    beats=(
        "Na sede da Ordem do Limiar (a guilda que cartografa dungeons; 'limiar' é a soleira entre dois lugares), a mestra Odília Prumo convoca o protagonista. Prumo é o fio que mostra o que está reto: ela quer ordem e números exatos. Uma estrutura nova surgiu nas Salinas do Sul e foi apelidada de Poço Inverso.",
        "A Expedição Clepsidra (clepsidra é o relógio de água) entrou há três dias, liderada por Mirela Vau (vau: a passagem rasa por onde se atravessa um rio), e não voltou. O arquivista Tobias Sinete (sinete: o selo que garante um registro) mostra os diários dela: as datas não batem, e uma entrada está datada de duas semanas no futuro.",
        "Relatos contraditórios: Bartolo Dízimo, da Companhia Vela Parda, que financia expedições em troca da décima parte do que se acha, jura que a Clepsidra voltou ontem à noite; os guardas da estrada dizem que ninguém saiu. Recompensas e interesses comerciais disputam o protagonista.",
        "Nas salinas, o Poço Inverso desce, mas quem desce sente que está subindo. O sal ao redor cristalizou em formas de uma arquitetura que ninguém conhece. Primeiros indícios de que algo está errado com o tempo e com o lugar.",
        "Na boca do Poço, o protagonista encontra o caderno de Mirela Vau. A última página está assinada só com 'A.' e diz que outra expedição entrará depois da Clepsidra, descrevendo detalhes do próprio protagonista. Ele decide: entrar, levar o caderno à Ordem ou negociá-lo com a Vela Parda.",
    ),
    span="cerca de 8 a 10 turnos",
    recommended_level=1,
    markers=(
        ("registrosExaminados", "Registros da Clepsidra examinados", "narrativo"),
        ("relatosConfrontados", "Relatos contraditórios esclarecidos", "narrativo"),
        ("bocaDoPoco", "Boca do Poço Inverso alcançada", "narrativo"),
        ("destinoDoCaderno", "Destino do caderno de Mirela decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "bartolo",
            "perfil": "comerciante",
            "nomePublico": "Bartolo Dízimo",
            "referencia": "Bartolo Dízimo",
            "nomeReal": "Bartolo Dízimo, receptador da Clepsidra",
            "identidade": "comprou da Expedição Clepsidra, na véspera do sumiço, um fragmento de sal que marca uma hora que não existe; mente que ela voltou para esconder a compra",
            "segredo": "o fragmento está trancado no escritório da Vela Parda, junto com um recibo assinado por Mirela Vau",
            "termos": ["receptador"],
            "locais": ["vela parda", "escritorio", "companhia"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "relatosConfrontados",
            "pistas": [
                {"id": "recibo", "metodo": "investigar", "cd": 13, "peso": 2,
                 "texto": "Entre os papéis da Vela Parda há um recibo de compra assinado por Mirela Vau, datado da véspera do sumiço."},
                {"id": "maos", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "Bartolo esfrega sal cristalizado dos dedos enquanto fala, um sal que brilha como o das salinas."},
                {"id": "versao", "metodo": "conversar", "cd": 13, "peso": 1,
                 "texto": "Pressionado, Bartolo muda a hora em que 'viu a Clepsidra voltar' e evita olhar para a gaveta trancada."},
                {"id": "gaveta", "metodo": "arredores", "cd": 14, "peso": 1,
                 "texto": "A gaveta trancada do escritório está fria ao toque, como se guardasse algo que não pertence a este lugar."},
            ],
        },
    ),
    objetos=(
        {"id": "caderno_mirela", "nome": "caderno de Mirela", "termos": ["caderno", "diario"], "local": "boca do poço", "portador": ""},
    ),
    abertura=(
        "Abra o Ato I na sede da Ordem do Limiar, em Porto de Véspera. Mostre a mestra Odília Prumo e o pedido: "
        "notícias da Expedição Clepsidra. Não decida a ação do protagonista."
    ),
    lore=MITOLOGIA,
)

# --------------------------------------------------------------------------- Ato II
ATO_2 = MissionScript(
    id="cicatriz-ato-2",
    kind="saga",
    title="A Cicatriz do Multiverso · Ato II: A dungeon impossível",
    place="Poço Inverso, nas Salinas do Sul",
    objective=(
        "Atravesse o Poço Inverso, descubra o destino da Expedição Clepsidra e encontre o que guarda o coração da dungeon."
    ),
    beats=(
        "Dentro do Poço, setores que não deveriam coexistir: um templo de uma civilização desaparecida, com orações a um céu de duas luas; uma fortaleza de outra época, de pedra nova e armas que ninguém fabrica; uma floresta de criaturas desconhecidas crescendo de dentro do sal.",
        "Uma região onde o tempo anda de outro jeito: uma tocha queima ao contrário, um passo dado agora deixa pegada ontem. Há escolhas de caminho, enigmas e consequências; nada obriga a lutar.",
        "Mirela Vau é encontrada viva, mas mais velha do que deveria: para ela, passaram-se anos. Ela fala da Costura como um boato e de três tipos de 'visitantes' que já viu no Poço, sem saber quem são.",
        "No coração do Poço, numa câmara de engrenagens quebradas, o Vigia do Relógio Partido, um guardião feito de bronze e sal que conta horas que não existem, bloqueia a passagem. Pode ser enfrentado, contornado com astúcia ou convencido (ele obedece a quem mostrar uma hora que ele reconheça).",
        "Na câmara está um registro de expedição na letra do próprio protagonista, datado de semanas no futuro, assinado também por 'A.'. Ele decide o que fazer com o registro: ler, guardar, destruir ou entregar à Ordem.",
    ),
    span="cerca de 10 a 12 turnos",
    recommended_level=2,
    final_enemy=("vigia_relogio", "Vigia do Relógio Partido", 18, 13),
    markers=(
        ("setoresAtravessados", "Setores impossíveis atravessados", "narrativo"),
        ("clepsidraEncontrada", "Destino da Clepsidra descoberto", "narrativo"),
        ("vigiaSuperado", "Vigia do Relógio Partido superado", "inimigo"),
        ("registroDoFuturo", "Destino do registro do futuro decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    objetos=(
        {"id": "registro_futuro", "nome": "registro do futuro", "termos": ["registro", "relato da expedicao"],
         "local": "câmara do relógio", "portador": ""},
    ),
    abertura=(
        "Abra o Ato II na descida do Poço Inverso: quem desce sente que sobe. Mostre o primeiro setor impossível. "
        "Não decida a ação do protagonista."
    ),
    lore=MITOLOGIA,
)

CICATRIZ = Saga(
    id="cicatriz-do-multiverso",
    titulo="A Cicatriz do Multiverso",
    genero="Mistério e fantasia cósmica",
    premissa=(
        "Durante anos, dungeons surgiram pelo mundo e a humanidade aprendeu a explorá-las, estudá-las e lucrar com elas. "
        "Ninguém sabia que eram manifestações de algo maior. Uma dungeon anormal começou a aproximar mundos que deveriam "
        "ficar separados. O mundo não está sendo invadido: está perdendo a capacidade de distinguir a própria realidade das outras."
    ),
    lore=MITOLOGIA,
    atos=(
        Ato(1, "O mundo das dungeons", "Apresentar o mundo e criar vínculo.",
            "Uma expedição desapareceu numa dungeon nova, e os registros dela falam de datas que não batem.",
            "Existem dungeons, e algumas são anormais.",
            "A Ordem do Limiar registra o Poço Inverso como a primeira dungeon anômala conhecida.",
            ATO_1, marcas=MARCAS_ATO_1, elenco=("odilia", "tobias")),
        Ato(2, "A dungeon impossível", "Apresentar o mistério e a identidade da saga.",
            "Dentro do Poço Inverso, lugares de épocas e mundos diferentes dividem o mesmo corredor.",
            "A dungeon tem regiões de outras épocas e de outros mundos.",
            "Em Véspera, pessoas começam a lembrar de uma festa no cais que nunca aconteceu.",
            ATO_2, marcas=MARCAS_ATO_2, entrada=ENTRADA_ATO_2),
        Ato(3, "A realidade começa a falhar", "Fazer a ameaça passar dos limites da dungeon.",
            "Em breve.", "As anomalias afetam o mundo principal.", ""),
        Ato(4, "Os outros mundos", "Mostrar o tamanho do universo.",
            "Em breve.", "Existem outras realidades independentes.", ""),
        Ato(5, "A guerra das intenções", "Introduzir o conflito entre as inteligências.",
            "Em breve.", "Diferentes inteligências interferem nas dungeons.", ""),
        Ato(6, "A primeira contenção", "Clímax e preparação da próxima saga.",
            "Em breve.", "A primeira dungeon foi alterada de propósito, mas a cadeia de responsáveis segue oculta.", ""),
    ),
    elenco=ELENCO,
    grupos=GRUPOS,
)

SAGAS: dict[str, Saga] = {CICATRIZ.id: CICATRIZ}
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


def publica(saga: Saga, sheet: dict | None) -> dict:
    """O que o jogador pode ver da saga (sem a bíblia do mestre nem segredos dos NPCs)."""
    prog = progresso(sheet or {}, saga.id)
    nomes_grupo = dict(saga.grupos)
    conhecidos = {eid for eid, dados in prog["elenco"].items() if dados["relacao"] or dados["sabe"]}
    return {
        "id": saga.id,
        "titulo": saga.titulo,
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
            for gid, valor in prog["reputacao"].items() if prog["concluidos"]
        ],
        "atos": [
            {
                "numero": ato.numero,
                "titulo": ato.titulo,
                "resumo": ato.resumo,
                "estado": estado_do_ato(saga, ato, prog),
                "roteiroId": ato.script.id if ato.script else None,
                "nivelSugerido": ato.script.recommended_level if ato.script else None,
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
    return {"id": saga.id, "titulo": saga.titulo, "ato": ato.numero, "atoTitulo": ato.titulo, **prog}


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
    return False


def _npc_do_elenco(dados: dict, local: str, nota: str = "") -> dict:
    lembra = "; ".join(item["conteudo"] for item in dados.get("sabe") or [])[:170]
    return {
        "nome": dados["nome"], "papel": dados["papel"], "disposicao": rotulo_relacao(int(dados.get("relacao") or 0)),
        "personalidade": "", "objetivos": "", "conhecimentos": lembra,
        "relacoes": f"com o protagonista: {rotulo_relacao(int(dados.get('relacao') or 0))}",
        "notas": nota[:180], "presente": True, "local": local, "recorrente": True,
    }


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
            npcs.append(_npc_do_elenco(dados, local, nota))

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
    reputacao = [f"{nome}: {rotulo_reputacao(int((campanha.get('reputacao') or {}).get(gid, 0)))}"
                 for gid, nome in GRUPOS if (campanha.get("reputacao") or {}).get(gid)]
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


def _marca_vale(marca: dict, world: dict, desfecho: str) -> bool:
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
        nome = dict(ELENCO).get(marca["elencoAcompanha"], {}).get("nome", "")
        return any(_fold(n.get("nome")) == _fold(nome) and n.get("presente", True) is not False
                   for n in world.get("npcs") or [] if isinstance(n, dict))
    if marca.get("objeto"):
        oid, portadores = marca["objeto"]
        objeto = _objeto(world, oid)
        if objeto is not None and objeto.get("portador"):
            # O estado do motor decide: com quem o objeto ficou.
            return any(_fold(objeto["portador"]) == _fold(p) for p in portadores)
    return bool(marca.get("texto") and re.search(marca["texto"], _fold(desfecho)))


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

    grupos_usados: set[str] = set()
    for marca in ato.marcas:
        exclusivo = marca.get("grupoExclusivo")
        if exclusivo and exclusivo in grupos_usados:
            continue
        if not _marca_vale(marca, world, desfecho):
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
        if npc and npc.get("disposicao"):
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
