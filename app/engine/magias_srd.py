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

Lote M2 (círculo 1), na segunda metade do arquivo:
- ``ajustar_tecnica``: dados próprios da magia (``dados``, ``fixo``), ``nuncaErra`` e o tipo dito pelo herói.
- Estados do herói (também em VITAIS): ``bencao``, ``marcaAlvo``, ``halo``, ``coragem``, ``companheiro``,
  ``casacaTinta``, ``tregua`` e ``proximoGolpe``. Quem lê: ``somar_ataque``, ``bonus_salvaguarda``, ``ca_magica``,
  ``halo_ca``, ``tregua``, ``no_acerto_arma``, ``marca_no_acerto`` e ``passar_rodada``.
- No inimigo: ``penalidade`` (Agourado, Peso no Ombro) e ``dano_continuo`` (``danoContinuo``: Selo no Golpe e
  Golpe de Espinho), rolado no fim da vez dele.
- ``revide``: a reação Revide do Rancor.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable

from app.frases import plural
from app.engine import condicoes as cond
from app.engine.combat import DANO_NOMES
from app.engine.math import ATTR_NAMES
from app.engine.rng import anotar, roll_d20, roll_die, roller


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
    if efeito.get("marca") and not _inimigos_de_pe(world):
        return f"{dados.get('nome', 'Esta técnica')} só vale em combate: marca um inimigo."
    return ""


def utilidade(world: dict, efeito: dict, nome: str, atributo: str, rng, texto: str, *, mod: int = 0,
              cd: int = 0) -> list[str]:
    """O efeito das utilidades dos Lotes M1 a M4. Técnica sem nenhuma dessas chaves devolve []."""
    from app.engine import magias_m3, magias_m4

    do_m4 = magias_m4.utilidade(world, efeito, nome, atributo, rng, texto, mod=mod, cd=cd)
    if do_m4 is not None:
        return do_m4
    do_m3 = magias_m3.utilidade(world, efeito, nome, atributo, rng, texto, mod=mod, cd=cd)
    if do_m3 is not None:
        return do_m3
    if efeito.get("auxilio"):
        return _auxilio(world, efeito, nome, rng, texto, mod)
    estado = next((chave for chave in _ESTADOS if efeito.get(chave)), "")
    if estado:
        return _ESTADOS[estado](world, efeito[estado], nome, mod=mod, cd=cd, texto=texto)
    rotulo = ATTR_NAMES.get(atributo, atributo)
    if efeito.get("armaDaVia"):
        rodadas, dado = int(efeito.get("rodadas") or 10), int(efeito.get("dado") or 8)
        world["armaDaVia"] = {"atributo": atributo, "dado": dado, "rodadas": rodadas, "fonte": nome}
        return [f"{nome}: por {plural(rodadas, 'rodada', 'rodadas')}, a arma corpo a corpo usa {rotulo} e o dado dela vira d{dado}."]
    if efeito.get("golpeCerto"):
        world["golpeCerto"] = {"atributo": atributo, "fonte": nome}
        return [f"{nome}: o próximo ataque com arma usa {rotulo}."]
    return []


_DESTINO_NO_GRUPO = {
    "estabilizar": "vai para o aliado caído que você citou (sem nome, o primeiro caído perto de você)",
    "cura_frente": "alimenta você e cada aliado na mesma frente",
    "cura": "vai para o aliado que você citou, mesmo caído (sem nome, fica com você)",
    # Lote M3
    "animo": "vai para você e até 2 aliados que você citou (sem nome, os 2 primeiros na mesma frente)",
    "cura_roda": "cura você e até 2 aliados que você citou (sem nome, os 2 primeiros na mesma frente)",
    "sereno": "acalma você e cada aliado na mesma frente",
    # Lote M4
    "revive": "vai para o aliado caído que você citou (sem nome, o primeiro caído perto de você)",
}


