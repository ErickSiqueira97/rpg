"""Contratos de rotina da Guilda do Arremate (plano de progressão, fase 3).

Contratos curtos montados pelo servidor a partir de modelos (praga, escolta, achado perdido, recado), em cinco
lugares do Multiverso e nos seis ranks. Servem para o herói sempre ter o que fazer quando acaba o conteúdo
escrito da faixa dele.

- O quadro oferece 3 por dia a cada herói, sorteados com semente fixa (herói + dia): o servidor sempre sabe o
  que foi oferecido, e só o que está no quadro de hoje pode ser aceito.
- Pagam metade do XP e das Runas do rank (app.progressao, tipo "rotina"), sem o freio de repetição, e só os
  3 primeiros concluídos no dia pagam alguma coisa.
- Não contam como feito da Guilda: só contratos escritos e sagas sobem rank.

Os números do inimigo final saem das faixas do validador de histórias para o nível do rank.
"""

from __future__ import annotations

import hashlib

from app import cacada
from app.guilda import RANKS, estado as estado_guilda, rank_por_nivel
from app.missions import MissionScript
from app.validar_historias import faixa_de_ca, faixa_de_vida

PREFIXO = "rotina-"
POR_DIA = 3
LIMITE_PAGO_DIA = 3
CAMPO_DIA = "rotinaDia"

# Nível de cada rank para montar o contrato (meio da faixa do rank).
NIVEL_DO_RANK = {"E": 1, "D": 3, "C": 6, "B": 9, "A": 13, "S": 18}

# Lugares e quem aparece em cada um. Os textos usam as formas com artigo para concordar em gênero.
LUGARES = (
    {"id": "vespera", "lugar": "Arredores de Véspera", "em": "nos arredores de Véspera", "por": "pelos arredores de Véspera",
     "de": "dos arredores de Véspera", "praga": "ratos-de-lanterna", "aPraga": "os ratos-de-lanterna",
     "inimigos": {"praga": "Rato-Rei de Lanterna", "escolta": "Salteadores da Estrada Velha",
                  "achado": "Sentinela de Pedra Rachada", "recado": "Cobrador de Capuz Cinza"}},
    {"id": "metronomo", "lugar": "Engrenagens do Metrônomo", "em": "nas engrenagens do Metrônomo",
     "por": "pelas engrenagens do Metrônomo", "de": "das engrenagens do Metrônomo", "praga": "traças-de-engrenagem",
     "aPraga": "as traças-de-engrenagem",
     "inimigos": {"praga": "Traça-Mãe de Engrenagem", "escolta": "Bando dos Ponteiros Soltos",
                  "achado": "Autômato de Corda Partida", "recado": "Relojoeiro Renegado"}},
    {"id": "aquarela", "lugar": "Ladeiras da Aquarela", "em": "nas ladeiras da Aquarela", "por": "pelas ladeiras da Aquarela",
     "de": "das ladeiras da Aquarela", "praga": "coelhos-de-tinta", "aPraga": "os coelhos-de-tinta",
     "inimigos": {"praga": "Lebre Borrada", "escolta": "Borradores da Ladeira",
                  "achado": "Gárgula de Guache", "recado": "Pintor sem Rosto"}},
    {"id": "cinzario", "lugar": "Ruínas de Cinzário", "em": "nas ruínas de Cinzário", "por": "pelas ruínas de Cinzário",
     "de": "das ruínas de Cinzário", "praga": "besouros-de-brasa", "aPraga": "os besouros-de-brasa",
     "inimigos": {"praga": "Besouro-Fornalha", "escolta": "Saqueadores do Rescaldo",
                  "achado": "Vigia de Carvão", "recado": "Arquivista Chamuscado"}},
    {"id": "avesso", "lugar": "Galerias do Avesso", "em": "nas galerias do Avesso", "por": "pelas galerias do Avesso",
     "de": "das galerias do Avesso", "praga": "aranhas-de-avesso", "aPraga": "as aranhas-de-avesso",
     "inimigos": {"praga": "Tecelã do Avesso", "escolta": "Bando da Corda Torta",
                  "achado": "Eco da Galeria Funda", "recado": "Sombra que Sobe"}},
)


