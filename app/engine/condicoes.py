"""Registro único de condições (Etapa 0 do plano de poderes).

Uma condição só existe se estiver em CONDICOES, e todo efeito mecânico dela é lido daqui:
técnica, item, habilidade e inimigo usam as mesmas funções. Nada de `if` espalhado.

Guardado no próprio alvo (o `world` do herói ou o dicionário do inimigo):
- condicoes:        lista de ids ativos
- condicaoRodadas:  {id: rodadas restantes}; sem entrada = até ser removida
- condicaoSalvar:   {id: {"atributo": id, "cd": int}}; salvaguarda no fim da vez para sair
- condicaoFonte:    {id: chave de quem aplicou} (provocado mira essa fonte)
- condicaoMagica:   ids que vieram de técnica (anti-magia: app/engine/antimagia.py)

Campos de efeito de cada condição:
- ataque:        "vantagem" | "desvantagem" nos ataques de quem está com ela
- atacado:       "vantagem" | "desvantagem" para quem ataca o alvo com ela
- atacadoCorpo / atacadoLonge: idem, só corpo a corpo ou só à distância
- testes:        "desvantagem" em testes de perícia e de atributo
- vantagemContra: tipos de dano que ganham vantagem contra o alvo (molhado: elétrico, frio)
- perdeAcao:     perde a próxima ação (gasta a condição)
- semMovimento:  não troca de zona
- curaBloqueada: não recebe cura
- terminaAoAtacar: sai ao atacar ou falar (escondido)
- naoAtacaFonte: não ataca quem aplicou a condição (enfeitiçado); sai quando essa fonte o fere
- danoMenos:     tira 1dN do dano dos golpes dele (encolhido, Lote M3)
- semEspecial:   não usa a ação especial (silenciado, Lote M3)
- caMenos:       tira N da CA dele (vagaroso, Lote M4)
- salvaDesv:     atributos em que ele salva com desvantagem (vagaroso, Lote M4)
- nota:          texto curto na linha da rolagem
"""

from __future__ import annotations

from collections.abc import Callable

from app.engine.math import ATTR_NAMES

