"""Escala da mesa pelo tamanho do grupo (Fase 4.2+4.4, tabela aprovada do estudo da unificação, §3.3).

Os números do roteiro são de 1 herói. O motor aplica a tabela ao montar o ato, com n = heróis sentados no começo
dele; n não muda no meio do ato. A CD nunca escala, a CA dos inimigos comuns também não, e a CA do chefe sobe no
máximo 2. Num ato com frentes, os comuns usam o número de heróis daquela frente (frente com 1 usa a coluna 1).
O chefe usa a mesa inteira: todos convergem para ele, e os heróis trocam de frente à vontade.
"""

from __future__ import annotations

from app.grupo_comum import MAX_INVOCADOS, _copia

TETO_HEROIS = 8

# Uma linha por dimensão; a posição é o número de heróis (a posição 0 não é usada).
PV_CHEFE = (1.0, 1.0, 1.7, 2.4, 3.2, 4.0, 4.8, 5.6, 6.4)
PV_COMUM = (1.0, 1.0, 1.3, 1.6, 1.9, 2.2, 2.5, 2.8, 3.1)
CAPANGAS_A_MAIS = (0, 0, 0, 1, 2, 3, 4, 5, 6)
DANO_CHEFE = (0, 0, 0, 1, 2, 2, 3, 3, 4)
CA_CHEFE = (0, 0, 0, 1, 1, 1, 2, 2, 2)
PREMIO = (1.0, 1.0, 1.1, 1.2, 1.3, 1.3, 1.3, 1.3, 1.3)

# Capanga padrão, para a missão que não declara o seu. O nome serve em qualquer lugar do Multiverso.
CAPANGA_PADRAO = {"id": "vulto", "nome": "Vulto das Redondezas", "vida": 7, "ca": 12, "ataque": 3, "dado": 6,
                  "qtdDados": 1, "danoMod": 1, "tipoDano": "contundente"}


def coluna(n: int | None) -> int:
    """O número de heróis dentro da tabela (1 a 8)."""
    return max(1, min(TETO_HEROIS, int(n or 1)))


def vida_do_chefe(base: int, n: int) -> int:
    return max(1, round(int(base) * PV_CHEFE[coluna(n)]))


def vida_do_comum(base: int, n: int) -> int:
    return max(1, round(int(base) * PV_COMUM[coluna(n)]))


def teto_de_invocados(n: int | None) -> int:
    """Quantos reforços o chefe invocador chama no ato: 5, e mais 1 por herói além do segundo."""
    return MAX_INVOCADOS + max(0, coluna(n) - 2)


def fator_do_premio(n: int | None) -> float:
    """XP e Runas de cada herói: até 1,30 a partir de 4 heróis. Entra antes do teto diário."""
    return PREMIO[coluna(n)]


def premiar(premio: dict, n: int | None) -> dict:
    fator = fator_do_premio(n)
    if fator == 1.0:
        return premio
    return {**premio, "xp": int(round(int(premio.get("xp") or 0) * fator)),
            "runas": int(round(int(premio.get("runas") or 0) * fator))}


def _ajustar(inimigo: dict, n: int, n_frente: int) -> None:
    base = int(inimigo.get("vida") or 1)
    if inimigo.get("final"):
        c = coluna(n)
        inimigo["vida"] = inimigo["vidaMax"] = vida_do_chefe(base, n)
        if inimigo.get("ca"):
            inimigo["ca"] = int(inimigo["ca"]) + CA_CHEFE[c]
        if DANO_CHEFE[c]:
            from app.engine.acao_inimigos import _dano_mod

            inimigo["danoMod"] = _dano_mod(inimigo) + DANO_CHEFE[c]
        return
    inimigo["vida"] = inimigo["vidaMax"] = vida_do_comum(base, n_frente)


def _capangas(modelo: dict, quantos: int, n_frente: int, frente: str, seq: int) -> list[dict]:
    from app.bestiario import afinidades

    novos = []
    for i in range(1, quantos + 1):
        capanga = {**afinidades(modelo.get("id")), **_copia(modelo)}
        capanga.update(id=f"{modelo.get('id') or 'capanga'}_mesa_{seq + i}", nome=f"{modelo.get('nome')} {seq + i}",
                       ativo=False, escolta=True)
        capanga["vida"] = capanga["vidaMax"] = vida_do_comum(int(modelo.get("vida") or 7), n_frente)
        if frente:
            capanga["frente"] = frente
        novos.append(capanga)
    return novos


def _modelo_do_capanga(comuns: list[dict], declarado: dict | None) -> dict:
    if declarado:
        return dict(declarado)
    if comuns:
        fora = {"frente", "ativo", "vidaMax", "zona", "local"}
        return {k: v for k, v in comuns[0].items() if k not in fora}
    return dict(CAPANGA_PADRAO)


def aplicar(mundo: dict, n: int, por_frente: dict[str, int] | None = None, capanga: dict | None = None) -> None:
    """Escala os inimigos do ato recém-montado e junta os capangas a mais."""
    por_frente = por_frente or {}
    inimigos = [i for i in mundo.get("inimigos") or [] if isinstance(i, dict)]
    if not inimigos:
        return
    comuns_base = [_copia(i) for i in inimigos if not i.get("final") and not i.get("eco")]

    def herois_em(frente: str) -> int:
        return max(1, int(por_frente.get(frente) or 0)) if frente and por_frente else n

    extras: list[dict] = []
    if any(i.get("final") for i in inimigos):
        for frente in (list(por_frente) or [""]):
            da_frente = [i for i in comuns_base if not frente or i.get("frente") == frente]
            m = herois_em(frente)
            extras += _capangas(_modelo_do_capanga(da_frente, capanga), CAPANGAS_A_MAIS[coluna(m)], m, frente, len(extras))
    for inimigo in inimigos:
        if not inimigo.get("eco"):  # o Eco pessoal já nasce um por herói, com a vida pelo nível
            _ajustar(inimigo, n, herois_em(str(inimigo.get("frente") or "")))
    mundo["inimigos"] = [*inimigos, *extras]


def mover_escolta(mundo: dict) -> list[str]:
    """Os capangas a mais entram na luta com o chefe e fogem quando ele cai: nunca seguram o fim da missão."""
    inimigos = mundo.get("inimigos") or []
    escolta = [i for i in inimigos if i.get("escolta") and int(i.get("vida") or 0) > 0 and not i.get("recuou")]
    chefe = next((i for i in inimigos if i.get("final")), None)
    if not escolta or chefe is None:
        return []
    if int(chefe.get("vida") or 0) <= 0 or chefe.get("superado"):
        for capanga in escolta:
            capanga.update(ativo=False, recuou=True)
        return [f"Sem {chefe.get('nome') or 'o chefe'}, quem lutava ao lado foge."]
    parados = [i for i in escolta if not i.get("ativo")]
    if not chefe.get("ativo") or not parados:
        return []
    for capanga in parados:
        capanga.update(ativo=True, zona=capanga.get("zona") or chefe.get("zona") or "corpo",
                       local=chefe.get("local") or mundo.get("local") or "")
    nomes = ", ".join(str(i.get("nome")) for i in parados)
    return [f"{nomes} {'entra' if len(parados) == 1 else 'entram'} na luta ao lado de {chefe.get('nome') or 'o chefe'}."]