def _modelos():
    """Cada modelo: (id, título, objetivo, cenas, marcos, pendentes do mapa). Os textos evitam concordar com o
    nome do inimigo (que pode ser masculino, feminino ou um bando)."""
    return (
        ("praga", "Praga de {praga}",
         "Achar de onde vêm {aPraga} que andam {em}, enfrentar o maior da praga e decidir o destino do ninho.",
         ("Um morador {de} mostra o estrago: {aPraga} roeram o que havia de mais útil e voltam toda noite.",
          "Rastros e restos levam até a origem da praga; um teste de busca ou de conhecimento acha o ninho.",
          "No ninho, a ninhada tem guarda: {inimigo}. Dá para enfrentar, afugentar ou atrair para longe com astúcia.",
          "Superado o maior da praga, resta o ninho: queimar, selar a entrada ou levar os ovos para a Guilda estudar."),
         (("origemAchada", "Origem da praga encontrada", "narrativo"),
          ("pragaVencida", "Maior da praga superado", "inimigo"),
          ("destinoDoNinho", "Destino do ninho decidido", "final")),
         ("Seguir os rastros", "Enfrentar o maior da praga", "Decidir o destino do ninho")),
        ("escolta", "Escolta {por}",
         "Levar um carregador da Guilda e sua carga {por}, passar pela emboscada e decidir o destino da carga.",
         ("Na saída, o carregador da Guilda pede pressa: a carga vale mais do que ele pode dizer.",
          "Há dois caminhos {por}; ler o terreno ou ouvir os moradores mostra o mais seguro.",
          "No trecho mais estreito vem a emboscada: {inimigo}. Dá para lutar, enganar, subornar ou dar a volta.",
          "Na chegada, o carregador hesita: entregar a carga ao destinatário, devolvê-la à Guilda ou abri-la."),
         (("rotaEscolhida", "Rota segura escolhida", "narrativo"),
          ("emboscadaVencida", "Emboscada superada", "inimigo"),
          ("destinoDaCarga", "Destino da carga decidido", "final")),
         ("Escolher a rota", "Passar pela emboscada", "Decidir o destino da carga")),
        ("achado", "O relicário perdido {em}",
         "Encontrar o relicário que um explorador perdeu {em}, passar por quem o guarda e decidir o destino do relicário.",
         ("Na Guilda, a irmã do explorador conta onde ele foi visto pela última vez e o que o relicário guarda.",
          "Marcas, objetos largados e um morador desconfiado levam ao lugar onde o relicário caiu.",
          "O lugar tem guarda e ninguém passa: {inimigo}. Dá para lutar, convencer ou contornar.",
          "Com o relicário na mão: devolver à família, entregar à Guilda ou ficar com ele."),
         (("pistaSeguida", "Pista do relicário seguida", "narrativo"),
          ("guardiaoVencido", "Guardião do relicário superado", "inimigo"),
          ("destinoDoRelicario", "Destino do relicário decidido", "final")),
         ("Seguir a pista", "Passar pelo guardião", "Decidir o destino do relicário")),
        ("recado", "Recado lacrado {em}",
         "Levar um recado lacrado da Guilda {por}, escapar de quem o quer e decidir o destino do recado.",
         ("Quitéria Alinhavo entrega o recado lacrado e um nome: quem deve recebê-lo {em}.",
          "O destinatário mudou de endereço; perguntar, observar e seguir rastros mostra onde ele está agora.",
          "Alguém quer o recado a qualquer custo: {inimigo}. Dá para lutar, despistar ou convencer a desistir.",
          "Diante do destinatário, a escolha: entregar o recado lacrado, lê-lo antes ou devolvê-lo à Guilda."),
         (("destinatarioAchado", "Destinatário do recado encontrado", "narrativo"),
          ("perseguidorVencido", "Perseguidor do recado superado", "inimigo"),
          ("destinoDoRecado", "Destino do recado decidido", "final")),
         ("Achar o destinatário", "Escapar do perseguidor", "Decidir o destino do recado")),
    )


MODELOS = _modelos()


def _inimigo(nivel: int) -> tuple[int, int]:
    vmin, vmax = faixa_de_vida(nivel)
    cmin, cmax = faixa_de_ca(nivel)
    return (vmin + vmax) // 2, (cmin + cmax) // 2


def _montar(modelo, lugar: dict, rank: str) -> MissionScript:
    mid, titulo, objetivo, cenas, marcos, _pendentes = modelo
    nome_inimigo = lugar["inimigos"][mid]
    campos = {**{k: v for k, v in lugar.items() if isinstance(v, str)}, "inimigo": nome_inimigo}
    nivel = NIVEL_DO_RANK[rank]
    vida, ca = _inimigo(nivel)
    return MissionScript(
        id=f"{PREFIXO}{mid}-{lugar['id']}-{rank.lower()}",
        kind="missao",
        title=f"Rotina {rank}: {titulo.format(**campos)}",
        place=lugar["lugar"],
        objective=objetivo.format(**campos),
        beats=tuple(c.format(**campos) for c in cenas),
        span="cerca de 6 a 10 turnos",
        recommended_level=nivel,
        final_enemy=(f"rotina_{mid}_{lugar['id']}_{rank.lower()}", nome_inimigo, vida, ca),
        markers=marcos,
    )


