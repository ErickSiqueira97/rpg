"""Toda missão abre como mesa (Fase 4.2+4.4): missão avulsa, contrato, rotina e ato de saga.

A campanha já nasce como CampanhaGrupo (app/grupo_historias.py). Aqui o MissionScript de uma missão comum vira uma
"campanha" de um ato só, e a mesa joga a mesma história do solo. A Prova da Guilda fica de fora: ela mede um herói.

O pagamento de cada herói é o do solo (app/turno_etapas.pagar_conclusao), com o prêmio do tamanho da mesa
(app/mesa_escala.PREMIO) antes do teto diário, e mais o exclusivo de mesa, que é sempre um selo ou um título.
"""

from __future__ import annotations

import json
from functools import lru_cache

from app.grupo_base import AtoGrupo, CampanhaGrupo
from app.mesa_escala import TETO_HEROIS

CAMPO_SELOS = "selosDeMesa"
MEMORIAS_GUARDADAS = 20
# Cartão 352: as conclusões de mesa já pagas a este herói (a chave da mesa e do herói), na mesma escrita do XP.
CAMPO_PAGAS = "mesasPagas"
PAGAS_GUARDADAS = 40


@lru_cache(maxsize=1)
def _moldes() -> dict[str, dict]:
    from app import dados_missoes

    return {m["id"]: m.get("molde") or {} for m in dados_missoes.missoes()}


def molde(roteiro_id: str) -> dict:
    """Os campos de mesa que a missão gerada declara (capangas, teto de heróis, voto, selo)."""
    return _moldes().get(str(roteiro_id or ""), {})


def aceita_mesa(roteiro_id: str) -> bool:
    from app.guilda import ID_PROVA

    return roteiro_id != ID_PROVA and "mesa" in (molde(roteiro_id).get("modos") or ["solo", "mesa"])


def maximo_de_herois(roteiro_id: str) -> int:
    declarado = (molde(roteiro_id).get("herois") or {}).get("max")
    return max(2, min(TETO_HEROIS, int(declarado or TETO_HEROIS)))


def capanga(roteiro_id: str) -> dict | None:
    """O capanga que entra a mais com o chefe em mesa de 3 ou mais, se a missão declara um."""
    declarados = molde(roteiro_id).get("capangas") or []
    return dict(declarados[0]) if declarados and isinstance(declarados[0], dict) else None


@lru_cache(maxsize=512)
def embrulhar(roteiro_id: str) -> CampanhaGrupo | None:
    """A missão como mesa de um ato. None se o id não é missão ou se ela não abre mesa."""
    from app.guilda import rank_minimo_de_roteiro
    from app.missions import mission_by_id

    script = mission_by_id(roteiro_id)
    if script is None or not aceita_mesa(roteiro_id):
        return None
    return CampanhaGrupo(id=script.id, title=script.title, place=script.place, objective=script.objective, span=script.span,
                         recommended_level=int(script.recommended_level or 1), atos=(AtoGrupo(script),), resumo_atos=(script.title,),
                         maximo=maximo_de_herois(roteiro_id), rank_minimo=rank_minimo_de_roteiro(roteiro_id)[0])


def e_missao(campanha: CampanhaGrupo | None) -> bool:
    """A mesa joga uma missão comum (e não uma campanha desenhada para grupo)."""
    from app.grupo_historias import HISTORIAS

    return campanha is not None and campanha.id not in HISTORIAS


def recusa(ficha, roteiro_id: str, *, abrindo: bool, dia: str, adm: bool = False,
           evento_no_ar: bool = False) -> tuple[str, str] | None:
    """(código, motivo) quando o herói não pode sentar nesta missão. O porteiro é por assento, como no solo.
    `adm`: a conta dona deste herói é ADM (playtest): a régua de rank não trava (a ordem dos atos e o quadro
    de rotina seguem valendo, como no solo)."""
    from app import guilda, rotina
    from app.sagas import estado_do_ato, progresso, saga_do_ato

    sheet = ficha.sheet or {}
    achado = saga_do_ato(roteiro_id)
    if achado is not None and estado_do_ato(*achado, progresso(sheet, achado[0].id)) == "travado":
        return "ato_travado", f"Conclua os atos anteriores de {achado[0].titulo} primeiro."
    if abrindo and rotina.eh_rotina(roteiro_id) and roteiro_id not in {r.id for r in rotina.oferta_do_dia(ficha.id, sheet, dia)}:
        return "rotina_fora_do_quadro", "Esse contrato de rotina não está no quadro de hoje deste herói."
    minimo, contrato, ato = guilda.rank_minimo_de_roteiro(roteiro_id)
    acesso = guilda.acesso(sheet, minimo, contrato=contrato, comecada=ato > 1, attributes=ficha.attributes,
                           roteiro_id=roteiro_id, adm=adm, evento_no_ar=evento_no_ar)
    return None if acesso["liberada"] else ("rank_insuficiente", acesso["motivo"])


def preparar_mundo(mundo: dict, script, ficha_do_anfitriao) -> None:
    """O fio da saga entra no mundo da mesa pelo herói do anfitrião. A conclusão é gravada na saga de cada um."""
    if getattr(script, "kind", "") != "saga":
        return
    from app.sagas import aplicar_entrada, contexto_campanha

    mundo["campanha"] = contexto_campanha(ficha_do_anfitriao.sheet or {}, script.id)
    aplicar_entrada(mundo, mundo["campanha"], script.id)


# --------------------------------------------------------------------------- pagamento


