"""Quem a narração já apresentou ao jogador (relato do Rizzo, 23/12: "Falar com Gerlo Cardo" surgiu do nada).

O cadastro da missão diz quem PODE estar no lugar (``locais`` do ator) e o narrador lista gente no ``<estado>``; nada
disso o jogador lê. Aqui o motor guarda em ``world["apresentados"]`` só quem o texto exibido citou, e toda sugestão que
cita um NPC passa por ``apresentado``. Na dúvida, o NPC fica fora da sugestão; escrever a ação à mão segue livre.
"""

from __future__ import annotations

import re
import unicodedata

from app.engine import identidade, npcs

CHAVE = "apresentados"

# Onde acaba o "quem" e começa a descrição: "Homem | de capa encerada", "Gil Escarpa | , que carrega a corda".
_FIM_DO_NUCLEO = re.compile(r",|\s(?:d[aeo]s?|que|atr[aá]s|sem|com|n[ao]s?|em)\s", re.IGNORECASE)
_ARTIGOS = frozenset({"o", "a", "os", "as", "e", "um", "uma"})
# Título ou posto sozinho não aponta uma pessoa quando há nome próprio ("Tenente Vera Liga", "sargento Cosme Arnela").
_POSTOS = npcs._TITULOS | {"tenente", "sargento", "coronel", "general", "guarda", "padre", "madre", "frei", "rei", "rainha"}
# Palavra comum demais para, sozinha, ser aquele NPC: pede também um traço da descrição, na mesma frase.
_GENERICOS = frozenset({"homem", "mulher", "figura", "velho", "velha", "velhos", "menino", "menina", "guarda", "corpo",
                        "viajante", "bando", "guia", "caixa", "mestre", "mestra", "mae", "convidado"})


def _sem_acento(texto: object) -> str:
    base = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in base if not unicodedata.combining(c))


def _tem(palavra: str, texto: str) -> bool:
    return re.search(r"\b" + re.escape(palavra) + r"\b", texto) is not None


def _proprias(nucleo: list[str], nome: str) -> list[str]:
    """Os nomes próprios do núcleo. A maiúscula da primeira palavra só conta se não for a de começo de frase
    ("Homem de capa encerada"): vale com outra maiúscula depois ("Gerlo Cardo") ou com aposto ("Tobias, o aprendiz")."""
    maiusculas = [p for p in nucleo if p[:1].isupper()]
    if len(maiusculas) == 1 and maiusculas[0] == nucleo[0] and (len(nucleo) > 1 or "," not in nome):
        return []
    return [p for p in maiusculas if p.lower() not in _POSTOS] or maiusculas


def citado(nome: str, texto: str) -> bool:
    """O texto apresenta esta pessoa? Nome próprio: o primeiro nome, com maiúscula ("Gerlo"). Só o ofício não basta,
    porque a sugestão diria um nome que o jogador não leu; só o sobrenome também não (Íris e Sépia são as duas Vernis). Descrição: a palavra principal ("o escrivão") e, se ela for
    comum demais ("homem"), também um traço ("capa") na mesma frase."""
    nome, texto = _sem_acento(nome).strip(), _sem_acento(texto)
    nucleo = [p for p in re.findall(r"\w+", _FIM_DO_NUCLEO.split(nome, maxsplit=1)[0]) if p.lower() not in _ARTIGOS]
    if not nucleo:
        return False
    proprias = _proprias(nucleo, nome)
    if proprias:
        return _tem(proprias[0], texto)
    palavras = [p.lower() for p in nucleo]
    cabeca = next((p for p in palavras if p not in npcs._TITULOS), palavras[0])
    tracos = [p for p in re.findall(r"\w+", nome.lower()) if len(p) >= 4 and p != cabeca]
    if cabeca not in _GENERICOS or not tracos:
        return _tem(cabeca, texto.lower())
    return any(_tem(cabeca, frase) and any(_tem(t, frase) for t in tracos)
               for frase in re.split(r"[.!?…\n]+", texto.lower()))


def _nomes(world: dict, npc: dict) -> list[str]:
    """Todos os nomes da pessoa: depois da revelação, quem o jogador conheceu pelo codinome segue apresentado."""
    ator = identidade.ator_da_entrada(world, npc)
    do_ator = [ator.get("nomePublico"), identidade.nome_conhecido(ator)] if ator else []
    return list(dict.fromkeys(str(n) for n in (npc.get("nome"), *(npc.get("aka") or []), *do_ator) if n))


def apresentado(world: dict, npc: dict | str) -> bool:
    lista = world.get(CHAVE) or []
    return any(n in lista for n in _nomes(world, npc if isinstance(npc, dict) else {"nome": npc}))


def _pessoas(world: dict) -> list[str]:
    """Todo mundo que o motor pode citar: a lista de NPCs, os atores do cadastro (também pelo codinome) e quem só
    existe no rótulo de um ponto declarado ("Dalva Gamboge: uma conversa")."""
    from app.pontos import pontos_do_mundo

    from app.escolhas import pessoas as pessoas_da_escolha

    nomes = [n for npc in world.get("npcs") or [] if isinstance(npc, dict) for n in _nomes(world, npc)]
    nomes += [n for a in npcs.atores(world) for n in (identidade.nome_conhecido(a), str(a.get("nomePublico") or ""))]
    # Quem a escolha da missão nomeia (cartão 159): os chips só aparecem depois que a narração os apresentou.
    # Entram como declarados, mesmo se a pessoa já estiver na lista com outro nome: é por eles que a escolha pergunta.
    nomes += list(pessoas_da_escolha(world))
    for ponto in pontos_do_mundo(world):
        quem, dois_pontos, _resto = str(ponto.get("rotulo") or "").partition(":")
        if dois_pontos and not any(npcs.mesma_pessoa(quem, n) for n in nomes):
            nomes.append(quem)
    return [n for n in dict.fromkeys(nomes) if n]


def cita_desconhecido(world: dict, texto: str) -> bool:
    """O texto pronto (a dica do rumo, o ponto no mapa) cita alguém que o jogador ainda não leu na narração?"""
    return any(citado(n, texto) and not apresentado(world, n) for n in _pessoas(world))


def registrar(world: dict, *textos: str) -> None:
    """Depois do turno: marca quem o texto exibido citou. Quem já foi apresentado não deixa de ser."""
    texto = "\n".join(t for t in textos if t)
    lista = list(world.get(CHAVE) or [])
    world[CHAVE] = lista + [n for n in _pessoas(world) if n not in lista and citado(n, texto)]


def recuperar(world: dict, narracoes: list[str]) -> None:
    """Missão salva antes deste registro: relê as narrações que o jogador já viu, uma vez só."""
    if CHAVE not in world:
        registrar(world, *narracoes)
