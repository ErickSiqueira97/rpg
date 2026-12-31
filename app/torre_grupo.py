"""Torre Infinita, PR 07 (checklist do Astra, Missão 9, item 7): a subida em GRUPO, entrada e escala.

A Torre consome a maquinaria das mesas e não muda nada nela (missões de grupo e Krampus seguem iguais):

- **A mesa é da maquinaria** (``app/grupo_mesa.py`` e vizinhos, tabelas ``grupos``/``grupo_membros``). A entrada lê a
  mesa em ``lobby``: os membros ``aceito`` com herói, na ordem dos assentos, com o anfitrião sentado. Convite pendente
  não sobe. A mesa de 2 a 8 é a régua das mesas (``MIN_JOGADORES``/``MAX_JOGADORES``) e a da store (``GRUPO_MIN``/
  ``GRUPO_MAX``).
- **Entrada** (``abrir_subida_grupo``): cada herói entra com a ficha real, PV/PE cheios e o retrato dos consumíveis
  da própria mochila (``torre_motor.participante_da_ficha``, a regra do PR 04 por participante). A escala é a linha
  da tabela da casa (``app/mesa_escala.py``) para o número de heróis da entrada, gravada NA MESMA transação da
  abertura (``escala_json``); a store não a deixa mudar depois (R08).
- **Escala congelada**: ``abrir_andar`` aplica ao guardião os números gravados no ``escala_json`` (vida × fator, CA +,
  dano +, capangas a mais), nunca os de quem está de pé agora. Quem cai ou recua no caminho não muda o chefe ("o chefe
  não reescala pra baixo", desenho (b)). Escala a dificuldade, não o ataque: o bônus de ataque do guardião não muda.
- **Combate em grupo** (``rodada``): como a rodada das mesas (``grupo_narracao._narrar``), sem LLM: a ação de cada
  herói de pé, na ordem dos assentos (a "iniciativa" das mesas: o motor não rola iniciativa com ``heroiChave``), pelo
  motor das missões, com a visão comum + os números dele (``_visao``/``_devolver``); depois de todos, a escolta
  (``mesa_escala.mover_escolta``) e o reforço do invocador (``NarracaoDaMesa._invocar``), como o ``_motor_da_mesa``.
  O mundo da luta é o da Torre (sem ``roteiroId``, sem marcos de conclusão: R13), e fuga e descanso por texto são
  recusados como no solo.
- **Vitória**: a mesa inteira avança; PV/PE/consumíveis/ficha/estado que atravessa de CADA herói seguem como
  terminaram (PR 04 por participante), gravados juntos na transação da subida.
- **Ganchos** (sem antecipar regra): herói a 0 PV fica com a queda PENDENTE individual (``quedas_pendentes``): não age
  mais e a mesa segue; todos a 0 PV é a derrota do andar. Aplicar a queda (1 PV, metade dos marcos, sair), o recuo
  individual e a conclusão no topo são do PR 08 (``app/torre_grupo_saida.py``); o descanso por votação, do PR 09 (``app/torre_grupo_descanso.py``); o
  ranking de grupo, do PR 10.
"""

from __future__ import annotations

import copy
from types import SimpleNamespace

from app import mesa_escala, torre_catalogo, torre_marcos, torre_motor
from app.torre_motor import DERROTA, EM_CURSO, MODO, PERFIL, VITORIA, AcaoRecusada
from app.torre_store import GRUPO_MAX, GRUPO_MIN, TorreErro