CONDICOES: dict[str, dict] = {
    # Condições do SRD que o motor já aplicava (mesmo comportamento de antes).
    "agarrado": {"nome": "Agarrado", "semMovimento": True},
    # Fase C7: amedrontado, atordoado, cego, enfeitiçado e incapacitado ganham o efeito do SRD 5.2.
    "amedrontado": {"nome": "Amedrontado", "ataque": "desvantagem", "testes": "desvantagem", "nota": "amedrontado"},
    "atordoado": {"nome": "Atordoado", "perdeAcao": True, "atacado": "vantagem", "nota": "atordoado",
                  "descricao": "Perde a próxima ação; quem o ataca tem vantagem."},
    "caido": {"nome": "Caído", "ataque": "desvantagem", "nota": "caído",
              "atacadoCorpo": "vantagem", "atacadoLonge": "desvantagem"},
    "cego": {"nome": "Cego", "ataque": "desvantagem", "atacado": "vantagem", "nota": "cego"},
    "contido": {"nome": "Contido", "semMovimento": True},
    "enfeiticado": {"nome": "Enfeitiçado", "naoAtacaFonte": True,
                    "descricao": "Não ataca quem o enfeitiçou; o encanto quebra se essa pessoa o ferir."},
    "envenenado": {"nome": "Envenenado", "ataque": "desvantagem", "testes": "desvantagem", "nota": "envenenado"},
    "exaustao": {"nome": "Exaustão"},
    "inconsciente": {"nome": "Inconsciente"},
    "incapacitado": {"nome": "Incapacitado", "perdeAcao": True, "descricao": "Perde a próxima ação."},
    "invisivel": {"nome": "Invisível", "ataque": "vantagem"},
    "paralisado": {"nome": "Paralisado"},
    "petrificado": {"nome": "Petrificado"},
    "surdo": {"nome": "Surdo"},
    # Novas (plano de poderes, Etapa 0).
    "impedido": {"nome": "Impedido", "semMovimento": True, "atacado": "vantagem", "nota": "impedido",
                 "descricao": "Preso no lugar: não troca de zona e quem o ataca tem vantagem."},
    "desorientado": {"nome": "Desorientado", "ataque": "desvantagem", "testes": "desvantagem", "nota": "desorientado",
                     "descricao": "Desvantagem em ataques e testes."},
    "escondido": {"nome": "Escondido", "ataque": "vantagem", "atacado": "desvantagem", "terminaAoAtacar": True,
                  "nota": "escondido", "descricao": "Vantagem no ataque e desvantagem contra ele; sai ao atacar ou falar."},
    "exausto": {"nome": "Exausto", "ataque": "desvantagem", "testes": "desvantagem", "nota": "exausto",
                "descricao": "Desvantagem em ataques e testes até passar."},
    "amaldicoado": {"nome": "Amaldiçoado", "curaBloqueada": True,
                    "descricao": "Não recebe cura enquanto durar."},
    "molhado": {"nome": "Molhado", "vantagemContra": ["eletrico", "frio"],
                "descricao": "Ataques elétricos e de frio têm vantagem contra ele."},
    "provocado": {"nome": "Provocado", "descricao": "Desvantagem em ataques contra quem não for a fonte da provocação."},
    "sem_acao": {"nome": "Sem ação", "perdeAcao": True, "descricao": "Perde a próxima ação."},
    # Fase C9: as maestrias de arma Enfraquecer (Sap) e Retardar (Slow) do SRD 5.2.
    "enfraquecido": {"nome": "Enfraquecido", "ataque": "desvantagem", "nota": "enfraquecido",
                     "descricao": "Desvantagem no próximo ataque."},
    "lento": {"nome": "Lento", "semMovimento": True,
              "descricao": "Não acompanha: quem sai do corpo a corpo dele não leva ataque de oportunidade."},
    # SRD 5.2.1, Etapa 4, Lote M2: Pó de Vaga-lume e Lança de Luz (iluminado), Peso no Ombro (agourado).
    "iluminado": {"nome": "Iluminado", "atacado": "vantagem", "nota": "iluminado", "apaga": ["invisivel", "escondido"],
                  "descricao": "Brilha: quem o ataca tem vantagem, e ele não fica Invisível nem Escondido."},
    "agourado": {"nome": "Agourado", "penalidade": 4, "nota": "agourado",
                 "descricao": "Tira 1d4 dos ataques e das resistências."},
    # Lote M3: Pé no Ar num inimigo (flutuando), Tamanho Trocado num inimigo (encolhido) e Zona Muda (silenciado).
    "flutuando": {"nome": "Flutuando", "ataque": "desvantagem", "semMovimento": True, "nota": "flutuando",
                  "descricao": "Solto no ar: desvantagem nos ataques e não troca de zona."},
    "encolhido": {"nome": "Encolhido", "danoMenos": 4, "nota": "encolhido",
                  "descricao": "Pequeno: tira 1d4 do dano dos golpes."},
    "silenciado": {"nome": "Silenciado", "semEspecial": True,
                   "descricao": "Nenhum som sai dele: não usa a ação especial (sopro, grito, feitiço)."},
    # Lote M4: Areia no Relógio (vagaroso) e Espiral que Prende (fascinado; quem não age é app/engine/magias_m4.py).
    "vagaroso": {"nome": "Vagaroso", "semMovimento": True, "caMenos": 2, "salvaDesv": ["agilidade"], "nota": "vagaroso",
                 "descricao": "O tempo pesa: -2 na defesa, desvantagem nas resistências de Agilidade e não troca de zona."},
    "fascinado": {"nome": "Fascinado", "semEspecial": True,
                  "descricao": "Preso numa espiral de cores: não age até levar dano ou se soltar."},
}

NOVAS = ("impedido", "desorientado", "escondido", "exausto", "amaldicoado", "molhado", "provocado", "sem_acao")
_LADOS = {"vantagem", "desvantagem"}


def validar_registro() -> list[str]:
    erros = []
    campos = {"nome", "descricao", "ataque", "atacado", "atacadoCorpo", "atacadoLonge", "testes", "vantagemContra",
              "perdeAcao", "semMovimento", "curaBloqueada", "terminaAoAtacar", "nota", "naoAtacaFonte", "apaga",
              "penalidade", "danoMenos", "semEspecial", "caMenos", "salvaDesv"}
    for cid, dados in CONDICOES.items():
        extras = set(dados) - campos
        if extras:
            erros.append(f"{cid}: campos desconhecidos {sorted(extras)}")
        for campo in ("ataque", "atacado", "atacadoCorpo", "atacadoLonge"):
            if campo in dados and dados[campo] not in _LADOS:
                erros.append(f"{cid}: {campo} inválido")
        if "testes" in dados and dados["testes"] != "desvantagem":
            erros.append(f"{cid}: testes inválido")
    return erros


# ---------------------------------------------------------------- estado no alvo

def ativas(alvo: dict | None) -> list[str]:
    return [str(c) for c in (alvo or {}).get("condicoes") or []]


def tem(alvo: dict | None, cid: str) -> bool:
    return cid in ativas(alvo)


def nome(cid: str) -> str:
    return CONDICOES.get(cid, {}).get("nome", cid)