def _auxilio(world: dict, efeito: dict, nome: str, rng, texto: str, mod: int = 0) -> list[str]:
    tipo = str(efeito["auxilio"])
    dado = int(efeito.get("dado") or 4)
    aux = {"tipo": tipo, "dado": dado, "valor": _valor_do_auxilio(efeito, rng, mod), "fonte": nome}
    if tipo in _CURAS and efeito.get("dados"):
        qtd, lados = efeito["dados"]
        aux["maximo"] = int(qtd) * int(lados) + (mod if tipo in {"cura", "cura_roda"} else 0)  # Fio de Esperança
    chave = world.get("heroiChave")
    if not chave:
        return [f"{nome}: você {aplicar_auxilio(world, aux)}."]
    # Campanha em grupo: a rodada entrega ao herói citado na ação (sem nome, fica com quem usou).
    world["auxilios"] = [*(world.get("auxilios") or []), {**aux, "de": str(chave), "texto": str(texto or "")[:200]}]
    destino = _DESTINO_NO_GRUPO.get(tipo, "vai para o aliado que você citou (sem nome, fica com você)")
    return [f"{nome} {destino}."]


def _valor_do_auxilio(efeito: dict, rng, mod: int) -> int:
    """O número rolado na hora: o d4 do Amparo e a cura (dados da magia + mod; as Bagas não somam o mod)."""
    tipo = efeito["auxilio"]
    if efeito.get("valor"):
        return int(efeito["valor"])  # Caldo de Ânimo: PV temporários fixos
    if tipo == "amparo":
        return roll_die(rng, int(efeito.get("dado") or 4))
    qtd, lados = efeito.get("dados") or (0, 4)
    rolado = sum(roll_die(rng, int(lados)) for _ in range(int(qtd)))
    return max(1, rolado + (mod if tipo in {"cura", "cura_roda"} else 0)) if qtd else 0


_CURAS = {"cura", "cura_frente", "cura_roda"}


def aplicar_auxilio(heroi: dict, aux: dict) -> str:
    """Põe o auxílio no herói (o próprio, no solo; o citado, no grupo). Devolve o que aconteceu, sem sujeito."""
    from app.engine import magias_m3, magias_m4

    tipo, fonte = aux.get("tipo"), str(aux.get("fonte") or "auxílio")
    if tipo in _CURAS and aux.get("maximo") and magias_m4.cura_maxima(heroi):
        aux = {**aux, "valor": max(int(aux.get("valor") or 0), int(aux["maximo"]))}  # Fio de Esperança (Lote M4)
    do_m4 = magias_m4.aplicar(heroi, aux)  # Lote M4: Sopro de Volta, Desfazer o Nó, Forro Isolante, estados da frente
    if do_m4:
        return do_m4
    do_m3 = magias_m3.aplicar(heroi, aux)  # Lote M3: Caldo de Ânimo, Roda de Cura, Chá de Alívio, Laço de Guarda...
    if do_m3:
        return do_m3
    if tipo == "dado_teste":
        # Um dado desta fonte por vez: usar de novo renova, não acumula.
        pool = [d for d in heroi.get("dadosBonus") or [] if not (isinstance(d, dict) and d.get("fonte") == fonte)]
        heroi["dadosBonus"] = [*pool, {"dado": int(aux.get("dado") or 4), "fonte": fonte}]
        return f"ganha 1d{int(aux.get('dado') or 4)} para somar num teste de perícia que falhar (\"somo o dado de bônus\")"
    if tipo == "amparo":
        valor = int(aux.get("valor") or 1)
        heroi["amparo"] = {"valor": valor, "fonte": fonte}
        return f"guarda +{valor} para a próxima resistência"
    if tipo in {"cura", "cura_frente"}:
        return _curar(heroi, int(aux.get("valor") or 1))
    if tipo == "bencao":
        heroi["bencao"] = {"dado": int(aux.get("dado") or 4), "rodadas": int(aux.get("rodadas") or 10), "fonte": fonte}
        return f"ganha +1d{int(aux.get('dado') or 4)} nos ataques e nas resistências"
    if int(heroi.get("vida") or 0) > 0 or heroi.get("morto"):
        return "não precisa de ajuda: não está caído"
    heroi["morte"] = {"sucessos": 0, "falhas": 0, "estavel": True}
    return "fica estável"


def _curar(heroi: dict, valor: int) -> str:
    """Cura de magia: levanta quem está caído a 0 PV (sem Inconsciente e Caído, testes contra a morte zerados)."""
    if heroi.get("morto"):
        return "não pode mais ser curado"
    bloqueio = cond.cura_bloqueada(heroi)
    if bloqueio:
        return f"está {cond.nome(bloqueio).lower()}: a cura não pega"
    antes = max(0, int(heroi.get("vida") or 0))
    maximo = max(1, int(heroi.get("vidaMax") or antes or 1))
    heroi["vida"] = min(maximo, antes + valor)
    if antes > 0:
        return f"recupera {heroi['vida'] - antes} PV (vida {heroi['vida']}/{maximo})"
    heroi["condicoes"] = [c for c in heroi.get("condicoes") or [] if c not in {"inconsciente", "caido"}]
    heroi["morte"] = {"sucessos": 0, "falhas": 0, "estavel": False}
    heroi.pop("caiuA0", None)
    return f"se levanta com {heroi['vida']} PV (vida {heroi['vida']}/{maximo})"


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