FORMATO = 1  # versão do desenho do combate_json de grupo
TABELA = "app/mesa_escala.py"
# Decisão aberta nº 5 do Astra (do Erick): a unidade dos turnos em grupo. PROVISÓRIO: "rodada" (uma rodada da mesa
# em que alguém agiu = 1 turno de combate da subida, a leitura do store: ``torre_subidas.turnos`` é um contador da
# SUBIDA, e o turno de combate do solo é a rodada). A alternativa é "acoes" (cada ação individual com rodada soma 1).
# As duas contagens ficam gravadas no combate (``rodadas`` e ``acoes``); trocar é esta constante.
TURNOS_EM_GRUPO = "rodada"
_UNIDADES_DE_TURNO = ("rodada", "acoes")
# Os números de cada herói no mundo da mesa: os VITAIS da mesa e, além deles, o que atravessa de um andar para o outro
# (PR 04). A mesa deixa essas marcas ("já usei") no mundo comum; na Torre elas são de cada herói.
_SO_DA_ACAO = ("heroiChave", "rodadaGrupo")


def _chaves_do_heroi() -> tuple[str, ...]:
    from app.grupo_comum import VITAIS

    return tuple(dict.fromkeys((*VITAIS, *torre_motor.ATRAVESSA)))


def _alem_dos_vitais() -> tuple[str, ...]:
    from app.grupo_comum import VITAIS

    return tuple(k for k in torre_motor.ATRAVESSA if k not in VITAIS)


# ------------------------------------------------------------------ a mesa (da maquinaria das mesas)
def ler_mesa(store, mesa_id: str) -> dict:
    """A mesa como a maquinaria das mesas a guarda: anfitrião e os heróis sentados (membro ``aceito`` com herói), na
    ordem dos assentos. Só mesa em ``lobby``: mesa já jogando uma aventura não sobe a Torre."""
    with store._lock:
        grupo = store._db.execute("SELECT id, host_user_id, state FROM grupos WHERE id = ?", (mesa_id,)).fetchone()
        membros = [] if grupo is None else store._db.execute(
            "SELECT user_id, seat, character_id, state FROM grupo_membros WHERE grupo_id = ? ORDER BY seat",
            (mesa_id,)).fetchall()
    if grupo is None:
        raise TorreErro("Mesa não encontrada")
    if grupo["state"] != "lobby":
        raise TorreErro("A subida em grupo nasce de uma mesa no saguão (esta já está jogando ou fechou)")
    sentados = [{"user_id": m["user_id"], "personagem_id": str(m["character_id"]), "assento": int(m["seat"])}
                for m in membros if m["state"] == "aceito" and m["character_id"]]
    if grupo["host_user_id"] not in {s["user_id"] for s in sentados}:
        raise TorreErro("O anfitrião da mesa precisa estar sentado com um herói")
    if not GRUPO_MIN <= len(sentados) <= GRUPO_MAX:
        raise TorreErro(f"A subida em grupo é de {GRUPO_MIN} a {GRUPO_MAX} heróis sentados (há {len(sentados)})")
    return {"mesa_id": mesa_id, "anfitriao": grupo["host_user_id"], "sentados": sentados}


def escala_da_mesa(jogadores: int) -> dict:
    """A linha da tabela da casa (``app/mesa_escala.py``) para a mesa de ``jogadores`` heróis: o que se grava uma vez."""
    n = int(jogadores)
    if not GRUPO_MIN <= n <= GRUPO_MAX:
        raise TorreErro(f"A escala de grupo é para {GRUPO_MIN} a {GRUPO_MAX} heróis")
    c = mesa_escala.coluna(n)
    return {"tabela": TABELA, "jogadores": n, "pvChefe": mesa_escala.PV_CHEFE[c], "caChefe": mesa_escala.CA_CHEFE[c],
            "danoChefe": mesa_escala.DANO_CHEFE[c], "capangas": mesa_escala.CAPANGAS_A_MAIS[c],
            "pvCapanga": mesa_escala.PV_COMUM[c], "invocados": mesa_escala.teto_de_invocados(n)}


