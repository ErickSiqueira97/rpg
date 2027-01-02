"""Fluxo do jogador novato: sugestão de ficha, deck inicial, PE, modais e textos."""

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.catalog import concept_class_hits, normalize_quero, resolve_quero

STATIC = Path(__file__).resolve().parent.parent / "static"


# ------------------------------------------------------------------ item 1: sugestão de ficha


@pytest.mark.parametrize(
    "texto, classe",
    [
        ("um caçador fraco que acha um grimório e evolui sozinho", "grimorista"),
        ("uma grimorista que estuda livros proibidos", "grimorista"),
        ("um guerreiro que protege a vila", "espadachim"),
        ("uma ladina esperta das ruas", "sombra"),
        ("uma curandeira de aldeia", "devoto"),
        ("um caçador de monstros errante", "cacador"),
        ("um mago jovem e curioso", "grimorista"),
    ],
)
def test_sugestao_mapeia_o_conceito_para_a_classe(texto, classe):
    build = asyncio.run(resolve_quero(texto))
    assert build["classe"] == classe
    assert build["resumo"].startswith("Sugeri: ")


def test_conceito_ganha_da_ia_quando_ela_ignora_a_pista():
    class Gateway:
        def __init__(self):
            self.mensagens = []

        async def stream(self, _route, messages, *, expect, temperature):
            self.mensagens.append(messages)
            yield SimpleNamespace(text=json.dumps({
                "classe": "exorcista", "arquetipo_id": "vampiro_devorador", "raca": "noturno",
                "origemId": "estudante_de_exorcismo", "confianca": 0.9, "motivo": "sombrio",
            }))

    gateway = Gateway()
    build = asyncio.run(resolve_quero("um caçador fraco que acha um grimório e evolui sozinho", gateway))
    assert build["classe"] == "grimorista"
    assert build["raca"] != "noturno"
    assert "grimório" in build["resumo"]
    prompt = gateway.mensagens[0][0]["content"]
    # O modelo recebe o catálogo real e é obrigado a usar só itens dele.
    for trecho in ("grimorista: Grimorista", "noturno: Noturno", "erudito: Erudito", "SÓ itens do catálogo"):
        assert trecho in prompt


def test_ia_escolhe_classe_raca_e_origem_validas_do_catalogo():
    class Gateway:
        async def stream(self, _route, _messages, *, expect, temperature):
            yield SimpleNamespace(text=json.dumps({
                "classe": "grimorista", "arquetipo_id": "", "raca": "miudo", "origemId": "nobre_decadente",
                "confianca": 0.8, "motivo": "estudioso de livros antigos",
            }))

    build = asyncio.run(resolve_quero("estudioso de tomos antigos e esquecidos", Gateway()))
    assert (build["classe"], build["raca"], build["origemId"]) == ("grimorista", "miudo", "nobre_decadente")
    assert set(build["bonusOrigem"]) <= {"intelecto", "percepcao", "essencia"}


def test_ia_com_ids_inventados_e_descartada():
    class Gateway:
        async def stream(self, _route, _messages, *, expect, temperature):
            yield SimpleNamespace(text=json.dumps({
                "classe": "necromago", "arquetipo_id": "lich", "raca": "elfo", "origemId": "x",
                "confianca": 0.95, "motivo": "inventado",
            }))

    build = asyncio.run(resolve_quero("zorblax", Gateway()))
    assert build["precisaEscolha"] is True


def test_classe_sem_arquetipo_monta_ficha_valida():
    from app.engine.sheet import apply_origin_bonus
    from app.catalog import origin_by_id

    build = asyncio.run(resolve_quero("um bardo viajante"))
    assert build["classe"] == "idolo"
    apply_origin_bonus(build["atributos"], build["bonusOrigem"], origin_by_id(build["origemId"])["atributos"])


def test_nome_de_personagem_protegido_e_explicado():
    build = asyncio.run(resolve_quero("quero ser o goku"))
    assert build["nomeProtegido"] == "Goku"
    assert "nomeProtegido" not in asyncio.run(resolve_quero("uma ladina esperta"))


def test_caçador_de_monstros_nao_conta_o_cacador_de_dentro_duas_vezes():
    hits = concept_class_hits(normalize_quero("um caçador de monstros"))
    assert hits["cacador"]["termos"] == ["cacador de monstros"]


def test_tela_da_sugestao_nao_sobrescreve_o_nome_e_tem_trocar():
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    inicio = js.index("function preencherFichaSugerida(data)")
    corpo = js[inicio:js.index("async function resolverQuero(")]
    assert 'querySelector("#nome").value = data.nome' not in corpo
    assert "O nome pedido não entra na ficha" not in js
    assert '"Trocar"' in corpo and "abrirTroca" in corpo
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert 'id="nome-protegido"' in html