# Começo da rodada: cada estado perde uma rodada; o que chega a zero se desfaz com esta linha.
_FIM_DO_ESTADO = {
    "armaDaVia": "se desfaz: a arma volta ao normal",
    "bencao": "se apaga",
    "halo": "se apaga",
    "coragem": "se apaga",
    "marcaAlvo": "se desfaz",
    "companheiro": "vai embora: o bichinho some",
}


def passar_rodada(world: dict) -> list[str]:
    """Começo da rodada: Madeira Firme e os estados do Lote M2 perdem uma rodada e se apagam no fim (os do Lote M3
    estão em app/engine/magias_m3.py)."""
    from app.engine import magias_m3, magias_m4

    linhas = [*_coragem_da_rodada(world), *_companheiro_aponta(world), *magias_m3.passar_rodada(world),
              *magias_m4.passar_rodada(world)]
    for chave, fim in _FIM_DO_ESTADO.items():
        estado = world.get(chave)
        if not isinstance(estado, dict):
            continue
        restam = int(estado.get("rodadas") or 0) - 1
        if restam > 0:
            world[chave] = {**estado, "rodadas": restam}
            continue
        world.pop(chave, None)
        linhas.append(f"{estado.get('fonte') or 'O efeito'} {fim}.")
    return linhas


# ------------------------------------------------------------------------------------------- Lote M2 (círculo 1)

def _fold(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(texto).casefold()) if not unicodedata.combining(c))


def _chave(inimigo: dict) -> str:
    return _fold(str(inimigo.get("id") or inimigo.get("nome") or ""))


def _inimigos_de_pe(world: dict) -> list[dict]:
    from app.engine.acao_comum import _active_enemies

    return _active_enemies(world)


def _fonte(world: dict) -> str:
    return str(world.get("heroiChave") or "heroi")


# Palavras que o herói usa para dizer o tipo da Esfera Furta-Cor.
_TIPOS_DITOS = {"fogo": "fogo", "frio": "frio", "gelo": "frio", "acido": "acido", "eletrico": "eletrico",
                "eletrica": "eletrico", "raio": "eletrico", "veneno": "veneno", "trovao": "trovao"}


def tipo_escolhido(efeito: dict, texto: str, padrao: str) -> str:
    """Esfera Furta-Cor: o primeiro tipo da lista que o herói disse na ação. Sem dizer, o tipo da técnica."""
    opcoes = efeito.get("tipoEscolhido") or []
    ditos = (_TIPOS_DITOS.get(palavra, "") for palavra in re.findall(r"\w+", _fold(texto)))
    return next((tipo for tipo in ditos if tipo in opcoes), padrao)


def ajustar_tecnica(t, texto: str) -> None:
    """Os números próprios da magia no lugar dos d6 do círculo: ``dados`` [quantidade, lados], ``fixo`` no lugar do
    modificador, ``nuncaErra`` e o tipo de dano dito pelo herói. Sem essas chaves, nada muda."""
    from app.engine import magias_m3

    magias_m3.ajustar(t, texto)  # Lote M3: Véu nos Olhos troca a condição pela que o herói disse
    efeito = t.efeito
    qtd, lados = efeito.get("dados") or (0, 6)
    t.dados_proprios, t.lados = int(qtd), int(lados)
    t.fixo_base = t.mod if efeito.get("fixo") is None else int(efeito["fixo"])
    t.nunca_erra = bool(efeito.get("nuncaErra"))
    t.dmg_type = tipo_escolhido(efeito, texto, t.dmg_type)


def somar_ataque(world: dict, origem: str) -> tuple[int, list[str]]:
    """Bênção do Lume e Bicho Companheiro: +1d4 cada no ataque. Devolve (soma, notas)."""
    total, notas = 0, []
    for chave, rotulo in (("bencao", "bênção"), ("companheiro", "bicho")):
        estado = world.get(chave)
        if not isinstance(estado, dict):
            continue
        anotar(f"{origem}|{chave}", nome=str(estado.get("fonte") or rotulo))
        valor = roll_die(roller(f"{origem}|{chave}"), int(estado.get("dado") or 4))
        total += valor
        notas.append(f"{rotulo} +{valor}")
    return total, notas