def aplicar(alvo: dict, cid: str, rodadas: int = 0, *, cd: int = 0, salvar: str = "", fonte: str = "",
            magica: bool = False) -> bool:
    """Aplica (ou renova) a condição. Rodadas 0 = até ser removida. Devolve False se não existe.

    `magica`: veio de técnica (o Nulo resiste melhor e o Corte que Desfaz consegue cortar)."""
    if cid not in CONDICOES or _imune(alvo, cid):
        return False
    if magica and cid not in (alvo.get("condicaoMagica") or []):
        alvo["condicaoMagica"] = [*(alvo.get("condicaoMagica") or []), cid]
    atuais = ativas(alvo)
    if cid not in atuais:
        atuais.append(cid)
    alvo["condicoes"] = atuais
    if rodadas:
        timers = dict(alvo.get("condicaoRodadas") or {})
        timers[cid] = max(int(rodadas), int(timers.get(cid) or 0))
        alvo["condicaoRodadas"] = timers
    if salvar and cd and salvar in ATTR_NAMES:
        saves = dict(alvo.get("condicaoSalvar") or {})
        saves[cid] = {"atributo": salvar, "cd": int(cd)}
        alvo["condicaoSalvar"] = saves
    if fonte:
        fontes = dict(alvo.get("condicaoFonte") or {})
        fontes[cid] = str(fonte)
        alvo["condicaoFonte"] = fontes
    for apagada in CONDICOES[cid].get("apaga") or ():
        remover(alvo, apagada)  # Iluminado: quem brilha não fica invisível nem escondido
    return True


def _imune(alvo: dict, cid: str) -> bool:
    """Item que dá imunidade à condição (SRD 5.2.1, Etapa 1, Parte 2), ou a ficha da criatura (Etapa 3:
    `imunesCondicao`, as imunidades a condição do SRD)."""
    from app.engine.effects import imune_a_condicao

    # Lote M2: quem está Iluminado não fica Invisível nem Escondido; Coragem Acesa não deixa ficar Amedrontado.
    apagada = any(cid in (CONDICOES.get(c, {}).get("apaga") or ()) for c in ativas(alvo))
    corajoso = cid == "amedrontado" and isinstance(alvo.get("coragem"), dict)
    return cid in (alvo.get("imunesCondicao") or ()) or imune_a_condicao(alvo, cid) or apagada or corajoso


def remover(alvo: dict, cid: str) -> None:
    alvo["condicoes"] = [c for c in ativas(alvo) if c != cid]
    for chave in ("condicaoRodadas", "condicaoSalvar", "condicaoFonte"):
        if cid in (alvo.get(chave) or {}):
            dados = dict(alvo[chave])
            dados.pop(cid, None)
            alvo[chave] = dados
    if cid in (alvo.get("condicaoMagica") or []):
        alvo["condicaoMagica"] = [c for c in alvo["condicaoMagica"] if c != cid]


def magicas(alvo: dict | None) -> list[str]:
    """Condições ativas que vieram de técnica."""
    marcadas = set((alvo or {}).get("condicaoMagica") or [])
    return [cid for cid in ativas(alvo) if cid in marcadas]


def passar_rodada(alvo: dict) -> list[str]:
    """Desconta uma rodada de cada condição com prazo. Devolve as que acabaram."""
    timers = dict(alvo.get("condicaoRodadas") or {})
    acabaram = []
    for cid in ativas(alvo):
        if cid not in timers:
            continue
        timers[cid] = int(timers[cid]) - 1
        if timers[cid] <= 0:
            acabaram.append(cid)
    alvo["condicaoRodadas"] = {k: v for k, v in timers.items() if v > 0}
    for cid in acabaram:
        remover(alvo, cid)
    return acabaram


def tentar_sair(alvo: dict, rng, bonus_de: Callable[[str], tuple[int, bool, bool]], rotulo: str, *, resiste_magia: bool = False) -> list[str]:
    """Salvaguarda para sair de cada condição que a permite. bonus_de(atributo) -> (bônus, vant, desv).

    `resiste_magia` (traço Nulo): vantagem para sair de condição que veio de técnica."""
    from app.engine.rng import roll_d20

    linhas = []
    for cid, regra in list((alvo.get("condicaoSalvar") or {}).items()):
        if not tem(alvo, cid):
            continue
        atributo, cd = regra["atributo"], int(regra["cd"])
        bonus, vant, desv = bonus_de(atributo)
        vant = vant or (resiste_magia and cid in magicas(alvo))
        _dados, usado, _modo = roll_d20(rng, vant, desv)
        total = usado + bonus
        if total >= cd:
            remover(alvo, cid)
            linhas.append(f"{rotulo} sai de {nome(cid)}: resistência de {ATTR_NAMES[atributo]} {usado} + {bonus} = {total} vs CD {cd}.")
        else:
            linhas.append(f"{rotulo} continua {nome(cid).lower()}: {ATTR_NAMES[atributo]} {usado} + {bonus} = {total} vs CD {cd}.")
    return linhas


