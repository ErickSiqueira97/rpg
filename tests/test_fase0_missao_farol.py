"""Fase 0: a primeira missão ("O sinal do farol") jogável de ponta a ponta.

Playtest de 05/12/2026 (conta caju_teste, Caju Valente): a missão travou em 2/3 porque a decisão
final só valia se o narrador marcasse o campo, e voltar ao cais devolvia um texto genérico sem
trocar de cena. Aqui o narrador é roteirizado (FakeGateway) e, de propósito, NÃO marca a decisão
final: quem reconhece a escolha é o motor.
"""

import json

import httpx
import pytest

from conftest import farol_sem_atores  # noqa: E402
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine import rng
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.llm import FakeGateway, Piece
from app.mapas import destino_declarado, mapa_da_missao, mover_por_texto, ponto_atual
from app.missions import STARTER
from app.story import Character, initial_world, validate_narrator_patch

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}


def _heroi():
    return Character("c", "u", "Caju Valente", "Porto", "cacador", "", ATTRS,
                     ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


# --------------------------------------------------------------------------- narrador roteirizado

MAIRA = {"nome": "Maíra", "papel": "dona da caixa", "chegou": True}


def _passo(teste=None, estado=None, cena="A névoa se move sobre o porto."):
    teste = teste or {"tipo": "nenhum", "atributo": "", "pericia": "", "dificuldade": "medio", "vantagem": "nenhuma"}
    return {"teste": teste, "estado": {"beat": cena, **(estado or {})}, "cena": cena}


def _pericia(pericia, atributo):
    return {"tipo": "pericia", "atributo": atributo, "pericia": pericia, "dificuldade": "facil", "vantagem": "nenhuma"}


# Chave: um trecho da ação do jogador. A abertura não tem ação (chave "").
ROTEIRO = {
    "falo com maíra": _passo(estado={"npcs": [MAIRA]}),
    "examino o símbolo": _passo(_pericia("investigacao", "intelecto"),
                                {"local": "Escadaria do farol", "marcos": {"causaDescoberta": True}}),
    "proponho um acordo": _passo(_pericia("persuasao", "essencia"),
                                 {"local": "Galeria da lanterna", "marcos": {"guardiaoDerrotado": True}}),
    "subo ao topo": _passo(estado={"local": "Topo do farol"}),
    # O bug do playtest: a decisão narrada e registrada, mas sem o campo "marcos".
    "deixo a caixa lacrada": _passo(estado={"objetivo": "Caju Valente deixa a caixa lacrada sob a guarda do Guardião"}),
    "": _passo(estado={"local": "Cais de Véspera", "npcs": [MAIRA]}),
}


def _da_vez(messages):
    texto = (messages[-1].get("content") or "").lower()
    for chave, passo in ROTEIRO.items():
        if chave and chave in texto:
            return passo
    return ROTEIRO[""]


class NarradorRoteirizado(FakeGateway):
    async def stream(self, route, messages, *, expect="prose", temperature=None):
        self.calls.append((route, messages))
        passo = _da_vez(messages)
        if expect == "json":
            com_teste = passo["teste"]["tipo"] != "nenhum"
            yield Piece(text=json.dumps({
                "intencao": "agir", "teste": passo["teste"],
                "riscos": {"falha": "nenhum", "condicao_na_falha": None},
                "ganchos": {"sucesso": "", "falha": ""},
                "narrativa": {"cena": "" if com_teste else passo["cena"],
                              "sucesso": passo["cena"] if com_teste else "", "falha": passo["cena"] if com_teste else ""},
                "estado": passo["estado"],
            }, ensure_ascii=False), model="fake")
            return
        yield Piece(text=f"<narrativa>\n{passo['cena']}\n</narrativa>\n<estado>\n{json.dumps(passo['estado'], ensure_ascii=False)}\n</estado>",
                    model="fake")


@pytest.fixture
def dados_no_maximo(monkeypatch):
    """Todo d20 sai 20: o teste de ponta a ponta não depende da sorte."""
    original = rng._Gerador.randint

    def maximo(self, a, b):
        original(self, a, b)
        registro = rng._REGISTRO.get()
        if registro and a == 1:
            registro[-1]["valor"] = int(b)
        return b

    monkeypatch.setattr(rng._Gerador, "randint", maximo)


@pytest.mark.asyncio
async def test_missao_do_farol_de_ponta_a_ponta(tmp_path, dados_no_maximo):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "caju_teste", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Caju Valente", "origem": "Porto", "arquetipo": "Errante", "conceito": "jovem espadachim",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        personagem = (await client.post("/api/personagens", headers=h, json=ficha)).json()
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": personagem["id"],
                                                                 "roteiroId": "farol-de-vespera"})).json()
        url = f"/api/sagas/{saga['id']}/turnos"

        async def agir(texto):
            r = await client.post(url, headers=h, json={"texto": texto})
            assert r.status_code == 200, r.text
            return r.json()

        abertura = (await client.post(url, headers=h, json={"abertura": True})).json()
        assert abertura["mundo"]["local"] == "Cais de Véspera"
        jogador = next(n for n in abertura["mundo"]["mapa"]["nos"] if n["tipo"] == "jogador")
        assert jogador["subtitulo"] == "Cais de Véspera"  # "Você está aqui" no cais, não no farol

        await agir("Falo com Maíra: o que há na caixa?")
        r = await agir("Subo a escadaria do farol e examino o símbolo riscado na porta.")
        assert r["mundo"]["progressoConclusao"]["causaDescoberta"] is True
        r = await agir("Baixo a arma e proponho um acordo ao Guardião: mostro o símbolo da caixa.")
        assert r["mundo"]["progressoConclusao"]["guardiaoDerrotado"] is True
        r = await agir("Subo ao topo do farol.")
        assert r["mundo"]["local"] == "Topo do farol"

        # Voltar a uma cena já visitada troca a cena (cabeçalho, mapa e quem está presente).
        r = await agir("Volto ao cais para contar a Maíra o que vi.")
        assert r["mundo"]["local"] == "Cais de Véspera"
        assert "não está aqui" not in r["narrativa"]
        assert any(n["nome"] == "Maíra" and n["presente"] for n in r["mundo"]["npcs"])
        jogador = next(n for n in r["mundo"]["mapa"]["nos"] if n["tipo"] == "jogador")
        assert jogador["subtitulo"] == "Cais de Véspera"
        r = await agir("Subo de volta ao topo do farol.")
        assert r["mundo"]["local"] == "Topo do farol"

        # A decisão final, sem o narrador marcar nada: o motor conclui a missão.
        r = await agir("Decido: deixo a caixa lacrada sob a guarda do Guardião, aqui no farol.")
        mundo = r["mundo"]
        assert mundo["progressoConclusao"]["escolhaFinal"]
        assert mundo["objetivoStatus"] == "concluida"
        assert mundo["mapa"]["resumo"].startswith("3 objetivos concluídos")
        assert mundo.get("xpPago") is True
    app.state.store.close()