def abrir_subida_grupo(store, mesa_id: str, *, temporada: str, now: int, versao: str | None = None) -> dict:
    """Abre a subida da mesa: todos os sentados entram juntos (ficha real, PV/PE cheios, retrato dos consumíveis de
    cada um) e a escala da entrada é gravada na mesma transação. Herói que já está numa subida ativa (solo ou grupo)
    barra a abertura inteira (``ParticipacaoAtiva``); mesa com subida ativa também (``MesaComSubidaAtiva``)."""
    mesa = ler_mesa(store, mesa_id)
    participantes = []
    for sentado in mesa["sentados"]:
        character = store.get_character(sentado["user_id"], sentado["personagem_id"])
        if character is None:
            raise TorreErro("Herói da mesa não encontrado")
        participantes.append(torre_motor.participante_da_ficha(character, sentado["user_id"]))
    cat = torre_catalogo.catalogo(versao)
    return store.torre_abrir_subida(modalidade="grupo", mesa_id=mesa_id, anfitriao_user_id=mesa["anfitriao"],
                                    catalogo_versao=cat.versao, catalogo_impressao=cat.impressao(),
                                    temporada=temporada, participantes=participantes, now=now,
                                    escala=escala_da_mesa(len(participantes)))


# ------------------------------------------------------------------ leitura
def _subida_grupo_ativa(store, subida_id: str) -> dict:
    subida = store.torre_subida(subida_id)
    if subida is None or subida["estado"] != "ativa":
        raise AcaoRecusada("Subida inexistente ou encerrada")
    if subida["modalidade"] != "grupo":
        raise AcaoRecusada("Este é o motor da subida em grupo (a solo é o torre_motor)")
    if not (subida.get("escala") or {}).get("jogadores"):
        raise TorreErro("Subida em grupo sem a escala da entrada (R08): nada a recalcular, a subida está incoerente")
    return subida


def de_pe(subida: dict) -> list[dict]:
    """Quem ainda está na subida (estado ``ativo``), na ordem dos assentos."""
    return [p for p in subida["participantes"] if p["estado"] == "ativo"]


def quedas_pendentes(subida: dict) -> list[str]:
    """Os heróis que caíram a 0 PV numa luta deste andar e cuja queda (1 PV, metade dos marcos, sair da subida) ainda
    não foi aplicada: eles seguem ``ativo`` na store até lá. PR 08: quem já saiu pela queda (``torre_grupo_saida``)
    fica em ``combate.caidos`` (é a história do andar), mas não está mais pendente."""
    combate = subida.get("combate") or {}
    ativos = {p["personagem_id"] for p in de_pe(subida)}
    return [pid for pid in combate.get("caidos") or [] if pid in ativos]


# ------------------------------------------------------------------ escala congelada
def escalar_guardiao(guardiao: dict, escala: dict) -> list[dict]:
    """O guardião do andar com os números da escala gravada (e só eles) e os capangas a mais da tabela da casa.
    Mesma conta do ``mesa_escala._ajustar``, mas com os fatores do ``escala_json``: a tabela mudar depois não muda a
    subida em curso. O ataque não escala."""
    from app.engine.acao_inimigos import _dano_mod

    chefe = copy.deepcopy(guardiao)
    base = {"vida": int(chefe["vidaMax"]), "ca": int(chefe.get("ca") or 0), "danoMod": _dano_mod(chefe)}
    chefe["vida"] = chefe["vidaMax"] = max(1, round(base["vida"] * float(escala["pvChefe"])))
    if chefe.get("ca"):
        chefe["ca"] = base["ca"] + int(escala["caChefe"])
    if int(escala["danoChefe"]):
        chefe["danoMod"] = base["danoMod"] + int(escala["danoChefe"])
    chefe["escalaMesa"] = {"jogadores": int(escala["jogadores"]), "base": base}
    n = int(escala["jogadores"])
    capangas = mesa_escala._capangas(dict(mesa_escala.CAPANGA_PADRAO), int(escala["capangas"]), n, "", 0)
    for capanga in capangas:
        capanga["vida"] = capanga["vidaMax"] = max(
            1, round(int(mesa_escala.CAPANGA_PADRAO["vida"]) * float(escala["pvCapanga"])))
    return [chefe, *capangas]


