"""Fase 2, itens 17 e 18: a escolha consequente da missão solo.

A escolha (app/escolhas_dados.py) abre no primeiro turno depois da abertura e fica aberta até o jogador escolher
ou o clímax começar. O motor reconhece a escolha no texto do jogador, aplica o efeito, grava no Diário
(``escolhasFeitas`` e o registro de eventos) e guarda o eco para a tela de recompensas. Quem julga é o servidor:
o narrador só conta a cena da escolha que o motor já registrou.
"""

from __future__ import annotations

from app.frases import runas as rotulo_runas
import re
import unicodedata

from app.escolhas_dados import ESCOLHAS

RUNAS_MAX = 15


def _fold(texto: str) -> str:
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", str(texto or "")) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", sem_acento.lower()).strip()


def da_missao(world: dict | None) -> dict | None:
    """A escolha da missão do mundo, ou None (Prova e duelo nunca têm; os demais, só os registrados em ESCOLHAS —
    entre as rotinas, a rota da escolta)."""
    if not isinstance(world, dict) or isinstance(world.get("prova"), dict) or world.get("pvp"):
        return None
    return ESCOLHAS.get(str(world.get("roteiroId") or ""))


def feita(world: dict) -> dict | None:
    """A escolha consequente já registrada nesta missão, ou None."""
    return next((e for e in world.get("escolhasFeitas") or [] if isinstance(e, dict) and e.get("tipo") == "consequente"),
                None)


def _em_combate(world: dict) -> bool:
    return any(isinstance(e, dict) and e.get("ativo") and int(e.get("vida") or 0) > 0 for e in world.get("inimigos") or [])


def _marco_da_vez(world: dict, escolha: dict) -> bool:
    """Escolha presa a um marco (crédito "escolha_resolvida" no molde): ela só abre quando esse marco é o passo da
    vez, com os marcos anteriores do roteiro já valendo. Sem isso, a travessia do campo de neve da Longa Geada era
    oferecida na abertura, e a rota da encosta feria o chefe antes da hora (relato do Bambu, 23/12)."""
    marco = escolha.get("marco")
    if not marco:
        return True
    from app.story_progresso import mission_markers

    progresso = world.get("progressoConclusao") or {}
    for m in mission_markers(world):
        if m["id"] == marco:
            return not progresso.get(marco)
        if not progresso.get(m["id"]):
            return False
    return False


def _cumprir_marco(world: dict, escolha: dict) -> None:
    """Fazer a escolha presa a um marco cumpre o marco (o crédito "escolha_resolvida" que o importador promete)."""
    marco = escolha.get("marco")
    progresso = world.get("progressoConclusao")
    if not marco or not isinstance(progresso, dict) or progresso.get(marco):
        return
    from app.story_progresso import registrar_ordem

    antes = dict(progresso)
    progresso[marco] = True
    registrar_ordem(world, antes)
    for item in world.get("marcosOrdem") or []:
        if item.get("id") == marco and item.get("estado") != "pulado":
            item["como"] = "escolha feita"


def disponivel(world: dict | None) -> dict | None:
    """A escolha que o MOTOR tem em aberto (pergunta e opções), ou None. É a que o narrador recebe para apresentar na
    cena e a que reconhece o texto livre do jogador; a tela só a mostra depois da cena (``aberta``)."""
    escolha = da_missao(world)
    if escolha is None or feita(world) or _em_combate(world) or world.get("objetivoStatus") in {"concluida", "falhou"}:
        return None
    if not _marco_da_vez(world, escolha):
        return None
    return {"pergunta": escolha["pergunta"],
            "opcoes": [{"id": o["id"], "rotulo": o["rotulo"], "texto": o["texto"]} for o in escolha["opcoes"]]}


def pessoas(world: dict | None) -> tuple[str, ...]:
    """Quem a escolha da missão nomeia (campo ``pessoas`` de app/escolhas_dados.py): entra no registro de quem a
    narração apresentou (app/engine/apresentacao.py) para a tela saber quando pode mostrar os chips."""
    escolha = da_missao(world)
    return tuple(str(p) for p in (escolha or {}).get("pessoas") or () if p)


def _nome_de_painel(nome: str) -> str:
    """"o sineiro velho" → "Sineiro velho": a descrição vira nome de lista; nome próprio fica como está."""
    nome = re.sub(r"^(?:o|a|os|as)\s+", "", str(nome).strip())
    return nome[:1].upper() + nome[1:]


