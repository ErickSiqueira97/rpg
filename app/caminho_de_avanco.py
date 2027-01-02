"""Cartão 395 (régua do cartão 409): toda missão tem sempre um caminho de avanço ou de saída honesto.

O soft-lock do rodo 100% (Praga, Naufrágio na mesa, Sinos solo) era do mecanismo compartilhado: a partida parada não
tinha rede que a fizesse andar (app/engine/falha_repetida.py, ``destravar_parado``). Esta é a mesma classe virada
checagem, para a missão nova nascer saudável e a varredura do catálogo zerar: o roteiro é jogado só pelo motor, no
pior caso (o jogador que nunca acerta o passo), e precisa chegar ao fim:

1. cada passo narrativo anda pela rede do turno parado (identidade, travessia, escolha presa ao passo, passo livre);
   a viagem de navio chega pelo motor ("Seguir viagem");
2. a identidade que as pistas prometem fecha com as pistas declaradas (peso somado >= pistasParaIdentificar): a rede
   não pode ser o único caminho;
3. com o meio feito e o chefe vencido, o desfecho abre e cada chip da decisão final fecha a missão.

Nada é gravado: tudo roda numa cópia do mundo inicial.
"""

from __future__ import annotations

import json

LIMITE_DE_PASSOS = 40


def _mundo(script) -> dict:
    from app.catalog import ensure_level_one_marks
    from app.engine.sheet import blank_sheet
    from app.story import Character, initial_world

    atributos = dict(forca=14, agilidade=16, vigor=14, percepcao=12, intelecto=10, essencia=10)
    ficha = ensure_level_one_marks(blank_sheet("cacador", atributos))
    return initial_world(Character("c", "u", "Teste", "Porto", "cacador", "", atributos, ficha), script)


def pistas_que_fecham(script) -> list[str]:
    """Item 2: o ator de identidade cujas pistas, todas reveladas, não somam o que ele pede."""
    defeitos = []
    for ator in getattr(script, "atores", ()) or ():
        if not ator.get("marcoAoIdentificar"):
            continue
        soma = sum(int(p.get("peso") or 1) for p in ator.get("pistas") or ())
        precisa = int(ator.get("pistasParaIdentificar") or 99)
        if soma < precisa:
            defeitos.append(f"{ator.get('id')}: as pistas somam {soma} e a identidade pede {precisa} (o passo "
                            f"{ator['marcoAoIdentificar']} nunca fecha pelas pistas)")
    return defeitos


def _vencer_o_chefe(world: dict) -> None:
    from app.engine.resolve import _mark_engine_progress

    for inimigo in world.get("inimigos") or []:
        if isinstance(inimigo, dict) and inimigo.get("final"):
            inimigo["vida"] = 0
            inimigo["ativo"] = False
    _mark_engine_progress(world)


def _fechar_fuga(world: dict) -> None:
    """O marco de fuga é do motor (app/engine/fuga.py): aqui só conta como feito, para seguir até o desfecho."""
    from app.story import mission_markers

    progresso = world["progressoConclusao"]
    for m in mission_markers(world):
        if m.get("tipo") == "fuga" and not progresso.get(m["id"]):
            progresso[m["id"]] = True


def _escolher(world: dict) -> bool:
    """A escolha presa ao passo foi posta na tela: o jogador escolhe a primeira saída."""
    from app import escolhas

    escolha = escolhas.da_missao(world)
    if escolha is None or escolhas.disponivel(world) is None:
        return False
    escolhas._gravar(world, escolha, escolha["opcoes"][0])
    return True


def _meio_pelo_motor(world: dict) -> list[str]:
    """Item 1: joga os passos narrativos só pela rede do turno parado. Devolve os defeitos."""
    from app.engine import falha_repetida, viagem

    for _ in range(LIMITE_DE_PASSOS):
        marco = falha_repetida._passo_pendente(world)
        if marco is None:
            return []
        antes = json.dumps(world.get("progressoConclusao"), sort_keys=True)
        como = falha_repetida.destravar_parado(world, [])
        if como == "viagem":
            viagem.chegar_pela_historia(world)
            if viagem.marco_bloqueado(world, marco["id"]):
                return [f"{marco['id']}: o navio não chega pelo motor"]
            continue
        if como == "escolha" and not world["progressoConclusao"].get(marco["id"]):
            if not _escolher(world):
                return [f"{marco['id']}: a escolha presa ao passo não abre na vez dele"]
        elif not como:
            return [f"{marco['id']}: nenhum caminho do motor faz o passo andar (a partida trava nele)"]
        if json.dumps(world.get("progressoConclusao"), sort_keys=True) == antes:
            return [f"{marco['id']}: a rede do turno parado não move o passo ({como})"]
    return [f"passos narrativos não acabam em {LIMITE_DE_PASSOS} avanços"]