# ------------------------------------------------------------------ item 2: barra de baixo no celular


def test_conteudo_do_lobby_reserva_a_altura_da_barra_e_a_area_segura():
    css = (STATIC / "gravura.css").read_text(encoding="utf-8")
    bloco = css[css.index("Novato no celular (dez/2026)"):]
    assert "--barra-baixo: calc(4.6rem + env(safe-area-inset-bottom))" in bloco
    assert "body:has(#lobby:not([hidden])) { padding-bottom: var(--barra-baixo); }" in bloco
    assert "scroll-padding-bottom" in bloco
    # Boneco encolhe em tela baixa; licença das técnicas deixa de grudar na barra.
    assert ".inv-vitrine { max-width: clamp(" in bloco
    assert ".tec-srd { position: static" in (STATIC / "tecnicas.css").read_text(encoding="utf-8")  # baixa com o hub


def test_apagar_personagem_e_a_lixeira_do_cartao_e_sempre_pede_confirmacao():
    # UX-3 tirou "Apagar personagem" do rodapé do hub e pôs no menu "⋯"; a limpeza do herói (21/12) trocou o ⋯ por
    # uma lixeira em cada cartão. Continua longe de toque acidental: a lixeira só chama apagarPersonagem, que
    # pergunta antes (rpgConfirmar) e só depois manda o DELETE.
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert 'id="hub-apagar"' not in html and "hub-menu" not in html and "hub-cabecalho" not in html
    assert 'class="hub-rodape"' not in html
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    cartoes = js[js.index("async function carregarFichas()"):js.index("\nfunction ", js.index("async function carregarFichas()"))]
    assert cartoes.count('className = "ficha-apagar"') == 1 and "apagarPersonagem(ficha)" in cartoes
    apagar = js[js.index("async function apagarPersonagem(ficha)"):js.index("\n}\n", js.index("async function apagarPersonagem(ficha)"))]
    assert apagar.index("await rpgConfirmar(") < apagar.index("if (!ok) return;") < apagar.index('method: "DELETE"')


# ------------------------------------------------------------------ item 3: deck inicial e Jogar


def test_deck_inicial_respeita_o_limite_e_poe_ataque_primeiro():
    from app.techniques import TECNICAS, deck_inicial, limite_deck, montar_deck_inicial

    sheet = {"viaId": "rancor", "reserva": "pacto", "nivel": 1, "classeId": "exorcista"}
    attributes = {"forca": 8, "agilidade": 10, "vigor": 12, "percepcao": 13, "intelecto": 10, "essencia": 15}
    ids = deck_inicial(sheet, attributes)
    assert ids and len(ids) <= limite_deck(sheet, attributes)
    assert TECNICAS[ids[0]]["modo"] == "ataque"
    assert montar_deck_inicial(sheet, attributes) == len(ids)
    assert sheet["deck"] == ids
    assert montar_deck_inicial(sheet, attributes) == 0  # não mexe em deck já montado


def test_ficha_sem_tecnicas_nao_ganha_deck():
    from app.techniques import deck_inicial

    assert deck_inicial({"reserva": "nenhuma", "nivel": 1}, {"intelecto": 10}) == []