# --------------------------------------------------------------------------- item 1: decisão final


def _mundo_no_topo():
    world = initial_world(_heroi(), STARTER)
    world["progressoConclusao"].update({"causaDescoberta": True, "guardiaoDerrotado": True})
    world["inimigos"][0].update({"ativo": False, "superado": True})
    world["local"] = "Topo do farol"
    return world


@pytest.mark.parametrize("texto", [
    "Deixo a caixa lacrada sob a guarda do Guardião.",
    "Entrego a caixa a Maíra.",
    "Abro a caixa.",
    "Jogo a caixa no mar.",
    "Escondo a caixa entre as pedras do farol.",
])
def test_decisao_final_reconhecida_pelo_motor_sem_o_narrador(texto):
    world = _mundo_no_topo()
    patch, updates = validate_narrator_patch(world, {}, texto, progresso={"testes": [], "inimigoCaiu": False})
    assert updates["marcos"]["escolhaFinal"]
    assert patch["objetivoStatus"] == "concluida"


def test_pergunta_sobre_a_caixa_nao_decide():
    world = _mundo_no_topo()
    _patch, updates = validate_narrator_patch(world, {}, "Devo entregar a caixa a Maíra?", progresso={"testes": []})
    assert "marcos" not in updates


def test_decisao_final_antes_do_guardiao_nao_conclui():
    world = initial_world(_heroi(), STARTER)
    world["progressoConclusao"]["causaDescoberta"] = True
    patch, updates = validate_narrator_patch(world, {}, "Entrego a caixa a Maíra.", progresso={"testes": []})
    assert "marcos" not in updates and "objetivoStatus" not in patch


