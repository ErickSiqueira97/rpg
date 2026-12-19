"""Fase 1d, cluster das telas: saga e missão solo, loja, catálogo de técnicas, rankings e celular.

Um teste (ou mais) por bug do relatório; motor puro, sem rede e sem IA. Os testes de JS ficam em
tests/js/fase1d-telas.test.mjs.
"""

import copy

from app import desfecho
from app.catalog import ensure_level_one_marks
from app.engine.npcs import mundo_publico
from app.engine.sheet import blank_sheet
from app.mapas import mapa_da_missao
from app.missions import SAL, STARTER
from app.saga_herdeiros import ATO_1
from app.story import Character, apply_engine_updates, apply_patch, initial_world, validate_narrator_patch

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
SEM_TESTE = {"testes": [], "inimigoCaiu": False}
COM_TESTE = {"testes": [{"resultado": "sucesso"}], "inimigoCaiu": False}


def _hero():
    return Character("c", "u", "Wendel", "Gume", "cacador", "", ATTRS, ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _turno(world, texto, patch=None, progresso=SEM_TESTE):
    antes = copy.deepcopy(world)
    limpo, updates = validate_narrator_patch(world, dict(patch or {}), texto, progresso=progresso)
    novo = apply_patch(world, limpo)
    apply_engine_updates(novo, updates)
    desfecho.atualizar(novo, antes, updates)
    return novo, updates


# ------------------------------------------------------------------ bug 1: a saga saltava o objetivo


def _herdeiros_com_testemunha_morta():
    world = initial_world(_hero(), ATO_1)
    for chave in ("casaConhecida", "loboSuperado"):
        world["progressoConclusao"][chave] = True
    for inimigo in world.get("inimigos") or []:
        if inimigo.get("final"):
            inimigo.update({"ativo": False, "superado": True})
    world["inimigos"] = [*(world.get("inimigos") or []), {"id": "npc-iris", "nome": "Íris Têmpera", "vida": 0, "vidaMax": 11,
                                                         "ca": 13, "ativo": False, "deNpc": True}]
    return world


def test_bug1_marco_impossivel_fica_pulado_no_turno_do_evento_e_a_tela_diz_pulado():
    world = _herdeiros_com_testemunha_morta()
    decide = "Defendo o Lúcio diante da Casa: ele não roubou a Brasa."
    world, _ = _turno(world, decide)
    assert not world.get("fimLiberado")
    assert desfecho.estado_dos_marcos(world)["testemunhaIdentificada"] == "atual"
    world, _ = _turno(world, "Já disse: defendo o Lúcio, ele fica comigo diante da Casa.")
    # O fim liberou neste turno: o marco impossível é registrado agora como pulado, antes da decisão final.
    assert world["fimLiberado"] == "decisoes"
    assert world["progressoConclusao"]["testemunhaIdentificada"] == desfecho.CONTORNADO
    marcos = {m["id"]: m["estado"] for m in mundo_publico(world)["marcosConclusao"]}
    assert marcos["testemunhaIdentificada"] == "pulado"
    assert marcos["casaConhecida"] == "feito" and marcos["destinoDaAcusacao"] == "atual"
    # A decisão final ainda fecha a missão, como antes.
    tela = mundo_publico(world)["decisaoFinal"]
    assert tela["liberado"] and tela["contornados"] == ["Quem viu o ladrão da Brasa descoberto"]
    world, _ = _turno(world, tela["opcoes"][0]["texto"])
    assert world["objetivoStatus"] == "concluida"


def test_bug1_narrador_nao_salta_o_objetivo_da_missao_com_marcos():
    world = initial_world(_hero(), STARTER)
    original = world["objetivo"]
    world, _ = _turno(world, "Olho em volta do cais.", {"objetivo": "Decidir o destino da caixa"})
    assert world["objetivo"] == original
    publico = mundo_publico(world)
    assert publico["etapaAtual"] == "Investigar o farol"
    assert [m["estado"] for m in publico["marcosConclusao"]] == ["atual", "pendente", "pendente"]
    # O rumo mudou de fato (objetivo desviado): aí o narrador troca o objetivo.
    world, _ = _turno(world, "Desisto do farol e vou embora com a caixa.", {"objetivo": "Fugir com a caixa", "objetivoStatus": "desviada"})
    assert world["objetivo"] == "Fugir com a caixa"
    assert "etapaAtual" not in mundo_publico(world)


def test_bug1_mapa_conta_pulado_a_parte():
    world = initial_world(_hero(), STARTER)
    world["progressoConclusao"]["causaDescoberta"] = desfecho.CONTORNADO
    mapa = mapa_da_missao("farol-de-vespera", world)
    no = next(n for n in mapa["nos"] if n["id"] == "obj-causaDescoberta")
    assert no.get("pulado") and no["rotuloEstado"] == "Pulado pela história"
    assert no["objetivos"][0]["estado"] == "pulado" and no["titulo"] == "Investigar o farol"
    assert mapa["resumo"].startswith("0 de 3 objetivos concluídos, 1 pulado pela história")


# ------------------------------------------------------------------ bug 3: missão solo (marcos, mapa e NPC da cena)


def test_bug3_marco_cumprido_atualiza_a_tela_no_mesmo_turno():
    world = initial_world(_hero(), STARTER)
    world, updates = _turno(world, "Examino as marcas da escadaria do farol.", {"marcos": {"causaDescoberta": True}}, COM_TESTE)
    assert updates["marcos"] == {"causaDescoberta": True}
    publico = mundo_publico(world)
    assert publico["progressoConclusao"]["causaDescoberta"] is True
    assert [m["estado"] for m in publico["marcosConclusao"]][:2] == ["feito", "atual"]
    assert publico["mapa"]["resumo"].startswith("1 de 3 objetivos concluídos")


def test_bug3_mapa_vai_ao_ponto_do_marco_cumprido_quando_a_narracao_leva_o_heroi_ate_la():
    world = initial_world(_hero(), STARTER)
    assert mapa_da_missao("farol-de-vespera", world)["resumo"].endswith("você está em Cais de Véspera")
    # Sem verbo de movimento, mas o marco da escadaria foi cumprido lá e a narração conta a escadaria.
    world, _ = _turno(world, "Examino as marcas na pedra com cuidado.",
                      {"marcos": {"causaDescoberta": True}, "local": "Escadaria do farol"}, COM_TESTE)
    assert world["local"] == "Escadaria do farol"
    assert mapa_da_missao("farol-de-vespera", world)["resumo"].endswith("você está em Escadaria do farol")


def test_bug3_lugar_narrado_sem_marco_nao_move_o_mapa():
    world = initial_world(_hero(), STARTER)
    local = world.get("local")
    world, _ = _turno(world, "Examino as marcas na pedra com cuidado.", {"local": "Escadaria do farol"}, COM_TESTE)
    assert world.get("local") == local


def test_bug3_npc_secreto_em_cena_aparece_no_painel_sem_o_segredo():
    world = initial_world(_hero(), SAL)
    world["local"] = "Armazém do sal"
    publico = mundo_publico(world)
    nomes = [n["nome"] for n in publico["npcs"]]
    assert "Homem de capa encerada" in nomes
    extra = next(n for n in publico["npcs"] if n["nome"] == "Homem de capa encerada")
    assert set(extra) == {"nome", "papel", "presente"} and extra["presente"] is True
    texto = str(publico["npcs"])
    assert "Contrabandista" not in texto and "oleado" not in texto
    # Fora da cena dele, não aparece.
    world["local"] = "Cais de Véspera"
    assert "Homem de capa encerada" not in [n["nome"] for n in mundo_publico(world)["npcs"]]


# ------------------------------------------------------------------ bug 2: modificador de atributo na saga
# Não reproduzido: o motor já usa o modificador da ficha. Este teste trava isso (teste de atributo, de perícia
# e de técnica: a regra que o hub mostra, a rolagem do motor e o resumo da mesa batem com a ficha).

ATTRS_INT = {"forca": 10, "agilidade": 12, "vigor": 12, "percepcao": 12, "intelecto": 14, "essencia": 10}
_INTENCAO = {"intencao": "investigar", "vantagem": "nenhuma", "condicao": "", "falha": "nenhum", "alvo": "", "circulo": 1,
             "via": "", "cobertura": "", "zona": "", "alcance": "", "cura": False, "usar_inspiracao": False,
             "forcado": False, "motivoCd": ""}


def _modificador(valor):
    return (valor - 10) // 2


def test_bug2_teste_de_intelecto_usa_o_modificador_da_ficha():
    import json

    from app.engine.resolve import resolve_action

    hero = Character("c", "u", "Ana", "x", "cacador", "", ATTRS_INT, ensure_level_one_marks(blank_sheet("cacador", ATTRS_INT)))
    world = initial_world(hero, STARTER)
    for teste in ({"tipo": "pericia", "pericia": "investigacao", "atributo": "intelecto", "dificuldade": "medio"},
                  {"tipo": "atributo", "pericia": "", "atributo": "intelecto", "dificuldade": "medio"}):
        res = resolve_action(character=hero, world=json.loads(json.dumps(world)), action="Examino os registros do farol com cuidado.",
                             intent={**_INTENCAO, **teste}, seed="s", mode="normal", profile="", abertura=False, now=0)
        assert res["rolagem"]["atributo"] == "intelecto"
        assert res["rolagem"]["modAtributo"] == _modificador(ATTRS_INT["intelecto"]) == 2


def test_bug2_tecnica_de_intelecto_rola_com_o_mesmo_modificador_que_o_hub_mostra():
    import json

    from app.engine.resolve import parse_intent, resolve_action
    from app.techniques import TECNICAS, deck, estado_tecnicas, montar_deck_inicial

    sheet = ensure_level_one_marks(blank_sheet("grimorista", ATTRS_INT))
    sheet.update({"viaId": "grimorio", "deck": []})
    montar_deck_inicial(sheet, ATTRS_INT)
    hero = Character("c", "u", "Ana", "x", "grimorista", "", ATTRS_INT, sheet)
    linhas = {linha["id"]: linha for linha in estado_tecnicas(sheet, ATTRS_INT)["tecnicas"]}
    world = initial_world(hero, STARTER)
    for inimigo in world.get("inimigos") or []:
        if inimigo.get("final"):
            inimigo.update({"ativo": True, "zona": "perto"})
    world.update({"pe": 10, "peMax": 10})
    conferidas = 0
    for tid in deck(sheet):
        regra = linhas[tid]["regra"]
        if regra.get("atributo") != "intelecto":
            continue
        intent = parse_intent(json.dumps({"intencao": "tecnica", "teste": {"tipo": "tecnica", "alvo": "guardião", "circulo": TECNICAS[tid]["circulo"]}}))
        res = resolve_action(character=hero, world=json.loads(json.dumps(world)), action=f"Uso {TECNICAS[tid]['nome']} contra o Guardião.",
                             intent=intent, seed="s", mode="missao", profile="normal", abertura=False, now=0)
        rolagem = res.get("rolagem") or {}
        if rolagem.get("atributo") != "intelecto":
            continue
        assert regra["mod"] == rolagem["modAtributo"] == _modificador(ATTRS_INT["intelecto"])
        conferidas += 1
    assert conferidas >= 1


# ------------------------------------------------------------------ bug 9: catálogo de técnicas (custo base e Outras Vias)


def _estado(classe, **extra):
    from app.techniques import estado_tecnicas

    sheet = ensure_level_one_marks(blank_sheet(classe, ATTRS))
    sheet.update(extra)
    return estado_tecnicas(sheet, ATTRS)


def test_bug9_custo_base_do_catalogo_e_o_que_o_heroi_marcial_paga():
    from app.catalog import PE_COST

    assert (PE_COST[1], PE_COST[2]) == (2, 3)
    marcial = _estado("punho_de_aura")
    for t in marcial["tecnicas"] + marcial["outrasVias"]:
        base = 0 if t["circulo"] == 0 else PE_COST[t["circulo"]]
        assert t["custoBase"] == base
        if t["circulo"] == 0:
            assert t["custoPe"] == 0 and t["custoTexto"] == ""
        else:
            assert t["custoPe"] == 1 and t["custoTexto"] == "você paga 1 PE (reserva marcial)"
    plena = _estado("devoto", viaId="fe")
    lanca = next(t for t in plena["tecnicas"] if t["id"] == "fe_lanca_luz")
    assert (lanca["custoBase"], lanca["custoPe"], lanca["custoTexto"]) == (2, 2, "")


def test_bug9_toda_tecnica_se_acha_pelo_nome_e_a_de_outra_via_vem_marcada():
    from app.techniques import TECNICAS

    estado = _estado("cacador")
    listas = [estado["tecnicas"], estado["semPergaminho"], estado["outrasVias"]]
    ids = [t["id"] for lista in listas for t in lista]
    assert sorted(ids) == sorted(TECNICAS)  # cada técnica em uma lista só
    lanca = next(t for t in estado["outrasVias"] if t["nome"] == "Lança de Luz")
    assert lanca["id"] == "fe_lanca_luz" and lanca["estado"] == "outra_via" and lanca["viaNome"] == "Fé"
    assert lanca["requisito"] == "Técnica de outra Via."
    assert all(t["estado"] == "outra_via" and t["via"] not in {"", "*"} for t in estado["outrasVias"])
    # Na Via da Fé, a Lança é da trilha, não de outra Via.
    assert "fe_lanca_luz" in {t["id"] for t in _estado("devoto", viaId="fe")["tecnicas"]}
    # Quem não usa técnicas não ganha a lista.
    assert _estado("cacador", traco="nulo")["outrasVias"] == []


# ------------------------------------------------------------------ bug 10: detalhe do pergaminho (custo e Via)
PERGAMINHO_FOLEGO = "Pergaminho: Dragão do Trovão"  # técnica da Via Fôlego Interior, círculo 1


def test_bug10_detalhe_do_pergaminho_mostra_o_custo_em_pe():
    from app.items import detalhar

    atributos = {a["rotulo"]: a["valor"] for a in detalhar(PERGAMINHO_FOLEGO)["atributos"]}
    assert atributos["Custo"] == "2 PE por uso"
    assert "Fôlego Interior" in atributos["Ensina"]


def test_bug10_loja_e_mochila_avisam_via_incompativel_e_o_custo_que_o_heroi_paga():
    from app.inventory import agrupar
    from app.items import ITEMS
    from app.shop import _para_personagem, descrever_oferta

    item_id = next(k for k, v in ITEMS.items() if v["nome"] == PERGAMINHO_FOLEGO)
    sheet = ensure_level_one_marks(blank_sheet("punho_de_aura", ATTRS))  # marcial, sem a Via Fôlego Interior
    personagem = {"mundo": {"inventario": [], "equipados": {}}, "classe": "punho_de_aura", "atributos": ATTRS, "sheet": sheet}
    ficha = _para_personagem(descrever_oferta({"itemId": item_id, "preco": 10}), personagem)["ficha"]
    linha = agrupar([PERGAMINHO_FOLEGO], None, ("punho_de_aura", ATTRS), sheet)[0]
    for vista in (ficha, linha):
        assert vista["avisoTecnica"] == ("Esta técnica é da Via Fôlego Interior, e a Via do seu herói é outra: "
                                         "estudar gasta o pergaminho, mas a técnica não pode ser aprendida.")
        assert {a["rotulo"]: a["valor"] for a in vista["atributos"]}["Custo"] == "2 PE por uso; você paga 1 PE (reserva marcial)"
    # Da própria Via: sem aviso. Sem herói: nenhum campo novo.
    da_via = ensure_level_one_marks(blank_sheet("punho_de_aura", ATTRS))
    da_via["viaId"] = "folego_interior"
    assert agrupar([PERGAMINHO_FOLEGO], None, ("punho_de_aura", ATTRS), da_via)[0]["avisoTecnica"] == ""
    assert "avisoTecnica" not in agrupar([PERGAMINHO_FOLEGO])[0]


# ------------------------------------------------------------------ bug 11: armas de fogo na loja e no boneco


def test_bug11_armas_de_fogo_chegam_na_loja_como_novidade_com_desenho_proprio():
    from app.items import ITEMS, detalhar
    from app.shop import vitrine

    for pid in ("pistola", "mosquete"):
        assert "arte" not in ITEMS[pid]  # não usa mais a gravura da besta
        assert detalhar(ITEMS[pid]["nome"])["forma"] == "arma_fogo"
    sheet = ensure_level_one_marks(blank_sheet("cacador", ATTRS))
    personagem = {"mundo": {"inventario": [], "equipados": {}}, "classe": "cacador", "atributos": ATTRS, "sheet": sheet}
    ofertas = {o["itemId"]: o for s in vitrine(personagem=personagem)["secoes"] for o in s["ofertas"] if o.get("itemId")}
    for pid in ("pistola", "mosquete"):
        assert ofertas[pid]["novo"] is True and ofertas[pid]["aba"] == "equipamentos"
    assert not any(o["novo"] for pid, o in ofertas.items() if pid not in {"pistola", "mosquete"})


# ------------------------------------------------------------------ bug 12: celular (360×640 e 412×892)
# Como os outros testes de celular (test_ux5_celular, test_regressao_celular), aqui se prova lendo o CSS: a regra
# certa existe e nenhuma outra, mais específica, a desfaz.

import re  # noqa: E402
from pathlib import Path  # noqa: E402

STATIC = Path(__file__).resolve().parent.parent / "static"


def _css(nome):
    return re.sub(r"/\*.*?\*/", "", (STATIC / nome).read_text(encoding="utf-8"), flags=re.S)


def _regras(css, seletor):
    """Corpos de todas as regras cujo seletor é exatamente `seletor` (dentro ou fora de @media)."""
    return [m.group(1) for m in re.finditer(r"(?:^|[}{;\n])\s*" + re.escape(seletor) + r"\s*\{([^}]*)\}", css)]


def _bloco_media(css, cabeca):
    inicio = css.index(cabeca)
    profundidade, i = 0, css.index("{", inicio)
    while True:
        profundidade += {"{": 1, "}": -1}.get(css[i], 0)
        if profundidade == 0:
            return css[inicio:i]
        i += 1


def test_bug12_livro_dos_achados_rola_por_dentro_e_nao_corta_o_fim_no_celular():
    js = (STATIC / "achados.js").read_text(encoding="utf-8")
    # A janela é .loja: no celular vira coluna com overflow escondido e só o painel da loja rolava (gravura.css).
    assert 'P.html("dialog", "gravura perfil loja")' in js
    assert "dialog.loja[open] { display: flex; flex-direction: column; padding: 0; overflow: hidden; }" in _css("gravura.css")
    corpo = re.search(r"#achados-dialog\[open\] > \.achados-corpo \{([^}]*)\}", js).group(1)
    for parte in ("flex: 1 1 auto", "min-height: 0", "overflow-y: auto", "env(safe-area-inset-bottom)"):
        assert parte in corpo
    # As chances (rótulo e valor) quebram entre palavras em vez de empurrar a coluna para fora da tela.
    assert "grid-template-columns: minmax(0, 1fr) minmax(0, auto)" in js
    assert "#achados-dialog .achados-como :is(dt, dd) { min-width: 0; overflow-wrap: break-word;" in js


def test_bug12_faixa_da_voz_entra_no_fluxo_da_acao_e_nao_cobre_a_narracao_no_celular():
    css = _css("ux.css")
    # A ação fica presa embaixo e a coluna reserva a altura dela (medida no app.js) para a última narração.
    assert "#jogo #acao { position: sticky; bottom: 0; z-index: 15; }" in css
    assert "scroll-padding-bottom: calc(var(--acao-altura, 7.5rem) + 0.5rem)" in css
    assert '.observe(document.querySelector("#acao"))' in (STATIC / "app.js").read_text(encoding="utf-8")
    # No computador ela segue flutuando acima da ação; no celular, a última regra a põe no fluxo.
    assert "position: absolute" in _regras(css, "#jogo .voz-faixa")[0]
    celular = [b for b in re.findall(r"@media \(max-width: 59\.99rem\) \{(.*?)\n\}", css, flags=re.S) if "#jogo .voz-faixa {" in b]
    assert len(celular) == 1 and css.index(celular[0]) > css.index("#jogo .voz-faixa {")
    assert "position: static" in _regras(celular[0], "#jogo .voz-faixa")[0]
    assert 'id="voz-faixa"' in (STATIC / "index.html").read_text(encoding="utf-8").split('<form id="acao">')[1].split("</form>")[0]


def test_bug12_barra_de_xp_do_lobby_aparece_inteira_no_celular():
    css = _css("ux.css")
    # HUD do topo: o bloco do herói encolhe (min-width 0, overflow escondido); a barra não pode ter mínimo maior.
    assert "body > .barra-superior .hud-heroi { flex: 0 1 auto; min-width: 0; overflow: hidden; }" in css
    xp = _regras(css, ".hud-xp")
    assert xp and all("min-width: 4rem" not in r for r in xp) and "min-width: 0" in xp[0] and "width: 100%" in xp[0]
    assert "body > .barra-superior .hud-heroi { grid-template-columns: minmax(0, 1fr); }" in css
    # Cartão do herói: a barra ocupa a linha inteira (o p.ficha-xp vira bloco no celular e a barra tem 100%).
    assert "width: 100%; max-width: none" in _regras(css, "#lobby .card-personagem .ficha-xp .barra-xp")[0]
    assert "flex: 1 0 100%; width: 100%" in _regras(css, "#lobby .card-personagem .ficha-xp")[-1]


NOMES_DE_CARTAO = [
    ("gravura.css", ".gravura .inv-celula-nome"),
    ("gravura.css", ".gravura .inventario .inv-espaco-rotulo"),
    ("ux.css", "#cidade-inventario .inv-palco .inv-espaco-rotulo"),
    ("ux.css", ".gravura .tecnicas-hub .tec-carta-nome"),
    ("gravura.css", ".gravura .tec-carta-nome"),
    ("gravura.css", ".gravura .tec-mao-nome"),
    ("mesa/mesa.css", ".loja-cartao-nome"),
    ("ux.css", "dialog.loja #mesa-encaixes .loja-cartao-abrir .loja-cartao-nome"),
]


def test_bug12_nome_de_cartao_nao_quebra_no_meio_da_palavra_nem_corta_com_reticencias():
    for arquivo, seletor in NOMES_DE_CARTAO:
        regras = _regras(_css(arquivo), seletor)
        assert regras, (arquivo, seletor)
        for corpo in regras:
            # "Concentr ado": a quebra em qualquer ponto ficou de fora; quebra entre palavras e hifeniza (lang pt-BR).
            assert "overflow-wrap: anywhere" not in corpo and "word-break: break-all" not in corpo, seletor
            # "Pele de Fe...": nada de recorte em 2 linhas com reticências; text-overflow: clip não desfaz o line-clamp.
            assert "-webkit-line-clamp: 2" not in corpo and "text-overflow: ellipsis" not in corpo, seletor
        if any("-webkit-line-clamp" in c for c in regras):
            assert any("-webkit-line-clamp: unset; line-clamp: none" in c for c in regras), seletor
    assert '<html lang="pt-BR">' in (STATIC / "index.html").read_text(encoding="utf-8")
    # A regra genérica "quebra em qualquer ponto" (main span, dialog span) perde para a classe do nome.
    for arquivo, seletor in NOMES_DE_CARTAO[:-1]:
        assert any("overflow-wrap: break-word" in c and "word-break: normal" in c for c in _regras(_css(arquivo), seletor)), seletor
