"""A Prova da Guilda (Fase 3): a primeira missão da Guilda do Arremate, inteira no motor.

Etapas, todas confirmadas pelo motor (o narrador só conta a cena):
1. Chegada ao salão: a primeira ação do jogador fecha a etapa e apresenta o teste.
2. Teste de atributo: pelo atributo principal da classe, CD 13 visível. Sucesso 2 pontos, falha 0; a Prova segue.
3. Boneco de Aferição: luta normal do motor, mas não letal. Derrubar o boneco 2 pontos; aguentar 3 rodadas 1;
   cair a 0 PV 0 (o herói fica de joelhos com 1 PV, sem testes contra a morte).
4. Decisão: proteger o recruta, cumprir a missão (levar o selo) ou recuar com informação. Cada uma 2 pontos.
5. Resultado: a missão é concluída pelo motor; o rank é calculado e gravado antes da narração (app/narrator.py).
"""

from __future__ import annotations

import re
import unicodedata

from app.frases import plural
from app.engine.math import ATTR_NAMES, SKILL_NAMES, proficiency
from app.missions import MissionScript

PROVA_ID = "prova-da-guilda"
CD_PROVA = 13
# Fase 2, item 26: 3 rodadas (eram 4) para a Prova caber em até 6 turnos do jogador, com a recompensa antes de 3 min.
RODADAS_BONECO = 3
BONECO_ID = "boneco_afericao"
BONECO_NOME = "Boneco de Aferição"

# Atributo principal da classe -> (tipo de teste, perícia, cena). Vigor é salvaguarda.
TESTES = {
    "forca": ("pericia", "atletismo", "erguer a grade do poço de treino"),
    "agilidade": ("pericia", "acrobacia", "atravessar o corredor de pêndulos"),
    "percepcao": ("pericia", "percepcao", "achar o selo escondido na sala de prova"),
    "intelecto": ("pericia", "investigacao", "ler o mapa rasgado de uma masmorra anômala"),
    "essencia": ("pericia", "persuasao", "acalmar um mensageiro em pânico no balcão"),
    "vigor": ("salvaguarda", "", "aguentar o ar viciado do poço de treino"),
}

DECISOES = {
    "proteger": (r"\b(protej\w*|proteg\w*|salv\w*|soco?rr\w*|ajud\w*|tir\w* (o )?recruta|levant\w* a viga|"
                 r"recruta primeiro|cuido do recruta)\b",
                 "Protegeu o recruta preso sob a viga e deixou o selo para trás.",
                 "O recruta que você salvou passa a ser um rosto conhecido no salão."),
    "cumprir": (r"\b(pego o selo|peg\w* o selo|lev\w* o selo|cumpr\w*|agarr\w* o selo|busco o selo|vou ao selo)\b",
                "Cumpriu a missão e levou o selo da Prova.",
                "O selo da Prova fica com você."),
    "recuar": (r"\b(recu\w*|volto com|marc\w* (onde|o ponto)|anot\w*|aviso a guilda|relat\w*|reporto|"
               r"recuo com|levo a informac\w*)\b",
               "Recuou com informação: marcou onde a passagem cede e avisou a Guilda.",
               "A Guilda registra a sua pista sobre a passagem que cede."),
}
PONTOS_DECISAO = 2

PROVA = MissionScript(
    id=PROVA_ID,
    kind="missao",
    title="A Prova da Guilda",
    place="Salão da Guilda do Arremate",
    objective="Passar pelas três provas da Guilda do Arremate e receber o primeiro rank.",
    beats=(
        "O herói chega ao Salão da Guilda do Arremate. Quitéria Alinhavo, escrivã do balcão, apresenta o salão, "
        "o quadro de contratos e a Balança de Aferição. Sem combate.",
        "Primeira prova: um teste ligado ao atributo principal do herói, com CD visível. O dado já vem rolado; "
        "acertar ou errar, a Prova segue.",
        "Segunda prova: o Boneco de Aferição, um constructo de treino da Guilda. Não é um chefe e não mata: a 0 PV o "
        "herói fica de joelhos e a prova termina.",
        "Terceira prova: no corredor do poço, um recruta fica preso sob uma viga enquanto o selo da Prova está à "
        "vista. Proteger o recruta, cumprir a missão (levar o selo) ou recuar com informação.",
        "Resultado: Quitéria lê em voz alta o que a Balança marcou. O rank já vem calculado: diga o que a Balança "
        "marcou, nunca outro rank.",
    ),
    span="cerca de 6 a 10 turnos",
    recommended_level=1,
    markers=(
        ("provaChegada", "Chegada ao salão", "narrativo"),
        ("provaAtributo", "Primeira prova: teste", "narrativo"),
        ("provaCombate", "Segunda prova: Boneco de Aferição", "inimigo"),
        ("provaDecisao", "Terceira prova: decisão", "final"),
    ),
    abertura=("Abra a cena no Salão da Guilda do Arremate: Quitéria Alinhavo recebe o herói no balcão, mostra o "
              "quadro de contratos e a Balança de Aferição e explica que a Prova tem três partes. Não comece "
              "nenhuma prova ainda."),
)