# ------------------------------------------------------------------ abertura do andar
def _herois_do_andar(store, subida: dict, guardiao: dict, anterior: dict) -> tuple[dict, dict, dict]:
    """Os números de cada herói de pé (como o mundo da luta solo os montaria, PR 04), a ficha da luta de cada um e o
    mundo comum (o do primeiro assento, sem os números dele)."""
    chaves = _chaves_do_heroi()
    herois, fichas, comum = {}, {}, None
    for p in de_pe(subida):
        antes = (anterior.get("herois") or {}).get(p["personagem_id"]) or {}
        character = torre_motor._heroi(store, p, antes.get("ficha"))
        proprio = torre_motor._mundo_da_luta(character, p, guardiao, antes)
        herois[p["personagem_id"]] = {k: proprio[k] for k in chaves if k in proprio}
        fichas[p["personagem_id"]] = copy.deepcopy(character.sheet or {})
        if comum is None:
            comum = {k: v for k, v in proprio.items() if k not in chaves}
    return herois, fichas, comum or {}


def abrir_andar(store, subida_id: str, *, now: int) -> dict:
    """Sobe a mesa para o andar atual: o guardião congelado com a escala da ENTRADA, o mundo comum e os números de
    cada herói de pé no ``combate_json``. Devolve a subida."""
    subida = _subida_grupo_ativa(store, subida_id)
    if subida["etapa"] != "intervalo":
        raise AcaoRecusada("Já há uma luta neste andar")
    if quedas_pendentes(subida):
        raise AcaoRecusada("Há queda pendente na mesa: ela é aplicada antes do próximo andar (PR 08)")
    from app import torre_grupo_descanso  # PR 09: a votação do descanso fecha antes do próximo andar

    if torre_grupo_descanso.votacao(subida)["aberta"]:
        torre_grupo_descanso.apurar(store, subida_id, now=now)  # o prazo vencido fecha com os votos dados
        subida = _subida_grupo_ativa(store, subida_id)
    if torre_grupo_descanso.votacao(subida)["aberta"]:
        raise AcaoRecusada("A votação do descanso está aberta: ela fecha com o voto de todos os de pé "
                           "ou no prazo de 60s")
    torre_grupo_descanso.registrar_trilha(store, subida)  # a história do intervalo, antes de trocar o combate
    if not de_pe(subida):
        raise AcaoRecusada("Ninguém de pé nesta subida")
    torre_marcos.alcancar(store, subida_id, now=now)  # PR 05: recupera um alcance que a queda do processo perdeu
    cat = torre_motor._catalogo_da_subida(subida)
    numero = int(subida["andar_atual"])
    if not cat.existe(numero):
        raise AcaoRecusada(f"A escada {cat.versao} acaba no andar {cat.topo}")
    escala = subida["escala"]
    guardiao = torre_motor.montar_guardiao(numero, cat.versao)
    inimigos = escalar_guardiao(guardiao, escala)
    herois, fichas, mundo = _herois_do_andar(store, subida, inimigos[0], subida.get("combate") or {})
    # A luta do andar começa na abertura (o que o ``_start_fight`` do motor faria no 1º golpe): com os capangas da
    # escala na sala, "ataco o guardião" sem o nome dele não acharia alvo. Eles entram ao lado dele na 1ª rodada.
    inimigos[0].update(ativo=True, zona=str(mundo.get("zona") or "corpo"))
    ordem = list(herois)
    # "n" fica fixo na subida, como no ato das mesas: quem sai no caminho não muda o chefe nem os reforços.
    mundo.update(inimigos=inimigos, grupo={"herois": herois, "ordem": ordem, "frentes": [], "n": escala["jogadores"]})
    combate = {
        "formato": FORMATO, "modalidade": "grupo", "estado": EM_CURSO, "andar": numero, "congeladoEm": now,
        "turnos": 0, "rodadas": 0, "acoes": 0, "catalogo": {"versao": cat.versao, "impressao": cat.impressao()},
        "escala": copy.deepcopy(escala), "guardiao": inimigos[0], "fichas": fichas, "mundo": mundo, "caidos": [],
        "mesa": {"invocados": 0},
    }
    store.torre_registrar_acao(subida_id, tipo="andar_aberto", now=now, chave=f"andar:{numero}:aberto", detalhe={
        "andar": numero, "chefe": guardiao["id"], "pvBase": guardiao["vidaMax"], "pv": inimigos[0]["vidaMax"],
        "ca": inimigos[0]["ca"], "capangas": len(inimigos) - 1, "jogadores": escala["jogadores"], "dePe": ordem,
        "herois": {pid: {"pv": h.get("vida"), "pe": h.get("pe")} for pid, h in herois.items()}})
    return store.torre_atualizar_subida(subida_id, revisao=subida["revisao"], now=now, etapa="combate",
                                        combate=combate)


