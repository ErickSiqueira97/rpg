"""Mapas em dois níveis (saga e missão) no mesmo contrato e no mesmo renderizador."""

import json
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.mapas import mapa_da_missao, mapa_da_saga, validar_mapas
from app.missions import CATALOG
from app.sagas import ATOS

HTML = Path("static/index.html").read_text(encoding="utf-8")
APP = Path("static/app.js").read_text(encoding="utf-8")
MAPA_JS = Path("static/mapa.js").read_text(encoding="utf-8")
MAPA_CSS = Path("static/mapa.css").read_text(encoding="utf-8")
CAMPOS_NO = {"id", "tipo", "titulo", "subtitulo", "x", "y", "estado", "icone", "progresso", "objetivos", "acao",
             "rotuloEstado", "requisito", "visitado", "npcs", "itens"}


def _contrato(mapa):
    assert set(mapa) >= {"id", "titulo", "tipo", "lugar", "coord", "nos", "arestas", "leyenda"}
    ids = {n["id"] for n in mapa["nos"]}
    for no in mapa["nos"]:
        assert set(no) == CAMPOS_NO, no["id"]  # 'segredo' nunca sai do servidor
        if no["tipo"] in {"ato", "local", "objetivo"}:
            assert no["subtitulo"], no["id"]  # o lugar é obrigatório
        assert 0 <= no["x"] <= mapa["coord"]["largura"] and 0 <= no["y"] <= mapa["coord"]["altura"]
    for aresta in mapa["arestas"]:
        assert aresta["de"] in ids and aresta["para"] in ids


def test_todos_os_atos_e_missoes_tem_mapa():
    assert validar_mapas() == []
    for rid in list(CATALOG) + list(ATOS):
        _contrato(mapa_da_missao(rid))


def test_mapa_da_saga_para_heroi_novo():
    mapa = mapa_da_saga("cicatriz-do-multiverso", {})
    _contrato(mapa)
    atos = [n for n in mapa["nos"] if n["tipo"] == "ato"]
    assert len(atos) == 6 and all(a["subtitulo"] for a in atos)
    assert atos[0]["estado"] == "disponivel" and atos[0]["progresso"]["total"] > 0 and atos[0]["acao"]["tipo"] == "abrirAto"
    assert all(a["estado"] == "bloqueado" and a["objetivos"] == [] for a in atos[1:])  # ato fechado não revela objetivos
    # nem o lugar: nada de "Poço do Avesso", "Metrônomo" ou "Nó Primordial" antes da hora
    assert all(a["subtitulo"] == "Sob a névoa" for a in atos[1:])
    texto = json.dumps([n for n in mapa["nos"] if n["estado"] == "bloqueado"], ensure_ascii=False)
    for futuro in ("Poço do Avesso", "Metrônomo", "Aquarela", "Cinzário", "Nó Primordial"):
        assert futuro not in texto, futuro
    letreiros = json.dumps(mapa["letreiros"], ensure_ascii=False)  # a gravura também não antecipa lugares
    assert mapa["letreiros"] and all(futuro not in letreiros for futuro in ("Poço do Avesso", "Metrônomo", "Aquarela", "Cinzário", "Nó Primordial"))
    ocultos = [n for n in mapa["nos"] if n["tipo"] == "local" and n["estado"] == "bloqueado"]
    # Cada ponto sob a névoa tem um nome neutro numerado (antes eram 5 "Terra incógnita" iguais).
    assert ocultos and [n["titulo"] for n in ocultos] == [f"Terra incógnita {i}" for i in range(1, len(ocultos) + 1)]
    em_curso = mapa_da_saga("cicatriz-do-multiverso", {}, {atos[0]["acao"]["id"]})
    assert next(n for n in em_curso["nos"] if n["id"] == "ato-1")["estado"] == "atual"


def test_mapa_da_missao_mostra_onde_estou_e_o_que_falta():
    mapa = mapa_da_missao("cicatriz-ato-1", {"progressoConclusao": {"registrosExaminados": True}, "local": "Cais e tabernas de Véspera"})
    _contrato(mapa)
    estados = {n["id"]: n["estado"] for n in mapa["nos"]}
    assert estados["obj-registrosExaminados"] == "concluido" and estados["obj-relatosConfrontados"] == "disponivel"
    jogador = next(n for n in mapa["nos"] if n["tipo"] == "jogador")
    assert jogador["subtitulo"] == "Cais e tabernas de Véspera"


