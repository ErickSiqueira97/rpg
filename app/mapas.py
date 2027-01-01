"""Mapas do mundo em dois níveis, no mesmo contrato (docs/mapas/MAPA-SCHEMA.md).

- mapa_da_saga: os atos como nós ligados, cada um com o lugar e os objetivos já revelados.
- mapa_da_missao: o lugar atual, a entrada e onde fica cada objetivo (marco) da missão.

Posições em data/mapas/*.json. O estado vem sempre do servidor (sagas.publica e o progresso da
missão); o navegador só desenha. Nada da bíblia do mestre entra: só título, lugar e os marcos que o
jogador já pode ver. Nós marcados como segredo são retirados antes de sair (_filtrar_segredos).
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app import nevoa
from app.estaticos import Versoes
from app.missions import CATALOG
from app.sagas import ATOS, SAGAS
from app.sagas import publica as publica_saga

PASTA = Path(__file__).resolve().parent.parent / "data" / "mapas"
FUNDO_PADRAO = "/static/art/mapa-local.svg?v=3"
# O fundo sai pela API com a versão do CONTEÚDO do arquivo (o ?v= do JSON é só marca): trocou o SVG, muda a URL e o
# navegador não fica com a cópia do cache de um ano (a faixa bege na Cripta, 21/12/2026). Ver app/estaticos.py.
_ESTATICOS = Versoes(Path(__file__).resolve().parent.parent / "static")


def fundo_versionado(fundo: str | None) -> str | None:
    """A URL do fundo com ?v= = hash do arquivo em disco; sem o arquivo, o fundo como foi declarado."""
    return _ESTATICOS.url(fundo) if fundo else fundo
LEGENDA = [
    {"estado": "concluido", "rotulo": "Concluído"},
    {"estado": "disponivel", "rotulo": "Disponível"},
    {"estado": "bloqueado", "rotulo": "Bloqueado"},
    {"estado": "atual", "rotulo": "Você está aqui"},
]
# Onde cada missão avulsa fica no mapa do mundo (mesmo espaço do mapa da saga).
POS_NO_MUNDO = {"farol-de-vespera": {"mapaId": "saga-1", "x": 250, "y": 285}, "livro-do-sal": {"mapaId": "saga-1", "x": 410, "y": 540}}
# Arquivo de mapa de cada saga (data/mapas/<arquivo>.json); o id do mapa é o mesmo nome.
MAPA_DA_SAGA = {
    "cicatriz-do-multiverso": "saga-1",
    "colmeia-de-bronze": "saga-colmeia-de-bronze",
    "cidade-sem-retrato": "saga-cidade-sem-retrato",
    "cerco-de-urdume": "saga-cerco-de-urdume",
    "avesso-da-costura": "saga-avesso-da-costura",
    "seis-eras-de-vespera": "saga-seis-eras-de-vespera",
    "herdeiro-da-areia-lenta": "saga-herdeiro-da-areia-lenta",
    "coroa-de-ferrugem": "saga-coroa-de-ferrugem",
    "fendas-do-chamado": "saga-fendas-do-chamado",
    "herdeiros-do-inverno-parado": "saga-herdeiros-do-inverno-parado",
    "quatro-mestres-antes-do-ocaso": "saga-quatro-mestres-antes-do-ocaso",
    "companhia-que-bebe-a-terra": "saga-companhia-que-bebe-a-terra",
    "dia-em-que-vespera-caiu": "saga-dia-em-que-vespera-caiu",
    "pacto-das-lanternas-acesas": "saga-pacto-das-lanternas-acesas",
    "legiao-que-ninguem-conta": "saga-legiao-que-ninguem-conta",
    "descida-das-sete-cobrancas": "saga-descida-das-sete-cobrancas",
}
_ESTADO_ATO = {"concluido": "concluido", "disponivel": "disponivel", "travado": "bloqueado", "em_breve": "em_breve"}


@lru_cache(maxsize=None)
def _dados(nome: str) -> dict | None:
    if nome.startswith("missao-grupo-"):
        # Campanha em grupo com mapa pintado (a mesa do Krampus, data/mapas/missao-grupo-krampus.json): o arquivo vale,
        # como nas missões solo. Sem arquivo, o mapa simples montado dos marcos (como a rotina).
        arquivo = PASTA / f"{nome}.json"
        if arquivo.exists():
            return json.loads(arquivo.read_text(encoding="utf-8"))
        return _mapa_do_grupo(nome[len("missao-"):])
    if nome.startswith("missao-rotina-"):  # contratos de rotina: o mapa é montado pelo servidor (app/rotina.py)
        from app.rotina import mapa as mapa_da_rotina

        return mapa_da_rotina(nome[len("missao-"):])
    caminho = PASTA / f"{nome}.json"
    return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else None


def _dados_da_saga(saga_id: str) -> dict | None:
    nome = MAPA_DA_SAGA.get(saga_id)
    return _dados(nome) if nome else None


def _roteiro(roteiro_id: str):
    from app.rotina import ROTINAS

    if roteiro_id == "prova-da-guilda":  # a Prova fica fora do catálogo de missões (app/engine/prova.py)
        from app.engine.prova import PROVA

        return PROVA
    return CATALOG.get(roteiro_id) or ATOS.get(roteiro_id) or ROTINAS.get(roteiro_id) or _roteiro_do_grupo(roteiro_id)


def _roteiro_do_grupo(roteiro_id: str):
    """O roteiro de uma noite de campanha em grupo (cada noite é um roteiro com marcos)."""
    if not roteiro_id.startswith("grupo-"):
        return None
    from app.grupo_historias import HISTORIAS

    return next((ato.script for h in HISTORIAS.values() for ato in h.atos if ato.script.id == roteiro_id), None)


def _mapa_do_grupo(roteiro_id: str) -> dict | None:
    """Mapa da noite em grupo no formato de data/mapas/missao-*.json (pedido da Sasa, 13/12: a campanha no padrão
    da missão). Sem arte própria: a partida e os marcos em diagonal, com o objetivo neutro de cada um."""
    script = _roteiro_do_grupo(roteiro_id)
    if script is None or not script.markers:
        return None
    n = len(script.markers)
    pontos = [(220 + round(i * 680 / max(1, n - 1)), 470 - round(i * 300 / max(1, n - 1))) for i in range(n)]
    return {
        "id": f"missao-{roteiro_id}", "roteiroId": roteiro_id, "lugar": script.place,
        "coord": {"largura": 1000, "altura": 700},
        "entrada": {"id": "entrada", "titulo": "Chegada do grupo", "subtitulo": script.place, "x": 100, "y": 600},
        "objetivos": [{"marco": m[0], "subtitulo": script.place, "x": x, "y": y,
                       "pendente": OBJETIVOS_SEM_MAPA.get((roteiro_id, m[0]), "")}
                      for m, (x, y) in zip(script.markers, pontos)],
    }


def _marcos(roteiro_id: str) -> list[tuple[str, str]]:
    script = _roteiro(roteiro_id)
    return [(m[0], m[1]) for m in (script.markers if script else ())]


# Objetivos das histórias em grupo (não têm mapa): o que fazer, antes de cumprir.
OBJETIVOS_SEM_MAPA = {
    ("grupo-corvo-marinho", "diarioEncontrado"): "Encontrar o diário de bordo",
    ("grupo-corvo-marinho", "caranguejoSuperado"): "Superar o Caranguejo-Rei",
    ("grupo-corvo-marinho", "destinoCarga"): "Escolher o que fazer com a carga",
    ("grupo-contencao-1", "chamadoDescoberto"): "Descobrir o chamado",
    ("grupo-contencao-1", "arautoSuperado"): "Superar o Arauto",
    ("grupo-contencao-1", "destinoDosConhecidos"): "Resolver o que será dos Ecos conhecidos",
    ("grupo-contencao-2", "pastorIdentificado"): "Descobrir quem toca o sino",
    ("grupo-contencao-2", "campeaoSuperado"): "Superar o Eco-Campeão",
    ("grupo-contencao-2", "destinoDosEcos"): "Escolher o que fazer pelos Ecos pessoais",
    ("grupo-contencao-3", "ponteSegura"): "Garantir a ponte até a lua alta",
    ("grupo-contencao-3", "pastorSuperado"): "Superar o Pastor de Cinzas",
    ("grupo-contencao-3", "destinoDoSino"): "Dizer a última palavra sobre o sino",
    ("grupo-leilao-1", "duploIdentificado"): "Descobrir quem é o barão de verdade",
    ("grupo-leilao-1", "automatoSuperado"): "Superar o Autômato dos Lances",
    ("grupo-leilao-1", "destinoDaCorda"): "Escolher em que mãos fica a Corda-Mestra",
    ("grupo-leilao-2", "portaoAberto"): "Abrir um portão para a fuga",
    ("grupo-leilao-2", "duploSuperado"): "Superar o Duplo do Barão",
    ("grupo-leilao-2", "destinoDoDuplo"): "Resolver o que será do duplo de corda",
    ("grupo-cacada-1", "guiaDescoberta"): "Descobrir para quem a guia trabalha",
    ("grupo-cacada-1", "lobaSuperada"): "Superar a Loba de Aguada",
    ("grupo-cacada-1", "destinoDoFilhote"): "Escolher o que fazer pelo filhote de vidro",
    ("grupo-cacada-2", "redesCortadas"): "Cortar as redes dos caçadores numa frente",
    ("grupo-cacada-2", "mercadorSuperado"): "Superar o Mercador Desbotado",
    ("grupo-cacada-2", "destinoDoCervo"): "Resolver o que será do Cervo de Vidro",
    ("grupo-bastiao-1", "vendaDescoberta"): "Descobrir quem vendeu o forte",
    ("grupo-bastiao-1", "batedorSuperado"): "Superar o Batedor de Cinza",
    ("grupo-bastiao-1", "destinoDoMapa"): "Escolher com quem fica o mapa da cisterna",
    ("grupo-bastiao-2", "muroFechado"): "Fechar a brecha no muro",
    ("grupo-bastiao-2", "arieteSuperado"): "Superar o Aríete Vivo",
    ("grupo-bastiao-2", "destinoDosPrisioneiros"): "Escolher o que fazer com os prisioneiros",
    ("grupo-bastiao-3", "amanhecerAlcancado"): "Segurar o forte até o amanhecer",
    ("grupo-bastiao-3", "alferesSuperado"): "Superar o Alferes Queimado",
    ("grupo-bastiao-3", "destinoDoEstandarte"): "Dizer a última palavra sobre o estandarte da horda",
    ("grupo-re-1", "incendioDescoberto"): "Descobrir quem pôs fogo no armazém",
    ("grupo-re-1", "carcereiroSuperado"): "Superar o Carcereiro de Ferro",
    ("grupo-re-1", "destinoDosLivros"): "Escolher com quem ficam os livros de contas",
    ("grupo-re-2", "iolandaAlcancada"): "Alcançar Iolanda na ponte",
    ("grupo-re-2", "juizSuperado"): "Superar o Juiz-Mor",
    ("grupo-re-2", "destinoDoJuiz"): "Julgar o Juiz-Mor",
    ("grupo-horas-1", "guardioesNomeados"): "Descobrir quem são os guardiões",
    ("grupo-horas-1", "sextaHoraSuperada"): "Superar o Guardião da Sexta Hora",
    ("grupo-horas-1", "destinoDoGuardiao"): "Resolver o que será do guardião da sexta hora",
    ("grupo-horas-2", "meiaNoiteAlcancada"): "Chegar ao último patamar antes da meia-noite",
    ("grupo-horas-2", "senhoraSuperada"): "Superar a Senhora da Última Hora",
    ("grupo-horas-2", "destinoDaEscadaria"): "Escolher o futuro da escadaria",
    ("grupo-sono-1", "tecelaDescoberta"): "Descobrir quem faz os passageiros dormirem",
    ("grupo-sono-1", "primeiroSonoSuperado"): "Superar o Guardião do Primeiro Sono",
    ("grupo-sono-1", "destinoDosCobertores"): "Escolher o que fazer com os cobertores da caravana",
    ("grupo-sono-2", "tardeAlcancada"): "Alcançar a tarde guardada",
    ("grupo-sono-2", "senhoraDoSonoSuperada"): "Superar a Senhora do Sono Fundo",
    ("grupo-sono-2", "destinoDaTarde"): "Dizer a última palavra sobre a tarde guardada",
    ("grupo-feira-1", "acucarDescoberto"): "Descobrir de onde vem o açúcar que vira pedra",
    ("grupo-feira-1", "mascaradoSuperado"): "Superar o Mascarado da Caixa",
    ("grupo-feira-1", "destinoDaCaixa"): "Escolher o que fazer com a caixa de música",
    ("grupo-feira-2", "boticaAlcancada"): "Chegar à botica com Dorinha",
    ("grupo-feira-2", "maoSuperada"): "Superar a Mão do Sino",
    ("grupo-feira-2", "destinoDaCura"): "Escolher a quem vai a cura do bairro",
    ("grupo-serpe-1", "livroDescoberto"): "Descobrir por que cavaram fundo demais",
    ("grupo-serpe-1", "guardaDePrataSuperada"): "Superar a Guarda de Prata Viva",
    ("grupo-serpe-1", "destinoDoLivro"): "Escolher com quem fica o segundo livro de contas",
    ("grupo-serpe-2", "gargantaSegura"): "Fazer Candeia atravessar a Garganta do Carvoeiro",
    ("grupo-serpe-2", "serpeSuperada"): "Superar a Serpe de Cinza",
    ("grupo-serpe-2", "destinoDoVeio"): "Escolher o futuro do Veio Cantante",
    ("grupo-provas-1", "atalhoDescoberto"): "Descobrir quem oferece o atalho aos novatos",
    ("grupo-provas-1", "severinoSuperado"): "Superar Severino Atalho",
    ("grupo-provas-1", "destinoDeNico"): "Tomar uma posição sobre Nico na prova",
    ("grupo-provas-2", "pontePerto"): "Chegar à Ponte Velha do Relento",
    ("grupo-provas-2", "cobraSuperada"): "Superar a Cobra-de-Ponte",
    ("grupo-provas-2", "destinoDoDesertor"): "Resolver o que será de Nico, o desertor",
    ("grupo-festival-1", "juizDescoberto"): "Descobrir quem arma as provas por dentro",
    ("grupo-festival-1", "bonecoSuperado"): "Superar o Boneco de Treino Rebelde",
    ("grupo-festival-1", "destinoDoTimeDeRavi"): "Escolher o rumo do time de Ravi",
    ("grupo-festival-2", "arenaSegura"): "Chegar ao Centro da Arena",
    ("grupo-festival-2", "feraSuperada"): "Superar a Fera do Festival",
    ("grupo-festival-2", "destinoDeAnselmo"): "Julgar Anselmo Borrão",
    ("grupo-torre-cartas-1", "anfitriaDescoberta"): "Descobrir quem mantém o jogo da torre de pé",
    ("grupo-torre-cartas-1", "jocaSuperado"): "Superar Joca Trunfo",
    ("grupo-torre-cartas-1", "destinoDasCartasRoubadas"): "Escolher o que fazer com as cartas roubadas",
    ("grupo-torre-cartas-2", "ultimoAndarAlcancado"): "Chegar ao Último Andar",
    ("grupo-torre-cartas-2", "damaSuperada"): "Superar a Dama do Último Andar",
    ("grupo-torre-cartas-2", "destinoDaTorre"): "Escolher o futuro da Torre do Baralho",
    ("grupo-semente-1", "doutoraDescoberta"): "Descobrir para onde vai o que as sementes cobram",
    ("grupo-semente-1", "ezequielSuperado"): "Superar Ezequiel Rama",
    ("grupo-semente-1", "destinoDeEzequiel"): "Resolver o que será de Ezequiel Rama",
    ("grupo-semente-2", "coracaoDaRaizAlcancado"): "Chegar ao Coração da Matriarca",
    ("grupo-semente-2", "matriarcaSuperada"): "Superar a Matriarca Raiz-Funda",
    ("grupo-semente-2", "destinoDasSementes"): "Dizer a última palavra sobre as sementes",
    ("grupo-saloes-1", "guiaDescoberta"): "Descobrir quem é de verdade a guia do avesso",
    ("grupo-saloes-1", "lembrancaSuperada"): "Superar a Lembrança Armada",
    ("grupo-saloes-1", "destinoDaPrimeiraMedalha"): "Escolher com quem fica a primeira medalha",
    ("grupo-saloes-2", "terceiroSalaoAlcancado"): "Chegar ao Terceiro Salão",
    ("grupo-saloes-2", "guardaDeSalaoSuperado"): "Superar o Guarda de Salão",
    ("grupo-saloes-2", "destinoDaTropa"): "Escolher o rumo da tropa de Benvinda",
    ("grupo-saloes-3", "tronoDoOutroAlcancado"): "Chegar ao Trono do Outro",
    ("grupo-saloes-3", "outroCaetanoSuperado"): "Superar o Outro Caetano",
    ("grupo-saloes-3", "destinoDeCaetano"): "Resolver o que será de Caetano Véu",
    ("grupo-horas-vazias-1", "guiaDoDesertoDescoberta"): "Descobrir como Amália chegou à fortaleza",
    ("grupo-horas-vazias-1", "hortensiaSuperada"): "Superar Hortênsia Prima",
    ("grupo-horas-vazias-1", "destinoDoPrimeiroGrao"): "Escolher o que fazer com o primeiro grão",
    ("grupo-horas-vazias-2", "ultimaHoraAlcancada"): "Chegar à Sala da Última Hora",
    ("grupo-horas-vazias-2", "nonatoSuperado"): "Superar Nonato Véspero",
    ("grupo-horas-vazias-2", "destinoDasAmpulhetas"): "Pesar o que fazer com as ampulhetas dos guardiões",
    ("grupo-horas-vazias-3", "tronoDasHorasAlcancado"): "Chegar ao Trono das Horas Vazias",
    ("grupo-horas-vazias-3", "tadeuSuperado"): "Superar Tadeu Ermo",
    ("grupo-horas-vazias-3", "destinoDeAmalia"): "Resolver o que será de Amália Clepsidra",
    ("grupo-bigorna-1", "engenheiroDescoberto"): "Descobrir quem sabe da rachadura e por quê",
    ("grupo-bigorna-1", "marteleteSuperado"): "Superar o Martelete de Guerra",
    ("grupo-bigorna-1", "destinoDeTania"): "Escolher o que fazer com Tânia Desvio",
    ("grupo-bigorna-2", "plataformaAlcancada"): "Chegar à Plataforma de Aproximação",
    ("grupo-bigorna-2", "capitaSuperada"): "Superar a Capitã de Estilhaço",
    ("grupo-bigorna-2", "destinoDoPlano"): "Escolher o rumo do plano de assalto",
    ("grupo-bigorna-3", "rachaduraAlcancada"): "Chegar à Rachadura da Bigorna",
    ("grupo-bigorna-3", "bigornaSuperada"): "Superar a Bigorna de Mundos",
    ("grupo-bigorna-3", "destinoDaBigorna"): "Dizer a última palavra sobre a Bigorna de Mundos",
    ("grupo-fiandeira-1", "ordemDescoberta"): "Descobrir a ordem que o sargento esconde",
    ("grupo-fiandeira-1", "sentinelaDesfiadaSuperada"): "Superar a Sentinela Desfiada",
    ("grupo-fiandeira-1", "destinoDaOrdem"): "Tomar uma posição sobre a ordem da Casa do Fuso",
    ("grupo-fiandeira-2", "salaoDoReiAlcancado"): "Chegar ao Salão do Rei Desfiado",
    ("grupo-fiandeira-2", "reiDesfiadoSuperado"): "Superar o Rei Desfiado",
    ("grupo-fiandeira-2", "destinoDeMarta"): "Resolver o que será de Marta Lançadeira",
    ("grupo-patibulo-1", "planoDaCarcereira"): "Descobrir o que a carcereira esconde",
    ("grupo-patibulo-1", "executorSuperado"): "Superar o Executor de Praça",
    ("grupo-patibulo-1", "destinoDaFuga"): "Escolher o rumo do plano de fuga",
    ("grupo-patibulo-2", "patibuloAlcancado"): "Chegar ao Patíbulo",
    ("grupo-patibulo-2", "marechalSuperado"): "Superar o Marechal Cipriano Forca",
    ("grupo-patibulo-2", "destinoDeRemigio"): "Escolher o que fazer por Remígio Aldrava",
    ("grupo-patibulo-3", "alcapaoAlcancado"): "Chegar ao Alçapão",
    ("grupo-patibulo-3", "ozorioSuperado"): "Superar o Imperador Ozório Vastidão",
    ("grupo-patibulo-3", "destinoDaSetimaPorta"): "Dizer a última palavra sobre a Sétima Porta",
    ("grupo-viveiro-1", "aprendizDescoberta"): "Descobrir quem abriu o viveiro",
    ("grupo-viveiro-1", "pavaoSuperado"): "Superar o Pavão de Tinta Escura",
    ("grupo-viveiro-1", "destinoDasCriaturas"): "Escolher o que fazer pelas criaturas pintadas",
    ("grupo-viveiro-2", "solarAlcancado"): "Chegar ao solar do alto do vale",
    ("grupo-viveiro-2", "condeSuperado"): "Superar o Conde Vermelhão",
    ("grupo-viveiro-2", "destinoDoQuadro"): "Escolher com quem fica o quadro do outono",
    ("grupo-lentes-1", "conselheiraDescoberta"): "Descobrir quem negociou a sexta lente",
    ("grupo-lentes-1", "arautoSuperado"): "Superar o Arauto de Vidro",
    ("grupo-lentes-1", "lembrancaPaga"): "Decidir a lembrança que a cidade paga",
    ("grupo-lentes-2", "coracaoAlcancado"): "Chegar ao Coração do Astrolábio",
    ("grupo-lentes-2", "lapidadorSuperado"): "Superar o Lapidador Clemente Lúzio",
    ("grupo-lentes-2", "destinoDasLentes"): "Escolher em que mãos ficam as seis lentes",
}


def pendente_visivel(obj: dict, progresso: dict | None = None, mundo: dict | None = None) -> str:
    """O texto de um objetivo do mapa ANTES de cumprido. A maioria dos nós só tem o "pendente". Um nó que
    guarda uma descoberta declara também "pendenteRevelado": o texto de verdade só sai quando a condição
    "revelaQuando" se cumpre — uma flag do mundo (ex.: mundo["correnteRevelada"], a cena de observação da
    mesa do Krampus) ou um marco já cumprido em progresso. Até lá vale o "pendente" neutro: um lugar ou um
    gancho, nunca a solução."""
    revelado = str(obj.get("pendenteRevelado") or "")
    if revelado and _revelado(obj, progresso, mundo):
        return revelado + _contador(obj, mundo)
    return str(obj.get("pendente") or "")


def _revelado(obj: dict, progresso: dict | None, mundo: dict | None) -> bool:
    """A condição "revelaQuando" de um objetivo guardado já se cumpriu (flag do mundo ou marco em progresso)."""
    condicao = str(obj.get("revelaQuando") or "")
    return bool(condicao and ((mundo or {}).get(condicao) or (progresso or {}).get(condicao)))


def _objetivo_do_mapa(roteiro_id: str, chave: str) -> dict | None:
    dados = _dados(f"missao-{roteiro_id}") if roteiro_id else None
    return next((o for o in (dados or {}).get("objetivos") or [] if o.get("marco") == chave and o.get("pendente")), None)


def marco_antes_de_jogar(roteiro_id: str, chave: str, rotulo: str) -> str:
    """O marco no cartão, antes de jogar: o objetivo neutro do mapa (o "pendente", sem revelação), porque o rótulo é
    o RESULTADO e pode entregar o que a missão só revela jogando. Missão sem mapa: o rótulo, como sempre foi."""
    obj = _objetivo_do_mapa(roteiro_id, chave)
    return pendente_visivel(obj) if obj else rotulo


def falta_guardada(roteiro_id: str, chave: str, progresso: dict | None = None, mundo: dict | None = None) -> str:
    """O "falta: …" de um objetivo guardado enquanto ele não se revela (campo "faltaPendente" do mapa). Vazio quando
    não há guarda, o marco já foi cumprido ou a revelação já aconteceu: aí vale o falta do motor (app/story_progresso.falta_do_marco), que
    diz o nome do inimigo final ("superar o Krampus") e entregaria o chefe desde a primeira rodada."""
    obj = _objetivo_do_mapa(roteiro_id, chave)
    if not obj or not obj.get("faltaPendente") or (progresso or {}).get(chave) or _revelado(obj, progresso, mundo):
        return ""
    return str(obj["faltaPendente"])


def objetivo_guardado(roteiro_id: str, chave: str, progresso: dict | None = None, mundo: dict | None = None) -> bool:
    """O nó do marco guarda uma descoberta (tem "pendenteRevelado") e ela ainda não saiu: até lá, além do texto
    neutro, o Diário e o painel não mostram o lugar nem o "como" do marco (A Longa Geada: o altar, o chefe e o
    Lume de Degelo; relato do Bambu, 23/12). Mesma régua de pendente_visivel."""
    dados = _dados(f"missao-{roteiro_id}") if roteiro_id else None
    for obj in (dados or {}).get("objetivos") or []:
        if obj.get("marco") == chave and obj.get("pendenteRevelado"):
            return pendente_visivel(obj, progresso, mundo) == str(obj.get("pendente") or "")
    return False


def revelacao_ativa(dados: dict, progresso: dict | None = None) -> dict | None:
    """A revelação do mapa (campo "revelacao" do JSON): no momento em que o marco dela é CUMPRIDO (não pulado),
    o mapa troca de fundo (a arte com a figura revelada) e a névoa se abre na clareira declarada. Ex.: a mesa do
    Krampus troca a arte "sem ele" pela "com ele" quando `krampusSuperado` é atingido, no Círculo de Correntes.
    Sai do `progressoConclusao`, que persiste no mundo e não volta atrás: recarregar a página não desfaz a troca.
    Antes do marco, None: nem a URL da arte revelada sai para o navegador."""
    from app.desfecho import foi_pulado

    revelacao = dados.get("revelacao")
    if not isinstance(revelacao, dict):
        return None
    marca = (progresso or {}).get(str(revelacao.get("marco") or ""))
    return revelacao if marca and not foi_pulado(marca) else None


def _fundo_com_revelacao(dados: dict, progresso: dict | None, veu: dict | None) -> str:
    """O fundo do mapa da missão: o da revelação quando ela está ativa (e, havendo véu, a névoa se abre na clareira
    dela, `static/mapa.js`); senão o fundo normal do mapa."""
    revelacao = revelacao_ativa(dados, progresso)
    if veu is not None and revelacao and revelacao.get("clareira"):
        veu["clareiras"] = [dict(revelacao["clareira"])]  # a névoa se abre onde a figura aparece
    return (revelacao or {}).get("fundo") or dados.get("fundo") or FUNDO_PADRAO


def _contador(obj: dict, mundo: dict | None) -> str:
    """O estado visível de um nó revelado (ex.: a corrente do Krampus, "faltam 6 de 8 elos"): só a contagem que o
    motor espelhou no mundo (``obj["contador"]``), nunca o método."""
    conta = (mundo or {}).get(str(obj.get("contador") or "")) if obj.get("contador") else None
    if not isinstance(conta, dict) or not int(conta.get("total") or 0):
        return ""
    return f" (faltam {int(conta.get('inteiros') or 0)} de {int(conta['total'])} elos)"


def objetivo_do_marco(roteiro_id: str, chave: str, rotulo: str, progresso: dict | None = None,
                      mundo: dict | None = None) -> str:
    """Como um marco aparece ANTES de cumprido: um objetivo ("Investigar o farol"), não o resultado
    ("Causa do farol descoberta"). Vem do mapa da missão (campo "pendente", com a revelação progressiva
    de pendente_visivel quando progresso/mundo são passados) ou da tabela acima; sem nenhum dos dois,
    um texto legível que não soa como feito."""
    dados = _dados(f"missao-{roteiro_id}") if roteiro_id else None
    for obj in (dados or {}).get("objetivos") or []:
        if obj.get("marco") == chave and obj.get("pendente"):
            return pendente_visivel(obj, progresso, mundo)
    return OBJETIVOS_SEM_MAPA.get((roteiro_id, chave)) or "Por descobrir."


def _filtrar_segredos(mapa: dict) -> dict:
    """Remove nós secretos (e as arestas que tocavam neles); o campo 'segredo' não sai do servidor."""
    secretos = {no["id"] for no in mapa["nos"] if no.get("segredo")}
    nos = [{k: v for k, v in no.items() if k != "segredo"} for no in mapa["nos"] if no["id"] not in secretos]
    arestas = [a for a in mapa["arestas"] if a["de"] not in secretos and a["para"] not in secretos]
    return {**mapa, "nos": nos, "arestas": arestas}


# Texto do estado no cartão do ponto (o "estado" continua sendo a forma do marco na carta).
ROTULO_ESTADO = {"concluido": "Concluído", "disponivel": "Disponível", "atual": "Em andamento", "pendente": "Disponível",
                 "bloqueado": "Bloqueado", "em_breve": "Em breve"}


def _no(id_, tipo, titulo, subtitulo, x, y, estado, icone, objetivos=None, acao=None, segredo=False, *,
        rotulo_estado=None, requisito="", visitado=False, npcs=None, itens=None):
    objetivos = objetivos or []
    feitos = sum(1 for o in objetivos if o["estado"] == "concluido")
    return {
        "id": id_, "tipo": tipo, "titulo": titulo, "subtitulo": subtitulo, "x": x, "y": y, "estado": estado,
        "icone": icone, "progresso": {"atual": feitos, "total": len(objetivos)} if objetivos else None,
        "objetivos": objetivos, "acao": acao, "segredo": segredo,
        # Cartão do ponto: o estado em texto, o que falta para abrir, e (na missão) quem e o que está ali.
        "rotuloEstado": rotulo_estado or ROTULO_ESTADO.get(estado, estado), "requisito": requisito,
        "visitado": visitado, "npcs": npcs or [], "itens": itens or [],
    }


def portal_do_evento(evento: dict) -> dict:
    """O portal sazonal de um evento no ar (app/eventos.py), no contrato de nó do mapa (tipo "portal").

    Leva à primeira missão do evento. O mapa-múndi da Guilda, quando existir, consome este nó como está; hoje ele sai
    no catálogo da Guilda (/api/aventuras, campo "evento"). Posição opcional (portal.x/y) no espaço do mapa."""
    missao = evento["missoes"][0]
    script = CATALOG.get(missao)
    portal = evento.get("portal") or {}
    subtitulo = str(portal.get("subtitulo") or (script.place if script else "") or "")
    no = _no(f"portal-{evento['id']}", "portal", str(portal["titulo"]), subtitulo, portal.get("x"), portal.get("y"),
             "disponivel", "portal", acao={"tipo": "abrirMissao", "id": missao},
             rotulo_estado="Evento: " + str(evento["titulo"]))
    no.pop("segredo", None)
    # A marca do evento (app/eventos.py): o portal se apresenta com a sigla ES, como o cartão da missão.
    from app.eventos import SIGLA

    return {**no, "evento": evento["id"], "sigla": SIGLA}


def _ato(numero: int) -> str:
    return f"Ato {numero}"  # D3: algarismos arábicos, como na tela


def _requisito_do_ato(numero: int, estados: dict[int, str]) -> str:
    """O que falta para o ato abrir: concluir o ato anterior (cada ato abre quando o anterior termina)."""
    if estados.get(numero) == "em_breve":
        return "Ainda não escrito: chega numa atualização."
    anteriores = [n for n in sorted(estados) if n < numero]
    return f"Conclua o {_ato(anteriores[-1])}" if anteriores and estados[anteriores[-1]] != "concluido" else ""


def travar_atos_pelo_rank(mapa: dict | None, atos: list[dict]) -> dict | None:
    """Ato aberto na ordem, mas que o rank da Guilda ainda não libera (`liberada` False): no mapa vira
    'bloqueado', sem a ação de abrir, com o que falta; os lugares que abriam esse ato também. Um bloqueio
    só na tela inteira (Fase D1): o mapa nunca oferece "Jogar" onde o servidor recusaria. Ato já em
    andamento ('atual') continua."""
    if not mapa:
        return mapa
    travas = {f"ato-{a['numero']}": a for a in atos if a.get("liberada") is False}
    if not travas:
        return mapa

    def _texto(ato: dict) -> str:
        faltam = ato.get("faltam") or []
        rank = ato.get("rankMinimo")
        from app.guilda import rotulo_rank

        return (rotulo_rank(rank) if rank else "Rank da Guilda") + (": falta " + ", ".join(faltam) if faltam else "")

    travados: dict[str, str] = {}  # roteiroId -> o que falta
    nos = []
    for no in mapa.get("nos") or []:
        ato = travas.get(no.get("id"))
        if ato and no.get("estado") == "disponivel":
            texto = _texto(ato)
            if (no.get("acao") or {}).get("tipo") == "abrirAto":
                travados[no["acao"]["id"]] = texto
            no = {**no, "estado": "bloqueado", "rotuloEstado": ROTULO_ESTADO["bloqueado"],
                  "acao": {"tipo": "detalhe", "id": no["id"]}, "requisito": texto}
        nos.append(no)
    # Lugar que abria um ato travado: fica no mapa, mas sem abrir nada.
    nos = [
        {**no, "rotuloEstado": ROTULO_ESTADO["bloqueado"], "acao": {"tipo": "focar", "id": no["id"]},
         "requisito": travados[no["acao"]["id"]]}
        if no.get("tipo") == "local" and (no.get("acao") or {}).get("tipo") == "abrirAto" and no["acao"].get("id") in travados
        else no
        for no in nos
    ]
    return {**mapa, "nos": nos}


def revelar_local(sheet: dict, saga_id: str) -> str:
    """Efeito revelar_mapa (Etapa 0): revela o próximo lugar escondido da saga. Devolve o título ou ''."""
    dados = _dados_da_saga(saga_id)
    saga = SAGAS.get(saga_id)
    if not dados or not saga:
        return ""
    atos = {a["numero"]: a for a in publica_saga(saga, sheet)["atos"]}
    revelados = {n for n, a in atos.items() if a["estado"] in {"disponivel", "concluido"}}
    todos = dict(sheet.get("locaisRevelados") or {})
    ja = list(todos.get(saga_id) or [])
    for local in dados["locais"]:
        escondido = local["revelaNoAto"] is not None and local["revelaNoAto"] not in revelados
        if escondido and local["id"] not in ja:
            todos[saga_id] = [*ja, local["id"]]
            sheet["locaisRevelados"] = todos
            return local["titulo"]
    return ""


def mapa_da_saga(saga_id: str, sheet: dict | None, em_andamento: set[str] | dict[str, dict] | None = None) -> dict | None:
    """Mapa da saga para a ficha.

    em_andamento: roteiros com aventura aberta do herói escolhido (o ato vira 'atual', o "Você está aqui").
    Pode ser um dict roteiroId -> progressoConclusao, para o cartão mostrar quantos objetivos já foram feitos."""
    dados = _dados_da_saga(saga_id)
    saga = SAGAS.get(saga_id)
    if not dados or not saga:
        return None
    andamento = em_andamento if isinstance(em_andamento, dict) else {r: {} for r in (em_andamento or set())}
    atos = {a["numero"]: a for a in publica_saga(saga, sheet or {})["atos"]}
    estados_saga = {n: a["estado"] for n, a in atos.items()}
    revelados = {n for n, a in atos.items() if a["estado"] in {"disponivel", "concluido"}}
    locais = {l["id"]: l for l in dados["locais"]}
    extras = set(((sheet or {}).get("locaisRevelados") or {}).get(saga_id) or [])
    estado_no_ato: dict[int, str] = {}
    nos_atos, arestas = [], []
    anterior = None
    for pos in dados["atos"]:
        ato = atos[pos["numero"]]
        estado = _ESTADO_ATO.get(ato["estado"], "bloqueado")
        if estado == "disponivel" and ato["roteiroId"] in andamento:
            estado = "atual"
        estado_no_ato[pos["numero"]] = estado
        lugar = (_roteiro(ato["roteiroId"]).place if ato["roteiroId"] else "") or ", ".join(locais[l]["titulo"] for l in pos["locais"])
        if estado in {"bloqueado", "em_breve"}:
            lugar = nevoa.SUBTITULO
        feito = andamento.get(ato["roteiroId"]) or {}
        if estado == "concluido":
            objetivos = [{"id": m, "titulo": r, "estado": "concluido"} for m, r in _marcos(ato["roteiroId"])]
        elif estado == "atual":
            objetivos = [{"id": m, "titulo": r, "estado": "concluido" if feito.get(m) else "em_andamento"} for m, r in _marcos(ato["roteiroId"])]
        elif estado == "disponivel":
            # O nó do ato também alimenta o local da prévia. Só a primeira tarefa é conhecida.
            objetivos = [{"id": m, "titulo": objetivo_do_marco(ato["roteiroId"], m, r) if i == 0 else "Por descobrir.",
                          "estado": "pendente"} for i, (m, r) in enumerate(_marcos(ato["roteiroId"]))]
        else:
            objetivos = []  # o que se faz num ato fechado ainda não é do jogador
        id_ato = f"ato-{pos['numero']}"
        acao = {"tipo": "abrirAto", "id": ato["roteiroId"]} if estado in {"disponivel", "atual"} and ato["roteiroId"] else {"tipo": "detalhe", "id": id_ato}
        requisito = _requisito_do_ato(pos["numero"], estados_saga) if estado in {"bloqueado", "em_breve"} else ""
        nos_atos.append(_no(id_ato, "ato", f"{_ato(ato['numero'])}: {ato['titulo']}", lugar, pos["x"], pos["y"], estado, "ato",
                            objetivos, acao, requisito=requisito))
        for local in pos["locais"]:
            arestas.append({"de": id_ato, "para": "local-" + local, "tipo": "pista",
                            "estado": "aberta" if estado in {"concluido", "disponivel", "atual"} else "rumor"})
        if anterior:
            arestas.append({"de": anterior[0], "para": id_ato, "tipo": "progresso",
                            "estado": "aberta" if estado in {"concluido", "disponivel", "atual"} else "fechada"})
        anterior = (id_ato, estado)
    # Lugares: o estado vem dos atos que passam por ali; a aventura ligada é a do ato jogável.
    nos_locais, incognitas = [], 0
    por_ato = {n: no for n, no in zip((p["numero"] for p in dados["atos"]), nos_atos)}
    for local in dados["locais"]:
        visivel = local["revelaNoAto"] is None or local["revelaNoAto"] in revelados or local["id"] in extras
        ligados = sorted(p["numero"] for p in dados["atos"] if local["id"] in p["locais"])
        if not visivel:
            incognitas += 1
            # Nome neutro numerado: os pontos sob a névoa não se repetem; a lista os junta num item só.
            nos_locais.append(_no("local-" + local["id"], "local", nevoa.titulo(incognitas), nevoa.SUBTITULO, local["x"], local["y"],
                                  "bloqueado", nevoa.ICONE, acao={"tipo": "focar", "id": "local-" + local["id"]},
                                  requisito=f"Conclua o {_ato(local['revelaNoAto'] - 1)}" if local["revelaNoAto"] else ""))
            continue
        estados = [estado_no_ato[n] for n in ligados]
        jogavel = next((n for n in ligados if estado_no_ato[n] in {"atual", "disponivel"}), None)
        if estados and all(e == "concluido" for e in estados):
            estado, rotulo = "concluido", "Concluído"
        elif "atual" in estados:
            estado, rotulo = "pendente", "Em andamento"
        elif jogavel:
            estado, rotulo = "pendente", "Disponível"
        else:
            estado, rotulo = "pendente", "Bloqueado"
        requisito = ""
        if rotulo == "Bloqueado":
            primeiro = next((n for n in ligados if estado_no_ato[n] != "concluido"), None)
            requisito = _requisito_do_ato(primeiro, estados_saga) if primeiro else ""
        ato_ligado = por_ato.get(jogavel) if jogavel else None
        acao = dict(ato_ligado["acao"]) if ato_ligado else {"tipo": "focar", "id": "local-" + local["id"]}
        objetivos = [dict(o) for o in ato_ligado["objetivos"]] if ato_ligado else []
        referencia = jogavel or next((n for n in ligados if estado_no_ato[n] != "concluido"), ligados[-1] if ligados else None)
        subtitulo = f"{_ato(referencia)}: {atos[referencia]['titulo']}" if referencia else local["titulo"]
        nos_locais.append(_no("local-" + local["id"], "local", local["titulo"], subtitulo, local["x"], local["y"], estado, local["icone"],
                              objetivos, acao, rotulo_estado=rotulo, requisito=requisito))
    nos = nos_locais + nos_atos
    abertos = sum(1 for e in estado_no_ato.values() if e in {"disponivel", "atual", "concluido"})
    total = len(estado_no_ato)
    resumo = f"{abertos} de {total} atos {'disponível' if abertos == 1 else 'disponíveis'}"
    atual = next((n for n in nos_atos if n["estado"] == "atual"), None)
    if atual:
        resumo += f"; você está no {atual['titulo']}"
    # "Você está aqui" só aparece na legenda quando o herói escolhido tem uma aventura aberta na saga.
    legenda = [l for l in LEGENDA if l["estado"] != "atual" or atual]
    mapa = {"id": dados["id"], "titulo": saga.titulo, "tipo": "saga", "lugar": dados["lugar"], "coord": dados["coord"],
            "fundo": fundo_versionado(dados.get("fundo")), "letreiros": dados.get("letreiros", []), "nos": nos, "arestas": arestas, "leyenda": legenda,
            "resumo": resumo}
    return _filtrar_segredos(mapa)


def _fold(texto: object) -> str:
    import unicodedata

    normal = unicodedata.normalize("NFKD", str(texto or "").casefold())
    return "".join(c for c in normal if not unicodedata.combining(c)).strip()


def _nomes_do_no(no: dict) -> list[str]:
    """Os nomes de lugar de um ponto. A entrada também atende pelo título ("Cais de Véspera"): o
    subtítulo dela é a região inteira ("Porto de Véspera"). Nos objetivos, o título é a tarefa
    ("Investigar o farol"), não o lugar, e fica de fora."""
    nomes = [no.get("subtitulo")]
    if no.get("id") == "entrada":
        nomes.insert(0, no.get("titulo"))
    return [str(n) for n in nomes if n]


def _casa(local: object, no: dict) -> bool:
    """O lugar citado (do mundo) é este ponto do mapa? Um nome contém o outro."""
    a = _fold(local)
    return bool(a) and any(b and (a in b or b in a) for b in map(_fold, _nomes_do_no(no)))


def _ponto_do_local(local: object, nos: list[dict]) -> dict | None:
    """O ponto que melhor casa com o lugar: igual primeiro; depois um objetivo; a entrada (que costuma
    citar a região inteira, ex. "Porto de Véspera e as Salinas do Relento") só por último."""
    candidatos = [n for n in nos if _casa(local, n)]
    iguais = [n for n in candidatos if any(_fold(nome) == _fold(local) for nome in _nomes_do_no(n))]
    return (iguais or [n for n in candidatos if n["id"] != "entrada"] or candidatos or [None])[0]


# Fase 2, itens 3 e 29: o marco ultrapassado aparece "Pulado" no mapa, não "Concluído".
_ROTULO_DO_OBJETIVO = {"concluido": "Concluído", "pulado": "Pulado", "disponivel": "Próximo objetivo", "pendente": "Pendente"}


def _marcar_perigo(nos: list[dict], world: dict) -> None:
    """Cena de fuga: os pontos onde a ameaça está agora, e os vizinhos na rota dela."""
    from app.engine.fuga import zona_de_perigo

    for lugar in zona_de_perigo(world):
        ponto = _ponto_do_local(lugar, nos)
        if ponto is not None:
            ponto["perigo"] = True


# Ponto de interesse cujo rótulo cita alguém que a narração ainda não apresentou: o ponto fica, o nome não, como a
# névoa faz com o lugar ("Terra incógnita").
PONTO_NEUTRO = "Algo a descobrir"


def _gente_nos_pontos(nos: list[dict], world: dict, alvo: dict) -> None:
    """Quem está em cada ponto: NPC com local conhecido fica no ponto do local; sem local, acompanha a cena. Só quem a
    narração já apresentou (app/engine/apresentacao.py): o narrador pode listar no <estado> quem ele não citou no texto."""
    from app.engine.apresentacao import apresentado
    from app.engine.objetos import local_do_npc

    for npc in world.get("npcs") or []:
        if not isinstance(npc, dict) or not npc.get("nome") or npc.get("fugiu") or not apresentado(world, npc):
            continue
        onde = local_do_npc(npc, world)
        ponto = _ponto_do_local(onde, nos) if onde else alvo
        if ponto is not None:
            ponto["npcs"].append({"nome": str(npc["nome"]), "papel": str(npc.get("papel") or "")})


def _legenda_da_missao(em_andamento: bool, com_nevoa: bool) -> list[dict]:
    """Na missão nada fica bloqueado: o losango tracejado é o ponto sob a névoa, e sai da legenda quando ela acaba."""
    legenda = [{"estado": "bloqueado", "rotulo": nevoa.SUBTITULO} if l["estado"] == "bloqueado" else l for l in LEGENDA]
    return [l for l in legenda if (em_andamento or l["estado"] != "atual") and (com_nevoa or l["estado"] != "bloqueado")]


def mapa_da_missao(roteiro_id: str, world: dict | None = None, progresso: dict | None = None,
                   visitados: list[str] | None = None) -> dict | None:
    """Mapa de uma missão. Sem world: a prévia (tudo pendente, ou os marcos de `progresso` já cumpridos e os
    pontos `visitados`, para a preparação de uma aventura em andamento). Com world: progresso, onde você está,
    lugares já visitados e quem (NPCs) e o que (objetos largados) está em cada ponto.
    O que ainda não foi explorado sai sob a névoa (app/nevoa.py)."""
    dados = _dados(f"missao-{roteiro_id}")
    script = _roteiro(roteiro_id)
    if not dados or not script:
        return None
    world = world or {}
    progresso = world.get("progressoConclusao") or progresso or {}
    rotulos = dict(_marcos(roteiro_id))
    local_atual = str(world.get("local") or world.get("lugar") or "")
    entrada = dados["entrada"]
    nos = [_no("entrada", "local", entrada["titulo"], entrada["subtitulo"], entrada["x"], entrada["y"], "pendente", "entrada",
               acao={"tipo": "focar", "id": "entrada"}, rotulo_estado="Ponto de partida")]
    arestas, anterior, primeiro_pendente = [], "entrada", None
    from app.desfecho import foi_pulado

    for obj in dados["objetivos"]:
        pulado = foi_pulado(progresso.get(obj["marco"]))
        feito = bool(progresso.get(obj["marco"])) and not pulado
        estado = "concluido" if feito else "pulado" if pulado else "pendente"
        if not feito and not pulado and primeiro_pendente is None:
            primeiro_pendente = "obj-" + obj["marco"]
            estado = "disponivel"
        # Antes de cumprir, um texto neutro ("Investigar o farol"): o rótulo do marco já conta o
        # resultado ("Causa do farol descoberta") e só aparece depois de cumprido.
        titulo = rotulos.get(obj["marco"], obj["marco"]) if feito else (pendente_visivel(obj, progresso, world) or "Por descobrir.")
        objetivos = [{"id": obj["marco"], "titulo": titulo, "estado": estado if estado != "disponivel" else "pendente"}]
        nos.append(_no("obj-" + obj["marco"], "objetivo", titulo, obj["subtitulo"], obj["x"], obj["y"], estado, "objetivo", objetivos,
                       {"tipo": "detalhe", "id": "obj-" + obj["marco"]},
                       rotulo_estado=_ROTULO_DO_OBJETIVO[estado]))
        arestas.append({"de": anterior, "para": "obj-" + obj["marco"], "tipo": "progresso",
                        "estado": "aberta" if estado in {"concluido", "pulado", "disponivel"} else "fechada"})
        anterior = "obj-" + obj["marco"]
    if world:
        # Onde você está: o mesmo ponto de ponto_atual (cabeçalho, mapa e NPCs saem do mesmo estado).
        id_atual = (ponto_atual(roteiro_id, world) or {}).get("id") or "entrada"
        alvo = next((n for n in nos if n["id"] == id_atual), nos[0])
        # Visitados: a partida, onde um objetivo já foi cumprido, onde o herói já esteve e onde está agora.
        ja_esteve = set(world.get("locaisVisitados") or [])
        for n in nos:
            n["visitado"] = n["id"] == "entrada" or n["estado"] == "concluido" or n is alvo or n["id"] in ja_esteve
            if n["visitado"] and n is not alvo:
                # Ponto já visitado: dá para voltar a ele pelo mapa (vira a ação "Volto para ...").
                n["acao"] = {"tipo": "irPara", "id": n["id"], "texto": _texto_de_ir(n, "Volto para")}
            elif not n["visitado"] and n["estado"] == "disponivel" and n["tipo"] == "objetivo":
                # Próximo objetivo, ainda não visitado: "Seguir para cá" manda "Sigo para ..." pelo caminho
                # normal do turno. A cena só muda se o narrador contar a chegada (regra da Fase 0).
                n["acao"] = {"tipo": "seguir", "id": n["id"], "texto": _texto_de_ir(n, "Sigo para")}
        _marcar_perigo(nos, world)
        _gente_nos_pontos(nos, world, alvo)
        # Objetos de história largados num lugar (o que está com alguém não fica no mapa).
        for objeto in world.get("objetos") or []:
            if isinstance(objeto, dict) and objeto.get("nome") and not objeto.get("portador"):
                ponto = _ponto_do_local(objeto.get("local"), nos)
                if ponto is not None:
                    ponto["itens"].append(str(objeto["nome"]))
        # Pontos de interesse já vistos ou achados (app/pontos.py): nós pequenos perto do objetivo que alimentam.
        from app.engine.apresentacao import cita_desconhecido
        from app.pontos import pontos_do_mundo

        estado_pdi = world.get("pontos") if isinstance(world.get("pontos"), dict) else {}
        por_base: dict[str, int] = {}
        for pdi in pontos_do_mundo(world):
            est = estado_pdi.get(pdi["id"])
            if est not in {"visto", "achado"}:
                continue
            base = next((n for n in nos if n["id"] == "obj-" + str(pdi.get("alimenta") or "")), alvo)
            i = por_base.get(base["id"], 0)
            por_base[base["id"]] = i + 1
            titulo = PONTO_NEUTRO if cita_desconhecido(world, pdi["rotulo"]) else pdi["rotulo"]
            nos.append(_no("pdi-" + pdi["id"], "ponto", titulo, pdi.get("onde") or "", base["x"] + (i % 3 - 1) * 38,
                           base["y"] + 42 + (i // 3) * 30, "concluido" if est == "achado" else "pendente", "ponto",
                           rotulo_estado="Ponto de interesse achado" if est == "achado" else "Ponto de interesse visto"))
        # "Você está aqui" exatamente sobre o ponto do local atual (antes ficava 34 unidades acima).
        nos.append(_no("jogador", "jogador", "Você está aqui", _nome_do_ponto(alvo), alvo["x"], alvo["y"], "atual", "jogador",
                       rotulo_estado="Você está aqui"))
    veu = nevoa.cobrir(dados, nos, script, world, visitados or ())  # por último: NPCs e itens já acharam o ponto pelo nome
    fundo = _fundo_com_revelacao(dados, progresso, veu)
    mapa = {"id": dados["id"], "titulo": script.title, "tipo": "missao", "lugar": local_atual or dados["lugar"], "coord": dados["coord"],
            "fundo": fundo_versionado(fundo), "letreiros": dados.get("letreiros", []), "nos": nos, "arestas": arestas,
            "nevoa": veu, "leyenda": _legenda_da_missao(bool(world), veu is not None)}
    objetivos_feitos = sum(1 for n in nos if n["tipo"] == "objetivo" and n["estado"] == "concluido")
    # Missão 31, D1 (Erick, 23/12): sem total de objetivos — o tamanho do arco é segredo; só os feitos.
    mapa["resumo"] = f"{objetivos_feitos} {'objetivo concluído' if objetivos_feitos == 1 else 'objetivos concluídos'}" + (f"; você está em {_nome_do_ponto(alvo)}" if world else "")
    return _filtrar_segredos(mapa)


def marcos_sob_nevoa(roteiro_id: str, world: dict | None = None, mapa: dict | None = None) -> set[str]:
    """Os marcos cujo ponto o mapa da missão ainda cobre com a névoa (sem world: a prévia). As listas de objetivos
    (a prévia de Aventuras e o Diário) escondem o mesmo que o mapa: nem o passo, nem o lugar, nem o como (cartão
    279: o Farol listava o Guardião e as opções da caixa com o ponto deles sob a névoa). Sem mapa, nada."""
    mapa = mapa if mapa is not None else mapa_da_missao(roteiro_id, world)
    return {str(n["id"])[4:] for n in (mapa or {}).get("nos") or []
            if n.get("tipo") == "objetivo" and n.get("icone") == nevoa.ICONE and str(n.get("id", "")).startswith("obj-")}


# --------------------------------------------------------------------------- cena atual e movimento


def _texto_de_ir(no: dict, verbo: str) -> str:
    """O texto do botão do mapa. Objetivo pendente ("Ir: Examinar os registros da Clepsidra"): vai e já tenta
    o objetivo no mesmo turno, em vez de só viajar (playtest da saga, 15/12: o loop Sede↔Arquivo)."""
    lugar = _nome_do_ponto(no)
    tarefa = str(no.get("titulo") or "")
    if no.get("tipo") == "objetivo" and no.get("estado") != "concluido" and tarefa:
        return f"{verbo} {lugar} para {tarefa[:1].lower() + tarefa[1:]}."
    return f"{verbo} {lugar}."


def _nome_do_ponto(no: dict) -> str:
    return _nomes_do_no(no)[0]


def pontos_da_missao(roteiro_id: str) -> list[dict]:
    """Os lugares da missão, na ordem do mapa: [{id, nome, nomes, apelidos}]. Vazio sem mapa."""
    dados = _dados(f"missao-{roteiro_id}") if roteiro_id else None
    return pontos_do_mapa(dados) if dados else []


def pontos_do_mapa(dados: dict) -> list[dict]:
    """Os pontos de um mapa de missão no formato de data/mapas (o portão do importador lê o mapa antes de gravar)."""
    entrada = {**dados["entrada"], "id": "entrada"}
    brutos = [entrada, *({**o, "id": "obj-" + o["marco"]} for o in dados["objetivos"])]
    return [{"id": b["id"], "nome": _nome_do_ponto(b), "nomes": _nomes_do_no(b),
             "apelidos": [str(a) for a in b.get("apelidos") or []]} for b in brutos]


def ponto_do_local(roteiro_id: str, local: object) -> dict | None:
    """O ponto do mapa que corresponde a um lugar dito (mesma regra do mapa). A região inteira não é ponto."""
    pontos = pontos_da_missao(roteiro_id)
    if not pontos or not _fold(local):
        return None
    dados = _dados(f"missao-{roteiro_id}") or {}
    if _fold(local) == _fold(dados.get("lugar")):
        return next(p for p in pontos if p["id"] == "entrada")
    nos = [{"id": p["id"], "titulo": p["nomes"][0], "subtitulo": p["nomes"][-1]} for p in pontos]
    achado = _ponto_do_local(local, nos)
    return next((p for p in pontos if achado and p["id"] == achado["id"]), None)


def ponto_atual(roteiro_id: str, world: dict) -> dict | None:
    """Onde o herói está no mapa: o ponto do local atual; se o local não for um ponto do mapa (um trecho
    entre dois pontos), o último ponto onde ele esteve; no começo, a entrada. Nunca o próximo objetivo."""
    pontos = pontos_da_missao(roteiro_id)
    if not pontos:
        return None
    achado = ponto_do_local(roteiro_id, world.get("local") or world.get("lugar"))
    if achado:
        return achado
    visitados = [v for v in world.get("locaisVisitados") or [] if any(p["id"] == v for p in pontos)]
    ultimo = visitados[-1] if visitados else "entrada"
    return next(p for p in pontos if p["id"] == ultimo)


def registrar_visita(world: dict) -> None:
    """Guarda o ponto do mapa onde o herói está (lista de visitados, o último por último). Sem limite de tamanho: cada
    ponto entra uma vez só, e esquecer um deles o poria de volta sob a névoa."""
    ponto = ponto_do_local(str(world.get("roteiroId") or ""), world.get("local"))
    if not ponto:
        return
    visitados = [v for v in world.get("locaisVisitados") or [] if v != ponto["id"]]
    world["locaisVisitados"] = [*visitados, ponto["id"]]


# Verbos de deslocamento para outro lugar (não "fico perto", "me afasto"): ir, voltar, subir, descer...
_VERBOS_DE_IR = (
    r"\b(vou|ir|volto|voltar|voltamos|retorno|retornar|regresso|regressar|desco|descer|descemos|subo|subir|"
    r"subimos|sigo|seguir|caminho|caminhar|ando|andar|corro|correr|atravesso|atravessar|levo|levar|vamos)\b"
)
# Ir até uma pessoa: verbo de ida seguido de "até", "para", "atrás de", "falar com"... e o nome.
_IR_ATE_ALGUEM = (
    r"\b(?:vou|ir|volto|voltar|voltamos|retorno|retornar|regresso|regressar|corro|correr|ando|andar|caminho|"
    r"caminhar|vamos)\s+(?:ate|para|pra|ao encontro d[eoa]s?|atras d[eoa]s?|(?:\w+ )?falar com|procurar|buscar)\s+"
)
# Palavras que nunca identificam um ponto sozinhas.
_PALAVRAS_VAZIAS = {"para", "pela", "pelo", "ate", "ao", "aos", "com", "sem", "entre", "sobre"}


def _palavras(texto: object) -> list[str]:
    import re

    return [w for w in re.findall(r"\w+", _fold(texto)) if len(w) >= 4 and w not in _PALAVRAS_VAZIAS]


def _lugar(ponto: dict) -> tuple[str, ...]:
    """O lugar de um ponto: os nomes dele. Dois pontos com os mesmos nomes são o mesmo lugar."""
    return tuple(_fold(n) for n in ponto.get("nomes") or [])


def _chaves_dos_pontos(roteiro_id: str) -> dict[str, set[str]]:
    dados = _dados(f"missao-{roteiro_id}") if roteiro_id else None
    return chaves_do_mapa(dados) if dados else {}


def chaves_do_mapa(dados: dict) -> dict[str, set[str]]:
    """Palavras que identificam cada ponto: as dos nomes que só aquele ponto tem (fora a região), mais os
    apelidos do mapa (campo opcional "apelidos" em data/mapas). "farol" está em dois pontos: não decide.
    Ponto sem chave não é destino de botão nem de frase: só a narração o alcança."""
    pontos = pontos_do_mapa(dados)
    regiao = set(_palavras(dados.get("lugar")))
    # Fora também a palavra que casa com a região pelo prefixo (a mesma regra de destino_declarado): "Capela de cinza"
    # não pode atender por "Ruínas de Cinzário", nem "Casa azul do alto da ladeira" por "Ladeiras da Aquarela".
    prefixos = {w[:5] for w in regiao if len(w) >= 5}

    def _da_regiao(w: str) -> bool:
        return w in regiao or (len(w) >= 5 and w[:5] in prefixos)

    por_ponto = {p["id"]: {w for nome in p["nomes"] for w in _palavras(nome) if not _da_regiao(w)} for p in pontos}
    # Cartão 358 (Caverna dos Cogumelos): dois marcos no mesmo lugar ganham dois pontos com o mesmo nome ("Primeira
    # câmara da gruta"). É um lugar só: a palavra conta uma vez por lugar, senão nenhum ponto tinha chave e o botão
    # do mapa não movia o herói na missão inteira.
    contagem: dict[str, int] = {}
    for palavras in {_lugar(p): por_ponto[p["id"]] for p in pontos}.values():
        for w in palavras:
            contagem[w] = contagem.get(w, 0) + 1
    chaves = {pid: {w for w in palavras if contagem[w] == 1} for pid, palavras in por_ponto.items()}
    for p in pontos:
        chaves[p["id"]] |= {w for a in p["apelidos"] for w in _palavras(a)}
    return chaves


def destino_declarado(world: dict, texto: str) -> dict | None:
    """O jogador disse que vai a um ponto do mapa? ("volto ao cais", "desço até a escadaria",
    "volto para falar com Maíra" quando Maíra está num ponto conhecido). Devolve o ponto ou None."""
    import re

    roteiro_id = str(world.get("roteiroId") or "")
    folded = _fold(texto)
    if not roteiro_id or not folded or re.search(_VERBOS_DE_IR, folded) is None:
        return None
    pontos = {p["id"]: p for p in pontos_da_missao(roteiro_id)}
    if not pontos:
        return None
    palavras = _palavras(folded)
    achados = [pid for pid, chaves in _chaves_dos_pontos(roteiro_id).items()
               if any(p == c or (len(c) >= 5 and p[:5] == c[:5]) for c in chaves for p in palavras)]
    if achados and len({_lugar(pontos[pid]) for pid in achados}) == 1:
        return pontos[achados[0]]  # um lugar só (pode ter dois pontos: dois marcos no mesmo lugar, cartão 358)
    if achados:
        return None  # dois lugares citados: a narração decide
    # Sem lugar citado: ir até um NPC que está num ponto conhecido ("volto até Maíra").
    from app.engine.objetos import local_do_npc

    # Só quando o jogador vai ATÉ a pessoa ("volto até Maíra", "vou falar com Maíra"). "Sigo o Joaquim",
    # "vamos esperar o Joaquim" ou "pergunto ao Joaquim" é com quem está junto: o local guardado do NPC pode
    # ser antigo, e mover por ele levava o herói de volta a uma cena de cinco turnos antes (relato do Wendel).
    for npc in world.get("npcs") or []:
        if not isinstance(npc, dict) or not npc.get("nome"):
            continue
        primeiro = _fold(npc["nome"]).split()[0]
        if len(primeiro) >= 3 and re.search(_IR_ATE_ALGUEM + r"(?:\w+ ){0,3}" + re.escape(primeiro) + r"\b", folded):
            onde = local_do_npc(npc, world)
            ponto = ponto_do_local(roteiro_id, onde) if onde else None
            if ponto:
                return ponto
    return None


def mover_por_texto(world: dict, texto: str) -> list[str]:
    """Movimento decidido pelo motor: ir a um ponto do mapa já visitado troca a cena atual (local), leva
    junto quem acompanha e atualiza quem está presente. Fora de combate. Devolve a linha do motor."""
    roteiro_id = str(world.get("roteiroId") or "")
    if not roteiro_id:
        return []
    em_luta = any(isinstance(e, dict) and e.get("ativo") and int(e.get("vida") or 0) > 0
                  and not e.get("superado") and not e.get("recuou") for e in world.get("inimigos") or [])
    if em_luta:
        return []  # no meio da luta, sair é fuga (regra do combate), não viagem
    destino = destino_declarado(world, texto)
    if not destino:
        return []
    atual = ponto_atual(roteiro_id, world)
    if atual and atual["id"] == destino["id"]:
        return []
    visitados = {"entrada", *(world.get("locaisVisitados") or [])}
    feitos = world.get("progressoConclusao") or {}
    visitados |= {"obj-" + k for k, v in feitos.items() if v}
    # Lugar novo também: "vou até o Arquivo" faz o mesmo que o botão do mapa (playtest da saga, 15/12: a viagem
    # por texto era ignorada e queimava o turno). A narração conta a chegada; o motor já trocou a cena.
    verbo = "volta para" if destino["id"] in visitados else "vai até"
    from app.memory import sincronizar_presenca

    local_antes = str(world.get("local") or world.get("lugar") or "")
    world["local"] = destino["nome"]
    world["_movidoPeloMotor"] = destino["nome"]
    registrar_visita(world)
    sincronizar_presenca(world, local_antes, {}, texto)
    return [f"🧭 Você {verbo} {destino['nome']}."]


def validar_mapas() -> list[str]:
    erros = []
    for saga_id, saga_obj in SAGAS.items():
        nome = MAPA_DA_SAGA.get(saga_id)
        dados_saga = _dados(nome) if nome else None
        numeros = {a.numero for a in saga_obj.atos}
        if not dados_saga:
            erros.append(f"saga {saga_id} sem mapa")
            continue
        if dados_saga.get("id") != nome or dados_saga.get("sagaId") != saga_id:
            erros.append(f"{nome}: id ou sagaId errado")
        if {a["numero"] for a in dados_saga["atos"]} != numeros:
            erros.append(f"{nome}: precisa de todos os atos")
        ids = {l["id"] for l in dados_saga["locais"]}
        for pos in dados_saga["atos"]:
            if not set(pos["locais"]) <= ids:
                erros.append(f"{nome}: ato {pos['numero']} cita lugar inexistente")
    from app.engine.prova import PROVA_ID

    # Cartão 365: a Prova fica fora do catálogo, mas a tela lista os objetivos dela como os de qualquer missão.
    for rid in [*CATALOG, *ATOS, PROVA_ID]:
        dados = _dados(f"missao-{rid}")
        if not dados:
            erros.append(f"missão {rid} sem mapa")
            continue
        marcos = {m for m, _ in _marcos(rid)}
        no_mapa = {o["marco"] for o in dados["objetivos"]}
        if marcos != no_mapa:
            erros.append(f"missão {rid}: marcos {sorted(marcos ^ no_mapa)} fora do mapa")
        erros += _erros_da_revelacao(rid, dados, no_mapa)
    return erros


def _erros_da_revelacao(rid: str, dados: dict, no_mapa: set) -> list[str]:
    """Confere o campo opcional "revelacao" do mapa da missão: marco do mapa, fundo e clareira dentro da carta."""
    revelacao = dados.get("revelacao")
    if revelacao is None:
        return []
    clareira = revelacao.get("clareira") or {}
    if revelacao.get("marco") not in no_mapa or not revelacao.get("fundo"):
        return [f"missão {rid}: revelacao sem marco do mapa ou sem fundo"]
    dentro = (0 <= clareira.get("x", -1) <= dados["coord"]["largura"]
              and 0 <= clareira.get("y", -1) <= dados["coord"]["altura"] and clareira.get("raio", 0) > 0)
    return [f"missão {rid}: clareira da revelacao fora da carta"] if clareira and not dentro else []