# ------------------------------------------------------------------ uma rodada da mesa
def _semente(subida_id: str, andar: int, rodada: int, personagem_id: str) -> str:
    return f"torre|{subida_id}|{andar}|{rodada}|{personagem_id}"


def _conferir_pedidos(combate: dict, subida: dict, acoes: dict) -> list[str]:
    """Quem age nesta rodada, na ordem dos assentos. Recusa a rodada inteira (nada gravado) se alguém de fora da luta
    pede ação, se ninguém pede, ou se alguma ação é fuga ou descanso por texto (R06/R07, como no solo)."""
    from app.engine.acao_comum import _fold
    from app.engine.combate_vivo import quer_fugir
    from app.engine.resolve import parse_intent

    caidos = set(combate.get("caidos") or [])
    na_luta = [p["personagem_id"] for p in de_pe(subida) if p["personagem_id"] in combate["mundo"]["grupo"]["herois"]]
    lutando = [pid for pid in na_luta if pid not in caidos]
    fora = sorted(set(acoes) - set(lutando))
    if fora:
        raise AcaoRecusada("Só age quem está de pé nesta luta: " + ", ".join(fora))
    if not acoes:
        raise AcaoRecusada("A rodada precisa da ação de alguém")
    for texto in acoes.values():
        intent = parse_intent(texto)
        if quer_fugir(intent, _fold(texto)):
            raise AcaoRecusada("Na Torre não se foge no meio da luta: recuar é só entre andares")
        if torre_motor._pede_descanso(intent, _fold(texto)):
            raise AcaoRecusada("Na Torre não há descanso curto nem longo: só o descanso entre andares")
    return [pid for pid in lutando if pid in acoes]


def _devolver_do_heroi(mundo: dict, personagem_id: str, resolvido: dict) -> None:
    """O ``_devolver`` das mesas, e mais: as marcas que atravessam o andar e que a mesa deixaria no mundo comum voltam
    para o herói (na Torre, "já usei" é de cada um)."""
    from app.grupo_comum import _devolver

    antes = dict(mundo["grupo"]["herois"].get(personagem_id) or {})
    _devolver(mundo, personagem_id, resolvido, "")
    heroi = mundo["grupo"]["herois"][personagem_id]
    for chave in _alem_dos_vitais():
        if chave in resolvido:
            heroi[chave] = copy.deepcopy(resolvido[chave])
        elif chave in antes:
            heroi[chave] = antes[chave]
        mundo.pop(chave, None)
    for chave in _SO_DA_ACAO:
        mundo.pop(chave, None)


def _auxilios(mundo: dict, caidos: set[str], nomes: dict[str, str]) -> list[str]:
    """Os auxílios entre aliados das mesas (Palavra de Rumo, Amparo...), só entre quem está de pé: resgatar herói
    caído durante a subida está fora do piloto (lote piloto, "fica pra depois")."""
    from app.grupo_comum import entregar_auxilios

    grupo = mundo["grupo"]
    visao = {**mundo, "grupo": {**grupo, "herois": {k: h for k, h in grupo["herois"].items() if k not in caidos}}}
    linhas = entregar_auxilios(visao, nomes)
    for chave in ("auxilios", "lacoDano"):
        mundo.pop(chave, None)
    return linhas