# --------------------------------------------------------------------------- itens 2 e 5: cena e lugar


def test_missao_comeca_no_cais_e_o_mapa_concorda():
    world = initial_world(_heroi(), STARTER)
    assert world["local"] == "Cais de Véspera"
    assert ponto_atual("farol-de-vespera", world)["id"] == "entrada"
    mapa = mapa_da_missao("farol-de-vespera", world)
    jogador = next(n for n in mapa["nos"] if n["tipo"] == "jogador")
    assert jogador["subtitulo"] == "Cais de Véspera"


def test_local_fora_do_mapa_fica_no_ultimo_ponto_visitado():
    world = initial_world(_heroi(), STARTER)
    world["locaisVisitados"] = ["entrada", "obj-causaDescoberta"]
    world["local"] = "Trilha do farol"
    assert ponto_atual("farol-de-vespera", world)["id"] == "obj-causaDescoberta"


@pytest.mark.parametrize("texto,esperado", [
    ("Volto ao cais", "entrada"),
    ("Desço até a escadaria", "obj-causaDescoberta"),
    ("Subo para a galeria da lanterna", "obj-guardiaoDerrotado"),
    ("Vou para o topo do farol", "obj-escolhaFinal"),
])
def test_destino_declarado_pelo_nome_do_lugar(texto, esperado):
    world = initial_world(_heroi(), STARTER)
    assert destino_declarado(world, texto)["id"] == esperado


def test_sem_verbo_de_ir_nao_e_viagem():
    world = initial_world(_heroi(), STARTER)
    assert destino_declarado(world, "Olho para o cais lá embaixo") is None


def test_voltar_ao_cais_troca_a_cena_e_leva_quem_acompanha():
    world = initial_world(_heroi(), STARTER)
    world["npcs"] = [{"nome": "Maíra", "local": "Cais de Véspera"}, {"nome": "Tom", "local": "Topo do farol"}]
    world["locaisVisitados"] = ["entrada", "obj-causaDescoberta", "obj-escolhaFinal"]
    world["local"] = "Topo do farol"
    linhas = mover_por_texto(world, "Volto ao cais com Tom para falar com Maíra")
    assert linhas == ["🧭 Você volta para Cais de Véspera."]
    assert world["local"] == "Cais de Véspera"
    assert all(n["presente"] for n in world["npcs"])


def test_ir_ate_um_npc_leva_ao_ponto_dele():
    world = initial_world(_heroi(), STARTER)
    world["npcs"] = [{"nome": "Maíra", "local": "Cais de Véspera"}]
    world["locaisVisitados"] = ["entrada", "obj-escolhaFinal"]
    world["local"] = "Topo do farol"
    assert mover_por_texto(world, "Volto para contar tudo a Maíra")
    assert world["local"] == "Cais de Véspera"


def test_lugar_ainda_nao_visitado_tambem_troca_a_cena():
    # Playtest da saga (15/12): "vou até o Arquivo" era ignorado e queimava o turno. Agora vale como o botão do mapa.
    world = initial_world(_heroi(), STARTER)
    assert mover_por_texto(world, "Subo ao topo do farol") == ["🧭 Você vai até Topo do farol."]
    assert world["local"] == "Topo do farol"


def test_no_meio_da_luta_nao_ha_viagem():
    world = initial_world(_heroi(), STARTER)
    world["locaisVisitados"] = ["entrada", "obj-escolhaFinal"]
    world["local"] = "Topo do farol"
    world["inimigos"][0]["ativo"] = True
    assert mover_por_texto(world, "Volto ao cais") == []