ROTINAS: dict[str, MissionScript] = {
    s.id: s for s in (_montar(m, l, r) for r in RANKS for m in MODELOS for l in LUGARES)
}

# SRD 5.2.1, Etapa 3: a Caçada, quinto modelo, com as criaturas do SRD (app/cacada.py). Um contrato por criatura,
# no rank e no lugar dela. Os 4 modelos de cima não mudam.
MODELO_CACADA = (
    "caca", "Caçada {em}",
    "Seguir os rastros de {inimigo} {em} até o covil, enfrentar a criatura e decidir o destino do covil.",
    ("Na Guilda, um morador {de} conta o que viu: {inimigo} anda por perto e ninguém sai depois do escuro. "
     "A Guilda paga pelo rastro, não pelo boato.",
     "Rastrear é o contrato: os sinais frescos {em} dizem por onde a criatura passou e quando. Olho bom lê sozinho; "
     "quem não lê investiga, com um teste de rastreio, sobrevivência ou conhecimento, até achar a trilha.",
     "Achada a trilha, o rastro esquenta perto do covil e a criatura já não é surpresa: {inimigo}. Quem leu os "
     "sinais escolhe o terreno: enfrentar, atrair para uma armadilha ou espantar com astúcia.",
     "Superada a criatura, resta o covil: queimar, selar a entrada ou deixar como está e avisar a Guilda."),
    (("rastroAchado", "Rastro da criatura encontrado", "narrativo"),
     ("criaturaVencida", "Criatura da caçada superada", "inimigo"),
     ("destinoDoCovil", "Destino do covil decidido", "final")),
    ("Seguir o rastro", "Enfrentar a criatura", "Decidir o destino do covil"),
)

# A mecânica da caçada (app/caca.py): a própria criatura do contrato em duas pistas no marco do rastro. Os textos
# não nomeiam a criatura: a pista é o sinal. (frescor dos sinais, sinais perto do covil) por tipo de criatura.
SINAIS_POR_TIPO = {
    "besta": ("O cheiro de bicho ainda está no ar e a terra revirada não secou.",
              "Pelos presos nos galhos, ossos roídos e o cheiro forte de toca: o covil está a poucos passos."),
    "monstruosidade": ("Nada que ande por aqui deixa marca assim, e estas são de hoje.",
                       "As marcas se amontoam, umas por cima das outras, e o silêncio em volta é de bicho que caça: "
                       "o covil está logo adiante."),
    "humanoide": ("Cinza ainda morna de uma fogueira pequena e passos de quem pisa com cuidado.",
                  "Restos de comida, uma trilha de vigia batida e um abrigo mal escondido: o acampamento está logo "
                  "ali."),
    "aberracao": ("O ar em volta parece torto, como se o lugar lembrasse de algo que não devia, e a sensação é recente.",
                  "As sombras não batem com as coisas e um zumbido baixo cresce a cada passo: o covil está logo "
                  "adiante."),
}
MARCO_DO_RASTRO = "rastroAchado"


def _pistas_da_cacada(cid: str, c: dict, lugar: dict) -> tuple[dict, ...]:
    """Rastros em dois tempos, da criatura do contrato. A ordem importa: o motor percebe a espécie uma vez e pula a
    que já viu, e os sinais frescos continuam valendo depois do marco; com o rastro que esquenta antes, cada tempo
    tem o seu texto (antes do marco, os frescos; depois, se ela ainda não foi avistada, o que esquenta)."""
    fresco, quente = SINAIS_POR_TIPO.get(str(c.get("tipo") or ""), SINAIS_POR_TIPO["besta"])
    especie = cacada.inimigo_id(cid)
    sinal = str(c.get("pista") or f"Pegadas e restos {lugar['em']}.").strip()
    return (
        {"especie": especie, "pista": {"onde": MARCO_DO_RASTRO, "tipo": "rastro",
                                       "condicao": f"apos_marco:{MARCO_DO_RASTRO}",
                                       "texto": f"Perto do covil, {lugar['em']}, os sinais ficam inequívocos. {quente}"}},
        {"especie": especie, "pista": {"onde": MARCO_DO_RASTRO, "tipo": "pegadas", "condicao": "qualquer",
                                       "texto": f"{sinal} {fresco}"}},
    )