def _so_encolhem(mundo: dict, antes: dict[str, list]) -> None:
    """Consumíveis de cada herói só saem (R03): nada entra no inventário de ninguém no meio da subida."""
    for pid, heroi in mundo["grupo"]["herois"].items():
        heroi["inventario"] = torre_motor._restantes(antes.get(pid) or [], list(heroi.get("inventario") or []))


def _uma_acao(store, subida: dict, combate: dict, mundo: dict, fichas: dict, pid: str, texto: str, now: int) -> dict:
    """A ação de um herói, pelo motor das missões, com a visão comum + os números dele (como na mesa)."""
    from app.engine.resolve import parse_intent, resolve_action
    from app.grupo_comum import _visao

    participante = next(p for p in subida["participantes"] if p["personagem_id"] == pid)
    character = torre_motor._heroi(store, participante, fichas[pid])
    visao = _visao(mundo, mundo["grupo"]["herois"][pid])
    visao.update(heroiChave=pid, rodadaGrupo=int(combate["rodadas"]) + 1)
    res = resolve_action(character=character, world=visao, action=texto, intent=parse_intent(texto),
                         seed=_semente(subida["id"], combate["andar"], int(combate["rodadas"]), pid), mode=MODO,
                         profile=PERFIL, abertura=False, now=now)
    resolvido = res["mundo"] if isinstance(res.get("mundo"), dict) else visao
    if torre_motor._guardiao_no_mundo(resolvido).get("heroiFugiu") or resolvido.get("fugaDoCombate"):
        raise AcaoRecusada("Na Torre não se foge no meio da luta: recuar é só entre andares")
    _devolver_do_heroi(mundo, pid, resolvido)
    if isinstance(res.get("sheet"), dict):
        fichas[pid] = res["sheet"]
    return res


def _desfecho_da_mesa(mundo: dict, lutando: list[str], caidos: set[str]) -> str:
    """Guardião a 0 PV ou rendido: vitória da mesa (mesmo com alguém caído no caminho). Todos a 0 PV: derrota."""
    guardiao = torre_motor._guardiao_no_mundo(mundo)
    if int(guardiao.get("vida") or 0) <= 0 or guardiao.get("superado"):
        return VITORIA
    if lutando and all(pid in caidos for pid in lutando):
        return DERROTA
    return EM_CURSO


def _depois_de_todos(mundo: dict, combate: dict) -> list[str]:
    """O que o motor da mesa resolve depois das ações (o ``_motor_da_mesa`` sem a regra de ato, que a Torre não tem,
    e sem a fuga da mesa): a escolta do chefe e o reforço do invocador, com o teto da mesa da ENTRADA."""
    from app.grupo_narracao import NarracaoDaMesa

    ato = SimpleNamespace(frentes=(), invocado=copy.deepcopy(combate["guardiao"].get("reforco")))
    return [*mesa_escala.mover_escolta(mundo), *NarracaoDaMesa._invocar(None, mundo, ato, combate["mesa"])]


