"""Escala da mesa pelo tamanho do grupo (Fase 4.2+4.4, tabela aprovada do estudo da unificação, §3.3).

Os números do roteiro são de 1 herói. O motor aplica a tabela ao montar o ato, com n = heróis sentados no começo
dele; n não muda no meio do ato. A CD nunca escala, a CA dos inimigos comuns também não, e a CA do chefe sobe no
máximo 2. Num ato com frentes, os comuns usam o número de heróis daquela frente (frente com 1 usa a coluna 1).
O chefe usa a mesa inteira: todos convergem para ele, e os heróis trocam de frente à vontade.

O eixo NÍVEL (Krampus, decisão do Erick de 22/12; docs/fases/fase-krampus-escala-nivel.md) só liga na mesa que
declara `AtoGrupo.nivel_referencia`: no nível de referência, os números do roteiro; abaixo, o dano desce; acima, sobe
com moderação. O chefe NÃO encolhe (PV, CA e ataque dele ficam na escala por quantidade); os comuns recalibram
inteiros. Junto vem o teto anti-one-shot (`TETO_GOLPE`), que o motor aplica a cada golpe de inimigo.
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

# Eixo nível. Fator de dano (e de PV dos comuns) = (nível + 5) / (referência + 5), entre os limites abaixo.
NIVEL_MAX = 20
FOLGA_NIVEL = 5
FATOR_MIN = 0.3
FATOR_MAX = 1.25
PASSO_CA_COMUM = 3  # 1 de CA (e de ataque) do comum a cada 3 níveis de distância da referência
CA_COMUM_MIN, CA_COMUM_MAX = -5, 2
# Teto anti-one-shot: nenhum golpe de inimigo tira mais que esta fração do PV máximo do alvo (bom senso de D&D:
# dois golpes ainda derrubam, um só não).
TETO_GOLPE = 0.6
QTD_DADOS_MAX = 4  # o motor rola no máximo 4 dados por golpe (acao_inimigos._enemy_turn)
# Faixa baixa (tier 1 do SRD, o mesmo corte de math.attack_bonus_cap): o fator sozinho não basta, porque o dado
# nunca diminui (1d10+2 no nível 1 passa do PV inteiro do herói). Aqui o golpe já NASCE dentro do teto do mais
# fraco esperado (docs/fases/fase-krampus-escala-faixa-baixa.md); o teto em jogo fica só para crítico e exceção.
FAIXA_BAIXA_ATE = 4
DADOS_DO_GOLPE = (4, 6, 8, 10, 12)  # os dados que a mesa 3D tem (static/mesa/geometria.js), sem o d20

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


# --------------------------------------------------------------------------- eixo nível


def nivel_da_mesa(niveis: list[int]) -> int:
    """Média dos níveis sentados com o máximo (a mesa mista não deixa o herói alto passear; o teto segura os
    pequenos), de 1 a 20."""
    vals = [max(1, min(NIVEL_MAX, int(v or 1))) for v in niveis] or [1]
    media = sum(vals) / len(vals)
    return max(1, min(NIVEL_MAX, int(round((media + max(vals)) / 2 + 1e-9))))


def fator_de_nivel(nivel: int, referencia: int) -> float:
    """1,0 no nível de referência; nível 1 com referência 15 = 0,30; nível 20 = 1,25."""
    if not referencia:
        return 1.0
    bruto = (int(nivel) + FOLGA_NIVEL) / (int(referencia) + FOLGA_NIVEL)
    return max(FATOR_MIN, min(FATOR_MAX, bruto))


def passo_do_comum(nivel: int, referencia: int) -> int:
    """Quanto a CA e o ataque do comum andam: (nível − referência) // 3, de −5 a +2."""
    if not referencia:
        return 0
    return max(CA_COMUM_MIN, min(CA_COMUM_MAX, (int(nivel) - int(referencia)) // PASSO_CA_COMUM))


def _media_do_golpe(inimigo: dict) -> float:
    from app.engine.acao_inimigos import _dano_mod

    lados = int(inimigo.get("dado") or 6)
    qtd = max(1, min(QTD_DADOS_MAX, int(inimigo.get("qtdDados") or 1)))
    return qtd * (lados + 1) / 2 + _dano_mod(inimigo)


def _escalar_dano(inimigo: dict, fator: float) -> None:
    """Reescreve qtdDados e danoMod para a média do golpe bater média × fator. O golpe segue rolando dados de
    verdade, e a conta que a mesa mostra (dados + mod) continua honesta."""
    if fator == 1.0:
        return
    lados = int(inimigo.get("dado") or 6)
    qtd = max(1, min(QTD_DADOS_MAX, int(inimigo.get("qtdDados") or 1)))
    alvo = _media_do_golpe(inimigo) * fator
    nova_qtd = max(1, min(QTD_DADOS_MAX, int(round(qtd * fator + 1e-9))))
    inimigo["qtdDados"] = nova_qtd
    inimigo["danoMod"] = int(round(alvo - nova_qtd * (lados + 1) / 2 + 1e-9))


def pv_do_mais_fraco(nivel: int) -> int:
    """PV máximo do herói mais frágil que as regras deixam criar neste nível: a classe de menor dado de vida com o
    Vigor mínimo da compra de pontos, humano (nível 1 = 5, 2 = 8, 3 = 11, 4 = 14)."""
    from app.engine.math import POINT_COST
    from app.engine.sheet import CLASSES, hp_at_level_one, hp_per_level

    classe = min(CLASSES, key=lambda c: CLASSES[c]["dv"])
    vigor = min(POINT_COST)
    nivel = max(1, min(NIVEL_MAX, int(nivel)))
    return hp_at_level_one(classe, vigor) + sum(hp_per_level(classe, vigor, "humano", n) for n in range(2, nivel + 1))


def teto_do_perfil(nivel: int) -> int:
    """O maior golpe (sem crítico, sem resistência) que a ficha de um inimigo pode ter na faixa baixa; 0 acima dela.
    Mesma conta do teto em jogo (limite_do_golpe) sobre o PV do mais fraco esperado: 3, 4, 6, 8."""
    if int(nivel) > FAIXA_BAIXA_ATE:
        return 0
    return max(1, int(pv_do_mais_fraco(nivel) * TETO_GOLPE))


def golpe_maximo(inimigo: dict) -> int:
    """O maior golpe que a ficha rola sem crítico e sem resistência: todos os dados no máximo + o modificador."""
    from app.engine.acao_inimigos import _dano_mod

    qtd = max(1, min(QTD_DADOS_MAX, int(inimigo.get("qtdDados") or 1)))
    return max(1, qtd * int(inimigo.get("dado") or 6) + _dano_mod(inimigo))


def encaixar_no_teto(inimigo: dict, teto: int | None = None) -> None:
    """Põe o golpe dentro do teto do perfil (o dado, a quantidade e o mod), mantendo a média até onde o teto deixa:
    o maior dado da mesa que ainda cabe, 1 dado só. Sem teto (faixa alta, mesa sem a flag): não toca."""
    teto = int(teto if teto is not None else inimigo.get("tetoPerfil") or 0)
    if teto <= 0:
        return
    inimigo["tetoPerfil"] = teto
    if golpe_maximo(inimigo) <= teto:
        return
    media = _media_do_golpe(inimigo)
    lados = int(inimigo.get("dado") or 6)
    # 1 dado de L lados + mod cabe no teto com a média intacta quando L ≤ 2·(teto − média) + 1
    cabem = [d for d in DADOS_DO_GOLPE if d <= lados and d <= 2 * (teto - media) + 1]
    novo = max(cabem) if cabem else min(DADOS_DO_GOLPE)
    inimigo["dado"] = novo
    inimigo["qtdDados"] = 1
    inimigo["danoMod"] = min(int(round(media - (novo + 1) / 2 + 1e-9)), teto - novo)


def nivelar_comum(inimigo: dict, nivel: int, referencia: int) -> None:
    """O comum (o Correntado) recalibra inteiro: dano e PV pelo fator, CA e ataque pelo passo; na faixa baixa o
    golpe nasce dentro do teto do mais fraco."""
    if not referencia or inimigo.get("final") or inimigo.get("nivelado"):
        return
    fator = fator_de_nivel(nivel, referencia)
    passo = passo_do_comum(nivel, referencia)
    _escalar_dano(inimigo, fator)
    encaixar_no_teto(inimigo, teto_do_perfil(nivel))
    vida = max(1, int(round(int(inimigo.get("vida") or 1) * fator + 1e-9)))
    inimigo["vida"] = inimigo["vidaMax"] = vida
    if inimigo.get("ca"):
        inimigo["ca"] = max(8, int(inimigo["ca"]) + passo)
    if inimigo.get("ataque") is not None:
        inimigo["ataque"] = max(1, int(inimigo["ataque"]) + passo)
    inimigo["nivelado"] = True


def nivelar_chefe(inimigo: dict, nivel: int, referencia: int) -> None:
    """O chefe não encolhe: só o dano do golpe anda com o nível (e, na faixa baixa, nasce dentro do teto do mais
    fraco). PV, CA e ataque ficam."""
    if not referencia or not inimigo.get("final") or inimigo.get("nivelado"):
        return
    _escalar_dano(inimigo, fator_de_nivel(nivel, referencia))
    encaixar_no_teto(inimigo, teto_do_perfil(nivel))
    inimigo["nivelado"] = True


def escala_de_nivel(mundo: dict) -> tuple[int, int]:
    """(nível da mesa, referência) guardados no mundo na montagem do ato; (0, 0) na mesa sem o eixo nível."""
    esc = (mundo.get("grupo") or {}).get("escalaNivel") or {}
    return int(esc.get("nivel") or 0), int(esc.get("referencia") or 0)


def nivelar_novo(mundo: dict, inimigo: dict) -> None:
    """Inimigo que entra depois da montagem (invocado, emboscada): a mesma escala de nível do ato."""
    nivel, referencia = escala_de_nivel(mundo)
    if referencia:
        nivelar_chefe(inimigo, nivel, referencia) if inimigo.get("final") else nivelar_comum(inimigo, nivel, referencia)


def aplicar_nivel(mundo: dict, niveis: list[int], referencia: int, teto_golpe: float = 0.0) -> dict:
    """Eixo nível do ato recém-montado (depois da escala por quantidade). Devolve o que entra em mundo["grupo"]
    ({"escalaNivel": ...}; vazio sem referência, e aí não toca em nada). O teto vai no mundo comum, que a visão
    de cada herói copia: vale para todo inimigo da mesa, inclusive os que chegam depois."""
    if teto_golpe:
        mundo["tetoGolpe"] = float(teto_golpe)
    if not referencia:
        return {}
    nivel = nivel_da_mesa(niveis)
    for inimigo in mundo.get("inimigos") or []:
        if isinstance(inimigo, dict) and not inimigo.get("eco"):
            nivelar_chefe(inimigo, nivel, referencia) if inimigo.get("final") else nivelar_comum(inimigo, nivel, referencia)
    return {"escalaNivel": {"nivel": nivel, "referencia": int(referencia), "fator": fator_de_nivel(nivel, referencia)}}


def delta_de_furia(mundo: dict, delta: int) -> int:
    """A Fúria da couraça (±2 no golpe) anda com o mesmo fator do dano, nunca abaixo de 1 em módulo."""
    nivel, referencia = escala_de_nivel(mundo)
    if not referencia or not delta:
        return int(delta)
    escalado = int(round(abs(int(delta)) * fator_de_nivel(nivel, referencia) + 1e-9))
    return max(1, escalado) * (1 if delta > 0 else -1)


def limite_do_golpe(world: dict) -> int | None:
    """O máximo que um golpe de inimigo tira deste herói, ou None sem teto (mesa sem a flag)."""
    fracao = float(world.get("tetoGolpe") or 0)
    if fracao <= 0:
        return None
    return max(1, int(int(world.get("vidaMax") or 1) * fracao))