def consumir_acao(alvo: dict) -> bool:
    """Se o alvo perde a ação, gasta a condição e devolve True."""
    for cid in ativas(alvo):
        if CONDICOES[cid].get("perdeAcao") if cid in CONDICOES else False:
            remover(alvo, cid)
            return True
    return False


def nao_ataca(alvo: dict | None, chave: str) -> bool:
    """Enfeitiçado e afins: o alvo não ataca quem aplicou a condição."""
    fontes = (alvo or {}).get("condicaoFonte") or {}
    return any(CONDICOES.get(cid, {}).get("naoAtacaFonte") and fontes.get(cid) == chave for cid in ativas(alvo))


def quebra_encanto(alvo: dict | None, chave: str) -> bool:
    """Quem enfeitiçou fere o enfeitiçado: o encanto acaba. Devolve True se algo saiu."""
    if not alvo:
        return False
    fontes = alvo.get("condicaoFonte") or {}
    saem = [cid for cid in ativas(alvo) if CONDICOES.get(cid, {}).get("naoAtacaFonte") and fontes.get(cid) == chave]
    for cid in saem:
        remover(alvo, cid)
    return bool(saem)


def ao_atacar(alvo: dict) -> list[str]:
    """Remove o que termina ao atacar (escondido; e a Trégua do Lote M2, que não é condição)."""
    alvo.pop("tregua", None)
    if alvo.pop("sumido", None):
        remover(alvo, "invisivel")  # Sumir de Vista (Lote M3) acaba ao atacar
    saem = [cid for cid in ativas(alvo) if CONDICOES.get(cid, {}).get("terminaAoAtacar")]
    for cid in saem:
        remover(alvo, cid)
    return saem


def sem_movimento(alvo: dict | None) -> str:
    return next((cid for cid in ativas(alvo) if CONDICOES.get(cid, {}).get("semMovimento")), "")


def ca_de(alvo: dict | None) -> int:
    """A CA do inimigo com o que as condições tiram dela (vagaroso, Lote M4)."""
    menos = sum(int(CONDICOES.get(cid, {}).get("caMenos") or 0) for cid in ativas(alvo))
    return int((alvo or {}).get("ca") or 13) - menos


def cura_bloqueada(alvo: dict | None) -> str:
    return next((cid for cid in ativas(alvo) if CONDICOES.get(cid, {}).get("curaBloqueada")), "")


# ---------------------------------------------------------------- efeito nas rolagens

def lados_proprios(alvo: dict | None, kind: str) -> tuple[bool, bool, list[str]]:
    """Vantagem/desvantagem de quem rola, pelas próprias condições. kind: ataque, pericia, atributo, salvaguarda."""
    vant = desv = False
    notas = []
    for cid in ativas(alvo):
        efeito = CONDICOES.get(cid, {})
        lado = efeito.get("ataque") if kind == "ataque" else (efeito.get("testes") if kind in {"pericia", "atributo"} else None)
        if lado == "vantagem":
            vant = True
        elif lado == "desvantagem":
            desv = True
        if lado and efeito.get("nota"):
            notas.append(efeito["nota"])
    return vant, desv, notas


def lados_contra(defensor: dict | None, *, dano: str = "", corpo: bool = True,
                 atacante: dict | None = None, chave_defensor: str = "") -> tuple[bool, bool, list[str]]:
    """Vantagem/desvantagem para quem ataca o defensor (condições do defensor e provocação do atacante)."""
    vant = desv = False
    notas = []
    for cid in ativas(defensor):
        efeito = CONDICOES.get(cid, {})
        lado = efeito.get("atacado") or efeito.get("atacadoCorpo" if corpo else "atacadoLonge")
        if dano and dano in (efeito.get("vantagemContra") or []):
            lado = "vantagem"
        if lado == "vantagem":
            vant = True
            notas.append(f"alvo {nome(cid).lower()}")
        elif lado == "desvantagem":
            desv = True
            notas.append(f"alvo {nome(cid).lower()}")
    if atacante is not None and tem(atacante, "provocado"):
        fonte = (atacante.get("condicaoFonte") or {}).get("provocado", "")
        if fonte and chave_defensor and fonte != chave_defensor:
            desv = True
            notas.append("provocado por outro")
    from app.engine.itens_golpe import lados_do_heroi_defendendo

    item_desv, item_notas = lados_do_heroi_defendendo(defensor or {}, atacante)
    return vant, desv or item_desv, [*notas, *item_notas]


def publicas(alvo: dict | None) -> list[dict]:
    """Para a ficha e a campanha: nome e rodadas restantes."""
    timers = (alvo or {}).get("condicaoRodadas") or {}
    return [{"id": cid, "nome": nome(cid), "rodadas": int(timers.get(cid) or 0),
             "descricao": CONDICOES.get(cid, {}).get("descricao", "")} for cid in ativas(alvo)]
