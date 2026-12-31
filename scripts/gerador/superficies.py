"""As superfícies que uma missão gerada ocupa no jogo, calculadas em memória a partir do estado atual do disco.

Nada aqui escreve no disco: planejar() devolve a lista de mudanças (caminho, conteúdo novo, conteúdo atual) e
os conflitos. O CLI (scripts/gerar_missao.py) decide se escreve, se é só --dry-run e se um conflito pede
--force. Rodar duas vezes com a mesma entrada não muda nenhum byte; o id já existente com conteúdo diferente
é conflito e nunca é sobrescrito em silêncio.

Os JSON são reescritos no estilo de cada arquivo (indentação 1 nos registros, 2 nos mapas, sem escapar
acentos, quebra de linha no fim), que é exatamente como eles estão no repositório: o diff mostra só a entrada.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from app import nevoa
from scripts.gerador import assets as _img

MOLDE_ENTRADA = (120, 580)
MOLDE_PRIMEIRO = (400, 470)
MOLDE_ULTIMO = (860, 160)
CAMPOS_ITEM = ("id", "nome", "slot", "categoria", "dado", "maestria", "tipoDano", "propriedades", "efeitos")
STATS_BESTA = ("ataque", "dado", "qtdDados", "danoMod", "tipoDano", "resistencias")
PACOTE_MISSOES = 'Pacote "+75 Missões Prontas para RPG" comprado pelo Erick em 18/12/2026'
PACOTE_MAPAS = "Pacote de mapas comprado pelo Erick em 18/12/2026"
RESSALVA = ("Conteúdo comprado; termos comerciais do vendedor pendentes de confirmação — uso interno no jogo, "
            "mesma exceção do piloto do #288")
# Mapa com casamento "gerado": desenho do próprio projeto, sem termo de vendedor a confirmar.
RESSALVA_PROPRIA = "Original do projeto RPG Multiverso; uso livre no jogo"


@dataclass
class Mudanca:
    caminho: Path
    novo: str | bytes  # bytes: o banner pintado em WebP de verdade
    atual: str | bytes | None

    @property
    def tipo(self) -> str:
        if self.atual is None:
            return "criado"
        return "igual" if self.atual == self.novo else "alterado"


@dataclass
class Plano:
    mudancas: list[Mudanca] = field(default_factory=list)
    conflitos: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    contagens: dict = field(default_factory=dict)
    assets: dict = field(default_factory=dict)


def _ler(caminho: Path, binario: bool = False) -> str | bytes | None:
    if not caminho.is_file():
        return None
    return caminho.read_bytes() if binario else caminho.read_text(encoding="utf-8")


def _json(valor, indent: int) -> str:
    return json.dumps(valor, indent=indent, ensure_ascii=False) + "\n"


def _milhar(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def tipo_do_registro(e: dict) -> str:
    return "contrato" if e["selo_origem"] == "guilda" else "missao_solo"


def porta(e: dict) -> str:
    """Porta de Aventuras derivada (§8.3 do estudo): avulsa sem selo -> Missões; com selo Guilda -> Guilda."""
    return "guilda" if e["selo_origem"] == "guilda" else "missoes"


def posicoes(e: dict) -> list[tuple[int, int]]:
    """Posições dos objetivos: as explícitas da entrada ou a diagonal do molde (entrada embaixo à esquerda)."""
    marcos = e["marcos"]
    n = len(marcos)
    out = []
    for i, m in enumerate(marcos):
        if m.get("posicao"):
            out.append((int(m["posicao"]["x"]), int(m["posicao"]["y"])))
            continue
        t = 0.5 if n == 1 else i / (n - 1)
        out.append((round(MOLDE_PRIMEIRO[0] + t * (MOLDE_ULTIMO[0] - MOLDE_PRIMEIRO[0])),
                    round(MOLDE_PRIMEIRO[1] + t * (MOLDE_ULTIMO[1] - MOLDE_PRIMEIRO[1]))))
    return out


def consumiveis_entregues(e: dict, catalogo: dict | None = None) -> list[str]:
    """recompensa.consumivel vira nomes na entrega (uma vez por herói, na conclusão): o nome do catálogo, repetido
    pela quantidade, como a mochila guarda pilhas. Não vira equipamento nem item de bônus fixo."""
    c = (e.get("recompensa") or {}).get("consumivel")
    if not c:
        return []
    from scripts.gerador.entrada import consumiveis_do_jogo

    nome = (consumiveis_do_jogo() if catalogo is None else catalogo)[c["catalogo"]]["nome"]
    return [nome] * int(c.get("quantidade", 1))


def missao_json(e: dict, info_assets: dict) -> dict:
    """O arquivo data/missoes/<id>.json que app/missoes_geradas.py carrega."""
    from scripts.gerador.entrada import TIPOS_MARCO

    marcos = e["marcos"]
    escolha_marco = next(m for m in marcos if m.get("escolha"))
    esc = escolha_marco["escolha"]
    final = marcos[-1]
    besta = e.get("besta")
    item = (e.get("recompensa") or {}).get("item")
    dados: dict = {
        "id": e["id"],
        "carta": e["carta"],
        "titulo": e["titulo"],
        "lugar": e["lugar"],
        "objetivo": e["objetivo"],
        "cenas": list(e["cenas"]),
        "duracao": e["duracao"],
        "nivel": e["nivel"],
        "rank_minimo": e["rank"],
        "contrato": e["selo_origem"] == "guilda",
        "abertura": e["abertura"],
        "ambiente": dict(e.get("ambiente") or {}),
        "atores": list(e["npcs"]),
        "pontos": list(e.get("pontos") or []),
        "marcos": [{"id": m["id"], "rotulo": m["rotulo"], "tipo": TIPOS_MARCO[m["tipo"]],
                    **({"pericia": m["pericia"]} if m.get("pericia") else {})} for m in marcos],
        "desfecho": {"marco": final["id"], "opcoes": list(final["desfecho"]["opcoes"]), "como": final["desfecho"]["como"]},
        "escolha": {"pergunta": esc["pergunta"], "opcoes": [
            {"id": o["id"], "rotulo": o["rotulo"], "texto": o["texto"], "palavras": list(o["palavras"]),
             "diario": o["diario"], "eco": o["eco"], "efeito": dict(o["efeito"])} for o in esc["opcoes"]]},
    }
    if besta:
        dados["inimigo_final"] = {"id": besta["id"], "nome": besta["nome"], "vida": besta["vida"], "ca": besta["ca"],
                                  **{k: besta[k] for k in STATS_BESTA if k in besta}}
    if item:
        dados["item"] = {**{k: item[k] for k in CAMPOS_ITEM if k in item},
                         "catalogo": {"raridade": item["raridade"], "origem": ["recompensa"], "descricao": item["descricao"]}}
        dados["item_apelidos"] = list(item.get("apelidos") or [])
    entregues = [item["nome_entrega"]] if item else []
    entregues += consumiveis_entregues(e)
    if entregues:
        dados["entrega"] = {"poderes": list((e.get("recompensa") or {}).get("poderes") or []), "itens": entregues}
    if info_assets.get("banner"):
        dados["banner"] = f"{e['id']}.{info_assets['banner'].get('formato', 'svg')}"
    dados["molde"] = {
        "modos": list(e.get("modos") or ["solo", "mesa"]),
        "herois": dict(e.get("herois") or {"min": 1, "max": 8}),
        "selo_origem": e["selo_origem"],
        "porta": porta(e),
        "span_estimado": dict(e["span_estimado"]),
        "marcos": {m["id"]: {"tipo": m["tipo"], "credito": m["credito"]} for m in marcos},
        "escolha": {"marco": escolha_marco["id"], "votavel": True,
                    "eco_voto": {o["id"]: o["eco_voto"] for o in esc["opcoes"]}},
        "capangas": list(e.get("capangas") or []),
        "ameaca": e.get("ameaca"),
        "caca": list(e.get("caca") or []),
        "recompensa_mesa": e.get("recompensa_mesa"),
    }
    dados["assets"] = info_assets
    return dados


def _revelacao_do_marco(m: dict) -> dict:
    """Anti-spoiler (régua do Krampus, app/mapas.pendente_visivel): o marco que guarda uma descoberta declara o texto
    de verdade (pendente_revelado) e o marco anterior cuja cena o revela (revela_quando). Até lá vale o pendente."""
    if not m.get("pendente_revelado"):
        return {}
    return {"pendenteRevelado": m["pendente_revelado"], "revelaQuando": m["revela_quando"]}


def mapa_json(e: dict, com_fundo: bool) -> dict:
    entrada = e.get("mapa_entrada") or {}
    dados: dict = {"id": f"missao-{e['id']}", "roteiroId": e["id"], "lugar": e.get("mapa_lugar") or e["lugar"],
                   "coord": {"largura": 1000, "altura": 700}}
    if com_fundo:
        # O "?v=1" é só marca: o servidor troca pelo hash do arquivo ao entregar o mapa (app.mapas.fundo_versionado).
        # Regerar o SVG com o mesmo nome muda a URL sozinho; não precisa (nem adianta) subir o número aqui.
        dados["fundo"] = f"/static/img/mapas/{e['id']}.svg?v=1"
    dados["entrada"] = {"id": "entrada", "titulo": entrada.get("titulo") or e["lugar"],
                        "subtitulo": entrada.get("subtitulo") or e["lugar"], "x": MOLDE_ENTRADA[0], "y": MOLDE_ENTRADA[1]}
    dados["objetivos"] = [{"marco": m["id"], "subtitulo": m["lugar"], "x": x, "y": y, "pendente": m["pendente"],
                           **_revelacao_do_marco(m)}
                          for m, (x, y) in zip(e["marcos"], posicoes(e))]
    dados["nevoa"] = {"raio": nevoa.raio(dados)}  # toda missão importada nasce com a névoa de exploração
    return dados


def _arquivo(plano: Plano, caminho: Path, novo: str | bytes, force: bool, nome: str) -> None:
    atual = _ler(caminho, binario=isinstance(novo, bytes))
    if atual is not None and atual != novo and not force:
        plano.conflitos.append(f"{nome} já existe com outro conteúdo ({caminho.name})")
    plano.mudancas.append(Mudanca(caminho, novo, atual))


def _entrada_no_registro(plano: Plano, registro: dict, chave: str, valor, force: bool, nome: str) -> None:
    if chave in registro and registro[chave] != valor and not force:
        plano.conflitos.append(f"{nome}: o id {chave} já existe com outro conteúdo")
    registro[chave] = valor


def _banner_svg(plano: Plano, a: dict, pasta: Path, raiz_entrada: Path, mid: str, velho: dict) -> dict:
    """Banner na proporção da carta (2,28:1), WebP embutido em invólucro SVG: <id>.svg e <id>-768.webp (texto)."""
    origem = raiz_entrada / a["arte_origem"]
    sha = _img.sha256(origem)
    destinos = (pasta / f"{mid}.svg", pasta / f"{mid}-768.webp")
    if (velho.get("origem_sha256") == sha and "formato" not in velho and all(d.is_file() for d in destinos)
            and not plano_force(plano)):
        textos = [d.read_text(encoding="utf-8") for d in destinos]
        info = velho
    else:
        credito = (f'arte limpa da carta "{a.get("carta_no_pacote")}" do {PACOTE_MISSOES}' if a["banner_status"] == "carta"
                   else "arte gerada para o projeto (bíblia de estilo, aprovação do Erick por arquétipo)")
        cheio, leve = _img.banner(origem, mid, credito)
        textos = [cheio.svg, leve.svg]
        info = {"origem_sha256": sha, "largura": cheio.largura, "altura": cheio.altura,
                "webp_bytes": cheio.webp_bytes, "webp_768_bytes": leve.webp_bytes,
                "svg_bytes": len(cheio.svg.encode()), "svg_768_bytes": len(leve.svg.encode())}
    for destino, texto in zip(destinos, textos):
        _arquivo(plano, destino, texto, plano_force(plano), f"banner {destino.name}")
    return info


def _banner_pintado(plano: Plano, a: dict, pasta: Path, raiz_entrada: Path, mid: str, velho: dict) -> dict:
    """Banner pintado (banner_formato: webp): faixa 3:1 em WebP de verdade, <id>.webp (1536×512) e <id>-768.webp."""
    origem = raiz_entrada / a["arte_origem"]
    sha = _img.sha256(origem)
    topo = int(a.get("banner_faixa_topo", 0))
    destinos = (pasta / f"{mid}.webp", pasta / f"{mid}-768.webp")
    if (velho.get("origem_sha256") == sha and velho.get("formato") == "webp" and velho.get("faixa_topo") == topo
            and all(d.is_file() for d in destinos) and not plano_force(plano)):
        conteudos = [d.read_bytes() for d in destinos]
        info = velho
    else:
        cheio, leve = _img.banner_pintado(origem, topo)
        conteudos = [cheio.webp, leve.webp]
        info = {"origem_sha256": sha, "formato": "webp", "faixa_topo": topo, "largura": cheio.largura,
                "altura": cheio.altura, "webp_bytes": len(cheio.webp), "webp_768_bytes": len(leve.webp)}
    for destino, conteudo in zip(destinos, conteudos):
        _arquivo(plano, destino, conteudo, plano_force(plano), f"banner {destino.name}")
    return info


def _assets(plano: Plano, e: dict, raiz: Path, raiz_entrada: Path, anterior: dict) -> dict:
    """Prepara banner e mapa. Reaproveita o arquivo do disco quando a origem e o arquivo não mudaram (idempotência
    mesmo com outra versão do Pillow); com --force, prepara de novo (para valer um ajuste no próprio gerador)."""
    a = e["assets"]
    info: dict = {"banner_status": a["banner_status"]}
    mid = e["id"]
    if a.get("banner_motivo"):
        info["banner_motivo"] = a["banner_motivo"]
    if a["banner_status"] in ("carta", "gerada"):
        preparar = _banner_pintado if a.get("banner_formato") == "webp" else _banner_svg
        info["banner"] = preparar(plano, a, raiz / "static/art/banners", raiz_entrada, mid, anterior.get("banner") or {})
    mapa = a["mapa"]
    info["mapa"] = {"casamento": mapa["casamento"], "conferido_visualmente": bool(mapa.get("conferido_visualmente"))}
    if mapa.get("origem"):
        origem = raiz_entrada / mapa["origem"]
        sha = _img.sha256(origem)
        destino = raiz / "static/img/mapas" / f"{mid}.svg"
        velho = anterior.get("mapa") or {}
        if velho.get("origem_sha256") == sha and destino.is_file() and not plano_force(plano):
            texto = destino.read_text(encoding="utf-8")
            info["mapa"] = velho
        else:
            credito = (f'"{mapa.get("nome_no_pacote")}" do {PACOTE_MAPAS}' if mapa["casamento"] != "gerado"
                       else "mapa gerado para o projeto (bíblia de estilo)")
            prep = _img.mapa(origem, mid, credito)
            texto = prep.svg
            info["mapa"] = {**info["mapa"], "origem_sha256": sha, "largura": prep.largura, "altura": prep.altura,
                            "webp_bytes": prep.webp_bytes, "svg_bytes": len(prep.svg.encode())}
        _arquivo(plano, destino, texto, plano_force(plano), f"mapa {destino.name}")
    return info


def plano_force(plano: Plano) -> bool:
    return bool(plano.contagens.get("_force"))


def _licencas(e: dict, info: dict) -> list[str]:
    mid, linhas = e["id"], []
    m = info.get("mapa") or {}
    if m.get("svg_bytes"):
        mapa = e["assets"]["mapa"]
        origem = (f'{PACOTE_MAPAS}: "{mapa.get("nome_no_pacote")}"' if mapa["casamento"] != "gerado"
                  else "Mapa gerado para o projeto")
        linhas.append(
            f"| `static/img/mapas/{mid}.svg` | {origem}, reduzido a WebP {m['largura']}×{m['altura']} "
            f"({_milhar(m['webp_bytes'])} B) e embutido em base64 neste SVG, porque o canal de push só transporta "
            f"texto UTF-8 | {RESSALVA if mapa['casamento'] != 'gerado' else RESSALVA_PROPRIA} | {_milhar(m['svg_bytes'])} B | "
            f"Fundo do mapa da missão {mid} ({e['titulo']}). "
            + (f"Casamento {mapa['casamento']} de mapas do pacote, carta {e['carta']:02d}" if mapa["casamento"] != "gerado"
               else "Desenho original do projeto, nenhum asset de pacote")
            + "; gerado por scripts/gerar_missao.py. |")
    b = info.get("banner") or {}
    if b.get("formato") == "webp":
        origem = (f'{PACOTE_MISSOES}: arte limpa (sem o selo) da carta "{e["assets"].get("carta_no_pacote")}"'
                  if e["assets"]["banner_status"] == "carta" else "Arte gerada para o projeto")
        linhas.append(
            f"| `static/art/banners/{mid}.webp` e `static/art/banners/{mid}-768.webp` | {origem}: faixa 3:1 na largura "
            f"toda a partir da linha {b['faixa_topo']}, reduzida a WebP {b['largura']}×{b['altura']} e 768×256 | "
            f"{RESSALVA if e['assets']['banner_status'] == 'carta' else RESSALVA_PROPRIA} | "
            f"{_milhar(b['webp_bytes'])} B e {_milhar(b['webp_768_bytes'])} B | Banner pintado da missão {mid}; gerado por "
            f"scripts/gerar_missao.py. |")
    if b.get("svg_bytes"):
        origem = (f'{PACOTE_MISSOES}: arte limpa (sem o selo) da carta "{e["assets"].get("carta_no_pacote")}"'
                  if e["assets"]["banner_status"] == "carta" else "Arte gerada para o projeto")
        linhas.append(
            f"| `static/art/banners/{mid}.svg` e `static/art/banners/{mid}-768.webp` | {origem} ({b['largura']}×"
            f"{b['altura']}), reduzida a WebP ({_milhar(b['webp_bytes'])} B; versão de 768 px: "
            f"{_milhar(b['webp_768_bytes'])} B) e embutida em base64 em invólucro SVG, porque o canal de push só "
            f"transporta texto UTF-8. O arquivo `-768.webp` guarda o mesmo invólucro SVG: a convenção de dois tamanhos "
            f"pede o nome, e o frontend só pede a versão -768 de nomes `.webp` (banner.js) | "
            f"{RESSALVA if e['assets']['banner_status'] == 'carta' else RESSALVA_PROPRIA} | "
            f"{_milhar(b['svg_bytes'])} B e {_milhar(b['svg_768_bytes'])} B | Banner da missão {mid}; gerado por "
            f"scripts/gerar_missao.py. |")
    return linhas


def _texto_licencas(atual: str, e: dict, linhas: list[str], plano: Plano, force: bool) -> str:
    ancora = "\nNão entraram no repositório:"
    if ancora not in atual:
        raise ValueError("LICENSES-ASSETS.md: não achei o fim da tabela de assets")
    # O banner mudou de formato (svg -> webp): a linha do formato antigo sai da tabela.
    banners = {f"| `static/art/banners/{e['id']}.{ext}` e `static/art/banners/{e['id']}-768.webp`" for ext in ("svg", "webp")}
    vigentes = {linha.split(" | ", 1)[0] for linha in linhas}
    for velha in [x for x in atual.split("\n") if x.split(" | ", 1)[0] in banners - vigentes]:
        if not force:
            plano.conflitos.append(f"LICENSES-ASSETS.md: o banner de {e['id']} mudou de formato (use --force)")
        atual = atual.replace(velha + "\n", "")
    for linha in linhas:
        prefixo = linha.split(" | ", 1)[0]
        existente = next((x for x in atual.split("\n") if x.split(" | ", 1)[0] == prefixo), None)
        if existente == linha:
            continue
        if existente is not None:
            if not force:
                plano.conflitos.append(f"LICENSES-ASSETS.md: linha de {prefixo} já existe com outro texto")
            atual = atual.replace(existente, linha)
        else:
            i = atual.index(ancora)
            # A tabela termina numa linha em branco antes do parágrafo: a linha nova entra no fim da tabela.
            fim = atual[:i].rstrip("\n")
            atual = fim + "\n" + linha + "\n" + atual[i:]
    return atual


def _texto_arte_ia(atual: str, item_id: str, icone: str, plano: Plano, force: bool) -> str:
    inicio = atual.index('\n "itens": {\n')
    fim = atual.index("\n },", inicio)
    bloco = atual[inicio:fim]
    linha = f'  "{item_id}": "{icone}"'
    existente = re.search(rf'^  "{re.escape(item_id)}": "([^"]*)",?$', bloco, re.M)
    if existente:
        if existente.group(1) != icone:
            if not force:
                plano.conflitos.append(f"static/arte-ia.js: o item {item_id} já tem outro ícone")
            bloco = bloco.replace(existente.group(0), existente.group(0).replace(existente.group(1), icone))
        return atual[:inicio] + bloco + atual[fim:]
    bloco = bloco.rstrip(",") + ",\n" + linha
    return atual[:inicio] + bloco + atual[fim:]


def _contagem_mapeamento(mapa: dict, e: dict, plano: Plano) -> None:
    tipo, rank = tipo_do_registro(e), e["rank"]
    hoje, alvo = mapa["distribuicao"]["hoje"], mapa["distribuicao"]["alvo"]
    antes = next((c for c in mapa["conteudos"] if c["id"] == e["id"]), None)
    plano.contagens["distribuicao"] = {"tipo": tipo, "rank": rank, "hoje_antes": hoje[tipo][rank], "alvo_antes": alvo[tipo][rank]}
    if antes and antes["status"] == "jogavel":
        hoje[antes["tipo"]][antes["rank"]] -= 1
    hoje[tipo][rank] += 1
    alvo[tipo][rank] = max(alvo[tipo][rank], hoje[tipo][rank])
    plano.contagens["distribuicao"].update({"hoje_depois": hoje[tipo][rank], "alvo_depois": alvo[tipo][rank]})


def _conteudo_mapeamento(e: dict) -> dict:
    g = e["gancho_registro"]
    return {"id": e["id"], "tipo": tipo_do_registro(e), "nome": e["titulo"], "rank": e["rank"], "rank_no_codigo": e["rank"],
            "registro": "CATALOG", "nivel": e["nivel"], "status": "jogavel", "arcos": [], "universo": None,
            "ganchos": {"em_jogo": g["em_jogo"], "pergunta": g["pergunta"], "virada": g.get("virada") or "",
                        "proximo": g.get("proximo") or "", "forma": g["forma"]}}


def _gancho(e: dict) -> dict:
    g = e["gancho_registro"]
    ecos = [{k: eco[k] for k in ("id", "se", "frase", "proximo", "narrador") if k in eco} for eco in g.get("ecos") or []]
    return {"em_jogo": g["em_jogo"], "pergunta": g["pergunta"], "virada": g.get("virada") or None, "frase": g["frase"],
            "proximo": g.get("proximo") or None, "forma": g["forma"], "ecos": ecos}


def _besta_bestiario(besta: dict) -> dict:
    return {"tipo": besta["tipo"], "vulnerabilidades": list(besta.get("vulnerabilidades") or []),
            "imunidades": list(besta.get("imunidades") or []), "lore": besta["lore"], "pergunta": besta["pergunta"],
            "pista": besta["pista"]}


def planejar(e: dict, raiz: Path, raiz_entrada: Path, force: bool = False) -> Plano:
    """Todas as mudanças da missão, sem escrever nada."""
    plano = Plano(contagens={"_force": force})
    mid = e["id"]
    caminho_missao = raiz / "data/missoes" / f"{mid}.json"
    anterior = json.loads(caminho_missao.read_text(encoding="utf-8")).get("assets", {}) if caminho_missao.is_file() else {}
    info = _assets(plano, e, raiz, raiz_entrada, anterior)
    plano.assets = info

    # Ids que não podem colidir com conteúdo feito à mão (catálogo, itens, bestiário).
    _colisoes(plano, e, raiz, force)

    _arquivo(plano, caminho_missao, _json(missao_json(e, info), 1), force, "missão")
    _arquivo(plano, raiz / "data/mapas" / f"missao-{mid}.json", _json(mapa_json(e, bool(info["mapa"].get("svg_bytes"))), 2),
             force, "mapa")

    caminho = raiz / "data/bestiario.json"
    atual = caminho.read_text(encoding="utf-8")
    bestiario = json.loads(atual)
    antes_b = len(bestiario["criaturas"])
    if e.get("besta"):
        _entrada_no_registro(plano, bestiario["criaturas"], e["besta"]["id"], _besta_bestiario(e["besta"]), force, "bestiário")
    plano.mudancas.append(Mudanca(caminho, _json(bestiario, 1), atual))

    caminho = raiz / "data/ganchos.json"
    atual = caminho.read_text(encoding="utf-8")
    ganchos = json.loads(atual)
    _entrada_no_registro(plano, ganchos["conteudos"], mid, _gancho(e), force, "ganchos")
    plano.mudancas.append(Mudanca(caminho, _json(ganchos, 1), atual))

    caminho = raiz / "docs/referencias/mapeamento.json"
    atual = caminho.read_text(encoding="utf-8")
    mapa = json.loads(atual)
    _contagem_mapeamento(mapa, e, plano)
    novo = _conteudo_mapeamento(e)
    conteudos = mapa["conteudos"]
    i = next((k for k, c in enumerate(conteudos) if c["id"] == mid), None)
    if i is not None:
        if conteudos[i] != novo and not force:
            plano.conflitos.append(f"mapeamento: o id {mid} já existe com outro conteúdo")
        conteudos[i] = novo
    else:
        ultimo = max((k for k, c in enumerate(conteudos) if c["tipo"] == novo["tipo"] and c["status"] == "jogavel"), default=len(conteudos) - 1)
        conteudos.insert(ultimo + 1, novo)
    antes_bh = mapa["bestiario_hoje"]
    criaturas_novas = len(bestiario["criaturas"]) - antes_b
    mapa["bestiario_hoje"] = antes_bh + criaturas_novas
    plano.contagens["bestiario_hoje"] = (antes_bh, mapa["bestiario_hoje"])
    plano.contagens["bestiario_json"] = (antes_b, len(bestiario["criaturas"]))
    plano.mudancas.append(Mudanca(caminho, _json(mapa, 1), atual))

    caminho = raiz / "LICENSES-ASSETS.md"
    atual = caminho.read_text(encoding="utf-8")
    plano.mudancas.append(Mudanca(caminho, _texto_licencas(atual, e, _licencas(e, info), plano, force), atual))

    item = (e.get("recompensa") or {}).get("item")
    if item:
        caminho = raiz / "static/arte-ia.js"
        atual = caminho.read_text(encoding="utf-8")
        plano.mudancas.append(Mudanca(caminho, _texto_arte_ia(atual, item["id"], item["icone"], plano, force), atual))
    plano.contagens.pop("_force", None)
    return plano


def aplicar(plano: Plano) -> list[Mudanca]:
    """Escreve no disco só o que mudou; devolve as mudanças escritas."""
    escritas = [m for m in plano.mudancas if m.tipo != "igual"]
    for m in escritas:
        m.caminho.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(m.novo, bytes):
            m.caminho.write_bytes(m.novo)
        else:
            m.caminho.write_text(m.novo, encoding="utf-8")
    return escritas


def _colisoes(plano: Plano, e: dict, raiz: Path, force: bool) -> None:
    """O id da missão, da besta e do item não podem ser de conteúdo feito à mão (nem --force resolve)."""
    import sys

    if str(raiz) not in sys.path:
        sys.path.insert(0, str(raiz))
    from app import dados_missoes
    from app.engine.equipment import EQUIPMENT
    from app.missions import CATALOG

    # O que o jogo carregou do importador não é "feito à mão"; o que está em raiz/data/missoes é o estado atual.
    ja_carregadas = {m["id"]: m for m in dados_missoes.missoes()}
    pasta = raiz / "data/missoes"
    gerados = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(pasta.glob("*.json"))} if pasta.is_dir() else {}
    mio = gerados.get(e["id"])
    if e["id"] in CATALOG and e["id"] not in ja_carregadas:
        plano.conflitos.append(f"catálogo: o id {e['id']} é de uma missão feita à mão (nem --force resolve)")
    item = (e.get("recompensa") or {}).get("item")
    itens_gerados = {(m.get("item") or {}).get("id") for m in [*ja_carregadas.values(), *gerados.values()]}
    if item and item["id"] in EQUIPMENT and item["id"] not in itens_gerados:
        plano.conflitos.append(f"equipamento: o id {item['id']} já é de outro item (nem --force resolve)")
    if item and any((m.get("item") or {}).get("id") == item["id"] for mid, m in gerados.items() if mid != e["id"]):
        plano.conflitos.append(f"equipamento: o item {item['id']} já é de outra missão gerada")
    besta = e.get("besta")
    bestas_geradas = {mid: m["inimigo_final"]["id"] for mid, m in gerados.items() if m.get("inimigo_final")}
    if besta and besta["id"] in {b for mid, b in bestas_geradas.items() if mid != e["id"]}:
        plano.conflitos.append(f"bestiário: a besta {besta['id']} já é de outra missão gerada")
    if besta and not mio:
        criaturas = json.loads((raiz / "data/bestiario.json").read_text(encoding="utf-8"))["criaturas"]
        if besta["id"] in criaturas:
            plano.conflitos.append(f"bestiário: a besta {besta['id']} já tem ficha feita à mão (escolha outro id; nem --force resolve)")
    if force:
        plano.conflitos = [c for c in plano.conflitos if "nem --force" in c]