def _desfecho_fecha(world: dict) -> list[str]:
    """Item 3: o desfecho abre e cada chip da decisão final fecha a missão."""
    from app import desfecho
    from app.story import markers_satisfied, mission_markers

    final = desfecho.marco_final_pendente(world)
    if final is None:
        return [] if mission_markers(world) and markers_satisfied(world) else ["a missão não tem decisão final"]
    if not desfecho.em_desfecho(world):
        faltam = ", ".join(m["id"] for m in desfecho.meio_pendente(world))
        return [f"meio feito e chefe vencido, mas o desfecho não abre (faltam: {faltam or 'nada'})"]
    from app.story import validate_narrator_patch

    defeitos = []
    for opcao in desfecho.opcoes(world, final) or ["(sem chips)"]:
        # O chip pelo mesmo juiz do turno, com o narrador mudo: a decisão dita fecha a missão sozinha.
        patch, _ = validate_narrator_patch(json.loads(json.dumps(world)), {}, desfecho.texto_da_opcao(opcao),
                                           progresso={"testes": [], "inimigoCaiu": False})
        if str(patch.get("objetivoStatus") or "") != "concluida":
            defeitos.append(f"{final['id']}: o chip {opcao!r} não fecha a missão (o desfecho fica sem saída)")
    return defeitos


def _fecha_no_lugar(script, mid: str, lugar: str, mesa: bool, teste: bool) -> bool:
    """O herói no ponto do marco o cumpre neste turno? Sem teste, pela chegada; com teste vencido que não cita o marco,
    pelo marco do lugar (desfecho.marco_da_acao). Na mesa, pelo mundo comum, que não tem ``local``."""
    from app.story import validate_narrator_patch

    world = _mundo(script)
    if mesa:
        world.pop("local", None)
        world["grupo"] = {"herois": {"h": {"local": lugar, "vida": 10}}, "ordem": ["h"]}
    else:
        world["local"] = lugar
    acao = "Examino tudo com cuidado." if teste else "Olho ao redor."
    progresso = {"testes": [{"pericia": "investigacao", "resultado": "sucesso", "acao": acao}] if teste else [],
                 "inimigoCaiu": False}
    _, updates = validate_narrator_patch(world, {"marcos": {mid: True}} if teste else {}, acao, progresso=progresso)
    return bool((updates.get("marcos") or {}).get(mid))


def chegada_na_mesa(script) -> list[str]:
    """Cartão 450: o passo que fecha pelo lugar do herói fecha também na mesa. A rodada reconcilia sobre o mundo comum,
    que não tem ``local`` (é de cada herói): todo marco narrativo com ponto no mapa que o solo cumpre ali (chegada ou
    teste vencido no lugar) a mesa cumpre com o herói no ponto. O ``local_alcancado`` do molde fecha sempre."""
    from app import dados_missoes, mesa_missoes
    from app.engine.passo_da_cena import LOCAL_ALCANCADO
    from app.mapas import pontos_da_missao
    from app.story import mission_markers

    if not mesa_missoes.aceita_mesa(script.id):
        return []
    pontos = {str(p["id"]): (p.get("nomes") or [p["nome"]])[0] for p in pontos_da_missao(script.id)}
    molde = dados_missoes.marcos_do_molde(script.id)
    defeitos = []
    for m in mission_markers(_mundo(script)):
        mid, lugar = m["id"], pontos.get("obj-" + m["id"])
        if m.get("tipo") != "narrativo" or not lugar:
            continue  # sem ponto no mapa não fecha pelo lugar (o local_alcancado sem ponto volta no portão, P2)
        for teste, como in ((False, "pela chegada"), (True, "pelo teste vencido no lugar")):
            chegada = not teste and (molde.get(mid) or {}).get("credito") == LOCAL_ALCANCADO
            if (chegada or _fecha_no_lugar(script, mid, lugar, False, teste)) and not _fecha_no_lugar(
                    script, mid, lugar, True, teste):
                defeitos.append(f"{mid}: o herói da mesa no ponto do marco não o cumpre {como} (fica 0/1; o solo cumpre)")
    return defeitos


def conferir(script) -> list[str]:
    """Os defeitos de caminho de avanço de um roteiro (vazio: a missão sempre tem saída honesta). Prova da Guilda e
    roteiro sem marcos têm motor próprio e ficam fora."""
    from app.engine.prova import PROVA

    if getattr(script, "id", "") == PROVA.id or not getattr(script, "markers", ()):
        return []
    defeitos = pistas_que_fecham(script) + chegada_na_mesa(script)
    world = _mundo(script)
    if not isinstance(world.get("progressoConclusao"), dict):
        return defeitos + ["o mundo inicial não tem progressoConclusao"]
    meio = _meio_pelo_motor(world)
    if meio:
        return defeitos + meio
    _vencer_o_chefe(world)
    _fechar_fuga(world)
    return defeitos + _desfecho_fecha(world)