def _fold(texto: str) -> str:
    normal = unicodedata.normalize("NFKD", str(texto or "").lower())
    return "".join(c for c in normal if not unicodedata.combining(c))


def eh_prova(world: dict | None) -> bool:
    return str((world or {}).get("roteiroId") or "") == PROVA_ID


def atributo_da_classe(sheet: dict | None) -> str:
    from app.engine.sheet import CLASSES

    classe = CLASSES.get(str((sheet or {}).get("classeId") or ""))
    atributo = (classe or {}).get("atributo") or "forca"
    return atributo if atributo in TESTES else "forca"


def boneco(nivel: int) -> dict:
    """O constructo acompanha o nível do herói, dentro das faixas do validador de histórias."""
    n = max(1, min(20, int(nivel or 1)))
    vida = 6 * n + 2  # entre 4n e 10n+2
    return {"id": BONECO_ID, "nome": BONECO_NOME, "vida": vida, "vidaMax": vida, "ca": 11 + n // 2,
            "ataque": 1 + proficiency(n), "dado": 4 if n < 3 else 6, "danoMod": n // 3, "tipoDano": "contundente",
            # Fase 2, item 14: aferição não tem golpe de sorte. Sem crítico, a cauda que derrubava o herói de 7 PV some;
            # a simulação (tests/test_fase2_frente_a.py) mantém a média de PV no fim entre 40% e 80%.
            "semCritico": True,
            "ativo": False, "final": True, "naoLetal": True, "semFala": True}


def preparar(world: dict, sheet: dict | None) -> dict:
    """Mundo novo da Prova: estado das etapas e o boneco (ainda parado)."""
    atributo = atributo_da_classe(sheet)
    tipo, pericia, cena = TESTES[atributo]
    world["prova"] = {"etapa": "chegada", "atributo": atributo, "tipo": tipo, "pericia": pericia, "cena": cena,
                      "cd": CD_PROVA, "rodadas": 0, "resultados": {}, "pontos": {}}
    world["inimigos"] = [boneco(int((sheet or {}).get("nivel") or 1))]
    world.setdefault("local", LOCAL_DA_ETAPA["chegada"])
    return world


def _rotulo_teste(estado: dict) -> str:
    if estado["tipo"] == "salvaguarda":
        return "Resistência de " + ATTR_NAMES.get(estado["atributo"], estado["atributo"])
    return SKILL_NAMES.get(estado["pericia"], estado["pericia"])


# Onde a Prova acontece em cada etapa (data/mapas/missao-prova-da-guilda.json): o cabeçalho e o "Você está aqui"
# do mapa acompanham a etapa (playtest de 15/12: o mapa ficava na chegada durante a luta e a Prova 3).
LOCAL_DA_ETAPA = {"chegada": "Salão da Guilda do Arremate", "atributo": "Sala de provas", "combate": "Centro do salão",
                  "decisao": "Corredor do poço"}


def _mudar_etapa(world: dict, estado: dict, etapa: str) -> None:
    from app.mapas import registrar_visita

    estado["etapa"] = etapa
    if etapa in LOCAL_DA_ETAPA:
        world["local"] = LOCAL_DA_ETAPA[etapa]
        registrar_visita(world)


def _marcar(world: dict, marco: str, valor) -> None:
    progresso = dict(world.get("progressoConclusao") or {})
    progresso[marco] = valor
    world["progressoConclusao"] = progresso


# Cartão 365: as três saídas da Prova 3 viram botões pelo canal de sempre (mundo.decisaoFinal.opcoes, static/desfecho.js).
# Cada texto casa com o padrão dela em DECISOES (tests/test_cartao365_missoes.py confere).
SAIDAS = (("Proteger o recruta", "Protejo o recruta preso sob a viga."),
          ("Pegar o selo", "Pego o selo da Prova e cumpro a missão."),
          ("Recuar com a informação", "Recuo com a informação de onde a passagem cede."))