def rodada(store, subida_id: str, acoes: dict[str, str], *, now: int) -> dict:
    """Uma rodada da mesa: ``acoes`` é ``{personagem_id: texto}`` de quem está pronto (quem não mandou ação não age,
    como o "narrar com quem está pronto" das mesas). Devolve ``{"estado", "linhas", "subida", "marcos", "caidos"}``."""
    subida = _subida_grupo_ativa(store, subida_id)
    combate = copy.deepcopy(subida.get("combate") or {})
    if subida["etapa"] != "combate" or combate.get("estado") != EM_CURSO:
        raise AcaoRecusada("Não há luta em curso neste andar")
    ordem = _conferir_pedidos(combate, subida, acoes)
    mundo, fichas, caidos = combate["mundo"], combate["fichas"], set(combate.get("caidos") or [])
    lutando = [pid for pid in mundo["grupo"]["ordem"] if pid not in caidos]
    nomes = _nomes(store, subida)
    linhas, gastas = [], 0
    for pid in ordem:
        if _desfecho_da_mesa(mundo, lutando, caidos) != EM_CURSO:
            break  # o guardião caiu antes da vez dele: a ação não é resolvida e não gasta nada
        antes = {k: list(h.get("inventario") or []) for k, h in mundo["grupo"]["herois"].items()}
        res = _uma_acao(store, subida, combate, mundo, fichas, pid, acoes[pid], now)
        linhas += [*(res.get("linhas") or []), *_auxilios(mundo, caidos, nomes)]
        _so_encolhem(mundo, antes)
        gastas += 0 if res.get("semRodada") else 1
        caidos |= {k for k in lutando if int(mundo["grupo"]["herois"][k].get("vida") or 0) <= 0}
    linhas += _depois_de_todos(mundo, combate)
    novos = [pid for pid in lutando if pid in caidos and pid not in (combate.get("caidos") or [])]
    combate["caidos"] = [pid for pid in mundo["grupo"]["ordem"] if pid in caidos]
    estado = _desfecho_da_mesa(mundo, lutando, caidos)
    delta = _contar(combate, gastas)
    subida = _gravar(store, subida, combate, estado, delta, novos, now)
    # PR 05: vencer um andar de marco o alcança. Com queda pendente na mesa, o alcance espera o PR 08 aplicar a queda
    # (senão quem caiu NESTE andar ganharia o marco dele: ele ainda está ``ativo`` na store).
    vale_alcance = estado == VITORIA and not quedas_pendentes(subida)
    marcos = torre_marcos.alcancar(store, subida_id, now=now) if vale_alcance else []
    saida = {"estado": estado, "linhas": linhas, "subida": subida, "marcos": marcos, "caidos": novos}
    if vale_alcance and torre_motor._catalogo_da_subida(subida).concluida(int(subida["andar_maximo"])):
        # PR 08: vencer o topo sem queda pendente conclui a mesa (100% para quem está de pé, recorde da mesa). Com
        # queda pendente, a conclusão vem quando a última queda é aplicada (``torre_grupo_saida.cair``).
        from app import torre_grupo_saida

        saida["conclusao"] = torre_grupo_saida.concluir(store, subida_id, now=now)
        saida["subida"] = saida["conclusao"]["subida"]
    return saida


def _nomes(store, subida: dict) -> dict[str, str]:
    """O nome de cada herói, para os auxílios que chegam ao aliado citado pelo nome (como na mesa)."""
    nomes = {}
    for p in de_pe(subida):
        character = store.get_character(p["user_id"], p["personagem_id"])
        nomes[p["personagem_id"]] = character.name if character else p["personagem_id"]
    return nomes


def _contar(combate: dict, gastas: int) -> int:
    """Soma a rodada e as ações no combate e devolve quanto a subida ganha de turnos (decisão aberta nº 5)."""
    if TURNOS_EM_GRUPO not in _UNIDADES_DE_TURNO:
        raise TorreErro(f"Unidade de turnos desconhecida: {TURNOS_EM_GRUPO}")
    combate["rodadas"] = int(combate["rodadas"]) + 1
    combate["acoes"] = int(combate["acoes"]) + gastas
    delta = (1 if gastas else 0) if TURNOS_EM_GRUPO == "rodada" else gastas
    combate["turnos"] = int(combate["turnos"]) + delta
    return delta