def _dado_contado(alvo: dict, chave: str, dado: int, origem: str) -> int:
    """Um dado rolado sem semente da ação (salvaguardas): a semente leva um contador guardado no alvo."""
    contagem = int(alvo.get("_dadosMagia") or 0) + 1
    alvo["_dadosMagia"] = contagem
    return roll_die(roller(f"{origem}|{chave}|{contagem}"), dado)


def bonus_salvaguarda(world: dict) -> int:
    """O que soma na salvaguarda do herói: o Amparo guardado (gasto aqui) e o 1d4 da Bênção do Lume."""
    bencao = world.get("bencao")
    extra = _dado_contado(world, "bencao", int(bencao.get("dado") or 4), "salva") if isinstance(bencao, dict) else 0
    return amparo(world) + extra


def penalidade(alvo: dict, origem: str = "") -> tuple[int, list[str]]:
    """Agourado (Peso no Ombro): tira 1d4 do ataque ou da salvaguarda. Devolve (valor, notas)."""
    if not cond.tem(alvo, "agourado"):
        return 0, []
    dado = int(cond.CONDICOES["agourado"]["penalidade"])
    valor = roll_die(roller(origem), dado) if origem else _dado_contado(alvo, "agouro", dado, _chave(alvo))
    return valor, [f"agourado -{valor}"]


def halo_ca(world: dict) -> int:
    """Halo de Guarda: +2 na CA (entra no bônus temporário, que tem teto +2)."""
    halo = world.get("halo")
    return int(halo.get("ca") or 2) if isinstance(halo, dict) else 0


def ca_magica(world: dict, base: int, texto: str, agi: int, armadura) -> tuple[int, str]:
    """Casaca de Tinta: sem armadura vestida, a base vira 13 + Agilidade quando é melhor."""
    casaca = world.get("casacaTinta")
    if isinstance(casaca, dict) and not armadura and 13 + agi > base:
        return 13 + agi, f"Casaca de Tinta 13 + Agilidade {agi:+d}"
    return base, texto


def tregua(world: dict, inimigo: dict, origem: str) -> str:
    """Trégua: quem vai atacar faz salvaguarda de Essência; falhou, perde o golpe. Devolve a linha, ou ""."""
    dados = world.get("tregua")
    if not isinstance(dados, dict):
        return ""
    from app.engine import antimagia
    from app.engine.combat import enemy_save_bonus

    nome = str(inimigo.get("nome") or "O inimigo")
    anotar(origem, nome=nome)
    _dados, usado, _modo = roll_d20(roller(origem), antimagia.resiste_tecnica(inimigo), False)
    bonus = enemy_save_bonus(inimigo, "essencia")
    cd = int(dados.get("cd") or 12)
    if usado + bonus >= cd:
        return ""
    return (f"🕊️ {nome}: Essência {usado} + {bonus} = {usado + bonus} contra CD {cd}, falha e baixa a arma "
            f"({dados.get('fonte') or 'Trégua'}).")


def hostil(world: dict, tecnica: dict | None) -> list[str]:
    """Técnica contra inimigos (área ou condição): a Trégua acaba, e a área com concentração começa a concentração."""
    from app.engine import concentracao

    world.pop("tregua", None)
    dados = tecnica or {}
    # A zona que fere (Lote M3), a zona que prende e a Parede de Vento (Lote M4) concentram como a área que prende.
    if not concentracao.pede(str(dados.get("id") or "")):
        return []
    return concentracao.iniciar(world, dados, _fonte(world))


def condicoes_extras(alvo: dict, efeito: dict, rodadas: int, cd: int, fonte: str) -> str:
    """Gás do Riso: as condições de ``tambem`` vêm junto da principal. Devolve " e caído" para a linha."""
    postas = [c for c in efeito.get("tambem") or [] if cond.aplicar(alvo, c, rodadas, cd=cd if efeito.get("sair") else 0,
                                                                         salvar=str(efeito.get("sair") or ""), fonte=fonte,
                                                                         magica=True)]
    return "".join(f" e {cond.nome(c).lower()}" for c in postas)


# ---- o próximo golpe com arma e a marca

