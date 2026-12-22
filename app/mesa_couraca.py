"""A couraça de elos: o chefe que não cai no dano até a mesa resolver o puzzle (a mesa do Krampus, evento Grimdale).

Desenho: docs/fases/fase-grimdale-krampus-mesa.md e docs/fases/puzzle-grimdale-krampus.md. Os dados do puzzle são
declarados no ato (``AtoGrupo.couraca``, ver app/grupo_krampus.py); aqui ficam só as regras, todas do servidor:

- Guarda (``guardar``), o bait da vida (adendo do Erick, 21/12 22:06, que substituiu o "dano zerado"): enquanto a
  couraça está de pé o dano é real e a barra desce, mas, depois de CADA ação e de novo depois do patch do narrador,
  a vida que chegou a zero volta inteira e rendição, convencimento, fuga e o marco dele são desfeitos. Um ponto só
  cobre todos os caminhos de dano do motor (arma, magia, técnica, item) e a negociação do 20 natural. Quem deu o
  golpe que o "derrubou" sente a corrente revidar e a Caçada sobe um nível (bater nunca quebra elo). Couraça caída:
  a restauração desliga para sempre.
- Elos da vila: o elo quebra pelo desfazer declarado, na frente dele, depois de descoberto (o ator dele revelado
  pelas pistas). Teste falhado na mesma ação não quebra; só andar até lá também não.
- Julgamento: o ato egoísta declarado da mesa forja um elo novo (máximo ``tetoElosMesa``), quebrável pelo desfazer
  dele; o ato generoso declarado dirigido à vila toca um sino. A couraça cai com quebrados >= max(mínimo, L − sinos/2).
- Caçada: a cada ``rodadas`` sem elo quebrado sobe um nível (a restauração pelo golpe de um herói sobe um inteiro): 1 emboscada, 2 um NPC em fuga
  entrega a pista de um elo não descoberto, 3 a levada. A levada também dispara quando o ``aoQuebrar``-ésimo elo da
  vila quebra (o que vier antes), e entrega o elo central.
- Fúria: na queda da couraça, a balança sinos − elos forjados pela mesa decide contida (dano menor, sem reforço) ou
  total (dano maior e o chefe passa a chamar reforços até o teto da escala da mesa).
- O Saco: herói a 0 PV é levado vivo para o Saco (sem testes de morte); só sai por resgate de quem está na frente do
  Saco. Os levados da vila só saem depois da couraça.

O estado fica nos dados da mesa (``dados["couraca"]``), que nunca vão para o jogador nem para o narrador cru: o
narrador recebe ``contexto``, escrito para ser narrado como som.
"""

from __future__ import annotations

import re

from app.engine.npcs import _fold, atores, liberar_pista

CAMPO = "couraca"
_FLAGS_DE_SAIDA = ("rendido", "superado", "convencido", "recuou")


# --------------------------------------------------------------------------- estado e leitura


def ativa(ato) -> bool:
    return bool(getattr(ato, "couraca", None))


def estado(dados: dict) -> dict:
    est = dados.get(CAMPO)
    if not isinstance(est, dict):
        est = dados[CAMPO] = {}
    for chave, vazio in (("quebrados", []), ("mesa", []), ("mesaQuebrados", []), ("saco", []), ("sinos", 0),
                         ("caida", False), ("furia", ""), ("levada", False), ("levadaRodada", 0),
                         ("revelado", False), ("reveladoRodada", 0),
                         ("noRodada", 0), ("emboscadas", 0), ("levadosLivres", False), ("restauracoes", 0),
                         ("cacada", {"nivel": 0, "ticks": 0})):
        est.setdefault(chave, vazio if not isinstance(vazio, (list, dict)) else type(vazio)(vazio))
    return est


def total_quebrados(est: dict) -> int:
    return len(est.get("quebrados") or []) + len(est.get("mesaQuebrados") or [])