def _montar_cacada(cid: str, c: dict) -> MissionScript | None:
    lugar = next((item for item in LUGARES if item["id"] == c.get("lugar")), None)
    if lugar is None or c.get("rank") not in RANKS:
        return None
    mid, titulo, objetivo, cenas, marcos, _pendentes = MODELO_CACADA
    campos = {**{k: v for k, v in lugar.items() if isinstance(v, str)}, "inimigo": c["nome"]}
    return MissionScript(
        id=f"{PREFIXO}{mid}-{lugar['id']}-{c['rank'].lower()}-{cid}",
        kind="missao",
        title=f"Rotina {c['rank']}: {titulo.format(**campos)} ({c['nome']})",
        place=lugar["lugar"],
        objective=objetivo.format(**campos),
        beats=tuple(cena.format(**campos) for cena in cenas),
        span="cerca de 6 a 10 turnos",
        recommended_level=int(c.get("nivel") or NIVEL_DO_RANK[c["rank"]]),
        final_enemy=(cacada.inimigo_id(cid), c["nome"], int(c["vida"]), int(c["ca"])),
        final_enemy_stats=cacada.ficha_de_luta(c),
        markers=marcos,
        caca=_pistas_da_cacada(cid, c, lugar),
    )


CACADAS: dict[str, MissionScript] = {
    s.id: s for s in (_montar_cacada(cid, c) for cid, c in cacada.criaturas().items()) if s is not None
}
ROTINAS.update(CACADAS)


def eh_rotina(roteiro_id: str | None) -> bool:
    return str(roteiro_id or "").startswith(PREFIXO)


def mapa(roteiro_id: str) -> dict | None:
    """Mapa simples do contrato, no mesmo formato de data/mapas/missao-*.json."""
    script = ROTINAS.get(roteiro_id)
    if script is None:
        return None
    modelo = next(m for m in (*MODELOS, MODELO_CACADA) if roteiro_id.startswith(f"{PREFIXO}{m[0]}-"))
    pontos = ((380, 470), (640, 310), (860, 170))
    return {
        "id": f"missao-{roteiro_id}", "roteiroId": roteiro_id, "lugar": script.place,
        "coord": {"largura": 1000, "altura": 700},
        "entrada": {"id": "entrada", "titulo": "Balcão da Guilda", "subtitulo": script.place, "x": 120, "y": 580},
        "objetivos": [{"marco": marco[0], "subtitulo": script.place, "x": x, "y": y, "pendente": pendente}
                      for marco, (x, y), pendente in zip(script.markers, pontos, modelo[5])],
    }


def rank_do_heroi(sheet: dict | None) -> str:
    """Rank da Guilda, se já tem; senão, o rank que o nível dele alcança."""
    rank = estado_guilda(sheet or {})["rank"]
    return rank if rank in RANKS else rank_por_nivel(int((sheet or {}).get("nivel") or 1))


def oferta_do_dia(personagem_id: str, sheet: dict | None, dia: str) -> list[MissionScript]:
    """Os 3 contratos de rotina de hoje para este herói, no rank dele, com modelos diferentes."""
    rank = rank_do_heroi(sheet)
    semente = int(hashlib.sha256(f"{personagem_id}|{dia}".encode()).hexdigest(), 16)
    # A Caçada entra no sorteio só quando há criatura do SRD no rank do herói e até o nível dele.
    nivel = int((sheet or {}).get("nivel") or 1)
    cacadas = [s for s in CACADAS.values() if s.id.split("-")[3] == rank.lower() and s.recommended_level <= nivel]
    modelos = list(MODELOS) + ([MODELO_CACADA] if cacadas else [])
    escolhidos = []
    for _ in range(min(POR_DIA, len(modelos))):
        modelo = modelos.pop(semente % len(modelos))
        semente //= 7
        lugar = LUGARES[semente % len(LUGARES)]
        semente //= 7
        if modelo is MODELO_CACADA:
            daqui = [s for s in cacadas if s.id.split("-")[2] == lugar["id"]] or cacadas
            escolhidos.append(daqui[semente % len(daqui)])
            semente //= 7
            continue
        escolhidos.append(ROTINAS[f"{PREFIXO}{modelo[0]}-{lugar['id']}-{rank.lower()}"])
    return escolhidos


def pagas_hoje(sheet: dict | None, dia: str) -> int:
    registro = (sheet or {}).get(CAMPO_DIA)
    if not isinstance(registro, dict) or registro.get("dia") != dia:
        return 0
    return int(registro.get("pagas") or 0)


def restantes_hoje(sheet: dict | None, dia: str) -> int:
    return max(0, LIMITE_PAGO_DIA - pagas_hoje(sheet, dia))


def marcar_paga(sheet: dict, dia: str) -> dict:
    atualizado = dict(sheet)
    atualizado[CAMPO_DIA] = {"dia": dia, "pagas": pagas_hoje(sheet, dia) + 1}
    return atualizado