def decisao_publica(world: dict | None) -> dict | None:
    """O desfecho da Prova para a tela: só na etapa da decisão, com as três saídas (a Prova fica fora de em_desfecho)."""
    estado = (world or {}).get("prova")
    if not isinstance(estado, dict) or estado.get("etapa") != "decisao":
        return None
    from app.desfecho import COMO_PADRAO

    return {"ativa": True, "decisao": "Terceira prova: decisão", "como": COMO_PADRAO,
            "opcoes": [{"rotulo": r, "texto": t} for r, t in SAIDAS], "podeEncerrar": False, "turnos": 0, "falta": []}


def _linha_decisao() -> str:
    return ("Prova 3: no corredor do poço, uma viga cede e prende um recruta da Guilda; o selo da Prova brilha "
            "do outro lado. Diga o que faz: proteger o recruta, pegar o selo (cumprir a missão) ou recuar com a "
            "informação de onde a passagem cede.")


def _resultado(world: dict, sheet: dict, linhas: list[str], rolagem=None) -> dict:
    world["ultimaLinhas"] = list(linhas)
    return {"linhas": linhas, "rolagem": rolagem, "mundo": world, "sheet": sheet}


def antes(character, world: dict, sheet: dict, action: str, seed: str) -> dict | None:
    """Etapas da Prova que o motor resolve sozinho, antes da resolução normal. None = segue o motor de sempre."""
    estado = world.get("prova")
    if not isinstance(estado, dict):
        return None
    etapa = estado.get("etapa")
    if etapa == "chegada":
        _mudar_etapa(world, estado, "atributo")
        _marcar(world, "provaChegada", True)
        return _resultado(world, sheet, [
            "Quitéria Alinhavo carimba sua ficha de entrada: a Prova começou.",
            f"Prova 1: {estado['cena']}. Teste de {_rotulo_teste(estado)}, CD {estado['cd']}. "
            "Na próxima ação, faça a tentativa.",
        ])
    if etapa == "atributo":
        return _teste(character, world, sheet, estado, seed)
    if etapa == "decisao":
        return _decidir(world, sheet, estado, action)
    if etapa == "fim":
        return _resultado(world, sheet, ["A Prova já terminou. Quitéria espera você no balcão."])
    return None


def _teste(character, world: dict, sheet: dict, estado: dict, seed: str) -> dict:
    from app.engine.resolve import _bonus_and_sides, _roll_d20_for
    from app.engine.rng import roller
    from app.engine.sheet import pericias_proficientes

    salv = estado["tipo"] == "salvaguarda"
    atributo = estado["atributo"]
    proficiente = (atributo in set(sheet.get("salvaguardas") or [])) if salv else \
        (estado["pericia"] in pericias_proficientes(sheet))
    flat, vantagem, desvantagem, notas = _bonus_and_sides(
        character, sheet, world, kind="salvaguarda" if salv else "pericia", ability=atributo,
        proficient=proficiente, skill=estado["pericia"])
    dados, usado, modo = _roll_d20_for(sheet, roller(seed + "|prova"), vantagem and not desvantagem,
                                       desvantagem and not vantagem)
    total = usado + flat
    sucesso = total >= estado["cd"]
    rotulo = _rotulo_teste(estado)
    linha = f"🎲 {rotulo}: {usado} + {flat} = {total} vs CD {estado['cd']} — {'sucesso' if sucesso else 'falha'}"
    if notas:
        linha += " · " + ", ".join(notas)
    estado["resultados"]["atributo"] = "sucesso" if sucesso else "falha"
    estado["pontos"]["atributo"] = 2 if sucesso else 0
    _mudar_etapa(world, estado, "combate")
    _marcar(world, "provaAtributo", True)
    for inimigo in world.get("inimigos") or []:
        if inimigo.get("id") == BONECO_ID:
            inimigo.update({"ativo": True, "zona": world.get("zona") or "corpo", "local": world.get("local") or ""})
    rolagem = {"dados": dados, "modo": modo, "usado": usado, "mod": flat, "total": total, "cd": estado["cd"],
               "resultado": "sucesso" if sucesso else "falha", "margem": total - estado["cd"], "tipo": "teste",
               "rotulo": rotulo, "pericia": estado["pericia"], "atributo": atributo}
    return _resultado(world, sheet, [
        linha,
        "Prova 1 concluída." + (" A Balança registra o acerto." if sucesso else " A Balança registra a tentativa."),
        f"Prova 2: o {BONECO_NOME} se ergue no centro do salão. Ele não mata: derrube-o ou aguente "
        f"{plural(RODADAS_BONECO, 'rodada', 'rodadas')}.",
    ], rolagem)


