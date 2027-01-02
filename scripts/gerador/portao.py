"""Portão do importador de missões (cartão 148): a lei de docs/fases/fase-portao-importador.md em código.

Cada regra P1–P7 é uma função que recebe os dados da missão no formato que o importador grava
(data/missoes/<id>.json e data/mapas/missao-<id>.json) e devolve os defeitos que achou. `conferir` junta tudo num
`Veredito`: publica (nenhum defeito) ou volta com cada defeito nomeado. A prova jogada (P8) fica fora do código.

A entrada YAML aplica o subconjunto de regressões de regressoes_da_entrada antes da geração.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from typing import NamedTuple

from app.mapas import chaves_do_mapa
from app.prosa_limpa import JARGAO_DO_MOTOR, MARKDOWN, PROMPT_INTERNO
from app.termos import termos_proibidos
from scripts.gerador.entrada import CREDITOS

# Créditos do caminho raso (entrar → pista → chefe → fim): o que não for um deles é miolo.
CAMINHO_RASO = {"local_alcancado", "pista_identificada", "inimigo_superado", "desfecho_decidido"}
MINIMO_MARCOS, MINIMO_TIPOS, MINIMO_MIOLO = 5, 3, 2  # régua proposta; o Erick calibra antes do plugue
NUMEROS_DE_RECOMPENSA = {"xp", "runas", "ouro", "po"}

TEXTO_PROIBIDO = (
    (JARGAO_DO_MOTOR, "jargão de máquina"),
    (PROMPT_INTERNO, "prompt interno"),  # cartão 408: o narrador copia o texto da missão
    (re.compile(r"\bo protagonista\b", re.IGNORECASE), "jargão de máquina"),
    (re.compile(r"\bdecid\w* o destino\b", re.IGNORECASE), "molde de LLM (decidir o destino)"),
    (re.compile(r"\bdescobert[oa]s?\W*$", re.IGNORECASE), "molde de LLM (rótulo terminado em descoberto)"),
    (re.compile(r"\w\(s\)"), "plural de molde"),
    (re.compile(r"\b(?:dungeon|feedback|status|bug|login)\b", re.IGNORECASE), "estrangeirismo"),
    (re.compile(r"\b[a-z]+_[a-z_]+\b"), "id cru"),
    (re.compile("[\U0001f300-\U0001faff\u2600-\u27bf]"), "emoji"),
    (MARKDOWN, "markdown"),  # cartão 399: o narrador copia o estilo do roteiro
)


class Defeito(NamedTuple):
    regra: str
    onde: str
    motivo: str

    def __str__(self) -> str:
        return f"{self.regra} · {self.onde} · {self.motivo}"


@dataclass(frozen=True)
class Veredito:
    defeitos: tuple[Defeito, ...]

    @property
    def publica(self) -> bool:
        return not self.defeitos

    def __str__(self) -> str:
        return "publica" if self.publica else "volta:\n" + "\n".join(f"- {d}" for d in self.defeitos)


def _dobrar(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii").casefold()


def _cita(texto: str, nome: str) -> bool:
    """O texto cita o nome (sem acento nem caixa, palavra inteira)?"""
    return bool(nome) and re.search(r"(?<!\w)" + re.escape(_dobrar(nome)) + r"(?!\w)", _dobrar(texto)) is not None


def _molde(m: dict) -> dict:
    return m.get("molde") or {}


def _marcos(m: dict) -> dict:
    return _molde(m).get("marcos") or {}


def _cartao(m: dict) -> list[tuple[str, str]]:
    return [(campo, m.get(campo) or "") for campo in ("titulo", "lugar", "objetivo")]


def _textos_por_marco(m: dict, mapa: dict | None) -> dict[str, list[tuple[str, str]]]:
    """Textos que o jogador lê por marco: o rótulo do objetivo e o texto do ponto no mapa."""
    textos: dict[str, list[tuple[str, str]]] = {mid: [] for mid in _marcos(m)}
    for marco in m.get("marcos") or []:
        textos.setdefault(marco.get("id", ""), []).append((f"marco {marco.get('id')}", marco.get("rotulo") or ""))
    for ponto in (mapa or {}).get("objetivos") or []:
        textos.setdefault(ponto.get("marco", ""), []).append((f"mapa {ponto.get('marco')}", ponto.get("pendente") or ""))
    return textos


def _textos_antes(m: dict, mapa: dict | None, marco: str | None) -> list[tuple[str, str]]:
    """Textos dos marcos anteriores a `marco` (aparecem como próximo objetivo antes dele)."""
    por_marco = _textos_por_marco(m, mapa)
    ordem = list(por_marco)
    antes = ordem[: ordem.index(marco)] if marco in ordem else ordem
    return [t for mid in antes for t in por_marco[mid]]


# --- P1 ---------------------------------------------------------------------------------------------------------
def mecanica_de_verdade(m: dict) -> list[Defeito]:
    """P1: nada do caminho raso entrar → pista → chefe → matar → fim."""
    marcos, molde, d = _marcos(m), _molde(m), []
    if len(marcos) < MINIMO_MARCOS:
        d.append(Defeito("P1", "marcos", f"{len(marcos)} marcos; o mínimo é {MINIMO_MARCOS}"))
    tipos = {x.get("tipo") for x in marcos.values()}
    if len(tipos) < MINIMO_TIPOS:
        d.append(Defeito("P1", "marcos", f"{len(tipos)} tipos de marco; o mínimo é {MINIMO_TIPOS}"))
    miolo = [mid for mid, x in marcos.items() if x.get("credito") not in CAMINHO_RASO]
    if len(miolo) < MINIMO_MIOLO:
        d.append(Defeito("P1", "marcos", f"{len(miolo)} marcos de miolo; o mínimo é {MINIMO_MIOLO} (caminho raso)"))
    efeitos = {json.dumps(o.get("efeito"), sort_keys=True) for o in (m.get("escolha") or {}).get("opcoes") or []}
    if len(efeitos) < 2:
        d.append(Defeito("P1", "escolha", "sem duas opções de efeito diferente (escolha de enfeite)"))
    if len((m.get("desfecho") or {}).get("opcoes") or []) < 2:
        d.append(Defeito("P1", "desfecho", "menos de 2 saídas"))
    d += chips_escolhem_a_propria_opcao(m.get("escolha") or {})
    if not (molde.get("capangas") or molde.get("ameaca")):
        d.append(Defeito("P1", "combate", "o único combate é o chefe (sem capangas nem ameaça)"))
    return d


def chips_escolhem_a_propria_opcao(escolha: dict) -> list[Defeito]:
    """P1 (cartão 406, régua do cartão 409): o texto que o chip escreve escolhe a própria opção pela leitura do motor
    (app/escolhas.reconhecer, que não conta a palavra negada). Chip que nega a outra saída ("deixo a bica correr, sem
    fechar a bica") ou que nenhuma palavra reconhece deixaria a escolha sem dono, ou com o dono errado."""
    from app.escolhas import reconhecer

    opcoes = escolha.get("opcoes") or []
    if not opcoes or not all(o.get("palavras") for o in opcoes):
        return []  # opção sem palavras já volta na entrada (scripts/gerador/entrada.py): sem elas não há leitura
    d = []
    for o in opcoes:
        achada = reconhecer(escolha, str(o.get("texto") or ""))
        if (achada or {}).get("id") != o.get("id"):
            quem = f"escolhe {achada['id']!r}" if achada else "não escolhe nenhuma opção"
            d.append(Defeito("P1", f"escolha {o.get('id')}", f"o texto do chip {quem} pela leitura do motor"))
    return d


# --- P2 ---------------------------------------------------------------------------------------------------------
def _sem_gatilho(m: dict, mapa: dict | None, mid: str, credito: str | None) -> str | None:
    """Por que o motor não consegue marcar este marco (None = consegue)."""
    if credito not in CREDITOS:
        return f"crédito {credito!r} não é do motor (marco ficaria esperando o narrador)"
    if credito == "pista_identificada" and not any(a.get("marcoAoIdentificar") == mid for a in m.get("atores") or []):
        return "pista_identificada sem ator que identifique neste marco"
    if credito == "ponto_achado" and not any(p.get("alimenta") == mid for p in m.get("pontos") or []):
        return "ponto_achado sem ponto de interesse que o alimente"
    if credito == "local_alcancado" and not any(p.get("marco") == mid for p in (mapa or {}).get("objetivos") or []):
        return "local_alcancado sem ponto no mapa para chegar"
    if credito == "local_alcancado" and mapa and mapa.get("entrada") and not chaves_do_mapa(mapa).get("obj-" + mid):
        # Cartão 358: o nome do ponto não tem palavra só dele (é o da partida, ou cabe nela): o botão do mapa não leva
        # até lá, e a chegada nunca acontece.
        return "local_alcancado num ponto sem nome próprio no mapa (o botão não leva lá)"
    if credito == "escolha_resolvida" and (_molde(m).get("escolha") or {}).get("marco") != mid:
        return "escolha_resolvida sem a escolha apontando para o marco"
    return None


def marcos_alcancaveis(m: dict, mapa: dict | None = None) -> list[Defeito]:
    """P2: todo marco é marcado pelo motor, nunca por gatilho de texto do narrador."""
    d = []
    for mid, x in _marcos(m).items():
        motivo = _sem_gatilho(m, mapa, mid, x.get("credito"))
        if motivo:
            d.append(Defeito("P2", f"marco {mid}", motivo))
    fim = (m.get("desfecho") or {}).get("marco")
    if fim not in _marcos(m):
        d.append(Defeito("P2", "desfecho", f"marco do desfecho {fim!r} não está entre os marcos"))
    return d


# --- P3 ---------------------------------------------------------------------------------------------------------
def _chaves_com_diamante(dados: object, caminho: str = "") -> list[str]:
    if isinstance(dados, dict):
        return [c for k, v in dados.items()
                for c in ([f"{caminho}{k}"] if "diamante" in _dobrar(str(k)) else []) + _chaves_com_diamante(v, f"{caminho}{k}.")]
    if isinstance(dados, list):
        return [c for v in dados for c in _chaves_com_diamante(v, caminho)]
    return []


def _nome_entregue(nome: str) -> str:
    return _dobrar(re.sub(r"^(?:o|a|os|as)\s+", "", nome.strip(), flags=re.IGNORECASE))


def _selo_sem_nome(exclusivo: dict | None) -> bool:
    return exclusivo is not None and not str(exclusivo.get("nome") or "").strip()


def recompensas_itemizadas(m: dict) -> list[Defeito]:
    """P3: o jogador vê item por item o que ganha, e nada de número de recompensa nem Diamante na missão."""
    item, d = m.get("item") or {}, []
    itens = (m.get("entrega") or {}).get("itens") or []
    if not item and itens:
        from app.items import ITEMS, id_por_nome

        if any(ITEMS.get(id_por_nome(i), {}).get("categoria") != "consumivel" for i in itens):
            d.append(Defeito("P3", "entrega", "sem equipamento, só consumíveis do catálogo"))
    elif not item.get("nome"):
        d.append(Defeito("P3", "item", "sem item de recompensa"))
    elif not item.get("efeitos"):
        d.append(Defeito("P3", "item", "item sem efeito"))
    nome = re.sub(r"^(?:o|a|os|as)\s+", "", item.get("nome") or "", flags=re.IGNORECASE)
    entregues = {_nome_entregue(i) for i in itens}
    if nome and _nome_entregue(nome) not in entregues:
        d.append(Defeito("P3", "entrega", f"o item {nome!r} não está em entrega.itens (o motor não entrega)"))
    for parte in (m, m.get("entrega") or {}, item):
        d += [Defeito("P3", k, "número de recompensa na missão; XP e Runas saem da tabela do rank")
              for k in NUMEROS_DE_RECOMPENSA & set(parte)]
    d += [Defeito("P3", c, "Diamante nunca sai de missão") for c in _chaves_com_diamante(m)]
    molde = _molde(m)
    if _selo_sem_nome(molde.get("recompensa_mesa")):
        d.append(Defeito("P3", "recompensa_mesa", "selo sem nome não é entregue"))
    elif "mesa" in (molde.get("modos") or []) and not molde.get("recompensa_mesa"):
        d.append(Defeito("P3", "recompensa_mesa", "missão de mesa sem recompensa de mesa"))
    return d


# --- P4 ---------------------------------------------------------------------------------------------------------
def sem_spoiler(m: dict, mapa: dict | None = None) -> list[Defeito]:
    """P4: o cartão e os objetivos anteriores não nomeiam o chefe nem entregam o segredo de um ator."""
    chefe = (m.get("inimigo_final") or {}).get("nome") or ""
    luta = next((mid for mid, x in _marcos(m).items() if x.get("credito") == "inimigo_superado"), None)
    d = [Defeito("P4", onde, f"nomeia o chefe {chefe!r}")
         for onde, texto in _cartao(m) + _textos_antes(m, mapa, luta) if _cita(texto, chefe)]
    for ator in m.get("atores") or []:
        antes = _cartao(m) + _textos_antes(m, mapa, ator.get("marcoAoIdentificar"))
        d += [Defeito("P4", onde, f"entrega o segredo de {ator.get('id')} ({termo!r})")
              for termo in ator.get("termos") or [] for onde, texto in antes if _cita(texto, termo)]
    return d


# --- P5 ---------------------------------------------------------------------------------------------------------
def imagem_e_nevoa(m: dict, mapa: dict | None = None) -> list[Defeito]:
    """P5: banner próprio e mapa com fundo e pontos para a névoa esconder."""
    d = []
    if not m.get("banner"):
        d.append(Defeito("P5", "banner", "sem banner"))
    if not mapa:
        return d + [Defeito("P5", "mapa", "sem mapa")]
    if not mapa.get("fundo"):
        d.append(Defeito("P5", "mapa", "mapa sem fundo"))
    if len(mapa.get("objetivos") or []) < 2:
        d.append(Defeito("P5", "mapa", "menos de 2 pontos além da partida (a névoa não tem o que esconder)"))
    casado = ((m.get("assets") or {}).get("mapa")) or {}
    if casado.get("casamento") == "aproximado" and not casado.get("conferido_visualmente"):
        d.append(Defeito("P5", "mapa", "casamento aproximado sem conferência visual"))
    return d


# --- P6 ---------------------------------------------------------------------------------------------------------
def textos_do_jogador(m: dict, mapa: dict | None = None) -> list[tuple[str, str]]:
    """Todo texto da missão que o jogador lê. Abertura, cenas, identidade e segredo são do narrador e ficam fora."""
    escolha, desfecho, item = m.get("escolha") or {}, m.get("desfecho") or {}, m.get("item") or {}
    textos = _cartao(m) + [t for ts in _textos_por_marco(m, mapa).values() for t in ts]
    textos.append(("escolha", escolha.get("pergunta") or ""))
    for o in escolha.get("opcoes") or []:
        textos += [(f"escolha {o.get('id')}", o.get(c) or "") for c in ("rotulo", "texto", "diario")]
    textos += [("desfecho", o) for o in desfecho.get("opcoes") or []]
    textos += [("item", item.get("nome") or ""), ("item", (item.get("catalogo") or {}).get("descricao") or "")]
    return textos


def texto_sem_jargao(m: dict, mapa: dict | None = None) -> list[Defeito]:
    """P6: sem jargão de motor, molde de LLM, estrangeirismo, id cru, emoji nem markdown no que o jogador lê."""
    return [Defeito("P6", onde, f"{motivo}: {texto!r}")
            for onde, texto in textos_do_jogador(m, mapa) for padrao, motivo in TEXTO_PROIBIDO if padrao.search(texto)]


# --- P7 ---------------------------------------------------------------------------------------------------------
def nomes_da_missao(m: dict) -> list[tuple[str, str]]:
    molde = _molde(m)
    nomes = [("titulo", m.get("titulo") or ""), ("chefe", (m.get("inimigo_final") or {}).get("nome") or ""),
             ("item", (m.get("item") or {}).get("nome") or ""), ("selo", (molde.get("recompensa_mesa") or {}).get("nome") or "")]
    nomes += [(f"capanga {c.get('id')}", c.get("nome") or "") for c in molde.get("capangas") or []]
    nomes += [(f"ator {a.get('id')}", a.get("nomePublico") or "") for a in m.get("atores") or []]
    return [(onde, nome) for onde, nome in nomes if nome]


def nomes_proprios(m: dict, nomes_do_pacote: tuple[str, ...] = ()) -> list[Defeito]:
    """P7: nenhum nome de obra alheia (app/termos.py) nem repetido do pacote de origem."""
    d = []
    for onde, nome in nomes_da_missao(m):
        d += [Defeito("P7", onde, f"termo protegido de obra alheia {t!r}") for t in termos_proibidos(nome)]
        d += [Defeito("P7", onde, f"repete o nome do pacote {p!r}") for p in nomes_do_pacote if _cita(nome, p)]
    return d


def conferir(m: dict, mapa: dict | None = None, nomes_do_pacote: tuple[str, ...] = ()) -> Veredito:
    """Roda P1–P7 e devolve o veredito com todos os defeitos de uma vez."""
    return Veredito(tuple(
        mecanica_de_verdade(m) + marcos_alcancaveis(m, mapa) + recompensas_itemizadas(m) + sem_spoiler(m, mapa)
        + imagem_e_nevoa(m, mapa) + texto_sem_jargao(m, mapa) + nomes_proprios(m, nomes_do_pacote)))


def regressoes_da_entrada(e: dict) -> list[Defeito]:
    """409: aplica as regras já comprovadas ao YAML antes de gerar qualquer arquivo.

    No YAML escolhas e desfechos vivem dentro de cada marco. Campos técnicos
    (créditos, ids, gatilhos) não são prosa e não passam pelo filtro P6.
    """
    falhas = []
    item = (e.get("recompensa") or {}).get("item")
    if item and _nome_entregue(item["nome"]) != _nome_entregue(item["nome_entrega"]):
        falhas.append(Defeito("P3", "recompensa.item.nome_entrega", "difere do item anunciado"))
    if _selo_sem_nome(e.get("recompensa_mesa")):
        falhas.append(Defeito("P3", "recompensa_mesa", "selo sem nome não é entregue"))
    textos = _cartao(e) + [("abertura", e.get("abertura"))]
    textos += [(f"cenas[{i}]", cena) for i, cena in enumerate(e.get("cenas") or [])]
    for marco in e.get("marcos") or []:
        onde = f"marco {marco['id']}"
        textos += [(f"{onde}.{c}", marco.get(c)) for c in ("rotulo", "lugar", "pendente")]
        escolha = marco.get("escolha") or {}
        for defeito in chips_escolhem_a_propria_opcao(escolha):
            falhas.append(defeito._replace(onde=f"{onde}.{defeito.onde}"))
        textos.append((f"{onde}.pergunta", escolha.get("pergunta")))
        for op in escolha.get("opcoes") or []:
            textos += [(f"{onde}.{op['id']}.{c}", op.get(c)) for c in ("rotulo", "texto", "diario", "eco", "eco_voto")]
        for i, opcao in enumerate((marco.get("desfecho") or {}).get("opcoes") or []):
            textos.append((f"{onde}.desfecho[{i}]", opcao))
    for onde, texto in textos:
        if isinstance(texto, str):
            # A direção do narrador pode nomear NPC e protagonista. Bloqueamos
            # o molde interno, sem reprovar "Não decida a ação do protagonista".
            direcao = onde == "abertura" or onde.startswith("cenas[")
            for padrao, motivo in TEXTO_PROIBIDO:
                if direcao and padrao is PROMPT_INTERNO:
                    if not any(m.group() not in {"NPC", "NPCs", "protagonista", "protagonistas", "jogador", "jogadores"}
                               for m in padrao.finditer(texto)):
                        continue
                elif direcao and padrao is not JARGAO_DO_MOTOR and padrao is not MARKDOWN:
                    continue
                elif not direcao and motivo.startswith("molde de LLM"):
                    continue  # recomendações editoriais permanecem no relatório completo
                elif not padrao.search(texto):
                    continue
                falhas.append(Defeito("P6", onde, motivo))
    return falhas