def test_nada_da_biblia_do_mestre_no_mapa():
    texto = json.dumps([mapa_da_saga("cicatriz-do-multiverso", {})] + [mapa_da_missao(r) for r in list(CATALOG) + list(ATOS)], ensure_ascii=False)
    for proibido in ("MITOLOGIA", "segredo", "revelacao", "evento_global", "elenco"):
        assert proibido not in texto


def test_um_renderizador_e_uma_entrada_por_tela():
    assert "window.rpgMapa = { montar, atualizar, destruir, abrir," in MAPA_JS
    # Tela cheia é o mesmo componente (montar dentro de um diálogo), não um segundo mapa.
    assert "const inst = montar({ ...op, alvo: corpo, cobrir: true });" in MAPA_JS
    # Cartão 375: a bússola nasce do componente único (static/missao-tela.js).
    tela = (Path(__file__).resolve().parent.parent / "static" / "missao-tela.js").read_text(encoding="utf-8")
    assert 'id: id("missao-bussola")' in tela and "rpgMapa.abrir(" in APP
    assert "fetch(" not in MAPA_JS and "innerHTML" not in MAPA_JS
    assert '"mp-camada-" + nome' in MAPA_JS and '.mp-no[data-id]' in MAPA_JS  # camada não se confunde com nó
    assert 'camadas.contador.append(s("g", { class: "mp-contador-g"' in MAPA_JS and '"aria-hidden": "true" },' in MAPA_JS  # contador fora do botão
    assert '"/" + no.progresso.total + " objetivos"' in MAPA_JS  # nome acessível contém o "0/4" visível
    assert 'if (!(no.tipo === "local" && no.estado === "bloqueado")) g.append(s("rect", { class: "mp-plaqueta"' in MAPA_JS  # "Terra incógnita" não se repete na carta
    assert 'class: "mp-num"' in MAPA_JS  # cada ponto sob a névoa leva o seu número
    assert "dados.letreiros || []" in MAPA_JS and 'class: "mp-letreiro"' in MAPA_JS  # letreiros da carta, decorativos
    aventuras = Path("static/aventuras.js").read_text(encoding="utf-8")
    assert 'id: id("missao-mapa")' in tela and '"prep-mapa"' in aventuras and 'tela-tab-mapa' not in HTML
    assert APP.count("rpgMapa.montar(") == 1 and aventuras.count("rpgMapa.montar(") == 1  # a missão e a prévia: o mesmo componente
    assert HTML.index("static/mapa.js") < HTML.index("static/app.js") and "static/mapa.css" in HTML