def _marca(world: dict, alvo: dict, rolar) -> tuple[int, list[str]]:
    """Mau-Olhado: +1d6 necrótico em cada acerto seu no inimigo marcado."""
    from app.engine.combat import apply_resistance

    marca = world.get("marcaAlvo")
    if not isinstance(marca, dict) or marca.get("alvo") != _chave(alvo):
        return 0, []
    tipo = str(marca.get("tipo") or "necrotico")
    dano = apply_resistance(rolar(int(marca.get("dado") or 6)), tipo, alvo)
    return dano, [f"{marca.get('fonte') or 'marca'} +{dano} {DANO_NOMES.get(tipo, tipo)}"]


def marca_no_acerto(world: dict, alvo: dict, rolar) -> list[str]:
    """A marca num acerto de técnica: já tira a vida do alvo e devolve a nota."""
    dano, notas = _marca(world, alvo, rolar)
    alvo["vida"] = max(0, int(alvo.get("vida") or 0) - dano)
    return notas


def _salvou(alvo: dict, golpe: dict, rolar) -> bool:
    from app.engine.combat import enemy_save_bonus

    if not golpe.get("salvar"):
        return False  # Golpe Aceso (Lote M3): o alvo brilha sem salvaguarda
    return rolar(20) + enemy_save_bonus(alvo, str(golpe.get("salvar") or "forca")) >= int(golpe.get("cd") or 12)


def _efeitos_do_golpe(golpe: dict, alvo: dict, rolar, fonte: str) -> list[str]:
    """Condição e dano por rodada que o golpe marcado deixa (Selo no Golpe, Golpe de Espinho)."""
    notas = []
    cid = str(golpe.get("condicao") or "")
    if cid and int(alvo.get("vida") or 0) > 0 and not _salvou(alvo, golpe, rolar):
        cond.aplicar(alvo, cid, 10, cd=int(golpe.get("cd") or 12), salvar=str(golpe.get("salvar") or ""), fonte=fonte,
                     magica=True)
        notas.append(cond.nome(cid).lower())
    arde = golpe.get("arde")
    preso = str((arde or {}).get("preso") or "")
    if arde and int(alvo.get("vida") or 0) > 0 and (not preso or cond.tem(alvo, preso)):
        alvo["danoContinuo"] = {**arde, "cd": int(golpe.get("cd") or 12), "fonte": str(golpe.get("fonte") or "")}
        notas.append(f"1d{int(arde.get('dado') or 6)} de {arde.get('tipo')} por rodada")
    return notas


def no_acerto_arma(world: dict, alvo: dict, critico: bool, rolar) -> tuple[int, list[str], list[str]]:
    """Acerto com arma: o golpe marcado (gasto aqui) e a marca do Mau-Olhado. Devolve (dano, rótulos, notas)."""
    from app.engine.combat import apply_resistance
    from app.engine.itens_golpe import tipo_criatura

    from app.engine import magias_m3, magias_m4

    dano_marca, notas = _marca(world, alvo, rolar)
    crescido, notas_tamanho = magias_m3.dano_arma(world, rolar)  # Tamanho Trocado (Lote M3)
    praga, notas_praga = magias_m4.dano_praga(world, alvo, rolar, critico)  # Praga Rogada (Lote M4)
    dano_marca += crescido + praga
    notas = [*notas_tamanho, *notas_praga, *notas]
    golpe = world.pop("proximoGolpe", None)
    if not isinstance(golpe, dict):
        return dano_marca, [], notas
    qtd, lados = golpe.get("dados") or (0, 6)
    qtd = (int(qtd) + int(tipo_criatura(alvo) in (golpe.get("contra") or ()))) * (2 if critico else 1)
    tipo = str(golpe.get("tipo") or "")
    dano = apply_resistance(sum(rolar(int(lados)) for _ in range(qtd)), tipo, alvo) if qtd else 0
    rotulos = [f"{golpe.get('fonte')} +{dano} {DANO_NOMES.get(tipo, tipo)}"] if qtd else [str(golpe.get("fonte") or "")]
    notas = [*_efeitos_do_golpe(golpe, alvo, rolar, _fonte(world)), *notas]
    return dano + dano_marca, rotulos, notas


_EMOJI_ARDE = {"fogo": "🔥", "acido": "🧪", "psiquico": "🧠"}