def quem_encontra(escolha: dict | None) -> list[str]:
    """Quem a escolha põe em cena, como a lista de NPCs mostra: os nomeados (``pessoas``) e quem aparece sem nome
    próprio (``encontro``, ex. "Guarda do cais")."""
    nomes = [*((escolha or {}).get("pessoas") or ()), *((escolha or {}).get("encontro") or ())]
    return list(dict.fromkeys(_nome_de_painel(n) for n in nomes if n))


def conhecer(world: dict, escolha: dict, opcao: dict) -> None:
    """Cartão 394 (prova do Erick, 31/12): feita a escolha, quem ela pôs em cena entra na lista de NPCs, nas duas
    saídas, com o fato do Diário como nota. O guarda do cais socorrido não tem nome, não fala e não é ator: nenhum
    outro caminho o punha no painel. Vale para o solo (``_gravar``) e para a mesa (app/grupo_votos.aplicar).
    A escolha só abre depois que a cena apresentou quem ela nomeia (``revelada``), então essas pessoas já contam
    como apresentadas."""
    from app.engine.apresentacao import CHAVE as APRESENTADOS
    from app.engine.identidade import mesma_entrada
    from app.engine.objetos import cena_atual, local_do_npc

    lista = list(world.get("npcs") or [])
    apresentados = list(world.get(APRESENTADOS) or [])
    local = local_do_npc({"local": cena_atual(world)}, world)
    for nome in quem_encontra(escolha):
        novo = {"nome": nome, "presente": True, "notas": opcao["diario"], **({"local": local} if local else {})}
        igual = next((n for n in lista if isinstance(n, dict) and n.get("nome") and mesma_entrada(world, n, novo)), None)
        if igual is None:
            lista.append(novo)
        elif not igual.get("notas"):
            igual["notas"] = opcao["diario"]
        nome_listado = (igual or novo)["nome"]
        apresentados += [n for n in (nome, nome_listado) if n not in apresentados]
    world["npcs"] = lista
    world[APRESENTADOS] = apresentados


def _texto_da_escolha(escolha: dict) -> str:
    return "\n".join([escolha["pergunta"], *[t for o in escolha["opcoes"] for t in (o["rotulo"], o["texto"])]])


def revelada(world: dict, escolha: dict | None = None) -> bool:
    """A cena já apresentou todo mundo que a escolha nomeia? Anti-spoiler (cartão 159, Sol na auditoria 141): o
    "Proteger Tico / Contar a Odete" do livro-caixa virava chip antes de a narração apresentar Tico e Odete. A régua é
    a do "Falar com" (app/engine/apresentacao.py): nem os nomes declarados, nem um NPC da missão que o texto cite,
    antes de a narração os mostrar. Escrever a escolha à mão segue valendo."""
    from app.engine.apresentacao import apresentado, cita_desconhecido

    escolha = escolha or disponivel(world)
    if escolha is None:
        return False
    if not all(apresentado(world, nome) for nome in pessoas(world)):
        return False
    return not cita_desconhecido(world, _texto_da_escolha(escolha))


def aberta(world: dict | None) -> dict | None:
    """A escolha em aberto para a TELA (chips, voto da mesa): a do motor, só depois que a cena apresentou quem ela
    nomeia (``revelada``). Antes disso, None: a tela não oferece o que a narração ainda não mostrou (antes da
    abertura, por exemplo). A linha "⚖️ Escolha:" do motor conta como cena: lida, ela apresenta quem a pergunta nomeia."""
    escolha = disponivel(world)
    if escolha is None or not revelada(world, escolha):
        return None
    return escolha


def reconhecer(escolha: dict, texto: str) -> dict | None:
    """A opção que o texto escolhe. Pergunta, ou texto que cita as duas saídas, não escolhe nenhuma. A saída negada
    ("sem fechar a bica", "não vou poupar a horta") não é escolhida."""
    from app.engine.acao_comum import afirma

    dobrado = _fold(texto)
    if not dobrado or dobrado.endswith("?"):
        return None
    # Cartão 406: a palavra negada não escolhe ("examino a bica sem fechar a bica" não fecha a bica).
    achadas = [o for o in escolha["opcoes"]
               if any(afirma(r"(?<!\w)" + re.escape(p), dobrado) for p in o["palavras"])]
    return achadas[0] if len(achadas) == 1 else None