@pytest.mark.asyncio
async def test_apis_trazem_o_mapa_como_campo_opcional(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "cartografa", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        campanhas = (await client.get("/api/campanhas", headers=headers)).json()
        assert campanhas["sagas"][0]["atos"] and campanhas["sagas"][0]["mapa"]["tipo"] == "saga"
        missoes = (await client.get("/api/missoes")).json()["missoes"]
        for m in missoes:
            assert m["titulo"] and m["lugar"] and m["mapaId"] == "missao-" + m["id"] and m["mapa"]["tipo"] == "missao" and m["objetivos"]
    app.state.store.close()


# ---------------------------------------------------------------- teste manual dos mapas (1a, 1b, 2b)


def test_1a_cartao_do_ponto_da_saga_traz_estado_progresso_objetivos_e_requisito():
    mapa = mapa_da_saga("cicatriz-do-multiverso", {}, {"cicatriz-ato-1": {"registrosExaminados": True}})
    nos = {n["id"]: n for n in mapa["nos"]}
    ato1 = nos["ato-1"]
    assert ato1["rotuloEstado"] == "Em andamento" and ato1["progresso"] == {"atual": 1, "total": 4}
    assert [o["estado"] for o in ato1["objetivos"]].count("concluido") == 1
    assert ato1["acao"] == {"tipo": "abrirAto", "id": "cicatriz-ato-1"}  # "Ir para a aventura"
    assert nos["ato-2"]["rotuloEstado"] == "Bloqueado" and nos["ato-2"]["requisito"] == "Conclua o Ato 1"
    assert nos["ato-3"]["requisito"] == "Conclua o Ato 2"
    # Lugar visível ligado ao ato jogável: estado em texto (não "Pendente"), progresso e a mesma aventura.
    vespera = nos["local-vespera"]
    assert vespera["rotuloEstado"] == "Em andamento" and vespera["progresso"] == {"atual": 1, "total": 4}
    assert vespera["acao"]["tipo"] == "abrirAto" and vespera["subtitulo"].startswith("Ato 1")
    assert nos["local-farol"]["rotuloEstado"] == "Bloqueado" and nos["local-farol"]["requisito"].startswith("Conclua o Ato")
    assert nos["local-poco"]["requisito"] == "Conclua o Ato 1"  # sob a névoa: diz o que abre o lugar
    assert "Pendente" not in {n["rotuloEstado"] for n in mapa["nos"]}
    assert mapa["resumo"].startswith("1 de 6 atos disponível")


def test_1b_voce_esta_aqui_so_com_aventura_ativa_do_heroi():
    sem = mapa_da_saga("cicatriz-do-multiverso", {})
    assert not any(n["estado"] == "atual" for n in sem["nos"])
    assert "atual" not in {l["estado"] for l in sem["leyenda"]}  # a legenda não promete o que não aparece
    com = mapa_da_saga("cicatriz-do-multiverso", {}, {"cicatriz-ato-1"})
    atuais = [n for n in com["nos"] if n["estado"] == "atual"]
    assert [n["id"] for n in atuais] == ["ato-1"]
    assert "atual" in {l["estado"] for l in com["leyenda"]}
    # O anel dourado pulsa só se o jogador aceita movimento.
    assert "mp-aqui" in MAPA_JS and "@keyframes mp-pulso" in MAPA_CSS
    assert "prefers-reduced-motion: reduce" in MAPA_CSS


def test_2b_voce_esta_aqui_exatamente_sobre_o_no_atual():
    mapa = mapa_da_missao("cicatriz-ato-1", {"progressoConclusao": {"registrosExaminados": True}, "local": "Cais e tabernas de Véspera"})
    jogador = next(n for n in mapa["nos"] if n["tipo"] == "jogador")
    no = next(n for n in mapa["nos"] if n["id"] == "obj-relatosConfrontados")
    assert (jogador["x"], jogador["y"]) == (no["x"], no["y"])
    # Sem local conhecido: a entrada (onde a missão começa), não o próximo objetivo (Fase 0, item 5).
    mapa = mapa_da_missao("cicatriz-ato-1", {"progressoConclusao": {}})
    jogador = next(n for n in mapa["nos"] if n["tipo"] == "jogador")
    alvo = next(n for n in mapa["nos"] if n["id"] == "entrada")
    assert (jogador["x"], jogador["y"]) == (alvo["x"], alvo["y"])


def test_2e_2f_missao_marca_visitados_npcs_e_itens_no_ponto():
    world = {"progressoConclusao": {"registrosExaminados": True}, "local": "Cais e tabernas de Véspera", "lugar": "Véspera",
             "npcs": [{"nome": "Maíra", "papel": "estivadora", "local": "Cais e tabernas de Véspera"}, {"nome": "Tomé"},
                      {"nome": "Fugitivo", "fugiu": True}],
             "apresentados": ["Maíra", "Tomé", "Fugitivo"],
             "objetos": [{"id": "caixa", "nome": "a caixa de Maíra", "local": "Salinas do Relento"},
                         {"id": "livro", "nome": "o livro", "portador": "protagonista"}]}
    nos = {n["id"]: n for n in mapa_da_missao("cicatriz-ato-1", world)["nos"]}
    assert nos["entrada"]["visitado"] and nos["obj-registrosExaminados"]["visitado"] and nos["obj-relatosConfrontados"]["visitado"]
    assert not nos["obj-bocaDoPoco"]["visitado"]
    assert [n["nome"] for n in nos["obj-relatosConfrontados"]["npcs"]] == ["Maíra", "Tomé"]  # sem local: acompanha a cena
    assert nos["obj-bocaDoPoco"]["itens"] == ["a caixa de Maíra"]  # não vai para a entrada, que só cita a região
    assert all(not n["itens"] or n["id"] == "obj-bocaDoPoco" for n in nos.values())


def test_tela_cheia_abre_enquadrada_com_controles_no_mapa_e_teclado():
    # 1c, 2d: enquadrar = a carta inteira cabe (nada de "cobrir" a tela e cortar o título da carta).
    assert "function vistaInteira(inst)" in MAPA_JS and "if (hh < H) { hh = H; w = H / r; }" in MAPA_JS
    assert 'foco: "jogador"' not in APP  # a missão abre enquadrada, não ampliada no herói
    # Ajuste 2 (20/12): os controles ficam DENTRO do mapa, no canto de baixo (antes, numa faixa embaixo da carta, vazavam
    # por cima do conteúdo de baixo em tela cheia); "Enquadrar" escrito no mapa largo, só o ícone no estreito.
    assert 'h("div", "mp-zoom")' in MAPA_JS and "quadro.append(zoomUi);" in MAPA_JS and "mp-zoom-fora" not in MAPA_JS + MAPA_CSS
    assert '"Enquadrar o mapa todo"' in MAPA_JS and 'h("span", "mp-zoom-texto", " Enquadrar")' in MAPA_JS
    assert ".mp-zoom { position: absolute; z-index: 2; right: 0.4rem; bottom: 0.4rem;" in MAPA_CSS
    # A tela cheia em fluxo: sem a grade 1fr/auto que encolhia a 1ª linha e fazia o zoom vazar sobre o conteúdo.
    assert "grid-template-rows: minmax(0, 1fr) auto" not in MAPA_CSS
    # 4: foco na carta, atalhos e descrição do estado geral.
    assert 'inst.svg.setAttribute("tabindex", "0")' in MAPA_JS and 'inst.svg.setAttribute("aria-describedby", resumo.id)' in MAPA_JS
    for tecla in ("ArrowLeft", "ArrowUp", '"+"', '"-"', "0:", "Enter"):
        assert tecla in MAPA_JS, tecla
    # 1g: arrastar não seleciona texto; foco por teclado em anel dourado.
    assert "user-select: none" in MAPA_CSS and ".mp-svg:focus { outline: none; }" in MAPA_CSS
    # 1d (revisto em 21/12): o "Ver como lista" saiu a pedido do Erick — a tela do mapa é só mapa; os
    # pontos sob a névoa são os losangos numerados na própria carta, sem a lista em texto.
    assert "Ver como lista" not in MAPA_JS and "mp-lista" not in MAPA_JS + MAPA_CSS
    # 1f: ato fechado ganha o selo "sob a névoa" no lugar da miniatura apagada.
    historias = Path("static/historias.js").read_text(encoding="utf-8")
    assert "seloNevoa(" in historias and "Disponível após o Ato anterior" in historias
    # 3: moldura, botões e rótulos seguem a tinta ativa.
    for tinta in ("carmim", "violeta", "rosa_antigo"):
        assert f':root[data-tinta="{tinta}"] .mp {{' in MAPA_CSS


def test_rotulo_nunca_sai_do_mapa():
    # Ajuste 2 (20/12): cada rótulo é medido contra a área visível do svg: desliza para dentro, troca de lado ou some
    # (também quando o próprio ponto está fora da vista); os botões de zoom contam como obstáculo.
    corpo = MAPA_JS[MAPA_JS.index("function evitarSobreposicao(inst)"):MAPA_JS.index("function ajustarPlaquetas(inst)")]
    assert "const area = inst.svg.getBoundingClientRect();" in corpo
    assert "px < area.left || px > area.right || py < area.top || py > area.bottom" in corpo
    assert "for (const dy of espelho ? [0, espelho] : [0])" in corpo
    assert "colocadas.push({ left: zoomUi.left - 4" in corpo
    # O oculto vence o "tela larga mostra todos" (no computador os rótulos ocultos ficavam empilhados).
    assert '.mp .mp-no .mp-rotulo.mp-rotulo[data-oculto="true"] { display: none; }' in MAPA_CSS


def test_mapa_abre_animado_e_respeita_movimento_reduzido():
    assert 'dialogo.dataset.movimento = op.reduzirMovimento ? "reduzido" : "normal";' in MAPA_JS
    bloco = MAPA_CSS[MAPA_CSS.index("@keyframes mp-abre"):]
    assert "@media (prefers-reduced-motion: no-preference)" in bloco
    assert '.mp-tela-cheia[open][data-movimento="normal"] { animation: mp-abre' in bloco


def test_fundo_do_importador_na_proporcao_da_carta():
    # 21/12/2026: os fundos que o importador gera (static/img/mapas/*.svg) guardavam a arte do pacote em
    # 1600×900 (16:9) numa carta de 1000×700 (10:7). O navegador encaixa o SVG na moldura com meet, então
    # sobravam faixas de papel em cima e embaixo na folha de detalhes (print do Erick nas Minas do Rei Sem
    # Sombra). O gerador recorta a arte na proporção da carta; este teste impede o próximo lote de regredir.
    import re

    raiz = Path(__file__).resolve().parents[1]
    for caminho in sorted((raiz / "data" / "mapas").glob("*.json")):
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        fundo = dados.get("fundo") or ""
        if not fundo.startswith("/static/img/mapas/"):
            continue
        arquivo = raiz / fundo.split("?")[0].lstrip("/")
        raiz_svg = re.search(r'<svg[^>]*width="(\d+)" height="(\d+)"', arquivo.read_text(encoding="utf-8"))
        assert raiz_svg, f"{arquivo.name}: invólucro sem width/height"
        largura, altura = int(raiz_svg.group(1)), int(raiz_svg.group(2))
        coord = dados["coord"]
        assert abs(largura / altura - coord["largura"] / coord["altura"]) < 0.01, (
            f"{arquivo.name}: fundo {largura}×{altura} fora da proporção da carta "
            f"{coord['largura']}×{coord['altura']} de {dados['id']}")


def test_fundo_da_missao_do_evento_e_mapa_pintado():
    # 21/12/2026 (noite): a missão do evento de Natal entrou com o fundo como esquema vetorial sobre
    # pergaminho (desenho chapado, sem textura) e a prévia no modal leu "mapa não produzido" no print
    # do Erick — sob a névoa densa, só aparecia papel bege com marcadores flutuando. O fundo virou
    # pintura raster (grimdale-arte/pintar_mapa.py, fora do repo). Este teste mede a pintura, não o
    # gosto: blocos quase lisos (preenchimento chapado) e o gradiente médio de luz. O esquema antigo
    # marcava 38% de blocos lisos e gradiente 4,8; a pintura marca 17% e 8,0; os battlemaps pintados
    # do pacote ficam abaixo de 1% de lisos e acima de 10 de gradiente.
    import base64
    import io
    import re

    import numpy as np
    from PIL import Image

    raiz = Path(__file__).resolve().parents[1]
    missao = json.loads((raiz / "data" / "missoes" / "longa-geada-de-vau-das-candeias.json").read_text(encoding="utf-8"))
    assert missao["assets"]["mapa"]["conferido_visualmente"] is True
    dados = json.loads((raiz / "data" / "mapas" / "missao-longa-geada-de-vau-das-candeias.json").read_text(encoding="utf-8"))
    arquivo = raiz / dados["fundo"].split("?")[0].lstrip("/")
    webp = base64.b64decode(re.search(r"base64,([A-Za-z0-9+/\n=]+)", arquivo.read_text(encoding="utf-8")).group(1))
    img = Image.open(io.BytesIO(webp)).convert("L").resize((320, 224))
    a = np.asarray(img, dtype=np.float32)
    blocos = a.reshape(28, 8, 40, 8).transpose(0, 2, 1, 3).reshape(28 * 40, 64)
    lisos = float((blocos.std(axis=1) < 3.0).mean())
    gradiente = float((np.abs(np.diff(a, axis=1)).mean() + np.abs(np.diff(a, axis=0)).mean()) / 2)
    assert lisos <= 0.30, f"fundo chapado demais ({lisos:.0%} de blocos lisos): parece esquema, não pintura"
    assert gradiente >= 6.0, f"fundo sem textura (gradiente {gradiente:.1f}): parece esquema, não pintura"


def test_fundo_sai_com_a_versao_do_conteudo_do_arquivo():
    # 21/12/2026: o #349 trocou o conteúdo dos 4 fundos do importador (1600×900 → 1600×1120) sem mudar a URL
    # ("...svg?v=1", escrita no JSON do mapa). Todo /static/...?v= sai com cache de um ano (immutable), e a URL do
    # fundo vem da API, não de um HTML/JS/CSS que o app/estaticos.py reescreve: quem já tinha o arquivo velho ficou
    # com ele, e a prévia da Cripta mostrava a faixa bege. O ?v= que sai para o navegador é o hash do arquivo.
    import hashlib

    raiz = Path(__file__).resolve().parents[1]
    vistos = 0
    for caminho in sorted((raiz / "data" / "mapas").glob("missao-*.json")):
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        mapa = mapa_da_missao(dados.get("roteiroId") or dados["id"][len("missao-"):])
        if not mapa:
            continue
        declarado = dados.get("fundo") or "/static/art/mapa-local.svg?v=3"
        arquivo = raiz / declarado.split("?")[0].lstrip("/")
        esperado = hashlib.sha256(arquivo.read_bytes()).hexdigest()[:10]
        assert mapa["fundo"] == declarado.split("?")[0] + "?v=" + esperado, (caminho.name, mapa["fundo"])
        vistos += 1
    assert vistos >= 4
    for saga_id in ("cicatriz-do-multiverso", "colmeia-de-bronze"):
        fundo = (mapa_da_saga(saga_id, None) or {}).get("fundo")
        if fundo:
            assert not fundo.endswith("?v=3") and "?v=" in fundo, (saga_id, fundo)


def test_mudou_o_svg_do_fundo_muda_a_url_entregue(tmp_path, monkeypatch):
    import shutil

    from app import mapas
    from app.estaticos import Versoes

    raiz = Path(__file__).resolve().parents[1]
    copia = tmp_path / "static"
    (copia / "img" / "mapas").mkdir(parents=True)
    svg = copia / "img" / "mapas" / "cripta-de-khorval.svg"
    shutil.copy(raiz / "static" / "img" / "mapas" / "cripta-de-khorval.svg", svg)
    monkeypatch.setattr(mapas, "_ESTATICOS", Versoes(copia))

    antes = mapa_da_missao("cripta-de-khorval")["fundo"]
    assert antes.startswith("/static/img/mapas/cripta-de-khorval.svg?v=") and not antes.endswith("?v=1")
    assert mapa_da_missao("cripta-de-khorval")["fundo"] == antes  # mesmo arquivo, mesma URL: o cache vale
    svg.write_text(svg.read_text(encoding="utf-8").replace('viewBox="0 0 1600 1120"', 'viewBox="0 0 1600 900"'), encoding="utf-8")
    depois = mapa_da_missao("cripta-de-khorval")["fundo"]
    assert depois != antes and depois.startswith("/static/img/mapas/cripta-de-khorval.svg?v=")
    # Sem o arquivo em disco, sai o fundo como foi declarado no JSON.
    svg.unlink()
    assert mapa_da_missao("cripta-de-khorval")["fundo"] == "/static/img/mapas/cripta-de-khorval.svg?v=1"
    assert mapas.fundo_versionado("https://exemplo.invalido/x.svg?v=1") == "https://exemplo.invalido/x.svg?v=1"
    assert mapas.fundo_versionado(None) is None


# --------------------------------------------------------------------------- cartão 159: objetivos sem o chefe
# Sol, auditoria 141: o objetivo nomeava o chefe antes da cena ("Encarar a Lebre Borrão" desde o primeiro turno, num
# contrato cujo texto público só fala dos coelhos-de-tinta). O marco do chefe mostra um caminho ou um lugar até a cena
# de descoberta (o marco anterior); depois dela, o nome volta. Só fica o que o texto público já dizia.

# Papel genérico, sem nome próprio (como "a fera"): o Guardião do Farol é o tutorial da primeira missão.
CHEFE_SEM_NOME = {("farol-de-vespera", "guardiaoDerrotado")}


def _palavras(texto):
    import re
    import unicodedata

    sem = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode().lower()
    return {p for p in re.findall(r"[a-z]+", sem) if len(p) >= 4}


def test_objetivo_antes_da_descoberta_nao_nomeia_o_chefe_e_volta_depois():
    from app.mapas import _dados, objetivo_do_marco
    from app.missions import CATALOG
    from app.previa import objetivo_publico

    guardados = 0
    for roteiro, script in CATALOG.items():
        dados = _dados(f"missao-{roteiro}")
        if not dados or not script.final_enemy:
            continue
        publico = _palavras(" ".join([script.title, script.place, script.objective, objetivo_publico(script)]))
        chefe = _palavras(script.final_enemy[1]) - publico  # o que só a cena conta
        for obj in dados.get("objetivos") or []:
            if (roteiro, obj["marco"]) in CHEFE_SEM_NOME:
                continue
            antes = objetivo_do_marco(roteiro, obj["marco"], "", {}, {})
            assert not (_palavras(antes) & chefe), (roteiro, antes)
            if obj.get("pendenteRevelado"):
                guardados += 1
                depois = objetivo_do_marco(roteiro, obj["marco"], "", {obj["revelaQuando"]: True}, {})
                assert depois == obj["pendenteRevelado"], roteiro
    assert guardados >= 33  # os 31 deste cartão e os dois da Longa Geada


def test_404_mapa_usa_o_local_da_cena_sem_trocar_a_regiao_da_previa():
    rid = "cicatriz-ato-1"
    regiao = mapa_da_missao(rid)["lugar"]
    local = "Cais e tabernas de Véspera"
    assert mapa_da_missao(rid, {"local": local, "lugar": "Véspera"})["lugar"] == local
    assert mapa_da_missao(rid, {"lugar": local})["lugar"] == local
    assert mapa_da_missao(rid)["lugar"] == regiao