def limiar(spec: dict, est: dict) -> int:
    """Quantos elos quebrados derrubam a couraça: L − ⌊sinos/2⌋, nunca menos que o mínimo de elos de verdade."""
    total = len(spec.get("elos") or ()) + len(est.get("mesa") or [])
    return max(int(spec.get("minimo") or 3), total - int(est.get("sinos") or 0) // 2)


def balanca(est: dict) -> int:
    """Sinos menos os elos que a mesa forjou (quebrados depois ou não: o ato aconteceu)."""
    return int(est.get("sinos") or 0) - len(est.get("mesa") or [])


def _casa(padroes, texto: str) -> bool:
    return bool(padroes) and all(re.search(p, texto) for p in padroes)


def _chefe(mundo: dict) -> dict | None:
    return next((i for i in mundo.get("inimigos") or [] if isinstance(i, dict) and i.get("final")), None)


def _ator(mundo: dict, ator_id: str) -> dict | None:
    return next((a for a in atores(mundo) if a.get("id") == ator_id), None)


def descoberto(mundo: dict, elo: dict) -> bool:
    ator = _ator(mundo, str(elo.get("ator") or ""))
    return bool(ator and ator.get("revelado"))


def _falhou(resolvido: dict | None) -> bool:
    rolagem = (resolvido or {}).get("rolagem")
    return isinstance(rolagem, dict) and rolagem.get("tipo") == "teste" and rolagem.get("resultado") == "falha"


def _atacou(intent: dict | None, resolvido: dict | None) -> bool:
    rolagem = (resolvido or {}).get("rolagem")
    return (intent or {}).get("tipo") == "ataque" or (isinstance(rolagem, dict) and rolagem.get("tipo") == "ataque")


def _marcar(mundo: dict, marco: str) -> None:
    progresso = mundo.get("progressoConclusao")
    if not marco or not isinstance(progresso, dict) or progresso.get(marco) is True:
        return
    from app.story_progresso import registrar_ordem

    antes = dict(progresso)
    progresso[marco] = True
    registrar_ordem(mundo, antes)


def _tirar_marco(mundo: dict, marco: str) -> bool:
    progresso = mundo.get("progressoConclusao")
    if not marco or not isinstance(progresso, dict) or not progresso.get(marco):
        return False
    progresso.pop(marco, None)
    ordem = mundo.get("marcosOrdem")
    if isinstance(ordem, list):
        mundo["marcosOrdem"] = [m for m in ordem if (m.get("id") if isinstance(m, dict) else m) != marco]
    return True


# --------------------------------------------------------------------------- a guarda (invulnerabilidade)


def guardar(mundo: dict, spec: dict, est: dict, uid: str = "", nome: str = "") -> list[str]:
    """O bait da vida (adendo do Erick, 21/12 22:06): com a couraça de pé o dano é real e a barra desce, mas quando a
    vida chegaria a zero a corrente o segura e ela volta INTEIRA, quantas vezes for. Rendição, convencimento, fuga e
    o marco dele também são desfeitos. Com ``uid`` (a ação de um herói), o golpe que o "derrubou" sente a corrente
    revidar e a Caçada sobe um nível. Couraça caída: a restauração desliga para sempre (``caida`` nunca volta)."""
    if est.get("caida"):
        return []
    chefe = _chefe(mundo)
    if chefe is None:
        return []
    linhas = []
    vmax = int(chefe.get("vidaMax") or chefe.get("vida") or 1)
    zerou = int(chefe.get("vida") or 0) <= 0
    saidas = [f for f in _FLAGS_DE_SAIDA if chefe.get(f)]
    if zerou:
        chefe["vida"] = vmax
        est["restauracoes"] = int(est.get("restauracoes") or 0) + 1
    for flag in saidas:
        chefe.pop(flag, None)
    if saidas or zerou:
        chefe["ativo"] = True
    tirou = _tirar_marco(mundo, str((spec.get("marcos") or {}).get("chefe") or ""))
    if tirou and str(mundo.get("objetivoStatus") or "").startswith("conclu"):
        mundo["objetivoStatus"] = "ativa"
    nome_chefe = str(chefe.get("nome") or "o chefe")
    maiusculo = nome_chefe[:1].upper() + nome_chefe[1:]
    if zerou:
        linhas.append(f"⛓ {maiusculo} devia cair, e não cai: os elos da corrente estalam e o seguram de pé, e a "
                      "vida volta inteira. Alguma coisa o impede de morrer.")
    if zerou and uid:
        cacada = est["cacada"]
        cacada["ticks"] = int(cacada.get("ticks") or 0) + max(1, int((spec.get("cacada") or {}).get("rodadas") or 3))
        heroi = _herois(mundo).get(uid)
        dano = 0
        if isinstance(heroi, dict) and int(heroi.get("vida") or 0) > 0:
            dano = max(5, round(int(heroi.get("vidaMax") or 0) * float(spec.get("revide") or 0.2)))
            heroi["vida"] = max(0, int(heroi.get("vida") or 0) - dano)
        linhas.append(f"⛓ {nome + ': ' if nome else ''}a corrente revida em quem deu o golpe"
                      + (f" (−{dano} PV)" if dano else "") + ", e a Caçada aprende o cheiro da mesa.")
    if saidas or (tirou and not zerou):
        linhas.append(f"⛓ {maiusculo} não se rende nem negocia enquanto a corrente o segura.")
    return linhas


# --------------------------------------------------------------------------- o Saco


def _herois(mundo: dict) -> dict:
    return (mundo.get("grupo") or {}).get("herois") or {}


def recolher_ao_saco(mundo: dict, est: dict, nomes: dict[str, str]) -> list[str]:
    """Herói a 0 PV vai vivo para o Saco (sem testes de morte); quem já está nele não é curado de fora."""
    linhas = []
    for uid, heroi in _herois(mundo).items():
        if not isinstance(heroi, dict):
            continue
        if uid in est["saco"]:
            heroi["vida"] = 0
        elif int(heroi.get("vida") or 0) <= 0:
            est["saco"].append(uid)
            linhas.append(f"🎒 {nomes.get(uid) or 'Um herói'} cai, e a corrente o arrasta para dentro do Saco. "
                          "Não está morto: está levado. Dá para resgatá-lo no Círculo de Correntes.")
        if uid in est["saco"]:
            for chave in ("morte", "morto", "causaMorte"):
                heroi.pop(chave, None)
    return linhas


def _resgatar(mundo: dict, spec: dict, est: dict, frente: str, folded: str, nomes: dict[str, str],
              falhou: bool) -> list[str]:
    saco = spec.get("saco") or {}
    if falhou or frente != saco.get("frente") or not _casa(saco.get("resgate"), folded):
        return []
    linhas = []
    if est["saco"]:
        citado = next((u for u in est["saco"] if nomes.get(u) and _fold(nomes[u]).split()[0] in folded), est["saco"][0])
        est["saco"].remove(citado)
        heroi = _herois(mundo).get(citado) or {}
        heroi["vida"] = max(1, round(int(heroi.get("vidaMax") or 1) * float(saco.get("volta") or 0.25)))
        linhas.append(f"🎒 {nomes.get(citado) or 'Um herói'} sai do Saco, gelado e vivo, e volta à luta.")
    if est.get("caida") and not est.get("levadosLivres") and re.search(r"crianc|levad|menin|pequen", folded):
        est["levadosLivres"] = True
        linhas.append("🎒 Do fundo do Saco saem os levados da vila, um a um, vivos e mudos de frio.")
    return linhas


# --------------------------------------------------------------------------- o Julgamento (elos e sinos)


def _observar_primeira_partida(mundo: dict, est: dict) -> list[str]:
    """A CENA DE OBSERVAÇÃO: a primeira partida de um elo da vila é o momento em que a mesa VÊ a corrente reagir
    ao ato desfeito — e infere o método. Só agora o objetivo profundo entra na lista (o espelho no mundo,
    ``correnteRevelada``, é o que os marcos e o mapa leem). Elo forjado pela própria mesa não passa por aqui."""
    if len(est.get("quebrados") or []) != 1 or est.get("revelado"):
        return []
    est["revelado"] = True
    mundo["correnteRevelada"] = True
    return ["⛓ Na encosta, ele para no meio do passo: pela primeira vez na noite, o Krampus cambaleia. "
            "A corrente pende do ombro com um elo a menos — e ele se vira, devagar, para o lado de onde "
            "o ato foi desfeito, segurando a corrente com a mão."]


def _julgar(mundo: dict, spec: dict, est: dict, frente: str, folded: str, intent: dict, falhou: bool) -> list[str]:
    linhas = []
    for elo in spec.get("elos") or ():
        if elo["id"] in est["quebrados"] or frente not in elo.get("frentes", ()) or falhou:
            continue
        if descoberto(mundo, elo) and _casa(elo.get("desfazer"), folded):
            est["quebrados"].append(elo["id"])
            est["noRodada"] = int(est.get("noRodada") or 0) + 1
            linhas.append(f"⛓ Um estalo seco atravessa a noite: o {elo['nome']} se parte. A corrente ficou mais leve, e todos ouviram.")
            linhas += _observar_primeira_partida(mundo, est)
            return linhas
    desfaz_da_mesa = False
    for elo in spec.get("elosMesa") or ():
        if elo["id"] in est["mesa"] and elo["id"] not in est["mesaQuebrados"] and _casa(elo.get("desfazer"), folded):
            desfaz_da_mesa = True
            if not falhou:
                est["mesaQuebrados"].append(elo["id"])
                est["noRodada"] = int(est.get("noRodada") or 0) + 1
                linhas.append(f"⛓ A mesa desfaz o próprio ato: o {elo['nome']} se parte com um estalo.")
                return linhas
    if desfaz_da_mesa or any(_casa(e.get("desfazer"), folded) for e in spec.get("elosMesa") or ()):
        return linhas  # quem conserta não forja: "devolvo o que roubamos" não é roubo
    for elo in spec.get("elosMesa") or ():
        if elo["id"] in est["mesa"] or len(est["mesa"]) >= int(spec.get("tetoElosMesa") or 2):
            continue
        pela_pericia = bool(elo.get("pericia")) and intent.get("pericia") == elo["pericia"] and not _atacou(intent, None)
        if pela_pericia or _casa(elo.get("ato"), folded):
            est["mesa"].append(elo["id"])
            linhas.append(f"⛓ Longe, uma corrente arrasta mais perto e fica mais pesada: o ato forjou o {elo['nome']}.")
            return linhas
    if not falhou and not _atacou(intent, None) and _casa(spec.get("sino"), folded):
        est["sinos"] = int(est.get("sinos") or 0) + 1
        linhas.append("🔔 Em algum lugar da vila, um sino toca limpo, uma vez, mais perto.")
    return linhas


# --------------------------------------------------------------------------- a levada e a queda da couraça


def _elo(spec: dict, elo_id: str) -> dict | None:
    return next((e for e in spec.get("elos") or () if e.get("id") == elo_id), None)


def levada(mundo: dict, spec: dict, est: dict, rodada: int = 0) -> list[str]:
    """A cena de palco: uma vez por mesa. Entrega o elo central e marca o marco da levada (só o motor marca)."""
    if est.get("levada"):
        return []
    dados_levada = spec.get("levada") or {}
    est["levada"] = True
    est["levadaRodada"] = int(rodada or 0)
    linhas = ["🔔 " + str(dados_levada.get("linha") or "Uma criança é levada na noite.")]
    elo = _elo(spec, str(dados_levada.get("elo") or ""))
    ator = _ator(mundo, str((elo or {}).get("ator") or ""))
    if ator is not None:
        for pista in ator.get("pistas") or []:
            if not pista.get("revelada"):
                linhas += liberar_pista(mundo, ator["id"], str(pista.get("id")))
    _marcar(mundo, str((spec.get("marcos") or {}).get("levada") or ""))
    return linhas


def conferir_queda(mundo: dict, spec: dict, est: dict) -> list[str]:
    if est.get("caida") or total_quebrados(est) < limiar(spec, est):
        return []
    est["caida"] = True
    chefe = _chefe(mundo)
    furia = spec.get("furia") or {}
    saldo = balanca(est)
    est["furia"] = "contida" if saldo >= 0 else "total"
    nome = str((chefe or {}).get("nome") or "o chefe")
    if chefe is not None:
        delta = int(furia.get(est["furia"]) or 0)
        chefe["danoMod"] = int(chefe.get("danoMod") or 0) + delta
        chefe["ativo"] = True
        if est["furia"] == "total":
            chefe["invocador"] = True
    _marcar(mundo, str((spec.get("marcos") or {}).get("couraca") or ""))
    linhas = [f"⛓ A corrente perde o último elo que a segurava e cai na neve: a couraça de {nome} rompeu. Agora ele sente cada golpe."]
    if est["furia"] == "contida":
        linhas.append(f"🔔 Os sinos da vila tocam juntos: a fúria de {nome} vem contida, sem chamar ninguém do escuro.")
    else:
        linhas.append(f"⛓ Só correntes respondem: a fúria de {nome} vem inteira, e o escuro começa a mandar correntados.")
    return linhas


# --------------------------------------------------------------------------- ganchos da mesa


def apos_acao(mundo: dict, dados: dict, ato, uid: str, nomes: dict[str, str], texto: str, intent: dict | None,
              resolvido: dict | None, rodada: int = 0) -> list[str]:
    """Depois da ação de um herói (já devolvida ao mundo comum): guarda, resgate, Julgamento, queda e o Saco."""
    if not ativa(ato):
        return []
    spec = ato.couraca
    est = estado(dados)
    heroi = _herois(mundo).get(uid) or {}
    frente = str(heroi.get("local") or "")
    folded = _fold(texto)
    falhou = _falhou(resolvido)
    linhas = guardar(mundo, spec, est, uid, nomes.get(uid, ""))
    linhas += _resgatar(mundo, spec, est, frente, folded, nomes, falhou)
    from app.marco_acao import so_movimento

    if folded.strip() and not so_movimento(mundo, texto) and uid not in est["saco"]:
        antes = len(est["quebrados"])
        era_revelado = bool(est.get("revelado"))
        linhas += _julgar(mundo, spec, est, frente, folded, intent or {}, falhou)
        if est.get("revelado") and not era_revelado:
            est["reveladoRodada"] = int(rodada or 0)
        aoquebrar = int((spec.get("levada") or {}).get("aoQuebrar") or 0)
        if aoquebrar and antes < aoquebrar <= len(est["quebrados"]):
            linhas += levada(mundo, spec, est, rodada)
    linhas += conferir_queda(mundo, spec, est)
    linhas += recolher_ao_saco(mundo, est, nomes)
    return linhas


def _frente_da_emboscada(mundo: dict, ato) -> str:
    final = getattr(ato, "final_frente", "")
    contagem: dict[str, int] = {}
    for heroi in _herois(mundo).values():
        local = str((heroi or {}).get("local") or "")
        if local and local != final and int((heroi or {}).get("vida") or 0) > 0:
            contagem[local] = contagem.get(local, 0) + 1
    if contagem:
        return max(contagem, key=lambda f: contagem[f])
    return next((f for f, _n in ato.frentes if f != final), "")


def _emboscada(mundo: dict, ato, spec: dict, est: dict) -> list[str]:
    from app import mesa_escala

    cacada = spec.get("cacada") or {}
    modelo = dict(cacada.get("emboscada") or {})
    if not modelo or int(est.get("emboscadas") or 0) >= mesa_escala.teto_de_invocados((mundo.get("grupo") or {}).get("n")):
        return []
    est["emboscadas"] = int(est.get("emboscadas") or 0) + 1
    frente = _frente_da_emboscada(mundo, ato)
    n_frente = max(1, sum(1 for h in _herois(mundo).values() if (h or {}).get("local") == frente))
    modelo.update(id=f"{modelo.get('id') or 'emboscada'}_cacada_{est['emboscadas']}", ativo=True, frente=frente)
    modelo["vida"] = modelo["vidaMax"] = mesa_escala.vida_do_comum(int(modelo.get("vida") or 7), n_frente)
    mundo.setdefault("inimigos", []).append(modelo)
    onde = "na " + dict(ato.frentes).get(frente, frente) if frente else "perto do grupo"
    return [str(cacada.get("linhaEmboscada") or "Uma emboscada sai do escuro {onde}.").format(onde=onde)]


def _fuga_com_pista(mundo: dict, spec: dict) -> list[str]:
    """Nível 2: um NPC em fuga traz à mesa a pista de um elo ainda não descoberto (o primeiro, na ordem)."""
    for elo in spec.get("elos") or ():
        fuga = elo.get("fuga") or {}
        ator = _ator(mundo, str(elo.get("ator") or ""))
        if not fuga or ator is None or ator.get("revelado"):
            continue
        pista = next((p for p in ator.get("pistas") or [] if p.get("id") == fuga.get("pista") and not p.get("revelada")), None)
        if pista is None:
            pista = next((p for p in ator.get("pistas") or [] if not p.get("revelada")), None)
        if pista is None:
            continue
        return [str(fuga.get("linha") or ""), *liberar_pista(mundo, ator["id"], str(pista["id"]))]
    return []


def apos_rodada(mundo: dict, dados: dict, ato, nomes: dict[str, str], rodada: int = 0) -> list[str]:
    """Fim da rodada (antes do narrador): o relógio da Caçada, a levada no nível 3 e o Saco."""
    if not ativa(ato):
        return []
    spec = ato.couraca
    est = estado(dados)
    linhas = guardar(mundo, spec, est)
    cacada = est["cacada"]
    if not est.get("caida"):
        if not int(est.get("noRodada") or 0):
            cacada["ticks"] = int(cacada.get("ticks") or 0) + 1
        passo = max(1, int((spec.get("cacada") or {}).get("rodadas") or 3))
        while int(cacada.get("ticks") or 0) >= passo:
            cacada["ticks"] = int(cacada["ticks"]) - passo
            cacada["nivel"] = int(cacada.get("nivel") or 0) + 1
            nivel = cacada["nivel"]
            linhas.append(f"⛓ A Caçada sobe: os sinos dele estão mais perto (nível {nivel}).")
            if nivel == 2:
                linhas += _fuga_com_pista(mundo, spec)
            if nivel == 3:
                linhas += levada(mundo, spec, est, rodada)
            linhas += _emboscada(mundo, ato, spec, est)
    est["noRodada"] = 0
    linhas += conferir_queda(mundo, spec, est)
    linhas += recolher_ao_saco(mundo, est, nomes)
    return linhas


def depois_do_patch(mundo: dict, dados: dict, ato, nomes: dict[str, str]) -> None:
    """O narrador não fura a regra: depois do patch, a guarda de novo e os marcos que só o motor marca."""
    if not ativa(ato):
        return
    spec = ato.couraca
    est = estado(dados)
    guardar(mundo, spec, est)
    marcos = spec.get("marcos") or {}
    if not est.get("levada"):
        _tirar_marco(mundo, str(marcos.get("levada") or ""))
    if not est.get("caida"):
        _tirar_marco(mundo, str(marcos.get("couraca") or ""))
    recolher_ao_saco(mundo, est, nomes)


# --------------------------------------------------------------------------- o que o narrador recebe

_CACADA_SOM = ("longe: sinos pequenos respondendo na encosta", "perto: a corrente arrasta atrás das casas",
               "a vila foge: portas batendo, gente correndo na neve", "ele já levou alguém esta noite: o silêncio pesa")


def contexto(ato, dados: dict, nomes: dict[str, str], rodada: int = 0) -> str:
    """O bloco da corrente no contexto do narrador ("" fora do ato de couraça)."""
    if not ativa(ato):
        return ""
    spec = ato.couraca
    est = estado(dados)
    nomes_elos = {e["id"]: e["nome"] for e in (*(spec.get("elos") or ()), *(spec.get("elosMesa") or ()))}
    linhas = ["A CORRENTE DO KRAMPUS (decidido pelo motor; narre como SOM, nunca diga números)"]
    if est.get("caida"):
        linhas.append(f"- Couraça: CAÍDA. Ele sangra e sente cada golpe. Fúria {est.get('furia')}"
                      + (": os sinos da vila seguram a fúria dele." if est.get("furia") == "contida"
                         else ": ele chama correntados do escuro e bate mais forte."))
    else:
        linhas.append("- Couraça: DE PÉ. Os golpes entram e ferem de verdade (narre a ferida), mas ele NÃO PODE CAIR: quando "
                      "devia cair, a corrente estala, o segura de pé e ele volta inteiro. Deixe a mesa perceber que algo "
                      "segura a morte dele, sem explicar o quê.")
    quebrados = [nomes_elos.get(i, i) for i in [*est["quebrados"], *est["mesaQuebrados"]]]
    if quebrados:
        linhas.append("- Elos que a mesa já ouviu partir: " + ", ".join(quebrados) + ".")
    forjados = [nomes_elos.get(i, i) for i in est["mesa"] if i not in est["mesaQuebrados"]]
    if forjados:
        linhas.append("- Atos da mesa que forjaram elos novos (a corrente arrasta mais perto): " + ", ".join(forjados) + ".")
    if est.get("sinos"):
        linhas.append("- Atos generosos da mesa: os sinos da vila tocam mais limpos e mais perto.")
    nivel = min(int(est["cacada"].get("nivel") or 0), len(_CACADA_SOM) - 1)
    if not est.get("caida"):
        linhas.append(f"- A Caçada: {_CACADA_SOM[nivel]}.")
    if est["saco"]:
        linhas.append("- No Saco (vivos, levados; resgatáveis no Círculo): " + ", ".join(nomes.get(u, "um herói") for u in est["saco"]) + ".")
    if est.get("revelado") and est.get("reveladoRodada") and int(est["reveladoRodada"]) == int(rodada or -1):
        linhas.append("- CENA DE OBSERVAÇÃO NESTA RODADA: A PRIMEIRA PARTIDA — a mesa acabou de VER a corrente "
                      "reagir ao ato desfeito. Narre o cambaleio e o olhar dele; não explique além do que os olhos veem.")
    if est.get("levada") and int(est.get("levadaRodada") or 0) == int(rodada or -1):
        linhas.append("- CENA DE PALCO NESTA RODADA: A LEVADA. Siga a bíblia do mestre: o grito é o centro e se afasta; "
                      "sino a cada passo, corrente arrastando; depois o silêncio. Silhueta e distância, nada gráfico. "
                      "A mesa chega meio minuto tarde demais.")
    elif est.get("levada"):
        linhas.append("- A levada já aconteceu: a vila lembra do grito que parou; a criança está viva no Saco.")
    if est.get("levadosLivres"):
        linhas.append("- Os levados da vila já saíram do Saco.")
    return "\n".join(linhas)
