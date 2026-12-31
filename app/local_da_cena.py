"""Cartão 326 (D7, playtest do Quati na Cicatriz do Multiverso): o cabeçalho dizia "Cais" e a narração, salinas.

O <estado> do narrador traz o `local` para onde a prosa levou o herói. O motor só aceita esse local com movimento
declarado pelo jogador (ou com evento do motor no turno) e nunca quando ele mesmo já trocou a cena (`mover_por_texto`;
na chamada única a prosa é escrita antes disso). Recusado, o local era descartado em silêncio e a prosa ficava como
veio: o cabeçalho (`mundo.local`) num ponto do mapa e o texto em outro.

Aqui a recusa vira problema da cena, como as outras contradições da memória: o turno pede uma reescrita e, sem ela,
fica a narração segura do motor. Só acusa quando os dois lugares são pontos diferentes do mapa da missão — o mesmo
ponto com outro nome ("o balcão da taberna" no Cais) e lugar fora do mapa não são contradição que dê para provar.
"""

from __future__ import annotations

import re


def local_recusado(world: dict, patch: dict, texto_jogador: str, *, abertura: bool, progresso: dict | None) -> list[str]:
    """A frase do problema quando a narração levou o herói a outro ponto do mapa sem o motor aceitar; senão, nada."""
    from app.engine.resolve import MOVE_WORDS
    from app.mapas import ponto_do_local
    from app.story import _fold_text, e_a_regiao, local_aceito

    local = str((patch or {}).get("local") or "").strip()
    atual = str(world.get("local") or world.get("lugar") or "")
    roteiro = str(world.get("roteiroId") or "")
    if abertura or not local or not roteiro or e_a_regiao(world, local):
        return []
    movido = re.search(MOVE_WORDS, _fold_text(texto_jogador or "")) is not None
    if local_aceito(world, local, moved=movido, progresso=progresso):
        return []
    destino, aqui = ponto_do_local(roteiro, local), ponto_do_local(roteiro, atual)
    if not destino or not aqui or destino["id"] == aqui["id"]:
        return []
    return [f"LOCAL: a narração leva você a {local}, mas você continua em {atual}. Conte a cena em {atual}; "
            "o lugar só muda quando o jogador vai para outro."]