def dano_continuo(inimigo: dict, origem: str) -> list[str]:
    """Fim da vez do inimigo: o dano por rodada do golpe marcado. O do Selo acaba com a salvaguarda; o do Espinho,
    quando ele sai do Contido. Lote M3: ``qtd`` dados de cada vez e ``rodadas`` contadas (Chapa em Brasa, Corrosão,
    Agulha na Mente)."""
    from app.engine.combat import apply_resistance, enemy_save_bonus

    arde = inimigo.get("danoContinuo")
    preso = str((arde or {}).get("preso") or "") if isinstance(arde, dict) else ""
    if not isinstance(arde, dict) or int(inimigo.get("vida") or 0) <= 0 or (preso and not cond.tem(inimigo, preso)):
        inimigo.pop("danoContinuo", None)
        return []
    nome, tipo = str(inimigo.get("nome") or "O inimigo"), str(arde.get("tipo") or "fogo")
    anotar(origem, nome=nome)
    rng = roller(origem)
    dano = apply_resistance(sum(roll_die(rng, int(arde.get("dado") or 6)) for _ in range(int(arde.get("qtd") or 1))), tipo,
                            inimigo)
    inimigo["vida"] = max(0, int(inimigo.get("vida") or 0) - dano)
    linha = f"{_EMOJI_ARDE.get(tipo, '🌿')} {nome} leva {dano} {DANO_NOMES.get(tipo, tipo)} ({arde.get('fonte') or 'efeito'})."
    linha += _contar_arde(inimigo, arde)
    salvar = str(arde.get("salvar") or "")
    if not salvar or inimigo["vida"] <= 0 or "danoContinuo" not in inimigo:
        return [linha]
    _dados, usado, _modo = roll_d20(rng, False, False)
    total = usado + enemy_save_bonus(inimigo, salvar)
    if total >= int(arde.get("cd") or 12):
        inimigo.pop("danoContinuo", None)
        linha += f" {ATTR_NAMES.get(salvar, salvar)} {total}: {'o fogo' if tipo == 'fogo' else 'o efeito'} se apaga."
    return [linha]


def _contar_arde(inimigo: dict, arde: dict) -> str:
    """O dano por rodada com ``rodadas`` perde uma; na última, acaba (e leva a condição que ele trazia)."""
    if not arde.get("rodadas"):
        return ""
    restam = int(arde["rodadas"]) - 1
    if restam > 0:
        inimigo["danoContinuo"] = {**arde, "rodadas": restam}
        return ""
    inimigo.pop("danoContinuo", None)
    if arde.get("condicao"):
        cond.remover(inimigo, str(arde["condicao"]))
    return " O efeito acaba."


