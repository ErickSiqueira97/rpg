"""Validador de histórias (missões avulsas e atos de saga): a segunda barreira antes de publicar.

Confere o que o motor precisa para a história ser jogável e o que a docs/referencias/README.md proíbe:
- campos obrigatórios (título, lugar, objetivo, cenas, nível) e os marcos de conclusão, com exatamente um marco
  final e ele por último (cartão 359);
- o rótulo do marco final cita o objeto da decisão (senão o jogador não consegue decidir com palavras);
- o inimigo final, se houver, tem vida e CA dentro da faixa do nível recomendado;
- todo marco aparece no mapa da missão (validar_mapas);
- nenhum termo protegido (app.termos) no texto do roteiro, da bíblia, da saga, das marcas e do elenco.

Rodado pelo teste tests/test_validar_historias.py sobre todos os roteiros.
"""

from __future__ import annotations

import re
import unicodedata

from app.termos import termos_proibidos

NIVEL_MAX = 20


def golpe_maximo(nivel: int) -> int:
    """O maior golpe sem crítico de um herói do nível: 2d6 da arma pesada + o atributo (16, 18 no 4, 20 no 8)."""
    return 12 + (3 if nivel <= 3 else 4 if nivel <= 7 else 5)


def faixa_de_vida(nivel: int) -> tuple[int, int]:
    """Vida aceitável do inimigo final para o nível (antes da escalada, que tem teto no motor). Cartão 365: o piso
    passa do maior golpe do nível, para o chefe nunca cair num golpe só (o Guardião do Farol tinha 8 PV no nível 1)."""
    vmin = max(4 * nivel, golpe_maximo(nivel) + 1)
    return vmin, max(10 * nivel + 2, 2 * vmin)


def faixa_da_cacada(nivel: int) -> tuple[int, int]:
    """Vida da criatura do SRD na Caçada: a faixa da conversão (scripts/srd52_bestiario.py), com régua de luta própria
    (scripts/cacada_lutas.py). O piso do chefe (cartão 365) vale para os chefes de história, não para o bestiário."""
    return 4 * nivel, 10 * nivel + 2


def faixa_de_ca(nivel: int) -> tuple[int, int]:
    return 10, 12 + nivel


def _fold(texto: str) -> str:
    sem = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode("ascii")
    return sem.casefold()


def _textos(valor) -> list[str]:
    """Todo texto dentro de um valor (str, tupla, lista, dict), para a varredura de termos."""
    if isinstance(valor, str):
        return [valor]
    if isinstance(valor, dict):
        return [t for v in valor.values() for t in _textos(v)]
    if isinstance(valor, (list, tuple)):
        return [t for v in valor for t in _textos(v)]
    return []


def _termos(onde: str, *valores) -> list[str]:
    achados = sorted({t for v in valores for texto in _textos(v) for t in termos_proibidos(texto)})
    return [f"{onde}: termo protegido {t}" for t in achados]


def _contrato_de_conclusao(rid: str, marcos) -> list[str]:
    """Cartão 359: os marcos são o contrato de conclusão que a missão leva ao mundo (marcosConclusao), no solo e na
    mesa. Sem eles o motor não tem o que avaliar; a decisão final fecha a lista (o resto precisa vir antes dela)."""
    from app.story import _PALAVRAS_GENERICAS_MARCO

    if not marcos:
        return [f"{rid}: sem marcos de conclusão", f"{rid}: precisa de exatamente um marco final"]
    finais = [m for m in marcos if m[2] == "final"]
    if len(finais) != 1:
        return [f"{rid}: precisa de exatamente um marco final"]
    if marcos[-1] is not finais[0]:
        return [f"{rid}: o marco final não é o último"]
    palavras = [w for w in re.findall(r"\w+", _fold(finais[0][1])) if len(w) >= 4 and w not in _PALAVRAS_GENERICAS_MARCO]
    return [] if palavras else [f"{rid}: o marco final não cita o objeto da decisão"]


def requisitos_da_missao(marcos, atores, caca, opcoes) -> list[str]:
    """409: referências que o motor consulta no progresso, nas escolhas e nas pistas do próprio ator."""
    erros = []
    for i, registro in enumerate(caca):
        pista = registro.get("pista") or {}
        onde = f"caca[{i}].pista"
        if pista.get("tipo") != "sonho" and pista.get("onde") not in marcos:
            erros.append(f"{onde}.onde sem marco {pista.get('onde')!r}")
        condicao = str(pista.get("condicao") or "qualquer")
        tipo, _, alvo = condicao.partition(":")
        if condicao not in ("qualquer", "noite") and not (
                (tipo == "apos_marco" and alvo in marcos) or (tipo == "escolha" and alvo in opcoes)):
            erros.append(f"{onde}.condicao inválida ou sem alvo na missão: {condicao}")
    for ator in atores:
        exige = (ator.get("preparo") or {}).get("exige")
        if exige and exige not in marcos:
            erros.append(f"{ator.get('id')}.preparo.exige aponta para marco ausente {exige}")
        erros.extend(_requisitos_sociais(ator, marcos))
    return erros


