"""Quando pedir teste, qual CD usar e quanto uma falha pode custar.

Regras do narrador (feedback de jogadores: "tudo pede teste, todo teste é CD 15"):
- Ação trivial (subir uma escada, abrir uma porta, andar, conversar, pegar um item à vista)
  não pede teste; só vira teste quando o texto do jogador indica perigo.
- A CD segue o rótulo do árbitro na escala graduada de app/engine/math.py (facil 10,
  medio 13, dificil 15...), sem rebaixar por causa da ficha.
- Depois de 2 falhas no mesmo obstáculo a ação passa com um custo, sem nova rolagem.
- Dano de cenário (queda, armadilha, ambiente) só derruba a 0 PV quando o perigo foi
  avisado antes na narração; sem aviso, o personagem fica com 1 PV.
"""

from __future__ import annotations

import re
import unicodedata

# O texto indica risco real: superfície ruim, pressa, ameaça, altura, falta de apoio.
PERIGO_WORDS = (
    r"\b(lis[ao]s?|escorregadi\w*|molhad\w*|encharcad\w*|podre\w*|quebrad\w*|solt[ao]s?|bambe\w*|instave\w*|"
    r"desaband\w*|desmoron\w*|ruind\w*|precipicio|abismo|penhasco|despenhadeiro|beirad\w*|borda|"
    r"sem apoio|sem corda|sem segurar|sob pressao|as pressas|correndo|corro|em disparada|fugindo|perseguid\w*|"
    r"sob ataque|sob fogo|em chamas|pegando fogo|fogo|tempestade|ventania|gelo|congelad\w*|lama|"
    r"no escuro|as cegas|de olhos fechados|carregando|ferid[ao]|machucad[ao]|pulo|pular|salto|saltar|"
    r"me jogo|vao|telhado|muralha|muro|parede|arvore alta|mastro|corda bamba|"
    r"correnteza|corredeira|enchente|afog\w*|revolt\w*|"
    r"armadilha|trancad\w*|emperrad\w*|arromb\w*|forc\w+ a porta|a forca|na forca|com toda a forca|"
    r"faisc\w*|centelha\w*|eletric\w*|choque\w*|explos\w*|explod\w*|veneno\w*|venenos[ao]s?|acido|"
    r"brasa\w*|incandescent\w*|fervend\w*|vapor escaldante|lamina\w* girando|engrenage\w* girando)\b"
)

# Mexer com as mãos num mecanismo, fio, lâmina ou fonte de energia: com perigo à vista, pede teste.
MANIPULAR_WORDS = (
    r"\b(deslig\w*|desativ\w*|desmont\w*|desarm\w*|religo|ligo|ligar|mexo|mexer|toco|tocar|giro|girar|"
    r"puxo|puxar|empurro a alavanca|consert\w*|ajust\w*|repar\w*|arranc\w*|corto o fio|cortar o fio|"
    r"enfio a mao|seguro|segurar|apago|apagar|travo|travar|destravo|destravar)\b"
)


def acao_perigosa(folded: str, world: dict | None = None, intent: dict | None = None) -> bool:
    """Mexer em algo perigoso: perigo no próprio texto ("desligo o mecanismo que solta faíscas") ou
    perigo que o narrador já avisou naquilo ("perigos": faíscas no mecanismo da lanterna)."""
    if re.search(MANIPULAR_WORDS, folded) is None:
        return False
    return ha_perigo(folded) or bool(world and perigo_avisado(world, intent or {}, folded))

# Verbos e objetos de ações comuns, que só são narradas.
TRIVIAL_PATTERNS = (
    r"\b(subo|subir|desco|descer|escalo|escalar|uso|usar|pego|pegar)\b.{0,30}\b(escada|escadas|escadaria|degraus?|rampa)\b",
    r"\b(abro|abrir|fecho|fechar|empurro|empurrar|puxo|puxar)\b.{0,20}\b(porta|portao|janela|cortina|gaveta|bau|armario)\b",
    r"\b(ando|andar|caminho|caminhar|vou|ir|sigo|seguir|entro|entrar|saio|sair|volto|voltar|atravesso|atravessar)\b",
    r"\b(converso|conversar|falo|falar|pergunto|perguntar|cumprimento|cumprimentar|agradeco|agradecer|digo|dizer)\b",
    r"\b(pego|pegar|apanho|apanhar|guardo|guardar|recolho|recolher)\b.{0,25}\b(que esta|que estava|na mesa|no chao|do chao|da mesa|na prateleira|a vista|ali)\b",
    r"\b(sento|sentar|levanto|levantar|deito|deitar|como|comer|bebo|beber|descanso|descansar|espero|esperar)\b",
)

# Intenção social que pede teste mesmo numa conversa (convencer, mentir, ameaçar...).
INFLUENCIA_WORDS = r"\b(peco|pedir|implor\w*|negoci\w*|ofereco|oferecer|conven\w*|persuad\w*|minto|mentir|engan\w*|intimid\w*|ameac\w*|suborn\w*|barganh\w*|blefo|blefar)\b"