def depois(world: dict, res: dict) -> None:
    """Depois da resolução normal, na etapa de combate: rodadas, vitória, resistência e o não letal."""
    estado = world.get("prova")
    if not isinstance(estado, dict) or estado.get("etapa") != "combate":
        return
    if not res.get("semRodada") and not res.get("repetida"):
        estado["rodadas"] = int(estado.get("rodadas") or 0) + 1
    alvo = next((e for e in world.get("inimigos") or [] if e.get("id") == BONECO_ID), None)
    linhas = list(res.get("linhas") or [])
    resultado = None
    if int(world.get("vida") or 0) <= 0 or world.get("morto") or world.get("derrota"):
        # Não letal: o herói fica de joelhos, sem testes contra a morte, sem perder nada.
        world["vida"] = 1
        for chave in ("morto", "derrota", "causaMorte", "caiuA0", "morte"):
            world.pop(chave, None)
        world["condicoes"] = [c for c in world.get("condicoes") or [] if c not in {"inconsciente", "caido"}]
        resultado, pontos = "caiu", 0
        linhas.append(f"Você cai de joelhos a 0 PV e o {BONECO_NOME} para no mesmo instante. Ninguém morre na "
                      "Prova: você se levanta com 1 PV.")
    elif alvo is None or int(alvo.get("vida") or 0) <= 0:
        resultado, pontos = "venceu", 2
        linhas.append(f"O {BONECO_NOME} desaba em peças. Prova 2 vencida.")
    elif alvo.get("superado") or alvo.get("rendido") or \
            (world.get("progressoConclusao") or {}).get("provaCombate"):
        # Superado sem derrubar (acordo, truque, contorno com teste vencido): o motor já aceitou como vitória
        # sem luta, a mesma regra de qualquer inimigo final. Vale como vencer.
        resultado, pontos = "superou", 2
        linhas.append(f"O {BONECO_NOME} baixa os braços: você superou a prova sem derrubá-lo. Prova 2 vencida.")
    elif estado["rodadas"] >= RODADAS_BONECO:
        resultado, pontos = "resistiu", 1
        linhas.append(f"Depois de {plural(RODADAS_BONECO, 'rodada', 'rodadas')} o {BONECO_NOME} trava e baixa os braços: você aguentou.")
    if resultado is None:
        return
    if alvo is not None:
        # "superado" quer dizer vencido sem luta (o perfil e a tela contam assim): só quando foi isso mesmo. Aguentar
        # as rodadas ou cair de joelhos só para o boneco ("recuou"), sem dizer que você o superou.
        alvo["ativo"] = False
        if resultado == "superou":
            alvo["superado"] = True
        elif resultado in {"resistiu", "caiu"}:
            alvo["recuou"] = True
    world.pop("iniciativa", None)
    estado["resultados"]["combate"] = resultado
    estado["pontos"]["combate"] = pontos
    _mudar_etapa(world, estado, "decisao")
    _marcar(world, "provaCombate", True)
    linhas.append(_linha_decisao())
    res["linhas"] = linhas
    world["ultimaLinhas"] = list(linhas)


def _decidir(world: dict, sheet: dict, estado: dict, action: str) -> dict:
    texto = _fold(action)
    escolha = next((nome for nome, (padrao, _c, _e) in DECISOES.items() if re.search(padrao, texto)), None)
    if escolha is None:
        return _resultado(world, sheet, ["A viga range: a Prova espera a sua decisão. " + _linha_decisao()])
    _padrao, cronica, efeito = DECISOES[escolha]
    estado["resultados"]["decisao"] = escolha
    estado["pontos"]["decisao"] = PONTOS_DECISAO
    estado["cronica"] = cronica
    estado["etapa"] = "fim"
    _marcar(world, "provaDecisao", cronica)
    world["objetivoStatus"] = "concluida"
    world["recompensaElegivel"] = True
    return _resultado(world, sheet, [f"Prova 3 concluída: {cronica[0].lower() + cronica[1:]}", efeito,
                                     "A Balança de Aferição pesa as três provas."])


def venceu_sem_lutar(world: dict | None) -> bool:
    """Na Prova, o Boneco só conta como vencido sem luta quando a etapa terminou em "superou"."""
    resultado = (((world or {}).get("prova") or {}).get("resultados") or {}).get("combate")
    return resultado in (None, "superou")


def pontos(world: dict | None) -> int:
    estado = (world or {}).get("prova") or {}
    return sum(int(v or 0) for v in (estado.get("pontos") or {}).values())
