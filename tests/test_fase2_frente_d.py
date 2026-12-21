"""Fase 2, Frente D (narrador coerente com o estado): itens 22 a 24, um teste (ou mais) por item."""

import httpx
import pytest

from app import diario_guilda, reputacao
from app.config import Settings
from app.db import Store
from app.factory import create_app
from app.memory import validar
from app.missions import STARTER
from app.moderation import FADE_TO_BLACK, Moderator, fade_to_black
from app.shop import comprar, vitrine
from app.story import SYSTEM_PROMPT, Character, initial_world
from tests.test_fase1_sagas_api import NarradorRoteirizado

ATTRS = {"forca": 14, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}


def _heroi(sheet=None):
    return Character("c1", "u1", "Rizzo", "Véspera", "Errante", "", dict(ATTRS),
                     {"classeId": "espadachim", "racaId": "humano", "nivel": 1, "vidaMax": 12, **(sheet or {})},
                     {"inventario": [], "equipados": {}})


@pytest.fixture
def store(tmp_path):
    return Store(str(tmp_path / "rpg.sqlite"))


# ---------------------------------------------------------------- item 22: Diário da Guilda por mesa
def test_item22_diario_registra_pista_decisao_npc_e_marco_do_motor():
    world = initial_world(_heroi(), STARTER)
    world["pistas"] = ["Óleo fresco na escada do farol."]
    world["escolhasFeitas"] = [{"tipo": "consequente", "id": "socorrer", "texto": "Socorreu o guarda preso nas pedras."}]
    world["npcs"] = [{"nome": "Zuleica", "papel": "faroleira", "disposicao": "aliada",
                      "confirmado": {"disposicao": "aliada"}}]  # pelo motor (app/disposicao.py)
    world["progressoConclusao"]["causaDescoberta"] = True
    tipos = {e["tipo"]: e["texto"] for e in diario_guilda.entradas_do_mundo(world)}
    assert tipos["pista"] == "Óleo fresco na escada do farol."
    assert tipos["decisao"] == "Socorreu o guarda preso nas pedras."
    assert tipos["npc"] == "Zuleica (faroleira, aliada)"
    assert "(cumprido)" in tipos["marco"]


def test_item22_diario_persiste_e_os_atos_da_mesma_saga_compartilham(store):
    ato1 = {"campanha": {"id": "ferrugem"}, "pistas": ["A engrenagem tem a marca do Ferreiro."], "npcs": []}
    novas = diario_guilda.sincronizar(store, character_id="h1", saga_id="s-ato1", world=ato1, turno=3)
    assert [e["texto"] for e in novas] == ["A engrenagem tem a marca do Ferreiro."]
    assert diario_guilda.sincronizar(store, character_id="h1", saga_id="s-ato1", world=ato1, turno=4) == []
    ato2 = {"campanha": {"id": "ferrugem"}, "pistas": [], "npcs": []}  # mundo novo, mesma campanha
    lidas = diario_guilda.ler(store, character_id="h1", saga_id="s-ato2", world=ato2)
    assert [e["texto"] for e in lidas] == ["A engrenagem tem a marca do Ferreiro."]
    outra = diario_guilda.ler(store, character_id="h1", saga_id="s-avulsa", world={})
    assert outra == []  # missão avulsa tem o próprio Diário
    texto = diario_guilda.bloco(lidas)
    assert texto.startswith("DIÁRIO DA GUILDA") and "Pistas: A engrenagem tem a marca do Ferreiro." in texto