def revide(inimigo: dict, cd: int, nome: str, origem: str) -> list[str]:
    """Revide do Rancor: 2d10 de fogo em quem feriu o herói; Agilidade reduz à metade."""
    from app.engine.combat import apply_resistance, enemy_save_bonus

    anotar(origem, nome=nome)
    rng = roller(origem)
    bruto = roll_die(rng, 10) + roll_die(rng, 10)
    _dados, usado, _modo = roll_d20(rng, False, False)
    total = usado + enemy_save_bonus(inimigo, "agilidade")
    salvou = total >= cd
    dano = apply_resistance(bruto // 2 if salvou else bruto, "fogo", inimigo)
    inimigo["vida"] = max(0, int(inimigo.get("vida") or 0) - dano)
    quem = str(inimigo.get("nome") or "o inimigo")
    return [f"↺ Reação: {nome}: chamas devolvem o golpe a {quem} (Agilidade {total} contra CD {cd}, "
            f"{'metade' if salvou else 'cheio'}) · {dano} fogo."]


# ---- os estados que as utilidades do Lote M2 deixam no herói

def _bencao(world: dict, dados: dict, nome: str, **_kw) -> list[str]:
    dado, rodadas = int(dados.get("dado") or 4), int(dados.get("rodadas") or 10)
    world["bencao"] = {"dado": dado, "rodadas": rodadas, "fonte": nome}
    linhas = [f"{nome}: +1d{dado} nos ataques e nas resistências por {plural(rodadas, 'rodada', 'rodadas')}."]
    chave = world.get("heroiChave")
    if chave:
        world["auxilios"] = [*(world.get("auxilios") or []),
                             {"tipo": "bencao", "dado": dado, "rodadas": rodadas, "aliados": int(dados.get("aliados") or 2),
                              "fonte": nome, "de": str(chave), "texto": str(_kw.get("texto") or "")[:200]}]
        linhas.append(f"{nome} também pousa em até {int(dados.get('aliados') or 2)} aliados que você citou.")
    return linhas


def _marca_alvo(world: dict, dados: dict, nome: str, texto: str = "", **_kw) -> list[str]:
    inimigos = _inimigos_de_pe(world)
    dito = _fold(texto)
    alvo = next((i for i in inimigos if _fold(str(i.get("nome") or "")) and _fold(str(i.get("nome"))) in dito), inimigos[0])
    world["marcaAlvo"] = {"alvo": _chave(alvo), "nome": str(alvo.get("nome") or "o inimigo"), "dado": int(dados.get("dado") or 6),
                          "tipo": str(dados.get("tipo") or "necrotico"), "rodadas": int(dados.get("rodadas") or 10), "fonte": nome}
    return [f"{nome}: {alvo.get('nome') or 'o inimigo'} fica marcado; cada acerto seu nele soma "
            f"1d{int(dados.get('dado') or 6)} {DANO_NOMES.get(world['marcaAlvo']['tipo'], world['marcaAlvo']['tipo'])}."]


def _halo(world: dict, dados: dict, nome: str, **_kw) -> list[str]:
    world["halo"] = {"ca": int(dados.get("ca") or 2), "rodadas": int(dados.get("rodadas") or 10), "fonte": nome}
    return [f"{nome}: +{world['halo']['ca']} na defesa por {plural(world['halo']['rodadas'], 'rodada', 'rodadas')}."]


def _coragem(world: dict, dados: dict, nome: str, mod: int = 0, **_kw) -> list[str]:
    world["coragem"] = {"rodadas": int(dados.get("rodadas") or 10), "pvTemp": max(1, mod), "fonte": nome}
    cond.remover(world, "amedrontado")
    world["vidaTemp"] = max(int(world.get("vidaTemp") or 0), max(1, mod))
    return [f"{nome}: sem medo por {plural(world['coragem']['rodadas'], 'rodada', 'rodadas')} e {max(1, mod)} PV temporários a cada rodada."]


def _coragem_da_rodada(world: dict) -> list[str]:
    coragem = world.get("coragem")
    if isinstance(coragem, dict):
        world["vidaTemp"] = max(int(world.get("vidaTemp") or 0), int(coragem.get("pvTemp") or 1))
    return []


def _companheiro(world: dict, dados: dict, nome: str, **_kw) -> list[str]:
    world["companheiro"] = {"rodadas": int(dados.get("rodadas") or 3), "dado": int(dados.get("dado") or 4), "fonte": nome}
    return [f"{nome}: o bichinho fica com você por {plural(world['companheiro']['rodadas'], 'rodada', 'rodadas')} (+1d4 nos seus ataques).",
            *_companheiro_aponta(world)]


def _companheiro_aponta(world: dict) -> list[str]:
    """O bichinho aponta quem está escondido: o inimigo deixa de estar Escondido."""
    if not isinstance(world.get("companheiro"), dict):
        return []
    achados = [i for i in _inimigos_de_pe(world) if cond.tem(i, "escondido")]
    for inimigo in achados:
        cond.remover(inimigo, "escondido")
    return [f"O bichinho aponta {inimigo.get('nome') or 'o inimigo'}: deixa de estar escondido." for inimigo in achados]


def _casaca(world: dict, _dados, nome: str, **_kw) -> list[str]:
    world["casacaTinta"] = {"fonte": nome}
    return [f"{nome}: sem armadura vestida, a defesa vira 13 + Agilidade até o descanso longo."]


def _tregua(world: dict, _dados, nome: str, cd: int = 12, **_kw) -> list[str]:
    world["tregua"] = {"cd": cd, "fonte": nome}
    return [f"{nome}: até você atacar, quem te ataca faz resistência de Essência (CD {cd}) ou perde o golpe."]


def _proximo_golpe(world: dict, dados: dict, nome: str, cd: int = 12, **_kw) -> list[str]:
    world["proximoGolpe"] = {**dados, "cd": cd, "fonte": nome}
    return [f"{nome}: vale no próximo acerto com arma."]


_ESTADOS: dict[str, Callable[..., list[str]]] = {
    "bencao": _bencao,
    "marca": _marca_alvo,
    "halo": _halo,
    "coragem": _coragem,
    "companheiro": _companheiro,
    "casaca": _casaca,
    "tregua": _tregua,
    "proximoGolpe": _proximo_golpe,
}