def test_mapa_oferece_voltar_aos_pontos_visitados():
    world = initial_world(_heroi(), STARTER)
    world["locaisVisitados"] = ["entrada", "obj-causaDescoberta"]
    world["local"] = "Escadaria do farol"
    mapa = mapa_da_missao("farol-de-vespera", world)
    entrada = next(n for n in mapa["nos"] if n["id"] == "entrada")
    assert entrada["acao"] == {"tipo": "irPara", "id": "entrada", "texto": "Volto para Cais de Véspera."}
    atual = next(n for n in mapa["nos"] if n["id"] == "obj-causaDescoberta")
    assert (atual["acao"] or {}).get("tipo") != "irPara"


def test_narrador_nao_troca_a_cena_para_a_regiao_inteira():
    world = initial_world(_heroi(), STARTER)
    _patch, updates = validate_narrator_patch(world, {"local": "Porto de Véspera"}, "Ando pelo cais", progresso={})
    assert "local" not in updates


# --------------------------------------------------------------------------- item 7: negociação não é combate

INTENCAO_ACORDO = {"intencao": "negociar", "tipo": "pericia", "atributo": "essencia", "pericia": "persuasao",
                   "dificuldade": "medio", "vantagem": "nenhuma", "condicao": "", "falha": "nenhum", "alvo": "",
                   "circulo": 1, "via": "", "cobertura": "", "zona": "", "alcance": "", "cura": False,
                   "usar_inspiracao": False, "forcado": False}


def _guardiao_alerta():
    world = initial_world(_heroi(), STARTER)
    world["local"] = "Galeria da lanterna"
    world["inimigos"][0].update({"ativo": True, "zona": "corpo", "local": "Galeria da lanterna"})
    return world


def _negociar(world, seed="acordo"):
    from app.engine.resolve import resolve_action

    return resolve_action(character=_heroi(), world=world, action="Baixo a arma e proponho um acordo ao Guardião.",
                          intent=INTENCAO_ACORDO, seed=seed, mode="missao", profile="normal", abertura=False, now=0)


def test_acordo_aceito_nao_abre_combate(dados_no_maximo):
    res = _negociar(_guardiao_alerta())
    linhas = "\n".join(res.get("linhas") or [])
    assert "Iniciativa" not in linhas
    assert not (res["mundo"].get("iniciativa") or {}).get("ativa")
    guardiao = res["mundo"]["inimigos"][0]
    assert guardiao["superado"] is True and guardiao["ativo"] is False
    assert res["mundo"]["progressoConclusao"]["guardiaoDerrotado"] is True


def test_acordo_recusado_vira_combate(monkeypatch):
    monkeypatch.setattr(rng._Gerador, "randint", lambda self, a, b: a)
    res = _negociar(_guardiao_alerta())
    assert "Iniciativa" in "\n".join(res.get("linhas") or [])
    assert (res["mundo"].get("iniciativa") or {}).get("ativa")


# --------------------------------------------------------------------------- itens 3 e 4: teste e iniciativa


def _intencao(**extra):
    return {**INTENCAO_ACORDO, "intencao": "teste", **extra}


def test_andar_sem_ser_notado_e_furtividade_mesmo_que_o_arbitro_escolha_outra():
    from app.engine.dados import resumo_mecanico
    from app.engine.resolve import resolve_action

    world = initial_world(_heroi(), STARTER)
    res = resolve_action(character=_heroi(), world=world, action="Avanço com cuidado, tentando não ser notado.",
                         intent=_intencao(pericia="sobrevivencia", atributo="percepcao"), seed="furtivo",
                         mode="missao", profile="normal", abertura=False, now=0)
    rolagem = res["rolagem"]
    assert rolagem["rotulo"] == "Furtividade"
    assert rolagem["atributo"] == "agilidade"
    assert resumo_mecanico(rolagem)["modificadores"][0]["rotulo"] == "Furtividade (Agilidade)"  # Fase 1d: perícia e atributo
    titulo = next(g["rotulo"] for g in res["mesa"]["grupos"] if g["rotulo"].startswith("Teste"))
    assert titulo == "Teste de Furtividade"