def _aplicar_efeito(world: dict, efeito: dict) -> list[str]:
    linhas = []
    custo = int(efeito.get("vida") or 0)
    if custo:
        world["vida"] = max(1, int(world.get("vida") or 0) - custo)
        linhas.append(f"−{custo} PV pela escolha (Vida {world['vida']}/{world.get('vidaMax')}).")
    pista = efeito.get("pista")
    if pista and pista not in (world.get("pistas") or []):
        world["pistas"] = [*(world.get("pistas") or []), pista]
        linhas.append(f"🔎 Pista: {pista}")
    ator_pista = efeito.get("pistaDoAtor")
    if ator_pista:
        # A pista de um NPC da missão, com o peso dela (app/engine/npcs.py): conta para o marco dele.
        from app.engine.npcs import liberar_pista

        linhas += liberar_pista(world, *ator_pista)
    fracao = float(efeito.get("chefe") or 0)
    chefe = next((e for e in world.get("inimigos") or [] if isinstance(e, dict) and e.get("final")), None)
    if fracao > 0 and chefe and int(chefe.get("vida") or 0) > 0:
        perda = max(1, int(int(chefe.get("vidaMax") or chefe.get("vida") or 0) * fracao))
        chefe["vida"] = max(1, int(chefe["vida"]) - perda)
        # O atalho reduz a força inicial. PV abaixo do máximo indicam combate em saves antigos.
        if efeito.get("reduzirVidaMax"):
            chefe["vidaMax"] = max(1, int(chefe["vidaMax"]) - perda)
        # Cartão 131: a linha sai antes do encontro; o nome do chefe, não (como na fração negativa, abaixo).
        linhas.append(f"O que espera no fim do caminho vai chegar à luta com {perda} PV a menos.")
    elif fracao < 0 and chefe and int(chefe.get("vida") or 0) > 0:
        # Fração negativa: o chefe chega MAIS forte (a rota que custa caminho). Ele segue inteiro (vida = vidaMax,
        # os dois sobem) e a linha não diz o nome: o herói ainda não sabe quem espera no fim da trilha.
        ganho = max(1, int(int(chefe.get("vidaMax") or chefe.get("vida") or 0) * -fracao))
        chefe["vidaMax"] = int(chefe.get("vidaMax") or chefe["vida"]) + ganho
        chefe["vida"] = int(chefe["vida"]) + ganho
        linhas.append(f"O que espera no fim da trilha teve tempo de se fortalecer: vai chegar à luta com {ganho} PV a mais.")
    runas = min(RUNAS_MAX, int(efeito.get("runas") or 0))
    if runas:
        world["runasDaEscolha"] = runas
        linhas.append(f"+{rotulo_runas(runas)} na conclusão, por esta escolha.")
    return linhas


# Cartão 142: quem lê o terreno ou ouve os moradores "antes de escolher a rota" ainda não escolheu (o passo da Escolta
# convida a isso); vencer esse teste não pode gravar a padrão e cobrar o preço dela. A escolha segue aberta.
_SO_SE_INFORMA = re.compile(
    r"\b(?:lei[oa]|ler|lemos|observ|olh[oa]|examin|estud|analis|avali|investig|pergunt|ouc[oa]|ouv|escut|"
    r"consult|compar|verific|sond|antes de (?:escolher|decidir))")


def _padrao_do_marco(world: dict, escolha: dict, texto: str, resolvido: dict | None) -> dict | None:
    """A opção padrão da escolha presa a um marco, quando o jogador vence um teste mirando esse marco sem dizer a
    saída ("convenço o carregador: rota escolhida"). O marco só se cumpre pela escolha (app/engine/npcs.py,
    marco_bloqueado); sem isto, quem nunca escreve o gatilho de uma saída fica preso no passo para sempre, e a
    rotina da escolta não concluía pela API (CI do PR #517). A escolha já precisa ter sido oferecida antes."""
    padrao, marco = escolha.get("padrao"), escolha.get("marco")
    if not padrao or not marco or "escolhaOferecida" not in world or not resolvido or _SO_SE_INFORMA.search(_fold(texto)):
        return None
    from app.marco_acao import avanca
    from app.story_progresso import progresso_do_turno

    progresso = progresso_do_turno(resolvido)
    if not progresso.get("testes") or not avanca(world, marco, texto, progresso):
        return None
    return next((o for o in escolha["opcoes"] if o["id"] == padrao), None)