# Verbos que pedem perícia de verdade mesmo dentro de uma ação comum ("entro furtivamente", "vou examinar o baú").
ESFORCO_WORDS = (
    r"\b(escond\w*|furtiv\w*|sorrateir\w*|em silencio|sem ser vist\w*|roub\w*|furt[oa]r?|surrupi\w*|"
    r"examin\w*|investig\w*|procur\w*|vasculh\w*|revist\w*|decifr\w*|analis\w*|rastr\w*|escut\w*|espion\w*|"
    r"desarm\w*|tecnica|magia|feitico|ataco|ataque|atacar)\b"
)

# Tipos de teste que uma ação trivial pode dispensar. Ataque e técnica têm regras próprias.
DISPENSAVEIS = {"pericia", "atributo", "salvaguarda"}

# Ler as intenções de alguém nunca é "conversar normalmente".
NUNCA_TRIVIAL = {"intuicao"}

# Obstáculos físicos parecidos contam como o mesmo desafio ("escada" com Atletismo ou Acrobacia).
GRUPO_PERICIA = {
    "atletismo": "corpo",
    "acrobacia": "corpo",
    "forca": "corpo",
    "agilidade": "corpo",
}

FALHAS_PARA_PASSAR = 2


def _fold(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(char for char in normalized if not unicodedata.combining(char))


def ha_perigo(folded: str) -> bool:
    return re.search(PERIGO_WORDS, folded) is not None


def acao_trivial(folded: str) -> bool:
    """Ação comum, sem perigo indicado nem tentativa de influenciar alguém."""
    if not folded or ha_perigo(folded) or re.search(INFLUENCIA_WORDS, folded) or re.search(ESFORCO_WORDS, folded):
        return False
    return any(re.search(pattern, folded) for pattern in TRIVIAL_PATTERNS)


def dispensar_trivial(intent: dict, folded: str, world: dict | None = None) -> dict:
    """O árbitro pediu teste para uma ação trivial: vira só narração.

    Se o narrador já avisou de um perigo naquilo ("a escada está podre"), deixa de ser trivial.
    """
    if intent.get("tipo") not in DISPENSAVEIS or intent.get("pericia") in NUNCA_TRIVIAL or not acao_trivial(folded):
        return intent
    if world and perigo_avisado(world, intent, folded):
        return intent
    checked = dict(intent)
    checked.update({"tipo": "nenhum", "intencao": "nenhum", "falha": "nenhum", "condicao": "", "dispensado": "trivial"})
    return checked


def grupo_pericia(skill: str) -> str:
    return GRUPO_PERICIA.get(skill, skill)


def calibrar_cd(dc: int, label: str, bonus: int) -> int:
    """A CD segue o rótulo do árbitro (facil 10, medio 13, dificil 15...), sem rebaixar.

    Antes, medio virava 10 para quem tinha bônus +1 ou menos: no nível 1 isso é quase todo
    mundo, e a CD saía quase sempre 10. A ficha já entra no bônus da rolagem."""
    return dc


def escopo_da_tentativa(world: dict) -> str:
    """Cartão 355: na mesa em grupo o mundo (e os ``desafios``) é comum; a tentativa é do herói e da rodada
    (``heroiChave@rodadaGrupo``). Sem isso a falha de um herói valia para o outro, e para ele mesmo na rodada
    seguinte, sem dado. No solo, vazio: a tentativa é do obstáculo, como sempre."""
    heroi = world.get("heroiChave")
    if not heroi:
        return ""
    return f"{heroi}@{world.get('rodadaGrupo', '')}"


def falhas_seguidas(challenge: dict | None) -> int:
    if not challenge or challenge.get("resolvido"):
        return 0
    return int(challenge.get("falhas") or 0)


def deve_passar_com_custo(challenge: dict | None) -> bool:
    return falhas_seguidas(challenge) >= FALHAS_PARA_PASSAR


def _palavras(text: str) -> set[str]:
    return {word for word in re.findall(r"\w+", _fold(text)) if len(word) >= 4}


def perigo_avisado(world: dict, intent: dict, action: str) -> bool:
    """O narrador avisou deste perigo antes (estado "perigos")?"""
    avisados = [str(item) for item in world.get("perigosAvisados") or [] if str(item or "").strip()]
    if not avisados:
        return False
    alvo = _palavras(str(intent.get("alvo") or "")) | _palavras(action)
    return any(_palavras(item) & alvo for item in avisados)


def limitar_dano_sem_aviso(world: dict, amount: int, avisado: bool, *, sempre: bool = False) -> tuple[int, bool]:
    """Sem aviso prévio, dano de cenário não derruba de uma vez quem ainda tem folga: leva no máximo a
    1 PV. Devolve (dano, limitado?).

    Com 1 PV (por exemplo, logo depois de voltar com 3 sucessos contra a morte) não há o que poupar: o
    dano vale normal e o herói cai a 0 PV de novo, com os testes contra a morte recomeçando. Antes o
    limite virava "dano 0" para sempre e o herói a 1 PV ficava imune a qualquer perigo.

    ``sempre=True`` mantém o piso de 1 PV mesmo a 1 PV: é a regra do recuo do Rancor fora de combate
    (a técnica do próprio herói nunca o derruba sozinha; DECISOES.md)."""
    if avisado:
        return amount, False
    hp = int(world.get("vida") or 0) + int(world.get("vidaTemp") or 0)
    if hp <= 0 or amount < hp or (hp <= 1 and not sempre):
        return amount, False
    return max(0, hp - 1), True
