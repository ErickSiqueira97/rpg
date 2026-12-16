"""SRD 5.2.1, Etapa 4: o que as magias trazidas como técnicas pedem ao motor (Lote M1, os truques).

- ``ao_acertar``: condição no alvo que a técnica de ataque acertou (Sopro de Geada, Escárnio, Toque de Bobina)
  ou condições tiradas dele (Fagulha da Vigília).
- ``utilidade``: o efeito das técnicas de utilidade novas: auxílio (Palavra de Rumo, Amparo, Gole de Caldo),
  arma com o atributo da Via (Madeira Firme) e o próximo golpe com o atributo da Via (Golpe Certo).
- ``arma_da_via`` e ``passar_rodada``: o golpe com arma lê o estado que essas duas deixam.
- ``amparo``: o 1d4 guardado para a próxima salvaguarda.
- ``bloqueio``: o que só vale na campanha em grupo.

Estado de cada herói (fica em VITAIS, app/grupo_comum.py): ``armaDaVia``, ``golpeCerto`` e ``amparo``; o dado da
Palavra de Rumo entra em ``dadosBonus``. Na campanha em grupo o auxílio não sai direto: vai para ``auxilios`` no
mundo comum e a rodada entrega ao aliado citado (``entregar_auxilios`` em app/grupo_comum.py).
"""

from __future__ import annotations

from app.engine import condicoes as cond
from app.engine.math import ATTR_NAMES
from app.engine.rng import roll_die


def ao_acertar(efeito: dict, alvo: dict, fonte: str) -> list[str]:
    """Condição posta ou tirada no alvo atingido. Devolve as notas para a linha do ataque."""
    acerto = efeito.get("aoAcertar") or {}
    notas = []
    cid = str(acerto.get("condicao") or "")
    rodadas = int(acerto.get("rodadas") or 1)
    if cid and cond.aplicar(alvo, cid, rodadas, fonte=fonte, magica=True):
        notas.append(f"{cond.nome(cid).lower()} por {rodadas} rodada{'s' if rodadas > 1 else ''}")
    tiradas = [c for c in acerto.get("remove") or [] if cond.tem(alvo, c)]
    for c in tiradas:
        cond.remover(alvo, c)
    if tiradas:
        notas.append("deixa de estar " + " e ".join(cond.nome(c).lower() for c in tiradas))
    return notas


def bloqueio(world: dict, tecnica: dict | None) -> str:
    """Motivo para a técnica não sair agora, antes de gastar PE, ou ""."""
    dados = tecnica or {}
    efeito = dados.get("efeito") or {}
    if efeito.get("auxilio") == "estabilizar" and not world.get("heroiChave"):
        return f"{dados.get('nome', 'Esta técnica')} só vale na campanha em grupo: estabiliza um aliado caído a 0 PV."
    return ""


def utilidade(world: dict, efeito: dict, nome: str, atributo: str, rng, texto: str) -> list[str]:
    """O efeito das utilidades do Lote M1. Técnica sem nenhuma dessas chaves devolve []."""
    if efeito.get("auxilio"):
        return _auxilio(world, efeito, nome, rng, texto)
    rotulo = ATTR_NAMES.get(atributo, atributo)
    if efeito.get("armaDaVia"):
        rodadas, dado = int(efeito.get("rodadas") or 10), int(efeito.get("dado") or 8)
        world["armaDaVia"] = {"atributo": atributo, "dado": dado, "rodadas": rodadas, "fonte": nome}
        return [f"{nome}: por {rodadas} rodadas, a arma corpo a corpo usa {rotulo} e o dado dela vira d{dado}."]
    if efeito.get("golpeCerto"):
        world["golpeCerto"] = {"atributo": atributo, "fonte": nome}
        return [f"{nome}: o próximo ataque com arma usa {rotulo}."]
    return []


def _auxilio(world: dict, efeito: dict, nome: str, rng, texto: str) -> list[str]:
    tipo = str(efeito["auxilio"])
    dado = int(efeito.get("dado") or 4)
    aux = {"tipo": tipo, "dado": dado, "valor": roll_die(rng, dado) if tipo == "amparo" else 0, "fonte": nome}
    chave = world.get("heroiChave")
    if not chave:
        return [f"{nome}: você {aplicar_auxilio(world, aux)}."]
    # Campanha em grupo: a rodada entrega ao herói citado na ação (sem nome, fica com quem usou).
    world["auxilios"] = [*(world.get("auxilios") or []), {**aux, "de": str(chave), "texto": str(texto or "")[:200]}]
    if tipo == "estabilizar":
        return [f"{nome} vai para o aliado caído que você citou (sem nome, o primeiro caído perto de você)."]
    return [f"{nome} vai para o aliado que você citou (sem nome, fica com você)."]


def aplicar_auxilio(heroi: dict, aux: dict) -> str:
    """Põe o auxílio no herói (o próprio, no solo; o citado, no grupo). Devolve o que aconteceu, sem sujeito."""
    tipo, fonte = aux.get("tipo"), str(aux.get("fonte") or "auxílio")
    if tipo == "dado_teste":
        # Um dado desta fonte por vez: usar de novo renova, não acumula.
        pool = [d for d in heroi.get("dadosBonus") or [] if not (isinstance(d, dict) and d.get("fonte") == fonte)]
        heroi["dadosBonus"] = [*pool, {"dado": int(aux.get("dado") or 4), "fonte": fonte}]
        return f"ganha 1d{int(aux.get('dado') or 4)} para somar num teste de perícia que falhar (\"somo o dado de bônus\")"
    if tipo == "amparo":
        valor = int(aux.get("valor") or 1)
        heroi["amparo"] = {"valor": valor, "fonte": fonte}
        return f"guarda +{valor} para a próxima salvaguarda"
    if int(heroi.get("vida") or 0) > 0 or heroi.get("morto"):
        return "não precisa de ajuda: não está caído"
    heroi["morte"] = {"sucessos": 0, "falhas": 0, "estavel": True}
    return "fica estável"


def amparo(world: dict) -> int:
    """O bônus do Amparo guardado, que a próxima salvaguarda gasta (0 sem Amparo)."""
    guardado = world.pop("amparo", None)
    return int(guardado.get("valor") or 0) if isinstance(guardado, dict) else 0


def arma_da_via(world: dict, a, sides: int) -> int:
    """Madeira Firme (corpo a corpo, por rodadas) e Golpe Certo (o próximo golpe): troca o atributo do golpe com
    arma pelo da Via. Devolve o dado da arma (Madeira Firme sobe para d8)."""
    certo = world.get("golpeCerto")
    if isinstance(certo, dict) and sides and certo.get("atributo") in ATTR_NAMES:
        a.ability = certo["atributo"]
        world.pop("golpeCerto")  # gasto só por um golpe com arma (o desarmado não leva)
    firme = world.get("armaDaVia")
    if isinstance(firme, dict) and sides and not a.ranged and firme.get("atributo") in ATTR_NAMES:
        a.ability = firme["atributo"]
        sides = max(sides, int(firme.get("dado") or 8))
    return sides


def passar_rodada(world: dict) -> list[str]:
    """Começo da rodada: Madeira Firme perde uma rodada e se apaga no fim."""
    firme = world.get("armaDaVia")
    if not isinstance(firme, dict):
        return []
    restam = int(firme.get("rodadas") or 0) - 1
    if restam > 0:
        world["armaDaVia"] = {**firme, "rodadas": restam}
        return []
    world.pop("armaDaVia", None)
    return [f"{firme.get('fonte') or 'Madeira Firme'} se desfaz: a arma volta ao normal."]