def _requisitos_sociais(ator, marcos) -> list[str]:
    from app.engine.chefe import rotas_da_superacao

    erros = []
    pistas = {p["id"] for p in ator.get("pistas") or ()}
    for i, rota in enumerate(rotas_da_superacao(ator.get("superacao") or {})):
        regra = rota.get("exige", {"revelado": True})
        onde = f"{ator.get('id')}.superacao[{i}].exige"
        if not isinstance(regra, dict) or not any(regra.values()) or set(regra) - {"revelado", "marco", "pistas"}:
            erros.append(f"{onde} inválido")
            continue
        if regra.get("marco") and regra["marco"] not in marcos:
            erros.append(f"{onde} aponta para marco ausente {regra['marco']}")
        for pista in regra.get("pistas") or ():
            if pista not in pistas:
                erros.append(f"{onde} aponta para pista ausente neste ator: {pista}")
    return erros


def validar_roteiro(script) -> list[str]:
    rid = getattr(script, "id", "") or "?"
    erros = []
    for campo in ("id", "title", "place", "objective"):
        if not str(getattr(script, campo, "") or "").strip():
            erros.append(f"{rid}: sem {campo}")
    if not getattr(script, "beats", ()):
        erros.append(f"{rid}: sem cenas")
    nivel = int(getattr(script, "recommended_level", 0) or 0)
    if not 1 <= nivel <= NIVEL_MAX:
        erros.append(f"{rid}: nível recomendado fora de 1 a {NIVEL_MAX}")
    erros += _contrato_de_conclusao(rid, script.markers)
    chaves = [m[0] for m in script.markers]
    from app.escolhas import da_missao

    escolha = da_missao({"roteiroId": rid}) or {}
    if escolha.get("marco") and escolha["marco"] not in chaves:
        erros.append(f"{rid}: escolha presa a marco ausente {escolha['marco']}")
    opcoes = {o["id"] for o in escolha.get("opcoes", ())}
    erros += [f"{rid}: {e}" for e in requisitos_da_missao(set(chaves), script.atores, script.caca, opcoes)]
    if len(chaves) != len(set(chaves)):
        erros.append(f"{rid}: marcos repetidos")
    inimigo = getattr(script, "final_enemy", None)
    if inimigo:
        _, nome, vida, ca = inimigo
        from app.cacada import PREFIXO_INIMIGO

        da_cacada = str(inimigo[0]).startswith(PREFIXO_INIMIGO)  # criatura do bestiário, não chefe de história
        vmin, vmax = (faixa_da_cacada if da_cacada else faixa_de_vida)(max(nivel, 1))
        cmin, cmax = faixa_de_ca(max(nivel, 1))
        if not vmin <= int(vida) <= vmax:
            erros.append(f"{rid}: {nome} com vida {vida} fora da faixa {vmin} a {vmax} do nível {nivel}")
        if not cmin <= int(ca) <= cmax:
            erros.append(f"{rid}: {nome} com CA {ca} fora da faixa {cmin} a {cmax} do nível {nivel}")
        if not any(m[2] == "inimigo" for m in script.markers):
            erros.append(f"{rid}: tem inimigo final mas nenhum marco de inimigo")
    erros += _termos(rid, script.title, script.place, script.objective, script.beats, script.markers,
                     list(script.atores or ()), list(script.objetos or ()), script.abertura, script.lore,
                     inimigo[1] if inimigo else "")
    return erros


def validar_saga(saga) -> list[str]:
    erros = []
    numeros = [a.numero for a in saga.atos]
    if numeros != list(range(1, len(numeros) + 1)):
        erros.append(f"{saga.id}: atos fora de ordem")
    elenco = {eid for eid, _ in saga.elenco}
    grupos = {gid for gid, _ in (getattr(saga, "grupos", None) or ())}
    for ato in saga.atos:
        onde = f"{saga.id} ato {ato.numero}"
        for eid in ato.elenco:
            if eid not in elenco:
                erros.append(f"{onde}: elenco desconhecido {eid}")
        for marca in ato.marcas:
            for g in (marca.get("reputacao") or {}):
                if grupos and g not in grupos:
                    erros.append(f"{onde}: marca {marca['id']} com grupo desconhecido {g}")
            for eid in (marca.get("relacoes") or {}):
                if eid not in elenco:
                    erros.append(f"{onde}: marca {marca['id']} com elenco desconhecido {eid}")
            if marca.get("texto"):
                try:
                    re.compile(marca["texto"])
                except re.error:
                    erros.append(f"{onde}: marca {marca['id']} com expressão inválida")
        erros += _termos(onde, ato.titulo, ato.marcas, ato.entrada)
    erros += _termos(saga.id, saga.titulo, saga.premissa, saga.lore, saga.elenco, getattr(saga, "grupos", ()) or ())
    return erros


def validar_historias() -> list[str]:
    """Todos os roteiros, todas as sagas e os mapas. Lista vazia = pronto para publicar."""
    from app.engine.prova import PROVA
    from app.mapas import validar_mapas
    from app.missions import CATALOG
    from app.sagas import ATOS, SAGAS

    erros = []
    for script in [*CATALOG.values(), *ATOS.values(), PROVA]:
        erros += validar_roteiro(script)
    for saga in SAGAS.values():
        erros += validar_saga(saga)
    erros += validar_mapas()
    return erros