def _selo_de_mesa(sheet: dict, campanha: CampanhaGrupo, nomes: list[str]) -> tuple[dict, list[str]]:
    """O exclusivo de mesa: só selo, título ou cosmético, e a lembrança de quem estava junto. Nunca poder."""
    companhia = ", ".join(nomes)
    sheet = dict(sheet)
    linhas = []
    exclusivo = molde(campanha.id).get("recompensa_mesa") or {}
    nome = str(exclusivo.get("nome") or "")
    selos = [s for s in sheet.get(CAMPO_SELOS) or [] if isinstance(s, dict)]
    if nome and not any(s.get("nome") == nome for s in selos):
        sheet[CAMPO_SELOS] = [*selos, {"nome": nome, "tipo": str(exclusivo.get("tipo") or "selo"), "de": campanha.id}]
        linhas.append(nome)
    if companhia:
        lembranca = f"{campanha.title}: concluída em mesa com {companhia}."
        sheet["memoriasGrupo"] = [*(sheet.get("memoriasGrupo") or []), lembranca][-MEMORIAS_GUARDADAS:]
    return sheet, linhas


def _mundo_do_heroi(mundo: dict, uid: str, ficha, turnos: int | None, n: int) -> dict:
    from app.grupo_comum import _visao
    from app.progressao import CAMPO_TURNOS
    from app.sagas import contexto_campanha

    visao = _visao(mundo, (mundo.get("grupo") or {}).get("herois", {}).get(uid) or {})
    if turnos is None:
        visao.pop(CAMPO_TURNOS, None)
    else:
        visao[CAMPO_TURNOS] = int(turnos)
    visao["heroisNaMesa"] = n
    if visao.get("campanha"):
        visao["campanha"] = contexto_campanha(ficha.sheet or {}, str(visao.get("roteiroId") or ""))
    return visao


def pagar(servico, grupo_id: str, campanha: CampanhaGrupo, fichas: dict, mundo: dict, turnos: dict | None, now: int) -> list[str]:
    """Paga a conclusão a cada herói, uma vez (chave da mesa e do herói). Devolve as linhas da mesa.

    Refazer depois de uma queda no meio não paga de novo: a ficha guarda a chave junto do XP (CAMPO_PAGAS), as Runas e
    os itens têm chave idempotente."""
    from app.poderes_mundo import entregar_na_mochila
    from app.turno_etapas import pagar_conclusao, pagar_guardiao

    n = int((mundo.get("grupo") or {}).get("n") or len(fichas))
    tipo = "saga" if campanha.atos[0].script.kind == "saga" else "missao"
    linhas = []
    for uid, ficha in fichas.items():
        chave = f"grupo:{grupo_id}:{uid}"
        if chave in ((ficha.sheet or {}).get(CAMPO_PAGAS) or []):
            linhas.append(f"Recompensa de {ficha.name}: já entregue.")  # rodada refeita depois de uma queda
            continue
        visao = _mundo_do_heroi(mundo, uid, ficha, None if turnos is None else int(turnos.get(uid) or 0), n)
        dono = servico._usuario(uid)
        # Só o pagamento desta chamada entra na recompensa, mesmo ao retomar uma mesa antiga.
        visao.pop("xpGuardiao", None)
        # A cópia de pagamento só precisa dos eventos novos. Com 40 antigos, o limite do registro
        # deslocava o início dos ganhos e a recompensa perdia a linha de XP. A crônica da mesa fica intacta.
        visao["eventos"] = []
        sheet, guardiao = pagar_guardiao(servico.store, dono, ficha, visao, chave, ficha.sheet or {})
        antes = list(visao.get("inventario") or [])
        sheet = pagar_conclusao(servico.store, servico.settings, dono, ficha, visao, {"tipo": tipo, "mundo": visao}, chave, sheet, now)
        sheet, extras = _selo_de_mesa(sheet, campanha, [f.name for u, f in fichas.items() if u != uid])
        sheet[CAMPO_PAGAS] = [*(sheet.get(CAMPO_PAGAS) or []), chave][-PAGAS_GUARDADAS:]
        ficha.sheet = sheet
        servico.store.update_character_sheet(ficha)
        novos = _a_mais(antes, list(visao.get("inventario") or []))
        for i, item in enumerate(novos):
            servico.store.mutate_satchel(uid, ficha.id, lambda mochila, i=i, item=item: entregar_na_mochila(mochila, f"{chave}:{i}", item))
        ganhos = [str(g) for g in visao.get("ganhosDaConclusao") or []] + extras
        if guardiao:
            ganhos.append(f"Guardião: {guardiao['item']}")
        resumo = "; ".join(ganho.rstrip(".") for ganho in ganhos or ["nada novo"])
        linha = f"Recompensa de {ficha.name}: {resumo}."
        if visao.get("vida") == 0:
            linha += f" {ficha.name} se recuperou na Guilda. A queda na missão não reduziu os PV da ficha."
        linhas.append(linha)
    return linhas


def _a_mais(antes: list, depois: list) -> list[str]:
    """Os itens que a conclusão somou (a ordem e as repetições contam)."""
    restam = [json.dumps(x, ensure_ascii=False, sort_keys=True) for x in antes]
    novos = []
    for item in depois:
        marca = json.dumps(item, ensure_ascii=False, sort_keys=True)
        if marca in restam:
            restam.remove(marca)
        else:
            novos.append(item)
    return novos


def registrar_derrota(servico, grupo_id: str, fichas: dict, mundo: dict, now: int) -> None:
    """Todos caíram: a derrota vai para o registro de cada herói, com a regra do solo (contrato pode baixar o rank)."""
    from app.turno_etapas import derrota_na_guilda

    for uid, ficha in fichas.items():
        sheet, _queda, mudou = derrota_na_guilda(ficha.sheet or {}, ficha, mundo, f"grupo:{grupo_id}:{uid}", now)
        if mudou:
            ficha.sheet = sheet
            servico.store.update_character_sheet(ficha)