def test_rastros_escondidos_nao_viram_furtividade():
    from app.engine.resolve import resolve_action

    res = resolve_action(character=_heroi(), world=initial_world(_heroi(), STARTER),
                         action="Procuro rastros escondidos na trilha.",
                         intent=_intencao(pericia="sobrevivencia", atributo="percepcao"), seed="rastro",
                         mode="missao", profile="normal", abertura=False, now=0)
    assert res["rolagem"]["rotulo"] == "Sobrevivência"


def test_iniciativa_igual_na_ficha_na_mesa_e_no_texto():
    from app.engine.math import bonus_de_iniciativa
    from app.engine.resolve import resolve_action
    from app.factory import _character_detail

    heroi = _heroi()
    ficha = _character_detail(heroi.attributes, heroi.sheet, "Errante")
    stat = next(s for s in ficha["estatisticas"] if s["id"] == "iniciativa")
    res = resolve_action(character=heroi, world=_guardiao_alerta(), action="Observo o guardião com atenção.",
                         intent=_intencao(pericia="percepcao", atributo="percepcao"), seed="ini",
                         mode="missao", profile="normal", abertura=False, now=0)
    conta = next(g["iniciativaConta"] for g in res["mesa"]["grupos"] if g["rotulo"] == "Sua iniciativa")
    heroi_na_ordem = next(i for i in res["mundo"]["iniciativa"]["ordem"] if i["heroi"])
    bonus = bonus_de_iniciativa(heroi.attributes)
    assert stat["valor"] == conta["mod"] == heroi_na_ordem["mod"] == bonus == 3
    assert stat["formula"] == "Iniciativa = d20 + Agilidade +3"
    assert f"(d20 {heroi_na_ordem['d20']} + 3)" in res["linhas"][0]


# --------------------------------------------------------------------------- itens 6 e 9: sugestões

def _app_js():
    from pathlib import Path

    return (Path(__file__).resolve().parent.parent / "static" / "app.js").read_text(encoding="utf-8")


def test_sugestao_de_conversa_so_com_quem_esta_na_cena():
    # Auditoria de UX (A13): as ideias vêm de app/engine/acao_fontes.ideias_da_cena (presente e apresentado); o front
    # só filtra igual quando o mundo não traz o campo.
    # Cartão 375: as opções da cena (solo e mesa) saem do componente único.
    from pathlib import Path

    tela = (Path(__file__).resolve().parent.parent / "static" / "missao-tela.js").read_text(encoding="utf-8")
    assert '.filter((n) => n && n.nome && n.presente !== false && n.apresentado !== false)' in tela
    from app.engine.acao_fontes import ideias_da_cena

    world = initial_world(_heroi(), STARTER)
    world["local"] = "Topo do farol"
    world["npcs"] = [{"nome": "Maíra", "local": "Cais de Véspera"}]
    world["apresentados"] = ["Maíra"]
    assert not [i for i in ideias_da_cena(world) if i["rotulo"] == "Falar com Maíra"]
    world["local"] = "Cais de Véspera"
    assert [i for i in ideias_da_cena(world) if i["rotulo"] == "Falar com Maíra"]


def test_mundo_publico_marca_quem_nao_esta_na_cena():
    from app.engine.npcs import mundo_publico

    world = initial_world(_heroi(), STARTER)
    world["local"] = "Topo do farol"
    world["npcs"] = [{"nome": "Maíra", "local": "Cais de Véspera"}]
    assert mundo_publico(world)["npcs"][0]["presente"] is False


def test_negociar_com_o_guardiao_tem_artigo():
    from app.engine.combate_vivo import opcoes_de_combate

    opcoes = {o["id"]: o for o in opcoes_de_combate(_guardiao_alerta())}
    assert opcoes["negociar"]["texto"] == "Baixo a arma e proponho um acordo ao Guardião do Farol de Véspera."
    assert opcoes["atacar"]["texto"].startswith("Ataco o Guardião")