@pytest.mark.asyncio
async def test_item22_narrador_rele_o_diario_a_cada_turno_e_a_tela_mostra(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    narrador = NarradorRoteirizado()
    narrador.roteiro = {}
    app.state.narrator.gateway = app.state.gateway = narrador
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "fase2d", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
                 "atributos": {n: 6 for n in ATTRS}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": STARTER.id})).json()
        url = f"/api/sagas/{saga['id']}/turnos"
        await client.post(url, headers=h, json={"abertura": True})
        feito = (await client.post(url, headers=h, json={"texto": "Desço nas pedras e socorro o guarda preso."})).json()
        assert any(e["tipo"] == "decisao" for e in feito["mundo"]["diarioGuilda"])
        narrador.calls.clear()
        await client.post(url, headers=h, json={"texto": "Olho a névoa do cais."})
        enviado = "\n".join(str(m.get("content")) for _rota, msgs in narrador.calls for m in msgs)
        assert "DIÁRIO DA GUILDA" in enviado and "Decisões:" in enviado
        # O prompt fixo continua sem nada variável: o Diário entra na parte que muda (item 30).
        assert "DIÁRIO DA GUILDA" not in narrador.calls[0][1][0]["content"]


# ---------------------------------------------------------------- item 23: conferência ampliada
def _mundo_luta():
    return {"vida": 10, "vidaMax": 12, "inventario": [], "local": "cais", "npcs": [], "objetivoStatus": "ativa",
            "inimigos": [{"id": "lobo", "nome": "Lobo Cinzento", "vida": 4, "ativo": True},
                         {"id": "corvo", "nome": "Corvo de Ferro", "vida": 6, "ativo": True},
                         {"id": "rato", "nome": "Rato Gigante", "vida": 0, "ativo": False}]}


def test_item23_golpe_narrado_no_alvo_errado_e_barrado():
    resolved = {"rolagem": {"tipo": "ataque", "resultado": "sucesso", "alvoChave": "lobo"}, "linhas": []}
    problemas = validar("Sua lâmina acerta o Corvo de Ferro em cheio.", world=_mundo_luta(), resolved=resolved)
    assert any(p.startswith("ALVO:") for p in problemas)
    assert not any(p.startswith("ALVO:") for p in validar("Sua lâmina acerta o Lobo Cinzento.", world=_mundo_luta(),
                                                          resolved=resolved))


def test_item23_inimigo_caido_nao_volta_a_atacar():
    resolved = {"rolagem": {}, "linhas": []}
    problemas = validar("O Rato Gigante avança e morde seu tornozelo.", world=_mundo_luta(), resolved=resolved)
    assert any(p.startswith("ATORES:") for p in problemas)


def test_item23_pv_e_mochila_batem_com_o_motor():
    ferido = {**_mundo_luta(), "vida": 3}
    assert any(p.startswith("VIDA:") for p in validar("Você segue ileso, sem um arranhão.", world=ferido, resolved={}))
    cheio = {**_mundo_luta(), "vida": 12}
    assert any(p.startswith("VIDA:") for p in validar("Você está à beira da morte.", world=cheio, resolved={}))
    assert any(p.startswith("INVENTÁRIO:") for p in validar("Você bebe sua última poção.", world=ferido, resolved={}))
    com_pocao = {**ferido, "inventario": ["Poção de Cura"]}
    assert not any(p.startswith("INVENTÁRIO:") for p in validar("Você bebe sua poção.", world=com_pocao, resolved={}))


def test_item23_decisao_ja_tomada_nao_volta_como_pergunta():
    world = initial_world(_heroi(), STARTER)
    world["escolhasFeitas"] = [{"tipo": "consequente", "id": "socorrer"}]
    world["progressoConclusao"]["escolhaFinal"] = "entregar"
    problemas = validar("O guarda espera. O que você decide?", world=world, resolved={})
    assert any(p.startswith("DECISÃO:") for p in problemas)
    world["progressoConclusao"]["escolhaFinal"] = ""
    assert not any(p.startswith("DECISÃO:") for p in validar("O que você decide?", world=world, resolved={}))


# ---------------------------------------------------------------- item 24: o NPC lembra, o mundo pune
def _crime(world, texto, seed="s"):
    from app.engine.acao_fontes import _maybe_crime

    heroi = _heroi()
    return _maybe_crime(heroi, heroi.sheet, world, texto, seed)


def test_item24_crime_visto_contra_npc_tem_consequencia_registrada():
    world = {"lugar": "Véspera", "npcs": [{"nome": "Mercador Ilário", "papel": "mercador"}], "testemunhas": [30],
             "inimigos": []}
    linhas = _crime(world, "Furto a bolsa do Mercador Ilário.")
    assert any("Ilário viu o furto e se recusa" in linha for linha in linhas)
    assert world["npcs"][0]["recusa"] is True and world["ultimoCrime"]["consequencia"] == "recusa"
    agredido = {"lugar": "Véspera", "npcs": [{"nome": "Mercador Ilário"}], "testemunhas": [30], "inimigos": []}
    _crime(agredido, "Dou um soco no Mercador Ilário.")
    assert agredido["npcs"][0]["fugiu"] and agredido["ultimoCrime"]["consequencia"] == "fuga"
    roubo = {"lugar": "Véspera", "npcs": [], "testemunhas": [30], "inimigos": []}
    assert any("guarda de Véspera" in linha for linha in _crime(roubo, "Assalto a carroça do coletor."))


def test_item24_matar_inimigo_em_combate_nao_e_crime():
    world = {"lugar": "Véspera", "npcs": [], "testemunhas": [30],
             "inimigos": [{"nome": "Lobo Cinzento", "vida": 5, "ativo": True}]}
    assert _crime(world, "Mato o Lobo Cinzento.") == [] and "ultimoCrime" not in world


def test_item24_heroi_carrega_a_infamia_e_o_npc_lembra_na_proxima_missao():
    depois = {"lugar": "Véspera", "ultimoCrime": {"crime": "homicidio", "visto": True, "alvo": "Guarda Bento",
                                                  "consequencia": "recompensa"}}
    sheet, linhas = reputacao.aplicar_turno({}, {}, depois)
    assert "⚖️ Recompensa pela sua cabeça em Véspera: 75 Runas." in linhas
    assert sheet["reputacao"]["regioes"]["vespera"]["infamia"] == 3
    proxima = {"lugar": "Véspera", "npcs": [{"nome": "Guarda Bento", "disposicao": "neutro"}]}
    assert reputacao.lembrar_npcs(sheet, proxima) == ["Guarda Bento"]
    assert proxima["npcs"][0]["disposicao"] == "odeia você" and proxima["npcs"][0]["recusa"]
    bloco = reputacao.bloco(sheet, proxima)
    assert "infâmia 3" in bloco and "recompensa de 75 Runas" in bloco and "Guarda Bento odeia você" in bloco


def test_item24_reputacao_muda_o_preco_da_guilda_de_10_a_25_por_cento():
    famoso = {"reputacao": {"regioes": {"a": {"fama": 2}}}}
    lendario = {"reputacao": {"regioes": {"a": {"fama": 9}}}}
    infame = {"reputacao": {"regioes": {"a": {"infamia": 4}}}}
    assert reputacao.fator_de_preco({}) == 1.0
    assert reputacao.fator_de_preco(famoso) == 0.9 and reputacao.fator_de_preco(lendario) == 0.75
    assert reputacao.fator_de_preco(infame) == 1.15
    base = next(o for s in vitrine()["secoes"] for o in s["ofertas"] if o.get("moeda") == "runas" and o.get("itemId"))
    satchel = {"runas": 10_000, "inventario": []}
    comprado = comprar(satchel, "porto_vespera", base["id"], sheet=infame)
    assert comprado["ok"] and satchel["runas"] == 10_000 - round(base["preco"] * 1.15)
    mostrada = vitrine("porto_vespera", {"mundo": {}, "classe": "", "atributos": ATTRS, "sheet": infame})
    oferta = next(o for s in mostrada["secoes"] for o in s["ofertas"] if o["id"] == base["id"])
    assert oferta["preco"] == round(base["preco"] * 1.15) and oferta["precoBase"] == base["preco"]
    assert mostrada["reputacao"]["texto"] == "Sua infâmia sobe os preços em 15%."


def test_item24_romance_adulto_so_ate_o_fade_to_black_e_nao_consentimento_nunca_erotizado():
    assert "fade-to-black" in SYSTEM_PROMPT and "intocável" in SYSTEM_PROMPT
    texto = "Vocês se beijam junto à lareira.\n\nEla te puxa para a cama e vocês fazem amor até o amanhecer."
    assert fade_to_black(texto) == "Vocês se beijam junto à lareira.\n\n" + FADE_TO_BLACK
    assert fade_to_black("Você penetra na caverna escura.") == "Você penetra na caverna escura."


@pytest.mark.asyncio
async def test_item24_moderacao_recusa_nao_consentimento_erotizado():
    moderador = Moderator("basic")
    assert await moderador.check("Ele a toma à força, cheio de desejo.", "output")
    assert await moderador.check("O bandido foi preso por agir sem consentimento.", "output") is None


@pytest.mark.termo
@pytest.mark.asyncio
async def test_item24_termo_de_conduta_aceite_gravado_e_turno_bloqueado_sem_ele(tmp_path):
    from app import termo_conduta

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        novo = (await client.post("/api/cadastro", json={"usuario": "comtermo", "senha": "segredo", "termo": True})).json()
        assert novo["jogador"]["termo"]["pendente"] is False
        antigo = (await client.post("/api/cadastro", json={"usuario": "semtermo", "senha": "segredo"})).json()
        assert antigo["jogador"]["termo"]["pendente"] is True
        h = {"Authorization": f"Bearer {antigo['token']}", "Accept": "application/json"}
        ficha = {"nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
                 "atributos": {n: 6 for n in ATTRS}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": STARTER.id})).json()
        bloqueado = await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
        assert bloqueado.status_code == 403 and bloqueado.json()["codigo"] == "termo"
        errado = await client.post("/api/eu/termo", headers=h, json={"versao": "velha"})
        assert errado.status_code == 409
        aceito = (await client.post("/api/eu/termo", headers=h, json={"versao": termo_conduta.VERSAO})).json()
        assert aceito["termo"]["pendente"] is False
        assert app.state.store.termo_aceito(aceito["id"], termo_conduta.VERSAO)
        liberado = await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
        assert liberado.status_code == 200
        publico = (await client.get("/api/termo")).json()
        assert publico["versao"] == termo_conduta.VERSAO and any("consentimento" in t for t in publico["texto"])
