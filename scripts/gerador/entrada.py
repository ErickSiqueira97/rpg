"""Leitura e validação da entrada do importador (uma missão já adaptada, em YAML).

A entrada é a parte criativa, escrita e revisada por gente. Aqui só se confere que ela fecha: campos
obrigatórios, vocabulário do motor, faixas de número do motor e as regras do molde unificado (Missão × Trilha,
mesa até 8, escolha votável, crédito de marco pelo motor, ameaça invencível, caça, banner e mapa). Cada
problema vira uma linha de erro; lista vazia = entrada pronta para gerar.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import yaml

ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ID_MOTOR = re.compile(r"^[a-z][a-z0-9_]*$")
CHAVE_MARCO = re.compile(r"^[a-z][A-Za-z0-9]*$")
RANKS = ("E", "D", "C", "B", "A", "S")
NIVEL_DO_RANK = {"E": (1, 2), "D": (3, 4), "C": (5, 7), "B": (8, 10), "A": (11, 16), "S": (17, 20)}
TETO_MESA = 8  # decisão do Erick, 19/12 09:14

# Tipo de marco da entrada -> tipo do motor (app/missions.py: narrativo, inimigo, fuga, final).
TIPOS_MARCO = {"exploracao": "narrativo", "enigma": "narrativo", "social": "narrativo", "combate": "inimigo",
               "decisao": "final", "fuga": "fuga"}
# Como o motor credita cada marco (nunca "o narrador conta": lição do A2 e do M11 do playtest de 19/12).
CREDITOS = {
    "pista_identificada": "o motor marca quando as pistas do ator chegam ao limiar (marcoAoIdentificar)",
    "ponto_achado": "o motor marca quando o ponto de interesse que alimenta o marco é achado",
    "local_alcancado": "o motor marca quando o herói chega ao local do marco no mapa",
    "teste_do_motor": "o motor marca com um teste de perícia rolado no servidor",
    "escolha_resolvida": "o motor marca quando a escolha consequente é feita",
    "inimigo_superado": "o motor marca por qualquer resolução real do confronto: queda, rendição, entrega ou fuga",
    "desfecho_decidido": "o motor marca quando o herói decide uma das saídas do desfecho",
    "fuga_concluida": "o motor marca quando o herói alcança o ponto de fuga com a cota de Furtividade cumprida",
}
CREDITO_DO_TIPO = {"combate": {"inimigo_superado"}, "decisao": {"desfecho_decidido"}, "fuga": {"fuga_concluida"}}
EFEITOS_ESCOLHA = {"pista", "chefe", "vida", "runas"}
FORMAS = ("carta", "objeto", "npc_volta", "criatura_foge", "porta_rank", "consequencia", "bestiario")
TIPOS_CRIATURA = ("aberracao", "besta", "celestial", "constructo", "corruptor", "dragao", "elemental", "fada",
                  "gigante", "humanoide", "limo", "monstruosidade", "morto_vivo", "planta")
TIPOS_DANO = ("acido", "contundente", "frio", "fogo", "energia", "eletrico", "necrotico", "perfurante", "veneno",
              "psiquico", "radiante", "cortante", "trovao")  # app/bestiario.py DANO_NOMES
DADOS = (4, 6, 8, 10, 12)
ARMAS = {"contundente", "cortante", "perfurante"}
SLOTS = ("acessorio", "arma", "armadura", "cabeca", "distancia", "escudo", "manto", "maos", "pes")  # slots de equipment.py
EFEITOS_ITEM = ("pericia", "bonus_ataque", "bonus_dano", "salvaguarda", "ca", "iniciativa")
QTD_CONSUMIVEL = (1, 3)  # quantas unidades de um consumível do catálogo a entrega pode dar
PISTAS_CACA = ("rastro", "pegadas", "som", "sonho", "relato", "marca")
CD_FURTIVIDADE = {"D": 12, "C": 13, "B": 14, "A": 15, "S": 16}
BANNER_STATUS = ("carta", "gerada", "provisoria_texto")
BANNER_FORMATOS = ("svg", "webp")  # webp: banner pintado, faixa 3:1 em WebP de verdade (docs/arte/banners.md)
CASAMENTOS = ("direto", "aproximado", "gerado")
METODOS_PISTA = ("investigar", "conversar", "observar", "arredores")
SOCIAL = {"persuasao", "enganacao", "intimidacao", "atuacao"}  # as de app/engine/acao_comum.SOCIAL (superacao)


def ler(caminho: Path) -> dict:
    dados = yaml.safe_load(Path(caminho).read_text(encoding="utf-8"))
    if not isinstance(dados, dict):
        raise ValueError(f"{caminho}: a entrada precisa ser um mapa YAML")
    return dados


def golpe_maximo(nivel: int) -> int:
    """O maior golpe sem crítico de um herói do nível: 2d6 da arma pesada + o atributo (16, 18 no 4, 20 no 8)."""
    return 12 + (3 if nivel <= 3 else 4 if nivel <= 7 else 5)


def faixa_de_vida(nivel: int) -> tuple[int, int]:
    """A mesma faixa de app/validar_historias.py (repetida aqui para o script não depender do app). Vida aceitável do inimigo final para o nível (antes da escalada, que tem teto no motor). Cartão 365: o piso
    passa do maior golpe do nível, para o chefe nunca cair num golpe só (o Guardião do Farol tinha 8 PV no nível 1)."""
    vmin = max(4 * nivel, golpe_maximo(nivel) + 1)
    return vmin, max(10 * nivel + 2, 2 * vmin)


def faixa_de_ca(nivel: int) -> tuple[int, int]:
    return 10, 12 + nivel


def _texto(e: dict, campo: str, erros: list[str], onde: str = "") -> str:
    valor = e.get(campo)
    if not isinstance(valor, str) or not valor.strip():
        erros.append(f"{onde or 'entrada'}: falta o texto '{campo}'")
        return ""
    return valor


def _cabecalho(e: dict, erros: list[str]) -> None:
    mid = e.get("id")
    if not isinstance(mid, str) or not ID.match(mid):
        erros.append("id: precisa ser kebab-case (letras minúsculas, números e hífens)")
    if e.get("tipo") == "campanha":
        erros.append("tipo: campanha não é um tipo gerável; é o selo pensada_para_mesa numa trilha (§8.2 do estudo)")
    elif e.get("tipo") != "missao":
        erros.append("tipo: o importador gera 'missao' (a trilha é outro documento de entrada)")
    for campo in ("titulo", "lugar", "objetivo", "duracao", "abertura"):
        _texto(e, campo, erros)
    for campo in ("title", "place", "objective", "span"):
        if campo in e:
            erros.append(f"{campo}: use o nome em português do molde unificado, não o campo em inglês")
    rank = e.get("rank")
    if rank not in RANKS:
        erros.append(f"rank: precisa ser um de {', '.join(RANKS)}")
    nivel = e.get("nivel")
    if not isinstance(nivel, int) or not 1 <= nivel <= 20:
        erros.append("nivel: inteiro de 1 a 20 (o nível recomendado, que escolhe a faixa dos números)")
    elif rank in NIVEL_DO_RANK:
        lo, hi = NIVEL_DO_RANK[rank]
        if not lo - 1 <= nivel <= hi:
            erros.append(f"nivel: {nivel} longe da faixa do rank {rank} ({lo} a {hi})")
    if not isinstance(e.get("carta"), int):
        erros.append("carta: número da carta no índice do pacote (rastreabilidade)")
    cenas = e.get("cenas")
    if not isinstance(cenas, list) or len(cenas) < 3 or not all(isinstance(c, str) and c.strip() for c in cenas):
        erros.append("cenas: pelo menos 3 cenas em texto")
    for campo, valor in (e.get("ambiente") or {}).items():
        if campo not in ("luz", "cobertura", "ruido") or not isinstance(valor, str):
            erros.append(f"ambiente.{campo}: só luz, cobertura e ruido, em texto")


def _mesa(e: dict, erros: list[str]) -> None:
    modos = e.get("modos", ["solo", "mesa"])
    if not isinstance(modos, list) or not modos or not set(modos) <= {"solo", "mesa"}:
        erros.append("modos: lista com solo e/ou mesa")
    herois = e.get("herois", {"min": 1, "max": TETO_MESA})
    lo, hi = (herois or {}).get("min"), (herois or {}).get("max")
    if not (isinstance(lo, int) and isinstance(hi, int) and 1 <= lo <= hi <= TETO_MESA):
        erros.append(f"herois: min e max inteiros com 1 <= min <= max <= {TETO_MESA}")
    if e.get("selo_origem") not in ("guilda", "nenhum"):
        erros.append("selo_origem: obrigatório, 'guilda' ou 'nenhum' (decide a porta Missões ou Guilda)")
    span = e.get("span_estimado") or {}
    if not (isinstance(span.get("turnos_solo"), str) and isinstance(span.get("rodadas_mesa"), str)):
        erros.append("span_estimado: turnos_solo e rodadas_mesa (planejamento de cota, §2.3 do estudo)")
    exclusivo = e.get("recompensa_mesa")
    if exclusivo is not None and (not isinstance(exclusivo, dict) or exclusivo.get("tipo") not in ("cosmetico", "titulo", "selo")):
        erros.append("recompensa_mesa: só cosmético, título ou selo (nunca item de poder)")


def _ator(ator: dict, i: int, chaves: set[str], erros: list[str]) -> None:
    onde = f"npcs[{i}]"
    for campo in ("id", "perfil", "nomePublico", "referencia", "identidade", "segredo"):
        if not isinstance(ator.get(campo), str) or not ator[campo].strip():
            erros.append(f"{onde}: falta '{campo}'")
    if ator.get("id") and not ID_MOTOR.match(str(ator["id"])):
        erros.append(f"{onde}: id do motor em snake_case")
    marco = ator.get("marcoAoIdentificar")
    if marco is not None and marco not in chaves:
        erros.append(f"{onde}: marcoAoIdentificar '{marco}' não é marco da missão")
    if "acompanha" in ator and not isinstance(ator["acompanha"], bool):
        erros.append(f"{onde}: acompanha é true ou false (o NPC que segue o herói de cena em cena)")
    for j, p in enumerate(ator.get("pistas") or []):
        if p.get("metodo") not in METODOS_PISTA or not isinstance(p.get("cd"), int) or not p.get("texto") or not p.get("id"):
            erros.append(f"{onde}.pistas[{j}]: precisa de id, metodo ({', '.join(METODOS_PISTA)}), cd inteira e texto")
        elif not 8 <= p["cd"] <= 20:
            erros.append(f"{onde}.pistas[{j}]: cd {p['cd']} fora de 8 a 20")
    if "superacao" in ator:
        _superacao(ator, onde, chaves, erros)


def _ator_na_abertura(e: dict, ator: dict, i: int, erros: list[str]) -> None:
    """Cartão 345 (Gerlo na Longa Geada): a abertura põe o NPC ao lado do herói, mas o motor só o conta presente
    nos ``locais`` dele. Fora deles, o narrador o recebe "fora de cena" na abertura e o NPC some e reaparece. Quem a
    abertura nomeia precisa ter a casa de entrada nos ``locais`` ou ``acompanha: true``."""
    primeiro = (re.findall(r"\w+", str(ator.get("nomePublico") or "")) or [""])[0]
    if not primeiro[:1].isupper() or not re.search(rf"\b{re.escape(primeiro)}\b", str(e.get("abertura") or "")):
        return
    entrada = _dobrar(str((e.get("mapa_entrada") or {}).get("titulo") or ""))
    if ator.get("acompanha") is True or any(_dobrar(str(lugar)) in entrada for lugar in ator.get("locais") or [] if lugar):
        return
    erros.append(f"npcs[{i}]: a abertura põe {primeiro} em cena, mas '{entrada or 'a entrada'}' não está nos locais "
                 "dele: ponha o lugar em locais ou acompanha: true")


def _superacao(ator: dict, onde: str, chaves: set[str], erros: list[str]) -> None:
    """A rota social declarada (app/engine/chefe.py, docs/fases/fase-superacao-generalizada.md): perícia social, CD
    de 10 a 20 e um ``exige`` que o herói pode cumprir (o NPC revelado, um marco da missão ou pistas do próprio NPC)."""
    sup = ator["superacao"]
    if not isinstance(sup, dict):
        erros.append(f"{onde}.superacao: precisa ser um objeto")
        return
    pistas = {str(p.get("id")) for p in ator.get("pistas") or [] if isinstance(p, dict)}
    rotas = [("superacao", sup), *((f"superacao.rotas[{k}]", r) for k, r in enumerate(sup.get("rotas") or []))]
    for nome, rota in rotas:
        if not isinstance(rota, dict):
            erros.append(f"{onde}.{nome}: precisa ser um objeto")
            continue
        per = rota.get("pericias")
        if not per or not isinstance(per, list) or not set(per) <= SOCIAL:
            erros.append(f"{onde}.{nome}: pericias precisa ser uma lista de {', '.join(sorted(SOCIAL))}")
        if not isinstance(rota.get("cd"), int) or not 10 <= rota["cd"] <= 20:
            erros.append(f"{onde}.{nome}: cd inteira de 10 a 20")
        exige = rota.get("exige", {"revelado": True})
        if not isinstance(exige, dict) or not set(exige) <= {"revelado", "marco", "pistas"} or not any(exige.values()):
            erros.append(f"{onde}.{nome}: exige com revelado, marco e/ou pistas (sem informação, vale o 20 natural)")
            continue
        if exige.get("marco") and exige["marco"] not in chaves:
            erros.append(f"{onde}.{nome}: exige.marco '{exige['marco']}' não é marco da missão")
        faltam = sorted(set(map(str, exige.get("pistas") or ())) - pistas)
        if faltam:
            erros.append(f"{onde}.{nome}: exige.pistas {', '.join(faltam)} não são pistas deste NPC")


def _escolha(marco: dict, erros: list[str]) -> None:
    onde = f"marco {marco.get('id')}.escolha"
    esc = marco["escolha"]
    pergunta = esc.get("pergunta") or ""
    if not pergunta.endswith("?"):
        erros.append(f"{onde}: a pergunta termina com '?'")
    opcoes = esc.get("opcoes") or []
    if not 2 <= len(opcoes) <= 4:
        erros.append(f"{onde}: de 2 a 4 opções (funcionam como voto na mesa)")
    if not esc.get("votavel", True):
        erros.append(f"{onde}: votavel: true (a escolha precisa funcionar como voto na mesa)")
    encontro = esc.get("encontro")
    if not isinstance(encontro, list) or not all(isinstance(n, str) and n.strip() for n in encontro):
        # Cartão 394: quem a escolha põe em cena entra na lista de NPCs (app/escolhas.conhecer).
        erros.append(f"{onde}: encontro, a lista de quem a escolha põe em cena ([] quando não há ninguém)")
    vistos = set()
    for o in opcoes:
        oid = o.get("id")
        if not oid or oid in vistos:
            erros.append(f"{onde}: opção sem id ou com id repetido")
        vistos.add(oid)
        for campo in ("rotulo", "texto", "diario", "eco", "eco_voto"):
            if not isinstance(o.get(campo), str) or not o[campo].strip():
                erros.append(f"{onde}.{oid}: falta '{campo}'")
        if len(o.get("rotulo") or "") > 28:
            erros.append(f"{onde}.{oid}: rótulo de botão com mais de 28 caracteres")
        palavras = o.get("palavras") or []
        if not palavras or not all(isinstance(p, str) and p == p.lower() for p in palavras):
            erros.append(f"{onde}.{oid}: palavras em minúsculas, sem acento, para reconhecer o texto livre")
        efeito = o.get("efeito") or {}
        if not efeito or not set(efeito) <= EFEITOS_ESCOLHA:
            erros.append(f"{onde}.{oid}: efeito com pelo menos um de {', '.join(sorted(EFEITOS_ESCOLHA))}")
        if int(efeito.get("runas") or 0) > 15 or abs(float(efeito.get("chefe") or 0)) > 0.25 or int(efeito.get("vida") or 0) > 5:
            erros.append(f"{onde}.{oid}: efeito acima do teto do motor (runas 15, chefe ±0,25, vida 5)")


def _marcos(e: dict, erros: list[str]) -> list[dict]:
    marcos = e.get("marcos")
    if not isinstance(marcos, list) or len(marcos) < 2:
        erros.append("marcos: pelo menos 2 marcos")
        return []
    chaves = [m.get("id") for m in marcos]
    if len(chaves) != len(set(chaves)):
        erros.append("marcos: ids repetidos")
    for m in marcos:
        mid = m.get("id")
        if not isinstance(mid, str) or not CHAVE_MARCO.match(mid):
            erros.append(f"marco {mid}: id em camelCase (é a chave do motor)")
        tipo = m.get("tipo")
        if tipo not in TIPOS_MARCO:
            erros.append(f"marco {mid}: tipo precisa ser um de {', '.join(TIPOS_MARCO)}")
        for campo in ("rotulo", "lugar", "pendente"):
            if not isinstance(m.get(campo), str) or not m[campo].strip():
                erros.append(f"marco {mid}: falta '{campo}'")
        credito = m.get("credito")
        if credito not in CREDITOS:
            erros.append(f"marco {mid}: credito precisa ser um de {', '.join(CREDITOS)} (como o motor reconhece)")
        elif tipo in CREDITO_DO_TIPO and credito not in CREDITO_DO_TIPO[tipo]:
            erros.append(f"marco {mid}: marco de {tipo} credita por {', '.join(CREDITO_DO_TIPO[tipo])}")
        elif credito == "escolha_resolvida" and not m.get("escolha"):
            erros.append(f"marco {mid}: credito escolha_resolvida sem escolha no marco")
        if m.get("pendente_revelado") or m.get("revela_quando"):
            # Anti-spoiler: o texto revelado sai quando um marco ANTERIOR é cumprido (a cena de descoberta).
            anteriores = chaves[:chaves.index(mid)] if mid in chaves else []
            if not isinstance(m.get("pendente_revelado"), str) or not m["pendente_revelado"].strip():
                erros.append(f"marco {mid}: revela_quando sem 'pendente_revelado'")
            if m.get("revela_quando") not in anteriores:
                erros.append(f"marco {mid}: revela_quando precisa ser um marco anterior (a cena de descoberta)")
        if m.get("escolha"):
            _escolha(m, erros)
        if tipo == "decisao":
            desfecho = m.get("desfecho") or {}
            if not 2 <= len(desfecho.get("opcoes") or []) <= 4 or not desfecho.get("como"):
                erros.append(f"marco {mid}: desfecho com 2 a 4 opcoes e 'como'")
        posicao = m.get("posicao")
        if posicao is not None and not (110 <= posicao.get("x", -1) <= 890 and 120 <= posicao.get("y", -1) <= 600):
            erros.append(f"marco {mid}: posicao fora da área segura do mapa (x 110 a 890, y 120 a 600)")
    finais = [m for m in marcos if m.get("tipo") == "decisao"]
    if len(finais) != 1:
        erros.append("marcos: exatamente um marco de decisao (o final)")
    elif marcos[-1] is not finais[0]:
        erros.append("marcos: o marco de decisao é o último")
    escolhas = [m for m in marcos if m.get("escolha")]
    if len(escolhas) != 1:
        erros.append("marcos: exatamente um marco com escolha consequente (o motor guarda uma por missão)")
    return marcos


def _nevoa(e: dict, marcos: list[dict], erros: list[str]) -> None:
    """A névoa do mapa revela o ponto quando o herói chega ao lugar dele. Um marco no lugar da partida nasceria
    revelado, e um na região inteira nunca teria chegada (o motor lê a região como a partida)."""
    partida = (e.get("mapa_entrada") or {}).get("titulo") or e.get("lugar")
    regiao = e.get("mapa_lugar") or e.get("lugar")
    for m in marcos:
        lugar = str(m.get("lugar") or "").casefold().strip()
        if lugar and lugar in {str(partida).casefold().strip(), str(regiao).casefold().strip()}:
            erros.append(f"marco {m.get('id')}: o lugar '{m['lugar']}' é a partida ou a região inteira; dê um lugar próprio, "
                         "senão a névoa do mapa não tem o que revelar")
    # Cartão 358: o crédito local_alcancado é a chegada ao ponto. Se o nome do ponto não tem palavra só dele (cabe
    # no da partida, como "Poço seco" em "Poço seco da praça"), o botão do mapa não leva até lá e o marco trava.
    from app.mapas import chaves_do_mapa

    mapa = {"lugar": regiao, "entrada": {"titulo": partida, "subtitulo": (e.get("mapa_entrada") or {}).get("subtitulo")},
            "objetivos": [{"marco": m.get("id"), "subtitulo": m.get("lugar")} for m in marcos if m.get("id")]}
    chaves = chaves_do_mapa(mapa)
    for m in marcos:
        if m.get("credito") == "local_alcancado" and m.get("lugar") and not chaves.get(f"obj-{m.get('id')}"):
            erros.append(f"marco {m.get('id')}: o lugar '{m['lugar']}' não tem palavra só dele no mapa (repete a partida "
                         "ou outro ponto); com crédito local_alcancado, o botão do mapa não leva até lá")


def _dobrar(texto: str) -> str:
    return " ".join(unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower().split())


def _palavras_de(texto: object) -> set[str]:
    sem = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().lower()
    return {p for p in re.findall(r"[a-z]+", sem) if len(p) >= 4}


def _chefe_sem_nome_antes_da_cena(e: dict, combates: list[dict], besta: dict, erros: list[str]) -> None:
    """Anti-spoiler (cartão 159, checklist da Sol): o objetivo do marco de combate não diz o nome da besta antes da
    cena, se o texto público (título, lugar, objetivo) não o disse. O nome vai no pendente_revelado, com revela_quando
    no marco da descoberta."""
    oculto = _palavras_de(besta.get("nome")) - _palavras_de(" ".join(str(e.get(c) or "") for c in ("titulo", "lugar", "objetivo")))
    for m in combates:
        if m.get("besta") == besta.get("id") and _palavras_de(m.get("pendente")) & oculto:
            erros.append(f"marco {m.get('id')}: o pendente nomeia a besta antes da cena (use pendente_revelado e "
                         "revela_quando)")


def _besta(e: dict, marcos: list[dict], erros: list[str]) -> None:
    combates = [m for m in marcos if m.get("tipo") == "combate"]
    besta = e.get("besta")
    if e.get("ameaca") and besta and any(m.get("besta") == besta.get("id") for m in marcos if m.get("tipo") == "fuga"):
        erros.append("besta: a ameaça invencível não pode ser a besta derrotável")
    if not besta:
        if combates:
            erros.append("besta: marco de combate sem besta declarada")
        return
    if len(combates) != 1 or combates[0].get("besta") != besta.get("id"):
        erros.append("besta: precisa de exatamente um marco de combate apontando para ela (besta: <id>)")
    _chefe_sem_nome_antes_da_cena(e, combates, besta, erros)
    if not ID_MOTOR.match(str(besta.get("id") or "")):
        erros.append("besta.id: snake_case do motor")
    for campo in ("nome", "lore", "pergunta", "pista"):
        if not isinstance(besta.get(campo), str) or not besta[campo].strip():
            erros.append(f"besta: falta '{campo}'")
    if not str(besta.get("pergunta") or "").endswith("?"):
        erros.append("besta.pergunta: termina com '?'")
    if besta.get("tipo") not in TIPOS_CRIATURA:
        erros.append(f"besta.tipo: um de {', '.join(TIPOS_CRIATURA)}")
    nivel = e.get("nivel") if isinstance(e.get("nivel"), int) else 1
    vmin, vmax = faixa_de_vida(nivel)
    cmin, cmax = faixa_de_ca(nivel)
    if not isinstance(besta.get("vida"), int) or not vmin <= besta["vida"] <= vmax:
        erros.append(f"besta.vida: {besta.get('vida')} fora da faixa {vmin} a {vmax} do nível {nivel} (stats de 1 herói)")
    if not isinstance(besta.get("ca"), int) or not cmin <= besta["ca"] <= cmax:
        erros.append(f"besta.ca: {besta.get('ca')} fora da faixa {cmin} a {cmax} do nível {nivel}")
    if not isinstance(besta.get("ataque"), int) or not 2 <= besta["ataque"] <= 4 + nivel:
        erros.append(f"besta.ataque: bônus de 2 a {4 + nivel}")
    if besta.get("dado") not in DADOS or not isinstance(besta.get("qtdDados"), int) or not 1 <= besta["qtdDados"] <= 3:
        erros.append("besta: dado (4, 6, 8, 10 ou 12) e qtdDados de 1 a 3")
    if not isinstance(besta.get("danoMod"), int) or not 0 <= besta["danoMod"] <= 2 + nivel:
        erros.append(f"besta.danoMod: de 0 a {2 + nivel}")
    if besta.get("tipoDano") not in TIPOS_DANO:
        erros.append("besta.tipoDano: um tipo de dano do motor")
    for lista in ("resistencias", "vulnerabilidades", "imunidades"):
        if not set(besta.get(lista) or []) <= set(TIPOS_DANO):
            erros.append(f"besta.{lista}: só tipos de dano do motor")
    # Regras de equilíbrio do bestiário (tests/test_bestiario2.py): no máximo uma de cada, e a arma sempre fere.
    vuln, imune = set(besta.get("vulnerabilidades") or ()), set(besta.get("imunidades") or ())
    if len(vuln) > 1 or len(imune) > 1:
        erros.append("besta: no máximo uma vulnerabilidade e uma imunidade")
    if (vuln | imune) & ARMAS:
        erros.append("besta: vulnerabilidade ou imunidade a dano de arma (contundente, cortante, perfurante) não entra")
    if vuln & (set(besta.get("resistencias") or ()) | imune):
        erros.append("besta: a vulnerabilidade não pode ser também resistência ou imunidade")
    for i, c in enumerate(e.get("capangas") or []):
        if not ID_MOTOR.match(str(c.get("id") or "")) or not isinstance(c.get("vida"), int) or c["vida"] >= besta.get("vida", 0):
            erros.append(f"capangas[{i}]: id do motor e vida menor que a da besta (o motor soma corpos na mesa)")


def consumiveis_do_jogo() -> dict[str, dict]:
    """O catálogo de itens do jogo (app/items.py ITEMS), lido só quando a entrada declara um consumível."""
    import sys

    raiz = str(Path(__file__).resolve().parents[2])
    if raiz not in sys.path:
        sys.path.insert(0, raiz)
    from app.items import ITEMS

    return ITEMS


def _consumivel(c: object, catalogo: dict | None, erros: list[str]) -> None:
    """recompensa.consumivel: {catalogo: <id em app/items.py>, quantidade}. Só item que já existe e é consumível:
    ele entra na entrega da missão pelo nome do catálogo, como a Poção de Cura do guardião, e nunca vira equipamento."""
    if not isinstance(c, dict):
        erros.append("recompensa.consumivel: um mapa {catalogo: <id de app/items.py>, quantidade}")
        return
    for campo in set(c) - {"catalogo", "quantidade"}:
        erros.append(f"recompensa.consumivel.{campo}: só catalogo e quantidade (nome, efeito e raridade vêm do catálogo)")
    cid = c.get("catalogo")
    if not isinstance(cid, str) or not ID_MOTOR.match(cid):
        erros.append("recompensa.consumivel.catalogo: o id snake_case de um consumível de app/items.py (ex.: pocao_cura)")
    else:
        catalogo = consumiveis_do_jogo() if catalogo is None else catalogo
        item = catalogo.get(cid)
        if item is None:
            erros.append(f"recompensa.consumivel.catalogo: '{cid}' não existe em app/items.py (ITEMS)")
        elif item.get("categoria") != "consumivel":
            erros.append(f"recompensa.consumivel.catalogo: '{cid}' é {item.get('categoria') or 'sem categoria'}, "
                         "não consumível (equipamento vai em recompensa.item)")
    qtd = c.get("quantidade", 1)
    lo, hi = QTD_CONSUMIVEL
    if isinstance(qtd, bool) or not isinstance(qtd, int) or not lo <= qtd <= hi:
        erros.append(f"recompensa.consumivel.quantidade: inteiro de {lo} a {hi}")


def _recompensa(e: dict, erros: list[str], consumiveis: dict | None = None) -> None:
    rec = e.get("recompensa") or {}
    if rec.get("xp_runas") != "tabela_do_rank":
        erros.append("recompensa.xp_runas: 'tabela_do_rank' (nunca o XP ou o ouro da carta)")
    for proibido in ("xp", "runas", "po", "ouro", "diamantes"):
        if proibido in rec:
            erros.append(f"recompensa.{proibido}: número de recompensa não entra; sai da tabela do rank")
    if "consumivel" in rec:
        _consumivel(rec["consumivel"], consumiveis, erros)
    item = rec.get("item")
    if not item:
        return
    if not ID_MOTOR.match(str(item.get("id") or "")):
        erros.append("recompensa.item.id: snake_case do motor")
    for campo in ("nome", "nome_entrega", "descricao", "icone"):
        if not isinstance(item.get(campo), str) or not item[campo].strip():
            erros.append(f"recompensa.item: falta '{campo}'")
    if item.get("slot") not in SLOTS:
        erros.append(f"recompensa.item.slot: um de {', '.join(SLOTS)}")
    if item.get("raridade") not in ("comum", "incomum", "raro", "epico", "lendario"):
        erros.append("recompensa.item.raridade: comum, incomum, raro, epico ou lendario")
    efeitos = item.get("efeitos") or []
    if not efeitos:
        erros.append("recompensa.item.efeitos: pelo menos um efeito do motor (sem número de mesa da carta)")
    for ef in efeitos:
        if ef.get("tipo") not in EFEITOS_ITEM:
            erros.append(f"recompensa.item.efeitos: tipo um de {', '.join(EFEITOS_ITEM)} (os que o motor aplica sozinho)")
        bonus = ef.get("bonus")
        if not isinstance(bonus, int) or not 1 <= bonus <= 2:
            erros.append("recompensa.item.efeitos: bônus de +1 ou +2, no padrão de equipment.py")
    if item.get("slot") == "arma":
        if item.get("dado") not in DADOS or item.get("tipoDano") not in TIPOS_DANO or not item.get("categoria"):
            erros.append("recompensa.item: arma precisa de categoria, dado e tipoDano")


def _gancho(e: dict, erros: list[str]) -> None:
    g = e.get("gancho_registro") or {}
    for campo in ("em_jogo", "pergunta", "frase"):
        if not isinstance(g.get(campo), str) or not g[campo].strip():
            erros.append(f"gancho_registro: falta '{campo}'")
    if not str(g.get("pergunta") or "").endswith("?"):
        erros.append("gancho_registro.pergunta: termina com '?'")
    if g.get("forma") not in FORMAS:
        erros.append(f"gancho_registro.forma: uma de {', '.join(FORMAS)}")
    for i, eco in enumerate(g.get("ecos") or []):
        if not all(isinstance(eco.get(c), str) and eco[c] for c in ("id", "se", "frase", "narrador")):
            erros.append(f"gancho_registro.ecos[{i}]: id, se, frase e narrador")
        else:
            try:
                re.compile(eco["se"])
            except re.error:
                erros.append(f"gancho_registro.ecos[{i}].se: expressão inválida")


def _ameaca(e: dict, marcos: list[dict], erros: list[str]) -> None:
    a = e.get("ameaca")
    fugas = [m for m in marcos if m.get("tipo") == "fuga"]
    if not a:
        if fugas:
            erros.append("marco de fuga sem bloco ameaca")
        return
    if e.get("rank") == "E":
        erros.append("ameaca: rank E não tem chefe invencível (régua da §5.5)")
    if a.get("invencivel") is not True:
        erros.append("ameaca.invencivel: true")
    if len(fugas) != 1:
        erros.append("ameaca: exatamente um marco de fuga por missão")
    furt = a.get("furtividade") or {}
    cd = CD_FURTIVIDADE.get(str(e.get("rank")), 12)
    if not isinstance(furt.get("testes"), int) or not 2 <= furt["testes"] <= 4:
        erros.append("ameaca.furtividade.testes: de 2 a 4 testes do motor")
    if not isinstance(furt.get("cd"), int) or abs(furt["cd"] - cd) > 1:
        erros.append(f"ameaca.furtividade.cd: {cd} ±1 no rank {e.get('rank')}")
    for campo in ("id", "nome", "ponto_de_fuga", "refugio", "instrucao_ameaca"):
        if not isinstance(a.get(campo), str) or not a[campo].strip():
            erros.append(f"ameaca: falta '{campo}'")
    if not a.get("rota_da_ameaca") or not a.get("rota_alternativa"):
        erros.append("ameaca: rota_da_ameaca e rota_alternativa (ninguém fica preso por um d20)")
    besta = e.get("besta") or {}
    if a.get("id") and a.get("id") == besta.get("id"):
        erros.append("ameaca: não pode ser a besta do clímax (o crédito da fuga nunca passa por dano)")


def _caca(e: dict, chaves: set[str], bestiario: dict, erros: list[str]) -> None:
    caca = e.get("caca") or []
    if len(caca) > 3:
        erros.append("caca: no máximo 3 espécies por missão")
    for i, c in enumerate(caca):
        onde = f"caca[{i}]"
        especie = c.get("especie")
        if especie not in bestiario and not c.get("candidata"):
            erros.append(f"{onde}: espécie '{especie}' fora do bestiário; registre como candidata: true com motivo")
        pista = c.get("pista") or {}
        if pista.get("tipo") not in PISTAS_CACA:
            erros.append(f"{onde}.pista.tipo: um de {', '.join(PISTAS_CACA)}")
        if pista.get("tipo") != "sonho" and pista.get("onde") not in chaves:
            erros.append(f"{onde}.pista.onde: marco da própria missão (só sonho fica fora de marco)")
        if not pista.get("texto") or (especie and str(especie).replace("_", " ") in str(pista.get("texto", "")).lower()):
            erros.append(f"{onde}.pista.texto: texto sem nomear a espécie")
        if c.get("efeito", "avistada") != "avistada":
            erros.append(f"{onde}.efeito: nesta fase só 'avistada'")


def _assets(e: dict, raiz_entrada: Path, erros: list[str]) -> None:
    a = e.get("assets") or {}
    status = a.get("banner_status")
    if status not in BANNER_STATUS:
        erros.append(f"assets.banner_status: um de {', '.join(BANNER_STATUS)}")
    if status == "provisoria_texto" and not a.get("banner_motivo"):
        erros.append("assets.banner_motivo: banner provisório exige o motivo")
    if status in ("carta", "gerada"):
        origem = a.get("arte_origem")
        if not origem or not (raiz_entrada / origem).is_file():
            erros.append(f"assets.arte_origem: arquivo não encontrado ({origem}); nunca a carta com selo")
    mapa = a.get("mapa") or {}
    casamento = mapa.get("casamento")
    if casamento not in CASAMENTOS:
        erros.append(f"assets.mapa.casamento: um de {', '.join(CASAMENTOS)}")
    if casamento == "aproximado" and mapa.get("conferido_visualmente") is not True:
        erros.append("assets.mapa: casamento aproximado só entra com conferido_visualmente: true (lição do #288)")
    if casamento in ("direto", "aproximado", "gerado"):
        origem = mapa.get("origem")
        if not origem or not (raiz_entrada / origem).is_file():
            erros.append(f"assets.mapa.origem: arquivo não encontrado ({origem})")
    if casamento in ("direto", "aproximado") and not mapa.get("nome_no_pacote"):
        erros.append("assets.mapa.nome_no_pacote: o nome do arquivo no pacote, para a licença")
    if status == "carta" and not a.get("carta_no_pacote"):
        erros.append("assets.carta_no_pacote: o nome da carta no pacote, para a licença")
    formato = a.get("banner_formato", "svg")
    if formato not in BANNER_FORMATOS:
        erros.append(f"assets.banner_formato: um de {', '.join(BANNER_FORMATOS)}")
    if formato == "webp" and status not in ("carta", "gerada"):
        erros.append("assets.banner_formato: webp pede uma arte de origem (banner_status carta ou gerada)")
    topo = a.get("banner_faixa_topo")
    if topo is not None and (formato != "webp" or not isinstance(topo, int) or isinstance(topo, bool) or topo < 0):
        erros.append("assets.banner_faixa_topo: um inteiro ≥ 0, só com banner_formato: webp")


def validar(e: dict, raiz_entrada: Path, bestiario: dict | None = None, consumiveis: dict | None = None) -> list[str]:
    """Todos os problemas da entrada. raiz_entrada resolve os caminhos dos assets; bestiario é o data/bestiario.json;
    consumiveis é o catálogo de itens (app/items.py ITEMS), lido do jogo quando não vem e a entrada declara um."""
    erros: list[str] = []
    _cabecalho(e, erros)
    _mesa(e, erros)
    marcos = _marcos(e, erros)
    chaves = {m.get("id") for m in marcos}
    for i, ator in enumerate(e.get("npcs") or []):
        _ator(ator, i, chaves, erros)
        _ator_na_abertura(e, ator, i, erros)
    if not e.get("npcs"):
        erros.append("npcs: pelo menos um NPC com segredo")
    _nevoa(e, marcos, erros)
    _besta(e, marcos, erros)
    _recompensa(e, erros, consumiveis)
    _gancho(e, erros)
    _ameaca(e, marcos, erros)
    _caca(e, chaves, (bestiario or {}).get("criaturas", {}), erros)
    _assets(e, raiz_entrada, erros)
    for m in marcos:
        if m.get("credito") == "pista_identificada" and not any(a.get("marcoAoIdentificar") == m.get("id") for a in e.get("npcs") or []):
            erros.append(f"marco {m.get('id')}: credito pista_identificada sem NPC com marcoAoIdentificar nele")
        if m.get("credito") == "ponto_achado" and not any(p.get("alimenta") == m.get("id") for p in e.get("pontos") or []):
            erros.append(f"marco {m.get('id')}: credito ponto_achado sem ponto de interesse que o alimente")
    if not erros:
        from app.validar_historias import requisitos_da_missao
        from scripts.gerador.portao import regressoes_da_entrada

        opcoes = {o["id"] for m in marcos for o in (m.get("escolha") or {}).get("opcoes", [])}
        erros.extend(requisitos_da_missao(chaves, e.get("npcs") or [], e.get("caca") or [], opcoes))

        erros.extend(str(d) for d in regressoes_da_entrada(e))
    return erros