def _gravar(world: dict, escolha: dict, opcao: dict, *, padrao: bool = False) -> list[str]:
    registro = {"tipo": "consequente", "id": opcao["id"], "rotulo": opcao["rotulo"], "texto": opcao["diario"],
                "eco": opcao["eco"], "turno": int(world.get("turnosNaMissao") or 0)}
    if padrao:
        registro["padrao"] = True  # o motor escolheu a saída padrão: o jogador avançou sem dizer qual
    world["escolhasFeitas"] = [*(world.get("escolhasFeitas") or []), registro]
    world["eventos"] = [*(world.get("eventos") or []), {"estado": "registrado", "tipo": "escolha",
                                                         "titulo": "Escolha: " + opcao["diario"],
                                                         "descricao": opcao["diario"]}][-40:]
    _cumprir_marco(world, escolha)
    conhecer(world, escolha, opcao)
    cabeca ="⚖️ Sem uma saída dita, segue a padrão: " if padrao else "⚖️ Escolha feita: "
    return [cabeca + opcao["diario"], *_aplicar_efeito(world, opcao["efeito"])]


def registrar(world: dict, texto: str, *, abertura: bool = False, resolvido: dict | None = None) -> list[str]:
    """Depois da ação: conta o turno, reconhece a escolha feita e devolve as linhas do registro (efeito incluído).

    Também oferece a escolha (uma linha) no primeiro turno em que ela abre, para o tempo até a primeira escolha
    ficar em até 3 turnos (item 18). ``resolvido`` é o resultado do motor neste turno (a rolagem), para a saída
    padrão da escolha presa a um marco (_padrao_do_marco)."""
    escolha = da_missao(world)
    if escolha is None:
        return []
    if not abertura:
        world["turnosNaMissao"] = int(world.get("turnosNaMissao") or 0) + 1
    if disponivel(world) is None:
        return []
    opcao = None if abertura else reconhecer(escolha, texto)
    if opcao is not None:
        return _gravar(world, escolha, opcao)
    padrao = None if abertura else _padrao_do_marco(world, escolha, texto, resolvido)
    if padrao is not None:
        return _gravar(world, escolha, padrao, padrao=True)
    if world.get("escolhaOferecida") or not _pode_oferecer(world, escolha):
        return []
    world["escolhaOferecida"] = int(world.get("turnosNaMissao") or 0)
    # Auditoria de UX (A03): a pergunta já diz as duas saídas e os botões trazem os rótulos; o antigo
    # "(proteger tico ou contar a odete)" no fim repetia os botões em minúsculas, nome próprio inclusive.
    return [f"⚖️ Escolha: {escolha['pergunta']}"]


def eco(world: dict) -> list[str]:
    """As linhas de eco da tela de recompensas: "Porque você …". Depois da escolha consequente da missão, as
    consequências tardias do ECHO (cartão 291): o efeito que chegou nesta missão, com a escolha antiga que o causou."""
    from app.echo_fio import linhas

    return [f"Porque você {e['eco']}" for e in world.get("escolhasFeitas") or []
            if isinstance(e, dict) and e.get("tipo") == "consequente" and e.get("eco")] + linhas(world)


def _pode_oferecer(world: dict, escolha: dict) -> bool:
    """Cartão 131 (Sol): a escolha só é OFERECIDA (a linha "⚖️ Escolha:" e o pedido ao narrador) depois que a narração
    apresentou quem ela nomeia. Antes, a linha saía na abertura e ela mesma apresentava Tico e entregava o papel dele
    ("deixou o cofre aberto") antes de a investigação chegar a ele. Quem apresenta é o roteiro, no passo dele. Escolha
    presa a um marco sai sempre: o marco só se cumpre por ela (``_padrao_do_marco`` exige a oferta)."""
    return bool(da_missao(world).get("marco")) or revelada(world, escolha)


def linha_para_o_narrador(world: dict) -> str:
    """A escolha em aberto, para o narrador apresentar na cena sem decidir por ninguém, depois que a narração
    apresentou quem ela nomeia (``_pode_oferecer``); só então a tela mostra os chips."""
    escolha = disponivel(world)
    if escolha is None or not _pode_oferecer(world, escolha):
        return ""
    opcoes = "; ".join(o["rotulo"] for o in escolha["opcoes"])
    return (f"ESCOLHA EM ABERTO (apresente na cena, com as duas saídas; quem escolhe é o jogador, o motor registra): "
            f"{escolha['pergunta']} Saídas: {opcoes}.")