# --------------------------------------------------------------------------- itens 8 a 14


def test_nome_de_maira_tem_uma_fonte_so():
    textos = [STARTER.objective, *STARTER.beats, STARTER.abertura]
    assert "Maíra" in STARTER.abertura
    assert "Maíra" not in STARTER.objective  # cartão 131: o objetivo sai antes da abertura que a apresenta
    assert not any("Mafra" in t for t in textos)


def test_narracao_de_reserva_mantem_a_acao_e_a_cena():
    from app.memory import narrativa_de_reserva

    antes = initial_world(_heroi(), farol_sem_atores())
    antes["npcs"] = [{"nome": "Maíra", "local": "Cais de Véspera"}]
    res = {"rolagem": {"tipo": "teste", "resultado": "sucesso", "rotulo": "Força"}, "mundo": antes}
    texto = narrativa_de_reserva(res, antes, "Empurro a porta emperrada do farol.")
    assert texto.startswith("Você consegue (Força): “Empurro a porta emperrada do farol”.")
    assert "Em Cais de Véspera" in texto and "Maíra acompanha" in texto
    assert texto.endswith("O que você faz agora?")


def test_nome_grudado_na_palavra_seguinte_ganha_espaco():
    from app.story import separar_nomes_colados

    texto = "Caju Valenteexamina a porta. Maíraobserva. Maíra, calma, espera."
    assert separar_nomes_colados(texto, ["Caju Valente", "Maíra"]) == (
        "Caju Valente examina a porta. Maíra observa. Maíra, calma, espera.")


def test_inspiracao_heroica_explica_como_usar():
    from app.engine.resolve import resolve_action

    res = resolve_action(character=_heroi(), world=initial_world(_heroi(), STARTER),
                         action="Examino o símbolo riscado no poste.",
                         intent=_intencao(pericia="investigacao", atributo="intelecto", dificuldade="facil"),
                         seed="insp", mode="missao", profile="normal", abertura=False, now=0)
    linha = next((l for l in res["linhas"] if "Inspiração Heroica disponível" in l), None)
    if linha:  # só aparece num sucesso com folga
        assert "uso minha inspiração" in linha


def test_usuario_validado_no_campo_antes_do_envio():
    js = _app_js()
    assert r"const USUARIO_VALIDO = /^[A-Za-z0-9_\u00C0-\u024f]{3,24}$/;" in js
    assert 'document.querySelector("#usuario").addEventListener("input", conferirUsuario);' in js
    from app.factory import USERNAME

    assert USERNAME.match("caju_teste") and not USERNAME.match("caju-teste")  # mesma regra do campo


def test_ficha_nao_mostra_escolha_inexistente_como_passo_faltando():
    js = _app_js()
    assert "escolha pendente" not in js
    assert "chega numa próxima atualização" in js


def test_tutorial_diz_que_quem_rola_e_o_motor():
    from pathlib import Path

    static = Path(__file__).resolve().parent.parent / "static"
    # Cartão 375: as dicas do primeiro turno nascem com a tela da missão, no componente único.
    html = (static / "index.html").read_text(encoding="utf-8") + (static / "missao-tela.js").read_text(encoding="utf-8")
    assert "Quando o jogo pedir, role o d20." not in html
    # Auditoria de UX (A02): quem rola é o jogo, chamado de "o Mestre" (a palavra "motor" saiu da tela).
    assert "o Mestre decide o teste e rola o d20" in html and "o motor decide" not in html


def test_preparar_e_iniciar_com_um_clique():
    from pathlib import Path

    js = Path("static/aventuras.js").read_text(encoding="utf-8")  # 20/12: o "Iniciar" mora no detalhe de Aventuras
    assert 'b.textContent = "Preparando a aventura…";' in js
    assert 'if (b.dataset.ocupado === "true" ||' in js and 'b.dataset.ocupado = "true";' in js


def test_dica_dispensada_fica_salva_no_aparelho():
    js = _app_js()
    assert "tutorialAtual = tutorialComVistasLocais(saga.tutorial || null);" in js