@pytest.mark.asyncio
async def test_criar_heroi_monta_deck_e_cartao_informa(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        token = (await http.post("/api/cadastro", json={"usuario": "novato", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        body = {"nome": "Mor", "origem": "Estudante de Exorcismo", "origemId": "estudante_de_exorcismo",
                "arquetipo": "Exorcista", "classe": "exorcista", "raca": "humano", "via": "rancor",
                "atributos": {"forca": 8, "agilidade": 12, "vigor": 13, "percepcao": 10, "intelecto": 14, "essencia": 15},
                "bonusOrigem": {"essencia": 2, "intelecto": 1}}
        criado = await http.post("/api/personagens", headers=headers, json=body)
        assert criado.status_code == 200, criado.text
        assert criado.json()["deckInicial"] >= 1
        lista = (await http.get("/api/personagens", headers=headers)).json()
        fichas = lista.get("personagens", lista) if isinstance(lista, dict) else lista
        resumo = fichas[0]["tecnicasDeck"]
        assert resumo["usaTecnicas"] is True and resumo["deck"] == criado.json()["deckInicial"]


def test_jogar_leva_a_preparacao_e_avisa_deck_vazio():
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    # Redesenho de Heróis (19/12): o "Jogar" saiu do cartão do herói (a missão começa em Aventuras); o aviso do deck
    # vazio continua antes de "Preparar e iniciar".
    aventuras = (STATIC / "aventuras.js").read_text(encoding="utf-8")
    assert "function irParaPreparacao()" in js and "!(await conferirDeck(cidadePersonagemId))) return;" in aventuras
    assert '"Montei seu deck inicial. Você pode trocar na Árvore."' in js
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert 'id="jogar-aviso-deck"' in html and "Montar deck" in html and "Jogar assim mesmo" in html


# ------------------------------------------------------------------ item 4: modais em tela cheia


def test_modais_de_criacao_e_loja_ocupam_a_tela_no_celular_e_prendem_o_foco():
    css = (STATIC / "gravura.css").read_text(encoding="utf-8")
    bloco = css[css.index("item 4: no celular, criação e loja ocupam a tela inteira"):]
    assert "#ficha-dialog[open], dialog.loja[open]" in bloco and "height: 100dvh" in bloco
    assert "html:has(dialog:modal), html:has(dialog:modal) body { overflow: hidden; }" in bloco
    assert "scroll-padding-bottom" in bloco  # a tabela de Resultado sobe acima do rodapé fixo
    assert "dialog.loja[open] .loja-abas" in bloco and "repeat(3, minmax(0, 1fr))" in bloco
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert '<script defer src="/static/foco-modal.js?v=' in html
    assert 'id="fechar-ficha-topo"' in html


# ------------------------------------------------------------------ item 5: coerência


def _turno_rancor(acao, vida_inimigo=30, deck=("rancor_toque", "rancor_grito"), reserva="pacto", via="rancor"):
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_tecnicas import _turno

    sheet = {"classeId": "exorcista", "nivel": 1, "reserva": reserva, "viaId": via, "peMax": 2, "deck": list(deck)}
    mundo = {"vida": 30, "vidaMax": 30, "pe": 2, "peMax": 2, "energia": 2, "inimigos": [
        {"id": "alvo", "nome": "Guarda", "vida": vida_inimigo, "vidaMax": 30, "ca": 1, "ativo": True, "zona": "perto"}]}
    return sheet, _turno(sheet, acao, mundo)


def test_custo_de_pe_igual_na_lista_na_carta_e_na_barra():
    from app.techniques import TECNICAS, carta, estado_tecnicas, regra

    attrs = {"forca": 8, "agilidade": 10, "vigor": 12, "percepcao": 13, "intelecto": 10, "essencia": 15}
    sheet, toque = _turno_rancor("uso Toque do Rancor no Guarda")
    lista = {t["id"]: t for t in estado_tecnicas(sheet, attrs)["tecnicas"]}
    # Toque do Rancor é truque (círculo 0): grátis na lista, na carta, na regra e no motor.
    assert lista["rancor_toque"]["custoPe"] == 0
    assert carta(TECNICAS["rancor_toque"], sheet, attrs, "preparada")["custoPe"] == 0
    assert regra(TECNICAS["rancor_toque"], sheet, attrs)["custoPe"] == 0
    assert toque["mundo"]["pe"] == 2 and "grátis" in toque["linhas"][0] and "-0 PE" not in toque["linhas"][0]
    _sheet, grito = _turno_rancor("lanço Grito de Mágoa no Guarda")
    assert lista["rancor_grito"]["custoPe"] == 2 and grito["mundo"]["pe"] == 0 and "-2 PE" in grito["linhas"][0]


def test_reserva_marcial_mostra_o_mesmo_custo_que_o_motor_cobra():
    from app.techniques import TECNICAS, carta, custo_pe

    sheet = {"classeId": "sombra", "nivel": 1, "reserva": "marcial", "viaId": "folego_interior"}
    assert custo_pe(1, "marcial") == 1
    assert carta(TECNICAS["folego_selo_fogo"], sheet, {"agilidade": 15}, "preparada")["custoPe"] == 1


def test_golpe_que_zera_o_ultimo_inimigo_encerra_o_combate_no_mesmo_turno():
    _sheet, res = _turno_rancor("uso Toque do Rancor no Guarda", vida_inimigo=1)
    mundo = res["mundo"]
    assert all(int(e.get("vida") or 0) <= 0 for e in mundo["inimigos"])
    assert not (mundo.get("iniciativa") or {}).get("ativa")


def test_marcador_do_mapa_usa_texto_neutro_antes_de_cumprir():
    from app.mapas import mapa_da_missao

    titulos = lambda m: {n["id"]: n["titulo"] for n in m["nos"]}  # noqa: E731
    previa = titulos(mapa_da_missao("farol-de-vespera"))
    assert previa["obj-causaDescoberta"] == "Investigar o farol"
    assert "descoberta" not in " ".join(previa.values()).lower()
    feito = titulos(mapa_da_missao("farol-de-vespera", {"progressoConclusao": {"causaDescoberta": True}}))
    assert feito["obj-causaDescoberta"] == "Causa do farol descoberta"
    for arquivo in (Path(__file__).resolve().parent.parent / "data" / "mapas").glob("missao-*.json"):
        assert all(o.get("pendente") for o in json.loads(arquivo.read_text(encoding="utf-8"))["objetivos"]), arquivo.name


def test_criacao_avisa_atributo_da_classe_e_resultado_acompanha_os_cliques():
    from app.catalog import public_catalog

    assert {c["id"]: c["atributo"] for c in public_catalog()["classes"]}["exorcista"] == "essencia"
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert '"Essa classe usa " + nome + " para atacar; seu " + nome + " está em "' in js
    assert "renderizarResultadoLocal();" in js
    assert '"Um combate começa!"' in js and '"Último golpe"' in js


# ------------------------------------------------------------------ item 6: textos e botões


def test_textos_e_botoes_do_novato():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    css = (STATIC / "gravura.css").read_text(encoding="utf-8")
    # UX5-02 (R5): o Feedback mora uma vez só, no menu da conta (o "Enviar feedback" da Aparência saiu).
    assert ">Relatar<" not in html and 'aria-label="Fale com a gente"' in html and 'id="abrir-feedback-menu"' not in html
    assert "Enter envia · Shift+Enter quebra a linha." in html and "Enter age" not in html
    assert ":is(#jogo, #grupo-partida, #torre) .acao-dica-teclas { display: none; }" in css
    # UX-1: navegação igual no saguão e na missão; o Feedback volta ao topo da missão (antes ficava só no menu).
    assert "body:has(#jogo:not([hidden])) > .barra-superior #abrir-feedback { display: none; }" not in css
    ux = (STATIC / "ux.css").read_text(encoding="utf-8")
    assert "body:has(:is(#jogo, #grupo-mesa, #torre):not([hidden])) > .barra-superior #abrir-feedback:not([hidden]) { display: inline-flex; }" in ux  # mesa espelho: a mesma barra na mesa
    assert "Técnicas que você leva para a missão" in html and "registro, não valida disponibilidade" not in js
    cota = (STATIC / "cota.js").read_text(encoding="utf-8")
    assert '"turnos ilimitados hoje"' in cota and "sem teto" not in js
    # Tocar de novo em "Heróis" sai da tela cheia de Técnicas; chevron com 3rem (48 px).
    assert '#tela-tab-herois").addEventListener("click"' in js
    assert ".tec-voltar { width: var(--toque-fino); height: var(--toque-fino);" in css
    assert "--toque-fino: 3rem;" in (STATIC / "styles.css").read_text(encoding="utf-8")


def test_retrato_neutro_quando_a_gravura_nao_bate_com_o_corpo():
    js = (STATIC / "retrato.js").read_text(encoding="utf-8")
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    # Noturno tem gravura feminina: corpo masculino cai no estudo neutro; autômato serve a qualquer corpo.
    assert 'noturno: "feminino"' in js and 'automato: "neutro"' in js
    assert 'return !corpo || arte === "neutro" || arte === corpo;' in js
    assert "racaComArte(ctx && ctx.racaId, ctx && ctx.corpo)" in js
    assert app.count('corpo: ficha.corpo || ""') == 3
    assert "radio.addEventListener(\"change\", atualizarRetratoCriacao)" in app


# ------------------------------------------------------------------ item 7: primeiro turno


@pytest.mark.asyncio
async def test_dicas_do_primeiro_turno_so_na_primeira_missao_e_somem_de_vez(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        token = (await http.post("/api/cadastro", json={"usuario": "novata", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        body = {"nome": "Iara", "origem": "Estudante de Exorcismo", "origemId": "estudante_de_exorcismo",
                "arquetipo": "Exorcista", "classe": "exorcista", "raca": "humano", "via": "rancor",
                "atributos": {"forca": 8, "agilidade": 12, "vigor": 13, "percepcao": 10, "intelecto": 14, "essencia": 15},
                "bonusOrigem": {"essencia": 2, "intelecto": 1}}
        heroi = (await http.post("/api/personagens", headers=headers, json=body)).json()["id"]
        primeira = (await http.post("/api/sagas", headers=headers, json={"personagemId": heroi})).json()["id"]
        assert (await http.get(f"/api/sagas/{primeira}", headers=headers)).json()["dicasPrimeiroTurno"] is True
        segunda = (await http.post("/api/sagas", headers=headers, json={"personagemId": heroi})).json()["id"]
        assert (await http.get(f"/api/sagas/{segunda}", headers=headers)).json()["dicasPrimeiroTurno"] is False
        ruim = await http.post("/api/eu/preferencias", headers=headers, json={"dicasPrimeiroTurnoVistas": False})
        assert ruim.status_code == 400
        ok = await http.post("/api/eu/preferencias", headers=headers, json={"dicasPrimeiroTurnoVistas": True})
        assert ok.status_code == 200
        assert (await http.get(f"/api/sagas/{primeira}", headers=headers)).json()["dicasPrimeiroTurno"] is False


def test_textos_do_primeiro_contato():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "RPG de texto com um Mestre que narra as suas escolhas. Crie um herói em 2 minutos e jogue na hora." in html
    assert "narrador de IA" not in html.split('class="auth-pitch"')[1].split("</p>")[0]
    assert "Opcional, mas deixa o narrador mais fiel ao seu herói." in html
    assert html.count("data-conta-letras") == 3 and '"/" + campo.maxLength + " caracteres"' in js
    # Cartão 375: as dicas do primeiro turno nascem com a tela da missão, no componente único.
    tela = (STATIC / "missao-tela.js").read_text(encoding="utf-8")
    for dica in ("Escreva o que você faz ou toque numa sugestão.", "Se houver risco, o Mestre decide o teste e rola o d20; na mesa, você só toca para ver o dado cair.", "O resultado muda a história."):
        assert dica in tela
    assert "dicasPrimeiroTurnoVistas: true" in js


# ------------------------------------------------------------------ item 8: recompensa do guardião


def test_recompensa_do_guardiao_so_depois_de_superado_e_uma_vez():
    from app.missions import STARTER
    from app.poderes_mundo import recompensa_do_guardiao
    from app.story import initial_world
    from tests.test_conclusao_missoes import _hero

    world = initial_world(_hero(), STARTER)
    assert recompensa_do_guardiao(world) is None  # guardião de pé
    world["progressoConclusao"]["guardiaoDerrotado"] = True
    premio = recompensa_do_guardiao(world)
    assert premio == {"xp": 25, "item": "Poção de Cura", "linha": "Você ganhou 25 XP e encontrou Poção de Cura."}
    world["recompensaGuardiaoPaga"] = True
    assert recompensa_do_guardiao(world) is None


@pytest.mark.asyncio
async def test_turno_que_supera_o_guardiao_paga_e_mostra_a_linha(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        token = (await http.post("/api/cadastro", json={"usuario": "vencedora", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        sheet = {"nome": "Rizzo", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        heroi = (await http.post("/api/personagens", headers=headers, json=sheet)).json()["id"]
        user_id = app.state.store.user_by_token(token).id
        saga_id = (await http.post("/api/sagas", headers=headers, json={"personagemId": heroi})).json()["id"]
        assert (await http.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"abertura": True})).status_code == 200
        xp_antes = app.state.store.get_character(user_id, heroi).sheet.get("xp", 0)
        world = app.state.store.saga_memory(user_id, saga_id)["mundo"]
        world["inimigos"][0]["vida"] = 0
        world["progressoConclusao"]["guardiaoDerrotado"] = True  # o motor marcou a queda
        app.state.store.save_world(user_id, saga_id, world)
        turno = await http.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"texto": "respiro fundo e olho a torre"})
        assert turno.status_code == 200, turno.text
        assert turno.json()["recompensa"] == "Você ganhou 25 XP e encontrou Poção de Cura."
        depois = app.state.store.saga_memory(user_id, saga_id)["mundo"]
        assert depois["inventario"].count("Poção de Cura") == world["inventario"].count("Poção de Cura") + 1
        # +25 do guardião; o Chamado do Poço pode somar o dele no mesmo turno (objetivos do dia).
        ganho = app.state.store.get_character(user_id, heroi).sheet["xp"] - xp_antes
        assert ganho >= 25 and ganho % 25 == 0
        outro = await http.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"texto": "subo a escada da torre"})
        assert outro.json()["recompensa"] is None
    app.state.store.close()


def test_linha_de_recompensa_aparece_no_registro():
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "if (data.recompensa) {" in js and 'premio.className = "recompensa-linha";' in js