# ------------------------------------------------------------------ gravação
def _fechar(combate: dict, estado: str) -> dict:
    """O retrato do andar encerrado: guardião congelado, como ficou, e os recursos/ficha/estado de CADA herói."""
    mundo = combate["mundo"]
    fechado = {k: combate[k] for k in ("formato", "modalidade", "andar", "congeladoEm", "turnos", "rodadas", "acoes",
                                       "catalogo", "escala", "guardiao", "caidos")}
    herois = {}
    for pid, heroi in mundo["grupo"]["herois"].items():
        herois[pid] = {"pv": max(0, int(heroi.get("vida") or 0)), "pe": max(0, int(heroi.get("pe") or 0)),
                       "consumiveis": list(heroi.get("inventario") or []), "exaustao": int(heroi.get("exaustao") or 0),
                       "atravessa": torre_motor.estado_que_atravessa(heroi), "ficha": combate["fichas"][pid]}
    fechado.update(estado=estado, guardiaoFinal=torre_motor._guardiao_no_mundo(mundo), herois=herois)
    if estado == DERROTA:
        fechado["quedaPendente"] = True  # a mesa inteira caiu: o PR 08 aplica as quedas
    return fechado


def _recursos(subida: dict, herois: dict) -> list[dict]:
    """PV/PE/consumíveis de todos os de pé, nos limites, gravados juntos com a subida (PR 04 por participante)."""
    saida = []
    for p in de_pe(subida):
        h = herois.get(p["personagem_id"])
        if h is None:
            continue
        pv = max(0, min(int(h.get("vida") or 0), int(p["pv_max"])))
        pe = max(0, min(int(h.get("pe") or 0), int(p["pe_max"])))
        saida.append({"personagem_id": p["personagem_id"], "pv": pv, "pe": pe, "consumiveis": torre_motor._restantes(
            p.get("consumiveis") or [], list(h.get("inventario") or []))})
    return saida


def _gravar(store, subida: dict, combate: dict, estado: str, delta: int, novos: list[str], now: int) -> dict:
    """Grava a rodada. A trilha vem antes (com chave), como no solo: refazer a rodada depois de uma queda do processo
    rola as mesmas sementes e não duplica a trilha."""
    andar = int(combate["andar"])
    for pid in novos:
        heroi = combate["mundo"]["grupo"]["herois"][pid]
        store.torre_registrar_acao(subida["id"], tipo="queda_pendente", personagem_id=pid, now=now,
                                   chave=f"andar:{andar}:caiu:{pid}",
                                   detalhe={"andar": andar, "rodada": combate["rodadas"], "pe": heroi.get("pe")})
    campos: dict = {"turnos": int(subida["turnos"]) + delta, "combate": combate}
    herois = combate["mundo"]["grupo"]["herois"]
    if estado != EM_CURSO:
        campos["combate"] = _fechar(combate, estado)
        _registrar_fim(store, subida, campos["combate"], campos["turnos"], now)
    if estado == VITORIA:
        campos.update(andar_atual=andar + 1, andar_maximo=max(int(subida["andar_maximo"]), andar), etapa="intervalo")
    return store.torre_atualizar_subida(subida["id"], revisao=subida["revisao"], now=now,
                                        recursos=_recursos(subida, herois), **campos)


def _registrar_fim(store, subida: dict, fechado: dict, turnos: int, now: int) -> None:
    guardiao = fechado["guardiaoFinal"]
    detalhe = {"andar": fechado["andar"], "chefe": fechado["guardiao"]["id"], "turnosAndar": fechado["turnos"],
               "rodadas": fechado["rodadas"], "acoes": fechado["acoes"], "turnosSubida": turnos,
               "unidadeTurnos": TURNOS_EM_GRUPO, "guardiaoPv": max(0, int(guardiao.get("vida") or 0)),
               "rendido": bool(guardiao.get("superado")), "caidos": list(fechado["caidos"]),
               "herois": {pid: {"pv": h["pv"], "pe": h["pe"]} for pid, h in fechado["herois"].items()}}
    if fechado["estado"] == DERROTA:
        detalhe["quedaPendente"] = True
    store.torre_registrar_acao(subida["id"], tipo=fechado["estado"], now=now,
                               chave=f"andar:{fechado['andar']}:{fechado['estado']}", detalhe=detalhe)
